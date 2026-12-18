"""Gemini writes a new story (story.json + scenes/story.js) for the Roblox Shorts engine,
the engine checks it on this machine, and errors go back to Gemini until it passes (max tries).
Usage: python3 generate.py "<idea>" <template_dir> [tries]"""
from __future__ import annotations
import json, os, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from llm_text import ask_text, ask_vision  # noqa: E402

IDEA = sys.argv[1]
T = Path(sys.argv[2]).resolve()          # skill/template
SKILL = T.parent                           # skill/
TRIES = int(sys.argv[3]) if len(sys.argv) > 3 else 3


def read(p):
    return Path(p).read_text(encoding="utf-8", errors="replace")


def samples(n=4) -> str:
    """Real scripts from the user's own reels (vault transcripts): style reference only."""
    import random
    p = Path(__file__).parent / "script_samples.json"
    if not p.exists():
        return "(none)"
    items = [s for s in json.loads(p.read_text(encoding="utf-8")) if 28 <= (s.get("duration") or 0) <= 75 and len(s.get("text", "")) > 300]
    random.shuffle(items)
    return "\n\n".join(f"--- real reel {i+1} ({s['duration']:.0f} s, {s['wps']} words/s) ---\n{s['text']}" for i, s in enumerate(items[:n]))



KITS_FILE = Path(os.environ.get("KITS_FILE", ""))
KIT_IDS: dict = {}


def kit_catalog() -> dict:
    """{kit id: title} from `node pf.mjs kits` (one 'id  Title' per line). Empty = kits are off for this run."""
    if os.environ.get("KITS_OFF") == "1" or not KITS_FILE.name or not KITS_FILE.exists():
        return {}
    out = {}
    for line in KITS_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^([a-z0-9][a-z0-9_-]{5,})\s+(.+)$", line.strip())
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def kit_rule() -> str:
    global KIT_IDS
    KIT_IDS = kit_catalog()
    if not KIT_IDS:
        return "   PLACE ORDER for every place: (1) a suite kit if one existed (none are available this run), (2) a place you build yourself by hand from box()/sign()/mat() when the story needs something special, (3) the suite library world({...}) / indoor({...}) rooms when your own build is not good or not needed. Do NOT use kitPlace or kits."
    cat = "\n".join(f"     {k}  {t}" for k, t in KIT_IDS.items())
    return ("   REAL PLACES FROM KITS: build each place from one of the Polyfork KITS below whenever one fits the place (school, hospital, cafe, farm, halloween,\n"
            "   airport, coast, medieval village...). In api.md read 'Places from kits': `await loadKit('<kit-id>')` in create(), then\n"
            "   `kitPlace({ kit: '<kit-id>', mode: 'room' | 'yard', seed: N, at: [x, 0, 0] })` (rooms far away from the street: x 300, 420, 540...), scene.add(place.root).\n"
            "   Do NOT pass inside/outside/must/floor/walls lists (you cannot see the part ids): let the kit choose. Use ONLY kit ids from this catalog, copied exactly.\n"
            "   PLACE ORDER for every place: (1) a kit from the catalog whenever one fits (\"build\": \"kit:<kit-id>\"); (2) if no kit fits, build the place yourself by hand from\n"
            "   box()/sign()/mat() (\"build\": \"hand\" with a \"why\"); (3) if your own build is not possible or looks poor, use the suite library world()/indoor() rooms.\n"
            "   Use a different kit for different places; give each kitPlace a different seed.\n"
            "   KIT CATALOG (id  title):\n" + cat)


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
7. Use ONLY tools in api.md. d.shot kinds are ONLY: face, medium, wide, low, top, ots, two (there is NO "closeUp" kind; for close-ups use d.closeUp(c, ...) or d.shot("face", ...)). Do NOT use pf.mjs commands, "node pf.mjs get", or individual Polyfork model ids (nothing can be searched while you write).
{kit_rule()}8. Every shot must have at least one character in it, aimed with d.shot(...) (or d.allowEmpty() for a thing-only shot).
   Keep people at least 4.4 studs apart, nobody inside a prop, wall or each other, nothing between camera and subject.
9. Camera, shots, cuts, characters, outfits, places and animation: do it exactly the way the two WORKING examples and look.md do it. Copy their
   helper calls, camera distances, lens values and framing patterns literally and change only the story content (who, where, what happens).
   Do not invent your own camera rules or framings.
