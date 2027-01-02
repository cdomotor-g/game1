"""The abandoned castle (docs/art/sheets/abandoned-castle.md, docs/js/clockwork.js): a small castle that still stands, in deep woods, with nobody in it.
The table is laid and the beds are made. Six rooms: the hall, the kitchen, the bedchamber over it, the gallery with the fallen beam in it, and behind
the gear door the inventor's workshop.

    python3 tools/blender/bpy_run.py tools/blender/build_clockwork.py -- [--out FOLDER] [--whole PATH]

It writes the game's two files: clockwork.glb (what is seen from outside) and clockwork-rooms.glb (everything indoors and all that moves, sharing the
first one's picture), each with the light that reaches every corner baked in (ruin_light.py, as the ruined castle has it).

Its age is "Old" (tools/blender/WEATHERING.md): worn stone, moss at the foot and where water lies, lichen, ivy finding its way in, silvered wood; but
the roof is whole. Indoors is gentler: no moss and no lichen, dust on what lies flat.

The frame is the castle's (castle_kit.py): metres, x east, y up, z towards the gate. Floors are y = 0 and 4.2.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C                     # noqa: E402
import build_house as bh               # noqa: E402
import round_kit as K                  # noqa: E402
import castle_kit as Q                 # noqa: E402
import castle_stone as W               # noqa: E402
import build_castle as BC              # noqa: E402
import build_castle_interior as BI     # noqa: E402
import build_ruin as R                 # noqa: E402   its ivy, its grass, its openings through a wall
import build_observatory_interior as oi  # noqa: E402
import gearwork as G                   # noqa: E402

bh.rng.seed(1740)
rng = bh.rng
P, D, box, quad, wall, hash1 = Q.P, Q.D, Q.box, Q.quad, Q.wall, R.hash1
REF, UP = 3.0, 4.2
CLOCK = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "clockwork.json")))
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "world", "models", "clockwork"))
X0, X1, Z0, Z1, WING = -9.0, 9.0, -9.0, 4.0, -12.0      # the house outside; the workshop's wing goes back to WING
WX0 = 1.0                                               # the wing's west side
EAVE, RIDGE, MID = 8.0, 13.0, -2.5
M = .045                                                # the gears' module, metres
TOWER = (9.9, 4.9, 2.4)                                 # middle x, z and radius
ROOMS = {"hall": (-8, 1, -2.6, 3, 0, 5.6), "kitchen": (1.8, 8, -2.6, 3, 0, UP), "bedchamber": (1.8, 8, -2.6, 3, UP, 7.5), "gallery": (-8, 1, -8, -3.4, 0, 4.4), "workshop": (1.8, 8, -11, -3.4, 0, 6.8)}
DOOR = (1.0, 1.25, -5.0, 1.15, 1.85)                    # the gear door: wall x, its middle's height and z, its radius, how far it rolls north

TILES = dict(R.TILES)
TILES.update({"drawing": TILES.pop("raven"), "dial": TILES.pop("map"), "books": (240, 48, 368, 128), "cloth": (384, 64, 448, 128)})
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark
    (0.15, 0.13, 0.12),      # 1 old iron
    (0.13, 0.19, 0.065),     # 2 ivy, dark
    (0.20, 0.29, 0.09),      # 3 ivy
    (0.30, 0.38, 0.14),      # 4 ivy, young
    (0.80, 0.74, 0.58),      # 5 candle wax, paper
    (0.42, 0.30, 0.14),      # 6 dead leaves
    (0.50, 0.43, 0.24),      # 7 grass heads
]


# ------------------------------------------------------------------ small things
def through(B, I, x, z, look, w, sill, spring, top, thick=1.0, kind="pointed", rim=.24, bars=True):
    """A window or a door right through a wall: its outside in B, its inner rim in I. The holes must be in both walls."""
    s = {"n": (0, 1), "s": (0, -1), "e": (-1, 0), "w": (1, 0)}[look]
    with K.placed(B, Q.at(x, 0, z, look)):
        Q.opening(B, w, sill, spring, top, thick, kind=kind, rim=rim)
        R.soffit(B, w, spring, thick, kind)
        if bars:
            B.box("stone", (0, thick * .5, (sill + top) / 2), (.10, .14, top - sill), ref=2.0, orient="long_v")
            for i in range(1, 5):
                B.box("sw1", (0, thick * .5, sill + (spring - sill) * i / 4), (w, .035, .035))
            for q in (-.27, .27):
                B.box("sw1", (q * w, thick * .5, (sill + spring) / 2), (.03, .03, spring - sill))
    with K.placed(I, Q.at(x + s[0] * thick, 0, z + s[1] * thick, {"n": "s", "s": "n", "e": "w", "w": "e"}[look])):
        Q.opening(I, w, sill, spring, top, .02, kind=kind, rim=rim * .9, floor=False)


def hole(a, c, w, sill, top):
    """A square hole for castle_kit.wall, from the wall's starting number a to a middle c along it."""
    m = abs(c - a)
    return (m - w / 2, m + w / 2, sill, top)


def plank_leaf(B, hinge, ang, w, h, tile="red"):
    """A plank door standing open on its hinge (x, z), turned `ang` from pointing east."""
    with K.placed(B, Matrix.Translation(P(hinge[0], 0, hinge[1])) @ Matrix.Rotation(ang, 4, "Z")):
        n = max(4, round(w / .24))
        for i in range(n):
            x = w * (i + .5) / n
            top = h - w / 2 + math.sqrt(max(0, (w / 2) ** 2 - (x - w / 2) ** 2))
            B.box(tile, (x, 0, top / 2 + .02), (w / n - .008, .07, top - .02), orient="long_v", ref=1.8)
        for zf in (.16, .70):
            for s in (-1, 1):
                B.box("sw1", (w * .47, s * .045, h * zf), (w * .9, .02, .07))
        oi.torus(B, "sw1", (w * .82, -.075, h * .45), (0, 1, 0), .08, .014, n=12, m=5)


def leaves(B, x, z, r, n, y=0.0, seed=1):
    """Dead leaves that blew in."""
    for i in range(n):
        t, q = 6.28 * hash1(i, seed), r * math.sqrt(hash1(i, seed, 2))
        s, a = .05 + .05 * hash1(i, seed, 3), 6.28 * hash1(i, seed, 4)
        c = Vector((x + q * math.cos(t), y + .012 + .02 * hash1(i, 5), z + q * math.sin(t)))
        ps = [(c.x + s * k * math.cos(a + d), c.y + .03 * hash1(i, d), c.z + s * k * math.sin(a + d)) for d, k in ((0, 1.3), (1.57, .7), (3.14, 1.3), (4.71, .7))]
        quad(B, ("sw6", "sw6", "sw3", "sw7")[int(hash1(i, seed, 6) * 4)], ps, (0, 1, 0))


def plate(B, x, y, z, r=.13, tile="steel"):
    C.frustum(B, tile, P(x, y, z), P(x, y + .012, z), r * .72, r, n=16, ref=.5)
    K.disc(B, tile, (x, -z), r * .9, y + .013, n=16)


def cup(B, x, y, z, tile="steel"):
    with K.placed(B, Matrix.Translation(P(x, y, z))):
        K.round_wall(B, tile, (0, 0), [(.035, 0), (.012, .015), (.012, .06), (.035, .085), (.042, .14)], n=10, ref=.5, dv=1)
        K.disc(B, "sw0", (0, 0), .038, .125, n=10)


def taper(B, x, y, z, h=.14):
    C.frustum(B, "sw5", P(x, y, z), P(x, y + h, z), .022, .018, n=7)
    B.beam(P(x, y + h, z), P(x + .004, y + h + .02, z), .004, .004, tile="sw0", bevel=0)


def bed(B, x0, x1, z0, z1, y, blanket="red"):
    """A made bed, its head to the north (z0)."""
    for x in (x0 + .05, x1 - .05):
        BI.turned(B, x, y, z0 + .05, 1.15, .05, "beam")
        BI.turned(B, x, y, z1 - .05, .75, .05, "beam")
    box(B, "wood", x0, x1, y + .24, y + .42, z0, z1, orient="long", ref=1.2)
    box(B, "wood", x0 + .05, x1 - .05, y + .42, y + 1.0, z0 + .02, z0 + .07, orient="long", ref=1.2)
    box(B, "wood", x0 + .05, x1 - .05, y + .42, y + .62, z1 - .07, z1 - .02, orient="long", ref=1.2)
    box(B, "linen", x0 + .05, x1 - .05, y + .42, y + .58, z0 + .08, z1 - .09, bevel=.05, ref=1.2)
    box(B, blanket, x0 + .01, x1 - .01, y + .44, y + .63, z0 + .62, z1 - .08, bevel=.06, ref=1.2)
    box(B, "linen", x0 + .005, x1 - .005, y + .58, y + .645, z0 + .55, z0 + .82, bevel=.025, ref=1.2)        # the sheet, turned down
    C.sphere(B, "linen", P((x0 + x1) / 2, y + .66, z0 + .32), ((x1 - x0) * .36, .19, .09), seg=12, rings=7, ref=.8)


def sheet(B, x, z, sx, sz, h, seed=1):
    """A dust cloth over something with corners: flat-ish on top, falling in folds to the floor."""
    n, rows = 40, [(0, 1.0), (.35, 1.0), (.74, .985), (.93, .93), (1.0, .80), (1.03, .55), (1.08, .28), (1.16, .03), (1.24, .012)]
    rings = []
    for q, v in rows:
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            sq = 1 / max(abs(math.cos(a)), abs(math.sin(a))) ** .72                                           # a box's corners, softened
            fold = (.055 * math.sin(a * 9 + seed) + .035 * math.sin(a * 14 + seed * 2)) * max(0, 1 - v) * 1.5
            top = .05 * math.sin(a * 2 + seed) * (1 if q > .3 else 0) * v
            ring.append(B.bm.verts.new(P(x + sx * (q * sq + fold) * math.cos(a), h * (v + top * (q < 1)), z + sz * (q * sq + fold) * math.sin(a))))
            if q == 0:
                break
        rings.append(ring)
    fs = []
    for k in range(1, len(rings) - 1):
        for i in range(n):
            a, b, c, d = rings[k][i], rings[k][(i + 1) % n], rings[k + 1][(i + 1) % n], rings[k + 1][i]
            m = (a.co + c.co) / 2 - P(x, h * .4, z)
            fs.append(B.quad([a, b, c, d], m))
    for i in range(n):
        fs.append(B.quad([rings[0][0], rings[1][i], rings[1][(i + 1) % n]], Vector((0, 0, 1))))
    for f in fs:
        f.smooth = True
    B.assign(fs, "linen", ref=1.0)


