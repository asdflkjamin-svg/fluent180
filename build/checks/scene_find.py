"""List YouTube search results (id, seconds, verified channel, title) to find official clips (needs yt-dlp).

    py build/checks/scene_find.py [-n 6] "query one" ["query two" ...]
"""
import json
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
args = sys.argv[1:]
n = 6
if args[0] == "-n":
    n, args = int(args[1]), args[2:]
for q in args:
    print("\n##", q)
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "-j", f"ytsearch{n}:{q}"],
                       capture_output=True, encoding="utf-8")
    for row in r.stdout.splitlines():
        d = json.loads(row)
        print(d["id"], d.get("duration"), "V" if d.get("channel_is_verified") else "-", d.get("channel"), "|", d["title"])
