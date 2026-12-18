"""The Inn (building id "inn", model id "inn-timber"), built to its look sheet and spec: docs/art/sheets/inn.png and inn.md.

    blender --background --python tools/blender/build_inn.py -- [--out PATH]

A two-storey timber-framed inn on a low stone plinth, 4.25 m across the gables and 6.3 m long: dark oak frame (posts, rails,
curved braces) with pale lime plaster between. Steep golden thatch at 48 degrees with a patterned ridge (crossed rods) and
straw cutout cards on the eaves. Oak plank door centred on the front gable, one stone step, a blank wooden sign hanging from
an iron bracket over it and a bench beside it; a small leaded window each side of it, one above it and a small one in the
peak. Three small leaded casements down and three up on each long side. An open timber stable lean-to against the back half
of the right long side, under its own lower thatch, with a plank horse trough in front. A tall stone chimney built against the
back gable from the ground, standing clear above the ridge (`smoke_point` on its cap), and one small upper window beside it.

The sheet's two slips are fixed as the spec says: the chimney stands against the back gable wall from the ground, and shows
above the ridge from the front.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable
is the front (glTF +z). Centred on the hall: `walls` is [gable width, length] = [4.25, 6.3], the built hall's. The stable is
on the right long side (modelled -Y), over x 1.0 to 3.05 of the hall's length.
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

bh.rng.seed(83)
rng = bh.rng

bh.W, bh.D = 6.3, 4.25
bh.HW, bh.HD = bh.W / 2, bh.D / 2
bh.WALL_Z0 = 0.40
bh.WALL_H = 5.3
bh.PITCH = 1.11                   # 48 degrees, steep thatch
bh.EAVE = 0.5
bh.GABLE = 0.35
bh.ROOF_HW = bh.HD + bh.EAVE
bh.ZE = bh.WALL_H - bh.EAVE * bh.PITCH
bh.ZA = bh.ZE + bh.ROOF_HW * bh.PITCH
bh.XL = bh.HW + bh.GABLE
W, D, HW, HD = bh.W, bh.D, bh.HW, bh.HD
Z0, ZH, PITCH, ZA, ZE, XL = bh.WALL_Z0, bh.WALL_H, bh.PITCH, bh.ZA, bh.ZE, bh.XL
FLOOR = 2.75                      # the floor beam between the storeys
ZR = ZA + bh.THATCH_T + 0.07 + 0.31       # top of the ridge roll
T = 0.12                          # the frame's timbers, standing this much proud of the plaster

TILES = {
    "plaster": (0, 256, 256, 512),
    "wood": (256, 256, 512, 512),
    "thatch": (0, 0, 256, 176),
    "door": (0, 176, 128, 256),
    "stone": (256, 128, 512, 256),
    "ground": (256, 40, 512, 128),
}
PAL = C.palette("inn")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: door recess, window dark
    (0.15, 0.15, 0.17),      # 1 iron: sign bracket, hinges
    (0.13, 0.16, 0.16),      # 2 leaded glass
    PAL["door"]["dark"],     # 3 door, a shade darker
]
bh.THATCH_DARK = np.array(PAL["thatch"]["dark"])
bh.THATCH_LIGHT = np.array(PAL["thatch"]["base"])
bh.THATCH_BLEACH = np.array(PAL["thatch"]["light"])

POSTS = [-HW, -1.5, 0.0, 1.5, HW]
WIN_X = [-2.3, -0.75, 0.75]                 # a window in each of the first three bays
STABLE_X0, STABLE_X1, STABLE_OUT = 1.0, 3.05, 1.5


# ------------------------------------------------------------------ walls and the frame
def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "plaster", (-HW, sy * HD, 0), (HW, sy * HD, 0), Z0, ZH, (0, sy, 0), ref=2.0, du=1.3, dv=1.2)
    for sx in (-1, 1):
        peak = lambda u: ZH + (HD - abs(-HD + 2 * HD * u)) * PITCH
        C.panel_wall(B, "plaster", (sx * HW, -HD, 0), (sx * HW, HD, 0), Z0, ZH + 0.001, (sx, 0, 0), ref=2.0, du=1.1, dv=1.2)
        C.panel_wall(B, "plaster", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=2.0, du=HD / 2, top_fn=peak)
    # a low stone plinth all round
    h = Z0 + 0.03
    for sy in (-1, 1):
        B.box("stone", (0, sy * (HD + 0.05), h / 2), (W + 0.3, 0.3, h), bevel=0.03, edges="vtop", ref=(2.6, 0.5), jitter=0.004)
    for sx in (-1, 1):
        B.box("stone", (sx * (HW + 0.05), 0, h / 2), (0.3, D - 0.2, h), bevel=0.03, edges="vtop", ref=(2.0, 0.5), jitter=0.004)


def frame(B):
    """The dark oak frame: posts, sill, floor and plate rails, and curved braces, on all four walls; the gables' rafters."""
    for sy in (-1, 1):
        y = sy * (HD + 0.04)
        for z in (Z0 + 0.07, FLOOR, ZH - 0.07):
            B.box("wood", (0, y, z), (W + 0.3, T, 0.16 if z == FLOOR else 0.13), bevel=0.012, orient="long", ends=True, ref=1.0)
        for x in POSTS:
            B.box("wood", (x, y, (Z0 + ZH) / 2), (0.15, T, ZH - Z0), bevel=0.012, orient="long", ends=True, ref=1.0)
        for x, d in ((-HW, 1), (HW, -1), (0.0, 1), (0.0, -1)):                       # curved braces up to the plate and down to the sill
            C.curved_brace(B, (x, y, ZH - 1.0), (x + d * 0.75, y, ZH - 0.08), (0, 0, 1) if d > 0 else (0, 0, -1), 0.1, depth=T, width=0.1)
        for x, d in ((-HW, 1), (HW, -1)):
            C.curved_brace(B, (x, y, FLOOR - 0.08), (x + d * 0.7, y, FLOOR - 0.95), (0, 0, 1) if d > 0 else (0, 0, -1), 0.1, depth=T, width=0.1)
    for sx in (-1, 1):
        x = sx * (HW + 0.04)
        for z in (Z0 + 0.07, FLOOR):
            B.box("wood", (x, 0, z), (T, D + 0.3, 0.16 if z == FLOOR else 0.13), bevel=0.012, orient="long", ends=True, ref=1.0)
        for y in (-HD, -0.78, 0.78, HD):
            B.box("wood", (x, y, (Z0 + FLOOR) / 2), (T, 0.15, FLOOR - Z0), bevel=0.012, orient="long", ends=True, ref=1.0)
        for y in (-HD, 0.0, HD):
            B.box("wood", (x, y, (FLOOR + ZH) / 2), (T, 0.15, ZH - FLOOR), bevel=0.012, orient="long", ends=True, ref=1.0)
        B.box("wood", (x, 0, ZH - 0.07), (T, D + 0.3, 0.13), bevel=0.012, orient="long", ends=True, ref=1.0)
        for sy in (-1, 1):                                                        # the gable's rafters and collar, and braces
            B.beam((x, sy * (HD + 0.03), ZH - 0.05), (x, 0.0, ZA - 0.05), T, 0.15, bevel=0.012)
            C.curved_brace(B, (x, sy * HD, FLOOR + 0.05), (x, sy * (HD - 0.75), FLOOR + 0.95), (0, 0, 1), 0.1 * sy, depth=T, width=0.1)
        B.box("wood", (x, 0, ZH + 0.95), (T, 1.6, 0.13), bevel=0.012, orient="long", ends=True, ref=1.0)
        B.box("wood", (x, 0, (ZH + ZA) / 2), (T, 0.13, ZA - ZH), bevel=0.012, orient="long", ref=1.0)


