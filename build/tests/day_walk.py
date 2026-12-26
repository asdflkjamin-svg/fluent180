"""End-to-end walk with the real content: Day 1 and Day 2 through every block, Day 7 with its test, then every item of every pool.

    python build/tests/day_walk.py [step names]      steps: "walk phone", "walk laptop", "chats", "items", "words", "subpath"

Own web server on port 8796, stopped at the end. Real: the content files, the recordings, the YouTube player and one
LanguageTool call per walked writing task. Answered by the test: Gemini, the online dictionary, the microphone and the voices.
"""
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

import core_test as t
from core_test import check, layout, put_state, shot
from media_test import CORS, VOICES, state
import skills_test as sk
from skills_test import SPOKEN_REPORT, main_text, press
import culture_test as cu

PORT = 8796
t.PORT = PORT
t.BASE = sk.BASE = cu.BASE = BASE = f"http://localhost:{PORT}/"
read = lambda p: json.loads((t.ROOT / "data" / p).read_text(encoding="utf-8"))
BAD = re.compile(r"\bundefined\b|\[object |\bNaN\b|\bnull\b|Something went wrong|did not open|not here yet|arrives soon|is not here")
OUTSIDE = re.compile(r"youtube|ytimg|googlevideo|doubleclick|google\.com|gstatic|googleapis\.com/\$rpc")
SHORT = lambda s: re.sub(r"\s+", " ", s)[:90]


def watch(page, where):
    """Every console error counts, except those of the YouTube player itself."""
    def on_console(m):
        url = (m.location or {}).get("url", "")
        if m.type == "error" and not OUTSIDE.search(url) and not (OUTSIDE.search(m.text) and "localhost" not in m.text.split("youtube")[0]):
            t.errors.append(f"{where['name']}: {m.text} {url}")
    page.on("console", on_console)
    page.on("pageerror", lambda e: t.errors.append(f"{where['name']}: {e}"))


def clean(page, name):
    """No broken text on the page."""
    m = BAD.search(page.evaluate("document.querySelector('#main').innerText").replace("more than friends, but undefined", ""))  # a real sentence, card cu-039
    if m:
        text = main_text(page)
        i = text.find(m[0])
        check(f"{name}: clean text", False, SHORT(text[max(0, i - 40):i + 50]))
    return not m


def look(page, size, name):
    t.passed += clean(page, f"{size} {name}")
    layout(page, f"{size} {name}")
    shot(page, f"walk-{size}-{name}", True)


def go(page, hash_):
    """Open an address and wait until the page is drawn."""
    page.evaluate("""async h => {
      const old = document.querySelector('#main .page');
      if (location.hash === h) { (await import('./js/core.js')).route(); } else location.hash = h;
      for (let i = 0; i < 400; i++) { const p = document.querySelector('#main .page'); if (p && p !== old && p.childElementCount) break; await new Promise(r => setTimeout(r, 15)); }
    }""", hash_)
    page.wait_for_timeout(80)


def open_page(browser, size, real_media=True):
    w, h = t.SIZES[size]
    ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=size == "phone", permissions=["microphone"], service_workers="block")
    t.outside(ctx)
    net = {"real_lt": False, "lt": 0, "gemini": 0}

    def lt(r):
        if net["real_lt"]:
            net["lt"] += 1
            return r.continue_()
        r.fulfill(json=t.LT_EMPTY, headers=CORS)
    ctx.route("https://api.languagetool.org/**", lt)

    def gemini(r):
        if r.request.method == "OPTIONS":
            return r.fulfill(status=200, headers={**CORS, "Access-Control-Allow-Headers": "*"})
        net["gemini"] += 1
        last = r.request.post_data_json["contents"][-1]["parts"][0]["text"]
        sent = json.dumps(SPOKEN_REPORT) if '"lines"' in last else "Oh, that is interesting. Tell me a bit more about it?"
        r.fulfill(json={"candidates": [{"content": {"parts": [{"text": sent}]}, "finishReason": "STOP"}]}, headers=CORS)
    ctx.route("https://generativelanguage.googleapis.com/**", gemini)
    if not real_media:
        ctx.route(re.compile(r"^https://(?!localhost)(?!api\.languagetool|generativelanguage|api\.dictionaryapi)"), lambda r: r.abort())
    page = ctx.new_page()
    page.add_init_script(VOICES % json.dumps(["en-GB", "en-US", "en-AU", "en-IN"]))
    page.add_init_script(t.FAKE_STT)
    page.add_init_script("window.__yt = []; addEventListener('message', e => { try { const i = JSON.parse(e.data).info; if (i && typeof i.playerState === 'number') __yt.push(i.playerState); } catch {} })")
    page.set_default_timeout(15000)
    page.goto(BASE)
    page.wait_for_selector("#main .page > *")
    return ctx, page, net


step = lambda page: page.locator(".steps .on").inner_text().split(". ", 1)[1]


def nxt(page):
    page.locator(".sticky .primary").click()
    page.wait_for_timeout(90)


