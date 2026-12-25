"""Browser test of the shared core and the Today, Review, Vocab, Progress and Settings pages.

    python build/tests/core_test.py

Starts its own web server on port 8790 and stops it at the end. LanguageTool is
called for real once; every other outside request is answered by the test.
"""
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import unquote, urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SHOTS = Path(__file__).parent / "shots"
MIC = ROOT.parent / "fluent-speak" / "logs" / "fake_mic.wav"
PORT = 8790
BASE = f"http://localhost:{PORT}/"
SIZES = {"phone": (390, 844), "laptop": (1366, 768)}
LT_EMPTY = {"matches": []}
passed, failed, errors = 0, [], []


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
    else:
        failed.append(f"{name} {detail}".strip())
        print("FAIL", name, detail)


def expected_404(url):
    """Files that other people are still making are allowed to be missing."""
    p = urlparse(url)
    return p.netloc == f"localhost:{PORT}" and not (ROOT / unquote(p.path).lstrip("/")).exists()


def watch(page, where):
    def on_console(m):
        if m.type != "error":
            return
        url = (m.location or {}).get("url", "")
        if "404" in m.text and expected_404(url):
            return
        if where.get("offline") and "503 (Offline)" in m.text and "/img/w/" in url:
            return  # a picture that was never opened online: the card shows its placeholder
        if where.get("offline") and "ERR_INTERNET_DISCONNECTED" in m.text or where.get("expect", "\0") in m.text:
            return
        errors.append(f"{where['name']}: {m.text} {url}")
    page.on("console", on_console)
    page.on("pageerror", lambda e: errors.append(f"{where['name']}: {e}"))


def outside(context, real_lt=False):
    """Answer outside services locally, so that the test does not lean on them."""
    if not real_lt:
        context.route("https://api.languagetool.org/**", lambda r: r.fulfill(json=LT_EMPTY, headers={"Access-Control-Allow-Origin": "*"}))
    context.route("https://api.dictionaryapi.dev/**", lambda r: r.fulfill(
        json=[{"word": "zephyr", "phonetic": "/ˈzɛfə/", "meanings": [{"partOfSpeech": "noun", "definitions": [{"definition": "A soft, gentle breeze.", "example": "A zephyr stirred the leaves."}]}]}],
        headers={"Access-Control-Allow-Origin": "*"}))


def go(page, hash_):
    page.evaluate("h => { location.hash = h }", hash_)
    page.wait_for_function("h => document.querySelector('#main .page') && document.querySelector('#main .page').className.includes('page-' + h)", arg=hash_[2:].split("/")[0])
    page.wait_for_timeout(350)


def layout(page, name):
    """No sideways scrolling, no small tap targets, no cut-off Urdu."""
    r = page.evaluate("""() => {
      const wide = document.documentElement.scrollWidth - document.documentElement.clientWidth;
      const out = [...document.querySelectorAll('#main *')].filter(e => !e.closest('.seg, svg') && e.getClientRects().length && e.getBoundingClientRect().right > innerWidth + 1).slice(0, 3).map(e => e.tagName + '.' + e.className);
      const small = [...document.querySelectorAll('#main button, #main a.btn, #main select, #main input:not([type=checkbox]), #tabs a, #top a')].filter(e => { const b = e.getBoundingClientRect(); return b.width && (b.height < 43.5 || b.width < 43.5); }).slice(0, 3).map(e => (e.className || e.tagName) + ' ' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height));
      const ur = [...document.querySelectorAll('.ur')].filter(e => e.getClientRects().length && (parseFloat(getComputedStyle(e).fontSize) < 16 || e.scrollWidth > e.clientWidth + 2)).length;
      return {wide, out, small, ur};
    }""")
    check(f"{name}: nothing too wide", r["wide"] <= 0 and not r["out"], str(r))
    check(f"{name}: tap targets", not r["small"], str(r["small"]))
    check(f"{name}: Urdu readable", r["ur"] == 0)


def shot(page, name, full=False):
    page.screenshot(path=SHOTS / f"{name}.png", full_page=full)


