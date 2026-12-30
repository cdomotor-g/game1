"""Ariadne, princess of Crete, for the Labyrinth story: built on the pack's woman (`ranger-woman`), of whom only the bones, the seven movements and the head are kept.

    python tools/blender/bpy_run.py tools/blender/characters/build_ariadne.py -- [--out file.glb] [--plain]      (--plain: without the baked shade, quicker)

Look sheet and spec: docs/art/sheets/character-ariadne.md. Her arms and hands are Athena's (athena_goddess_body.py), the surface her skirt hangs on is Penelope's (penelope_cloth.py); her five tiers, sleeves and sash are in
ariadne_cloth.py, her hair and the gold band in ariadne_hair.py, the paint in ariadne_paint.py. The ball of red thread in her right hand is a piece by itself (node "Ariadne_Thread"), so the game can show her with it or without.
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
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def borrow(name):
    """another figure's script as a module, without running it"""
    src = open(os.path.join(HERE, name)).read()
    assert src.rstrip().endswith("\nmain()"), name + " has moved on"
    m = types.ModuleType(name[:-3] + "_parts")
    m.__file__ = os.path.join(HERE, name)
    sys.modules[m.__name__] = m
    exec(compile(src.rstrip()[:-len("main()")], m.__file__, "exec"), m.__dict__)
    return m


PB = borrow("build_penelope.py")                                                 # first: it lays out the paint for Penelope, and ariadne_paint lays it out again for her
import athena_goddess_body as B  # noqa: E402
import athena_goddess_cloth as K  # noqa: E402
import athena_goddess_hair as AH  # noqa: E402
import build_corin_vale as C  # noqa: E402
import penelope_cloth as Q  # noqa: E402
import penelope_hair as PH  # noqa: E402
import ariadne_cloth as W  # noqa: E402
import ariadne_hair as H  # noqa: E402
import ariadne_paint as P  # noqa: E402

A = PB.A
SRC = "assets/models/quaternius-universal-people/ranger-woman.glb"
OUT = "tools/blender/characters/staged/ariadne.glb"
TMP = os.path.join(os.environ.get("TEMP", "/tmp"), "ariadne")
os.makedirs(TMP, exist_ok=True)
D = lambda n: bpy.data.objects[n]
TAU = 2 * math.pi
tubes, tris, grid = A.tubes, A.tris, PB.grid
bvh = lambda o: BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])


class Together:
    """several shapes as one, for a ray from outside"""

    def __init__(self, *trees):
        self.t = trees

    def ray_cast(self, o, d, *a):
        h = [t.ray_cast(Vector(o), Vector(d)) for t in self.t]
        h = [q for q in h if q[0] is not None]
        return min(h, key=lambda q: q[3]) if h else (None, None, None, None)


# ------------------------------------------------------------------ bodice and sleeves
NECK = (0.0, 0.036, 0.106, 0.106, 0.072)                                         # the round neckline seen from above: middle x, y; half width, front, back


def in_neck(x, y, k=1.0):
    cx, cy, a, f, b = NECK
    return ((x - cx) / (a * k)) ** 2 + ((y - cy) / ((f if y < cy else b) * k)) ** 2 < 1


