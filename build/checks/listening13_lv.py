"""LibriVox sections of 4 to 14 minutes for titles, any reader, marking readers already used: py listening13_lv.py "title" ..."""
import json, subprocess, sys, urllib.parse, re
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
used = set(re.findall(r"read by ([^;)]+)", (Path(__file__).resolve().parents[2] / "data/listening.json").read_text(encoding="utf8")))
print(sorted(used))
for t in sys.argv[1:]:
    r = subprocess.run(["curl", "-sL", "-m", "60", "https://librivox.org/api/feed/audiobooks/?format=json&extended=1&limit=20&title=" + urllib.parse.quote("^" + t)], capture_output=True).stdout
    try: books = json.loads(r)["books"]
    except Exception: print("--", t, "nothing", r[:80]); continue
    for b in books:
        for s in b.get("sections", []):
            n = ", ".join(x["display_name"] for x in s["readers"])
            if 230 <= int(s["playtime"] or 0) <= 840:
                print(b["title"][:40], "|", s["section_number"], s["title"][:50], "|", n, "USED" if n in used else "", "|", s["playtime"], "|", b["id"], b["url_text_source"])
