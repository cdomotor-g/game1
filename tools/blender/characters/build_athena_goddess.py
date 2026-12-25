"""Athena as herself (CHR-21, her second form): built on the pack's woman (`ranger-woman`), of whom only the bones, the seven movements and the head are kept.

    python tools/blender/bpy_run.py tools/blender/characters/build_athena_goddess.py -- [--out file.glb]

Look sheet and spec: docs/art/sheets/character-athena-herself.md. Her skin, hands, legs and sandals are in athena_goddess_body.py, the hung cloth (cloak, goatskin, skirt) in
athena_goddess_cloth.py, the paint in athena_goddess_paint.py. The spear is its own node, `staff`, its grip at the origin.
"""
import json
import math
import os
import struct
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import athena_goddess_body as B
import athena_goddess_cloth as K
import athena_goddess_paint as P
import build_corin_vale as C
import villager_cloak as VK

SRC = "assets/models/quaternius-universal-people/ranger-woman.glb"
OUT = "tools/blender/characters/staged/athena-goddess.glb"
TMP = os.environ.get("TEMP", "/tmp")
D = lambda n: bpy.data.objects[n]
tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)


def uvs(o, fn):
    """fn(polygon, points of its corners) -> [(u, v)] in the atlas"""
    me = o.data
    lay = me.uv_layers.active or me.uv_layers.new(name="UVMap")
    lay.name = "UVMap"
    for p in me.polygons:
        q = fn(p, [me.vertices[i].co for i in p.vertices])
        for l, a in zip(p.loop_indices, q):
            lay.data[l].uv = a