def windows(B):
    for sy in (-1, 1):
        for x in WIN_X:
            bh.window(B, x, sy, 1.6, shutters=False)
            bh.window(B, x, sy, 3.95, shutters=False)
    # the front gable: a window each side of the door, one above it, a small one in the peak (built on the -Y wall, carried round)
    before = set(B.bm.faces)
    for cx in (-1.3, 1.3):
        bh.window(B, cx, -1, 1.6, shutters=False)
    bh.window(B, 0.0, -1, 3.95, shutters=False)
    moved = {v for f in B.bm.faces if f not in before for v in f.verts}
    bmesh.ops.transform(B.bm, matrix=bh.door_to_gable(), verts=list(moved))
    before = set(B.bm.faces)
    bh.window(B, -1.25, 1, 3.95, shutters=False)                    # the back gable: one small upper window beside the chimney
    moved = {v for f in B.bm.faces if f not in before for v in f.verts}
    bmesh.ops.transform(B.bm, matrix=bh.window_to_back_gable(), verts=list(moved))


def door(B):
    """The oak plank door centred on the front gable with a stone step, a bench beside it and the hanging sign."""
    before = set(B.bm.faces)
    yc = -(HD + 0.03)
    B.box("sw0", (0, -HD - 0.005, Z0 + 1.0), (0.96, 0.04, 2.0))
    for i in range(4):
        x = -0.3375 + i * 0.225
        B.box("door", (x, yc, Z0 + 0.98), (0.215, 0.07, 1.94), bevel=0.01, orient="long", ref=1.0)
    for z in (0.45, 1.5):
        B.box("sw1", (0, yc - 0.045, Z0 + z), (0.84, 0.02, 0.08))
    B.box("sw1", (0.33, yc - 0.05, Z0 + 1.0), (0.05, 0.03, 0.16))
    for sx in (-1, 1):
        B.box("wood", (sx * 0.54, yc - 0.01, Z0 + 1.05), (0.15, 0.13, 2.1), bevel=0.015, orient="long", ends=True)
    B.box("wood", (0, yc - 0.01, Z0 + 2.12), (1.3, 0.13, 0.16), bevel=0.015, orient="long", ends=True)
    B.box("stone", (0, -(HD + 0.35), 0.1), (1.3, 0.55, 0.2), bevel=0.03, edges="vtop", ref=0.6, jitter=0.005)
    moved = {v for f in B.bm.faces if f not in before for v in f.verts}
    bmesh.ops.transform(B.bm, matrix=bh.door_to_gable(), verts=list(moved))
    # the iron bracket and the blank wooden sign, hung flat to the front above the door
    xf = -HW - 0.4
    B.box("sw1", (xf, 0, 3.4), (0.05, 1.25, 0.05))
    for sy in (-1, 1):
        B.beam((-HW - 0.02, sy * 0.45, 3.1), (xf, sy * 0.55, 3.38), 0.04, 0.04, tile="sw1", bevel=0.0)
        B.box("sw1", (xf, sy * 0.52, 3.2), (0.015, 0.015, 0.34))
    B.box("door", (xf, 0, 2.95), (0.05, 0.96, 0.52), bevel=0.01, orient="long", ref=1.0)
    for sy in (-1, 1):
        B.box("wood", (xf - 0.03, sy * 0.46, 2.95), (0.04, 0.05, 0.56), ref=0.5)
    B.box("wood", (xf - 0.03, 0, 3.2), (0.04, 0.96, 0.05), ref=0.5)
    B.box("wood", (xf - 0.03, 0, 2.7), (0.04, 0.96, 0.05), ref=0.5)
    # a bench beside the door (on its right, looking at the front)
    for dy in (-0.7, 0.7):
        B.box("wood", (-HW - 0.3, -1.55 + dy * 0.5, 0.22), (0.4, 0.07, 0.44), bevel=0.01, orient="long", ref=0.8)
    B.box("wood", (-HW - 0.3, -1.55, 0.46), (0.4, 1.3, 0.07), bevel=0.012, orient="long", ends=True, ref=1.0)
    B.box("wood", (-HW - 0.12, -1.55, 0.82), (0.06, 1.3, 0.35), bevel=0.01, orient="long", ref=1.0)


