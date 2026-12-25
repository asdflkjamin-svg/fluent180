"""py build/checks/readings3_build.py <folder with Gutenberg .txt files> <target.json>  (then checks every passage)"""
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gutenberg_passages as gut  # noqa: E402
import readings3_lib as lib  # noqa: E402

for name in "abcdefg":
    if (HERE / f"readings3_{name}.py").exists():
        importlib.import_module(f"readings3_{name}")
order = HERE / "readings3_order.txt"
lib.build(sys.argv[1], sys.argv[2], order.read_text(encoding="utf-8-sig").split("\n") if order.exists() else None)
sys.argv = ["", "verify", sys.argv[1], sys.argv[2]]
sys.exit(gut.main())
