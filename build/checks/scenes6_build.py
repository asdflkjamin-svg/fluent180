"""Build sc-109 to sc-132 from scenes6_a.py to scenes6_d.py.

    py build/checks/scenes6_build.py OUTFILE [--online]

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

import scenes6_a
import scenes6_b
import scenes6_c
import scenes6_d

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
new = sorted(scenes6_a.SCENES + scenes6_b.SCENES + scenes6_c.SCENES + scenes6_d.SCENES, key=lambda s: s["day"])
old = [s for s in json.loads((ROOT / "data/scenes.json").read_text(encoding="utf-8")) if s["id"] < "sc-109"]
text = json.dumps(new, ensure_ascii=False, indent=1) + "\n"
bad = []
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / "scenes.json"
    copy.write_text(text, encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "build/validate.py"), str(copy)], capture_output=True, encoding="utf-8")
    print(r.stdout.strip(), r.stderr.strip())
    if r.returncode:
        bad.append("validate.py failed")
if [(s["id"], s["day"]) for s in new] != [(f"sc-{n:03d}", n) for n in range(109, 133)]:
    bad.append("ids or days are not 109 to 132 in order")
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
