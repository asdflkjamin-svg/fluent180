"""Pictures of the look, full page, both sizes: build/tests/shots/redesign-*.png.   python build/tests/redesign_shots.py"""
import json
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

import core_test as t
import media_test as md
import skills_test as sk

t.PORT = 8798
sk.BASE = md.BASE = f"http://localhost:{t.PORT}/"
CHOOSE = next(u["id"] for u in json.loads((t.ROOT / "data/grammar.json").read_text(encoding="utf-8")) if u["drills"][0]["type"] == "choose")
server = subprocess.Popen([sys.executable, "-m", "http.server", str(t.PORT), "--directory", str(t.ROOT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        for size in t.SIZES:
            ctx, page, _ = sk.context(browser, size, fixtures=False)
            take = lambda name: (page.mouse.move(1, 1), page.wait_for_timeout(500), t.shot(page, f"redesign-{size}-{name}", True))
            page.evaluate("import('./js/core.js').then(c => { c.profile({start: c.dateKey()}); c.doneBlock('review'); c.blockState('vocab').secs = 1500; c.S.log[c.dateKey()].vocab = 5400; c.S.tests.push({id: 'p', t: Date.now(), kind: 'placement', ratio: .6}); c.save(); })")
            page.wait_for_timeout(500)
            for look in ("light", "dark"):
                page.evaluate("t => import('./js/core.js').then(c => { c.setting({theme: t}); c.applyTheme(); })", look)
                tag = "" if look == "light" else "-dark"
                for name, hash_ in (("today", "#/today"), ("word", "#/word/453"), ("settings", "#/settings"), ("progress", "#/progress"), ("practice", "#/practice"), ("sweep", "#/vocab/sweep"), ("decks", "#/vocab/decks")):
                    t.go(page, hash_)
                    if name == "word":
                        page.locator(".pic img").first.evaluate("i => i.complete || new Promise(r => { i.onload = i.onerror = r; })")
                    take(name + tag)
                t.go(page, "#/listening/li-001")
                sk.nxt(page)
                take("listening" + tag)
                sk.nxt(page)
                page.locator(".option").first.click()
                take("listening-gist" + tag)
                page.evaluate("import('./js/core.js').then(c => { delete c.S.pages.grammar; delete c.S.pages.listening; })")
                t.go(page, "#/grammar/articles-1")
                sk.nxt(page)
                page.locator(".drill .field").fill("wrong on purpose")
                sk.press(page.locator(".drill"), "Check")
                take("grammar-typed" + tag)
                t.go(page, f"#/grammar/{CHOOSE}")
                sk.nxt(page)
                page.locator(".drill .option").first.click()
                take("grammar" + tag)
            ctx.close()
        browser.close()
finally:
    server.terminate()
