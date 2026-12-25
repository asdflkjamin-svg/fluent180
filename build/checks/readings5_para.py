"""py build/checks/readings5_para.py <folder> <ebook> <from> <to>   prints paragraphs by number"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import readings5_lib as l
sys.stdout.reconfigure(encoding="utf-8")
a, b = int(sys.argv[3]), int(sys.argv[4])
for i, p in enumerate(l.gut.paragraphs(sys.argv[1], sys.argv[2])[a:b], a):
    print(f"#{i} ({len(p.split())}) {p}\n")
