"""Theseus, built on the ranger-man body from docs/art/sheets/character-theseus.md. STAGED ONLY until approved.

    ~/bv/bin/python tools/blender/bpy_run.py tools/blender/characters/build_theseus.py -- [--out PATH]

Output: tools/blender/characters/staged/theseus.glb. The scene, the shirt, the rolled sleeves, the bare skin, the belt and the export are Odysseus's build (build_odysseus.py, "O" here);
the pictures are theseus_paint.py's, the head and hair theseus_head.py's, the cloak theseus_cloth.py's, and the rest is here: the skirt of his tunic, legs bare to the hip,
sandals laced up the calf, his father's sword, and the ball of thread, which is a piece by itself (node "Theseus_Thread") so the game can show him with it or without.
"""
import math
import os
import sys
import types

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def borrow(name, pairs):
    """another figure's script as a module, changed where `pairs` say so and without running it"""
    s = open(os.path.join(HERE, name)).read().rstrip()
    assert s.endswith("\nmain()"), name + " has moved on"
    s = s[:-len("main()")]
    for a, b, n in pairs:
        if s.count(a) != n:
            raise SystemExit("%s has moved on; %d of: %s" % (name, s.count(a), a[:80]))
        s = s.replace(a, b)
    m = types.ModuleType(name[:-3] + "_parts")
    m.__file__ = os.path.join(HERE, name)
    sys.modules[m.__name__] = m
    exec(compile(s, m.__file__, "exec"), m.__dict__)
    return m


SHADED = ("Waistcoat", "Sleeves", "Breeches", "Skirt", "Neck", "Sandals")                    # what the shade is worked out for
O = borrow("build_odysseus.py", [
    ("import odysseus_head as H ", "import theseus_head as H ", 1),
    ("import odysseus_paint as P ", "import theseus_paint as P ", 1),
    ("P.paint_coat()", "P.paint_cloak()", 1),
    ('"staged", "odysseus.glb"', '"staged", "theseus.glb"', 1),
    ('"."), "odysseus")', '"."), "theseus")', 1),
    ("odysseus_skin", "theseus_skin", 4),
    ("ODYSSEUS_OUT", "THESEUS_OUT", 1), ('"Odysseus_"', '"Theseus_"', 1), ('"odysseus_"', '"theseus_"', 2),
    ('on_atlas = ["Corin_Waistcoat", "Corin_Sleeves", "Corin_Breeches", "Corin_Hood"]', "on_atlas = [" + ", ".join('"Corin_%s"' % n for n in SHADED) + "]", 1),
    ("aN = math.radians(46)", "aN = 0.0", 1),                                               # a round closed neck, its edge where edge() below says
    ("e = Vector((nc[0] + 0.080 * math.sin(a), nc[1] - 0.076 * math.cos(a), 0))", "e = STATE['edge'](a)", 1),
    ("top = 1.445 + (0.055 + 0.040 * (1 - math.cos(a)) / 2) * t", "top = 1.445 + (e.z - 1.445) * t", 1),
    ("max(min(z, 1.545), last[i].z + 0.010 * t)", "max(min(z, 1.575), last[i].z + 0.010 * t)", 1),
    ("r = r - 0.014 * ", "r = r - 0.0 * ", 1),                                              # no coat to tuck the shirt under
    ("for col, sg in ((0, 1), (NT, -1)):", "for col, sg in ():", 1),                        # and no lapels
    ("lg = OB.legs(arm, C, R.decimate_free)", "lg = OB.legs(arm, C, R.decimate_free, 1500)", 1),
    ("> 0.482]", "> 0.775]", 1),                                                            # bare to the hip, under the skirt
])
import telemachus_cloth as Q  # noqa: E402
import theseus_cloth as TC  # noqa: E402
import theseus_head as H  # noqa: E402
import theseus_paint as P  # noqa: E402
C, R, STATE, OB = O.C, O.R, O.STATE, O.OB
grid, tube, band, fresh, polar, bind, drop, mesh_object, bmesh_fix, smooth01 = (
    O.grid, O.tube, O.band, O.fresh, O.polar, O.bind, O.drop, O.mesh_object, O.bmesh_fix, O.smooth01)
TAU, ZBELT = O.TAU, O.ZBELT
D = lambda n: bpy.data.objects[n]
O.V_FOOT = 9.0                                                                               # closed to the neck
O.half_open = lambda z: 0.0
O.coat_edge = lambda z: 10.0                                                                 # belt_r(): no coat under the belt

# ------------------------------------------------------------------ his skin and legs
SOLE = 0.010                                                                                 # how thick his sandals are, and how far they lift him
_skin, _legs, _centre = OB.skin_colour, OB.legs, OB.centre
OB.LEG = OB.LEG[:-1] + [(0.560, 0.0600, 0.063, 0.057), (0.610, 0.0645, 0.067, 0.062), (0.670, 0.0705, 0.073, 0.069), (0.730, 0.0765, 0.079, 0.075), (0.800, 0.0830, 0.085, 0.081)]
OB.TOP = 0.800


def centre(z):
    x, y = _centre(z)
    return x + 0.007 * smooth01((z - 0.56) / 0.22), y + 0.008 * smooth01((z - 0.60) / 0.15)


def legs(*a, **k):
    o = _legs(*a, **k)
    for v in o.data.vertices:
        v.co.z += SOLE * smooth01((0.16 - v.co.z) / 0.10)
    return o


