"""Shared helpers for build/checks/grammar2_*.py: they write data/staging/grammar-2.json (run grammar2_build.py).

Drill line:  type | cue :: sentence | answer // answer | why | hint
{a/b} in an answer opens into every version; in a choose drill * marks the right option.
"""
import itertools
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
    f = [x.strip() for x in line.split(" | ")]
    f += [""] * (5 - len(f))
    kind, prompt, answers, why, hint = f
    if "::" in prompt:
        cue, sentence = [x.strip() for x in prompt.split("::", 1)]
        prompt = f"{cue}: “{sentence}”"
    elif kind in CUES and "“" not in prompt:
        prompt = f"{CUES[kind]}: “{prompt}”"
    d = {"type": TYPES[kind], "prompt": prompt}
    if kind == "C":
        options = [x.strip() for x in answers.split(" // ")]
        d["answers"] = [o[1:].strip() for o in options if o.startswith("*")]
        d["options"] = [o.lstrip("*").strip() for o in options]
    elif kind != "S":
        d["answers"] = list(dict.fromkeys(a for x in answers.split(" // ") for a in openup(x)))
    d["why"] = why
    d["hint"] = hint
    return d


def U(ident, group, cat, level, title, rule, implies, examples, trap, ur, drills):
    UNITS.append({"id": ident, "group": group, "cat": cat, "level": level, "title": title, "rule": lines(rule),
                  "implies": lines(implies), "examples": lines(examples), "trap": trap.strip(), "ur": ur.strip(),
                  "drills": [drill(x) for x in lines(drills)]})