def state(page):
    page.wait_for_timeout(1000)  # the timer can restart the 400 ms saving delay
    return json.loads(page.evaluate("localStorage.getItem('f180')"))


def put_state(page, change):
    """Change the saved state and reload."""
    page.evaluate("""async src => { const c = await import('./js/core.js'); (new Function('S', 'c', src))(c.S, c); c.save(); }""", change)
    page.wait_for_timeout(500)
    page.reload()
    page.wait_for_selector("#main .page")


def every_page(browser, size):
    w, h = SIZES[size]
    where = {"name": size}
    ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=size == "phone", permissions=["microphone"], accept_downloads=True)
    outside(ctx)
    page = ctx.new_page()
    watch(page, where)
    page.goto(BASE)
    page.wait_for_selector(".blocks .card")
    check(f"{size}: 8 blocks today", page.locator(".block").count() == 8)
    layout(page, f"{size} today")
    shot(page, f"{size}-today-first")
    page.get_by_role("button", name="Start day 1 today").click()
    page.wait_for_selector(".hello")
    page.wait_for_timeout(400)
    check(f"{size}: start date saved", bool(state(page)["profile"]["start"]))
    shot(page, f"{size}-today", True)
    # leave data behind so that every page has something to show
    put_state(page, """
      const t = c.dateKey();
      for (let i = 0; i < 20; i++) S.log[c.addDays(t, -i)] = {vocab: 1500 + 700 * (i % 5), grammar: 3000, listening: 5400 + 900 * (i % 4), speaking: 2500, review: 1200, xp: 90};
      ['w:1','w:2','w:453','w:462','w:501','g:articles-1','g:used-to-would'].forEach((k, i) => { S.srs[k] = {box: i % 5, due: t, seen: 1 + i % 2, lapses: 0, state: ['seen','understood','spoken','owned'][i % 4], last: '', u: 1}; });
      c.addSlip({kind: 'grammar', wrong: 'He go to office every day.', right: 'He goes to the office every day.', why: 'With he, she or it the verb takes -s.', rule: 'Agreement'});
      S.slips[0].due = t;
      S.tests.push({id: 'a', t: Date.now(), kind: 'weekly', day: 7, ratio: 0.82});
      S.profile.start = c.addDays(t, -6);
    """)
    for name, hash_ in [("today-day7", "#/today"), ("review", "#/review"), ("vocab", "#/vocab"), ("decks", "#/vocab/decks"), ("deck", "#/vocab/deck/basic-1"),
                        ("mine", "#/vocab/mine"), ("sweep", "#/vocab/sweep"), ("word", "#/word/453"), ("practice", "#/practice"), ("progress", "#/progress"),
                        ("settings", "#/settings"), ("lost", "#/nowhere")]:
        where["name"] = f"{size} {name}"
        go(page, hash_)
        layout(page, where["name"])
        shot(page, f"{size}-{name}", True)
    go(page, "#/today")
    check(f"{size}: day 7 has a test block", page.locator('[data-block="test"]').count() == 1)
    for r in ["grammar", "listening", "scenes", "speaking", "reading", "library", "writing", "culture", "tests"]:
        where["name"] = f"{size} {r}"
        go(page, f"#/{r}")
        if not (ROOT / "js" / "pages" / f"{r}.js").exists():
            check(f"{size}: {r} says coming soon", "coming soon" in page.locator("#main").inner_text())
    shot(page, f"{size}-soon")
    put_state(page, "S.settings.theme = 'dark'")
    for name, hash_ in [("dark-today", "#/today"), ("dark-word", "#/word/453"), ("dark-progress", "#/progress")]:
        go(page, hash_)
        shot(page, f"{size}-{name}", True)
    ctx.close()


