"""Transcribe parts of local audio files on the processor, one line per ~15 s: py listening11_hear.py FILE@from-to ..."""
import sys, time
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio
sys.stdout.reconfigure(encoding="utf-8")
m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=6, local_files_only=True)
for spec in sys.argv[1:]:
    f, _, r = spec.partition("@")
    a = decode_audio(f); lo, hi = map(float, r.split("-")) if r else (0, len(a) / 16000)
    print(f"\n#### {f} | {len(a)/16000:.0f}s", flush=True)
    mark, buf = None, []
    for s in m.transcribe(a[int(lo*16000):int(hi*16000)], language="en", beam_size=1, condition_on_previous_text=False)[0]:
        t = s.start + lo
        if mark is None or t - mark > 15:
            if buf: print(f"[{mark:.1f}]", " ".join(buf), flush=True)
            mark, buf = t, []
        buf.append(s.text.strip())
    if buf: print(f"[{mark:.1f}]", " ".join(buf), flush=True)
