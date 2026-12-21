"""The Cathedral (model id "cathedral-stone"), built to its look sheet and spec: docs/art/sheets/cathedral.png and cathedral.md.

    blender --background --python tools/blender/build_cathedral.py -- [--out PATH]

Exterior only. A long Gothic church of pale honey limestone: a high nave (steep grey lead roof) with lower side aisles under lean-to
roofs, flying buttresses over the aisles, a transept two thirds of the way along (each arm a gable with a pair of tall windows and a
small rose), a rounded east end (apse) ringed by a low ambulatory and three low rounded chapels, two square west towers with tall
slender spires and corner pinnacles, and a slim open-arched lantern tower with its own spire over the crossing. The west front: a
great rose window of geometric glass over a pointed double door of dark oak in a deep archway of stepped mouldings, up two broad
steps, and a small round window in the gable's peak. Glass is geometric only (circles, petals, lattices) in blue, red, gold and green.
NO cross, figure or religious sign anywhere: every finial and spire ends in a plain stone point.

Not in this file (the spec's "Inside" row): the vault, the two organ cases, the bellows room. They are interior pieces for later.

Frame: the door faces glTF +z (Blender -Y); X across, Y along (west front at y = -14, apse tip at y = +17), centred on the footprint
of the body. Numbers are metres. The model's size, tile and holdings are not yet in data/buildings.json (nothing is wired in).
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

bh.rng.seed(2026)
rng = bh.rng

# ------------------------------------------------------------------ the plan (metres)
Y_W, Y_E = -14.0, 10.0           # west front; where the straight body ends and the apse begins
BW, AW = 3.5, 7.0                # nave half width, aisle outer half width
AISLE_Z, AISLE_TOP = 4.6, 6.6    # aisle wall height; height where its lean-to roof meets the nave wall
EAVE, RIDGE = 10.4, 15.5         # nave eave and ridge
TY0, TY1, TX = 0.0, 7.0, 12.0    # transept: y range, half span
TRIDGE = 15.2
TOWER_X0, TOWER_X1 = 2.6, 7.0    # west towers span x from 2.6 to 7.0
TOWER_Y1 = -9.6
TOWER_H = 20.0
APSE_C = Vector((0.0, Y_E, 0.0))

TILES = {
    "stone": (0, 256, 256, 512),
    "dressed": (256, 256, 512, 512),
    "lead": (0, 128, 256, 256),
    "wood": (256, 128, 512, 256),
    "ground": (0, 0, 256, 128),
}
PAL = C.palette("cathedral")
# lead and glass have no swatch yet: lead is judged by eye from the sheet (dull grey), glass is deep geometric colour
LEAD = {"dark": (0.40, 0.40, 0.40), "base": (0.55, 0.54, 0.52), "light": (0.67, 0.66, 0.63)}
GRASS = {"dark": (0.27, 0.28, 0.12), "base": (0.42, 0.42, 0.20), "light": (0.55, 0.53, 0.28)}
STONE_BASE = (0.78, 0.67, 0.49)         # the sheet's honey limestone, lightened a touch for the swatch (painted swatches come out dark here)
DRESSED_BASE = tuple(min(1.0, c * 1.13) for c in STONE_BASE)
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: openings, door recess, lead came
    (0.15, 0.15, 0.17),      # 1 iron: hinges, straps
    (0.10, 0.20, 0.55),      # 2 glass blue
    (0.58, 0.10, 0.10),      # 3 glass red
    (0.80, 0.60, 0.16),      # 4 glass gold
    (0.10, 0.40, 0.24),      # 5 glass green
]
GLASS = ["sw2", "sw3", "sw4", "sw5"]


# ------------------------------------------------------------------ a frame on a wall: u along it, z up, n out of it
class Fr:
    def __init__(self, origin, normal):
        self.O = Vector(origin)
        self.N = Vector(normal).normalized()
        self.Z = Vector((0, 0, 1))
        self.U = self.N.cross(self.Z)          # U x N = Z: right handed
        self.rot = Matrix(((self.U.x, self.N.x, 0), (self.U.y, self.N.y, 0), (self.U.z, self.N.z, 1)))

    def pt(self, u, z, n=0.0):
        return self.O + self.U * u + self.Z * z + self.N * n

    def box(self, B, tile, u, z, n, w, t, h, theta=0.0, **kw):
        rm = self.rot if not theta else self.rot @ Matrix.Rotation(theta, 3, "Y")
        return B.box(tile, self.pt(u, z, n), (w, t, h), rotm=rm, **kw)

    def seg(self, B, tile, a, b, n, thick, depth, **kw):
        """A box along the line from a=(u, z) to b=(u, z), `depth` out of the wall, `thick` across the line."""
        du, dz = b[0] - a[0], b[1] - a[1]
        return self.box(B, tile, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, n, math.hypot(du, dz), depth, thick,
                        theta=-math.atan2(dz, du), **kw)

    def poly(self, B, tile, pts, n, ref=0.8):
        f = B.quad([B.bm.verts.new(self.pt(u, z, n)) for u, z in pts], self.N)
        B.assign([f], tile, ref=ref)
        return f


def frame_at(p0, p1):
    """A frame on the wall running from p0 to p1 (plan points), facing away from the body's middle (outward)."""
    a, b = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
    mid = (a + b) / 2
    d = (b - a).normalized()
    n = Vector((d.y, -d.x, 0))
    if n.dot(Vector((mid.x, mid.y - 3.0, 0))) < 0:
        n = -n
    return Fr(mid, n)


