"""Story objects as block parts lists (same format gapfill.py writes). kind -> parts. Sizes in studs, origin = bottom centre."""
from __future__ import annotations
import copy


def P(shape, size, pos, color, material="plastic", rot=(0, 0, 0)):
    return {"shape": shape, "size": list(size), "position": list(pos), "color_hex": color, "material": material, "rotation_deg": list(rot)}


THINGS = {
    "egg": [P("sphere", (2.0, 2.7, 2.0), (0, 1.35, 0), "#f4efe2"), P("sphere", (.5, .5, .3), (.5, 1.6, .85), "#cdbfa5"), P("sphere", (.35, .35, .3), (-.55, 2.0, .8), "#cdbfa5")],
    "giant_egg": [P("sphere", (5.0, 6.5, 5.0), (0, 3.25, 0), "#f4efe2"), P("sphere", (1.2, 1.2, .6), (1.2, 4.0, 2.0), "#cdbfa5"), P("sphere", (.9, .9, .6), (-1.4, 4.9, 1.8), "#cdbfa5")],
    "chest": [P("block", (2.4, 1.3, 1.6), (0, .65, 0), "#8a5a2b", "wood"), P("cylinder", (2.4, 1.6, 1.0), (0, 1.5, 0), "#8a5a2b", "wood", (0, 0, 90)), P("block", (.5, .6, .2), (0, 1.2, .85), "#e6c34a", "metal"), P("block", (2.5, .2, 1.7), (0, .9, 0), "#c9a227", "metal")],
    "ball": [P("sphere", (1.6, 1.6, 1.6), (0, .8, 0), "#e5483b")],
    "box": [P("block", (2, 2, 2), (0, 1, 0), "#b98a55", "wood"), P("block", (2.05, .25, .5), (0, 2.0, 0), "#e6dccb"), P("block", (.5, .25, 2.05), (0, 2.0, 0), "#e6dccb")],
    "gem": [P("cone", (1.4, 1.2, 1.4), (0, 1.6, 0), "#35d0ff", "neon", (180, 0, 0)), P("cone", (1.4, .9, 1.4), (0, .45, 0), "#35d0ff", "neon", (0, 0, 0))],
    "cake": [P("cylinder", (2.4, .9, 2.4), (0, .45, 0), "#f5d6a0"), P("cylinder", (2.5, .5, 2.5), (0, 1.1, 0), "#ff8ab5"), P("cylinder", (.15, .7, .15), (0, 1.65, 0), "#ffffff"), P("sphere", (.25, .35, .25), (0, 2.1, 0), "#ffb020", "neon")],
    "sign": [P("block", (.35, 3, .35), (0, 1.5, 0), "#6b4423", "wood"), P("block", (2.6, 1.5, .3), (0, 3.1, 0), "#d9b36b", "wood")],
    "key": [P("cylinder", (.9, .25, .9), (0, 1.6, 0), "#f0c93a", "metal", (90, 0, 0)), P("block", (.25, 1.4, .25), (0, .8, 0), "#f0c93a", "metal"), P("block", (.6, .25, .25), (.25, .25, 0), "#f0c93a", "metal")],
    "flower": [P("cylinder", (.2, 1.6, .2), (0, .8, 0), "#3f8a3a"), P("sphere", (.9, .9, .9), (0, 1.8, 0), "#ff5fa2"), P("sphere", (.4, .4, .4), (0, 1.85, .4), "#ffd23f")],
    "crown": [P("cylinder", (1.2, .5, 1.2), (0, .25, 0), "#f0c93a", "metal"), P("cone", (.35, .6, .35), (-.4, .75, 0), "#f0c93a", "metal"), P("cone", (.35, .7, .35), (0, .8, 0), "#f0c93a", "metal"), P("cone", (.35, .6, .35), (.4, .75, 0), "#f0c93a", "metal")],
    "phone": [P("block", (.7, 1.2, .12), (0, .6, 0), "#1c1c22"), P("block", (.6, 1.0, .02), (0, .6, .07), "#6fd0ff", "neon")],
    "book": [P("block", (1.3, .25, 1.0), (0, .12, 0), "#7a3b8f"), P("block", (1.2, .2, .92), (0, .13, .02), "#f3ecd8")],
    "rock": [P("sphere", (2.2, 1.6, 2.0), (0, .8, 0), "#7d7d80")],
    "bag": [P("block", (1.6, 1.8, 1.0), (0, .9, 0), "#c0392b"), P("block", (1.0, .5, .1), (0, 1.2, .52), "#7a1f16")],
}


def thing(kind: str):
    """Returns a parts list; unknown kinds fall back to a plain coloured box so the object still appears."""
    return copy.deepcopy(THINGS.get(kind, THINGS["box"]))
