"""The Clay Pit (building id "clay-pit", model id "clay-pit-boards"), built to its look sheet and spec:
docs/art/sheets/clay-pit.png and clay-pit.md.

    blender --background --python tools/blender/build_clay_pit.py -- [--out PATH]

A small one-storey hut of grey weathered vertical boards, 3.0 m across the gables and 4.0 m long (exactly the built hall), the ridge
running front to back, under steep straw thatch at 40 degrees with a bound ridge (a straw cutout fringe, an alpha test, never
blended). No chimney. Front gable: a plank door, centred; a squared clay heap on a pallet of planks with a spade upright in it, left
of the door; at the right the pit's near end with a plank ramp and a wheelbarrow of clay running up out of it. Right side: one
shuttered window in the middle; a shallow pit dug along the whole wall, its sides cut in two steps of wet grey-brown clay, flat
brown water and reeds in the bottom. Back: a shuttered window high in the gable, a stack of wooden brick moulds and a bucket at
the foot of the wall, the pit's far end at the left edge.

The hut (walls, door, windows, thatch) is the sand pit's: the same 3.0 x 4.0 hall, the same weathered boards, the same steep
thatch. Everything else is this building's own. The pit is dug into a low bank of wet clay laid round it, so nothing is below Z = 0.

Modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [3.0, 4.0].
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
import build_sand_pit as sp  # noqa: E402  (the hut: walls, door, windows and thatch of the same 3.0 x 4.0 board hut)

bh.rng.seed(1301)
rng = bh.rng

HW, HD = sp.HW, sp.HD

TILES = {
    "planks": (0, 256, 256, 512),
    "thatch": (256, 256, 512, 512),
    "clay": (0, 128, 256, 256),
    "wood": (256, 128, 512, 256),
    "iron": (0, 0, 128, 128),
    "earth": (128, 0, 256, 128),
}
PAL = C.palette("clay-pit")
SWATCHES = [
    (0.030, 0.030, 0.034),            # 0 dark: shutter gaps
    (0.14, 0.14, 0.16),               # 1 iron straps and hinges
    PAL["water"]["base"],             # 2 the water: flat, opaque, brown (palette `water`)
    (0.30, 0.31, 0.16),               # 3 reeds, dull green-brown (judged by eye from the sheet)
    (0.30, 0.22, 0.12),               # 4 dry reed tops, brown (judged by eye)
    (0.10, 0.10, 0.11),               # 5 dark rope / bucket handle
]

# ------------------------------------------------------------------ the pit
PIT_X0, PIT_X1 = -2.0, 2.3                      # along the right wall (modelled -y)
BANK_W, STEP_W = 0.42, 0.34
Y0 = -(HD + 0.12)                               # the wall side of the bank
Y1 = Y0 - 1.95                                  # the outer edge
HB, HS, HF, HWATER = 0.34, 0.20, 0.04, 0.09     # rim, middle step, floor, water surface
XA, XB, YB = PIT_X0 + BANK_W, PIT_X1 - BANK_W, Y1 + BANK_W
FLOOR_X0, FLOOR_X1 = XA + STEP_W, XB - STEP_W
FLOOR_Y0, FLOOR_Y1 = YB + STEP_W, Y0


def pit(B):
    """A shallow pit of wet clay along the right wall: a bank laid round it, cut in two steps down to a floor of brown water."""
    cx, wx = (PIT_X0 + PIT_X1) / 2, PIT_X1 - PIT_X0
    B.box("clay", (cx, Y1 + BANK_W / 2, HB / 2), (wx, BANK_W, HB), bevel=0.1, edges="vtop", ref=(2.0, 1.0), jitter=0.06)
    for sx, x in ((-1, PIT_X0), (1, PIT_X1)):
        B.box("clay", (x - sx * BANK_W / 2, (Y0 + Y1) / 2, HB / 2), (BANK_W, Y0 - Y1, HB), bevel=0.1, edges="vtop", ref=(1.0, 2.0), jitter=0.06)
    # the middle step, three sides
    B.box("clay", ((XA + XB) / 2, YB + STEP_W / 2, HS / 2), (XB - XA, STEP_W, HS), bevel=0.05, edges="vtop", ref=(2.0, 1.0), jitter=0.02)
    for x in (XA, XB):
        B.box("clay", (x + (STEP_W / 2 if x == XA else -STEP_W / 2), (Y0 + YB) / 2, HS / 2), (STEP_W, Y0 - YB, HS), bevel=0.05, edges="vtop", ref=(1.0, 2.0), jitter=0.02)
    # the floor, and the water standing on it: one flat opaque slab of the water colour
    B.box("clay", ((FLOOR_X0 + FLOOR_X1) / 2, (FLOOR_Y0 + FLOOR_Y1) / 2, HF / 2), (FLOOR_X1 - FLOOR_X0 + 0.1, FLOOR_Y1 - FLOOR_Y0 + 0.1, HF), ref=(2.0, 1.0))
    B.box("sw2", ((FLOOR_X0 + FLOOR_X1) / 2, (FLOOR_Y0 + FLOOR_Y1) / 2, HWATER - 0.01), (FLOOR_X1 - FLOOR_X0 + 0.06, FLOOR_Y1 - FLOOR_Y0 + 0.06, 0.02))
    # clods slumped on the steps, and a few pebbles on the bank
    for _ in range(14):
        x = rng.uniform(XA + 0.1, XB - 0.1)
        y = rng.uniform(YB + 0.06, YB + STEP_W - 0.06) if rng.random() < 0.6 else rng.uniform(Y0 - 0.3, Y0 - 0.1)
        r = rng.uniform(0.05, 0.1)
        C.sphere(B, "clay", (x, y, HS + r * 0.3), (r * 1.3, r * 1.2, r * 0.7), seg=6, rings=3, smooth=False)
    # damp streaks: darker clay lips along the water's edge
    for k in range(5):
        x = rng.uniform(FLOOR_X0 + 0.3, FLOOR_X1 - 0.3)
        C.sphere(B, "clay", (x, FLOOR_Y0 + 0.02, HWATER), (rng.uniform(0.12, 0.25), 0.07, 0.03), seg=6, rings=3, smooth=False)


def reeds(B):
    """Clumps of reeds: in the water at the far end and along the pit's sides, and on the outer bank."""
    def clump(x, y, z, n, h0, h1, lean=0.12, spread=0.1):
        for _ in range(n):
            a = rng.uniform(0, 2 * math.pi)
            ox, oy = math.cos(a) * rng.uniform(0, spread), math.sin(a) * rng.uniform(0, spread)
            h = rng.uniform(h0, h1)
            la = rng.uniform(0, 2 * math.pi)
            tx, ty = x + ox + math.cos(la) * lean * h, y + oy + math.sin(la) * lean * h
            tile = "sw3" if rng.random() < 0.75 else "sw4"
            C.frustum(B, tile, (x + ox, y + oy, z), (tx, ty, z + h), 0.018, 0.0, n=3, caps=(False, False))
            if h > 0.55 and rng.random() < 0.45:                                            # a seed head
                C.frustum(B, "sw4", (tx - (tx - x - ox) * 0.08, ty - (ty - y - oy) * 0.08, z + h * 0.84), (tx, ty, z + h + 0.07), 0.032, 0.0, n=4, caps=(False, False))
    for _ in range(7):                                                                      # standing in the water (far end and the middle)
        clump(rng.uniform(FLOOR_X0 + 0.9, FLOOR_X1 - 0.1), rng.uniform(FLOOR_Y1 - 0.45, FLOOR_Y1 - 0.1) if rng.random() < 0.3 else rng.uniform(FLOOR_Y0 + 0.1, FLOOR_Y0 + 0.4),
              HWATER - 0.02, 5, 0.5, 0.95)
    for _ in range(6):                                                                      # on the outer bank
        clump(rng.uniform(PIT_X0 + 0.4, PIT_X1 - 0.2), Y1 + rng.uniform(0.08, 0.3), HB - 0.02, 4, 0.3, 0.6, lean=0.25, spread=0.08)
    for _ in range(3):                                                                      # a few at the foot of the hut wall
        clump(rng.uniform(-1.4, 1.8), -(HD + 0.04), 0.1, 4, 0.3, 0.5, lean=0.2, spread=0.06)


