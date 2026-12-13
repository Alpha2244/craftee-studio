---
name: craftee-roblox
description: Create short vertical Roblox-style animation reels in the @craftee_films look (characters, faces, outfits, places, camera, motion) from the reference vault, with automatic gap filling when something is missing. Use for any craftee / Roblox-style reel, scene or storyboard request.
---

# craftee-roblox

Recreates the @craftee_films Roblox reel look without Roblox Studio. All knowledge comes from `data/` (measured from the real reels). Never invent a style detail the data already answers.

## Look to match (from the data)
- Frame 9:16, 30 fps. Median cut 1.3 s; a reel has about 80-90 cuts. First shot of the hook is usually a medium shot.
- Default shot `ms`: subject height about 0.45 of frame, centred (x 0.5), feet at about y 0.79. About 86% of shots are eye level.
- Camera motion is mostly gentle: slow push-in, slight drift, subject-following. Full numbers per shot type: `data/libraries/camera_playbook.json`, cut patterns: `shot_sequences.json`.
- Burned-in captions (white text, key word green) are a later stage; leave them out unless asked.
- Never use Gemini hex colours as truth; use the measured palettes stored with each look and place.

## Data map (read only what the scene needs)
| Need | File / folder |
|---|---|
| Overview and style numbers | `data/libraries/creation_spec.json` |
| Characters and outfits (ids `look_NNN`, multi-view crops, measured palette, rig type) | `data/libraries/character_looks.json`, `data/characters/look_NNN/` |
| Places (palette, key objects, lighting, reference frames) | `data/libraries/backgrounds.json`, `data/backgrounds/<place>/` |
| Faces: expression, mouth, eyes, brows | `data/libraries/expression_library.json`, `data/expressions/` |
| Walk, run, jump and other actions; speeds in screen widths per second | `motion_library.json`, `movement_library.json`, `data/motion_refs/` |
| Glow, sparkle and other effects | `effects_library.json`, `data/effects_refs/` |
| Camera and editing | `camera_playbook.json`, `shot_sequences.json` |
| Known weak spots | `gaps.json`, `coverage.json` |

Look at the reference images (crops and sheets such as `data/characters/_overview.jpg`, `data/backgrounds/_sheet.jpg`) before describing a character or place.

## Workflow for every video
1. **Script to shots.** Break the story into cuts of about 1-2 s. For each cut write: shot size, angle, place, characters (look id), expression, action, camera motion, duration.
2. **Missing check (always).** For every character, outfit, place, object, expression, action and effect in the shot list run
   `python scripts/vault_lookup.py "<name>" --kind <place|look|expression|action|effect>`.
   EXACT = use it. CLOSE = use the closest match and say so. MISSING = go to the gap ladder.
3. **Print a missing list to the user before building**: one line per item, what is missing and which fallback was used.
4. **Build the scene spec** (shots JSON) using only vault ids, gap-library items and the numbers above.
5. **Render**: write the scene spec JSON (see `examples/test_scene.json`: world, characters with look colours and timed actions, shots with size/motion) and run `python renderer/render.py scene.json out.mp4 --scale 0.75`. Needs `pip install playwright` and Chrome; no GPU.
6. **Check**: compare framing numbers and look against the reference crops; fix before delivering.

## Gap ladder (never skip an item silently, never change the camera to hide a gap)
1. Closest vault match (state the substitute).
2. Look online: web-search the item (Roblox catalog or wiki, screenshots). Save one reference image.
3. Generate: `python scripts/gapfill.py "<name>" --kind object|outfit|place|character [--ref found.jpg]`.
   It uses a given reference, or generates a Roblox-style picture with an image model (OpenRouter and/or Gemini via env keys `OPENROUTER_API_KEY`, `GEMINI_API_KEY`), then a vision model turns the picture into a blocky parts list (`parts.json`) saved in `data/gap_library/`.
4. Show the user the preview and parts once and get approval before first use (`approved_by_user` flag in parts.json). Approved items are permanent.
5. If every provider fails, the script says so: use the closest match or ask the user for one reference image. Online images are used only to describe an item, never pasted into a video.

## Rules
- Do not fabricate faces or outfits that the data can answer; reuse look ids so characters stay consistent across cuts.
- Place names in the data are not perfectly merged (for example grassland / grassy_field / grassy_hills); pick the one whose reference frames match.
- Report what came from the vault, what was substituted, and what was generated.

## Renderer notes
- Places: `from places import world` (in `renderer/`), presets: grassy_hills, village_meadow, dark_forest, tundra_clearing, suburban_street, school_hallway, indoor_room, volcano_exterior. Put `spec["world"] = world("<name>")`; tweak colours/props per story.
- Look options per character: skin, hair, hair_style (short, messy_short, long, bob, pigtails, ponytail, slick, bald), top, sleeves (none/short/long), bottom, bottom_style (pants/shorts/skirt), socks, shoes, belt, pockets, lashes (girl face), accessories (hood, backpack, glasses, cap, bow, necklace).
- Colours: use the measured values from the vault crops (sample real pixels), not the model-guessed hex.

## Automatic pipeline (GitHub Actions)
`.github/workflows/make_video.yml` does the whole flow with no laptop: `pipeline/director.py` (AI script) -> `voice.py` (free TTS) -> `plan.py` (shots, chunks) -> 20 parallel `render_chunk.py` jobs -> `merge.py`. See README.md.

## Status
Data pack, lookup, gap-filler and the 3D renderer (blocky avatars, walk and talk, camera shots, 8 place presets, boy and girl looks with details) are ready. Character look is about half-way to the real reels: hair shapes, fabric folds, pocket outlines and armour/creature rigs are still approximations. Next: read looks straight from the vault, more outfits/actions, richer places. Voice, captions and music are not part of this skill yet.
