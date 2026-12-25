"""Turns the short form used in listening4_a.py ... into format 4.4 and merges it into build/checks/listening4_work.json.

The finished file data/staging/listening-4.json is written only by check_listening4.py --write, when everything passes.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "listening4_work.json"


def yt(vid, start=0, end=0):
    return {"type": "youtube", "yt": vid, "start": start, "end": end}


def mp3(url, start=0, end=0):
    return {"type": "audio", "url": url, "start": start, "end": end}


def lesson(n, title, accent, level, kind, mins, media, source, prepare, gist, detail, dictation, shadow, summary, notes, speak,
           page=None, transcript=None):
    """gist: (question, right answer, wrong, wrong); the right answer is moved to a different place from question to question.
    mins may be None when media has an end: it is then worked out."""
    if mins is None:
        mins = round((media["end"] - media["start"]) / 60, 1)
    g = []
    for k, (q, right, *wrong) in enumerate(gist):
        at = (n * 2 + k * (1 + n % 2)) % 3
        options = list(wrong)
        options.insert(at, right)
        g.append({"q": q, "options": options, "answer": at})
    x = {"id": f"li-{n:03d}", "day": 43 + (n - 85) // 2, "title": title, "accent": accent, "level": level, "kind": kind, "mins": mins,
         "media": media,
         "source": {"name": source, "page": page or f"https://www.youtube.com/watch?v={media['yt']}",
                    "licence": "public domain" if transcript else "link only"},
         "prepare": [{"w": w, "meaning": m, "ur": u} for w, m, u in prepare],
         "gist": g,
         "detail": [{"q": q, "answers": list(a)} for q, *a in detail],
         "dictation": dictation, "shadow": shadow}
    if transcript:
        x["transcript"] = transcript
    x.update(summary=summary, accent_notes=notes, speak=speak)
    return x


def save(new):
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else []
    items = {x["id"]: x for x in old} | {x["id"]: x for x in new}
    OUT.write_text(json.dumps([items[k] for k in sorted(items)], ensure_ascii=False, indent=1), encoding="utf-8")
    for x in new:
        n = len(x["summary"].split())
        if not 80 <= n <= 120:
            print(x["id"], "summary has", n, "words")
    print("saved", len(items), "lessons")


def gutenberg(number, first, last):
    """The passage of a Project Gutenberg text from the words `first` to the words `last` (both included), one paragraph per block."""
    import re
    import urllib.request
    page = urllib.request.urlopen(f"https://www.gutenberg.org/cache/epub/{number}/pg{number}.txt", timeout=90).read().decode("utf-8-sig")
    text = page.replace("\r", "")
    text = re.sub(r"\[(?:Illustration|Picture)[^\]]*\]", "", text).replace("_", "")
    paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", text)]
    text = "\n\n".join(p for p in paras if p)
    a = text.index(first)
    return text[a:text.index(last, a) + len(last)]