# ------------------------------------------------------------------ surfaces
def slope(B, tile, A, Bq, Cq, D, ref=3.0, du=1.8, dv=1.8):
    """A planar quad A,B (the eave) to D,C (the ridge) in panels, each its own piece of the tile at true scale, facing up/out."""
    A, Bq, Cq, D = map(Vector, (A, Bq, Cq, D))
    n = (Bq - A).cross(D - A)
    flip = n.z < 0 if abs(n.z) > 1e-6 else False
    n = (-n if flip else n).normalized()
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    L1, L2 = (Bq - A).length, (D - A).length
    nu, nv = max(1, round(L1 / du)), max(1, round(L2 / dv))
    ax = (Bq - A).normalized()
    ay = (D - A).normalized()
    for i in range(nu):
        for j in range(nv):
            s0, s1, t0, t1 = i / nu, (i + 1) / nu, j / nv, (j + 1) / nv

            def P(s, t):
                return A.lerp(Bq, s).lerp(D.lerp(Cq, s), t) if False else (A * (1 - s) + Bq * s) * (1 - t) + (D * (1 - s) + Cq * s) * t
            ps = [P(s0, t0), P(s1, t0), P(s1, t1), P(s0, t1)]
            f = B.quad([B.bm.verts.new(p) for p in ps], n)
            fw, fh = min(1.0, ((ps[1] - ps[0]).length) / ref), min(1.0, ((ps[3] - ps[0]).length) / ref)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                q = l.vert.co - ps[0]
                l[B.uv].uv = (u0 + (ou + min(fw, max(0.0, q.dot(ax) / ref))) * (u1 - u0), v0 + (ov + min(fh, max(0.0, q.dot(ay) / ref))) * (v1 - v0))
            f[B.kind] = bh.KIND[tile]


def wall(B, p0, p1, z0, z1, tile="stone", top_fn=None, du=1.9, dv=1.9):
    """A vertical wall from plan point p0 to p1, facing outward (away from the body's axis)."""
    a, b = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
    d = (b - a).normalized()
    n = Vector((d.y, -d.x, 0))
    mid = (a + b) / 2
    if n.dot(Vector((mid.x, mid.y - 3.0, 0))) < 0:
        n = -n
    C.panel_wall(B, tile, (a.x, a.y, 0), (b.x, b.y, 0), z0, z1, n, ref=2.0, du=du, dv=dv, top_fn=top_fn)


def spire(B, cx, cy, z0, r0, h, n=8, rot=math.pi / 8):
    """A tall slender stone spire ending in a plain point."""
    C.frustum(B, "stone", (cx, cy, z0), (cx, cy, z0 + h), r0, 0.045, n=n, caps=(False, False), ref=1.6, rot=rot)
    for k in range(3):                       # a few dressed bands up it
        zz = z0 + h * (0.2 + 0.25 * k)
        r = r0 * (1 - (zz - z0) / h)
        C.frustum(B, "dressed", (cx, cy, zz - 0.06), (cx, cy, zz + 0.06), r + 0.03, r + 0.03, n=n, caps=(False, False), ref=1.0, rot=rot)


def pinnacle(B, x, y, z, r=0.34, h=1.9):
    B.box("dressed", (x, y, z + 0.2), (r * 2 + 0.1, r * 2 + 0.1, 0.4), bevel=0.01, ref=0.6)
    C.frustum(B, "dressed", (x, y, z + 0.4), (x, y, z + 0.4 + h), r, 0.03, n=4, caps=(False, False), ref=0.9, rot=math.pi / 4)


