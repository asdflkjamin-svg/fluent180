"""Browser test of Grammar, Writing and Speaking, with the fixtures skills-*.json.

    python build/tests/skills_test.py [step names]

Own web server on port 8794, stopped at the end. Gemini and LanguageTool are answered by the test; the
step "real" uses the real content files, Chrome's own recogniser and one real LanguageTool call.
"""
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

import core_test as t
from core_test import check, go, layout, shot, watch
from media_test import CORS, VOICES, answer, nxt, say_it, state, step

t.PORT = 8794
t.BASE = BASE = f"http://localhost:{t.PORT}/"
FIX = Path(__file__).parent / "fixtures"
DATA = {n: json.loads((FIX / f"skills-{n}.json").read_text(encoding="utf-8")) for n in ("grammar", "pron", "social", "writing")}
SPOKEN_REPORT = {"lines": [{"said": "I am agree with you", "better": "I agree with you", "why": "Agree is a verb.", "rule": "Verb patterns"}],
                 "natural": [{"said": "I arrived today", "natural": "I only got here today", "why": "It sounds friendlier."}],
                 "good": ["You asked a clear question."], "goal": "Yes, you agreed on a rule.", "level": "B2"}
BAND_REPORT = {"task": {"band": 6.5, "comment": "The request is clear."}, "coherence": {"band": 6, "comment": "Link the reason to the request."}, "vocabulary": {"band": 6.5, "comment": "Mostly natural."},
               "grammar": {"band": 5.5, "comment": "Check articles."}, "band": 6, "praise": "Your first line says what you want.", "priorities": ["Articles", "Linking", "A warmer ending"],
               "errors": [{"wrong": "I has a wedding", "right": "I have a wedding", "rule": "Agreement", "why": "I takes have."}], "corrected": "Dear sir, I have a wedding on Friday. Can I take the day off?"}


def lt_answer(route):
    """A small grammar checker: 'has' after I, and 'teh'."""
    text = route.request.post_data_json["text"] if "json" in route.request.headers.get("content-type", "") else __import__("urllib.parse").parse.parse_qs(route.request.post_data)["text"][0]
    text = text.replace("\r\n", "\n")
    rule = lambda i, n, w, fix, why, cat, kind: {"offset": i, "length": n, "message": why, "replacements": [{"value": fix}], "rule": {"issueType": kind, "category": {"id": cat, "name": cat.title()}}}
    found = [rule(m.start(1), 3, "has", "have", "Use have with I.", "GRAMMAR", "grammar") for m in re.finditer(r"\bI (has)\b", text)]
    found += [rule(m.start(), 3, "teh", "the", "Possible spelling mistake.", "TYPOS", "misspelling") for m in re.finditer(r"\bteh\b", text)]
    route.fulfill(json={"matches": found}, headers=CORS)


def context(browser, size, key=False, stt=True, voices=("en-GB", "en-US"), fixtures=True, lt=True):
    w, h = t.SIZES[size]
    ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=size == "phone", permissions=["microphone"], service_workers="block")
    net = {"lt": 0, "gemini": [], "status": 200}
    if lt:
        ctx.route("https://api.languagetool.org/**", lambda r: (net.update(lt=net["lt"] + 1), lt_answer(r)))

    def gemini(r):
        if r.request.method == "OPTIONS":
            return r.fulfill(status=200, headers={**CORS, "Access-Control-Allow-Headers": "*"})
        body = r.request.post_data_json
        net["gemini"].append(body)
        if net["status"] != 200:
            return r.fulfill(status=net["status"], json={"error": {"message": "quota"}}, headers=CORS)
        last = body["contents"][-1]["parts"][0]["text"]
        if "Reply with JSON only" in last:
            sent = json.dumps(BAND_REPORT if '"coherence"' in last else SPOKEN_REPORT if '"lines"' in last else {"corrected": "", "errors": [], "natural": "", "level": "B2", "praise": "Clear."})
        else:
            sent = f"Tom: Oh nice. And what do you do at the weekend? ({len(net['gemini'])})"
        r.fulfill(json={"candidates": [{"content": {"parts": [{"text": sent}]}, "finishReason": "STOP"}]}, headers=CORS)
    ctx.route("https://generativelanguage.googleapis.com/**", gemini)
    if fixtures:
        for name, items in DATA.items():
            ctx.route(f"**/data/{name}.json", answer(items))
        day = json.loads((t.ROOT / "data/days/001.json").read_text(encoding="utf-8"))
        for b in day["blocks"]:
            b.update({"grammar": {"unit": "articles-1"}, "speaking": {"pron": "v-w", "social": "rp-meet-new-flatmate", "talk": "Introduce yourself"}, "writing": {"task": "wr-001"}}.get(b["id"], {}))
        ctx.route("**/data/days/001.json", lambda r: r.fulfill(json=day))
    page = ctx.new_page()
    if voices is not None:
        page.add_init_script(VOICES % json.dumps(list(voices)))
    if stt:
        page.add_init_script(t.FAKE_STT)
    elif stt is None:
        page.add_init_script("delete window.SpeechRecognition; delete window.webkitSpeechRecognition; window.SpeechRecognition = window.webkitSpeechRecognition = undefined;")
    page.set_default_timeout(12000)
    page.goto(BASE)
    page.wait_for_selector("#main .page > *")
    if key:
        page.evaluate("import('./js/core.js').then(c => c.setting({geminiKey: 'test-key'}))")
    return ctx, page, net


