"""The Stables: a long oak-framed barn under one steep thatched roof, with wagon doors standing open on a straw-floored aisle, a
hay hatch and pulley over them, and four stalls with red half doors down the right side (docs/art/sheets/stables.md).

    blender --background --python tools/blender/build_stables.py -- [--out PATH]

Built with the front gable on -X and turned at the end (round_kit.turn_front), so the right side is -Y here. Metres, on Z = 0.
The stalls are empty: the game draws the animals that are really kept there. The two wagon doors are nodes of their own,
`door-l` and `door-r`, with their pivots on the hinges.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C          # noqa: E402
import build_house as bh    # noqa: E402
import round_kit as K       # noqa: E402

bh.rng.seed(1520)
rng = bh.rng

# ---- 12 m long, 5.5 m wide, 2.6 m to the eaves, 5.6 m to the ridge
bh.W, bh.D = 12.0, 5.5
bh.HW, bh.HD = 6.0, 2.75
bh.WALL_Z0, bh.WALL_H, bh.PITCH, bh.EAVE, bh.GABLE = 0.35, 2.6, 0.88, 0.45, 0.42
bh.ROOF_HW = bh.HD + bh.EAVE
bh.ZE = bh.WALL_H - bh.EAVE * bh.PITCH
bh.ZA = bh.ZE + bh.ROOF_HW * bh.PITCH
bh.XL = bh.HW + bh.GABLE
HW, HD, Z0, ZH, PITCH = bh.HW, bh.HD, bh.WALL_Z0, bh.WALL_H, bh.PITCH

DOOR = 1.22                          # half the wagon doorway
AISLE = 1.32                         # half the aisle inside
HATCH = (0.72, 2.92, 4.02)           # the hay hatch: half its width, foot, head
STALLS = (-4.35, -1.45, 1.45, 4.35)  # the middles of the four stalls
SW2, SH = 0.60, 2.34                 # half a stall's doorway, its head
FL = 0.06                            # the straw floor

TILES = {
    "plaster": (0, 256, 256, 512), "thatch": (256, 256, 512, 512), "wood": (0, 128, 128, 256), "planks": (128, 128, 256, 256),
    "stone": (256, 128, 384, 256), "straw": (384, 128, 512, 256), "door": (0, 0, 128, 128), "ground": (128, 0, 256, 128),
    "leather": (256, 48, 384, 128), "trough": (384, 48, 512, 128),
}
PAL = C.palette("stables")
THATCH = K.mix_pal(PAL["thatch"], C.palette("theatre")["thatch"], 0.45)       # the two sheets' straw, so the two roofs match
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark
    (0.16, 0.16, 0.17),      # 1 iron
    (0.36, 0.47, 0.50),      # 2 water
    (0.55, 0.55, 0.54),      # 3 the horseshoe, bright iron
    PAL["straw"]["dark"],    # 4 rope
]


def rake(y):
    return ZH + (HD - abs(y)) * PITCH


def wall(B, frame, polys, t=0.18):
    """Plaster panels `polys` [(across, up), ...] set in the wall whose outside is the frame's y = 0."""
    with K.placed(B, frame):
        for p in polys:
            C.prism(B, "plaster", p, 0.02, t, ref=3.0)


def timbers(B, frame, beams):
    """Oak in the same frame: (x0, z0, x1, z1, width), standing a little proud of the plaster."""
    with K.placed(B, frame):
        for x0, z0, x1, z1, w in beams:
            B.beam((x0, 0.06, z0), (x1, 0.06, z1), 0.24, w, bevel=0.018 if w >= 0.2 else 0)


