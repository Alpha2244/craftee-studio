"""Finds today's video idea: Gemini searches the web for what is working in Roblox-style story shorts, then writes an ORIGINAL premise
using the hook style of the channel's real reels. Output: idea.json {idea, keywords, why}. Usage: python3 research_idea.py <out.json> [posted.json]"""
from __future__ import annotations
import json, random, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from llm_text import ask_text  # noqa: E402

out = Path(sys.argv[1])
posted = []
if len(sys.argv) > 2 and Path(sys.argv[2]).exists():
    try:
        posted = [p.get("idea", "") for p in json.loads(Path(sys.argv[2]).read_text())][-40:]
    except Exception:  # noqa: BLE001
        posted = []
samples = json.loads((Path(__file__).parent / "script_samples.json").read_text(encoding="utf-8"))
hooks = [s["hook"] for s in samples if s.get("hook")]
random.shuffle(hooks)
hooks = hooks[:12]

prompt = f"""You find the next idea for a Roblox-style animated story short (30-55 seconds, vertical, fast narration, kids and teens audience).

STEP 1: search the web for what is working RIGHT NOW in short-form story/comedy content: trending topics, memes, school and
family situations, viral formats, seasonal events, popular Roblox-style story reel premises. Note 5-8 specific current things.
STEP 2: write 6 ORIGINAL story premises inspired by them. Each premise is ONE sentence that states a strange or funny situation with
an obvious escalation and a twist, in the style of the hooks below (the channel's own real reel openings). No real people, no brands as
jokes, no violence, nothing unsafe for kids, no copying of any existing video.
STEP 3: pick the single best premise for views and shares.

Channel's real hooks (style reference):
{chr(10).join('- ' + h for h in hooks)}

Premises already used (never repeat or closely copy):
{chr(10).join('- ' + p for p in posted) or '(none yet)'}

Answer with ONLY this JSON, nothing else:
{{"idea": "the chosen premise, one or two sentences", "why": "one sentence on why it should work now", "keywords": ["8-12 search keywords and hashtag words from the research and the premise"]}}"""

data = None
for search in (True, False):
    try:
        text, who = ask_text([("user", prompt)], temperature=0.9, max_tokens=4000, search=search)
        m = re.search(r"\{.*\}", text, re.S)
        data = json.loads(m.group(0))
        if data.get("idea"):
            print(f"idea from {who} (web search: {search}):", data["idea"], flush=True)
            break
    except Exception as e:  # noqa: BLE001
        print("research attempt failed:", str(e)[:200], flush=True)
        data = None
if not data:
    h = random.choice(hooks)
    data = {"idea": f"A new story in the style of this real hook, but with a different situation and twist: {h}", "why": "fallback", "keywords": ["roblox", "story", "funny"]}
    print("using the fallback idea", flush=True)
out.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
