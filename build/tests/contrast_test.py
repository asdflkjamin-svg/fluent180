"""Can everything be read and pressed? Contrast, clipped text, width and tap size on every kind of screen.

    python build/tests/contrast_test.py [step names]

The other suites already walk through every route and state of the app and call layout() on each screen. This test
runs the same walks with layout() replaced by audit(), which measures the screen in light AND dark at both sizes:
- every visible text node, value, placeholder and generated letter against the real background behind it
  (alpha and opacity composited; gradients at every stop; the paper grain at its darkest and lightest pixel):
  4.5:1, or 3:1 for large or bold-large text, disabled controls, icons, field borders and focus rings;
- text cut off or running out of its box, elements wider than the screen, controls under 44 px on the phone.
"controls" repeats the text check on hovered, pressed and focused controls. "theme" checks the light default.
Own web server on port 8797. No outside request is needed.
"""
import json
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

import core_test as t
import media_test as md
import skills_test as sk
import culture_test as cu

t.PORT = 8797
BASE = f"http://localhost:{t.PORT}/"
found, seen = {}, {"text": 0, "icon": 0, "control": 0, "screens": 0}

AUDIT = r"""async ({phone, only}) => {
  if (!document.getElementById('still')) { const s = document.createElement('style'); s.id = 'still'; s.textContent = '*,::before,::after{transition:none!important;animation:none!important}'; document.head.append(s); }
  const parse = c => { const n = (c.match(/-?[\d.]+(?:e-?\d+)?/g) || []).map(Number); if (/^color\(srgb/.test(c)) { n[0] *= 255; n[1] *= 255; n[2] *= 255; } return n.length < 3 ? null : [n[0], n[1], n[2], n[3] ?? 1]; };
  const over = (a, b) => { const k = a[3] + b[3] * (1 - a[3]); return k ? [0, 1, 2].map(i => (a[i] * a[3] + b[i] * b[3] * (1 - a[3])) / k).concat(k) : [0, 0, 0, 0]; };
  const lum = c => { const [r, g, b] = c.map(v => { v /= 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const hex = c => '#' + c.slice(0, 3).map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
  window.__tiles ||= {};
  const tile = async src => window.__tiles[src] ||= await (async () => {
    const im = new Image(); im.src = src; await im.decode(); const c = document.createElement('canvas'); c.width = im.width || 16; c.height = im.height || 16;
    const g = c.getContext('2d'); g.drawImage(im, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data, all = new Map();
    for (let i = 0; i < d.length; i += 4) all.set([d[i], d[i + 1], d[i + 2], d[i + 3]].join(), [d[i], d[i + 1], d[i + 2], d[i + 3] / 255]);
    return [...all.values()].slice(0, 64); })();
  const split = v => { const out = []; let depth = 0, part = ''; for (const ch of v) { if (ch === '(') depth++; if (ch === ')') depth--; if (ch === ',' && !depth) { out.push(part.trim()); part = ''; } else part += ch; } return out.concat(part.trim()); };
  // The colours one element can put on top of the colours below it.
  const paint = async (cs, below) => {
    let now = below; const bg = parse(cs.backgroundColor); if (bg && bg[3]) now = now.map(b => over(bg, b));
    if (cs.backgroundImage !== 'none') {
      const images = split(cs.backgroundImage), repeats = split(cs.backgroundRepeat);
      for (let i = images.length - 1; i >= 0; i--) {
        if (images[i] === 'none') continue;
        let colours;
        if (images[i].includes('gradient')) colours = (images[i].match(/(?:rgba?|color)\([^)]*\)/g) || []).map(parse);
        else { if (repeats[i % repeats.length] === 'no-repeat') continue; colours = await tile(images[i].slice(5, -2)); } // an arrow beside the text is no background
        now = [...(images[i].includes('gradient') && !/^linear/.test(images[i]) ? now : []), ...now.flatMap(b => colours.map(c => over(c, b)))];
      }
      if (now.length > 12) { now.sort((a, b) => lum(a) - lum(b)); now = [...now.slice(0, 6), ...now.slice(-6)]; }
    }
    return now;
  };
  const cache = new Map();
  const behind = async el => {
    if (!el) return [[255, 255, 255, 1]];
    if (cache.has(el)) return cache.get(el);
    const own = parse(getComputedStyle(el).backgroundColor), top = el.matches('dialog, #toast');
    const got = await paint(getComputedStyle(el), own?.[3] === 1 || top ? [own] : await behind(el.parentElement));
    cache.set(el, got); return got;
  };
  const fade = el => { let o = 1; for (let e = el; e; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };
  const name = el => { const one = e => e.tagName.toLowerCase() + (e.getAttribute('class') ? '.' + e.getAttribute('class').trim().split(/\s+/).join('.') : ''); return (el.parentElement && el.parentElement !== document.body ? one(el.parentElement) + ' > ' : '') + one(el); };
  const bad = [], count = {text: 0, icon: 0, control: 0};
  const fail = (kind, el, detail) => bad.push([kind, name(el), detail]);
  const contrast = (kind, el, colour, backs, need, text = '') => {
    const c = parse(colour); if (!c) return;
    const f = [c[0], c[1], c[2], c[3] * fade(el)]; let worst = 99, at = null;
    for (const b of backs) { const r = ratio(over(f, b), b); if (r < worst) { worst = r; at = b; } }
    if (worst < need - .005) fail(kind, el, `${worst.toFixed(2)}:1 needs ${need}, ${hex(c)}${c[3] * fade(el) < 1 ? ` at ${(c[3] * fade(el)).toFixed(2)}` : ''} on ${hex(at)} ${text.trim().slice(0, 40)}`);
  };
  const needs = (cs, el) => { const px = parseFloat(cs.fontSize); return el.closest(':disabled') || px >= 24 || (px >= 18.66 && +cs.fontWeight >= 700) ? 3 : 4.5; };
  const shown = el => el.checkVisibility({visibilityProperty: true}) && el.getClientRects().length > 0;
  const root = only || document.querySelector('dialog[open]') || document.body;
  const scroller = el => { for (let e = el.parentElement; e; e = e.parentElement) if (/auto|scroll/.test(getComputedStyle(e).overflowX) && !e.matches('html, body, dialog, #rail')) return e; return null; };

  // text nodes
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let n = walk.nextNode(); n; n = walk.nextNode()) {
    const el = n.parentElement; if (!n.data.trim() || el.closest('script, style, noscript, option, textarea, title, iframe') || !shown(el)) continue;
    const range = document.createRange(); range.selectNodeContents(n); const rects = [...range.getClientRects()].filter(r => r.width > 0); if (!rects.length) continue;
    count.text++;
    const cs = getComputedStyle(el), svg = el instanceof SVGElement;
    contrast('contrast', el, svg ? cs.fill : cs.color, await behind(el), needs(cs, el), n.data);
    if (svg) continue;
    const left = Math.min(...rects.map(r => r.left)), right = Math.max(...rects.map(r => r.right));
    let box = el; while (getComputedStyle(box).display.startsWith('inline') && !/flex|grid|block/.test(getComputedStyle(box).display)) box = box.parentElement;
    // kept white space may hang over the end of a line: nothing of the text itself is outside
    const b = box.getBoundingClientRect(), hang = cs.whiteSpace.startsWith('pre') ? 8 : 0; if (right > b.right + 1.5 + hang || left < b.left - 1.5) fail('overflow', el, `text ${Math.round(left)}..${Math.round(right)} in box ${Math.round(b.left)}..${Math.round(b.right)} ${n.data.trim().slice(0, 40)}`);
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      const o = getComputedStyle(e); if (o.overflowX === 'visible') continue; const r = e.getBoundingClientRect();
      if (/hidden|clip/.test(o.overflowX) && (right > r.right + 1.5 || left < r.left - 1.5)) fail('clipped', el, n.data.trim().slice(0, 40));
      break;
    }
    const press = el.closest('button, a.btn, .chip'); if (press) { const r = press.getBoundingClientRect(); if (Math.max(...rects.map(x => x.bottom)) > r.bottom + 3 || Math.min(...rects.map(x => x.top)) < r.top - 3) fail('overflow', el, 'text taller than its button'); }
  }
  const all = root === document.body ? [...root.querySelectorAll('*')] : [root, ...root.querySelectorAll('*')];
  const canvas = document.createElement('canvas').getContext('2d');
  for (const el of all) {
    if (!shown(el)) continue;
    const cs = getComputedStyle(el);
    // letters and signs made by the style sheet
    for (const p of ['::before', '::after']) {
      const ps = getComputedStyle(el, p); if (/^(none|normal|"")/.test(ps.content) || ps.display === 'none') continue;
      count.text++; const pb = parse(ps.backgroundColor); contrast('contrast', el, ps.color, await paint(ps, pb?.[3] === 1 ? [pb] : await behind(el)), needs(ps, el), `${p} ${ps.content}`);
    }
    if (el.matches('svg.icon')) { count.icon++; contrast('icon', el, cs.color, await behind(el), 3); }
    if (el.matches('.dot')) { count.icon++; contrast('icon', el, cs.borderTopColor, await behind(el.parentElement), 3); }
    if (el.matches('input:not([type=checkbox], [type=range], [type=file]), textarea, select')) {
      const text = el.matches('select') ? el.selectedOptions[0]?.textContent || '' : el.value; count.text++;
      if (text) contrast('contrast', el, cs.color, await behind(el), needs(cs, el), text);
      else if (el.placeholder) { const ps = getComputedStyle(el, '::placeholder'); contrast('placeholder', el, ps.color, (await behind(el)), 4.5 / 1, el.placeholder); if (+ps.opacity < 1) fail('placeholder', el, `opacity ${ps.opacity}`); }
      contrast('field border', el, cs.borderTopColor, await behind(el.parentElement), 3);
      if (!el.matches('textarea, [type=password], [type=date], [type=number]')) { // one line only: does it fit?
        const words = el.matches('select') ? text : el.value ? '' : el.placeholder; canvas.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
        const room = el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight), want = canvas.measureText(words).width; if (want > room + 1.5) fail('clipped', el, `needs ${Math.round(want)} px, has ${Math.round(room)}: ${words.slice(0, 50)}`);
      }
    }
    const r = el.getBoundingClientRect();
    if (r.width && (r.right > innerWidth + 1 || r.left < -1) && !scroller(el) && !el.closest('svg')) fail('too wide', el, `${Math.round(r.left)}..${Math.round(r.right)} of ${innerWidth}`);
    if (el.matches('button, a[href], select, input:not([type=file]), textarea, summary, [role=button]')) {
      count.control++; if (!phone) continue;
      // links and words inside a sentence are as high as their line; a tick box is pressed through its label
      const sentence = el.matches('.tap, .lt') || (el.matches('a') && [...el.parentNode.childNodes].some(n => n.nodeType === 3 && n.data.trim()));
      const hit = (el.matches('input[type=checkbox]') && el.closest('label') || el).getBoundingClientRect();
      if (!sentence && (hit.width < 43.5 || hit.height < 43.5)) fail('small', el, `${Math.round(hit.width)}x${Math.round(hit.height)} ${el.textContent.trim().slice(0, 30)}`);
    }
  }
  if (document.documentElement.scrollWidth > document.documentElement.clientWidth) bad.push(['too wide', 'html', `scrolls sideways: ${document.documentElement.scrollWidth}`]);
  return {bad, count};
}"""


