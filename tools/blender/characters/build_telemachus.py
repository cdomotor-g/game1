"""Telemachus (CHR-15), built on the ranger-man body from docs/art/sheets/character-telemachus.md. STAGED ONLY until approved.

    ~/bv/bin/python tools/blender/bpy_run.py tools/blender/characters/build_telemachus.py -- [--out PATH]

Output: tools/blender/characters/staged/telemachus.glb. The scene, the shirt, the rolled sleeves, the bare skin, the strap, the belt, the sword and the export are his father's build
(build_odysseus.py, "O" here); the pictures are telemachus_paint.py's, the head and hair telemachus_head.py's, the scarf-cloak telemachus_cloth.py's, and the rest is here:
trousers gathered over shin wraps, laced boots, the shirt's tail, the scarf's turns round the neck, and the pack on its two straps.
"""
import math
import os
import sys
import types

import bmesh
import bpy
import numpy as np
from mathutils import Vector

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


O = borrow("build_odysseus.py", [
    ("import odysseus_head as H ", "import telemachus_head as H ", 1),
    ("import odysseus_paint as P ", "import telemachus_paint as P ", 1),
    ("P.paint_coat()", "P.paint_cloak()", 1),
    ('"staged", "odysseus.glb"', '"staged", "telemachus.glb"', 1),
    ('"."), "odysseus")', '"."), "telemachus")', 1),
    ("odysseus_skin", "telemachus_skin", 4),
    ("ODYSSEUS_OUT", "TELEMACHUS_OUT", 1), ('"Odysseus_"', '"Telemachus_"', 1), ('"odysseus_"', '"telemachus_"', 2),
    ('on_atlas = ["Corin_Waistcoat", "Corin_Sleeves", "Corin_Breeches", "Corin_Hood"]', 'on_atlas = ["Corin_Waistcoat", "Corin_Sleeves", "Corin_Breeches", "Corin_Boots", "Corin_Shins", "Corin_Tail", "Corin_Cowl", "Corin_Pack", "Corin_Armhole"]', 1),
    ("aN = math.radians(46)", "aN = math.radians(20)", 1),                                  # his collar closes to a hand's breadth at the throat
    ("r = r - 0.014 * ", "r = r - 0.0 * ", 1),                                              # no coat to tuck the shirt under
    # he wears boots: no bare shins or feet
    ("    lg = OB.legs(arm, C, R.decimate_free)\n    bm = bmesh.new()\n    bm.from_mesh(lg.data)\n    bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(v.co.z for v in f.verts) > 0.482], context=\"FACES\")"
     "       # nothing of the leg where the trousers are\n    bm.to_mesh(lg.data)\n    bm.free()\n", "", 1),
    ("[ch, lg, hands]", "[ch, hands]", 2), ("(ch, lg, hands)", "(ch, hands)", 1), ("    bind(lg, arm)\n", "", 1),
    ('on = ["Corin_Chest", "Corin_Shins", "Corin_Hands"]', 'on = ["Corin_Chest", "Corin_Hands"]', 1),
])
import telemachus_cloth as Q  # noqa: E402
import telemachus_head as H  # noqa: E402
import telemachus_paint as P  # noqa: E402
C, R, STATE, OB = O.C, O.R, O.STATE, O.OB
grid, tube, band, buckle, fresh, polar, bind, drop, points, mesh_object, bmesh_fix, smooth01 = (
    O.grid, O.tube, O.band, O.buckle, O.fresh, O.polar, O.bind, O.drop, O.points, O.mesh_object, O.bmesh_fix, O.smooth01)
TAU, ZBELT = O.TAU, O.ZBELT
D = lambda n: bpy.data.objects[n]
O.V_FOOT = 1.385
O.half_open = lambda z: max(0.0, z - O.V_FOOT) * 0.42
O.coat_edge = lambda z: 10.0                                                                 # belt_r(): no coat under the belt
_skin = OB.skin_colour


def skin_colour(p, n, base):
    """a youth's: no hair on his chest or arms"""
    q = p.copy()
    n = np.where((np.abs(p[..., :1]) > 0.40) & (p[..., 2:3] > 0.8), np.stack([n[..., 0], n[..., 1], np.minimum(n[..., 2], -0.31)], -1), n)
    col = _skin(np.where((np.abs(p[..., :1]) < 0.40) & (p[..., 2:3] > 0.8), np.stack([p[..., 0], p[..., 1], np.maximum(p[..., 2], 1.43)], -1), q), n, base)
    return col


OB.skin_colour = skin_colour