def tubes(name, runs, sides, tile):
    """round cords: runs = [(points, radii, turns of the picture along it)]; the picture's v runs along"""
    V, F, U = [], [], []
    for pts, rad, rep in runs:
        pts, rad = np.asarray(pts, float), np.asarray(rad, float)
        t = np.gradient(pts, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        u = np.cross(t[0], [0.13, 0.31, 0.94])
        u /= np.linalg.norm(u)
        base = len(V)
        for i in range(len(pts)):
            u = u - t[i] * u.dot(t[i])
            u /= np.linalg.norm(u)
            w = np.cross(t[i], u)
            for k in range(sides):
                a = 2 * math.pi * k / sides
                V.append(pts[i] + rad[i] * (math.cos(a) * u + math.sin(a) * w))
        n = len(pts)
        for i in range(n - 1):
            for k in range(sides):
                k2 = (k + 1) % sides
                a, b, c, d = base + i * sides + k, base + i * sides + k2, base + (i + 1) * sides + k2, base + (i + 1) * sides + k
                F.append((a, b, c, d))
                y0, y1 = (i / (n - 1) * rep) % 1, 0
                y0 = i / (n - 1) * rep
                y1 = (i + 1) / (n - 1) * rep
                y0, y1 = (abs((y % 2) - 1) for y in (y0, y1))
                U.append([P.at(tile, k / sides, y0), P.at(tile, (k + 1) / sides, y0), P.at(tile, (k + 1) / sides, y1), P.at(tile, k / sides, y1)])
        for ring, rev in ((0, True), (n - 1, False)):
            f = tuple(base + ring * sides + k for k in range(sides))
            F.append(f[::-1] if rev else f)
            U.append([P.at(tile, 0.5, 0.5)] * sides)
    o = B.new_mesh(name, np.array(V), F)
    lay = o.data.uv_layers.new(name="UVMap")
    for p in o.data.polygons:
        for l, a in zip(p.loop_indices, U[p.index]):
            lay.data[l].uv = a
    return o


# ------------------------------------------------------------------ face
def neck_mask(o):
    """the foot of the neck in the face tile, fading into her own plain skin, so that no line shows where head and body meet"""
    from PIL import Image, ImageDraw, ImageFilter
    u0, v0, u1, v1 = P.TILES["face"]
    w, h = round((u1 - u0) * 1024), round((v1 - v0) * 1024)
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    lay = o.data.uv_layers.active
    for p in o.data.polygons:
        z = sum(o.data.vertices[i].co.z for i in p.vertices) / len(p.vertices)
        U = [lay.data[l].uv for l in p.loop_indices]
        k = max(0.0, min(1.0, (1.550 - z) / 0.035))
        if k > 0 and sum(q[0] for q in U) / len(U) < 0.4495:
            q = [((a / 0.449) * w, ((b - 0.34) / 0.656) * h) for a, b in U]
            d.polygon(q, fill=int(255 * k), outline=int(255 * k))
    return np.asarray(m.filter(ImageFilter.GaussianBlur(4)), np.float32) / 255


def head(tex):
    o = D("Superhero_Female")
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 1.508], context="VERTS")
    for v in bm.verts:                                                           # a straighter nose: the hollow under the brow filled a little, the tip drawn in
        x, y, z = v.co
        if y < -0.05 and abs(x) < 0.03:
            k = math.exp(-(x / 0.011) ** 2)
            v.co.y -= 0.0045 * k * math.exp(-((z - 1.648) / 0.014) ** 2)
            v.co.y += 0.0015 * k * math.exp(-((z - 1.616) / 0.007) ** 2)
    bm.to_mesh(o.data)
    bm.free()
    lay = o.data.uv_layers.active
    for p in o.data.polygons:
        U = np.array([lay.data[l].uv[:] for l in p.loop_indices])
        if U[:, 0].mean() < 0.4495:
            q = [P.at("face", (a - 0) / 0.449, (b - 0.34) / 0.656, 0.5) for a, b in U]
        else:
            q = [P.at("scalp", (a - 0.45) / 0.545, (b - 0.575) / 0.281, 0.5) for a, b in U]
        for l, a in zip(p.loop_indices, q):
            lay.data[l].uv = a
    e = D("Eyes")
    lay = e.data.uv_layers.active
    for l in lay.data:
        l.uv = P.at("eye", 0.5 + (l.uv[0] - 0.5) * 2, 0.5 + (l.uv[1] - 0.5) * 2, 0.5)
    b = D("Eyebrows")                                                            # her brows, and below them her lashes: kept short and brown, not painted black
    lay = b.data.uv_layers.active
    for p in b.data.polygons:
        lash = b.data.vertices[p.vertices[0]].co.z < 1.666
        for l in p.loop_indices:
            u = lay.data[l].uv
            lay.data[l].uv = P.at("leather", 0.2 + 0.1 * u[0], 0.2 + 0.1 * u[1]) if lash else P.at("brow", u[0], u[1])
    for v in b.data.vertices:
        x = abs(v.co.x)
        if v.co.z < 1.666 and x > 0.050:
            v.co.x = math.copysign(0.050 + (x - 0.050) * 0.25, v.co.x)
            v.co.y += (x - 0.050) * -0.3
    for v in b.data.vertices:                                                    # strong and level, no frown: the inner ends up a touch
        x = abs(v.co.x)
        v.co.z += 0.0022 * math.exp(-((x - 0.012) / 0.016) ** 2) * 2.5 if v.co.z > 1.666 else 0
    return o, e, b


# ------------------------------------------------------------------ hair
SK = Vector((0, 0.012, 1.655))


