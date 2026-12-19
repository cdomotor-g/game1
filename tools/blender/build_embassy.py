"""The Embassy (building id "embassy", model id "embassy-stone"), built to its look sheet and spec:
docs/art/sheets/embassy.png and embassy.md.

    blender --background --python tools/blender/build_embassy.py -- [--out PATH]

A well-kept two-storey limestone town house, 3.6 m across the gables and 4.2 m long, with dressed corners and a string course
between the floors, the ridge running front to back, under muted red clay tile at 38 degrees. A plain stone stack with three small
pots rises up the middle of the back gable and above the ridge (`smoke_point` on it). Front gable: a panelled door, centred, at the
top of three stone steps (worn pale in the middle) under a small gabled porch hood on two brackets; a tall sash window each side of
the door and two above; a blue pennant on a pole, on an iron bracket above the porch, leaning out over it at about 45 degrees; a
small table with two facing stools, a sealed scroll and a lidded chest right of the steps; a clipped bay tree in a square stone
tub left of the steps. Each long side: two tall windows on each floor, upper over lower. Back: the stack, two windows on each floor.

Slips in the sheet, as the spec says: the pennant pole leans out over the porch (the front view draws it upright); the stack stands
on the back gable (the side view draws it in from the gable); two windows a floor on the back (kept as drawn).

The pennant measures a faded grey-blue (#969ca6) off the sheet; it is lifted to a clearer mid blue here (sRGB 0.38, 0.52, 0.76) so
it reads as a flag at game distance.

Modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [3.6, 4.2].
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

bh.rng.seed(921)
rng = bh.rng

L, D = 4.2, 3.6
HW, HD = L / 2, D / 2
ZH = 5.0
PITCH = 0.781
EAVE, GABLE = 0.35, 0.2
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TT = 0.1
ZR = ZA + TT * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
SILL = 0.45                        # the door sill: the top of three steps
DOOR_HALF, DOOR_H = 0.45, 2.05
STRING_Z = 2.5
CH_X0, CH_X1 = HW - 0.5, HW + 0.3
CH_TOP = ZR + 0.9
WINDOWS = []

TILES = {
    "ashlar": (0, 256, 256, 512),
    "tile": (256, 256, 512, 512),
    "dress": (0, 0, 256, 256),
    "wood": (256, 40, 512, 256),
}
PAL = C.palette("embassy")
SWATCHES = [
    (0.030, 0.035, 0.045),    # 0 dark glass
    (0.14, 0.14, 0.16),       # 1 iron
    PAL["tile"]["base"],      # 2 clay: ridge cap, chimney pots
    (0.38, 0.52, 0.76),       # 3 the pennant, a clear mid blue (lifted from the sheet's faded #969ca6)
    (0.19, 0.31, 0.13),       # 4 bay leaf (judged by eye)
    (0.86, 0.79, 0.62),       # 5 paper: the scroll
    (0.42, 0.26, 0.15),       # 6 the lidded chest, dark oak
]
SMOKE = None


def ashlar_cell(h, w):
    base = np.array(PAL["stone"]["base"])
    a = C.swatch_cell("stone", h, w, base)
    a = 0.45 * a + 0.55 * base * C.structure(a, 0.8, 1.15)[..., None] ** 0.5
    r = np.random.default_rng(922)
    mortar = np.clip(np.array(PAL["stone"]["light"]) * 1.06, 0, 1)
    rows = 7
    rh = h // rows
    for ry in range(rows):
        y0, y1 = ry * rh, (ry + 1) * rh
        x = -int(r.integers(0, 40))
        while x < w:
            bw = int(r.integers(int(rh * 1.4), int(rh * 2.4)))
            x0, x1 = max(0, x), min(w, x + bw)
            if x1 > x0:
                a[y0:y1, x0:x1] *= 0.93 + 0.12 * r.random()
                a[y0:y1, x0:x0 + 3] = mortar
                a[y0 + 3:y1 - 1, x0 + 3:x0 + 4] *= 0.82
            x += bw
        a[y0:y0 + 3] = mortar
        a[y1 - 4:y1 - 3] *= 0.82
    return np.clip(a, 0, 1)


def dress_cell(h, w):
    """Smooth dressed limestone, a little paler than the walls, in rows with fine joints (quoins, surrounds, steps, the tub)."""
    base = np.clip(np.array(PAL["stone"]["light"]) * 0.99, 0, 1)
    a = C.swatch_cell("stone", h, w, base)
    a = 0.3 * a + 0.7 * base * C.structure(a, 0.85, 1.12)[..., None] ** 0.5
    r = np.random.default_rng(923)
    joint = np.array(PAL["stone"]["dark"]) * 1.1
    rows = 5
    rh = h // rows
    for ry in range(rows):
        y0 = ry * rh
        x = -int(r.integers(0, 40))
        while x < w:
            bw = int(r.integers(int(rh * 1.3), int(rh * 2.2)))
            if 0 <= x < w:
                a[y0:y0 + rh, x:x + 2] = joint
            a[y0:y0 + rh, max(0, x):min(w, x + bw)] *= 0.94 + 0.12 * r.random()
            x += bw
        a[y0:y0 + 2] = joint
    return np.clip(a, 0, 1)


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def box_on(B, ax, s, u, tile, n, a, th, hh, zz, **kw):
    du = kw.pop("du", 0)
    if ax == "y":
        return B.box(tile, (u + du, s * (HD + n), zz), (a, th, hh), **kw)
    return B.box(tile, (s * (HW + n), u + du, zz), (th, a, hh), **kw)


def win(B, ax, s, u, zc, w=0.64, h=1.25):
    """A tall sash window: dark glass, six over six panes in pale timber, in a dressed surround with a sill and a flat head."""
    WINDOWS.append((ax, u, s, zc))
    box_on(B, ax, s, u, "sw0", 0.01, w, 0.05, h, zc)
    box_on(B, ax, s, u, "dress", 0.05, w + 0.36, 0.13, 0.12, zc - h / 2 - 0.06, bevel=0.012, ref=0.6)
    box_on(B, ax, s, u, "dress", 0.05, w + 0.3, 0.12, 0.14, zc + h / 2 + 0.07, bevel=0.012, ref=0.6)
    for sd in (-1, 1):
        box_on(B, ax, s, u, "dress", 0.05, 0.1, 0.12, h + 0.1, zc, du=sd * (w / 2 + 0.05), bevel=0.01, ref=0.5)
        box_on(B, ax, s, u, "wood", 0.04, 0.045, 0.04, h, zc, du=sd * (w / 2 - 0.02), bevel=0.004, ref=0.3)
    box_on(B, ax, s, u, "wood", 0.04, w, 0.04, 0.05, zc + 0.02, bevel=0.004, ref=0.3)                      # the meeting rail
    for k in (-1, 1):
        box_on(B, ax, s, u, "wood", 0.04, 0.025, 0.03, h, zc, du=k * w / 6, ref=0.3)
    for z in (zc - h / 4 - 0.02, zc + h / 4 + 0.03):
        box_on(B, ax, s, u, "wood", 0.04, w, 0.03, 0.025, z, ref=0.3)


def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "ashlar", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0.0, ZH, (0, sy, 0), ref=2.4, du=1.25, dv=1.25)
    for sx in (-1, 1):
        C.panel_wall(B, "ashlar", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0.0, ZH + 0.001, (sx, 0, 0), ref=2.4, du=1.0, dv=1.25)
        C.panel_wall(B, "ashlar", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=2.4, du=HD / 2, top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    # a plinth, a string course between the floors, dressed quoins up the corners
    for sy in (-1, 1):
        B.box("dress", (0, sy * (HD + 0.03), 0.16), (L + 0.12, 0.08, 0.32), bevel=0.015, ref=(2.4, 0.5))
        B.box("dress", (0, sy * (HD + 0.03), STRING_Z), (L + 0.1, 0.07, 0.14), bevel=0.012, ref=(2.4, 0.4))
    for sx in (-1, 1):
        B.box("dress", (sx * (HW + 0.03), 0, 0.16), (0.08, D + 0.12, 0.32), bevel=0.015, ref=(2.4, 0.5))
        B.box("dress", (sx * (HW + 0.03), 0, STRING_Z), (0.07, D + 0.1, 0.14), bevel=0.012, ref=(2.4, 0.4))
    for sx in (-1, 1):
        for sy in (-1, 1):
            z, k = 0.32, 0
            while z < ZH - 0.1:
                hh = 0.36 + 0.08 * (k % 2)
                lx, ly = (0.5, 0.26) if k % 2 else (0.26, 0.5)
                B.box("dress", (sx * (HW - lx / 2 + 0.035), sy * (HD - ly / 2 + 0.035), z + hh / 2), (lx, ly, hh - 0.02), bevel=0.01, edges="vtop",
                      ref=(0.8, 0.5), jitter=0.003)
                z += hh
                k += 1
    # windows: two a floor on each long side, two a floor on the back, one each side of the door and two above
    for sy in (-1, 1):
        for u in (-0.9, 0.9):
            win(B, "y", sy, u, 1.5)
            win(B, "y", sy, u, 3.95)
    for u in (-1.0, 1.0):
        win(B, "x", 1, u, 1.5)
        win(B, "x", 1, u, 3.95)
        win(B, "x", -1, u, 3.95)
    win(B, "x", -1, -1.0, 1.5)
    win(B, "x", -1, 1.0, 1.5)


def door(B):
    """The panelled door at the top of three steps, under a small gabled porch hood on two brackets."""
    x, zb = -HW, SILL
    for sy in (-1, 1):
        B.box("dress", (x - 0.06, sy * (DOOR_HALF + 0.12), zb + DOOR_H / 2 + 0.06), (0.12, 0.22, DOOR_H + 0.12), bevel=0.012, ref=0.7)
    B.box("dress", (x - 0.07, 0, zb + DOOR_H + 0.12), (0.14, 2 * DOOR_HALF + 0.5, 0.16), bevel=0.012, ref=0.7)
    B.box("wood", (x - 0.02, 0, zb + DOOR_H / 2), (0.08, 2 * DOOR_HALF, DOOR_H), ref=1.0)
    for sy in (-1, 1):
        for z0, z1 in ((0.15, 0.95), (1.05, 1.9)):
            B.box("wood", (x - 0.07, sy * DOOR_HALF * 0.5, zb + (z0 + z1) / 2), (0.03, DOOR_HALF - 0.12, z1 - z0), bevel=0.008, ref=0.5)
    B.box("sw1", (x - 0.1, DOOR_HALF - 0.12, zb + 1.0), (0.03, 0.05, 0.05))
    # three steps, treads worn pale in the middle by the weathering
    for xa, xb, h in ((x - 0.3, x, SILL), (x - 0.6, x - 0.3, 0.3), (x - 0.9, x - 0.6, 0.15)):
        B.box("dress", ((xa + xb) / 2, 0, h / 2), (xb - xa, 1.5, h), bevel=0.015, edges="vtop", ref=(1.0, 1.0), jitter=0.003)
    # the gabled porch hood: a pediment, two small tile slopes, two brackets
    zt = zb + DOOR_H + 0.45
    pr = 0.75
    C.prism_yz(B, "dress", [(-0.8, zt), (0.8, zt), (0.0, zt + 0.55)], x - pr - 0.04, x - pr + 0.04, ref=1.0)
    for sy, th in ((1, -35), (-1, 35)):
        B.box("tile", (x - pr / 2 - 0.02, sy * 0.46, zt + 0.3), (pr + 0.1, 1.08, 0.05), rotm=Matrix.Rotation(math.radians(th), 3, "X"), ref=1.0)
    B.box("sw2", (x - pr / 2 - 0.02, 0, zt + 0.57), (pr + 0.1, 0.1, 0.07), bevel=0.01)
    for sy in (-1, 1):
        B.beam((x - 0.03, sy * 0.72, zt - 0.5), (x - pr + 0.06, sy * 0.72, zt - 0.02), 0.07, 0.07, bevel=0.008)
        B.box("wood", (x - 0.04, sy * 0.72, zt - 0.3), (0.07, 0.08, 0.6), bevel=0.008, orient="long", ref=0.5)


def pennant(B):
    """A pole on an iron bracket above the porch, leaning out over it at about 45 degrees, with a long blue pennant."""
    x = -HW
    p0 = Vector((x - 0.1, 0.0, 3.55))
    p1 = Vector((x - 1.5, 0.0, 5.0))
    B.beam(p0 + Vector((0, 0, -0.35)), p0 + (p1 - p0) * 0.15, 0.06, 0.06, tile="sw1", bevel=0.0)
    B.box("sw1", (x - 0.06, 0, 3.3), (0.1, 0.1, 0.3))
    B.beam(p0, p1, 0.07, 0.07, bevel=0.008)
    B.box("sw1", (x - 0.12, 0, 3.55), (0.18, 0.18, 0.14))                                  # the iron bracket's socket
    # the pennant: a long strip of cloth hung from the outer half of the pole, a swallow-tail at its foot, two-sided, a little rippled
    cols = [0.30 + 0.30 * i / 4 for i in range(5)]                                   # t along the pole of each column
    lens = (1.9, 1.9, 1.35, 1.9, 1.9)
    rows = 4
    for side in (1, -1):
        grid = []
        for i, t in enumerate(cols):
            top = p0 + (p1 - p0) * t
            grid.append([B.bm.verts.new((top.x - 0.02 * j - 0.03 * math.sin(j * 1.3 + i),
                                         side * 0.006 + 0.03 * math.sin(j * 1.1 + i * 0.7) * (j / rows), top.z - lens[i] * j / rows))
                         for j in range(rows + 1)])
        faces = [B.quad([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]], (0, side, 0)) for i in range(4) for j in range(rows)]
        B.assign(faces, "sw3")


def props(B):
    # a table with two facing stools, a sealed scroll and a lidded chest, right of the steps (modelled -y)
    tx, ty = -HW - 0.55, -2.35
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (tx + sx * 0.27, ty + sy * 0.38, 0.3), (0.06, 0.06, 0.6), bevel=0.005, ref=0.4)
    B.box("wood", (tx, ty, 0.63), (0.7, 1.0, 0.06), bevel=0.01, ref=0.7)
    B.box("wood", (tx, ty, 0.55), (0.62, 0.92, 0.07), ref=0.5)
    C.frustum(B, "sw5", (tx - 0.1, ty - 0.25, 0.72), (tx + 0.1, ty - 0.25, 0.72), 0.04, 0.04, n=8)                     # the scroll
    B.box("sw6", (tx, ty + 0.2, 0.755), (0.26, 0.38, 0.14), bevel=0.012, edges="all")                                    # the lidded chest
    B.box("sw1", (tx, ty + 0.2, 0.76), (0.275, 0.05, 0.145))
    for sy in (-1, 1):                                                                                                    # two stools, facing
        sx_, sy_ = tx - 0.55 if sy < 0 else tx + 0.55, ty
        C.frustum(B, "wood", (sx_, sy_, 0.0), (sx_, sy_, 0.44), 0.15, 0.17, n=8, ref=0.4)
        C.frustum(B, "wood", (sx_, sy_, 0.42), (sx_, sy_, 0.46), 0.19, 0.19, n=8, ref=0.4)
    # a clipped bay tree in a square stone tub, left of the steps (modelled +y)
    bx, by = -HW - 0.55, 2.35
    B.box("dress", (bx, by, 0.3), (0.74, 0.74, 0.6), bevel=0.02, edges="vtop", ref=(0.8, 0.8), jitter=0.004)
    B.box("dress", (bx, by, 0.62), (0.82, 0.82, 0.08), bevel=0.015, ref=0.6)
    B.box("sw0", (bx, by, 0.665), (0.6, 0.6, 0.02))
    B.beam((bx, by, 0.62), (bx, by, 1.75), 0.07, 0.07, bevel=0.0)
    C.sphere(B, "sw4", (bx, by, 2.25), (0.55, 0.55, 0.58), seg=10, rings=6)
    for k in range(5):
        a = k * 1.3
        C.sphere(B, "sw4", (bx + math.cos(a) * 0.3, by + math.sin(a) * 0.3, 2.25 + (k % 3 - 1) * 0.22), (0.3, 0.3, 0.3), seg=7, rings=4, smooth=False)


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "tile", s, -XR, XR, ROOF_HW, ZE, PITCH, TT, 2.4, under="wood", du=1.3, dv=1.7)
    n = int(2 * XR / 0.3)
    for i in range(n):
        xa, xb = -XR + 2 * XR * i / n, -XR + 2 * XR * (i + 1) / n
        r = 0.125 if i % 2 else 0.12
        C.frustum(B, "sw2", (xa, 0, ZR + 0.04), (xb + 0.01, 0, ZR + 0.04), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for sy in (-1, 1):
        for x in np.linspace(-HW + 0.3, HW - 0.3, 5):
            B.box("wood", (x, sy * (ROOF_HW - 0.2), ZE + 0.02), (0.08, 0.45, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)


def chimney(B):
    """A plain stone stack up the middle of the back gable and above the ridge, with three small clay pots."""
    global SMOKE
    cx = (CH_X0 + CH_X1) / 2
    B.box("ashlar", (cx, 0, CH_TOP / 2), (CH_X1 - CH_X0, 0.92, CH_TOP), bevel=0.025, edges="vtop", ref=(1.0, 1.0), jitter=0.006)
    B.box("dress", (cx, 0, 0.9), (CH_X1 - CH_X0 + 0.1, 1.02, 0.1), bevel=0.015, ref=0.6)                  # a string where the stack leaves the wall
    B.box("dress", (cx, 0, CH_TOP + 0.05), (CH_X1 - CH_X0 + 0.14, 1.06, 0.12), bevel=0.02, ref=0.6)
    B.box("dress", (cx, 0, CH_TOP + 0.13), (CH_X1 - CH_X0 - 0.12, 0.8, 0.06), bevel=0.012, ref=0.5)
    for dy in (-0.27, 0.0, 0.27):
        C.frustum(B, "sw2", (cx, dy, CH_TOP + 0.15), (cx, dy, CH_TOP + 0.5), 0.11, 0.085, n=8, smooth=True)
        C.frustum(B, "sw2", (cx, dy, CH_TOP + 0.5), (cx, dy, CH_TOP + 0.54), 0.115, 0.115, n=8, caps=(True, False))
        C.frustum(B, "sw0", (cx, dy, CH_TOP + 0.535), (cx, dy, CH_TOP + 0.54), 0.065, 0.065, n=8)
    SMOKE = Vector((cx, 0.0, CH_TOP + 0.65))


def build():
    B = C.Builder()
    walls(B)
    door(B)
    pennant(B)
    props(B)
    roof(B)
    chimney(B)
    return B


DK = {k: C.ratio(PAL[k]) for k in ("stone", "tile", "timber")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["ashlar"] or kd == K["dress"]:
        damp = (1 - bh._sm(0.1, 1.0, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        if p.x > HW - 0.6 and abs(p.y) < 0.8 and p.z > ZA - 0.5:                                         # soot on the stack
            rgb = to_dark(rgb, DK["stone"], 0.7 * bh._sm(ZA - 0.5, CH_TOP, p.z))
        if kd == K["dress"] and p.x < -HW - 0.1 and p.z < SILL + 0.02 and n.z > 0.5:                     # the steps, worn pale in the middle
            rgb = to_dark(rgb, DK["stone"], 0.55 * min(1.0, abs(p.y) / 0.75) ** 2)
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.1 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["tile"], 0.3 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.25 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.5)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "embassy-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "ashlar": ashlar_cell,
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "dress": dress_cell,
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("EMBASSY_TRIANGLES", tris)
    print("EMBASSY_BYTES", os.path.getsize(out))
    print("EMBASSY_OUT", out)


if __name__ == "__main__":
    main()
