"""Makes a short sample in many free voices, measures each one's pitch and speed, and ranks them by how close they are to the target reel
(pitch ~178 Hz, ~4.7-5.3 words/s, almost no pauses). Usage: python3 voice_samples.py <outdir>"""
import asyncio, json, subprocess, sys, wave
from pathlib import Path
import numpy as np

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
TEXT = ("I'm the only kid at superhero school with no super power, so I've been faking one for a year to impress my crush. "
        "Her power is floating, and she can't turn it off. For laser eyes, I used two flashlights. For flying, a leaf blower.")
VOICES = ["en-US-GuyNeural", "en-US-AndrewNeural", "en-US-AndrewMultilingualNeural", "en-US-BrianNeural", "en-US-BrianMultilingualNeural",
          "en-US-ChristopherNeural", "en-US-EricNeural", "en-US-RogerNeural", "en-US-SteffanNeural",
          "en-US-AriaNeural", "en-US-JennyNeural", "en-US-MichelleNeural", "en-US-AvaNeural", "en-US-AvaMultilingualNeural",
          "en-US-EmmaNeural", "en-US-EmmaMultilingualNeural", "en-US-AnaNeural",
          "en-GB-RyanNeural", "en-GB-SoniaNeural", "en-AU-WilliamNeural", "en-AU-NatashaNeural"]
RATES = ["+0%", "+35%"]


async def make(v, rate, path):
    import edge_tts
    await edge_tts.Communicate(TEXT, v, rate=rate).save(str(path))


def analyse(mp3, is_wav=False):
    wav = mp3.with_suffix(".tmp16.wav") if is_wav else mp3.with_suffix(".wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ac", "1", "-ar", "16000", str(wav)], check=True)
    w = wave.open(str(wav)); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768; sr = w.getframerate()
    n = int(0.03 * sr); e = np.array([np.sqrt(np.mean(x[i:i + n] ** 2)) for i in range(0, len(x) - n, n)])
    f0 = []
    for i in range(0, len(x) - 4 * n, n * 2):
        if e[i // n] < e.max() * 0.08: continue
        s = x[i:i + 4 * n]; s = s - s.mean(); ac = np.correlate(s, s, "full")[len(s) - 1:]
        lo, hi = int(sr / 400), int(sr / 70); k = np.argmax(ac[lo:hi]) + lo
        if ac[k] / ac[0] > 0.4: f0.append(sr / k)
    wav.unlink()
    return float(np.median(f0)) if f0 else 0.0, len(x) / sr


def kokoro_samples():
    """Kokoro (free, local, no key): every English voice at 1.0x and 1.3x."""
    try:
        import soundfile as sf
        from kokoro import KPipeline
    except Exception as ex:  # noqa: BLE001
        print("kokoro not available:", str(ex)[:100]); return
    pipes = {}
    names = ["am_adam", "am_michael", "am_onyx", "am_fenrir", "am_eric", "am_echo", "am_liam", "am_puck", "am_santa",
             "af_heart", "af_bella", "af_nicole", "af_sarah", "af_sky", "af_nova", "af_aoede", "af_kore", "af_jessica", "af_river",
             "bm_george", "bm_daniel", "bm_lewis", "bm_fable", "bf_emma", "bf_isabella", "bf_alice", "bf_lily"]
    for v in names:
        lang = v[0]
        pipes.setdefault(lang, KPipeline(lang_code=lang))
        for sp in (1.0, 1.3):
            p = OUT / f"kokoro_{v}_{str(sp).replace('.', '')}x.wav"
            try:
                import numpy as _np
                chunks = [a for _, _, a in pipes[lang](TEXT, voice=v, speed=sp) if a is not None]
                audio = _np.concatenate([_np.asarray(c, dtype="float32") for c in chunks])
                sf.write(str(p), audio, 24000)
                f0, d = analyse(p.with_suffix(".mp3") if False else p, is_wav=True)
                wps = len(TEXT.split()) / d
                rows.append({"voice": "kokoro:" + v, "rate": f"{sp}x", "f0_hz": round(f0), "words_per_s": round(wps, 2), "file": p.name,
                             "distance": round(abs(f0 - 178) / 178 + abs(wps - 5.0) / 5.0, 3)})
                print(rows[-1], flush=True)
            except Exception as ex:  # noqa: BLE001
                print("failed kokoro", v, sp, str(ex)[:80], flush=True)


rows = []
kokoro_samples()
for v in VOICES:
    for r in RATES:
        p = OUT / f"{v.replace('en-', '').replace('Neural', '')}_{r.replace('+', 'plus').replace('%', '')}.mp3"
        try:
            asyncio.run(make(v, r, p))
            f0, d = analyse(p)
            wps = len(TEXT.split()) / d
            rows.append({"voice": v, "rate": r, "f0_hz": round(f0), "words_per_s": round(wps, 2), "file": p.name,
                         "distance": round(abs(f0 - 178) / 178 + abs(wps - 5.0) / 5.0, 3)})
            print(rows[-1], flush=True)
        except Exception as ex:  # noqa: BLE001
            print("failed", v, r, str(ex)[:80], flush=True)
rows.sort(key=lambda r: r["distance"])
(OUT / "ranking.json").write_text(json.dumps(rows, indent=1))
with open(OUT / "RANKING.txt", "w") as f:
    f.write("Target reel: pitch ~178 Hz, ~5 words/s. Smaller distance = closer. Listen to the top ones.\n\n")
    for r in rows:
        f.write(f"{r['distance']:.3f}  {r['file']:42s} pitch {r['f0_hz']} Hz  speed {r['words_per_s']} w/s\n")
print("done")
