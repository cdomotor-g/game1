"""The river barge, from docs/art/sheets/river-barge.md: a flat-bottomed box boat with a cargo heap, a stern shelter and one long steering oar.

    python tools/blender/ships/build_river_barge.py            # writes staged/river-barge.glb and checks it

Pieces that move: `sweep` (the oar) swings about Z and dips about X on its crutch; `pole-1` and `pole-2` lift off the deck; show `cargo-half` or `cargo-full` or
neither for the load. `river-barge-far` is the far copy.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ship_kit as S  # noqa: E402
from ship_kit import A, V, lerp  # noqa: E402
from air_kit import CAT, Part, Vector, X, Y, Z, beam, box, lathe, tube, panel, post, quad, prism  # noqa: E402

CFG = {
    "id": "river-barge", "seed": 23,
    "materials": {
        "planks": (A.tex_grain(1.7, 31, .16), "#8a7a66", 1.0, 256),
        "rail": (A.tex_grain(1.5, 12, .14), "#83725c", 1.0, 128),
        "deck": (A.tex_boards(4, .02, 14, True), "#94836c", 1.0, 128),
        "roof": (A.tex_grain(1.6, 8, .12), "#a68f73", 1.0, 128),
        "sack": ("canvas", "#a5855f", .8, 128),
        "sack2": ("canvas", "#927554", .8, 64),
        "barrel": (A.tex_grain(1.5, 17, .12), "#876b4d", .8, 64),
        "hoop": (A.tex_grain(1.2, 5, .1), "#5d4c3a", .5, 64),
        "oar": (A.tex_grain(1.3, 9, .08), "#b98f63", 1.0, 64),
        "endgrain": ("endgrain", "#a4835f", .4, 64),
        "rope": (A.C.tex_rope, "#6d5a45", .35),
        "net": (A.C.tex_rope, "#5e4d3b", .35, 64),
    },
    "stain": {"planks": (.26, 1.5), "rail": (.2, 1.6), "deck": (.24, 1.3), "roof": (.2, 1.2), "sack": (.16, .7)},
    "instead": ("cargo-half",), "floor": .5, "tris": 8000, "mb": 1.25,
    "sizes": [("bow to stern", "b['river-barge'][1].y - b['river-barge'][0].y", 11.05, .06), ("bottom under water", "lo.z", -.6, .035), ("roof above water", "b['river-barge'][1].z", 3.4, .05)],
}
A.begin(CFG)
PL, RA, DE, RF, SK, S2, BA, HO, OA, EG, RO, NE = (CAT[n] for n in ("planks", "rail", "deck", "roof", "sack", "sack2", "barrel", "hoop", "oar", "endgrain", "rope", "net"))
B = Part("river-barge")
rr = A.rng
DK, BT = 1.0, -.60                                                              # deck and bottom
RB = .66                                                                       # underside of the rubbing rail


def side(z, grow=0.0):
    """(half width, bow y, stern y) of the box at height z: the ends slope in to the bottom, the bow further than the stern."""
    t = (z - BT) / (DK - BT)
    return lerp(1.47, 1.70, t) + grow, lerp(-4.12, -5.32, t) - grow, lerp(4.52, 5.34, t) + grow


# ------------------------------------------------------------------ the box: four broad strakes a side, each lapped a finger over the next, on dark seams
STR = [BT, -.30, .02, .34, RB + .02]
size = (2.3, .33)
for k, (z0, z1) in enumerate(zip(STR, STR[1:])):
    g0 = .012 * (k % 2)
    a, b = side(z0, g0), side(z1 - .012, g0)
    B.tone = (.86, .95, .98, 1.02)[k]
    for sg in (1, -1):
        panel(B, PL, (sg * a[0], a[1], z0), (sg * a[0], a[2], z0), (sg * b[0], b[2], z1 - .012), (sg * b[0], b[1], z1 - .012), size, (sg, 0, 0), jitter=.09, off=k * .83 + (sg > 0) * .5)
    panel(B, PL, (-a[0], a[1], z0), (a[0], a[1], z0), (b[0], b[1], z1 - .012), (-b[0], b[1], z1 - .012), size, (0, -1, 0), jitter=.09, off=k * .6)
    panel(B, PL, (-a[0], a[2], z0), (a[0], a[2], z0), (b[0], b[2], z1 - .012), (-b[0], b[2], z1 - .012), size, (0, 1, 0), jitter=.09, off=k * 1.1)
B.tone = .45
i0, i1 = side(BT, -.012), side(RB, -.012)                                        # dark behind the seams
for sg in (1, -1):
    quad(B, PL, [(sg * i0[0], i0[1], BT), (sg * i0[0], i0[2], BT), (sg * i1[0], i1[2], RB), (sg * i1[0], i1[1], RB)], (sg, 0, 0))
for e in (1, 2):
    quad(B, PL, [(-i0[0], i0[e], BT), (i0[0], i0[e], BT), (i1[0], i1[e], RB), (-i1[0], i1[e], RB)], (0, -1 if e == 1 else 1, 0))
B.tone = .7
w, y0, y1 = side(BT)
quad(B, PL, [(-w, y0, BT), (w, y0, BT), (w, y1, BT), (-w, y1, BT)], (0, 0, -1))
B.tone = .93
for sg in (1, -1):                                                              # a post up each corner, on the slope, and frames down the side
    for e, n in ((1, -1), (2, 1)):
        p, q = side(BT + .055), side(RB)
        post(B, RA, (sg * (p[0] - .03), p[e] + n * -.08, BT + .055), (sg * (q[0] - .03), q[e] + n * -.08, RB), .22, .11, up=X, ends=False)
        post(B, RA, (sg * (p[0] - .10), p[e] + n * .0, BT + .055), (sg * (q[0] - .10), q[e] + n * .0, RB), .22, .07, up=Y, ends=False)
B.tone = 1.0

# the rubbing rail: a heavy square timber all round, blocked at the corners, pegged through
w, y0, y1 = side(DK)
RW, RH, RT = .20, .38, DK + .02
zc = RT - RH / 2
hx, ya, yb = 1.80 - RW / 2, -5.5 + RW / 2, 5.5 - RW / 2
for sg in (1, -1):
    post(B, RA, (sg * hx, ya + .3, zc), (sg * hx, yb - .3, zc), RW, RH, ends=False)
post(B, RA, (-hx + .3, ya, zc), (hx - .3, ya, zc), RW, RH, ends=False)
post(B, RA, (-hx + .3, yb, zc), (hx - .3, yb, zc), RW, RH, ends=False)
for sg in (1, -1):
    for y, n in ((ya, 1), (yb, -1)):
        box(B, RA, (sg * (hx - .11), y + n * .11, zc), (RW + .26, RW + .26, RH + .05))
        for d, c in (((sg, 0, 0), (sg * (hx + .12), y + n * .11, zc)), ((0, -n, 0), (sg * (hx - .11), y - n * .12, zc))):
            lathe(B, EG, c, d, Z, [(0, .045, .045), (.02, .038, .038)], sides=4, caps=(False, True))
    for i in range(9):                                                          # peg heads
        y = -4.45 + i * 1.11
        lathe(B, EG, (sg * 1.80, y, zc + (.06 if i % 2 else -.05)), (sg, 0, 0), Z, [(0, .045, .045), (.02, .038, .038)], sides=4, caps=(False, True))
for y, n in ((-5.5, -1), (5.5, 1)):
    for x in (-.95, -.05, .9):
        lathe(B, EG, (x, y, zc), (0, n, 0), Z, [(0, .045, .045), (.02, .038, .038)], sides=4, caps=(False, True))

# ------------------------------------------------------------------ the deck: boards across, with the plank ends showing at the rail
IX, IY0, IY1 = 1.60, -5.30, 5.30
panel(B, DE, (IX, IY0, DK), (IX, IY1, DK), (-IX, IY1, DK), (-IX, IY0, DK), (1.0, 1.6), (0, 0, 1), jitter=.10)
for sg in (1, -1):                                                              # a low coaming round the load
    post(B, RA, (sg * 1.22, -3.72, DK + .06), (sg * 1.22, 2.02, DK + .06), .10, .12)
for y in (-3.72, 2.02):
    post(B, RA, (-1.17, y, DK + .06), (1.17, y, DK + .06), .10, .12)


# ------------------------------------------------------------------ the mooring posts, rope turned round the foot, and coils on the deck
def bollard(x, y, h, r, turns):
    lathe(B, RA, (x, y, DK), Z, X, [(0, r, r), (h - .05, r * .96, r * .96), (h - .01, r * .84, r * .84)], sides=9)
    lathe(B, EG, (x, y, DK + h - .011), Z, X, [(0, r * .85, r * .85), (.004, 0, 0)], sides=9)
    for k in range(turns):
        A.ring_bar(B, RO, (x, y, DK + .05 + k * .062), Z + X * (.05 * (-1) ** k), r + .022, .032, seg=8, sides=3)


for sg in (1, -1):
    bollard(sg * 1.22, -4.72, .80, .155, 3)
for x, y in ((-1.28, 5.02), (1.28, 5.02), (1.36, 2.42)):
    bollard(x, y, .52, .115, 2)
for x, y, R in ((.45, -4.45, .30), (-1.30, 4.45, .22)):                             # a coil lying flat: rings inside rings, and a second layer on top
    for k, (q, z) in enumerate(((1.0, 0), (.74, 0), (.48, 0), (.84, 1))):
        A.ring_bar(B, RO, (x + .01 * k, y - .012 * k, DK + .034 + .052 * z), Z, R * q, .034, seg=10, sides=3)
tube(B, RO, [V(.45 + .30, -4.45, DK + .03), V(.86, -4.75, DK + .03), V(1.05, -4.80, DK + .05)], [.03] * 3, sides=4)

# the fenders: rope pears in canvas, hung over the rail
for sg in (1, -1):
    for y in (-1.95, 1.62):
        x = sg * 1.965
        lathe(B, SK, (x, y, .02), Z, X, [(0, .03, .03), (.03, .10, .10), (.13, .165, .165), (.24, .165, .165), (.36, .10, .10), (.42, .045, .045), (.45, .06, .06)], sides=8, caps=(True, True))
        A.ring_bar(B, RO, (x, y, .43), Z, .055, .018, seg=6, sides=3)
        tube(B, RO, [V(x, y, .45), V(sg * 1.875, y, .80), V(sg * 1.835, y, RT + .02), V(sg * 1.62, y, RT + .02)], [.022] * 4, sides=4)
        lathe(B, RA, (sg * 1.55, y - .16, RT + .03), Y, X, [(0, .03, .03), (.32, .03, .03)], sides=5, caps=(True, True))      # made fast on a wooden toggle

# ------------------------------------------------------------------ the shelter: four posts, plank sides to the waist, a curved plank roof, a bench
SX, SY0, SY1 = 1.10, 2.62, 4.42
EAVE, CROWN = 2.98, 3.36
for sg in (1, -1):
    for y in (SY0, SY1):
        post(B, RA, (sg * SX, y, DK), (sg * SX, y, EAVE - .02), .13, .13, up=Y)
        for a, b in (((sg * SX, y + (.52 if y == SY0 else -.52), EAVE - .01), (sg * SX, y + (.05 if y == SY0 else -.05), EAVE - .52)),):
            post(B, RA, b, a, .07, .09, up=X)
    post(B, RA, (sg * SX, SY0 - .22, EAVE + .02), (sg * SX, SY1 + .22, EAVE + .02), .12, .12)                       # the wall plate
    for k in range(3):                                                          # three boards a side, a seam between each
        z = DK + .08 + k * .30
        B.tone = (.9, 1.04, .97)[k]
        for d, n in ((.035, 1), (-.02, -1)):
            panel(B, PL, (sg * (SX + d), SY0 + .06, z), (sg * (SX + d), SY1 - .06, z), (sg * (SX + d), SY1 - .06, z + .285), (sg * (SX + d), SY0 + .06, z + .285), (1.9, .30), (sg * n, 0, 0), off=k * .7)
    B.tone = 1.0
    post(B, RA, (sg * (SX + .01), SY0 - .02, DK + .99), (sg * (SX + .01), SY1 + .02, DK + .99), .15, .06)            # its capping rail
for k in range(3):                                                              # the front, boarded to the waist too, against the load
    z = DK + .08 + k * .30
    B.tone = (.92, .99, 1.05)[k]
    for d, n in ((-.035, -1), (.02, 1)):
        panel(B, PL, (-SX + .06, SY0 + d, z), (SX - .06, SY0 + d, z), (SX - .06, SY0 + d, z + .285), (-SX + .06, SY0 + d, z + .285), (1.9, .30), (0, n, 0), off=k * .5)
B.tone = 1.0
post(B, RA, (-SX, SY0, DK + .99), (SX, SY0, DK + .99), .15, .06)
arc = lambda x, l=0.0: V(x, 0, EAVE + .06 + (CROWN - EAVE - .06) * (1 - (x / 1.34) ** 2) + l)
NR = 10
xs = [-1.36 + 2.72 * i / NR for i in range(NR + 1)]
for i, (a, b) in enumerate(zip(xs, xs[1:])):                                        # the roof: planks running fore and aft, bent to the beams
    p, q = arc(a), arc(b)
    n = V(-(q.z - p.z), 0, q.x - p.x).normalized()
    d = .006 * (i % 2)
    B.tone = rr.uniform(.90, 1.08)
    o = rr.uniform(0, 1.5)
    ys = (SY0 - .30 - rr.uniform(0, .05), SY1 + .30 + rr.uniform(0, .05))
    e = (q - p).normalized() * .006
    P0, P1 = p + e + n * (.02 + d), q - e + n * (.02 + d)
    for lo in (0, 1):
        u, v = (P0, P1) if not lo else (P0 - n * .045, P1 - n * .045)
        panel(B, RF, u + Y * ys[0], u + Y * ys[1], v + Y * ys[1], v + Y * ys[0], (1.9, .28), n * (1 if not lo else -1), off=o)
    for y, s in ((ys[0], -1), (ys[1], 1)):
        quad(B, RF, [P0 + Y * y, P1 + Y * y, P1 - n * .045 + Y * y, P0 - n * .045 + Y * y], (0, s, 0))
    if i in (0, NR - 1):
        u = P0 if i == 0 else P1
        quad(B, RF, [u + Y * ys[0], u + Y * ys[1], u - n * .045 + Y * ys[1], u - n * .045 + Y * ys[0]], (-1 if i == 0 else 1, 0, 0))
B.tone = .95
for y in (SY0, SY1):                                                             # the bent beams under it
    pts = [arc(x, -.075) + Y * y for x in (-1.22, -.62, 0, .62, 1.22)]
    A.bent(B, RA, pts, .10, .10, (0, 1, 0))
B.tone = 1.0
box(B, RF, (0, SY0 + .30, DK + .45), (1.94, .42, .05))                                # the bench
for x in (-.75, .75):
    box(B, RA, (x, SY0 + .30, DK + .21), (.08, .34, .42), skip=(0, 1))

# the crutch the oar lies in
CR = V(0, 5.34, 1.62)
post(B, RA, (0, 5.34, DK), (0, 5.34, CR.z - .18), .15, .13, up=Y)
for sg in (1, -1):
    post(B, RA, (sg * .045, 5.34, CR.z - .24), (sg * .115, 5.34, CR.z + .16), .06, .10, up=Y)
A.coil(B, RO, (0, 5.34, CR.z - .25), Z, .095, .02, turns=2, seg=6)

# ------------------------------------------------------------------ the steering oar: over the stern into the water, its handle under the roof
O = Part("sweep")
hd = V(.10, 3.70, 2.12)
d = (CR - hd).normalized()
at = lambda t: hd + d * t
L = 5.75
tube(O, OA, [at(0), at(.10), at(.12), at(.62), at(.64), at(1.7), at(4.1)], [.030, .030, .024, .026, .044, .052, .046], sides=7, caps=(True, True))
w = Vector((0, d.z, -d.y)).normalized()                                          # the blade stands on edge
bl = [(3.75, .06), (4.05, .13), (4.7, .17), (5.55, .185), (L, .14)]
for sd in (1, -1):
    for (t0, w0), (t1, w1) in zip(bl, bl[1:]):
        O.tone = 1.0
        A.uvquad(O, OA, [at(t0) - w * w0 + X * .022 * sd, at(t1) - w * w1 + X * .016 * sd, at(t1) + w * w1 + X * .016 * sd, at(t0) + w * w0 + X * .022 * sd],
                 [(0, t0 / 2 % 1 * .4), (0, t0 / 2 % 1 * .4 + .3), (.8, t0 / 2 % 1 * .4 + .3), (.8, t0 / 2 % 1 * .4)], X * sd)
for sg in (1, -1):
    e = [at(t) + w * k * sg for t, k in bl]
    for (p, q, (t0, _), (t1, _)) in zip(e, e[1:], bl, bl[1:]):
        quad(O, OA, [p + X * .022, p - X * .022, q - X * .016, q + X * .016], w * sg)
quad(O, OA, [at(L) + w * .14 + X * .016, at(L) - w * .14 + X * .016, at(L) - w * .14 - X * .016, at(L) + w * .14 - X * .016], d)
A.coil(O, RO, CR, d, .060, .016, turns=3, seg=6)

# ------------------------------------------------------------------ two poles along the port and starboard sides, on their chocks
poles = {}
for i, sg in ((1, 1), (2, -1)):
    P = Part("pole-%d" % i)
    a, b = V(sg * 1.42, -3.85, DK + .115), V(sg * 1.44, 1.95, DK + .115)
    tube(P, OA, [a, a.lerp(b, .5), b], [.036, .042, .036], sides=6, caps=(True, False))
    lathe(P, HO, b, Y, X, [(0, .045, .045), (.12, .045, .045), (.24, .012, .012)], sides=6, caps=(True, True))
    poles[P.name] = (P, tuple(a.lerp(b, .5)))
    for y in (-3.2, 1.3):
        box(B, RA, (sg * 1.43, y, DK + .035), (.17, .10, .07), skip=(0,))
        box(B, RA, (sg * 1.36, y, DK + .10), (.03, .08, .08), skip=(0,))
        box(B, RA, (sg * 1.50, y, DK + .10), (.03, .08, .08), skip=(0,))


# ------------------------------------------------------------------ the load: sacks and barrels in a long low heap, under a rope net
def sack(P, c, s, yaw=0.0, tone=1.0, cat=None):
    """A bundle in canvas: a square parcel, creased (flat faces, uneven corners), with a rope round it each way."""
    c = Vector(c)
    sx, sy, sz = (q / 2 for q in s)
    R = A.Matrix.Rotation(yaw, 3, "Z")
    n, q = 10, 7.0

    def at(a, k, h, rough=0.0):
        ca, sa = math.cos(a), math.sin(a)
        m = (abs(ca) ** q + abs(sa) ** q) ** (-1 / q) * k
        w = [rough * rr.uniform(-1, 1) for _ in range(3)] if rough else (0, 0, 0)
        return c + R @ V(ca * m * sx + w[0], sa * m * sy + w[1], h * sz + w[2])
    ring = [[P.bm.verts.new(at(2 * math.pi * (i + .5) / n, k, h, .026 if h > -.9 else 0)) for i in range(n)]
            for h, k in ((-1.0, .93), (-.25, 1.0), (.55, .97), (.93, .80))]
    top = P.bm.verts.new(at(0, 0, .98))
    was, P.smooth, t0 = P.smooth, False, P.tone
    P.tone = tone
    for a, b in zip(ring, ring[1:]):
        for i in range(n):
            j = (i + 1) % n
            for f in (([a[i], a[j], b[j]], [a[i], b[j], b[i]]) if rr.random() < .5 else ([a[i], a[j], b[i]], [a[j], b[j], b[i]])):
                P.face(f, cat or SK, c)
    for i in range(n):
        P.face([ring[-1][i], ring[-1][(i + 1) % n], top], cat or SK, c)
    P.smooth, P.tone = was, t0
    for along, off in ((0, rr.uniform(-.18, .18)), (1, rr.uniform(-.18, .18))):       # the ties, one each way
        L, W = (sx, sy) if along == 0 else (sy, sx)
        pts = [(-1.03, -.8), (-1.02, .60), (-.78, 1.02), (.78, 1.02), (1.02, .60), (1.03, -.8)]
        tube(P, RO, [c + R @ (V(u * L, off * W, h * sz) if along == 0 else V(off * W, u * L, h * sz)) for u, h in pts], [.018] * 6, sides=3)


def cask(P, c, r, h, axis=Z, tone=1.0):
    c, axis = Vector(c), Vector(axis).normalized()
    f = c - axis * h / 2
    u = X if abs(axis.x) < .9 else Y
    t0, P.tone = P.tone, tone
    lathe(P, BA, f, axis, u, [(0, r * .84, r * .84), (h * .3, r * .98, r * .98), (h * .7, r * .98, r * .98), (h, r * .84, r * .84)], sides=9)
    for t in ((h - .035,) if axis == Z else (.035, h - .035)):
        lathe(P, EG, f + axis * t, axis, u, [(0, r * .84, r * .84), (.001, 0, 0)], sides=9)
    for t, k in ((h * .27, .985), (h * .67, .985), (h - .09, .89)):
        lathe(P, HO, f + axis * t, axis, u, [(0, r * k + .012, r * k + .012), (.05, r * k + .012, r * k + .012)], sides=9)
    P.tone = t0


def heap(name, items, net):
    P = Part(name)
    for it in items:
        k, c = it[0], it[1]
        if k == "s":
            sack(P, c, it[2], it[3], rr.uniform(.86, 1.10), SK if len(it) < 5 else S2)
        else:
            cask(P, c, it[2], it[3], it[4] if len(it) > 4 else Z, rr.uniform(.88, 1.08))
    # the net: ropes thrown over it, following the top of what is there
    tops = [(it[1][0], it[1][1], (it[2][0] / 2, it[2][1] / 2, it[1][2] + it[2][2] / 2) if it[0] == "s" else
             (it[2], it[2] if len(it) < 5 else it[3] / 2, it[1][2] + (it[3] / 2 if len(it) < 5 else it[2]))) for it in items]

    def h(x, y):
        z = DK + .02
        for cx, cy, (a, b, t) in tops:
            q = max(abs(x - cx) / a, abs(y - cy) / b)
            if q < 1:
                z = max(z, t + .03)
            elif q < 1.2:
                z = max(z, lerp(t + .03, DK + .02, (q - 1) * 5))
        return z
    Y0, Y1 = net

    def over(p0, p1, n=26):
        """A rope pulled tight over the load from p0 to p1: the upper hull of what lies under it, as [(t, z)]."""
        q = [(0.0, p0[2])] + [(i / n, h(lerp(p0[0], p1[0], i / n), lerp(p0[1], p1[1], i / n))) for i in range(1, n)] + [(1.0, p1[2])]
        out = []
        for t, z in q:
            while len(out) > 1 and (out[-1][1] - out[-2][1]) * (t - out[-2][0]) <= (z - out[-2][1]) * (out[-1][0] - out[-2][0]):
                out.pop()
            out.append((t, z))
        keep = [out[0]]                                                         # a turn or two, not every bump
        for k in range(1, len(out) - 1):
            if out[k][0] - keep[-1][0] > .09:
                keep.append(out[k])
        return keep + [out[-1]]
    NY = round((Y1 - Y0) / .52)
    ys = [lerp(Y0 + .12, Y1 - .12, j / NY) for j in range(NY + 1)]
    xs = (-.62, 0.02, .66)
    cross = []
    for y in ys:                                                                # ropes across, made fast on deck; then ropes along, tied to each as it crosses
        end = y in (ys[0], ys[-1])
        c = [(0, DK + .04), (1, DK + .04)] if end else over((-1.14, y, DK + .03), (1.14, y, DK + .03))
        cross.append(lambda x, c=c: next(lerp(z0, z1, ((x + 1.14) / 2.28 - t0) / (t1 - t0)) for (t0, z0), (t1, z1) in zip(c, c[1:]) if (x + 1.14) / 2.28 <= t1 + 1e-9))
        tube(P, NE, [V(-1.14 + 2.28 * t, y, z) for t, z in c], [.021] * len(c), sides=3)
        for sg in (1, -1):
            A.knot(P, V(sg * 1.14, y, DK + .05), .05, "net")
    for x in xs:
        pts = [V(x, ys[0], cross[0](x))]
        for j in range(NY):
            p, q = (x, ys[j], cross[j](x)), (x, ys[j + 1], cross[j + 1](x))
            o = over(p, q, 10)
            pts += [V(x, lerp(p[1], q[1], t), z) for t, z in (o[1:2] + o[-1:] if len(o) > 2 else o[-1:])]
        tube(P, NE, pts, [.021] * len(pts), sides=3)
    return P


half = [("c", (-.72, -2.75, DK + .42), .33, .84), ("c", (.02, -2.95, DK + .42), .33, .84), ("s", (.76, -2.75, DK + .24), (.72, .95, .50), .1),
        ("s", (-.62, -1.80, DK + .28), (.90, .85, .56), .3), ("c", (.35, -2.02, DK + .42), .33, .84), ("s", (.70, -1.20, DK + .25), (.80, .80, .50), -.2, 1),
        ("s", (-.45, -.95, DK + .26), (1.0, .80, .52), -.1), ("s", (.10, -1.35, DK + .70), (.80, .75, .44), .5), ("s", (-.60, -2.0, DK + .74), (.75, .70, .40), 1.2, 1)]
full = [("c", (-.74, -3.18, DK + .42), .34, .84), ("s", (.02, -3.20, DK + .24), (.72, .80, .50), .1), ("c", (.76, -3.12, DK + .42), .34, .84),
        ("s", (-.72, -2.25, DK + .30), (.85, .95, .60), .15), ("c", (.05, -2.38, DK + .42), .36, .84), ("s", (.76, -2.20, DK + .28), (.80, .95, .56), -.1, 1),
        ("c", (-.74, -1.35, DK + .42), .36, .84), ("s", (.02, -1.40, DK + .28), (.80, .95, .56), .2), ("c", (.76, -1.32, DK + .42), .35, .84),
        ("s", (-.70, -.42, DK + .30), (.90, .90, .60), -.15, 1), ("c", (.06, -.48, DK + .42), .36, .84), ("s", (.76, -.40, DK + .28), (.82, .92, .56), .1),
        ("s", (-.72, .52, DK + .30), (.86, .95, .60), .1), ("s", (.05, .45, DK + .28), (.82, .92, .56), -.2), ("c", (.76, .52, DK + .42), .35, .84),
        ("s", (-.60, 1.45, DK + .32), (1.0, .90, .64), .05), ("s", (.52, 1.45, DK + .32), (1.10, .90, .64), -.05, 1),
        ("s", (-.30, -1.95, DK + .80), (.85, .80, .44), .4), ("c", (.42, -.98, DK + 1.12), .33, .80, Y), ("s", (-.38, -.55, DK + .82), (.9, .8, .46), .2),
        ("s", (.40, .10, DK + .80), (.9, .8, .46), -.3, 1), ("c", (-.36, .52, DK + .98), .34, .80), ("s", (.10, 1.30, DK + .92), (1.05, .8, .48), .1)]
CF, CH = heap("cargo-full", full, (-3.66, 1.96)), heap("cargo-half", half, (-3.45, -.45))

# ------------------------------------------------------------------ the far copy
F = Part("river-barge-far")
F.smooth = False
a, b = side(BT), side(RB)
for sg in (1, -1):
    A.uvquad(F, PL, [(sg * a[0], a[1], BT), (sg * a[0], a[2], BT), (sg * b[0], b[2], RB), (sg * b[0], b[1], RB)], [(0, 0), (1, 0), (1, 1), (0, 1)], (sg, 0, 0))
for e, n in ((1, -1), (2, 1)):
    A.uvquad(F, PL, [(-a[0], a[e], BT), (a[0], a[e], BT), (b[0], b[e], RB), (-b[0], b[e], RB)], [(0, 0), (1, 0), (1, 1), (0, 1)], (0, n, 0))
box(F, RA, (0, 0, (RB + RT) / 2), (3.6, 11.0, RT - RB), skip=(1,))
panel(F, DE, (1.8, -5.5, RT), (1.8, 5.5, RT), (-1.8, 5.5, RT), (-1.8, -5.5, RT), (2.0, 3.6), (0, 0, 1))
for x, y, h, r in ((1.22, -4.72, .8, .15), (-1.22, -4.72, .8, .15), (1.28, 5.02, .5, .11), (-1.28, 5.02, .5, .11), (0, 5.34, .72, .08)):
    box(F, RA, (x, y, DK + h / 2), (r * 2, r * 2, h), skip=(0,))
for i, (y, sx, sy, h) in enumerate(((-2.9, 2.1, 1.1, .72), (-1.8, 2.2, 1.2, 1.05), (-.6, 2.2, 1.3, 1.28), (.6, 2.2, 1.2, 1.25), (1.55, 2.1, .9, 1.05))):
    F.tone = (.95, 1.05, .9, 1.0, .92)[i]
    lathe(F, SK if i % 2 else BA, (0, y, DK), Z, X, [(0, sx / 2, sy / 2), (h * .6, sx / 2 * .95, sy / 2 * 1.05), (h, sx * .3, sy * .36)], sides=8, caps=(False, True))
F.tone = 1.0
for sg in (1, -1):
    for y in (SY0, SY1):
        box(F, RA, (sg * SX, y, (DK + EAVE) / 2), (.13, .13, EAVE - DK), skip=(0, 1))
    box(F, PL, (sg * SX, (SY0 + SY1) / 2, DK + .5), (.08, SY1 - SY0, 1.0), skip=(0,))
box(F, PL, (0, SY0, DK + .5), (2.2, .08, 1.0), skip=(0,))
fx = (-1.36, -.7, 0, .7, 1.36)
for p, q in zip(fx, fx[1:]):
    for l in (.03, -.03):
        A.uvquad(F, RF, [arc(p, l) + Y * (SY0 - .3), arc(q, l) + Y * (SY0 - .3), arc(q, l) + Y * (SY1 + .3), arc(p, l) + Y * (SY1 + .3)], [(0, 0), (0, 1), (1, 1), (1, 0)], (0, 0, l))
tube(F, OA, [at(0), at(3.9)], [.04, .05], sides=4)
A.uvquad(F, OA, [at(3.8) - w * .1, at(L) - w * .17, at(L) + w * .17, at(3.8) + w * .1], [(0, 0), (0, 1), (1, 1), (1, 0)])

pieces = {"river-barge": (B, (0, 0, 0)), "sweep": (O, tuple(CR)), "cargo-full": (CF, (0, -.85, DK)), "cargo-half": (CH, (0, -1.95, DK))}
pieces.update(poles)
empties = {"helm": (.42, 3.86, DK), "gangway": (1.8, -4.1, RT), "bow": (0, -5.5, RT), "stern": (0, 5.5, RT)}
CFG["moving_out"] = ("cargo-half",)
sys.exit(0 if S.end(CFG, pieces, empties, F) else 1)
