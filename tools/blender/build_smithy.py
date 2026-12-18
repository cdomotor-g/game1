"""The Smithy (building id "blacksmith", model id "smithy-stone"), built to its look sheet and spec:
docs/art/sheets/blacksmith.png and blacksmith.md.

    blender --background --python tools/blender/build_smithy.py -- [--out PATH]

A one-storey rubble-stone smithy with dressed quoins, 4.0 m across the gables and 5.8 m long, under ONE grey slate gable roof
at 37.5 degrees with one straight ridge, the same height end to end. Wide double plank doors centred on the front gable,
standing open on the forge glowing inside (ember colours painted in the atlas, not a light), horseshoes nailed to them, a small
iron anvil on a wooden block just outside. Two shuttered windows on the right long side, one on the left. A broad stone chimney
breast built against the back gable from the ground up, narrowing to a capped stack above the ridge, heavily sooted
(`smoke_point` on its cap). A low paling fence round a yard on the right with a heap of scrap iron and a plank quench trough.

Slips in the sheet, fixed as the spec says: the long view's stack on the ridge is the top of the breast on the back gable (the
roof is not touched by it), the roof is not broken into a second slope, the yard is on the right and the anvil is small and low.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door
gable is the front (glTF +z). Centred on the hall: `walls` is [gable width, length] = [4.0, 5.8], the built hall's.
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

bh.rng.seed(89)
rng = bh.rng

bh.W, bh.D = 5.8, 4.0
bh.HW, bh.HD = bh.W / 2, bh.D / 2
W, D, HW, HD = bh.W, bh.D, bh.HW, bh.HD
ZH = 2.7
PITCH = 0.767                      # 37.5 degrees
EAVE = 0.4
GABLE = 0.25
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
SLATE_T = 0.14
ZR = ZA + SLATE_T * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
OPEN_HALF, OPEN_H = 0.95, 2.3       # the doorway

TILES = {
    "stone": (0, 256, 256, 512),
    "slate": (256, 256, 512, 512),
    "quoin": (0, 128, 128, 256),
    "wood": (256, 128, 512, 256),
    "ground": (0, 0, 256, 128),
}
PAL = C.palette("blacksmith")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: the dark inside the doorway
    PAL["iron"]["base"],     # 1 iron
    PAL["iron"]["dark"],     # 2 iron, dark: scrap, soot-black
    (0.90, 0.36, 0.07),      # 3 ember, glowing orange (no palette entry: judged by eye from the sheet)
    (1.00, 0.78, 0.30),      # 4 ember, hot yellow core
    (0.13, 0.17, 0.18),      # 5 quench water, dark
    PAL["iron"]["light"],    # 6 iron, worn bright
    (0.40, 0.16, 0.06),      # 7 ember light spilled on the floor, dull
]
SLATE_ROWS = 11
SLATE_REF = 2.42


# ------------------------------------------------------------------ walls
def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "stone", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0, ZH, (0, sy, 0), ref=2.2, du=1.15, dv=1.1)
    # the back gable, whole
    C.panel_wall(B, "stone", (HW, -HD, 0), (HW, HD, 0), 0, ZH + 0.001, (1, 0, 0), ref=2.2, du=1.15, dv=1.1)
    C.panel_wall(B, "stone", (HW, -HD, 0), (HW, HD, 0), ZH, 0, (1, 0, 0), ref=2.2, du=HD / 2, top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    # the front gable, round the doorway: a piece each side, and a piece over it
    x = -HW
    for y0, y1 in ((-HD, -OPEN_HALF), (OPEN_HALF, HD)):
        C.panel_wall(B, "stone", (x, y0, 0), (x, y1, 0), 0, ZH + 0.001, (-1, 0, 0), ref=2.2, du=0.9, dv=1.1)
        C.panel_wall(B, "stone", (x, y0, 0), (x, y1, 0), ZH, 0, (-1, 0, 0), ref=2.2, du=0.9, top_fn=lambda u, y0=y0, y1=y1: peak_y(y0 + (y1 - y0) * u))
    C.panel_wall(B, "stone", (x, -OPEN_HALF, 0), (x, OPEN_HALF, 0), OPEN_H, ZH + 0.001, (-1, 0, 0), ref=2.2, du=0.95, dv=0.7)
    C.panel_wall(B, "stone", (x, -OPEN_HALF, 0), (x, OPEN_HALF, 0), ZH, 0, (-1, 0, 0), ref=2.2, du=0.95, top_fn=lambda u: peak_y(-OPEN_HALF + 2 * OPEN_HALF * u))
    # the doorway's reveal, and the dark room behind it with the forge glowing at the back
    depth = 2.0
    xb = -HW + depth
    for sy in (-1, 1):
        B.assign([B.quad([B.bm.verts.new((-HW, sy * OPEN_HALF, 0)), B.bm.verts.new((xb, sy * OPEN_HALF, 0)), B.bm.verts.new((xb, sy * OPEN_HALF, OPEN_H)), B.bm.verts.new((-HW, sy * OPEN_HALF, OPEN_H))], (0, -sy, 0))], "sw0")
    B.assign([B.quad([B.bm.verts.new((-HW, -OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, -OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, OPEN_HALF, OPEN_H)), B.bm.verts.new((-HW, OPEN_HALF, OPEN_H))], (0, 0, -1))], "sw0")
    B.assign([B.quad([B.bm.verts.new((-HW, -OPEN_HALF, 0.02)), B.bm.verts.new((xb, -OPEN_HALF, 0.02)), B.bm.verts.new((xb, OPEN_HALF, 0.02)), B.bm.verts.new((-HW, OPEN_HALF, 0.02))], (0, 0, 1))], "sw0")
    B.assign([B.quad([B.bm.verts.new((xb, -OPEN_HALF, 0)), B.bm.verts.new((xb, OPEN_HALF, 0)), B.bm.verts.new((xb, OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, -OPEN_HALF, OPEN_H))], (-1, 0, 0))], "sw0")
    # the forge: a hood, a hearth and the glow, painted ember colours
    B.box("sw2", (xb - 0.12, 0.0, 1.9), (0.22, 1.1, 0.5))
    B.assign([B.quad([B.bm.verts.new((xb - 0.001, -0.5, 0.62)), B.bm.verts.new((xb - 0.001, 0.5, 0.62)), B.bm.verts.new((xb - 0.001, 0.5, 1.25)), B.bm.verts.new((xb - 0.001, -0.5, 1.25))], (-1, 0, 0))], "sw3")
    B.assign([B.quad([B.bm.verts.new((xb - 0.002, -0.28, 0.7)), B.bm.verts.new((xb - 0.002, 0.28, 0.7)), B.bm.verts.new((xb - 0.002, 0.28, 1.05)), B.bm.verts.new((xb - 0.002, -0.28, 1.05))], (-1, 0, 0))], "sw4")
    B.box("quoin", (xb - 0.3, 0, 0.3), (0.6, 1.3, 0.6), bevel=0.02, ref=0.8)                                   # the hearth
    B.assign([B.quad([B.bm.verts.new((-HW + 0.1, -0.9, 0.025)), B.bm.verts.new((xb - 0.55, -0.55, 0.025)), B.bm.verts.new((xb - 0.55, 0.55, 0.025)), B.bm.verts.new((-HW + 0.1, 0.9, 0.025))], (0, 0, 1))], "sw7")   # the floor lit by it
    B.box("sw0", (-HW + 1.2, 0.5, 0.4), (0.5, 0.3, 0.8))                                                      # a bench, dark against the glow
    # the quoins, dressed stone laid long and short at every corner and up each side of the doorway
    for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        for i in range(int(ZH / 0.42)):
            long_x = i % 2 == 0
            z = 0.21 + i * 0.42
            a, b = (0.5, 0.32) if long_x else (0.32, 0.5)
            B.box("quoin", (sx * (HW - a / 2 + 0.03), sy * (HD - b / 2 + 0.03), z), (a, b, 0.38), bevel=0.02, edges="all", ref=(0.8, 0.8), jitter=0.006)
    for sy in (-1, 1):
        for i in range(int(OPEN_H / 0.42) + 1):
            long_ = i % 2 == 0
            B.box("quoin", (-HW - 0.02, sy * (OPEN_HALF + (0.24 if long_ else 0.17)), 0.21 + i * 0.42), (0.18, 0.48 if long_ else 0.34, 0.38), bevel=0.02, edges="all", ref=(0.8, 0.8), jitter=0.005)
    B.box("wood", (-HW - 0.08, 0, OPEN_H + 0.1), (0.2, 2 * OPEN_HALF + 0.9, 0.22), bevel=0.015, orient="long", ends=True, ref=1.0)    # the lintel
    B.box("wood", (-HW - 0.02, 0, ZH + 0.18), (0.14, 2 * OPEN_HALF + 0.4, 0.14), bevel=0.012, orient="long", ends=True, ref=1.0)


# ------------------------------------------------------------------ doors, horseshoes, anvil
def doors(B):
    """Two wide plank doors standing open, each swung 135 degrees on its hinge: planks, rails, a Z brace and strap hinges."""
    alpha = math.radians(135)
    for sy in (-1, 1):
        H = Vector((-HW - 0.05, sy * (OPEN_HALF + 0.02), 0.0))
        d = Vector((-math.sin(alpha), -sy * math.cos(alpha), 0.0))
        n = Vector((-d.y, d.x, 0.0))
        if n.x > 0:
            n = -n
        rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
        L, h = OPEN_HALF + 0.05, OPEN_H - 0.08
        k = 4
        for i in range(k):
            u = (i + 0.5) * L / k
            B.box("wood", H + d * u + Vector((0, 0, 0.05 + h / 2)), (L / k - 0.012, 0.06, h), rotm=rot, bevel=0.008, orient="long", ref=1.0)
        for z in (0.35, h - 0.3):
            B.box("wood", H + d * (L / 2) + n * 0.05 + Vector((0, 0, z)), (L, 0.04, 0.14), rotm=rot, bevel=0.008, orient="long", ref=1.0)
        a, b = H + d * 0.08 + n * 0.05 + Vector((0, 0, 0.4)), H + d * (L - 0.08) + n * 0.05 + Vector((0, 0, h - 0.4))
        B.beam(a, b, 0.04, 0.12, bevel=0.008)
        for z in (0.5, h - 0.45):
            B.box("sw1", H + d * (L * 0.38) + n * 0.075 + Vector((0, 0, z)), (L * 0.78, 0.015, 0.07), rotm=rot)
        B.box("sw1", H + d * 0.02 + Vector((0, 0, 1.0)), (0.06, 0.07, 0.1))
        for u, z in ((0.62, 1.15), (0.78, 1.35)):                              # horseshoes nailed to the door
            p = H + d * (L * u) + n * 0.065 + Vector((0, 0, z))
            for du, dz, sx, sz in ((-0.07, 0.0, 0.03, 0.17), (0.07, 0.0, 0.03, 0.17), (0.0, -0.085, 0.18, 0.03)):
                B.box("sw6", p + d * du + Vector((0, 0, dz)), (sx, 0.03, sz), rotm=rot)
    # more horseshoes on the wall beside the doorway
    for sy, z in ((-1, 1.55), (1, 1.9)):
        for dy, dz, w_, h_ in ((-0.07, 0.0, 0.03, 0.17), (0.07, 0.0, 0.03, 0.17), (0.0, -0.085, 0.18, 0.03)):
            B.box("sw6", (-HW - 0.045, sy * 1.5 + dy, z + dz), (0.03, w_, h_))


def anvil(B):
    """A small iron anvil on a wooden block just outside the doors, low and to one side."""
    cx, cy = -HW - 1.5, 0.55
    B.box("wood", (cx, cy, 0.25), (0.5, 0.5, 0.5), bevel=0.03, orient="long", ends=True, ref=0.8)
    B.box("sw2", (cx, cy, 0.56), (0.3, 0.2, 0.12), bevel=0.01)
    B.box("sw2", (cx, cy, 0.66), (0.2, 0.14, 0.12), bevel=0.01)
    B.box("sw1", (cx, cy, 0.77), (0.22, 0.58, 0.11), bevel=0.012, ref=0.5)
    C.frustum(B, "sw1", (cx, cy - 0.29, 0.77), (cx, cy - 0.5, 0.74), 0.07, 0.025, n=6)
    B.box("sw6", (cx, cy + 0.32, 0.77), (0.14, 0.1, 0.08), bevel=0.01)


def windows(B):
    bh.window(B, -1.3, -1, 1.55)          # right (-y): two shuttered windows
    bh.window(B, 1.4, -1, 1.55)
    bh.window(B, -0.5, 1, 1.55)           # left (+y): one


# ------------------------------------------------------------------ roof
def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, -XR, XR, ROOF_HW, ZE, PITCH, SLATE_T, SLATE_REF, row=1.0 / SLATE_ROWS)
    C.frustum(B, "slate", (-XR, 0, ZR + 0.03), (XR, 0, ZR + 0.03), 0.13, 0.13, n=8, ref=(2.4, 0.6), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):                                                     # bargeboards up each gable edge
        x = sx * (XR + 0.01)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.07), ZE - 0.1 - 0.07 * PITCH), (x, 0.0, ZR + 0.05), 0.06, 0.15, bevel=0.008)
        B.box("wood", (x, 0, ZR + 0.1), (0.1, 0.1, 0.15), bevel=0.01, ref=0.5)


# ------------------------------------------------------------------ the chimney breast
CH_TOP = ZR + 1.15
SMOKE = None


def chimney(B):
    """A broad stone breast built against the back gable from the ground, shouldering in under the eaves to a stack that stands
    clear of the roof's end and above the ridge, with a cap."""
    global SMOKE
    x0, x1 = HW - 0.05, HW + 0.95
    prof = [(-1.05, 0.0), (1.05, 0.0), (1.05, ZH - 0.4), (0.48, ZH + 0.55), (0.48, CH_TOP), (-0.48, CH_TOP), (-0.48, ZH + 0.55), (-1.05, ZH - 0.4)]
    C.prism_yz(B, "stone", prof, x0, x1, ref=(2.0, 2.0))
    for sy in (-1, 1):                                                     # a dressed quoin up each edge of the breast
        for i in range(int((ZH - 0.4) / 0.42)):
            B.box("quoin", (x1 - 0.12 + 0.03, sy * 1.0, 0.21 + i * 0.42), (0.3 if i % 2 else 0.2, 0.16, 0.38), bevel=0.015, ref=0.6, jitter=0.004)
    B.box("stone", ((x0 + x1) / 2, 0, CH_TOP + 0.05), (1.14, 1.12, 0.12), bevel=0.025, ref=0.8)
    C.frustum(B, "stone", ((x0 + x1) / 2, 0, CH_TOP + 0.11), ((x0 + x1) / 2, 0, CH_TOP + 0.38), 0.3, 0.26, n=8, smooth=True)
    B.box("sw0", ((x0 + x1) / 2, 0, CH_TOP + 0.4), (0.34, 0.34, 0.02))
    SMOKE = Vector(((x0 + x1) / 2, 0.0, CH_TOP + 0.5))


