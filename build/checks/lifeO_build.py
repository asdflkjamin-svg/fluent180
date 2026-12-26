"""Turn build/checks/lifeO_<slug>.txt (compact notes) into a life-<slug>.json deck.

    py build/checks/lifeO_build.py airport            build in scratch and check
    py build/checks/lifeO_build.py airport --final    also write data/staging/life-airport.json (once)

Lines:  # word | ipa | say | level [| register | tone]
        = pos | L or F | gloss | def | ur | ex [| photo]
        i implied   c a; b; c   p pattern   t trap   a ask
        s word = difference; word = difference   o a; b   h hook   l link   f form = pos = example
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "build"))
import validate  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
WORK = ROOT / "build" / "checks" / "lifeO_work" / "words"
KEYS = {"i": "implied", "p": "pattern", "t": "trap", "a": "ask", "h": "hook", "l": "link"}


def slug(text):
    text = re.sub(r"\(.*?\)", "", text.lower()).replace("é", "e").replace("'", "").replace("’", "")
    return "-".join(re.findall(r"[a-z0-9]+", text)[:7])


def parse(topic):
    out, bad = [], []
    path = ROOT / "build" / "checks" / f"lifeO_{topic}.txt"
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        key, rest = line[0], line[1:].strip()
        if len(line) > 1 and line[1] != " ":
            bad.append(f"line {n}: no space after key: {line[:50]}")
            continue
        parts = [p.strip() for p in rest.split("|")]
        if key == "#":
            if len(parts) == 5:
                parts.append("neutral")
            if len(parts) not in (4, 6):
                bad.append(f"line {n}: {len(parts)} head fields")
                continue
            w = {"id": f"lf-{topic}-{slug(parts[0])}", "word": parts[0]}
            if parts[1]:
                w["ipa"] = parts[1]
            if parts[2]:
                w["say"] = parts[2]
            w.update(level=parts[3], register=parts[4] if len(parts) == 6 else "neutral",
                     tone=parts[5] if len(parts) == 6 else "neutral", senses=[], implied="", colls=[],
                     pattern="", trap="", ask="", syn=[], opp=[], link="")
            out.append(w)
        elif key == "=":
            if len(parts) not in (6, 7) or parts[1] not in "LF":
                bad.append(f"line {n}: {len(parts)} sense fields / kind {parts[1:2]}")
                continue
            s = {"pos": parts[0], "kind": {"L": "literal", "F": "figurative"}[parts[1]],
                 "gloss": parts[2], "def": parts[3], "ur": parts[4], "ex": parts[5]}
            if len(parts) == 7:
                s["photo"] = parts[6]
            w["senses"].append(s)
        elif key in KEYS:
            if w.get(KEYS[key]):
                bad.append(f"line {n}: `{KEYS[key]}` given twice")
            w[KEYS[key]] = rest
        elif key in "co":
            w["colls" if key == "c" else "opp"] = [x.strip() for x in rest.split(";") if x.strip()]
        elif key == "s":
            for x in re.split(r";\s*(?=[^;=]+=)", rest):  # ";" may also stand inside a difference
                a, _, b = x.partition("=")
                w["syn"].append({"w": a.strip(), "diff": b.strip()})
        elif key == "f":
            a, b, c = (x.strip() for x in rest.split("=", 2))
            w.setdefault("family", []).append({"form": a, "pos": b, "ex": c})
        else:
            bad.append(f"line {n}: unknown key {key!r}")
    return out, bad


def extra(deck):
    """Checks for this task that validate.py does not make."""
    bad = []
    phrases = sum(w["senses"][0]["pos"] == "phrase" for w in deck if w["senses"])
    if not 38 <= len(deck) <= 45:
        bad.append(f"{len(deck)} entries")
    if not 9 <= phrases <= 32:
        bad.append(f"{phrases} phrases")
    for w in deck:
        phrase = bool(w["senses"]) and w["senses"][0]["pos"] == "phrase"
        if not phrase and not (w.get("ipa", "").startswith("/") and w.get("ipa", "").endswith("/") and w.get("say")):
            bad.append(f"{w['id']}: ipa/say")
        if w["level"] not in ("A2", "B1", "B2", "C1"):
            bad.append(f"{w['id']}: level {w['level']}")
        if not 3 <= len(w["colls"]) <= 6:
            bad.append(f"{w['id']}: {len(w['colls'])} colls")
        if len(w["syn"]) > 3 or any(not s["diff"] for s in w["syn"]):
            bad.append(f"{w['id']}: syn")
        for name in ("implied", "ask", "trap", "pattern"):
            if not w[name]:
                bad.append(f"{w['id']}: no {name}")
        kinds = [s["kind"] for s in w["senses"]]
        if kinds != sorted(kinds, reverse=True):
            bad.append(f"{w['id']}: figurative before literal")
        for s in w["senses"]:
            if re.search(r"[A-Za-z]", s["ur"]):
                bad.append(f"{w['id']}: Latin letters in ur")
            if "photo" in s and not 8 <= len(s["photo"].split()) <= 16:
                bad.append(f"{w['id']}: photo has {len(s['photo'].split())} words: {s['photo']}")
            if "photo" not in s and not phrase:
                bad.append(f"NOTE {w['id']}: no photo for '{s['gloss']}'")
    others = {}
    for d in ("words", "staging"):
        for p in (ROOT / "data" / d).glob("life-*.json"):
            for w in json.loads(p.read_text(encoding="utf-8")):
                others.setdefault(w["word"].lower(), set()).add((p.stem, w["senses"][0]["gloss"]))
    for p in (ROOT / "build" / "checks").glob("life[LM]_*.txt"):  # drafts of the other writers
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                others.setdefault(line[2:].split("|")[0].strip().lower(), set()).add((p.stem, "draft"))
    for p in WORK.glob("life-*.json"):
        for w in json.loads(p.read_text(encoding="utf-8")):
            others.setdefault(w["word"].lower(), set()).add((p.stem, w["senses"][0]["gloss"]))
    for w in deck:
        for q, g in others.get(w["word"].lower(), ()):
            if q != "life-" + sys.argv[1]:
                bad.append(f"NOTE {w['id']}: also in {q} ({g}); here ({w['senses'][0]['gloss']})")
        if w["senses"][0]["pos"] != "phrase":
            if not re.search(r"[A-Z]{2}|\b[A-Z]\b", w.get("say", "")):
                bad.append(f"{w['id']}: no stressed capitals")
            stem = re.sub(r"[^a-z ]", "", w["word"].lower().replace("-", " ")).split()[0][:3]
            for s in w["senses"]:
                if stem not in s["ex"].lower().replace("-", " "):
                    bad.append(f"NOTE {w['id']}: headword not in example: {s['ex']}")
    return bad


def main():
    topic = sys.argv[1]
    deck, bad = parse(topic)
    bad += extra(deck)
    WORK.mkdir(parents=True, exist_ok=True)
    scratch = WORK / f"life-{topic}.json"
    text = json.dumps(deck, ensure_ascii=False, indent=1)
    scratch.write_text(text, encoding="utf-8")
    problems, size = validate.validate(scratch)
    hard = problems + [b for b in bad if not b.startswith("NOTE")]
    senses = [s for w in deck for s in w["senses"]]
    print(f"{topic}: {size} entries, {len(senses)} senses, {sum('photo' in s for s in senses)} photos, "
          f"{sum(s['pos'] == 'phrase' for s in senses)} phrases, {len(hard)} problems")
    for b in problems + bad:
        print("  ", b)
    ids = {}
    for p in WORK.glob("life-*.json"):
        for w in json.loads(p.read_text(encoding="utf-8")):
            if w["id"] in ids:
                print("   DUPLICATE", w["id"])
                hard.append("dup")
            ids[w["id"]] = p.name
    if "--final" in sys.argv:
        final = ROOT / "data" / "staging" / f"life-{topic}.json"
        if hard:
            print("   not written")
        elif final.exists():
            print("   already exists, not written")
        else:
            final.write_text(text, encoding="utf-8")
            print("   written", final)


main()