def look(page, size, name):
    layout(page, f"{size} {name}")
    shot(page, f"{size}-{name}", True)


main_text = lambda page: page.locator("#main").inner_text()
press = lambda scope, name, exact=True: scope.get_by_role("button", name=name, exact=exact).first.click()


def heard(page, box):
    page.wait_for_function("() => ![...document.querySelectorAll('.mic.on')].length")
    page.wait_for_timeout(80)


def grammar(browser, size):
    where = {"name": f"{size} grammar"}
    ctx, page, net = context(browser, size)
    watch(page, where)
    links = page.locator('[data-block="grammar"] a, [data-block="speaking"] a, [data-block="writing"] a').evaluate_all("l => l.map(a => a.hash)")
    check("today links", {"#/grammar/articles-1", "#/speaking/pron/v-w", "#/speaking/social/rp-meet-new-flatmate", "#/speaking/talk", "#/writing/wr-001"} <= set(links), str(links))
    go(page, "#/grammar")
    check("grammar: groups and levels", page.locator("h2", has_text="Sentence building").count() == 1 and page.get_by_label("Any level").count() == 1)
    look(page, size, "gr-list")
    page.get_by_role("link", name=re.compile("a, an, the")).first.click()
    page.wait_for_selector(".steps")
    text = main_text(page)
    check("rule: rule, implied meaning, trap, Urdu", all(s in text for s in ["The rule", "What it implies", "Trap for Urdu speakers", "In Urdu"]))
    page.locator(".ex .audio").first.click()
    page.wait_for_function("__spoken.length > 0")
    look(page, size, "gr-1-rule")
    nxt(page)
    drill = page.locator(".drill")
    drill.locator(".field").fill("she's  a DOCTOR")
    press(drill, "Check")
    check("fix: contraction, case and spaces accepted", "Right." in drill.inner_text(), drill.inner_text())
    look(page, size, "gr-2-right")
    press(drill, "Next drill")
    press(drill, "Hint")
    check("hint shown", "a or an?" in drill.inner_text())
    drill.locator(".field").fill("a")
    press(drill, "Check")
    check("gap: wrong word, why shown", "Not yet." in drill.inner_text() and "silent" in drill.inner_text())
    look(page, size, "gr-2-wrong")
    slip = state(page)["slips"][0]
    check("gap: whole sentence in slips", (slip["wrong"], slip["right"]) == ("I waited for a hour.", "I waited for an hour."), str(slip))
    page.reload()
    page.wait_for_selector(".drill")
    check("drills: resume at the next one", "Drill 3 of 7" in main_text(page))
    say_it(page, drill.locator(".mic"), "please open the window")
    heard(page, drill)
    press(drill, "Check")
    check("gap: spoken whole sentence", "Right." in drill.inner_text())
    press(drill, "Next drill")
    look(page, size, "gr-2-choose")
    drill.locator(".option").nth(1).click()
    check("choose: wrong and right marked", drill.locator(".option.wrong").count() == 1 and drill.locator(".option.right").count() == 1)
    press(drill, "Next drill")
    drill.locator(".field").fill("He is an honest man.")
    press(drill, "Check")
    press(drill, "My answer was also right")
    check("override: counted and slip retired", "Right." in drill.inner_text() and state(page)["slips"][-1]["box"] == 3)
    press(drill, "Next drill")
    check("translate: Urdu line", drill.locator(".ur").count() == 1)
    look(page, size, "gr-2-translate")
    press(drill, "Show the answer")
    check("show the answer", "My father is a teacher." in drill.inner_text())
    press(drill, "Next drill")
    drill.locator(".field").fill("My brother is an engineer.")
    press(drill, "Check my English")
    drill.locator(".feedback").wait_for()
    look(page, size, "gr-2-say")
    press(drill, "See the result")
    check("drills: summary", "4 of 7 right" in main_text(page), main_text(page)[:300])
    look(page, size, "gr-2-summary")
    press(page, "Try the missed ones again")
    check("drills: only the missed ones", "Drill 1 of 3" in main_text(page))
    nxt(page)
    card = page.locator(".card").first
    say_it(page, card.locator(".mic"), "my sister is a nurse")
    heard(page, card)
    press(card, "Check my English")
    card.locator(".feedback").wait_for()
    look(page, size, "gr-3-say")
    nxt(page)
    page.locator(".card .field").first.fill("I has a car.")
    press(page.locator(".card").first, "Check my English")
    page.locator(".fix").first.wait_for()
    look(page, size, "gr-4-write")
    nxt(page)
    page.locator(".finish").wait_for()
    look(page, size, "gr-5-done")
    st = state(page)
    check("grammar: SRS, block, time, points", st["srs"]["g:articles-1"]["state"] == "spoken" and st["day"]["blocks"]["grammar"]["done"] and st["log"][max(st["log"])].get("grammar", 0) > 0 and st["log"][max(st["log"])]["xp"] >= 40, str(st["srs"]))
    go(page, "#/grammar/wish")
    check("unit without implies and Urdu is tidy", "What it implies" not in main_text(page) and "In Urdu" not in main_text(page) and "undefined" not in main_text(page))
    go(page, "#/grammar/none")
    check("unknown unit", "not here yet" in main_text(page))
    ctx.close()


