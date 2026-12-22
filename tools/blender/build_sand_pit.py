"""The Sand Pit (building id "sand-pit", model id "sand-pit-planks"), built to its look sheet and spec:
docs/art/sheets/sand-pit.png and sand-pit.md.

    blender --background --python tools/blender/build_sand_pit.py -- [--out PATH]

A small one-storey tool shed of weathered vertical planks, 3.0 m across the gables and 4.0 m long, the ridge running front to back,
under steep pale straw thatch at 40 degrees with a bound ridge (a straw cutout fringe, an alpha test, never blended). No chimney.
Front gable: a plank door, centred; a timber screening table with a wire mesh and a cone of sand on it, a heap of sand under it and a
spade leaning on it, left of the door; at the right a plank walkway laid over the pit's near end with a wheelbarrow of sand on it.
Right side: one shuttered window in the middle; a shallow pit of pale sand dug along the whole wall, cut in two rough steps, a few
pebbles and dry tufts. Back: a shuttered window high in the gable, a stack of sacks at the foot of the wall, the pit's far end at the
left edge.

The card has no hut; the shed is the spec's addition so the building has a room and a door (the spec says so).
The pit is dug into a low bank of sand laid round it (a ring of steps), not cut through the ground, so nothing is below Z = 0.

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

bh.rng.seed(1401)
rng = bh.rng

L, D = 4.0, 3.0
HW, HD = L / 2, D / 2
ZH = 2.1
PITCH = 0.84                         # 40 degrees
EAVE, GABLE = 0.45, 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
XR = HW + GABLE
Z0 = 0.12                            # the plank wall stands on a low sill
DOOR_HALF, DOOR_H = 0.42, 1.75
CROWN = 0.02

TILES = {
    "planks": (0, 256, 256, 512),
    "thatch": (256, 256, 512, 512),
    "sand": (0, 128, 256, 256),
    "wood": (256, 128, 512, 256),
    "iron": (0, 0, 256, 128),
}
PAL = C.palette("sand-pit")
SWATCHES = [
    (0.030, 0.030, 0.034),    # 0 dark: shutter gaps
    (0.14, 0.14, 0.16),       # 1 iron straps and hinges
    (0.10, 0.10, 0.11),       # 2 wire mesh of the screen
    (0.42, 0.33, 0.22),       # 3 sacking (judged by eye)
    (0.36, 0.30, 0.17),       # 4 dry tufts (judged by eye)
    (0.40, 0.31, 0.21),       # 5 pebbles (judged by eye from the card)
]


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


# ------------------------------------------------------------------ walls, door, windows
def window(B, ax, s, u, zc, w=0.5, h=0.6):
    """A small shuttered window, the two leaves closed: frame, leaves of boards with ledges and iron straps."""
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


def walls(B):
    n = int(L / 0.26)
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
        B.box("wood", (sx * (HW + 0.04), 0, ZH - 0.05), (0.09, D + 0.3, 0.12), bevel=0.01, orient="long", ends=True)       # the tie beam
    window(B, "y", -1, 0.0, 1.35)                                                                                    # the right side (-y): one window
    window(B, "x", 1, 0.0, 2.45, w=0.45, h=0.5)                                                                      # back: high in the gable


def door(B):
    x, zb = -HW, Z0
    for sy in (-1, 1):
        B.box("wood", (x - 0.05, sy * (DOOR_HALF + 0.08), zb + DOOR_H / 2 + 0.05), (0.1, 0.14, DOOR_H + 0.1), bevel=0.01, orient="long", ref=0.7)
    B.box("wood", (x - 0.05, 0, zb + DOOR_H + 0.08), (0.1, 2 * DOOR_HALF + 0.3, 0.13), bevel=0.01, orient="long", ref=0.7)
    for k in range(4):
        B.box("wood", (x - 0.02, (k - 1.5) * DOOR_HALF / 2, zb + DOOR_H / 2), (0.06, DOOR_HALF / 2 - 0.012, DOOR_H), bevel=0.006, orient="long", ref=0.8)
    for z in (zb + 0.4, zb + DOOR_H - 0.4):
        B.box("sw1", (x - 0.065, 0.0, z), (0.02, 2 * DOOR_HALF - 0.08, 0.07))
    B.box("sw1", (x - 0.08, 0.28, zb + 0.95), (0.03, 0.04, 0.12))
    B.box("wood", (x - 0.4, 0, 0.05), (0.8, 1.2, 0.1), bevel=0.012, ref=0.8)                                            # a plank step


# ------------------------------------------------------------------ the thatch
def thatch(B):
    N = round(2 * XR / 0.7)
    for s in (-1, 1):
        n_out = Vector((0, s * PITCH, 1)).normalized()
        d_up = Vector((0, -s, PITCH)).normalized()

        def P(t, u, s=s):
            return Vector((-XR + 2 * XR * u, s * ROOF_HW * (1 - t), ZE + ROOF_HW * PITCH * t - 0.04 * math.sin(math.pi * u) * t))
        C.thatch_slab(B, P, n_out, d_up, 6, N, T=0.2, step=0.02)
        B.assign([B.quad([B.bm.verts.new(P(0, 0)), B.bm.verts.new(P(0, 1)), B.bm.verts.new(P(1, 1)), B.bm.verts.new(P(1, 0))], -n_out)], "wood", ref=2.0)
        for sx in (-1, 1):                                                                                      # a shaggy edge up each gable
            xe = sx * (XR - 0.03)
            a, b = Vector((xe, s * ROOF_HW, ZE)), Vector((xe, 0, ZA))
            B.beam(a + n_out * 0.1, b + n_out * 0.1, 0.1, 0.3, tile="thatch", bevel=0.0)
    zc = ZA + 0.2
    C.frustum(B, "thatch", (-XR - 0.05, 0, zc), (XR + 0.05, 0, zc), 0.28, 0.28, n=8, ref=(0.6, 0.6), smooth=True, rot=math.pi / 8)    # the bound ridge
    for x in np.linspace(-XR + 0.3, XR - 0.3, 7):                                                               # the ridge's binding
        C.frustum(B, "wood", (x, 0, zc), (x + 0.04, 0, zc), 0.31, 0.31, n=8, caps=(False, False), ref=0.3)


# ------------------------------------------------------------------ the pit
PIT_X0, PIT_X1 = -2.0, 2.3                      # the pit's length, along the right wall (modelled -y)
BANK_W, STEP_W = 0.42, 0.34


def pit(B):
    """A shallow pit of pale sand along the right wall: a bank of sand laid round it, cut in two rough steps down to a floor."""
    y0 = -(HD + 0.12)                           # the wall side of the bank
    y1 = y0 - 1.95                              # the outer edge
    cx, wx = (PIT_X0 + PIT_X1) / 2, PIT_X1 - PIT_X0
    hb, hs = 0.30, 0.16                         # bank rim height, middle step
    # outer bank, three sides (the wall closes the fourth)
    B.box("sand", (cx, y1 + BANK_W / 2, hb / 2), (wx, BANK_W, hb), bevel=0.06, edges="vtop", ref=(2.0, 1.0), jitter=0.025)
    for sx, x in ((-1, PIT_X0), (1, PIT_X1)):
        B.box("sand", (x - sx * BANK_W / 2, (y0 + y1) / 2, hb / 2), (BANK_W, y0 - y1, hb), bevel=0.06, edges="vtop", ref=(1.0, 2.0), jitter=0.025)
    # the middle step, three sides
    xa, xb, yb = PIT_X0 + BANK_W, PIT_X1 - BANK_W, y1 + BANK_W
    B.box("sand", ((xa + xb) / 2, yb + STEP_W / 2, hs / 2), (xb - xa, STEP_W, hs), bevel=0.04, edges="vtop", ref=(2.0, 1.0), jitter=0.02)
    for x in (xa, xb):
        B.box("sand", (x + (STEP_W / 2 if x == xa else -STEP_W / 2), (y0 + yb) / 2, hs / 2), (STEP_W, y0 - yb, hs), bevel=0.04, edges="vtop", ref=(1.0, 2.0), jitter=0.02)
    # the floor
    B.box("sand", ((xa + xb) / 2, (y0 + yb + STEP_W) / 2, 0.035), (xb - xa - 2 * STEP_W, y0 - yb - STEP_W, 0.07), ref=(2.0, 1.0), jitter=0.004)
    # loose sand and a few pebbles on the steps and the floor
    for _ in range(18):
        x = rng.uniform(xa + STEP_W, xb - STEP_W)
        y = rng.uniform(yb + STEP_W + 0.1, y0 - 0.2)
        r = rng.uniform(0.05, 0.12)
        C.sphere(B, "sand", (x, y, 0.07 + r * 0.4), (r * 1.3, r * 1.3, r * 0.7), seg=6, rings=3, smooth=False)
    for _ in range(10):
        x = rng.uniform(PIT_X0 + 0.1, PIT_X1 - 0.1)
        y = y1 + rng.uniform(0.04, BANK_W - 0.05)
        r = rng.uniform(0.04, 0.09)
        C.sphere(B, "sw5", (x, y, hb + 0.01), (r, r, r * 0.7), seg=6, rings=3, smooth=False)
    for k in range(4):                                                                                           # a few dry tufts on the bank
        x = rng.uniform(PIT_X0 + 0.2, PIT_X1 - 0.2)
        y = y1 + 0.25
        for j in range(5):
            a = rng.uniform(0, 2 * math.pi)
            C.frustum(B, "sw4", (x, y, hb), (x + math.cos(a) * 0.1, y + math.sin(a) * 0.1, hb + rng.uniform(0.18, 0.3)), 0.02, 0.0, n=3, caps=(True, False))


# ------------------------------------------------------------------ the sieve, the spade, the walkway and barrow, the sacks
def sieve(B):
    """A timber screening table on four legs, a wire mesh in its frame, a cone of sand on the mesh and a heap under it (left of the door, +y)."""
    cx, cy = -HW - 1.25, 1.35
    tw, td, th = 1.35, 1.0, 0.95
    C.frustum(B, "sand", (cx, cy, 0.0), (cx, cy, 0.5), 0.85, 0.15, n=9, ref=(1.0, 1.0), smooth=True)               # the heap under it
    for dx in (-1, 1):
        for dy in (-1, 1):
            B.box("wood", (cx + dx * (tw / 2 - 0.06), cy + dy * (td / 2 - 0.06), th / 2), (0.1, 0.1, th), bevel=0.008, orient="long", ends=True, ref=0.7)
    for dy in (-1, 1):
        B.box("wood", (cx, cy + dy * (td / 2 - 0.05), th - 0.05), (tw, 0.09, 0.1), bevel=0.008, orient="long", ref=0.7)
        B.box("wood", (cx, cy + dy * (td / 2 - 0.05), 0.35), (tw, 0.06, 0.06), bevel=0.006, orient="long", ref=0.5)
    for dx in (-1, 1):
        B.box("wood", (cx + dx * (tw / 2 - 0.05), cy, th - 0.05), (0.09, td, 0.1), bevel=0.008, orient="long", ref=0.7)
    B.box("sw2", (cx, cy, th - 0.07), (tw - 0.14, td - 0.14, 0.015))                                              # the mesh
    for k in range(7):
        B.box("sw2", (cx - tw / 2 + 0.12 + k * (tw - 0.24) / 6, cy, th - 0.055), (0.012, td - 0.14, 0.012))
    C.frustum(B, "sand", (cx, cy, th - 0.05), (cx + 0.02, cy, th + 0.3), 0.5, 0.06, n=9, ref=(1.0, 1.0), smooth=True)   # the cone of sand
    # a long-handled spade leaning on its far right corner
    p0, p1 = Vector((cx + 0.55, cy - 0.7, 0.0)), Vector((cx + 0.35, cy - 0.35, 1.45))
    B.beam(p0 + (p1 - p0) * 0.28, p1, 0.045, 0.045, tile="wood", bevel=0.004)
    B.box("iron", (p0.x + 0.06, p0.y - 0.02, 0.17), (0.2, 0.025, 0.3), rotm=Matrix.Rotation(0.12, 3, "X"), bevel=0.004, ref=0.3)
    B.box("wood", (p1.x, p1.y, p1.z + 0.03), (0.04, 0.2, 0.04), ref=0.2)                                           # the T-grip


def barrow(B, cx, cy, z0, load=True):
    """A wooden wheelbarrow with an iron-banded wheel, its handles toward -x (the way it is pushed), a heap of sand in the tray."""
    # tray: a tapered box, open at the top
    tw, td = 0.8, 0.6
    B.box("wood", (cx, cy, z0 + 0.44), (tw, td, 0.05), bevel=0.006, ref=0.5)
    for sy in (-1, 1):
        B.box("wood", (cx, cy + sy * (td / 2 - 0.02), z0 + 0.55), (tw, 0.04, 0.24), rotm=Matrix.Rotation(sy * 0.12, 3, "X"), bevel=0.005, ref=0.5)
    for sx in (-1, 1):
        B.box("wood", (cx + sx * (tw / 2 - 0.02), cy, z0 + 0.55), (0.04, td - 0.02, 0.24), rotm=Matrix.Rotation(-sx * 0.15, 3, "Y"), bevel=0.005, ref=0.5)
    for sy in (-1, 1):                                                                                            # handles and legs
        B.beam((cx + 0.2, cy + sy * 0.26, z0 + 0.42), (cx + 1.05, cy + sy * 0.3, z0 + 0.62), 0.04, 0.05, tile="wood", bevel=0.004)
        B.beam((cx + 0.7, cy + sy * 0.28, z0 + 0.54), (cx + 0.78, cy + sy * 0.26, z0), 0.04, 0.04, tile="wood", bevel=0.004)
    wx = cx - tw / 2 - 0.12
    C.frustum(B, "wood", (wx, cy - 0.04, z0 + 0.22), (wx, cy + 0.04, z0 + 0.22), 0.22, 0.22, n=12, ref=(0.5, 0.2), smooth=False)
    C.frustum(B, "iron", (wx, cy - 0.05, z0 + 0.22), (wx, cy + 0.05, z0 + 0.22), 0.23, 0.23, n=12, caps=(False, False), ref=0.3)
    for sy in (-1, 1):
        B.beam((wx, cy + sy * 0.07, z0 + 0.22), (cx - 0.1, cy + sy * (td / 2 - 0.05), z0 + 0.46), 0.03, 0.03, tile="iron", bevel=0.0)
    if load:
        C.frustum(B, "sand", (cx, cy, z0 + 0.45), (cx, cy, z0 + 0.74), 0.36, 0.1, n=9, ref=(1.0, 1.0), smooth=True)


def walkway(B):
    """A plank walkway laid across the pit's near end (right of the door), a wheelbarrow of sand on it."""
    ytop = 0.36                                                      # planks rest on the bank's rim
    y0, y1 = -(HD + 0.12) - 1.95 - 0.1, -(HD - 0.05)                 # across the whole bank, wall side to outside
    xc = -HW - 0.95
    for k in range(5):
        x = xc - 0.4 + k * 0.205
        B.box("wood", (x, (y0 + y1) / 2 - 0.1, ytop - 0.03), (0.19, y1 - y0 + 0.5, 0.05), bevel=0.006, ref=0.6, jitter=0.004)
    for sy in (y0 + 0.1, y1 - 0.1):
        B.box("wood", (xc, sy, ytop - 0.09), (1.15, 0.09, 0.07), bevel=0.006, orient="long", ref=0.6)
    barrow(B, xc, (y0 + y1) / 2 - 0.1, ytop - 0.005)