def note(kind, where, theme, size, selector, detail):
    key = (kind, theme, size, selector)
    if key not in found:
        found[key] = [where, detail, 0]
        print(f"FAIL {kind} | {where} | {theme} {size} | {selector} | {detail}", flush=True)
    found[key][2] += 1


def audit(page, name, only=None):
    """Measure the screen in both themes, then put the theme back."""
    w = page.viewport_size["width"]
    size, route = "phone" if w < 600 else "laptop", page.evaluate("location.hash") or "#/today"
    old = page.evaluate("document.documentElement.dataset.theme")
    for theme in ("light", "dark"):
        page.evaluate("t => { document.documentElement.dataset.theme = t; }", theme)
        r = page.evaluate(AUDIT, {"phone": size == "phone", "only": only})
        for kind, selector, detail in r["bad"]:
            note(kind, f"{route} ({name})", theme, size, selector, detail)
        for k, v in r["count"].items():
            seen[k] += v
        seen["screens"] += 1
    page.evaluate("t => { document.documentElement.dataset.theme = t; }", old)


def shot(page, name, full=False):
    """The walks take a picture of every open dialog, so those are measured here."""
    if page.locator("dialog[open]").count():
        audit(page, f"{name} dialog")


def controls(browser, size):
    """Hover, press and focus one of each kind of control, with the paint of that moment."""
    ctx, page, _ = sk.context(browser, size, fixtures=False)
    page.evaluate("import('./js/core.js').then(c => { const t = c.dateKey(); c.profile({start: c.addDays(t, -6)}); c.setting({adult: true}); c.doneBlock('grammar'); c.srs.see('w:453'); c.srs.see('w:1'); })")
    page.wait_for_timeout(500)
    kinds = "button, a.btn, a.card, .seg > a, #rail a, #tabs a, #top a, .words a, .block-links a, .page > a, select, input, textarea, summary, .tap"
    for hash_ in ["#/today", "#/vocab", "#/vocab/decks", "#/vocab/deck/basic-1", "#/vocab/sweep", "#/word/453", "#/practice", "#/grammar/articles-1", "#/listening", "#/listening/li-001", "#/culture", "#/culture/quiz",
                  "#/culture/deck/notorious/no-fuck-up", "#/speaking", "#/speaking/talk", "#/writing", "#/tests", "#/settings"]:
        t.go(page, hash_)
        if hash_ == "#/listening/li-001":
            page.locator(".sticky .primary").click()
        if hash_ == "#/vocab/sweep":
            for i in range(3):
                page.locator(".trio").nth(i).locator("button").nth(i).click()
        if hash_ == "#/culture/quiz":
            page.locator(".options .option").first.click()
        page.wait_for_timeout(150)
        page.evaluate("""k => { const met = new Set(); document.querySelectorAll('[data-try]').forEach(e => delete e.dataset.try); let n = 0;
          for (const e of document.querySelectorAll(k)) { const s = e.tagName + e.className + e.disabled + (e.closest('.block')?.className || '') + (e.closest('[id]')?.id || ''); if (met.has(s) || !e.checkVisibility() || !e.getClientRects().length || e.type === 'file') continue; met.add(s); e.dataset.try = n++; } }""", kinds)
        for i in range(page.locator("[data-try]").count()):
            el = page.locator(f'[data-try="{i}"]')
            el.evaluate("e => e.scrollIntoView({block: 'center', inline: 'center'})")
            box = el.bounding_box()
            x, y = box["x"] + min(box["width"] / 2, 60), box["y"] + min(box["height"] / 2, 30)
            for theme in ("light", "dark"):
                page.evaluate("t => { document.documentElement.dataset.theme = t; }", theme)
                rest = page.evaluate("i => { const e = document.querySelector(`[data-try=\"${i}\"]`); return e.getBoundingClientRect().top; }", str(i))
                page.mouse.move(x, y)
                for moment in ("hover", "pressed", "focus"):
                    if moment == "pressed":
                        page.mouse.down()
                    if moment == "focus":  # leave before letting go, so that nothing is clicked
                        page.mouse.move(1, 1)
                        page.mouse.up()
                        page.keyboard.press("Shift")
                        el.evaluate("e => e.focus({preventScroll: true})")
                    r = page.evaluate("async ({i, src}) => (await eval(src))({phone: false, only: document.querySelector(`[data-try=\"${i}\"]`)})", {"i": str(i), "src": f"({AUDIT})"})
                    for kind, selector, detail in r["bad"]:
                        note(kind, f"{hash_} ({moment})", theme, size, selector, detail)
                    seen["text"] += r["count"]["text"]
                    if moment == "pressed":
                        moved = page.evaluate("i => { const e = document.querySelector(`[data-try=\"${i}\"]`); return [e.matches('.btn:not(:disabled), .mic, .audio, .play, .tapchip') && e.matches(':active'), e.getBoundingClientRect().top, e.className]; }", str(i))
                        if moved[0] and moved[1] <= rest + .5:
                            note("no press", f"{hash_}", theme, size, moved[2], f"{rest} {moved[1]}")
                    if moment == "focus":
                        ring = el.evaluate("e => { const s = getComputedStyle(e); return [document.activeElement === e, e.disabled === true, s.outlineStyle, s.outlineColor, parseFloat(s.outlineWidth), s.boxShadow, e.className || e.tagName]; }")
                        if not ring[1] and not (ring[0] and ((ring[2] == "solid" and ring[4] >= 2) or "inset" in ring[5])):
                            note("no focus ring", hash_, theme, size, str(ring[6]), str(ring))
                        ink = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accent-text') + '|' + getComputedStyle(document.documentElement).getPropertyValue('--bg') + '|' + getComputedStyle(document.documentElement).getPropertyValue('--card')").split("|")
                        lum = lambda c: sum(k * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for k, v in zip((.2126, .7152, .0722), (int(c.strip()[j:j + 2], 16) / 255 for j in (1, 3, 5))))
                        for back in ink[1:]:
                            a, b = sorted((lum(ink[0]), lum(back)))
                            if (b + .05) / (a + .05) < 3:
                                note("focus ring", hash_, theme, size, "ring", f"{ink[0]} on {back}")
            page.evaluate("document.activeElement?.blur()")
    # at the rim, where a moving button could slip away from the pointer
    t.go(page, "#/settings")
    b = page.get_by_role("button", name="Use the standard model")
    b.scroll_into_view_if_needed()
    page.mouse.move(1, 1)
    page.wait_for_timeout(200)
    page.evaluate("window.__hits = 0; document.addEventListener('click', e => { if (e.target.closest('.btn')) __hits++; }, true)")
    box = b.bounding_box()
    for y in (box["y"] + .5, box["y"] + box["height"] - .5):
        page.mouse.move(box["x"] + 30, y)
        page.wait_for_timeout(150)
        tops = set()
        for _ in range(12):
            tops.add(round(b.bounding_box()["y"], 1))
            page.wait_for_timeout(25)
        if len(tops) > 1:
            note("flicker", "#/settings", "light", size, ".btn", str(tops))
        page.mouse.down()
        page.wait_for_timeout(150)
        page.mouse.up()
        page.mouse.move(1, 1)
        page.wait_for_timeout(150)
    if page.evaluate("__hits") != 2:
        note("lost press", "#/settings", "light", size, ".btn", str(page.evaluate("__hits")))
    # toasts, with and without a button, and the reset question
    page.evaluate("import('./js/core.js').then(c => c.toast('A new version is ready.', {action: 'Reload', onaction() {}, ms: 60000}))")
    page.wait_for_selector("#toast .btn")
    audit(page, "toast with a button")
    page.evaluate("import('./js/core.js').then(c => c.toast('This device has no English voice. Add one in your system’s text-to-speech settings.', {ms: 60000}))")
    audit(page, "toast")
    sk.press(page, "Reset everything")
    audit(page, "reset dialog")
    ctx.close()


