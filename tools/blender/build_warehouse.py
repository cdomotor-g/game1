"""The Warehouse (building id "warehouse", model id "warehouse-timber"), built to its look sheet and spec:
docs/art/sheets/warehouse.png and warehouse.md.

    blender --background --python tools/blender/build_warehouse.py -- [--out PATH]

A big plain two-storey storehouse of weathered dark upright timber boards on a low stone plinth, 5.0 m across the gables and
8.4 m long, under a rust-red clay tile gable roof at 37.5 degrees. NO chimney. A wide pair of plank cart doors centred on the
front gable with iron strap hinges and a heavy padlock; above them a smaller plank loading door on the upper floor; above that
a stout hoist beam sticking straight out from the peak of the front gable with an iron pulley block and a rope hanging down.
Long sides: small barred windows, four high on the upper floor and two on the ground floor. The back gable is plain boards with
one small barred window high up. By the cart doors, on bare earth: three crates (one roped) and two barrels.

Slips in the sheet, fixed as the spec says: four barred windows above and two below on each long side, and the hoist beam stands
out of the front gable's peak.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable
is the front (glTF +z). Centred on the hall: `walls` is [gable width, length] = [5.0, 8.4], the built hall's. The hoist and the
second crate are only in the Blender model: a beam out from a wall and a stacked crate overhang the printer's 45 degrees.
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

bh.rng.seed(103)
rng = bh.rng

W, D = 8.4, 5.0
HW, HD = W / 2, D / 2
Z0 = 0.30                           # the boards stand on a low stone plinth
FLOOR = 2.9
ZH = 5.7
PITCH = 0.767                       # 37.5 degrees
EAVE = 0.4
GABLE = 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TILE_T = 0.1
TILE_V = TILE_T * math.sqrt(1 + PITCH ** 2)
ZR = ZA + TILE_V
XR = HW + GABLE
CROWN = 0.022

TILES = {
    "planks": (0, 256, 256, 512),
    "wood": (256, 256, 512, 512),
    "tile": (0, 0, 256, 176),
    "crate": (0, 176, 128, 256),
    "stone": (256, 128, 512, 256),
    "ground": (256, 40, 512, 128),
}
PAL = C.palette("warehouse")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: bars, door recess
    (0.15, 0.15, 0.17),      # 1 iron: hinges, padlock, pulley
    PAL["crate"]["dark"],    # 2 crate shadow
    PAL["crate"]["light"],   # 3 rope
]


# ------------------------------------------------------------------ walls
def walls(B):
    for sx in (-1, 1):
        x = sx * HW
        C.plank_wall(B, "planks", (x, -HD, 0), (x, HD, 0), 17, lambda u: ZH + (HD - abs(-HD + 2 * HD * u)) * PITCH, (sx, 0, 0), z0=Z0, crown=CROWN)
    n = int(W / 0.28)
    C.plank_wall(B, "planks", (-HW, HD, 0), (HW, HD, 0), n, lambda u: ZH, (0, 1, 0), z0=Z0, crown=CROWN)
    C.plank_wall(B, "planks", (HW, -HD, 0), (-HW, -HD, 0), n, lambda u: ZH, (0, -1, 0), z0=Z0, crown=CROWN)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * HW, sy * HD, (Z0 + ZH + 0.06) / 2), (0.24, 0.24, ZH - Z0 + 0.06), bevel=0.02, orient="long", ends=True, ref=1.0)
    for sy in (-1, 1):                                              # the floor rail between the storeys and the eaves plate
        for z, h in ((FLOOR, 0.2), (ZH - 0.1, 0.16)):
            B.box("wood", (0, sy * (HD + 0.05), z), (W + 0.4, 0.1, h), bevel=0.012, orient="long", ends=True, ref=1.0)
    for sx in (-1, 1):
        B.box("wood", (sx * (HW + 0.05), 0, FLOOR), (0.1, D + 0.4, 0.2), bevel=0.012, orient="long", ends=True, ref=1.0)
    # the low stone plinth all round
    h = Z0 + 0.03
    for sy in (-1, 1):
        B.box("stone", (0, sy * (HD + 0.05), h / 2), (W + 0.3, 0.3, h), bevel=0.03, edges="vtop", ref=(2.6, 0.5), jitter=0.004)
    for sx in (-1, 1):
        B.box("stone", (sx * (HW + 0.05), 0, h / 2), (0.3, D - 0.2, h), bevel=0.03, edges="vtop", ref=(2.0, 0.5), jitter=0.004)


def bx(face, tile, u, v, n, w, t, h, B, **kw):
    """A box on a wall: `u` along the wall, `v` height, `n` out from the wall plane; w wide, t thick, h tall. face: -x, +x, -y, +y."""
    if face in ("-y", "+y"):
        sy = -1 if face == "-y" else 1
        return B.box(tile, (u, sy * (HD + n), v), (w, t, h), **kw)
    sx = -1 if face == "-x" else 1
    return B.box(tile, (sx * (HW + n), u, v), (t, w, h), **kw)


def barred(B, face, u, v, w=0.56, h=0.5):
    """A small barred window: a dark opening, four iron bars and a timber frame."""
    bx(face, "sw0", u, v, 0.0, w, 0.05, h, B)
    for i in range(4):
        bx(face, "sw1", u + (i - 1.5) * w / 4, v, 0.03, 0.03, 0.03, h, B)
    for sx in (-1, 1):
        bx(face, "wood", u + sx * (w / 2 + 0.05), v, 0.04, 0.1, 0.09, h + 0.2, B, bevel=0.008, orient="long", ref=0.6)
    for sz in (-1, 1):
        bx(face, "wood", u, v + sz * (h / 2 + 0.05), 0.04, w + 0.3, 0.09, 0.1, B, bevel=0.008, orient="long", ref=0.6)


def windows(B):
    for face in ("-y", "+y"):
        for u in (-3.15, -1.05, 1.05, 3.15):
            barred(B, face, u, 4.3)
        for u in (-2.1, 2.1):
            barred(B, face, u, 1.7)
    barred(B, "+x", 0.0, 5.3, w=0.5, h=0.44)


def doors(B):
    """The cart doors, the loading door above them, the hoist beam with its pulley block and rope: all on the -X gable."""
    x = -HW - CROWN - 0.03
    dh, half = 2.7, 1.2
    B.box("sw0", (-HW - 0.005, 0, Z0 + dh / 2), (0.04, 2 * half, dh))
    for sy in (-1, 1):
        for i in range(5):
            y = sy * (0.025 + (i + 0.5) * (half - 0.025) / 5)
            B.box("wood", (x, y, Z0 + dh / 2 - 0.03), (0.06, (half - 0.025) / 5 - 0.012, dh - 0.08), bevel=0.008, orient="long", ref=1.0)
        for z in (0.55, 1.35, 2.2):                              # iron strap hinges, running across each leaf from the hinge side
            B.box("sw1", (x - 0.04, sy * 0.62, Z0 + z), (0.02, 1.0, 0.1))
        B.box("sw1", (x - 0.03, sy * (half + 0.04), Z0 + 1.35), (0.06, 0.07, 2.4))
    for sy in (-1, 1):
        B.box("wood", (x + 0.01, sy * (half + 0.12), Z0 + 1.4), (0.14, 0.16, dh + 0.1), bevel=0.012, orient="long", ends=True)
    B.box("wood", (x + 0.01, 0, Z0 + dh + 0.1), (0.14, 2 * half + 0.5, 0.2), bevel=0.012, orient="long", ends=True)
    B.box("sw1", (x - 0.06, 0, Z0 + 1.15), (0.03, 0.5, 0.08))                                  # the hasp
    B.box("sw1", (x - 0.1, 0, Z0 + 1.0), (0.06, 0.16, 0.2), bevel=0.012)                     # the heavy padlock
    C.frustum(B, "sw1", (x - 0.1, -0.05, Z0 + 1.12), (x - 0.1, 0.05, Z0 + 1.12), 0.05, 0.05, n=8, caps=(False, False))
    # the loading door on the upper floor
    zc = 4.15
    B.box("sw0", (-HW - 0.005, 0, zc), (0.04, 1.0, 1.5))
    for i in range(3):
        B.box("wood", (x, (i - 1) * 0.32, zc), (0.06, 0.31, 1.45), bevel=0.008, orient="long", ref=1.0)
    for z in (-0.45, 0.45):
        B.box("sw1", (x - 0.04, 0, zc + z), (0.02, 0.95, 0.08))
    for sy in (-1, 1):
        B.box("wood", (x + 0.01, sy * 0.6, zc), (0.12, 0.14, 1.7), bevel=0.01, orient="long", ends=True)
    for z in (-0.82, 0.82):
        B.box("wood", (x + 0.01, 0, zc + z), (0.12, 1.34, 0.14), bevel=0.01, orient="long", ends=True)
    B.box("wood", (x + 0.1, 0, zc - 0.9), (0.3, 1.5, 0.08), bevel=0.01, ref=0.6)             # its sill
    # the hoist: a stout beam out of the peak, a strut under it, an iron pulley block and a rope hanging down
    zb = ZA - 0.4
    B.box("wood", (-HW - 0.55, 0, zb), (2.6, 0.22, 0.28), bevel=0.02, orient="long", ends=True, ref=1.0)
    B.beam((-HW - 0.03, 0, zb - 1.5), (-HW - 1.5, 0, zb - 0.14), 0.14, 0.16, bevel=0.012)
    px = -HW - 1.7
    B.box("sw1", (px, 0, zb - 0.28), (0.06, 0.1, 0.3))
    B.box("sw1", (px, 0, zb - 0.55), (0.12, 0.2, 0.28), bevel=0.012)
    C.frustum(B, "sw1", (px, -0.12, zb - 0.55), (px, 0.12, zb - 0.55), 0.13, 0.13, n=12, caps=(True, True))
    B.box("sw1", (px, 0, zb - 0.72), (0.04, 0.04, 0.12))
    B.box("sw3", (px, 0, (zb - 0.7 + 1.5) / 2), (0.05, 0.05, zb - 0.7 - 1.5))              # the rope
    C.sphere(B, "sw3", (px, 0, 1.45), (0.1, 0.1, 0.1), seg=6, rings=4, ref=0.3)
    B.box("sw1", (px, 0, 1.3), (0.05, 0.05, 0.14))


# ------------------------------------------------------------------ roof
def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "tile", s, -XR, XR, ROOF_HW, ZE, PITCH, TILE_T, 3.0, under="planks")
    n = int(2 * XR / 0.3)
    for i in range(n):                                               # round ridge tiles
        xa, xb = -XR + 2 * XR * i / n, -XR + 2 * XR * (i + 1) / n
        r = 0.13 if i % 2 else 0.125
        C.frustum(B, "tile", (xa, 0, ZR + 0.04), (xb + 0.01, 0, ZR + 0.04), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):                                               # bargeboards up the gable edges
        x = sx * (XR + 0.01)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.07), ZE - 0.1 - 0.07 * PITCH), (x, 0.0, ZR + 0.06), 0.06, 0.15, bevel=0.008)
    for sy in (-1, 1):                                               # rafter ends under the eaves
        for x in np.linspace(-HW + 0.3, HW - 0.3, 8):
            B.box("wood", (x, sy * (ROOF_HW - 0.1), ZE + 0.02), (0.08, 0.3, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)


# ------------------------------------------------------------------ the yard: crates and barrels
def crate(B, x, y, z, s, turn, roped=False):
    rot = Matrix.Rotation(turn, 3, "Z")
    B.box("crate", (x, y, z + s / 2), (s, s, s), rotm=rot, bevel=0.02, ref=0.9)
    for dz in (-1, 1):                                               # battens round the top and the foot, and up each corner
        for ax in (0, 1):
            size = (s + 0.05, 0.06, 0.07) if ax == 0 else (0.06, s + 0.05, 0.07)
            off = Vector((0, 0, z + s / 2 + dz * (s / 2 - 0.04)))
            for sg in (-1, 1):
                d = Vector((0, sg * (s / 2 + 0.01), 0)) if ax == 0 else Vector((sg * (s / 2 + 0.01), 0, 0))
                B.box("crate", Vector((x, y, 0)) + off + rot @ d, size, rotm=rot, ref=0.5)
    for dx in (-1, 1):
        for dy in (-1, 1):
            B.box("crate", Vector((x, y, z + s / 2)) + rot @ Vector((dx * (s / 2 + 0.005), dy * (s / 2 + 0.005), 0)), (0.07, 0.07, s), rotm=rot, ref=0.5)
    if roped:                                                        # rope round it twice, knotted
        for dz in (-0.18, 0.18):
            for ax in (0, 1):
                size = (s + 0.06, 0.04, 0.04) if ax == 0 else (0.04, s + 0.06, 0.04)
                for sg in (-1, 1):
                    d = Vector((0, sg * (s / 2 + 0.03), 0)) if ax == 0 else Vector((sg * (s / 2 + 0.03), 0, 0))
                    B.box("sw3", Vector((x, y, z + s / 2 + dz)) + rot @ d, size, rotm=rot)
        C.sphere(B, "sw3", Vector((x, y, z + s / 2)) + rot @ Vector((s / 2 + 0.05, 0, 0)), (0.06, 0.06, 0.06), seg=6, rings=4, ref=0.3)


def barrel(B, x, y):
    """An oak barrel: a bulging belly of two frustums, three iron hoops and a lid."""
    C.frustum(B, "crate", (x, y, 0.0), (x, y, 0.45), 0.3, 0.37, n=12, ref=(1.2, 1.0))
    C.frustum(B, "crate", (x, y, 0.45), (x, y, 0.9), 0.37, 0.3, n=12, ref=(1.2, 1.0))
    for z in (0.1, 0.45, 0.8):
        r = 0.3 + 0.07 * (1 - abs(z - 0.45) / 0.45) + 0.012
        C.frustum(B, "sw1", (x, y, z - 0.025), (x, y, z + 0.025), r, r, n=12, caps=(False, False))
    C.frustum(B, "crate", (x, y, 0.9), (x, y, 0.93), 0.3, 0.28, n=12, ref=0.6)


def yard(B):
    xf = -HW - 0.9
    crate(B, xf, 1.75, 0.0, 0.85, 0.15)                              # the left of the doors, looking at them: crates
    crate(B, xf - 0.2, 0.75, 0.0, 0.75, -0.2, roped=True)
    crate(B, xf - 0.05, 1.7, 0.85, 0.7, 0.4)
    barrel(B, xf - 0.1, -1.65)                                       # the right: two barrels
    barrel(B, xf - 0.55, -2.35)
    # bare earth round the doors, trodden and ragged, with tufts
    x0, x1, y0, y1 = -HW - 3.6, HW + 2.4, -HD - 2.4, HD + 2.4
    step = 2.1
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
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, (yb - ya) / ref * 2)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + min(fw, (l.vert.co.x - xa) / ref)) * (u1 - u0), v0 + (ov + min(fh, (l.vert.co.y - ya) / ref * 2)) * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]
    for _ in range(30):
        tx, ty = rng.uniform(x0 + 0.5, x1 - 0.5), rng.uniform(y0 + 0.5, y1 - 0.5)
        if abs(tx) < HW + 0.3 and abs(ty) < HD + 0.3 or (tx < -HW - 0.2 and tx > -HW - 2.0 and abs(ty) < 3):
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
    yard(B)
    walls(B)
    windows(B)
    doors(B)
    roof(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("timber", "tile", "stone", "crate")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["planks"]:                                   # boards: rising damp at the foot, patchy darker boards, silvered above
        wd = (1 - bh._sm(0.5, 1.8, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["timber"], 0.9 * wd + 0.5 * (1 - bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z * 0.6)), 0.5)))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.4, 1.1, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:                          # the north (modelled +y) slope: moss
            m = max(0.0, bh.vnoise3(p, 0.6) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.35 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.5 * m))
        rgb = to_dark(rgb, DK["tile"], 0.4 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["stone"]:
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.35) * (1 - bh._sm(0.05, 0.4, p.z))
        rgb = to_dark(rgb, DK["stone"], 0.7 * m + 0.25 * bh.vnoise3(p, 0.3))
    elif kd == K["crate"]:
        rgb = to_dark(rgb, DK["crate"], 0.3 * bh.vnoise3(p, 0.2))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "warehouse-timber.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "planks": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"], rot=1),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "crate": lambda h, w: C.swatch_cell("timber", h, w, PAL["crate"]["base"]),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn)
    print("WAREHOUSE_TRIANGLES", tris)
    print("WAREHOUSE_BYTES", os.path.getsize(out))
    print("WAREHOUSE_OUT", out)


if __name__ == "__main__":
    main()
