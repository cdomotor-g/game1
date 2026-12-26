"""Drebbel's Folly, the rowed submarine (VEH-22), from docs/art/sheets/drebbels-folly.md: a tarred rowing boat under a laced dome of greased hide, six oars a side through leather
sleeves, two air tubes with cork floats, a round hatch, netted stones along her bottom.

    python tools/blender/vehicles-4/build_drebbels_folly.py               # writes staged/drebbels-folly.glb and checks it

Each bank of six oars is one piece with its origin on its line of ports, sleeves and all. A stroke is a turn about Y (dip and lift) and a lean along Y that grows with the distance
from the ports (the sweep), as the Concordia's; blades clear the water at 38 degrees of lift. `rudder` turns about Z, its tiller with it. `hatch` opens aft about X. `tubes` is
stretched along Z from its foot as she dives and `floats` (the two corks) goes up by as much as the tops of the tubes do. `drebbels-folly-far` is the far copy.
"""
import math
import sys

from sub_kit import A, CAT, Part, S, TAU, V, Vector, X, Y, Z, band, beam, box, cord, curve, frame_at, lathe, lerp, porthole, post, quad, rr, sheet, tube


def tex_hide(h, w, inset):
    """One hide, rail to ridge: u from hoop to hoop, v up. Greased, blotched, darker at its hems, with folds running up from the lashings."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    fine = A.bh.fbm(h, w, 34, 40, 4, 44)
    vein = np.abs(((A.bh.fbm(h, w, 5, 7, 4, 45) * 9) % 1.0) - .5) < .035              # creases
    a = 1 + (fine - fine.mean()) / fine.std() * .055 - .13 * A._seamless(vein.astype(float), 8)
    a = a * A._blotch(h, w, 4, 41, .13) * A._blotch(h, w, 11, 42, .055)
    du = np.minimum(u, 1 - u)
    a = a * (1 - .34 * np.clip(1 - du / .075, 0, 1) ** 1.4)
    a = a * (1 - .30 * np.clip(1 - v / .10, 0, 1)) * (1 - .22 * np.clip((v - .93) / .07, 0, 1))
    fold = np.sin(u * TAU * 5 + 2.2 * np.sin(v * 5)) * np.clip(1 - v / .55, 0, 1)
    a = a * (1 + .09 * fold)
    run = A.bh.fbm(h, w, 14, 3, 3, 19)                                      # grease that has run down
    a = a * (1 - .20 * np.clip((run - run.mean()) / run.std() - .7, 0, 1))
    warm = A.bh.fbm(h, w, 3, 3, 3, 23)
    warm = np.clip((warm - warm.mean()) / warm.std() * .055, -.09, .09)
    return np.stack([a * (1 + warm), a, a * (1 - warm * 1.6)], -1)


def tex_netted(h, w, inset):
    """A round stone in a rope net: two diamonds a tile each way."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    s = np.clip(A._swatch("stone", h, w, 1.0), .6, 1.3) * .92
    a, b = u * 3, v * 3
    d = np.minimum(np.abs(((a + b) % 1.0) - .5), np.abs(((a - b) % 1.0) - .5))
    rope, soft = np.clip(1.8 * (1 - d / .11), 0, 1)[..., None], np.clip(1 - d / .22, 0, 1)[..., None]
    base = (s[..., None] * np.array((.92, .95, 1.0))) * (1 - .42 * soft)
    tw = (.85 + .3 * np.sin((u + v) * TAU * 26))[..., None]
    return base * (1 - rope) + np.array((1.42, 1.14, .78)) * tw * rope