# ------------------------------------------------------------------ the stable lean-to
def stable(B):
    """An open timber stable under its own lower thatched lean-to, along the back half of the right (-Y) side, with a trough."""
    x0, x1 = STABLE_X0, STABLE_X1
    y_out = -(HD + STABLE_OUT + 0.12)
    z_hi, z_lo = 3.35, 2.3
    n = Vector((0, -(z_hi - z_lo), (-HD - y_out))).normalized()
    d_up = Vector((0, (-HD - y_out), (z_hi - z_lo))).normalized()

    def P(t, u):
        return Vector((x0 - 0.1 + (x1 - x0 + 0.2) * u, y_out * (1 - t) + (-HD) * t, z_lo + (z_hi - z_lo) * t))
    C.thatch_slab(B, P, n, d_up, 3, 5, T=0.2, step=0.02)
    B.assign([B.quad([B.bm.verts.new(P(0, 0)), B.bm.verts.new(P(0, 1)), B.bm.verts.new(P(1, 1)), B.bm.verts.new(P(1, 0))], -n)], "wood", ref=2.0)
    for u, sx in ((0, -1), (1, 1)):                                     # the closing faces at both ends of the slope
        e = [B.bm.verts.new(P(0, u)), B.bm.verts.new(P(1, u)), B.bm.verts.new(P(1, u) + n * 0.24), B.bm.verts.new(P(0, u) + n * 0.2)]
        B.assign([B.quad(e, (sx, 0, 0))], "thatch", ref=1.0)
    ye = y_out + 0.2
    for x in (x0 + 0.05, (x0 + x1) / 2, x1 - 0.05):                       # posts, and a plate across their tops
        B.box("wood", (x, ye, (z_lo - 0.12) / 2), (0.14, 0.14, z_lo - 0.12), bevel=0.012, orient="long", ends=True)
        B.box("wood", (x, ye, 0.05), (0.26, 0.26, 0.1), bevel=0.02, ref=0.6)
    B.box("wood", ((x0 + x1) / 2, ye, z_lo - 0.14), (x1 - x0 + 0.1, 0.16, 0.14), bevel=0.012, orient="long", ends=True)
    for x, s in ((x0 + 0.05, 1), (x1 - 0.05, -1)):
        B.beam((x, ye, z_lo - 0.65), (x + s * 0.0, ye + 0.55, z_lo - 0.15), 0.07, 0.09, bevel=0.008)
    B.box("wood", ((x0 + x1) / 2, ye, 0.95), (x1 - x0, 0.07, 0.1), bevel=0.008, orient="long", ends=True)       # a rail across the front
    for x in (x0 + 0.02, (x0 + x1) / 2, x1 - 0.02):                                                          # plank stall dividers
        B.box("wood", (x, -HD - 0.7, 0.55), (0.07, 1.4, 1.1), bevel=0.008, orient="long", ref=1.0)
    for x in np.linspace(x0 + 0.3, x1 - 0.3, 5):                                                              # the back boards of the stalls
        B.box("wood", (x, -HD - 0.04, 0.9), (0.18, 0.05, 1.7), bevel=0.008, orient="long", ref=1.0)
    for x in ((x0 + (x0 + x1) / 2) / 2, ((x0 + x1) / 2 + x1) / 2):                                         # a heap of hay in each stall
        C.sphere(B, "thatch", (x, -HD - 0.6, 0.3), (0.45, 0.5, 0.3), seg=8, rings=4, ref=0.8)
    # the plank horse trough in front
    cx, cy = 2.0, -(HD + STABLE_OUT + 0.75)
    B.box("wood", (cx, cy, 0.4), (1.5, 0.44, 0.07), ref=1.0)
    for sy in (-1, 1):
        B.box("wood", (cx, cy + sy * 0.2, 0.55), (1.5, 0.05, 0.32), bevel=0.006, orient="long", ref=1.0)
    for sx in (-1, 1):
        B.box("wood", (cx + sx * 0.72, cy, 0.55), (0.05, 0.44, 0.32), bevel=0.006, ref=1.0)
    for sx in (-1, 1):
        B.box("wood", (cx + sx * 0.55, cy, 0.19), (0.1, 0.4, 0.38), bevel=0.008, ref=0.8)


