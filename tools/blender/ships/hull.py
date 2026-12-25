"""What the four later ships share: a planked hull drawn from its own lines, decks, rails, masts and their gear, rolled sails, fenders and cargo.

A hull is `Hull(P, ys, section)`. `section(y)` gives the half section there as [(half width, z)] from the rail down to the keel, always the same number of points, so
line k of every section is one line of the ship from end to end: put a line wherever the colour changes and `band(k0, k1, ...)` planks between them.
"""
import math

import ship_kit as S
from ship_kit import A, V, lerp
from air_kit import CAT, Vector, X, Y, Z, box, lathe, tube, panel, post



def lines(y, W, top, low, n, fr, p=.62, tumble=0.0):
    """A half section: half width W at the widest, from `top` to `low`, round-bellied for a big n and sharp for one near 1. `fr` are the shares of the depth, 0 to 1."""
    out = []
    for d in fr:
        w = W * max(0.0, 1 - d ** n) ** p
        if d < .45:
            w *= 1 - tumble * (1 - d / .45) ** 2
        out.append((max(.05, w), lerp(top, low, d)))
    return out


class Hull:
    def __init__(s, P, ys, section, lean=None, thick=.09):
        s.P, s.Y, s.section, s.thick = P, ys, section, thick
        s.lean = lean or (lambda y, z: y)
        s.G = [section(y) for y in ys]
        s.rail = lambda y: section(y)[0]

    def pt(s, i, k, sg, grow=0.0):
        w, z = s.G[i][k]
        return V(sg * (w + grow), s.lean(s.Y[i], z), z)

    def side(s, y, z):
        """The half width of the hull at y and height z."""
        q = s.section(y)
        for (w0, z0), (w1, z1) in zip(q, q[1:]):
            if z >= z1:
                return lerp(w0, w1, min(1, max(0, (z0 - z) / max(1e-6, z0 - z1))))
        return q[-1][0]

    def band(s, k0, k1, cat, grow=0.0, n=1, tone=1.0, size=(2.4, 1.0), P=None, at=None, smooth=True, vary=.07):
        P = P or s.P
        idx = at or range(len(s.Y))
        idx = list(idx)
        for sg in (1, -1):
            for m in range(n):
                f0, f1 = m / n, (m + 1) / n
                L = 0.0
                P.tone = tone * (1 + vary * math.sin(m * 7.1 + k0 * 3.3 + sg))
                for i, j in zip(idx, idx[1:]):
                    a0, a1, b0, b1 = s.pt(i, k0, sg, grow), s.pt(i, k1, sg, grow), s.pt(j, k0, sg, grow), s.pt(j, k1, sg, grow)
                    P0, P1, Q0, Q1 = a0.lerp(a1, f0), a0.lerp(a1, f1), b0.lerp(b1, f0), b0.lerp(b1, f1)
                    out = Vector((sg, 0, -.4 * (s.G[i][k0][1] < .2)))
                    if (P0 - P1).length < .012 and (Q0 - Q1).length < .012:
                        continue
                    panel(P, cat, P1, Q1, Q0, P0, size, out, off=L / size[0] + m * .37 + (sg > 0) * .5, smooth=smooth)
                    L += (Q0 - P0).length
        P.tone = 1.0

    def wale(s, k, cat, r=.03, grow=.012, sides=4):
        """A thin timber along line k, both sides."""
        for sg in (1, -1):
            tube(s.P, cat, [s.pt(i, k, sg, grow) for i in range(len(s.Y))], [r] * len(s.Y), sides=sides)

    def inner(s, y, z):
        return max(.03, min(s.rail(y)[0], s.side(y, z)) - s.thick)

    def bulwark(s, cat, dz, y0, y1, step=1.6, P=None):
        """The inside of the sides, from the rail to the deck at dz(y)."""
        P = P or s.P
        n = max(1, round((y1 - y0) / step))
        ys = [lerp(y0, y1, i / n) for i in range(n + 1)]
        for sg in (1, -1):
            for i, (a, b) in enumerate(zip(ys, ys[1:])):
                ra, rb = s.rail(a), s.rail(b)
                p = lambda y, w, z: V(sg * w, s.lean(y, z), z)
                panel(P, cat, p(a, s.inner(a, dz(a)), dz(a)), p(b, s.inner(b, dz(b)), dz(b)), p(b, max(.03, rb[0] - s.thick), rb[1]), p(a, max(.03, ra[0] - s.thick), ra[1]),
                      (2.4, .6), (-sg, 0, .1), off=i * .5)

    def deck(s, cat, dz, y0, y1, dx=1.24, dy=1.6, P=None, n=12):
        """A deck cut into the board tile's own rectangles, each trimmed to the ship, so the boards run straight fore and aft."""
        P = P or s.P
        ed = [lerp(y0, y1, i / n) for i in range(n + 1)]
        o = [(s.inner(y, dz(y)) + .012, y) for y in ed]
        o = o + [(-x, y) for x, y in reversed(o)]
        m = max(1, round((y1 - y0) / dy))
        ys = [lerp(y0, y1, i / m) for i in range(m + 1)]
        half = max(x for x, _ in o)
        k = math.ceil(half / dx - .5)
        xs = [(i - .5) * dx for i in range(-k, k + 2)]
        for i, (a, b) in enumerate(zip(ys, ys[1:])):
            for x0, x1 in zip(xs, xs[1:]):
                poly = [(x0, a), (x1, a), (x1, b), (x0, b)]
                for (ax, ay), (bx, by) in zip(o, o[1:] + o[:1]):
                    side = lambda p: (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)
                    res = []
                    for p, q in zip(poly, poly[1:] + poly[:1]):
                        dp, dq = side(p), side(q)
                        if dp >= -1e-9:
                            res.append(p)
                        if (dp >= -1e-9) != (dq >= -1e-9):
                            t = dp / (dp - dq)
                            res.append((lerp(p[0], q[0], t), lerp(p[1], q[1], t)))
                    poly = [p for j, p in enumerate(res) if (V(*p, 0) - V(*res[j - 1], 0)).length > 1e-4] if len(res) > 2 else []
                    if len(poly) < 3:
                        break
                if len(poly) > 2:
                    z = lambda y: lerp(dz(a), dz(b), (y - a) / (b - a))
                    A.uvquad(P, cat, [V(x, s.lean(y, z(y)), z(y)) for x, y in poly], [((x - x0) / dx, (y - a) / (b - a)) for x, y in poly], Z, .93 + .14 * ((i * 7 + int(x0 * 3)) % 3) / 2)

    def cap(s, cat, w=.17, h=.06, inset=.035, lift=.02, y0=None, y1=None, P=None):
        for sg in (1, -1):
            ys = [y for y in s.Y if (y0 is None or y >= y0 - 1e-6) and (y1 is None or y <= y1 + 1e-6)]
            A.bent(P or s.P, cat, [V(sg * max(.03, s.rail(y)[0] - inset), s.lean(y, s.rail(y)[1]), s.rail(y)[1] + lift) for y in ys], h, w, (0, 0, 1))

    def heads(s, cat, ys, size=(.085, .10, .11), inset=.035):
        for sg in (1, -1):
            for y in ys:
                w, z = s.rail(y)
                box(s.P, cat, (sg * (w - inset), y, z + size[2] / 2 + .03), size, skip=(0,))

    def stern(s, cats, grow=None, P=None):
        """The flat stern: a strip across for every band, in `cats`."""
        q = [s.pt(len(s.Y) - 1, k, 1) for k in range(len(s.G[0]))]
        for k, cat in enumerate(cats):
            a, b = q[k], q[k + 1]
            if (a - b).length > .02:
                panel(P or s.P, cat, V(-b.x, b.y, b.z), V(b.x, b.y, b.z), V(a.x, a.y, a.z), V(-a.x, a.y, a.z), (2.4, 1.0), (0, 1, -.1), off=k * .4)
        return q

    def fence(s, cat, ys, h, rail=.05, r=.03, inset=.10, P=None, mid=True, base=None):
        """A railing standing on the rail (or at height base(y)): posts and one or two bars."""
        P = P or s.P
        for sg in (1, -1):
            f = [V(sg * (s.rail(y)[0] - inset), s.lean(y, 0), (base(y) if base else s.rail(y)[1])) for y in ys]
            for p in f:
                box(P, cat, p + Z * h / 2, (.07, .07, h), skip=(0, 1))
            A.bent(P, cat, [p + Z * h for p in f], rail, .10, (0, 0, 1))
            if mid:
                tube(P, cat, [p + Z * h * .52 for p in f], [r * .7] * len(f), sides=3)


