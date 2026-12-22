"""The Mine (building id "mine", model id "mine-hill"), built to its look sheet and spec:
docs/art/sheets/mine.png and mine.md.

    blender --background --python tools/blender/build_mine.py -- [--out PATH]

A low grassy, rocky hill, 3.4 m across the front and 3.6 m deep as its hall (`walls` [3.4, 3.6]), its front a rough rock face with
the mine mouth driven into it: a square timber portal of two heavy posts and a lintel with iron straps, dark inside, centred. Short
rails (timber sleepers, iron rails) run out of the mouth with a wooden iron-strapped mine cart on them. At the right, beyond the hill's
flank, a square timber head-frame with a pulley, a rope-wound windlass with a crank and a timbered shaft collar under the pulley. A scree
of dark ore and rubble down the left flank. A low plank sorting bench with three heaps of ore (grey, ochre, pale) and a pick lying by it
at the front left. Back: the grassy hill alone, a small stone vent stub on its crown, rubble at the foot.

Slips in the sheet, as the spec says: the mouth sits left of the middle in the drawing (centred here); the hill is a smooth dome in the
drawing (broken here with rock outcrops).

The hill is one height-field laid over a flat ground patch (nothing below Z = 0). Modelled with the portal on the -X side, then turned
(`gable_front`) so the mouth faces the front (glTF +z); the head-frame side is modelled -Y. Centred on the hall.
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

bh.rng.seed(1402)
rng = bh.rng

L, D = 3.6, 3.4
HW, HD = L / 2, D / 2
HILL_H = 2.55
HILL_Y = 2.45                       # the hill's half-width across the front
HILL_X1 = 3.1                       # where it runs out at the back
PORTAL_HALF, PORTAL_H = 0.72, 1.85

TILES = {
    "rock": (0, 256, 256, 512),
    "grass": (256, 256, 512, 512),
    "wood": (0, 128, 256, 256),
    "iron": (256, 128, 512, 256),
    "ground": (256, 40, 512, 128),
}
PAL = C.palette("mine")
SWATCHES = [
    (0.020, 0.018, 0.018),    # 0 dark: the mouth, the shaft
    (0.14, 0.14, 0.16),       # 1 iron: straps, rails, hinges
    (0.40, 0.33, 0.20),       # 2 rope (judged by eye from the card)
    PAL["ore"]["base"],       # 3 dark ore: scree and the bench's grey heap
    (0.55, 0.40, 0.16),       # 4 ochre ore (judged by eye from the card)
    (0.60, 0.58, 0.52),       # 5 pale ore (judged by eye from the card)
]


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def hfun(x, y):
    """The hill's height at (x, y): a dome that rises to a tall face at the front (x = -HW) and runs out toward the back."""
    fy = max(0.0, 1.0 - (y / HILL_Y) ** 2) ** 0.7
    if x <= -HW:
        gx = 1.0
    else:
        gx = 0.5 * (1 + math.cos(math.pi * min(1.0, (x + HW) / (HILL_X1 + HW)))) ** 0.9
    n = bh.vnoise3(Vector((x * 1.3, y * 1.3, 0.0)), 1.0) - 0.5
    return max(0.0, HILL_H * fy * gx + 0.22 * n * fy * gx)


# ------------------------------------------------------------------ the hill
def hill(B):
    nx, ny = 30, 26
    xs = np.linspace(-HW, HILL_X1, nx)
    ys = np.linspace(-HILL_Y, HILL_Y, ny)
    vs = [[B.bm.verts.new((x, y, hfun(x, y))) for y in ys] for x in xs]
    faces = []
    for i in range(nx - 1):
        for j in range(ny - 1):
            faces.append(B.quad([vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]], (0, 0, 1)))
    B.assign(faces, "grass", ref=2.4)
    # the front: a rough rock face from the ground to the hill's crest line, in as many strips as the grid has columns
    fr = []
    for j in range(ny - 1):
        ya, yb = ys[j], ys[j + 1]
        fr.append(B.quad([B.bm.verts.new((-HW, ya, 0.0)), B.bm.verts.new((-HW, yb, 0.0)), B.bm.verts.new((-HW, yb, hfun(-HW, yb))), B.bm.verts.new((-HW, ya, hfun(-HW, ya)))], (-1, 0, 0)))
    B.assign(fr, "rock", ref=1.6)
    # outcrops of rock breaking through the grass: boulders at the front crest, down the flanks and at the back
    spots = [(-HW + 0.25, -1.9), (-HW + 0.1, 1.9), (-0.4, -2.0), (0.2, 2.0), (1.2, -1.2), (1.7, 1.0), (-HW + 0.05, 0.0), (0.5, 0.2)]
    for x, y in spots:
        r = rng.uniform(0.28, 0.45)
        z = hfun(x, y) + r * 0.1
        C.sphere(B, "rock", (x, y, z), (r * 1.2, r * 1.0, r * 0.75), seg=7, rings=4, smooth=False, rot=Matrix.Rotation(rng.uniform(0, 3), 3, "Z"))
    # the small stone vent stub on the crown
    B.box("rock", (0.9, 0.0, hfun(0.9, 0.0) + 0.17), (0.5, 0.5, 0.42), bevel=0.03, edges="vtop", ref=(0.8, 0.8), jitter=0.01)
    B.box("sw0", (0.9, 0.0, hfun(0.9, 0.0) + 0.38), (0.22, 0.22, 0.05))


