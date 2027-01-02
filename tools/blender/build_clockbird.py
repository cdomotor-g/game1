"""The brass bird on your own roof (P-131, proposed): the one from the inventor's workshop (gearwork.py `bird`), a little larger
so it can be made out from the street, with its key and its wings as parts that move.

  python3 tools/blender/bpy_run.py tools/blender/build_clockbird.py -- docs/world/models/clockwork/clockbird.glb

Nodes: bird (the body, its feet at 0 0 0, looking out of the screen), key, wing_l, wing_r, each about its own pivot."""
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C                     # noqa: E402
import build_house as bh               # noqa: E402
import round_kit as K                  # noqa: E402
import castle_stone as W               # noqa: E402
import build_clockwork as BW           # noqa: E402
import gearwork as G                   # noqa: E402

S = 1.7        # a third of a metre tall is lost on a roof; half a metre is not
USED = ("gold", "steel")


def main():
    argv = C.argv()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout({k: BW.TILES[k] for k in USED}, BW.SWATCHES, scale=1)
    make = BW.textures()
    arr = C.atlas({k: make[k] for k in USED})
    B, parts, I = W.Builder(), {}, Matrix.Identity(4)
    G.bird(B, I, s=S, wings=False, key=False)
    for name, q in (("wing_l", 1), ("wing_r", -1)):
        b, at = W.Builder(), (q * .060 * S, -.030 * S, .185 * S)
        with K.placed(b, Matrix.Scale(S, 4)):
            G.plume(b, q)
        parts[name] = (b, at)
    b = W.Builder()
    with K.placed(b, Matrix.Scale(S, 4)):
        G.winder(b)
    parts["key"] = (b, (0, .020 * S, .205 * S))
    out = os.path.abspath(argv[0])
    tris = K.export(B, parts, out, arr, lambda q: C.weather(q, None, ground=-9), markers={})
    print("CLOCKBIRD_TRIANGLES", tris, "BYTES", os.path.getsize(out))


if __name__ == "__main__":
    main()
