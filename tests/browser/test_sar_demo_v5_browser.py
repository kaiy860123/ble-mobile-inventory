"""Public rehearsal. Verify UI gestures on live clocks without a receiver or map service."""
import asyncio
import base64
import json
from pathlib import Path

import pytest
from aiohttp import web
from test_site_settings_browser import HeadlessBrowser, _find_chromium_binary, _free_port

ROOT = Path(__file__).resolve().parents[2]


async def capture(p, target):
    await p.eval("document.fonts.ready.then(()=>true)")
    await p.eval("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(1))))")
    data = await p.send("Page.captureScreenshot", {"format":"png"})
    target.write_bytes(base64.b64decode(data["data"]))
    assert await p.eval("document.documentElement.scrollWidth-innerWidth<=2"),target.name


async def position(p, w, h):
    await p.send("Emulation.setDeviceMetricsOverride",
                 dict(width=w,height=h,deviceScaleFactor=1,mobile=w<600))
    await p.eval("scrollTo(0,0)")


async def drag_playing(p, mode):
    station = "#flight-map" + ("" if mode=="local" else "-"+mode)
    await p.eval(f"""(()=>{{const s=document.querySelector('#flight-map-mode');s.value='{mode}';
                     s.dispatchEvent(new Event('change'))}})()""")
    await p.wait_until(f"""!document.querySelector('{station}').hasAttribute('hidden')
        && !!document.querySelector('{station} [data-aircraft=quadrotor]')
        && !!document.querySelector('{station}').dataset.center""",timeout=30)
    await p.eval(f"document.querySelector('{station}').scrollIntoView({{block:'center'}})")
    await asyncio.sleep(.25)
    center=f"document.querySelector('{station}').dataset.center"
    initial=await p.eval(center)
    start=await p.eval("+document.querySelector('#flight-slider').value")
    x,y=await p.eval(f"""(()=>{{const r=document.querySelector('{station}').getBoundingClientRect();
        return [Math.round(r.x+r.width*.27),Math.round(r.y+r.height*.4)]}})()""")
    await p.eval("document.querySelector('#flight-speed').value='5';document.querySelector('#flight-play').click()")
    await p.send("Input.dispatchMouseEvent",dict(type="mousePressed",button="left",buttons=1,x=x,y=y,clickCount=1))
    for i in range(1,9):
        await p.send("Input.dispatchMouseEvent",dict(type="mouseMoved",button="left",buttons=1,x=x+14*i,y=y+4*i))
        await asyncio.sleep(.065)
    await asyncio.sleep(.12)
    await p.send("Input.dispatchMouseEvent",dict(type="mouseReleased",button="left",buttons=0,x=x+112,y=y+32,clickCount=1))
    await p.wait_until(f"{center}!=={json.dumps(initial)}",timeout=10)
    await p.wait_until(f"+document.querySelector('#flight-slider').value>{start+2}",timeout=12)
    await asyncio.sleep(.55)
    after=await p.eval(center)
    # Pause and observe on the same event-loop turn. An intervening playback
    # tick is valid until the click handler has actually cancelled the timer.
    frame=await p.eval("document.querySelector('#flight-play').click(); +document.querySelector('#flight-slider').value")
    assert frame >= start+3
    assert initial!=after,(mode,initial,after)
    assert await p.eval("document.querySelector('#flight-play').textContent.includes('繼續')")
    await p.eval("document.querySelector('#flight-recenter').click()")
    await p.wait_until(f"{center}!=={json.dumps(after)}",timeout=10)
    assert await p.eval("+document.querySelector('#flight-slider').value")==frame
    assert await p.eval("document.querySelector('#flight-play').textContent.includes('繼續')")
    return dict(mode=mode,before=initial,after=after,first=start,last=frame,reset=await p.eval(center))


