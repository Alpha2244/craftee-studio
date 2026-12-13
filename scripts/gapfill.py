"""Fill a missing item (object / outfit / place) so the skill never has to skip it.

  python scripts/gapfill.py "wooden treasure chest" --kind object [--ref path/to/found_online.jpg]

Ladder: (a) a reference image given with --ref (found online by Claude via web search) ->
        (b) otherwise generate one in Roblox style with an image model (OpenRouter and/or Gemini) ->
        (c) a vision model turns the picture into a blocky PARTS LIST (parts.json) the renderer builds from ->
        (d) saved to data/gap_library/<kind>/<slug>/ so it is reusable next time.
Keys (env): OPENROUTER_API_KEY, GEMINI_API_KEY (either one is enough). Models are discovered live; override with
OPENROUTER_IMAGE_MODELS, GEMINI_IMAGE_MODELS, GEMINI_VISION_MODELS, OPENROUTER_VISION_MODELS (comma lists).
Nothing is invented silently: if every provider fails it exits non-zero and says so, and the caller uses the closest vault match.
"""
from __future__ import annotations
import argparse, base64, json, os, re, sys, urllib.error, urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "craftee-skill/1.0", "Accept": "application/json"}
OR = "https://openrouter.ai/api/v1"
GB = "https://generativelanguage.googleapis.com/v1beta"
STYLE = ("Roblox game style: blocky low-poly shapes, flat bright colours, plastic material, simple clean lighting, "
         "single object centred on a plain light-grey background, 3/4 front view, no text, no watermark.")


