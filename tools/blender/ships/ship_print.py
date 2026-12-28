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
from scipy import ndimage as ND
from scipy.sparse import coo_matrix, csgraph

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
    # A ship with square sails is braced hard round, her spars turned until their ends come in over her deck, where thin webs can stand under them. `rig` says which pieces turn:
    # `at` where the mast stands, `y` the part of a piece that belongs to it, `turn` the degrees from fore-and-aft they come to (None: left as they are).
    "saltreach-pride": dict(
        label=["SALTREACH PRIDE"], v=.10, tris=90000, half=(2.75, -11.5, 9.5), drop=("saltreach-pride-far", "sails-set", "tackle", "hoist-crate", "wheel"),
        rig=[dict(pieces=("yard-fore", "sails-rolled"), y=(-9, -3.2), at=(0, -5.60), turn=33), dict(pieces=("yard-main", "sails-rolled"), y=(-3.2, 2.6), at=(0, -.45), turn=33),
             dict(pieces=("yard-mizzen", "sails-rolled"), y=(2.6, 9), at=(0, 5.55), turn=10)],
        hold=dict(rail=[(-9, 3.45), (-7.5, 2.95), (-5, 2.30), (-2, 1.95), (0, 1.90), (3, 1.96), (6, 2.22), (9, 2.62)], deck=0.66, y=(-9.1, 9.3)),
        masts=[((0, -5.60, .3), (0, -5.60, 10.75), .26), ((0, -.50, .3), (0, -.42, 12.55), .28), ((0, 5.45, .3), (0, 5.62, 10.55), .25)],
        webs=[dict(half=.18, z=(0, 4.2), posts=[(-10.6, -10.2, .2), (-9.0, -8.6, .2)])],
        braces=[dict(at=(0, -5.60), turn=33, half=.15, z=(1.2, 9), posts=[(-.2, .2, 2.6)]), dict(at=(0, -.45), turn=33, half=.15, z=(1.2, 10.5), posts=[(-.2, .2, 4.5)]),
                dict(at=(0, 5.55), turn=10, half=.15, z=(1.5, 10), posts=[(-.2, .2, 2.4)])]),
    "ember-coast-trader": dict(
        label=["EMBER COAST TRADER"], v=.08, tris=70000, half=(2.3, -7.2, 6.5), drop=("ember-coast-trader-far", "washing", "goat"),
        rig=[dict(pieces=("yard",), y=(-9, 9), at=(0, 1.45), turn=-9, thick=.15)],
        hold=dict(rail=[(-6, 1.86), (-5, 1.52), (-3.6, 1.20), (-1.6, .96), (.2, .90), (2.2, .95), (4, 1.12), (5, 1.30), (5.8, 1.52)], deck=0.4, y=(-6.1, 5.9)),
        masts=[((0, 1.45, .2), (0, 1.52, 5.70), .27)],
        ops=[{"op": "cut", "box": (-2.05, 2.05, -7.2, -2.45, 2.3, 9)}],                                                                   # the loose ropes about the sail's free corner
        braces=[dict(at=(0, 1.45), turn=-9, half=.14, z=(.4, 8.4), posts=[(-3.75, -3.45, .4), (-1.75, -1.45, .4), (-.2, .3, .4), (2.6, 2.9, .4)])]),
    "red-lantern": dict(
        label=["THE RED LANTERN"], v=.10, tris=90000, half=(2.45, -9.4, 10.45), drop=("red-lantern-far", "tiller"),
        rig=[dict(pieces=("sail-%d" % (i + 1),), y=(-12, 12), at=(0, y), turn=None, squash=.6, thick=.12) for i, y in enumerate((-6.25, -3.12, .35, 4.62, 8.02))],
        hold=dict(rail=[(-7.7, 2.70), (-6.4, 2.18), (-4.6, 1.58), (-2.2, 1.14), (0, 1.02), (2.6, 1.16), (5, 1.62), (6.6, 2.10), (7.75, 2.62)], deck=0.55, y=(-9.0, 8.9)),
        masts=[((0, y, .3), (0, y, z), r) for y, z, r in ((-6.25, 8.7, .25), (-3.12, 10.4, .25), (.35, 11.6, .28), (4.62, 10.4, .25), (8.02, 8.5, .25))],
        ops=[{"op": "add", "yz": [(9.2, 2.2), (10.2, 3.2), (10.2, 3.7), (9.2, 3.7)], "x": (-.16, .16)}],                                                    # the lantern's bracket
        braces=[dict(at=(0, y), turn=t, half=.13, z=(.5, 11.5), posts=[(-1.5, -1.25, .5), (-.2, .2, .5), (1.25 + .3 * (i == 2), 1.5 + .3 * (i == 2), .5)])
                for i, (y, t) in enumerate(((-6.25, 9), (-3.12, -11), (.35, 8), (4.62, -11), (8.02, 13)))]),
    "carrion-queen": dict(
        label=["THE CARRION QUEEN"], v=.10, tris=100000, half=(2.55, -12.7, 9.6), drop=("carrion-queen-far", "wheel"), ropes=False,
        rig=[dict(pieces=("yards-" + n,), y=(-12, 12), at=(0, y), turn=33, thick=.18) for n, y in (("fore", -6.36), ("main", -1.27), ("mizzen", 4.97))],
        hold=dict(rail=[(-9.4, 2.38), (-7.5, 2.10), (-5, 1.84), (-2, 1.68), (0, 1.64), (3, 1.70), (6, 1.98), (9.0, 2.42)], deck=0.66, y=(-9.5, 9.3)),
        masts=[((0, -6.30, .3), (0, -6.42, 12.75), .33), ((0, -1.30, .3), (0, -1.24, 13.72), .34), ((0, 4.90, .3), (0, 5.05, 12.75), .33)],
        webs=[dict(half=.20, z=(0, 4.2), posts=[(-11.5, -11.1, 0), (-9.7, -9.0, 0)])],
        braces=[dict(at=(0, y), turn=33, half=.17, close=.16, z=(1.0, 13.6), posts=[(-2.7, -2.4, 1.0), (-1.45, -1.2, 1.0), (-.2, .2, 1.0), (1.2, 1.45, 1.0), (2.4, 2.7, 1.0)]) for y in (-6.36, -1.27, 4.97)]),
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
    if "rig" in sk:
        return rigged(kind, sk)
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


