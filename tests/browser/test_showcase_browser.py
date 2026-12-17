"""Static GitHub Pages flow: all data computed in browser, no RPi API."""
import asyncio,base64,json,subprocess,sys
from pathlib import Path
from aiohttp import web
import pytest
from test_site_settings_browser import HeadlessBrowser,_find_chromium_binary,_free_port
from ble_inventory.gazebo_replay import convert
ROOT=Path(__file__).resolve().parents[2]

def test_static_showcase_flight_and_12_point_other_BLE(tmp_path):
    binary=_find_chromium_binary()
    if not binary:pytest.skip('Chromium unavailable')
    assert (ROOT/'web/dist/assets/showcase.js').exists(),'Build web first'
    evidence=ROOT/'artifacts/showcase-browser';evidence.mkdir(parents=True,exist_ok=True)
    recording=tmp_path/'gazebo-recording'
    subprocess.run([sys.executable,str(ROOT/'examples/gazebo-web/generate-example.py'),'--output',str(recording)],check=True,capture_output=True)
    replay=tmp_path/'import.json';replay.write_text(json.dumps(convert(json.loads((recording/'metadata.json').read_text(encoding='utf-8')),[json.loads(l) for l in (recording/'snapshots.jsonl').read_text(encoding='utf-8').splitlines()])),encoding='utf-8')

    async def scenario():
        requests=[]
        @web.middleware
        async def record(request,handler):requests.append(request.path);return await handler(request)
        app=web.Application(middlewares=[record]);app.router.add_static('/',ROOT/'web/dist',show_index=True)
        runner=web.AppRunner(app);await runner.setup();port=_free_port();await web.TCPSite(runner,'127.0.0.1',port).start()
        async def capture(page,name):
            size=(await page.send('Page.getLayoutMetrics'))['cssContentSize']
            img=await page.send('Page.captureScreenshot',{'format':'png','captureBeyondViewport':True,'clip':{'x':0,'y':0,'width':size['width'],'height':size['height'],'scale':1}})
            (evidence/name).write_bytes(base64.b64decode(img['data']))
        try:
            async with HeadlessBrowser(binary,tmp_path/'profile') as browser:
                p=await browser.new_page(f'http://127.0.0.1:{port}/index.html')
                await p.wait_until("document.getElementById('flight-data-source')?.value==='team'&&document.querySelectorAll('#flight-targets button').length===6")
                assert await p.eval("!document.getElementById('flight-supplement').checked")
                await p.eval("document.getElementById('flight-data-source').value='synthetic';document.getElementById('flight-data-source').dispatchEvent(new Event('change'))")
                await p.wait_until("document.getElementById('flight-observations')?.textContent==='1'")
                await p.eval('document.fonts.ready')
                assert await p.eval("Array.from(document.fonts).some(f=>f.family.includes('Noto Sans TC')&&f.status==='loaded')")
                assert '非Gazebo實際紀錄' in await p.eval("document.getElementById('flight-source').textContent")
                await p.eval("document.getElementById('flight-play').click()")
                await p.wait_until("Number(document.getElementById('flight-slider').value)>0")
                await p.eval("document.getElementById('flight-play').click();document.getElementById('flight-slider').value='25';document.getElementById('flight-slider').dispatchEvent(new Event('input'))")
                assert await p.eval("document.querySelector('#flight-map [data-model-region]')!==null")
                await capture(p,'gazebo-desktop.png')
                # Imported Gazebo-format output is preserved, with no invented region.
                await p.send('DOM.enable');doc=await p.send('DOM.getDocument')
                element=await p.send('DOM.querySelector',{'nodeId':doc['root']['nodeId'],'selector':'#flight-file'})
                await p.send('DOM.setFileInputFiles',{'nodeId':element['nodeId'],'files':[str(replay)]})
                await p.wait_until("document.getElementById('flight-source').textContent.includes('匯入合成接線紀錄')")
                await p.eval("document.getElementById('flight-slider').value='7';document.getElementById('flight-slider').dispatchEvent(new Event('input'))")
                assert '8.00／7.00 m' in await p.eval("document.getElementById('flight-detail').textContent")
                assert await p.eval("document.querySelector('#flight-map [data-model-region]')===null")
                await p.eval("document.getElementById('flight-slider').value='19';document.getElementById('flight-slider').dispatchEvent(new Event('input'))")
                assert '最後紀錄' in await p.eval("document.getElementById('flight-detail').textContent")
                # Switch within the same shell, then capture with the real controls.
                await p.eval("document.getElementById('tab-classroom').click();document.getElementById('class-preset').value='original';document.getElementById('class-preset').dispatchEvent(new Event('change'));document.getElementById('class-duration').value='5';document.getElementById('class-duration').dispatchEvent(new Event('change'));document.getElementById('class-speed').value='10';document.getElementById('class-speed').dispatchEvent(new Event('change'));document.getElementById('class-sample').click()")
                await p.wait_until("document.getElementById('class-progress').value>=1")
                await p.eval("document.getElementById('class-pause').click()")
                before=await p.eval("document.getElementById('class-progress').value");await asyncio.sleep(.25)
                assert await p.eval("document.getElementById('class-progress').value")==before
                assert await p.eval("!document.getElementById('class-reset').disabled")
                await p.eval("document.getElementById('class-auto').click()")
                await p.wait_until("document.getElementById('class-completed').textContent==='12 / 12'",timeout=25)
                assert await p.eval("document.getElementById('class-located').textContent==='10 / 10'")
                await p.eval("document.querySelector('#class-targets [data-device=\"BLE_6e12a4c873b0\"]').click()")
                assert await p.eval("document.querySelector('#class-map [data-model-region]')!==null")
                assert '候選面積' in await p.eval("document.getElementById('class-detail').textContent")
                assert await p.eval("document.querySelectorAll('#class-rssi-rows tr').length")==12
                assert 'dBm' in await p.eval("document.getElementById('class-rssi-rows').textContent")
                region=await p.eval("document.querySelector('#class-map [data-model-region]').getAttribute('d')")
                await p.eval("document.getElementById('class-truth').click()")
                assert await p.eval("document.querySelectorAll('#class-map [data-evaluation-truth]').length")==10
                assert region==await p.eval("document.querySelector('#class-map [data-model-region]').getAttribute('d')")
                await capture(p,'classroom-desktop.png')
                await p.send('Page.setDownloadBehavior',{'behavior':'allow','downloadPath':str(tmp_path/'downloads')})
                await p.eval("document.getElementById('class-export').click()")
                download=tmp_path/'downloads/sar-classroom-simulation.json'
                for _ in range(30):
                    if download.exists():break
                    await asyncio.sleep(.1)
                data=json.loads(download.read_text());assert data['source']=='simulation' and data['truth_used_by_solver'] is False
                assert len(data['estimates'])==10 and not any('truth'==k or k=='evaluation_truth' for k in data)
                assert len([v for v in data['visits'] if v['status']=='complete'])==12
                await p.send('Page.reload');await p.wait_until("document.getElementById('class-completed')?.textContent==='12 / 12' && document.getElementById('tab-classroom')?.getAttribute('aria-selected')==='true'")
                await p.eval('document.fonts.ready')
                await p.send('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
                metrics=await p.eval("({width:innerWidth,overflow:document.documentElement.scrollWidth-innerWidth})")
                assert metrics['overflow']<=2,metrics
                await capture(p,'classroom-mobile.png')
                await p.eval("document.getElementById('class-settings').click()")
                await p.wait_until("document.getElementById('class-settings-dialog').open")
                assert await p.eval("document.getElementById('class-settings-dialog').getBoundingClientRect().width<=innerWidth")
                await p.eval("document.getElementById('setting-height').value='1.2';document.querySelector('#class-settings-form button[type=submit]').click()")
                await p.wait_until("document.getElementById('class-completed').textContent==='0 / 12'")
                assert '1.2m' in await p.eval("document.getElementById('class-assumptions').textContent")
                await p.eval("document.getElementById('class-other').click()")
                assert await p.eval("document.querySelectorAll('#class-targets button').length")==2
                await p.eval("document.getElementById('class-blocked').click()")
                assert await p.eval("document.getElementById('class-blocked').checked")
                await p.eval("document.getElementById('footer-method').click()")
                assert await p.eval("document.getElementById('method-dialog').open")
                assert 'P1' in await p.eval("document.getElementById('method-dialog').textContent")
                assert not p.exceptions,p.exceptions
                assert not any(path.startswith('/api') or '/api/' in path for path in requests),requests
                assert await p.eval("performance.getEntriesByType('resource').every(r=>new URL(r.name).origin===location.origin||['wmts.nlsc.gov.tw','s3.amazonaws.com'].includes(new URL(r.name).hostname))")
                (evidence/'verification.json').write_text(json.dumps({'source':'browser-synthetic, real DOM controls; no RPi','flight_play_seek_import':True,'classroom_all_12':True,'non_XIAO_estimates_and_regions':True,'pause_resume':True,'truth_not_used_by_solver':True,'export_and_reload':True,'settings_and_filters':True,'CJK_self_hosted_font_loaded':True,'mobile_metrics':metrics,'RPi_API_requests':0,'JS_exceptions':p.exceptions},indent=2),encoding='utf-8')
                await p.close()
        finally:await runner.cleanup()
    asyncio.run(scenario())