def gearplate(B, at, w, h):
    """The oak board the gears are set on, and its iron edge."""
    with K.placed(B, at):
        n = max(3, round(h / .28))
        for i in range(n):
            B.box("beam", (0, -.03, h * (i + .5) / n - h / 2), (w, .06, h / n - .006), orient="long", ref=1.6)
        for s in (-1, 1):
            B.box("sw1", (0, -.066, s * (h / 2 - .03)), (w + .02, .014, .05))
            B.box("sw1", (s * (w / 2 - .03), -.066, 0), (.05, .014, h + .02))


# ------------------------------------------------------------------ outside
def outer(B):
    """The outer wall: whole, low, and green at the foot."""
    x0, x1, z0, z1, h, t, f = -16.0, 16.0, -15.0, 17.0, 4.3, 1.2, -.9
    gx, gw = -.6, 3.0
    hb = [(gx - x0 - gw / 2, gx - x0 + gw / 2, f, 3.9)]
    wall(B, "stone", (x0, z1), (x1, z1), f, h, "s", ref=REF, holes=hb)
    wall(B, "stone", (x0 + t, z1 - t), (x1 - t, z1 - t), f, h, "n", ref=REF, holes=[(gx - x0 - t - gw / 2, gx - x0 - t + gw / 2, f, 3.9)])
    for a, b, look in (((x0, z0), (x1, z0), "n"), ((x0, z0), (x0, z1), "w"), ((x1, z0), (x1, z1), "e")):
        wall(B, "stone", a, b, f, h, look, ref=REF)
    for a, b, look in (((x0 + t, z0 + t), (x1 - t, z0 + t), "s"), ((x0 + t, z0 + t), (x0 + t, z1 - t), "e"), ((x1 - t, z0 + t), (x1 - t, z1 - t), "w")):
        wall(B, "stone", a, b, f, h, look, ref=REF)
    for a, b, c, d in ((x0, x1, z0, z0 + t), (x0, x1, z1 - t, z1), (x0, x0 + t, z0 + t, z1 - t), (x1 - t, x1, z0 + t, z1 - t)):
        n = max(1, round(max(b - a, d - c) / 3))
        for i in range(n):
            q = (a + (b - a) * i / n, a + (b - a) * (i + 1) / n, c, d) if b - a > d - c else (a, b, c + (d - c) * i / n, c + (d - c) * (i + 1) / n)
            quad(B, "stone", [(q[0], h, q[2]), (q[1], h, q[2]), (q[1], h, q[3]), (q[0], h, q[3])], (0, 1, 0), ref=REF)
    for a, b in ((x0 + 1.9, gx - 3.3), (gx + 3.3, x1 - 1.9)):
        Q.merlons(B, "stone", a, b, z1 - .5, z1, h, h=.9, w=.9)
    Q.merlons(B, "stone", x0, x0 + .5, z0 + 1, z1 - 2, h, h=.9, w=.9)
    Q.merlons(B, "stone", x1 - .5, x1, z0 + 1, z1 - 2, h, h=.9, w=.9)
    for look, z, d in (("s", z1, t), ("n", z1 - t, .03)):
        with K.placed(B, Q.at(gx, 0, z, look)):
            Q.opening(B, gw, f, 2.4, 3.9, d, kind="round", rim=.34, floor=False)
            if d > 1:
                R.soffit(B, gw, 2.4, d)
    # the gate's two square turrets, slate-capped
    for s in (-1, 1):
        a, b = sorted((gx + s * (gw / 2 + .45), gx + s * (gw / 2 + 2.45)))
        c, d, top = z1 - 1.75, z1 + .55, 6.3
        for p, q, look in (((a, d), (b, d), "s"), ((a, c), (b, c), "n"), ((a, c), (a, d), "w"), ((b, c), (b, d), "e")):
            wall(B, "stone", p, q, f, top, look, ref=REF)
        Q.course(B, "stone", a - .1, b + .1, top, top + .22, c - .1, d + .1, each=1.3, bevel=.03, ref=REF)
        mx, mz, tip = (a + b) / 2, (c + d) / 2, top + 2.5
        quad(B, "wood", [(a - .28, top + .19, c - .28), (b + .28, top + .19, c - .28), (b + .28, top + .19, d + .28), (a - .28, top + .19, d + .28)], (0, -1, 0), ref=1.5)      # its eaves, seen from below
        for i in range(4):
            e = [(a - .28, c - .28), (b + .28, c - .28), (b + .28, d + .28), (a - .28, d + .28)]
            p, q = e[i], e[(i + 1) % 4]
            n = 5
            for k in range(n):
                L = lambda v, t_: (v[0] + (mx - v[0]) * t_, top + .2 + 2.3 * t_, v[1] + (mz - v[1]) * t_)              # noqa: E731
                t0, t1 = k / n, (k + 1) / n
                ps = [L(p, t0), L(q, t0), L(q, t1), L(p, t1)]
                want = ((p[0] + q[0]) / 2 - mx, 1, (p[1] + q[1]) / 2 - mz)
                if k == n - 1:
                    ps = ps[:3]
                quad(B, "slate", ps, want, ref=3.4)
        C.frustum(B, "ridge", P(mx, tip - .12, mz), P(mx, tip + .30, mz), .14, .03, n=8, ref=.9)
        with K.placed(B, Q.at(mx, 3.5, d, "s")):
            B.box("sw0", (0, .02, .5), (.18, .08, 1.0))
            for q in (-1, 1):
                B.box("stone", (q * .21, 0, .5), (.24, .12, 1.3), ref=2.4)
    # the gate leaves: one swung in, one hanging from its top hinge
    plank_leaf(B, (gx - gw / 2 + .05, z1 - t - .05), math.radians(78), 1.45, 3.1, "wood")
    with K.placed(B, Matrix.Translation(P(gx + gw / 2 - .05, 0, z1 - t - .05)) @ Matrix.Rotation(math.radians(6), 4, "Y")):
        for i in range(6):
            B.box("wood", (-.10, .12 + .24 * i, 1.5), (.07, .23, 2.9), orient="long_v", ref=1.8)
        for zf in (.6, 2.3):
            B.box("sw1", (-.15, .7, zf), (.02, 1.4, .07))
    # green things on it
    R.ivy(B, (x0 + .5, z1 + .02), (gx - 4.0, z1 + .02), (0, 1), -.3, lambda t_: 1.2 + 3.4 * t_ * t_, n=1300, seed=41)
    R.ivy(B, (gx + 4.1, z1 + .02), (x1 - 1, z1 + .02), (0, 1), -.3, lambda t_: 3.6 - 2.4 * t_, n=1000, seed=42)
    R.ivy(B, (x0 - .02, 3), (x0 - .02, -12), (-1, 0), -.3, lambda t_: 1.0 + 2.6 * abs(math.sin(t_ * 5)), n=900, seed=43)
    R.ivy(B, (x1 + .02, -3), (x1 + .02, 12), (1, 0), -.3, lambda t_: .8 + 2.9 * abs(math.sin(1 + t_ * 4)), n=900, seed=44)


def yard(B):
    """What was left standing out of doors: the well, a cart, logs, and a garden that nobody weeds."""
    c = (-11.6, -9.2)
    K.round_wall(B, "stone", c, [(.95, -.3), (.95, .85), (1.02, .88), (1.02, 1.0), (.66, 1.0), (.66, .2)], n=18, ref=REF, smooth=False)
    K.disc(B, "sw0", c, .66, .25, n=18)
    for s in (-1, 1):
        box(B, "beam", c[0] + s * .98 - .07, c[0] + s * .98 + .07, 0, 2.3, -c[1] - .07, -c[1] + .07, orient="long_v", ref=1.6)
    C.frustum(B, "wood", P(c[0] - .95, 1.75, -c[1]), P(c[0] + .95, 1.75, -c[1]), .09, .09, n=10, ref=.8, smooth=True)
    for s in (-1, 1):
        quad(B, "slate", [(c[0] - 1.25, 2.3, -c[1] + s * .8), (c[0] + 1.25, 2.3, -c[1] + s * .8), (c[0] + 1.25, 2.95, -c[1]), (c[0] - 1.25, 2.95, -c[1])], (0, 1, s), ref=2.4)
        quad(B, "wood", [(c[0] - 1.25, 2.27, -c[1] + s * .8), (c[0] + 1.25, 2.27, -c[1] + s * .8), (c[0] + 1.25, 2.92, -c[1]), (c[0] - 1.25, 2.92, -c[1])], (0, -1, -s), ref=1.4)
    # a handcart with its shafts down
    with K.placed(B, Matrix.Translation(P(5.3, 0, 8.6)) @ Matrix.Rotation(.5, 4, "Z")):
        T = Matrix.Rotation(.16, 3, "Y")
        B.box("wood", (0, 0, .62), (1.9, 1.0, .06), rotm=T, orient="long", ref=1.4)
        for s in (-1, 1):
            B.box("wood", (0, s * .5, .84), (1.9, .05, .34), rotm=T, orient="long", ref=1.4)
            B.beam((.9, s * .42, .48), (2.3, s * .36, .06), .07, .07, tile="wood", bevel=0)
            oi.torus(B, "beam", (-.1, s * .63, .50), (0, 1, 0), .46, .045, n=20, m=6)
            for k in range(8):
                a = k * math.pi / 4
                B.beam((-.1, s * .63, .50), (-.1 + .45 * math.cos(a), s * .63, .50 + .45 * math.sin(a)), .035, .035, tile="wood", bevel=0)
    for k, row in enumerate((5, 4, 3)):
        for i in range(row):
            C.frustum(B, "wood", P(-7.9 + (i + k / 2) * .30, .15 + k * .26, 4.25), P(-7.9 + (i + k / 2) * .30, .15 + k * .26, 5.2), .145, .145, n=8, ref=.8, smooth=True)
    for i in range(70):                                                     # grass along the foot of the walls
        e = hash1(i, 61)
        side = i % 4
        x, z = ((-9.3 - .5 * hash1(i, 2), -8 + 12 * e), (-14.3 - .3 * hash1(i, 3), -13 + 28 * e), (14.2 + .4 * hash1(i, 4), -13 + 28 * e), (-8.5 + 15 * e, 4.35 + .4 * hash1(i, 5)))[side]
        if not (side == 3 and abs(x + 3.5) < 1.2):
            R.tuft(B, x, 0, z, s=.35 + .5 * hash1(i, 7))
    leaves(B, -3.5, 5.6, 1.7, 46, seed=3)


