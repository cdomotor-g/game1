"""The print of the fishing boat: one watertight solid, no supports, afloat in a base that is the water, by the ship prints' own steps (ships/ship_print.py).

    python tools/blender/boats/boat_print.py old-tunny        (needs bpy, numpy, scipy)

Scale 4.175 mm to the metre, as the ships, so she stands beside them at her true size: 29 mm long. She is an open boat, so she prints open. Her sail is set fore and aft and made a
solid slab, her mast is thickened, the rod, oars, ropes and the catch are left out, and thin upright webs under the sail's foot come down in pointed arches.
"""
import os
import sys

import bpy  # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ships"))
import ship_print as SP  # noqa: E402

SP.AP.STAGED, SP.AP.PRINT = os.path.join(HERE, "staged"), os.path.join(HERE, "print")
os.makedirs(SP.AP.PRINT, exist_ok=True)
KINDS = {
    "old-tunny": dict(
        label=["OLD TUNNY"], v=.06, tris=40000, half=(1.5, -3.85, 4.15), drop=("old-tunny-far", "lid", "rod", "oar-*", "catch-*"),
        sails={"sail": (10.0, -1.184)}, thick=.10, masts=[((0, -1.055, -.4), (0, -1.25, 4.15), .16)],
        ops=[{"op": "add", "box": (-.09, .09, 3.2, 3.5, -.1, 1.3)}],
        webs=[dict(half=.12, z=(.1, 5.6), posts=[(-3.35, -2.9, .5), (-1.4, -.9, .1), (1.3, 1.7, .1)])]),
}
SP.AP.KINDS.update(KINDS)

if __name__ == "__main__":
    if not all([SP.AP.make(k)["ok"] for k in sys.argv[1:] or KINDS]):
        raise SystemExit("PRINT_FAILED")
