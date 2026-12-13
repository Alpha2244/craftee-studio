"""Fallback chain for a story object:  1) ready-made preset  2) saved earlier result (data/gap_library)  3) AI designs it from blocks (text model)  4) plain box.
Every result is cached in data/gap_library/object/<name>/parts.json so the same object is never designed twice."""
from __future__ import annotations
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "renderer"))
from things import THINGS, thing  # noqa: E402

PROMPT = """Design a simple Roblox-style 3D object: "{name}". Build it from 3-12 chunky blocky parts, flat bright colours.
Return ONLY JSON: {{"parts":[{{"shape":"block|cylinder|sphere|cone","size":[w,h,d],"position":[x,y,z],"rotation_deg":[x,y,z],"color_hex":"#rrggbb","material":"plastic|wood|metal|neon"}}]}}
Units are studs (a character is 5 studs tall; most objects are 1-4 studs). Origin = bottom centre, y is up, the object stands on y=0, front faces +z."""


def slug(n): return re.sub(r"[^a-z0-9]+", "_", str(n).lower()).strip("_") or "object"


def fill(kind: str):
    """returns (parts, how)"""
    k = slug(kind)
    if k in THINGS:
        return thing(k), "preset"
    cache = os.path.join(HERE, "..", "data", "gap_library", "object", k, "parts.json")
    if os.path.exists(cache):
        try:
            return json.load(open(cache))["parts"], "saved earlier"
        except Exception:  # noqa: BLE001
            pass
    try:
        from llm import ask_json
        data, who = ask_json(PROMPT.format(name=kind))
        parts = [p for p in data.get("parts", []) if isinstance(p, dict) and isinstance(p.get("size"), list) and len(p["size"]) == 3 and isinstance(p.get("position"), list) and len(p["position"]) == 3][:14]
        for p in parts:
            p.setdefault("shape", "block"); p.setdefault("color_hex", "#cccccc"); p["shape"] = p["shape"] if p["shape"] in ("block", "cylinder", "sphere", "cone") else "block"
            if not str(p["color_hex"]).startswith("#"):
                p["color_hex"] = "#cccccc"
            p["size"] = [max(.1, min(8.0, float(v))) for v in p["size"]]
        if len(parts) >= 2:
            os.makedirs(os.path.dirname(cache), exist_ok=True); json.dump({"parts": parts, "made_by": who}, open(cache, "w"))
            return parts, f"AI-designed from blocks ({who})"
    except Exception as e:  # noqa: BLE001
        print(f"[things] could not design '{kind}': {str(e)[:120]}", file=sys.stderr)
    return thing("box"), "plain box (fallback)"