def hair(ho):
    """a cap combed from a middle parting to the plaits; the plaits run from the temples over the ears and cross, pinned, low at the back"""
    bv = BVHTree.FromObject(ho, bpy.context.evaluated_depsgraph_get())

    def hit(d, off):
        d = Vector(d).normalized()
        p, n, *_ = bv.ray_cast(SK + d * 0.35, -d)
        return (p if p else SK + d * 0.09) + d * off
    NU, NV = 22, 8
    V, F, U = [], [], []
    part = [(-0.088, 0.064), (-0.082, 0.080), (-0.070, 0.098), (-0.035, 0.118), (0.010, 0.124), (0.055, 0.112), (0.090, 0.080), (0.110, 0.035), (0.108, -0.010), (0.104, -0.036), (0.097, -0.056)]      # y, z off the skull's middle: the parting, brow to nape
    edge = [(0.010, -0.090, 0.060), (0.036, -0.084, 0.052), (0.056, -0.066, 0.034), (0.066, -0.045, 0.014), (0.076, -0.022, 0.014), (0.080, 0.004, 0.026), (0.080, 0.028, 0.012), (0.072, 0.052, -0.022), (0.060, 0.072, -0.046), (0.040, 0.092, -0.052), (0.012, 0.096, -0.052)]
    q = np.linspace(0, len(part) - 1, NU)
    I = np.arange(len(part))
    pa = np.stack([0 * q, np.interp(q, I, [a for a, _ in part]), np.interp(q, I, [b for _, b in part])], 1)
    ed = np.stack([np.interp(q, I, [e[i] for e in edge]) for i in range(3)], 1)
    for s in (1, -1):
        b0 = len(V)
        for i in range(NU):
            a, e = pa[i] / np.linalg.norm(pa[i]), ed[i] / np.linalg.norm(ed[i])
            for j in range(NV):
                t = j / (NV - 1)
                d = a * (1 - t) + e * t
                lift = 0.0035 + 0.0095 * math.sin(math.pi * min(1, t * 0.75 + 0.10)) + 0.0016 * math.sin(i * 2.1 + 3 * t) * math.sin(math.pi * t)
                lift *= min(1.0, 0.25 + i / 4)
                if j == NV - 1:
                    lift = -0.001
                p = hit((d[0] * s, d[1], d[2]), lift)
                if j == 0:
                    p.x = 0
                V.append(p[:])
        for i in range(NU - 1):
            for j in range(NV - 1):
                a, b = b0 + i * NV + j, b0 + (i + 1) * NV + j
                f = (a, a + 1, b + 1, b)
                F.append(f if s < 0 else f[::-1])
                uv = [((i) / (NU - 1), 1 - j / (NV - 1)), (i / (NU - 1), 1 - (j + 1) / (NV - 1)), ((i + 1) / (NU - 1), 1 - (j + 1) / (NV - 1)), ((i + 1) / (NU - 1), 1 - j / (NV - 1))]
                uv = [P.at("cap", (0.5 * u if s > 0 else 0.5 + 0.5 * u), v) for u, v in uv]
                U.append(uv if s < 0 else uv[::-1])
    cap = B.new_mesh("Goddess_HairCap", np.array(V), F)
    lay = cap.data.uv_layers.new(name="UVMap")
    for p in cap.data.polygons:
        for l, a in zip(p.loop_indices, U[p.index]):
            lay.data[l].uv = a
    runs = []
    for s in (1, -1):
        way = [(0.040, -0.074, 0.058, .002), (0.062, -0.046, 0.040, .008), (0.080, -0.014, 0.036, .012), (0.084, 0.020, 0.032, .013), (0.076, 0.052, 0.006, .013), (0.054, 0.076, -0.026, .014), (0.022, 0.090, -0.050, .016 + (0.012 if s > 0 else 0)),
               (-0.016, 0.092, -0.056, .016 + (0.014 if s > 0 else 0)), (-0.046, 0.080, -0.040, .010), (-0.056, 0.074, -0.026, .001)]
        pts = np.array([hit((s * x, y, z), o)[:] for x, y, z, o in way])
        # an even, smooth middle line
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        L = t[-1]
        n = 46
        tt = np.linspace(0, L, n)
        m = np.stack([np.interp(tt, t, pts[:, k]) for k in range(3)], 1)
        for _ in range(6):
            m[1:-1] = (m[:-2] + 2 * m[1:-1] + m[2:]) / 4
        tg = np.gradient(m, axis=0)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        out = m - np.array(SK)
        out -= tg * (out * tg).sum(1, keepdims=True)
        out /= np.linalg.norm(out, axis=1, keepdims=True)
        up = np.cross(tg, out)
        size = np.interp(tt / L, [0, 0.12, 0.8, 1], [0.45, 1, 0.95, 0.45])
        for k in range(3):
            a = 2 * math.pi * (tt / 0.052 + k / 3)
            c = m + (up * np.sin(a)[:, None] * 0.0125 + out * np.sin(2 * a)[:, None] * 0.0056) * size[:, None]
            runs.append((c, 0.0088 * size, 3))
    pl = tubes("Goddess_Plaits", runs, 5, "plait")
    pin = [hit((0.0 + dx, 0.092, -0.053 + dz), 0.036)[:] for dx, dz in ((-0.034, 0.012), (0.034, -0.010))]
    pin = tubes("Goddess_HairPin", [(np.linspace(pin[0], pin[1], 5), [0.0042, 0.0026, 0.0024, 0.0022, 0.0016], 1)], 6, "bronze")
    for o in (cap, pl, pin):
        C.set_weights(o, lambda i, p: {"Head": 1.0})
    print("HAIR", tris(cap), tris(pl))
    return [cap, pl, pin]