def matching(browser):
    ctx, page, _ = context(browser, "phone")
    cases = [("she's a doctor", "She is a doctor.", True), ("My brothers an engineer", "My brother is an engineer.", False), ("My brother's an engineer", "My brother is an engineer.", True), ("He's been there", "He has been there.", True),
             ("He is been there", "He's been there.", False), ("Id go", "I'd go.", False), ("I would go", "I'd go.", True), ("I had better go", "I'd better go.", True), ("She's a car", "She has a car.", False), ("I dont know", "I don't know.", True),
             ("i cannot  swim", "I can't swim.", True), ("I've got 2 cars", "I have got two cars.", True), ("She doesnt eat", "She does not eat.", True), ("", "x", False), ("My father’s car", "My father's car.", True)]
    got = page.evaluate("async l => { const m = await import('./js/pages/grammar.js'); return l.map(([a, b]) => m.accepts({prompt: 'x', answers: [b]}, a)); }", cases)
    for (a, b, want), g in zip(cases, got):
        check(f"accepts({a!r}, {b!r})", g == want, str(g))
    ctx.close()


def writing(browser, size, key):
    tag = "wr-key" if key else "wr"
    where = {"name": f"{size} {tag}"}
    ctx, page, net = context(browser, size, key=key)
    watch(page, where)
    go(page, "#/writing")
    check("writing: by kind", page.locator("h2", has_text="IELTS Task 2").count() == 1)
    look(page, size, f"{tag}-list")
    go(page, "#/writing/wr-001")
    page.locator("summary", has_text="Useful phrases").click()
    look(page, size, f"{tag}-1-plan")
    nxt(page)
    area = page.locator("textarea.editor")
    area.fill("Dear sir, I has a wedding on Friday. Can I take teh day off?")
    check("write: word count", "14 words of at least 40" in page.locator(".count").inner_text(), page.locator(".count").inner_text())
    page.wait_for_timeout(2200)
    left = page.locator(".time").first.inner_text()
    check("write: clock starts with typing", left < "19:59" and left > "19:50", left)
    press(page, "Pause")
    look(page, size, f"{tag}-2-write")
    page.reload()
    page.wait_for_selector("textarea.editor")
    check("write: draft kept after reload", "wedding" in area.input_value())
    check("write: clock kept after reload", page.locator(".time").first.inner_text() <= left)
    nxt(page)
    press(page, "Check my text")
    page.locator(".report").wait_for()
    check("check: two places underlined", page.locator(".lt").all_inner_texts() == ["has", "teh"], str(page.locator(".lt").all_inner_texts()))
    page.locator(".lt").first.click()
    check("check: rule and suggestion on tap", all(s in page.locator("dialog").inner_text() for s in ["have", "Use have with I."]))
    shot(page, f"{size}-{tag}-3-rule")
    page.keyboard.press("Escape")
    if key:
        text = page.locator(".report").inner_text()
        check("report: band, criteria, priorities", all(s in text for s in ["Estimated band 6.0", "Task response", "Coherence", "Vocabulary", "Grammar", "A warmer ending"]), text)
        page.locator("summary", has_text="corrected version").click()
        check("report: corrected version with changes", page.locator("ins").count() >= 2)
    else:
        check("no key: Gemini not called", not net["gemini"])
    look(page, size, f"{tag}-3-check")
    calls = net["lt"]
    press(page, "Check my text")
    page.get_by_text("not changed anything").wait_for()
    check("check: same text is not sent twice", net["lt"] == calls == 1)
    check("writing: errors in slips", [s["right"] for s in state(page)["slips"]] == (["I have a wedding"] if key else ["Dear sir, I have a wedding on Friday.", "Can I take the day off?"]), str(state(page)["slips"]))
    nxt(page)
    second = page.locator("textarea.editor")
    check("rewrite: starts from the first draft", "wedding" in second.input_value() and page.locator(".lt").count() == 2)
    panes = page.locator(".panes > .card")
    a, b = panes.nth(0).bounding_box(), panes.nth(1).bounding_box()
    check("rewrite: side by side on laptop, stacked on phone", (a["y"] == b["y"]) if size == "laptop" else b["y"] > a["y"] + 50)
    second.fill("Dear sir, I have a wedding on Friday. Could I take the day off?")
    page.wait_for_function("document.querySelectorAll('ins').length > 2")
    check("rewrite: changes highlighted", page.locator("ins").all_inner_texts() == ["have", "Could", "the"], str(page.locator("ins").all_inner_texts()))
    press(page, "Check the second draft")
    page.locator(".report").wait_for()
    look(page, size, f"{tag}-4-rewrite")
    nxt(page)
    page.locator(".checks input").first.check()
    check("compare: model and own text", "Dear Mr Hall" in main_text(page) and "Could I take" in main_text(page))
    look(page, size, f"{tag}-5-compare")
    nxt(page)
    page.locator(".finish").wait_for()
    look(page, size, f"{tag}-6-done")
    st = state(page)
    hist = st["pages"]["writing"]["work"]["wr-001"]["hist"]
    check("writing: both drafts and reports kept with dates", [(x["kind"], bool(x["rep"]), bool(x["t"])) for x in hist] == [("first", True, True), ("second", True, True)], str(hist)[:400])
    check("writing: block done, time counted", st["day"]["blocks"]["writing"]["done"] and st["log"][max(st["log"])].get("writing", 0) > 0)
    if key:
        net["status"], where["expect"] = 429, "429"
    go(page, "#/writing/free")
    look(page, size, f"{tag}-diary-empty")
    page.get_by_role("link", name="New page").click()
    page.wait_for_selector("textarea.editor")
    page.locator("textarea.editor").fill("Today I has a long walk by the river.")
    press(page, "Check my text")
    page.locator(".report").wait_for()
    check("diary: checked", page.locator(".lt").count() == 1)
    if key:
        check("diary: Gemini limit explained, grammar check still there", "free Gemini limit" in page.locator(".report").inner_text())
    look(page, size, f"{tag}-diary-page")
    go(page, "#/writing/free")
    check("diary: page listed", page.locator(".words li").count() == 1)
    look(page, size, f"{tag}-diary-list")
    page.locator(".words a").click()
    page.wait_for_selector("textarea.editor")
    press(page, "Delete this page")
    page.get_by_text("no pages yet").wait_for()
    press(page.locator("#toast"), "Undo")
    page.wait_for_selector("textarea.editor")
    check("diary: undo delete", "river" in page.locator("textarea.editor").input_value())
    ctx.close()


