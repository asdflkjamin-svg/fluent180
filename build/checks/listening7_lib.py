"""The short form of listening4_lib.py for li-169 to li-196 (days 85 to 98); merges into build/checks/listening7_work.json."""
import listening4_lib as four
from pathlib import Path

four.OUT = Path(__file__).resolve().parent / "listening7_work.json"
yt, mp3, save, gutenberg = four.yt, four.mp3, four.save, four.gutenberg


def lesson(n, *args, **kw):
    x = four.lesson(n, *args, **kw)
    x["day"] = 85 + (n - 169) // 2
    return x
