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


def _gemini_keys():
    import re
    raw = ",".join(os.environ.get(n, "") for n in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_4"))
    keys = []
    for k in re.split(r"[,\s]+", raw):
        if k and k not in keys:
            keys.append(k)
    return keys


def ask_text(messages, temperature=0.7, max_tokens=60000, search=False):
    """messages = [("user", text), ("model", text), ...]. Returns (text, provider_name).
    Order: every Gemini key x model (twice, with a wait between rounds for per-minute limits), then OpenRouter, then Mistral."""
    errs = []
    models = [m.strip() for m in os.environ.get("GEMINI_MODELS", "gemini-3.8-flash,gemini-3.6-flash,gemini-3.5-flash-lite").split(",") if m.strip()]
    keys = _gemini_keys()
    if keys:
        contents = [{"role": "user" if r == "user" else "model", "parts": [{"text": t}]} for r, t in messages]
        for rnd in range(2):
            for ki, key in enumerate(keys):
                for m in models:
                    try:
                        payload = {"contents": contents, "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens}}
                        if search:
                            payload["tools"] = [{"google_search": {}}]
                        d = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={key}", payload)
                        text = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
                        if len(text.strip()) > 60:
                            return text, f"gemini#{ki + 1}:{m}"
                        errs.append(f"gemini#{ki + 1}:{m}: empty answer")
                    except urllib.error.HTTPError as e:
                        body = ""
                        try:
                            body = e.read().decode(errors="replace")
                        except Exception:  # noqa: BLE001
                            pass
                        short = "quota/day" if "PerDay" in body else ("quota/minute" if "PerMinute" in body else "")
                        errs.append(f"gemini#{ki + 1}:{m}: HTTP {e.code} {short}")
                    except Exception as e:  # noqa: BLE001
                        errs.append(f"gemini#{ki + 1}:{m}: {str(e)[:80]}")
            if rnd == 0 and any("HTTP 429" in x for x in errs) and not all("quota/day" in x for x in errs if "HTTP 429" in x):
                print("all Gemini keys are rate-limited; waiting 65 s and trying once more", flush=True)
                time.sleep(65)
            else:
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
    if os.environ.get("MISTRAL_API_KEY"):
        msgs = [{"role": "user" if r == "user" else "assistant", "content": t} for r, t in messages]
        try:
            d = _post("https://api.mistral.ai/v1/chat/completions",
                      {"model": os.environ.get("MISTRAL_MODEL", "mistral-large-latest"), "temperature": temperature, "max_tokens": 30000, "messages": msgs},
                      {"Authorization": "Bearer " + os.environ["MISTRAL_API_KEY"]})
            text = d["choices"][0]["message"]["content"] or ""
            if len(text.strip()) > 60:
                return text, "mistral"
            errs.append("mistral: empty answer")
        except Exception as e:  # noqa: BLE001
            errs.append(f"mistral: {str(e)[:80]}")
    if not keys and not os.environ.get("OPENROUTER_API_KEY") and not os.environ.get("MISTRAL_API_KEY"):
        errs.append("no API key is set")
    raise RuntimeError("all text models failed: " + " | ".join(errs[-10:]))