def say(page, mic, text):
    page.evaluate("t => __say.push(t)", text)
    mic.click()
    page.wait_for_function("() => !document.querySelector('.mic.on') && !__say.length")
    page.wait_for_timeout(60)


def feedback(page, scope, text, button="Check my English"):
    scope.locator(".answer .field").first.fill(text)
    press(scope, button)
    scope.locator(".feedback").first.wait_for()


def play_media(page, media, name):
    """Press play on the real recording or video and see it move."""
    if media["type"] == "audio":
        page.get_by_role("button", name="Play", exact=True).click()
        try:
            page.wait_for_function("s => { const a = document.querySelector('audio'); return a && a.currentTime > s + 0.4; }", arg=media.get("start") or 0, timeout=45000)
            ok = True
        except Exception:
            ok = False
        check(f"{name}: the real recording plays", ok, media["url"])
    else:
        page.evaluate("__yt.length = 0")
        page.get_by_role("button", name=re.compile("Play the video")).click()
        try:
            page.wait_for_function("__yt.includes(1)", timeout=40000)
            ok = True
        except Exception:
            ok = False
        if not ok and media.get("start", 0) > 30:
            # YouTube sends an automated browser only about the first minute of any video, so a late start cannot be proved here
            print(f"  NOT VERIFIED {name}: starts at {media['start']} s, YouTube did not send that part to this test browser")
            check(f"{name}: a stuck video says what to do", "The video has not started" in main_text(page))
        else:
            check(f"{name}: the real video plays", ok, f"{media['yt']} states {page.evaluate('[...new Set(__yt)]')}")


def finish(page, size, name):
    nxt(page)
    page.locator(".finish").wait_for()
    look(page, size, name)


# ------------------------------------------------------------------ blocks

def review(page, size, n):
    go(page, "#/review")
    look(page, size, f"d{n}-1-review")
    if page.get_by_role("link", name="Start a round").count() == 0:
        check(f"day {n}: empty review explained", "Nothing is due" in main_text(page))
        return
    page.get_by_role("link", name="Start a round").click()
    shots, turns = set(), 0
    for turns in range(45):
        page.wait_for_selector(".review-card, #main .card h2:text-is('Round finished')")
        if page.locator("text=Round finished").count():
            break
        card, kind = page.locator(".review-card"), page.locator(".row.spread .chip").first.inner_text()
        t.passed += clean(page, f"{size} review {kind}")
        if kind not in shots:
            shots.add(kind)
            look(page, size, f"d{n}-1-review-{kind.split()[0].lower()}")
        card.evaluate("e => { e.dataset.old = 1; }")
        for name in ("Show the answer", "Show the meaning first", "Show the meaning"):
            if card.get_by_role("button", name=name, exact=True).count():
                press(card, name)
                if f"{kind}+" not in shots:
                    shots.add(f"{kind}+")
                    look(page, size, f"d{n}-1-review-{kind.split()[0].lower()}-answer")
                press(card, "I knew it")
                break
        else:
            if card.locator(".option").count():
                card.locator(".option").first.click()
                press(card, "Next")
            elif card.get_by_role("button", name="Skip this one").count():
                card.locator(".field").fill("hello")
                press(card, "Compare")
                press(card, "I knew it")
            else:
                card.locator(".field").fill("something")
                press(card, "Check")
                press(card, "Next" if card.get_by_role("button", name="Next", exact=True).count() else "Not yet")
        page.wait_for_function("!document.querySelector('.review-card[data-old]')")
    check(f"day {n}: review round ends", page.locator("text=Round finished").count() == 1, f"after {turns}")


def vocab(page, size, n, b):
    go(page, "#/vocab")
    ids = [*b["words"], *b.get("life", []), *b["expr"]]
    check(f"day {n}: {len(ids)} words planned", len(ids) >= 23)
    pics = 0
    for i, wid in enumerate(ids):
        w = cu.WORDS[str(wid)]
        page.wait_for_function("w => document.querySelector('.word-head h1')?.textContent === w", arg=w["word"])
        text = main_text(page)
        t.passed += clean(page, f"{size} word {w['word']}")
        check(f"card {w['word']}: every sense with Urdu", all(s["def"] in text and s["ur"] in text for s in w["senses"]))
        layout(page, f"{size} card {w['word']}")
        want = [x for x in w.get("imgs") or [] if x]
        check(f"card {w['word']}: pictures only where there are some", page.locator(".pic").count() == len(want) and page.locator(".pic.none").count() == 0)
        pics += len(want)
        if i < 3 or i in (len(ids) - 6, len(ids) - 2):
            shot(page, f"walk-{size}-d{n}-2-vocab-{i}", True)
        if i < 3:
            feedback(page, page.locator(".word-card"), w["senses"][0]["ex"], "Check my sentence")
        nxt(page)
    page.wait_for_selector("text=Today’s words are done")
    look(page, size, f"d{n}-2-vocab-done")
    st = state(page)
    check(f"day {n}: all words go to review", all(f"w:{i}" in st["srs"] or f"x:{i}" in st["srs"] for i in ids), str([i for i in ids if f"w:{i}" not in st["srs"] and f"x:{i}" not in st["srs"]]))


