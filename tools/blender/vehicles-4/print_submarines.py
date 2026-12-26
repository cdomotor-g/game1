"""The prints of the two submarines: one watertight solid a file, no supports, 4.175 mm to the metre like every ship and train, by the steps of vehicles-3/print_vehicles.py.

    python tools/blender/vehicles-4/print_submarines.py [<id> ...]        (needs bpy, numpy, scipy)

Drebbel's Folly stands on her stones, her oars thick and down to the base. The Lantern Fish is afloat in a base that is the water, her lantern on a thick arm.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "vehicles-3"))
import numpy as np  # noqa: E402
import print_vehicles as PV  # noqa: E402

both = PV.both
UP = .93                                       # from the foot of the Folly's stones to her waterline
ARM = [(0, y, z) for y, z in ((-4.08, .9), (-4.09, 1.95), (-4.17, 2.33), (-4.33, 2.63), (-4.58, 2.85), (-4.87, 2.96), (-5.22, 2.96))]
RAIL = ([(-3.7, 1.52), (-3.0, 1.66), (-2.05, 1.70), (-2.05, 2.75), (-3.7, 2.75)], [(.50, 1.65), (1.6, 1.52), (2.6, 1.33), (3.7, 1.10), (3.7, 2.75), (.50, 2.75)])      # over the walkway: her rail is too thin to print
PV.STAGED, PV.PRINT = os.path.join(HERE, "staged"), os.path.join(HERE, "print")
PV.KINDS.clear()
PV.KINDS.update({
    "drebbels-folly": dict(
        k=4.175, lift=UP, label=["DREBBEL'S", "FOLLY"], v=.09, tris=70000, half=(2.60, -5.0, 5.15), drop=("drebbels-folly-far",),
        rods=both(lambda s: [((s * 2.34, (i - 2.5) * .87, -.05), (s * 1.42, (i - 2.5) * .87, UP + .56), .17) for i in range(6)]),
        ops=both(lambda s: [{"op": "add", "xz": [(s * 2.18, -.1), (s * 2.44, -.1), (s * 2.32, .30), (s * 2.06, .66), (s * 1.98, .60)], "y": ((i - 2.5) * .87 - .13, (i - 2.5) * .87 + .13)} for i in range(6)])      # the blades
            + [{"op": "add", "box": (-.62, .62, -3.1, 3.3, -.1, UP - .35)}, {"op": "add", "box": (-.10, .10, 3.2, 4.75, -.1, UP + .5)}],
        webs=[dict(half=.13, z=(0, UP + 1.3), posts=[(-4.1, -3.0, 0), (3.2, 4.7, 0)])]),
    "lantern-fish": dict(
        k=4.175, lift=0.0, label=["LANTERN FISH"], v=.09, tris=70000, half=(2.0, -6.1, 6.2), drop=("lantern-fish-far",),
        rods=[(a, b, .15) for a, b in zip(ARM, ARM[1:])],
        ops=both(lambda s: [{"op": "add", "xz": [(0, -.3), (s * .70, -.3), (s * 1.0, .36), (0, .36)], "y": (4.45, 5.38)}])
            + [{"op": "add", "box": (-.09, .09, 5.2, 5.75, -.3, .6)}]
            + both(lambda s: [{"op": "cut", "yz": q, "x": tuple(sorted((s * .20, s * .62)))} for q in RAIL]),
        webs=[dict(half=.10, z=(.9, 3.0), posts=[(-5.0, -3.9, 1.0)])]),
})



def plug(kind, y0, y1, up, skin=.035, dy=.12, floor=-.6):
    """A solid inside for a hull that is only a skin: her own outline, `skin` metres in, as slabs along her."""
    V, F = PV.SP.real_load(kind, dict(drop=[n for n in NAMES[kind]]))
    r = np.random.default_rng(1)
    a, b, c = (V[F[:, k]] for k in range(3))
    p = [V]
    for _ in range(80):
        u, v = r.random(len(a)), r.random(len(a))
        f = u + v > 1
        u[f], v[f] = 1 - u[f], 1 - v[f]
        p.append(a + (b - a) * u[:, None] + (c - a) * v[:, None])
    p = np.concatenate(p)
    out = []
    for y in np.arange(y0, y1, dy):
        q = p[np.abs(p[:, 1] - y) < dy * .75]
        q = q[np.abs(q[:, 0]) < 1.45]
        ang = np.arctan2(q[:, 0], q[:, 2] - .55)
        side = []
        for k in np.linspace(0, np.pi, 19):
            m = np.abs(np.abs(ang) - k) < .11
            d = np.hypot(q[m, 0], q[m, 2] - .55)
            side.append((k, max(.02, np.percentile(d, 25) - skin) if m.any() else .02))
        pts = [(d * np.sin(k), max(floor, .55 + d * np.cos(k)) + up) for k, d in side]
        out.append({"op": "add", "when": "before", "xz": pts + [(-x, z) for x, z in reversed(pts)], "y": (y - dy / 2 - .01, y + dy / 2 + .01)})
    return out


plain = PV.load


def load(kind, sk):
    """Nothing of her goes lower than half way down into the base."""
    V, F = plain(kind, sk)
    return np.column_stack([V[:, :2], np.maximum(V[:, 2], -.5)]), F


PV.load = load
NAMES = {"drebbels-folly": ("drebbels-folly-far", "oars-left", "oars-right", "rudder", "hatch", "tubes", "floats")}
if __name__ == "__main__":
    PV.AP.STAGED = PV.STAGED
    PV.KINDS["drebbels-folly"]["ops"] += plug("drebbels-folly", -3.9, 3.9, UP)
    PV.AP.PS.SLOPE_EVERY = 5                                             # nothing here leans far out: gentler wedges than a galleon's
    PV.main()
