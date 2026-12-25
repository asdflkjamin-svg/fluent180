"""Print what the YouTube watch page says about a clip here: playable, blocked countries, made for kids, embeddable.

    py build/checks/scene_playable.py VIDEOID [VIDEOID ...]
"""
import re
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
for vid in sys.argv[1:]:
    req = urllib.request.Request(f"https://www.youtube.com/watch?v={vid}&hl=en",
                                 headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"})
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    status = re.search(r'"playabilityStatus":\{"status":"(\w+)"(?:,"reason":"([^"]*)")?', page)
    lands = re.search(r'"availableCountries":\[([^\]]*)\]', page)
    lands = lands.group(1).replace('"', "").split(",") if lands else []
    print(vid, status.groups() if status else "?", "countries:", len(lands), "PK" if "PK" in lands else "no PK",
          "GB" if "GB" in lands else "no GB", "embed:", re.findall(r'"playableInEmbed":(\w+)', page)[:1],
          "kids:", re.findall(r'"isFamilySafe":(\w+)', page)[:1], re.findall(r"<title>(.*?)</title>", page)[:1])
