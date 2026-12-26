"""Check content files against build/SPEC.md section 4.

    python build/validate.py data/grammar.json [more files]
    python build/validate.py --all

Prints one line per problem and exits with 1 when there is any.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
URDU = re.compile(r"[\u0600-\u06ff]")
ID = re.compile(r"^[a-z0-9]+(?:[-_.][a-z0-9]+)*$")
YT = re.compile(r"^[A-Za-z0-9_-]{11}$")
IPA_LEVELS = {"A1", "A2", "B1", "B2", "C1", "C2"}
REGISTERS = {"neutral", "formal", "informal", "slang", "vulgar", "offensive", "literary", "technical"}
TONES = {"positive", "negative", "neutral", "mixed"}
ACCENTS = {"en-GB", "en-US", "en-AU", "en-IN", "en-IE", "en-scotland", "en-ZA", "en-NZ", "en-CA", "mixed"}
STATUS = {"current", "fading", "classic", "dated"}
DECK_PREFIX = {"phrasal": "ph-", "idioms": "id-", "slang": "sl-", "abbr": "ab-", "notorious": "no-", "ielts": "ie-", "life": "lf-"}
BLOCKS = ["review", "vocab", "grammar", "listening", "scene", "speaking", "reading", "writing"]


class Check:
    """Collects problems. `where` is the item being checked."""

    def __init__(self):
        self.problems = []
        self.where = ""

    def bad(self, message):
        self.problems.append(f"{self.where}: {message}" if self.where else message)

    def text(self, d, *names, optional=False):
        for n in names:
            v = d.get(n)
            if v is None and optional:
                continue
            if not isinstance(v, str) or not v.strip():
                self.bad(f"`{n}` must be non-empty text")

    def urdu(self, d, name="ur"):
        v = d.get(name)
        if not isinstance(v, str) or not URDU.search(v):
            self.bad(f"`{name}` must be Urdu in Urdu script")

    def enum(self, d, name, allowed, optional=False):
        v = d.get(name)
        if v is None and optional:
            return
        if not isinstance(v, str) or v not in allowed:
            self.bad(f"`{name}` is {v!r}; allowed: {', '.join(sorted(allowed))}")

    def number(self, d, name, low=0, high=None, optional=False):
        v = d.get(name)
        if v is None and optional:
            return
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v < low or (high is not None and v > high):
            self.bad(f"`{name}` must be a number from {low}" + (f" to {high}" if high is not None else " up"))

    def texts(self, d, name, least=1, optional=False):
        v = d.get(name)
        if v is None and optional:
            return
        if not isinstance(v, list) or any(not isinstance(x, str) or not x.strip() for x in v):
            self.bad(f"`{name}` must be a list of non-empty texts")
        elif len(v) < least:
            self.bad(f"`{name}` needs at least {least} (has {len(v)})")

    def dicts(self, d, name, least=0, optional=False):
        """Yield each object of a list, with `where` pointing at it."""
        v = d.get(name)
        if v is None and optional:
            return
        if not isinstance(v, list) or any(not isinstance(x, dict) for x in v):
            self.bad(f"`{name}` must be a list of objects")
            return
        if len(v) < least:
            self.bad(f"`{name}` needs at least {least} (has {len(v)})")
        before = self.where
        for i, x in enumerate(v):
            self.where = f"{before} {name}[{i}]"
            yield x
        self.where = before

    def flags(self, d, name, keys):
        v = d.get(name)
        if not isinstance(v, dict) or any(not isinstance(v.get(k), bool) for k in keys):
            self.bad(f"`{name}` must be an object with true/false for {', '.join(keys)}")


def glossary(c, item, name, least=1):
    for g in c.dicts(item, name, least):
        c.text(g, "w", "meaning")
        c.urdu(g)


def question(c, q):
    c.text(q, "q")
    if "options" in q:
        c.texts(q, "options", 2)
        a = q.get("answer")
        if not isinstance(a, int) or isinstance(a, bool) or not 0 <= a < len(q["options"] or []):
            c.bad("`answer` must be the index of an option")
    else:
        c.texts(q, "answers")


def media(c, item, allowed):
    m = item.get("media")
    if not isinstance(m, dict):
        return c.bad("`media` must be an object")
    c.enum(m, "type", allowed)
    if m.get("type") == "youtube" and not YT.match(str(m.get("yt", ""))):
        c.bad("`media.yt` must be an 11-character YouTube id")
    if m.get("type") == "audio" and not str(m.get("url", "")).startswith("https://"):
        c.bad("`media.url` must be an https address")
    c.number(m, "start", optional=True)
    c.number(m, "end", optional=True)
    if m.get("end") and m["end"] <= m.get("start", 0):
        c.bad("`media.end` must be after `start`")


def source(c, item, licences=None):
    s = item.get("source")
    if not isinstance(s, dict):
        return c.bad("`source` must be an object")
    c.text(s, "name", "licence")
    if licences:
        c.enum(s, "licence", licences)
    if s.get("licence") != "about" and not str(s.get("page", "")).startswith("http"):
        c.bad("`source.page` must be a web address")


def word(c, w, deck):
    if deck.startswith("life-"):  # one deck per daily-life topic
        deck = "life"
    c.text(w, "word", "implied")
    c.text(w, "ipa", "say", "hook", "ask", optional=deck in DECK_PREFIX)
    for name in ("pattern", "trap", "link"):  # may be empty when there is nothing useful to say
        if not isinstance(w.get(name, ""), str):
            c.bad(f"`{name}` must be text")
    c.enum(w, "level", IPA_LEVELS)
    c.enum(w, "register", REGISTERS)
    c.enum(w, "tone", TONES)
    count = 0
    for s in c.dicts(w, "senses", 1):
        count += 1
        c.text(s, "pos", "gloss", "def", "ex")
        c.enum(s, "kind", {"literal", "figurative"})
        c.urdu(s)
    for f in c.dicts(w, "family", optional=True):
        c.text(f, "form", "pos", "ex")
    for s in c.dicts(w, "syn", optional=True):
        c.text(s, "w", "diff")
    c.texts(w, "colls", 0, optional=True)
    c.texts(w, "opp", 0, optional=True)
    imgs = w.get("imgs")
    if imgs is not None and (not isinstance(imgs, list) or len(imgs) != count
                             or any(i is not None and not str(i).startswith("img/") for i in imgs)):
        c.bad("`imgs` must have one entry (img/... path or null) per sense")
    prefix = DECK_PREFIX.get(deck)
    if prefix and not str(w.get("id", "")).startswith(prefix):
        c.bad(f"`id` must start with {prefix}")
    if not prefix and not isinstance(w.get("id"), int):
        c.bad("`id` must be the numeric word id")
    if deck in ("slang", "abbr", "notorious"):
        c.flags(w, "safe", ("exam", "work", "friends"))
        c.enum(w, "status", {"current", "fading", "dated"})
        c.text(w, "who", "origin")
    if deck == "notorious":
        c.number(w, "strength", 1, 5)
        c.text(w, "instead")
        if not isinstance(w.get("recognise_only", False), bool):
            c.bad("`recognise_only` must be true or false")


def grammar(c, u):
    c.text(u, "title", "group", "trap")
    c.enum(u, "level", {"B1", "B2", "C1"})
    c.texts(u, "rule")
    c.texts(u, "implies")
    c.texts(u, "examples", 3)
    c.urdu(u)
    types = set()
    for d in c.dicts(u, "drills", 10):
        # "translate" comes from the older app's units and works like "transform"
        c.enum(d, "type", {"fix", "gap", "transform", "choose", "say", "translate"})
        types.add(d.get("type"))
        c.text(d, "prompt", "why")
        if d.get("type") != "say" or "answers" in d:
            c.texts(d, "answers")
        if d.get("type") == "choose":
            c.texts(d, "options", 2)
            if not set(d.get("answers") or []) & set(d.get("options") or []):
                c.bad("one of `answers` must be one of `options`")
    if len(types) < 3:
        c.bad(f"`drills` need at least 3 types (has {len(types)})")


def pron(c, u):
    c.text(u, "title", "how", "trap", "implies")
    c.enum(u, "kind", {"sound", "stress", "intonation", "connected"})
    c.texts(u, "ipa", 0, optional=u.get("kind") != "sound")
    c.texts(u, "words", 3)
    c.texts(u, "sentences", 3)
    c.text(u, "twister", optional=True)
    pairs = u.get("pairs", [])
    if not isinstance(pairs, list) or any(not isinstance(p, list) or len(p) != 2 or not all(isinstance(x, str) and x for x in p) for p in pairs):
        c.bad("`pairs` must be a list of [word, word]")
    elif u.get("kind") == "sound" and not pairs:
        c.bad("a sound unit needs minimal `pairs`")


def listening(c, x):
    c.text(x, "title", "summary", "speak")
    c.enum(x, "accent", ACCENTS)
    c.enum(x, "level", IPA_LEVELS)
    c.enum(x, "kind", {"podcast", "talk", "news", "audiobook", "interview", "comedy", "vlog"})
    c.number(x, "mins", 0.1)
    media(c, x, {"audio", "youtube"})
    source(c, x)
    glossary(c, x, "prepare")
    for name in ("gist", "detail"):
        for q in c.dicts(x, name, 1):
            question(c, q)
    n = len(x.get("dictation") or [])
    c.texts(x, "dictation", 3)
    if n > 6:
        c.bad(f"`dictation` should be 3 to 6 sentences (has {n})")
    c.texts(x, "shadow")
    c.texts(x, "accent_notes")
    if x.get("transcript") and "public domain" not in str((x.get("source") or {}).get("licence", "")).lower():
        c.bad("`transcript` is only allowed for public-domain sources")


def scene(c, x):
    c.text(x, "work", "title", "context", "grammar", "culture", "say")
    c.enum(x, "kind", {"film", "series", "book", "sitcom", "standup", "speech"})
    c.enum(x, "accent", ACCENTS)
    media(c, x, {"youtube", "none"})
    n = 0
    for line in c.dicts(x, "lines", 1):
        n += 1
        c.text(line, "who", "line", "means", "implies")
        c.text(line, "note", optional=True)
    if n > 8:
        c.bad(f"at most 8 quoted `lines` (has {n})")
    glossary(c, x, "vocab")
    c.texts(x, "questions")


def reading(c, x):
    c.text(x, "title", "author", "text", "grammar", "retell")
    c.enum(x, "level", IPA_LEVELS)
    c.number(x, "words", 1)
    source(c, x, {"public domain", "about", "original"})
    count = len(str(x.get("text", "")).split())
    if isinstance(x.get("words"), int) and abs(count - x["words"]) > max(20, count * 0.1):
        c.bad(f"`words` says {x['words']} but the text has {count}")
    glossary(c, x, "glossary")
    for q in c.dicts(x, "questions", 1):
        question(c, q)


def writing(c, x):
    c.text(x, "title", "prompt", "model")
    c.enum(x, "kind", {"message", "email", "ielts-1-academic", "ielts-1-general", "ielts-2", "story", "summary", "post"})
    c.number(x, "mins", 1)
    c.number(x, "min_words", 1)
    for name in ("plan", "phrases", "checklist", "traps"):
        c.texts(x, name)
    if isinstance(x.get("min_words"), int) and len(str(x.get("model", "")).split()) < x["min_words"]:
        c.bad("`model` is shorter than `min_words`")


def culture(c, x):
    c.text(x, "title", "what", "origin", "use", "react", "region")
    c.enum(x, "kind", {"reference", "meme", "trend", "rule", "humour", "texting", "topic"})
    c.enum(x, "status", STATUS)
    c.texts(x, "lines")
    c.flags(x, "safe", ("work", "friends"))
    c.urdu(x)


def social(c, x):
    c.text(x, "group", "title", "scene", "goal", "watch")
    c.enum(x, "kind", {"roleplay", "ielts-1", "ielts-2", "ielts-3", "smalltalk", "groupchat"})
    if not str(x.get("kind", "")).startswith("ielts"):
        c.text(x, "role", "opening")
    else:
        c.text(x, "prompt")
    c.texts(x, "phrases")
    c.texts(x, "model")


LISTS = {"grammar": grammar, "pron": pron, "listening": listening, "scenes": scene, "readings": reading,
         "writing": writing, "culture": culture, "social": social}


def check_list(c, data, fn, *extra):
    if not isinstance(data, list) or not data:
        return c.bad("the file must be a non-empty JSON list")
    seen = set()
    for i, item in enumerate(data):
        c.where = f"item {i}"
        if not isinstance(item, dict):
            c.bad("must be an object")
            continue
        ident = item.get("id")
        c.where = f"{ident if ident is not None else f'item {i}'}"
        if isinstance(ident, str) and not ID.match(ident):
            c.bad("`id` must be lowercase letters, digits and hyphens")
        elif not isinstance(ident, (str, int)) or isinstance(ident, bool):
            c.bad("`id` is missing")
        if ident in seen:
            c.bad("`id` is used twice")
        seen.add(ident)
        c.number(item, "day", 1, 180, optional=True)
        fn(c, item, *extra)
    c.where = ""


def check_day(c, d, path):
    if not isinstance(d, dict):
        return c.bad("a day must be an object")
    c.number(d, "n", 1, 180)
    if f"{d.get('n', 0):03}" != path.stem:
        c.bad("`n` does not match the file name")
    c.number(d, "week", 1, 26)
    c.text(d, "theme")
    c.enum(d, "accent", ACCENTS - {"mixed"})
    blocks = list(c.dicts(d, "blocks", 8))
    ids = [b.get("id") for b in blocks]
    if ids[:8] != BLOCKS:
        c.bad(f"blocks must start with {', '.join(BLOCKS)}")
    if sum(b.get("mins", 0) for b in blocks) != 480:
        c.bad("planned minutes must add up to 480")
    known = {}

    def exists(value, file):
        known.setdefault(file, {i["id"] for i in json.loads((ROOT / "data" / file).read_text(encoding="utf-8"))}
                         if (ROOT / "data" / file).exists() else set())
        if value not in known[file]:
            c.bad(f"{value!r} is not in data/{file}")

    words = {i["id"] for p in (ROOT / "data" / "words").glob("*.json") for i in json.loads(p.read_text(encoding="utf-8"))}
    for b in blocks:
        for i in (b.get("words") or []) + (b.get("expr") or []) + (b.get("life") or []):
            if i not in words:
                c.bad(f"word {i!r} is in no deck")
        for key, file in (("unit", "grammar.json"), ("scene", "scenes.json"), ("pron", "pron.json"), ("social", "social.json"),
                          ("reading", "readings.json"), ("task", "writing.json")):
            if b.get(key):
                exists(b[key], file)
        for key, file in (("lessons", "listening.json"), ("culture", "culture.json")):
            for i in b.get(key) or []:
                exists(i, file)
        if b.get("id") == "test":
            c.enum(b, "kind", {"weekly", "level"})


def check_core3000(c, data):
    """A list of words: plain strings, or {"w": word, "meaning"?, "ur"?, "level"?}."""
    if not isinstance(data, list) or not data:
        return c.bad("the file must be a non-empty JSON list")
    seen = set()
    for i, x in enumerate(data):
        c.where = f"item {i}"
        w = x if isinstance(x, str) else x.get("w") if isinstance(x, dict) else None
        if not isinstance(w, str) or not w.strip():
            c.bad("needs a word: a text, or an object with `w`")
            continue
        c.where = w
        if w.lower() in seen:
            c.bad("appears twice")
        seen.add(w.lower())
        if isinstance(x, dict):
            c.text(x, "meaning", optional=True)
            c.enum(x, "level", IPA_LEVELS, optional=True)
            if "ur" in x:
                c.urdu(x)
    c.where = ""


def check_index(c, data):
    if not isinstance(data, dict):
        return c.bad("must be an object")
    if not isinstance(data.get("days"), list):
        c.bad("`days` must be a list")
    for deck in c.dicts(data, "decks", 1):
        c.text(deck, "id", "title")
        c.number(deck, "count", 1)


def check_word_index(c, data):
    if not isinstance(data, list) or any(not isinstance(r, list) or len(r) != 6 for r in data):
        return c.bad("must be a list of [id, word, deck, gloss, level, forms]")
    if len({r[0] for r in data}) != len(data):
        c.bad("the same id is in two decks")


def validate(path):
    c = Check()
    path = Path(path).resolve()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return ["file not found"], 0
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        return [f"not valid UTF-8 JSON: {e}"], 0
    if path.parent.name == "words":
        check_list(c, data, word, path.stem)
    elif path.parent.name == "days":
        check_day(c, data, path)
    elif path.stem in LISTS:
        check_list(c, data, LISTS[path.stem])
    elif path.stem == "core3000":
        check_core3000(c, data)
    elif path.stem == "index":
        check_index(c, data)
    elif path.stem == "word-index":
        check_word_index(c, data)
    else:
        c.bad("no checker for this file name")
    return c.problems, len(data)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    paths = sys.argv[1:]
    if paths == ["--all"]:
        paths = sorted((ROOT / "data").rglob("*.json"))
    if not paths:
        print(__doc__)
        return 2
    failed = False
    for p in paths:
        problems, size = validate(p)
        failed |= bool(problems)
        print(f"{'FAIL' if problems else 'ok  '} {p} ({size} entries, {len(problems)} problems)")
        for line in problems[:200]:
            print("   ", line)
        if len(problems) > 200:
            print(f"    ... and {len(problems) - 200} more")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
