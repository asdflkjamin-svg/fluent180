"""Compact view of caption files: py scenes7_show.py DIR ID... (lines joined, a timestamp every ~15 s)"""
import sys,re
sys.stdout.reconfigure(encoding="utf-8")
for v in sys.argv[2:]:
    last=-99; out=[]
    for l in open(f"{sys.argv[1]}/{v}.txt",encoding="utf-8"):
        l=l.rstrip("\n")
        m=re.match(r"(\d+) (.*)",l)
        if not m: out.append(l+"\n") if l else None; continue
        t=int(m[1])
        if t-last>=15: out.append(f"[{t}]"); last=t
        out.append(m[2])
    print(" ".join(out)[:int(4200)]); print()
