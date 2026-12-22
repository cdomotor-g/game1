"""The Oil Derrick (building id "oil-derrick", model id "oil-derrick-timber"), built to its look sheet and spec:
docs/art/sheets/oil-derrick.png and oil-derrick.md.

    blender --background --python tools/blender/build_oil_derrick.py -- [--out PATH]

A small one-storey plank engine house, 3.2 m across the gables and 4.0 m long (`walls` [3.2, 4.0]), the ridge running front to back,
under a plain shingle roof at 30 degrees, a plank door centred on the front gable, one shuttered window in the middle of the right wall,
an iron stovepipe on the peak of the back gable (`smoke_point` on it). Beside it, on the right, a tall four-legged cross-braced timber
derrick tapering to a small crown with a sheave, a rope running from the crown down to an anchor on the ground. At the front left an oil
pool ringed with stones, a walking beam on an A-frame over it with its rod going down into the pool, and black tar-stained ground
spreading from the pool and the derrick's foot. Behind, on the left, two riveted iron storage tanks with domed lids and a ladder
inside a low brick bund, a barrel beside them.

Slips in the sheet, as the spec says: the hut's door is left of the middle in the drawing (centred here); the oil pool shows only on the
front and right views (it stays at the front left here).

Modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the hall. The derrick is built up from its four feet, never from mid-air.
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

bh.rng.seed(1403)
rng = bh.rng

L, D = 4.0, 3.2
HW, HD = L / 2, D / 2
ZH = 2.15
PITCH = 0.577                        # 30 degrees
EAVE, GABLE = 0.4, 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TT = 0.07
ZR = ZA + TT * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
Z0 = 0.1
DOOR_HALF, DOOR_H = 0.45, 1.8
CROWN = 0.02
PIPE_X = HW - 0.45
PIPE_TOP = ZR + 1.35

# the derrick
DX, DY = 0.9, -3.45                  # base centre (right of the hut, toward the back)
DH = 10.2
B0, B1 = 1.3, 0.36                   # half-width of the base and of the crown
POOL = (-5.0, 2.2)
POOL_R = (1.25, 0.95)

TILES = {
    "planks": (0, 256, 256, 512),
    "shingle": (256, 256, 512, 512),
    "iron": (0, 128, 256, 256),
    "brick": (256, 128, 512, 256),
    "wood": (0, 0, 256, 128),
    "ground": (256, 40, 512, 128),
}
PAL = C.palette("oil-derrick")
SWATCHES = [
    (0.020, 0.018, 0.018),    # 0 dark: shutter gaps, the pipes' bores
    (0.14, 0.14, 0.16),       # 1 iron straps and hinges
    (0.012, 0.012, 0.016),    # 2 crude oil, flat and opaque (judged by eye from the card)
    (0.030, 0.026, 0.024),    # 3 tar stain on the ground (judged by eye from the card)
    (0.12, 0.12, 0.13),       # 4 rope and cable, dark
    (0.30, 0.28, 0.26),       # 5 pool stones (judged by eye)
]


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


# ------------------------------------------------------------------ the engine house
def window(B, ax, s, u, zc, w=0.5, h=0.6):
    def put(tile, n, a, th, hh, zz, du=0.0, **kw):
        if ax == "y":
            return B.box(tile, (u + du, s * (HD + n), zz), (a, th, hh), **kw)
        return B.box(tile, (s * (HW + n), u + du, zz), (th, a, hh), **kw)
    put("wood", 0.04, w + 0.2, 0.08, 0.09, zc + h / 2 + 0.07, bevel=0.008, ref=0.4)
    put("wood", 0.06, w + 0.26, 0.12, 0.08, zc - h / 2 - 0.06, bevel=0.008, ref=0.4)
    for sd in (-1, 1):
        put("wood", 0.04, 0.09, 0.08, h + 0.2, zc, du=sd * (w / 2 + 0.07), bevel=0.008, ref=0.4)
        for k in range(2):
            put("wood", 0.075, w / 4 - 0.006, 0.04, h + 0.06, zc, du=sd * (w / 8 + k * w / 4), bevel=0.005, ref=0.3)
        for z in (zc - h * 0.3, zc + h * 0.3):
            put("sw1", 0.105, w / 2 - 0.04, 0.02, 0.05, z, du=sd * (w / 4))
    put("sw0", 0.02, 0.012, 0.03, h, zc)


def hut(B):
    n = int(L / 0.25)
    C.plank_wall(B, "planks", (-HW, HD, 0), (HW, HD, 0), n, lambda u: ZH, (0, 1, 0), z0=Z0, crown=CROWN)
    C.plank_wall(B, "planks", (HW, -HD, 0), (-HW, -HD, 0), n, lambda u: ZH, (0, -1, 0), z0=Z0, crown=CROWN)
    for sx in (-1, 1):
        a, b = (-HD, HD) if sx < 0 else (HD, -HD)
        C.plank_wall(B, "planks", (sx * HW, a, 0), (sx * HW, b, 0), 11,
                     lambda u, a=a, b=b: peak_y(a + (b - a) * u), (sx, 0, 0), z0=Z0, crown=CROWN)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * HW, sy * HD, (Z0 + ZH + 0.06) / 2), (0.16, 0.16, ZH - Z0 + 0.06), bevel=0.014, orient="long", ends=True, ref=1.0)
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD + 0.04), ZH - 0.09), (L + 0.3, 0.08, 0.13), bevel=0.01, orient="long", ends=True, ref=1.0)
        B.box("wood", (0, sy * (HD + 0.04), Z0 / 2), (L + 0.2, 0.12, Z0), bevel=0.01, orient="long", ends=True, ref=1.0)
    for sx in (-1, 1):
        B.box("wood", (sx * (HW + 0.04), 0, Z0 / 2), (0.12, D + 0.2, Z0), bevel=0.01, orient="long", ends=True, ref=1.0)
    window(B, "y", -1, 0.0, 1.35)                                       # right wall (-y): one window in the middle
    # the door, centred on the front gable
    x, zb = -HW, Z0
    for sy in (-1, 1):
        B.box("wood", (x - 0.05, sy * (DOOR_HALF + 0.08), zb + DOOR_H / 2 + 0.05), (0.1, 0.14, DOOR_H + 0.1), bevel=0.01, orient="long", ref=0.7)
    B.box("wood", (x - 0.05, 0, zb + DOOR_H + 0.08), (0.1, 2 * DOOR_HALF + 0.3, 0.13), bevel=0.01, orient="long", ref=0.7)
    for k in range(4):
        B.box("wood", (x - 0.02, (k - 1.5) * DOOR_HALF / 2, zb + DOOR_H / 2), (0.06, DOOR_HALF / 2 - 0.012, DOOR_H), bevel=0.006, orient="long", ref=0.8)
    for z in (zb + 0.4, zb + DOOR_H - 0.4):
        B.box("sw1", (x - 0.065, 0.0, z), (0.02, 2 * DOOR_HALF - 0.08, 0.07))
    B.box("sw1", (x - 0.08, 0.3, zb + 0.9), (0.03, 0.04, 0.12))
    B.box("wood", (x - 0.4, 0, 0.05), (0.8, 1.3, 0.1), bevel=0.012, ref=0.8)


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "shingle", s, -XR, XR, ROOF_HW, ZE, PITCH, TT, 1.6, row=0.2, under="wood", du=1.2, dv=1.2)
    n = int(2 * XR / 0.45)
    for i in range(n):                                                   # the ridge cap
        xa, xb = -XR + 2 * XR * i / n, -XR + 2 * XR * (i + 1) / n
        C.frustum(B, "wood", (xa, 0, ZR + 0.03), (xb + 0.01, 0, ZR + 0.03), 0.1, 0.1, n=6, ref=(0.6, 0.5), smooth=True, rot=math.pi / 6)
    for sx in (-1, 1):                                                   # gable barge boards
        for s in (-1, 1):
            B.beam((sx * (XR + 0.02), s * (ROOF_HW + 0.04), ZE - 0.05), (sx * (XR + 0.02), 0.0, ZR + 0.05), 0.05, 0.16, tile="wood", bevel=0.008)
    # the stovepipe on the peak of the back gable: an iron pipe with a collar, a cap and a smoke point
    C.frustum(B, "iron", (PIPE_X, 0, ZA - 0.5), (PIPE_X, 0, PIPE_TOP), 0.16, 0.16, n=12, ref=(0.6, 0.6), smooth=True)
    for z in (ZR + 0.3, PIPE_TOP - 0.1):
        C.frustum(B, "iron", (PIPE_X, 0, z), (PIPE_X, 0, z + 0.06), 0.2, 0.2, n=12, ref=0.4)
    C.frustum(B, "iron", (PIPE_X, 0, PIPE_TOP), (PIPE_X, 0, PIPE_TOP + 0.1), 0.22, 0.14, n=12, ref=0.4)


# ------------------------------------------------------------------ the derrick
def corner(i, z):
    t = z / DH
    h = B0 + (B1 - B0) * t
    sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[i % 4]
    return Vector((DX + sx * h, DY + sy * h, z))


def derrick(B):
    """Four cross-braced legs tapering from a square foot to a small crown, girts at six levels, an X-brace in each bay of each face,
    a crown deck with a sheave and a cable to the ground. Every member rises from the ground or from another member."""
    levels = [0.0, 1.9, 3.8, 5.7, 7.5, 9.0, DH]
    for i in range(4):
        B.beam(corner(i, 0.0), corner(i, DH), 0.27, 0.27, tile="wood", bevel=0.02)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):                  # sill timbers under the feet
        B.box("wood", (DX + sx * B0, DY + sy * B0, 0.1), (0.7, 0.7, 0.2), bevel=0.02, ref=0.6, ends=True)
    for k, z in enumerate(levels):
        for i in range(4):
            a, b = corner(i, z), corner(i + 1, z)
            B.beam(a, b, 0.16, 0.2 if k else 0.24, tile="wood", bevel=0.012)
    for k in range(len(levels) - 1):
        z0, z1 = levels[k], levels[k + 1]
        for i in range(4):
            a0, a1 = corner(i, z0), corner(i + 1, z0)
            b0, b1 = corner(i, z1), corner(i + 1, z1)
            B.beam(a0, b1, 0.1, 0.13, tile="wood", bevel=0.01)
            B.beam(a1, b0, 0.1, 0.13, tile="wood", bevel=0.01)
    # the crown: a deck with a rail, a small A-frame and a sheave
    zc = DH
    B.box("wood", (DX, DY, zc + 0.08), (2 * B1 + 0.4, 2 * B1 + 0.4, 0.16), bevel=0.012, ref=0.6)
    for sy in (-1, 1):
        B.box("wood", (DX, DY + sy * (B1 + 0.18), zc + 0.35), (2 * B1 + 0.4, 0.06, 0.06), ref=0.4)
        B.box("wood", (DX + sy * (B1 + 0.18), DY, zc + 0.35), (0.06, 2 * B1 + 0.4, 0.06), ref=0.4)
    for sx in (-1, 1):
        B.box("wood", (DX + sx * 0.17, DY, zc + 0.55), (0.1, 0.5, 0.8), bevel=0.01, ref=0.5)
    C.frustum(B, "iron", (DX, DY - 0.12, zc + 0.75), (DX, DY + 0.12, zc + 0.75), 0.24, 0.24, n=12, ref=0.4)
    B.box("sw1", (DX, DY, zc + 0.75), (0.5, 0.05, 0.05))
    # the cable from the crown down to an anchor in the ground, to the back (+x) and out (-y)
    top = Vector((DX + 0.2, DY, zc + 0.7))
    anchor = Vector((DX + 4.3, DY - 0.3, 0.1))
    B.beam(top, anchor, 0.035, 0.035, tile="sw4", bevel=0.0)
    B.box("wood", (anchor.x, anchor.y, 0.18), (0.3, 0.3, 0.36), bevel=0.02, ref=0.4)
    # the wellhead at the foot: a casing, a pipe and two valves
    C.frustum(B, "iron", (DX, DY, 0.0), (DX, DY, 1.1), 0.2, 0.17, n=12, ref=(0.6, 0.6), smooth=True)
    for z in (0.35, 0.95):
        C.frustum(B, "iron", (DX, DY, z), (DX, DY, z + 0.08), 0.26, 0.26, n=12, ref=0.4)
    C.frustum(B, "iron", (DX - 0.1, DY, 0.6), (DX - 1.6, DY + 0.1, 0.6), 0.07, 0.07, n=8, ref=0.4)


# ------------------------------------------------------------------ the pool and the walking beam
def pool(B):
    cx, cy = POOL
    n = 22
    ring = [B.bm.verts.new((cx + math.cos(2 * math.pi * i / n) * POOL_R[0] * rng.uniform(0.96, 1.04), cy + math.sin(2 * math.pi * i / n) * POOL_R[1] * rng.uniform(0.96, 1.04), 0.07)) for i in range(n)]
    B.assign([B.quad(ring, (0, 0, 1))], "sw2")
    for i in range(18):                                                  # the ring of stones
        a = 2 * math.pi * i / 18 + rng.uniform(-0.08, 0.08)
        r = rng.uniform(0.17, 0.27)
        C.sphere(B, "sw5", (cx + math.cos(a) * (POOL_R[0] + 0.1), cy + math.sin(a) * (POOL_R[1] + 0.1), 0.12), (r, r * 0.9, r * 0.6), seg=6, rings=3, smooth=False, rot=Matrix.Rotation(rng.uniform(0, 3), 3, "Z"))


def beam(B):
    """A walking beam on a timber A-frame, its long arm out over the pool with a rod down into the oil, a short arm with a counterweight."""
    ax, ay = POOL[0] + 2.1, POOL[1] + 0.2                                  # the A-frame's centre
    for sy in (-1, 1):
        B.beam((ax - 0.45, ay + sy * 0.38, 0.0), (ax, ay + sy * 0.12, 2.3), 0.14, 0.14, tile="wood", bevel=0.01)
        B.beam((ax + 0.45, ay + sy * 0.38, 0.0), (ax, ay + sy * 0.12, 2.3), 0.14, 0.14, tile="wood", bevel=0.01)
    for z in (0.7, 1.4):
        for sy in (-1, 1):
            B.beam((ax - 0.3 + 0.0, ay + sy * 0.27, z), (ax + 0.3, ay + sy * 0.27, z), 0.07, 0.09, tile="wood", bevel=0.006)
    B.box("wood", (ax, ay, 2.32), (0.16, 0.8, 0.14), bevel=0.01, ref=0.5)
    B.box("wood", (ax - 1.6, ay, 2.55), (4.6, 0.18, 0.3), rotm=Matrix.Rotation(0.0, 3, "Y"), bevel=0.02, orient="long", ref=0.8, ends=True)   # the beam
    B.box("sw1", (ax, ay, 2.45), (0.3, 0.9, 0.08))
    px = POOL[0] - 0.3
    C.frustum(B, "iron", (px, ay, 2.4), (px, ay, 0.12), 0.045, 0.045, n=8, ref=0.4)                                                         # the rod
    B.box("sw1", (px, ay, 2.5), (0.12, 0.3, 0.14))
    C.frustum(B, "iron", (px, ay, 0.1), (px, ay, 0.35), 0.13, 0.1, n=10, ref=0.4)
    B.box("iron", (ax + 1.1, ay, 2.3), (0.5, 0.4, 0.4), bevel=0.02, ref=0.5)                                                                   # the counterweight


# ------------------------------------------------------------------ the tanks and the bund
TANK_X, TANK_Y = (-1.5, 1.25), 4.05
TANK_R, TANK_H = 1.1, 2.5


def tanks(B):
    # the brick bund round both tanks: a low wall
    x0, x1 = TANK_X[0] - TANK_R - 0.5, TANK_X[1] + TANK_R + 0.5
    y0, y1 = TANK_Y - TANK_R - 0.5, TANK_Y + TANK_R + 0.5
    hh, th = 0.5, 0.26
    B.box("brick", ((x0 + x1) / 2, y0, hh / 2), (x1 - x0, th, hh), bevel=0.02, edges="vtop", ref=(2.0, 0.5), jitter=0.005)
    B.box("brick", ((x0 + x1) / 2, y1, hh / 2), (x1 - x0, th, hh), bevel=0.02, edges="vtop", ref=(2.0, 0.5), jitter=0.005)
    for x in (x0, x1):
        B.box("brick", (x, (y0 + y1) / 2, hh / 2), (th, y1 - y0 - th, hh), bevel=0.02, edges="vtop", ref=(2.0, 0.5), jitter=0.005)
    B.box("brick", ((x0 + x1) / 2, (y0 + y1) / 2, 0.04), (x1 - x0 - th, y1 - y0 - th, 0.08), ref=(2.0, 2.0))
    for cx in TANK_X:
        zb = 0.08
        C.frustum(B, "iron", (cx, TANK_Y, zb), (cx, TANK_Y, zb + TANK_H), TANK_R, TANK_R, n=24, ref=(2.4, 1.2), smooth=True, caps=(True, False))
        for z in (zb + 0.04, zb + TANK_H * 0.5, zb + TANK_H - 0.05):                                      # the hoops
            C.frustum(B, "sw1", (cx, TANK_Y, z - 0.03), (cx, TANK_Y, z + 0.03), TANK_R + 0.02, TANK_R + 0.02, n=24, caps=(False, False))
        for a in np.linspace(0, 2 * math.pi, 24, endpoint=False):                                         # a row of rivets
            for z in (zb + TANK_H * 0.25, zb + TANK_H * 0.75):
                C.sphere(B, "sw1", (cx + math.cos(a) * (TANK_R + 0.02), TANK_Y + math.sin(a) * (TANK_R + 0.02), z), (0.035, 0.035, 0.035), seg=4, rings=2, smooth=False)
        C.frustum(B, "iron", (cx, TANK_Y, zb + TANK_H), (cx, TANK_Y, zb + TANK_H + 0.4), TANK_R, 0.12, n=24, ref=(2.4, 0.6), smooth=True)   # the dome lid
        C.frustum(B, "sw1", (cx, TANK_Y, zb + TANK_H + 0.38), (cx, TANK_Y, zb + TANK_H + 0.5), 0.1, 0.1, n=8)
    cx = TANK_X[1]
    for sy in (-1, 1):                                                                                     # a ladder up one tank's flank
        B.box("wood", (cx + 0.3 + sy * 0.17, TANK_Y - TANK_R - 0.06, 1.2), (0.05, 0.05, 2.4), ref=0.3)
    for k in range(9):
        B.box("wood", (cx + 0.3, TANK_Y - TANK_R - 0.06, 0.3 + k * 0.26), (0.34, 0.04, 0.04), ref=0.3)
    # pipes from the tanks to the derrick, and a barrel beside the bund
    C.frustum(B, "iron", (TANK_X[1] - 0.5, TANK_Y - TANK_R, 0.3), (TANK_X[1] - 0.5, y0 - 1.0, 0.3), 0.06, 0.06, n=8, ref=0.4)
    C.frustum(B, "wood", (x1 + 0.7, TANK_Y - 0.4, 0.0), (x1 + 0.7, TANK_Y - 0.4, 0.8), 0.34, 0.34, n=12, ref=(0.6, 0.6), smooth=True)
    for z in (0.15, 0.62):
        C.frustum(B, "sw1", (x1 + 0.7, TANK_Y - 0.4, z), (x1 + 0.7, TANK_Y - 0.4, z + 0.05), 0.355, 0.355, n=12, caps=(False, False))


def ground(B):
    C.ground_patch(B, "ground", (-0.8, 0.5), 7.6, 7.0, n=44, z=0.02, jitter=0.07)
    # tar stains: black ground spreading from the pool and the derrick's foot, laid just above the ground patch
    for c, rx, ry in (((POOL[0] + 0.4, POOL[1] - 0.2), 2.4, 2.0), ((DX - 0.2, DY + 0.2), 2.2, 2.0), ((-2.6, 0.8), 1.9, 1.2)):
        C.ground_patch(B, "sw3", (c[0], c[1], ), rx, ry, n=24, z=0.045, jitter=0.2)


def build():
    B = C.Builder()
    ground(B)
    hut(B)
    roof(B)
    derrick(B)
    pool(B)
    beam(B)
    tanks(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("timber", "shingle", "iron", "brick", "ground")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["planks"] or kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.9, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.5)
        near = min(math.hypot(p.x - DX, p.y - DY), math.hypot(p.x - POOL[0], p.y - POOL[1]))
        if p.z < 1.6 and near < 2.6:                                                              # oil-soaked timber at the feet of the derrick and the pool
            rgb = to_dark(rgb, DK["timber"], 0.55 * (1 - near / 2.6) * (1 - bh._sm(0.2, 1.6, p.z)))
    elif kd == K["shingle"]:
        rgb = to_dark(rgb, DK["shingle"], 0.35 * bh.vnoise3(p, 0.5) + (0.5 if n.z < -0.2 else 0))
        if p.x > HW - 1.2 and abs(p.y) < 0.9:                                                      # soot round the stovepipe
            rgb = to_dark(rgb, DK["shingle"], 0.7 * (1 - min(1.0, (HW - p.x + 1.2) / 1.2)) * 0.5)
    elif kd == K["iron"]:
        rgb = to_dark(rgb, DK["iron"], 0.3 * bh.vnoise3(p, 0.4) + 0.35 * (1 - bh._sm(0.0, 1.0, p.z)))
        if p.z > PIPE_TOP - 0.7 and p.x > HW - 1.0 and abs(p.y) < 0.5:
            rgb = to_dark(rgb, DK["iron"], 0.6)
    elif kd == K["brick"]:
        rgb = to_dark(rgb, DK["brick"], 0.4 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.0, 0.5, p.z)))
    elif kd == K["ground"]:
        rgb = to_dark(rgb, DK["ground"], 0.3 * bh.vnoise3(p, 0.6))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "oil-derrick-timber.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "planks": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["timber"]["base"]) * 0.92, rot=1),
        "shingle": lambda h, w: C.swatch_cell("shingle", h, w, np.array(PAL["shingle"]["base"]) * 0.9),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, np.array(PAL["iron"]["base"]) * 1.25),
        "brick": lambda h, w: C.tex_brick(h, w, PAL["brick"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["timber"]["base"]) * 0.85),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["base"]),
    })
    B = build()
    G = bh.gable_front()
    smoke = Vector((PIPE_X, 0.0, PIPE_TOP + 0.15))

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ smoke))])
    print("OILDERRICK_TRIANGLES", tris)
    print("OILDERRICK_BYTES", os.path.getsize(out))
    print("OILDERRICK_OUT", out)


if __name__ == "__main__":
    main()
