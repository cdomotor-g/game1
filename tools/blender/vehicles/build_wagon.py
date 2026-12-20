"""The covered wagon (the caravan's wagon), built to its look sheet and spec: docs/art/sheets/wagon.png and .md.

    blender --background --python tools/blender/vehicles/build_wagon.py -- [--out PATH]

Method: tools/blender/vehicles/README.md and tools/blender/briefs/vehicle-1-wagon.md. A vehicle is a few named pieces the game turns:
`body` (everything that does not move), four wheels `wheel_FL/FR/RL/RR` (origin on the hub, on the axle line, custom property `r`
the radius), `front_axle` (origin at the kingpin; the front wheels and the `pole` are its children) and `pole` (origin at its root).
Empties mark where the game puts things: hitch, hitch_L, hitch_R, seat, cargo, light.

Metres, true size. Facing Blender -Y (glTF +Z), the front edge of the bed at Y = 0 and the back at Y = +3.4; the wheels stand on Z = 0.
One 1024 px atlas from the painted swatches (timber, iron, canvas), tinted to docs/art/palettes/wagon.json.

The tilt is a round arch over five curved hoops (the designer, 20 Dec 2026; the sheet's side view draws it square, which is a slip).
"""
import json
import math
import os
import random
import struct
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))
import common as C  # noqa: E402
import build_house as bh  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "docs", "world", "models", "vehicles", "wagon.glb")
rng = random.Random(7001)
bh.rng.seed(7002)

PAL = C.palette("wagon")
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# ------------------------------------------------------------------ the size, from the spec
BED_L, BED_W = 3.4, 1.6
HW = BED_W / 2
FLOOR_TOP = 1.08
SIDE_TOP = 1.62
TILT_TOP = 2.70
WHEEL_X = 0.96                      # the plane of each wheel
R_REAR, R_FRONT = 0.65, 0.50
Y_FRONT_AXLE, Y_REAR_AXLE = 0.75, 2.55
HOOPS = [0.05, 0.90, 1.75, 2.60, 3.35]
TILT_Y0, TILT_Y1 = -0.20, 3.55
POLE_LEN, POLE_Z = 2.6, 0.62

TILES = {"timber": (0, 256, 256, 512), "iron": (256, 384, 384, 512), "canvas": (0, 0, 256, 256), "rope": (256, 256, 384, 384)}
SWATCHES = [(0.02, 0.02, 0.02)]
TIMBER, IRON, CANVAS, ROPE = range(4)
TILE = {TIMBER: "timber", IRON: "iron", CANVAS: "canvas", ROPE: "rope"}
REF = {TIMBER: 1.0, IRON: 0.6, CANVAS: 1.0, ROPE: 0.5}
PALKEY = {TIMBER: "timber", IRON: "iron", CANVAS: "canvas", ROPE: "timber"}
LOOK_K = {"timber": 1.0, "iron": 1.0, "canvas": 1.0}      # (the tiles' tint: the vertex colours are worked out against it, so it does not change the look)
# The palette is measured off the drawn sheet; in a lit render those colours come out more orange and a little dark next to it (the sheet's
# canvas is a warm oatmeal, its timber a grey-brown). So each material is taken a little paler and greyer than its measured colour.
GAIN = {"canvas": 1.12, "timber": 1.0, "iron": 1.0}
DESAT = {"canvas": 0.5, "timber": 0.32, "iron": 0.0}
for _k in PAL:
    for _tone in PAL[_k]:
        _c = PAL[_k][_tone]
        _g = GAIN.get(_k, 1.0)
        _l = 0.3 * _c[0] + 0.59 * _c[1] + 0.11 * _c[2]
        _d = DESAT.get(_k, 0.0)
        PAL[_k][_tone] = tuple(min(1.0, (x + (_l - x) * _d) * _g) for x in _c)


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


