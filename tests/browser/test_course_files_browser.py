"""Verify double-click classroom demo from a local file without any server."""
import asyncio
import os
from pathlib import Path
import shutil
import subprocess

import pytest
from test_site_settings_browser import HeadlessBrowser, _find_chromium_binary

ROOT = Path(__file__).resolve().parents[2]


def test_course_files_offline(tmp_path):
    binary = _find_chromium_binary()
    if not binary:
        pytest.skip('Chromium not found')
    directory = os.environ.get('BLE_COURSE_TEST_DIR')
    if not directory:
        node = shutil.which('node')
        if not node:
            pytest.skip('Node required to build the local presentation files')
        subprocess.run([node, 'scripts/build-course-offline.mjs'], cwd=ROOT, check=True)
    src = Path(directory) if directory else ROOT/'artifacts/final-1217/offline'
    local = tmp_path/'展示 #1 (教室)'
    local.mkdir()
    for page in ['START.html', 'screen.html']:
        shutil.copyfile(src/page, local/page)

    async def exercise():
        async with HeadlessBrowser(binary, tmp_path/'profile') as browser:
            p = await browser.new_page('about:blank')
            await p.send('Page.navigate', {'url': (local/'START.html').as_uri()})
            await p.wait_until("location.protocol==='file:' && document.readyState==='complete'")
            assert await p.eval("!!document.getElementById('course-replays')"), await p.eval("[location.href,document.title]")
            assert not p.exceptions, p.exceptions
            await p.wait_until("document.querySelector('[data-stop=\"720\"]')", timeout=15)
            await p.eval("document.querySelector('[data-stop=\"720\"]').click()")
            assert await p.eval("document.querySelector('#selected-range').textContent.includes('294,750')")
            assert await p.eval("document.querySelector('#flight-map image').getAttribute('href').startsWith('data:image/png')")
            assert await p.eval("document.querySelector('#flight-map-mode').disabled")
            await p.eval("const sel=document.querySelector('#flight-data-source');sel.value='moving';sel.dispatchEvent(new Event('change'))")
            await p.wait_until("document.querySelector('[data-stop=\"93\"]')")
            await p.eval("document.querySelector('[data-stop=\"93\"]').click()")
            assert await p.eval("document.querySelector('#selected-state').textContent.includes('失聯')")
            await p.eval("document.querySelector('[data-stop=\"103\"]').click()")
            assert await p.eval("!!document.querySelector('[data-model-region=\"T01\"]')")
            await p.eval("document.querySelector('#tab-classroom').click()")
            await p.eval("document.querySelector('#class-speed').value='10';document.querySelector('#class-auto').click()")
            await p.wait_until("document.querySelector('#class-completed').textContent==='12 / 12'", timeout=40)
            assert await p.eval("document.querySelector('#class-other').checked")
            assert await p.eval("parseInt(document.querySelector('#class-located').textContent)>1")
            assert await p.eval("performance.getEntriesByType('resource').every(e=>!/^https?:/.test(e.name))")
            assert not p.exceptions, p.exceptions
            archive = await p.eval("document.querySelector('#archive-link').href")
            from urllib.parse import unquote
            assert unquote(archive) == unquote((local/'screen.html').as_uri())
            await p.close()
            q = await browser.new_page('about:blank')
            await q.send('Page.navigate', {'url': archive})
            await q.wait_until("location.protocol==='file:' && document.readyState==='complete'")
            await q.wait_until("document.querySelector('#area').textContent.includes('3.37')")
            assert await q.eval("document.querySelector('#connection').textContent==='歷史資料'")
            assert await q.eval("performance.getEntriesByType('resource').every(e=>!/^https?:/.test(e.name))")
            assert not q.exceptions, q.exceptions
            await q.close()
    asyncio.run(exercise())
