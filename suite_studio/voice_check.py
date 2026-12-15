"""Checks a Fish Audio key + voice id: makes one short sample with the FREE model (s2.1-pro-free).
Key comes only from the FISH_API_KEY secret. Usage: python3 voice_check.py <voice_id> <speed> <outdir>"""
import json, os, sys, urllib.error, urllib.request
from pathlib import Path

vid, speed, out = sys.argv[1].strip(), float(sys.argv[2] or 1.0), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
key = os.environ.get("FISH_API_KEY", "")
if not key:
    sys.exit("PROBLEM: the secret FISH_API_KEY is empty. Add it in repo Settings > Secrets and variables > Actions.")
if "/" in vid:
    vid = vid.rstrip("/").split("/")[-1].split("?")[0]
    print("voice id taken from the link:", vid)
text = ("I'm the only kid at superhero school with no super power, so I've been faking one for a year. "
        "For laser eyes, I used two flashlights. For flying, a leaf blower. And it was all going great, until Tuesday.")
body = {"text": text, "reference_id": vid, "format": "mp3", "latency": "normal", "prosody": {"speed": speed}}
req = urllib.request.Request("https://api.fish.audio/v1/tts", data=json.dumps(body).encode(), method="POST",
                             headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "model": "s2.1-pro-free"})
try:
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    (out / "sample.mp3").write_bytes(data)
    print(f"OK: {len(data)//1024} KB of audio written to sample.mp3 (free model s2.1-pro-free, speed {speed})")
except urllib.error.HTTPError as e:
    msg = e.read().decode(errors="replace")[:300]
    hints = {401: "the API key is wrong or not saved correctly in the secret",
             402: "this voice or model needs credit (not free)",
             404: "the voice id does not exist (check the id, it is the last part of the voice link)",
             422: "the request was rejected (voice id format?)"}
    (out / "error.txt").write_text(f"HTTP {e.code}: {hints.get(e.code, 'unknown')}\n{msg}")
    sys.exit(f"PROBLEM: HTTP {e.code}: {hints.get(e.code, 'unknown')} | {msg}")
