"""The parts kit: takes the finished people apart, and puts chosen parts back together as somebody new. Plain numpy; Blender only thins a part out (`thin`).

Everything is in Blender's axes (z up, the face looks along -y), like the scripts in ../characters/. A Part is one named mesh of one person: its points, weights (by bone
name), faces, and where each corner lies on the picture it came with. mix.py puts parts together; heads.py makes the faces, hairs.py the hair.
"""
import io
import json
import math
import os
import struct

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PEOPLE = os.path.join(ROOT, "docs", "world", "models", "people")
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def S(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def G(a):
    return np.exp(-np.asarray(a, np.float64) ** 2)


def lum(c):
    return np.asarray(c) @ np.array([0.30, 0.59, 0.11])


def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0


def blend_up(v):                                                                     # glTF (y up) -> Blender (z up)
    v = np.asarray(v, np.float64)
    return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)


def blend_down(v):
    v = np.asarray(v, np.float64)
    return np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)


# ------------------------------------------------------------------ reading a person
class Part:
    def __init__(self, name, P, J, F, UV, img, src="", bones=None):
        self.name, self.P, self.J, self.F, self.UV, self.img, self.src = name, P, J, F, UV, img, src      # P (n,3); J (n, bones) weights; F (m,3); UV (m,3,2) v up; img (h,w,3 or 4) rows from the top

    def copy(self):
        return Part(self.name, self.P.copy(), self.J.copy(), self.F.copy(), self.UV.copy(), self.img, self.src)

    def keep(self, mask):
        """only the faces in mask"""
        F = self.F[mask]
        used = np.unique(F)
        m = np.full(len(self.P), -1)
        m[used] = np.arange(len(used))
        return Part(self.name, self.P[used], self.J[used], m[F], self.UV[mask], self.img, self.src)


class Person:
    _all = {}

    def __new__(cls, name):
        if name not in cls._all:
            cls._all[name] = o = super().__new__(cls)
            o._read(name)
        return cls._all[name]

    def _read(self, name):
        b = open(os.path.join(PEOPLE, name + ".glb"), "rb").read()
        n = struct.unpack("<I", b[12:16])[0]
        self.name, self.g, self.b = name, json.loads(b[20:20 + n]), b[28 + n:]
        g = self.g
        sk = g["skins"][0]
        self.bones = [g["nodes"][j]["name"] for j in sk["joints"]]
        ib = self.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(np.float64)
        self.rest = {k: np.linalg.inv(ib[i]) for i, k in enumerate(self.bones)}
        par = {c: i for i, nn in enumerate(g["nodes"]) for c in nn.get("children", [])}
        self.parent = {g["nodes"][j]["name"]: (g["nodes"][par[j]]["name"] if j in par and par[j] in sk["joints"] else None) for j in sk["joints"]}
        self.node = {g["nodes"][j]["name"]: g["nodes"][j] for j in sk["joints"]}
        self.head = {k: blend_up(m[:3, 3]) for k, m in self.rest.items()}                 # where each bone starts, z up
        self._img = {}

    def acc(self, i):
        g, a = self.g, self.g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        t, n = np.dtype(CT[a["componentType"]]), NC[a["type"]]
        st, o = v.get("byteStride") or t.itemsize * n, v.get("byteOffset", 0) + a.get("byteOffset", 0)
        raw = np.frombuffer(self.b, np.uint8, count=st * (a["count"] - 1) + t.itemsize * n, offset=o)
        r = raw[np.arange(a["count"])[:, None] * st + np.arange(t.itemsize * n)].reshape(-1).view(t).reshape(a["count"], n)
        return r / np.iinfo(t).max if a.get("normalized") else r

    def image(self, mat):
        m = self.g["materials"][mat]
        t = m["pbrMetallicRoughness"]["baseColorTexture"]["index"]
        i = self.g["textures"][t]["source"]
        if i not in self._img:
            v = self.g["bufferViews"][self.g["images"][i]["bufferView"]]
            o = v.get("byteOffset", 0)
            self._img[i] = np.asarray(Image.open(io.BytesIO(self.b[o:o + v["byteLength"]])), np.float32) / 255
        return self._img[i]

    def names(self):
        return [n["name"] for n in self.g["nodes"] if "mesh" in n]

    def part(self, name, mat=None):
        """one mesh, its equal points joined. mat: only the faces with that word in the material's name"""
        nn = next(n for n in self.g["nodes"] if n.get("name") == name and "mesh" in n)
        Ps, Js, Fs, UVs, img = [], [], [], [], None
        off = 0
        for p in self.g["meshes"][nn["mesh"]]["primitives"]:
            if mat and mat not in self.g["materials"][p["material"]]["name"]:
                continue
            a = p["attributes"]
            pos, uv, jo, we = self.acc(a["POSITION"]), self.acc(a["TEXCOORD_0"]), self.acc(a["JOINTS_0"]).astype(int), self.acc(a["WEIGHTS_0"]).astype(np.float64)
            f = self.acc(p["indices"]).reshape(-1, 3).astype(int)
            W = np.zeros((len(pos), len(self.bones)))
            for k in range(4):
                np.add.at(W, (np.arange(len(pos)), jo[:, k]), we[:, k])
            W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
            Ps.append(blend_up(pos)); Js.append(W); Fs.append(f + off)
            u = uv[f].astype(np.float64)
            UVs.append(np.stack([u[..., 0], 1 - u[..., 1]], -1))
            im = self.image(p["material"])
            assert img is None or img is im, "two pictures on one part: name the material"
            img = im
            off += len(pos)
        P, J, F, UV = np.concatenate(Ps), np.concatenate(Js), np.concatenate(Fs), np.concatenate(UVs)
        P, J, F, UV = weld(P, J, F, UV)
        J = J[:, [self.bones.index(b) for b in BONES]]
        return Part(name, P, J, F, UV, img, self.name).keep(np.ones(len(F), bool))


