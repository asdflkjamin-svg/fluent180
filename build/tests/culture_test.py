"""Browser test of Culture, the 18+ switch and Tests, with the real content files.

    python build/tests/culture_test.py [step names]

Own web server on port 8795, stopped at the end. Gemini, LanguageTool and Reddit are answered by the test; the
step "reddit" asks the real Reddit once, to see what a browser is told.
"""
import json
import re
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

import core_test as t
from core_test import check, go, layout, put_state, shot, watch
from media_test import CORS, state
import skills_test as sk
from skills_test import context, main_text, press, heard

t.PORT = 8795
t.BASE = sk.BASE = BASE = f"http://localhost:{t.PORT}/"
read = lambda p: json.loads((t.ROOT / "data" / p).read_text(encoding="utf-8"))
DECKS = {p.stem: read(f"words/{p.name}") for p in (t.ROOT / "data/words").glob("*.json")}
WORDS = {str(w["id"]): w for d in DECKS.values() for w in d}
ADULT = {str(w["id"]) for n, d in DECKS.items() for w in d if n == "notorious" or w["register"] in ("vulgar", "offensive")}
CULTURE = read("culture.json")
FRESH = {"cards": [{"kind": "meme", "title": "The test meme", "what": "A made-up meme.", "origin": "Not certain", "lines": ["That is so test meme.", "Classic test."], "use": "Between friends.",
                    "react": "Say “Ha, very test of you.”", "status": "current", "region": "global", "safe": {"work": True, "friends": True}, "ur": "ایک آزمائشی مذاق"}, {"title": "broken"}]}


def look(page, size, name):
    layout(page, f"{size} {name}")
    shot(page, f"{size}-{name}", True)


def on_day(page, n):
    put_state(page, f"S.profile.start = c.addDays(c.dateKey(), {1 - n});")


def cards_and_scene(browser, size):
    where = {"name": f"{size} culture"}
    ctx, page, net = context(browser, size, fixtures=False)
    watch(page, where)
    plan = next(b for b in read("days/001.json")["blocks"] if b["id"] == "scene")
    check("today: culture cards linked", page.locator('[data-block="scene"] a[href^="#/culture/"]').count() >= 3)
    go(page, "#/culture")
    look(page, size, "cu-home")
    page.get_by_role("link", name="Start", exact=True).click()
    page.wait_for_selector(".sticky .primary")
    text, first = main_text(page), next(c for c in CULTURE if c["id"] == plan["culture"][0])
    check("card: all parts", all(s in text for s in ["Today’s card 1 of 3", first["what"], first["origin"], first["use"], first["react"], first["ur"], "with friends"]))
    page.locator("q + .audio").first.click()
    page.wait_for_function("__spoken.length > 0")
    look(page, size, "cu-card")
    line = page.locator(".shadow-line").first
    page.evaluate("s => __say.push(s)", line.locator(".line-text").inner_text())
    line.locator(".mic").click()
    line.locator(".score").wait_for()
    check("card: say it, scored", "100%" in line.inner_text(), line.inner_text())
    press(page, "Got it")
    page.wait_for_selector("text=Today’s card 2 of 3")
    press(page, "Show me again")
    page.wait_for_selector("text=Today’s card 3 of 3")
    page.reload()
    page.wait_for_selector("text=Today’s card 3 of 3")
    press(page, "Got it")
    page.wait_for_selector(".finish")
    look(page, size, "cu-finish")
    s = state(page)
    ids = plan["culture"]
    check("card: SRS", s["srs"][f"c:{ids[0]}"]["box"] == 1 and s["srs"][f"c:{ids[0]}"]["spoke"] and s["srs"][f"c:{ids[1]}"]["box"] == 0, str(s["srs"]))
    check("cards first: the scene is still open", not s["day"]["blocks"].get("scene", {}).get("done") and "today’s scene" in main_text(page))
    # the scene, straight to its last step
    page.evaluate("id => import('./js/core.js').then(c => { (c.pageState('scenes').items ||= {})[id] = {at: 8, max: 8, done: '', marks: {}}; c.savePage('scenes'); })", plan["scene"])
    go(page, f"#/scenes/{plan['scene']}")
    page.get_by_role("button", name="Finish", exact=True).click()
    page.locator(".finish").wait_for()
    check("then the scene: block done", "scene block is done" in main_text(page) and state(page)["day"]["blocks"]["scene"]["done"])

    go(page, "#/culture/cards")
    check("browser: all cards", f"{len(CULTURE)} cards" in main_text(page))
    look(page, size, "cu-list")
    page.get_by_label("Any kind").select_option("meme")
    page.get_by_label("Any status").select_option("current")
    want = [c for c in CULTURE if c["kind"] == "meme" and c["status"] == "current"]
    check("browser: kind and status", re.search(rf"\b{len(want)} cards?\b", main_text(page)) is not None)
    page.get_by_label("Any region").select_option("UK")
    page.get_by_label("Search the cards").fill("zzzz")
    check("browser: nothing found", "Nothing matches" in main_text(page))
    go(page, f"#/speaking/social")
    ctx.close()


