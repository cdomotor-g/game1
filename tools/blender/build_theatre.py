"""The Theatre: an eight-sided ring of two galleries round an open yard, thatched, with a taller stage house at the back, a
porch with a laughing and a weeping mask, and a flag on the roof (docs/art/sheets/theatre.md).

    blender --background --python tools/blender/build_theatre.py -- [--out PATH]

Built with the porch on -X and turned at the end (round_kit.turn_front), so the right side is -Y here. Metres, on Z = 0, with the
middle of the ring on the origin. The doors (`door-l`, `door-r`) and the flag (`flag`) are nodes of their own, on their hinges
and on the pole. The ring is 13 m across: on its three-hex tile the game draws it at about 0.7 of that, as it does the cathedral.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C          # noqa: E402
import build_house as bh    # noqa: E402
import round_kit as K       # noqa: E402

bh.rng.seed(1530)
rng = bh.rng

T8 = math.tan(math.pi / 8)
A, AI = 6.5, 4.0                     # the ring: half its width across the flats, outside and inside
S, SI = A * T8, AI * T8              # half a side's length, outside and inside
BASE, FLOOR, EAVES = 0.62, 2.55, 4.30     # the brick base, the upper gallery's floor, the walls' top
HX0, HX1, HY = 2.9, 6.62, 2.5        # the stage house: its open front, its back wall, half its width
HE, HP = 6.75, 0.80                  # its eaves and the slope of its roof
STAGE = 1.45                         # the stage floor
PX, PY, PE, PP = 8.05, 1.32, 2.98, 0.92   # the porch: its front, half its width, its eaves, its slope
SIDES = (45, 90, 135, 180, 225, 270, 315)     # every side but the back one, where the stage house stands

TILES = {
    "plaster": (0, 256, 256, 512), "thatch": (256, 256, 512, 512), "wood": (0, 128, 128, 256), "planks": (128, 128, 256, 256),
    "brick": (256, 128, 384, 256), "ground": (384, 128, 512, 256), "door": (0, 0, 128, 128), "scene": (128, 0, 192, 128),
    "wicker": (192, 0, 256, 64), "cloth": (192, 64, 256, 128), "straw": (256, 48, 384, 128), "step": (384, 48, 512, 128),
}
PAL = C.palette("theatre")
THATCH = K.mix_pal(C.palette("stables")["thatch"], PAL["thatch"], 0.45)
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark
    (0.16, 0.16, 0.17),      # 1 iron
    (0.15, 0.18, 0.19),      # 2 window glass
    (0.88, 0.70, 0.42),      # 3 the laughing mask, pale gold
    (0.62, 0.42, 0.26),      # 4 the weeping mask, brown
    PAL["flag"]["base"],     # 5 flag
    (0.24, 0.29, 0.38),      # 6 a blue costume
]


def side(deg):
    """The frame of one side of the ring: x along it, -y outwards, the origin in the middle of the yard."""
    return K.facing((0, 0, 0), deg)


def window(B, x, z, y=-A, w=0.92, h=0.92, straps=2):
    with K.placed(B, Matrix.Translation((x, y, z))):
        K.plain_shutters(B, w, h, straps=straps)


def ring_side(B, deg):
    front, stair = deg == 180, deg == 315
    with K.placed(B, side(deg)):
        # ---- outside: brick, plaster, oak
        gap = 1.0 if front else 0
        for x0, x1 in (((-S, -gap), (gap, S)) if front else ((-S, S),)):
            e0, e1 = x0 - (0.05 if x0 == -S else 0), x1 + (0.05 if x1 == S else 0)
            K.flat_wall(B, "brick", (e0, -A - 0.10, 0), (e1, -A - 0.10, 0), 0, BASE, (0, -1, 0), ref=1.6, step=1)
            f = B.quad([B.bm.verts.new(p) for p in ((e0, -A - 0.10, BASE), (e1, -A - 0.10, BASE), (x1, -A, BASE), (x0, -A, BASE))], (0, 0, 1))
            B.assign([f], "brick", ref=1.6)
        for x0, x1 in ((-S, 0), (0, S)):
            for z0, z1 in ((BASE, FLOOR), (FLOOR, EAVES)):
                if front and z0 == BASE:
                    x0, x1 = (min(x0, -1.0), min(x1, -1.0)) if x1 <= 0 else (max(x0, 1.0), max(x1, 1.0))
                f = B.quad([B.bm.verts.new((x, -A, z)) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], (0, -1, 0))
                B.assign([f], "plaster", ref=2.8)
        for s in (-1, 1):
            K.plate(B, "wood", *sorted((s * S * 1.0, s * (S - 0.17))), BASE - 0.02, EAVES, y=-A, d=0.09)
            if front:
                K.plate(B, "wood", *sorted((s * 1.0, s * 1.2)), BASE - 0.02, EAVES, y=-A, d=0.08)
        if not front:
            K.plate(B, "wood", -0.09, 0.09, BASE, EAVES, y=-A, d=0.08)
        for z0, z1 in ((BASE, BASE + 0.13), (FLOOR - 0.12, FLOOR + 0.12), (EAVES - 0.16, EAVES)):
            for x0, x1 in (((-S, -1.0), (1.0, S)) if front and z0 < 1 else ((-S, S),)):
                K.plate(B, "wood", x0, x1, z0, z1, y=-A, d=0.115)
        for x in (-1.36, 1.36):
            if front:
                x *= 1.42
            if not stair:
                window(B, x, 1.18, w=0.80 if front else 0.92)
            if deg == 180 and x < 0:
                with K.placed(B, Matrix.Translation((x, -A - 0.02, 2.94))):
                    K.paned_window(B, 0.80, 0.92, stone=None, cols=3, rows=3)
            elif not (stair and x > 0):
                window(B, x, 2.94, w=0.80 if front else 0.92)
        # ---- the galleries, open to the yard
        for z, up in ((FLOOR, 1), (FLOOR - 0.16, -1), (0.12, 1), (EAVES, -1)):
            f = B.quad([B.bm.verts.new(p) for p in ((-S * 0.97, -A * 0.97, z), (S * 0.97, -A * 0.97, z), (SI, -AI, z), (-SI, -AI, z))], (0, 0, up))
            B.assign([f], "planks", ref=2.0)
        w = 6.36 / A
        for z0, z1 in ((0.1, FLOOR - 0.16), (FLOOR, EAVES)):
            f = B.quad([B.bm.verts.new((x, -6.36, z)) for x, z in ((-S * w, z0), (S * w, z0), (S * w, z1), (-S * w, z1))], (0, 1, 0))
            B.assign([f], "planks", ref=2.8)
        for z0 in (0.0, FLOOR - 0.16):                      # the boarded fronts and their top rails, on the yard side
            h = 0.92 if z0 == 0 else 1.0
            fr = [B.bm.verts.new((x, -AI, z)) for x, z in ((-SI, z0), (SI, z0), (SI, z0 + h), (-SI, z0 + h))]
            bk = [B.bm.verts.new((x, -AI - 0.08, z)) for x, z in ((-SI, z0), (SI, z0), (SI, z0 + h), (-SI, z0 + h))]
            B.assign([B.quad(fr, (0, 1, 0)), B.quad(bk, (0, -1, 0))], "planks", ref=3.3)
            B.box("wood", (0, -AI, z0 + h), (2 * SI, 0.17, 0.10), orient="long")
        for x in (-SI, -SI / 3, SI / 3):
            B.box("wood", (x, -AI, EAVES / 2), (0.15, 0.15, EAVES), orient="long")
        B.box("wood", (0, -AI, EAVES - 0.10), (2 * SI + 0.1, 0.18, 0.2), orient="long")
        # ---- the thatch: a slope outwards, a slope into the yard, and the roll between them
        eo, ei, top, zo, zi, zt = A + 0.36, AI - 0.30, 5.28, 4.12, 4.30, 5.02

        def slope(a0, z0, wide):
            def P(t, u):
                a, z = a0 + (top - a0) * t, z0 + (zt - z0) * t
                half = a * T8 + wide
                return Vector((-half + 2 * half * u, -a, z))
            return P
        for a0, z0, wide, kk in ((eo, zo, 0.07, 3), (ei, zi, 0.0, 2)):
            out = -1 if a0 > top else 1
            d_up = Vector((0, (top - a0) * -1, zt - z0)).normalized()
            n_out = Vector((0, out * (zt - z0), abs(top - a0))).normalized()
            C.thatch_slab(B, slope(a0, z0, wide), n_out, d_up, kk, 4, T=0.22, step=0.02)
        half = top * T8 + 0.03
        K.thatch_ridge(B, (-half, -top, zt + 0.12), (half, -top, zt + 0.12), r=0.27, lumps=3)


def ring(B):
    for deg in SIDES:
        old = set(B.bm.faces)
        ring_side(B, deg)
        if deg in (45, 315):                                # these two sides stop at the stage house's walls
            s = 1 if deg == 45 else -1
            K.clip_out(B, set(B.bm.faces) - old, [((0, s * (HY - 0.02), 0), (0, 1, 0))], lambda c: abs(c.y) < HY - 0.02)
    # the open yard
    K.round_wall(B, "ground", (0, 0), [(AI / math.cos(math.pi / 8), 0.055), (2.2, 0.06), (0.0, 0.06)], n=8, ref=2.4, smooth=False, rot=math.pi / 8)


def stage_house(B):
    rise = HY * HP
    # ---- back wall, seen from outside
    with K.placed(B, K.facing((HX1, 0, 0), 0)):
        dw, dh = 0.92, 2.50
        for x0, x1 in ((-HY - 0.05, -dw - 0.12), (dw + 0.12, HY + 0.05)):
            K.flat_wall(B, "brick", (x0, -0.10, 0), (x1, -0.10, 0), 0, BASE, (0, -1, 0), ref=1.6, step=1)
            f = B.quad([B.bm.verts.new(p) for p in ((x0, -0.10, BASE), (x1, -0.10, BASE), (x1, 0, BASE), (x0, 0, BASE))], (0, 0, 1))
            B.assign([f], "brick", ref=1.6)
        for p in ([(-HY, 0), (0, 0), (0, 3.4), (-HY, 3.4)], [(0, 0), (HY, 0), (HY, 3.4), (0, 3.4)], [(-HY, 3.4), (0, 3.4), (0, HE), (-HY, HE)], [(0, 3.4), (HY, 3.4), (HY, HE), (0, HE)],
                  [(-HY, HE), (HY, HE), (0, HE + rise)]):
            f = B.quad([B.bm.verts.new((x, 0, z)) for x, z in p], (0, -1, 0))
            B.assign([f], "plaster", ref=3.4)
        for s in (-1, 1):
            K.plate(B, "wood", *sorted((s * HY, s * (HY - 0.22))), BASE, HE, d=0.10)
            K.plate(B, "wood", *sorted((s * 1.12, s * 1.30)), FLOOR + 1.75, HE, d=0.08)
            B.beam((s * (HY - 0.15), -0.03, 4.75), (s * 1.3, -0.03, HE - 0.2), 0.12, 0.16, bevel=0)
            B.beam((s * 1.9, -0.03, HE + 0.1), (s * 0.12, -0.03, HE + 1.35), 0.10, 0.14, bevel=0)
            B.beam((s * (HY + 0.32), -0.10, HE - 0.32 * HP - 0.10), (0, -0.10, HE + rise - 0.10), 0.16, 0.24, bevel=0)
            K.plate(B, "wood", *sorted((s * dw, s * (dw + 0.18))), 0, dh + 0.16, d=0.15)
        K.plate(B, "wood", -0.09, 0.09, HE, HE + rise - 0.1, d=0.08)
        for z0, z1 in ((HE - 0.14, HE + 0.12), (FLOOR + 1.65, FLOOR + 1.90), (BASE, BASE + 0.13)):
            for x0, x1 in (((-HY, -dw - 0.18), (dw + 0.18, HY)) if z0 < 1 else ((-HY, HY),)):
                K.plate(B, "wood", x0, x1, z0, z1, d=0.115)
        K.plate(B, "wood", -dw - 0.30, dw + 0.30, dh, dh + 0.20, d=0.17)
        # the wide loading door: two plank leaves with long straps
        for s in (-1, 1):
            n = 4
            for i in range(n):
                a, b = s * (0.012 + dw * i / n), s * (dw * (i + 1) / n - 0.008)
                K.plate(B, "planks", *sorted((a, b)), 0.06, dh, d=0.07 + 0.008 * (i % 2), ref=2.6, orient="long_v")
            for z in (0.5, 1.95):
                K.plate(B, "sw1", *sorted((s * 0.14, s * dw)), z - 0.035, z + 0.035, y=-0.08, d=0.025)
        K.plate(B, "sw0", -dw, dw, 0.03, dh, d=0.03)
        with K.placed(B, Matrix.Translation((0, 0, 3.02))):
            K.plain_shutters(B, 1.0, 0.92)
        B.box("step", (0, -0.24, 0.05), (2 * dw + 0.3, 0.5, 0.10), ref=1.8)
    # ---- the two side walls, over the ring's roof
    for s in (-1, 1):
        with K.placed(B, K.facing((0, s * HY, 0), s * 90)):
            x0, x1 = (HX0, HX1) if s < 0 else (-HX1, -HX0)
            for z0, z1 in ((0, 3.4), (3.4, HE)):
                f = B.quad([B.bm.verts.new((x, 0, z)) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], (0, -1, 0))
                B.assign([f], "plaster", ref=3.8)
            for x in (x0 + 0.11, (x0 + x1) / 2, x1 - 0.11):
                K.plate(B, "wood", x - 0.11, x + 0.11, 0, HE, d=0.10)
            K.plate(B, "wood", x0, x1, HE - 0.2, HE, d=0.115)
            K.plate(B, "wood", x0, x1, 5.25, 5.42, d=0.09)
            m = (x0 + x1) / 2
            for a, b in ((x0 + 0.2, m - 0.12), (x1 - 0.2, m + 0.12)):
                B.beam((a, -0.03, 5.45), (b, -0.03, HE - 0.2), 0.10, 0.14, bevel=0)
    # ---- inside: boards all round, the stage, its posts
    top = HE
    for p, want in ((((HX1 - 0.12, -HY + 0.1), (HX1 - 0.12, HY - 0.1)), (-1, 0, 0)), (((HX0 + 0.1, -HY + 0.1), (HX1 - 0.12, -HY + 0.1)), (0, 1, 0)), (((HX0 + 0.1, HY - 0.1), (HX1 - 0.12, HY - 0.1)), (0, -1, 0))):
        a, b = p
        for i in range(2):
            pa, pb = Vector(a).lerp(Vector(b), i / 2), Vector(a).lerp(Vector(b), (i + 1) / 2)
            for z0, z1 in ((STAGE, 3.3), (3.3, 5.0), (5.0, top)):
                f = B.quad([B.bm.verts.new((q.x, q.y, z)) for q, z in ((pa, z0), (pb, z0), (pb, z1), (pa, z1))], want)
                B.assign([f], "planks", ref=2.6)
    f = B.quad([B.bm.verts.new((HX1 - 0.12, y, z)) for y, z in ((-HY + 0.1, HE), (HY - 0.1, HE), (0, HE + rise - 0.1))], (-1, 0, 0))
    B.assign([f], "planks", ref=4.6)
    for z in (3.35, 5.05):
        B.box("wood", (HX1 - 0.16, 0, z), (0.10, 2 * HY - 0.2, 0.2), orient="long")
    x0 = 1.55                                       # the stage reaches out into the yard
    n = 12
    for i in range(n):
        y = -HY + 0.02 + (2 * HY - 0.04) * (i + 0.5) / n
        B.box("wood", ((x0 + HX1 - 0.1) / 2, y, STAGE - 0.04), (HX1 - 0.1 - x0, (2 * HY - 0.04) / n - 0.012, 0.08), orient="long", ref=1.0)
    B.box("sw0", ((x0 + HX1) / 2, 0, STAGE - 0.09), (HX1 - x0 - 0.2, 2 * HY - 0.1, 0.05))
    B.box("wood", (x0 + 0.03, 0, STAGE - 0.12), (0.14, 2 * HY, 0.24), orient="long")
    for y in (-HY + 0.12, -HY / 3, HY / 3, HY - 0.12):
        B.box("wood", (x0 + 0.10, y, (STAGE - 0.2) / 2), (0.18, 0.18, STAGE - 0.2), orient="long")
    for i in range(4):
        ya, yb = -HY + 2 * HY * i / 4, -HY + 2 * HY * (i + 1) / 4
        f = B.quad([B.bm.verts.new((x0 + 0.75, y, z)) for y, z in ((ya, 0.05), (yb, 0.05), (yb, STAGE - 0.1), (ya, STAGE - 0.1))], (-1, 0, 0))
        B.assign([f], "planks", ref=1.8)
    # the open front: two great posts, a tie, a king post and the bargeboards
    for s in (-1, 1):
        B.box("wood", (HX0 + 0.06, s * (HY - 0.13), HE / 2), (0.30, 0.30, HE), orient="long", bevel=0.02)
        B.beam((HX0, s * (HY - 0.25), HE - 1.05), (HX0, s * (HY - 1.15), HE - 0.12), 0.16, 0.16, bevel=0)
        B.beam((HX0 - 0.32, s * (HY + 0.32), HE - 0.32 * HP - 0.10), (HX0 - 0.32, 0, HE + rise - 0.10), 0.12, 0.22, bevel=0)
    B.beam((HX0, -HY, HE), (HX0, HY, HE), 0.24, 0.26, bevel=0.02)
    B.beam((HX0, 0, HE), (HX0, 0, HE + rise - 0.1), 0.14, 0.16, bevel=0)
    for x in (4.1, 5.4):
        B.beam((x, -HY + 0.1, HE), (x, HY - 0.1, HE), 0.16, 0.18, bevel=0)
    # ---- its roof
    x0, x1 = HX0 - 0.42, HX1 + 0.42
    hw = HY + 0.42
    ze = HE - 0.42 * HP
    for s in (-1, 1):
        P = lambda t, u, s=s: Vector((x0 + (x1 - x0) * u, s * hw * (1 - t), ze + hw * HP * t))
        n_out, d_up = Vector((0, s * HP, 1)).normalized(), Vector((0, -s, HP)).normalized()
        C.thatch_slab(B, P, n_out, d_up, 4, 6, T=0.22, step=0.022)
        f = B.quad([B.bm.verts.new(P(t, u)) for t, u in ((0, 0), (0, 1), (1, 1), (1, 0))], -n_out)
        B.assign([f], "planks", ref=4.8)
        verge(B, P, n_out, d_up, 7)
    K.thatch_ridge(B, (x0 - 0.03, 0, ze + hw * HP + 0.18), (x1 + 0.03, 0, ze + hw * HP + 0.18), r=0.28, lumps=6)


def verge(B, P, n_out, d_up, n, t0=0.24):
    """The closed ends of a thatched slope, with ragged straw along them."""
    for u, sx in ((0, -1), (1, 1)):
        side_ = (P(0, 1) - P(0, 0)).normalized() * sx
        e = [B.bm.verts.new(v) for v in (P(0, u), P(1, u), P(1, u) + n_out * (t0 + 0.08), P(0, u) + n_out * t0)]
        B.assign([B.quad(e, side_)], "thatch", ref=2.0)
        for i in range(n):
            a = P(i / n, u) + n_out * (t0 + 0.02)
            b = P(min(1.0, (i + 1.3) / n), u) + n_out * (t0 + 0.04)
            h = rng.uniform(0.12, 0.24)
            bh.straw_card(B, a - side_ * 0.03, b - side_ * 0.03, a + side_ * h - n_out * 0.05, b + side_ * h * rng.uniform(0.7, 1.2) - n_out * 0.05, n_out)


def mask(B, laugh):
    """A carved face about 0.62 m tall, facing -Y, standing on the origin's height at its middle."""
    face = "sw3" if laugh else "sw4"
    C.sphere(B, face, (0, 0.02, 0.02), (0.235, 0.15, 0.31), seg=12, rings=8, smooth=True)
    for s in (-1, 1):
        # eyes: laughing ones turn up like arches, weeping ones slope down at the outside
        if laugh:
            ps = [Vector((s * 0.10 + 0.062 * math.cos(a), -0.135, 0.075 + 0.045 * math.sin(a))) for a in (0, math.pi / 3, 2 * math.pi / 3, math.pi)]
        else:
            ps = [Vector((s * 0.045, -0.142, 0.115)), Vector((s * 0.10, -0.135, 0.085)), Vector((s * 0.165, -0.112, 0.035))]
        for a, b in zip(ps, ps[1:]):
            B.beam(a, b, 0.05, 0.042, tile="sw0", bevel=0)
        z0, z1 = (0.215, 0.165) if laugh else (0.215, 0.105)
        B.beam((s * 0.04, -0.135, z0), (s * 0.17, -0.105, z1), 0.06, 0.035, tile=face, bevel=0)
        if not laugh:                                                   # a tear
            C.sphere(B, "sw2", (s * 0.135, -0.125, -0.045), (0.02, 0.02, 0.04), seg=5, rings=4)
    C.prism(B, face, [(-0.035, -0.045), (0.035, -0.045), (0.0, 0.11)], -0.20, -0.10)
    # the mouth: a wide open crescent, up for the one, down for the other
    n = 6
    w, up = 0.135, (1 if laugh else -1)
    zc = -0.125 if laugh else -0.185
    lip = [(w * math.cos(math.pi * i / n), zc - up * 0.105 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    f = B.quad([B.bm.verts.new((x, -0.158 + 0.25 * x * x * 4, z)) for x, z in lip], (0, -1, 0))
    B.assign([f], "sw0")
    ps = [Vector((x, -0.15 + x * x, z)) for x, z in lip] + [Vector((lip[0][0], -0.15 + lip[0][0] ** 2, lip[0][1]))]
    for a, b in zip(ps, ps[1:]):
        B.beam(a, b, 0.05, 0.028, tile=face, bevel=0)


def porch(B):
    F = side(180)
    with K.placed(B, F):
        dw, dh = 0.96, 2.72
        B.box("step", (0, -(A + PX) / 2 - 0.08, 0.07), (2 * PY + 0.25, PX - A + 0.36, 0.14), bevel=0.02, ref=1.8)
        for s in (-1, 1):
            for y in (-PX + 0.12, -A - 0.12):
                B.box("wood", (s * (PY - 0.11), y, PE / 2 + 0.05), (0.24, 0.24, PE - 0.1), orient="long", bevel=0.018)
            B.box("step", (s * (PY - 0.11), -PX + 0.12, 0.12), (0.36, 0.36, 0.24), bevel=0.02, ref=1.8)
            # open sides with a low balustrade
            for z in (0.36, 0.98):
                B.box("wood", (s * (PY - 0.11), -(A + PX) / 2, z), (0.10, PX - A, 0.10), orient="long")
            for i in range(5):
                B.box("wood", (s * (PY - 0.11), -A - 0.32 - (PX - A - 0.64) * i / 4, 0.67), (0.06, 0.06, 0.56), orient="long")
            B.beam((s * (PY - 0.11), -A, PE - 0.05), (s * (PY - 0.11), -PX - 0.05, PE - 0.05), 0.20, 0.20, bevel=0)
            K.plate(B, "wood", *sorted((s * dw, s * (dw + 0.16))), 0.14, dh + 0.14, y=-PX + 0.12, d=0.10)
            B.beam((s * (PY + 0.28), -PX - 0.14, PE - 0.28 * PP - 0.02), (0, -PX - 0.14, PE + PY * PP - 0.02), 0.10, 0.20, bevel=0)
        B.box("wood", (0, -PX + 0.08, dh + 0.24), (2 * PY + 0.1, 0.28, 0.26), orient="long", bevel=0.02)
        # the gable over the doors, boarded dark so the masks stand out
        C.prism(B, "planks", [(-PY, PE + 0.02), (PY, PE + 0.02), (0, PE + PY * PP)], -PX + 0.06, -PX + 0.18, ref=2.8)
        for x, laugh in ((-0.30, True), (0.30, False)):
            with K.placed(B, Matrix.Translation((x, -PX - 0.10, PE + 0.45)) @ Matrix.Rotation(-0.10 if laugh else 0.10, 4, "Y") @ Matrix.Scale(1.12, 4)):
                mask(B, laugh)
        # its thatch
        y0, y1, hw = -PX - 0.36, -A + 0.25, PY + 0.38
        ze = PE - 0.38 * PP
        for s in (-1, 1):
            P = lambda t, u, s=s: Vector((s * hw * (1 - t), y1 + (y0 - y1) * u, ze + hw * PP * t))
            n_out, d_up = Vector((s * PP, 0, 1)).normalized(), Vector((-s, 0, PP)).normalized()
            C.thatch_slab(B, P, n_out, d_up, 3, 3, T=0.18, step=0.02)
            f = B.quad([B.bm.verts.new(P(t, u)) for t, u in ((0, 0), (0, 1), (1, 1), (1, 0))], -n_out)
            B.assign([f], "planks", ref=2.6)
            verge(B, P, n_out, d_up, 4, t0=0.19)
        K.thatch_ridge(B, (0, y0 - 0.03, ze + hw * PP + 0.14), (0, y1, ze + hw * PP + 0.14), r=0.21, lumps=3)


def doors():
    """The red double doors of the porch, shut: each a node on its own hinge."""
    out = {}
    w, h = 0.95, 2.56
    for name, s in (("door-l", -1), ("door-r", 1)):
        D = C.Builder()
        M = side(180) @ Matrix.Translation((s * w, -PX + 0.08, 0.15))
        with K.placed(D, M):
            K.leaf(D, w - 0.01, h, "door", side=s, ledges=(0.14, 0.84), ref=1.4)
            D.box("sw1", (-s * (w - 0.17), -0.05, h * 0.47), (0.05, 0.05, 0.34))
        out[name] = (D, tuple(M.translation))
    return out


def flag():
    """The flagpole stands on the front of the stage house's roof; the flag is the node, turning on the pole."""
    D = C.Builder()
    x, z = HX0 + 0.10, 10.74
    L, H, n = 1.35, 0.78, 6
    top, bot = [], []
    for i in range(n + 1):
        t = i / n
        y = 0.13 * math.sin(t * 5.2) * (0.35 + t)
        top.append(Vector((x + 0.04 + L * t, y, z - 0.10 * t)))
        bot.append(Vector((x + 0.04 + L * t, y + 0.03 * t, z - H + 0.18 * t)))
    tail = (top[-1] + bot[-1]) / 2 - Vector((0.34, 0, 0))
    for off, want in ((0.0, 1), (-0.012, -1)):
        for i in range(n - 1):
            D.assign([D.quad([D.bm.verts.new(v + Vector((0, off, 0))) for v in (bot[i], bot[i + 1], top[i + 1], top[i])], (0, want, 0))], "sw5")
        for q in ((bot[n - 1], bot[n], tail), (bot[n - 1], tail, top[n - 1]), (tail, top[n], top[n - 1])):
            D.assign([D.quad([D.bm.verts.new(v + Vector((0, off, 0))) for v in q], (0, want, 0))], "sw5")
    return D, (x, 0, z)


def pole(B):
    x = HX0 + 0.10
    C.frustum(B, "wood", (x, 0, HE + HY * HP - 0.2), (x, 0, 10.86), 0.055, 0.04, n=8, ref=1.0)
    C.sphere(B, "sw1", (x, 0, 10.92), (0.085, 0.085, 0.085), seg=8, rings=6)


def stair(B):
    """The narrow outside stair up to the upper gallery, on the side next to the stage house (right, at the back)."""
    with K.placed(B, side(315)):
        n = 11
        x0, x1 = -2.45, 0.70
        yo, yi = -A - 0.94, -A - 0.13
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            z = FLOOR * (i + 1) / (n + 1)
            B.box("wood", (x, (yo + yi) / 2, z - 0.03), ((x1 - x0) / n + 0.06, yi - yo - 0.06, 0.06), orient="long")
        for y in (yo, yi):
            B.beam((x0 - 0.12, y, 0.10), (x1 + 0.05, y, FLOOR - 0.10), 0.08, 0.24, bevel=0)
        B.box("wood", ((x1 + 1.74) / 2, (yo + yi) / 2, FLOOR - 0.05), (1.74 - x1, yi - yo + 0.08, 0.10), orient="long")
        for x in (x1 + 0.08, 1.66):
            B.box("wood", (x, yo, (FLOOR + 0.95) / 2), (0.12, 0.12, FLOOR + 0.95), orient="long")
        B.box("wood", (x0 - 0.05, yo, 0.55), (0.12, 0.12, 1.1), orient="long")
        B.beam((x0 - 0.05, yo, 1.06), (x1 + 0.08, yo, FLOOR + 0.9), 0.08, 0.09, bevel=0)
        B.beam((x1 + 0.08, yo, FLOOR + 0.9), (1.72, yo, FLOOR + 0.9), 0.08, 0.09, bevel=0)
        # its door, under the eaves
        with K.placed(B, Matrix.Translation((1.12, -A, FLOOR + 0.02))):
            for i in range(4):
                K.plate(B, "planks", -0.36 + 0.18 * i, -0.36 + 0.18 * (i + 1) - 0.01, 0, 1.55, d=0.09, ref=1.8, orient="long_v")
            for s in (-1, 1):
                K.plate(B, "wood", *sorted((s * 0.36, s * 0.48)), 0, 1.66, d=0.13)
            for z in (0.3, 1.25):
                K.plate(B, "sw1", -0.34, 0.2, z, z + 0.05, y=-0.09, d=0.02)


def props(B):
    # ---- behind the stage house: two painted scenery boards, a costume over one, a basket of costumes
    with K.placed(B, K.facing((HX1, 0, 0), 0)):
        for x, w, h, tilt in ((-1.86, 1.0, 1.62, 0.16), (1.72, 0.86, 1.34, 0.18)):
            with K.placed(B, Matrix.Translation((x, -0.42, 0.04)) @ Matrix.Rotation(-tilt, 4, "X")):
                K.plate(B, "wood", -w / 2, w / 2, 0, h, d=0.05)
                v = [B.bm.verts.new(p) for p in ((-w / 2 + 0.06, -0.056, 0.06), (w / 2 - 0.06, -0.056, 0.06), (w / 2 - 0.06, -0.056, h - 0.06), (-w / 2 + 0.06, -0.056, h - 0.06))]
                f = B.quad(v, (0, -1, 0))
                u0, v0, u1, v1 = bh.tile_uv_rect("scene")
                at = dict(zip(v, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))))
                for l in f.loops:
                    l[B.uv].uv = at[l.vert]
                f[B.kind] = bh.KIND["scene"]
                f = B.quad([B.bm.verts.new(p) for p in ((-w / 2, 0.0, 0), (w / 2, 0.0, 0), (w / 2, 0.0, h), (-w / 2, 0.0, h))], (0, 1, 0))
                B.assign([f], "planks", ref=2.0)
                if x < 0:                           # a blue costume hung over the corner
                    C.prism(B, "sw6", [(0.12, 1.30), (0.42, 1.30), (0.54, 0.36), (0.02, 0.30)], -0.16, -0.06)
                    C.sphere(B, "sw6", (0.27, -0.09, 1.28), (0.17, 0.08, 0.10), seg=8, rings=5)
        c = (2.06, -1.00)
        K.round_wall(B, "wicker", c, [(0.27, 0.03), (0.36, 0.50), (0.385, 0.55), (0.36, 0.58), (0.33, 0.52)], n=12, ref=0.8, smooth=False)
        C.sphere(B, "cloth", (c[0] - 0.08, c[1], 0.50), (0.23, 0.24, 0.17), seg=8, rings=6, ref=0.7)
        C.sphere(B, "sw5", (c[0] + 0.15, c[1] - 0.06, 0.52), (0.16, 0.18, 0.13), seg=8, rings=6)
        C.prism(B, "cloth", [(c[0] - 0.30, 0.56), (c[0] - 0.02, 0.56), (c[0] - 0.06, 0.22), (c[0] - 0.24, 0.26)], c[1] - 0.42, c[1] - 0.36, ref=0.7)
    # the trodden ground
    pts = [B.bm.verts.new((r * math.cos(a), r * math.sin(a), 0.03)) for a, r in ((2 * math.pi * i / 40, (7.45 + 1.05 * max(0.0, math.cos((i - 20) * math.pi / 14) if abs(i - 20) < 7 else 0.0)) * rng.uniform(0.99, 1.01)) for i in range(40))]
    faces = [B.quad(pts, (0, 0, 1))]
    old = set(B.bm.faces) - set(faces)
    planes = [((v, 0, 0), (1, 0, 0)) for v in range(-6, 8, 3)] + [((0, v, 0), (0, 1, 0)) for v in range(-6, 8, 3)]
    K.clip_out(B, faces, planes, lambda c: math.hypot(c.x, c.y) < 2.9)
    B.assign([f for f in B.bm.faces if f not in old], "ground", ref=3.05)