# ------------------------------------------------------------------ the legs
def trousers(arm, ref):
    """Loose, and gathered below the knee over the wraps."""
    o = D("Corin_Breeches")
    M, Mi = o.matrix_world, o.matrix_world.inverted()
    for v in o.data.vertices:
        p = M @ v.co
        if p.z < 0.64:                                                                       # longer: to a hand below the knee
            p.z = 0.64 - (0.64 - p.z) * (0.64 - 0.362) / (0.64 - 0.423)
        k = smooth01((0.92 - p.z) / 0.20)
        cx, cy = OB.centre(p.z)
        cx = math.copysign(cx, p.x)
        d = Vector((p.x - cx, p.y - cy, 0))
        if d.length < 1e-4 or k <= 0:
            continue
        a = math.atan2(d.y, d.x)
        crumple = 0.35 * math.sin(a * 5 + 9 * p.z) + (0.25 + 0.75 * smooth01((0.62 - p.z) / 0.12)) * math.sin(62 * p.z + 1.5 * math.sin(a * 2) + 0.8 * a)
        r = d.length + 0.010 * k * (1 + 0.8 * crumple) + 0.012 * smooth01((0.54 - p.z) / 0.08) * smooth01((p.z - 0.385) / 0.03)       # it blouses over the tie
        tie = smooth01((0.402 - p.z) / 0.030)
        r = r * (1 - tie) + min(r, 0.058 + 0.002 * math.sin(9 * a)) * tie
        q = Vector((cx, cy, p.z)) + d.normalized() * r
        v.co = Mi @ q
    R.decimate_free(o, 1450)

    def fn(f):
        front = f.normal.y < 0
        return ("breeches" if front else "wrap"), [(0.5 + l.vert.co.x * 2.35, max(0.01, (l.vert.co.z - 0.423) / 0.628 * 0.9 + 0.05)) for l in f.loops]
    C.set_uvs(o, fn)
    print("TROUSERS", R.tri_count(o))


BOOT = 0.262                                                                                 # the boot's top


def leg_r(z, a, sg):
    """the leg's own section: OB.LEG, by height and angle (0 front, + his left)"""
    t = np.array(OB.LEG)
    hw, fr, bk = (float(np.interp(z, t[:, 0], t[:, k])) for k in (1, 2, 3))
    c, s = math.cos(a), math.sin(a)
    return 1 / math.sqrt((s / hw) ** 2 + (c / (fr if c > 0 else bk)) ** 2)


def ring(z, off, sg, n, wob=0.0):
    cx, cy = OB.centre(z)
    out = []
    for a in np.linspace(0, TAU, n, endpoint=False):
        r = leg_r(z, a, sg) + off + wob * (math.sin(3 * a + 70 * z + sg) + 0.6 * math.sin(5 * a - 40 * z))
        out.append(Vector((sg * cx + r * math.sin(a), cy - r * math.cos(a), z)))
    return out


def shins(arm):
    """Cloth wound round the shin, one turn lapping the next."""
    bm, uvl = fresh()
    n = 18
    for sg in (-1, 1):
        prof = []
        zs = np.linspace(BOOT - 0.020, 0.412, 5)
        for k in range(4):
            z0, z1 = zs[k], zs[k + 1]
            prof += [(z0, 0.0135), (z0 + 0.35 * (z1 - z0), 0.0150), (z1 - 0.004, 0.0085)]
        rows = []
        for z, off in prof:
            q = ring(z, off, sg, n, 0.0010)
            for i, p in enumerate(q):
                p.z += 0.007 * math.sin(TAU * i / n + sg)
            rows.append(q)
        zz = [r[0].z for r in rows]
        grid(bm, uvl, rows, "shin", lambda j, i: (0.03 + 0.94 * (1 - abs(1 - 2 * i / n)), 0.02 + 0.96 * j / (len(rows) - 1)), close=True)
    o = mesh_object("Corin_Shins", bm)
    bmesh_fix(o)
    C.set_weights(o, lambda i, p: OB.leg_w(p, "l" if p.x > 0 else "r"))
    return bind(o, arm)


