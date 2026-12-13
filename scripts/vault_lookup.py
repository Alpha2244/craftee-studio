"""Find what the vault already has. Usage: python scripts/vault_lookup.py "grassy hill" [--kind place|look|expression|action|effect]
Prints the closest matches (exact first), or MISSING. Works offline on data/libraries/*.json."""
from __future__ import annotations
import argparse, difflib, glob, json, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(HERE, "data", "libraries")


def _names() -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {"place": {}, "look": {}, "expression": {}, "action": {}, "effect": {}}
    for p in glob.glob(os.path.join(HERE, "data", "backgrounds", "*")):
        if os.path.isdir(p):
            out["place"][os.path.basename(p)] = p
    for p in glob.glob(os.path.join(HERE, "data", "characters", "look_*")):
        out["look"][os.path.basename(p)] = p
    for f, kind in (("expression_library.json", "expression"), ("motion_library.json", "action"), ("effects_library.json", "effect")):
        try:
            d = json.load(open(os.path.join(LIB, f), encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        items = d.get("expressions") or d.get("actions") or d.get("effects") or d
        if isinstance(items, dict):
            for k in items:
                out[kind][k] = f"{f}:{k}"
    # looks also carry human descriptions: index them so "red armor knight" can match
    try:
        looks = json.load(open(os.path.join(LIB, "character_looks.json"), encoding="utf-8")).get("looks", {})
        items = looks.items() if isinstance(looks, dict) else ((l.get("id"), l) for l in looks)
        for lid, l in items:
            if lid:
                out["look"][lid] = json.dumps(l, ensure_ascii=False)[:300]
    except (OSError, json.JSONDecodeError):
        pass
    return out


def lookup(query: str, kind: str | None = None, n: int = 5):
    q = re.sub(r"[^a-z0-9]+", "_", query.lower()).strip("_")
    words = set(q.split("_"))
    res = []
    for k, names in _names().items():
        if kind and k != kind:
            continue
        for name, info in names.items():
            hay = (name + " " + info).lower()
            hits = sum(1 for w in words if w and w in hay)
            score = max(difflib.SequenceMatcher(None, q, name.lower()).ratio(), hits / max(1, len(words)))
            res.append((score, k, name, info if len(info) < 140 else info[:140] + "..."))
    res.sort(reverse=True)
    return [r for r in res[:n]]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("query"); ap.add_argument("--kind")
    a = ap.parse_args()
    r = lookup(a.query, a.kind)
    best = r[0][0] if r else 0
    status = "EXACT" if best >= 0.95 else "CLOSE" if best >= 0.55 else "MISSING"
    print(json.dumps({"query": a.query, "status": status,
                      "matches": [{"score": round(s, 2), "kind": k, "id": n, "info": i} for s, k, n, i in r]}, indent=1))
    sys.exit(0)
