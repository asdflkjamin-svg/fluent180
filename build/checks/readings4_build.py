"""py build/checks/readings4_build.py <folder with Gutenberg .txt files> <target.json>  (then checks every passage)"""
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import readings4_lib as lib  # noqa: E402
import gutenberg_passages as gut  # noqa: E402

for name in "abcdefgh":
    if (HERE / f"readings4_{name}.py").exists():
        importlib.import_module(f"readings4_{name}")
order = [t.strip() for t in (HERE / "readings4_order.txt").read_text(encoding="utf-8").splitlines() if t.strip()]
lib.build(sys.argv[1], sys.argv[2], order)
sys.argv = ["", "verify", sys.argv[1], sys.argv[2]]
sys.exit(gut.main())