def skin_colour(p, n, base):
    """a young man's: no hair on his chest or arms"""
    n = np.where((np.abs(p[..., :1]) > 0.40) & (p[..., 2:3] > 0.8), np.stack([n[..., 0], n[..., 1], np.minimum(n[..., 2], -0.31)], -1), n)
    return _skin(np.where((np.abs(p[..., :1]) < 0.40) & (p[..., 2:3] > 0.8), np.stack([p[..., 0], p[..., 1], np.maximum(p[..., 2], 1.43)], -1), p), n, base)


def plate(bm, uvl, c, u, v, n, hw, hh, r):
    """a plain old bronze plate, a little domed, a stud at each end"""
    rows = []
    for k, o in ((1.0, -0.002), (1.0, 0.0030), (0.86, 0.0050), (0.40, 0.0068), (0.0, 0.0072)):
        rows.append([c + u * (hw * 1.15 * k * a) + v * (hh * 0.92 * k * b) + n * o for a, b in ((-1, -0.75), (-1, 0.75), (-0.8, 1), (0.8, 1), (1, 0.75), (1, -0.75), (0.8, -1), (-0.8, -1))])
    grid(bm, uvl, rows, "scarf", lambda j, i: (0.1 + 0.1 * i, 0.1 + 0.2 * j), close=True, flip=True)
    for s in (-0.72, 0.72):
        q = c + u * (hw * 1.15 * s) + n * 0.004
        rows = [[q + (u * math.cos(t) + v * math.sin(t)) * k + n * o for t in np.linspace(0, TAU, 6, endpoint=False)] for k, o in ((0.0050, 0.0), (0.0038, 0.0032), (0.0, 0.0042))]
        grid(bm, uvl, rows, "scarf", lambda j, i: (0.6 + 0.05 * i, 0.5 + 0.2 * j), close=True, flip=False)


OB.skin_colour, OB.legs, OB.centre, O.buckle = skin_colour, legs, centre, plate


# ------------------------------------------------------------------ the tunic
def outward(o, cx=0.0, cy=0.035):
    if sum((p.normal.x * (p.center.x - cx) + p.normal.y * (p.center.y - cy)) * p.area for p in o.data.polygons) < 0:
        o.data.flip_normals()
    return o


def edge():
    """where the neck of his tunic lies: round the throat in front, up over the slope of the shoulders behind, 5 mm clear of the skin"""
    h = D("SuperHero_Male")
    tree = BVHTree.FromPolygons(Q.verts(h).tolist(), [p.vertices[:] for p in h.data.polygons])
    A = np.linspace(-math.pi, math.pi, 73)
    z = 1.502 + 0.062 * np.array([smooth01((abs(a) - 0.75) / 1.25) for a in A])
    r = []
    for a, q in zip(A, z):
        d = Vector((math.sin(a), -math.cos(a), 0))
        g = [tree.ray_cast(Vector((0, 0.028, q + e)) + d * 0.18, -d, 0.16) for e in (-0.004, 0.0, 0.006)]
        r.append(max([0.078] + [0.18 - x[3] + 0.005 for x in g if x[0] is not None and x[3] > 0.04]))
    for _ in range(5):
        r[1:-1] = [max(b, 0.25 * a + 0.5 * b + 0.25 * c) if k % 2 else 0.25 * a + 0.5 * b + 0.25 * c for k, (a, b, c) in enumerate(zip(r, r[1:], r[2:]))]
        r[0] = r[-1] = (r[1] + r[-2]) / 2
    print("NECK EDGE", np.round(r[::9], 3))

    def at(a):
        a = (a + math.pi) % TAU - math.pi
        q = float(np.interp(a, A, r))
        return Vector((q * math.sin(a), 0.028 - q * math.cos(a), float(np.interp(a, A, z))))
    STATE["edge"] = at
    return at


def neckband(arm, ref):
    """the woven band round the neck of it, laid on the shirt's own top edge"""
    n = 48
    rows = [[], [], [], []]
    for i in range(n):
        a = TAU * i / n
        e = STATE["edge"](a)
        d = Vector((math.sin(a), -math.cos(a), 0))
        low = smooth01((1 - math.cos(a)) / 1.2)                                                 # behind, it lies on a steeper slope
        for row, (dr, dz) in zip(rows, ((-0.0040, -0.006), (-0.0010, 0.0050), (0.0050, 0.0045), (0.0165 - 0.003 * low, -0.0060 - 0.003 * low))):
            row.append(e + d * dr + Vector((0, 0, dz)))
    bm, uvl = fresh()
    vv = (0.0, 0.10, 0.22, 1.0)
    grid(bm, uvl, rows, "neck", lambda j, i: (abs((i * 4 / n) % 2 - 1), vv[j]), close=True, flip=True)
    o = outward(mesh_object("Corin_Neck", bm), 0, 0.028)
    bmesh_fix(o)
    C.transfer_weights(o, ref, 4)
    return bind(o, arm)


HEMZ, BAND = 0.548, 0.088


def skirt_r(z, a):
    zs, tab = STATE["skirt"]
    t = smooth01((1.045 - z) / 0.40)
    w = math.sin(13 * a + 1.3 * math.sin(3 * a) + 0.4) + 0.45 * math.sin(23 * a + 2 * math.sin(2 * a))
    return float(O.table_at(zs, tab, max(z, 0.70), a)) - 0.008 - 0.012 * max(0.0, -math.cos(a)) * (1 - t) + 0.014 * t + (0.0015 + 0.0085 * t) * w


