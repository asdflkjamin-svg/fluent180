"""Check data/staging/scenes-3.json (sc-041 to sc-060, days 41 to 60): same tests as check_scenes_staging.py.

    py build/checks/check_scenes3.py [--online]
"""
import json
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
new = json.loads((ROOT / "data/staging/scenes-3.json").read_text(encoding="utf-8"))
old = [s for s in json.loads((ROOT / "data/scenes.json").read_text(encoding="utf-8")) if s["id"] < "sc-041"]
bad = []
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / "scenes.json"
    copy.write_text(json.dumps(new, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "build/validate.py"), str(copy)], capture_output=True, encoding="utf-8")
    print(r.stdout.strip(), r.stderr.strip())
    if r.returncode:
        bad.append("validate.py failed")
if [(s["id"], s.get("day")) for s in new] != [(f"sc-{n:03d}", n) for n in range(41, 61)]:
    bad.append("ids or days are not 41 to 60 in order")
clips = [s["media"]["yt"] for s in new if s["media"]["type"] == "youtube"]
if len(set(clips)) != len(clips) or {s["media"].get("yt") for s in old} & set(clips):
    bad.append("a clip is used twice")
for s in new:
    if set(s) != set(old[0]) | {"day"}:
        bad.append(f"{s['id']}: fields differ from sc-001")
    if s["media"]["type"] == "youtube" and "--online" in sys.argv:
        url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={s['media']['yt']}&format=json"
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                d = json.load(r)
                ok = r.status == 200 and d["author_name"].strip() == s["media"]["channel"]
                print("ok  " if ok else "BAD ", s["id"], s["media"]["yt"], r.status, d["author_name"], "|", d["title"])
        except urllib.error.HTTPError as e:
            ok = False
            print("BAD ", s["id"], s["media"]["yt"], e.code)
        if not ok:
            bad.append(f"{s['id']}: clip check failed")
print(f"{len(new)} scenes, {len(clips)} clips, {len(bad)} problems", *bad, sep="\n  ")
sys.exit(1 if bad else 0)
