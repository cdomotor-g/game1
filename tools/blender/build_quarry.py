"""The Quarry (building id "quarry", model id "quarry-stone"), built to its look sheet and spec:
docs/art/sheets/quarry.png and quarry.md.

    blender --background --python tools/blender/build_quarry.py -- [--out PATH]

A small one-storey hut of rough grey stone, 3.4 m across the gables and 4.0 m long (`walls` [3.4, 4.0]), the ridge running front to
back, under dark slate at 38 degrees with a plain timber ridge board and bargeboards. No chimney. Front gable: a plank door on a low
stone step, centred; dressed blocks stacked in steps left of the door; a wheelbarrow of chippings right of it. Right side: one
shuttered window in the middle with a stone sill; a three-pole timber derrick (rope, pulley, hook, a dressed block hanging from the
hook just clear of the ground) at the middle of the wall, a little taller than the ridge. Against the back gable a pale grey rock face
cut in two square steps, lower than the ridge and wider than the hut, with drill holes and iron wedges down one edge.

Slips in the sheet, as the spec says: the door is left of the middle in the drawing (centred here); the side view leaves out the
wheelbarrow (kept at the front); the wedges run down the middle-left of the rock in the back view (put on the left edge here).

Modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y, the back (rock face) +X. Centred on the hall.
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

bh.rng.seed(1301)
rng = bh.rng

L, D = 4.0, 3.4
HW, HD = L / 2, D / 2
ZH = 2.1
PITCH = 0.78                          # 38 degrees
EAVE, GABLE = 0.35, 0.25
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
SLATE_T = 0.07
SLATE_ROWS = 12
ZR = ZA + SLATE_T * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
DOOR_HALF, DOOR_H = 0.45, 1.75

TILES = {
    "stone": (0, 256, 256, 512),
    "slate": (256, 256, 512, 512),
    "rock": (0, 128, 256, 256),
    "wood": (256, 128, 512, 256),
    "iron": (0, 40, 128, 128),
    "ground": (128, 40, 256, 128),
}
PAL = C.palette("quarry")
SWATCHES = [
    (0.030, 0.028, 0.026),    # 0 dark: shutter gaps, drill holes
    (0.20, 0.20, 0.22),       # 1 iron straps, hinges
    (0.40, 0.31, 0.19),       # 2 rope (judged by eye from the sheet)
    (0.62, 0.58, 0.50),       # 3 chippings, pale stone dust (judged by eye)
    (0.30, 0.34, 0.14),       # 4 grass tufts (judged by eye)
    (0.46, 0.42, 0.36),       # 5 pebbles (judged by eye)
    (0.36, 0.35, 0.34),       # 6 iron wedges, paler than the straps so they read on the rock (judged by eye)
]


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


# ------------------------------------------------------------------ the hut
def window(B, u, zc, w=0.56, h=0.7):
    """One shuttered window on the right wall (modelled -y): a timber lintel and frame, a stone sill, two closed shutter leaves."""
    s = -1

    def put(tile, n, a, th, hh, zz, du=0.0, **kw):
        return B.box(tile, (u + du, s * (HD + n), zz), (a, th, hh), **kw)
    put("wood", 0.05, w + 0.3, 0.1, 0.12, zc + h / 2 + 0.1, bevel=0.01, ref=0.5)
    put("stone", 0.07, w + 0.4, 0.14, 0.09, zc - h / 2 - 0.08, bevel=0.015, ref=0.8)
    for sd in (-1, 1):
        put("wood", 0.04, 0.09, 0.08, h + 0.2, zc, du=sd * (w / 2 + 0.07), bevel=0.008, ref=0.4)
        for k in range(2):
            put("wood", 0.075, w / 4 - 0.006, 0.04, h + 0.06, zc, du=sd * (w / 8 + k * w / 4), bevel=0.005, ref=0.3)
        for z in (zc - h * 0.3, zc + h * 0.3):
            put("sw1", 0.105, w / 2 - 0.04, 0.02, 0.05, z, du=sd * (w / 4))
    put("sw0", 0.02, 0.012, 0.03, h, zc)


def hut(B):
    for sy in (-1, 1):
        C.panel_wall(B, "stone", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0, ZH, (0, sy, 0), ref=1.9, du=1.15, dv=1.1)
    for sx in (-1, 1):
        a, b = (-HD, HD) if sx < 0 else (HD, -HD)
        C.panel_wall(B, "stone", (sx * HW, a, 0), (sx * HW, b, 0), 0, ZH + 0.001, (sx, 0, 0), ref=1.9, du=1.15, dv=1.1)
        C.panel_wall(B, "stone", (sx * HW, a, 0), (sx * HW, b, 0), ZH, 0, (sx, 0, 0), ref=1.9, du=HD / 2,
                     top_fn=lambda u, a=a, b=b: peak_y(a + (b - a) * u))
    for sx in (-1, 1):                                        # a pale dressed quoin up each corner of the front
        for sy in (-1, 1):
            for i in range(int(ZH / 0.4)):
                B.box("rock", (sx * HW + (-0.02 * sx if sx < 0 else 0.02), sy * (HD - 0.02), 0.2 + i * 0.4), (0.26 if i % 2 else 0.18, 0.26 if i % 2 == 0 else 0.18, 0.36), bevel=0.012, ref=0.6, jitter=0.004)
    window(B, 0.0, 1.3)


def door(B):
    x, zb = -HW, 0.12
    for sy in (-1, 1):
        B.box("wood", (x - 0.05, sy * (DOOR_HALF + 0.09), zb + DOOR_H / 2 + 0.05), (0.1, 0.16, DOOR_H + 0.1), bevel=0.01, orient="long", ref=0.7)
    B.box("wood", (x - 0.06, 0, zb + DOOR_H + 0.1), (0.12, 2 * DOOR_HALF + 0.46, 0.16), bevel=0.01, orient="long", ref=0.7)   # the lintel
    for k in range(4):
        B.box("wood", (x - 0.02, (k - 1.5) * DOOR_HALF / 2, zb + DOOR_H / 2), (0.06, DOOR_HALF / 2 - 0.012, DOOR_H), bevel=0.006, orient="long", ref=0.8)
    for z in (zb + 0.4, zb + DOOR_H - 0.4):
        B.box("sw1", (x - 0.065, 0.0, z), (0.02, 2 * DOOR_HALF - 0.08, 0.07))
    B.box("sw1", (x - 0.08, 0.3, zb + 0.95), (0.03, 0.04, 0.12))
    # the stone step: two dressed slabs, the first 12 cm up, the second 6 cm
    B.box("stone", (x - 0.3, 0, 0.06), (0.6, 1.5, 0.12), bevel=0.02, ref=0.9, jitter=0.004)
    B.box("stone", (x - 0.7, 0, 0.035), (0.3, 1.3, 0.07), bevel=0.015, ref=0.9, jitter=0.004)


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, -XR, XR, ROOF_HW, ZE, PITCH, SLATE_T, 2.4, row=1.0 / SLATE_ROWS, under="wood", du=1.3, dv=1.7)
    B.box("wood", (0, 0, ZR + 0.06), (2 * XR + 0.1, 0.2, 0.12), bevel=0.012, orient="long", ref=1.0)              # the ridge board
    for x in np.linspace(-XR + 0.15, XR - 0.15, 9):
        B.box("wood", (x, 0, ZR + 0.15), (0.16, 0.22, 0.08), bevel=0.01, ref=0.4)                                   # its blocks
    for sx in (-1, 1):                                                                                            # bargeboards up each gable edge
        x = sx * (XR + 0.01)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.07), ZE - 0.1 - 0.07 * PITCH), (x, 0.0, ZR + 0.05), 0.06, 0.15, bevel=0.008)
    for sy in (-1, 1):                                                                                            # eave plate
        B.box("wood", (0, sy * (HD + 0.04), ZH - 0.07), (L + 0.1, 0.1, 0.12), bevel=0.01, orient="long", ref=1.0)


# ------------------------------------------------------------------ the rock face
RW1, RD1, RH1 = 4.6, 1.9, 1.55                    # the lower, outer step: width (y), depth (x), height
RW2, RD2, RH2 = 4.0, 1.0, 2.85                    # the upper, inner step against the gable
RX0 = HW + 0.0


def rock_face(B):
    """Two square steps against the back gable, split faces: slightly uneven boxes, a few chips off the edges."""
    B.box("rock", (RX0 + RD1 / 2, 0, RH1 / 2), (RD1, RW1, RH1), bevel=0.05, edges="all", ref=2.0, jitter=0.018)
    B.box("rock", (RX0 + RD2 / 2 - 0.02, 0, RH2 / 2), (RD2, RW2, RH2), bevel=0.05, edges="all", ref=2.0, jitter=0.018)
    wy = -RW2 / 2 + 0.35                                         # the wedges run down the -y (left, seen from behind) edge
    for k in range(4):                                           # lower step
        wedge(B, RX0 + RD1, wy - 0.2, 0.28 + k * 0.33)
    for k in range(3):                                           # upper step
        wedge(B, RX0 + RD2, wy, RH1 + 0.3 + k * 0.33)
    for x, y, r in ((RX0 + RD1 * 0.35, -RW1 / 2 + 0.1, 0.3), (RX0 + RD1 * 0.7, RW1 / 2 - 0.15, 0.25), (RX0 + 0.5, 1.0, 0.25)):     # grass on the tops
        for j in range(8):
            a = rng.uniform(0, 2 * math.pi)
            z0 = RH1 if x > RX0 + RD2 + 0.2 else RH2
            xx, yy = x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6
            C.frustum(B, "sw4", (xx, yy, z0 - 0.01), (xx + rng.uniform(-0.05, 0.05), yy + rng.uniform(-0.05, 0.05), z0 + rng.uniform(0.12, 0.22)), 0.018, 0.0, n=3, caps=(True, False))


def wedge(B, x, y, z):
    """A drill hole with an iron plug and two feathers standing in it, on a face looking +x."""
    B.box("sw0", (x + 0.005, y, z), (0.02, 0.16, 0.12))
    B.box("sw6", (x + 0.05, y, z), (0.07, 0.05, 0.1), bevel=0.004)
    for sy in (-1, 1):
        B.box("sw6", (x + 0.04, y + sy * 0.065, z), (0.05, 0.03, 0.1), bevel=0.003)
    B.box("sw6", (x + 0.085, y, z + 0.025), (0.03, 0.16, 0.04), bevel=0.003)


# ------------------------------------------------------------------ the derrick
APEX = Vector((0.0, -3.0, 4.0))
FEET = [Vector((-1.05, -2.6, 0.0)), Vector((1.05, -2.6, 0.0)), Vector((0.0, -3.95, 0.0))]
HOOK_Z = 0.78


def derrick(B):
    """Three poles meeting at the top, built up from the ground; a pulley under the crown, a rope down to a hook and a hanging block, and
    a guy rope from the pulley's other side to the nearest pole."""
    for f in FEET:
        d = APEX - f
        base = f + Vector((0, 0, 0.03))
        B.beam(base, APEX, 0.16, 0.16, tile="wood", bevel=0.014)
        B.box("sw1", (f.x, f.y, 0.55), (0.2, 0.2, 0.06), bevel=0.0)                                               # an iron band at the foot
    # lashing at the crown and the crown block
    B.box("wood", (APEX.x, APEX.y, APEX.z + 0.05), (0.5, 0.34, 0.22), bevel=0.02, ref=0.6)
    for dz in (-0.1, 0.12):
        B.box("sw2", (APEX.x, APEX.y, APEX.z + dz), (0.46, 0.3, 0.07), bevel=0.0)
    # a pole across two legs, a third of the way up, to stiffen them
    z = 1.4
    pa, pb = FEET[0].lerp(APEX, z / APEX.z), FEET[1].lerp(APEX, z / APEX.z)
    B.beam(pa, pb, 0.09, 0.09, tile="wood", bevel=0.008)
    # the pulley: an iron plate down from the crown and a wheel between two cheeks
    px, py, pz = APEX.x, APEX.y, APEX.z - 0.35
    B.box("sw1", (px, py, APEX.z - 0.15), (0.05, 0.08, 0.4), bevel=0.0)
    for sx in (-1, 1):
        B.box("wood", (px + sx * 0.08, py, pz), (0.04, 0.22, 0.36), bevel=0.01, ref=0.4)
    C.frustum(B, "iron", (px - 0.05, py, pz), (px + 0.05, py, pz), 0.14, 0.14, n=12, ref=0.4)
    # the rope: from the wheel's front down to the hook; the hook, then the block on a short sling
    bz = 0.05
    B.beam((px, py + 0.14, pz), (px, py + 0.14, HOOK_Z + 0.08), 0.028, 0.028, tile="sw2", bevel=0.0)
    B.box("sw1", (px, py + 0.14, HOOK_Z + 0.04), (0.07, 0.07, 0.1), bevel=0.01)                                  # the hook's eye
    C.frustum(B, "iron", (px, py + 0.14, HOOK_Z), (px, py + 0.14, HOOK_Z - 0.12), 0.025, 0.04, n=6, ref=0.2)       # its shank
    for sx in (-1, 1):                                                                                          # two sling ropes to the block
        B.beam((px, py + 0.14, HOOK_Z - 0.1), (px + sx * 0.17, py + 0.14, bz + 0.45), 0.018, 0.018, tile="sw2", bevel=0.0)
    B.box("rock", (px, py + 0.14, bz + 0.22), (0.46, 0.46, 0.44), bevel=0.03, edges="all", ref=0.7, jitter=0.006)
    B.box("sw2", (px, py + 0.14, bz + 0.45), (0.5, 0.06, 0.04))                                                 # the sling bar over it
    # the loose end of the rope: up from the wheel's back side to a leg, tied off
    leg = FEET[2]
    t = 0.3
    tie = leg.lerp(APEX, t)
    B.beam((px, py - 0.14, pz), (tie.x, tie.y + 0.1, tie.z), 0.026, 0.026, tile="sw2", bevel=0.0)
    B.box("sw2", (tie.x, tie.y, tie.z), (0.2, 0.2, 0.05))