def gown_top(up, ref):
    """bodice and sleeves in one: her own skin let out, bloused over the sash and gathered there; from the shoulder out it takes the sleeve's own shape"""
    o = up.copy()
    o.data = up.data.copy()
    o.name = o.data.name = "Ariadne_Gown"
    bpy.context.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    co = {}
    for v in bm.verts:
        x, y, z = v.co
        ax = abs(x)
        arm = min(1.0, max(0.0, (ax - 0.150) / 0.06))
        body = np.interp(z, [1.085, 1.150, 1.190, 1.225, 1.270, 1.340, 1.420, 1.50], [0.004, 0.008, 0.020, 0.021, 0.014, 0.0085, 0.0055, 0.005])
        th = math.atan2(x, -(y - 0.01))
        g = math.exp(-((z - 1.190) / 0.050) ** 2) * (1 - arm)
        off = body * (1 - arm) + 0.012 * arm
        off += 0.0052 * g * (abs(math.cos(th * 13 + 0.6 * math.sin(3 * th))) ** 0.8 - 0.4)                           # gathers above the sash
        off += 0.0022 * (1 - arm) * math.sin(x * 60 + z * 40) * np.interp(z, [1.22, 1.30, 1.42], [0, 1, 0.3])        # and it is cloth, not skin
        co[v] = v.co + v.normal * off
    for v, p in co.items():
        v.co = p
    for _ in range(3):
        bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    for v in bm.verts:                                                           # the sleeve
        ax = abs(v.co.x)
        if ax > 0.165:
            s = 1 if v.co.x > 0 else -1
            a = math.atan2(v.co.z - W.AZ, v.co.y - W.AY)
            k = min(1.0, (ax - 0.165) / 0.055)
            k = k * k * (3 - 2 * k)
            r = float(W.sleeve_r(ax, np.array([a]), s)[0])
            v.co.y += (W.AY + r * math.cos(a) - v.co.y) * k
            v.co.z += (W.AZ + r * math.sin(a) - v.co.z) * k
    gone = [f for f in bm.faces if abs(f.calc_center_median().x) > 0.386 or f.calc_center_median().z < 1.100 or (f.calc_center_median().z > 1.38 and in_neck(f.calc_center_median().x, f.calc_center_median().y))]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    cx, cy, a, f, b = NECK
    for v in bm.verts:                                                           # the neckline's own edge, true to the oval
        if v.is_boundary and v.co.z > 1.38 and abs(v.co.x) < 0.14:
            fb = f if v.co.y < cy else b
            k = 1.025 / math.hypot((v.co.x - cx) / a, (v.co.y - cy) / fb)
            v.co.x, v.co.y = cx + (v.co.x - cx) * k, cy + (v.co.y - cy) * k
    bm.to_mesh(o.data)
    bm.free()
    B.apply(o, "DECIMATE", ratio=3000 / (2 * len(o.data.polygons)))
    o.vertex_groups.clear()
    C.transfer_weights(o, ref, 3)

    def uv(p, q):
        c = sum(q, Vector()) / len(q)
        if abs(c.x) > 0.175:                                                     # a sleeve: along it, and round it in two halves
            back = c.y > 0.056
            return [P.at("gown", (abs(v.x) - 0.15) * 1.7 + (0.5 if back else 0), 0.02 + 0.44 * (v.z - 1.32) / 0.19, 0.5) for v in q]
        back = c.y > 0.02
        return [P.at("gown", 0.25 + v.x * 1.30 + (0.5 if back else 0), 0.49 + (v.z - 1.08) * 1.15, 0.5) for v in q]
    A.uvs(o, uv)
    return o


def cuffs(gown):
    """the slate band at the sleeve's end, turned in over its edge, and the sleeve's dark inside behind it"""
    out = []
    M = 33
    e = W.SLEEVE_END
    for s in (1, -1):
        G = W.sleeve_rows([(e - 0.044, 0.0005), (e - 0.043, 0.0032), (e - 0.024, 0.0036), (e - 0.004, 0.0036), (e, 0.0014), (e - 0.004, -0.0010)], s, M)
        v = [1.0, 0.985, 0.50, 0.06, 0.02, 0.0]
        o = grid("Ariadne_Cuff_%s" % ("l" if s > 0 else "r"), G, lambda j, i: P.at("cuff", i, v[int(round(j * 5))]), flip=s > 0)
        C.transfer_weights(o, gown, 1)
        out.append(o)
        G = W.sleeve_rows([(e - 0.004, -0.0012), (e - 0.040, -0.0040), (e - 0.090, -0.0080), (e - 0.130, -0.0150)], s, M)
        o = grid("Ariadne_SleeveIn_%s" % ("l" if s > 0 else "r"), G, lambda j, i: P.at("gown", 0.45 - 0.25 * j, 0.04 + 0.40 * abs(i * 2 - 1), 0.5), flip=s < 0)
        C.transfer_weights(o, gown, 1)
        out.append(o)
    return out


def neckband(gown_bv, ref):
    """a narrow slate edge lying on the neckline"""
    M = 45
    th = np.linspace(0, TAU, M)
    cx, cy, a, f, b = NECK
    rows = []
    for k, up in ((1.105, -0.0010), (1.095, 0.0028), (1.03, 0.0036), (0.968, 0.0026), (0.968, -0.0045)):
        p = []
        for t in th:
            x, y = cx + a * k * math.sin(t), cy - (f if math.cos(t) > 0 else b) * k * math.cos(t)
            r = max(k, 1.05)
            h = gown_bv.ray_cast(Vector((cx + a * r * math.sin(t), cy - (f if math.cos(t) > 0 else b) * r * math.cos(t), 1.62)), Vector((0, 0, -1)))[0]
            p.append((x, y, h.z if h else np.nan))
        p = np.array(p)
        bad = np.isnan(p[:, 2])
        p[bad, 2] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), p[~bad, 2])
        for _ in range(4):
            z = p[:-1, 2]
            p[:-1, 2] = (np.roll(z, 1) + 2 * z + np.roll(z, -1)) / 4
            p[-1] = p[0]
        p[:, 2] += up + 0.0020 * max(0, 1.05 - k) / 0.1
        rows.append(p)
    o = grid("Ariadne_Neckband", rows, lambda j, i: P.at("trim", (i * 2) % 1.0001, 0.05 + 0.9 * j), flip=True)
    C.transfer_weights(o, ref, 2)
    return o


