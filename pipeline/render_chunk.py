"""Render one chunk: python pipeline/render_chunk.py out/ <chunk id> out/chunks/chunk_00.mp4"""
import json, os, subprocess, sys
d, cid, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
ch = json.load(open(os.path.join(d, "chunks.json")))[cid]
os.makedirs(os.path.dirname(out), exist_ok=True)
here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, os.path.join(here, "..", "renderer", "render.py"), os.path.join(d, "scene.json"), out, "--start", str(ch["start"]), "--end", str(ch["end"])], check=True)