# ------------------------------------------------------------------ gown
def hull_r(pts, th, c):
    """how far the points reach from c in each direction (the convex outline)"""
    p = np.asarray(pts)[:, :2] - c
    d = np.stack([np.sin(th), -np.cos(th)], 1)
    n = np.linspace(0, 2 * math.pi, 180, endpoint=False)
    N = np.stack([np.sin(n), -np.cos(n)], 1)
    h = (p @ N.T).max(0)                                                        # support, then the radius of the outline it wraps
    dot = d @ N.T
    return np.where(dot > 0.05, h / np.maximum(dot, 0.05), 9).min(1)


def bodice(up, ref):
    bv = BVHTree.FromObject(up, bpy.context.evaluated_depsgraph_get())
    X = B.pts(up)
    X = X[np.abs(X[:, 0]) < 0.17]
    M = 57
    th = np.linspace(math.pi, 3 * math.pi, M)                                    # from the middle of her back, round by her left... and back again
    c = np.array([0.0, 0.02])
    low = [(1.088, None), (1.115, 0.010), (1.140, 0.026), (1.165, 0.027), (1.195, 0.019), (1.235, 0.013), (1.285, 0.011), (1.330, 0.011)]
    G = []
    base = None
    for z, off in low:
        q = X[np.abs(X[:, 2] - max(z, 1.245)) < 0.016]
        r = hull_r(q, th, c)
        if z < 1.24:                                                             # below the skin that is left, down to the waist
            k = (1.24 - z) / 0.14
            w = np.hypot(0.119 * np.sin(th), np.where(np.cos(th) > 0, 0.108, 0.098) * np.cos(th))
            r = r * (1 - k) + w * k
        p = np.stack([c[0] + (r + (off or 0.004)) * np.sin(th), c[1] - (r + (off or 0.004)) * np.cos(th), np.full(M, z)], 1)
        G.append(p)
    # above the armpits: a front and a back that follow her, meeting on the shoulders, level across the breast
    a = np.abs(((th + math.pi) % (2 * math.pi)) - math.pi)                       # 0 in front, pi behind
    front = a < math.pi / 2
    side = np.clip(np.where(front, (1.50 - a) / 0.15, (a - 1.66) / 0.15), 0, 1)
    fx = np.abs(np.sin(a))
    top = np.where(front, 1.408 + 0.058 * np.clip((fx - 0.50) / 0.30, 0, 1) ** 1.2, 1.415 + 0.051 * np.clip((fx - 0.50) / 0.30, 0, 1))
    b = G[-1]
    for t in (0.2, 0.4, 0.6, 0.8, 1.0):
        q = b.copy()
        for i in range(M):
            z = b[i, 2] + (top[i] - b[i, 2]) * t * side[i]
            x = b[i, 0] * (1 - 0.25 * t * side[i])
            if side[i] <= 0:
                q[i] = b[i] + [0.007 * t * math.sin(th[i]), -0.007 * t * math.cos(th[i]), 0.004 * t]     # stands off the armpit, so its edge is the cloth's and not the skin's
                continue
            s = -1 if front[i] else 1
            h, *_ = bv.ray_cast(Vector((x, 0.03 + 0.5 * s, z)), Vector((0, -s, 0)))
            y = (h.y if h else 0.045) + s * (0.0085 + 0.0025 * math.sin(i * 1.9))
            y0 = b[i, 1]
            y = s * max(s * y, s * (y0 + (0.035 - y0) * max(0, t * side[i] - 0.45) / 0.55 * (1 if fx[i] > 0.5 else 0.35))) if t < 0.99 else y
            q[i] = (x, y, z)
        G.append(q)
    G = np.array(G)
    for _ in range(2):
        G[8:-1, 1:-1] = (G[8:-1, :-2] + 2 * G[8:-1, 1:-1] + G[8:-1, 2:]) / 4
    # gathers from the girdle, and small pleats down from the pins
    n = K.normals(G, c)
    ph = np.abs(np.cos(np.pi * (np.linspace(0, 1, M) * 26))) - 0.5
    amp = np.array([0, .003, .006, .006, .005, .003, .002, .0015, .001, .001, .001, .001, 0])[:, None]
    G = G + n * (amp * ph[None, :])[..., None]
    G[:, -1] = G[:, 0]
    R = len(G)
    F = [(j * M + i, j * M + i + 1, (j + 1) * M + i + 1, (j + 1) * M + i) for j in range(R - 1) for i in range(M - 1)]
    o = B.new_mesh("Goddess_Bodice", G.reshape(-1, 3), F)
    lay = o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops:
        j, i = divmod(l.vertex_index, M)
        lay.data[l.index].uv = P.at("bodice", i / (M - 1), (G[j, i, 2] - 1.088) / 0.385)
    C.transfer_weights(o, ref, 3)
    # over the skin she shows, it moves exactly as that skin does; and the skin it covers sinks a little, so none comes through when a shoulder drops
    o2 = o.copy()
    o2.data = o.data.copy()
    bpy.context.collection.objects.link(o2)
    C.transfer_weights(o2, up, 1)
    na, nb = [g.name for g in o.vertex_groups], [g.name for g in o2.vertex_groups]
    mix = []
    for v, u in zip(o.data.vertices, o2.data.vertices):
        t = min(1.0, max(0.0, (v.co.z - 1.26) / 0.08))
        w = {}
        for q, k, nm in ((v, 1 - t, na), (u, t, nb)):
            for g in q.groups:
                w[nm[g.group]] = w.get(nm[g.group], 0) + g.weight * k
        mix.append({k: x for k, x in w.items() if x > 1e-4})
    bpy.data.objects.remove(o2)
    o.vertex_groups.clear()
    C.set_weights(o, lambda i, p: mix[i])
    sheet = BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
    sunk = 0
    for v in up.data.vertices:
        n = v.normal
        h = sheet.ray_cast(v.co - n * 0.004, n, 0.05)[0]
        if h:
            v.co = v.co - n * 0.010
            sunk += 1
    print("SUNK", sunk, "of", len(up.data.vertices))
    return o, G


