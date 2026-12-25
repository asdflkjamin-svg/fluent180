"""Transcribe clips for scenes sc-085 to sc-108 with faster-whisper large-v3 on the GPU, one timed line per segment.

    py build/checks/scenes5_hear.py OUTDIR VIDEOID[@from-to] ...

Audio goes to OUTDIR (temporary). Borrows the CUDA libraries from ../fluent-speak/.venv (read only).
"""
import glob
import os
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
lib = Path(__file__).resolve().parents[3] / "fluent-speak/.venv/Lib/site-packages/torch/lib"
if lib.exists():
    os.add_dll_directory(str(lib))
    os.environ["PATH"] = f"{lib}{os.pathsep}{os.environ['PATH']}"
from faster_whisper import WhisperModel  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
model = WhisperModel("large-v3", device="cuda", compute_type="int8_float16", local_files_only=True)
for spec in sys.argv[2:]:
    vid, _, span = spec.partition("@")
    got = []
    for fmt in ("ba[ext=m4a]/ba", "18/b"):
        got = [p for p in glob.glob(str(out / (glob.escape(vid) + ".audio.*"))) if not p.endswith(".part")]
        if got:
            break
        r = subprocess.run([sys.executable, "-m", "yt_dlp", "-q", "--no-warnings", "--js-runtimes", "node", "-f", fmt,
                            "-o", str(out / (vid + ".audio.%(ext)s")), "--", vid], capture_output=True, text=True)
        if r.stderr:
            print(vid, r.stderr.strip()[-160:])
    if not got:
        continue
    lo, hi = (float(v) for v in span.split("-")) if span else (0, 0)
    segs, info = model.transcribe(got[0], language="en", condition_on_previous_text=False, vad_filter=not span,
                                  clip_timestamps=[lo, hi] if hi else "0")
    print(f"\n#### {vid} | {info.duration:.0f}s", flush=True)
    for s in segs:
        print(int(s.start), s.text.strip(), flush=True)
