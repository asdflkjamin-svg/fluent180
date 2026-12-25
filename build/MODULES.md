# Adding a page or module

Rules: SPEC section 1. Only touch your own files. Text goes through `h()`; never `innerHTML`.

## Register a page
All routes in the spec are already in `js/pages/index.js` (`PAGES`). You only create `js/pages/<route>.js`;
until it exists the app shows "coming soon". A new route needs one line there (`file:` when the name differs).

```js
import { h, track, onLeave } from '../core.js';
import * as data from '../data.js';
export default { route: 'grammar', title: 'Grammar',
  async render(root, params, route) {          // '#/grammar/articles-1' -> params = ['articles-1']
    track('grammar'); root.append(h('h1', null, 'Grammar'));
    return () => {};                            // optional clean-up when the learner leaves
  } };
```
Today links to: `#/grammar/<unit>`, `#/listening/<id>`, `#/scenes/<id>`, `#/culture/<id>`, `#/reading/<id>`, `#/writing/<id>`,
`#/speaking/pron/<id>`, `#/speaking/social/<id>`, `#/speaking/talk`, `#/tests/weekly`, `#/tests/level`. Handle these and the bare route.

## js/core.js
- DOM: `h(tag, attrs, ...children)`, `svg(...)`, `fill(el, ...children)`, `icon(name, size)`, `btn(label, onclick, {kind: 'primary'|'ghost'|'quiet'|'danger', icon, small})`,
  `chip(text, kind)`, `urdu(text)`, `paras(text)` (long prose as short paragraphs), `bar(ratio, label)`, `emptyCard(title, text, ...more)`, `toast(msg, {action, onaction, ms})`, `sheet(title, ...children)` → `{el, body, close}`
- Router: `go('#/x')`, `route()` redraws, `onLeave(fn)`
- State: `S` (live, shape in SPEC 3.1), `save()`, `setting({..})`, `profile({..})`. Your own data: `const st = pageState('listening'); st.x = 1; savePage('listening')` (exported and synced; keep it small, large files go in IndexedDB)
- Day: `dayNumber()`, `await todayPlan()`, `await todayBlock('grammar')`, `blockState(id)`, `doneBlock(id)` (+20 XP), `dateKey()`, `addDays(key, n)`, `duration(secs)`
- Time: `track(skill, block?)` once in render; skills in `SKILLS`. Block defaults to the matching one; scenes: `track('listening', 'scene')`.
  Counting stops 90 s after the last input. `<audio>` and TTS count as activity; for a YouTube iframe call `touch()` while it plays.
- XP: `addXp(n)`: about 2 for something new, 3 for a right answer, 5 for a sentence or longer task.
- SRS: `srs.see(key)` first meeting (due tomorrow), `srs.answer(key, good, {spoken})`, `srs.spoke(key)`, `srs.get(key)`, `srs.state(key)`, `srs.due()`.
  Keys: `g:<unit>`, `p:<pron id>`, `c:<culture id>`, words via `wordKey(id)`. Review shows all of these from the data files, so just call `srs.see()`.