# ------------------------------------------------------------------ openings
def lancet(B, fr, u, z0, w, hs, hh, gi=None, draw=False):
    """A pointed coloured window made of flat plates (cheap): a dressed surround, glass (a rectangle and a triangular head),
    lead came, a mullion in the wide ones, and a sill."""
    # draw=True keeps the old random draw (so nothing else on the model moves) while the colour is set by hand, for symmetry
    r = rng.randrange(4) if (gi is None or draw) else 0
    g = GLASS[(r if gi is None else gi) % 4]
    fr.poly(B, "dressed", [(u - w / 2 - 0.15, z0 - 0.1), (u + w / 2 + 0.15, z0 - 0.1), (u + w / 2 + 0.15, z0 + hs), (u - w / 2 - 0.15, z0 + hs)], 0.05)
    fr.poly(B, "dressed", [(u - w / 2 - 0.15, z0 + hs - 0.01), (u + w / 2 + 0.15, z0 + hs - 0.01), (u, z0 + hs + hh + 0.2)], 0.05)
    fr.poly(B, g, [(u - w / 2, z0), (u + w / 2, z0), (u + w / 2, z0 + hs), (u - w / 2, z0 + hs)], 0.08)
    fr.poly(B, g, [(u - w / 2, z0 + hs - 0.005), (u + w / 2, z0 + hs - 0.005), (u, z0 + hs + hh)], 0.08)
    fr.poly(B, "sw0", [(u - 0.02, z0), (u + 0.02, z0), (u + 0.02, z0 + hs + hh * 0.7), (u - 0.02, z0 + hs + hh * 0.7)], 0.09)
    fr.poly(B, "sw0", [(u - w / 2, z0 + hs * 0.5 - 0.02), (u + w / 2, z0 + hs * 0.5 - 0.02), (u + w / 2, z0 + hs * 0.5 + 0.02), (u - w / 2, z0 + hs * 0.5 + 0.02)], 0.09)
    if w > 0.5:
        fr.poly(B, "dressed", [(u - 0.04, z0), (u + 0.04, z0), (u + 0.04, z0 + hs + hh * 0.5), (u - 0.04, z0 + hs + hh * 0.5)], 0.10)
    fr.box(B, "dressed", u, z0 - 0.06, 0.1, w + 0.36, 0.2, 0.09, ref=0.8)


def pair(B, fr, u, z0, w, hs, hh, gap=0.62, cols=None):
    """Two lights. `cols` = (c0, c1) glass colours given in a mirror-proof order: on a face looking along y (front, back) the light
    nearer the building's centre line is first; on a face looking along x (the sides) the one lower in y is first, so a pair and
    its partner across the centre line always get the same colours on the same physical windows."""
    if cols is None:
        lancet(B, fr, u - gap, z0, w, hs, hh)
        lancet(B, fr, u + gap, z0, w, hs, hh)
        return
    key = (lambda uu: abs(fr.pt(uu, 0).x)) if abs(fr.N.y) > 0.5 else (lambda uu: fr.pt(uu, 0).y)
    lo, hi = sorted((u - gap, u + gap), key=key)
    lancet(B, fr, lo, z0, w, hs, hh, gi=cols[0], draw=True)
    lancet(B, fr, hi, z0, w, hs, hh, gi=cols[1], draw=True)


def opening(B, fr, u, z0, w, hs, hh):
    """A dark open pointed arch (the lantern tower's), in a dressed surround."""
    fr.poly(B, "dressed", [(u - w / 2 - 0.15, z0 - 0.05), (u + w / 2 + 0.15, z0 - 0.05), (u + w / 2 + 0.15, z0 + hs), (u - w / 2 - 0.15, z0 + hs)], 0.05)
    fr.poly(B, "dressed", [(u - w / 2 - 0.15, z0 + hs - 0.01), (u + w / 2 + 0.15, z0 + hs - 0.01), (u, z0 + hs + hh + 0.2)], 0.05)
    fr.poly(B, "sw0", [(u - w / 2, z0), (u + w / 2, z0), (u + w / 2, z0 + hs), (u - w / 2, z0 + hs)], 0.08)
    fr.poly(B, "sw0", [(u - w / 2, z0 + hs - 0.005), (u + w / 2, z0 + hs - 0.005), (u, z0 + hs + hh)], 0.08)


# petal colours (index into GLASS) that mirror across the vertical axis: petal k <-> petal n/2 - k
PETALS = {8: [0, 1, 2, 1, 0, 3, 2, 3], 6: [0, 1, 1, 0, 2, 2]}


def rose(B, fr, u, z, R, spokes=8, petals=8):
    """A round window of geometric glass: a stone ring, a dark ground, a ring of coloured petals round a gold heart, and spokes."""
    p = lambda n: fr.pt(u, z, n)
    C.frustum(B, "dressed", p(0.0), p(0.12), R + 0.34, R + 0.34, n=20, caps=(False, True), ref=1.2)
    C.frustum(B, "sw0", p(0.12), p(0.14), R, R, n=20, caps=(False, True), ref=1.0)
    for k in range(petals):
        a = 2 * math.pi * k / petals
        pu, pz = u + math.cos(a) * R * 0.64, z + math.sin(a) * R * 0.64
        C.frustum(B, GLASS[PETALS.get(petals, [k % 4] * petals)[k]], fr.pt(pu, pz, 0.14), fr.pt(pu, pz, 0.17), R * 0.27, R * 0.27, n=8, caps=(False, True), ref=1.0)
    C.frustum(B, "sw4", p(0.14), p(0.18), R * 0.24, R * 0.24, n=12, caps=(False, True), ref=1.0)
    for k in range(spokes):
        a = math.pi * k / spokes * 2
        fr.box(B, "dressed", u + math.cos(a) * R * 0.5, z + math.sin(a) * R * 0.5, 0.18, R * 0.95, 0.05, 0.07, theta=-a, ref=0.5)


