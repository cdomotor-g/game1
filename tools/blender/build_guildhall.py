"""The Guildhall (building id "guildhall", model id "guildhall-timber"), built to its look sheet and spec:
docs/art/sheets/guildhall.png and guildhall.md.

    blender --background --python tools/blender/build_guildhall.py -- [--out PATH]

Two parts. A two-storey timber-framed hall, 3.83 m across the gables and 7.03 m long: dark oak frame with curved braces and pale
lime plaster between, the upper floor jettied a little (0.22 m) over the front gable and both long sides, on a stone plinth,
under rust-red clay tile at 37.5 degrees. A broad oak double door centred on the front gable up three stone steps under a small
gabled tiled porch on two oak posts; a tall leaded window each side of it; two tall leaded windows upstairs with a plain carved
board between them and a small round window in the peak. Three tall leaded windows on each floor of the long sides. One brick
stack through the ridge in the back half (`smoke_point` on its cap). Against the BACK gable, centred on it, a square
three-storey timber-framed tower, 2.6 m square, same frame and plaster, one small leaded window on each floor of each free face,
a steep tiled pyramid roof rising well above the hall's ridge, and a plain iron arrow weathervane (no letters) on its point.

Slips in the sheet, fixed as the spec says: the tower is centred on the back gable (not off to one side), and the vane is a plain arrow.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable
is the front (glTF +z). Centred on the HALL: `walls` is [gable width, length] = [3.83, 7.03], the built hall's; the tower and the
porch stand outside it, as the built model's do.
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

bh.rng.seed(107)
rng = bh.rng

W, D = 7.03, 3.83
HW, HD = W / 2, D / 2
J = 0.22                            # the jetty
Z0 = 0.35                           # plinth
FLOOR = 3.0
ZH = 5.7
HDU = HD + J                        # the upper floor's half depth
HWF = HW + J                        # the upper floor reaches this far out at the front
PITCH = 0.767
EAVE = 0.35
ROOF_HW = HDU + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TILE_T = 0.1
TILE_V = TILE_T * math.sqrt(1 + PITCH ** 2)
ZR = ZA + TILE_V
XF = -(HWF + 0.3)                   # the roof's front end
XB = HW + 0.6                       # and its back end, buried in the tower
TW = 1.3                            # the tower's half width
TX = HW + TW                        # the tower's centre
ZT = 8.4                            # its wall top
TP = 1.35                           # its roof's pitch
STACK_X = 1.6
STACK_TOP = ZR + 1.2

TILES = {
    "plaster": (0, 256, 256, 512),
    "wood": (256, 256, 512, 512),
    "tile": (0, 0, 256, 256),
    "stone": (256, 176, 512, 256),
    "brick": (256, 40, 384, 168),
    "ground": (384, 40, 512, 168),
}
PAL = C.palette("guildhall")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: door recess, vane
    (0.15, 0.15, 0.17),      # 1 iron: straps, vane, lead
    (0.13, 0.16, 0.18),      # 2 leaded glass
    PAL["brick"]["light"],   # 3 chimney pots
]
BRICK_ROW = 24 / 512.0


# ------------------------------------------------------------------ helpers: boxes on a wall plane
def bx(B, face, d, tile, u, v, n, wd, t, h, **kw):
    """A box on a wall: the wall plane is `d` from the centre line; `u` runs along the wall, `v` is height, `n` stands out of the
    plane; wd wide (along u), t thick (along n), h tall. face: -x +x -y +y."""
    if face == "-y":
        return B.box(tile, (u, -(d + n), v), (wd, t, h), **kw)
    if face == "+y":
        return B.box(tile, (u, d + n, v), (wd, t, h), **kw)
    if face == "-x":
        return B.box(tile, (-(d + n), u, v), (t, wd, h), **kw)
    return B.box(tile, (d + n, u, v), (t, wd, h), **kw)


def leaded(B, face, d, u, v, w=0.72, h=1.35):
    """A tall mullioned window with leaded panes: stone sill, oak frame, a mullion and a transom, glass and lead bars."""
    bx(B, face, d, "sw2", u, v, 0.0, w - 0.1, 0.04, h - 0.1)
    for s in (-1, 1):
        bx(B, face, d, "wood", u + s * (w / 2 - 0.035), v, 0.05, 0.1, 0.1, h, orient="long", ref=0.8)
    for s in (-1, 1):
        bx(B, face, d, "wood", u, v + s * (h / 2 - 0.035), 0.05, w, 0.1, 0.1, orient="long", ref=0.8)
    bx(B, face, d, "wood", u, v, 0.05, 0.07, 0.08, h - 0.1, ref=0.6)
    bx(B, face, d, "wood", u, v + h * 0.17, 0.05, w - 0.1, 0.08, 0.06, ref=0.6)
    for lx in (-0.18, 0.18):
        bx(B, face, d, "sw1", u + lx * w / 0.72, v, 0.075, 0.012, 0.012, h - 0.1)
    for lz in (-0.3, 0.45):
        bx(B, face, d, "sw1", u, v + lz * h / 1.35, 0.075, w - 0.1, 0.012, 0.012)
    bx(B, face, d, "stone", u, v - h / 2 - 0.05, 0.08, w + 0.24, 0.16, 0.08, ref=0.8)


# ------------------------------------------------------------------ the hall: walls, plinth, frame
def walls(B):
    # ground storey: the long sides and the front gable, at the plane of the plinth
    for sy in (-1, 1):
        C.panel_wall(B, "plaster", (-HW, sy * HD, 0), (HW, sy * HD, 0), Z0, FLOOR - 0.2, (0, sy, 0), ref=2.0, du=1.2, dv=1.2)
    C.panel_wall(B, "plaster", (-HW, -HD, 0), (-HW, HD, 0), Z0, FLOOR - 0.2, (-1, 0, 0), ref=2.0, du=1.1, dv=1.2)
    C.panel_wall(B, "plaster", (HW, -HD, 0), (HW, HD, 0), Z0, ZH, (1, 0, 0), ref=2.0, du=1.1, dv=1.2)       # the back gable's lower part, against the tower
    # upper storey: jettied, so its planes stand out a little
    for sy in (-1, 1):
        C.panel_wall(B, "plaster", (-HWF, sy * HDU, 0), (HW, sy * HDU, 0), FLOOR, ZH, (0, sy, 0), ref=2.0, du=1.2, dv=1.2)
    C.panel_wall(B, "plaster", (-HWF, -HDU, 0), (-HWF, HDU, 0), FLOOR, ZH + 0.001, (-1, 0, 0), ref=2.0, du=1.1, dv=1.2)
    C.panel_wall(B, "plaster", (-HWF, -HDU, 0), (-HWF, HDU, 0), ZH, 0, (-1, 0, 0), ref=2.0, du=HDU / 2, top_fn=lambda u: ZH + (HDU - abs(-HDU + 2 * HDU * u)) * PITCH)
    C.panel_wall(B, "plaster", (HW, -HDU, 0), (HW, HDU, 0), ZH, 0, (1, 0, 0), ref=2.0, du=HDU / 2, top_fn=lambda u: ZH + (HDU - abs(-HDU + 2 * HDU * u)) * PITCH)
    # the jetty's underside, and the bressummer beam over it all round the front and sides, with the joist ends showing
    for sy in (-1, 1):
        B.assign([B.quad([B.bm.verts.new((-HWF, sy * HD, FLOOR - 0.2)), B.bm.verts.new((HW, sy * HD, FLOOR - 0.2)), B.bm.verts.new((HW, sy * HDU, FLOOR - 0.2)), B.bm.verts.new((-HWF, sy * HDU, FLOOR - 0.2))], (0, 0, -1))], "wood", ref=2.0)
        B.box("wood", (-J / 2 + HW / 1.0 * 0, sy * (HD + J / 2), FLOOR - 0.1), (W + J, J + 0.06, 0.24), bevel=0.012, orient="long", ends=True, ref=(2.0, 0.5))
        for x in np.arange(-HW + 0.3, HW, 0.62):
            B.box("wood", (x, sy * (HD + J / 2 - 0.02), FLOOR - 0.32), (0.11, J + 0.04, 0.14), ref=0.5)
    B.assign([B.quad([B.bm.verts.new((-HW, -HDU, FLOOR - 0.2)), B.bm.verts.new((-HW, HDU, FLOOR - 0.2)), B.bm.verts.new((-HWF, HDU, FLOOR - 0.2)), B.bm.verts.new((-HWF, -HDU, FLOOR - 0.2))], (0, 0, -1))], "wood", ref=2.0)
    B.box("wood", (-HW - J / 2, 0, FLOOR - 0.1), (J + 0.06, 2 * HDU + 0.06, 0.24), bevel=0.012, orient="long", ends=True, ref=(2.0, 0.5))
    for y in np.arange(-HD + 0.3, HD, 0.62):
        B.box("wood", (-HW - J / 2 + 0.02, y, FLOOR - 0.32), (J + 0.04, 0.11, 0.14), ref=0.5)
    # the stone plinth round the hall and the tower
    h = Z0 + 0.03
    for sy in (-1, 1):
        B.box("stone", (0, sy * (HD + 0.05), h / 2), (W + 0.3, 0.3, h), bevel=0.03, edges="vtop", ref=(2.6, 0.4), jitter=0.004)
        B.box("stone", (TX, sy * (TW + 0.05), h / 2), (2 * TW + 0.3, 0.3, h), bevel=0.03, edges="vtop", ref=(2.6, 0.4), jitter=0.004)
    B.box("stone", (-HW - 0.05, 0, h / 2), (0.3, D - 0.2, h), bevel=0.03, edges="vtop", ref=(2.0, 0.4), jitter=0.004)
    B.box("stone", (TX + TW + 0.05, 0, h / 2), (0.3, 2 * TW - 0.2, h), bevel=0.03, edges="vtop", ref=(2.0, 0.4), jitter=0.004)


def posts_and_rails(B, face, d, us, z0, z1, rails, braces):
    """The frame on one wall plane: posts at the `us` positions from z0 to z1, rails at the heights `rails` along the span, and curved
    braces from each post up (`braces`: list of (u, direction))."""
    lo, hi = min(us), max(us)
    for u in us:
        bx(B, face, d, "wood", u, (z0 + z1) / 2, 0.04, 0.15, 0.12, z1 - z0, bevel=0.012, orient="long", ends=True, ref=1.0)
    for z, hh in rails:
        bx(B, face, d, "wood", (lo + hi) / 2, z, 0.04, hi - lo + 0.15, 0.12, hh, bevel=0.012, orient="long", ends=True, ref=1.0)
    for u, dr, za, zb in braces:
        p0, p1 = Vector((u, za)), Vector((u + dr * 0.8, zb))
        ctl = p0.lerp(p1, 0.5) + Vector((0.0, 0.14))                  # bowed, so the brace curves
        pts = [(1 - t) ** 2 * p0 + 2 * t * (1 - t) * ctl + t * t * p1 for t in (i / 2 for i in range(3))]
        for a_, b_ in zip(pts, pts[1:]):
            mid, ln = (a_ + b_) / 2, (b_ - a_).length
            ang = math.atan2(b_.y - a_.y, b_.x - a_.x)
            if face in ("-y", "+y"):
                c3 = (mid.x, (-1 if face == "-y" else 1) * (d + 0.04), mid.y)
                B.box("wood", c3, (ln + 0.02, 0.11, 0.11), rotm=Matrix.Rotation(-ang, 3, "Y"), ref=0.8)
            else:
                c3 = ((-1 if face == "-x" else 1) * (d + 0.04), mid.x, mid.y)
                B.box("wood", c3, (0.11, ln + 0.02, 0.11), rotm=Matrix.Rotation(ang, 3, "X"), ref=0.8)


def frame(B):
    posts_x = [-HW, -HW + W / 3, -HW + 2 * W / 3, HW]
    for sy in (-1, 1):
        face = "-y" if sy == -1 else "+y"
        posts_and_rails(B, face, HD, posts_x, Z0, FLOOR - 0.2, [(Z0 + 0.06, 0.12), (FLOOR - 0.45, 0.12)], [(-HW + 0.05, 1, FLOOR - 1.0, FLOOR - 0.3), (HW - 0.05, -1, FLOOR - 1.0, FLOOR - 0.3), (-HW + 0.05, 1, Z0 + 1.0, Z0 + 0.2)])
        posts_and_rails(B, face, HDU, posts_x, FLOOR, ZH, [(ZH - 0.1, 0.14), (FLOOR + 0.2, 0.12)], [(-HW + 0.05, 1, ZH - 1.2, ZH - 0.3), (HW - 0.05, -1, ZH - 1.2, ZH - 0.3), (-HW + 0.05, 1, FLOOR + 1.1, FLOOR + 0.3)])
    # the front gable
    posts_and_rails(B, "-x", HW, [-HD, -0.95, 0.95, HD], Z0, FLOOR - 0.2, [(Z0 + 0.06, 0.12), (FLOOR - 0.45, 0.12)], [(-HD + 0.05, 1, FLOOR - 1.0, FLOOR - 0.3), (HD - 0.05, -1, FLOOR - 1.0, FLOOR - 0.3)])
    posts_and_rails(B, "-x", HWF, [-HDU, -0.45, 0.45, HDU], FLOOR, ZH, [(ZH - 0.05, 0.14), (FLOOR + 0.2, 0.12)], [(-HDU + 0.05, 1, ZH - 1.2, ZH - 0.3), (HDU - 0.05, -1, ZH - 1.2, ZH - 0.3)])
    for sy in (-1, 1):                                              # the gable's rafters, and a collar with a king post
        B.beam((-HWF - 0.05, sy * (HDU + 0.04), ZH - 0.05), (-HWF - 0.05, 0.0, ZA - 0.05), 0.1, 0.15, bevel=0.012)
    B.box("wood", (-HWF - 0.04, 0, ZH + 0.8), (0.1, 1.3, 0.12), bevel=0.01, orient="long", ends=True, ref=1.0)
    B.box("wood", (-HWF - 0.04, 0, (ZH + ZA) / 2 - 0.1), (0.1, 0.12, ZA - ZH - 0.2), bevel=0.01, orient="long", ref=1.0)
    # the tower's frame: posts at the corners and the middle, rails at each floor, on its three free faces
    for face, d in (("-y", TW), ("+y", TW)):
        posts_and_rails(B, face, d, [HW, TX, HW + 2 * TW], Z0, ZT, [(Z0 + 0.06, 0.12), (FLOOR, 0.16), (5.7, 0.16), (ZT - 0.1, 0.14)],
                        [(HW + 0.05, 1, FLOOR - 1.0, FLOOR - 0.2), (HW + 0.05, 1, 5.7 - 1.0, 5.7 - 0.2), (HW + 0.05, 1, ZT - 1.1, ZT - 0.25)])
    posts_and_rails(B, "+x", HW + 2 * TW, [-TW, 0.0, TW], Z0, ZT, [(Z0 + 0.06, 0.12), (FLOOR, 0.16), (5.7, 0.16), (ZT - 0.1, 0.14)],
                    [(-TW + 0.05, 1, FLOOR - 1.0, FLOOR - 0.2), (TW - 0.05, -1, FLOOR - 1.0, FLOOR - 0.2), (-TW + 0.05, 1, 5.7 - 1.0, 5.7 - 0.2), (TW - 0.05, -1, 5.7 - 1.0, 5.7 - 0.2),
                     (-TW + 0.05, 1, ZT - 1.1, ZT - 0.25), (TW - 0.05, -1, ZT - 1.1, ZT - 0.25)])


def tower_walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "plaster", (HW, sy * TW, 0), (HW + 2 * TW, sy * TW, 0), Z0, ZT, (0, sy, 0), ref=2.0, du=1.3, dv=1.2)
    C.panel_wall(B, "plaster", (HW + 2 * TW, -TW, 0), (HW + 2 * TW, TW, 0), Z0, ZT, (1, 0, 0), ref=2.0, du=1.3, dv=1.2)
    B.box("wood", (TX, 0, ZT - 0.1 + 0.0), (2 * TW + 0.3, 2 * TW + 0.3, 0.2), bevel=0.012, ref=(2.0, 0.5))          # the cornice under the roof


def windows(B):
    for sy in (-1, 1):
        face = "-y" if sy == -1 else "+y"
        for u in (-2.2, 0.0, 2.2):                                  # three tall windows on each floor, one above the other
            leaded(B, face, HD, u, 1.8)
            leaded(B, face, HDU, u, 4.4)
    for y in (-1.25, 1.25):                                          # the front gable: a tall window each side of the door
        leaded(B, "-x", HW, y, 1.75, w=0.66)
    for y in (-0.82, 0.82):                                          # two upstairs
        leaded(B, "-x", HWF, y, 4.4, w=0.66)
    # a plain carved board between them
    B.box("wood", (-HWF - 0.05, 0, 4.4), (0.06, 0.62, 0.95), bevel=0.01, orient="long", ref=0.8)
    B.box("wood", (-HWF - 0.09, 0, 4.4), (0.04, 0.48, 0.8), bevel=0.01, ref=0.5)
    # the small round window in the peak
    zc = ZH + 0.95
    for i in range(12):
        a = 2 * math.pi * i / 12
        B.box("wood", (-HWF - 0.07, math.cos(a) * 0.27, zc + math.sin(a) * 0.27), (0.08, 0.17, 0.08), rotm=Matrix.Rotation(-a + math.pi / 2, 3, "X"), bevel=0.006, ref=0.5)
    B.box("sw2", (-HWF - 0.03, 0, zc), (0.03, 0.46, 0.46))
    B.box("wood", (-HWF - 0.07, 0, zc), (0.05, 0.04, 0.52), ref=0.5)
    B.box("wood", (-HWF - 0.07, 0, zc), (0.05, 0.52, 0.04), ref=0.5)
    for face, d, u in (("+x", HW + 2 * TW, 0.0), ("-y", TW, TX), ("+y", TW, TX)):                          # the tower: one small leaded window a floor
        for v in (1.9, 4.45, 7.05):
            leaded(B, face, d, u, v, w=0.5, h=0.95)


# ------------------------------------------------------------------ the front: door, steps, porch
def door(B):
    """The broad oak double door, centred, up three stone steps, under a small gabled tiled porch on two oak posts."""
    x = -HW - 0.03
    h, half = 2.35, 0.75
    B.box("sw0", (-HW - 0.005, 0, Z0 + h / 2), (0.04, 2 * half, h))
    for sy in (-1, 1):
        for i in range(3):
            y = sy * (0.012 + (i + 0.5) * (half - 0.012) / 3)
            B.box("wood", (x, y, Z0 + h / 2 - 0.02), (0.06, (half - 0.012) / 3 - 0.01, h - 0.05), bevel=0.008, orient="long", ref=1.0)
        for z in (0.5, 1.7):
            B.box("sw1", (x - 0.04, sy * 0.38, Z0 + z), (0.02, 0.7, 0.09))
    B.box("sw1", (x - 0.06, 0.0, Z0 + 1.1), (0.04, 0.05, 0.3))
    for sy in (-1, 1):
        B.box("wood", (x + 0.01, sy * (half + 0.1), Z0 + h / 2 + 0.05), (0.14, 0.18, h + 0.12), bevel=0.012, orient="long", ends=True)
    B.box("wood", (x + 0.01, 0, Z0 + h + 0.1), (0.14, 2 * half + 0.45, 0.2), bevel=0.012, orient="long", ends=True)
    for d, hh in ((0.45, 0.45), (0.85, 0.30), (1.25, 0.15)):                                              # three stone steps
        B.box("stone", (-HW - d / 2, 0, hh / 2), (d, 1.9, hh), bevel=0.02, edges="vtop", ref=0.8, jitter=0.004)
    # the porch
    px, y0, ze, zr = -HW - 1.55, 1.15, 2.4, 3.1
    for s in (-1, 1):
        B.box("wood", (px, s * 1.0, ze / 2), (0.16, 0.16, ze), bevel=0.015, orient="long", ends=True)
        B.box("stone", (px, s * 1.0, 0.07), (0.34, 0.34, 0.14), bevel=0.02, ref=0.6)
        A, Bp = Vector((-HW, s * y0, ze)), Vector((px - 0.15, s * y0, ze))
        Cp, Dp = Vector((px - 0.15, 0.0, zr)), Vector((-HW, 0.0, zr))
        n_ = Vector((0, s * (zr - ze), y0)).normalized()
        B.assign([B.quad([B.bm.verts.new(A), B.bm.verts.new(Bp), B.bm.verts.new(Cp), B.bm.verts.new(Dp)], n_)], "tile", ref=2.4)
        dz = Vector((0, 0, -0.06))
        B.assign([B.quad([B.bm.verts.new(A + dz), B.bm.verts.new(Bp + dz), B.bm.verts.new(Cp + dz), B.bm.verts.new(Dp + dz)], -n_)], "wood", ref=1.0)
        B.beam((px - 0.12, s * y0, ze), (px - 0.12, 0.0, zr), 0.07, 0.12, bevel=0.01)
    B.box("wood", (px, 0, ze - 0.05), (0.14, 2.3, 0.18), bevel=0.012, orient="long", ends=True)                 # the tie beam across the posts
    B.assign([B.quad([B.bm.verts.new((px - 0.15, -y0, ze)), B.bm.verts.new((px - 0.15, y0, ze)), B.bm.verts.new((px - 0.15, 0, zr))], (-1, 0, 0))], "wood", ref=1.5)     # the boarded gable
    for s in (-1, 1):
        B.beam((px, s * 1.0, ze - 0.55), (px, s * 0.15, ze - 0.12), 0.08, 0.1, bevel=0.01)
    C.frustum(B, "tile", (px - 0.17, 0, zr + 0.03), (-HW, 0, zr + 0.03), 0.05, 0.05, n=6, ref=0.6)


# ------------------------------------------------------------------ roofs
def hall_roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "tile", s, XF, XB, ROOF_HW, ZE, PITCH, TILE_T, 3.0, under="wood", ends=True)
    n = int((XB - XF) / 0.3)
    for i in range(n):
        xa, xb = XF + (XB - XF) * i / n, XF + (XB - XF) * (i + 1) / n
        r = 0.13 if i % 2 else 0.125
        C.frustum(B, "tile", (xa, 0, ZR + 0.04), (xb + 0.01, 0, ZR + 0.04), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for s in (-1, 1):                                                        # the front bargeboards
        B.beam((XF + 0.02, s * (ROOF_HW + 0.06), ZE - 0.1 - 0.07 * PITCH), (XF + 0.02, 0.0, ZR + 0.06), 0.06, 0.15, bevel=0.008)
    for sy in (-1, 1):
        for x in np.linspace(-HW + 0.4, HW - 0.4, 6):
            B.box("wood", (x, sy * (ROOF_HW - 0.1), ZE + 0.02), (0.08, 0.3, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)


def tower_roof(B):
    """A steep tiled pyramid with a plain iron arrow weathervane on its point."""
    he = TW + 0.38
    zb = ZT - 0.2
    za = zb + he * TP
    tv = 0.12
    cx = TX
    corners = [(cx - he, -he), (cx + he, -he), (cx + he, he), (cx - he, he)]
    apex = Vector((cx, 0.0, za))
    u0, v0, u1, v1 = bh.tile_uv_rect("tile")
    ref = 3.6
    for i in range(4):
        (ax, ay), (bx_, by) = corners[i], corners[(i + 1) % 4]
        a, b = Vector((ax, ay, zb)), Vector((bx_, by, zb))
        mid = (a + b) / 2
        out = Vector((mid.x - cx, mid.y, 0)).normalized()
        n_out = (out * TP + Vector((0, 0, 1))).normalized()
        sh = Vector((0, 0, tv))
        f = B.quad([B.bm.verts.new(a + sh), B.bm.verts.new(b + sh), B.bm.verts.new(apex + sh)], n_out)
        e = (b - a).normalized()
        up = (apex - mid).normalized()
        ou, ov = rng.random() * 0.1, rng.random() * 0.1
        for l in f.loops:
            q = l.vert.co - (a + sh)
            l[B.uv].uv = (u0 + (ou + min(0.95, max(0.0, q.dot(e) / ref))) * (u1 - u0), v0 + (ov + min(0.95, max(0.0, q.dot(up) / ref))) * (v1 - v0))
        f[B.kind] = bh.KIND["tile"]
        B.assign([B.quad([B.bm.verts.new(a), B.bm.verts.new(b), B.bm.verts.new(apex)], -n_out)], "wood", ref=2.0)
        B.assign([B.quad([B.bm.verts.new(a), B.bm.verts.new(b), B.bm.verts.new(b + sh), B.bm.verts.new(a + sh)], out)], "tile", ref=2.0)
        B.beam(a + sh * 1.1, apex + sh * 1.1, 0.09, 0.12, tile="tile", bevel=0.01)                      # the hip tile
    # the weathervane: a rod, a plain arrow along the ridge line, a bar across it, and a ball
    top = apex + Vector((0, 0, tv))
    C.frustum(B, "sw1", top, top + Vector((0, 0, 0.9)), 0.03, 0.02, n=6)
    B.box("sw1", top + Vector((0, 0, 0.12)), (0.14, 0.14, 0.14), bevel=0.02)
    za2 = top + Vector((0, 0, 0.62))
    B.box("sw1", za2, (0.95, 0.03, 0.04))
    B.box("sw1", za2 + Vector((0.55, 0, 0)), (0.2, 0.1, 0.03), rotm=Matrix.Rotation(math.pi / 4, 3, "Z"))
    B.box("sw1", za2 + Vector((0.55, 0, 0)), (0.2, 0.1, 0.03), rotm=Matrix.Rotation(-math.pi / 4, 3, "Z"))
    for dz in (-0.07, 0.07):
        B.box("sw1", za2 + Vector((-0.45, 0, dz)), (0.16, 0.03, 0.12), rotm=Matrix.Rotation(0.0, 3, "Z"))
    B.box("sw1", top + Vector((0, 0, 0.42)), (0.03, 0.55, 0.03))
    C.sphere(B, "sw1", top + Vector((0, 0, 0.93)), (0.045, 0.045, 0.045), seg=6, rings=4, ref=0.3)


SMOKE = None


def chimney(B):
    """One brick stack through the ridge in the back half of the roof, near the tower, with a stone cap and two clay pots."""
    global SMOKE
    z0 = ZA - 0.9
    x0, x1 = STACK_X - 0.4, STACK_X + 0.4
    for fx in (x0, x1):
        C.panel_wall(B, "brick", (fx, -0.45, 0), (fx, 0.45, 0), z0, STACK_TOP, (1 if fx == x1 else -1, 0, 0), ref=1.6, du=0.9, dv=1.2, row=BRICK_ROW)
    for sy in (-1, 1):
        C.panel_wall(B, "brick", (x0, sy * 0.45, 0), (x1, sy * 0.45, 0), z0, STACK_TOP, (0, sy, 0), ref=1.6, du=0.8, dv=1.2, row=BRICK_ROW)
    B.box("stone", (STACK_X, 0, STACK_TOP - 0.1), (0.94, 1.04, 0.1), bevel=0.01, ref=0.8)
    B.box("stone", (STACK_X, 0, STACK_TOP + 0.02), (0.88, 0.98, 0.12), bevel=0.01, ref=0.8)
    for sy in (-1, 1):
        C.frustum(B, "sw3", (STACK_X, sy * 0.2, STACK_TOP + 0.08), (STACK_X, sy * 0.2, STACK_TOP + 0.34), 0.13, 0.1, n=8, smooth=True)
        C.frustum(B, "sw3", (STACK_X, sy * 0.2, STACK_TOP + 0.34), (STACK_X, sy * 0.2, STACK_TOP + 0.48), 0.1, 0.14, n=8, smooth=True)
        B.box("sw0", (STACK_X, sy * 0.2, STACK_TOP + 0.49), (0.18, 0.18, 0.02))
    SMOKE = Vector((STACK_X, 0.0, STACK_TOP + 0.6))


def ground(B):
    x0, x1, y0, y1 = -HW - 4.0, TX + TW + 2.6, -HD - 2.8, HD + 2.8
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
    for _ in range(36):                                               # tufts of grass
        tx, ty = rng.uniform(x0 + 0.5, x1 - 0.5), rng.uniform(y0 + 0.5, y1 - 0.5)
        if (-HW - 0.2 < tx < TX + TW + 0.2 and abs(ty) < HD + 0.3) or (tx < -HW and abs(ty) < 1.6):
            continue
        for k in range(5):
            a = rng.uniform(0, 2 * math.pi)
            lean = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.05, 0.18)
            base = Vector((tx + rng.uniform(-0.05, 0.05), ty + rng.uniform(-0.05, 0.05), 0.012))
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.02
            f = B.quad([B.bm.verts.new(base - side), B.bm.verts.new(base + side), B.bm.verts.new(base + lean + Vector((0, 0, rng.uniform(0.2, 0.38))))], lean + Vector((0, 0, 0.5)))
            for l in f.loops:
                l[B.uv].uv = (u0 + rng.random() * 0.3 * (u1 - u0), v0 + rng.random() * 0.3 * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]


def build():
    B = C.Builder()
    ground(B)
    walls(B)
    tower_walls(B)
    frame(B)
    windows(B)
    door(B)
    hall_roof(B)
    tower_roof(B)
    chimney(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("plaster", "timber", "tile", "stone", "brick")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["plaster"]:
        wd = (1 - bh._sm(0.4, 1.4, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["plaster"], 0.9 * wd + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z * 0.6)), 0.6))
        rgb = to_dark(rgb, DK["plaster"], 0.5 * bh._sm(FLOOR - 0.5, FLOOR, p.z) * (1 - bh._sm(FLOOR, FLOOR + 0.1, p.z)))
        if p.x > STACK_X - 1.0 and p.x < STACK_X + 1.0 and p.z > ZH:
            rgb = to_dark(rgb, DK["plaster"], 0.4 * bh.vnoise3(p, 0.4))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.2 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.3, 1.0, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    elif kd == K["stone"]:
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.4) * (1 - bh._sm(0.1, 1.0, p.z))
        rgb = to_dark(rgb, DK["stone"], 0.7 * m + 0.25 * bh.vnoise3(p, 0.35))
    elif kd == K["brick"]:
        so = min(1.0, bh._sm(STACK_TOP - 1.4, STACK_TOP, p.z) + 0.3 * bh.vnoise3(p, 0.2))
        k_ = 1 - 0.8 * so
        rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:                                                  # the north (modelled +y) slope: moss
            m = max(0.0, bh.vnoise3(p, 0.6) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.35 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.5 * m))
        rgb = to_dark(rgb, DK["tile"], 0.4 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
        if abs(p.x - STACK_X) < 1.4 and n.z > 0:                                     # soot on the tiles round the stack
            rgb = to_dark(rgb, DK["tile"], 0.8 * (1 - bh._sm(0.2, 1.4, abs(p.x - STACK_X))))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "guildhall-timber.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "plaster": lambda h, w: C.swatch_cell("plaster", h, w, PAL["plaster"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "brick": lambda h, w: C.tex_brick(h, w, PAL["brick"]),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["base"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("GUILDHALL_TRIANGLES", tris)
    print("GUILDHALL_BYTES", os.path.getsize(out))
    print("GUILDHALL_OUT", out)


if __name__ == "__main__":
    main()