def every_text(page):
    return page.evaluate("document.querySelector('#main').textContent")


def gate(browser, size):
    where = {"name": f"{size} gate"}
    ctx, page, net = context(browser, size, fixtures=False)
    watch(page, where)
    vulgar_abbr = [w for w in DECKS["abbr"] if str(w["id"]) in ADULT]
    check("data: 16 adult abbreviations", len(vulgar_abbr) == 16)
    check("plans: no adult items", not [i for n in range(1, 181) for b in read(f"days/{n:03}.json")["blocks"] for i in b.get("words", []) + b.get("expr", []) if str(i) in ADULT])
    # everything the app can hand out, with the switch off
    leaks = """async ids => { const d = await import('./js/data.js'), c = await import('./js/core.js'); const set = new Set(ids), out = [];
      for (const w of await d.wordIndex()) if (set.has(String(w.id))) out.push('index ' + w.word);
      for (const k of ['slang', 'abbr', 'slang-old', 'notorious']) for (const w of await d.deck(k)) if (set.has(String(w.id))) out.push(k + ' ' + w.word);
      for (const w of await d.words(ids)) out.push('words ' + w.word);
      if (await d.findLocal('wtf')) out.push('lookup');
      for (const id of ids) c.S.srs[c.wordKey(id)] = {box: 0, due: c.dateKey(), seen: 1, lapses: 0, state: 'seen', last: '', u: 1};
      out.push(...c.srs.due().map(k => 'due ' + k)); c.save(); return out; }"""
    found = page.evaluate(leaks, sorted(ADULT))
    check("gate off: no adult item anywhere in the data layer", not found, str(found[:5]))
    for hash_ in ["#/today", "#/review", "#/vocab/decks", "#/vocab/deck/abbr", "#/vocab/deck/notorious", "#/culture/decks", "#/culture/deck/abbr", "#/culture/deck/notorious", "#/culture/deck/notorious/no-fuck-up", "#/word/ab-wtf", "#/word/1260", "#/word/no-fuck-up", "#/culture/deck/abbr/ab-wtf"]:
        go(page, hash_)
        text = every_text(page)
        bad = [w for w in ("fuck", "wtf", "gyatt", "shit") if re.search(rf"\b{w}", text, re.I)]
        check(f"gate off: {hash_} is clean", not bad, str(bad))
        if "notorious" in hash_ or "wtf" in hash_:
            check(f"gate off: {hash_} says why", "switched off" in text or hash_.endswith("deck/abbr"))
    look(page, size, "gate-locked")
    go(page, "#/vocab/decks")
    page.get_by_label("Search all words").fill("wtf")
    check("gate off: search finds nothing", "No word matches" in main_text(page), main_text(page)[:200])
    go(page, "#/review")
    check("gate off: review does not count them", "Nothing is due" in main_text(page))

    go(page, "#/settings")
    box = page.get_by_label(re.compile("I am 18 or older"))
    check("switch: off at first", not box.is_checked())
    box.click()
    page.wait_for_selector("dialog >> text=Show strong language?")
    shot(page, f"{size}-gate-ask")
    press(page.locator("dialog"), "Keep it off")
    check("switch: no means no", not box.is_checked() and not state(page)["settings"]["adult"])
    box.click()
    press(page.locator("dialog"), "I am 18 or older, show it")
    check("switch: on after a yes", box.is_checked() and state(page)["settings"]["adult"] is True)

    go(page, "#/culture/decks")
    check("gate on: deck there", "Notorious" in main_text(page))
    look(page, size, "decks")
    go(page, "#/culture/deck/abbr")
    check("gate on: all abbreviations", f"{len(DECKS['abbr'])} items" in main_text(page), main_text(page)[:200])
    go(page, "#/culture/deck/notorious")
    page.get_by_label("Any strength").select_option("5")
    check("notorious: strength filter", f"{sum(w['strength'] == 5 for w in DECKS['notorious'])} item" in main_text(page))
    look(page, size, "notorious-list")
    go(page, "#/culture/deck/notorious/no-fuck-up")
    text, w = main_text(page), WORDS["no-fuck-up"]
    check("notorious card: strength, instead, UK and US", all(s in text for s in ["4 of 5", "Say this instead", w["instead"], "Britain and America", w["uk_us"], "Avoid at work", "Who it can hurt"]))
    look(page, size, "notorious-card")
    slur = next(w for w in DECKS["notorious"] if w.get("recognise_only"))
    go(page, f"#/culture/deck/notorious/{slur['id']}")
    check("slur: no production", "Recognise only" in main_text(page) and page.locator("#main .mic, #main .answer").count() == 0)
    go(page, "#/review")
    check("gate on: they are due in review", "Nothing is due" not in main_text(page))
    # switched off again: gone at once
    go(page, "#/settings")
    page.get_by_label(re.compile("I am 18 or older")).click()
    check("switch: off without a question", page.locator("dialog").count() == 0 and not state(page)["settings"]["adult"])
    go(page, "#/culture/decks")
    check("gate off again: deck gone", "Notorious" not in main_text(page))
    ctx.close()


