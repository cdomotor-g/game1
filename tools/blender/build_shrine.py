"""The Shrine (building id "shrine", model id "shrine-canopy"), built to its look sheet and spec:
docs/art/sheets/shrine.png and shrine.md.

    blender --background --python tools/blender/build_shrine.py -- [--out PATH]

An open stone canopy on a base of three stepped courses (5.4, 4.6 and 3.8 m square): four round columns with bases and simple
capitals carry a stepped, hipped roof of stone slabs with a small square finial block on top. Open on all four sides: no door,
no walls, no chimney. Under the canopy a rough standing stone, taller than a person, rounded at the top, rougher and greyer than
the dressed stone. A shallow terracotta bowl and a tied bundle of green stems sit together on the front of the top step, in
front of the stone. A worn earth path leads to the front steps.

Slip in the sheet, fixed as the spec says: the bowl and stems are together on the front of the top step in every view.

Modelled directly in its final frame (no turn): the front steps face glTF +z (Blender -Y). There is no door, so the game fits the
model with `fit` (the top step) and `onto`, as for the well and the market.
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

bh.rng.seed(113)
rng = bh.rng

STEPS = [(5.4, 0.0, 0.28), (4.6, 0.28, 0.56), (3.8, 0.56, 0.84)]      # side, z bottom, z top
TOP = 0.84
COL = 1.35                          # the columns' distance from the centre line
COL_BASE, COL_CAP = 0.98, 3.1
ENT_Z0, ENT_Z1 = 3.42, 3.82         # the architrave ring
ROOF = [(2.2, 3.82, 4.02), (1.75, 4.02, 4.2), (1.3, 4.2, 4.38), (0.9, 4.38, 4.54)]
FINIAL = (0.4, 4.54, 4.84)

TILES = {
    "stone": (0, 256, 256, 512),
    "slab": (256, 256, 512, 512),
    "standing": (0, 0, 256, 256),
    "ground": (256, 128, 512, 256),
    "path": (256, 40, 512, 128),
}
PAL = C.palette("shrine")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: the inside of the bowl
    (0.62, 0.34, 0.22),      # 1 terracotta bowl (no palette entry: judged by eye from the sheet)
    (0.28, 0.38, 0.16),      # 2 green stems
    (0.52, 0.42, 0.26),      # 3 the cord round them
]


def top_grid(B, tile, x0, x1, y0, y1, z, ref=2.4):
    """A flat top of flagstones: panels with their own piece of the tile."""
    nx, ny = max(1, round((x1 - x0) / 1.8)), max(1, round((y1 - y0) / 1.8))
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    for i in range(nx):
        for j in range(ny):
            xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            ya, yb = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            f = B.quad([B.bm.verts.new((xa, ya, z)), B.bm.verts.new((xb, ya, z)), B.bm.verts.new((xb, yb, z)), B.bm.verts.new((xa, yb, z))], (0, 0, 1))
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, (yb - ya) / ref)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + min(fw, (l.vert.co.x - xa) / ref)) * (u1 - u0), v0 + (ov + min(fh, (l.vert.co.y - ya) / ref)) * (v1 - v0))
            f[B.kind] = bh.KIND[tile]


def slab_block(B, half, z0, z1, tile="slab", ref=2.2, courses=True):
    """A square block of stone (a step, a tier of the roof): its four sides in panels, its top in flagstones, its foot closed."""
    for (p0, p1, want) in (((-half, -half), (half, -half), (0, -1, 0)), ((half, -half), (half, half), (1, 0, 0)), ((half, half), (-half, half), (0, 1, 0)), ((-half, half), (-half, -half), (-1, 0, 0))):
        C.panel_wall(B, tile, (p0[0], p0[1], 0), (p1[0], p1[1], 0), z0, z1, want, ref=ref, du=1.3, dv=0.4 if courses else 0.5)
    top_grid(B, tile, -half, half, -half, half, z1)
    B.assign([B.quad([B.bm.verts.new((-half, -half, z0)), B.bm.verts.new((half, -half, z0)), B.bm.verts.new((half, half, z0)), B.bm.verts.new((-half, half, z0))], (0, 0, -1))], tile, ref=2.0)


def base_and_canopy(B):
    for side, z0, z1 in STEPS:
        slab_block(B, side / 2, z0, z1, tile="slab", ref=2.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * COL, sy * COL
            C.frustum(B, "stone", (x, y, TOP), (x, y, COL_BASE), 0.36, 0.31, n=10, ref=(1.0, 0.3), smooth=False)                   # base
            C.frustum(B, "stone", (x, y, COL_BASE), (x, y, COL_CAP), 0.265, 0.225, n=12, ref=(1.4, 2.4), smooth=True)              # shaft
            C.frustum(B, "stone", (x, y, COL_CAP), (x, y, COL_CAP + 0.2), 0.225, 0.34, n=12, ref=(1.0, 0.3), smooth=True)          # capital
            B.box("stone", (x, y, COL_CAP + 0.25), (0.74, 0.74, 0.1), bevel=0.015, edges="vtop", ref=0.8)                           # abacus
    # the architrave: four beams carried by the columns, with a projecting cornice
    span = 2 * COL + 0.74
    for sy in (-1, 1):
        B.box("stone", (0, sy * COL, (ENT_Z0 + ENT_Z1) / 2), (span, 0.5, ENT_Z1 - ENT_Z0), bevel=0.02, orient="long", ref=(2.4, 0.6))
    for sx in (-1, 1):
        B.box("stone", (sx * COL, 0, (ENT_Z0 + ENT_Z1) / 2), (0.5, span, ENT_Z1 - ENT_Z0), bevel=0.02, orient="long", ref=(2.4, 0.6))
    # the hipped roof of stone slabs, stepped, and the square finial
    for half, z0, z1 in ROOF:
        slab_block(B, half, z0, z1, tile="slab", ref=2.0)
    half, z0, z1 = FINIAL
    B.box("slab", (0, 0, (z0 + z1) / 2), (half, half, z1 - z0), bevel=0.02, ref=0.6)


def standing_stone(B):
    """A rough standing stone, taller than a person, rounded at the top, lumpy and greyer than the dressed stone."""
    H, base_r = 2.05, (0.62, 0.42)
    nsides, nrings = 11, 8
    rings = []
    for k in range(nrings):
        t = k / (nrings - 1) * 0.97
        prof = math.sqrt(max(0.0, 1 - t ** 3.2)) * (1 - 0.18 * t)
        z = TOP - 0.18 + (H + 0.18) * t
        ring = []
        for i in range(nsides):
            a = 2 * math.pi * i / nsides + 0.2 * t
            j = 1 + rng.uniform(-0.13, 0.13)
            ring.append(B.bm.verts.new((math.cos(a) * base_r[0] * prof * j + 0.05 * t, math.sin(a) * base_r[1] * prof * j, z)))
        rings.append(ring)
    for f in B.bm.faces:
        f[B.done] = 1
    for k in range(nrings - 1):
        for i in range(nsides):
            j = (i + 1) % nsides
            mid = (rings[k][i].co + rings[k][j].co) / 2
            B.quad([rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]], Vector((mid.x, mid.y, 0.15)))
    B.quad(rings[-1], (0, 0, 1))
    faces = [f for f in B.bm.faces if not f[B.done]]
    B.assign(faces, "standing", ref=(1.3, 2.0))


def offerings(B):
    """A shallow terracotta bowl and a tied bundle of green stems together on the front of the top step, in front of the stone."""
    bx_, by_ = -0.32, -1.05
    C.frustum(B, "sw1", (bx_, by_, TOP), (bx_, by_, TOP + 0.04), 0.1, 0.12, n=12)
    C.frustum(B, "sw1", (bx_, by_, TOP + 0.04), (bx_, by_, TOP + 0.1), 0.12, 0.19, n=12, caps=(False, False))
    C.frustum(B, "sw0", (bx_, by_, TOP + 0.085), (bx_, by_, TOP + 0.09), 0.175, 0.175, n=12, caps=(False, True))
    sx_, sy_ = 0.28, -1.08
    for i in range(11):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.0, 0.05)
        foot = Vector((sx_ + math.cos(a) * r * 0.5, sy_ + math.sin(a) * r * 0.5, TOP + 0.01))
        tip = Vector((sx_ + math.cos(a) * 0.16 + rng.uniform(-0.04, 0.04) + 0.1, sy_ + math.sin(a) * 0.12 + 0.02, TOP + 0.3 + rng.uniform(0, 0.12)))
        B.beam(foot, tip, 0.014, 0.022, tile="sw2", bevel=0.0)
    C.frustum(B, "sw3", (sx_ + 0.03, sy_, TOP + 0.09), (sx_ + 0.03, sy_, TOP + 0.12), 0.05, 0.05, n=8, caps=(False, False))


def ground(B):
    x0, x1, y0, y1 = -4.0, 4.0, -7.2, 4.0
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
                k = rng.uniform(0.0, 0.7) if edge else 0.0
                return Vector((x - math.copysign(k, x - (x0 + x1) / 2) * (x in (x0, x1)), y - math.copysign(k, y - (y0 + y1) / 2) * (y in (y0, y1)), 0.012))
            f = B.quad([B.bm.verts.new(at(xa, ya)), B.bm.verts.new(at(xb, ya)), B.bm.verts.new(at(xb, yb)), B.bm.verts.new(at(xa, yb))], (0, 0, 1))
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, (yb - ya) / ref * 2)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + min(fw, (l.vert.co.x - xa) / ref)) * (u1 - u0), v0 + (ov + min(fh, (l.vert.co.y - ya) / ref * 2)) * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]
    # the worn earth path from the front steps out toward the viewer, a little ragged
    pu0, pv0, pu1, pv1 = bh.tile_uv_rect("path")
    ys = np.linspace(-2.7, -7.0, 6)
    for a, b in zip(ys, ys[1:]):
        wa, wb = 0.85 + rng.uniform(-0.15, 0.15) + (abs(a) - 2.7) * 0.09, 0.85 + rng.uniform(-0.15, 0.15) + (abs(b) - 2.7) * 0.09
        xo = rng.uniform(-0.15, 0.15)
        f = B.quad([B.bm.verts.new((-wa + xo, a, 0.02)), B.bm.verts.new((wa + xo, a, 0.02)), B.bm.verts.new((wb + xo, b, 0.02)), B.bm.verts.new((-wb + xo, b, 0.02))], (0, 0, 1))
        ou, ov = rng.random() * 0.4, rng.random() * 0.4
        for l in f.loops:
            l[B.uv].uv = (pu0 + (ou + (l.vert.co.x + 2) / 4 * 0.5) * (pu1 - pu0), pv0 + (ov + abs(l.vert.co.y) / 8 * 0.5) * (pv1 - pv0))
        f[B.kind] = bh.KIND["path"]
    for _ in range(34):                                              # tufts at the edges of the steps and the path
        tx, ty = rng.uniform(-3.8, 3.8), rng.uniform(-6.5, 3.6)
        if abs(tx) < 2.9 and abs(ty) < 2.9:
            continue
        if abs(tx) < 1.0 and ty < -2.7:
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
    base_and_canopy(B)
    standing_stone(B)
    offerings(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("stone", "slab", "standing")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def lichen(p, rgb, k):
    """Pale green-grey lichen in patches on the slabs and the steps."""
    m = max(0.0, bh.vnoise3(p, 0.35) * 1.5 - 0.62) * k
    return (rgb[0] * (1 - 0.08 * m * 2), rgb[1] * (1 + 0.05 * m * 2), rgb[2] * (1 - 0.3 * m * 2))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["stone"]:
        damp = (1 - bh._sm(0.0, 1.2, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.6 * damp + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.6))
        rgb = lichen(p, rgb, 1.0 if p.z < 1.0 else 0.4)
        if p.z > 0.95 and p.y > 0 and n.z > 0.2:
            rgb = lichen(p + Vector((3, 0, 0)), rgb, 1.2)
    elif kd == K["slab"]:
        rgb = to_dark(rgb, DK["slab"], 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        rgb = lichen(p, rgb, 1.0 if n.z > 0.2 else 0.5)
        if p.y > 0 and n.z > 0.2:                                      # the north (+y) side of the roof: moss
            m = max(0.0, bh.vnoise3(p, 0.6) * 1.5 - 0.55)
            rgb = (rgb[0] * (1 - 0.25 * m), rgb[1] * (1 + 0.05 * m), rgb[2] * (1 - 0.4 * m))
    elif kd == K["standing"]:
        rgb = to_dark(rgb, DK["standing"], 0.5 * bh.vnoise3(Vector((p.x * 3, p.y * 3, p.z * 2)), 0.3) + 0.4 * (1 - bh._sm(0.8, 1.6, p.z)))
        rgb = lichen(p, rgb, 0.8)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "shrine-canopy.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "slab": lambda h, w: C.tex_slabs(h, w, PAL["slab"]),
        "standing": lambda h, w: C.swatch_cell("stone", h, w, PAL["standing"]["base"], mask=C.structure(C.tex_paving(h, w), 0.6, 1.3)),
        "ground": lambda h, w: C.tint(C.tex_grass(h, w, PAL["ground"]), PAL["ground"]["base"]),
        "path": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["light"]),
    })
    B = build()

    def weather_only(b):
        C.weather(b, extra, ground=0.3)
    tris = C.export(B, out, arr, weather_only)
    print("SHRINE_TRIANGLES", tris)
    print("SHRINE_BYTES", os.path.getsize(out))
    print("SHRINE_OUT", out)


if __name__ == "__main__":
    main()