def drills(page, size, unit, name="", wrong_first=True):
    """Answer every drill with its own accepted answer; the first one wrong on purpose."""
    refused = []
    for i, d in enumerate(unit["drills"]):
        card = page.locator(".drill")
        page.wait_for_function("n => document.querySelector('#main').innerText.includes(n)", arg=f"Drill {i + 1} of {len(unit['drills'])}")
        t.passed += clean(page, f"{size} {unit['id']} drill {i + 1}")
        if name and i < 5:
            look(page, size, f"{name}-drill{i + 1}")
        if d["type"] == "say" and not d.get("answers"):
            feedback(page, card, unit["examples"][0])
        elif card.locator(".option").count():
            at = next(k for k, o in enumerate(d["options"]) if o in d["answers"])
            card.locator(".option").nth(at if not (wrong_first and i == 0) else (at + 1) % len(d["options"])).click()
        else:
            card.locator(".field").first.fill("wrong on purpose" if wrong_first and i == 0 else d["answers"][0])
            press(card, "Check")
        if not (wrong_first and i == 0) and "Not yet." in card.inner_text():
            refused.append(f"{i + 1}: {d['answers'][0]}")
        page.get_by_role("button", name=re.compile("^(Next drill|See the result)$")).first.click()
    check(f"{unit['id']}: accepted answers are accepted", not refused, str(refused))
    check(f"{unit['id']}: all drills counted", f"of {len(unit['drills'])} right" in main_text(page))


def grammar(page, size, n, b):
    u = next(x for x in read("grammar.json") if x["id"] == b["unit"])
    go(page, f"#/grammar/{u['id']}")
    look(page, size, f"d{n}-3-rule")
    nxt(page)
    drills(page, size, u, f"d{n}-3")
    look(page, size, f"d{n}-3-result")
    for name in ("say", "write"):
        nxt(page)
        for i in range(2):
            feedback(page, page.locator(".stage .card").nth(i), u["examples"][i])
        look(page, size, f"d{n}-3-{name}")
    finish(page, size, f"d{n}-3-done")


def lesson(page, size, n, k, x):
    name = f"d{n}-4-l{k}"
    go(page, f"#/listening/{x['id']}")
    while True:
        s = step(page)
        if s == "Listen":
            play_media(page, x["media"], f"{size} {x['id']}")
        elif s == "Main idea":
            for i, q in enumerate(x["gist"]):
                page.locator(".question").nth(i).locator(".option").nth(q["answer"]).click()
        elif s == "Details":
            for i, q in enumerate(x["detail"]):
                box = page.locator(".question").nth(i)
                if "options" in q:
                    box.locator(".option").nth(q["answer"]).click()
                else:
                    box.locator(".field").fill(q["answers"][0])
                    press(box, "Check")
                check(f"{x['id']} detail {i + 1}: model answer accepted", "Right." in box.inner_text(), q["q"])
        elif s == "Dictation":
            for i, line in enumerate(x["dictation"]):
                d = page.locator(".dictation").nth(i)
                d.locator(".audio").first.click()
                d.locator("textarea").fill(line)
                press(d, "Check")
                check(f"{x['id']} dictation {i + 1}", "100%" in d.inner_text(), line)
        elif s == "Shadow":
            row = page.locator(".shadow-line").first
            say(page, row.locator(".mic").first, x["shadow"][0])
            check(f"{x['id']} shadow scored", row.locator(".score").count() == 1)
        elif s == "Speak":
            feedback(page, page.locator(".stage"), x["summary"], "Get feedback")
        look(page, size, f"{name}-{s.split()[0].lower()}")
        if page.locator(".sticky .primary").inner_text() == "Finish":
            break
        nxt(page)
    finish(page, size, f"{name}-done")


def listening(page, size, n, b):
    lessons = {x["id"]: x for x in read("listening.json")}
    for k, i in enumerate(b["lessons"], 1):
        lesson(page, size, n, k, lessons[i])