# ------------------------------------------------------------------ sash
def sash(S, gown_bv):
    """wound round her over the foot of the bodice and the head of the skirt; -> the band, and a function giving its surface in front"""
    M, R = 49, 11
    th = math.pi + TAU * np.linspace(0, 1, M)
    lo, hi = W.SASH
    vv = np.r_[0, 0, np.linspace(0, 1, R - 4), 1, 1]
    # what lies under it: bodice above, the first tier's top below
    base = np.zeros((9, M))
    zz = np.linspace(lo, hi, 9)
    c = np.array([0, 0.004])
    for j, z in enumerate(zz):
        for i, t in enumerate(th):
            d = Vector((math.sin(t), -math.cos(t), 0))
            h = gown_bv.ray_cast(Vector((c[0], c[1], z)) + d * 0.4, -d)
            r1 = 0.4 - h[3] if h[0] is not None and h[3] < 0.36 else 0
            w = PB.waist(min(z, 1.10), np.array([t]), 0.012)[0]
            base[j, i] = max(r1, np.hypot(w[0], w[1] - c[1]) if z < 1.13 else 0)
    for _ in range(12):                                                          # pulled tight: no hollow
        m = np.maximum(base[:, :-1], (np.roll(base[:, :-1], 1, 1) + np.roll(base[:, :-1], -1, 1)) / 2)
        m[1:-1] = np.maximum(m[1:-1], (m[:-2] + m[2:]) / 2)
        base[:, :-1] = m
        base[:, -1] = base[:, 0]
    for _ in range(3):
        m = base[:, :-1]
        base[:, :-1] = (np.roll(m, 1, 1) + 2 * m + np.roll(m, -1, 1)) / 4
        base[:, -1] = base[:, 0]

    def surf(t, v, off):
        z = lo + (hi - lo) * v
        j = np.interp(z, zz, np.arange(9))
        col = np.interp((t - math.pi) / TAU % 1.0000001, np.linspace(0, 1, M), np.arange(M))
        r = K.resample(base[..., None], np.asarray(j, float), np.asarray(col, float))[..., 0] + off
        return np.stack([r * np.sin(t), c[1] - r * np.cos(t), np.broadcast_to(z, r.shape) + 0.004 * np.sin(t + 0.5) + 0.002 * np.sin(3 * t)], -1)
    rows, V = [], []
    for j, v in enumerate(vv):
        k = {0: -0.004, 1: 0.004, len(vv) - 2: 0.004, len(vv) - 1: -0.005}.get(j)
        off = np.full(M, k) if k is not None else 0.0060 + 0.0062 * W.wraps(th, np.full(M, v))
        rows.append(surf(th, np.full(M, v), off))
        V.append(v)
    o = grid("Ariadne_Sash", rows, lambda j, i: P.cloth_at("sash", i, V[int(round(j * (len(V) - 1)))]), flip=False)
    C.set_weights(o, HIPS)
    return o, surf


HIPS = lambda i, p: {"pelvis": max(0, min(1, (1.150 - p.z) / 0.11)), "spine_01": max(0, min(1, (p.z - 1.040) / 0.11))}


def knot(S, surf):
    """a flat knot at the front of the sash and its two ends, which lie on the tiers and go where they go"""
    y = surf(np.array([TAU]), np.array([0.5]), 0.010)[0]
    c = np.array([0.0, y[1] - 0.010, (W.SASH[0] + W.SASH[1]) / 2 + 0.004])
    print("KNOT", c.round(3))
    runs = [(c + np.array([(-0.046, 0.014, 0.012), (-0.026, 0.002, 0.008), (0.0, -0.006, 0.002), (0.024, 0.002, -0.006), (0.042, 0.014, -0.012)]), [0.013, 0.0200, 0.0235, 0.0200, 0.013], 2),
            (c + np.array([(0.012, 0.013, 0.038), (0.008, -0.010, 0.032), (0.000, -0.022, 0.004), (-0.004, -0.012, -0.028), (-0.004, 0.010, -0.040)]), [0.012, 0.0165, 0.0190, 0.0165, 0.012], 2)]
    lump = tubes("Ariadne_Knot", runs, 8, "knot")
    C.set_weights(lump, HIPS)
    out = [lump]
    for k, (s0, s1, z1, wd) in enumerate(((0.496, 0.474, 0.566, 0.094), (0.508, 0.552, 0.700, 0.088))):            # her right end, long, and her left one
        R, M = 15, 9
        t = np.linspace(0, 1, R)
        z = 1.108 + (z1 - 1.108) * t
        a = np.linspace(-1, 1, M)
        slant = (0.034 if k == 0 else -0.026) * np.clip((t - 0.80) / 0.2, 0, 1)
        zz = z[:, None] + slant[:, None] * a[None, :]
        w = wd * (0.40 + 0.60 * np.clip(t / 0.75, 0, 1) ** 0.8)
        around = 1.0 + 0.45 * np.clip((1.10 - z) / 0.5, 0, 1)                    # how far round her a whole turn is there, in metres
        s = (s0 + (s1 - s0) * t ** 0.9)[:, None] + a[None, :] * (w / 2 / around)[:, None]
        P0, n, wt = S.at(S.row(np.minimum(zz, 1.0999)), s)
        env = W.outside(np.linspace(1.10, 0.45, 60))
        for _ in range(10):                                                      # it hangs from the edge of one tier to the next
            env[1:-1] = np.maximum(env[1:-1], (env[:-2] + env[2:]) / 2)
        off = np.interp(-zz, -np.linspace(1.10, 0.45, 60), env) + 0.0075 + 0.0045 * k
        top = np.clip(1 - t / 0.10, 0, 1)[:, None]
        off = off + 0.012 * top + 0.0135 * W.end_fold(a[None, :], t[:, None], k) * np.clip(t * 4, 0.4, 1)[:, None]
        G = P0 + n * off[..., None]
        G[..., 2] = np.where(zz > 1.0999, zz, G[..., 2])
        o = K.grid_mesh("Ariadne_SashEnd%d" % k, G, wt, S.bones, np.array([[P.cloth_at("end%d" % k, i, 1 - j) for i in np.linspace(0, 1, M)] for j in t]))
        out.append(o)
    return out


