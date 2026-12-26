"""The Lantern Fish, the brass submarine (VEH-23), from docs/art/sheets/lantern-fish.md: a riveted brass cigar drawn out to a point, a great green window in her nose, a lantern
held out ahead on an iron arm, a round tower, a funnel that shuts, rust red fins and a bronze propeller.

    python tools/blender/vehicles-4/build_lantern_fish.py               # writes staged/lantern-fish.glb and checks it

`propeller` turns about Y. `rudder` (the upright pair of tail fins) turns about Z, `planes-stern` (the flat pair) and `planes-bow` about X, all three on their hinge lines.
`lantern` swings from the hook at the end of its arm, about X and Y. `funnel-lid` and `hatch` are modelled shut and hinge open about X at their after edges: minus turns open
them. `lantern-fish-far` is the far copy.
"""
import math
import sys

from sub_kit import A, CAT, Part, S, TAU, V, Vector, X, Y, Z, beam, box, cord, curve, lathe, lerp, outline, porthole, quad, rr, sheet, sphere, tube


def tex_plate(h, w, inset):
    """One brass plate: u along her, v round her. A seam at its edges, a row of rivets inside them, brown in the corners, handled bright in the middle."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    fine = A.bh.fbm(h, w, 46, 30, 4, 71)
    a = 1 + (fine - fine.mean()) / fine.std() * .040
    a = a * A._blotch(h, w, 3, 72, .035) * A._blotch(h, w, 11, 73, .032)
    run = A._seamless(A.bh.fbm(h, w, 16, 3, 3, 74))        # sea and rain have run down the plates
    a = a * (1 - .085 * np.clip((run - run.mean()) / run.std() - .6, 0, 1.5))
    e = np.minimum(np.minimum(u, 1 - u) * 1.13, np.minimum(v, 1 - v) * 1.30)   # metres in from the edge
    a = a * (1 - .20 * np.clip(1 - e / .16, 0, 1) ** 1.3)
    seam = np.clip(1.5 - e / .010, 0, 1)
    a = a * (1 - .60 * seam)
    lip = np.exp(-((e - .022) / .007) ** 2)
    a = a * (1 + .20 * lip)
    U, W_ = u * 1.13, v * 1.30
    for along, across, L, n in ((U, W_, 1.13, 10), (W_, U, 1.30, 11)):
        M = 1.30 if L == 1.13 else 1.13
        s = (along / L * n) % 1.0 - .5
        for q in (across, M - across):
            dx, dy = s * L / n, q - .058
            d = np.hypot(dx, dy)
            a = np.where(d < .0175, a * (1.13 - (.0 + 13 * (dx + dy)).clip(-.26, .30)), a)
            a = np.where((d >= .0175) & (d < .0245), a * .62, a)
    tone = np.clip((1 - a) * .45, -.10, .18)                                    # where it is dark it is brown, not green
    return np.stack([a * (1 + .10 * tone), a * (1 - .16 * tone), a * (1 - .55 * tone)], -1)


def tex_lit(h, w, inset):
    """A round window with a lamp behind it: r is the distance from the middle of the tile."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    r = np.hypot(u - .5, v - .5) * 2
    k = np.clip(1 - r, 0, 1)
    hot = np.exp(-(np.hypot(u - .5, v - .46) * 2 / .24) ** 2)
    base = np.stack([.60 + .36 * k + .10 * hot, .40 + .42 * k + .28 * hot, .22 + .25 * k + .62 * hot], -1)
    base = base * (1 - .45 * np.clip((r - .80) / .2, 0, 1))[..., None]
    sky = np.exp(-(((u - .33) / .13) ** 2 + ((v - .74) / .055) ** 2))[..., None]
    return np.clip(base + sky * .25, 0, 1.12)


def tex_green(h, w, inset):
    """Thick green glass, deep in the middle, with the sky lying across its upper half."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    r = np.hypot(u - .5, v - .5) * 2
    a = .70 + .42 * np.clip(r, 0, 1) ** 1.6
    a = a * (1 - .40 * np.clip((r - .86) / .14, 0, 1))
    lamp = np.exp(-(np.hypot(u - .5, v - .40) * 2 / .55) ** 2)[..., None] * np.array((.55, .34, .05))
    sky = (np.exp(-(((u - .40 + (v - .7) * .5) / .22) ** 2 + ((v - .76) / .07) ** 2)) + .5 * np.exp(-(((u - .66) / .05) ** 2 + ((v - .66) / .10) ** 2)))[..., None]
    return np.clip(a[..., None] * np.ones(3) + lamp + sky * np.array((.75, .62, .60)), 0, 1.7)


def tex_tread(h, w, inset):
    """An iron walkway: narrow slats across with dark gaps, worn bright down the middle."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    s = np.clip(A._swatch("iron", h, w, 1.0), .6, 1.3)
    g = np.abs(((u * 9) % 1.0) - .5) * 2
    a = s * (1 - .55 * np.clip((g - .80) / .12, 0, 1)) * (.92 + .22 * np.exp(-((v - .5) / .22) ** 2))
    return a[..., None] * np.ones(3)