def disc_window(B, fr, u, z, R):
    C.frustum(B, "dressed", fr.pt(u, z, 0), fr.pt(u, z, 0.1), R + 0.15, R + 0.15, n=16, caps=(False, True), ref=0.8)
    C.frustum(B, "sw0", fr.pt(u, z, 0.1), fr.pt(u, z, 0.12), R, R, n=16, caps=(False, True), ref=0.8)
    C.frustum(B, "sw4", fr.pt(u, z, 0.12), fr.pt(u, z, 0.14), R * 0.78, R * 0.78, n=14, caps=(False, True), ref=0.8)
    C.frustum(B, "sw3", fr.pt(u, z, 0.14), fr.pt(u, z, 0.16), R * 0.4, R * 0.4, n=10, caps=(False, True), ref=0.8)


def pointed_arch(B, fr, hw, zs, rise, steps=3):
    """A deep archway of plain stepped mouldings: jambs and sloping arch stones, each step wider and shallower."""
    for i in range(steps):
        w = hw + 0.18 + 0.34 * i
        dep = 0.5 - 0.12 * i
        for s in (-1, 1):
            fr.box(B, "dressed", s * w, zs / 2, dep / 2 - 0.05, 0.3, dep, zs, ref=(1.0, 1.0))
        zt = zs + rise + 0.34 * i * (rise / hw) * 0.9
        fr.seg(B, "dressed", (-w, zs), (0, zt), dep / 2 - 0.05, 0.3, dep, )
        fr.seg(B, "dressed", (w, zs), (0, zt), dep / 2 - 0.05, 0.3, dep, )


# ------------------------------------------------------------------ the west front, door and steps
def west_door(B):
    fr = Fr((0, Y_W, 0), (0, -1, 0))
    hw, zs, rise = 1.4, 3.5, 1.9
    fr.box(B, "sw0", 0, zs / 2 + 0.2, 0.02, 2 * hw + 0.1, 0.1, zs + 0.4)
    pointed_arch(B, fr, hw, zs, rise)
    # the two leaves of dark oak, a rectangle and a pointed head
    for s in (-1, 1):
        fr.box(B, "wood", s * hw / 2, zs / 2, 0.07, hw - 0.02, 0.1, zs, bevel=0.01, orient="long", ref=1.2)
        for zz in (0.8, 1.9, 3.0):                                       # iron hinge straps and studs
            fr.box(B, "sw1", s * hw / 2 + s * 0.05, zz, 0.15, hw * 0.9, 0.03, 0.11)
            for k in range(4):
                fr.box(B, "sw1", s * (0.2 + k * 0.28), zz, 0.17, 0.06, 0.03, 0.06)
        fr.box(B, "sw1", s * 0.12, 1.6, 0.17, 0.06, 0.04, 0.3)            # a pull
    fr.poly(B, "wood", [(-hw, zs), (hw, zs), (0, zs + rise - 0.05)], 0.09, ref=1.4)
    fr.box(B, "sw0", 0, zs / 2, 0.14, 0.03, 0.02, zs)
    # two broad steps
    B.box("dressed", (0, Y_W - 0.65, 0.075), (6.6, 1.3, 0.15), bevel=0.02, edges="vtop", ref=(2.2, 1.0), jitter=0.004)
    B.box("dressed", (0, Y_W - 0.35, 0.22), (5.0, 0.7, 0.14), bevel=0.02, edges="vtop", ref=(2.2, 1.0), jitter=0.004)


def west_front(B):
    fr = Fr((0, Y_W, 0), (0, -1, 0))
    rose(B, fr, 0, 9.1, 1.75)
    disc_window(B, fr, 0, 13.3, 0.42)
    # a stringcourse above the arch and a band under the rose; a carved-stone gable edge (plain)
    for zz in (6.3, 11.4):
        fr.box(B, "dressed", 0, zz, 0.07, 5.2, 0.16, 0.2, orient="long", ref=(2.4, 0.4))
    for s in (-1, 1):
        fr.seg(B, "dressed", (s * 3.55, EAVE - 0.05), (0, RIDGE + 0.15), 0.1, 0.34, 0.26, )
    # tall narrow windows beside the rose, one each side, up the towers' inner faces is not seen: the front shows the tower fronts
    for s in (-1, 1):
        lancet(B, fr, s * 1.95, 2.2, 0.62, 2.3, 1.0, gi=0)


