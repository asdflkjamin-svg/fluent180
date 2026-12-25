"""The short form of listening4_lib.py for li-141 to li-168 (days 71 to 84); merges into build/checks/listening6_work.json."""
import listening4_lib as four
from pathlib import Path

four.OUT = Path(__file__).resolve().parent / "listening6_work.json"
yt, mp3, save, gutenberg = four.yt, four.mp3, four.save, four.gutenberg


def lesson(n, *args, **kw):
    x = four.lesson(n, *args, **kw)
    x["day"] = 71 + (n - 141) // 2
    return x