def pron(browser, size):
    where = {"name": f"{size} pron"}
    ctx, page, _ = context(browser, size)
    watch(page, where)
    go(page, "#/speaking")
    check("speaking: four parts, today's items", all(s in main_text(page) for s in ["Sounds", "Conversations", "Two-minute talk", "Shadowing", "/v/ and /w/"]))
    look(page, size, "sp-hub")
    go(page, "#/speaking/pron")
    look(page, size, "pr-list")
    go(page, "#/speaking/pron/v-w")
    look(page, size, "pr-1-how")
    nxt(page)
    drill = page.locator(".word-drill")
    say_it(page, drill.locator(".mic").first, "wary")
    page.locator(".word-drill .bad").wait_for()
    check("word: shows what was recognised", "Recognised as “wary”" in drill.inner_text())
    look(page, size, "pr-2-word-wrong")
    say_it(page, drill.locator(".mic").first, "very")
    page.locator(".word-drill .good").wait_for()
    check("word: honest wording, no score for the sound", "only your ear can judge" in drill.inner_text() and "%" not in drill.inner_text())
    press(drill, "Next word")
    press(drill, "Next word")
    say_it(page, drill.locator(".mic").first, "west")
    page.locator(".word-drill .bad").wait_for()
    check("word: other word of the pair explained", "other word of the pair" in drill.inner_text())
    drill.locator(".mic").first.click()  # refused
    page.locator(".word-drill .record").wait_for()
    check("word: refused microphone leaves a way on", "blocked" in drill.inner_text())
    look(page, size, "pr-2-word-refused")
    nxt(page)
    page.locator(".options.two .option").first.click()
    check("ear test: listen first", "Play the word first" in main_text(page))
    for i in range(10):
        page.evaluate("__spoken.length = 0")
        press(page, "Play the word")
        page.wait_for_function("__spoken.length > 0")
        word = page.evaluate("__spoken[0].text")
        page.wait_for_timeout(60)
        options = page.locator(".options.two .option")
        right = options.all_inner_texts().index(word)
        options.nth(right if i else 1 - right).click()
        a, b = page.get_by_role("button", name=re.compile("^(Next|See the result)$")).bounding_box(), page.locator(".sticky").bounding_box()
        check("ear test: Next is above the bottom bar", a["y"] + a["height"] <= b["y"] + 1, f"{a} {b}")
        if i < 2:
            look(page, size, f"pr-3-pair-{i}")
        page.get_by_role("button", name=re.compile("^(Next|See the result)$")).click()
    check("ear test: score", "9 of 10 right" in main_text(page))
    look(page, size, "pr-3-score")
    nxt(page)
    page.locator(".recordbox .mic").click()
    page.wait_for_function("document.querySelector('.recordbox .mic').classList.contains('on')")
    page.wait_for_timeout(600)
    page.locator(".recordbox .mic").click()
    page.evaluate("window.__played = 0; const p = HTMLMediaElement.prototype.play; HTMLMediaElement.prototype.play = function () { __played++; return p.call(this); }; __spoken.length = 0;")
    press(page, "Play both")
    page.wait_for_function("__played === 1 && __spoken.length > 0")
    look(page, size, "pr-4-compare")
    nxt(page)
    say_it(page, page.locator(".shadow-line .mic").first, "we visited the village wary early")
    page.locator(".score").wait_for()
    check("sentence: missed word marked", page.locator(".score .miss").all_inner_texts() == ["very"])
    look(page, size, "pr-5-sentence")
    press(page, "Next")
    page.locator("summary", has_text="Type instead").click()
    page.get_by_label("Type the line").fill("the vet was wearing a wet vest")
    press(page, "Compare")
    check("sentence: typing works", "100%" in main_text(page))
    look(page, size, "pr-5-typed")
    nxt(page)
    look(page, size, "pr-6-twister")
    nxt(page)
    page.locator(".finish").wait_for()
    look(page, size, "pr-7-done")
    st = state(page)
    check("pron: SRS, score, time", "p:v-w" in st["srs"] and st["pages"]["speaking"]["pairs"]["v-w"] == {"right": 9, "total": 10} and st["log"][max(st["log"])].get("pron", 0) > 0, str(st["srs"]))
    check("pron: speaking block still open", not st["day"]["blocks"]["speaking"]["done"] and "today’s conversation" in main_text(page))
    go(page, "#/speaking/pron/stress-nouns")
    check("unit without pairs has no ear test", "Ear test" not in page.locator(".steps").inner_text())
    ctx.close()