# ------------------------------------------------------------------ towers
def tower(B, sx):
    cx, w = sx * (TOWER_X0 + TOWER_X1) / 2, TOWER_X1 - TOWER_X0
    x0, x1 = sorted((sx * TOWER_X0, sx * TOWER_X1))
    y0, y1 = Y_W, TOWER_Y1
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        wall(B, corners[i], corners[(i + 1) % 4], 0.0, TOWER_H)
    # corner buttresses, stringcourses, pinnacles
    for (px, py) in corners:
        ox, oy = (0.25 if px > cx else -0.25), (0.25 if py > (y0 + y1) / 2 else -0.25)
        B.box("dressed", (px + ox * 0.5, py + oy * 0.5, TOWER_H * 0.5 - 0.2), (0.62, 0.62, TOWER_H - 0.4), orient="long", ref=(1.4, 1.4))
        for zz, wd in ((6.2, 0.74), (13.2, 0.7), (TOWER_H - 0.4, 0.8)):
            B.box("dressed", (px + ox * 0.5, py + oy * 0.5, zz), (wd, wd, 0.22), ref=0.8)
        pinnacle(B, px + ox * 0.5, py + oy * 0.5, TOWER_H - 0.3, r=0.3, h=2.6)
    for zz in (6.2, 13.2, TOWER_H - 0.15):
        for i in range(4):
            a, b = Vector(corners[i]), Vector(corners[(i + 1) % 4])
            fr = frame_at(a, b)
            L = (b - a).length
            fr.box(B, "dressed", 0, zz, 0.06, L - 0.5, 0.14, 0.2, bevel=0.01, ref=(2.4, 0.4))
    # windows: three storeys of pointed pairs, a taller belfry stage; the front and the two free sides
    faces = [(corners[0], corners[1]), (corners[1], corners[2]), (corners[3], corners[0])]    # west front, outer side
    out_side = 1 if sx > 0 else 3
    faces = [(corners[0], corners[1]), (corners[1] if sx > 0 else corners[3], corners[2] if sx > 0 else corners[0]), (corners[2], corners[3])]
    for a, b in faces:
        fr = frame_at(a, b)
        pair(B, fr, 0, 7.0, 0.5, 1.7, 0.9, gap=0.55, cols=(0, 1))     # blue, red
        pair(B, fr, 0, 10.9, 0.5, 1.7, 0.9, gap=0.55, cols=(1, 0))    # red, blue
        pair(B, fr, 0, 14.4, 0.56, 2.9, 1.2, gap=0.6, cols=(3, 2))    # green, gold
        if (a, b) == faces[1]:
            lancet(B, fr, 0, 1.6, 0.7, 2.6, 1.1, gi=1)       # a tall coloured window low on the aisle-side face
    spire(B, cx, (y0 + y1) / 2, TOWER_H + 0.1, 2.15, 11.2)


# ------------------------------------------------------------------ the body
def body(B):
    # west front wall between the towers: up to the eave, then the gable
    wall(B, (-TOWER_X0, Y_W), (TOWER_X0, Y_W), 0.0, EAVE)
    wall(B, (-BW, Y_W), (BW, Y_W), EAVE, RIDGE, top_fn=lambda u: EAVE + (RIDGE - EAVE) * (1 - abs(2 * u - 1)))
    for s in (-1, 1):
        # nave clerestory walls, aisle walls, from the towers to the transept and from the transept to the apse
        for (ya, yb) in ((TOWER_Y1, TY0), (TY1, Y_E)):
            wall(B, (s * BW, ya), (s * BW, yb), AISLE_TOP - 0.2, EAVE)
            wall(B, (s * AW, ya), (s * AW, yb), 0.0, AISLE_Z)
        # the tower-aisle junction gap in front of the aisles is the tower itself; the aisle end walls at the transept are hidden
    # transept: walls along the front and back and the two gable ends
    for s in (-1, 1):
        wall(B, (s * BW, TY0), (s * TX, TY0), 0.0, EAVE)
        wall(B, (s * BW, TY1), (s * TX, TY1), 0.0, EAVE)
        wall(B, (s * TX, TY0), (s * TX, TY1), 0.0, EAVE)
        wall(B, (s * TX, TY0), (s * TX, TY1), EAVE, TRIDGE, top_fn=lambda u: EAVE + (TRIDGE - EAVE) * (1 - abs(2 * u - 1)))
    # crossing walls above the aisle roofs are the nave walls themselves
    # roofs: the nave
    for s in (-1, 1):
        slope(B, "lead", (s * (BW + 0.35), Y_W - 0.2, EAVE - 0.35), (s * (BW + 0.35), Y_E + 0.2, EAVE - 0.35),
              (0, Y_E + 0.2, RIDGE), (0, Y_W - 0.2, RIDGE), ref=3.0, du=2.6, dv=1.9)
    # the transept roof, ridge along x
    cy = (TY0 + TY1) / 2
    for s in (-1, 1):
        slope(B, "lead", (-TX - 0.2, cy + s * (TY1 - cy + 0.3), EAVE - 0.3), (TX + 0.2, cy + s * (TY1 - cy + 0.3), EAVE - 0.3),
              (TX + 0.2, cy, TRIDGE), (-TX - 0.2, cy, TRIDGE), ref=3.0, du=2.6, dv=1.9)
    # aisle lean-tos
    for s in (-1, 1):
        for (ya, yb) in ((TOWER_Y1, TY0), (TY1, Y_E)):
            slope(B, "lead", (s * (AW + 0.3), ya, AISLE_Z - 0.05), (s * (AW + 0.3), yb, AISLE_Z - 0.05),
                  (s * BW, yb, AISLE_TOP), (s * BW, ya, AISLE_TOP), ref=3.0, du=2.4, dv=1.9)
    # a stringcourse under the nave eaves and aisle eaves
    for s in (-1, 1):
        for (ya, yb) in ((TOWER_Y1, TY0), (TY1, Y_E)):
            B.box("dressed", (s * (AW + 0.04), (ya + yb) / 2, AISLE_Z - 0.12), (0.18, yb - ya, 0.22), orient="long", ref=(2.4, 0.4))
            B.box("dressed", (s * (BW + 0.04), (ya + yb) / 2, EAVE - 0.2), (0.18, yb - ya, 0.24), orient="long", ref=(2.4, 0.4))


