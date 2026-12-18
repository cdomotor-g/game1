"""The Manor (building id "manor", model id "manor-stone"), built to its look sheet and spec:
docs/art/sheets/manor.png and manor.md.

    blender --background --python tools/blender/build_manor.py -- [--out PATH]

Two storeys of dressed pale stone, symmetrical, 9.34 m long and 5.1 m deep, stone quoins, under a red tile HIP roof at 38 degrees with
a short ridge. An oak door centred on the front long side, up three stone steps under a small gabled stone porch on two round
columns. Front: two tall small-paned glazed windows each side of the door; upstairs a blank carved stone panel over the door and
two windows each side (four, not five). Two tall stone stacks with clay pots, one near each end of the ridge (`smoke_point` and
`smoke_point_2`). Each end: two windows on each floor. Back: five windows upstairs, four below. A one-storey kitchen wing joined at
the back right corner running back under its own tiled gable roof, a plank back door and a small chimney on its far gable
(`smoke_point_3`). A low stone wall round a kitchen garden of vegetable rows beside the wing.

Slips in the sheet, fixed as the spec says: four ground-floor windows on the back (the wing hides some), and the wing's chimney on
its far gable.

The door is on the LONG front, so the hall does not turn (`front: "gable"` stays off): the eave is a full storey above the door and
the door has its own gabled porch (docs/art/LOOK.md). Modelled directly in its final frame: the front faces glTF +z (Blender -Y),
`walls` is [9.34, 5.1] and `doorAt` is 0. The wing, garden and porch stand outside the hall, as the built model's do. No ground
patch: everything is inside the 4-cell rhombus.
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

bh.rng.seed(139)
rng = bh.rng

W, D = 9.34, 5.1
HW, HD = W / 2, D / 2
FLOOR = 3.0
ZH = 6.0
PITCH = 0.781                       # 38 degrees
EAVE = 0.45
ROOF_HW = HD + EAVE                 # half depth of the roof at the eaves
ROOF_HL = HW + EAVE                 # half length
ZE = ZH - EAVE * PITCH
RIDGE_HL = ROOF_HL - ROOF_HW        # the short ridge: half its length (hip roof)
ZA = ZE + ROOF_HW * PITCH
TV = 0.12                           # the tile's thickness, vertically
ZR = ZA + TV
STACK_X = 1.9
STACK_TOP = ZR + 1.9
# the kitchen wing, flush with the right end, running back
WING_X0, WING_X1 = HW - 3.4, HW
WING_Y0, WING_Y1 = HD, HD + 3.0
WING_H = 3.0
WING_HW = (WING_X1 - WING_X0) / 2
WING_CX = (WING_X0 + WING_X1) / 2
WING_ROOF_HW = WING_HW + 0.3
WING_ZE = WING_H - 0.3 * PITCH
WING_ZA = WING_ZE + WING_ROOF_HW * PITCH
GARDEN = (-1.3, 1.1, WING_Y0 + 0.3, WING_Y1 - 0.2)

TILES = {
    "stone": (0, 256, 256, 512),
    "dressed": (256, 256, 512, 512),
    "tile": (0, 0, 256, 256),
    "rubble": (256, 128, 512, 256),
    "chimney": (256, 40, 384, 128),
    "wood": (384, 40, 512, 128),
}
PAL = C.palette("manor")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: door recess
    (0.15, 0.15, 0.17),      # 1 iron: hinges, knocker
    (0.12, 0.15, 0.17),      # 2 window glass, dark
    PAL["ground"]["dark"],   # 3 garden soil
    (0.26, 0.38, 0.14),      # 4 vegetable green (no palette entry: judged by eye from the sheet)
    PAL["pot"]["base"],      # 5 clay pots
]
ASHLAR_ROWS = 9


# ------------------------------------------------------------------ helpers
def bx(B, face, tile, u, v, n, w, t, h, **kw):
    """A box on a wall of the hall: `u` along it (right as you look at it), v height, n out of the wall, w wide, t thick, h tall."""
    if face == "F":
        return B.box(tile, (u, -(HD + n), v), (w, t, h), **kw)
    if face == "B":
        return B.box(tile, (-u, HD + n, v), (w, t, h), **kw)
    if face == "R":
        return B.box(tile, (HW + n, u, v), (t, w, h), **kw)
    return B.box(tile, (-(HW + n), -u, v), (t, w, h), **kw)


def tile_panel(B, a, b, c, d, n, tile="tile", ref=3.0, nu=1, nv=1):
    """A sloping panel (quad abcd, or a triangle when c == d) in tile at true scale, split into nu x nv pieces."""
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
            ou, ov = rng.random() * 0.3, rng.random() * 0.3
            if tile == "tile":                              # the pantile swatch has 30 rows and columns: keep every panel on the same grid
                ou, ov = 0.0, 0.0
            for l in f.loops:
                q = l.vert.co - a
                l[B.uv].uv = (u0 + (ou + min(0.98 - ou, max(0.0, q.dot(e) / ref))) * (u1 - u0), v0 + (ov + min(0.98 - ov, max(0.0, q.dot(up) / ref))) * (v1 - v0))
            f[B.kind] = bh.KIND[tile]


# ------------------------------------------------------------------ the hall
def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "stone", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0, ZH, (0, sy, 0), ref=2.2, du=1.3, dv=1.2)
    for sx in (-1, 1):
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0, ZH, (sx, 0, 0), ref=2.2, du=1.3, dv=1.2)
    # dressed quoins up the four corners, long and short in turn
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i in range(int(ZH / 0.42)):
                a, b = (0.55, 0.32) if i % 2 == 0 else (0.32, 0.55)
                B.box("dressed", (sx * (HW - a / 2 + 0.04), sy * (HD - b / 2 + 0.04), 0.21 + i * 0.42), (a, b, 0.38), ref=(0.8, 0.8), jitter=0.005)
    # the string course between the floors, a plinth course, and the eaves cornice
    for sy in (-1, 1):
        B.box("dressed", (0, sy * (HD + 0.05), FLOOR), (W + 0.12, 0.12, 0.2), bevel=0.012, orient="long", ref=(2.4, 0.4))
        B.box("dressed", (0, sy * (HD + 0.04), 0.14), (W + 0.1, 0.1, 0.28), bevel=0.012, orient="long", ref=(2.4, 0.4))
        B.box("dressed", (0, sy * (HD + 0.12), ZH - 0.1), (W + 0.3, 0.26, 0.24), bevel=0.012, orient="long", ref=(2.4, 0.5))
    for sx in (-1, 1):
        B.box("dressed", (sx * (HW + 0.05), 0, FLOOR), (0.12, D + 0.12, 0.2), bevel=0.012, orient="long", ref=(2.4, 0.4))
        B.box("dressed", (sx * (HW + 0.04), 0, 0.14), (0.1, D + 0.1, 0.28), bevel=0.012, orient="long", ref=(2.4, 0.4))
        B.box("dressed", (sx * (HW + 0.12), 0, ZH - 0.1), (0.26, D + 0.3, 0.24), bevel=0.012, orient="long", ref=(2.4, 0.5))


def glazed(B, face, u, z, w=0.92, h=1.7):
    """A tall small-paned glazed window: a dressed surround, dark glass, a mullion, two transoms, a sill."""
    bx(B, face, "sw2", u, z, 0.0, w - 0.14, 0.04, h - 0.14)
    for s in (-1, 1):
        bx(B, face, "dressed", u + s * (w / 2 - 0.07), z, 0.04, 0.14, 0.08, h, ref=0.6)
    for s in (-1, 1):
        bx(B, face, "dressed", u, z + s * (h / 2 - 0.07), 0.04, w, 0.08, 0.14, ref=0.6)
    bx(B, face, "wood", u, z, 0.05, 0.05, 0.05, h - 0.14, ref=0.3)
    for dz in (-0.28, 0.28):
        bx(B, face, "wood", u, z + dz, 0.05, w - 0.14, 0.05, 0.04, ref=0.3)
    bx(B, face, "dressed", u, z - h / 2 - 0.05, 0.08, w + 0.24, 0.16, 0.09, ref=0.6)


def windows(B):
    for u in (-3.45, -1.75, 1.75, 3.45):                          # the front: two each side of the door below, two each side above
        glazed(B, "F", u, 1.75)
        glazed(B, "F", u, 4.55)
    # the blank carved stone panel over the door: a raised, framed panel
    bx(B, "F", "dressed", 0.0, 4.55, 0.04, 1.5, 0.08, 1.05, bevel=0.012, ref=0.9)
    bx(B, "F", "stone", 0.0, 4.55, 0.09, 1.28, 0.04, 0.83, ref=0.9)
    for dz in (-0.35, 0.35):
        bx(B, "F", "dressed", 0.0, 4.55 + dz, 0.115, 1.1, 0.03, 0.05, ref=0.4)
    for face in ("R", "L"):                                       # each end: two windows on each floor
        for u in (-0.95, 0.95):
            glazed(B, face, u, 1.75)
            glazed(B, face, u, 4.55)
    for u in (-3.6, -1.8, 0.0, 1.8, 3.6):                         # the back: five upstairs, four below (the wing hides some)
        glazed(B, "B", u, 4.55)
    for u in (3.6, 1.8, 0.0, -1.8):
        glazed(B, "B", u, 1.75)


def porch(B):
    """The oak door, up three stone steps, under a small gabled stone porch on two round columns."""
    y = -HD
    B.box("sw0", (0, y + 0.04, 1.28), (1.34, 0.08, 2.56))
    for i in range(2):
        B.box("wood", (-0.32 + i * 0.64, y - 0.04, 1.25), (0.62, 0.07, 2.5), bevel=0.01, orient="long", ref=1.0)
    for sx in (-1, 1):
        for pz, ph in ((0.7, 0.78), (1.75, 0.8)):
            B.box("wood", (sx * 0.32, y - 0.09, pz), (0.44, 0.03, ph), bevel=0.008, ref=0.6)
    B.box("sw1", (0.1, y - 0.1, 1.1), (0.14, 0.03, 0.14))
    for sx in (-1, 1):
        B.box("dressed", (sx * 0.78, y - 0.06, 1.3), (0.2, 0.14, 2.6), bevel=0.012, orient="long", ref=0.8)
    B.box("dressed", (0, y - 0.06, 2.65), (1.76, 0.14, 0.2), bevel=0.012, ref=0.8)
    for d, hh in ((0.45, 0.45), (0.85, 0.30), (1.25, 0.15)):               # three steps
        B.box("dressed", (0, y - d / 2 - 0.0, hh / 2), (2.0, d + 0.0, hh), bevel=0.02, edges="vtop", ref=0.8, jitter=0.004)
    # two round columns carrying a gabled stone roof
    cy = y - 1.5
    for sx in (-1, 1):
        x = sx * 0.95
        C.frustum(B, "dressed", (x, cy, 0.45), (x, cy, 0.62), 0.27, 0.22, n=10, ref=0.6)
        C.frustum(B, "dressed", (x, cy, 0.62), (x, cy, 3.02), 0.18, 0.155, n=12, ref=(0.8, 2.0), smooth=True)
        C.frustum(B, "dressed", (x, cy, 3.02), (x, cy, 3.18), 0.155, 0.25, n=12, ref=0.5, smooth=True)
        B.box("dressed", (x, cy, 3.22), (0.5, 0.5, 0.08), bevel=0.008, ref=0.5)
    B.box("dressed", (0, cy, 3.34), (2.55, 0.34, 0.16), bevel=0.012, ref=(1.2, 0.4))                 # the entablature
    B.box("dressed", (0, y - 0.75, 3.34), (2.55, 1.5, 0.16), bevel=0.012, ref=(1.2, 0.8))
    ridge = 4.15
    for s in (-1, 1):
        A, Bp = Vector((s * 1.4, y, 3.42)), Vector((s * 1.4, cy - 0.16, 3.42))
        Cp, Dp = Vector((0, cy - 0.16, ridge)), Vector((0, y, ridge))
        n_ = Vector((s * (ridge - 3.42), 0, 1.4)).normalized()
        tile_panel(B, A, Bp, Cp, Dp, n_, tile="dressed", ref=2.6)
        dz = Vector((0, 0, -0.06))
        B.assign([B.quad([B.bm.verts.new(A + dz), B.bm.verts.new(Bp + dz), B.bm.verts.new(Cp + dz), B.bm.verts.new(Dp + dz)], -n_)], "dressed", ref=1.5)
    C.prism(B, "dressed", [(-1.4, 3.42), (1.4, 3.42), (0, ridge)], cy - 0.3, cy - 0.12, ref=1.0)          # the pediment
    B.box("dressed", (0, cy - 0.22, ridge + 0.05), (0.3, 0.3, 0.14), bevel=0.01, ref=0.4)


# ------------------------------------------------------------------ roofs and stacks
def hip_roof(B):
    """The hip roof: two long slopes and two hips, tile at true scale, a soffit, a short ridge and hip ridge tiles."""
    # eave corners and ridge ends
    fl, fr = Vector((-ROOF_HL, -ROOF_HW, ZE)), Vector((ROOF_HL, -ROOF_HW, ZE))
    bl, br = Vector((-ROOF_HL, ROOF_HW, ZE)), Vector((ROOF_HL, ROOF_HW, ZE))
    rl_f, rr_f = Vector((-RIDGE_HL, 0, ZA)), Vector((RIDGE_HL, 0, ZA))
    sh = Vector((0, 0, TV))
    k = PITCH
    # front slope (a trapezoid: eave edge fl-fr up to the ridge rl-rr)
    tile_panel(B, fl + sh, fr + sh, rr_f + sh, rl_f + sh, Vector((0, -k, 1)).normalized(), nu=4, nv=2)
    tile_panel(B, br + sh, bl + sh, rl_f + sh, rr_f + sh, Vector((0, k, 1)).normalized(), nu=4, nv=2)
    # the two hips (triangles, apex joining each end of the ridge)
    tile_panel(B, fr + sh, br + sh, rr_f + sh, rr_f + sh, Vector((k, 0, 1)).normalized(), nu=2, nv=2)
    tile_panel(B, bl + sh, fl + sh, rl_f + sh, rl_f + sh, Vector((-k, 0, 1)).normalized(), nu=2, nv=2)
    # the soffit and the drip edges
    B.assign([B.quad([B.bm.verts.new(fl), B.bm.verts.new(fr), B.bm.verts.new(br), B.bm.verts.new(bl)], (0, 0, -1))], "dressed", ref=3.0)
    for a, b, o in ((fl, fr, (0, -1, 0)), (fr, br, (1, 0, 0)), (br, bl, (0, 1, 0)), (bl, fl, (-1, 0, 0))):
        B.assign([B.quad([B.bm.verts.new(a), B.bm.verts.new(b), B.bm.verts.new(b + sh), B.bm.verts.new(a + sh)], o)], "tile", ref=2.0)
    C.frustum(B, "tile", (-RIDGE_HL, 0, ZR + 0.03), (RIDGE_HL, 0, ZR + 0.03), 0.13, 0.13, n=8, ref=(2.0, 0.6), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):                                                    # the hip ridges, down to the corners
        for sy in (-1, 1):
            B.beam(Vector((sx * RIDGE_HL, 0, ZR + 0.03)), Vector((sx * ROOF_HL, sy * ROOF_HW, ZE + TV + 0.03)), 0.12, 0.14, tile="tile", bevel=0.0)


SMOKES = []


def stack(B, x, y, top, base, w=0.8, d=1.0, pots=2, size_note=None):
    """A tall stone stack with a corbelled cap and clay pots."""
    x0, x1 = x - w / 2, x + w / 2
    y0, y1 = y - d / 2, y + d / 2
    for fx, nx in ((x0, -1), (x1, 1)):
        C.panel_wall(B, "chimney", (fx, y0, 0), (fx, y1, 0), base, top, (nx, 0, 0), ref=2.2, du=1.1, dv=1.2)
    for fy, ny in ((y0, -1), (y1, 1)):
        C.panel_wall(B, "chimney", (x0, fy, 0), (x1, fy, 0), base, top, (0, ny, 0), ref=2.2, du=0.9, dv=1.2)
    B.box("dressed", (x, y, top - 0.12), (w + 0.16, d + 0.16, 0.1), bevel=0.01, ref=0.8)
    B.box("dressed", (x, y, top + 0.02), (w + 0.1, d + 0.1, 0.12), bevel=0.01, ref=0.8)
    xs = [x] if pots == 1 else [x - 0.2, x + 0.2]
    for px in xs:
        C.frustum(B, "sw5", (px, y, top + 0.08), (px, y, top + 0.36), 0.13, 0.1, n=8, smooth=True)
        C.frustum(B, "sw5", (px, y, top + 0.36), (px, y, top + 0.52), 0.1, 0.14, n=8, smooth=True)
        B.box("sw0", (px, y, top + 0.53), (0.18, 0.18, 0.02))
    return Vector((x, y, top + 0.64))


def stacks(B):
    for sx in (-1, 1):
        p = stack(B, sx * STACK_X, 0.0, STACK_TOP, ZH + 0.5, w=0.85, d=1.05)
        SMOKES.append(("smoke_point" if sx > 0 else "smoke_point_2", p))


# ------------------------------------------------------------------ the kitchen wing and the garden
def wing(B):
    """A one-storey kitchen wing joined at the back right corner, its own tiled gable roof running back, a plank back door in its
    far gable and a small chimney on that gable."""
    x0, x1, y0, y1 = WING_X0, WING_X1, WING_Y0, WING_Y1
    for sx, xx in ((-1, x0), (1, x1)):
        C.panel_wall(B, "rubble", (xx, y0, 0), (xx, y1, 0), 0, WING_H, (sx, 0, 0), ref=2.2, du=1.2, dv=1.1)
    peak = lambda u: WING_H + (WING_HW - abs(-WING_HW + 2 * WING_HW * u)) * PITCH
    C.panel_wall(B, "rubble", (x0, y1, 0), (x1, y1, 0), 0, WING_H + 0.001, (0, 1, 0), ref=2.2, du=1.15, dv=1.1)
    C.panel_wall(B, "rubble", (x0, y1, 0), (x1, y1, 0), WING_H, 0, (0, 1, 0), ref=2.2, du=WING_HW / 2, top_fn=peak)
    for sx, xx in ((-1, x0), (1, x1)):
        for sy, yy in ((1, y1),):
            for i in range(int(WING_H / 0.42)):
                a, b = (0.5, 0.3) if i % 2 == 0 else (0.3, 0.5)
                B.box("dressed", (xx - sx * (a / 2 - 0.04), yy - (b / 2 - 0.04), 0.21 + i * 0.42), (a, b, 0.38), ref=(0.8, 0.8), jitter=0.005)
    # the plank back door in the far gable, up one step, and a small window in the right side
    cx = WING_CX
    B.box("sw0", (cx, y1 - 0.04, 1.05), (0.98, 0.08, 2.1))
    for i in range(4):
        B.box("wood", (cx - 0.375 + i * 0.25, y1 + 0.04, 1.03), (0.24, 0.06, 2.04), bevel=0.008, orient="long", ref=1.0)
    for z in (0.5, 1.6):
        B.box("sw1", (cx, y1 + 0.075, z), (0.95, 0.025, 0.09))
    for sx in (-1, 1):
        B.box("dressed", (cx + sx * 0.56, y1 + 0.06, 1.1), (0.15, 0.13, 2.25), bevel=0.012, orient="long", ref=0.8)
    B.box("dressed", (cx, y1 + 0.06, 2.2), (1.3, 0.13, 0.15), bevel=0.012, ref=0.8)
    B.box("dressed", (cx, y1 + 0.4, 0.09), (1.4, 0.7, 0.18), bevel=0.02, edges="vtop", ref=0.8)
    yy = (y0 + y1) / 2 + 0.2
    B.box("sw2", (x1 + 0.01, yy, 1.6), (0.04, 0.5, 0.6))
    B.box("dressed", (x1 + 0.04, yy, 1.28), (0.14, 0.72, 0.08), ref=0.4)
    for dz in (-1, 1):
        B.box("dressed", (x1 + 0.04, yy, 1.6 + dz * 0.34), (0.1, 0.62, 0.08), ref=0.4)
    for dy in (-1, 1):
        B.box("dressed", (x1 + 0.04, yy + dy * 0.28, 1.6), (0.1, 0.08, 0.6), ref=0.4)
    # its gable roof: two slopes and a ridge running back, the tile coming right up to the hall's wall
    ridge_x = cx
    for s in (-1, 1):
        a = Vector((cx + s * WING_ROOF_HW, y0, WING_ZE))
        b = Vector((cx + s * WING_ROOF_HW, y1 + 0.3, WING_ZE))
        c = Vector((cx, y1 + 0.3, WING_ZA))
        d = Vector((cx, y0, WING_ZA))
        sh = Vector((0, 0, TV))
        n_ = Vector((s * PITCH, 0, 1)).normalized()
        tile_panel(B, a + sh, b + sh, c + sh, d + sh, n_, nu=3, nv=2)
        B.assign([B.quad([B.bm.verts.new(a), B.bm.verts.new(b), B.bm.verts.new(c), B.bm.verts.new(d)], -n_)], "dressed", ref=3.0)
        B.assign([B.quad([B.bm.verts.new(a), B.bm.verts.new(b), B.bm.verts.new(b + sh), B.bm.verts.new(a + sh)], (s, 0, 0))], "tile", ref=2.0)
        B.assign([B.quad([B.bm.verts.new(b), B.bm.verts.new(c), B.bm.verts.new(c + sh), B.bm.verts.new(b + sh)], (0, 1, 0))], "tile", ref=2.0)
    C.frustum(B, "tile", (cx, y0, WING_ZA + TV + 0.03), (cx, y1 + 0.3, WING_ZA + TV + 0.03), 0.12, 0.12, n=8, ref=(2.0, 0.6), smooth=True, rot=math.pi / 8)
    for s in (-1, 1):
        B.beam((cx + s * (WING_ROOF_HW + 0.04), y1 + 0.32, WING_ZE - 0.05), (cx, y1 + 0.32, WING_ZA + TV + 0.04), 0.06, 0.13, tile="wood", bevel=0.0)
    p = stack(B, cx, y1 - 0.3, WING_ZA + 1.1, WING_ZA - 0.5, w=0.6, d=0.6, pots=1)
    SMOKES.append(("smoke_point_3", p))


def garden(B):
    """A low stone wall round a kitchen garden beside the wing, with rows of vegetables inside."""
    x0, x1, y0, y1 = GARDEN
    h, t = 0.55, 0.4
    for (ax, ay, bx_, by) in ((x0, y0, x0, y1), (x0, y1, x1, y1), (x1, y0, x1, y1)):
        L = math.hypot(bx_ - ax, by - ay)
        rot = Matrix.Rotation(math.atan2(by - ay, bx_ - ax), 3, "Z")
        B.box("rubble", ((ax + bx_) / 2, (ay + by) / 2, h / 2), (L, t, h), rotm=rot, bevel=0.02, edges="vtop", ref=(1.6, 0.55), jitter=0.01)
        k = max(1, int(L / 0.55))
        for i in range(k):
            px, py = ax + (bx_ - ax) * (i + 0.5) / k, ay + (by - ay) * (i + 0.5) / k
            B.box("dressed", (px, py, h + 0.04), (L / k - 0.02, t + 0.04, 0.09 + rng.uniform(0, 0.04)), rotm=rot, ref=0.4)
    # the soil, and five rows of vegetables: low ridges with plants along them
    B.assign([B.quad([B.bm.verts.new((x0 + 0.2, y0, 0.05)), B.bm.verts.new((x1 - 0.2, y0, 0.05)), B.bm.verts.new((x1 - 0.2, y1 - 0.2, 0.05)), B.bm.verts.new((x0 + 0.2, y1 - 0.2, 0.05))], (0, 0, 1))], "sw3")
    for i in range(5):
        y = y0 + 0.35 + i * (y1 - y0 - 0.7) / 4
        B.box("sw3", ((x0 + x1) / 2, y, 0.08), (x1 - x0 - 0.6, 0.3, 0.14), ref=0.5)
        k = 7
        for j in range(k):
            x = x0 + 0.4 + j * (x1 - x0 - 0.8) / (k - 1)
            if i % 2 == 0:
                C.sphere(B, "sw4", (x, y, 0.24), (0.14, 0.14, 0.13), seg=6, rings=3, ref=0.3, smooth=False)
            else:
                C.frustum(B, "sw4", (x, y, 0.15), (x, y, 0.42), 0.1, 0.02, n=5, rot=rng.uniform(0, 1))


def build():
    B = C.Builder()
    walls(B)
    windows(B)
    porch(B)
    hip_roof(B)
    stacks(B)
    wing(B)
    garden(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("stone", "dressed", "tile", "chimney")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd in (K["stone"], K["dressed"], K["rubble"]):
        key = "dressed" if kd in (K["dressed"], K["rubble"]) else "stone"
        damp = (1 - bh._sm(0.0, 1.0, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK[key], 0.8 * damp + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.6))
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.45) * (1 - bh._sm(0.1, 0.8, p.z))
        rgb = (rgb[0] * (1 - 0.25 * m), rgb[1] * (1 + 0.02 * m), rgb[2] * (1 - 0.35 * m))
    elif kd == K["chimney"]:
        so = min(1.0, bh._sm(STACK_TOP - 1.6, STACK_TOP, p.z) + 0.3 * bh.vnoise3(p, 0.2)) if p.z > ZR - 0.4 else 0.0
        rgb = to_dark(rgb, DK["chimney"], 0.3 * bh.vnoise3(p, 0.3))
        k_ = 1 - 0.7 * so
        rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:                                       # the north (modelled +y) slopes: moss
            m = max(0.0, bh.vnoise3(p, 0.6) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.35 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.5 * m))
        rgb = to_dark(rgb, DK["tile"], 0.4 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
        if abs(abs(p.x) - STACK_X) < 1.2 and n.z > 0 and abs(p.y) < 1.8:
            rgb = to_dark(rgb, DK["tile"], 0.7 * (1 - bh._sm(0.2, 1.2, abs(abs(p.x) - STACK_X))))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["stone"], 0.3 * bh.vnoise3(p, 0.4))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "manor-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "stone": lambda h, w: C.tex_slabs(h, w, PAL["stone"], rows=ASHLAR_ROWS),
        "dressed": lambda h, w: C.tex_slabs(h, w, PAL["dressed"], rows=5, seed=451),
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "rubble": lambda h, w: C.swatch_cell("stone", h, w, PAL["dressed"]["base"]),
        "chimney": lambda h, w: C.swatch_cell("stone", h, w, PAL["chimney"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
    })
    B = build()
    markers = [(n, tuple(p)) for n, p in SMOKES]

    def weather_only(b):
        C.weather(b, extra, ground=0.3)
    tris = C.export(B, out, arr, weather_only, markers=markers)
    print("MANOR_TRIANGLES", tris)
    print("MANOR_BYTES", os.path.getsize(out))
    print("MANOR_OUT", out)


if __name__ == "__main__":
    main()