def house(B, I):
    """The outsides in B, the inner rims in I."""
    f = -.9
    gab = lambda a, b: (EAVE, RIDGE)                                                                                    # noqa: E731
    wall(B, "stone", (X0, Z1), (X1, Z1), f, EAVE, "s", ref=REF, holes=[hole(X0, -3.5, 1.6, f, 2.9), hole(X0, -6.2, 1.2, 1.5, 4.4), hole(X0, -.8, 1.2, 1.5, 4.4), hole(X0, 4.3, 1.3, 1.2, 3.1), hole(X0, 4.3, 1.4, 5.1, 7.1)])
    wall(B, "stone", (X0, Z0), (WX0, Z0), f, EAVE, "n", ref=REF, holes=[hole(X0, -6.0, 1.1, 1.4, 3.9), hole(X0, -1.6, 1.1, 1.4, 3.9)])
    wall(B, "stone", (X0, Z0), (X0, Z1), f, EAVE, "w", ref=REF, holes=[hole(Z0, -5.7, 1.1, 1.4, 3.9)], roof=gab(0, 0))
    wall(B, "stone", (X1, Z0), (X1, Z1), f, EAVE, "e", ref=REF, holes=[hole(Z0, -.3, 1.0, 5.1, 7.0), hole(Z0, -6.6, 1.3, 2.0, 5.2)], roof=gab(0, 0))
    wall(B, "stone", (WX0, WING), (X1, WING), f, EAVE, "n", ref=REF, holes=[hole(WX0, 3.3, 1.3, 1.8, 5.6), hole(WX0, 6.5, 1.3, 1.8, 5.6)], roof=(EAVE, EAVE + 4 * .78))
    wall(B, "stone", (WX0, WING), (WX0, Z0), f, EAVE, "w", ref=REF)
    wall(B, "stone", (X1, WING), (X1, Z0), f, EAVE, "e", ref=REF)
    through(B, I, -3.5, Z1, "s", 1.6, 0, 2.1, 2.9, kind="round", rim=.34, bars=False)
    for x in (-6.2, -.8):
        through(B, I, x, Z1, "s", 1.2, 1.5, 3.4, 4.4)
    through(B, I, 4.3, Z1, "s", 1.3, 1.2, 2.2, 3.1)
    through(B, I, 4.3, Z1, "s", 1.4, 5.1, 6.1, 7.1)
    for x in (-6.0, -1.6):
        through(B, I, x, Z0, "n", 1.1, 1.4, 3.0, 3.9)
    through(B, I, X0, -5.7, "w", 1.1, 1.4, 3.0, 3.9)
    through(B, I, X1, -.3, "e", 1.0, 5.1, 6.2, 7.0)
    through(B, I, X1, -6.6, "e", 1.3, 2.0, 4.2, 5.2)
    for x in (3.3, 6.5):
        through(B, I, x, WING, "n", 1.3, 1.8, 4.5, 5.6)
    for a, b, c, d in ((X0 - .22, X0 + .05, Z0, Z1), (X1 - .05, X1 + .22, WING, 2.6), (X0 - .22, WX0, Z0 - .22, Z0 + .05), (WX0 - .22, WX0 + .05, WING, Z0), (WX0 - .22, X1 + .22, WING - .22, WING + .05), (X0 - .22, -4.7, Z1 - .05, Z1 + .22), (-2.3, 7.8, Z1 - .05, Z1 + .22)):
        Q.course(B, "stone", a, b, f, .42, c, d, bevel=.09, ref=REF)
    for a, b in ((X0, X1),):
        Q.course(B, "stone", a, b, EAVE - .24, EAVE, Z1 - .02, Z1 + .12, each=1.5, bevel=.02, ref=REF)
    box(B, "dress", -4.5, -2.5, -.3, .0, 3.9, 4.75, bevel=.04, ref=2.2)                                        # the doorstep, hollowed by feet
    plank_leaf(I, (-4.25, 2.98), math.radians(146), 1.5, 2.8, "red")
    for x in (-8.75, 1.4):                                                    # buttresses
        for h, d in ((3.0, .95), (5.4, .6)):
            Q.course(B, "stone", x - .38, x + .38, f, h, Z1 - .02, Z1 + d, each=2.5, bevel=.05, ref=REF)
    roofs(B)
    tower(B)
    # the hall's chimney on the west gable and the kitchen's on the back
    for x0, x1, z0, z1, top in ((X0 - .85, X0 + .05, -.7, .9, 13.9), (7.0, 8.1, -3.3, -2.1, 14.2)):
        Q.course(B, "stone", x0, x1, 0 if x0 < 0 else 10.5, top, z0, z1, each=2.9, bevel=.05, ref=REF)
        box(B, "stone", x0 - .12, x1 + .12, top - .1, top + .24, z0 - .12, z1 + .12, bevel=.05, ref=REF)
        K.round_wall(B, "clay", ((x0 + x1) / 2, -(z0 + z1) / 2), [(.27, top + .24), (.22, top + .8), (.27, top + .84), (.27, top + 1.0), (.18, top + 1.0), (.16, top + .6)], n=12, smooth=False)
        K.disc(B, "sw0", ((x0 + x1) / 2, -(z0 + z1) / 2), .18, top + .75, n=10)
    R.ivy(B, (-8.2, Z1 + .03), (-4.6, Z1 + .03), (0, 1), -.2, lambda t: 6.4 - 4.2 * t, n=760, seed=21)
    R.ivy(B, (-.1, Z1 + .03), (3.6, Z1 + .03), (0, 1), -.2, lambda t: 1.4 + 4.6 * t, n=620, seed=22)
    R.ivy(B, (X0 - .03, -8.6), (X0 - .03, -1.2), (-1, 0), -.2, lambda t: 5.6 - 3.4 * t, n=1200, seed=23)
    R.ivy(B, (1.2, WING - .03), (8.6, WING - .03), (0, -1), -.2, lambda t: 2.0 + 4.2 * abs(math.sin(t * 4 + .6)), n=1100, seed=24)
    R.ivy(B, (X1 + .03, -11.6), (X1 + .03, 1.4), (1, 0), -.2, lambda t: 1.6 + 3.6 * abs(math.sin(t * 6)), n=1300, seed=25)