CFG = {
    "id": "lantern-fish", "seed": 23,
    "materials": {
        "plate": (tex_plate, "#b8934f", 1.0, 256),
        "brass": ("iron", "#bb934c", .5, 128),
        "red": ("iron", "#a34a34", .8, 128),
        "iron": ("iron", "#4b4744", .6, 128),
        "tread": (tex_tread, "#55504b", 1.0, 128),
        "lit": (tex_lit, "#ffbf66", .3, 128),
        "green": (tex_green, "#5f8a6c", .3, 128),
        "glow": (A.tex_glass, "#ffd58a", .3, 64),
        "bronze": ("iron", "#cf9a55", .4, 64),
        "rope": (A.C.tex_rope, "#8d7350", .35, 64),
        "dark": (None, "#1a1613", .5, 64),
    },
    "glow": ("glow", "lit"), "stain": {"plate": (.16, 1.5), "red": (.18, .5), "iron": (.12, .6)},
    "floor": .48, "tris": 13000, "mb": 1.25, "moving_out": ("propeller", "rudder", "planes-stern", "planes-bow", "lantern", "funnel-lid", "hatch"),
    "sizes": [("nose ring to propeller", "hi.y - lo.y", 11.0, .15), ("keel under water", "lo.z", -1.10, .03), ("keel to top of tower", "b['hatch'][1].z + 1.1", 3.7, .12),
              ("keel to top of funnel", "b['funnel-lid'][1].z + 1.1", 4.3, .06), ("through the hull", "2 * %s" % 1.30, 2.6, .01)],
}
A.begin(CFG)
PL, BR, RE, IR, TR, LT, GR, GL, BZ, RO, DK = (CAT[n] for n in ("plate", "brass", "red", "iron", "tread", "lit", "green", "glow", "bronze", "rope", "dark"))
B = Part("lantern-fish")

# ------------------------------------------------------------------ the hull
PROFILE = [(-5.32, .645), (-5.0, .84), (-4.65, .98), (-4.25, 1.10), (-3.7, 1.19), (-3.1, 1.245), (-2.0, 1.29), (-.87, 1.30), (.2, 1.22), (1.2, 1.08), (2.3, .84), (3.0, .64), (3.74, .44), (4.5, .27), (5.17, .155)]
AXIS = [(-5.4, .33), (-4.0, .30), (.0, .30), (3.0, .36), (5.5, .42)]
rad, axz = lambda y: curve(PROFILE, y), lambda y: curve(AXIS, y)
ridge = lambda y: axz(y) + rad(y)
SEAMS = [-5.30, -4.30, -3.17, -2.04, -.90, .22, 1.25, 2.30, 3.55, 5.12]           # nine rings
N = 30


def skin(y, a, lift=0.0):
    """A point on the hull; a from the top, round over port."""
    r = rad(y) + lift
    return V(r * math.sin(a), y, axz(y) + r * math.cos(a))