# ------------------------------------------------------------------ parts and primitives
class Part:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.cl = self.bm.faces.layers.int.new("cat")
        self.tl = self.bm.faces.layers.float.new("tone")
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.col = self.bm.loops.layers.float_color.new("Color")
        self.tone = 1.0
        self.smooth = True

    def face(self, vs, cat, centre=None, outward=True):
        vs = list(dict.fromkeys(vs))
        if len(vs) < 3:
            return None
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        f[self.cl] = cat
        f[self.tl] = self.tone
        f.smooth = self.smooth
        if centre is not None:
            f.normal_update()
            c = f.calc_center_median()
            ref = centre(c) if callable(centre) else centre
            if (f.normal.dot(c - ref) < 0) == outward:
                f.normal_flip()
        return f


def nearest_on_path(path, q):
    best, bd = path[0], 1e18
    for a, b in zip(path, path[1:]):
        ab = b - a
        t = clamp((q - a).dot(ab) / max(ab.length_squared, 1e-12))
        p = a + ab * t
        d = (q - p).length_squared
        if d < bd:
            best, bd = p, d
    return best


def tube(P, cat, pts, radii, sides=6, caps=(False, False)):
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = X if abs(d.x) < 0.9 else Y
        u = d.cross(a).normalized()
        v = d.cross(u).normalized()
        rings.append([P.bm.verts.new(p + (u * math.cos(2 * math.pi * k / sides) + v * math.sin(2 * math.pi * k / sides)) * radii[i]) for k in range(sides)])
    cen = lambda c: nearest_on_path(pts, c)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides):
            P.face([r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]], cat, cen)
    for cap, ring, p, sg in ((caps[0], rings[0], pts[0], -1), (caps[1], rings[-1], pts[-1], 1)):
        if cap:
            c = P.bm.verts.new(p)
            d = (pts[-1] - pts[0]).normalized() * sg
            for k in range(sides):
                f = P.face([ring[k], ring[(k + 1) % sides], c], cat)
                if f:
                    f.normal_update()
                    if f.normal.dot(d) < 0:
                        f.normal_flip()
    return rings


