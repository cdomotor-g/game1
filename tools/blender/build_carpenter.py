"""The Carpenter's shop (building id "carpenter", model id "carpenter-timber"), built to its look sheet and spec:
docs/art/sheets/carpenter.png and carpenter.md.

    blender --background --python tools/blender/build_carpenter.py -- [--out PATH]

One storey of weathered vertical boards on a low stone plinth, 3.4 m across the gables and 4.4 m long, under rust-red clay tile at
38 degrees. NO chimney. Two broad plank doors centred on the front gable, hung open on strap hinges so the bench and tool rack
show inside, and a small loft door above them. A cartwheel leaning by the doors; two sawhorses with a bow saw across them on the
ground in front. Right long side: two shuttered windows, and an open lean-to on posts under its own tiled slope with stacked
seasoning boards inside, over the back half. Back gable: one shuttered window, and curved barrel staves about waist high stood
against the wall.

Slips in the sheet, fixed as the spec says: no side door on the long wall, the lean-to stands out past the right wall (it shows at
the side of both gable views), and the staves are curved barrel staves, waist high.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable
is the front (glTF +z). Centred on the hall: `walls` is [gable width, length] = [3.4, 4.4], the built hall's. The sawhorses,
cartwheel and staves are only in the Blender model, as the brief says.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import build_house as bh  # noqa: E402

bh.rng.seed(109)
rng = bh.rng

bh.W, bh.D = 4.4, 3.4
bh.HW, bh.HD = bh.W / 2, bh.D / 2
W, D, HW, HD = bh.W, bh.D, bh.HW, bh.HD
Z0 = 0.25
ZH = 2.6
PITCH = 0.781                       # 38 degrees
EAVE = 0.4
GABLE = 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TILE_T = 0.1
TILE_V = TILE_T * math.sqrt(1 + PITCH ** 2)
ZR = ZA + TILE_V
XR = HW + GABLE
CROWN = 0.02
OPEN_HALF, OPEN_H = 0.95, 2.1
LEAN_X0, LEAN_X1, LEAN_OUT = 0.15, XR, 1.5

TILES = {
    "planks": (0, 256, 256, 512),
    "wood": (256, 256, 512, 512),
    "tile": (0, 0, 256, 256),
    "stone": (256, 128, 512, 256),
    "ground": (256, 40, 512, 128),
}
PAL = C.palette("carpenter")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: the inside of the shop
    (0.15, 0.15, 0.17),      # 1 iron: hinges, saw blade
    PAL["timber"]["light"],  # 2 pale new wood: the stacked boards, the cartwheel
    (0.40, 0.36, 0.32),      # 3 tool steel, dull
]


# ------------------------------------------------------------------ walls
def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def walls(B):
    n = int(W / 0.26)
    C.plank_wall(B, "planks", (-HW, HD, 0), (HW, HD, 0), n, lambda u: ZH, (0, 1, 0), z0=Z0, crown=CROWN)
    C.plank_wall(B, "planks", (HW, -HD, 0), (-HW, -HD, 0), n, lambda u: ZH, (0, -1, 0), z0=Z0, crown=CROWN)
    C.plank_wall(B, "planks", (HW, -HD, 0), (HW, HD, 0), 13, lambda u: ZH + (HD - abs(-HD + 2 * HD * u)) * PITCH, (1, 0, 0), z0=Z0, crown=CROWN)
    x = -HW
    for y0, y1 in ((-HD, -OPEN_HALF), (OPEN_HALF, HD)):                       # the front gable round the doorway
        C.plank_wall(B, "planks", (x, y0, 0), (x, y1, 0), 3, lambda u, y0=y0, y1=y1: peak_y(y0 + (y1 - y0) * u), (-1, 0, 0), z0=Z0, crown=CROWN)
    C.plank_wall(B, "planks", (x, -OPEN_HALF, 0), (x, OPEN_HALF, 0), 7, lambda u: peak_y(-OPEN_HALF + 2 * OPEN_HALF * u), (-1, 0, 0), z0=OPEN_H, crown=CROWN)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * HW, sy * HD, (Z0 + ZH + 0.06) / 2), (0.18, 0.18, ZH - Z0 + 0.06), bevel=0.015, orient="long", ends=True, ref=1.0)
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD + 0.04), ZH - 0.09), (W + 0.3, 0.08, 0.13), bevel=0.01, orient="long", ends=True, ref=1.0)
    h = Z0 + 0.03                                                                # the low stone plinth
    for sy in (-1, 1):
        B.box("stone", (0, sy * (HD + 0.04), h / 2), (W + 0.25, 0.26, h), bevel=0.025, edges="vtop", ref=(2.4, 0.4), jitter=0.004)
    for sx in (-1, 1):
        B.box("stone", (sx * (HW + 0.04), 0, h / 2), (0.26, D - 0.2, h), bevel=0.025, edges="vtop", ref=(2.0, 0.4), jitter=0.004)
    # the doorway: reveal and the dark shop behind it, with a bench and a tool rack showing inside
    xb = -HW + 1.9
    for sy in (-1, 1):
        B.assign([B.quad([B.bm.verts.new((-HW, sy * OPEN_HALF, Z0)), B.bm.verts.new((xb, sy * OPEN_HALF, Z0)), B.bm.verts.new((xb, sy * OPEN_HALF, OPEN_H)), B.bm.verts.new((-HW, sy * OPEN_HALF, OPEN_H))], (0, -sy, 0))], "sw0")
    B.assign([B.quad([B.bm.verts.new((-HW, -OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, -OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, OPEN_HALF, OPEN_H)), B.bm.verts.new((-HW, OPEN_HALF, OPEN_H))], (0, 0, -1))], "sw0")
    B.assign([B.quad([B.bm.verts.new((xb, -OPEN_HALF, Z0)), B.bm.verts.new((xb, OPEN_HALF, Z0)), B.bm.verts.new((xb, OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, -OPEN_HALF, OPEN_H))], (-1, 0, 0))], "sw0")
    B.assign([B.quad([B.bm.verts.new((-HW, -OPEN_HALF, Z0 + 0.02)), B.bm.verts.new((xb, -OPEN_HALF, Z0 + 0.02)), B.bm.verts.new((xb, OPEN_HALF, Z0 + 0.02)), B.bm.verts.new((-HW, OPEN_HALF, Z0 + 0.02))], (0, 0, 1))], "wood")
    B.box("wood", (xb - 0.35, 0.0, Z0 + 0.8), (0.5, 1.5, 0.07), bevel=0.01, orient="long", ref=0.8)         # the bench
    for dy in (-0.65, 0.65):
        B.box("wood", (xb - 0.35, dy, Z0 + 0.4), (0.4, 0.07, 0.8), ref=0.6)
    B.box("wood", (xb - 0.04, 0.0, Z0 + 1.55), (0.05, 1.6, 0.4), ref=0.6)                                    # the tool rack on the back wall
    for i in range(7):
        y = -0.65 + i * 0.22
        B.box("sw3", (xb - 0.1, y, Z0 + 1.62), (0.03, 0.04, 0.3 + 0.08 * (i % 3)), rotm=Matrix.Rotation(0.1 * ((i % 3) - 1), 3, "X"))
    B.box("wood", (xb - 0.2, 0.55, Z0 + 0.9), (0.2, 0.12, 0.2), ref=0.5)                                      # a vice and a plane on the bench
    B.box("sw3", (xb - 0.3, -0.4, Z0 + 0.87), (0.3, 0.06, 0.06))


def front_gable_details(B):
    """The two plank doors swung open on strap hinges, and the little loft door above them."""
    x = -HW - CROWN - 0.03
    for sy in (-1, 1):
        alpha = math.radians(112)
        H = Vector((-HW - 0.06, sy * (OPEN_HALF + 0.02), 0.0))
        d = Vector((-math.sin(alpha), -sy * math.cos(alpha), 0.0))
        n = Vector((-d.y, d.x, 0.0))
        if n.x > 0:
            n = -n
        rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
        L, h = OPEN_HALF + 0.05, OPEN_H - 0.05
        k = 4
        for i in range(k):
            u = (i + 0.5) * L / k
            B.box("wood", H + d * u + Vector((0, 0, Z0 + h / 2)), (L / k - 0.012, 0.055, h), rotm=rot, bevel=0.008, orient="long", ref=1.0)
        for z in (0.3, h - 0.3):
            B.box("wood", H + d * (L / 2) + n * 0.05 + Vector((0, 0, Z0 + z)), (L, 0.04, 0.13), rotm=rot, bevel=0.008, orient="long", ref=1.0)
        B.beam(H + d * 0.08 + n * 0.05 + Vector((0, 0, Z0 + 0.35)), H + d * (L - 0.08) + n * 0.05 + Vector((0, 0, Z0 + h - 0.35)), 0.04, 0.11, bevel=0.008)
        for z in (0.45, h - 0.4):                                              # strap hinges from the hinge side
            B.box("sw1", H + d * (L * 0.35) + n * 0.075 + Vector((0, 0, Z0 + z)), (L * 0.7, 0.015, 0.07), rotm=rot)
        B.box("sw1", H + d * (L - 0.1) + n * 0.075 + Vector((0, 0, Z0 + 1.0)), (0.05, 0.03, 0.14), rotm=rot)
    B.box("wood", (x + 0.01, 0, Z0 + OPEN_H + 0.1), (0.13, 2 * OPEN_HALF + 0.5, 0.18), bevel=0.01, orient="long", ends=True, ref=1.0)
    for sy in (-1, 1):
        B.box("wood", (x + 0.01, sy * (OPEN_HALF + 0.12), Z0 + 1.1), (0.13, 0.15, 2.2), bevel=0.01, orient="long", ends=True, ref=1.0)
    zc = 3.2                                                                   # the loft door
    B.box("sw0", (-HW - 0.005, 0, zc), (0.04, 0.8, 0.85))
    for i in range(2):
        B.box("wood", (x, (i - 0.5) * 0.38, zc), (0.055, 0.37, 0.82), bevel=0.008, orient="long", ref=1.0)
    for sy in (-1, 1):
        B.box("sw1", (x - 0.04, sy * 0.18, zc + 0.22 * sy * 0 + 0.2), (0.02, 0.35, 0.05))
        B.box("wood", (x + 0.01, sy * 0.46, zc), (0.11, 0.1, 1.0), bevel=0.008, orient="long", ends=True)
    B.box("wood", (x + 0.01, 0, zc + 0.48), (0.11, 1.0, 0.1), bevel=0.008, orient="long", ends=True)


def windows(B):
    bh.window(B, -1.55, -1, 1.5)             # right (-y): two shuttered windows in the front half
    bh.window(B, -0.2, -1, 1.5)
    before = set(B.bm.faces)                 # the back gable: one shuttered window, built on the +y wall and carried round
    bh.window(B, 0.0, 1, 1.55)
    moved = {v for f in B.bm.faces if f not in before for v in f.verts}
    bmesh.ops.transform(B.bm, matrix=bh.window_to_back_gable(), verts=list(moved))


# ------------------------------------------------------------------ roof and lean-to
def roof(B):
    C.slab_slope(B, "tile", 1, -XR, XR, ROOF_HW, ZE, PITCH, TILE_T, 3.0, under="planks")
    C.slab_slope(B, "tile", -1, -XR, LEAN_X0, ROOF_HW, ZE, PITCH, TILE_T, 3.0, under="planks")                 # the right slope: its own eave edge in front...
    C.slab_slope(B, "tile", -1, LEAN_X0, XR, ROOF_HW, ZE, PITCH, TILE_T, 3.0, under="planks", edge=False)      # ...and carried on over the lean-to behind
    n = int(2 * XR / 0.3)
    for i in range(n):
        xa, xb = -XR + 2 * XR * i / n, -XR + 2 * XR * (i + 1) / n
        r = 0.13 if i % 2 else 0.125
        C.frustum(B, "tile", (xa, 0, ZR + 0.04), (xb + 0.01, 0, ZR + 0.04), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):
        x = sx * (XR + 0.01)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.07), ZE - 0.1 - 0.07 * PITCH), (x, 0.0, ZR + 0.06), 0.06, 0.15, bevel=0.008)


def tile_quad(B, p00, p10, p11, p01, n, ref=3.0):
    f = B.quad([B.bm.verts.new(p00), B.bm.verts.new(p10), B.bm.verts.new(p11), B.bm.verts.new(p01)], n)
    u0, v0, u1, v1 = bh.tile_uv_rect("tile")
    e1, e2 = (p10 - p00), (p01 - p00)
    fw, fh = min(1.0, e1.length / ref), min(1.0, e2.length / ref)
    ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
    for l in f.loops:
        q = l.vert.co - p00
        l[B.uv].uv = (u0 + (ou + min(fw, max(0, q.dot(e1.normalized()) / ref))) * (u1 - u0), v0 + (ov + min(fh, max(0, q.dot(e2.normalized()) / ref))) * (v1 - v0))
    f[B.kind] = bh.KIND["tile"]


def lean_to(B):
    """An open lean-to on posts over the back half of the right-hand side, under its own tiled slope, with stacked seasoning boards."""
    x0, x1 = LEAN_X0, LEAN_X1
    y_out = -(HD + LEAN_OUT)
    z_hi, z_lo = 2.2, 1.55
    th = 0.09
    n = Vector((0, -(z_hi - z_lo), (-HD - y_out))).normalized()
    nu = 2
    for i in range(nu):
        xa, xb = x0 + (x1 - x0) * i / nu, x0 + (x1 - x0) * (i + 1) / nu
        tile_quad(B, Vector((xa, y_out - 0.15, z_lo + 0.0)), Vector((xb, y_out - 0.15, z_lo)), Vector((xb, -HD - 0.05, z_hi)), Vector((xa, -HD - 0.05, z_hi)), n)
    top_edge = [Vector((x0, y_out - 0.15, z_lo)), Vector((x1, y_out - 0.15, z_lo)), Vector((x1, y_out - 0.15, z_lo - th)), Vector((x0, y_out - 0.15, z_lo - th))]
    B.assign([B.quad([B.bm.verts.new(v) for v in top_edge], (0, -1, 0))], "tile", ref=2.0)
    under = [Vector((x0, y_out - 0.15, z_lo - th)), Vector((x1, y_out - 0.15, z_lo - th)), Vector((x1, -HD - 0.05, z_hi - th)), Vector((x0, -HD - 0.05, z_hi - th))]
    B.assign([B.quad([B.bm.verts.new(v) for v in under], -n)], "planks", ref=2.0)
    for sx, xx in ((-1, x0), (1, x1)):
        end = [Vector((xx, y_out - 0.15, z_lo)), Vector((xx, -HD - 0.05, z_hi)), Vector((xx, -HD - 0.05, z_hi - th)), Vector((xx, y_out - 0.15, z_lo - th))]
        B.assign([B.quad([B.bm.verts.new(v) for v in end], (sx, 0, 0))], "tile", ref=2.0)
    yp = y_out - 0.02
    for x in (x0 + 0.1, (x0 + x1) / 2, x1 - 0.12):                                      # posts, and a plate across their tops
        B.box("wood", (x, yp, (z_lo - th - 0.1) / 2), (0.13, 0.13, z_lo - th - 0.1), bevel=0.012, orient="long", ends=True)
        B.box("wood", (x, yp, 0.04), (0.22, 0.22, 0.08), bevel=0.015, ref=0.5)
    B.box("wood", ((x0 + x1) / 2, yp, z_lo - th - 0.07), (x1 - x0 + 0.08, 0.15, 0.13), bevel=0.012, orient="long", ends=True)
    for x, s in ((x0 + 0.1, 1), (x1 - 0.12, -1)):
        B.beam((x, yp, z_lo - 0.6), (x, yp + 0.5, z_lo - th - 0.08), 0.07, 0.09, bevel=0.008)
    # the stack of seasoning boards, laid in layers with stickers between, against the wall
    xs0, xs1 = x0 + 0.25, x1 - 0.35
    for layer in range(8):
        z = 0.1 + layer * 0.13
        for k in range(4):
            y = -HD - 0.15 - k * 0.27
            B.box("sw2", ((xs0 + xs1) / 2 + rng.uniform(-0.04, 0.04), y, z), (xs1 - xs0 + rng.uniform(-0.06, 0.06), 0.25, 0.05), ref=0.6)
        for xs in (xs0 + 0.15, (xs0 + xs1) / 2, xs1 - 0.15):
            B.box("wood", (xs, -HD - 0.15 - 0.4, z + 0.075), (0.05, 1.1, 0.04), ref=0.3)


def yard(B):
    """The cartwheel leaning by the doors, two sawhorses with a bow saw across them, barrel staves by the back gable."""
    # cartwheel, leaning on the front gable to the right of the doors (looking at them): rim, hub and eight spokes
    cx, cy, cz, R = -HW - 0.45, -2.15, 0.62, 0.62
    before = set(B.bm.faces)
    seg = 14
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        am = (a0 + a1) / 2
        B.box("sw2", (0, math.cos(am) * R, math.sin(am) * R), (0.07, 2 * R * math.sin(math.pi / seg) + 0.01, 0.07), rotm=Matrix.Rotation(am + math.pi / 2, 3, "X"), ref=0.5)
    C.frustum(B, "sw2", (-0.06, 0, 0), (0.06, 0, 0), 0.1, 0.1, n=8)
    for i in range(8):
        a = 2 * math.pi * i / 8
        B.box("sw2", (0, math.cos(a) * R / 2, math.sin(a) * R / 2), (0.04, R, 0.04), rotm=Matrix.Rotation(a + math.pi / 2, 3, "X"), ref=0.3)
    moved = {v for f in B.bm.faces if f not in before for v in f.verts}
    M = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(math.radians(14), 4, "Y") @ Matrix.Rotation(math.radians(-8), 4, "X")
    bmesh.ops.transform(B.bm, matrix=M, verts=list(moved))
    # two sawhorses, side by side on the ground in front, and a bow saw lying across them
    for sy in (-0.1, 0.65):
        x = -HW - 1.25
        B.box("wood", (x, sy, 0.7), (0.85, 0.1, 0.1), bevel=0.01, orient="long", ends=True, ref=0.5)
        for dx in (-1, 1):
            for dy in (-1, 1):
                B.beam((x + dx * 0.3, sy + dy * 0.02, 0.68), (x + dx * 0.4, sy + dy * 0.2, 0.0), 0.07, 0.07, bevel=0.0)
    sx_, sy_ = -HW - 1.25, 0.28
    B.box("sw3", (sx_, sy_, 0.78), (0.03, 0.72, 0.1))                                      # the blade
    for dy in (-1, 1):
        B.box("wood", (sx_, sy_ + dy * 0.37, 0.86), (0.04, 0.05, 0.3), bevel=0.006)
    B.box("wood", (sx_, sy_, 0.99), (0.04, 0.82, 0.05), bevel=0.006)
    B.box("sw1", (sx_, sy_ + 0.0, 0.92), (0.01, 0.72, 0.01))
    # barrel staves by the back gable: slim curved boards leaning on the wall, waist high
    for i in range(9):
        y = -0.1 - 0.09 * i + rng.uniform(-0.02, 0.02)
        x = HW + 0.12 + rng.uniform(0, 0.05)
        top = Vector((x - 0.02 - 0.015 * i / 9, y + rng.uniform(-0.02, 0.02), 1.05 + rng.uniform(-0.05, 0.05)))
        mid = Vector((x + 0.035, y, 0.55))
        foot = Vector((x + 0.1, y + rng.uniform(-0.01, 0.01), 0.02))
        B.beam(foot, mid, 0.022, 0.075, bevel=0.0)
        B.beam(mid, top, 0.022, 0.075, bevel=0.0)


def ground(B):
    x0, x1, y0, y1 = -HW - 3.0, HW + 2.2, -HD - 2.8, HD + 2.2
    step = 1.9
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    u0, v0, u1, v1 = bh.tile_uv_rect("ground")
    ref = 2.4
    for i in range(nx):
        for j in range(ny):
            xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            ya, yb = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny

            def at(x, y):
                edge = x in (x0, x1) or y in (y0, y1)
                k = rng.uniform(0.0, 0.6) if edge else 0.0
                return Vector((x - math.copysign(k, x - (x0 + x1) / 2) * (x in (x0, x1)), y - math.copysign(k, y - (y0 + y1) / 2) * (y in (y0, y1)), 0.015))
            f = B.quad([B.bm.verts.new(at(xa, ya)), B.bm.verts.new(at(xb, ya)), B.bm.verts.new(at(xb, yb)), B.bm.verts.new(at(xa, yb))], (0, 0, 1))
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, (yb - ya) / ref * 2)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + min(fw, (l.vert.co.x - xa) / ref)) * (u1 - u0), v0 + (ov + min(fh, (l.vert.co.y - ya) / ref * 2)) * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]
    for _ in range(26):
        tx, ty = rng.uniform(x0 + 0.5, x1 - 0.5), rng.uniform(y0 + 0.5, y1 - 0.5)
        if abs(tx) < HW + 0.3 and abs(ty) < HD + 0.3:
            continue
        for k in range(5):
            a = rng.uniform(0, 2 * math.pi)
            lean = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.05, 0.16)
            base = Vector((tx + rng.uniform(-0.05, 0.05), ty + rng.uniform(-0.05, 0.05), 0.012))
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.018
            f = B.quad([B.bm.verts.new(base - side), B.bm.verts.new(base + side), B.bm.verts.new(base + lean + Vector((0, 0, rng.uniform(0.18, 0.34))))], lean + Vector((0, 0, 0.5)))
            for l in f.loops:
                l[B.uv].uv = (u0 + rng.random() * 0.3 * (u1 - u0), v0 + rng.random() * 0.3 * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]


def build():
    B = C.Builder()
    ground(B)
    walls(B)
    front_gable_details(B)
    windows(B)
    roof(B)
    lean_to(B)
    yard(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("timber", "tile", "stone")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["planks"]:
        wd = (1 - bh._sm(0.4, 1.4, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["timber"], 0.9 * wd + 0.5 * (1 - bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z * 0.6)), 0.5)))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.25 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.2, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.6) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.35 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.5 * m))
        rgb = to_dark(rgb, DK["tile"], 0.4 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["stone"]:
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.35) * (1 - bh._sm(0.05, 0.4, p.z))
        rgb = to_dark(rgb, DK["stone"], 0.7 * m + 0.25 * bh.vnoise3(p, 0.3))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "carpenter-timber.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "planks": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"], rot=1),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn)
    print("CARPENTER_TRIANGLES", tris)
    print("CARPENTER_BYTES", os.path.getsize(out))
    print("CARPENTER_OUT", out)


if __name__ == "__main__":
    main()
