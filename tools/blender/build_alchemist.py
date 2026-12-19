"""The Alchemist (building id "alchemist", model id "alchemist-stone"), built to its look sheet and spec:
docs/art/sheets/alchemist.png and alchemist.md.

    blender --background --python tools/blender/build_alchemist.py -- [--out PATH]

A narrow, tall house of two storeys and an attic, 3.2 m across the gables and 4.4 m long, in grey rubble stone with pale dressed
corners, the ridge running front to back, under cool grey slate at 40 degrees with a clay ridge cap. A stack of four open-ended
clay pots on a short stone base stands on the peak of the back gable (`smoke_point` on the top pot), the pots stained dark and a
little green round their mouths. Front gable: an iron-studded plank door, centred, on a stone step; a glazed oriel jettied out
over the door on two timber brackets, with a slate hood and a copper alembic and a retort in the glass; one small attic window
above it; a stone mortar on a block left of the door, a covered clay crock right of it. Right side: two small-paned windows on each
floor, upper over lower, and a long low board-edged bed of tall strange-leaved plants along the foot of the wall. Back: the pot
chimney, one small window on each floor.

Slips in the sheet, as the spec says: the pot chimney is on the back gable peak in every view; the crock stands right of the door.
"A touch crooked" is carried only by the uneven rubble, the jittered boxes and the leaning plants: the walls stand true so the
model keeps the built hall's size.

Modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [3.2, 4.4].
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

bh.rng.seed(911)
rng = bh.rng

L, D = 4.4, 3.2
HW, HD = L / 2, D / 2
ZH = 4.8
PITCH = 0.839                      # 40 degrees
EAVE, GABLE = 0.4, 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
ST = 0.07
ZR = ZA + ST * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
SLATE_ROWS, SLATE_REF = 14, 2.4
STEP_H = 0.12
DOOR_HALF, DOOR_H = 0.45, 2.0
WINDOWS = []

TILES = {
    "rubble": (0, 256, 256, 512),
    "slate": (256, 256, 512, 512),
    "dress": (0, 0, 256, 256),
    "wood": (256, 40, 512, 256),
}
PAL = C.palette("alchemist")
SWATCHES = [
    (0.030, 0.034, 0.040),    # 0 dark glass / interior
    (0.48, 0.25, 0.12),       # 1 copper (judged by eye from the sheet)
    PAL["clay"]["base"],      # 2 clay: ridge cap, pots, the crock
    (0.14, 0.14, 0.16),       # 3 iron
    (0.11, 0.08, 0.055),      # 4 soil
    (0.20, 0.27, 0.09),       # 5 leaf green (judged by eye: the palette's herb is an olive brown, the sheet's leaves read green)
    PAL["clay"]["dark"],      # 6 crock cloth
    (0.50, 0.62, 0.62),       # 7 glass glint
]
SMOKE = None
CH_X0, CH_X1 = HW - 0.62, HW + 0.02
POT_R, POT_H = 0.27, 0.42
CH_BASE_TOP = ZR + 0.4
CH_TOP = CH_BASE_TOP + 4 * POT_H


def rubble_cell(h, w):
    a = C.swatch_cell("stone", h, w, PAL["stone"]["base"])
    return np.clip(a * C.structure(C._cells(h, w, 140, 912, tone=(0.55, 0.3), edge=3.5), 0.7, 1.15)[..., None], 0, 1)


def dress_cell(h, w):
    """Pale dressed stone in rows with thin joints (quoins, surrounds, the step, the mortar block)."""
    base = np.array(PAL["stone"]["light"])
    a = C.swatch_cell("stone", h, w, base)
    a = 0.4 * a + 0.6 * base * C.structure(a, 0.8, 1.15)[..., None] ** 0.5
    r = np.random.default_rng(913)
    joint = np.array(PAL["stone"]["dark"]) * 1.15
    rows = 5
    rh = h // rows
    for ry in range(rows):
        y0 = ry * rh
        x = -int(r.integers(0, 40))
        while x < w:
            bw = int(r.integers(int(rh * 1.3), int(rh * 2.2)))
            if 0 <= x < w:
                a[y0:y0 + rh, x:x + 2] = joint
            a[y0:y0 + rh, max(0, x):min(w, x + bw)] *= 0.93 + 0.14 * r.random()
            x += bw
        a[y0:y0 + 2] = joint
    return np.clip(a, 0, 1)


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def box_on(B, ax, s, u, tile, n, a, th, hh, zz, **kw):
    """A box on a wall: ax 'y' = the long wall at y = s*HD (u along x); ax 'x' = the gable at x = s*HW (u along y)."""
    du = kw.pop("du", 0)
    if ax == "y":
        return B.box(tile, (u + du, s * (HD + n), zz), (a, th, hh), **kw)
    return B.box(tile, (s * (HW + n), u + du, zz), (th, a, hh), **kw)


def win(B, ax, s, u, zc, w=0.5, h=0.75):
    """A small-paned window (dark glass, a cross of muntins) in a pale dressed surround."""
    WINDOWS.append((ax, u, s, zc))
    box_on(B, ax, s, u, "sw0", 0.01, w, 0.05, h, zc)
    box_on(B, ax, s, u, "dress", 0.05, w + 0.34, 0.12, 0.11, zc - h / 2 - 0.06, bevel=0.012, ref=0.6)
    box_on(B, ax, s, u, "dress", 0.05, w + 0.30, 0.12, 0.13, zc + h / 2 + 0.07, bevel=0.012, ref=0.6)
    for sd in (-1, 1):
        box_on(B, ax, s, u, "dress", 0.05, 0.11, 0.12, h + 0.1, zc, du=sd * (w / 2 + 0.055), bevel=0.01, ref=0.5)
    box_on(B, ax, s, u, "wood", 0.045, 0.035, 0.03, h, zc, bevel=0.004, ref=0.3)
    box_on(B, ax, s, u, "wood", 0.045, w, 0.03, 0.035, zc, bevel=0.004, ref=0.3)


def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "rubble", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0.0, ZH, (0, sy, 0), ref=2.4, du=1.5, dv=1.6)
    for sx in (-1, 1):
        C.panel_wall(B, "rubble", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0.0, ZH + 0.001, (sx, 0, 0), ref=2.4, du=1.0, dv=1.2)
        C.panel_wall(B, "rubble", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=2.4, du=HD / 2,
                     top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    # pale dressed quoins up all four corners, long and short blocks in turn
    for sx in (-1, 1):
        for sy in (-1, 1):
            z, k = 0.0, 0
            while z < ZH - 0.1:
                hh = 0.42 + 0.1 * (k % 2)
                lx, ly = (0.55, 0.3) if k % 2 else (0.3, 0.55)
                B.box("dress", (sx * (HW - lx / 2 + 0.04), sy * (HD - ly / 2 + 0.04), z + hh / 2), (lx, ly, hh - 0.02), bevel=0.012, edges="vtop",
                      ref=(0.8, 0.5), jitter=0.004)
                z += hh
                k += 1
    # the windows: two a floor on each long side, one a floor on the back gable
    for sy in (-1, 1):
        for u in (-0.75, 0.8):
            win(B, "y", sy, u, 1.45)
            win(B, "y", sy, u, 3.65)
    win(B, "x", 1, 0.0, 1.45)
    win(B, "x", 1, 0.0, 3.65)
    win(B, "x", -1, 0.0, 5.25, w=0.45, h=0.55)                                      # the attic window


def door(B):
    x, zb = -HW, STEP_H
    for sy in (-1, 1):
        B.box("dress", (x - 0.06, sy * (DOOR_HALF + 0.12), zb + DOOR_H / 2 + 0.05), (0.12, 0.22, DOOR_H + 0.1), bevel=0.012, ref=0.7)
    B.box("dress", (x - 0.07, 0, zb + DOOR_H + 0.12), (0.14, 2 * DOOR_HALF + 0.5, 0.16), bevel=0.012, ref=0.7)
    B.box("wood", (x - 0.02, 0, zb + DOOR_H / 2), (0.08, 2 * DOOR_HALF, DOOR_H), ref=1.2)
    for k in range(5):
        B.box("wood", (x - 0.065, (k - 2) * DOOR_HALF * 0.4, zb + DOOR_H / 2), (0.03, DOOR_HALF * 0.4 - 0.01, DOOR_H - 0.06), bevel=0.006, orient="long", ref=0.8)
    for iy in np.linspace(-DOOR_HALF + 0.1, DOOR_HALF - 0.1, 4):
        for z in np.linspace(zb + 0.3, zb + DOOR_H - 0.3, 5):
            B.box("sw3", (x - 0.085, iy, z), (0.02, 0.04, 0.04))
    for z in (zb + 0.4, zb + DOOR_H - 0.4):
        B.box("sw3", (x - 0.09, -0.12, z), (0.02, 2 * DOOR_HALF - 0.3, 0.08))
    C.frustum(B, "sw3", (x - 0.09, 0.2, zb + 1.0), (x - 0.12, 0.2, zb + 1.0), 0.07, 0.07, n=10)
    B.box("dress", (x - 0.4, 0, STEP_H / 2), (0.8, 1.4, STEP_H), bevel=0.015, edges="vtop", ref=(1.0, 1.0), jitter=0.003)


def oriel(B):
    """A glazed oriel jettied out over the door on two timber brackets, a slate hood over it, an alembic and a retort inside."""
    x0, zb, zt = -HW, 2.5, 3.7
    depth, half = 0.62, 0.82
    xo = x0 - depth
    B.box("wood", (x0 - depth / 2, 0, zb - 0.04), (depth + 0.1, 2 * half + 0.1, 0.1), bevel=0.012, orient="long", ref=0.8)         # the sill board
    B.box("wood", (x0 - depth / 2, 0, zt + 0.04), (depth + 0.1, 2 * half + 0.1, 0.1), bevel=0.012, orient="long", ref=0.8)         # the head board
    for sy in (-1, 1):                                                                                                           # corner posts
        B.box("wood", (xo, sy * half, (zb + zt) / 2), (0.1, 0.1, zt - zb), bevel=0.01, orient="long", ref=0.6)
        B.box("wood", (x0 - depth / 2, sy * half, (zb + zt) / 2), (depth, 0.07, zt - zb - 0.05), bevel=0.008, ref=0.5)
    B.box("sw0", (x0 - 0.05, 0, (zb + zt) / 2), (0.05, 2 * half - 0.1, zt - zb - 0.15))                                             # the dark inside
    for k in range(1, 4):                                                                                                        # mullions, front and sides
        B.box("wood", (xo, -half + k * half / 2, (zb + zt) / 2), (0.05, 0.04, zt - zb - 0.1), ref=0.4)
    B.box("wood", (xo, 0, (zb + zt) / 2 + 0.05), (0.05, 2 * half, 0.04), ref=0.4)
    for sy in (-1, 1):
        B.box("wood", (x0 - depth / 2, sy * half, (zb + zt) / 2 + 0.05), (depth, 0.04, 0.04), ref=0.4)
    for sy in (-1, 1):                                                                                                           # the brackets: 45 degrees
        B.beam((x0 - 0.02, sy * (half - 0.12), zb - 0.62), (x0 - depth + 0.06, sy * (half - 0.12), zb - 0.04), 0.08, 0.08, bevel=0.008)
        B.box("wood", (x0 - 0.04, sy * (half - 0.12), zb - 0.34), (0.08, 0.09, 0.7), bevel=0.008, orient="long", ref=0.5)
    # the slate hood: a little lean-to roof on the wall, two knees under it
    th = math.radians(-22)
    B.box("slate", (x0 - 0.36, 0, zt + 0.42), (0.95, 2 * half + 0.34, 0.06), rotm=Matrix.Rotation(th, 3, "Y"), ref=1.0)
    B.box("wood", (x0 - 0.78, 0, zt + 0.30), (0.04, 2 * half + 0.34, 0.07), bevel=0.006, orient="long", ref=0.5)
    for sy in (-1, 1):
        B.beam((x0 - 0.02, sy * (half + 0.12), zt + 0.65), (x0 - 0.7, sy * (half + 0.12), zt + 0.32), 0.04, 0.05, bevel=0.005)
    # inside the glass: the alembic (a copper pot, a long neck, a head) and a retort
    ax, ay, az = x0 - 0.25, -0.28, zb + 0.06
    C.sphere(B, "sw1", (ax, ay, az + 0.26), (0.21, 0.21, 0.24), seg=10, rings=6)
    C.frustum(B, "sw1", (ax, ay, az + 0.44), (ax, ay, az + 0.72), 0.08, 0.05, n=8)
    C.sphere(B, "sw1", (ax, ay, az + 0.76), (0.09, 0.09, 0.07), seg=8, rings=4)
    B.beam((ax, ay + 0.02, az + 0.76), (ax, ay + 0.34, az + 0.56), 0.035, 0.035, tile="sw1", bevel=0.0)
    rx, ry = x0 - 0.3, 0.32
    C.sphere(B, "sw1", (rx, ry, zb + 0.2), (0.14, 0.14, 0.14), seg=10, rings=6)
    B.beam((rx, ry, zb + 0.28), (rx + 0.02, ry - 0.2, zb + 0.54), 0.04, 0.04, tile="sw1", bevel=0.0)


def props(B):
    # a stone mortar on a block, left of the door (modelled +y)
    mx, my = -HW - 0.55, 1.05
    B.box("dress", (mx, my, 0.22), (0.5, 0.5, 0.44), bevel=0.02, edges="vtop", ref=(0.8, 0.8), jitter=0.004)
    C.frustum(B, "dress", (mx, my, 0.44), (mx, my, 0.58), 0.19, 0.24, n=12, ref=(0.6, 0.4))
    C.frustum(B, "sw0", (mx, my, 0.575), (mx, my, 0.585), 0.16, 0.16, n=12)
    B.beam((mx + 0.05, my, 0.55), (mx + 0.14, my + 0.08, 0.92), 0.06, 0.06, bevel=0.006)
    # a covered clay crock, right of the door (modelled -y)
    kx, ky = -HW - 0.45, -0.95
    C.sphere(B, "sw2", (kx, ky, 0.32), (0.27, 0.27, 0.34), seg=12, rings=7)
    C.frustum(B, "sw2", (kx, ky, 0.6), (kx, ky, 0.7), 0.17, 0.2, n=12)
    C.sphere(B, "sw6", (kx, ky, 0.7), (0.23, 0.23, 0.07), seg=12, rings=4)
    # the long low board-edged bed along the foot of the right wall (modelled -y), tall strange-leaved plants in it
    y0, y1 = -HD - 0.1, -HD - 0.85
    x0, x1 = -HW + 0.25, HW - 0.1
    for yy in (y0, y1):
        B.box("wood", ((x0 + x1) / 2, yy, 0.15), (x1 - x0, 0.06, 0.3), bevel=0.008, orient="long", ref=0.8)
    for xx in (x0, x1):
        B.box("wood", (xx, (y0 + y1) / 2, 0.15), (0.06, y0 - y1 + 0.06, 0.3), bevel=0.008, orient="long", ref=0.8)
    B.box("sw4", ((x0 + x1) / 2, (y0 + y1) / 2, 0.2), (x1 - x0 - 0.06, y0 - y1 - 0.06, 0.2))
    for k in range(15):
        px = x0 + 0.2 + (x1 - x0 - 0.4) * (k + rng.uniform(-0.2, 0.2)) / 14
        py = (y0 + y1) / 2 + rng.uniform(-0.18, 0.18)
        h = rng.uniform(0.55, 1.0)
        lean = (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05))
        B.beam((px, py, 0.28), (px + lean[0], py + lean[1], 0.28 + h), 0.025, 0.025, tile="sw5", bevel=0.0)
        for j in range(5):
            a = rng.uniform(0, 2 * math.pi)
            zl = 0.4 + h * (0.2 + 0.2 * j)
            C.sphere(B, "sw5", (px + math.cos(a) * 0.13, py + math.sin(a) * 0.13, zl), (0.22, 0.05, 0.09), seg=5, rings=3, smooth=False,
                     rot=Matrix.Rotation(a, 3, "Z"))
        C.sphere(B, "sw5", (px + lean[0], py + lean[1], 0.28 + h), (0.05, 0.05, 0.09), seg=6, rings=3, smooth=False)


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, -XR, XR, ROOF_HW, ZE, PITCH, ST, SLATE_REF, row=1.0 / SLATE_ROWS, under="wood", du=1.3, dv=1.7)
    n = int(2 * XR / 0.3)
    for i in range(n):
        xa, xb = -XR + 2 * XR * i / n, -XR + 2 * XR * (i + 1) / n
        r = 0.115 if i % 2 else 0.11
        C.frustum(B, "sw2", (xa, 0, ZR + 0.035), (xb + 0.01, 0, ZR + 0.035), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):
        x = sx * (XR + 0.02)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.06), ZE - 0.1 - 0.06 * PITCH), (x, 0.0, ZR + 0.05), 0.06, 0.18, bevel=0.01)
    for sy in (-1, 1):
        for x in np.linspace(-HW + 0.3, HW - 0.3, 5):
            B.box("wood", (x, sy * (ROOF_HW - 0.2), ZE + 0.02), (0.08, 0.45, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)


def chimney(B):
    """Four open-ended clay pots stacked on a short stone base on the peak of the back gable."""
    global SMOKE
    cx = (CH_X0 + CH_X1) / 2
    zb = ZA - 1.0
    B.box("dress", (cx, 0, (zb + CH_BASE_TOP) / 2), (CH_X1 - CH_X0, 0.8, CH_BASE_TOP - zb), bevel=0.025, edges="vtop", ref=(1.0, 1.0), jitter=0.006)
    B.box("dress", (cx, 0, CH_BASE_TOP + 0.03), (CH_X1 - CH_X0 + 0.12, 0.92, 0.08), bevel=0.02, ref=0.6)
    for k in range(4):
        z0 = CH_BASE_TOP + 0.07 + k * POT_H
        C.frustum(B, "sw2", (cx, 0, z0), (cx, 0, z0 + POT_H - 0.04), POT_R - 0.03 * (k % 2), POT_R + 0.02, n=12, ref=(0.6, 0.5), smooth=True, caps=(False, False))
        C.frustum(B, "sw2", (cx, 0, z0 + POT_H - 0.07), (cx, 0, z0 + POT_H - 0.01), POT_R + 0.04, POT_R + 0.04, n=12, ref=(0.5, 0.2), caps=(False, False))
    ztop = CH_BASE_TOP + 0.07 + 4 * POT_H - 0.01
    C.frustum(B, "sw0", (cx, 0, ztop - 0.02), (cx, 0, ztop), POT_R - 0.04, POT_R - 0.04, n=12, caps=(True, True))             # the open mouth, dark inside
    SMOKE = Vector((cx, 0.0, ztop + 0.1))


def build():
    B = C.Builder()
    walls(B)
    door(B)
    oriel(B)
    props(B)
    roof(B)
    chimney(B)
    return B


DK = {k: C.ratio(PAL[k]) for k in ("stone", "slate", "timber", "clay")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    cx = (CH_X0 + CH_X1) / 2
    if kd == K["rubble"] or kd == K["dress"]:
        damp = (1 - bh._sm(0.1, 1.0, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.85 * damp + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        if p.z > CH_BASE_TOP - 1.5 and abs(p.y) < 0.8 and p.x > HW - 0.8:                                    # soot under the pots
            rgb = to_dark(rgb, DK["stone"], 0.6 * bh._sm(CH_BASE_TOP - 1.5, CH_BASE_TOP, p.z))
        if kd == K["dress"] and p.x < -HW - 0.1 and p.z < STEP_H + 0.02 and n.z > 0.5:
            rgb = to_dark(rgb, DK["stone"], 0.4)
    elif kd == K["slate"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["slate"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.35 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    elif p.z > CH_BASE_TOP and abs(p.y) < 0.5 and abs(p.x - cx) < 0.5:                                   # the pots: soot and green round each mouth
        k = ((p.z - CH_BASE_TOP - 0.07) / POT_H) % 1.0
        t = bh._sm(0.7, 1.0, k)
        rgb = to_dark(rgb, DK["clay"], 0.8 * t)
        rgb = (rgb[0] * (1 - 0.25 * t), rgb[1] * (1 + 0.1 * t), rgb[2] * (1 - 0.3 * t))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "alchemist-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "rubble": rubble_cell,
        "slate": lambda h, w: C.tex_slate(h, w, PAL["slate"], rows=SLATE_ROWS) * 0.86,
        "dress": dress_cell,
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("ALCHEMIST_TRIANGLES", tris)
    print("ALCHEMIST_BYTES", os.path.getsize(out))
    print("ALCHEMIST_OUT", out)


if __name__ == "__main__":
    main()
