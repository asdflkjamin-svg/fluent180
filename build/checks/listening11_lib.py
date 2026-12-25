"""The short form of listening4_lib.py for li-281 to li-308 (days 141 to 154); merges into build/checks/listening11_work.json."""
import listening4_lib as four
from pathlib import Path

four.OUT = Path(__file__).resolve().parent / "listening11_work.json"
yt, mp3, save, gutenberg = four.yt, four.mp3, four.save, four.gutenberg


def lesson(n, *args, **kw):
    x = four.lesson(n, *args, **kw)
    x["day"] = 141 + (n - 281) // 2
    return x
