"""Odysseus (CHR-09), built on the ranger-man body from docs/art/sheets/character-odysseus.md. STAGED ONLY until approved.

    ~/bv/bin/python tools/blender/bpy_run.py tools/blender/characters/build_odysseus.py -- [--out PATH]

Output: tools/blender/characters/staged/odysseus.glb. The scene, materials, sleeves and export are Corin Vale's build (build_villager_rebuild.py, "R" here);
the pictures are odysseus_paint.py's, the head, hair and beard odysseus_head.py's, the bare chest, shins and feet odysseus_body.py's, and the rest is here:
an open shirt, patched trousers rolled below the knee, a sleeveless hooded coat belted at the back, a strap, a belt, a sheathed sword and a coil of rope.
"""
import json
import math
import os
import struct
import sys
import types

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def swap(src, pairs):
    for a, b in pairs:
        if src.count(a) != 1:
            raise SystemExit("build_villager_rebuild.py has moved on; %d of: %s" % (src.count(a), a[:70]))
        src = src.replace(a, b)
    return src


src = open(os.path.join(HERE, "build_villager_rebuild.py")).read()
assert src.rstrip().endswith("\nmain()")
src = swap(src.rstrip()[:-len("main()")], [
    ("A0 = math.radians(24)", "A0 = math.radians(50)"),                                    # the hood stands open at the throat, over a bare chest
    ("[24, 45, 65, 90, 125, 180], [1.492, 1.512, 1.534, 1.556, 1.564, 1.556]", "[45, 60, 75, 95, 125, 180], [1.458, 1.468, 1.485, 1.518, 1.554, 1.552]"),
    ('on_atlas = ["Corin_Waistcoat", "Corin_Sleeves", "Corin_Breeches", "Corin_Boots", "Corin_Belt", "Corin_Satchel", "Corin_Hood", "Corin_Neckerchief"]',
     'on_atlas = ["Corin_Waistcoat", "Corin_Sleeves", "Corin_Breeches", "Corin_Hood"]'),
])
R = types.ModuleType("odysseus_base")
R.__file__ = os.path.join(HERE, "build_villager_rebuild.py")
sys.modules["odysseus_base"] = R
exec(compile(src, R.__file__, "exec"), R.__dict__)
import athena_mentor_head as MH  # noqa: E402
import odysseus_body as OB  # noqa: E402
import odysseus_head as H  # noqa: E402
import odysseus_paint as P  # noqa: E402
C, VF, VR, VP, STATE = R.C, R.VF, R.VR, R.VP, R.STATE

OUT = os.path.join(HERE, "staged", "odysseus.glb")
TMP = os.path.join(os.environ.get("TEMP", "."), "odysseus")
os.makedirs(TMP, exist_ok=True)
R.TMP = C.TMP = TMP
BUDGET = {"Corin_Breeches": 900, "Corin_Sleeves": 420, "Eyebrows": 700, "Eyes": 300}
ZBELT, HBELT, ZHEM = 1.078, 0.024, 0.560
CEN = np.array([0.0, 0.035])
TAU = 2 * math.pi


# ------------------------------------------------------------------ the pictures
def paint_atlas():
    o = bpy.data.objects
    STATE["face"] = VF.make(o["SuperHero_Male"], o["Eyes"], o["Eyebrows"], TMP)
    STATE["skin"] = H.finish_face(STATE["face"])
    print("SKIN", STATE["skin"].round(3))
    A = P.paint_atlas()
    STATE["atlas"] = A.copy()
    return A


def paint_cloak():
    a = P.paint_coat()
    STATE["cloak"] = a.copy()
    return a


# ------------------------------------------------------------------ helpers
def mesh_object(name, bm, material="Corin_Atlas"):
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(bpy.data.materials[material])
    return o


def bind(o, arm):
    o.parent = arm
    o.parent_type = "OBJECT"
    if not any(m.type == "ARMATURE" for m in o.modifiers):
        o.modifiers.new("Armature", "ARMATURE").object = arm
    print("PIECE", o.name, R.tri_count(o))
    return o


def drop(*names):
    for o in list(bpy.data.objects):
        if o.name.startswith(names):
            bpy.data.objects.remove(o, do_unlink=True)


def points(names):
    return np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in (bpy.data.objects[n] for n in names)])


def hull_r(pts, th, cen=CEN):
    """distance from cen in direction th (0 front, + his left) to the hull of pts (x, y)"""
    a = np.linspace(0, TAU, 180, endpoint=False)
    N = np.stack([np.sin(a), -np.cos(a)], 1)
    h = ((pts - cen) @ N.T).max(0)
    d = np.stack([np.sin(th), -np.cos(th)], 1) @ N.T
    return np.where(d > 1e-3, h[None] / np.maximum(d, 1e-3), 1e9).min(1)


def polar(r, th, z):
    return Vector((CEN[0] + r * math.sin(th), CEN[1] - r * math.cos(th), z))


def grid(bm, uvl, rows, tile, uv, close=False, flip=False):
    """rows of Vectors; uv(row, column) in the tile's own 0..1 (tile None: the picture's own)"""
    V = [[bm.verts.new(p) for p in r] for r in rows]
    n = len(rows[0])
    for j in range(len(rows) - 1):
        for i in range(n if close else n - 1):
            k = (i + 1) % n
            q = [(j, i, i), (j, k, i + 1), (j + 1, k, i + 1), (j + 1, i, i)]
            if flip:
                q = q[::-1]
            try:
                f = bm.faces.new([V[a][b] for a, b, _ in q])
            except ValueError:
                continue
            for l, (a, _, c) in zip(f.loops, q):
                w = uv(a, c)
                l[uvl].uv = C.tile_uv(tile, *w) if tile else w
    return V


def tube(bm, uvl, path, rad, sides, tile, close=False, rep=4, cap=True, flat=1.0):
    n = len(path)
    rings, a = [], None
    for i, p in enumerate(path):
        q0, q1 = path[(i - 1) % n if close else max(i - 1, 0)], path[(i + 1) % n if close else min(i + 1, n - 1)]
        t = (q1 - q0).normalized()
        if a is None:
            a = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((0, 1, 0)))
        a = (a - t * a.dot(t)).normalized()                                                # carried along, so it never flips
        b = t.cross(a)
        r = rad(i / max(1, n - 1)) if callable(rad) else rad
        rings.append([p + (a * math.cos(TAU * k / sides) + b * math.sin(TAU * k / sides) * flat) * r for k in range(sides)])
    if close:                                                                               # take the turn left over at the join out by matching sides
        d = min(range(sides), key=lambda s: (rings[0][s] - rings[-1][0]).length)
        rings.append(rings[0][d:] + rings[0][:d])
    V = grid(bm, uvl, rings, tile, lambda j, i: (i / sides, (j % rep) / rep if j % rep or j == 0 else 1.0), close=True)
    if cap and not close:
        for ring in (V[0], V[-1]):
            f = bm.faces.new(ring)
            for l in f.loops:
                l[uvl].uv = C.tile_uv(tile, 0.5, 0.5)


