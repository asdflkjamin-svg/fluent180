"""Shared helpers for readings5_*.py (rd-135 to rd-180). Titles ending in a key of readings5_text.T are cut from the downloads.
    py build/checks/readings5_lib.py <folder> lengths
"""
import json
import re
import sys
from pathlib import Path

import readings3_lib as three
import gutenberg_passages as gut
import readings2_lib as two
try:
    from readings5_text import T
except ImportError:
    T = {}

_old = gut.paragraphs


def paragraphs(folder, ebook):
    out = []
    for p in _old(folder, ebook):
        p = re.sub(r" ?\{\d+\}", "", p)                      # page numbers of the Seneca edition
        p = p.replace("_", "").replace("folio wing", "following")
        if ebook == "10" or ebook == 10:
            p = re.sub(r"\b\d+:\d+ ", "", p)                    # verse numbers
        p = re.sub(r"^§ [IVXL]+\. ", "", p)                      # section marks in Ruskin
        if p.startswith("[Sidenote") or re.fullmatch(r"[* ]+", p):
            continue
        out.append(p)
    return out


gut.paragraphs = paragraphs


def text_of(folder, title):
    ebook, spec = T[title]
    t = two.piece(folder, ebook, spec)
    return re.sub(r"\[…\]\n\n\[…\] ", "[…]\n\n", t).replace("--", "—")


ITEMS = {}


def add(title, author, work, level, context, gloss, questions, grammar, retell, text=None):
    assert title not in ITEMS, title
    assert (title in T) != bool(text), title
    ITEMS[title] = dict(author=author, work=work, level=level, context=context, gloss=gloss, questions=questions,
                        grammar=grammar, retell=retell, text=text)


def build(folder, target, order, start=135):
    print("NOT WRITTEN YET", [t for t in list(T) + order if t not in ITEMS])
    print("NOT IN ORDER", [t for t in ITEMS if t not in order])
    out, problems, longest = [], 0, 0
    for n, title in enumerate(order, start):
        if title not in ITEMS:
            continue
        x = ITEMS[title]
        ebook = T[title][0] if title in T else None
        text = text_of(folder, title) if ebook else x["text"].strip()
        src = ({"name": "Project Gutenberg", "page": f"https://www.gutenberg.org/ebooks/{ebook}", "licence": "public domain"}
               if ebook else {"name": "Fluent 180", "licence": "about"})
        item = {"id": f"rd-{n:03}", "title": title, "author": x["author"], "work": x["work"], "level": x["level"],
                "words": len(text.split()), "source": src, "context": x["context"], "text": text,
                "glossary": [{"w": a, "meaning": b, "ur": c} for a, b, c in two.rows(x["gloss"], 3)],
                "questions": [{"kind": two.KINDS[k], "q": q, "answers": [a.strip() for a in ans.split(";")], "why": why}
                              for k, q, ans, why in two.rows(x["questions"], 4)],
                "grammar": x["grammar"], "retell": x["retell"]}
        out.append(item)
        low, notes = text.lower().replace("’", "'"), []
        miss = [g["w"] for g in item["glossary"] if g["w"].lower().replace("’", "'")[:max(4, len(g["w"]) - 3)] not in low]
        if miss:
            notes.append("NOT IN TEXT: " + ", ".join(miss))
        lo, hi = (750, 1000) if ebook else (500, 650)
        if not lo <= item["words"] <= hi:
            notes.append("LENGTH")
        if not 12 <= len(item["glossary"]) <= 16:
            notes.append("GLOSSARY")
        if [q["kind"] for q in item["questions"]] != ["literal"] * 2 + ["inference"] * 2 + ["language"] * 3:
            notes.append("KINDS")
        if any(not re.search("[\u0600-\u06ff]", g["ur"]) or re.search("[A-Za-z\u0900-\u097f]", g["ur"]) for g in item["glossary"]):
            notes.append("URDU")
        if any(len(q["answers"]) < 3 for q in item["questions"]):
            notes.append("FEW ANSWERS")
        problems += len(notes)
        notes and print(item["id"], item["level"], item["words"], len(item["glossary"]), title[:40], *notes)
    Path(target).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "readings saved to", target, "notes:", problems)


if __name__ == "__main__":
    for t in T:
        try:
            x = text_of(sys.argv[1], t)
            n = len(x.split())
            print(n, "" if 750 <= n <= 1000 else "<<<<", t, x.count("[…]"))
        except Exception as e:
            print("FAIL", t, repr(e)[:200])
