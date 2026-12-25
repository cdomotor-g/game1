"""Athena as old Mentor (CHR-21), built on the ranger-man body from docs/art/sheets/character-athena-mentor.md. STAGED ONLY until approved.

    ~/bv/bin/python tools/blender/bpy_run.py tools/blender/characters/build_athena_mentor.py -- [--out PATH]

Output: tools/blender/characters/staged/athena-mentor.glb. Corin Vale's build (build_villager_rebuild.py, "R" here) is run with Mentor's own
paint (athena_mentor_paint.py), head (athena_mentor_head.py) and these pieces: a pleated tunic skirt, a rope belt, a pouch, looser breeches and a knotty staff.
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
from mathutils import Vector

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
    # the scarf: wool, thicker, one long frayed tail on his left
    ("for sg, length, width, lean in ((-1, 0.088, 0.046, 0.036), (1, 0.124, 0.048, 0.022)):", "for sg, length, width, lean in ((1, 0.285, 0.066, 0.052),):"),
    ("(1.0 if t < 0.62 else max(0.04, 1 - (t - 0.62) / 0.38))", "1.0"),
    ("row.append(Vector((x, y, z + 0.010 * abs(s) * t)))", "row.append(Vector((x, y, z + ((0.020 if k % 2 else -0.004) if j == n else 0.0))))"),
    ("n, m = 7, 4", "n, m = 10, 6"),
    ("r = r0 + 0.004 + dr * (1 +", "r = r0 + 0.004 + 1.45 * dr * (1 +"),
    ("z = zc + dz * (1 - 0.18 * fr)", "z = zc + 1.30 * dz * (1 - 0.18 * fr)"),
    ("radius=0.0125)", "radius=0.0190)"),
    ("c.z / 0.0125 * 3.0", "c.z / 0.0190 * 3.0"),
    ('"Corin_Belt", "Corin_Satchel", "Corin_Hood", "Corin_Neckerchief"]', '"Corin_Skirt", "Corin_Pouch", "Corin_Hood", "Corin_Neckerchief"]'),
])
R = types.ModuleType("mentor_base")
R.__file__ = os.path.join(HERE, "build_villager_rebuild.py")
sys.modules["mentor_base"] = R
exec(compile(src, R.__file__, "exec"), R.__dict__)
import athena_mentor_head as H  # noqa: E402
import athena_mentor_paint as P  # noqa: E402
C, VK, VF, VR, VP, STATE = R.C, R.VK, R.VF, R.VR, R.VP, R.STATE

OUT = os.path.join(HERE, "staged", "athena-mentor.glb")
TMP = os.path.join(os.environ.get("TEMP", "."), "athena-mentor")
os.makedirs(TMP, exist_ok=True)
R.TMP = C.TMP = TMP
R.BUDGET.update({"Corin_Boots": 1300, "Corin_Breeches": 620, "Corin_Sleeves": 900, "Corin_Waistcoat": 800, "Eyebrows": 900})
ZROPE, ZHEM = 1.105, 0.585                         # the rope belt; the tunic's hem, just above the knee
CEN = np.array([0.0, 0.035])


# ------------------------------------------------------------------ the pictures
def paint_atlas():
    o = bpy.data.objects
    STATE["face"] = VF.make(o["SuperHero_Male"], o["Eyes"], o["Eyebrows"], TMP)
    H.finish_face(STATE["face"])
    A = P.paint_atlas()
    A[:512, :512] = P.paint_hood(512)
    STATE["atlas"] = A.copy()
    return A


def paint_cloak():
    a = P.paint_cloak()
    STATE["cloak"] = a.copy()
    return a


def brown_hands():
    """The hands and forearms wear the pack's own skin picture; give it the face's weathered brown."""
    for m in bpy.data.materials:
        if m.name.startswith("MI_Regular_Male") and m.node_tree:
            for nd in m.node_tree.nodes:
                if nd.type == "TEX_IMAGE" and nd.image and any(l.to_socket.name == "Base Color" for l in nd.outputs[0].links):
                    im = nd.image
                    w, h = im.size
                    a = np.empty(w * h * 4, np.float32)
                    im.pixels.foreach_get(a)
                    a = a.reshape(h, w, 4)[:, :, :3].astype(np.float64)
                    st = max(1, w // 512)
                    a = a[:h // st * st, :w // st * st].reshape(h // st, st, w // st, st, 3).mean((1, 3))
                    nd.image = C.save_image("mentor_skin", np.clip(a * H.SKIN * 0.97, 0, 1), os.path.join(TMP, "mentor_skin.jpg"), "JPEG")
                    print("HANDS", w, h, "to", a.shape)


# ------------------------------------------------------------------ helpers
def mesh_object(name, bm, material="Corin_Atlas", smooth=True):
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(bpy.data.materials[material])
    return o


def bind(o, arm):
    o.parent = arm
    o.parent_type = "OBJECT"
    o.modifiers.new("Armature", "ARMATURE").object = arm
    print("PIECE", o.name, R.tri_count(o))
    return o


def points(names):
    return np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in (bpy.data.objects[n] for n in names)])


def hull_r(pts, th):
    """distance from CEN in direction th (0 front, + his left) to the hull of pts (x, y)"""
    a = np.linspace(0, 2 * math.pi, 180, endpoint=False)
    N = np.stack([np.sin(a), -np.cos(a)], 1)
    h = ((pts - CEN) @ N.T).max(0)
    d = np.stack([np.sin(th), -np.cos(th)], 1) @ N.T
    return np.where(d > 1e-3, h[None] / np.maximum(d, 1e-3), 1e9).min(1)


def tube(bm, uvl, path, rad, sides, tile, close=False, rep=4, cap=True):
    """A rope along path; its twist repeats every `rep` rings, so one tile runs on for ever."""
    n = len(path)
    rings = []
    for i, p in enumerate(path):
        q0, q1 = path[(i - 1) % n if close else max(i - 1, 0)], path[(i + 1) % n if close else min(i + 1, n - 1)]
        t = (q1 - q0).normalized()
        a = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((0, 1, 0))).normalized()
        b = t.cross(a)
        r = rad(i / max(1, n - 1)) if callable(rad) else rad
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)])
    for i in range(n if close else n - 1):
        j = (i + 1) % n
        for k in range(sides):
            f = bm.faces.new([rings[i][k], rings[i][(k + 1) % sides], rings[j][(k + 1) % sides], rings[j][k]])
            v0 = (i % rep) / rep
            for l, (u, v) in zip(f.loops, ((k, v0), (k + 1, v0), (k + 1, v0 + 1 / rep), (k, v0 + 1 / rep))):
                l[uvl].uv = C.tile_uv(tile, u / sides, v)
    if cap and not close:
        for ring in (rings[0], rings[-1]):
            f = bm.faces.new(ring)
            for l in f.loops:
                l[uvl].uv = C.tile_uv(tile, 0.5, 0.5)


# ------------------------------------------------------------------ the tunic's skirt
def skirt_table():
    """radius of the skirt at (z, angle): the hull of what is under it, never narrower than above, and a flare"""
    pts = points(["Corin_Breeches", "Corin_Waistcoat"])
    zs = np.array([1.135, 1.105, 1.07, 1.03, 0.985, 0.935, 0.88, 0.82, 0.76, 0.70, 0.64, ZHEM])
    th = np.linspace(0, 2 * math.pi, 73)[:-1]
    out = []
    for z in zs:
        q = pts[abs(pts[:, 2] - z) < 0.03][:, :2]
        r = np.minimum(hull_r(q, th), 0.30) + 0.007
        if out:
            r = np.maximum(r, out[-1] + (0.0035 if z > 0.95 else 0.0045))
        out.append(r)
    out = np.array(out)
    for _ in range(3):
        out = 0.5 * out + 0.25 * (np.roll(out, 1, 1) + np.roll(out, -1, 1))
    return zs, th, out + 0.003


def skirt(arm):
    zs, th0, tab = skirt_table()
    STATE["skirt"] = (zs, th0, tab)
    rng = np.random.default_rng(21)
    NT = 60
    fray = rng.uniform(-0.013, 0.013, NT) + np.where(np.arange(NT) % 2, 0.007, -0.005)
    ph = rng.uniform(-0.25, 0.25, 15)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")

    def ring(j, inside):
        t = max(0.0, (1.07 - zs[j]) / (1.07 - ZHEM))
        row = []
        for i in range(NT):
            th = 2 * math.pi * i / NT
            r = float(np.interp(th, np.append(th0, 2 * math.pi), np.append(tab[j], tab[j][0])))
            a = th * 15 / (2 * math.pi)
            pleat = 2 * abs(((a + ph[int(a) % 15] * t) % 1.0) - 0.5) - 0.5            # -0.5 to 0.5: folds, sharp both ways
            r += (0.004 + 0.022 * t) * pleat + 0.010 * t - (0.006 if inside else 0)
            z = zs[j] + (fray[i] if j == len(zs) - 1 else 0.0)
            row.append(Vector((CEN[0] + r * math.sin(th), CEN[1] - r * math.cos(th), z)))
        return row
    n = len(zs)
    rows = [ring(j, False) for j in range(n)] + [ring(n - 1, True), ring(n - 2, True), ring(n - 4, True), ring(n - 6, True)]
    lev = list(range(n)) + [n - 1, n - 2, n - 4, n - 6]
    V = [[bm.verts.new(p) for p in r] for r in rows]
    v_of = lambda j: 1 - (zs[0] - zs[j]) / (zs[0] - zs[-1])
    for j in range(len(rows) - 1):
        for i in range(NT):
            k = (i + 1) % NT
            f = bm.faces.new([V[j][i], V[j + 1][i], V[j + 1][k], V[j][k]])
            u = [(i * 2 / NT) % 1.0, (i * 2 / NT) % 1.0 + 2 / NT]
            for l, (uu, jj) in zip(f.loops, ((u[0], j), (u[0], j + 1), (u[1], j + 1), (u[1], j))):
                l[uvl].uv = C.tile_uv("skirt", uu, v_of(lev[jj]))
    o = mesh_object("Corin_Skirt", bm)

    def w(i, p):
        t = min(1.0, max(0.0, (1.02 - p.z) / 0.24))
        t = 0.92 * t * t * (3 - 2 * t)
        s = 0.5 + 0.5 * math.tanh(p.x / 0.055)
        top = min(1.0, max(0.0, (p.z - 1.06) / 0.07))
        return {"pelvis": (1 - t) * (1 - 0.7 * top), "spine_01": (1 - t) * 0.7 * top, "thigh_l": t * s, "thigh_r": t * (1 - s)}
    C.set_weights(o, w)
    return bind(o, arm)


def skirt_r(z, th):
    zs, th0, tab = STATE["skirt"]
    col = [float(np.interp(th % (2 * math.pi), np.append(th0, 2 * math.pi), np.append(r, r[0]))) for r in tab]
    return float(np.interp(-z, -zs, col))


def on_skirt(z, th, off):
    r = skirt_r(z, th) + off
    return Vector((CEN[0] + r * math.sin(th), CEN[1] - r * math.cos(th), z))


# ------------------------------------------------------------------ the rope and the pouch
def rope(arm):
    bpy.data.objects.remove(bpy.data.objects["Corin_Belt"], do_unlink=True)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    for k, dz in enumerate((0.011, -0.010)):
        tube(bm, uvl, [on_skirt(ZROPE + dz + 0.004 * math.sin(3 * a + k), a, 0.007) for a in (2 * math.pi * i / 40 for i in range(40))], 0.0105, 6, "belt", close=True)
    a0 = math.radians(-34)                                                                  # the knot, at his right front
    c = on_skirt(ZROPE - 0.004, a0, 0.020)
    ax = Vector((math.cos(a0), math.sin(a0), 0))
    nrm = Vector((math.sin(a0), -math.cos(a0), 0))
    tube(bm, uvl, [c + ax * (0.020 * math.cos(t)) + Vector((0, 0, 0.021 * math.sin(t))) + nrm * (0.006 * math.sin(2 * t)) for t in (2 * math.pi * i / 10 for i in range(10))], 0.0105, 6, "belt", close=True)
    tube(bm, uvl, [c + Vector((0, 0, 0.026)) - nrm * 0.006, c + nrm * 0.010 + Vector((0, 0, 0.008)), c + nrm * 0.010 - Vector((0, 0, 0.010)), c - Vector((0, 0, 0.028)) - nrm * 0.004], 0.0110, 6, "belt")
    for side, L in ((-1, 0.235), (1, 0.175)):                                               # two ends, hanging, frayed
        path = []
        for i in range(11):
            t = i / 10
            z = c.z - 0.012 - L * t
            q = on_skirt(z, a0 + side * (0.05 + 0.10 * t) + 0.02 * math.sin(6 * t), 0.024 + 0.016 * t)
            path.append(q)
        tube(bm, uvl, path, lambda t: 0.0085 if t < 0.86 else 0.0085 + 0.007 * (t - 0.86) / 0.14, 6, "belt")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_object("Corin_Rope", bm)
    C.set_weights(o, lambda i, p: {"pelvis": 0.65, "spine_01": 0.35} if p.z > ZROPE - 0.045 else {"pelvis": 0.80, "thigh_r": 0.20 * min(1, (ZROPE - 0.045 - p.z) / 0.12), "spine_01": 0.08})
    return bind(o, arm)


def pouch(arm):
    if "Corin_Satchel" in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects["Corin_Satchel"], do_unlink=True)
    a0 = math.radians(-66)
    top, W, HT, D = ZROPE - 0.030, 0.105, 0.120, 0.046
    base = on_skirt(top - HT * 0.75, a0, 0.018)
    base.z = top
    ax, nrm = Vector((math.cos(a0), math.sin(a0), 0)), Vector((math.sin(a0), -math.cos(a0), 0))
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    prof = [(0.0, 0.0), (0.02, 0.55), (0.12, 0.85), (0.42, 1.0), (0.46, 0.86), (0.72, 1.0), (0.92, 0.80), (1.0, 0.30)]        # down the front: the flap, its lip, the belly
    nx = 8
    front, back = [], []
    for v, d in prof:
        rf, rb = [], []
        for i in range(nx + 1):
            s = i / nx * 2 - 1
            e = 1 - abs(s) ** 4
            wide = W / 2 * (0.90 + 0.12 * math.sin(math.pi * min(1, v * 1.05))) * (1 - 0.18 * max(0, v - 0.85) / 0.15)
            z = -HT * v - (0.010 * (1 - s * s) if 0.40 < v < 0.5 else 0) + (0.012 * abs(s) ** 3 if v > 0.9 else 0)
            rf.append(base + ax * (s * wide) + Vector((0, 0, z)) + nrm * (D * d * (0.25 + 0.75 * e)))
            rb.append(base + ax * (s * wide) + Vector((0, 0, z)))
        front.append(rf)
        back.append(rb)

    def grid(rows, flip, uv):
        V = [[bm.verts.new(p) for p in r] for r in rows]
        for j in range(len(rows) - 1):
            for i in range(len(rows[0]) - 1):
                q = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)]
                f = bm.faces.new([V[a][b] for a, b in (q[::-1] if flip else q)])
                for l, (a, b) in zip(f.loops, q[::-1] if flip else q):
                    l[uvl].uv = C.tile_uv("paper", *uv(a, b))
    vv = [1 - p[0] for p in prof]
    grid(front, False, lambda a, b: (b / nx, vv[a]))
    grid(back, True, lambda a, b: (b / nx, 0.12 + 0.2 * vv[a]))
    for i in (0, nx):
        grid([[front[a][i] for a in range(len(prof))], [back[a][i] for a in range(len(prof))]], i == 0, lambda a, b: (0.1 + 0.1 * a, vv[b]))
    for a in (0, len(prof) - 1):
        grid([front[a], back[a]], a != 0, lambda q, b: (b / nx, 0.9 if q else 0.8))
    for s in (-0.6, 0.6):                                                                   # two leather loops over the rope
        q = base + ax * (s * W / 2)
        P0 = [q + nrm * 0.022 + Vector((0, 0, -0.020)), q + nrm * 0.020 + Vector((0, 0, 0.030)), q + nrm * 0.004 + Vector((0, 0, 0.056)), q - nrm * 0.012 + Vector((0, 0, 0.045))]
        grid([[p - ax * 0.008 for p in P0], [p + ax * 0.008 for p in P0]], True, lambda a, b: (0.4 + 0.1 * a, 0.75 + 0.05 * b))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_object("Corin_Pouch", bm)
    C.set_weights(o, lambda i, p: {"pelvis": 0.85, "thigh_r": 0.15})
    return bind(o, arm)


def loosen_breeches():
    """Baggy above the gather below the knee."""
    o = bpy.data.objects["Corin_Breeches"]
    M, Mi = o.matrix_world, o.matrix_world.inverted()
    for v in o.data.vertices:
        p = M @ v.co
        k = max(0.0, min(1.0, (p.z - 0.445) / 0.05)) * max(0.0, min(1.0, (0.86 - p.z) / 0.16))
        cx = math.copysign(0.105, p.x)
        d = Vector((p.x - cx, p.y - 0.045, 0))
        if d.length > 1e-4 and k > 0:
            fold = 1 + 0.35 * math.sin(math.atan2(d.y, d.x) * 5 + 7 * p.z)
            v.co = Mi @ (p + d.normalized() * 0.017 * k * fold)


# ------------------------------------------------------------------ hair, beard, staff
def strands(arm, s, name, weight):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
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


def build_hair(arm):
    head = bpy.data.objects["SuperHero_Male"]
    for o in list(bpy.data.objects):
        if o.name.startswith("Corin_Hair"):
            bpy.data.objects.remove(o, do_unlink=True)

    def w(i, p):
        t = min(1.0, max(0.0, (1.64 - p.z) / 0.09))
        return {"Head": 1 - 0.55 * t, "neck_01": 0.55 * t}
    strands(arm, H.hair(head, R.surface_bvh(["Corin_Hood"])), "Corin_LocksTop", w)
    strands(arm, H.beard(head), "Corin_LocksChin", lambda i, p: {"Head": 1.0})


def staff():
    """An old branch: a little crooked, thick where twigs came off, the top a worn knob level with the top of his head. The grip is at the origin."""
    old = bpy.data.objects["staff"]
    lo, hi, N, S = -0.90, 0.905, 34, 9
    knots = [(-0.62, 0.007, 0.4), (-0.33, 0.006, 2.6), (0.17, 0.008, 4.4), (0.41, 0.006, 1.0), (0.62, 0.011, 3.0), (0.77, 0.008, 5.2)]
    V, UV, F = [], [], []
    for i in range(N + 1):
        t = i / N
        z = lo + (hi - lo) * t
        free = min(1.0, max(0.0, (abs(z) - 0.09) / 0.25))
        cx, cy = 0.012 * free * math.sin(4.1 * z + 0.5), 0.010 * free * math.sin(5.3 * z + 2.0)
        for k in range(S + 1):
            a = 2 * math.pi * k / S
            r = 0.0130 + 0.0035 * t + 0.0010 * math.sin(3 * a + 9 * z)
            for kz, kr, ka in knots:
                r += kr * math.exp(-((z - kz) / 0.022) ** 2) * (0.35 + 0.65 * max(0.0, math.cos(a - ka)))
            r += 0.010 * math.exp(-((z - (hi - 0.035)) / 0.030) ** 2)
            if i in (0, N):
                r *= 0.55
            V.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
            UV.append(C.tile_uv("staff", 0.1 + 0.8 * k / S, 0.05 + 0.9 * t))
    for i in range(N):
        for k in range(S):
            a = i * (S + 1) + k
            F.append((a, a + 1, a + S + 2, a + S + 1))
    F += [tuple(range(S))[::-1], tuple(N * (S + 1) + k for k in range(S))]
    me = bpy.data.meshes.new("staff")
    me.from_pydata(V, [], F)
    lay = me.uv_layers.new(name="UVMap")
    for l in me.loops:
        lay.data[l.index].uv = UV[l.vertex_index]
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(old.data.materials[0])
    old.data = me
    print("PIECE staff", R.tri_count(old))


# ------------------------------------------------------------------ the hook's own steps
old_reuv, old_solids = R.reuv, VK.solids


def reuv(o, kind):
    if kind != "boots":
        return old_reuv(o, kind)
    M = o.matrix_world

    def fn(f):
        c = M @ f.calc_center_median()
        wrap = c.z > 0.185
        a0 = 0.25 if (M.to_3x3() @ f.normal).y < 0 else 0.75
        out = []
        for l in f.loops:
            p = M @ l.vert.co
            x = p.x - math.copysign(0.115, p.x)
            out.append((a0 + x * 1.9 + (p.y - 0.05) * (0.25 if not wrap else 0.0), (p.z - 0.17) / 0.31 * 0.9 + 0.05 if wrap else p.z / 0.19 * 0.9 + 0.05))
        return ("wrap" if wrap else "boot"), out
    C.set_uvs(o, fn)


def solids(M, HJ):
    """the cloak also keeps clear of the tunic's skirt"""
    out = old_solids(M, HJ)
    for s in "lr":
        t, k = HJ["thigh_" + s], HJ["calf_" + s]
        out.append(np.concatenate([t, t + (k - t) * 0.92, [0.135, 0.150]]))
    c = M["pelvis"] @ np.array([0, 0.05, 1.00, 1.0])
    d = M["pelvis"] @ np.array([0, 0.05, 0.84, 1.0])
    out.append(np.concatenate([c[:3], d[:3], [0.175, 0.180]]))
    return out


def clothes(ref):
    """in the satchel's place in R.hook: everything that is Mentor's alone"""
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    rope(arm)
    pouch(arm)
    staff()


def hook(arm):
    brown_hands()
    loosen_breeches()
    skirt(arm)
    R0_hook(arm)


def rename(path):
    """The figure's own names in the file (the borrowed build calls everything Corin)."""
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n].decode().replace("Corin_", "Mentor_").replace("corin_", "mentor_").replace("villager_", "mentor_"))
    t = json.dumps(j, separators=(",", ":")).encode()
    t += b" " * (-len(t) % 4)
    rest = b[20 + n:]
    open(path, "wb").write(b"glTF" + struct.pack("<II", 2, 20 + len(t) + len(rest)) + struct.pack("<I", len(t)) + b"JSON" + t + rest)


R0_hook = R.hook
R.reuv, VK.solids = reuv, solids
R.rebuild_satchel, R.build_locks = clothes, build_hair
VR.paint_locks = H.paint_locks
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
    print("MENTOR_OUT", C.OUT, os.path.getsize(C.OUT), "bytes")


main()
