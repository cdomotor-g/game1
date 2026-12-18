"""The Watchtower (building id "watchtower", model id "watchtower-stone"), built to its look sheet and spec:
docs/art/sheets/watchtower.png and watchtower.md.

    blender --background --python tools/blender/build_watchtower.py -- [--out PATH]

A square tower of grey rubble stone, four storeys (12 m), 4.0 m square at the foot tapering to 3.36 m at the top, dressed stone
quoins at every corner. A crenellated parapet with square merlons; inside it an open timber bell frame under a small red tile
pyramid roof, a bronze bell hanging in it. A round-arched studded plank door centred on the front up two stone steps. Front: one
arrow slit on each of the two middle storeys, in a line above the door; a red-brown shuttered window on the top storey. Right side:
slits climbing in a staggered diagonal (the stair inside) and a shuttered top window; the left side mirrors it. Back: one slit on
each storey below the top (the ground floor too: no door there) and a shuttered top window.

Modelled directly in its final frame (no turn): the door faces glTF +z (Blender -Y). A single hex tile: everything stands inside
a 2.9 m radius, and there is no ground patch beyond the steps.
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

bh.rng.seed(131)
rng = bh.rng

H = 12.0
HALF0, HALF1 = 2.0, 1.68             # half width at the foot and at the top


def half(z):
    return HALF0 - (HALF0 - HALF1) * z / H


TILES = {
    "stone": (0, 256, 256, 512),
    "dressed": (256, 256, 512, 512),
    "tile": (0, 0, 256, 256),
    "wood": (256, 128, 512, 256),
    "shutter": (256, 40, 512, 128),
    "ground": (128, 128, 256, 256),
}
PAL = C.palette("watchtower")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: arrow slits, door recess
    (0.15, 0.15, 0.17),      # 1 iron: studs, hinges
    (0.45, 0.30, 0.12),      # 2 bronze: the bell (no palette entry: judged by eye from the sheet)
]


# ------------------------------------------------------------------ the tapered walls
def tapered_face(B, face, ncols=3, nrows=10, tile="stone", ref=2.2):
    """One face of the tower, slightly leaning in: panels, each with its own piece of the tile at a true scale."""
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)

    def P(u, z):
        d = half(z)
        s = u * d
        return {"F": Vector((s, -d, z)), "B": Vector((-s, d, z)), "R": Vector((d, s, z)), "L": Vector((-d, -s, z))}[face]
    n = {"F": (0, -1, 0), "B": (0, 1, 0), "R": (1, 0, 0), "L": (-1, 0, 0)}[face]
    for i in range(ncols):
        ua, ub = -1 + 2 * i / ncols, -1 + 2 * (i + 1) / ncols
        for j in range(nrows):
            za, zb = H * j / nrows, H * (j + 1) / nrows
            f = B.quad([B.bm.verts.new(P(ua, za)), B.bm.verts.new(P(ub, za)), B.bm.verts.new(P(ub, zb)), B.bm.verts.new(P(ua, zb))], n)
            wd, ht = (P(ub, za) - P(ua, za)).length, zb - za
            fw, fh = min(1.0, wd / ref), min(1.0, ht / ref)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                lu = (l.vert.co - P(ua, za)).dot((P(ub, za) - P(ua, za)).normalized())
                lv = l.vert.co.z - za
                l[B.uv].uv = (u0 + (ou + min(fw, max(0.0, lu / ref))) * (u1 - u0), v0 + (ov + min(fh, max(0.0, lv / ref))) * (v1 - v0))
            f[B.kind] = bh.KIND[tile]


def at(face, u, z, n=0.0):
    """A point on a face at height z, `u` along it (to the right as you look at it) and `n` out from the wall."""
    d = half(z) + n
    return {"F": Vector((u, -d, z)), "B": Vector((-u, d, z)), "R": Vector((d, u, z)), "L": Vector((-d, -u, z))}[face]


def fbox(B, face, tile, u, z, n, w, t, h, **kw):
    """A box standing on a face: w wide along the wall, t thick out of it, h tall."""
    c = at(face, u, z, n)
    size = (w, t, h) if face in ("F", "B") else (t, w, h)
    return B.box(tile, c, size, **kw)


def walls(B):
    for face in "FBRL":
        tapered_face(B, face)
    # dressed quoins at the four corners, long and short in turn, up the whole height
    for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        for i in range(int(H / 0.46)):
            z = 0.23 + i * 0.46
            d = half(z)
            a, b = (0.55, 0.3) if i % 2 == 0 else (0.3, 0.55)
            B.box("dressed", (sx * (d - a / 2 + 0.04), sy * (d - b / 2 + 0.04), z), (a, b, 0.42), ref=(0.8, 0.8), jitter=0.005)
    # the stringcourse under the parapet, and the parapet itself: a low wall with square merlons round it
    d = half(H)
    for sy in (-1, 1):
        B.box("dressed", (0, sy * (d + 0.06), H + 0.12), (2 * d + 0.4, 0.2, 0.25), bevel=0.015, orient="long", ref=(2.4, 0.4))
    for sx in (-1, 1):
        B.box("dressed", (sx * (d + 0.06), 0, H + 0.12), (0.2, 2 * d + 0.4, 0.25), bevel=0.015, orient="long", ref=(2.4, 0.4))
    pw = d + 0.1
    for sy in (-1, 1):
        B.box("stone", (0, sy * (pw - 0.17), H + 0.55), (2 * pw, 0.34, 0.6), bevel=0.01, orient="long", ref=(2.2, 0.8))
    for sx in (-1, 1):
        B.box("stone", (sx * (pw - 0.17), 0, H + 0.55), (0.34, 2 * pw - 0.68, 0.6), bevel=0.01, orient="long", ref=(2.2, 0.8))
    for sy in (-1, 1):                                         # the merlons: four a side, a taller one at each corner
        for u in (-1.05, -0.35, 0.35, 1.05):
            B.box("dressed", (u, sy * (pw - 0.17), H + 1.1), (0.46, 0.34, 0.55), bevel=0.01, ref=0.7)
    for sx in (-1, 1):
        for u in (-0.7, 0.0, 0.7):
            B.box("dressed", (sx * (pw - 0.17), u, H + 1.1), (0.34, 0.46, 0.55), bevel=0.01, ref=0.7)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("dressed", (sx * (pw - 0.25), sy * (pw - 0.25), H + 1.12), (0.5, 0.5, 0.6), bevel=0.012, ref=0.7)
    # the roof of the stair-top: a flat walk inside the parapet
    B.assign([B.quad([B.bm.verts.new((-d, -d, H + 0.25)), B.bm.verts.new((d, -d, H + 0.25)), B.bm.verts.new((d, d, H + 0.25)), B.bm.verts.new((-d, d, H + 0.25))], (0, 0, 1))], "dressed", ref=3.0)


# ------------------------------------------------------------------ openings
def slit(B, face, u, z):
    """An arrow slit: a dark pointed-head opening in a dressed stone surround."""
    fbox(B, face, "dressed", u, z, 0.03, 0.34, 0.07, 0.98, bevel=0.012, ref=0.6)
    fbox(B, face, "sw0", u, z - 0.04, 0.075, 0.13, 0.03, 0.78)
    fbox(B, face, "sw0", u, z + 0.4, 0.075, 0.07, 0.03, 0.14)


def shuttered(B, face, u, z):
    """A shuttered window on the top storey: a dressed surround, a dark opening, two red-brown shutters closed over it."""
    fbox(B, face, "dressed", u, z, 0.03, 1.05, 0.08, 1.15, bevel=0.012, ref=0.8)
    fbox(B, face, "sw0", u, z, 0.075, 0.82, 0.03, 0.92)
    for s in (-1, 1):
        fbox(B, face, "shutter", u + s * 0.205, z, 0.115, 0.4, 0.05, 0.88, bevel=0.006, orient="long", ref=0.8)
        for dz in (-0.3, 0.3):
            fbox(B, face, "sw1", u + s * 0.205, z + dz, 0.15, 0.4, 0.015, 0.06)
    fbox(B, face, "dressed", u, z - 0.62, 0.1, 1.25, 0.16, 0.08, bevel=0.01, ref=0.8)


def door(B):
    """A round-arched studded plank door, centred on the front, up two stone steps, in an arch of dressed voussoirs."""
    z0, w, straight = 0.0, 1.12, 1.75
    r = w / 2
    d = half(0) + 0.0
    B.box("sw0", (0, -d + 0.02, 1.3), (w, 0.1, 2.6))
    n = 6
    for i in range(n):
        u = -r + (i + 0.5) * w / n
        hgt = straight + math.sqrt(max(0.0, r * r - u * u)) - 0.04
        B.box("wood", (u, -d - 0.02, hgt / 2), (w / n - 0.01, 0.07, hgt), bevel=0.008, orient="long", ref=1.0)
    for zz in (0.55, 1.45):                                   # iron straps and studs
        B.box("sw1", (0, -d - 0.07, zz), (w - 0.05, 0.02, 0.09))
        for k in range(6):
            B.box("sw1", (-r + 0.12 + k * (w - 0.24) / 5, -d - 0.085, zz), (0.05, 0.03, 0.05))
    B.box("sw1", (0.3, -d - 0.09, 1.0), (0.07, 0.03, 0.14))
    for s in (-1, 1):                                         # jambs, and an arch of voussoirs
        B.box("dressed", (s * (r + 0.16), -d - 0.04, straight / 2 + 0.05), (0.3, 0.2, straight + 0.1), bevel=0.015, orient="long", ref=(1.0, 1.0))
    m = 11
    for i in range(m):
        a = math.pi * (i + 0.5) / m
        c = Vector((-math.cos(a) * (r + 0.16), -d - 0.04, straight + math.sin(a) * (r + 0.16)))
        B.box("dressed", c, (0.3, 0.2, 0.3), rotm=Matrix.Rotation(a - math.pi / 2, 3, "Y"), ref=0.6)
    for k, (depth, hgt, wd) in enumerate(((0.45, 0.30, 1.4), (0.9, 0.15, 1.75))):      # two stone steps
        B.box("dressed", (0, -d - depth / 2 + 0.0, hgt / 2), (wd, depth, hgt), bevel=0.02, edges="vtop", ref=0.8, jitter=0.004)


def openings(B):
    door(B)
    slit(B, "F", 0.0, 4.6)                                     # the front: two slits above the door, a shuttered top window
    slit(B, "F", 0.0, 7.6)
    shuttered(B, "F", 0.0, 10.4)
    for face, sgn in (("R", 1), ("L", -1)):                    # the sides: slits climbing in a diagonal, mirrored, and a top window
        for i, (u, z) in enumerate(((-0.95, 1.9), (-0.32, 4.3), (0.32, 6.7), (0.95, 9.1))):
            slit(B, face, u if face == "R" else -u, z)
        shuttered(B, face, 0.0, 10.4)
    for z in (1.8, 4.6, 7.6):                                  # the back: a slit on each storey below the top, the ground floor too
        slit(B, "B", 0.0, z)
    shuttered(B, "B", 0.0, 10.4)


# ------------------------------------------------------------------ the bell frame and its roof
BF_BASE = H + 0.25
BF_H = 2.1
POST = 0.72
BELL_Z = BF_BASE + 1.45


def tile_tri(B, a, b, c, n, ref=3.4):
    f = B.quad([B.bm.verts.new(a), B.bm.verts.new(b), B.bm.verts.new(c)], n)
    u0, v0, u1, v1 = bh.tile_uv_rect("tile")
    e = (b - a).normalized()
    up = ((a + b) / 2 - c).normalized() * -1
    ou, ov = rng.random() * 0.3, rng.random() * 0.3
    for l in f.loops:
        q = l.vert.co - a
        l[B.uv].uv = (u0 + (ou + min(0.95, max(0.0, q.dot(e) / ref))) * (u1 - u0), v0 + (ov + min(0.95, max(0.0, q.dot(up) / ref))) * (v1 - v0))
    f[B.kind] = bh.KIND["tile"]
    return f


def bell_frame(B):
    """An open timber bell frame inside the parapet: four posts, a plate, braces, a yoke, a bronze bell, a tiled pyramid roof."""
    top = BF_BASE + BF_H
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * POST, sy * POST, (BF_BASE + top) / 2), (0.16, 0.16, BF_H), bevel=0.012, orient="long", ends=True, ref=1.0)
    for sy in (-1, 1):
        B.box("wood", (0, sy * POST, top + 0.07), (2 * POST + 0.3, 0.16, 0.14), bevel=0.01, orient="long", ends=True, ref=1.0)
        B.box("wood", (0, sy * POST, BF_BASE + 0.25), (2 * POST, 0.12, 0.12), bevel=0.01, orient="long", ref=0.8)
    for sx in (-1, 1):
        B.box("wood", (sx * POST, 0, top + 0.07), (0.16, 2 * POST + 0.3, 0.14), bevel=0.01, orient="long", ends=True, ref=1.0)
        B.box("wood", (sx * POST, 0, BF_BASE + 0.25), (0.12, 2 * POST, 0.12), bevel=0.01, orient="long", ref=0.8)
    for sx in (-1, 1):                                          # braces from the posts up to the plate, front and back and sides
        for sy in (-1, 1):
            B.beam((sx * POST, sy * POST, top - 0.8), (sx * (POST - 0.4), sy * POST, top), 0.1, 0.1, bevel=0.0)
            B.beam((sx * POST, sy * POST, top - 0.8), (sx * POST, sy * (POST - 0.4), top), 0.1, 0.1, bevel=0.0)
    # the bell: hung from a yoke across the frame, with a clapper
    B.box("wood", (0, 0, top - 0.2), (2 * POST, 0.14, 0.14), bevel=0.01, orient="long", ends=True, ref=1.0)
    B.box("sw1", (0, 0, top - 0.34), (0.06, 0.06, 0.16))
    C.frustum(B, "sw2", (0, 0, BELL_Z - 0.55), (0, 0, BELL_Z + 0.2), 0.34, 0.14, n=12, smooth=True)
    C.frustum(B, "sw2", (0, 0, BELL_Z + 0.2), (0, 0, BELL_Z + 0.3), 0.14, 0.1, n=12, smooth=True)
    C.sphere(B, "sw1", (0, 0, BELL_Z - 0.5), (0.07, 0.07, 0.07), seg=6, rings=4, ref=0.3)
    # the tiled pyramid roof, a small overhang, on a plate
    he = POST + 0.55
    zb = top + 0.14
    apex = Vector((0, 0, zb + he * 0.9))
    tv = 0.08
    corners = [(-he, -he), (he, -he), (he, he), (-he, he)]
    for i in range(4):
        (ax, ay), (bx_, by) = corners[i], corners[(i + 1) % 4]
        a, b = Vector((ax, ay, zb)), Vector((bx_, by, zb))
        mid = (a + b) / 2
        out = Vector((mid.x, mid.y, 0)).normalized()
        n_out = (out * 0.9 + Vector((0, 0, 1))).normalized()
        sh = Vector((0, 0, tv))
        tile_tri(B, a + sh, b + sh, apex + sh, n_out)
        B.assign([B.quad([B.bm.verts.new(a), B.bm.verts.new(b), B.bm.verts.new(apex)], -n_out)], "wood", ref=2.0)
        B.assign([B.quad([B.bm.verts.new(a), B.bm.verts.new(b), B.bm.verts.new(b + sh), B.bm.verts.new(a + sh)], out)], "tile", ref=2.0)
        B.beam(a + sh * 1.1, apex + sh * 1.1, 0.07, 0.1, tile="tile", bevel=0.0)
    B.box("tile", apex + Vector((0, 0, 0.12)), (0.16, 0.16, 0.24), bevel=0.02, ref=0.5)
    return apex


def ground(B):
    """A small ragged patch of trodden earth under the steps, inside the hex (no more than 2.9 m from the centre), with tufts."""
    u0, v0, u1, v1 = bh.tile_uv_rect("ground")
    n = 20
    ring = [Vector((math.cos(2 * math.pi * i / n) * (2.65 + rng.uniform(-0.2, 0.25)), math.sin(2 * math.pi * i / n) * (2.65 + rng.uniform(-0.2, 0.25)), 0.015)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        f = B.quad([B.bm.verts.new((0, 0, 0.015)), B.bm.verts.new(ring[i]), B.bm.verts.new(ring[j])], (0, 0, 1))
        for l in f.loops:
            l[B.uv].uv = (u0 + (0.1 + (l.vert.co.x + 3) / 6 * 0.8) * (u1 - u0), v0 + (0.1 + (l.vert.co.y + 3) / 6 * 0.8) * (v1 - v0))
        f[B.kind] = bh.KIND["ground"]
    for _ in range(24):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(2.2, 2.8)
        tx, ty = math.cos(a) * rr, math.sin(a) * rr
        for k in range(4):
            aa = rng.uniform(0, 2 * math.pi)
            lean = Vector((math.cos(aa), math.sin(aa), 0)) * rng.uniform(0.05, 0.14)
            base = Vector((tx + rng.uniform(-0.05, 0.05), ty + rng.uniform(-0.05, 0.05), 0.012))
            side = Vector((-math.sin(aa), math.cos(aa), 0)) * 0.018
            f = B.quad([B.bm.verts.new(base - side), B.bm.verts.new(base + side), B.bm.verts.new(base + lean + Vector((0, 0, rng.uniform(0.16, 0.3))))], lean + Vector((0, 0, 0.5)))
            for l in f.loops:
                l[B.uv].uv = (u0 + rng.random() * 0.3 * (u1 - u0), v0 + rng.random() * 0.3 * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]


def build():
    B = C.Builder()
    ground(B)
    walls(B)
    openings(B)
    bell_frame(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("stone", "dressed", "tile", "timber")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def lichen(p, rgb, k):
    m = max(0.0, bh.vnoise3(p, 0.3) * 1.5 - 0.6) * k
    return (rgb[0] * (1 - 0.12 * m * 2), rgb[1] * (1 + 0.04 * m * 2), rgb[2] * (1 - 0.3 * m * 2))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd in (K["stone"], K["dressed"]):
        key = "stone" if kd == K["stone"] else "dressed"
        damp = (1 - bh._sm(0.0, 1.8, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK[key], 0.8 * damp + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z * 0.5)), 0.6))
        if p.z > H - 0.2:                                              # lichen on the merlons and the parapet
            rgb = lichen(p, rgb, 1.6)
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.45) * (1 - bh._sm(0.1, 0.9, p.z))
        rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.02 * m), rgb[2] * (1 - 0.4 * m))
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.6) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.35 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.5 * m))
        rgb = to_dark(rgb, DK["tile"], 0.4 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "watchtower-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "dressed": lambda h, w: C.swatch_cell("stone", h, w, PAL["dressed"]["base"], rot=1),
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "shutter": lambda h, w: C.swatch_cell("timber", h, w, PAL["shutter"]["base"]),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["base"]),
    })
    B = build()

    def weather_only(b):
        C.weather(b, extra, ground=0.3)
    tris = C.export(B, out, arr, weather_only)
    print("WATCHTOWER_TRIANGLES", tris)
    print("WATCHTOWER_BYTES", os.path.getsize(out))
    print("WATCHTOWER_OUT", out)


if __name__ == "__main__":
    main()