CFG = {
    "id": "drebbels-folly", "seed": 22,
    "materials": {
        "hide": (tex_hide, "#c08a4c", 1.0, 256),
        "tar": (A.tex_grain(1.5, 31, .14), "#6a6058", 1.0, 256),
        "netted": (tex_netted, "#8f8574", 1.0, 128),
        "honey": (A.tex_grain(1.4, 12, .10), "#806347", 1.0, 128),
        "red": (A.tex_grain(.8, 6, .06), "#a4452f", .8, 128),
        "lid": (A.tex_boards(5, .03, 14, True), "#7a6349", .55, 128),
        "oar": (A.tex_grain(1.2, 9, .10), "#c39a63", 1.0, 64),
        "cork": ("rock", "#c39c66", .3, 64),
        "iron": ("iron", "#4a4643", .5, 64),
        "brass": ("iron", "#cd9b45", .4, 64),
        "rope": (A.C.tex_rope, "#a5814f", .35, 64),
        "pane": (A.tex_glass, "#a9c0bc", .3, 64),
        "glow": (A.tex_glass, "#f3c87a", .3, 64),
        "dark": (None, "#1a1613", .5, 64),
    },
    "glow": ("glow",), "stain": {"tar": (.22, 1.4), "hide": (.10, 1.3), "red": (.14, .4), "honey": (.14, 1.0)},
    "floor": .48, "tris": 13000, "mb": 1.25, "moving_out": ("tubes", "floats", "hatch", "rudder", "oars-left", "oars-right"),
    "sizes": [("hull, stem to rudder irons", "hi.y - lo.y", 9.2, .12), ("across the oars", "b['oars-left'][1].x - b['oars-right'][0].x", 4.6, .10), ("bottom under water", "lo.z", -.90, .04),
              ("hatch lid above the stones", "b['hatch'][3].z + .9", 3.1, .10), ("tops of the tubes above the stones", "b['floats'][1].z + .9", 3.6, .05), ("rail to rail", "2 * %s" % 1.30, 2.6, .01)],
}
A.begin(CFG)
HI, TA, NE, HO, RE, LI, OA, CO, IR, BR, RO, PA, GL, DK = (CAT[n] for n in ("hide", "tar", "netted", "honey", "red", "lid", "oar", "cork", "iron", "brass", "rope", "pane", "glow", "dark"))
B = Part("drebbels-folly")
MID = lambda q: V(0, q.y, .3)

# ------------------------------------------------------------------ the boat: clinker planks, stem and stern post, a rail
YS = [-4.34, -4.12, -3.72, -3.1, -2.3, -1.3, -.4, .5, 1.4, 2.3, 3.1, 3.72, 4.12, 4.34]
rail_w = lambda y: curve([(-4.34, .06), (-4.12, .32), (-3.72, .66), (-3.1, .97), (-2.3, 1.17), (-1.3, 1.27), (-.4, 1.30), (.5, 1.30), (1.4, 1.26), (2.3, 1.14), (3.1, .93), (3.72, .64), (4.12, .32), (4.34, .07)], y)
rail_z = lambda y: curve([(-4.5, .80), (-4.34, .74), (-3.72, .58), (-2.3, .42), (-.4, .36), (.5, .36), (2.3, .42), (3.72, .56), (4.34, .70)], y)
low_z = lambda y: curve([(-4.34, .42), (-4.12, .10), (-3.72, -.28), (-3.1, -.50), (-2.3, -.59), (-.4, -.63), (.5, -.63), (2.3, -.59), (3.1, -.50), (3.72, -.27), (4.12, .10), (4.34, .44)], y)
ROWS = [(1.0, 0), (1.0, .17), (.985, .34), (.94, .51), (.83, .67), (.64, .82), (.36, .94), (.035, 1.0)]


def girth(y, k, out=0.0, sg=1):
    (f, d), (f0, d0), (f1, d1) = ROWS[k], ROWS[max(0, k - 1)], ROWS[min(len(ROWS) - 1, k + 1)]
    w, h = rail_w(y), rail_z(y) - low_z(y)
    fine = min(1, w / .9)                                                    # the ends are hollower than the middle
    g = lambda f_, d_: V(max(.04, w * lerp(f_ * (1 - .45 * d_), f_, fine)), y, rail_z(y) - h * d_)
    p, t = g(f, d), g(f1, d1) - g(f0, d0)
    n = V(-t.z, 0, t.x).normalized()
    p += n * out
    return V(sg * p.x, p.y, p.z)


