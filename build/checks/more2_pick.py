"""Interleaves the chosen word groups -> <folder>/words.txt.   py build/checks/more2_pick.py <folder>   (reads <folder>/groups.txt: "theme: word word …")"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from more_pool import existing  # noqa: E402
sys.stdout.reconfigure(encoding="utf-8")
S = Path(sys.argv[1]); have = existing()
US = {"empathise": "empathize"}
groups, seen = {}, set()
for line in (S / "groups.txt").read_text(encoding="utf-8").splitlines():
    k, v = line.split(":", 1)
    for w in v.split():
        us = w[:-3] + "ize" if w.endswith("ise") else w
        if {w, us} & have or w in seen:
            print("drop", k, w)
        else:
            seen.add(w); groups.setdefault(k, []).append(w)
total = sum(map(len, groups.values()))
print({k: len(v) for k, v in groups.items()}, total)
# spread every group evenly over the whole list
rows = sorted(((i + .5) / len(v), k, w) for k, v in groups.items() for i, w in enumerate(v))
(S / "words.txt").write_text("\n".join(f"{w}\t{k}" for _, k, w in rows), encoding="utf-8")
# near-duplicates: same first 6 letters as an existing headword
print("near:", " ".join(f"{w}~{','.join(sorted(h for h in have if ' ' not in h and h[:6] == w[:6])[:4])}" for _, _, w in rows if len(w) > 5 and any(' ' not in h and h[:6] == w[:6] for h in have)))
