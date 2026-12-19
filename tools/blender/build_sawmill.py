"""The Sawmill (building id "sawmill", model id "sawmill-timber"), built to its look sheet and spec:
docs/art/sheets/sawmill.png and sawmill.md.

    blender --background --python tools/blender/build_sawmill.py -- [--out PATH]

A long two-storey timber mill of dark weathered vertical planks on a low stone footing, 4.4 m across the gables and 6.4 m long, the
ridge running front to back, under steep ochre-brown wooden shingles at 40 degrees. A short square stone stack stands on the peak
of the back gable (`smoke_point` on it). Front gable: a pair of wide plank doors, centred, under a small hayloft hatch with a bale
of hay, a ledge and a short hoist beam with a pulley; a stack of five round logs on two chocks left of the doors, their cut ends
showing growth rings (the long sides are bark); a neat stack of sawn boards right of them. Right side: a big undershot timber
waterwheel, spoked and paddled, as tall as the eaves, at the middle of the wall on a stout axle carried outboard on an A-frame,
its lower rim in a narrow plank-lined water channel that runs the whole foot of the wall; one small shuttered window each side of
the wheel on each floor, upper over lower. Back: the stack on the peak, one shuttered window on each floor, the wheel edge-on and
the channel end at the left foot.

Slips in the sheet, as the spec says: the hoist beam is short and the hatch shows a bale of hay (both kept as drawn).

Water measures a dull grey (#66655c) off the sheet; it is darkened and cooled towards slate blue here (sRGB 0.20, 0.27, 0.34).

Modelled with the ridge along X and the doors on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [4.4, 6.4].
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

bh.rng.seed(931)
rng = bh.rng

L, D = 6.4, 4.4
HW, HD = L / 2, D / 2
ZH = 5.0
Z0 = 0.3                           # the planks stand on a stone footing this high
PITCH = 0.839                      # 40 degrees
EAVE, GABLE = 0.45, 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
ST = 0.07
ZR = ZA + ST * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
WHEEL_R, WHEEL_Z = 2.3, 2.45
WHEEL_Y = -(HD + 0.65)
CH_Y0, CH_Y1 = -(HD + 0.05), -(HD + 1.2)       # the channel's inner and outer sides
CH_TOP, WATER_Z = 0.5, 0.36
DOOR_HALF, DOOR_H = 0.95, 2.3
CH_X0, CH_X1 = HW - 0.85, HW - 0.15
CH_TOP_Z = ZR + 0.85
SMOKE = None

TILES = {
    "planks": (0, 256, 256, 512),
    "shingle": (256, 256, 512, 512),
    "stone": (0, 128, 256, 256),
    "wood": (256, 128, 512, 256),
    "boards": (256, 40, 512, 128),
    "ends": (0, 0, 128, 128),
    "bark": (128, 0, 256, 128),
}
PAL = C.palette("sawmill")
SWATCHES = [
    (0.030, 0.030, 0.034),    # 0 dark: hatch, window panes, the water's shadow
    (0.14, 0.14, 0.16),       # 1 iron: hinges, straps, the pulley
    (0.20, 0.27, 0.34),       # 2 water: darkened and cooled towards slate blue from the sheet's dull grey #66655c
    (0.62, 0.52, 0.30),       # 3 hay (judged by eye)
    (0.50, 0.25, 0.17),       # 4 clay: the stack's cap
    (0.44, 0.37, 0.24),       # 5 rope
]


def planks_cell(h, w):
    return C.swatch_cell("timber", h, w, PAL["timber"]["base"], rot=1) * 0.88


def boards_cell(h, w):
    a = C.swatch_cell("timber", h, w, PAL["logs"]["light"])
    r = np.random.default_rng(932)
    rows = 8
    rh = h // rows
    for ry in range(rows):
        a[ry * rh:(ry + 1) * rh] *= 0.9 + 0.15 * r.random()
        a[ry * rh:ry * rh + 2] *= 0.6
    return np.clip(a, 0, 1)


def bark_cell(h, w):
    """Rough bark in long furrows, darker than the cut wood, from the palette's log colours."""
    dark, base = np.array(PAL["logs"]["dark"]), np.array(PAL["logs"]["base"])
    t = bh.fbm(h, w, 3, 24, 4, 933)
    furrow = np.clip(0.5 + 0.9 * (t - 0.5), 0, 1)
    col = (dark * 0.75 + (base - dark) * 0.5 * furrow[..., None] * 1.0) * (0.75 + 0.5 * furrow)[..., None]
    return np.clip(col, 0, 1)