NP = len(ROWS) - 1
for sg in (1, -1):
    for m in range(NP):
        B.tone = 1 + .10 * math.sin(m * 5.3 + sg)
        top, foot = [girth(y, m, .004, sg) for y in YS], [girth(y, m + 1, .034 if m < NP - 1 else .0, sg) for y in YS]
        at, run = {}, rr.uniform(0, 1)
        for i in range(len(YS) - 1):
            L = (YS[i + 1] - YS[i]) / 2.6
            if run + L > 1:
                run = 0.0
            at[i] = (run, run + L)
            run += L
        sheet(B, TA, list(zip(top, foot)), lambda i, j: (at[i][0], (m + .03) / NP, at[i][1], (m + .97) / NP), MID)
        if m < NP - 1:
            B.tone *= .72                                                    # the plank's lower edge stands proud of the next one down
            sheet(B, TA, list(zip(foot, [girth(y, m + 1, .004, sg) for y in YS])), lambda i, j: (at[i][0], .0, at[i][1], .05), lambda q: q + Z, smooth=False)
        B.tone = 1.0
        if m == 1:                                                      # the copper nails of the lap show as dark heads
            for i in range(2, len(YS) - 2):
                A.rivet(B, IR, girth(YS[i], m + 1, .03, sg) + Z * .045, V(sg, 0, 0), .035, .012)
    A.bent(B, HO, [V(sg * (rail_w(y) + .015), y, rail_z(y) + .0) for y in YS], .12, .09, Z)
    A.bent(B, TA, [V(sg * (rail_w(y) + .030), y, rail_z(y) - .13) for y in YS[1:-1]], .035, .045, Z, skip=(1,))
A.bent(B, HO, [V(0, -4.52, 1.00), V(0, -4.47, .72), V(0, -4.34, .36), V(0, -4.10, .0), V(0, -3.70, -.36), V(0, -3.1, -.58), V(0, -2.3, -.67)], .15, .13, X)
A.bent(B, HO, [V(0, 4.46, .98), V(0, 4.44, .50), V(0, 4.36, .24), V(0, 4.12, -.04), V(0, 3.70, -.36), V(0, 3.1, -.58), V(0, 2.3, -.67)], .15, .13, X)
post(B, HO, V(0, -2.35, -.67), V(0, 2.35, -.67), .13, .15)
for z in (.80, .50):
    box(B, IR, (0, -4.475 + (.80 - z) * .2, z), (.155, .175, .05))

# ------------------------------------------------------------------ the dome of hides over bent hoops
D0, D1 = -4.16, 4.10
ridge = lambda y: curve([(-4.16, .74), (-4.10, .93), (-3.95, 1.12), (-3.70, 1.31), (-3.30, 1.51), (-2.7, 1.73), (-2.1, 1.88), (-1.4, 1.98), (-.5, 2.05), (.3, 2.04), (1.2, 1.93), (2.0, 1.74), (2.75, 1.47), (3.4, 1.17), (3.85, .92), (4.10, .74)], y)
dome_w = lambda y: rail_w(y) * curve([(-4.16, .55), (-3.9, .96), (-3.4, 1.0), (3.4, 1.0), (3.9, .9), (4.1, .5)], y)
HOOPS = [-4.16, -2.92, -1.77, -.62, .53, 1.68, 2.83, 4.10]


def dome(y, a, sag=True):
    """The hide at y, `a` from the port rail (0) over the ridge to the starboard rail (pi). It hollows a little between the hoops."""
    r = 1.0
    if sag:
        for h0, h1 in zip(HOOPS, HOOPS[1:]):
            if h0 <= y <= h1:
                r = 1 - .040 * math.sin(math.pi * (y - h0) / (h1 - h0)) ** .8 * (.10 + .90 * abs(math.sin(2 * a)) ** .7) * min(1, (4.3 - abs(y)) / .9)
    c, s = math.cos(a), math.sin(max(0, min(math.pi, a)))
    z0 = rail_z(y) + .02
    x = dome_w(y) * math.copysign(abs(c) ** .80, c) * (1 + .035 * s)
    return V(x * r, y, z0 + (ridge(y) - z0) * s ** .92 * r)


NA, SUB = 9, 4
for q, (h0, h1) in enumerate(zip(HOOPS, HOOPS[1:])):
    ys = [lerp(h0, h1, i / SUB) for i in range(SUB + 1)]
    if q == 0:
        ys = [-4.16, -4.08, -3.90, -3.62, -3.28, -2.92]
    if q == 6:
        ys = [2.83, 3.2, 3.5, 3.78, 4.0, 4.10]
    n = len(ys) - 1
    for sg in (1, -1):
        flip, t0 = rr.random() < .5, rr.uniform(.88, 1.10)
        g = [[(lambda p: V(sg * p.x, p.y, p.z))(dome(y, math.pi / 2 * j / NA)) for j in range(NA + 1)] for y in ys]
        u = lambda i: (lambda t: 1 - t if flip else t)((ys[i] - h0) / (h1 - h0))
        sheet(B, HI, g, lambda i, j: (u(i), j / NA, u(i + 1), (j + 1) / NA), MID, lambda i, j: t0)
        # the hem, hanging over the rail in scallops
        m = max(2, round((h1 - h0) / .19))
        hem = []
        for i in range(2 * m + 1):
            y = lerp(max(h0, -4.10), min(h1, 4.02), i / (2 * m))
            e = V(sg * (max(dome_w(y), rail_w(y)) + (.050 if i % 2 == 0 else .090)), y, rail_z(y) + (.060 if i % 2 == 0 else .020))
            p = dome(y, .0)
            hem.append([V(sg * p.x * .985, y, p.z + .09), e])
        B.tone = t0 * .90
        sheet(B, HI, hem, lambda i, j: (i / (2 * m + 1), .0, (i + 1) / (2 * m + 1), .16), MID)
        B.tone = 1.0


