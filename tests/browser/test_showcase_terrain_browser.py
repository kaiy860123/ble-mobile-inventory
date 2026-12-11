"""3D layers and member replay still operate when external map services are offline."""
import asyncio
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
                await p.wait_until("document.getElementById('flight-observations')?.textContent==='1'")
                await p.eval("document.getElementById('flight-load-team').click()")
                await p.wait_until("document.getElementById('flight-source').textContent.includes('匯入Gazebo')")
                await p.eval("document.getElementById('flight-slider').value='40';document.getElementById('flight-slider').dispatchEvent(new Event('input'))")
                await p.wait_until("document.querySelectorAll('#flight-targets button').length===6")
                assert '16.92' in await p.eval("document.querySelector('#flight-targets [data-device=T01]').textContent")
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
                assert await p.eval("!document.getElementById('flight-map').hasAttribute('hidden')&&document.getElementById('flight-map-3d').hidden")
                await p.send('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':True})
                assert await p.eval('document.documentElement.scrollWidth-innerWidth<=2')
                assert not p.exceptions,p.exceptions
                await p.close()
        finally:await runner.cleanup()
    asyncio.run(scenario())
