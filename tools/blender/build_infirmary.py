"""The Infirmary (building id "infirmary", model id "infirmary-stone"), built to its look sheet and spec:
docs/art/sheets/infirmary.png and infirmary.md.

    blender --background --python tools/blender/build_infirmary.py -- [--out PATH]

A small one-storey hall of grey rubble stone, 3.9 m across the gables and 7.4 m long (about twice as long as wide), under a steep
(38 degrees) roof of grey-brown wooden shingles, the ridge running front to back. On the front gable a small gabled stone porch
stands out from the centre with a plank door inside it and a plain bench along one inner wall; one small window high in the gable
above the porch roof. Right side: three tall narrow small-paned windows set high in the wall, evenly spaced. Left side: the same.
Back gable: one small window, and one stone stack with a clay pot on the peak (`smoke_point`). Beside the right side, a physic
garden: six small board-edged herb beds in two rows either side of a gravel path, each a different low green herb, a lidded water butt
at the back corner by the wall and a watering can on the path.

Slips in the sheet, fixed as the spec says: the chimney is on the back gable (it just shows from the front), the garden is beside
the RIGHT long side, and the water butt is there.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is
the front (glTF +z); the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [3.9, 7.4]. The porch and
garden stand outside it, as the built model's do, inside the pair. The ground is only the gravel path and the beds (laid 5 cm up).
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

bh.rng.seed(151)
rng = bh.rng

W, D = 7.4, 3.9
HW, HD = W / 2, D / 2
ZH = 2.7
PITCH = 0.781                       # 38 degrees
EAVE = 0.4
GABLE = 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
SH_T = 0.11
SH_V = SH_T * math.sqrt(1 + PITCH ** 2)
ZR = ZA + SH_V
XR = HW + GABLE
SHINGLE_ROWS = 26
STACK_TOP = ZR + 0.9

TILES = {
    "stone": (0, 256, 256, 512),
    "shingle": (256, 256, 512, 512),
    "wood": (256, 128, 512, 256),
    "gravel": (0, 0, 128, 128),
}
PAL = C.palette("infirmary")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: window openings, door recess
    (0.30, 0.34, 0.38),      # 1 tin: the water butt's hoops, the watering can
    (0.12, 0.15, 0.17),      # 2 window glass, dark
    PAL["herb"]["dark"],     # 3 herb green, dark
    PAL["herb"]["base"],     # 4 herb green
    PAL["herb"]["light"],    # 5 herb green, pale
    tuple(c * 0.55 for c in PAL["ground"]["dark"]),   # 6 soil
    (0.52, 0.30, 0.18),      # 7 the chimney pot, terracotta (no palette entry: judged by eye from the sheet)
]


# ------------------------------------------------------------------ walls
def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "stone", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0, ZH, (0, sy, 0), ref=2.2, du=1.2, dv=1.1)
    for sx in (-1, 1):
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0, ZH + 0.001, (sx, 0, 0), ref=2.2, du=1.0, dv=1.1)
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=2.2, du=HD / 2, top_fn=lambda u: ZH + (HD - abs(-HD + 2 * HD * u)) * PITCH)
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD + 0.05), ZH - 0.08), (W + 0.3, 0.1, 0.14), bevel=0.01, orient="long", ends=True, ref=1.0)
    for sx in (-1, 1):
        for sy in (-1, 1):                                                       # squared quoins at the corners
            for i in range(int(ZH / 0.42)):
                a, b = (0.5, 0.3) if i % 2 == 0 else (0.3, 0.5)
                B.box("stone", (sx * (HW - a / 2 + 0.03), sy * (HD - b / 2 + 0.03), 0.21 + i * 0.42), (a, b, 0.38), ref=(0.9, 0.9), jitter=0.006)


def bx(B, face, tile, u, v, n, w, t, h, **kw):
    """A box on a wall: `u` along it (to the right looking at it), v height, n out of it, w wide, t thick, h tall. faces: F (front, -x),
    B (back, +x), R (right long side, -y), L (left, +y)."""
    if face == "F":
        return B.box(tile, (-(HW + n), -u, v), (t, w, h), **kw)
    if face == "B":
        return B.box(tile, (HW + n, u, v), (t, w, h), **kw)
    if face == "R":
        return B.box(tile, (u, -(HD + n), v), (w, t, h), **kw)
    return B.box(tile, (-u, HD + n, v), (w, t, h), **kw)


def window(B, face, u, v, w=0.5, h=1.1):
    """A tall narrow small-paned window: timber frame, dark glass, a mullion, two glazing bars, a stone sill."""
    bx(B, face, "sw2", u, v, 0.0, w - 0.1, 0.04, h - 0.1)
    for s in (-1, 1):
        bx(B, face, "wood", u + s * (w / 2 - 0.04), v, 0.04, 0.09, 0.09, h, ref=0.6)
        bx(B, face, "wood", u, v + s * (h / 2 - 0.04), 0.04, w, 0.09, 0.09, ref=0.6)
    bx(B, face, "wood", u, v, 0.05, 0.05, 0.05, h - 0.1, ref=0.3)
    for dz in (-0.2, 0.2):
        bx(B, face, "wood", u, v + dz, 0.05, w - 0.1, 0.05, 0.04, ref=0.3)
    bx(B, face, "stone", u, v - h / 2 - 0.05, 0.08, w + 0.2, 0.14, 0.08, ref=0.6)


def windows(B):
    for face in ("R", "L"):                          # three tall narrow windows set high in each long wall
        for u in (-2.2, 0.0, 2.2):
            window(B, face, u, 1.85)
    window(B, "F", 0.0, 3.25, w=0.55, h=0.6)         # one small window high in the front gable, above the porch roof
    window(B, "B", 0.0, 3.0, w=0.6, h=0.7)           # and one in the back gable


# ------------------------------------------------------------------ the porch
def porch(B):
    """A small gabled stone porch standing out from the front gable: two side walls, a shingle roof, a timber front frame, a plank door
    inside it and a plain bench along one inner wall."""
    out, half = 1.5, 0.8
    xf = -HW - out
    for s in (-1, 1):
        C.panel_wall(B, "stone", (-HW, s * (half + 0.34), 0), (xf, s * (half + 0.34), 0), 0, 2.1, (0, s, 0), ref=2.2, du=0.9, dv=1.1)
        C.panel_wall(B, "stone", (-HW, s * half, 0), (xf, s * half, 0), 0, 2.1, (0, -s, 0), ref=2.2, du=0.9, dv=1.1)
        C.panel_wall(B, "stone", (xf, s * half, 0), (xf, s * (half + 0.34), 0), 0, 2.1, (-1, 0, 0), ref=2.2, du=0.4, dv=1.1)
        B.box("stone", ((-HW + xf) / 2, s * (half + 0.17), 2.14), (out + 0.1, 0.44, 0.1), bevel=0.01, ref=0.8)
    # the flagged floor inside, a little proud
    B.assign([B.quad([B.bm.verts.new((-HW, -half, 0.05)), B.bm.verts.new((xf, -half, 0.05)), B.bm.verts.new((xf, half, 0.05)), B.bm.verts.new((-HW, half, 0.05))], (0, 0, 1))], "stone", ref=2.0)
    # the roof: two shingle slopes on a ridge along X, the gable boarded at the front
    ze, zr, yo = 2.2, 3.0, half + 0.5
    u0, v0, u1, v1 = bh.tile_uv_rect("shingle")
    for s in (-1, 1):
        a, b = Vector((-HW, s * yo, ze)), Vector((xf - 0.2, s * yo, ze))
        c, d_ = Vector((xf - 0.2, 0, zr)), Vector((-HW, 0, zr))
        n_ = Vector((0, s * (zr - ze), yo)).normalized()
        f = B.quad([B.bm.verts.new(a + Vector((0, 0, 0.07))), B.bm.verts.new(b + Vector((0, 0, 0.07))), B.bm.verts.new(c + Vector((0, 0, 0.07))), B.bm.verts.new(d_ + Vector((0, 0, 0.07)))], n_)
        for l in f.loops:
            q = l.vert.co
            l[B.uv].uv = (u0 + (0.05 + min(0.9, abs(q.x + HW) / 3.0)) * (u1 - u0), v0 + (0.05 + min(0.9, abs(q.y - s * yo) / 3.6)) * (v1 - v0))
        f[B.kind] = bh.KIND["shingle"]
        B.assign([B.quad([B.bm.verts.new(a), B.bm.verts.new(b), B.bm.verts.new(c), B.bm.verts.new(d_)], -n_)], "wood", ref=1.5)
        B.beam((xf - 0.2, s * yo, ze), (xf - 0.2, 0, zr + 0.05), 0.07, 0.12, bevel=0.0)
    B.assign([B.quad([B.bm.verts.new((xf - 0.2, -yo, ze)), B.bm.verts.new((xf - 0.2, yo, ze)), B.bm.verts.new((xf - 0.2, 0, zr))], (-1, 0, 0))], "wood", ref=1.5)
    B.box("wood", (xf - 0.22, 0, 2.55), (0.06, 1.0, 0.07), ref=0.4)
    B.box("wood", (xf - 0.22, 0, 2.75), (0.06, 0.07, 0.45), ref=0.4)
    for s in (-1, 1):                                                       # two timber posts and a tie beam across the open front
        B.box("wood", (xf + 0.05, s * (half - 0.02), 1.05), (0.14, 0.14, 2.1), bevel=0.01, orient="long", ends=True, ref=1.0)
    B.box("wood", (xf + 0.05, 0, 2.08), (0.14, 2 * half, 0.13), bevel=0.01, orient="long", ends=True, ref=1.0)
    # the plank door inside, in the gable wall, and the bench along one inner wall
    x = -HW - 0.03
    B.box("sw0", (-HW - 0.005, 0, 1.0), (0.04, 0.96, 2.0))
    for i in range(4):
        B.box("wood", (x, -0.3375 + i * 0.225, 0.98), (0.06, 0.215, 1.94), bevel=0.008, orient="long", ref=1.0)
    for z in (0.45, 1.5):
        B.box("sw1", (x - 0.04, 0, z), (0.02, 0.86, 0.08))
    for s in (-1, 1):
        B.box("wood", (x + 0.01, s * 0.54, 1.08), (0.13, 0.14, 2.15), bevel=0.01, orient="long", ends=True, ref=1.0)
    B.box("wood", (x + 0.01, 0, 2.15), (0.13, 1.3, 0.14), bevel=0.01, orient="long", ends=True, ref=1.0)
    by = half - 0.22
    B.box("wood", (-HW - out / 2 - 0.1, by, 0.46), (1.1, 0.4, 0.06), bevel=0.008, orient="long", ref=0.8)
    for dx in (-0.45, 0.45):
        B.box("wood", (-HW - out / 2 - 0.1 + dx, by, 0.22), (0.07, 0.34, 0.42), ref=0.4)


# ------------------------------------------------------------------ roof and stack
def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "shingle", s, -XR, XR, ROOF_HW, ZE, PITCH, SH_T, 3.0, row=1.0 / SHINGLE_ROWS, under="wood", du=1.3, dv=1.5)
    C.frustum(B, "shingle", (-XR, 0, ZR + 0.03), (XR, 0, ZR + 0.03), 0.1, 0.1, n=6, ref=(2.4, 0.5), smooth=True, rot=math.pi / 6)
    for sx in (-1, 1):
        x = sx * (XR + 0.01)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.05), ZE - 0.08), (x, 0.0, ZR + 0.05), 0.06, 0.14, bevel=0.0)


SMOKE = None


def chimney(B):
    """One stone stack with a small clay pot on the peak of the back gable, flush with its face."""
    global SMOKE
    x0, x1 = HW - 0.6, HW + 0.05
    z0 = ZH + 0.4
    for fx, nx in ((x0, -1), (x1, 1)):
        C.panel_wall(B, "stone", (fx, -0.4, 0), (fx, 0.4, 0), z0, STACK_TOP, (nx, 0, 0), ref=2.2, du=0.8, dv=1.2)
    for sy in (-1, 1):
        C.panel_wall(B, "stone", (x0, sy * 0.4, 0), (x1, sy * 0.4, 0), z0, STACK_TOP, (0, sy, 0), ref=2.2, du=0.65, dv=1.2)
    cx = (x0 + x1) / 2
    B.box("stone", (cx, 0, STACK_TOP - 0.06), (x1 - x0 + 0.16, 0.96, 0.08), ref=0.8)
    B.box("stone", (cx, 0, STACK_TOP + 0.03), (x1 - x0 + 0.1, 0.9, 0.1), ref=0.8)
    C.frustum(B, "sw7", (cx, 0, STACK_TOP + 0.08), (cx, 0, STACK_TOP + 0.3), 0.14, 0.11, n=8, smooth=True)
    C.frustum(B, "sw7", (cx, 0, STACK_TOP + 0.3), (cx, 0, STACK_TOP + 0.42), 0.11, 0.15, n=8, smooth=True)
    B.box("sw0", (cx, 0, STACK_TOP + 0.43), (0.18, 0.18, 0.02))
    SMOKE = Vector((cx, 0.0, STACK_TOP + 0.55))


# ------------------------------------------------------------------ the physic garden
GX0, GX1 = -2.2, 0.6                  # along the right wall, toward the front
ROW1, PATH, ROW2 = -(HD + 0.35), -(HD + 0.75), -(HD + 1.15)     # centre lines of the near row, the path, the far row (modelled -y)


def garden(B):
    """Six small board-edged herb beds in two rows either side of a gravel path, a lidded water butt and a watering can."""
    gu0, gv0, gu1, gv1 = bh.tile_uv_rect("gravel")
    B.assign([B.quad([B.bm.verts.new((GX0 - 0.2, PATH - 0.2, 0.05)), B.bm.verts.new((GX1 + 0.4, PATH - 0.2, 0.05)), B.bm.verts.new((GX1 + 0.4, PATH + 0.2, 0.05)), B.bm.verts.new((GX0 - 0.2, PATH + 0.2, 0.05))], (0, 0, 1))], "gravel", ref=1.0)
    greens = ("sw3", "sw4", "sw5")
    n = 3
    bw = (GX1 - GX0) / n - 0.1
    for row, yc in ((0, ROW1), (1, ROW2)):
        for i in range(n):
            xc = GX0 + (GX1 - GX0) * (i + 0.5) / n
            bd = 0.36
            for sy in (-1, 1):
                B.box("wood", (xc, yc + sy * bd / 2, 0.1), (bw, 0.04, 0.2), ref=0.5)
            for sx in (-1, 1):
                B.box("wood", (xc + sx * bw / 2, yc, 0.1), (0.04, bd, 0.2), ref=0.5)
            B.box("sw6", (xc, yc, 0.08), (bw - 0.04, bd - 0.04, 0.12))
            g = greens[(i + 2 * row) % 3]
            for k in range(5):
                px = xc + rng.uniform(-bw / 2 + 0.1, bw / 2 - 0.1)
                py = yc + rng.uniform(-0.1, 0.1)
                C.sphere(B, g, (px, py, 0.2), (0.11, 0.1, 0.09 + 0.04 * ((i + row) % 3)), seg=6, rings=3, ref=0.3, smooth=False)
    # a lidded water butt at the back corner, by the wall
    bxx, byy = HW - 2.7, -(HD + 0.55)
    C.frustum(B, "wood", (bxx, byy, 0.0), (bxx, byy, 0.4), 0.3, 0.34, n=12, smooth=False, ref=(1.0, 0.8))
    C.frustum(B, "wood", (bxx, byy, 0.4), (bxx, byy, 0.8), 0.34, 0.3, n=12, smooth=False, ref=(1.0, 0.8))
    for z in (0.12, 0.4, 0.7):
        r = 0.3 + 0.04 * (1 - abs(z - 0.4) / 0.4) + 0.01
        C.frustum(B, "sw1", (bxx, byy, z - 0.02), (bxx, byy, z + 0.02), r, r, n=12, caps=(False, False))
    C.frustum(B, "wood", (bxx, byy, 0.8), (bxx, byy, 0.86), 0.31, 0.28, n=12, ref=0.5)
    B.box("wood", (bxx, byy, 0.9), (0.08, 0.2, 0.05), ref=0.3)
    # the watering can on the path: a tin body, a long spout, a handle
    cx, cy = GX0 + 1.3, PATH
    C.frustum(B, "sw1", (cx, cy, 0.05), (cx, cy, 0.3), 0.11, 0.1, n=10, smooth=False)
    B.beam((cx + 0.09, cy, 0.16), (cx + 0.3, cy, 0.34), 0.03, 0.03, tile="sw1", bevel=0.0)
    B.beam((cx - 0.1, cy, 0.3), (cx - 0.12, cy, 0.08), 0.025, 0.04, tile="sw1", bevel=0.0)
    B.beam((cx - 0.1, cy, 0.3), (cx + 0.05, cy, 0.31), 0.025, 0.04, tile="sw1", bevel=0.0)


def build():
    B = C.Builder()
    walls(B)
    windows(B)
    porch(B)
    roof(B)
    chimney(B)
    garden(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("stone", "shingle", "timber")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["stone"]:
        damp = (1 - bh._sm(0.0, 1.0, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.4) * (1 - bh._sm(0.1, 0.9, p.z))
        rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.03 * m), rgb[2] * (1 - 0.4 * m))
        if p.x > HW - 0.9 and p.z > ZR - 0.6:                                   # soot under the cap
            so = min(1.0, bh._sm(STACK_TOP - 1.2, STACK_TOP, p.z) + 0.3 * bh.vnoise3(p, 0.2))
            k_ = 1 - 0.75 * so
            rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
    elif kd == K["shingle"]:
        if n.z > 0.2 and n.y > 0.2:                                              # the north (modelled +y) slope: moss
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.06 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["shingle"], 0.4 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    elif kd == K["gravel"]:                                                      # the path trodden darker down the middle
        rgb = to_dark(rgb, DK["stone"], 0.5 * (1 - min(1.0, abs(p.y - PATH) / 0.2)))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "infirmary-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "shingle": lambda h, w: C.swatch_cell("shingle", h, w, PAL["shingle"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "gravel": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["light"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("INFIRMARY_TRIANGLES", tris)
    print("INFIRMARY_BYTES", os.path.getsize(out))
    print("INFIRMARY_OUT", out)


if __name__ == "__main__":
    main()
