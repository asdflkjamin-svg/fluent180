"""Second pass of more_build.py: compact text -> data/staging/more-3.json and more-4.json (mw-0501 … mw-1000).

    py build/checks/more2_build.py <folder>     rebuilds both decks from <folder>/src/*.txt (same source format), then checks them
<folder>/words.txt fixes the order and the ids. Entries not written yet are listed as missing."""
import json
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import more_build as mb  # noqa: E402
import validate  # noqa: E402

FIRST = 501
mb.IRREGULAR.update({"far-fetched": "far-fetched"}, arise="arose", creep="crept", forsake="forsook", foresee="foresaw", overload="overloaded", swarm="swarm", thrust="thrust", undercut="undercut")


def main():
    folder = Path(sys.argv[1])
    order = [x.split("\t")[0] for x in (folder / "words.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
    entries, have, bad = mb.read(sorted((folder / "src").glob("*.txt"))), mb.existing(), []
    for p in mb.OUT.glob("*more-*.json"):
        if p.name not in ("more-3.json", "more-4.json"):
            have |= {w["word"].lower() for w in json.loads(p.read_text(encoding="utf-8"))}
    count = Counter(e["word"].lower() for e in entries)
    bad += [f"{w}: written {n} times" for w, n in count.items() if n > 1]
    bad += [f"{w}: already in the course" for w in count if w in have]
    bad += [f"{w}: not in words.txt" for w in count if w not in order]
    for e in entries:
        bad += [f"{e['word']}: {p}" for p in mb.problems_of(e)]
    senses = [s for e in entries for s in e["senses"]]
    dup = Counter(s["ex"] for s in senses) + Counter(s["photo"] for s in senses if "photo" in s)
    bad += [f"used twice: {x}" for x, n in dup.items() if n > 1]
    by = {e["word"].lower(): e for e in entries}
    for part in range(0, len(order), mb.SIZE):
        deck = [{**by[w], "id": f"mw-{n:04}"} for n, w in enumerate(order[part:part + mb.SIZE], part + FIRST) if w in by]
        p = mb.OUT / f"more-{part // mb.SIZE + 3}.json"
        tmp = p.with_suffix(f".tmp{os.getpid()}")
        tmp.write_text(json.dumps(deck, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, p)
        with tempfile.TemporaryDirectory() as t:  # validate.py knows string ids only for ielts.json
            q = Path(t) / "words" / "ielts.json"
            q.parent.mkdir()
            q.write_text(json.dumps([{**w, "id": "ie-" + w["id"]} for w in deck], ensure_ascii=False), encoding="utf-8")
            v = validate.validate(q)[0]
        print(p, len(deck), "entries; validate.py:", len(v), "problems", v[:3])
    print(f"{len(entries)} entries, {len(senses)} senses, {sum('photo' in s for s in senses)} photo ideas, "
          f"levels {dict(Counter(e['level'] for e in entries))}, {len(bad)} problems")
    print("\n".join("   " + b for b in bad[:80]))
    print("missing:", sum(w not in by for w in order))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