# ------------------------------------------------------------------ the plank ramp and the barrow
RAMP_Y = -2.2                                   # the ramp's centreline, in the pit's width
RAMP_X_LOW, RAMP_X_HIGH = -0.3, -1.62           # from the water floor up to the near bank's rim
RAMP_Z_LOW, RAMP_Z_HIGH = 0.10, 0.35
RAMP_W = 0.9
RAMP_ANGLE = math.atan((RAMP_Z_HIGH - RAMP_Z_LOW) / (RAMP_X_LOW - RAMP_X_HIGH))


def ramp_z(x):
    return RAMP_Z_LOW + (RAMP_Z_HIGH - RAMP_Z_LOW) * (RAMP_X_LOW - x) / (RAMP_X_LOW - RAMP_X_HIGH)


def barrow(B, cx, cy, z0):
    """A wooden wheelbarrow with an iron-banded wheel (at -x, the way it is pushed), its tray heaped with wet clay."""
    tw, td = 0.8, 0.6
    B.box("wood", (cx, cy, z0 + 0.44), (tw, td, 0.05), bevel=0.006, ref=0.5)
    for sy in (-1, 1):
        B.box("wood", (cx, cy + sy * (td / 2 - 0.02), z0 + 0.55), (tw, 0.04, 0.24), rotm=Matrix.Rotation(sy * 0.12, 3, "X"), bevel=0.005, ref=0.5)
    for sx in (-1, 1):
        B.box("wood", (cx + sx * (tw / 2 - 0.02), cy, z0 + 0.55), (0.04, td - 0.02, 0.24), rotm=Matrix.Rotation(-sx * 0.15, 3, "Y"), bevel=0.005, ref=0.5)
    for sy in (-1, 1):
        B.beam((cx + 0.2, cy + sy * 0.26, z0 + 0.42), (cx + 1.05, cy + sy * 0.3, z0 + 0.62), 0.04, 0.05, tile="wood", bevel=0.004)
        B.beam((cx + 0.7, cy + sy * 0.28, z0 + 0.54), (cx + 0.78, cy + sy * 0.26, z0), 0.04, 0.04, tile="wood", bevel=0.004)
    wx = cx - tw / 2 - 0.12
    C.frustum(B, "wood", (wx, cy - 0.04, z0 + 0.22), (wx, cy + 0.04, z0 + 0.22), 0.22, 0.22, n=12, ref=(0.5, 0.2), smooth=False)
    C.frustum(B, "iron", (wx, cy - 0.05, z0 + 0.22), (wx, cy + 0.05, z0 + 0.22), 0.23, 0.23, n=12, caps=(False, False), ref=0.3)
    for sy in (-1, 1):
        B.beam((wx, cy + sy * 0.07, z0 + 0.22), (cx - 0.1, cy + sy * (td / 2 - 0.05), z0 + 0.46), 0.03, 0.03, tile="iron", bevel=0.0)
    C.frustum(B, "clay", (cx, cy, z0 + 0.45), (cx, cy, z0 + 0.72), 0.36, 0.12, n=9, ref=(1.0, 1.0), smooth=True)


