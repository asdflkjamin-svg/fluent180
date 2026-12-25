"""Print a YouTube clip's channel, title and English captions with timestamps, to confirm quoted lines (needs yt-dlp).

    py build/checks/scene_captions.py OUTDIR VIDEOID [VIDEOID ...]

Uploaded subtitles are preferred; otherwise the automatic captions are used and labelled "auto".
"""
import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
for vid in sys.argv[2:]:
    for flag, kind in (("--write-subs", "uploaded"), ("--write-auto-subs", "auto")):
        subprocess.run([sys.executable, "-m", "yt_dlp", "--skip-download", flag, "--sub-langs", "en,en-GB,en-US,en-orig",
                        "--sub-format", "json3", "--write-info-json", "-o", str(out / "%(id)s"),
                        "--", vid], capture_output=True)
        subs = sorted(p for p in out.glob("*.json3") if p.name.startswith(vid + "."))
        if subs:
            break
    info = out / f"{vid}.info.json"
    meta = json.loads(info.read_text(encoding="utf-8")) if info.exists() else {}
    print(f"\n#### {vid} | {meta.get('channel')} | verified={meta.get('channel_is_verified')} | subs={meta.get('channel_follower_count')}"
          f" | {meta.get('duration')}s | {meta.get('title')} | {kind if subs else 'NO CAPTIONS'}")
    if not subs:
        continue
    for e in json.loads(subs[0].read_text(encoding="utf-8"))["events"]:
        text = "".join(s.get("utf8", "") for s in e.get("segs", [])).replace("\n", " ").strip()
        if text:
            print(e["tStartMs"] // 1000, text)
