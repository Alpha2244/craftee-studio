"""Text-only model call with fallbacks: Gemini -> OpenRouter -> Groq. Returns parsed JSON. Raises RuntimeError if all fail.
Env keys: GEMINI_API_KEY, OPENROUTER_API_KEY, GROQ_API_KEY. Model overrides: GEMINI_MODELS, OPENROUTER_TEXT_MODEL, GROQ_TEXT_MODEL."""
from __future__ import annotations
import json, os, re, time, urllib.error, urllib.request

UA = {"User-Agent": "craftee-studio/1.0", "Accept": "application/json"}


def _post(url, payload, headers=None, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={**UA, "Content-Type": "application/json", **(headers or {})}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def parse_json(text: str):
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
    m = re.search(r"\{.*\}", t, re.S)
    if not m:
        raise ValueError("no JSON object in reply")
    return json.loads(m.group(0))


def ask_json(prompt: str):
    errs = []
    gm = [m.strip() for m in os.environ.get("GEMINI_MODELS", "gemini-3.8-flash,gemini-3.6-flash,gemini-3.5-flash-lite").split(",") if m.strip()]
    for attempt in range(2):
        if os.environ.get("GEMINI_API_KEY"):
            for m in gm:
                try:
                    d = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={os.environ['GEMINI_API_KEY']}",
                              {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": .8, "responseMimeType": "application/json"}})
                    return parse_json(d["candidates"][0]["content"]["parts"][0]["text"]), f"gemini:{m}"
                except Exception as e:  # noqa: BLE001
                    errs.append(f"gemini:{m}: {str(e)[:100]}")
        if os.environ.get("OPENROUTER_API_KEY"):
            try:
                d = _post("https://openrouter.ai/api/v1/chat/completions", {"model": os.environ.get("OPENROUTER_TEXT_MODEL", "openrouter/free"), "temperature": .8, "max_tokens": 6000,
                          "messages": [{"role": "user", "content": prompt}]}, {"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"]})
                return parse_json(d["choices"][0]["message"]["content"]), "openrouter"
            except Exception as e:  # noqa: BLE001
                errs.append(f"openrouter: {str(e)[:100]}")
        if os.environ.get("GROQ_API_KEY"):
            try:
                d = _post("https://api.groq.com/openai/v1/chat/completions", {"model": os.environ.get("GROQ_TEXT_MODEL", "llama-3.3-70b-versatile"), "temperature": .8, "max_tokens": 6000,
                          "messages": [{"role": "user", "content": prompt}]}, {"Authorization": "Bearer " + os.environ["GROQ_API_KEY"]})
                return parse_json(d["choices"][0]["message"]["content"]), "groq"
            except Exception as e:  # noqa: BLE001
                errs.append(f"groq: {str(e)[:100]}")
        time.sleep(8)
    raise RuntimeError("all text models failed: " + " | ".join(errs[-6:]))
