"""The Trading House (building id "trading-house", model id "trading-house-brick"), built to its look sheet and spec:
docs/art/sheets/trading-house.png and trading-house.md.

    blender --background --python tools/blender/build_trading_house.py -- [--out PATH]

A long two-storey red-brick merchant's house, 9.4 m long and 4.2 m deep, under a grey slate gable roof at 37.5 degrees, with
dressed stone quoins at every corner and a stone string course between the floors. The street front is the LONG side (two
storeys, so the eave is a full storey above the door: docs/art/LOOK.md allows it): a blue-grey panelled door at the left in a
stone surround with three stone steps; a wide round-arched carriage passage through the middle, cobbled, through to a yard at
the back; a shallow shuttered bay window to the right of it; three sash windows above. The back has the arch coming through the
middle and three sash windows above. Each end gable is plain brick with one window on each floor and a brick stack with two
pots on its peak. Outside the front: wool bales, a strong chest and an iron beam scale on cobbles.

Slips in the sheet, fixed as the spec says: three upper windows on the street front (not four), and the roof overhangs the end
gables a little.

Modelled directly in its final frame (no turn): the street front faces glTF +z (Blender -Y), the ridge runs along X, the door is
at the left end. `walls` is [9.4, 4.2] (x extent, z extent) and `doorAt` is -3.4, the built hall's. Two chimneys, so two
markers: `smoke_point` on the back (+X) one, `smoke_point_2` on the other.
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

bh.rng.seed(97)
rng = bh.rng

W, D = 9.4, 4.2
HW, HD = W / 2, D / 2
FLOOR = 3.3                         # the string course, between the floors
ZH = 6.2
PITCH = 0.767                       # 37.5 degrees
EAVE = 0.35
XR = HW + 0.15                      # the roof overhangs the end gables a little
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
SLATE_T = 0.14
ZR = ZA + SLATE_T * math.sqrt(1 + PITCH ** 2)
DOOR_X = -3.4
ARCH_R, ARCH_Z = 1.1, 2.0           # the carriage arch: half width, and the height it springs from
BAY_X = 3.2
STACK_TOP = ZR + 1.0

TILES = {
    "brick": (0, 256, 256, 512),
    "slate": (256, 256, 512, 512),
    "stone": (256, 128, 512, 256),
    "trim": (0, 128, 128, 256),
    "burlap": (128, 128, 256, 192),
    "chest": (128, 192, 256, 256),
    "ground": (0, 0, 256, 128),
}
PAL = C.palette("trading-house")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: the passage's far end, door recess
    (0.15, 0.15, 0.17),      # 1 iron
    (0.13, 0.16, 0.16),      # 2 window glass
    PAL["door"]["base"],     # 3 door, blue-grey
    PAL["door"]["dark"],     # 4 door, a shade darker (panels, shutters)
    PAL["brick"]["light"],   # 5 chimney pots
]
BRICK_ROW = 24 / 512.0
BRICK_REF = 1.6
SLATE_ROWS = 11
SLATE_REF = 2.42


# ------------------------------------------------------------------ walls
def wall_rect(B, x0, x1, z0, z1, sy):
    if x1 - x0 > 0.01 and z1 - z0 > 0.01:
        C.panel_wall(B, "brick", (x0, sy * HD, 0), (x1, sy * HD, 0), z0, z1, (0, sy, 0), ref=BRICK_REF, du=1.2, dv=1.2, row=BRICK_ROW)


def spandrel(B, sy):
    """The brick over a carriage arch, from the curve of the arch up to the string course, in two panels (a tile cannot be
    stretched over it)."""
    u0, v0, u1, v1 = bh.tile_uv_rect("brick")
    for side in (-1, 1):
        n = 5
        ou, ov = rng.random() * 0.3, int(rng.random() * 0.3 / BRICK_ROW) * BRICK_ROW
        for i in range(n):
            xa, xb = side * ARCH_R * i / n, side * ARCH_R * (i + 1) / n
            za, zb = ARCH_Z + math.sqrt(max(0.0, ARCH_R ** 2 - xa ** 2)), ARCH_Z + math.sqrt(max(0.0, ARCH_R ** 2 - xb ** 2))
            f = B.quad([B.bm.verts.new((xa, sy * HD, za)), B.bm.verts.new((xb, sy * HD, zb)), B.bm.verts.new((xb, sy * HD, FLOOR)), B.bm.verts.new((xa, sy * HD, FLOOR))], (0, sy, 0))
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + abs(l.vert.co.x) / BRICK_REF) * (u1 - u0), v0 + (ov + (l.vert.co.z - ARCH_Z) / BRICK_REF) * (v1 - v0))
            f[B.kind] = bh.KIND["brick"]


def arch(B, sy):
    """The ring of brick voussoirs round the arch, and the passage through the house: brick sides, a barrel vault, a cobbled floor."""
    n = 19
    for i in range(n):
        a = math.pi * (i + 0.5) / n
        c = Vector((-math.cos(a) * (ARCH_R + 0.12), sy * (HD + 0.03), ARCH_Z + math.sin(a) * (ARCH_R + 0.12)))
        B.box("brick", c, (0.31, 0.09, 0.2), rotm=Matrix.Rotation(a - math.pi / 2, 3, "Y"), ref=0.5)
    for sx in (-1, 1):
        B.box("stone", (sx * (ARCH_R + 0.1), sy * (HD + 0.03), 0.9), (0.26, 0.09, 1.8), bevel=0.01, ref=0.6)


def passage(B):
    """Inside the carriage arch: the sides, the vault and the cobbled floor, from the front wall to the back wall."""
    u0, v0, u1, v1 = bh.tile_uv_rect("brick")
    for sx in (-1, 1):
        for j in range(4):
            ya, yb = -HD + D * j / 4, -HD + D * (j + 1) / 4
            f = B.quad([B.bm.verts.new((sx * ARCH_R, ya, 0)), B.bm.verts.new((sx * ARCH_R, yb, 0)), B.bm.verts.new((sx * ARCH_R, yb, ARCH_Z)), B.bm.verts.new((sx * ARCH_R, ya, ARCH_Z))], (-sx, 0, 0))
            ou = rng.random() * 0.4
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + (l.vert.co.y - ya) / BRICK_REF) * (u1 - u0), v0 + (l.vert.co.z / BRICK_REF) * (v1 - v0))
            f[B.kind] = bh.KIND["brick"]
    n = 12
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        for j in range(4):
            ya, yb = -HD + D * j / 4, -HD + D * (j + 1) / 4
            vs = [(-math.cos(a0) * ARCH_R, ya, ARCH_Z + math.sin(a0) * ARCH_R), (-math.cos(a1) * ARCH_R, ya, ARCH_Z + math.sin(a1) * ARCH_R),
                  (-math.cos(a1) * ARCH_R, yb, ARCH_Z + math.sin(a1) * ARCH_R), (-math.cos(a0) * ARCH_R, yb, ARCH_Z + math.sin(a0) * ARCH_R)]
            f = B.quad([B.bm.verts.new(v) for v in vs], (0, 0, -1))
            ou, ov = rng.random() * 0.4, int(rng.random() * 0.4 / BRICK_ROW) * BRICK_ROW
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + (l.vert.co.y - ya) / BRICK_REF) * (u1 - u0), v0 + (ov + (abs(l.vert.co.x) / BRICK_REF)) * (v1 - v0))
            f[B.kind] = bh.KIND["brick"]
    gu0, gv0, gu1, gv1 = bh.tile_uv_rect("ground")
    for j in range(4):
        ya, yb = -HD + D * j / 4, -HD + D * (j + 1) / 4
        f = B.quad([B.bm.verts.new((-ARCH_R, ya, 0.02)), B.bm.verts.new((ARCH_R, ya, 0.02)), B.bm.verts.new((ARCH_R, yb, 0.02)), B.bm.verts.new((-ARCH_R, yb, 0.02))], (0, 0, 1))
        ou, ov = rng.random() * 0.3, rng.random() * 0.3
        for l in f.loops:
            l[B.uv].uv = (gu0 + (ou + (l.vert.co.x + ARCH_R) / 3.0) * (gu1 - gu0), gv0 + (ov + (l.vert.co.y - ya) / 3.0 * 2) * (gv1 - gv0))
        f[B.kind] = bh.KIND["ground"]


def walls(B):
    # the long walls: ground floor, in pieces round the openings, then the upper floor whole
    for sy in (-1, 1):
        if sy == -1:                                    # the street front: the door's gap in the wall, the arch, solid brick behind the bay
            wall_rect(B, -HW, DOOR_X - 0.55, 0, FLOOR, sy)
            wall_rect(B, DOOR_X - 0.55, DOOR_X + 0.55, 0, 0.45, sy)
            wall_rect(B, DOOR_X - 0.55, DOOR_X + 0.55, 2.7, FLOOR, sy)
            wall_rect(B, DOOR_X + 0.55, -ARCH_R, 0, FLOOR, sy)
        else:
            wall_rect(B, -HW, -ARCH_R, 0, FLOOR, sy)
        wall_rect(B, ARCH_R, HW, 0, FLOOR, sy)
        spandrel(B, sy)
        arch(B, sy)
        wall_rect(B, -HW, HW, FLOOR, ZH, sy)
    # the door's recess in the street front
    B.box("sw0", (DOOR_X, -HD + 0.04, 1.58), (1.0, 0.08, 2.25))
    passage(B)
    # the end gables: plain brick to the peak
    for sx in (-1, 1):
        C.panel_wall(B, "brick", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0, ZH + 0.001, (sx, 0, 0), ref=BRICK_REF, du=1.05, dv=1.2, row=BRICK_ROW)
        C.panel_wall(B, "brick", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=BRICK_REF, du=HD / 2, top_fn=lambda u: ZH + (HD - abs(-HD + 2 * HD * u)) * PITCH, row=BRICK_ROW)
    # dressed stone quoins, long and short, up every corner; the string course round the house
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i in range(int(ZH / 0.4)):
                long_x = i % 2 == 0
                a, b = (0.52, 0.34) if long_x else (0.34, 0.52)
                B.box("stone", (sx * (HW - a / 2 + 0.05), sy * (HD - b / 2 + 0.05), 0.2 + i * 0.4), (a, b, 0.36), bevel=0.02, edges="all", ref=(0.9, 0.9), jitter=0.005)
    for sy in (-1, 1):
        B.box("stone", (0, sy * (HD + 0.045), FLOOR + 0.12), (W + 0.12, 0.14, 0.22), bevel=0.015, orient="long", ref=(2.4, 0.5))
    for sx in (-1, 1):
        B.box("stone", (sx * (HW + 0.045), 0, FLOOR + 0.12), (0.14, D + 0.12, 0.22), bevel=0.015, orient="long", ref=(2.4, 0.5))
        B.box("trim", (sx * (HW + 0.0), 0, 0.12), (0.12, D, 0.24), ref=1.0)                                   # a low plinth


def sash(B, cx, cz, face, w=0.95, h=1.55, shutters=False):
    """A sash window on a wall: a brick header and a stone sill, a cream frame, two sashes of six panes. Built on the -Y wall
    and carried to the face asked for ('-y', '+y', '+x', '-x')."""
    before = set(B.bm.faces)
    y = -HD
    B.box("sw2", (cx, y - 0.01, cz), (w - 0.1, 0.04, h - 0.1))
    for sx in (-1, 1):
        B.box("trim", (cx + sx * (w / 2 - 0.04), y - 0.05, cz), (0.1, 0.12, h), bevel=0.01, orient="long", ref=0.8)
    for sz in (-1, 1):
        B.box("trim", (cx, y - 0.05, cz + sz * (h / 2 - 0.04)), (w, 0.12, 0.1), bevel=0.01, orient="long", ref=0.8)
    B.box("trim", (cx, y - 0.06, cz + 0.02), (w - 0.1, 0.1, 0.07), bevel=0.008, orient="long", ref=0.8)         # the meeting rail
    for gx in (-w / 6, w / 6):
        B.box("trim", (cx + gx, y - 0.065, cz), (0.035, 0.05, h - 0.1), ref=0.5)
    for gz in (-h / 4.2, h / 4.2 + 0.03, h / 2.1 + 0.02):
        B.box("trim", (cx, y - 0.065, cz + gz), (w - 0.1, 0.05, 0.03), ref=0.5)
    B.box("stone", (cx, y - 0.1, cz - h / 2 - 0.05), (w + 0.28, 0.2, 0.09), bevel=0.012, ref=0.8)                  # the sill
    B.box("stone", (cx, y - 0.02, cz + h / 2 + 0.1), (w + 0.3, 0.1, 0.2), bevel=0.01, ref=0.8)                   # the flat arch over it
    if shutters:
        for sx in (-1, 1):
            B.box("sw4", (cx + sx * (w / 2 + 0.3), y - 0.05, cz), (0.5, 0.05, h), bevel=0.008, orient="long")
    if face != "-y":
        mat = {"+y": Matrix.Rotation(math.pi, 4, "Z"),
               "+x": Matrix.Translation((HW - HD, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"),
               "-x": Matrix.Translation((-(HW - HD), 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")}[face]
        moved = {v for f in B.bm.faces if f not in before for v in f.verts}
        bmesh.ops.transform(B.bm, matrix=mat, verts=list(moved))


def windows(B):
    for x in (-3.1, 0.0, 3.1):                                       # three on the upper floor, front and back
        sash(B, x, 4.95, "-y")
        sash(B, x, 4.95, "+y")
    for sx, face in ((-1, "-x"), (1, "+x")):                         # the end gables: one window on each floor
        sash(B, 0.0, 1.95, face)
        sash(B, 0.0, 4.95, face)


# ------------------------------------------------------------------ the street front: door, steps, bay
def door(B):
    """A blue-grey panelled door in a stone surround, with three stone steps."""
    x, y = DOOR_X, -HD
    zb = 0.45
    B.box("sw3", (x, y - 0.03, zb + 1.1), (0.92, 0.06, 2.2))
    for px in (-0.22, 0.22):
        for pz, ph in ((0.55, 0.62), (1.55, 0.7)):
            B.box("sw4", (x + px, y - 0.07, zb + pz), (0.34, 0.03, ph), bevel=0.006)
    B.box("sw1", (x + 0.34, y - 0.08, zb + 1.1), (0.07, 0.04, 0.07))
    for sx in (-1, 1):
        B.box("stone", (x + sx * 0.6, y - 0.08, zb + 1.15), (0.22, 0.2, 2.3), bevel=0.015, orient="long", ref=(1.0, 1.0))
    B.box("stone", (x, y - 0.08, zb + 2.35), (1.5, 0.22, 0.25), bevel=0.015, ref=1.0)
    B.box("stone", (x, y - 0.12, zb + 2.55), (1.7, 0.28, 0.12), bevel=0.012, ref=1.0)
    B.box("stone", (x, y - 0.1, zb + 2.7), (1.1, 0.2, 0.2), bevel=0.012, ref=1.0)
    for d, h in ((0.4, 0.45), (0.8, 0.30), (1.2, 0.15)):                    # three steps, the top one flush with the sill
        B.box("stone", (x, y - d / 2, h / 2), (1.5, d, h), bevel=0.02, edges="vtop", ref=0.8, jitter=0.004)


def bay(B):
    """A shallow canted bay window right of the arch, on a brick plinth, with a stone roof and open shutters either side."""
    x, y = BAY_X, -HD
    out = 0.55
    zb, zt = 0.95, 2.85
    B.box("brick", (x, y - out / 2 - 0.02, zb / 2), (1.9, out + 0.04, zb), ref=1.4)
    B.box("stone", (x, y - out / 2 - 0.02, zb + 0.04), (2.0, out + 0.1, 0.1), bevel=0.012, ref=1.0)
    # the three faces: the front, and two canted ones
    faces = [((x, y - out, (zb + zt) / 2), 0.0, 1.0), ((x - 0.78, y - out / 2, (zb + zt) / 2), math.radians(50), 0.62), ((x + 0.78, y - out / 2, (zb + zt) / 2), -math.radians(50), 0.62)]
    for c, ang, wd in faces:
        rot = Matrix.Rotation(ang, 3, "Z")
        B.box("sw2", c, (wd, 0.04, zt - zb - 0.1), rotm=rot)
        for sx in (-1, 1):
            B.box("trim", Vector(c) + rot @ Vector((sx * wd / 2, -0.02, 0)), (0.09, 0.1, zt - zb), rotm=rot, bevel=0.008, orient="long", ref=0.8)
        for sz in (-1, 1):
            B.box("trim", Vector(c) + Vector((0, 0, sz * (zt - zb) / 2)), (wd, 0.1, 0.09), rotm=rot, bevel=0.008, orient="long", ref=0.8)
        for gx in (-wd / 6, wd / 6):
            B.box("trim", Vector(c) + rot @ Vector((gx, -0.04, 0)), (0.03, 0.04, zt - zb - 0.1), rotm=rot, ref=0.5)
        for gz in (-0.3, 0.3):
            B.box("trim", Vector(c) + rot @ Vector((0, -0.04, gz)), (wd - 0.1, 0.04, 0.03), rotm=rot, ref=0.5)
    B.box("stone", (x, y - out / 2 - 0.02, zt + 0.1), (2.1, out + 0.16, 0.2), bevel=0.015, ref=1.0)        # the bay's flat stone roof
    for sx in (-1, 1):                                                                                  # shutters swung back against the wall
        B.box("sw4", (x + sx * 1.35, y - 0.04, 1.9), (0.5, 0.05, 1.95), bevel=0.008, orient="long")
        for z in (1.2, 2.6):
            B.box("sw4", (x + sx * 1.35, y - 0.08, z), (0.5, 0.03, 0.08))


def goods(B):
    """Wool bales, a strong chest and an iron beam scale on a post, on the cobbles by the bay."""
    for cx, cy, r in ((2.0, -(HD + 0.75), 0.0), (2.55, -(HD + 0.55), 0.0), (2.2, -(HD + 1.3), 0.0)):
        C.sphere(B, "burlap", (cx, cy, 0.33), (0.5, 0.36, 0.33), seg=10, rings=5, ref=0.9, smooth=False, rot=Matrix.Rotation(rng.uniform(0, 1), 3, "Z"))
    cx, cy = 1.35, -(HD + 1.3)
    B.box("chest", (cx, cy, 0.28), (0.9, 0.55, 0.5), bevel=0.02, ref=0.8)
    for dx in (-0.3, 0.3):
        B.box("sw1", (cx + dx, cy, 0.29), (0.07, 0.57, 0.52))
    B.box("sw1", (cx, cy - 0.285, 0.34), (0.1, 0.02, 0.12))
    # the beam scale
    sx, sy = 4.85, -(HD + 0.4)
    B.box("stone", (sx, sy, 0.1), (0.6, 0.6, 0.2), bevel=0.03, edges="vtop", ref=0.8)
    B.box("sw1", (sx, sy, 0.95), (0.08, 0.08, 1.7), bevel=0.01)
    B.box("sw1", (sx, sy, 1.78), (0.14, 0.14, 0.14), bevel=0.02)
    B.box("sw1", (sx - 0.1, sy - 0.45, 1.78), (1.25, 0.05, 0.05))
    for px, cz in ((-0.7, 1.35), (0.6, 1.35)):
        C.frustum(B, "sw1", (px + sx - 0.1, sy - 0.45, cz), (px + sx - 0.1, sy - 0.45, cz + 0.04), 0.26 if px < 0 else 0.22, 0.28 if px < 0 else 0.24, n=10, smooth=True)
        for a in (0, 2.1, 4.2):
            B.beam((px + sx - 0.1 + math.cos(a) * 0.2, sy - 0.45 + math.sin(a) * 0.2, cz + 0.04), (px + sx - 0.1, sy - 0.45, 1.76), 0.012, 0.012, tile="sw1", bevel=0.0)


# ------------------------------------------------------------------ roof and chimneys
def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, -XR, XR, ROOF_HW, ZE, PITCH, SLATE_T, SLATE_REF, row=1.0 / SLATE_ROWS, under="stone")
    C.frustum(B, "slate", (-XR, 0, ZR + 0.03), (XR, 0, ZR + 0.03), 0.13, 0.13, n=8, ref=(2.4, 0.6), smooth=True, rot=math.pi / 8)
    for sy in (-1, 1):                                              # the cornice under the eaves
        B.box("trim", (0, sy * (HD + 0.14), ZH - 0.1), (W + 0.3, 0.28, 0.2), bevel=0.012, orient="long", ref=(2.4, 0.5))
    for sx in (-1, 1):
        x = sx * (XR + 0.01)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.03), ZE - 0.05), (x, 0.0, ZR + 0.04), 0.06, 0.13, tile="trim", bevel=0.008)


SMOKES = []


def chimneys(B):
    """A brick stack with two clay pots on the peak of each end gable, flush with the gable face."""
    for sx in (-1, 1):
        xc = sx * (HW - 0.3)
        z0 = ZH + 0.7
        B.box("brick", (xc, 0, (z0 + STACK_TOP) / 2), (0.62, 1.1, STACK_TOP - z0), bevel=0.012, orient="long", ref=BRICK_REF)
        B.box("stone", (xc, 0, STACK_TOP - 0.12), (0.76, 1.24, 0.1), bevel=0.012, ref=0.8)
        B.box("stone", (xc, 0, STACK_TOP + 0.02), (0.72, 1.2, 0.1), bevel=0.012, ref=0.8)
        for sy in (-1, 1):
            C.frustum(B, "sw5", (xc, sy * 0.26, STACK_TOP + 0.07), (xc, sy * 0.26, STACK_TOP + 0.32), 0.15, 0.12, n=8, smooth=True)
            C.frustum(B, "sw5", (xc, sy * 0.26, STACK_TOP + 0.32), (xc, sy * 0.26, STACK_TOP + 0.46), 0.12, 0.16, n=8, smooth=True)
            B.box("sw0", (xc, sy * 0.26, STACK_TOP + 0.47), (0.2, 0.2, 0.02))
        SMOKES.append((sx, Vector((xc, 0.0, STACK_TOP + 0.58))))


def cobbles(B):
    """Cobbles round the house and through the passage, with a ragged edge fading to earth."""
    x0, x1, y0, y1 = -HW - 2.6, HW + 2.6, -HD - 4.4, HD + 4.0
    step = 2.3
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    u0, v0, u1, v1 = bh.tile_uv_rect("ground")
    ref = 3.0
    for i in range(nx):
        for j in range(ny):
            xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            ya, yb = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny

            def at(x, y):
                edge = x in (x0, x1) or y in (y0, y1)
                k = rng.uniform(0.0, 0.7) if edge else 0.0
                return Vector((x - math.copysign(k, x - (x0 + x1) / 2) * (x in (x0, x1)), y - math.copysign(k, y - (y0 + y1) / 2) * (y in (y0, y1)), 0.015))
            vs = [at(xa, ya), at(xb, ya), at(xb, yb), at(xa, yb)]
            if all(abs(v.x) < HW and abs(v.y) < HD for v in vs):
                continue
            f = B.quad([B.bm.verts.new(v) for v in vs], (0, 0, 1))
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, (yb - ya) / ref * 2)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + min(fw, (l.vert.co.x - xa) / ref)) * (u1 - u0), v0 + (ov + min(fh, (l.vert.co.y - ya) / ref * 2)) * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]


def build():
    B = C.Builder()
    cobbles(B)
    walls(B)
    windows(B)
    door(B)
    bay(B)
    goods(B)
    roof(B)
    chimneys(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("brick", "slate", "stone")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["brick"]:
        damp = (1 - bh._sm(0.1, 1.0, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["brick"], 0.9 * damp + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        m = max(0.0, bh.vnoise3(p, 0.25) * 1.4 - 0.55) * (1 - bh._sm(0.1, 0.6, p.z))
        rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.05 * m), rgb[2] * (1 - 0.4 * m))
        if abs(p.x) > HW - 1.0 and p.z > ZR - 0.4:                                    # soot on the stacks
            so = min(1.0, bh._sm(STACK_TOP - 1.2, STACK_TOP, p.z) + 0.3 * bh.vnoise3(p, 0.2))
            k_ = 1 - 0.75 * so
            rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
        if p.z < 1.9 and abs(p.x) < ARCH_R and abs(p.y) < HD:                          # the passage is dark and damp
            rgb = to_dark(rgb, DK["brick"], 0.5)
    elif kd in (K["stone"], K["trim"]):
        damp = (1 - bh._sm(0.0, 0.7, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["stone"], 0.7 * damp + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
    elif kd == K["slate"]:
        if n.z > 0.2 and n.y > 0.2:                                                   # the north (modelled +y) slope: moss
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.55)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.05 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["slate"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "trading-house-brick.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "brick": lambda h, w: C.tex_brick(h, w, PAL["brick"]),
        "slate": lambda h, w: C.tex_slate(h, w, PAL["slate"], rows=SLATE_ROWS),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "trim": lambda h, w: C.swatch_cell("plaster", h, w, PAL["stone"]["light"]),
        "burlap": lambda h, w: C.tint(C.tex_burlap(h, w), (0.72, 0.64, 0.48)),
        "chest": lambda h, w: C.swatch_cell("timber", h, w, (0.34, 0.23, 0.14)),
        "ground": lambda h, w: C.tint(C.tex_paving(h, w), PAL["ground"]["base"]),
    })
    B = build()
    markers = []
    for sx, p in SMOKES:
        markers.append(("smoke_point" if sx > 0 else "smoke_point_2", tuple(p)))

    def weather_only(b):
        C.weather(b, extra, ground=0.3)
    tris = C.export(B, out, arr, weather_only, markers=markers)
    print("TRADING_TRIANGLES", tris)
    print("TRADING_BYTES", os.path.getsize(out))
    print("TRADING_OUT", out)


if __name__ == "__main__":
    main()
