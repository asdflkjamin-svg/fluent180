"""The short form of listening4_lib.py for li-253 to li-280 (days 127 to 140); merges into build/checks/listening10_work.json."""
import listening4_lib as four
from pathlib import Path

four.OUT = Path(__file__).resolve().parent / "listening10_work.json"
yt, mp3, save, gutenberg = four.yt, four.mp3, four.save, four.gutenberg


def lesson(n, *args, **kw):
    x = four.lesson(n, *args, **kw)
    x["day"] = 127 + (n - 253) // 2
    return x
