"""The Mill (building id "mill", model id "mill-stone"), built to its look sheet and spec: docs/art/sheets/mill.png and mill.md.

    blender --background --python tools/blender/build_mill.py -- [--out PATH]

A two-storey water mill with thick grey stone walls, 3.5 m across the gables and 4.4 m long, under muted red clay tile at 38
degrees with deep eaves, the ridge running front to back. NO chimney. On the front gable a wide plank door, centred, on a stone
step; above it a small loading door in the upper storey and a timber hoist beam under the peak, reaching well out past the gable,
with a rope, pulley and hook. Two grain sacks by the door and a spare millstone standing against the wall to the left.
Right side: a wooden water wheel as tall as the eaves, spoked and paddled, on a stout axle at the middle of the wall, its lower
third in a narrow stone-lined channel the length of the wall (it stops at the corners); a small square window on each storey
between the wheel and the front corner. Back gable: plain stone, one small window high in the gable.

Slips in the sheet, fixed as the spec says: the side view was mirrored in the committed sheet (the wheel is on the right wall),
the channel stops at the corners, and the hoist beam reaches well out, under the peak (the card draws it off to the left).

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable
is the front (glTF +z); the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [3.5, 4.4].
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

bh.rng.seed(181)
rng = bh.rng

W, D = 4.4, 3.5
HW, HD = W / 2, D / 2
ZH = 4.6                              # eaves, two storeys
PITCH = 0.781                         # 38 degrees
EAVE = 0.6
GABLE = 0.4
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TILE_T = 0.1
TILE_V = TILE_T * math.sqrt(1 + PITCH ** 2)
ZR = ZA + TILE_V
XR = HW + GABLE
Z_PEAK = ZH + HD * PITCH

DOOR_W, DOOR_H = 1.3, 2.2
LOAD_W, LOAD_Z0, LOAD_Z1 = 0.9, 3.0, 4.2
WHEEL_X, WHEEL_Z, WHEEL_R = 0.3, 2.5, 2.1
WHEEL_Y = -(HD + 0.78)                # the wheel's mid-plane, in the channel
CH_IN0, CH_IN1 = HD + 0.34, HD + 1.22  # the channel's inner floor: from the wall's side to its far side
CH_TOP = 0.7
WATER_Z = 0.6

TILES = {
    "stone": (0, 256, 256, 512),
    "tile": (256, 256, 512, 512),
    "wood": (256, 128, 512, 256),
}
PAL = C.palette("mill")
SWATCHES = [
    (0.035, 0.028, 0.025),    # 0 dark: window glass, the dark inside of the loading door
    (0.15, 0.15, 0.17),       # 1 iron: hook, hinges, straps
    PAL["water"]["base"],     # 2 the channel's water
    PAL["water"]["light"],    # 3 where the wheel churns it
    (0.42, 0.30, 0.14),       # 4 grain sacks (no palette entry: judged by eye from the sheet)
    (0.55, 0.42, 0.22),       # 5 grain sacks, lighter
    (0.45, 0.45, 0.43),       # 6 the millstone's grey
]
SMOKE = None


# ------------------------------------------------------------------ walls
def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "stone", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0, ZH, (0, sy, 0), ref=2.4, du=1.2, dv=1.2)
    for sx in (-1, 1):
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0, ZH + 0.001, (sx, 0, 0), ref=2.4, du=1.0, dv=1.2)
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=2.4, du=HD / 2,
                     top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    # squared quoins at the corners; a timber plate course at the eaves
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i in range(int(ZH / 0.5)):
                a, b = (0.55, 0.36) if i % 2 == 0 else (0.36, 0.55)
                B.box("stone", (sx * (HW - a / 2 + 0.03), sy * (HD - b / 2 + 0.03), 0.25 + i * 0.5), (a, b, 0.46), ref=(1.0, 1.0), jitter=0.006)
    # a floor-line band of timber at the first-floor level on the gable and long walls
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD + 0.02), ZH - 0.07), (W + 0.2, 0.1, 0.14), bevel=0.01, orient="long", ends=True)


def sack(B, x, y, lean, tile):
    C.frustum(B, tile, (x, y, 0.0), (x, y, 0.62), 0.27, 0.22, n=10, ref=(0.5, 0.5), smooth=True)
    C.frustum(B, tile, (x, y, 0.62), (x, y, 0.72), 0.22, 0.1, n=10, ref=(0.5, 0.3), smooth=True)


def front(B):
    """The front gable: wide plank door on a stone step, the loading door above, the hoist beam, sacks and the spare stone."""
    x = -HW - 0.02
    # the door: planks in a timber frame, proud of the wall
    B.box("sw0", (-HW - 0.005, 0, DOOR_H / 2 + 0.1), (0.04, DOOR_W, DOOR_H))
    n = 6
    for i in range(n):
        y = -DOOR_W / 2 + (i + 0.5) * DOOR_W / n
        B.box("wood", (x - 0.02, y, 0.1 + DOOR_H / 2 - 0.02), (0.07, DOOR_W / n - 0.012, DOOR_H - 0.06), bevel=0.006, orient="long", ref=1.0)
    for z in (0.45, DOOR_H - 0.4):
        B.box("sw1", (x - 0.07, 0, 0.1 + z), (0.03, DOOR_W - 0.1, 0.09))
    B.box("sw1", (x - 0.075, DOOR_W / 2 - 0.2, 0.1 + 1.0), (0.03, 0.05, 0.16))
    for sy in (-1, 1):
        B.box("wood", (x - 0.03, sy * (DOOR_W / 2 + 0.09), 0.1 + DOOR_H / 2 + 0.06), (0.13, 0.18, DOOR_H + 0.1), bevel=0.012, orient="long", ends=True)
    B.box("wood", (x - 0.03, 0, 0.1 + DOOR_H + 0.08), (0.14, DOOR_W + 0.5, 0.18), bevel=0.012, orient="long", ends=True)
    B.box("stone", (-HW - 0.45, 0, 0.07), (0.9, DOOR_W + 0.7, 0.14), bevel=0.025, edges="vtop", ref=0.8, jitter=0.004)    # the step
    B.box("stone", (-HW - 0.95, 0, 0.035), (0.35, DOOR_W + 0.4, 0.07), bevel=0.02, edges="vtop", ref=0.6, jitter=0.004)
    # the loading door in the upper storey: a pair of leaves, shut, in a timber frame with a sill
    zc = (LOAD_Z0 + LOAD_Z1) / 2
    h = LOAD_Z1 - LOAD_Z0
    B.box("sw0", (-HW - 0.005, 0, zc), (0.04, LOAD_W, h))
    for i in range(2):
        B.box("wood", (x - 0.02, (i - 0.5) * LOAD_W / 2, zc), (0.06, LOAD_W / 2 - 0.015, h - 0.04), bevel=0.006, orient="long", ref=1.0)
    for sy in (-1, 1):
        B.box("wood", (x - 0.03, sy * (LOAD_W / 2 + 0.08), zc), (0.12, 0.15, h + 0.2), bevel=0.012, orient="long", ends=True)
    B.box("wood", (x - 0.03, 0, LOAD_Z1 + 0.09), (0.13, LOAD_W + 0.4, 0.15), bevel=0.012, orient="long", ends=True)
    B.box("wood", (x - 0.07, 0, LOAD_Z0 - 0.08), (0.2, LOAD_W + 0.4, 0.1), bevel=0.012, orient="long", ends=True)
    # the hoist beam: from inside the gable out past the bargeboards, under the peak, a brace under it, rope, pulley and hook
    zb = 5.25
    xo = -HW - 1.35
    B.box("wood", ((xo + (-HW + 0.3)) / 2, 0, zb), ((-HW + 0.3) - xo, 0.16, 0.2), bevel=0.012, orient="long", ends=True)
    B.beam((-HW - 0.02, 0, zb - 0.75), (xo + 0.55, 0, zb - 0.1), 0.12, 0.12, bevel=0.01)
    B.box("wood", (-HW - 0.04, 0, zb - 0.4), (0.14, 0.18, 0.3), bevel=0.01, ref=0.5)
    px = xo + 0.14
    C.frustum(B, "wood", (px, -0.09, zb - 0.22), (px, 0.09, zb - 0.22), 0.09, 0.09, n=10, ref=0.4)
    B.box("sw1", (px, 0, zb - 0.1), (0.03, 0.2, 0.06))
    B.box("wood", (px, 0, zb - 0.9), (0.03, 0.03, 1.3), ref=0.3)                                          # the rope
    B.box("sw1", (px, 0, zb - 1.6), (0.04, 0.04, 0.14))                                                   # the hook's shank
    B.box("sw1", (px, 0.05, zb - 1.7), (0.04, 0.14, 0.04))
    B.box("sw1", (px, 0.1, zb - 1.63), (0.04, 0.04, 0.12))
    # two grain sacks against the wall to the right of the step, a spare millstone leaning flat against the wall to the left
    sack(B, -HW - 0.32, -1.2, 0, "sw4")
    sack(B, -HW - 0.42, -1.65, 0, "sw5")
    my = 1.3
    C.frustum(B, "sw6", (-HW - 0.04, my, 0.66), (-HW - 0.3, my, 0.58), 0.62, 0.62, n=20, ref=(0.5, 0.5))
    C.frustum(B, "sw0", (-HW - 0.3, my, 0.58), (-HW - 0.305, my, 0.58), 0.09, 0.09, n=10)


# ------------------------------------------------------------------ the windows
def window(B, face, u, zc, w=0.5, h=0.62):
    """A small square window in a stone surround with a timber sill, dark glass and a cross."""
    def at(uu, vv, n):
        return {"R": (uu, -(HD + n), vv), "B": (HW + n, uu, vv)}[face]

    def size(a, t, c):
        return (a, t, c) if face == "R" else (t, a, c)
    B.box("stone", at(u, zc, 0.03), size(w + 0.28, 0.07, h + 0.28), bevel=0.01, ref=0.7)
    B.box("sw0", at(u, zc, 0.075), size(w, 0.03, h))
    B.box("wood", at(u, zc, 0.1), size(w, 0.03, 0.035))
    B.box("wood", at(u, zc, 0.1), size(0.035, 0.03, h))
    B.box("stone", at(u, zc - h / 2 - 0.12, 0.09), size(w + 0.36, 0.14, 0.08), bevel=0.01, ref=0.5)


def windows(B):
    window(B, "R", -1.7, 1.45)
    window(B, "R", -1.7, 3.55)
    window(B, "B", 0.0, 4.75, w=0.45, h=0.5)


# ------------------------------------------------------------------ the wheel and its channel
def wheel(B):
    cx, cz, R = WHEEL_X, WHEEL_Z, WHEEL_R
    y = WHEEL_Y
    # the stout axle through the wall, a hub and two sets of spokes
    C.frustum(B, "wood", (cx, -HD + 0.3, cz), (cx, y - 0.5, cz), 0.13, 0.13, n=10, ref=(0.5, 0.5))
    C.frustum(B, "wood", (cx, y - 0.32, cz), (cx, y + 0.32, cz), 0.26, 0.26, n=12, ref=(0.5, 0.5))
    nsp = 8
    for yy in (y - 0.27, y + 0.27):
        for k in range(nsp):
            a = 2 * math.pi * k / nsp + 0.2
            rm = (R - 0.1 + 0.2) / 2
            B.box("wood", (cx + math.sin(a) * rm, yy, cz + math.cos(a) * rm), (R - 0.2, 0.08, 0.1),
                  rotm=Matrix.Rotation(a - math.pi / 2, 3, "Y"), bevel=0.01, orient="long", ref=0.8)
    # two rims of curved felloes, and a ring of paddles between them
    nseg = 20
    for yy in (y - 0.34, y + 0.34):
        for k in range(nseg):
            a = 2 * math.pi * (k + 0.5) / nseg
            B.box("wood", (cx + math.sin(a) * (R - 0.08), yy, cz + math.cos(a) * (R - 0.08)), (2 * math.pi * R / nseg + 0.04, 0.1, 0.18),
                  rotm=Matrix.Rotation(a, 3, "Y"), bevel=0.01, orient="long", ref=0.8)
    npad = 20
    for k in range(npad):
        a = 2 * math.pi * k / npad
        B.box("wood", (cx + math.sin(a) * (R - 0.02), y, cz + math.cos(a) * (R - 0.02)), (0.26, 0.76, 0.05),
              rotm=Matrix.Rotation(a + 0.3, 3, "Y"), bevel=0.008, ref=0.7)


def channel(B):
    """A narrow stone-lined channel the length of the right wall, stopping at the corners, its water lower than the coping, with the
    wheel's lower third in it and a stone pier at the back end."""
    x0, x1 = -HW, HW
    # floor 5 cm up, two walls, and the end walls
    B.box("stone", (0, -(CH_IN0 + CH_IN1) / 2, 0.06), (W, CH_IN1 - CH_IN0 + 0.1, 0.12), ref=(1.2, 0.4))
    for yo in (CH_IN0 - 0.14, CH_IN1 + 0.14):
        B.box("stone", (0, -yo, CH_TOP / 2), (W, 0.28, CH_TOP), bevel=0.02, edges="vtop", ref=(1.4, 0.7), jitter=0.005)
    for xx in (x0 + 0.14, x1 - 0.14):
        B.box("stone", (xx, -(CH_IN0 + CH_IN1) / 2, CH_TOP / 2), (0.28, CH_IN1 - CH_IN0, CH_TOP), bevel=0.02, edges="vtop", ref=(0.8, 0.7))
    # the water: a flat dark wash, lighter under the wheel
    yc = -(CH_IN0 + CH_IN1) / 2
    ww = CH_IN1 - CH_IN0 - 0.04
    B.box("sw2", (0, yc, WATER_Z - 0.02), (W - 0.55, ww, 0.04))
    B.box("sw3", (WHEEL_X, yc, WATER_Z - 0.015), (1.0, ww, 0.045))
    # a stone pier at the back end, carrying the wheel's axle outboard
    B.box("stone", (WHEEL_X, -(CH_IN1 + 0.42), 0.75), (0.5, 0.46, 1.5), bevel=0.02, edges="vtop", ref=(0.8, 0.8), jitter=0.005)
    B.box("wood", (WHEEL_X, -(CH_IN1 + 0.42), 1.6), (0.3, 0.3, 0.1), bevel=0.01)