def lace(f, y, a, n, s, tone=1.0):
    """One cross of cord over a seam at f(y, a); s: (half length across, half length along)."""
    p, ty, ta, nn = frame_at(f, y, a)
    for k in (1, -1):
        d = ty * s[0] + ta * s[1] * k
        cord(B, RO, [p - d, p + nn * .034, p + d], nn, .015)


flat = lambda y, a: dome(y, a, False)
for h in HOOPS[1:-1]:                                                        # the hoops show as ridges, with the hides laced together over them
    arc = [flat(h, math.pi * i / 16) for i in range(17)]
    cord(B, HO, arc, [frame_at(flat, h, math.pi * min(15.5, max(.5, i)) / 16)[3] for i in range(17)], .040)
    for i in range(10):
        lace(flat, h, math.pi * (i + .8) / 10.6, None, (.110, .090))
RY = [y for y in [lerp(-3.52, 3.95, i / 24) for i in range(25)] if not (-1.98 < y < -.82) and min(abs(y - h) for h in HOOPS) > .07]
tube(B, HO, [V(0, y, ridge(y) + .008) for y in [-3.55, -3.2, -2.7, -2.1, -1.8]], [.030] * 5, sides=3)
tube(B, HO, [V(0, y, ridge(y) + .008) for y in [-1.0, -.5, .3, 1.2, 2.0, 2.75, 3.4, 3.85, 4.12]], [.030] * 9, sides=3)
for y in RY:
    p, ty, ta, nn = frame_at(flat, y, math.pi / 2)
    for k in (1, -1):
        d = ty * .070 + X * .105 * k
        cord(B, RO, [p - d, p + nn * .030, p + d], nn, .015)
for y0, a0, dy, da, t in ((-.05, .95, .24, .20, .74), (2.22, 1.95, .20, .17, .80), (-3.35, 2.35, .16, .20, .84), (1.12, 2.30, .26, .16, .76)):      # patches, sewn on
    g = [[(lambda q: q[0] + q[3] * .014)(frame_at(dome, y0 + dy * u, a0 + da * v)) for v in (-1, -.33, .33, 1)] for u in (-1, 0, 1)]
    B.tone = t
    sheet(B, HI, g, lambda i, j: (.2 + .3 * i, .3 + .2 * j, .5 + .3 * i, .5 + .2 * j), MID)
    B.tone = 1.0
    for u, v in ((-1, -.5), (-1, .5), (1, -.5), (1, .5), (-.5, -1), (.5, -1), (-.5, 1), (.5, 1)):
        p, ty, ta, nn = frame_at(dome, y0 + dy * u, a0 + da * v)
        d = (ty if abs(u) == 1 else ta) * .045
        cord(B, RO, [p - d + nn * .012, p + d + nn * .008], nn, .011)

# the hem is lashed down to pegs under the rail
for sg in (1, -1):
    for i in range(19):
        y = lerp(-3.85, 3.8, i / 18)
        n = V(rail_w(y - .05) - rail_w(y + .05), 0, 0)
        out = V(sg, n.x / .1 * -1, 0).normalized()
        foot = V(sg * (rail_w(y) + .02), y, rail_z(y) - .20)
        tube(B, OA, [foot - out * .02, foot + out * .095 + Z * .02], [.027, .021], sides=3, caps=(False, True))
        k = foot + out * .06
        for dy in (-.075, .075):
            e = V(sg * (rail_w(y + dy) + .085), y + dy, rail_z(y) + .045)
            cord(B, RO, [e, k], out, .014)

