"""script.json -> one audio file per line + timing.json. Free TTS: edge-tts (Microsoft voices, word timings later) ->
espeak-ng (offline, robotic) -> silence (reading speed) as the last resort. Usage: python pipeline/voice.py out/script.json out/"""
from __future__ import annotations
import asyncio, json, os, shutil, subprocess, sys

VOICES = {"male": ["en-US-GuyNeural", "en-US-ChristopherNeural", "en-US-EricNeural"], "female": ["en-US-JennyNeural", "en-US-AriaNeural", "en-US-MichelleNeural"]}
PITCH = ["+0Hz", "+6Hz", "-6Hz"]


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def edge(text, voice, pitch, out):
    import edge_tts
    asyncio.run(edge_tts.Communicate(text, voice, pitch=pitch, rate="+4%").save(out))
    return os.path.exists(out) and os.path.getsize(out) > 500


def espeak(text, female, out):
    if not shutil.which("espeak-ng"):
        return False
    wav = out.replace(".mp3", ".wav")
    subprocess.run(["espeak-ng", "-v", "en-us+f3" if female else "en-us+m3", "-s", "165", "-w", wav, text], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, out], check=True)
    return True


def silence(text, out):
    secs = max(1.0, len(text.split()) * .38)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{secs:.2f}", out], check=True)


def main():
    script = json.load(open(sys.argv[1], encoding="utf-8")); outdir = sys.argv[2]; os.makedirs(outdir, exist_ok=True)
    voice_of = {c["id"]: (c.get("voice") == "female", i) for i, c in enumerate(script["cast"])}
    t, items, used = 1.4, [], set()   # 1.4 s establishing shot + walk-in before the first line
    for i, l in enumerate(script["lines"]):
        female, ci = voice_of[l["speaker"]]
        path = os.path.join(outdir, f"line_{i:02d}.mp3"); how = None
        try:
            if edge(l["text"], VOICES["female" if female else "male"][ci % 3], PITCH[ci % 3], path):
                how = "edge-tts"
        except Exception as e:  # noqa: BLE001
            print(f"[voice] edge-tts failed on line {i}: {str(e)[:100]}", file=sys.stderr)
        if not how:
            try:
                if espeak(l["text"], female, path):
                    how = "espeak-ng"
            except Exception as e:  # noqa: BLE001
                print(f"[voice] espeak failed: {e}", file=sys.stderr)
        if not how:
            silence(l["text"], path); how = "SILENT"
        d = dur(path); used.add(how)
        items.append({"i": i, "speaker": l["speaker"], "text": l["text"], "file": path, "start": round(t, 3), "dur": round(d, 3)})
        t += d + .28
    json.dump({"lines": items, "total": round(t + .4, 3), "engines": sorted(used)}, open(os.path.join(outdir, "timing.json"), "w"), indent=1)
    print("voice done:", sorted(used), "total", round(t + .4, 1), "s")
    if "SILENT" in used:
        print("WARNING: some lines have no voice (all TTS engines failed)", file=sys.stderr)


if __name__ == "__main__":
    main()