def social_no_key(browser, size):
    where = {"name": f"{size} social"}
    ctx, page, net = context(browser, size)
    watch(page, where)
    go(page, "#/speaking/social")
    look(page, size, "so-list")
    go(page, "#/speaking/social/rp-meet-new-flatmate")
    look(page, size, "so-1-scene")
    nxt(page)
    say_it(page, page.locator(".shadow-line .mic").first, "nice to meet you I'm Sana")
    page.locator(".score").wait_for()
    look(page, size, "so-2-phrases")
    nxt(page)
    check("model: speaker shown, not read as part of the line", "Tom" in page.locator(".line-text small").inner_text() and "Tom:" not in page.locator(".line-text").inner_text())
    look(page, size, "so-3-model")
    nxt(page)
    check("guided: opening line and four steps", "Hiya" in main_text(page) and page.locator(".answer").count() == 4)
    page.locator(".answer .field").first.fill("Hi Tom, I has just arrived.")
    press(page, "Check my English")
    page.locator(".feedback").wait_for()
    look(page, size, "so-4-guided")
    nxt(page)
    page.locator(".finish").wait_for()
    check("no key: Gemini not called", not net["gemini"])
    go(page, "#/speaking/social/st-weather")
    for name in ("Scene", "Your turn"):
        check(f"item with missing fields: {name}", step(page) == name and "undefined" not in main_text(page))
        if name == "Scene":
            nxt(page)
    look(page, size, "so-sparse")
    go(page, "#/speaking/social/i1")
    nxt(page)
    check("IELTS 1: every question", page.locator(".answer").count() == 2)
    look(page, size, "so-ielts1")
    go(page, "#/speaking/social/i3")
    nxt(page)
    check("IELTS 3: question", page.locator(".answer").count() == 1)
    go(page, "#/speaking/social/i2")
    nxt(page)
    look(page, size, "so-ielts2-plan")
    press(page, "I am ready to talk")
    press(page, "Type my talk")
    page.get_by_label("What you said").fill("I would like to talk about my uncle. I has known him all my life.")
    press(page, "Get feedback")
    page.locator(".feedback").wait_for()
    check("IELTS 2: feedback with the model", "Compare with" in main_text(page))
    look(page, size, "so-ielts2-feedback")
    ctx.close()


def social_key(browser, size):
    where = {"name": f"{size} chat"}
    ctx, page, net = context(browser, size, key=True)
    watch(page, where)
    go(page, "#/speaking/social/rp-meet-new-flatmate")
    nxt(page)
    nxt(page)
    look(page, size, "ch-1-start")
    page.locator(".accent select").first.select_option("en-US")
    press(page, "Start the conversation")
    page.locator(".bubble").wait_for()
    page.wait_for_function("__spoken.length > 0")
    check("chat: opening line spoken in the chosen accent, no request", page.evaluate("__spoken[0].lang") == "en-US" and not net["gemini"])
    say_it(page, page.locator(".answer .mic"), "Hi Tom I am agree with you")
    heard(page, None)
    press(page, "Send")
    page.wait_for_function("document.querySelectorAll('.bubble').length === 3")
    reply = page.locator(".bubble").nth(2).inner_text()
    check("chat: reply without a name in front", "Oh nice" in reply and "Tom: Oh" not in reply, reply)
    sent = net["gemini"][0]
    check("chat: character, scene and history sent", "engineering student" in json.dumps(sent["systemInstruction"]) and sent["contents"][0]["role"] == "user" and "am agree" in json.dumps(sent["contents"]))
    page.wait_for_timeout(200)
    a, b = page.get_by_role("button", name="Send").bounding_box(), page.locator(".sticky").bounding_box()
    check("chat: Send is above the bottom bar", a["y"] + a["height"] <= b["y"] + 1, f"{a} {b}")
    shot(page, f"{size}-ch-2-view")
    look(page, size, "ch-2-turn")
    net["status"], where["expect"] = 429, "429"
    page.locator(".answer .field").fill("What do you study?")
    press(page, "Send")
    page.get_by_text("free Gemini limit").wait_for()
    look(page, size, "ch-3-limit")
    net["status"] = 200
    press(page, "Try again")
    page.wait_for_function("document.querySelectorAll('.bubble').length === 5")
    page.reload()
    page.get_by_role("button", name="Go on", exact=True).click()
    check("chat: goes on after a reload", page.locator(".bubble").count() == 5)
    for i in range(10):
        page.locator(".answer .field").fill(f"I arrived today, number {i}")
        press(page, "Send")
        page.wait_for_function("n => document.querySelectorAll('.bubble').length === n", arg=7 + 2 * i if i < 9 else 24)
    check("chat: ends after 12 turns", "full conversation" in main_text(page) and page.locator(".answer").count() == 0)
    press(page, "Get feedback")
    page.locator(".report").wait_for()
    text = page.locator(".report").inner_text()
    check("chat: report", all(s in text for s in ["I agree with you", "I only got here today", "You asked a clear question.", "Yes, you agreed"]), text)
    look(page, size, "ch-4-report")
    st = state(page)
    check("chat: slip and history", any(s["right"] == "I agree with you" for s in st["slips"]) and st["pages"]["speaking"]["talks"][0]["kind"] == "social" and st["pages"]["speaking"]["live"] is None)
    nxt(page)
    check("chat: model comes after", step(page) == "Model")
    nxt(page)
    page.locator(".finish").wait_for()
    go(page, "#/speaking/social/st-weather")
    nxt(page)
    press(page, "Start the conversation")
    page.locator(".bubble").wait_for()
    check("chat: partner opens when the scene has no opening", "Oh nice" in page.locator(".bubble").inner_text())
    go(page, "#/speaking/social/i1")
    nxt(page)
    press(page, "Start the conversation")
    page.locator(".bubble").wait_for()
    check("examiner: first question", "home town" in page.locator(".bubble").inner_text() and "examiner" in main_text(page))
    press(page, "Send")
    check("chat: empty answer is not sent", "Say or type something" in main_text(page))
    ctx.close()


