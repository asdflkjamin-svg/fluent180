"""Find candidate clips and read their captions compactly (needs yt-dlp). Nothing is saved in data/.

    py build/checks/listening3_find.py search "query" ["query" ...]
    py build/checks/listening3_find.py text OUTDIR ID[:from-to] ...     captions as one line per ~20 s
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
YT = [sys.executable, "-m", "yt_dlp"]


def search(q):
    r = subprocess.run([*YT, "--flat-playlist", "-J", f"ytsearch12:{q}"], capture_output=True)
    rows = json.loads(r.stdout or b"{}").get("entries") or []
    return [(e["id"], e.get("channel"), "V" if e.get("channel_is_verified") else "-", int(e.get("duration") or 0), e["title"][:80]) for e in rows]


def text(out, spec):
    vid, _, span = spec.partition(":")
    lo, hi = (int(v) for v in span.split("-")) if span else (0, 10 ** 6)
    out.mkdir(parents=True, exist_ok=True)
    for flag, kind in (("--write-subs", "uploaded"), ("--write-auto-subs", "auto")):
        subs = sorted(out.glob(vid + ".*.json3"))
        if subs:
            break
        subprocess.run([*YT, "--skip-download", flag, "--sub-langs", "en,en-GB,en-US,en-orig,en-IN,en-CA,en-AU,en-IE", "--sub-format", "json3",
                        "--write-info-json", "-o", str(out / "%(id)s"), "--", vid], capture_output=True)
        subs = sorted(out.glob(vid + ".*.json3"))
        if subs:
            (out / (vid + ".kind")).write_text(kind)
            break
    info = out / f"{vid}.info.json"
    m = json.loads(info.read_text(encoding="utf-8")) if info.exists() else {}
    k = out / (vid + ".kind")
    print(f"\n#### {vid} | {m.get('channel')} | subs={m.get('channel_follower_count')} | {m.get('duration')}s | {m.get('upload_date')} | {m.get('title')} | {k.read_text() if k.exists() else 'NO CAPTIONS'}")
    if not subs:
        return
    mark, buf = None, []
    for e in json.loads(subs[0].read_text(encoding="utf-8"))["events"]:
        t = e["tStartMs"] / 1000
        s = "".join(x.get("utf8", "") for x in e.get("segs", [])).replace("\n", " ").strip()
        if not s or not lo <= t <= hi:
            continue
        if mark is None or t - mark > 25:
            if buf:
                print(f"[{int(mark)}]", " ".join(buf))
            mark, buf = t, []
        buf.append(s)
    if buf:
        print(f"[{int(mark)}]", " ".join(buf))


if sys.argv[1] == "search":
    with ThreadPoolExecutor(3) as ex:
        for q, rows in zip(sys.argv[2:], ex.map(search, sys.argv[2:])):
            print("\n==", q)
            for r in rows:
                print(*r, sep=" | ")
else:
    for spec in sys.argv[3:]:
        text(Path(sys.argv[2]), spec)
