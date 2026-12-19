"""The Tailor (building id "tailor", model id "tailor-brick"), built to its look sheet and spec: docs/art/sheets/tailor.png and tailor.md.

    blender --background --python tools/blender/build_tailor.py -- [--out PATH]

A tall, narrow two-storey shop: a red brick ground floor 3.4 m across the gables and 4.4 m long, and a pale plaster upper storey in a
dark timber frame jettied out 0.25 m on every side, under muted red clay tile at 40 degrees, the ridge running front to back. One
slim brick stack up the middle of the back gable, above the ridge, a pot and a little smoke. On the front gable a plank door with a
small glazed top panel, centred, on a stone step; a blank wooden sign board on an iron bracket beside it (no lettering); a wide
many-paned window across most of the upper storey, a bolt of cloth and a dressmaker's form just inside. Right side: a long low
ground-floor window showing a cutting table with cloth laid out and shears, and two small upper windows. Back gable: the stack, one
small ground-floor window and the extra small upper window the sheet draws. A thin downpipe down the back right corner.

Slips in the sheet, fixed as the spec says: the stack is on the back gable, not on the left slope; the door is centred.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is
the front (glTF +z); the right side is modelled -Y. Centred on the brick hall: `walls` is [gable width, length] = [3.4, 4.4].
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

bh.rng.seed(211)
rng = bh.rng

W, D = 4.4, 3.4                       # the brick storey
HW, HD = W / 2, D / 2
J = 0.25                              # the jetty, on every side
HW2, HD2 = HW + J, HD + J
ZG = 2.4                              # top of the brick storey
ZH = 4.6                              # eaves of the upper storey
PITCH = 0.839                         # 40 degrees
EAVE = 0.35
GABLE = 0.3
ROOF_HW = HD2 + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TILE_T = 0.1
TILE_V = TILE_T * math.sqrt(1 + PITCH ** 2)
ZR = ZA + TILE_V
XR = HW2 + GABLE
DOOR_HALF, DOOR_H = 0.5, 2.0
LW_X0, LW_X1, LW_Z0, LW_Z1 = -1.1, 1.5, 0.85, 1.85     # the long low window, on the right wall
BRICK_ROW = 24 / 512.0
BRICK_REF = 1.6
CH_X0, CH_X1 = HW + 0.02, HW2 + 0.35
CH_HW = 0.3
CH_TOP = ZR + 0.75
SMOKE = None

TILES = {
    "brick": (0, 256, 256, 512),
    "plaster": (256, 256, 512, 512),
    "tile": (0, 128, 256, 256),
    "wood": (256, 128, 512, 256),
    "stone": (0, 0, 256, 128),
}
PAL = C.palette("tailor")
STONE = C.palette("butcher")                 # no stone in the tailor's palette: the butcher's, the same grey
SWATCHES = [
    (0.035, 0.028, 0.025),    # 0 dark: the room inside the windows
    (0.15, 0.15, 0.17),       # 1 iron: sign bracket, hinges, shears, the downpipe
    (0.06, 0.08, 0.10),       # 2 window glass
    PAL["cloth"]["base"],     # 3 cloth
    PAL["cloth"]["light"],    # 4 cloth, lighter
    (0.72, 0.62, 0.45),       # 5 the dressmaker's form (no palette entry: judged by eye from the sheet)
    PAL["tile"]["base"],      # 6 clay pot
]


# ------------------------------------------------------------------ walls
def peak_y(y):
    return ZH + (HD2 - abs(y)) * PITCH


def lower_walls(B):
    """The brick storey: four walls, the long window cut through the right wall, quoin-less, on a low stone plinth."""
    C.panel_wall(B, "brick", (-HW, HD, 0), (HW, HD, 0), 0.0, ZG, (0, 1, 0), ref=BRICK_REF, du=1.0, dv=1.0, row=BRICK_ROW)
    for sx in (-1, 1):
        C.panel_wall(B, "brick", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0.0, ZG, (sx, 0, 0), ref=BRICK_REF, du=1.0, dv=1.0, row=BRICK_ROW)
    # the right wall, with the long low window cut through it
    y = -HD
    C.panel_wall(B, "brick", (-HW, y, 0), (LW_X0, y, 0), 0.0, ZG, (0, -1, 0), ref=BRICK_REF, du=1.0, dv=1.0, row=BRICK_ROW)
    C.panel_wall(B, "brick", (LW_X1, y, 0), (HW, y, 0), 0.0, ZG, (0, -1, 0), ref=BRICK_REF, du=1.0, dv=1.0, row=BRICK_ROW)
    C.panel_wall(B, "brick", (LW_X0, y, 0), (LW_X1, y, 0), 0.0, LW_Z0, (0, -1, 0), ref=BRICK_REF, du=1.0, dv=1.0, row=BRICK_ROW)
    C.panel_wall(B, "brick", (LW_X0, y, 0), (LW_X1, y, 0), LW_Z1, ZG, (0, -1, 0), ref=BRICK_REF, du=1.0, dv=1.0, row=BRICK_ROW)
    dep = 0.35
    yb = y + dep
    for z in (LW_Z0, LW_Z1):
        B.assign([B.quad([B.bm.verts.new((LW_X0, y, z)), B.bm.verts.new((LW_X1, y, z)), B.bm.verts.new((LW_X1, yb, z)), B.bm.verts.new((LW_X0, yb, z))], (0, 0, 1 if z == LW_Z0 else -1))], "brick", ref=BRICK_REF)
    for x, s in ((LW_X0, 1), (LW_X1, -1)):
        B.assign([B.quad([B.bm.verts.new((x, y, LW_Z0)), B.bm.verts.new((x, yb, LW_Z0)), B.bm.verts.new((x, yb, LW_Z1)), B.bm.verts.new((x, y, LW_Z1))], (s, 0, 0))], "brick", ref=BRICK_REF)
    B.assign([B.quad([B.bm.verts.new((LW_X0, yb, LW_Z0)), B.bm.verts.new((LW_X1, yb, LW_Z0)), B.bm.verts.new((LW_X1, yb, LW_Z1)), B.bm.verts.new((LW_X0, yb, LW_Z1))], (0, -1, 0))], "wood", ref=1.5)
    # the cutting table inside, cloth laid out and shears
    cx = (LW_X0 + LW_X1) / 2
    B.box("wood", (cx, yb + 0.55, 0.74), (2.0, 0.85, 0.07), bevel=0.01, orient="long", ref=0.6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (cx + sx * 0.9, yb + 0.55 + sy * 0.35, 0.37), (0.07, 0.07, 0.74), ref=0.3)
    B.box("sw3", (cx - 0.1, yb + 0.55, 0.785), (1.3, 0.7, 0.03), jitter=0.008)
    B.box("sw4", (cx + 0.55, yb + 0.5, 0.805), (0.6, 0.45, 0.025), jitter=0.008)
    for k in (-1, 1):
        B.box("sw1", (cx + 0.35 + 0.02 * k, yb + 0.7, 0.835), (0.34, 0.025, 0.012), rotm=Matrix.Rotation(0.3 * k + 0.4, 3, "Z"))
    C.frustum(B, "sw3", (cx - 0.85, yb + 0.4, 0.78), (cx - 0.85, yb + 0.4, 0.94), 0.12, 0.12, n=10, ref=0.3)       # a bolt of cloth
    # the long window's frame: timber lintel, jambs and a sill
    B.box("wood", ((LW_X0 + LW_X1) / 2, y - 0.04, LW_Z1 + 0.09), (LW_X1 - LW_X0 + 0.4, 0.1, 0.17), bevel=0.01, orient="long", ends=True)
    for x in (LW_X0 - 0.08, LW_X1 + 0.08):
        B.box("wood", (x, y - 0.04, (LW_Z0 + LW_Z1) / 2), (0.15, 0.1, LW_Z1 - LW_Z0 + 0.2), bevel=0.01, orient="long", ends=True)
    B.box("stone", ((LW_X0 + LW_X1) / 2, y - 0.08, LW_Z0 - 0.06), (LW_X1 - LW_X0 + 0.5, 0.18, 0.1), bevel=0.012, ref=0.6)
    for x in np.linspace(LW_X0 + 0.65, LW_X1 - 0.65, 3):
        B.box("wood", (x, y - 0.02, (LW_Z0 + LW_Z1) / 2), (0.04, 0.04, LW_Z1 - LW_Z0), ref=0.3)
    # a low stone plinth round the foot
    for sy in (-1, 1):
        B.box("stone", (0, sy * (HD + 0.03), 0.07), (W + 0.12, 0.1, 0.14), bevel=0.015, edges="vtop", ref=(2.0, 0.4))
    for sx in (-1, 1):
        B.box("stone", (sx * (HW + 0.03), 0, 0.07), (0.1, D - 0.1, 0.14), bevel=0.015, edges="vtop", ref=(2.0, 0.4))


def upper_walls(B):
    """The jettied upper storey: pale plaster in a dark timber frame, a bressummer all round under it, joist ends showing."""
    for sy in (-1, 1):
        C.panel_wall(B, "plaster", (-HW2, sy * HD2, ZG), (HW2, sy * HD2, ZG), ZG, ZH, (0, sy, 0), ref=2.4, du=1.2, dv=1.2)
    for sx in (-1, 1):
        C.panel_wall(B, "plaster", (sx * HW2, -HD2, 0), (sx * HW2, HD2, 0), ZG, ZH + 0.001, (sx, 0, 0), ref=2.4, du=1.0, dv=1.2)
        C.panel_wall(B, "plaster", (sx * HW2, -HD2, 0), (sx * HW2, HD2, 0), ZH, 0, (sx, 0, 0), ref=2.4, du=HD2 / 2, top_fn=lambda u: peak_y(-HD2 + 2 * HD2 * u))
    # the underside of the jetty, so it is not open to the sky, and the bressummer beam round it
    B.assign([B.quad([B.bm.verts.new((-HW2, -HD2, ZG)), B.bm.verts.new((HW2, -HD2, ZG)), B.bm.verts.new((HW2, HD2, ZG)), B.bm.verts.new((-HW2, HD2, ZG))], (0, 0, -1))], "wood", ref=1.5)
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD2 + 0.02), ZG + 0.11), (W + 2 * J + 0.1, 0.12, 0.22), bevel=0.012, orient="long", ends=True)
    for sx in (-1, 1):
        B.box("wood", (sx * (HW2 + 0.02), 0, ZG + 0.11), (0.12, D + 2 * J + 0.1, 0.22), bevel=0.012, orient="long", ends=True)
    for x in np.linspace(-HW + 0.3, HW - 0.3, 5):                         # joist ends under the long sides' jetty
        for sy in (-1, 1):
            B.box("wood", (x, sy * (HD + J / 2), ZG - 0.06), (0.09, J + 0.04, 0.12), bevel=0.008, ref=0.3)
    for y in np.linspace(-HD + 0.3, HD - 0.3, 4):
        for sx in (-1, 1):
            B.box("wood", (sx * (HW + J / 2), y, ZG - 0.06), (J + 0.04, 0.09, 0.12), bevel=0.008, ref=0.3)
    # the timber frame standing proud of the plaster
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * (HW2 + 0.02), sy * (HD2 + 0.02), (ZG + ZH) / 2), (0.17, 0.17, ZH - ZG), bevel=0.012, orient="long", ends=True)
    zm = (ZG + ZH) / 2 - 0.1
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD2 + 0.03), ZH - 0.09), (2 * HW2 + 0.2, 0.09, 0.17), bevel=0.01, orient="long", ends=True)
        B.box("wood", (0, sy * (HD2 + 0.03), zm), (2 * HW2 + 0.1, 0.07, 0.11), bevel=0.01, orient="long", ends=True)
        for xx in (-0.15, 1.55):
            B.box("wood", (xx, sy * (HD2 + 0.03), (ZG + ZH) / 2), (0.12, 0.08, ZH - ZG), bevel=0.01, orient="long", ends=True)
    for sx in (-1, 1):
        B.box("wood", (sx * (HW2 + 0.03), 0, ZH - 0.09), (0.09, 2 * HD2 + 0.2, 0.17), bevel=0.01, orient="long", ends=True)
        B.box("wood", (sx * (HW2 + 0.03), 0, zm), (0.07, 2 * HD2 + 0.1, 0.11), bevel=0.01, orient="long", ends=True)
        B.box("wood", (sx * (HW2 + 0.03), 0, ZH + 0.45), (0.07, 2 * HD2 * 0.55, 0.11), bevel=0.01, orient="long", ends=True)   # the gable's collar
    for sy in (-1, 1):
        B.box("wood", (HW2 + 0.03, sy * 1.15, (ZG + ZH) / 2), (0.08, 0.12, ZH - ZG), bevel=0.01, orient="long", ends=True)


# ------------------------------------------------------------------ front: door, step, sign, the big window
def front(B):
    x = -HW - 0.02
    zd = 0.14
    B.box("sw0", (-HW - 0.005, 0, zd + DOOR_H / 2), (0.04, 2 * DOOR_HALF, DOOR_H))
    n = 4
    for i in range(n):
        y = -DOOR_HALF + (i + 0.5) * 2 * DOOR_HALF / n
        B.box("wood", (x - 0.02, y, zd + 0.75), (0.07, 2 * DOOR_HALF / n - 0.012, 1.5), bevel=0.006, orient="long", ref=1.0)
    # the glazed top panel: dark glass in a mullioned frame, in the door's upper part
    B.box("sw2", (x - 0.05, 0, zd + 1.62), (0.03, 0.62, 0.5))
    for yy in (-0.14, 0.14):
        B.box("wood", (x - 0.07, yy, zd + 1.62), (0.03, 0.03, 0.5))
    B.box("wood", (x - 0.07, 0, zd + 1.62), (0.03, 0.62, 0.03))
    B.box("wood", (x - 0.06, 0, zd + 1.37), (0.05, 0.9, 0.1), bevel=0.006, orient="long", ref=0.4)
    B.box("sw1", (x - 0.07, 0.33, zd + 0.9), (0.03, 0.05, 0.14))
    for sy in (-1, 1):
        B.box("wood", (x - 0.03, sy * (DOOR_HALF + 0.09), zd + DOOR_H / 2 + 0.05), (0.13, 0.17, DOOR_H + 0.1), bevel=0.012, orient="long", ends=True)
    B.box("wood", (x - 0.03, 0, zd + DOOR_H + 0.1), (0.13, 2 * DOOR_HALF + 0.5, 0.19), bevel=0.012, orient="long", ends=True)
    B.box("stone", (-HW - 0.4, 0, 0.07), (0.8, 2 * DOOR_HALF + 0.6, 0.14), bevel=0.02, edges="vtop", ref=0.8, jitter=0.004)     # the step
    # the blank sign board on an iron bracket, to the right of the door (modelled -y)
    sy_ = -1.2
    B.box("sw1", (-HW - 0.2, sy_ - 0.3, 1.95), (0.4, 0.03, 0.03))
    B.beam((-HW - 0.02, sy_ - 0.3, 1.5), (-HW - 0.36, sy_ - 0.3, 1.93), 0.03, 0.03, tile="sw1", bevel=0.0)
    B.box("sw1", (-HW - 0.2, sy_ - 0.3, 1.95), (0.03, 0.03, 0.03))
    B.box("sw1", (-HW - 0.38, sy_ + 0.05, 1.95), (0.03, 0.72, 0.03))
    for yy in (sy_ - 0.28, sy_ + 0.28):
        B.box("sw1", (-HW - 0.38, yy, 1.86), (0.015, 0.015, 0.14))
    B.box("wood", (-HW - 0.38, sy_, 1.6), (0.05, 0.72, 0.46), bevel=0.008, ref=0.7)
    # the wide many-paned window across most of the upper storey; a bolt of cloth and a dressmaker's form just inside
    zc, ww, wh = 3.7, 2.4, 1.05
    xw = -HW2 - 0.005
    B.box("sw0", (xw, 0, zc), (0.04, ww, wh))
    B.box("sw2", (xw - 0.015, 0, zc), (0.02, ww - 0.06, wh - 0.06))
    for i in range(1, 6):
        B.box("wood", (xw - 0.04, -ww / 2 + i * ww / 6, zc), (0.025, 0.03, wh), ref=0.2)
    for j in range(1, 4):
        B.box("wood", (xw - 0.04, 0, zc - wh / 2 + j * wh / 4), (0.025, ww, 0.03), ref=0.2)
    for sy in (-1, 1):
        B.box("wood", (xw - 0.03, sy * (ww / 2 + 0.08), zc), (0.12, 0.15, wh + 0.3), bevel=0.01, orient="long", ends=True)
    B.box("wood", (xw - 0.03, 0, zc + wh / 2 + 0.1), (0.12, ww + 0.4, 0.15), bevel=0.01, orient="long", ends=True)
    B.box("wood", (xw - 0.07, 0, zc - wh / 2 - 0.1), (0.2, ww + 0.45, 0.09), bevel=0.01, orient="long", ends=True)
    fx = -HW2 + 0.3                                                          # the form and the bolt, just inside the glass
    C.frustum(B, "sw5", (fx, 0.35, zc - 0.5), (fx, 0.35, zc + 0.1), 0.17, 0.14, n=10, ref=0.3, smooth=True)
    C.frustum(B, "sw5", (fx, 0.35, zc + 0.1), (fx, 0.35, zc + 0.28), 0.14, 0.05, n=10, ref=0.3, smooth=True)
    B.box("wood", (fx, 0.35, zc - 0.55), (0.03, 0.03, 0.1))
    C.frustum(B, "sw3", (fx + 0.05, -0.55, zc - 0.5), (fx + 0.05, -0.55, zc - 0.1), 0.18, 0.18, n=10, ref=0.3, smooth=True)


def small_window(B, face, u, zc, w=0.5, h=0.62, base=0.0):
    """A small mullioned window in a timber frame (proud of the wall at `base`), dark glass."""
    def at(uu, vv, n):
        return {"R": (uu, -(HD2 + n), vv), "B": (HW2 + n, uu, vv)}[face]

    def size(a, t, c):
        return (a, t, c) if face == "R" else (t, a, c)
    B.box("sw0", at(u, zc, 0.005), size(w, 0.03, h))
    B.box("sw2", at(u, zc, 0.02), size(w - 0.04, 0.02, h - 0.04))
    B.box("wood", at(u, zc, 0.04), size(w, 0.025, 0.03))
    B.box("wood", at(u, zc, 0.04), size(0.03, 0.025, h))
    for k in (-1, 1):
        B.box("wood", at(u + k * (w / 2 + 0.06), zc, 0.04), size(0.12, 0.08, h + 0.2), bevel=0.008, ref=0.4)
        B.box("wood", at(u, zc + k * (h / 2 + 0.06), 0.04), size(w + 0.24, 0.08, 0.12), bevel=0.008, ref=0.4)


def windows(B):
    small_window(B, "R", -0.5, 3.65)
    small_window(B, "R", 1.1, 3.65)
    small_window(B, "B", -1.0, 3.7)
    # the back gable's small ground-floor window (brick storey; its walls are at HW, not HW2)
    xg = HW + 0.0
    B.box("sw0", (xg + 0.005, 1.0, 1.35), (0.04, 0.5, 0.62))
    B.box("sw2", (xg + 0.02, 1.0, 1.35), (0.02, 0.46, 0.58))
    B.box("wood", (xg + 0.04, 1.0, 1.35), (0.025, 0.5, 0.03))
    B.box("wood", (xg + 0.04, 1.0, 1.35), (0.025, 0.03, 0.62))
    for k in (-1, 1):
        B.box("wood", (xg + 0.04, 1.0 + k * 0.31, 1.35), (0.08, 0.12, 0.84), bevel=0.008, ref=0.4)
        B.box("wood", (xg + 0.04, 1.0, 1.35 + k * 0.37), (0.08, 0.74, 0.12), bevel=0.008, ref=0.4)
    # the thin downpipe down the back right corner, from the eaves to the ground
    px, py = HW2 + 0.1, -(HD2 + 0.12)
    B.box("sw1", (px, py, ZH / 2 - 0.1), (0.07, 0.07, ZH + 0.1), bevel=0.01, orient="long", ends=True)
    for z in (0.4, 1.6, 2.7, 3.8):
        B.box("sw1", (px - 0.02, py + 0.06, z), (0.05, 0.14, 0.03))


# ------------------------------------------------------------------ roof: clay tile
def tile_slope(B, s, x0, x1):
    def P(t, x):
        return Vector((x, s * ROOF_HW * (1 - t), ZE + ROOF_HW * PITCH * t))

    def Q(t, x):
        return P(t, x) + Vector((0, 0, TILE_V))
    n_out = Vector((0, s * PITCH, 1)).normalized()
    up = Vector((0, -s, PITCH)).normalized()
    ref = 3.0
    slope = (Q(1, 0) - Q(0, 0)).length
    nu = max(1, round((x1 - x0) / 1.2))
    nt = max(1, round(slope / 1.5))
    u0, v0, u1, v1 = bh.tile_uv_rect("tile")
    for i in range(nu):
        xa, xb = x0 + (x1 - x0) * i / nu, x0 + (x1 - x0) * (i + 1) / nu
        for j in range(nt):
            ta, tb = j / nt, (j + 1) / nt
            f = B.quad([B.bm.verts.new(Q(ta, xa)), B.bm.verts.new(Q(ta, xb)), B.bm.verts.new(Q(tb, xb)), B.bm.verts.new(Q(tb, xa))], n_out)
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, slope * (tb - ta) / ref)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                a = (l.vert.co.x - xa) / ref
                b = (l.vert.co - Q(ta, xa)).dot(up) / ref
                l[B.uv].uv = (u0 + (ou + min(fw, max(0, a))) * (u1 - u0), v0 + (ov + min(fh, max(0, b))) * (v1 - v0))
            f[B.kind] = bh.KIND["tile"]
    under = [B.bm.verts.new(P(0, x0)), B.bm.verts.new(P(0, x1)), B.bm.verts.new(P(1, x1)), B.bm.verts.new(P(1, x0))]
    B.assign([B.quad(under, -n_out)], "wood", ref=1.5)
    e = [B.bm.verts.new(P(0, x0)), B.bm.verts.new(P(0, x1)), B.bm.verts.new(Q(0, x1)), B.bm.verts.new(Q(0, x0))]
    B.assign([B.quad(e, (0, s, -0.3))], "tile", ref=2.0)
    for sx, xx in ((-1, x0), (1, x1)):
        end = [B.bm.verts.new(P(0, xx)), B.bm.verts.new(P(1, xx)), B.bm.verts.new(Q(1, xx)), B.bm.verts.new(Q(0, xx))]
        B.assign([B.quad(end, (sx, 0, 0))], "tile", ref=2.0)


def roof(B):
    for s in (-1, 1):
        tile_slope(B, s, -XR, XR)
    n = int(2 * XR / 0.3)
    for i in range(n):
        xa = -XR + 2 * XR * i / n
        xb = -XR + 2 * XR * (i + 1) / n
        r = 0.13 if i % 2 else 0.125
        C.frustum(B, "tile", (xa, 0, ZR + 0.04), (xb + 0.01, 0, ZR + 0.04), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):
        x = sx * (XR + 0.01)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.07), ZE - 0.12 - 0.07 * PITCH), (x, 0.0, ZR + 0.06), 0.06, 0.17, bevel=0.008)
        B.box("wood", (x, 0, ZR + 0.12), (0.09, 0.1, 0.14), bevel=0.01, ref=0.5)
    for sy in (-1, 1):
        for x in np.linspace(-HW2 + 0.3, HW2 - 0.3, 6):
            B.box("wood", (x, sy * (ROOF_HW - 0.15), ZE + 0.02), (0.08, 0.38, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)


def chimney(B):
    """A slim brick stack up the middle of the back gable from the ground, above the ridge, with a pot and a little smoke."""
    global SMOKE
    zb = 0.0
    C.panel_wall(B, "brick", (CH_X1, -CH_HW, 0), (CH_X1, CH_HW, 0), zb, CH_TOP, (1, 0, 0), ref=BRICK_REF, du=0.6, dv=2.0, row=BRICK_ROW)
    C.panel_wall(B, "brick", (CH_X0, -CH_HW, 0), (CH_X0, CH_HW, 0), zb, CH_TOP, (-1, 0, 0), ref=BRICK_REF, du=0.6, dv=2.0, row=BRICK_ROW)
    for sy in (-1, 1):
        C.panel_wall(B, "brick", (CH_X0, sy * CH_HW, 0), (CH_X1, sy * CH_HW, 0), zb, CH_TOP, (0, sy, 0), ref=BRICK_REF, du=0.65, dv=2.0, row=BRICK_ROW)
    cx = (CH_X0 + CH_X1) / 2
    for sy in (-1, 1):                                                       # the stack's broad foot, where it leaves the ground
        B.box("brick", (cx, sy * (CH_HW + 0.05), 0.5), (CH_X1 - CH_X0 + 0.06, 0.1, 1.0), ref=0.4)
    B.box("brick", (cx, 0, CH_TOP - 0.05), (CH_X1 - CH_X0 + 0.1, 2 * CH_HW + 0.1, 0.1), ref=0.4)                  # corbelled courses
    B.box("stone", (cx, 0, CH_TOP + 0.05), (CH_X1 - CH_X0 + 0.16, 2 * CH_HW + 0.16, 0.1), bevel=0.015, ref=0.5)    # the cap
    C.frustum(B, "sw6", (cx, 0, CH_TOP + 0.1), (cx, 0, CH_TOP + 0.34), 0.13, 0.1, n=10, ref=(0.5, 0.5), smooth=True)  # the pot
    C.frustum(B, "sw6", (cx, 0, CH_TOP + 0.34), (cx, 0, CH_TOP + 0.38), 0.14, 0.14, n=10, ref=(0.5, 0.2), caps=(True, False))
    C.frustum(B, "sw0", (cx, 0, CH_TOP + 0.375), (cx, 0, CH_TOP + 0.38), 0.08, 0.08, n=10)
    SMOKE = Vector((cx, 0.0, CH_TOP + 0.44))


def build():
    B = C.Builder()
    lower_walls(B)
    upper_walls(B)
    front(B)
    windows(B)
    roof(B)
    chimney(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("brick", "plaster", "tile", "timber")}
DK["stone"] = C.ratio(STONE["stone"])


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["brick"]:
        damp = (1 - bh._sm(0.1, 0.9, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["brick"], 0.9 * damp + 0.35 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        m = max(0.0, bh.vnoise3(p, 0.25) * 1.4 - 0.5) * (1 - bh._sm(0.1, 0.6, p.z))
        rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.05 * m), rgb[2] * (1 - 0.4 * m))
        if p.x > CH_X0 - 0.1 and p.z > ZR - 0.3 and abs(p.y) < 0.5:         # soot on the chimney, strongest at the top
            so = min(1.0, bh._sm(CH_TOP - 1.2, CH_TOP, p.z) + 0.4 * bh.vnoise3(p, 0.2))
            k_ = 1 - 0.8 * so
            rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
    elif kd == K["plaster"]:
        damp = bh._sm(ZG, ZG + 0.9, p.z)                                    # staining under the jetty-top and down from the eaves
        rgb = to_dark(rgb, DK["plaster"], 0.5 * (1 - damp) + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:                                         # the north (modelled +y) slope: moss
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.14 * m), rgb[2] * (1 - 0.3 * m))
        rgb = to_dark(rgb, DK["tile"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.2 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    elif kd == K["stone"]:
        damp = (1 - bh._sm(0.0, 0.4, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.3 * bh.vnoise3(p, 0.3))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "tailor-brick.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "brick": lambda h, w: C.tex_brick(h, w, PAL["brick"]),
        "plaster": lambda h, w: C.swatch_cell("plaster", h, w, PAL["plaster"]["base"]),
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, STONE["stone"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("TAILOR_TRIANGLES", tris)
    print("TAILOR_BYTES", os.path.getsize(out))
    print("TAILOR_OUT", out)


if __name__ == "__main__":
    main()