for y0, y1 in ((-4.42, -3.80), (3.72, 4.40)):                                   # breast decks, closing her in ahead of the hides and behind them
    m = [lerp(y0, y1, i / 4) for i in range(5)]
    for a, b in zip(m, m[1:]):
        A.uvquad(B, HO, [V(rail_w(a), a, rail_z(a) - .01), V(rail_w(b), b, rail_z(b) - .01), V(-rail_w(b), b, rail_z(b) - .01), V(-rail_w(a), a, rail_z(a) - .01)], [(.1, .1), (.4, .1), (.4, .9), (.1, .9)], Z)

# ------------------------------------------------------------------ the window over the bow
p, ty, ta, nn = frame_at(flat, -3.83, math.pi / 2)
WN = V(0, -.80, .60)
WC = p + V(0, .10, .03) + WN * .10
porthole(B, WC, WN, .27, BR, PA, sides=14, bolts=9, deep=.34, dome=.40)
A.ring_bar(B, RO, WC - WN * .045, WN, .285, .020, seg=14, sides=3)

# ------------------------------------------------------------------ hatch
HT = V(0, -1.40, 0)
lathe(B, LI, V(0, -1.40, 1.70), Z, X, [(0, .53, .53), (.18, .52, .52), (.385, .50, .50)], sides=18, caps=(False, False))
lathe(B, HO, V(0, -1.40, 2.085), Z, X, [(0, .50, .50), (.0, .40, .40), (-.08, .40, .40)], sides=18)
lathe(B, DK, V(0, -1.40, 2.02), Z, X, [(0, .42, .42), (.001, 0, 0)], sides=12)
lathe(B, IR, V(0, -1.40, 2.0), Z, X, [(0, .512, .512), (.0, .520, .520), (.05, .518, .518), (.05, .50, .50)], sides=18)
A.ring_bar(B, RO, V(0, -1.40, 1.965), Z, .540, .030, seg=16, sides=3)            # the hide is roped down round the coaming
for sx in (1, -1):
    box(B, IR, (sx * .20, -.875, 2.06), (.09, .10, .10))
H = Part("hatch")
HP = (0, -.885, 2.115)
for i in range(6):                                                           # boards, cut to a round
    x0, x1 = -.55 + i * 1.1 / 6 + .006, -.55 + (i + 1) * 1.1 / 6 - .006
    e = lambda x: math.sqrt(max(.0, .553 ** 2 - x * x))
    xs = [x0, (x0 + x1) / 2, x1]
    ring = [V(x, -1.40 - e(x), 0) for x in xs] + [V(x, -1.40 + e(x), 0) for x in reversed(xs)]
    H.tone = rr.uniform(.86, 1.10)
    up, dn = [q + Z * 2.180 for q in ring], [q + Z * 2.088 for q in ring]
    for a, b, c, d in zip(up, up[1:] + up[:1], dn[1:] + dn[:1], dn):
        if (a - b).length > 1e-4:
            quad(H, HO, [a, b, c, d], (a + b) / 2 - V(0, -1.40, 2.18))
    A.uvquad(H, HO, [up[0], up[1], up[4], up[5]], [(0, .1), (0, .25), (1, .25), (1, .1)], Z, H.tone)
    A.uvquad(H, HO, [up[1], up[2], up[3], up[4]], [(0, .25), (0, .4), (1, .4), (1, .25)], Z, H.tone)
H.tone = 1.0
for y in (-1.66, -1.14):
    L = math.sqrt(.553 ** 2 - (y + 1.40) ** 2) - .04
    box(H, HO, (0, y, 2.198), (2 * L, .10, .045))
    for x in (-.30, -.1, .1, .30):
        A.rivet(H, IR, V(x, y, 2.220), Z, .035, .012)
lathe(H, IR, V(0, -1.40, 2.178), Z, X, [(0, .085, .085), (.03, .08, .08), (.07, .035, .035), (.10, 0, 0)], sides=8)
A.ring_bar(H, IR, (0, -1.40, 2.335), Y, .085, .016, seg=12, sides=4)
for sx in (1, -1):
    box(H, IR, (sx * .20, -1.02, 2.215), (.06, .34, .022))
    lathe(H, IR, V(sx * .20 - .055, -.885, 2.115), X, Y, [(0, .028, .028), (.11, .028, .028)], sides=6, caps=(True, True))