def skirt(arm):
    """from under the belt to just above the knee: soft folds, a woven band round its hem, the cloth turned up inside it"""
    n = 56
    zs = [1.082, 1.062, 1.043, 1.005, 0.955, 0.895, 0.830, 0.765, 0.700, HEMZ + BAND, HEMZ + BAND / 2, HEMZ]
    rows = []
    for k, z in enumerate(zs):
        row = []
        for i in range(n + 1):
            a = math.pi + TAU * i / n
            zz = z + (0.006 * math.sin(2 * a + 1) + 0.004 * math.sin(5 * a)) * smooth01((0.80 - z) / 0.2)
            r = skirt_r(z, a) if z < 1.045 else float(O.shirt_r(z, a)) * 0.5 + 0.5 * skirt_r(1.045, a)
            row.append(polar(r, a, zz))
        rows.append(row)
    bm, uvl = fresh()
    vs = lambda z: (z - (HEMZ + BAND)) / (1.082 - HEMZ - BAND)
    grid(bm, uvl, rows[:10], "skirt", lambda j, i: (i / n, vs(zs[j])))
    grid(bm, uvl, rows[9:12], "hem", lambda j, i: (abs((i * 8 / n) % 2 - 1), (1.0, 0.5, 0.0)[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    o = mesh_object("Corin_Skirt", bm)
    outward(o)
    names = Q.bones(arm)
    Q.put_weights(o, Q.skirt_w(Q.verts(o), names), names)
    bind(o, arm)
    s = Q.Cape.of(o, arm, lambda p: p[:, 2] > 1.03)
    at = [[min(o.data.vertices, key=lambda v: (v.co - p).length_squared).index for p in row[:n]] for row in rows[8:]]
    s.clear(arm, ["Corin_Breeches", "Corin_Shins"], rounds=5, gap=0.009).back_to(o)
    turned_up(o, at)
    return o


def turned_up(o, at):
    """the cloth turned up inside the hem. Every point of it is a copy of the point outside it, 7 mm in, and moves as that one does:
    a lining with a mind of its own came out through the hem in the walk"""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    uvl, dl = bm.loops.layers.uv.active, bm.verts.layers.deform.active
    bm.faces.ensure_lookup_table()
    n, mat, rows = len(at[0]), bm.faces[0].material_index, [at[-1]]
    for d, up, row in ((0.004, 0.003, at[-1]), (0.007, 0.0, at[-2]), (0.007, 0.0, at[-3]), (0.007, 0.0, at[-4])):
        rows.append(range(len(bm.verts), len(bm.verts) + n))
        for i in row:
            p, w = bm.verts[i].co.copy(), dict(bm.verts[i][dl].items())
            v = bm.verts.new(p + Vector((O.CEN[0] - p.x, O.CEN[1] - p.y, 0)).normalized() * d + Vector((0, 0, up)))
            for g, x in w.items():
                v[dl][g] = x
            bm.verts.ensure_lookup_table()
    bm.verts.ensure_lookup_table()
    rows = [[bm.verts[i] for i in row] for row in rows]
    for j in range(len(rows) - 1):
        for i in range(n):
            k = (i + 1) % n
            f = bm.faces.new((rows[j][i], rows[j][k], rows[j + 1][k], rows[j + 1][i]))
            f.smooth, f.material_index = True, mat
            f.normal_update()
            c = f.calc_center_median()
            if j and f.normal.dot(Vector((O.CEN[0] - c.x, O.CEN[1] - c.y, 0))) < 0 or not j and f.normal.z > 0:
                f.normal_flip()
            for l in f.loops:
                jj, ii = next((a, b) for a, b in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)) if rows[a][b % n] is l.vert)
                l[uvl].uv = C.tile_uv("skirt", ii / n, 0.05 + 0.09 * jj)
    bm.to_mesh(o.data)
    bm.free()


def under(arm):
    """what is left of the ranger's breeches: a short cloth, dark, that is only ever seen up under the skirt"""
    o = D("Corin_Breeches")
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < 0.700], context="FACES")
    uvl = bm.loops.layers.uv.active
    for f in bm.faces:
        for l in f.loops:
            l[uvl].uv = C.tile_uv("breeches", 0.5 + l.vert.co.x * 2, (l.vert.co.z - 0.70) / 0.45)
    bm.to_mesh(o.data)
    bm.free()