def scene(page, size, n, b):
    x = next(s for s in read("scenes.json") if s["id"] == b["scene"])
    go(page, f"#/scenes/{x['id']}")
    while True:
        s = step(page)
        if s == "Watch":
            play_media(page, x["media"], f"{size} {x['id']}")
        elif s in ("What you caught", "Your guess"):
            page.locator(".stage .answer .field").fill(x["lines"][0]["line"])
            press(page, "Compare")
            check(f"{x['id']}: key lines shown", page.locator(".stage .notes li").count() == len(x["lines"]))
        elif s == "Line by line":
            for i in range(1, len(x["lines"])):
                press(page, "Next line")
                t.passed += clean(page, f"{x['id']} line {i + 1}")
        elif s == "Pattern":
            feedback(page, page.locator(".stage"), "This is my own sentence with the pattern.")
        elif s == "Shadow":
            say(page, page.locator(".shadow-line .mic").first, x["lines"][0]["line"])
        elif s == "Questions":
            feedback(page, page.locator(".stage .card").first, "They are afraid because everything has changed.")
        elif s == "Your way":
            feedback(page, page.locator(".stage"), "I would say this to my brother when he is late again.", "Get feedback")
        look(page, size, f"d{n}-5-{s.split()[0].lower()}")
        if page.locator(".sticky .primary").inner_text() == "Finish":
            break
        nxt(page)
    finish(page, size, f"d{n}-5-done")
    cards = {c["id"]: c for c in read("culture.json")}
    for i, c in enumerate(b["culture"]):
        go(page, f"#/culture/{c}")
        page.wait_for_selector("h1")
        check(f"culture {c}: right card", cards[c]["title"] in main_text(page))
        look(page, size, f"d{n}-5-culture{i + 1}")
        if i == 0:
            feedback(page, page.locator(".card", has_text="Your turn"), "Ha, I know. What happened next?")
        press(page, "Got it")
        page.wait_for_timeout(200)
    page.locator(".finish").wait_for()


def pron(page, size, n, x):
    go(page, f"#/speaking/pron/{x['id']}")
    while True:
        s = step(page)
        if s == "Words":
            word = re.sub(r"\s*\([^)]*\)", "", x["words"][0]).strip()
            say(page, page.locator(".word-drill .mic").first, word)
            check(f"{x['id']}: word recognised", "Recognised as" in main_text(page) and page.locator(".word-drill .good").count() > 0, word)
        elif s == "Ear test":
            for _ in range(10):
                page.evaluate("__spoken.length = 0")
                press(page, "Play the word")
                page.wait_for_function("__spoken.length > 0")
                page.wait_for_timeout(50)
                said = page.evaluate("__spoken.map(s => s.text).join(' ')")
                options = page.locator(".options.two .option")
                shown = [re.sub(r"\s*\([^)]*\)", "", o).strip() for o in options.all_inner_texts()]
                options.nth(shown.index(said) if said in shown else 0).click()
                page.get_by_role("button", name=re.compile("^(Next|See the result)$")).click()
            check(f"{x['id']}: ear test 10 of 10", "10 of 10 right" in main_text(page), main_text(page)[:200])
        elif s == "Compare":
            page.locator(".recordbox .mic").click()
            page.wait_for_function("document.querySelector('.recordbox .mic').classList.contains('on')")
            page.wait_for_timeout(500)
            page.locator(".recordbox .mic").click()
            page.get_by_role("button", name="Play both").wait_for()
        elif s in ("Sentences", "Twister"):
            line = x["sentences"][0] if s == "Sentences" else x["twister"]
            say(page, page.locator(".shadow-line .mic").first, line)
            check(f"{x['id']}: {s} scored 100%", "100%" in main_text(page), line)
        look(page, size, f"d{n}-6-pron-{s.split()[0].lower()}")
        if page.locator(".sticky .primary").inner_text() == "Finish":
            break
        nxt(page)
    finish(page, size, f"d{n}-6-pron-done")


def social(page, size, n, x, net, key):
    tag = f"d{n}-6-{'chat' if key else 'role'}"
    calls = net["gemini"]
    page.evaluate("k => import('./js/core.js').then(c => c.setting({geminiKey: k}))", "test-key" if key else "")
    if key:  # the no-key round finished the lesson, so it starts again from the first step
        page.evaluate("id => import('./js/core.js').then(c => { delete c.pageState('speaking').items[id]; c.savePage('speaking'); })", x["id"])
    go(page, f"#/speaking/social/{x['id']}")
    while True:
        s = step(page)
        if s == "Conversation":
            press(page, "Start the conversation")
            page.locator(".bubble").first.wait_for()
            for i in range(2):
                count = page.locator(".bubble").count()
                page.locator(".clear .answer .field").fill("Hi, nice to meet you. I am agree with that idea.")
                press(page, "Send")
                page.wait_for_function("n => document.querySelectorAll('.bubble').length >= n", arg=count + 2)
                page.wait_for_timeout(100)
            look(page, size, f"{tag}-talk")
            press(page, "Finish and get feedback")
            page.locator(".report").wait_for()
        elif s == "Your turn":
            for i in range(page.locator(".stage .card .answer").count()):
                feedback(page, page.locator(".stage > .stack > .card, .stage .stack .card").nth(i), "Hello, nice to meet you. Could you help me with this, please?")
        elif s == "Phrases":
            line, _, note = x["phrases"][0].partition(" (")
            page.evaluate("__spoken.length = 0")
            page.locator(".shadow-line .audio").first.click()
            page.wait_for_function("__spoken.length > 0")
            spoken = page.evaluate("__spoken.map(s => s.text).join(' ')")
            check(f"{x['id']}: tone note shown, not spoken", note[1:-1] in main_text(page) and note[:-1] not in spoken, spoken)
            say(page, page.locator(".shadow-line .mic").first, line)
            check(f"{x['id']}: phrase scored without the note", "100%" in main_text(page), line)
        look(page, size, f"{tag}-{s.split()[0].lower()}")
        if page.locator(".sticky .primary").inner_text() == "Finish":
            break
        nxt(page)
    finish(page, size, f"{tag}-done")
    check(f"day {n}: {'Gemini partner used' if key else 'no key, no Gemini call'}", (net["gemini"] > calls) == key)
    page.evaluate("import('./js/core.js').then(c => c.setting({geminiKey: ''}))")


