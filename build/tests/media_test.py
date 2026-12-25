"""Browser test of Listening, Scenes, Reading and My library, with the fixtures in build/tests/fixtures.

    python build/tests/media_test.py [step names]

Uses its own web server on port 8793 and stops it at the end. The step "real media" plays the real
mp3 and the real YouTube player; every other step answers outside requests by itself.
"""
import io
import json
import re
import subprocess
import sys
import time
import urllib.request
import wave
import zipfile
from pathlib import Path

from playwright.sync_api import sync_playwright

import core_test as t
from core_test import check, go, layout, shot, watch

t.PORT = 8793
t.BASE = BASE = f"http://localhost:{t.PORT}/"
FIX = Path(__file__).parent / "fixtures"
DATA = {n: json.loads((FIX / f"{n}.json").read_text(encoding="utf-8")) for n in ("listening", "scenes", "readings")}
CORS = {"Access-Control-Allow-Origin": "*"}

VOICES = """(list => {
  window.__spoken = [];
  const synth = {speaking: false, getVoices: () => list.map(lang => ({lang, name: 'Test ' + lang})), addEventListener() {}, removeEventListener() {}, cancel() {},
    speak(u) { window.__spoken.push({text: u.text, lang: u.lang, rate: u.rate}); setTimeout(() => u.onend && u.onend(), 5); }};
  Object.defineProperty(window, 'speechSynthesis', {value: synth, configurable: true});
  window.SpeechSynthesisUtterance = class { constructor(text) { this.text = text; } };
})(%s)"""
TUBE = """<body style="margin:0;background:#222;color:#fff">Test player<script>
  let at = 20, on = false; const tell = info => parent.postMessage(JSON.stringify({event: 'infoDelivery', info}), '*'); window.log = [];
  addEventListener('message', e => { const m = JSON.parse(e.data); log.push(m);
    if (m.event === 'listening') { on = true; tell({playerState: 1, currentTime: at}); }
    if (m.func === 'seekTo') { at = m.args[0]; tell({currentTime: at}); }
    if (m.func === 'pauseVideo') tell({playerState: 2}); });
</script></body>"""


def state(page):
    page.wait_for_timeout(700)  # a tick of the timer can restart the 400 ms saving delay once
    return t.state(page)


