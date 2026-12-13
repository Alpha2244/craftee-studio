"""script.json + timing.json -> scene.json (the full video) and chunks.json (frame ranges for parallel rendering).
Handles: walk-in intro, per-line actions and reactions, story objects, scene (place) changes, camera cuts.
Usage: python pipeline/plan.py out/ [--max-chunks 20] [--scale 1.0]"""
from __future__ import annotations
import argparse, json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "renderer"))
from places import world  # noqa: E402
from things_fill import fill  # noqa: E402

SIZES = ["ms", "mcu", "ms", "ws", "mcu", "ms"]
MOTION = ["slow_push_in", "slow_push_in", "drift_or_parallax", "static", "slow_pull_out", "slow_push_in"]
FPS = 30
GESTURE_DUR = {"point": 1.3, "wave": 1.5, "jump": .85, "cheer": 1.5, "shocked": .9, "fall": 1.0, "spin": 1.0, "laugh": 1.6}
TYPE = {"shocked": "shock"}


def footprint(parts):
    """half-width, half-depth, height of an object from its parts"""
    hx = hz = h = .3
    for q in parts:
        sx, sy, sz = q["size"]; x, y, z = q["position"]
        hx = max(hx, abs(x) + sx / 2); hz = max(hz, abs(z) + sz / 2); h = max(h, y + sy / 2)
    return hx, hz, h


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("dir"); ap.add_argument("--max-chunks", type=int, default=20); ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args()
    script = json.load(open(os.path.join(a.dir, "script.json"), encoding="utf-8")); timing = json.load(open(os.path.join(a.dir, "timing.json")))
    rnd = random.Random(7); cast = script["cast"]; n = len(cast); lines = script["lines"]; tl = timing["lines"]
    obj_info = []
    for th in script.get("things", []):
        parts_, how_ = fill(th.get("kind", "box")); fx, fz, fh = footprint(parts_)
        obj_info.append({"th": th, "parts": parts_, "how": how_, "r": max(fx, fz), "h": fh})
    centre_r = max([o["r"] for o in obj_info if o["th"].get("where", "center") == "center" and o["r"] <= 2.4 and o["th"].get("where") != "held"] or [0])
    SP = max(4.8, 4.0 + 2 * centre_r + 1.4) if (n >= 2 and centre_r) else 4.8      # widen the gap so a centre object fits between characters
    home = {c["id"]: [round((i - (n - 1) / 2) * SP, 2), 0.0] for i, c in enumerate(cast)}
    span = (n - 1) * SP / 2
    cur = {k: list(v) for k, v in home.items()}
    chars = []
    for i, c in enumerate(cast):
        sx = -11 if i % 2 == 0 else 11
        chars.append({"id": c["id"], "x0": sx, "z0": 0, "face_dir": round(-home[c["id"]][0] * .09, 3), "look": c["look"],
                      "actions": [{"type": "walk", "t0": .15 + .12 * i, "t1": 1.25 + .1 * i, "from": [sx, 0], "to": list(home[c["id"]])}]})
    by_id = {c["id"]: c for c in chars}
    first_start = tl[0]["start"]
    shots = [{"t0": 0, "t1": round(first_start, 3), "size": "ws", "motion": "slow_push_in", "target": "_all"}]
    scenes = script.get("scenes") or [{"place": script["place"], "from_line": 0}]
    scene_out = [{"t0": 0, "world": world(scenes[0]["place"])}]
    for sc in scenes[1:]:
        li = min(max(0, int(sc.get("from_line", 0))), len(tl) - 1)
        if li > 0:
            scene_out.append({"t0": tl[li]["start"], "world": world(sc["place"])})
    scene_starts = {round(s["t0"], 3) for s in scene_out[1:]}
    k = 0
    for li, line in enumerate(lines):
        t0, t1 = tl[li]["start"], tl[li]["start"] + tl[li]["dur"]
        sp, others = line["speaker"], [c["id"] for c in chars if c["id"] != line["speaker"]]
        by_id[sp]["actions"].append({"type": "talk", "t0": t0 - .05, "t1": t1 + .05, "expr": line["expr"]})
        for o in others:
            by_id[o]["actions"].append({"type": "idle", "t0": t0, "t1": t1, "expr": line["listener_expr"]})
        first_seg = None

        def do(actor, act, start):
            """returns (duration, camera size) of the action it scheduled, or None"""
            if act in ("walk_to_other", "run_to_other") and others:
                other = others[0] if actor == sp else sp
                ox = cur[other][0]; side = 1 if cur[actor][0] >= ox else -1
                tx = round(ox + side * max(4.6, SP), 2); dist = abs(cur[actor][0] - tx)
                if dist < .4:
                    return None
                run = act == "run_to_other"; d = min(2.2, max(.7, dist / (7.5 if run else 3.6)))
                by_id[actor]["actions"].append({"type": "run" if run else "walk", "t0": round(start, 3), "t1": round(start + d, 3), "from": list(cur[actor]), "to": [tx, 0.0], "arc": round(centre_r + 3.2, 2) if centre_r else 0})
                cur[actor] = [tx, 0.0]; return d + .3, "ws"
            if act in GESTURE_DUR:
                d = GESTURE_DUR[act] if act != "laugh" else min(GESTURE_DUR[act], t1 - start + .2)
                by_id[actor]["actions"].append({"type": TYPE.get(act, act), "t0": round(start, 3), "t1": round(start + d, 3), "expr": line["expr"] if actor == sp else line["listener_expr"]})
                return d, "ms"
            return None

        r = do(sp, line.get("action", "none"), t0 + .08)
        if others and line.get("other_action", "none") != "none":
            r2 = do(others[0], line["other_action"], t0 + .25)
            r = r or r2
        # camera for this line
        t = t0; j = 0
        if li > 0 and round(t0, 3) in scene_starts:       # new place: show the place itself first (no characters), like the real reels
            shots.append({"t0": round(t, 3), "t1": round(t + 1.0, 3), "size": "ews", "motion": "slow_push_in", "target": "_all", "hide_chars": True}); t += 1.0; k += 1; j += 1
        reveal = [th for th in script.get("things", []) if th.get("appears_line") == li and th.get("where") != "held"]
        if reveal and li > 0:      # show the new object: wide shot of everyone and the object
            seg = min(1.5, t1 - t0)
            shots.append({"t0": round(t, 3), "t1": round(t + seg, 3), "size": "ws", "motion": "slow_push_in", "target": "_all"}); t += seg; k += 1; j += 1
            idx = [i_ for i_, o_ in enumerate(obj_info) if o_["th"].get("appears_line") == li and o_["th"].get("where") != "held"]
            if idx and t < t1 - .9:                        # close-up insert on the object itself
                seg = min(1.1, t1 - t - .4); o_ = obj_info[idx[0]]
                shots.append({"t0": round(t, 3), "t1": round(t + seg, 3), "size": "ms", "motion": "slow_push_in", "target": f"thing:{idx[0]}", "subject_h": round(max(o_["h"], 2 * o_["r"]) * 1.15, 2), "hide_chars": True}); t += seg; k += 1; j += 1
        elif r:
            seg = min(r[0] + .2, t1 - t0)
            shots.append({"t0": round(t, 3), "t1": round(t + seg, 3), "size": r[1], "motion": "static", "target": sp}); t += seg; k += 1; j += 1
        while t < t1 - .05:
            seg = min(rnd.uniform(1.0, 2.1), t1 - t)
            if t1 - (t + seg) < .6:
                seg = t1 - t
            target = sp if not (others and j % 3 == 2) else others[0]
            shots.append({"t0": round(t, 3), "t1": round(t + seg, 3), "size": SIZES[k % len(SIZES)], "motion": MOTION[k % len(MOTION)], "target": target})
            t += seg; k += 1; j += 1
    shots[-1]["t1"] = timing["total"]
    # story objects
    things, sources = [], []
    side_used = {"left": 0.0, "right": 0.0}
    for oi, oi_ in enumerate(obj_info):
        th = oi_["th"]; r = oi_["r"]
        ai = min(max(0, th["appears_line"]), len(tl) - 1); vi = th.get("vanishes_line")
        t_on = tl[ai]["start"] - .1 if ai > 0 else tl[0]["start"] - .6
        t_off = (tl[min(int(vi), len(tl) - 1)]["start"] + .2) if isinstance(vi, int) else timing["total"] + 1
        sc = min(int(th.get("scene", 0) or 0), len(scene_out) - 1)
        sources.append(f"{th.get('kind', 'box')}: {oi_['how']} (size {2 * r:.1f} studs)")
        o = {"parts": oi_["parts"], "t0": round(max(0, t_on), 3), "t1": round(t_off, 3), "scene": sc, "anim": th.get("anim", "none"), "y": 0, "r": round(r, 2)}
        where = th.get("where", "center")
        if where == "held" and th.get("holder") in by_id:
            o["held_by"] = th["holder"]; o["scale"] = .55; o["r"] = 0
        elif r > 2.3:                                   # big things stand BEHIND the characters, clear of them
            o["x"] = {"left": -(span + 4), "right": span + 4}.get(where, 0.0); o["z"] = -(r + 3.4)
        elif where == "center" and n >= 2:
            o["x"] = 0.0; o["z"] = 0.0                  # the gap between the characters was widened for it
        else:
            w_ = "left" if where == "left" else "right"
            o["x"] = (-1 if w_ == "left" else 1) * (span + 2.1 + r + 1.3 + side_used[w_]); o["z"] = 0.0; side_used[w_] += 2 * r + .8
            if where == "center" and n == 1:
                o["x"] = 2.1 + r + 1.3
        things.append(o)
    # --- overlap check: positions of every character at every frame; the minimum allowed centre distance is 4.2 studs
    def xz(c, t):
        x, z = c["x0"], c["z0"]
        for a_ in c["actions"]:
            if a_["type"] in ("walk", "run"):
                if t > a_["t1"]: x, z = a_["to"]
                elif t >= a_["t0"]:
                    u = (t - a_["t0"]) / (a_["t1"] - a_["t0"]); k_ = u * u * (3 - 2 * u); x = a_["from"][0] + (a_["to"][0] - a_["from"][0]) * k_; z = a_["from"][1] + (a_["to"][1] - a_["from"][1]) * k_ + a_.get("arc", 0) * math.sin(math.pi * k_)
        return x, z
    clash = 0; worst = 99.0
    for f in range(int(timing["total"] * FPS)):
        t_ = f / FPS; pts = [xz(c, t_) for c in chars]
        for i_ in range(len(pts)):
            for j_ in range(i_ + 1, len(pts)):
                d_ = math.hypot(pts[i_][0] - pts[j_][0], pts[i_][1] - pts[j_][1])
                if t_ > 1.4 and d_ < 4.2:
                    clash += 1; worst = min(worst, d_)
        for th_ in things:
            if th_.get("held_by") or not (th_["t0"] <= t_ <= th_["t1"]):
                continue
            for p_ in pts:
                d_ = math.hypot(p_[0] - th_["x"], p_[1] - th_["z"]) - th_["r"]
                if t_ > 1.4 and d_ < 2.0:             # character body radius about 2 studs
                    clash += 1; worst = min(worst, d_ + th_["r"])
    print(f"clash frames: {clash}" + (f" (closest {worst:.1f} studs)" if clash else ""))
    for src in sources:
        print("object ->", src)
    dur = timing["total"]
    spec = {"width": int(720 * a.scale), "height": int(1280 * a.scale), "fps": FPS, "duration": round(dur, 3), "scenes": scene_out, "world": scene_out[0]["world"],
            "characters": chars, "shots": shots, "things": things}
    for c in chars:
        c["actions"].sort(key=lambda x: x["t0"])
    json.dump(spec, open(os.path.join(a.dir, "scene.json"), "w"), indent=1)
    frames = int(round(dur * FPS)); size = max(45, math.ceil(frames / a.max_chunks)); chunks = [{"id": i, "start": s, "end": min(frames, s + size)} for i, s in enumerate(range(0, frames, size))]
    json.dump(chunks, open(os.path.join(a.dir, "chunks.json"), "w"))
    print(f"scene: {dur:.1f}s, {frames} frames, {len(shots)} cuts, {len(scene_out)} places, {len(things)} objects, {len(chunks)} chunks")


if __name__ == "__main__":
    main()
