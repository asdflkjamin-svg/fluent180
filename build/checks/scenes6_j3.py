"""Print a json3 caption file as '[sec] text' lines: py scenes6_j3.py FILE..."""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")
for f in sys.argv[1:]:
    print("##", f[-40:])
    for e in json.load(open(f, encoding="utf8"))["events"]:
        t = "".join(s.get("utf8", "") for s in e.get("segs", [])).replace("\n", " ").strip()
        if t: print(e["tStartMs"] // 1000, t, end=" / ")
    print()
