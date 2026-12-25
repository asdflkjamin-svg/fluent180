"""Compact text -> data/words/ielts.json (adds or replaces by id), then checks it.

    py build/checks/ielts_build.py add <source.txt> [more]
    py build/checks/ielts_build.py check [wordlist.txt]     wordlist = one word per line that must be covered here or in another deck

Source: one entry per block.
    @word|ipa|say|level|register|tone
    1pos|L or F|gloss|definition|urdu|example|photo idea (optional)      one line per sense
    i implied    f form|pos|example (repeat)    c coll; coll    p pattern    t trap    h hook    a ask
    y word=difference; word=difference    o opposite; opposite    k link    e ielts use
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "build"))
import validate  # noqa: E402

DECK = ROOT / "data" / "words" / "ielts.json"
ONE = {"i": "implied", "p": "pattern", "t": "trap", "h": "hook", "a": "ask", "k": "link", "e": "ielts"}
PAST = re.compile(r"took|made|clung|sought|strove|fled|forwent|forgone|spun|shrank|shrunk")  # irregular forms that hide the stem
KINDS = {"L": "literal", "F": "figurative"}
US = {"analyze": "analyse", "emphasize": "emphasise", "maximize": "maximise", "synthesize": "synthesise", "labor": "labour",
      "endeavor": "endeavour", "meager": "meagre", "cozy": "cosy", "grueling": "gruelling"}


def slug(word):
    return "ie-" + re.sub(r"[^a-z0-9]+", "-", word.lower().replace("…", "")).strip("-")


def cells(line, low, high, where):
    out = [c.strip() for c in line.split("|")]
    if not low <= len(out) <= high:
        raise SystemExit(f"{where}: expected {low}-{high} cells, got {len(out)}: {line}")
    return out


def split(line):
    return [c.strip() for c in line.split(";") if c.strip()]


def parse(text, name):
    out, e = [], None
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        where, key, rest = f"{name}:{n}", line[0], line[1:].strip()
        if key == "@":
            w, ipa, say, level, register, tone = cells(rest, 6, 6, where)
            e = {"id": slug(w), "word": w, "ipa": f"/{ipa}/", "say": say, "level": level, "register": register, "tone": tone,
                 "senses": [], "implied": "", "family": [], "colls": [], "pattern": "", "trap": "", "hook": "", "ask": "",
                 "syn": [], "opp": [], "link": "", "ielts": ""}
            out.append(e)
        elif key == "1":
            c = cells(rest, 6, 7, where)
            s = {"pos": c[0], "kind": KINDS[c[1]], "gloss": c[2], "def": c[3], "ur": c[4], "ex": c[5]}
            if len(c) == 7 and c[6]:
                s["photo"] = c[6]
            e["senses"].append(s)
        elif key == "f":
            c = cells(rest, 3, 3, where)
            e["family"].append(dict(zip(("form", "pos", "ex"), c)))
        elif key == "c":
            e["colls"] = split(rest)
        elif key == "o":
            e["opp"] = split(rest)
        elif key == "y":
            for part in split(rest):
                if "=" not in part:
                    raise SystemExit(f"{where}: synonym without '=': {part}")
                w, d = part.split("=", 1)
                e["syn"].append({"w": w.strip(), "diff": d.strip()})
        elif key in ONE:
            e[ONE[key]] = rest
        else:
            raise SystemExit(f"{where}: unknown line {line[:60]}")
    return out


def load():
    return json.loads(DECK.read_text(encoding="utf-8")) if DECK.exists() else []


def others():
    have = {}
    for p in sorted(DECK.parent.glob("*.json")):
        if p != DECK:
            for w in json.loads(p.read_text(encoding="utf-8")):
                have.setdefault(w["word"].lower().strip(), w["id"])
    return have


def check(wordlist=None):
    data, problems = load(), []
    validate.DECK_PREFIX["ielts"] = "ie-"  # validate.py does not know this deck yet
    problems += validate.validate(DECK)[0]
    have, seen = others(), set()
    for w in data:
        def bad(m):
            problems.append(f"{w['id']}: {m}")
        for f in ("ipa", "say", "hook", "ask", "pattern", "trap", "ielts"):
            if not w.get(f):
                bad(f"`{f}` is empty")
        if len(w["colls"]) < 3 or len(w["syn"]) < 1:
            bad("needs 3 collocations and a synonym")
        if len(w["senses"]) > 1 and not w["link"]:
            bad("several senses but no `link`")
        if len({s["ex"] for s in w["senses"]}) != len(w["senses"]):
            bad("two senses share an example")
        if w["word"].lower() in seen:
            bad("word twice")
        seen.add(w["word"].lower())
        if w["word"].lower() in have:
            bad(f"already in another deck as {have[w['word'].lower()]}")
        stem = re.sub(r"[^a-z]", "", w["word"].lower().split()[0])[:4]
        for s in w["senses"]:
            if stem[:3] not in re.sub(r"[^a-z ]", "", s["ex"].lower()) and not PAST.search(s["ex"].lower()):
                bad(f"example may not use the word: {s['ex']}")
            if re.search(r"[A-Za-z]{3,}", s["ur"]):
                bad(f"Latin letters in Urdu: {s['ur']}")
        for text in json.dumps(w, ensure_ascii=False).split('"'):
            if re.search(r"[\u0400-\u04ff\u4e00-\u9fff\u0900-\u097f]", text):
                bad(f"foreign script: {text[:50]}")
    if wordlist:
        words = [x.strip().lower() for x in Path(wordlist).read_text(encoding="utf-8").splitlines() if x.strip()]
        missing = [x for x in words if x not in have and US.get(x, x) not in seen]
        print(f"master list: {len(words)} words, {len(words) - len(missing)} covered; missing {len(missing)}: {', '.join(missing[:60])}")
    print(f"{len(data)} entries, {sum(len(w['senses']) for w in data)} senses, {len(problems)} problems")
    for p in problems[:60]:
        print("  ", p)
    return bool(problems)


def main():
    if sys.argv[1:2] == ["add"]:
        data = {w["id"]: w for w in load()}
        for name in sys.argv[2:]:
            for e in parse(Path(name).read_text(encoding="utf-8"), Path(name).name):
                data[e["id"]] = e
        DECK.write_text(json.dumps(list(data.values()), ensure_ascii=False, indent=1), encoding="utf-8")
        return check()
    return check(*sys.argv[2:3])


if __name__ == "__main__":
    sys.exit(main())
