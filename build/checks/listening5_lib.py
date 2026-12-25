"""The short form of listening4_lib.py for li-113 to li-140 (days 57 to 70); merges into build/checks/listening5_work.json."""
import listening4_lib as four
from pathlib import Path

four.OUT = Path(__file__).resolve().parent / "listening5_work.json"
yt, mp3, save, gutenberg = four.yt, four.mp3, four.save, four.gutenberg


def lesson(n, *args, **kw):
    x = four.lesson(n, *args, **kw)
    x["day"] = 57 + (n - 113) // 2
    return x