# ------------------------------------------------------------------ the portal, the rails, the cart
def portal(B):
    x = -HW
    for sy in (-1, 1):                                             # two heavy posts standing in front of the face, ends in the ground
        B.box("wood", (x - 0.14, sy * (PORTAL_HALF + 0.12), (PORTAL_H + 0.2) / 2), (0.28, 0.24, PORTAL_H + 0.2), bevel=0.02, orient="long", ends=True, ref=0.7)
        for z in (0.5, PORTAL_H - 0.35):
            B.box("sw1", (x - 0.29, sy * (PORTAL_HALF + 0.12), z), (0.03, 0.27, 0.07))
    B.box("wood", (x - 0.16, 0, PORTAL_H + 0.17), (0.32, 2 * PORTAL_HALF + 0.64, 0.3), bevel=0.02, orient="long", ends=True, ref=0.7)   # the lintel
    for sy in (-1, 1):
        B.box("sw1", (x - 0.33, sy * (PORTAL_HALF + 0.12), PORTAL_H + 0.17), (0.03, 0.3, 0.32))
    B.box("sw0", (x - 0.02, 0, (PORTAL_H + 0.0) / 2), (0.05, 2 * PORTAL_HALF, PORTAL_H))             # the dark of the mouth
    for sy in (-1, 1):                                             # timber liners inside, running back, and a prop by the post
        B.box("wood", (x - 0.1, sy * (PORTAL_HALF - 0.04), 0.9), (0.14, 0.08, 1.8), bevel=0.01, ref=0.5)
    B.beam((x - 0.5, PORTAL_HALF + 0.55, 0.0), (x - 0.34, PORTAL_HALF + 0.2, PORTAL_H - 0.1), 0.08, 0.12, bevel=0.01)       # a leaning prop plank


def rails(B):
    x0, x1 = -HW - 0.2, -HW - 4.0
    for sy in (-1, 1):
        B.box("sw1", ((x0 + x1) / 2, sy * 0.36, 0.1), (x0 - x1, 0.05, 0.05), ref=0.3)
    n = int((x0 - x1) / 0.42)
    for k in range(n):
        x = x0 - 0.1 - k * 0.42
        B.box("wood", (x, 0, 0.04), (0.14, 1.0, 0.07), bevel=0.008, orient="long", ref=0.5, ends=True)


def cart(B):
    """A wooden mine cart on the rails: a tapered open box of boards with iron bands and four small iron wheels."""
    cx = -HW - 1.7
    w0, w1, hgt, ln0, ln1 = 0.42, 0.55, 0.52, 0.6, 0.75
    z0 = 0.24
    for sy in (-1, 1):
        B.box("wood", (cx, sy * (w0 + w1) / 2 * 0.5 * 2 / 2 * 1.0, z0 + hgt / 2), (ln1, 0.05, hgt), rotm=Matrix.Rotation(sy * 0.1, 3, "X"), bevel=0.005, ref=0.5)
    for sx in (-1, 1):
        B.box("wood", (cx + sx * (ln1 / 2 - 0.02), 0, z0 + hgt / 2), (0.05, 0.9, hgt), rotm=Matrix.Rotation(-sx * 0.1, 3, "Y"), bevel=0.005, ref=0.5)
    B.box("wood", (cx, 0, z0 + 0.04), (0.7, 0.8, 0.05), bevel=0.005, ref=0.5)
    for z in (z0 + 0.12, z0 + hgt - 0.08):
        B.box("sw1", (cx, 0, z), (ln1 + 0.06, 0.96, 0.04), bevel=0.0)
    for sx in (-0.26, 0.26):
        for sy in (-0.36, 0.36):
            C.frustum(B, "iron", (cx + sx, sy - 0.03, 0.14), (cx + sx, sy + 0.03, 0.14), 0.1, 0.1, n=10, ref=0.4)