# ------------------------------------------------------------------ the sandals
def sandals(arm):
    lg = D("Corin_Shins")
    V = Q.verts(lg)
    keep = [p.vertices[:] for p in lg.data.polygons if V[p.vertices[0]][0] > 0]
    tree = BVHTree.FromPolygons(V.tolist(), keep)
    bm, uvl = fresh()

    def lace(path, out, w, thick=0.0026, tile="strap", close=False, rep=0.10):
        """a flat thong along path; out: away from the skin at each point"""
        n, rows, s, u = len(path), [[], [], [], []], 0.0, []
        for i, p in enumerate(path):
            t = (path[(i + 1) % n if close else min(i + 1, n - 1)] - path[(i - 1) % n if close else max(i - 1, 0)]).normalized()
            q = t.cross(out[i]).normalized()
            for row, (a, b) in zip(rows, ((-1, -0.6), (-0.8, 1.0), (0.8, 1.0), (1, -0.6))):
                row.append(p + q * (a * w / 2) + out[i] * (b * thick))
            u.append(s)
            s += (path[(i + 1) % n] - p).length
        u.append(s)
        grid(bm, uvl, rows, tile, lambda j, i: (abs((u[i] / rep) % 2 - 1), (0.0, 0.12, 0.88, 1.0)[j]), close=close)

    def hit(o, d, reach=0.16):
        h = tree.ray_cast(o + d * reach, -d, reach)
        return (h[0], h[1]) if h[0] is not None else None

    # the sole
    foot = V[(V[:, 0] > 0) & (V[:, 2] < 0.040)][:, :2]
    mid = np.array([foot[:, 0].mean(), 0.0])
    ys = np.linspace(foot[:, 1].min() - 0.005, foot[:, 1].max() + 0.005, 13)
    L_, R_ = [], []
    for y in ys:
        q = foot[np.abs(foot[:, 1] - np.clip(y, foot[:, 1].min() + 0.006, foot[:, 1].max() - 0.006)) < 0.012]
        L_.append(q[:, 0].min() - 0.0045)
        R_.append(q[:, 0].max() + 0.0045)
    for a in (L_, R_):
        for _ in range(2):
            a[1:-1] = [0.25 * a[k - 1] + 0.5 * a[k] + 0.25 * a[k + 1] for k in range(1, len(a) - 1)]
    w = 0.30
    for k in (0, -1):                                                                          # rounded at the toe and the heel
        c = (L_[k] + R_[k]) / 2
        L_[k], R_[k] = c + (L_[k] - c) * 0.62, c + (R_[k] - c) * 0.62
    ring = [(x, y) for x, y in zip(R_, ys)] + [(x, y) for x, y in zip(L_[::-1], ys[::-1])]
    m = len(ring)
    c2 = np.mean(ring, 0)
    rows = [[Vector((c2[0] + (x - c2[0]) * k, c2[1] + (y - c2[1]) * k, z)) for x, y in ring] for k, z in ((0.0, 0.0), (0.975, 0.0), (1.0, 0.003), (1.0, SOLE - 0.001), (0.985, SOLE + 0.0012), (0.0, SOLE + 0.0012))]
    grid(bm, uvl, rows, "sandal", lambda j, i: (0.5 + (rows[j][i % m].x - c2[0]) * 4, 0.5 + (rows[j][i % m].y - c2[1]) * 3 + 0.02 * j), close=True)

    def over(y0, y1, w, n=9, lift=0.0, z0=0.028):
        """a strap over the foot, from the sole on the inside (at y0) to the sole on the outside (y1)"""
        P_, N_ = [], []
        for i in range(n):
            t = i / (n - 1)
            y = y0 + (y1 - y0) * (0.5 - 0.5 * math.cos(math.pi * t))
            k = np.interp(y, ys, np.arange(len(ys)))
            xl, xr = np.interp(k, np.arange(len(ys)), L_), np.interp(k, np.arange(len(ys)), R_)
            o = Vector(((xl + xr) / 2, y, z0))
            th = math.radians(-100 + 200 * t)
            h = hit(o, Vector((math.sin(th), 0, math.cos(th))))
            if i in (0, n - 1) or h is None:
                x = xl + 0.003 if t < 0.5 else xr - 0.003
                P_.append(Vector((x, y, SOLE)))
                N_.append(Vector((-1 if t < 0.5 else 1, 0, 0.1)).normalized())
                continue
            P_.append(h[0] + h[1] * (0.0012 + lift))
            N_.append(h[1])
        for _ in range(2):                                                                     # bridged where it would dip between the toes
            for i in range(2, n - 2):
                q = (P_[i - 1] + P_[i + 1]) / 2
                e = (q - P_[i]).dot(N_[i])
                if e > 0:
                    P_[i] = P_[i] + N_[i] * e
        lace(P_, N_, w)
    over(-0.092, -0.070, 0.013, 10, z0=0.022)
    over(-0.066, 0.010, 0.011, lift=0.0004)
    over(0.004, -0.058, 0.011, lift=0.0030)
    over(-0.012, 0.050, 0.011, lift=0.0004)
    over(0.052, -0.004, 0.011, lift=0.0030)

    def round_(z, a):
        cx, cy = OB.centre(max(0.0, z - SOLE * smooth01((0.16 - z) / 0.10)))
        d = Vector((math.sin(a), -math.cos(a), 0))
        h = hit(Vector((cx, cy, z)), d)
        return h if h else (Vector((cx, cy, z)) + d * 0.04, d)
    for z, tilt, w in ((0.104, 0.020, 0.012), (0.306, 0.004, 0.012)):                           # round the ankle, and where the lacing ends
        q = [round_(z + tilt * math.cos(a) * 0.5, a) for a in np.linspace(0, TAU, 14, endpoint=False)]
        lace([p + n * 0.0016 for p, n in q], [n for _, n in q], w, close=True)
    for sg in (-1, 1):                                                                          # two thongs up the calf, crossing before and behind
        q = []
        for t in np.linspace(0, 1, 25):
            q.append(round_(0.118 + (0.304 - 0.118) * t, math.pi + sg * TAU * 1.5 * t))
        lace([p + n * (0.0012 + (0.0016 if sg > 0 else 0)) for p, n in q], [n for _, n in q], 0.0085)
    for a0, a1 in ((-2.0, -2.5), (2.0, 2.5)):                                                   # from the sole up both sides of the heel to the ankle strap
        x = np.interp(0.085, ys, L_ if a0 < 0 else R_)
        a, b = round_(0.075, a0), round_(0.106, a1 * 0.8)
        p0 = Vector((x, 0.080, SOLE))
        lace([p0, (p0 + a[0]) / 2 + a[1] * 0.003, a[0] + a[1] * 0.002, b[0] + b[1] * 0.0026], [a[1], a[1], a[1], b[1]], 0.012)
    p, nn = round_(0.306, 1.35)                                                                  # the bow, on the outside
    side = Vector((0, 0, 1)).cross(nn).normalized()
    p = p + nn * 0.005
    for s in (-1, 1):
        loop = [p, p + side * (0.016 * s) + Vector((0, 0, 0.006)) + nn * 0.003, p + side * (0.027 * s) + Vector((0, 0, -0.004)) + nn * 0.003, p + side * (0.014 * s) + Vector((0, 0, -0.010)) + nn * 0.002, p + nn * 0.001]
        lace(loop, [nn] * 5, 0.0065, 0.0016)
        end = [p, p + side * (0.008 * s) + Vector((0, 0, -0.020)) + nn * 0.002, p + side * (0.013 * s) + Vector((0, 0, -0.046)) + nn * 0.001]
        lace(end, [nn] * 3, 0.0065, 0.0016)
    o = mesh_object("Corin_Sandals", bm)
    bmesh_fix(o)
    r = o.copy()
    r.data = o.data.copy()
    bpy.context.scene.collection.objects.link(r)
    for v in r.data.vertices:
        v.co.x *= -1
    r.data.flip_normals()
    for q, s in ((o, "l"), (r, "r")):
        C.set_weights(q, lambda i, p: OB.leg_w(p, s))
    o = OB.B.join([o, r], "Corin_Sandals")
    return bind(o, arm)