# ------------------------------------------------------------------ chimney and ridge
CH_TOP = ZR + 1.35
SMOKE = None


def chimney(B):
    """A tall stone chimney built against the middle of the back gable from the ground, narrowing in tiers, standing clear
    above the ridge, with a cap and a pot."""
    global SMOKE
    tiers = [(0.95, 0.95, 0.0, FLOOR + 0.2), (0.8, 0.75, FLOOR + 0.2, ZH + 0.1), (0.65, 0.6, ZH + 0.1, CH_TOP)]
    for d, hw, z0, z1 in tiers:
        B.box("stone", (HW + d / 2 - 0.02, 0, (z0 + z1) / 2), (d, 2 * hw, z1 - z0), bevel=0.03, edges="vtop", orient="long", ref=(1.2, 1.6))
    for d, hw, z in ((0.95, 0.95, FLOOR + 0.2), (0.8, 0.75, ZH + 0.1)):                  # the set-offs, a stone sloping shoulder each
        B.box("stone", (HW + d / 2 - 0.02, 0, z + 0.02), (d + 0.08, 2 * hw + 0.08, 0.1), bevel=0.02, ref=0.8)
    cx = HW + 0.3
    B.box("stone", (cx, 0, CH_TOP + 0.06), (0.86, 0.9, 0.14), bevel=0.03, ref=0.8)
    C.frustum(B, "stone", (cx, 0, CH_TOP + 0.13), (cx, 0, CH_TOP + 0.5), 0.2, 0.17, n=8, smooth=True)
    C.frustum(B, "stone", (cx, 0, CH_TOP + 0.5), (cx, 0, CH_TOP + 0.58), 0.17, 0.24, n=8, smooth=True)
    B.box("sw0", (cx, 0, CH_TOP + 0.59), (0.2, 0.2, 0.02))
    SMOKE = Vector((cx, 0.0, CH_TOP + 0.68))


