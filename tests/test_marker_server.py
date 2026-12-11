import asyncio
import copy
import io
import zipfile
import pytest
from aiohttp.test_utils import TestClient, TestServer
from ble_inventory.marker_server import create_marker_app
from ble_inventory.marker_demo import MarkerDemo
from test_marker_demo import Clock, settings, record_point


class QuietSource:
    error = ''
    def __init__(self,*args):pass
    async def start(self):pass
    async def stop(self):pass
    def clear(self):pass
    def sample(self):return None


def test_marker_route_never_constructs_anchor_inventory_solver(config,tmp_path,monkeypatch):
    import ble_inventory.server as server
    def forbidden(*args,**kwargs):raise AssertionError('Anchor inventory solver must not run in marker mode')
    monkeypatch.setattr(server,'InventoryEngine',forbidden)
    app=create_marker_app(config,tmp_path,'fake')
    assert any(isinstance(v,MarkerDemo) for v in app.values())


def test_marker_API_auth_settings_capture_solve_export(config,tmp_path):
    async def scenario():
        clock=Clock();cfg=copy.deepcopy(config);cfg['scanner_id']='S01'
        app=create_marker_app(cfg,tmp_path,'fake',QuietSource,clock)
        demo=next(v for v in app.values() if isinstance(v,MarkerDemo))
        async with TestClient(TestServer(app)) as client:
            boot=await (await client.get('/api/bootstrap')).json()
            headers={'X-Control-Token':boot['control_token']}
            assert boot['mode']=='marker'
            assert (await client.post('/api/marker/visibility',json={'enabled':True})).status==403
            assert (await client.post('/api/marker/visibility',json={'enabled':'yes'},headers=headers)).status==400
            v=await client.post('/api/marker/visibility',json={'enabled':True},headers=headers)
            assert v.status==200 and (await v.json())['other_ble_enabled']
            assert (await client.post('/api/marker/sample',json={})).status==403
            assert (await client.get('/api/marker/settings')).status==403
            assert (await client.post('/api/marker/session',json={},headers={**headers,'Origin':'https://evil.example'})).status==403
            cfg=await (await client.get('/api/marker/settings',headers=headers)).json()
            value=settings();value['beacon_heights_m']={}
            body={'settings':value,'expected_revision':cfg['revision'],'session_id':cfg['session_id']}
            response=await client.post('/api/marker/settings',json=body,headers=headers)
            assert response.status==200,await response.text()
            state=await response.json();sid=state['session_id']
            assert sid!=cfg['session_id']
            assert (await client.post('/api/marker/settings',json=body,headers=headers)).status==409
            assert (await client.post('/api/marker/sample',json={'action':'start','point_id':'P01','session_id':'stale'},headers=headers)).status==409
            response=await client.post('/api/marker/sample',json={'action':'start','point_id':'P01','session_id':sid},headers=headers)
            assert response.status==200
            assert (await client.post('/api/marker/visibility',json={'enabled':False},headers=headers)).status==409
            assert (await client.post('/api/marker/solve',json={'session_id':sid,'data_revision':demo.session['data_revision']},headers=headers)).status==409
            assert (await client.get('/api/marker/export',headers=headers)).status==409
            await client.post('/api/marker/sample',json={'action':'abort','session_id':sid},headers=headers)
            for point in ['P01','P02','P03','P04','P05','P06']:
                record_point(demo,clock,point)
            solved=await client.post('/api/marker/solve',json={'session_id':sid,'data_revision':demo.session['data_revision']},headers=headers)
            assert solved.status==200,await solved.text()
            result=await solved.json()
            assert result['unknown_beacon_XY_used'] is False
            assert next(r for r in result['beacons'] if r['device_id']=='T01')['region']['mass_actual']>=.9
            assert (await client.post('/api/marker/solve',json={'session_id':sid,'data_revision':0},headers=headers)).status==409
            assert (await client.post('/api/marker/solve',json={'session_id':sid,'data_revision':0,'truth':[1,2]},headers=headers)).status==400
            response=await client.get('/api/marker/export',headers=headers)
            with zipfile.ZipFile(io.BytesIO(await response.read())) as z:assert 'P06/rssi.csv' in z.namelist()
            assert (await client.post('/api/observations',json={})).status==404
            status=await (await client.get('/api/state')).json()
            assert status['input_mode']=='marker' and status['scanner']['id']=='S01'
    asyncio.run(scenario())