# ------------------------------------------------------------------ the cloak and its pin
def cloak(arm):
    drop("Corin_Cloak", "Corin_Hood")
    trunk = ["Corin_Waistcoat", "Corin_Skirt", "Corin_Belt"]

    def uv(part, across, down):
        if part == "cap":
            return 0.004 + 0.992 * across, 0.996 - (0.996 - P.CLOAK_V - 0.003) * down
        return 0.004 + 0.992 * across, (P.CLOAK_V - 0.006) * (1 - down) + 0.002
    k = TC.Mantle(arm, trunk + ["Corin_Sleeves", "Corin_SleeveRolls", "Corin_Neck"], trunk, uv, STATE["edge"])
    c = D("Corin_SleeveRolls")                                                                # the left cuff lies closer behind his elbow, or it comes out through the cloak when he runs
    for v in c.data.vertices:
        if v.co.x > 0:
            v.co.y -= 0.016 * smooth01((v.co.y - 0.095) / 0.035)
    k.clear(arm, trunk + ["Corin_Sleeves", "Corin_SleeveRolls", "Corin_Shins"], rounds=9, gap=0.011)
    o = bind(k.mesh("Corin_Cloak", "Corin_Cloak"), arm)
    # a round bronze brooch, domed, with a rim
    i = k.pin[1]
    c = Vector((k.P[i[0]] + k.P[i[1]]) / 2)
    n = Vector((-0.45, -0.88, 0.16)).normalized()
    u = Vector((0, 0, 1)).cross(n).normalized()
    v = n.cross(u)
    c = c + n * 0.012
    bm, uvl = fresh()
    rows = [[c + (u * math.cos(t) + v * math.sin(t)) * r + n * h for t in np.linspace(0, TAU, 16, endpoint=False)] for r, h in (
        (0.0250, -0.007), (0.0275, -0.002), (0.0275, 0.002), (0.0245, 0.0048), (0.0205, 0.0032), (0.0150, 0.0072), (0.0080, 0.0098), (0.0, 0.0106))]
    grid(bm, uvl, rows, "scarf", lambda j, i: (0.5 + 0.055 * (8 - j) * math.cos(TAU * i / 16), 0.5 + 0.055 * (8 - j) * math.sin(TAU * i / 16)), close=True, flip=False)
    b = mesh_object("Corin_Brooch", bm)
    bmesh_fix(b)
    names = k.names
    w = (k.W[i[0]] + k.W[i[1]]) / 2
    Q.put_weights(b, Q.four(np.repeat(w[None], len(b.data.vertices), 0)), names)
    bind(b, arm)
    return o