def roofs(B):
    pitch = (RIDGE - EAVE) / (Z1 - MID)
    def one(axis, a0, a1, mid, hw, cut=None):
        over = .42
        ze, T = EAVE - over * pitch, Matrix.Translation(P(0, 0, mid)) if axis == "x" else Matrix.Translation(P(mid, 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
        with K.placed(B, T):
            for s in (-1, 1):
                C.slab_slope(B, "slate", s, a0, a1, hw + over, ze, pitch, .14, ref=3.4, row=1 / 16, du=1.7, dv=1.7)
                B.box("beam", ((a0 + a1) / 2, s * (hw + over - .08), ze - .02), (a1 - a0 - .1, .10, .18), orient="long", ref=1.8)
            top = EAVE + hw * pitch + .14 * math.sqrt(1 + pitch ** 2)
            n = max(3, round((a1 - a0) / 1.1))
            for i in range(n):
                xa, xb = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
                C.frustum(B, "ridge", (xa, 0, top - .05), (xb + .03, 0, top - .05), .19, .215, n=6, caps=(False, False), ref=.9, smooth=True)
    one("x", X0 - .2, X1 + .2, MID, Z1 - MID)
    one("z", WING - .2, -4.0, (WX0 + X1) / 2, (X1 - WX0) / 2)


def tower(B):
    """The clock tower, and a clock that stopped at five to four."""
    x, z, r = TOWER
    c, n = (x, -z), 30
    K.round_wall(B, "stone", c, [(r + .28, -.9), (r + .28, .3), (r, .75)], n=n, ref=REF, smooth=False)
    K.round_wall(B, "stone", c, [(r, .75), (r, 12.6)], n=n, ref=REF, dv=2.0)
    K.round_wall(B, "stone", c, [(r, 8.3), (r + .1, 8.35), (r + .1, 8.55), (r, 8.6)], n=n, ref=REF, smooth=False)
    Q.corbels(B, "stone", x, z, r - .05, r + .32, 13.0, n=18, h=.5)
    K.round_wall(B, "sw0", c, [(r, 12.5), (r + .3, 13.0)], n=n, smooth=False)
    K.round_wall(B, "stone", c, [(r + .32, 13.0), (r + .32, 13.5), (r, 13.55)], n=n, ref=REF, smooth=False)
    K.round_wall(B, "slate", c, [(r + .52, 13.38), (r * .52, 16.5), (.05, 20.0)], n=n, ref=3.4, dv=1.7)
    K.round_wall(B, "wood", c, [(r, 13.42), (r + .52, 13.38)], n=n, ref=1.5, smooth=False)
    C.frustum(B, "ridge", P(x, 19.6, z), P(x, 20.1, z), .26, .09, n=8, ref=.9)
    oi.rod(B, "sw1", P(x, 20, z), P(x, 21.7, z), .035, n=6)
    G.gear(B, "gold", Matrix.Translation(P(x, 21.15, z + .03)), 16, .05, thick=.05, spokes=4)                     # a gear for a weathercock
    f = Q.at(x, 10.4, z + r + .06, "s")
    with K.placed(B, f):
        C.frustum(B, "stone", (0, .5, 0), (0, -.10, 0), 1.36, 1.28, n=32, ref=2.4)
        ring = [(1.10 * math.cos(2 * math.pi * i / 32), 1.10 * math.sin(2 * math.pi * i / 32)) for i in range(32)]
        vs = [B.bm.verts.new((a, -.125, b)) for a, b in ring]
        fc = B.quad(vs, (0, -1, 0))
        u0, v0, u1, v1 = bh.tile_uv_rect("dial")
        fc[B.kind] = bh.KIND["dial"]
        for l in fc.loops:
            l[B.uv].uv = (u0 + (l.vert.co.x / 2.2 + .5) * (u1 - u0), v0 + (l.vert.co.z / 2.2 + .5) * (v1 - v0))
        oi.torus(B, "gold", (0, -.12, 0), (0, 1, 0), 1.13, .05, n=32, m=6)
        for a, L, w in ((360 * 3.916 / 12, .58, .085), (360 * 55 / 60, .88, .06)):
            t = math.radians(90 - a)
            B.beam((-.14 * math.cos(t), -.16, -.14 * math.sin(t)), (L * math.cos(t), -.16, L * math.sin(t)), w, .02, tile="sw1", bevel=0)
        C.frustum(B, "sw1", (0, -.12, 0), (0, -.2, 0), .07, .06, n=10)
    for y, deg in ((3.2, -60), (6.4, -95), (3.4, 15), (7.0, 10), (10.3, 20)):
        d = math.radians(deg)
        with K.placed(B, K.facing(Vector((c[0] + (r - .03) * math.cos(d), c[1] + (r - .03) * math.sin(d), y)), deg)):
            B.box("sw0", (0, 0, .6), (.2, .1, 1.2))
            for s in (-1, 1):
                B.box("stone", (s * .23, .02, .6), (.26, .16, 1.45), ref=2.4)
            for h in (-.08, 1.28):
                B.box("stone", (0, .02, h), (.72, .16, .18), ref=2.4)
    for i in range(1100):                                                    # ivy round its foot, going up the sunny side
        a = math.radians(-150 + 190 * hash1(i, 71))
        y = (1.4 + 5.2 * max(0, math.cos(a + .6)) ** 2) * hash1(i, 72) ** 1.3
        s, q = .19 + .15 * hash1(i, 73), r + .05 + .09 * hash1(i, 74) + (.28 if y < .6 else 0)
        o = Vector((math.cos(a), math.sin(a), 0))
        m = Vector((c[0], c[1], y)) + o * q
        up = (Vector((0, 0, 1)) + o * .3 + o.cross(Vector((0, 0, 1))) * (hash1(i, 75) - .5) * 1.4).normalized()
        side = up.cross(o).normalized()
        ps = [m - up * s * .6, m + side * s * .5, m + up * s * .6, m - side * s * .5]
        fc = B.quad([B.bm.verts.new(p) for p in ps], o)
        B.assign([fc], ("sw2", "sw2", "sw3", "sw3", "sw4")[int(hash1(i, 76) * 5)])


# ------------------------------------------------------------------ indoors
def rooms(I, marks):
    x0, x1, z0, z1 = ROOMS["hall"][:4]
    BI.shell(I, x0, x1, z0, z1, 0, 5.6, {"s": [(-3.5, 1.6, 0, 2.9), (-6.2, 1.2, 1.5, 4.4), (-.8, 1.2, 1.5, 4.4)], "e": [(1.6, 1.2, 0, 2.3)], "n": [(-6.6, 1.2, 0, 2.3)]})
    BI.beams(I, "x", x0, x1, z0, z1, 5.6, 3, joists=12)
    kx0, kx1, kz0, kz1 = ROOMS["kitchen"][:4]
    BI.shell(I, kx0, kx1, kz0, kz1, 0, UP - .08, {"s": [(4.3, 1.3, 1.2, 3.1)], "w": [(1.6, 1.2, 0, 2.3)]})
    BI.shell(I, kx0, kx1, kz0, kz1, UP, 7.5, {"s": [(4.3, 1.4, 5.1, 7.1)], "e": [(-.3, 1.0, 5.1, 7.0)]}, floor=None)
    BI.beams(I, "x", kx0, kx1, kz0, kz1, 7.5, 2, joists=7)
    gx0, gx1, gz0, gz1 = ROOMS["gallery"][:4]
    BI.shell(I, gx0, gx1, gz0, gz1, 0, 4.4, {"n": [(-6.0, 1.1, 1.4, 3.9), (-1.6, 1.1, 1.4, 3.9)], "w": [(-5.7, 1.1, 1.4, 3.9)], "s": [(-6.6, 1.2, 0, 2.3)], "e": [(DOOR[2], 1.3, 0, 2.3)]})
    BI.beams(I, "z", gx0, gx1, gz0, gz1, 4.4, 5, joists=0)
    wx0, wx1, wz0, wz1 = ROOMS["workshop"][:4]
    BI.shell(I, wx0, wx1, wz0, wz1, 0, 6.8, {"n": [(3.3, 1.3, 1.8, 5.6), (6.5, 1.3, 1.8, 5.6)], "e": [(-6.6, 1.3, 2.0, 5.2)], "w": [(DOOR[2], 1.3, 0, 2.3)]}, floor="planks")
    BI.beams(I, "x", wx0, wx1, wz0, wz1, 6.8, 4, joists=7)
    # the two doorways and the round way into the workshop, through the .8 m walls
    for x, z, look, w, h in ((1.0, 1.6, "w", 1.2, 2.3), (-6.6, -2.6, "s", 1.2, 2.3), (1.0, DOOR[2], "w", 1.3, 2.3)):
        s = {"s": (0, -1), "w": (1, 0)}[look]
        with K.placed(I, Q.at(x, 0, z, look)):
            Q.opening(I, w, 0, h - w / 2, h, .8, kind="round", rim=.22)
            R.soffit(I, w, h - w / 2, .8)
        with K.placed(I, Q.at(x + s[0] * .8, 0, z + s[1] * .8, {"s": "n", "w": "e"}[look])):
            Q.opening(I, w, 0, h - w / 2, h, .02, kind="round", rim=.2, floor=False)
    hall(I, marks)
    kitchen(I, marks)
    bedchamber(I, marks)


def hall(I, marks):
    """Supper for five, and nobody came."""
    BI.fireplace(I, [], "x", -8, 0, .2, "e", w=1.9, h=1.4, top=5.5)
    marks.append(("glim_hall_0", tuple(P(-6.2, 2.9, 2.2))))
    marks.append(("glim_hall_1", tuple(P(-.8, 2.9, 2.2))))
    tx0, tx1, tz0, tz1 = -5.7, -1.2, -.75, .45
    BI.table(I, tx0, tx1, tz0, tz1, 0, h=.78, legs=3)
    box(I, "linen", tx0 - .02, tx1 + .02, .782, .790, -.38, .08, ref=1.2)                                     # a runner, hanging over both ends
    for x in (tx0 - .025, tx1 + .025):
        quad(I, "linen", [(x, .48, -.38), (x, .48, .08), (x, .788, .08), (x, .788, -.38)], (-1 if x < -3 else 1, 0, 0), ref=1.2)
    for i, (x, z) in enumerate(((-4.9, -.56), (-3.45, -.56), (-2.0, -.56), (-4.2, .26), (-2.7, .26))):
        plate(I, x, .782, z)
        cup(I, x + .22, .782, z + (.06 if z < 0 else -.06))
        for s in (-.17, .17):
            I.box("steel", P(x + s, .788, z), (.014, .17, .006))
        if i != 3:
            BI.chair(I, x, 0, z + (-.52 if z < 0 else .62), "s" if z < 0 else "n")
    BI.chair(I, -4.05, 0, 1.45, "w")                                                                          # somebody got up
    for x in (-4.3, -3.4, -2.5):
        C.frustum(I, "gold", P(x, .79, -.15), P(x, .81, -.15), .07, .06, n=10, ref=.4)
        taper(I, x, .81, -.15, .10 + .09 * hash1(x))
    with K.placed(I, Matrix.Translation(P(-3.0, .79, -.15))):                                                 # bread, hard as the table
        C.sphere(I, "barrel", (0, 0, .06), (.17, .10, .07), seg=12, rings=7, ref=.5)
    with K.placed(I, Q.at(-2.6, 2.0, -2.57, "s")):                                                            # the house's banner, faded
        I.box("beam", (0, -.06, 2.2), (1.5, .06, .06), orient="long", ref=1.0)
        oi.pic(I, "banner", [(-.62, -.07, 0), (.62, -.07, 0), (.62, -.07, 2.2), (-.62, -.07, 2.2)], (0, -1, 0))
    BI.chest(I, -.1, 0, -2.2, "s", w=1.1, d=.5, h=.42)
    for i, x in enumerate((-7.7, -7.45)):
        BI.barrel(I, x + .1 * i, 0, 2.4 - .65 * i, r=.28, h=.78)
    leaves(I, -3.5, 1.9, 1.3, 60, seed=8)
    R.ivy(I, (-7.0, 2.97), (-5.3, 2.97), (0, -1), 1.2, lambda t: 2.9 * (1 - abs(t - .5) * 1.3), n=300, seed=31)          # the ivy has found the window
    for i in range(5):                                                                                        # and has started across the floor
        p = P(-6.4 + .2 * i, 1.5, 2.95)
        for k in range(5):
            q = p + Vector(((hash1(i, k) - .5) * .3, (.05 + .16 * k) * (.5 if k < 3 else 1.4), -.3 if k < 4 else -.12))
            q.z = max(q.z, .03)
            I.beam(p, q, .02, .02, tile="beam", bevel=0)
            p = q


def kitchen(I, marks):
    marks.append(("glim_kitchen_0", tuple(P(4.3, 2.3, 2.2))))
    BI.fireplace(I, [], "x", 4.3, 0, -2.6, "s", w=1.9, h=1.45, top=UP - .1, foot=.9)
    Q.stair(I, "dress", "z", 2.5, -1.7, 6.9, 8.0, 0, UP, 19, side="stone", ref=2.2)
    holes = (6.8, 8.0, -1.7, 3.0)                                                                             # the stair's well in the boards
    for a, b, c, d in ((1.8, 6.8, -2.6, 3.0), (6.8, 8.0, -2.6, -1.7)):
        n = round((d - c) / .34)
        for i in range(n):
            e, f = c + (d - c) * i / n, c + (d - c) * (i + 1) / n
            box(I, "planks", a, b, UP - .08, UP, e + .006, f - .006, orient="long", ref=2.0)
    for z in (-2.3, -1.2, -.1, 1.0, 2.1):
        box(I, "beam", 1.8, 8.0 if z < -1.8 else 6.85, UP - .34, UP - .08, z - .12, z + .12, orient="long", ref=1.8)
    Q.course(I, "beam", 6.74, 6.94, UP - .36, UP - .08, -1.7, 3.0, each=3, ref=1.8)
    BI.table(I, 3.0, 5.2, .1, 1.1, 0, h=.80)
    BI.pot(I, 3.4, .80, .5, .7)
    for i in range(3):
        BI.pot(I, 2.15, 0, -2.2 + .55 * i, 1.1 - .2 * i)
    with K.placed(I, Matrix.Translation(P(4.4, .80, .62))):
        K.round_wall(I, "clay", (0, 0), [(.10, 0), (.21, .11), (.20, .11), (.09, .02)], n=14, ref=.6, dv=1)
    I.box("steel", P(4.95, .81, .75), (.24, .05, .012), rotm=Matrix.Rotation(.6, 3, "Z"))
    BI.stool(I, 3.6, 0, 1.6)
    BI.barrel(I, 2.3, 0, 2.5)
    BI.sack(I, 5.6, 0, 2.55)
    BI.sack(I, 6.1, 0, 2.3, .9)
    box(I, "sw1", 5.65, 6.75, 2.5, 2.55, -2.52, -2.46)                                                        # a rail of pans, and one thing that is not a pan
    for i, r in enumerate((.17, .14)):
        with K.placed(I, Q.at(5.85 + .32 * i, 2.5, -2.50, "s")):
            I.beam((0, -.03, 0), (0, -.03, -.22), .025, .01, tile="sw1", bevel=0)
            C.frustum(I, "gold" if i == 1 else "steel", (0, 0, -.22 - r), (0, -.07, -.22 - r), r, r * 1.06, n=16, ref=.5)
    for i in range(4):                                                                                        # bunches of herbs, long since dry
        x = 2.5 + .45 * i
        C.frustum(I, "straw", P(x, 3.72, -1.2), P(x, 3.35, -1.2), .03, .09, n=7, ref=.5)
    leaves(I, 2.9, 1.8, .9, 16, seed=12)


def bedchamber(I, marks):
    y = UP
    marks.append(("glim_bedchamber_0", tuple(P(4.3, y + 1.9, 2.2))))
    bed(I, 2.1, 3.2, -2.5, -.4, y, "red")
    bed(I, 3.9, 5.0, -2.5, -.4, y, "red")
    box(I, "wood", 3.34, 3.76, y, y + .55, -2.5, -2.15, ref=1.2, bevel=.01)                                     # a stand between them, with a candle
    C.frustum(I, "gold", P(3.55, y + .55, -2.33), P(3.55, y + .57, -2.33), .07, .06, n=10, ref=.4)
    taper(I, 3.55, y + .57, -2.33, .09)
    for x in (2.65, 4.45):                                                                                    # slippers, side by side
        for s in (-.07, .07):
            C.sphere(I, "red", P(x + s, y + .035, -.16), (.045, .12, .04), seg=8, rings=5, ref=.4)
    oi.pic(I, "linen", [tuple(P(2.5, y + .012, 1.9)), tuple(P(5.6, y + .012, 1.9)), tuple(P(5.6, y + .012, .2)), tuple(P(2.5, y + .012, .2))], (0, 0, 1))
    BI.chest(I, 2.15, y, 1.6, "e", w=1.1, d=.5, h=.42)
    box(I, "wood", 5.9, 6.7, y, y + 1.9, -2.55, -2.05, ref=1.4, bevel=.02)                                      # a wardrobe
    box(I, "beam", 5.84, 6.76, y + 1.9, y + 2.0, -2.58, -2.0, ref=1.4)
    box(I, "sw0", 6.295, 6.305, y + .1, y + 1.8, -2.052, -2.044)
    BI.table(I, 3.7, 4.9, 2.25, 2.85, y, h=.74)
    BI.chair(I, 4.3, y, 1.85, "s")
    for a, b, c, d in ((6.76, 6.86, -1.7, 3.0),):                                                             # a rail round the well of the stair
        box(I, "wood", a, b, y + .88, y + .96, c, d, orient="long", ref=1.4)
        for i in range(10):
            z = c + (d - c) * (i + .5) / 10
            box(I, "wood", a + .02, b - .02, y, y + .88, z - .03, z + .03, orient="long_v", ref=1.2)
    R.ivy(I, (3.6, 2.97), (5.0, 2.97), (0, -1), y + .7, lambda t: 2.3 * (1 - abs(t - .5)), n=150, seed=33)


def gallery(I, marks, parts):
    marks.append(("glim_gallery_0", tuple(P(-6.0, 2.6, -7.2))))
    marks.append(("glim_gallery_1", tuple(P(-1.6, 2.6, -7.2))))
    # the end of a roof beam, down across the way, each end on a heap of what fell with it
    R.rubble(I, -3.0, -3.85, .55, 12, y=0, big=.34, up=.35)
    R.rubble(I, -3.05, -7.6, .55, 12, y=0, big=.34, up=.35)
    Bm = W.Builder()
    R.log(Bm, (-3.0, .62, -3.55), (-3.0, .62, -7.85), .34)
    for i in range(3):
        Bm.beam(P(-3.0, .62, -4.3 - 1.3 * i), P(-2.72 - .1 * (i % 2), .86, -4.5 - 1.3 * i), .05, .05, tile="sw1", bevel=0)
    parts["beam"] = (Bm, (0, 0, 0))
    Pr = W.Builder()                                                                                          # what it rests on, once it is up
    for i in range(11):                                                                                       # a crib: short timbers laid crossways, one pair at each lift
        for q in (-.24, .24):
            c, L = P(-3.0 + (q if i % 2 else 0), .10 + .198 * i, -7.5 + (0 if i % 2 else q)), .78 + .10 * hash1(i, q)
            Pr.box("beam" if hash1(i, q, 3) < .5 else "wood", c, (.17, L, .195) if i % 2 else (L, .17, .195), rotm=Matrix.Rotation((hash1(i, q, 2) - .5) * .12, 3, "Z"), bevel=.012, orient="long", ref=1.4)
    parts["prop"] = (Pr, (0, 0, 0))
    Po = W.Builder()                                                                                          # the pole, and the stone it turns on
    with K.placed(Po, Matrix.Translation(P(-3.2, 0, -7.2)) @ Matrix.Rotation(0, 4, "Z")):
        C.frustum(Po, "wood", (.2, 0, .46), (-3.0, 0, .98), .06, .045, n=9, ref=1.0, smooth=True)
    Po.box("dress", P(-3.55, .24, -7.2), (.34, .46, .48), rotm=Matrix.Rotation(.1, 3, "Z"), bevel=.05, edges="all", ref=2.2)
    parts["pole"] = (Po, (0, 0, 0))
    for x in (-7.5,):
        BI.bench(I, x - .2, x + .2, -7.4, -5.9)
    with K.placed(I, Q.at(-3.6, 1.5, -3.43, "n")):
        I.box("beam", (0, -.05, 1.9), (1.3, .05, .05), orient="long", ref=1.0)
        oi.pic(I, "banner", [(-.5, -.06, 0), (.5, -.06, 0), (.5, -.06, 1.88), (-.5, -.06, 1.88)], (0, -1, 0))
    leaves(I, -6.0, -7.4, .9, 26, seed=14)
    R.ivy(I, (-6.9, -7.97), (-5.1, -7.97), (0, 1), 1.0, lambda t: 2.6 * (1 - abs(t - .5)), n=220, seed=34)
    # the gear door: a great wheel of oak and iron in a stone channel
    x, yc, zc, r, _ = DOOR
    Dn = W.Builder()
    at = Q.at(x - .07, yc, zc, "w")
    with K.placed(Dn, at):
        n = 40
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            for q0, q1, t, d in ((0, .72, "wood", .14), (.72, .80, "sw1", .16), (.80, r - .12, "wood", .14), (r - .12, r - .04, "sw1", .17)):
                ps = [(q0 * math.cos(a), -d, q0 * math.sin(a)), (q1 * math.cos(a), -d, q1 * math.sin(a)), (q1 * math.cos(b), -d, q1 * math.sin(b)), (q0 * math.cos(b), -d, q0 * math.sin(b))]
                f = Dn.quad([Dn.bm.verts.new(p) for p in (ps if q0 else ps[1:3] + [ps[0]])], (0, -1, 0))
                Dn.assign([f], t, ref=1.3, orient="long_v" if t == "wood" else None)
        for i in range(8):
            a = 2 * math.pi * i / 8
            Dn.beam((.26 * math.cos(a), -.15, .26 * math.sin(a)), ((r - .1) * math.cos(a), -.15, (r - .1) * math.sin(a)), .05, .05, tile="sw1", bevel=0)
            C.frustum(Dn, "gold", (.76 * math.cos(a + .39), -.15, .76 * math.sin(a + .39)), (.76 * math.cos(a + .39), -.19, .76 * math.sin(a + .39)), .04, .03, n=8, ref=.3)
    G.gear(Dn, "steel", at, 40, r / 20, thick=.13, spokes=0, hub=.3, back=False, pin=False)
    G.gear(Dn, "gold", at @ Matrix.Translation((0, -.14, 0)), 16, .03, thick=.06, spokes=0)
    parts["door"] = (Dn, (0, 0, 0))
    Q.course(I, "stone", x - .36, x + .02, 0, .10, zc - r - DOOR[4] - .1, zc + r + .1, each=1.1, bevel=.02, ref=REF)           # the channel it rolls in
    box(I, "stone", x - .36, x + .02, .0, .55, zc + r + .1, zc + r + .42, bevel=.03, ref=REF)                                 # and the stop at its south end
    box(I, "sw1", x - .30, x - .02, 2.48, 2.56, zc - r - DOOR[4], zc + r)
    # the board of gears, on the wall beside it (it looks north): every place on it is data/clockwork.json's, counted in teeth
    cx, cy = -.95, 1.35
    GD = CLOCK["gears"]
    gearplate(I, Q.at(cx, cy - .11, -3.4, "n"), 2.62, 1.92)
    face = Q.at(cx, cy, -3.47, "n")                                                                           # here x runs west
    px = lambda q: -.68 + M * q[0]                                                                            # noqa: E731
    pz = lambda q: -.12 + M * q[1]                                                                            # noqa: E731
    hub = face @ Matrix.Translation((px(GD["wheel"]["at"]), 0, pz(GD["wheel"]["at"])))
    for T, tile in ((8, "steel"), (12, "steel"), (16, "gold"), (20, "steel"), (24, "gold")):                  # one of each, all where the great wheel is: the page lends them out
        B = W.Builder()
        G.gear(B, tile, hub, T, M, thick=.05, spokes=4 if T < 20 else 5 if T == 20 else 6)
        parts[f"g{T}"] = (B, (0, 0, 0))
    k = GD["handle"]["at"]
    H = W.Builder()
    with K.placed(H, face @ Matrix.Translation((px(k), 0, pz(k)))):
        C.frustum(H, "sw1", (0, .02, 0), (0, -.13, 0), .036, .032, n=10)
        H.beam((0, -.11, 0), (.20, -.11, .09), .05, .03, tile="sw1", bevel=0)
        C.frustum(H, "wood", (.20, -.11, .09), (.20, -.24, .09), .028, .032, n=8, ref=.4)
    parts["handle"] = (H, (0, 0, 0))
    with K.placed(I, face):
        for q in [GD["wheel"]["at"], *GD["posts"].values()]:
            C.frustum(I, "sw1", (px(q), .02, pz(q)), (px(q), -.07, pz(q)), .03, .024, n=10)
        for q, T in ((GD["posts"]["A"], 8), (GD["posts"]["B"], 16)):                                          # rings the old gears have rubbed on the oak
            oi.torus(I, "dress", (px(q), -.061, pz(q)), (0, 1, 0), M * T / 2, .004, n=40, m=4)
    oi.rod(I, "sw1", P(cx + .68, cy - .12 + .36, -3.5), P(.72, 2.5, -3.85), .016, n=6)                        # the chain up to the door's rail


def finds(parts):
    """The gears somebody tidy put away in the other rooms, each a part of its own: taken, it is gone."""
    f8, f12, f16, f20 = (W.Builder() for _ in range(4))
    G.gear(f8, "steel", Q.at(6.49, 2.5 - .22 - M * 4 - .04, -2.46, "s"), 8, M, thick=.045, phase=.2, pin=False)
    with K.placed(f8, Q.at(6.49, 2.5, -2.50, "s")):
        f8.beam((0, -.03, 0), (0, -.03, -.24), .025, .01, tile="sw1", bevel=0)
    G.gear(f12, "steel", Matrix.Translation(P(-3.9, .79, -.15)) @ Matrix.Rotation(-math.pi / 2, 4, "X"), 12, M, thick=.05, pin=False)
    G.gear(f16, "gold", Matrix.Translation(P(-7.5, .46, -6.6)) @ Matrix.Rotation(-math.pi / 2, 4, "X"), 16, M, thick=.05, pin=False)
    G.gear(f20, "steel", Q.at(1.84, UP + 1.45, 1.6, "e"), 20, M, thick=.05, pin=False)
    J = W.Builder()
    BI.pot(J, -3.9, .79 + .077, -.15, .5)
    for n, B in (("find_g8", f8), ("find_g12", f12), ("find_g16", f16), ("find_g20", f20), ("jug", J)):
        parts[n] = (B, (0, 0, 0))


def workshop(I, marks, parts):
    marks.append(("glim_workshop_0", tuple(P(3.3, 3.6, -10.2))))
    marks.append(("glim_workshop_1", tuple(P(6.5, 3.6, -10.2))))
    marks.append(("glim_workshop_2", tuple(P(7.2, 3.4, -6.6))))
    # the long bench under the north windows, and what was on it that day
    BI.table(I, 2.3, 7.6, -10.9, -10.0, 0, h=.90, legs=4, top=.09)
    by = .90
    for i, (x, T, m, a) in enumerate(((2.75, 20, .020, .3), (3.1, 12, .020, 1.2), (3.02, 8, .020, 0), (4.9, 16, .018, .8))):       # gears laid flat
        G.gear(I, "gold" if i % 2 else "steel", Matrix.Translation(P(x, by + .002 + (.032 if i == 2 else 0), -10.35 + .1 * (i % 2))) @ Matrix.Rotation(-math.pi / 2, 4, "X"), T, m, thick=.028, phase=a)
    with K.placed(I, Matrix.Translation(P(3.95, by + .005, -10.42)) @ Matrix.Rotation(.12, 4, "Z")):                             # the drawing with a corner gone
        u = bh.tile_uv_rect("drawing")
        w, h = .46, .46
        pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h * .10), (w * .36, h * .16), (w * .30, h * .30), (w * .16, h * .34), (w * .12, h / 2), (-w / 2, h / 2)]
        f = I.quad([I.bm.verts.new((a, b, 0)) for a, b in pts], (0, 0, 1))
        f[I.kind] = bh.KIND["drawing"]
        for l in f.loops:
            l[I.uv].uv = (u[0] + (l.vert.co.x / w + .5) * (u[2] - u[0]), u[1] + (l.vert.co.y / h + .5) * (u[3] - u[1]))
    for x, s in ((4.35, .03), (4.42, .028)):
        C.frustum(I, "sw0", P(x, by, -10.7), P(x, by + .07, -10.7), s, s * .7, n=8)
    I.beam(P(4.35, by + .05, -10.7), P(4.27, by + .30, -10.75), .03, .004, tile="linen", bevel=0)
    for i in range(4):                                                                                        # tools in a row
        x = 5.35 + .17 * i
        C.frustum(I, "wood", P(x, by + .018, -10.15), P(x, by + .018, -10.30), .016, .014, n=7, ref=.4)
        I.beam(P(x, by + .018, -10.30), P(x, by + .018, -10.48), .012 + .008 * (i % 2), .006, tile="steel", bevel=0)
    # the one small clock that is still going, on the bench's east end
    cx, cz = 6.85, -10.55
    box(I, "wood", cx - .17, cx + .17, by, by + .06, cz - .10, cz + .10, bevel=.01, ref=1.0)
    for s in (-1, 1):
        box(I, "wood", cx + s * .14 - .02, cx + s * .14 + .02, by + .06, by + .46, cz - .08, cz + .08, orient="long_v", ref=1.0)
    box(I, "wood", cx - .18, cx + .18, by + .46, by + .50, cz - .10, cz + .10, bevel=.01, ref=1.0)
    with K.placed(I, Q.at(cx, by + .36, cz + .085, "s")):
        C.frustum(I, "gold", (0, .03, 0), (0, 0, 0), .125, .125, n=24, ref=.4)
        oi.pic(I, "dial", [(-.088, -.004, -.088), (.088, -.004, -.088), (.088, -.004, .088), (-.088, -.004, .088)], (0, -1, 0), box=(.1, .1, .9, .9))
        I.beam((0, -.008, 0), (.045, -.008, .03), .008, .003, tile="sw0", bevel=0)
        I.beam((0, -.009, 0), (-.02, -.009, .075), .006, .003, tile="sw0", bevel=0)
    Tk = W.Builder()                                                                                          # its pendulum, hung at (cx, by + .30)
    oi.rod(Tk, "gold", P(cx, by + .30, cz + .02), P(cx, by + .10, cz + .02), .004, n=6)
    with K.placed(Tk, Q.at(cx, by + .11, cz + .03, "s")):
        C.frustum(Tk, "gold", (0, .01, 0), (0, -.01, 0), .032, .032, n=14, ref=.3)
    parts["pendulum"] = (Tk, (0, 0, 0))
    # drawings pinned between the windows and on the east wall
    ALL, GEARS, LEVER, WING = (0, 0, 1, 1), (.04, .36, .64, .96), (.04, .04, .62, .33), (.60, .04, .96, .44)
    for x, y, z, look, s, part in ((4.9, 1.75, -10.97, "s", .8, ALL), (4.66, 2.62, -10.97, "s", .62, GEARS), (5.28, 2.72, -10.97, "s", .46, WING), (7.97, 1.75, -9.2, "w", .8, GEARS), (7.97, 1.45, -8.3, "w", .85, LEVER), (7.97, 1.8, -4.7, "w", .7, WING)):
        q = (part[3] - part[1]) / (part[2] - part[0])
        with K.placed(I, Q.at(x, y, z, look) @ Matrix.Rotation((hash1(x, y) - .5) * .12, 4, "Y")):
            oi.pic(I, "drawing", [(-s / 2, -.012, -s / 2 * q), (s / 2, -.012, -s / 2 * q), (s / 2, -.03, s / 2 * q), (-s / 2, -.03, s / 2 * q)], (0, -1, 0), box=part)
            for a in (-1, 1):
                oi.ball(I, "gold", (a * s * .45, -.03, s * .45 * q), .012, seg=6, rings=4)
    # the crane: a post, an arm that tips on it, a stone one end and a tray of weights the other
    px, pz, ph = 3.5, -8.3, 1.75
    box(I, "beam", px - .55, px + .55, 0, .14, pz - .12, pz + .12, orient="long", ref=1.4)
    box(I, "beam", px - .12, px + .12, 0, .14, pz - .55, pz + .55, orient="long", ref=1.4)
    for s in (-1, 1):
        box(I, "beam", px - .09, px + .09, .1, ph + .16, pz + s * .11 - .04, pz + s * .11 + .04, orient="long_v", ref=1.4)
        for q in (-1, 1):
            I.beam(P(px + q * .5, .14, pz + s * .11), P(px + q * .06, .95, pz + s * .11), .07, .05, tile="beam", bevel=0)
    with K.placed(I, Q.at(px, ph, pz, "s")):
        oi.rod(I, "sw1", (0, .2, 0), (0, -.2, 0), .03, n=8)
    Ar = W.Builder()
    box(Ar, "wood", px - 1.25, px + 1.25, ph - .05, ph + .07, pz - .055, pz + .055, orient="long", ref=1.4, bevel=.01)
    for i in range(-5, 6):
        if i:
            box(Ar, "sw1", px + i * .22 - .012, px + i * .22 + .012, ph + .07, ph + .10, pz - .06, pz + .06)
    parts["arm"] = (Ar, (0, 0, 0))
    for n, x, tile in (("pan_l", px - 1.1, "dress"), ("pan_r", px + 1.1, "steel")):
        L = W.Builder()
        oi.rod(L, "sw1", P(x, ph, pz), P(x, ph - .62, pz), .008, n=5)
        if n == "pan_l":
            L.box("dress", P(x, ph - .80, pz), (.36, .32, .36), bevel=.03, edges="all", ref=2.0)
        else:
            C.frustum(L, "steel", P(x, ph - .74, pz), P(x, ph - .70, pz), .16, .20, n=16, ref=.5)
            for k in range(4):
                a = k * math.pi / 2
                oi.rod(L, "sw1", P(x, ph - .55, pz), P(x + .18 * math.cos(a), ph - .70, pz + .18 * math.sin(a)), .005, n=4)
            for k in range(3):
                C.frustum(L, "gold", P(x - .07 + .07 * k, ph - .70, pz - .04 + .05 * (k % 2)), P(x - .07 + .07 * k, ph - .62, pz - .04 + .05 * (k % 2)), .038, .032, n=10, ref=.3)
        parts[n] = (L, (0, 0, 0))
    # the model windmill on its table, its works open at the front
    wx, wz, wy = 6.5, -7.7, .78
    BI.table(I, 5.7, 7.3, -8.2, -7.2, 0, h=wy, legs=2)
    with K.placed(I, Matrix.Translation(P(wx, wy, wz - .1))):
        K.round_wall(I, "wood", (0, 0), [(.24, 0), (.17, .78), (.20, .80)], n=8, ref=.9, dv=.5, smooth=False)
        K.round_wall(I, "red", (0, 0), [(.22, .78), (.14, .95), (.01, 1.02)], n=8, ref=.9, dv=.5, smooth=False)
    face = Q.at(wx, wy, wz + .17, "s")
    with K.placed(I, face):
        I.box("beam", (0, .02, .27), (.64, .03, .50), ref=1.0)
    mm = .018
    a, b = W.Builder(), W.Builder()
    G.gear(a, "gold", face @ Matrix.Translation((-.10, 0, .30)), 16, mm, thick=.02)
    G.gear(b, "steel", face @ Matrix.Translation((-.10 + mm * 12, 0, .30)), 8, mm, thick=.02, phase=math.pi / 8)
    parts["mill_a"], parts["mill_b"] = (a, (0, 0, 0)), (b, (0, 0, 0))
    S = W.Builder()
    hub = Q.at(wx, wy + .84, wz + .16, "s")
    with K.placed(S, hub):
        C.frustum(S, "beam", (0, .1, 0), (0, -.06, 0), .03, .035, n=8, ref=.4)
        for k in range(4):
            with K.placed(S, Matrix.Rotation(k * math.pi / 2 + .5, 4, "Y")):
                S.box("wood", (0, -.03, .26), (.022, .014, .52), orient="long_v", ref=.6)
                S.box("linen", (.055, -.026, .30), (.10, .004, .40), rotm=Matrix.Rotation(.12, 3, "Z"), ref=.6)
                for j in range(5):
                    S.box("wood", (.055, -.032, .12 + .09 * j), (.11, .006, .008))
    parts["sails"] = (S, (0, 0, 0))
    # things half built, under cloths and not
    for i, (x, z, sx, sz, h) in enumerate(((7.15, -5.7, .50, .42, 1.25), (2.45, -7.0, .34, .40, .95))):
        sheet(I, x, z, sx, sz, h, seed=i + 1)
    with K.placed(I, Matrix.Translation(P(4.9, 4.9, -7.0)) @ Matrix.Rotation(.35, 4, "Z")):                    # a wing big enough for a person, hung from the beams
        for s in (-1, 1):
            I.beam((0, 0, 0), (s * 1.5, .15, .22), .045, .045, tile="wood", bevel=0)
            I.beam((s * 1.5, .15, .22), (s * 2.5, .75, .05), .035, .035, tile="wood", bevel=0)
            for k in range(7):
                t = k / 6
                a = Vector((s * 2.5 * t, .75 * t * t, .22 * math.sin(t * 2.6)))
                I.beam(a, a + Vector((s * .15, 1.0 - .5 * t, -.08)), .02, .012, tile="wood", bevel=0)
            for t0, t1 in ((.05, .36), (.36, .68)):
                A = lambda t, e: Vector((s * (2.5 * t + .15 * e), .75 * t * t + (1.0 - .5 * t) * e, .22 * math.sin(t * 2.6) - .08 * e))   # noqa: E731
                for w_ in (-1, 1):
                    I.assign([I.quad([I.bm.verts.new(v + Vector((0, 0, .004 * w_))) for v in (A(t0, .03), A(t1, .03), A(t1, .95), A(t0, .95))], (0, 0, w_))], "linen", ref=1.0)
            oi.rod(I, "sw1", (s * .9, .1, .16), (s * .9, .1, 1.85), .006, n=4)
    G.gear(I, "gold", Q.at(7.95, 3.9, -4.6, "w"), 28, .05, thick=.05)                                         # big wheels hung on the wall
    G.gear(I, "steel", Q.at(7.95, 3.2, -5.45, "w"), 16, .05, thick=.05)
    BI.shelves(I, 4.3, 0, -3.4, "n", 1.5, h=2.2, rows=5)
    for i in range(5):
        BI.pot(I, 5.35 + .30 * i, 1.46, -3.55, .34)
    box(I, "wood", 5.15, 6.85, 1.40, 1.45, -3.75, -3.4, orient="long", ref=1.2)
    for x in (5.3, 6.7):
        I.beam(P(x, 1.41, -3.72), P(x, 1.08, -3.42), .04, .04, tile="wood", bevel=0)
    BI.stool(I, 4.2, 0, -9.55)
    BI.stool(I, 6.3, 0, -6.6)
    # packed, and never taken: the trunk by the door
    BI.chest(I, 2.35, 0, -3.95, "n", w=.95, d=.55, h=.44)
    for q in (-.25, .25):
        box(I, "red", 2.35 + q - .03, 2.35 + q + .03, .0, .645, -4.235, -4.228)
        for a in range(6):
            t0, t1 = math.pi * a / 6, math.pi * (a + 1) / 6
            I.beam(P(2.35 + q, .44 + .212 * math.sin(t0), -3.95 - .285 * math.cos(t0)), P(2.35 + q, .44 + .212 * math.sin(t1), -3.95 - .285 * math.cos(t1)), .06, .012, tile="red", bevel=0)
    C.frustum(I, "linen", P(2.05, .70, -3.95), P(2.65, .70, -3.95), .09, .09, n=12, ref=.6, smooth=True)          # a rolled coat on top
    # the perch, and what sits on it
    bx, bz = 5.55, -9.85
    oi.rod(I, "gold", P(5.9, .0, -9.45), P(5.9, 1.14, -9.45), .018, n=8)
    C.frustum(I, "gold", P(5.9, 0, -9.45), P(5.9, .03, -9.45), .16, .13, n=16, ref=.5)
    with K.placed(I, Q.at(5.9, 1.14, -9.45, "s")):
        I.beam((-.13, 0, .0), (.13, 0, .0), .022, .022, tile="wood", bevel=0)
    Bd = W.Builder()
    G.bird(Bd, Q.at(5.9, 1.152, -9.45, "s"))
    parts["bird"] = (Bd, (0, 0, 0))
    leaves(I, 3.3, -10.0, .5, 8, seed=19)


