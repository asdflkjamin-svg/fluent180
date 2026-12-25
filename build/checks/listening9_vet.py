"""List LibriVox sections (4-14 min) read by anyone whose catalogue name matches, for listed titles; see listening3_librivox.py."""
import json, subprocess, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
pat = sys.argv[1].lower().split(",")
for t in sys.argv[2:]:
    u = "https://librivox.org/api/feed/audiobooks/?format=json&extended=1&limit=30&title=" + urllib.parse.quote("^" + t)
    r = subprocess.run(["curl", "-sL", "-m", "90", u], capture_output=True).stdout
    try: books = json.loads(r)["books"]
    except Exception: print("--", t); continue
    for b in books:
        for s in b.get("sections", []):
            names = ", ".join(x["display_name"] for x in s["readers"])
            if 240 <= int(s["playtime"] or 0) <= 4000 and (pat == ["*"] or any(p in names.lower() for p in pat)):
                print(b["title"][:40], "|", s["title"][:50], "|", names, "|", s["playtime"], "|", s["listen_url"], "|", b["url_librivox"], "|", b["url_text_source"])
