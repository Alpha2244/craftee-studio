"""Idea -> script.json (cast, places, lines with expressions). Usage: python pipeline/director.py "idea text" out/script.json [--script-file my_script.txt]
If --script-file is given the user's own lines are used word for word; the model only assigns speakers/looks/places/expressions."""
from __future__ import annotations
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "renderer"))
from llm import ask_json  # noqa: E402
from places import PLACES  # noqa: E402
from things import THINGS  # noqa: E402
ACTIONS = ["none", "walk_to_other", "run_to_other", "point", "wave", "jump", "cheer", "shocked", "fall", "spin", "laugh"]

HAIR = ["short", "messy_short", "long", "bob", "pigtails", "ponytail", "slick", "bald"]
EXPR = ["neutral", "happy", "laugh", "sad", "angry", "scared"]

PROMPT = """You are the director of a 15-40 second vertical (9:16) Roblox-style short. Return ONLY JSON.
{task}
Rules: 2-3 characters max; 4-10 lines; each line is one short sentence (max 14 words); one clear beat per line; a turn or punchline at the end.
Pick places from: {places}.
Each character: id (lowercase word), voice "male" or "female", and a look with hex colours:
 {{"skin":"#rrggbb","hair":"#rrggbb","hair_style":one of {hair},"top":"#rrggbb","sleeves":"short"|"long"|"none","bottom":"#rrggbb","bottom_style":"pants"|"shorts"|"skirt","shoes":"#rrggbb" (optional),"socks":"#rrggbb" (optional),"lashes":true for girls,"accessories":[subset of "hood","backpack","glasses","cap","bow","necklace"]}}
Skin tones should vary naturally (e.g. #f1c9a5, #d9b48f, #9e7650, #6b4a32). Give characters clearly different outfits.
Each line: {{"speaker": id, "text": str, "expr": one of {expr}, "listener_expr": one of {expr},
 "action": one of {actions} (what the speaker DOES during the line: walk_to_other/run_to_other move next to the other character; point/wave/jump/cheer/shocked/fall/spin/laugh are gestures; "none" only for plain talking),
 "other_action": same list (what the other character does at the same time, usually a reaction) or "none"}}.
Make the story VISUAL: at least half of the lines need an action or reaction, characters should move, run, react with their body, not just stand and talk.
Story objects: list every object the story mentions as "things": [{{"kind": a short lowercase object name; use one of {kinds} when it fits, otherwise any simple name like "dragon_statue", "scene": scene index, "appears_line": line index (0-based), "vanishes_line": line index or null, "where": "center"|"left"|"right"|"held", "holder": character id (only if where is "held"), "anim": "bounce"|"wobble"|"shake"|"float"|"spin"|"grow"|"none"}}].
Places: change location whenever the story moves (every 2-4 lines is normal, up to 6 scenes, never the same place twice in a row): "scenes": [{{"place": one of the places, "from_line": 0}}, {{"place": ..., "from_line": line index where the story moves there}}]. Things belong to a scene index.
Output: {{"title": str, "scenes": [...], "things": [...], "cast": [...], "lines": [...], "caption": one-line post caption}}"""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("idea"); ap.add_argument("out"); ap.add_argument("--script-file")
    a = ap.parse_args()
    if a.script_file:
        task = "The user's own script is below. Use its lines word for word (split only into the lines given). Assign speakers.\nIDEA: " + a.idea + "\nSCRIPT:\n" + open(a.script_file, encoding="utf-8").read()
    else:
        task = "Write the script for this idea: " + a.idea
    data, who = ask_json(PROMPT.format(task=task, places=", ".join(PLACES), hair=HAIR, expr=EXPR, actions=ACTIONS, kinds=list(THINGS)))
    # validate / clamp so the renderer never gets something it cannot draw
    scenes = [x for x in data.get("scenes", []) if x.get("place") in PLACES][:6] or [{"place": data.get("place") if data.get("place") in PLACES else "village_meadow", "from_line": 0}]
    scenes[0]["from_line"] = 0; data["scenes"] = scenes; data["place"] = scenes[0]["place"]
    ids = {c.get("id") for c in data.get("cast", [])}
    data["cast"] = data.get("cast", [])[:3]
    for c in data["cast"]:
        L = c.setdefault("look", {})
        if L.get("hair_style") not in HAIR:
            L["hair_style"] = "short"
        L.setdefault("sleeves", "short"); L.setdefault("bottom_style", "pants")
        for k in ("skin", "hair", "top", "bottom"):
            if not str(L.get(k, "")).startswith("#"):
                L[k] = {"skin": "#d9b48f", "hair": "#3a2a22", "top": "#3b6fd1", "bottom": "#2b2b33"}[k]
    ids = {c["id"] for c in data["cast"]}
    lines = [l for l in data.get("lines", []) if l.get("speaker") in ids and str(l.get("text", "")).strip()]
    for l in lines:
        for k in ("expr", "listener_expr"):
            if l.get(k) not in EXPR:
                l[k] = "neutral"
        for k in ("action", "other_action"):
            if l.get(k) not in ACTIONS:
                l[k] = "none"
    if not data["cast"] or not lines:
        raise SystemExit("director returned no usable cast/lines")
    data["lines"] = lines; data["_model"] = who
    data["things"] = [t for t in data.get("things", []) if isinstance(t, dict) and isinstance(t.get("appears_line"), int)][:6]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(data, open(a.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"script ok ({who}): {len(lines)} lines, cast {[c['id'] for c in data['cast']]}, place {data['place']}")


if __name__ == "__main__":
    main()