def talk(page, size, n, topic):
    go(page, "#/speaking/talk")
    check(f"day {n}: planned topic", topic in main_text(page))
    page.get_by_label("Notes").fill("who, where, why")
    look(page, size, f"d{n}-6-talk-plan")
    press(page, "I am ready to talk")
    page.evaluate("__say.push('hello my name is Sana and I live in Lahore', 'I work in a small office and I like my job because the people are kind')")
    press(page, "Start talking")
    page.get_by_label("What you said").wait_for()
    press(page, "Get feedback")
    page.locator(".feedback").first.wait_for()
    look(page, size, f"d{n}-6-talk-feedback")


def reading(page, size, n, b):
    x = next(r for r in read("readings.json") if r["id"] == b["reading"])
    go(page, f"#/reading/{x['id']}")
    look(page, size, f"d{n}-7-start")
    press(page, "Start reading")
    check(f"day {n}: lead-in shown when there is one", ("Before you read" in main_text(page)) == bool(x.get("context")))
    page.locator(".reader .tap.gloss").first.click()
    page.locator("dialog .def").wait_for()
    shot(page, f"walk-{size}-d{n}-7-gloss")
    page.keyboard.press("Escape")
    page.locator(".reader .tap:not(.gloss)", has_text=re.compile("^[a-z]{5,}$")).first.click()
    page.wait_for_function("document.querySelector('dialog .sense-mini, dialog .big')")
    check(f"day {n}: tapped word explained", "undefined" not in page.locator("dialog").inner_text())
    shot(page, f"walk-{size}-d{n}-7-lookup")
    page.keyboard.press("Escape")
    press(page, "I have finished reading")
    look(page, size, f"d{n}-7-read")
    nxt(page)
    look(page, size, f"d{n}-7-words")
    nxt(page)
    for i, q in enumerate(x["questions"]):
        box = page.locator(".question").nth(i)
        if "options" in q:
            box.locator(".option").nth(q["answer"]).click()
        else:
            box.locator(".field").fill(q["answers"][0])
            press(box, "Check")
        check(f"{x['id']} question {i + 1}: model answer accepted", "Right." in box.inner_text(), q["q"])
    look(page, size, f"d{n}-7-questions")
    nxt(page)
    look(page, size, f"d{n}-7-grammar")
    nxt(page)
    feedback(page, page.locator(".stage"), "The story is about a man who meets a stranger and learns something.", "Get feedback")
    look(page, size, f"d{n}-7-retell")
    finish(page, size, f"d{n}-7-done")


def writing(page, size, n, b, net, real=True):
    x = next(w for w in read("writing.json") if w["id"] == b["task"])
    go(page, f"#/writing/{x['id']}")
    look(page, size, f"d{n}-8-plan")
    nxt(page)
    page.locator("textarea.editor").fill("He have a new job in the city. " + x["model"])
    look(page, size, f"d{n}-8-write")
    nxt(page)
    net["real_lt"], before = real, net["lt"]
    press(page, "Check my text")
    page.locator(".report .card").first.wait_for(timeout=40000)
    net["real_lt"] = False
    if real:
        check(f"day {n}: real LanguageTool finds the mistake", net["lt"] == before + 1 and page.locator(".lt").count() >= 1 and "have" in " ".join(page.locator(".lt").all_inner_texts()), str(page.locator(".lt").all_inner_texts()))
        page.locator(".lt").first.click()
        shot(page, f"walk-{size}-d{n}-8-rule")
        page.keyboard.press("Escape")
    look(page, size, f"d{n}-8-check")
    nxt(page)
    page.locator("textarea.editor").fill("He has a new job in the city. " + x["model"])
    page.wait_for_function("document.querySelectorAll('ins').length > 0")
    look(page, size, f"d{n}-8-rewrite")
    nxt(page)
    look(page, size, f"d{n}-8-compare")
    finish(page, size, f"d{n}-8-done")