# ------------------------------------------------------------------ the head-frame, the bench, the scree
HF_X, HF_Y = -1.0, -2.9


def headframe(B):
    """A square timber head-frame beyond the hill's right flank: two posts, a top beam, a pulley with rope, a rope-wound windlass
    with a crank, and a timbered shaft collar under the pulley."""
    ys = (HF_Y - 0.65, HF_Y + 0.65)
    H = 3.3
    for yy in ys:
        B.box("wood", (HF_X, yy, H / 2), (0.24, 0.24, H), bevel=0.02, orient="long", ends=True, ref=0.8)
        B.box("sw1", (HF_X - 0.13, yy, 0.9), (0.03, 0.26, 0.1))
        for dx in (-0.55, 0.55):                                   # a foot brace each side
            B.beam((HF_X + dx, yy, 0.0), (HF_X + 0.02 * np.sign(dx), yy, 0.9), 0.07, 0.07, bevel=0.005)
    B.box("wood", (HF_X, HF_Y, H + 0.1), (0.3, 1.9, 0.26), bevel=0.02, orient="long", ends=True, ref=0.8)         # the top beam
    for yy in ys:
        B.box("sw1", (HF_X, yy, H + 0.1), (0.34, 0.07, 0.3))
    C.frustum(B, "iron", (HF_X, HF_Y - 0.07, H - 0.5), (HF_X, HF_Y + 0.07, H - 0.5), 0.26, 0.26, n=12, ref=0.4)        # the pulley
    B.box("sw1", (HF_X, HF_Y, H - 0.2), (0.04, 0.05, 0.5))
    # the windlass: a drum between the posts with rope wound on it, a flange each end and a crank
    wx, wz = HF_X + 0.55, 1.15
    B.box("wood", (wx, HF_Y, wz), (0.14, 1.3, 0.14), orient="long", bevel=0.005, ref=0.4)
    C.frustum(B, "wood", (wx, HF_Y - 0.35, wz), (wx, HF_Y + 0.35, wz), 0.26, 0.26, n=12, ref=0.4)
    C.frustum(B, "sw2", (wx, HF_Y - 0.31, wz), (wx, HF_Y + 0.31, wz), 0.29, 0.29, n=12, ref=0.4, caps=(False, False))
    for sy in (-1, 1):
        C.frustum(B, "iron", (wx, HF_Y + sy * 0.37, wz), (wx, HF_Y + sy * 0.4, wz), 0.34, 0.34, n=12, ref=0.4)
    cy = HF_Y + 0.9
    B.box("wood", (wx, cy + 0.15, wz), (0.07, 0.3, 0.07), bevel=0.004)
    B.box("wood", (wx, cy + 0.3, wz - 0.18), (0.07, 0.07, 0.4), bevel=0.004)
    B.beam((wx, HF_Y + 0.31, wz + 0.2), (HF_X, HF_Y, H - 0.5 + 0.22), 0.025, 0.025, tile="sw2", bevel=0.0)           # rope up to the pulley
    B.beam((HF_X, HF_Y, H - 0.5 - 0.22), (HF_X, HF_Y, 0.35), 0.025, 0.025, tile="sw2", bevel=0.0)                   # and down the shaft
    # the shaft collar: a square timber frame round a dark hole, under the pulley
    for sx in (-1, 1):
        B.box("wood", (HF_X + sx * 0.5, HF_Y, 0.11), (0.18, 1.16, 0.22), bevel=0.01, orient="long", ref=0.6, ends=True)
        B.box("wood", (HF_X, HF_Y + sx * 0.5, 0.11), (1.16, 0.18, 0.22), bevel=0.01, orient="long", ref=0.6, ends=True)
    B.box("sw0", (HF_X, HF_Y, 0.07), (0.84, 0.84, 0.03))


