"""Runs check_listening.py on data/staging/listening-2.json (li-029 to li-056), plus a few extra checks.

    python build/checks/check_listening_staging.py [--online]
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
DATA = HERE.parents[2] / "data"
FILE = DATA / "staging" / "listening-2.json"
new = json.loads(FILE.read_text(encoding="utf-8"))
old = json.loads((DATA / "listening.json").read_text(encoding="utf-8"))
sys.stdout.reconfigure(encoding="utf-8")


def media(x):
    return x["media"].get("yt") or x["media"]["url"].rsplit("/", 1)[-1]


extra = []
used = {media(x) for x in old if x["id"] not in {n["id"] for n in new}}
if len({media(x) for x in new}) != len(new):
    extra.append("a clip is used twice")
for n, x in enumerate(new):
    i = x["id"]
    if media(x) in used:
        extra.append(f"{i}: media already used in listening.json")
    if x["day"] != 15 + n // 2:
        extra.append(f"{i}: day is {x['day']}")
    if set(x) - {"transcript"} != set(old[0]) - {"transcript"}:
        extra.append(f"{i}: fields differ from li-001")
    if not 5 <= len(x["detail"]) <= 7:
        extra.append(f"{i}: detail has {len(x['detail'])}")
    for p in x["prepare"]:
        if set(p) != {"w", "meaning", "ur"} or not re.search("[\u0600-\u06ff]", p["ur"]):
            extra.append(f"{i}: bad prepare item {p}")
    for q in x["gist"]:
        if len(q["options"]) != 3 or not 0 <= q["answer"] < 3:
            extra.append(f"{i}: bad gist question")
    if any(len(q["answers"]) < 1 for q in x["detail"]):
        extra.append(f"{i}: detail question without an answer")
    if "transcript" in x and x["source"]["licence"] != "public domain":
        extra.append(f"{i}: transcript of a work that is not public domain")
print("extra checks:", "; ".join(extra) or "OK")

code = (HERE.parent / "check_listening.py").read_text(encoding="utf-8")
for a, b in (('/ "data" / "listening.json"', '/ "data" / "staging" / "listening-2.json"'), ("range(1, 29)", "range(29, 57)")):
    if a not in code:
        sys.exit(f"check_listening.py has changed: {a} not found")
    code = code.replace(a, b)
try:
    exec(compile(code, str(HERE.parent / "check_listening.py"), "exec"), {"__name__": "__main__", "__file__": str(HERE.parent / "check_listening.py")})
except SystemExit as done:
    sys.exit(bool(done.code) or bool(extra))