def boots(arm):
    """The ranger's own boot to the ankle, and over it a laced shaft."""
    o = D("Corin_Boots")
    R.drop_small_islands(o, 60)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    M = o.matrix_world
    todo, kill = set(bm.faces), []                                                           # the straps and flaps round the ankle: the laced shaft is there now
    while todo:
        st, comp = [todo.pop()], []
        while st:
            c = st.pop()
            comp.append(c)
            for e in c.edges:
                for g in e.link_faces:
                    if g in todo:
                        todo.discard(g)
                        st.append(g)
        zz = [(M @ v.co).z for f in comp for v in f.verts]
        print("BOOT island", len(comp), round(min(zz), 3), round(max(zz), 3))
        if min(zz) > 0.055 or (min(zz) > 0.030 and max(zz) > 0.10):
            kill += comp
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if min((M @ v.co).z for v in f.verts) > (0.082 if f.calc_center_median().y > 0.05 else 0.135)], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    R.decimate_free(o, 1100)

    def fn(f):
        s = 1 if f.calc_center_median().x > 0 else -1
        out = []
        for l in f.loops:
            p = l.vert.co
            a = math.atan2(p.x - s * 0.095, -(p.y - 0.03))
            out.append((0.03 + 0.94 * abs(a) / math.pi if abs(p.y - 0.02) > 0.0 else 0.5, 0.03 + p.z / 0.30 * 0.94 if p.z > 0.014 else 0.05))
        return "boots", out
    C.set_uvs(o, fn)
    bm, uvl = fresh()
    n = 22
    for sg in (-1, 1):
        rows = []
        for z, off, w in ((0.080, 0.016, 0), (0.100, 0.0200, 0.0012), (0.118, 0.0190, 0.0022), (0.132, 0.0215, 0.0024), (0.148, 0.0195, 0.0022), (0.164, 0.0215, 0.0020), (0.184, 0.0195, 0.0016), (0.206, 0.0195, 0.0012), (0.230, 0.0190, 0.0008),
                          (BOOT - 0.008, 0.0200, 0.0004), (BOOT, 0.0190, 0.0), (BOOT - 0.002, 0.0135, 0.0), (BOOT - 0.020, 0.0105, 0.0)):
            rows.append(ring(z, off, sg, n, w))
        grid(bm, uvl, rows, "boots", lambda j, i: (0.03 + 0.94 * (1 - abs(1 - 2 * i / n)), 0.03 + 0.94 * min(1, rows[j][0].z / 0.30)), close=True)
        # the laces: over and over up the front, and a bow at the outer top
        at = lambda a, z, off: Vector((sg * OB.centre(z)[0] + (leg_r(z, a, sg) + off) * math.sin(a), OB.centre(z)[1] - (leg_r(z, a, sg) + off) * math.cos(a), z))
        L, e = 6, 0.27
        zs = np.linspace(0.112, BOOT - 0.016, L + 1)
        for k in range(L):
            for s in (-1, 1):
                tube(bm, uvl, [at(s * e * (1 - 2 * t), zs[k] + (zs[k + 1] - zs[k]) * t, 0.0235 + (0.002 if s > 0 else 0)) for t in (0, 1)], 0.0026, 3, "strap", rep=2, cap=False)
        a1 = sg * 1.05
        k0 = at(a1, BOOT - 0.014, 0.024)
        tube(bm, uvl, [at(sg * (e + (1.05 - e) * t), BOOT - 0.016 + 0.002 * math.sin(6 * t), 0.0225) for t in np.linspace(0, 1, 5)], 0.0026, 4, "strap", rep=2, cap=False)
        u = Vector((math.cos(a1), math.sin(a1), 0))
        w = Vector((math.sin(a1), -math.cos(a1), 0))
        for s in (-1, 1):
            tube(bm, uvl, [k0 + u * (s * 0.017 * math.sin(math.pi * t)) * (1 + 0.6 * math.sin(math.pi * t)) + w * 0.006 * math.sin(math.pi * t) + Vector((0, 0, 0.012 * math.sin(TAU * t) - 0.006 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 7)],
                 0.0024, 3, "strap", rep=2)
            tube(bm, uvl, [k0 + u * (s * 0.010 * t) + w * (0.004 + 0.003 * t) + Vector((0, 0, -(0.050 + 0.012 * s) * t)) for t in np.linspace(0, 1, 3)], 0.0024, 3, "strap", rep=2)
    k = mesh_object("Corin_Shafts", bm)
    bmesh_fix(k)
    C.set_weights(k, lambda i, p: OB.leg_w(p, "l" if p.x > 0 else "r"))
    bind(k, arm)
    print("BOOTS", R.tri_count(o))


# ------------------------------------------------------------------ the seam where his left sleeve joins the shirt
def armhole(arm, ref):
    """A flat felled seam round the shoulder, laid over the ragged line where the two pieces cross. The right one is under the cloak."""
    under = R.surface_bvh(["Corin_Waistcoat", "Corin_Sleeves"])
    pts = points(["Corin_Sleeves"])
    q = pts[(pts[:, 0] > 0.17) & (pts[:, 0] < 0.21)][:, 1:]
    c = (q.max(0) + q.min(0)) / 2
    n = 26
    rows = []
    for x, off in SEAM:
        r = []
        for a in np.linspace(0, TAU, n, endpoint=False):
            d = Vector((0, math.cos(a), math.sin(a)))
            h = under.ray_cast(Vector((x, c[0], c[1])) + d * 0.125, -d, 0.12)
            r.append(0.125 - h[3] if h[0] is not None else np.nan)
        r = np.array(r)
        ok = ~np.isnan(r)
        i = np.arange(n)
        r = np.interp(i, i[ok], r[ok], period=n)
        r = np.maximum(r, (np.roll(r, 1) + np.roll(r, -1)) / 2)
        r = (r * 2 + np.roll(r, 1) + np.roll(r, -1)) / 4
        rows.append([Vector((x, c[0] + (s + off) * math.cos(a), c[1] + (s + off) * math.sin(a))) for a, s in zip(np.linspace(0, TAU, n, endpoint=False), r)])
    bm, uvl = fresh()
    grid(bm, uvl, rows, "linen", lambda j, i: (0.05 + 0.40 * (1 - abs(1 - i / n * 2)), 0.40 + 0.012 * j), close=True)
    k = mesh_object("Corin_Armhole", bm)
    bmesh_fix(k)
    if sum(p.normal.y * (p.center.y - c[0]) + p.normal.z * (p.center.z - c[1]) for p in k.data.polygons) < 0:
        k.data.flip_normals()
    C.transfer_weights(k, ref, 4)
    bind(k, arm)


SEAM = ((0.146, -0.006), (0.150, 0.0035), (0.166, 0.0050), (0.182, 0.0050), (0.196, 0.0035), (0.200, -0.006))


# ------------------------------------------------------------------ the shirt's tail
def tail_r(z, a):
    zs, tab = STATE["skirt"]
    t = (1.045 - z) / (1.045 - 0.90)
    w = 0.5 + 0.5 * math.sin(15 * a + 1.4 * math.sin(3 * a))
    return float(O.table_at(zs, tab, z, a)) - 0.006 - 0.018 * max(0.0, -math.cos(a)) + (0.002 + 0.011 * max(0, t)) * w


def tail(arm):
    n = 46
    rows = []
    for t in (0, 0.10, 0.22, 0.38, 0.55, 0.72, 0.87, 1.0, 1.0):
        row = []
        for i in range(n + 1):
            gap = 0.015 + 0.11 * smooth01((t - 0.35) / 0.65)                                    # a slit at the front
            a = gap + (TAU - 2 * gap) * i / n
            hem = 0.842 - 0.020 * math.cos(2 * a) + 0.010 * math.sin(5 * a + 1) + 0.006 * math.sin(11 * a)
            z = 1.082 + (hem - 1.082) * t
            r = tail_r(max(z, 0.905), a) + 0.10 * max(0, 0.905 - z) if z < 1.045 else float(O.shirt_r(z, a)) * 0.5 + 0.5 * tail_r(1.045, a)
            row.append(polar(r, a, z))
        rows.append(row)
    rows[-1] = [p + Vector((O.CEN[0] - p.x, O.CEN[1] - p.y, 0)).normalized() * 0.005 + Vector((0, 0, 0.010)) for p in rows[-2]]
    bm, uvl = fresh()
    grid(bm, uvl, rows, "linen", lambda j, i: (0.01 + 0.48 * (1 - abs(1 - 2 * i / n)), 0.545 - 0.205 * min(j, 7) / 7), flip=False)
    o = mesh_object("Corin_Tail", bm)
    bmesh_fix(o)
    if sum(p.normal.x * p.center.x + p.normal.y * (p.center.y - 0.035) for p in o.data.polygons) < 0:
        o.data.flip_normals()
    names = Q.bones(arm)
    Q.put_weights(o, Q.skirt_w(Q.verts(o), names), names)
    bind(o, arm)
    s = Q.Cape.of(o, arm, lambda p: p[:, 2] > 1.03)
    s.clear(arm, ["Corin_Breeches"], rounds=4, gap=0.005).back_to(o)
    return o


# ------------------------------------------------------------------ the scarf-cloak
def cape_uv(part, across, down):
    if part == "cap":
        return (0.004 + 0.992 * across, 0.996 - (0.996 - P.CAPE_V - 0.003) * down)
    return ((0.004 if part == "front" else 0.504) + 0.492 * across, (P.CAPE_V - 0.006) * (1 - down) + 0.002)


def cape(arm):
    drop("Corin_Cloak", "Corin_Hood")
    trunk = ["Corin_Waistcoat", "Corin_Chest", "Corin_Breeches", "Corin_Tail", "Corin_Belt", "Corin_Strap"]
    k = Q.Cape(arm, trunk + ["Corin_Sleeves"], trunk, cape_uv)
    k.clear(arm, ["Corin_Waistcoat", "Corin_Breeches", "Corin_Tail", "Corin_Belt", "Corin_Strap", "Corin_Sleeves"])
    k.press(["Corin_Waistcoat", "Corin_Tail", "Corin_Belt", "Corin_Strap"])
    return bind(k.mesh("Corin_Cloak", "Corin_Cloak"), arm)


def cowl(arm, ref):
    """The scarf's turns round his neck: three soft folds winding down it, hanging in a loop before the throat."""
    neck = R.surface_bvh(["SuperHero_Male"])
    under = R.surface_bvh(["Corin_Waistcoat", "Corin_Cloak", "Corin_Strap", "Corin_PackStraps", "Corin_Chest"])
    cy, NT, M = 0.024, 44, 19
    rows = []
    for q in range(M):
        t = q / (M - 1)
        row = []
        for i in range(NT):
            th = TAU * i / NT
            f = float(smooth01(1.35 * max(0.0, math.cos(th))))                                # a wide loop, not a point
            h = neck.ray_cast(Vector((0.30 * math.sin(th), cy - 0.30 * math.cos(th), 1.560)), Vector((-math.sin(th), math.cos(th), 0)), 0.30)
            r0 = min(0.080, 0.30 - h[3] if h[0] is not None else 0.062)
            top = 1.590 - 0.068 * f
            bot = 1.496 - 0.070 * f + 0.006 * math.sin(3 * th)
            r = r0 + 0.007 + (0.076 + 0.020 * f) * t ** 0.85
            z = top + (bot - top) * t ** (1.25 - 0.50 * f)
            w = math.sin(TAU * 3.0 * t - th + 0.5 * math.sin(2 * th) + 0.6)
            amp = 0.0115 * math.sin(math.pi * min(1, 0.12 + 0.95 * t)) ** 0.6 * (1 + 0.25 * math.sin(3 * th + 1)) * (1 - 0.30 * f)
            w = w if w > 0 else 0.7 * w
            r, z = r + amp * w * 0.75, z + amp * w * 0.70
            x, y = r * math.sin(th), cy - r * math.cos(th)
            if t > 0.12:
                hs = [under.ray_cast(Vector((x + dx, y + dy, 1.72)), Vector((0, 0, -1)), 0.40)[0] for dx, dy in ((0, 0), (0.012, 0), (-0.012, 0), (0, 0.012), (0, -0.012))]
                hs = [h.z for h in hs if h is not None and h.z < z + 0.035 + 0.05 * (1 - f)]          # (his collar stands up inside it)
                if hs:
                    z = max(z, max(hs) + (0.009 + 0.006 * (1 + w)) * (1 - 0.45 * t))
                if f > 0.05:                                                                  # before his chest it is let out, not up
                    d = Vector((math.sin(th), -math.cos(th), 0))
                    for dz in (0, 0.012, -0.012):
                        h = under.ray_cast(Vector((0, cy, z + dz)) + d * 0.34, -d, 0.34 - r + 0.05)
                        if h[0] is not None and h[0].z < 1.52:
                            r = max(r, 0.34 - h[3] + (0.007 + 0.005 * (1 + w)) * min(1, f * 3))
                    x, y = r * math.sin(th), cy - r * math.cos(th)
            row.append(Vector((x, y, z)))
        rows.append(row)
    for _ in range(2):                                                                       # softened
        g = np.array([[p[:] for p in r] for r in rows])
        m = g.copy()
        m[1:-1] = (g[:-2] + g[2:] + np.roll(g, 1, 1)[1:-1] + np.roll(g, -1, 1)[1:-1]) / 4
        g = 0.62 * g + 0.38 * m
        rows = [[Vector(p) for p in r] for r in g]
    for _ in range(2):                                                                       # what lies under it lifts it as a cloth, not as a point
        z = np.array([[p.z for p in r] for r in rows])
        up = np.maximum(np.maximum(np.roll(z, 1, 1), np.roll(z, -1, 1)) - 0.010, z)
        for r, q in zip(rows[3:], up[3:]):
            for p, v in zip(r, q):
                p.z = float(v)
    rows.insert(0, [p + Vector((-0.004 * math.sin(TAU * i / NT), 0.004 * math.cos(TAU * i / NT), -0.026)) for i, p in enumerate(rows[0])])       # turned in at the neck, and under at the edge
    rows.append([p + Vector((-0.012 * math.sin(TAU * i / NT), 0.012 * math.cos(TAU * i / NT), -0.004)) for i, p in enumerate(rows[-1])])
    bm, uvl = fresh()
    n = len(rows)
    grid(bm, uvl, rows, "cowl", lambda j, i: (0.02 + 0.96 * (1 - abs(1 - 2 * i / NT)), 0.98 - 0.96 * j / (n - 1)), close=True)
    o = mesh_object("Corin_Cowl", bm)
    bmesh_fix(o)
    C.transfer_weights(o, ref, 5)
    names = Q.bones(arm)
    W, V = Q.weights(o, names), Q.verts(o)
    a = np.repeat(np.arange(n), NT)[:, None] / (n - 1)
    nk, s3 = np.eye(len(names))[names.index("neck_01")], np.eye(len(names))[names.index("spine_03")]
    k = Q.S((0.62 - a) / 0.55)
    W = W * (1 - k) + (0.62 * nk + 0.38 * s3) * k
    Q.put_weights(o, Q.four(W), names)
    return bind(o, arm)


# ------------------------------------------------------------------ the pack
PACK = [  # height, half width, depth
    (0.888, 0.060, 0.090), (0.893, 0.108, 0.135), (0.908, 0.140, 0.168), (0.935, 0.174, 0.194), (0.975, 0.190, 0.208), (1.020, 0.196, 0.214), (1.070, 0.194, 0.212), (1.125, 0.180, 0.200), (1.180, 0.160, 0.184), (1.235, 0.137, 0.164),
    (1.285, 0.121, 0.146), (1.330, 0.108, 0.130), (1.368, 0.098, 0.116), (1.392, 0.090, 0.104), (1.404, 0.072, 0.086)]


def pack_w(i, p):
    """soft: its mouth goes with his shoulders and its foot with the small of his back"""
    t = float(smooth01((p.z - 0.92) / 0.40))
    return {"spine_03": 0.35 + 0.65 * t, "spine_02": 0.65 * (1 - t)}


def pack(arm):
    """A round-bottomed canvas sack on his back, over the cloak, with a leather flap; rigid, riding his chest."""
    pts = points(["Corin_Waistcoat", "Corin_Tail", "Corin_Breeches", "Corin_Belt"])
    pts = pts[abs(pts[:, 0]) < 0.15]
    yf = np.array([pts[abs(pts[:, 2] - z) < 0.03][:, 1].max() for z, _, _ in PACK]) + 0.012
    for _ in range(3):
        yf[1:-1] = np.maximum(yf[1:-1], (yf[:-2] + yf[2:]) / 2)
    yf = np.maximum(yf, np.interp([p[0] for p in PACK], [0.89, 1.40], [yf[0], yf[-1]]))
    print("PACK front y", yf.round(3))
    n = 34
    rows = []
    for (z, w, d), y in zip(PACK, yf):
        row = []
        for i in range(n):
            a = TAU * i / n - math.pi                                                        # 0 is the middle of its back
            c, s = math.cos(a), math.sin(a)
            g = smooth01((z - 1.10) / 0.22)                                                   # gathered at the mouth
            k = 1 + g * 0.045 * math.sin(17 * a) + 0.018 * math.sin(3 * a + 9 * z) + 0.012 * math.sin(5 * a - 14 * z)
            row.append(Vector((w * k * math.copysign(abs(s) ** 0.82, s), y + d * k * (0.5 + 0.5 * math.copysign(abs(c) ** 0.78, c)), z + (0.006 * math.sin(2 * a + 1) if z < 1.3 else 0))))
        rows.append(row)
    bm, uvl = fresh()
    V = grid(bm, uvl, rows, "pack", lambda j, i: tuple(np.clip(P.pack_uv(TAU * i / n - math.pi, PACK[j][0]), 0.01, 0.99)), close=True)
    for r, zz in ((V[0], 0.886), (V[-1], 1.404)):
        f = bm.faces.new(r)
        for l in f.loops:
            l[uvl].uv = C.tile_uv("pack", 0.5 + l.vert.co.x * 1.5, 0.06 if zz < 1 else 0.95)
    o = mesh_object("Corin_Pack", bm)
    bmesh_fix(o)
    C.set_weights(o, pack_w)
    bind(o, arm)
    bvh = R.surface_bvh(["Corin_Pack"])

    def on(x, z, off):
        h = bvh.ray_cast(Vector((x, 0.80, z)), Vector((0, -1, 0)), 0.8)
        return Vector((x, (h[0].y if h[0] is not None else 0.25) + off, z))
    bm, uvl = fresh()
    top, yt = 1.412, float(yf[-1])
    ybk = on(0, 1.385, 0).y
    rows = []
    m = 12
    line = [("t", yt - 0.004, -0.030), ("t", yt + 0.004, 0.0), ("t", (yt + ybk) / 2, 0.006), ("t", ybk - 0.006, 0.0), ("b", 1.388, 0.015), ("b", 1.355, 0.014), ("b", 1.320, 0.013), ("b", 1.288, 0.013), ("b", 1.268, 0.013), ("b", 1.262, 0.007), ("b", 1.270, -0.004)]
    for j, (mode, q, off) in enumerate(line):
        row = []
        for i in range(m + 1):
            u = 2 * i / m - 1
            hw = 0.080 + 0.030 * smooth01(j / 7)
            x = hw * u
            edge = 0.004 * (abs(u) ** 6)
            if mode == "t":
                row.append(Vector((x, q, top + off - 0.020 * abs(u) ** 3 - edge)))
            else:
                z = q + 0.026 * abs(u) ** 3.0 * smooth01((j - 5) / 3)                          # its corners cut round
                row.append(on(x, z, off - edge))
        rows.append(row)
    grid(bm, uvl, rows, "flap", lambda j, i: (0.03 + 0.94 * i / m, 0.98 - 0.95 * min(j, 9) / 9))
    f2 = mesh_object("Corin_Flap", bm)
    bmesh_fix(f2)
    if sum(p.normal.y * p.area for p in f2.data.polygons) < 0:
        f2.data.flip_normals()
    C.set_weights(f2, pack_w)
    bind(f2, arm)
    bvh = R.surface_bvh(["Corin_Pack", "Corin_Flap"])
    bm, uvl = fresh()
    zs = np.array([1.362, 1.330, 1.300, 1.275, 1.250, 1.225, 1.200, 1.175, 1.152])
    mid = [on(0.0, z, 0.003) for z in zs]
    for i in range(1, len(mid) - 1):
        mid[i].y = max(mid[i].y, (mid[i - 1].y + mid[i + 1].y) / 2)
    out = [Vector((0, 1, 0.25)).normalized()] * len(mid)
    band(bm, uvl, mid, out, [Vector((1, 0, 0))] * len(mid), 0.0165, 0.0055, "strap", 1, close=False)
    buckle(bm, uvl, on(0, 1.238, 0.011), Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)), 0.021, 0.024, 0.0036)
    b = mesh_object("Corin_FlapStrap", bm)
    bmesh_fix(b)
    C.set_weights(b, pack_w)
    bind(b, arm)
    return yf