def fresh():
    bm = bmesh.new()
    return bm, bm.loops.layers.uv.new("UVMap")


def smooth01(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ how far out each layer lies, by height and angle
TH = np.linspace(0, TAU, 73)[:-1]
SZ = np.array([1.045, 1.078, 1.11, 1.145, 1.18, 1.22, 1.26, 1.30, 1.34, 1.38, 1.415, 1.445])


def table_at(zs, tab, z, th):
    th = np.asarray(th) % TAU
    f = np.array([np.interp(th, np.append(TH, TAU), np.append(r, r[0])) for r in tab])
    k = np.clip(np.interp(z, zs, np.arange(len(zs))), 0, len(zs) - 1)
    i = int(min(k, len(zs) - 2))
    return f[i] * (1 - (k - i)) + f[i + 1] * (k - i)


def soften(tab, n=3):
    for _ in range(n):
        tab = 0.5 * tab + 0.25 * (np.roll(tab, 1, 1) + np.roll(tab, -1, 1))
        tab[1:-1] = 0.6 * tab[1:-1] + 0.2 * (tab[:-2] + tab[2:])
    return tab


def measure():
    pts = points(["Corin_Waistcoat", "Corin_Breeches"])
    tab = []
    for z in SZ:
        q = pts[(abs(pts[:, 2] - z) < 0.028) & (abs(pts[:, 0]) < 0.170)][:, :2]
        tab.append(np.minimum(hull_r(q, TH), 0.25))
    tab = soften(np.array(tab))
    tab += (0.007 * np.exp(-((SZ - 1.135) / 0.03) ** 2) + 0.002)[:, None]                    # the shirt blouses over the belt
    STATE["shirt"] = tab
    pts = points(["Corin_Breeches"])
    zs = np.array([1.045, 1.01, 0.97, 0.92, 0.86, 0.80, 0.74, 0.68, 0.62, ZHEM])
    out = [tab[0] + 0.010]
    for z in zs[1:]:
        q = pts[abs(pts[:, 2] - z) < 0.03][:, :2]
        r = np.minimum(hull_r(q, TH), 0.30) + 0.016
        out.append(np.maximum(r, out[-1] + (0.004 if z > 0.95 else 0.0022)))
    STATE["skirt"] = (zs[::-1], soften(np.array(out), 3)[::-1])


def shirt_r(z, th):
    return table_at(SZ, STATE["shirt"], z, th)


def fold(z, a):                                                                              # linen: folds that run down to the belt
    k = max(0.0, min(1.0, (1.34 - z) / 0.12))
    return 0.0040 * k * math.sin(11 * a + 16 * (z - 1.1)) + 0.0025 * k * math.sin(19 * a + 1)


def coat_r(z, th):
    """the coat over it: drawn in at the belt, standing a little off above, flaring below"""
    if z >= SZ[0]:
        up = smooth01((z - 1.10) / 0.10)
        return float(shirt_r(z, th)) + 0.009 + 0.008 * up + 0.004 * up * math.sin(7 * th + 5 * z)
    zs, tab = STATE["skirt"]
    t = (SZ[0] - z) / (SZ[0] - ZHEM)
    w = th * 13 / TAU
    pleat = 2 * abs((w + 0.13 * math.sin(3 * th)) % 1.0 - 0.5) - 0.5
    return float(table_at(zs, tab, z, th)) + (0.004 + 0.026 * t) * pleat * smooth01(t * 5) + 0.020 * t


# ------------------------------------------------------------------ the shirt
V_FOOT = 1.225                                                                               # the bottom of its opening, on the breastbone


def half_open(z):
    return max(0.0, z - V_FOOT) * 0.29


def shirt(arm, ref):
    """Its own shape over the hull of the ranger's (whose straps and buckles are in the mesh), open to the breastbone, the edges turned back."""
    bvh = R.surface_bvh(["ref_body6"])
    drop("Corin_Waistcoat")
    NT = 48
    rings = []
    for z in SZ:
        hw = half_open(z)
        r0 = float(shirt_r(z, 0.0))
        a0 = math.asin(min(0.9, hw / r0))
        a = a0 + (TAU - 2 * a0) * np.linspace(0, 1, NT + 1)
        r = shirt_r(z, a)
        r = r - 0.014 * smooth01((1.115 - z) / 0.04) * np.array([smooth01((1 - math.cos(t) - 0.55) / 0.3) for t in a])      # tucked well in under the coat behind
        rings.append([polar(q + fold(z, t), t, z) for q, t in zip(r, a)])
    last = rings[-1]
    nc = (0.0, 0.028)
    aN = math.radians(46)
    for t in (0.22, 0.45, 0.68, 0.88, 1.0):                                                   # over the shoulders to the neck
        ring = []
        for i in range(NT + 1):
            a = aN + (TAU - 2 * aN) * i / NT
            e = Vector((nc[0] + 0.080 * math.sin(a), nc[1] - 0.076 * math.cos(a), 0))
            x, y = last[i].x * (1 - t) + e.x * t, last[i].y * (1 - t) + e.y * t
            h = bvh.ray_cast(Vector((x, y, 1.75)), Vector((0, 0, -1)), 0.40)
            top = 1.445 + (0.055 + 0.040 * (1 - math.cos(a)) / 2) * t
            z = h[0].z + 0.004 if h[0] is not None and h[0].z < 1.56 and t < 0.8 else top
            ring.append(Vector((x, y, max(min(z, 1.545), last[i].z + 0.010 * t))))
        for _ in range(14):
            zz = [p.z for p in ring]
            for i in range(1, NT):
                ring[i].z = 0.5 * zz[i] + 0.25 * (zz[i - 1] + zz[i + 1])
        rings.append(ring)
    bm, uvl = fresh()
    uv = lambda p: ((0.25 if p.y < 0.03 else 0.75) + p.x * 0.9, (p.z - 0.909) / 0.691 * 0.9 + 0.05)
    grid(bm, uvl, rings, "vest", lambda j, i: uv(rings[j][i]))
    for col, sg in ((0, 1), (NT, -1)):                                                       # the edge turned back: a soft lapel, widest at the collarbone
        edge = [r[col] for r in rings if r[col].z > V_FOOT - 0.03]
        nxt = [r[col + sg * 2] for r in rings if r[col].z > V_FOOT - 0.03]
        cols = []
        for k, (p, q) in enumerate(zip(edge, nxt)):
            t = k / (len(edge) - 1)
            w = 0.010 + 0.034 * math.sin(math.pi * min(1, t * 1.1) * 0.62)
            side = (q - p).normalized()
            out = Vector((p.x * 0.4, -1, 0.15)).normalized()
            cols.append([p + out * 0.000, p + out * 0.007 - side * 0.003, p + out * 0.010 + side * 0.006, p + side * w + out * (0.008 + 0.002 * math.sin(k * 1.7)), p + side * (w - 0.002) + out * 0.001])
        grid(bm, uvl, cols, "vest", lambda j, i: (0.60 + 0.05 * i, uv(cols[j][0])[1]), flip=sg < 0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4)
    o = mesh_object("Corin_Waistcoat", bm)
    C.transfer_weights(o, ref, 4)
    return bind(o, arm)


# ------------------------------------------------------------------ the bare skin
NECK_K = [0.0] * 12 + [0.10, 0.30, 0.60, 0.90, 1.0, 1.0]                                      # each row of the chest, from the breastbone up: how far it belongs to the head's neck


def bare(arm, ref, hands):
    h = bpy.data.objects["SuperHero_Male"]                                                   # the rim of the head's own neck
    bm = bmesh.new()
    bm.from_mesh(h.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    rim = np.array([(h.matrix_world @ v.co)[:] for v in {v for e in bm.edges if e.is_boundary for v in e.verts}])
    bm.free()
    ch = OB.chest(lambda z, a: float(shirt_r(z, a)), rim[(rim[:, 2] < 1.60) & (rim[:, 2] > 1.50)])
    lg = OB.legs(arm, C, R.decimate_free)
    bm = bmesh.new()
    bm.from_mesh(lg.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(v.co.z for v in f.verts) > 0.482], context="FACES")       # nothing of the leg where the trousers are
    bm.to_mesh(lg.data)
    bm.free()
    OB.unwrap([ch, lg, hands], 1024, 0.006)
    img = OB.paint_skin([ch, lg, hands], STATE["skin"] * np.array([0.98, 1.03, 1.07]), 1024)
    STATE["bare"] = img
    m = C.make_material("MI_Regular_Bare", C.save_image("odysseus_skin", img, os.path.join(TMP, "odysseus_skin.jpg"), "JPEG"), 0.80)
    for o in (ch, lg, hands):
        o.data.materials.clear()
        o.data.materials.append(m)
    C.transfer_weights(ch, ref, 3)
    hw = [(h.matrix_world @ v.co, {h.vertex_groups[g.group].name: g.weight for g in v.groups if g.weight > 0}) for v in h.data.vertices]
    hw = [(p, w) for p, w in hw if p.z < 1.62]
    names = C.vgroup_names(ch)
    own = [{names[g.group]: g.weight for g in v.groups} for v in ch.data.vertices]
    for v in ch.data.vertices:                                                              # it meets the head's own neck: ride exactly what the rim there rides, or it comes through when he looks round
        k = NECK_K[v.index % len(NECK_K)]
        if k > 0:
            near = sorted(((p - v.co).length, i) for i, (p, _) in enumerate(hw))[:3]
            tot = sum(1 / max(d, 1e-5) for d, _ in near)
            mix = {n: w * (1 - k) for n, w in own[v.index].items()}
            for d, i in near:
                for n, w in hw[i][1].items():
                    mix[n] = mix.get(n, 0.0) + k * w / max(d, 1e-5) / tot
            for n in set(mix) | set(own[v.index]):
                (ch.vertex_groups.get(n) or ch.vertex_groups.new(name=n)).add([v.index], mix.get(n, 0.0), "REPLACE")
    ch.name = "Corin_Chest"
    bind(ch, arm)
    bind(lg, arm)


# ------------------------------------------------------------------ the trousers
def trousers(arm, ref):
    o = bpy.data.objects["Corin_Breeches"]
    M, Mi = o.matrix_world, o.matrix_world.inverted()
    pts = points(["Corin_Breeches"])
    for v in o.data.vertices:                                                                 # loose in the leg
        p = M @ v.co
        k = max(0.0, min(1.0, (0.90 - p.z) / 0.20))
        d = Vector((p.x - math.copysign(0.098, p.x), p.y - 0.045, 0))
        if d.length > 1e-4 and k > 0:
            f = 1 + 0.35 * math.sin(math.atan2(d.y, d.x) * 5 + 9 * p.z) + 0.25 * math.sin(38 * p.z + d.y * 30)
            p = p + d.normalized() * 0.011 * k * f
            s = 1 - 0.22 * smooth01((0.74 - p.z) / 0.22)                                      # and drawn in toward the knee
            cx, cy = OB.centre(p.z)
            cx = math.copysign(cx, p.x)
            v.co = Mi @ Vector((cx + (p.x - cx) * s, cy + (p.y - cy) * s, p.z))
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Mi @ Vector((0, 0, 0.452)), plane_no=(Mi.to_3x3() @ Vector((0, 0, -1))).normalized(), clear_outer=True)
    bm.to_mesh(o.data)
    bm.free()
    pts = points(["Corin_Breeches"])
    R.decimate_free(o, BUDGET["Corin_Breeches"])
    bm, uvl = fresh()
    NT = 18
    for sg in (-1, 1):                                                                        # rolled up: two turns of cloth below the knee
        q = pts[(pts[:, 0] * sg > 0) & (pts[:, 2] < 0.485)][:, :2]
        c, half = (q.max(0) + q.min(0)) / 2, (q.max(0) - q.min(0)) / 2
        rows = []
        for dr, z in ((-0.010, 0.468), (0.003, 0.496), (0.010, 0.494), (0.013, 0.480), (0.009, 0.463), (0.014, 0.454), (0.014, 0.436), (0.007, 0.424), (-0.004, 0.427), (-0.012, 0.445)):
            rows.append([Vector((c[0] + (half[0] + dr + 0.0025 * math.sin(4 * a + z * 90)) * math.sin(a), c[1] - (half[1] + dr + 0.0025 * math.sin(3 * a + z * 70)) * math.cos(a),
                                 z + 0.006 * math.sin(a * 2 + sg) + 0.004 * math.sin(a * 5))) for a in np.linspace(0, TAU, NT, endpoint=False)])
        grid(bm, uvl, rows, "cuff", lambda j, i: (abs((i / NT * 4) % 2 - 1) if False else 1 - abs(1 - i / NT * 2), j / 9), close=True)
    k = mesh_object("Corin_Cuffs", bm)
    bmesh_fix(k)
    C.transfer_weights(k, ref, 4)
    bind(k, arm)

    def fn(f):
        front = f.normal.y < 0
        return ("breeches" if front else "wrap"), [(0.5 + l.vert.co.x * 2.35, (l.vert.co.z - 0.423) / 0.628 * 0.9 + 0.05) for l in f.loops]
    C.set_uvs(o, fn)
    print("TROUSERS", R.tri_count(o))