def unroped(V, T):
    """The triangles without the rope: every loose piece longer than half a metre whose triangles all have a side under five centimetres is a rope, and at this scale would print as a hair."""
    _, at = np.unique(np.round(V, 4), axis=0, return_inverse=True)
    W = at.reshape(-1)[T]
    n = int(W.max()) + 1
    e = np.vstack([W[:, :2], W[:, 1:]])
    _, lab = csgraph.connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    own = lab[W[:, 0]]
    P = V[T]
    side = np.sqrt(((P - np.roll(P, 1, axis=1)) ** 2).sum(2)).min(1)
    k = int(lab.max()) + 1
    fat, lo, hi = np.zeros(k), np.full((k, 3), 1e9), np.full((k, 3), -1e9)
    np.maximum.at(fat, own, side)
    np.minimum.at(lo, own, P.min(1))
    np.maximum.at(hi, own, P.max(1))
    rope = (fat < .05) & (np.linalg.norm(hi - lo, axis=1) > .5)
    print("PRINT ropes left out: %d" % int((rope & (fat > 0)).sum()), flush=True)
    return V, T[~rope[own]]


def rigged(kind, sk):
    """The model afloat, every sail and spar braced round (`rig` above), pressed flat about its own line and made a slab, the masts thickened."""
    turned = sorted({p for r in sk["rig"] for p in r["pieces"]})
    parts = [real_load(kind, dict(sk, drop=tuple(sk["drop"]) + tuple(turned)))]
    if sk.get("ropes") is False:
        parts = [unroped(*parts[0])]
    names = [o.name for o in bpy.data.objects if o.type == "MESH"]
    for r in sk["rig"]:
        th, sq = r.get("thick", .10), r.get("squash", .35)
        for p in r["pieces"]:
            V, T = real_load(kind, dict(drop=[n for n in names if n != p]))
            mid = V[T].mean(1)[:, 1]
            T = T[(mid >= r["y"][0]) & (mid < r["y"][1])]
            use = np.unique(T)
            q = V[use, :2] - np.array(r["at"])
            axis = np.linalg.eigh((q - q.mean(0)).T @ (q - q.mean(0)))[1][:, 1]
            axis = axis * (1 if axis[0] + axis[1] > 0 else -1)
            n = np.array([-axis[1], axis[0]])
            along, off = (V[:, :2] - np.array(r["at"])) @ axis, (V[:, :2] - np.array(r["at"])) @ n
            a = math.atan2(axis[0], axis[1]) if r["turn"] is None else math.radians(r["turn"])
            ax, nn = np.array([math.sin(a), math.cos(a)]), np.array([-math.cos(a), math.sin(a)])
            W = np.column_stack([np.array(r["at"]) + along[:, None] * ax + off[:, None] * nn * sq, V[:, 2]])
            for d in np.arange(-th, th + 1e-6, sk["v"] / K * .8):
                parts.append((W + np.array([nn[0] * d, nn[1] * d, 0]), T))
    parts += [tube(a, b, r) for a, b, r in sk["masts"]]
    out, tri, n = [], [], 0
    for V, T in parts:
        out.append(V)
        tri.append(T + n)
        n += len(V)
    return floated(np.vstack(out)), np.vstack(tri)