# ------------------------------------------------------------------ what hangs from his belt
def sword(arm):
    """His father's: old bronze, an ivory hilt, a brown scabbard. On the left, a little forward of the cloak."""
    a0 = math.radians(48)
    d = Vector((0.20, 0.07, -0.977)).normalized()
    n0 = Vector((math.sin(a0), -math.cos(a0), 0))
    g = polar(float(O.belt_r(a0)) + 0.034, a0, ZBELT - 0.040)
    thin = (n0 - d * n0.dot(d)).normalized()
    flat = d.cross(thin).normalized()
    bm, uvl = fresh()
    sec = [(1.0, 0.0), (0.62, 0.80), (0.0, 1.0), (-0.62, 0.80), (-1.0, 0.0), (-0.62, -0.80), (0.0, -1.0), (0.62, -0.80)]

    def loft(prof, tile, uv):
        rows = [[g + d * (0.012 + s) + flat * (a * w) + thin * (b * h) for a, b in sec] for s, w, h in prof]
        return grid(bm, uvl, rows, tile, uv, close=True)
    fold = lambda i: 1 - abs(1 - i / 4)
    loft([(0.0, 0.0250, 0.0115), (0.12, 0.0245, 0.0112), (0.26, 0.0250, 0.0108), (0.36, 0.0235, 0.0100), (0.455, 0.0185, 0.0086)], "scabbard", lambda j, i: (fold(i), 0.95 - 0.22 * j))
    for s, w, h, e in ((0.000, 0.0250, 0.0115, 0.034), (0.052, 0.0249, 0.0114, 0.012), (0.205, 0.0250, 0.0110, 0.014)):      # the mouth and two bands
        loft([(s, w * 0.98, h * 0.98), (s + 0.002, w + 0.0032, h + 0.0030), (s + e, w + 0.0032, h + 0.0030), (s + e + 0.002, w * 0.98, h * 0.98)], "scarf", lambda j, i: (fold(i), 0.2 + 0.2 * j))
    V = loft([(0.408, 0.0208, 0.0092), (0.411, 0.0236, 0.0118), (0.450, 0.0205, 0.0106), (0.482, 0.0125, 0.0088), (0.497, 0.0020, 0.0024)], "scarf", lambda j, i: (fold(i), 0.1 + 0.2 * j))
    bm.faces.new(V[-1])
    # the guard, curled over at both ends; the ivory grip; a round pommel
    tube(bm, uvl, [g + d * 0.004 + flat * (0.050 * t) + d * (0.014 * abs(t) ** 3) for t in np.linspace(-1, 1, 9)], lambda t: 0.0088 + 0.0030 * abs(2 * t - 1) ** 5, 6, "scarf", rep=8)
    for s in (-1, 1):
        tube(bm, uvl, [g + d * 0.018 + flat * (0.050 * s) + (flat * (s * math.sin(t)) + d * (1 - math.cos(t))) * 0.010 for t in np.linspace(0.3, 4.4, 6)], lambda t: 0.0085 - 0.004 * t, 5, "scarf", rep=5)
    tube(bm, uvl, [g - d * s for s in np.linspace(0.0, 0.094, 8)], lambda t: 0.0128 + 0.0026 * math.sin(math.pi * t), 8, "staff", rep=7)
    tube(bm, uvl, [g - d * s for s in (0.090, 0.093, 0.101, 0.112, 0.123, 0.130, 0.133)], lambda t: (0.011, 0.0170, 0.0232, 0.0258, 0.0220, 0.0130, 0.0050)[int(round(t * 6))], 10, "scarf", rep=6)
    for s, da in ((0.020, -0.10), (0.058, 0.13)):                                              # two short straps up to the belt
        c = g + d * (0.012 + s) + thin * 0.004
        a1 = a0 + da
        top = polar(float(O.belt_r(a1)) + 0.0105, a1, ZBELT + 0.016)
        side = Vector((math.cos(a1), math.sin(a1), 0)) * 0.0085
        mid = polar(float(O.belt_r(a1)) + 0.0125, a1, ZBELT - 0.030)
        rows = [[p - side, p + side] for p in (top, top + Vector((0, 0, -0.030)) + n0 * 0.001, mid, (mid + c) / 2, c)]
        grid(bm, uvl, rows, "strap", lambda j, i: (0.2 + 0.12 * j, 0.1 + 0.8 * i))
        grid(bm, uvl, rows, "strap", lambda j, i: (0.2 + 0.12 * j, 0.1 + 0.8 * i), flip=True)
    o = mesh_object("Corin_Sword", bm)
    bmesh_fix(o)
    C.set_weights(o, lambda i, p: {"pelvis": 0.5, "thigh_l": 0.5})                            # all of it alike, so it stays straight
    return bind(o, arm)


