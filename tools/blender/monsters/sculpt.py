"""A numpy sculpting kit for animals: one closed skin from rounded shapes melted together, thinned to a game budget, with the fine detail
kept in the pictures (a painted colour atlas and a small normal map). Used by build_sheep.py and build_cow.py.

  Field      a signed distance field on a grid: loft(), ball() and carve() add to it, `mesh()` returns its surface as quads
  texels()   which point of the model every texel of the atlas shows
  tri()      a painted swatch laid on the model from three sides, in the model's own units
  ao()       soft shade in the hollows, from the field itself
  normals()  the normal map: the full sculpt's shape and the swatch's relief, seen from the thinned mesh

Only bpy and numpy. Units are the skeleton's own; the animal faces -Y, Z up.
"""
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SWATCHES = os.path.normpath(os.path.join(HERE, "..", "..", "..", "docs", "art", "swatches"))


def pchip(xs, ys, x):
    """A smooth curve through the points that never overshoots them. ys may have several columns."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    h = np.diff(xs)
    sh = (-1,) + (1,) * (ys.ndim - 1)
    d = np.diff(ys, axis=0) / h.reshape(sh)
    m = np.zeros_like(ys)
    m[1:-1] = np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / np.where(np.abs(d[:-1] + d[1:]) < 1e-12, 1, d[:-1] + d[1:]), 0)
    m[0], m[-1] = d[0], d[-1]
    x = np.clip(x, xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    t = (x - xs[i]) / h[i]
    e = t.shape + (1,) * (ys.ndim - 1)
    t, hi = t.reshape(e), h[i].reshape(e)
    return (ys[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * hi * t * (1 - t) ** 2 + ys[i + 1] * t * t * (3 - 2 * t) + m[i + 1] * hi * t * t * (t - 1))


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def sm(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Field:
    def __init__(self, lo, hi, h):
        self.lo, self.h = np.array(lo, float), h
        self.n = np.ceil((np.array(hi) - self.lo) / h).astype(int) + 1
        self.d = np.full(self.n, 9.0, np.float32)

    def box(self, lo, hi, pad):
        a = np.clip(np.floor((np.asarray(lo) - pad - self.lo) / self.h).astype(int), 0, self.n)
        b = np.clip(np.ceil((np.asarray(hi) + pad - self.lo) / self.h).astype(int) + 1, 0, self.n)
        s = tuple(slice(i, j) for i, j in zip(a, b))
        ax = [self.lo[k] + self.h * np.arange(a[k], b[k]) for k in range(3)]
        g = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
        return s, g, tuple(b - a)

    def put(self, s, shp, d, k, mode="add"):
        d = d.reshape(shp).astype(np.float32)
        if mode == "add":
            self.d[s] = smin(self.d[s], d, k)
        else:
            self.d[s] = smax(self.d[s], -d, k)

    def loft(self, path, sect, k=0.1, side=(1, 0, 0), power=2.0, mode="add", mirror=False, samples=48, up=(0, 0, 1)):
        """A body along a smooth path. Each station of `sect` is (half width, half height up, half height down) or (w, h) or r.
        `up` says which way is up for the heights: for a body that stands, the way it faces."""
        path = np.array(path, float)
        sect = np.array([(s, s, s) if np.isscalar(s) else (s[0], s[1], s[1]) if len(s) == 2 else s for s in sect], float)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        t = np.linspace(0, L[-1], samples)
        C, R = pchip(L, path, t), pchip(L, sect, t)
        T = np.gradient(C, t, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        S = np.array(side, float)
        S = S - T * (T @ S)[:, None]
        S /= np.linalg.norm(S, axis=1, keepdims=True)
        U = np.cross(S, T)
        if (U @ np.array(up, float)).sum() < 0:
            U = -U
        for sg in ((1, -1) if mirror else (1,)):
            m = np.array((sg, 1, 1.0))
            C1 = C * m
            r = R.max()
            s, g, shp = self.box(C1.min(0) - r, C1.max(0) + r, k + 3 * self.h)
            if min(shp) <= 0:
                continue
            out = np.empty(len(g))
            for a in range(0, len(g), 120000):
                q = g[a:a + 120000] * m
                d2 = ((q ** 2).sum(1)[:, None] - 2 * q @ C.T + (C ** 2).sum(1)[None])
                i = d2.argmin(1)
                # slide between the samples for a smooth skin
                w = np.einsum("ij,ij->i", q - C[i], T[i])
                f = np.clip(i + w / (t[1] - t[0]), 0, samples - 1)
                j = np.minimum(f.astype(int), samples - 2)
                u = (f - j)[:, None]
                mix = lambda A: A[j] * (1 - u) + A[j + 1] * u
                c, rr, ss, uu, tt = mix(C), mix(R), mix(S), mix(U), mix(T)
                v = q - c
                x, y, z = (v * ss).sum(1), (v * uu).sum(1), (v * tt).sum(1)
                ry = np.where(y > 0, rr[:, 1], rr[:, 2])
                rx = rr[:, 0]
                e = (np.abs(x / rx) ** power + np.abs(y / ry) ** power + 1e-12) ** (1 / power)
                rho = np.sqrt(x * x + y * y) + 1e-9
                d = rho * (1 - 1 / np.maximum(e, 1e-4))
                d = np.where(e < 0.2, -np.minimum(rx, ry) * (1 - e), d)
                over = np.abs(z)
                end = over > 1e-6
                rm = np.minimum(rx, ry)
                d = np.where(end, np.sqrt(np.maximum(d + rm, 0) ** 2 + over ** 2) - rm, d)
                out[a:a + 120000] = d
            self.put(s, shp, out, k, mode)

    def ball(self, c, r, k=0.1, rot=None, mode="add", mirror=False):
        """An ellipsoid of radii r about c; rot is a 3x3 matrix whose rows are its own axes."""
        r = np.array((r, r, r) if np.isscalar(r) else r, float)
        M = np.eye(3) if rot is None else np.array(rot, float)
        for sg in ((1, -1) if mirror else (1,)):
            m = np.array((sg, 1, 1.0))
            c1 = np.array(c, float) * m
            s, g, shp = self.box(c1 - r.max(), c1 + r.max(), k + 3 * self.h)
            if min(shp) <= 0:
                continue
            q = ((g * m) - np.array(c, float)) @ M.T
            k0 = np.linalg.norm(q / r, axis=1)
            k1 = np.linalg.norm(q / r ** 2, axis=1)
            self.put(s, shp, k0 * (k0 - 1) / np.maximum(k1, 1e-6), k, mode)

    def points(self):
        ax = [self.lo[k] + self.h * np.arange(self.n[k]) for k in range(3)]
        return ax

    def sample(self, p):
        q = (np.asarray(p) - self.lo) / self.h
        q = np.clip(q, 0, self.n - 1.001)
        i = q.astype(int)
        f = q - i
        out = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = np.abs(1 - dx - f[:, 0]) * np.abs(1 - dy - f[:, 1]) * np.abs(1 - dz - f[:, 2])
                    out = out + w * self.d[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz]
        return out

    def grad(self, p, e=None):
        e = e or self.h
        g = np.stack([self.sample(p + np.eye(3)[k] * e) - self.sample(p - np.eye(3)[k] * e) for k in range(3)], 1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)

    def mesh(self, relax=2):
        """The zero surface as quads, one point in every cell the surface crosses (surface nets)."""
        d = self.d
        neg = d < 0
        nx, ny, nz = d.shape
        P = np.zeros((nx - 1, ny - 1, nz - 1, 3), np.float32)
        N = np.zeros((nx - 1, ny - 1, nz - 1), np.float32)
        for ax in range(3):
            o = [k for k in range(3) if k != ax]
            a = [slice(None)] * 3
            b = [slice(None)] * 3
            a[ax], b[ax] = slice(0, -1), slice(1, None)
            A, B = d[tuple(a)], d[tuple(b)]
            cr = (A < 0) != (B < 0)
            t = np.where(cr, A / np.where(cr, A - B, 1), 0)
            for i in (0, 1):
                for j in (0, 1):
                    s = [slice(None)] * 3
                    s[o[0]], s[o[1]] = slice(i, d.shape[o[0]] - 1 + i), slice(j, d.shape[o[1]] - 1 + j)
                    c, tt = cr[tuple(s)], t[tuple(s)]
                    N += c
                    P[..., ax] += np.where(c, tt, 0)
                    P[..., o[0]] += c * i
                    P[..., o[1]] += c * j
        act = N > 0
        idx = np.full(act.shape, -1, int)
        idx[act] = np.arange(act.sum())
        cell = np.argwhere(act)
        co = self.lo + self.h * (cell + P[act] / N[act][:, None])
        quads = []
        for ax in range(3):
            o = [(ax + 1) % 3, (ax + 2) % 3]
            a = [slice(1, -1)] * 3
            b = [slice(1, -1)] * 3
            a[ax], b[ax] = slice(0, -1), slice(1, None)
            A, B = neg[tuple(a)], neg[tuple(b)]
            e = np.argwhere(A != B)
            flip = A[tuple(e.T)]
            e = e + 1
            e[:, ax] -= 1
            u, v = np.eye(3, dtype=int)[o[0]], np.eye(3, dtype=int)[o[1]]
            q = np.stack([idx[tuple((e - i * u - j * v).T)] for i, j in ((1, 1), (0, 1), (0, 0), (1, 0))], 1)
            q[~flip] = q[~flip][:, ::-1]
            quads.append(q)
        quads = np.concatenate(quads)
        quads = quads[(quads >= 0).all(1)]
        for _ in range(relax):                                   # even the net out, then pull it back on to the surface
            acc, cnt = np.zeros_like(co), np.zeros(len(co))
            for i in range(4):
                a, b = quads[:, i], quads[:, (i + 1) % 4]
                np.add.at(acc, a, co[b])
                np.add.at(cnt, a, 1)
                np.add.at(acc, b, co[a])
                np.add.at(cnt, b, 1)
            co = co * 0.5 + 0.5 * acc / np.maximum(cnt, 1)[:, None]
            co = co - self.grad(co) * self.sample(co)[:, None]
        return co, quads

    def ao(self, p, n, reach=1.2, steps=7, k=1.0):
        """1 in the open, toward 0 in the hollows: how much nearer the surface stays than it should as one walks off it."""
        occ, w, tot = 0, 1.0, 0
        for i in range(1, steps + 1):
            t = reach * (i / steps) ** 1.6
            occ = occ + w * np.clip((t - self.sample(p + n * t)) / t, 0, 1)
            tot += w
            w *= 0.85
        return np.clip(1 - k * occ / tot, 0, 1)


# ------------------------------------------------------------------ painting
_sw = {}


def swatch(name):
    """A painted swatch over its own average (1 = the average colour), rows from the top."""
    if name not in _sw:
        from PIL import Image
        a = np.asarray(Image.open(os.path.join(SWATCHES, name + ".png")).convert("RGB")).astype(np.float32) / 255
        _sw[name] = a / a.reshape(-1, 3).mean(0)
        _sw[name + ":lum"] = _sw[name].mean(2)
    return _sw[name]


def bil(a, u, v):
    h, w = a.shape[:2]
    x, y = (u % 1.0) * w - 0.5, (v % 1.0) * h - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    if a.ndim == 3:
        fx, fy = fx[:, None], fy[:, None]
    g = lambda i, j: a[(y0 + j) % h, (x0 + i) % w]
    return (g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy


def shrink(a, k):
    h, w = a.shape[0] // k * k, a.shape[1] // k * k
    return a[:h, :w].reshape(h // k, k, w // k, k, -1).mean((1, 3)).squeeze()


def tri(a, p, n, size, sharp=6.0, turn=None):
    """Swatch `a` laid from the side, the front and above, one copy to `size` units, hair running down (and back on the top)."""
    w = np.abs(n) ** sharp
    w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
    x, y, z = (p / size).T
    if turn is not None:                                           # lean the hair on the flanks
        y = y + turn * z
    A = bil(a, y, -z)
    B = bil(a, x + 0.37, -z + 0.21)
    C = bil(a, x + 0.11, y + 0.53)
    e = (slice(None), None) if a.ndim == 3 else slice(None)
    return A * w[:, 0][e] + B * w[:, 1][e] + C * w[:, 2][e]


def noise(p, size, seed=0, octaves=3):
    """Soft 3D noise about 0, between -1 and 1."""
    r = np.random.default_rng(seed)
    T = r.random((32, 32, 32)).astype(np.float32) * 2 - 1
    out, amp, tot = 0, 1.0, 0
    for o in range(octaves):
        q = p / size * 2 ** o + 7.3 * o
        i = np.floor(q).astype(int)
        f = q - i
        f = f * f * (3 - 2 * f)
        v = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = np.abs(1 - dx - f[:, 0]) * np.abs(1 - dy - f[:, 1]) * np.abs(1 - dz - f[:, 2])
                    v = v + w * T[(i[:, 0] + dx) % 32, (i[:, 1] + dy) % 32, (i[:, 2] + dz) % 32]
        out = out + amp * v
        tot += amp
        amp *= 0.5
    return out / tot * 1.6


def cells(p, size, seed=0):
    """Distance to the nearest and second nearest scattered point (in cells): lumps of fleece."""
    r = np.random.default_rng(seed)
    T = r.random((24, 24, 24, 3))
    q = p / size
    i = np.floor(q).astype(int)
    d1 = np.full(len(p), 9.0)
    d2 = np.full(len(p), 9.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                j = i + (dx, dy, dz)
                c = j + T[j[:, 0] % 24, j[:, 1] % 24, j[:, 2] % 24]
                d = np.linalg.norm(q - c, axis=1)
                nd1 = np.minimum(d1, d)
                d2 = np.where(d < d1, d1, np.minimum(d2, d))
                d1 = nd1
    return d1, d2


def texels(uv, tri_v, co, vn, size):
    """For every texel under a triangle: its row and column, its point and smooth normal, and its triangle's u and v directions.
    uv is (t, 3, 2) with v up; rows count from the top."""
    R, C, P, N, U, V, X = [], [], [], [], [], [], []
    for t in range(len(uv)):
        a = uv[t] * size
        a = np.stack([a[:, 0], size - a[:, 1]], 1)
        x0, y0 = np.floor(a.min(0) - 0.5).astype(int)
        x1, y1 = np.ceil(a.max(0) + 0.5).astype(int)
        den = (a[1, 0] - a[0, 0]) * (a[2, 1] - a[0, 1]) - (a[2, 0] - a[0, 0]) * (a[1, 1] - a[0, 1])
        if abs(den) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(max(x0, 0), min(x1 + 1, size)), np.arange(max(y0, 0), min(y1 + 1, size)))
        gx, gy = gx.ravel(), gy.ravel()
        px, py = gx + 0.5 - a[0, 0], gy + 0.5 - a[0, 1]
        b = (px * (a[2, 1] - a[0, 1]) - py * (a[2, 0] - a[0, 0])) / den
        c = (py * (a[1, 0] - a[0, 0]) - px * (a[1, 1] - a[0, 1])) / den
        # every texel the triangle so much as touches, or thin triangles would show their neighbours' colour; texels it covers are written last
        ln = [np.linalg.norm(a[(i + 2) % 3] - a[(i + 1) % 3]) / abs(den) * 0.75 for i in range(3)]
        m = (1 - b - c >= -ln[0]) & (b >= -ln[1]) & (c >= -ln[2])
        full = (1 - b - c >= 0) & (b >= 0) & (c >= 0)
        if not m.any():
            continue
        w = np.clip(np.stack([1 - b - c, b, c], 1)[m], 0, 1)
        w /= w.sum(1, keepdims=True)
        v = co[tri_v[t]]
        nn = vn[tri_v[t]]
        P.append(w @ v)
        n = w @ nn
        N.append(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9))
        X.append(full[m])
        R.append(gy[m])
        C.append(gx[m])
        E = np.stack([v[1] - v[0], v[2] - v[0]])
        D = np.stack([uv[t][1] - uv[t][0], uv[t][2] - uv[t][0]])
        TB = np.linalg.solve(D, E) if abs(np.linalg.det(D)) > 1e-14 else np.zeros((2, 3))
        U.append(np.repeat(TB[:1], m.sum(), 0))
        V.append(np.repeat(TB[1:], m.sum(), 0))
    o = np.argsort(np.concatenate(X), kind="stable")
    return tuple(np.concatenate(x)[o] for x in (R, C, P, N, U, V))


def tangent_map(n_hi, N, U, V):
    """The full shape's normal as the thinned mesh sees it, the way the game reads it."""
    t = U - N * (U * N).sum(1, keepdims=True)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    b = np.cross(N, t)
    b *= np.sign((b * V).sum(1, keepdims=True) + 1e-12)
    o = np.stack([(n_hi * t).sum(1), (n_hi * b).sum(1), np.maximum((n_hi * N).sum(1), 0.15)], 1)
    return o / np.linalg.norm(o, axis=1, keepdims=True)


