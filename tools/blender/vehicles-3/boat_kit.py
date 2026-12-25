"""What the paddle steamer and the galley share: a planked hull laid between girth lines, a deck cut to its outline, and cargo. On ../ships/ship_kit.py (origin on the
waterline, bow to -Y, port +X). Files go to this folder's staged/."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ships"))
import ship_kit as S  # noqa: E402
from ship_kit import A, V, curve, lerp  # noqa: E402,F401
from air_kit import CAT, Part, Vector, X, Y, Z, box, beam, lathe, tube, sweep, panel, post, quad  # noqa: E402,F401

S.STAGED = os.path.join(HERE, "staged")
rr = A.rng


class Hull:
    """ys: stations. girth(y): the half section as [(half width, z)] from the rail down to the keel."""

    def __init__(self, ys, girth):
        self.ys, self.G = ys, [girth(y) for y in ys]

    def pt(self, i, k, sg, grow=0.0):
        w, z = self.G[i][k]
        return V(sg * (w + grow), self.ys[i], z)

    def strip(self, P, k0, k1, cat, n=1, grow=0.0, tone=1.0, tile=(2.4, 1.0), sides=(1, -1), smooth=True):
        """`n` planks between girth lines k0 and k1, running the length of her with their grain."""
        for sg in sides:
            for m in range(n):
                f0, f1, L = m / n, (m + 1) / n, 0.0
                P.tone = tone * (1 + .07 * math.sin(m * 7.1 + k0 * 3.3 + sg))
                for i in range(len(self.ys) - 1):
                    a0, a1, b0, b1 = self.pt(i, k0, sg, grow), self.pt(i, k1, sg, grow), self.pt(i + 1, k0, sg, grow), self.pt(i + 1, k1, sg, grow)
                    P0, P1, Q0, Q1 = a0.lerp(a1, f0), a0.lerp(a1, f1), b0.lerp(b1, f0), b0.lerp(b1, f1)
                    panel(P, cat, P1, Q1, Q0, P0, tile, V(sg, 0, -.4 * (k0 >= 3)), off=L / tile[0] + m * .37 + (sg > 0) * .5, smooth=smooth)
                    L += (Q0 - P0).length
        P.tone = 1.0


def clip(poly, outline):
    """A convex outline (anticlockwise) cut out of poly, both [(x, y)]."""
    for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
        side = lambda p: (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)
        res = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            if side(p) >= -1e-9:
                res.append(p)
            if (side(p) >= -1e-9) != (side(q) >= -1e-9):
                t = side(p) / (side(p) - side(q))
                res.append((lerp(p[0], q[0], t), lerp(p[1], q[1], t)))
        poly = [p for k, p in enumerate(res) if math.dist(p, res[k - 1]) > 1e-4] if len(res) > 2 else []
        if len(poly) < 3:
            return []
    return poly


def deck(P, cat, half, z, y0, y1, dx=1.2, dy=1.5, up=1):
    """Boards fore and aft between y0 and y1, trimmed to the half widths half(y), at height z(y)."""
    n = max(1, round((y1 - y0) / dy))
    m = 14
    edge = [(half(lerp(y0, y1, i / m)), lerp(y0, y1, i / m)) for i in range(m + 1)]
    outline = edge + [(-x, y) for x, y in reversed(edge)]
    W = max(x for x, _ in edge)
    k = math.ceil(W / dx - .5)
    for i in range(n):
        a, b = lerp(y0, y1, i / n), lerp(y0, y1, (i + 1) / n)
        for j in range(-k, k + 1):
            x0 = (j - .5) * dx
            p = clip([(x0, a), (x0 + dx, a), (x0 + dx, b), (x0, b)], outline)
            if len(p) > 2:
                A.uvquad(P, cat, [V(x, y, z(y)) for x, y in p], [((x - x0) / dx, (y - a) / (b - a)) for x, y in p], Z * up, .94 + .12 * ((i * 7 + j * 3) % 3) / 2)


# ------------------------------------------------------------------ cargo
def sack(P, c, s, yaw=0.0, tone=1.0, cat="sack", rope="rope"):
    """A bundle in canvas: a square parcel with uneven creased corners, roped each way (the river barge's)."""
    c = Vector(c)
    sx, sy, sz = (q / 2 for q in s)
    R = A.Matrix.Rotation(yaw, 3, "Z")
    n, q = 8, 6.0

    def at(a, k, h, rough=0.0):
        ca, sa = math.cos(a), math.sin(a)
        m = (abs(ca) ** q + abs(sa) ** q) ** (-1 / q) * k
        w = [rough * rr.uniform(-1, 1) for _ in range(3)] if rough else (0, 0, 0)
        return c + R @ V(ca * m * sx + w[0], sa * m * sy + w[1], h * sz + w[2])
    ring = [[P.bm.verts.new(at(2 * math.pi * (i + .5) / n, k, h, .024 if h > -.9 else 0)) for i in range(n)] for h, k in ((-1.0, .93), (.35, 1.0), (.93, .80))]
    top = P.bm.verts.new(at(0, 0, 1.0))
    was, P.smooth, t0, P.tone = P.smooth, False, P.tone, tone
    for a, b in zip(ring, ring[1:]):
        for i in range(n):
            j = (i + 1) % n
            for f in (([a[i], a[j], b[j]], [a[i], b[j], b[i]]) if rr.random() < .5 else ([a[i], a[j], b[i]], [a[j], b[j], b[i]])):
                P.face(f, CAT[cat], c)
    for i in range(n):
        P.face([ring[-1][i], ring[-1][(i + 1) % n], top], CAT[cat], c)
    P.smooth, P.tone = was, t0
    for along in (0, 1):
        off = rr.uniform(-.18, .18)
        L, W = (sx, sy) if along == 0 else (sy, sx)
        pts = [(-1.03, -.8), (-1.02, .55), (-.78, 1.02), (.78, 1.02), (1.02, .55), (1.03, -.8)]
        tube(P, CAT[rope], [c + R @ (V(u * L, off * W, h * sz) if along == 0 else V(off * W, u * L, h * sz)) for u, h in pts], [.016] * 6, sides=3)


def cask(P, c, r, h, axis=Z, tone=1.0, wood="barrel", hoop="iron", end="crate"):
    c, axis = Vector(c), Vector(axis).normalized()
    f, u = c - axis * h / 2, X if abs(axis.x) < .9 else Y
    t0, P.tone = P.tone, tone
    lathe(P, CAT[wood], f, axis, u, [(0, r * .84, r * .84), (h * .3, r * .98, r * .98), (h * .7, r * .98, r * .98), (h, r * .84, r * .84)], sides=8)
    for t in ((h - .03,) if axis == Z else (.03, h - .03)):
        lathe(P, CAT[end], f + axis * t, axis, u, [(0, r * .84, r * .84), (.001, 0, 0)], sides=8)
    for t, k in ((h * .25, .985), (h * .68, .985)):
        lathe(P, CAT[hoop], f + axis * t, axis, u, [(0, r * k + .010, r * k + .010), (h * .055, r * k + .010, r * k + .010)], sides=8)
    P.tone = t0


def crate(P, c, s, yaw=0.0, tone=1.0, cat="crate", frame="barrel", cross=True):
    """A nailed crate: boards inside a frame, one slanting board across each side."""
    c = Vector(c)
    R = A.Matrix.Rotation(yaw, 3, "Z")
    sx, sy, sz = (q / 2 for q in s)
    t0, P.tone = P.tone, tone
    box(P, CAT[cat], c, (2 * sx - .04, 2 * sy - .04, 2 * sz - .03), R, skip=(0,))
    w = min(.075, .16 * min(s))
    for n, a, hn, ha in ((X, Y, sx, sy), (-X, Y, sx, sy), (Y, X, sy, sx), (-Y, X, sy, sx)):
        f = lambda u, v: c + R @ (n * (hn - .008) + a * u + Z * v)
        for v in (-1, 1):
            beam(P, CAT[frame], f(-ha, v * (sz - w / 2)), f(ha, v * (sz - w / 2)), w, .024, up=R @ n, ends=False)
        for u in (-1, 1):
            beam(P, CAT[frame], f(u * (ha - w / 2), -sz), f(u * (ha - w / 2), sz), w, .024, up=R @ n, ends=False)
        if cross:
            beam(P, CAT[frame], f(-ha + w, -sz + w), f(ha - w, sz - w), w * .9, .016, up=R @ n, ends=False)
    P.tone = t0


def stow(name, items):
    """A stack of cargo: ('b' crate | 'c' cask | 's' sack, centre, ...)."""
    P = Part(name)
    for it in items:
        k, c, *a = it
        t = rr.uniform(.86, 1.10)
        if k == "b":
            crate(P, c, a[0], a[1] if len(a) > 1 else 0, t, cross=(a[2] if len(a) > 2 else True))
        elif k == "c":
            cask(P, c, a[0], a[1], a[2] if len(a) > 2 else Z, t)
        else:
            sack(P, c, a[0], a[1] if len(a) > 1 else 0, t)
    return P


def lantern(P, foot, s=1.0, metal="brass", glass="glow"):
    A.lantern(P, foot, s, glass=glass, metal=metal, sides=8)
