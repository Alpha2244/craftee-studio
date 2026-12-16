"""Writes the Instagram caption (SEO: keywords in the first line, short story teaser, call to action, hashtags) from the finished story.
Usage: python3 make_caption.py <story.json> <idea.json or ''> <out.txt>"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from llm_text import ask_text  # noqa: E402

story = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
idea = {}
if len(sys.argv) > 2 and sys.argv[2] and Path(sys.argv[2]).exists():
    idea = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
script = " ".join(str(b["line"]) for b in story["beats"])
prompt = f"""Write the Instagram Reel caption for this Roblox-style story short.

Script: {script}
Research keywords: {', '.join(idea.get('keywords', []))}

Rules:
- Line 1 (under 125 characters): a curiosity hook that also contains the main search keywords naturally. Instagram search reads this line.
- Then 1-2 short lines teasing the story WITHOUT giving away the twist, then ONE call to action (comment a guess, or follow for part 2).
- Then a blank line and 10-14 hashtags: 3 big (#roblox #robloxstory #funnystory), 5-6 mid-size topic hashtags from the story, 3-4 small niche ones. No banned or spammy tags.
- Plain text, a few emojis at most, no markdown, no quotes around it. Under 1800 characters in total.
Answer with the caption text only."""
text, who = ask_text([("user", prompt)], temperature=0.7, max_tokens=2000)
text = re.sub(r"^```\w*\s*|\s*```$", "", text.strip()).strip()
Path(sys.argv[3]).write_text(text[:2100], encoding="utf-8")
print(f"caption from {who}:\n{text[:2100]}")
