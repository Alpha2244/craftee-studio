"""Plain-text (not JSON) model call, with conversation history. Gemini first, OpenRouter second.
Keys come only from the environment (GitHub secrets): GEMINI_API_KEY, OPENROUTER_API_KEY."""
from __future__ import annotations
import json, os, time, urllib.error, urllib.request

UA = {"User-Agent": "craftee-studio/2.0", "Accept": "application/json"}


def _post(url, payload, headers=None, timeout=300):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={**UA, "Content-Type": "application/json", **(headers or {})}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def ask_text(messages, temperature=0.7, max_tokens=60000, search=False):
    """messages = [("user", text), ("model", text), ...]. Returns (text, provider_name)."""
    errs = []
    models = [m.strip() for m in os.environ.get("GEMINI_MODELS", "gemini-3.8-flash,gemini-3.6-flash,gemini-3.5-flash-lite").split(",") if m.strip()]
    if os.environ.get("GEMINI_API_KEY"):
        contents = [{"role": "user" if r == "user" else "model", "parts": [{"text": t}]} for r, t in messages]
        for m in models:
            for attempt in range(2):
                try:
                    payload = {"contents": contents, "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens}}
                    if search:
                        payload["tools"] = [{"google_search": {}}]
                    d = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={os.environ['GEMINI_API_KEY']}", payload)
                    text = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
                    if len(text.strip()) > 60:
                        return text, f"gemini:{m}"
                    errs.append(f"gemini:{m}: empty answer")
                    break
                except urllib.error.HTTPError as e:
                    errs.append(f"gemini:{m}: HTTP {e.code}")
                    if e.code == 429 and attempt == 0:
                        time.sleep(25)
                        continue
                    break
                except Exception as e:  # noqa: BLE001
                    errs.append(f"gemini:{m}: {str(e)[:80]}")
                    break
    if os.environ.get("OPENROUTER_API_KEY"):
        msgs = [{"role": "user" if r == "user" else "assistant", "content": t} for r, t in messages]
        try:
            d = _post("https://openrouter.ai/api/v1/chat/completions",
                      {"model": os.environ.get("OPENROUTER_TEXT_MODEL", "openrouter/free"), "temperature": temperature, "max_tokens": 30000, "messages": msgs},
                      {"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"]})
            text = d["choices"][0]["message"]["content"] or ""
            if len(text.strip()) > 60:
                return text, "openrouter"
            errs.append("openrouter: empty answer")
        except Exception as e:  # noqa: BLE001
            errs.append(f"openrouter: {str(e)[:80]}")
    raise RuntimeError("all text models failed: " + " | ".join(errs[-6:]))