# ------------------------------------------------------------------ gold, slippers, thread
LABRYS = [(0.0045, 0.030), (0.0045, 0.0125), (0.013, 0.0135), (0.026, 0.0205), (0.036, 0.0300), (0.0405, 0.0130), (0.0405, -0.0090), (0.034, -0.0270), (0.024, -0.0170), (0.012, -0.0100), (0.0045, -0.0095), (0.0045, -0.030)]


def pendant(front, solid):
    """a small double axe on ONE cord: down from both sides of her neck to a ring on its haft"""
    out = LABRYS + [(-x, z) for x, z in LABRYS[::-1]]
    zc = 1.322
    ys = [front.ray_cast(Vector((x, -0.5, zc + dz)), Vector((0, 1, 0)))[0].y for x in (-0.03, 0, 0.03) for dz in (-0.02, 0, 0.02)]
    y = min(ys) - 0.0020
    ax = A.plate("Ariadne_Pendant", [(x, z + zc) for x, z in out], 0.0045, "gold", 0.0012)
    lay = ax.data.uv_layers.active
    for l in ax.data.loops:
        v = ax.data.vertices[l.vertex_index].co
        lay.data[l.index].uv = P.at("gold", 0.5 + 0.10 * v.y / 0.0045 + v.x * 1.5, 0.5 + (v.z - zc) * 1.2)
    for v in ax.data.vertices:
        v.co.y += y
    ring = tubes("Ariadne_PendantRing", [(np.array([(0, y - 0.003, zc + 0.028), (0.0, y - 0.0045, zc + 0.033), (0, y - 0.003, zc + 0.038)]), [0.0035, 0.0052, 0.0035], 1)], 6, "gold")
    # the cord: seen from above a loop round her neck; it lies on whatever is under it
    m = 45
    t = np.linspace(-1, 1, m)
    a = np.abs(t)
    x = np.sign(t) * np.interp(a, [0, 0.35, 0.62, 0.80, 1.0], [0.0025, 0.036, 0.066, 0.058, 0.0])
    z = np.interp(a, [0, 0.35, 0.62, 0.80, 1.0], [zc + 0.034, 1.425, 1.495, 1.512, 1.514])
    back = np.interp(a, [0.55, 0.66, 0.80, 1.0], [0, 0.020, 0.090, 0.115])
    p = []
    for i in range(m):
        if a[i] < 0.58:
            h = solid.ray_cast(Vector((x[i], -0.5, z[i])), Vector((0, 1, 0)))[0]
            p.append((x[i], h.y - 0.0052, z[i]))
        else:
            d = Vector((x[i] * 1.2, back[i] - 0.040, 0)).normalized()
            q = Vector((0, 0.040, z[i]))
            h = solid.ray_cast(q + d * 0.3, -d)[0]
            h = h if h else q + d * 0.06
            p.append((h + d * 0.0030)[:])
    p = np.array(p)
    for sg in (1, -1):                                                           # it hangs straight from her collar to the ring, off the cloth between
        f = np.flatnonzero((np.sign(t) == sg) & (p[:, 2] < 1.436) | (t == 0))
        z1 = p[f, 2].max()
        y1 = p[f[np.argmax(p[f, 2])], 1]
        k = (z1 - p[f, 2]) / (z1 - zc - 0.034)
        p[f, 1] = np.minimum(p[f, 1], y1 + (y - 0.0045 - y1) * k) - 0.0030 * np.sin(math.pi * np.clip(k, 0, 1))
    for _ in range(3):
        p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
    cord = tubes("Ariadne_PendantCord", [(p, np.full(m, 0.0022), 16)], 4, "cord")
    return [ax, ring], cord