def vocab_flow(browser):
    where = {"name": "vocab flow"}
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, permissions=["microphone"])
    outside(ctx, real_lt=True)
    page = ctx.new_page()
    watch(page, where)
    page.goto(BASE + "#/vocab")
    page.wait_for_selector(".word-card")
    first = page.locator(".word-head h1").inner_text()
    check("vocab: card has Urdu", bool(re.search("[\u0600-\u06ff]", page.locator(".word-card .ur").first.inner_text())))
    page.locator(".word-head .audio").click()
    page.wait_for_timeout(300)

    # The real recogniser with the fake microphone: it must end with text or a note, never hang.
    mic, field = page.locator(".answer .mic"), page.locator(".answer .field")
    mic.click()
    check("mic: shows that it listens", "Listening" in mic.inner_text())
    page.wait_for_function("() => !document.querySelector('.answer .mic').classList.contains('on')", timeout=35000)
    heard, note = field.input_value(), page.locator(".answer .note").inner_text()
    print(f"  real recogniser: heard {heard!r}, note {note!r}")
    check("mic: gives text or a way on", bool(heard or note))

    # Typing, real LanguageTool.
    field.fill("He have a very big sigma in he house yesterday.")
    with page.expect_response(re.compile("languagetool")) as info:
        page.get_by_role("button", name="Check my sentence").click()
    check("LanguageTool: real answer 200", info.value.status == 200, str(info.value.status))
    page.wait_for_selector(".feedback .fix")
    check("typed: says the word is missing", "does not use" in page.locator(".word-card").inner_text())
    slips = state(page)["slips"]
    check("typed: mistakes saved as slips", len(slips) > 0 and all(s["wrong"] != s["right"] for s in slips), str(slips))
    check("typed: one slip per sentence, whole sentence", len(slips) == 1 and slips[0]["right"].startswith("He has a very big sigma in"), str(slips))
    page.locator(".feedback").scroll_into_view_if_needed()
    shot(page, "phone-feedback-nokey")

    page.get_by_role("button", name="Next word").click()
    check("vocab: next card", page.locator(".word-head h1").inner_text() != first and "Word 2 of" in page.locator("#main").inner_text())
    page.reload()
    page.wait_for_selector(".word-card")
    check("vocab: place kept after reload", "Word 2 of" in page.locator("#main").inner_text())
    total = int(re.search(r"of (\d+)", page.locator("#main strong").first.inner_text())[1])
    for _ in range(total - 1):
        page.locator(".sticky .primary").click()
    page.wait_for_selector("text=Today’s words are done")
    st = state(page)
    check("vocab: all words in SRS", len(st["srs"]) == total, f"{len(st['srs'])}/{total}")
    check("vocab: block done", st["day"]["blocks"]["vocab"]["done"])
    ctx.close()


FAKE_STT = """window.__say = []; window.SpeechRecognition = window.webkitSpeechRecognition = class {
  start() { setTimeout(() => { const next = window.__say.shift();
    if (!next) { this.onerror({error: 'not-allowed'}); return this.onend(); }
    this.onresult({results: [Object.assign([{transcript: next}], {isFinal: true})]}); this.onend(); }, 60); }
  stop() {} abort() {} };"""


