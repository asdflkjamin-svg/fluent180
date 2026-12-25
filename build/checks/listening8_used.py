"""List lessons already made: media, page, speaker (to avoid reuse)."""
import json,sys,glob
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
R=Path(__file__).resolve().parents[2]
L=json.loads((R/"data/listening.json").read_text(encoding="utf8"))
print(len(L))
for l in L: print(l['id'],l.get('day'),l['accent'],l['level'],l['kind'],l['media'].get('yt') or l['media'].get('url','')[-40:],'|',l['title'],'|',l['source']['name'])
if len(sys.argv)>1: print(json.dumps(L[int(sys.argv[1])],ensure_ascii=False,indent=1))
