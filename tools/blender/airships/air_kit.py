"""What the two airships, the mooring mast and the hangar share (docs/art/sheets/{pilgrims-patience,sweep-of-vossgard,mooring-mast,airship-hangar}.md;
tools/blender/briefs/airships-1.md).

Each build_<id>.py calls `begin(cfg)` (palette, one 1024 px atlas, one material), makes its Parts, and `end(cfg, pieces, empties)`, which paints the
light and shade into the vertex colours, writes staged/<id>.glb and reads it back to check it. The primitives (box, beam, tube, lathe, sweep) are the
covered wagon's, from vehicles/build_wagon.py.

Metres. The front (a ship's nose, the hangar's great doors) faces Blender -Y (glTF +Z), up is +Z, the ground is Z = 0 and the model stands over the
origin. Looking at the front, the viewer's right is +X; a ship's own left (port) is +X and its own right (starboard) is -X.

A face can be given its own texture coordinates (`tile`, `uvquad`), so that a woven, netted, bricked or slated surface runs on unbroken from face to
face; everything else is cut from its painted swatch at random, as the wagon's planks are.
"""
import json
import math
import os
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "vehicles"))
import build_wagon as W  # noqa: E402

C, bh = W.C, W.bh
STAGED = os.path.join(HERE, "staged")
X, Y, Z = W.X, W.Y, W.Z
tube, lathe, sweep = W.tube, W.lathe, W.sweep
rng = W.rng
lerp = W.lerp
CAT = {}
CELL = {}
COUNT = {}


class Part(W.Part):
    """The wagon's Part, with a mark on the faces that carry their own texture coordinates."""

    def __init__(self, name, tone=1.0, smooth=True):
        super().__init__(name)
        self.keep = self.bm.faces.layers.int.new("keepuv")
        self.uv = self.bm.loops.layers.uv["UVMap"]
        self.cl = self.bm.faces.layers.int["cat"]
        self.tl = self.bm.faces.layers.float["tone"]
        self.col = self.bm.loops.layers.float_color["Color"]
        self.tone = tone
        self.smooth = smooth


