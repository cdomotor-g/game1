"""The railway signal (look sheet docs/art/sheets/railway-signal.png and .md, brief tools/blender/briefs/railway-1.md).

    blender --background --python tools/blender/railway/build_railway_signal.py -- [--out PATH] [--print]

A semaphore: a tall square timber post tapering a little (0.25 m at the foot, 5.5 m with its turned iron finial) on a square brick base 0.8 m
across, one arm at the top reaching to the viewer's LEFT (Blender -X) seen from the front. Two meshes and an empty:
  body   everything still: brick base, post, lamp, bracket, the ladder straight up the BACK with one foot plate at the top, the finial, one
         lever on the brick base and a wire up to the arm's crank. Origin: the middle of the post's foot, on the ground.
  arm    the board with its fishtail end, the red and green glasses on its root (the spectacle plate). Origin: ON THE PIVOT, so the game can
         turn it. Exported level (stop). Turned 45 degrees about the pivot, about the axis through the front (Blender Y; rotation_euler.y =
         -45 deg drops the free end), it is go: the green glass is then where the red one was, in front of the lamp.
  light  an empty at the lamp.
Red with a white band on the front, white with a black band on the back. `--print` also writes print/railway-signal.stl and
print/railway-signal-base.stl (twice the town's scale) through rail_print.py.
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

bh.rng.seed(2513)

BASE_W, BASE_H = 0.8, 0.5                         # the brick base, 0.8 m across
POST_H = 5.5
HW0, HW1 = 0.125, 0.085                           # the post's half width at the base's top and at the head: 0.25 m at the foot, tapering
Z_TOP = BASE_H + 4.6                              # top of the shaft
PIVOT = Vector((-0.33, -0.275, 4.9))
ARM_TIP = PIVOT.x - 1.4                            # 1.4 m from the pivot, reaching to the left
ARM_H = 0.3                                        # the board is 0.3 m deep
RED_L = Vector((0.33, 0.0, 0.0))                   # the red glass, relative to the pivot: in front of the lamp when level
GRN_L = Vector((0.33 / math.sqrt(2), 0.0, -0.33 / math.sqrt(2)))      # the green glass: turned 45 degrees about the pivot it lands on the lamp
LAMP = Vector((0.0, -0.165, PIVOT.z))
TILES = {
    "timber": (0, 256, 256, 512), "brick": (256, 256, 512, 512),
    "red": (0, 128, 128, 256), "white": (128, 128, 256, 256), "iron": (256, 128, 384, 256), "ground": (384, 128, 512, 256),
}
PAL = C.palette("railway-signal")
LOOK_K = {"timber": 0.92, "brick": 0.9, "red": 0.95, "white": 0.95, "iron": 1.0, "ground": 1.0}
SWATCHES = [K.srgb("#a01c14"), K.srgb("#ff8a70"), K.srgb("#1c6a2c"), K.srgb("#8dffa0"), (0.03, 0.03, 0.034)]   # red glass, its spot, green glass, its spot, dark
OUT = os.path.join(K.STAGED, "railway-signal.glb")
DK = {k: C.ratio(PAL[k]) for k in ("timber", "iron", "brick", "ground")}


def half(z):
    return HW0 + (HW1 - HW0) * (z - BASE_H) / (Z_TOP - BASE_H)


def post_body(B):
    C.ground_patch(B, "ground", (0, 0), 1.3, 1.3, n=32, z=0.02, jitter=0.05)
    B.box("brick", (0, 0, BASE_H / 2), (BASE_W, BASE_W, BASE_H), bevel=0.012, edges="vtop", ref=1.6)
    B.box("brick", (0, 0, BASE_H + 0.03), (BASE_W - 0.1, BASE_W - 0.1, 0.06), bevel=0.01, edges="all", ref=1.6)            # a plinth course
    r0, r1 = HW0 * math.sqrt(2), HW1 * math.sqrt(2)
    n = 4
    for k in range(n):                                                                       # the shaft, in four lengths so the grain does not stretch
        za, zb = BASE_H + (Z_TOP - BASE_H) * k / n, BASE_H + (Z_TOP - BASE_H) * (k + 1) / n
        ra, rb = r0 + (r1 - r0) * k / n, r0 + (r1 - r0) * (k + 1) / n
        C.frustum(B, "timber", (0, 0, za), (0, 0, zb), ra, rb, n=4, caps=(False, k == n - 1), rot=math.pi / 4, ref=1.2)
    B.box("timber", (0, 0, Z_TOP + 0.03), (0.2, 0.2, 0.06), bevel=0.01, edges="all", ref=0.4)                              # a cap
    z = Z_TOP + 0.06                                                                          # the turned iron finial
    C.frustum(B, "iron", (0, 0, z), (0, 0, z + 0.03), 0.075, 0.075, n=10, caps=(False, False), ref=0.3)
    C.frustum(B, "iron", (0, 0, z + 0.03), (0, 0, z + 0.06), 0.075, 0.035, n=10, caps=(False, False), ref=0.3)
    C.sphere(B, "iron", (0, 0, z + 0.1), (0.055, 0.055, 0.055), seg=10, rings=5, ref=0.3)
    C.frustum(B, "iron", (0, 0, z + 0.15), (0, 0, z + 0.2), 0.03, 0.03, n=8, caps=(False, False), ref=0.3)
    C.sphere(B, "iron", (0, 0, z + 0.22), (0.03, 0.03, 0.03), seg=8, rings=4, ref=0.2)
    C.frustum(B, "iron", (0, 0, z + 0.24), (0, 0, z + 0.34), 0.025, 0.004, n=6, caps=(False, False), ref=0.3)


def ladder(B):
    """One narrow iron ladder straight up the BACK, standing off the post on brackets, up to one foot plate at the top."""
    yl = HW0 + 0.12
    z0, z1 = 0.9, 4.95
    for sx in (-1, 1):
        B.box("iron", (sx * 0.1, yl, (z0 + z1) / 2), (0.035, 0.035, z1 - z0), bevel=0.004, ref=0.3)
    z = z0 + 0.15
    while z < z1 - 0.05:
        B.box("iron", (0, yl, z), (0.2, 0.022, 0.022), ref=0.2)
        z += 0.3
    for zb in (1.3, 2.6, 3.9, 4.8):
        h = half(zb)
        for sx in (-1, 1):
            B.box("iron", (sx * 0.1, (h + yl) / 2, zb), (0.03, yl - h + 0.03, 0.04), ref=0.2)
    zp = 5.0                                                                                  # the single foot plate, at the top
    B.box("timber", (0, yl + 0.14, zp), (0.42, 0.3, 0.04), bevel=0.006, edges="all", ref=0.6)
    for sx in (-1, 1):
        K.beam_box(B, "iron", (sx * 0.17, half(zp) + 0.01, zp - 0.28), (sx * 0.17, yl + 0.26, zp - 0.03), 0.03, 0.05, ref=0.3)


def lamp_and_bracket(B):
    """The lamp on the post front, behind the glasses; the bracket the arm pivots on; the bell crank the wire ends on."""
    zc, hw = PIVOT.z, half(PIVOT.z)
    B.box("iron", (LAMP.x, LAMP.y, zc), (0.24, 0.15, 0.34), bevel=0.01, ref=0.4)
    B.box("iron", (LAMP.x, LAMP.y, zc + 0.19), (0.28, 0.15, 0.03), bevel=0.006, ref=0.4)
    C.frustum(B, "iron", (LAMP.x, LAMP.y, zc + 0.205), (LAMP.x, LAMP.y, zc + 0.3), 0.105, 0.035, n=4, caps=(False, True), rot=math.pi / 4, ref=0.3)
    C.frustum(B, "iron", (LAMP.x, LAMP.y, zc + 0.3), (LAMP.x, LAMP.y, zc + 0.34), 0.02, 0.02, n=6, caps=(False, True), ref=0.2)
    B.box("iron", ((PIVOT.x + 0.0) / 2 - 0.02, -0.222, zc), (0.36, 0.045, 0.1), bevel=0.005, ref=0.3)                         # the bracket from the post to the pivot
    B.box("iron", (PIVOT.x, -0.222, zc), (0.13, 0.045, 0.13), bevel=0.005, ref=0.3)
    B.box("iron", (0.05, -hw - 0.02, 4.3), (0.1, 0.07, 0.16), bevel=0.005, ref=0.3)                                             # the crank


def lever_and_wire(B):
    """One iron lever on the brick base and a wire up to the crank near the arm. (A hand-wheel and a thin wire: left off the print.)"""
    lx, ly = -0.27, -BASE_W / 2 - 0.1
    B.box("iron", (lx, ly + 0.05, BASE_H + 0.1), (0.14, 0.18, 0.2), bevel=0.008, ref=0.4)                                     # the frame, on the base's front edge
    B.box("iron", (lx, ly + 0.05, BASE_H + 0.07), (0.22, 0.04, 0.04), ref=0.2)
    K.beam_box(B, "iron", (lx, ly, BASE_H + 0.12), (lx + 0.05, ly - 0.12, BASE_H + 0.42), 0.04, 0.05, ref=0.3)                  # the lever, leaning out
    C.sphere(B, "iron", (lx + 0.055, ly - 0.13, BASE_H + 0.46), (0.045, 0.045, 0.045), seg=8, rings=4, ref=0.2)
    p0, p1 = Vector((lx + 0.01, ly + 0.01, BASE_H + 0.5)), Vector((0.05, -half(4.3) - 0.07, 4.25))
    K.beam_box(B, "iron", p0, p1, 0.018, 0.018, bevel=0.0, ref=0.2)                                                          # the wire


def arm(A):
    """The board with its fishtail end, red in front with a white band near the outer end, white behind with a black band; the
    spectacle plate on the root with the red glass over the green; a hub bolt on the pivot. World coordinates (the piece's origin is the pivot)."""
    zc, xr = PIVOT.z, -0.26
    pts = [(xr, zc + ARM_H / 2), (ARM_TIP, zc + ARM_H / 2), (ARM_TIP + 0.24, zc), (ARM_TIP, zc - ARM_H / 2), (xr, zc - ARM_H / 2)]    # a fishtail
    C.prism(A, "red", pts, PIVOT.y - 0.025, PIVOT.y, ref=1.2)
    C.prism(A, "white", pts, PIVOT.y, PIVOT.y + 0.025, ref=1.2)
    bx = ARM_TIP + 0.5
    A.box("white", (bx, PIVOT.y - 0.03, zc), (0.22, 0.02, ARM_H + 0.0), bevel=0.003, ref=0.4)                                  # the white band, outer end, front
    A.box("iron", (bx, PIVOT.y + 0.03, zc), (0.22, 0.02, ARM_H + 0.0), bevel=0.003, ref=0.4)                                   # the black band, back
    A.box("timber", ((xr + ARM_TIP) / 2, PIVOT.y + 0.0, zc + ARM_H / 2 + 0.012), (abs(ARM_TIP - xr), 0.07, 0.024), bevel=0.004, orient="long", ref=0.8)     # a rim on the board's top edge
    # the spectacle plate on the root: iron, the glasses in rings
    px, pz = (PIVOT.x + RED_L.x + PIVOT.x + GRN_L.x) / 2 - 0.02, (zc + zc + GRN_L.z) / 2
    A.box("iron", (px, PIVOT.y, pz), (0.44, 0.04, 0.54), bevel=0.006, ref=0.5)
    for L, glass, spot in ((RED_L, "sw0", "sw1"), (GRN_L, "sw2", "sw3")):
        c = PIVOT + L
        C.frustum(A, "iron", (c.x, PIVOT.y - 0.01, c.z), (c.x, PIVOT.y - 0.042, c.z), 0.125, 0.125, n=16, caps=(False, True), ref=0.3)
        C.frustum(A, glass, (c.x, PIVOT.y - 0.04, c.z), (c.x, PIVOT.y - 0.056, c.z), 0.098, 0.098, n=16, caps=(False, True), ref=0.3)
        A.box(spot, (c.x - 0.035, PIVOT.y - 0.058, c.z + 0.035), (0.03, 0.006, 0.03))
    C.frustum(A, "iron", (PIVOT.x, PIVOT.y - 0.02, PIVOT.z), (PIVOT.x, PIVOT.y - 0.06, PIVOT.z), 0.045, 0.04, n=8, caps=(False, True), ref=0.2)    # the hub bolt


def extra(p, kd, n, rgb):
    Kd = bh.KIND
    if kd == Kd["brick"]:
        damp = (1 - bh._sm(0.05, 0.5, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = K.darker(rgb, DK["brick"], 0.7 * damp + 0.2 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
    elif kd == Kd["timber"]:
        rgb = K.darker(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.4, 1.5, p.z)))
    elif kd == Kd["iron"]:
        rgb = K.darker(rgb, DK["iron"], 0.25 * bh.vnoise3(p, 0.3))
    elif kd == Kd["ground"]:
        rgb = K.darker(rgb, DK["ground"], 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, 0)), 0.5))
    return rgb


