"""The ruined castle (docs/art/sheets/ruined-castle.md, docs/js/ruin.js): a small keep that fell long ago, on a hill. Four rooms (the fallen hall, the
old kitchen, the high chamber, the cellar) and one chest behind a loose wall, in the middle castle's own stone, slate and wood.

    blender --background --python tools/blender/build_ruin.py -- [--out FOLDER] [--sketch PATH]

It writes the game's two files, ruin.glb (what is seen from the road: the outer wall, the keep, its roof and the open hall) and ruin-rooms.glb (the
kitchen, the chamber above it and everything under the ground, which share the first one's picture), each with the light that reaches every corner baked
in (ruin_light.py). `--sketch` writes the whole of it in one file instead, with a hill of its own and every stone and leaf: what the pictures were
taken from (preview_ruin.py). In the game the hill is the world's own ground.

The frame is the castle's (castle_kit.py): metres, x east, y up, z towards the gate. The floors are y = 0, 4.4 and -3.4.
Nodes: model; rooms, under, shut (the loose stones in front of the chest), opened (the same stones taken down), chest, its lid and its treasure.
"""
import math
import os
import random
import sys

import bmesh  # noqa: F401
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C                     # noqa: E402
import build_house as bh               # noqa: E402
import round_kit as K                  # noqa: E402
import castle_kit as Q                 # noqa: E402
import castle_stone as W               # noqa: E402
import labyrinth_kit as LK             # noqa: E402
import build_castle as BC              # noqa: E402
import build_castle_interior as BI     # noqa: E402
import build_observatory_interior as oi  # noqa: E402

bh.rng.seed(1399)
rng = bh.rng
P, D, box, quad, wall = Q.P, Q.D, Q.box, Q.quad, Q.wall
REF, FLOOR2, LOW = 3.0, 4.4, -3.4
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "world", "models", "ruin"))
SKETCH = False                                    # every stone and leaf, and its own hill
X0, X1, Z0, Z1 = -8.4, 8.4, -5.6, 5.6             # the keep's outside
HX0, HX1, KX0, KX1, IZ0, IZ1 = -7.2, 1.0, 1.8, 7.2, -4.4, 4.4     # the hall, the kitchen
NICHE = (0.5, 1.9)                                # where along the cellar's end wall the chest is

TILES = {
    **{k: v for k, v in BC.TILES.items() if k not in ("red", "ridge", "thatch", "barrel", "flag", "rock")},
    "red": (320, 192, 352, 256), "ridge": (352, 192, 384, 256), "straw": (384, 192, 448, 256), "barrel": (128, 152, 160, 192), "rock": (208, 152, 256, 192), "steel": (160, 152, 208, 192),
    "paving": (256, 128, 320, 192), "beam": (320, 128, 384, 192), "linen": (384, 128, 448, 192), "gold": (448, 128, 512, 192),
    "banner": (0, 0, 80, 128), "map": (80, 0, 144, 64), "clay": (80, 64, 144, 128), "raven": (144, 0, 240, 96),
}
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark
    (0.16, 0.12, 0.10),      # 1 rusty iron
    (0.13, 0.19, 0.065),     # 2 ivy, dark
    (0.20, 0.29, 0.09),      # 3 ivy
    (0.30, 0.38, 0.14),      # 4 ivy, young
    (0.22, 0.20, 0.18),      # 5 cold ash
    (0.42, 0.36, 0.22),      # 6 dry grass
    (0.50, 0.43, 0.24),      # 7 grass heads
]


# ------------------------------------------------------------------ things that have fallen down
def hash1(*k):
    v = math.sin(sum((i + 1) * 12.9898 * float(a) for i, a in enumerate(k)) + 4.1) * 43758.5453
    return v - math.floor(v)


TOPS = {}                                         # how high each bit of broken wall still stands, for the dark runs under it