def ends_cell(h, w):
    """The cut end of a log: growth rings round an off-centre pith, a few radial checks, a dark bark rim."""
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w * 0.52, h * 0.48
    dx, dy = (xx - cx) / w, (yy - cy) / h
    r = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    r = r * (1 + 0.06 * np.sin(ang * 3 + 1.0) + 0.04 * (bh.fbm(h, w, 4, 4, 2, 934) - 0.5) * 4)
    rings = 0.5 + 0.5 * np.sin(r * 2 * np.pi * 14 + 4.0 * (bh.fbm(h, w, 5, 5, 2, 935) - 0.5))
    heart, sap = np.array(PAL["logs"]["dark"]) * 1.1, np.array(PAL["logs"]["light"])
    base = heart + (sap - heart) * np.clip(r * 2.0, 0, 1)[..., None]
    col = base * (0.62 + 0.5 * rings)[..., None]
    for a0, ln in ((0.7, 0.38), (2.6, 0.3), (4.3, 0.42)):
        d_ang = np.abs(((ang - a0 + np.pi) % (2 * np.pi)) - np.pi)
        crack = np.exp(-(d_ang * r * w / 3.5) ** 2) * (r < ln) * (r > 0.03)
        col = col * (1 - 0.4 * crack)[..., None]
    bark = np.clip((r - 0.44) * 14, 0, 1)
    col = col * (1 - 0.7 * bark)[..., None] + np.array(PAL["logs"]["dark"]) * 0.45 * (0.7 * bark)[..., None]
    return np.clip(col, 0, 1)


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def log(B, p0, p1, r):
    """A round log lying between p0 and p1: bark along its length, growth rings on both cut ends."""
    faces = C.frustum(B, "bark", p0, p1, r, r, n=10, ref=(1.0, 0.5))
    u0, v0, u1, v1 = bh.tile_uv_rect("ends")
    for f in faces[-2:]:
        f.normal_update()
        f[B.kind] = bh.KIND["ends"]
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        a, b = [i for i in range(3) if i != ax]
        ca = sum(l.vert.co[a] for l in f.loops) / len(f.loops)
        cb = sum(l.vert.co[b] for l in f.loops) / len(f.loops)
        ox, oy = rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06)
        for l in f.loops:
            u = 0.5 + ox + (l.vert.co[a] - ca) / (2.4 * r)
            v = 0.5 + oy + (l.vert.co[b] - cb) / (2.4 * r)
            l[B.uv].uv = (u0 + max(0.0, min(1.0, u)) * (u1 - u0), v0 + max(0.0, min(1.0, v)) * (v1 - v0))


def shuttered(B, ax, s, u, zc, w=0.4, h=0.55):
    """A small shuttered window: dark pane, timber frame, two leaves swung open flat against the planks."""
    def put(tile, n, a, th, hh, zz, du=0.0, **kw):
        if ax == "y":
            return B.box(tile, (u + du, s * (HD + n), zz), (a, th, hh), **kw)
        return B.box(tile, (s * (HW + n), u + du, zz), (th, a, hh), **kw)
    put("sw0", 0.02, w, 0.05, h, zc)
    put("wood", 0.05, w + 0.2, 0.09, 0.08, zc + h / 2 + 0.04, bevel=0.008, ref=0.4)
    put("wood", 0.07, w + 0.26, 0.13, 0.07, zc - h / 2 - 0.04, bevel=0.008, ref=0.4)
    for sd in (-1, 1):
        put("wood", 0.05, 0.08, 0.09, h + 0.08, zc, du=sd * (w / 2 + 0.04), bevel=0.008, ref=0.4)
        for k in range(2):                                                                   # the leaf: two boards and two ledges
            put("wood", 0.1, 0.1, 0.04, h + 0.12, zc, du=sd * (w / 2 + 0.2 + k * 0.1), bevel=0.005, ref=0.3)
        for z in (zc - h * 0.3, zc + h * 0.3):
            put("wood", 0.13, 0.24, 0.03, 0.06, z, du=sd * (w / 2 + 0.25), ref=0.3)
    put("wood", 0.045, w, 0.03, 0.03, zc, ref=0.3)
    put("wood", 0.045, 0.03, 0.03, h, zc, ref=0.3)


