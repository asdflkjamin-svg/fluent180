"""Build sc-133 to sc-180 from scenes7_a.py to scenes7_f.py.

    py build/checks/scenes7_build.py OUTFILE [--online]

Checks first (ids, days, clips, fields, validate.py on a scratch copy named scenes.json, oEmbed with --online);
writes OUTFILE only when nothing is wrong.
"""
import json
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import scenes7_a
import scenes7_b
import scenes7_c
import scenes7_d
import scenes7_e
import scenes7_f

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
new = sorted(scenes7_a.SCENES + scenes7_b.SCENES + scenes7_c.SCENES + scenes7_d.SCENES + scenes7_e.SCENES + scenes7_f.SCENES, key=lambda s: s["day"])
old = [s for s in json.loads((ROOT / "data/scenes.json").read_text(encoding="utf-8")) if s["id"] < "sc-133"]
text = json.dumps(new, ensure_ascii=False, indent=1) + "\n"
bad = []
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / "scenes.json"
    copy.write_text(text, encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "build/validate.py"), str(copy)], capture_output=True, encoding="utf-8")
    print(r.stdout.strip(), r.stderr.strip())
    if r.returncode:
        bad.append("validate.py failed")
if [(s["id"], s["day"]) for s in new] != [(f"sc-{n:03d}", n) for n in range(133, 181)]:
    bad.append("ids or days are not 133 to 180 in order")
clips = [s["media"]["yt"] for s in new if s["media"]["type"] == "youtube"]
if len(set(clips)) != len(clips) or {s["media"].get("yt") for s in old} & set(clips):
    bad.append("a clip is used twice")
for s in new:
    if set(s) != set(old[0]) | {"day"}:
        bad.append(f"{s['id']}: fields differ from sc-001")
    if s["work"] in {o["work"] for o in old}:
        print("note: work seen before:", s["work"])
    for line in s["lines"]:
        if len(line["line"].split()) > 32:
            bad.append(f"{s['id']}: long quote: {line['line']}")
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
if not bad:
    Path(sys.argv[1]).write_text(text, encoding="utf-8")
sys.exit(1 if bad else 0)