def ragged(B, a, b, want, thick, y0, top, holes=(), seed=0, du=.52, dv=.38, inner=.55):
    """A wall that has partly come down: its outer face runs from plan point a to b and looks `want`; `thick` goes the other way, in two skins that have
    fallen to different heights. `top(u)`: how high it still stands u metres from a. `holes`: [(from, to, bottom, top, dressed)], dressed ones have their
    sides done by somebody else. Every broken edge steps by whole stones."""
    a, b = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1]))
    L = (b - a).length
    along, out = (b - a) / L, Vector((want[0], 0, want[1])).normalized()
    us = [0.0]
    while us[-1] < L - .8 * du:
        us.append(us[-1] + du * (.72 + .56 * hash1(seed, len(us))))
    us[-1] = L
    edge = {h[0] for h in holes} | {h[1] for h in holes}
    us = sorted({u for u in us if all(abs(u - e) > .16 for e in edge) or u in (0.0, L)} | edge)
    hi = max(top(u) for u in us) + .6
    vs = [y0]
    while vs[-1] < hi:
        vs.append(vs[-1] + dv * (.82 + .4 * hash1(seed + 7, len(vs))))
    edge = {h[2] for h in holes if h[2] > y0} | {h[3] for h in holes}
    vs = sorted({v for v in vs if all(abs(v - e) > .10 for e in edge)} | edge)
    nu, nv = len(us) - 1, len(vs) - 1

    def cell(i, j, w):
        if not (0 <= i < nu and 0 <= j < nv and w in (0, 1)):
            return 0
        u, v = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
        for h in holes:
            if h[0] < u < h[1] and h[2] < v < h[3]:
                return -1 if h[4] else 0
        t = top(u) + (hash1(seed, i, 3) - .5) * .5
        if w == 1 and t < hi - .7:
            t -= inner * hash1(seed, i // 2, 9) * 1.6
        return 1 if v < t else 0
    g = {(i, j, w): cell(i, j, w) for i in range(-1, nu + 1) for j in range(-1, nv + 1) for w in range(-1, 3)}
    at = lambda u, y, d: tuple(a + along * u - out * d + Vector((0, y, 0)))                                  # noqa: E731   d: metres into the wall
    face = lambda u0, u1, v0, v1, d, s: K.flat_wall(B, "stone", P(*at(u0, 0, d)), P(*at(u1, 0, d)), v0, v1, D(*(out * s)), ref=REF, step=2, off=u0 + 30)        # noqa: E731
    for i in range(nu):
        for d, s, here, there in ((0, 1, 0, -1), (thick, -1, 1, 2), (thick / 2, 1, 1, 0), (thick / 2, -1, 0, 1)):
            run = None
            for j in range(nv + 1):
                on = g[(i, j, here)] == 1 and g[(i, j, there)] == 0 and j < nv
                if on and run is None:
                    run = vs[j]
                if not on and run is not None:
                    face(us[i], us[i + 1], run, vs[j], d, s)
                    run = None
    for (i, j, w), c in g.items():
        if c != 1:
            continue
        d0, d1 = (0, thick / 2) if w == 0 else (thick / 2, thick)
        for di, dj, n in ((0, 1, (0, 1, 0)), (0, -1, (0, -1, 0)), (1, 0, tuple(along)), (-1, 0, tuple(-along))):
            if g[(i + di, j + dj, w)] != 0 or (dj == -1 and j == 0):
                continue
            if dj:
                y = vs[j + 1] if dj > 0 else vs[j]
                q = [at(us[i], y, d0), at(us[i + 1], y, d0), at(us[i + 1], y, d1), at(us[i], y, d1)]
            else:
                u = us[i + 1] if di > 0 else us[i]
                u += .02 * ((i == 0 and di < 0) - (i == nu - 1 and di > 0))       # a corner: the next wall's face is here
                q = [at(u, vs[j], d0), at(u, vs[j + 1], d0), at(u, vs[j + 1], d1), at(u, vs[j], d1)]
            quad(B, "dress", q, n, ref=REF)
    # a few stones sitting loose on the broken top, and grass
    for i in range(nu):
        for w in (0, 1):
            js = [j for j in range(nv) if g[(i, j, w)] == 1 and g[(i, j + 1, w)] == 0]
            if not js:
                continue
            y, u, r = vs[js[-1] + 1], (us[i] + us[i + 1]) / 2, hash1(seed, i, w, 21)
            for e in (us[i], u, us[i + 1]):
                q = at(e, 0, thick * w)
                key = (round(q[0] * 2), round(q[2] * 2))
                TOPS[key] = max(y, TOPS.get(key, -9))
            p = at(u, y, thick * (.25 + .5 * w))
            if r < .22:
                s = .24 + .16 * hash1(i, seed)
                B.box("dress", P(p[0], p[1] + s * .34, p[2]), (s * 1.5, s * 1.1, s * .75), rotm=Matrix.Rotation(6.3 * r * 5, 3, "Z") @ Matrix.Rotation(.2 * (r * 4 - .5), 3, "X"), bevel=.03, edges="all", ref=2.2)
            elif r < .60:
                tuft(B, *p, s=.34 + .5 * hash1(i, seed, 5))


def rubble(B, x, z, r, n, y=0.0, big=.42, up=.5):
    """Fallen stones in a heap. In the game each is a rough block of six faces, and there are fewer of them."""
    if SKETCH:
        return LK.rubble(B, rng, x, z, r, n, y=y, big=big, up=up)
    for i in range(round(n * .62)):
        h = lambda k: hash1(i, k, x, z)                                                                       # noqa: E731
        t, q = h(1) * 2 * math.pi, r * math.sqrt(h(2))
        s = big * (.50 + .66 * h(3)) * (1.15 - .5 * q / r)
        M = Matrix.Translation(P(x + q * math.cos(t), y + up * max(0.0, 1 - q / r) * h(4) + s * .27, z + q * math.sin(t))) @ Matrix.Rotation(h(5) * 6.3, 4, "Z") @ Matrix.Rotation((h(6) - .5) * .9, 4, "X") @ Matrix.Rotation((h(7) - .5) * .9, 4, "Y")
        half = (s * .66, s * .50, s * .36)
        c = {k: M @ Vector(tuple(k[a] * half[a] * (.74 + .34 * h(20 + a + 3 * (k[0] + 1) + 5 * (k[1] + 1) + 7 * (k[2] + 1))) for a in range(3))) for k in [(a, b, d) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]}
        for a in range(3):
            for e in (-1, 1):
                b, d = (a + 1) % 3, (a + 2) % 3
                ks = []
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    k = [0, 0, 0]
                    k[a], k[b], k[d] = e, u, v
                    ks.append(c[tuple(k)])
                n3 = (ks[1] - ks[0]).cross(ks[3] - ks[0])
                mid = sum(ks, Vector()) / 4 - M.translation
                B.assign([B.quad([B.bm.verts.new(p) for p in ks], tuple(n3 if n3.dot(mid) > 0 else -n3))], "dress", ref=2.2)


def tuft(B, x, y, z, s=.5, n=None):
    """Grass that has seeded where it could."""
    n = n or (9 if SKETCH else 6)
    for i in range(n):
        t, r = 2.4 * i + hash1(x, z) * 6, .16 * s * math.sqrt(i)
        px, pz, h = x + r * math.cos(t), z + r * math.sin(t), s * (.55 + .5 * hash1(x, z, i))
        lean = .45 * h * hash1(z, i, x)
        q = [(px - .025 * math.sin(t), y - .02, pz + .025 * math.cos(t)), (px + .025 * math.sin(t), y - .02, pz - .025 * math.cos(t)), (px + lean * math.cos(t), y + h, pz + lean * math.sin(t))]
        for s_ in (-1, 1):
            quad(B, ("sw3", "sw4", "sw6", "sw7")[int(hash1(i, x) * 4)], [tuple(v) for v in q], (s_ * math.cos(t), .1, s_ * math.sin(t)))


def ivy(B, a, b, want, y0, h, n=500, seed=1):
    """Ivy on a wall's face from plan point a to b: thick at the foot, thinning up its stems. `h(t)`: how high it has climbed at t (0 to 1) along."""
    w = Vector((want[0], 0, want[1])).normalized()
    a3, b3 = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1]))
    al, more = (b3 - a3).normalized(), 1.0 if SKETCH else 1.30
    for i in range(n if SKETCH else round(n * .62)):
        t = hash1(i, seed, 1)
        y = y0 + h(t) * (hash1(i, seed, 2) ** 1.35)
        clump = math.sin(t * 23 + seed + y * .9) + math.sin(t * 9 + y * 2.1 + seed * 2)
        if clump < -.55:
            continue
        s = (.17 + .13 * hash1(i, seed, 3)) * more
        c = a3.lerp(b3, t) + w * (.03 + .10 * hash1(i, seed, 4)) + Vector((0, y, 0))
        up = (Vector((0, 1, 0)) + al * (hash1(i, seed, 5) - .5) * 1.4 + w * (.15 + .5 * hash1(i, seed, 6))).normalized()
        side = up.cross(w + al * (hash1(i, seed, 7) - .5)).normalized()
        q = [c - up * s * .62, c + side * s * .55, c + up * s * .25 + side * s * .2, c + up * s * .62, c + up * s * .25 - side * s * .2, c - side * s * .55]
        quad(B, ("sw2", "sw2", "sw3", "sw3", "sw4")[int(hash1(i, seed, 8) * 5)], [tuple(v) for v in q], tuple(w + Vector((0, .3, 0))))


def log(B, a, b, s=.26, tile="beam"):
    B.beam(P(*a), P(*b), s, s * 1.1, tile=tile, bevel=.02)


def land(x, z):
    r = math.hypot(x, z * .92)
    return 0.0 if not SKETCH else -.75 * bh._sm(13.5, 27, r)


# ------------------------------------------------------------------ the hill, and what is left of the outer wall
def hill(B):
    lines = lambda keep: sorted({*[-32 + 2 * i for i in range(33)], *keep})                                    # noqa: E731
    xs, zs = lines((-8.3, 8.3)), lines((-5.6, 5.6))
    h = lambda x, z: land(x, z) + (.10 * math.sin(x * .9 + z * .4) * math.sin(z * .7) - .02 if max(abs(x) - 8.4, abs(z) - 5.6) > 1 and abs(x + 1) > 3 else 0)        # noqa: E731
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            if x0 >= -8.3 and x1 <= 8.3 and z0 >= -5.6 and z1 <= 5.6:
                continue
            quad(B, "ground", [(x0, h(x0, z0), z0), (x1, h(x1, z0), z0), (x1, h(x1, z1), z1), (x0, h(x0, z1), z1)], (0, 1, 0), ref=5.4)
    wob = lambda z: -2 + .12 * (z - 5.6) + .5 * math.sin(z * .45)                                              # noqa: E731   the path nobody has walked for years
    zz = [5.6 + 1.3 * i for i in range(20)]
    for a, b in zip(zz, zz[1:]):
        quad(B, "earth", [(wob(a) - .8, land(wob(a), a) + .05, a), (wob(a) + .8, land(wob(a), a) + .05, a), (wob(b) + .8, land(wob(b), b) + .05, b), (wob(b) - .8, land(wob(b), b) + .05, b)], (0, 1, 0), ref=3.4)


def soffit(B, w, spring, thick, kind="round"):
    """The underside of an arch in real stones, laid across it in rows. Set in the same frame as the opening."""
    pts = Q.arch_head(B, "stone", w, spring, kind)
    pts = pts[::2] + ([pts[-1]] if len(pts) % 2 == 0 else [])
    m = max(1, round(thick / .5))
    for i, ((xa, ya), (xb, yb)) in enumerate(zip(pts, pts[1:])):
        L, a = math.hypot(xb - xa, yb - ya), math.atan2(yb - ya, xb - xa)
        cut = [0] + [thick * (j + (.25 if i % 2 else -.1)) / m for j in range(1, m)] + [thick]
        for y0, y1 in zip(cut, cut[1:]):
            B.box("stone", ((xa + xb) / 2, (y0 + y1) / 2, (ya + yb) / 2), (L + .01, y1 - y0 - .012, .07 + .03 * hash1(i, y0)), rotm=Matrix.Rotation(-a, 3, "Y"), bevel=.015 if SKETCH else 0, ref=2.2)