BONES = None


def bones_from(p):
    global BONES
    BONES = list(p.bones)


def cut(p, v):
    """what is left of a part where v (one number a point) is above 0, cut clean through the faces"""
    P, J, F, UV, nP, nJ, mid = p.P, p.J, [], [], [], [], {}

    def at(a, b):
        k = (min(a, b), max(a, b))
        if k not in mid:
            t = v[k[0]] / (v[k[0]] - v[k[1]])
            mid[k] = len(P) + len(nP)
            nP.append(P[k[0]] * (1 - t) + P[k[1]] * t)
            nJ.append(J[k[0]] * (1 - t) + J[k[1]] * t)
        return mid[k]
    for f, u in zip(p.F, p.UV):
        s = v[f] > 0
        if s.all():
            F.append(f); UV.append(u)
        elif s.any():
            poly, pu = [], []
            for i in range(3):
                a, b = int(f[i]), int(f[(i + 1) % 3])
                if s[i]:
                    poly.append(a); pu.append(u[i])
                if s[i] != s[(i + 1) % 3]:
                    t = v[a] / (v[a] - v[b])
                    poly.append(at(a, b)); pu.append(u[i] * (1 - t) + u[(i + 1) % 3] * t)
            for i in range(1, len(poly) - 1):
                F.append([poly[0], poly[i], poly[i + 1]]); UV.append([pu[0], pu[i], pu[i + 1]])
    return Part(p.name, np.concatenate([P, np.array(nP).reshape(-1, 3)]), np.concatenate([J, np.array(nJ).reshape(-1, J.shape[1])]), np.array(F, int), np.array(UV, np.float64), p.img, p.src).keep(np.ones(len(F), bool))


