import json,re
from pathlib import Path
R=Path(__file__).resolve().parents[2]
n=lambda s:re.sub(r"[^a-z0-9 ]","",s.lower()).strip()
have={}
for d in("words","staging"):
    for p in (R/"data"/d).glob("life-*.json"):
        for w in json.loads(p.read_text(encoding="utf-8")): have.setdefault(n(w["word"]),[]).append((p.stem[5:],w["senses"][0]["gloss"]))
for p in (R/"build"/"checks").glob("life[JL]_*.txt"):
    for l in p.read_text(encoding="utf-8").splitlines():
        if l.startswith("# "):
            k=n(l[2:].split("|")[0])
            if k not in have: have[k]=[(p.stem,"draft")]
for w in json.loads((R/"data/words/slang.json").read_text(encoding="utf-8")): have.setdefault(n(w["word"]),[]).append(("slang",w["senses"][0]["gloss"]))
import sys
for l in sys.stdin:
    for x in l.strip().split("|"):
        if n(x) in have: print(x,"->",have[n(x)])
