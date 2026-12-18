"""The Brick House (building id "brick-house", model id "brick-house-terrace"), built to its look sheet and spec:
docs/art/sheets/brick-house.png and brick-house.md.

    blender --background --python tools/blender/build_brick_house.py -- [--out PATH]

A long, plain two-storey red-brick terrace, two homes under one roof, 9.38 m long and 3.97 m deep, under a grey slate gable
roof at 37.5 degrees. The street front is the LONG side: two slate-blue plank doors, one near each end of the ground floor,
each up one flat stone step under a small gabled tiled hood on brackets; two sash windows between the doors; four sash
windows above, each over a door or a lower window, tops in a line; stone sills and lintels. The end gables are plain brick
with one small window on each floor and a tall brick stack with three clay pots built up the middle of the gable wall from
the ground, standing above the ridge (a `smoke_point` on each). No other chimney. The back has four upper sash windows, two
small ground-floor windows and a wooden water butt. Cobbles at the front, fading to earth.

Slips in the sheet, fixed as the spec says: both end gables have their stack, and the back has four upper windows and no
back door.

Modelled directly in its final frame (no turn): the street front faces glTF +z (Blender -Y), the ridge runs along X, the doors
are at x = -2.345 and +2.345 (the built hall's two doors). `walls` is [9.38, 3.97], `doorAt` -2.345. Two chimneys, so two
markers: `smoke_point` on the +X stack and `smoke_point_2` on the other.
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

bh.rng.seed(101)
rng = bh.rng

W, D = 9.38, 3.97
HW, HD = W / 2, D / 2
ZH = 5.8
PITCH = 0.767                       # 37.5 degrees
EAVE = 0.35
XR = HW + 0.15
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
SLATE_T = 0.14
ZR = ZA + SLATE_T * math.sqrt(1 + PITCH ** 2)
FLOOR = 2.9
DOORS = (-2.345, 2.345)
STACK_TOP = ZR + 1.1

TILES = {
    "brick": (0, 256, 256, 512),
    "slate": (256, 256, 512, 512),
    "stone": (256, 128, 512, 256),
    "trim": (0, 128, 128, 256),
    "tile": (128, 128, 256, 256),
    "wood": (256, 40, 512, 128),
    "ground": (0, 0, 256, 128),
}
PAL = C.palette("brick-house")
PAL["slate"]["light"] = tuple(min(1.0, c * 1.25) for c in PAL["slate"]["base"])      # the palette's own light is cream: too bright for slates
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: door recess
    (0.15, 0.15, 0.17),      # 1 iron: latches, hoops
    (0.13, 0.16, 0.16),      # 2 window glass
    PAL["door"]["base"],     # 3 door, slate blue
    PAL["door"]["dark"],     # 4 door, a shade darker (battens)
    PAL["brick"]["light"],   # 5 clay pots
]
BRICK_ROW = 24 / 512.0
BRICK_REF = 1.6
SLATE_ROWS = 11
SLATE_REF = 2.42


def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "brick", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0, ZH, (0, sy, 0), ref=BRICK_REF, du=1.2, dv=1.2, row=BRICK_ROW)
    for sx in (-1, 1):
        C.panel_wall(B, "brick", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0, ZH + 0.001, (sx, 0, 0), ref=BRICK_REF, du=1.0, dv=1.2, row=BRICK_ROW)
        C.panel_wall(B, "brick", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=BRICK_REF, du=HD / 2, top_fn=lambda u: ZH + (HD - abs(-HD + 2 * HD * u)) * PITCH, row=BRICK_ROW)
    for sy in (-1, 1):                                              # a low stone plinth course and a plain eaves band
        B.box("stone", (0, sy * (HD + 0.03), 0.12), (W + 0.12, 0.08, 0.24), bevel=0.01, orient="long", ref=(2.4, 0.4))
        B.box("trim", (0, sy * (HD + 0.12), ZH - 0.1), (W + 0.3, 0.24, 0.2), bevel=0.012, orient="long", ref=(2.4, 0.5))
    for sx in (-1, 1):
        B.box("stone", (sx * (HW + 0.03), 0, 0.12), (0.08, D, 0.24), bevel=0.01, orient="long", ref=(2.4, 0.4))


def sash(B, cx, cz, face, w=0.95, h=1.55, shutters=False):
    """A sash window on a wall: a brick header and a stone sill, a cream frame, two sashes of six panes. Built on the -Y wall
    and carried to the face asked for ('-y', '+y', '+x', '-x')."""
    before = set(B.bm.faces)
    y = -HD
    B.box("sw2", (cx, y - 0.01, cz), (w - 0.1, 0.04, h - 0.1))
    for sx in (-1, 1):
        B.box("trim", (cx + sx * (w / 2 - 0.04), y - 0.05, cz), (0.1, 0.12, h), bevel=0.01, orient="long", ref=0.8)
    for sz in (-1, 1):
        B.box("trim", (cx, y - 0.05, cz + sz * (h / 2 - 0.04)), (w, 0.12, 0.1), bevel=0.01, orient="long", ref=0.8)
    B.box("trim", (cx, y - 0.06, cz + 0.02), (w - 0.1, 0.1, 0.07), bevel=0.008, orient="long", ref=0.8)         # the meeting rail
    for gx in (-w / 6, w / 6):
        B.box("trim", (cx + gx, y - 0.065, cz), (0.035, 0.05, h - 0.1), ref=0.5)
    for gz in (-h / 4.2, h / 4.2 + 0.03, h / 2.1 + 0.02):
        B.box("trim", (cx, y - 0.065, cz + gz), (w - 0.1, 0.05, 0.03), ref=0.5)
    B.box("stone", (cx, y - 0.1, cz - h / 2 - 0.05), (w + 0.28, 0.2, 0.09), bevel=0.012, ref=0.8)                  # the sill
    B.box("stone", (cx, y - 0.02, cz + h / 2 + 0.1), (w + 0.3, 0.1, 0.2), bevel=0.01, ref=0.8)                   # the flat arch over it
    if shutters:
        for sx in (-1, 1):
            B.box("sw4", (cx + sx * (w / 2 + 0.3), y - 0.05, cz), (0.5, 0.05, h), bevel=0.008, orient="long")
    if face != "-y":
        mat = {"+y": Matrix.Rotation(math.pi, 4, "Z"),
               "+x": Matrix.Translation((HW - HD, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"),
               "-x": Matrix.Translation((-(HW - HD), 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")}[face]
        moved = {v for f in B.bm.faces if f not in before for v in f.verts}
        bmesh.ops.transform(B.bm, matrix=mat, verts=list(moved))


def windows(B):
    for x in (-0.85, 0.85):                                          # the front: two between the doors, four above
        sash(B, x, 1.7, "-y")
    for x in (DOORS[0], -0.85, 0.85, DOORS[1]):
        sash(B, x, 4.5, "-y")
        sash(B, x, 4.5, "+y")
    for x in (-1.6, 1.6):                                            # the back: two small ground-floor windows
        sash(B, x, 1.7, "+y", w=0.7, h=1.0)
    for face in ("-x", "+x"):                                        # each end gable: one small window a floor, beside the stack
        sash(B, 1.2 if face == "+x" else -1.2, 1.7, face, w=0.7, h=1.0)
        sash(B, 1.2 if face == "+x" else -1.2, 4.5, face, w=0.7, h=1.0)


def doors(B):
    """Two slate-blue plank doors, each up one flat stone step under a small gabled tiled hood on brackets."""
    for x in DOORS:
        y = -HD
        B.box("sw0", (x, y + 0.04, 1.15), (0.96, 0.08, 2.3))
        for i in range(4):
            B.box("sw3", (x - 0.3375 + i * 0.225, y - 0.04, 1.1), (0.215, 0.06, 2.15), bevel=0.008, orient="long")
        for z in (0.55, 1.75):
            B.box("sw4", (x, y - 0.075, z), (0.9, 0.03, 0.12))
        B.box("sw1", (x + 0.34, y - 0.085, 1.05), (0.06, 0.03, 0.14))
        for sx in (-1, 1):
            B.box("trim", (x + sx * 0.54, y - 0.06, 1.18), (0.14, 0.12, 2.4), bevel=0.01, orient="long", ref=0.8)
        B.box("trim", (x, y - 0.06, 2.42), (1.3, 0.12, 0.14), bevel=0.01, orient="long", ref=0.8)
        B.box("stone", (x, y - 0.3, 0.09), (1.3, 0.5, 0.18), bevel=0.02, edges="vtop", ref=0.8, jitter=0.004)    # the step
        # the hood: two tiled slopes, a boarded gable end and two brackets
        hz, rise, out, half = 2.72, 0.42, 0.75, 0.85
        for s in (-1, 1):
            A, Bp = Vector((x + s * half, y, hz)), Vector((x + s * half, y - out, hz))
            Cp, Dp = Vector((x, y - out, hz + rise)), Vector((x, y, hz + rise))
            n_ = Vector((s * rise, 0, half)).normalized()
            B.assign([B.quad([B.bm.verts.new(A), B.bm.verts.new(Bp), B.bm.verts.new(Cp), B.bm.verts.new(Dp)], n_)], "tile", ref=2.4)
            dz = Vector((0, 0, -0.05))
            B.assign([B.quad([B.bm.verts.new(A + dz), B.bm.verts.new(Bp + dz), B.bm.verts.new(Cp + dz), B.bm.verts.new(Dp + dz)], -n_)], "wood", ref=1.0)
            B.box("wood", (x + s * (half - 0.08), y - out / 2 - 0.0, hz - 0.3), (0.06, out, 0.08), bevel=0.006, orient="long", ref=0.5)
            B.beam((x + s * (half - 0.08), y - 0.02, hz - 0.62), (x + s * (half - 0.08), y - out + 0.1, hz - 0.08), 0.06, 0.07, tile="wood", bevel=0.006)
        B.assign([B.quad([B.bm.verts.new((x - half, y - out, hz)), B.bm.verts.new((x + half, y - out, hz)), B.bm.verts.new((x, y - out, hz + rise))], (0, -1, 0))], "wood", ref=1.5)
        C.frustum(B, "tile", (x, y - out - 0.01, hz + rise + 0.03), (x, y, hz + rise + 0.03), 0.05, 0.05, n=6, ref=0.6)


def stacks(B):
    """A tall brick stack with three clay pots built up the middle of each end gable from the ground, over the ridge."""
    for sx in (-1, 1):
        xc = sx * (HW + 0.2)
        x0, x1 = xc - 0.35, xc + 0.35
        for fx in (x0, x1):
            C.panel_wall(B, "brick", (fx, -0.55, 0), (fx, 0.55, 0), 0.0, STACK_TOP, (1 if fx == x1 else -1, 0, 0), ref=BRICK_REF, du=1.1, dv=1.2, row=BRICK_ROW)
        for sy in (-1, 1):
            C.panel_wall(B, "brick", (x0, sy * 0.55, 0), (x1, sy * 0.55, 0), 0.0, STACK_TOP, (0, sy, 0), ref=BRICK_REF, du=0.7, dv=1.2, row=BRICK_ROW)
        for z in (FLOOR + 0.35, ZH + 0.6):                           # set-offs
            B.box("stone", (xc, 0, z), (0.78, 1.18, 0.1), bevel=0.012, ref=0.8)
        B.box("stone", (xc, 0, STACK_TOP - 0.1), (0.86, 1.26, 0.1), bevel=0.012, ref=0.8)
        B.box("stone", (xc, 0, STACK_TOP + 0.02), (0.8, 1.2, 0.12), bevel=0.012, ref=0.8)
        for sy in (-1, 0, 1):
            C.frustum(B, "sw5", (xc, sy * 0.34, STACK_TOP + 0.08), (xc, sy * 0.34, STACK_TOP + 0.34), 0.12, 0.095, n=8, smooth=True)
            C.frustum(B, "sw5", (xc, sy * 0.34, STACK_TOP + 0.34), (xc, sy * 0.34, STACK_TOP + 0.48), 0.095, 0.13, n=8, smooth=True)
            B.box("sw0", (xc, sy * 0.34, STACK_TOP + 0.49), (0.16, 0.16, 0.02))
        SMOKES.append((sx, Vector((xc, 0.0, STACK_TOP + 0.6))))


SMOKES = []


def butt(B):
    """A wooden water butt against the back wall, with iron hoops and a dark lid of water."""
    cx, cy = 3.3, HD + 0.5
    C.frustum(B, "wood", (cx, cy, 0.0), (cx, cy, 0.45), 0.42, 0.5, n=14, smooth=False, ref=(1.4, 1.0))
    C.frustum(B, "wood", (cx, cy, 0.45), (cx, cy, 0.9), 0.5, 0.42, n=14, smooth=False, ref=(1.4, 1.0))
    for z in (0.15, 0.45, 0.78):
        r = 0.435 + 0.065 * (1 - abs(z - 0.45) / 0.45)
        C.frustum(B, "sw1", (cx, cy, z - 0.02), (cx, cy, z + 0.02), r + 0.012, r + 0.012, n=14, caps=(False, False))
    B.box("sw0", (cx, cy, 0.9), (0.7, 0.7, 0.02), rotm=Matrix.Rotation(0.4, 3, "Z"))


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, -XR, XR, ROOF_HW, ZE, PITCH, SLATE_T, SLATE_REF, row=1.0 / SLATE_ROWS, under="stone")
    C.frustum(B, "slate", (-XR, 0, ZR + 0.03), (XR, 0, ZR + 0.03), 0.13, 0.13, n=8, ref=(2.4, 0.6), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):
        x = sx * (XR + 0.01)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.03), ZE - 0.05), (x, 0.0, ZR + 0.04), 0.06, 0.13, tile="trim", bevel=0.008)


def cobbles(B):
    """Cobbles round the house and through the passage, with a ragged edge fading to earth."""
    x0, x1, y0, y1 = -HW - 2.4, HW + 2.4, -HD - 3.6, HD + 3.0
    step = 2.3
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    u0, v0, u1, v1 = bh.tile_uv_rect("ground")
    ref = 3.0
    for i in range(nx):
        for j in range(ny):
            xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            ya, yb = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny

            def at(x, y):
                edge = x in (x0, x1) or y in (y0, y1)
                k = rng.uniform(0.0, 0.7) if edge else 0.0
                return Vector((x - math.copysign(k, x - (x0 + x1) / 2) * (x in (x0, x1)), y - math.copysign(k, y - (y0 + y1) / 2) * (y in (y0, y1)), 0.015))
            vs = [at(xa, ya), at(xb, ya), at(xb, yb), at(xa, yb)]
            if all(abs(v.x) < HW and abs(v.y) < HD for v in vs):
                continue
            f = B.quad([B.bm.verts.new(v) for v in vs], (0, 0, 1))
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, (yb - ya) / ref * 2)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + min(fw, (l.vert.co.x - xa) / ref)) * (u1 - u0), v0 + (ov + min(fh, (l.vert.co.y - ya) / ref * 2)) * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]


def build():
    B = C.Builder()
    cobbles(B)
    walls(B)
    windows(B)
    doors(B)
    stacks(B)
    butt(B)
    roof(B)
    return B


DK = {k: C.ratio(PAL[k]) for k in ("brick", "slate", "stone")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["brick"]:
        damp = (1 - bh._sm(0.1, 1.0, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["brick"], 0.9 * damp + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        m = max(0.0, bh.vnoise3(p, 0.25) * 1.4 - 0.55) * (1 - bh._sm(0.1, 0.6, p.z))
        rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.05 * m), rgb[2] * (1 - 0.4 * m))
        if abs(p.x) > HW - 0.1 and abs(p.y) < 0.7 and p.z > 1.0:                        # soot up the stacks, strongest at the top
            so = min(1.0, bh._sm(ZR - 1.5, STACK_TOP, p.z) * (0.6 + 0.6 * bh.vnoise3(Vector((p.y * 4, p.x, p.z * 0.6)), 0.4)) + 0.5 * bh._sm(STACK_TOP - 0.5, STACK_TOP, p.z))
            k_ = 1 - 0.8 * so
            rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
    elif kd in (K["stone"], K["trim"]):
        damp = (1 - bh._sm(0.0, 0.7, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["stone"], 0.7 * damp + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
    elif kd == K["slate"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.55)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.05 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["slate"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["stone"], 0.3 * bh.vnoise3(p, 0.4) + 0.4 * (1 - bh._sm(0.1, 0.8, p.z)))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "brick-house-terrace.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "brick": lambda h, w: C.tex_brick(h, w, PAL["brick"]),
        "slate": lambda h, w: C.tex_slate(h, w, PAL["slate"], rows=SLATE_ROWS),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "trim": lambda h, w: C.swatch_cell("plaster", h, w, PAL["stone"]["light"]),
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["brick"]["light"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, (0.42, 0.30, 0.18)),
        "ground": lambda h, w: C.tint(C.tex_paving(h, w), PAL["ground"]["base"]),
    })
    B = build()
    markers = [("smoke_point" if sx > 0 else "smoke_point_2", tuple(p)) for sx, p in SMOKES]

    def weather_only(b):
        C.weather(b, extra, ground=0.3)
    tris = C.export(B, out, arr, weather_only, markers=markers)
    print("BRICKHOUSE_TRIANGLES", tris)
    print("BRICKHOUSE_BYTES", os.path.getsize(out))
    print("BRICKHOUSE_OUT", out)


if __name__ == "__main__":
    main()
