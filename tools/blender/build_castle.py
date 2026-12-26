"""The middle Castle, from outside (docs/art/sheets/castle.md): curtain walls in a dry ditch, three slate-coned corner towers, one tall beacon tower,
a turreted gate with a drawbridge, and a great hall, two wings, an armoury and a stable round a courtyard you can walk into.

    blender --background --python tools/blender/build_castle.py -- [--out PATH]

The numbers are castle_massing.py's, in the plan's frame (castle_kit.py). The courtyard is y = 0; the ground outside and the ditch's floor are y = -0.6.
Nodes that move: portcullis (lifts), gate_l and gate_r (the leaves, on their hinges), bridge (on its sill), pennant_0..2 (on their poles).
Markers: smoke_point (the kitchen chimney), beacon (the fire basket on the tall tower), torch_0, torch_1 (beside the gate).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C          # noqa: E402
import build_house as bh    # noqa: E402
import round_kit as K       # noqa: E402
import castle_kit as Q      # noqa: E402
import castle_stone as W    # noqa: E402
import build_observatory as ex  # noqa: E402   (the observatory's limestone and slate, so the two stand in one country)

bh.rng.seed(1610)
rng = bh.rng
P, box, quad, wall = Q.P, Q.box, Q.quad, Q.wall
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "world", "models", "castle", "castle.glb"))
S, H, LOW = 18, 8, -0.6
REF = 3.0
TOWERS = ((-17, 17), (17, 17), (-17, -17))
KEEP = (17, -17)

TILES = {                                               # px of a 512 atlas, drawn at 2048: every stone tile is 512 px for its 3 m
    "stone": (0, 384, 128, 512), "stone_b": (128, 384, 256, 512), "stone_c": (256, 384, 384, 512), "runs": (384, 384, 512, 512),
    "runs_b": (0, 256, 128, 384), "moss": (128, 256, 256, 384), "moss_b": (256, 256, 384, 384), "dress": (384, 256, 512, 384),
    "slate": (0, 128, 128, 256), "earth": (128, 192, 192, 256), "ground": (192, 192, 256, 256), "planks": (256, 192, 320, 256), "red": (320, 192, 352, 256),
    "ridge": (352, 192, 384, 256), "thatch": (384, 192, 448, 256), "wood": (448, 192, 512, 256), "barrel": (128, 152, 160, 192), "flag": (160, 152, 208, 192),
    "rock": (208, 152, 256, 192),
}
PAL, ST = ex.PAL, C.palette("stables")
LIME = K.mix_pal(ex.LIME, C.palette("manor")["stone"], 0.55, 1.06)
SLATE = K.mix_pal(ex.SLATE, C.palette("lighthouse")["slate"], 0.35, 0.92)
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark
    (0.15, 0.15, 0.16),      # 1 iron
    (0.13, 0.16, 0.19),      # 2 window glass
    (0.30, 0.25, 0.20),      # 3 the well's water, dark stone
    (0.55, 0.16, 0.10),      # 4 red pennant
    (0.60, 0.33, 0.20),      # 5 chimney pot
    (0.42, 0.36, 0.22),      # 6 hay in shade
]


def earthworks(B):
    e = 19.2
    # the earth the walls stand on, its sides sloping into the ditch, and the bank on the ditch's far side
    ring = lambda r, y: [(-r, y, -r), (r, y, -r), (r, y, r), (-r, y, r)]                                       # noqa: E731
    for (ra, ya), (rb, yb), t in (((e, 0.0), (20.2, LOW), "ground"), ((20.2, LOW), (23.2, LOW), "ground"), ((23.2, LOW), (24.4, 0.0), "ground"), ((24.4, 0.0), (25.6, 0.0), "ground"), ((25.6, 0.0), (28.6, LOW - 0.12), "ground")):
        a, b = ring(ra, ya), ring(rb, yb)
        for i in range(4):
            j = (i + 1) % 4
            m = 10
            for k in range(m):
                f = lambda p, q, t_: tuple(p[c] + (q[c] - p[c]) * t_ for c in range(3))                       # noqa: E731
                ps = [f(a[i], a[j], k / m), f(a[i], a[j], (k + 1) / m), f(b[i], b[j], (k + 1) / m), f(b[i], b[j], k / m)]
                quad(B, t, ps, (0, 1, 0), ref=5.4)
    for i in range(12):                                                   # the courtyard's trodden earth, and the strip outside the walls
        for j in range(12):
            x0, z0, d = -19.2 + 3.2 * i, -19.2 + 3.2 * j, 3.2
            quad(B, "earth", [(x0, 0, z0), (x0 + d, 0, z0), (x0 + d, 0, z0 + d), (x0, 0, z0 + d)], (0, 1, 0), ref=3.4)
    # the road up on to the bank, and its grassy sides
    foot, END = LOW - .10, 31.4
    y = lambda z: 0.18 if z <= 27.4 else 0.18 + (foot - 0.18) * (z - 27.4) / (END - 27.4)                     # noqa: E731
    zs = [24.6, 26.0, 27.4, 28.7, 30.1, END]
    half = lambda z: 1.9 + .5 * max(0.0, (z - 27.4) / (END - 27.4))                                           # noqa: E731
    for za, zb in zip(zs, zs[1:]):
        quad(B, "earth", [(-half(za), y(za), za), (half(za), y(za), za), (half(zb), y(zb), zb), (-half(zb), y(zb), zb)], (0, 1, 0), ref=3.4)
        for s in (-1, 1):
            quad(B, "ground", [(s * half(za), y(za), za), (s * half(zb), y(zb), zb), (s * (half(zb) + 1.8), foot, zb), (s * (half(za) + 1.8), foot, za)], (s, 1, 0), ref=3)


def slit(B, x, y, z, look):
    with K.placed(B, Q.at(x, y, z, look)):
        B.box("sw0", (0, 0.02, 0.9), (0.24, 0.08, 1.8))
        for s in (-1, 1):
            B.box("stone", (s * 0.27, 0.0, 0.9), (0.30, 0.10, 2.1), ref=2.4)
        for h in (-0.1, 1.9):
            B.box("stone", (0, 0.0, h), (0.84, 0.10, 0.2), ref=2.4)


def curtain(B):
    # outer faces reach down into the ditch's slope, with a sloping foot
    for a, b, look in (((-S, -S), (S, -S), "n"), ((-S, -S), (-S, S), "w"), ((S, -S), (S, S), "e")):
        holes = [(x + S - 0.75, x + S + 0.75, 2.6, 6.6) for x in (-9, -3, 3, 9)] if look == "n" else []
        wall(B, "stone", a, b, -0.1, H, look, ref=REF, holes=holes)
    for x0, x1 in ((-S, -6), (6, S)):
        wall(B, "stone", (x0, S), (x1, S), -0.1, H, "s", ref=REF)
        wall(B, "stone", (x0, S - 2), (x1, S - 2), 0, H, "n", ref=REF)
    wall(B, "stone", (-S + 2, -S + 2), (S - 2, -S + 2), 0, H, "s", ref=REF, step=1)
    wall(B, "stone", (-S + 2, -S), (-S + 2, S), 0, H, "e", ref=REF)
    wall(B, "stone", (S - 2, -S), (S - 2, S), 0, H, "w", ref=REF)
    for x0, x1, z0, z1, look in ((-S - .3, S + .3, -S - .3, -S + .05, "n"), (-S - .3, -S + .05, -S, S, "w"), (S - .05, S + .3, -S, S, "e")):
        Q.course(B, "stone", x0, x1, -0.15, 0.55, z0, z1, bevel=0.10, ref=REF)
    for x0, x1 in ((-S, -7.5), (7.5, S)):
        Q.course(B, "stone", x0, x1, -0.15, 0.55, S - .05, S + .3, bevel=0.10, ref=REF)
    # the wall walk, and battlements on its outer edge
    for x0, x1, z0, z1 in ((-S, S, -S, -S + 2), (-S, -S + 2, -S + 2, S), (S - 2, S, -S + 2, S), (-S + 2, -2, S - 2, S), (2, S - 2, S - 2, S)):
        n = max(1, round(max(x1 - x0, z1 - z0) / 3))
        for i in range(n):
            q = (x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n, z0, z1) if x1 - x0 > z1 - z0 else (x0, x1, z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n)
            quad(B, "stone", [(q[0], H, q[2]), (q[1], H, q[2]), (q[1], H, q[3]), (q[0], H, q[3])], (0, 1, 0), ref=REF)
    Q.merlons(B, "stone", -S + 4, S - 4.8, -S, -S + .6, H)
    Q.merlons(B, "stone", -S, -S + .6, -S + 4.2, S - 4.2, H)
    Q.merlons(B, "stone", S - .6, S, -S + 5.2, S - 4.2, H)
    Q.merlons(B, "stone", -S + 5, -8.6, S - .6, S, H)
    Q.merlons(B, "stone", 8.6, S - 5, S - .6, S, H)
    for x0, x1, z0, z1 in ((-S - .06, S, H - .5, 0),):
        pass
    for z in (-9, 0, 9):
        slit(B, S, 3.4, z, "e")
        slit(B, -S, 3.4, z, "w")
    for x in (-11.5, 11.5):
        slit(B, x, 3.4, S, "s")
    for x in (-9, -3, 3, 9):                                              # the great hall's tall windows look out through the back wall
        with K.placed(B, Q.at(x, 0, -S, "n")):
            Q.opening(B, 1.5, 2.6, 5.35, 6.6, 0.45, kind="pointed", rim=0.26)
            glass(B, 1.5, 2.6, 5.35, 0.4)


def glass(B, w, sill, spring, y):
    """Leaded lights set back in an opening."""
    pts = [(w / 2, sill)] + Q.arch_head(B, "stone", w, spring, "pointed") + [(-w / 2, sill)]
    B.assign([B.quad([B.bm.verts.new((x, y, z)) for x, z in pts], (0, -1, 0))], "sw2")
    top = max(z for _, z in pts)
    B.box("stone", (0, y - 0.04, (sill + top) / 2), (0.10, 0.12, top - sill), ref=2.0)
    for k in range(1, 5):
        z = sill + (spring - sill) * k / 4
        B.box("sw1", (0, y - 0.03, z), (w, 0.04, 0.035))


def cone_tower(B, x, z, i):
    c, n = (x, -z), 32
    K.round_wall(B, "stone", c, [(4.35, LOW - .1), (4.35, 0.35), (4.0, 0.75)], n=n, ref=REF, smooth=False)
    K.round_wall(B, "stone", c, [(4.0, 0.75), (4.0, 10.6)], n=n, ref=REF, dv=2.0)
    Q.corbels(B, "stone", x, z, 3.95, 4.4, 11.0)
    K.round_wall(B, "stone", c, [(4.4, 11.0), (4.4, 11.8), (3.5, 11.8)], n=n, ref=REF, smooth=False)
    K.round_wall(B, "sw0", c, [(4.0, 10.6), (4.4, 11.0)], n=n, smooth=False)
    Q.ring_merlons(B, "stone", x, z, 4.4, 11.8)
    K.round_wall(B, "stone", c, [(3.5, 11.8), (3.5, 13.1)], n=n, ref=REF)
    K.round_wall(B, "slate", c, [(4.02, 12.96), (0.05, 20.0)], n=n, ref=3.4, dv=1.7)
    K.round_wall(B, "wood", c, [(3.45, 13.02), (4.02, 12.96)], n=n, ref=1.5, smooth=False)
    C.frustum(B, "ridge", P(x, 19.6, z), P(x, 20.15, z), 0.28, 0.10, n=8, ref=0.9)
    C.frustum(B, "sw1", P(x, 20, z), P(x, 22.5, z), 0.06, 0.05, n=6)
    ax, az = (1 if x > 0 else -1) * 0.7071, (1 if z > 0 else -1) * 0.7071
    for y, a in ((4.2, 0.0), (7.6, 0.0)):                                  # slits looking out from the corner
        f = K.facing(P(x + ax * 3.97, y, z + az * 3.97), math.degrees(math.atan2(-az, ax)))
        with K.placed(B, f):
            B.box("sw0", (0, 0.0, 0.8), (0.22, 0.10, 1.6))
            for s in (-1, 1):
                B.box("stone", (s * 0.25, 0.02, 0.8), (0.28, 0.16, 1.9), ref=2.4)
            for h in (-0.1, 1.7):
                B.box("stone", (0, 0.02, h), (0.78, 0.16, 0.2), ref=2.4)
    F = C.Builder()                                                        # the pennant flies along +x from its pole
    pts = [(0.05, 2.42), (0.7, 2.32), (1.4, 2.22), (2.1, 1.98), (1.4, 1.80), (0.7, 1.72), (0.05, 1.62)]
    wave = lambda u: 0.10 * math.sin(u * 3.4)                              # noqa: E731
    fs = []
    for a, b, cc, d in ((0, 1, 5, 6), (1, 2, 4, 5), (2, 3, 3, 4)):
        for s in (-1, 1):
            q = []
            for k in dict.fromkeys((a, b, cc, d)):
                u, v = pts[k]
                q.append(F.bm.verts.new(P(x + u, 20 + v, z + wave(u) + 0.01 * s)))
            fs.append(F.quad(q, Q.D(0, 0, s)))
    F.assign(fs, "sw4")
    return F, tuple(P(x, 20, z))


def keep(B):
    x, z = KEEP
    c, n = (x, -z), 36
    K.round_wall(B, "stone", c, [(5.0, LOW - .1), (5.0, 0.4), (4.6, 0.9)], n=n, ref=REF, smooth=False)
    K.round_wall(B, "stone", c, [(4.6, 0.9), (4.6, 20.4)], n=n, ref=REF, dv=2.0)
    for y in (7.9, 14.4):
        K.round_wall(B, "stone", c, [(4.6, y), (4.7, y + .05), (4.7, y + .28), (4.6, y + .33)], n=n, ref=REF, smooth=False)
    Q.corbels(B, "stone", x, z, 4.55, 5.1, 21.0, n=24, h=0.6)
    K.round_wall(B, "sw0", c, [(4.6, 20.4), (5.1, 21.0)], n=n, smooth=False)
    K.round_wall(B, "stone", c, [(5.1, 21.0), (5.1, 22.0)], n=n, ref=REF, smooth=False)
    Q.ring_merlons(B, "stone", x, z, 5.1, 22, n=12, h=1.3)
    # the top's floor, with the square hatch the stair comes up through at its north-west
    hx0, hx1, hz0, hz1 = x - 3.0, x - 1.8, z + 0.6, z + 2.2
    faces = K.round_wall(B, "stone", c, [(4.6, 22), (3.4, 22), (2.2, 22), (1.1, 22), (0, 22)], n=n, ref=REF, dv=1.2, smooth=False)
    K.clip_out(B, faces, [((hx0, 0, 0), (1, 0, 0)), ((hx1, 0, 0), (1, 0, 0)), ((0, -hz0, 0), (0, 1, 0)), ((0, -hz1, 0), (0, 1, 0))], lambda m: hx0 < m.x < hx1 and hz0 < -m.y < hz1)
    for (xa, xb, za, zb) in ((hx0 - .14, hx0, hz0 - .14, hz1 + .14), (hx1, hx1 + .14, hz0 - .14, hz1 + .14), (hx0, hx1, hz0 - .14, hz0), (hx0, hx1, hz1, hz1 + .14)):
        box(B, "wood", xa, xb, 21.9, 22.14, za, zb, orient="long")
    for ps, w in (([(hx0, 20.4, hz0), (hx0, 20.4, hz1), (hx0, 22, hz1), (hx0, 22, hz0)], (1, 0, 0)), ([(hx1, 20.4, hz0), (hx1, 20.4, hz1), (hx1, 22, hz1), (hx1, 22, hz0)], (-1, 0, 0)),
                  ([(hx0, 20.4, hz0), (hx1, 20.4, hz0), (hx1, 22, hz0), (hx0, 22, hz0)], (0, 0, 1)), ([(hx0, 20.4, hz1), (hx1, 20.4, hz1), (hx1, 22, hz1), (hx0, 22, hz1)], (0, 0, -1))):
        quad(B, "wood", ps, w, ref=2)
    quad(B, "sw0", [(hx0, 20.4, hz0), (hx1, 20.4, hz0), (hx1, 20.4, hz1), (hx0, 20.4, hz1)], (0, 1, 0))
    for s in (hx0 + .3, hx1 - .3):
        B.beam(P(s, 20.4, hz1 - .5), P(s, 22.9, hz1 - .08), 0.08, 0.08)
    for k in range(6):
        y = 20.7 + k * .36
        B.beam(P(hx0 + .3, y, hz1 - .5 + (y - 20.4) * .168), P(hx1 - .3, y, hz1 - .5 + (y - 20.4) * .168), 0.05, 0.05, bevel=0)
    # the fire basket: iron bars on three feet, full of wood
    for i in range(12):
        a = 2 * math.pi * i / 12
        d = lambda r, y: P(x + r * math.cos(a), y, z + r * math.sin(a))                                        # noqa: E731
        B.beam(d(0.72, 22.62), d(1.05, 23.75), 0.06, 0.06, tile="sw1", bevel=0)
    for r, y in ((0.74, 22.66), (0.9, 23.2), (1.05, 23.72)):
        K.hoop(B, "sw1", c, r, y, 0.05, 0.09, n=16)
    K.disc(B, "sw1", c, 0.74, 22.66, n=16)
    for i in range(4):
        a = 2 * math.pi * (i + .5) / 4
        B.beam(P(x + 0.95 * math.cos(a), 22.0, z + 0.95 * math.sin(a)), P(x + 0.6 * math.cos(a), 22.68, z + 0.6 * math.sin(a)), 0.09, 0.09, tile="sw1", bevel=0)
    for i in range(7):
        a = 2.4 * i
        C.frustum(B, "wood", P(x + .55 * math.cos(a), 22.8, z + .55 * math.sin(a)), P(x - .3 * math.cos(a), 23.6 + .05 * i, z - .3 * math.sin(a)), 0.09, 0.08, n=6, ref=0.8)
    for k, row in enumerate((4, 3, 2)):                                     # the firewood
        for i in range(row):
            zz = z - 1.2 + (i + k / 2) * .27
            C.frustum(B, "wood", P(x + 2.0, 22.14 + k * .23, zz), P(x + 3.1, 22.14 + k * .23, zz + .03), 0.13, 0.13, n=7, ref=0.8, smooth=True)
    for y, deg in ((11.5, 0), (17.2, 0), (11.5, 100), (17.2, 60), (5, 45), (17.2, -60)):
        f = K.facing(P(x + 4.57 * math.cos(math.radians(deg)), y, z - 4.57 * math.sin(math.radians(deg))), deg)
        with K.placed(B, f):
            B.box("sw0", (0, 0.0, 0.8), (0.24, 0.10, 1.6))
            for s in (-1, 1):
                B.box("stone", (s * 0.27, 0.02, 0.8), (0.30, 0.16, 1.9), ref=2.4)
            for h in (-0.1, 1.7):
                B.box("stone", (0, 0.02, h), (0.84, 0.16, 0.2), ref=2.4)
    door(B, x, H, z + 4.62, "s", 1.1, 2.1)
    # the little stone house over the head of the stair from the lord's chamber, and its door to the wall walk
    x0, x1, z0, z1, top = 16.0, 17.45, -6.6, -4.4, H + 2.35
    wall(B, "stone", (x0, z0), (x1, z0), H, top, "n", ref=REF)
    wall(B, "stone", (x0, z1), (x1, z1), H, top, "s", ref=REF)
    wall(B, "stone", (x0, z0), (x0, z1), H, top, "w", ref=REF)
    wall(B, "stone", (x1, z0), (x1, z1), H, top, "e", ref=REF)
    box(B, "slate", x0 - .12, x1 + .12, top, top + .16, z0 - .15, z1 + .15, bevel=0.04, ref=3)
    door(B, 16.78, H, z0 - .02, "n", 0.95, 1.95, rim=0.18)


def door(B, x, y, z, look, w, h, rim=0.24, leaves=1):
    """A closed red plank door under a round stone head."""
    with K.placed(B, Q.at(x, y, z, look)):
        spring = h - w / 2 * 0.0
        pts = Q.arch_head(B, "stone", w, spring - w * 0.15, "round")
        n = max(4, round(w / 0.24))
        B.assign([B.quad([B.bm.verts.new((a, 0.0, b)) for a, b in [(w / 2, 0)] + pts + [(-w / 2, 0)]], (0, -1, 0))], "red", ref=1.8, orient="long_v")
        for i in range(1, n):
            xx = -w / 2 + w * i / n
            top = spring - w * .15 + math.sqrt(max(0, w * w / 4 - xx * xx))
            B.box("sw0", (xx, -0.004, top / 2), (0.018, 0.012, top - .03))
        for zf in (0.22, 0.78):
            B.box("sw1", (0, -0.02, h * zf), (w * 0.94, 0.03, 0.07))
        C.frustum(B, "sw1", (w * .34, 0, h * .5), (w * .34, -.09, h * .5), .05, .05, n=8)
        s0 = spring - w * .15
        m = max(2, round(s0 / 0.42))
        for s in (-1, 1):
            for i in range(m):
                ww = rim + (0.08 if i % 2 else 0)
                B.box("stone", (s * (w / 2 + ww / 2 - .01), 0.0, s0 * (i + .5) / m), (ww, 0.20, s0 / m - .012), ref=2.0)
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            mx, my, L = (xa + xb) / 2, (ya + yb) / 2, math.hypot(xb - xa, yb - ya)
            r = math.hypot(mx, my - s0)
            k = (r + rim / 2) / r
            B.box("stone", (mx * k, 0.0, s0 + (my - s0) * k), (L * (1 + rim / w * 1.6), 0.20, rim), rotm=Matrix.Rotation(-math.atan2(yb - ya, xb - xa), 3, "Y"), ref=2.0)
        B.box("stone", (0, -0.24, 0.05), (w + .5, .5, 0.10), ref=2.0)


def window(B, x, y, z, look, w, h):
    with K.placed(B, Q.at(x, y, z, look)):
        s = h - w * 0.72
        pts = [(w / 2, 0)] + Q.arch_head(B, "stone", w, s, "pointed", rise=w * .72) + [(-w / 2, 0)]
        B.assign([B.quad([B.bm.verts.new((a, -0.04, b)) for a, b in pts], (0, -1, 0))], "sw2")
        B.box("stone", (0, -0.06, h * .47), (0.07, 0.06, h * .94), ref=2)   # the glass stands clear of the wall behind it, or the two flicker
        for k in range(1, 4):
            B.box("sw1", (0, -0.05, s * k / 3), (w, 0.03, 0.03))
        for sx in (-1, 1):
            B.box("stone", (sx * (w / 2 + .10), 0.0, s / 2), (0.22, 0.18, s + .02), orient="long_v", ref=2.4)
        hd = pts[1:-1]
        for (xa, ya), (xb, yb) in zip(hd, hd[1:]):
            mx, my, L = (xa + xb) / 2, (ya + yb) / 2, math.hypot(xb - xa, yb - ya)
            nx, ny = (yb - ya) / L, -(xb - xa) / L
            B.box("stone", (mx + nx * .1, 0.0, my + ny * .1), (L * 1.25, 0.18, 0.22), rotm=Matrix.Rotation(-math.atan2(yb - ya, xb - xa), 3, "Y"), ref=2.0)
        B.box("stone", (0, -0.03, -0.08), (w + .55, .28, 0.16), ref=2.0)


def roof(B, axis, a0, a1, mid, hw, ye, yr, over=0.4, verge=0.14, hip=None):
    """A slate roof along `axis` from a0 to a1, its ridge over `mid`, from eaves ye to ridge yr, with red ridge tiles."""
    pitch = (yr - ye) / hw
    ze = ye - over * pitch
    M = Matrix.Translation(P(0, 0, mid)) if axis == "x" else Matrix.Translation(P(mid, 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
    with K.placed(B, M):
        for s in (-1, 1):
            C.slab_slope(B, "slate", s, a0 - verge, a1 + verge, hw + over, ze, pitch, 0.14, ref=3.4, row=1 / 16, du=1.7, dv=1.7)
        top = ye + hw * pitch + 0.14 * math.sqrt(1 + pitch ** 2)
        n = max(3, round((a1 - a0) / 1.1))
        for i in range(n):
            xa, xb = a0 - verge + (a1 - a0 + 2 * verge) * i / n, a0 - verge + (a1 - a0 + 2 * verge) * (i + 1) / n
            C.frustum(B, "ridge", (xa, 0, top - .05), (xb + .03, 0, top - .05), 0.19, 0.215, n=6, caps=(False, False), ref=0.9, smooth=True)


def ranges(B):
    # the great hall across the back
    fh = [(5.0 - .6 + d, 5.0 + .6 + d, 4.5, 7.3) for d in (0, 4.6, 9.4, 14)]
    wall(B, "stone", (-12, -6), (12, -6), 0, 9, "s", ref=REF)
    wall(B, "stone", (-12, -16), (12, -16), H, 9, "n", ref=REF)
    for x, look in ((-12, "w"), (12, "e")):
        wall(B, "stone", (x, -16), (x, -6), 0, 9, look, ref=REF, roof=(9, 15))
    roof(B, "x", -12, 12, -11, 5, 9, 15)
    for x in (-7, -2.4, 2.4, 7):
        window(B, x, 4.5, -5.98, "s", 1.2, 2.8)
    door(B, 0, 0, -5.97, "s", 2.0, 3.0, rim=0.32)
    for x in (-4.7, 4.7):                                                   # buttresses
        Q.course(B, "stone", x - .4, x + .4, 0, 7.4, -6.1, -5.3, each=2.5, bevel=0.04, ref=REF)
    # the wings
    for s in (-1, 1):
        x0, x1 = sorted((s * 8, s * 16))
        court = "e" if s < 0 else "w"
        wall(B, "stone", (s * 8, -6), (s * 8, 7), 0, 8.5, court, ref=REF)
        wall(B, "stone", (x0, 7), (x1, 7), 0, 8.5, "s", ref=REF, roof=(8.5, 12.5))
        wall(B, "stone", (x0, -6), (x1, -6), 8.4, 8.5, "n", ref=REF, roof=(8.5, 12.5))
        roof(B, "z", -6, 7, s * 12, 4, 8.5, 12.5, over=0.35)
        door(B, s * 7.97, 0, 1.0, court, 1.4, 2.5)
        for z in (-3, 4.4):
            window(B, s * 7.98, 1.5, z, court, 1.0, 2.0)
            window(B, s * 7.98, 5.4, z, court, 1.0, 2.0)
        window(B, s * 12, 5.4, 6.98, "s", 1.3, 2.4)
        window(B, s * 12, 1.4, 6.98, "s", 1.2, 2.2)
        Q.course(B, "stone", *sorted((s * 7.9, s * 8.02)), 4.15, 4.4, -6, 7, bevel=0.02, ref=REF)
    # the chapel's bell gable
    x, z = -12, 6.7
    box(B, "stone", x - .95, x + .95, 11.6, 13.2, z - .4, z + .4, bevel=0.03, ref=REF)
    for sx in (-1, 1):
        box(B, "stone", x + sx * .73 - .22, x + sx * .73 + .22, 13.2, 14.5, z - .4, z + .4, bevel=0.03, ref=REF)
    C.prism(B, "stone", [(x - .95, 14.5), (x + .95, 14.5), (x + .95, 14.75), (x, 15.7), (x - .95, 14.75)], -z - .4, -z + .4, ref=REF)
    for s in (-1, 1):
        quad(B, "slate", [(x, 15.85, z - .5), (x, 15.85, z + .5), (x + s * 1.12, 14.68, z + .5), (x + s * 1.12, 14.68, z - .5)], (s, 1, 0), ref=3.4)
    K.round_wall(B, "sw5", (x, -z), [(0.36, 13.35), (0.30, 13.5), (0.22, 13.9), (0.10, 14.1), (0, 14.12)], n=12, smooth=True)
    box(B, "wood", x - .55, x + .55, 14.1, 14.24, z - .08, z + .08, orient="long")
    # the kitchen's chimney
    Q.course(B, "stone", 13.2, 15.2, 8, 16.5, -2.2, 0, each=2.8, bevel=0.05, ref=REF)
    box(B, "stone", 13.05, 15.35, 16.1, 16.5, -2.35, .15, bevel=0.05, ref=REF)
    for px in (13.75, 14.65):
        K.round_wall(B, "sw5", (px, 1.1), [(0.32, 16.5), (0.27, 17.2), (0.34, 17.25), (0.34, 17.42), (0.22, 17.42), (0.2, 16.9)], n=12, smooth=False)
        K.disc(B, "sw0", (px, 1.1), 0.21, 17.2, n=10)
    # the armoury, lean-to against the wall
    wall(B, "stone", (8, 9), (8, 16), 0, 4, "w", ref=REF)
    wall(B, "stone", (8, 9), (16, 9), 0, 4, "n", ref=REF)
    quad(B, "stone", [(8, 4, 9), (16, 4, 9), (16, 6.6, 9)], (0, 0, -1), ref=REF)
    n = 4
    for i in range(n):
        for j in range(3):
            za, zb = 8.75 + (16 - 8.75) * i / n, 8.75 + (16 - 8.75) * (i + 1) / n
            f = lambda t: (7.65 + 8.35 * t, 3.98 + 2.75 * t)                                                   # noqa: E731
            (xa, ya), (xb, yb) = f(j / 3), f((j + 1) / 3)
            quad(B, "slate", [(xa, ya, za), (xa, ya, zb), (xb, yb, zb), (xb, yb, za)], (-.3, 1, 0), ref=3.4)
    quad(B, "wood", [(7.65, 3.8, 8.75), (7.65, 3.8, 16), (7.65, 3.98, 16), (7.65, 3.98, 8.75)], (-1, 0, 0), ref=2)
    quad(B, "wood", [(7.65, 3.8, 8.75), (16, 6.5, 8.75), (16, 6.73, 8.75), (7.65, 3.98, 8.75)], (0, 0, -1), ref=2)
    quad(B, "wood", [(7.65, 3.8, 8.75), (7.65, 3.8, 16), (8.0, 3.92, 16), (8.0, 3.92, 8.75)], (0, -1, 0), ref=2)
    door(B, 7.97, 0, 12.5, "w", 1.4, 2.5)


def yard(B):
    # the well under its little roof
    c = (0, -3)
    K.round_wall(B, "stone", c, [(1.18, 0), (1.12, 0.05), (1.10, 0.82), (1.18, 0.86), (1.18, 1.0), (0.84, 1.0), (0.82, 0.3)], n=20, ref=2.4, smooth=False)
    K.disc(B, "sw0", c, 0.83, 0.32, n=20)
    for s in (-1, 1):
        box(B, "wood", s * 1.1 - .09, s * 1.1 + .09, 0, 2.75, 2.91, 3.09, orient="long")
    C.frustum(B, "wood", P(-1.35, 2.0, 3), P(1.35, 2.0, 3), .10, .10, n=8, ref=.8)
    C.frustum(B, "sw6", P(0, 2.0, 3), P(0, 1.35, 3), .025, .025, n=5)
    K.round_wall(B, "barrel", c, [(.15, 1.05), (.2, 1.38)], n=10, ref=1.0)
    K.round_wall(B, "barrel", c, [(.13, 1.10), (.18, 1.38)], n=10, ref=1.0, inward=True)
    B.beam(P(1.35, 2.0, 3), P(1.35, 1.65, 3), .05, .05, tile="sw1", bevel=0)
    roof(B, "x", -1.45, 1.45, 3, 0.8, 2.72, 3.45, over=.18, verge=.08)
    # the stable, a thatched lean-to in the front left corner
    for z in (9.1, 11.4, 13.7, 15.8):
        box(B, "wood", -9.2, -8.98, 0, 3.15, z - .11, z + .11, orient="long", bevel=.02)
        B.beam(P(-9.08, 2.3, z), P(-9.9, 3.2, z), .10, .10)
    box(B, "wood", -9.2, -8.98, 3.05, 3.27, 9, 16, orient="long", bevel=.02)
    for z in (11.4, 13.7):
        box(B, "planks", -15.9, -10.2, 0, 1.5, z - .05, z + .05, ref=2, orient="long_v")
    wall(B, "planks", (-16, 9.05), (-9.1, 9.05), 0, 3.1, "n", ref=2.0)
    wall(B, "planks", (-16, 9.15), (-9.1, 9.15), 0, 3.1, "s", ref=2.0)
    quad(B, "planks", [(-9.1, 3.1, 9.1), (-16, 3.1, 9.1), (-16, 5.6, 9.1)], (0, 0, -1), ref=2.0)
    f = lambda t, d=0: (-8.55 - 7.45 * t, 3.05 + 2.6 * t + d)                                                  # noqa: E731
    for i in range(4):
        for j in range(4):
            za, zb = 8.7 + 7.3 * i / 4, 8.7 + 7.3 * (i + 1) / 4
            (xa, ya), (xb, yb) = f(j / 4, .28), f((j + 1) / 4, .28)
            quad(B, "thatch", [(xa, ya, za), (xa, ya, zb), (xb, yb, zb), (xb, yb, za)], (.35, 1, 0), ref=2.1)
    (xa, ya), (xb, yb) = f(0), f(1)
    quad(B, "thatch", [(xa, ya, 8.7), (xa, ya, 16), (xa + .02, ya + .28, 16), (xa + .02, ya + .28, 8.7)], (1, 0, 0), ref=2.1)
    quad(B, "thatch", [(xa, ya, 8.7), (xb, yb, 8.7), (xb, yb + .28, 8.7), (xa, ya + .28, 8.7)], (0, 0, -1), ref=2.1)
    quad(B, "sw6", [(xa, ya, 8.7), (xa, ya, 16), (xb, yb, 16), (xb, yb, 8.7)], (0, -1, 0))
    for z in (10.2, 12.5, 14.9):
        box(B, "planks", -15.9, -15.2, .5, 1.0, z - .8, z + .8, ref=1.4, orient="long")
        C.sphere(B, "thatch", P(-15.5, 1.0, z), (.34, .75, .22), seg=8, rings=5, ref=1.2)
    for x, z in ((-7.9, 14.9), (-7.2, 15.5), (-7.95, 15.7)):
        K.barrel(B, P(x, 0, z))
    for x, z, a in ((6.6, 7.6, .2), (6.9, 8.6, -.1)):
        with K.placed(B, Matrix.Translation(P(x, 0, z)) @ Matrix.Rotation(a, 4, "Z")):
            B.box("planks", (0, 0, .35), (.8, .7, .7), bevel=.03, ref=1.2, orient="long")
    for x, z in ((-7.0, -5.0), (7.1, -5.1), (6.5, -5.4)):
        K.barrel(B, P(x, 0, z))


def gate(B):
    parts = {}
    for s in (-1, 1):
        c, n = (s * 5, -18.6), 28
        K.round_wall(B, "stone", c, [(3.5, LOW - .1), (3.5, 0.35), (3.2, 0.7)], n=n, ref=REF, smooth=False)
        K.round_wall(B, "stone", c, [(3.2, 0.7), (3.2, 11.0)], n=n, ref=REF, dv=2.0)
        Q.corbels(B, "stone", s * 5, 18.6, 3.15, 3.6, 11.4, n=18, h=.5)
        K.round_wall(B, "sw0", c, [(3.2, 11.0), (3.6, 11.4)], n=n, smooth=False)
        K.round_wall(B, "stone", c, [(3.6, 11.4), (3.6, 12.2), (0, 12.2)], n=n, ref=REF, smooth=False)
        Q.ring_merlons(B, "stone", s * 5, 18.6, 3.6, 12.2, n=9)
        for y in (3.6, 7.6):
            with K.placed(B, K.facing(P(s * 5 + s * 1.2, y, 18.6 + 2.95), -90 + s * 22)):
                B.box("sw0", (0, 0.0, 0.8), (0.22, 0.10, 1.6))
                for q in (-1, 1):
                    B.box("stone", (q * 0.25, 0.02, 0.8), (0.28, 0.16, 1.9), ref=2.4)
                for h in (-0.1, 1.7):
                    B.box("stone", (0, 0.02, h), (0.78, 0.16, 0.2), ref=2.4)
    # the gatehouse between them: a front and a back with a round arch, two side walls, a vault
    hole = [(0.7, 4.5, 0, 5.75)]
    wall(B, "stone", (-2.6, 20), (2.6, 20), 0, 10.5, "s", ref=REF, holes=hole)
    wall(B, "stone", (-2.6, 13), (2.6, 13), 0, 10.5, "n", ref=REF, holes=hole)
    for z, look in ((20, "s"), (13, "n")):
        with K.placed(B, Q.at(0, 0, z, look)):
            Q.opening(B, 3.8, 0, 3.75, 5.75, 0.5, kind="round", rim=0.38, floor=False)
    for s in (-1, 1):
        wall(B, "stone", (s * 1.9, 13.4), (s * 1.9, 19.6), 0, 3.75, "e" if s < 0 else "w", ref=REF)
        wall(B, "stone", (s * 2.6, 13), (s * 2.6, 16), 0, 10.5, "w" if s < 0 else "e", ref=REF)
        wall(B, "stone", (s * 2.6, 16), (s * 2.6, 20), H, 10.5, "w" if s < 0 else "e", ref=REF)
    Q.barrel_vault(B, "stone", "z", 13.4, 19.6, -1.9, 1.9, 3.75, n=10, ref=REF, cut=1.6)
    for x0, x1 in ((-2.6, 0), (0, 2.6)):
        for z0, z1 in ((13, 16.5), (16.5, 20)):
            quad(B, "stone", [(x0, 10.5, z0), (x1, 10.5, z0), (x1, 10.5, z1), (x0, 10.5, z1)], (0, 1, 0), ref=3.5)
    Q.merlons(B, "stone", -2.6, 2.6, 19.4, 20, 10.5, n=3, w=1.0)
    Q.merlons(B, "stone", -2.6, 2.6, 13, 13.6, 10.5, n=3, w=1.0)
    slit(B, 0, 7.0, 20.0, "s")
    for i in range(4):                                                     # paving through the gate
        for j in range(2):
            quad(B, "stone", [(-1.9 + 1.9 * j, .04, 13 + 1.75 * i), (1.9 * j, .04, 13 + 1.75 * i), (1.9 * j, .04, 14.75 + 1.75 * i), (-1.9 + 1.9 * j, .04, 14.75 + 1.75 * i)], (0, 1, 0), ref=2.4)
    # the portcullis, drawn up so its teeth still show under the arch
    G = C.Builder()
    for i in range(-3, 4):
        x = i * .56
        box(G, "sw1", x - .055, x + .055, 3.55, 7.4, 18.94, 19.05)
        C.frustum(G, "sw1", P(x, 3.55, 19.0), P(x, 3.25, 19.0), .07, .005, n=4)
    for k in range(7):
        box(G, "sw1", -1.86, 1.86, 3.72 + k * .56, 3.82 + k * .56, 19.04, 19.12)
    parts["portcullis"] = (G, tuple(P(0, 3.4, 19)))
    # the red leaves, folded back against the turrets
    for s, name in ((-1, "gate_l"), (1, "gate_r")):
        L = C.Builder()
        with K.placed(L, Matrix.Translation(P(s * 1.98, .06, 20.1)) @ Matrix.Rotation(-s * math.radians(-96) + (0 if s < 0 else math.pi), 4, "Z") if False else Matrix.Translation(P(s * 1.98, .06, 20.1)) @ Matrix.Rotation(math.radians(-96 if s < 0 else -84), 4, "Z")):
            n, w, hh = 8, 1.85, 4.5
            for i in range(n):
                top = 3.75 + math.sqrt(max(0, 1.85 ** 2 - (1.85 - w * (i + .5) / n) ** 2)) * .92
                L.box("red", (w * (i + .5) / n, 0, top / 2), (w / n - .014, .10, top), orient="long_v", ref=1.8)
            for z in (.7, 2.2, 3.7):
                for y in (-1, 1):
                    L.box("sw1", (w * .48, y * .062, z), (w * .92, .02, .12))
                    for i in range(5):
                        L.box("sw1", (w * (.1 + .19 * i), y * .08, z), (.07, .03, .07))
        parts[name] = (L, tuple(P(s * 1.98, .06, 20.1)))
    # the drawbridge, down over the ditch, on two chains
    D = C.Builder()
    n = 12
    for i in range(n):
        z = 20.05 + 7.4 * (i + .5) / n
        box(D, "planks", -1.85, 1.85, .10, .20, z - 7.4 / n / 2 + .012, z + 7.4 / n / 2 - .012, orient="long", ref=2.0)
    for x in (-1.6, 0, 1.6):
        box(D, "wood", x - .12, x + .12, -.12, .10, 20.05, 27.45, orient="long", ref=2.0)
    for s in (-1, 1):
        box(D, "sw1", s * 1.86 - .03, s * 1.86 + .03, .06, .24, 20.05, 27.45)
        a, b = P(s * 1.72, .2, 26.4), P(s * 1.72, 6.6, 20.02)
        m = 34
        for i in range(m):
            t0, t1 = (i + .08) / m, (i + .92) / m
            sag = lambda t: Vector((0, 0, -1.1 * t * (1 - t)))                                                 # noqa: E731
            D.beam(a.lerp(b, t0) + sag(t0), a.lerp(b, t1) + sag(t1), .035 if i % 2 else .09, .09 if i % 2 else .035, tile="sw1", bevel=0)
    parts["bridge"] = (D, tuple(P(0, .1, 20.05)))
    # an iron torch on either side of the arch
    marks = []
    for i, s in enumerate((-1, 1)):
        x, z = s * 2.45, 20.12
        B.beam(P(x, 2.5, z - .1), P(x, 2.75, z + .28), .05, .05, tile="sw1", bevel=0)
        C.frustum(B, "wood", P(x, 2.35, z + .22), P(x, 3.0, z + .34), .035, .05, n=6)
        C.frustum(B, "sw1", P(x, 2.9, z + .32), P(x, 3.06, z + .35), .07, .10, n=8)
        marks.append((f"torch_{i}", tuple(P(x, 3.12, z + .36))))
    return parts, marks


def zones():
    """Where each wall's rows start and which battlements the rain runs from (castle_stone.lay)."""
    near = lambda x, z, r: lambda a, y, c: math.hypot(a - x, c - z) < r                                        # noqa: E731
    out = [dict(hit=near(x, z, 4.45), top=10.6, foot=-1.4, round=(x, z, 32)) for x, z in TOWERS]
    out.append(dict(hit=lambda a, y, c: near(*KEEP, 5.15)(a, y, c) and not (15.9 < a < 17.5 and c > -6.7), top=20.4, foot=-0.6, round=(*KEEP, 36)))
    out += [dict(hit=lambda a, y, c, s=s: math.hypot(a - s * 5, c - 18.6) < 3.65 and (abs(math.hypot(a - s * 5, c - 18.6) - 3.2) < .06 or y < .8 or y > 11), top=11.0, foot=-1.0, round=(s * 5, 18.6, 28)) for s in (-1, 1)]
    out.append(dict(hit=lambda a, y, c: abs(a) < 2.7 and 12.9 < c < 20.1, top=10.5, foot=-1.5, round=None))
    out.append(dict(hit=lambda a, y, c: math.hypot(a, c - 3) < 1.3 and y < 1.1, top=None, foot=-.9, round=None))      # the well
    out.append(dict(hit=lambda a, y, c: y < 8.01 and max(abs(a), abs(c)) > 15.9, top=8.0, foot=-1.0, round=None))
    out.append(dict(hit=lambda a, y, c: y > 0, top=None, foot=-.8, round=None))
    return out


