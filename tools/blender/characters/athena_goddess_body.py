"""Athena herself: the bare parts of her body. The outfits have no bare arms, legs or feet, so they are made here.

Chest, shoulders and arms: the ranger woman's jacket and tight sleeves are fused into one skin by a voxel remesh (with plugs for the neck and wrists), smoothed until the straps are gone,
and cut down. Legs and feet: rings lofted round the leg's own bones. Weights come from the garments the shapes were made from, so everything bends as the pack's body bends.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

FX = 0.1114                                                                     # the leg bones' x in the bind pose
SOLE = 0.014


def pts(o):
    return np.array([o.matrix_world @ v.co for v in o.data.vertices])


def new_mesh(name, V, F):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], F)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = True
    return o


def ring_loft(rings, caps=True):
    """rings: (R, K, 3) -> verts, faces (quads), ends closed"""
    R, K = rings.shape[:2]
    F = []
    for j in range(R - 1):
        for i in range(K):
            k = (i + 1) % K
            F.append((j * K + i, j * K + k, (j + 1) * K + k, (j + 1) * K + i))
    if caps:
        F += [tuple(range(K))[::-1], tuple((R - 1) * K + i for i in range(K))]
    return rings.reshape(-1, 3), F


def cut_copy(o, keep):
    """a copy in world space with only the faces whose middle passes keep(p), holes closed"""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0004)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(o.name + "_cut")
    bm.to_mesh(me)
    bm.free()
    c = bpy.data.objects.new(o.name + "_cut", me)
    bpy.context.scene.collection.objects.link(c)
    return c


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    return o


def apply(o, kind, **kw):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new("m", kind)
    for k, v in kw.items():
        setattr(m, k, v)
    bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
    bpy.ops.object.modifier_apply(modifier=m.name)


def bare_hands(arm):
    """The pack has bare hands and forearms on one body only, the peasant man's. They are borrowed and carried over bone by bone: each point keeps its place on its bones, the bones are
    hers, and the hand is brought down to a woman's size (narrower across than along)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath="assets/models/quaternius-universal-people/peasant-man.glb")
    got = [o for o in bpy.data.objects if o not in before]
    src = [o for o in got if o.name.startswith("Male_Peasant_Arms")][0]
    marm = [o for o in got if o.type == "ARMATURE"][0]
    k = [i for i, m in enumerate(src.data.materials) if "Regular" in m.name][0]
    mb = {b.name: (np.array(marm.matrix_world @ b.head_local), np.array(marm.matrix_world @ b.tail_local)) for b in marm.data.bones}
    wb = {b.name: (np.array(arm.matrix_world @ b.head_local), np.array(arm.matrix_world @ b.tail_local)) for b in arm.data.bones}
    names = {g.index: g.name for g in src.vertex_groups}
    me = src.data
    W, P = [], []
    for v in me.vertices:
        w = {names[g.group]: g.weight for g in v.groups if g.weight > 0.001 and names[g.group] in wb}
        t = sum(w.values()) or 1
        w = {a: b / t for a, b in w.items()}
        p = np.array(src.matrix_world @ v.co)
        q = np.zeros(3)
        for n, a in w.items():
            along = 0.93 if n.startswith(("hand", "lowerarm")) else 0.92
            across = 0.80 if n.startswith("lowerarm") else 0.84
            q += a * (wb[n][0] + (p - mb[n][0]) * [along, across, across])
        W.append(w)
        P.append(q)
    P = np.array(P)
    im = [n for n in me.materials[k].node_tree.nodes if n.type == "TEX_IMAGE"][0].image
    tw, th = im.size
    tex = np.empty(tw * th * 4, np.float32)
    im.pixels.foreach_get(tex)
    tex = tex.reshape(th, tw, 4)[:, :, :3]
    bm = bmesh.new()
    bm.from_mesh(me)
    for v in bm.verts:
        v.co = Vector(P[v.index])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != k or min(abs(v.co.x) for v in f.verts) < 0.585], context="FACES")
    dl = bm.verts.layers.deform.verify()
    keep = [(tuple(v.co), {names[g]: a for g, a in v[dl].items()}) for v in bm.verts]
    uvl = bm.loops.layers.uv.active
    uvs = [l[uvl].uv[:] for f in bm.faces for l in f.loops]
    bm.faces.ensure_lookup_table()
    o = new_mesh("Goddess_Hands", [c for c, _ in keep], [])
    bm.verts.index_update()
    bm.to_mesh(o.data)
    bm.free()
    for p in o.data.polygons:
        p.use_smooth = True
        p.material_index = 0
    o.data.materials.clear()
    o.vertex_groups.clear()
    for n in sorted({a for _, w in keep for a in w if a in wb}):
        o.vertex_groups.new(name=n)
    for i, (_, w) in enumerate(keep):
        for n, a in w.items():
            if a > 0.001 and n in wb:
                o.vertex_groups[n].add([i], a, "REPLACE")
    acts = [a for a in bpy.data.actions if a.users == 0 or a.name.split(".")[-1].isdigit()]
    for g in got:
        bpy.data.objects.remove(g)
    for a in acts:
        if a.name[-4:-3] == ".":
            bpy.data.actions.remove(a)
    print("HANDS", sum(len(p.vertices) - 2 for p in o.data.polygons), "uv", np.min(uvs, 0).round(3), np.max(uvs, 0).round(3), im.name)
    return o, tex


