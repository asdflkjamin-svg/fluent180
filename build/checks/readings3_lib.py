"""Shared helpers for build/checks/readings3_*.py (rd-043 to rd-088).

Reuses the passage cutter of readings2_lib. Footnote marks such as [66] or [A] and section
numbers such as "3. " are removed from the download before cutting and before checking.
    py build/checks/readings3_build.py <folder> <target.json>
"""
import json
import re
from pathlib import Path

import gutenberg_passages as gut
import readings2_lib as two

_paragraphs = gut.paragraphs


def paragraphs(folder, ebook):
    out = []
    for p in _paragraphs(folder, ebook):
        p = re.sub(r"\[(\d+|[A-Z])\]", "", p)
        p = re.sub(r"^\d+\. ", "", p).strip()
        if p and not p.startswith("[Illustration"):
            out.append(p)
    return out


gut.paragraphs = paragraphs
two.gut.paragraphs = paragraphs
ITEMS = []
SEEN = set()


def add(title, author, work, level, context, text, gloss, questions, grammar, retell, ebook=None):
    assert title not in SEEN, title
    SEEN.add(title)
    ITEMS.append(dict(title=title, author=author, work=work, level=level, context=context, text=text, gloss=gloss,
                      questions=questions, grammar=grammar, retell=retell, ebook=ebook))


def build(folder, target, order):
    by = {x["title"]: x for x in ITEMS}
    if order:
        missing = [t for t in order if t not in by]
        extra = [t for t in by if t not in order]
        if missing or extra:
            print("MISSING", missing, "\nEXTRA", extra)
        items = [by[t] for t in order if t in by]
    else:
        items = ITEMS
    out, problems = [], 0
    for n, x in enumerate(items, 43):
        text = two.piece(folder, x["ebook"], x["text"]) if x["ebook"] else x["text"].strip()
        text = re.sub(r"\[…\]\n\n\[…\] ", "[…]\n\n", text)
        src = ({"name": "Project Gutenberg", "page": f"https://www.gutenberg.org/ebooks/{x['ebook']}", "licence": "public domain"}
               if x["ebook"] else {"name": "Fluent 180", "licence": "about"})
        item = {"id": f"rd-{n:03}", "title": x["title"], "author": x["author"], "work": x["work"], "level": x["level"],
                "words": len(text.split()), "source": src, "context": x["context"], "text": text,
                "glossary": [{"w": a, "meaning": b, "ur": c} for a, b, c in two.rows(x["gloss"], 3)],
                "questions": [{"kind": two.KINDS[k], "q": q, "answers": [a.strip() for a in ans.split(";")], "why": why}
                              for k, q, ans, why in two.rows(x["questions"], 4)],
                "grammar": x["grammar"], "retell": x["retell"]}
        out.append(item)
        low, notes = text.lower(), []
        miss = [g["w"] for g in item["glossary"] if g["w"].lower().replace("somebody", "").strip()[:max(4, len(g["w"]) - 3)] not in low]
        if miss:
            notes.append("NOT IN TEXT: " + ", ".join(miss))
        lo, hi = (550, 800) if x["ebook"] else (400, 550)
        if not lo <= item["words"] <= hi:
            notes.append("LENGTH")
        if not 10 <= len(item["glossary"]) <= 14:
            notes.append("GLOSSARY")
        if [q["kind"] for q in item["questions"]] != ["literal"] * 2 + ["inference"] * 2 + ["language"] * 2:
            notes.append("KINDS")
        if any(not re.search("[\u0600-\u06ff]", g["ur"]) or re.search("[A-Za-z\u0900-\u097f]", g["ur"]) for g in item["glossary"]):
            notes.append("URDU")
        if any(len(q["answers"]) < 3 for q in item["questions"]):
            notes.append("FEW ANSWERS")
        problems += len(notes)
        print(item["id"], item["level"], item["words"], len(item["glossary"]), x["title"][:34], *notes)
    Path(target).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "readings saved to", target, "notes:", problems)
