"""Shared helpers for build/checks/readings2_*.py: they write data/staging/readings-2.json.

Passages are cut from the Gutenberg downloads (never typed), so pass their folder:
    py build/checks/readings2_build.py <folder>
"""
import json
from pathlib import Path

import gutenberg_passages as gut

ITEMS = {}
KINDS = {"L": "literal", "I": "inference", "W": "language"}


def rows(s, n):
    out = []
    for line in s.strip().splitlines():
        parts = [p.strip() for p in line.split(" | ")]
        assert len(parts) == n, (len(parts), line)
        out.append(parts)
    return out


def piece(folder, ebook, spec):
    """spec: "[…]" for a cut, or (first words, last words) to copy every paragraph between them."""
    out = []
    ps = gut.paragraphs(folder, ebook)
    at = 0
    for s in spec:
        if isinstance(s, str):
            out.append(s)
            continue
        first, last = s
        i = next(k for k in range(at, len(ps)) if first in ps[k])
        j = next(k for k in range(i, len(ps)) if last in ps[k])
        for k in range(i, j + 1):
            p = ps[k]
            if k == j:
                end = p.index(last) + len(last)
                p = p[:end] + (" […]" if p[end:].strip("”’\" ") else p[end:])
            if k == i and p.index(first) if k == i else 0:
                lead = p[:p.index(first)]
                if lead.strip("“‘\" "):
                    # keep a speaker's name in a play script
                    p = (lead.split(".")[0] + ". " if lead.startswith("LADY") else "") + "[…] " + p[p.index(first):]
            if not p.startswith("Chapter "):
                out.append(p)
        at = i
    # one cut mark is enough: drop a separate "[…]" when a neighbour already carries one
    keep = [p for i, p in enumerate(out) if p != "[…]" or not (out[i - 1].endswith("[…]") or out[i + 1].startswith("[…]"))]
    return "\n\n".join(keep).removeprefix("[…] ")


def add(n, title, author, work, level, context, text, gloss, questions, grammar, retell, ebook=None):
    ITEMS[n] = dict(title=title, author=author, work=work, level=level, context=context, text=text,
                    gloss=gloss, questions=questions, grammar=grammar, retell=retell, ebook=ebook)


def build(folder, target):
    out = []
    for n in sorted(ITEMS):
        x = ITEMS[n]
        item = {"id": f"rd-{n:03}"}
        if n <= 28:
            item["day"] = n
        text = piece(folder, x["ebook"], x["text"]) if x["ebook"] else x["text"].strip()
        src = ({"name": "Project Gutenberg", "page": f"https://www.gutenberg.org/ebooks/{x['ebook']}", "licence": "public domain"}
               if x["ebook"] else {"name": "Fluent 180", "licence": "about"})
        item.update(title=x["title"], author=x["author"], work=x["work"], level=x["level"], words=len(text.split()), source=src,
                    context=x["context"], text=text,
                    glossary=[{"w": a, "meaning": b, "ur": c} for a, b, c in rows(x["gloss"], 3)],
                    questions=[{"kind": KINDS[k], "q": q, "answers": [a.strip() for a in ans.split(";")], "why": why}
                               for k, q, ans, why in rows(x["questions"], 4)],
                    grammar=x["grammar"], retell=x["retell"])
        out.append(item)
    Path(target).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "readings saved")
    for i in out:
        low = i["text"].lower()
        miss = [g["w"] for g in i["glossary"] if g["w"].lower()[:max(4, len(g["w"]) - 3)] not in low]
        kinds = "".join(q["kind"][0] for q in i["questions"])
        print(i["id"], i["words"], len(i["glossary"]), kinds, "NOT IN TEXT: " + ", ".join(miss) if miss else "")