def tree(*parts):
    """what a ray or a nearest-point question is asked of"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    o = np.cumsum([0] + [len(p.P) for p in parts])
    return BVHTree.FromPolygons([Vector(v) for p in parts for v in p.P], [tuple(int(i) for i in f + n) for p, n in zip(parts, o) for f in p.F])


def even(img, r=36):
    """a picture with its broad lights and darks taken out (the shadow of a sash that is no longer there), the folds left in"""
    l = lum(img[..., :3])
    b = l
    for ax in (0, 1):
        for _ in range(2):
            c = np.cumsum(np.concatenate([np.take(b, range(r, 0, -1), ax), b, np.take(b, range(b.shape[ax] - 2, b.shape[ax] - r - 3, -1), ax)], ax), ax)
            n = b.shape[ax]
            b = (np.take(c, range(2 * r, 2 * r + n), ax) - np.take(c, range(0, n), ax)) / (2 * r)
    return np.clip(img[..., :3] * np.clip(l.mean() / np.maximum(b, 0.02), 0.5, 2.5)[..., None], 0, 1).astype(np.float32)


def weld(P, J, F, UV, d=1e-5):
    _, first, inv = np.unique(np.round(P / d).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    F = inv[F]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    return P[first], J[first], F[ok], UV[ok]


# ------------------------------------------------------------------ thinning a part out, in Blender
def thin(part, tris):
    """Blender's collapse, on the joined points, so a seam in the picture never opens"""
    if len(part.F) <= tris:
        return part
    import bpy
    me = bpy.data.meshes.new("t")
    me.from_pydata(part.P.tolist(), [], part.F.tolist())
    if len(me.polygons) != len(part.F):
        raise RuntimeError("faces lost: " + part.name)
    lay = me.uv_layers.new(name="UVMap")
    lay.data.foreach_set("uv", part.UV.reshape(-1).astype(np.float32))
    o = bpy.data.objects.new("t", me)
    bpy.context.scene.collection.objects.link(o)
    for b in range(part.J.shape[1]):
        w = part.J[:, b]
        ix = np.nonzero(w > 1e-4)[0]
        if len(ix):
            g = o.vertex_groups.new(name=str(b))
            for i in ix:
                g.add([int(i)], float(w[i]), "REPLACE")
    m = o.modifiers.new("d", "DECIMATE")
    m.ratio, m.use_collapse_triangulate = tris / len(part.F), True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    r = e.to_mesh()
    r.calc_loop_triangles()
    P = np.array([v.co[:] for v in r.vertices], np.float64)
    J = np.zeros((len(P), part.J.shape[1]))
    names = [int(g.name) for g in o.vertex_groups]
    for i, v in enumerate(r.vertices):
        for g in v.groups:
            J[i, names[g.group]] = g.weight
    J /= np.maximum(J.sum(1, keepdims=True), 1e-9)
    F = np.array([t.vertices[:] for t in r.loop_triangles], int)
    uv = np.empty(len(r.loops) * 2, np.float32)
    r.uv_layers[0].data.foreach_get("uv", uv)
    UV = uv.reshape(-1, 2)[np.array([t.loops[:] for t in r.loop_triangles], int)].astype(np.float64)
    e.to_mesh_clear()
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    return Part(part.name, P, J, F, UV, part.img, part.src)


