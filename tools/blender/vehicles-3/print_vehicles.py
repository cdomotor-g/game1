"""The prints of the third batch: one watertight solid a file, no supports, by the airship and ship prints' own steps (airships/air_print.py, ships/ship_print.py).

    python tools/blender/vehicles-3/print_vehicles.py <id> [<id> ...]        (needs bpy, numpy, scipy)

The two boats are afloat in a base that is the water, 4.175 mm to the metre like every ship and train. The pump cart and the sled would be ten millimetres long at that, so they
print at 20 mm to the metre: the cart on a short piece of track, the sled on her snow. What is too thin to print (a post, a bar) is made two millimetres thick, rope is left out,
and under whatever hangs in the air an upright web comes down in pointed arches.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ships"))
import ship_print as SP  # noqa: E402

AP = SP.AP
STAGED, PRINT = os.path.join(HERE, "staged"), os.path.join(HERE, "print")
os.makedirs(PRINT, exist_ok=True)
both = lambda f: [q for sg in (1, -1) for q in f(sg)]
T = .055                                       # radius of a two millimetre bar at 20 mm to the metre

KINDS = {                                      # metres of the thing itself: x across, y towards the back, z up; `lift` is how far the model stands above the base
    "hob-and-nob": dict(
        k=20.0, lift=.16, label=["HOB AND NOB"], v=.10, tris=70000, half=(1.12, -1.46, 1.46), drop=(),
        rods=[((0, -.95, 1.81), (0, .95, 1.81), T)] + both(lambda s: [((-.40, s * .95, 1.81), (.40, s * .95, 1.81), T)]) + [((sx * .27, sy * .27, .82), (sx * .09, sy * .045, 1.80), .06) for sx in (1, -1) for sy in (1, -1)],
        ops=both(lambda s: [{"op": "add", "box": (s * .7175 - .045, s * .7175 + .045, -1.36, 1.36, -.1, .16)}])
            + [{"op": "add", "box": (-1.02, 1.02, y - .11, y + .11, -.1, .06)} for y in (-1.2, -.72, -.24, .24, .72, 1.2)]
            + [{"op": "add", "box": (-.62, .62, -1.12, 1.12, -.1, .72)},                                      # the works under the deck are one block, the wheels standing proud of it
               {"op": "add", "yz": [(-.24, .8), (.24, .8), (.05, 1.8), (-.05, 1.8)], "x": (-.07, .07)}],
        webs=[dict(half=.05, z=(.8, 1.85), posts=[(-.24, .24, .85)])]),
    "nine-and-the-drum": dict(
        k=20.0, lift=.0, label=["NINE AND", "THE DRUM"], v=.10, tris=70000, half=(.72, -1.62, 2.02), drop=("cargo-half", "lantern", "brake"),
        rods=both(lambda s: [((s * .36, 1.14, .05), (s * .40, 1.30, 1.42), T), ((s * .395, 1.27, 1.26), (s * .43, .56, .43), .04)]) + [((-.44, 1.30, 1.42), (.44, 1.30, 1.42), T)]
            + both(lambda s: [((s * .36, y, 0), (s * .345, y, .4), T) for y in (-.86, 0, .92)]),
        ops=[{"op": "add", "box": (-.26, .26, -1.12, 1.16, -.1, .42)}]),
    "reed-duchess": dict(
        k=4.175, label=["THE REED", "DUCHESS"], v=.09, tris=80000, half=(3.55, -7.55, 7.75), drop=("reed-duchess-far", "cargo-half"),
        rods=both(lambda s: [((s * x, y, .7), (s * x, y, 3.0), .20) for x, y in ((1.28, 3.05), (1.22, 4.62), (.98, 6.2))]) + [((0, -2.42, .5), (0, -2.42, 5.7), .30)],
        ops=both(lambda s: [{"op": "add", "yz": [(-1.18, 0), (1.98, 0), (1.98, 1.1), (1.78, 1.9), (1.2, 2.5), (.4, 2.75), (-.4, 2.5), (-.98, 1.9), (-1.18, 1.1)], "x": tuple(sorted((s * 1.5, s * 2.84)))}])
            + [{"op": "add", "box": (-.09, .09, 6.6, 7.4, -.3, .9)}, {"op": "add", "box": (-.10, .10, 6.90, 7.30, .6, 2.9)}, {"op": "add", "box": (-.12, .12, -7.35, -6.6, -.2, 1.6)},
               {"op": "add", "box": (-.13, .13, -6.8, -6.4, -.2, 1.5)}, {"op": "add", "box": (-.28, .28, -6.5, -5.9, -.2, 1.5)}],
        webs=[dict(half=.14, z=(.6, 3.3), posts=[(2.2, 2.7, .6), (4.45, 4.8, .6), (6.45, 7.3, .6)])]),
    "concordia": dict(
        k=4.175, label=["CONCORDIA"], v=.10, tris=80000, half=(4.95, -10.25, 10.25), drop=("concordia-far", "oars-*"),
        rods=[((0, -.55, .8), (0, -.55, 8.5), .25), ((-3.5, -.72, 6.75), (3.5, -.72, 6.75), .16)] + both(lambda s: [((s * 1.40, 5.95, 2.78), (s * 1.98, 7.78, -.5), .17)])
            + both(lambda s: [((s * .92, 5.3, 1.3), (s * .92, 5.3, 3.2), .17), ((s * .82, 7.1, 1.9), (s * .82, 7.1, 3.3), .17)]),
        ops=both(lambda s: [{"op": "add", "xz": [(s * 1.6, -.3), (s * 4.55, -.3), (s * 4.55, .02), (s * 1.6, .98)], "y": (-4.75, 4.75)}])
            + both(lambda s: [{"op": "add", "xz": [(s * 1.6, -.3), (s * 4.72, -.3), (s * 4.72, .10), (s * 1.6, 1.22)], "y": (y - .11, y + .11)} for y in [(i - 6.5) * .69 for i in range(14)]])      # oars: a ribbed slab
            + [{"op": "add", "box": (-.42, .42, -6.48, -5.9, .8, 4.35)}, {"op": "add", "box": (-.30, .30, -9.9, -8.0, -.4, .2)},
               {"op": "add", "box": (-.20, .20, -8.3, -7.4, -.3, 1.5)}, {"op": "add", "box": (-.55, .55, -7.5, -6.8, -.3, 1.4)},
               {"op": "add", "xz": [(-3.3, 6.6), (0, 2.6), (3.3, 6.6)], "y": (-.86, -.56)}, {"op": "add", "box": (-.10, .10, 6.6, 8.6, -.4, 2.6)}],
        webs=[dict(half=.14, z=(-.1, 5.8), posts=[(8.9, 9.9, -.1), (7.6, 8.62, 2.0)]), dict(half=.14, z=(.0, 2.6), posts=[(-9.6, -8.9, .2), (-8.5, -8.0, 0)]),
              dict(half=.14, z=(.9, 3.6), posts=[(5.0, 5.35, 1.0), (6.95, 7.5, 1.7)])]),
}
ship_load, ship_base = AP.load, AP.RP.base


def load(kind, sk):
    if "lift" in sk:
        V, F = SP.real_load(kind, sk)
        V = V + np.array([0, 0, sk["lift"]])
    else:
        V, F = ship_load(kind, sk)
    out, tri, n = [V], [F], len(V)
    for a, b, r in sk.get("rods", ()):
        W, G = SP.tube(a, b, r, top=1.0)
        out.append(W)
        tri.append(G + n)
        n += len(W)
    return np.vstack(out), np.vstack(tri)


def main():
    AP.STAGED, AP.PRINT = STAGED, PRINT
    AP.KINDS.update(KINDS)
    AP.load = load
    ok = True
    for kind in sys.argv[1:] or KINDS:
        AP.K = SP.K = KINDS[kind]["k"]
        AP.RP.base = SP.real_base if "lift" in KINDS[kind] else ship_base
        ok = AP.make(kind)["ok"] and ok
    if not ok:
        raise SystemExit("PRINT_FAILED")


if __name__ == "__main__":
    main()
