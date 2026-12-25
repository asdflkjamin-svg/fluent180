"""Round-robin the groups into cu-151.., check them, save the working file; --final also writes data/staging/culture-2.json."""
import json, re, subprocess, sys
from collections import Counter
from itertools import zip_longest
from pathlib import Path
import culture2_a, culture2_b, culture2_c, culture2_d, culture2_e, culture2_f, culture2_g, culture2_h  # noqa: F401
from culture2_lib import CARDS

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
ROOT = HERE.parent.parent
groups = {g: [c for c in CARDS if c["group"] == g] for g in "abcdefgh"}
print({g: len(v) for g, v in groups.items()}, len(CARDS))
order = [c for row in zip_longest(*groups.values()) for c in row if c]
out = [{"id": f"cu-{n}", **c} for n, c in enumerate(order, 151)]
(HERE / "culture2_work.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
final = [{k: v for k, v in c.items() if k != "group"} for c in out]

old = json.loads((ROOT / "data/culture.json").read_text(encoding="utf-8"))
bad = []
titles = Counter(c["title"].lower() for c in old + final)
bad += [t for t, n in titles.items() if n > 1]
ids = Counter(c["id"] for c in old + final)
bad += [i for i, n in ids.items() if n > 1]
if set(final[0]) ^ (set(old[0]) - {"day"}):
    bad.append("field names differ from the old file")
for c in final:
    if not 3 <= len(c["lines"]) <= 5:
        bad.append(f"{c['id']} lines {len(c['lines'])}")
    text = json.dumps(c, ensure_ascii=False)
    if re.search(r"[—–]", re.sub(r"\d–\d", "", text)) or "\\\"" in text or "'" in text:
        bad.append(f"{c['id']} punctuation")
    if re.search(r"[A-Za-z]", c["ur"]) and not re.search(r"[\u0600-\u06ff]", c["ur"]):
        bad.append(f"{c['id']} urdu")
    if not c["react"].count("“"):
        bad.append(f"{c['id']} react has no exact words: {c['title']}")
scratch = Path(sys.argv[1]) / "culture.json"
scratch.write_text(json.dumps(final, ensure_ascii=False), encoding="utf-8")
r = subprocess.run([sys.executable, str(ROOT / "build/validate.py"), str(scratch)], capture_output=True, text=True, encoding="utf-8")
print(r.stdout)
scratch.write_text(json.dumps(old + final, ensure_ascii=False), encoding="utf-8")
r2 = subprocess.run([sys.executable, str(ROOT / "build/validate.py"), str(scratch)], capture_output=True, text=True, encoding="utf-8")
print(r2.stdout)
print("problems:", bad)
for f in ("kind", "status", "region"):
    print(f, Counter(c[f] for c in final))
if "--final" in sys.argv and not bad and not r.returncode and not r2.returncode and len(final) == 140:
    (ROOT / "data/staging/culture-2.json").write_text(json.dumps(final, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written", len(final))