def build():
    B = C.Builder()
    ring(B)
    stage_house(B)
    porch(B)
    pole(B)
    stair(B)
    props(B)
    return B


DK = {k: C.ratio(PAL[k]) for k in ("timber", "brick")}
DK["thatch"] = C.ratio(THATCH)
DK["plaster"] = C.ratio({"dark": K.mix(PAL["plaster"]["base"], PAL["plaster"]["dark"], 0.5), "base": PAL["plaster"]["base"]})


def extra(p, kd, n, rgb):
    r, g, b = rgb
    KD = bh.KIND

    def dark(tile, amount):
        nonlocal r, g, b
        r, g, b = (v * (1 - amount + amount * q) for v, q in zip((r, g, b), DK[tile]))
    a = max(p.x * math.cos(math.radians(d)) + p.y * math.sin(math.radians(d)) for d in range(0, 360, 45))
    if kd == KD["plaster"]:
        dark("plaster", 0.45 * (1 - bh._sm(0.6, 1.2, p.z)) + 0.35 * bh.vnoise3(p, 0.7))
    if kd == KD["wood"]:
        dark("timber", 0.35 * bh.vnoise3(p, 0.4))
    if kd == KD["brick"]:
        dark("brick", 0.35 * bh.vnoise3(p, 0.5))
    if kd in (KD["thatch"], 7) and n.z < -0.2:
        dark("thatch", 1.0)
    k = 1.0
    house = p.x > HX0 + 0.05 and abs(p.y) < HY - 0.05 and p.x < HX1 - 0.05
    if house and kd in (KD["planks"], KD["wood"]):                       # the stage's back is in shade
        k = 0.86 - 0.34 * bh._sm(HX0, HX1, p.x)
        if p.z > HE:
            k *= 0.75
    elif not house and AI + 0.03 < a < A - 0.05 and p.z < 4.4 and kd in (KD["planks"], KD["wood"]) and p.x > -A:
        k = 0.42 if a > 5.5 else 0.66                                    # and so are the galleries
    elif p.x > 1.6 and abs(p.y) < HY and p.z < STAGE - 0.05 and kd == KD["planks"]:
        k = 0.45
    return tuple(min(1.0, max(0.0, v * k)) for v in (r, g, b))


