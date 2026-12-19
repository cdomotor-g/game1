"""The Bank (building id "bank", model id "bank-stone"), built to its look sheet and spec: docs/art/sheets/bank.png and bank.md.

    blender --background --python tools/blender/build_bank.py -- [--out PATH]

A two-storey bank of pale dressed ashlar, 4.0 m across the gables and 5.0 m long, the ridge running front to back, under muted
red clay tile at 38 degrees. A low rubble strongroom (3.0 x 3.2 m, one storey, its own lower tile roof, ridge in line) is built
on against the back gable. A stone stack with a clay pot stands on the peak of the bank's back gable, above the strongroom roof.
Front gable: a studded oak door, centred, on three stone steps under a flat stone lintel and cornice, with an iron grille folded
back on its right; a narrow barred window each side of the door and one barred window above; a coin chest left of the steps and a
small table with hand scales right of them. Each long side: two barred windows on each floor, upper over lower. The strongroom's
back gable: a thick iron-bound door with a great lock plate, centred.

Slips in the sheet, as the spec says: one upper window on the front (kept); a flat lintel, not a pediment (kept); the scales table
is hidden in the side view (kept right of the steps, with the chest by the front corner).

Modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the bank hall: `walls` is [gable width, length] = [4.0, 5.0]; the strongroom stands
behind it.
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

bh.rng.seed(901)
rng = bh.rng

L, D = 5.0, 4.0                    # the bank hall: length (ridge) and gable width
HW, HD = L / 2, D / 2
ZH = 5.0                           # eaves height, two storeys
PITCH = 0.781                      # 38 degrees
EAVE, GABLE = 0.5, 0.35
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TT = 0.1                           # tile thickness
ZR = ZA + TT * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
L2, D2 = 3.2, 3.0                  # the strongroom
HD2 = D2 / 2
ZH2 = 2.6
EAVE2 = 0.35
ROOF_HW2 = HD2 + EAVE2
ZE2 = ZH2 - EAVE2 * PITCH
ZA2 = ZE2 + ROOF_HW2 * PITCH
SX0, SX1 = HW, HW + L2             # strongroom x range
DOOR_HALF, DOOR_H = 0.55, 2.15
LAND = 0.3                         # the landing / door sill height
WINDOWS = []                       # (kind, x or y, side, zc) of every barred window, for the rust streaks

TILES = {
    "ashlar": (0, 256, 256, 512),
    "tile": (256, 256, 512, 512),
    "rubble": (0, 0, 256, 256),
    "wood": (256, 40, 512, 256),
}
PAL = C.palette("bank")
SWATCHES = [
    (0.030, 0.030, 0.034),    # 0 dark: window panes, keyholes
    PAL["iron"]["base"],      # 1 iron: bars, studs, straps, the chest
    PAL["tile"]["base"],      # 2 clay: ridge cap, the chimney pot
    (0.62, 0.47, 0.16),       # 3 brass (judged by eye): the scale pans
    PAL["iron"]["dark"],      # 4 dark iron: the strongroom door
    PAL["timber"]["base"],    # 5 oak, flat
]
SMOKE = None
CH_X0, CH_X1 = HW - 0.62, HW + 0.02
CH_TOP = ZR + 1.15


def ashlar_cell(h, w):
    """The stone swatch laid in regular courses with thin pale joints."""
    base = np.array(PAL["stone"]["base"])
    a = C.swatch_cell("stone", h, w, base)
    a = 0.45 * a + 0.55 * base * C.structure(a, 0.8, 1.15)[..., None] ** 0.5          # calm the swatch's rubble into dressed faces
    r = np.random.default_rng(902)
    mortar = np.clip(np.array(PAL["stone"]["light"]) * 1.08, 0, 1)
    rows = 7
    rh = h // rows
    for ry in range(rows):
        y0, y1 = ry * rh, (ry + 1) * rh
        x = -int(r.integers(0, 40))
        while x < w:
            bw = int(r.integers(int(rh * 1.4), int(rh * 2.4)))
            x0, x1 = max(0, x), min(w, x + bw)
            if x1 > x0:
                a[y0:y1, x0:x1] *= 0.92 + 0.14 * r.random()
                a[y0:y1, x0:x0 + 3] = mortar
                a[y0 + 3:y1 - 1, x0 + 3:x0 + 4] *= 0.8
            x += bw
        a[y0:y0 + 3] = mortar
        a[y1 - 4:y1 - 3] *= 0.8
    return np.clip(a, 0, 1)


def rubble_cell(h, w):
    a = C.swatch_cell("stone", h, w, PAL["rubble"]["base"])
    return np.clip(a * C.structure(C._cells(h, w, 160, 903, tone=(0.55, 0.3), edge=3.5), 0.7, 1.15)[..., None], 0, 1)


# ------------------------------------------------------------------ the bank hall
def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def peak2(y):
    return ZH2 + (HD2 - abs(y)) * PITCH


def win(B, ax, s, u, zc, w=0.62, h=1.0, bars=4):
    """A barred window with an ashlar surround. ax 'y': on the long wall at y = s*HD, centred at x = u; ax 'x': on the front
    gable at x = -HW (s = -1), centred at y = u."""
    WINDOWS.append((ax, u, s, zc))

    def box(tile, n, a, th, hh, zz, **kw):
        if ax == "y":
            B.box(tile, (u + kw.pop("du", 0), s * (HD + n), zz), (a, th, hh), **kw)
        else:
            B.box(tile, (s * (HW + n), u + kw.pop("du", 0), zz), (th, a, hh), **kw)
    box("sw0", 0.01, w, 0.05, h, zc)
    box("ashlar", 0.05, w + 0.34, 0.12, 0.11, zc - h / 2 - 0.06, bevel=0.012, ref=0.6)       # sill
    box("ashlar", 0.05, w + 0.30, 0.12, 0.13, zc + h / 2 + 0.07, bevel=0.012, ref=0.6)       # head
    for sd in (-1, 1):
        box("ashlar", 0.05, 0.11, 0.12, h + 0.1, zc, du=sd * (w / 2 + 0.055), bevel=0.01, ref=0.5)
    for k in range(bars):
        box("sw1", 0.045, 0.024, 0.024, h, zc, du=(k - (bars - 1) / 2) * w / bars * 1.1)
    for z in (zc - h / 6, zc + h / 6):
        box("sw1", 0.04, w, 0.024, 0.026, z)


def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "ashlar", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0.0, ZH, (0, sy, 0), ref=2.4, du=1.25, dv=1.25)
    # back gable: ashlar up to the peak
    C.panel_wall(B, "ashlar", (HW, -HD, 0), (HW, HD, 0), 0.0, ZH + 0.001, (1, 0, 0), ref=2.4, du=1.0, dv=1.25)
    C.panel_wall(B, "ashlar", (HW, -HD, 0), (HW, HD, 0), ZH, 0, (1, 0, 0), ref=2.4, du=HD / 2, top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    # front gable
    C.panel_wall(B, "ashlar", (-HW, -HD, 0), (-HW, HD, 0), 0.0, ZH + 0.001, (-1, 0, 0), ref=2.4, du=1.0, dv=1.25)
    C.panel_wall(B, "ashlar", (-HW, -HD, 0), (-HW, HD, 0), ZH, 0, (-1, 0, 0), ref=2.4, du=HD / 2, top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    # a plinth course and a pale string at the eaves
    for sy in (-1, 1):
        B.box("ashlar", (0, sy * (HD + 0.03), 0.14), (L + 0.12, 0.08, 0.28), bevel=0.015, ref=(2.4, 0.5))
    for sx in (-1, 1):
        B.box("ashlar", (sx * (HW + 0.03), 0, 0.14), (0.08, D + 0.12, 0.28), bevel=0.015, ref=(2.4, 0.5))
    # windows: two a floor on each long side, upper over lower
    for sy in (-1, 1):
        for u in (-1.05, 1.05):
            win(B, "y", sy, u, 1.5)
            win(B, "y", sy, u, 3.95)
    # the front: a narrow window each side of the door, one above
    win(B, "x", -1, -1.4, 1.55, w=0.5, h=0.9, bars=3)
    win(B, "x", -1, 1.4, 1.55, w=0.5, h=0.9, bars=3)
    win(B, "x", -1, 0.0, 4.1, w=0.6, h=1.0)


def door(B):
    """The studded oak door under a flat stone lintel and cornice, on three steps, the grille folded back on its right."""
    x = -HW
    zb = LAND
    for sy in (-1, 1):
        B.box("ashlar", (x - 0.07, sy * (DOOR_HALF + 0.14), zb + DOOR_H / 2 + 0.1), (0.14, 0.26, DOOR_H + 0.2), bevel=0.012, ref=0.7)
    B.box("ashlar", (x - 0.09, 0, zb + DOOR_H + 0.2), (0.18, 2 * DOOR_HALF + 0.7, 0.2), bevel=0.015, ref=0.8)             # lintel
    B.box("ashlar", (x - 0.15, 0, zb + DOOR_H + 0.36), (0.3, 2 * DOOR_HALF + 0.95, 0.12), bevel=0.015, ref=0.8)           # cornice
    B.box("wood", (x - 0.02, 0, zb + DOOR_H / 2), (0.1, 2 * DOOR_HALF, DOOR_H), ref=1.2)                                  # the oak leaf
    for k in range(4):
        B.box("wood", (x - 0.075, (k - 1.5) * DOOR_HALF / 2 * 1.0, zb + DOOR_H / 2), (0.03, DOOR_HALF / 2 - 0.012, DOOR_H - 0.06),
              bevel=0.006, orient="long", ref=0.8)
    for iy in np.linspace(-DOOR_HALF + 0.12, DOOR_HALF - 0.12, 5):                                                        # studs
        for z in np.linspace(zb + 0.25, zb + DOOR_H - 0.25, 6):
            B.box("sw1", (x - 0.095, iy, z), (0.025, 0.045, 0.045))
    for z in (zb + 0.45, zb + DOOR_H - 0.45):
        B.box("sw1", (x - 0.1, -0.05, z), (0.02, 2 * DOOR_HALF - 0.12, 0.09))                                              # the straps
    C.frustum(B, "sw1", (x - 0.1, 0.18, zb + 1.1), (x - 0.13, 0.18, zb + 1.1), 0.075, 0.075, n=10, caps=(True, True))      # the ring
    C.frustum(B, "sw0", (x - 0.1, 0.18, zb + 1.1), (x - 0.135, 0.18, zb + 1.1), 0.05, 0.05, n=10, caps=(True, True))
    # three steps and the landing (their treads worn pale in the middle by the weathering)
    for xa, xb, h in ((x - 0.3, x, LAND), (x - 0.6, x - 0.3, 0.2), (x - 0.9, x - 0.6, 0.1)):
        B.box("ashlar", ((xa + xb) / 2, 0, h / 2), (xb - xa, 1.9, h), bevel=0.015, edges="vtop", ref=(1.0, 1.0), jitter=0.003)
    # the iron grille, hinged on the right of the door and folded back (modelled -y)
    a = math.radians(78)
    hinge = Vector((x - 0.12, -(DOOR_HALF + 0.16), zb))
    d = Vector((-math.sin(a), -math.cos(a), 0.0))
    rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
    gw, gh = 0.82, DOOR_H - 0.1
    for z in (0.05, gh / 2, gh - 0.05):
        B.box("sw1", hinge + d * (gw / 2) + Vector((0, 0, z + 0.02)), (gw, 0.03, 0.035), rotm=rot)
    for k in range(7):
        B.box("sw1", hinge + d * (0.03 + k * (gw - 0.06) / 6) + Vector((0, 0, gh / 2 + 0.03)), (0.025, 0.025, gh), rotm=rot)
    for z in (0.35, gh - 0.35):
        B.box("sw1", hinge + Vector((0, 0, z)), (0.07, 0.07, 0.12))


def props(B):
    # the iron-bound coin chest, left of the steps (modelled +y)
    cx, cy = -HW - 0.55, 1.55
    B.box("sw4", (cx, cy, 0.22), (0.56, 0.92, 0.44), bevel=0.015, edges="all")
    C.frustum(B, "sw4", (cx, cy - 0.46, 0.44), (cx, cy + 0.46, 0.44), 0.28, 0.28, n=10, caps=(True, True))
    for dy in (-0.3, 0.3):
        B.box("sw1", (cx - 0.001, cy + dy, 0.33), (0.585, 0.07, 0.68), bevel=0.01, edges="all")
    B.box("sw1", (cx - 0.3, cy, 0.38), (0.03, 0.12, 0.14))                                                               # the hasp
    # a small table with hand scales, right of the steps (modelled -y)
    tx, ty = -HW - 0.6, -1.65
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (tx + sx * 0.26, ty + sy * 0.34, 0.27), (0.06, 0.06, 0.54), bevel=0.005, ref=0.4)
    B.box("wood", (tx, ty, 0.57), (0.66, 0.92, 0.06), bevel=0.01, ref=0.7)
    B.box("sw1", (tx, ty, 0.61), (0.05, 0.05, 0.22))                                                                      # the stand
    B.box("sw1", (tx, ty, 0.73), (0.03, 0.62, 0.025))                                                                     # the beam
    for dy in (-0.3, 0.3):
        C.frustum(B, "sw3", (tx, ty + dy, 0.62), (tx, ty + dy, 0.66), 0.09, 0.11, n=10, caps=(True, True))
        for ddy in (-0.06, 0.06):
            B.box("sw1", (tx, ty + dy + ddy * 0.8, 0.68), (0.01, 0.01, 0.1))


# ------------------------------------------------------------------ roof and stack
def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "tile", s, -XR, XR, ROOF_HW, ZE, PITCH, TT, 2.4, under="wood", du=1.3, dv=1.7)
    n = int(2 * XR / 0.3)
    for i in range(n):
        xa, xb = -XR + 2 * XR * i / n, -XR + 2 * XR * (i + 1) / n
        r = 0.135 if i % 2 else 0.13
        C.frustum(B, "sw2", (xa, 0, ZR + 0.04), (xb + 0.01, 0, ZR + 0.04), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):                                                              # timber bargeboards on both gable edges
        x = sx * (XR + 0.02)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.07), ZE - 0.12 - 0.07 * PITCH), (x, 0.0, ZR + 0.06), 0.06, 0.2, bevel=0.01)
    # the strongroom's lower roof, against the bank's back wall
    for s in (-1, 1):
        C.slab_slope(B, "tile", s, SX0 + 0.02, SX1 + 0.3, ROOF_HW2, ZE2, PITCH, TT, 2.4, under="wood", du=1.2, dv=1.6, ends=True)
    zr2 = ZA2 + TT * math.sqrt(1 + PITCH ** 2)
    n2 = int((SX1 + 0.3 - SX0) / 0.3)
    for i in range(n2):
        xa, xb = SX0 + 0.02 + (L2 + 0.28) * i / n2, SX0 + 0.02 + (L2 + 0.28) * (i + 1) / n2
        C.frustum(B, "sw2", (xa, 0, zr2 + 0.04), (xb + 0.01, 0, zr2 + 0.04), 0.12, 0.12, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for s in (-1, 1):
        B.beam((SX1 + 0.32, s * (ROOF_HW2 + 0.06), ZE2 - 0.1), (SX1 + 0.32, 0, zr2 + 0.05), 0.06, 0.17, bevel=0.01)


def chimney(B):
    """A plain stone stack on the peak of the back gable, with a clay pot and a little smoke."""
    global SMOKE
    cx = (CH_X0 + CH_X1) / 2
    zb = ZA - 1.2
    B.box("ashlar", (cx, 0, (zb + CH_TOP) / 2), (CH_X1 - CH_X0, 0.84, CH_TOP - zb), bevel=0.025, edges="vtop", ref=(1.0, 1.0), jitter=0.006)
    B.box("ashlar", (cx, 0, CH_TOP + 0.04), (CH_X1 - CH_X0 + 0.14, 0.98, 0.1), bevel=0.02, ref=0.6)
    B.box("ashlar", (cx, 0, CH_TOP + 0.1), (CH_X1 - CH_X0 - 0.12, 0.7, 0.06), bevel=0.012, ref=0.5)
    C.frustum(B, "sw2", (cx, 0, CH_TOP + 0.12), (cx, 0, CH_TOP + 0.42), 0.17, 0.13, n=10, ref=(0.5, 0.5), smooth=True)
    C.frustum(B, "sw2", (cx, 0, CH_TOP + 0.42), (cx, 0, CH_TOP + 0.46), 0.18, 0.18, n=10, ref=(0.5, 0.2), caps=(True, False))
    C.frustum(B, "sw0", (cx, 0, CH_TOP + 0.455), (cx, 0, CH_TOP + 0.46), 0.11, 0.11, n=10, caps=(True, True))
    SMOKE = Vector((cx, 0.0, CH_TOP + 0.5))


# ------------------------------------------------------------------ the strongroom
def strongroom(B):
    for sy in (-1, 1):
        C.panel_wall(B, "rubble", (SX0, sy * HD2, 0), (SX1, sy * HD2, 0), 0.0, ZH2, (0, sy, 0), ref=2.4, du=1.2, dv=1.3)
    C.panel_wall(B, "rubble", (SX1, -HD2, 0), (SX1, HD2, 0), 0.0, ZH2 + 0.001, (1, 0, 0), ref=2.4, du=1.0, dv=1.3)
    C.panel_wall(B, "rubble", (SX1, -HD2, 0), (SX1, HD2, 0), ZH2, 0, (1, 0, 0), ref=2.4, du=HD2 / 2, top_fn=lambda u: peak2(-HD2 + 2 * HD2 * u))
    x = SX1
    B.box("wood", (x + 0.05, 0, 1.15), (0.1, 1.15, 2.3), bevel=0.012, orient="long", ref=0.8)                            # the timber frame
    B.box("wood", (x + 0.07, 0, 2.38), (0.14, 1.45, 0.16), bevel=0.012, orient="long", ref=0.8)
    for sy in (-1, 1):
        B.box("wood", (x + 0.07, sy * 0.68, 1.15), (0.14, 0.14, 2.3), bevel=0.012, orient="long", ref=0.8)
    B.box("sw4", (x + 0.11, 0, 1.12), (0.08, 1.0, 2.1))                                                                    # the iron-bound leaf
    for z in (0.35, 0.85, 1.35, 1.8):
        B.box("sw1", (x + 0.16, 0, z), (0.03, 0.96, 0.07))
    for z in (0.45, 1.65):
        B.box("sw1", (x + 0.16, 0.3, z), (0.03, 0.4, 0.1))
    B.box("sw1", (x + 0.17, 0.12, 1.12), (0.03, 0.32, 0.42), bevel=0.006, edges="all")                                    # the great lock plate
    B.box("sw0", (x + 0.19, 0.12, 1.1), (0.02, 0.05, 0.14))
    B.box("sw1", (x + 0.17, -0.3, 1.5), (0.03, 0.14, 0.14), bevel=0.006)
    B.box("ashlar", (x + 0.15, 0, 0.06), (0.5, 1.7, 0.12), bevel=0.012, edges="vtop", ref=(1.0, 1.0))                     # a flagged threshold


def build():
    B = C.Builder()
    walls(B)
    door(B)
    props(B)
    roof(B)
    chimney(B)
    strongroom(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("stone", "rubble", "tile", "timber", "iron")}
RUST = (0.72, 0.42, 0.24)


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["ashlar"]:
        damp = (1 - bh._sm(0.1, 1.0, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.9 * damp + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        so = bh._sm(CH_TOP - 1.4, CH_TOP, p.z) * (1 if p.z > ZA - 1.0 and abs(p.y) < 0.6 else 0)       # soot on the stack
        rgb = to_dark(rgb, DK["stone"], 0.75 * so)
        for ax, u, s, zc in WINDOWS:                                                                   # rust streaks under the grilles
            if ax == "y" and n.y * s > 0.5 and abs(p.x - u) < 0.3 and zc - 0.95 < p.z < zc - 0.45:
                t = 0.55 * (1 - abs(p.x - u) / 0.3) * (0.6 + 0.4 * bh.vnoise3(Vector((p.x * 8, 0, p.z)), 0.3))
                rgb = tuple(c * (1 - t) + c * r * t for c, r in zip(rgb, RUST))
            if ax == "x" and n.x < -0.5 and abs(p.y - u) < 0.3 and zc - 0.95 < p.z < zc - 0.45:
                t = 0.55 * (1 - abs(p.y - u) / 0.3)
                rgb = tuple(c * (1 - t) + c * r * t for c, r in zip(rgb, RUST))
        if p.x < -HW - 0.1 and p.z < 0.45 and n.z > 0.5:                                               # the steps, worn pale in the middle
            rgb = to_dark(rgb, DK["stone"], 0.55 * min(1.0, abs(p.y) / 0.95) ** 2)
    elif kd == K["rubble"]:
        damp = (1 - bh._sm(0.0, 0.9, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["rubble"], 0.8 * damp + 0.3 * bh.vnoise3(p, 0.3))
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:                                                                    # the north slope: moss
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.1 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["tile"], 0.3 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.35 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "bank-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "ashlar": ashlar_cell,
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "rubble": rubble_cell,
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("BANK_TRIANGLES", tris)
    print("BANK_BYTES", os.path.getsize(out))
    print("BANK_OUT", out)


if __name__ == "__main__":
    main()
