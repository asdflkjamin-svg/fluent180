"""py build/checks/readings5_show.py <folder> <ebook> "<words in first paragraph>" <words to print> [skip]   prints cleaned paragraphs with a running word count"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import readings5_lib as lib
sys.stdout.reconfigure(encoding="utf-8")
ps = lib.gut.paragraphs(sys.argv[1], sys.argv[2])
hits = [i for i, p in enumerate(ps) if sys.argv[3].lower() in p.lower()]
print("#####", sys.argv[2], len(hits), "hits", hits[:20])
if hits:
    n = 0
    for p in ps[hits[int(sys.argv[5]) if len(sys.argv) > 5 else 0]:]:
        n += len(p.split())
        print(f"[{n}] {p}\n")
        if n > int(sys.argv[4]):
            break
