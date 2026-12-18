"""After `voice.mjs import-audio`: replace the evenly-spread word times with the exact times the voice engine reported.
Usage: python3 apply_words.py <template_dir>"""
import json, sys
from pathlib import Path

T = Path(sys.argv[1])
wt = T / "word_times.json"
tp = T / "voice" / "timing.json"
if not wt.exists() or not tp.exists():
    print("no exact word times (fallback voice?), keeping the even spread")
    sys.exit(0)
exact = {int(k): v for k, v in json.loads(wt.read_text()).items()}
timing = json.loads(tp.read_text())
fixed = kept = 0
for ln in timing["lines"]:
    ws = exact.get(ln["index"])
    old = ln["words"]
    if not ws or len(ws) != len(old):
        kept += 1
        continue
    new = []
    for (tok, s, e), o in zip(ws, old):
        a = min(ln["end"], ln["start"] + 0.03 + s)
        b = min(ln["end"], ln["start"] + 0.03 + max(e, s + 0.05))
        new.append({"word": o["word"], "start": round(a, 3), "end": round(b, 3)})
    ln["words"] = new
    fixed += 1
tp.write_text(json.dumps(timing, indent=1))
print(f"exact word times applied to {fixed} lines; {kept} lines kept the even spread")
