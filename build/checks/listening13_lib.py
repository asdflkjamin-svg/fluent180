"""The short form of listening4_lib.py for li-337 to li-360 (days 169 to 180); merges into build/checks/listening13_work.json."""
import listening4_lib as four
from pathlib import Path

four.OUT = Path(__file__).resolve().parent / "listening13_work.json"
yt, mp3, save, gutenberg = four.yt, four.mp3, four.save, four.gutenberg


def lesson(n, *args, **kw):
    x = four.lesson(n, *args, **kw)
    x["day"] = 169 + (n - 337) // 2
    return x
