"""Prints which candidate words are free, and near relatives already taught.  py build/checks/more4_have.py <file with words separated by ; or newline>"""
import re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).parent))
from more_pool import existing
have = existing(); out = []
for w in dict.fromkeys(x.strip().lower() for x in re.split(r"[;\n]", Path(sys.argv[1]).read_text(encoding="utf-8")) if x.strip()):
    us = {w, w.replace("ise", "ize"), w.replace("our", "or"), w.replace("-", " "), w.replace("-", "")}
    if us & have: continue
    n = max(4, min(len(w) - 2, 6)); near = sorted(h for h in have if " " not in h and h[:n] == w[:n])[:3]
    out.append(w + (f" ~{','.join(near)}" if near else ""))
print(len(out)); print("; ".join(out))
