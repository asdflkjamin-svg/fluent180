import json,re,sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
R=Path(__file__).resolve().parents[2]
n=lambda s:re.sub(r"[^a-z0-9 ]","",s.lower().replace("-"," ")).strip()
have=set()
for d in("words","staging"):
    for p in (R/"data"/d).glob("life-*.json"):
        for w in json.loads(p.read_text(encoding="utf-8")):
            have.add(n(w["word"])); have|={n(s["w"]) for s in w.get("syn",[])}
heads={p.stem[5:] for d in("words","staging") for p in (R/"data"/d).glob("life-*.json")}
for l in sys.stdin:
    k,_,r=l.strip().partition(":")
    if not k: continue
    out=[x.strip() for x in r.split("|") if n(x) not in have]
    print(f"- **{k}**"+("" if k in heads else " (NO DECK)")+": "+", ".join(out[:15]))