def girdle(G, ref):
    """the broad woven band over the gathers"""
    M = G.shape[1]
    th = np.linspace(math.pi, 3 * math.pi, M)
    rows = []
    for z, off in ((1.026, 0.0060), (1.030, 0.0190), (1.066, 0.0145), (1.100, 0.0110), (1.132, 0.0105), (1.136, 0.0050)):
        t = [(r[0], r[1]) for r in K.SKIRT]
        zz = min(z, 1.10)
        rx, rf, rb, cy = (VK.lerp_table([(r[0], r[k]) for r in K.SKIRT], zz) for k in (1, 2, 3, 4))
        if z > 1.10:
            rx, rf, rb = rx + 0.004, rf + 0.006, rb + 0.005
        co = np.cos(th)
        rows.append(np.stack([(rx + off) * np.sin(th), cy - (np.where(co > 0, rf, rb) + off) * co, np.full(M, z)], 1))
    A = np.array(rows)
    R = len(A)
    F = [(j * M + i, j * M + i + 1, (j + 1) * M + i + 1, (j + 1) * M + i) for j in range(R - 1) for i in range(M - 1)]
    o = B.new_mesh("Goddess_Girdle", A.reshape(-1, 3), F)
    lay = o.data.uv_layers.new(name="UVMap")
    v = [0, 0.03, 0.34, 0.66, 0.97, 1]
    for l in o.data.loops:
        j, i = divmod(l.vertex_index, M)
        lay.data[l.index].uv = P.at("girdle", i / (M - 1), v[j], 0.6)
    C.set_weights(o, lambda i, p: {"pelvis": max(0, min(1, (1.12 - p.z) / 0.11)), "spine_01": max(0, min(1, (p.z - 1.01) / 0.11))})
    return o