def dilate(img, mask, n=12):
    """Bleed the painted islands outwards so no seam shows from far away."""
    img, mask = img.copy(), mask.copy()
    for _ in range(n):
        acc, cnt = np.zeros_like(img), np.zeros(mask.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            m = np.roll(mask, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * m[..., None]
            cnt += m
        new = ~mask & (cnt > 0)
        img[new] = acc[new] / cnt[new][:, None]
        mask |= new
    return img


# ------------------------------------------------------------------ from the sculpt to a game mesh (bpy)
def new_mesh(name, co, faces):
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, c)) for c in co], [], [tuple(map(int, f)) for f in faces])
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def only(o):
    import bpy
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def thin(o, target, keep):
    """Thin to `target` triangles; `keep` (0 to 1 a vertex) says where the triangles should stay."""
    import bpy
    only(o)
    for p in range(3):
        n = sum(len(f.vertices) - 2 for f in o.data.polygons)
        if n <= target * 1.01:
            break
        g = o.vertex_groups.get("keep") or o.vertex_groups.new(name="keep")
        if p == 0:
            for q in np.unique(np.round(keep, 2)):
                g.add(np.where(np.round(keep, 2) == q)[0].tolist(), float(q), "REPLACE")
        m = o.modifiers.new("d", "DECIMATE")
        m.ratio = target / n if p else max(target / n, 0.0)
        m.vertex_group = "keep"
        m.invert_vertex_group = True
        m.vertex_group_factor = 1.0
        m.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="d")
    if "keep" in o.vertex_groups:
        o.vertex_groups.remove(o.vertex_groups["keep"])


