"""Render a scene spec (JSON) to an mp4:  python renderer/render.py scene.json out.mp4 [--scale 0.75]
Uses headless Chrome (software WebGL) + three.js, then ffmpeg. No GPU needed."""
from __future__ import annotations
import argparse, base64, functools, http.server, json, os, shutil, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))


def chrome_path():
    for c in (os.environ.get("CHROME_PATH"), shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser")):
        if c and os.path.exists(c):
            return c
    return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("spec"); ap.add_argument("out"); ap.add_argument("--scale", type=float, default=1.0); ap.add_argument("--start", type=int, default=0); ap.add_argument("--end", type=int, default=-1)
    a = ap.parse_args()
    spec = json.load(open(a.spec, encoding="utf-8"))
    spec["width"] = int(spec.get("width", 720) * a.scale) // 2 * 2; spec["height"] = int(spec.get("height", 1280) * a.scale) // 2 * 2
    fps = spec.get("fps", 30); n = int(round(spec["duration"] * fps))
    from playwright.sync_api import sync_playwright
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=HERE)
    handler.log_message = lambda *x, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
    tmp = tempfile.mkdtemp()
    with sync_playwright() as p:
        kw = {"executable_path": chrome_path()} if chrome_path() else {}
        b = p.chromium.launch(args=["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"], **kw)
        pg = b.new_page(viewport={"width": spec["width"], "height": spec["height"]})
        pg.on("pageerror", lambda e: print("page error:", e, file=sys.stderr))
        pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/scene.html"); pg.wait_for_function("window.setup !== undefined")
        pg.evaluate("s => window.setup(s)", spec)
        end = n if a.end < 0 else min(a.end, n)
        for i in range(a.start, end):
            url = pg.evaluate("t => window.frame(t)", i / fps)
            open(os.path.join(tmp, f"f{i - a.start:05d}.jpg"), "wb").write(base64.b64decode(url.split(",", 1)[1]))
            if i % 30 == 0:
                print(f"frame {i}/{end}", flush=True)
        b.close()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(tmp, "f%05d.jpg"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "veryfast", a.out], check=True)
    shutil.rmtree(tmp, ignore_errors=True); print("wrote", a.out)


if __name__ == "__main__":
    main()
