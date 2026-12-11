"""Import actual converter output through the real browser file input."""
import asyncio
import base64
import json
from pathlib import Path
import subprocess
import sys

from aiohttp import web
import pytest

from test_site_settings_browser import HeadlessBrowser, _find_chromium_binary, _free_port
from ble_inventory.gazebo_replay import convert

ROOT = Path(__file__).resolve().parents[2]


def test_gazebo_file_import_play_seek_and_stale(tmp_path):
    binary = _find_chromium_binary()
    if not binary:
        pytest.skip('Chromium/Edge not available')
    if not (ROOT / 'web/dist/index.html').exists():
        pytest.skip('Run npm run build first')
    recording = tmp_path / 'recording'
    subprocess.run([sys.executable, str(ROOT / 'examples/gazebo-web/generate-example.py'),
                    '--output', str(recording)], check=True, capture_output=True)
    meta = json.loads((recording / 'metadata.json').read_text(encoding='utf-8'))
    rows = [json.loads(line) for line in (recording / 'snapshots.jsonl').read_text(encoding='utf-8').splitlines()]
    replay = tmp_path / 'replay.json'
    replay.write_text(json.dumps(convert(meta, rows)), encoding='utf-8')

    async def run():
        app = web.Application()
        app.router.add_static('/', ROOT / 'web/dist', show_index=True)
        runner = web.AppRunner(app)
        await runner.setup()
        port = _free_port()
        await web.TCPSite(runner, '127.0.0.1', port).start()
        try:
            async with HeadlessBrowser(binary, tmp_path / 'browser-profile') as browser:
                page = await browser.new_page(f'http://127.0.0.1:{port}/operations.html')
                try:
                    await page.wait_until("document.querySelector('#import-button')")
                    await page.wait_until("document.readyState === 'complete' && document.querySelector('#run-label')?.textContent.includes('任務')")
                    await page.send('DOM.enable')
                    document = await page.send('DOM.getDocument')
                    element = await page.send('DOM.querySelector', {'nodeId': document['root']['nodeId'], 'selector': '#replay-file'})
                    await page.send('DOM.setFileInputFiles', {'nodeId': element['nodeId'], 'files': [str(replay)]})
                    await page.wait_until("document.querySelector('#run-label').textContent.includes('synthetic-wiring-001')")
                    assert '合成接線範例' in await page.eval("document.querySelector('#source-badge').textContent")
                    assert 'gnss' in await page.eval("document.querySelector('#quality-note').textContent")
                    assert '3 秒' in await page.eval("document.querySelector('#count-visible').closest('.metric').querySelector('p').textContent")
                    async def seek(index):
                        await page.eval(f"document.querySelector('#replay-slider').value={index};document.querySelector('#replay-slider').dispatchEvent(new Event('input'))")
                    await seek(0)
                    assert await page.eval("document.querySelector('#count-total').textContent") == '0'
                    await page.eval("document.querySelector('#playback-speed').value='4';document.querySelector('#play-button').click()")
                    await page.wait_until("Number(document.querySelector('#replay-slider').value)>0")
                    await page.eval("document.querySelector('#play-button').click()")
                    await seek(7)
                    assert await page.eval("document.querySelector('#count-located').textContent") == '1'
                    assert '8.00, 7.00' in await page.eval("document.querySelector('#device-rows').textContent")
                    assert await page.eval("document.querySelectorAll('#local-map [data-device-id]').length") == 2
                    await page.eval("document.querySelector('#local-map [data-device-id=\"T01\"]').dispatchEvent(new MouseEvent('click'))")
                    assert 'T01' in await page.eval("document.querySelector('#device-detail').textContent")
                    await seek(19)
                    assert await page.eval("document.querySelector('#count-located').textContent") == '0'
                    assert await page.eval("document.querySelector('#count-total').textContent") == '1'
                    assert '最後有效位置' in await page.eval("document.querySelector('#device-rows').textContent")
                    assert await page.eval("document.querySelector('#start-task').disabled")
                    assert not page.exceptions, page.exceptions
                    evidence = ROOT / 'artifacts/gazebo-web'
                    evidence.mkdir(parents=True, exist_ok=True)
                    capture = await page.send('Page.captureScreenshot', {'format': 'png'})
                    (evidence / 'browser-stale.png').write_bytes(base64.b64decode(capture['data']))
                finally:
                    await page.close()
        finally:
            await runner.cleanup()
    asyncio.run(run())