def talk(browser, size, key):
    tag = "tk-key" if key else "tk"
    where = {"name": f"{size} {tag}"}
    ctx, page, net = context(browser, size, key=key)
    watch(page, where)
    page.evaluate("""import('./js/core.js').then(c => { const st = c.pageState('speaking'); st.talks = [{id: 'old', t: Date.now() - 864e5 * 130, day: '2026-01-01', kind: 'talk', topic: 'My first talk', text: 'I am teacher and I like tea', words: 7, secs: 40, report: {source: 'languagetool', errors: [{wrong: 'a', right: 'b', why: 'c'}], ok: false, corrected: 'I am a teacher.', note: '', praise: '', natural: '', level: ''}}]; c.savePage('speaking'); })""")
    page.wait_for_timeout(600)
    go(page, "#/speaking/talk")
    check("talk: today's topic", "Introduce yourself" in main_text(page))
    page.get_by_label("Notes").fill("name, city, job")
    page.wait_for_timeout(1300)
    check("talk: planning minute runs", page.locator(".time").inner_text() in ("0:59", "0:58"), page.locator(".time").inner_text())
    look(page, size, f"{tag}-1-plan")
    press(page, "I am ready to talk")
    check("talk: notes stay visible", "name, city, job" in main_text(page))
    look(page, size, f"{tag}-2-talk")
    page.evaluate("__say.push('hello I am Bilal and I am agree with you', 'I live in Lahore with my family')")
    press(page, "Start talking")
    page.get_by_label("What you said").wait_for()
    said = page.get_by_label("What you said").input_value()
    check("talk: transcript goes on after a pause of the recogniser", "Bilal" in said and "Lahore" in said, said)
    look(page, size, f"{tag}-3-text")
    press(page, "Get feedback")
    page.locator(".feedback").first.wait_for()
    check("talk: feedback", ("I agree with you" if key else "Check it yourself") in main_text(page))
    look(page, size, f"{tag}-4-feedback")
    table = page.locator("table").inner_text()
    check("talk: first and last compared", "Words a minute" in table and "Different words" in table and "14.3" in table, table)
    page.wait_for_timeout(300)
    if not key:
        press(page, "Check it again")
        page.wait_for_timeout(500)
        check("talk: same talk is not saved twice", len(state(page)["pages"]["speaking"]["talks"]) == 2)
        press(page, "Start again")
        press(page, "I am ready to talk")
        press(page, "Start talking")  # refused twice
        page.get_by_text("The microphone is blocked").wait_for()
        press(page, "Record my voice instead")
        page.wait_for_function("document.querySelector('.mic.on')")
        page.wait_for_timeout(700)
        press(page, "Stop recording")
        page.locator("audio").wait_for()
        look(page, size, f"{tag}-5-recorded")
        page.get_by_label("What you said").fill("I am Bilal and I has a small shop.")
        press(page, "Get feedback")
        page.locator(".feedback").first.wait_for()
        page.locator("summary", has_text="Choose another topic").click()
        page.get_by_label("Another topic").fill("My street")
        press(page, "Use this topic")
        check("talk: another topic", "My street" in main_text(page))
        # everything of today's block
        page.evaluate("""import('./js/core.js').then(c => { const st = c.pageState('speaking'); st.items = {'v-w': {done: c.dateKey()}, 'rp-meet-new-flatmate': {done: c.dateKey(), at: 0, max: 3, marks: {}}}; })""")
        press(page, "I am ready to talk")
        press(page, "Type my talk")
        page.get_by_label("What you said").fill("My street is quiet and long and old.")
        press(page, "Get feedback")
        page.get_by_text("Today’s speaking block is done").wait_for()
        check("speaking: block done when all three are", state(page)["day"]["blocks"]["speaking"]["done"])
    ctx.close()


def clocks(browser):
    """The minute, the two minutes and the longest delay of a save, with a fake clock."""
    where = {"name": "clocks"}
    ctx, page, _ = context(browser, "phone", stt=None)
    watch(page, where)
    page.clock.install()
    page.goto(BASE + "#/speaking/talk")
    page.reload()
    page.get_by_role("button", name="Start the minute").click()
    page.clock.run_for(61000)
    check("plan: the minute ends", "The minute is over" in main_text(page) and page.locator(".time").inner_text() == "0:00")
    press(page, "I am ready to talk")
    check("no speech recognition: recording offered", page.get_by_role("button", name="Record my voice instead").count() == 1 and "cannot turn speech into text" in main_text(page))
    press(page, "Record my voice instead")
    page.wait_for_function("document.querySelector('.mic.on')")
    page.clock.run_for(121000)
    page.locator("audio").wait_for()
    check("recording stops at two minutes", state_now(page)["pages"]["speaking"]["talk"]["secs"] in (120, 121), str(state_now(page)["pages"]["speaking"]["talk"]))
    page.clock.run_for(3000)
    writes = page.evaluate("""async () => { window.__writes = 0; const set = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { if (k === 'f180') __writes++; return set.call(this, k, v); }; window.__core = await import('./js/core.js'); }""")
    for _ in range(12):
        page.evaluate("__core.save()")
        page.clock.run_for(200)
    n = page.evaluate("__writes")
    check("save: written within 2 s although changes go on", n == 1, str(n))
    ctx.close()


