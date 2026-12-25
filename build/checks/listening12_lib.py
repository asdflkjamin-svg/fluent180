"""The short form of listening4_lib.py for li-309 to li-336 (days 155 to 168); merges into build/checks/listening12_work.json."""
import listening4_lib as four
from pathlib import Path

four.OUT = Path(__file__).resolve().parent / "listening12_work.json"
yt, mp3, save, gutenberg = four.yt, four.mp3, four.save, four.gutenberg


def lesson(n, *args, **kw):
    x = four.lesson(n, *args, **kw)
    x["day"] = 155 + (n - 309) // 2
    return x
