"""Re-check every YouTube id in data/scenes.json with oEmbed (needs the network).

    py build/checks/check_scene_media.py

Prints the channel and title YouTube reports; exits with 1 if an id is not 200 or the channel differs.
"""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
scenes = json.loads((Path(__file__).resolve().parents[2] / "data" / "scenes.json").read_text(encoding="utf-8"))
bad = 0
for s in scenes:
    m = s["media"]
    if m["type"] != "youtube":
        print(s["id"], "no clip")
        continue
    url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={m['yt']}&format=json"
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            d = json.load(r)
            ok = r.status == 200 and d["author_name"] == m["channel"]
            print("ok  " if ok else "BAD ", s["id"], m["yt"], r.status, d["author_name"], "|", d["title"])
    except urllib.error.HTTPError as e:
        ok = False
        print("BAD ", s["id"], m["yt"], e.code)
    bad += not ok
sys.exit(1 if bad else 0)