# ------------------------------------------------------------------ bronze and wood
def plate(name, outline, thick, tile="bronze", dome=0.0):
    """a flat piece cut to an outline (x, z), its face toward -y"""
    n = len(outline)
    c = np.mean(outline, 0)
    V = [(x, 0, z) for x, z in outline] + [(c[0] + (x - c[0]) * 0.72, -thick - dome, c[1] + (z - c[1]) * 0.72) for x, z in outline] + [(c[0], -thick - dome * 1.5, c[1])]
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]
    o = B.new_mesh(name, np.array(V, float), F)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    lay = o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops:
        q = V[l.vertex_index]
        lay.data[l.index].uv = P.at(tile, 0.5 + q[0] * 8, 0.5 + q[2] * 8)
    return o


def swallow():
    """a swallow seen from above, flying to her left: two swept wings, a forked tail"""
    r = [(0.030, 0.004), (0.024, 0.0075), (0.014, 0.0085), (0.012, 0.018), (0.004, 0.028), (-0.010, 0.036), (-0.004, 0.024), (-0.004, 0.010), (-0.012, 0.006), (-0.020, 0.008), (-0.034, 0.013), (-0.024, 0.002),
         (-0.034, -0.009), (-0.020, -0.004), (-0.010, -0.004), (-0.004, -0.009), (-0.006, -0.022), (-0.012, -0.033), (0.004, -0.025), (0.012, -0.015), (0.015, -0.005), (0.024, -0.002)]
    # a fan round its middle: the shape is a star seen from there, so the fan never folds
    body = plate("Goddess_Brooch", [(x, z) for x, z in r][::-1], 0.0025, dome=0.0022)
    return body


def spear(mat):
    lo, hi, S = -0.90, 0.80, 8
    knots = [(-0.62, 0.006, 0.4), (-0.33, 0.005, 2.6), (0.17, 0.007, 4.4), (0.45, 0.005, 1.0), (0.66, 0.006, 3.0)]
    n = 22
    V, F, U = [], [], []
    for i in range(n + 1):
        t = i / n
        z = lo + (hi - lo) * t
        free = min(1.0, max(0.0, (abs(z) - 0.09) / 0.25)) * min(1.0, (hi - z) / 0.2 + 0.02)
        cx, cy = 0.010 * free * math.sin(4.1 * z + 0.5), 0.008 * free * math.sin(5.3 * z + 2.0)
        for k in range(S + 1):
            a = 2 * math.pi * k / S
            r = 0.0125 + 0.001 * math.sin(3 * a + 9 * z) + sum(kr * math.exp(-((z - kz) / 0.022) ** 2) * (0.35 + 0.65 * max(0.0, math.cos(a - ka))) for kz, kr, ka in knots)
            V.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
            U.append(P.at("wood", k / S, t))
    # the point: a socket, then a slim leaf with a rib down the middle
    prof = [(0.775, 0.0165, 0.0165), (0.782, 0.0165, 0.0165), (0.800, 0.0135, 0.0135), (0.835, 0.0095, 0.0090), (0.850, 0.0120, 0.0075), (0.885, 0.0260, 0.0066), (0.915, 0.0285, 0.0060), (0.960, 0.0215, 0.0052), (1.010, 0.0090, 0.0036), (1.040, 0.0008, 0.0008)]
    base = len(V)
    for i, (z, rx, ry) in enumerate(prof):
        for k in range(S + 1):
            a = 2 * math.pi * k / S
            flat = z > 0.84
            V.append((ry * math.sin(a) * (1.0 if not flat or k % 4 == 2 else 0.55), rx * math.cos(a), z))
            U.append(P.at("bronze", k / S, i / (len(prof) - 1)))
    for b0, m in ((0, n), (base, len(prof) - 1)):
        for i in range(m):
            for k in range(S):
                a = b0 + i * (S + 1) + k
                F.append((a, a + 1, a + S + 2, a + S + 1))
    F.append(tuple(range(S))[::-1])
    F.append(tuple(base + k for k in range(S))[::-1])
    o = B.new_mesh("staff", np.array(V), F)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    lay = o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops:
        lay.data[l.index].uv = U[l.vertex_index]
    o.data.materials.append(mat)
    return o


