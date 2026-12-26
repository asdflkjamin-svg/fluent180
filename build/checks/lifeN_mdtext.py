S=[("English Vocabulary in Use Elementary, 3rd ed. (contents)","https://assets.cambridge.org/97813166/31539/frontmatter/9781316631539_frontmatter.pdf"),
("English Vocabulary in Use Pre-intermediate and Intermediate, 4th ed. (contents)","https://assets.cambridge.org/97813166/31713/frontmatter/9781316631713_frontmatter.pdf"),
("English Vocabulary in Use Upper-intermediate, 4th ed. (contents)","https://assets.cambridge.org/97813166/31751/frontmatter/9781316631751_frontmatter.pdf"),
("English Vocabulary in Use Advanced, 3rd ed. (contents)","https://assets.cambridge.org/97813166/30068/frontmatter/9781316630068_frontmatter.pdf"),
("Cambridge B1 Preliminary vocabulary list (topic appendix, partly read)","https://www.cambridgeenglish.org/Images/506887-b1-preliminary-vocabulary-list.pdf"),
("Council of Europe Threshold 1990, specific notions: the 14 themes","https://www.cambridge.org/core/books/threshold-1990/specific-notions/65A192D134F9E24DC236BE2A06D2ED18"),
("British Council LearnEnglish vocabulary A1-A2","https://learnenglish.britishcouncil.org/free-resources/vocabulary/a1-a2"),
("British Council LearnEnglish vocabulary B1-B2","https://learnenglish.britishcouncil.org/free-resources/vocabulary/b1-b2"),
("Oxford Picture Dictionary, 3rd ed. (retailer page: 5 of the 12 units named)","https://eltbooks.com/p/oxford-picture-dictionary-3rd-edition?lang=en"),
("Vocabulary.cl topic lists","https://www.vocabulary.cl/Lists.htm"),
("LearnEnglishFeelGood vocabulary by topic","https://www.learnenglishfeelgood.com/vocabulary/vocabulary-by-topic.html"),
("LanGeek topic-related vocabulary","https://langeek.co/en/vocab/topic-related"),
("Randall's ESL Cyber Listening Lab vocabulary lessons","https://www.esl-lab.com/vocabulary-lessons/"),
("LearnEnglish.de vocabulary","https://www.learnenglish.de/vocabpage.html"),
("7ESL vocabulary","https://7esl.com/vocabulary/"),
("Games4ESL vocabulary by theme","https://games4esl.com/vocabulary/"),
("English at Home vocabulary (section titles)","https://english-at-home.com/vocabulary/"),
("Wikivoyage phrasebook template (section list)","https://en.wikivoyage.org/wiki/Wikivoyage:Phrasebook_article_template"),
("Wikipedia: Life in the United Kingdom test (handbook chapters)","https://en.wikipedia.org/wiki/Life_in_the_United_Kingdom_test"),
("Wiktionary: English topic categories","https://en.wiktionary.org/wiki/Category:en:All_topics")]
N=json.loads((R/"build/life_topics_N.json").read_text(encoding="utf-8"))
o=["# Daily-life vocabulary: coverage audit","",
"Checked on 2026-12-26 against the 156 topics of `life_topics.json` (batches A-M). The sources were used only as lists of topics; no word list, definition or sentence was copied. The missing words below were suggested by the writer of this audit and checked by script.","",
"## Sources consulted",""]+[f"{i}. {a}: {u}" for i,(a,u) in enumerate(S,1)]+["",
"**Could not be read, so not used:** Oxford 3000/5000 topic pages and the Oxford Phrase List (403), Powell's contents page for the Oxford Picture Dictionary (403), EnglishClub and Enchanted Learning (403), BBC Learning English (blocked), a University of Hull document on ESOL Skills for Life topics (403), the DK Vocabulary Builder page (404). Searches found no contents list for Oxford Word Skills or an ESOL Skills for Life topic list. 4000 Essential English Words (one page tried, 404) and the English Vocabulary Profile topics were not covered.","",
"## Topics we lacked","",
"The 156 topics cover places, things and activities well. The clearest gap is functional and concept vocabulary, which the four English Vocabulary in Use books and LanGeek treat as topics of their own: requests and permission, complaining, praising, likes and preferences, speaking verbs, success and failure, notices, comparing.","",
"### Written now as batch N",""]+[f"- `{s}`: {t}" for s,t in N]+["",
"### Proposed batch O (for another writer)","","The sample headwords were checked: none is a headword in an existing life deck.",""]
for s,t,w in O: o.append(f"- `{s}`: {t}. Samples: "+", ".join(w.split("|")))
o+=["","As the JSON for the topic map:","","```json",json.dumps([[s,t] for s,t,_ in O],ensure_ascii=False),"```","",
"### Smaller gaps, not proposed as decks","",
"Linking words (cause, contrast, condition), prefixes and suffixes, proverbs and similes, collective nouns, and phrasal verbs with get/take/put. These are language points and may already belong to the grammar, phrasal or idiom decks; that was not checked.","",
"## Missing words in existing decks","",
"A word is listed when it is neither a headword nor a synonym in any life deck, including L, M and N (exact match). It may still exist in the course decks (`basic-*` and others), which were not checked.","",
"**Main pattern:** many missing words are A1 basics (apple, bed, door, mother, rain, red). For a learner at about IELTS 6.5 leaving them out may be deliberate. If the decks should stand alone, one or two \"first words\" decks would be better than adding them to every deck. The B1-B2 words in the lists (level crossing, hazard lights, smart meter, dressing gown, best man) are the more useful additions.",""]
for b,s,t in order:
    w=g[s]; o.append(f"- **{s}** ({b}): "+(", ".join(w) if w else "nothing notable found"))
(R/"build/life_gaps.md").write_text("\n".join(o)+"\n",encoding="utf-8"); print("written",len(o),len(order))