def pages(browser, size):
    """Routes and empty states that no other walk measures."""
    ctx, page, _ = sk.context(browser, size, fixtures=False)
    for hash_ in ["#/today", "#/vocab/mine", "#/progress", "#/about", "#/review", "#/word/1", "#/word/none", "#/library", "#/library/my-gone", "#/speaking/shadow", "#/culture/trends", "#/culture/quiz", "#/tests/weekly", "#/tests/placement", "#/tests/result/none", "#/nowhere"]:
        t.go(page, hash_)
        audit(page, "empty")
    page.evaluate("import('./js/core.js').then(c => { for (const b of ['review', 'vocab', 'listening']) c.doneBlock(b); c.blockState('scene').secs = 1500; c.profile({start: c.addDays(c.dateKey(), -6)}); c.pageState('listening').items = {'li-001': {at: 0, max: 8, done: '2026-01-01', marks: {}}, 'li-002': {at: 2, max: 2, marks: {}}}; })")
    for hash_ in ["#/today", "#/listening", "#/progress"]:
        t.go(page, hash_)
        audit(page, "some blocks done")
    ctx.route("**/data/days/*.json", lambda r: r.fulfill(json=None))
    page.reload()
    page.wait_for_selector("#main .page > *")
    for hash_ in ["#/today", "#/vocab"]:
        t.go(page, hash_)
        audit(page, "no plan")
    ctx.close()