def slang(browser, size):
    where = {"name": f"{size} slang"}
    ctx, page, net = context(browser, size, fixtures=False)
    watch(page, where)
    go(page, "#/culture/deck/slang")
    check("slang: all items", f"{len(DECKS['slang'])} items" in main_text(page))
    page.get_by_label("Any status").select_option("dated")
    check("slang: status filter", f"{sum(w['status'] == 'dated' for w in DECKS['slang'])} items" in main_text(page))
    look(page, size, "slang-list")
    page.get_by_role("link", name="Learn the next one").click()
    page.wait_for_selector(".word-card")
    w = DECKS["slang"][0]
    text = main_text(page)
    check("slang card: safety, status, who, origin", all(s in text for s in [w["word"], w["status"], w["who"], w["origin"], "IELTS", "with friends"]), text[:300])
    look(page, size, "slang-card")
    press(page, "Got it")
    page.wait_for_function("w => document.querySelector('.word-head h1').textContent !== w", arg=w["word"])
    check("slang: goes to SRS", state(page)["srs"][f"x:{w['id']}"]["box"] == 1)
    for mode, label in [("meaning", "What does it mean?"), ("safe", "Is it safe to say?")]:
        go(page, "#/culture")
        go(page, "#/culture/quiz")
        press(page, label)
        for i in range(10):
            options = page.locator(".question .option")
            check(f"quiz {mode}: options", options.count() == (4 if mode == "meaning" else 2))
            q = page.locator(".question .q").inner_text()
            item = re.search(r"“(.+)”", q)[1]
            words = [x for d in ("slang", "abbr", "slang-old") for x in DECKS[d] if x["word"] == item]
            check(f"quiz {mode}: no adult item", any(str(x["id"]) not in ADULT for x in words), item)
            if i == 0:
                look(page, size, f"quiz-{mode}")
            if mode == "meaning":
                right = [o for o in options.all_inner_texts() if any(s["gloss"] == o for x in words for s in x["senses"])]
                check("quiz meaning: one right option", len(right) == 1, f"{item} {right}")
                page.locator(".question .option", has_text=re.compile("^" + re.escape(right[0]) + "$")).first.click()
            else:
                key = "work" if "boss" in q else "exam" if "examiner" in q else "friends"
                press(page, "Yes, that is fine" if words[0]["safe"][key] else "No, better not")
            check(f"quiz {mode}: right answer accepted", "Right." in page.locator(".question .result").inner_text(), q)
            page.locator("#main .card .btn.primary").click()
        check(f"quiz {mode}: result", "10 of 10 right" in main_text(page), main_text(page)[:200])
    ctx.close()