def gold_band(place):
    p, d = place
    tg = np.gradient(p, axis=0)
    tg[0] = tg[-1] = p[1] - p[-2]
    tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    sd = np.cross(tg, d)
    sd /= np.linalg.norm(sd, axis=1, keepdims=True)
    rows = [p + sd * w - d * h for w, h in ((0.0062, 0.0050), (0.0056, 0.0), (0.0, -0.0014), (-0.0056, 0.0), (-0.0062, 0.0050))]
    o = grid("Ariadne_Band", rows, lambda j, i: P.at("gold", 1 - abs((i * 6) % 2 - 1), 0.1 + 0.8 * j))
    C.set_weights(o, lambda i, q: {"Head": 1.0})
    return o


def earrings(ho):
    """small drops, as on the sheet"""
    V = np.array([v.co[:] for v in ho.data.vertices])
    runs = []
    for s in (1, -1):
        q = V[(V[:, 0] * s > 0.066) & (V[:, 2] < 1.640) & (V[:, 2] > 1.600)]
        q = q[np.argsort(q[:, 2])[:6]].mean(0)
        print("EAR LOBE", q.round(4))
        x, y, z = q[0] + 0.004 * s, q[1] - 0.001, q[2] + 0.002
        runs.append((np.array([(x, y, z + 0.004), (x + 0.002 * s, y, z), (x + 0.002 * s, y, z - 0.008), (x + 0.002 * s, y, z - 0.014), (x + 0.002 * s, y, z - 0.021), (x + 0.002 * s, y, z - 0.027), (x + 0.002 * s, y, z - 0.029)]),
                     [0.0014, 0.0016, 0.0014, 0.0036, 0.0058, 0.0040, 0.0008], 1))
    o = tubes("Ariadne_Earrings", runs, 6, "gold")
    C.set_weights(o, lambda i, p: {"Head": 1.0})
    return o


def slippers():
    """Penelope's low shoes without their laces, cut lower on the ankle"""
    keep_src = PB.shoes
    import inspect
    src = inspect.getsource(keep_src)
    assert "for y in (-0.052, -0.034, -0.016):" in src and "0.078 + 0.012" in src
    src = src.replace("for y in (-0.052, -0.034, -0.016):", "for y in ():").replace("0.078 + 0.012", "0.070 + 0.014").replace("Penelope_Shoe", "Ariadne_Slipper")
    ns = dict(PB.__dict__)
    exec(src, ns)
    return ns["shoes"]()


def thread():
    """the ball of red thread under her right hand, wound this way and that, with one end hanging. In the bind pose her arm points out to her right, so what hangs when she stands runs outward here, and bends back a little:
    when she runs with her forearm level it then falls instead of sticking out before her"""
    c, R = np.array(BALL), 0.062
    V, F, U = [], [], []

    def ball(p, q, ax, lo, hi, m, k, r):
        b = len(V)
        for j in range(k):
            e = lo + (hi - lo) * j / (k - 1)
            rr = r + (0.0 if 0 < j < k - 1 else -0.004)
            for i in range(m):
                t = TAU * i / m
                V.append(c + ((p * math.cos(t) + q * math.sin(t)) * math.cos(e) + ax * math.sin(e)) * rr)
        for j in range(k - 1):
            for i in range(m):
                i2 = (i + 1) % m
                f = (b + j * m + i, b + j * m + i2, b + (j + 1) * m + i2, b + (j + 1) * m + i)
                F.append(f)
                g = lambda a, y: P.at("thread", abs((a * 4 / m) % 2 - 1), (0.04 + 0.92 * y / (k - 1)) * min(1, abs(hi - lo) / 2.4))
                U.append([g(i, j), g(i + 1, j), g(i + 1, j + 1), g(i, j + 1)])
    e = np.eye(3)
    ball(e[0], e[1], e[2], -1.45, 1.45, 14, 8, R)
    for k, ax in enumerate(((0.75, 0.62, 0.25), (-0.60, 0.70, 0.40), (0.10, 0.80, -0.60), (0.9, -0.2, -0.45))):
        ax = np.array(ax) / np.linalg.norm(ax)
        p = np.cross(ax, [0.3, 0.2, 0.9])
        p /= np.linalg.norm(p)
        ball(p, np.cross(ax, p), ax, -0.30, 0.30, 16, 3, R + 0.0022 + 0.0014 * k)
    o = B.new_mesh("Ariadne_ThreadBall", np.array(V), F)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median() - Vector(c)) < 0:
            f.normal_flip()
    bm.to_mesh(o.data)
    bm.free()
    lay = o.data.uv_layers.new(name="UVMap")
    for f, u in zip(o.data.polygons, U):
        by = {v: q for v, q in zip(F[f.index], u)}
        for l in f.loop_indices:
            lay.data[l].uv = by[o.data.loops[l].vertex_index]
    t = np.linspace(0, 1, 20)
    ln = 0.215
    x = c[0] - 0.030 - (R - 0.026) * np.clip(t / 0.10, 0, 1) - ln * t
    y = c[1] - 0.034 + 0.034 * t ** 2 + 0.0085 * np.sin(t * 15) * np.clip(t * 4, 0, 1)
    z = c[2] + 0.004 + 0.0060 * np.sin(t * 11 + 1) * np.clip(t * 4, 0, 1)
    end = tubes("Ariadne_ThreadEnd", [(np.stack([x, y, z], 1), np.full(20, 0.0027), 6)], 4, "thread")
    # and two slack turns that have slipped on the ball
    a = np.linspace(0, TAU, 21)
    runs = []
    for q, tilt in ((0.066, 0.5), (0.067, -0.7)):
        d = np.stack([np.cos(a) * math.cos(tilt), np.sin(a), np.cos(a) * math.sin(tilt)], 1)
        runs.append((c + d * (q + 0.004 * np.sin(2 * a + tilt))[:, None], np.full(21, 0.0021), 8))
    slack = tubes("Ariadne_ThreadSlack", runs, 4, "thread")
    o = B.join([o, end, slack], "Ariadne_Thread")
    o.vertex_groups.clear()
    C.set_weights(o, lambda i, p: {"hand_r": 1.0})
    return o