def lookup(browser, size):
    """The word sheet: from the decks, from the online dictionary, and not found."""
    ctx, page, _ = md.context(browser, size)
    md.open_at(page, "#/reading/rd-001")
    for word, wait in (("amiably", "Open the full card"), ("zephyr", "Add to my words")):
        page.evaluate("w => import('./js/core.js').then(c => c.showWord(w))", word)
        page.wait_for_selector(f"dialog >> text={wait}")
        audit(page, f"lookup {word}")
        page.keyboard.press("Escape")
    ctx.close()


def theme(browser):
    """Light on a dark device, for new learners and for the old 'auto'; later choices are kept."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark", reduced_motion="reduce", service_workers="block")
    t.outside(ctx)
    page = ctx.new_page()
    now = lambda: page.evaluate("[document.documentElement.dataset.theme, document.querySelector('meta[name=theme-color]').content, getComputedStyle(document.documentElement).getPropertyValue('--bg').trim()]")

    def expect(what, want):
        got = now()
        if got[0] != want or got[1] != got[2]:
            note("theme", what, want, "phone", "html", str(got))
    page.goto(BASE)
    page.wait_for_selector(".blocks")
    expect("new learner", "light")
    page.evaluate("localStorage.setItem('f180', JSON.stringify({v: 1, settings: {theme: 'auto', u: 5}, srs: {}, log: {}, slips: []}))")
    page.goto("about:blank")
    page.goto(BASE + "#/settings")
    page.wait_for_selector("text=Appearance")
    expect("saved auto from before", "light")
    for choice, want in (("dark", "dark"), ("auto", "dark"), ("light", "light"), ("auto", "dark")):
        page.get_by_label("Theme").select_option(choice)
        page.wait_for_timeout(700)
        page.reload()
        page.wait_for_selector("text=Appearance")
        expect(f"chosen {choice}, after a reload", want)
    # an old export must not bring the old default back over a new choice
    page.get_by_label("Theme").select_option("light")
    page.evaluate("import('./js/core.js').then(c => c.importState(JSON.stringify({app: 'fluent180', state: {srs: {}, log: {}, slips: [], profile: {}, day: {}, settings: {theme: 'auto', u: Date.now() + 9e6}}})))")
    expect("old export with auto", "light")
    b = page.locator(".btn").first
    b.hover()
    if b.evaluate("e => getComputedStyle(e).transform + getComputedStyle(e).transitionDuration") not in ("none0s", "none1e-05s"):
        note("reduced motion", "#/settings", "light", "phone", ".btn", b.evaluate("e => getComputedStyle(e).transform + getComputedStyle(e).transitionDuration"))
    ctx.close()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    t.SHOTS.mkdir(parents=True, exist_ok=True)
    for m in (t, md, sk, cu):
        m.BASE, m.layout, m.shot = BASE, audit, shot
    walks = {"pages": pages, "controls": controls, "lookup": lookup, "every page": t.every_page, "listening": md.listening, "ears": md.ears, "scenes": md.scenes, "reading": md.reading, "library": md.library, "soon": md.soon,
             "grammar": sk.grammar, "pron": sk.pron, "social": sk.social_no_key, "chat": sk.social_key, "shadow": sk.shadow, "missing": sk.missing,
             "writing": lambda b, s: sk.writing(b, s, False), "writing key": lambda b, s: sk.writing(b, s, True), "talk": lambda b, s: sk.talk(b, s, False), "talk key": lambda b, s: sk.talk(b, s, True),
             "culture": cu.cards_and_scene, "gate": cu.gate, "slang": cu.slang, "trends": cu.trends, "weekly": cu.weekly, "level": cu.level, "placement": cu.placement}
    steps = [("theme", theme)] + [(f"{n} {s}", lambda b, fn=fn, s=s: fn(b, s)) for n, fn in walks.items() for s in t.SIZES] + [("review", t.review_round), ("sweep", t.sweep)]
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(t.PORT), "--directory", str(t.ROOT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    broken = 0
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE, timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", f"--use-file-for-fake-audio-capture={t.MIC}"])
            for name, fn in steps:
                if sys.argv[1:] and not any(name.startswith(o) for o in sys.argv[1:]):
                    continue
                print("-", name, flush=True)
                try:
                    fn(browser)
                except Exception as e:
                    broken += 1
                    print(f"FAIL walk {name} did not finish: {str(e)[:700]}", flush=True)
                    for c in browser.contexts:
                        c.close()
            browser.close()
    finally:
        server.terminate()
        server.wait()
    for f in t.failed:
        print("WALK", f)
    (t.SHOTS / "contrast.json").write_text(json.dumps([[*k, *v] for k, v in found.items()], ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{seen['text']} text nodes, {seen['icon']} icons and {seen['control']} controls on {seen['screens']} screens: {len(found)} failures, {broken} walks broken, {len(t.failed)} failed walk checks, {len(t.errors)} console errors")
    return 1 if found or broken or t.failed or t.errors else 0


if __name__ == "__main__":
    sys.exit(main())