# ------------------------------------------------------------------ masts and what hangs on them
class Mast:
    def __init__(s, foot, head):
        s.a, s.b = Vector(foot), Vector(head)
        s.up = (s.b - s.a).normalized()

    def on(s, z):
        return s.a.lerp(s.b, (z - s.a.z) / (s.b.z - s.a.z))

    def draw(s, P, cat, rows, sides=8):
        """rows [(z, radius)]."""
        tube(P, cat, [s.on(z) for z, _ in rows], [r for _, r in rows], sides=sides, caps=(False, True))

    def band(s, P, cat, z, r, h=.022):
        A.ring_bar(P, cat, s.on(z), s.up, r, h, seg=8, sides=3)

    def collar(s, P, cat, z, r):
        lathe(P, cat, V(0, s.on(z).y, z - .01), s.up, X, [(0, r + .11, r + .11), (.09, r + .09, r + .09), (.11, r + .02, r + .02)], sides=8)


def nest(P, wood, iron, M, z, R=.55, h=.75, bars=2, n=8):
    """A round top: a dished floor on brackets, posts and rings of rail."""
    c = M.on(z)
    lathe(P, wood, c - Z * .34, Z, X, [(0, .15, .15), (.30, R * .94, R * .94), (.34, R * 1.06, R * 1.06), (.41, R * 1.06, R * 1.06), (.41, .10, .10)], sides=9)
    for k in range(n):
        a = 2 * math.pi * (k + .5) / n
        d = V(math.cos(a), math.sin(a), 0) * R * .97
        post(P, wood, c + d + Z * .06, c + d + Z * h, .045, .045, up=d, size=(2.4, .6), ends=False)
    for j in range(bars):
        A.ring_bar(P, wood, c + Z * lerp(h, .42 * h, j / max(1, bars)), Z, R * .97, .035 if j == 0 else .022, seg=9, sides=4 if j == 0 else 3)