def tex_scene(h, w):
    """A painted scenery board: an evening sky, hills, a tree and a castle, in flat strokes."""
    y, x = np.mgrid[0:h, 0:w]
    y, x = y / h, x / w
    a = np.zeros((h, w, 3))
    t = np.clip((y - 0.35) / 0.65, 0, 1)[..., None]
    a[:] = np.array((0.93, 0.76, 0.50)) * (1 - t) + np.array((0.42, 0.60, 0.66)) * t
    for base, amp, f, ph, col in ((0.50, 0.06, 5, 0.4, (0.46, 0.56, 0.52)), (0.38, 0.07, 7, 2.0, (0.42, 0.52, 0.30)), (0.22, 0.05, 9, 4.0, (0.34, 0.42, 0.22))):
        a[y < base + amp * np.sin(x * f + ph)] = col
    sun = (x - 0.72) ** 2 + ((y - 0.78) * 1.6) ** 2 < 0.010
    a[sun] = (0.98, 0.90, 0.62)
    for x0, x1, z1 in ((0.16, 0.24, 0.70), (0.24, 0.40, 0.60), (0.40, 0.48, 0.74)):       # the castle
        a[(x > x0) & (x < x1) & (y > 0.40) & (y < z1)] = (0.72, 0.62, 0.48)
    a[(x > 0.30) & (x < 0.345) & (y > 0.40) & (y < 0.50)] = (0.30, 0.22, 0.16)
    a[(abs(x - 0.76) < 0.02) & (y > 0.18) & (y < 0.42)] = (0.36, 0.25, 0.16)
    for cx, cy, r in ((0.76, 0.50, 0.12), (0.68, 0.45, 0.08), (0.85, 0.46, 0.08)):
        a[(x - cx) ** 2 + ((y - cy) * 1.7) ** 2 < r * r] = (0.28, 0.42, 0.22)
    grain = K.swatch("canvas", h, w, (0.5, 0.5, 0.5))
    return np.clip(a * (0.55 + 0.9 * grain), 0, 1)


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.join(K.STAGED, "theatre.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    P = PAL
    arr = C.atlas({
        "plaster": lambda h, w: K.swatch("plaster", h, w, K.mix(P["plaster"]["base"], P["plaster"]["light"], 0.6)),
        "thatch": lambda h, w: K.swatch("thatch", h, w, THATCH["base"]),
        "wood": lambda h, w: K.swatch("timber", h, w, K.mix(P["timber"]["base"], P["timber"]["light"], 0.2)),
        "planks": lambda h, w: C.tint(C.tex_planks(h, w) * (0.5 + 0.5 * K.swatch("timber", h, w, (0.5, 0.5, 0.5), rot=1) / 0.5), K.mix(P["timber"]["base"], P["timber"]["dark"], 0.2)),
        "brick": lambda h, w: C.tex_brick(h, w, K.mix_pal(P["brick"], C.palette("stables")["door"], 0.35), 16, 48),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), P["ground"]["base"]),
        "door": lambda h, w: K.swatch("timber", h, w, P["door"]["base"], rot=1),
        "scene": tex_scene,
        "wicker": lambda h, w: C.tint(C.tex_wicker(h, w), P["basket"]["base"]),
        "cloth": lambda h, w: K.swatch("canvas", h, w, (0.80, 0.66, 0.44)),
        "straw": lambda h, w: K.swatch("thatch", h, w, THATCH["light"]),
        "step": lambda h, w: K.swatch("rock", h, w, (0.56, 0.52, 0.46)),
    })
    B = build()
    parts = doors()
    parts["flag"] = flag()
    K.turn_front(B, *(d for d, _ in parts.values()))
    back = bh.gable_front().inverted()
    fn = lambda b: C.weather(b, lambda p, kd, n, rgb: extra(back @ p, kd, back @ n, rgb), ground=0.3)
    tris = K.export(B, {k: (d, K.turned(p)) for k, (d, p) in parts.items()}, out, arr, fn, straw=True)
    print("THEATRE_TRIANGLES", tris)
    print("THEATRE_BYTES", os.path.getsize(out))
    print("THEATRE_OUT", out)


if __name__ == "__main__":
    main()
