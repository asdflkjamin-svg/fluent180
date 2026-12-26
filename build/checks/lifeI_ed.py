"""py lifeI_ed.py <topic> < blocks: '-- word' deletes an entry; '@@ word' + block replaces it; '++' + block appends;
'~~ old text => new text' replaces text once."""
import re,sys
from pathlib import Path
sys.stdin.reconfigure(encoding="utf-8")
p=Path(__file__).with_name(f"lifeI_{sys.argv[1]}.txt"); s=p.read_text(encoding="utf-8").rstrip()+"\n\n"
for part in re.split(r"^(?=(?:--|@@|\+\+|~~)(?: |$))",sys.stdin.read(),flags=re.M)[1:]:
    head,_,new=part.partition("\n"); op,arg=head[:2],head[3:].strip()
    if op=="~~":
        a,b=arg.split(" => ") if " => " in arg else (arg.removesuffix(" =>"),"")
        assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
    elif op=="++": s+=new.strip()+"\n\n"
    else:
        s,n=re.subn(r"^# "+re.escape(arg)+r" \|.*?(?=^# |\Z)",lambda m:(new.strip()+"\n\n") if op=="@@" else "",s,count=1,flags=re.S|re.M)
        assert n==1,arg
p.write_text(s,encoding="utf-8")