def ramp(B):
    """A plank ramp from the water floor up over the near end of the pit onto its rim, a barrow on it. Every plank is 5 cm or more
    above what is under it; the top lands on the near bank, which carries a short level deck."""
    n = int((RAMP_X_LOW - RAMP_X_HIGH) / 0.2) + 1
    length = (RAMP_X_LOW - RAMP_X_HIGH) / math.cos(RAMP_ANGLE)
    for k in range(n):                                                      # cross planks along the slope
        x = RAMP_X_LOW - k * (RAMP_X_LOW - RAMP_X_HIGH) / (n - 1)
        B.box("wood", (x, RAMP_Y, ramp_z(x) + 0.03), (0.19, RAMP_W, 0.045), rotm=Matrix.Rotation(RAMP_ANGLE, 3, "Y"), bevel=0.006, ref=0.6, jitter=0.004)
    for sy in (-1, 1):                                                      # two runners under it, and a low cleat rail either side
        xm = (RAMP_X_LOW + RAMP_X_HIGH) / 2
        B.box("wood", (xm, RAMP_Y + sy * (RAMP_W / 2 - 0.08), ramp_z(xm) - 0.02), (length + 0.1, 0.09, 0.06), rotm=Matrix.Rotation(RAMP_ANGLE, 3, "Y"), bevel=0.006, orient="long", ref=0.6)
        B.box("wood", (xm, RAMP_Y + sy * (RAMP_W / 2 + 0.01), ramp_z(xm) + 0.08), (length, 0.04, 0.07), rotm=Matrix.Rotation(RAMP_ANGLE, 3, "Y"), bevel=0.004, orient="long", ref=0.4)
    for k in range(3):                                                      # the level deck on the near bank, past the ramp's top
        B.box("wood", (RAMP_X_HIGH - 0.12 - k * 0.2, RAMP_Y, HB + 0.03), (0.19, RAMP_W, 0.05), bevel=0.006, ref=0.6, jitter=0.004)
    for sy in (-1, 1):
        B.box("wood", (RAMP_X_HIGH - 0.3, RAMP_Y + sy * (RAMP_W / 2 - 0.1), HB - 0.02), (0.8, 0.09, 0.06), bevel=0.006, orient="long", ref=0.6)
    # the barrow, running up the ramp wheel first (toward -x): built flat, then laid on the slope about the ramp's surface
    before = set(B.bm.verts)
    xb = -0.95
    barrow(B, xb, RAMP_Y, 0.0)
    new = [v for v in B.bm.verts if v not in before]
    piv = Vector((xb, RAMP_Y, ramp_z(xb) + 0.055))
    M = Matrix.Translation(piv) @ Matrix.Rotation(RAMP_ANGLE, 4, "Y") @ Matrix.Translation(-Vector((xb, RAMP_Y, 0.0)))
    bmesh.ops.transform(B.bm, matrix=M, verts=new)


