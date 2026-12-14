"""Free voice for each line (edge-tts, espeak-ng fallback), each line stretched to a length proportional to its
word count so the engine's `voice.mjs import-audio` (which cuts by word count) lands every line exactly.
Usage: python3 voice_fit.py <template_dir> [voice]  -> writes <template_dir>/narration.wav"""
from __future__ import annotations
import asyncio, json, re, statistics, subprocess, sys, tempfile
from pathlib import Path

T = Path(sys.argv[1]).resolve()
VOICE = sys.argv[2] if len(sys.argv) > 2 else "en-US-GuyNeural"
RATE = sys.argv[3] if len(sys.argv) > 3 else "+35%"
story = json.loads((T / "story.json").read_text(encoding="utf-8"))
lines = [str(b["line"]) for b in story["beats"]]
tmp = Path(tempfile.mkdtemp())


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    return float(r.stdout.strip())


WORDS = {}   # line index -> [[word, start_s, end_s], ...] straight from the voice engine (exact word times)


async def edge(i, text):
    import edge_tts
    out = tmp / f"l{i}.mp3"
    try:
        com = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
    except TypeError:
        com = edge_tts.Communicate(text, VOICE, rate=RATE)
    ws = []
    with open(out, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                ws.append([ch["text"], ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7])
    WORDS[i] = ws
    return out


def one(i, text):
    try:
        p = asyncio.run(edge(i, text))
        if p.exists() and p.stat().st_size > 800:
            return p
    except Exception as e:  # noqa: BLE001
        print(f"edge-tts failed on line {i}: {str(e)[:100]}", flush=True)
    out = tmp / f"l{i}.wav"
    subprocess.run(["espeak-ng", "-v", "en-us", "-s", "165", "-w", str(out), text], check=True)
    return out


raw = [one(i, t) for i, t in enumerate(lines)]
words = [max(1, len(re.findall(r"\S+", re.sub(r"[\[\]*_]", "", t)))) for t in lines]
d = [dur(p) for p in raw]
k = statistics.median(x / w for x, w in zip(d, words))
parts = []
for i, (p, w, x) in enumerate(zip(raw, words, d)):
    target = w * k
    ratio = min(1.25, max(0.8, x / target))
    if i in WORDS:
        WORDS[i] = [[w, s / ratio, e / ratio] for w, s, e in WORDS[i]]
    out = tmp / f"f{i}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(p), "-af", f"atempo={ratio:.4f},apad", "-t", f"{target:.4f}",
                    "-ar", "44100", "-ac", "1", str(out)], check=True)
    parts.append(out)
lst = tmp / "list.txt"
lst.write_text("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:a", "pcm_s16le", str(T / "narration.wav")], check=True)
(T / "word_times.json").write_text(json.dumps(WORDS))
print(f"narration.wav: {len(lines)} lines, {sum(w*k for w in words):.1f}s, voice {VOICE}")
