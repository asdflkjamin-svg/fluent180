"""Captions for many clips, 4 at a time, one text file each (uploaded preferred, else auto): py scenes7_caps.py DIR ID..."""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
out = Path(sys.argv[1])
def go(v):
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--js-runtimes", "node", "--skip-download", "--write-subs", "--write-auto-subs",
        "--sub-langs", "en,en-GB,en-US,en-orig,en-CA,en-AU,en-IE", "--sub-format", "json3", "--write-info-json", "-o", str(out / "%(id)s"), "--", v],
        capture_output=True, encoding="utf-8", errors="replace")
    info = out / f"{v}.info.json"
    if not info.exists():
        return f"{v} FAILED {r.stderr.strip().splitlines()[-1:]}"
    m = json.loads(info.read_text(encoding="utf-8"))
    kind = "uploaded" if any(k.startswith("en") for k in m.get("subtitles") or {}) else "auto"
    subs = sorted((p for p in out.glob("*.json3") if p.name.startswith(v + ".")), key=lambda p: ("orig" in p.name, p.name))
    head = f"#### {v} | {m.get('channel')} | subs={m.get('channel_follower_count')} | {m.get('duration')}s | {m.get('title')} | {kind if subs else 'NO CAPTIONS'}"
    rows = [head]
    if subs:
        for e in json.loads(subs[0].read_text(encoding="utf-8"))["events"]:
            t = "".join(s.get("utf8", "") for s in e.get("segs", [])).replace("\n", " ").strip()
            if t: rows.append(f"{e['tStartMs']//1000} {t}")
    (out / f"{v}.txt").write_text("\n".join(rows), encoding="utf-8")
    return head
with ThreadPoolExecutor(4) as ex:
    for t in ex.map(go, sys.argv[2:]): print(t, flush=True)