def trends(browser, size):
    where = {"name": f"{size} trends"}
    ctx, page, net = context(browser, size, fixtures=False)
    watch(page, where)
    asked = []
    mode = {"ok": False}

    def reddit(r):
        asked.append(r.request.url)
        if not mode["ok"]:
            return r.abort()
        post = lambda title, **k: {"data": {"title": title, "permalink": "/r/x/1", **k}}
        r.fulfill(json={"data": {"children": [post("What does test meme mean?"), post("Hidden adult post", over_18=True), post("This is bullshit honestly")]}}, headers=CORS)
    ctx.route("https://www.reddit.com/**", reddit)
    go(page, "#/culture/trends")
    page.wait_for_timeout(500)
    check("trends: nothing is loaded before the press", not asked)
    where["expect"] = "ERR_FAILED"
    press(page, "Refresh trends")
    page.wait_for_selector("text=does not let this app")
    check("trends blocked: plain links", page.locator('.callout a[href^="https://www.reddit.com/r/"]').count() == 5)
    look(page, size, "trends-blocked")
    mode["ok"] = True
    press(page, "Refresh trends")
    page.wait_for_selector("text=Titles from")
    text = main_text(page)
    check("trends without key: titles with links, rude ones left out", "What does test meme mean?" in text and "Hidden adult" not in text and "bullshit" not in text and not net["gemini"])
    # with a key
    ctx.route("https://generativelanguage.googleapis.com/**", lambda r: r.fulfill(json={"candidates": [{"content": {"parts": [{"text": json.dumps(FRESH)}]}, "finishReason": "STOP"}]}, headers={**CORS, "Access-Control-Allow-Headers": "*"}))
    page.evaluate("import('./js/core.js').then(c => c.setting({geminiKey: 'test-key'}))")
    press(page, "Refresh trends")
    page.wait_for_selector("text=1 new card saved")
    look(page, size, "trends-fresh")
    page.get_by_role("link", name=re.compile("The test meme")).click()
    page.wait_for_selector("text=A made-up meme.")
    check("fresh card: chip and warning", "Fresh, " in main_text(page) and "It can be wrong" in main_text(page))
    look(page, size, "fresh-card")
    press(page, "Got it")
    page.wait_for_timeout(300)
    put_state(page, "for (const k in S.srs) S.srs[k].due = c.dateKey();")
    go(page, "#/review/round")
    page.wait_for_selector(".review-card")
    check("fresh card: comes back in review", "The test meme" in main_text(page))
    go(page, "#/culture/trends")
    page.get_by_label("Titles or phrases you saw").fill("test meme\nanother one")
    press(page, "Make cards from these")
    page.wait_for_selector("text=1 new card saved")
    check("pasted phrases: cards too", len(state(page)["pages"]["culture"]["fresh"]) == 2)
    ctx.close()


def solve(item, wrong):
    """Answer for one test item, right or wrong."""
    if item["type"] == "choice":
        return (item["answer"] + 1) % 4 if wrong else item["answer"]
    if item["type"] == "dictation":
        return "something else entirely" if wrong else item["text"]
    if item["type"] == "drill":
        return "this is wrong" if wrong else item["drill"]["answers"][0]
    return "wrongword" if wrong else item["right"]