# ------------------------------------------------------------------ the yard
YARD_X0, YARD_X1, YARD_Y = -1.9, 3.2, -(HD + 3.3)


def fence(B, p0, p1):
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    d = (p1 - p0).normalized()
    rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
    n = max(2, int(L / 1.6))
    for i in range(n + 1):
        p = p0.lerp(p1, i / n)
        B.box("wood", (p.x, p.y, 0.6), (0.12, 0.12, 1.2), bevel=0.012, orient="long", ends=True, ref=1.0)
    for z in (0.38, 0.82):
        c = (p0 + p1) / 2
        B.box("wood", (c.x, c.y, z), (L, 0.05, 0.08), rotm=rot, bevel=0.008, orient="long", ends=True, ref=1.0)
    k = int(L / 0.19)
    for i in range(k):
        p = p0.lerp(p1, (i + 0.5) / k)
        h = 1.0 + rng.uniform(-0.03, 0.03)
        B.box("wood", (p.x, p.y, 0.1 + h / 2 - 0.1), (0.09, 0.03, h), rotm=rot, bevel=0.004, orient="long", ref=0.6)
        B.box("wood", (p.x, p.y, h + 0.015), (0.07, 0.03, 0.05), rotm=rot, ref=0.3)          # the pale's pointed top, blunted


