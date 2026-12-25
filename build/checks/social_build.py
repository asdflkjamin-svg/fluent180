"""Merge compact conversation sources into data/social.json without losing existing fields.

  py build/checks/social_build.py add <src.txt>...   merge, save, check
  py build/checks/social_build.py check              check only

Source: a block starts `#id|level` (existing item) or `#id|level|kind|group|title` (new item); then
S scene, R role, G goal, Q prompt (\\n between lines), O opening, P line ~ tone note, W watch,
and model lines written `Name: text`. An existing item's own fields are never overwritten,
except those this script fills (level, opening, phrases, watch, model).
"""
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "data" / "social.json"
FILLED = {"level", "opening", "phrases", "watch", "model"}
ORDER = ["id", "kind", "group", "title", "level", "scene", "role", "goal", "prompt", "prep", "opening", "phrases", "watch", "model"]
SPEAKER = re.compile(r"^([A-Z][\w .’'-]{0,24}):\s+(.+)$")
NAMES = {"S": "scene", "R": "role", "G": "goal", "Q": "prompt", "O": "opening", "W": "watch"}
EXAM = {
    "ielts-1": ("IELTS Part 1: interview", "IELTS Speaking Part 1. The examiner asks short questions about familiar topics.",
                "Answer every question in two or three full sentences and give a reason or an example each time."),
    "ielts-2": ("IELTS Part 2: long turn", "IELTS Speaking Part 2. One minute to plan, then speak for up to two minutes.",
                "Speak for 1–2 minutes without long pauses, covering every bullet point."),
    "ielts-3": ("IELTS Part 3: discussion", "IELTS Speaking Part 3. The examiner asks more abstract questions and expects longer, reasoned answers.",
                "Answer each question for 30–45 seconds: give your opinion, a reason, an example, and one opposing point."),
}


def parse(path):
    out = []
    for n, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            cells = [c.strip() for c in line[1:].split("|")]
            item = {"id": cells[0], "level": int(cells[1]), "phrases": [], "model": []}
            if len(cells) == 5:
                item.update(kind=cells[2], group=cells[3], title=cells[4])
                if cells[2] in EXAM:
                    item["group"], item["scene"], item["goal"] = EXAM[cells[2]]
                    if cells[2] == "ielts-2":
                        item["prep"] = 60
            elif len(cells) != 2:
                sys.exit(f"{path}:{n}: header needs 2 or 5 cells")
            out.append(item)
        elif line[1:2] == " " and line[0] in NAMES:
            out[-1][NAMES[line[0]]] = line[2:].strip().replace("\\n", "\n")
        elif SPEAKER.match(line):
            out[-1]["model"].append(line)
        elif line.startswith("P "):
            text, _, note = line[2:].partition(" ~ ")
            if not note:
                sys.exit(f"{path}:{n}: phrase without a tone note")
            out[-1]["phrases"].append(f"{text.strip()} ({note.strip()})")
        else:
            sys.exit(f"{path}:{n}: cannot read: {line[:60]}")
    return out


def add(paths):
    data = json.loads(FILE.read_text(encoding="utf-8"))
    by = {x["id"]: x for x in data}
    for p in paths:
        for new in parse(p):
            old = by.get(new["id"])
            if old is None:
                if "kind" not in new:
                    sys.exit(f"{new['id']}: unknown id")
                by[new["id"]] = new
                data.append(new)
            else:
                old.update({k: v for k, v in new.items() if k in FILLED or k not in old or old.get("level")})
    data = [{**{k: x[k] for k in ORDER if k in x}, **x} for x in data]
    FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def check():
    data = json.loads(FILE.read_text(encoding="utf-8"))
    bad, lines = [], Counter()
    for x in data:
        i, exam = x["id"], x["kind"].startswith("ielts")
        if not x.get("model"):
            bad.append(f"{i}: not completed")
            continue
        for k in ("scene", "goal", "opening", "watch") + (("prompt",) if exam else ("role",)):
            if not x.get(k):
                bad.append(f"{i}: no {k}")
        if not 8 <= len(x["phrases"]) <= 12:
            bad.append(f"{i}: {len(x['phrases'])} phrases")
        if not 8 <= len(x["model"]) <= 12:
            bad.append(f"{i}: {len(x['model'])} model lines")
        if any(not re.search(r"[^)] \([^()]+\)$", p) for p in x["phrases"]):
            bad.append(f"{i}: brackets in a phrase")
        lines.update(set(p.rsplit(" (", 1)[0] for p in x["phrases"]))
        who = {SPEAKER.match(m)[1] for m in x["model"]}
        if "You" not in who or (len(who) < 2 and x["kind"] != "ielts-2"):
            bad.append(f"{i}: speakers {who}")
        if x["kind"] == "roleplay" or x["kind"] == "smalltalk":
            partner = re.split(r"[,.(]| who ", x["role"])[0].strip()
            if partner not in who:
                bad.append(f"{i}: partner {partner!r} is not in the model {who}")
    bad += [f"phrase used {n} times: {p}" for p, n in lines.items() if n > 2]
    groups = defaultdict(list)
    for x in data:
        groups[x["group"]].append(x.get("level"))
    print(len(data), "items", dict(Counter(x["kind"] for x in data)), len(bad), "problems")
    for b in bad[:30]:
        print("  ", b)
    if len(sys.argv) == 2:
        for g, ls in groups.items():
            print("  ", g, ls)
    return bad


if __name__ == "__main__":
    if sys.argv[1] == "add":
        add(sys.argv[2:])
    sys.exit(bool(check()))