def speech_and_gemini(browser):
    where = {"name": "speech + gemini"}
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, permissions=["microphone"])
    outside(ctx)
    calls = []
    reply = {"status": 200, "feedback": {"corrected": "My uncle is an amiable man.", "natural": "My uncle’s a really amiable man.", "level": "B2", "praise": "Good choice of word.",
             "errors": [{"wrong": "is amiable man", "right": "is an amiable man", "rule": "Articles", "why": "A singular noun needs a or an."}]}}

    def gemini(r):
        if r.request.method == "OPTIONS":
            return r.fulfill(status=200, headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"})
        calls.append((r.request.url, r.request.headers, r.request.post_data_json))
        body = {"candidates": [{"content": {"parts": [{"text": json.dumps(reply["feedback"])}]}, "finishReason": "STOP"}]} if reply["status"] == 200 else {"error": {"message": "quota"}}
        r.fulfill(status=reply["status"], json=body, headers={"Access-Control-Allow-Origin": "*"})
    ctx.route("https://generativelanguage.googleapis.com/**", gemini)
    page = ctx.new_page()
    page.add_init_script(FAKE_STT)
    watch(page, where)
    page.goto(BASE + "#/word/453")
    page.wait_for_selector(".word-card")

    page.evaluate("__say.push('my uncle is an amiable man')")
    page.locator(".answer .mic").click()
    page.wait_for_function("document.querySelector('.answer .field').value.includes('amiable')")
    page.get_by_role("button", name="Check my sentence").click()
    page.wait_for_selector(".feedback .good")
    check("spoken, no key: marked as spoken", state(page)["srs"]["w:453"]["state"] == "spoken")
    check("no key: Gemini not called", not calls)
    check("no key: model answer and checklist", page.locator(".checks li").count() >= 2 and "Compare with" in page.locator(".feedback").inner_text())

    page.locator(".answer .mic").click()  # microphone refused
    page.wait_for_function("document.querySelector('.answer .note').textContent.includes('blocked')")
    check("mic refused: can still type", page.locator(".answer .field").is_editable())

    page.evaluate("import('./js/core.js').then(c => c.setting({geminiKey: 'test-key'}))")
    page.locator(".answer .field").fill("My uncle is amiable man.")
    page.get_by_role("button", name="Check my sentence").click()
    page.wait_for_selector("text=More natural")
    url, headers, sent = calls[0]
    check("Gemini: endpoint and model", url.endswith("/v1beta/models/gemini-helium:generateContent"), url)
    check("Gemini: key in the header, not the address", headers.get("x-goog-api-key") == "test-key" and "test-key" not in url)
    check("Gemini: asks for JSON", sent["generationConfig"]["responseMimeType"] == "application/json")
    check("Gemini: error saved as a slip", any(s["right"] == "is an amiable man" for s in state(page)["slips"]))
    page.locator(".feedback").scroll_into_view_if_needed()
    shot(page, "phone-feedback-gemini")

    reply["status"], where["expect"] = 429, "429"
    page.locator(".answer .field").fill("My aunt is an amiable woman.")
    page.get_by_role("button", name="Check my sentence").click()
    page.wait_for_selector("text=free Gemini limit")
    check("Gemini 429: falls back to LanguageTool", "Checked with LanguageTool" in page.locator(".feedback").inner_text())

    # lookup: local word, then the online dictionary
    page.evaluate("import('./js/core.js').then(c => c.showWord('amiably'))")
    page.wait_for_selector("dialog >> text=Open the full card")
    shot(page, "phone-lookup")
    page.keyboard.press("Escape")
    page.evaluate("import('./js/core.js').then(c => c.showWord('zephyr'))")
    page.get_by_role("button", name="Add to my words").click()
    check("lookup: saved to my words", state(page)["mine"]["words"][0]["id"] == "mine-zephyr")
    page.keyboard.press("Escape")
    go(page, "#/word/mine-zephyr")
    check("my words: card opens", "gentle breeze" in page.locator("#main").inner_text())

    # unit checks of the shared helpers
    r = page.evaluate("""async () => { const c = await import('./js/core.js'), d = await import('./js/data.js'), a = await import('./js/ai.js');
      const s = c.score('the cat sat on mat now', 'The cat sat on the mat.');
      const k = 'w:777777', T = c.dateKey(); const steps = [];
      c.srs.see(k); steps.push(c.S.srs[k].due === c.addDays(T, 1));
      c.srs.answer(k, true); steps.push(c.S.srs[k].box === 1 && c.S.srs[k].due === c.addDays(T, 3) && c.S.srs[k].state === 'understood');
      c.srs.answer(k, true, {spoken: true}); steps.push(c.S.srs[k].box === 1 && c.S.srs[k].state === 'spoken');
      for (let i = 0; i < 9; i++) { c.S.srs[k].last = ''; c.srs.answer(k, true); } steps.push(c.S.srs[k].box === 6 && c.S.srs[k].state === 'owned' && c.S.srs[k].due === c.addDays(T, 365));
      c.srs.answer(k, false); steps.push(c.S.srs[k].box === 4 && c.S.srs[k].due === c.addDays(T, 1)); delete c.S.srs[k];
      const rec = c.recorder(); await rec.start(); await new Promise(r => setTimeout(r, 700)); const take = await rec.stop();
      return {score: [s.ratio, s.missed, s.extra], match: c.isMatch("she's a doctor", ['She is a doctor.']) && c.isMatch('I can’t', ['I cannot']) && !c.isMatch('', ['']), steps, take: take.blob.size,
        base: d.baseForms('running').includes('run') && d.baseForms('tried').includes('try'), uses: a.usesWord('He procrastinates a lot', 'procrastinate') && !a.usesWord('He is late', 'lately'),
        next: c.addDays('2028-02-28', 1), xss: c.h('p', null, '<img src=x>').children.length, js: c.h('a', {href: ' javascript:alert(1)'}).hasAttribute('href')}; }""")
    check("score()", abs(r["score"][0] - 5 / 6) < 1e-6 and r["score"][1] == ["the"] and r["score"][2] == ["now"], str(r["score"]))
    check("isMatch()", r["match"])
    check("srs steps", all(r["steps"]), str(r["steps"]))
    check("recorder()", r["take"] > 0)
    check("word forms", r["base"] and r["uses"])
    check("dates, text-only DOM", r["next"] == "2028-02-29" and r["xss"] == 0 and not r["js"])
    ctx.close()


def review_round(browser):
    where = {"name": "review round"}
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, permissions=["microphone"])
    outside(ctx)
    page = ctx.new_page()
    page.add_init_script(FAKE_STT)
    watch(page, where)
    page.goto(BASE + "#/review")
    page.wait_for_selector("text=Nothing is due")
    put_state(page, """
      const t = c.dateKey();
      S.srs['w:453'] = {box: 0, due: t, seen: 1, lapses: 0, state: 'seen', last: '', u: 1};
      S.srs['w:462'] = {box: 2, due: t, seen: 2, lapses: 0, state: 'understood', last: '', u: 1};
      S.srs['g:articles-1'] = {box: 0, due: t, seen: 1, lapses: 0, state: 'seen', last: '', u: 1};
      S.srs['w:999999'] = {box: 0, due: t, seen: 1, lapses: 0, state: 'seen', last: '', u: 1};
      c.addSlip({kind: 'vocab', wrong: 'He go home.', right: 'He goes home.', why: 'He takes -s.', rule: 'Agreement'}); S.slips[0].due = t;
    """)
    go(page, "#/review")
    page.get_by_role("link", name="Start a round").click()
    seen = set()
    for turn in range(12):
        page.wait_for_selector(".review-card, #main .card h2:text-is('Round finished')")
        if page.locator("text=Round finished").count():
            break
        kind = page.locator(".row.spread .chip").inner_text()
        text = page.locator(".review-card").inner_text()
        if turn < 5:
            layout(page, f"review {kind} {turn}")
            shot(page, f"phone-review-{turn}")
        seen.add(kind)
        if "Which word is this?" in text:
            word = "Acme" if "best or most perfect" in text else "Amiable"
            page.evaluate("w => __say.push(w)", word)
            page.locator(".answer .mic").click()
            page.wait_for_selector(".grade")
            check("review: spoken word accepted", "Yes." in page.locator(".review-card").inner_text())
            shot(page, "phone-review-revealed")
            page.get_by_role("button", name="I knew it").click()
        elif "Use it in a sentence" in text:
            page.locator(".field").fill("This is the acme of his career.")
            page.get_by_role("button", name="Check", exact=True).click()
            page.get_by_role("button", name="Not yet").click()
        else:
            page.locator(".field").fill("He goes home." if "mistake" in kind else "wrong on purpose")
            page.get_by_role("button", name="Check", exact=True).click()
            page.get_by_role("button", name="Next", exact=True).click()
        page.wait_for_timeout(150)
    check("review: round finished", page.locator("text=Round finished").count() == 1)
    check("review: mixed kinds", seen >= {"Word", "Grammar", "Your mistake"}, str(seen))
    st = state(page)
    check("review: good answer moves up", st["srs"]["w:453"]["box"] == 1 and st["srs"]["w:453"]["state"] == "spoken", str(st["srs"]["w:453"]))
    check("review: miss moves down", st["srs"]["w:462"]["box"] == 0 and st["srs"]["w:462"]["lapses"] == 1, str(st["srs"]["w:462"]))
    check("review: slip moves on", st["slips"][0]["box"] == 1)
    check("review: unknown item kept", "w:999999" in st["srs"])
    ctx.close()


