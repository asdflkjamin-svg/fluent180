"""lifeM_ed.py <topic> <editfile>: blocks '@ old headword' (replace) or '@+ headword' (insert after) or '@~ old text => new text'."""
import re,sys
from pathlib import Path
R=Path(__file__).resolve().parent
p=R/f"lifeM_{sys.argv[1]}.txt"; s=p.read_text(encoding="utf-8")
E=sys.stdin.buffer.read().decode("utf-8")
def split(s): return [b.strip() for b in re.split(r"(?m)^(?=# )",s) if b.strip()]
bl=split(s); head=lambda b:b[2:].split("|")[0].strip()
for e in re.split(r"(?m)^(?=@)",E):
    if not e.strip(): continue
    l,_,body=e.partition("\n")
    if l.startswith("@~"):
        a,b=l[2:].split("=>"); a=a.strip(); b=b.strip()
        n=sum(x.count(a) for x in bl)
        if n!=1: print("BAD",n,a)
        bl=[x.replace(a,b) for x in bl]; continue
    k=l.lstrip("@+ ").strip(); i=[j for j,x in enumerate(bl) if head(x)==k]
    if len(i)!=1: print("BAD head",k); continue
    if l.startswith("@+"): bl[i[0]+1:i[0]+1]=split(body)
    else: bl[i[0]:i[0]+1]=split(body)
p.write_text("\n\n".join(bl)+"\n",encoding="utf-8")
