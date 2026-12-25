"""Transcribe a local audio file on the processor with the small model, one line per segment with its start second: py listening9_time.py FILE [from-to]"""
import sys
from faster_whisper import WhisperModel
sys.stdout.reconfigure(encoding="utf-8")
m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=6, local_files_only=True)
clip = [float(v) for v in sys.argv[2].split("-")] if len(sys.argv) > 2 else "0"
for s in m.transcribe(sys.argv[1], language="en", vad_filter=len(sys.argv) < 3, clip_timestamps=clip)[0]:
    print(round(s.start, 1), s.text.strip(), flush=True)
