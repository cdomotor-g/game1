"""The Glassworks (building id "glassworks", model id "glassworks-stone"), built to its look sheet and spec:
docs/art/sheets/glassworks.png and glassworks.md.

    blender --background --python tools/blender/build_glassworks.py -- [--out PATH]

A one-storey workshop hall of grey dressed stone, 4.0 m across the gables and 5.4 m long, the ridge running front to back, under
rust-red clay tiles at 38 degrees. Joined to the back gable stands a tall tapering round brick glass cone, like a great bottle,
about twice the height of the hall, open at its narrow top (`smoke_point` there), with a small arched door at its foot glowing a
faint ochre on the back and a second small dark arched door on its right flank. From the front its upper part shows above the peak,
centred over the door. Front gable: a plank door, centred, on a stone step, one small shuttered window in the gable above it; a low
timber bin heaped with pale sand left of the door; a short stack of small wooden crates packed with straw right of it. Right side:
two shuttered windows, and between them a lean-to woodstore on posts, under its own little tiled roof, stacked with split logs whose
cut ends show growth rings. Back: the cone in the middle of the gable, the woodstore's end at the right edge.

Slips in the sheet, as the spec says: straw-packed crates (the front view draws bales); the woodstore's end kept on the back view;
the second small arched door on the cone's flank kept, as drawn.

The glow is a faint ochre painted into the atlas, not a light (sRGB 0.80, 0.55, 0.22, judged by eye against the sheet).

Modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [4.0, 5.4]. The cone stands behind it.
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

bh.rng.seed(971)
rng = bh.rng

L, D = 5.4, 4.0
HW, HD = L / 2, D / 2
ZH = 2.7
PITCH = 0.781                      # 38 degrees
EAVE, GABLE = 0.4, 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TT = 0.1
ZR = ZA + TT * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
DOOR_HALF, DOOR_H = 0.5, 2.0
STEP_H = 0.12
CONE_R0, CONE_R1, CONE_H = 1.85, 0.95, 8.2
CX = HW + 1.4                      # the cone's centre: its front rim bites into the back gable
CONE_WALL = 0.28
WOOD_D = 1.3                       # the woodstore's depth out from the right wall
WOOD_X0, WOOD_X1 = -1.3, 1.3
WINDOWS = []
SMOKE = None

TILES = {
    "stone": (0, 256, 256, 512),
    "tile": (256, 256, 512, 512),
    "brick": (0, 128, 256, 256),
    "wood": (256, 128, 512, 256),
    "ends": (0, 0, 128, 128),
    "bark": (128, 0, 256, 128),
}
PAL = C.palette("glassworks")
SWATCHES = [
    (0.030, 0.030, 0.034),    # 0 dark: panes, the cone's throat
    (0.14, 0.14, 0.16),       # 1 iron
    PAL["sand"]["base"],      # 2 pale sand
    PAL["straw"]["base"],     # 3 straw
    (0.80, 0.55, 0.22),       # 4 the furnace's glow: a faint ochre, judged by eye
    PAL["tile"]["base"],      # 5 clay: ridge cap
    PAL["sand"]["dark"],      # 6 damp sand
]


def stone_cell(h, w):
    """Grey dressed stone in even courses with thin joints."""
    base = np.array(PAL["stone"]["base"])
    a = C.swatch_cell("stone", h, w, base)
    a = 0.5 * a + 0.5 * base * C.structure(a, 0.8, 1.15)[..., None] ** 0.5
    r = np.random.default_rng(972)
    joint = np.array(PAL["stone"]["dark"]) * 0.85
    rows = 7
    rh = h // rows
    for ry in range(rows):
        y0 = ry * rh
        x = -int(r.integers(0, 40))
        while x < w:
            bw = int(r.integers(int(rh * 1.3), int(rh * 2.4)))
            if 0 <= x < w:
                a[y0:y0 + rh, x:x + 3] = joint
            a[y0:y0 + rh, max(0, x):min(w, x + bw)] *= 0.92 + 0.14 * r.random()
            x += bw
        a[y0:y0 + 3] = joint
    return np.clip(a, 0, 1)


def ends_cell(h, w):
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w * 0.52, h * 0.48
    dx, dy = (xx - cx) / w, (yy - cy) / h
    r = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    r = r * (1 + 0.06 * np.sin(ang * 3 + 1.0) + 0.04 * (bh.fbm(h, w, 4, 4, 2, 974) - 0.5) * 4)
    rings = 0.5 + 0.5 * np.sin(r * 2 * np.pi * 14 + 4.0 * (bh.fbm(h, w, 5, 5, 2, 975) - 0.5))
    heart, sap = np.array(PAL["logs"]["base"]) * 1.15, np.array(PAL["logs"]["light"]) * 1.25
    base = heart + (sap - heart) * np.clip(r * 2.0, 0, 1)[..., None]
    col = base * (0.62 + 0.5 * rings)[..., None]
    for a0, ln in ((0.7, 0.38), (2.6, 0.3), (4.3, 0.42)):
        d_ang = np.abs(((ang - a0 + np.pi) % (2 * np.pi)) - np.pi)
        crack = np.exp(-(d_ang * r * w / 3.5) ** 2) * (r < ln) * (r > 0.03)
        col = col * (1 - 0.4 * crack)[..., None]
    bark = np.clip((r - 0.44) * 14, 0, 1)
    col = col * (1 - 0.7 * bark)[..., None] + np.array(PAL["logs"]["dark"]) * 0.6 * (0.7 * bark)[..., None]
    return np.clip(col, 0, 1)


def bark_cell(h, w):
    dark, base = np.array(PAL["logs"]["dark"]), np.array(PAL["logs"]["base"])
    t = bh.fbm(h, w, 3, 24, 4, 976)
    furrow = np.clip(0.5 + 0.9 * (t - 0.5), 0, 1)
    return np.clip((dark * 0.8 + (base - dark) * 0.5 * furrow[..., None]) * (0.75 + 0.5 * furrow)[..., None], 0, 1)


def log(B, p0, p1, r):
    """A split log lying between p0 and p1: bark along its length, growth rings on both cut ends."""
    faces = C.frustum(B, "bark", p0, p1, r, r, n=8, ref=(1.0, 0.5))
    u0, v0, u1, v1 = bh.tile_uv_rect("ends")
    for f in faces[-2:]:
        f.normal_update()
        f[B.kind] = bh.KIND["ends"]
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        a, b = [i for i in range(3) if i != ax]
        ca = sum(l.vert.co[a] for l in f.loops) / len(f.loops)
        cb = sum(l.vert.co[b] for l in f.loops) / len(f.loops)
        ox, oy = rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06)
        for l in f.loops:
            u = 0.5 + ox + (l.vert.co[a] - ca) / (2.4 * r)
            v = 0.5 + oy + (l.vert.co[b] - cb) / (2.4 * r)
            l[B.uv].uv = (u0 + max(0.0, min(1.0, u)) * (u1 - u0), v0 + max(0.0, min(1.0, v)) * (v1 - v0))


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def put(B, ax, s, u, tile, n, a, th, hh, zz, du=0.0, **kw):
    if ax == "y":
        return B.box(tile, (u + du, s * (HD + n), zz), (a, th, hh), **kw)
    return B.box(tile, (s * (HW + n), u + du, zz), (th, a, hh), **kw)


def shuttered(B, ax, s, u, zc, w=0.55, h=0.8):
    """A shuttered window, the two leaves closed: stone sill and head, timber frame, leaves of boards with iron straps."""
    WINDOWS.append((ax, u, s, zc))
    put(B, ax, s, u, "stone", 0.05, w + 0.32, 0.12, 0.1, zc - h / 2 - 0.06, bevel=0.01, ref=0.5)
    put(B, ax, s, u, "stone", 0.05, w + 0.3, 0.12, 0.12, zc + h / 2 + 0.07, bevel=0.01, ref=0.5)
    for sd in (-1, 1):
        put(B, ax, s, u, "wood", 0.04, 0.08, 0.08, h + 0.1, zc, du=sd * (w / 2 + 0.04), bevel=0.008, ref=0.4)
        for k in range(2):
            put(B, ax, s, u, "wood", 0.075, w / 4 - 0.006, 0.04, h, zc, du=sd * (w / 8 + k * w / 4), bevel=0.005, ref=0.3)
        for z in (zc - h * 0.3, zc + h * 0.3):
            put(B, ax, s, u, "sw1", 0.105, w / 2 - 0.04, 0.02, 0.05, z, du=sd * (w / 4))
    put(B, ax, s, u, "sw0", 0.02, 0.012, 0.03, h, zc)


# ------------------------------------------------------------------ the hall
def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "stone", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0.0, ZH, (0, sy, 0), ref=2.4, du=1.3, dv=1.35)
    for sx in (-1, 1):
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0.0, ZH + 0.001, (sx, 0, 0), ref=2.4, du=1.3, dv=1.35)
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=2.4, du=HD / 2, top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("stone", (sx * (HW + 0.02), sy * (HD + 0.02), ZH / 2), (0.2, 0.2, ZH), bevel=0.012, edges="vtop", ref=(0.6, 0.6))
    for u in (-1.9, 1.9):                                                                  # two shuttered windows on each long side
        for sy in (-1, 1):
            shuttered(B, "y", sy, u, 1.5)
    shuttered(B, "x", -1, 0.0, 3.2, w=0.5, h=0.65)                                         # the small one in the front gable


def door(B):
    x, zb = -HW, STEP_H
    for sy in (-1, 1):
        B.box("wood", (x - 0.06, sy * (DOOR_HALF + 0.09), zb + DOOR_H / 2 + 0.05), (0.12, 0.16, DOOR_H + 0.1), bevel=0.01, orient="long", ref=0.7)
    B.box("wood", (x - 0.07, 0, zb + DOOR_H + 0.1), (0.14, 2 * DOOR_HALF + 0.4, 0.16), bevel=0.01, orient="long", ref=0.7)
    for k in range(4):
        B.box("wood", (x - 0.03, (k - 1.5) * DOOR_HALF / 2, zb + DOOR_H / 2), (0.07, DOOR_HALF / 2 - 0.012, DOOR_H), bevel=0.006, orient="long", ref=0.8)
    for z in (zb + 0.4, zb + DOOR_H - 0.4):
        B.box("sw1", (x - 0.075, -0.02, z), (0.02, 2 * DOOR_HALF - 0.1, 0.07))
    B.box("sw1", (x - 0.085, 0.3, zb + 1.0), (0.03, 0.04, 0.12))
    for xa, xb, h in ((x - 0.35, x, STEP_H * 2), (x - 0.7, x - 0.35, STEP_H)):
        B.box("stone", ((xa + xb) / 2, 0, h / 2), (xb - xa, 1.3, h), bevel=0.015, edges="vtop", ref=(1.0, 1.0), jitter=0.004)


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "tile", s, -XR, XR, ROOF_HW, ZE, PITCH, TT, 2.4, under="wood", du=1.3, dv=1.7)
    n = int(2 * XR / 0.3)
    for i in range(n):
        xa, xb = -XR + 2 * XR * i / n, -XR + 2 * XR * (i + 1) / n
        r = 0.125 if i % 2 else 0.12
        C.frustum(B, "sw5", (xa, 0, ZR + 0.04), (xb + 0.01, 0, ZR + 0.04), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):
        x = sx * (XR + 0.02)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.06), ZE - 0.1 - 0.06 * PITCH), (x, 0.0, ZR + 0.05), 0.06, 0.2, bevel=0.01)
    for sy in (-1, 1):
        for x in np.linspace(-HW + 0.3, HW - 0.3, 6):
            B.box("wood", (x, sy * (ROOF_HW - 0.2), ZE + 0.02), (0.08, 0.45, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)


# ------------------------------------------------------------------ the cone
def cone(B):
    """A tall tapering round brick cone like a great bottle, joined to the back gable, open at its narrow top; a small arched door at
    its foot on the back (glowing faint ochre) and a second on its right flank."""
    global SMOKE
    n = 24
    rings = 17
    zs = [CONE_H * k / rings for k in range(rings + 1)]

    def rad(z):
        t = z / CONE_H
        return CONE_R0 + (CONE_R1 - CONE_R0) * (t ** 0.85)
    for k in range(rings):
        C.frustum(B, "brick", (CX, 0, zs[k]), (CX, 0, zs[k + 1]), rad(zs[k]), rad(zs[k + 1]), n=n, caps=(False, False), ref=(1.0, 1.0), rot=0.13)
    # a plinth ring at the foot, a corbelled lip at the top
    C.frustum(B, "stone", (CX, 0, 0), (CX, 0, 0.3), CONE_R0 + 0.12, CONE_R0 + 0.04, n=n, caps=(False, True), ref=(1.0, 0.4), rot=0.13)
    for k in range(3):
        z = CONE_H + k * 0.1
        C.frustum(B, "brick", (CX, 0, z - 0.1), (CX, 0, z + 0.0), rad(CONE_H) + 0.04 + 0.05 * k, rad(CONE_H) + 0.09 + 0.05 * k, n=n, caps=(False, k == 2), ref=(1.0, 0.3), rot=0.13)
    rtop = rad(CONE_H) + 0.09 + 0.1
    C.frustum(B, "sw0", (CX, 0, CONE_H + 0.18), (CX, 0, CONE_H + 0.19), rtop - 0.22, rtop - 0.22, n=n, caps=(True, True))      # the open throat
    SMOKE = Vector((CX, 0.0, CONE_H + 0.35))
    # the arched door at the foot on the back (+x), glowing faint ochre, and a second small dark one on the right flank (-y)
    for ang, glow in ((0.0, True), (-math.pi / 2, False)):
        r = CONE_R0 + 0.02
        ca, sa = math.cos(ang), math.sin(ang)

        def P(u, z):
            return Vector((CX + ca * r - sa * u, sa * r + ca * u, z))
        pts = [(-0.34, 0.08), (0.34, 0.08)] + [(0.34 * math.cos(math.pi * k / 8), 0.78 + 0.34 * math.sin(math.pi * k / 8)) for k in range(0, 9)]
        f = B.quad([B.bm.verts.new(P(u, z) + Vector((ca, sa, 0)) * 0.03) for u, z in pts], (ca, sa, 0))
        B.assign([f], "sw4" if glow else "sw0")
        if glow:                                                                                                          # the furnace's mouth, a dark bar across the glow
            for dz in (0.3, 0.56):
                B.box("sw0", tuple(P(0, dz + 0.1) + Vector((ca, sa, 0)) * 0.045), (0.02, 0.5, 0.03), rotm=Matrix.Rotation(ang, 3, "Z"))
        for k in range(9):
            a = math.pi * (k + 0.5) / 9
            rc = 0.34 + 0.09
            c = P(rc * math.cos(a), 0.78 + rc * math.sin(a)) + Vector((ca, sa, 0)) * 0.05
            B.box("brick", tuple(c), (0.1, 0.19, 0.17), rotm=Matrix.Rotation(ang, 3, "Z") @ Matrix.Rotation(a - math.pi / 2, 3, "X"), bevel=0.006, ref=0.4)
        for sd in (-1, 1):
            c = P(sd * 0.43, 0.4) + Vector((ca, sa, 0)) * 0.05
            B.box("brick", tuple(c), (0.1, 0.16, 0.8), rotm=Matrix.Rotation(ang, 3, "Z"), bevel=0.006, ref=0.4)
        c = P(0, 0.05) + Vector((ca, sa, 0)) * 0.2
        B.box("stone", tuple(c), (0.5, 1.0, 0.1), rotm=Matrix.Rotation(ang, 3, "Z"), bevel=0.012, edges="vtop", ref=(1.0, 1.0))      # a stone sill


# ------------------------------------------------------------------ the woodstore, the bin, the crates
def woodstore(B):
    """A lean-to woodstore between the windows of the right wall, on posts under its own little tiled roof, stacked with split logs."""
    x0, x1 = WOOD_X0, WOOD_X1
    hi, lo = 2.05, 1.7
    for xx in (x0, x1):
        B.box("wood", (xx, -(HD + WOOD_D), lo / 2), (0.14, 0.14, lo), bevel=0.01, orient="long", ends=True, ref=0.5)
        B.beam((xx, -(HD + WOOD_D), lo - 0.4), (xx, -(HD + WOOD_D - 0.5), lo - 0.06), 0.06, 0.08, bevel=0.005)
        B.box("wood", (xx, -(HD + 0.05), 0.05), (0.14, 0.1, 0.1), ref=0.3)
    ang = math.atan2(hi - lo, WOOD_D + 0.2)
    ln = math.hypot(WOOD_D + 0.2, hi - lo) + 0.1
    B.box("tile", ((x0 + x1) / 2, -(HD + (WOOD_D + 0.2) / 2 - 0.1), (hi + lo) / 2 + 0.06), (x1 - x0 + 0.5, ln, 0.07), rotm=Matrix.Rotation(ang, 3, "X"), ref=2.4)
    B.box("wood", ((x0 + x1) / 2, -(HD + WOOD_D + 0.05), lo - 0.06), (x1 - x0 + 0.4, 0.1, 0.12), bevel=0.01, orient="long", ends=True, ref=0.7)
    B.box("wood", ((x0 + x1) / 2, -(HD + 0.06), hi - 0.12), (x1 - x0, 0.1, 0.14), bevel=0.01, orient="long", ends=True, ref=0.7)
    B.box("wood", ((x0 + x1) / 2, -(HD + 0.04), 0.05), (x1 - x0 + 0.1, 0.1, 0.1), ref=0.3)
    # split logs, ends facing out (-y): nine across, five high, each a little different
    r = 0.13
    for row in range(5):
        for col in range(9):
            x = x0 + 0.2 + col * (x1 - x0 - 0.4) / 8 + (r if row % 2 else 0)
            if x > x1 - 0.1:
                continue
            z = 0.2 + row * 0.27
            y0 = -(HD + 0.1)
            y1 = -(HD + WOOD_D - 0.12) - rng.uniform(0.0, 0.1)
            log(B, (x, y0, z), (x, y1, z), r * rng.uniform(0.92, 1.05))


def props(B):
    # a low timber bin heaped with pale sand, left of the door (modelled +y)
    bx, by = -HW - 0.8, 1.55
    for sx in (-1, 1):
        B.box("wood", (bx + sx * 0.55, by, 0.25), (0.08, 1.2, 0.5), bevel=0.008, orient="long", ref=0.6)
    for sy in (-1, 1):
        B.box("wood", (bx, by + sy * 0.55, 0.25), (1.2, 0.08, 0.5), bevel=0.008, orient="long", ref=0.6)
    for k in range(4):
        B.box("wood", (bx + (k - 1.5) * 0.3, by, 0.04), (0.28, 1.1, 0.04))
    C.sphere(B, "sw2", (bx, by, 0.46), (0.55, 0.55, 0.26), seg=10, rings=5)
    # a short stack of small wooden crates packed with straw, right of the door (modelled -y): three below, one on top
    kx, ky = -HW - 0.7, -1.55
    for i, (dx, dy, dz) in enumerate(((0.0, -0.3, 0.0), (0.0, 0.3, 0.0), (0.45, 0.0, 0.0), (0.22, 0.0, 0.5))):
        c = Vector((kx + dx, ky + dy + rng.uniform(-0.03, 0.03), 0.25 + dz))
        for sx in (-1, 1):
            for sy in (-1, 1):
                B.box("wood", (c.x + sx * 0.22, c.y + sy * 0.22, c.z), (0.07, 0.07, 0.5), ref=0.3)
        for z in (-0.18, 0.0, 0.18):
            for sx in (-1, 1):
                B.box("wood", (c.x + sx * 0.24, c.y, c.z + z), (0.03, 0.5, 0.1), ref=0.3)
            for sy in (-1, 1):
                B.box("wood", (c.x, c.y + sy * 0.24, c.z + z), (0.5, 0.03, 0.1), ref=0.3)
        B.box("sw3", (c.x, c.y, c.z + 0.22), (0.44, 0.44, 0.06), jitter=0.015)
        for t in range(7):
            B.box("sw3", (c.x + rng.uniform(-0.2, 0.2), c.y + rng.uniform(-0.2, 0.2), c.z + 0.3), (0.02, 0.02, rng.uniform(0.1, 0.2)),
                  rotm=Matrix.Rotation(rng.uniform(-0.6, 0.6), 3, "X"))


def build():
    B = C.Builder()
    walls(B)
    door(B)
    roof(B)
    cone(B)
    woodstore(B)
    props(B)
    return B


DK = {k: C.ratio(PAL[k]) for k in ("stone", "tile", "brick", "timber", "logs")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["stone"]:
        damp = (1 - bh._sm(0.1, 0.9, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
    elif kd == K["brick"]:
        damp = (1 - bh._sm(0.0, 0.8, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        soot = bh._sm(CONE_H - 2.6, CONE_H + 0.2, p.z)                                                   # soot round the mouth and down the flanks
        streak = 0.5 + 0.5 * bh.vnoise3(Vector((p.x * 3, p.y * 3, 0)), 0.5)
        rgb = to_dark(rgb, DK["brick"], 0.5 * damp + 0.75 * soot * streak + 0.2 * bh.vnoise3(p, 0.3))
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.1 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["tile"], 0.3 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.5)
    elif kd == K["bark"] or kd == K["ends"]:
        rgb = to_dark(rgb, DK["logs"], 0.25 * bh.vnoise3(p, 0.3))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "glassworks-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "stone": stone_cell,
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "brick": lambda h, w: C.tex_brick(h, w, PAL["brick"], course=16, brick=48, seed=973),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "ends": ends_cell,
        "bark": bark_cell,
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("GLASSWORKS_TRIANGLES", tris)
    print("GLASSWORKS_BYTES", os.path.getsize(out))
    print("GLASSWORKS_OUT", out)


if __name__ == "__main__":
    main()
