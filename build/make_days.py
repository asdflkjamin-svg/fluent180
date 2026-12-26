"""Build data/days/NNN.json, data/index.json and data/word-index.json (SPEC 4.10).

    python build/make_days.py

Deterministic: the same pools always give the same plan. A missing pool leaves
its block without items. When a pool is shorter than the course it starts again
from the top and the block gets "again": true, so all 180 days stay useful.
Items that carry a `day` field are always placed on that day.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DAYS = 180
WORDS_PER_DAY = 20
EXPR_PER_POOL = 3
ACCENTS = ["en-GB", "en-US", "en-AU", "en-IN", "en-IE", "en-scotland", "en-CA", "en-ZA", "en-NZ"]
EXPR_DECKS = {"phrasal": "Phrasal verbs", "idioms": "Idioms", "slang": "Slang", "abbr": "Texting abbreviations",
              "slang-old": "Slang and internet English"}
SPECIAL_TITLES = {**EXPR_DECKS, "notorious": "Notorious words (18+)", "looked-up": "Extra words", "ielts": "IELTS words"}
LIFE_PER_DAY = 12
LIFE = [t for row in zip(*json.loads((ROOT / "build" / "life_topics.json").read_text(encoding="utf-8")).values()) for t in row]
LIFE_TITLES = {"life-" + slug: title for slug, title in LIFE}  # topic order mixes travel, food, home, work, people and the world
THEMES = ["Meeting people", "Home and family", "Daily routines", "Food and eating out", "Travel and getting around",
          "Work and careers", "Study and exams", "Health and the body", "Money and shopping", "Feelings and moods",
          "Friendship", "Technology", "The news", "Nature and weather", "Films and series", "Music", "Books and stories",
          "Cities and places", "Science and discovery", "Rules and law", "History", "Opinions and arguments", "Humour",
          "Culture and identity", "Plans and ambitions", "Looking back, looking ahead"]
TALKS = ["Introduce yourself as if to a new colleague", "Describe the street you grew up on", "A skill you want to learn, and why",
         "The best meal you have had this year", "A journey that went wrong", "Someone who changed how you think",
         "What makes a good teacher", "A habit you would like to break", "Your perfect day off", "A film everyone should see once",
         "Is it better to live in a city or a village?", "Something you bought and regretted", "A time you had to apologise",
         "How your home town has changed", "What you would do with an extra hour every day", "A family tradition",
         "Should school start later in the morning?", "Explain a sport to someone who has never seen it",
         "The most useful app on your phone", "A decision you are proud of", "What respect means in your culture",
         "A piece of advice you ignored", "Describe a photo you love", "Is social media good for friendship?",
         "Teach us how to cook something simple", "A time you were lost", "What you miss about being a child",
         "How to stay calm under pressure", "A place you would never go back to", "Do exams measure ability?",
         "Tell a funny story about a misunderstanding", "The job you wanted when you were ten", "What makes a good neighbour",
         "A book or story that stayed with you", "Should public transport be free?", "Describe a noise you hate and one you love",
         "How you prepare for something important", "A stranger who was kind to you", "The best present you ever gave",
         "Why people love cricket or football", "A rule you think is silly", "What success looks like to you",
         "Explain a festival to a foreign friend", "Something you changed your mind about", "How technology changed your family",
         "Is it ever right to lie?", "Describe a building you admire", "A time you had to be patient",
         "The hardest thing about learning English", "What you would tell your younger self",
         "Persuade us to visit your country", "A problem in your city and how to fix it", "Working alone or in a team?",
         "A smell or taste that brings back a memory", "Someone famous you would like to have dinner with",
         "What makes people laugh in your culture", "A risk that was worth it", "Will people still read books in fifty years?",
         "Describe your ideal home", "What you have learnt so far on this course"]


def read(name):
    path = DATA / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


class Pool:
    """Hands out ids in file order; pinned items come out on their own day."""

    def __init__(self, items):
        self.order = [i["id"] for i in items if not i.get("day")]
        self.pinned = {}
        for i in items:
            if i.get("day"):
                self.pinned.setdefault(int(i["day"]), []).append(i["id"])
        self.items = {i["id"]: i for i in items}
        self.cycle = [i["id"] for i in items]
        self.queue = list(self.order)
        self.seen = set()
        self.again = False

    def __bool__(self):
        return bool(self.cycle)

    def take(self, day, count, prefer=None):
        self.again = False
        out = list(self.pinned.get(day, []))[:max(count, len(self.pinned.get(day, [])))]
        while len(out) < count and self.cycle:
            if not self.queue:
                self.queue = list(self.cycle)
            options = [i for i in self.queue if i not in out]
            if not options:
                if len(self.queue) == len(self.cycle) or len(set(out)) >= len(self.cycle):
                    break
                self.queue = list(self.cycle)
                continue
            pick = next((i for i in options if prefer and prefer(self.items[i])), options[0])
            self.queue.remove(pick)
            out.append(pick)
        self.again = bool(out) and all(i in self.seen for i in out)
        self.seen.update(out)
        return out


def load_decks():
    decks = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (DATA / "words").glob("*.json")}

    def key(name):
        head, _, num = name.rpartition("-")
        order = ["basic", "common", "advanced"]
        if head in order and num.isdigit():
            return (order.index(head), int(num), name)
        if name in LIFE_TITLES:
            return (10, list(LIFE_TITLES).index(name), name)
        return (9, list(SPECIAL_TITLES).index(name) if name in SPECIAL_TITLES else 99, name)
    return {name: decks[name] for name in sorted(decks, key=key)}


def vocab_days(decks):
    """Yield (words, expr, again, life) for each day, sliding from basic towards advanced."""
    life = Pool([w for n in LIFE_TITLES for w in decks.get(n, [])])  # daily-life words, a topic at a time
    groups = {g: Pool([w for n, ws in decks.items() if n.startswith(g + "-") for w in ws]) for g in ("basic", "common", "advanced")}
    looked = Pool(decks.get("looked-up", []))
    both = Pool(decks.get("phrasal", []) + decks.get("idioms", [])) if not (decks.get("phrasal") and decks.get("idioms")) else None
    phrasal, idioms = Pool(decks.get("phrasal", [])), Pool(decks.get("idioms", []))
    slang = Pool(decks.get("slang", []) + decks.get("slang-old", []))
    abbr = Pool(decks.get("abbr", []))
    ielts = Pool(decks.get("ielts", []))  # spread evenly over the whole course: three or four a day
    total = sum(len(p.cycle) for p in groups.values())
    if not total:
        return
    span = max(1, total // WORDS_PER_DAY)
    first_pass = sum(len(p.queue) for p in groups.values())
    handed = 0
    for day in range(1, DAYS + 1):
        t = min(1, (((day - 1) % span) / span))
        want = {"basic": round(11 - 8 * t), "advanced": round(2 + 11 * t)}
        want["common"] = WORDS_PER_DAY - sum(want.values())
        words = looked.take(day, min(2, len(looked.queue))) if day <= 6 and looked and looked.queue else []
        want["basic"] = max(0, want["basic"] - len(words))
        size = len(ielts.cycle)
        exam = ielts.take(day, size * day // DAYS - size * (day - 1) // DAYS) if size else []
        for k in range(len(exam)):  # they take the place of course words, evenly from the three groups
            name = max(want, key=lambda g: (want[g], g))
            want[name] -= 1
        words = words + exam
        picks = []
        for name in ("basic", "common", "advanced"):
            pool = groups[name]
            pinned = len(pool.pinned.get(day, []))
            fresh = len(pool.queue) if handed < first_pass else len(pool.cycle)
            picks += pool.take(day, max(pinned, min(want[name], fresh)))
        for name in ("common", "advanced", "basic"):  # a pool ran dry: fill from the others
            pool, short = groups[name], WORDS_PER_DAY - len(words) - len(picks)
            if short > 0 and pool.queue:
                picks += [i for i in pool.take(0, min(short, len(pool.queue))) if i not in picks]
        again = handed >= first_pass
        handed += len(picks)
        if handed >= first_pass and not any(p.queue for p in groups.values()):
            for p in groups.values():
                p.queue = list(p.cycle)
        expr = []
        if both is not None:
            expr += both.take(day, EXPR_PER_POOL)
        else:
            first, second = (phrasal, idioms) if day % 2 else (idioms, phrasal)
            expr += first.take(day, 2) + second.take(day, 1)
        if abbr and slang:
            expr += slang.take(day, 2) + abbr.take(day, 1)
        else:
            expr += (slang or abbr).take(day, EXPR_PER_POOL)
        yield words + picks, expr, again, (life.take(day, LIFE_PER_DAY) if life and (life.queue or day == 1) else [])


def main():
    decks = load_decks()
    adult = {w["id"] for name, ws in decks.items() for w in ws if name == "notorious" or w.get("register") in ("vulgar", "offensive")}
    # Vulgar and offensive items never enter a daily plan; the app shows them only behind the 18+ switch.
    planned = {name: [w for w in ws if w["id"] not in adult] for name, ws in decks.items()}
    grammar = Pool(read("grammar.json"))
    listening, scenes, culture = Pool(read("listening.json")), Pool(read("scenes.json")), Pool(read("culture.json"))
    pron, social = Pool(read("pron.json")), Pool(read("social.json"))
    readings, writing = Pool(read("readings.json")), Pool(read("writing.json"))

    for old in (DATA / "days").glob("*.json"):
        old.unlink()
    written = []
    # Titles of everything a day links to travel with the day, so Today opens without loading the big content files.
    names = {x["id"]: x.get("title") for f in ("grammar", "listening", "scenes", "culture", "pron", "social", "readings", "writing")
             for x in read(f + ".json") if x.get("title")}

    def titles(blocks):
        ids = [v for b in blocks for k in ("unit", "scene", "pron", "social", "reading", "task") if (v := b.get(k))]
        ids += [v for b in blocks for k in ("lessons", "culture") for v in b.get(k, [])]
        return {i: names[i] for i in ids if i in names}

    def block(name, mins, pool=None, **items):
        b = {"id": name, "mins": mins, **{k: v for k, v in items.items() if v}}
        if pool is not None and pool.again:
            b["again"] = True
        return b

    def one(pool, day, prefer=None):
        got = pool.take(day, 1, prefer)
        return got[0] if got else None

    if grammar:
        for n, (words, expr, again, life) in enumerate(vocab_days(planned), 1):
            accent = ACCENTS[(n - 1) % len(ACCENTS)]
            same = lambda item: item.get("accent") == accent
            test = "level" if n % 30 == 0 else "weekly" if n % 7 == 0 else None
            # A weekly test takes 40 minutes and a level test 70 (js/pages/tests.js says the same); the day stays at 480.
            level = test == "level"
            vocab = block("vocab", 40 if test else 60, words=words, expr=expr, life=life)
            if again:
                vocab["again"] = True
            blocks = [
                block("review", 40),
                vocab,
                block("grammar", 40 if test else 60, unit=one(grammar, n), pool=grammar),
                block("listening", 75 if level else 90, lessons=listening.take(n, 2, same), pool=listening),
                block("scene", 60, scene=one(scenes, n), culture=culture.take(n, 3), pool=scenes),
                block("speaking", 60 if level else 75, pron=one(pron, n), social=one(social, n), talk=TALKS[(n - 1) % len(TALKS)]),
                block("reading", 45, reading=one(readings, n), pool=readings),
                block("writing", 50, task=one(writing, n), pool=writing),
            ]
            if test:
                blocks.append({"id": "test", "kind": test, "mins": 70 if level else 40})
            week = (n - 1) // 7 + 1
            write(DATA / "days" / f"{n:03}.json",
                  {"n": n, "week": week, "theme": THEMES[(week - 1) % len(THEMES)], "accent": accent, "blocks": blocks, "titles": titles(blocks)})
            written.append(n)

    write(DATA / "word-index.json", [
        [w["id"], w["word"], name, w["senses"][0]["gloss"], w.get("level", ""), [f["form"] for f in w.get("family", [])]]
        for name, ws in decks.items() for w in ws])
    write(DATA / "index.json", {
        "days": written,
        "decks": [{"id": name, "title": LIFE_TITLES.get(name) or SPECIAL_TITLES.get(name, name.replace("-", " ").capitalize()), "count": len(ws),
                   "group": "life" if name in LIFE_TITLES else "course" if name.split("-")[0] in ("basic", "common", "advanced") else "extra"}
                  for name, ws in decks.items()],
        "adult": [w["id"] for ws in decks.values() for w in ws if w["id"] in adult],
        "counts": {"words": sum(map(len, decks.values())), "grammar": len(grammar.cycle), "pron": len(pron.cycle),
                   "listening": len(listening.cycle), "scenes": len(scenes.cycle), "readings": len(readings.cycle),
                   "writing": len(writing.cycle), "culture": len(culture.cycle), "social": len(social.cycle)}})
    print(f"{len(written)} days, {len(decks)} decks, {sum(map(len, decks.values()))} words")


if __name__ == "__main__":
    main()