# ------------------------------------------------------------------ the clay heap on its planks, the spade
HEAP = (-HW - 1.25, 1.35)


def heap(B):
    """A squared clay heap on a pallet of planks (left of the door, +y), a spade upright in it."""
    cx, cy = HEAP
    pw, pd = 1.9, 1.6
    for k in range(6):
        B.box("wood", (cx, cy - pd / 2 + 0.14 + k * (pd - 0.28) / 5, 0.07), (pw, 0.24, 0.06), bevel=0.006, ref=0.6, jitter=0.004)
    for sx in (-1, 1):
        B.box("wood", (cx + sx * (pw / 2 - 0.15), cy, 0.03), (0.12, pd, 0.06), bevel=0.006, orient="long", ref=0.6)
    h = 0.78
    C.frustum(B, "clay", (cx, cy, 0.09), (cx, cy, 0.09 + h), 0.98, 0.62, n=4, ref=(1.0, 1.0), smooth=False, rot=math.pi / 4)           # the squared heap
    C.frustum(B, "clay", (cx, cy, 0.09 + h - 0.02), (cx, cy, 0.09 + h + 0.12), 0.64, 0.42, n=4, ref=(1.0, 1.0), smooth=False, rot=math.pi / 4)   # its trimmed top
    for _ in range(6):                                                                    # a few clods fallen off it
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.06, 0.11)
        C.sphere(B, "clay", (cx + math.cos(a) * 0.95, cy + math.sin(a) * 0.8, 0.09 + r * 0.4), (r * 1.2, r * 1.2, r * 0.7), seg=6, rings=3, smooth=False)
    # the spade, upright in the top, a little to the front
    px, py = cx + 0.12, cy - 0.12
    B.box("iron", (px, py, 0.9), (0.22, 0.03, 0.3), rotm=Matrix.Rotation(0.05, 3, "X"), bevel=0.004, ref=0.3)
    B.beam((px, py, 1.0), (px + 0.03, py - 0.01, 1.62), 0.045, 0.045, tile="wood", bevel=0.004)
    B.box("wood", (px + 0.03, py - 0.01, 1.64), (0.04, 0.22, 0.04), bevel=0.004, ref=0.2)