def box(P, cat, c, size, rot=None):
    c = Vector(c)
    sx, sy, sz = size
    corners = [Vector((dx * sx / 2, dy * sy / 2, dz * sz / 2)) for dz in (-1, 1) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if rot is not None:
        corners = [rot @ q for q in corners]
    v = [P.bm.verts.new(c + q) for q in corners]
    for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        P.face([v[i] for i in idx], cat, c)
    return v


def beam(P, cat, p0, p1, w, h, up=Z):
    """A box from p0 to p1, w wide and h deep (h along `up` projected off the beam)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0)
    ln = d.length
    d.normalize()
    u = (up - d * up.dot(d))
    if u.length < 1e-4:
        u = X
    u.normalize()
    s = d.cross(u).normalized()
    rot = Matrix(((s.x, d.x, u.x), (s.y, d.y, u.y), (s.z, d.z, u.z)))
    return box(P, cat, (p0 + p1) / 2, (w, ln, h), rot)


def lathe(P, cat, org, w, u, rows, sides=10, caps=(False, False), rot=0.0):
    org, w, u = Vector(org), Vector(w).normalized(), Vector(u)
    u = (u - w * u.dot(w)).normalized()
    v = w.cross(u)
    ring = []
    for t, rx, ry in rows:
        if rx < 1e-6 and ry < 1e-6:
            ring.append([P.bm.verts.new(org + w * t)] * sides)
        else:
            ring.append([P.bm.verts.new(org + w * t + u * rx * math.cos(rot + 2 * math.pi * k / sides) + v * ry * math.sin(rot + 2 * math.pi * k / sides)) for k in range(sides)])
    cen = lambda c: org + w * (c - org).dot(w)
    for r0, r1 in zip(ring, ring[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            P.face([r0[k], r0[j], r1[j], r1[k]], cat, cen)
    for cap, r, sg, row in ((caps[0], ring[0], -1, rows[0]), (caps[1], ring[-1], 1, rows[-1])):
        if cap and r[0] is not r[1]:
            c = P.bm.verts.new(org + w * row[0])
            for k in range(sides):
                f = P.face([r[k], r[(k + 1) % sides], c], cat)
                if f:
                    f.normal_update()
                    if f.normal.dot(w * sg) < 0:
                        f.normal_flip()
    return ring


def sweep(P, cat, pts, axes, ha, hb, closed=False):
    """A rectangular section (half-widths ha along a, hb along b) swept along the path: tyres, felloes, hoops."""
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        a, b = axes[i]
        rings.append([P.bm.verts.new(p + a * sa * ha + b * sb * hb) for sa, sb in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    pairs = list(zip(rings, rings[1:] + ([rings[0]] if closed else [])))
    for i, (r0, r1) in enumerate(pairs):
        mid = (pts[i] + pts[(i + 1) % n]) / 2
        for k in range(4):
            P.face([r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]], cat, mid)
    if not closed:
        for ring, i in ((rings[0], 0), (rings[-1], n - 1)):
            f = P.face(ring, cat)
            if f:
                f.normal_update()
                d = (pts[1] - pts[0]) if i == 0 else (pts[-1] - pts[-2])
                if f.normal.dot(d) * (1 if i else -1) < 0:
                    f.normal_flip()
    return rings


# ------------------------------------------------------------------ finishing a part: UVs, colours, the object
def assign_uv(f, uvl, cat):
    u0, v0, u1, v1 = bh.tile_uv_rect(TILE[cat])
    tw, th = u1 - u0, v1 - v0
    n = f.normal
    ax = max(range(3), key=lambda i: abs(n[i]))
    a, b = [i for i in range(3) if i != ax]
    pts = [(l.vert.co[a], l.vert.co[b]) for l in f.loops]
    ea = max(1e-6, max(p[0] for p in pts) - min(p[0] for p in pts))
    eb = max(1e-6, max(p[1] for p in pts) - min(p[1] for p in pts))
    amin, bmin = min(p[0] for p in pts), min(p[1] for p in pts)
    ref = REF[cat]
    fu, fv = ea / ref, eb / ref
    k = max(1.0, fu, fv)
    fu, fv = fu / k, fv / k
    ou, ov = rng.random() * (1 - fu), rng.random() * (1 - fv)
    for l, (pa, pb) in zip(f.loops, pts):
        l[uvl].uv = (u0 + (ou + (pa - amin) / ea * fu) * tw, v0 + (ov + (pb - bmin) / eb * fv) * th)


def colour(cat, nz, tone):
    pal = PAL[PALKEY[cat]]
    t = clamp(0.5 + 0.6 * nz)
    c = [lerp(pal["dark"][i], pal["light"][i], t) for i in range(3)]
    if cat == ROPE:
        c = [x * 0.92 for x in c]
    k = LOOK_K[PALKEY[cat]]
    return tuple(min(1.0, lin(clamp(c[i] * tone)) / lin(clamp(pal["light"][i] * k))) for i in range(3))


def finish(P, origin=(0, 0, 0), parent=None, props=None, built_at_origin=False):
    bm = P.bm
    bm.normal_update()
    for f in bm.faces:
        cat = f[P.cl]
        assign_uv(f, P.uv, cat)
        for l in f.loops:
            l[P.col] = (*colour(cat, l.vert.normal.z, f[P.tl]), 1.0)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    org = Vector(origin)
    if not built_at_origin:                                 # (a wheel is built round its own hub already)
        for v in bm.verts:
            v.co -= org
    mesh = bpy.data.meshes.new(P.name)
    bm.to_mesh(mesh)
    tris = len(mesh.polygons)
    bm.free()
    mesh.materials.append(MAT[0])
    obj = bpy.data.objects.new(P.name, mesh)
    obj.location = org
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:                                  # the parent is not rotated at rest, so its place is just an offset
        obj.parent = parent
        obj.location = org - parent.location
    for k, v in (props or {}).items():
        obj[k] = v
    return obj, tris


MAT = []


def empty(name, loc, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.12
    e.location = loc
    bpy.context.scene.collection.objects.link(e)
    return e


# ------------------------------------------------------------------ the wheel (built round its own hub, axle along X)
def wheel(name, R, phase):
    P = Part(name)
    P.tone = rng.uniform(0.95, 1.05)

    def circle(Rc, n):
        pts, axes = [], []
        for i in range(n):
            a = 2 * math.pi * i / n + phase
            r = Vector((0, math.cos(a), math.sin(a)))
            pts.append(r * Rc)
            axes.append((X, r))
        return pts, axes
    pts, axes = circle(R - 0.025, 32)
    sweep(P, IRON, pts, axes, 0.05, 0.025, closed=True)                    # the iron tyre
    pts, axes = circle(R - 0.085, 24)
    sweep(P, TIMBER, pts, axes, 0.04, 0.036, closed=True)                   # the felloes
    lathe(P, TIMBER, (0, 0, 0), X, Y, [(-0.12, 0.066, 0.066), (-0.105, 0.088, 0.088), (-0.055, 0.112, 0.112), (0, 0.126, 0.126), (0.055, 0.112, 0.112),
                                         (0.105, 0.088, 0.088), (0.12, 0.066, 0.066)], sides=10, caps=(True, True))   # the turned hub
    for sx in (-1, 1):
        lathe(P, IRON, (0, 0, 0), X, Y, [(sx * 0.07, 0.123, 0.123), (sx * 0.098, 0.123, 0.123)], sides=10)      # a hub band each side
    P.smooth = False
    for k in range(12):                                                    # twelve spokes
        a = 2 * math.pi * k / 12 + phase + 0.0
        d = Vector((0, math.cos(a), math.sin(a)))
        tube(P, TIMBER, [d * 0.1 + X * 0.012, d * (R - 0.1)], [0.024, 0.016], sides=6)
    return P


# ------------------------------------------------------------------ the tilt: a round arch over five hoops
def arch_pt(y, phi, rx, rz, base=SIDE_TOP - 0.06):
    return Vector((rx * math.cos(phi), y, base + rz * math.sin(phi)))


def tilt(P):
    # the hoops: curved wooden bows
    P.smooth = True
    P.tone = 1.0
    for h in HOOPS:
        pts, axes = [], []
        n = 24
        for i in range(n + 1):
            phi = math.pi * i / n
            pts.append(arch_pt(h, phi, 0.835, 1.09))
            nrm = Vector((math.cos(phi) / 0.835, 0, math.sin(phi) / 1.09)).normalized()
            axes.append((Y, nrm))
        sweep(P, TIMBER, pts, axes, 0.024, 0.026)
    # the canvas: an outer and an inner skin, sagging between the hoops
    ys = []
    ends = [TILT_Y0, (TILT_Y0 + HOOPS[0]) / 2] + [HOOPS[0]]
    ys = ends[:]
    for a, b in zip(HOOPS, HOOPS[1:]):
        for k in range(1, 4):
            ys.append(lerp(a, b, k / 4))
        ys.append(b)
    ys += [(HOOPS[-1] + TILT_Y1) / 2, TILT_Y1]

    def scale(y):
        for a, b in zip(HOOPS, HOOPS[1:]):
            if a <= y <= b:
                return 1.0 - 0.05 * math.sin(math.pi * (y - a) / (b - a))
        return 1.0
    nphi = 14
    skins = []
    for off, inner in ((0.0, False), (-0.016, True)):
        rows = []
        for y in ys:
            s = scale(y)
            rows.append([P.bm.verts.new(arch_pt(y, math.pi * k / nphi, (0.87 + off) * s, (1.10 + off) * s)) for k in range(nphi + 1)])
        skins.append(rows)
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(nphi):
                f = P.face([r0[k], r0[k + 1], r1[k + 1], r1[k]], CANVAS, lambda c: Vector((0, c.y, SIDE_TOP - 0.06)), outward=not inner)
                if f:
                    f[P.tl] = 0.36 if inner else 1.0
    # the front and back openings: half closed, the cloth drawn back to each side, the dark inside showing
    for yend, sg in ((TILT_Y0, -1), (TILT_Y1, 1)):
        for sx in (-1, 1):
            outer, inner = [], []
            for i in range(7):
                phi = math.pi / 2 + sx * (math.pi / 2) * i / 6 * -1 if False else (math.pi / 2 - sx * (math.pi / 2) * i / 6)
                p = arch_pt(yend, phi, 0.87, 1.10)
                q = Vector((p.x * 0.34 * (i / 6) + p.x * 0.66 * (1 - i / 6) * 0.0 + (0 if i == 0 else 0), yend + sg * 0.07 * math.sin(math.pi * i / 6) + sg * 0.03, p.z - 0.16 * (i / 6) ** 1.5))
                if i == 0:
                    q = p.copy()
                outer.append((p, q))
            for off, dark in ((0.0, False), (-sg * 0.012, True)):
                vs = [(P.bm.verts.new(p + Vector((0, off, 0))), P.bm.verts.new(q + Vector((0, off, 0)))) for p, q in outer]
                for (a0, b0), (a1, b1) in zip(vs, vs[1:]):
                    f = P.face([a0, a1, b1, b0], CANVAS, Vector((0, yend, 1.8)) , outward=True)
                    if f:
                        f.normal_update()
                        want = sg * (-1 if dark else 1)
                        if f.normal.y * want < 0:
                            f.normal_flip()
                        f[P.tl] = 0.45 if dark else 1.0
            # the tie where each side is gathered
            tp = outer[4][1]
            tube(P, ROPE, [tp + Vector((0, 0.0, 0.06)), tp + Vector((0, sg * 0.04, -0.06))], [0.012, 0.012], sides=4)
    # rope lacing: zigzags up each hoop, over the canvas, and a loop at each end of the bed side
    P.tone = 1.0
    for h in HOOPS:
        pts = []
        nz = 26
        for i in range(nz + 1):
            phi = math.pi * i / nz
            pts.append(arch_pt(h + (0.02 if i % 2 else -0.02), phi, 0.878, 1.108))
        tube(P, ROPE, pts, [0.006] * len(pts), sides=3)


# ------------------------------------------------------------------ the body
def body():
    P = Part("body")
    P.tone = 1.0
    tilt(P)
    P.smooth = False
    t = lambda: rng.uniform(0.93, 1.07)
    # bed: floor, three planks a side, front wall, tailgate, corner posts
    P.tone = 1.0
    box(P, TIMBER, (0, BED_L / 2, FLOOR_TOP - 0.03), (BED_W, BED_L, 0.06))
    for sx in (-1, 1):
        for z0, z1 in ((1.08, 1.25), (1.27, 1.44), (1.46, 1.62)):
            P.tone = t()
            box(P, TIMBER, (sx * (HW - 0.025), BED_L / 2, (z0 + z1) / 2), (0.05, BED_L, z1 - z0))
    for z0, z1 in ((1.08, 1.25), (1.27, 1.44), (1.46, 1.62)):
        P.tone = t()
        box(P, TIMBER, (0, 0.025, (z0 + z1) / 2), (BED_W - 0.1, 0.05, z1 - z0))                       # the front wall
        box(P, TIMBER, (0, BED_L + 0.025, (z0 + z1) / 2), (BED_W - 0.1, 0.05, z1 - z0))               # the tailgate, held up
    P.tone = 1.0
    for sx in (-1, 1):
        for y in (0.04, BED_L - 0.04):
            box(P, TIMBER, (sx * (HW - 0.04), y, 1.34), (0.08, 0.08, 0.66))
    # iron straps: at each hoop on both sides, and the corners
    for sx in (-1, 1):
        for y in HOOPS:
            box(P, IRON, (sx * (HW + 0.006), y, 1.35), (0.014, 0.07, 0.62))
    for sx in (-1, 1):                                                  # the straps over the front and the back
        for yy in (-0.004, BED_L + 0.054):
            box(P, IRON, (sx * 0.4, yy, 1.35), (0.07, 0.014, 0.6))
    # the driver's bench and its footboard
    P.tone = 1.0
    box(P, TIMBER, (0, 0.27, 1.515), (1.5, 0.34, 0.045))
    for sx in (-1, 1):
        box(P, TIMBER, (sx * 0.62, 0.27, 1.3), (0.05, 0.3, 0.43))
    box(P, TIMBER, (0, -0.22, 1.19), (1.5, 0.34, 0.04))
    for sx in (-1, 1):
        tube(P, TIMBER, [Vector((sx * 0.6, 0.0, 1.1)), Vector((sx * 0.6, -0.34, 1.18))], [0.025, 0.025], sides=4)
    # the underframe: bolsters, reach, rear axle and its blocks
    box(P, TIMBER, (0, Y_REAR_AXLE, 0.975), (1.56, 0.26, 0.09))
    for sx in (-1, 1):
        box(P, TIMBER, (sx * 0.6, Y_REAR_AXLE, 0.81), (0.14, 0.2, 0.2))
    box(P, TIMBER, (0, 1.65, 0.895), (0.1, 1.9, 0.07))
    box(P, TIMBER, (0, Y_REAR_AXLE, R_REAR), (2.0, 0.09, 0.09))
    for sx in (-1, 1):
        box(P, IRON, (sx * 0.98, Y_REAR_AXLE, R_REAR), (0.07, 0.07, 0.07))
    # the brake: a lever by the bench on the right (-X), a rod back, a block against the right rear tyre
    bx = -(HW + 0.1)
    beam(P, TIMBER, (bx, 0.46, 1.02), (bx, 0.2, 1.95), 0.045, 0.04)
    box(P, TIMBER, (bx, 0.2, 1.95), (0.16, 0.04, 0.04))
    tube(P, IRON, [Vector((bx, 0.44, 1.15)), Vector((-0.87, 1.80, 0.7))], [0.013, 0.013], sides=6, caps=(True, True))
    box(P, TIMBER, (-0.935, 1.86, 0.67), (0.07, 0.07, 0.13))
    box(P, IRON, (bx, 0.44, 1.15), (0.05, 0.05, 0.05))
    # the water barrel, strapped to the right side between the wheels
    bc = Vector((-(HW + 0.2), 1.62, 1.1))
    lathe(P, TIMBER, bc, Z, X, [(0.0, 0.15, 0.15), (0.08, 0.185, 0.185), (0.2, 0.2, 0.2), (0.32, 0.185, 0.185), (0.4, 0.15, 0.15), (0.41, 0.0, 0.0)], sides=12, caps=(True, False))
    for zz in (0.09, 0.32):
        lathe(P, IRON, bc, Z, X, [(zz - 0.012, 0.19, 0.19), (zz + 0.012, 0.19, 0.19)], sides=12) if False else lathe(P, IRON, bc, Z, X, [(zz - 0.012, 0.192 + 0.002, 0.192 + 0.002), (zz + 0.012, 0.192 + 0.002, 0.192 + 0.002)], sides=12)
    box(P, IRON, (-(HW + 0.015), 1.62, 1.13), (0.03, 0.2, 0.025))
    # the lantern hanging from the rearmost hoop, and the bucket under the tailgate
    lc = Vector((0, HOOPS[-1] + 0.14, 2.42))
    lathe(P, IRON, lc, Z, X, [(0.0, 0.05, 0.05), (0.02, 0.06, 0.06), (0.14, 0.06, 0.06), (0.17, 0.035, 0.035), (0.19, 0.0, 0.0)], sides=6, caps=(True, False))
    tube(P, IRON, [lc + Vector((0, 0, 0.18)), Vector((0, HOOPS[-1] + 0.02, 2.66))], [0.008, 0.008], sides=4)
    bk = Vector((0, BED_L + 0.15, 0.78))
    lathe(P, TIMBER, bk, Z, X, [(0.0, 0.1, 0.1), (0.2, 0.135, 0.135), (0.21, 0.0, 0.0)], sides=10, caps=(True, False))
    for zz in (0.04, 0.16):
        lathe(P, IRON, bk, Z, X, [(zz - 0.01, 0.1 + 0.035 * zz / 0.2 + 0.004, 0.1 + 0.035 * zz / 0.2 + 0.004), (zz + 0.01, 0.1 + 0.035 * zz / 0.2 + 0.004, 0.1 + 0.035 * zz / 0.2 + 0.004)], sides=10)
    pts = [bk + Vector((-0.135, 0, 0.2)), bk + Vector((-0.1, 0, 0.32)), bk + Vector((0, 0, 0.36)), bk + Vector((0.1, 0, 0.32)), bk + Vector((0.135, 0, 0.2))]
    tube(P, IRON, pts, [0.007] * 5, sides=4)
    tube(P, IRON, [bk + Vector((0, 0, 0.36)), Vector((0, BED_L + 0.08, 1.04))], [0.007, 0.007], sides=4)
    # the tailgate chains: from the gate's top corners to the posts, with a little slack
    for sx in (-1, 1):
        pts = [Vector((sx * 0.62, BED_L + 0.07, 1.6)), Vector((sx * 0.7, BED_L + 0.14, 1.5)), Vector((sx * 0.74, BED_L + 0.2, 1.4)), Vector((sx * 0.8, BED_L + 0.16, 1.28)),
               Vector((sx * (HW + 0.012), BED_L - 0.1, 1.3))]
        tube(P, IRON, pts, [0.011] * 5, sides=4)
    return P


# ------------------------------------------------------------------ the front axle (turns about the kingpin) and the pole
def front_axle_part(kp):
    P = Part("front_axle")
    P.smooth = False
    ax = Vector((0, Y_FRONT_AXLE, R_FRONT))
    box(P, TIMBER, ax, (2.0, 0.09, 0.09))
    for sx in (-1, 1):
        box(P, IRON, ax + Vector((sx * 0.98, 0, 0)), (0.07, 0.07, 0.07))
    box(P, TIMBER, (0, Y_FRONT_AXLE, 0.975), (1.56, 0.26, 0.09))                    # the bolster, just under the bed
    tube(P, IRON, [Vector((0, Y_FRONT_AXLE, 0.5)), Vector((0, Y_FRONT_AXLE, 1.0))], [0.03, 0.03], sides=8)       # the kingpin
    for sx in (-1, 1):                                                              # the hounds: two boards forward from the axle
        beam(P, TIMBER, (sx * 0.42, Y_FRONT_AXLE + 0.02, 0.56), (sx * 0.07, 0.28, POLE_Z + 0.02), 0.05, 0.09)
        box(P, TIMBER, (sx * 0.45, Y_FRONT_AXLE, 0.78), (0.12, 0.2, 0.36))          # the block up to the bolster
    return P


def pole_part(root):
    P = Part("pole")
    P.smooth = False
    a = math.asin((POLE_Z - 0.04) / POLE_LEN)
    d = Vector((0, -math.cos(a), -math.sin(a)))
    tube(P, TIMBER, [root, root + d * POLE_LEN], [0.055, 0.04], sides=6, caps=(False, True))
    cb = root + d * 0.5
    box(P, TIMBER, cb, (1.24, 0.06, 0.06))
    for sx in (-1, 1):
        box(P, IRON, cb + Vector((sx * 0.625, 0, 0)), (0.05, 0.08, 0.08))
    lathe(P, IRON, root, d, X, [(-0.02, 0.075, 0.075), (0.03, 0.075, 0.075)], sides=8)
    return P, a


# ------------------------------------------------------------------ the build
def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    tint = lambda key, k=1.0: tuple(x * k for x in PAL[key]["light"])
    arr = C.atlas({
        "timber": lambda h, w: C.swatch_cell("timber", h, w, tint("timber", LOOK_K["timber"])),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, tint("iron", LOOK_K["iron"])),
        "canvas": lambda h, w: C.swatch_cell("canvas", h, w, tint("canvas", LOOK_K["canvas"])),
        "rope": lambda h, w: C.swatch_cell("canvas", h, w, tint("timber", LOOK_K["timber"])),
    })
    img = bh.make_image(arr)
    MAT.append(C._atlas_material("house", img)[0])
    tris = {}

    kp = Vector((0, Y_FRONT_AXLE, 0.95))                              # the kingpin
    root = Vector((0, Y_FRONT_AXLE, POLE_Z))                          # where the pole pins to the front axle
    body_obj, tris["body"] = finish(body())
    fa_obj, tris["front_axle"] = finish(front_axle_part(kp), kp)
    pole_p, pole_a = pole_part(root)
    pole_obj, tris["pole"] = finish(pole_p, root, parent=fa_obj)
    hubs = {"wheel_FL": (WHEEL_X, Y_FRONT_AXLE, R_FRONT, R_FRONT, fa_obj), "wheel_FR": (-WHEEL_X, Y_FRONT_AXLE, R_FRONT, R_FRONT, fa_obj),
            "wheel_RL": (WHEEL_X, Y_REAR_AXLE, R_REAR, R_REAR, None), "wheel_RR": (-WHEEL_X, Y_REAR_AXLE, R_REAR, R_REAR, None)}
    for i, (name, (x, y, z, r, par)) in enumerate(hubs.items()):
        o, tris[name] = finish(wheel(name, r, 0.13 * i), (x, y, z), parent=par, props={"r": r}, built_at_origin=True)
    empties = {"hitch": (0, Y_FRONT_AXLE - 0.5, POLE_Z), "hitch_L": (0.55, Y_FRONT_AXLE - 0.5, POLE_Z), "hitch_R": (-0.55, Y_FRONT_AXLE - 0.5, POLE_Z),
               "seat": (0, 0.27, 1.54), "cargo": (0, 1.9, FLOOR_TOP), "light": (0, HOOPS[-1] + 0.14, 2.45)}
    for n, loc in empties.items():
        empty(n, loc)
    total = sum(tris.values())
    print("WAGON_TRIANGLES", total, tris)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True, export_apply=True, export_extras=True,
        export_texcoords=True, export_normals=True, export_vertex_color="MATERIAL",
        export_materials="EXPORT", export_image_format="AUTO", export_jpeg_quality=82,
        export_cameras=False, export_lights=False, export_animations=False,
    )
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    print("WAGON_BYTES", os.path.getsize(out))
    check(out, total, hubs)
    print("WAGON_OUT", out)


# ------------------------------------------------------------------ the checks the README lists, read back from the file
def check(path, total, hubs):
    data = open(path, "rb").read()
    jl = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + jl])
    nodes = j["nodes"]
    names = {n.get("name"): i for i, n in enumerate(nodes)}
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i
    ok = True

    def report(label, good, extra=""):
        nonlocal ok
        ok = ok and good
        print("CHECK", "ok  " if good else "FAIL", label, extra)
    want = ["body", "wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR", "front_axle", "pole", "hitch", "hitch_L", "hitch_R", "seat", "cargo", "light"]
    report("every named piece is in the file", all(n in names for n in want), "missing: " + ", ".join(n for n in want if n not in names))

    def world(i):
        p = Vector((0, 0, 0))
        while i is not None:
            t = nodes[i].get("translation", [0, 0, 0])
            p += Vector(t)
            i = parent.get(i)
        return p                                                       # (no rotations at rest)

    def bounds(i):
        m = j["meshes"][nodes[i]["mesh"]]["primitives"][0]
        acc = j["accessors"][m["attributes"]["POSITION"]]
        return Vector(acc["min"]), Vector(acc["max"])
    for n, (x, y, z, r, par) in hubs.items():
        i = names[n]
        w = world(i)
        lo, hi = bounds(i)
        centre = (lo + hi) / 2
        rr = nodes[i].get("extras", {}).get("r")
        report(n + " origin on its axle (height = radius)", abs(w.y - r) < 0.01, "y=%.3f r=%.3f" % (w.y, r))
        report(n + " mesh centred on the hub", abs(centre.x) < 0.01 and abs(centre.y) < 0.01 and abs(centre.z) < 0.01, "centre=(%.3f, %.3f, %.3f)" % tuple(centre))
        report(n + " has r within 2 cm of its true radius", rr is not None and abs(rr - (hi.y - lo.y) / 2) < 0.02, "r=%s measured %.3f" % (rr, (hi.y - lo.y) / 2))
    fa = names["front_axle"]
    report("front wheels and pole are children of front_axle", all(parent.get(names[n]) == fa for n in ("wheel_FL", "wheel_FR", "pole")))
    report("front_axle origin straight above the front axle's centre", abs(world(fa).x) < 0.01 and abs(world(fa).z + Y_FRONT_AXLE) < 0.01, "at x=%.2f, z=%.2f (glTF), height %.2f" % (world(fa).x, world(fa).z, world(fa).y))
    report("under budget: triangles < 10,000", total < 10000, str(total))
    size = os.path.getsize(path)
    report("under budget: file < 1 MB", size < 1_000_000, "%.2f MB" % (size / 1e6))
    print("WAGON_CHECKS", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    main()