for k, (y0, y1) in enumerate(zip(SEAMS, SEAMS[1:])):
    m = (4, 3, 2, 2, 2, 2, 2, 2, 2)[k]
    off = (k % 2) * .5
    g = [[skin(lerp(y0, y1, i / m), TAU * (j + off * 5) / N) for j in range(N + 1)] for i in range(m + 1)]
    tint = [rr.uniform(.90, 1.07) for _ in range(6)]
    sheet(B, PL, g, lambda i, j: (i / m, (j % 5) / 5, (i + 1) / m, (j % 5 + 1) / 5), lambda q: V(0, q.y, axz(q.y)), lambda i, j: tint[j // 5])
for k, y in enumerate(SEAMS[1:-1]):                                          # a strap over each seam, with real rivets
    w = .050
    g = [[skin(y + dy, TAU * j / N, l) for j in range(N + 1)] for dy, l in ((-w, -.004), (-w + .012, .016), (w - .012, .016), (w, -.004))]
    sheet(B, BR, g, lambda i, j: (i / 6, (j % 6) / 6, (i + 1) / 6, (j % 6 + 1) / 6), lambda q: V(0, q.y, axz(q.y)), lambda i, j: .86)
    n = max(8, int(rad(y) * TAU / .30))
    for i in range(n):
        a = TAU * (i + .5) / n
        if abs(a - math.pi) > .25 and rad(y) * abs(math.sin(a)) > (.33 if a < 1 or a > 5 else 0):
            A.rivet(B, BR, skin(y, a, .015), skin(y, a, 1) - skin(y, a), .052, .020)
lathe(B, BR, V(0, 5.06, axz(5.1)), Y, X, [(0, .19, .19), (.03, .205, .205), (.12, .20, .20), (.16, .14, .14), (.30, .115, .115), (.30, .07, .07)], sides=12)       # the stern gland


def glass(P, c, at, n, r, dome, up=Z, sides=14):
    """A bulging round pane whose picture is centred on it."""
    at, n = Vector(at), Vector(n).normalized()
    u = (Vector(up) - n * n.dot(Vector(up))).normalized()
    v = u.cross(n)
    ring = lambda k, h: [at + n * h + (u * math.cos(TAU * i / sides) + v * math.sin(TAU * i / sides)) * r * k for i in range(sides + 1)]
    rows = [ring(1.0, 0), ring(.62, dome * .72), ring(0, dome)]
    ks = (1.0, .62, 0)
    was, P.smooth = P.smooth, True
    a0, b0, a1, b1 = A.bh.tile_uv_rect(A.W.TILE[c])
    vs = [[P.bm.verts.new(p) for p in q[:-1]] for q in rows[:2]] + [[P.bm.verts.new(at + n * dome)] * sides]
    for i in range(2):
        for j in range(sides):
            j1 = (j + 1) % sides
            q = [vs[i][j], vs[i][j1], vs[i + 1][j1], vs[i + 1][j]] if i == 0 else [vs[1][j], vs[1][j1], vs[2][0]]
            f = P.face(q, c, at - n)
            for l in f.loops:
                d = l.vert.co - at
                l[P.uv].uv = (a0 + (.5 + d.dot(v) / r * .49) * (a1 - a0), b0 + (.5 + d.dot(u) / r * .49) * (b1 - b0))
            f[P.keep] = 1
            f[P.tl] = 1.0
    P.smooth = was


def window(P, c, n, r, bolts=8, sides=12, deep=.26, pane=LT, dome=.35):
    """A side window: a flange bolted to the plates, a raised bezel, a bulging lit pane."""
    c, n = Vector(c), Vector(n).normalized()
    g = r * .60
    lathe(P, BR, c, n, Z, [(-deep, r, r), (.030, r * .98, r * .98), (.030, r * .80, r * .80), (.080, r * .77, r * .77), (.088, r * .68, r * .68), (.050, g, g)], sides=sides)
    glass(P, pane, c + n * .046, n, g * 1.02, g * dome, sides=sides)
    u = (Z - n * n.z).normalized()
    v = n.cross(u)
    for k in range(bolts):
        a = TAU * (k + .5) / bolts
        A.rivet(P, BR, c + (u * math.cos(a) + v * math.sin(a)) * r * .885 + n * .031, n, r * .15, r * .07)


ports = {}
for i, (y, r) in enumerate(((-3.73, .39), (-2.60, .41), (-1.47, .41), (-.34, .41), (.74, .39), (1.77, .36))):
    z = .52
    d = z - axz(y)
    x = math.sqrt(rad(y) ** 2 - d * d)
    slope = (rad(y + .1) - rad(y - .1)) / .2
    for sg in (1, -1):
        n = V(sg, -slope * .9, .10).normalized()
        window(B, V(sg * (x + .015), y, z), n, r)
        ports["port-%d" % (i + 1 + (0 if sg > 0 else 6))] = (sg * (x + .10), y, z)

# the nose: one great window, a brass cross over it
NC = V(0, -5.31, axz(-5.31))
NN = -Y
lathe(B, BR, NC, NN, Z, [(-.12, .675, .675), (.02, .690, .690), (.045, .675, .675), (.050, .575, .575), (.125, .56, .56), (.14, .51, .51), (.09, .47, .47)], sides=20)
glass(B, GR, NC + NN * .085, NN, .48, .115, sides=20)
for k in range(14):
    a = TAU * (k + .5) / 14
    A.rivet(B, BR, NC + V(math.sin(a) * .637, 0, math.cos(a) * .637) + NN * .046, NN, .070, .032)
for d in (X, Z):
    s = Z if d is X else X
    pts = [NC + d * t + NN * (.125 + .115 * (1 - (abs(t) / .5) ** 2)) for t in (-.52, -.30, 0, .30, .52)]
    A.bent(B, BR, pts, .050, .045, NN)
lathe(B, BR, NC + NN * .225, NN, Z, [(0, .075, .075), (.045, .065, .065), (.055, 0, 0)], sides=8)

# ------------------------------------------------------------------ the keel
ky = [-4.55, -4.30, -3.9, -3.3, -2.2, -.9, .3, 1.3, 2.1, 2.8, 3.3]
kz = lambda y: max(-1.1, axz(y) - rad(y) - .075) if y > -4.4 else axz(y) - rad(y) - .02
rows = []
for y in ky:
    t = min(1, (y + 4.55) / .4, (3.3 - y) / .5)
    top, bot, w = axz(y) - rad(y) + .10, kz(y), .05 + .07 * t
    rows.append([V(w, y, top), V(w, y, bot + .03), V(w * .7, y, bot), V(-w * .7, y, bot), V(-w, y, bot + .03), V(-w, y, top)])
sheet(B, IR, rows, lambda i, j: ((i % 2) / 2, j / 5, (i % 2 + 1) / 2, (j + 1) / 5), lambda q: V(0, q.y, axz(q.y)), smooth=False)
for sg in (1, -1):                                                           # the flange it is riveted on by
    pts = [skin(y, math.pi - sg * .30, .014) for y in ky[1:-1]]
    inn = [skin(y, math.pi - sg * .08, .012) for y in ky[1:-1]]
    sheet(B, IR, [[p, q] for p, q in zip(pts, inn)], lambda i, j: ((i % 2) / 2, .1, (i % 2 + 1) / 2, .4), lambda q: V(0, q.y, axz(q.y)))
    for i in range(18):
        y = lerp(-4.1, 2.6, i / 17)
        A.rivet(B, IR, skin(y, math.pi - sg * .235, .012), skin(y, math.pi - sg * .235, 1) - skin(y, math.pi - sg * .235), .05, .02)

# ------------------------------------------------------------------ the tower, its cap and hatch
TY, TWR = -1.16, .70
g = [[V(r * math.sin(TAU * j / 24), TY + r * math.cos(TAU * j / 24), z) for j in range(25)] for z, r in ((1.42, TWR), (1.95, TWR), (2.36, TWR))]
sheet(B, PL, g, lambda i, j: (i / 2, (j % 6) / 6, (i + 1) / 2, (j % 6 + 1) / 6), V(0, TY, 1.9), lambda i, j: (1.0, .94, 1.04, .97)[j // 6])
lathe(B, BR, V(0, TY, 1.40), Z, X, [(0, .86, .86), (.17, .82, .82), (.20, .735, .735), (.26, .70, .70)], sides=24)
lathe(B, BR, V(0, TY, 2.28), Z, X, [(0, .70, .70), (.01, .725, .725), (.07, .725, .725)], sides=24)
lathe(B, IR, V(0, TY, 2.33), Z, X, [(0, .70, .70), (.0, .80, .80), (.035, .80, .80), (.075, .72, .72), (.135, .50, .50), (.165, .34, .34), (.17, .20, .20)], sides=24)
for k in range(12):
    a = TAU * (k + .5) / 12
    A.rivet(B, IR, V(.755 * math.sin(a), TY + .755 * math.cos(a), 2.382), V(math.sin(a) * .4, math.cos(a) * .4, 1), .055, .020)
    A.rivet(B, BR, V(.79 * math.sin(a), TY + .79 * math.cos(a), 1.575), V(math.sin(a), math.cos(a), 1), .05, .020)
for deg in (-100, -50, 0, 50, 100):
    a = math.radians(deg)
    n = V(math.sin(a), -math.cos(a), 0)
    window(B, V(0, TY, 2.0) + n * .69, n, .185, bolts=6, sides=10, deep=.06)
lathe(B, BR, V(0, TY, 2.47), Z, X, [(0, .33, .33), (.05, .325, .325), (.05, .27, .27), (-.04, .27, .27)], sides=16)
lathe(B, DK, V(0, TY, 2.485), Z, X, [(0, .28, .28), (.001, 0, 0)], sides=10)
H, HP = Part("hatch"), (0, TY + .33, 2.53)
lathe(H, IR, V(0, TY, 2.522), Z, X, [(0, .0, .0), (.0, .335, .335), (.030, .335, .335), (.055, .25, .25), (.075, 0, 0)], sides=16)
A.ring_bar(H, BR, V(0, TY, 2.605), Z, .10, .014, seg=10, sides=3)
for t in range(3):
    a = TAU * t / 3
    beam(H, BR, V(0, TY, 2.600), V(.10 * math.cos(a), TY + .10 * math.sin(a), 2.605), .022, .018, ends=False)
for sx in (1, -1):
    box(H, IR, (sx * .09, TY + .31, 2.548), (.05, .12, .035))
    box(B, IR, (sx * .09, TY + .36, 2.525), (.07, .06, .06))
tube(B, IR, [V(-.16, HP[1], 2.545), V(.16, HP[1], 2.545)], [.017] * 2, sides=5, caps=(True, True))

# ------------------------------------------------------------------ the funnel and its lid
FY = .10
lathe(B, IR, V(0, FY, 1.40), Z, X, [(0, .34, .34), (.15, .33, .33), (.19, .27, .27), (.27, .25, .25), (.31, .205, .205), (.95, .200, .200), (.95, .222, .222), (1.01, .222, .222), (1.01, .200, .200),
                                    (1.58, .200, .200), (1.62, .245, .245), (1.70, .250, .250), (1.72, .235, .235), (1.72, .185, .185), (1.45, .18, .18)], sides=16)
lathe(B, DK, V(0, FY, 2.90), Z, X, [(0, .19, .19), (.001, 0, 0)], sides=8)
for k in range(8):
    a = TAU * (k + .5) / 8
    A.rivet(B, IR, V(.30 * math.sin(a), FY + .30 * math.cos(a), 1.571), V(math.sin(a), math.cos(a), 1), .05, .02)
    A.rivet(B, IR, V(.222 * math.sin(a), FY + .222 * math.cos(a), 2.38), V(math.sin(a), math.cos(a), 0), .035, .014)
L, LP = Part("funnel-lid"), (0, FY + .27, 3.135)
lathe(L, IR, V(0, FY, 3.122), Z, X, [(0, 0, 0), (0, .245, .245), (.028, .245, .245), (.060, .13, .13), (.075, 0, 0)], sides=16)
box(L, IR, (0, FY + .25, 3.140), (.07, .13, .03))
A.ring_bar(L, IR, V(0, FY - .04, 3.20), X, .035, .010, seg=6, sides=3)
box(B, IR, (.055, FY + .27, 3.10), (.03, .07, .10))
box(B, IR, (-.055, FY + .27, 3.10), (.03, .07, .10))
tube(B, IR, [V(-.085, LP[1], LP[2]), V(.085, LP[1], LP[2])], [.013] * 2, sides=4, caps=(True, True))
tube(B, IR, [V(0, FY + .30, 3.06), V(0, FY + .34, 2.5), V(0, FY + .36, 1.70)], [.009] * 3, sides=3)                       # the rod that shuts it from below

# ------------------------------------------------------------------ the walkway and its rail
HALF = .33
wz = lambda y: curve([(-3.55, ridge(-3.55) + .02), (-3.0, 1.575), (-.9, 1.62), (.6, 1.545), (1.6, ridge(1.6) + .02), (2.6, ridge(2.6) + .025), (3.55, ridge(3.55) + .03)], y)
wy = [lerp(-3.55, 3.55, i / 16) for i in range(17)]
half = lambda y: curve([(-3.55, .24), (-3.2, HALF), (2.2, HALF), (3.55, .15)], y)
foot = lambda y: max(axz(y), axz(y) + math.sqrt(max(0, rad(y) ** 2 - half(y) ** 2)) - .02)
sheet(B, TR, [[V(half(y), y, wz(y)), V(-half(y), y, wz(y))] for y in wy], lambda i, j: ((i % 2) / 2, 0, (i % 2 + 1) / 2, 1), lambda q: q - Z, smooth=False)
for sg in (1, -1):
    sheet(B, IR, [[V(sg * half(y), y, wz(y)), V(sg * (half(y) + .012), y, foot(y))] for y in wy], lambda i, j: ((i % 2) / 2, .1, (i % 2 + 1) / 2, .35), lambda q: V(0, q.y, q.z), smooth=False)
quad(B, IR, [V(.24, -3.55, wz(-3.55)), V(-.24, -3.55, wz(-3.55)), V(-.24, -3.55, ridge(-3.55) - .1), V(.24, -3.55, ridge(-3.55) - .1)], -Y)
quad(B, IR, [V(.15, 3.55, wz(3.55)), V(-.15, 3.55, wz(3.55)), V(-.15, 3.55, ridge(3.55) - .1), V(.15, 3.55, ridge(3.55) - .1)], Y)
RAIL = .44
for sg in (1, -1):
    for ys in ([-3.45, -2.95, -2.45, -1.95], [-.38, .32, 1.02, 1.72, 2.40, 3.0, 3.48]):
        top = lambda y, h=RAIL: V(sg * (half(y) - .025), y, wz(y) + h)
        for y in ys:
            tube(B, IR, [top(y, 0), top(y)], [.017, .013], sides=4)
            lathe(B, IR, top(y, RAIL - .012), Z, X, [(0, .013, .013), (.018, .026, .026), (.044, 0, 0)], sides=5)
            box(B, IR, top(y, .010), (.06, .06, .02))
        for h in (RAIL, RAIL * .52):
            tube(B, IR, [top(y, h) for y in ys], [.012] * len(ys), sides=3)
    p, q = V(sg * (half(3.48) - .025), 3.48, wz(3.48) + RAIL), V(sg * .02, 4.28, ridge(4.28) + .02)
    tube(B, RO, [p, p.lerp(q, .5) - Z * .07, q], [.010] * 3, sides=3)
    for y in (-3.95, 3.80):                                                    # mooring rings
        pass
box(B, IR, (0, 4.27, ridge(4.27) + .02), (.07, .09, .06))
for y in (-4.55,):                                                            # a mooring cleat ahead of the arm
    p = skin(y, 0)
    n = V(0, -.32, 1).normalized()
    beam(B, IR, p - n * .02, p + n * .08, .05, .05)
    beam(B, IR, p + n * .085 - X * .13, p + n * .085 + X * .13, .035, .035)

# ------------------------------------------------------------------ the arm and the lantern
AF = V(0, -4.08, ridge(-4.08))
HOOK = V(0, -5.20, 2.86)
lathe(B, IR, AF - Z * .05, Z, X, [(0, .19, .19), (.09, .185, .185), (.11, .10, .10), (.22, .085, .085), (.24, .065, .065)], sides=10)
for k in range(6):
    a = TAU * (k + .5) / 6
    A.rivet(B, IR, AF + V(.145 * math.sin(a), .145 * math.cos(a), .044), Z, .045, .02)
arm = [V(0, -4.08, 1.52), V(0, -4.09, 1.95), V(0, -4.17, 2.33), V(0, -4.33, 2.63), V(0, -4.58, 2.85), V(0, -4.87, 2.96), V(0, -5.12, 2.98), V(0, -5.22, 2.965)]
tube(B, IR, arm, [.062, .055, .050, .046, .042, .038, .034, .034], sides=8, caps=(False, True))
sphere(B, IR, (0, -5.235, 2.965), .052, sides=7, rows=4)
for q in (1, 3):
    d = (arm[q + 1] - arm[q - 1]).normalized()
    lathe(B, IR, arm[q] - d * .03, d, X, [(0, .058, .058), (.0, .070, .070), (.06, .068, .068), (.06, .05, .05)], sides=8)
A.ring_bar(B, IR, HOOK + Z * .045, X, .042, .012, seg=8, sides=4)                # the hook's eye
stay = V(0, -3.50, wz(-3.5) + .02)
tube(B, RO, [arm[3] + V(0, .05, 0), arm[3].lerp(stay, .55) - Z * .10, stay], [.009] * 3, sides=3)
G = Part("lantern")
o = HOOK
A.ring_bar(G, BR, o - Z * .055, Y, .060, .012, seg=10, sides=4)
hoop = [o + V(.235 * math.sin(t), 0, -.36 + .245 * math.cos(t)) for t in [math.radians(q) for q in (-96, -64, -32, 0, 32, 64, 96)]]
tube(G, BR, hoop, [.014] * 7, sides=4)
lathe(G, BR, o - Z * .145, -Z, X, [(0, .0, .0), (.0, .045, .045), (.045, .055, .055), (.06, .10, .10), (.10, .115, .115), (.13, .10, .10), (.15, .155, .155), (.20, .20, .20), (.225, .205, .205), (.235, .17, .17)], sides=14)
sheet(G, GL, [[o + V(r * math.cos(TAU * j / 14), r * math.sin(TAU * j / 14), z) for j in range(15)] for z, r in ((-.375, .165), (-.44, .215), (-.55, .240), (-.66, .215), (-.735, .160))],
      lambda i, j: (i / 4, (j % 7) / 7, (i + 1) / 4, (j % 7 + 1) / 7), o - Z * .55)
lathe(G, BR, o - Z * .73, -Z, X, [(0, .17, .17), (.01, .205, .205), (.045, .205, .205), (.06, .165, .165), (.11, .165, .165), (.12, .22, .22), (.165, .225, .225), (.185, .19, .19), (.185, 0, 0)], sides=14)
for k in range(6):
    a = TAU * (k + .5) / 6
    q = V(math.cos(a), math.sin(a), 0)
    tube(G, BR, [o + q * r + Z * z for z, r in ((-.365, .195), (-.45, .245), (-.55, .268), (-.65, .245), (-.745, .195))], [.010] * 5, sides=3)
A.ring_bar(G, BR, o - Z * .55, Z, .270, .011, seg=18, sides=3)

# ------------------------------------------------------------------ fins, planes and propeller
C0 = V(0, 4.85, axz(4.85))
fin = lambda d, n, tip: [C0 + Y * a + d * b * tip for a, b in ((-.58, .285), (-.40, .52), (-.12, .78), (.22, .98), (.50, 1.06), (.56, 1.02), (.54, .62), (.50, .24), (.0, .235))]


def blade(P, d, n, tip=1.0):
    pts = fin(d, n, tip)
    outline(P, RE, pts, n * .075, bevel=.16)
    for a, b in ((-.28, .42), (.02, .62), (.30, .80), (.36, .42)):
        for s in (1, -1):
            A.rivet(P, RE, C0 + Y * a + d * b * tip + n * s * .037, n * s, .05, .018)
    beam(P, IR, C0 + Y * -.30 + d * .27, C0 + Y * .42 + d * .27, .10, .05, up=d)                    # the shoe at its root
    beam(P, IR, C0 + Y * .53 + d * .22, C0 + Y * .55 + d * 1.03 * tip, .085, .03, up=n)            # an iron after edge


RD, PS, PB = Part("rudder"), Part("planes-stern"), Part("planes-bow")
for s in (1, -1):
    blade(RD, Z * s, X)
    blade(PS, X * s, Z, 1.12)
for d in (X, -X, Z, -Z):                                                       # the posts they turn on
    tube(B, IR, [C0, C0 + d * .275], [.055, .05], sides=7)
PO = V(0, -3.70, -.46)
for sg in (1, -1):
    d, n = V(sg * .80, 0, -.60), V(sg * .60, 0, .80)
    root = V(sg * (rad(-3.7) * .80), -3.70, axz(-3.7) - rad(-3.7) * .60)
    pts = [root + Y * a + d * b for a, b in ((-.34, -.06), (-.36, .16), (-.28, .52), (-.20, .58), (.24, .55), (.30, .48), (.28, .10), (.22, -.06))]
    outline(PB, RE, pts, n * .075, bevel=.16)
    for a, b in ((-.24, .16), (-.20, .42), (.18, .42), (.18, .16), (0, .46)):
        for s in (1, -1):
            A.rivet(PB, RE, root + Y * a + d * b + n * s * .037, n * s, .05, .018)
    lathe(B, IR, root - d * .06, d, Y, [(0, .14, .14), (.08, .13, .13), (.10, .08, .08), (.14, .07, .07)], sides=9)
P, pc = A.propeller("propeller", (0, 5.38, axz(5.38)), .62, "bronze", hub="bronze", twist=38, blades=4, width=2.3)
for v in P.bm.verts:                                                          # at rest the blades stand between the fins, so both show
    q = v.co - Vector(pc)
    v.co = Vector(pc) + V((q.x + q.z) * .70711, q.y, (q.z - q.x) * .70711)

# ------------------------------------------------------------------ the far copy
F = Part("lantern-fish-far")
fy = [-5.32, -4.9, -4.3, -3.17, -.9, 1.25, 2.9, 5.2]
sheet(F, PL, [[skin(y, TAU * j / 12) for j in range(13)] for y in fy], lambda i, j: (0, (j % 2) / 2, 1, (j % 2 + 1) / 2), lambda q: V(0, q.y, axz(q.y)))
lathe(F, BR, NC, NN, Z, [(-.1, .70, .70), (.05, .70, .70), (.12, .50, .50)], sides=12)
glass(F, GR, NC + NN * .1, NN, .50, .1, sides=10)
A.bent(F, IR, [V(0, y, kz(y) + .08) for y in ky[1::2]], .20, .18, Z)
for nme, (x, y, z) in ports.items():
    n = V(1 if x > 0 else -1, 0, .1)
    lathe(F, BR, V(x, y, z) - n * .16, n, Z, [(0, .40, .40), (.12, .39, .39), (.15, .25, .25)], sides=7)
    glass(F, LT, V(x, y, z) - n * .02, n, .26, .06, sides=6)
lathe(F, PL, V(0, TY, 1.4), Z, X, [(0, .72, .72), (.95, .70, .70)], sides=12)
lathe(F, IR, V(0, TY, 2.33), Z, X, [(0, .80, .80), (.04, .80, .80), (.2, .32, .32), (.27, 0, 0)], sides=12)
for deg in (-100, -50, 0, 50, 100):
    a = math.radians(deg)
    n = V(math.sin(a), -math.cos(a), 0)
    glass(F, LT, V(0, TY, 2.0) + n * .72, n, .13, .03, sides=5)
lathe(F, IR, V(0, FY, 1.4), Z, X, [(0, .33, .33), (.2, .26, .26), (.3, .2, .2), (1.6, .2, .2), (1.62, .25, .25), (1.79, .25, .25), (1.80, 0, 0)], sides=8)
sheet(F, TR, [[V(half(y), y, wz(y) + .02), V(-half(y), y, wz(y) + .02)] for y in wy[::4]], lambda i, j: (0, 0, 1, 1), lambda q: q - Z)
for sg in (1, -1):
    for ys in ([-3.45, -1.95], [-.38, 1.02, 2.40, 3.48]):
        top = lambda y, h=RAIL: V(sg * (half(y) - .025), y, wz(y) + h)
        tube(F, IR, [top(y) for y in ys], [.018] * len(ys), sides=3)
        for y in ys:
            tube(F, IR, [top(y, 0), top(y)], [.018] * 2, sides=3)
tube(F, IR, arm[::2] + [arm[-1]], [.06, .05, .045, .04, .04], sides=4)
lathe(F, BR, HOOK - Z * .1, -Z, X, [(0, .03, .03), (.12, .12, .12), (.26, .2, .2)], sides=6)
lathe(F, GL, HOOK - Z * .36, -Z, X, [(0, .17, .17), (.19, .25, .25), (.38, .17, .17)], sides=6)
lathe(F, BR, HOOK - Z * .74, -Z, X, [(0, .2, .2), (.17, .22, .22), (.171, 0, 0)], sides=6)
for d, n, t in ((Z, X, 1), (-Z, X, 1), (X, Z, 1.12), (-X, Z, 1.12)):
    A.prism(F, RE, [fin(d, n, t)[i] for i in (0, 2, 4, 6, 7)], n * .06)
for sg in (1, -1):
    d, n = V(sg * .80, 0, -.60), V(sg * .60, 0, .80)
    root = V(sg * (rad(-3.7) * .80), -3.70, axz(-3.7) - rad(-3.7) * .60)
    A.prism(F, RE, [root + Y * a + d * b for a, b in ((-.36, 0), (-.28, .55), (.26, .55), (.26, 0))], n * .06)
for k in range(4):
    a = TAU * (k + .5) / 4
    q, s = V(math.sin(a), 0, math.cos(a)), V(math.cos(a), 0, -math.sin(a))
    for f in (1, -1):
        quad(F, BZ, [Vector(pc) + q * .08 - s * .05, Vector(pc) + q * .34 - s * .15 - Y * .07, Vector(pc) + q * .62, Vector(pc) + q * .34 + s * .15 + Y * .07], Y * f)

pieces = {"lantern-fish": (B, (0, 0, 0)), "propeller": (P, pc), "rudder": (RD, tuple(C0)), "planes-stern": (PS, tuple(C0)), "planes-bow": (PB, tuple(PO)), "lantern": (G, tuple(HOOK)),
          "funnel-lid": (L, LP), "hatch": (H, HP)}
empties = {"helm": (0, TY, 1.75), "lamp": (tuple(HOOK - Z * .55), "lantern"), **ports, "funnel": (0, FY, 3.14), "bubbles": (0, FY, 3.05), "gangway": (HALF, -.15, wz(-.15)), "bow": (0, -5.45, .33), "stern": (0, 5.5, .42)}
sys.exit(0 if S.end(CFG, pieces, empties, F) else 1)
