"""Penelope (CHR-16), dressed for the loom: built on the pack's woman (`ranger-woman`), of whom only the bones, the seven movements and the head are kept.

    python tools/blender/bpy_run.py tools/blender/characters/build_penelope.py -- [--out file.glb] [--plain]      (--plain: without the baked shade, quicker)

Look sheet and spec: docs/art/sheets/character-penelope.md. Her bare arms and hands are Athena's (athena_goddess_body.py); her gown, apron and shawl hang in penelope_cloth.py, her hair and
the lines of her face are in penelope_hair.py, the paint in penelope_paint.py. She carries nothing.
"""
import inspect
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
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import athena_goddess_body as B  # noqa: E402
import athena_goddess_cloth as K  # noqa: E402
import athena_goddess_hair as AH  # noqa: E402
import athena_goddess_paint as AP  # noqa: E402
import build_corin_vale as C  # noqa: E402
import penelope_cloth as Q  # noqa: E402
import penelope_hair as H  # noqa: E402
import penelope_paint as P  # noqa: E402  (lays out AP.TILES for her)
import villager_cloak as VK  # noqa: E402


def borrow(name, cut):
    """another figure's script as a module, without running it"""
    src = open(os.path.join(HERE, name)).read()
    assert src.rstrip().endswith("\nmain()"), name + " has moved on"
    m = types.ModuleType(name[:-3] + "_parts")
    m.__file__ = os.path.join(HERE, name)
    sys.modules[m.__name__] = m
    exec(compile(src.rstrip()[:-len("main()")], m.__file__, "exec"), m.__dict__)
    return m


A = borrow("build_athena_goddess.py", None)
SRC = "assets/models/quaternius-universal-people/ranger-woman.glb"
OUT = "tools/blender/characters/staged/penelope.glb"
TMP = os.path.join(os.environ.get("TEMP", "/tmp"), "penelope")
os.makedirs(TMP, exist_ok=True)
D = lambda n: bpy.data.objects[n]
TAU = 2 * math.pi
tubes, tris = A.tubes, A.tris


def mix_weights(o):
    names = {g.index: g.name for g in o.vertex_groups}
    return [{names[g.group]: g.weight for g in v.groups} for v in o.data.vertices]


def grid(name, G, fn, close=False, flip=False):
    """G (rows, cols, 3); fn(row 0 to 1, col 0 to 1) -> uv"""
    G = np.asarray(G, float)
    R, M = G.shape[:2]
    F = [(j * M + i, j * M + i + 1, (j + 1) * M + i + 1, (j + 1) * M + i) for j in range(R - 1) for i in range(M - 1)]
    o = B.new_mesh(name, G.reshape(-1, 3), [f[::-1] for f in F] if flip else F)
    lay = o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops:
        j, i = divmod(l.vertex_index, M)
        lay.data[l.index].uv = fn(j / (R - 1), i / (M - 1))
    return o


def grid_weights(o, W, bones):
    W = K.four(np.asarray(W))
    C.set_weights(o, lambda i, p: {b: float(w) for b, w in zip(bones, W[i]) if w > 1e-3})


# ------------------------------------------------------------------ the gown's top
NECK = (0.0, 0.034, 0.076, 0.116, 0.072)                                         # the neckline seen from above: middle x, y; half width, front, back


def in_neck(x, y, k=1.0):
    cx, cy, a, f, b = NECK
    return ((x - cx) / (a * k)) ** 2 + ((y - cy) / ((f if y < cy else b) * k)) ** 2 < 1


def whole_upper(sleeves, hands_pts):
    """Athena's one skin of trunk and arms, cut lower: down to the waist"""
    src = inspect.getsource(B.upper)
    assert src.count("z < 1.23") == 1
    ns = dict(B.__dict__)
    exec(src.replace("z < 1.23", "z < 1.085"), ns)
    return ns["upper"](sleeves, hands_pts)