def side_windows_and_buttresses(B):
    """Per bay on both sides: an aisle window, a pair of clerestory windows, a pier with a flying buttress over the aisle."""
    for s in (-1, 1):
        for (ya, yb, piers) in ((TOWER_Y1, TY0, (-9.6, -6.4, -3.2, 0.0)), (TY1, Y_E, (7.0, 10.0))):
            for k in range(len(piers) - 1):
                ym = (piers[k] + piers[k + 1]) / 2
                fa = Fr((s * AW, ym, 0), (s, 0, 0))
                lancet(B, fa, 0, 1.3, 0.8, 1.8, 0.9, gi=(0, 1)[k % 2], draw=True)     # aisle lights alternate blue, red bay by bay
                fc = Fr((s * BW, ym, 0), (s, 0, 0))
                pair(B, fc, 0, 7.4, 0.55, 1.7, 1.15, gap=0.66, cols=((3, 2), (2, 3))[k % 2])    # clerestory: green/gold, swapped each bay
            for py in piers:
                pier = (s * (AW + 0.45), py)
                B.box("dressed", (pier[0], pier[1], 4.4), (0.9, 0.62, 8.8), ref=(1.4, 1.4))
                B.box("dressed", (pier[0], pier[1], 8.9), (1.0, 0.72, 0.2), ref=0.8)
                pinnacle(B, pier[0], pier[1], 8.95, r=0.3, h=2.2)
                B.box("dressed", (s * (AW + 0.15), py, 2.0), (0.5, 0.58, 4.0), ref=(1.2, 1.2))
                # the flying buttress: a sloping stone arm from the pier top up to the nave wall, over the aisle roof, braced below
                a = Vector((s * (AW + 0.45), py, 8.5))
                b = Vector((s * (BW + 0.05), py, 9.6))
                B.beam(a, b, 0.32, 0.5, tile="dressed", bevel=0.0)


def transept_details(B):
    for s in (-1, 1):
        fr = Fr((s * TX, (TY0 + TY1) / 2, 0), (s, 0, 0))
        lancet(B, fr, -1.0, 2.4, 0.9, 3.6, 1.6, gi=1, draw=True)
        lancet(B, fr, 1.0, 2.4, 0.9, 3.6, 1.6, gi=1, draw=True)
        rose(B, fr, 0, 9.6, 1.05, spokes=6, petals=6)
        for u in (-3.15, 3.15):
            B.box("dressed", (s * (TX + 0.15), (TY0 + TY1) / 2 + u, 5.2), (0.55, 0.5, 10.4), orient="long", ref=(1.4, 1.4))
            pinnacle(B, s * (TX + 0.15), (TY0 + TY1) / 2 + u, 10.3, r=0.28, h=2.0)
        for sg in (-1, 1):
            fr.seg(B, "dressed", (sg * 3.45, EAVE - 0.05), (0, TRIDGE + 0.15), 0.1, 0.3, 0.24, )
        # the south arm's gallery window, a taller pair of lights on the long wall
    for s in (-1, 1):
        for sy, yy in ((-1, TY0), (1, TY1)):
            fr = Fr((s * 9.5, yy, 0), (0, sy, 0))
            lancet(B, fr, 0, 1.6, 0.9, 3.4, 1.4, gi=2, draw=True)
            lancet(B, fr, 0, 6.4, 0.8, 1.9, 1.0, gi=0, draw=True)


