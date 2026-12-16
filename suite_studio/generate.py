"""Gemini writes a new story (story.json + scenes/story.js) for the Roblox Shorts engine,
the engine checks it on this machine, and errors go back to Gemini until it passes (max tries).
Usage: python3 generate.py "<idea>" <template_dir> [tries]"""
from __future__ import annotations
import json, os, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from llm_text import ask_text  # noqa: E402

IDEA = sys.argv[1]
T = Path(sys.argv[2]).resolve()          # skill/template
SKILL = T.parent                           # skill/
TRIES = int(sys.argv[3]) if len(sys.argv) > 3 else 3


def read(p):
    return Path(p).read_text(encoding="utf-8", errors="replace")


def samples(n=6) -> str:
    """Real scripts from the user's own reels (vault transcripts): style reference only."""
    import random
    p = Path(__file__).parent / "script_samples.json"
    if not p.exists():
        return "(none)"
    items = [s for s in json.loads(p.read_text(encoding="utf-8")) if 28 <= (s.get("duration") or 0) <= 75 and len(s.get("text", "")) > 300]
    random.shuffle(items)
    return "\n\n".join(f"--- real reel {i+1} ({s['duration']:.0f} s, {s['wps']} words/s) ---\n{s['text']}" for i, s in enumerate(items[:n]))


def build_prompt() -> str:
    return f"""You write a new vertical Roblox-style short for the "Roblox Shorts" engine (three.js, deterministic scenes).
Everything you need is below: the engine docs, the script guide, the look rules and one complete WORKING example.

IDEA FROM THE USER: {IDEA}

HARD RULES
1. Write a NEW story for the idea. Never reuse the example's story, cast, outfits or places.
2. Script: 18-26 short lines, 40-55 seconds spoken, about 190-260 words. The narration is FAST (about 4.7 words per second), so keep
   sentences short and punchy. Line 1 is a hook that states the whole strange premise. Write like the REAL REELS below (same hook style,
   rhythm, humour, escalation and twist ending): borrow their style and structure, never their exact story, names or lines.
3. Output EXACTLY these three blocks, markers on their own line, nothing outside them:
===STORY_JSON===
(the full story.json)
===SCENE_JS===
(the full scene file, saved as scenes/story.js)
===END===
4. Every beat in story.json must have "scene": "story". Give each beat a "seconds" estimate (words / 4.7 + 0.25).
5. Keep in story.json: "format": "vertical", "fps": 30, "captions": false, "music": "audio/bg.mp3", "musicVolume": 0.12, "sound": {{"bed": "none", "music": -14}}.
   Add "caption": {{"words": 2, "keyColors": ["#3fd04b"]}} (white words, one green key word) and a "keys" list of the important words.
   Include a "places" plan like the example (name, lines, build, why for hand-built).
6. The scene file's overlay MUST call captions(env) (as in the example) so the words show on screen.
7. Use ONLY tools in api.md. Do NOT use pf.mjs, kitPlace, kits, or "Real models" (no network at render time).
   Build places with world({{...}}), indoor({{...}}) rooms, or by hand with box()/sign()/mat() like the example.
8. Every shot must have at least one character in it, aimed with d.shot(...) (or d.allowEmpty() for a thing-only shot).
   Keep people at least 4.4 studs apart, nobody inside a prop, wall or each other, nothing between camera and subject.
9. FAST EDITING like the real reels (median shot only 1.3-1.5 seconds, nothing longer than 2.5 s): cut INSIDE every line with d.cut
   into 2-4 sub-shots, change the PLACE at least every 2 lines (many different places, street, rooms, sky, rooftop, kitchen...),
   and insert quick close-ups of the key object or reaction between people shots. Vary the angles (face, medium, wide, low, over the
   shoulder, object close-up). Show every action the line names. Slow static scenes are a failure.
10. The file must be valid JavaScript (ES module), with `export default {{ async create(...) {{...}}, update(env) {{...}}, overlay(env) {{...}} }}`.

===== REAL REELS BY THIS CHANNEL (style reference) =====
{samples()}

===== api.md =====
{read(SKILL / 'api.md')}

===== look.md =====
{read(SKILL / 'look.md')}

===== script.md =====
{read(SKILL / 'script.md')}

===== EXAMPLE story.json =====
{read(T / 'story.json')}

===== EXAMPLE scenes/example-game.js =====
{read(T / 'scenes' / 'example-game.js')}

===== EXAMPLE scenes/balloons.js =====
{read(T / 'scenes' / 'balloons.js')}
"""


