"""Search many queries (one per line in a file), 6 at a time; print verified channels only.
    py build/checks/scenes7_find.py QUERYFILE [n]
"""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
n = sys.argv[2] if len(sys.argv) > 2 else "7"
def go(q):
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "-j", f"ytsearch{n}:{q}"], capture_output=True, encoding="utf-8")
    out = [f"## {q}"]
    for row in r.stdout.splitlines():
        d = json.loads(row)
        if d.get("channel_is_verified"):
            out.append(f"{d['id']} {int(d.get('duration') or 0)} {d.get('channel')} | {d['title'][:90]}")
    return "\n".join(out)
qs = [q.strip() for q in open(sys.argv[1], encoding="utf-8") if q.strip()]
with ThreadPoolExecutor(6) as ex:
    for t in ex.map(go, qs):
        print(t)