def day(page, size, n, net):
    plan = read(f"days/{n:03}.json")
    b = {x["id"]: x for x in plan["blocks"]}
    go(page, "#/today")
    check(f"day {n}: {len(b)} blocks, all with content", page.locator(".block").count() == len(b) and "arrives soon" not in main_text(page))
    check(f"day {n}: 480 minutes", sum(x["mins"] for x in plan["blocks"]) == 480)
    look(page, size, f"d{n}-0-today")
    review(page, size, n)
    vocab(page, size, n, b["vocab"])
    grammar(page, size, n, b["grammar"])
    listening(page, size, n, b["listening"])
    scene(page, size, n, b["scene"])
    pron(page, size, n, next(p for p in read("pron.json") if p["id"] == b["speaking"]["pron"]))
    x = next(s for s in read("social.json") if s["id"] == b["speaking"]["social"])
    social(page, size, n, x, net, False)
    talk(page, size, n, b["speaking"]["talk"])
    social(page, size, n, x, net, True)
    reading(page, size, n, b["reading"])
    writing(page, size, n, b["writing"], net)
    if "test" in b:
        cu.look = lambda p, s, name: look(p, s, f"d{n}-9-{name}")
        go(page, "#/tests/weekly")
        press(page, "Start the test")
        page.wait_for_selector(".test-item")
        cu.take_test(page, size, "weekly")
        page.wait_for_selector("textarea.editor")
        page.locator("textarea.editor").fill("I had a good week with my family. " * 12)
        press(page, "I have finished: check it")
        page.wait_for_selector(".report .card")
        page.get_by_role("button", name=re.compile("A clear, detailed text")).click()
        press(page, "Next part")
        page.wait_for_selector("text=Your topic")
        press(page, "I am ready to talk")
        press(page, "Type my talk")
        page.get_by_label("What you said").fill("I want to talk about my week because it was a good one.")
        press(page, "Get feedback")
        page.locator(".feedback").first.wait_for()
        page.get_by_role("button", name=re.compile("Fluent enough")).click()
        press(page, "Finish the test")
        page.wait_for_selector("text=Skill by skill")
        look(page, size, f"d{n}-9-weekly-result")
    # mark by hand what the pages did not mark themselves
    go(page, "#/today")
    st = state(page)["day"]["blocks"]
    alone = [i for i in b if st.get(i, {}).get("done")]
    check(f"day {n}: the pages mark their own blocks as done", set(b) - set(alone) <= {"review"}, str(set(b) - set(alone)))
    while page.get_by_role("button", name="Mark as done").count():
        press(page, "Mark as done")
        page.wait_for_timeout(250)
    check(f"day {n}: all blocks done", f"{len(b)} of {len(b)} blocks done" in main_text(page))
    look(page, size, f"d{n}-0-today-done")
    go(page, "#/progress")
    look(page, size, f"d{n}-progress")


NEXT_DAY = """for (const k in S.srs) S.srs[k].due = c.addDays(S.srs[k].due, -%d); for (const s of S.slips) s.due = c.addDays(s.due, -%d);
  for (const k of ['talks']) for (const x of (S.pages.speaking?.[k] || [])) x.day = c.addDays(x.day, -%d); if (S.pages.speaking) S.pages.speaking.talk = null; if (S.pages.culture) S.pages.culture.seen = {};
  S.day = {n: 0, date: '', blocks: {}}; S.profile.start = c.addDays(c.dateKey(), -%d);"""


def walk(browser, size):
    where = {"name": f"{size} walk"}
    ctx, page, net = open_page(browser, size)
    watch(page, where)
    press(page, "Start day 1 today")
    page.wait_for_timeout(500)
    for n, gone in ((1, 0), (2, 1), (7, 5)):
        print(f"  day {n}")
        where["name"] = f"{size} day {n}"
        if gone:
            put_state(page, NEXT_DAY % (gone, gone, gone, n - 1))
        day(page, size, n, net)
    go(page, "#/settings")
    look(page, size, "settings")
    page.get_by_role("link", name=re.compile("About, credits")).click()
    page.wait_for_selector("text=What this app cannot do")
    look(page, size, "about")
    ctx.close()


def items(browser):
    """Every item of every pool, step by step, at the phone size; the first screen at the laptop size too."""
    where = {"name": "items"}
    ctx, page, _ = open_page(browser, "phone", real_media=False)
    watch(page, where)
    page.evaluate("import('./js/core.js').then(c => c.profile({start: c.dateKey()}))")
    pools = [("grammar", "#/grammar/", "grammar.json"), ("listening", "#/listening/", "listening.json"), ("scenes", "#/scenes/", "scenes.json"), ("readings", "#/reading/", "readings.json"),
             ("writing", "#/writing/", "writing.json"), ("pron", "#/speaking/pron/", "pron.json"), ("social", "#/speaking/social/", "social.json")]
    for name, address, file in pools:
        pool, steps = read(file), 0
        for x in pool:
            where["name"] = f"item {x['id']}"
            go(page, address + x["id"])
            check(f"{x['id']}: opens", page.locator(".steps").count() == 1 and x["title"] in main_text(page))
            if name == "readings":
                press(page, "Start reading")
            while page.locator(".steps").count():
                s = step(page)
                steps += 1
                t.passed += clean(page, f"{x['id']} {s}")
                layout(page, f"{x['id']} {s}")
                if s == "Drills":
                    drills(page, "phone", x, wrong_first=False)
                nxt(page)
            page.locator(".finish").wait_for()
        print(f"  {name}: {len(pool)} items, {steps} steps")
    cards = read("culture.json")
    for c in cards:
        where["name"] = f"item {c['id']}"
        go(page, f"#/culture/{c['id']}")
        check(f"{c['id']}: opens", c["title"] in main_text(page))
        t.passed += clean(page, c["id"])
        layout(page, c["id"])
    print(f"  culture: {len(cards)} cards")
    page.set_viewport_size({"width": 1366, "height": 768})
    for name, address, file in pools + [("culture", "#/culture/", "culture.json")]:
        for x in read(file):
            where["name"] = f"laptop {x['id']}"
            go(page, address + x["id"])
            t.passed += clean(page, where["name"])
            layout(page, where["name"])
    ctx.close()