def thread(arm):
    """Ariadne's ball of red thread on a loop at the right of his belt. A piece by itself: he has it only after she gives it to him."""
    a0 = math.radians(-37)
    n0 = Vector((math.sin(a0), -math.cos(a0), 0))
    rad = 0.047
    top = polar(float(O.belt_r(a0)) + 0.0085, a0, ZBELT + 0.020)
    zc = ZBELT - 0.020 - 0.045 - rad
    c = polar(max(float(O.belt_r(a0)) + 0.012, skirt_r(zc, a0) + 0.008) + rad, a0, zc)
    bm, uvl = fresh()
    u, v, n = Vector((math.cos(a0), math.sin(a0), 0)), Vector((0, 0, 1)), n0

    def ball(p, q, r_, lo, hi, m, k, w):                                                       # turns of it, wound round one axis: p, q span the turn, r_ is the axis
        rows = []
        for j in range(k):
            e = lo + (hi - lo) * j / (k - 1)
            b = 0.0 if 0 < j < k - 1 else -0.0032
            rows.append([c + ((p * math.cos(t) + q * math.sin(t)) * math.cos(e) + r_ * math.sin(e)) * (w + b) for t in np.linspace(0, TAU, m, endpoint=False)])
        grid(bm, uvl, rows, "thread", lambda j, i: (abs((i * 4 / m) % 2 - 1), (0.05 + 0.9 * j / (k - 1)) * abs(hi - lo) / 2.6), close=True)
    ball(u, v, n, -1.45, 1.45, 14, 7, rad)
    for ax, w in ((Vector((0.75, 0.62, 0.25)), 0.0490), (Vector((-0.60, 0.70, 0.40)), 0.0506), (Vector((0.10, 0.80, -0.60)), 0.0520)):
        r_ = (u * ax.x + v * ax.y + n * ax.z).normalized()
        p = r_.cross(Vector((0.3, 0.2, 0.9))).normalized()
        ball(p, r_.cross(p), r_, -0.27, 0.27, 16, 4, w)
    knot = c + v * (rad + 0.004)
    for s in (-1, 1):                                                                          # the loop, over the belt and round behind it
        tube(bm, uvl, [knot, knot + v * 0.014 + u * (0.006 * s) + (top - knot) * 0.10, (knot + top) / 2 + u * (0.009 * s) + n * 0.002, top + u * (0.006 * s), top + Vector((0, 0, 0.010)) + u * (0.004 * s) - n * 0.006],
             0.0026, 4, "thread", rep=4)
    tube(bm, uvl, [knot + v * z for z in (-0.006, -0.002, 0.005, 0.009)], lambda t: (0.003, 0.0075, 0.0075, 0.003)[int(round(t * 3))], 6, "thread", rep=4)
    tube(bm, uvl, [knot, knot + u * 0.012 + n * 0.006 - v * 0.008, c + u * 0.030 + n * 0.040 - v * 0.004, c + u * 0.034 + n * 0.034 - v * 0.055, c + u * 0.027 + n * 0.030 - v * 0.088], 0.0021, 4, "thread", rep=4)       # its loose end
    o = mesh_object("Corin_Thread", bm)
    bmesh_fix(o)
    C.set_weights(o, lambda i, p: {"pelvis": 0.5, "thigh_r": 0.5})
    return bind(o, arm)


