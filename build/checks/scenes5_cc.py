"""Save a clip's sound while the real YouTube player plays it in Chrome (for clips yt-dlp cannot open, such as made-for-kids ones).

    <python with Playwright> build/checks/scenes5_cc.py OUTDIR VIDEOID ...

Then run scenes5_hear.py on the same OUTDIR. The sound stays in that temporary folder.
"""
import base64
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

REC = """async (max) => {
  const v = document.querySelector('video'); v.currentTime = 0; await v.play();
  const s = new MediaStream(v.captureStream().getAudioTracks());
  const r = new MediaRecorder(s, {mimeType: 'audio/webm'}); const parts = [];
  r.ondataavailable = e => parts.push(e.data); r.start(1000);
  await new Promise(ok => { v.onended = ok; setTimeout(ok, Math.min(max, v.duration || max) * 1000 + 1500); });
  r.stop(); await new Promise(ok => setTimeout(ok, 500));
  const u = new Uint8Array(await new Blob(parts).arrayBuffer()); let t = '';
  for (let i = 0; i < u.length; i += 32768) t += String.fromCharCode(...u.subarray(i, i + 32768));
  return btoa(t); }"""
out = Path(sys.argv[1])
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])
    pages = []
    for vid in sys.argv[2:]:
        page = b.new_page(locale="en-GB")
        page.set_default_timeout(400000)
        page.goto(f"https://www.youtube.com/watch?v={vid}&hl=en", wait_until="domcontentloaded")
        time.sleep(6)
        for name in ("Accept all", "Reject all"):
            btn = page.get_by_role("button", name=name)
            if btn.count():
                btn.first.click()
                time.sleep(5)
                break
        for _ in range(20):
            if not page.locator(".ad-showing").count():
                break
            skip = page.locator(".ytp-skip-ad-button, .ytp-ad-skip-button-modern")
            if skip.count() and skip.first.is_visible():
                skip.first.click(force=True)
            time.sleep(3)
        data = base64.b64decode(page.evaluate(REC, 300))
        (out / f"{vid}.audio.webm").write_bytes(data)
        print(vid, len(data), page.title().encode("ascii", "ignore").decode(), flush=True)
        page.close()
    b.close()
