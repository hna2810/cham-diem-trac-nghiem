"""Run with Python, Playwright WebKit and openpyxl. Uses only synthetic data."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from io import BytesIO
from playwright.sync_api import sync_playwright
from openpyxl import load_workbook

root = Path(__file__).resolve().parents[1] / 'Web'
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    browser = p.webkit.launch()
    page = browser.new_page(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True)
    page.goto('http://127.0.0.1:%d/' % server.server_port)
    page.click('#manual')
    page.click('[data-n="0"][data-j="1"]')
    page.click('#t1')
    page.click('[data-n="0"][data-j="0"]')
    page.click('#t2')
    page.fill('#num0','1,5')
    page.click('#save')
    page.wait_for_selector('#editKey')
    page.wait_for_function('!!navigator.serviceWorker.controller')
    server.shutdown()
    server.server_close()
    page.reload()
    page.wait_for_selector('#editKey')
    assert page.evaluate('key[0]+key[40]+key.slice(72,75)') == 'BD1,5'
    raw = page.evaluate("""async () => {
      const name=document.createElement('canvas').toDataURL()
      const r={raw:'012345009'+key,flags:[],name}
      return Array.from(new Uint8Array(await (await workbook(key,[r])).arrayBuffer()))
    }""")
    sheet = load_workbook(BytesIO(bytes(raw))).active
    assert sheet['B2'].value == '012345' and sheet['E2'].value == 10
    assert sheet._images[0].anchor._from.col == 2
    browser.close()
    print('OK')
