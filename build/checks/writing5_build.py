"""py build/checks/writing5_build.py <target.json>   builds wr-139 to wr-180 with the helpers of writing2_lib"""
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import writing2_lib as lib  # noqa: E402

for name in "abcdef":
    if (HERE / f"writing5_{name}.py").exists():
        importlib.import_module(f"writing5_{name}")
out = []
for n, x in enumerate(lib.ITEMS, 139):
    x = dict(x)
    x.pop("day")
    out.append({"id": f"wr-{n:03}", **x})
    words = len(x["model"].split())
    notes = []
    if not 8 <= len(x["phrases"]) <= 12:
        notes.append("PHRASES")
    if any("→" not in t for t in x["traps"]):
        notes.append("TRAP WITHOUT ARROW")
    if any(" — " not in p for p in x["phrases"]):
        notes.append("PHRASE WITHOUT TONE")
    if len(x["plan"]) < 5 or len(x["checklist"]) < 5 or len(x["traps"]) < 5:
        notes.append("SHORT LISTS")
    top = {"ielts-2": 340 if x["mins"] < 60 else 600, "ielts-1-academic": 220, "ielts-1-general": 235}.get(x["kind"], 999)
    if not x["min_words"] <= words <= top:
        notes.append("MODEL LENGTH")
    notes and print(out[-1]["id"], x["kind"], x["title"][:40], words, "of", x["min_words"], len(x["phrases"]), len(x["traps"]), *notes)
Path(sys.argv[1]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(out), "tasks saved")
