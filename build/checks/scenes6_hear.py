"""Second hearing of clip spans on the processor (small.en), to check caption lines.

    py build/checks/scenes6_hear.py OUTDIR VIDEOID[@from-to] ...
"""
import glob, subprocess, sys
from pathlib import Path
from faster_whisper import WhisperModel
sys.stdout.reconfigure(encoding="utf-8")
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
model = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=6, local_files_only=True)
for spec in sys.argv[2:]:
    vid, _, span = spec.partition("@")
    if not glob.glob(str(out / (vid + ".audio.*"))):
        subprocess.run([sys.executable, "-m", "yt_dlp", "-q", "--no-warnings", "--js-runtimes", "node", "-f", "ba[ext=m4a]/ba/18",
                        "-o", str(out / (vid + ".audio.%(ext)s")), "--", vid])
    got = glob.glob(str(out / (vid + ".audio.*")))
    print("\n####", vid, "" if got else "no audio", flush=True)
    if got:
        lo, hi = (float(v) for v in span.split("-")) if span else (0, 0)
        segs, _ = model.transcribe(got[0], language="en", condition_on_previous_text=False, clip_timestamps=[lo, hi] if hi else "0")
        for s in segs:
            print(int(s.start), s.text.strip(), flush=True)
