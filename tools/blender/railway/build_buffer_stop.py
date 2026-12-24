"""The buffer stop (look sheet docs/art/sheets/buffer-stop.png and .md, brief tools/blender/briefs/railway-1.md).

    blender --background --python tools/blender/railway/build_buffer_stop.py -- [--out PATH] [--print]

A timber frame across the end of the line: two stout posts, one on each rail, a heavy red beam with a white stripe at each end, two round iron
buffers on short stems, a sloping brace behind each post with iron straps and bolts, a square iron lantern with red glass on the beam, the last
2 m of rail on three sleepers running out of the front, a low heap of gravel behind. One mesh `body`, an empty `light` in the lantern.

Metres, Z = 0 on the ground, front (the buffers, towards the train coming in) towards Blender -Y. Origin: the middle of the track under the
beam. Rails: gauge 1.435, 0.07 x 0.07, head at Z = 0.28; sleepers 2.4 x 0.24 x 0.12, tops at Z = 0.21, 0.7 apart (the game's own track,
docs/js/vehicleform.js). `--print` also writes print/buffer-stop.stl (twice the town's scale) through rail_print.py.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rail_kit as K  # noqa: E402
from rail_kit import C, bh  # noqa: E402

bh.rng.seed(2512)

GAUGE, RAIL, RAIL_TOP, SLEEP_TOP = 1.435, 0.07, 0.28, 0.21
SLEEPERS = (0.0, -0.7, -1.4)                 # their middles along Y, 0.7 apart
RAIL_Y0, RAIL_Y1 = -2.0, 0.25                # 2 m out in front of the posts
POST_X, POST_Y, POST = GAUGE / 2, 0.02, 0.30
POST_TOP = RAIL_TOP + 1.4
BEAM_Y, BEAM_H, BEAM_D, BEAM_W, BEAM_Z = -0.20, 0.34, 0.30, 2.6, RAIL_TOP + 1.0
BUF_X, BUF_R = 0.85, 0.16
BRACE_FOOT_Y = 1.45
TILES = {
    "timber": (0, 256, 256, 512), "red": (256, 384, 384, 512), "white": (384, 384, 512, 512),
    "iron": (0, 128, 128, 256), "gravel": (128, 128, 256, 256), "ground": (256, 128, 384, 256),
}
PAL = C.palette("buffer-stop")
LOOK_K = {"timber": 1.12, "red": 0.95, "white": 0.95, "iron": 1.0, "gravel": 1.0, "ground": 1.0}
SWATCHES = [K.srgb("#a01c14"), K.srgb("#ff8a70"), (0.03, 0.03, 0.034)]       # 0 red glass, 1 its bright spot, 2 dark
OUT = os.path.join(K.STAGED, "buffer-stop.glb")
DK = {k: C.ratio(PAL[k]) for k in ("timber", "iron", "ground", "gravel")}


def track(B):
    for sx in (-1, 1):
        K.beam_box(B, "iron", (sx * GAUGE / 2, RAIL_Y0, RAIL_TOP - RAIL / 2), (sx * GAUGE / 2, RAIL_Y1, RAIL_TOP - RAIL / 2), RAIL, RAIL, bevel=0.008, ref=0.5)
    for y in SLEEPERS:
        B.box("timber", (0, y, SLEEP_TOP - 0.06), (2.4, 0.24, 0.12), bevel=0.012, edges="all", ref=(1.2, 0.5), jitter=0.002)


def frame(B):
    for sx in (-1, 1):                                                                   # a post on each rail
        B.box("timber", (sx * POST_X, POST_Y, (RAIL_TOP + POST_TOP) / 2), (POST, POST, POST_TOP - RAIL_TOP), bevel=0.02, edges="vtop", orient="long", ends=True, ref=0.8)
        B.box("iron", (sx * POST_X, POST_Y, RAIL_TOP + 0.06), (POST + 0.04, POST + 0.04, 0.12), bevel=0.006, ref=0.5)      # an iron shoe on the rail
    B.box("red", (0, BEAM_Y, BEAM_Z), (BEAM_W, BEAM_D, BEAM_H), bevel=0.02, orient="long", ends=True, ref=(1.3, 0.5))      # the beam, painted red
    for sx in (-1, 1):                                                                   # a white stripe at each end, wrapped round it
        B.box("white", (sx * (BEAM_W / 2 - 0.2), BEAM_Y, BEAM_Z), (0.2, BEAM_D + 0.045, BEAM_H + 0.02), bevel=0.008, edges="all", ref=0.5)
    for sx in (-1, 1):                                                                   # iron straps round the beam over each post, and bolts
        B.box("iron", (sx * POST_X, BEAM_Y, BEAM_Z), (0.12, BEAM_D + 0.03, BEAM_H + 0.03), bevel=0.005, ref=0.5)
        for dz in (-0.1, 0.1):
            for dx in (-0.03, 0.03):
                B.box("iron", (sx * POST_X + dx, BEAM_Y - BEAM_D / 2 - 0.025, BEAM_Z + dz), (0.03, 0.02, 0.03), ref=0.2)


def buffers(B):
    for sx in (-1, 1):
        x, y0 = sx * BUF_X, BEAM_Y - BEAM_D / 2
        C.frustum(B, "iron", (x, y0, BEAM_Z), (x, y0 - 0.14, BEAM_Z), 0.055, 0.045, n=10, caps=(False, True), ref=0.3)     # the stem
        C.frustum(B, "iron", (x, y0 - 0.12, BEAM_Z), (x, y0 - 0.16, BEAM_Z), BUF_R, BUF_R, n=16, caps=(True, False), ref=0.5)   # the head, a round disc
        C.frustum(B, "iron", (x, y0 - 0.16, BEAM_Z), (x, y0 - 0.19, BEAM_Z), BUF_R, BUF_R * 0.8, n=16, caps=(False, True), ref=0.5)
        B.box("iron", (x, y0 - 0.02, BEAM_Z), (0.22, 0.03, 0.22), bevel=0.006, ref=0.4)                                     # a plate where the stem meets the beam


def braces(B):
    for sx in (-1, 1):
        top = Vector((sx * POST_X, POST_Y + POST / 2 - 0.02, POST_TOP - 0.15))
        foot = Vector((sx * POST_X, BRACE_FOOT_Y, 0.12))
        K.beam_box(B, "timber", top, foot, 0.17, 0.2, ends=True, ref=0.8)
        d = foot - top
        rotm = d.to_track_quat("X", "Z").to_matrix()
        for t in (0.08, 0.55):                                                           # iron straps and bolts on the brace
            c = top + d * t
            B.box("iron", c, (0.1, 0.2, 0.23), rotm=rotm, bevel=0.005, ref=0.5)
            for dd in (-0.025, 0.025):
                B.box("iron", c + rotm @ Vector((dd, 0.105, 0.07)), (0.03, 0.025, 0.03), rotm=rotm, ref=0.2)
        B.box("timber", (sx * POST_X, BRACE_FOOT_Y + 0.06, 0.08), (0.3, 0.4, 0.16), bevel=0.012, ref=0.6)                      # a foot block
    B.box("timber", (0, BRACE_FOOT_Y, 0.2), (2 * POST_X, 0.12, 0.12), bevel=0.01, orient="long", ref=0.8)                     # a sill across the braces' feet


def lantern(B):
    """A square iron lantern on the middle of the beam's top, red glass on its four faces, a bright spot on each."""
    z0 = BEAM_Z + BEAM_H / 2
    B.box("iron", (0, BEAM_Y, z0 + 0.02), (0.26, 0.26, 0.04), bevel=0.004, ref=0.3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("iron", (sx * 0.1, BEAM_Y + sy * 0.1, z0 + 0.17), (0.035, 0.035, 0.26), ref=0.2)
    for ax in ("x", "y"):
        for s in (-1, 1):
            if ax == "x":
                B.box("sw0", (s * 0.105, BEAM_Y, z0 + 0.17), (0.012, 0.16, 0.2))
                B.box("sw1", (s * 0.112, BEAM_Y, z0 + 0.17), (0.01, 0.045, 0.05))
            else:
                B.box("sw0", (0, BEAM_Y + s * 0.105, z0 + 0.17), (0.16, 0.012, 0.2))
                B.box("sw1", (0, BEAM_Y + s * 0.112, z0 + 0.17), (0.045, 0.01, 0.05))
    B.box("iron", (0, BEAM_Y, z0 + 0.31), (0.24, 0.24, 0.03), bevel=0.004, ref=0.3)
    C.frustum(B, "iron", (0, BEAM_Y, z0 + 0.325), (0, BEAM_Y, z0 + 0.42), 0.19, 0.035, n=4, caps=(False, True), rot=math.pi / 4, ref=0.3)
    C.frustum(B, "iron", (0, BEAM_Y, z0 + 0.42), (0, BEAM_Y, z0 + 0.47), 0.025, 0.025, n=6, caps=(False, True), ref=0.2)


def ground(B):
    C.ground_patch(B, "ground", (0, 0), 1.5, 1.85, n=40, z=0.02, jitter=0.04)
    heap = [C.sphere(B, "gravel", (0, 1.05, 0.0), (1.15, 0.75, 0.24), seg=14, rings=6, ref=1.2, smooth=False)]       # the low heap behind
    for x, y in ((-0.9, 1.5), (0.8, 1.45)):
        heap.append(C.sphere(B, "gravel", (x, y, 0.0), (0.3, 0.25, 0.1), seg=8, rings=4, ref=0.6, smooth=False))
    for fs in heap:                                       # nothing below the ground
        for f in fs:
            for v in f.verts:
                v.co.z = max(v.co.z, 0.03)


def build():
    B = K.new_piece()
    ground(B)
    track(B)
    frame(B)
    buffers(B)
    braces(B)
    lantern(B)
    return B


def extra(p, kd, n, rgb):
    Kd = bh.KIND
    if kd == Kd["timber"]:
        rgb = K.darker(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.25 * (1 - bh._sm(0.1, 0.9, p.z)))
        if n.z < -0.2:
            rgb = K.darker(rgb, DK["timber"], 0.5)
    elif kd == Kd["iron"]:
        rgb = K.darker(rgb, DK["iron"], 0.25 * bh.vnoise3(p, 0.3))
    elif kd == Kd["gravel"]:
        rgb = K.darker(rgb, DK["gravel"], 0.5 * bh.vnoise3(Vector((p.x * 3, p.y * 3, p.z * 3)), 0.5))
    elif kd == Kd["ground"]:
        rgb = K.darker(rgb, DK["ground"], 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, 0)), 0.5))
    return rgb


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES, scale=1)
    arr = C.atlas({
        "timber": K.cell("timber", PAL["timber"]["base"], LOOK_K["timber"]),
        "red": K.cell("timber", PAL["red"]["base"], LOOK_K["red"]),
        "white": K.cell("timber", PAL["white"]["base"], LOOK_K["white"]),
        "iron": K.cell("iron", PAL["iron"]["base"], LOOK_K["iron"]),
        "gravel": K.cell("stone", PAL["gravel"]["base"], LOOK_K["gravel"]),
        "ground": K.cell("clay", PAL["ground"]["base"], LOOK_K["ground"]),
    })
    B = build()
    markers = [("light", (0, BEAM_Y, BEAM_Z + BEAM_H / 2 + 0.19))]
    pieces = [("body", B, (0, 0, 0))]
    tris = K.export_pieces(pieces, out, arr, extra, markers)
    K.report("buffer_stop", out, tris, pieces, markers)
    if "--print" in argv:
        import rail_print
        rail_print.buffer_stop()


if __name__ == "__main__":
    main()
