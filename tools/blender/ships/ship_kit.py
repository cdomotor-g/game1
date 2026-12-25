"""What the boats share, over the airships' kit (`../airships/air_kit.py`): sails, planked sides, and an ending that adds the light far copy.

Metres, Blender axes: the bow faces -Y, port (left) is +X, Z = 0 is the WATER. A hull hangs below it, so nothing here darkens a hull for being near the ground.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "airships"))
import air_kit as A  # noqa: E402
from air_kit import Vector, X, Y, Z, bpy, bh, tube, lathe  # noqa: E402,F401

STAGED = os.path.join(HERE, "staged")
V = lambda *p: Vector(p)


def lerp(a, b, t):
    return a + (b - a) * t


def curve(rows, x):
    """A smooth value at x through rows [(x, value)]: eased cubic between them, level at the ends."""
    if x <= rows[0][0]:
        return rows[0][1]
    for i in range(len(rows) - 1):
        (x0, y0), (x1, y1) = rows[i], rows[i + 1]
        if x <= x1:
            sl = lambda j: 0.0 if j <= 0 or j >= len(rows) - 1 else (rows[j + 1][1] - rows[j - 1][1]) / (rows[j + 1][0] - rows[j - 1][0])
            m0 = sl(i) if i else (y1 - y0) / (x1 - x0)
            m1 = sl(i + 1) if i + 1 < len(rows) - 1 else (y1 - y0) / (x1 - x0)
            h = x1 - x0
            t = (x - x0) / h
            return (2 * t ** 3 - 3 * t * t + 1) * y0 + (t ** 3 - 2 * t * t + t) * h * m0 + (3 * t * t - 2 * t ** 3) * y1 + (t ** 3 - t * t) * h * m1
    return rows[-1][1]


def tex_sail(h, w, inset):
    """A cloth of sailcloth, one wide and one long to a tile: a narrow lapped seam up each side with small stitches, and a faint cross seam where a new length begins."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    a = 1 + (np.clip(A._swatch("canvas", h, w, 1.1), .6, 1.3) - 1) * .35
    du, dv = np.minimum(u, 1 - u), np.minimum(v, 1 - v)
    a = a * (1 - .13 * np.clip(1 - du / .085, 0, 1)) * (1 - .07 * np.clip(1 - dv / .02, 0, 1))
    a = np.where((np.abs((v * 16) % 1.0 - .5) < .22) & (np.abs(du - .045) < .012), a * .62, a)      # stitches
    a = np.where((np.abs((u * 8) % 1.0 - .5) < .22) & (np.abs(dv - .010) < .004), a * .70, a)
    a = np.where(du < .012, a * .66, a)
    a = np.where(dv < .0035, a * .74, a)
    a = a * (.975 + .05 * A.bh.fbm(h, w, 3, 14, 3, 77)) * A._blotch(h, w, 3, 78, .02)
    return a[..., None] * np.ones(3)


def tex_spar(k=1.2, seed=9, dark=.10):
    """The grain of a round spar: the same as `tex_grain`, turned to run along a tube."""
    import numpy as np
    f = A.tex_grain(k, seed, dark)
    return lambda h, w, inset: np.rot90(f(w, h, inset)).copy()