def box(P, cat, c, size, rot=None, skip=()):
    """A sawn block: flat faces with crisp edges. skip: faces left out because nothing sees them (0 under, 1 top, 2 -Y, 3 +X, 4 +Y, 5 -X, before `rot`)."""
    c = Vector(c)
    sx, sy, sz = size
    q = [Vector((dx * sx / 2, dy * sy / 2, dz * sz / 2)) for dz in (-1, 1) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if rot is not None:
        q = [rot @ p for p in q]
    v = [P.bm.verts.new(c + p) for p in q]
    was, P.smooth = P.smooth, False
    for i, idx in enumerate(((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))):
        if i not in skip:
            P.face([v[k] for k in idx], cat, c)
    P.smooth = was
    return v


def beam(P, cat, p0, p1, w, h, up=Z, ends=True):
    """A sawn timber from p0 to p1, w wide and h deep (h along `up`). ends=False when both ends are buried in something."""
    p0, p1, up = Vector(p0), Vector(p1), Vector(up)
    d = p1 - p0
    ln = d.length
    d.normalize()
    u = up - d * up.dot(d)
    if u.length < 1e-4:
        u = X - d * X.dot(d)
    u.normalize()
    s = d.cross(u).normalized()
    return box(P, cat, (p0 + p1) / 2, (w, ln, h), Matrix(((s.x, d.x, u.x), (s.y, d.y, u.y), (s.z, d.z, u.z))), () if ends else (2, 4))


def post(P, cat, p0, p1, w, h, up=Z, size=(2.4, .6), ends=True, skip=()):
    """A long sawn timber, its grain running along it (a `beam` squeezes its whole length into one tile). skip: sides left out (0 +side, 1 -side, 2 +up, 3 -up)."""
    p0, p1, up = Vector(p0), Vector(p1), Vector(up)
    d = (p1 - p0).normalized()
    u = up - d * up.dot(d)
    u = (u if u.length > 1e-4 else X - d * X.dot(d)).normalized()
    s = d.cross(u).normalized()
    o = rng.uniform(0, size[0])
    for i, (n, a, b, ha, hb) in enumerate(((s, u, u, w, h), (-s, u, u, w, h), (u, s, s, h, w), (-u, s, s, h, w))):
        if i not in skip:
            m = n * ha / 2
            panel(P, cat, p0 + m - a * hb / 2, p1 + m - a * hb / 2, p1 + m + a * hb / 2, p0 + m + a * hb / 2, size, n, jitter=.05, off=o + i * .37)
    if ends:
        for p, n in ((p0, -d), (p1, d)):
            quad(P, cat, [p + s * w / 2 + u * h / 2, p - s * w / 2 + u * h / 2, p - s * w / 2 - u * h / 2, p + s * w / 2 - u * h / 2], n)


def bent(P, cat, pts, w, d, n, size=(2.4, .6), closed=False, skip=()):
    """A flat timber frame following pts (all in one plane, n its normal), w across the face, d deep, its corners mitred. skip: 0 the face, 1 the back, 2 and 3 the edges."""
    pts, n = [Vector(p) for p in pts], Vector(n).normalized()
    k = len(pts)
    off = []
    for i, p in enumerate(pts):
        a = pts[i - 1] if i or closed else None
        b = pts[(i + 1) % k] if i < k - 1 or closed else None
        s = [n.cross((q - r).normalized()) for q, r in ((p, a), (b, p)) if q is not None and r is not None]
        m = sum(s, Vector()).normalized()
        off.append(m / max(.4, m.dot(s[0])) * w / 2)
    run = rng.uniform(0, 2)
    for i in range(k if closed else k - 1):
        j = (i + 1) % k
        a, b, oa, ob, h = pts[i], pts[j], off[i], off[j], n * d / 2
        s = n.cross((b - a).normalized())
        for q, (A0, B0, B1, A1, nn) in enumerate(((a - oa + h, b - ob + h, b + ob + h, a + oa + h, n), (a - oa - h, b - ob - h, b + ob - h, a + oa - h, -n),
                                                  (a + oa - h, b + ob - h, b + ob + h, a + oa + h, s), (a - oa - h, b - ob - h, b - ob + h, a - oa + h, -s))):
            if q not in skip:
                panel(P, cat, A0, B0, B1, A1, size, nn, jitter=.05, off=run)
        run += (b - a).length


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def shade(c, dark=0.62):
    """A material from one colour: what the texture is tinted to, and what its undersides go to."""
    b = hexc(c) if isinstance(c, str) else tuple(c)
    return {"dark": tuple(x * dark for x in b), "base": b, "light": b}


# ------------------------------------------------------------------ materials
def begin(cfg):
    """cfg: id, seed, materials {name: (swatch name | texture function(h, w, inset) | None, hex, metres a tile[, cell size of 512])}."""
    mats = cfg["materials"]
    CAT.clear(), CELL.clear()
    for d in (W.TILE, W.REF, W.PALKEY, W.PAL):
        d.clear()
    free = [[True] * 8 for _ in range(8)]                                       # an 8 x 8 board of 64 px cells (of 512)
    for x in range(4, 8):
        free[0][x] = False                                                      # the solid swatches live there
    order = sorted(mats, key=lambda n: -(mats[n][3] if len(mats[n]) > 3 else 128))
    cells = {}
    for name in order:
        s = (mats[name][3] if len(mats[name]) > 3 else 128) // 64
        spot = next((x, y) for y in range(8) for x in range(8) if x + s <= 8 and y + s <= 8 and x % s == 0 and y % s == 0
                    and all(free[y + j][x + i] for i in range(s) for j in range(s)))
        for i in range(s):
            for j in range(s):
                free[spot[1] + j][spot[0] + i] = False
        cells[name] = (spot[0] * 64, spot[1] * 64, (spot[0] + s) * 64, (spot[1] + s) * 64)
    makers = {}
    for i, name in enumerate(mats):
        sw, col, ref = mats[name][:3]
        CAT[name] = 20 + i
        W.TILE[20 + i] = name
        W.REF[20 + i] = ref
        W.PALKEY[20 + i] = name
        W.LOOK_K[name] = 1.0
        W.PAL[name] = shade(col)
        rgb = hexc(col)
        if sw is None:
            makers[name] = (lambda c: (lambda h, w: np.tile(np.array(c, float), (h, w, 1))))(rgb)
        elif callable(sw):
            makers[name] = (lambda fn, c: (lambda h, w: C.tint(fn(h, w, 6) if fn.__code__.co_argcount > 2 else fn(h, w), c)))(sw, rgb)
        else:
            makers[name] = (lambda s, c: (lambda h, w: C.swatch_cell(s, h, w, c)))(sw, rgb)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(cells, W.SWATCHES)
    img = bh.make_image(C.atlas(makers))
    W.MAT.clear()
    W.MAT.append(C._atlas_material("airfield", img)[0])
    W.MAT.append(C._atlas_material("glazing", img)[0])                            # the same picture, seen from the front only: a pane shows its streaks from outside and is clear from within
    W.MAT[1].use_backface_culling = True
    rng.seed(cfg.get("seed", 5))


# ------------------------------------------------------------------ generated textures: periodic over the cell inside its inset, so tiles join
def _uv(h, w, inset):
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    return (xx - inset + 0.5) / (w - 2 * inset), (yy - inset + 0.5) / (h - 2 * inset)


def _swatch(name, h, w, amount=1.0):
    a = C.swatch_cell(name, h, w, (0.5, 0.5, 0.5)).mean(axis=2) / 0.5
    return 1.0 + (a - 1.0) * amount


def _seamless(a, m=24):
    """Blend a texture's edges into each other so that it repeats."""
    h, w = a.shape[:2]
    out = a.copy()
    for k in range(m):
        t = 0.5 * (1 - k / m)
        out[:, k] = a[:, k] * (1 - t) + a[:, w - 1 - k] * t
        out[:, w - 1 - k] = a[:, w - 1 - k] * (1 - t) + a[:, k] * t
    b = out.copy()
    for k in range(m):
        t = 0.5 * (1 - k / m)
        out[k] = b[k] * (1 - t) + b[h - 1 - k] * t
        out[h - 1 - k] = b[h - 1 - k] * (1 - t) + b[k] * t
    return out


def _blotch(h, w, k, seed, amount):
    """Damp stains and sun-bleached patches that repeat with the tile: slow noise round 1."""
    a = _seamless(bh.fbm(h, w, k, k, 3, seed), max(8, h // 8))
    return 1.0 + (a - a.mean()) / max(1e-6, a.std()) * amount


def tex_grain(k=1.7, seed=21, dark=0.10):
    """Weathered timber: the timber swatch with its grain drawn as hard as the look sheets ink it, and a few long dark checks."""
    def f(h, w, inset):
        g = _swatch("timber", h, w, k)
        yy, xx = np.mgrid[0:h, 0:w].astype(float)
        a = np.clip(g, 0.45, 1.35) * _blotch(h, w, 3, seed, 0.05)
        r = np.random.default_rng(seed)
        horiz = np.abs(np.diff(g, axis=0)).mean() > np.abs(np.diff(g, axis=1)).mean()          # which way the swatch's own grain runs
        across, along = (yy / h, xx / w) if horiz else (xx / w, yy / h)
        for _ in range(9):
            c, m, L = r.random(), r.random(), r.uniform(.18, .5)
            near = np.abs(((across - c + 0.004 * np.sin(along * 19 + c * 9)) + .5) % 1 - .5) < 0.0035
            span = np.abs(((along - m) + .5) % 1 - .5) < L / 2
            a = np.where(near & span, a * (0.62 - dark), a)
        return a[..., None] * np.ones(3)
    return f


def tex_glass(h, w, inset):
    """A pane with the sky in it: pale, with three slanting streaks and a darker foot."""
    u, v = _uv(h, w, inset)
    a = 0.90 + 0.10 * v
    s = u * 0.9 + v * 0.55
    for c, t, k in ((.36, .060, .20), (.52, .022, .15), (1.02, .085, .22), (1.18, .02, .12)):
        a = a + k * np.clip(1.4 - np.abs(s - c) / t, 0, 1)
    a = a * (1 - 0.16 * np.clip(1 - np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) / .07, 0, 1))
    return a[..., None] * np.array((0.985, 1.0, 1.0))


def tex_net(across=2, along=1, width=0.050):
    """Silk under a net of tarred rope: `across` x `along` diamonds a tile. v runs along the bag."""
    def f(h, w, inset):
        u, v = _uv(h, w, inset)
        silk = _seamless(_swatch("canvas", h, w, 0.9)) * _blotch(h, w, 4, 33, 0.055)
        a, b = u * across, v * along
        d = np.minimum(np.abs(((a + b) % 1.0) - 0.5), np.abs(((a - b) % 1.0) - 0.5))     # distance to the nearest of the two sets of diagonals
        d = np.abs(d)
        rope = np.clip(1.0 - d / (width * 1.0), 0, 1)
        soft = np.clip(1.0 - d / (width * 3.2), 0, 1)                                       # the silk swells between the ropes
        s = np.clip(silk, 0.7, 1.25)[..., None] * np.ones(3)
        s = s * (1.04 - 0.30 * soft ** 1.5)[..., None]
        k = np.clip(rope * 2.2, 0, 1)[..., None]
        tw = (0.8 + 0.35 * np.sin((u + v) * 2 * np.pi * 18))[..., None]
        return s * (1 - k) + np.array((0.34, 0.31, 0.31)) * tw * k
    return f


def tex_wicker(h, w, inset):
    """Basket weave: flat willow rods going over and under upright stakes."""
    u, v = _uv(h, w, inset)
    rows, stakes = 26, 12
    r, s = np.floor(v * rows), np.floor(u * stakes)
    fv, fu = v * rows - r, u * stakes - s
    over = ((r + s) % 2) == 0
    rod = np.sin(np.pi * fv) ** 0.6 * np.where(over, 0.72 + 0.34 * np.sin(np.pi * fu), 0.60 + 0.26 * np.abs(np.cos(np.pi * fu)))
    rr = np.random.default_rng(3)
    tone = rr.uniform(0.82, 1.15, rows + 2)[(r.astype(int)) % rows]
    grain = 0.9 + 0.2 * _swatch("timber", h, w, 0.8) - 0.1
    return (np.clip(0.18 + 0.82 * rod * tone * grain, 0.08, 1.3))[..., None] * np.array((1.0, 0.98, 0.95))


def tex_stitched(h, w, inset):
    """One panel of sailcloth, sewn to its neighbours all round with big stitches."""
    u, v = _uv(h, w, inset)
    a = np.clip(_swatch("canvas", h, w, 1.1), 0.6, 1.3)
    du, dv = np.minimum(u, 1 - u), np.minimum(v, 1 - v)
    d = np.minimum(du, dv)
    a = a * (1.0 - 0.32 * np.clip(1 - d / 0.055, 0, 1))                                   # the hem, in its own shadow
    along = np.where(du < dv, v, u)
    st = (np.abs(((along * 9) % 1.0) - 0.5) < 0.13) & (d < 0.05)
    seam = d < 0.010
    a = np.where(st, 0.34, a)
    a = np.where(seam, 0.42, a)
    streak = (0.94 + 0.12 * bh.fbm(h, w, 3, 14, 3, 77)) * _blotch(h, w, 3, 78, 0.03)
    return (a * streak)[..., None] * np.ones(3)


def tex_boards(n=6, gap=0.022, seed=9, nails=True, vary=0.15, joint=0.30, grain=1.15):
    """`n` upright boards a tile, each its own tone, with dark joints. v runs up the board."""
    def f(h, w, inset):
        u, v = _uv(h, w, inset)
        r = np.random.default_rng(seed)
        k = np.floor(u * n).astype(int) % n
        fu = (u * n) % 1.0
        g = _seamless(np.rot90(C.swatch_cell("timber", w, h, (0.5, 0.5, 0.5)).mean(axis=2) / 0.5)[:h, :w])
        g = np.clip(1 + (g - 1) * grain, 0.45, 1.4)
        a = g * r.uniform(1 - vary, 1 + vary * 0.8, n)[k]
        a = np.where(np.minimum(fu, 1 - fu) < gap * n / 2, joint, a)
        a = np.where((fu > gap * n / 2) & (fu < gap * n * 0.95), a * 1.06, a)
        if nails:
            nail = (np.abs(((v * 2) % 1.0) - 0.5) < 0.012) & (np.abs(np.abs(fu - 0.5) - 0.22) < 0.05)
            a = np.where(nail, 0.35, a)
        warm = r.uniform(-0.03, 0.03, n)[k]
        return np.stack([a * (1 + warm), a, a * (1 - warm)], axis=-1)
    return f


def tex_brick(h, w, inset):
    """Stretcher bond, 8 courses of 3 bricks a tile, lime joints."""
    u, v = _uv(h, w, inset)
    rows, per = 8, 3
    r = np.floor(v * rows).astype(int)
    uu = u * per + (r % 2) * 0.5
    s = np.floor(uu).astype(int)
    fv, fu = (v * rows) % 1.0, uu % 1.0
    rr = np.random.default_rng(5)
    t = rr.uniform(0.80, 1.16, (rows, per))[r % rows, s % per]
    a = t * (0.9 + 0.2 * bh.fbm(h, w, 14, 14, 3, 61)) * (1.08 - 0.22 * (1 - fv))
    col = a[..., None] * np.array((1.0, 1.0, 1.0))
    joint = (np.minimum(fv, 1 - fv) < 0.075) | (np.minimum(fu, 1 - fu) < 0.028)
    return np.where(joint[..., None], np.array((1.02, 1.36, 1.62)) * 0.92, col)


def tex_slate(h, w, inset):
    """10 courses of slates a tile, dark joints, each slate its own blue or grey."""
    u, v = _uv(h, w, inset)
    rows, per = 10, 6
    r = np.floor(v * rows).astype(int)
    uu = u * per + (r % 2) * 0.5 + 0.13 * np.sin(r * 2.4)
    s = np.floor(uu).astype(int)
    fv, fu = (v * rows) % 1.0, uu % 1.0
    rr = np.random.default_rng(8)
    t = rr.uniform(0.88, 1.10, (rows, per))[r % rows, s % per]
    blue = rr.uniform(-0.03, 0.03, (rows, per))[r % rows, s % per]
    a = t * (0.88 + 0.24 * bh.fbm(h, w, 20, 10, 3, 62)) * (1.10 - 0.28 * fv)
    a = np.where(fv < 0.10, a * 0.45, a)                                                   # the shadow under the course above is at each slate's foot
    a = np.where(np.minimum(fu, 1 - fu) < 0.035, a * 0.5, a)
    return np.stack([a * (1 - blue), a, a * (1 + blue)], axis=-1)


# ------------------------------------------------------------------ faces with their own texture coordinates
def uvquad(P, c, pts, uvs, n=None, tone=None):
    """One face through pts; uvs in tiles, 0 to 1 inside the material's cell. n: the way it should face."""
    vs = [P.bm.verts.new(p) for p in pts]
    f = P.face(vs, c)
    if f is None:
        return None
    u0, v0, u1, v1 = bh.tile_uv_rect(W.TILE[c])
    for l in f.loops:
        k = vs.index(l.vert)
        l[P.uv].uv = (u0 + uvs[k][0] * (u1 - u0), v0 + uvs[k][1] * (v1 - v0))
    f[P.keep] = 1
    if tone is not None:
        f[P.tl] = tone
    if n is not None:
        f.normal_update()
        if f.normal.dot(Vector(n)) < 0:
            f.normal_flip()
    return f


def tile(P, c, o, u, v, la, lb, n, size, off=(0.0, 0.0), holes=(), jitter=0.06, clip=None):
    """A flat rectangle (o, unit vectors u and v, la x lb) cut into the material's tiles, `size` = (metres along u, along v) a tile. holes: (a0, a1, b0, b1)
    left open. clip(a, b): a function that moves a grid point (used where a wall meets a slope); a face it flattens is left out."""
    o, u, v, n = Vector(o), Vector(u), Vector(v), Vector(n)
    ca = {0.0, la}
    cb = {0.0, lb}
    k = math.ceil(off[0] / size[0]) if off[0] else 0
    a = size[0] - (off[0] % size[0])
    while a < la - 1e-6:
        ca.add(round(a, 6))
        a += size[0]
    b = size[1] - (off[1] % size[1])
    while b < lb - 1e-6:
        cb.add(round(b, 6))
        b += size[1]
    for h0, h1, h2, h3 in holes:
        ca |= {x for x in (h0, h1) if 0 < x < la}
        cb |= {x for x in (h2, h3) if 0 < x < lb}
    ca, cb = sorted(ca), sorted(cb)
    for a0, a1 in zip(ca, ca[1:]):
        for b0, b1 in zip(cb, cb[1:]):
            if a1 - a0 < 1e-5 or b1 - b0 < 1e-5:
                continue
            am, bm = (a0 + a1) / 2, (b0 + b1) / 2
            if any(h0 < am < h1 and h2 < bm < h3 for h0, h1, h2, h3 in holes):
                continue
            ka, kb = math.floor((am + off[0]) / size[0]), math.floor((bm + off[1]) / size[1])
            cs = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
            if clip:
                cs = [clip(p, q) for p, q in cs]
            uv = [((p + off[0]) / size[0] - ka, (q + off[1]) / size[1] - kb) for p, q in cs]
            uvquad(P, c, [o + u * p + v * q for p, q in cs], uv, n, P.tone * rng.uniform(1 - jitter, 1 + jitter))


def quad(P, c, pts, n):
    f = P.face([P.bm.verts.new(p) for p in pts], c)
    if f:
        f.normal_update()
        if f.normal.dot(Vector(n)) < 0:
            f.normal_flip()
    return f


def poly(P, c, pts, n):
    """A flat many-sided face, fanned from its middle."""
    m = sum((Vector(p) for p in pts), Vector()) / len(pts)
    for a, b in zip(pts, list(pts[1:]) + [pts[0]]):
        quad(P, c, [a, b, m], n)


def prism(P, c, pts, d):
    """A flat outline given depth: pts pushed out both ways by d / 2 (a vector)."""
    d = Vector(d)
    a = [Vector(p) + d / 2 for p in pts]
    b = [Vector(p) - d / 2 for p in pts]
    poly(P, c, a, d)
    poly(P, c, b, -d)
    m = sum((Vector(p) for p in pts), Vector()) / len(pts)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        e = (a[i] + a[j]) / 2 - m
        t = (a[j] - a[i]).normalized()
        nn = t.cross(d).normalized()
        if nn.dot(e) < 0:
            nn = -nn
        quad(P, c, [a[i], a[j], b[j], b[i]], nn)


def rivet(P, c, centre, n, size=0.045, height=0.016):
    n = Vector(n).normalized()
    a = X if abs(n.x) < 0.9 else Y
    u = n.cross(a).normalized()
    v = n.cross(u).normalized()
    ctr = Vector(centre)
    h = size / 2
    top = P.bm.verts.new(ctr + n * height)
    vs = [P.bm.verts.new(ctr + u * h * a_ + v * h * b_) for a_, b_ in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    for k in range(4):
        f = P.face([vs[k], vs[(k + 1) % 4], top], c)
        if f:
            f.normal_update()
            if f.normal.dot(n) < 0:
                f.normal_flip()


def rope(P, a, b, r=0.014, sag=0.0, n=1, c="rope", sides=3):
    a, b = Vector(a), Vector(b)
    pts = [a.lerp(b, i / n) - Z * sag * 4 * (i / n) * (1 - i / n) for i in range(n + 1)]
    tube(P, CAT[c], pts, [r] * len(pts), sides=sides)


def knot(P, p, r=0.035, c="rope"):
    lathe(P, CAT[c], Vector(p) - Z * r, Z, X, [(0, 0, 0), (r, r, r), (2 * r, 0, 0)], sides=4)


def ring_bar(P, c, centre, axis, R, r, seg=16, sides=4, arc=(0, 2 * math.pi), squash=1.0):
    """A round bar bent into a ring (or part of one) about `axis`."""
    axis = Vector(axis).normalized()
    a = X if abs(axis.x) < 0.9 else Y
    u = axis.cross(a).normalized()
    v = axis.cross(u).normalized()
    full = abs(arc[1] - arc[0] - 2 * math.pi) < 1e-6
    pts = [Vector(centre) + (u * math.cos(t) + v * math.sin(t) * squash) * R for t in [arc[0] + (arc[1] - arc[0]) * i / seg for i in range(seg + 1)]]
    if full:
        pts[-1] = pts[0]
    tube(P, c, pts, [r] * len(pts), sides=sides)


def coil(P, c, centre, axis, R, r, turns=4, seg=12, gap=None):
    """Rope lying in a coil or wound on a drum: rings side by side along the axis."""
    axis = Vector(axis).normalized()
    gap = gap or r * 2
    for k in range(turns):
        ring_bar(P, c, Vector(centre) + axis * (k - (turns - 1) / 2) * gap, axis, R, r, seg=seg, sides=4)


def ships_wheel(P, hub, R, wood, metal, spokes=8, tilt=0.0):
    """A ship's wheel in the X-Z plane, its handles past the rim, its axle running aft (+Y)."""
    hub = Vector(hub)
    ring_bar(P, CAT[wood], hub, Y, R * 0.74, R * 0.08, seg=20, sides=4)
    
    lathe(P, CAT[wood], hub - Y * R * 0.13, Y, X, [(0, R * .10, R * .10), (R * .03, R * .16, R * .16), (R * .23, R * .16, R * .16), (R * .26, R * .10, R * .10)], sides=10, caps=(True, True))
    lathe(P, CAT[metal], hub - Y * R * 0.17, Y, X, [(0, 0, 0), (R * .03, R * .07, R * .07), (R * .06, R * .07, R * .07)], sides=8)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes + tilt
        d = Vector((math.cos(a), 0, math.sin(a)))
        tube(P, CAT[wood], [hub + d * R * t for t in (0.12, 0.45, 0.78, 0.90, 1.0)], [R * x for x in (.045, .062, .036, .055, .030)], sides=4, caps=(False, True))


def lever(name, pivot, h=0.55, knob="brass", bar="brass", lean=0.0):
    """One hand lever standing up from its pivot: a flat bar and a round knob. The game leans it about X."""
    P = Part(name)
    p = Vector(pivot)
    q = p + Vector((0, lean, h))
    tube(P, CAT[bar], [p - Z * 0.02, q], [0.020, 0.014], sides=5)
    lathe(P, CAT[knob], q - Z * 0.02, Z, X, [(0, .014, .014), (.02, .034, .034), (.05, .040, .040), (.08, .026, .026), (.09, 0, 0)], sides=8)
    lathe(P, CAT[bar], p - X * 0.03, X, Y, [(0, .035, .035), (.06, .035, .035)], sides=8, caps=(True, True))
    return P, tuple(p)


def sandbag(P, top, r=0.13, h=0.36, c="canvas", neck="rope", tone=1.0, sides=7):
    """A canvas ballast bag hanging by its neck from `top`."""
    t = Vector(top)
    P.tone = tone
    rows = [(-h, 0, 0), (-h * .95, r * .66, r * .6), (-h * .66, r, r * .92), (-h * .17, r * .24, r * .22), (-h * .04, r * .42, r * .36)]
    lathe(P, CAT[c], t, Z, X, rows, sides=sides, rot=rng.random())
    P.tone = 1.0
    lathe(P, CAT[neck], t - Z * h * .17, Z, X, [(-.016, r * .22, r * .22), (0, r * .34, r * .34), (.016, r * .22, r * .22)], sides=4)


def lantern(P, foot, s=1.0, glass="glow", metal="brass", G=None, sides=8):
    """A brass ship's lantern standing (or hung) on `foot`: base, glass in four bars, a stepped cap and a ring."""
    f = Vector(foot)
    k = lambda rows: [(a * s, b * s, b * s) for a, b in rows]
    lathe(P, CAT[metal], f, Z, X, k([(0, .10), (.03, .15), (.07, .15), (.10, .11), (.13, .11)]), sides=sides, caps=(True, True))
    lathe(G or P, CAT[glass], f + Z * .13 * s, Z, X, k([(0, .085), (.11, .10), (.26, .085)]), sides=sides)
    for a in range(4):
        t = math.pi / 4 + a * math.pi / 2
        d = Vector((math.cos(t), math.sin(t), 0)) * .115 * s
        tube(P, CAT[metal], [f + d + Z * .12 * s, f + d + Z * .40 * s], [.010 * s] * 2, sides=4)
    lathe(P, CAT[metal], f + Z * .39 * s, Z, X, k([(0, .11), (.02, .155), (.05, .15), (.12, .075), (.15, .085), (.18, .05), (.20, 0)]), sides=sides, caps=(True, False))
    ring_bar(P, CAT[metal], f + Z * .63 * s, Y, .05 * s, .010 * s, seg=8, sides=3)


def rope_ladder(name, top, length, width=0.42, rung="timber", along=Y):
    P = Part(name)
    t = Vector(top)
    a = Vector(along)
    for sg in (-1, 1):
        rope(P, t + a * sg * width / 2, t + a * sg * width / 2 - Z * length, 0.015)
    n = max(1, int(length / 0.3))
    for k in range(n):
        z = -(k + 1) * length / n + 0.04
        tube(P, CAT[rung], [t + a * (-width / 2 - .05) + Z * z, t + a * (width / 2 + .05) + Z * z], [.021] * 2, sides=5, caps=(True, True))
    return P, tuple(t)


def propeller(name, centre, R, c, hub="iron", twist=32, along=Y, blades=2, width=1.0):
    """Carved blades across the shaft, twisted, on an iron hub. Turns about Y."""
    P = Part(name)
    o = Vector(centre)
    prof = [(.10, .030), (.18, .050), (.34, .088), (.55, .112), (.75, .104), (.90, .076), (.98, .040), (1.0, .012)]
    for b in range(blades):
        q = 2 * math.pi * b / blades
        out, side = Z * math.cos(q) + X * math.sin(q), X * math.cos(q) - Z * math.sin(q)
        rings = []
        for t, w in prof:
            a = math.radians(twist * (1.25 - .8 * t))
            ch = (side * math.cos(a) + Y * math.sin(a)) * w * R * 1.18 * width
            th = (Y * math.cos(a) - side * math.sin(a)) * (0.030 * (1 - .7 * t)) * R
            m = o + out * t * R
            rings.append([P.bm.verts.new(m + ch), P.bm.verts.new(m + th), P.bm.verts.new(m - ch), P.bm.verts.new(m - th)])
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(4):
                P.face([r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]], CAT[c], lambda q, out=out: o + out * (q - o).dot(out))
        P.face(rings[-1], CAT[c], o)
    lathe(P, CAT[hub], o - Y * .09, Y, X, [(0, .085, .085), (.18, .085, .085), (.22, .06, .06), (.27, 0, 0)], sides=8, caps=(True, False))
    return P, tuple(o)


# ------------------------------------------------------------------ finishing: texture coordinates, light and shade, the objects
def occlusion(parts, rays=40, reach=2.2, floor=0.42, soft=None, ground=0.0):
    """How open each corner of each face is to the sky and its surroundings, 1 (open) down to `floor`; the ground counts, at height `ground`."""
    verts, faces = [], []
    for P in parts:
        P.bm.verts.ensure_lookup_table()
        P.bm.verts.index_update()
        base = len(verts)
        verts += [v.co.copy() for v in P.bm.verts]
        faces += [[base + v.index for v in f.verts] for f in P.bm.faces]
    g = len(verts)
    verts += [Vector((-60, -60, ground)), Vector((60, -60, ground)), Vector((60, 60, ground)), Vector((-60, 60, ground))]
    faces.append([g, g + 1, g + 2, g + 3])
    tree = BVHTree.FromPolygons(verts, faces)
    dirs = []
    for i in range(rays):                                                       # a fixed set of directions, evenly over the sphere
        z = 1 - 2 * (i + .5) / rays
        a = i * math.pi * (3 - math.sqrt(5))
        q = math.sqrt(1 - z * z)
        dirs.append(Vector((q * math.cos(a), q * math.sin(a), z)))
    memo = {}

    def at(p, n):
        key = (round(p.x, 2), round(p.y, 2), round(p.z, 2), round(n.x, 1), round(n.y, 1), round(n.z, 1))
        if key in memo:
            return memo[key]
        o = p + n * 0.02
        s = t = 0.0
        for d in dirs:
            c = d.dot(n)
            if c <= 0.05:
                continue
            hit = tree.ray_cast(o, d, reach)
            t += c
            s += c * (1.0 if hit[0] is None else (hit[3] / reach) ** 0.7)
        memo[key] = floor + (1 - floor) * (s / t if t else 1.0)
        return memo[key]
    return at


def finish(P, origin, parent, at, cfg):
    bm = P.bm
    bm.normal_update()
    grime = cfg.get("grime", 0.0)
    stain, clear = cfg.get("stain", {}), cfg.get("clear", ())
    for f in bm.faces:
        c = f[P.cl]
        if not f[P.keep]:
            W.assign_uv(f, P.uv, c)
        COUNT[W.TILE[c]] = COUNT.get(W.TILE[c], 0) + len(f.verts) - 2
        mid = f.calc_center_median()
        f.material_index = 1 if W.TILE[c] in clear else 0
        dirt, reach = stain.get(W.TILE[c], (0.0, 1.0))
        glow = W.TILE[c] in cfg.get("glow", ())
        for l in f.loops:
            p = l.vert.co.lerp(mid, 0.12)
            k = 1.0 if glow else at(p, f.normal)
            tone = f[P.tl]
            if grime and p.z < 0.9:
                tone *= 1 - grime * (1 - max(p.z, 0) / 0.9)
            if dirt:                                                              # weather: slow stains over the whole piece, so no two metres of it are the same colour
                q = l.vert.co / reach
                tone *= 1 - dirt * W.clamp(0.5 + 1.1 * noise.noise(q) + 0.5 * noise.noise(q * 2.7 + Vector((7, 3, 1))))
            nz = f.normal.z if not f.smooth else l.vert.normal.z
            pal = W.PAL[W.TILE[c]]
            t = 1.0 if glow else W.clamp(0.72 + 0.42 * nz)
            l[P.col] = tuple(min(1.0, W.lin(W.clamp((pal["dark"][i] + (pal["light"][i] - pal["dark"][i]) * t) * tone)) / max(1e-5, W.lin(pal["light"][i])) * k) for i in range(3)) + (1.0,)
    import bmesh
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    org = Vector(origin)
    for v in bm.verts:
        v.co -= org
    mesh = bpy.data.meshes.new(P.name)
    bm.to_mesh(mesh)
    bm.free()
    for a in list(mesh.attributes):
        if a.name in ("cat", "tone", "keepuv"):
            mesh.attributes.remove(a)
    tris = len(mesh.polygons)
    mesh.materials.append(W.MAT[0])
    if any(p.material_index for p in mesh.polygons):
        mesh.materials.append(W.MAT[1])
    obj = bpy.data.objects.new(P.name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent[0]
        obj.location = org - parent[1]
    else:
        obj.location = org
    return obj, tris


def end(cfg, pieces, empties, out=None):
    """pieces: {name: (Part, origin[, parent name])}, the fixed piece first. empties: {name: (x, y, z)[, parent]}: a 3-tuple, or (place, parent)."""
    at = occlusion([v[0] for v in pieces.values()], reach=cfg.get("reach", 2.2), floor=cfg.get("floor", 0.42))
    made, tris = {}, {}
    todo = dict(pieces)
    while todo:
        for name in list(todo):
            v = todo[name]
            par = v[2] if len(v) > 2 else None
            if par and par not in made:
                continue
            obj, tris[name] = finish(v[0], v[1], made[par] if par else None, at, cfg)
            made[name] = (obj, Vector(v[1]))
            del todo[name]
    places = {}
    for name, v in empties.items():
        loc, par = (v if isinstance(v[0], (tuple, list, Vector)) else (v, None))
        e = bpy.data.objects.new(name, None)
        e.empty_display_size = 0.15
        bpy.context.scene.collection.objects.link(e)
        e.location = Vector(loc) - (made[par][1] if par else Vector())
        if par:
            e.parent = made[par][0]
        places[name] = Vector(loc)
    out = out or os.path.join(STAGED, cfg["id"] + ".glb")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_apply=True, export_extras=True, export_texcoords=True, export_normals=True,
                              export_vertex_color="MATERIAL", export_materials="EXPORT", export_image_format="AUTO", export_jpeg_quality=82,
                              export_cameras=False, export_lights=False, export_animations=False)
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    total = sum(tris.values())
    print("BY MATERIAL", ", ".join("%s %d" % kv for kv in sorted(COUNT.items(), key=lambda q: -q[1])), "| picture %d kB" % (len(bh.ATLAS_JPG[0]) // 1000))
    for n in made:
        print("PIECE %-14s at (%.2f, %.2f, %.2f) tris %d" % (n, *made[n][1], tris[n]))
    ok = check(cfg, out, total, list(made), places)
    print("AIR_CHECKS", cfg["id"], "PASS" if ok else "FAIL")
    return ok


def world_bounds(j):
    """Every node's bounds in the world, from the file itself (no node is turned at rest)."""
    out = {}

    def walk(i, off):
        n = j["nodes"][i]
        t = Vector(n.get("translation", [0, 0, 0])) + off
        assert "rotation" not in n or max(abs(x) for x in n["rotation"][:3]) < 1e-6, n.get("name")
        lo = hi = t
        if "mesh" in n:
            acc = [j["accessors"][p["attributes"]["POSITION"]] for p in j["meshes"][n["mesh"]]["primitives"]]
            lo = Vector([min(a["min"][k] for a in acc) for k in range(3)]) + t
            hi = Vector([max(a["max"][k] for a in acc) for k in range(3)]) + t
        out[n.get("name")] = (Vector((lo.x, -hi.z, lo.y)), Vector((hi.x, -lo.z, hi.y)), "mesh" in n, Vector((t.x, -t.z, t.y)))   # back to Blender's axes
        for c in n.get("children", []):
            walk(c, t)
    for r in j["scenes"][0]["nodes"]:
        walk(r, Vector())
    return out


def check(cfg, path, total, names, places):
    data = open(path, "rb").read()
    jl = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + jl])
    b = world_bounds(j)
    ok = True

    def report(label, good, extra=""):
        nonlocal ok
        ok = ok and bool(good)
        print("CHECK", "ok  " if good else "FAIL", label, extra)
    want = names + list(places)
    report("every named piece and empty is in the file", all(n in b for n in want), ", ".join(n for n in want if n not in b))
    for n, p in places.items():
        report("empty %s where it should be" % n, (b[n][3] - p).length < 0.01, "(%.2f, %.2f, %.2f)" % tuple(b[n][3]))
    skip = cfg.get("moving_out", ())
    lo = Vector([min(v[0][k] for n, v in b.items() if v[2] and n not in skip) for k in range(3)])
    hi = Vector([max(v[1][k] for n, v in b.items() if v[2] and n not in skip) for k in range(3)])
    print("SIZE x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f" % (lo.x, hi.x, lo.y, hi.y, lo.z, hi.z))
    for label, got, need, tol in [(s[0], eval(s[1], {"lo": lo, "hi": hi, "b": b}), s[2], s[3]) for s in cfg.get("sizes", [])]:
        report("%s %.2f m" % (label, need), abs(got - need) <= tol, "%.3f" % got)
    report("under %d triangles" % cfg.get("tris", 10000), total < cfg.get("tris", 10000), str(total))
    report("file under %.2f MB" % cfg.get("mb", 1.0), os.path.getsize(path) < cfg.get("mb", 1.0) * 1e6, "%.2f MB" % (os.path.getsize(path) / 1e6))
    report("one JPEG image, no blending", [i.get("mimeType") for i in j["images"]] == ["image/jpeg"] and all(m.get("alphaMode", "OPAQUE") != "BLEND" for m in j["materials"]))
    return ok


def panel(P, c, p00, p10, p11, p01, size, n, holes=(), jitter=0.06, off=0.0, smooth=False):
    """A four-cornered wall panel (p00 to p10 along the bottom, p01 to p11 along the top) cut into the material's tiles, `size` = (metres along, metres up).
    holes: (a0, a1, b0, b1) in metres along the bottom and up the middle, left open. off: where along the tile the panel starts, so that
    neighbours run on."""
    p00, p10, p11, p01 = (Vector(p) for p in (p00, p10, p11, p01))
    la = ((p10 - p00).length + (p11 - p01).length) / 2
    lb = ((p01 - p00).length + (p11 - p10).length) / 2
    o0 = off % size[0]

    def at(a, b):
        s, t = a / la, b / lb
        return p00.lerp(p10, s).lerp(p01.lerp(p11, s), t)

    def cuts(L, sz, o, extra):
        v = {0.0, L} | {x for x in extra if 1e-4 < x < L - 1e-4}
        x = sz - o
        while x < L - 0.02:
            v.add(x)
            x += sz
        return sorted(v)
    ca = cuts(la, size[0], o0, [x for h in holes for x in h[:2]])
    cb = cuts(lb, size[1], 0.0, [x for h in holes for x in h[2:]])
    was, P.smooth = P.smooth, smooth
    for a0, a1 in zip(ca, ca[1:]):
        for b0, b1 in zip(cb, cb[1:]):
            am, bm = (a0 + a1) / 2, (b0 + b1) / 2
            if a1 - a0 < 1e-4 or b1 - b0 < 1e-4 or any(h[0] < am < h[1] and h[2] < bm < h[3] for h in holes):
                continue
            ka, kb = math.floor((am + o0) / size[0] + 1e-6), math.floor(bm / size[1] + 1e-6)
            uv = [((a + o0) / size[0] - ka, b / size[1] - kb) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
            uv = [(min(1, max(0, q[0])), min(1, max(0, q[1]))) for q in uv]
            uvquad(P, c, [at(a0, b0), at(a1, b0), at(a1, b1), at(a0, b1)], uv, n, P.tone * rng.uniform(1 - jitter, 1 + jitter))
    P.smooth = was


def bag(P, c, centre, half, R, sides, rows, power=2.4, rot=0.0, tone=None):
    """The gas bag: a long pointed spindle along Y, one tile of `c` to each side and row. Returns r(y) and the surface function."""
    o = Vector(centre)
    r = lambda y: R * max(0.0, 1 - (abs(y - o.y) / half) ** power)

    def at(y, a, lift=0.0):
        """The point on the bag at y, `a` radians round from +X towards the top."""
        q = r(y) + lift
        return Vector((o.x + q * math.cos(a), y, o.z + q * math.sin(a)))
    ys = [o.y - half + 2 * half * i / rows for i in range(rows + 1)]
    ring = [[P.bm.verts.new(at(y, rot + 2 * math.pi * k / sides)) for k in range(sides)] if 0 < i < rows else None for i, y in enumerate(ys)]
    tips = {0: P.bm.verts.new(at(ys[0], 0)), rows: P.bm.verts.new(at(ys[-1], 0))}
    u0, v0, u1, v1 = bh.tile_uv_rect(W.TILE[c])
    for i in range(rows):
        for k in range(sides):
            j = (k + 1) % sides
            if ring[i] is None:
                vs, uv = [tips[i], ring[i + 1][j], ring[i + 1][k]], [(.5, 0), (1, 1), (0, 1)]
            elif ring[i + 1] is None:
                vs, uv = [ring[i][k], ring[i][j], tips[rows]], [(0, 0), (1, 0), (.5, 1)]
            else:
                vs, uv = [ring[i][k], ring[i][j], ring[i + 1][j], ring[i + 1][k]], [(0, 0), (1, 0), (1, 1), (0, 1)]
            f = P.face(vs, c, lambda q: Vector((o.x, q.y, o.z)))
            if f is None:
                continue
            for l in f.loops:
                q = uv[vs.index(l.vert)]
                l[P.uv].uv = (u0 + q[0] * (u1 - u0), v0 + q[1] * (v1 - v0))
            f[P.keep] = 1
            f[P.tl] = tone(i, k) if tone else 1.0
    return r, at


def bag_strip(P, c, at, y, a0, a1, width, thick, n=4, lift=0.01):
    """A strap lying on the bag across its waist, from angle a0 to a1 at y."""
    pts, axes = [], []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        pts.append(at(y, a, lift))
        axes.append((Y, Vector((math.cos(a), 0, math.sin(a)))))
    sweep(P, c, pts, axes, width / 2, thick / 2)


def turnbuckle(P, foot, d, s=1.0):
    """A rust-red wooden block between two iron eyes, standing at `foot` and pulling along `d`. Returns where its rope ties on."""
    f, d = Vector(foot), Vector(d).normalized()
    tube(P, CAT["iron"], [f, f + d * .13 * s], [.022 * s] * 2, sides=3)
    beam(P, CAT["red"], f + d * .11 * s, f + d * .36 * s, .085 * s, .085 * s, up=X)
    tube(P, CAT["iron"], [f + d * .35 * s, f + d * .44 * s], [.02 * s] * 2, sides=3)
    return f + d * .43 * s
