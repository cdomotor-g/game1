"""The Well (building id "well"), built to its look sheet and spec: docs/art/sheets/well.png and well.md.

    blender --background --python tools/blender/build_well.py -- [--out PATH]

A round kerb of dressed grey stone in five courses with a flat coping; two upright square oak posts standing on it,
left and right; a small steep gabled roof of grey-brown wooden shingles whose ridge runs from post to post (a round log
ridge piece); a wooden windlass with rope between the posts and a dark iron crank on the right-hand post; a wooden
bucket on the rope inside the shaft; a long stone trough joined to the kerb on the right and running away from it,
a little water spilling from its far end; trodden earth and a few tufts of grass round it.

Units are metres. The well stands on Z = 0, the shaft's centre at the origin. The windlass is seen broadside from the
front (glTF +z, Blender -Y); the trough runs towards +X (the right-hand side seen from the front).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import build_house as bh  # noqa: E402

bh.rng.seed(41)
rng = bh.rng

KERB_H = 0.95
COURSES = 5
R_OUT, R_IN = 1.15, 0.80
POST_X, POST_W = 0.98, 0.17
POST_TOP = 2.75
WIND_Z = 2.0
EAVE_Z = 2.62
HALF_SPAN = 0.88
RISE = HALF_SPAN * 1.19                 # about 50 degrees
TROUGH_X0, TROUGH_X1, TROUGH_W, TROUGH_H = 1.0, 3.0, 0.86, 0.68

TILES = {
    "wood": (0, 256, 256, 512),
    "shingle": (256, 256, 512, 512),
    "earth": (0, 0, 256, 256),
    "rope": (256, 128, 512, 256),
    "ashlar": (256, 40, 512, 128),
}
PAL = C.palette("well")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark
    PAL["iron"]["base"],     # 1 iron, from the palette
    (0.20, 0.26, 0.30),      # 2 water
    (0.20, 0.30, 0.11),      # 3 grass
    (0.30, 0.40, 0.16),      # 4 grass, lighter
]


def box(B, tile, c, size, **k):
    return B.box(tile, c, size, **k)


def kerb(B):
    h = KERB_H / COURSES
    for i in range(COURSES):
        C.ring_course(B, "ashlar", i * h, (i + 1) * h - 0.004, R_OUT + rng.uniform(-0.01, 0.015), R_IN,
                      n=18, rot=i * 0.21, jitter=0.012, ref=(2.2, 0.45))
    # the flat coping, a little proud of the courses
    C.ring_course(B, "ashlar", KERB_H, KERB_H + 0.09, R_OUT + 0.07, R_IN - 0.04, n=18, rot=0.1, jitter=0.01, ref=(2.2, 0.4))
    # inside: the water a long way down
    ring = [B.bm.verts.new((math.cos(2 * math.pi * i / 18) * (R_IN - 0.02), math.sin(2 * math.pi * i / 18) * (R_IN - 0.02), 0.24))
            for i in range(18)]
    f = B.quad(ring, (0, 0, 1))
    B.assign([f], "sw2")


def posts_and_roof(B):
    top = POST_TOP
    for sx in (-1, 1):
        x = sx * POST_X
        B.box("wood", (x, 0, (KERB_H + 0.09 + top) / 2), (POST_W, POST_W, top - KERB_H - 0.09), bevel=0.018, orient="long", ends=True, ref=1.0)
        # a tie beam across the gable and two struts up to the roof, so the gable is not an empty triangle
        B.box("wood", (x, 0, EAVE_Z - 0.05), (0.12, 2 * HALF_SPAN - 0.1, 0.11), bevel=0.012, orient="long", ends=True)
        for sy in (-1, 1):
            C.curved_brace(B, (x, sy * 0.06, 2.2), (x, sy * (HALF_SPAN - 0.25), EAVE_Z - 0.06), Vector((0, 1, 0)) * sy, 0.05,
                           depth=0.09, width=0.09, segs=2)
        B.box("wood", (x, 0, EAVE_Z + 0.55), (0.1, 1.0, 0.09), bevel=0.01, orient="long")          # collar
    # shingle slopes: slabs, the ridge running from post to post
    L = math.hypot(HALF_SPAN, RISE) + 0.08
    for s in (-1, 1):
        d = Vector((0, -s * HALF_SPAN, RISE)).normalized()          # up the slope
        xh = Vector((1, 0, 0))
        n_out = Vector((0, s * RISE, HALF_SPAN)).normalized()
        rotm = Matrix(((xh.x, d.x, xh.cross(d).x), (xh.y, d.y, xh.cross(d).y), (xh.z, d.z, xh.cross(d).z)))
        mid = Vector((0, s * HALF_SPAN / 2, EAVE_Z + RISE / 2)) + n_out * 0.04
        B.box("shingle", tuple(mid), (2.5, L, 0.075), rotm=rotm, ref=(3.2, 3.2))     # one swatch covers about 3 m of roof
    # the round log ridge piece
    C.frustum(B, "wood", (-1.38, 0, EAVE_Z + RISE + 0.05), (1.38, 0, EAVE_Z + RISE + 0.05), 0.095, 0.095, n=8, ref=1.0)


def windlass(B):
    z = WIND_Z
    C.frustum(B, "rope", (-0.66, 0, z), (0.66, 0, z), 0.15, 0.15, n=10, ref=(0.6, 0.5))             # the drum, rope wound on it
    C.frustum(B, "wood", (-0.68, 0, z), (-0.62, 0, z), 0.17, 0.17, n=10)                              # a flange at each end
    C.frustum(B, "wood", (0.62, 0, z), (0.68, 0, z), 0.17, 0.17, n=10)
    C.frustum(B, "sw1", (-1.18, 0, z), (1.32, 0, z), 0.032, 0.032, n=6)                                # the iron axle through both posts
    # the crank on the right-hand post: an arm down and a handle out
    box(B, "sw1", (1.32, 0, z - 0.17), (0.05, 0.05, 0.36))
    box(B, "sw1", (1.43, 0, z - 0.34), (0.26, 0.05, 0.05))
    box(B, "sw1", (1.55, 0, z - 0.34), (0.1, 0.07, 0.07))
    # rope down the shaft, and the bucket on it
    box(B, "rope", (0, 0, (z - 0.12 + 0.72) / 2), (0.028, 0.028, z - 0.12 - 0.72))
    C.frustum(B, "wood", (0, 0, 0.5), (0, 0, 0.72), 0.105, 0.135, n=8, ref=0.5)
    C.frustum(B, "sw1", (0, 0, 0.54), (0, 0, 0.57), 0.112, 0.112, n=8, caps=(False, False))
    for sx in (-1, 1):
        d = Vector((-sx * 0.135, 0, 0.17))
        a = Vector((sx * 0.135, 0, 0.72))
        b = a + d
        C.curved_brace(B, a, b, Vector((sx, 0, 0)), 0.02, depth=0.02, width=0.02, segs=1, tile="sw1")


def trough(B):
    x0, x1, w, h, t = TROUGH_X0, TROUGH_X1, TROUGH_W, TROUGH_H, 0.14
    L = x1 - x0
    cx = (x0 + x1) / 2
    for sy in (-1, 1):
        B.box("ashlar", (cx, sy * (w / 2 - t / 2), h / 2), (L, t, h), bevel=0.022, edges="all", ref=(1.6, 0.45), jitter=0.005)
    B.box("ashlar", (x1 - t / 2, 0, 0.25), (t, w, 0.5), bevel=0.022, edges="all", ref=(0.9, 0.4), jitter=0.005)   # the far end, lower: water spills over it
    B.box("ashlar", (cx, 0, 0.07), (L, w - 0.02, 0.14), ref=(1.6, 0.4))
    # the water, and the little spill from the far end
    wf = B.quad([B.bm.verts.new(v) for v in ((x0 + 0.1, -w / 2 + t, 0.5), (x1 - t, -w / 2 + t, 0.5), (x1 - t, w / 2 - t, 0.5), (x0 + 0.1, w / 2 - t, 0.5))],
                (0, 0, 1))
    B.assign([wf], "sw2")
    sp = B.quad([B.bm.verts.new(v) for v in ((x1 + 0.0, -0.07, 0.5), (x1 + 0.0, 0.07, 0.5), (x1 + 0.1, 0.07, 0.04), (x1 + 0.1, -0.07, 0.04))], (1, 0, 0))
    B.assign([sp], "sw2")
    ring = [B.bm.verts.new((x1 + 0.2 + math.cos(2 * math.pi * i / 12) * 0.26 * (1 + rng.uniform(-0.1, 0.1)),
                            math.sin(2 * math.pi * i / 12) * 0.2, 0.03)) for i in range(12)]
    B.assign([B.quad(ring, (0, 0, 1))], "sw2")


def grass(B):
    spots = [(-1.55, -0.9), (-1.2, 1.4), (0.2, 1.65), (1.5, -1.5), (0.4, -1.75), (2.6, 0.8), (3.1, -0.9), (-0.4, -1.9)]
    for k, (x, y) in enumerate(spots):
        for _ in range(5):
            bx, by = x + rng.uniform(-0.08, 0.08), y + rng.uniform(-0.08, 0.08)
            h = rng.uniform(0.18, 0.34)
            a = rng.uniform(0, 2 * math.pi)
            lean = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.03, 0.1)
            w = 0.022
            perp = Vector((-math.sin(a), math.cos(a), 0)) * w
            p0, p1 = Vector((bx, by, 0.02)) - perp, Vector((bx, by, 0.02)) + perp
            tip = Vector((bx, by, 0.02 + h)) + lean
            f = B.quad([B.bm.verts.new(p0), B.bm.verts.new(p1), B.bm.verts.new(tip)], Vector((lean.x, lean.y, 0.2)) if lean.length else (0, 0, 1))
            B.assign([f], "sw3" if (k + _) % 2 == 0 else "sw4")


def build():
    B = bh.Builder()
    C.ground_patch(B, "earth", (0.9, 0.0), 3.4, 2.3, z=0.012, ref=4.0)
    kerb(B)
    trough(B)
    posts_and_roof(B)
    windlass(B)
    grass(B)
    return B


DK_STONE, DK_SHINGLE, DK_TIMBER = C.ratio(PAL["stone"]), C.ratio(PAL["shingle"]), C.ratio(PAL["timber"])


def to_dark(rgb, dk, amount):
    """Move a colour towards the material's own dark colour (the palette's dark over its base)."""
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["ashlar"]:                                   # stone: damp and a little moss low down, water-stained near the trough
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.3) * (1 - bh._sm(0.05, 0.55, p.z))
        wet = 0.0 if p.x < 1.0 else (1 - bh._sm(0.3, 0.7, p.z)) * 0.5
        r, g, b = to_dark(rgb, DK_STONE, min(1.0, 1.2 * m + wet))
        r, g, b = r * (1 - 0.18 * m), g, b * (1 - 0.25 * m)                       # the moss: a little greener
        return r, g, b
    if kd == K["shingle"] and n.z < -0.2:                   # under the roof
        return to_dark(rgb, DK_SHINGLE, 1.0)
    if kd == K["wood"]:                                     # weathered oak, darker where it meets the stone
        return to_dark(rgb, DK_TIMBER, 0.7 * (1 - bh._sm(KERB_H, KERB_H + 0.5, p.z)))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "well-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "shingle": lambda h, w: C.swatch_cell("shingle", h, w, PAL["shingle"]["base"]),
        "earth": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["base"]),
        "rope": C.tex_rope,
        # the kerb and trough: the painted stone, with the dressed blocks' joints laid over it
        "ashlar": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"], mask=C.structure(bh.tex_ashlar(h, w), 0.6, 1.15)),
    })
    B = build()
    tris = C.export(B, out, arr, lambda b: C.weather(b, extra, ground=0.12))
    print("WELL_TRIANGLES", tris)
    print("WELL_BYTES", os.path.getsize(out))
    print("WELL_OUT", out)


if __name__ == "__main__":
    main()
