"""Compare each quoted line with captions and speech recognition: py scenes7_quotes.py SCRATCHDIR"""
import re, sys, glob, difflib
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
import scenes7_a, scenes7_b, scenes7_c, scenes7_d, scenes7_e, scenes7_f
D = Path(sys.argv[1])
def words(t): return re.findall(r"[a-z0-9']+", t.lower().replace("’","'").replace("‘"," "))
hear = {}
for f in ("hear1.txt","hear2.txt"):
    if (D/f).exists():
        for part in re.split(r"^#### ", (D/f).read_text(encoding="utf-8"), flags=re.M)[1:]:
            h, _, b = part.partition("\n"); hear.setdefault(h.split()[0].split("@")[0], "")
            hear[h.split()[0].split("@")[0]] += b
def clean(t): return words(re.sub(r"^\s*[\d.]+ ", " ", t, flags=re.M))
for m in (scenes7_a, scenes7_b, scenes7_c, scenes7_d, scenes7_e, scenes7_f):
    for s in m.SCENES:
        y = s["media"]["yt"]; c = D/"cap"/f"{y}.txt"
        src = {"cap": clean(c.read_text(encoding="utf-8")) if c.exists() else [], "ear": clean(hear.get(y,""))}
        print(s["id"], y, s["work"][:40], {k: len(v) for k, v in src.items()})
        for l in s["lines"]:
            q = words(l["line"]); best = (0, "", "")
            for k, v in src.items():
                n = len(q)
                for i in range(0, max(1, len(v)-n+4)):
                    w = v[i:i+n+3]
                    r = sum(b.size for b in difflib.SequenceMatcher(None, q, w, autojunk=False).get_matching_blocks())/max(1,n)
                    if r > best[0]: best = (r, k, " ".join(w))
            if best[0] < .93: print(f"   {best[0]:.2f} {l['line']}\n        {best[1]}: {best[2]}")
