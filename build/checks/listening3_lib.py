"""Turns the short form used in listening3_a.py ... into format 4.4 and merges it into data/staging/listening-3.json."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "data" / "staging" / "listening-3.json"


def yt(vid, start=0, end=0):
    return {"type": "youtube", "yt": vid, "start": start, "end": end}


def mp3(url, start=0, end=0):
    return {"type": "audio", "url": url, "start": start, "end": end}


def lesson(n, title, accent, level, kind, mins, media, source, prepare, gist, detail, dictation, shadow, summary, notes, speak,
           page=None, transcript=None):
    """gist: (question, right answer, wrong, wrong); the right answer is moved to a different place from question to question."""
    g = []
    for k, (q, right, *wrong) in enumerate(gist):
        at = (n * 2 + k * (1 + n % 2)) % 3
        options = list(wrong)
        options.insert(at, right)
        g.append({"q": q, "options": options, "answer": at})
    x = {"id": f"li-{n:03d}", "day": 29 + (n - 57) // 2, "title": title, "accent": accent, "level": level, "kind": kind, "mins": mins,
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
