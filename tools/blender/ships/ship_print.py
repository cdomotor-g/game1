"""The prints of the ships and the river barge: one watertight solid a file, no supports, afloat in a base that is the water, by the airship prints' own steps (airships/air_print.py).

    python tools/blender/ships/ship_print.py <id> [<id> ...]        (needs bpy, numpy, scipy)

Scale 4.175 mm to the metre, as the railway and airship prints. How a ship under sail prints: her sails are set fore and aft and made solid slabs, her masts are thickened
to two millimetres, all rope is left out, and under every boom, sail and spar a thin upright web comes down to the deck in pointed arches, so nothing starts in mid-air.
"""
import math
import os
import sys

import bpy  # noqa: F401
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "airships"))
import air_print as AP  # noqa: E402

AP.STAGED, AP.PRINT = os.path.join(HERE, "staged"), os.path.join(HERE, "print")
K, B = AP.K, AP.B
os.makedirs(AP.PRINT, exist_ok=True)

SAILS = {"sail-fore": (8.0, -2.87), "sail-main": (8.0, 2.23), "jib-1": (0, 0), "jib-2": (0, 0), "staysail": (0, 0)}      # piece: (degrees it swings, where it turns)
KINDS = {                                      # metres of the ship itself: x across, y towards the stern, z up from the water
    "gullwing": dict(
        label=["GULLWING"], v=.08, tris=70000, half=(2.0, -9.35, 7.25), drop=("gullwing-far",), sails=SAILS, thick=.13,
        masts=[((0, -3.02, -.4), (0, -2.40, 9.2), .25), ((0, 2.03, -.4), (0, 2.80, 8.3), .25)],
        ops=[{"op": "add", "box": (-.13, .13, 5.55, 6.40, -.5, .1)}, {"op": "add", "box": (-.17, .17, 5.6, 6.1, -.1, .4)}],
        webs=[dict(half=.17, z=(0, 2.5), posts=[(-8.05, -7.75, 0), (-6.45, -6.0, 0)]),                                  # a prop under the bowsprit
              dict(half=.20, z=(1.2, 7.2), posts=[(-9.0, -3.2, 1.2)]),                                                # the jibs come down onto the bowsprit
              dict(half=.20, z=(.35, 7.4), posts=[(-3.2, -2.6, .35), (-1.25, 1.4, .9)]),
              dict(half=.20, z=(.35, 7.0), posts=[(1.85, 2.45, .35), (4.15, 4.45, .35), (6.3, 6.95, .35)])]),
    "river-barge": dict(
        label=["RIVER BARGE"], v=.08, tris=70000, half=(2.25, -5.65, 5.65), drop=("river-barge-far", "cargo-half", "sweep", "pole-*"),
        ops=[{"op": "add", "when": "before", "box": (-1.0, 1.0, 2.70, 4.34, .95, 3.20)},
             {"op": "cut", "xz": [(-.86, 1.02), (.86, 1.02), (.86, 1.95), (0, 3.02), (-.86, 1.95)], "y": (2.4, 4.7)},
             {"op": "cut", "yz": [(2.86, 2.02), (4.18, 2.02), (4.18, 2.12), (3.52, 2.90), (2.86, 2.12)], "x": (-1.4, 1.4)},
             {"op": "add", "box": (-1.84, 1.84, -5.48, -2.6, -.1, .8)}, {"op": "add", "box": (-1.84, 1.84, 2.6, 5.48, -.1, .8)},              # under the raked ends
             {"op": "add", "box": (1.32, 1.50, -3.3, 4.6, .9, 1.18)}, {"op": "add", "box": (1.18, 1.52, 4.0, 5.1, .9, 1.16)},                  # the oar, shipped and lying on the deck
             {"op": "add", "box": (-1.50, -1.32, -3.0, 4.2, .9, 1.18)}]),                                               # the two poles, side by side
}
AP.KINDS.update(KINDS)
AP.PS.SLOPE_EVERY = 3                          # a wide hull leans out just above the water: the wedge under it steeper than a hall's eaves need
real_load, real_ops = AP.load, AP.ops


def tube(a, b, r, n=14, top=.75):
    a, b = np.array(a, float), np.array(b, float)
    ang = np.arange(n) * 2 * math.pi / n
    c = np.stack([np.cos(ang), np.sin(ang), 0 * ang], 1)
    V = np.vstack([a + c * r, b + c * r * top, a, b])
    T = []
    for i in range(n):
        j = (i + 1) % n
        T += [(i, j, n + i), (j, n + j, n + i), (2 * n, j, i), (2 * n + 1, n + i, n + j)]
    return V, np.array(T)


def floated(V):
    """Afloat in the base: the base is the water, and the hull under it ends flat inside it."""
    return np.column_stack([V[:, :2], np.maximum(V[:, 2], -.5)])


def load(kind, sk):
    """The model afloat, its sails swung in line with the ship, flattened and made slabs, its masts thickened."""
    if "sails" not in sk:
        V, T = real_load(kind, sk)
        return floated(V), T
    parts = [real_load(kind, dict(sk, drop=tuple(sk["drop"]) + tuple(sk["sails"])))]
    names = [o.name for o in bpy.data.objects if o.type == "MESH"]
    for s, (deg, y0) in sk["sails"].items():
        V, T = real_load(kind, dict(drop=[n for n in names if n != s]))
        a = math.radians(deg)
        x, y = V[:, 0].copy(), V[:, 1] - y0
        V[:, 0] = (x * math.cos(a) - y * math.sin(a)) * .30                         # back in line, and most of the belly pressed out
        V[:, 1] = y0 + x * math.sin(a) + y * math.cos(a)
        for d in np.arange(-sk["thick"], sk["thick"] + 1e-6, sk["v"] / K * .8):
            parts.append((V + np.array([d, 0, 0]), T))
    parts += [tube(a, b, r) for a, b, r in sk["masts"]]
    out, tri, n = [], [], 0
    for V, T in parts:
        out.append(V)
        tri.append(T + n)
        n += len(V)
    return floated(np.vstack(out)), np.vstack(tri)


def ops(g, sk, when):
    real_ops(g, dict(sk, ops=[o for o in sk.get("ops", ()) if "yz" not in o]), when)
    for o in sk.get("ops", ()):
        if "yz" in o and o.get("when", "after") == when:                              # a polygon (y, z), run across the ship
            g.poly_yz([(a * K, B + b * K) for a, b in o["yz"]], o["x"][0] * K, o["x"][1] * K, val=o["op"] == "add")


real_base = AP.RP.base


def base(g, *a):
    """The first two millimetres of hull stand straight up out of the water, so its flare never hangs over the base."""
    lo, hi = int(round(B / g.v)), int(round((B + .5 * K) / g.v))
    g.S[:, :, lo:hi] |= g.S[:, :, hi:hi + 1]
    g.S = AP.outside_filled(g.S)                                                   # no hollow shut in anywhere
    real_base(g, *a)


AP.load, AP.ops, AP.RP.base = load, ops, base

if __name__ == "__main__":
    if not all([AP.make(k)["ok"] for k in sys.argv[1:] or KINDS]):
        raise SystemExit("PRINT_FAILED")