def arrays(o):
    me = o.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    f = np.array([p.vertices[:] for p in me.polygons])
    return co.reshape(-1, 3), f


def vnormals(co, f):
    fn = np.cross(co[f[:, 1]] - co[f[:, 0]], co[f[:, 2]] - co[f[:, 0]])
    n = np.zeros_like(co)
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def neighbours(f, n):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.unique(np.sort(e, 1), axis=0)
    e = np.concatenate([e, e[:, ::-1]])
    return e, np.maximum(np.bincount(e[:, 0], minlength=n), 1)


def spread(x, e, cnt, times, k=0.5):
    """Even a per-vertex value out over its neighbours."""
    for _ in range(times):
        a = np.zeros_like(x)
        np.add.at(a, e[:, 0], x[e[:, 1]])
        x = x * (1 - k) + k * a / (cnt[:, None] if x.ndim > 1 else cnt)
    return x


def unwrap(o, groups, scale, soften=25, angle=66, margin=0.004):
    """Flatten the skin: each group of faces on its own, on an evened-out copy so lumps do not cut it up; scale is texel share a group."""
    import bpy
    co, f = arrays(o)
    e, cnt = neighbours(f, len(co))
    soft = spread(co.copy(), e, cnt, soften)
    o.data.vertices.foreach_set("co", soft.ravel())
    o.data.update()
    if not o.data.uv_layers:
        o.data.uv_layers.new(name="UVMap")
    only(o)
    ids = np.unique(groups)
    for g in ids:
        bpy.ops.object.mode_set(mode="OBJECT")
        o.data.polygons.foreach_set("select", groups == g)
        o.data.update()
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0, area_weight=0.6)
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(o.data.loops) * 2)
    o.data.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2) * np.array([scale[g] for g in groups])[:, None, None]
    o.data.uv_layers[0].data.foreach_set("uv", uv.ravel())
    o.data.vertices.foreach_set("co", co.ravel())
    o.data.update()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin=margin, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    o.data.uv_layers[0].data.foreach_get("uv", (u := np.empty(len(o.data.loops) * 2)))
    return u.reshape(-1, 3, 2)


