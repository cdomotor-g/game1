"""The Brewery (building id "brewery", model id "brewery-brick"), built to its look sheet and spec:
docs/art/sheets/brewery.png and brewery.md.

    blender --background --python tools/blender/build_brewery.py -- [--out PATH]

A brewhouse of two low storeys in red brick, 3.9 m across the gables and 6.3 m long, under a rust-red clay pantile roof at 38 degrees,
the ridge running front to back. A long louvred timber cupola with its own little tiled roof sits straight on the ridge. On the front
gable wide double plank doors, centred, standing open, the top of a copper mash tun with a rail round it just inside on a flagged
floor; one window in the gable above the doors. Right side: two windows on each floor, upper over lower. Back gable: one window on
each floor. One brick chimney stack at the back end of the ridge, by the back gable (`smoke_point`; `smoke_point_2` on the cupola for
its steam). At the foot of the right wall a stone ramp and a cellar hatch, two barrels on it, a rick of three barrels on their sides
chocked with wedges, a corded hop sack and a small heap of spent grain.

Where the sheet and the spec disagree, the spec wins; the one real mismatch is the ramp. The spec says "a stone ramp down to a cellar
hatch"; the sheet and card draw the ramp rising to a stone platform. A ramp going DOWN below the ground cannot be modelled (the world's
ground would cover it), so the platform carries the hatch and the ramp runs between it and the ground, which is the same geometry
the sheet draws, with the hatch doors set in the platform.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is
the front (glTF +z); the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [3.9, 6.3]. The yard stands
outside it, inside the pair. No ground patch: only the flagged floor inside the doors and the platform (laid 5 cm up).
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

bh.rng.seed(157)
rng = bh.rng

W, D = 6.3, 3.9
HW, HD = W / 2, D / 2
FLOOR = 2.55
ZH = 5.0
PITCH = 0.781                       # 38 degrees
EAVE = 0.4
GABLE = 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TILE_T = 0.1
TILE_V = TILE_T * math.sqrt(1 + PITCH ** 2)
ZR = ZA + TILE_V
XR = HW + GABLE
OPEN_HALF, OPEN_H = 0.95, 2.35
STACK_TOP = ZR + 1.25
BRICK_ROW = 24 / 512.0
BRICK_REF = 1.6

TILES = {
    "brick": (0, 256, 256, 512),
    "tile": (256, 256, 512, 512),
    "wood": (256, 128, 512, 256),
    "stone": (0, 0, 256, 128),
    "copper": (0, 128, 128, 256),
    "cupola": (128, 128, 256, 256),
}
PAL = C.palette("brewery")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: the inside of the doorway, window glass
    (0.15, 0.15, 0.17),      # 1 iron: hoops, hinges
    (0.12, 0.15, 0.17),      # 2 window glass
    (0.78, 0.60, 0.28),      # 3 spent grain (no palette entry: judged by eye from the sheet)
    (0.52, 0.42, 0.26),      # 4 rope, the cord on the sack
    (0.62, 0.54, 0.38),      # 5 sack, burlap
    PAL["copper"]["light"],  # 6 the mash tun's rim, a little brighter
]


# ------------------------------------------------------------------ walls
def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "brick", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0, ZH, (0, sy, 0), ref=BRICK_REF, du=1.2, dv=1.2, row=BRICK_ROW)
    # back gable whole; front gable round the doorway
    C.panel_wall(B, "brick", (HW, -HD, 0), (HW, HD, 0), 0, ZH + 0.001, (1, 0, 0), ref=BRICK_REF, du=1.0, dv=1.2, row=BRICK_ROW)
    C.panel_wall(B, "brick", (HW, -HD, 0), (HW, HD, 0), ZH, 0, (1, 0, 0), ref=BRICK_REF, du=HD / 2, top_fn=lambda u: peak_y(-HD + 2 * HD * u), row=BRICK_ROW)
    x = -HW
    for y0, y1 in ((-HD, -OPEN_HALF), (OPEN_HALF, HD)):
        C.panel_wall(B, "brick", (x, y0, 0), (x, y1, 0), 0, ZH + 0.001, (-1, 0, 0), ref=BRICK_REF, du=0.9, dv=1.2, row=BRICK_ROW)
        C.panel_wall(B, "brick", (x, y0, 0), (x, y1, 0), ZH, 0, (-1, 0, 0), ref=BRICK_REF, du=0.9, top_fn=lambda u, y0=y0, y1=y1: peak_y(y0 + (y1 - y0) * u), row=BRICK_ROW)
    C.panel_wall(B, "brick", (x, -OPEN_HALF, 0), (x, OPEN_HALF, 0), OPEN_H, ZH + 0.001, (-1, 0, 0), ref=BRICK_REF, du=0.95, dv=1.0, row=BRICK_ROW)
    C.panel_wall(B, "brick", (x, -OPEN_HALF, 0), (x, OPEN_HALF, 0), ZH, 0, (-1, 0, 0), ref=BRICK_REF, du=0.95, top_fn=lambda u: peak_y(-OPEN_HALF + 2 * OPEN_HALF * u), row=BRICK_ROW)
    # the string course between the two low storeys, and quoin-free plain corners; a stone plinth course
    for sy in (-1, 1):
        B.box("stone", (0, sy * (HD + 0.03), 0.13), (W + 0.08, 0.08, 0.26), bevel=0.01, orient="long", ref=(2.4, 0.4))
        B.box("wood", (0, sy * (HD + 0.05), ZH - 0.08), (W + 0.3, 0.1, 0.14), bevel=0.01, orient="long", ends=True, ref=1.0)
    # the doorway's reveal, the dark brewhouse behind it, a flagged floor, the copper tun and its rail just inside
    depth = 2.2
    xb = -HW + depth
    for sy in (-1, 1):
        B.assign([B.quad([B.bm.verts.new((-HW, sy * OPEN_HALF, 0)), B.bm.verts.new((xb, sy * OPEN_HALF, 0)), B.bm.verts.new((xb, sy * OPEN_HALF, OPEN_H)), B.bm.verts.new((-HW, sy * OPEN_HALF, OPEN_H))], (0, -sy, 0))], "sw0")
    B.assign([B.quad([B.bm.verts.new((-HW, -OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, -OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, OPEN_HALF, OPEN_H)), B.bm.verts.new((-HW, OPEN_HALF, OPEN_H))], (0, 0, -1))], "sw0")
    B.assign([B.quad([B.bm.verts.new((xb, -OPEN_HALF, 0)), B.bm.verts.new((xb, OPEN_HALF, 0)), B.bm.verts.new((xb, OPEN_HALF, OPEN_H)), B.bm.verts.new((xb, -OPEN_HALF, OPEN_H))], (-1, 0, 0))], "sw0")
    B.assign([B.quad([B.bm.verts.new((-HW, -OPEN_HALF, 0.05)), B.bm.verts.new((xb, -OPEN_HALF, 0.05)), B.bm.verts.new((xb, OPEN_HALF, 0.05)), B.bm.verts.new((-HW, OPEN_HALF, 0.05))], (0, 0, 1))], "stone", ref=2.0)
    tx = -HW + 1.25
    C.frustum(B, "stone", (tx, 0, 0.05), (tx, 0, 0.3), 0.78, 0.74, n=14, ref=(1.0, 0.4))               # the tun's brick-and-stone seat
    C.frustum(B, "copper", (tx, 0, 0.3), (tx, 0, 0.95), 0.72, 0.78, n=14, smooth=True, ref=(1.4, 1.0))  # the copper tun
    C.frustum(B, "sw6", (tx, 0, 0.95), (tx, 0, 1.02), 0.8, 0.8, n=14, smooth=True, ref=0.5)           # its brighter rim
    C.frustum(B, "sw0", (tx, 0, 0.98), (tx, 0, 0.985), 0.72, 0.72, n=14)                               # the dark wort
    for ang in range(0, 360, 45):                                                                         # a rail round it, on posts
        a = math.radians(ang)
        B.box("wood", (tx + math.cos(a) * 0.95, math.sin(a) * 0.95, 0.5), (0.06, 0.06, 1.0), ref=0.4)
    B.box("wood", (tx, 0, 1.45), (0.04, 0.04, 0.9), ref=0.3)                                              # a stirring pole standing in it
    B.box("wood", (tx, 0, 1.85), (0.4, 0.04, 0.04), ref=0.3)


def bx(B, face, tile, u, v, n, w, t, h, **kw):
    """A box on a wall: `u` along it (to the right looking at it), v height, n out, w wide, t thick, h tall. F front (-x), B back (+x),
    R right long side (-y), L left (+y)."""
    if face == "F":
        return B.box(tile, (-(HW + n), -u, v), (t, w, h), **kw)
    if face == "B":
        return B.box(tile, (HW + n, u, v), (t, w, h), **kw)
    if face == "R":
        return B.box(tile, (u, -(HD + n), v), (w, t, h), **kw)
    return B.box(tile, (-u, HD + n, v), (w, t, h), **kw)


def window(B, face, u, v, w=0.62, h=0.9):
    """A small casement window: a timber frame, dark glass, a mullion and a transom, a stone sill."""
    bx(B, face, "sw2", u, v, 0.0, w - 0.1, 0.04, h - 0.1)
    for s in (-1, 1):
        bx(B, face, "wood", u + s * (w / 2 - 0.04), v, 0.04, 0.09, 0.09, h, ref=0.6)
        bx(B, face, "wood", u, v + s * (h / 2 - 0.04), 0.04, w, 0.09, 0.09, ref=0.6)
    bx(B, face, "wood", u, v, 0.05, 0.05, 0.05, h - 0.1, ref=0.3)
    bx(B, face, "wood", u, v + 0.05, 0.05, w - 0.1, 0.05, 0.04, ref=0.3)
    bx(B, face, "stone", u, v - h / 2 - 0.06, 0.09, w + 0.2, 0.16, 0.09, ref=0.6)


def windows(B):
    for u in (-1.3, 1.3):                      # the right side (and the left to match): two a floor, upper over lower
        for face in ("R", "L"):
            window(B, face, u, 1.45)
            window(B, face, u, 3.95)
    window(B, "F", 0.0, 4.0, w=0.66, h=0.95)   # one in the front gable over the doors
    window(B, "B", 0.0, 1.45)                  # the back gable: one on each floor
    window(B, "B", 0.0, 3.95)


def doors(B):
    """Two wide plank doors standing open, each swung 110 degrees on its hinge, with strap hinges and a Z brace."""
    alpha = math.radians(110)
    for sy in (-1, 1):
        H = Vector((-HW - 0.05, sy * (OPEN_HALF + 0.02), 0.0))
        d = Vector((-math.sin(alpha), -sy * math.cos(alpha), 0.0))
        n = Vector((-d.y, d.x, 0.0))
        if n.x > 0:
            n = -n
        rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
        L, h = OPEN_HALF + 0.05, OPEN_H - 0.06
        for i in range(4):
            B.box("wood", H + d * ((i + 0.5) * L / 4) + Vector((0, 0, 0.05 + h / 2)), (L / 4 - 0.012, 0.055, h), rotm=rot, bevel=0.008, orient="long", ref=1.0)
        for z in (0.35, h - 0.3):
            B.box("wood", H + d * (L / 2) + n * 0.05 + Vector((0, 0, z)), (L, 0.04, 0.14), rotm=rot, bevel=0.008, orient="long", ref=1.0)
        B.beam(H + d * 0.08 + n * 0.05 + Vector((0, 0, 0.4)), H + d * (L - 0.08) + n * 0.05 + Vector((0, 0, h - 0.4)), 0.04, 0.12, bevel=0.008)
        for z in (0.5, h - 0.45):
            B.box("sw1", H + d * (L * 0.35) + n * 0.075 + Vector((0, 0, z)), (L * 0.7, 0.015, 0.07), rotm=rot)
    B.box("wood", (-HW - 0.08, 0, OPEN_H + 0.1), (0.2, 2 * OPEN_HALF + 0.5, 0.2), bevel=0.012, orient="long", ends=True, ref=1.0)


# ------------------------------------------------------------------ roof, cupola, chimney
def tile_panel(B, a, b, c, d, n, ref=3.0, nu=1, nv=1, tile="tile"):
    for i in range(nu):
        for j in range(nv):
            def P(s, t):
                return (a * (1 - s) + b * s) * (1 - t) + (d * (1 - s) + c * s) * t
            s0, s1, t0, t1 = i / nu, (i + 1) / nu, j / nv, (j + 1) / nv
            pts = [P(s0, t0), P(s1, t0), P(s1, t1), P(s0, t1)]
            uniq = []
            for p in pts:
                if not any((p - q).length < 1e-6 for q in uniq):
                    uniq.append(p)
            if len(uniq) < 3:
                continue
            f = B.quad([B.bm.verts.new(p) for p in uniq], n)
            u0, v0, u1, v1 = bh.tile_uv_rect(tile)
            e = (b - a).normalized()
            up = Vector(n).cross(e).normalized()
            for l in f.loops:
                q = l.vert.co - a
                l[B.uv].uv = (u0 + min(0.98, max(0.0, q.dot(e) / ref)) * (u1 - u0), v0 + min(0.98, max(0.0, q.dot(up) / ref)) * (v1 - v0))
            f[B.kind] = bh.KIND[tile]


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "tile", s, -XR, XR, ROOF_HW, ZE, PITCH, TILE_T, 3.0, under="wood")
    for sx in (-1, 1):
        x = sx * (XR + 0.01)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.05), ZE - 0.08), (x, 0.0, ZR + 0.05), 0.06, 0.14, bevel=0.0)
    for sy in (-1, 1):
        for x in np.linspace(-HW + 0.3, HW - 0.3, 6):
            B.box("wood", (x, sy * (ROOF_HW - 0.1), ZE + 0.02), (0.08, 0.3, 0.09), ref=0.5)


CUP_L, CUP_W, CUP_H = 4.4, 0.95, 0.85
SMOKES = []


def cupola(B):
    """A long louvred timber cupola on the ridge with its own little tiled roof: slatted sides and ends, a frame, a ridge of tiles."""
    z0 = ZR - 0.62                                              # its feet are sunk into the two slopes of the ridge
    z1 = ZR + CUP_H
    cx = -0.2
    for sx in (-1, 1):                                          # corner posts
        for sy in (-1, 1):
            B.box("cupola", (cx + sx * CUP_L / 2, sy * CUP_W / 2, (z0 + z1) / 2), (0.1, 0.1, z1 - z0), ref=0.6, ends=True)
    for sy in (-1, 1):                                          # louvre slats along the long sides, steam-darkened by the weathering below
        n = 7
        for k in range(n):
            z = z0 + 0.5 + (z1 - z0 - 0.58) * k / (n - 1)
            B.box("cupola", (cx, sy * (CUP_W / 2 + 0.01), z), (CUP_L - 0.1, 0.06, 0.08), rotm=Matrix.Rotation(sy * 0.45, 3, "X"), ref=0.5)
        B.box("cupola", (cx, sy * CUP_W / 2, z1 - 0.04), (CUP_L + 0.1, 0.12, 0.08), ref=0.5)
        B.box("cupola", (cx, sy * CUP_W / 2, z0 + 0.03), (CUP_L + 0.1, 0.12, 0.06), ref=0.5)
    for sx in (-1, 1):                                          # the ends louvred too
        for k in range(6):
            z = z0 + 0.5 + (z1 - z0 - 0.58) * k / 5
            B.box("cupola", (cx + sx * (CUP_L / 2 + 0.01), 0, z), (0.06, CUP_W - 0.1, 0.07), rotm=Matrix.Rotation(sx * 0.45, 3, "Y"), ref=0.4)
    # its own little tiled roof: two slopes with an overhang, a ridge tile row
    ro, rh = CUP_W / 2 + 0.2, 0.5
    for s in (-1, 1):
        a, b = Vector((cx - CUP_L / 2 - 0.2, s * ro, z1)), Vector((cx + CUP_L / 2 + 0.2, s * ro, z1))
        c, d = Vector((cx + CUP_L / 2 + 0.2, 0, z1 + rh)), Vector((cx - CUP_L / 2 - 0.2, 0, z1 + rh))
        n_ = Vector((0, s * rh, ro)).normalized()
        sh = Vector((0, 0, 0.06))
        tile_panel(B, a + sh, b + sh, c + sh, d + sh, n_, nu=2, nv=1)
        B.assign([B.quad([B.bm.verts.new(a), B.bm.verts.new(b), B.bm.verts.new(c), B.bm.verts.new(d)], -n_)], "wood", ref=2.0)
    for sx in (-1, 1):
        B.assign([B.quad([B.bm.verts.new((cx + sx * (CUP_L / 2 + 0.2), -ro, z1)), B.bm.verts.new((cx + sx * (CUP_L / 2 + 0.2), ro, z1)), B.bm.verts.new((cx + sx * (CUP_L / 2 + 0.2), 0, z1 + rh))], (sx, 0, 0))], "wood", ref=1.5)
    C.frustum(B, "tile", (cx - CUP_L / 2 - 0.22, 0, z1 + rh + 0.05), (cx + CUP_L / 2 + 0.22, 0, z1 + rh + 0.05), 0.07, 0.07, n=6, ref=(2.0, 0.4), smooth=True)
    SMOKES.append(("smoke_point_2", Vector((cx, 0.0, z1 + rh + 0.3))))


def chimney(B):
    """One brick stack at the back end of the ridge, by the back gable, with a stone cap and a thin flue."""
    x0, x1 = HW - 1.05, HW - 0.4
    z0 = ZA - 0.8
    for fx, nx in ((x0, -1), (x1, 1)):
        C.panel_wall(B, "brick", (fx, -0.4, 0), (fx, 0.4, 0), z0, STACK_TOP, (nx, 0, 0), ref=BRICK_REF, du=0.8, dv=1.2, row=BRICK_ROW)
    for sy in (-1, 1):
        C.panel_wall(B, "brick", (x0, sy * 0.4, 0), (x1, sy * 0.4, 0), z0, STACK_TOP, (0, sy, 0), ref=BRICK_REF, du=0.65, dv=1.2, row=BRICK_ROW)
    cx = (x0 + x1) / 2
    B.box("stone", (cx, 0, STACK_TOP - 0.06), (x1 - x0 + 0.16, 0.96, 0.08), ref=0.8)
    B.box("stone", (cx, 0, STACK_TOP + 0.03), (x1 - x0 + 0.1, 0.9, 0.1), ref=0.8)
    B.box("sw0", (cx, 0, STACK_TOP + 0.09), (x1 - x0 - 0.2, 0.4, 0.02))
    SMOKES.append(("smoke_point", Vector((cx, 0.0, STACK_TOP + 0.2))))


# ------------------------------------------------------------------ the yard: ramp and hatch, barrels, sack, grain
def barrel_up(B, x, y, z0=0.0, r=0.3, h=0.78):
    C.frustum(B, "wood", (x, y, z0), (x, y, z0 + h / 2), r * 0.88, r, n=12, ref=(1.0, 0.8))
    C.frustum(B, "wood", (x, y, z0 + h / 2), (x, y, z0 + h), r, r * 0.88, n=12, ref=(1.0, 0.8))
    for z in (0.12, 0.5, 0.86):
        rr = r * (0.9 + 0.1 * (1 - abs(z - 0.5) / 0.5)) + 0.012
        C.frustum(B, "sw1", (x, y, z0 + h * z - 0.02), (x, y, z0 + h * z + 0.02), rr, rr, n=12, caps=(False, False))


def barrel_side(B, x, y, z, r=0.3, L=0.78):
    """A barrel lying with its axis along x: a belly of two frustums, three hoops."""
    C.frustum(B, "wood", (x - L / 2, y, z), (x, y, z), r * 0.88, r, n=12, ref=(1.0, 0.8), caps=(True, False))
    C.frustum(B, "wood", (x, y, z), (x + L / 2, y, z), r, r * 0.88, n=12, ref=(1.0, 0.8), caps=(False, True))
    for dx in (-0.28, 0.0, 0.28):
        rr = r * (0.9 + 0.1 * (1 - abs(dx) / 0.39)) + 0.012
        C.frustum(B, "sw1", (x + dx - 0.02, y, z), (x + dx + 0.02, y, z), rr, rr, n=12, caps=(False, False))


def yard(B):
    ya = -(HD + 0.0)
    # the stone platform at the foot of the right wall with its cellar hatch, and a stone ramp running down from it to the ground
    px0, px1, py0, py1, ph = -1.2, 0.5, ya - 0.05, ya - 1.05, 0.38
    B.box("stone", ((px0 + px1) / 2, (py0 + py1) / 2, ph / 2), (px1 - px0, abs(py1 - py0), ph), bevel=0.02, edges="vtop", ref=(1.6, 0.5))
    B.assign([B.quad([B.bm.verts.new((px0, py0, ph + 0.001)), B.bm.verts.new((px1, py0, ph + 0.001)), B.bm.verts.new((px1, py1, ph + 0.001)), B.bm.verts.new((px0, py1, ph + 0.001))], (0, 0, 1))], "stone", ref=2.0)
    hx, hy = (px0 + px1) / 2, (py0 + py1) / 2
    for sx in (-1, 1):                                       # the hatch: two timber flaps in a frame, an iron ring
        B.box("wood", (hx + sx * 0.2, hy, ph + 0.05), (0.38, 0.7, 0.05), ref=0.5)
    B.box("sw1", (hx, hy, ph + 0.09), (0.04, 0.5, 0.03))
    B.box("sw1", (hx - 0.28, hy, ph + 0.1), (0.1, 0.1, 0.03))
    rx1, rx0 = px1 + 1.7, px1                                # the ramp: a wedge of stone slabs, 38 cm at the platform down to the ground
    C.prism(B, "stone", [(rx0, 0.0), (rx1, 0.0), (rx0, ph)], py1, py0, ref=(1.4, 0.8))
    for k in range(5):                                       # the joints between its slabs
        xx = rx0 + 0.3 + k * 0.28
        zz = ph * (1 - (xx - rx0) / (rx1 - rx0))
        B.box("stone", (xx, (py0 + py1) / 2, zz + 0.012), (0.04, abs(py1 - py0) + 0.02, 0.02), ref=0.3)
    # two barrels on the platform
    barrel_up(B, px0 + 0.4, (py0 + py1) / 2, ph, r=0.27, h=0.7)
    barrel_up(B, px1 - 0.4, (py0 + py1) / 2, ph, r=0.27, h=0.7)
    # a rick of three barrels on their sides, chocked with wedges
    rcx, ry0 = px0 - 1.6, ya - 0.4
    barrel_side(B, rcx, ry0, 0.3)
    barrel_side(B, rcx, ry0 - 0.62, 0.3)
    barrel_side(B, rcx, ry0 - 0.31, 0.3 + 0.52)
    for wy in (ry0 + 0.4, ry0 - 1.02):                        # wedges chocking the two lower barrels, one each side
        for wx in (-0.25, 0.25):
            C.prism(B, "wood", [(rcx + wx - 0.11, 0.0), (rcx + wx + 0.11, 0.0), (rcx + wx, 0.14)], wy - 0.06, wy + 0.06, ref=0.3)
    # a corded hop sack and a small heap of spent grain
    sxk, syk = px1 + 2.15, ya - 0.5
    C.sphere(B, "sw5", (sxk, syk, 0.3), (0.3, 0.26, 0.34), seg=8, rings=5, ref=0.5, smooth=False)
    C.frustum(B, "sw4", (sxk, syk, 0.55), (sxk, syk, 0.6), 0.18, 0.13, n=8, caps=(True, True))
    for dz in (0.28,):
        C.frustum(B, "sw4", (sxk, syk, dz - 0.02), (sxk, syk, dz + 0.02), 0.31, 0.31, n=10, caps=(False, False))
    C.sphere(B, "sw3", (px1 + 2.55, ya - 1.3, 0.1), (0.42, 0.34, 0.14), seg=8, rings=4, ref=0.4, smooth=False)


def build():
    B = C.Builder()
    walls(B)
    windows(B)
    doors(B)
    roof(B)
    cupola(B)
    chimney(B)
    yard(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("brick", "tile", "timber", "stone", "cupola")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["brick"]:
        damp = (1 - bh._sm(0.1, 1.0, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["brick"], 0.9 * damp + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        m = max(0.0, bh.vnoise3(p, 0.25) * 1.4 - 0.55) * (1 - bh._sm(0.1, 0.6, p.z))
        rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.05 * m), rgb[2] * (1 - 0.4 * m))
        if p.x > HW - 1.3 and p.z > ZR - 0.9:                                    # soot on the stack
            so = min(1.0, bh._sm(STACK_TOP - 1.4, STACK_TOP, p.z) + 0.3 * bh.vnoise3(p, 0.2))
            k_ = 1 - 0.75 * so
            rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
    elif kd == K["cupola"]:
        steam = 1 - min(1.0, abs(p.x + 0.2) / 2.6)                                 # darker where the steam comes out, toward the middle
        rgb = to_dark(rgb, DK["cupola"], 0.8 * steam * (0.6 + 0.4 * bh.vnoise3(p, 0.2)))
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.6) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.35 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.5 * m))
        rgb = to_dark(rgb, DK["tile"], 0.4 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    elif kd == K["stone"]:
        damp = (1 - bh._sm(0.0, 0.5, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["stone"], 0.7 * damp + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "brewery-brick.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    cop = PAL["copper"]
    arr = C.atlas({
        "brick": lambda h, w: C.tex_brick(h, w, PAL["brick"]),
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "copper": lambda h, w: C.tint(0.8 + 0.4 * bh.fbm(h, w, 6, 6, 3, 461)[..., None] * np.ones((1, 1, 3)), cop["base"]),
        "cupola": lambda h, w: C.swatch_cell("timber", h, w, PAL["cupola"]["base"]),
    })
    B = build()
    G = bh.gable_front()
    markers = [(n, tuple(G @ p)) for n, p in SMOKES]

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=markers)
    print("BREWERY_TRIANGLES", tris)
    print("BREWERY_BYTES", os.path.getsize(out))
    print("BREWERY_OUT", out)


if __name__ == "__main__":
    main()