def sweep(browser):
    where = {"name": "sweep"}
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    outside(ctx)
    words = ["amiable"] + [{"w": f"word{i}", "meaning": "a test meaning", "ur": "لفظ"} for i in range(119)]
    ctx.route("**/data/core3000.json", lambda r: r.fulfill(json=words))
    page = ctx.new_page()
    watch(page, where)
    page.goto(BASE + "#/vocab/sweep")
    page.wait_for_selector(".sweep li")
    check("sweep: 50 at a time", page.locator(".sweep li").count() == 50)
    layout(page, "sweep")
    shot(page, "phone-sweep-list")
    page.locator(".sweep li").nth(0).get_by_role("button", name="Don’t know").click()
    page.locator(".sweep li").nth(1).get_by_role("button", name="Not sure").click()
    page.locator(".sweep li").nth(2).get_by_role("button", name="Don’t know").click()
    page.wait_for_timeout(200)
    page.locator(".sweep li").nth(2).get_by_role("button", name="Know", exact=True).click()
    page.get_by_role("button", name="I know all the others").click()
    check("sweep: next set", "Set 2 of 3" in page.locator("#main").inner_text())
    st = state(page)
    check("sweep: answers saved", len(st["sweep"]) == 50 and st["sweep"]["amiable"][0] == "no")
    check("sweep: unknown words go to review", "w:453" in st["srs"] and "w:mine-word0" in st["srs"], str(list(st["srs"])))
    check("sweep: corrected tap taken back", st["mine"]["words"][1]["gone"] is True)
    ctx.close()