def sacks(B):
    """Four sacks stacked at the foot of the back gable (modelled +x), low, under the sills."""
    for i, (y, z, r) in enumerate(((0.7, 0.2, 1.0), (1.35, 0.2, 0.95), (1.0, 0.55, 0.9), (-0.7, 0.2, 1.0))):
        C.sphere(B, "sw3", (HW + 0.35, y, z), (0.32 * r, 0.4 * r, 0.22 * r), seg=8, rings=5, smooth=True, rot=Matrix.Rotation(rng.uniform(-0.4, 0.4), 3, "Z"))
        B.box("sw3", (HW + 0.35, y, z + 0.2 * r), (0.2, 0.18, 0.07), bevel=0.02, edges="all", ref=0.3)               # the tied neck


def ground(B):
    C.ground_patch(B, "sand", (-0.4, -0.9), 4.1, 3.3, n=40, z=0.02, jitter=0.08)


def build():
    B = C.Builder()
    ground(B)
    walls(B)
    door(B)
    thatch(B)
    pit(B)
    sieve(B)
    walkway(B)
    sacks(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("boards", "thatch", "sand", "timber")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["planks"] or kd == K["wood"]:
        rgb = to_dark(rgb, DK["boards"], 0.3 * bh.vnoise3(p, 0.4) + 0.35 * (1 - bh._sm(0.1, 0.9, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["boards"], 0.6)
    elif kd == K["thatch"]:
        rgb = to_dark(rgb, DK["thatch"], 0.4 * bh.vnoise3(p, 0.6) + (0.5 if n.z < -0.2 else 0))
        if n.z > 0.2 and n.y < -0.1 and p.y < -0.3:                    # a little moss/damp on the shaded (north, -y) slope
            m = max(0.0, bh.vnoise3(p, 0.8) * 1.4 - 0.5)
            rgb = (rgb[0] * (1 - 0.25 * m), rgb[1] * (1 + 0.04 * m), rgb[2] * (1 - 0.3 * m))
    elif kd == K["sand"]:
        rgb = to_dark(rgb, DK["sand"], 0.35 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        if p.z < 0.3 and p.y < -HD:                                      # wet darker sand at the foot of the pit
            rgb = to_dark(rgb, DK["sand"], 0.45 * (1 - bh._sm(0.05, 0.3, p.z)))
        if p.z < 0.06:                                                   # sand dust paling the ground round the sieve
            rgb = tuple(min(1.0, c * 1.06) for c in rgb)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "sand-pit-planks.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "planks": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["boards"]["base"]) * 0.82, rot=1),
        "thatch": lambda h, w: C.swatch_cell("thatch", h, w, np.array(PAL["thatch"]["base"]) * 0.88),
        "sand": lambda h, w: C.swatch_cell("sand", h, w, PAL["sand"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, np.array([0.09, 0.09, 0.1]) * 2.0),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[], straw=True)
    print("SANDPIT_TRIANGLES", tris)
    print("SANDPIT_BYTES", os.path.getsize(out))
    print("SANDPIT_OUT", out)


if __name__ == "__main__":
    main()