# ------------------------------------------------------------------ pictures
def sample(img, uv):
    """bilinear, repeating; uv with v up"""
    h, w = img.shape[:2]
    x, y = uv[..., 0] * w - 0.5, (1 - uv[..., 1]) * h - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    g = lambda yy, xx: img[yy % h, xx % w, :3]
    return (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy


def charts(part):
    """the pieces its picture is cut into: faces joined over an edge whose two ends lie at the same place on the picture"""
    m = len(part.F)
    key = {}
    par = list(range(m))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    q = np.round(part.UV * 4096).astype(int)
    for f in range(m):
        c = [(int(part.F[f, k]), int(q[f, k, 0]), int(q[f, k, 1])) for k in range(3)]
        for k in range(3):
            e = tuple(sorted((c[k], c[(k + 1) % 3])))
            if e in key:
                a, b = find(key[e]), find(f)
                par[a] = b
            else:
                key[e] = f
    r = np.array([find(f) for f in range(m)])
    return np.unique(r, return_inverse=True)[1].reshape(-1)


def pack(rects, size, pad=2, fixed=()):
    """rects: (w, h) in px at scale 1 -> the largest scale at which they all fit, and where each goes. A skyline, tallest first. fixed: these keep their size"""
    order = sorted(range(len(rects)), key=lambda i: (i not in fixed, -rects[i][1]))

    def lay(s):
        sky = [(0, 0, size)]                                                          # x, y, width
        out = [None] * len(rects)
        for i in order:
            k = 1 if i in fixed else s
            w, h = int(math.ceil(rects[i][0] * k)) + 2 * pad, int(math.ceil(rects[i][1] * k)) + 2 * pad
            best = None
            for k in range(len(sky)):
                x, y, room, j = sky[k][0], 0, 0, k
                while j < len(sky) and room < w:
                    y = max(y, sky[j][1])
                    room += sky[j][2]
                    j += 1
                if room >= w and y + h <= size and (best is None or (y + h, x) < best[0]):
                    best = ((y + h, x), k, x, y)
            if best is None:
                return None
            _, k, x, y = best
            out[i] = (x + pad, y + pad)
            new, end = [(x, y + h, w)], x + w
            for a, b, c in sky[k:]:
                if a + c > end:
                    new.append((max(a, end), b, a + c - max(a, end)))
            sky = sky[:k] + new
            j = 0
            while j < len(sky) - 1:
                if sky[j][1] == sky[j + 1][1]:
                    sky[j:j + 2] = [(sky[j][0], sky[j][1], sky[j][2] + sky[j + 1][2])]
                else:
                    j += 1
        return out
    lo, hi = 0.0, 3.0
    got = None
    for _ in range(14):
        mid = (lo + hi) / 2
        r = lay(mid)
        if r:
            lo, got = mid, (mid, r)
        else:
            hi = mid
    return got


def raster(T, A, size, out=None, tag=None, mark=1):
    """T (n,3,2) in px; A (n,3,k) -> (size,size,k), hit. Given out and tag, it draws into those and marks what it covered."""
    if out is None:
        out, tag = np.zeros((size, size, A.shape[2]), np.float32), np.zeros((size, size), np.int16)
    for t in range(len(T)):
        p = T[t]
        ar = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
        if abs(ar) < 1e-7:
            continue
        x0, y0 = max(0, int(p[:, 0].min() - 1.5)), max(0, int(p[:, 1].min() - 1.5))
        x1, y1 = min(size - 1, int(p[:, 0].max() + 1.5)), min(size - 1, int(p[:, 1].max() + 1.5))
        X, Y = np.arange(x0, x1 + 1)[None, :] + 0.5, np.arange(y0, y1 + 1)[:, None] + 0.5
        w0 = ((p[1, 0] - X) * (p[2, 1] - Y) - (p[2, 0] - X) * (p[1, 1] - Y)) / ar
        w1 = ((p[2, 0] - X) * (p[0, 1] - Y) - (p[0, 0] - X) * (p[2, 1] - Y)) / ar
        w2 = 1 - w0 - w1
        m = np.minimum(np.minimum(w0, w1), w2) >= -0.002
        if not m.any():
            continue
        v = w0[..., None] * A[t, 0] + w1[..., None] * A[t, 1] + w2[..., None] * A[t, 2]
        sl = np.s_[y0:y1 + 1, x0:x1 + 1]
        out[sl][m] = v[m]
        tag[sl][m] = mark
    return out, tag > 0


def bleed(img, hit, n=6):
    img, hit = img.copy(), hit.copy()
    for _ in range(n):
        a, c = np.zeros_like(img), np.zeros(hit.shape)
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            h = np.roll(hit, d, (0, 1))
            a += np.roll(img, d, (0, 1)) * h[..., None]
            c += h
        new = ~hit & (c > 0)
        img[new] = a[new] / c[new][:, None]
        hit |= new
    return img


def noise(p, f, seed):
    x, y, z = p[..., 0] * f, p[..., 1] * f, p[..., 2] * f
    return (np.sin(x + 1.3 * seed + 1.7 * np.sin(y * 0.8 + 2.1)) * np.sin(y * 1.1 + 0.7 + 1.5 * np.sin(z * 0.9 + seed)) * 0.6 + np.sin(z * 1.3 + 0.8 * x + seed) * 0.4)


# ------------------------------------------------------------------ writing the new person
def normals(P, F):
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    N = np.zeros_like(P)
    for k in range(3):
        np.add.at(N, F[:, k], n)
    L = np.linalg.norm(N, axis=1, keepdims=True)
    return np.where(L > 1e-12, N / np.maximum(L, 1e-12), [0, 0, 1.0])


def slim_clip(t, v, kind, eps):
    """drop the keys that lie on the line between their neighbours"""
    if np.abs(v - v[0]).max() < eps * 0.5:
        return t[:1], v[:1]
    keep = [0]
    i = 0
    while i < len(t) - 1:
        j = i + 1
        while j + 1 < len(t):
            a = (t[i:j + 2] - t[i]) / (t[j + 1] - t[i])
            line = v[i] * (1 - a[:, None]) + v[j + 1] * a[:, None]
            if np.abs(line - v[i:j + 2]).max() > eps:
                break
            j += 1
        keep.append(j)
        i = j
    return t[keep], v[keep]


def still_tracks(p, eps=1e-3):
    """{(bone, kind): value} for each track that stands still, and in the same place, in all of a person's clips"""
    if not hasattr(p, "_still"):
        d = {}
        for a in p.g["animations"]:
            for c in a["channels"]:
                k = (p.g["nodes"][c["target"]["node"]]["name"], c["target"]["path"])
                d.setdefault(k, []).append(p.acc(a["samplers"][c["sampler"]]["output"]).astype(np.float64))
        p._still = {}
        for k, l in d.items():
            r = l[0][0]
            l = [np.where(((v @ r) < 0)[:, None], -v, v) if k[1] == "rotation" else v for v in l]
            if len(l) == len(p.g["animations"]) and max(np.abs(v - r).max() for v in l) < eps:
                p._still[k] = r
    return p._still


def write(path, base, scale, P, N, UV, J, F, jpg, name, extras=None):
    """One skinned mesh, one picture, the seven clips. base: the Person whose skeleton it stands on; scale: {bone: how much bigger the flesh round it is} (reproportion).
    P, N in Blender's axes."""
    g0 = base.g
    blob, views, accs = bytearray(), [{}], []

    def view(data, target=None):
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), **({"target": target} if target else {})})
        blob.extend(data)
        return len(views) - 1

    keys, seen = bytearray(), {}                                                      # the clips' numbers, all in one stretch; the same row of numbers is kept once

    def acc(a, typ, target=None, norm=False, box=False, stride=None, clip=False):
        a = np.ascontiguousarray(a)
        ct = {np.dtype(v): k for k, v in CT.items()}[a.dtype]
        if clip:
            h = (a.tobytes(), typ)
            if h in seen:
                return seen[h]
            seen[h] = len(accs)
            while len(keys) % 4:
                keys.append(0)
            d = {"bufferView": 0, "byteOffset": len(keys), "componentType": ct, "count": len(a), "type": typ}
            keys.extend(a.tobytes())
        else:
            d = {"bufferView": view(a.tobytes(), target), "componentType": ct, "count": len(a), "type": typ}
            if stride:
                views[d["bufferView"]]["byteStride"] = stride
        if norm:
            d["normalized"] = True
        if box:
            d["min"], d["max"] = a.reshape(len(a), -1).min(0).tolist(), a.reshape(len(a), -1).max(0).tolist()
        accs.append(d)
        return len(accs) - 1
    # the skeleton
    names = [base.g["nodes"][j]["name"] for j in g0["skins"][0]["joints"]]
    heads, nodes = new_heads(base, scale), []
    still = still_tracks(base)                                                        # what every clip holds in the one place: it goes into the bones, not seven times into the clips
    ib = np.zeros((len(names), 4, 4), np.float32)
    for i, b in enumerate(names):
        n0, pb = base.node[b], base.parent[b]
        t = np.array(still.get((b, "translation"), n0.get("translation", [0, 0, 0])), np.float64) * (scale.get(pb, 1.0) if pb else 1.0)
        nodes.append({"name": b, "translation": np.round(t, 6).tolist(), "rotation": np.round(still.get((b, "rotation"), n0.get("rotation", [0, 0, 0, 1])), 6).tolist()})
        kids = [names.index(c) for c in names if base.parent[c] == b]
        if kids:
            nodes[-1]["children"] = kids
        m = base.rest[b].copy()
        m[:3, 3] = blend_down(heads[b])
        ib[i] = np.linalg.inv(m).T
    # four weights a point
    o = np.argsort(-J, axis=1)[:, :4]
    w = np.take_along_axis(J, o, 1)
    w = w / w.sum(1, keepdims=True)
    w8 = np.floor(w * 255 + 0.5).astype(int)
    w8[:, 0] += 255 - w8.sum(1)
    att = {"POSITION": acc(blend_down(P).astype(np.float32), "VEC3", 34962, box=True), "NORMAL": acc(np.concatenate([np.round(blend_down(N) * 127), np.zeros((len(N), 1))], 1).astype(np.int8), "VEC3", 34962, norm=True, stride=4),
           "TEXCOORD_0": acc(np.clip(np.stack([UV[:, 0], 1 - UV[:, 1]], -1) * 65535 + 0.5, 0, 65535).astype(np.uint16), "VEC2", 34962, norm=True),
           "JOINTS_0": acc(np.array([names.index(b) for b in BONES], np.uint8)[o], "VEC4", 34962), "WEIGHTS_0": acc(w8.astype(np.uint8), "VEC4", 34962, norm=True)}
    ind = acc(F.reshape(-1).astype(np.uint16 if len(P) < 65536 else np.uint32), "SCALAR", 34963)
    ibm = acc(ib.reshape(-1, 16), "MAT4")
    # the clips
    anims = []
    for a in g0["animations"]:
        ch, sm = [], []
        for c in a["channels"]:
            bone = g0["nodes"][c["target"]["node"]]["name"]
            s, kind = a["samplers"][c["sampler"]], c["target"]["path"]
            if kind == "scale" or bone not in names or (bone, kind) in still:
                continue
            t, v = base.acc(s["input"]).reshape(-1).astype(np.float64), base.acc(s["output"]).astype(np.float64)
            if kind == "translation":
                pb = base.parent[bone]
                v = v * (scale.get(pb, 1.0) if pb else 1.0)
            else:
                v = v / np.linalg.norm(v, axis=1, keepdims=True)
                for i in range(1, len(v)):
                    if v[i] @ v[i - 1] < 0:
                        v[i] = -v[i]
            step = s.get("interpolation") == "STEP"
            if step and np.abs(v - v[0]).max() > 1e-4:
                raise RuntimeError("a stepping track that moves: " + bone)
            t2, v2 = slim_clip(t, v, kind, 2e-4 if kind == "translation" else 7e-4)
            if len(t2) == 1:
                t2, v2 = np.array([t[0], t[-1]]), np.repeat(v2, 2, 0)
            o = acc(np.round(v2 * 32767).astype(np.int16), "VEC4", norm=True, clip=True) if kind == "rotation" else acc(v2.astype(np.float32), "VEC3", clip=True)
            sm.append({"input": acc(t2.astype(np.float32), "SCALAR", box=True, clip=True), "output": o, "interpolation": "LINEAR"})
            ch.append({"sampler": len(sm) - 1, "target": {"node": names.index(bone), "path": kind}})
        anims.append({"name": a["name"], "channels": ch, "samplers": sm})
    img = view(jpg)
    while len(blob) % 4:
        blob.append(0)
    views[0] = {"buffer": 0, "byteOffset": len(blob), "byteLength": len(keys)}
    blob.extend(keys)
    nn = len(nodes)
    nodes += [{"name": name, "mesh": 0, "skin": 0}, {"name": "Armature", "children": [nn] + [i for i, b in enumerate(names) if base.parent[b] is None]}]
    js = {"asset": {"version": "2.0", "generator": "game1 tools/blender/extras"}, "extensionsUsed": ["KHR_mesh_quantization"], "extensionsRequired": ["KHR_mesh_quantization"], "scene": 0, "scenes": [{"nodes": [nn + 1]}], "nodes": nodes,
          "meshes": [{"name": name, "primitives": [{"attributes": att, "indices": ind, "material": 0}]}],
          "skins": [{"joints": list(range(len(names))), "inverseBindMatrices": ibm}], "animations": anims,
          "materials": [{"name": "Extra", "doubleSided": True, "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": 0.9}}],
          "textures": [{"source": 0, "sampler": 0}], "samplers": [{"magFilter": 9729, "minFilter": 9987}], "images": [{"name": name, "mimeType": "image/jpeg", "bufferView": img}],
          "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": 0}]}
    if extras:
        js["asset"]["extras"] = extras
    while len(blob) % 4:
        blob.append(0)
    js["buffers"][0]["byteLength"] = len(blob)
    j = json.dumps(js, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(j) + 8 + len(blob)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
    return 28 + len(j) + len(blob)


# ------------------------------------------------------------------ other bodies on the same bones
def new_heads(base, scale):
    """where each bone starts once every bone's flesh is `scale` times its size: a child bone sits at its parent's scale along the same line"""
    out = {}

    def go(b):
        if b not in out:
            p = base.parent[b]
            out[b] = base.head[b] * 1.0 if p is None else go(p) + scale.get(p, 1.0) * (base.head[b] - base.head[p])
        return out[b]
    for b in base.bones:
        go(b)
    return out


def reproportion(base, scale, P, J):
    """each point moves with its bones, every bone's flesh scaled about the bone's own start"""
    nh = new_heads(base, scale)
    out = np.zeros_like(P)
    for i, b in enumerate(BONES):
        w = J[:, i:i + 1]
        if w.max() > 0:
            out += w * (nh[b] + scale.get(b, 1.0) * (P - base.head[b]))
    return out


def retarget(part, a, b):
    """a part made on body a, moved to body b (the men's and the women's bones start in slightly different places; both stand with their arms straight out)"""
    out = np.zeros_like(part.P)
    for i, k in enumerate(BONES):
        w = part.J[:, i:i + 1]
        if w.max() > 0:
            out += w * (part.P - a.head[k] + b.head[k])
    p = part.copy()
    p.P = out
    return p