def bmesh_fix(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()


# ------------------------------------------------------------------ the sleeves
ROLL_X = 0.475


def sleeves(arm, ref):
    """Loose linen to the elbow, a thick roll there, and the forearm bare below it."""
    o = bpy.data.objects["Corin_Sleeves"]
    M, Mi = o.matrix_world, o.matrix_world.inverted()
    bm = bmesh.new()
    bm.from_mesh(o.data)
    kill = [f for f in bm.faces if all((lambda q: abs(q.x) < 0.165)(M @ v.co) for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    for sg in (-1, 1):                                                                        # a clean end to the linen, hidden in the roll
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Mi @ Vector((sg * ROLL_X, 0, 0)), plane_no=(Mi.to_3x3() @ Vector((1, 0, 0))).normalized())
    for f in bm.faces:
        f.material_index = int(abs((M @ f.calc_center_median()).x) > ROLL_X)
    skin = bm.copy()                                                                          # the forearms and hands become a piece of their own, in the bare skin's picture
    bmesh.ops.delete(skin, geom=[f for f in skin.faces if f.material_index == 0], context="FACES")
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == 1], context="FACES")
    hands = o.copy()
    hands.data = o.data.copy()
    skin.to_mesh(hands.data)
    skin.free()
    hands.data.transform(o.matrix_world)
    hands.matrix_world = Matrix.Identity(4)
    hands.name = "Corin_Hands"
    bpy.context.scene.collection.objects.link(hands)
    bm2 = bmesh.new()
    bm2.from_mesh(hands.data)
    bmesh.ops.remove_doubles(bm2, verts=[v for v in bm2.verts if 0.62 < abs(v.co.x) < 0.72], dist=0.003)                      # the hand joined to the wrist
    bm2.to_mesh(hands.data)
    bm2.free()
    bmesh_fix(hands)
    R.decimate_free(hands, 1100)
    cloth = set(bm.verts)
    for v in cloth:
        p = M @ v.co
        ax = abs(p.x)
        k = smooth01((ax - 0.20) / 0.05) * smooth01((ROLL_X - 0.004 - ax) / 0.03)
        d = Vector((0, p.y - 0.070, p.z - 1.456))
        if d.length > 1e-4:
            a = math.atan2(d.z, d.y)
            f = 1 + 0.40 * math.sin(3 * a + 30 * ax) + 0.30 * math.sin(55 * ax + 2 * math.sin(a))
            v.co = Mi @ (p + d.normalized() * 0.010 * k * f)
    bm.to_mesh(o.data)
    bm.free()
    while len(o.data.materials) > 1:
        o.data.materials.pop()
    R.decimate_free(o, BUDGET["Corin_Sleeves"])
    STATE["skin_uv"] = None                                                                   # no skin left on this piece
    R.reuv(o, "sleeves")
    pts = points(["Corin_Sleeves"])
    bm, uvl = fresh()
    NT = 16
    for sg in (-1, 1):
        q = pts[(pts[:, 0] * sg > ROLL_X - 0.035) & (pts[:, 0] * sg < ROLL_X + 0.03)][:, 1:]
        c, half = (q.max(0) + q.min(0)) / 2, (q.max(0) - q.min(0)) / 2
        rows = []
        for dr, dx in ((-0.010, -0.018), (0.004, -0.036), (0.011, -0.030), (0.0125, -0.016), (0.008, -0.004), (0.0125, 0.005), (0.012, 0.022), (0.004, 0.032), (-0.010, 0.026)):
            rows.append([Vector((sg * (ROLL_X + dx + 0.004 * math.sin(2 * a + sg) + 0.003 * math.sin(5 * a)), c[0] + (half[0] + dr + 0.003 * math.sin(3 * a + dx * 90)) * math.cos(a), c[1] + (half[1] + dr + 0.003 * math.sin(4 * a + dx * 60)) * math.sin(a)))
                         for a in np.linspace(0, TAU, NT, endpoint=False)])
        grid(bm, uvl, rows, "linen", lambda j, i: (0.05 + 0.40 * (1 - abs(1 - i / NT * 2)), 0.08 + 0.030 * j), close=True)
    k = mesh_object("Corin_SleeveRolls", bm)
    bmesh_fix(k)
    C.transfer_weights(k, ref, 3)
    bind(k, arm)
    return hands


