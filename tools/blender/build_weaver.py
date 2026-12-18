"""The Weaver's shed (building id "weaver", model id "weaver-stone"), built to its look sheet and spec:
docs/art/sheets/weaver.png and weaver.md.

    blender --background --python tools/blender/build_weaver.py -- [--out PATH]

Two storeys, 3.8 m across the gables and 5.2 m long: rubble stone below, pale lime plaster in a dark timber frame above, under a
gabled rust-red clay tile roof at 37.5 degrees. A plank door centred on the front gable, up one stone step, with a small window
each side; two windows upstairs (a pair) and one in the peak. Both long sides: a long continuous band of small-paned windows
across the whole upper floor (light for the looms) and two small windows below. One red-brick stack with a pot at the BACK
gable's peak (`smoke_point` on it). Beside the right long side, a tenter frame on posts with a length of pale cloth stretched on it.

Slip in the sheet, fixed as the spec says: the brick stack rises at the far (back) end of the ridge in every view.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is
the front (glTF +z). Centred on the hall: `walls` is [gable width, length] = [3.8, 5.2], the built hall's. The tenter frame is
inside the hex on the right (+x) side.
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

bh.rng.seed(127)
rng = bh.rng

bh.W, bh.D = 5.2, 3.8
bh.HW, bh.HD = bh.W / 2, bh.D / 2
W, D, HW, HD = bh.W, bh.D, bh.HW, bh.HD
FLOOR = 2.6                         # the stone ends here and the frame begins
ZH = 5.0
PITCH = 0.767                       # 37.5 degrees
EAVE = 0.35
XR = HW + 0.25
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TILE_T = 0.1
TILE_V = TILE_T * math.sqrt(1 + PITCH ** 2)
ZR = ZA + TILE_V
STACK_TOP = ZR + 1.0
BRICK_ROW = 24 / 512.0
T = 0.12

TILES = {
    "stone": (0, 256, 256, 512),
    "plaster": (256, 256, 512, 512),
    "tile": (0, 0, 256, 256),
    "wood": (256, 176, 512, 256),
    "brick": (256, 40, 384, 168),
    "ground": (384, 40, 512, 168),
}
PAL = C.palette("weaver")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: door recess
    (0.15, 0.15, 0.17),      # 1 iron: latch, hooks
    (0.13, 0.16, 0.18),      # 2 window glass, leaded dark
    PAL["plaster"]["light"], # 3 the pale cloth on the tenter frame
    PAL["brick"]["light"],   # 4 the chimney pot
]


# ------------------------------------------------------------------ walls
def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "stone", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0, FLOOR, (0, sy, 0), ref=2.2, du=1.15, dv=1.1)
        C.panel_wall(B, "plaster", (-HW, sy * HD, 0), (HW, sy * HD, 0), FLOOR, ZH, (0, sy, 0), ref=2.0, du=1.3, dv=1.2)
    for sx in (-1, 1):
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0, FLOOR, (sx, 0, 0), ref=2.2, du=1.0, dv=1.1)
        C.panel_wall(B, "plaster", (sx * HW, -HD, 0), (sx * HW, HD, 0), FLOOR, ZH + 0.001, (sx, 0, 0), ref=2.0, du=1.0, dv=1.2)
        C.panel_wall(B, "plaster", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=2.0, du=HD / 2, top_fn=lambda u: ZH + (HD - abs(-HD + 2 * HD * u)) * PITCH)
    # dressed quoins up the four corners of the stone storey
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i in range(int(FLOOR / 0.4)):
                a, b = (0.46, 0.3) if i % 2 == 0 else (0.3, 0.46)
                B.box("stone", (sx * (HW - a / 2 + 0.03), sy * (HD - b / 2 + 0.03), 0.2 + i * 0.4), (a, b, 0.36), bevel=0.02, edges="all", ref=(0.8, 0.8), jitter=0.005)
    # the timber frame of the upper storey: a sill beam all round, corner posts, a plate, and the gables' rafters and collars
    for sy in (-1, 1):
        y = sy * (HD + 0.04)
        for z, h in ((FLOOR, 0.2), (ZH - 0.08, 0.15)):
            B.box("wood", (0, y, z), (W + 0.3, T, h), bevel=0.012, orient="long", ends=True, ref=1.0)
        for x in (-HW, -HW / 2 - 0.4, HW / 2 + 0.4, HW):
            B.box("wood", (x, y, (FLOOR + ZH) / 2), (0.14, T, ZH - FLOOR), bevel=0.012, orient="long", ends=True, ref=1.0)
    for sx in (-1, 1):
        x = sx * (HW + 0.04)
        for z, h in ((FLOOR, 0.2), (ZH - 0.08, 0.15)):
            B.box("wood", (x, 0, z), (T, D + 0.3, h), bevel=0.012, orient="long", ends=True, ref=1.0)
        for y in (-HD, 0.0, HD):
            B.box("wood", (x, y, (FLOOR + ZH) / 2), (T, 0.14, ZH - FLOOR), bevel=0.012, orient="long", ends=True, ref=1.0)
        for sy in (-1, 1):
            B.beam((x, sy * (HD + 0.03), ZH - 0.05), (x, 0.0, ZA - 0.05), T, 0.14, bevel=0.01)
        B.box("wood", (x, 0, ZH + 0.7), (T, 1.5, 0.12), bevel=0.01, orient="long", ends=True, ref=1.0)


def sash(B, face, u, v, w=0.6, h=0.7, plane=None):
    """A small-paned window on a wall plane: frame, glass, glazing bars and a sill. face: -x +x -y +y."""
    d = plane if plane is not None else (HD if face in ("-y", "+y") else HW)

    def bx(tile, uu, vv, n, wd, t, hh, **kw):
        if face == "-y":
            return B.box(tile, (uu, -(d + n), vv), (wd, t, hh), **kw)
        if face == "+y":
            return B.box(tile, (uu, d + n, vv), (wd, t, hh), **kw)
        if face == "-x":
            return B.box(tile, (-(d + n), uu, vv), (t, wd, hh), **kw)
        return B.box(tile, (d + n, uu, vv), (t, wd, hh), **kw)
    bx("sw2", u, v, 0.0, w - 0.1, 0.04, h - 0.1)
    for s in (-1, 1):
        bx("wood", u + s * (w / 2 - 0.04), v, 0.05, 0.09, 0.1, h, ref=0.6)
        bx("wood", u, v + s * (h / 2 - 0.04), 0.05, w, 0.1, 0.09, ref=0.6)
    bx("wood", u, v, 0.05, 0.05, 0.07, h - 0.1, ref=0.4)
    bx("wood", u, v, 0.05, w - 0.1, 0.07, 0.05, ref=0.4)
    bx("wood", u, v - h / 2 - 0.05, 0.08, w + 0.16, 0.14, 0.07, ref=0.6)


def windows(B):
    for sy in (-1, 1):
        face = "-y" if sy == -1 else "+y"
        for x in (-1.3, 1.3):                                       # two small windows below
            sash(B, face, x, 1.4, w=0.55, h=0.6)
        # the long continuous band of small-paned windows across the upper floor
        z0, z1 = 3.15, 4.35
        x0, x1 = -2.2, 2.2
        B.box("sw2", (0, sy * (HD + 0.012), (z0 + z1) / 2), (x1 - x0, 0.04, z1 - z0))
        for z in (z0, z1):
            B.box("wood", (0, sy * (HD + 0.06), z), (x1 - x0 + 0.2, 0.11, 0.12), bevel=0.01, orient="long", ends=True, ref=1.0)
        n = 16
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            B.box("wood", (x, sy * (HD + 0.06), (z0 + z1) / 2), (0.05, 0.09, z1 - z0), ref=0.4)
        B.box("wood", (0, sy * (HD + 0.07), (z0 + z1) / 2), (x1 - x0, 0.07, 0.04), ref=0.4)
        B.box("wood", (0, sy * (HD + 0.1), z0 - 0.09), (x1 - x0 + 0.3, 0.16, 0.07), ref=0.6)
    # the front gable: a small window each side of the door, a pair upstairs, and one in the peak
    for y in (-1.2, 1.2):
        sash(B, "-x", y, 1.45, w=0.55, h=0.6)
    for y in (-0.42, 0.42):
        sash(B, "-x", y, 3.75, w=0.62, h=0.78)
    sash(B, "-x", 0.0, ZH + 0.85, w=0.5, h=0.5)
    # the back gable: one small window below, one upstairs
    sash(B, "+x", 0.0, 1.45, w=0.55, h=0.6)
    sash(B, "+x", 0.0, 3.75, w=0.62, h=0.78)


def door(B):
    """A plank door centred on the front gable in a timber frame, up one stone step."""
    x = -HW - 0.03
    B.box("sw0", (-HW - 0.005, 0, 1.05), (0.04, 0.96, 2.1))
    for i in range(4):
        B.box("wood", (x, -0.3375 + i * 0.225, 1.03), (0.06, 0.215, 2.02), bevel=0.008, orient="long", ref=1.0)
    for z in (0.5, 1.6):
        B.box("sw1", (x - 0.04, 0, z), (0.02, 0.86, 0.08))
    B.box("sw1", (x - 0.05, 0.33, 1.0), (0.03, 0.05, 0.16))
    for sy in (-1, 1):
        B.box("wood", (x + 0.01, sy * 0.54, 1.12), (0.13, 0.14, 2.25), bevel=0.012, orient="long", ends=True, ref=1.0)
    B.box("wood", (x + 0.01, 0, 2.24), (0.13, 1.3, 0.15), bevel=0.012, orient="long", ends=True, ref=1.0)
    B.box("stone", (-HW - 0.38, 0, 0.09), (0.7, 1.4, 0.18), bevel=0.025, edges="vtop", ref=0.8, jitter=0.004)       # the one stone step


# ------------------------------------------------------------------ roof and chimney
def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "tile", s, -XR, XR, ROOF_HW, ZE, PITCH, TILE_T, 3.0, under="wood")
    n = int(2 * XR / 0.3)
    for i in range(n):
        xa, xb = -XR + 2 * XR * i / n, -XR + 2 * XR * (i + 1) / n
        r = 0.13 if i % 2 else 0.125
        C.frustum(B, "tile", (xa, 0, ZR + 0.04), (xb + 0.01, 0, ZR + 0.04), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):
        x = sx * (XR + 0.01)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.07), ZE - 0.1 - 0.07 * PITCH), (x, 0.0, ZR + 0.06), 0.06, 0.15, bevel=0.008)
    for sy in (-1, 1):
        for x in np.linspace(-HW + 0.3, HW - 0.3, 6):
            B.box("wood", (x, sy * (ROOF_HW - 0.1), ZE + 0.02), (0.08, 0.3, 0.09), ref=0.5)


SMOKE = None


def chimney(B):
    """One red-brick stack with a pot at the back gable's peak, flush with the gable face, standing above the ridge."""
    global SMOKE
    x0, x1 = HW - 0.6, HW + 0.05
    z0 = ZH + 0.5
    for fx in (x0, x1):
        C.panel_wall(B, "brick", (fx, -0.4, 0), (fx, 0.4, 0), z0, STACK_TOP, (1 if fx == x1 else -1, 0, 0), ref=1.6, du=0.8, dv=1.2, row=BRICK_ROW)
    for sy in (-1, 1):
        C.panel_wall(B, "brick", (x0, sy * 0.4, 0), (x1, sy * 0.4, 0), z0, STACK_TOP, (0, sy, 0), ref=1.6, du=0.65, dv=1.2, row=BRICK_ROW)
    cx = (x0 + x1) / 2
    B.box("stone", (cx, 0, STACK_TOP - 0.08), (x1 - x0 + 0.16, 0.96, 0.08), ref=0.8)
    B.box("stone", (cx, 0, STACK_TOP + 0.02), (x1 - x0 + 0.1, 0.9, 0.1), ref=0.8)
    C.frustum(B, "sw4", (cx, 0, STACK_TOP + 0.07), (cx, 0, STACK_TOP + 0.34), 0.15, 0.12, n=8, smooth=True)
    C.frustum(B, "sw4", (cx, 0, STACK_TOP + 0.34), (cx, 0, STACK_TOP + 0.48), 0.12, 0.17, n=8, smooth=True)
    B.box("sw0", (cx, 0, STACK_TOP + 0.49), (0.2, 0.2, 0.02))
    SMOKE = Vector((cx, 0.0, STACK_TOP + 0.6))