# ------------------------------------------------------------------ roof: clay tile, deep eaves, bargeboards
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
        for x in np.linspace(-HW + 0.3, HW - 0.3, 6):
            B.box("wood", (x, sy * (ROOF_HW - 0.2), ZE + 0.02), (0.08, 0.45, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)


def build():
    B = C.Builder()
    walls(B)
    front(B)
    windows(B)
    wheel(B)
    channel(B)
    roof(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("stone", "tile", "timber")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["stone"]:
        damp = (1 - bh._sm(0.0, 1.2, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        if p.y < -HD - 0.3 and p.z < 1.1:                                   # wet dark stone along the channel's inner edge
            rgb = to_dark(rgb, DK["stone"], 0.45)
        flour = max(0.0, 1.0 - math.hypot(p.x + HW + 0.2, p.y) / 1.6) * (1 - bh._sm(0.0, 3.4, p.z) * 0.7) if p.x < -HW + 0.4 else 0.0
        if flour > 0:                                                       # flour dust pale round the door and the loading door
            rgb = tuple(min(1.0, c + (0.82 - c) * 0.4 * flour) for c in rgb)
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.4) * (1 - bh._sm(0.1, 1.2, p.z))
        rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.03 * m), rgb[2] * (1 - 0.4 * m))
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:                                         # the north (modelled +y) slope: moss
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.14 * m), rgb[2] * (1 - 0.3 * m))
        rgb = to_dark(rgb, DK["tile"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if p.y < -HD - 0.2 and p.z < 1.2:                                   # the wheel's wet lower third
            rgb = to_dark(rgb, DK["timber"], 0.55)
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "mill-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn)
    print("MILL_TRIANGLES", tris)
    print("MILL_BYTES", os.path.getsize(out))
    print("MILL_OUT", out)


if __name__ == "__main__":
    main()
