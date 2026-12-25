"""Shared helpers for build/checks/writing2_*.py: they write data/staging/writing-2.json."""
import json
from pathlib import Path

ITEMS = []
T1 = "You should spend about 20 minutes on this task. Write at least 150 words.\n\n"
T2 = "You should spend about 40 minutes on this task. Write at least 250 words.\n\n"
REPORT = ("\n\nSummarise the information by selecting and reporting the main features, and make comparisons where relevant."
          "\n\n(The information is invented for practice.)")
REASONS = "\n\nGive reasons for your answer and include any relevant examples from your own knowledge or experience."
LIMITS = {"ielts-2": (40, 250), "ielts-1-academic": (20, 150), "ielts-1-general": (20, 150)}


def lines(s):
    return [x.strip() for x in s.strip().splitlines() if x.strip()]


def add(kind, title, prompt, plan, phrases, model, checklist, traps, mins=None, least=None, day=None):
    prompt = prompt.strip()
    if kind == "ielts-2":
        prompt = T2 + prompt + REASONS
    elif kind.startswith("ielts-1"):
        prompt = T1 + prompt + (REPORT if kind.endswith("academic") else "")
    a, b = LIMITS.get(kind, (mins, least))
    ITEMS.append(dict(day=day, kind=kind, title=title, prompt=prompt, mins=a, min_words=b, plan=lines(plan),
                      phrases=lines(phrases), model=model.strip(), checklist=lines(checklist), traps=lines(traps)))


def build(target):
    out = []
    for n, x in enumerate(ITEMS, 25):
        item = {"id": f"wr-{n:03}", **x}
        if item["day"] is None:
            del item["day"]
        out.append(item)
        words = len(x["model"].split())
        notes = []
        if not 8 <= len(x["phrases"]) <= 12:
            notes.append("PHRASES")
        if any("→" not in t for t in x["traps"]):
            notes.append("TRAP WITHOUT ARROW")
        if any(" — " not in p for p in x["phrases"]):
            notes.append("PHRASE WITHOUT TONE")
        print(item["id"], x["day"], x["kind"], "model", words, "of", x["min_words"], "phrases", len(x["phrases"]),
              "traps", len(x["traps"]), *notes)
    Path(target).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "tasks saved")
