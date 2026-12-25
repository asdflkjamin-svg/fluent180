"""Runs the checks of check_listening_staging.py on data/staging/listening-3.json (li-057 to li-084, days 29 to 42).

    python build/checks/check_listening3.py [--online]
Also compares media and source pages with data/listening.json (which now holds li-001 to li-056), and checks levels, kinds and accents.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"
sys.stdout.reconfigure(encoding="utf-8")
new = json.loads((DATA / "staging" / "listening-3.json").read_text(encoding="utf-8"))
old = [x for x in json.loads((DATA / "listening.json").read_text(encoding="utf-8")) if x["id"] < "li-057"]
bad = []


def media(x):
    return x["media"].get("yt") or x["media"]["url"].rsplit("/", 1)[-1]


for x in new:
    if media(x) in {media(o) for o in old} or x["source"]["page"] in {o["source"]["page"] for o in old}:
        bad.append(f"{x['id']}: media or page already used")
    if x["level"] not in ("B2", "C1") or x["kind"] not in "podcast talk news audiobook interview comedy vlog".split():
        bad.append(f"{x['id']}: level or kind")
    if x["accent"] not in "en-GB en-US en-AU en-IN en-IE en-scotland en-ZA en-NZ en-CA mixed".split():
        bad.append(f"{x['id']}: accent")
print("reuse, level, kind, accent:", "; ".join(bad) or "OK")

code = (HERE / "check_listening_staging.py").read_text(encoding="utf-8")
for a, b in (('/ "staging" / "listening-2.json"', '/ "staging" / "listening-3.json"'), ("15 + n // 2", "29 + n // 2"),
             ('"range(29, 57)"', '"range(57, 85)"'),
             ("HERE = Path(__file__).resolve()", f"HERE = Path({str(HERE / 'check_listening_staging.py')!r})")):
    if a not in code:
        sys.exit(f"check_listening_staging.py has changed: {a} not found")
    code = code.replace(a, b)
with tempfile.TemporaryDirectory() as folder:
    run = Path(folder) / "run.py"
    run.write_text(code, encoding="utf-8")
    done = subprocess.run([sys.executable, str(run), *sys.argv[1:]])
sys.exit(bool(done.returncode) or bool(bad))
