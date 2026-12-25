"""List LibriVox sections of 4 to 13 minutes by readers in the wanted list, via the LibriVox reader search page: py listening8_readers.py "Reader Name" ..."""
import json, re, subprocess, sys, urllib.parse
sys.stdout.reconfigure(encoding="utf-8")
def get(u): return subprocess.run(["curl","-sL","-m","60","-A","Mozilla/5.0",u],capture_output=True).stdout.decode("utf8","replace")
for n in sys.argv[1:]:
    page = get("https://librivox.org/search?q="+urllib.parse.quote(n)+"&search_form=advanced&reader="+urllib.parse.quote(n))
    ids = set(re.findall(r"librivox\.org/reader/(\d+)", page))
    a = get("https://librivox.org/advanced_search?title=&author=&reader="+urllib.parse.quote(n)+"&keywords=&genre_id=0&status=all&project_type=either&recorded_language=1&sort_order=catalog_date&search_page=1&search_form=advanced&q=")
    books = re.findall(r'href=\\?"(https:\\?/\\?/librivox\.org\\?/[a-z0-9\-]+\\?/?)', a)
    print("##", n, ids, len(books)); print(sorted({b.replace("\\","") for b in books})[:25])