# ------------------------------------------------------------------ the tenter frame
def tenter(B):
    """A tenter frame beside the right long side: two end frames of paired posts and a crossbar, rails between them, and a length of
    pale cloth hooked to them."""
    yo = -(HD + 1.65)
    xs = (-2.3, 2.3)
    zt, zl = 1.65, 1.1
    for x in xs:
        for dy in (-0.45, 0.45):
            B.box("wood", (x, yo + dy, 0.8), (0.12, 0.12, 1.6), bevel=0.01, orient="long", ends=True, ref=0.8)
            B.beam((x, yo + dy * 1.9, 0.0), (x, yo + dy * 0.9, 0.55), 0.07, 0.07, bevel=0.0)               # a splayed foot
        B.box("wood", (x, yo, zt), (0.12, 1.1, 0.12), bevel=0.01, orient="long", ends=True, ref=0.8)
        B.box("wood", (x, yo, zl), (0.1, 1.0, 0.1), bevel=0.01, orient="long", ends=True, ref=0.8)
    for z in (zt, zl):
        B.box("wood", (0, yo, z + 0.08), (4.7, 0.07, 0.07), bevel=0.008, orient="long", ends=True, ref=1.0)
    n = 18
    pts = [Vector((-2.3 + 4.6 * i / n, yo, zt + 0.02 - 0.03 * math.sin(math.pi * i / n))) for i in range(n + 1)]
    for a, b in zip(pts, pts[1:]):                                                                                # the cloth, a strip a panel
        B.assign([B.quad([B.bm.verts.new(a), B.bm.verts.new(b), B.bm.verts.new(b - Vector((0, 0, zt - zl - 0.05))), B.bm.verts.new(a - Vector((0, 0, zt - zl - 0.05)))], (0, -1, 0))], "sw3")
    for i in range(0, n + 1, 2):                                                                                  # the hooks along the rails
        p = pts[i]
        B.box("sw1", (p.x, yo, zt + 0.12), (0.02, 0.02, 0.06))