# ------------------------------------------------------------------ the air tubes and their floats
T, FL = Part("tubes"), Part("floats")
FEET = ((.20, -2.44), (-.20, -2.10))
for x, y in FEET:
    z = dome(y, math.acos(min(1, x / dome_w(y))) if x > 0 else math.pi - math.acos(min(1, -x / dome_w(y))), False).z
    lathe(B, RE, V(x, y, z - .10), Z, X, [(0, .20, .20), (.09, .165, .165), (.13, .125, .125), (.20, .108, .108)], sides=10)          # a boot, sewn to the hide
    A.ring_bar(B, RO, V(x, y, z + .055), Z, .115, .018, seg=10, sides=3)
    for k in range(8):
        a = TAU * k / 8
        q = V(math.cos(a), math.sin(a), 0)
        cord(B, RO, [V(x, y, z - .015) + q * .150, V(x, y, z - .06) + q * .205], q + Z, .012)
    rows = [(0, .088, .088)]
    for k in range(5):                                                       # leather over rings: they draw apart as she goes down
        s = (k + .5) * .145
        rows += [(s, .097, .097), (s + .072, .076, .076)]
    lathe(T, RE, V(x, y, 1.78), Z, X, rows, sides=9)
    lathe(FL, CO, V(x, y, 2.46), Z, X, [(0, .080, .080), (.01, .120, .120), (.12, .136, .136), (.225, .122, .122), (.240, .10, .10), (.240, .060, .060), (.17, .055, .055)], sides=10)
    lathe(FL, DK, V(x, y, 2.62), Z, X, [(0, .058, .058), (.001, 0, 0)], sides=8)
    lathe(FL, BR, V(x, y, 2.555), Z, X, [(0, .143, .143), (.030, .143, .143)], sides=10)
    for sx in (1, -1):
        A.ring_bar(FL, IR, V(x + sx * .155, y, 2.57), Y, .024, .008, seg=6, sides=3)
A.rope(B, V(.20, -2.44, dome(-2.44, math.pi / 2, False).z + .02), V(0, -1.93, 1.975), .012, .03, 3)
A.rope(B, V(-.20, -2.10, dome(-2.1, math.pi / 2, False).z + .03), V(-.18, -1.90, 1.97), .012, .02, 2)

# ------------------------------------------------------------------ the oars and their sleeves
PX, PZ, N, GAP = 1.335, .66, 6, .87
OY = [-2.20 + GAP * i for i in range(N)]
TIP = V(2.235, 0, -.70)
dd = (TIP - V(PX, 0, PZ)).normalized()
nn2 = V(dd.z, 0, -dd.x)
banks = {}
for sg, side in ((1, "left"), (-1, "right")):
    P = Part("oars-" + side)
    for y in OY:
        P.tone = rr.uniform(.88, 1.10)
        c = V(PX, y, PZ)
        L = (TIP - V(PX, 0, PZ)).length
        tube(P, OA, [c, c + dd * (L - .74), c + dd * (L - .02)], [.038, .033, .018], sides=5, caps=(False, True))
        w = (nn2 * math.cos(math.radians(32)) + Y * math.sin(math.radians(32))).normalized()                # blades set a third over from square, so they show from the side and still push
        t = w.cross(dd).normalized()
        prof = [(.80, .028, .020), (.60, .100, .015), (.16, .134, .011), (0, .106, .006)]
        for f in (1, -1):
            for (q0, w0, h0), (q1, w1, h1) in zip(prof, prof[1:]):
                p0, p1 = c + dd * (L - q0), c + dd * (L - q1)
                for s in (1, -1):
                    quad(P, OA, [p0 + t * f * .022, p1 + t * f * .016, p1 + w * s * w1 + t * f * h1 * .6, p0 + w * s * w0 + t * f * h0 * .6], t * f)
        for (q0, w0, h0), (q1, w1, h1) in zip(prof, prof[1:]):
            for s in (1, -1):
                p0, p1 = c + dd * (L - q0) + w * s * w0, c + dd * (L - q1) + w * s * w1
                quad(P, OA, [p0 + t * h0 * .6, p1 + t * h1 * .6, p1 - t * h1 * .6, p0 - t * h0 * .6], w * s)
        P.tone = rr.uniform(.90, 1.08)
        lathe(P, RE, c - dd * .06, dd, Y, [(0, .165, .165), (.10, .172, .172), (.185, .148, .148), (.27, .168, .168), (.40, .148, .148), (.455, .116, .116), (.55, .138, .138), (.55, .04, .04)], sides=7, caps=(False, False))
        P.tone = 1.0
        for q, r in ((.125, .150), (.395, .120)):
            band(P, RO, c + dd * q, dd, r - .004, sides=7)
        # the fixed cuff the sleeve is sewn to
        e = V(sg * PX, y, PZ)
        inw = V(-sg * .92, 0, .38).normalized()
        B.tone = .86
        lathe(B, HI, e + inw * .24, -inw, Y, [(0, .30, .30), (.16, .235, .235), (.27, .185, .185)], sides=9, caps=(False, False))
        B.tone = 1.0
        band(B, RO, e + inw * .035, inw, .205, .040, .014, 9)
        for k in range(5):
            a = TAU * (k + .5) / 5
            s1, s2 = Y, inw.cross(Y)
            q = s1 * math.cos(a) + s2 * math.sin(a)
            cord(B, RO, [e + inw * .02 + q * .218, e + inw * .17 + q * .272], q, .013)
    if sg < 0:
        for v in P.bm.verts:
            v.co.x = -v.co.x
        for f in P.bm.faces:
            f.normal_flip()
    banks["oars-" + side] = (P, (sg * PX, 0, PZ))

