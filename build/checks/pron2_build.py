"""pron2_a.py + pron2_b.py -> build/checks/pron2/out/pron.json, checked.   py build/checks/pron2_build.py [final]"""
import json, os, re, shutil, sys
from collections import Counter
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "build")]
import validate  # noqa: E402
from pron2_b import U  # noqa: E402

old = json.loads((ROOT / "data/pron.json").read_text(encoding="utf-8"))
bad = []
ids, titles = {x["id"] for x in old}, {x["title"].lower() for x in old}
seen = {s for x in old for s in x["sentences"]}
spoken = lambda w: re.sub(r"\s*\([^)]*\)", "", w).strip()
for x in U:
    def no(m): bad.append(f"{x['id']}: {m}")
    if x["id"] in ids or x["title"].lower() in titles: no("already exists")
    if len(x["words"]) < 12 or len(set(x["words"])) != len(x["words"]): no(f"words {len(x['words'])}")
    if len(x["pairs"]) < 8: no(f"pairs {len(x['pairs'])}")
    if len(x["sentences"]) < 6: no("sentences")
    for p in x["pairs"]:
        if len(p) != 2: no(f"pair {p}")
        elif spoken(p[0]) == spoken(p[1]): no(f"pair sounds identical {p}")
        elif any(w.count("(") != w.count(")") or not spoken(w) for w in p): no(f"brackets {p}")
    for s in x["sentences"]:
        if s in seen: no(f"repeated sentence: {s}")
        seen.add(s)
    for k in ("how", "trap", "implies", "twister"):
        if '"' in x[k] or x[k].count("“") != x[k].count("”"): no(f"quotes in {k}")
    if len(x["how"]) < 600: no("how is short")
c = Counter(x["id"] for x in U)
bad += [f"id twice {i}" for i, n in c.items() if n > 1]
out = HERE / "pron2" / "out" / "pron.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(U, ensure_ascii=False, indent=1), encoding="utf-8")
v, n = validate.validate(out)
print(n, "units; validate.py", len(v), v[:5], "; own problems", len(bad), Counter(x["kind"] for x in U))
print("\n".join(bad))
if sys.argv[1:] == ["final"] and not v and not bad and n == 24:
    d = ROOT / "data/staging/pron-2.json"
    tmp = d.with_suffix(f".tmp{os.getpid()}")
    shutil.copy(out, tmp); os.replace(tmp, d); print("wrote", d)
