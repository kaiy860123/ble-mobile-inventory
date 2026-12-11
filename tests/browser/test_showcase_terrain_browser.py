"""3D layers and member replay still operate when external map services are offline."""
import asyncio
import json
from pathlib import Path
from aiohttp import web
import pytest
from test_site_settings_browser import HeadlessBrowser,_find_chromium_binary,_free_port
ROOT=Path(__file__).resolve().parents[2]

def test_team_replay_coordinates_regions_and_3d_map(tmp_path):
    binary=_find_chromium_binary()
    if not binary:pytest.skip('Chromium unavailable')
    async def scenario():
        app=web.Application();app.router.add_static('/',ROOT/'web/dist',show_index=True)
        runner=web.AppRunner(app);await runner.setup();port=_free_port();await web.TCPSite(runner,'127.0.0.1',port).start()
        try:
            async with HeadlessBrowser(binary,tmp_path/'terrain-profile') as browser:
                p=await browser.new_page('about:blank')
                # Exercise provider-outage handling; no provider uptime requirement in CI.
                # MapLibre/WebGL, local replay data, geometry and controls remain real.
                await p.send('Network.enable');await p.send('Network.setBlockedURLs',{'urls':['https://wmts.nlsc.gov.tw/*','https://s3.amazonaws.com/elevation-tiles-prod/*']})
                await p.send('Page.navigate',{'url':f'http://127.0.0.1:{port}/index.html'})
                await p.wait_until("document.getElementById('flight-data-source')?.value==='team'&&document.querySelectorAll('#flight-targets button').length===6")
                assert await p.eval("document.getElementById('flight-slider').max==='339'")
                assert await p.eval("!document.getElementById('flight-supplement').checked")
                await p.wait_until("document.getElementById('flight-source').textContent.includes('匯入Gazebo')")
                await p.eval("document.getElementById('flight-slider').value='40';document.getElementById('flight-slider').dispatchEvent(new Event('input'))")
                await p.wait_until("document.querySelectorAll('#flight-targets button').length===6")
                assert '23.4507511' in await p.eval("document.querySelector('#flight-targets [data-device=T01] .target-coordinates').textContent")
                assert '16.92' not in await p.eval("document.querySelector('#flight-targets [data-device=T01] .target-coordinates').textContent")
                assert await p.eval("document.querySelectorAll('#flight-map [data-model-region]').length===0")
                await p.eval("document.getElementById('flight-supplement').click()")
                assert '506.0 m²' in await p.eval("document.querySelector('#flight-targets [data-device=T01]').textContent")
                assert '23.4507511' in await p.eval("document.getElementById('flight-detail').textContent")
                assert '補充模型MAP' in await p.eval("document.getElementById('flight-detail').textContent")
                # A terrain-capable browser should build all six markers despite provider outage.
                await p.wait_until("document.querySelectorAll('#flight-map-3d [data-geo-target]').length===6 || document.getElementById('flight-map-mode').value==='2d'",timeout=20)
                if await p.eval("document.getElementById('flight-map-mode').value==='3d'"):
                    assert await p.eval("document.getElementById('flight-map-3d').dataset.mapReady==='true'")
                    assert await p.eval("Number(document.getElementById('flight-map-3d').dataset.regionCount)>0")
                    assert await p.eval("document.getElementById('flight-map').hasAttribute('hidden')")
                    await p.eval("document.querySelector('#flight-map-3d [data-geo-target=T03]').click()")
                    assert await p.eval("document.querySelector('#flight-targets [data-device=T03]').getAttribute('aria-pressed')==='true'")
                await p.eval("document.querySelector('#flight-targets [data-device=T01]').click();document.getElementById('flight-supplement').click()")
                assert await p.eval("document.querySelectorAll('#flight-map [data-model-region]').length===0")
                assert '16.92' in await p.eval("document.getElementById('flight-detail').textContent")
                await p.eval("document.getElementById('flight-slider').value='339';document.getElementById('flight-slider').dispatchEvent(new Event('input'))")
                assert '最後位置／過期' in await p.eval("document.querySelector('#flight-targets [data-device=T01]').textContent")
                assert await p.eval("document.querySelectorAll('#flight-map [data-model-region]').length===0")
                await p.eval("document.getElementById('flight-map-mode').value='2d';document.getElementById('flight-map-mode').dispatchEvent(new Event('change'))")
                await p.wait_until("document.getElementById('flight-map-2d').dataset.targetCount==='6'")
                assert await p.eval("document.getElementById('flight-map').hasAttribute('hidden')&&!document.getElementById('flight-map-2d').hidden&&document.getElementById('flight-map-3d').hidden")
                assert await p.eval("document.querySelectorAll('#flight-map-2d [data-flat-target]').length===6")
                await p.eval("document.getElementById('flight-reset').click()")
                assert await p.eval("document.getElementById('flight-slider').max==='339'&&document.getElementById('flight-data-source').value==='team'")
                await p.eval("document.getElementById('flight-map-mode').value='local';document.getElementById('flight-map-mode').dispatchEvent(new Event('change'))")
                assert await p.eval("!document.getElementById('flight-map').hasAttribute('hidden')&&document.getElementById('flight-map-2d').hidden&&document.getElementById('flight-map-3d').hidden")
                await p.send('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
                assert await p.eval('document.documentElement.scrollWidth-innerWidth<=2')
                assert not p.exceptions,p.exceptions
                await p.close()
        finally:await runner.cleanup()
    asyncio.run(scenario())

def test_default_load_failure_race_and_webgl_fallback_preserve_real_map(tmp_path):
    binary=_find_chromium_binary()
    if not binary:pytest.skip('Chromium unavailable')
    raw=json.loads((ROOT/'web/public/replays/team-chiayi.json').read_text(encoding='utf-8'))
    # Deliberately conflicting Local coordinates: WGS84 must determine the display.
    one={**raw,'frames':[json.loads(json.dumps(raw['frames'][40]))]}
    one['frames'][0]['site']['georeference']=None
    for d in one['frames'][0]['devices']:
        if d['position']:d['position']['x_m']=999999;d['position']['y_m']=-999999
    replay=tmp_path/'wgs-only-reference.json';replay.write_text(json.dumps(one),encoding='utf-8')
    async def scenario():
        state={'fail':True,'delay':0}
        async def team(_request):
            await asyncio.sleep(state['delay'])
            if state['fail']:return web.Response(status=503)
            return web.json_response(raw)
        app=web.Application();app.router.add_get('/replays/team-chiayi.json',team);app.router.add_static('/',ROOT/'web/dist',show_index=True)
        runner=web.AppRunner(app);await runner.setup();port=_free_port();await web.TCPSite(runner,'127.0.0.1',port).start()
        try:
            async with HeadlessBrowser(binary,tmp_path/'fallback-profile') as browser:
                p=await browser.new_page('about:blank')
                await p.send('Page.addScriptToEvaluateOnNewDocument',{'source':"const originalContext=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(kind,...args){return String(kind).includes('webgl')?null:originalContext.call(this,kind,...args)};"})
                await p.send('Network.enable');await p.send('Network.setBlockedURLs',{'urls':['https://wmts.nlsc.gov.tw/*','https://s3.amazonaws.com/elevation-tiles-prod/*']})
                await p.send('Page.navigate',{'url':f'http://127.0.0.1:{port}/index.html'})
                await p.wait_until("document.getElementById('flight-source')?.textContent.includes('載入失敗')")
                assert await p.eval("document.getElementById('flight-data-source').value==='team'&&document.getElementById('flight-play').disabled")
                await p.eval("document.getElementById('flight-data-source').value='synthetic';document.getElementById('flight-data-source').dispatchEvent(new Event('change'))")
                await p.wait_until("document.querySelectorAll('#flight-targets button').length===12")
                state.update(fail=False,delay=.4)
                await p.eval("document.getElementById('flight-load-team').click();document.getElementById('flight-data-source').value='synthetic';document.getElementById('flight-data-source').dispatchEvent(new Event('change'))")
                await asyncio.sleep(.6)
                assert await p.eval("document.getElementById('flight-data-source').value==='synthetic'&&document.getElementById('flight-slider').max==='49'")
                await p.eval("document.getElementById('flight-load-team').click()")
                await p.wait_until("document.getElementById('flight-data-source').value==='team'&&document.getElementById('flight-slider').max==='339'")
                await p.eval("document.getElementById('flight-slider').value='40';document.getElementById('flight-slider').dispatchEvent(new Event('input'))")
                await p.wait_until("document.getElementById('flight-map-mode').value==='2d'&&document.getElementById('flight-map-2d').dataset.targetCount==='6'")
                assert await p.eval("document.getElementById('flight-map').hasAttribute('hidden')")
                await p.send('DOM.enable');doc=await p.send('DOM.getDocument');element=await p.send('DOM.querySelector',{'nodeId':doc['root']['nodeId'],'selector':'#flight-file'})
                await p.send('DOM.setFileInputFiles',{'nodeId':element['nodeId'],'files':[str(replay)]})
                await p.wait_until("document.getElementById('flight-data-source').value==='imported'&&document.getElementById('flight-slider').max==='0'")
                assert await p.eval("document.querySelector('#flight-targets [data-device=T01] .target-coordinates').dataset.coordinateKind==='wgs84'")
                assert '999999' not in await p.eval("document.querySelector('#flight-targets [data-device=T01] .target-coordinates').textContent")
                center=json.loads(await p.eval("document.getElementById('flight-map-2d').dataset.center"));assert abs(center['lat']-23.4508)<.001 and abs(center['lng']-120.2856)<.001
                await p.eval("document.getElementById('flight-reset').click()")
                assert await p.eval("document.getElementById('flight-data-source').value==='imported'")
                assert not p.exceptions,p.exceptions
                await p.close()
        finally:await runner.cleanup()
    asyncio.run(scenario())
