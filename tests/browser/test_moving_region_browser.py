"""Native moving-target covariance is rendered without static RSSI solving."""
import asyncio,json
from pathlib import Path
from aiohttp import web
import pytest
from test_site_settings_browser import HeadlessBrowser,_find_chromium_binary,_free_port
ROOT=Path(__file__).resolve().parents[2]

def test_import_native_ellipse_prediction_and_loss(tmp_path):
    binary=_find_chromium_binary()
    if not binary:pytest.skip('Chromium unavailable')
    replay=ROOT/'examples/moving-target/fixture/example-replay.json'
    bad=json.loads(replay.read_text(encoding='utf-8'));bad['frames'][0]['devices'][0]['uncertainty']['covariance_xy_m2']=[[1,2],[2,1]]
    invalid=tmp_path/'bad.json';invalid.write_text(json.dumps(bad),encoding='utf-8')
    async def scenario():
        app=web.Application();app.router.add_static('/',ROOT/'web/dist',show_index=True);runner=web.AppRunner(app);await runner.setup();port=_free_port();await web.TCPSite(runner,'127.0.0.1',port).start()
        try:
            async with HeadlessBrowser(binary,tmp_path/'moving-profile') as browser:
                p=await browser.new_page(f'http://127.0.0.1:{port}/index.html')
                await p.wait_until("document.getElementById('flight-slider')?.max==='339'")
                async def upload(file):
                    await p.send('DOM.enable');doc=await p.send('DOM.getDocument');el=await p.send('DOM.querySelector',{'nodeId':doc['root']['nodeId'],'selector':'#flight-file'})
                    await p.send('DOM.setFileInputFiles',{'nodeId':el['nodeId'],'files':[str(file)]})
                await upload(replay)
                await p.wait_until("document.getElementById('flight-slider').max==='3'")
                assert await p.eval("document.getElementById('flight-supplement').disabled&&!document.getElementById('flight-supplement').checked")
                assert await p.eval("document.querySelector('#flight-map [data-region-source=estimator]')!==null")
                assert '原定位器協方差' in await p.eval("document.getElementById('flight-detail').textContent")
                assert '95.0%' in await p.eval("document.getElementById('flight-detail').textContent")
                assert '尚未偵測' in await p.eval("document.querySelector('#flight-targets [data-device=T02]').textContent")
                first=await p.eval("document.querySelector('#flight-map [data-model-region]').getAttribute('d')")
                await p.eval("document.getElementById('flight-slider').value='1';document.getElementById('flight-slider').dispatchEvent(new Event('input'));document.getElementById('flight-map-mode').value='2d';document.getElementById('flight-map-mode').dispatchEvent(new Event('change'))")
                await p.wait_until("document.getElementById('flight-map-2d').dataset.regionCount==='1'")
                assert first!=await p.eval("document.querySelector('#flight-map [data-model-region]').getAttribute('d')")
                assert '運動預測' in await p.eval("document.getElementById('flight-detail').textContent")
                assert '最近量測更新距今2.0秒' in await p.eval("document.getElementById('flight-detail').textContent")
                await p.eval("document.getElementById('flight-slider').value='3';document.getElementById('flight-slider').dispatchEvent(new Event('input'))")
                assert await p.eval("document.getElementById('flight-map-2d').dataset.regionCount==='0'")
                assert '失去追蹤' in await p.eval("document.getElementById('flight-detail').textContent")
                assert '最近量測更新距今6.0秒' in await p.eval("document.getElementById('flight-detail').textContent")
                await upload(invalid);await p.wait_until("document.getElementById('app-notice').classList.contains('error')")
                assert await p.eval("document.getElementById('flight-slider').max==='3'")
                assert not p.exceptions,p.exceptions
                await p.close()
        finally:await runner.cleanup()
    asyncio.run(scenario())
