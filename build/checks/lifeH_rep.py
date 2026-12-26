"""Replace entries: py lifeH_rep.py <topic> < file of blocks  'OLD head @@' then the new block."""
import re,sys
from pathlib import Path
sys.stdin.reconfigure(encoding="utf-8")
p=Path(__file__).with_name(f"lifeH_{sys.argv[1]}.txt"); s=p.read_text(encoding="utf-8")
for part in re.split(r"^@@ ",sys.stdin.read(),flags=re.M)[1:]:
    old,new=part.split("\n",1)
    s,n=re.subn(r"^# "+re.escape(old.strip())+r" \|.*?(?=^# |\Z)",lambda m:new.strip()+"\n\n",s,count=1,flags=re.S|re.M)
    assert n==1,old
p.write_text(s,encoding="utf-8")
