# Fluent 180 — build specification

A free, static, installable web app (PWA) that takes an Urdu-speaking adult from about IELTS 6.0 (B2) to C1 in 180 days at 8 hours a day, and also makes them culturally current (slang, references, social scripts). It runs on GitHub Pages: **no server, no build step, no paid service, no Claude**. Phone first (360 px wide) and laptop.

Everything lives in this folder (the site root). Read this whole file before writing anything.

## 1. Hard rules (apply to every agent)

1. Static files only: HTML, CSS, plain ES modules (`<script type="module">`), JSON. No framework, no bundler, no npm install for the site. Third-party code only if vendored into `vendor/` with an MIT/BSD/Apache licence (allowed now: JSZip).
2. The site is public. Never put in it: personal data, API keys, copyrighted book/film/song text beyond a few short quoted lines per item (one or two sentences each, at most 8 lines per scene), third-party photos. Public-domain text (Project Gutenberg, VOA Learning English) may be included in full with a `source` credit.
3. Nothing is fetched from the network unless the learner presses something (play, check, refresh, look up). No background polling.
4. Never use `innerHTML` with data; build DOM with the `h()` helper (text is always text nodes).
5. Every explanation of a word, phrase or rule gives BOTH the literal meaning and the implied meaning (what choosing it says about the speaker, the tone, the situation), in plain English a B2 learner can read, with Urdu (`ur`, Urdu script) where the format has that field.
6. British spelling in explanations; note American differences where they matter. No real private individuals. Public figures only in neutral or factual roles.
7. Files you may touch are listed in your task. Do not edit other files; if you need a change in a shared file, say so in your report.
8. Write JSON as UTF-8 with `ensure_ascii=False`. Every content file must pass `python build/validate.py <file>` if a checker for its kind exists; otherwise write a small checker next to it in `build/checks/` and run it.
9. External media must be verified to exist at the time of writing: a YouTube id must return HTTP 200 from `https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=<id>&format=json` (401/404 = reject); an audio URL must answer a HEAD or ranged GET with an audio content type. Prefer official channels and stable sources.
10. Report honestly: what you made (exact counts), what you verified and how, what you could not verify.

## 2. File layout

```
index.html  app.css  manifest.webmanifest  sw.js  icon-192.png  icon-512.png
js/core.js        store, router, h(), tts, stt, recorder, timer, srs, xp, lookup
js/ai.js          gemini(), languagetool(), judge helpers, graceful no-key fallbacks
js/data.js        lazy JSON loaders with in-memory cache
js/pages/<name>.js  one file per page/module, each `export default {route, title, render}`
data/index.json   counts and list of available days (built by build/make_days.py)
data/days/001.json ...   one plan per day (built by make_days.py from the pools)
data/words/<deck>.json   word decks (schema 4.1)
data/grammar.json  data/pron.json  data/listening.json  data/scenes.json
data/readings.json  data/writing.json  data/culture.json  data/social.json
data/core3000.json  (common-word sweep list)
img/w/<id>_<sense>.jpg   pictures for word meanings (already being generated; do not create)
vendor/           vendored libraries
build/            SPEC.md, make_days.py, validate.py, checks/, tests/ (not used at runtime)
```

## 3. The app

### 3.1 Core (`js/core.js`)
- `h(tag, attrs, ...children)` DOM helper; `route(hash)` hash router (`#/today`, `#/vocab`, `#/word/453`, `#/grammar/articles-1`, ...); bottom tab bar on phones, left rail on wide screens; light and dark theme; large touch targets (min 44 px).
- **Store**: one JSON state in `localStorage` key `f180` (debounced writes), with `export()`/`import()` to a file, and optional sync to a private GitHub Gist (token pasted in Settings, stored locally only; "Sync now" button; last-write-wins per item by timestamp).
- **State**: `{profile:{start, level, accents, voiceRate}, day:{n, blocks:{<block>:{done, secs}}}, srs:{<itemKey>:{box, due, seen, lapses, state}}, slips:[{t, kind, wrong, right, why}], log:{<yyyy-mm-dd>:{<skill>:secs, xp}}, tests:[...], mine:{words:[], texts:[]}, settings:{geminiKey, model, gistToken, gistId, theme}}`.
- **SRS**: boxes with intervals `[1,3,7,21,60,180,365]` days; item keys are `w:<id>` (word), `g:<unit>` (grammar), `p:<id>` (pron), `c:<id>` (culture), `x:<id>` (expression). States: new, seen, understood, spoken, owned (owned at box ≥ 4 with a spoken production).
- **Timer**: every page calls `track(skill)`; time counts only while the tab is visible and there was input in the last 90 s. Skills: `vocab, grammar, listening, speaking, pron, reading, writing, culture, review`.
- **TTS** `say(text, {accent, rate})`: `speechSynthesis`, choosing a voice whose `lang` matches the accent (`en-GB, en-US, en-AU, en-IN, en-IE, en-ZA, en-NZ, en-CA, en-scotland→en-GB fallback`), falling back to any English voice and saying which accent was really used. A small accent chip lets the learner switch accent anywhere audio plays.
- **STT** `listen({lang, onResult})`: `webkitSpeechRecognition || SpeechRecognition`; if unsupported or permission denied, show a typed-answer box instead (never a dead end). `recorder()` uses MediaRecorder for self-playback.
- `score(said, target)`: word-level alignment (LCS) → ratio, list of missed/extra words; used for shadowing and dictation.
- `lookup(word)`: first the local decks, then (on tap only) `https://api.dictionaryapi.dev/api/v2/entries/en/<word>`; "Add to my words" saves to `mine.words`.
- PWA: manifest, service worker that caches the app shell and JSON as they are used (stale-while-revalidate), works offline for already opened content.

