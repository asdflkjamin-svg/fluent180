"""py lifeN_edit.py topic < edits : each block '# old head' to replace is given as '@ old head' (or '@ +' to insert before first phrase; '@ - head' delete) followed by the new block."""
import sys,re
from pathlib import Path
sys.stdin.reconfigure(encoding="utf-8")
p=Path(__file__).parent/f"lifeN_{sys.argv[1]}.txt"
B=[b.strip() for b in re.split(r"\n\s*\n",p.read_text(encoding="utf-8")) if b.strip()]
head=lambda b:b[2:].split("|")[0].strip()
for e in re.split(r"(?m)^@ ",sys.stdin.read())[1:]:
    k,_,new=e.partition("\n"); k=k.strip(); new=new.strip()
    if k=="+":
        i=next(i for i,b in enumerate(B) if "\n= phrase" in b); B.insert(i,new); continue
    d=k.startswith("- "); k=k[2:] if d else k
    i=[i for i,b in enumerate(B) if head(b)==k]
    if len(i)!=1: print("NOT FOUND",k); continue
    if d: B.pop(i[0])
    else: B[i[0]]=new
# literal senses first
B=[b.strip() for b in re.split(r"\n\s*\n","\n\n".join(B)) if b.strip()]
for i,b in enumerate(B):
    L=b.split("\n"); s=[x for x in L if x.startswith("= ")]
    t=sorted(s,key=lambda x:x.split("|")[1].strip()!="L")
    if s!=t:
        it=iter(t); B[i]="\n".join(next(it) if x.startswith("= ") else x for x in L); print("reordered",head(b))
p.write_text("\n\n".join(B)+"\n",encoding="utf-8")