def outer(B):
    saw = lambda *ps: (lambda u: next((y0 + (y1 - y0) * (u - u0) / (u1 - u0) for (u0, y0), (u1, y1) in zip(ps, ps[1:]) if u0 <= u <= u1), ps[-1][1]))        # noqa: E731
    f = -.9
    # the gate arch, still up with nothing either side of it
    g = (-.6, 17.0)
    hole = (2.7, 5.9, f, 4.75, True)
    ragged(B, (g[0] - 4.3, 17.7), (g[0] + 4.3, 17.7), (0, 1), 1.5, f, saw((0, 1.2), (1.2, 2.6), (2.0, 5.2), (3.4, 6.6), (5.2, 6.2), (6.6, 5.0), (7.2, 2.4), (8.6, .9)), holes=[hole], seed=3)
    for z, look, d in ((17.7, "s", 1.5), (16.2, "n", .03)):
        with K.placed(B, Q.at(g[0], 0, z, look)):
            Q.opening(B, 3.2, f, 2.9, 4.75, d, kind="round", rim=.34, floor=False)
            if d > 1:
                soffit(B, 3.2, 2.9, d)
    rubble(B, g[0] + 5.4, 18.0, 1.7, 22, y=-.3, big=.62)
    rubble(B, g[0] - 5.0, 16.4, 1.5, 14, y=-.25, big=.55)
    ivy(B, (g[0] - 4.2, 17.72), (g[0] - 1.9, 17.72), (0, 1), -.4, lambda t: 1.5 + 4.2 * t, n=420, seed=2)
    # the west side, the north-west corner and a stump to the east
    ragged(B, (-17, 7), (-17, -14), (-1, 0), 1.4, f, saw((0, .1), (2.5, 1.0), (5, 2.6), (8, 1.3), (11, 3.4), (15, 2.4), (18, 4.6), (21, 4.9)), seed=5)
    ragged(B, (-17, -14), (-5, -14), (0, -1), 1.4, f, saw((0, 4.9), (2, 4.4), (4, 2.2), (7, 2.8), (10, .8), (12, .1)), seed=6)
    ragged(B, (17, -6), (17, 6), (1, 0), 1.4, f, saw((0, .2), (3, 1.7), (6, .9), (9, 2.2), (12, 1.2)), seed=8)
    ragged(B, (-15.5, 17.7), (-9, 17.7), (0, 1), 1.4, f, saw((0, .4), (2, 1.5), (4, .8), (6.5, .1)), seed=9)
    # a round corner tower, down to its first few rows
    n, r, c = 14, 3.1, (16.2, 15.6)
    for i in range(n):
        t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        m = (t0 + t1) / 2
        ragged(B, (c[0] + r * math.cos(t0), c[1] + r * math.sin(t0)), (c[0] + r * math.cos(t1), c[1] + r * math.sin(t1)), (math.cos(m), math.sin(m)), .9, f,
               lambda u, m=m: 1.5 + 1.5 * math.cos(m - .4) + .5 * math.sin(3 * m), seed=20 + i)
    rubble(B, 12.4, 14.0, 1.7, 20, y=-.2, big=.6)
    rubble(B, -14.9, 2.4, 1.6, 16, y=-.2, big=.55)
    ivy(B, (-17.02, -3), (-17.02, -13.5), (-1, 0), -.4, lambda t: 1.8 + 2.6 * t, n=500, seed=4)
    for x, z, s in ((-12, 9, .7), (8.6, 10.2, .8), (11, 3, .55), (-11.4, -8, .6), (3.5, 21, .55), (-4.6, 10.4, .45)):
        t = rng.random() * 3
        B.box("dress", P(x, land(x, z) + s * .2, z), (s * 1.5, s, s * .8), rotm=Matrix.Rotation(t, 3, "Z") @ Matrix.Rotation(.25, 3, "X"), bevel=.05, edges="all", ref=2.2)


# ------------------------------------------------------------------ the keep
def line(*ps):
    return lambda u: next((y0 + (y1 - y0) * (u - u0) / (u1 - u0) for (u0, y0), (u1, y1) in zip(ps, ps[1:]) if u0 <= u <= u1), ps[-1][1])


EAVE, RIDGE, MID = 8.3, 11.6, 4.5
gable = lambda x: RIDGE + .35 - abs(x - MID) * (RIDGE - EAVE) / 3.9                                           # noqa: E731


def dressed(B, x, z, look, w, sill, spring, top, thick, kind="pointed", rim=.24, rim_in=.22):
    """An opening right through a broken wall: dressed on both faces."""
    s = {"n": (0, 1), "s": (0, -1), "e": (-1, 0), "w": (1, 0)}[look]
    with K.placed(B, Q.at(x, 0, z, look)):
        Q.opening(B, w, sill, spring, top, thick, kind=kind, rim=rim)
        soffit(B, w, spring, thick, kind)
    with K.placed(B, Q.at(x + s[0] * thick, 0, z + s[1] * thick, {"n": "s", "s": "n", "e": "w", "w": "e"}[look])):
        Q.opening(B, w, sill, spring, top, .02, kind=kind, rim=rim_in, floor=False)


