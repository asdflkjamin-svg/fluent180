"""Info and one English caption file per clip (uploaded captions if there are any), one at a time with pauses so that YouTube is not overloaded:
py listening12_caps.py OUTDIR ID ..."""
import json, subprocess, sys, time
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
busy = 0
for v in sys.argv[2:]:
    info, note = out / f"{v}.info.json", ""
    if not info.exists():
        r = subprocess.run([sys.executable, "-m", "yt_dlp", "-q", "--skip-download", "--ignore-no-formats-error", "--write-info-json", "-o", str(out / "%(id)s.%(ext)s"), "--", v], capture_output=True, encoding="utf-8")
        if not info.exists(): print(v, "FAILED", r.stderr[-160:].replace("\n", " "), flush=True); continue
    i = json.load(open(info, encoding="utf8"))
    man = [k for k in (i.get("subtitles") or {}) if k.startswith("en")]
    have = list(out.glob(f"{v}.*.json3"))
    if not have:
        src = (i["subtitles"][man[0]], man[0]) if man else ((i.get("automatic_captions") or {}).get("en-orig"), "en-orig")
        url = next((x["url"] for x in src[0] or [] if x["ext"] == "json3"), None)
        if url and busy < 3:
            f = out / f"{v}.{src[1]}.json3"
            code = subprocess.run(["curl", "-sL", "-A", "Mozilla/5.0", "-o", str(f), "-w", "%{http_code}", url], capture_output=True, text=True).stdout
            if code != "200" or f.stat().st_size < 50:
                f.unlink(missing_ok=True); note = f"caption request answered {code}"; busy += code == "429"
            have = list(out.glob(f"{v}.*.json3"))
            time.sleep(4)
    print(f"{v} {i.get('duration')}s {i.get('channel')} | {i['title'][:80]} | {i.get('upload_date')} | emb {i.get('playable_in_embed')} age {i.get('age_limit')} | {'MANUAL' if man else 'auto'} {[p.name.split('.')[-2] for p in have]} {note}", flush=True)