# ------------------------------------------------------------------ all of it
def finish(src, dst):
    b = open(src, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    for m in j["materials"]:
        if m["name"] in ("Goddess_Cloak", "Goddess_Goat"):
            m.update(alphaMode="MASK", alphaCutoff=0.5, doubleSided=True)
        elif m["name"] == "Goddess_Atlas":
            m.pop("alphaMode", None)
            m["doubleSided"] = True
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
    im = [n for n in D("Superhero_Female").data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE" and n.image.colorspace_settings.name == "sRGB"][0].image
    w, h = im.size
    skin = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(skin)
    skin = skin.reshape(h, w, 4)[..., :3]
    hands, htex = B.bare_hands(arm)
    lay = hands.data.uv_layers.active
    U = np.array([l.uv[:] for l in lay.data])
    lo, hi = U.min(0) - 0.004, U.max(0) + 0.004
    lo, hi = np.maximum(lo, 0), np.minimum(hi, 1)
    for l in lay.data:
        l.uv = P.at("hands", (l.uv[0] - lo[0]) / (hi[0] - lo[0]), (l.uv[1] - lo[1]) / (hi[1] - lo[1]), 0.5)
    atlas = P.atlas(skin, htex, (lo[0], lo[1], hi[0], hi[1]), neck_mask(D("Superhero_Female")))
    A = C.make_material("Goddess_Atlas", C.save_image("goddess_atlas", atlas, os.path.join(TMP, "goddess_atlas.jpg"), "JPEG"), 0.85)
    CL = C.make_material("Goddess_Cloak", C.save_image("goddess_cloak", P.cloak(), os.path.join(TMP, "goddess_cloak.png"), "PNG"))
    GO = C.make_material("Goddess_Goat", C.save_image("goddess_goat", P.goat(), os.path.join(TMP, "goddess_goat.png"), "PNG"))

    up = B.upper(D("Female_Ranger_Arms"), B.pts(hands))
    B.apply(up, "DECIMATE", ratio=3000 / (2 * len(up.data.polygons)))
    for v in up.data.vertices:                                                   # the neck's top goes up inside the head's own
        k = max(0.0, min(1.0, (v.co.z - 1.505) / 0.030))
        v.co.x *= 1 - 0.13 * k
        v.co.y = 0.040 + (v.co.y - 0.040) * (1 - 0.13 * k)
    refs = []
    for n in ("Female_Ranger_Body", "Female_Ranger_Arms", "Superhero_Female"):
        c = D(n).copy()
        c.data = D(n).data.copy()
        bpy.context.scene.collection.objects.link(c)
        refs.append(c)
    ref = B.join(refs, "ref")
    C.transfer_weights(up, ref, 3)
    uvs(up, lambda p, q: [P.at("skin", 0.5 + v.x / 1.3, 0.1 + (v.z - 1.2) * 1.2 + 0.8 * (v.y + 0.12)) for v in q])
    pieces = [up, hands]
    B.apply(hands, "DECIMATE", ratio=0.74)
    for s in (1, -1):
        V, F, T = B.lower(s)
        if s > 0:                                                                # her left leg is always inside the gown above the knee, and is left out there
            F = [f for f in F if max(V[i][2] for i in f) < 0.60]
        o = B.new_mesh("Goddess_Leg_%s" % "rl"[s > 0], V, F)
        uvs(o, lambda p, q: [P.at("skin", 0.3 + v.x * s + 1.5 * v.y, v.z / 1.0) for v in q])
        C.set_weights(o, lambda i, p: B.leg_weights(p, s, T[i]))
        pieces.append(o)
        V, F, S, T2 = B.sandal(s)
        o = B.new_mesh("Goddess_Sandal_%s" % "rl"[s > 0], V, F)
        lay = o.data.uv_layers.new(name="UVMap")
        for l in o.data.loops:
            a, b = S[l.vertex_index][:2]
            lay.data[l.index].uv = P.at("leather", a % 1.0001, b % 1.0001)
        C.set_weights(o, lambda i, p: B.leg_weights(p, s, {"sole": "foot"}.get(T2[i], T2[i])))
        pieces.append(o)
    ho, e, b = head(None)
    arm.data.pose_position = "REST"                                              # rays are cast on her standing in the bind pose, not in a movement
    bpy.context.view_layer.update()
    pieces += hair(ho)
    bod, G = bodice(up, ref)
    pieces += [bod, girdle(G, ref)]
    arm.data.pose_position = "POSE"
    pieces.append(K.skirt(arm, ref, tuple(P.TILES["skirt"])))
    ck, base, W, bones = K.cloak(arm, ref, BVHTree.FromPolygons([v.co[:] for v in up.data.vertices], [p.vertices[:] for p in up.data.polygons]))
    fur = K.goatskin(base, W, bones)
    # the brooch and the pins
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    bv = BVHTree.FromObject(up, bpy.context.evaluated_depsgraph_get())
    y0 = bv.ray_cast(Vector((0, -0.5, 1.452)), Vector((0, 1, 0)))[0].y
    br = swallow()
    at = (base[1, 0] + base[1, -1]) / 2 + [0, -0.024, -0.004]
    print("BROOCH", at.round(3), base[0, 0].round(3), base[2, 0].round(3), base[2, -1].round(3))
    br.data.transform(__import__("mathutils").Matrix.LocRotScale(Vector(at), __import__("mathutils").Euler((math.radians(-28), 0, 0)), Vector((1.25, 1.25, 1.25))))
    C.set_weights(br, lambda i, p: {"spine_03": 1.0})
    pieces.append(br)
    runs = []
    for s in (1, -1):
        x = 0.094 * s
        y = bv.ray_cast(Vector((x, -0.5, 1.448)), Vector((0, 1, 0)))[0].y - 0.013
        runs.append((np.linspace((x - 0.018 * s, y - 0.001, 1.440), (x + 0.016 * s, y + 0.004, 1.456), 5), [0.0050, 0.0030, 0.0032, 0.0030, 0.0020], 1))
    pins = tubes("Goddess_Pins", runs, 6, "bronze")
    C.transfer_weights(pins, up, 0)
    pieces.append(pins)
    hp = B.pts(hands)
    q = hp[(hp[:, 0] > 0.588) & (hp[:, 0] < 0.612)]
    c, r = (q.min(0) + q.max(0)) / 2, (q.max(0) - q.min(0)) / 2 + 0.0045
    a = np.linspace(0, 2 * math.pi, 21)
    ring = tubes("Goddess_Bracelet", [(np.stack([np.full(21, 0.597), c[1] + r[1] * np.cos(a), c[2] + r[2] * np.sin(a)], 1), [0.0042] * 21, 1)], 6, "bronze")
    C.set_weights(ring, lambda i, p: {"lowerarm_l": 1.0})
    pieces.append(ring)
    for o in pieces:
        o.data.materials.clear()
        o.data.materials.append(A)
        for p in o.data.polygons:
            p.material_index = 0
    for o in (ho, e, b):
        o.data.materials.clear()
        o.data.materials.append(A)
        for p in o.data.polygons:
            p.material_index = 0
    ck.data.materials.append(CL)
    for o in fur:
        o.data.materials.append(GO)
    for o in pieces + [ck] + fur:
        for p in o.data.polygons:
            p.use_smooth = True
        o.parent = arm
        o.modifiers.new("Armature", "ARMATURE").object = arm
    bpy.data.objects.remove(ref)
    for n in [o.name for o in bpy.data.objects if o.type == "MESH" and ("Ranger" in o.name or o.name == "Icosphere")]:
        bpy.data.objects.remove(D(n))
    st = spear(A)
    arm.data.pose_position = "POSE"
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
    print("GODDESS_OUT", out, os.path.getsize(out), "bytes")


main()