# ------------------------------------------------------------------ all of it
def indoors(x, y, z):
    return any(a - .03 < x < b + .03 and c - .03 < z < d + .03 and e - .1 < y < f + .05 for a, b, c, d, e, f in ROOMS.values()) or (.9 < x < 1.9 and z < 3 and -11 < z)


def build():
    B, I, marks, parts = W.Builder(), W.Builder(), [], {}
    outer(B)
    yard(B)
    house(B, I)
    rooms(I, marks)
    gallery(I, marks, parts)
    workshop(I, marks, parts)
    finds(parts)
    W.lay(B, [
        dict(hit=lambda x, y, z: abs(math.hypot(x - TOWER[0], z - TOWER[1]) - TOWER[2]) < .12 and y < 13, top=None, foot=-.9, round=(TOWER[0], TOWER[1], 30)),
        dict(hit=lambda x, y, z: abs(x) > 15.9 or z > 16.9 or z < -14.9, top=4.3, foot=-.9, round=None),
        dict(hit=lambda x, y, z: True, top=EAVE, foot=-.9, round=None)])
    up = 20                                                                   # castle_stone puts moss on every foot near y = 0: indoors is laid up in the air
    for v in I.bm.verts:
        v.co.z += up
    W.lay(I, [dict(hit=lambda x, y, z: True, top=None, foot=17.0, round=None)])
    for v in I.bm.verts:
        v.co.z -= up
    parts = {"rooms": (I, (0, 0, 0)), **parts}
    return B, parts, marks