### 3.2 AI (`js/ai.js`)
- `gemini(prompt, {json:true})` calls the Google Generative Language REST API directly from the browser with the learner's own key (Settings). The model id is a setting with a current free-tier default (the implementer must check the live docs for the right id and endpoint). Handle 429 (free-tier limit) with a clear message.
- `languagetool(text)` → `POST https://api.languagetool.org/v2/check` (`language=en-GB`), returns matches; max one call per press.
- Every AI-dependent feature has a no-key path: show the model answer, a checklist, and LanguageTool results.
- Prompts ask for JSON: `{corrected, errors:[{wrong, right, rule, why}], natural, level, praise}`; errors are saved to `slips` and come back in review.

### 3.3 Pages
- **Today** (`#/today`): the day's 8 blocks as cards with planned minutes, minutes done, a start button each; streak, XP, hours today; "Day N of 180".
- **Review**: due SRS items, mixed kinds; recall first (say or type), then reveal; slips drill.
- **Vocab**: today's words as full cards (picture, senses with Urdu, literal/figurative chips, implied, trap, family, collocations, synonyms with differences, hook, "say your own sentence" with mic → AI/LanguageTool feedback); deck browser with search and filters; common-word sweep (know / not sure / don't know, 50 at a time).
- **Grammar**: unit = rule (literal + what it implies), examples (tap to hear), Urdu-speaker trap, drills (types in 4.2), then "say two of your own" and "write two of your own".
- **Listening**: lesson flow = prepare (key words) → listen blind (audio element or YouTube embed, captions off) → gist questions → detail questions → dictation (3–6 sentences, TTS in the lesson's accent or the source audio segment) → transcript or summary → shadow lines with mic scoring → speak a 60-second summary. Accent filter and an "accent ear-training" game (same sentence in different accents, pick/compare).
- **Scenes**: film/series/book scene: context → watch without subtitles → what was said (key lines, short) → line-by-line notes (meaning, implied meaning, slang, grammar) → shadow → questions → say it your way.
- **Speaking**: pronunciation units (sound drills, minimal-pair listening test, record-and-compare, sentence drill with scoring), shadowing, role-plays and IELTS parts (AI partner: STT in, Gemini reply, TTS out; feedback at the end with corrected lines), daily 2-minute talk (record, transcript, feedback).
- **Reading**: passage with tap-to-explain on any word, glossary, questions, grammar spot, "retell aloud". **My library**: import the learner's own `.txt`, `.srt`, `.epub` (JSZip) into IndexedDB; same reader; subtitle files become listen-and-shadow line lists. Imported text never leaves the device.
- **Writing**: task → write (word count, timer) → check (LanguageTool always; Gemini band-style feedback with key) → rewrite → compare with model answer; error log.
- **Culture**: daily cards (references, memes, trends, unwritten rules), social scripts, slang decks (with safety chips: exam / work / friends / avoid), the clearly gated "notorious words" deck (18+, off by default in Settings; slurs are recognition-only: no production drills), "Refresh trends" button (4.9).
- **Tests**: weekly test (day 7, 14, ...) built from that week's items; level test every 30 days (vocab size sample, grammar, listening, timed writing, recorded speaking); results stored.
- **Progress**: hours per skill per day/week (simple SVG bars drawn by hand, no chart library), streak calendar, words by state, grammar units done, slips by rule, test history, export.
- **Settings**: start date, accents to train, Gemini key, model, Gist sync, theme, 18+ toggle, reset.

## 4. Content formats

All ids are stable lowercase strings (words keep their numeric ids). Every item may carry `day` (1–180) if it is pinned to a day; otherwise `make_days.py` assigns it.

### 4.1 Word / expression (decks in `data/words/`)
```json
{"id": 453, "word": "amiable", "ipa": "/ˈeɪ.mi.ə.bəl/", "say": "AY-mee-uh-bul", "level": "C1",
 "register": "neutral|formal|informal|slang|vulgar|offensive|literary|technical", "tone": "positive|negative|neutral|mixed",
 "senses": [{"pos": "adjective", "kind": "literal|figurative", "gloss": "short gloss", "def": "plain definition",
             "ur": "اردو", "ex": "Example sentence.", "photo": "optional picture idea"}],
 "implied": "what using it says/suggests; who says it; when it sounds wrong",
 "family": [{"form": "amiably", "pos": "adverb", "ex": "..."}], "colls": ["..."], "pattern": "grammar frame",
 "trap": "mistake learners make", "hook": "memory hook", "ask": "question to answer aloud",
 "syn": [{"w": "affable", "diff": "how it differs"}], "opp": ["..."], "link": "one sentence using every sense",
 "imgs": ["img/w/453_0.jpg", null]}
```
Decks: `basic-1.json … advanced-9.json` (converted from the existing 1,293 words), `phrasal.json`, `idioms.json`, `slang.json`, `abbr.json` (texting/internet abbreviations), `notorious.json`, `mine` (local only). New decks use string ids with a prefix (`ph-`, `id-`, `sl-`, `ab-`, `no-`). Every sense of a multi-sense or multi-part-of-speech item gets its own example. Extra fields for slang/abbr/notorious: `"safe": {"exam": false, "work": false, "friends": true}`, `"status": "current|fading|dated"`, `"who": "who says it, where"`, `"origin": "where it came from"`, `"strength": 1-5` (notorious only), `"instead": "safe alternative"` (notorious only), `"recognise_only": true` (slurs).

### 4.2 Grammar unit (`data/grammar.json`, a list)
```json
{"id": "articles-1", "group": "Nouns and articles", "level": "B1|B2|C1", "title": "...",
 "rule": ["literal rule sentences"], "implies": ["what the choice signals: e.g. 'the' tells the listener you think they know which one"],
 "examples": ["..."], "trap": "Urdu-speaker trap with wrong → right", "ur": "one-paragraph Urdu explanation",
 "drills": [{"type": "fix|gap|transform|choose|say", "prompt": "...", "answers": ["accepted", "..."], "options": ["only for choose"], "why": "one line"}]}
```
At least 10 drills a unit, at least 3 types.

### 4.3 Pronunciation unit (`data/pron.json`)
```json
{"id": "v-w", "title": "/v/ and /w/", "kind": "sound|stress|intonation|connected", "ipa": ["v","w"],
 "how": "mouth and breath instructions", "trap": "why Urdu speakers confuse it", "words": ["very","wary"],
 "pairs": [["vest","west"]], "sentences": ["..."], "twister": "...", "implies": "what the mistake/stress/tune communicates to a listener"}
```

### 4.4 Listening lesson (`data/listening.json`)
```json
{"id": "li-001", "title": "...", "accent": "en-GB|en-US|en-AU|en-IN|en-IE|en-scotland|en-ZA|en-NZ|en-CA|mixed", "level": "B2",
 "kind": "podcast|talk|news|audiobook|interview|comedy|vlog", "mins": 6,
 "media": {"type": "audio|youtube", "url": "https://...mp3", "yt": "VIDEOID", "start": 0, "end": 0},
 "source": {"name": "VOA Learning English", "page": "https://...", "licence": "public domain|link only"},
 "prepare": [{"w": "phrase", "meaning": "...", "ur": "..."}],
 "gist": [{"q": "...", "options": ["a","b","c"], "answer": 0}], "detail": [{"q": "...", "answers": ["accepted"]}],
 "dictation": ["sentence from or about the piece"], "shadow": ["line"],
 "transcript": "full text ONLY if public domain, else omit", "summary": "our own 80–120 word summary",
 "accent_notes": ["what to listen for in this accent"], "speak": "60-second speaking task"}
```

### 4.5 Scene (`data/scenes.json`)
```json
{"id": "sc-001", "work": "The Lord of the Rings: The Fellowship of the Ring", "kind": "film|series|book|sitcom|standup|speech",
 "title": "...", "accent": "en-GB", "media": {"type": "youtube", "yt": "VIDEOID", "start": 0, "end": 0, "channel": "official channel name"},
 "context": "who, where, what just happened (ours)", "lines": [{"who": "...", "line": "short quoted line", "means": "literal", "implies": "what is really being said", "note": "vocab/grammar/slang"}],
 "vocab": [{"w": "...", "meaning": "...", "ur": "..."}], "grammar": "one pattern worth copying, with a second example",
 "culture": "why people quote or reference this", "questions": ["..."], "say": "speaking task"}
```
For book scenes without a clip, `media` is `{"type": "none"}` and the lesson is read-and-discuss.

### 4.6 Reading (`data/readings.json`)
```json
{"id": "rd-001", "title": "...", "author": "...", "work": "...", "level": "B2", "words": 520,
 "source": {"name": "Project Gutenberg", "page": "https://www.gutenberg.org/ebooks/1661", "licence": "public domain"},
 "text": "passage", "glossary": [{"w": "...", "meaning": "...", "ur": "..."}],
 "questions": [{"q": "...", "answers": ["..."]}], "grammar": "pattern spot", "retell": "task"}
```
For copyrighted works (`"licence": "about"`), `text` is OUR OWN 300–500 word piece about the book/chapter (plot, characters, famous lines up to 3 short quotes, vocabulary it is known for).

### 4.7 Writing task (`data/writing.json`)
`{"id": "wr-001", "kind": "message|email|ielts-1-academic|ielts-1-general|ielts-2|story|summary|post", "title": "...", "prompt": "...", "mins": 20, "min_words": 150, "plan": ["steps"], "phrases": ["useful language"], "model": "model answer", "checklist": ["..."], "traps": ["common errors"]}`

### 4.8 Culture card (`data/culture.json`) and social scripts (`data/social.json`)
Culture: `{"id": "cu-001", "kind": "reference|meme|trend|rule|humour|texting|topic", "title": "...", "what": "...", "origin": "...", "lines": ["phrases people actually say"], "use": "when and how people bring it up", "react": "how to respond naturally if you don't know it or when someone says it", "status": "current|fading|classic|dated", "region": "global|US|UK|...", "safe": {"work": true, "friends": true}, "ur": "..."}`
Social: the existing scenario shape `{"id", "kind": "roleplay|ielts-1|ielts-2|ielts-3|smalltalk|groupchat", "group", "title", "level": 1–3, "scene", "role", "goal", "opening", "phrases": ["Line to say. (tone note: shown, never spoken or scored)"], "watch": "what to be careful about", "model": ["a short natural model exchange"]}`.

### 4.9 Refresh trends (runtime, button only)
On press: fetch public JSON listings (e.g. `https://www.reddit.com/r/<sub>/top.json?t=week&limit=25`) for a small fixed list of language/meme subreddits; if a fetch is blocked, say so and skip. With a Gemini key, ask the model to pick new slang/phrases from the titles and return culture cards in format 4.8 marked `"fresh": true` with the date; store locally. Without a key, list the titles with links.

### 4.10 Day plan (`data/days/NNN.json`, built)
`{"n": 1, "week": 1, "theme": "...", "accent": "en-GB", "blocks": [{"id": "review", "mins": 40}, {"id": "vocab", "mins": 60, "words": [ids...], "expr": [ids...]}, {"id": "grammar", "mins": 60, "unit": "articles-1"}, {"id": "listening", "mins": 90, "lessons": ["li-001","li-002"]}, {"id": "scene", "mins": 60, "scene": "sc-001", "culture": ["cu-001","cu-002","cu-003"]}, {"id": "speaking", "mins": 75, "pron": "v-w", "social": "rp-...", "talk": "topic"}, {"id": "reading", "mins": 45, "reading": "rd-001"}, {"id": "writing", "mins": 50, "task": "wr-001"}]}` — total 480 minutes. Day 7, 14, ... add `{"id": "test", "kind": "weekly"}`; day 30, 60, ... `"level"`.

## 5. Look and feel
Calm, modern, readable: system font stack, one accent colour (#4b3fd6), generous spacing, cards with soft borders, Urdu in "Noto Nastaliq Urdu" (`fonts/NotoNastaliqUrdu.ttf`, licence in `fonts/OFL.txt`), dark mode. No emoji as icons; simple inline SVG icons. It must be comfortable for 8 hours a day: nothing flashing, progress always visible.

## 6. Testing
`build/tests/` holds Playwright (Python) scripts run with any Python with Playwright (Playwright is installed there; use `channel='chrome'`, fake mic flags `--use-fake-ui-for-media-stream --use-fake-device-for-media-stream --use-file-for-fake-audio-capture=<a wav file>`). Serve the site with `python -m http.server 8790 --directory .` (stop it when done). Every page must be exercised at 390×844 and 1366×768 with zero console errors; screenshots go to `build/tests/shots/`.
