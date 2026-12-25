"""Smoke test of the published site: python live_check.py https://<user>.github.io/fluent180/"""
import sys
from playwright.sync_api import sync_playwright
base = sys.argv[1].rstrip('/') + '/'
routes = ['#/today', '#/vocab', '#/word/453', '#/grammar', '#/grammar/articles-1', '#/listening', '#/listening/li-001', '#/scenes/sc-001',
          '#/speaking', '#/reading/rd-001', '#/writing/wr-001', '#/culture', '#/tests', '#/progress', '#/settings', '#/library']
bad = []
with sync_playwright() as p:
    br = p.chromium.launch(channel='chrome')
    for name, size in (('phone', (390, 844)), ('laptop', (1366, 768))):
        pg = br.new_context(viewport={'width': size[0], 'height': size[1]}).new_page()
        pg.on('console', lambda m: bad.append((name, m.text[:160])) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: bad.append((name, str(e)[:160])))
        pg.on('response', lambda r: bad.append((name, '%d %s' % (r.status, r.url[-70:]))) if r.status >= 400 and 'github.io' in r.url else None)
        pg.goto(base); pg.wait_for_timeout(2500)
        for r in routes:
            pg.goto(base + r); pg.wait_for_timeout(1500)
            t = pg.inner_text('body')
            if len(t) < 80 or 'undefined' in t or '[object Object]' in t: bad.append((name, 'thin or broken page ' + r))
        pg.goto(base + '#/today'); pg.wait_for_timeout(1200); pg.screenshot(path='build/tests/shots/live-%s-today.png' % name, full_page=True)
        pg.goto(base + '#/listening/li-001'); pg.wait_for_timeout(1500); pg.screenshot(path='build/tests/shots/live-%s-listening.png' % name)
    br.close()
print(len(bad), 'problems'); [print(b) for b in bad[:25]]