def keep(B):
    T = 1.2
    # north (behind): falls from the kitchen's gable down to the hall's corner. Two tall windows, the second with its head gone
    wn = [(-1.6, 1.3, 4.9, 6.6, 7.75), (-5.0, 1.3, 4.9, 6.6, 7.75)]
    top = lambda u: (gable(X1 - u) if u < 7.4 else line((7.4, 8.8), (9.0, 9.0), (11.6, 8.3), (12.4, 6.3), (14.2, 5.6), (15.2, 6.4), (16.8, 5.8))(u))        # noqa: E731
    hn = [(X1 + 1.6 - .65, X1 + 1.6 + .65, 4.9, 7.75, True), (X1 + 5.0 - .65, X1 + 5.0 + .65, 4.9, 9.0, False), (X1 - 5.9 - .3, X1 - 5.9 + .3, 9.1, 10.2, False)]
    ragged(B, (X1, Z0), (X0, Z0), (0, -1), T, -.9, top, holes=hn, seed=31)
    dressed(B, -1.6, Z0, "n", 1.3, 4.9, 6.6, 7.75, T)
    # west: broken right down where the corner went
    ragged(B, (X0, Z0), (X0, Z1), (-1, 0), T, -.9, line((0, 5.8), (1.4, 5.0), (3.2, 5.5), (4.6, 3.6), (6.2, 2.9), (7.4, 1.0), (9, .35), (11.2, .25)), holes=[(3.9, 4.5, 1.5, 3.2, False)], seed=32)
    # south (front): the fallen corner, the door, the kitchen's gable with a bite out of it
    hs = [(-2.0 - X0 - .9, -2.0 - X0 + .9, -.9, 3.25, True), (4.5 - X0 - .5, 4.5 - X0 + .5, 1.3, 2.9, True), (4.5 - X0 - .8, 4.5 - X0 + .8, 5.3, 8.3, True)]
    top = lambda u: (line((0, .3), (2.2, .5), (3.4, 1.7), (4.4, 3.2), (5.2, 4.3), (7.4, 4.9), (8.6, 6.4), (9.6, 8.3), (10.2, 8.8))(u) if u < 10.2 else min(gable(X0 + u), line((10.2, 9.0), (12.4, 10.9), (13.6, 11.6), (14.4, 9.6), (15.4, 8.9), (16.8, 8.5))(u)))        # noqa: E731
    ragged(B, (X0, Z1), (X1, Z1), (0, 1), T, -.9, top, holes=hs, seed=33)
    dressed(B, -2.0, Z1, "s", 1.8, 0, 2.15, 3.25, T, kind="round", rim=.32)
    dressed(B, 4.5, Z1, "s", 1.0, 1.3, 2.05, 2.9, T, rim=.2)
    dressed(B, 4.5, Z1, "s", 1.6, 5.3, 6.9, 8.3, T, rim=.26)
    with K.placed(B, Q.at(4.5, 0, Z1, "s")):                                  # its two lights
        B.box("stone", (0, .5, 6.3), (.16, .22, 2.1), ref=2.0, orient="long_v")
    # east
    he = [(2.2, 2.8, 1.3, 2.9, False), (7.0, 8.2, 5.2, 7.5, True)]
    ragged(B, (X1, Z1), (X1, Z0), (1, 0), T, -.9, line((0, 8.5), (1.5, 7.5), (3, 8.3), (11.2, 8.3)), holes=he, seed=34)
    dressed(B, X1, Z1 - 7.6, "e", 1.2, 5.2, 6.4, 7.5, T)
    # the wall between the hall and the kitchen, with a doorway, and another above it that opens on nothing now
    hc = [(5.22, 6.78, FLOOR2 + .02, 5.92, True), (2.2 + 4.4 - .65, 2.2 + 4.4 + .65, -.3, 2.6, True), (-1.2 + 4.4 - .55, -1.2 + 4.4 + .55, FLOOR2, 6.9, True)]
    ragged(B, (HX1, IZ0), (HX1, IZ1), (-1, 0), .8, -.3, line((0, 8.6), (4, 8.5), (5.6, 7.9), (7.2, 7.4), (8.8, 7.7)), holes=hc, seed=35, inner=.2)
    dressed(B, HX1, 2.2, "w", 1.3, 0, 1.75, 2.6, .8, kind="round")
    dressed(B, HX1, -1.2, "w", 1.1, FLOOR2, 6.1, 6.9, .8, kind="round")
    # a plinth, where the foot has not been buried
    for x0, x1, z0, z1 in ((-3.9 + 1.0 + 1.9, X1 + .25, Z1 - .05, Z1 + .25), (X1 - .05, X1 + .25, Z0, Z1), (X0 - .25, X1 + .25, Z0 - .25, Z0 + .05), (X0 - .25, X0 + .05, Z0, .8)):
        Q.course(B, "stone", x0, x1, -.9, .42, z0, z1, bevel=.09, ref=REF)
    # the kitchen's chimney, standing clear of the back gable
    Q.course(B, "stone", 4.0, 5.6, 0, 11.6, Z0 - .9, Z0 + .02, each=2.9, bevel=.05, ref=REF)
    box(B, "stone", 3.88, 5.72, 11.5, 11.85, Z0 - 1.02, Z0 + .12, bevel=.05, ref=REF)
    K.round_wall(B, "clay", (4.45, -(Z0 - .45)), [(.28, 11.85), (.24, 12.4), (.29, 12.44), (.29, 12.6), (.2, 12.6), (.18, 12.2)], n=12, smooth=False)
    K.disc(B, "sw0", (4.45, -(Z0 - .45)), .2, 12.35, n=10)
    # the stair turret on the back corner, open at the top
    c, n = (X1 - .2, -(Z0 + .2)), 24
    K.round_wall(B, "stone", c, [(2.45, -.9), (2.45, .2), (2.2, .6)], n=n, ref=REF, smooth=False)
    K.round_wall(B, "stone", c, [(2.2, .6), (2.2, 10.6)], n=n, ref=REF, dv=2.0)
    K.round_wall(B, "stone", c, [(2.2, 10.6), (2.34, 10.68), (2.34, 10.9), (2.2, 10.98)], n=n, ref=REF, smooth=False)
    m = 12
    for i in range(m):
        t0, t1 = 2 * math.pi * i / m, 2 * math.pi * (i + 1) / m
        a = (t0 + t1) / 2
        ragged(B, (c[0] + 2.24 * math.cos(t0), -c[1] - 2.24 * math.sin(t0)), (c[0] + 2.24 * math.cos(t1), -c[1] - 2.24 * math.sin(t1)), (math.cos(a), -math.sin(a)), .6, 10.9,
               lambda u, a=a: 12.3 + 1.5 * math.cos(a - .9) + .5 * math.sin(2.6 * a), seed=50 + i, inner=.3)
    K.disc(B, "dress", c, 1.7, 11.0, n=n)
    for y, deg in ((3.4, 20), (7.0, 20), (5.2, 75)):
        with K.placed(B, K.facing(Vector((c[0] + 2.17 * math.cos(math.radians(deg)), c[1] + 2.17 * math.sin(math.radians(deg)), y)), deg)):
            B.box("sw0", (0, 0, .6), (.2, .1, 1.2))
            for s in (-1, 1):
                B.box("stone", (s * .23, .02, .6), (.26, .16, 1.45), ref=2.4)
            for h in (-.08, 1.28):
                B.box("stone", (0, .02, h), (.72, .16, .18), ref=2.4)
    for a, tip in ((.5, 1.4), (1.5, 2.2), (2.6, 1.2)):                        # what is left of its cone
        B.beam(Vector((c[0] + 1.9 * math.cos(a), c[1] + 1.9 * math.sin(a), 12.6)), Vector((c[0] + .5 * math.cos(a), c[1] + .5 * math.sin(a), 13.6 + tip)), .13, .15, tile="beam", bevel=0)