# ------------------------------------------------------------------ the blocks, the barrow, chippings
def blocks(B):
    """Dressed blocks stacked in steps left of the door (+y): 3 x 2, 2 x 2, 1 x 2 courses."""
    cx, cy = -HW - 1.0, 1.55
    bl, bw, bh_ = 0.5, 0.4, 0.3
    for k, n in enumerate((3, 2, 1)):
        for i in range(n):
            for j in range(2):
                x = cx - 0.55 + k * 0.5 + 0.0
                y = cy + (i - 1) * bl + (0.0)
                B.box("rock", (x - (0.0 if k == 0 else 0.0) - j * bw + 0.2, y, bh_ / 2 + k * bh_), (bw - 0.02, bl - 0.02, bh_ - 0.01),
                      bevel=0.02, edges="all", ref=0.6, jitter=0.005)
    for _ in range(6):                                           # a few loose blocks and chips at the foot
        x, y = rng.uniform(cx - 1.0, cx + 0.2), cy + rng.uniform(-1.0, 1.0)
        r = rng.uniform(0.05, 0.1)
        C.sphere(B, "sw5", (x, y, r * 0.35), (r, r, r * 0.7), seg=5, rings=3, smooth=False)


def barrow(B, cx, cy, z0=0.0):
    """A wooden wheelbarrow with an iron-banded wheel (toward -x), handles toward the hut, a heap of chippings in the tray."""
    tw, td = 0.85, 0.62
    B.box("wood", (cx, cy, z0 + 0.44), (tw, td, 0.05), bevel=0.006, ref=0.5)
    for sy in (-1, 1):
        B.box("wood", (cx, cy + sy * (td / 2 - 0.02), z0 + 0.55), (tw, 0.04, 0.24), rotm=Matrix.Rotation(sy * 0.12, 3, "X"), bevel=0.005, ref=0.5)
    for sx in (-1, 1):
        B.box("wood", (cx + sx * (tw / 2 - 0.02), cy, z0 + 0.55), (0.04, td - 0.02, 0.24), rotm=Matrix.Rotation(-sx * 0.15, 3, "Y"), bevel=0.005, ref=0.5)
    for sy in (-1, 1):
        B.beam((cx + 0.2, cy + sy * 0.27, z0 + 0.42), (cx + 1.1, cy + sy * 0.3, z0 + 0.64), 0.04, 0.05, tile="wood", bevel=0.004)
        B.beam((cx + 0.75, cy + sy * 0.28, z0 + 0.56), (cx + 0.83, cy + sy * 0.26, z0), 0.04, 0.04, tile="wood", bevel=0.004)
    wx = cx - tw / 2 - 0.12
    C.frustum(B, "wood", (wx, cy - 0.04, z0 + 0.22), (wx, cy + 0.04, z0 + 0.22), 0.22, 0.22, n=12, ref=(0.5, 0.2), smooth=False)
    C.frustum(B, "iron", (wx, cy - 0.05, z0 + 0.22), (wx, cy + 0.05, z0 + 0.22), 0.23, 0.23, n=12, caps=(False, False), ref=0.3)
    for sy in (-1, 1):
        B.beam((wx, cy + sy * 0.07, z0 + 0.22), (cx - 0.1, cy + sy * (td / 2 - 0.05), z0 + 0.46), 0.03, 0.03, tile="iron", bevel=0.0)
    for _ in range(22):                                          # the chippings: a heap of small angular stones
        r = rng.uniform(0.045, 0.085)
        x, y = cx + rng.uniform(-0.28, 0.28), cy + rng.uniform(-0.2, 0.2)
        zz = z0 + 0.5 + 0.2 * (1 - (abs(x - cx) / 0.3) ** 2) * (1 - (abs(y - cy) / 0.22) ** 2) + rng.uniform(0, 0.04)
        C.sphere(B, "sw3" if rng.random() < 0.6 else "sw5", (x, y, zz), (r * 1.2, r, r * 0.8), seg=5, rings=3, smooth=False, rot=Matrix.Rotation(rng.uniform(0, 3), 3, "Z"))