# ------------------------------------------------------------------ the coat
def coat_edge(z):
    """how far round from the front its edge hangs, in radians"""
    return math.radians(float(np.interp(z, [ZHEM, 0.80, 1.045, 1.11, 1.25, 1.36, 1.445], [60, 55, 48, 46, 42, 39, 39])))


def coat(arm, ref):
    bvh = R.surface_bvh(["ref_body6", "Corin_Waistcoat"])
    drop("Corin_Cloak", "Corin_Hood")
    NT = 60
    zs = [ZHEM, 0.60, 0.65, 0.70, 0.76, 0.82, 0.88, 0.93, 0.975, 1.015, 1.045, 1.078, 1.11, 1.15, 1.20, 1.26, 1.32, 1.38, 1.42, 1.445]
    rows, vv = [], []
    for z in zs:
        e = coat_edge(z)
        rows.append([polar(coat_r(z, a), a, z) for a in e + (TAU - 2 * e) * np.linspace(0, 1, NT + 1)])
    last = rows[-1]
    for t in (0.22, 0.45, 0.70, 1.0):
        row = []
        for i in range(NT + 1):
            aN = math.radians(56)
            a = aN + (TAU - 2 * aN) * i / NT
            e = Vector((0.092 * math.sin(a), 0.030 - 0.090 * math.cos(a), 0))
            x, y = last[i].x * (1 - t) + e.x * t, last[i].y * (1 - t) + e.y * t
            h = bvh.ray_cast(Vector((x, y, 1.75)), Vector((0, 0, -1)), 0.40)
            z = h[0].z + 0.011 if h[0] is not None and h[0].z < 1.56 else 1.445 + 0.09 * t
            row.append(Vector((x, y, max(min(z, 1.552), last[i].z + 0.012 * t))))
        for _ in range(4):
            zz = [p.z for p in row]
            for i in range(1, NT):
                row[i].z = 0.5 * zz[i] + 0.25 * (zz[i - 1] + zz[i + 1])
        rows.append(row)
    H_ = [0.0]
    for a, b in zip(rows, rows[1:]):
        H_.append(H_[-1] + (a[NT // 2] - b[NT // 2]).length)
    vv = [h / H_[-1] * P.COAT_V * 0.985 for h in H_]
    for row in rows:                                                                       # the front edges turned in, so the cloth has a thickness
        for i, k in ((0, 1), (-1, -2)):
            p, q = row[i], row[k]
            ins = Vector((CEN[0] - p.x, CEN[1] - p.y, 0)).normalized()
            row.insert(0 if i == 0 else len(row), p + ins * 0.009 + (q - p) * 0.35)
    bm, uvl = fresh()
    n = NT + 2
    uu = [0.02] + [0.004 + 0.992 * i / NT for i in range(NT + 1)] + [0.98]
    grid(bm, uvl, rows, None, lambda j, i: (uu[i], vv[j]))
    # the two shoulder flaps: the old cloak's cloth, hanging over the top of each arm
    sl = points(["Corin_Sleeves"])
    for sg in (-1, 1):
        rows2 = []
        nx, na = 7, 14
        for j in range(nx + 1):
            t = j / nx
            x = 0.118 + 0.205 * t
            q = sl[(sl[:, 0] * sg > max(0.17, x) - 0.03) & (sl[:, 0] * sg < max(0.17, x) + 0.03)][:, 1:]
            cy, cz = 0.066, 1.452
            rad = float(np.percentile(np.hypot(q[:, 0] - cy, q[:, 1] - cz), 90)) + 0.010 + 0.006 * t * t
            row = []
            for i in range(na + 1):
                a = math.radians(-118 + 236 * i / na)
                rr = rad * (1 + 0.05 * math.sin(4 * a + 1.3 * sg) * t) + 0.004 * math.sin(7 * a) * t
                row.append(Vector((sg * (x + 0.012 * t * math.sin(3 * a + sg) - 0.035 * t * (abs(a) / 2.06) ** 2), cy - rr * math.sin(a), cz + rr * math.cos(a) * (1.0 + 0.06 * (1 - t)))))
            rows2.append(row)
        u0 = 0.0 if sg < 0 else 0.5
        grid(bm, uvl, rows2, None, lambda j, i: (u0 + 0.01 + 0.48 * i / na, 1.0 - 0.003 - (1 - P.COAT_V - 0.008) * j / nx), flip=sg > 0)
    o = mesh_object("Corin_Cloak", bm, "Corin_Cloak")
    C.transfer_weights(o, ref, 3)
    keep = {}
    for v in o.data.vertices:
        if v.co.z < 1.03:
            keep[v.index] = v.co.copy()
    names = {g.index: g.name for g in o.vertex_groups}
    for i, p in keep.items():                                                              # below the belt it hangs from the hips and is carried by each thigh
        t = smooth01((1.03 - p.z) / 0.22)                                                   # as much as the trousers are, or the thigh comes through it
        s = 0.5 + 0.5 * math.tanh(p.x / 0.045)
        w = {"pelvis": 1 - t, "thigh_l": t * s, "thigh_r": t * (1 - s)}
        m = smooth01((1.03 - p.z) / 0.03)
        old = {names[g.group]: g.weight for g in o.data.vertices[i].groups}
        for nme in set(old) | set(w):
            (o.vertex_groups.get(nme) or o.vertex_groups.new(name=nme)).add([i], old.get(nme, 0) * (1 - m) + w.get(nme, 0) * m, "REPLACE")
    limit4(o)
    return bind(o, arm)


def limit4(o):
    for v in o.data.vertices:
        gs = sorted(((g.weight, g.group) for g in v.groups), reverse=True)
        tot = sum(w for w, _ in gs[:4]) or 1.0
        for k, (w, g) in enumerate(gs):
            if k < 4 and w > 1e-4:
                o.vertex_groups[g].add([v.index], w / tot, "REPLACE")
            else:
                o.vertex_groups[g].remove([v.index])


def throat(arm):
    """The cord that holds the coat: from one end of the hood through an iron ring to the other."""
    hd = points(["Corin_Hood"])
    fr = hd[hd[:, 1] < -0.02]
    a = Vector(fr[fr[:, 0] > 0.03][np.argmin(fr[fr[:, 0] > 0.03][:, 1])])
    b = Vector(fr[fr[:, 0] < -0.03][np.argmin(fr[fr[:, 0] < -0.03][:, 1])])
    bvh = R.surface_bvh(["Corin_Hood", "Corin_Chest", "Corin_Waistcoat"])

    def on(x, z, off):
        h = bvh.ray_cast(Vector((x, -0.45, z)), Vector((0, 1, 0)), 0.6)
        return Vector((x, (h[0].y if h[0] is not None else -0.08) - off, z))
    bm, uvl = fresh()
    zc = (a.z + b.z) / 2 - 0.004
    ring = on(b.x + 0.046, zc - 0.006, 0.008)
    path = [on(a.x + 0.012, zc + 0.004, 0.002)] + [on(x, zc - 0.020 * math.sin(math.pi * (a.x - x) / (a.x - ring.x)) - 0.002, 0.009) for x in np.linspace(a.x, ring.x + 0.012, 8)]
    for i in range(2, 7):
        path[i].y = min(path[i].y, (path[i - 1].y + path[i + 1].y) / 2)
    for dz in (0.0, -0.0085):
        tube(bm, uvl, [p + Vector((0, 0, dz)) for p in path], 0.0048, 5, "belt", rep=3)
    tube(bm, uvl, [on(ring.x - 0.012, zc, 0.004), on(ring.x - 0.028, zc + 0.006, 0.003), on(ring.x - 0.052, zc + 0.012, -0.002)], 0.0048, 5, "belt", rep=3)
    for k, (dx, L) in enumerate(((0.004, 0.060), (-0.006, 0.046))):                             # its two loose ends
        tube(bm, uvl, [on(ring.x + dx + 0.004 * math.sin(3 * t + k), zc - 0.010 - L * t, 0.006) for t in np.linspace(0, 1, 5)], lambda t: 0.0042 + 0.0020 * (t > 0.9), 5, "belt", rep=3)
    tube(bm, uvl, [ring + Vector((0.0165 * math.cos(t), -0.003 * math.cos(t), 0.0165 * math.sin(t))) for t in np.linspace(0, TAU, 14, endpoint=False)], 0.0038, 5, "scarf", close=True, rep=14)
    o = mesh_object("Corin_Cord", bm)
    bmesh_fix(o)
    C.set_weights(o, lambda i, p: {"spine_03": 1.0})
    return bind(o, arm)


# ------------------------------------------------------------------ the belt, the strap
def band(bm, uvl, mid, out, side, half, thick, tile, turns, close=True):
    """a leather band along mid, out: which way is away from the body, side: across it"""
    n = len(mid)
    rows = [[p + s * (half * a) + o * (thick * b) for p, o, s in zip(mid, out, side)] for a, b in ((-1, -0.3), (-1.0, 0.7), (-0.86, 1.0), (0.86, 1.0), (1.0, 0.7), (1, -0.3))]
    vv = (0.0, 0.03, 0.09, 0.91, 0.97, 1.0)
    grid(bm, uvl, rows, tile, lambda j, i: (1 - abs(1 - (i * 2 * turns / n) % 2), vv[j]), close=close)


def buckle(bm, uvl, c, u, v, n, hw, hh, r):
    """an iron frame and its prong. u: along the leather, v: across it, n: out"""
    P0 = []
    for a, b in ((-1, -0.7), (-1, 0.7), (-0.7, 1), (0.7, 1), (1, 0.7), (1, -0.7), (0.7, -1), (-0.7, -1)):
        P0.append(c + u * (hw * a) + v * (hh * b) + n * 0.002)
    tube(bm, uvl, P0, r, 5, "scarf", close=True, rep=8)
    tube(bm, uvl, [c - u * hw + n * 0.004, c + n * 0.006, c + u * (hw + 0.002) + n * 0.005], r * 0.72, 4, "scarf", rep=3)


def belt_r(a):
    a = np.asarray(a)
    e = coat_edge(ZBELT)
    f = np.minimum(a % TAU, TAU - a % TAU)
    on = np.clip((f - e + 0.16) / 0.16, 0, 1)
    return shirt_r(ZBELT, a) + 0.004 + 0.012 * on


def belt(arm, ref):
    bm, uvl = fresh()
    a = np.linspace(0, TAU, 56, endpoint=False)
    r = belt_r(a)
    for _ in range(2):
        r = 0.5 * r + 0.25 * (np.roll(r, 1) + np.roll(r, -1))
    mid = [polar(q, t, ZBELT + 0.003 * math.cos(t)) for q, t in zip(r, a)]
    out = [Vector((math.sin(t), -math.cos(t), 0)) for t in a]
    band(bm, uvl, mid, out, [Vector((0, 0, 1))] * len(a), HBELT, 0.0055, "boot", 1)
    STATE["belt_front"] = c = mid[0] + Vector((0.004, -0.008, 0))
    buckle(bm, uvl, c, Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)), 0.026, 0.031, 0.0046)
    ta = np.linspace(math.radians(8), math.radians(33), 7)                                       # the belt's loose tongue, past the buckle, on his left
    tr = np.interp(ta, a, r)
    band(bm, uvl, [polar(q + 0.005, t, ZBELT + 0.002 - 0.030 * max(0, k - 3) / 3 * (k / 6)) for k, (q, t) in enumerate(zip(tr, ta))], [Vector((math.sin(t), -math.cos(t), 0)) for t in ta],
         [Vector((0, 0, 1))] * 7, HBELT * 0.86, 0.004, "boot", 1, close=False)
    o = mesh_object("Corin_Belt", bm)
    bmesh_fix(o)
    C.transfer_weights(o, ref, 4)
    return bind(o, arm)


def strap(arm, ref):
    """One band round him, taut: over his right shoulder, down across the chest to the left hip and up the back again."""
    bvh = R.surface_bvh(["Corin_Waistcoat", "Corin_Chest", "Corin_Cloak"])
    top, hip = Vector((-0.128, 0.035, 1.535)), Vector((0.180, 0.035, 1.070))
    c = (top + hip) / 2
    e1, e2 = (top - hip).normalized(), Vector((0, -1, 0))
    N = 64
    ph = np.linspace(0, TAU, N, endpoint=False)
    pt = []
    for t in ph:
        d = e1 * math.cos(t) + e2 * math.sin(t)
        h = bvh.ray_cast(c + d * 0.42, -d, 0.42)
        r = 0.42 - h[3] if h[0] is not None else 0.10
        pt.append((min(r, 0.305) * math.sin(t), -min(r, 0.305) * math.cos(t)))
    r = hull_r(np.array(pt), ph, np.array([0.0, 0.0])) + 0.004
    r = 0.5 * r + 0.25 * (np.roll(r, 1) + np.roll(r, -1))
    mid = [c + (e1 * math.cos(t) + e2 * math.sin(t)) * float(q) for t, q in zip(ph, r)]
    nrm = e1.cross(e2).normalized()
    out = []
    for i in range(N):
        t = (mid[(i + 1) % N] - mid[i - 1]).normalized()
        o_ = t.cross(nrm)
        out.append((o_ if o_.dot(mid[i] - c) > 0 else -o_).normalized())
    bm, uvl = fresh()
    band(bm, uvl, mid, out, [nrm] * N, 0.020, 0.0050, "strap", 2)
    i = min(range(N), key=lambda k: abs(mid[k].z - 1.385) + (9 if mid[k].y > 0 else 0))
    u = (mid[(i + 1) % N] - mid[i - 1]).normalized()
    buckle(bm, uvl, mid[i] + out[i] * 0.007, u, nrm, out[i], 0.019, 0.025, 0.0038)
    o = mesh_object("Corin_Strap", bm)
    bmesh_fix(o)
    C.transfer_weights(o, ref, 4)
    return bind(o, arm)


# ------------------------------------------------------------------ the sword and the rope, both on the hips
def sword(arm):
    a0 = math.radians(-64)                                                                    # his right side, a little forward
    hook_ = polar(float(belt_r(a0)) + 0.040, a0, ZBELT - 0.050)
    d = Vector((-0.115, 0.50, -0.86)).normalized()                                             # from the guard down to the tip: back, and out over the coat
    flat = d.cross(Vector((-1, 0, 0))).normalized()                                            # the blade's edges run fore and aft
    thin = d.cross(flat).normalized()
    g = hook_ - d * 0.045                                                                     # the guard
    bm, uvl = fresh()
    prof = [(0.0, 0.0255, 0.0125), (0.004, 0.0275, 0.0140), (0.040, 0.0275, 0.0140), (0.044, 0.0245, 0.0112), (0.20, 0.0238, 0.0106), (0.38, 0.0225, 0.0100), (0.50, 0.0210, 0.0094)]
    sec = [(1.0, 0.0), (0.62, 0.80), (0.0, 1.0), (-0.62, 0.80), (-1.0, 0.0), (-0.62, -0.80), (0.0, -1.0), (0.62, -0.80)]
    rows = [[g + d * (0.012 + s) + flat * (a * w) + thin * (b * h) for a, b in sec] for s, w, h in prof]
    grid(bm, uvl, rows[2:], "scabbard", lambda j, i: (1 - abs(1 - i / 4), 0.95 - 0.85 * j / 4), close=True)
    grid(bm, uvl, rows[:4], "scarf", lambda j, i: (1 - abs(1 - i / 4), 0.2 + 0.2 * j), close=True)               # its iron mouth
    chape = [(0.488, 0.0222, 0.0106), (0.492, 0.0236, 0.0118), (0.535, 0.0215, 0.0110), (0.562, 0.0130, 0.0090), (0.572, 0.0030, 0.0030)]
    cr = [[g + d * (0.012 + s) + flat * (a * w) + thin * (b * h) for a, b in sec] for s, w, h in chape]
    V = grid(bm, uvl, cr, "scarf", lambda j, i: (1 - abs(1 - i / 4), 0.1 + 0.2 * j), close=True)
    bm.faces.new(V[-1])
    # the cross-guard, the grip, the pommel
    tube(bm, uvl, [g + d * 0.006 + flat * (0.085 * t) + d * (0.006 * t * t) for t in np.linspace(-1, 1, 9)], lambda t: 0.0078 + 0.0030 * abs(2 * t - 1) ** 6, 6, "scarf", rep=8)
    tube(bm, uvl, [g - d * s for s in (0.0, 0.02, 0.045, 0.07, 0.094)], lambda t: 0.0130 + 0.0022 * math.sin(math.pi * t), 8, "staff", rep=4)
    tube(bm, uvl, [g - d * s for s in (0.092, 0.095, 0.102, 0.111, 0.119, 0.123)], lambda t: (0.010, 0.0170, 0.0215, 0.0215, 0.0160, 0.0070)[int(round(t * 5))], 9, "scarf", rep=5)
    for s, k in ((0.060, 0.0), (0.190, 1.0)):                                                 # two loops of leather from the belt to the scabbard
        c = g + d * (0.012 + s)
        ring = [c + flat * (0.0285 * math.cos(t)) + thin * (0.0150 * math.sin(t)) for t in np.linspace(0, TAU, 12, endpoint=False)]
        rows = [[p + d * q for p in ring] for q in (-0.011, 0.011)]
        grid(bm, uvl, rows, "strap", lambda j, i: (0.1 + i / 24, 0.2 + 0.6 * j), close=True)
        a1 = a0 + (0.10 if k == 0 else -0.42)
        top = polar(float(belt_r(a1)) + 0.010, a1, ZBELT - 0.012)
        far = c + (top - c).normalized() * 0.012
        midp = (top + far) / 2 + Vector((-0.012, 0, 0))
        side = (far - top).cross(Vector((-1, 0, 0))).normalized() * 0.0095
        rows = [[p - side, p + side] for p in (top + Vector((0.004, 0, 0.022)), top, midp, far)]
        grid(bm, uvl, rows, "strap", lambda j, i: (0.2 + 0.12 * j, 0.1 + 0.8 * i))
        grid(bm, uvl, [[p + Vector((0.004, 0, 0)) for p in r] for r in rows], "strap", lambda j, i: (0.2 + 0.12 * j, 0.1 + 0.8 * i), flip=True)
    o = mesh_object("Corin_Sword", bm)
    bmesh_fix(o)
    C.set_weights(o, lambda i, p: {"pelvis": 0.5, "thigh_r": 0.5})                            # all of it alike, so it stays straight, and half with the thigh, so the coat never swallows it
    return bind(o, arm)


def rope(arm):
    """A coil of ship's rope on his left hip: five long loops hung from the belt and bound at the top."""
    a0 = math.radians(66)
    base = polar(float(belt_r(a0)) + 0.030, a0, ZBELT - 0.010)
    n = Vector((math.sin(a0), -math.cos(a0), 0))
    u = Vector((math.cos(a0), math.sin(a0), 0))
    rng = np.random.default_rng(5)
    bm, uvl = fresh()
    for k in range(5):
        hh, hw = 0.140 + 0.008 * rng.uniform(-1, 1) + 0.008 * k, 0.050 + 0.004 * rng.uniform(-1, 1) + 0.005 * k
        off = -0.012 + 0.0125 * (k % 3) + 0.004 * (k // 3)
        du = (k - 2) * 0.006
        path = []
        for t in np.linspace(0, TAU, 24, endpoint=False):
            z = -hh + hh * math.cos(t)
            x = hw * math.sin(t) * (0.45 + 0.55 * smooth01((1 - math.cos(t)) * 1.3)) + du * (1 - math.cos(t)) / 2
            path.append(base + u * x + Vector((0, 0, z)) + n * (off + 0.012 * (1 - math.cos(t)) / 2 + 0.004 * math.sin(2 * t + k)))
        tube(bm, uvl, path, 0.0088, 5, "belt", close=True, rep=2)
    for k in range(2):                                                                       # the turns that bind it
        z = -0.040 - 0.0165 * k
        tube(bm, uvl, [base + u * (0.033 * math.cos(t)) + n * (0.004 + 0.027 * math.sin(t)) + Vector((0, 0, z + 0.004 * math.sin(t + k))) for t in np.linspace(0, TAU, 14, endpoint=False)], 0.0092, 6, "belt", close=True, rep=2)
    tube(bm, uvl, [base + n * (-0.020) + Vector((0, 0, 0.036)), base + n * 0.000 + Vector((0, 0, 0.046)), base + n * 0.016 + Vector((0, 0, 0.026)), base + n * 0.014 + Vector((0, 0, -0.010)), base + n * 0.004 + Vector((0, 0, -0.035))], 0.0088, 6, "belt", rep=2)
    tube(bm, uvl, [base + u * (-0.032 + 0.01 * t) + n * (0.028 + 0.004 * t) + Vector((0, 0, -0.085 - 0.17 * t)) + u * 0.012 * math.sin(4 * t) for t in np.linspace(0, 1, 8)], lambda t: 0.0088 + 0.004 * (t > 0.93), 6, "belt", rep=2)
    o = mesh_object("Corin_Rope", bm)
    bmesh_fix(o)
    C.set_weights(o, lambda i, p: {"pelvis": 1 - 0.85 * smooth01((1.03 - p.z) / 0.22), "thigh_l": 0.85 * smooth01((1.03 - p.z) / 0.22)})
    return bind(o, arm)


# ------------------------------------------------------------------ the hair and the beard
def strands(arm, s, name, weight):
    bm, uvl = fresh()
    V = [bm.verts.new(p) for p in s.P]
    for f in s.F:
        try:
            q = bm.faces.new([V[i] for i in f])
        except ValueError:
            continue
        for l, i in zip(q.loops, f):
            l[uvl].uv = s.UV[i]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_object(name, bm, "Corin_Locks")
    C.set_weights(o, weight)
    return bind(o, arm)


def locks(arm):
    head = bpy.data.objects["SuperHero_Male"]

    def w(i, p):
        t = min(1.0, max(0.0, (1.62 - p.z) / 0.08)) * (p.y > 0.0)
        return {"Head": 1 - 0.40 * t, "neck_01": 0.40 * t}
    strands(arm, H.hair(head, R.surface_bvh(["Corin_Hood"])), "Corin_LocksTop", w)
    return strands(arm, H.beard(head), "Corin_LocksChin", lambda i, p: {"Head": 1.0})


# ------------------------------------------------------------------ all of it
def bare_ao(arm):
    """the shade under the trouser rolls, the lapels and the hood, on the bare skin's own picture"""
    arm.animation_data.action = bpy.data.actions["Idle_Loop"]
    bpy.context.scene.frame_set(8)
    bpy.context.view_layer.update()
    names = [o.name for o in bpy.data.objects if o.type == "MESH" and o.name != "Eyes"]
    on = ["Corin_Chest", "Corin_Shins", "Corin_Hands"]
    res = R.vertex_ao(on, names)
    S = STATE["bare"].shape[0]
    occ = np.ones((S, S))
    for n in on:
        ao, _, o = res[n]
        if n == "Corin_Chest":                                                              # the lip lies hidden inside the neck: its shade is not to show
            ao = np.array([1 - (1 - q) * (1 - NECK_K[i % len(NECK_K)]) for i, q in enumerate(ao)])
        a, c = R.raster_ao(res, o, ao, (S, S))
        occ = np.where(c > 0, a / np.maximum(c, 1), occ)
    img = STATE["bare"] * (1 - np.array([0.42, 0.50, 0.54]) * (1 - np.clip(occ, 0, 1))[..., None])
    p = os.path.join(TMP, "odysseus_skin.jpg")
    C.save_image("bare_tmp", np.clip(img, 0, 1), p, "JPEG")
    bpy.data.images["odysseus_skin.jpg"].reload()
    for im in list(bpy.data.images):
        if im.name.startswith("bare_tmp") or im.name.endswith(".001"):
            bpy.data.images.remove(im)
    arm.animation_data.action = None
    bpy.context.scene.frame_set(0)


def hook(arm):
    head, eyes, brows = (bpy.data.objects[n] for n in ("SuperHero_Male", "Eyes", "Eyebrows"))
    face = C.save_image("villager_face", STATE["face"], os.path.join(TMP, "villager_face.jpg"), "JPEG")
    lk = C.save_image("villager_locks", H.paint_locks(), os.path.join(TMP, "villager_locks.jpg"), "JPEG")
    if "MI_Superhero_Male" in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials["MI_Superhero_Male"])
    lm = C.make_material("Corin_Locks", lk, 0.72)
    for o, m in ((head, C.make_material("MI_Superhero_Male", face, 0.78)), (eyes, C.make_material("Corin_Eyes", face, 0.35)), (brows, lm)):
        o.data.materials.clear()
        o.data.materials.append(m)
    R.decimate_free(brows, BUDGET["Eyebrows"])
    R.decimate_free(eyes, BUDGET["Eyes"])
    refs = []
    for n in ("Corin_Waistcoat", "Corin_Sleeves", "Corin_Breeches"):                           # what the new clothes take their weights from
        c = bpy.data.objects[n].copy()
        c.data = bpy.data.objects[n].data.copy()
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
    measure()
    trousers(arm, ref)
    shirt(arm, ref)
    bare(arm, ref, sleeves(arm, ref))
    coat(arm, ref)
    R.build_hood(arm, ref)
    strap(arm, ref)
    belt(arm, ref)
    throat(arm)
    sword(arm)
    rope(arm)
    chin = locks(arm)
    bpy.data.objects.remove(ref, do_unlink=True)
    R.apply_ao(arm)
    bare_ao(arm)
    for n in ("Corin_Hood", "Corin_Cord", "Corin_Waistcoat", "Corin_Strap"):
        print(n, end=" ")
        R.chin_check(arm, bpy.data.objects[n])
    total = bad = 0
    for o in bpy.data.objects:
        if o.type == "MESH":
            t = R.tri_count(o)
            total += t
            print("TRIS", o.name, t)
            if o.vertex_groups:
                bad += sum(not any(g.weight > 0 for g in v.groups) for v in o.data.vertices)
    print("FIGURE_TRIANGLES", total, "UNWEIGHTED_VERTICES", bad)


def rename(path):
    """The figure's own names in the file (the borrowed build calls everything Corin)."""
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n].decode().replace("Corin_", "Odysseus_").replace("corin_", "odysseus_").replace("villager_", "odysseus_"))
    t = json.dumps(j, separators=(",", ":")).encode()
    t += b" " * (-len(t) % 4)
    rest = b[20 + n:]
    open(path, "wb").write(b"glTF" + struct.pack("<II", 2, 20 + len(t) + len(rest)) + struct.pack("<I", len(t)) + b"JSON" + t + rest)


H.install()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    C.OUT = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    C.TILES = P.TILES
    C.CLOAK_ARC = (42, 318)
    R.VH.FACE6 = True
    C.paint_atlas, C.paint_cloak, C.paint_hair, C.HOOK = paint_atlas, paint_cloak, VP.paint_hair, hook
    C.main()
    rename(C.OUT)
    print("ODYSSEUS_OUT", C.OUT, os.path.getsize(C.OUT), "bytes")


main()