def tone(secs=100, rate=8000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(1); w.setframerate(rate)
        w.writeframes(bytes(128 + (20 if (i // 20) % 2 else -20) for i in range(rate)) * secs)
    return buf.getvalue()


def answer(items):
    return lambda r: r.fulfill(json=items)


WAV = tone()


def sound(route):
    m = re.match(r"bytes=(\d+)-(\d*)", route.request.headers.get("range", ""))
    a = int(m[1]) if m else 0
    b = min(int(m[2]) if m and m[2] else len(WAV) - 1, len(WAV) - 1)
    route.fulfill(status=206, body=WAV[a:b + 1], headers={"Content-Type": "audio/wav", "Accept-Ranges": "bytes", "Content-Range": f"bytes {a}-{b}/{len(WAV)}"})


def context(browser, size, voices=("en-GB", "en-US", "en-IN"), stt=True, fixtures=True, media=True):
    w, h = t.SIZES[size]
    ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=size == "phone", permissions=["microphone"], service_workers="block")
    t.outside(ctx)
    asked = []
    if fixtures:
        for name, items in DATA.items():
            ctx.route(f"**/data/{name}.json", answer(items))
        day = json.loads((t.ROOT / "data/days/001.json").read_text(encoding="utf-8"))
        for b in day["blocks"]:
            b.update({"listening": {"lessons": ["li-001", "li-002"]}, "scene": {"scene": "sc-001", "culture": []}, "reading": {"reading": "rd-001"}}.get(b["id"], {}))
        ctx.route("**/data/days/001.json", lambda r: r.fulfill(json=day))
    if media:
        ctx.route("https://archive.org/**", lambda r: (asked.append(r.request.url), sound(r)))
        ctx.route("https://www.youtube-nocookie.com/**", lambda r: (asked.append(r.request.url), r.fulfill(content_type="text/html", body=TUBE)))
    page = ctx.new_page()
    if voices is not None:
        page.add_init_script(VOICES % json.dumps(list(voices)))
    if stt:
        page.add_init_script(t.FAKE_STT)
    page.set_default_timeout(12000)
    return ctx, page, asked


def open_at(page, hash_):
    page.goto(BASE + hash_)
    page.wait_for_selector("#main .page > *")
    page.wait_for_timeout(300)


def nxt(page):
    page.locator(".sticky .primary").click()
    page.wait_for_timeout(120)


def step(page):
    return page.locator(".steps .on").inner_text().split(". ")[1]


def say_it(page, mic, text):
    page.evaluate("t => __say.push(t)", text)
    mic.click()


def look(page, size, name):
    layout(page, f"{size} {name}")
    shot(page, f"{size}-{name}", True)


def listening(browser, size):
    where = {"name": f"{size} listening"}
    ctx, page, asked = context(browser, size)
    watch(page, where)
    open_at(page, "#/today")
    links = page.locator('[data-block="listening"] a, [data-block="scene"] a, [data-block="reading"] a').evaluate_all("l => l.map(a => a.hash)")
    check("today links to our pages", {"#/listening/li-001", "#/scenes/sc-001", "#/reading/rd-001"} <= set(links), str(links))
    go(page, "#/listening")
    look(page, size, "listening-list")
    count = lambda: page.locator(".page > .stack:last-child .lesson").count()
    check("listening: all lessons", count() == 3)
    page.get_by_label("Any accent").select_option("en-GB")
    check("listening: accent filter", count() == 1)
    page.get_by_label("Any accent").select_option("")
    page.get_by_label("Any kind").select_option("talk")
    check("listening: kind filter", count() == 2)

    go(page, "#/listening/li-001")
    check("lesson: starts with Prepare", step(page) == "Prepare")
    page.get_by_role("button", name="Add to my words").first.click()
    check("lesson: word saved", state(page)["mine"]["words"][0]["word"] == "peep")
    look(page, size, "li-1-prepare")
    nxt(page)
    check("lesson: nothing loaded before play", not asked, str(asked))
    look(page, size, "li-2-listen")
    page.get_by_role("button", name="Play", exact=True).click()
    page.wait_for_function("document.querySelector('audio').currentTime > 15.4")
    now = page.evaluate("document.querySelector('audio').currentTime")
    check("audio: starts at 15 s", 15 <= now < 20, str(now))
    page.get_by_label("Speed").select_option("0.75")
    check("audio: speed", page.evaluate("document.querySelector('audio').playbackRate") == 0.75)
    page.evaluate("document.querySelector('audio').currentTime = 60")
    page.wait_for_timeout(300)
    page.get_by_role("button", name="Back 5 seconds").click()
    page.wait_for_timeout(300)
    now = page.evaluate("document.querySelector('audio').currentTime")
    check("audio: back 5 seconds", 55 <= now < 57, str(now))
    page.evaluate("document.querySelector('audio').currentTime = 92.6")
    page.wait_for_function("document.querySelector('audio').paused")
    check("audio: stops at the end mark", page.evaluate("document.querySelector('audio').currentTime") < 93.7)
    page.get_by_role("button", name="Play", exact=True).click()
    page.wait_for_function("document.querySelector('audio').currentTime < 20 && !document.querySelector('audio').paused")
    nxt(page)
    page.locator(".option").first.click()
    look(page, size, "li-3-gist")
    nxt(page)
    q = page.locator(".question")
    q.nth(0).locator(".field").fill("it had no pictures")
    q.nth(0).get_by_role("button", name="Check").click()
    check("detail: a negation is not taken as the answer", "Answer:" in q.nth(0).inner_text())
    q.nth(0).get_by_role("button", name="My answer means the same").click()
    say_it(page, q.nth(1).locator(".mic"), "I think they were pink")
    page.wait_for_function("document.querySelectorAll('.question .field')[1].value.includes('pink')")
    q.nth(1).get_by_role("button", name="Check").click()
    check("detail: spoken, tolerant", "Right." in q.nth(1).inner_text())
    q.nth(2).locator(".field").fill("up a tree")
    q.nth(2).get_by_role("button", name="Check").click()
    look(page, size, "li-4-detail")
    page.reload()
    page.wait_for_selector(".steps .on")
    check("lesson: resumes at the same step", step(page) == "Details", step(page))
    nxt(page)
    check("dictation: player hidden and paused", not page.locator(".player").is_visible() and page.evaluate("document.querySelector('audio').paused"))
    d = page.locator(".dictation")
    d.nth(0).locator(".audio").click()
    page.wait_for_function("__spoken.length > 0")
    check("dictation: lesson accent", page.evaluate("__spoken.at(-1).lang") == "en-US")
    d.nth(0).locator("textarea").fill("Suddenly a white rabbit with big eyes ran by her")
    d.nth(0).get_by_role("button", name="Check").click()
    text = d.nth(0).inner_text()
    check("dictation: word diff", d.nth(0).locator(".miss").all_inner_texts() == ["pink", "close"] and "Not in the sentence: big" in text, text)
    look(page, size, "li-5-dictation")
    nxt(page)
    check("transcript shown", "burning with curiosity" in page.locator(".reader").inner_text())
    page.locator(".tap", has_text="remarkable").first.click()
    check("transcript: glossary word opens", "unusual enough" in page.locator("dialog").inner_text())
    page.keyboard.press("Escape")
    look(page, size, "li-6-text")
    nxt(page)
    line = page.locator(".shadow-line").first
    say_it(page, line.locator(".mic").first, "oh dear oh dear I shall be late")
    line.locator(".score").wait_for()
    check("shadow: scored", "100%" in line.inner_text(), line.inner_text())
    second = page.locator(".shadow-line").nth(1)
    second.locator(".mic").first.click()  # refused microphone
    second.locator(".record").wait_for()
    check("shadow: refused microphone leaves a way on", "blocked" in second.inner_text())
    look(page, size, "li-7-shadow")
    nxt(page)
    page.locator(".recordbox .mic").click()
    page.wait_for_function("document.querySelector('.recordbox .mic').classList.contains('on')")
    page.wait_for_timeout(700)
    page.locator(".recordbox .mic").click()
    page.locator(".recordbox audio").wait_for()
    say_it(page, page.locator(".answer .mic"), "Alice sees a white rabbit and she follow it down a hole")
    page.wait_for_function("document.querySelector('.answer .field').value.includes('follow')")
    page.get_by_role("button", name="Get feedback").click()
    page.locator(".feedback").wait_for()
    check("speak: no-key feedback with model and checklist", "Compare with" in page.locator(".feedback").inner_text() and page.locator(".checks li").count() == 4)
    look(page, size, "li-8-speak")
    nxt(page)
    page.locator(".finish").wait_for()
    look(page, size, "li-9-done")
    st = state(page)
    rec = st["pages"]["listening"]["items"]["li-001"]
    check("lesson: done and marks saved", bool(rec["done"]) and rec["marks"]["detail"] == [1, 1, 0] and rec["marks"]["shadow"][0] == 1, str(rec))
    check("lesson: time goes to listening", st["log"][max(st["log"])].get("listening", 0) > 0)
    check("lesson: block stays open, next lesson offered", not st["day"]["blocks"]["listening"]["done"] and page.get_by_role("link", name="next lesson").count() == 1)

    page.get_by_role("link", name="next lesson").click()  # YouTube lesson
    page.wait_for_timeout(400)
    nxt(page)
    check("video: nothing loaded before play", not any("youtube" in u for u in asked) and "Turn captions off" in page.locator("#main").inner_text())
    look(page, size, "li-tube-poster")
    page.get_by_role("button", name=re.compile("Play the video")).click()
    page.wait_for_function("document.querySelector('.screen iframe')")
    page.wait_for_timeout(1500)
    look(page, size, "li-tube")
    frame = page.frames[-1]
    page.get_by_role("button", name="Back 5 seconds").click()
    page.get_by_label("Speed").select_option("1.25")
    page.wait_for_timeout(200)
    log = frame.evaluate("log")
    check("video: back and speed reach the player", any(m.get("func") == "seekTo" and m["args"][0] == 15 for m in log) and any(m.get("func") == "setPlaybackRate" and m["args"] == [1.25] for m in log), str(log))
    for _ in range(4):
        nxt(page)
    check("no transcript: summary instead", step(page) == "Summary" and "There is no transcript" in page.locator("#main").inner_text())
    for _ in range(3):
        nxt(page)
    page.locator(".finish").wait_for()
    check("all lessons done: block done", state(page)["day"]["blocks"]["listening"]["done"])
    go(page, "#/listening/li-003")
    nxt(page)
    page.get_by_role("button", name=re.compile("Play the video")).click()
    page.wait_for_timeout(300)
    check("video: start and end", "start=15" in asked[-1] and "end=135" in asked[-1], asked[-1])
    go(page, "#/listening")
    page.get_by_label("Done or not").select_option("yes")
    check("listening: done filter", count() == 2)
    go(page, "#/listening/li-999")
    check("unknown lesson", "not here yet" in page.locator("#main").inner_text())
    ctx.close()


def ears(browser, size):
    where = {"name": f"{size} ears"}
    ctx, page, _ = context(browser, size)
    watch(page, where)
    open_at(page, "#/listening/ears")
    page.get_by_role("button", name="Play the sentence").click()
    page.wait_for_function("__spoken.length > 0")
    names = {"en-GB": "British", "en-US": "American", "en-IN": "Indian"}
    right = names[page.evaluate("__spoken[0].lang")]
    page.get_by_role("button", name=right, exact=True).click()
    check("ears: which accent", "Right." in page.locator("#main").inner_text())
    look(page, size, "ears-which")
    page.get_by_role("button", name="Same or different?").click()
    page.evaluate("__spoken.length = 0")
    page.get_by_role("button", name="Play both").click()
    page.wait_for_function("__spoken.length > 1")
    page.wait_for_timeout(100)
    said = page.evaluate("__spoken")
    half = len(said) // 2
    same = "".join(s["text"] for s in said[:half]) == "".join(s["text"] for s in said[half:])
    check("ears: two different accents", said[0]["lang"] != said[-1]["lang"])
    page.get_by_role("button", name="The same words" if same else "Different words").click()
    check("ears: same or different", "Right." in page.locator("#main").inner_text(), str(said))
    look(page, size, "ears-same")
    page.get_by_role("button", name="Type it").click()
    page.evaluate("__spoken.length = 0")
    page.get_by_role("button", name="Play the sentence").click()
    page.wait_for_timeout(200)
    page.get_by_label("Type what you hear").fill(" ".join(page.evaluate("__spoken.map(s => s.text)")))
    page.get_by_role("button", name="Check").click()
    check("ears: typed", "Right." in page.locator("#main").inner_text())
    look(page, size, "ears-type")
    scores = state(page)["pages"]["listening"]["ears"]
    check("ears: a score per accent", sum(s["total"] for s in scores.values()) == 4 and all(s["right"] == s["total"] for s in scores.values()), str(scores))
    ctx.close()
    for voices, words in ((["en-US"], "only one English accent"), (["ur-PK"], "no English voice")):
        ctx, page, _ = context(browser, size, voices)
        watch(page, where)
        open_at(page, "#/listening/ears")
        page.wait_for_function("w => document.querySelector('#main').innerText.includes(w)", arg=words)
        check(f"ears: {words}", page.get_by_role("link", name="Open the lessons").count() == 1)
        look(page, size, f"ears-voices-{len(voices[0])}-{voices[0][:2]}")
        ctx.close()


def scenes(browser, size):
    where = {"name": f"{size} scenes"}
    ctx, page, asked = context(browser, size)
    watch(page, where)
    open_at(page, "#/scenes")
    check("scenes: list by work", page.locator(".page > .stack:last-child h2").count() == 3)
    look(page, size, "scenes-list")
    go(page, "#/scenes/sc-001")
    look(page, size, "sc-1-context")
    nxt(page)
    check("scene: watch, no autoload", step(page) == "Watch" and not asked)
    look(page, size, "sc-2-watch")
    page.get_by_role("button", name=re.compile("Play the video")).click()
    page.wait_for_timeout(1300)
    nxt(page)
    above = page.evaluate("document.querySelector('.stage').getBoundingClientRect().top < document.querySelector('.player').getBoundingClientRect().top")
    check("scene: answer box above the video", above and step(page) == "What you caught")
    page.locator(".stage textarea").fill("your time is limited so don't waste it")
    page.get_by_role("button", name="Compare").click()
    check("scene: key lines after the guess", page.locator(".stage .notes li").count() == 2)
    page.locator(".stage textarea").fill("something then stay hungry stay foolish")
    page.get_by_role("button", name="Compare").click()
    check("scene: caught line is marked", page.locator(".stage .chip.good").count() == 1)
    look(page, size, "sc-3-catch")
    nxt(page)
    check("scene: line with both meanings", all(w in page.locator(".stage").inner_text() for w in ("What the words say", "What is really being said", "Notes")))
    page.evaluate("__spoken.length = 0")
    page.locator(".stage .card .audio").first.click()
    page.wait_for_function("__spoken.length > 0")
    check("scene: heard in its accent", page.evaluate("__spoken[0].lang") == "en-US")
    look(page, size, "sc-4-lines")
    page.get_by_role("button", name="Next line").click()
    check("scene: next line", "Line 2 of 2" in page.locator(".stage").inner_text())
    for name in ("sc-5-words", "sc-6-pattern", "sc-7-shadow", "sc-8-questions", "sc-9-say"):
        nxt(page)
        look(page, size, name)
        if name == "sc-7-shadow":
            say_it(page, page.locator(".shadow-line .mic").nth(1), "stay hungry stay foolish")
            page.locator(".shadow-line .score").wait_for()
        if name == "sc-8-questions":
            page.locator(".stage .field").first.fill("I live my own life now.")
            page.get_by_role("button", name="Check my English").first.click()
            page.locator(".feedback").wait_for()
    page.wait_for_timeout(5500)  # one tick of the timer while the skill is "speaking"
    nxt(page)
    page.locator(".finish").wait_for()
    st = state(page)
    log = st["log"][max(st["log"])]
    check("scene: listening and speaking time, scene block", log.get("listening", 0) > 0 and log.get("speaking", 0) > 0 and st["day"]["blocks"]["scene"]["secs"] > 0 and st["day"]["blocks"]["scene"]["done"], str(log))
    go(page, "#/scenes/sc-002")
    nxt(page)
    check("book scene: reading mode", step(page) == "Read" and page.locator(".player").count() == 0)
    look(page, size, "sc-book")
    nxt(page)
    check("book scene: guess", step(page) == "Your guess")
    ctx.close()


def reading(browser, size):
    where = {"name": f"{size} reading"}
    ctx, page, _ = context(browser, size)
    watch(page, where)
    open_at(page, "#/reading")
    look(page, size, "reading-list")
    go(page, "#/reading/rd-001")
    look(page, size, "rd-0-start")
    page.get_by_role("button", name="Start reading").click()
    check("reading: italics, no underscores", page.locator(".reader em").inner_text() == "the" and "_" not in page.locator(".reader").inner_text())
    page.locator(".tap", has_text=re.compile("^gibe$")).click()
    check("reading: glossary sheet", "unkind joke" in page.locator("dialog").inner_text())
    page.wait_for_timeout(300)
    shot(page, f"{size}-rd-gloss")
    page.keyboard.press("Escape")
    page.locator(".tap", has_text=re.compile("^Bohemian$")).click()
    page.get_by_role("button", name="Add to my words").click()  # the online answer comes from the test
    check("reading: online word saved", state(page)["mine"]["words"][0]["word"] == "zephyr")
    page.keyboard.press("Escape")
    page.get_by_role("button", name="I have finished reading").click()
    check("reading: impossible speed refused", "too fast" in page.locator("#main").inner_text() and not state(page)["pages"]["reading"].get("speeds"))
    page.get_by_role("button", name="Read it again, timed").click()
    secs = 40
    page.wait_for_timeout(secs * 1000)
    page.get_by_role("button", name="I have finished reading").click()
    speed = state(page)["pages"]["reading"]["speeds"][0]["wpm"]
    want = DATA["readings"][0]["words"] / secs * 60
    check("reading: words per minute", abs(speed - want) < want * 0.12, f"{speed} for {want:.0f}")
    look(page, size, "rd-1-read")
    nxt(page)
    look(page, size, "rd-2-words")
    nxt(page)
    page.locator("summary").click()
    check("reading: look back", page.locator("details .reader p").count() == 2)
    page.locator("summary").click()
    page.locator(".question .field").first.fill("The woman.")
    page.locator(".question .field").first.press("Enter")
    page.locator(".option").first.click()
    check("reading: answers", page.locator(".question p.good").count() == 2)
    look(page, size, "rd-3-questions")
    nxt(page)
    look(page, size, "rd-4-grammar")
    nxt(page)
    look(page, size, "rd-5-retell")
    nxt(page)
    page.locator(".finish").wait_for()
    st = state(page)
    check("reading: done, time and block", st["pages"]["reading"]["items"]["rd-001"]["done"] and st["log"][max(st["log"])].get("reading", 0) > 5 and st["day"]["blocks"]["reading"]["done"], str((st["pages"]["reading"], st["log"], st["day"]["blocks"]["reading"])))
    ctx.close()


SRT = """1
00:00:01,000 --> 00:00:03,000
<i>I was going to tell you</i>

2
00:00:03,100 --> 00:00:05,000
about the serendipitous meeting.

3
00:00:06,000 --> 00:00:07,500
[door slams]

4
00:00:08,000 --> 00:00:09,000
JOHN: Don't look at me like that!

""" + "\n".join(f"{i}\n00:01:{i:02},000 --> 00:01:{i:02},900\nThis is line number {i}.\n" for i in range(5, 40))


def make_epub(drm=False):
    long = " ".join(["The keeper walked along the promontory and watched the grey water."] * 6)
    page = lambda title, body: f'<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>x</title><style>p{{}}</style></head><body><h1>{title}</h1>{body}<script>window.HACKED=1</script></body></html>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="OEBPS/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("OEBPS/book.opf", '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>The Lighthouse</dc:title><dc:creator>Test Author</dc:creator></metadata>'
                   '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="a" href="text/one%20a.xhtml" media-type="application/xhtml+xml"/><item id="b" href="text/two.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="nav"/><itemref idref="a"/><itemref idref="b"/></spine></package>')
        z.writestr("OEBPS/nav.xhtml", page("Contents", '<nav><ol><li><a href="text/one%20a.xhtml">1. The storm</a></li><li><a href="text/two.xhtml#p">2. The calm</a></li></ol></nav>'))
        z.writestr("OEBPS/text/one a.xhtml", page("Storm", "".join(f"<p>{i}. {long}</p>" for i in range(30)) + "<p>Caf&#233; &amp; tea<br/>again.</p>"))
        z.writestr("OEBPS/text/two.xhtml", page("Calm", f"<p>Quiet&nbsp;water. {long}</p>"))  # &nbsp; is not valid XML
        if drm:
            z.writestr("META-INF/encryption.xml", '<?xml version="1.0"?><encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><EncryptedData xmlns="http://www.w3.org/2001/04/xmlenc#"><EncryptionMethod Algorithm="http://www.w3.org/2001/04/xmlenc#aes128-cbc"/></EncryptedData></encryption>')
    return buf.getvalue()


def library(browser, size):
    where = {"name": f"{size} library"}
    ctx, page, _ = context(browser, size)
    watch(page, where)
    away = []
    page.on("request", lambda r: away.append(r.url) if r.method != "GET" or not r.url.startswith(BASE) else None)
    open_at(page, "#/library")
    check("library: says that files stay here", "never uploaded" in page.locator("#main").inner_text())
    look(page, size, "library-empty")
    body = " ".join(["The magnanimous captain walked slowly to the harbour with Rosalind."] * 12)
    txt = f"My Tale\n\nCHAPTER I\n\nCHAPTER II\n\nCHAPTER I. The Start\n\n{body}\n\nIt was “late”.\n\nCHAPTER II. The End\n\n{body}"
    files = [{"name": "tale.txt", "mimeType": "text/plain", "buffer": txt.encode("cp1252")}, {"name": "film.srt", "mimeType": "", "buffer": SRT.encode("utf-8-sig")},
             {"name": "lighthouse.epub", "mimeType": "application/epub+zip", "buffer": make_epub()}, {"name": "locked.epub", "mimeType": "", "buffer": make_epub(True)},
             {"name": "broken.epub", "mimeType": "", "buffer": b"nonsense"}, {"name": "photo.jpg", "mimeType": "", "buffer": b"x"}]
    page.locator("input[type=file]").set_input_files(files)
    page.wait_for_selector("text=3 files were added")
    text = page.locator("#main").inner_text()
    check("library: problems explained", all(w in text for w in ("copy-protected", "damaged", "Only .txt")), text)
    check("library: three files with sizes", page.locator(".file").count() == 3 and "Your files use" in text)
    look(page, size, "library-list")

    page.locator(".file", has_text="tale").get_by_role("link", name="Read").click()
    page.wait_for_selector(".reader")
    check("txt: chapters, contents list left out", page.get_by_label("Chapter").locator("option").all_inner_texts() == ["CHAPTER I. The Start", "CHAPTER II. The End"], str(page.get_by_label("Chapter").locator("option").all_inner_texts()))
    check("txt: old encoding read", "“late”" in page.locator(".reader").inner_text())
    look(page, size, "lib-txt")
    page.get_by_role("link", name="Mine this file").click()
    page.wait_for_selector(".mined")
    words = page.locator(".mined strong").all_inner_texts()
    check("mine: rare word in, name out", "magnanimous" in words and "rosalind" not in words, str(words))
    page.get_by_role("button", name="Add magnanimous to my words").click()
    look(page, size, "lib-mine")
    mine = state(page)
    check("mine: word saved without text from the file", "harbour" not in json.dumps(mine["mine"]) and (any(w["word"] == "magnanimous" for w in mine["mine"]["words"]) or mine["srs"]), str(mine["mine"]))

    go(page, "#/library")
    page.locator(".file", has_text="Lighthouse").get_by_role("link", name="Read").click()
    page.wait_for_selector(".reader")
    check("epub: chapter names from the contents", page.get_by_label("Chapter").locator("option").all_inner_texts() == ["1. The storm", "2. The calm"])
    check("epub: clean text, script not run", "Café & tea again." in page.locator(".reader").inner_text() and page.evaluate("window.HACKED") is None and "HACKED" not in page.locator(".reader").inner_text())
    look(page, size, "lib-epub")
    page.locator(".reader p").nth(20).evaluate("e => scrollTo(0, e.getBoundingClientRect().top + scrollY - 70)")
    page.wait_for_timeout(700)
    page.reload()
    page.wait_for_selector(".reader")
    page.wait_for_timeout(500)
    top = page.locator(".reader p").nth(20).evaluate("e => e.getBoundingClientRect().top")
    check("epub: position kept", 0 <= top < 200, str(top))
    page.get_by_role("button", name="Next part").click()
    page.wait_for_timeout(200)
    check("epub: next chapter, bad markup survived", "Quiet water" in page.locator(".reader").inner_text())
    page.reload()
    page.wait_for_selector(".reader")
    check("epub: chapter kept", page.get_by_label("Chapter").input_value() == "1")

    go(page, "#/library")
    page.locator(".file", has_text="film").get_by_role("link", name="Listen and shadow").click()
    page.wait_for_selector(".shadow-line")
    first = page.locator(".shadow-line").first
    check("srt: cues joined, noises dropped", "I was going to tell you about the serendipitous meeting." in first.inner_text() and "Don't look at me like that!" in page.locator(".shadow-line").nth(1).inner_text() and "door" not in page.locator("#main").inner_text())
    page.get_by_role("button", name="Hide all text").click()
    check("srt: text hidden", "serendipitous" not in page.locator("#main").inner_text())
    page.get_by_label("Accent").select_option("en-IN")
    first.locator(".audio").click()
    page.wait_for_function("__spoken.length > 0")
    check("srt: chosen accent", page.evaluate("__spoken.at(-1).lang") == "en-IN")
    say_it(page, first.locator(".mic").first, "I was going to tell you about the meeting")
    first.locator(".score").wait_for()
    check("srt: scored and revealed", first.locator(".miss").all_inner_texts() == ["serendipitous"])
    look(page, size, "lib-srt")
    nxt(page)
    check("srt: next lines", "Lines 21 to" in page.locator("#main").inner_text())
    go(page, "#/library")
    page.locator(".file", has_text="film").get_by_role("button", name="Delete").click()
    shot(page, f"{size}-lib-delete")
    page.get_by_role("button", name="Delete it").click()
    page.wait_for_function("document.querySelectorAll('.file').length === 2")
    saved = json.dumps(state(page))
    check("library: no title or text in the synced state", not any(w in saved for w in ("Lighthouse", "promontory", "tale", "serendipitous")))
    check("library: nothing sent anywhere", not away, str(away))
    go(page, "#/library/my-gone")
    check("library: missing file explained", "not on this device" in page.locator("#main").inner_text())
    ctx.close()


def soon(browser, size):
    where = {"name": f"{size} soon", "expect": "404"}
    ctx, page, _ = context(browser, size, fixtures=False)
    ctx.route(re.compile(r"/data/(listening|scenes|readings)\.json"), lambda r: r.fulfill(status=404, body=""))
    watch(page, where)
    for name in ("listening", "scenes", "reading"):
        open_at(page, f"#/{name}")
        check(f"{name}: content arrives soon", "content arrives soon" in page.locator("#main").inner_text())
        layout(page, f"{size} {name} soon")
    ctx.close()


def matching(browser):
    ctx, page, _ = context(browser, "phone")
    open_at(page, "#/listening")
    cases = [("the red one", "red one", True), ("not the red one", "the red one", False), ("twenty minutes", "20 minutes", True), ("it was fifteen", "sixteen", False), ("horse", "house", False),
             ("goverment", "the government", True), ("he missed his train", "he missed the train", True), ("train", "he missed the train", False), ("", "x", False), ("because she was tired", "she was tired", True), ("in", "in", True)]
    got = page.evaluate("async list => { const m = await import('./js/pages/listening.js'); return list.map(([a, b]) => m.near(a, [b])); }", cases)
    for (a, b, want), g in zip(cases, got):
        check(f"near({a!r}, {b!r})", g == want, str(g))
    ctx.close()


def real_media(browser):
    """The real mp3 and the real YouTube player. YouTube's own console messages are printed, not counted."""
    ctx, page, _ = context(browser, "laptop", voices=None, stt=False, media=False)
    page.on("console", lambda m: m.type == "error" and print("  console:", m.text[:160], (m.location or {}).get("url", "")[:80]))
    open_at(page, "#/listening/li-001")
    nxt(page)
    page.get_by_role("button", name="Play", exact=True).click()
    page.wait_for_function("document.querySelector('audio').currentTime > 17", timeout=60000)
    now = page.evaluate("document.querySelector('audio').currentTime")
    check("real mp3 plays from 15 s", 17 <= now < 25, str(now))
    go(page, "#/listening/li-003")
    page.evaluate("window.__yt = []; addEventListener('message', e => { try { const i = JSON.parse(e.data).info; if (i) __yt.push([i.playerState, i.currentTime, i.playbackRate]); } catch {} })")
    nxt(page)
    page.get_by_role("button", name=re.compile("Play the video")).click()
    try:
        page.wait_for_function("__yt.some(i => i[1] > 17)", timeout=30000)
        page.get_by_label("Speed").select_option("0.75")
        page.wait_for_timeout(2000)
        check("real YouTube: plays from 15 s and takes the speed", page.evaluate("__yt.some(i => i[2] === 0.75)"))
    except Exception:
        check("real YouTube: plays", False, str(page.evaluate("__yt.slice(-5)")))
    shot(page, "laptop-real-youtube")
    ctx.close()


def real_mic(browser):
    """Chrome's own recogniser and voices with the fake microphone: the button must always end with a result or a note."""
    where = {"name": "real mic"}
    ctx, page, _ = context(browser, "phone", voices=None, stt=False)
    watch(page, where)
    open_at(page, "#/listening/li-001")
    for _ in range(6):
        nxt(page)
    line = page.locator(".shadow-line").first
    line.locator(".mic").first.click()
    page.wait_for_function("() => document.querySelector('.shadow-line .score, .shadow-line .note')", timeout=40000)
    print("  recogniser:", line.inner_text()[:160].replace("\n", " | "))
    check("real mic: a result or a way on", True)
    go(page, "#/listening/ears")
    page.wait_for_timeout(1800)
    print("  voices here:", page.evaluate("speechSynthesis.getVoices().map(v => v.lang).join()"))
    ctx.close()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    t.SHOTS.mkdir(parents=True, exist_ok=True)
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(t.PORT), "--directory", str(t.ROOT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE, timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        steps = [(f"{fn.__name__} {s}", lambda b, fn=fn, s=s: fn(b, s)) for fn in (listening, ears, scenes, reading, library, soon) for s in t.SIZES]
        steps += [("matching", matching), ("real media", real_media), ("real mic", real_mic)]
        only = sys.argv[1:]
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", f"--use-file-for-fake-audio-capture={t.MIC}"])
            for name, fn in steps:
                if only and not any(name.startswith(o) for o in only):
                    continue
                print("-", name)
                try:
                    fn(browser)
                except Exception as e:
                    check(f"{name}: finished", False, str(e)[:700])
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
