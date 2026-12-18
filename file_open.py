import re, os
from playwright.sync_api import sync_playwright
url = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'ERR_' not in m.text else None)
    pg.route(re.compile(r'fonts\.'), lambda r: r.abort())
    pg.goto(url); pg.wait_for_selector('#f-email', timeout=8000)
    pg.click('text=สมัครสมาชิกใหม่'); pg.wait_for_selector('#f-name'); pg.fill('#f-email', 'f@test.com'); pg.fill('#f-pw', 'password123'); pg.check('#f-agree'); pg.click('button[type=submit]'); pg.wait_for_selector('.hero', timeout=8000)
    pg.evaluate("location.hash='#/create'"); pg.wait_for_selector('#btn-generate')
    print('file:// OK; errors:', errs)
    b.close()
