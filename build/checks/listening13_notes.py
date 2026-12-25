"""Quoted words in accent_notes that are not in the captions or transcript of the piece (for a human look): py listening13_notes.py CAPDIR [extra text files]"""
import glob, json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
norm = lambda s: " ".join(re.sub(r"[^a-z0-9]+", " ", re.sub(r"['’‘]", "", s.lower())).split())
extra = " ".join(norm(Path(p).read_text(encoding="utf8")) for p in sys.argv[2:])
for x in json.loads((Path(__file__).parent/"listening13_work.json").read_text(encoding="utf8")):
    v = x["media"].get("yt"); t = norm(x.get("transcript", ""))
    if v:
        for f in glob.glob(f"{sys.argv[1]}/{glob.escape(v)}.*.json3"):
            t += " " + norm(" ".join("".join(s.get("utf8", "") for s in e.get("segs", [])) for e in json.load(open(f, encoding="utf8"))["events"]))
    miss = []
    for n in x["accent_notes"] + [w["w"] for w in x["prepare"]]:
        q = re.findall(r"(?<![A-Za-z])'([^']+(?:'[a-z]+[^']*)*)'(?![a-z])", n) or ([] if n in x["accent_notes"] else [n])
        for w in q:
            for part in re.split(r"\.\.\.|…", w):
                if norm(part) and f" {norm(part)} " not in f" {t} " and (v or norm(part) not in t):
                    miss.append(w + (" [extra has it]" if norm(part) in extra else ""))
    print(x["id"], " | ".join(miss))