BALL = (-0.742, 0.040, 1.345)


# ------------------------------------------------------------------ the shade
def shade(arm, atlas, cloth, on_atlas, on_cloth):
    """the soft shadows of cloth on cloth, painted in: under every tier's edge, under the sash and its ends, in the sleeves, under the hair"""
    V = PB.borrow("build_villager_rebuild.py", None)
    arm.animation_data_create()
    arm.animation_data.action = bpy.data.actions["Idle_Loop"]
    if getattr(arm.animation_data.action, "slots", None):
        arm.animation_data.action_slot = arm.animation_data.action.slots[0]
    bpy.context.scene.frame_set(8)
    bpy.context.view_layer.update()
    names = [o.name for o in bpy.data.objects if o.type == "MESH" and o.name not in ("Eyes", "Ariadne_Tendrils", "Ariadne_Thread")]
    res = V.vertex_ao(on_atlas + on_cloth, names, rays=40, dist=0.10)
    S = P.N
    for img, group, tint in ((atlas, on_atlas, np.array([0.50, 0.54, 0.56])), (cloth, on_cloth, np.array([0.52, 0.56, 0.58]))):
        acc, cnt = np.zeros((S, S)), np.zeros((S, S))
        for n in group:
            ao, _, o = res[n]
            if n == "Superhero_Female":                                          # no shade at the foot of her neck: the bare skin it meets has none
                ao = 1 - (1 - np.asarray(ao)) * np.interp([v.co.z for v in D(n).data.vertices], [1.530, 1.580], [0, 1])
            if "Cuff" in n or "Neckband" in n:                                   # their folded inner sides share the paint: let those not blacken the edge you see
                ao = 1 - 0.35 * (1 - np.asarray(ao))
            a, c = V.raster_ao(res, o, ao, (S, S))
            acc += a
            cnt += c
        occ = np.where(cnt > 0, acc / np.maximum(cnt, 1), 1.0)
        img[..., :3] *= 1 - tint * (1 - np.clip(occ * 1.12, 0, 1))[..., None]
    arm.animation_data.action = None
    bpy.context.scene.frame_set(0)