10. The file must be valid JavaScript (ES module), with `export default {{ async create(...) {{...}}, update(env) {{...}}, overlay(env) {{...}} }}`.
11. THE PICTURE MUST SHOW WHAT THE LINE SAYS. Give every beat in story.json a "show" field: one plain sentence of what must be visible while the line is spoken
   (who, their pose, what is in their hands, where). Example: "the mayor sits on the sofa holding a popcorn box, the others sit beside him". Then build exactly that in
   the scene code and keep it on screen for the whole line, with a shot that frames it (d.shot 'wide' or 'two' when several people are involved, never one standing person
   when the line is about a group). Abstract lines (a dream, a hologram, a memory) need a visible picture: show the sleeper in bed, then a bright panel/sign or burst above them.
   HOW (use these, they are in api.md): sitting = a box seat as a prop, the character placed on top of it with c.pose({{ legL: [90, 0], legR: [90, 0] }}); holding = place a prop
   at the hand every frame (api.md, 'Hold something in a hand') with the arm raised; sleeping = a bed box, the character lying on it (c.root.rotation.x = D(-90) at the bed's
   height; then check the stills), c.setFace('sleep'); a group = every named person is in the shot, doing something, never all standing in a row.

===== REAL REELS BY THIS CHANNEL (style reference) =====
{samples()}

===== api.md =====
{read(SKILL / 'api.md')}

===== look.md =====
{read(SKILL / 'look.md')}

===== script.md =====
{read(SKILL / 'script.md')}

===== examples.md =====
{read(SKILL / 'examples.md') if (SKILL / 'examples.md').exists() else ''}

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



def fetch_kits(story, js) -> list:
    """Download every kit the story uses (node pf.mjs place <id>). Returns problem lines; empty = fine."""
    if not KIT_IDS:
        return []
    ids = set(re.findall(r"loadKit\(\s*['\"]([^'\"]+)['\"]", js))
    ids |= {str(pl.get("build", ""))[4:] for pl in story.get("places", []) if str(pl.get("build", "")).startswith("kit:")}
    bad = []
    for i in sorted(ids):
        if i not in KIT_IDS:
            bad.append(f"KITFAIL: kit id '{i}' is not in the catalog; copy an id exactly from the KIT CATALOG or build that place another way")
            continue
        if (T / "models" / "kits" / f"{i}.json").exists():
            continue
        code, out = run(["node", "pf.mjs", "place", i], 600)
        if code != 0 or not (T / "models" / "kits" / f"{i}.json").exists():
            print(f"kit {i} download failed: {out[-300:]}", flush=True)
            bad.append(f"KITFAIL: kit '{i}' could not be downloaded; use a different kit or world()/indoor()/hand-built boxes for that place")
        else:
            print(f"kit {i}: downloaded", flush=True)
    return bad


def visual_review(story) -> list:
    """The suite's own step 6: someone LOOKS at the stills sheet. A vision model does it; failure to review is never fatal."""
    sheet = T / "stills" / "sheet.jpg"
    if not sheet.exists() or os.environ.get("VISUAL_REVIEW", "1") == "0":
        return []
    lines = [b["line"] for b in story["beats"]]
    shows = [b.get("show", "") for b in story["beats"]]
    q = ("This picture is a contact sheet: one still from each beat of a Roblox-style vertical short, in reading order (left to right, top to bottom), "
         f"{len(lines)} beats. For each beat, the narration line and what must be visible:\n" +
         "\n".join(f"{i+1}. LINE: {l} | MUST SHOW: {shows[i] or '(not stated)'}" for i, l in enumerate(lines)) +
         "\n\nReport problems, one per line. Two kinds only.\n"
         "`ACTION beat N: <what is missing>`: the still does not show what the line / MUST SHOW says (people standing when they should sit or sleep, "
         "an empty hand instead of the named object, someone missing from a group, the named thing not visible).\n"
         "`VISUAL beat N: <problem>`: the face is not visible or is cut off; only legs/torso/furniture/a wall fills the frame; the frame is mostly empty or dark; the camera is inside an object.\n"
         "Do not comment on art style. A single still can miss an action that happens later in the line: only report what is clearly wrong. If everything is fine answer exactly: OK")
    try:
        ans = ask_vision(q, str(sheet))
    except Exception as e:  # noqa: BLE001
        print("visual review skipped:", str(e)[:200], flush=True)
        return []
    bad = [l.strip() for l in ans.splitlines() if l.strip().startswith(("VISUAL", "ACTION"))]
    print(f"visual review: {len(bad)} defect line(s)", flush=True)
    for l in bad[:12]:
        print("   ", l, flush=True)
    return bad[:12]


