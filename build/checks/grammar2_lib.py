"""Shared helpers for build/checks/grammar2_*.py: they write data/staging/grammar-2.json (run grammar2_build.py).

Drill line:  type | cue :: sentence | answer // answer | why | hint
{a/b} in an answer opens into every version; in a choose drill * marks the right option.
"""
import itertools
import random
import re

UNITS = []
TYPES = {"F": "fix", "G": "gap", "T": "transform", "C": "choose", "S": "say"}
CUES = {"F": "Say it correctly", "G": "Fill the gap"}


def lines(s):
    return [x.strip() for x in s.strip().splitlines() if x.strip()]


def openup(s):
    parts = re.split(r"\{([^}]*)\}", s)
    for i in range(1, len(parts), 2):
        parts[i] = parts[i].split("/")
    combos = itertools.product(*[p if isinstance(p, list) else [p] for p in parts])
    return [re.sub(r" +", " ", "".join(c)).strip() for c in combos]


def drill(line):
    f = [x.strip() for x in line.split("|")]
    f += [""] * (5 - len(f))
    kind, prompt, answers, why, hint = f
    if "::" in prompt or (kind in CUES and "“" not in prompt):
        cue, sentence = [x.strip() for x in prompt.split("::", 1)] if "::" in prompt else (CUES[kind], prompt)
        # The app takes the first “…” as the sentence, so inner quotes are single and a last (note) goes outside.
        cue, sentence = [x.replace("“", "‘").replace("”", "’") for x in (cue, sentence)]
        note = re.search(r"\s*(\([^()]*\))$", sentence)
        if note:
            sentence = sentence[:note.start()]
        prompt = f"{cue}: “{sentence}”" + (f" {note.group(1)}" if note else "")
    d = {"type": TYPES[kind], "prompt": prompt}
    if kind == "C":
        options = [x.strip() for x in answers.split(" // ")]
        d["answers"] = [o[1:].strip() for o in options if o.startswith("*")]
        d["options"] = [o.lstrip("*").strip() for o in options]
        random.Random(prompt).shuffle(d["options"])  # the same order on every build
    elif kind != "S":
        d["answers"] = list(dict.fromkeys(a for x in answers.split(" // ") for a in openup(x)))
    d["why"] = why
    d["hint"] = hint
    return d


def U(ident, group, cat, level, title, rule, implies, examples, trap, ur, drills):
    UNITS.append({"id": ident, "group": group, "cat": cat, "level": level, "title": title, "rule": lines(rule),
                  "implies": lines(implies), "examples": lines(examples), "trap": trap.strip(), "ur": ur.strip(),
                  "drills": [drill(x) for x in lines(drills)]})