def finish(src, dst):
    b = open(src, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    for m in j["materials"]:
        m["doubleSided"] = True
        if m["name"] == "Ariadne_Cloth":
            m.update(alphaMode="MASK", alphaCutoff=0.5)
        else:
            m.pop("alphaMode", None)
    t = json.dumps(j, separators=(",", ":")).encode()
    t += b" " * (-len(t) % 4)
    rest = b[20 + n:]
    open(dst, "wb").write(b"glTF" + struct.pack("<II", 2, 20 + len(t) + len(rest)) + struct.pack("<I", len(t)) + b"JSON" + t + rest)


def skin_parts(up, face, hands, ref):
    """of her skin only the neck, the top of the breast and the forearms are ever seen"""
    bm = bmesh.new()
    bm.from_mesh(up.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not (abs(f.calc_center_median().x) > 0.330 or (f.calc_center_median().z > 1.37 and in_neck(f.calc_center_median().x, f.calc_center_median().y, 1.12)))], context="FACES")
    bm.to_mesh(up.data)
    bm.free()
    B.apply(up, "DECIMATE", ratio=1700 / (2 * len(up.data.polygons)))
    hb = bvh(hands)
    n = 0
    for v in up.data.vertices:                                                   # the forearm widens or narrows to the hand's own wrist: no step where they meet
        x = abs(v.co.x)
        if x > 0.530:
            s = math.copysign(1, v.co.x)
            c, d = Vector((s * 0.616, 0.052, 1.414)), Vector((0, v.co.y - 0.052, v.co.z - 1.414))
            r, h = d.length, hb.ray_cast(c, d.normalized(), 0.08)
            if h[0] is not None and r > 1e-4:
                k = min(1.0, (x - 0.530) / 0.065)
                k = k * k * (3 - 2 * k)
                q = r + (h[3] - 0.0006 - r) * k
                v.co.y, v.co.z = 0.052 + d.y / r * q, 1.414 + d.z / r * q
                n += 1
    print("WRIST fitted", n, "forearm to", round(max(abs(v.co.x) for v in up.data.vertices), 4))
    for v in up.data.vertices:                                                   # under the bodice it lies deeper, or it comes through where the cloth lies flat
        if v.co.z > 1.33 and abs(v.co.x) < 0.2:
            cx, cy, a, f, b = NECK
            q = math.hypot((v.co.x - cx) / a, (v.co.y - cy) / (f if v.co.y < cy else b))
            v.co -= v.normal * 0.010 * max(0.0, min(1.0, (q - 0.99) / 0.06))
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
    for o in (up, hands):                                                        # forearm and hand turn into each other over the wrist's length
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


def legs():
    out = []
    for s in (1, -1):
        V, F, T = B.lower(s)
        F = [f for f in F if T[f[0]] == "leg" and max(V[i][2] for i in f) < 0.27]
        V = np.array([v[:] for v in V], float)
        calf = np.clip((V[:, 2] - 0.15) / 0.05, 0, 1)[:, None]                   # a slimmer calf than the shape's own, so that it stays inside her skirt when she runs
        V[:, :2] += ([[0.111 * s, 0.055]] - V[:, :2]) * 0.20 * calf
        o = B.new_mesh("Ariadne_Leg_%s" % "rl"[s > 0], V, F)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()
        A.uvs(o, lambda p, q: [P.at("skin", 0.3 + v.x * s + 1.5 * v.y, v.z / 1.0) for v in q])
        C.set_weights(o, lambda i, p: B.leg_weights(p, s, "leg"))
        out.append(o)
    return out