# ------------------------------------------------------------------ rudder, tiller and lantern
R = Part("rudder")
RP = (0, 4.60, .30)
tube(R, HO, [V(0, 4.60, 1.02), V(0, 4.60, -.30)], [.055, .050], sides=8, caps=(True, True))
blade = [V(0, 4.60, .06), V(0, 4.74, .10), V(0, 4.98, -.02), V(0, 5.06, -.30), V(0, 5.00, -.62), V(0, 4.72, -.68), V(0, 4.56, -.60), V(0, 4.52, -.25)]
A.prism(R, OA, blade, X * .055)
for z in (-.10, -.42):
    box(R, IR, (0, 4.76, z), (.075, .50, .05))
    for y in (4.68, 4.92):
        for sx in (1, -1):
            A.rivet(R, IR, V(sx * .038, y, z), X * sx, .035, .012)
tube(R, HO, [V(0, 4.60, .94), V(0, 4.32, .98), V(0, 3.86, .98)], [.040, .034, .028], sides=6, caps=(True, True))
for z in (.78, .42):
    box(B, IR, (0, 4.52, z), (.17, .20, .045))
    lathe(B, IR, V(0, 4.60, z - .035), Z, X, [(0, .078, .078), (.07, .078, .078)], sides=8)
lathe(B, RE, V(0, 3.72, .97), Y, Z, [(-.12, .15, .15), (.03, .115, .115), (.14, .075, .075), (.24, .062, .062), (.27, .066, .066)], sides=9)         # the tiller's own sleeve
A.ring_bar(B, RO, V(0, 3.92, .97), Y, .066, .014, seg=9, sides=3)
LF = V(.0, 4.37, 1.10)
box(B, HO, (0, 4.42, 1.03), (.20, .26, .05))
for sx in (1, -1):                                                           # the bracket straddles the tiller
    beam(B, IR, V(sx * .085, 4.42, .60), V(sx * .085, 4.42, 1.03), .035, .05, ends=False)
A.lantern(B, LF - Z * .045, .92, glass="glow", metal="iron", sides=7)

# ------------------------------------------------------------------ the ballast: round stones in nets
for sg in (1, -1):
    line = []
    for i in range(15):
        y = -3.22 + i * .46
        r = rr.uniform(.200, .222) * (.88 if i in (0, 14) else 1)
        x = curve([(-3.3, .34), (-2.4, .62), (-1.0, .76), (1.0, .76), (2.4, .62), (3.3, .34)], y) + rr.uniform(-.02, .02)
        c = V(sg * x, y, -.90 + r * .93)
        rt = rr.uniform(0, 6)
        g = [[c + V(math.cos(TAU * k / 7 + rt) * math.sin(math.pi * j / 4) * r * 1.06, math.sin(TAU * k / 7 + rt) * math.sin(math.pi * j / 4) * r * 1.06, -math.cos(math.pi * j / 4) * r * .94) for k in range(8)] for j in range(5)]
        t = rr.uniform(.84, 1.14)
        sheet(B, NE, g, lambda i_, j_: (i_ / 4, j_ / 7, (i_ + 1) / 4, (j_ + 1) / 7), c, lambda i_, j_: t)
        line.append(c + V(sg * .06, 0, r * .92))
    cord(B, RO, line, Z, .019)
    for k in range(0, 15, 2):                                                # slung from cleats on the planking
        y = line[k].y
        u = girth(y, 4, .05, sg)
        cord(B, RO, [line[k], u], V(sg, 0, .3), .015)
        box(B, HO, u, (.05, .12, .04))