def shrouds(P, rope, wood, iron, H, M, zb, ys, rungs=12, r=.017, spread=.05, top=.08, step=None, dead=True):
    """The ropes from the masthead to the ship's side, with rungs tied across to climb by."""
    for sg in (1, -1):
        feet = []
        for y in ys:
            w, z = H.rail(y)
            x = sg * (w + spread)
            if dead:
                for dz in (.11, .30):
                    lathe(P, iron, (x - .04, y, z + dz), X, Y, [(0, .06, .06), (.08, .06, .06)], sides=4, caps=(sg < 0, sg > 0))
                q = H.side(y, z - .42)
                post(P, iron, V(x + sg * .01, y, z + .06), V(sg * (q + .03), y, z - .42), .025, .05, up=Y)
            a, b = V(x, y, z + (.34 if dead else .02)), M.on(zb) + V(sg * top, 0, 0)
            tube(P, rope, [a, b], [r] * 2, sides=3)
            feet.append((a, b))
        for k in range(rungs):
            t = .06 + k * .86 / rungs
            tube(P, rope, [feet[0][0].lerp(feet[0][1], t), feet[-1][0].lerp(feet[-1][1], t)], [.0125] * 2, sides=3)


def spar(P, wood, a, b, r, iron=None, bands=(.12, .88), sides=7):
    a, b = Vector(a), Vector(b)
    tube(P, wood, [a, a.lerp(b, .25), a.lerp(b, .75), b], [r * .62, r, r, r * .62], sides=sides, caps=(True, True))
    if iron is not None:
        for t in bands:
            A.ring_bar(P, iron, a.lerp(b, t), b - a, r * 1.02, .014, seg=6, sides=3)


def _fit(a, b):
    """A run a..b of a texture that repeats every 1, moved to lie inside one tile (a tile's neighbour on the board is another material)."""
    w = min(1.0, b - a)
    a = a % 1.0
    a = 1 - w if a + w > 1 else a
    return a, a + w