def bench(B):
    """A low plank sorting bench with three heaps of ore (grey, ochre, pale) and a pick lying by it (front left, +y)."""
    cx, cy = -HW - 1.2, 2.4
    for dx in (-0.62, 0.62):
        for dy in (-0.28, 0.28):
            B.box("wood", (cx + dx, cy + dy, 0.33), (0.1, 0.1, 0.66), bevel=0.008, orient="long", ends=True, ref=0.5)
    for k in range(3):
        B.box("wood", (cx, cy + (k - 1) * 0.22, 0.7), (1.5, 0.2, 0.06), bevel=0.006, orient="long", ref=0.6, jitter=0.004)
    B.box("wood", (cx, cy, 0.4), (1.3, 0.07, 0.07), ref=0.4)
    for t, sw in ((-0.5, "sw3"), (0.0, "sw4"), (0.5, "sw5")):
        for _ in range(9):
            r = rng.uniform(0.05, 0.1)
            C.sphere(B, sw, (cx + t + rng.uniform(-0.17, 0.17), cy + rng.uniform(-0.15, 0.15), 0.78 + rng.uniform(0, 0.12)), (r, r, r * 0.8), seg=5, rings=3, smooth=False)
    B.beam((cx + 0.9, cy + 0.9, 0.03), (cx + 1.6, cy + 0.6, 0.06), 0.045, 0.045, tile="wood", bevel=0.004)                 # the pick
    B.box("iron", (cx + 0.92, cy + 0.88, 0.06), (0.38, 0.05, 0.05), rotm=Matrix.Rotation(0.4, 3, "Z"), bevel=0.003, ref=0.3)


def scree(B):
    """Dark ore and rubble spilling down the left flank (+y) of the hill and across its foot, and loose stones round the mouth."""
    for _ in range(150):
        t = rng.random()
        x = -HW - 0.4 + t * 3.2 + rng.uniform(-0.2, 0.2)
        y = HILL_Y * (0.35 + 0.55 * rng.random()) - 0.5 * t * rng.random()
        z = hfun(x, y)
        r = rng.uniform(0.04, 0.13)
        C.sphere(B, "sw3" if rng.random() < 0.7 else "rock", (x, y, z + r * 0.4), (r * 1.2, r, r * 0.75), seg=5, rings=3, smooth=False, rot=Matrix.Rotation(rng.uniform(0, 3), 3, "Z"))
    for _ in range(30):
        x, y = rng.uniform(-HW - 1.4, -HW + 0.2), rng.uniform(1.0, 2.6)
        r = rng.uniform(0.05, 0.12)
        C.sphere(B, "sw3", (x, y, r * 0.35), (r, r, r * 0.7), seg=5, rings=3, smooth=False)
    for _ in range(14):                                            # stones round the mouth, clear of the rails
        x, y = rng.uniform(-HW - 1.0, -HW - 0.2), rng.choice((-1, 1)) * rng.uniform(0.7, 1.6)
        r = rng.uniform(0.04, 0.1)
        C.sphere(B, "rock", (x, y, r * 0.4), (r, r, r * 0.7), seg=5, rings=3, smooth=False)


def ground(B):
    C.ground_patch(B, "ground", (-0.3, -0.5), 4.6, 3.9, n=40, z=0.02, jitter=0.08)


def build():
    B = C.Builder()
    ground(B)
    hill(B)
    portal(B)
    rails(B)
    cart(B)
    headframe(B)
    bench(B)
    scree(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("timber", "rock", "grass", "ground")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.5)
    elif kd == K["rock"]:
        rgb = to_dark(rgb, DK["rock"], 0.4 * bh.vnoise3(p, 0.5) + 0.35 * (1 - bh._sm(0.0, 1.0, p.z)))
        if p.x < -HW - 0.01 and abs(p.y) < PORTAL_HALF + 0.4 and p.z < 2.2:           # soot and damp round the mouth
            rgb = to_dark(rgb, DK["rock"], 0.5)
    elif kd == K["grass"]:
        rgb = to_dark(rgb, DK["grass"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.7) + 0.3 * (1 - bh._sm(0.0, 0.8, p.z)))
        if n.z < 0.5:                                                                 # the steep flanks go bare and stony
            rgb = to_dark(rgb, DK["rock"], 0.3)
    elif kd == K["ground"]:
        rgb = to_dark(rgb, DK["ground"], 0.3 * bh.vnoise3(p, 0.6))
        if p.x < -HW - 0.2 and abs(p.y) < 0.9:                                       # ore dust and wet dark earth along the rails
            rgb = to_dark(rgb, DK["ground"], 0.45)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "mine-hill.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "rock": lambda h, w: C.swatch_cell("rock", h, w, np.array(PAL["rock"]["base"]) * 0.9),
        "grass": lambda h, w: C.swatch_cell("grass", h, w, np.array(PAL["grass"]["base"]) * np.array([0.85, 0.97, 0.7])),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["timber"]["base"]) * 0.9),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, np.array([0.09, 0.09, 0.1]) * 2.0),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[])
    print("MINE_TRIANGLES", tris)
    print("MINE_BYTES", os.path.getsize(out))
    print("MINE_OUT", out)


if __name__ == "__main__":
    main()