TORSO = [  # height, half width, front, back, centre y: her trunk with the jacket's cloth taken off
    (1.10, 0.120, 0.098, 0.085, 0.000), (1.17, 0.112, 0.100, 0.085, -0.002), (1.24, 0.124, 0.112, 0.095, 0.000), (1.30, 0.138, 0.128, 0.105, 0.004), (1.345, 0.146, 0.126, 0.110, 0.010),
    (1.385, 0.146, 0.110, 0.108, 0.018), (1.42, 0.138, 0.096, 0.094, 0.028), (1.448, 0.118, 0.078, 0.076, 0.038), (1.468, 0.090, 0.060, 0.060, 0.046), (1.482, 0.070, 0.054, 0.058, 0.047),
    (1.500, 0.0600, 0.0490, 0.058, 0.044), (1.52, 0.0555, 0.0450, 0.057, 0.040), (1.548, 0.0500, 0.0400, 0.054, 0.034)]


def upper(sleeves, hands_pts):
    """chest, shoulders and arms as one skin"""
    A = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    V, F = ring_loft(np.stack([np.stack([rx * np.sign(np.sin(A)) * np.abs(np.sin(A)) ** 0.9, cy - np.where(np.cos(A) > 0, rf, rb) * np.cos(A), np.full_like(A, z)], 1) for z, rx, rf, rb, cy in TORSO]))
    parts = [new_mesh("trunk", V, F)]
    Q = pts(sleeves)
    B = np.linspace(0, 2 * math.pi, 24, endpoint=False)
    # each arm: rings from the collarbone's end, over the shoulder's cap, along the sleeve's own middle line, to the hand's first ring
    w = hands_pts[(hands_pts[:, 0] > 0) & (hands_pts[:, 0] < 0.612)]
    wc, wr = (w.min(0) + w.max(0)) / 2, (w.max(0) - w.min(0)) / 2
    print("WRIST centre", wc.round(3), "half", wr.round(3))
    ARM = [(0.085, 0.048, 1.425, 0.040, 0.034), (0.120, 0.052, 1.424, 0.050, 0.045), (0.150, 0.055, 1.421, 0.0530, 0.0520), (0.180, 0.056, 1.419, 0.0500, 0.0530), (0.215, 0.056, 1.415, 0.0440, 0.0490), (0.255, 0.054, 1.412, 0.0405, 0.0450),
           (0.300, 0.053, 1.412, 0.0385, 0.0420), (0.345, 0.055, 1.415, 0.0365, 0.0390), (0.385, 0.057, 1.417, 0.0365, 0.0370), (0.420, 0.056, 1.417, 0.0395, 0.0380), (0.455, 0.055, 1.415, 0.0395, 0.0380), (0.500, 0.054, 1.414, 0.0355, 0.0345), (0.550, 0.053, 1.415, 0.0300, 0.0285)]
    for s in (1, -1):
        rr = []
        for x, y, z, ry, rz in ARM + [(0.590, wc[1], wc[2], wr[1] * 0.99, wr[2] * 0.99), (0.606, wc[1], wc[2], wr[1] * 0.97, wr[2] * 0.97), (0.626, wc[1], wc[2], wr[1] * 0.95, wr[2] * 0.93)]:
            rr.append(np.stack([np.full_like(B, s * x), y + ry * np.cos(B), z + s * rz * np.sin(B)], 1))
        V, F = ring_loft(np.stack(rr))
        parts.append(new_mesh("arm", V, F))
        # the shoulder's cap and the muscle down to the arm; the fold in front of the armpit
        for (cx, cy, cz), (a, b, c) in (((0.135, 0.050, 1.418), (0.062, 0.058, 0.050)), ((0.110, -0.010, 1.385), (0.060, 0.060, 0.045)), ((0.105, 0.085, 1.385), (0.060, 0.045, 0.055))):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, location=(0, 0, 0))
            e = bpy.context.view_layer.objects.active
            e.data.transform(__import__("mathutils").Matrix.LocRotScale(Vector((s * cx, cy, cz)), None, Vector((a, b, c))))
            parts.append(e)
    # the collarbones and the two cords of the neck, slight
    for s in (1, -1):
        for a, b, r0, r1 in (((0.012, -0.022, 1.449), (0.125, 0.020, 1.452), 0.0085, 0.0075), ((0.010, -0.012, 1.455), (0.047, 0.045, 1.535), 0.0085, 0.0085)):
            a, b = np.array(a) * [s, 1, 1], np.array(b) * [s, 1, 1]
            d = (b - a) / np.linalg.norm(b - a)
            u = np.cross(d, [0, 0, 1.0]); u /= np.linalg.norm(u)
            v = np.cross(d, u)
            K = np.linspace(0, 2 * math.pi, 8, endpoint=False)
            V, F = ring_loft(np.stack([p + r * (np.cos(K)[:, None] * u + np.sin(K)[:, None] * v) for p, r in ((a, r0), ((a + b) / 2, r0), (b, r1))]))
            parts.append(new_mesh("cord", V, F))
    for o in parts:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(o.data)
        bm.free()
    o = join(parts, "Goddess_Upper")
    apply(o, "REMESH", mode="VOXEL", voxel_size=0.0055)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for _ in range(14):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if 0.0 < abs(v.co.x) < 0.585 and v.co.z < 1.53], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    for v in bm.verts:                                                           # what the smoothing shrank
        if abs(v.co.x) < 0.585 and v.co.z < 1.53:
            v.co += v.normal * 0.0012
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.calc_center_median().z < 1.23 and abs(f.calc_center_median().x) < 0.2) or abs(f.calc_center_median().x) > 0.621 or f.calc_center_median().z > 1.542], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def leg_centre(z):
    y = np.interp(z, [0.0, 0.07, 0.20, 0.36, 0.50, 0.55, 0.70, 0.90], [0.080, 0.079, 0.072, 0.066, 0.046, 0.040, 0.040, 0.050])
    x = np.interp(z, [0.0, 0.07, 0.36, 0.55, 0.75, 0.95], [0.1114, 0.1114, 0.112, 0.1114, 0.105, 0.100])
    return x, y