def rolled(P, cloth, rope, a, b, r, drop=.34, n=5, m=4, thick=.13, side=None, rng=None):
    """A sail rolled up under its spar a..b: loose bunches of cloth between ties. Each bunch droops in a curve and is creased along its length."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    side = Vector(side) if side is not None else d.cross(Z).normalized()
    K = 6
    rows = []
    for i in range(n * m + 1):
        t = i / (n * m)
        f = (t * n) % 1.0
        g = math.sin(math.pi * f) ** .9 if 0 < f < 1 else 0.0
        w = lerp(.55, 1.0, g) * thick
        h = lerp(.36 * drop, drop * (1 + .16 * math.sin(int(t * n - 1e-6) * 5.3)), g)
        c = a.lerp(b, t) - Z * (r + .01)
        ring = []
        for k in range(K):
            q = 2 * math.pi * k / K
            fold = 1 + (.17 * math.sin(k * 2.4 + i * .8)) * (.4 + g)
            ring.append((c + side * math.cos(q) * w * fold + Z * (-h * .5 + math.sin(q) * h * .5 * (1 if math.sin(q) > 0 else fold)), k / K))
        rows.append(ring)
    L = (b - a).length / .8
    for i, (p, q) in enumerate(zip(rows, rows[1:])):
        c = (a.lerp(b, (i + .5) / (n * m))) - Z * drop * .4
        for k in range(K):
            j = (k + 1) % K
            P.smooth = True
            t = 1 + .10 * math.sin(k * 2.4 + i * .8) + .04 * math.sin(i * 3.1)
            u0, u1 = i / (n * m) * L % 1, i / (n * m) * L % 1 + L / (n * m)
            v = (k % 4) * .24
            u0, u1 = _fit(u0, u1)
            A.uvquad(P, cloth, [p[k][0], p[j][0], q[j][0], q[k][0]], [(v, u0), (v + .24, u0), (v + .24, u1), (v, u1)], (p[k][0] + q[j][0]) / 2 - c, t)
    P.smooth = False
    for e, s in ((rows[0], -1), (rows[-1], 1)):
        A.poly(P, cloth, [p for p, _ in e], d * s)
    for i in range(n + 1):
        t = min(.995, max(.005, i / n))
        A.ring_bar(P, rope, a.lerp(b, t) - Z * .055, d, r + .062, .016, seg=5, sides=3)


# ------------------------------------------------------------------ things hung on her and stowed in her
def fender(P, cat, rope, H, y, sg, h=.62, r=.15, drop=.30, z=None):
    """A plaited bag of rope hung over the side to take the knocks."""
    w, zr = H.rail(y)
    zt = (zr if z is None else z) - drop
    x = max(H.side(y, zt), H.side(y, zt - h * .5)) + r * .72
    rows = [(-h, r * .30, r * .30), (-h * .70, r * .98, r * .98), (-h * .34, r * .90, r * .90), (0, r * .22, r * .22)]
    P.smooth = True
    lathe(P, cat, V(sg * x, y, zt), Z, X, rows, sides=6, rot=y)
    P.smooth = False
    tube(P, rope, [V(sg * x, y, zt), V(sg * (w + .06), y, zr + .05), V(sg * (w - .12), y, zr + .05)], [.018] * 3, sides=3)


def bale(P, c, s, cat, rope, yaw=0.0, tone=1.0, ties=True):
    """A bundle in canvas: a square parcel, creased, with a rope round it each way."""
    c = Vector(c)
    rr = A.rng
    sx, sy, sz = (q / 2 for q in s)
    R = A.Matrix.Rotation(yaw, 3, "Z")
    n, q = 12, 5.0

    def at(a, k, h, rough=0.0):
        ca, sa = math.cos(a), math.sin(a)
        m = (abs(ca) ** q + abs(sa) ** q) ** (-1 / q) * k
        w = [rough * rr.uniform(-1, 1) for _ in range(3)] if rough else (0, 0, 0)
        return c + R @ V(ca * m * sx + w[0], sa * m * sy + w[1], h * sz + w[2])
    ring = [[P.bm.verts.new(at(2 * math.pi * (i + .5) / n, k, h, .018 if h > -.9 else 0)) for i in range(n)] for h, k in ((-1.0, .93), (-.1, 1.0), (.62, .96), (.95, .80))]
    top = P.bm.verts.new(at(0, 0, .99))
    was, P.smooth, t0 = P.smooth, True, P.tone
    P.tone = tone
    for a, b in zip(ring, ring[1:]):
        for i in range(n):
            P.face([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]], cat, c)
    for i in range(n):
        P.face([ring[-1][i], ring[-1][(i + 1) % n], top], cat, c)
    P.smooth, P.tone = was, t0
    if ties:
        for along, off in ((0, rr.uniform(-.18, .18)), (1, rr.uniform(-.18, .18))):
            L, W = (sx, sy) if along == 0 else (sy, sx)
            pts = [(-1.03, -.8), (-1.02, .66), (-.78, 1.03), (.78, 1.03), (1.02, .66), (1.03, -.8)]
            tube(P, rope, [c + R @ (V(u * L, off * W, h * sz) if along == 0 else V(off * W, u * L, h * sz)) for u, h in pts], [.018] * 6, sides=3)


def cask(P, foot, r, h, wood, hoop, tone=1.0, sides=9):
    f = Vector(foot)
    t0, P.tone = P.tone, tone
    lathe(P, wood, f, Z, X, [(0, r * .84, r * .84), (h * .3, r * .98, r * .98), (h * .7, r * .98, r * .98), (h, r * .84, r * .84), (h - .03, r * .80, r * .80), (h - .031, 0, 0)], sides=sides)
    for t, k in ((h * .10, .91), (h * .30, .985), (h * .68, .985), (h - .10, .90)):
        lathe(P, hoop, f + Z * t, Z, X, [(0, r * k + .012, r * k + .012), (.045, r * k + .012, r * k + .012)], sides=sides)
    P.tone = t0


def crate(P, c, s, cat, edge, yaw=0.0, tone=1.0, cross=True):
    """A timber case: boards, a frame round every edge you see, and a slanting batten."""
    c = Vector(c)
    sx, sy, sz = (q / 2 for q in s)
    R = A.Matrix.Rotation(yaw, 3, "Z")
    t0, P.tone = P.tone, tone
    box(P, cat, c, s, rot=R, skip=(0,))
    w = .075
    for nx, ny, L in ((1, 0, sy), (-1, 0, sy), (0, 1, sx), (0, -1, sx)):
        n = V(nx, ny, 0)
        t = V(-ny, nx, 0)
        o = n * (sx if nx else sy)
        f = lambda u, z, d=.012: c + R @ (o + n * d + t * u + Z * z)
        for u in (-1, 1):
            post(P, edge, f(u * (L - w / 2 + .012), -sz), f(u * (L - w / 2 + .012), sz), w, .03, up=R @ n, ends=False)
        for z in (-1, 1):
            post(P, edge, f(-L, z * (sz - w / 2)), f(L, z * (sz - w / 2)), w, .034, up=R @ n, ends=False)
        if cross:
            post(P, edge, f(-L + w, -sz + w), f(L - w, sz - w), w * .9, .022, up=R @ n, ends=False)
    P.tone = t0


def mound(P, c, L, W, H, cat, rope, ties=5, n=11, m=8, power=2.6, runs=(-.45, .45), tone=1.0, end=.62, tile=.9, rough=.022):
    """A long heap under one cover, tied down across and along: c is the middle of its foot, L fore and aft."""
    c = Vector(c)
    rr = A.rng

    def at(u, a, k=1.0):
        """u -1..1 along, a 0..pi over the top."""
        e = (1 - abs(u) ** 4) ** (1 / 4) if abs(u) < 1 else 0
        e = lerp(end, 1, e)
        ca, sa = math.cos(a), math.sin(a)
        q = (abs(ca) ** power + abs(sa) ** power) ** (-1 / power)
        return c + V(ca * q * W / 2 * e * k, u * L / 2, sa * q * H * lerp(e, 1, .4) * k)
    grid = []
    for i in range(m + 1):
        u = -1 + 2 * i / m
        grid.append([at(u, math.pi * k / n) + V(rr.uniform(-1, 1), 0, rr.uniform(-1, 1) if 0 < k < n else 0) * rough for k in range(n + 1)])
    dist = lambda k: k / n * (W / 2 + H) * 1.5 / tile
    for i in range(m):
        for k in range(n):
            P.smooth = True
            q = [grid[i][k], grid[i][k + 1], grid[i + 1][k + 1], grid[i + 1][k]]
            u0, u1 = _fit(i / m * L / tile, (i + 1) / m * L / tile)
            v0, v1 = _fit(dist(k), dist(k + 1))
            A.uvquad(P, cat, q, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], (q[0] + q[2]) / 2 - c, tone * (1 + .05 * math.sin(i * 4.1 + k * 2.3)))
    P.smooth = False
    for i, s in ((0, -1), (m, 1)):
        A.poly(P, cat, grid[i], (0, s, .1))
    for t in range(ties):
        u = -.86 + 1.72 * t / max(1, ties - 1)
        tube(P, rope, [at(u, math.pi * k / 8, 1.035) for k in range(9)], [.024] * 9, sides=3)
    for a in runs:
        tube(P, rope, [at(u, math.pi / 2 + a, 1.05) for u in (-1, -.7, -.3, .3, .7, 1)], [.022] * 6, sides=3)


def coil(P, rope, x, y, z, R=.2):
    for k, q in enumerate((1.0, .66)):
        A.ring_bar(P, rope, (x, y, z + .03 + .045 * (k == 2)), Z, R * q, .032, seg=8, sides=3)


def tex_cloth(cross=.35, seam=1.0):
    """`ship_kit.tex_sail` with the cross seams faint, as from a few metres off they read as bricks."""
    import numpy as np

    def f(h, w, inset):
        u, v = A._uv(h, w, inset)
        a = 1 + (np.clip(A._swatch("canvas", h, w, 1.1), .6, 1.3) - 1) * .4
        du, dv = np.minimum(u, 1 - u), np.minimum(v, 1 - v)
        a = a * (1 - .15 * seam * np.clip(1 - du / .085, 0, 1)) * (1 - .05 * cross * np.clip(1 - dv / .02, 0, 1))
        a = np.where((np.abs((v * 16) % 1.0 - .5) < .22) & (np.abs(du - .045) < .012), a * lerp(1, .62, seam), a)
        a = np.where(du < .012, a * lerp(1, .66, seam), a)
        a = np.where(dv < .0035, a * lerp(1, .74, cross), a)
        a = a * (.965 + .07 * A.bh.fbm(h, w, 3, 14, 3, 77)) * A._blotch(h, w, 3, 78, .035)
        return a[..., None] * np.ones(3)
    return f


def tex_leaded(h, w, inset, across=4, along=5):
    """A window of small diamond panes in lead."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    a, b = u * across, v * along
    d = np.minimum(np.abs(((a + b) % 1.0) - .5), np.abs(((a - b) % 1.0) - .5))
    pane = (np.floor(a + b + .5) * 7.3 + np.floor(a - b + .5) * 3.1) % 1.0
    g = .86 + .22 * pane
    e = np.minimum(np.minimum(u, 1 - u) * across, np.minimum(v, 1 - v) * along)
    lead = np.clip(1.6 - np.minimum(d, e) / .055, 0, 1)
    g = g * (1 - lead) + .30 * lead
    return g[..., None] * np.array((1.0, 1.0, .98))


