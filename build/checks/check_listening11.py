"""Checks li-281 to li-308 (days 141 to 154) with the checks of check_listening_staging.py.

    py build/checks/check_listening11.py [--online]            check data/staging/listening-11.json, or the work file while that is not written
    py build/checks/check_listening11.py --online --write      check the work file and, if everything passes, write the finished file
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"
WORK, FINAL = HERE / "listening11_work.json", DATA / "staging" / "listening-11.json"
sys.stdout.reconfigure(encoding="utf-8")
file = WORK if "--write" in sys.argv or not FINAL.exists() else FINAL
new = json.loads(file.read_text(encoding="utf-8"))
old = [x for x in json.loads((DATA / "listening.json").read_text(encoding="utf-8")) if x["id"] < "li-281"] + json.loads((HERE / "listening10_work.json").read_text(encoding="utf-8"))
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
for a, b in (('/ "staging" / "listening-2.json"', f'/ "{file.as_posix()}"'), ("15 + n // 2", "141 + n // 2"),
             ('"range(29, 57)"', '"range(281, 309)"'),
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