def extract(text: str):
    m = re.search(r"===STORY_JSON===\s*(.*?)\s*===SCENE_JS===\s*(.*?)\s*(?:===END===|$)", text, re.S)
    if not m:
        raise ValueError("answer is missing the ===STORY_JSON=== / ===SCENE_JS=== blocks")
    sj, js = m.group(1), m.group(2)
    sj = re.sub(r"^```(?:json)?\s*|\s*```$", "", sj.strip())
    js = re.sub(r"^```(?:javascript|js)?\s*|\s*```$", "", js.strip())
    return json.loads(sj), js


def fix_story(s: dict) -> dict:
    s.pop("example", None)
    s["format"], s["fps"], s["captions"] = "vertical", 30, False
    s["music"], s["musicVolume"], s["sound"] = "audio/bg.mp3", 0.12, {"bed": "none", "music": -14}
    s.setdefault("caption", {"words": 2, "keyColors": ["#3fd04b"]})
    s["voice"] = {"provider": "imported", "id": "edge-tts"}
    beats = s.get("beats") or []
    if not 8 <= len(beats) <= 40:
        raise ValueError(f"story has {len(beats)} beats, need 8-40")
    for b in beats:
        b["scene"] = "story"
        b.setdefault("style", "town")
        words = max(1, len(str(b["line"]).split()))
        if not b.get("seconds") or float(b["seconds"]) <= 0:
            b["seconds"] = round(words / 4.7 + 0.25, 2)
    return s


def run(cmd, timeout):
    try:
        r = subprocess.run(cmd, cwd=T, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + "\n" + (r.stderr or "")
    except subprocess.TimeoutExpired as e:
        return 124, ((e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")) + "\nTIMEOUT"


KEEP = re.compile(r"FAIL|\[page\]|Error|error|ISSUE at|PLACES:|CLIP|REFUSED|Cannot|undefined|not defined|is not|unexpected|Unexpected", re.I)


def problems(out: str):
    lines = [l.strip() for l in out.splitlines() if KEEP.search(l)]
    seen, uniq = set(), []
    for l in lines:
        k = re.sub(r"\d+(\.\d+)?", "#", l)[:120]
        if k not in seen:
            seen.add(k)
            uniq.append(l[:400])
    return uniq[:30]


def main():
    prompt = build_prompt()
    msgs = [("user", prompt)]
    best = None
    for attempt in range(1, TRIES + 1):
        print(f"=== attempt {attempt}/{TRIES}: asking the model ({len(prompt)//1000} KB prompt)", flush=True)
        try:
            text, who = ask_text(msgs)
            print(f"answer from {who}, {len(text)//1000} KB", flush=True)
            story, js = extract(text)
            story = fix_story(story)
        except Exception as e:  # noqa: BLE001
            print("BAD ANSWER:", str(e)[:300], flush=True)
            if attempt == TRIES:
                break
            msgs += [("model", "(invalid answer)"), ("user", f"Your answer could not be used: {str(e)[:400]}. Send the three blocks again, complete.")]
            continue
        (T / "story.json").write_text(json.dumps(story, indent=1), encoding="utf-8")
        (T / "scenes").mkdir(exist_ok=True)
        (T / "scenes" / "story.js").write_text(js, encoding="utf-8")
        # remove example voice leftovers
        for f in ("voice",):
            pass
        code, out = run(["node", "render.mjs", "stills"], 1200)
        probs = problems(out)
        print(f"stills exit {code}, {len(probs)} problem line(s)", flush=True)
        for p in probs:
            print("   ", p, flush=True)
        best = (story, js, probs)
        fatal = [p for p in probs if re.search(r"FAIL|\[page\]|Error|PLACES:|Cannot|not defined|nexpected", p)] or ([f"exit code {code}"] if code not in (0,) else [])
        if not fatal:
            print("PASSED the engine check", flush=True)
            if probs:
                print("(remaining notes are frame-check warnings only)", flush=True)
            break
        if attempt == TRIES:
            print("still failing after the last try", flush=True)
            break
        msgs += [("model", f"===STORY_JSON===\n{json.dumps(story)}\n===SCENE_JS===\n{js}\n===END==="),
                 ("user", "The engine ran your files and reported these problems (render.mjs stills). Fix ALL of them and send the three blocks again, complete, "
                          "same story unless a line must change:\n" + "\n".join(probs) + "\n" + (("\nLast lines of output:\n" + out[-1500:]) if not probs else ""))]
    if not best:
        sys.exit("no usable story was produced")
    story, js, probs = best
    fatal_left = [p for p in probs if re.search(r"FAIL|\[page\]|Error|PLACES:|Cannot|not defined|nexpected", p)]
    Path(T / "gen_report.txt").write_text("\n".join(probs), encoding="utf-8")
    if fatal_left:
        sys.exit("the story still has errors: " + " | ".join(fatal_left[:5]))
    print("story:", story.get("title"), "|", len(story["beats"]), "lines")


main()
