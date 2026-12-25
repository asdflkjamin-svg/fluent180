"""py build/checks/readings5_build.py <folder with Gutenberg .txt files> <target.json>  (then checks every passage)"""
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import readings5_lib as lib  # noqa: E402
import gutenberg_passages as gut  # noqa: E402

for name in "abcdefghij":
    if (HERE / f"readings5_{name}.py").exists():
        importlib.import_module(f"readings5_{name}")
order = [t.strip() for t in (HERE / "readings5_order.txt").read_text(encoding="utf-8").splitlines() if t.strip()]
lib.build(sys.argv[1], sys.argv[2], order)
sys.argv = ["", "verify", sys.argv[1], sys.argv[2]]
sys.exit(gut.main())