def sail(P, c, tack, clew, peak, throat, belly, nu=7, nv=7, hollow=.12, foot=.10, cloth=.62, rope=None, r=.018, patches=(), patch=None, tone=(.95, 1.05)):
    """A sail set by its corners: tack (front, low), clew (back, low), peak (back, high), throat (front, high; None for a three-cornered sail). It is one sheet seen
    from both sides, sewn from upright cloths, full by `belly` (a vector, its deepest place a little ahead of the middle), its back edge cut hollow and its foot
    dropped in a curve. A rope runs round the edge. Returns at(u, v): u from the front edge to the back, v from the foot up."""
    tack, clew, peak = Vector(tack), Vector(clew), Vector(peak)
    three = throat is None
    throat = peak if three else Vector(throat)
    belly = Vector(belly)
    top = 1.0

    def at(u, v):
        f, b = tack.lerp(throat, v), clew.lerp(peak, v)
        p = f.lerp(b, u)
        deep = math.sin(math.pi * min(1, u) ** .8) * math.sin(math.pi * (.10 + (.90 if three else .78) * v))
        p += belly * deep
        back = (f - b)
        p += back.normalized() * hollow * math.sin(math.pi * v) * u ** 4 if back.length > .05 else Vector()
        p += -Z * foot * math.sin(math.pi * u) * (1 - v) ** 3
        return p
    ph = A.rng.random()
    for i in range(nu):
        for j in range(nv):
            v0, v1 = j / nv, (j + 1) / nv * top
            q = [at(i / nu, v0), at((i + 1) / nu, v0), at((i + 1) / nu, v1), at(i / nu, v1)]
            k = (j + i) % 2 * .5
            t = lerp(tone[0], tone[1], (math.sin(i * 12.9 + ph * 40) + 1) / 2) * (1 + .03 * math.sin(j * 2.1 + i))
            P.smooth = True
            if three and j == nv - 1:
                A.uvquad(P, c, q[:3], [(0, k), (1, k), (.5, k + .5)], None, t)
            else:
                A.uvquad(P, c, q, [(0, k), (1, k), (1, k + .5), (0, k + .5)], None, t)
    side = belly.normalized()
    for (u, v, w, h) in patches:                                                    # a patch sewn on, on both faces
        for sd in (1, -1):
            q = [at(u + a * w / 2, v + b * h / 2) + side * .012 * sd for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            A.uvquad(P, patch or c, q, [(0, 0), (1, 0), (1, 1), (0, 1)], side * sd, A.rng.uniform(.9, 1.0))
    if rope is not None:
        nn = max(4, nv // 2 + 1)
        e = [at(i / nu, 0) for i in range(nu + 1)] + [at(1, i / nv) for i in range(1, nv + 1)]
        e += [] if three else [at(1 - i / nu, 1) for i in range(1, nu + 1)]
        e += [at(0, 1 - i / nn) for i in range(1, nn + 1)]
        tube(P, rope, e, [r] * len(e), sides=3)
    return at


def block(P, c, p, s=.09, rope=None):
    """A wooden pulley where a rope turns."""
    lathe(P, c, Vector(p) - Z * s * .8, Z, X, [(0, s * .30, s * .20), (s * .4, s * .62, s * .42), (s * 1.2, s * .62, s * .42), (s * 1.6, s * .30, s * .20)], sides=5, caps=(True, True))


def end(cfg, pieces, empties, far):
    """The airships' `end`, for a boat: no ground, and `far` (a Part on the same atlas) goes in the file as `<id>-far` with extras.far set."""
    out = os.path.join(STAGED, cfg["id"] + ".glb")
    os.makedirs(STAGED, exist_ok=True)
    kw = dict(reach=cfg.get("reach", 1.6), floor=cfg.get("floor", .5), ground=-50.0)
    at = A.occlusion([far], **kw)
    A.COUNT.clear()
    fo, ft = A.finish(far, (0, 0, 0), None, at, cfg)
    A.COUNT.clear()
    fo["far"] = True
    spare = sum(len(f.verts) - 2 for n in cfg.get("instead", ()) for f in pieces[n][0].bm.faces)      # pieces shown in place of another, never beside it
    real, check = A.occlusion, A.check
    A.check = lambda c, p, total, *r: (print("SHOWN AT ONCE %d triangles (%d in the file)" % (total - spare, total)), check(c, p, total - spare, *r))[1]
    A.occlusion = lambda parts, **k: real(parts, **kw)
    try:
        cfg.setdefault("moving_out", ())
        cfg["moving_out"] = tuple(cfg["moving_out"]) + (fo.name,)
        ok = A.end(cfg, pieces, empties, out=out)
    finally:
        A.occlusion, A.check = real, check
    good = ft < cfg.get("far_tris", 1500)
    print("CHECK", "ok  " if good else "FAIL", "far copy under %d triangles %d" % (cfg.get("far_tris", 1500), ft))
    return ok and good