def ground(B):
    x0, x1, y0, y1 = -HW - 2.8, HW + 2.4, -HD - 3.6, HD + 2.4
    step = 2.0
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    u0, v0, u1, v1 = bh.tile_uv_rect("ground")
    ref = 2.4
    for i in range(nx):
        for j in range(ny):
            xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            ya, yb = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny

            def at(x, y):
                edge = x in (x0, x1) or y in (y0, y1)
                k = rng.uniform(0.0, 0.6) if edge else 0.0
                return Vector((x - math.copysign(k, x - (x0 + x1) / 2) * (x in (x0, x1)), y - math.copysign(k, y - (y0 + y1) / 2) * (y in (y0, y1)), 0.015))
            f = B.quad([B.bm.verts.new(at(xa, ya)), B.bm.verts.new(at(xb, ya)), B.bm.verts.new(at(xb, yb)), B.bm.verts.new(at(xa, yb))], (0, 0, 1))
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, (yb - ya) / ref)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + min(fw, (l.vert.co.x - xa) / ref)) * (u1 - u0), v0 + (ov + min(fh, (l.vert.co.y - ya) / ref)) * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]
    for _ in range(30):
        tx, ty = rng.uniform(x0 + 0.5, x1 - 0.5), rng.uniform(y0 + 0.5, y1 - 0.5)
        if abs(tx) < HW + 0.3 and abs(ty) < HD + 0.3:
            continue
        for k in range(5):
            a = rng.uniform(0, 2 * math.pi)
            lean = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.05, 0.16)
            base = Vector((tx + rng.uniform(-0.05, 0.05), ty + rng.uniform(-0.05, 0.05), 0.012))
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.018
            f = B.quad([B.bm.verts.new(base - side), B.bm.verts.new(base + side), B.bm.verts.new(base + lean + Vector((0, 0, rng.uniform(0.18, 0.34))))], lean + Vector((0, 0, 0.5)))
            for l in f.loops:
                l[B.uv].uv = (u0 + rng.random() * 0.3 * (u1 - u0), v0 + rng.random() * 0.3 * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]


