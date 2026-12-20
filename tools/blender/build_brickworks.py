"""The Brickworks (building id "brickworks", model id "brickworks-timber"), built to its look sheet and spec:
docs/art/sheets/brickworks.png and brickworks.md.

    blender --background --python tools/blender/build_brickworks.py -- [--out PATH]

A long low one-storey works shed of dark weathered vertical timber planks on a low brick footing, 3.8 m across the gables and
6.4 m long, the ridge running front to back, under rust-red clay tiles at 38 degrees. Against the back gable a round squat brick
kiln with a low dome and a small arched stoking door at its foot; from the crown of the dome a tall square brick chimney rises well
above the ridge, tapering, with a stepped cap (`smoke_point` on it); from the front it stands right behind the peak, centred over
the doors. Front gable: a pair of wide plank doors, centred; a neat stack of fired rust-red bricks left of them and a stack of pale
unfired bricks right of them. Right side: two small shuttered windows above a low open lean-to that runs the whole wall under its
own tiled roof on posts, rows of pale unfired bricks drying under it. The lean-to's end shows at the left edge of the front view
and the right edge of the back view.

No slips in the sheet.

Modelled with the ridge along X and the doors on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the shed: `walls` is [gable width, length] = [3.8, 6.4]. The kiln, the chimney and the
lean-to stand outside those walls.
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

bh.rng.seed(961)
rng = bh.rng

L, D = 6.4, 3.8
HW, HD = L / 2, D / 2
ZH = 2.6
Z0 = 0.35                          # the planks stand on a brick footing this high
PITCH = 0.781                      # 38 degrees
EAVE, GABLE = 0.4, 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TT = 0.1
ZR = ZA + TT * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
DOOR_HALF, DOOR_H = 0.95, 2.1
LEAN_D = 1.35                      # the lean-to's depth out from the right wall
LEAN_HI, LEAN_LO = 1.65, 1.15      # its roof's height at the wall and at the posts
KILN_R = 1.45
KX = HW + KILN_R + 0.05            # the kiln's centre, against the back gable
KILN_WALL = 1.05
DOME_TOP = 2.55
CH_TOP = 7.1
SMOKE = None

TILES = {
    "planks": (0, 256, 256, 512),
    "tile": (256, 256, 512, 512),
    "brick": (0, 128, 256, 256),
    "wood": (256, 128, 512, 256),
    "unfired": (256, 40, 512, 128),
}
PAL = C.palette("brickworks")
SWATCHES = [
    (0.030, 0.030, 0.034),    # 0 dark: the stoking door's mouth, the chimney's throat
    (0.14, 0.14, 0.16),       # 1 iron: hinges, straps
    PAL["tile"]["base"],      # 2 clay: ridge cap
    PAL["brick"]["dark"],     # 3 dark fired brick: the arch ring's shadow
]


def unfired_cell(h, w):
    """Pale, matt, unfired clay bricks: no mortar, only a soft grain and the odd darker one."""
    dark, base, light = (np.array(PAL["unfired"][k]) for k in ("dark", "base", "light"))
    r = np.random.default_rng(962)
    t = bh.fbm(h, w, 8, 16, 3, 963)
    col = dark + (base - dark) * (0.55 + 0.9 * t)[..., None]
    col = col + (light - base) * (r.random((h, w)) * 0.35)[..., None]
    return np.clip(col, 0, 1)


def brick_cell(h, w):
    return C.tex_brick(h, w, PAL["brick"], course=16, brick=48, seed=964)


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def put(B, ax, s, u, tile, n, a, th, hh, zz, du=0.0, **kw):
    if ax == "y":
        return B.box(tile, (u + du, s * (HD + n), zz), (a, th, hh), **kw)
    return B.box(tile, (s * (HW + n), u + du, zz), (th, a, hh), **kw)


def window(B, s, u, zc=2.0, w=0.62, h=0.7):
    """A small shuttered window, the two leaves closed: a frame and two leaves of boards with iron straps."""
    put(B, "y", s, u, "wood", 0.04, w + 0.22, 0.08, 0.09, zc + h / 2 + 0.07, bevel=0.008, ref=0.4)
    put(B, "y", s, u, "wood", 0.06, w + 0.28, 0.12, 0.08, zc - h / 2 - 0.06, bevel=0.008, ref=0.4)
    for sd in (-1, 1):
        put(B, "y", s, u, "wood", 0.04, 0.09, 0.08, h + 0.2, zc, du=sd * (w / 2 + 0.08), bevel=0.008, ref=0.4)
        for k in range(2):
            put(B, "y", s, u, "wood", 0.075, w / 4 - 0.006, 0.04, h + 0.06, zc, du=sd * (w / 8 + k * w / 4), bevel=0.005, ref=0.3)
        for z in (zc - h * 0.3, zc + h * 0.3):
            put(B, "y", s, u, "sw1", 0.105, w / 2 - 0.04, 0.02, 0.05, z, du=sd * (w / 4))
    put(B, "y", s, u, "sw0", 0.02, 0.012, 0.03, h, zc)


# ------------------------------------------------------------------ the shed
def walls(B):
    n_long, n_gable = int(L / 0.2), int(D / 0.2)
    C.plank_wall(B, "planks", (-HW, HD, 0), (HW, HD, 0), n_long, lambda u: ZH, (0, 1, 0), z0=Z0)
    C.plank_wall(B, "planks", (HW, -HD, 0), (-HW, -HD, 0), n_long, lambda u: ZH, (0, -1, 0), z0=Z0)
    C.plank_wall(B, "planks", (HW, -HD, 0), (HW, HD, 0), n_gable, lambda u: peak_y(-HD + 2 * HD * u), (1, 0, 0), z0=Z0)
    C.plank_wall(B, "planks", (-HW, -HD, 0), (-HW, HD, 0), n_gable, lambda u: peak_y(-HD + 2 * HD * u), (-1, 0, 0), z0=Z0)
    for sy in (-1, 1):                                                                       # a low brick footing all round
        B.box("brick", (0, sy * (HD + 0.04), Z0 / 2), (L + 0.18, 0.2, Z0 + 0.02), bevel=0.015, edges="vtop", ref=(1.2, 0.5), jitter=0.004)
        B.box("wood", (0, sy * (HD + 0.05), ZH - 0.08), (L + 0.2, 0.09, 0.16), bevel=0.01, orient="long", ends=True)
    for sx in (-1, 1):
        B.box("brick", (sx * (HW + 0.04), 0, Z0 / 2), (0.2, D, Z0 + 0.02), bevel=0.015, edges="vtop", ref=(1.2, 0.5), jitter=0.004)
        for sy in (-1, 1):
            B.box("wood", (sx * (HW + 0.03), sy * (HD + 0.03), ZH / 2 + 0.1), (0.16, 0.16, ZH - 0.1), bevel=0.01, orient="long", ends=True)
    for sy in (-1, 1):
        for u in (-1.5, 1.5):
            window(B, sy, u)


def doors(B):
    x = -HW
    for sy in (-1, 1):
        B.box("wood", (x - 0.07, sy * (DOOR_HALF + 0.1), Z0 + DOOR_H / 2 + 0.1), (0.14, 0.2, DOOR_H + 0.2), bevel=0.012, orient="long", ref=0.8)
    B.box("wood", (x - 0.08, 0, Z0 + DOOR_H + 0.14), (0.16, 2 * DOOR_HALF + 0.5, 0.2), bevel=0.012, orient="long", ref=0.8)
    for sy in (-1, 1):
        for k in range(4):
            B.box("wood", (x - 0.03, sy * (0.12 + (k + 0.5) * (DOOR_HALF - 0.12) / 4), Z0 + DOOR_H / 2), (0.07, (DOOR_HALF - 0.12) / 4 - 0.01, DOOR_H),
                  bevel=0.006, orient="long", ref=0.8)
        for z in (Z0 + 0.4, Z0 + DOOR_H - 0.4):
            B.box("wood", (x - 0.08, sy * (DOOR_HALF / 2 + 0.05), z), (0.04, DOOR_HALF - 0.1, 0.1), bevel=0.006, ref=0.5)
            B.box("sw1", (x - 0.11, sy * (DOOR_HALF / 2 + 0.05), z), (0.02, DOOR_HALF - 0.14, 0.05))
        B.box("sw1", (x - 0.1, sy * 0.1, Z0 + 1.0), (0.03, 0.03, 0.12))
    B.box("brick", (x - 0.2, 0, 0.07), (0.4, 2 * DOOR_HALF + 0.4, 0.14), bevel=0.012, edges="vtop", ref=(1.0, 0.5))


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "tile", s, -XR, XR, ROOF_HW, ZE, PITCH, TT, 2.4, under="wood", du=1.3, dv=1.7)
    n = int(2 * XR / 0.3)
    for i in range(n):
        xa, xb = -XR + 2 * XR * i / n, -XR + 2 * XR * (i + 1) / n
        r = 0.125 if i % 2 else 0.12
        C.frustum(B, "sw2", (xa, 0, ZR + 0.04), (xb + 0.01, 0, ZR + 0.04), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):
        x = sx * (XR + 0.02)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.06), ZE - 0.1 - 0.06 * PITCH), (x, 0.0, ZR + 0.05), 0.06, 0.2, bevel=0.01)
    for sy in (-1, 1):
        for x in np.linspace(-HW + 0.3, HW - 0.3, 6):
            B.box("wood", (x, sy * (ROOF_HW - 0.2), ZE + 0.02), (0.08, 0.45, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)


# ------------------------------------------------------------------ the lean-to and the brick
def lean_to(B):
    """A low open lean-to the whole length of the right wall under its own tiled roof on posts, pale unfired bricks drying in rows."""
    x0, x1 = -HW - 0.25, HW + 0.1
    ln = x1 - x0
    xc = (x0 + x1) / 2
    ang = math.atan2(LEAN_HI - LEAN_LO, LEAN_D + 0.15)
    mid = ((LEAN_HI + LEAN_LO) / 2, -(HD + (LEAN_D + 0.15) / 2 - 0.05))
    B.box("tile", (xc, mid[1], mid[0] + 0.05), (ln + 0.2, math.hypot(LEAN_D + 0.15, LEAN_HI - LEAN_LO) + 0.05, 0.07),
          rotm=Matrix.Rotation(ang, 3, "X"), ref=2.4)                                                      # the tiled roof, falling away from the wall
    B.box("wood", (xc, -(HD + LEAN_D + 0.08), LEAN_LO - 0.06), (ln + 0.2, 0.1, 0.12), bevel=0.01, orient="long", ends=True, ref=0.7)        # its front beam
    B.box("wood", (xc, -(HD + 0.06), LEAN_HI - 0.12), (ln, 0.1, 0.14), bevel=0.01, orient="long", ends=True, ref=0.7)                       # the wall plate
    for xx in np.linspace(x0 + 0.2, x1 - 0.2, 6):
        B.box("wood", (xx, -(HD + LEAN_D), LEAN_LO / 2), (0.13, 0.13, LEAN_LO), bevel=0.01, orient="long", ends=True, ref=0.5)            # the posts
        B.beam((xx, -(HD + LEAN_D), LEAN_LO - 0.35), (xx, -(HD + LEAN_D - 0.5), LEAN_LO - 0.06), 0.06, 0.07, bevel=0.005)
    # rows of pale unfired bricks on the floor, two long rows with a gap, each a low double course
    for yy in (-(HD + 0.4), -(HD + 0.95)):
        k = int((ln - 0.5) / 0.3)
        for i in range(k):
            xx = x0 + 0.3 + i * 0.3
            for layer in range(2):
                B.box("unfired", (xx + rng.uniform(-0.01, 0.01), yy, 0.06 + layer * 0.115), (0.26, 0.3, 0.1), bevel=0.006, ref=0.4)


def stacks(B):
    # a neat stack of fired rust-red bricks, left of the doors (modelled +y): courses of bricks, a header course on top
    fx, fy = -HW - 0.7, 1.55
    for layer in range(10):
        for i in range(2):
            for j in range(3):
                B.box("brick", (fx - 0.22 + i * 0.44 + rng.uniform(-0.005, 0.005), fy - 0.34 + j * 0.34 + (0.0 if layer % 2 else 0.01), 0.06 + layer * 0.1),
                      (0.42, 0.32, 0.095), bevel=0.006, ref=0.5)
    # a stack of pale unfired bricks, right of the doors (modelled -y)
    ux, uy = -HW - 0.7, -1.7
    for layer in range(8):
        for i in range(3):
            for j in range(3):
                B.box("unfired", (ux - 0.3 + i * 0.3, uy - 0.33 + j * 0.33, 0.06 + layer * 0.11), (0.28, 0.31, 0.1), bevel=0.006, ref=0.4)


# ------------------------------------------------------------------ the kiln and its chimney
def kiln(B):
    """A round squat brick kiln with a low dome against the back gable, a small arched stoking door at its foot, and a tall square
    chimney tapering up from the crown of the dome, a stepped cap on top."""
    global SMOKE
    cx = KX
    n = 20
    C.frustum(B, "brick", (cx, 0, 0), (cx, 0, KILN_WALL), KILN_R + 0.03, KILN_R, n=n, caps=(False, False), ref=(1.0, 0.6))
    C.frustum(B, "brick", (cx, 0, KILN_WALL - 0.02), (cx, 0, KILN_WALL + 0.14), KILN_R + 0.14, KILN_R + 0.14, n=n, caps=(False, True), ref=(1.0, 0.3))   # a cornice ring
    prev = (cx, 0, KILN_WALL + 0.14, KILN_R + 0.02)
    segs = 6
    for k in range(1, segs + 1):                                                                           # the low dome, a flattened quarter of a round
        th = (math.pi / 2) * k / segs * 0.97
        z = KILN_WALL + 0.14 + (DOME_TOP - KILN_WALL - 0.14) * math.sin(th)
        r = max((KILN_R + 0.02) * math.cos(th), 0.66)
        C.frustum(B, "brick", (cx, 0, prev[2]), (cx, 0, z), prev[3], r, n=n, caps=(False, k == segs), ref=(1.0, 0.6), smooth=False)
        prev = (cx, 0, z, r)
    # the stoking door: a small block on the back of the kiln, a dark arch in it, a ring of brick round it
    bx = cx + KILN_R - 0.05
    B.box("brick", (bx + 0.12, 0, 0.5), (0.42, 1.3, 1.0), bevel=0.012, edges="vtop", ref=(1.0, 0.6))
    xf = bx + 0.34
    pts = [(-0.3, 0.06), (0.3, 0.06)] + [(0.3 * math.cos(math.pi * k / 8), 0.5 + 0.3 * math.sin(math.pi * k / 8)) for k in range(0, 9)]
    f = B.quad([B.bm.verts.new((xf, u, z)) for u, z in pts], (1, 0, 0))
    B.assign([f], "sw0")
    for k in range(9):
        a = math.pi * (k + 0.5) / 9
        rc = 0.3 + 0.07
        B.box("brick", (xf + 0.015, rc * math.cos(a), 0.5 + rc * math.sin(a)), (0.1, 0.17, 0.14), rotm=Matrix.Rotation(a - math.pi / 2, 3, "X"), bevel=0.006, ref=0.4)
    for sy in (-1, 1):
        B.box("brick", (xf + 0.015, sy * 0.37, 0.28), (0.1, 0.14, 0.5), bevel=0.006, ref=0.4)
    # the chimney: square, tapering, from the crown of the dome
    z0, z1 = DOME_TOP - 0.1, CH_TOP - 0.45
    C.frustum(B, "brick", (cx, 0, z0), (cx, 0, z1), 0.66, 0.5, n=4, rot=math.pi / 4, ref=(1.0, 1.0), caps=(False, False))
    for k in range(3):                                                                                     # a stepped cap, each step no more than 45 degrees
        zz = z1 + k * 0.11
        hs = 0.36 + 0.1 * k
        B.box("brick", (cx, 0, zz + 0.055), (2 * hs, 2 * hs, 0.11), bevel=0.01, ref=(0.6, 0.3))
    B.box("brick", (cx, 0, z1 + 0.33 + 0.16), (0.78, 0.78, 0.22), bevel=0.01, ref=(0.6, 0.3))
    B.box("sw0", (cx, 0, CH_TOP + 0.002), (0.38, 0.38, 0.006))
    SMOKE = Vector((cx, 0.0, CH_TOP + 0.2))


def build():
    B = C.Builder()
    walls(B)
    doors(B)
    roof(B)
    lean_to(B)
    stacks(B)
    kiln(B)
    return B


DK = {k: C.ratio(PAL[k]) for k in ("planks", "timber", "tile", "brick", "unfired")}
DUST = (0.82, 0.55, 0.42)


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["planks"]:
        base = 0.35 * (1 - bh._sm(0.2, 1.4, p.z)) + 0.2 * bh.vnoise3(p, 0.5)
        grey = bh._sm(HW - 3.0, HW, p.x)                                                                    # greyer near the kiln
        rgb = to_dark(rgb, DK["planks"], base + 0.3 * grey)
        rgb = tuple(c * (1 - 0.08 * grey) + 0.03 * grey for c in rgb)
        if p.x < -HW + 1.5 and p.z < 1.0:                                                                    # red brick dust round the front stacks
            t = 0.35 * (1 - bh._sm(0.2, 1.0, p.z))
            rgb = tuple(c * (1 - t) + c * d * t for c, d in zip(rgb, DUST))
    elif kd == K["brick"]:
        damp = (1 - bh._sm(0.0, 0.7, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["brick"], 0.5 * damp + 0.2 * bh.vnoise3(p, 0.3))
        if p.x > HW:                                                                                         # soot on the kiln's dome and down the chimney
            top = bh._sm(DOME_TOP - 0.9, DOME_TOP + 0.3, p.z)
            cap = bh._sm(CH_TOP - 1.8, CH_TOP, p.z)
            rgb = to_dark(rgb, DK["brick"], 0.45 * top + 0.5 * cap)
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.1 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["tile"], 0.3 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.5)
    elif kd == K["unfired"]:
        rgb = to_dark(rgb, DK["unfired"], 0.25 * bh.vnoise3(p, 0.3))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "brickworks-timber.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "planks": lambda h, w: C.swatch_cell("timber", h, w, PAL["planks"]["base"], rot=1),
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "brick": brick_cell,
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "unfired": unfired_cell,
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("BRICKWORKS_TRIANGLES", tris)
    print("BRICKWORKS_BYTES", os.path.getsize(out))
    print("BRICKWORKS_OUT", out)


if __name__ == "__main__":
    main()