# ------------------------------------------------------------------ the crossing tower
def lantern(B):
    cy = (TY0 + TY1) / 2
    z0, z1, hw = 14.0, 19.2, 1.85
    corners = [(-hw, cy - hw), (hw, cy - hw), (hw, cy + hw), (-hw, cy + hw)]
    for i in range(4):
        wall(B, corners[i], corners[(i + 1) % 4], z0, z1)
    for (px, py) in corners:
        B.box("dressed", (px * 1.06, cy + (py - cy) * 1.06, (z0 + z1) / 2), (0.4, 0.4, z1 - z0), bevel=0.02, orient="long", ref=(1.2, 1.2))
        pinnacle(B, px * 1.06, cy + (py - cy) * 1.06, z1 - 0.1, r=0.22, h=1.6)
    for i in range(4):
        a, b = Vector(corners[i]), Vector(corners[(i + 1) % 4])
        fr = Fr(((a.x + b.x) / 2, (a.y + b.y) / 2, 0), (b.y - a.y, -(b.x - a.x), 0) if True else (0, 0, 0))
        n = Vector(((b.y - a.y), -(b.x - a.x), 0)).normalized()
        if n.dot(Vector(((a.x + b.x) / 2, (a.y + b.y) / 2 - cy, 0))) < 0:
            n = -n
        fr = Fr(((a.x + b.x) / 2, (a.y + b.y) / 2, 0), n)
        opening(B, fr, -0.6, z0 + 1.2, 0.5, 2.0, 1.1)
        opening(B, fr, 0.6, z0 + 1.2, 0.5, 2.0, 1.1)
        fr.box(B, "dressed", 0, z1 - 0.12, 0.06, 2 * hw + 0.2, 0.14, 0.2, bevel=0.01, ref=(2.4, 0.4))
        fr.box(B, "dressed", 0, z0 + 0.4, 0.06, 2 * hw + 0.2, 0.14, 0.18, bevel=0.01, ref=(2.4, 0.4))
    spire(B, 0.0, cy, z1, 1.75, 8.4)


# ------------------------------------------------------------------ the east end
def apse(B):
    n = 6
    ring_r_up, ring_r_lo = BW, AW
    ups, los = [], []
    for k in range(n + 1):
        phi = -math.pi / 2 + math.pi * k / n
        ups.append((ring_r_up * math.sin(phi), Y_E + ring_r_up * math.cos(phi)))
        los.append((ring_r_lo * math.sin(phi), Y_E + ring_r_lo * math.cos(phi)))
    for k in range(n):
        wall(B, ups[k], ups[k + 1], AISLE_TOP - 0.2, EAVE)
        wall(B, los[k], los[k + 1], 0.0, AISLE_Z)
        fu = frame_at(ups[k], ups[k + 1])
        lancet(B, fu, 0, 7.0, 0.8, 2.0, 1.2)
        fl = frame_at(los[k], los[k + 1])
        lancet(B, fl, 0, 1.2, 0.78, 1.9, 0.9)
        # buttress piers at each vertex of the ambulatory ring, with pinnacles
    for k in range(n + 1):
        x, y = los[k]
        d = Vector((x, y - Y_E, 0)).normalized() if (x or y - Y_E) else Vector((0, 1, 0))
        px, py = x + d.x * 0.45, y + d.y * 0.45
        B.box("dressed", (px, py, 4.0), (0.62, 0.62, 8.0), orient="long", ref=(1.4, 1.4))
        pinnacle(B, px, py, 7.9, r=0.28, h=2.1)
        ux, uy = ups[k]
        a = Vector((px, py, 7.6))
        b = Vector((ux + d.x * 0.05, uy + d.y * 0.05, 9.4))
        B.beam(a, b, 0.3, 0.42, tile="dressed", bevel=0.02)
    # the roofs: the lean-to ring and the cone
    for k in range(n):
        eo = [(los[k][0] * 1.04, Y_E + (los[k][1] - Y_E) * 1.04), (los[k + 1][0] * 1.04, Y_E + (los[k + 1][1] - Y_E) * 1.04)]
        ei = [(ups[k][0], ups[k][1]), (ups[k + 1][0], ups[k + 1][1])]
        slope(B, "lead", (eo[0][0], eo[0][1], AISLE_Z - 0.05), (eo[1][0], eo[1][1], AISLE_Z - 0.05),
              (ei[1][0], ei[1][1], AISLE_TOP), (ei[0][0], ei[0][1], AISLE_TOP), ref=3.0, du=2.2, dv=1.9)
        tip = Vector((0, Y_E, RIDGE))
        c0 = Vector((ups[k][0] * 1.1, Y_E + (ups[k][1] - Y_E) * 1.1, EAVE - 0.3))
        c1 = Vector((ups[k + 1][0] * 1.1, Y_E + (ups[k + 1][1] - Y_E) * 1.1, EAVE - 0.3))
        t0 = tip + Vector((ups[k][0], ups[k][1] - Y_E, 0)).normalized() * 0.2 if True else tip
        t1 = tip + Vector((ups[k + 1][0], ups[k + 1][1] - Y_E, 0)).normalized() * 0.2
        slope(B, "lead", c0, c1, t1, t0, ref=3.0, du=2.4, dv=1.9)
    B.box("dressed", (0, Y_E, RIDGE + 0.1), (0.5, 0.5, 0.3), ref=0.5)
    C.frustum(B, "dressed", (0, Y_E, RIDGE + 0.2), (0, Y_E, RIDGE + 1.7), 0.22, 0.03, n=6, caps=(False, False), ref=0.8)
    # three low rounded chapels round the foot
    for ang, gcol in ((35, 1), (90, 2), (145, 1)):
        a = math.radians(ang)
        cx, cy = 7.5 * math.cos(a), Y_E + 7.5 * math.sin(a)
        C.frustum(B, "stone", (cx, cy, 0), (cx, cy, 3.0), 1.65, 1.65, n=10, caps=(False, False), ref=2.2, rot=a)
        C.frustum(B, "dressed", (cx, cy, 2.9), (cx, cy, 3.15), 1.8, 1.8, n=10, caps=(False, False), ref=1.0, rot=a)
        C.frustum(B, "lead", (cx, cy, 3.1), (cx, cy, 5.0), 1.85, 0.12, n=10, caps=(False, False), ref=2.6, rot=a)
        out = Vector((math.cos(a), math.sin(a), 0))
        fr = Fr((cx + out.x * 1.66, cy + out.y * 1.66, 0), out)
        lancet(B, fr, 0, 0.9, 0.5, 1.3, 0.6, gi=gcol, draw=True)