# ------------------------------------------------------------------ all of it
def covered(arm):
    """the tunic that lies well under the cloak goes: nobody can see it, and in a run it came out through the cloak at his left shoulder"""
    k = D("Corin_Cloak")
    tree = BVHTree.FromPolygons(Q.verts(k).tolist(), [p.vertices[:] for p in k.data.polygons])
    bm = bmesh.new()
    bm.from_mesh(k.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    rim = [v.co.copy() for v in bm.verts if v.is_boundary]                                    # never near the cloak's own edge, where he can be seen into
    bm.free()
    names = Q.bones(arm)
    arm.animation_data_create()
    fr = []
    for c, m in Q.CLIPS:
        a = bpy.data.actions[c]
        arm.animation_data.action = a
        arm.animation_data.action_slot = a.slots[0]
        for t in np.linspace(*a.frame_range, max(m, 12)):
            bpy.context.scene.frame_set(int(t))
            M = Q.matrices(arm, names)
            fr.append((M, BVHTree.FromPolygons(Q.skin(Q.verts(k), Q.weights(k, names), M).tolist(), [p.vertices[:] for p in k.data.polygons])))
    Q.rest(arm)
    for n, low, side in (("Corin_Waistcoat", 1.10, 0.055), ("Corin_Sleeves", 1.10, 0.075)):
        bm = bmesh.new()
        bm.from_mesh(D(n).data)
        gone, out = [], set()
        V, W, T = Q.verts(D(n)), Q.weights(D(n), names), [p.vertices[:] for p in D(n).data.polygons]
        for M, cloak in fr:                                                                  # and whatever comes out through it in any movement
            X = Q.skin(V, W, M)
            for i, q in enumerate(T):
                if i not in out:
                    x = [Vector(X[v]) for v in q]
                    u = (x[1] - x[0]).cross(x[2] - x[0])
                    if u.length > 1e-9 and cloak.ray_cast(sum(x, Vector()) / len(x), -u.normalized(), 0.030)[0] is not None:
                        out.add(i)
        for f in bm.faces:
            c, u = f.calc_center_median(), f.normal
            if c.z < low or u.length < 0.5:
                continue
            q, m, _, far = tree.find_nearest(c)
            hit = tree.ray_cast(c - u * 0.012, u, 0.10)[0] is not None
            if hit and far < 0.11 and min((q - e).length for e in rim) > side or f.index in out and c.z > 1.30 and far < 0.12 and min((q - e).length for e in rim) > 0.012:
                gone.append(f)
        print("UNDER THE CLOAK", n, len(gone), "of", len(bm.faces))
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bm.to_mesh(D(n).data)
        bm.free()


def hook(arm):
    head, eyes, brows = (D(n) for n in ("SuperHero_Male", "Eyes", "Eyebrows"))
    face = C.save_image("villager_face", STATE["face"], os.path.join(O.TMP, "villager_face.jpg"), "JPEG")
    lk = C.save_image("villager_locks", H.paint_locks(), os.path.join(O.TMP, "villager_locks.jpg"), "JPEG")
    if "MI_Superhero_Male" in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials["MI_Superhero_Male"])
    lm = C.make_material("Corin_Locks", lk, 0.72)
    for o, m in ((head, C.make_material("MI_Superhero_Male", face, 0.78)), (eyes, C.make_material("Corin_Eyes", face, 0.35)), (brows, lm)):
        o.data.materials.clear()
        o.data.materials.append(m)
    R.decimate_free(brows, 600)
    R.decimate_free(eyes, 300)
    refs = []
    for n in ("Corin_Waistcoat", "Corin_Sleeves", "Corin_Breeches"):
        c = D(n).copy()
        c.data = D(n).data.copy()
        bpy.context.scene.collection.objects.link(c)
        refs.append(c)
    bpy.ops.object.select_all(action="DESELECT")
    for c in refs:
        c.select_set(True)
    bpy.context.view_layer.objects.active = refs[0]
    bpy.ops.object.join()
    ref = bpy.context.view_layer.objects.active
    ref.name = "ref_body6"
    drop("Corin_Hair", "Corin_Neckerchief", "Corin_Satchel", "Corin_Belt", "Corin_Boots", "staff")
    O.measure()
    under(arm)
    edge()
    O.shirt(arm, ref)
    O.bare(arm, ref, O.sleeves(arm, ref))
    print("SKIN", np.round(STATE["skin"], 3))
    neckband(arm, ref)
    skirt(arm)
    O.belt(arm, ref)
    sandals(arm)
    cloak(arm)
    sword(arm)
    thread(arm)

    def w(i, p):
        t = min(1.0, max(0.0, (1.62 - p.z) / 0.08)) * (p.y > 0.0)
        return {"Head": 1 - 0.30 * t, "neck_01": 0.30 * t}
    O.strands(arm, H.hair(head), "Corin_LocksTop", w)
    bpy.data.objects.remove(ref, do_unlink=True)
    R.apply_ao(arm)
    O.bare_ao(arm)
    h = D("SuperHero_Male")                                                                  # his throat goes up inside the head's own neck, never out through it
    tree = BVHTree.FromPolygons(Q.verts(h).tolist(), [p.vertices[:] for p in h.data.polygons])
    for v in D("Corin_Chest").data.vertices:
        p = v.co - Vector((0, 0.028, v.co.z))
        if v.co.z > 1.485 and p.length > 0.01:
            d = p.normalized()
            q = [tree.ray_cast(Vector((0, 0.028, v.co.z + e)) + d * 0.18, -d, 0.17) for e in (-0.006, 0.0, 0.006)]
            q = [0.18 - x[3] for x in q if x[0] is not None]
            if q and p.length > min(q) - 0.0025:
                k = min(q) - 0.0025
                v.co.x, v.co.y = d.x * k, 0.028 + d.y * k
    k = D("Corin_Chest")                                                                      # and the open edge of the head's neck lies down on his chest, so there is no step between them
    tree = BVHTree.FromPolygons(Q.verts(k).tolist(), [p.vertices[:] for p in k.data.polygons])
    bm = bmesh.new()
    bm.from_mesh(h.data)
    ends = {}
    for v in bm.verts:
        if v.co.z < 1.56 and v.is_boundary:
            q, m, _, far = tree.find_nearest(v.co)
            if q is not None and far < 0.03:
                ends[v.index] = q + (0.0006 if m.dot(Vector((v.co.x, v.co.y - 0.028, 0))) > 0 else -0.0006) * m - v.co
    bm.verts.ensure_lookup_table()
    near = {}
    for i, d in ends.items():
        for e in bm.verts[i].link_edges:
            o = e.other_vert(bm.verts[i])
            if o.index not in ends:
                near.setdefault(o.index, []).append(d)
    for i, d in ends.items():
        bm.verts[i].co += d
    for i, d in near.items():
        bm.verts[i].co += sum(d, Vector()) / len(d) * 0.45
    bm.edges.ensure_lookup_table()
    more = bmesh.ops.extrude_edge_only(bm, edges=[e for e in bm.edges if e.is_boundary and all(v.co.z < 1.545 or v.co.z < 1.575 and abs(math.atan2(v.co.x, 0.028 - v.co.y)) > 1.07 for v in e.verts)])["geom"]
    for v in more:                                                                            # and goes on down out of sight under the tunic and behind his chest
        if isinstance(v, bmesh.types.BMVert):
            d = Vector((v.co.x, v.co.y - 0.028, 0)).normalized()
            v.co -= d * 0.004 + Vector((0, 0, 0.035))
    print("NECK SEAM", len(ends), "most %.1f mm" % (1000 * max([d.length for d in ends.values()] + [0])))
    bm.to_mesh(h.data)
    bm.free()
    for n, gone in (("Corin_Chest", lambda c: c.z < 1.462 or (abs(math.atan2(c.x, 0.028 - c.y)) > 1.95)),):      # the skin nobody sees under the tunic
        bm = bmesh.new()
        bm.from_mesh(D(n).data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if gone(f.calc_center_median())], context="FACES")
        bm.to_mesh(D(n).data)
        bm.free()
    covered(arm)
    for n in ("Corin_Neck", "Corin_Waistcoat", "Corin_Cloak"):
        print(n, end=" ")
        R.chin_check(arm, D(n))
    total = bad = 0
    for o in bpy.data.objects:
        if o.type == "MESH":
            t = R.tri_count(o)
            total += t
            print("TRIS", o.name, t)
            if o.vertex_groups:
                bad += sum(not any(g.weight > 0 for g in v.groups) for v in o.data.vertices)
    print("FIGURE_TRIANGLES", total, "UNWEIGHTED_VERTICES", bad)


O.hook = hook


def main():
    O.main()


main()
