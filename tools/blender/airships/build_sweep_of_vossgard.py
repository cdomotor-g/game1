"""The Sweep of Vossgard (VEH-17), from docs/art/sheets/sweep-of-vossgard.md: the rowed airship, an open clinker boat under a patched, many-sided bag.

    python tools/blender/airships/build_sweep_of_vossgard.py            # writes staged/sweep-of-vossgard.glb and checks it

Pieces that move: `oar-l1` to `-l4` and `oar-r1` to `-r4` swing on their rowlocks (their origins; about Z to row, about Y to dip, 75 degrees aft to stow);
`spar-lower` swings about X on the bow hinge and carries `sail`; `rudder` and `tiller` turn about Z; `propeller` about Y; the `lever-*` lean about X;
`sandbag-1` to `-6` and `rope-ladder` drop away. One sail only, on the left (+X) side. The upper edge of the sail is laced to a spar that does not move,
so the lower spar swings a few degrees and no more (or the game draws the sail itself).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import air_kit as A  # noqa: E402
from air_kit import CAT, Part, Vector, X, Y, Z, beam, box, lathe, tube, sweep, panel, quad  # noqa: E402

boards = A.tex_boards(3, 0.02, 21, False)
CFG = {
    "id": "sweep-of-vossgard", "seed": 17,
    "materials": {
        "sailcloth": (A.tex_stitched, "#dca55e", 1.0, 256),
        "planks": (lambda h, w, i: np.rot90(boards(w, h, i)).copy(), "#99836a", 1.0, 256),
        "sail": (A.tex_stitched, "#827c65", 1.0, 128),
        "patch": (A.tex_stitched, "#9b8a6d", 1.0, 64),
        "blue": (A.tex_stitched, "#6b7279", 1.0, 64),
        "timber": (A.tex_grain(1.8), "#93775a", 1.1),
        "red": (A.tex_grain(1.4, 22), "#8d5040", 1.0),
        "iron": ("iron", "#46423d", 0.7),
        "ironblue": ("iron", "#626a71", 0.7),
        "canvas": ("canvas", "#96876d", 0.8, 64),
        "rope": (A.C.tex_rope, "#75624a", 0.35),
        "brass": ("iron", "#a58452", 0.5, 64),
    },
    "stain": {"sailcloth": (.20, 1.9), "planks": (.24, 1.2), "sail": (.20, 1.1), "patch": (.2, .6), "timber": (.16, 1.7)},
    "floor": .55, "tris": 13000, "mb": 1.25,
    "sizes": [("nose to tail", "hi.y - lo.y", 14.1, 0.1), ("oars out", "hi.x - lo.x", 9.0, 0.25), ("skids to top", "hi.z", 8.2, 0.08), ("on the ground", "lo.z", 0.0, 0.01)],
}
A.begin(CFG)
SC, PL, SA, PA, BL, TI, RE, IR, IB, CA, RO, BR = (CAT[n] for n in ("sailcloth", "planks", "sail", "patch", "blue", "timber", "red", "iron", "ironblue", "canvas", "rope", "brass"))
B = Part("sweep-of-vossgard")
rr = A.rng
u01 = A.W.clamp
V = lambda *p: Vector(p)

# ------------------------------------------------------------------ the bag: twelve flat sides, a straight middle and long pointed ends
CZ, SIDES = 6.40, 12
PROF = [(-6.82, .14), (-5.95, .74), (-5.10, 1.26), (-4.72, 1.46), (-4.05, 1.78), (-3.0, 1.82), (-1.95, 1.83), (-1.45, 1.83), (-.40, 1.83), (.65, 1.83), (1.70, 1.83), (2.75, 1.82), (3.75, 1.78), (4.75, 1.28), (5.80, .68), (6.78, .12)]
PROF = [(y, r * .965) for y, r in PROF]
BLUE = (2, 6)                                                                   # the two slate-blue bands: between stations 2 and 3, 6 and 7


def rad(y):
    for (y0, r0), (y1, r1) in zip(PROF, PROF[1:]):
        if y0 <= y <= y1:
            return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
    return PROF[0][1] if y < 0 else PROF[-1][1]


def bagpt(y, k, lift=0.0):
    """On the bag at y; k counts the corners round from the top, and may fall between two."""
    f = math.floor(k)
    q = []
    for j in (f, f + 1):
        a = math.pi / 2 - 2 * math.pi * j / SIDES
        q.append(V((rad(y) + lift) * math.cos(a), y, CZ + (rad(y) + lift) * math.sin(a)))
    return q[0].lerp(q[1], k - f)


for i, ((y0, _), (y1, _)) in enumerate(zip(PROF, PROF[1:])):
    for k in range(SIDES):
        a, b, c, d = bagpt(y0, k), bagpt(y0, k + 1), bagpt(y1, k + 1), bagpt(y1, k)
        m = (a + b + c + d) / 4 - V(0, (y0 + y1) / 2, CZ)
        A.uvquad(B, BL if i in BLUE else SC, [a, b, c, d], [(0, 0), (1, 0), (1, 1), (0, 1)], V(m.x, 0, m.z), rr.uniform(.90, 1.08) * (.93 if k in (4, 5, 6, 7) else 1))
for y, k, w, h, c in ((.05, 1.5, .5, .62, PA), (2.1, 2.45, .6, .5, PA), (3.2, 1.4, .55, .5, SA), (-3.6, 1.6, .5, .45, PA), (1.2, 3.55, .55, .4, PA), (-2.5, 2.5, .42, .5, PA),
                      (-.9, 9.5, .6, .6, SA), (1.3, 10.5, .5, .5, PA), (2.6, 9.4, .55, .6, PA), (-2.6, 10.4, .5, .5, PA), (-4.4, 9.5, .3, .5, PA), (3.1, 8.5, .6, .45, SA), (0.2, 0.5, .6, .6, PA)):   # patches
    side = rad(y) * 2 * math.sin(math.pi / SIDES)
    dk = min(.42, h / side / 2)
    pts = [bagpt(y - w / 2, k - dk, .02), bagpt(y - w / 2, k + dk, .02), bagpt(y + w / 2, k + dk, .02), bagpt(y + w / 2, k - dk, .02)]
    m = sum(pts, Vector()) / 4 - V(0, y, CZ)
    A.uvquad(B, c, pts, [(0, 0), (1, 0), (1, 1), (0, 1)], m, rr.uniform(.92, 1.1))
GIRTH = [-5.10, -4.05, -3.0, -1.95, -.40, .65, 1.70, 2.75, 3.75, 4.75]
for y in GIRTH:                                                                 # rope girths, knotted along the ridge
    tube(B, RO, [bagpt(y, k, .012) for k in range(SIDES + 1)], [.022] * (SIDES + 1), sides=3)
    A.knot(B, bagpt(y, 0, .02), .055)
for k in (0, 2, 4, 6, 8, 10):                                                     # and ropes from nose to tail
    tube(B, RO, [bagpt(y, k, .012) for y in (-6.7, -4.05, 3.75, 6.7)], [.020] * 4, sides=3)
    for y in GIRTH[1:-1:2]:
        if k in (2, 10):
            A.knot(B, bagpt(y, k, .02), .045)
lathe(B, IR, (0, -6.99, CZ), Y, X, [(0, .10, .10), (.08, .13, .13), (.11, .16, .16), (.17, .17, .17), (.32, .255, .255), (.35, .275, .275), (.38, .23, .23)], sides=12, caps=(True, False))
A.ring_bar(B, IR, (0, -6.99, CZ), Z, .075, .022, seg=10, sides=4)
lathe(B, IR, (0, 7.02, CZ), -Y, X, [(0, .0, .0), (.02, .05, .05), (.07, .06, .06), (.11, .03, .03), (.14, .12, .12), (.30, .19, .19), (.50, .27, .27), (.53, .24, .24)], sides=12, caps=(False, False))

# ------------------------------------------------------------------ the boat: a clinker hull up to the wale, and a plank bulwark standing on it
S0, S1 = -6.0, 5.42
stem = lambda t: -6.0 + 1.75 * (1 - t) ** 2.2                                      # y of the stem at height share t (0 keel, 1 wale)
stern = lambda t: 5.05 + .37 * t
ROWS = [(0, .06), (.16, .58), (.34, .94), (.54, 1.16), (.76, 1.27), (1.0, 1.30)]     # (share of the height, half width amidships)
ST = [0, .035, .09, .16, .25, .36, .50, .66, .82, .93, 1.0]                         # stations from stem to stern


def wale_z(s):
    return 1.78 + 1.17 * max(0.0, 1 - s / .30) ** 1.7 + .10 * max(0.0, (s - .8) / .2) ** 1.5


def keel_z(s):
    return .42 + .06 * max(0, (s - .8) / .2)


def hull(t, w, s, grow=0.0):
    bow = u01(s / .36)
    f = (1 - (1 - bow) ** 2.1) * (1 - (.52 - .26 * t) * max(0.0, (s - .62) / .38) ** 1.8)
    x = max(.045, (w + grow) * f)
    z = keel_z(s) + (wale_z(s) - keel_z(s)) * t
    return V(x, stem(t) + (stern(t) - stem(t)) * s, z)


psize = (1.9, .62)
for sg in (1, -1):
    m = lambda p: V(p.x * sg, p.y, p.z)
    for (t0, w0), (t1, w1) in zip(ROWS, ROWS[1:]):                                    # each strake stands a little proud of the one below it
        for s0, s1 in zip(ST, ST[1:]):
            lo0, lo1, hi0, hi1 = hull(t0, w0, s0, .028), hull(t0, w0, s1, .028), hull(t1, w1, s0), hull(t1, w1, s1)
            mid = (lo0 + lo1 + hi0 + hi1) / 4
            B.tone = .84 + .22 * t1
            half = (hi0 - lo0).length > .3
            panel(B, PL, m(lo0), m(lo1), m(hi1), m(hi0), psize, V(sg * 1.0, -.6 if s0 < .15 else 0, -.25), jitter=.07, off=(s0 * 11.4))
            if t0 > 0 and .03 < s0:
                quad(B, PL, [m(hull(t0, w0, s0)), m(hull(t0, w0, s1)), m(lo1), m(lo0)], (0, 0, -1))
    B.tone = .72
    for s0, s1 in zip(ST[2:], ST[3:]):                                                # the inside of the hull, above the floor
        a, b, c, d = (hull(t, w, s, -.09) for t, w, s in ((.34, .94, s0), (.34, .94, s1), (1, 1.30, s1), (1, 1.30, s0)))
        quad(B, PL, [m(a), m(b), m(c), m(d)], (-sg, 0, 0))
    B.tone = 1.0
    wp = [hull(1, 1.30, s, .035) for s in ST]
    sweep(B, RE, [m(p) for p in wp], [(X, Z)] * len(wp), .045, .065)                     # the wale: a painted timber rail with an iron strip
    tube(B, IR, [m(p + V(.045, 0, .045)) for p in wp[2:]], [.018] * len(wp[2:]), sides=3)
B.tone = 1.0
# keel, stem and sternpost
kp = [hull(1 - i / 7, .05, 0) for i in range(8)] + [V(0, y, keel_z((y + 4.2) / 9.2) - .02) for y in (-2.5, 0, 2.5)] + [V(0, 5.08, .46)]
for p in kp:
    p.x = 0
sweep(B, TI, [p + V(0, -.03, -.03) for p in kp], [(X, A.W.Vector((0, 1, 0)) if i < 5 else Z) for i in range(len(kp))], .055, .075)
beam(B, TI, (0, 5.12, .42), (0, 5.52, 2.0), .12, .12, up=Y)
# the transom
tr = [hull(t, w, 1.0) for t, w in ROWS]
for p, q in zip(tr, tr[1:]):
    panel(B, PL, V(-p.x, p.y, p.z), p, q, V(-q.x, q.y, q.z), psize, (0, 1, 0))
    quad(B, PL, [V(-p.x, p.y - .08, p.z), p - V(0, .08, 0), q - V(0, .08, 0), V(-q.x, q.y - .08, q.z)], (0, -1, 0))

RAIL = 2.78
BY0, BY1 = -4.25, 5.40
OAR_Y = [-3.05, -1.30, .45, 2.20]


def bul(y):
    """Half width of the bulwark at y."""
    s = (y - stem(1)) / (stern(1) - stem(1))
    return min(1.14, hull(1, 1.30, s).x - .12)


by = [BY0, -3.6, -2.2, 0, 2.6, 4.0, BY1]
for sg in (1, -1):
    for y0, y1 in zip(by, by[1:]):
        x0, x1 = bul(y0), bul(y1)
        holes = [(y - .17 - y0, y + .17 - y0, .10, .42) for y in OAR_Y if y0 < y < y1]
        zb = lambda y: wale_z((y - S0) / (S1 - S0)) + .02
        for d, n, tone in ((0, 1, 1.0), (-.06, -1, .82)):
            B.tone = tone
            panel(B, PL, (sg * (x0 + d), y0, zb(y0)), (sg * (x1 + d), y1, zb(y1)), (sg * (x1 + d - .02), y1, RAIL), (sg * (x0 + d - .02), y0, RAIL), (1.9, .50), (sg * n, 0, 0), holes=holes, off=y0 - BY0)
        B.tone = .9
        quad(B, TI, [(sg * x0, y0, zb(y0)), (sg * x1, y1, zb(y1)), (sg * (x1 + .14), y1, zb(y1)), (sg * (x0 + .14), y0, zb(y0))], (0, 0, 1))   # the ledge
        B.tone = 1.0
        beam(B, TI, (sg * (x0 - .04), y0, RAIL + .02), (sg * (x1 - .04), y1, RAIL + .02), .15, .07, ends=False)
    for y in OAR_Y:                                                             # the port's edge, and the rowlock on its iron plate
        x = bul(y)
        for a, b in (((y - .17, 1.90), (y + .17, 1.90)), ((y + .17, 1.90), (y + .17, 2.22)), ((y + .17, 2.22), (y - .17, 2.22)), ((y - .17, 2.22), (y - .17, 1.90))):
            beam(B, IB, (sg * (x - .03), a[0], a[1]), (sg * (x - .03), b[0], b[1]), .035, .12, up=X, ends=False)
        box(B, IB, (sg * 1.355, y, 1.62), (.03, .50, .20))
        for dy in (-.17, .17):
            A.rivet(B, IR, (sg * 1.372, y + dy, 1.62), (sg, 0, 0), .05, .02)
        box(B, IB, (sg * 1.33, y, 1.80), (.12, .20, .05))
    for y, z0 in ((-4.10, 1.80), (3.55, 1.80)):                                    # upright straps on the bulwark
        box(B, IB, (sg * (bul(y) + .012), y, 2.32), (.02, .13, .92), skip=(5,) if sg > 0 else (3,))
        for z in (1.98, 2.32, 2.66):
            A.rivet(B, IR, (sg * (bul(y) + .024), y, z), (sg, 0, 0), .04, .016)
    for s in (.20, .845):                                                       # and round the hull
        pts = [hull(t, w, s, .040) for t, w in ROWS[1:]]
        sweep(B, IB, [V(sg * p.x, p.y, p.z) for p in pts], [(Y, (V(sg, 0, -.5) if t < .5 else V(sg, 0, 0)).normalized()) for t, w in ROWS[1:]], .075, .03)
        for p in pts[1:]:
            A.rivet(B, IR, (sg * (p.x + .02), p.y, p.z - .03), (sg, 0, 0), .04, .016)
x0 = bul(BY0)
B.tone = .95
for y, n in ((BY0, -1), (BY0 + .06, 1)):
    panel(B, PL, (-x0, y, 1.9), (x0, y, 1.9), (x0 - .02, y, RAIL), (-x0 + .02, y, RAIL), (1.9, .50), (0, n, 0))
B.tone = 1.0
beam(B, TI, (-x0 - .02, BY0 + .02, RAIL + .02), (x0 + .02, BY0 + .02, RAIL + .02), .13, .07)
x1 = bul(BY1)
for y, n in ((BY1 + .02, 1), (BY1 - .06, -1)):
    panel(B, PL, (-x1, y, 1.86), (x1, y, 1.86), (x1 - .02, y, RAIL), (-x1 + .02, y, RAIL), (1.9, .50), (0, n, 0))
beam(B, TI, (-x1 - .10, BY1 - .02, RAIL + .03), (x1 + .10, BY1 - .02, RAIL + .03), .16, .10)
for sg in (1, -1):                                                              # rust-red knees at the stern corners
    beam(B, RE, (sg * (x1 + .02), BY1 + .02, 1.95), (sg * (x1 + .02), BY1 - .30, RAIL - .05), .05, .10, up=Y)
    box(B, RE, (sg * (x1 - .16), BY1 + .035, RAIL - .14), (.38, .04, .09))
# foredeck: planks from the bulkhead to the stem
fs = [.02, .06, .11, .155]
for s0, s1 in zip(fs, fs[1:]):
    p, q = hull(.93, 1.29, s0), hull(.93, 1.29, s1)
    B.tone = rr.uniform(.85, 1.0)
    quad(B, TI, [V(-p.x, p.y, p.z), p, q, V(-q.x, q.y, q.z)], (0, 0, 1))
B.tone = 1.0

# ------------------------------------------------------------------ inside: floor, benches, the steering deck
FLOOR, HELM = .88, 1.48
DY0, DY1 = 2.95, 5.32
inner = lambda y, z: hull(u01((z - .42) / 1.36), np.interp((z - .42) / 1.36, [r[0] for r in ROWS], [r[1] for r in ROWS]), (y - S0) / (S1 - S0)).x - .08
ys = [-4.15 + (DY0 + 4.15) * i / 10 for i in range(11)]
for y0, y1 in zip(ys, ys[1:]):
    B.tone = rr.uniform(.74, .92)
    a, b = inner(y0, FLOOR), inner(y1, FLOOR)
    quad(B, TI, [(-a, y0, FLOOR), (a, y0, FLOOR), (b, y1, FLOOR), (-b, y1, FLOOR)], (0, 0, 1))
ys = [DY0 + (DY1 - DY0) * i / 7 for i in range(8)]
for y0, y1 in zip(ys, ys[1:]):
    B.tone = rr.uniform(.88, 1.06)
    a, b = inner(y0, HELM), inner(y1, HELM)
    quad(B, TI, [(-a, y0, HELM), (a, y0, HELM), (b, y1, HELM), (-b, y1, HELM)], (0, 0, 1))
B.tone = .85
panel(B, PL, (-inner(DY0, FLOOR), DY0, FLOOR), (inner(DY0, FLOOR), DY0, FLOOR), (inner(DY0, HELM), DY0, HELM), (-inner(DY0, HELM), DY0, HELM), (1.9, .5), (0, -1, 0))
B.tone = 1.0
beam(B, TI, (-inner(DY0, HELM), DY0, HELM - .03), (inner(DY0, HELM), DY0, HELM - .03), .10, .08)
box(B, TI, (0, DY0 - .17, FLOOR + .15), (.90, .30, .06))                             # the step up to it
for x in (-.40, .40):
    box(B, TI, (x, DY0 - .17, FLOOR + .06), (.06, .26, .12))
for y in OAR_Y:                                                                 # a bench to each pair of oars, aft of the rowlocks
    w = inner(y + .55, 1.35)
    B.tone = rr.uniform(.92, 1.08)
    beam(B, TI, (-w, y + .55, 1.33), (w, y + .55, 1.33), .34, .06, up=Z)
    B.tone = .85
    box(B, TI, (0, y + .55, 1.09), (.09, .24, .42), skip=(0, 1))
    beam(B, TI, (-w * .8, y - .12, FLOOR + .07), (w * .8, y - .12, FLOOR + .07), .10, .10)   # the foot board
B.tone = 1.0
LX = -.92
box(B, TI, (LX, 3.42, HELM + .36), (.26, .46, .72), skip=(0,))                        # the lever stand, on the right hand
box(B, IR, (LX, 3.42, HELM + .735), (.29, .49, .03))
levers = [A.lever("lever-" + n, (LX, y, HELM + .75), .42, knob=k, lean=l) for n, y, k, l in (("engine", 3.27, "red", -.10), ("gas", 3.42, "brass", .02), ("ballast", 3.57, "ironblue", .10))]
TP = V(0, 4.72, HELM + .92)
beam(B, TI, (0, 4.72, HELM), (0, 4.72, HELM + .86), .13, .13, up=Y)
box(B, IR, (0, 4.72, HELM + .84), (.17, .17, .06))
T = Part("tiller")
tube(T, TI, [TP + V(0, .12, 0), TP + V(0, -.35, .03), TP + V(0, -.80, .08), TP + V(0, -1.10, .10)], [.055, .045, .034, .038], sides=7, caps=(True, True))
box(T, IR, TP + V(0, 0, -.005), (.15, .17, .11))
tube(T, RO, [TP + V(0, -.86, .087), TP + V(0, -1.02, .096)], [.044] * 2, sides=7)
box(B, IB, (0, 5.12, HELM + .30), (.50, .36, .56), skip=(0,))                         # the engine: a small iron case and its flywheel
lathe(B, IR, (0, 4.93, HELM + .34), -Y, X, [(0, .20, .20), (.05, .20, .20), (.051, .06, .06), (.09, .05, .05)], sides=10, caps=(False, True))
tube(B, BR, [(.18, 5.10, HELM + .58), (.18, 5.10, HELM + .80), (.42, 5.16, HELM + .86)], [.03] * 3, sides=5)
A.coil(B, RO, (.62, 4.55, HELM + .05), Z, .18, .028, turns=3, seg=9, gap=.045)
A.coil(B, RO, (.35, -3.75, FLOOR + .05), Z, .20, .03, turns=3, seg=9, gap=.05)

# ------------------------------------------------------------------ rudder and propeller
PZ = 2.12
RU = Part("rudder")
ry = 5.52
A.prism(RU, PL, [(0, ry + .06, .44), (0, ry + .10, 1.46), (0, ry + .62, 1.40), (0, ry + .80, .98), (0, ry + .78, .44)], (.07, 0, 0))
for z, l in ((.62, .74), (1.22, .66)):
    box(RU, IB, (0, ry + .06 + l / 2, z), (.10, l, .08))
tube(RU, IR, [(0, ry + .02, .40), (0, ry + .02, 1.62)], [.035] * 2, sides=6, caps=(True, True))
for z in (.62, 1.22):
    box(B, IR, (0, 5.36 + (z - .6) * .12, z), (.16, .34, .06))
for sg in (1, -1):                                                              # its chains run in over the stern
    A.rope(B, (sg * .04, ry + .16, 1.52), (sg * .46, 5.44, 1.72), .014)
lathe(B, IR, (0, 5.40, PZ), Y, X, [(0, .17, .17), (.04, .17, .17), (.06, .09, .09), (.52, .06, .06)], sides=8, caps=(False, True))
for x, z in ((-.12, .12), (.12, .12), (-.12, -.12), (.12, -.12)):
    A.rivet(B, IR, (x * .9, 5.445, PZ + z * .9), (0, 1, 0), .04, .016)
PR, po = A.propeller("propeller", (0, 6.02, PZ), .60, "ironblue", twist=30, blades=4, width=1.5)

# ------------------------------------------------------------------ the bow hinge, the spars and the one sail, on the left side only
H = V(.80, -5.05, 2.62)
B.smooth = True
beam(B, RE, (.40, -5.05, 2.62), (.78, -5.05, 2.62), .22, .22)                         # its axle block, off the foredeck
lathe(B, RE, (H.x - .04, H.y, H.z), X, Y, [(0, .30, .30), (.05, .30, .30)], sides=14, caps=(True, True))


def arm(P, a, b, w0, w1, th, x):
    """A tapering iron arm lying against the side, from a to b (y, z)."""
    a, b = V(0, *a), V(0, *b)
    d = (b - a).normalized()
    s = V(0, -d.z, d.y)
    q = [a + s * w0 / 2, a - s * w0 / 2, b - s * w1 / 2, b + s * w1 / 2]
    A.prism(P, RE, [p + X * x for p in q], (th, 0, 0))
    for t in (.45, .85):
        A.rivet(P, IR, a.lerp(b, t) + X * (x + th / 2), (1, 0, 0), .07, .025)


xs = lambda y: hull(1, 1.30, (y - S0) / (S1 - S0)).x
arm(B, (H.y, H.z), (-3.92, 1.52), .22, .34, .06, 1.13)                                # down and aft, onto the hull's strap
arm(B, (H.y, H.z), (-5.62, 2.86), .20, .14, .06, .62)
beam(B, RE, (.62, -5.05, 2.62), (1.13, -4.85, 2.47), .16, .06, up=Z)
# an arm over the bow to the other side, so the pull is shared
beam(B, RE, (-.55, -5.05, 2.60), (.50, -5.05, 2.62), .24, .05)
S = Part("spar-lower")
lathe(S, RE, (H.x + .02, H.y, H.z), X, Y, [(0, .24, .24), (.06, .24, .24), (.07, .10, .10), (.13, .10, .10), (.14, .05, .05), (.17, .05, .05)], sides=12, caps=(True, True))
A0, A1 = V(1.38, -4.05, 3.02), V(2.02, 6.05, 4.98)                                 # the spar itself, clear of the boat's side
d = (A1 - A0).normalized()
q0 = A0 + d * .35
for dz in (1,):
    A.prism(S, RE, [V(H.x + .06, H.y - .06, H.z + .15), V(H.x + .06, H.y + .10, H.z - .12), q0 + V(-.02, 0, -.13), q0 + V(-.02, 0, .13)], (.07, 0, 0))
for t in (.4, .75):
    A.rivet(S, IR, V(H.x + .06, H.y, H.z).lerp(q0, t) + X * .035, (1, 0, 0), .07, .025)
tube(S, TI, [A0, A0.lerp(A1, .33), A0.lerp(A1, .66), A1], [.095, .092, .082, .068], sides=8, caps=(True, True))
for t in (.012, .055):
    lathe(S, IR, A0 + d * (t * 10), d, X, [(0, .105, .105), (.07, .105, .105)], sides=8, caps=(True, True))
UX, UZ = 2.00, 6.30
U0, U1 = V(UX, -6.05, UZ), V(UX, 6.75, UZ)
tube(B, TI, [U0, V(UX, -2, UZ), V(UX, 3, UZ), U1], [.075, .092, .092, .075], sides=8, caps=(True, True))
for y in (-5.5, -4.05, -3.0, -1.95, -.40, .65, 1.70, 2.75, 3.75, 4.75, 5.9):              # lashed to the bag's girths
    lathe(B, IR if y in (-5.5, 5.9) else RO, V(UX, y - .05, UZ), Y, X, [(0, .108, .108), (.10, .108, .108)], sides=8, caps=(True, True))
    if abs(y) > 4.2:
        for k in (2.2, 3.8):
            A.rope(B, (UX - .05, y, UZ), bagpt(y, k, 0), .018)
SL = Part("sail")
NU, NV = 9, 4


def sailpt(u, v, side=0.0):
    ya, yb = -3.95, 6.45
    lt = .035 + .925 * u
    top = V(UX, ya + (yb - ya) * u, UZ - .20)
    bot = A0.lerp(A1, lt) + V(0, 0, .20)
    p = top.lerp(bot, v)
    b = math.sin(math.pi * v) ** .8 * math.sin(math.pi * min(1, max(0, .08 + .84 * u))) ** .7
    e = .16 * math.sin(math.pi * v) * (1 - u) ** 6                                   # the leading edge is cut hollow
    return p + V(.26 * b + side, e * 2.0, 0)


vs = {}
SL.smooth = True
for i in range(NU):
    for j in range(NV):
        for sd in (1, -1):
            q = [sailpt(i / NU, j / NV, .012 * sd), sailpt((i + 1) / NU, j / NV, .012 * sd), sailpt((i + 1) / NU, (j + 1) / NV, .012 * sd), sailpt(i / NU, (j + 1) / NV, .012 * sd)]
            A.uvquad(SL, SA, q, [(0, 1 - j / NV), (1, 1 - j / NV), (1, 1 - (j + 1) / NV), (0, 1 - (j + 1) / NV)], (sd, 0, 0), (1.0 if sd > 0 else .86) * (.97 + .05 * (i % 2)))
edge = [(i / NU, 0) for i in range(NU + 1)] + [(1, j / 2) for j in (1,)] + [(1 - i / NU, 1) for i in range(NU + 1)] + [(0, .75), (0, .5), (0, .25), (0, 0)]
tube(SL, RO, [sailpt(u, v) for u, v in edge], [.020] * len(edge), sides=3)
for i in range(16):                                                             # laced to the spars
    u = (i + .5) / 16
    p, q = sailpt(u, 0), sailpt(u, 1)
    A.rope(SL, p, V(UX + .09, p.y + .06, UZ + .02), .013)
    A.rope(SL, q, V(A0.lerp(A1, .035 + .925 * u).x + .08, q.y + .10, A0.lerp(A1, .035 + .925 * u).z + .02), .013)
A.rope(B, V(1.0, -4.2, RAIL), sailpt(0, .78) + V(.0, 0, 0), .016)

# ------------------------------------------------------------------ the ropes the boat hangs by
for sg in (1, -1):
    for y in (-3.75, -1.95, .1, 1.70, 3.2, 4.9):
        foot = V(sg * (bul(y) - .04), y, RAIL + .04)
        A.knot(B, foot + Z * .10, .055)
        for dy in ((-.45, .45) if y not in (4.9,) else (-.15, .9)):
            t = bagpt(max(-4.0, min(5.6, y + dy)), 4.45 if sg > 0 else 7.55, .015)
            A.rope(B, foot, t, .017)
            A.knot(B, t, .04)
        tube(B, IR, [foot - Z * .02, foot + Z * .10], [.03, .03], sides=4)
    A.rope(B, (sg * .30, -5.25, 2.70), bagpt(-4.05, 4.6 if sg > 0 else 7.4, .015), .018)
    A.rope(B, (sg * .22, -5.35, 2.72), bagpt(-5.10, 4.9 if sg > 0 else 7.1, .015), .018)
    A.rope(B, (sg * .85, BY1 - .1, RAIL + .06), bagpt(6.3, 5.5 if sg > 0 else 6.5, .01), .017)
A.rope(B, (0, -5.72, 2.92), (0, -6.62, 6.10), .020)
A.knot(B, (0, -5.72, 2.95), .07)
lathe(B, IR, (0, -5.42, 2.70), Z, X, [(0, .11, .11), (.24, .09, .09), (.25, .14, .14), (.30, .14, .14)], sides=8, caps=(False, True))   # the bow post they gather at

# ------------------------------------------------------------------ the skids, running fore and aft
for sg in (1, -1):
    pts = [(-2.0, .22), (-1.80, .10), (-1.4, .06), (0, .06), (1.4, .06), (1.80, .10), (2.0, .22)]
    path = [V(sg * .82, .1 + y, z) for y, z in pts]
    sweep(B, TI, path, [(X, Z)] * len(path), .085, .06)
    for y in (-1.15, 1.35):
        beam(B, TI, (sg * .82, y, .08), (sg * .66, y, .62), .13, .10, up=Y)
        box(B, IB, (sg * .82, y, .10), (.21, .15, .06))
        beam(B, IR, (sg * .82, y - .42, .11), (sg * .70, y - .06, .52), .03, .03)
        beam(B, IR, (sg * .82, y + .42, .11), (sg * .70, y + .06, .52), .03, .03)
for y in (-1.15, 1.35):
    beam(B, IR, (-.80, y, .16), (.80, y, .16), .04, .04)

# ------------------------------------------------------------------ the oars
oars = {}
for si, sg in (("l", 1), ("r", -1)):
    for k, y in enumerate(OAR_Y):
        P = Part("oar-%s%d" % (si, k + 1))
        o = V(sg * 1.34, y, 1.90)
        d = V(sg * math.cos(math.radians(13)), math.sin(math.radians(13)), 0)
        dip = math.radians(24)
        d = (d * math.cos(dip) - Z * math.sin(dip)).normalized()                      # outboard and down
        up = d.cross(V(0, 1, 0))
        up = (up if up.z > 0 else -up).normalized()
        side = d.cross(up).normalized()
        side = side if side.y > 0 else -side
        w = (side * .80 + up * .60).normalized()                                     # the blade's width: between flat and upright
        n = d.cross(w).normalized()
        P.tone = rr.uniform(.92, 1.08)
        tube(P, TI, [o - d * .82, o - d * .62, o - d * .60, o + d * 1.82, o + d * 3.48], [.026, .026, .044, .044, .028], sides=6, caps=(True, True))
        lathe(P, IR, o - d * .05, d, up, [(0, .06, .06), (.10, .06, .06)], sides=6, caps=(True, True))
        tube(B, IR, [o + V(0, -.085, .10), o + V(0, -.075, -.05), o + V(0, .075, -.05), o + V(0, .085, .10)], [.018] * 4, sides=4, caps=(True, True))
        tube(B, IR, [o + V(0, 0, -.04), o + V(0, 0, -.10)], [.025] * 2, sides=5)
        t0, t1 = 1.82, 3.36
        c = [o + d * t0 - w * .13, o + d * t0 + w * .13, o + d * t1 + w * .50, o + d * (t1 + .02) - w * .42]
        for p, q in ((c[0], c[3]), (c[3], c[2]), (c[2], c[1]), (c[1], c[0])):
            e = (q - p).normalized() * .07
            tube(P, TI, [p - e, q + e], [.024, .024], sides=5, caps=(True, True))
        g = [x.lerp(sum(c, Vector()) / 4, .07) for x in c]
        for sd in (1, -1):
            A.uvquad(P, SA, [x + n * .008 * sd for x in g], [(.3, 0), (.7, 0), (1, 1), (0, 1)], n * sd, 1.0 if sd > 0 else .9)
        for p, q in ((c[0], c[3]), (c[1], c[2])):
            for t in (.25, .5, .75):
                m = p.lerp(q, t)
                lathe(P, RO, m - (q - p).normalized() * .025, q - p, n, [(0, .034, .034), (.05, .034, .034)], sides=4)
        oars[P.name] = (P, tuple(o))

# ------------------------------------------------------------------ ballast inside the rail, and the ladder
bags = {}
i = 0
for sg in (1, -1):
    for y in (-2.15, -.42, 1.33):
        i += 1
        P = Part("sandbag-%d" % i)
        tp = V(sg * (bul(y) - .23), y, RAIL - .02)
        A.sandbag(P, tp, .16, .46, tone=rr.uniform(.86, 1.08), sides=7)
        tube(P, RO, [tp + Z * -.05, tp + V(sg * .08, 0, .08), tp + V(sg * .19, 0, .10)], [.012] * 3, sides=3)
        bags[P.name] = (P, tuple(tp))
LD, lo = A.rope_ladder("rope-ladder", (1.42, 3.0, 1.84), 1.62)
for dy in (-.21, .21):
    A.rope(B, (bul(3.0), 3.0 + dy, RAIL), (1.42, 3.0 + dy, 1.86), .015)

pieces = {"sweep-of-vossgard": (B, (0, 0, 0)), "propeller": (PR, po), "rudder": (RU, (0, ry + .02, .44)), "tiller": (T, tuple(TP)),
          "spar-lower": (S, tuple(H)), "sail": (SL, tuple(H), "spar-lower"), "rope-ladder": (LD, lo)}
for (P, o), n in zip(levers, ("engine", "gas", "ballast")):
    pieces["lever-" + n] = (P, o)
pieces.update(oars)
pieces.update(bags)
empties = {"helm": (-.36, 3.80, HELM), "nose": (0, -7.05, CZ), "door": (1.42, 3.0, 1.82)}
sys.exit(0 if A.end(CFG, pieces, empties) else 1)
