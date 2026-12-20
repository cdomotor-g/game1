"""The Smelter (building id "smelter", model id "smelter-stone"), built to its look sheet and spec:
docs/art/sheets/smelter.png and smelter.md.

    blender --background --python tools/blender/build_smelter.py -- [--out PATH]

A one-storey casting house of rough grey stone, 4.0 m across the gables and 5.2 m long, the ridge running front to back, under dark
slate at 38 degrees. Against the back gable a square stone blast furnace: a stout tower that tapers as it rises to about one and a
half times the ridge height, open at the top inside a low crenellated rim (`smoke_point` there); from the front its top shows above
the peak, centred over the doors. At its foot a lower projecting block with its own small slate gable holds a big round-arched hearth
glowing a faint ochre; a small grey slag heap lies at its left foot. Front gable: a pair of plank doors, centred; a heap of rust-red
ore stones left of them; a stack of dark iron bars on two timber chocks right of them. Right side: two small shuttered windows; a
low open lean-to along the front half of the wall under a slate roof on posts, sheltering a heap of black charcoal; a big leather
bellows on a timber frame near the back end.

Slips in the sheet, as the spec says: the hearth block stands under the tower with its own gable (kept as drawn); the bellows is kept
on the right wall although the back view leaves it out.

The glow is a faint ochre painted into the atlas, not a light (sRGB 0.80, 0.50, 0.18, judged by eye). The slag heap is a mid grey
between the palette's stone and iron (sRGB 0.30, 0.30, 0.29, judged by eye).

Modelled with the ridge along X and the doors on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [4.0, 5.2]. The furnace stands behind it.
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

bh.rng.seed(981)
rng = bh.rng

L, D = 5.2, 4.0
HW, HD = L / 2, D / 2
ZH = 2.8
PITCH = 0.781                      # 38 degrees
EAVE, GABLE = 0.4, 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
ST = 0.07
ZR = ZA + ST * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
DOOR_HALF, DOOR_H = 0.55, 2.1
FX = HW + 1.4                      # the furnace tower's centre; it stands against the back gable
F_HS0, F_HS1, F_TOP = 1.4, 0.85, 6.6
HEARTH_X = FX + F_HS0 + 0.4        # the hearth block's centre, projecting from the tower's back face
LEAN_X0, LEAN_X1, LEAN_D = -HW + 0.15, 0.2, 1.2
LEAN_HI, LEAN_LO = 1.65, 1.2
SMOKE = None

TILES = {
    "stone": (0, 256, 256, 512),
    "slate": (256, 256, 512, 512),
    "wood": (0, 128, 256, 256),
    "leather": (256, 128, 512, 256),
    "ore": (0, 0, 128, 128),
    "coal": (128, 0, 256, 128),
}
PAL = C.palette("smelter")
SWATCHES = [
    (0.030, 0.030, 0.034),    # 0 dark: panes, the furnace's throat
    PAL["iron"]["base"],      # 1 iron: straps, the bars' dark steel
    (0.30, 0.30, 0.29),       # 2 slag: a mid grey between stone and iron (judged by eye)
    (0.80, 0.50, 0.18),       # 3 the hearth's glow: faint ochre (judged by eye)
    PAL["iron"]["dark"],      # 4 black iron
    PAL["leather"]["dark"],   # 5 leather seams
]


def stone_cell(h, w):
    """Rough grey stone in uneven courses."""
    base = np.array(PAL["stone"]["base"])
    a = C.swatch_cell("stone", h, w, base)
    a = np.clip(a * C.structure(C._cells(h, w, 120, 982, tone=(0.55, 0.3), edge=3.5), 0.7, 1.15)[..., None], 0, 1)
    r = np.random.default_rng(983)
    mortar = np.array(PAL["stone"]["dark"]) * 0.8
    y = 0
    while y < h:
        rh = int(r.integers(h // 12, h // 7))
        y1 = min(h, y + rh)
        x = -int(r.integers(0, 30))
        while x < w:
            bw = int(r.integers(int(rh * 1.0), int(rh * 2.6)))
            if 0 <= x < w:
                a[y:y1, x:x + 3] = mortar
            a[y:y1, max(0, x):min(w, x + bw)] *= 0.88 + 0.2 * r.random()
            x += bw
        a[y:y + 3] = mortar
        y = y1
    return np.clip(a, 0, 1)


def lumps_cell(h, w, pal, seed, hi=0.5):
    """A heap's texture: close-packed angular lumps of the palette's colours with dark gaps (ore stones, charcoal)."""
    r = np.random.default_rng(seed)
    dark, base, light = (np.array(pal[k]) for k in ("dark", "base", "light"))
    cells = C._cells(h, w, 40, seed, tone=(0.5, 0.5), edge=3.0)
    t = C.structure(cells, 0.5, 1.5)
    col = dark[None, None, :] + (base - dark)[None, None, :] * (0.4 + 0.9 * t)[..., None]
    col = col + (light - base)[None, None, :] * np.clip(t - 1.0, 0, 1)[..., None] * hi
    return np.clip(col * (0.85 + 0.3 * r.random((h, w)))[..., None], 0, 1)


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def put(B, ax, s, u, tile, n, a, th, hh, zz, du=0.0, **kw):
    if ax == "y":
        return B.box(tile, (u + du, s * (HD + n), zz), (a, th, hh), **kw)
    return B.box(tile, (s * (HW + n), u + du, zz), (th, a, hh), **kw)


def shuttered(B, s, u, zc=2.05, w=0.55, h=0.7):
    """A small shuttered window, leaves closed: stone sill and head, timber frame, boards with iron straps."""
    put(B, "y", s, u, "stone", 0.05, w + 0.32, 0.12, 0.1, zc - h / 2 - 0.06, bevel=0.01, ref=0.5)
    put(B, "y", s, u, "wood", 0.04, w + 0.3, 0.1, 0.1, zc + h / 2 + 0.07, bevel=0.01, ref=0.4)
    for sd in (-1, 1):
        put(B, "y", s, u, "wood", 0.04, 0.08, 0.08, h + 0.1, zc, du=sd * (w / 2 + 0.04), bevel=0.008, ref=0.4)
        for k in range(2):
            put(B, "y", s, u, "wood", 0.075, w / 4 - 0.006, 0.04, h, zc, du=sd * (w / 8 + k * w / 4), bevel=0.005, ref=0.3)
        for z in (zc - h * 0.3, zc + h * 0.3):
            put(B, "y", s, u, "sw1", 0.105, w / 2 - 0.04, 0.02, 0.05, z, du=sd * (w / 4))
    put(B, "y", s, u, "sw0", 0.02, 0.012, 0.03, h, zc)


# ------------------------------------------------------------------ the casting house
def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "stone", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0.0, ZH, (0, sy, 0), ref=2.4, du=1.3, dv=1.4)
    for sx in (-1, 1):
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0.0, ZH + 0.001, (sx, 0, 0), ref=2.4, du=1.3, dv=1.4)
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=2.4, du=HD / 2, top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("stone", (sx * (HW + 0.02), sy * (HD + 0.02), ZH / 2), (0.22, 0.22, ZH), bevel=0.014, edges="vtop", ref=(0.6, 0.6), jitter=0.005)
    for u in (-1.5, -0.2):                                                                    # two small shuttered windows on the right wall
        shuttered(B, -1, u)
    for u in (-1.5, -0.2):                                                                    # and on the left
        shuttered(B, 1, u)


def doors(B):
    x, zb = -HW, 0.12
    for sy in (-1, 1):
        B.box("wood", (x - 0.07, sy * (DOOR_HALF + 0.12), zb + DOOR_H / 2 + 0.1), (0.14, 0.2, DOOR_H + 0.2), bevel=0.012, orient="long", ref=0.8)
    B.box("wood", (x - 0.08, 0, zb + DOOR_H + 0.14), (0.16, 2 * DOOR_HALF + 0.5, 0.2), bevel=0.012, orient="long", ref=0.8)
    for sy in (-1, 1):
        for k in range(3):
            B.box("wood", (x - 0.03, sy * (0.05 + (k + 0.5) * (DOOR_HALF - 0.05) / 3), zb + DOOR_H / 2), (0.07, (DOOR_HALF - 0.05) / 3 - 0.01, DOOR_H),
                  bevel=0.006, orient="long", ref=0.8)
        B.box("sw1", (x - 0.09, sy * 0.16, zb + 1.05), (0.03, 0.03, 0.14))
    B.box("stone", (x - 0.2, 0, 0.06), (0.4, 2 * DOOR_HALF + 0.5, 0.12), bevel=0.012, edges="vtop", ref=(1.0, 1.0))


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, -XR, XR, ROOF_HW, ZE, PITCH, ST, 2.4, row=1.0 / 14, under="wood", du=1.3, dv=1.7)
    B.box("wood", (0, 0, ZR + 0.06), (2 * XR + 0.1, 0.14, 0.12), bevel=0.012, orient="long", ref=0.8)             # the ridge board
    for sx in (-1, 1):
        x = sx * (XR + 0.02)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.06), ZE - 0.1 - 0.06 * PITCH), (x, 0.0, ZR + 0.05), 0.06, 0.2, bevel=0.01)
    for sy in (-1, 1):
        for x in np.linspace(-HW + 0.3, HW - 0.3, 6):
            B.box("wood", (x, sy * (ROOF_HW - 0.2), ZE + 0.02), (0.08, 0.45, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)


# ------------------------------------------------------------------ the furnace
def furnace(B):
    """A square stone blast furnace against the back gable: a stout tapering tower open at the top inside a crenellated rim, and at
    its foot a lower projecting block with its own small slate gable and a big round-arched hearth glowing faint ochre."""
    global SMOKE
    segs = 8
    for k in range(segs):
        z0, z1 = F_TOP * k / segs, F_TOP * (k + 1) / segs
        h0 = F_HS0 + (F_HS1 - F_HS0) * (z0 / F_TOP)
        h1 = F_HS0 + (F_HS1 - F_HS0) * (z1 / F_TOP)
        C.frustum(B, "stone", (FX, 0, z0), (FX, 0, z1), h0 * math.sqrt(2), h1 * math.sqrt(2), n=4, rot=math.pi / 4, ref=(1.6, 1.0), caps=(False, False))
    # a corbelled cap (each step overhangs no more than it rises), then a crenellated rim round the open top
    for k in range(3):
        hs = F_HS1 + 0.07 + 0.07 * k
        B.box("stone", (FX, 0, F_TOP + 0.04 + 0.08 * k), (2 * hs, 2 * hs, 0.09), bevel=0.008, ref=(0.8, 0.3))
    top = F_TOP + 0.26
    rim = F_HS1 + 0.2
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            if sx == 0 and sy == 0:
                continue
            B.box("stone", (FX + sx * (rim - 0.14), sy * (rim - 0.14), top + 0.16), (0.28, 0.28, 0.3), bevel=0.01, ref=0.5, jitter=0.004)
    B.box("sw0", (FX, 0, top + 0.006), (2 * rim - 0.5, 2 * rim - 0.5, 0.01))                                       # the open throat
    SMOKE = Vector((FX, 0.0, top + 0.5))
    # the hearth block: low, projecting from the back face, a small gable roof of its own
    bw, bd, bh_ = 2.3, 1.1, 1.65
    bx = FX + F_HS0 + bd / 2 - 0.1
    for sy in (-1, 1):
        B.box("stone", (bx, sy * bw / 2, bh_ / 2), (bd, 0.12, bh_), bevel=0.012, edges="vtop", ref=(1.2, 1.0), jitter=0.005)
    xf = bx + bd / 2
    B.box("stone", (xf - 0.06, 0, bh_ / 2), (0.12, bw, bh_), bevel=0.012, edges="vtop", ref=(1.4, 1.0), jitter=0.005)
    # the round-arched hearth in its face, glowing faint ochre, a dark mouth below the glow, a stone sill
    R, sp = 0.62, 0.8
    pts = [(-R, 0.2), (R, 0.2)] + [(R * math.cos(math.pi * k / 10), sp + R * math.sin(math.pi * k / 10)) for k in range(0, 11)]
    f = B.quad([B.bm.verts.new((xf + 0.02, u, z)) for u, z in pts], (1, 0, 0))
    B.assign([f], "sw3")
    B.box("sw0", (xf + 0.03, 0, 0.42), (0.02, 2 * R - 0.16, 0.42))
    n_ = 11
    for k in range(n_):
        a = math.pi * (k + 0.5) / n_
        rc = R + 0.13
        B.box("stone", (xf + 0.04, rc * math.cos(a), sp + rc * math.sin(a)), (0.14, 0.23, 0.26), rotm=Matrix.Rotation(a - math.pi / 2, 3, "X"), bevel=0.01, ref=0.5)
    for sy in (-1, 1):
        B.box("stone", (xf + 0.04, sy * (R + 0.13), 0.5), (0.14, 0.26, 0.6), bevel=0.01, ref=0.5)
    B.box("stone", (xf + 0.25, 0, 0.1), (0.6, 1.9, 0.2), bevel=0.012, edges="vtop", ref=(1.0, 1.0))                  # the hearth's sill
    # its own small gable: two slate slopes on a ridge along x, over the block
    zr0 = bh_ + 0.05
    for s in (-1, 1):
        th = math.atan2(0.62, bw / 2 + 0.15)
        B.box("slate", (bx, s * (bw / 4 + 0.07), zr0 + 0.3), (bd + 0.3, math.hypot(bw / 2 + 0.15, 0.62) + 0.05, 0.07), rotm=Matrix.Rotation(-s * th, 3, "X"), ref=2.4)
    B.box("wood", (bx, 0, zr0 + 0.64), (bd + 0.4, 0.12, 0.1), bevel=0.01, orient="long", ref=0.6)
    for sy in (-1, 1):
        B.beam((xf + 0.12, sy * (bw / 2 + 0.12), zr0 + 0.02), (xf + 0.12, 0, zr0 + 0.65), 0.06, 0.12, bevel=0.008)           # bargeboards
    # a small grey slag heap at the left foot of the hearth (modelled -y: left as seen from the back)
    for k in range(16):
        a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(0.0, 0.5)
        C.sphere(B, "sw2", (xf + 0.55 + math.cos(a) * rr * 0.6, -(bw / 2 + 0.2) + math.sin(a) * rr * 0.9, 0.1 + 0.25 * (1 - rr / 0.5) * rng.uniform(0.6, 1.0)),
                 (rng.uniform(0.12, 0.2), rng.uniform(0.12, 0.2), rng.uniform(0.1, 0.16)), seg=5, rings=3, smooth=False)


# ------------------------------------------------------------------ the yard
def lean_to(B):
    """A low open lean-to along the front half of the right wall under a slate roof on posts, sheltering a heap of black charcoal."""
    x0, x1 = LEAN_X0, LEAN_X1
    ang = math.atan2(LEAN_HI - LEAN_LO, LEAN_D + 0.15)
    ln = math.hypot(LEAN_D + 0.15, LEAN_HI - LEAN_LO) + 0.1
    B.box("slate", ((x0 + x1) / 2, -(HD + (LEAN_D + 0.15) / 2 - 0.05), (LEAN_HI + LEAN_LO) / 2 + 0.05), (x1 - x0 + 0.3, ln, 0.07), rotm=Matrix.Rotation(ang, 3, "X"), ref=2.4)
    B.box("wood", ((x0 + x1) / 2, -(HD + LEAN_D + 0.08), LEAN_LO - 0.06), (x1 - x0 + 0.2, 0.1, 0.12), bevel=0.01, orient="long", ends=True, ref=0.7)
    B.box("wood", ((x0 + x1) / 2, -(HD + 0.06), LEAN_HI - 0.12), (x1 - x0, 0.1, 0.14), bevel=0.01, orient="long", ends=True, ref=0.7)
    for xx in (x0 + 0.1, (x0 + x1) / 2, x1 - 0.1):
        B.box("wood", (xx, -(HD + LEAN_D), LEAN_LO / 2), (0.14, 0.14, LEAN_LO), bevel=0.01, orient="long", ends=True, ref=0.5)
        B.beam((xx, -(HD + LEAN_D), LEAN_LO - 0.35), (xx, -(HD + LEAN_D - 0.5), LEAN_LO - 0.06), 0.06, 0.07, bevel=0.005)
    # the heap of black charcoal, kept below the window sills
    for k in range(40):
        a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(0.0, 1.0)
        x = (x0 + x1) / 2 + math.cos(a) * rr * (x1 - x0) * 0.42
        y = -(HD + LEAN_D / 2) + math.sin(a) * rr * (LEAN_D * 0.4)
        C.sphere(B, "coal", (x, y, 0.12 + 0.55 * (1 - rr) ** 0.8 * rng.uniform(0.7, 1.0)), (rng.uniform(0.1, 0.17), rng.uniform(0.1, 0.17), rng.uniform(0.08, 0.14)),
                 seg=5, rings=3, smooth=False, ref=0.5)


def bellows(B):
    """A big leather bellows on a timber frame near the back end of the right wall, leaning against it (modelled -y)."""
    bx, by = HW - 0.95, -(HD + 0.55)
    for sx in (-1, 1):                                                                                     # two sloped timber uprights
        B.beam((bx + sx * 0.5, by - 0.25, 0.04), (bx + sx * 0.5, -HD - 0.04, 1.75), 0.1, 0.12, bevel=0.01)
        B.box("wood", (bx + sx * 0.5, by + 0.05, 0.05), (0.14, 0.9, 0.1), bevel=0.008, ref=0.4)
    for z in (0.8, 1.35):
        B.box("wood", (bx, -HD - 0.3 - z * 0.12, z), (1.1, 0.07, 0.07), bevel=0.006, ref=0.4)
    # the bag: a lens of leather, boards top and bottom, an iron ring on the handle
    th = math.radians(-35)
    c = Vector((bx, -HD - 0.42, 0.9))
    C.sphere(B, "leather", tuple(c), (0.4, 0.2, 0.62), seg=10, rings=6, rot=Matrix.Rotation(th, 3, "X"))
    B.box("wood", (bx, -HD - 0.18, 1.35), (0.75, 0.05, 0.9), rotm=Matrix.Rotation(th, 3, "X"), bevel=0.006, ref=0.5)
    B.box("wood", (bx, -HD - 0.7, 0.45), (0.75, 0.05, 0.7), rotm=Matrix.Rotation(th, 3, "X"), bevel=0.006, ref=0.5)
    C.frustum(B, "sw4", (bx, -HD - 0.78, 0.22), (bx, -HD - 0.82, 0.22), 0.08, 0.08, n=10)


def heaps(B):
    # a heap of rust-red ore stones, left of the doors (modelled +y): kept low
    ox, oy = -HW - 0.95, 1.7
    for k in range(34):
        a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(0.0, 1.0)
        C.sphere(B, "ore", (ox + math.cos(a) * rr * 0.75, oy + math.sin(a) * rr * 0.8, 0.1 + 0.5 * (1 - rr) ** 0.9 * rng.uniform(0.7, 1.0)),
                 (rng.uniform(0.1, 0.18), rng.uniform(0.1, 0.18), rng.uniform(0.09, 0.15)), seg=5, rings=3, smooth=False, ref=0.5)
    # a stack of dark iron bars on two timber chocks, right of the doors (modelled -y)
    bx, by = -HW - 0.85, -1.75
    for xx in (-0.45, 0.45):
        B.box("wood", (bx + xx, by, 0.09), (0.16, 1.0, 0.18), bevel=0.008, ref=0.5)
        B.box("wood", (bx + xx, by, 0.2), (0.12, 0.8, 0.04), ref=0.3)
    rows = (4, 3, 2, 1)
    for r_, cnt in enumerate(rows):
        for k in range(cnt):
            y = by + (k - (cnt - 1) / 2) * 0.17
            B.box("sw4", (bx, y, 0.3 + r_ * 0.15), (1.3, 0.14, 0.13), bevel=0.01, edges="all", jitter=0.002)


def build():
    B = C.Builder()
    walls(B)
    doors(B)
    roof(B)
    furnace(B)
    lean_to(B)
    bellows(B)
    heaps(B)
    return B


DK = {k: C.ratio(PAL[k]) for k in ("stone", "slate", "timber")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["stone"]:
        damp = (1 - bh._sm(0.1, 0.9, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        if p.x > HW:                                                                                      # soot on the tower: its top and its flanks
            streak = 0.5 + 0.5 * bh.vnoise3(Vector((p.x * 3, p.y * 3, 0)), 0.5)
            rgb = to_dark(rgb, DK["stone"], 0.75 * bh._sm(F_TOP - 3.2, F_TOP + 0.3, p.z) * streak)
            near = max(0.0, 1 - math.hypot(p.x - (HEARTH_X + 0.5), p.y) / 1.7)
            rgb = to_dark(rgb, DK["stone"], 0.55 * near * (1 - bh._sm(0.5, 2.4, p.z)))                     # blackened round the hearth
        if p.y < -HD and p.x < LEAN_X1 + 0.3:                                                             # the wall behind the charcoal lean-to
            rgb = to_dark(rgb, DK["stone"], 0.4 * (1 - bh._sm(0.3, 1.6, p.z)))
    elif kd == K["slate"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["slate"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.5)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "smelter-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "stone": stone_cell,
        "slate": lambda h, w: C.tex_slate(h, w, PAL["slate"], rows=14),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "leather": lambda h, w: C.swatch_cell("timber", h, w, PAL["leather"]["base"]),
        "ore": lambda h, w: lumps_cell(h, w, PAL["ore"], 984, 0.7),
        "coal": lambda h, w: lumps_cell(h, w, PAL["charcoal"], 985, 1.2),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("SMELTER_TRIANGLES", tris)
    print("SMELTER_BYTES", os.path.getsize(out))
    print("SMELTER_OUT", out)


if __name__ == "__main__":
    main()
