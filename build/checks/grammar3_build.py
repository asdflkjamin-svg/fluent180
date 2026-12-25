"""Build and check the last 30 grammar units:  py build/checks/grammar3_build.py [--final]
Writes build/checks/grammar3_work.json; --final also writes data/staging/grammar-3.json, only when everything is clean."""
import importlib
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(encoding="utf-8")
from grammar3_lib import UNITS  # noqa: E402

for p in sorted(HERE.glob("grammar3_[0-9]*.py")):
    importlib.import_module(p.stem)
live = json.loads((ROOT / "data" / "grammar.json").read_text(encoding="utf-8"))
old = {u["id"] for u in live}
groups, cats = {u["group"] for u in live}, {u.get("cat") for u in live}
old_examples = {e.lower() for u in live for e in u["examples"]}
old_prompts = {d["prompt"].lower() for u in live for d in u["drills"]}
bad = [f"{u['id']}: id already used" for u in UNITS if u["id"] in old]
for u in UNITS:
    kinds = Counter(d["type"] for d in u["drills"])
    if u["group"] not in groups or u["cat"] not in cats:
        bad.append(f"{u['id']}: new group or cat")
    if len(u["drills"]) != 12:
        bad.append(f"{u['id']}: {len(u['drills'])} drills")
    if len(kinds) < 3 or set(kinds) - {"fix", "gap", "transform", "choose", "say"}:
        bad.append(f"{u['id']}: kinds {dict(kinds)}")
    if len(u["examples"]) < 6 or not 3 <= len(u["implies"]) <= 5 or "→" not in u["trap"]:
        bad.append(f"{u['id']}: examples, implies or trap")
    if re.search(r"[A-Za-z]{2}", u["ur"]) and "؟" not in u["ur"] and "۔" not in u["ur"]:
        bad.append(f"{u['id']}: ur punctuation")
    bad += [f"{u['id']}: repeated example {e}" for e in u["examples"] if e.lower() in old_examples]
    for t in [u["trap"], *u["rule"], *u["implies"], *u["examples"]] + [d["prompt"] for d in u["drills"]]:
        if t.count("“") != t.count("”") or t.count("(") != t.count(")"):
            bad.append(f"{u['id']}: unbalanced {t}")
    for i, d in enumerate(u["drills"]):
        s = json.dumps(d, ensure_ascii=False)
        if d["prompt"].lower() in old_prompts:
            bad.append(f"{u['id']} drill {i}: prompt already in the live file")
        if d["hint"] or any(c in s for c in ("::", " | ", "//", "{}", "*")) or re.search(r"[{}]", "".join(d.get("answers", []))):
            bad.append(f"{u['id']} drill {i}: leftover markup {s}")
        if d["type"] == "gap" and "___" not in d["prompt"]:
            bad.append(f"{u['id']} drill {i}: no gap")
        if d["type"] == "choose" and (len(d["answers"]) != 1 or len(d["options"]) < 3):
            bad.append(f"{u['id']} drill {i}: needs one right option of three")
work = HERE / "grammar3_work.json"
work.write_text(json.dumps(UNITS, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
with tempfile.TemporaryDirectory() as t:
    copy = Path(t) / "grammar.json"
    copy.write_bytes(work.read_bytes())
    r = subprocess.run([sys.executable, str(ROOT / "build" / "validate.py"), str(copy)], capture_output=True, text=True, encoding="utf-8")
print(r.stdout + r.stderr)
n = subprocess.run(["node", str(HERE / "grammar3_match.mjs"), str(work)], capture_output=True, text=True, encoding="utf-8")
print(n.stdout + n.stderr)
print("\n".join(bad) or "own checks: no problems")
print(len(UNITS), "units,", sum(len(u["drills"]) for u in UNITS), "drills,", dict(Counter(u["level"] for u in UNITS)),
      dict(Counter(d["type"] for u in UNITS for d in u["drills"])))
failed = bool(bad or r.returncode or n.returncode)
if "--final" in sys.argv and not failed and len(UNITS) == 30:
    (ROOT / "data" / "staging" / "grammar-3.json").write_bytes(work.read_bytes())
    print("written: data/staging/grammar-3.json")
sys.exit(1 if failed else 0)
