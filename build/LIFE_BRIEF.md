# Brief: daily-life topic decks

Do all of this work yourself: do NOT spawn subagents or parallel agents (hard limit set by the machine owner). Work topic by topic and save often.

Project: D:\e ap\fluent180, a free English-learning site for an adult Urdu speaker from Pakistan (about IELTS 6.5) who wants the everyday words native speakers use without thinking: the vocabulary of daily life. Read build/SPEC.md section 1 and format 4.1, then `word()` in build/validate.py. A finished example of exactly what you are making is data/words/life-airport.json (read 6 entries, including a phrase entry) and the builder scripts build/checks/lifeA_* that produced it: match that quality and field usage, and reuse the approach with your own scratch names (`life<BATCH>_...`).

You are given one batch letter. Its 12 topics (slug and title) are in build/life_topics.json. Other workers write other batches at the same time. For each topic produce one file data/staging/life-<slug>.json: a JSON list of 38-45 entries. Build in scratch files under build/checks/ and write each final staging file ONLY ONCE, when that topic is complete and validated. Touch no other data file.

Each topic deck contains, in a sensible learning order:
- about 30 words and fixed two-word terms that a person actually needs in that place, activity or kind of talk: the things, the people, the actions (verbs matter as much as nouns, including everyday phrasal verbs), and the adjectives used to describe them. British and American pairs where they differ: British form as headword and the American in `syn` with the difference, or two entries when both are essential.
- about 10 ready-made sentences people really say there, as entries with `pos` "phrase", covering asking, answering, complaining politely and understanding what others say to you.
Cover the topic the way a person needs it from start to finish; do not pad with rare words. For topics about kinds of talk (opinions, manners, fillers, plans), the "words" are the expressions themselves and the notes explain tone and when each one fits. It is fine if a headword also exists in the course decks: give the sense that matters in this topic. Before writing a topic, list the headwords already used in data/words/life-*.json and data/staging/life-*.json and do not repeat a headword with the same sense.

Entry format = format 4.1 as the validator applies it to a prefixed deck:
- `id`: "lf-<topic slug>-<word slug>" (lowercase, hyphens), unique; `word`; `ipa` and `say` (respelling with the stressed syllable in capitals; it must not be open to misreading) for single words and terms, optional for sentences; `level`; `register`; `tone` (allowed values are in validate.py).
- `senses`: usually one, more when the word has another everyday meaning or part of speech worth knowing; literal before figurative, each with `pos`, `kind`, `gloss`, `def` (plain words), `ur` (natural Urdu in Urdu script, the word people in Pakistan would actually use), `ex` (a natural sentence set in this situation), and `photo`: a concrete photographable scene in 8-16 words showing that meaning (no text, signs, labels, menus, screens with writing, logos or named people). Omit `photo` only for sentences and truly unpicturable items.
- `implied`: what it signals beyond the dictionary meaning: politeness level, what a native speaker understands by it, when it sounds rude or odd, cultural expectations.
- `colls` (3-6 real collocations), `pattern` (the grammar it takes), `trap` (the mistake an Urdu speaker or Pakistani-English speaker makes: wrong -> right; include Pakistani/Indian English usages that confuse people abroad where relevant), `ask` (a question to answer aloud using it), `syn` (0-3 with differences), `opp` where natural, `hook` only when there is a true, helpful memory link, `link` may be empty.
- Vulgar or offensive items do not belong in these decks.

Validate every file with `py build/validate.py` on a scratch copy placed in a scratch `words` folder with the filename life-<slug>.json. Zero problems required. Check ids are unique across your 12 files.

Report under 100 words: entries per topic, total senses and photos, validation result, anything unsure.
