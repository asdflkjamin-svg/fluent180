"""Culture cards cu-291.. (format 4.8). Reads culture3_<group>.txt, interleaves the groups, checks, saves culture3_work.json.
Block: '# kind | title | status | region [| !work] [| !friends]', then lines w/o/l/u/r/t (what, origin, lines split by ' | ', use, react, Urdu).
Usage: py culture3_build.py <scratch dir> [--final]"""
import json, re, subprocess, sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
ROOT = HERE.parent.parent
KEYS = {"w": "what", "o": "origin", "l": "lines", "u": "use", "r": "react", "t": "ur"}


def smart(s):
    s = re.sub(r'(^|[\s(\[/])"', r"\1“", s.strip())
    s = s.replace('"', "”")
    s = re.sub(r"(^|[\s(\[“])'(?=\w)(?!em\b|til\b|cause\b|90s|80s)", r"\1‘", s)
    return s.replace("'", "’").replace("...", "…")


groups, bad = {}, []
for f in sorted(HERE.glob("culture3_?.txt")):
    g = groups[f.stem[-1]] = []
    for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        tag, _, rest = line.partition(" ")
        if tag == "#":
            p = [x.strip() for x in rest.split("|")]
            cur = dict(kind=p[0], title=smart(p[1]), what="", origin="", lines=[], use="", react="", status=p[2], region=p[3],
                       safe={"work": "!work" not in p, "friends": "!friends" not in p}, ur="")
            g.append(cur)
        elif tag in KEYS:
            cur[KEYS[tag]] = [smart(x) for x in rest.split(" | ")] if tag == "l" else smart(rest)
        else:
            bad.append(f"{f.name}:{n} bad tag {tag}")
print({g: len(v) for g, v in groups.items()}, sum(map(len, groups.values())))
rows = [((i + .5) / len(v), g, i) for g, v in groups.items() for i in range(len(v))]
order = [groups[g][i] for _, g, i in sorted(rows)]
final = [{"id": f"cu-{n}", **c} for n, c in enumerate(order, 291)]
(HERE / "culture3_work.json").write_text(json.dumps(final, ensure_ascii=False, indent=1), encoding="utf-8")

old = json.loads((ROOT / "data/culture.json").read_text(encoding="utf-8"))
bad += [t for t, n in Counter(c["title"].lower() for c in old + final).items() if n > 1]
bad += [i for i, n in Counter(c["id"] for c in old + final).items() if n > 1]
if final and set(final[0]) ^ (set(old[0]) - {"day"}):
    bad.append("field names differ from the old file")
for c in final:
    who = f"{c['id']} {c['title']}"
    text = " ".join([c["title"], c["what"], c["origin"], *c["lines"], c["use"], c["react"], c["ur"]])
    if not 3 <= len(c["lines"]) <= 5: bad.append(f"{who}: lines {len(c['lines'])}")
    if re.search(r"[—–]", re.sub(r"\d–\d", "", text)): bad.append(f"{who}: dash")
    if text.count("“") != text.count("”"): bad.append(f"{who}: quotes")
    if "“" not in c["react"]: bad.append(f"{who}: react has no exact words")
    if not re.search(r"[\u0600-\u06ff]", c["ur"]): bad.append(f"{who}: urdu")
    if len(c["what"].split()) < 20: bad.append(f"{who}: what is thin")
    for k, lo in (("origin", 6), ("use", 9), ("react", 9)):
        if len(c[k].split()) < lo: bad.append(f"{who}: {k} is thin")
codes = []
for data in (final, old + final):
    p = Path(sys.argv[1]) / "culture.json"
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "build/validate.py"), str(p)], capture_output=True, text=True, encoding="utf-8")
    codes.append(r.returncode)
    print(r.stdout[-600:], r.stderr[-400:])
print("problems:", len(bad), *bad, sep="\n  ")
for f in ("kind", "status", "region"):
    print(f, Counter(c[f] for c in final).most_common(12))
if "--final" in sys.argv:
    if bad or any(codes) or len(final) != 250:
        sys.exit("NOT written")
    out = ROOT / "data/staging/culture-3.json"
    out.write_text(json.dumps(final, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written", len(final), out)