def roof(B):
    """The back half still has its slates; the front half is bare rafters."""
    pitch = (RIDGE - EAVE) / 3.9
    with K.placed(B, Matrix.Translation(P(MID, 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")):
        # in this frame x runs along plan z, and y across
        over, hw = .32, 3.9
        ze = EAVE - over * pitch
        for s, ends in ((-1, ((Z0 + 1.1, -.6, 1.0), (-.6, .7, .62), (.7, 1.5, .33))), (1, ((Z0 + 1.1, -2.2, 1.0), (-2.2, -1.1, .74), (-1.1, .3, .45)))):
            for a, b, part in ends:                                           # the slates go lower and lower towards the hole
                full = hw + over
                w = full * part
                C.slab_slope(B, "slate", s, a, b, full, ze, pitch, .13, ref=3.4, row=1 / 16, du=1.7, dv=1.7) if part == 1.0 else partial(B, s, a, b, full, ze, pitch, w)
        top = EAVE + hw * pitch + .13
        for i in range(5):
            xa = Z0 + 1.15 + i * 1.05
            C.frustum(B, "ridge", (xa, 0, top - .03), (xa + 1.02, 0, top - .03), .18, .205, n=6, caps=(False, False), ref=.9, smooth=True)
        for i in range(10):                                                   # rafters, one of them slipped and one broken off
            x = Z0 + 1.6 + i * .92
            for s in (-1, 1):
                if (i, s) in ((7, 1), (9, -1)):
                    continue
                k = .5 if (i, s) == (8, 1) else 1.0
                lo, hi = Vector((x, s * (hw + .1), EAVE - .12)), Vector((x, 0, RIDGE - .05))
                B.beam(lo, lo.lerp(hi, k), .13, .17, tile="beam", bevel=0)
        for s in (-1, 1):                                                     # battens, some still across the gap
            for j, t in enumerate((.2, .42, .64, .86)):
                e = 3.3 - (1.6 * hash1(j, s, 4))
                B.beam(Vector((-.5, s * hw * (1 - t), EAVE + (RIDGE - EAVE) * t + .06)), Vector((e, s * hw * (1 - t), EAVE + (RIDGE - EAVE) * t + .04)), .05, .04, tile="wood", bevel=0)
        for y in (-hw + .1, hw - .1):
            B.beam(Vector((Z0 + 1.2, y, EAVE - .18)), Vector((4.3, y, EAVE - .18)), .22, .18, tile="beam", bevel=0)
        for x in (-2.6, 1.0):
            B.beam(Vector((x, -hw + .2, EAVE - .12)), Vector((x, hw - .2, EAVE - .12)), .22, .24, tile="beam", bevel=0)


def partial(B, s, a, b, hw, ze, pitch, w):
    """The upper part of a slate slope, w metres down from the ridge, its foot uneven."""
    n = max(2, round((b - a) / .42))
    for i in range(n):
        xa, xb = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        t = 1 - (w / hw) * (.78 + .4 * hash1(i, s, a))
        t = min(.92, max(0, t))
        C.slab_slope(B, "slate", s, xa, xb, hw * (1 - t), ze + hw * pitch * t, pitch, .13, ref=3.4, row=1 / 16, du=1.7, dv=1.7)


def hall(B, U, marks):
    # paving, broken by grass, round the open stair down
    st = (-5.0, .6, IZ0, -3.1)                                                # the stairwell: x from, x to, z from, z to
    hole = (-3.5, -1.7, .2, 1.7)                                              # where the floor has gone through to the cellar
    xs, zs = sorted({HX0, st[0], hole[0], hole[1], st[1], HX1}), sorted({IZ0, st[3], hole[2], hole[3], IZ1})
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
            if (st[0] < mx < st[1] and mz < st[3]) or (hole[0] < mx < hole[1] and hole[2] < mz < hole[3]):
                continue
            BI.slab(B, "paving", x0, x1, z0, z1, 0)
    for x, z, a, b in ((-5.6, 2.9, 1.7, 1.3), (-6.3, -.8, .9, 1.5), (-.4, 3.7, 1.1, .6), (-3.6, -2.0, 1.0, .5), (.2, -.8, .6, .8)):
        C.ground_patch(B, "ground", P(x, 0, z), a, b, z=.03, ref=3.0)
    for i in range(26):
        x, z = -6.9 + 7.6 * hash1(i, 3), -2.7 + 6.9 * hash1(i, 8)
        if not (hole[0] - .1 < x < hole[1] + .1 and hole[2] - .1 < z < hole[3] + .1):
            tuft(B, x, .02, z, s=.3 + .4 * hash1(i, 5))
    # the edge of the hole, and a beam across it
    for i in range(9):
        t = i / 9 * 2 * math.pi
        x, z = (hole[0] + hole[1]) / 2 + 1.15 * math.cos(t), (hole[2] + hole[3]) / 2 + .98 * math.sin(t)
        B.box("dress", P(x, .03, z), (.62, .48, .17), rotm=Matrix.Rotation(-t + hash1(i) - .5, 3, "Z") @ Matrix.Rotation(.25 * (hash1(i, 2) - .5), 3, "X"), bevel=.03, edges="all", ref=2.2)
    for q, look in (((hole[0], hole[2], hole[1], hole[2]), (0, 0, 1)), ((hole[0], hole[3], hole[1], hole[3]), (0, 0, -1)), ((hole[0], hole[2], hole[0], hole[3]), (1, 0, 0)), ((hole[1], hole[2], hole[1], hole[3]), (-1, 0, 0))):
        quad(B, "dress", [(q[0], -.75, q[1]), (q[2], -.75, q[3]), (q[2], .0, q[3]), (q[0], .0, q[1])], look, ref=REF)
    # the corner that fell: a grassy heap with its stones showing, spilling out on to the hill
    C.sphere(B, "ground", P(-6.9, -.1, 4.3), (3.0, 2.5, 1.25), seg=18, rings=10, ref=3.0)
    C.sphere(B, "ground", P(-9.4, -.3, 5.2), (2.5, 2.3, .85), seg=18, rings=10, ref=3.0)
    for x, z, r, n, y, big in ((-6.7, 4.0, 2.0, 46, .75, .58), (-5.0, 3.0, 1.6, 26, .1, .5), (-9.0, 5.6, 2.3, 44, .25, .62), (-8.3, 7.4, 1.7, 20, -.02, .5)):
        rubble(B, x, z, r, n, y=y, big=big, up=.35)
    # the floor above came down with it: beams leaning where they fell, and the row of holes they sat in
    log(B, (-6.9, 4.3, -3.9), (-3.9, .2, 2.0), .24)
    log(B, (.9, 4.2, .6), (-4.2, .35, 3.4), .24)
    log(B, (-6.2, .2, -1.6), (-2.2, .32, -2.3), .26)
    for i in range(6):
        x = -6.5 + 1.35 * i
        if i not in (4,):
            with K.placed(B, Q.at(x, FLOOR2 - .35, IZ0, "s")):
                B.box("sw0", (0, 0, .15), (.30, .02, .30))
                B.box("stone", (0, -.04, -.08), (.5, .22, .16), ref=2.2, bevel=.02)
    for z in (-3.3, .5, 3.4):
        box(B, "beam", HX1 - .7 - .5 * hash1(z), HX1 + .1, FLOOR2 - .36, FLOOR2 - .08, z - .13, z + .13, orient="long", ref=1.8)
    # its great fireplace, high on the wall with no floor in front of it
    with K.placed(B, Q.at(HX1 - .0, FLOOR2, 1.6 - .0, "w")):
        for s in (-1, 1):
            B.box("stone", (s * .95, -.14, .75), (.36, .34, 1.5), ref=2.4, bevel=.02, orient="long_v")
            B.box("stone", (s * .95, -.20, 1.42), (.44, .46, .26), ref=2.4, bevel=.03)
        B.box("stone", (0, -.20, 1.72), (2.4, .50, .34), ref=2.4, bevel=.03)
        B.box("sw0", (0, .56, .76), (1.7, .1, 1.56))                           # its soot-black back, and its sides
        for s in (-1, 1):
            quad_in(B, "stone_b", [(s * .78, 0, .02), (s * .78, .52, .02), (s * .78, .52, 1.52), (s * .78, 0, 1.52)], (-s, 0, 0))
        quad_in(B, "stone_b", [(-.78, 0, .02), (.78, 0, .02), (.78, .52, .02), (-.78, .52, .02)], (0, 0, 1))
        B.box("stone", (0, -.16, -.07), (2.5, .42, .16), ref=2.4, bevel=.02)
    wall(B, "stone", (HX1 + .8, .82), (HX1 + .8, 2.38), FLOOR2 + .02, 5.92, "e", ref=REF)
    # the way down
    n = 17
    Q.stair(U, "dress", "x", st[1] - .25, st[0] - .1, IZ0, st[3], 0, LOW, n, ref=2.2, solid=False)
    wall(U, "stone", (st[0] - .1, IZ0), (st[1], IZ0), LOW, -.9, "s", ref=REF)
    wall(U, "stone", (st[1], IZ0), (st[1], st[3]), -1.0, 0, "w", ref=REF)
    for i in range(7):                                                        # a kerb of old stones along it
        box(B, "stone", st[0] + .3 + .75 * i, st[0] + .98 + .75 * i, 0, .2 + .12 * hash1(i, 6), st[3] - .02, st[3] + .28, bevel=.04, ref=2.2)
    ivy(B, (-6.9, IZ0 + .02), (-3.4, IZ0 + .02), (0, 1), .2, lambda t: 5.0 - 2.0 * t, n=520, seed=11)
    ivy(B, (HX0 + .02, -4.2), (HX0 + .02, .6), (1, 0), 0, lambda t: 4.6 - 2.6 * t, n=420, seed=12)


def kitchen(B, marks):
    BI.slab(B, "paving", KX0, KX1, IZ0, IZ1, 0)
    BI.slab(B, "paving", HX1, KX0, 1.55, 2.85, .004)
    # the cold hearth
    junk = []
    BI.fireplace(B, junk, "x", 4.6, 0, IZ0, "s", w=2.0, h=1.45, top=4.3, foot=.9)
    # the stair up, along the outer wall
    Q.stair(B, "dress", "z", 3.9, -1.5, 5.95, KX1, 0, FLOOR2, 20, side="stone", ref=2.2)
    for x0, x1, z0, z1, k in ((KX0, 5.95, IZ0, .9, 0), (5.95, KX1, IZ0, -1.5, 1), (3.5, 5.95, .9, 2.3, 2)):       # the boards left overhead
        m = max(1, round((z1 - z0) / .34))
        for i in range(m):
            if k == 2 and i in (1, 3):
                continue
            a, b = z0 + (z1 - z0) * i / m, z0 + (z1 - z0) * (i + 1) / m
            e = (.5 * hash1(i, 7) if k == 0 and i > m - 5 else 0) + (.9 * hash1(i, 2) if k == 2 else 0)
            box(B, "planks", x0 + e, x1, FLOOR2 - .08, FLOOR2, a + .01, b - .01, orient="long", ref=2.0)
    for i, z in enumerate((-3.6, -2.2, -.8, .6, 2.0, 3.4)):
        x1 = KX1 if z < -1.6 else 5.95
        if i == 4:
            log(B, (KX0 - .1, FLOOR2 - .2, z), (4.4, FLOOR2 - .2, z), .24)
        else:
            box(B, "beam", KX0 - .1, x1, FLOOR2 - .34, FLOOR2 - .08, z - .12, z + .12, orient="long", ref=1.8)
    Q.course(B, "beam", 5.83, 6.07, FLOOR2 - .36, FLOOR2 - .08, -1.5, IZ1, each=3, ref=1.8)
    # what was left behind, and what somebody has left since
    BI.table(B, 2.3, 4.0, -1.7, -.7, 0, h=.76)
    for x, z in ((3.9, 2.9), (4.5, 3.1)):
        rubble(B, x, z, .8, 9, big=.34)
    BI.pot(B, 2.6, .76, -1.3, .8)
    BI.pot(B, 2.15, 0, -3.9, 1.3)
    BI.barrel(B, 2.2, 0, .1)
    BI.barrel(B, 2.25, 0, .85)
    with K.placed(B, Matrix.Translation(P(3.2, .3, .9)) @ Matrix.Rotation(1.1, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")):
        K.barrel(B, (0, 0, -.42), r=.3, h=.85)
    for i in range(3):
        oi_ring(B, 3.2 + .5 * i, 3.2, IZ0 + .12)
    box(B, "sw1", 2.1, 3.4, 2.62, 2.67, IZ0 + .02, IZ0 + .10)
    BI.heap(B, 5.1, .02, -2.3, 1.5, 1.1)
    with K.placed(B, Matrix.Translation(P(5.1, .13, -2.3)) @ Matrix.Rotation(1.45, 4, "Z")):       # a blanket on the straw: somebody has slept here, and not long ago
        B.box("red", (-.16, 0, .05), (.86, .78, .07), rotm=Matrix.Rotation(.05, 3, "Y"), bevel=.03, ref=1.0)
        B.box("red", (.24, .02, .09), (.2, .80, .09), rotm=Matrix.Rotation(-.12, 3, "Y"), bevel=.04, ref=1.0)        # turned back
        B.box("linen", (.52, 0, .07), (.26, .5, .13), bevel=.05, ref=1.0)                                            # a bundle for a pillow
    C.ground_patch(B, "ground", P(4.9, 0, 3.6), 1.0, .6, z=.02, ref=3.0)
    for i in range(7):
        tuft(B, 4.1 + 1.6 * hash1(i, 2), .02, 3.1 + 1.1 * hash1(i, 4), s=.3 + .3 * hash1(i))


def oi_ring(B, x, y, z):
    oi.torus(B, "sw1", P(x - .9, 2.45, z), P(0, 0, 1), .1, .015, n=12, m=5)


def chamber(B, marks):
    y = FLOOR2
    # the lord's banner, still up, and a bed nobody would sleep in
    with K.placed(B, Q.at(KX0 + .03, y + 1.25, .9, "e")):
        B.box("beam", (0, -.06, 2.35), (1.5, .06, .06), orient="long", ref=1.0)
        n, h = 9, 2.2
        for i in range(n):                                                    # torn along its foot
            a, b = i / n, (i + 1) / n
            fa, fb = (.04 + .30 * hash1(k, 77) * (1 if k not in (3, 4, 5) else .35) for k in (i, i + 1))
            wave = lambda t: -.08 - .035 * math.sin(9 * t)                     # noqa: E731
            for s in (-1, 1):
                picture(B, "banner", [((t - .5) * 1.25, wave(t) + .004 * s, h * v) for t, v in ((a, fa), (b, fb), (b, 1.06), (a, 1.06))], [(a, fa), (b, fb), (b, 1), (a, 1)], (0, s, 0))
    for x, z in ((2.1, -4.1), (3.6, -4.1), (2.1, -2.1), (3.6, -2.1)):
        h = 1.9 if z < -3 else .9
        if (x, z) != (3.6, -4.1):
            BI.turned(B, x, y, z, h, .06, "beam")
    for a, b in (((2.1, y + .45, -4.1), (2.1, y + .45, -2.1)), ((3.6, y + .2, -3.8), (3.6, y + .45, -2.1)), ((2.1, y + .5, -2.1), (3.6, y + .5, -2.1)), ((2.1, y + 1.1, -4.1), (3.5, y + .9, -4.1))):
        log(B, a, b, .12)
    for i in range(6):
        log(B, (2.1, y + .42, -3.9 + .32 * i), (3.55 - .5 * hash1(i, 9), y + .30 + .1 * hash1(i), -3.9 + .32 * i), .07, "wood")
    BI.chest(B, 4.9, y, -4.0, "s", w=.9, d=.5, h=.4)                            # an old clothes chest: empty, and too easy
    rubble(B, 5.2, 1.0, .55, 6, y=y, big=.3)
    # slates that slid in
    for i in range(16):
        x, z = 2.3 + 3.2 * hash1(i, 31), -1.3 + 1.9 * hash1(i, 37)
        B.box("slate", P(x, y + .03 + .02 * (i % 3), z), (.34, .24, .025), rotm=Matrix.Rotation(6 * hash1(i, 41), 3, "Z") @ Matrix.Rotation(.2 * hash1(i, 43), 3, "X"), ref=2.4)
    nest = P(6.9, EAVE - .1, 2.4)
    for i in range(22):                                                       # a crow's nest on the wall's head
        a = i * 1.9
        B.beam(nest + Vector((.34 * math.cos(a), .34 * math.sin(a), .05 + .008 * i)), nest + Vector((.34 * math.cos(a + 1.5), .34 * math.sin(a + 1.5), .07 + .008 * i)), .025, .025, tile="wood", bevel=0)


def quad_in(B, tile, pts, want):
    B.assign([B.quad([B.bm.verts.new(p) for p in pts], want)], tile, ref=REF)


def picture(B, tile, pts, uvs, want):
    """A piece of a picture laid on a four-cornered face: where each corner is, and which part of the picture (0 to 1) it shows."""
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    vs = [B.bm.verts.new(p) for p in pts]
    at = {v: (u0 + a * (u1 - u0), v0 + b * (v1 - v0)) for v, (a, b) in zip(vs, uvs)}
    f = B.quad(vs, want)
    f[B.kind] = bh.KIND[tile]
    for l in f.loops:
        l[B.uv].uv = at[l.vert]


ALL = ((0, 0), (1, 0), (1, 1), (0, 1))


def cellar(B, marks, parts):
    z0, z1, sp, rise = -2.5, IZ1, LOW + 1.35, 1.5
    x0, x1 = HX0, HX1
    hole = (-3.5, -1.7, .2, 1.7)
    BI.slab(B, "paving", x0, x1, z0, z1, LOW)
    BI.slab(B, "paving", x0, -4.9, IZ0, -3.1, LOW)
    BI.slab(B, "paving", -6.7, -5.5, -3.1, z0, LOW)
    wall(B, "stone", (x0, z1), (x1, z1), LOW, sp, "n", ref=REF)
    wall(B, "stone", (x0, z0), (x0, z1), LOW, sp, "e", ref=REF)
    wall(B, "stone", (x0, z0), (x1, z0), LOW, sp + .55, "s", ref=REF, holes=[(.5, 1.7, LOW, sp + .55)])
    wall(B, "stone", (x1, z0), (x1, z1), LOW, sp, "w", ref=REF, holes=[(NICHE[0] - z0, NICHE[1] - z0, LOW, sp)])
    with K.placed(B, Q.at(-6.1, 0, z0, "s")):
        Q.opening(B, 1.2, LOW, sp - .1, sp + .55, .6, kind="round", rim=.2)
    # the landing at the stair's foot
    wall(B, "stone", (x0, IZ0), (x0, -3.1), LOW, -.9, "e", ref=REF)
    wall(B, "stone", (x0, IZ0), (-5.1, IZ0), LOW, -.9, "s", ref=REF)
    wall(B, "stone", (x0, -3.1), (.6, -3.1), LOW, -.02, "n", ref=REF, holes=[(.5, 1.7, LOW, sp + .55)])
    with K.placed(B, Q.at(-6.1, 0, -3.1, "n")):
        Q.opening(B, 1.2, LOW, sp - .1, sp + .55, .02, kind="round", rim=.2)
    quad(B, "stone_b", [(x0, -.3, IZ0), (-5.0, -.3, IZ0), (-5.0, -.3, -3.1), (x0, -.3, -3.1)], (0, -1, 0), ref=REF)
    before = set(B.bm.faces)
    Q.barrel_vault(B, "stone_c", "x", x0, x1, z0, z1, sp, rise=rise, n=14, ref=REF)
    new = [f for f in B.bm.faces if f not in before]
    K.clip_out(B, new, [((hole[0], 0, 0), (1, 0, 0)), ((hole[1], 0, 0), (1, 0, 0)), ((0, -hole[2], 0), (0, 1, 0)), ((0, -hole[3], 0), (0, 1, 0))], lambda m: hole[0] < m.x < hole[1] and hole[2] < -m.y < hole[3])
    for x, look in ((x0, "e"), (x1, "w")):
        Q.vault_end(B, "stone_b", "x", x, z0, z1, sp, look, rise=rise, n=14)
    for x in (-5.2, -.6):
        BI.ribs(B, "x", x, z0, z1, sp, rise, n=14)
    # what came through the hole, and the light with it
    C.sphere(B, "ground", P(-2.6, LOW - .1, 1.0), (1.35, 1.15, .5), seg=14, rings=8, ref=3.0)
    rubble(B, -2.6, 1.0, 1.35, 30, y=LOW + .18, big=.44, up=.25)
    log(B, (-3.9, LOW + .2, 2.2), (-2.0, -.15, .5), .22)
    for i in range(12):
        tuft(B, -2.6 + 1.1 * math.cos(i * 2.4) * hash1(i), LOW + .42, 1.0 + .9 * math.sin(i * 2.4) * hash1(i), s=.3 + .3 * hash1(i, 6))
    for i in range(9):                                                        # roots feeling their way down through the vault
        x, z = hole[0] - .1 + .25 * i, hole[2 + i % 2] + (.05 if i % 2 else -.05)
        p, L = P(x, -.5, z), .5 + .9 * hash1(i, 3)
        for k in range(4):
            q = p + Vector(((hash1(i, k) - .5) * .16, (hash1(k, i) - .5) * .16, -L / 4))
            B.beam(p, q, .035 - .006 * k, .035 - .006 * k, tile="beam", bevel=0)
            p = q
    # wine racks gone over, barrels: one burst, one whole
    for z in (3.95, 3.25):
        with K.placed(B, Matrix.Translation(P(-5.6 + (z < 3.5) * 1.1, LOW + .42, z)) @ Matrix.Rotation(math.pi / 2, 4, "Y")):
            K.barrel(B, (0, 0, -.5), r=.42, h=1.1)
    BI.barrel(B, -6.7, LOW, 3.9, r=.34, h=.95)
    BI.barrel(B, -6.75, LOW, -1.9, r=.34, h=.95)
    for i in range(8):
        a = i * .8
        log(B, (-4.3 + .5 * math.cos(a), LOW + .04, -1.6 + .5 * math.sin(a)), (-4.3 + 1.0 * math.cos(a), LOW + .05, -1.6 + .9 * math.sin(a)), .07, "barrel")
    for x in (-.9, .1):
        box(B, "wood", x - .05, x + .05, LOW, LOW + 1.5, 3.75, 4.35, orient="long", ref=1.4)
    for k in range(3):
        box(B, "wood", -.95, .15, LOW + .3 + .5 * k, LOW + .36 + .5 * k, 3.72, 4.35, orient="long", ref=1.4)
    for i in range(5):
        BI.pot(B, -.75 + .2 * i, LOW + .36 + .5 * (i % 3), 4.05, .42)
    # the raven cut in the stone over the loose wall: the same one as on the banner upstairs
    with K.placed(B, Q.at(x1, sp + .52, sum(NICHE) / 2, "w")):
        picture(B, "raven", [(-.42, -.012, -.40), (.42, -.012, -.40), (.42, -.012, .44), (-.42, -.012, .44)], ALL, (0, -1, 0))
    # the niche behind it
    a, b = NICHE
    deep = x1 + 1.5
    wall(B, "stone", (x1, a), (deep, a), LOW, sp, "s", ref=REF)
    wall(B, "stone", (x1, b), (deep, b), LOW, sp, "n", ref=REF)
    wall(B, "stone", (deep, a), (deep, b), LOW, sp, "w", ref=REF)
    quad(B, "dress", [(x1, sp, a), (deep, sp, a), (deep, sp, b), (x1, sp, b)], (0, -1, 0), ref=REF)
    BI.slab(B, "paving", x1, deep, a, b, LOW)
    Q.course(B, "dress", x1 - .10, x1 + .25, sp - .02, sp + .24, a - .3, b + .3, each=1.1, bevel=.03, ref=3.0)
    shut, opened, X = W.Builder(), W.Builder(), W.Builder()
    rows = 5
    hh = (sp - .03 - LOW) / rows
    r = random.Random(8)
    for j in range(rows):                                                     # dry stones, no mortar: paler than the wall, with dark gaps between them
        cuts = [a, a + (b - a) * (.34 + .1 * r.random() if j % 2 else .5 + .14 * r.random()), b] if j % 2 else [a, a + (b - a) * .30, a + (b - a) * (.62 + .08 * r.random()), b]
        for c0, c1 in zip(cuts, cuts[1:]):
            d = .05 * r.random()
            g = .022
            box(shut, "stone", x1 + d - .03, x1 + .34, LOW + hh * j + g / 2, LOW + hh * (j + 1) - g / 2, c0 + g, c1 - g, bevel=.035, edges="all", ref=2.2)
    for c0, c1 in ((a, a + .42), (b - .36, b)):
        box(opened, "stone", x1, x1 + .34, LOW, LOW + hh, c0 + .02, c1 - .02, bevel=.035, edges="all", ref=2.2)
    box(opened, "stone", x1 + .02, x1 + .34, LOW + hh, LOW + 2 * hh, b - .30, b - .02, bevel=.035, edges="all", ref=2.2)
    for x, y, z, t, w in ((.45, 0, .15, .3, .5), (.25, 0, 2.3, 1.2, .46), (-.15, 0, 2.05, .7, .42), (-.25, 0, .35, 2.0, .44), (.5, .24, .25, .9, .40), (.35, .24, 2.25, .2, .38), (-.5, 0, 2.5, 1.7, .36)):
        opened.box("stone", P(x, LOW + y + .13, z), (w, .32, .25), rotm=Matrix.Rotation(t, 3, "Z") @ Matrix.Rotation(.08, 3, "X"), bevel=.035, edges="all", ref=2.2)
    zc = (a + b) / 2
    L = W.Builder()
    BI.chest(X, x1 + .92, LOW, zc, "w", w=1.0, d=.62, h=.46, L=L)
    T = W.Builder()                                                            # what is in it, a piece of its own: gone once it is taken
    with K.placed(T, Q.at(x1 + .92, LOW, zc, "w")):
        C.sphere(T, "gold", (0, 0, .30), (.42, .23, .18), seg=14, rings=8, ref=.5)
        rr = random.Random(4)
        for i in range(54):
            u, v = (rr.random() - .5) * .84, (rr.random() - .5) * .46
            h = .30 + .17 * max(0, 1 - (u / .46) ** 2 - (v / .27) ** 2) ** .5
            M = Matrix.Translation((u, v, h + .008)) @ Matrix.Rotation((rr.random() - .5) * .8, 4, "X") @ Matrix.Rotation((rr.random() - .5) * .8, 4, "Y")
            with K.placed(T, M):
                C.frustum(T, "gold", (0, 0, -.006), (0, 0, .006), .034, .034, n=10, ref=.3)
        with K.placed(T, Matrix.Translation((.12, -.02, .52)) @ Matrix.Rotation(.5, 4, "Z") @ Matrix.Rotation(.18, 4, "X")):
            picture(T, "map", [(-.20, -.16, 0), (.18, -.18, .01), (.20, .15, .02), (-.17, .17, 0)], ALL, (0, 0, 1))
    parts["shut"], parts["opened"], parts["chest"], parts["treasure"] = (shut, (0, 0, 0)), (opened, (0, 0, 0)), (X, (0, 0, 0)), (T, (0, 0, 0))
    M = Q.at(x1 + .92, LOW, zc, "w")
    hinge = M @ Vector((0, .31, .46))
    bmesh.ops.rotate(L.bm, verts=L.bm.verts[:], cent=hinge, matrix=Matrix.Rotation(math.radians(78), 3, "Y"))
    parts["lid"] = (L, (0, 0, 0))
    for n, p in (("kitchen_0", (3.1, 3.4, 1.7)), ("kitchen_1", (5.2, 2.2, 3.7)), ("kitchen_2", (5.2, 3.0, -2.2)), ("chamber_0", (4.5, 7.4, 2.6)), ("chamber_1", (6.0, 6.6, -2.6))):
        marks.append(("glim_" + n, tuple(P(*p))))
    marks.append(("glim_cellar_0", tuple(P(-2.6, -.2, .95))))


# ------------------------------------------------------------------ all of it
def build():
    B, U, marks, parts = W.Builder(), W.Builder(), [], {}                     # U: what is under the ground
    R = B if SKETCH else W.Builder()                                          # R: the kitchen and the chamber, a file of their own in the game
    if SKETCH:
        hill(B)
    outer(B)
    keep(B)
    roof(B)
    hall(B, U, marks)
    kitchen(R, marks)
    chamber(R, marks)
    cellar(U, marks, parts)
    # ivy on the front and the turret side
    ivy(B, (.1, Z1 + .02), (3.6, Z1 + .02), (0, 1), -.2, lambda t: 3.0 + 5.2 * t * (1.2 - t) * 2.2, n=900, seed=21)
    ivy(B, (X1 + .02, 1.5), (X1 + .02, -3.2), (1, 0), -.2, lambda t: 2.2 + 6.0 * t, n=800, seed=22)
    ivy(B, (X0 - .02, -5.4), (X0 - .02, -1.0), (-1, 0), -.2, lambda t: 5.6 - 2.8 * t, n=560, seed=23)
    for b in {B, R}:
        W.lay(b, [
            dict(hit=lambda a, y, c: abs(math.hypot(a - X1 + .2, c - Z0 - .2) - 2.2) < .35 and y < 11, top=None, foot=-1.0, round=(X1 - .2, Z0 + .2, 24)),
            dict(hit=lambda a, y, c: True, top=None, foot=-1.0, round=None)])
    up = 20 - LOW                                                             # castle_stone puts moss on every foot near y = 0, so the cellar is laid up in the air
    for v in U.bm.verts:
        v.co.z += up
    W.lay(U, [dict(hit=lambda a, y, c: True, top=None, foot=19.0, round=None)])
    for v in U.bm.verts:
        v.co.z -= up
    if not SKETCH:
        parts["rooms"] = (R, (0, 0, 0))
    parts["under"] = (U, (0, 0, 0))
    return B, parts, marks


def extra(p, kd, n, rgb):
    """The castle's weather, two hundred years on: green where water lies, grey-green up the walls, dark under every edge."""
    KD = bh.KIND
    r, g, b = BC.extra(p, kd, n, rgb) if kd != KD["earth"] else rgb
    if kd in (KD["stone"], KD["dress"], KD["runs"], KD["runs_b"], KD["moss"], KD["moss_b"], KD["stone_b"], KD["stone_c"]):
        if n.z > .5 and p.z > LOW + .6:
            m = bh._sm(.32, .62, bh.vnoise3(p, 1.1))
            r, g, b = r * (1 - .46 * m), g * (1 - .18 * m), b * (1 - .60 * m)
        elif abs(n.z) < .6:
            m = bh._sm(.50, .74, bh.vnoise3(Vector((p.x, p.y, p.z * .45)), .55)) * (.9 if p.z > 0 else .5)
            r, g, b = r * (1 - .22 * m), g * (1 - .09 * m), b * (1 - .30 * m)
            if p.z > -.5:                                                     # black runs under the broken tops, and the stone gone grey
                n1 = bh.vnoise3(Vector((p.x * 2.1, p.y * 2.1, p.z * .10)), 1.0)
                top = TOPS.get((round(p.x * 2), round(-p.y * 2)), 11.0 if p.z > 3 else -9)
                under = (1 - bh._sm(.2, 3.4, top - p.z)) if top > 1.5 and p.z < top + .1 else 0
                k = max(under * (.35 + .9 * bh._sm(.25, .75, n1)), .55 * bh._sm(.50, .78, n1))
                grey = (r + g + b) / 3
                r, g, b = ((v + (grey * t - v) * .15) * (1 - .58 * min(1, k)) * .95 for v, t in ((r, 1.02), (g, 1.0), (b, .93)))
    if kd == KD["paving"]:                                                    # earth trodden in, and green where the rain stands
        q = Vector((p.x, p.y, 0))
        a, c = bh._sm(.35, .75, bh.vnoise3(q, .9)), bh._sm(.50, .72, bh.vnoise3(q + Vector((9, 4, 0)), 1.5)) * (1 if p.z > -1 and p.x < 1.4 else .4)
        r, g, b = r * (.84 - .28 * a) * (1 - .30 * c), g * (.82 - .30 * a) * (1 - .10 * c), b * (.78 - .32 * a) * (1 - .38 * c)
    if kd in (KD["planks"], KD["wood"], KD["beam"]):                          # silvered
        k = .55 if p.z > -.3 else .25
        m = (r + g + b) / 3
        r, g, b = r + (m * .98 - r) * k, g + (m * 1.0 - g) * k, b + (m * 1.06 - b) * k
    return tuple(min(1.0, max(0.0, v)) for v in (r, g, b))


def tex_raven(h, w):
    from PIL import Image, ImageDraw
    import numpy as np
    base = W.old_stone(h, w, BC.LIME, own=6, kind="dress", rows=1, per=1.0)
    img = Image.new("RGBA", (w * 4, h * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    X, Y = img.size
    d.ellipse([X * .06, Y * .06, X * .94, Y * .94], outline=(40, 32, 24, 170), width=int(X * .025))
    BI.raven(d, X * .5, Y * .5, X * .62, (36, 29, 23, 215))
    return np.clip(BI.over(base, img, .8), 0, 1)


def older(tile, seed):
    """Two hundred more winters on the castle's stone: black and grey lichen in patches, and the warm colour washed out of it."""
    import numpy as np
    h, w = tile.shape[:2]
    a = W.sm(.52, .66, W._own(h, w, 11, 11, 140, seed, 4) * .7 + W._own(h, w, 40, 40, 141, seed, 2) * .3)[..., None] * .42
    b = W.sm(.60, .68, W._own(h, w, 17, 17, 150, seed, 3))[..., None] * .34
    tile = tile + (tile.mean(axis=2, keepdims=True) * np.array([1.03, 1.0, .92]) - tile) * .30
    tile = tile + (np.array([.235, .225, .195]) - tile) * a
    return np.clip(tile + (np.array([.60, .61, .55]) - tile) * b, 0, 1)


def textures():
    bc, bi = BC.textures(), BI.textures()
    grey = (0.37, 0.335, 0.29)
    out = {k: bc[k] for k in TILES if k in bc}
    out.update({k: bi[k] for k in TILES if k in bi and k not in bc})
    out.update(
        planks=lambda h, w: C.tint(C.tex_planks(h, w), grey), wood=lambda h, w: K.swatch("timber", h, w, grey), beam=lambda h, w: K.swatch("timber", h, w, (.27, .235, .20)),
        barrel=lambda h, w: K.swatch("timber", h, w, (.34, .27, .20), rot=1), raven=tex_raven,
        banner=lambda h, w: bi["banner"](h, w) * .72 + .28 * bi["linen"](h, w) * .55,
        linen=lambda h, w: bi["linen"](h, w) * .72, ground=lambda h, w: K.swatch("grass", h, w, (0.40, 0.46, 0.23)))
    return {k: (lambda h, w, t=t, i=i: older(t(h, w), i)) if k.startswith(("stone", "runs", "dress")) else t for i, (k, t) in enumerate(out.items())}


def main():
    global SKETCH
    argv = C.argv()
    SKETCH = "--sketch" in argv
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES, scale=4)
    bh.INSET = 6
    arr = C.atlas(textures())
    B, parts, marks = build()
    whole = os.path.abspath(argv[argv.index("--sketch") + 1]) if SKETCH else os.path.join(os.environ.get("TEMP", "/tmp"), "ruin-whole.glb")
    tris = K.export(B, parts, whole, arr, lambda b: C.weather(b, extra, ground=-9), markers=marks if SKETCH else ())
    print("RUIN_TRIANGLES", tris, "BYTES", os.path.getsize(whole))
    if SKETCH:
        return
    import ruin_light
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    os.makedirs(out, exist_ok=True)
    for path, n in ruin_light.bake(whole, out, holes=((-5.0, .6, IZ0, -3.1), (-3.5, -1.7, .2, 1.7)), keep=(X0, X1, Z0, Z1)):
        print("RUIN_FILE", path, n, os.path.getsize(path))


if __name__ == "__main__":
    main()
