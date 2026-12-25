"""The airship hangar, from docs/art/sheets/airship-hangar.md: a tall plank hall, ridge front to back, its front gable nearly all doorway.

    python tools/blender/airships/build_airship_hangar.py              # writes staged/airship-hangar.glb and checks it

Pieces that move: `door-l` and `door-r` turn about Z on their hinges. They are modelled standing open, straight out from the wall; turn `door-l` by -90 and
`door-r` by 90 degrees to shut them. `hoist-hook` (chain and hook) slides up along Z, out of a ship's way. The windows are open panes, so light comes through.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import air_kit as A  # noqa: E402
from air_kit import CAT, Part, Vector, X, Y, Z, beam, box, lathe, tube, panel, quad  # noqa: E402

CFG = {
    "id": "airship-hangar", "seed": 23, "floor": .5, "reach": 3.0,
    "materials": {
        "boards": (A.tex_boards(7, .016, 31, False, vary=.06, joint=.45, grain=1.5), "#6e6152", 1.0, 256),
        "slate": (A.tex_slate, "#687079", 1.0, 256),
        "timber": (A.tex_grain(1.7), "#7c6751", 1.2, 256),
        "brick": (A.tex_brick, "#8e553d", 1.0, 128),
        "iron": ("iron", "#3c3b3a", 0.7, 64),
        "ridge": ("tile", "#8b5240", 1.0, 64),
        "canvas": ("canvas", "#c1a88a", 0.7, 64),
        "rope": (A.C.tex_rope, "#8a714c", 0.35, 64),
        "brass": ("iron", "#a98348", 0.5, 64),
        "glow": (A.tex_glass, "#eadfc4", 1.0, 64),
        "earth": ("clay", "#9c8261", 3.0, 64),
    },
    "stain": {"boards": (.20, 2.2), "slate": (.14, 2.6), "brick": (.22, 1.1), "timber": (.14, 1.9)}, "glow": ("glow",), "tris": 15500, "mb": 1.45,
    "sizes": [("over the roof", "b['airship-hangar'][1].y + 11.5", 23.35, .15), ("ridge vents", "hi.z", 11.65, .1), ("half across the eaves", "b['airship-hangar'][1].x", 5.6, .1), ("on the ground", "lo.z", 0.0, 0.02)],
}
A.begin(CFG)
BO, SL, TI, BK, IR, RI, CA, RO, BR, EA = (CAT[n] for n in ("boards", "slate", "timber", "brick", "iron", "ridge", "canvas", "rope", "brass", "earth"))
B = Part("airship-hangar")
rr = A.rng
V = lambda *p: Vector(p)
HW, HL, EAVE, RIDGE = 5.0, 11.5, 7.0, 10.9
SLOPE = (RIDGE - EAVE) / HW
BASE = .90
WX, WY = 4.86, 11.36                                                            # the outer face of the boards
TW, TH = 1.30, 2.60                                                             # a tile of boards: six boards wide
ZR = lambda x: RIDGE - .16 - abs(x) * SLOPE                                       # the underside of the roof
AW, SPR, RISE = 3.25, 4.6, 5.0                                                 # half the opening, where the arch springs, and how far its point stands above that
AR = (AW * AW + RISE ** 2) / (2 * AW)
arch = lambda x: SPR + math.sqrt(max(0, AR * AR - (abs(x) + AR - AW) ** 2)) if abs(x) < AW else 0


def strip(P, x0, x1, lo, hi, at, n, tone, u0):
    """An upright strip of boards between two heights that may slope, cut at the tiles. lo, hi: (height at x0, at x1). at(x, z): the point in space."""
    zs = [z * TH for z in range(0, 6)]
    for za, zb in zip(zs, zs[1:]):
        pts = [(x0, lo[0]), (x1, lo[1]), (x1, hi[1]), (x0, hi[0])]
        for keep, z in ((1, za), (-1, zb)):
            out = []
            for a, b in zip(pts, pts[1:] + pts[:1]):
                ia, ib = (a[1] - z) * keep >= 0, (b[1] - z) * keep >= 0
                if ia:
                    out.append(a)
                if ia != ib:
                    t = (z - a[1]) / (b[1] - a[1])
                    out.append((a[0] + (b[0] - a[0]) * t, z))
            pts = out
            if not pts:
                break
        q = []
        for p in pts:
            if not q or math.dist(p, q[-1]) > 1e-4:
                q.append(p)
        if len(q) > 1 and math.dist(q[0], q[-1]) < 1e-4:
            q.pop()
        if len(q) < 3:
            continue
        A.uvquad(P, BO, [at(*p) for p in q], [((p[0] - x0) / TW + u0, (p[1] - za) / TH) for p in q], n, tone)


def gable(y, n, holes):
    """A gable wall of boards at y. holes: functions of x giving (low, high) of an opening, or None."""
    N = 30
    w = WX * 2 / N
    for i in range(N):
        x0, x1 = -WX + i * w, -WX + (i + 1) * w
        if min(abs(x0), abs(x1)) < 1e-6:
            pass
        xm = (x0 + x1) / 2
        ed = [(BASE, BASE), (ZR(x0), ZR(x1))]
        for h in holes:
            a, m, b = h(x0), h(xm), h(x1)
            if m is None:
                continue
            a, b = a or (m[0] + m[1],) * 2 if a is None else a, b or (m[0] + m[1],) * 2 if b is None else b
            ed.insert(-1, (a[0], b[0]))
            ed.insert(-1, (a[1], b[1]))
        ed.sort(key=lambda e: e[0] + e[1])
        tone = (1.0 if n[1] * y > 0 else .8) * [1.0, 1.05, .95, 1.02][(i // 4 * 7 + int(y > 0)) % 4]
        for lo, hi in zip(ed[::2], ed[1::2]):
            if hi[0] - lo[0] + hi[1] - lo[1] > .02:
                strip(B, x0, x1, lo, hi, lambda x, z: V(x, y, z), n, tone, (i % 4) / 4)


CC = WX * 2 / 30                                                                # one column of the gables
doorway = lambda x: (BASE, max(BASE, arch(x))) if abs(x) < AW else None


def round_window(x, r=3 * CC, z=8.10):
    return (z - math.sqrt(max(0, r * r - x * x)), z + math.sqrt(max(0, r * r - x * x))) if abs(x) <= r + 1e-6 else None


tall = lambda x: (4.0, 6.0) if 4 * CC - 1e-6 <= abs(x) <= 7 * CC + 1e-6 else None
gable(-WY, (0, -1, 0), [doorway])
gable(-WY + .12, (0, 1, 0), [doorway])
gable(WY, (0, 1, 0), [round_window, tall])
gable(WY - .12, (0, -1, 0), [round_window, tall])

# ------------------------------------------------------------------ the long sides
PY = [-HL + .17 + (2 * HL - .34) * i / 8 for i in range(9)]
BAY = PY[1] - PY[0]
WINZ, DOOR = (5.35, 6.45), (0.0, 2.15)
wins = [(p + BAY / 2 - .42, p + BAY / 2 + .42) for p in PY[:-1]]
dy = (PY[6] + BAY / 2 - .55, PY[6] + BAY / 2 + .55)
for sg in (1, -1):
    hs = [(a + WY, b + WY, WINZ[0] - BASE, WINZ[1] - BASE) for a, b in wins]
    if sg < 0:
        hs.append((dy[0] + WY, dy[1] + WY, -1, DOOR[1] - BASE))
    for x, n, t in ((WX, sg, 1.0), (WX - .12, -sg, .8)):
        B.tone = t
        panel(B, BO, (sg * x, -WY, BASE), (sg * x, WY, BASE), (sg * x, WY, EAVE), (sg * x, -WY, EAVE), (TW, TH), (n, 0, 0), holes=hs, jitter=.07)
    B.tone = 1.0
    seg = [(-HL, HL)] if sg > 0 else [(-HL, dy[0]), (dy[1], HL)]                      # the brick base, with the small door's gap
    for a, b in seg:
        for x, n in ((HW, sg), (HW - .30, -sg)):
            panel(B, BK, (sg * x, a, 0), (sg * x, b, 0), (sg * x, b, BASE), (sg * x, a, BASE), (1.5, .90), (n, 0, 0), jitter=.05)
        quad(B, BK, [(sg * HW, a, BASE), (sg * HW, b, BASE), (sg * (HW - .30), b, BASE), (sg * (HW - .30), a, BASE)], (0, 0, 1))
        A.post(B, TI, (sg * (WX + .06), a, BASE + .06), (sg * (WX + .06), b, BASE + .06), .20, .12, ends=False)
    for p in PY:                                                                # nine posts, each on a pier of the brick
        panel(B, BK, (sg * (HW + .08), p - .22, 0), (sg * (HW + .08), p + .22, 0), (sg * (HW + .08), p + .22, BASE), (sg * (HW + .08), p - .22, BASE), (1.5, .90), (sg, 0, 0))
        for d in (-1, 1):
            quad(B, BK, [(sg * HW, p + d * .22, 0), (sg * (HW + .08), p + d * .22, 0), (sg * (HW + .08), p + d * .22, BASE), (sg * HW, p + d * .22, BASE)], (0, d, 0))
        quad(B, BK, [(sg * HW, p - .22, BASE), (sg * (HW + .08), p - .22, BASE), (sg * (HW + .08), p + .22, BASE), (sg * HW, p + .22, BASE)], (0, 0, 1))
        B.tone = rr.uniform(.92, 1.08)
        A.post(B, TI, (sg * (WX + .08), p, BASE), (sg * (WX + .08), p, EAVE - .05), .28, .26, up=X, ends=False)
        A.post(B, TI, (sg * (WX - .20), p, 0), (sg * (WX - .20), p, EAVE + .02), .22, .20, up=X, ends=False)
    B.tone = 1.0
    A.post(B, TI, (sg * (WX + .04), -HL, EAVE - .12), (sg * (WX + .04), HL, EAVE - .12), .20, .24)
    for a, b in wins:
        ym = (a + b) / 2
        x = sg * (WX + .02)
        for z, w, h in ((WINZ[0] - .05, 1.10, .11), (WINZ[1] + .05, 1.10, .12)):
            box(B, TI, (x, ym, z), (.24 if z < 6 else .20, w, h))
        for y in (a, b):
            box(B, TI, (x, y, sum(WINZ) / 2), (.18, .10, WINZ[1] - WINZ[0]), skip=(0, 1))
        for t in (1 / 3, 2 / 3):
            box(B, TI, (sg * (WX - .03), a + (b - a) * t, sum(WINZ) / 2), (.04, .035, WINZ[1] - WINZ[0]), skip=(0, 1))
            box(B, TI, (sg * (WX - .03), ym, WINZ[0] + (WINZ[1] - WINZ[0]) * t), (.04, b - a, .035), skip=(2, 4))
# the little side door, shut
ym = sum(dy) / 2
for x, n in ((-WX + .02, -1), (-WX + .09, 1)):
    panel(B, BO, (x, dy[0], .05), (x, dy[1], .05), (x, dy[1], DOOR[1]), (x, dy[0], DOOR[1]), (TW, TH), (n, 0, 0))
for y in dy:
    A.post(B, TI, (-WX - .06, y, 0), (-WX - .06, y, DOOR[1] + .1), .16, .30, up=X)
box(B, TI, (-WX - .08, ym, DOOR[1] + .12), (.36, 1.55, .16))
box(B, TI, (-WX - .10, ym, .03), (.50, 1.05, .06))
for z in (.45, 1.75):
    box(B, IR, (-WX - .0, ym - .10, z), (.05, .80, .07))
A.ring_bar(B, IR, (-WX - .03, dy[1] - .22, 1.08), X, .07, .015, seg=8, sides=4)

# ------------------------------------------------------------------ the brick base of the gables
for a, b in ((-HW, -AW - .12), (AW + .12, HW)):
    for y, n in ((-HL, -1), (-HL + .30, 1)):
        panel(B, BK, (a, y, 0), (b, y, 0), (b, y, BASE), (a, y, BASE), (1.5, .90), (0, n, 0))
    quad(B, BK, [(a, -HL, BASE), (b, -HL, BASE), (b, -HL + .30, BASE), (a, -HL + .30, BASE)], (0, 0, 1))
    A.post(B, TI, (a, -WY - .06, BASE + .06), (b, -WY - .06, BASE + .06), .20, .12)
for y, n in ((HL, 1), (HL - .30, -1)):
    panel(B, BK, (-HW, y, 0), (HW, y, 0), (HW, y, BASE), (-HW, y, BASE), (1.5, .90), (0, n, 0))
quad(B, BK, [(-HW, HL, BASE), (HW, HL, BASE), (HW, HL - .30, BASE), (-HW, HL - .30, BASE)], (0, 0, 1))
A.post(B, TI, (-HW, WY + .06, BASE + .06), (HW, WY + .06, BASE + .06), .20, .12)

# ------------------------------------------------------------------ the arch, and the back windows
pts = [V(AW, 0, 0)] + [V(x, 0, arch(x)) for x in (AW - 1e-6, 3.12, 2.86, 2.45, 1.92, 1.30, .65)] + [V(0, 0, arch(0))]
pts[1].z = SPR
frame = [V(-p.x, -WY + .04, p.z) for p in pts] + [V(p.x, -WY + .04, p.z) for p in pts[-2::-1]]
A.bent(B, TI, frame, .30, .52, -Y)
box(B, TI, (0, -WY + .03, arch(0) + .16), (.20, .56, .34))
for x0 in (-7 * CC, 4 * CC):
    x1 = x0 + 3 * CC
    for z in (3.94, 6.06):
        box(B, TI, ((x0 + x1) / 2, WY + .02, z), (3 * CC + .26, .24, .13))
    for x in (x0, x1):
        box(B, TI, (x, WY + .02, 5.0), (.10, .18, 2.0), skip=(0, 1))
    for t in (1 / 3, 2 / 3):
        box(B, TI, (x0 + (x1 - x0) * t, WY - .03, 5.0), (.035, .04, 2.0), skip=(0, 1))
    for t in (.2, .4, .6, .8):
        box(B, TI, ((x0 + x1) / 2, WY - .03, 4.0 + 2 * t), (3 * CC, .04, .035), skip=(3, 5))
R0 = 3 * CC
N = 18
A.bent(B, TI, [(math.cos(2 * math.pi * k / N) * (R0 + .06), WY + .02, 8.10 + math.sin(2 * math.pi * k / N) * (R0 + .06)) for k in range(N)], .22, .22, Y, closed=True)
for t in (-.5, 0, .5):
    h = math.sqrt(1 - t * t) * R0
    box(B, TI, (t * R0, WY - .03, 8.10), (.045, .05, 2 * h), skip=(0, 1))
    box(B, TI, (0, WY - .03, 8.10 + t * R0), (2 * h, .05, .045), skip=(3, 5))

# ------------------------------------------------------------------ the roof
OX, OY = 5.50, 11.85
ze = RIDGE - OX * SLOPE
TK = .14
for y in (-OY - .085, OY + .085):                                                 # a small plate where the bargeboards meet
    A.poly(B, TI, [(-.13, y, RIDGE - .22), (0, y, RIDGE - .40), (.13, y, RIDGE - .22), (.13, y, RIDGE - .03), (0, y, RIDGE + .10), (-.13, y, RIDGE - .03)], (0, y, 0))
for sg in (1, -1):
    panel(B, SL, (sg * OX, -OY, ze), (sg * OX, OY, ze), (0, OY, RIDGE), (0, -OY, RIDGE), (2.6, 2.4), (sg * SLOPE, 0, 1), jitter=.06)
    B.tone = .72
    panel(B, BO, (sg * OX, -OY, ze - TK), (sg * OX, OY, ze - TK), (0, OY, RIDGE - TK), (0, -OY, RIDGE - TK), (TW, TH), (-sg * SLOPE, 0, -1), jitter=.06)
    B.tone = 1.0
    A.post(B, TI, (sg * (OX + .01), -OY, ze - .08), (sg * (OX + .01), OY, ze - .08), .06, .20)
    for y in (-OY - .02, OY + .02):                                               # plain bargeboards
        A.post(B, TI, (sg * (OX + .06), y, ze - .13), (0, y, RIDGE - .08), .08, .34, up=Z)
    B.tone = .85
    for p in PY:                                                                # rafters over the posts, and a purlin
        A.post(B, TI, (sg * (WX - .10), p, ZR(WX - .10) - .10), (0, p, ZR(0) - .10), .16, .22, ends=False, skip=(2,))
    A.post(B, TI, (sg * 2.6, -WY, ZR(2.6) - .09), (sg * 2.6, WY, ZR(2.6) - .09), .14, .18, ends=False, skip=(2,))
    for p in PY[1:-1]:                                                          # a knee from each post, clear of a ship's bag
        A.post(B, TI, (sg * (WX - .22), p, 5.35), (sg * 3.95, p, ZR(3.95) - .15), .14, .16, ends=False)
for p in PY[1:-1]:
    A.post(B, TI, (-1.42, p, 9.32), (1.42, p, 9.32), .13, .20, ends=False)
B.tone = 1.0
A.post(B, TI, (0, -WY, ZR(0) - .16), (0, WY, ZR(0) - .16), .14, .24, ends=False)
VY = [-7.4, 0, 7.4]
n = 24
prof = []
for i in range(n):
    y0 = 2 * OY * i / n
    prof += [(y0, .175, .175), (y0 + 2 * OY / n - .03, .150, .150)]
lathe(B, RI, (0, -OY - .03, RIDGE + .01), Y, X, prof, sides=6, caps=(True, True))
for y in VY:                                                                    # three slatted vents
    for sg in (1, -1):
        z0, z1 = RIDGE - .55 * SLOPE - .02, RIDGE + .42
        B.tone = .45
        quad(B, BO, [(sg * .42, y - 1.2, z0), (sg * .42, y + 1.2, z0), (sg * .42, y + 1.2, z1), (sg * .42, y - 1.2, z1)], (sg, 0, 0))
        B.tone = 1.0
        for k in range(4):
            z = z0 + .20 + (z1 - z0 - .22) * k / 3.4
            q = [V(sg * .46, y - 1.2, z + .11), V(sg * .46, y + 1.2, z + .11), V(sg * .60, y + 1.2, z - .02), V(sg * .60, y - 1.2, z - .02)]
            quad(B, TI, q, (sg, 0, 1))
        for yy in (y - 1.24, y, y + 1.24):
            box(B, TI, (sg * .54, yy, (z0 + z1) / 2), (.14, .10, z1 - z0), skip=(0, 1))
        panel(B, SL, (sg * .86, y - 1.50, z1 - .06), (sg * .86, y + 1.50, z1 - .06), (0, y + 1.50, z1 + .30), (0, y - 1.50, z1 + .30), (2.6, 2.4), (sg * .4, 0, 1))
        quad(B, BO, [(sg * .86, y - 1.50, z1 - .08), (sg * .86, y + 1.50, z1 - .08), (0, y + 1.50, z1 + .27), (0, y - 1.50, z1 + .27)], (-sg * .4, 0, -1))
        for yy in (y - 1.5, y + 1.5):
            beam(B, TI, (sg * .88, yy, z1 - .08), (0, yy, z1 + .28), .06, .11)
        beam(B, TI, (sg * .87, y - 1.5, z1 - .08), (sg * .87, y + 1.5, z1 - .08), .05, .09)
    for yy, nn in ((y - 1.2, -1), (y + 1.2, 1)):
        A.poly(B, BO, [(-.5, yy, RIDGE - .5), (.5, yy, RIDGE - .5), (.5, yy, RIDGE + .42), (0, yy, RIDGE + .66), (-.5, yy, RIDGE + .42)], (0, nn, 0))
    beam(B, RI, (0, y - 1.52, RIDGE + .74), (0, y + 1.52, RIDGE + .74), .14, .09)

# ------------------------------------------------------------------ the great doors, standing open
HX, HY = AW + .02, -HL - .16


def door(name, sg):
    """One leaf, hinged at the arch's side and standing straight out; it covers half the arch when shut."""
    P = Part(name)
    x = lambda k: sg * HX + k                                                     # k: across the leaf's thickness
    top = lambda t: max(arch(AW - t), SPR) - .05
    N, w = 10, (AW - .08) / 10
    for k, nn in ((.045, 1), (-.045, -1)):
        for i in range(N):
            t0, t1 = i * w, (i + 1) * w
            strip(P, t0, t1, (.16, .16), (top(max(t0, 1e-4)), top(t1)), lambda t, z: V(x(k), HY - t, z), (nn, 0, 0), .92 + .10 * ((i // 4) % 2), (i % 4) / 4)
    out = [(0.05, .16), (.05, SPR - .02)] + [(t, top(t)) for t in (.13, .39, .80, 1.33, 1.95, 2.60, AW - .14)] + [(AW - .14, .16), (.05, .16)]
    A.bent(P, TI, [(x(0), HY - a, za) for a, za in out[:-1]], .16, .16, X, closed=True)
    for z in (1.15, 3.0, 4.75):                                                    # rails across the back, and iron straps over them on the front
        A.post(P, TI, (x(0), HY - .1, z), (x(0), HY - AW + .15, z), .15, .20, ends=False)
    for z in (1.15, 4.75):
        for k in (.085, -.085):
            box(P, IR, (x(k), HY - 1.05, z), (.025, 2.1, .13))
            for t in (.3, .8, 1.3, 1.8):
                A.rivet(P, IR, (x(k * 1.15), HY - t, z), (1 if k > 0 else -1, 0, 0), .06, .025)
            lathe(P, IR, (x(k * .85), HY - 2.12, z), X * (1 if k > 0 else -1), Y, [(0, .10, .10), (.03, .10, .10)], sides=8, caps=(False, True))
        tube(P, IR, [(x(0), HY + .06, z - .16), (x(0), HY + .06, z + .16)], [.05] * 2, sides=6, caps=(True, True))
        box(B, IR, (sg * (HX + .14), -HL - .13, z), (.28, .05, .16))                      # the plate on the post it hangs from
        beam(B, IR, (sg * (HX + .10), -HL - .10, z), (sg * HX, HY + .06, z), .10, .10)
    wy = HY - AW + .32                                                             # a wheel under the outer corner
    lathe(P, IR, (x(-.16 * sg - .035), wy, .24), X, Y, [(0, .05, .05), (0, .24, .24), (.07, .24, .24), (.07, .05, .05)], sides=14)
    lathe(P, IR, (x(-.16 * sg - .055), wy, .24), X, Y, [(0, .06, .06), (.11, .06, .06)], sides=8, caps=(True, True))
    beam(P, IR, (x(-.16 * sg), wy, .24), (x(0), wy, .30), .06, .06)
    for k in (-1, 1):
        beam(P, IR, (x(-.09 * sg), wy + k * .15, .62), (x(-.13 * sg), wy, .27), .04, .05, up=X)
    if name == "door-r":                                                         # the small everyday door
        a, b, h = 1.30, 2.25, 2.05
        for k, nn in ((.092, 1), (-.092, -1)):
            P.tone = 1.12
            panel(P, BO, (x(k), HY - a, .22), (x(k), HY - b, .22), (x(k), HY - b, h), (x(k), HY - a, h), (TW, TH), (nn, 0, 0))
            P.tone = 1.0
            for t in (a, b):
                box(P, TI, (x(k * 1.1), HY - t, h / 2 + .045), (.05, .10, h - .1))
            box(P, TI, (x(k * 1.1), HY - (a + b) / 2, h + .06), (.05, b - a + .2, .12))
            for z in (.55, 1.65):
                box(P, IR, (x(k * 1.12), HY - a - .34, z), (.02, .62, .06))
            A.ring_bar(P, IR, (x(k * 1.25), HY - b + .16, 1.05), X, .06, .014, seg=8, sides=4)
    else:
        for k in (.11, -.11):                                                    # a pull handle
            tube(P, IR, [(x(k * .7), HY - AW + .3, 1.35), (x(k * 1.3), HY - AW + .3, 1.40), (x(k * 1.3), HY - AW + .3, 1.75), (x(k * .7), HY - AW + .3, 1.80)], [.018] * 4, sides=4)
    return P, (sg * HX, HY + .06, 0)


dl, dr = door("door-l", 1), door("door-r", -1)

# ------------------------------------------------------------------ lanterns either side of the arch
LZ = 4.35
for sg in (1, -1):
    x = sg * 4.12
    box(B, IR, (x, -WY - .02, LZ + .50), (.16, .04, .30))
    tube(B, IR, [(x, -WY, LZ + .58), (x, -WY - .22, LZ + .66), (x, -WY - .40, LZ + .60)], [.022] * 3, sides=5, caps=(False, True))
    A.lantern(B, (x, -WY - .40, LZ - .28), 1.30)

# ------------------------------------------------------------------ inside
quad_n = 6
for i in range(quad_n):
    for j in range(3):
        x0, y0 = -4.7 + 9.4 * j / 3, -HL + 23 * i / quad_n
        B.tone = rr.uniform(.92, 1.04)
        A.uvquad(B, EA, [(x0, y0, .03), (x0 + 9.4 / 3, y0, .03), (x0 + 9.4 / 3, y0 + 23 / quad_n, .03), (x0, y0 + 23 / quad_n, .03)], [(j % 2, i % 2), (1 - j % 2, i % 2), (1 - j % 2, 1 - i % 2), (j % 2, 1 - i % 2)], (0, 0, 1), B.tone)
B.tone = 1.0
for sg in (1, -1):                                                              # two padded cradles; the skids rest between them
    x = sg * 1.42
    for y in (-1.3, 0, 1.3):
        box(B, TI, (x, y, .10), (.85, .20, .20))
        beam(B, TI, (x + sg * .32, y, .18), (x - sg * .06, y, .62), .16, .12, up=Y)
        box(B, TI, (x - sg * .10, y, .40), (.14, .16, .42))
    A.post(B, TI, (x - sg * .10, -1.5, .66), (x - sg * .10, 1.5, .66), .22, .16)
    B.smooth = True
    for y0, y1 in ((-1.42, -.52), (-.45, .45), (.52, 1.42)):                          # canvas pads, tied on
        lathe(B, CA, (x - sg * .16, y0, .74), Y, X, [(0, .02, .02), (.03, .13, .11), (.12, .17, .13), (y1 - y0 - .12, .17, .13), (y1 - y0 - .03, .13, .11), (y1 - y0, .02, .02)], sides=9)
    B.smooth = False
    for y in (-.97, 0, .97):
        A.ring_bar(B, RO, (x - sg * .15, y, .72), Y, .185, .016, seg=9, sides=3)
HYY = -9.4
A.post(B, TI, (-1.95, HYY, 9.16), (1.95, HYY, 9.16), .22, .26)
box(B, IR, (0, HYY, 9.16), (.30, .30, .34))
lathe(B, IR, (-.09, HYY, 8.86), X, Y, [(0, .20, .20), (.05, .20, .20), (.07, .13, .13), (.11, .13, .13), (.13, .20, .20), (.18, .20, .20)], sides=12, caps=(True, True))
K = Part("hoist-hook")
kz = 8.70
for i in range(19):                                                             # the chain, link by link
    z = kz - .10 - i * .20
    A.ring_bar(K, IR, (0, HYY, z), (X if i % 2 else Y), .085, .022, seg=6, sides=3)
z = kz - .10 - 19 * .20
lathe(K, IR, (0, HYY, z - .22), Z, X, [(0, .10, .10), (.03, .14, .14), (.20, .14, .14), (.26, .06, .06)], sides=8, caps=(True, True))
tube(K, IR, [V(0, HYY, z - .20), V(0, HYY, z - .34), V(.12, HYY, z - .42), V(.15, HYY, z - .56), V(.04, HYY, z - .66), V(-.10, HYY, z - .60), V(-.13, HYY, z - .50)], [.045, .045, .05, .05, .045, .035, .015], sides=5)
for i in range(7):                                                              # spare sandbags along the wall by the back
    P = B
    A.sandbag(P, V(4.05 - .38 * (i // 5), 7.3 + .42 * (i % 5) + .2 * (i // 5), .62 + 0 * i), .20, .58, tone=rr.uniform(.85, 1.08), sides=7)
for y in (-5.6, -2.75):
    A.coil(B, RO, (4.36, y, 2.0), X, .30, .035, turns=3, seg=10, gap=.055)
    tube(B, IR, [(4.62, y, 2.26), (4.25, y, 2.30)], [.02] * 2, sides=4, caps=(True, True))


def ladder(x0, y, x1, h, n):
    a, b = V(x0, y, .02), V(x1, y, h)
    for d in (-.24, .24):
        A.post(B, TI, a + Y * d, b + Y * d, .06, .10, up=X)
    for i in range(n):
        p = a.lerp(b, (i + .7) / (n + .2))
        beam(B, TI, p - Y * .24, p + Y * .24, .05, .04, ends=False)


ladder(3.7, 4.9, 4.35, 4.6, 14)
ladder(-5.95, PY[0] + BAY * .52, -5.0, 4.7, 14)                                       # and outside, by the front of the right side
for y in (PY[1] + .55, PY[2] + .55):
    A.coil(B, RO, (-WX - .10, y, 1.75), X, .30, .035, turns=3, seg=10, gap=.05)
    tube(B, IR, [(-WX, y, 2.02), (-WX - .24, y, 2.06)], [.022] * 2, sides=4, caps=(True, True))

pieces = {"airship-hangar": (B, (0, 0, 0)), "door-l": dl, "door-r": dr, "hoist-hook": (K, (0, HYY, kz))}
empties = {"berth": (0, 0, .03), "lantern-l": (4.12, -WY - .40, LZ), "lantern-r": (-4.12, -WY - .40, LZ)}
sys.exit(0 if A.end(CFG, pieces, empties) else 1)
