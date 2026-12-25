"""Remove from slang-old.json the six items that slang.json now explains better. Safe to run again.

    python build/tidy_slang.py     (then run build/make_days.py)
"""
import json
from pathlib import Path

DECKS = Path(__file__).resolve().parent.parent / "data" / "words"
REPEATED = {"bae", "brat", "i'm dead", "no notes", "pookie", "twin"}

old = json.loads((DECKS / "slang-old.json").read_text(encoding="utf-8"))
now = {part.strip().lower() for w in json.loads((DECKS / "slang.json").read_text(encoding="utf-8")) for part in w["word"].split("/")}
assert REPEATED <= now, f"not in slang.json: {REPEATED - now}"
gone = [w["word"] for w in old if w["word"].lower() in REPEATED]
if gone:
    keep = [w for w in old if w["word"] not in gone]
    (DECKS / "slang-old.json").write_text(json.dumps(keep, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
print(f"removed {len(gone)}: {', '.join(gone)}")