# ------------------------------------------------------------------ the far copy
F = Part("drebbels-folly-far")
fy = [-4.34, -3.72, -2.3, -.4, 1.4, 3.1, 4.34]
for sg in (1, -1):
    ks = [0, 2, 4, 7]
    sheet(F, TA, [[girth(y, k, .01, sg) for k in ks] for y in fy], lambda i, j: (i / 6, j / 3, (i + 1) / 6, (j + 1) / 3), MID)
    dy = [-4.16, -3.9, -3.3, -1.77, .53, 2.83, 3.7, 4.10]
    sheet(F, HI, [[(lambda p: V(sg * p.x, p.y, p.z))(dome(y, math.pi / 2 * j / 4, False)) for j in range(5)] for y in dy], lambda i, j: (.05, j / 4, .95, (j + 1) / 4), MID, lambda i, j: .92 + .1 * (i % 2))
    A.bent(F, HO, [V(sg * (rail_w(y) + .05), y, rail_z(y)) for y in fy], .12, .10, Z)
    for y in OY:
        c, e = V(sg * PX, y, PZ), V(sg * TIP.x, y, TIP.z)
        d = (e - c).normalized()
        lathe(F, RE, c - d * .12, d, Y, [(0, .19, .19), (.62, .12, .12)], sides=5)
        beam(F, OA, c + d * .4, e, .06, .06, ends=False)
        q = V(d.z, 0, -d.x)
        for f in (1, -1):
            quad(F, OA, [e - d * .7 + q * .1 + Y * .05, e + q * .11 + Y * .08, e - q * .11 - Y * .08, e - d * .7 - q * .1 - Y * .05], Y * f)
    for i in range(7):
        y = -2.9 + i * .97
        lathe(F, NE, V(sg * curve([(-3.3, .38), (-1.0, .74), (1.0, .74), (3.3, .38)], y), y, -.90), Z, X, [(0, .1, .1), (.17, .2, .32), (.34, .08, .12)], sides=5)
beam(F, HO, V(0, -4.5, .98), V(0, -3.8, -.35), .12, .16)
beam(F, HO, V(0, 4.45, .98), V(0, 4.2, .0), .12, .16)
A.prism(F, OA, [V(0, 4.55, .1), V(0, 5.03, 0), V(0, 5.0, -.62), V(0, 4.55, -.62)], X * .06)
lathe(F, LI, V(0, -1.40, 1.75), Z, X, [(0, .52, .52), (.43, .55, .55), (.44, 0, 0)], sides=8)
for x, y in FEET:
    lathe(F, RE, V(x, y, 1.7), Z, X, [(0, .11, .11), (.80, .085, .085)], sides=5)
    lathe(F, CO, V(x, y, 2.46), Z, X, [(0, .13, .13), (.24, .12, .12), (.241, 0, 0)], sides=5)
lathe(F, BR, WC, WN, X, [(-.1, .27, .27), (.06, .24, .24), (.07, .16, .16)], sides=8)
lathe(F, PA, WC + WN * .06, WN, X, [(0, .17, .17), (.03, 0, 0)], sides=8)
lathe(F, GL, LF, Z, X, [(0, .11, .11), (.36, .11, .11)], sides=5)
lathe(F, IR, LF + Z * .36, Z, X, [(0, .14, .14), (.18, 0, 0)], sides=5)

pieces = {"drebbels-folly": (B, (0, 0, 0)), **banks, "rudder": (R, RP), "hatch": (H, HP), "tubes": (T, (0, -2.27, 1.78)), "floats": (FL, (0, -2.27, 2.46))}
empties = {"helm": (0, 3.2, .5), "port-bow": tuple(WC + WN * .15), "lantern-stern": tuple(LF + Z * .20), "breath": (0, .9, ridge(.9) + .05), "gangway": (1.30, -1.40, .45), "bow": (0, -4.5, .9), "stern": (0, 4.5, .9)}
sys.exit(0 if S.end(CFG, pieces, empties, F) else 1)