def state_now(page):
    page.clock.run_for(2500)
    return json.loads(page.evaluate("localStorage.getItem('f180')"))


def shadow(browser, size):
    where = {"name": f"{size} shadow"}
    ctx, page, _ = context(browser, size)
    watch(page, where)
    page.evaluate("import('./js/core.js').then(c => c.addSlip({kind: 'x', wrong: 'He go to the shop.', right: 'He goes to the shop.', why: ''}))")
    go(page, "#/speaking/shadow")
    page.get_by_label("Text to shadow").fill("The rain has stopped. Shall we go out? Yes, let's!")
    look(page, size, "sh-1-setup")
    press(page, "Start")
    check("shadow: sentence by sentence", "Sentence 1 of 3" in main_text(page))
    page.locator(".accent select").first.select_option("en-US")
    page.locator(".shadow-line .audio").click()
    page.wait_for_function("__spoken.length > 0")
    check("shadow: chosen accent", page.evaluate("__spoken.at(-1).lang") == "en-US")
    say_it(page, page.locator(".shadow-line .mic").first, "the train stopped")
    page.locator(".score").wait_for()
    press(page, "Save this line")
    look(page, size, "sh-2-line")
    for _ in range(3):
        press(page, "Next")
    check("shadow: weak sentence offered again", "Say these again" in main_text(page) and page.locator(".option").count() == 1)
    look(page, size, "sh-3-end")
    press(page, "Another text")
    check("shadow: saved line and corrected sentence", page.get_by_role("button", name="The rain has stopped.", exact=True).count() == 1 and page.get_by_role("button", name="He goes to the shop.").count() == 1)
    look(page, size, "sh-4-saved")
    page.get_by_role("button", name="He goes to the shop.").click()
    check("shadow: corrected sentence opens", "Sentence 1 of 1" in main_text(page))
    ctx.close()


def typing_only(browser):
    """No speech recognition, no microphone, no voices: every flow can still be finished by typing."""
    where = {"name": "typing only"}
    ctx, page, _ = context(browser, "phone", stt=None, voices=())
    ctx.clear_permissions()
    page.add_init_script("Object.defineProperty(navigator, 'mediaDevices', {value: undefined})")
    page.reload()
    watch(page, where)
    go(page, "#/speaking/pron/v-w")
    nxt(page)
    check("typing: word drill by ear", page.get_by_role("button", name="It sounds the same", exact=True).count() == 1)
    press(page, "Record yourself")
    check("typing: no recorder, a clear note", "cannot record" in main_text(page))
    press(page, "It sounds the same")
    look(page, "phone", "ty-word")
    nxt(page)
    press(page, "Play the word")
    page.get_by_text("no English voice, so the test").wait_for()
    nxt(page)
    nxt(page)
    check("typing: line field open", page.get_by_label("Type the line").is_visible())
    look(page, "phone", "ty-sentence")
    for hash_ in ("#/speaking/social/rp-meet-new-flatmate", "#/speaking/social/i1"):
        go(page, hash_)
        while page.locator(".answer").count() == 0:
            nxt(page)
        page.locator(".answer .field").first.fill("I live in Lahore because my family is there.")
        page.locator(".answer .field").first.press("Enter")
        page.locator(".feedback").wait_for()
    go(page, "#/speaking/talk")
    press(page, "I am ready to talk")
    check("typing: talk page offers typing", page.get_by_role("button", name="Type my talk").count() == 1)
    look(page, "phone", "ty-talk")
    go(page, "#/grammar/articles-1")
    nxt(page)
    page.locator(".drill .field").fill("She is a doctor")
    page.locator(".drill .field").press("Enter")
    check("typing: grammar drill", "Right." in main_text(page))
    ctx.close()


def missing(browser, size):
    where = {"name": f"{size} missing"}
    ctx, page, _ = context(browser, size)
    for name in DATA:
        ctx.route(f"**/data/{name}.json", lambda r: r.fulfill(json=[]))
    page.reload()
    page.wait_for_selector("#main .page > *")
    watch(page, where)
    for hash_ in ("#/grammar", "#/writing", "#/speaking", "#/speaking/pron", "#/speaking/social", "#/speaking/talk", "#/speaking/shadow", "#/speaking/pron/v-w", "#/writing/wr-001"):
        go(page, hash_)
        check(f"{hash_}: something useful without content", len(main_text(page)) > 60)
        layout(page, f"{size} {hash_} empty")
    ctx.close()