def extra(p, kd, n, rgb):
    """Old, and nobody to scrub it. Outdoors: green where water lies, grey-green up the walls, dark under the eaves. Indoors: dust."""
    KD, sm, vn = bh.KIND, bh._sm, bh.vnoise3
    x, y, z = p.x, p.z, -p.y
    stone = kd in [KD[k] for k in ("stone", "dress", "runs", "runs_b", "moss", "moss_b", "stone_b", "stone_c")]
    inside = indoors(x, y, z)
    r, g, b = BC.extra(p, kd, n, rgb) if kd != KD["earth"] and not inside else rgb
    if stone and not inside:
        if n.z > .5:
            m = sm(.34, .66, vn(p, 1.1)) * .9
            r, g, b = r * (1 - .44 * m), g * (1 - .18 * m), b * (1 - .56 * m)
        elif abs(n.z) < .6:
            m = sm(.50, .76, vn(Vector((p.x, p.y, p.z * .45)), .55)) * .75
            r, g, b = r * (1 - .20 * m), g * (1 - .08 * m), b * (1 - .28 * m)
            wet = (1 - sm(.0, 1.5, y)) * (.35 + .65 * vn(p, .9))               # the foot stays wet
            r, g, b = r * (1 - .30 * wet), g * (1 - .16 * wet), b * (1 - .36 * wet)
            n1 = vn(Vector((p.x * 2.1, p.y * 2.1, p.z * .10)), 1.0)            # runs under the wall's top and the sills
            top = 4.3 if abs(x) > 15.9 or z > 15.7 or z < -13.7 else 13.0 if math.hypot(x - TOWER[0], z - TOWER[1]) < 2.8 else EAVE
            k = (1 - sm(.2, 2.6, top - y)) * (.25 + .9 * sm(.30, .75, n1)) if y < top + .1 else 0
            k = max(k, .38 * sm(.52, .80, n1))
            r, g, b = (v * (1 - .46 * min(1, k)) for v in (r, g, b))
    if stone and inside:
        q = .90 + .10 * sm(0, 1.2, y)
        soot = 0
        if x < -7 and abs(z - .2) < 1.5 or abs(x - 4.3) < 1.4 and z < -1.6 and y < UP:
            soot = .45 * sm(1.1, 2.0, y) * (1 - sm(2.2, 5, y)) * vn(p, 1.3)
        r, g, b = (v * q * (1 - soot) for v in (r, g, b))
    if kd == KD["slate"]:                                                     # moss on the north slopes and low down, lichen anywhere
        m = sm(.46, .70, vn(p, .8)) * (.85 if z < MID else .45)
        r, g, b = r * (1 - .30 * m), g * (1 - .04 * m), b * (1 - .45 * m)
        k = sm(.66, .78, vn(p + Vector((7, 3, 1)), 1.9)) * .5
        r, g, b = r + (.60 - r) * k * .5, g + (.60 - g) * k * .5, b + (.50 - b) * k * .5
    if kd in (KD["ridge"], KD["clay"]) and not inside:                        # the red tiles, a hundred winters on
        m = .45 + .35 * vn(p, 2.3)
        r, g, b = r + (.30 - r) * m, g + (.27 - g) * m, b + (.21 - b) * m
    if kd in (KD["paving"], KD["planks"]) and n.z > .5:                       # a path of old footsteps, and grit at the edges
        a = sm(.35, .75, vn(Vector((p.x, p.y, 0)), .9))
        r, g, b = r * (.94 - .16 * a), g * (.92 - .17 * a), b * (.88 - .20 * a)
    if kd in (KD["planks"], KD["wood"], KD["beam"], KD["red"], KD["barrel"]):
        k = .55 if not inside else .16
        m = (r + g + b) / 3
        r, g, b = r + (m * .98 - r) * k, g + (m * 1.0 - g) * k, b + (m * 1.06 - b) * k
    if inside and n.z > .55 and y > .3 and not stone and kd not in (KD["planks"],):       # dust on what lies flat; thicker in the workshop
        k = (.38 if z < -3.4 and x > 1.8 else .22) * (.6 + .6 * vn(p, 2.2))
        r, g, b = r + (.60 - r) * k, g + (.56 - g) * k, b + (.49 - b) * k
    return tuple(min(1.0, max(0.0, v)) for v in (r, g, b))


