"""Build and check data/staging/grammar-2.json:  py build/checks/grammar2_build.py"""
import importlib
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(encoding="utf-8")
from grammar2_lib import UNITS  # noqa: E402

for p in sorted(HERE.glob("grammar2_[0-9]*.py")):
    importlib.import_module(p.stem)
old = {u["id"] for u in json.loads((ROOT / "data" / "grammar.json").read_text(encoding="utf-8"))}
bad = [f"{u['id']}: id already used" for u in UNITS if u["id"] in old]
for u in UNITS:
    kinds = Counter(d["type"] for d in u["drills"])
    if len(u["drills"]) != 12:
        bad.append(f"{u['id']}: {len(u['drills'])} drills")
    if len(kinds) < 3 or set(kinds) - {"fix", "gap", "transform", "choose", "say"}:
        bad.append(f"{u['id']}: kinds {dict(kinds)}")
    if len(u["examples"]) < 6 or not 3 <= len(u["implies"]) <= 5 or "→" not in u["trap"]:
        bad.append(f"{u['id']}: examples, implies or trap")
    for i, d in enumerate(u["drills"]):
        if any(c in json.dumps(d, ensure_ascii=False) for c in ("::", " | ", "//", "{}", "*")):
            bad.append(f"{u['id']} drill {i}: leftover markup")
        if d["type"] == "gap" and "___" not in d["prompt"]:
            bad.append(f"{u['id']} drill {i}: no gap")
        if d["type"] == "choose" and len(d["answers"]) != 1:
            bad.append(f"{u['id']} drill {i}: needs one right option")
        if d["type"] == "say" and not d["prompt"]:
            bad.append(f"{u['id']} drill {i}: empty say")
out = ROOT / "data" / "staging" / "grammar-2.json"
out.write_text(json.dumps(UNITS, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
with tempfile.TemporaryDirectory() as t:
    copy = Path(t) / "grammar.json"
    copy.write_bytes(out.read_bytes())
    r = subprocess.run([sys.executable, str(ROOT / "build" / "validate.py"), str(copy)], capture_output=True, text=True, encoding="utf-8")
print(r.stdout + r.stderr)
n = subprocess.run(["node", str(HERE / "grammar2_match.mjs")], capture_output=True, text=True, encoding="utf-8")
print(n.stdout + n.stderr)
print("\n".join(bad) or "own checks: no problems")
print(len(UNITS), "units,", sum(len(u["drills"]) for u in UNITS), "drills,", dict(Counter(u["level"] for u in UNITS)),
      dict(Counter(d["type"] for u in UNITS for d in u["drills"])))
sys.exit(1 if bad or r.returncode or n.returncode else 0)
