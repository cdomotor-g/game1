"""What the two submarines share, on ../vehicles-3/boat_kit.py (origin on the waterline, bow to -Y, port +X): a round window with a bolted ring, and shapes laid on a curved skin.
Files go to this folder's staged/."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "vehicles-3"))
from boat_kit import A, CAT, Hull, Part, S, V, Vector, X, Y, Z, beam, box, curve, deck, lathe, lerp, panel, post, quad, sweep, tube  # noqa: E402,F401

S.STAGED = os.path.join(HERE, "staged")
rr = A.rng
TAU = 2 * math.pi

_finish = A.finish


def finish(P, origin, parent, at, cfg):
    """The kit's finish, then one colour a corner on round-shaded skin. The kit darkens each face's corners apart, which stores every corner as many times as faces meet there."""
    import numpy as np
    obj, tris = _finish(P, origin, parent, at, cfg)
    m = obj.data
    col, uv = m.color_attributes[0].data, m.uv_layers[0].data
    c = np.array([list(x.color) for x in col])
    keys = {}
    for f in m.polygons:
        if f.use_smooth:
            for li in f.loop_indices:
                keys.setdefault((m.loops[li].vertex_index, round(uv[li].uv.x, 4), round(uv[li].uv.y, 4)), []).append(li)
    for ls in keys.values():
        if len(ls) > 1:
            c[ls] = c[ls].mean(axis=0)
    for x, v in zip(col, c):
        x.color = v
    return obj, tris


A.finish = finish


def porthole(P, c, n, r, ring, glass, bolt=None, sides=14, bolts=10, deep=.10, dome=.35, up=Z, shut=False):
    """A round window at c looking along n: a wide flange, a raised bezel and a bulging glass. r: to the outside of the flange."""
    c, n = Vector(c), Vector(n).normalized()
    g = r * .60
    lathe(P, ring, c, n, up, [(-deep, r, r), (.022, r, r), (.034, r * .97, r * .97), (.034, r * .79, r * .79), (.075, r * .77, r * .77), (.085, r * .70, r * .70), (.060, g, g)], sides=sides)
    lathe(P, glass, c + n * .045, n, up, [(0, g * 1.02, g * 1.02), (g * dome * .62, g * .74, g * .74), (g * dome * .93, g * .36, g * .36), (g * dome, 0, 0)], sides=sides)
    if bolts:
        u = (Vector(up) - n * n.dot(Vector(up))).normalized()
        v = n.cross(u)
        for k in range(bolts):
            a = TAU * (k + .5) / bolts
            A.rivet(P, bolt or ring, c + (u * math.cos(a) + v * math.sin(a)) * r * .885 + n * .032, n, r * .15, r * .07)


def sphere(P, c, o, r, squash=1.0, sides=8, rows=4, rot=0.0):
    lathe(P, c, Vector(o) - Z * r * squash, Z, X, [((1 - math.cos(math.pi * i / rows)) * r * squash, r * math.sin(math.pi * i / rows) if 0 < i < rows else 0, r * math.sin(math.pi * i / rows) if 0 < i < rows else 0)
                                                    for i in range(rows + 1)], sides=sides, rot=rot)


def sheet(P, c, grid, uv, out, tone=None, smooth=True, close=False):
    """A curved skin whose faces share their corners, so it shades round. grid[i][j]: points. uv(i, j) -> (u0, v0, u1, v1), the part of the tile the face shows, u along i and
    v along j. out: a point or a function of a point, on the inner side. tone(i, j). close: the last column joins the first."""
    one = lambda r: all((Vector(p) - Vector(r[0])).length < 1e-5 for p in r)                 # a row drawn to a point has one corner
    vs = [[P.bm.verts.new(r[0])] * len(r) if one(r) else [P.bm.verts.new(p) for p in r] for r in grid]
    was, P.smooth = P.smooth, smooth
    a0, b0, a1, b1 = A.bh.tile_uv_rect(A.W.TILE[c])
    m = len(grid[0])
    for i in range(len(grid) - 1):
        for j in range(m if close else m - 1):
            k = (j + 1) % m
            q = [vs[i][j], vs[i + 1][j], vs[i + 1][k], vs[i][k]]
            u0, v0, u1, v1 = uv(i, j)
            w = dict(zip(q, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))))
            f = P.face(q, c, out)
            if f is None:
                continue
            for l in f.loops:
                s, t = w[l.vert]
                l[P.uv].uv = (a0 + s * (a1 - a0), b0 + t * (b1 - b0))
            f[P.keep] = 1
            f[P.tl] = P.tone * (tone(i, j) if tone else 1.0)
    P.smooth = was
    return vs


def frame_at(f, a, b, e=.02):
    """Point, unit tangents and outward normal of the surface f(a, b) (outward from its middle line)."""
    p = f(a, b)
    ta, tb = (f(a + e, b) - f(a - e, b)).normalized(), (f(a, b + e) - f(a, b - e)).normalized()
    n = ta.cross(tb).normalized()
    if n.dot(V(p.x, 0, max(0, p.z - .3) + .05)) < 0:
        n = -n
    return p, ta, tb, n


def outline(P, c, pts, d, bevel=.35, edge=None):
    """A flat fin: pts round its edge in one plane, thickness d (a vector) in the middle, drawn down to a thin edge."""
    pts, d = [Vector(p) for p in pts], Vector(d)
    m = sum(pts, Vector()) / len(pts)
    inn = [p.lerp(m, bevel) for p in pts]
    for s in (1, -1):
        up = [q + d * s / 2 for q in inn]
        A.poly(P, c, up, d * s)
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            quad(P, edge or c, [pts[i] + d * s * .14, pts[j] + d * s * .14, up[j], up[i]], d * s)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        quad(P, edge or c, [pts[i] + d * .14, pts[j] + d * .14, pts[j] - d * .14, pts[i] - d * .14], (pts[i] + pts[j]) / 2 - m)


def cord(P, c, pts, up, r=.013):
    """A cord lying on something: two faces a length, like a roof, for the hundreds that lace a hide down. up: away from what it lies on (one vector, or one a point)."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    up = up if isinstance(up, list) else [Vector(up)] * n
    rows = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = (up[i] - d * up[i].dot(d)).normalized()
        s = d.cross(u) * r
        rows.append([p + s, p + u * r * 1.7, p - s])
    cut = [(i / max(1, n - 1)) if n > 3 else i / 2 for i in range(n)]
    mid = sum(pts, Vector()) / n if n < 4 else None
    lift = sum(up, Vector()) / n * .3
    sheet(P, c, rows, lambda i, j: (cut[i], .1 + .4 * j, cut[i + 1], .5 + .4 * j), (lambda q: min(pts, key=lambda p: (p - q).length) - lift) if mid is None else mid - lift, smooth=True)


def band(P, c, at, axis, r, w=.034, h=.016, sides=10, u=None):
    """A flat lashing round something."""
    axis = Vector(axis).normalized()
    lathe(P, c, Vector(at) - axis * w / 2, axis, u or (Y if abs(axis.y) < .8 else X), [(0, r + h, r + h), (w, r + h, r + h)], sides=sides, caps=(False, False))