def take_test(page, size, kind, every=5, level=False):
    """Do all question parts through the page. Every n-th answer is wrong. Returns {part: [right, total]}."""
    out, n = {}, 0
    while True:
        page.wait_for_timeout(60)
        live = page.evaluate("import('./js/core.js').then(c => c.pageState('tests').live)")
        if not live or live["at"][0] >= len(live["parts"]):
            return out
        part = live["parts"][live["at"][0]]
        if not part.get("items"):
            return out
        item = part["items"][live["at"][1]]
        n += 1
        wrong = n % every == 0
        if live["at"][1] == 0:
            look(page, size, f"{kind}-{part['id']}")
        answer = solve(item, wrong)
        if item["type"] == "choice":
            page.locator(".test-item .option").nth(answer).click()
        elif item["type"] == "dictation":
            press(page, "Play the sentence")
            page.wait_for_function("t => __spoken.some(s => t.startsWith(s.text.slice(0, 12)))", arg=item["text"])
            page.locator(".test-item .field").fill(answer)
            press(page, "Next")
        elif page.locator(".test-item .options").count():
            options = page.locator(".test-item .option")
            right = item["drill"]["answers"]
            options.nth(next(i for i, o in enumerate(options.all_inner_texts()) if (o not in right) == wrong)).click()
        elif part["id"] == "vocab" and not wrong and n % 2:
            page.evaluate("s => __say.push(s)", answer)
            page.locator(".test-item .mic").click()
            page.wait_for_function("s => document.querySelector('.test-item .field').value === s", arg=answer)
            heard(page, page)
            press(page, "Next")
        else:
            page.locator(".test-item .field").fill(answer)
            press(page, "Next")
        r = out.setdefault(part["id"], [0, 0])
        r[1] += 1
        r[0] += not wrong


