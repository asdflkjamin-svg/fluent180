"""Print the length in seconds of audio files at the given addresses (mp3, constant bit rate guess via mutagen/ffprobe if there)."""
import sys, glob
from faster_whisper.audio import decode_audio
for f in sys.argv[1:]:
    print(f.rsplit("/",1)[-1], round(len(decode_audio(f))/16000))
