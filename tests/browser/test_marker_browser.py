"""Real Chromium UI and real marker backend; synthetic radio/clock only."""
import asyncio
import base64
import copy
import json
import math
from pathlib import Path
import shutil
import sys
import pytest
from aiohttp import web
from test_site_settings_browser import HeadlessBrowser, _find_chromium_binary, _free_port

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_marker_demo import Clock, settings
from ble_inventory.marker_server import create_marker_app
from ble_inventory.marker_demo import MarkerDemo


def test_marker_full_browser_flow(config, tmp_path):
    binary = _find_chromium_binary()
    if not binary:
        pytest.skip('Chromium/Edge unavailable')
    repo = Path(__file__).resolve().parents[2]
    evidence = repo/'artifacts/marker-browser-qa'
    evidence.mkdir(exist_ok=True)
    assert (repo/'web/dist/marker.html').is_file(), 'Build web first'

    async def scenario():
        root = tmp_path/'project';shutil.copytree(repo/'web/dist', root/'web/dist')
        clock = Clock(); holder = {}; cfg = copy.deepcopy(config);cfg['scanner_id'] = 'S01'
        cfg['devices'] = [d for d in cfg['devices'] if d['id'] != 'T02'] + [
            {'id':'A05','role':'anchor','position':[0,2,1]}, {'id':'A06','role':'anchor','position':[6,2,1]}]
        truths = {'T01': (1.3, 2.2, .8), 'A01': (4.7, 4.4, .8)}
        class Source:
            error = ''
            environment_enabled=False
            environment_supported=True
            def __init__(self,*args):self.seq=0
            async def start(self):pass
            async def stop(self):pass
            def clear(self):pass
            def sample(self):
                clock.advance(1);self.seq+=1
                demo=holder['demo'];visit=demo.active()
                point=next((p for p in demo.settings['points'] if visit and p['id']==visit['point_id']),None)
                q=(point['x_m'],point['y_m'],point['z_m']) if point else (0,0,1)
                obs=[{'device_id':key,'rssi_dbm':-60-20*math.log10(max(.1,math.dist(q,t)))} for key,t in truths.items()]
                return {'schema_version':'1.0','source':'physical','scanner_id':'S01','sequence':self.seq,'timestamp':clock.time(),'observations':obs}
            def environment_sample(self):
                if not self.environment_enabled:return []
                demo=holder['demo'];visit=demo.active()
                q=next((p for p in demo.settings['points'] if visit and p['id']==visit['point_id']),None)
                pos=(q['x_m'],q['y_m'],q['z_m']) if q else (0,0,1)
                return [{'id':'BLE_123456abcdef','rssi_dbm':-60-20*math.log10(max(.1,math.dist(pos,(4.7,1.8,1.)))),'timestamp':clock.time()}]
        app=create_marker_app(cfg,root,'fake',Source,clock,include_legacy=True)
        holder['demo']=next(v for v in app.values() if isinstance(v,MarkerDemo))
        runner=web.AppRunner(app);await runner.setup();port=_free_port();await web.TCPSite(runner,'127.0.0.1',port).start()
        pages=[]
        try:
            async with HeadlessBrowser(binary,tmp_path/'profile') as browser:
                page=await browser.new_page(f'http://127.0.0.1:{port}/');pages.append(page)
                await page.wait_until("document.getElementById('connection').textContent==='現場已連線'")
                assert await page.eval("document.querySelector('.mode-tabs a[href=\"./legacy/\"]')!==null")
                await page.eval("document.getElementById('show-other-ble').click()")
                await page.wait_until("document.getElementById('other-ble-status').textContent.includes('假設靜止')")
                assert await page.eval("document.getElementById('sample-start').disabled")
                await page.eval("document.getElementById('settings-open').click()")
                await page.wait_until("document.getElementById('settings-dialog').open")
                await page.eval("document.getElementById('sampling-preset').value='5';document.getElementById('sampling-preset').dispatchEvent(new Event('change'))")
                assert await page.eval("document.getElementById('m-duration_s').value==='5' && document.getElementById('m-min_valid_seconds').value==='4'")
                await page.eval("document.getElementById('sampling-preset').value='auto';document.getElementById('sampling-preset').dispatchEvent(new Event('change'))")
                assert await page.eval("document.getElementById('sampling-mode').value==='auto' && document.getElementById('m-duration_s').value==='10'")
                s=settings();s.update(duration_s=12.,settle_s=0.,skip_end_s=0.,model_note='合成UI驗證，非實機定位結果')
                # Fill actual form, never bypass the UI save operation.
                await page.eval('''(() => {
                    const s='''+json.dumps(s)+''';
                    ['xmin','ymin','xmax','ymax'].forEach((k,i)=>document.getElementById('m-'+k).value=s.bounds_m[i]);
                    for (const k of ['grid_m','target_height_m','n','sigma_db','region_mass','duration_s','settle_s','skip_end_s']) document.getElementById('m-'+k).value=s[k];
                    for(const p of s.points)for(const axis of ['x_m','y_m','z_m'])document.getElementById(p.id+'-'+axis).value=p[axis];
                    document.getElementById('model-note').value=s.model_note;
                    document.getElementById('survey-confirmed').checked=true;
                    document.getElementById('settings-save').click();
                })()''')
                await page.wait_until("!document.getElementById('settings-dialog').open")
                # Stale second tab / forbidden geometry is tested through the API suite.
                for i in range(1,13):
                    point=f'P{i:02}'
                    await page.wait_until("!document.getElementById('sample-start').disabled")
                    await page.eval(f"document.querySelector('[data-point={point}]').click();document.getElementById('sample-start').click()")
                    await page.wait_until(f"document.getElementById('completed').textContent==='{i} / 12'",timeout=12)
                await page.eval("document.getElementById('solve').click()")
                await page.wait_until("document.getElementById('region-detail').textContent.includes('候選面積')",timeout=15)
                assert await page.eval("document.querySelectorAll('#marker-map path').length")>=1
                assert await page.eval("document.getElementById('beacon-rows').textContent.includes('T01')")
                assert await page.eval("document.getElementById('beacon-rows').textContent.includes('BLE_123456abcdef')")
                await page.eval("Array.from(document.querySelectorAll('#beacon-rows tr')).find(r=>r.textContent.includes('BLE_123456abcdef')).click()")
                await page.wait_until("document.getElementById('region-detail').textContent.includes('BLE_123456abcdef') && document.getElementById('region-detail').textContent.includes('候選面積')")
                assert holder['demo'].results['unknown_beacon_XY_used'] is False
                await page.eval("document.getElementById('export-session').click()")
                await page.wait_until("document.getElementById('notice').textContent.includes('已匯出')")
                metrics=await page.send('Page.getLayoutMetrics')
                size=metrics['cssContentSize'];image=await page.send('Page.captureScreenshot',{'format':'png','captureBeyondViewport':True,'clip':{'x':0,'y':0,'width':size['width'],'height':size['height'],'scale':1}})
                (evidence/'desktop-synthetic.png').write_bytes(base64.b64decode(image['data']))
                # Reload restores completed points and matching results.
                await page.send('Page.reload')
                await page.wait_until("document.getElementById('completed').textContent==='12 / 12'")
                await page.wait_until("document.getElementById('region-detail').textContent.includes('候選面積')")
                await page.send('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
                await page.eval("document.getElementById('settings-open').click()")
                await page.wait_until("document.getElementById('settings-dialog').open")
                measure=await page.eval("({width:innerWidth,dialog:document.getElementById('settings-dialog').getBoundingClientRect().width,overflow:document.documentElement.scrollWidth-innerWidth})")
                assert measure['dialog']<=measure['width'] and measure['overflow']<=2,measure
                mobile=await page.send('Page.captureScreenshot',{'format':'png'})
                (evidence/'mobile-settings.png').write_bytes(base64.b64decode(mobile['data']))
                await page.send('Input.dispatchKeyEvent',{'type':'keyDown','key':'Escape','code':'Escape','windowsVirtualKeyCode':27})
                await page.send('Input.dispatchKeyEvent',{'type':'keyUp','key':'Escape','code':'Escape','windowsVirtualKeyCode':27})
                await page.wait_until("!document.getElementById('settings-dialog').open")
                assert not page.exceptions,page.exceptions
                await page.send('Emulation.clearDeviceMetricsOverride')
                await page.send('Page.navigate',{'url':f'http://127.0.0.1:{port}/legacy/'})
                await page.wait_until("document.querySelector('nav[aria-label=\"專題分頁\"] a[href=\"/\"]')!==null")
                assert await page.eval("document.body.textContent.includes('定位指揮台／任務回放')")
                (evidence/'verification.json').write_text(json.dumps({'source':'synthetic radio and accelerated clock; real Chromium and marker backend','all_12_points_via_UI':True,'settings_saved_via_UI':True,'region_rendered':True,'export_button_clicked':True,'reload_restored':True,'mobile_metrics':measure,'uncaught_JS_exceptions':page.exceptions,'physical_accuracy_test':False},indent=2),encoding='utf-8')
                for p in pages:await p.close()
        finally:await runner.cleanup()
    asyncio.run(scenario())
