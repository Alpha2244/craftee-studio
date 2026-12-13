# craftee-studio

Click **Run workflow** → AI writes the script → free voice → 20 workers render in parallel → one finished 9:16 video.

## One-time setup (PowerShell, in this folder)
```
git init -b main
git add .
git commit -m "craftee studio"
gh repo create craftee-studio --public --source=. --push
gh secret set GEMINI_API_KEY
gh secret set OPENROUTER_API_KEY
gh secret set GROQ_API_KEY
```
(Any one key is enough. Keep the repo public so Actions minutes are free.)

## Make a video
GitHub → Actions → **Make video** → Run workflow → type the idea (optionally paste your own script) → Run.
When it finishes, open the run and download the **final-video** artifact (kept 14 days). The post caption is in the run summary.

Or from PowerShell: `gh workflow run make_video.yml -f idea="Two friends find a giant egg"` then `gh run watch`.

## What is where
- `pipeline/` director (script), voice (TTS), plan (shots + chunks), render_chunk, merge
- `renderer/` 3D block-character renderer (three.js in headless Chrome) and `places.py` (8 places)
- `data/` measured look of the real reels (see SKILL.md)
