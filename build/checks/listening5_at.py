"""Caption lines with exact start seconds between two times: py listening5_at.py CAPDIR ID:from-to ..."""
import json, sys, glob
sys.stdout.reconfigure(encoding="utf-8")
for s in sys.argv[2:]:
    v, r = s.split(":"); a, b = map(int, r.split("-"))
    print("##", s)
    for e in json.load(open(glob.glob(f"{sys.argv[1]}/{v}.*.json3")[0], encoding="utf8"))["events"]:
        t = e["tStartMs"] / 1000; x = "".join(q.get("utf8", "") for q in e.get("segs", [])).replace("\n", " ").strip()
        if x and a <= t <= b: print(round(t, 1), x)