def gown_top(up, ref):
    """bodice and sleeves in one: her own skin let out, looser at the waist and toward the elbow, gathered and creased, so that it bends exactly where she bends"""
    o = up.copy()
    o.data = up.data.copy()
    o.name = o.data.name = "Penelope_Gown"
    bpy.context.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    co = {}
    for v in bm.verts:
        x, y, z = v.co
        ax = abs(x)
        arm = min(1.0, max(0.0, (ax - 0.150) / 0.06))
        body = np.interp(z, [1.085, 1.110, 1.150, 1.200, 1.260, 1.330, 1.420, 1.50], [0.007, 0.012, 0.020, 0.018, 0.012, 0.009, 0.005, 0.005])
        sl = np.interp(ax, [0.150, 0.200, 0.260, 0.330, 0.380, 0.42], [0.009, 0.013, 0.018, 0.023, 0.024, 0.014])
        off = body * (1 - arm) + sl * arm
        th = math.atan2(x, -(y - 0.01))
        g = math.exp(-((z - 1.115) / 0.055) ** 2) * (1 - arm)
        off += 0.0050 * g * (abs(math.cos(th * 13)) ** 0.8 - 0.4)                # gathers above the waist
        pa = math.atan2(z - 1.417, y - 0.056)
        deep = min(1.0, max(0.0, (ax - 0.19) / 0.10))
        off += arm * deep * 0.0055 * math.sin(ax * 150 + 2.2 * math.sin(pa + 0.6) + (1.3 if x > 0 else 0))      # the sleeve pushed up in creases
        off += arm * (1 - deep) * 0.0030 * math.sin(ax * 70 + 3 * pa)
        co[v] = v.co + v.normal * off
    for v, p in co.items():
        v.co = p
    for _ in range(3):
        bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    gone = [f for f in bm.faces if abs(f.calc_center_median().x) > 0.410 or f.calc_center_median().z < 1.092 or (f.calc_center_median().z > 1.38 and in_neck(f.calc_center_median().x, f.calc_center_median().y))]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    B.apply(o, "DECIMATE", ratio=3600 / (2 * len(o.data.polygons)))
    for p in o.data.polygons:
        p.use_smooth = True
    o.vertex_groups.clear()
    C.transfer_weights(o, ref, 3)

    def uv(p, q):
        c = sum(q, Vector()) / len(q)
        if abs(c.x) > 0.175:                                                     # a sleeve: along it, and round it in two halves
            back = c.y > 0.056
            return [P.at("gown", (abs(v.x) - 0.15) * 1.5 + (0.5 if back else 0), 0.02 + 0.45 * (v.z - 1.33) / 0.17, 0.5) for v in q]
        back = c.y > 0.02
        return [P.at("gown", 0.25 + v.x * 1.30 + (0.5 if back else 0), 0.50 + (v.z - 1.08) * 1.15, 0.5) for v in q]
    A.uvs(o, uv)
    return o


def ruffle(bv, ref_w):
    """a narrow cream frill round the neck of the shift, in ripples"""
    M = 41                                                                       # only as far as the shawl leaves open: beyond that it would come through
    th = np.linspace(-1.35, 1.35, M)
    cx, cy, a, f, b = NECK
    rows = []
    for k, up, rip in ((1.10, 0.000, 0.0), (1.06, 0.0045, 0.0012), (0.98, 0.0075, 0.0030), (0.89, 0.0060, 0.0045), (0.86, 0.0010, 0.0030)):
        p, sink = [], []
        for i, t in enumerate(th):
            x, y = cx + a * k * math.sin(t), cy - (f if math.cos(t) > 0 else b) * k * math.cos(t)
            h = bv.ray_cast(Vector((x, y, 1.62)), Vector((0, 0, -1)))[0]
            p.append((x, y, (h.z if h else 1.44)))
            sink.append(np.interp(abs(x), [0.040, 0.058], [0, 1]))
        p = np.array(p)
        for _ in range(2):
            p[1:-1, 2] = (p[:-2, 2] + 2 * p[1:-1, 2] + p[2:, 2]) / 4
        w = np.sin(th * 24) + 0.4 * np.sin(th * 11 + 1)
        p[:, 2] += (up + rip * w) * (1 - np.array(sink)) - 0.004 * np.array(sink)
        rows.append(p)
    o = grid("Penelope_Ruffle", rows, lambda j, i: P.at("cuff", 0.6 * i, 0.2 + 0.6 * j), flip=True)
    C.transfer_weights(o, ref_w, 1)
    return o


def cuffs(ref_w):
    """the shift's sleeves rolled over the gown's at the elbow, three thick turns"""
    out = []
    M = 25
    prof = [(0.374, 0.050), (0.372, 0.0605), (0.378, 0.0665), (0.390, 0.0685), (0.399, 0.0640), (0.404, 0.0680), (0.414, 0.0710), (0.425, 0.0670), (0.430, 0.0660), (0.440, 0.0680), (0.450, 0.0640), (0.456, 0.0550), (0.452, 0.0440), (0.440, 0.0385)]
    a = np.linspace(0, TAU, M)
    for s in (1, -1):
        G = []
        for j, (x, r) in enumerate(prof):
            slant = 0.007 * np.sin(a + 0.8 + s) + 0.0035 * np.sin(2 * a + j * 0.35)
            rr = r * (1 + 0.035 * np.sin(3 * a + 1.3 * s + j * 0.5) + 0.02 * np.sin(5 * a + j)) if 0 < j < 12 else r + 0 * a
            G.append(np.stack([s * (x + slant), 0.057 + rr * 0.97 * np.cos(a), 1.417 + rr * np.sin(a)], 1))
            G[-1][-1] = G[-1][0]
        o = grid("Penelope_Cuff_%s" % ("l" if s > 0 else "r"), G, lambda j, i: P.at("cuff", i, j), flip=s > 0)
        C.transfer_weights(o, ref_w, 1)
        out.append(o)
    return out


