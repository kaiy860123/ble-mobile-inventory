"""Independent physical surveyed-marker app; legacy inventory API stays unchanged."""
import asyncio
import contextlib
import hmac
import secrets
import time
import uuid
from pathlib import Path
from aiohttp import web
from .marker_demo import MarkerDemo, MarkerConflict
from .serial_input import SerialSource


def create_marker_app(config, root, serial_port, source_factory=None, clock=None, include_legacy=False, legacy_config_path=None):
    if not serial_port:
        raise ValueError("marker mode requires --serial-port")
    root = Path(root).resolve()
    demo = MarkerDemo(root, [d['id'] for d in config['devices']], config['scanner_id'], clock)
    raw_path = root/'data/raw/usb'/('marker-'+uuid.uuid4().hex+'.jsonl')
    source = (source_factory or SerialSource)(config, serial_port, raw_path)
    class SharedSource(SerialSource):
        def __init__(self): self.pending=None;self.config=config
        @property
        def error(self): return source.error
        async def start(self): pass
        async def stop(self): pass
        def clear(self): self.pending=None
        def sample(self):
            value,self.pending=self.pending,None
            return value
    shared = SharedSource()
    token = secrets.token_urlsafe(32)
    lock = asyncio.Lock()
    runtime = {'input_error': '', 'solving': False, 'startup_error': ''}
    app = web.Application(client_max_size=128*1024)
    app[web.AppKey('marker_demo', MarkerDemo)] = demo

    def control(request):
        origin = request.headers.get('Origin')
        if origin and origin != f'{request.scheme}://{request.host}':
            raise web.HTTPForbidden(text='Cross-origin control rejected')
        if not hmac.compare_digest(request.headers.get('X-Control-Token', ''), token):
            raise web.HTTPForbidden(text='Local control token required')

    def snapshot():
        now = demo.clock.time()
        value = demo.snapshot()
        visible = sum(v['kind']=='project' and now-v.get('last_seen', -1e20) <= 10 for v in value['beacons'])
        return {**value, 'kind': 'surveyed-marker-state-v1', 'source': 'physical', 'input_mode': 'marker',
                'timestamp': now, 'active': True, 'scanner': {'id': config['scanner_id']},
                'input_error': runtime['input_error'], 'solving': runtime['solving'],
                'counts': {'visible': visible, 'inventoried': len(demo.live), 'expected': len(demo.ids)},
                'raw_usb_file': raw_path.relative_to(root).as_posix(),
                'other_ble_enabled': getattr(source,'environment_enabled',False),
                'other_ble_supported': getattr(source,'environment_supported',False),
                'other_ble': demo.environment_snapshot(), 'legacy_available': include_legacy}

    async def visibility(request):
        control(request)
        try:body=await request.json()
        except ValueError:raise web.HTTPBadRequest(text='Invalid JSON')
        if not isinstance(body,dict) or set(body)!={'enabled'} or type(body['enabled']) is not bool:
            raise web.HTTPBadRequest(text='enabled must be boolean')
        if demo.active() or runtime['solving']:
            raise web.HTTPConflict(text='採樣／計算中不能切換其他BLE，請等待本點結束')
        source.environment_enabled=body['enabled']
        return web.json_response(snapshot())

    async def bootstrap(request):
        return web.json_response({'local': True, 'mode': 'marker', 'control_token': token}, headers={'Cache-Control': 'no-store'})

    async def state(request):
        return web.json_response(snapshot(), headers={'Cache-Control': 'no-store'})

    async def settings_get(request):
        control(request)
        return web.json_response({'revision': demo.rev, 'settings': demo.settings, 'session_id': demo.session['session_id']}, headers={'Cache-Control': 'no-store'})

    async def mutation(request):
        control(request)
        try:
            body = await request.json()
            if not isinstance(body, dict):
                raise ValueError('Expected JSON object')
            if runtime['solving']:
                raise MarkerConflict('正在計算，請稍候')
            async with lock:
                if body.get('session_id') != demo.session['session_id']:
                    raise MarkerConflict('輪次已變更，請重新載入後操作')
                if request.path.endswith('/settings'):
                    if set(body) != {'settings', 'expected_revision', 'session_id'}:
                        raise ValueError('Invalid settings request')
                    demo.save_settings(body['settings'], body['expected_revision'])
                    source.clear()
                elif request.path.endswith('/session'):
                    if set(body) != {'action', 'session_id'} or body['action'] != 'new':
                        raise ValueError('Invalid session action')
                    demo.new_session()
                    source.clear()
                elif request.path.endswith('/sample'):
                    if body.get('action') == 'start' and set(body) == {'action', 'point_id', 'session_id'}:
                        if runtime['input_error']:
                            raise MarkerConflict('接收器尚未就緒：'+runtime['input_error'])
                        source.clear()
                        demo.start_point(body['point_id'],getattr(source,'environment_enabled',False))
                    elif set(body) == {'action', 'session_id'} and body['action'] == 'abort':
                        demo.abort()
                    else:
                        raise ValueError('Invalid sampling action')
            return web.json_response(snapshot())
        except MarkerConflict as error:
            raise web.HTTPConflict(text=str(error))
        except (ValueError, KeyError, TypeError) as error:
            raise web.HTTPBadRequest(text=str(error))
        except OSError:
            raise web.HTTPInsufficientStorage(text='無法保存；舊資料保留，請檢查儲存空間')

    async def solve(request):
        control(request)
        try:
            body = await request.json()
        except ValueError:
            raise web.HTTPBadRequest(text='Invalid JSON')
        if not isinstance(body, dict) or set(body) != {'session_id', 'data_revision'}:
            raise web.HTTPBadRequest(text='Invalid solve request; no Target XY accepted')
        if body['session_id'] != demo.session['session_id'] or body['data_revision'] != demo.session['data_revision']:
            raise web.HTTPConflict(text='輪次或採樣資料已變更，請重新載入')
        if runtime['solving'] or demo.active():
            raise web.HTTPConflict(text='採樣或計算中，請稍候')
        runtime['solving'] = True
        try:
            async with lock:
                if body['session_id'] != demo.session['session_id'] or body['data_revision'] != demo.session['data_revision']:
                    raise MarkerConflict('輪次或採樣資料已變更')
                result = await asyncio.to_thread(demo.solve)
            return web.json_response(result)
        except MarkerConflict as error:
            raise web.HTTPConflict(text=str(error))
        except (ValueError, TypeError, KeyError) as error:
            raise web.HTTPBadRequest(text=str(error))
        except OSError:
            raise web.HTTPInsufficientStorage(text='無法保存解算結果')
        finally:
            runtime['solving'] = False

    async def results(request):
        return web.json_response(demo.results)

    async def export(request):
        control(request)
        try:
            async with lock:
                payload = demo.export()
            return web.Response(body=payload, content_type='application/zip', headers={
                'Content-Disposition': f'attachment; filename="marker-{demo.session["session_id"]}.zip"'})
        except MarkerConflict as error:
            raise web.HTTPConflict(text=str(error))

    async def loop():
        try:
            await source.start()
        except Exception as error:
            runtime['startup_error'] = f'USB啟動失敗：{type(error).__name__}，請檢查serial套件與權限'
        while True:
            try:
                async with lock:
                    runtime['input_error'] = runtime['startup_error'] or source.error
                    demo.tick()
                    if runtime['input_error'] and demo.active():
                        demo.abort('接收器錯誤，本次不納入：'+runtime['input_error'])
                    batch = source.sample() if not runtime['startup_error'] else None
                    if batch is not None:
                        shared.pending=batch
                        demo.ingest(batch)
                    ambient=getattr(source,'environment_sample',lambda:[])()
                    if getattr(source,'environment_enabled',False):
                        for event in ambient:
                            if abs(event['timestamp']-demo.clock.time())<=2:
                                demo.ingest_environment(event)
            except (OSError, ValueError) as error:
                runtime['input_error'] = '觀測／保存失敗：'+str(error)
                demo.error = runtime['input_error']
                with contextlib.suppress(OSError):
                    demo.abort(runtime['input_error'])
            await asyncio.sleep(.25)

    async def lifecycle(application):
        task = asyncio.create_task(loop())
        yield
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
        await source.stop()
        demo.abort('服務停止，本次未完成採樣不納入')

    app.cleanup_ctx.append(lifecycle)
    app.router.add_get('/api/bootstrap', bootstrap)
    app.router.add_get('/api/state', state)
    app.router.add_get('/api/marker/state', state)
    app.router.add_get('/api/marker/settings', settings_get)
    app.router.add_post('/api/marker/settings', mutation)
    app.router.add_post('/api/marker/session', mutation)
    app.router.add_post('/api/marker/sample', mutation)
    app.router.add_post('/api/marker/solve', solve)
    app.router.add_get('/api/marker/results', results)
    app.router.add_post('/api/marker/visibility', visibility)
    app.router.add_get('/api/marker/export', export)
    if include_legacy:
        from .server import create_app
        legacy=create_app(config,root,mode='serial',config_path=legacy_config_path,
                          serial_port=serial_port,source_override=shared)
        app.add_subapp('/legacy',legacy)
    dist = root/'web/dist'
    if (dist/'marker.html').is_file():
        async def page(request):
            return web.FileResponse(dist/'marker.html')
        app.router.add_get('/', page)
        app.router.add_get('/marker.html', page)
        app.router.add_get('/index.html', page)
        app.router.add_get('/marker.css', lambda request: web.FileResponse(dist/'marker.css'))
        if (dist/'assets').is_dir():
            app.router.add_static('/assets', dist/'assets', show_index=False)
    return app