def walls(B):
    n_long, n_gable = int(L / 0.2), int(D / 0.2)
    C.plank_wall(B, "planks", (-HW, HD, 0), (HW, HD, 0), n_long, lambda u: ZH, (0, 1, 0), z0=Z0)
    C.plank_wall(B, "planks", (HW, -HD, 0), (-HW, -HD, 0), n_long, lambda u: ZH, (0, -1, 0), z0=Z0)
    C.plank_wall(B, "planks", (HW, -HD, 0), (HW, HD, 0), n_gable, lambda u: peak_y(-HD + 2 * HD * u), (1, 0, 0), z0=Z0)
    C.plank_wall(B, "planks", (-HW, -HD, 0), (-HW, HD, 0), n_gable, lambda u: peak_y(-HD + 2 * HD * u), (-1, 0, 0), z0=Z0)
    # a low footing of stone, all round, and corner posts
    for sy in (-1, 1):
        B.box("stone", (0, sy * (HD + 0.04), Z0 / 2), (L + 0.18, 0.2, Z0 + 0.02), bevel=0.02, edges="vtop", ref=(1.6, 0.6), jitter=0.005)
    for sx in (-1, 1):
        B.box("stone", (sx * (HW + 0.04), 0, Z0 / 2), (0.2, D, Z0 + 0.02), bevel=0.02, edges="vtop", ref=(1.6, 0.6), jitter=0.005)
        for sy in (-1, 1):
            B.box("wood", (sx * (HW + 0.03), sy * (HD + 0.03), ZH / 2 + 0.1), (0.16, 0.16, ZH - 0.1), bevel=0.01, orient="long", ends=True)
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD + 0.05), ZH - 0.08), (L + 0.2, 0.09, 0.16), bevel=0.01, orient="long", ends=True)
    # windows: one each side of the wheel on each floor of the right wall, and the same on the left; one a floor on the back gable
    for sy in (-1, 1):
        for u in (-2.65, 2.65):
            shuttered(B, "y", sy, u, 1.5)
            shuttered(B, "y", sy, u, 3.8)
    shuttered(B, "x", 1, 0.0, 1.5)
    shuttered(B, "x", 1, 0.0, 3.8)