# ------------------------------------------------------------------ the moulds and the bucket at the back
def moulds(B):
    """A stack of open wooden brick moulds (two stacks, three and two high) and a bucket at the foot of the back gable (+x)."""
    x0 = HW + 0.4
    for (y, n, yaw) in ((0.45, 3, 0.05), (-0.05, 2, -0.08)):
        for k in range(n):
            z = 0.04 + k * 0.2
            ym = y + rng.uniform(-0.015, 0.015)
            R = Matrix.Rotation(yaw + rng.uniform(-0.03, 0.03), 3, "Z")
            w, d, h = 0.34, 0.5, 0.18                                                       # one mould: a frame of four boards, a middle divider
            for sy in (-1, 1):
                B.box("wood", (x0, ym + sy * (d / 2 - 0.015), z + h / 2 + 0.02), (w, 0.03, h), bevel=0.004, ref=0.4)
            for sx in (-1, 1):
                B.box("wood", (x0 + sx * (w / 2 - 0.015), ym, z + h / 2 + 0.02), (0.03, d - 0.03, h), bevel=0.004, ref=0.4)
            B.box("wood", (x0, ym, z + h / 2 + 0.02), (w - 0.04, 0.02, h - 0.02), bevel=0.003, ref=0.3)
            B.box("wood", (x0, ym, z + 0.03), (w - 0.04, d - 0.04, 0.02), bevel=0.003, ref=0.3)
    # a plank leaning on the wall beside them, and a spare mould tipped on its side
    B.box("wood", (HW + 0.09, -0.68, 0.52), (0.03, 0.2, 1.0), rotm=Matrix.Rotation(0.1, 3, "Y"), bevel=0.004, ref=0.4)
    # the bucket: a tapering tub with iron hoops and a rope bale
    bx, by = x0 + 0.05, -0.85
    C.frustum(B, "wood", (bx, by, 0.0), (bx, by, 0.42), 0.2, 0.25, n=12, ref=(1.0, 0.6), smooth=False)
    for z, r in ((0.08, 0.205), (0.34, 0.243)):
        C.frustum(B, "iron", (bx, by, z - 0.02), (bx, by, z + 0.02), r, r + 0.008, n=12, caps=(False, False), ref=0.3)
    for sy in (-1, 1):
        B.beam((bx, by + sy * 0.25, 0.38), (bx, by + sy * 0.05, 0.64), 0.015, 0.015, tile="sw5", bevel=0.0)
    B.beam((bx, by - 0.05, 0.64), (bx, by + 0.05, 0.64), 0.015, 0.015, tile="sw5", bevel=0.0)
    C.frustum(B, "sw2", (bx, by, 0.39), (bx, by, 0.405), 0.23, 0.23, n=12, caps=(True, False))   # water in the bucket