# ------------------------------------------------------------------ the ground
def ground(B):
    u0, v0, u1, v1 = bh.tile_uv_rect("ground")
    pts = [(-7.8, Y_W - 1.0), (7.8, Y_W - 1.0), (7.8, TY0 - 0.5), (TX + 0.8, TY0 - 0.5), (TX + 0.8, TY1 + 0.5), (7.8, TY1 + 0.5)]
    for k in range(13):                     # round the apse
        phi = math.pi / 2 - math.pi * k / 12
        pts.append((9.3 * math.sin(phi), Y_E + 9.3 * math.cos(phi) + (0.0)))
    pts += [(-7.8, TY1 + 0.5), (-TX - 0.8, TY1 + 0.5), (-TX - 0.8, TY0 - 0.5), (-7.8, TY0 - 0.5)]
    verts = [B.bm.verts.new((x, y, 0.03)) for x, y in pts]
    f = B.bm.faces.new(verts)
    if f.normal.z < 0:
        f.normal_flip()
    for l in f.loops:
        l[B.uv].uv = (u0 + (0.5 + l.vert.co.x / 60.0) * (u1 - u0), v0 + (0.5 + (l.vert.co.y - 2.0) / 90.0) * (v1 - v0))
    f[B.kind] = bh.KIND["ground"]


def build():
    B = C.Builder()
    def stage(name, fn, *a):
        n0 = len(B.bm.faces)
        fn(B, *a)
        print("STAGE", name, len(B.bm.faces) - n0)
    stage("ground", ground)
    stage("body", body)
    stage("west_front", west_front)
    stage("west_door", west_door)
    for sx in (-1, 1):
        stage("tower", tower, sx)
    stage("sides", side_windows_and_buttresses)
    stage("transept", transept_details)
    stage("lantern", lantern)
    stage("apse", apse)
    return B


# ------------------------------------------------------------------ weathering
DK = {"stone": C.ratio(PAL["stone"]), "dressed": C.ratio(PAL["stone"]), "lead": C.ratio({"dark": LEAD["dark"], "base": LEAD["base"]}),
      "timber": C.ratio(PAL["timber"])}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd in (K["stone"], K["dressed"]):
        key = "stone" if kd == K["stone"] else "dressed"
        damp = (1 - bh._sm(0.0, 2.2, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK[key], 0.8 * damp + 0.35 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z * 0.4)), 0.7))
        streak = max(0.0, bh.vnoise3(Vector((p.x * 3, p.y * 3, p.z * 0.12)), 0.8) * 1.4 - 0.55) * bh._sm(4, 14, p.z)   # rain streaks under sills
        rgb = to_dark(rgb, DK[key], 0.55 * streak)
        m = max(0.0, bh.vnoise3(p, 0.35) * 1.4 - 0.5) * (1 - bh._sm(0.1, 1.2, p.z))
        rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.02 * m), rgb[2] * (1 - 0.4 * m))
    elif kd == K["lead"]:
        rgb = to_dark(rgb, DK["lead"], 0.55 * bh.vnoise3(Vector((p.x * 1.2, p.y * 1.2, p.z)), 0.6))
        if n.z < 0.4:
            rgb = to_dark(rgb, DK["lead"], 0.25)
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 1.0, p.z)))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "cathedral-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "stone": lambda h, w: C.swatch_cell("stone", h, w, STONE_BASE),
        "dressed": lambda h, w: C.swatch_cell("stone", h, w, DRESSED_BASE, rot=1),
        "lead": lambda h, w: C.tex_slate(h, w, LEAD),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "ground": lambda h, w: C.tex_grass(h, w, GRASS),
    })
    B = build()

    def weather_only(b):
        C.weather(b, extra, ground=0.3)
    tris = C.export(B, out, arr, weather_only)
    print("CATHEDRAL_TRIANGLES", tris)
    print("CATHEDRAL_BYTES", os.path.getsize(out))
    print("CATHEDRAL_OUT", out)


if __name__ == "__main__":
    main()