# ------------------------------------------------------------------ feet
SHOE = [  # y, inner, outer, top, bottom, x shift: a low closed shoe
    (0.143, 0.012, 0.012, 0.050, 0.006, 0.0), (0.138, 0.024, 0.024, 0.066, 0.001, 0.0), (0.118, 0.035, 0.035, 0.080, 0.0, 0.0), (0.090, 0.0385, 0.0390, 0.082, 0.0, 0.0), (0.060, 0.0375, 0.0400, 0.080, 0.0, 0.0), (0.030, 0.0365, 0.0405, 0.078, 0.0, 0.001),
    (0.005, 0.0365, 0.0420, 0.074, 0.0, 0.002), (-0.025, 0.0400, 0.0455, 0.063, 0.0, 0.002), (-0.055, 0.0455, 0.0500, 0.052, 0.0, 0.002), (-0.085, 0.0480, 0.0510, 0.044, 0.0, 0.002), (-0.112, 0.0455, 0.0450, 0.038, 0.0, 0.0), (-0.134, 0.0370, 0.0330, 0.031, 0.002, -0.003),
    (-0.148, 0.0220, 0.0170, 0.022, 0.005, -0.006), (-0.153, 0.0080, 0.0050, 0.014, 0.008, -0.007)]


def shoes():
    out = []
    keep, sw = B.FOOT, B.SOLE
    B.FOOT = SHOE
    n = 14
    for s in (1, -1):
        V, F, U, T = [], [], [], []

        def add(v, f, uv, tag):
            b = len(V)
            V.extend(np.asarray(v).tolist())
            F.extend(tuple(b + i for i in q) for q in f)
            U.extend(uv)
            T.extend([tag] * len(v))
        ring = np.stack([B.foot_ring(y, 1, 0.0, n) for y, *_ in SHOE])
        v, f = B.ring_loft(ring)
        add(v, [q[::-1] for q in f], [(0.1 + 0.8 * abs(((i % n) / n * 2 + 1) % 2 - 1), 0.05 + 0.9 * (i // n) / (len(SHOE) - 1)) for i in range(len(v))], "foot")
        # the sole's edge, a little proud
        so = []
        ys = [q[0] for q in SHOE]
        line = [(q[2] + q[5] + 0.0035, q[0] + 0.003 * np.sign(q[0]) * (abs(q[0]) > 0.12)) for q in SHOE] + [(-q[1] + q[5] - 0.0035, q[0] + 0.003 * np.sign(q[0]) * (abs(q[0]) > 0.12)) for q in SHOE[::-1]]
        for z, g in ((0.0, 0.97), (0.002, 1.0), (0.0145, 1.0), (0.0165, 0.97)):
            so.append(np.array([[B.FX + x * g, y * g, z] for x, y in line]))
        v, f = B.ring_loft(np.stack(so))
        add(v, [q[::-1] for q in f], [(0.05 + 0.02 * (i % 7), 0.04 + 0.02 * (i // len(line))) for i in range(len(v))], "foot")
        # the opening: a rolled edge round the ankle
        a = np.linspace(0, TAU, 17)[:-1]
        rows = []
        for h, g in ((0.000, 0.0005), (0.000, 0.0095), (0.008, 0.0110), (0.013, 0.0070), (0.012, 0.0005)):
            rows.append(np.array([B.leg_ring(0.078 + 0.012 * max(0, -math.cos(t)) + h, 1, g, 1, np.array([t]))[0] for t in a]))
        v, f = B.ring_loft(np.stack(rows), caps=False)
        add(v, f, [(0.3 + 0.4 * abs(((i % 16) / 16 * 2 + 1) % 2 - 1), 0.90 + 0.01 * (i // 16)) for i in range(len(v))], "leg")
        # three laces over the instep
        for y in (-0.052, -0.034, -0.016):
            t = np.linspace(-0.95, 0.95, 9)
            rows = []
            for dy, g in ((0.0045, 0.0), (0.003, 0.0042), (-0.003, 0.0042), (-0.0045, 0.0)):
                rows.append(np.array([B.foot_ring(y + dy + 0.004 * math.cos(q * 3), 1, g, 1, np.array([q]))[0] for q in t]))
            G = np.stack(rows)
            f = [(j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i) for j in range(3) for i in range(8)]
            add(G.reshape(-1, 3), [q[::-1] for q in f], [(0.02 + 0.03 * (i % 9) / 9, 0.02) for i in range(36)], "foot")
        V = np.array(V)
        if s < 0:
            V[:, 0] *= -1
            F = [q[::-1] for q in F]
        o = B.new_mesh("Penelope_Shoe_%s" % ("l" if s > 0 else "r"), V, F)
        lay = o.data.uv_layers.new(name="UVMap")
        for l in o.data.loops:
            lay.data[l.index].uv = P.at("leather", *U[l.vertex_index])
        C.set_weights(o, lambda i, p: B.leg_weights(p, s, T[i]))
        out.append(o)
    B.FOOT = keep
    return out


# ------------------------------------------------------------------ apron, cord, knot
def bib(bv, ref):
    """the apron's breast, lying on the gown; its top is under the shawl"""
    M, R = 15, 13
    G = []
    for j, z in enumerate(np.linspace(1.092, 1.372, R)):
        hw = np.interp(z, [1.092, 1.20, 1.30, 1.40], [0.086, 0.092, 0.092, 0.080])
        row = []
        for i, x in enumerate(np.linspace(-hw, hw, M)):
            y = min((bv.ray_cast(Vector((x + dx, -0.5, z + dz)), Vector((0, 1, 0)))[0] or Vector((0, -0.1, 0))).y for dx, dz in ((0, 0), (0.008, 0), (-0.008, 0), (0, 0.008), (0, -0.008)))
            row.append((x, y, z))
        G.append(row)
    G = np.array(G)
    for _ in range(3):
        S = G.copy()
        S[1:-1, :, 1] = (G[:-2, :, 1] + 2 * G[1:-1, :, 1] + G[2:, :, 1]) / 4
        S[:, 1:-1, 1] = (S[:, :-2, 1] + 2 * S[:, 1:-1, 1] + S[:, 2:, 1]) / 4
        G[..., 1] = np.minimum(S[..., 1], G[..., 1] + 0.002)
    u = np.linspace(0, 1, M)[None, :]
    v = np.linspace(0, 1, R)[:, None]
    f = 0.0035 * np.abs(np.cos(np.pi * (u * 6 + 0.2 * np.sin(v * 5)))) * (1 - 0.6 * v)
    e = np.minimum(np.arange(M), M - 1 - np.arange(M))[None, :]
    G[..., 1] -= np.where(e == 0, 0.0005, 0.0085 + f)
    o = grid("Penelope_Bib", G, lambda j, i: P.cloth_at("bib", i, j))
    C.transfer_weights(o, ref, 2)
    return o


def waist(z, th, off):
    zz = min(z, 1.10)
    rx, rf, rb, cy = (VK.lerp_table([(r[0], r[k]) for r in Q.SKIRT], zz) for k in (1, 2, 3, 4))
    c = np.cos(th)
    return np.stack([(rx + off) * np.sin(th), cy - (np.where(c > 0, rf, rb) + off) * c, np.full_like(th, z)], 1)


HIPS = lambda i, p: {"pelvis": max(0, min(1, (1.13 - p.z) / 0.11)), "spine_01": max(0, min(1, (p.z - 1.02) / 0.11))}


def cord(S):
    """two turns of soft cord round her waist, tied in a bow behind, its ends hanging on the skirt"""
    th = np.linspace(math.pi, 3 * math.pi, 41)
    front = np.clip(np.cos(th) + 0.45, 0, 1)
    runs = []
    for z, o, w in ((1.111, 0.0125, 0.0), (1.094, 0.0135, 1.0)):
        p = waist(z, th, 0)
        q = waist(z, th, 1.0) - p
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        p = p + q * (o + 0.0065 * front)[:, None]
        p[:, 2] += 0.0018 * np.sin(th * 3 + w * 2)
        runs.append((p, np.full(41, 0.0085), 14))
    belt = tubes("Penelope_Cord", runs, 6, "cord")
    C.set_weights(belt, HIPS)
    # the bow: two flat loops and a knot, standing off the gathers
    y0 = waist(1.10, np.array([math.pi]), 0.024)[0, 1]
    runs = []
    for s in (1, -1):
        t = np.linspace(0, 1, 15)
        a = t * TAU
        x = s * (0.006 + 0.052 * np.sin(math.pi * t) ** 0.9)
        z = 1.098 - 0.030 * np.sin(math.pi * t) * (0.6 + 0.2 * s) + 0.017 * np.sin(a) * -1
        runs.append((np.stack([x, y0 + 0.004 + 0.007 * np.sin(math.pi * t), z], 1), np.full(15, 0.0062), 3))
    runs.append((np.array([(-0.011, y0, 1.100), (-0.004, y0 + 0.010, 1.100), (0.004, y0 + 0.010, 1.098), (0.011, y0, 1.097)]), [0.009, 0.0115, 0.0115, 0.009], 1))
    bow = tubes("Penelope_Bow", runs, 6, "cord")
    C.set_weights(bow, HIPS)
    # the two ends lie on the skirt and go where it goes
    runs, W = [], []
    for s0, s1, z1 in ((0.988, 0.970, 0.800), (0.012, 0.034, 0.735)):
        n = 13
        z = np.linspace(1.092, z1, n)
        s = np.linspace(s0, s1, n) + 0.004 * np.sin(np.linspace(0, 5, n))
        p, nn, w = S.at(S.row(z), s)
        p = p + nn * (np.interp(np.linspace(0, 1, n), [0, 0.15, 1], [0.020, 0.024, 0.023]))[:, None]
        runs.append((p, np.interp(np.arange(n), [0, n - 2, n - 1], [0.0062, 0.0062, 0.0085]), 5))
        W.append(np.repeat(w, 6, 0))
    ends = tubes("Penelope_CordEnds", runs, 6, "cord")
    grid_weights(ends, np.concatenate(W), S.bones)
    return [belt, bow, ends]


def knot(bv, edge, ref):
    """the shawl tied at her breast: a lump of cloth, a turn over it, and two tails lying down her front"""
    c = (edge[0] + edge[1]) / 2
    y = bv.ray_cast(Vector((0, -0.5, c[2])), Vector((0, 1, 0)))[0].y - 0.022
    c = np.array([0.0, min(y, c[1]) - 0.004, c[2] + 0.010])
    print("KNOT", c.round(3), "edges", edge.round(3).tolist())
    runs = [(c + np.array([(-0.030, 0.012, 0.010), (-0.018, 0.000, 0.005), (0.0, -0.007, 0.0), (0.018, -0.001, -0.004), (0.030, 0.012, -0.006)]), [0.012, 0.0205, 0.0245, 0.0205, 0.012], 2),
            (c + np.array([(0.014, 0.012, 0.028), (0.008, -0.013, 0.023), (-0.001, -0.026, 0.003), (-0.006, -0.016, -0.020), (-0.007, 0.010, -0.028)]), [0.010, 0.0140, 0.0155, 0.0140, 0.010], 2)]
    lump = tubes("Penelope_Knot", runs, 8, "cord")
    lay = lump.data.uv_layers.active
    for l in lay.data:
        a, b = l.uv
        u0, v0, u1, v1 = AP.TILES["cord"]
        l.uv = P.cloth_at("tail", 0.15 + 0.7 * (a - u0) / (u1 - u0), 0.55 + 0.4 * (b - v0) / (v1 - v0))
    chest = lambda i, p: {"spine_03": 1.0}                                       # as the shawl's two ends
    C.set_weights(lump, chest)
    out = [lump]
    for k, (dx, ln, wd, lift) in enumerate(((-0.044, 0.185, 0.066, 0.006), (0.034, 0.215, 0.070, 0.012))):
        R, M = 12, 7
        G = []
        for j, t in enumerate(np.linspace(0, 1, R)):
            z = c[2] - 0.012 - ln * t
            x0 = c[0] + dx * t ** 0.8 + (0.005 if k else -0.005)
            w = wd * (0.26 + 0.74 * min(1, t / 0.55) ** 0.8)
            row = []
            for i, a in enumerate(np.linspace(-1, 1, M)):
                x = x0 + a * w * 0.62
                h = bv.ray_cast(Vector((x, -0.5, z)), Vector((0, 1, 0)))[0]
                yb = (h.y if h else c[1] + 0.02) - 0.010 - lift
                fold = 0.007 * math.cos(a * 4.4 + k) * (1 - 0.3 * t)
                row.append((x, min(yb, c[1] + 0.016 + 0.05 * t) if t < 0.12 else yb - fold - 0.004, z + 0.010 * a * (1 if k else -1) * t))
            G.append(row)
        G = np.array(G)
        for _ in range(2):
            G[1:-1, :, 1] = (G[:-2, :, 1] + 2 * G[1:-1, :, 1] + G[2:, :, 1]) / 4
        o = grid("Penelope_Tail%d" % k, G, lambda j, i: P.cloth_at("tail", i, 1 - j), flip=True)
        C.transfer_weights(o, ref, 2)
        out.append(o)
    return out


# ------------------------------------------------------------------ the shade
def shade(arm, atlas, cloth, on_atlas, on_cloth):
    """the soft shadows of cloth on cloth, painted in: under the shawl, inside the folds, under the apron's edge, round the bun"""
    V = borrow("build_villager_rebuild.py", None)
    arm.animation_data_create()
    arm.animation_data.action = bpy.data.actions["Idle_Loop"]
    if getattr(arm.animation_data.action, "slots", None):
        arm.animation_data.action_slot = arm.animation_data.action.slots[0]
    bpy.context.scene.frame_set(8)
    bpy.context.view_layer.update()
    names = [o.name for o in bpy.data.objects if o.type == "MESH" and o.name not in ("Eyes", "Penelope_Fringe", "Penelope_Wisps")]
    res = V.vertex_ao(on_atlas + on_cloth, names, rays=40, dist=0.11)
    S = P.N
    for img, group, tint, k in ((atlas, on_atlas, np.array([0.50, 0.54, 0.56]), 1.0), (cloth, on_cloth, np.array([0.50, 0.55, 0.58]), 1.0)):
        acc, cnt = np.zeros((S, S)), np.zeros((S, S))
        for n in group:
            if any(k in n for k in ("Skin", "Lining", "Ruffle", "CordEnds", "Bow", "Knot", "Hands")):      # they share a tile, or have too few points to carry a shadow
                continue
            ao, _, o = res[n]
            if "Cuff" in n or "Bun" in n:
                ao = 1 - (1 - np.asarray(ao)) * 0.45
            if n == "Superhero_Female":                                          # no shade at the foot of her neck: the bare skin it meets has none
                ao = 1 - (1 - np.asarray(ao)) * np.interp([v.co.z for v in D(n).data.vertices], [1.530, 1.580], [0, 1])
            a, c = V.raster_ao(res, o, ao, (S, S))
            acc += a
            cnt += c
        occ = np.where(cnt > 0, acc / np.maximum(cnt, 1), 1.0)
        img[..., :3] *= 1 - tint * (1 - np.clip(occ * 1.12, 0, 1))[..., None] * k
    arm.animation_data.action = None
    bpy.context.scene.frame_set(0)


def finish(src, dst):
    b = open(src, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    for m in j["materials"]:
        m["doubleSided"] = m["name"] != "Penelope_Inside"                        # the lining is drawn from behind only: it can never show through the apron
        if m["name"] == "Penelope_Cloth":
            m.update(alphaMode="MASK", alphaCutoff=0.5)
        else:
            m.pop("alphaMode", None)
    t = json.dumps(j, separators=(",", ":")).encode()
    t += b" " * (-len(t) % 4)
    rest = b[20 + n:]
    open(dst, "wb").write(b"glTF" + struct.pack("<II", 2, 20 + len(t) + len(rest)) + struct.pack("<I", len(t)) + b"JSON" + t + rest)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.abspath(OUT)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(SRC))
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    if "--only" in argv:                                                         # only hang one cloth, for a quicker start
        pass
    im = [n for n in D("Superhero_Female").data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE" and n.image.colorspace_settings.name == "sRGB"][0].image
    w, h = im.size
    skin = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(skin)
    skin = skin.reshape(h, w, 4)[..., :3]
    hands, htex = B.bare_hands(arm)
    hands.name = "Penelope_Hands"
    lay = hands.data.uv_layers.active
    U = np.array([l.uv[:] for l in lay.data])
    lo, hi = np.maximum(U.min(0) - 0.004, 0), np.minimum(U.max(0) + 0.004, 1)
    for l in lay.data:
        l.uv = P.at("hands", (l.uv[0] - lo[0]) / (hi[0] - lo[0]), (l.uv[1] - lo[1]) / (hi[1] - lo[1]), 0.5)
    face = D("Superhero_Female")
    H.older(face)
    blush, sunk = H.marks(face, H.RUDDY, 26), H.marks(face, H.SUNK, 18)
    atlas = P.atlas(skin, htex, (lo[0], lo[1], hi[0], hi[1]), A.neck_mask(face), AH.brow_hairs(face), AH.lids(face), H.marks(face, H.LINES), blush, sunk)
    cloth = P.cloths()

    up = whole_upper(D("Female_Ranger_Arms"), B.pts(hands))
    up.name = "Penelope_Skin"
    refs = []
    for n in ("Female_Ranger_Body", "Female_Ranger_Arms", "Superhero_Female"):
        c = D(n).copy()
        c.data = D(n).data.copy()
        bpy.context.scene.collection.objects.link(c)
        refs.append(c)
    ref = B.join(refs, "ref")
    arm.data.pose_position = "REST"                                              # rays are cast on her standing in the bind pose
    bpy.context.view_layer.update()
    gown = gown_top(up, ref)
    for v in gown.data.vertices:                                                 # drawn in where something thick lies over it: under the cuffs, under the apron's breast
        ax = abs(v.co.x)
        k = 0.14 * np.interp(ax, [0.355, 0.375, 0.47], [0, 1, 1])
        v.co.y += (0.057 - v.co.y) * k
        v.co.z += (1.417 - v.co.z) * k
        if v.co.y < 0 and v.normal.y < -0.3:
            v.co.y += 0.005 * np.interp(ax, [0.060, 0.080], [1, 0]) * np.interp(v.co.z, [1.10, 1.13, 1.35, 1.38], [0, 1, 1, 0])
    # of her skin only the neck, the top of the breast and the forearms are ever seen
    bm = bmesh.new()
    bm.from_mesh(up.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not (abs(f.calc_center_median().x) > 0.400 or (f.calc_center_median().z > 1.37 and in_neck(f.calc_center_median().x, f.calc_center_median().y, 1.25)))], context="FACES")
    bm.to_mesh(up.data)
    bm.free()
    B.apply(up, "DECIMATE", ratio=1500 / (2 * len(up.data.polygons)))
    for v in up.data.vertices:                                                   # the neck's top goes up inside the head's own
        k = max(0.0, min(1.0, (v.co.z - 1.502) / 0.014))
        v.co.x *= 1 - 0.16 * k
        v.co.y = 0.040 + (v.co.y - 0.040) * (1 - 0.16 * k)
    near, own = B.pts(face), np.array([v.normal[:] for v in face.data.vertices])   # and it takes the light as the head's own neck does, or the join shows as a step
    N = []
    for v in up.data.vertices:
        k = np.interp(v.co.z, [1.455, 1.500], [0, 1]) if abs(v.co.x) < 0.12 else 0.0
        d = ((near - np.array(v.co[:])) ** 2).sum(1)
        q = np.argsort(d)[:4]
        m = (own[q] / (d[q, None] + 1e-6)).sum(0)
        m = np.array(v.normal[:]) * (1 - k) + m / np.linalg.norm(m) * k
        N.append(m / np.linalg.norm(m))
    for f in up.data.polygons:
        f.use_smooth = True
    up.data.normals_split_custom_set_from_vertices(N)
    C.transfer_weights(up, ref, 3)
    A.uvs(up, lambda p, q: [P.at("skin", 0.5 + v.x / 1.3, 0.1 + (v.z - 1.2) * 1.2 + 0.8 * (v.y + 0.12)) for v in q])
    B.apply(hands, "DECIMATE", ratio=0.58)
    for o in (up, hands):                                                        # forearm and hand turn into each other over the wrist's length: with a bone each they came apart in a step
        wr = {}
        for v in o.data.vertices:
            if 0.585 < abs(v.co.x) < 0.680:
                t = np.clip((abs(v.co.x) - 0.600) / 0.075, 0, 1)
                t, q = float(t * t * (3 - 2 * t)), "l" if v.co.x > 0 else "r"
                wr[v.index] = {"lowerarm_" + q: 1 - t, "hand_" + q: t}
        for i, d in wr.items():
            for g in list(o.data.vertices[i].groups):
                o.vertex_groups[g.group].remove([i])
            for n, k in d.items():
                (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([i], k, "REPLACE")
    on_atlas, on_cloth = [up, hands, gown], []
    on_atlas += cuffs(gown)
    for s in (1, -1):
        V, F, T = B.lower(s)
        F = [f for f in F if T[f[0]] == "leg" and max(V[i][2] for i in f) < 0.27]
        V = np.array([v[:] for v in V], float)
        calf = np.clip((V[:, 2] - 0.15) / 0.05, 0, 1)[:, None]                   # a slimmer calf than the shape's own, so that it stays inside her skirt when she runs
        V[:, :2] += ([[0.111 * s, 0.055]] - V[:, :2]) * 0.20 * calf
        o = B.new_mesh("Penelope_Leg_%s" % "rl"[s > 0], V, F)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        idx = bm.verts.layers.int.new("i")
        for v in bm.verts:
            v[idx] = v.index
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()
        A.uvs(o, lambda p, q: [P.at("skin", 0.3 + v.x * s + 1.5 * v.y, v.z / 1.0) for v in q])
        C.set_weights(o, lambda i, p: B.leg_weights(p, s, "leg"))
        on_atlas.append(o)
    on_atlas += shoes()
    bm = bmesh.new()                                                             # the head's neck cut level: Athena's cut leaves whole triangles, a ragged edge
    bm.from_mesh(face.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 1.5085), plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(face.data)
    bm.free()
    ho, e, b = A.head(None)
    lash = b.data.uv_layers.active                                               # her lashes are her hair's brown, not a painted line
    for l in lash.data:
        l.uv = P.at("brow", 0.4 + 0.2 * (l.uv[0] % 0.3), 0.08 + 0.1 * (l.uv[1] % 0.3))
    on_atlas += H.hair(ho, tubes, C.set_weights)
    br = AH.brows(ho)
    br.name = "Penelope_Brows"
    C.set_weights(br, lambda i, p: {"Head": 1.0})
    on_atlas.append(br)
    dg = lambda o: BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
    bgown, bup = dg(gown), dg(up)

    class Both:                                                                  # what a ray from outside meets first: gown or skin
        def ray_cast(self, o, d, *a):
            h = [t.ray_cast(Vector(o), Vector(d)) for t in (bgown, bup)]
            h = [q for q in h if q[0] is not None]
            return min(h, key=lambda q: q[3]) if h else (None, None, None, None)
    both = Both()
    on_atlas.append(ruffle(both, ref))
    bb = bib(both, ref)
    on_cloth.append(bb)
    arm.data.pose_position = "POSE"
    S = Q.Skirt(arm, ref)
    on_atlas.append(Q.skirt(S, lambda a, b: P.at("skirt", a, b)))
    ap, lining = Q.apron(S, lambda a, b: P.cloth_at("apron", a, b), lambda a, b: P.at("skirt", a, b), arm)
    on_cloth.append(ap)
    on_atlas.append(lining)
    on_atlas += cord(S)
    W = Q.Shawl(arm, gown, [bb, up], [o for o in on_atlas if "Cuff" in o.name])
    bm = bmesh.new()
    bm.from_mesh(gown.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(W.hid[v.index] for v in f.verts)], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(gown.data)
    bm.free()
    sh, fr = Q.shawl(W, lambda a, b: P.cloth_at("shawl", a, b), lambda a, b: P.cloth_at("fringe", a, b))
    on_cloth.append(sh)
    bbib = dg(bb)

    class Front:
        def ray_cast(self, o, d, *a):
            h = [t.ray_cast(Vector(o), Vector(d)) for t in (bgown, bbib)]
            h = [q for q in h if q[0] is not None]
            return min(h, key=lambda q: q[3]) if h else (None, None, None, None)
    on_cloth += knot(Front(), np.array([W.G[len(W.G) // 2, 0], W.G[len(W.G) // 2, -1]]), ref)
    for n in [o.name for o in bpy.data.objects if o.type == "MESH" and ("Ranger" in o.name or o.name in ("Icosphere", "ref"))]:
        bpy.data.objects.remove(D(n))
    heads = [ho, e, b]
    for o in on_atlas + on_cloth + [fr]:
        for p in o.data.polygons:
            p.use_smooth = True
        o.parent = arm
        o.modifiers.new("Armature", "ARMATURE").object = arm
    if "--plain" not in argv:
        shade(arm, atlas, cloth, [o.name for o in on_atlas if o.name not in ("Penelope_Wisps", "Penelope_Brows")] + [ho.name], [o.name for o in on_cloth])
    MA = C.make_material("Penelope_Atlas", C.save_image("penelope_atlas", np.clip(atlas, 0, 1), os.path.join(TMP, "penelope_atlas.jpg"), "JPEG"), 0.88)
    MC = C.make_material("Penelope_Cloth", C.save_image("penelope_cloth", np.clip(cloth, 0, 1), os.path.join(TMP, "penelope_cloth.png"), "PNG"))
    MI = MA.copy()
    MI.name = "Penelope_Inside"
    for group, m in ((on_atlas + heads, MA), (on_cloth + [fr], MC), ([lining], MI)):
        for o in group:
            o.data.materials.clear()
            o.data.materials.append(m)
            for p in o.data.polygons:
                p.material_index = 0
    total = 0
    for o in bpy.data.objects:
        if o.type == "MESH":
            total += tris(o)
            print("PIECE %-20s %5d" % (o.name, tris(o)))
    print("TRIANGLES", total)
    bpy.ops.object.select_all(action="SELECT")
    tmp = out + ".raw.glb"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=tmp, export_format="GLB", use_selection=True, export_yup=True, export_apply=False, export_materials="EXPORT", export_image_format="AUTO",
                              export_cameras=False, export_lights=False, export_skins=True, export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_vertex_color="NONE")
    finish(tmp, out)
    os.remove(tmp)
    print("PENELOPE_OUT", out, os.path.getsize(out), "bytes")


main()
