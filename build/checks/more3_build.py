"""Third pass of more_build.py: compact text -> more-5.json and more-6.json (mw-1001 … mw-1500).

    py build/checks/more3_build.py <folder> [final]   checks <folder>/src/*.txt and writes both decks to <folder>/out;
                                                      `final` copies them to data/staging, only if all 500 are there and clean
<folder>/words.txt fixes the order and the ids."""
import json
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import more_build as mb  # noqa: E402
import validate  # noqa: E402

FIRST = 1001
mb.IRREGULAR.update({"ill-advised": "ill-advised", "short-sighted": "short-sighted", "level-headed": "level-headed", "laid-back": "laid-back", "trade-off": "trade-off", "self-conscious": "self-conscious", "self-righteous": "self-righteous"}, wreak="wreaked", feed="fed", fling="flung", spring="sprang", weep="wept", underpin="underpinned", stalk="stalk", foresee="foresaw")


def main():
    folder = Path(sys.argv[1])
    order = [x.split("\t")[0] for x in (folder / "words.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
    entries, have = mb.read(sorted((folder / "src").glob("*.txt"))), mb.existing()
    count = Counter(e["word"].lower() for e in entries)
    bad = [f"{w}: written {n} times" for w, n in count.items() if n > 1]
    bad += [f"{w}: already in the course" for w in count if w in have]
    bad += [f"{w}: not in words.txt" for w in count if w not in order]
    for e in entries:
        bad += [f"{e['word']}: {p}" for p in mb.problems_of(e)]
    senses = [s for e in entries for s in e["senses"]]
    dup = Counter(s["ex"] for s in senses) + Counter(s["photo"] for s in senses if "photo" in s)
    bad += [f"used twice: {x}" for x, n in dup.items() if n > 1]
    by, made = {e["word"].lower(): e for e in entries}, []
    for part in range(0, len(order), mb.SIZE):
        deck = [{**by[w], "id": f"mw-{n:04}"} for n, w in enumerate(order[part:part + mb.SIZE], part + FIRST) if w in by]
        p = folder / "out" / f"more-{part // mb.SIZE + 5}.json"
        p.parent.mkdir(exist_ok=True)
        p.write_text(json.dumps(deck, ensure_ascii=False, indent=1), encoding="utf-8")
        made.append(p)
        q = folder / "check" / "words" / "ielts.json"  # validate.py knows string ids only for ielts.json
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(json.dumps([{**w, "id": "ie-" + w["id"]} for w in deck], ensure_ascii=False), encoding="utf-8")
        v = validate.validate(q)[0]
        bad += v
        print(p, len(deck), "entries; validate.py:", len(v), "problems", v[:3])
    print(f"{len(entries)} entries, {len(senses)} senses, {sum('photo' in s for s in senses)} photo ideas, "
          f"levels {dict(Counter(e['level'] for e in entries))}, {len(bad)} problems")
    print("\n".join("   " + b for b in bad[:80]))
    missing = [w for w in order if w not in by]
    print("missing:", len(missing), " ".join(missing[:30]))
    if sys.argv[2:] == ["final"] and not bad and not missing and len(order) == 500:
        for p in made:
            tmp = mb.OUT / (p.name + f".tmp{os.getpid()}")
            shutil.copy(p, tmp)
            os.replace(tmp, mb.OUT / p.name)
            print("wrote", mb.OUT / p.name)
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
