"""py build/checks/lifeX_build.py FILE.txt [...] [--final]   (@ slug starts a deck; other lines as in lifeA_build.py)
Checks entries, merges each with its deck in lifeX_work/words and validates; --final writes data/staging/lifex-<slug>.json once."""
import glob, json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "build"))
import validate
sys.stdout.reconfigure(encoding="utf-8")
HERE = ROOT / "build" / "checks"; WORK = HERE / "lifeX_work" / "words"; WORK.mkdir(parents=True, exist_ok=True)
KEYS = {"i": "implied", "p": "pattern", "t": "trap", "a": "ask", "h": "hook", "l": "link"}
def slug(t):
    t = re.sub(r"\(.*?\)", "", t.lower()).replace("é", "e").replace("'", "").replace("’", "")
    return "-".join(re.findall(r"[a-z0-9]+", t)[:7])
def parse(path):
    decks, bad, topic, w = {}, [], None, None
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line: continue
        key, rest = line[0], line[1:].strip(); parts = [p.strip() for p in rest.split("|")]
        if len(line) > 1 and line[1] != " ": bad.append(f"line {n}: no space after key: {line[:50]}"); continue
        if key == "@": topic = rest; decks.setdefault(topic, [])
        elif key == "#":
            if len(parts) not in (4, 6): bad.append(f"line {n}: {len(parts)} head fields"); continue
            w = {"id": f"lf-{topic}-{slug(parts[0])}", "word": parts[0]}
            if parts[1]: w["ipa"] = parts[1]
            if parts[2]: w["say"] = parts[2]
            w.update(level=parts[3], register=parts[4] if len(parts) == 6 else "neutral", tone=parts[5] if len(parts) == 6 else "neutral",
                     senses=[], implied="", colls=[], pattern="", trap="", ask="", syn=[], opp=[], link="")
            decks[topic].append(w)
        elif key == "=":
            if len(parts) not in (6, 7) or parts[1] not in ("L", "F"): bad.append(f"line {n}: {len(parts)} sense fields / kind {parts[1:2]}"); continue
            s = {"pos": parts[0], "kind": {"L": "literal", "F": "figurative"}[parts[1]], "gloss": parts[2], "def": parts[3], "ur": parts[4], "ex": parts[5]}
            if len(parts) == 7: s["photo"] = parts[6]
            w["senses"].append(s)
        elif key in KEYS:
            if w.get(KEYS[key]): bad.append(f"line {n}: {KEYS[key]} twice")
            w[KEYS[key]] = rest
        elif key in "co": w["colls" if key == "c" else "opp"] = [x.strip() for x in rest.split(";") if x.strip()]
        elif key == "s":
            for x in rest.split(";"):
                a, _, b = x.partition("="); w["syn"].append({"w": a.strip(), "diff": b.strip()})
        else: bad.append(f"line {n}: unknown key {key!r}")
    return decks, bad
def extra(deck):
    bad = []
    for w in deck:
        ph = bool(w["senses"]) and w["senses"][0]["pos"] == "phrase"
        if not ph and not (w.get("ipa", "").startswith("/") and w.get("ipa", "").endswith("/") and w.get("say")): bad.append(f"{w['id']}: ipa/say")
        if not 3 <= len(w["colls"]) <= 6: bad.append(f"{w['id']}: {len(w['colls'])} colls")
        if len(w["syn"]) > 3 or any(not s["diff"] for s in w["syn"]): bad.append(f"{w['id']}: syn")
        for k in ("implied", "ask", "trap", "pattern"):
            if not w[k]: bad.append(f"{w['id']}: no {k}")
        for s in w["senses"]:
            if re.search(r"[A-Za-z]", s["ur"]): bad.append(f"{w['id']}: Latin in ur")
            if "photo" in s and not 8 <= len(s["photo"].split()) <= 16: bad.append(f"{w['id']}: photo {len(s['photo'].split())} words: {s['photo']}")
            if "photo" not in s and not ph: bad.append(f"NOTE {w['id']}: no photo for '{s['gloss']}'")
    return bad
def main():
    final = "--final" in sys.argv; files = [a for a in sys.argv[1:] if a[0] != "-"]
    old = {}
    for p in glob.glob(str(ROOT / "data/words/life-*.json")): old[Path(p).stem[5:]] = json.load(open(p, encoding="utf-8"))
    allnew = {}
    for p in sorted(HERE.glob("lifeX_*.txt")):
        for t, d in parse(p)[0].items(): allnew.setdefault(t, []).extend(d)
    where = {}
    for src, tag in ((old, ""), (allnew, "+")):
        for t, d in src.items():
            for w in d: where.setdefault(w["word"].lower(), []).append((t + tag, "; ".join(s["gloss"] for s in w["senses"])))
    tot = [0, 0, 0, 0]
    for f in files:
        decks, bad = parse(f)
        for b in bad: print("BAD", b)
        for t, d in decks.items():
            if t not in old: print("BAD no deck", t); continue
            b = extra(d); have = {w["word"].lower() for w in old[t]}
            b += [f"{w['id']}: already in deck" for w in d if w["word"].lower() in have]
            for w in d:
                o = [x for x in where[w["word"].lower()] if x[0] != t + "+"]
                if o: print(f"  clash {t}/{w['word']} ({w['senses'][0]['gloss'] if w['senses'] else ''}): {o}")
            p = WORK / f"life-{t}.json"; p.write_text(json.dumps(old[t] + d, ensure_ascii=False), encoding="utf-8")
            probs, size = validate.validate(p)
            hard = [x for x in b if not x.startswith("NOTE")] + probs
            for x in b + probs: print("  ", x)
            s = sum(len(w["senses"]) for w in d); ph = sum("photo" in x for w in d for x in w["senses"])
            tot[0] += 1; tot[1] += len(d); tot[2] += s; tot[3] += ph
            if final and not hard and not bad:
                out = ROOT / "data/staging" / f"lifex-{t}.json"
                if out.exists(): print("exists", out.name); continue
                out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print("decks %d entries %d senses %d photos %d" % tuple(tot))
main()