def ridge_rods(B):
    """The patterned ridge: crossed rods along the roll and over each gable peak, and a row of straw spars between."""
    zr = ZA + bh.THATCH_T + 0.07 + 0.31 - 0.04
    n = int((2 * XL - 0.8) / 0.8)
    for i in range(n + 1):
        x = -XL + 0.4 + i * (2 * XL - 0.8) / n
        for s in (-1, 1):
            B.beam((x - 0.08 * s, -0.4 * s, zr - 0.15), (x + 0.08 * s, 0.3 * s, zr + 0.4), 0.035, 0.035, bevel=0.0)
    for sx in (-1, 1):
        for s in (-1, 1):
            B.beam((sx * (XL + 0.04), -0.42 * s, zr - 0.2), (sx * (XL + 0.04), 0.32 * s, zr + 0.5), 0.05, 0.05, bevel=0.0)


def ground(B):
    x0, x1, y0, y1 = -HW - 2.0, HW + 2.2, -HD - 3.0, HD + 2.0
    step = 1.8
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
    frame(B)
    windows(B)
    door(B)
    stable(B)
    chimney(B)
    bh.GAP = None
    bh.thatch(B)
    ridge_rods(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("plaster", "thatch", "timber", "stone")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["plaster"]:                                  # rising damp at the foot, shade under the eaves, soot beside the chimney
        wd = (1 - bh._sm(0.4, 1.4, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["plaster"], 0.9 * wd + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z * 0.6)), 0.6))
        rgb = to_dark(rgb, DK["plaster"], 0.5 * bh._sm(ZH - 0.5, ZH, p.z))
        if p.x > HW - 0.1 and abs(p.y) < 1.4 and p.z > 1.0:
            rgb = to_dark(rgb, DK["plaster"], 1.0 * (1 - abs(p.y) / 1.4) * (0.5 + 0.5 * bh.vnoise3(Vector((p.y * 3, 0, p.z * 0.5)), 0.4)))
    elif kd in (K["wood"], K["door"]):
        rgb = to_dark(rgb, DK["timber"], 0.2 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.3, 1.0, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    elif kd == K["stone"]:
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.4) * (1 - bh._sm(0.1, 1.0, p.z))
        rgb = to_dark(rgb, DK["stone"], 0.7 * m + 0.25 * bh.vnoise3(p, 0.35))
        if p.x > HW - 0.1 and p.z > ZR - 1.0:                # soot on the stack, strongest at the top
            streak = bh.vnoise3(Vector((p.x * 3, p.y * 3, p.z * 0.7)), 0.45)
            so = min(1.0, bh._sm(CH_TOP - 2.0, CH_TOP - 0.2, p.z) * (0.6 + 0.7 * streak) + bh._sm(CH_TOP - 0.6, CH_TOP, p.z))
            k_ = 1 - 0.8 * so
            rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
    elif kd in (K["thatch"], 7):
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["thatch"], 1.0)
        elif kd == K["thatch"] and n.y > 0.3 and n.z > 0.2:                      # the north (modelled +y) slope: a little moss and age
            m = max(0.0, bh.vnoise3(p, 0.8) * 1.5 - 0.7) * 0.6
            rgb = (rgb[0] * (1 - 0.2 * m), rgb[1] * (1 - 0.02 * m), rgb[2] * (1 - 0.35 * m))
        if p.x > HW - 0.9 and kd == K["thatch"] and abs(p.y) < 1.6:              # smoke-darkened thatch round the chimney
            rgb = to_dark(rgb, DK["thatch"], 0.7 * bh._sm(HW - 0.9, HW + 0.2, p.x))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "inn-timber.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "plaster": lambda h, w: C.swatch_cell("plaster", h, w, PAL["plaster"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "thatch": lambda h, w: C.swatch_cell("thatch", h, w, PAL["thatch"]["base"]),
        "door": lambda h, w: C.swatch_cell("timber", h, w, PAL["door"]["base"]),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))], straw=True)
    print("INN_TRIANGLES", tris)
    print("INN_BYTES", os.path.getsize(out))
    print("INN_OUT", out)


if __name__ == "__main__":
    main()
