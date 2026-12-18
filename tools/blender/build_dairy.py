"""The Dairy (building id "dairy", model id "dairy-stone"), built to its look sheet and spec: docs/art/sheets/dairy.png and dairy.md.

    blender --background --python tools/blender/build_dairy.py -- [--out PATH]

A small, low one-storey dairy with thick grey stone walls, 3.4 m across the gables and 4.4 m long, under a cool grey slate roof at 38
degrees with deep eaves and timber bargeboards, the ridge running front to back. NO chimney anywhere. On the front gable a plank door,
centred, standing open on a stone-flagged step; nothing above it but the gable. To the left of the door a cheese press (a squared
timber frame with a round stone weight over a cheese in its hoop), a wooden churn and a pail; to the right two shallow metal setting
pans on a low stone bench. Right side: one small window high under the eave, barred with iron, and two rounds of yellow cheese on a
board on a low bench against the wall. Back gable: a barred vent high up. A square stone well cover with a slab lid near the back
right corner.

Slips in the sheet, fixed as the spec says: the setting pans stay outside on their bench (as drawn), the stray tub in the back view is
left out, and the well cover is there, near the back right corner.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is
the front (glTF +z); the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [3.4, 4.4]. Everything
stands inside the single hex; there is no ground patch, only the flagged step (laid 5 cm up).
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

bh.rng.seed(163)
rng = bh.rng

W, D = 4.4, 3.4
HW, HD = W / 2, D / 2
ZH = 2.4
PITCH = 0.781                       # 38 degrees
EAVE = 0.7                          # deep eaves
GABLE = 0.5
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
SLATE_T = 0.1
ZR = ZA + SLATE_T * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
OPEN_HALF, OPEN_H = 0.5, 2.0
SLATE_ROWS = 14
SLATE_REF = 2.4

TILES = {
    "stone": (0, 256, 256, 512),
    "slate": (256, 256, 512, 512),
    "wood": (256, 128, 512, 256),
    "flags": (0, 0, 256, 128),
}
PAL = C.palette("dairy")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: the cool inside of the door, the barred window
    (0.15, 0.15, 0.17),      # 1 iron: bars, hoops, hinges
    (0.50, 0.52, 0.52),      # 2 tin: the setting pans and the pail (no palette entry: judged by eye from the sheet)
    PAL["cheese"]["base"],   # 3 cheese
    PAL["cheese"]["light"],  # 4 cheese, a paler rind
]


# ------------------------------------------------------------------ walls
def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "stone", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0, ZH, (0, sy, 0), ref=2.2, du=1.1, dv=1.1)
    C.panel_wall(B, "stone", (HW, -HD, 0), (HW, HD, 0), 0, ZH + 0.001, (1, 0, 0), ref=2.2, du=1.0, dv=1.1)
    C.panel_wall(B, "stone", (HW, -HD, 0), (HW, HD, 0), ZH, 0, (1, 0, 0), ref=2.2, du=HD / 2, top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    x = -HW
    for y0, y1 in ((-HD, -OPEN_HALF), (OPEN_HALF, HD)):
        C.panel_wall(B, "stone", (x, y0, 0), (x, y1, 0), 0, ZH + 0.001, (-1, 0, 0), ref=2.2, du=0.9, dv=1.1)
        C.panel_wall(B, "stone", (x, y0, 0), (x, y1, 0), ZH, 0, (-1, 0, 0), ref=2.2, du=0.9, top_fn=lambda u, y0=y0, y1=y1: peak_y(y0 + (y1 - y0) * u))
    C.panel_wall(B, "stone", (x, -OPEN_HALF, 0), (x, OPEN_HALF, 0), OPEN_H, ZH + 0.001, (-1, 0, 0), ref=2.2, du=1.0, dv=0.5)
    C.panel_wall(B, "stone", (x, -OPEN_HALF, 0), (x, OPEN_HALF, 0), ZH, 0, (-1, 0, 0), ref=2.2, du=1.0, top_fn=lambda u: peak_y(-OPEN_HALF + 2 * OPEN_HALF * u))
    # thick walls: the door's reveal is deep, and the dark cool room lies behind it
    depth = 1.6
    xb = -HW + depth
    for sy in (-1, 1):
        B.assign([B.quad([B.bm.verts.new((-HW, sy * OPEN_HALF, 0.05)), B.bm.verts.new((xb, sy * OPEN_HALF, 0.05)), B.bm.verts.new((xb, sy * OPEN_HALF, OPEN_H)), B.bm.verts.new((-HW, sy * OPEN_HALF, OPEN_H))], (0, -sy, 0))], "sw0")
    B.assign([B.quad([B.bm.verts.new((-HW, -OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, -OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, OPEN_HALF, OPEN_H)), B.bm.verts.new((-HW, OPEN_HALF, OPEN_H))], (0, 0, -1))], "sw0")
    B.assign([B.quad([B.bm.verts.new((xb, -OPEN_HALF, 0.05)), B.bm.verts.new((xb, OPEN_HALF, 0.05)), B.bm.verts.new((xb, OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, -OPEN_HALF, OPEN_H))], (-1, 0, 0))], "sw0")
    B.assign([B.quad([B.bm.verts.new((-HW, -OPEN_HALF, 0.06)), B.bm.verts.new((xb, -OPEN_HALF, 0.06)), B.bm.verts.new((xb, OPEN_HALF, 0.06)), B.bm.verts.new((-HW, OPEN_HALF, 0.06))], (0, 0, 1))], "sw0")
    # squared quoins at the corners, plain and few: the walls are the thing
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i in range(int(ZH / 0.45)):
                a, b = (0.5, 0.32) if i % 2 == 0 else (0.32, 0.5)
                B.box("stone", (sx * (HW - a / 2 + 0.03), sy * (HD - b / 2 + 0.03), 0.22 + i * 0.45), (a, b, 0.41), ref=(0.9, 0.9), jitter=0.006)
    # a timber lintel over the door
    B.box("wood", (-HW - 0.08, 0, OPEN_H + 0.1), (0.2, 2 * OPEN_HALF + 0.5, 0.2), bevel=0.012, orient="long", ends=True, ref=1.0)


def door(B):
    """A plank door standing open on its hinge, on a stone-flagged step."""
    alpha = math.radians(100)
    sy = -1
    H = Vector((-HW - 0.06, sy * (OPEN_HALF + 0.02), 0.0))
    d = Vector((-math.sin(alpha), -sy * math.cos(alpha), 0.0))
    n = Vector((-d.y, d.x, 0.0))
    if n.x > 0:
        n = -n
    rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
    L, h = 2 * OPEN_HALF + 0.04, OPEN_H - 0.05
    for i in range(4):
        B.box("wood", H + d * ((i + 0.5) * L / 4) + Vector((0, 0, 0.08 + h / 2)), (L / 4 - 0.012, 0.055, h), rotm=rot, bevel=0.008, orient="long", ref=1.0)
    for z in (0.35, h - 0.3):
        B.box("wood", H + d * (L / 2) + n * 0.05 + Vector((0, 0, 0.08 + z)), (L, 0.04, 0.13), rotm=rot, bevel=0.008, orient="long", ref=1.0)
    B.beam(H + d * 0.08 + n * 0.05 + Vector((0, 0, 0.45)), H + d * (L - 0.08) + n * 0.05 + Vector((0, 0, h - 0.3)), 0.04, 0.12, bevel=0.008)
    for z in (0.5, h - 0.35):
        B.box("sw1", H + d * (L * 0.35) + n * 0.075 + Vector((0, 0, 0.08 + z)), (L * 0.7, 0.015, 0.07), rotm=rot)
    # the flagged step: three flags, a little proud, the middle one worn pale
    for i, (xx, wy, dd) in enumerate(((-HW - 0.35, 1.5, 0.7), (-HW - 0.95, 1.2, 0.5), (-HW - 1.45, 0.9, 0.4))):
        B.box("flags", (xx, 0, 0.05 + i * 0.0), (dd, wy, 0.1), bevel=0.015, edges="vtop", ref=(1.0, 1.0), jitter=0.004)


def barred(B, face, u, v, w=0.5, h=0.38):
    """A small window barred with iron, not glazed: a dark opening, four bars, a stone surround and sill."""
    def at(uu, vv, n):
        return {"R": (uu, -(HD + n), vv), "B": (HW + n, uu, vv)}[face]

    def size(a, t, c):
        return (a, t, c) if face == "R" else (t, a, c)
    B.box("stone", at(u, v, 0.03), size(w + 0.3, 0.07, h + 0.3), bevel=0.01, ref=0.7)
    B.box("sw0", at(u, v, 0.075), size(w, 0.03, h))
    for i in range(4):
        B.box("sw1", at(u + (i - 1.5) * w / 4, v, 0.1), size(0.025, 0.025, h + 0.04))
    B.box("stone", at(u, v - h / 2 - 0.12, 0.08), size(w + 0.4, 0.14, 0.08), bevel=0.01, ref=0.5)


def windows(B):
    barred(B, "R", 0.2, 1.95)                         # the right side: one small window high under the eave
    barred(B, "B", 0.0, 2.75, w=0.42, h=0.3)          # the back gable: a barred vent high up


# ------------------------------------------------------------------ roof: slate, deep eaves, bargeboards
def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, -XR, XR, ROOF_HW, ZE, PITCH, SLATE_T, SLATE_REF, row=1.0 / SLATE_ROWS, under="wood", du=1.3, dv=1.7)
    C.frustum(B, "slate", (-XR, 0, ZR + 0.03), (XR, 0, ZR + 0.03), 0.11, 0.11, n=6, ref=(2.4, 0.5), smooth=True, rot=math.pi / 6)
    for sx in (-1, 1):                                  # timber bargeboards, broad, running up each gable edge to a crossed peak
        x = sx * (XR + 0.03)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.08), ZE - 0.12 - 0.08 * PITCH), (x, 0.0, ZR + 0.06), 0.06, 0.2, bevel=0.01)
        B.box("wood", (x, 0, ZR + 0.12), (0.12, 0.14, 0.2), bevel=0.01, ref=0.5)
    for sy in (-1, 1):
        for x in np.linspace(-HW + 0.3, HW - 0.3, 5):
            B.box("wood", (x, sy * (ROOF_HW - 0.3), ZE + 0.02), (0.09, 0.7, 0.1), orient="long", ref=0.5, ends=True)


# ------------------------------------------------------------------ the dairy's gear
def barrel_up(B, x, y, r, h, z0=0.0, hoops=3):
    C.frustum(B, "wood", (x, y, z0), (x, y, z0 + h / 2), r * 0.9, r, n=12, ref=(0.8, 0.8))
    C.frustum(B, "wood", (x, y, z0 + h / 2), (x, y, z0 + h), r, r * 0.9, n=12, ref=(0.8, 0.8))
    for k in range(hoops):
        z = z0 + h * (0.1 + 0.8 * k / max(1, hoops - 1))
        rr = r * (0.92 + 0.08 * (1 - abs(z - z0 - h / 2) / (h / 2))) + 0.012
        C.frustum(B, "sw1", (x, y, z - 0.02), (x, y, z + 0.02), rr, rr, n=12, caps=(False, False))


def gear(B):
    # the cheese press, left of the door (modelled +y): a stand, a squared frame, a screw, a stone weight over a cheese in its hoop
    px, py = -HW - 0.45, HD + 0.55
    for dx in (-0.3, 0.3):
        for dy in (-0.22, 0.22):
            B.beam((px + dx * 1.3, py + dy * 1.4, 0.0), (px + dx, py + dy, 0.5), 0.07, 0.08, bevel=0.0)
    B.box("wood", (px, py, 0.53), (0.8, 0.6, 0.07), bevel=0.01, orient="long", ref=0.6)
    for dy in (-0.26, 0.26):
        B.box("wood", (px, py + dy, 0.95), (0.08, 0.08, 0.86), bevel=0.008, orient="long", ref=0.5)
    B.box("wood", (px, py, 1.4), (0.12, 0.66, 0.1), bevel=0.01, orient="long", ref=0.5)
    B.box("wood", (px, py, 1.15), (0.04, 0.04, 0.5), ref=0.3)                                         # the screw
    B.box("wood", (px, py, 1.5), (0.5, 0.05, 0.05), ref=0.3)                                          # its handle
    C.frustum(B, "sw3", (px, py, 0.6), (px, py, 0.8), 0.27, 0.27, n=14, ref=0.5)                      # the cheese
    C.frustum(B, "sw4", (px, py, 0.8), (px, py, 0.81), 0.27, 0.27, n=14, ref=0.5)
    C.frustum(B, "wood", (px, py, 0.6), (px, py, 0.78), 0.3, 0.3, n=14, caps=(False, False), ref=0.5)  # its hoop
    C.frustum(B, "stone", (px, py, 0.82), (px, py, 1.05), 0.3, 0.26, n=14, ref=0.6)                   # the round stone weight
    # the churn and a pail beside it
    barrel_up(B, px + 0.75, py + 0.55, 0.22, 0.88, hoops=3)
    B.box("wood", (px + 0.75, py + 0.55, 1.05), (0.04, 0.04, 0.45), ref=0.3)                          # the dash
    B.box("wood", (px + 0.75, py + 0.55, 1.28), (0.18, 0.04, 0.04), ref=0.3)
    C.frustum(B, "sw2", (px + 0.65, py - 0.25, 0.0), (px + 0.65, py - 0.25, 0.3), 0.14, 0.17, n=10, smooth=False)
    # right of the door (modelled -y): a low stone bench with two shallow metal setting pans
    bx, by = -HW - 0.8, -(HD + 0.15)
    B.box("stone", (bx, by - 0.5, 0.22), (1.35, 0.5, 0.44), bevel=0.02, edges="vtop", ref=(1.4, 0.5), jitter=0.006)
    for dx in (-0.35, 0.35):
        C.frustum(B, "sw2", (bx + dx, by - 0.5, 0.44), (bx + dx, by - 0.5, 0.5), 0.22, 0.27, n=14, smooth=False)
        C.frustum(B, "sw0", (bx + dx, by - 0.5, 0.495), (bx + dx, by - 0.5, 0.5), 0.2, 0.2, n=14, caps=(False, True))
    # the cheese bench against the right wall: a board on a low bench, two rounds of yellow cheese
    cx, cy = -0.4, -(HD + 0.35)
    for dx in (-0.5, 0.5):
        B.box("wood", (cx + dx, cy, 0.2), (0.08, 0.34, 0.4), ref=0.4)
    B.box("wood", (cx, cy, 0.43), (1.4, 0.42, 0.05), bevel=0.008, orient="long", ref=0.6)
    for dx in (-0.3, 0.3):
        C.frustum(B, "sw3", (cx + dx, cy, 0.455), (cx + dx, cy, 0.58), 0.19, 0.19, n=14, ref=0.5)
        C.frustum(B, "sw4", (cx + dx, cy, 0.58), (cx + dx, cy, 0.585), 0.19, 0.19, n=14, ref=0.5)
    # the well cover near the back right corner: a square stone block with a slab lid
    wx, wy = 1.5, -2.0
    B.box("stone", (wx, wy, 0.28), (0.92, 0.92, 0.56), bevel=0.025, edges="vtop", ref=(1.0, 0.6), jitter=0.006)
    B.box("stone", (wx, wy, 0.62), (1.02, 1.02, 0.1), bevel=0.02, ref=0.8)
    B.box("stone", (wx, wy, 0.69), (0.72, 0.72, 0.06), bevel=0.015, ref=0.6)


def build():
    B = C.Builder()
    walls(B)
    door(B)
    windows(B)
    roof(B)
    gear(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("stone", "slate", "timber")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["stone"]:
        damp = (1 - bh._sm(0.0, 1.0, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.4) * (1 - bh._sm(0.1, 0.9, p.z))
        rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.03 * m), rgb[2] * (1 - 0.4 * m))
    elif kd == K["slate"]:
        if n.z > 0.2 and n.y > 0.2:                                       # the north (modelled +y) slope: moss
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.05 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["slate"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    elif kd == K["flags"]:                                                # the step worn pale down the middle, damp at the edges
        wear = 1 - min(1.0, abs(p.y) / 0.5)
        rgb = tuple(min(1.0, c * (1 + 0.25 * wear)) for c in rgb)
        rgb = to_dark(rgb, DK["stone"], 0.4 * (1 - wear) * bh.vnoise3(p, 0.3))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "dairy-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "slate": lambda h, w: C.tex_slate(h, w, PAL["slate"], rows=SLATE_ROWS),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "flags": lambda h, w: C.tex_slabs(h, w, PAL["stone"], rows=3, seed=471),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn)
    print("DAIRY_TRIANGLES", tris)
    print("DAIRY_BYTES", os.path.getsize(out))
    print("DAIRY_OUT", out)


if __name__ == "__main__":
    main()