async def rehearse(p, folder):
    await position(p,1440,1000)
    await p.wait_until("document.querySelector('#class-points [data-point=P01]')!==null")
    assert await p.eval("document.querySelector('#class-preset').value==='v4'")
    assert await p.eval("Array.from(document.querySelectorAll('#class-points button'),b=>b.dataset.point).join()")==(
        "P12,P11,P10,P09,P05,P06,P07,P08,P04,P03,P02,P01")
    assert await p.eval("document.querySelectorAll('#class-anchors button').length") == 3
    await p.eval("document.getElementById('class-speed').value='10'")
    await p.eval("document.getElementById('class-auto').click()")
    await p.wait_until("document.getElementById('class-completed').textContent==='5 / 12'",timeout=15)
    assert await p.eval("!document.querySelector('#class-map [data-target-id]')")
    await p.wait_until("document.querySelector('#class-map')?.dataset.heatmapDevice==='A01'",timeout=15)
    await p.eval("document.querySelector('#class-pause').click()")
    assert await p.eval("document.querySelector('#class-completed').textContent==='6 / 12'")
    first=await p.eval("document.querySelector('#class-map [data-model-region]').getAttribute('d')")
    await p.eval("document.getElementById('class-sample').click()")
    await p.wait_until("document.querySelector('#class-completed').textContent==='7 / 12'")
    assert first!=await p.eval("document.querySelector('#class-map [data-model-region]').getAttribute('d')")
    await p.eval("document.querySelector('#class-auto').click()")
    await p.wait_until("document.getElementById('class-completed').textContent==='12 / 12'",timeout=20)
    assert await p.eval("document.getElementById('class-located').textContent==='11 / 11'")
    assert await p.eval("document.querySelectorAll('#class-map [data-target-id]').length") == 11
    await p.eval("document.querySelector('#class-heat').click()")
    assert not await p.eval("!!document.querySelector('#class-map [data-heatmap-cell]')")
    paths=[]
    for identity in ["A02","BLE_6e12a4c873b0","A01","A03"]:
        selector=f"#class-map [data-target-id='{identity}'] rect"
        xy=await p.eval(f"""(()=>{{const e=document.querySelector("{selector}");e.scrollIntoView({{block:'center'}});
            const b=e.getBoundingClientRect();return [b.x+b.width*.5,b.y+b.height*.5]}})()""")
        for kind in ['mousePressed','mouseReleased']:
            await p.send("Input.dispatchMouseEvent",dict(type=kind,button="left",x=xy[0],y=xy[1],clickCount=1))
        assert await p.eval(f"document.querySelector('#class-map').dataset.heatmapDevice==='{identity}'"),identity
        assert await p.eval(f"document.querySelector('#class-map [data-model-region]').dataset.modelRegion==='{identity}'")
        assert await p.eval("document.querySelector('#class-heat').checked")
        paths.append(await p.eval("document.querySelector('#class-map [data-model-region]').getAttribute('d')"))
    assert len(set(paths))==4
    await p.eval("scrollTo(0,0)")
    await capture(p,folder/"v4-desktop.png")
    await p.eval("document.querySelector('#class-other').click()")
    assert await p.eval("document.querySelectorAll('#class-map [data-target-id]').length") == 3
    assert await p.eval("document.getElementById('class-located').textContent==='3 / 3'")
    await capture(p,folder/"v4-three.png")
    await position(p,390,844)
    await capture(p,folder/"v4-mobile.png")
    await p.eval("document.querySelector('#class-map').scrollIntoView({block:'center'})")
    await capture(p,folder/"v4-mobile-heat.png")
    await p.eval("document.querySelector('#class-other').click()")
    assert await p.eval("document.querySelectorAll('#class-map [data-target-id]').length") == 11


def test_v4_interactive_and_map_cameras(tmp_path):
    binary=_find_chromium_binary()
    if not binary:
        pytest.skip("Chromium unavailable")
    async def run():
        folder=ROOT/'artifacts/sar-v5-checks'
        folder.mkdir(parents=True,exist_ok=True)
        app=web.Application()
        app.router.add_static('/',ROOT/'web/dist')
        runner=web.AppRunner(app)
        await runner.setup()
        port=_free_port()
        await web.TCPSite(runner,'127.0.0.1',port).start()
        try:
            async with HeadlessBrowser(binary,tmp_path/'v4') as browser:
                p=await browser.new_page("about:blank")
                await p.send("Network.enable")
                await p.send("Network.setBlockedURLs",{"urls":["https://wmts.nlsc.gov.tw/*","https://s3.amazonaws.com/elevation-tiles-prod/*"]})
                await position(p,1440,900)
                await p.send("Page.navigate",{"url":f"http://127.0.0.1:{port}/index.html?briefing=1&source=mountain"})
                await p.wait_until("!!document.querySelector('[data-stop=\"720\"]')",timeout=25)
                await p.eval("document.querySelector('[data-stop=\"720\"]').click()")
                await p.wait_until("document.querySelector('#flight-map-3d').dataset.mapReady==='true'||document.querySelector('#flight-map-mode').value==='2d'",timeout=30)
                supported=await p.eval("document.querySelector('#flight-map-mode').value==='3d'")
                modes=(['3d'] if supported else [])+['2d','local']
                records=[]
                for mode in modes:
                    records.append(await drag_playing(p,mode))
                (folder/'pan.json').write_text(json.dumps(records,indent=2),encoding="utf-8")
                await p.eval("document.getElementById('briefing-toggle').click()")
                assert await p.eval("document.getElementById('briefing-toggle').textContent==='放大展示'")
                await p.eval("document.getElementById('flight-load-team').click()")
                await p.wait_until("document.getElementById('flight-slider').max==='339'")
                await p.eval("document.querySelector('#flight-step').click();document.getElementById('briefing-toggle').click()")
                assert await p.eval("document.getElementById('flight-slider').value==='1' && document.querySelector('#flight-data-source').value==='team'")
                await p.eval("document.querySelector('#tab-classroom').click()")
                await rehearse(p,folder)
                assert not p.exceptions,p.exceptions
                assert not await p.eval("performance.getEntriesByType('resource').some(e=>e.name.includes('/api/'))")
                await p.close()
        finally:
            await runner.cleanup()
    asyncio.run(run())
