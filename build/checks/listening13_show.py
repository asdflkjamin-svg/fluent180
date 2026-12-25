"""Caption text with a time mark about every 15 seconds: py listening13_show.py CAPDIR ID[:from-to] ..."""
import json, sys, glob
sys.stdout.reconfigure(encoding="utf-8")
for s in sys.argv[2:]:
    v, _, r = s.partition(":")
    a, b = map(int, r.split("-")) if r else (0, 420)
    f = sorted(glob.glob(f"{sys.argv[1]}/{glob.escape(v)}.*.json3"), key=lambda p: ("orig" not in p))
    i = json.load(open(f"{sys.argv[1]}/{v}.info.json", encoding="utf8"))
    print(f"\n#### {s} | {i['channel']} | {i['title']} | {i['upload_date']} | {i['duration']}s | embed {i.get('playable_in_embed')} | manual subs {[k for k in (i.get('subtitles') or {}) if k.startswith('en')]}")
    if not f: print("no captions"); continue
    mark, buf = None, []
    for e in json.load(open(f[0], encoding="utf8"))["events"]:
        t = e["tStartMs"] / 1000; x = "".join(q.get("utf8", "") for q in e.get("segs", [])).replace("\n", " ").strip()
        if not x or not a <= t <= b: continue
        if mark is None or t - mark > 15:
            if buf: print(f"[{int(mark)}]", " ".join(buf))
            mark, buf = t, []
        buf.append(x)
    if buf: print(f"[{int(mark)}]", " ".join(buf))