def settings(browser):
    where = {"name": "settings"}
    ctx = browser.new_context(viewport={"width": 1366, "height": 768}, accept_downloads=True)
    outside(ctx)
    gist = {}

    def github(r):
        cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"}
        if r.request.method == "OPTIONS":
            return r.fulfill(status=204, headers=cors)
        if r.request.method == "GET" and "per_page" in r.request.url:
            return r.fulfill(json=[], headers=cors)
        if r.request.method in ("POST", "PATCH"):
            gist["body"] = r.request.post_data_json
        r.fulfill(json={"id": "g1", "files": gist["body"]["files"]}, headers=cors)
    ctx.route("https://api.github.com/**", github)
    page = ctx.new_page()
    watch(page, where)
    page.goto(BASE + "#/settings")
    page.wait_for_selector("text=Start again")
    page.get_by_label("Today is day").fill("40")
    page.get_by_label("Today is day").press("Tab")
    page.get_by_label("API key").fill("SECRET-KEY")
    page.get_by_label("GitHub token").fill("SECRET-TOKEN")
    page.get_by_label("Theme").select_option("dark")
    check("settings: theme", page.evaluate("document.documentElement.dataset.theme") == "dark")
    page.evaluate("import('./js/core.js').then(c => { c.srs.see('w:453'); c.addMine({word: 'zephyr', senses: [{pos: 'noun', def: 'breeze', ex: ''}]}); })")
    with page.expect_download() as d:
        page.get_by_role("button", name="Export to a file").click()
    path = SHOTS / "export.json"
    d.value.save_as(path)
    text = path.read_text(encoding="utf-8")
    check("export: no secrets", "SECRET" not in text and json.loads(text)["app"] == "fluent180")
    page.get_by_role("button", name="Sync now").click()
    page.wait_for_selector("text=Synced at")
    check("sync: private gist, no secrets", gist["body"]["public"] is False and "SECRET" not in json.dumps(gist))
    page.get_by_role("button", name="Sync now").click()
    page.wait_for_timeout(600)
    check("sync: second sync updates the same gist", state(page)["settings"]["gistId"] == "g1")
    page.get_by_role("button", name="Reset everything").click()
    page.get_by_role("button", name="Delete my progress").click()
    page.wait_for_timeout(300)
    st = state(page)
    check("reset: empty", not st["srs"] and not st["settings"]["geminiKey"] and not st["profile"]["start"])
    page.locator("input[type=file]").set_input_files(path)
    page.wait_for_selector("text=Your progress was imported")
    st = state(page)
    check("import: everything back", "w:453" in st["srs"] and st["mine"]["words"][0]["word"] == "zephyr" and st["day"]["n"] in (1, 40) and bool(st["profile"]["start"]), str(st["profile"]))
    check("import: day 40", "Day 40" in page.locator("#top").inner_text())
    bad = SHOTS / "bad.json"
    bad.write_text('{"hello": 1}')
    page.locator("input[type=file]").set_input_files(bad)
    page.wait_for_selector("text=not a Fluent 180 export")
    check("import: wrong file changes nothing", "w:453" in state(page)["srs"])
    path.unlink()
    bad.unlink()
    # a second tab must not overwrite the first
    other = ctx.new_page()
    watch(other, where)
    other.goto(BASE)
    other.wait_for_selector(".blocks")
    other.evaluate("import('./js/core.js').then(c => c.srs.see('w:1'))")
    other.wait_for_timeout(600)
    page.evaluate("import('./js/core.js').then(c => c.srs.see('w:2'))")
    check("two tabs: both changes kept", {"w:1", "w:2", "w:453"} <= set(state(page)["srs"]))
    ctx.close()


