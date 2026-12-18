"""Publishes the finished video as an Instagram Reel through the official Content Publishing API (resumable upload).
Secrets (environment only): IG_ACCESS_TOKEN, IG_USER_ID. Optional IG_API_HOST (default graph.facebook.com; use graph.instagram.com
if the token came from "Instagram Login"). Usage: python3 ig_publish.py <video.mp4> <caption.txt> <result.json>"""
from __future__ import annotations
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

video, caption_file, result_file = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
tok, uid = os.environ.get("IG_ACCESS_TOKEN", ""), os.environ.get("IG_USER_ID", "")
host = os.environ.get("IG_API_HOST", "graph.facebook.com").strip() or "graph.facebook.com"
VER = "v25.0"
if not (tok and uid):
    sys.exit("PROBLEM: secrets IG_ACCESS_TOKEN and IG_USER_ID are not both set.")
caption = caption_file.read_text(encoding="utf-8")


def call(method, url, data=None, headers=None, raw=None, timeout=300):
    body = raw if raw is not None else (urllib.parse.urlencode(data).encode() if data else None)
    req = urllib.request.Request(url, data=body, method=method, headers={"Authorization": "Bearer " + tok, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            txt = r.read().decode()
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors="replace")
        sys.exit(f"PROBLEM: HTTP {e.code} from {url.split('?')[0]}: {txt[:400]}")
    return json.loads(txt) if txt.strip().startswith("{") else {"raw": txt}


# token life: refresh (only exists for Instagram-Login tokens; harmless otherwise)
if host == "graph.instagram.com":
    try:
        r = urllib.request.urlopen(f"https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token={tok}", timeout=60).read().decode()
        print("token refresh:", r[:160])
    except Exception as e:  # noqa: BLE001
        print("token refresh skipped:", str(e)[:100])

size = video.stat().st_size
print(f"1/4 creating the Reel container ({size // 1024} KB, host {host})")
c = call("POST", f"https://{host}/{VER}/{uid}/media", {"media_type": "REELS", "upload_type": "resumable", "caption": caption, "share_to_feed": "true"})
cid = c.get("id")
if not cid:
    sys.exit(f"PROBLEM: no container id: {c}")
print("2/4 uploading the video")
up = call("POST", f"https://rupload.facebook.com/ig-api-upload/{VER}/{cid}", headers={"Authorization": "OAuth " + tok, "offset": "0", "file_size": str(size),
         "Content-Type": "application/octet-stream"}, raw=video.read_bytes(), timeout=900)
print("   upload answer:", str(up)[:200])
print("3/4 waiting for Instagram to process it")
status = "IN_PROGRESS"
for _ in range(60):
    s = call("GET", f"https://{host}/{VER}/{cid}?fields=status_code,status")
    status = s.get("status_code", "?")
    print("   ", status, s.get("status", ""))
    if status in ("FINISHED", "ERROR", "EXPIRED"):
        break
    time.sleep(10)
if status != "FINISHED":
    sys.exit(f"PROBLEM: Instagram did not finish processing the video ({status}).")
print("4/4 publishing")
p = call("POST", f"https://{host}/{VER}/{uid}/media_publish", {"creation_id": cid})
print("PUBLISHED:", p)
result_file.write_text(json.dumps({"container": cid, "media_id": p.get("id")}))
