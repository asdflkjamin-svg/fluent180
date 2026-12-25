"""Fourth pass of more_build.py: compact text -> more-7.json (mw-1501 … mw-1760).

    py build/checks/more4_build.py [final]    checks build/checks/more4/src/*.txt, writes more4/out/more-7.json;
                                              `final` copies it to data/staging, only if all 260 are there and clean"""
import json, os, re, shutil, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import more_build as mb  # noqa: E402
import validate  # noqa: E402

FOLDER, FIRST, WANT = Path(__file__).parent / "more4", 1501, 260
mb.IRREGULAR.update({"straw man": "straw man", "non sequitur": "non sequitur", "quid pro quo": "quid pro quo", "litmus test": "litmus test",
                     "tongue-in-cheek": "tongue-in-cheek", "sabre-rattling": "sabre-rattling", "shrink": "shrank"})


def main():
    order = [x.split("\t")[0] for x in (FOLDER / "words.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
    entries, have = mb.read(sorted((FOLDER / "src").glob("*.txt"))), mb.existing()
    count = Counter(e["word"] for e in entries)
    bad = [f"{w}: written {n} times" for w, n in count.items() if n > 1]
    bad += [f"{w}: already in the course" for w in count if w.lower() in have]
    bad += [f"{w}: not in words.txt" for w in count if w not in order]
    for e in entries:
        bad += [f"{e['word']}: {p}" for p in mb.problems_of(e)]
        for s in e["syn"] + [{"w": o} for o in e["opp"]]:
            if s["w"].lower() == e["word"].lower():
                bad.append(f"{e['word']}: lists itself")
        if e["say"].upper() == e["say"] and len(re.findall(r"[-\s]", e["say"])):
            bad.append(f"{e['word']}: `say` shows no stress")
        if not re.search(r"ˈ", e["ipa"]) and "." in e["ipa"]:
            bad.append(f"{e['word']}: ipa has no stress mark")
        for t in [e[k] for k in ("implied", "trap", "hook", "pattern")]:
            if t.count('"') % 2:
                bad.append(f"{e['word']}: odd number of quotes: {t}")
    senses = [s for e in entries for s in e["senses"]]
    dup = Counter(s["ex"] for s in senses) + Counter(s["photo"] for s in senses if "photo" in s)
    bad += [f"used twice: {x}" for x, n in dup.items() if n > 1]
    by = {e["word"]: e for e in entries}
    deck = [{**by[w], "id": f"mw-{n:04}"} for n, w in enumerate(order, FIRST) if w in by]
    out = FOLDER / "out" / "more-7.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(deck, ensure_ascii=False, indent=1), encoding="utf-8")
    q = FOLDER / "check" / "words" / "ielts.json"  # validate.py knows string ids only for prefixed decks
    q.parent.mkdir(parents=True, exist_ok=True)
    q.write_text(json.dumps([{**w, "id": "ie-" + w["id"]} for w in deck], ensure_ascii=False), encoding="utf-8")
    v = validate.validate(q)[0] if deck else []
    bad += v
    print(f"{len(entries)} entries, {len(senses)} senses, {sum('photo' in s for s in senses)} photos, "
          f"levels {dict(Counter(e['level'] for e in entries))}, validate.py {len(v)}, {len(bad)} problems")
    print("\n".join("   " + b for b in bad[:80]))
    missing = [w for w in order if w not in by]
    print("missing:", len(missing), "; ".join(missing[:12]))
    if sys.argv[1:] == ["final"] and not bad and not missing and len(deck) == WANT:
        tmp = mb.OUT / f"more-7.tmp{os.getpid()}"
        shutil.copy(out, tmp)
        os.replace(tmp, mb.OUT / "more-7.json")
        print("wrote", mb.OUT / "more-7.json")


if __name__ == "__main__":
    main()