def offline(browser):
    where = {"name": "offline"}
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    watch(page, where)
    page.goto(BASE)
    page.wait_for_selector(".blocks")
    page.wait_for_function("async () => { const c = await caches.open('f180-v1'); const k = (await c.keys()).map(r => r.url); return navigator.serviceWorker.controller && k.some(u => u.endsWith('days/001.json')) && k.some(u => u.endsWith('pages/vocab.js')); }", timeout=20000)
    page.evaluate("location.hash = '#/vocab'")
    page.wait_for_selector(".word-card")
    page.wait_for_timeout(800)
    where["offline"] = True
    ctx.set_offline(True)
    page.reload()
    page.wait_for_selector(".word-card", timeout=10000)
    check("offline: words open after reload", page.locator(".word-head h1").inner_text() != "")
    go(page, "#/today")
    check("offline: today opens", page.locator(".block").count() == 8)
    check("offline: styles there", page.evaluate("getComputedStyle(document.querySelector('.block')).borderRadius") == "16px")
    shot(page, "phone-offline")
    ctx.close()


def timer(browser):
    where = {"name": "timer"}
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    page.clock.install()
    watch(page, where)
    page.goto(BASE + "#/vocab/decks")
    page.wait_for_selector("#main .page")
    page.wait_for_timeout(500)
    page.evaluate("addEventListener('wheel', () => { window.__wheel = true; }, {passive: true})")
    page.mouse.move(100, 300)
    page.mouse.wheel(0, 50)
    page.wait_for_function("window.__wheel")  # the browser delivers it late when it is busy
    page.clock.run_for(60000)
    get = "import('./js/core.js').then(c => c.daySecs())"
    first = page.evaluate(get)
    page.clock.run_for(300000)
    second = page.evaluate(get)
    check("timer: counts a minute of study", 50 <= first <= 65, str(first))
    check("timer: stops 90 s after the last input", 80 <= second <= 100, str(second))
    ctx.close()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    SHOTS.mkdir(parents=True, exist_ok=True)
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--directory", str(ROOT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE, timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", f"--use-file-for-fake-audio-capture={MIC}"])
            steps = [lambda b: every_page(b, "phone"), lambda b: every_page(b, "laptop"), vocab_flow, speech_and_gemini, review_round, sweep, settings, offline, timer]
            names = ["pages phone", "pages laptop", "vocab", "speech and gemini", "review", "sweep", "settings", "offline", "timer"]
            only = sys.argv[1:]
            for name, step in zip(names, steps):
                if only and name not in only:
                    continue
                print("-", name)
                try:
                    step(browser)
                except Exception as e:
                    check(f"{name}: finished", False, str(e)[:600])
            browser.close()
    finally:
        server.terminate()
        server.wait()
    for e in errors:
        print("CONSOLE", e)
    print(f"{passed} checks passed, {len(failed)} failed, {len(errors)} console errors")
    return 1 if failed or errors else 0


if __name__ == "__main__":
    sys.exit(main())