# ------------------------------------------------------------------ pictures drawn for it
def _ink(h, w, paper, draw, k=4):
    import numpy as np
    from PIL import Image, ImageDraw
    base = BI.textures()["linen"](h, w)
    base = np.clip(np.array(paper) * (.86 + .18 * base / base.mean()) * (1 - .10 * W._own(h, w, 5, 5, 90, 3, 3)[..., None]), 0, 1)
    img = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    draw(ImageDraw.Draw(img), w * k, h * k)
    return np.clip(BI.over(base, img, .9), 0, 1)


def tex_drawing(h, w):
    """An inventor's sheet: a wheel in a wheel, a lever, a bird's wing, and notes nobody can quite read."""
    INK, RED = (62, 44, 30, 225), (140, 52, 34, 200)

    def draw(d, X, Y):
        lw = max(2, X // 170)
        d.rectangle([X * .04, Y * .04, X * .96, Y * .96], outline=(62, 44, 30, 110), width=lw)
        for cx, cy, T, m in ((.33, .36, 20, .0215), (.33 + .0215 * 14, .36, 8, .0215)):
            pts = [(X * (cx + a), Y * (cy + b)) for a, b in G.outline(T, m, math.pi / 8 if T == 8 else 0)]
            d.line(pts + pts[:1], fill=INK, width=lw)
            for q in (.3, .78):
                r = m * T / 2 * q
                d.ellipse([X * (cx - r), Y * (cy - r), X * (cx + r), Y * (cy + r)], outline=INK, width=lw)
            d.line([X * (cx - .03), Y * cy, X * (cx + .03), Y * cy], fill=RED, width=lw)
            d.line([X * cx, Y * (cy - .03), X * cx, Y * (cy + .03)], fill=RED, width=lw)
        d.arc([X * .06, Y * .09, X * .60, Y * .63], 200, 290, fill=RED, width=lw)
        d.line([X * .10, Y * .86, X * .58, Y * .74], fill=INK, width=lw * 2)
        d.polygon([(X * .22, Y * .835), (X * .17, Y * .92), (X * .27, Y * .92)], outline=INK, width=lw)
        d.rectangle([X * .07, Y * .78, X * .14, Y * .85], outline=INK, width=lw)
        for i in range(8):
            a = -.2 + .17 * i
            d.line([X * .66, Y * .88, X * (.66 + .28 * math.cos(-a)), Y * (.88 - .30 * math.sin(a) - .02)], fill=INK, width=lw)
        d.arc([X * .40, Y * .58, X * .95, Y * 1.15], 262, 360, fill=INK, width=lw)
        for j in range(5):
            x = .66
            while x < .92:
                L = .015 + .03 * hash1(j, x)
                d.line([X * x, Y * (.10 + .032 * j), X * (x + L), Y * (.10 + .032 * j + .006 * (hash1(x, j) - .5))], fill=INK, width=lw)
                x += L + .012
    return _ink(h, w, (.80, .70, .50), draw)


def tex_dial(h, w):
    def draw(d, X, Y):
        INK = (40, 30, 24, 235)
        d.ellipse([X * .03, Y * .03, X * .97, Y * .97], outline=INK, width=int(X * .02))
        d.ellipse([X * .11, Y * .11, X * .89, Y * .89], outline=INK, width=int(X * .008))
        for i in range(60):
            a = 2 * math.pi * i / 60
            r0, r1, k = (.27, .385, .030) if i % 15 == 0 else (.30, .385, .018) if i % 5 == 0 else (.395, .44, .007)
            d.line([X * (.5 + r0 * math.cos(a)), Y * (.5 + r0 * math.sin(a)), X * (.5 + r1 * math.cos(a)), Y * (.5 + r1 * math.sin(a))], fill=INK, width=max(2, int(X * k)))
        pts = [(X * (.5 + a), Y * (.5 + b)) for a, b in G.outline(16, .016)]
        d.line(pts + pts[:1], fill=(140, 52, 34, 190), width=max(2, int(X * .010)))
    return _ink(h, w, (.84, .78, .62), draw)


def textures():
    import numpy as np
    bc, bi = BC.textures(), BI.textures()
    grey, oak = (0.36, 0.31, 0.25), (.36, .245, .15)
    out = {k: bc[k] for k in TILES if k in bc}
    out.update({k: bi[k] for k in TILES if k in bi and k not in bc})
    out.update(
        planks=lambda h, w: C.tint(C.tex_planks(h, w), (.36, .26, .17)), wood=lambda h, w: K.swatch("timber", h, w, oak), beam=lambda h, w: K.swatch("timber", h, w, (.25, .18, .12)),
        red=lambda h, w: np.clip(K.swatch("timber", h, w, (.44, .17, .12), rot=1) * .92, 0, 1),
        barrel=lambda h, w: K.swatch("timber", h, w, (.40, .29, .18), rot=1), drawing=tex_drawing, dial=tex_dial,
        gold=BI.metal((.56, .43, .21)), steel=BI.metal((.42, .41, .40)),                                       # brass and iron that nobody has polished
        banner=lambda h, w: bi["banner"](h, w) * .74 + .26 * bi["linen"](h, w) * .6,
        books=lambda h, w: bi["books"](h, w) * .80, cloth=lambda h, w: bi["cloth"](h, w) * .74 + .05,
        linen=lambda h, w: bi["linen"](h, w) * .84, ground=lambda h, w: K.swatch("grass", h, w, (0.40, 0.46, 0.23)),
        slate=lambda h, w: W.old_slate(C.tex_slate(h, w, BC.SLATE, rows=16)))
    return out


def main():
    argv = C.argv()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES, scale=4)
    bh.INSET = 6
    arr = C.atlas(textures())
    B, parts, marks = build()
    whole = os.path.abspath(argv[argv.index("--whole") + 1]) if "--whole" in argv else os.path.join(os.environ.get("TEMP", "/tmp"), "clockwork-whole.glb")
    tris = K.export(B, parts, whole, arr, lambda b: C.weather(b, extra, ground=-9), markers=marks)
    print("CLOCKWORK_TRIANGLES", tris, "BYTES", os.path.getsize(whole))
    if "--sketch" in argv:
        return
    import ruin_light
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    os.makedirs(out, exist_ok=True)
    ruin_light.LOOSE = ("shut", "lid", "beam", "prop", "pole", "door", "arm", "pan_l", "pan_r", "mill_a", "mill_b", "sails", "pendulum", "bird", "handle", "jug", "g8", "g12", "g16", "g20", "g24", "find_g8", "find_g12", "find_g16", "find_g20")
    for path, n in ruin_light.bake(whole, out, holes=(), keep=(X0, X1, WING, Z1), files=("clockwork.glb", "clockwork-rooms.glb")):
        print("CLOCKWORK_FILE", path, n, os.path.getsize(path))


if __name__ == "__main__":
    main()