def brace(g, w):
    """`air_print.web` for a sail that is braced round: the same pointed arches, in the upright plane the sail stands in."""
    a = math.radians(w["turn"])
    X, Y = np.meshgrid(g.c[0] / K - w["at"][0], g.c[1] / K - w["at"][1], indexing="ij")
    along, off = X * math.sin(a) + Y * math.cos(a), np.abs(-X * math.cos(a) + Y * math.sin(a))
    Z = (g.c[2] - B) / K
    line = np.full(X.shape, 1e9)
    for s0, s1, zs in w["posts"]:
        line = np.minimum(line, zs + AP.UP * np.maximum(0, np.maximum(s0 - along, along - s1)))
    i, j = np.where(off <= w["half"])
    if "close" in w:                                                               # a sail torn to ribbons: its small holes and slits closed, so no rag is left hanging by a thread
        r = max(1, int(round(w["close"] * K / g.v)))
        s = np.round(along[i, j] * K / g.v).astype(int)
        s -= s.min() - r - 1
        up = np.where((Z >= w["z"][0]) & (Z <= w["z"][1]))[0]
        flat = np.zeros((s.max() + r + 2, len(up) + 2 * r + 2), bool)
        for q in range(len(up)):
            np.logical_or.at(flat[:, q + r + 1], s, g.S[i, j, up[q]])
        a, b = np.mgrid[-r:r + 1, -r:r + 1]
        flat = ND.binary_fill_holes(ND.binary_closing(flat, structure=a * a + b * b <= r * r + 1))
        for q in range(len(up)):
            g.S[i, j, up[q]] |= flat[s, q + r + 1]
    col = g.S[i, j]
    over = np.logical_or.accumulate(col[:, ::-1], axis=1)[:, ::-1]
    g.S[i, j] = col | (over & (Z[None] >= line[i, j][:, None]) & (Z >= w["z"][0]) & (Z <= w["z"][1]))


def hold(g, h):
    """The hull made solid: the open model is a skin of planks, so below her deck every row is filled from side to side, and above it her bulwark is given a wall that a printer can lay."""
    Y, Z = g.c[1] / K, (g.c[2] - B) / K
    rail = np.interp(Y, *zip(*h["rail"]))
    j = np.where((Y >= h["y"][0]) & (Y <= h["y"][1]))[0]
    lo, hi = np.where(Z >= -.5)[0][0], np.where(Z <= rail[j].max())[0][-1] + 1
    A = g.S[:, j, lo:hi]
    F = np.logical_or.accumulate(A, axis=0) & np.logical_or.accumulate(A[::-1], axis=0)[::-1] & (Z[None, None, lo:hi] <= rail[None, j, None])
    n = int(round(h.get("wall", .27) * K / g.v))
    core = F.copy()
    for _ in range(n):
        core = AP.PS.ero6_2d(core) if core.ndim == 2 else np.stack([AP.PS.ero6_2d(core[:, :, k]) for k in range(core.shape[2])], axis=2)
    below = Z[None, None, lo:hi] <= (rail - h["deck"])[None, j, None]
    g.S[:, j, lo:hi] = A | (F & (below | ~core))


def ops(g, sk, when):
    if when == "before" and "hold" in sk:
        hold(g, sk["hold"])
    real_ops(g, dict(sk, ops=[o for o in sk.get("ops", ()) if "yz" not in o]), when)
    for o in sk.get("ops", ()):
        if "yz" in o and o.get("when", "after") == when:                              # a polygon (y, z), run across the ship
            g.poly_yz([(a * K, B + b * K) for a, b in o["yz"]], o["x"][0] * K, o["x"][1] * K, val=o["op"] == "add")
    if when == "after":
        for w in sk.get("braces", ()):
            brace(g, w)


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
