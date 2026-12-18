"""The Bakery (building id "bakery", model id "bakery-brick"), built to its look sheet and spec:
docs/art/sheets/bakery.png and bakery.md.

    blender --background --python tools/blender/build_bakery.py -- [--out PATH]

A small one-storey brick bakehouse, 3.0 m across the gables and 4.0 m long. Rust-red plank door centred on the front gable
in a timber frame, one flat stone step, a baker's peel leaning beside it. Right long side: one shuttered window in the front
half, and an open timber lean-to full of stacked firewood over the back half, the main roof carried out over it on timber
posts. Left long side: one shuttered window. Red clay tile gable roof at 37.5 degrees, round ridge tiles, timber bargeboards.
On the ground against the back gable, centred, a squat brick dome on a low stone base with a stone band round it; the whole
oven is lower than the eaves (1.6 m to the top of the dome, eaves 2.2 m) and its arched mouth faces out from the back gable
over a stone sill at 0.9 m. A small brick chimney with a slate cap on the peak of the back gable, above the oven.

The sheet's slips are fixed as the spec says: the chimney is in, the oven mouth faces out from the back gable, and the
lean-to shows from the back.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door
gable is the front (glTF +z). Centred on the hall: `walls` is [gable width, length] = [3.0, 4.0], the built hall's.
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

bh.rng.seed(73)
rng = bh.rng

# ---- the bakehouse: 4.0 m long, 3.0 m across the gables, one storey
bh.W, bh.D = 4.0, 3.0
bh.HW, bh.HD = bh.W / 2, bh.D / 2
W, D, HW, HD = bh.W, bh.D, bh.HW, bh.HD
Z0 = 0.16                         # the brick stands on a low stone plinth
ZH = 2.2                          # eaves (the spec's about 2.2 m)
PITCH = 0.767                     # 37.5 degrees
EAVE = 0.4
GABLE = 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TILE_T = 0.1
TILE_V = TILE_T * math.sqrt(1 + PITCH ** 2)
ZR = ZA + TILE_V
XR = HW + GABLE
LEAN_X0 = 0.05                    # the lean-to's front end; it runs to the back of the roof
LEAN_OUT = 1.55                   # how far it stands out from the right-hand wall
LEAN_PITCH = 0.45

TILES = {
    "brick": (0, 256, 256, 512),
    "tile": (256, 256, 512, 512),
    "wood": (0, 128, 256, 256),
    "stone": (256, 128, 512, 256),
    "logs": (0, 0, 128, 128),
    "ground": (128, 0, 256, 128),
}
PAL = C.palette("bakery")
STONE = C.palette("town-hall")           # no stone in the bakery's palette: the town hall's stone, the sheet's grey
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: the oven mouth, door recess
    (0.15, 0.15, 0.17),      # 1 iron
    (0.13, 0.16, 0.16),      # 2 window glass, slate cap
    PAL["door"]["base"],     # 3 door red
    PAL["door"]["dark"],     # 4 door red, darker
    STONE["slate"]["base"],  # 5 the chimney's slate cap
]
BRICK_ROW = 24 / 512.0       # one brick course, as a fraction of the 512 px cell
BRICK_REF = 1.6              # metres one brick cell covers: 21 courses of 76 mm


# ------------------------------------------------------------------ walls
def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "brick", (-HW, sy * HD, 0), (HW, sy * HD, 0), Z0, ZH, (0, sy, 0), ref=BRICK_REF, du=1.0, dv=1.0, row=BRICK_ROW)
    for sx in (-1, 1):
        peak = lambda u: ZH + (HD - abs(-HD + 2 * HD * u)) * PITCH
        C.panel_wall(B, "brick", (sx * HW, -HD, 0), (sx * HW, HD, 0), Z0, ZH, (sx, 0, 0), ref=BRICK_REF, du=1.0, dv=1.0, row=BRICK_ROW)
        C.panel_wall(B, "brick", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=BRICK_REF, du=HD / 2, top_fn=peak, row=BRICK_ROW)
    # a low stone plinth all round
    for sy in (-1, 1):
        B.box("stone", (0, sy * (HD + 0.03), Z0 / 2), (W + 0.12, 0.16, Z0), bevel=0.02, edges="vtop", ref=(2.0, 0.4))
    for sx in (-1, 1):
        B.box("stone", (sx * (HW + 0.03), 0, Z0 / 2), (0.16, D - 0.2, Z0), bevel=0.02, edges="vtop", ref=(2.0, 0.4))
    # brick corners picked out in squared quoins would be too fussy; corner stones of timber at the eaves hold the plates
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD + 0.02), ZH - 0.06), (W + 0.2, 0.1, 0.12), bevel=0.01, orient="long", ends=True)
    for sx in (-1, 1):
        B.box("wood", (sx * (HW + 0.02), 0, ZH - 0.06), (0.1, D + 0.2, 0.12), bevel=0.01, orient="long", ends=True)


def door(B):
    """The rust-red plank door, centred on the front gable, in a timber frame, with one flat stone step and the peel."""
    x = -HW - 0.02
    B.box("sw0", (-HW - 0.005, 0, Z0 + 0.88), (0.04, 0.94, 1.76))
    for i in range(4):
        y = -0.3375 + i * 0.225
        B.box("sw3" if i % 2 == 0 else "sw4", (x - 0.02, y, Z0 + 0.86), (0.07, 0.215, 1.7))
    B.box("sw1", (x - 0.07, 0.33, Z0 + 0.8), (0.03, 0.05, 0.16))
    for z in (0.35, 1.3):                                                    # iron straps
        B.box("sw1", (x - 0.06, 0, Z0 + z), (0.02, 0.86, 0.07))
    for sy in (-1, 1):
        B.box("wood", (x - 0.03, sy * 0.54, Z0 + 0.98), (0.13, 0.15, 1.95), bevel=0.012, orient="long", ends=True)
    B.box("wood", (x - 0.03, 0, Z0 + 1.98), (0.13, 1.3, 0.16), bevel=0.012, orient="long", ends=True)
    B.box("wood", (x - 0.08, 0, Z0 + 2.12), (0.12, 1.5, 0.08), bevel=0.01, orient="long", ends=True)            # the timber beam over it
    B.box("stone", (-HW - 0.36, 0, 0.07), (0.7, 1.3, 0.14), bevel=0.025, edges="vtop", ref=0.8, jitter=0.004)    # the step
    # the baker's peel leaning on the wall beside the door
    B.beam((-HW - 0.3, -1.05, 0.05), (-HW - 0.06, -1.05, 1.95), 0.03, 0.045, bevel=0.005)
    B.beam((-HW - 0.3, -1.05, 0.05), (-HW - 0.24, -1.05, 0.5), 0.02, 0.32, bevel=0.005)


def windows(B):
    bh.window(B, -0.7, -1, 1.35)           # the right-hand long side, front half
    bh.window(B, -0.2, 1, 1.35)            # the left-hand long side


# ------------------------------------------------------------------ roof
def tile_slope(B, s, x0, x1, edge=True, end_faces=True):
    """One slope of clay tiles from x0 to x1: panels at true scale, soffit, drip edge, ends."""
    def P(t, x):
        return Vector((x, s * ROOF_HW * (1 - t), ZE + ROOF_HW * PITCH * t))

    def Q(t, x):
        return P(t, x) + Vector((0, 0, TILE_V))
    n_out = Vector((0, s * PITCH, 1)).normalized()
    up = Vector((0, -s, PITCH)).normalized()
    ref = 3.0
    slope = (Q(1, 0) - Q(0, 0)).length
    nu = max(1, round((x1 - x0) / 1.2))
    nt = max(1, round(slope / 1.5))
    u0, v0, u1, v1 = bh.tile_uv_rect("tile")
    for i in range(nu):
        xa, xb = x0 + (x1 - x0) * i / nu, x0 + (x1 - x0) * (i + 1) / nu
        for j in range(nt):
            ta, tb = j / nt, (j + 1) / nt
            f = B.quad([B.bm.verts.new(Q(ta, xa)), B.bm.verts.new(Q(ta, xb)), B.bm.verts.new(Q(tb, xb)), B.bm.verts.new(Q(tb, xa))], n_out)
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, slope * (tb - ta) / ref)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                a = (l.vert.co.x - xa) / ref
                b = (l.vert.co - Q(ta, xa)).dot(up) / ref
                l[B.uv].uv = (u0 + (ou + min(fw, max(0, a))) * (u1 - u0), v0 + (ov + min(fh, max(0, b))) * (v1 - v0))
            f[B.kind] = bh.KIND["tile"]
    under = [B.bm.verts.new(P(0, x0)), B.bm.verts.new(P(0, x1)), B.bm.verts.new(P(1, x1)), B.bm.verts.new(P(1, x0))]
    B.assign([B.quad(under, -n_out)], "wood", ref=1.5)
    if edge:
        e = [B.bm.verts.new(P(0, x0)), B.bm.verts.new(P(0, x1)), B.bm.verts.new(Q(0, x1)), B.bm.verts.new(Q(0, x0))]
        B.assign([B.quad(e, (0, s, -0.3))], "tile", ref=2.0)
    if end_faces:
        for sx, xx in ((-1, x0), (1, x1)):
            if abs(xx) > XR - 0.01:
                end = [B.bm.verts.new(P(0, xx)), B.bm.verts.new(P(1, xx)), B.bm.verts.new(Q(1, xx)), B.bm.verts.new(Q(0, xx))]
                B.assign([B.quad(end, (sx, 0, 0))], "tile", ref=2.0)


def roof(B):
    tile_slope(B, 1, -XR, XR)
    tile_slope(B, -1, -XR, LEAN_X0, edge=True)                 # the right-hand slope: the front half ends at its eave...
    tile_slope(B, -1, LEAN_X0, XR, edge=False)                 # ...and the back half carries on out over the lean-to
    # round ridge tiles: a row of rounded caps along the ridge
    n = int(2 * XR / 0.3)
    for i in range(n):
        xa = -XR + 2 * XR * i / n
        xb = -XR + 2 * XR * (i + 1) / n
        r = 0.13 if i % 2 else 0.125
        C.frustum(B, "tile", (xa, 0, ZR + 0.04), (xb + 0.01, 0, ZR + 0.04), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    # timber bargeboards up each gable edge, with a little overhang, and the rafter ends under the eaves
    for sx in (-1, 1):
        x = sx * (XR + 0.01)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.07), ZE - 0.12 - 0.07 * PITCH), (x, 0.0, ZR + 0.06), 0.06, 0.15, bevel=0.008)
        B.box("wood", (x + sx * 0.0, 0, ZR + 0.12), (0.09, 0.1, 0.13), bevel=0.01, ref=0.5)
    for sy in (-1, 1):
        for x in np.linspace(-HW + 0.2, HW - 0.2, 6):
            if sy == -1 and x > LEAN_X0 - 0.1:
                continue
            B.box("wood", (x, sy * (ROOF_HW - 0.12), ZE + 0.02), (0.08, 0.3, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)


# ------------------------------------------------------------------ the lean-to and its firewood
def lean_to(B):
    """An open timber lean-to over the back half of the right-hand side: the main roof carried out on posts, over firewood."""
    y_wall = -HD
    y_out = -(HD + LEAN_OUT + 0.15)
    z_top = ZE + TILE_V
    run = (-ROOF_HW) - y_out                       # from the main eave line out to the outer edge
    drop = abs(run) * LEAN_PITCH
    # the carried-out roof slope: tiles on a shallower pitch from the main eave line, soffit under it
    nu = max(1, round((XR - LEAN_X0) / 1.2))
    u0, v0, u1, v1 = bh.tile_uv_rect("tile")
    ref = 3.0
    ytop0, ytop1 = -ROOF_HW, y_out
    ztop0, ztop1 = ZE + TILE_V, ZE + TILE_V - drop
    n_out = Vector((0, -LEAN_PITCH, 1)).normalized()
    up = Vector((0, 1, LEAN_PITCH)).normalized()
    for i in range(nu):
        xa, xb = LEAN_X0 + (XR - LEAN_X0) * i / nu, LEAN_X0 + (XR - LEAN_X0) * (i + 1) / nu
        f = B.quad([B.bm.verts.new((xa, ytop0, ztop0)), B.bm.verts.new((xb, ytop0, ztop0)), B.bm.verts.new((xb, ytop1, ztop1)), B.bm.verts.new((xa, ytop1, ztop1))], n_out)
        fw, fh = min(1.0, (xb - xa) / ref), min(1.0, math.hypot(run, drop) / ref)
        ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
        for l in f.loops:
            a = (l.vert.co.x - xa) / ref
            b = (l.vert.co - Vector((xa, ytop0, ztop0))).dot(-up) / ref
            l[B.uv].uv = (u0 + (ou + min(fw, max(0, a))) * (u1 - u0), v0 + (ov + min(fh, max(0, b))) * (v1 - v0))
        f[B.kind] = bh.KIND["tile"]
    th = 0.09
    under = [B.bm.verts.new((LEAN_X0, ytop0, ztop0 - th)), B.bm.verts.new((XR, ytop0, ztop0 - th)), B.bm.verts.new((XR, ytop1, ztop1 - th)), B.bm.verts.new((LEAN_X0, ytop1, ztop1 - th))]
    B.assign([B.quad(under, -n_out)], "wood", ref=1.5)
    edge = [B.bm.verts.new((LEAN_X0, ytop1, ztop1)), B.bm.verts.new((XR, ytop1, ztop1)), B.bm.verts.new((XR, ytop1, ztop1 - th)), B.bm.verts.new((LEAN_X0, ytop1, ztop1 - th))]
    B.assign([B.quad(edge, (0, -1, 0))], "tile", ref=2.0)
    for sx, xx in ((-1, LEAN_X0), (1, XR)):
        end = [B.bm.verts.new((xx, ytop0, ztop0)), B.bm.verts.new((xx, ytop1, ztop1)), B.bm.verts.new((xx, ytop1, ztop1 - th)), B.bm.verts.new((xx, ytop0, ztop0 - th))]
        B.assign([B.quad(end, (sx, 0, 0))], "tile", ref=2.0)
    # posts, the plate under the roof edge, braces
    zp = ztop1 - th - 0.1
    yp = y_out + 0.18
    for x in (LEAN_X0 + 0.12, HW - 0.05):
        B.box("wood", (x, yp, zp / 2), (0.14, 0.14, zp), bevel=0.012, orient="long", ends=True, ref=1.0)
        B.box("wood", (x, yp, 0.05), (0.26, 0.26, 0.1), bevel=0.02, ref=0.6)                  # a stone pad under each post is a plate of timber
    B.box("wood", ((LEAN_X0 + XR) / 2, yp, zp + 0.05), (XR - LEAN_X0 + 0.02, 0.16, 0.14), bevel=0.012, orient="long", ends=True)
    for x, sgn in ((LEAN_X0 + 0.12, 1), (HW - 0.05, -1)):
        B.beam((x, yp, zp - 0.45), (x + sgn * 0.0, yp + 0.55, zp + 0.02), 0.07, 0.09, bevel=0.008)
    # the firewood: a solid stack against the wall with its cut ends out, a few rows stepped, and loose logs on top
    x0, x1 = LEAN_X0 + 0.3, HW - 0.2
    yf = -(HD + LEAN_OUT - 0.25)
    rows = 6
    for r in range(rows):
        z0, z1 = 0.05 + r * 0.17, 0.05 + (r + 1) * 0.17
        out = rng.uniform(-0.05, 0.04)
        y0 = yf + out
        B.box("logs", ((x0 + x1) / 2, (y0 + y_wall - 0.02) / 2, (z0 + z1) / 2), (x1 - x0, abs(y_wall - 0.02 - y0), z1 - z0 - 0.01), ref=(1.0, 0.6))
    # loose logs, leaning and laid on top
    for i in range(9):
        x = rng.uniform(x0 + 0.1, x1 - 0.1)
        z = 0.05 + rows * 0.17
        a = (-HD - 0.2 + rng.uniform(-0.2, 0.0))
        C.frustum(B, "wood", (x, a - 0.45, z + 0.06), (x + rng.uniform(-0.1, 0.1), a + 0.35, z + 0.06 + rng.uniform(0.0, 0.1)), 0.06, 0.06, n=6, ref=(0.5, 0.5))


# ------------------------------------------------------------------ the oven and the chimney
OVEN_X = HW + 0.62
OVEN_R = 0.8


def oven(B):
    """A squat domed brick oven on a low stone base, a stone band round it, centred on the back gable; its arched mouth faces out
    from the gable over a stone sill, at waist height. The whole oven is lower than the eaves."""
    cx = OVEN_X
    C.frustum(B, "stone", (cx, 0, 0.0), (cx, 0, 0.24), OVEN_R + 0.1, OVEN_R + 0.08, n=16, ref=(1.6, 0.4), smooth=False)
    C.frustum(B, "brick", (cx, 0, 0.24), (cx, 0, 1.36), OVEN_R, OVEN_R - 0.03, n=16, ref=(1.6, 1.6), smooth=False)
    C.frustum(B, "stone", (cx, 0, 1.36), (cx, 0, 1.47), OVEN_R + 0.07, OVEN_R + 0.05, n=16, ref=(1.6, 0.3), smooth=False)
    C.sphere(B, "brick", (cx, 0, 1.45), (OVEN_R - 0.03, OVEN_R - 0.03, 0.2), seg=16, rings=6, ref=1.6, smooth=False)
    # the mouth: a dark arched opening in the drum, facing +X (out from the gable), with a stone sill at waist height
    xm = cx + OVEN_R - 0.03
    zc = 1.06
    B.box("sw0", (xm, 0, (0.92 + zc) / 2), (0.08, 0.44, zc - 0.92))
    n = 9
    for i in range(n):                                                    # a half ring of brick voussoirs round the arched head
        a = math.pi * (i + 0.5) / n
        B.box("brick", (xm + 0.01, -math.cos(a) * 0.255, zc + math.sin(a) * 0.255), (0.1, 0.1, 0.1),
              rotm=Matrix.Rotation(math.pi / 2 - a, 3, "X"), ref=0.4)
    B.box("sw0", (xm, 0, zc + 0.06), (0.07, 0.4, 0.2))
    B.box("stone", (xm + 0.1, 0, 0.87), (0.3, 0.8, 0.1), bevel=0.02, ref=0.8)                     # the sill, at about 0.9 m


CH_X = HW - 0.34
CH_TOP = ZR + 0.95
SMOKE = None


def chimney(B):
    """A small brick chimney with a slate cap on the peak of the back gable, flush with the gable face, above the oven."""
    global SMOKE
    x0, x1 = HW - 0.62, HW + 0.02
    zb = ZH + 0.5
    C.panel_wall(B, "brick", (x1, -0.3, 0), (x1, 0.3, 0), zb, CH_TOP, (1, 0, 0), ref=BRICK_REF, du=0.6, dv=2.0, row=BRICK_ROW)
    C.panel_wall(B, "brick", (x0, -0.3, 0), (x0, 0.3, 0), zb, CH_TOP, (-1, 0, 0), ref=BRICK_REF, du=0.6, dv=2.0, row=BRICK_ROW)
    for sy in (-1, 1):
        C.panel_wall(B, "brick", (x0, sy * 0.3, 0), (x1, sy * 0.3, 0), zb, CH_TOP, (0, sy, 0), ref=BRICK_REF, du=0.65, dv=2.0, row=BRICK_ROW)
    for sx, xx in ((-1, x0 - 0.04), (1, x1 + 0.04)):                                 # corbelled courses under the cap
        B.box("brick", (xx - sx * 0.04, 0, CH_TOP - 0.1), (0.1, 0.72, 0.1), ref=0.4)
    for sy in (-1, 1):
        B.box("brick", ((x0 + x1) / 2, sy * 0.34, CH_TOP - 0.1), (x1 - x0 + 0.08, 0.1, 0.1), ref=0.4)
    cx = (x0 + x1) / 2
    B.box("sw5", (cx, 0, CH_TOP + 0.03), (x1 - x0 + 0.2, 0.84, 0.06))
    B.box("sw0", (cx, 0, CH_TOP + 0.065), (x1 - x0 - 0.2, 0.4, 0.02))
    SMOKE = Vector((cx, 0.0, CH_TOP + 0.12))


def ground(B):
    """A patch of trodden earth round the bakehouse, with a ragged edge."""
    x0, x1, y0, y1 = -HW - 2.3, HW + 3.0, -HD - 3.0, HD + 2.0
    step = 1.8
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    u0, v0, u1, v1 = bh.tile_uv_rect("ground")
    ref = 2.4
    for i in range(nx):
        for j in range(ny):
            xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            ya, yb = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny

            def at(x, y):
                edge = x in (x0, x1) or y in (y0, y1)
                k = rng.uniform(0.0, 0.55) if edge else 0.0
                return Vector((x - math.copysign(k, x - (x0 + x1) / 2) * (x in (x0, x1)), y - math.copysign(k, y - (y0 + y1) / 2) * (y in (y0, y1)), 0.015))
            f = B.quad([B.bm.verts.new(at(xa, ya)), B.bm.verts.new(at(xb, ya)), B.bm.verts.new(at(xb, yb)), B.bm.verts.new(at(xa, yb))], (0, 0, 1))
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, (yb - ya) / ref * 2)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + min(fw, (l.vert.co.x - xa) / ref)) * (u1 - u0), v0 + (ov + min(fh, (l.vert.co.y - ya) / ref * 2)) * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]
    # tufts of dry grass at the foot of the walls and the ragged edge: a fan of narrow blades, in the ground's own colours
    u0, v0, u1, v1 = bh.tile_uv_rect("ground")
    for _ in range(26):
        tx = rng.uniform(x0 + 0.5, x1 - 0.5)
        ty = rng.uniform(y0 + 0.5, y1 - 0.5)
        if abs(tx) < HW + 0.3 and abs(ty) < HD + 0.3:
            continue
        if tx > HW and abs(ty) < OVEN_R + 0.2 and tx < OVEN_X + 1.2:
            continue
        for k in range(5):
            a = rng.uniform(0, 2 * math.pi)
            lean = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.05, 0.16)
            hgt = rng.uniform(0.18, 0.34)
            base = Vector((tx + rng.uniform(-0.05, 0.05), ty + rng.uniform(-0.05, 0.05), 0.012))
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.018
            f = B.quad([B.bm.verts.new(base - side), B.bm.verts.new(base + side), B.bm.verts.new(base + lean + Vector((0, 0, hgt)))], lean + Vector((0, 0, 0.5)))
            for l in f.loops:
                l[B.uv].uv = (u0 + rng.random() * 0.3 * (u1 - u0), v0 + rng.random() * 0.3 * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]


def build():
    B = C.Builder()
    ground(B)
    walls(B)
    door(B)
    windows(B)
    roof(B)
    lean_to(B)
    oven(B)
    chimney(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("brick", "tile", "timber", "firewood")}
DK["stone"] = C.ratio(STONE["stone"])


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["brick"]:
        damp = (1 - bh._sm(0.1, 0.9, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))                  # rising damp at the foot of the walls
        rgb = to_dark(rgb, DK["brick"], 0.9 * damp + 0.35 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        m = max(0.0, bh.vnoise3(p, 0.25) * 1.4 - 0.5) * (1 - bh._sm(0.1, 0.6, p.z))
        rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.05 * m), rgb[2] * (1 - 0.4 * m))
        if p.x > CH_X - 0.6 and p.z > ZR - 0.2 and abs(p.y) < 0.4:                              # soot on the chimney, strongest at the top
            so = min(1.0, bh._sm(CH_TOP - 1.0, CH_TOP, p.z) + 0.4 * bh.vnoise3(p, 0.2))
            k_ = 1 - 0.8 * so
            rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
        if p.x > HW - 0.2 and abs(p.y) < 1.0 and 1.2 < p.z < ZH + 0.8:                          # soot above the oven mouth and down the gable
            so = (1 - abs(p.y)) * (1 - bh._sm(1.2, ZH + 0.8, p.z)) * 0.7 * (0.6 + 0.4 * bh.vnoise3(Vector((p.y * 4, 0, p.z)), 0.3))
            rgb = to_dark(rgb, DK["brick"], 1.0 * so)
        if p.x > OVEN_X - 1.0 and p.z > 1.0 and p.z < 1.7 and abs(p.y) < 0.6:                   # the oven's own smoke stain above the mouth
            rgb = to_dark(rgb, DK["brick"], 0.5 * bh.vnoise3(p, 0.3))
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:                                                             # the north (modelled +y) slope: moss
            m = max(0.0, bh.vnoise3(p, 0.6) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.35 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.5 * m))
        rgb = to_dark(rgb, DK["tile"], 0.4 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
        if p.x > HW - 1.2 and n.z > 0:
            rgb = to_dark(rgb, DK["tile"], 0.9 * bh._sm(HW - 1.2, HW - 0.2, p.x) * (0.5 + 0.5 * bh.vnoise3(Vector((p.x * 3, p.y * 3, 0)), 0.5)))
    elif kd == K["stone"]:
        damp = (1 - bh._sm(0.0, 0.4, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.3 * bh.vnoise3(p, 0.3))
        if p.x > OVEN_X and p.z > 1.1:
            rgb = to_dark(rgb, DK["stone"], 0.4)
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.35 * bh.vnoise3(p, 0.4) + 0.5 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.7)
    elif kd == K["logs"]:
        rgb = to_dark(rgb, DK["firewood"], 0.3 * bh.vnoise3(p, 0.2))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "bakery-brick.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "brick": lambda h, w: C.tex_brick(h, w, PAL["brick"]),
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, STONE["stone"]["base"]),
        "logs": lambda h, w: C.tex_logends(h, w, PAL["firewood"]),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("BAKERY_TRIANGLES", tris)
    print("BAKERY_BYTES", os.path.getsize(out))
    print("BAKERY_OUT", out)


if __name__ == "__main__":
    main()
