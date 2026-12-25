"""Convert the older app's content into this site's formats (SPEC 4.1, 4.2, 4.8).

    python build/convert_existing.py [--force]

Word decks are always rebuilt. data/grammar.json and data/social.json are only
created when missing, because other tools add fields to them; --force replaces them.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT.parent / "fluent-speak" / "data"
SPECIAL = {"Slang & internet English": "slang-old", "Words you looked up": "looked-up"}
DROP = {"section", "keep_photo", "imgs"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def deck_of(section):
    return SPECIAL.get(section) or re.sub(r"[^a-z0-9]+", "-", section.lower()).strip("-")


def convert_word(w):
    out = {k: v for k, v in w.items() if k not in DROP}
    if out["register"] == "old-fashioned":  # not a register in the spec
        out["register"], out["status"] = "literary", "dated"
    out["imgs"] = [f"img/w/{w['id']}_{k}.jpg" if s.get("photo") else None for k, s in enumerate(w["senses"])]
    return out


def main():
    force = "--force" in sys.argv
    decks = {}
    for w in read(SRC / "words.json"):
        decks.setdefault(deck_of(w["section"]), []).append(convert_word(w))
    for deck, words in decks.items():
        write(ROOT / "data" / "words" / f"{deck}.json", words)
    print(f"{sum(map(len, decks.values()))} words in {len(decks)} decks")
    for src, dst in (("grammar.json", "grammar.json"), ("scenarios.json", "social.json")):
        target = ROOT / "data" / dst
        if target.exists() and not force:
            print(f"data/{dst} already exists: left alone (use --force to replace it)")
            continue
        data = read(SRC / src)
        write(target, data)
        print(f"data/{dst}: {len(data)} items")


if __name__ == "__main__":
    main()
