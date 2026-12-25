"""Write data/staging/scenes-3.json (sc-041 to sc-060) from scenes3_a.py, scenes3_b.py and scenes3_c.py.

    py build/checks/scenes3_build.py
"""
import importlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
found = []
for part in "abc":
    if (Path(__file__).parent / f"scenes3_{part}.py").exists():
        found += importlib.import_module(f"scenes3_{part}").SCENES
found.sort(key=lambda s: s["id"])
(ROOT / "data/staging/scenes-3.json").write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(len(found), "scenes:", found[0]["id"], "to", found[-1]["id"])
