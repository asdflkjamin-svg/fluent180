# Brief: review the generated pictures of daily-life decks

Do all of this work yourself: do NOT spawn subagents. Do NOT run any image generation and do not use the GPU (another job is using it). Do not edit anything under data/ or img/.

Project: D:\e ap\fluent180. Each word meaning ("sense") in data/words/life-<slug>.json may have a `photo` idea and a picture at the matching path in the entry's `imgs` list (img/w/<id>_<k>.jpg). The pictures were generated locally by SDXL-Turbo from `'photograph, %s, natural light, realistic, sharp focus, 35mm' % photo` and many are wrong: the object is missing or is a different object, the scene shows the opposite (a "flat tyre" that is not flat), text or lettering is garbled, hands or faces are deformed, or the scene is unsafe or misleading (people walking on railway tracks for "platform"). A learner uses the picture to remember the meaning, so a wrong picture is worse than none.

You are given a list of deck slugs. For each deck:
1. Build contact sheets with Pillow (use "D:\e ap\fluent-speak\.venv\Scripts\python.exe"): 12 pictures per sheet (4 x 3, each 320x240), each labelled underneath with a short number, and print a legend mapping number -> picture path, headword, gloss and photo idea. Save sheets in your scratch folder build/pic_review/sheets_<your tag>/ (not committed). Skip senses whose picture file does not exist yet and list them as "missing".
2. Look at every sheet with the Read tool and judge each picture against its headword and gloss:
   - "keep": clearly shows the meaning; small flaws are fine.
   - "redo": wrong, misleading, garbled text, deformed, or too vague to teach the meaning. Write a better `prompt`: 10-22 words, one clear subject, concrete and simple, close-up or medium shot, plain setting, naming the visible features that make the object recognisable; avoid anything needing readable text, logos, screens with writing, or many hands; for actions show one person mid-action; for adjectives show the quality unmistakably (e.g. "a car wheel with a completely flat deflated tyre resting on the road, close-up, side view").
   - "drop": the meaning cannot be shown reliably in a generated photo (documents whose meaning is their text, abstract ideas). The word will then have no picture.
   Be strict: when in doubt between keep and redo, choose redo.
3. Write build/pic_review/<slug>.json ONLY ONCE per deck when it is fully reviewed: {"<img path>": {"v": "keep"} | {"v": "redo", "prompt": "..."} | {"v": "drop"}} for every existing picture of that deck, plus "missing": [paths].

Report under 80 words: decks reviewed, counts of keep / redo / drop / missing, and the commonest kinds of failure.
