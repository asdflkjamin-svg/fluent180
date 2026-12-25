"""List LibriVox sections of 4 to 14 minutes by chosen readers (looks in the LibriVox catalogue API).

    py build/checks/listening3_librivox.py "title start" ["title start" ...]
"""
import json
import subprocess
import sys
import urllib.parse

sys.stdout.reconfigure(encoding="utf-8")
WANT = ["Lars Rolander", "Availle", "Gesine", "Anna Simon", "Ezwa", "Rapunzelina", "Leni", "Nadine Eckert", "Algy Pug", "Bruce Pirie", "Tim Bulkeley",
        "Noel Badrian", "David Barnes", "Tony Addison", "Peter Tomlinson", "Patrick", "Kirsten", "Carolin", "Hokuspokus", "Phil Chenevert", "Rashada",
        "Padraig", "Ruth Golding", "Philippa", "Deon Gines", "Beth Thomas", "Alan Mapstone", "Nemo", "Kalynda", "Cate Barratt", "Magdalena", "Sonia",
        "Bala", "Shivansh", "Devorah", "Olga", "Jhiu", "Chad", "Leonie", "Mooney", "Sibella", "Campbell", "Megan", "Malane", "Winston Tharp", "Bill Mosley"]
for t in sys.argv[1:]:
    u = "https://librivox.org/api/feed/audiobooks/?format=json&extended=1&limit=40&title=" + urllib.parse.quote("^" + t)
    r = subprocess.run(["curl", "-sL", "-m", "90", u], capture_output=True).stdout
    try:
        books = json.loads(r)["books"]
    except Exception:
        print("--", t, "nothing", r[:80])
        continue
    for b in books:
        for s in b.get("sections", []):
            names = ", ".join(x["display_name"] for x in s["readers"])
            if 240 <= int(s["playtime"] or 0) <= 900 and any(w.lower() in names.lower() for w in WANT):
                print(b["title"][:45], "|", s["title"][:60], "|", names, "|", s["playtime"], "|", s["listen_url"], "|", b["url_librivox"], "|", b["url_text_source"])