def yard(B):
    pts = [(YARD_X0, -HD), (YARD_X0, YARD_Y), (YARD_X1, YARD_Y), (YARD_X1, -HD)]
    for a, b in zip(pts, pts[1:]):
        fence(B, a, b)
    # a heap of scrap iron: bars, rings and horseshoes thrown on a pile
    cx, cy = 0.0, -(HD + 1.9)
    for _ in range(34):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.0, 0.6)
        p = Vector((cx + math.cos(a) * r, cy + math.sin(a) * r, 0.05 + (0.45 - r * 0.6) * rng.uniform(0.3, 1.0)))
        dd = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.4, 0.4))).normalized()
        L = rng.uniform(0.3, 0.7)
        B.beam(p - dd * L / 2, p + dd * L / 2, 0.04, 0.05, tile="sw2" if rng.random() < 0.7 else "sw1", bevel=0.0)
    for _ in range(5):
        a = rng.uniform(0, 2 * math.pi)
        C.frustum(B, "sw2", (cx + math.cos(a) * 0.45, cy + math.sin(a) * 0.45, 0.12), (cx + math.cos(a) * 0.45, cy + math.sin(a) * 0.45, 0.17), 0.14, 0.14, n=8, caps=(True, True))
    # the plank quench trough, full of dark water
    qx, qy = 2.2, -(HD + 2.2)
    B.box("wood", (qx, qy, 0.42), (1.5, 0.7, 0.07), ref=1.0)
    for sy in (-1, 1):
        B.box("wood", (qx, qy + sy * 0.33, 0.62), (1.5, 0.06, 0.4), bevel=0.006, orient="long", ref=1.0)
    for sx in (-1, 1):
        B.box("wood", (qx + sx * 0.72, qy, 0.62), (0.06, 0.7, 0.4), bevel=0.006, ref=1.0)
        B.box("wood", (qx + sx * 0.55, qy, 0.2), (0.12, 0.6, 0.4), bevel=0.01, ref=0.8)
    B.assign([B.quad([B.bm.verts.new((qx - 0.7, qy - 0.32, 0.74)), B.bm.verts.new((qx + 0.7, qy - 0.32, 0.74)), B.bm.verts.new((qx + 0.7, qy + 0.32, 0.74)), B.bm.verts.new((qx - 0.7, qy + 0.32, 0.74))], (0, 0, 1))], "sw5")