def yard(B):
    blocks(B)
    barrow(B, -HW - 1.15, -1.35)
    for _ in range(30):                                          # chippings and pebbles scattered over the ground
        a = rng.uniform(0, 2 * math.pi)
        x, y = rng.uniform(-HW - 2.4, HW + 0.6), rng.uniform(-3.3, 2.7)
        if abs(x) < HW + 0.1 and abs(y) < HD + 0.1:
            continue
        if x > HW - 0.1 and abs(y) < RW1 / 2 + 0.1 and x < RX0 + RD1 + 0.1:
            continue
        r = rng.uniform(0.03, 0.08)
        C.sphere(B, "sw5" if rng.random() < 0.6 else "sw3", (x, y, r * 0.3), (r, r, r * 0.6), seg=5, rings=3, smooth=False)


def ground(B):
    C.ground_patch(B, "ground", (0.0, -0.8), 4.75, 3.75, n=44, z=0.02, jitter=0.07)


def build():
    B = C.Builder()
    ground(B)
    hut(B)
    door(B)
    roof(B)
    rock_face(B)
    derrick(B)
    yard(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("stone", "slate", "rock", "timber", "ground")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["stone"]:
        rgb = to_dark(rgb, DK["stone"], 0.3 * bh.vnoise3(p, 0.5) + 0.45 * (1 - bh._sm(0.0, 0.9, p.z)))          # damp at the foot
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["stone"], 0.5)
    elif kd == K["rock"]:
        rgb = to_dark(rgb, DK["rock"], 0.3 * bh.vnoise3(p, 0.5) + 0.25 * (1 - bh._sm(0.0, 0.8, p.z)))
    elif kd == K["slate"]:
        if n.z > 0.2 and n.y < -0.2:                                                  # moss on the north (-y here) slope
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.55)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.06 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["slate"], 0.3 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.35 * (1 - bh._sm(0.1, 0.9, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.5)
    elif kd == K["ground"]:
        rgb = to_dark(rgb, DK["ground"], 0.3 * bh.vnoise3(p, 0.6))
        # stone dust paling the ground round the blocks and the barrow, and below the rock face
        near_blocks = math.hypot(p.x + HW + 1.0, p.y - 1.55) < 1.3
        near_barrow = math.hypot(p.x + HW + 1.0, p.y + 1.35) < 1.1
        near_rock = p.x > HW and abs(p.y) < RW1 / 2 + 0.6
        if near_blocks or near_barrow or near_rock:
            rgb = tuple(min(1.0, c * 1.18) for c in rgb)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "quarry-stone.glb") if "--out" in argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "staged", "quarry.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "stone": lambda h, w: C.swatch_cell("stone", h, w, np.array(PAL["stone"]["base"]) * 0.9),
        "slate": lambda h, w: np.clip(0.8 * C.tex_slate(h, w, PAL["slate"], rows=SLATE_ROWS), 0, 1),
        "rock": lambda h, w: C.swatch_cell("rock", h, w, (0.85 * np.array(PAL["rock"]["base"]) + 0.15 * np.array(PAL["rock"]["base"]).mean()) * 0.92),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, np.array([0.09, 0.09, 0.1]) * 2.0),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), np.array(PAL["ground"]["base"]) * 1.15),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[])
    print("QUARRY_TRIANGLES", tris)
    print("QUARRY_BYTES", os.path.getsize(out))
    print("QUARRY_OUT", out)


if __name__ == "__main__":
    main()