LEG = [  # height, half width, front, back
    (0.052, 0.0300, 0.036, 0.040), (0.075, 0.0320, 0.036, 0.041), (0.095, 0.0315, 0.034, 0.038), (0.120, 0.0290, 0.033, 0.036), (0.155, 0.0290, 0.033, 0.036), (0.200, 0.0335, 0.036, 0.041), (0.250, 0.0415, 0.040, 0.050),
    (0.300, 0.0490, 0.043, 0.059), (0.345, 0.0530, 0.044, 0.063), (0.390, 0.0530, 0.044, 0.060), (0.430, 0.0500, 0.045, 0.053), (0.465, 0.0480, 0.048, 0.047), (0.500, 0.0490, 0.054, 0.044),
    (0.530, 0.0515, 0.059, 0.045), (0.560, 0.0530, 0.058, 0.048), (0.590, 0.0545, 0.056, 0.053), (0.640, 0.0590, 0.061, 0.058), (0.700, 0.0660, 0.069, 0.064), (0.770, 0.0735, 0.077, 0.071), (0.840, 0.0800, 0.083, 0.078), (0.900, 0.0830, 0.086, 0.082), (0.950, 0.0850, 0.088, 0.088), (1.000, 0.0760, 0.080, 0.084)]
KL = 16