# where her lips and the colour in her cheeks are, (strength, breadth, points (x, z)), one side
LIPS = [(0.80, 7.0, [(0.0000, 1.5945), (0.0080, 1.5950), (0.0150, 1.5935), (0.0205, 1.5915)]), (0.75, 7.0, [(0.0000, 1.5865), (0.0080, 1.5865), (0.0140, 1.5885)])]
CHEEK = [(0.85, 26, [(0.034, 1.628), (0.046, 1.634), (0.055, 1.642)])]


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
    hands.name = "Ariadne_Hands"
    lay = hands.data.uv_layers.active
    U = np.array([l.uv[:] for l in lay.data])
    lo, hi = np.maximum(U.min(0) - 0.004, 0), np.minimum(U.max(0) + 0.004, 1)
    for l in lay.data:
        l.uv = P.at("hands", (l.uv[0] - lo[0]) / (hi[0] - lo[0]), (l.uv[1] - lo[1]) / (hi[1] - lo[1]), 0.5)
    face = D("Superhero_Female")
    for v in face.data.vertices:                                                 # the corners of her mouth a little up: she has already thought of the answer
        x, y, z = v.co
        v.co.z += 0.0026 * math.exp(-((abs(x) - 0.021) / 0.008) ** 2 - ((z - 1.5900) / 0.0075) ** 2) * (y < -0.03)
    atlas = P.atlas(skin, htex, (lo[0], lo[1], hi[0], hi[1]), A.neck_mask(face), AH.brow_hairs(face), AH.lids(face), PH.marks(face, LIPS, 5), PH.marks(face, CHEEK, 26))
    cloth = P.cloths()

    up = PB.whole_upper(D("Female_Ranger_Arms"), B.pts(hands))
    up.name = "Ariadne_Skin"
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
    skin_parts(up, face, hands, ref)
    on_atlas = [up, hands, gown] + cuffs(gown) + legs() + slippers()
    bm = bmesh.new()                                                             # the head's neck cut level: Athena's cut leaves whole triangles, a ragged edge
    bm.from_mesh(face.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 1.5085), plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(face.data)
    bm.free()
    ho, e, b = A.head(None)
    for l in b.data.uv_layers.active.data:                                       # her lashes are her hair's black, not a painted line
        l.uv = P.at("brow", 0.4 + 0.2 * (l.uv[0] % 0.3), 0.08 + 0.1 * (l.uv[1] % 0.3))
    bgown, bup = bvh(gown), bvh(up)
    both = Together(bgown, bup)
    locks, place, hit = H.hair(ho, both, C.set_weights)
    on_atlas += locks
    on_atlas.append(gold_band(place))
    on_atlas.append(earrings(ho))
    br = AH.brows(ho)
    br.name = "Ariadne_Brows"
    C.set_weights(br, lambda i, p: {"Head": 1.0})
    on_atlas.append(br)
    band = neckband(bgown, ref)
    on_atlas.append(band)
    axe, cord = pendant(Together(bgown), Together(bgown, bup, bvh(band), bvh(ho)))
    C.transfer_weights(cord, ref, 2)
    low = cord.copy()                                                            # where it lies on the bodice it takes the bodice's own weights
    low.data = cord.data.copy()
    bpy.context.collection.objects.link(low)
    C.transfer_weights(low, gown, 3)
    c = np.array([0, axe[0].data.vertices[0].co.y, 1.330])                       # the axe goes as a whole with the cloth it lies on, and the foot of the cord with it
    near = np.argsort(((B.pts(gown) - c) ** 2).sum(1))[:8]
    rest = {}
    for i in near:
        for g in gown.data.vertices[i].groups:
            n = gown.vertex_groups[g.group].name
            rest[n] = rest.get(n, 0) + g.weight / 8
    rest = dict(sorted(rest.items(), key=lambda q: -q[1])[:4])
    rest = {n: w / sum(rest.values()) for n, w in rest.items()}
    for o in axe:
        C.set_weights(o, lambda i, p: rest)

    def eased(i, p):
        k = float(np.clip((p.z - 1.355) / 0.04, 0, 1))
        on = cord if p.z > 1.445 else low
        w = {on.vertex_groups[g.group].name: g.weight * k for g in on.data.vertices[i].groups}
        for n, q in rest.items():
            w[n] = w.get(n, 0) + q * (1 - k)
        return w
    w = [eased(v.index, v.co) for v in cord.data.vertices]
    bpy.data.objects.remove(low)
    cord.vertex_groups.clear()
    C.set_weights(cord, lambda i, p: w[i])
    on_atlas += axe + [cord]
    arm.data.pose_position = "POSE"
    S = Q.Skirt(arm, ref)
    W.ease(S, int(os.environ.get("EASE", 10)))
    on_cloth = [W.tier(S, k, lambda a, b, n=t[0]: P.cloth_at(n, a, b)) for k, t in enumerate(W.TIERS)]
    sa, surf = sash(S, bgown)
    kn = knot(S, surf)
    on_cloth += [sa] + kn[1:]
    on_atlas.append(kn[0])
    on_atlas.append(thread())
    for n in [o.name for o in bpy.data.objects if o.type == "MESH" and ("Ranger" in o.name or o.name in ("Icosphere", "ref"))]:
        bpy.data.objects.remove(D(n))
    heads = [ho, e, b]
    for o in on_atlas + on_cloth:
        for p in o.data.polygons:
            p.use_smooth = True
        o.parent = arm
        o.modifiers.new("Armature", "ARMATURE").object = arm
    if "--plain" not in argv:
        no = ("Tendrils", "Brows", "Skin", "SleeveIn", "Knot", "Band", "Ear", "Pendant", "Hands", "Thread", "Ringlets", "HairBehind", "Rolls", "Locks", "Leg_")       # they share a tile, or have too few points to carry a shadow
        shade(arm, atlas, cloth, [o.name for o in on_atlas if not any(k in o.name for k in no)] + [ho.name], [o.name for o in on_cloth])
    MA = C.make_material("Ariadne_Atlas", C.save_image("ariadne_atlas", np.clip(atlas, 0, 1), os.path.join(TMP, "ariadne_atlas.jpg"), "JPEG"), 0.86)
    MC = C.make_material("Ariadne_Cloth", C.save_image("ariadne_cloth", np.clip(cloth, 0, 1), os.path.join(TMP, "ariadne_cloth.png"), "PNG"))
    for group, m in ((on_atlas + heads, MA), (on_cloth, MC)):
        for o in group:
            o.data.materials.clear()
            o.data.materials.append(m)
            for p in o.data.polygons:
                p.material_index = 0
    total = 0
    for o in bpy.data.objects:
        if o.type == "MESH":
            total += tris(o)
            print("PIECE %-22s %5d" % (o.name, tris(o)))
    print("TRIANGLES", total)
    bpy.ops.object.select_all(action="SELECT")
    tmp = out + ".raw.glb"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=tmp, export_format="GLB", use_selection=True, export_yup=True, export_apply=False, export_materials="EXPORT", export_image_format="AUTO",
                              export_cameras=False, export_lights=False, export_skins=True, export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_vertex_color="NONE")
    finish(tmp, out)
    os.remove(tmp)
    print("ARIADNE_OUT", out, os.path.getsize(out), "bytes")


main()