def rect(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def gables(B):
    h, z0, z1 = HATCH
    for x, deg in ((-HW, 180), (HW, 0)):
        F = K.facing((x, 0, 0), deg)
        front = deg == 180
        if front:
            wall(B, F, [rect(-HD, -DOOR, Z0, ZH), rect(DOOR, HD, Z0, ZH), rect(-DOOR, DOOR, 2.44, ZH),
                        [(-HD, ZH), (-h, ZH), (-h, rake(h))], [(HD, ZH), (h, ZH), (h, rake(h))],
                        rect(-h, h, ZH, z0), [(-h, z1), (h, z1), (h, rake(h)), (0, rake(0)), (-h, rake(h))]])
            t = [(s * DOOR + s * 0.11, 0.05, s * DOOR + s * 0.11, ZH, 0.24) for s in (-1, 1)]
            t += [(-HD, ZH, HD, ZH, 0.34)]                                                             # the great beam over the doors
            t += [(s * (h + 0.10), ZH, s * (h + 0.10), rake(h + 0.10) - 0.05, 0.22) for s in (-1, 1)]  # the hatch's posts, sill and head
            t += [(-h - 0.15, z0 - 0.06, h + 0.15, z0 - 0.06, 0.16), (-h - 0.2, z1 + 0.09, h + 0.2, z1 + 0.09, 0.20)]
            t += [(s * (HD - 0.15), 1.25, s * (DOOR + 0.24), 2.42, 0.17) for s in (-1, 1)]
        else:
            wall(B, F, [rect(-HD, HD, Z0, ZH), [(-HD, ZH), (HD, ZH), (0, rake(0))]])
            t = [(-HD, ZH, HD, ZH, 0.30)]
            t += [(x_, Z0, x_, ZH, 0.22) for x_ in (-0.92, 0.92)]
            t += [(s * (HD - 0.1), 1.15, s * 1.05, 2.45, 0.18) for s in (-1, 1)]
            t += [(s * 0.72, ZH, s * 0.72, rake(0.72) - 0.05, 0.20) for s in (-1, 1)]
            t += [(-1.2, 4.12, 1.2, 4.12, 0.18)]
        t += [(s * (HD - 0.13), Z0 - 0.02, s * (HD - 0.13), ZH, 0.28) for s in (-1, 1)]
        t += [(s * (HD + 0.12), rake(HD + 0.12) - 0.14, 0, rake(0) - 0.14, 0.24) for s in (-1, 1)]
        if front:
            t += [(s * DOOR + s * 0.2, Z0 + 0.06, s * HD, Z0 + 0.06, 0.18) for s in (-1, 1)]
        else:
            t += [(-HD, Z0 + 0.06, HD, Z0 + 0.06, 0.18)]
        timbers(B, F, t)
        # rough stone under the sill
        with K.placed(B, F):
            n = 9
            for i in range(n):
                xa, xb = -HD - 0.08 + (2 * HD + 0.16) * i / n, -HD - 0.08 + (2 * HD + 0.16) * (i + 1) / n
                if front and xb > -DOOR - 0.02 and xa < DOOR + 0.02:
                    if xa < -DOOR:
                        xb = -DOOR
                    elif xb > DOOR:
                        xa = DOOR
                    else:
                        continue
                B.box("stone", ((xa + xb) / 2, 0.06 + rng.uniform(-0.02, 0.02), Z0 / 2), (xb - xa - 0.015, 0.36, Z0), bevel=0.04, ref=1.6, jitter=0.02)


def sides(B):
    for s in (-1, 1):
        F = K.facing((0, s * HD, 0), s * 90)
        # in this frame x runs along the wall: with the right side (s = -1) it is the model's x, on the left side it is -x
        if s < 0:
            cuts = [-HW] + [v for c in STALLS for v in (c - SW2, c + SW2)] + [HW]
            wall(B, F, [rect(a, b, Z0, ZH) for a, b in zip(cuts[::2], cuts[1::2])] + [rect(c - SW2, c + SW2, SH, ZH) for c in STALLS])
            t = [(-HW, ZH - 0.09, HW, ZH - 0.09, 0.24)]
            for c in STALLS:
                t += [(c + k * (SW2 + 0.09), 0.1, c + k * (SW2 + 0.09), ZH - 0.1, 0.20) for k in (-1, 1)]
                t += [(c - SW2, SH + 0.05, c + SW2, SH + 0.05, 0.14)]
            for a, b in zip(cuts[::2], cuts[1::2]):
                lo, hi = a + (0.16 if a > -HW else 0.24), b - (0.16 if b < HW else 0.24)
                t += [(lo, 1.42, hi, 1.42, 0.15), (lo, Z0 + 0.06, hi, Z0 + 0.06, 0.16)]
                if b < HW:
                    t += [(lo + 0.05, 1.50, hi - 0.05, ZH - 0.22, 0.15)]
                else:
                    t += [(hi - 0.05, 1.50, lo + 0.05, ZH - 0.22, 0.15)]
        else:
            wall(B, F, [rect(-HW, HW, Z0, ZH)])
            t = [(-HW, ZH - 0.09, HW, ZH - 0.09, 0.24), (-HW, Z0 + 0.06, HW, Z0 + 0.06, 0.18), (-HW, 1.45, HW, 1.45, 0.15)]
            xs = [-6 + 12 * i / 5 for i in range(6)]
            t += [(x, Z0, x, ZH - 0.1, 0.22) for x in xs[1:-1]]
            t += [(xs[0] + 0.3, 1.5, xs[1] - 0.12, ZH - 0.2, 0.16), (xs[5] - 0.3, 1.5, xs[4] + 0.12, ZH - 0.2, 0.16), (xs[2] + 0.12, 1.4, xs[3] - 0.12, 0.5, 0.16)]
        timbers(B, F, t)
        with K.placed(B, F):
            n = 17
            for i in range(n):
                xa, xb = -HW + 0.1 + (2 * HW - 0.2) * i / n, -HW + 0.1 + (2 * HW - 0.2) * (i + 1) / n
                parts = [(xa, xb)]
                if s < 0:
                    for c in STALLS:
                        parts = [q for a, b in parts for q in ((a, min(b, c - SW2)), (max(a, c + SW2), b)) if q[1] - q[0] > 0.12]
                for a, b in parts:
                    B.box("stone", ((a + b) / 2, 0.06 + rng.uniform(-0.02, 0.02), Z0 / 2), (b - a - 0.015, 0.36, Z0), bevel=0.04, ref=1.6, jitter=0.02)


def inside(B):
    """The straw floor, the plank walls of the aisle and the stalls, and the loft's boards over them."""
    # floors
    for x0, x1, y0, y1 in ((-HW - 0.05, HW - 0.15, -AISLE, AISLE), (-HW + 0.15, HW - 0.15, -HD - 0.02, -AISLE)):
        n, m = round((x1 - x0) / 1.4), max(1, round((y1 - y0) / 1.4))
        fs = []
        for i in range(n):
            for j in range(m):
                xa, xb, ya, yb = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * j / m, y0 + (y1 - y0) * (j + 1) / m
                fs.append(B.quad([B.bm.verts.new((x, y, FL)) for x, y in ((xa, ya), (xb, ya), (xb, yb), (xa, yb))], (0, 0, 1)))
        B.assign(fs, "straw", ref=1.45)

    def boards(p0, p1, z0, z1, want, n):
        p0, p1 = Vector(p0), Vector(p1)
        fs = []
        for i in range(n):
            a, b = p0.lerp(p1, i / n), p0.lerp(p1, (i + 1) / n)
            fs.append(B.quad([B.bm.verts.new((q.x, q.y, z)) for q, z in ((a, z0), (b, z0), (b, z1), (a, z1))], want))
        B.assign(fs, "planks", ref=2.6)
    top = 2.42
    boards((-HW + 0.16, AISLE, 0), (HW - 0.16, AISLE, 0), FL, top, (0, -1, 0), 9)
    boards((-HW + 0.16, -AISLE, 0), (HW - 0.16, -AISLE, 0), FL, top, (0, 1, 0), 9)
    boards((-HW + 0.16, -AISLE - 0.08, 0), (HW - 0.16, -AISLE - 0.08, 0), FL, top, (0, -1, 0), 9)
    boards((HW - 0.16, -AISLE, 0), (HW - 0.16, AISLE, 0), FL, top, (-1, 0, 0), 3)
    for s in (-1, 1):                                   # behind the front wall, beside the doorway
        boards((-HW + 0.19, s * DOOR, 0), (-HW + 0.19, s * AISLE, 0), FL, top, (1, 0, 0), 1)
    xs = [-HW + 0.16] + [(a + b) / 2 for a, b in zip(STALLS, STALLS[1:])] + [HW - 0.16]
    for i, x in enumerate(xs):
        if i > 0:
            boards((x - 0.05, -AISLE - 0.08, 0), (x - 0.05, -HD + 0.18, 0), FL, top, (-1, 0, 0), 1)
        if i < len(xs) - 1:
            boards((x + 0.05, -AISLE - 0.08, 0), (x + 0.05, -HD + 0.18, 0), FL, top, (1, 0, 0), 1)
    f = B.quad([B.bm.verts.new(p) for p in ((-HW + 0.1, -HD + 0.1, top), (HW - 0.1, -HD + 0.1, top), (HW - 0.1, HD - 0.1, top), (-HW + 0.1, HD - 0.1, top))], (0, 0, -1))
    B.assign([f], "wood", ref=1.4)
    # beams across the aisle, seen through the doors
    for x in (-4.4, -2.2, 0.0, 2.2, 4.4):
        B.beam((x, -AISLE, top - 0.09), (x, AISLE, top - 0.09), 0.18, 0.18, bevel=0)
        for s in (-1, 1):
            B.box("wood", (x, s * (AISLE - 0.05), (FL + top) / 2), (0.16, 0.12, top - FL), orient="long")


def stall_doors(B):
    for c in STALLS:
        with K.placed(B, K.facing((c, -HD, 0.13), -90)):
            with K.placed(B, Matrix.Translation((-SW2 + 0.02, 0.0, 0))):
                K.leaf(B, 2 * SW2 - 0.04, 1.26, "door", side=-1, ledges=(0.16, 0.80), knob=False, ref=1.3)
            B.box("sw1", (SW2 - 0.10, -0.05, 0.86), (0.22, 0.05, 0.05))
        B.box("stone", (c, -HD + 0.02, 0.05), (2 * SW2 - 0.02, 0.36, 0.10), bevel=0.02, ref=1.6)


def hatch(B):
    h, z0, z1 = HATCH
    F = K.facing((-HW, 0, 0), 180)
    with K.placed(B, F):
        B.box("sw0", (0, 1.25, (z0 + z1) / 2), (2 * h + 0.2, 0.05, z1 - z0 + 0.3))
        for s in (-1, 1):
            B.box("planks", (s * (h + 0.05), 0.72, (z0 + z1) / 2), (0.06, 1.1, z1 - z0 + 0.1), ref=1.6)
        B.box("planks", (0, 0.72, z1 + 0.05), (2 * h + 0.1, 1.1, 0.06), ref=1.6)
        # the hay, heaped to the sill and hanging out a little
        C.sphere(B, "straw", (0, 0.62, z0 + 0.10), (0.86, 0.72, 0.78), seg=12, rings=8, ref=1.0, smooth=True)
        C.sphere(B, "straw", (-0.34, 0.30, z0 + 0.06), (0.42, 0.36, 0.34), seg=9, rings=6, ref=1.0, smooth=True)
        C.sphere(B, "straw", (0.36, 0.26, z0 + 0.04), (0.38, 0.33, 0.28), seg=9, rings=6, ref=1.0, smooth=True)
        for i in range(11):
            x = -h + 0.02 + (2 * h - 0.3) * i / 10
            w = rng.uniform(0.22, 0.34)
            up = rng.uniform(0.10, 0.34)
            y = rng.uniform(-0.10, 0.04)
            bh.straw_card(B, Vector((x, y + 0.1, z0 + up)), Vector((x + w, y + 0.1, z0 + up)), Vector((x - 0.03, y - 0.05, z0 - 0.10 - rng.uniform(0, 0.1))), Vector((x + w + 0.03, y - 0.05, z0 - 0.10)), Vector((0, -1, 0)))
        # the beam, its pulley and rope
        zb = 4.42
        B.beam((0, 0.5, zb), (0, -0.98, zb), 0.20, 0.24, bevel=0.02)
        B.beam((0, -0.05, zb - 0.42), (0, -0.52, zb - 0.10), 0.12, 0.12, bevel=0)
        yp = -0.80
        B.box("sw1", (0, yp, zb - 0.19), (0.05, 0.05, 0.16))
        C.frustum(B, "sw1", (-0.07, yp, zb - 0.42), (0.07, yp, zb - 0.42), 0.17, 0.17, n=12)
        C.frustum(B, "sw3", (-0.085, yp, zb - 0.42), (0.085, yp, zb - 0.42), 0.055, 0.055, n=8)
        for y, zl in ((yp - 0.17, 2.55), (yp + 0.17, 2.95)):
            C.frustum(B, "sw4", (0, y, zb - 0.42), (0, y, zl), 0.022, 0.022, n=5)
        B.beam((0, yp - 0.17, 2.56), (0, yp - 0.10, 2.42), 0.05, 0.05, tile="sw1", bevel=0)
        B.beam((0, yp - 0.10, 2.42), (0, yp - 0.02, 2.50), 0.05, 0.05, tile="sw1", bevel=0)
        # the horseshoe on the great beam, open end up
        ps = [Vector((0.12 * math.sin(a), -0.085, ZH - 0.02 - 0.13 * math.cos(a))) for a in (math.radians(v) for v in range(-140, 141, 40))]
        for a, b in zip(ps, ps[1:]):
            B.beam(a, b, 0.04, 0.055, tile="sw3", bevel=0)


def wagon_door(s):
    """One leaf of the wagon doors (s = -1 left as you face it, 1 right), its hinge on the doorpost, swung most of the way open."""
    D = C.Builder()
    F = K.facing((-HW, 0, 0), 180)
    hinge = Vector((s * DOOR, -0.05, 0.09))
    w, h = DOOR - 0.03, 2.30
    with K.placed(D, F @ Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(s * 105), 4, "Z")):
        # standing on the hinge, running towards the other leaf, facing out when shut
        n = 5
        for i in range(n):
            D.box("wood", (-s * w * (i + 0.5) / n, 0, h / 2), (w / n - 0.012, 0.07, h), bevel=0.01, orient="long", ref=1.0)
        D.box("sw0", (-s * w / 2, 0, h / 2), (w - 0.03, 0.045, h - 0.03))
        for z in (0.32, 1.15, 1.98):
            for y in (-0.06, 0.06):
                D.box("wood", (-s * w / 2, y, z), (w * 0.96, 0.05, 0.17), orient="long", bevel=0.01, ref=1.0)
        for z in (0.32, 1.98):
            for y in (-0.095, 0.095):
                D.box("sw1", (-s * w * 0.36, y, z), (w * 0.68, 0.025, 0.06))
    return D, tuple(F @ hinge)