def leg_ring(z, side, grow=0.0, n=KL, th=None):
    zs = [a[0] for a in LEG]
    hw, fr, bk = (float(np.interp(z, zs, [a[k] for a in LEG])) for k in (1, 2, 3))
    A = np.linspace(0, 2 * math.pi, n, endpoint=False) if th is None else th
    cx, cy = leg_centre(z)
    c, s = np.cos(A), np.sin(A)
    r = np.where(c > 0, fr, bk)
    x, y = hw * s, -r * c
    shin = math.exp(-((z - 0.27) / 0.12) ** 2)                                  # the shin's edge; the kneecap's flat; two heads of the calf
    y = y - 0.004 * shin * np.exp(-(A * (A < math.pi) + (A - 2 * math.pi) * (A >= math.pi)) ** 2 / 0.12)
    calf = math.exp(-((z - 0.345) / 0.07) ** 2)
    x = x + 0.004 * calf * np.sign(s) * (c < 0) * np.abs(s) * np.where(s > 0, 1.0, 1.6)
    g = 1 + grow / np.maximum(np.hypot(x, y), 1e-6)
    return np.stack([side * (cx + x * g), cy + y * g, np.full_like(x, z)], 1)


FOOT = [  # y, half width inner, outer, top, bottom (over the sole), x shift
    (0.133, 0.010, 0.010, 0.036, 0.012, 0.0), (0.127, 0.022, 0.022, 0.052, 0.004, 0.0), (0.112, 0.030, 0.030, 0.074, 0.000, 0.0), (0.090, 0.0325, 0.0325, 0.090, 0.000, 0.0), (0.060, 0.032, 0.033, 0.094, 0.000, 0.0), (0.035, 0.031, 0.034, 0.087, 0.001, 0.001),
    (0.010, 0.031, 0.036, 0.073, 0.002, 0.002), (-0.020, 0.034, 0.040, 0.059, 0.001, 0.002), (-0.050, 0.040, 0.045, 0.047, 0.000, 0.002), (-0.075, 0.043, 0.047, 0.037, 0.000, 0.002), (-0.092, 0.042, 0.044, 0.030, 0.001, 0.002), (-0.103, 0.038, 0.040, 0.022, 0.004, 0.002)]
KF = 14


def foot_ring(y, side, grow=0.0, n=KF, th=None):
    ys = [a[0] for a in FOOT][::-1]
    wi, wo, top, bot, dx = (float(np.interp(y, ys, [a[k] for a in FOOT][::-1])) for k in (1, 2, 3, 4, 5))
    A = np.linspace(0, 2 * math.pi, n, endpoint=False) if th is None else th      # 0 on top, a quarter turn = the outer side
    c, s = np.cos(A), np.sin(A)
    h, m = (top - bot) / 2, (top + bot) / 2
    q = 0.72                                                                     # a rounded box: the sole is flat, the instep a ridge a little inside the middle
    px = np.sign(s) * np.abs(s) ** (1.0 if y > 0 else 0.85) * np.where(s > 0, wo, wi)
    pz = np.where(c > 0, np.abs(c) ** 1.15, -np.abs(c) ** q)
    px = px - 0.006 * np.maximum(c, 0) * (y < 0.05)
    x, z = px, m + h * pz
    if grow:
        d = np.stack([x, (z - m)], 1)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
        x, z = x + d[:, 0] * grow, z + d[:, 1] * grow
    return np.stack([side * (FX + dx + x), np.full_like(x, y), SOLE + np.maximum(z, 0.0005)], 1)


