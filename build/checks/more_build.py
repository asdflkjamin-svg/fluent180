"""Compact text -> data/staging/more-1.json and more-2.json (mw-0001 … mw-0500), rebuilt from every source each time.

    py build/checks/more_build.py lint  <folder> <source.txt> [more]     check sources only
    py build/checks/more_build.py build <folder>                         rebuild both decks from <folder>/src/s[1-5][ab].txt, then check them
<folder>/words.txt fixes the order and therefore the ids: one "word<TAB>theme" a line.

Source, one block per entry:
    @word|ipa|say|level|register|tone
    1pos|L or F|gloss|definition|urdu|example|photo idea (optional)      one line per sense
    i implied    f form|pos|example (repeat)    c coll; coll    p pattern    t trap    h hook    a ask
    y word=difference; word=difference    o opposite; opposite    k link
"""
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).parent))
import ielts_build as ib  # noqa: E402  (same source format)
from more_pool import existing  # noqa: E402
import validate  # noqa: E402

OUT = ib.ROOT / "data" / "staging"
SIZE = 250
IRREGULAR = {"cling": "clung", "withhold": "withheld", "bid": "bade"}


def problems_of(w):
    out = []
    c = validate.Check()
    validate.word(c, {**w, "id": 1}, "more")
    out += c.problems
    for f in ("ipa", "say", "hook", "ask", "pattern", "trap", "implied"):
        if not w.get(f):
            out.append(f"`{f}` is empty")
    if not 4 <= len(w["colls"]) <= 6:
        out.append(f"{len(w['colls'])} collocations, want 4-6")
    if len(w["syn"]) != 3:
        out.append(f"{len(w['syn'])} synonyms, want 3")
    if not w["opp"]:
        out.append("no `opp`")
    if not w["family"]:
        out.append("no `family`")
    if (len(w["senses"]) > 1) != bool(w["link"]):
        out.append("`link` is for entries with several senses, and required there")
    if len({s["ex"] for s in w["senses"]}) != len(w["senses"]):
        out.append("two senses share an example")
    stem = re.sub(r"[^a-z]", "", w["word"].lower())
    stem = stem[:max(3, min(len(stem) - 2, 6))]
    alt = IRREGULAR.get(w["word"], stem)
    for s in w["senses"]:
        if stem not in s["ex"].lower() and alt not in s["ex"].lower():
            out.append(f"example may not use the word: {s['ex']}")
        if re.search(r"[A-Za-z]{2,}", s["ur"]):
            out.append(f"Latin letters in Urdu: {s['ur']}")
        if s["ur"].count("\u0643") or s["ur"].count("\u064a"):
            out.append("Arabic kaf/yeh in Urdu")
        if "photo" in s:
            n = len(s["photo"].split())
            if not 8 <= n <= 16:
                out.append(f"photo idea has {n} words: {s['photo']}")
            if re.search(r"\b(signs?|logos?|text|poster|banner|headline|caption|words)\b", s["photo"].lower()):
                out.append(f"photo idea may need writing: {s['photo']}")
    if re.search(r"[\u0400-\u04ff\u4e00-\u9fff\u0900-\u097f\ufffd]", json.dumps(w, ensure_ascii=False)):
        out.append("foreign script")
    return out


def read(files):
    entries = []
    for f in files:
        for e in ib.parse(Path(f).read_text(encoding="utf-8"), Path(f).name):
            e.pop("ielts", None)
            entries.append(e)
    return entries


def main():
    mode, folder = sys.argv[1], Path(sys.argv[2])
    order = [x.split("\t")[0] for x in (folder / "words.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
    files = sys.argv[3:] if mode == "lint" else sorted((folder / "src").glob("s[1-5][ab].txt"))
    entries, have, bad = read(files), existing(), []
    count = Counter(e["word"].lower() for e in entries)
    bad += [f"{w}: written {n} times" for w, n in count.items() if n > 1]
    bad += [f"{w}: already in the course" for w in count if w in have]
    bad += [f"{w}: not in words.txt" for w in count if w not in order]
    for e in entries:
        bad += [f"{e['word']}: {p}" for p in problems_of(e)]
    senses = [s for e in entries for s in e["senses"]]
    print(f"{len(entries)} entries, {len(senses)} senses, {sum('photo' in s for s in senses)} photo ideas, "
          f"levels {dict(Counter(e['level'] for e in entries))}, {len(bad)} problems")
    print("\n".join("   " + b for b in bad[:80]))
    if mode == "build":
        by = {e["word"].lower(): e for e in entries}
        OUT.mkdir(exist_ok=True)
        for part in range(0, len(order), SIZE):
            deck = [{**by[w], "id": f"mw-{n:04}"} for n, w in enumerate(order[part:part + SIZE], part + 1) if w in by]
            p = OUT / f"more-{part // SIZE + 1}.json"
            tmp = p.with_suffix(f".tmp{os.getpid()}")
            tmp.write_text(json.dumps(deck, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, p)
            print(p, len(deck))
        print("missing:", " ".join(w for w in order if w not in by))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