def pack_straps(arm, ref, yf):
    """From the pack's mouth over each shoulder, down the chest, under the arm and back to its foot."""
    zf, NS = [p[0] for p in PACK], 32
    names = Q.bones(arm)
    GP, GW = Q.verts(ref), Q.weights(ref, names)
    clo = D("Corin_Cloak")
    CP, CW = Q.verts(clo), Q.weights(clo, names)
    bm, uvl = fresh()
    WW = []
    for sg in (-1, 1):
        bvh = R.surface_bvh(["Corin_Waistcoat", "Corin_Strap", "Corin_Belt"] + (["Corin_Cloak"] if sg < 0 else []))

        def top(x, y):
            h = bvh.ray_cast(Vector((sg * x, y, 1.75)), Vector((0, 0, -1)), 0.5)
            return Vector((sg * x, y, h[0].z if h[0] is not None else 1.50))

        def side(deg, z):
            a = math.radians(deg) * sg
            d = Vector((math.sin(a), -math.cos(a), 0))
            c = Vector((0, 0.035, z))
            h = bvh.ray_cast(c + d * 0.24, -d, 0.24)
            return c + d * (0.24 - h[3] if h[0] is not None else 0.14)
        y1, y0 = float(np.interp(1.385, zf, yf)), float(np.interp(0.985, zf, yf))
        pts = [Vector((sg * 0.050, y1 + 0.045, 1.398)), Vector((sg * 0.062, y1 + 0.010, 1.425))]
        n0 = len(pts)
        pts += [top(0.082, 0.105), top(0.096, 0.070), top(0.106, 0.035), top(0.113, 0.0), top(0.117, -0.030)]
        pts += [side(q, z) for q, z in ((45, 1.430), (44, 1.390), (45, 1.345), (46, 1.300), (47, 1.255), (49, 1.210), (53, 1.170), (60, 1.135), (72, 1.105), (88, 1.080), (106, 1.058), (124, 1.038))]
        n1 = len(pts)
        pts += [Vector((sg * 0.150, y0 + 0.012, 1.010)), Vector((sg * 0.160, y0 + 0.055, 0.985))]
        path, _ = O.VR.catmull(pts, NS)
        share = np.linspace(0, 1, NS + 1)
        nrm = []
        cen = Vector((sg * 0.06, 0.035, 1.27))
        for i, p in enumerate(path):
            t = (path[min(i + 1, NS)] - path[max(i - 1, 0)]).normalized()
            o_ = Vector((p.x - sg * 0.055, p.y - 0.035, max(0, p.z - 1.38) * 2.2))
            nrm.append((o_ - t * o_.dot(t)).normalized())
        for _ in range(3):
            nrm = [(nrm[max(i - 1, 0)] + 2 * nrm[i] + nrm[min(i + 1, NS)]).normalized() for i in range(NS + 1)]
        mid = []
        for i, (p, o_) in enumerate(zip(path, nrm)):                                                        # never into what it lies on
            h = bvh.ray_cast(p + o_ * 0.08, -o_, 0.10)
            q = p + o_ * (0.08 - h[3]) if h[0] is not None and h[3] < 0.08 else p
            q = p + (q - p) * float(smooth01(min(i / 5, (NS - i) / 4)))                       # its two ends are in the pack
            mid.append(q + o_ * (0.008 if sg < 0 else 0.004))
        for _ in range(3):
            mid = [mid[0]] + [(mid[i - 1] + 2 * mid[i] + mid[i + 1]) / 4 for i in range(1, NS)] + [mid[-1]]
        side_ = [((path[min(i + 1, NS)] - path[max(i - 1, 0)]).normalized().cross(o_)).normalized() for i, o_ in enumerate(nrm)]
        b0 = len(bm.verts)
        band(bm, uvl, mid, nrm, side_, 0.0195, 0.0060, "strap", 2, close=False)
        i = min(range(6, 24), key=lambda k: abs(mid[k].z - 1.335) + (9 if mid[k].y > 0 else 0))
        cnt = len(bm.verts) - b0
        buckle(bm, uvl, mid[i] + nrm[i] * 0.008, (mid[i + 1] - mid[i - 1]).normalized(), side_[i], nrm[i], 0.019, 0.025, 0.0036)
        m = np.array([p[:] for p in mid])
        w = Q.nearest(m, GP, GW, 14)
        if sg < 0:                                                                            # it lies on the cloak there, so it goes with it
            w = Q.nearest(m, CP, CW, 8)
        for _ in range(4):
            w[1:-1] = (w[:-2] + 2 * w[1:-1] + w[2:]) / 4
        s3 = np.eye(len(names))[names.index("spine_03")]
        k = np.maximum(Q.S((0.14 - share) / 0.10), Q.S((share - 0.80) / 0.16))[:, None]
        w = Q.four(w * (1 - k) + s3 * k)
        for v in list(bm.verts)[b0:]:
            WW.append(w[int(np.argmin(((m - np.array(v.co[:])) ** 2).sum(1)))])
    o = mesh_object("Corin_PackStraps", bm)
    bmesh_fix(o)
    Q.put_weights(o, np.array(WW), names)
    return bind(o, arm)


