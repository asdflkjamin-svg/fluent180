"""Search many queries (one per line on standard input), 5 at a time: id, seconds, channel, title.  py listening13_find.py [n] < queries"""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
n = sys.argv[1] if len(sys.argv) > 1 else "10"
from pathlib import Path
used = (Path(__file__).resolve().parents[2] / "data/listening.json").read_text(encoding="utf8")
def go(q):
    src = q if q.startswith("http") else f"ytsearch{n}:{q}"
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "--playlist-end", n, "-j", src], capture_output=True, encoding="utf-8")
    out = [f"## {q}"]
    for row in r.stdout.splitlines():
        d = json.loads(row)
        s = int(d.get("duration") or 0)
        if 228 <= s <= 5400:
            out.append(("" if d.get("channel_is_verified") else "- ") + f"{d["id"]} {s} {d.get('channel') or d.get('playlist_channel')} | {d['title'][:85]}" + (" USED" if d["id"] in used else ""))
    return "\n".join(out)
with ThreadPoolExecutor(5) as ex:
    for t in ex.map(go, [q.strip() for q in sys.stdin.read().splitlines() if q.strip()]):
        print(t)