def build():
    B = W.Builder()
    earthworks(B)
    curtain(B)
    parts = {}
    for i, (x, z) in enumerate(TOWERS):
        parts[f"pennant_{i}"] = cone_tower(B, x, z, i)
    keep(B)
    ranges(B)
    yard(B)
    more, marks = gate(B)
    parts.update(more)
    W.lay(B, zones())
    marks += [("smoke_point", tuple(P(14.2, 17.5, -1.1))), ("beacon", tuple(P(KEEP[0], 23.4, KEEP[1])))]
    return B, parts, marks


def extra(p, kd, n, rgb):
    r, g, b = rgb
    KD = bh.KIND
    if kd in (KD["stone"], KD["dress"]):
        q = 0.84 + 0.18 * bh.vnoise3(p, 1.7)
        if abs(n.z) < .5:
            q *= 0.80 + 0.20 * bh._sm(-.4, 2.6, p.z)
            q *= 1 - 0.12 * bh.vnoise3(Vector((p.x * 1.2, p.y * 1.2, p.z * .18)), 1.0)
        r, g, b = r * q, g * q * .995, b * q * .975
        if n.z > .5:                                                       # moss creeps over what lies flat and low
            m = max(0.0, bh.vnoise3(p, 0.9) * 1.6 - (.55 if p.z < 1 else .95))
            r, g, b = r * (1 - .42 * m), g * (1 - .20 * m), b * (1 - .55 * m)
    if kd == KD["slate"]:
        r, g, b = (v * (0.84 + 0.22 * bh.vnoise3(p, 1.3)) for v in (r, g, b))
    if kd == KD["earth"]:
        r, g, b = (v * (0.84 + 0.18 * bh.vnoise3(p, 2.4)) for v in (r, g, b))
        edge = min(18 - abs(p.x), 18 - abs(p.y))
        if edge < 0:
            r, g, b = r * .86, g * .92, b * .80
    if kd == KD["ground"]:
        r, g, b = (v * (0.80 + 0.24 * bh.vnoise3(p, 2.6)) for v in (r, g, b))
        if p.z < -.4:
            r, g, b = r * .86, g * .88, b * .86
    return tuple(min(1.0, max(0.0, v)) for v in (r, g, b))


