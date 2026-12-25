"""Transcribe a clip or mp3 locally with faster-whisper, to check what is really said when captions are missing or poor.

    py build/checks/listening13_hear.py OUTDIR ID_or_URL[@from-to] ...
Audio and text stay in OUTDIR (use a temporary folder); nothing goes into data/.
"""
import glob
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
from faster_whisper import WhisperModel

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
try:
    model = WhisperModel("large-v3", device="cuda", compute_type="int8_float16", local_files_only=True)
    list(model.transcribe(__import__("numpy").zeros(16000, dtype="float32"))[0])
except Exception as e:
    print("GPU not usable:", str(e)[:120], "- using small.en on the processor")
    model = WhisperModel("small.en", device="cpu", compute_type="int8", local_files_only=True)
for spec in sys.argv[2:]:
    src, _, span = spec.partition("@")
    lo, hi = (float(v) for v in span.split("-")) if span else (0, 0)
    name = re.sub(r"\W+", "_", src.rsplit("/", 1)[-1])
    got = glob.glob(str(out / (glob.escape(name) + ".audio.*")))
    if not got:
        if src.startswith("http"):
            subprocess.run(["curl", "-sL", "-o", str(out / (name + ".audio.mp3")), src])
        else:
            r = subprocess.run([sys.executable, "-m", "yt_dlp", "-q", "-f", "ba[ext=m4a]/ba", "-o", str(out / (name + ".audio.%(ext)s")), "--", src], capture_output=True, text=True)
            print(r.stderr[-300:])
        got = glob.glob(str(out / (glob.escape(name) + ".audio.*")))
    if not got:
        print("####", src, "no audio")
        continue
    segs, info = model.transcribe(got[0], language="en", vad_filter=True, condition_on_previous_text=False, clip_timestamps=[lo, hi] if hi else "0")
    print(f"\n#### {src} | {info.duration:.0f}s")
    mark, buf = None, []
    for s in segs:
        if mark is None or s.start - mark > 12:
            if buf:
                print(f"[{int(mark)}]", " ".join(buf))
            mark, buf = s.start, []
        buf.append(s.text.strip())
    if buf:
        print(f"[{int(mark)}]", " ".join(buf))