def sword(arm):
    """His father's, on the other hip."""
    o = O.sword(arm)
    for v in o.data.vertices:
        v.co.x *= -1
    o.data.flip_normals()
    o.vertex_groups["thigh_r"].name = "thigh_l"
    return o


# ------------------------------------------------------------------ all of it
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
    drop("Corin_Hair", "Corin_Neckerchief", "Corin_Satchel", "Corin_Belt", "staff")
    O.measure()
    trousers(arm, ref)
    shins(arm)
    boots(arm)
    O.shirt(arm, ref)
    O.bare(arm, ref, O.sleeves(arm, ref))
    armhole(arm, ref)
    tail(arm)
    O.strap(arm, ref)
    O.belt(arm, ref)
    cape(arm)
    bm = bmesh.new()                                                                          # the strap, where the cloak lies on it, is never seen
    bm.from_mesh(D("Corin_Strap").data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > 1.33 and f.calc_center_median().x < -0.035], context="FACES")
    bm.to_mesh(D("Corin_Strap").data)
    bm.free()
    yf = pack(arm)
    pack_straps(arm, ref, yf)
    cowl(arm, ref)
    over = R.surface_bvh(["Corin_Cowl"])                                                      # and the straps' tops, under the scarf's turns
    for n in ("Corin_PackStraps", "Corin_Strap", "Corin_Chest"):
        bm = bmesh.new()
        bm.from_mesh(D(n).data)
        e = 0.012 if n == "Corin_Chest" else 0.006
        gone = [f for f in bm.faces if (n != "Corin_Chest" or abs(f.calc_center_median().x) > 0.06 or f.calc_center_median().y > 0) and all(over.ray_cast(f.calc_center_median() + Vector((dx, dy, -0.015)), Vector((0, 0, 1)), 0.045)[0] is not None for dx, dy in ((e, 0), (-e, 0), (0, e), (0, -e)))]
        print("HIDDEN", n, len(gone))
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bm.to_mesh(D(n).data)
        bm.free()
    sword(arm)

    def w(i, p):
        t = min(1.0, max(0.0, (1.62 - p.z) / 0.08)) * (p.y > 0.0)
        return {"Head": 1 - 0.30 * t, "neck_01": 0.30 * t}
    O.strands(arm, H.hair(head), "Corin_LocksTop", w)
    bpy.data.objects.remove(ref, do_unlink=True)
    R.apply_ao(arm)
    O.bare_ao(arm)
    for n in ("Corin_Cowl", "Corin_Waistcoat", "Corin_Cloak"):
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