- Slips: `addSlip({kind, wrong, right, why, rule})`; give a whole clause, not one word. `judge()` already saves its own.
- Tests: push `{id, t: Date.now(), kind: 'weekly'|'level', day, ratio: 0..1, ...details}` to `S.tests`, then `save()`; Progress lists them.
- Speech out: `await say(text, {accent, rate})` → `{accent, exact, finished}`, `stopSpeech()`, `audioBtn(text, {accent, rate, label})`, `accentChip({value, onchange})` (no options = learner's accent), `ACCENTS`, `accentName(code)`
- Speech in: `answerBox({onAnswer(text, {spoken}), button, placeholder, rows, lang, auto, long, typed})` is the default: mic and typing together, never a dead end; it has `.clear()` and `.field`.
  Lower level: `micBtn({lang, onResult, onPartial, onError, long, label})`, `await listen({lang, onPartial, long})` → `{text, error}`, `canListen()`
- Recording: `recordBox({onDone({blob, url, secs}), label})` or `recorder()` → `{supported, start(), stop()}`. Do not record and `listen()` at the same time: phones allow only one.
- Compare: `score(said, target)` → `{ratio, missed, extra, words}`, `scoreView(result)`, `isMatch(said, answers)`, `normalise(text)`
- `question({q, options, answer, answers, why, onDone(good, given, {spoken}), lang})`: choice when `options` is given, else voice/typing. `onDone` runs once.
- Words: `tappable(text)` makes every word tap-to-explain, `showWord(word)`, `lookup(word)`, `addMine({word, ipa, senses: [{pos, def, ur, ex}]})`

## js/data.js
`index() day(n) grammar() pron() listening() scenes() readings() writing() culture() social() core3000() deck(id)` (lists are `[]` when missing),
`find(grammar, id)`, `word(id)`, `words(ids)`, `wordIndex()`, `findLocal(word)`, `load(path)` (null when missing). Cached in memory: do not change what they return.

18+ switch: `deck`, `word(s)`, `wordIndex`, `findLocal` and `srs.due()` leave out vulgar and offensive items while `S.settings.adult` is off. `isAdult(id)`, `hidden(id)`; the ids come from `adult` in `index.json` (made by make_days.py). Raw `load('data/words/…')` is not filtered.

## js/ai.js
- `hasKey()`, `await gemini(promptOrTurns, {json, system, maxTokens, think, timeout})` (thinking counts towards maxTokens, so keep it large; `think: 'low'` for quick answers); turns = `[{role: 'user'|'model', text}]`. Throws `AIError`; its `.message` can be shown as it is.
- `await judge(text, {task, use, kind, spoken})` never throws → `{source: 'gemini'|'languagetool'|'none', ok, corrected, errors, natural, level, praise, note}`. Works without a key and saves slips.
- `feedback(result, {model, checklist})` shows it, `languagetool(text)`, `applyMatches(text, matches)`, `usesWord(text, word, forms)`. One call per press.

From `js/pages/vocab.js`: `wordCard(w)` (full card, includes safety chips, status, origin, recognise-only) and `ownSentence(w)`.

## CSS (app.css)
`.card` (`.link`, `.empty`), `.grid`, `.stack`, `.row` (`.spread`), `.btn` (`.primary .ghost .quiet .danger .small .wide`), `.chip` (`.good .bad .warn .literal .figurative .accent-chip`),
`.callout` (`.warn`), `.seg` > links with `.on` (tabs), `.field`, `.bar`, `.mic`, `.audio`, `.accent`, `.question .options .option`, `.feedback .fix`, `.checks`, `.words` (list), `.stats .stat`, `.sticky` (bottom action bar),
`.ex` (text + play button), `.tapchip`, `.sheet`, `.muted .note .big .q .good .bad`, `.ur`. Colours only through the variables in `:root` (dark mode follows). Page-only styles: put them in `style` attributes or ask for a class in your report.

## Content and days
`python build/validate.py data/<file>.json`, then `python build/make_days.py` (rebuilds days, `index.json`, `word-index.json`; run it after any change to pools or decks). `core3000.json`: list of `"word"` or `{"w", "pos"?, "meaning"?, "ur"?, "level"?}`.

## Tests
Copy the pattern of `build/tests/core_test.py` into `build/tests/<module>_test.py`; `python build/tests/core_test.py [step names]` runs only some steps. Reuse with
`from core_test import watch, outside, go, layout, shot, state, put_state, check, FAKE_STT, SIZES, BASE`. Use your own port (set `core_test.PORT` and `BASE`) when agents test at the same time.
Test 390×844 and 1366×768, zero console errors. The service worker serves the old file once after an edit: use a new browser context, or reload twice.