def chats(browser):
    """A group chat is written, in bubbles, without voices or microphones; an exam talk is spoken."""
    where = {"name": "chats"}
    for size in ("phone", "laptop"):
        ctx, page, _ = open_page(browser, size, real_media=False)
        watch(page, where)
        x = next(s for s in read("social.json") if s["kind"] == "groupchat")
        for key in ("", "test-key"):
            page.evaluate("k => import('./js/core.js').then(c => { c.setting({geminiKey: k}); delete c.pageState('speaking').items; c.savePage('speaking'); c.pageState('speaking').items = {}; })", key)
            page.evaluate("__spoken.length = 0")
            go(page, f"#/speaking/social/{x['id']}")
            while page.locator(".steps").count():
                s = step(page)
                check(f"{size} chat {s}: no microphone or voice buttons", page.locator("#main .mic, #main .audio").count() == 0)
                if s == "Conversation":
                    press(page, "Start the conversation")
                    page.locator(".clear .answer .field").fill("im in! what time?")
                    press(page, "Send")
                    page.wait_for_function("document.querySelectorAll('.bubble').length >= 3")
                    page.wait_for_timeout(100)
                elif s == "Your turn":
                    feedback(page, page.locator(".stage .stack .card").first, "im in! what time?")
                if s in ("Conversation", "Your turn", "Phrases", "Model"):
                    check(f"{size} chat {s}: bubbles", page.locator(".bubble.typed").count() >= 1)
                look(page, size, f"chat-{'key' if key else 'nokey'}-{s.split()[0].lower()}")
                nxt(page)
            check(f"{size} chat: nothing was spoken", page.evaluate("__spoken.length") == 0)
        ctx.close()


