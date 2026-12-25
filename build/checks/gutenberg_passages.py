"""Cut passages out of downloaded Project Gutenberg texts and check them.

    py build/checks/gutenberg_passages.py show <folder> <ebook> "<start words>" <paragraphs>
    py build/checks/gutenberg_passages.py verify <folder> data/staging/readings-2.json

<folder> holds the plain-text downloads as <ebook number>.txt. `verify` requires every
paragraph of every public-domain reading to be found, word for word, in the download.
A reading may skip text only between paragraphs, or where it prints " … " in square brackets.
"""
import json
import re
import sys
from pathlib import Path


def paragraphs(folder, ebook):
    raw = (Path(folder) / f"{ebook}.txt").read_text(encoding="utf-8-sig").replace("\r", "")
    raw = raw.split("*** START OF", 1)[-1].split("*** END OF", 1)[0]
    return [" ".join(p.split()) for p in re.split(r"\n\s*\n", raw) if p.strip()]


def plain(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower().replace("_", "").replace("’", "").replace("‘", "").replace("'", "")).strip()


def main():
    cmd, folder = sys.argv[1:3]
    if cmd == "show":
        ps = paragraphs(folder, sys.argv[3])
        at = next(i for i, p in enumerate(ps) if sys.argv[4] in p)
        total = 0
        for p in ps[at:at + int(sys.argv[5])]:
            total += len(p.split())
            print(f"[{total}] {p}\n")
        return 0
    bad = 0
    for x in json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")):
        if x["source"]["licence"] != "public domain":
            continue
        ebook = x["source"]["page"].rsplit("/", 1)[-1]
        whole = plain(" ".join(paragraphs(folder, ebook)))
        ps = [q for p in x["text"].split("\n\n") for q in p.split("[…]")]
        last = 0
        for p in ps:
            at = whole.find(plain(p), last)
            if at < 0:
                bad += 1
                print(f"{x['id']}: NOT FOUND in order: {p[:80]}")
            else:
                last = at
        print(f"{x['id']}: {len(ps)} paragraphs checked against ebook {ebook}")
    print("problems:", bad)
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