# ------------------------------------------------------------------ ground
def smears(B):
    """Wet dark clay smeared on the ground round the heap and the ramp's foot (low, flat, 3 cm up)."""
    for cx, cy, n, spread in ((HEAP[0], HEAP[1], 7, 1.3), (RAMP_X_HIGH - 0.8, RAMP_Y, 6, 0.9)):
        for _ in range(n):
            a = rng.uniform(0, 2 * math.pi)
            d = rng.uniform(0.7, spread)
            C.sphere(B, "clay", (cx + math.cos(a) * d, cy + math.sin(a) * d, 0.03), (rng.uniform(0.15, 0.32), rng.uniform(0.12, 0.25), 0.012), seg=7, rings=2, smooth=False)


def ground(B):
    C.ground_patch(B, "earth", (-0.4, -0.9), 4.1, 3.3, n=40, z=0.02, jitter=0.08)


def build():
    B = C.Builder()
    ground(B)
    sp.walls(B)
    sp.door(B)
    sp.thatch(B)
    pit(B)
    reeds(B)
    ramp(B)
    heap(B)
    moulds(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("boards", "thatch", "clay", "ground")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["planks"] or kd == K["wood"]:
        rgb = to_dark(rgb, DK["boards"], 0.3 * bh.vnoise3(p, 0.4) + 0.35 * (1 - bh._sm(0.1, 0.9, p.z)))          # damp at the foot
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["boards"], 0.6)
        if p.z < 0.5 and p.y < -HD:                                                                               # wet planks over the pit
            rgb = to_dark(rgb, DK["boards"], 0.35)
    elif kd == K["thatch"]:
        rgb = to_dark(rgb, DK["thatch"], 0.4 * bh.vnoise3(p, 0.6) + (0.5 if n.z < -0.2 else 0))
        if n.z > 0.2 and n.y < -0.1 and p.y < -0.3:                                                               # moss/damp on the north slope
            m = max(0.0, bh.vnoise3(p, 0.8) * 1.4 - 0.5)
            rgb = (rgb[0] * (1 - 0.25 * m), rgb[1] * (1 + 0.04 * m), rgb[2] * (1 - 0.3 * m))
    elif kd == K["clay"]:
        wet = 0.08 + 0.22 * (1 - bh._sm(0.05, 0.35, p.z)) + 0.2 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5)
        rgb = to_dark(rgb, DK["clay"], wet)
    elif kd == K["earth"]:
        rgb = to_dark(rgb, DK["ground"], 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        near_heap = (p.x - HEAP[0]) ** 2 + (p.y - HEAP[1]) ** 2 < 2.6
        near_ramp = (p.x - (RAMP_X_HIGH - 0.6)) ** 2 + (p.y - RAMP_Y) ** 2 < 1.4
        if near_heap or near_ramp or p.y < Y0 - 0.2 and p.y > Y1 - 0.5 and PIT_X0 - 0.5 < p.x < PIT_X1 + 0.5:    # wet dark ground round the heap, the ramp and the pit
            rgb = to_dark(rgb, DK["clay"], 0.55)
    return rgb


_straw = bh.tex_straw


def _duller_straw():
    """The sheet's thatch is a duller, browner gold than the shared straw cards."""
    a = _straw()
    a[..., :3] *= np.array([0.68, 0.58, 0.44])
    return a


def main():
    bh.tex_straw = _duller_straw
    argv = C.argv()
    out = C.out_path(argv, "clay-pit-boards.glb") if "--out" in argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "staged", "clay-pit.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "planks": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["boards"]["base"]) * 0.82, rot=1),
        "thatch": lambda h, w: C.swatch_cell("thatch", h, w, np.array(PAL["thatch"]["base"]) * 0.88),
        "clay": lambda h, w: C.swatch_cell("clay", h, w, np.array(PAL["clay"]["base"]) * 1.08),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, np.array([0.09, 0.09, 0.1]) * 2.0),
        "earth": lambda h, w: C.swatch_cell("sand", h, w, np.array(PAL["ground"]["base"]) * 0.9),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[], straw=True)
    print("CLAYPIT_TRIANGLES", tris)
    print("CLAYPIT_BYTES", os.path.getsize(out))
    print("CLAYPIT_OUT", out)


if __name__ == "__main__":
    main()