def doors(B):
    """A pair of wide plank doors, centred, a hayloft hatch over them with a ledge, a bale of hay and a short hoist beam."""
    x = -HW
    for sy in (-1, 1):
        B.box("wood", (x - 0.07, sy * (DOOR_HALF + 0.1), Z0 + DOOR_H / 2 + 0.1), (0.14, 0.2, DOOR_H + 0.2), bevel=0.012, orient="long", ref=0.8)
    B.box("wood", (x - 0.08, 0, Z0 + DOOR_H + 0.14), (0.16, 2 * DOOR_HALF + 0.5, 0.2), bevel=0.012, orient="long", ref=0.8)
    for sy in (-1, 1):                                                                       # two leaves, each of vertical boards
        for k in range(4):
            B.box("wood", (x - 0.03, sy * (0.12 + (k + 0.5) * (DOOR_HALF - 0.12) / 4), Z0 + DOOR_H / 2), (0.07, (DOOR_HALF - 0.12) / 4 - 0.01, DOOR_H),
                  bevel=0.006, orient="long", ref=0.8)
        for z in (Z0 + 0.45, Z0 + DOOR_H - 0.45):
            B.box("wood", (x - 0.08, sy * (DOOR_HALF / 2 + 0.05), z), (0.04, DOOR_HALF - 0.1, 0.1), bevel=0.006, ref=0.5)
            B.box("sw1", (x - 0.11, sy * (DOOR_HALF / 2 + 0.05), z), (0.02, DOOR_HALF - 0.14, 0.05))
        B.box("sw1", (x - 0.1, sy * 0.1, Z0 + 1.1), (0.03, 0.03, 0.12))
    B.box("stone", (x - 0.25, 0, 0.07), (0.5, 2 * DOOR_HALF + 0.4, 0.14), bevel=0.012, edges="vtop", ref=(1.0, 1.0))            # the threshold
    # the hayloft hatch
    hz0, hz1, hw = 3.15, 4.35, 0.58
    B.box("sw0", (x - 0.02, 0, (hz0 + hz1) / 2), (0.05, 2 * hw, hz1 - hz0))
    for sy in (-1, 1):
        B.box("wood", (x - 0.07, sy * (hw + 0.07), (hz0 + hz1) / 2), (0.12, 0.14, hz1 - hz0 + 0.28), bevel=0.01, orient="long", ref=0.6)
    B.box("wood", (x - 0.07, 0, hz1 + 0.07), (0.12, 2 * hw + 0.28, 0.14), bevel=0.01, ref=0.6)
    B.box("wood", (x - 0.07, 0, hz0 - 0.07), (0.12, 2 * hw + 0.28, 0.14), bevel=0.01, ref=0.6)
    C.sphere(B, "sw3", (x - 0.16, 0.0, hz0 + 0.32), (0.3, 0.46, 0.3), seg=9, rings=5)                                       # the bale of hay
    for k in range(3):
        B.box("sw3", (x - 0.3 + k * 0.01, -0.2 + k * 0.2, hz0 + 0.08), (0.34, 0.025, 0.04), jitter=0.01)
    B.box("wood", (x - 0.34, 0, hz0 - 0.08), (0.6, 2 * hw + 0.3, 0.07), bevel=0.01, orient="long", ref=0.6)                  # the ledge
    for sy in (-1, 1):
        B.beam((x - 0.02, sy * (hw - 0.05), hz0 - 0.5), (x - 0.58, sy * (hw - 0.05), hz0 - 0.1), 0.07, 0.07, bevel=0.008)
    # a short hoist beam with a pulley and a rope to the bale
    B.box("wood", (x - 0.42, 0, hz1 + 0.34), (0.8, 0.12, 0.12), bevel=0.01, orient="long", ref=0.6)
    B.beam((x - 0.05, 0, hz1 + 0.16), (x - 0.5, 0, hz1 + 0.3), 0.07, 0.07, bevel=0.008)
    C.frustum(B, "sw1", (x - 0.72, -0.07, hz1 + 0.2), (x - 0.72, 0.07, hz1 + 0.2), 0.08, 0.08, n=10)
    B.box("sw5", (x - 0.72, 0, hz1 - 0.3), (0.02, 0.02, 0.95))
    B.box("sw5", (x - 0.44, 0, hz1 - 0.3), (0.02, 0.02, 1.0), rotm=Matrix.Rotation(0.0, 3, "Y"))


def wheel(B):
    cx, cz, R, y = 0.0, WHEEL_Z, WHEEL_R, WHEEL_Y
    ys = CH_Y1 - 0.28
    C.frustum(B, "wood", (cx, -HD + 0.05, cz), (cx, ys, cz), 0.13, 0.13, n=10, ref=(0.5, 0.5))           # the stout axle, wall to A-frame
    C.frustum(B, "wood", (cx, y - 0.3, cz), (cx, y + 0.3, cz), 0.26, 0.26, n=12, ref=(0.5, 0.5))
    for yy in (y - 0.26, y + 0.26):
        for k in range(8):
            a = 2 * math.pi * k / 8 + 0.2
            rm = R / 2
            B.box("wood", (cx + math.sin(a) * rm, yy, cz + math.cos(a) * rm), (R - 0.2, 0.08, 0.1), rotm=Matrix.Rotation(a - math.pi / 2, 3, "Y"),
                  bevel=0.01, orient="long", ref=0.8)
    for yy in (y - 0.34, y + 0.34):
        for k in range(18):
            a = 2 * math.pi * (k + 0.5) / 18
            B.box("wood", (cx + math.sin(a) * (R - 0.08), yy, cz + math.cos(a) * (R - 0.08)), (2 * math.pi * R / 18 + 0.04, 0.1, 0.18),
                  rotm=Matrix.Rotation(a, 3, "Y"), bevel=0.01, orient="long", ref=0.8)
    for k in range(18):
        a = 2 * math.pi * k / 18
        B.box("wood", (cx + math.sin(a) * (R - 0.02), y, cz + math.cos(a) * (R - 0.02)), (0.26, 0.76, 0.05), rotm=Matrix.Rotation(a + 0.3, 3, "Y"),
              bevel=0.008, ref=0.7)
    # the A-frame carrying the axle outboard of the channel
    for sx in (-1, 1):
        B.beam((cx + sx * 0.65, ys, 0.0), (cx + sx * 0.08, ys, cz - 0.12), 0.14, 0.16, bevel=0.012)
    B.box("wood", (cx, ys, cz - 0.3), (1.0, 0.14, 0.1), bevel=0.01, ref=0.5)
    B.box("wood", (cx, ys, cz + 0.02), (0.4, 0.2, 0.26), bevel=0.012, ref=0.5)


