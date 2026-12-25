"""Checks li-337 to li-360 (days 169 to 180) with the checks of check_listening_staging.py.

    py build/checks/check_listening13.py [--online]            check data/staging/listening-13.json, or the work file while that is not written
    py build/checks/check_listening13.py --online --write      check the work file and, if everything passes, write the finished file
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"
WORK, FINAL = HERE / "listening13_work.json", DATA / "staging" / "listening-13.json"
sys.stdout.reconfigure(encoding="utf-8")
file = WORK if "--write" in sys.argv or not FINAL.exists() else FINAL
new = json.loads(file.read_text(encoding="utf-8"))
old = [x for x in json.loads((DATA / "listening.json").read_text(encoding="utf-8")) if x["id"] < "li-337"]
for other in ("11", "12"):  # the lessons other workers are writing now
    for p in (HERE / f"listening{other}_work.json", DATA / "staging" / f"listening-{other}.json"):
        if p.exists():
            old += json.loads(p.read_text(encoding="utf-8"))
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
print("checking", file)
print("reuse, level, kind, accent:", "; ".join(bad) or "OK")

code = (HERE / "check_listening_staging.py").read_text(encoding="utf-8")
for a, b in (('/ "staging" / "listening-2.json"', f'/ "{file.as_posix()}"'), ("15 + n // 2", "169 + n // 2"),
             ('"range(29, 57)"', '"range(337, 361)"'),
             ("HERE = Path(__file__).resolve()", f"HERE = Path({str(HERE / 'check_listening_staging.py')!r})")):
    if a not in code:
        sys.exit(f"check_listening_staging.py has changed: {a} not found")
    code = code.replace(a, b)
with tempfile.TemporaryDirectory() as folder:
    run = Path(folder) / "run.py"
    run.write_text(code, encoding="utf-8")
    failed = subprocess.run([sys.executable, str(run), *[a for a in sys.argv[1:] if a != "--write"]]).returncode
if "--write" in sys.argv and not failed and not bad:
    FINAL.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", FINAL)
sys.exit(bool(failed) or bool(bad))
