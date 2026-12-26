"""py build/checks/lifeC_patch.py <topic> < patch : lines OLD ==> NEW; block replacement: @@start-of-head ... (new block) @@end"""
import sys,re
from pathlib import Path
sys.stdin.reconfigure(encoding="utf-8")
p=Path(__file__).parent/f"lifeC_{sys.argv[1]}.txt"
t=p.read_text(encoding="utf-8")
src=sys.stdin.read()
for m in re.finditer(r"^@@(.*?)\n(.*?)^@@end\s*$",src,re.S|re.M):
    head="# "+m[1].strip()
    if m[1].strip()=="ADD":
        t=t.rstrip()+"\n\n"+m[2].strip()+"\n"; continue
    i=t.index(head); j=t.find("\n# ",i+2); j=len(t) if j<0 else j+1
    t=t[:i]+m[2].strip()+"\n\n"+t[j:]
src=re.sub(r"^@@(.*?)\n(.*?)^@@end\s*$","",src,flags=re.S|re.M)
for line in src.splitlines():
    if "==>" in line:
        a,b=(x.strip() for x in line.split("==>",1))
        assert t.count(a)==1,(t.count(a),a)
        t=t.replace(a,b)
p.write_text(t,encoding="utf-8",newline="\n")