def clearance():
    """The arm, turned 45 degrees about its pivot (dropped: go), must touch nothing in `body`; level (stop) too. Prints the faces that overlap."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    body, armo = bpy.data.objects["body"], bpy.data.objects["arm"]
    def tree(o):
        vs = [tuple(o.matrix_world @ v.co) for v in o.data.vertices]
        return BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in o.data.polygons], epsilon=0.0)
    t1 = tree(body)
    for label, deg in (("level", 0.0), ("dropped 45", -45.0)):
        armo.rotation_mode = "XYZ"
        armo.rotation_euler.y = math.radians(deg)
        bpy.context.view_layer.update()
        hits = t1.overlap(tree(armo))
        print("ARM_CLEARANCE %-10s overlapping face pairs with body: %d" % (label, len(hits)))
        for i, j in hits[:3]:
            pb = body.data.polygons[i]
            print("   body face at", tuple(round(c, 2) for c in (body.matrix_world @ pb.center)), "arm face at", tuple(round(c, 2) for c in (armo.matrix_world @ armo.data.polygons[j].center)))
    armo.rotation_euler.y = 0.0


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES, scale=1)
    arr = C.atlas({
        "timber": K.cell("timber", PAL["timber"]["base"], LOOK_K["timber"]),
        "brick": lambda h, w: np.clip(LOOK_K["brick"] * C.tex_brick(h, w, PAL["brick"], course=11, brick=31, seed=1215), 0, 1),
        "red": K.cell("timber", PAL["red"]["base"], LOOK_K["red"]),
        "white": K.cell("timber", PAL["white"]["base"], LOOK_K["white"]),
        "iron": K.cell("iron", PAL["iron"]["base"], LOOK_K["iron"]),
        "ground": K.cell("clay", PAL["ground"]["base"], LOOK_K["ground"]),
    })
    Bd, A = K.new_piece(), K.new_piece()
    post_body(Bd)
    ladder(Bd)
    lamp_and_bracket(Bd)
    lever_and_wire(Bd)
    arm(A)
    markers = [("light", tuple(LAMP))]
    pieces = [("body", Bd, (0, 0, 0)), ("arm", A, tuple(PIVOT))]
    tris = K.export_pieces(pieces, out, arr, extra, markers)
    K.report("railway_signal", out, tris, pieces, markers)
    clearance()
    if "--print" in argv:
        import rail_print
        rail_print.railway_signal()


if __name__ == "__main__":
    main()
