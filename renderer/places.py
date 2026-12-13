"""World presets for the renderer, named after the places in the vault (data/backgrounds/*).
    from places import world; spec["world"] = world("village_meadow")
Each preset is a plain dict for scene.html; edit colours/props per story."""
from __future__ import annotations
import copy


def _trees(n, x0, x1, z0, z1, color="#2f6b34", scale=1.4):
    return {"type": "tree", "x0": x0, "x1": x1, "z0": z0, "z1": z1, "count": n, "scale": scale, "color": color}


PLACES = {
    "grassy_hills": {"sky_top": "#2f86d6", "sky_bottom": "#cfe6f0", "ground": "#5f8f40", "props": [
        {"type": "hill", "x": -30, "z": -60, "w": 50, "h": 16, "d": 30, "color": "#6d9a48"}, {"type": "hill", "x": 35, "z": -70, "w": 60, "h": 22, "d": 30, "color": "#5b8a3c"},
        {"type": "mountain", "x": -18, "z": -95, "w": 30, "h": 45, "color": "#8a8a8a"}, _trees(22, -40, 40, -45, -12),
        {"type": "house", "x": 14, "z": -26, "w": 14, "h": 9, "d": 10}, {"type": "fence", "x": -12, "z": -6, "len": 16}]},
    "village_meadow": {"sky_top": "#5aa0e0", "sky_bottom": "#e6f1f5", "ground": "#6fae45", "fog_near": 70, "fog_far": 200, "props": [
        {"type": "hill", "x": 0, "z": -90, "w": 90, "h": 14, "d": 30, "color": "#7ab852"},
        {"type": "house", "x": -22, "z": -34, "w": 12, "h": 8, "d": 9, "color": "#ecd9a8", "roof": "#b5482f"}, {"type": "house", "x": -4, "z": -42, "w": 14, "h": 10, "d": 10, "color": "#f3e7c7", "roof": "#8a3b2a"},
        {"type": "house", "x": 16, "z": -36, "w": 11, "h": 8, "d": 9, "color": "#e3c79a", "roof": "#a63d2a"}, {"type": "house", "x": 32, "z": -48, "w": 13, "h": 9, "d": 9, "color": "#ecd9a8", "roof": "#b5482f"},
        _trees(10, -45, 45, -30, -15, "#3f8a3a", 1.1), {"type": "fence", "x": -20, "z": -12, "len": 12}, {"type": "rock", "x0": -20, "x1": 20, "z0": -16, "z1": -8, "count": 4, "scale": .8}]},
    "dark_forest": {"sky_top": "#071a24", "sky_bottom": "#12313c", "ground": "#14301f", "fog_color": "#0e2a34", "fog_near": 18, "fog_far": 85, "hemi": 1.1, "hemi_color": "#8fb8c8", "sun": .5, "sun_color": "#9fc4d6",
        "props": [_trees(70, -45, 45, -70, -4, "#123c3a", 1.9), _trees(16, -14, 14, -40, -10, "#164a45", 2.2), {"type": "rock", "x0": -12, "x1": 12, "z0": -22, "z1": -8, "count": 5, "scale": 1}]},
    "tundra_clearing": {"sky_top": "#9fb7c9", "sky_bottom": "#eef3f7", "ground": "#f2f6fa", "fog_color": "#e9eff4", "fog_near": 30, "fog_far": 120, "hemi": 3.2,
        "props": [_trees(40, -45, 45, -60, -8, "#e8f0f6", 1.8), {"type": "hill", "x": 0, "z": -80, "w": 80, "h": 12, "d": 30, "color": "#ffffff"}, {"type": "rock", "x0": -15, "x1": 15, "z0": -22, "z1": -8, "count": 5, "scale": 1, "color": "#cfd9e2"}]},
    "suburban_street": {"sky_top": "#4b95de", "sky_bottom": "#dcecf5", "ground": "#8d9096", "fog_near": 80, "fog_far": 200, "props": [
        {"type": "slab", "x": 0, "z": -8, "w": 200, "h": .08, "d": 12, "y": .05, "color": "#3b3d42"},            # road
        {"type": "slab", "x": 0, "z": -1.5, "w": 200, "h": .25, "d": 3, "y": .12, "color": "#b9bcc2"},          # sidewalk
        {"type": "slab", "x": 0, "z": -8, "w": 200, "h": .09, "d": .3, "y": .1, "color": "#e8d44d"},            # centre line
        {"type": "slab", "x": -10, "z": -34, "w": 26, "h": 18, "d": 14, "color": "#c9b79c"}, {"type": "slab", "x": 22, "z": -34, "w": 22, "h": 22, "d": 14, "color": "#9a4a3a"},
        {"type": "slab", "x": 50, "z": -34, "w": 26, "h": 16, "d": 14, "color": "#d8d2c4"}, {"type": "slab", "x": -40, "z": -34, "w": 24, "h": 20, "d": 14, "color": "#8b9db0"},
        {"type": "lamp", "x": -8, "z": -3, "scale": 1}, {"type": "lamp", "x": 16, "z": -3, "scale": 1}, {"type": "lamp", "x": 40, "z": -3, "scale": 1}, _trees(6, -40, 50, -24, -20, "#3f8a3a", 1)]},
    "school_hallway": {"indoor": True, "wall_color": "#e6e4de", "ground": "#d8d8d8", "hemi": 3.4, "hemi_color": "#ffffff", "sun": .4, "fog_near": 60, "fog_far": 120, "props": [
        {"type": "slab", "x": 0, "z": -9, "w": 60, "h": 12, "d": .5, "color": "#e6e4de"},                                                  # back wall
        {"type": "slab", "x": -14, "z": -5, "w": .5, "h": 12, "d": 40, "color": "#e6e4de"}, {"type": "slab", "x": 14, "z": -5, "w": .5, "h": 12, "d": 40, "color": "#e6e4de"},
        {"type": "slab", "x": 0, "z": -5, "w": 30, "h": .4, "d": 60, "y": 12, "color": "#f4f4f2", "glow": "#ffffff", "glow_i": .25},
        {"type": "slab", "x": 0, "z": -8.6, "w": 60, "h": 1, "d": .2, "y": 8.5, "color": "#2f5fb3"}, {"type": "slab", "x": 0, "z": -8.6, "w": 60, "h": .35, "d": .22, "y": 7.7, "color": "#f2c230"},
        {"type": "slab", "x": -13.2, "z": -10, "w": 1, "h": 7, "d": 4, "color": "#2f5fb3"}, {"type": "slab", "x": -13.2, "z": -4, "w": 1, "h": 7, "d": 4, "color": "#2f5fb3"}, {"type": "slab", "x": -13.2, "z": 2, "w": 1, "h": 7, "d": 4, "color": "#2f5fb3"},
        {"type": "slab", "x": 13.2, "z": -10, "w": 1, "h": 7, "d": 4, "color": "#2f5fb3"}, {"type": "slab", "x": 13.2, "z": -4, "w": 1, "h": 7, "d": 4, "color": "#2f5fb3"}, {"type": "slab", "x": 13.2, "z": 2, "w": 1, "h": 7, "d": 4, "color": "#2f5fb3"}]},
    "indoor_room": {"indoor": True, "wall_color": "#cdbba6", "ground": "#8a6a4a", "hemi": 3.1, "hemi_color": "#fff3e0", "sun": .5, "fog_near": 60, "fog_far": 120, "props": [
        {"type": "slab", "x": 0, "z": -9, "w": 40, "h": 14, "d": .5, "color": "#cdbba6"}, {"type": "slab", "x": -16, "z": -2, "w": .5, "h": 14, "d": 30, "color": "#c4b09a"}, {"type": "slab", "x": 16, "z": -2, "w": .5, "h": 14, "d": 30, "color": "#c4b09a"},
        {"type": "slab", "x": 0, "z": -2, "w": 40, "h": .4, "d": 40, "y": 14, "color": "#eee8de"},
        {"type": "slab", "x": -7, "z": -7, "w": 8, "h": 2.6, "d": 5, "color": "#6b8fc4"}, {"type": "slab", "x": -7, "z": -8.7, "w": 8, "h": 5, "d": .6, "color": "#5b7fb4"},      # bed
        {"type": "slab", "x": 9, "z": -8, "w": 6, "h": 7, "d": 2, "color": "#7a5636"}, {"type": "window", "x": 3, "z": -8.6, "w": 6, "h": 5, "y": 8}]},
    "volcano_exterior": {"sky_top": "#3b2a3f", "sky_bottom": "#e08a4a", "ground": "#2a2220", "fog_color": "#a85a35", "fog_near": 25, "fog_far": 110, "hemi": 1.7, "hemi_color": "#ffb27a", "sun": 1.0, "sun_color": "#ff9f5a", "props": [
        {"type": "mountain", "x": 0, "z": -70, "w": 55, "h": 50, "color": "#3a2c2a"}, {"type": "slab", "x": 0, "z": -20, "w": 120, "h": .1, "d": 10, "y": .06, "color": "#ff5a14", "glow": "#ff4a00", "glow_i": 1.3},
        {"type": "rock", "x0": -25, "x1": 25, "z0": -26, "z1": -9, "count": 9, "scale": 1.3, "color": "#2b2b2e"}, {"type": "rock", "x0": -40, "x1": 40, "z0": -45, "z1": -25, "count": 8, "scale": 2.2, "color": "#3a3335"}]},
}


def world(name: str) -> dict:
    if name not in PLACES:
        raise KeyError(f"no preset '{name}'. available: {', '.join(PLACES)}")
    return copy.deepcopy(PLACES[name])