def ridge(B):
    """The bound ridge: a rope over the roll every metre and a rod along each side."""
    zc = bh.ZA + bh.THATCH_T + 0.07
    n = 13
    prev = None
    for i in range(n):
        x = -bh.XL + 0.25 + (2 * bh.XL - 0.5) * i / (n - 1)
        z = zc - bh.sag(x)
        ps = [Vector((x, 0.36 * math.sin(a), z + 0.33 * math.cos(a))) for a in (math.radians(v) for v in (-112.5, -67.5, -22.5, 22.5, 67.5, 112.5))]
        for a, b in zip(ps, ps[1:]):
            B.beam(a, b, 0.055, 0.045, tile="sw4", bevel=0)
        if prev:
            for k in (0, -1):
                B.beam(prev[k], ps[k], 0.05, 0.05, tile="wood", bevel=0)
        prev = ps


def right_yard(B):
    # the long stone trough with water in it
    x0, x1, yc, w, h = 0.35, 3.05, -4.05, 0.92, 0.62
    for y in (yc - w / 2 + 0.07, yc + w / 2 - 0.07):
        B.box("trough", ((x0 + x1) / 2, y, h / 2), (x1 - x0, 0.14, h), bevel=0.025, ref=2.8)
    for x in (x0 + 0.07, x1 - 0.07):
        B.box("trough", (x, yc, h / 2), (0.14, w - 0.27, h), bevel=0.0, ref=2.8)
    B.box("sw2", ((x0 + x1) / 2, yc, h - 0.13), (x1 - x0 - 0.2, w - 0.2, 0.02))
    # the hitching rail, 2 m, standing by itself
    for x in (3.95, 5.65):
        B.box("wood", (x, yc, 0.52), (0.14, 0.14, 1.04), orient="long", bevel=0.015)
    B.beam((3.75, yc, 0.98), (5.85, yc, 0.98), 0.12, 0.13)