def build():
    B = C.Builder()
    ground(B)
    walls(B)
    windows(B)
    door(B)
    roof(B)
    chimney(B)
    tenter(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("stone", "plaster", "timber", "tile", "brick")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["stone"]:
        damp = (1 - bh._sm(0.0, 1.0, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.4) * (1 - bh._sm(0.1, 0.8, p.z))
        rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.02 * m), rgb[2] * (1 - 0.4 * m))
    elif kd == K["plaster"]:
        rgb = to_dark(rgb, DK["plaster"], 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z * 0.8)), 0.6) + 0.5 * bh._sm(ZH - 0.5, ZH, p.z))
        if p.x > HW - 1.0 and abs(p.y) < 1.2:                                     # soot on the plaster under the stack
            rgb = to_dark(rgb, DK["plaster"], 0.8 * (1 - abs(p.y) / 1.2) * (0.5 + 0.5 * bh.vnoise3(Vector((p.y * 3, 0, p.z * 0.5)), 0.4)))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.25 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.2, 0.9, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.6) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.35 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.5 * m))
        rgb = to_dark(rgb, DK["tile"], 0.4 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
        if p.x > HW - 1.4 and n.z > 0:
            rgb = to_dark(rgb, DK["tile"], 0.9 * bh._sm(HW - 1.4, HW - 0.2, p.x) * (0.5 + 0.5 * bh.vnoise3(Vector((p.x * 3, p.y * 3, 0)), 0.5)))
    elif kd == K["brick"]:
        so = min(1.0, bh._sm(STACK_TOP - 1.6, STACK_TOP, p.z) + 0.3 * bh.vnoise3(p, 0.2))
        k_ = 1 - 0.8 * so
        rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "weaver-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "plaster": lambda h, w: C.swatch_cell("plaster", h, w, PAL["plaster"]["base"]),
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "brick": lambda h, w: C.tex_brick(h, w, PAL["brick"]),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("WEAVER_TRIANGLES", tris)
    print("WEAVER_BYTES", os.path.getsize(out))
    print("WEAVER_OUT", out)


if __name__ == "__main__":
    main()