def write_files(story, js):
    (T / "story.json").write_text(json.dumps({**story, "beats": [{k: v for k, v in b.items() if k != "show"} for b in story["beats"]]}, indent=1), encoding="utf-8")  # "show" is for the reviewer only
    (T / "scenes").mkdir(exist_ok=True)
    (T / "scenes" / "story.js").write_text(js, encoding="utf-8")


def repair(js: str) -> str:
    """Fix the mistakes the writer model makes again and again, so they never cost a whole attempt."""
    js = re.sub(r"(d\.shot\(\s*)(['\"])(?:closeUp|closeup|close-up|close|medium-close|mcu|cu)\2", r"\1'face'", js)
    js = re.sub(r"(d\.shot\(\s*)(['\"])(?:wideShot|establishing|full|long)\2", r"\1'wide'", js)
    return js


KITFAILS = [0]
PASSING = [None]
REVIEWS = [0]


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
        js = repair(js)
        write_files(story, js)
        # remove example voice leftovers
        for f in ("voice",):
            pass
        kitbad = fetch_kits(story, js)
        if kitbad:
            KITFAILS[0] += 1
            if KITFAILS[0] >= 2 and KIT_IDS:      # kits keep failing: give up on them, the video still gets made
                KIT_IDS.clear()
                os.environ["KITS_OFF"] = "1"
                kitbad.append("From now on do NOT use kits at all (no loadKit/kitPlace, no kit: places): use world(), indoor() and hand-built boxes only.")
            code, out = 1, "\n".join(kitbad)
            probs = kitbad
            print("kit problems:", *kitbad, sep="\n   ", flush=True)
        else:
            code, out = run(["node", "render.mjs", "stills"], 1200)
            probs = problems(out)
        print(f"stills exit {code}, {len(probs)} problem line(s)", flush=True)
        for p in probs:
            print("   ", p, flush=True)
        best = (story, js, probs)
        fatal = [p for p in probs if re.search(r"KITFAIL|FAIL|\[page\]|Error|PLACES:|Cannot|not defined|nexpected", p)] or ([f"exit code {code}"] if code not in (0,) else [])
        if not fatal:
            print("PASSED the engine check", flush=True)
            if probs:
                print("(remaining notes are frame-check warnings only)", flush=True)
            PASSING[0] = (story, js, [p for p in probs if not p.startswith(("VISUAL", "ACTION"))])
            vis = visual_review(story) if REVIEWS[0] < 2 else []
            REVIEWS[0] += 1
            if len(vis) < 2 or attempt == TRIES:
                break
            probs = probs + vis
            out = out + "\nThe stills sheet was looked at by a reviewer. Fix these shots: ACTION lines mean the picture must really show what the line says (poses, held objects, every person of a group); VISUAL lines mean framing (face visible, subject centred, nothing dark filling the frame)."
            best = (story, js, [p for p in probs if not p.startswith(('VISUAL', 'ACTION'))])
        if attempt == TRIES:
            print("still failing after the last try", flush=True)
            break
        msgs += [("model", f"===STORY_JSON===\n{json.dumps(story)}\n===SCENE_JS===\n{js}\n===END==="),
                 ("user", "The engine ran your files and reported these problems (render.mjs stills). Fix ALL of them and send the three blocks again, complete, "
                          "same story unless a line must change:\n" + "\n".join(probs) + "\n" + (("\nLast lines of output:\n" + out[-1500:]) if not probs else ""))]
    if not best:
        sys.exit("no usable story was produced")
    story, js, probs = best
    if PASSING[0] and [p for p in probs if re.search(r"KITFAIL|FAIL|\[page\]|Error|PLACES:|Cannot|not defined|nexpected", p)]:
        print("the last try broke something; going back to the last version that passed the engine check", flush=True)
        story, js, probs = PASSING[0]
        write_files(story, js)
    fatal_left = [p for p in probs if re.search(r"KITFAIL|FAIL|\[page\]|Error|PLACES:|Cannot|not defined|nexpected", p)]
    Path(T / "gen_report.txt").write_text("\n".join(probs), encoding="utf-8")
    if fatal_left:
        sys.exit("the story still has errors: " + " | ".join(fatal_left[:5]))
    print("story:", story.get("title"), "|", len(story["beats"]), "lines")


main()