def channel(B):
    """A narrow plank-lined channel along the whole foot of the right wall: a floor, two plank sides and the end boards, the water just
    below the top, with the wheel's lower rim in it."""
    yc = (CH_Y0 + CH_Y1) / 2
    wy = CH_Y0 - CH_Y1
    B.box("wood", (0, yc, 0.08), (L, wy, 0.1), ref=(1.4, 0.5))
    for yo in (CH_Y0, CH_Y1):
        for k in range(4):
            B.box("wood", (0, yo, 0.1 + k * 0.12 + 0.05), (L, 0.08, 0.115), bevel=0.006, orient="long", ref=(1.6, 0.4))
        for xx in np.linspace(-HW + 0.15, HW - 0.15, 7):
            B.box("wood", (xx, yo + (0.07 if yo == CH_Y1 else -0.0), CH_TOP / 2 + 0.03), (0.12, 0.13, CH_TOP + 0.08), bevel=0.01, orient="long", ref=0.6, ends=True)
    for sx in (-1, 1):
        for k in range(4):
            B.box("wood", (sx * (HW - 0.04), yc, 0.1 + k * 0.12 + 0.05), (0.08, wy, 0.115), bevel=0.006, ref=0.5)
    B.box("sw2", (0, yc, WATER_Z - 0.02), (L - 0.2, wy - 0.1, 0.04))                                              # the water, below the plank tops


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "shingle", s, -XR, XR, ROOF_HW, ZE, PITCH, ST, 2.4, under="wood", du=1.3, dv=1.7)
    for sx in (-1, 1):
        x = sx * (XR + 0.02)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.06), ZE - 0.1 - 0.06 * PITCH), (x, 0.0, ZR + 0.05), 0.06, 0.2, bevel=0.01)
    B.box("wood", (0, 0, ZR + 0.06), (2 * XR + 0.1, 0.16, 0.14), bevel=0.012, orient="long", ref=0.8)         # the ridge board
    for sy in (-1, 1):                                                                                          # rafter ends under the eaves
        for x in np.linspace(-HW + 0.25, HW - 0.25, 7):
            B.box("wood", (x, sy * (ROOF_HW - 0.2), ZE + 0.02), (0.08, 0.45, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)
    for sx in (-1, 1):                                                                                          # gable brackets
        B.box("wood", (sx * (HW + 0.1), 0, ZH + 0.3), (0.12, 0.12, 0.25), bevel=0.008, ref=0.4)


def chimney(B):
    """A short square stone stack on the peak of the back gable, with a clay cap."""
    global SMOKE
    cx = (CH_X0 + CH_X1) / 2
    zb = ZA - 0.9
    B.box("stone", (cx, 0, (zb + CH_TOP_Z) / 2), (CH_X1 - CH_X0, 0.7, CH_TOP_Z - zb), bevel=0.025, edges="vtop", ref=(1.0, 1.0), jitter=0.006)
    B.box("sw4", (cx, 0, CH_TOP_Z + 0.04), (CH_X1 - CH_X0 + 0.12, 0.82, 0.08), bevel=0.012)
    B.box("sw0", (cx, 0, CH_TOP_Z + 0.082), (CH_X1 - CH_X0 - 0.2, 0.5, 0.01))
    SMOKE = Vector((cx, 0.0, CH_TOP_Z + 0.2))


def stacks(B):
    # five round logs on two chocks, left of the doors (modelled +y): three below, two above, their ends facing front
    r = 0.24
    x1, x0 = -HW - 0.12, -HW - 1.62
    cy = 1.95
    for xx in (x0 + 0.3, x1 - 0.3):
        B.box("wood", (xx, cy + 0.25, 0.06), (0.16, 1.3, 0.12), bevel=0.008, orient="long", ref=0.5)
    for k in range(3):
        d = rng.uniform(-0.04, 0.0)
        log(B, (x0 + d, cy + (k - 1) * 0.5 * 0.98, 0.12 + r), (x1 + d * 0.5, cy + (k - 1) * 0.5 * 0.98, 0.12 + r), r)
    for k in range(2):
        d = rng.uniform(-0.04, 0.0)
        log(B, (x0 + d, cy + (k - 0.5) * 0.5 * 0.98, 0.12 + r + 0.43), (x1 + d * 0.5, cy + (k - 0.5) * 0.5 * 0.98, 0.12 + r + 0.43), r)
    # a neat stack of sawn boards on bearers, right of the doors (modelled -y)
    bx, by = -HW - 0.85, -1.95
    for yy in (-0.38, 0.38):
        B.box("wood", (bx, by + yy, 0.06), (1.35, 0.1, 0.12), bevel=0.008, orient="long", ref=0.5)
    for k in range(7):
        B.box("boards", (bx + rng.uniform(-0.02, 0.02), by, 0.15 + k * 0.095), (1.3, 0.9, 0.085), bevel=0.006, orient="long", ref=(1.2, 0.5))
        if k < 6:
            for yy in (-0.38, 0.38):
                B.box("wood", (bx, by + yy, 0.2 + k * 0.095), (1.2, 0.05, 0.015))


def build():
    B = C.Builder()
    walls(B)
    doors(B)
    wheel(B)
    channel(B)
    roof(B)
    chimney(B)
    stacks(B)
    return B


DK = {k: C.ratio(PAL[k]) for k in ("timber", "shingle", "stone", "logs")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["planks"] or kd == K["wood"]:
        base = 0.35 * (1 - bh._sm(0.2, 1.6, p.z)) + 0.2 * bh.vnoise3(p, 0.5)
        near = (1 - bh._sm(1.6, 3.4, abs(p.x))) if p.y < -HD + 0.6 else 0.0                                       # greyer and wetter by the wheel and the channel
        wet = near * (1 - bh._sm(0.5, 3.6, p.z))
        rgb = to_dark(rgb, DK["timber"], base + 0.75 * wet)
        if wet > 0.05:
            rgb = (rgb[0] * (1 - 0.1 * wet), rgb[1] * (1 - 0.02 * wet), rgb[2] * (1 + 0.04 * wet))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.5)
    elif kd == K["stone"]:
        damp = (1 - bh._sm(0.0, 0.9, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["stone"], 0.7 * damp + 0.3 * bh.vnoise3(p, 0.3))
        so = bh._sm(CH_TOP_Z - 1.2, CH_TOP_Z, p.z)
        if p.z > ZA - 0.5:
            rgb = to_dark(rgb, DK["stone"], 0.75 * so)
    elif kd == K["shingle"]:
        if n.z > 0.2 and n.y > 0.2:                                                                    # the north slope: moss
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.1 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["shingle"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["boards"]:
        rgb = to_dark(rgb, DK["logs"], 0.2 * bh.vnoise3(p, 0.3))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "sawmill-timber.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "planks": planks_cell,
        "shingle": lambda h, w: C.swatch_cell("shingle", h, w, PAL["shingle"]["base"]),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["light"]),
        "boards": boards_cell,
        "ends": ends_cell,
        "bark": bark_cell,
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("SAWMILL_TRIANGLES", tris)
    print("SAWMILL_BYTES", os.path.getsize(out))
    print("SAWMILL_OUT", out)


if __name__ == "__main__":
    main()