def back_yard(B):
    F = K.facing((HW, 0, 0), 0)
    with K.placed(B, F):
        with K.placed(B, Matrix.Translation((0, -0.04, 2.98))):
            K.shutters(B, 0.98, 0.96)
        # the straw heap with a pitchfork stuck in it
        K.round_wall(B, "straw", (-0.75, -0.72), [(1.12, 0.03), (0.98, 0.26), (0.66, 0.72), (0.30, 1.06), (0.0, 1.16)], n=14, ref=1.1, dv=0.5)
        for i in range(15):
            a = 2 * math.pi * i / 15 + rng.uniform(-0.1, 0.1)
            for r0, r1, z0, z1 in ((0.98, 1.24, 0.30, 0.04), (0.56, 0.90, 0.80, 0.42)):
                c, s_ = math.cos(a), math.sin(a)
                t = Vector((-s_, c, 0)) * 0.30
                pt, pb = Vector((-0.75 + r0 * c, -0.72 + r0 * s_, z0)), Vector((-0.75 + r1 * c, -0.72 + r1 * s_, z1))
                bh.straw_card(B, pt - t, pt + t, pb - t * 1.1, pb + t * 1.1, Vector((c, s_, 0.6)))
        fx, fy = 0.42, -1.25
        lean = Vector((0.05, 0.42, 1.75))
        top, foot = Vector((fx, fy, 0.42)) + lean, Vector((fx, fy, 0.42))
        C.frustum(B, "wood", foot, top, 0.026, 0.026, n=6)
        B.beam(foot + Vector((-0.14, 0, 0)), foot + Vector((0.14, 0, 0)), 0.04, 0.04, tile="sw1", bevel=0)
        for k in (-0.13, 0, 0.13):
            B.beam(foot + Vector((k, 0, 0)), foot + Vector((k, -0.09, -0.40)), 0.028, 0.028, tile="sw1", bevel=0)
        # the saddle on its rail
        yr, zr = -0.62, 1.12
        for x in (1.28, 2.42):
            B.box("wood", (x, yr, 0.6), (0.12, 0.12, 1.2), orient="long", bevel=0.012)
        B.beam((1.18, yr, zr), (2.52, yr, zr), 0.12, 0.12)
        cx = 1.85
        with K.placed(B, Matrix.Translation((cx, yr, zr + 0.02))):
            # seat: a strip bent over the rail, dished in the middle; flaps hang down both sides
            xs = (-0.34, -0.24, 0.0, 0.22, 0.32)
            rise = (0.30, 0.17, 0.10, 0.15, 0.25)
            ang = [math.radians(v) for v in (-90, -50, 0, 50, 90)]
            rows = [[Vector((x, 0.23 * math.sin(a), 0.02 + (rz - 0.02) * math.cos(a) + 0.02)) for a in ang] for x, rz in zip(xs, rise)]
            fs = []
            for r0, r1 in zip(rows, rows[1:]):
                for i in range(4):
                    fs.append(B.quad([B.bm.verts.new(v) for v in (r0[i], r0[i + 1], r1[i + 1], r1[i])], (0, math.sin((ang[i] + ang[i + 1]) / 2), math.cos((ang[i] + ang[i + 1]) / 2))))
            for r, d in ((rows[0], -1), (rows[-1], 1)):
                fs.append(B.quad([B.bm.verts.new(v) for v in r], (d, 0, 0)))
            B.assign(fs, "leather", ref=0.9)
            for s_ in (-1, 1):
                B.box("leather", (0.0, s_ * 0.245, -0.16), (0.40, 0.04, 0.42), bevel=0.012, ref=0.9)
                B.box("leather", (0.02, s_ * 0.27, -0.40), (0.05, 0.02, 0.40), ref=0.9)
                for a, b in (((-0.07, -0.60), (0.11, -0.60)), ((-0.07, -0.60), (0.02, -0.72)), ((0.11, -0.60), (0.02, -0.72))):
                    pass
                B.box("sw1", (0.02, s_ * 0.27, -0.72), (0.18, 0.09, 0.025))
                for k in (-0.08, 0.12):
                    B.beam((0.02, s_ * 0.27, -0.58), (k if k > 0 else -0.08 + 0.02, s_ * 0.27, -0.72), 0.025, 0.025, tile="sw1", bevel=0)
    # straw trodden out of the doors
    for i in range(14):
        x, y, a = -HW - rng.uniform(0.1, 0.65), rng.uniform(-1.1, 1.1), rng.uniform(0, 3.1)
        d, t = Vector((math.cos(a), math.sin(a), 0)) * 0.26, Vector((-math.sin(a), math.cos(a), 0)) * 0.12
        p = Vector((x, y, 0.045 + 0.001 * i))
        bh.straw_card(B, p - d + t, p + d + t, p - d - t, p + d - t, Vector((0, 0, 1)))


