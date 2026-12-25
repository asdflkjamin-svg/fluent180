"""Shadow lines of the link-only lessons that are not found in the captions of the clip: py listening11_quotes.py CAPDIR"""
import glob, json, re, sys
from difflib import SequenceMatcher
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
norm = lambda s: re.sub(r"[^a-z0-9]+", " ", re.sub(r"['’‘]", "", s.lower())).split()
for x in json.loads((Path(__file__).parent/"listening11_work.json").read_text(encoding="utf8")):
    v = x["media"].get("yt")
    if not v: continue
    f = glob.glob(f"{sys.argv[1]}/{glob.escape(v)}.*.json3")
    i = f"{sys.argv[1]}/{v}.info.json"
    m = json.load(open(i, encoding="utf8")) if glob.glob(glob.escape(i)) else {}
    print("##", x["id"], v, "embed", m.get("playable_in_embed"), "age", m.get("age_limit"), m.get("availability"))
    if not f: print("   no captions"); continue
    a, b = x["media"]["start"], x["media"]["end"]
    words = []
    for e in json.load(open(f[0], encoding="utf8"))["events"]:
        if a - 6 <= e["tStartMs"]/1000 <= b + 3: words += norm("".join(s.get("utf8", "") for s in e.get("segs", [])))
    text = " ".join(words)
    for s in x["shadow"]:
        w = norm(s)
        if " ".join(w) not in text:
            best = max((SequenceMatcher(None, w, words[k:k+len(w)+2]).ratio(), k) for k in range(len(words)))
            print("  ", s, "=>", round(best[0], 2), " ".join(words[best[1]:best[1]+len(w)+3]))