def words(browser):
    where = {"name": "words"}
    ctx, page, _ = open_page(browser, "phone", real_media=False)
    watch(page, where)
    page.evaluate("import('./js/core.js').then(c => c.setting({adult: true}))")
    for deck in ("slang", "abbr", "phrasal", "idioms", "ielts", "notorious", "slang-old", "looked-up"):
        ws = cu.DECKS[deck]
        sample = ws[::max(1, len(ws) // 100)][:100]
        for w in sample:
            where["name"] = f"{deck} {w['word']}"
            go(page, f"#/word/{w['id']}")
            text = main_text(page)
            check(f"{deck} {w['word']}: full card", w["word"] in text and all(s["def"] in text for s in w["senses"]))
            t.passed += clean(page, where["name"])
            layout(page, where["name"])
        shot(page, f"walk-phone-deck-{deck}", True)
        print(f"  {deck}: {len(sample)} cards")
    go(page, "#/vocab/sweep")
    first = page.locator(".sweep li").first
    check("sweep: meaning hidden before the answer", first.locator(".sweep-more").inner_text() == "")
    press(first, "Not sure")
    x = read("core3000.json")[0]
    check("sweep: meaning, Urdu, example and note after it", all(x[k] in first.inner_text() for k in ("meaning", "ur", "ex", "note")), first.inner_text())
    page.locator(".sweep li").nth(1).get_by_role("button", name="Know", exact=True).click()
    look(page, "phone", "sweep")
    # everyday words are not "rare", unusual ones are
    page.goto(BASE + "#/library")
    page.wait_for_selector("input[type=file]", state="attached")
    book = "The children went to the house with their mother and saw twelve horses near the kitchen window on Tuesday. A magnanimous locksmith whispered. " * 6
    page.locator("input[type=file]").set_input_files({"name": "home.txt", "mimeType": "text/plain", "buffer": book.encode()})
    page.wait_for_selector(".file")
    page.get_by_role("link", name="Mine this file").click()
    page.wait_for_selector(".mined")
    found = page.locator(".mined strong").all_inner_texts()
    check("library: house and kitchen are not rare", "locksmith" in found and not set(found) & {"house", "children", "went", "twelve", "kitchen", "horses", "horse", "window", "mother", "their"}, str(found))
    # a retired or misspelt model gives a message that names Settings
    ctx.route("https://generativelanguage.googleapis.com/**", lambda r: r.fulfill(status=200, headers={**CORS, "Access-Control-Allow-Headers": "*"}) if r.request.method == "OPTIONS" else r.fulfill(
        status=404, json={"error": {"code": 404, "message": "models/gemini-old is not found for API version v1beta", "status": "NOT_FOUND"}}, headers=CORS))
    t.errors, kept = [], t.errors
    page.evaluate("import('./js/core.js').then(c => c.setting({geminiKey: 'test-key', model: 'gemini-old'}))")
    go(page, "#/settings")
    press(page, "Test the key")
    page.wait_for_selector("text=is not available")
    check("wrong model: message points to Settings", "gemini-old" in main_text(page) and "Open Settings" in main_text(page) and "Use the standard model" in main_text(page))
    shot(page, "walk-phone-wrong-model", True)
    press(page, "Use the standard model")
    check("wrong model: one press brings the default back", state(page)["settings"]["model"] == "")
    t.errors = kept + [e for e in t.errors if "404" not in e]
    ctx.close()


def subpath(browser):
    """The site inside a folder, as on https://<user>.github.io/fluent180/."""
    port, where, missing = PORT + 1, {"name": "subpath"}, []
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--directory", str(t.ROOT.parent)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        home = f"http://localhost:{port}/{t.ROOT.name}/"
        for _ in range(50):
            try:
                urllib.request.urlopen(home, timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            ctx = browser.new_context(viewport={"width": 390, "height": 844})
            page = ctx.new_page()
            watch(page, where)
            page.on("response", lambda r: missing.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            asked = []
            page.on("request", lambda r: asked.append(r.url))
            page.goto(home)
            page.wait_for_selector(".blocks .card")
            page.wait_for_function("navigator.serviceWorker.controller")
            info = page.evaluate("""async () => { const r = await navigator.serviceWorker.getRegistration(), m = await (await fetch(document.querySelector('link[rel=manifest]').href)).json(), base = document.querySelector('link[rel=manifest]').href;
              const icons = await Promise.all(m.icons.map(async i => (await fetch(new URL(i.src, base))).status));
              return {scope: r.scope, start: new URL(m.start_url, base).href, mscope: new URL(m.scope, base).href, icons}; }""")
            check("subpath: worker and manifest stay in the folder", info["scope"] == home and info["mscope"] == home and info["start"] == home + "#/today" and set(info["icons"]) == {200}, str(info))
            cdp = ctx.new_cdp_session(page)
            problems = cdp.send("Page.getInstallabilityErrors").get("installabilityErrors", [])
            # a private test window can never install, everything else would be our mistake
            check("subpath: installable", not [p for p in problems if p["errorId"] != "in-incognito"], str(problems))
            check("subpath: manifest without errors", not cdp.send("Page.getAppManifest").get("errors"), "")
            for h in ("#/vocab", "#/grammar/articles-1", "#/listening/li-001", "#/scenes/sc-001", "#/speaking", "#/reading/rd-001", "#/writing/wr-001", "#/culture", "#/tests", "#/library", "#/progress", "#/settings", "#/about", "#/today"):
                go(page, h)
                t.passed += clean(page, f"subpath {h}")
            check("subpath: nothing asked outside the folder", not [u for u in asked if not u.startswith((home, "blob:", "data:"))], str([u for u in asked if not u.startswith(home)][:4]))
            check("subpath: no missing files", not missing, str(missing[:5]))
            page.wait_for_timeout(1500)
            where["name"] = "subpath offline"
            ctx.set_offline(True)
            server.terminate()
            server.wait()
            page.reload()
            page.wait_for_selector(".blocks .card")
            check("subpath offline: today after a reload", page.locator(".block").count() == 8)
            for h in ("#/vocab", "#/grammar/articles-1", "#/reading/rd-001", "#/writing/wr-001", "#/about"):
                go(page, h)
                t.passed += clean(page, f"offline {h}")
            check("subpath offline: styles and Urdu font", page.evaluate("document.fonts.load('20px \"Noto Nastaliq Urdu\"', 'اردو').then(f => f.length > 0)"))
            shot(page, "walk-phone-subpath-offline")
            ctx.close()
    finally:
        server.terminate()
        server.wait()


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    t.SHOTS.mkdir(parents=True, exist_ok=True)
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--directory", str(t.ROOT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE, timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", f"--use-file-for-fake-audio-capture={t.MIC}", "--autoplay-policy=no-user-gesture-required"])
            steps = {"walk phone": lambda b: walk(b, "phone"), "walk laptop": lambda b: walk(b, "laptop"), "chats": chats, "items": items, "words": words, "subpath": subpath}
            for name in sys.argv[1:] or steps:
                print("-", name)
                try:
                    steps[name](browser)
                except Exception as e:
                    check(f"{name}: finished", False, str(e)[:700])
                    for c in browser.contexts:
                        if c.pages:
                            c.pages[0].screenshot(path=t.SHOTS / f"walk-FAIL-{name.replace(' ', '-')}.png")
                        c.close()
            browser.close()
    finally:
        server.terminate()
        server.wait()
    for e in t.errors:
        print("CONSOLE", e)
    print(f"{t.passed} checks passed, {len(t.failed)} failed, {len(t.errors)} console errors")
    return 1 if t.failed or t.errors else 0


if __name__ == "__main__":
    sys.exit(main())
