"""The Town Hall (building id "town-hall", model id "town-hall-arcade"), built to its look sheet and spec:
docs/art/sheets/town-hall.png and town-hall.md.

    blender --background --python tools/blender/build_town_hall.py -- [--out PATH]

A long stone hall of one storey raised on round stone columns over an open arcade (six a side, two across each gable, two
benches beneath). Arched oak plank door centred on the front gable at the upper floor, under a small gabled slate hood,
reached by an outside stone stair with a low parapet that rises along the left of the front gable. Four tall mullioned,
leaded windows on each long side, one floor up. Plain back gable with a stone chimney (two pots) at its peak. Grey slate
gable roof at 37.5 degrees with coped verges; a small open timber bell-cote with a bell and its own slate roof on the
middle of the ridge. A cobbled square, and a stone market cross in front of the stair.

The sheet's two slips are fixed as the spec says: no chimney stub at the front end, and the stair and hood show from the
left end of the long side.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door
gable is the front (glTF +z). Centred on its footprint: `walls` is [gable width, length] = [4.25, 11.5], the built hall's.
The built door (`doorAt` in data/buildings.json) is at the foot of the stair, on the ground; the model's own door is one
floor up, at the top of the stair, in the middle of the gable.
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

bh.rng.seed(71)
rng = bh.rng

# ---- the hall: 11.5 m long, 4.25 m across the gables (the width a pair tile's waist allows), one storey on an arcade
W, D = 11.5, 4.25
HW, HD = W / 2, D / 2
FL = 3.1                          # the upper floor: the top of the arcade's string course
WALL0 = 2.85                      # the wall stands on the string course
ZH = FL + 3.05                    # wall top
PITCH = 0.767                     # 37.5 degrees
EAVE = 0.45
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH         # inner apex
SLAB = 0.15                       # slate and its boards
SLAB_V = SLAB * math.sqrt(1 + PITCH ** 2)
ZR = ZA + SLAB_V                  # the ridge line
XR = HW + 0.14                    # the roof's ends, a little past the gable walls
COL_H = 2.6

TILES = {
    "stone": (0, 256, 256, 512),
    "slate": (256, 256, 512, 512),
    "column": (0, 128, 128, 256),
    "wood": (128, 128, 256, 256),
    "ground": (256, 128, 512, 256),
}
PAL = C.palette("town-hall")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: door recess
    (0.15, 0.15, 0.17),      # 1 iron: bell, lead
    (0.13, 0.16, 0.16),      # 2 window glass
    PAL["door"]["base"],     # 3 oak
    PAL["door"]["light"],    # 4 chimney pots
    (0.45, 0.31, 0.12),      # 5 the bell, bronze (no palette entry: judged by eye from the sheet)
]
SLATE_ROWS = 11
SLATE_REF = 2.42             # metres one slate tile covers: eleven courses of 0.22 m


# ------------------------------------------------------------------ the arcade
def column(B, x, y):
    B.box("column", (x, y, 0.08), (0.6, 0.6, 0.16), bevel=0.03, edges="vtop", ref=0.6)
    C.frustum(B, "column", (x, y, 0.16), (x, y, COL_H - 0.18), 0.26, 0.215, n=12, ref=(1.4, 2.2), smooth=True)
    C.frustum(B, "column", (x, y, COL_H - 0.18), (x, y, COL_H - 0.04), 0.22, 0.34, n=12, ref=0.8, smooth=True)
    B.box("column", (x, y, COL_H - 0.02), (0.7, 0.7, 0.1), bevel=0.02, edges="vtop", ref=0.7)


def arcade(B):
    xs = [-HW + 0.32 + i * (W - 0.64) / 5 for i in range(6)]
    for sy in (-1, 1):
        for x in xs:
            column(B, x, sy * (HD - 0.32))
    # the string course: a stone beam all round, standing a little proud of the walls, and the floor over the arcade
    h = FL - (COL_H + 0.03)
    zc = COL_H + 0.03 + h / 2
    for sy in (-1, 1):
        B.box("stone", (0, sy * (HD - 0.19), zc), (W - 0.8, 0.62, h), bevel=0.03, edges="vtop", ref=(2.4, 0.5))
    for sx in (-1, 1):
        B.box("stone", (sx * (HW - 0.19), 0, zc), (0.62, D + 0.24, h), bevel=0.03, edges="vtop", ref=(2.0, 0.5))
    B.box("stone", (0, 0, COL_H + 0.1), (W - 0.2, D - 0.2, 0.2), ref=2.4)
    # two benches under the arcade
    for cx, cy, turn in ((-3.15, 0.35, 0.0), (2.0, -0.45, 0.0), (-4.45, 0.0, 90.0)):
        rot = Matrix.Rotation(math.radians(turn), 3, "Z")
        for dx in (-0.7, 0.7):
            B.box("wood", Vector((cx, cy, 0.22)) + rot @ Vector((dx, 0, 0)), (0.07, 0.4, 0.44), rotm=rot, bevel=0.01, orient="long")
        B.box("wood", (cx, cy, 0.46), (1.7, 0.4, 0.07), rotm=rot, bevel=0.012, orient="long", ends=True)


# ------------------------------------------------------------------ walls, gables, windows
def walls(B):
    side = lambda u: ZH
    for sy in (-1, 1):
        C.panel_wall(B, "stone", (-HW, sy * HD, 0), (HW, sy * HD, 0), WALL0, ZH, (0, sy, 0), ref=2.2, du=1.15, dv=1.1)
    for sx in (-1, 1):
        peak = lambda u: ZH + (HD - abs(-HD + 2 * HD * u)) * PITCH
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), WALL0, ZH + 0.001, (sx, 0, 0), ref=2.2, du=1.15, dv=1.1)
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=2.2, du=HD / 2, top_fn=peak)
        # the roof's ends, filled behind the coping
    # the corners, quoined in squared stone
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("stone", (sx * (HW + 0.03), sy * (HD + 0.03), (WALL0 + ZH) / 2), (0.3, 0.3, ZH - WALL0), bevel=0.025, orient="long", ref=(1.0, 2.2))


def window(B, cx, sy, zc=FL + 1.75):
    """A tall mullioned window with leaded panes: stone frame, one central mullion, a transom, glass and lead bars."""
    yf = sy * (HD + 0.05)
    B.box("sw2", (cx, sy * (HD + 0.02), zc), (0.82, 0.04, 1.5))
    for sx in (-1, 1):
        B.box("stone", (cx + sx * 0.47, yf, zc), (0.14, 0.14, 1.78), bevel=0.015, orient="long", ref=(1.0, 1.0))
    for sz in (-1, 1):
        B.box("stone", (cx, yf, zc + sz * 0.82), (1.08, 0.14, 0.14), bevel=0.015, orient="long", ref=1.0)
    B.box("stone", (cx, yf, zc), (0.09, 0.12, 1.6), bevel=0.01, orient="long", ref=1.0)
    B.box("stone", (cx, yf, zc + 0.35), (0.84, 0.11, 0.08), bevel=0.01, orient="long", ref=1.0)
    for lx in (-0.3, -0.15, 0.15, 0.3):
        B.box("sw1", (cx + lx, sy * (HD + 0.075), zc), (0.012, 0.012, 1.5))
    for lz in (-0.55, -0.2, 0.15, 0.55, 0.9 - 0.3):
        B.box("sw1", (cx, sy * (HD + 0.075), zc + lz), (0.82, 0.012, 0.012))
    B.box("stone", (cx, sy * (HD + 0.09), zc - 0.88), (1.22, 0.2, 0.08), bevel=0.012, ref=1.0)       # the sill


def windows(B):
    for sy in (-1, 1):
        for i in range(4):
            window(B, -HW + (i + 0.5) * W / 4, sy)


# ------------------------------------------------------------------ roof
def slate_slope(B, s):
    """One slope: slate panels laid at true scale, the soffit, the eave edge and the gable-end closing faces."""
    def P(t, x):
        return Vector((x, s * ROOF_HW * (1 - t), ZE + ROOF_HW * PITCH * t))

    def Q(t, x):
        return P(t, x) + Vector((0, 0, SLAB_V))
    n_out = Vector((0, s * PITCH, 1)).normalized()
    up = Vector((0, -s, PITCH)).normalized()
    slope = (Q(1, 0) - Q(0, 0)).length
    nu = max(1, round(2 * XR / 1.2))
    nt = max(1, round(slope / 1.7))
    u0, v0, u1, v1 = bh.tile_uv_rect("slate")
    row = 1.0 / SLATE_ROWS
    for i in range(nu):
        xa, xb = -XR + 2 * XR * i / nu, -XR + 2 * XR * (i + 1) / nu
        for j in range(nt):
            ta, tb = j / nt, (j + 1) / nt
            f = B.quad([B.bm.verts.new(Q(ta, xa)), B.bm.verts.new(Q(ta, xb)), B.bm.verts.new(Q(tb, xb)), B.bm.verts.new(Q(tb, xa))], n_out)
            fw = min(1.0, (xb - xa) / SLATE_REF)
            fh = min(1.0, slope * (tb - ta) / SLATE_REF)
            ou = rng.random() * (1 - fw)
            ov = int(rng.random() * (1 - fh) / row) * row
            for l in f.loops:
                a = (l.vert.co.x - xa) / SLATE_REF
                b = (l.vert.co - Q(ta, xa)).dot(up) / SLATE_REF
                l[B.uv].uv = (u0 + (ou + min(fw, max(0, a))) * (u1 - u0), v0 + (ov + min(fh, max(0, b))) * (v1 - v0))
            f[B.kind] = bh.KIND["slate"]
    # the soffit under the slope, the drip edge and the ends
    under = [B.bm.verts.new(P(0, -XR)), B.bm.verts.new(P(0, XR)), B.bm.verts.new(P(1, XR)), B.bm.verts.new(P(1, -XR))]
    B.assign([B.quad(under, -n_out)], "wood", ref=2.0)
    edge = [B.bm.verts.new(P(0, -XR)), B.bm.verts.new(P(0, XR)), B.bm.verts.new(Q(0, XR)), B.bm.verts.new(Q(0, -XR))]
    B.assign([B.quad(edge, (0, s, -0.3))], "slate", ref=2.0)
    for sx in (-1, 1):
        end = [B.bm.verts.new(P(0, sx * XR)), B.bm.verts.new(P(1, sx * XR)), B.bm.verts.new(Q(1, sx * XR)), B.bm.verts.new(Q(0, sx * XR))]
        B.assign([B.quad(end, (sx, 0, 0))], "slate", ref=2.0)
    # a doubling course at the eave: a row of slates laid a little proud, like the lip of a real slate roof
    lip = [B.bm.verts.new(Q(0.0, -XR - 0.01) + Vector((0, 0, 0.0))), B.bm.verts.new(Q(0.0, XR + 0.01)), B.bm.verts.new(Q(0.0, XR + 0.01) + n_out * 0.05),
           B.bm.verts.new(Q(0.0, -XR - 0.01) + n_out * 0.05)]
    B.assign([B.quad(lip, (0, s, -0.2))], "slate", ref=2.0)


def roof(B):
    for s in (-1, 1):
        slate_slope(B, s)
    # the ridge, rounded, and coped verges: a stone coping runs up each gable edge, standing proud of the slates
    C.frustum(B, "slate", (-XR, 0, ZR + 0.03), (XR, 0, ZR + 0.03), 0.15, 0.15, n=8, ref=(2.4, 0.6), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):
        x = sx * (XR - 0.02)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.1), ZE - 0.06 - 0.1 * PITCH), (x, 0.0, ZR + 0.14), 0.3, 0.22, tile="stone", bevel=0.025)
        B.box("stone", (x, 0, ZR + 0.12), (0.36, 0.3, 0.3), bevel=0.04, ref=0.8)                     # the apex stone
        for s in (-1, 1):                                                                              # the kneelers at the eaves
            B.box("stone", (x, s * (ROOF_HW + 0.12), ZE - 0.1), (0.36, 0.34, 0.3), bevel=0.04, ref=0.8)


# ------------------------------------------------------------------ chimney (back gable only)
CH_X = HW - 0.3
CH_TOP = ZR + 1.55
SMOKE = None


def chimney(B):
    """A stone stack at the peak of the back gable, flush with the gable wall, two clay pots on its cap."""
    global SMOKE
    x0, x1 = HW - 0.78, HW + 0.1
    B.box("stone", ((x0 + x1) / 2, 0, (ZH + CH_TOP) / 2), (x1 - x0, 1.0, CH_TOP - ZH), bevel=0.03, edges="vtop", orient="long", ref=(1.2, 1.2))
    for sy in (-1, 1):                                                       # the weathering at its foot, on both slopes
        B.box("stone", ((x0 + x1) / 2, sy * 0.52, ZR - 0.05), (x1 - x0 + 0.12, 0.06, 0.5), bevel=0.01, ref=1.0)
    B.box("stone", ((x0 + x1) / 2, 0, CH_TOP + 0.05), (x1 - x0 + 0.24, 1.24, 0.14), bevel=0.03, ref=1.0)    # the cap
    cx = (x0 + x1) / 2
    for sy in (-1, 1):
        C.frustum(B, "sw4", (cx, sy * 0.26, CH_TOP + 0.12), (cx, sy * 0.26, CH_TOP + 0.34), 0.14, 0.12, n=8, smooth=True)
        C.frustum(B, "sw4", (cx, sy * 0.26, CH_TOP + 0.34), (cx, sy * 0.26, CH_TOP + 0.5), 0.12, 0.16, n=8, smooth=True)
        B.box("sw0", (cx, sy * 0.26, CH_TOP + 0.51), (0.18, 0.18, 0.02))
    SMOKE = Vector((cx, 0.0, CH_TOP + 0.62))


# ------------------------------------------------------------------ bell-cote on the ridge
def bell_cote(B):
    z0 = ZR - 0.55                                                     # the posts stand in the roof
    top = ZR + 1.45
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * 0.42, sy * 0.42, (z0 + top) / 2), (0.12, 0.12, top - z0), bevel=0.012, orient="long", ends=True)
    for sy in (-1, 1):
        B.box("wood", (0, sy * 0.42, top - 0.05), (1.0, 0.12, 0.14), bevel=0.012, orient="long", ends=True)
        B.box("wood", (0, sy * 0.42, ZR + 0.28), (1.0, 0.1, 0.1), bevel=0.012, orient="long")
        for sx in (-1, 1):                                              # braces
            B.beam((sx * 0.42, sy * 0.42, ZR + 0.3), (sx * 0.2, sy * 0.42, top - 0.1), 0.07, 0.09)
    for sx in (-1, 1):
        B.box("wood", (sx * 0.42, 0, top - 0.05), (0.12, 1.0, 0.14), bevel=0.012, orient="long", ends=True)
    B.box("wood", (0, 0, top - 0.3), (0.06, 0.06, 0.06))
    B.box("wood", (0, 0, top - 0.22), (0.9, 0.1, 0.1), bevel=0.01, orient="long")                # the bell's yoke
    C.frustum(B, "sw5", (0, 0, top - 0.88), (0, 0, top - 0.3), 0.3, 0.1, n=10, smooth=True)
    B.box("sw0", (0, 0, top - 0.9), (0.07, 0.07, 0.1))
    # its own slate roof: two slopes and gable ends in timber
    rz0, rh = top + 0.04, 0.5
    for s in (-1, 1):
        A = Vector((-0.62, s * 0.72, rz0))
        Bp = Vector((0.62, s * 0.72, rz0))
        Cp = Vector((0.62, 0.0, rz0 + rh))
        Dp = Vector((-0.62, 0.0, rz0 + rh))
        n_ = Vector((0, s * rh, 0.72)).normalized()
        f = B.quad([B.bm.verts.new(A), B.bm.verts.new(Bp), B.bm.verts.new(Cp), B.bm.verts.new(Dp)], n_)
        B.assign([f], "slate", ref=2.4)
        dz = Vector((0, 0, -0.05))
        under = [B.bm.verts.new(A + dz), B.bm.verts.new(Bp + dz), B.bm.verts.new(Cp + dz), B.bm.verts.new(Dp + dz)]
        B.assign([B.quad(under, -n_)], "wood", ref=1.0)
    for sx in (-1, 1):
        B.assign([B.quad([B.bm.verts.new((sx * 0.62, -0.72, rz0)), B.bm.verts.new((sx * 0.62, 0.72, rz0)), B.bm.verts.new((sx * 0.62, 0, rz0 + rh))], (sx, 0, 0))], "wood", ref=1.5)
    C.frustum(B, "slate", (-0.62, 0, rz0 + rh + 0.03), (0.62, 0, rz0 + rh + 0.03), 0.07, 0.07, n=6, ref=1.0)
    B.box("wood", (0, 0, rz0 + rh + 0.12), (0.06, 0.06, 0.2), ref=0.5)


# ------------------------------------------------------------------ the front: door, hood, stair, parapet
STAIR_Y0, STAIR_Y1 = 0.3, 1.6          # the flight's width, on the left of the gable
LAND_X = HW + 1.3                      # the landing's outer edge (modelled -X is outward)
N_STEPS, TREAD = 15, 0.28
RISE = FL / N_STEPS


def door(B):
    """The arched oak plank door at the upper floor, centred, in a stone surround."""
    x = -HW - 0.02
    r = 0.58
    straight = 1.7
    B.box("sw0", (-HW - 0.005, 0, FL + 1.18), (0.04, 1.2, 2.36))
    n = 6
    for i in range(n):
        yc = -r + (i + 0.5) * 2 * r / n
        h = straight + math.sqrt(max(0.0, r * r - yc * yc)) - 0.05
        B.box("wood", (x - 0.03, yc, FL + h / 2), (0.06, 2 * r / n - 0.012, h), bevel=0.008, orient="long", ref=1.0)
    for z in (0.5, 1.4):                                                   # iron straps
        B.box("sw1", (x - 0.07, 0, FL + z), (0.02, 1.1, 0.08))
    B.box("sw1", (x - 0.08, 0.3, FL + 1.05), (0.03, 0.05, 0.16))
    for sy in (-1, 1):                                                      # the surround: jambs and an arch of voussoirs
        B.box("stone", (-HW - 0.05, sy * 0.72, FL + straight / 2 + 0.05), (0.2, 0.2, straight + 0.1), bevel=0.02, orient="long", ref=(1.0, 1.0))
    for i in range(9):
        a = math.pi * (i + 0.5) / 9
        c = Vector((-HW - 0.05, -math.cos(a) * 0.72, FL + straight + math.sin(a) * 0.72))
        B.box("stone", c, (0.2, 0.22, 0.24), rotm=Matrix.Rotation(math.pi / 2 - a, 3, "X"), bevel=0.012, ref=0.6)
    B.box("stone", (-HW - 0.08, 0, FL + 0.03), (0.34, 1.7, 0.08), bevel=0.02, ref=1.0)                  # the threshold


def hood(B):
    """A small gabled slate hood over the door, on two timber brackets."""
    z0, rh, out, half = FL + 2.72, 0.5, 0.95, 1.05
    for s in (-1, 1):
        A = Vector((-HW, s * half, z0))
        Bp = Vector((-HW - out, s * half, z0))
        Cp = Vector((-HW - out, 0.0, z0 + rh))
        Dp = Vector((-HW, 0.0, z0 + rh))
        n_ = Vector((0, s * rh, half)).normalized()
        B.assign([B.quad([B.bm.verts.new(A), B.bm.verts.new(Bp), B.bm.verts.new(Cp), B.bm.verts.new(Dp)], n_)], "slate", ref=2.4)
        B.assign([B.quad([B.bm.verts.new(A - Vector((0, 0, 0.05))), B.bm.verts.new(Bp - Vector((0, 0, 0.05))), B.bm.verts.new(Cp - Vector((0, 0, 0.05))),
                          B.bm.verts.new(Dp - Vector((0, 0, 0.05)))], -n_)], "wood", ref=1.0)
        B.beam((-HW - out + 0.02, s * half, z0), (-HW - out + 0.02, 0, z0 + rh), 0.07, 0.1, bevel=0.01)       # barge board on the front
        B.beam((-HW - 0.1, s * (half - 0.08), z0 - 0.1), (-HW - out + 0.2, s * (half - 0.08), z0 - 0.25 + 0.1), 0.08, 0.1, bevel=0.01)   # brace
        B.beam((-HW - 0.05, s * (half - 0.1), z0 - 0.7), (-HW - out + 0.15, s * (half - 0.1), z0 - 0.08), 0.06, 0.09, bevel=0.01)
    B.assign([B.quad([B.bm.verts.new((-HW - out, -half, z0)), B.bm.verts.new((-HW - out, half, z0)), B.bm.verts.new((-HW - out, 0, z0 + rh))], (-1, 0, 0))], "wood", ref=1.5)
    C.frustum(B, "slate", (-HW - out - 0.02, 0, z0 + rh + 0.02), (-HW + 0.0, 0, z0 + rh + 0.02), 0.06, 0.06, n=6, ref=1.0)


def stair(B):
    """An outside stone stair along the left of the front gable: a solid landing at the door, a flight of steps and a low
    parapet either side. Every step is a solid block from the ground, so there is nothing hollow."""
    xl = -LAND_X
    B.box("stone", ((xl + -HW) / 2, (-0.85 + STAIR_Y1 + 0.05) / 2, (FL - 0.15) / 2), (1.3, STAIR_Y1 + 0.9, FL - 0.15), bevel=0.03, edges="vtop", ref=(2.0, 2.0))
    B.box("stone", ((xl - 0.1 + -HW) / 2, (-0.9 + STAIR_Y1 + 0.1) / 2, FL - 0.075), (1.5, STAIR_Y1 + 1.0, 0.15), bevel=0.03, edges="vtop", ref=1.5)
    for i in range(N_STEPS):
        zt = FL - (i + 1) * RISE
        xa = xl - (i + 1) * TREAD
        B.box("stone", (xa + TREAD / 2 + 0.01, (STAIR_Y0 + STAIR_Y1) / 2, zt / 2), (TREAD + 0.02, STAIR_Y1 - STAIR_Y0, zt), bevel=0.012, edges="vtop", ref=(1.4, 1.0), jitter=0.003)
    xf = xl - N_STEPS * TREAD
    # parapets either side of the flight, their tops following the steps, with a stone coping
    for y0, y1 in ((STAIR_Y1, STAIR_Y1 + 0.26), (STAIR_Y0 - 0.26, STAIR_Y0)):
        C.prism(B, "stone", [(xf, 0.0), (xl, 0.0), (xl, FL + 0.46), (xf, 0.5)], y0, y1, ref=(2.0, 1.5))
        B.beam((xf, (y0 + y1) / 2, 0.55), (xl, (y0 + y1) / 2, FL + 0.5), 0.34, 0.1, tile="stone", bevel=0.015)
    # the landing's own low parapet along its outer edges
    B.box("stone", ((xl + -HW) / 2, -0.85 + 0.0, FL + 0.23), (1.3, 0.26, 0.46), bevel=0.02, edges="vtop", ref=(1.4, 0.5))
    B.box("stone", (xl + 0.0, (-0.85 + STAIR_Y0 - 0.26) / 2 + 0.13, FL + 0.23), (0.26, (STAIR_Y0 - 0.26) + 0.85, 0.46), bevel=0.02, edges="vtop", ref=(1.4, 0.5))
    B.box("stone", ((xl + -HW) / 2, -0.85, FL + 0.5), (1.4, 0.34, 0.08), bevel=0.02, ref=1.0)
    # newel stones at the foot
    for y in (STAIR_Y0 - 0.13, STAIR_Y1 + 0.13):
        B.box("stone", (xf - 0.02, y, 0.36), (0.36, 0.36, 0.72), bevel=0.03, edges="vtop", ref=0.8)
        B.box("stone", (xf - 0.02, y, 0.76), (0.42, 0.42, 0.08), bevel=0.02, ref=0.8)


def market_cross(B):
    """A stone market cross in front of the stair, on three square steps."""
    cx, cy = -HW - 3.3, -1.55
    for i, (s, h) in enumerate(((1.5, 0.2), (1.1, 0.2), (0.76, 0.28))):
        B.box("stone", (cx, cy, sum(hh for _, hh in ((1.5, 0.2), (1.1, 0.2), (0.76, 0.28))[:i]) + h / 2), (s, s, h), bevel=0.025, edges="vtop", ref=(1.0, 1.0))
    z = 0.68
    B.box("stone", (cx, cy, z + 0.55), (0.34, 0.34, 1.1), bevel=0.03, orient="long", ref=(1.0, 1.0))
    B.box("stone", (cx, cy, z + 1.16), (0.46, 0.46, 0.12), bevel=0.02, ref=1.0)
    B.box("stone", (cx, cy, z + 1.9), (0.22, 0.22, 1.4), bevel=0.025, orient="long", ref=(1.0, 1.0))
    B.box("stone", (cx, cy, z + 2.2), (0.2, 0.95, 0.2), bevel=0.025, orient="long", ref=(1.0, 1.0))
    B.box("stone", (cx, cy, z + 2.66), (0.3, 0.3, 0.12), bevel=0.02, ref=1.0)


def cobbles(B):
    """The cobbled square: a thin patch of paving round the hall and out past the stair and the cross."""
    x0, x1, y0, y1 = -HW - 7.0, HW + 1.6, -4.6, 4.6
    step = 2.4
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    u0, v0, u1, v1 = bh.tile_uv_rect("ground")
    ref = 3.0
    for i in range(nx):
        for j in range(ny):
            xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            ya, yb = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            # ragged edge: pull the outer corners in a little
            def at(x, y):
                k = 0.0
                if x in (x0, x1) or y in (y0, y1):
                    k = rng.uniform(0.0, 0.5)
                return Vector((x - math.copysign(k, x - (x0 + x1) / 2) * (x in (x0, x1)), y - math.copysign(k, y) * (y in (y0, y1)), 0.03))
            f = B.quad([B.bm.verts.new(at(xa, ya)), B.bm.verts.new(at(xb, ya)), B.bm.verts.new(at(xb, yb)), B.bm.verts.new(at(xa, yb))], (0, 0, 1))
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, (yb - ya) / ref * 2)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + min(fw, (l.vert.co.x - xa) / ref)) * (u1 - u0), v0 + (ov + min(fh, (l.vert.co.y - ya) / ref * 2)) * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]


def build():
    B = C.Builder()
    cobbles(B)
    arcade(B)
    walls(B)
    windows(B)
    door(B)
    hood(B)
    stair(B)
    market_cross(B)
    roof(B)
    chimney(B)
    bell_cote(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("stone", "slate", "columns")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd in (K["stone"], K["column"]):
        damp = (1 - bh._sm(0.0, 1.5, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))          # rising damp at the foot of the walls and columns
        rgb = to_dark(rgb, DK["stone"], 0.9 * damp)
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.45) * (1 - bh._sm(0.2, 1.2, p.z))
        rgb = (rgb[0] * (1 - 0.35 * m), rgb[1] * (1 - 0.05 * m), rgb[2] * (1 - 0.45 * m))        # moss low down
        if p.z > FL + 0.2 and p.z < ZH:
            rgb = to_dark(rgb, DK["stone"], 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z * 0.5)), 0.6))
        if p.x > HW - 0.9 and p.z > ZR - 0.3:                                              # soot streaking down from the chimney, and on the stack
            streak = bh.vnoise3(Vector((p.x * 3.0, p.y * 3.0, p.z * 0.7)), 0.45)
            so = min(1.0, bh._sm(CH_TOP - 2.0, CH_TOP - 0.3, p.z) * (0.65 + 0.7 * streak) + bh._sm(CH_TOP - 0.7, CH_TOP - 0.1, p.z))
            k_ = 1 - 0.82 * so
            rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
        if p.x > HW - 0.9 and FL < p.z < ZR:
            sk = bh._sm(0.0, 1.0, bh.vnoise3(Vector((p.y * 4, 0, p.z * 0.6)), 0.4)) * (1 - bh._sm(ZR - 2.2, ZR, p.z)) * 0.35
            rgb = to_dark(rgb, DK["stone"], 1.0 * sk)
    elif kd == K["slate"]:
        if n.z > 0.2 and n.y > 0.2:                                                          # the north (modelled +y) slope: moss and lichen
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.32 * m), rgb[1] * (1 + 0.05 * m), rgb[2] * (1 - 0.5 * m))
        rgb = to_dark(rgb, DK["slate"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
        if p.x > HW - 1.6 and n.z > 0:                                                       # soot on the slates below the stack
            rgb = to_dark(rgb, DK["slate"], 0.9 * bh._sm(HW - 1.6, HW - 0.3, p.x) * (0.5 + 0.5 * bh.vnoise3(Vector((p.x * 3, p.y * 3, 0)), 0.5)))
    elif kd == K["wood"] and n.z < -0.2:
        rgb = to_dark(rgb, DK["stone"], 0.6)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "town-hall-arcade.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    stone_arr = lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"])
    arr = C.atlas({
        "stone": stone_arr,
        "slate": lambda h, w: C.tex_slate(h, w, PAL["slate"], rows=SLATE_ROWS),
        "column": lambda h, w: C.swatch_cell("stone", h, w, PAL["columns"]["base"], rot=1),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["door"]["light"]),
        "ground": lambda h, w: C.tint(C.tex_paving(h, w), PAL["ground"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("TOWNHALL_TRIANGLES", tris)
    print("TOWNHALL_BYTES", os.path.getsize(out))
    print("TOWNHALL_OUT", out)


if __name__ == "__main__":
    main()