def copy_weights(src, co, f, rounds=6, sides=(), fix=None):
    """The pack body's bone weights on the new skin: from the nearest point of the old skin, then evened out. A point left or right of the
    middle takes nothing from the far side's leg bones."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    me = src.data
    names = [g.name for g in src.vertex_groups]
    W0 = np.zeros((len(me.vertices), len(names)))
    for v in me.vertices:
        for g in v.groups:
            W0[v.index, g.group] = g.weight
    me.calc_loop_triangles()
    T = np.array([t.vertices[:] for t in me.loop_triangles])
    P = np.array([v.co[:] for v in me.vertices])
    bvh = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(map(int, t)) for t in T])
    W = np.zeros((len(co), len(names)))
    for i, c in enumerate(co):
        loc, _, t, _ = bvh.find_nearest(Vector(c))
        a, b, d = P[T[t]]
        q = np.array(loc)
        M = np.stack([b - a, d - a], 1)
        w = np.linalg.lstsq(M, q - a, rcond=None)[0]
        w = np.clip([1 - w.sum(), w[0], w[1]], 0, 1)
        W[i] = (w / w.sum()) @ W0[T[t]]
    L = np.array([n.endswith(".L") for n in names])
    R = np.array([n.endswith(".R") for n in names])
    if fix is not None:
        W = fix(W, co, names)
    e, cnt = neighbours(f, len(co))
    W = spread(W, e, cnt, rounds)
    lean = sm(-0.35, 0.35, co[:, 0])[:, None]
    W[:, L] *= lean
    W[:, R] *= 1 - lean
    if fix is not None:
        W = fix(W, co, names)
    top = np.sort(W, 1)[:, -4][:, None]
    W = np.where(W >= np.maximum(top, 0.01), W, 0)
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9), names


def image(name, arr, fmt="JPEG", colour=True):
    """An array (rows from the top, 0 to 1, 3 or 4 channels) as a packed picture."""
    import bpy
    h, w, c = arr.shape
    a = np.ones((h, w, 4), np.float32)
    a[..., :c] = np.clip(arr, 0, 1)
    im = bpy.data.images.new(name, w, h, alpha=c == 4)
    im.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    im.pixels.foreach_set(a[::-1].ravel())
    im.file_format = fmt
    im.update()
    im.pack()
    return im


def material(name, colour, normal=None, rough=0.9, cut=False):
    import bpy
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = colour
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = 0.0
    if normal is not None:
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = normal
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    if cut:
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    m.use_backface_culling = not cut
    return m


def islands(f, uv):
    """Which piece of the flattened skin each triangle is in."""
    at, up = {}, list(range(len(f)))

    def top(x):
        while up[x] != x:
            up[x] = up[up[x]]
            x = up[x]
        return x
    for t in range(len(f)):
        for k in range(3):
            j, m = k, (k + 1) % 3
            if f[t, j] > f[t, m]:
                j, m = m, j
            key = (f[t, j], f[t, m], *np.round(np.concatenate([uv[t, j], uv[t, m]]), 5))
            if key in at:
                up[top(t)] = top(at[key])
            else:
                at[key] = t
    return np.array([top(t) for t in range(len(f))])


def locks(co, f, uv, vn, W, F, grow, seed=5, tries=90000):
    """Loose locks of a long coat, laid on the finished skin. grow(P, N) -> spacing (inf where none grow), length, width, way, lift (radians
    off the skin), each a row a point. A lock is a bent three-sided blade of nine triangles that comes to a point. It wears the bit of the
    skin's own picture it grows out of and moves with it, so it costs no picture and no bone. Returns points, faces, uv, weights, normals."""
    R = np.random.default_rng(seed)
    a, b, c = co[f[:, 0]], co[f[:, 1]], co[f[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    t = R.choice(len(f), tries, p=area / area.sum())
    r1, r2 = np.sqrt(R.random(tries)), R.random(tries)
    B = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)
    P = (co[f[t]] * B[:, :, None]).sum(1)
    N = (vn[f[t]] * B[:, :, None]).sum(1)
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    gap, long, wide, way, lift = grow(P, N)
    cell, box, pick = 0.05, {}, []
    for i in np.where(np.isfinite(gap))[0]:                 # no two roots closer than the coat there asks for
        k, m = np.floor(P[i] / cell).astype(int), int(math.ceil(gap[i] / cell))
        if all(np.dot(P[j] - P[i], P[j] - P[i]) >= gap[i] ** 2 for x in range(-m, m + 1) for y in range(-m, m + 1) for z in range(-m, m + 1)
               for j in box.get((k[0] + x, k[1] + y, k[2] + z), ())):
            box.setdefault(tuple(k), []).append(i)
            pick.append(i)
    i = np.array(pick)
    n, d, r, L, w, up = N[i], way[i].astype(float), P[i], long[i] * R.uniform(0.75, 1.2, len(i)), wide[i] * R.uniform(0.8, 1.2, len(i)), lift[i] * R.uniform(0.6, 1.4, len(i))
    d = d + 0.22 * R.normal(size=d.shape)
    d -= n * (d * n).sum(1, keepdims=True)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    side = np.cross(d, n)
    bend = side * (R.uniform(-0.16, 0.16, len(i)) * L)[:, None]
    mid = r + (d * np.cos(up)[:, None] + n * np.sin(up)[:, None]) * (0.5 * L)[:, None] + bend * 0.3
    tip = mid + (d * np.cos(0.35 * up)[:, None] + n * np.sin(0.35 * up)[:, None]) * (0.5 * L)[:, None] + bend
    for q, off in ((mid, 0.16 * w), (tip, 0.10 * w)):        # never under the skin
        q += F.grad(q) * np.clip(off - F.sample(q), 0, None)[:, None]
    hi = n * (0.30 * w)[:, None]
    lo = n * (0.10 * w)[:, None]
    h = side * (0.5 * w)[:, None]
    V = np.stack([r - h - lo, r + h - lo, r + hi * 0.7, mid - 0.85 * h, mid + 0.85 * h, mid + hi, tip], 1)
    T = np.array([(0, 2, 5), (0, 5, 3), (2, 1, 4), (2, 4, 5), (1, 0, 3), (1, 3, 4), (3, 5, 6), (5, 4, 6), (4, 3, 6)])
    o = np.cross(V[0, T[0, 1]] - V[0, T[0, 0]], V[0, T[0, 2]] - V[0, T[0, 0]])
    if np.dot(o, V[0, T[0]].mean(0) - V[0].mean(0)) < 0:
        T = T[:, ::-1]
    faces = (T[None] + 7 * np.arange(len(i))[:, None, None]).reshape(-1, 3)
    # each point's place in the skin's picture: along the skin it lies over, so the hairs painted there run down it; where the picture is cut
    # in between, all of it on the triangle it grows from
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    bvh = BVHTree.FromPolygons([tuple(q) for q in co], [tuple(map(int, q)) for q in f])
    isle = islands(f, uv)
    bb = B[i]
    U = np.empty((len(i), 7, 2))
    for k in range(len(i)):
        u0 = (uv[t[i[k]]] * bb[k][:, None]).sum(0)
        size = math.sqrt(abs(np.linalg.det(uv[t[i[k]]][1:] - uv[t[i[k]]][0])) / max(area[t[i[k]]], 1e-9))                 # picture to a unit of skin
        ends = []
        for step in (0.5, 1.0):
            at, _, g, _ = bvh.find_nearest(Vector(r[k] + d[k] * L[k] * step))
            e = np.linalg.lstsq(np.stack([b[g] - a[g], c[g] - a[g]], 1), np.array(at) - a[g], rcond=None)[0]
            e = np.clip([1 - e.sum(), e[0], e[1]], 0, 1)
            x = (uv[g] * (e / e.sum())[:, None]).sum(0)
            far = np.linalg.norm(x - u0)
            if isle[g] != isle[t[i[k]]] or not 0.4 * step * L[k] * size < far < 1.8 * step * L[k] * size:
                x = None
            ends.append(x)
        m = uv[t[i[k]]].mean(0)
        if ends[0] is None:
            ends[0] = u0 + 0.6 * (m - u0)
        if ends[1] is None:
            ends[1] = ends[0]
        across = np.array((-(ends[0] - u0)[1], (ends[0] - u0)[0]))
        across *= 0.35 * w[k] * size / max(np.linalg.norm(across), 1e-9)
        U[k] = (u0 - across, u0 + across, u0, ends[0] - across, ends[0] + across, ends[0], ends[1])
    U = U.reshape(-1, 2)
    own = vnormals(V.reshape(-1, 3), faces).reshape(-1, 7, 3)
    nn = 0.32 * own + 0.68 * n[:, None]
    nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    w = np.repeat((W[f[t[i]]] * bb[:, :, None]).sum(1), 7, axis=0)
    top = np.sort(w, 1)[:, -4][:, None]
    w = np.where(w >= np.maximum(top, 0.01), w, 0)
    return V.reshape(-1, 3), faces, U[faces], w / w.sum(1, keepdims=True), nn.reshape(-1, 3)


# ------------------------------------------------------------------ the whole road, the same for every animal
def load_pack(path, meshname, moves):
    """The pack animal: its armature, its own body (for the weights) and only the moves the game plays."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 24
    bpy.ops.import_scene.gltf(filepath=path)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    src = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.split(".")[0] == meshname)
    for o in list(bpy.data.objects):
        if o not in (arm, src):
            bpy.data.objects.remove(o)
    for t in list(arm.animation_data.nla_tracks):
        if t.name not in moves:
            arm.animation_data.nla_tracks.remove(t)
    for a in list(bpy.data.actions):
        if a.name.split("_Armature")[0] not in moves and a.name not in moves:
            bpy.data.actions.remove(a)
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
        pb.custom_shape = None
    bpy.context.view_layer.update()
    return arm, src


def build(name, F, arm, src, out, *, target, keep, group, scale, paint, fix=None, rounds=6, size=1024, nsize=1024, relief=1.0, rough=0.9,
          reach=1.0, work=None, quality=74, seed_colours=None, grow=None):
    """Field to finished .glb. keep(co) where the triangles stay; group(co) which part a face belongs to; paint(P, N, F, ao) -> colour and
    relief height; everything in the skeleton's units."""
    import json
    import time
    import bpy
    t0 = time.time()
    say = lambda *a: print("[%5.1fs]" % (time.time() - t0), *a, flush=True)
    co, q = F.mesh()
    say("sculpt", len(co), "points", len(q), "quads")
    o = new_mesh(name, co, q)
    thin(o, target, keep(co))
    co, f = arrays(o)
    # settle the thinned points back on the sculpt
    co = co - F.grad(co) * np.clip(F.sample(co), -0.05, 0.05)[:, None]
    o.data.vertices.foreach_set("co", co.ravel())
    o.data.update()
    say("thinned to", len(f), "triangles")
    gr = group(co[f].mean(1))
    uv = unwrap(o, gr, scale)
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    say("flattened, atlas use %.0f%%" % (50 * np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum()))
    vn = vnormals(co, f)
    e, cnt = neighbours(f, len(co))

    D = getattr(F, "detail", F)                              # a finer sculpt of the same shape, for the pictures only

    def picture(px, which):
        R, C, P, N, U, V = texels(uv, f, co, vn, px)
        nh = D.grad(P, F.h * 0.8)
        nh = np.where((~((nh * N).sum(1) >= 0.1))[:, None], N, nh)
        mask = np.zeros((px, px), bool)
        mask[R, C] = True
        if which == "colour":
            ao = D.ao(P - nh * np.clip(D.sample(P), -0.15, 0.15)[:, None], nh, reach)
            col, _ = paint(P, nh, F, ao)
            img = np.zeros((px, px, 3), np.float32)
            img[R, C] = np.clip(col, 0, 1)
            return dilate(img, mask, 10)
        t = U - N * (U * N).sum(1, keepdims=True)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        b = np.cross(N, t)
        s = 0.012
        hh = [paint(P + d * s, nh, F, None)[1] for d in (t, -t, b, -b)]
        nn = nh - relief * (t * ((hh[0] - hh[1]) / (2 * s))[:, None] + b * ((hh[2] - hh[3]) / (2 * s))[:, None])
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        T = tangent_map(nn, N, U, V) * 0.5 + 0.5
        img = np.zeros((px, px, 3), np.float32)
        img[...] = (0.5, 0.5, 1)
        img[R, C] = T
        return dilate(img, mask, 10)

    colour = picture(size, "colour")
    normal = picture(nsize, "normal")
    say("painted")
    W, names = copy_weights(src, co, f, rounds, fix=fix)
    if grow is not None:                                     # a long coat: loose locks over the skin
        c2, f2, u2, w2, n2 = locks(co, f, uv, vn, W, F, grow)
        co, f, uv, W, vn = np.concatenate([co, c2]), np.concatenate([f, f2 + len(co)]), np.concatenate([uv, u2]), np.concatenate([W, w2]), np.concatenate([vn, n2])
        bpy.data.objects.remove(o)
        o = new_mesh(name, co, f)
        o.data.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
        say(len(f2) // 9, "locks,", len(f), "triangles in all")
    me = o.data
    for n in names:
        o.vertex_groups.new(name=n)
    for g, n in enumerate(names):
        for i in np.where(W[:, g] > 0)[0]:
            o.vertex_groups[n].add([int(i)], float(W[i, g]), "REPLACE")
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    if grow is not None:
        me.normals_split_custom_set_from_vertices([tuple(map(float, x)) for x in vn])
    me.materials.clear()
    me.materials.append(material("hide", image(name + "_colour", colour), image(name + "_normal", normal, colour=False), rough))
    say("weights on", len(names), "bones")
    bpy.data.objects.remove(src)
    o.parent = arm
    m = o.modifiers.new("Armature", "ARMATURE")
    m.object = arm
    o.name = me.name = name
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_skins=True, export_def_bones=False, export_animations=True,
                              export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True,
                              export_image_format="JPEG", export_image_quality=quality, export_jpeg_quality=quality,
                              export_tangents=False, export_yup=True)
    if work:
        from PIL import Image
        os.makedirs(work, exist_ok=True)
        for n, a in (("colour", colour), ("normal", normal)):
            Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(work, "%s-%s.png" % (name, n)))
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, name + ".blend"))
    lo, hi = co.min(0), co.max(0)
    say("wrote", os.path.basename(out), len(f), "triangles", os.path.getsize(out) // 1024, "KB", "box", np.round(lo, 2), np.round(hi, 2))
    return o


# ------------------------------------------------------------------ eyes: set in the skin, drawn with their lids
def on_skin(F, y, z, x0=0.1, x1=1.2):
    """The point of the right side of F at this y and z."""
    x = np.linspace(x1, x0, 400)
    d = F.sample(np.stack([x, np.full(400, y), np.full(400, z)], 1))
    return np.array((x[np.argmax(d < 0)], y, z))


def eye(col, p, at, out, nose, size, iris, white, pupil, rim, fold, duct=0.8):
    """Paint an eye into the skin at `at`: an almond between two lids with the ball in their shade. out points out of the skin, nose along
    the lids toward the nose; size is (half length, height of the upper lid, of the lower); pupil is (half length, half height)."""
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1) - at
    out = np.array(out, float) / np.linalg.norm(out)
    u = np.array(nose, float)
    u = u - out * (u @ out)
    u /= np.linalg.norm(u)
    v = np.cross(out, u)
    v = v if v[2] > 0 else -v
    L, up, lo = size
    a, b = q @ u, q @ v
    near = np.abs(q @ out) < 1.6 * L
    t = np.clip(a / L, -1, 1)
    top = up * np.maximum(1 - np.abs(t + 0.10 * (1 - t * t)) ** 2.2, 0) - 0.10 * L * t                 # the outer corner sits higher
    bot = -lo * np.maximum(1 - np.abs(t - 0.10 * (1 - t * t)) ** 2.0, 0) - 0.10 * L * t
    past = np.maximum(np.abs(a) - L, 0)
    d = np.maximum(np.maximum(b - top, bot - b), -9) + past                                            # under 0 between the lids
    d = np.where(near, d, 9.0)
    e = L * 0.09
    r = np.hypot(a / 1.35, b * 1.0)
    # round about: a soft hollow, the fold of the upper lid, the corner that runs down to the nose
    col = col * (1 - 0.30 * sm(1.1 * L, 0.2 * L, d))[:, None]
    line = np.abs(b - top - 0.30 * L)
    col = lay(col, col * fold, sm(0.09 * L, 0.02 * L, line) * sm(1.15 * L, 0.8 * L, np.abs(a)) * near * 0.8)
    col = lay(col, col * 1.35, sm(0.10 * L, 0.03 * L, np.abs(b - top - 0.17 * L)) * sm(0.9 * L, 0.5 * L, np.abs(a)) * near * 0.6)
    col = lay(col, col * 1.25, sm(0.12 * L, 0.03 * L, np.abs(bot - b - 0.20 * L)) * sm(0.9 * L, 0.5 * L, np.abs(a)) * near * 0.5)
    s = np.clip((a - 0.9 * L) / (duct * L), 0, 1)
    tear = np.abs(b + 0.10 * L + 0.55 * (a - L)) - 0.07 * L * (1 - s)
    col = lay(col, rim[None], sm(0.05 * L, -0.02 * L, tear) * (a > 0.8 * L) * (s < 1) * near * 0.8)
    col = lay(col, rim[None], sm(0.17 * L, 0.09 * L, d + 0.05 * L * (b < 0)))
    # the ball
    R = 0.62 * L
    c = np.repeat(white[None], len(p), 0)
    ir = iris * (0.75 + 0.55 * sm(0.2 * R, 0.8 * R, r) + 0.35 * sm(0.2 * R, -0.7 * R, b))[:, None]
    ir = lay(ir, iris * 0.25, sm(0.82 * R, 0.98 * R, r))
    c = lay(c, ir, sm(1.03 * R, 0.96 * R, r))
    k = np.hypot(a / pupil[0], b / pupil[1])
    c = lay(c, np.array((0.03, 0.025, 0.02))[None], sm(1.12, 0.92, k))
    c = c * (1 - 0.65 * sm(-0.30 * L, 0.0, b - top))[:, None]                                         # the upper lid's shadow
    c = lay(c, np.array((0.96, 0.95, 0.92))[None], sm(0.15 * L, 0.08 * L, np.hypot(a - 0.16 * L, b - 0.20 * L)))
    c = lay(c, c + 0.10, sm(0.22 * L, 0.05 * L, np.hypot(a + 0.22 * L, (b + 0.24 * L) * 1.6)))
    return lay(col, c, sm(0.015 * L, -0.03 * L, d)), d < 0.0


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def lay(col, new, w):
    return col * (1 - w[:, None]) + new * w[:, None]