def build():
    B = C.Builder()
    gables(B)
    sides(B)
    inside(B)
    stall_doors(B)
    hatch(B)
    bh.thatch(B)
    ridge(B)
    right_yard(B)
    back_yard(B)
    K.yard(B, "ground", -6.75, 6.8, -4.75, 3.2)
    return B


DK = {k: C.ratio(PAL[k]) for k in ("timber", "stone", "door")}
DK["thatch"] = C.ratio(THATCH)
DK["plaster"] = C.ratio({"dark": K.mix(PAL["plaster"]["base"], PAL["plaster"]["dark"], 0.5), "base": PAL["plaster"]["base"]})


def extra(p, kd, n, rgb):
    r, g, b = rgb
    KD = bh.KIND

    def dark(tile, amount):
        nonlocal r, g, b
        r, g, b = (v * (1 - amount + amount * q) for v, q in zip((r, g, b), DK[tile]))
    within = abs(p.y) < HD - 0.1 and -HW - 0.02 < p.x < HW - 0.1 and p.z < 2.5 and kd in (KD["planks"], KD["wood"], KD["straw"])
    if kd == KD["plaster"]:
        dark("plaster", 0.5 * (1 - bh._sm(0.35, 1.0, p.z)) + 0.35 * bh.vnoise3(p, 0.7))
        dark("plaster", 0.4 * bh._sm(2.2, 2.6, p.z) if abs(p.y) > HD - 0.05 else 0)
    if kd == KD["wood"]:
        dark("timber", 0.30 * bh.vnoise3(p, 0.4))
    if kd == KD["stone"]:
        dark("stone", 0.5 * bh.vnoise3(p, 0.3))
    if kd in (KD["thatch"], 7) and n.z < -0.2:
        dark("thatch", 1.0)
    if kd == 7 and p.z < 0.3:                        # straw trodden out on the ground
        r, g, b = 1.0, 0.96, 0.88
    if within:                                       # daylight fades down the aisle and into the stalls
        k = 0.30 + 0.62 * (1 - bh._sm(-HW, -HW + 7.5, p.x)) if abs(p.y) <= AISLE + 0.02 else 0.42 + 0.45 * bh._sm(-AISLE - 0.4, -HD, p.y)
        k *= 1 - 0.25 * bh._sm(1.2, 2.4, p.z)
        r, g, b = r * k, g * k, b * k
    return tuple(min(1.0, max(0.0, v)) for v in (r, g, b))


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.join(K.STAGED, "stables.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    P = PAL
    arr = C.atlas({
        "plaster": lambda h, w: K.swatch("plaster", h, w, P["plaster"]["base"]),
        "thatch": lambda h, w: K.swatch("thatch", h, w, THATCH["base"]),
        "wood": lambda h, w: K.swatch("timber", h, w, K.mix(P["timber"]["base"], P["timber"]["light"], 0.3)),
        "planks": lambda h, w: K.swatch("timber", h, w, P["timber"]["base"], rot=1),
        "stone": lambda h, w: K.swatch("rock", h, w, K.mix(P["stone"]["base"], P["stone"]["light"], 0.8)),
        "trough": lambda h, w: K.swatch("plaster", h, w, K.mix(P["stone"]["base"], P["stone"]["light"], 0.7)),
        "straw": lambda h, w: K.swatch("thatch", h, w, K.mix(P["straw"]["base"], P["straw"]["light"], 0.7)),
        "door": lambda h, w: K.swatch("timber", h, w, P["door"]["base"], rot=1),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), P["ground"]["base"]),
        "leather": lambda h, w: K.swatch("hide", h, w, P["saddle"]["base"]),
    })
    B = build()
    doors = {"door-l": wagon_door(-1), "door-r": wagon_door(1)}
    K.turn_front(B, *(d for d, _ in doors.values()))
    # weathering is worked out in the frame the model was built in
    back = bh.gable_front().inverted()
    fn = lambda b: C.weather(b, lambda p, kd, n, rgb: extra(back @ p, kd, back @ n, rgb), ground=0.3)
    tris = K.export(B, {k: (d, K.turned(p)) for k, (d, p) in doors.items()}, out, arr, fn, straw=True)
    print("STABLES_TRIANGLES", tris)
    print("STABLES_BYTES", os.path.getsize(out))
    print("STABLES_OUT", out)


if __name__ == "__main__":
    main()
