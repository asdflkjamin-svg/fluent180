"""Extra checks for data/listening.json: counts, pairs per day, and live media.

    python build/checks/check_listening.py            structure only
    python build/checks/check_listening.py --online   also check every media and page address
"""
import collections
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
FILE = Path(__file__).resolve().parents[2] / "data" / "listening.json"
RANGE = {"prepare": (6, 10), "gist": (3, 3), "detail": (5, 8), "dictation": (4, 6), "shadow": (5, 8), "accent_notes": (3, 6)}
bad = []


def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"['’‘]", "", text.lower())).strip()


def curl(*args):
    done = subprocess.run(["curl", "-sL", "-A", "Mozilla/5.0", "--retry", "3", "-m", "90", "-o", "NUL", "-w",
                           "%{http_code} %{content_type}", *args], capture_output=True, text=True)
    return done.stdout


items = json.loads(FILE.read_text(encoding="utf-8"))
if [x["id"] for x in items] != [f"li-{n:03d}" for n in range(1, 29)]:
    bad.append("ids are not li-001 to li-028 in order")
for day, n in collections.Counter(x["day"] for x in items).items():
    if n != 2:
        bad.append(f"day {day} has {n} lessons")
for x in items:
    i = x["id"]
    for name, (low, high) in RANGE.items():
        if not low <= len(x[name]) <= high:
            bad.append(f"{i}: {name} has {len(x[name])}")
    n = len(x["summary"].split())
    if not 80 <= n <= 120:
        bad.append(f"{i}: summary has {n} words")
    m = x["media"]
    if m.get("end") and abs((m["end"] - m.get("start", 0)) / 60 - x["mins"]) > 0.2:
        bad.append(f"{i}: mins does not match start/end")
    if not 3.8 <= x["mins"] <= 12:
        bad.append(f"{i}: mins is {x['mins']}")
    if x["source"]["licence"] == "public domain":
        if "transcript" not in x:
            bad.append(f"{i}: no transcript")
        else:
            text = norm(x["transcript"])
            for name in ("dictation", "shadow"):
                bad += [f"{i}: {name} not in transcript: {s}" for s in x[name] if norm(s) not in text]
    if "--online" in sys.argv:
        if m["type"] == "youtube":
            got = curl(f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={m['yt']}&format=json")
            good = got.startswith("200")
        else:
            got = curl("-r", "0-1023", m["url"])
            good = got[:3] in ("200", "206") and "audio" in got
        page = curl(x["source"]["page"])
        print(i, got, "| page", page)
        if not good or not page.startswith("200"):
            bad.append(f"{i}: media {got}, page {page}")
print(collections.Counter(x["accent"] for x in items))
print(collections.Counter(x["kind"] for x in items), collections.Counter(x["media"]["type"] for x in items))
print("\n".join(bad) or "OK")
sys.exit(bool(bad))