def reset(browser):
    where = {"name": "reset"}
    ctx, page, _ = context(browser, "phone")
    watch(page, where)
    go(page, "#/library")
    page.locator("input[type=file]").first.set_input_files({"name": "book.txt", "mimeType": "text/plain", "buffer": b"Chapter 1\n\nIt was a quiet morning.\n\nNobody came."})
    page.wait_for_timeout(900)
    count = """() => new Promise(ok => { const r = indexedDB.open('f180-library'); r.onupgradeneeded = () => {}; r.onsuccess = () => { const db = r.result; if (!db.objectStoreNames.contains('files')) { db.close(); indexedDB.deleteDatabase('f180-library'); return ok(-1); } const q = db.transaction('files').objectStore('files').count(); q.onsuccess = () => { db.close(); ok(q.result); }; }; })"""
    check("reset: a book is there before", page.evaluate(count) == 1)
    go(page, "#/settings")
    press(page, "Reset everything")
    with page.expect_navigation():
        press(page, "Delete my progress")
    page.get_by_text("Everything was reset").wait_for()
    check("reset: the book database is gone", page.evaluate(count) == -1)
    go(page, "#/library")
    check("reset: library opens empty", "book" not in page.locator(".words").all_inner_texts())
    ctx.close()


def tick(browser):
    """The tick stays on the line of its text, also with a long text on a narrow phone."""
    ctx, page, _ = context(browser, "phone")
    r = page.evaluate("""async () => { const c = await import('./js/core.js'); const p = c.h('p', {class: 'good'}, c.icon('check', 18), 'Your explanation is clear, and you used the past tense correctly in all of the three sentences that you wrote.');
      document.querySelector('#main .page').append(p); const range = document.createRange(); range.selectNodeContents(p.lastChild); const a = p.firstChild.getBoundingClientRect(), b = range.getClientRects()[0]; return [a.top, a.bottom, b.top, b.bottom, range.getClientRects().length]; }""")
    check("tick on the first line of a long text", r[4] > 1 and r[0] >= r[2] - 4 and r[1] <= r[3] + 4, str(r))
    ctx.close()


def real(browser):
    """The real content files, Chrome's own recogniser with the fake microphone, one real LanguageTool call."""
    where = {"name": "real"}
    ctx, page, _ = context(browser, "phone", stt=False, voices=None, fixtures=False, lt=False)
    watch(page, where)
    units = json.loads((t.ROOT / "data/grammar.json").read_text(encoding="utf-8"))
    bad = page.evaluate("""async () => { const m = await import('./js/pages/grammar.js'); const u = await (await fetch('data/grammar.json')).json(); const out = [];
      for (const x of u) for (const d of x.drills) { if (!d.answers) continue; for (const a of d.answers) if (!m.accepts(d, a)) out.push([x.id, a]);
        const s = (d.prompt.match(/“([^”]+)”/) || [])[1]; if (d.type === 'fix' && s && m.accepts(d, s)) out.push([x.id, 'accepts the mistake: ' + s]); } return out; }""")
    check("real grammar: every answer accepted, no mistake accepted", not bad, str(bad[:5]))
    for u in units:
        go(page, f"#/grammar/{u['id']}")
        layout(page, f"real {u['id']}")
        page.locator(".sticky .primary").click()
        page.wait_for_timeout(60)
        layout(page, f"real {u['id']} drill")
        if "undefined" in main_text(page):
            check(f"real {u['id']}: no undefined", False)
    social = json.loads((t.ROOT / "data/social.json").read_text(encoding="utf-8"))
    for x in social:
        go(page, f"#/speaking/social/{x['id']}")
        layout(page, f"real {x['id']}")
        page.locator(".steps button").last.wait_for()
        tasks, clean = 0, True
        while True:  # Part 2 shows the model after the talk, so the task is not always the last step
            tasks += page.locator(".answer, textarea").count()
            clean = clean and "undefined" not in main_text(page)
            if page.locator(".sticky .primary").inner_text() == "Finish":
                break
            nxt(page)
            layout(page, f"real {x['id']} {step(page)}")
        check(f"real {x['id']}: has a task", tasks > 0 and clean)
    go(page, "#/speaking/social")
    shot(page, "phone-real-social", True)
    go(page, "#/grammar")
    shot(page, "phone-real-grammar", True)
    go(page, "#/speaking/talk")
    press(page, "I am ready to talk")
    press(page, "Start talking")
    page.wait_for_timeout(6000)
    if page.get_by_role("button", name="Stop", exact=True).count():
        press(page, "Stop")
    page.wait_for_function("() => !document.querySelector('.mic.on')", timeout=40000)
    page.wait_for_timeout(500)
    print("  recogniser:", main_text(page)[60:420].replace("\n", " | "))
    go(page, "#/writing/free/1")
    page.locator("textarea.editor").fill("He have a very big car. I seen it yesterday near teh station.")
    press(page, "Check my text")
    page.locator(".report").wait_for(timeout=30000)
    check("real LanguageTool: places underlined", page.locator(".lt").count() >= 2, page.locator(".report").inner_text())
    print("  LanguageTool:", page.locator(".lt").all_inner_texts())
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
        steps = [(f"{fn.__name__} {s}", lambda b, fn=fn, s=s: fn(b, s)) for fn in (grammar, pron, social_no_key, social_key, shadow, missing) for s in t.SIZES]
        steps += [(f"{fn.__name__} {s} {'key' if k else 'nokey'}", lambda b, fn=fn, s=s, k=k: fn(b, s, k)) for fn in (writing, talk) for s in t.SIZES for k in (False, True)]
        steps += [(fn.__name__, fn) for fn in (matching, clocks, typing_only, reset, tick, real)]
        only = sys.argv[1:]
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", f"--use-file-for-fake-audio-capture={t.MIC}"])
            for name, fn in steps:
                if only and not any(name.startswith(o) for o in only):
                    continue
                print("-", name, flush=True)
                try:
                    fn(browser)
                except Exception as e:
                    check(f"{name}: finished", False, str(e)[:900])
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
