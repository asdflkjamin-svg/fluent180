"""Build data/staging/writing-2.json: py build/checks/writing2_build.py"""
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import writing2_lib as lib  # noqa: E402

for name in ("writing2_a", "writing2_b", "writing2_c"):
    if (HERE / f"{name}.py").exists():
        importlib.import_module(name)
lib.build(HERE.parents[1] / "data/staging/writing-2.json")
