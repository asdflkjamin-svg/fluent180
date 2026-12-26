import json,re,sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
R=Path(__file__).resolve().parents[2]
n=lambda s:re.sub(r"[^a-z0-9 ]","",s.lower()).strip()
have={}
for d in("words","staging"):
    for p in (R/"data"/d).glob("life-*.json"):
        for w in json.loads(p.read_text(encoding="utf-8")): have.setdefault(n(w["word"]),[]).append((p.stem[5:],w["senses"][0]["gloss"]))
for p in (R/"build"/"checks").glob("life[LMN]_*.txt"):
    if "cand" in p.name: continue
    for l in p.read_text(encoding="utf-8").splitlines():
        if l.startswith("# "): have.setdefault(n(l[2:].split("|")[0]),[]).append((p.stem,"draft"))
mc={n(x) for l in (R/"build/checks/lifeM_cand.txt").read_text(encoding="utf-8").splitlines() for x in l.split("|")}
for l in sys.stdin:
    k,_,r=l.strip().rpartition(":")
    out=[]
    for x in r.split("|"):
        x=x.strip()
        if n(x) in have: out.append(f"{x}->{have[n(x)]}")
        elif n(x) in mc: out.append(f"{x}->M-cand")
    if out: print(k,"##","; ".join(out))