def textures():
    P_ = PAL
    grass = (0.46, 0.50, 0.27)
    sand = K.mix(ST["ground"]["base"], C.palette("barracks")["yard"]["base"], .5)
    return {
        **{n: (lambda h, w, k=k, i=i: W.old_stone(h, w, LIME, own=i, kind=k)) for i, (n, k) in enumerate((
            ("stone", "wall"), ("stone_b", "wall"), ("stone_c", "wall"), ("runs", "runs"), ("runs_b", "runs"), ("moss", "moss"), ("moss_b", "moss"), ("dress", "dress")))},
        "slate": lambda h, w: W.old_slate(C.tex_slate(h, w, SLATE, rows=16)),
        "earth": lambda h, w: K.swatch("sand", h, w, tuple(v * .93 for v in sand)),
        "ground": lambda h, w: K.swatch("grass", h, w, grass),
        "planks": lambda h, w: C.tint(C.tex_planks(h, w), ST["timber"]["base"]),
        "red": lambda h, w: K.swatch("timber", h, w, K.mix(P_["door"]["base"], (0.52, 0.14, 0.09), .6), rot=1),
        "ridge": lambda h, w: K.swatch("clay", h, w, K.mix(P_["ridge"]["base"], (0.62, 0.28, 0.18), .6)),
        "thatch": lambda h, w: K.swatch("thatch", h, w, tuple(v * .92 for v in ST["thatch"]["base"])),
        "wood": lambda h, w: K.swatch("timber", h, w, tuple(v * .86 for v in ST["timber"]["base"])),
        "barrel": lambda h, w: K.swatch("timber", h, w, C.palette("lighthouse")["barrel"]["light"], rot=1),
        "flag": lambda h, w: np_full(h, w, (.55, .16, .10)),
        "rock": lambda h, w: K.swatch("rock", h, w, P_["step"]["light"]),
    }


def np_full(h, w, c):
    import numpy as np
    return np.full((h, w, 3), c)


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES, scale=4)
    bh.INSET = 6
    arr = C.atlas(textures())
    B, parts, marks = build()
    tris = K.export(B, parts, out, arr, lambda b: C.weather(b, extra, ground=0.3), markers=marks)
    Q.pack(out)
    print("CASTLE_TRIANGLES", tris)
    print("CASTLE_BYTES", os.path.getsize(out))
    print("CASTLE_OUT", out)


if __name__ == "__main__":
    main()
