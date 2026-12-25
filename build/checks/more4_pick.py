"""Interleaves build/checks/more4/groups.txt ("theme: word;word") -> words.txt (order and ids)."""
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).parent))
from more_pool import existing
S = Path(__file__).parent / "more4"; have = existing(); g = {}
for line in (S / "groups.txt").read_text(encoding="utf-8").splitlines():
    k, v = line.split(":", 1)
    g[k] = [w.strip() for w in v.split(";") if w.strip().lower() not in have]
n = sum(map(len, g.values())); print({k: len(v) for k, v in g.items()}, n)
rows = sorted(((i + .5) / len(v), k, w) for k, v in g.items() for i, w in enumerate(v))
assert len({r[2].lower() for r in rows}) == n
(S / "words.txt").write_text("\n".join(f"{w}\t{k}" for _, k, w in rows), encoding="utf-8")
print("; ".join(w for _, _, w in rows))