TOES = [(-0.026, 0.0120, -0.139, -0.089), (-0.0055, 0.0088, -0.141, -0.092), (0.0110, 0.0082, -0.134, -0.090), (0.0262, 0.0078, -0.125, -0.086), (0.0400, 0.0076, -0.112, -0.078)]  # x from the foot's line (- inside), radius, tip y, root y


def lower(side):
    """one leg and foot: (name, verts, faces, tag per vertex)"""
    V, F, T = [], [], []

    def add(v, f, tag):
        b = sum(len(q) for q in V)
        V.append(np.asarray(v, float))
        F.extend(tuple(b + i for i in q) for q in f)
        T.extend([tag] * len(v))
    v, f = ring_loft(np.stack([leg_ring(z, 1) for z, *_ in LEG]), caps=False)
    add(v, f, "leg")
    v, f = ring_loft(np.stack([foot_ring(y, 1) for y, *_ in FOOT]))
    add(v, [q[::-1] for q in f], "foot")
    A = np.linspace(0, 2 * math.pi, 7, endpoint=False)
    for dx, r, tip, root in TOES:
        L = root - tip
        rr = []
        for t, k, dz in ((0.0, 1.00, 0.006), (0.38, 0.90, 0.0045), (0.62, 1.02, 0.0015), (0.86, 0.90, 0.0), (0.97, 0.55, -0.001)):
            rr.append(np.stack([FX + dx * (1 - 0.06 * t) + r * k * np.sin(A), np.full_like(A, root - L * t), SOLE + np.maximum(0.0005, r * 0.98 + dz + r * 0.95 * k * np.cos(A))], 1))
        v, f = ring_loft(np.stack(rr))
        add(v, [q[::-1] for q in f], "toe")
    P = np.concatenate(V)
    if side < 0:
        P[:, 0] *= -1
        F = [q[::-1] for q in F]
    return P, F, T


def leg_weights(p, side, tag):
    s = "l" if side > 0 else "r"
    z, y = p[2], p[1]
    if tag in ("foot", "toe"):
        b = min(1.0, max(0.0, (-0.045 - y) / 0.034))
        up = 0.35 * min(1.0, max(0.0, (z - 0.085) / 0.03))
        return {"ball_" + s: b, "foot_" + s: (1 - b) * (1 - up), "calf_" + s: (1 - b) * up}
    k = min(1.0, max(0.0, (z - 0.470) / 0.130))                                  # the knee's bend over 13 cm
    k = k * k * (3 - 2 * k)
    a = min(1.0, max(0.0, (0.118 - z) / 0.066))
    a = a * a * (3 - 2 * a)
    h = min(1.0, max(0.0, (z - 0.84) / 0.12)) * 0.4
    return {"thigh_" + s: k * (1 - h), "pelvis": k * h, "calf_" + s: (1 - k) * (1 - a), "foot_" + s: (1 - k) * a}


# ------------------------------------------------------------------ the sandals
def band(rings_in, rings_out, closed=True):
    """a strap with a flat outside and two edges: ring at the skin low, outside low, outside high, skin high"""
    G = np.stack([rings_in[0], rings_out[0], rings_out[1], rings_in[1]])
    R, K = G.shape[:2]
    F = []
    for j in range(R - 1):
        for i in range(K if closed else K - 1):
            k = (i + 1) % K
            F.append((j * K + i, j * K + k, (j + 1) * K + k, (j + 1) * K + i))
    return G.reshape(-1, 3), F


