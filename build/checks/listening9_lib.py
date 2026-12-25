"""The short form of listening4_lib.py for li-225 to li-252 (days 113 to 126); merges into build/checks/listening9_work.json."""
import listening4_lib as four
from pathlib import Path

four.OUT = Path(__file__).resolve().parent / "listening9_work.json"
yt, mp3, save, gutenberg = four.yt, four.mp3, four.save, four.gutenberg


def lesson(n, *args, **kw):
    x = four.lesson(n, *args, **kw)
    x["day"] = 113 + (n - 225) // 2
    return x
