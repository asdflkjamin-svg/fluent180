"""Check data/staging/scenes-2.json (sc-021 to sc-040) with the scene rules in validate.py, plus staging rules.

    py build/checks/check_scenes_staging.py [--online]

validate.py picks its checker by file name, so it has none for "scenes-2.json"; this calls the same function.
--online also runs the oEmbed test (HTTP 200 and the same channel name) on every clip.
"""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "build"))
import validate  # noqa: E402

new = json.loads((ROOT / "data/staging/scenes-2.json").read_text(encoding="utf-8"))
old = [s for s in json.loads((ROOT / "data/scenes.json").read_text(encoding="utf-8")) if s["id"] < "sc-021"]
c = validate.Check()
validate.check_list(c, new, validate.scene)
bad = list(c.problems)
if [s["id"] for s in new] != [f"sc-{n:03d}" for n in range(21, 41)]:
    bad.append("ids are not sc-021 to sc-040 in order")
if [s.get("day") for s in new] != list(range(15, 29)) + [None] * 6:
    bad.append("days are not 15 to 28, then six spare")
used = {s["media"].get("yt") for s in old} - {None}
clips = [s["media"]["yt"] for s in new if s["media"]["type"] == "youtube"]
if len(set(clips)) != len(clips) or used & set(clips):
    bad.append("a clip is used twice")
for s in new:
    if set(s) - {"day"} != set(old[0]) - {"day"}:
        bad.append(f"{s['id']}: fields differ from sc-001")
    if any(set(x) != {"who", "line", "means", "implies", "note"} for x in s["lines"]):
        bad.append(f"{s['id']}: a line has missing or extra fields")
if "--online" in sys.argv:
    for s in new:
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
        if not ok:
            bad.append(f"{s['id']}: clip check failed")
print(f"{len(new)} scenes, {len(clips)} clips, {len(bad)} problems")
for b in bad:
    print("  ", b)
sys.exit(1 if bad else 0)