# ------------------------------------------------------------------ helpers the horse, donkey, pig, dog and hen share
def along(co, pts):
    """How far along the line through pts each point lies (0 at the first, 1 at the second ...) and how far off the line it is."""
    pts = np.array(pts, float)
    best, at = np.full(len(co), 1e9), np.zeros(len(co))
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        t = np.clip((co - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        d = np.linalg.norm(co - a - t[:, None] * (b - a), axis=1)
        w = d < best
        best[w], at[w] = d[w], i + t[w]
    return at, best


def chain(W, co, names, w, bones, pts):
    """Give the points under w (0 to 1) to a row of bones, each fullest at its own place in pts and shared evenly between."""
    at, _ = along(co, pts)
    T = np.zeros_like(W)
    for k, n in enumerate(bones):
        T[:, names.index(n)] += np.clip(1 - np.abs(at - k), 0, 1)
    T /= np.maximum(T.sum(1, keepdims=True), 1e-9)
    return W * (1 - w[:, None]) + T * w[:, None]


def grid(F, near=0.3):
    """The points of F close to its surface, and where they sit in F.d."""
    d = F.d.reshape(-1)
    i = np.where(np.abs(d) < near)[0]
    n = F.d.shape
    a, b, c = np.unravel_index(i, n)
    ax = F.points()
    return np.stack([ax[0][a], ax[1][b], ax[2][c]], 1), i


def melt(F, G, k):
    """Melt the shapes of G (same grid) into F."""
    F.d = smin(F.d, G.d, k).astype(np.float32)


def tone(t, deep, mid, lit):
    """A colour from deep (0) through mid (0.5) to lit (1)."""
    t = np.clip(t, 0, 1)[:, None]
    return np.where(t < 0.5, deep + (mid - deep) * t * 2, mid + (lit - mid) * (t * 2 - 1))


def hairs(p, size, long, seed, down=(0, 0, 1)):
    """Fine strands that run along `down`: noise stretched that way."""
    d = np.array(down, float) / np.linalg.norm(down)
    a = p @ d
    q = p - a[:, None] * d + (a / long)[:, None] * d
    return noise(q, size, seed, 3)


class Placed:
    """Another animal's sculpting steps, set down smaller and somewhere else in F: a point p of theirs lands at at + size * (p - of)."""
    def __init__(self, F, size, of, at):
        self.F, self.size, self.of, self.at, self.h = F, size, np.array(of, float), np.array(at, float), F.h / size

    def out(self, p):
        return self.at + self.size * (np.array(p, float) - self.of)

    def back(self, p):
        return self.of + (np.array(p, float) - self.at) / self.size

    def loft(self, path, sect, k=0.1, **kw):
        self.F.loft([self.out(p) for p in path], [np.array(s, float) * self.size if not np.isscalar(s) else s * self.size for s in sect], k * self.size, **kw)

    def ball(self, c, r, k=0.1, **kw):
        self.F.ball(self.out(c), np.array(r, float) * self.size if not np.isscalar(r) else r * self.size, k * self.size, **kw)

    def sample(self, p):
        return self.F.sample(self.out(p)) / self.size
