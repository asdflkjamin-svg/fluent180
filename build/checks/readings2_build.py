"""Build data/staging/readings-2.json: py build/checks/readings2_build.py <folder with Gutenberg .txt files>"""
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import readings2_lib as lib  # noqa: E402

for name in ("readings2_a", "readings2_b", "readings2_c"):
    if (HERE / f"{name}.py").exists():
        importlib.import_module(name)
lib.build(sys.argv[1], HERE.parents[1] / "data/staging/readings-2.json")