def ground(B):
    x0, x1, y0, y1 = -HW - 3.2, HW + 3.0, -HD - 5.0, HD + 2.4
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
    for _ in range(30):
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
    doors(B)
    anvil(B)
    windows(B)
    roof(B)
    chimney(B)
    yard(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("stone", "slate", "timber")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def soot(p):
    """How sooted a point is: heavy on the breast and stack, running down its face and over the end of the roof and gable."""
    if p.x < HW - 1.2:
        return 0.0
    s = 0.0
    if p.x > HW - 0.1:
        streak = bh.vnoise3(Vector((p.x * 3, p.y * 3, p.z * 0.6)), 0.5)
        s = max(s, bh._sm(0.3, CH_TOP - 0.5, p.z) * (0.55 + 0.7 * streak) * 0.95)
        s = max(s, bh._sm(CH_TOP - 1.4, CH_TOP, p.z))
    if p.z > ZE:
        s = max(s, 0.6 * (1 - bh._sm(HW - 1.4, HW, p.x) * 0 - bh._sm(0.0, 1.2, HW + 0.3 - p.x)) * (0.5 + 0.5 * bh.vnoise3(Vector((p.y * 2, p.x * 2, 0)), 0.5)))
    return min(1.0, s * 1.5)


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd in (K["stone"], K["quoin"]):
        damp = (1 - bh._sm(0.0, 0.8, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        so = soot(p)
        if so > 0:
            k_ = 1 - 0.85 * so
            rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
    elif kd == K["slate"]:
        if n.z > 0.2 and n.y > 0.2:                                                   # the north (modelled +y) slope: moss
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.55)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.05 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["slate"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
        if p.x > HW - 1.6 and n.z > 0:
            rgb = to_dark(rgb, DK["slate"], 0.9 * bh._sm(HW - 1.6, HW + 0.2, p.x) * (0.5 + 0.5 * bh.vnoise3(Vector((p.x * 3, p.y * 3, 0)), 0.5)))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.5 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "smithy-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "slate": lambda h, w: C.tex_slate(h, w, PAL["slate"], rows=SLATE_ROWS),
        "quoin": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["light"], rot=1),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        # the breast and stack are big flat faces: cut them up so the soot can run down them in streaks
        C.subdivide_faces(b, lambda f: all(v.co.x > HW - 0.1 and abs(v.co.y) < 1.1 and v.co.z > 0.3 for v in f.verts) and f[b.kind] == bh.KIND["stone"], 0.4)
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("SMITHY_TRIANGLES", tris)
    print("SMITHY_BYTES", os.path.getsize(out))
    print("SMITHY_OUT", out)


if __name__ == "__main__":
    main()
