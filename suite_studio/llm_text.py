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


def _openai_style(url, key, model, messages, temperature, label):
    msgs = [{"role": "user" if r == "user" else "assistant", "content": t} for r, t in messages]
    d = _post(url, {"model": model, "temperature": temperature, "max_tokens": 30000, "messages": msgs}, {"Authorization": "Bearer " + key})
    text = d["choices"][0]["message"]["content"] or ""
    if len(text.strip()) > 60:
        return text, label
    raise RuntimeError("empty answer")


class _Errs(list):
    def append(self, x):
        print('  tried ->', x, flush=True)
        super().append(x)


def _try_gemini(messages, temperature, max_tokens, search, errs):
    import re
    models = [m.strip() for m in os.environ.get("GEMINI_MODELS", "gemini-3.8-flash,gemini-3.6-flash,gemini-3.5-flash-lite,gemini-2.5-flash,gemini-2.5-flash-lite,gemini-2.0-flash,gemini-flash-latest,gemini-flash-lite-latest").split(",") if m.strip()]
    keys = _gemini_keys()
    if not keys:
        return None
    contents = [{"role": "user" if r == "user" else "model", "parts": [{"text": t}]} for r, t in messages]
    for rnd in range(1 if search else 4):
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
                    metric = re.search(r'"quotaMetric":\s*"([^"]+)"', body)
                    val = re.search(r'"quotaValue":\s*"([^"]+)"', body)
                    detail = (metric.group(1).split("/")[-1] if metric else ("PerDay" if "PerDay" in body else "PerMinute" if "PerMinute" in body else ""))
                    errs.append(f"gemini#{ki + 1}:{m}: HTTP {e.code} {detail} {('limit ' + val.group(1)) if val else ''}".strip())
                except Exception as e:  # noqa: BLE001
                    errs.append(f"gemini#{ki + 1}:{m}: {str(e)[:80]}")
        if not search and rnd < 3 and any("HTTP 429" in x or "HTTP 503" in x or "HTTP 500" in x for x in errs[-60:]) and not any("PerDay" in x for x in errs[-60:]):
            wait = 65 + 30 * rnd
            print(f"Gemini is busy/limited; cooling down {wait} s then trying again (round {rnd + 2}/4)", flush=True)
            time.sleep(wait)
        else:
            break
    return None


def ask_text(messages, temperature=0.7, max_tokens=60000, search=False):
    last = None
    for rnd in range(1 if search else 2):
        try:
            return _ask_once(messages, temperature, max_tokens, search)
        except RuntimeError as e:
            last = e
            if 'no API key' in str(e) or rnd == 1 or search:
                break
            print('every provider failed; cooling down 70 s, then one more full pass', flush=True)
            time.sleep(70)
    raise last


def _ask_once(messages, temperature=0.7, max_tokens=60000, search=False):
    """messages = [("user", text), ("model", text), ...]. Returns (text, provider_name).
    Order: Mistral first when a key exists (its free tier takes big prompts), then Gemini (all keys/models), then OpenRouter.
    Set LLM_ORDER=gemini,mistral,openrouter to change it. Web-search calls always go to Gemini only."""
    errs = _Errs()
    if not globals().get("_SHOWN"):
        globals()["_SHOWN"] = True
        print(f"keys seen: gemini={len(_gemini_keys())} mistral={'yes' if os.environ.get('MISTRAL_API_KEY') else 'NO'} openrouter={'yes' if os.environ.get('OPENROUTER_API_KEY') else 'NO'}", flush=True)
    order = [x.strip() for x in os.environ.get("LLM_ORDER", "mistral,gemini,openrouter").split(",")]
    if search:
        order = ["gemini"]
    for prov in order:
        try:
            if prov == "mistral" and os.environ.get("MISTRAL_API_KEY"):
                for mm in os.environ.get("MISTRAL_MODEL", "mistral-large-latest,mistral-medium-latest,mistral-small-latest,open-mistral-nemo").split(","):
                    for attempt in range(3):
                        try:
                            return _openai_style("https://api.mistral.ai/v1/chat/completions", os.environ["MISTRAL_API_KEY"],
                                                 mm.strip(), messages, temperature, "mistral:" + mm.strip())
                        except urllib.error.HTTPError as e:
                            errs.append(f"mistral:{mm.strip()}: HTTP {e.code}")
                            if e.code in (429, 500, 502, 503):
                                time.sleep(15 * (attempt + 1))
                                continue
                            break
                        except Exception as e:  # noqa: BLE001
                            errs.append(f"mistral:{mm.strip()}: {str(e)[:60]}")
                            break
            if prov == "gemini":
                r = _try_gemini(messages, temperature, max_tokens, search, errs)
                if r:
                    return r
            if prov == "openrouter" and os.environ.get("OPENROUTER_API_KEY"):
                for om in os.environ.get("OPENROUTER_TEXT_MODEL", "openrouter/free,deepseek/deepseek-chat-v3.1:free,meta-llama/llama-3.3-70b-instruct:free,qwen/qwen3-235b-a22b:free").split(","):
                    try:
                        return _openai_style("https://openrouter.ai/api/v1/chat/completions", os.environ["OPENROUTER_API_KEY"],
                                             om.strip(), messages, temperature, "openrouter:" + om.strip())
                    except Exception as e:  # noqa: BLE001
                        errs.append(f"openrouter:{om.strip()}: {str(e)[:60]}")
        except urllib.error.HTTPError as e:
            errs.append(f"{prov}: HTTP {e.code}")
        except Exception as e:  # noqa: BLE001
            errs.append(f"{prov}: {str(e)[:80]}")
    if not (_gemini_keys() or os.environ.get("MISTRAL_API_KEY") or os.environ.get("OPENROUTER_API_KEY")):
        errs.append("no API key is set")
    raise RuntimeError("all text models failed: " + " | ".join(errs[-10:]))


def ask_vision(prompt, image_path, max_tokens=3000):
    """One picture + a question. Gemini first, Mistral pixtral second. Returns text, or raises."""
    import base64
    b64 = base64.b64encode(open(image_path, "rb").read()).decode()
    errs = _Errs()
    for ki, key in enumerate(_gemini_keys()):
        for m in os.environ.get("GEMINI_VISION_MODELS", "gemini-3.8-flash,gemini-2.5-flash,gemini-flash-latest").split(","):
            try:
                d = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{m.strip()}:generateContent?key={key}",
                          {"contents": [{"role": "user", "parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/jpeg", "data": b64}}]}],
                           "generationConfig": {"temperature": 0.2, "maxOutputTokens": max_tokens}})
                t = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
                if t.strip():
                    return t
            except Exception as e:  # noqa: BLE001
                errs.append(f"vision gemini#{ki + 1}:{m.strip()}: {str(e)[:60]}")
    if os.environ.get("MISTRAL_API_KEY"):
        try:
            d = _post("https://api.mistral.ai/v1/chat/completions",
                      {"model": "pixtral-large-latest", "temperature": 0.2, "max_tokens": max_tokens,
                       "messages": [{"role": "user", "content": [{"type": "text", "text": prompt},
                                                                  {"type": "image_url", "image_url": "data:image/jpeg;base64," + b64}]}]},
                      {"Authorization": "Bearer " + os.environ["MISTRAL_API_KEY"]})
            return d["choices"][0]["message"]["content"]
        except Exception as e:  # noqa: BLE001
            errs.append(f"vision mistral: {str(e)[:60]}")
    raise RuntimeError("no vision model answered: " + " | ".join(errs[-4:]))