def writing_and_talk(page, size, kind, words, gemini):
    page.wait_for_selector("textarea.editor")
    look(page, size, f"{kind}-writing")
    page.locator("textarea.editor").fill("I has a wedding this week. " + "It was a good day and we laughed a lot. " * (words // 10))
    page.wait_for_timeout(900)
    check(f"{kind} writing: the clock runs", re.search(r"Time left: (\d+):(\d\d)", main_text(page))[2] != "00")
    press(page, "I have finished: check it")
    if gemini:
        page.wait_for_selector("text=Gemini puts this at about")
    else:
        page.wait_for_selector("text=1 place to look at")
        press(page, "Next part")
        page.wait_for_selector("text=Rate yourself first")
        page.get_by_role("button", name=re.compile("A clear, detailed text")).click()
    look(page, size, f"{kind}-writing-checked")
    press(page, "Next part")
    page.wait_for_selector("text=Your topic")
    look(page, size, f"{kind}-talk")
    press(page, "I am ready to talk")
    if gemini:  # speak, with a transcript
        page.evaluate("__say.push('I want to talk about my teacher because she changed my life and I am agree with her ideas')")
        page.get_by_role("button", name="Start talking").click()
        page.wait_for_function("document.querySelector('.transcript')?.textContent.includes('teacher')")
        page.wait_for_selector("text=What you said")
        press(page, "Get feedback")
        page.wait_for_selector("text=Gemini puts this at about B2")
    else:  # record with the fake microphone
        press(page, "Record my voice instead")
        page.wait_for_timeout(1500)
        press(page, "Stop recording")
        page.wait_for_selector("audio")
        check(f"{kind} talk: recording can be played", page.locator("audio").first.evaluate("a => a.src.startsWith('blob:')"))
        page.get_by_role("button", name=re.compile("Fluent enough")).click()
    look(page, size, f"{kind}-talk-done")
    press(page, "Finish the test")
    page.wait_for_selector("text=Skill by skill")


def weekly(browser, size):
    where = {"name": f"{size} weekly"}
    ctx, page, net = context(browser, size, fixtures=False)
    watch(page, where)
    on_day(page, 7)
    go(page, "#/today")
    card = page.locator('[data-block="test"]')
    check("day 7: test card", card.count() == 1 and card.locator("a").get_attribute("href") == "#/tests/weekly")
    card.get_by_role("link").click()
    page.wait_for_selector("text=Weekly test, days 1 to 7")
    look(page, size, "weekly-start")
    press(page, "Start the test")
    page.wait_for_selector(".test-item")
    live = state(page)["pages"]["tests"]["live"]
    plans = [read(f"days/{n:03}.json") for n in range(1, 8)]
    ids = {str(i) for p in plans for b in p["blocks"] for i in b.get("words", []) + b.get("life", []) + b.get("expr", [])}
    units = {u["title"] for u in read("grammar.json") if u["id"] in {b.get("unit") for p in plans for b in p["blocks"]}}
    lines = {s for l in read("listening.json") if l["id"] in {i for p in plans for b in p["blocks"] for i in b.get("lessons", [])} for s in l["dictation"]}
    parts = {p["id"]: p.get("items") for p in live["parts"]}
    check("weekly: six parts", list(parts) == ["vocab", "grammar", "listening", "culture", "writing", "talk"], str(list(parts)))
    check("weekly: words of this week", all(x["key"][2:] in ids for x in parts["vocab"]) and len(parts["vocab"]) == 20, str(len(parts["vocab"])))
    check("weekly: three kinds of word question", {x["q"][:10] for x in parts["vocab"]} >= {"Which word", "Say or typ"} and any(x["type"] == "choice" for x in parts["vocab"]))
    check("weekly: units of this week", {x["unit"] for x in parts["grammar"]} <= units and len(parts["grammar"]) == 8)
    check("weekly: dictation of this week", {x["text"] for x in parts["listening"]} <= lines and len(parts["listening"]) == 5)
    check("weekly: slang and culture", len(parts["culture"]) >= 6, str(len(parts["culture"])))
    page.locator(".test-item .option").first.click()
    page.reload()
    page.wait_for_selector("text=Go on")
    press(page, "Go on")
    page.wait_for_selector(".test-item")
    check("weekly: goes on after a reload", "2 of 20" in main_text(page))
    press(page, "Back")
    check("weekly: back shows the old answer", page.locator(".test-item .option.on").count() == 1)
    done = take_test(page, size, "weekly")
    writing_and_talk(page, size, "weekly", 80, False)
    look(page, size, "weekly-result")
    s = state(page)
    r = s["tests"][-1]
    got = {p["id"]: p for p in r["parts"]}
    for k, (right, total) in done.items():
        check(f"weekly: {k} counted", got[k]["total"] == total and abs(got[k]["points"] - right) < 0.3 + (k == "listening"), f"{got[k]['points']} {right}/{total}")
    shares = [got[k]["points"] / got[k]["total"] for k in done]
    check("weekly: ratio without own ratings", abs(r["ratio"] - sum(shares) / len(shares)) < 1e-6 and got["writing"]["how"] == "self", str(r["ratio"]))
    check("weekly: mistakes become slips", len([x for x in s["slips"] if x["kind"] in ("vocab", "grammar", "listening")]) >= 5, str(len(s["slips"])))
    check("weekly: block done, test closed", s["day"]["blocks"]["test"]["done"] and not s["pages"]["tests"]["live"])
    also = page.get_by_role("button", name="My answer was also right")
    if also.count():
        also.first.click()
        after = state(page)["tests"][-1]
        check("weekly: an accepted answer raises the score", after["ratio"] > r["ratio"] and len(after["missed"]) == len(r["missed"]) - 1)
    go(page, "#/progress")
    check("progress: test listed", "Weekly test (day 7)" in main_text(page))
    look(page, size, "progress-tests")
    page.get_by_role("link", name="Weekly test (day 7)").click()
    page.wait_for_selector("text=Skill by skill")
    go(page, "#/tests")
    look(page, size, "tests-home")
    ctx.close()


def level(browser, size):
    where = {"name": f"{size} level"}
    ctx, page, net = context(browser, size, key=True, fixtures=False)
    watch(page, where)
    on_day(page, 30)
    go(page, "#/today")
    page.locator('[data-block="test"]').get_by_role("link").click()
    press(page, "Start the test")
    page.wait_for_selector(".test-item")
    live = state(page)["pages"]["tests"]["live"]
    vocab = next(p for p in live["parts"] if p["id"] == "vocab")["items"]
    count = {l: sum(x["level"] == l for x in vocab) for l in ("A2", "B1", "B2", "C1", "C2")}
    check("level: a sample from every level", all(count.values()) and len(vocab) >= 45, str(count))
    adult = {w["word"] for w in WORDS.values() if str(w["id"]) in ADULT} - {w["word"] for w in WORDS.values() if str(w["id"]) not in ADULT}
    check("level: no strong words", not [x["word"] for x in vocab if x["word"] in adult])
    done = take_test(page, size, "level", every=4)
    writing_and_talk(page, size, "level", 150, True)
    look(page, size, "level-result")
    s, text = state(page), main_text(page)
    r = s["tests"][-1]
    check("level: band with a warning", r["level"] in ("A2", "B1", "B2", "C1", "C2") and "rough estimate" in text and "of the" in text, str(r["level"]))
    got = {p["id"]: p for p in r["parts"]}
    check("level: every skill has a level", all(p["level"] for p in r["parts"]) and len(got) == 5, str(r["parts"])[:300])
    check("level: Gemini judged writing and speaking", got["writing"]["how"] == got["talk"]["how"] == "gemini" and got["talk"]["level"] == "B2")
    check("level: vocabulary size", 0 < r["known"] < sum(r["size"].values()), str(r["known"]))
    check("level: block done", s["day"]["blocks"]["test"]["done"])
    go(page, "#/progress")
    check("progress: level shown", f"about {r['level']}" in main_text(page))
    ctx.close()


def placement(browser, size):
    where = {"name": f"{size} placement"}
    ctx, page, net = context(browser, size, fixtures=False, voices=())
    watch(page, where)
    look(page, size, "today-placement")
    page.get_by_role("link", name="Take the placement test").click()
    page.wait_for_selector("text=Placement test")
    press(page, "Start the test")
    page.wait_for_selector(".test-item")
    asked = 0
    while page.locator("text=Listen, then type exactly").count() == 0:  # only "I don't know" for hard words, right answers for easy ones
        live = page.evaluate("import('./js/core.js').then(c => c.pageState('tests').live)")
        x = live["parts"][live["at"][0]]["items"][live["at"][1]]
        if x["type"] == "choice" and x["level"] in ("A2", "B1", "B2"):
            page.locator(".test-item .option").nth(x["answer"]).click()
        else:
            press(page, "I don’t know")
        asked += 1
        page.wait_for_timeout(50)
    press(page, "Play the sentence")
    page.wait_for_selector("text=has no English voice")
    look(page, size, "placement-novoice")
    press(page, "I can’t listen now: skip this part")
    page.wait_for_selector("text=Skill by skill")
    look(page, size, "placement-result")
    s = state(page)
    r = s["tests"][-1]
    got = {p["id"]: p for p in r["parts"]}
    check("placement: skipped dictation does not count", got["listening"]["ratio"] is None and "skipped" in main_text(page))
    check("placement: words up to B2 give B2", got["vocab"]["level"] == "B2", str(got["vocab"]))
    check("placement: \"I don't know\" makes no slips", not s["slips"], str(s["slips"][:2]))
    page.get_by_role("button", name=re.compile("^Set it to")).click()
    check("placement: level saved", state(page)["profile"]["level"] in ("B1", "B2", "C1"))
    go(page, "#/today")
    check("placement: offered once", page.get_by_role("link", name="Take the placement test").count() == 0)
    ctx.close()


def reddit(browser, size):
    """What does the real site answer to a browser? Only reported, both answers are fine."""
    ctx, page, net = context(browser, size, fixtures=False)
    go(page, "#/culture/trends")
    press(page, "Refresh trends")
    page.wait_for_selector("text=/does not let this app|Titles from/", timeout=40000)
    blocked = "does not let this app" in main_text(page)
    print("  real Reddit from a browser:", "blocked" if blocked else "answers")
    check("reddit: the page copes with the real answer", True)
    ctx.close()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(t.PORT), "--directory", str(t.ROOT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE, timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", f"--use-file-for-fake-audio-capture={t.MIC}"])
            steps = {"culture": cards_and_scene, "gate": gate, "slang": slang, "trends": trends, "weekly": weekly, "level": level, "placement": placement, "reddit": reddit}
            for name, step in steps.items():
                if sys.argv[1:] and name not in sys.argv[1:]:
                    continue
                for size in (["phone"] if name == "reddit" else ["phone", "laptop"]):
                    print("-", name, size)
                    try:
                        step(browser, size)
                    except Exception as e:
                        check(f"{name} {size}: finished", False, str(e)[:900])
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
