"""Build the daily-life decks of batch B from compact text.

    py build/checks/lifeB_build.py <slug>          scratch build + validation
    py build/checks/lifeB_build.py <slug> --final  also write data/staging (once only)

Source lifeB_<slug>.txt, one block per entry:
    # word | ipa | say | level | register | tone     (last two optional; `# sentence | | | B1` for phrases)
    = pos | l or f | gloss | def | ur | ex | photo   (photo optional; one line per sense)
    i: implied   c: colls ;   p: pattern   t: trap   a: ask   s: w = diff ;   o: opp ;   h: hook   k: link
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "build"))
sys.stdout.reconfigure(encoding="utf-8")
from validate import validate  # noqa: E402

KEYS = {"i": "implied", "c": "colls", "p": "pattern", "t": "trap", "a": "ask", "s": "syn", "o": "opp", "h": "hook", "k": "link"}


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", re.sub(r"['’]", "", text.lower()).replace("é", "e")).strip("-")
    return "-".join(s.split("-")[:7])


def split(text, sep=";"):
    return [x.strip() for x in text.split(sep) if x.strip()]


def parse(topic):
    out, notes, e = [], [], None
    for n, line in enumerate((HERE / f"lifeB_{topic}.txt").read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        head, rest = line[:2].strip(), line[2:].strip()
        if head == "#":
            f = [x.strip() for x in rest.split("|")] + [""] * 6
            e = {"id": f"lf-{topic}-{slug(f[0])}", "word": f[0]}
            if f[1]:
                e["ipa"], e["say"] = f[1], f[2]
            e.update(level=f[3], register=f[4] or "neutral", tone=f[5] or "neutral", senses=[])
            out.append(e)
        elif head == "=":
            f = [x.strip() for x in rest.split("|")]
            if len(f) not in (6, 7) or f[1] not in "lf":
                notes.append(f"line {n}: sense has {len(f)} fields")
                continue
            s = {"pos": f[0], "kind": "literal" if f[1] == "l" else "figurative", "gloss": f[2], "def": f[3], "ur": f[4], "ex": f[5]}
            if len(f) == 7 and f[6]:
                s["photo"] = f[6]
                if not 8 <= len(f[6].split()) <= 16:
                    notes.append(f"line {n}: photo has {len(f[6].split())} words")
            elif f[0] != "phrase":
                notes.append(f"line {n}: (info) no photo for {e['word']}")
            e["senses"].append(s)
        elif len(head) == 2 and head[1] == ":" and head[0] in KEYS:
            k = KEYS[head[0]]
            if k in e:
                notes.append(f"line {n}: {k} twice")
            if k in ("colls", "opp"):
                e[k] = split(rest)
            elif k == "syn":
                e[k] = []
                for x in split(rest):
                    if "=" not in x:
                        notes.append(f"line {n}: syn without '='")
                        continue
                    w, d = x.split("=", 1)
                    e[k].append({"w": w.strip(), "diff": d.strip()})
            else:
                e[k] = rest
        else:
            notes.append(f"line {n}: not understood: {line[:50]}")
    for e in out:
        phrase = e["senses"] and e["senses"][0]["pos"] == "phrase"
        for k in ("implied", "colls", "pattern", "trap", "ask"):
            if not e.get(k):
                notes.append(f"{e['word']}: no {k}")
        if not 3 <= len(e.get("colls", [])) <= 6:
            notes.append(f"{e['word']}: {len(e.get('colls', []))} colls")
        if len(e.get("syn", [])) > 3:
            notes.append(f"{e['word']}: too many syn")
        if not phrase and not e.get("ipa"):
            notes.append(f"{e['word']}: no ipa")
        if e.get("say") and not re.search(r"[A-Z]{2}|\b[A-Z]\b", e["say"]):
            notes.append(f"{e['word']}: no stressed capitals")
        if e["level"] not in ("A2", "B1", "B2", "C1"):
            notes.append(f"{e['word']}: level {e['level']}")
        stem = re.sub(r"[^a-z ]", "", e["word"].lower().replace("-", " ")).split()[0][:4]
        if not phrase:
            for s in e["senses"]:
                if stem not in s["ex"].lower():
                    notes.append(f"{e['word']}: headword not in example: {s['ex']}")
        for s in e["senses"]:
            if re.search(r"[A-Za-z]", s["ur"]):
                notes.append(f"{e['word']}: Latin letters in Urdu")
    return out, notes


def main():
    topic = sys.argv[1]
    data, notes = parse(topic)
    work = HERE / "lifeB_work" / "words"
    work.mkdir(parents=True, exist_ok=True)
    path = work / f"life-{topic}.json"
    text = json.dumps(data, ensure_ascii=False, indent=1)
    path.write_text(text, encoding="utf-8")
    problems, _ = validate(path)
    phrases = sum(e["senses"][0]["pos"] == "phrase" for e in data)
    print(f"{topic}: {len(data)} entries ({phrases} phrases), {sum(len(e['senses']) for e in data)} senses, "
          f"{sum('photo' in s for e in data for s in e['senses'])} photos, {len(problems)} problems")
    print("\n".join(problems + notes))
    hard = [x for x in notes if "(info)" not in x]
    if "--final" in sys.argv:
        if problems or hard or not 38 <= len(data) <= 45:
            sys.exit("not written: fix the lines above first")
        target = ROOT / "data" / "staging" / f"life-{topic}.json"
        with open(target, "x", encoding="utf-8", newline="\n") as f:  # "x": never overwrite
            f.write(text)
        print("written", target)


if __name__ == "__main__":
    main()