def test_legacy_tab_shares_single_receiver_and_preserves_routes(config,tmp_path,monkeypatch):
    import ble_inventory.server as server
    constructions=[]
    class Counted(QuietSource):
        def __init__(self,*args):constructions.append(1)
    dist=tmp_path/'web/dist';dist.mkdir(parents=True);(dist/'index.html').write_text('<body>old page</body>')
    app=create_marker_app(config,tmp_path,'fake',Counted,include_legacy=True)
    assert constructions==[1]
    routes=[str(r.resource) for r in app.router.routes()]
    assert any('/legacy/api/settings' in r for r in routes)
    assert any('/legacy/api/ws' in r for r in routes)


def test_legacy_page_and_API_remain_available_with_one_USB_source(config,tmp_path):
    async def scenario():
        import time
        count=[]
        class Source(QuietSource):
            def __init__(self,*args):count.append(1);self.seq=0
            def sample(self):
                self.seq+=1
                return dict(schema_version='1.0',source='physical',scanner_id=config['scanner_id'],timestamp=time.time(),
                            sequence=self.seq,observations=[dict(device_id='T01',rssi_dbm=-65)])
        dist=tmp_path/'web/dist';dist.mkdir(parents=True)
        (dist/'index.html').write_text('<body>original dashboard</body>',encoding='utf-8')
        app=create_marker_app(config,tmp_path,'fake',Source,include_legacy=True)
        async with TestClient(TestServer(app)) as client:
            page=await client.get('/legacy/');text=await page.text()
            assert page.status==200 and 'original dashboard' in text and '教室定位實驗' in text
            boot=await (await client.get('/legacy/api/bootstrap')).json()
            assert boot['mode']=='serial'
            await asyncio.sleep(1.2)
            state=await (await client.get('/legacy/api/state')).json()
            assert state['source']=='physical' and state['counts']['visible']==1
            marker=await (await client.get('/api/marker/state')).json()
            assert marker['points_complete']==[] and marker['counts']['visible']==1
            assert count==[1]
    asyncio.run(scenario())


def test_stale_environment_packets_do_not_abort_project_capture(config,tmp_path):
    async def scenario():
        clock=Clock()
        class Source(QuietSource):
            environment_enabled=True
            def environment_sample(self):return [{'id':'BLE_123456abcdef','rssi_dbm':-70,'timestamp':clock.time()-20}]
        app=create_marker_app(config,tmp_path,'fake',Source,clock)
        demo=next(v for v in app.values() if isinstance(v,MarkerDemo));demo.save_settings(settings(),demo.rev)
        async with TestClient(TestServer(app)):
            demo.start_point('P01');await asyncio.sleep(.35)
            assert demo.active() and not demo.environment_snapshot()
    asyncio.run(scenario())


def test_receiver_error_aborts_capture_instead_of_inventing_missing_RSSI(config,tmp_path):
    async def scenario():
        clock=Clock();app=create_marker_app(config,tmp_path,'fake',QuietSource,clock)
        demo=next(v for v in app.values() if isinstance(v,MarkerDemo))
        demo.save_settings(settings(),demo.rev)
        async with TestClient(TestServer(app)) as client:
            demo.start_point('P01');QuietSource.error='USB unplugged'
            try:
                await asyncio.sleep(.35)
                state=await (await client.get('/api/marker/state')).json()
                assert state['sampling'] is None and state['visits'][-1]['status']=='aborted'
                assert demo.views()['T01']==[]
            finally:QuietSource.error=''
    asyncio.run(scenario())
