"""The short form of listening4_lib.py for li-197 to li-224 (days 99 to 112); merges into build/checks/listening8_work.json."""
import listening4_lib as four
from pathlib import Path

four.OUT = Path(__file__).resolve().parent / "listening8_work.json"
yt, mp3, save, gutenberg = four.yt, four.mp3, four.save, four.gutenberg


def lesson(n, *args, **kw):
    x = four.lesson(n, *args, **kw)
    x["day"] = 99 + (n - 197) // 2
    return x
