"""The Butcher (building id "butcher", model id "butcher-plaster"), built to its look sheet and spec: docs/art/sheets/butcher.png and butcher.md.

    blender --background --python tools/blender/build_butcher.py -- [--out PATH]

A small one-storey shop, 3.6 m across the gables and 4.6 m long: whitewashed plaster walls in a dark timber frame, under cool grey
slate at 38 degrees with a red clay ridge cap, the ridge running front to back. One squat stone stack up the middle of the back
gable, a clay pot on top, standing above the ridge, with a little smoke. On the front gable a plank door standing open on a
flagstone step, a few flagstones off it; over the door a short slate pentice roof on two brackets; a timber rail with three iron
hooks each side under it, a ham on one hook and sausages on another; a round chopping block on short legs with a cleaver to the
left; a long low timber salting trough heaped with salt to the right. Right side: one wide window with its timber shutter propped
open, no glass, and a timber frame near the back corner with a hide stretched to dry. Back gable: the stack, and one small
shuttered vent beside it.

Slip in the sheet, fixed as the spec says: the side view puts the chimney on the ridge just back of the middle; it is on the back
gable, as the front and back views and the card have it.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is
the front (glTF +z); the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [3.6, 4.6].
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

bh.rng.seed(191)
rng = bh.rng

W, D = 4.6, 3.6
HW, HD = W / 2, D / 2
ZH = 2.5
PITCH = 0.781                       # 38 degrees
EAVE = 0.5
GABLE = 0.35
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
SLATE_T = 0.09
ZR = ZA + SLATE_T * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
OPEN_HALF, OPEN_H = 0.5, 2.0
SLATE_ROWS = 14
SLATE_REF = 2.4

TILES = {
    "plaster": (0, 256, 256, 512),
    "slate": (256, 256, 512, 512),
    "wood": (256, 128, 512, 256),
    "stone": (0, 128, 256, 256),
    "flags": (0, 0, 256, 128),
}
PAL = C.palette("butcher")
SWATCHES = [
    (0.035, 0.028, 0.025),    # 0 dark: the open doorway, the unglazed window, the vent
    (0.15, 0.15, 0.17),       # 1 iron: hooks, hinges, straps
    PAL["ridge"]["base"],     # 2 red clay: the ridge cap, the chimney pot
    (0.50, 0.24, 0.17),       # 3 ham (no palette entry: judged by eye from the sheet)
    (0.42, 0.16, 0.11),       # 4 sausages
    (0.86, 0.85, 0.80),       # 5 salt
    (0.52, 0.30, 0.22),       # 6 the stretched hide
    (0.50, 0.50, 0.52),       # 7 the cleaver's steel
]
SMOKE = None
CH_X0, CH_X1 = HW + 0.02, HW + 0.62
CH_TOP = ZR + 0.6


# ------------------------------------------------------------------ walls and frame
def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "plaster", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0.0, ZH, (0, sy, 0), ref=2.4, du=1.2, dv=1.2)
    # back gable: plaster up to the peak
    C.panel_wall(B, "plaster", (HW, -HD, 0), (HW, HD, 0), 0.0, ZH + 0.001, (1, 0, 0), ref=2.4, du=1.0, dv=1.2)
    C.panel_wall(B, "plaster", (HW, -HD, 0), (HW, HD, 0), ZH, 0, (1, 0, 0), ref=2.4, du=HD / 2, top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    # front gable: the open door's reveal
    x = -HW
    for y0, y1 in ((-HD, -OPEN_HALF), (OPEN_HALF, HD)):
        C.panel_wall(B, "plaster", (x, y0, 0), (x, y1, 0), 0, ZH + 0.001, (-1, 0, 0), ref=2.4, du=0.9, dv=1.2)
        C.panel_wall(B, "plaster", (x, y0, 0), (x, y1, 0), ZH, 0, (-1, 0, 0), ref=2.4, du=0.9, top_fn=lambda u, y0=y0, y1=y1: peak_y(y0 + (y1 - y0) * u))
    C.panel_wall(B, "plaster", (x, -OPEN_HALF, 0), (x, OPEN_HALF, 0), OPEN_H, ZH + 0.001, (-1, 0, 0), ref=2.4, du=1.0, dv=0.5)
    C.panel_wall(B, "plaster", (x, -OPEN_HALF, 0), (x, OPEN_HALF, 0), ZH, 0, (-1, 0, 0), ref=2.4, du=1.0, top_fn=lambda u: peak_y(-OPEN_HALF + 2 * OPEN_HALF * u))
    depth = 1.0
    xb = -HW + depth
    for sy in (-1, 1):
        B.assign([B.quad([B.bm.verts.new((-HW, sy * OPEN_HALF, 0.05)), B.bm.verts.new((xb, sy * OPEN_HALF, 0.05)), B.bm.verts.new((xb, sy * OPEN_HALF, OPEN_H)), B.bm.verts.new((-HW, sy * OPEN_HALF, OPEN_H))], (0, -sy, 0))], "sw0")
    B.assign([B.quad([B.bm.verts.new((-HW, -OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, -OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, OPEN_HALF, OPEN_H)), B.bm.verts.new((-HW, OPEN_HALF, OPEN_H))], (0, 0, -1))], "sw0")
    B.assign([B.quad([B.bm.verts.new((xb, -OPEN_HALF, 0.05)), B.bm.verts.new((xb, OPEN_HALF, 0.05)), B.bm.verts.new((xb, OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, -OPEN_HALF, OPEN_H))], (-1, 0, 0))], "sw0")
    B.assign([B.quad([B.bm.verts.new((-HW, -OPEN_HALF, 0.06)), B.bm.verts.new((xb, -OPEN_HALF, 0.06)), B.bm.verts.new((xb, OPEN_HALF, 0.06)), B.bm.verts.new((-HW, OPEN_HALF, 0.06))], (0, 0, 1))], "sw0")
    # the dark timber frame, standing proud of the plaster: corner posts, a low sill, the eaves plate, gable ties
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * (HW + 0.02), sy * (HD + 0.02), ZH / 2), (0.17, 0.17, ZH + 0.04), bevel=0.012, orient="long", ends=True)
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD + 0.03), ZH - 0.09), (W + 0.2, 0.09, 0.17), bevel=0.01, orient="long", ends=True)
        B.box("wood", (0, sy * (HD + 0.03), 0.1), (W + 0.2, 0.09, 0.2), bevel=0.01, orient="long", ends=True)
        # a mid post and a diagonal brace on each long wall
        for xx in (-1.0, 1.2):
            B.box("wood", (xx, sy * (HD + 0.03), ZH / 2), (0.12, 0.08, ZH), bevel=0.01, orient="long", ends=True)
    B.beam((-0.95, -(HD + 0.04), 0.4), (-0.1, -(HD + 0.04), ZH - 0.2), 0.08, 0.1, bevel=0.01)
    B.beam((1.25, HD + 0.04, 0.4), (0.4, HD + 0.04, ZH - 0.2), 0.08, 0.1, bevel=0.01)
    for sx in (-1, 1):
        B.box("wood", (sx * (HW + 0.03), 0, ZH - 0.09), (0.09, D + 0.2, 0.17), bevel=0.01, orient="long", ends=True)
        B.box("wood", (sx * (HW + 0.03), 0, 0.1), (0.09, D + 0.2, 0.2), bevel=0.01, orient="long", ends=True)
    for sy in (-1, 1):
        B.box("wood", (HW + 0.03, sy * 1.1, ZH / 2), (0.08, 0.12, ZH), bevel=0.01, orient="long", ends=True)
    B.box("wood", (-HW - 0.04, 0, OPEN_H + 0.1), (0.15, 2 * OPEN_HALF + 0.4, 0.2), bevel=0.01, orient="long", ends=True)       # the door's lintel
    for sy in (-1, 1):
        B.box("wood", (-HW - 0.04, sy * (OPEN_HALF + 0.08), OPEN_H / 2 + 0.05), (0.14, 0.16, OPEN_H + 0.1), bevel=0.01, orient="long", ends=True)


def door(B):
    """The plank door standing open on its hinge, on a flagstone step with a few flagstones leading off."""
    alpha = math.radians(100)
    sy = -1
    H = Vector((-HW - 0.06, sy * (OPEN_HALF + 0.02), 0.0))
    d = Vector((-math.sin(alpha), -sy * math.cos(alpha), 0.0))
    n = Vector((-d.y, d.x, 0.0))
    if n.x > 0:
        n = -n
    rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
    L, h = 2 * OPEN_HALF + 0.04, OPEN_H - 0.05
    for i in range(4):
        B.box("wood", H + d * ((i + 0.5) * L / 4) + Vector((0, 0, 0.08 + h / 2)), (L / 4 - 0.012, 0.05, h), rotm=rot, bevel=0.008, orient="long", ref=1.0)
    for z in (0.35, h - 0.3):
        B.box("wood", H + d * (L / 2) + n * 0.045 + Vector((0, 0, 0.08 + z)), (L, 0.04, 0.12), rotm=rot, bevel=0.008, orient="long", ref=1.0)
    B.beam(H + d * 0.08 + n * 0.045 + Vector((0, 0, 0.45)), H + d * (L - 0.08) + n * 0.045 + Vector((0, 0, h - 0.3)), 0.04, 0.11, bevel=0.008)
    for z in (0.5, h - 0.35):
        B.box("sw1", H + d * (L * 0.35) + n * 0.07 + Vector((0, 0, 0.08 + z)), (L * 0.7, 0.015, 0.07), rotm=rot)
    # the step (stained darker by weathering) and a few flagstones off it, all inside the plot
    B.box("flags", (-HW - 0.3, 0, 0.06), (0.6, 1.5, 0.12), bevel=0.015, edges="vtop", ref=(1.0, 1.0), jitter=0.004)
    for xx, yy, a, b in ((-HW - 0.7, 0.35, 0.34, 0.5), (-HW - 0.74, -0.3, 0.3, 0.45)):
        B.box("flags", (xx, yy, 0.03), (a, b, 0.06), bevel=0.01, edges="vtop", ref=(0.8, 0.8), jitter=0.004)


def pentice(B):
    """A short slate pentice roof on two brackets over the door, with the hook rails under it."""
    th = math.radians(-20)
    rot = Matrix.Rotation(th, 3, "Y")
    B.box("slate", (-HW - 0.42, 0, 2.7), (0.95, 1.9, 0.07), rotm=rot, ref=1.0)
    B.box("wood", (-HW - 0.84, 0, 2.58), (0.05, 1.9, 0.1), bevel=0.008, orient="long", ref=0.5)
    for sy in (-1, 1):
        B.beam((-HW - 0.06, sy * 0.85, 2.25), (-HW - 0.62, sy * 0.85, 2.62), 0.07, 0.07, bevel=0.01)
        B.box("wood", (-HW - 0.05, sy * 0.85, 2.4), (0.1, 0.1, 0.3), bevel=0.008, orient="long", ref=0.4)
    # the rail with three iron hooks, a ham on one, sausages on another
    for sy in (-1, 1):
        B.box("wood", (-HW - 0.12, sy * 1.22, 1.65), (0.1, 0.95, 0.09), bevel=0.008, orient="long", ref=0.6)
        for k in range(3):
            y = sy * (0.85 + k * 0.33)
            B.box("sw1", (-HW - 0.2, y, 1.58), (0.1, 0.02, 0.02))
            B.box("sw1", (-HW - 0.24, y, 1.53), (0.02, 0.02, 0.1))
    C.sphere(B, "sw3", (-HW - 0.24, 1.18, 1.18), (0.12, 0.15, 0.22), seg=10, rings=6)                 # the ham, left of the door
    B.box("sw3", (-HW - 0.24, 1.18, 1.42), (0.03, 0.03, 0.14))
    for k, yy in enumerate((-1.18, -0.85)):
        for j in range(3):
            C.sphere(B, "sw4", (-HW - 0.24, yy, 1.46 - j * 0.15), (0.045, 0.045, 0.085), seg=8, rings=4)
        B.box("sw4", (-HW - 0.24, yy, 1.35), (0.02, 0.02, 0.4))


def windows(B):
    """The right side: one wide window, its timber shutter propped open on the right of it, no glass. Then the vent on the back gable."""
    cx, zc, w, h = 0.1, 1.3, 1.0, 0.75
    B.box("sw0", (cx, -(HD + 0.015), zc), (w, 0.03, h))
    B.box("wood", (cx, -(HD + 0.05), zc), (w + 0.3, 0.1, 0.1), bevel=0.01, orient="long", ref=0.5)
    for sx in (-1, 1):
        B.box("wood", (cx + sx * (w / 2 + 0.08), -(HD + 0.05), zc), (0.12, 0.1, h + 0.25), bevel=0.01, orient="long", ref=0.5)
    B.box("wood", (cx, -(HD + 0.05), zc + h / 2 + 0.1), (w + 0.35, 0.12, 0.12), bevel=0.01, orient="long", ref=0.5)
    B.box("wood", (cx, -(HD + 0.07), zc - h / 2 - 0.1), (w + 0.4, 0.16, 0.08), bevel=0.01, orient="long", ref=0.5)
    # the shutter: a leaf with two ledges and a brace, swung open flat against the wall to the right of the window
    sxc = cx + w / 2 + 0.48
    for i in range(3):
        B.box("wood", (sxc + (i - 1) * 0.19, -(HD + 0.1), zc), (0.18, 0.04, h + 0.1), bevel=0.006, orient="long", ref=0.5)
    for z in (zc - 0.25, zc + 0.25):
        B.box("wood", (sxc, -(HD + 0.135), z), (0.56, 0.03, 0.08), bevel=0.006, ref=0.4)
    B.beam((sxc - 0.25, -(HD + 0.15), zc - 0.28), (sxc + 0.25, -(HD + 0.15), zc + 0.28), 0.03, 0.07, bevel=0.005)
    # the back gable's small shuttered vent beside the stack
    B.box("wood", (HW + 0.025, 1.0, 2.95), (0.06, 0.4, 0.42), bevel=0.006, ref=0.4)
    for k in range(2):
        B.box("wood", (HW + 0.06, 1.0 + (k - 0.5) * 0.19, 2.95), (0.03, 0.18, 0.36), bevel=0.004, ref=0.3)
    B.box("sw0", (HW + 0.005, 1.0, 2.95), (0.02, 0.3, 0.3))


# ------------------------------------------------------------------ roof: slate, a red clay ridge cap
def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, -XR, XR, ROOF_HW, ZE, PITCH, SLATE_T, SLATE_REF, row=1.0 / SLATE_ROWS, under="wood", du=1.3, dv=1.7)
    n = int(2 * XR / 0.32)
    for i in range(n):
        xa = -XR + 2 * XR * i / n
        xb = -XR + 2 * XR * (i + 1) / n
        r = 0.13 if i % 2 else 0.125
        C.frustum(B, "sw2", (xa, 0, ZR + 0.04), (xb + 0.01, 0, ZR + 0.04), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):
        x = sx * (XR + 0.02)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.07), ZE - 0.12 - 0.07 * PITCH), (x, 0.0, ZR + 0.06), 0.06, 0.2, bevel=0.01)
        B.box("wood", (x, 0, ZR + 0.12), (0.1, 0.12, 0.17), bevel=0.01, ref=0.5)
    for sy in (-1, 1):
        for x in np.linspace(-HW + 0.3, HW - 0.3, 5):
            B.box("wood", (x, sy * (ROOF_HW - 0.22), ZE + 0.02), (0.08, 0.5, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)


def chimney(B):
    """A squat stone stack up the middle of the back gable, standing above the ridge, a clay pot and a little smoke."""
    global SMOKE
    cx = (CH_X0 + CH_X1) / 2
    B.box("stone", (cx, 0, CH_TOP / 2), (CH_X1 - CH_X0, 0.84, CH_TOP), bevel=0.025, edges="vtop", ref=(1.0, 1.0), jitter=0.006)
    for sy in (-1, 1):
        B.box("stone", (cx, sy * 0.44, 0.1), (CH_X1 - CH_X0 + 0.12, 0.1, 0.2), bevel=0.015, ref=0.5)
    B.box("stone", (cx, 0, CH_TOP + 0.04), (CH_X1 - CH_X0 + 0.14, 0.98, 0.1), bevel=0.02, ref=0.6)              # the cap
    B.box("stone", (cx, 0, CH_TOP + 0.1), (CH_X1 - CH_X0 - 0.12, 0.7, 0.06), bevel=0.012, ref=0.5)
    C.frustum(B, "sw2", (cx, 0, CH_TOP + 0.12), (cx, 0, CH_TOP + 0.4), 0.17, 0.13, n=10, ref=(0.5, 0.5), smooth=True)  # the clay pot
    C.frustum(B, "sw2", (cx, 0, CH_TOP + 0.4), (cx, 0, CH_TOP + 0.44), 0.18, 0.18, n=10, ref=(0.5, 0.2), caps=(True, False))
    C.frustum(B, "sw0", (cx, 0, CH_TOP + 0.435), (cx, 0, CH_TOP + 0.44), 0.11, 0.11, n=10, caps=(True, True))
    SMOKE = Vector((cx, 0.0, CH_TOP + 0.5))


# ------------------------------------------------------------------ the butcher's gear
def gear(B):
    # a round chopping block on short legs, a cleaver stuck in it, to the left of the door (modelled +y)
    bx, by = -HW - 0.55, 1.15
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        B.beam((bx + math.cos(a) * 0.3, by + math.sin(a) * 0.3, 0.0), (bx + math.cos(a) * 0.2, by + math.sin(a) * 0.2, 0.42), 0.07, 0.08, bevel=0.0)
    C.frustum(B, "wood", (bx, by, 0.4), (bx, by, 0.7), 0.3, 0.3, n=14, ref=(0.8, 0.5))
    B.box("sw7", (bx + 0.05, by + 0.06, 0.8), (0.22, 0.015, 0.14), rotm=Matrix.Rotation(0.4, 3, "Z"))
    B.box("wood", (bx + 0.18, by + 0.1, 0.8), (0.14, 0.03, 0.03), rotm=Matrix.Rotation(0.4, 3, "Z"))
    # a long low timber salting trough heaped with salt, to the right (modelled -y)
    tx, ty = -HW - 0.55, -1.35
    for sy in (-1, 1):
        for sx in (-1, 1):
            B.box("wood", (tx + sx * 0.18, ty + sy * 0.55, 0.14), (0.07, 0.07, 0.28), ref=0.3)
    B.box("wood", (tx, ty, 0.33), (0.5, 1.35, 0.06), bevel=0.01, ref=0.7)
    for sx in (-1, 1):
        B.box("wood", (tx + sx * 0.25, ty, 0.46), (0.05, 1.35, 0.22), bevel=0.01, orient="long", ref=0.6)
    for sy in (-1, 1):
        B.box("wood", (tx, ty + sy * 0.675, 0.46), (0.5, 0.05, 0.22), bevel=0.01, ref=0.6)
    C.sphere(B, "sw5", (tx, ty, 0.5), (0.22, 0.6, 0.16), seg=10, rings=5, smooth=False)
    # the hide stretched on a timber frame near the back corner of the right side (modelled -y)
    hx0, hx1 = HW - 1.9, HW - 0.4
    hy = -(HD + 0.5)
    for xx in (hx0, hx1):
        B.box("wood", (xx, hy, 1.0), (0.09, 0.09, 2.0), bevel=0.01, orient="long", ends=True)
    for z in (0.35, 1.8):
        B.box("wood", ((hx0 + hx1) / 2, hy, z), (hx1 - hx0, 0.07, 0.07), bevel=0.01, orient="long", ends=True)
    B.box("sw6", ((hx0 + hx1) / 2, hy - 0.01, 1.1), (hx1 - hx0 - 0.15, 0.015, 1.3), jitter=0.01)
    for xx in (hx0 + 0.12, hx1 - 0.12):
        for z in (0.5, 1.7):
            B.box("wood", (xx, hy - 0.01, z), (0.02, 0.02, 0.1))
    for xx in (hx0, hx1):                                                      # struts back to the wall
        B.beam((xx, hy, 1.7), (xx, -HD - 0.02, 1.35), 0.05, 0.06, bevel=0.005)


def build():
    B = C.Builder()
    walls(B)
    door(B)
    pentice(B)
    windows(B)
    roof(B)
    chimney(B)
    gear(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("plaster", "slate", "stone", "timber")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["plaster"]:
        damp = (1 - bh._sm(0.1, 0.9, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["plaster"], 0.9 * damp + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        if p.x > HW - 0.1 and abs(p.y) < 1.2 and p.z > 1.0:                  # soot streaks on the back gable round the stack
            so = (1 - min(1.0, abs(p.y) / 1.2)) * (0.5 + 0.5 * bh.vnoise3(Vector((p.y * 4, 0, p.z)), 0.3))
            rgb = to_dark(rgb, DK["plaster"], 0.5 * so)
    elif kd == K["slate"]:
        if n.z > 0.2 and n.y > 0.2:                                           # the north (modelled +y) slope: moss
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.06 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["slate"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.35 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
        if p.x < -HW - 0.3 and 0.2 < p.z < 0.8:                               # the block and the trough, stained
            rgb = to_dark(rgb, DK["timber"], 0.35)
    elif kd == K["stone"]:
        damp = (1 - bh._sm(0.0, 0.8, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.3 * bh.vnoise3(p, 0.3))
        so = bh._sm(CH_TOP - 1.4, CH_TOP, p.z) + 0.3 * bh.vnoise3(p, 0.2)     # soot under the cap, strongest at the top
        rgb = to_dark(rgb, DK["stone"], 0.75 * min(1.0, so))
    elif kd == K["flags"]:
        rgb = to_dark(rgb, DK["stone"], 0.45 + 0.3 * bh.vnoise3(p, 0.3))     # the step, stained darker
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "butcher-plaster.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "plaster": lambda h, w: C.swatch_cell("plaster", h, w, PAL["plaster"]["base"]),
        "slate": lambda h, w: C.tex_slate(h, w, PAL["slate"], rows=SLATE_ROWS),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "flags": lambda h, w: C.tex_slabs(h, w, PAL["stone"], rows=3, seed=472),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("BUTCHER_TRIANGLES", tris)
    print("BUTCHER_BYTES", os.path.getsize(out))
    print("BUTCHER_OUT", out)


if __name__ == "__main__":
    main()