def tex_plait(h, w, inset):
    """Rope worked into a basket weave, for fenders."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    a, b = u * 5, v * 6
    k = (np.floor(a) + np.floor(b)) % 2
    s, t = np.where(k > 0, a % 1, b % 1), np.where(k > 0, b % 1, a % 1)
    g = (.62 + .45 * np.sin(np.pi * s) ** .6) * (.88 + .16 * np.sin(np.pi * t)) * (.94 + .10 * np.sin((s * 3 + t) * 2 * np.pi))
    return g[..., None] * np.ones(3)


def far_hull(F, H, bands, near, stern=None):
    """The hull again for the far copy: `bands` [(k0, k1, cat)] over the stations `near`."""
    F.smooth = True
    for sg in (1, -1):
        for k0, k1, cat in bands:
            for i, j in zip(near, near[1:]):
                q = [H.pt(i, k1, sg, .01), H.pt(j, k1, sg, .01), H.pt(j, k0, sg, .01), H.pt(i, k0, sg, .01)]
                A.uvquad(F, cat, q, [(0, 0), (.8, 0), (.8, .8), (0, .8)], (sg, 0, -.2))
    F.smooth = False
    q = [H.pt(len(H.Y) - 1, k, 1) for k in range(len(H.G[0]))]
    for k0, k1, cat in stern or bands:
        a, b = q[k0], q[k1]
        A.quad(F, cat, [V(-b.x, b.y, b.z), V(b.x, b.y, b.z), V(a.x, a.y, a.z), V(-a.x, a.y, a.z)], (0, 1, 0))


def tex_shutter(h, w, inset, across=4, along=6):
    """A painted shutter or screen: a frame round a lattice of thin bars with shade behind."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    a, b = (u * across) % 1.0, (v * along) % 1.0
    bar = np.clip(1 - np.minimum(np.minimum(a, 1 - a) / .17, np.minimum(b, 1 - b) / .17), 0, 1) ** .4
    frame = (np.minimum(np.minimum(u, 1 - u) * across, np.minimum(v, 1 - v) * along) < .42).astype(float)
    g = np.maximum(bar, frame)
    g = (.40 + .66 * g) * (.95 + .10 * A._swatch("canvas", h, w, 1.0) / 2)
    return g[..., None] * np.ones(3)
