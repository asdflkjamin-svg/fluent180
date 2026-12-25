"""Stricter checks than validate.py for readings.json, writing.json and pron.json.

    python build/checks/check_skills.py
"""
import json
import re
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"
URDU = re.compile(r"[\u0600-\u06ff]")


def load(name):
    p = DATA / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def readings(bad):
    items = load("readings")
    for x in items:
        i, n = x["id"], len(x["text"].split())
        low, high = (350, 500) if x["source"]["licence"] == "about" else (450, 710)
        if not low <= n <= high:
            bad(i, f"text has {n} words")
        if x["words"] != n:
            bad(i, f"words says {x['words']}, text has {n}")
        if not 10 <= len(x["glossary"]) <= 14:
            bad(i, f"{len(x['glossary'])} glossary items")
        if len(x["questions"]) != 6:
            bad(i, f"{len(x['questions'])} questions")
        low_text = x["text"].lower().replace("’", "'")
        for g in x["glossary"]:
            stem = g["w"].lower().split()[0]
            stem = stem[:max(3, len(stem) - 2)]
            if stem not in low_text:
                bad(i, f"glossary word not in the text: {g['w']}")
    return items


def writing(bad):
    items = load("writing")
    for x in items:
        i, n = x["id"], len(x["model"].split())
        if not 8 <= len(x["phrases"]) <= 12:
            bad(i, f"{len(x['phrases'])} phrases")
        if x["kind"] == "ielts-2" and not 250 <= n <= 340:
            bad(i, f"model has {n} words")
        if x["kind"].startswith("ielts-1") and not 150 <= n <= 220:
            bad(i, f"model has {n} words")
        if n < x["min_words"]:
            bad(i, f"model has {n} words, minimum {x['min_words']}")
        if any("→" not in t for t in x["traps"]):
            bad(i, "a trap has no wrong → right")
        if any("—" not in p for p in x["phrases"]):
            bad(i, "a phrase has no tone note")
    return items


def pron(bad):
    items = load("pron")
    for x in items:
        i = x["id"]
        for name, least in (("words", 12), ("pairs", 8), ("sentences", 6)):
            if len(x.get(name, [])) < least:
                bad(i, f"{len(x.get(name, []))} {name}, need {least}")
        if not x.get("twister"):
            bad(i, "no twister")
        spoken = [[re.sub(r"\s*\([^)]*\)", "", w).strip() for w in p] for p in x["pairs"]]
        for a, b in spoken:
            if a == b:
                bad(i, f"pair sounds the same to the speech voice: {a}")
        if len({tuple(p) for p in x["pairs"]}) != len(x["pairs"]) or len(set(x["words"])) != len(x["words"]):
            bad(i, "a word or pair appears twice")
    return items


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    problems = []
    for name, fn, want in (("readings", readings, 20), ("writing", writing, 24), ("pron", pron, 24)):
        items = fn(lambda i, m, name=name: problems.append(f"{name} {i}: {m}"))
        days = sorted(x["day"] for x in items if x.get("day"))
        if len(items) != want:
            problems.append(f"{name}: {len(items)} items, want {want}")
        if days != list(range(1, 15)):
            problems.append(f"{name}: pinned days are {days}")
        print(name, len(items), "items")
    print("\n".join(problems) or "no problems")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