def sandal(side):
    """sole, two toe straps, a crossing over the instep, a heel cup's strap and three turns round the ankle. -> verts, faces, uv place (a along, b across, part), tag"""
    V, F, UV, T = [], [], [], []

    def add(v, f, uv, tag):
        b = sum(len(q) for q in V)
        V.append(np.asarray(v, float))
        F.extend(tuple(b + i for i in q) for q in f)
        UV.extend(uv)
        T.extend([tag] * len(v))
    # the sole: an outline a little outside the foot's
    out = []
    ys = [0.141, 0.134, 0.112, 0.080, 0.040, 0.0, -0.040, -0.080, -0.110, -0.134, -0.147]
    wi = [0.012, 0.024, 0.035, 0.037, 0.035, 0.034, 0.040, 0.048, 0.046, 0.038, 0.016]
    wo = [0.012, 0.024, 0.035, 0.038, 0.037, 0.039, 0.046, 0.053, 0.050, 0.032, 0.002]
    out = [(o, y) for y, o in zip(ys, wo)] + [(-i, y) for y, i in list(zip(ys, wi))[::-1]]
    K = len(out)
    rr = []
    for z, g in ((0.0, 0.97), (0.0015, 1.0), (SOLE - 0.002, 1.0), (SOLE, 0.985)):
        rr.append(np.array([[FX + 0.001 + x * g, y * g, z] for x, y in out]))
    v, f = ring_loft(np.stack(rr))
    add(v, [q[::-1] for q in f], [(0.5 + (p[0] - FX) * 6, 0.5 + p[1] * 3, "sole") for p in v], "sole")
    A = np.linspace(0, 2 * math.pi, 16, endpoint=False)

    def strap(centre, w, off=0.0035):
        """centre: ring of points on the skin (K,3) and the outward and lengthways directions come from the two neighbours handed in"""
        (a, a2), (b, b2) = centre
        v, f = band((a, b), (a2, b2))
        K = len(a)
        uv = [(i / K * 1.0, (0.1, 0.25, 0.75, 0.9)[j], "strap") for j in range(4) for i in range(K)]
        return v, f, uv
    for y, w in ((-0.079, 0.012), (-0.030, 0.012)):                              # across the toes' root and the instep's start
        v, f, uv = strap(((foot_ring(y + w / 2, 1, 0.0, 16, A), foot_ring(y + w / 2, 1, 0.0038, 16, A)), (foot_ring(y - w / 2, 1, 0.0, 16, A), foot_ring(y - w / 2, 1, 0.0038, 16, A))), w)
        add(v, f, uv, "foot")
    # two straps that cross on the instep: rings whose y slides from side to side
    for sg in (1, -1):
        rows = []
        for dy, g in ((0.006, 0.0002), (0.006, 0.0044 + 0.0008 * sg), (-0.006, 0.0044 + 0.0008 * sg), (-0.006, 0.0002)):
            ring = np.array([foot_ring(0.004 + sg * 0.034 * math.sin(a) + dy, 1, g, 1, np.array([a]))[0] for a in A])
            rows.append(ring)
        v, f = band((rows[0], rows[3]), (rows[1], rows[2]))
        add(v, f, [(i / 16, (0.1, 0.25, 0.75, 0.9)[j], "strap") for j in range(4) for i in range(16)], "foot")
    # the heel strap and the turns above the ankle
    for z, dz, tilt in ((0.066, 0.012, 0.016), (0.112, 0.010, 0.004), (0.127, 0.010, -0.004), (0.142, 0.010, 0.003)):
        rows = []
        for h, g in ((-dz / 2, 0.0), (-dz / 2, 0.0040), (dz / 2, 0.0040), (dz / 2, 0.0)):
            ring = np.array([leg_ring(z + tilt * math.cos(a) + h, 1, g, 1, np.array([a]))[0] for a in A])
            rows.append(ring)
        v, f = band((rows[0], rows[3]), (rows[1], rows[2]))
        add(v, [q[::-1] for q in f], [(i / 16, (0.1, 0.25, 0.75, 0.9)[j], "strap") for j in range(4) for i in range(16)], "leg")
    # a small knot at the front of the top turn, its ends hanging
    P = np.concatenate(V)
    if side < 0:
        P[:, 0] *= -1
        F = [q[::-1] for q in F]
    return P, F, UV, T