def _req(url, payload=None, headers=None, timeout=90):
    h = {**UA, **(headers or {})}
    if payload is not None:
        h["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=None if payload is None else json.dumps(payload).encode(), headers=h)
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _csv(name, default=None):
    v = os.environ.get(name, "").strip()
    return [x.strip() for x in v.split(",") if x.strip()] if v else (default or [])


def or_models(kind):  # kind: "image" output or "vision" input
    ov = _csv("OPENROUTER_IMAGE_MODELS" if kind == "image" else "OPENROUTER_VISION_MODELS")
    if ov:
        return ov
    try:
        data = _req(f"{OR}/models").get("data", [])
    except Exception as e:  # noqa: BLE001
        print(f"[gapfill] openrouter model list failed: {e}", file=sys.stderr); return []
    out = []
    for m in data:
        a = m.get("architecture") or {}
        free = str(m.get("id", "")).endswith(":free")
        if kind == "image" and "image" in (a.get("output_modalities") or []):
            out.append((0 if free else 1, m["id"]))
        if kind == "vision" and free and "image" in (a.get("input_modalities") or []):
            out.append((0, m["id"]))
    return [i for _, i in sorted(out)][:5]


def g_models(kind):
    ov = _csv("GEMINI_IMAGE_MODELS" if kind == "image" else "GEMINI_VISION_MODELS")
    if ov:
        return ov
    try:
        data = _req(f"{GB}/models?key={os.environ['GEMINI_API_KEY']}&pageSize=200").get("models", [])
    except Exception as e:  # noqa: BLE001
        print(f"[gapfill] gemini model list failed: {e}", file=sys.stderr); return []
    names = [m["name"].split("/")[-1] for m in data if "generateContent" in m.get("supportedGenerationMethods", [])]
    if kind == "image":
        return [n for n in names if "image" in n][:4]
    return [n for n in names if "flash" in n and "image" not in n][:4]


def _save_b64(b64, path):
    with open(path, "wb") as f:
        f.write(base64.b64decode(b64))


def gen_image(prompt, out):
    full = f"{prompt}. {STYLE}"
    if os.environ.get("OPENROUTER_API_KEY"):
        for m in or_models("image"):
            try:
                d = _req(f"{OR}/chat/completions", {"model": m, "modalities": ["image", "text"],
                         "messages": [{"role": "user", "content": full}]},
                         {"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"]}, 150)
                for im in (d["choices"][0]["message"].get("images") or []):
                    url = im["image_url"]["url"]
                    if url.startswith("data:"):
                        _save_b64(url.split(",", 1)[1], out); return f"openrouter:{m}"
            except Exception as e:  # noqa: BLE001
                print(f"[gapfill] openrouter image {m}: {str(e)[:120]}", file=sys.stderr)
    if os.environ.get("GEMINI_API_KEY"):
        for m in g_models("image"):
            try:
                d = _req(f"{GB}/models/{m}:generateContent?key={os.environ['GEMINI_API_KEY']}",
                         {"contents": [{"parts": [{"text": full}]}],
                          "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]}}, None, 150)
                for p in d["candidates"][0]["content"]["parts"]:
                    inl = p.get("inlineData") or p.get("inline_data")
                    if inl:
                        _save_b64(inl["data"], out); return f"gemini:{m}"
            except Exception as e:  # noqa: BLE001
                print(f"[gapfill] gemini image {m}: {str(e)[:120]}", file=sys.stderr)
    return None


PARTS_PROMPT = """Look at this picture of "{name}" ({kind}). Describe how to BUILD it from simple Roblox-style blocks.
Return ONLY JSON: {{"name": str, "overall_size_studs": {{"w": n, "h": n, "d": n}},
"parts": [{{"id": str, "shape": "block|cylinder|wedge|sphere|cone", "size": [w,h,d], "position": [x,y,z] (centre, y up, origin at bottom centre of the object),
"rotation_deg": [x,y,z], "color_hex": "#RRGGBB", "material": "plastic|wood|metal|glass|neon|grass|stone|fabric", "notes": str}}],
"anchor": "ground|hand|head|wall", "colors_main": [hex,...]}}
Use 4-25 parts. Keep proportions faithful to the picture. Sizes in studs (a Roblox character is about 5 studs tall)."""


def describe_parts(img, name, kind):
    b64 = base64.b64encode(open(img, "rb").read()).decode()
    prompt = PARTS_PROMPT.format(name=name, kind=kind)
    jr = lambda t: json.loads(re.search(r"\{.*\}", t, re.S).group(0))  # noqa: E731
    if os.environ.get("GEMINI_API_KEY"):
        for m in g_models("vision"):
            try:
                d = _req(f"{GB}/models/{m}:generateContent?key={os.environ['GEMINI_API_KEY']}",
                         {"contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/png", "data": b64}}]}],
                          "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}, None, 120)
                return jr(d["candidates"][0]["content"]["parts"][0]["text"]), f"gemini:{m}"
            except Exception as e:  # noqa: BLE001
                print(f"[gapfill] gemini vision {m}: {str(e)[:120]}", file=sys.stderr)
    if os.environ.get("OPENROUTER_API_KEY"):
        for m in or_models("vision"):
            try:
                d = _req(f"{OR}/chat/completions", {"model": m, "temperature": 0.2, "max_tokens": 6000, "messages": [{"role": "user", "content": [
                    {"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}}]}]},
                    {"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"]}, 120)
                return jr(d["choices"][0]["message"]["content"]), f"openrouter:{m}"
            except Exception as e:  # noqa: BLE001
                print(f"[gapfill] openrouter vision {m}: {str(e)[:120]}", file=sys.stderr)
    return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("--kind", default="object", choices=["object", "outfit", "place", "character"])
    ap.add_argument("--ref", help="reference image found online / sent by the user (skips generation)")
    a = ap.parse_args()
    slug = re.sub(r"[^a-z0-9]+", "_", a.name.lower()).strip("_")
    d = os.path.join(HERE, "data", "gap_library", a.kind, slug)
    os.makedirs(d, exist_ok=True)
    img = os.path.join(d, "ref.png")
    src = "user_or_web_reference"
    if a.ref:
        with open(a.ref, "rb") as s, open(img, "wb") as t:
            t.write(s.read())
    else:
        src = gen_image(f"{a.name}", img)
        if not src:
            print(json.dumps({"status": "FAILED", "why": "no image provider produced a picture", "next": "use closest vault match or ask the user for a reference"}))
            return 2
    parts, vsrc = describe_parts(img, a.name, a.kind)
    if not parts:
        print(json.dumps({"status": "FAILED", "why": "vision step failed", "reference_saved": img}))
        return 3
    parts["_meta"] = {"reference_source": src, "parts_source": vsrc, "approved_by_user": False}
    json.dump(parts, open(os.path.join(d, "parts.json"), "w"), indent=1)
    print(json.dumps({"status": "OK", "folder": d, "reference": img, "parts": len(parts.get("parts", [])),
                      "needs_user_approval": True}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
