"""The Red Lantern (VEH-14), from docs/art/sheets/red-lantern.md: a long flat-bowed junk with five ribbed red sails and a squat funnel among them.

    python tools/blender/ships/build_red_lantern.py        # writes staged/red-lantern.glb and checks it

Pieces: `sail-1` (at the bow) to `sail-5` each turn about Z on their mast; `rudder` and `tiller` turn about Z together; `lantern` swings on its hook; hide `cargo`
for an empty ship. Empties `funnel` (smoke) and `lantern-light`. `red-lantern-far` is the far copy.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ship_kit as S  # noqa: E402
import hull as H  # noqa: E402
from ship_kit import A, V, lerp, curve  # noqa: E402
from air_kit import CAT, Part, Vector, X, Y, Z, box, lathe, tube, panel, post, quad  # noqa: E402

CFG = {
    "id": "red-lantern", "seed": 74, "glow": ("glow",),
    "materials": {
        "oak": (A.tex_grain(1.7, 21, .20), "#a87c3f", 1.0, 256),
        "dark": (A.tex_grain(1.7, 23, .22), "#83602f", 1.0, 128),
        "deck": (A.tex_boards(6, .025, 14, True), "#97774a", 1.0, 128),
        "rail": (A.tex_grain(1.4, 12, .12), "#6e4c26", 1.0, 128),
        "spar": (S.tex_spar(1.3, 9, .10), "#7a5a33", 1.0, 128),
        "sail": (H.tex_cloth(.2, .7), "#a03a2e", 1.0, 128),
        "mat": (H.tex_plait, "#b09257", .55, 128),
        "green": (H.tex_shutter, "#7da481", 1.0, 64),
        "red": (H.tex_shutter, "#b85540", 1.0, 64),
        "funnel": ("iron", "#2e3439", .9, 128),
        "iron": ("iron", "#4a4641", .5, 64),
        "rope": (A.C.tex_rope, "#5d4c3a", .35, 64),
        "paper": ("canvas", "#c22c1c", .8, 64),
        "glow": (A.tex_glass, "#ff5a3a", 1.0, 64),
    },
    "stain": {"oak": (.26, 1.5), "dark": (.22, 1.6), "deck": (.24, 1.3), "sail": (.16, 1.6), "spar": (.14, 1.2), "funnel": (.55, .7), "mat": (.2, .9)},
    "floor": .5, "tris": 13000, "mb": 1.4,
    "sizes": [("bow to balcony", "b['red-lantern'][1].y - b['red-lantern'][0].y", 19.2, .35), ("bottom under water", "b['red-lantern'][0].z", -.8, .09), ("masttop above water", "hi.z", 11.6, .12),
              ("hull width with ribs", "b['red-lantern'][1].x - b['red-lantern'][0].x", 4.6, .2)],
}
A.begin(CFG)
OA, DA, DE, RA, SP, SA, MA, GN, RE, FU, IR, RO, PA, GL = (CAT[n] for n in ("oak", "dark", "deck", "rail", "spar", "sail", "mat", "green", "red", "funnel", "iron", "rope", "paper", "glow"))
B = Part("red-lantern")
rope = lambda a, b, r=.014, sag=0.0, n=1, P=B: A.rope(P, V(*a), V(*b), r, sag, n)

# ------------------------------------------------------------------ the hull: flat bottom, flat raked bow and stern
top = lambda y: curve([(-7.7, 2.70), (-6.4, 2.18), (-4.6, 1.58), (-2.2, 1.14), (0, 1.02), (2.6, 1.16), (5, 1.62), (6.6, 2.10), (7.75, 2.62)], y)
wide = lambda y: curve([(-7.7, 1.62), (-6, 1.93), (-3.5, 2.15), (0, 2.2), (4, 2.16), (6.4, 1.98), (7.75, 1.76)], y)
chine = lambda y: curve([(-7.7, .92), (-6, 1.45), (-3.5, 1.80), (0, 1.90), (4, 1.82), (6.4, 1.55), (7.75, 1.28)], y)


def section(y):
    t, w, c = top(y), wide(y), chine(y)
    zw = lerp(-.8, t, .46)
    return [(w * .985, t), (w * .995, t - .42 - .05 * (t - 1)), (w, zw), (lerp(c, w, .52), lerp(-.8, zw, .42)), (c, -.8), (.02, -.8)]


def lean(y, z):
    """The two ends rake outwards as they rise."""
    if y < -4:
        return y - 1.42 * ((-4 - y) / 3.7) ** 1.6 * (z + .8) / 3.5
    if y > 5:
        return y + .90 * ((y - 5) / 2.75) ** 1.6 * (z + .8) / 3.4
    return y


YS = [-7.7, -7.0, -6.1, -5.0, -3.7, -2.2, -.7, .8, 2.3, 3.7, 5.0, 6.1, 7.0, 7.75]
U = H.Hull(B, YS, section, lean, .10)
U.band(0, 1, OA, .012, 1, 1.05, (2.4, .5))
U.band(1, 2, OA, 0, 2, 1, (2.4, .8))
U.band(2, 3, DA, 0, 2, 1.06, (2.4, .8))
U.band(3, 4, DA, 0, 1, .92)
U.band(4, 5, DA, 0, 1, .8, smooth=False)
U.wale(1, RA, .05, .02)
U.wale(2, RA, .085, .02, 5)
U.wale(4, RA, .06, 0, 3)
for sg in (1, -1):                                                                  # the upright ribs
    for i in range(17):
        y = -6.9 + i * .87
        q = [(w, z) for w, z in section(y)[:5]]
        pts = [V(sg * (w + .03), lean(y, z), z) for w, z in ((q[0][0], q[0][1] - .03), q[2], q[3])]
        tube(B, RA if i % 2 == 0 else DA, pts, [.052, .06, .045], sides=4)


def flat(i, sy, cats, tone=1.0):
    """The flat bow or stern: planks across, two raking timbers and a beam at the top and the foot."""
    q = [U.pt(i, k, 1) for k in range(5)]
    for k, cat in enumerate(cats):
        a, b = q[k], q[k + 1]
        panel(B, cat, V(-b.x, b.y, b.z), V(b.x, b.y, b.z), V(a.x, a.y, a.z), V(-a.x, a.y, a.z), (2.4, .8), (0, sy, -.3), off=k * .4)
    for sg in (1, -1):
        post(B, RA, V(sg * q[4].x * .62, q[4].y + sy * .04, q[4].z), V(sg * q[0].x * .84, q[0].y + sy * .05, q[0].z), .15, .10, up=Vector((0, sy, 0)))
    for z, k, w in ((0, 0, .16), (0, 2, .14), (.05, 4, .16)):
        post(B, RA, V(-q[k].x - .05, q[k].y + sy * .04, q[k].z + z), V(q[k].x + .05, q[k].y + sy * .04, q[k].z + z), w, .16, up=Vector((0, sy, 0)))
    return q


flat(0, -1, (OA, OA, OA, DA))
flat(len(YS) - 1, 1, (OA, OA, DA, DA))
dz = lambda y: top(y) - .55 - max(0, -5.6 - y) * .12
DY0, DY1 = -7.55, 7.7
U.bulwark(RA, dz, DY0, DY1, 1.7)
U.deck(DE, dz, DY0, DY1, n=9)
U.cap(RA, .19, .08)
for y0, y1 in ((-6.9, -4.7), (-2.6, 1.6)):                                              # light rails on the sides
    ys = [lerp(y0, y1, i / 4) for i in range(5)]
    for sg in (1, -1):
        f = [V(sg * (U.rail(y)[0] - .05), lean(y, top(y)), top(y)) for y in ys]
        for p in f:
            box(B, RA, p + Z * .17, (.08, .08, .34), skip=(0, 1))
        A.bent(B, RA, [p + Z * .34 for p in f], .055, .10, (0, 0, 1))
yb = lean(-7.7, 2.7)
box(B, RA, (0, yb + .10, 2.86), (3.5, .20, .14))
for x in (-1.2, 1.2):                                                               # a windlass on the fore deck
    box(B, RA, (x * .62, -6.55, dz(-6.5) + .34), (.13, .26, .70), skip=(0,))
lathe(B, SP, (-1.05, -6.55, dz(-6.5) + .46), X, Z, [(0, .11, .11), (.30, .16, .16), (1.8, .16, .16), (2.1, .11, .11)], sides=7, caps=(True, True))
for x in (-.35, .05, .4):
    A.ring_bar(B, RO, (x, -6.55, dz(-6.5) + .46), X, .175, .035, seg=8, sides=4)

# ------------------------------------------------------------------ the cabin, the deck on its roof and the balcony
CZ, CX = 3.02, 1.62
C0, C1 = 5.35, 8.55
def screens(p0, p1, z0, z1, n, order, out, P=B):
    """A wall of painted shutters between posts."""
    p0, p1 = Vector(p0), Vector(p1)
    for i in range(n):
        a, b = p0.lerp(p1, i / n), p0.lerp(p1, (i + 1) / n)
        zz = lambda t: lerp(z0[0], z0[1], t)
        A.uvquad(P, GN if order[i % len(order)] == "g" else RE, [a + Z * zz(i / n), b + Z * zz((i + 1) / n), b + Z * z1, a + Z * z1], [(0, 0), (1, 0), (1, 1), (0, 1)], out, 1 + .08 * math.sin(i * 2.3))
    for i in range(n + 1):
        a = p0.lerp(p1, i / n)
        post(P, RA, a + Z * lerp(z0[0], z0[1], i / n), a + Z * z1, .08, .07, up=Vector(out), ends=False)
    for z in (lerp(z0[0], z1, .28), z1 - .05):
        post(P, RA, p0 + Z * z, p1 + Z * z, .07, .09, up=Vector(out), ends=False)
for sg in (1, -1):
    screens((sg * CX, C0, 0), (sg * CX, 7.75, 0), (dz(C0), dz(7.75)), CZ, 6, "ggrggr", (sg, 0, 0))
    screens((sg * CX, 7.75, 0), (sg * CX, C1, 0), (2.36, 2.36), CZ, 2, "gr", (sg, 0, 0))
screens((-CX, C0, 0), (CX, C0, 0), (dz(C0), dz(C0)), CZ, 7, "grgggrg", (0, -1, 0))
screens((-CX, C1, 0), (CX, C1, 0), (2.36, 2.36), CZ, 8, "ggrggrgg", (0, 1, 0))
box(B, DE, (0, (4.98 + 9.62) / 2, CZ + .05), (3.68, 9.62 - 4.98, .10))
panel(B, DE, V(-1.84, 4.98, CZ + .105), V(1.84, 4.98, CZ + .105), V(1.84, 9.62, CZ + .105), V(-1.84, 9.62, CZ + .105), (1.24, 1.6), Z)
for sg in (1, -1):
    post(B, RA, V(sg * 1.86, 4.95, CZ + .05), V(sg * 1.86, 9.65, CZ + .05), .07, .16, up=X * sg)
for y in (4.96, 9.64):
    post(B, RA, V(-1.9, y, CZ + .05), V(1.9, y, CZ + .05), .07, .16, up=Y)
def railing(pts, h, P=B, z=0):
    pts = [Vector(p) for p in pts]
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((b - a).length / .62))
        for i in range(0 if a == pts[0] else 1, n + 1):
            p = a.lerp(b, i / n)
            post(P, RA, p, p + Z * h, .06, .06, up=X if abs((b - a).y) > .1 else Y, ends=False)
        for k, w in ((1, .09), (.5, .045)):
            post(P, RA, a + Z * h * k, b + Z * h * k, w, .05, up=Z)
RZ = CZ + .10
railing([(-1.78, 7.35, RZ), (-1.78, 9.56, RZ), (1.78, 9.56, RZ), (1.78, 7.35, RZ)], .46)
BZ = 2.30                                                                          # the balcony, its posts and the brackets under it
box(B, DE, (0, 9.05, BZ), (3.56, 1.14, .10))
post(B, RA, V(-1.80, 9.62, BZ), V(1.80, 9.62, BZ), .10, .16, up=Y)
railing([(-1.72, 8.6, BZ + .05), (-1.72, 9.55, BZ + .05), (1.72, 9.55, BZ + .05), (1.72, 8.6, BZ + .05)], .34)
for x in (-1.72, -.58, .58, 1.72):
    post(B, RA, V(x, 9.55, BZ), V(x, 9.55, CZ), .10, .10, up=Y, ends=False)
    post(B, RA, V(x, 9.50, BZ - .03), V(x * .92, lean(7.75, 1.25) + .02, 1.22), .10, .10, up=X)

# ------------------------------------------------------------------ the funnel on its plinth, just behind the middle mast
FY, fz = 1.18, dz(1.2)
box(B, RA, (0, FY + .05, fz + .22), (1.25, 1.10, .44), skip=(0,))
fz += .44
lathe(B, FU, (0, FY, fz), Z, X, [(0, .52, .52), (.10, .52, .52), (.16, .42, .42), (2.12, .405, .405), (2.20, .46, .46), (2.40, .46, .46), (2.40, .37, .37), (1.9, .36, .36)], sides=14)
for z, r in ((.62, .425), (1.18, .42), (1.72, .415)):
    lathe(B, FU, (0, FY, fz + z), Z, X, [(0, r, r), (.02, r + .025, r + .025), (.08, r + .025, r + .025), (.10, r, r)], sides=14)
tube(B, IR, [V(.40, FY + .28, fz), V(.40, FY + .28, fz + 1.6), V(.40, FY + .28, fz + 1.72)], [.05, .05, .07], sides=5, caps=(False, True))
for x, y in ((1.3, 2.6), (-1.3, 2.6), (1.5, .1), (-1.5, .1)):
    rope((x * .3, FY + (y - FY) * .25, fz + 2.1), (x * 1.3, y, top(y) + .05), .012)

# ------------------------------------------------------------------ five masts and their sails (peak towards the stern, as drawn)
SW = [9, 11, 8, 10, 12]
MAST = [(-6.25, 8.75), (-3.12, 10.42), (.35, 11.45), (4.62, 10.42), (8.02, 8.40)]
#        aft top        fore top       fore foot      aft foot     (y, z above water)   ribs
CLOTH = [((-5.08, 8.32), (-7.20, 7.18), (-7.70, 2.90), (-4.94, 2.98), 7),
         ((-2.06, 9.92), (-4.16, 8.68), (-4.58, 2.96), (-1.62, 3.02), 9),
         ((1.64, 11.12), (-.88, 9.74), (-1.36, 3.48), (2.34, 3.56), 10),
         ((6.04, 9.88), (3.60, 8.38), (3.22, 3.62), (6.40, 3.76), 9),
         ((9.16, 8.10), (7.30, 6.96), (7.04, 4.00), (9.34, 4.08), 7)]
def cloth(P, i, far=False):
    (a1, f1, f0, a0, n), (my, mz) = CLOTH[i], MAST[i]
    s = 1 if i % 2 == 0 else -1
    an = math.radians(SW[i]) * s
    off = s * .20
    def at(u, v, bow=0.0):
        """u 0 at the front edge to 1 at the back, v 0 at the foot to 1 along the top."""
        y, z = lerp(lerp(f0[0], f1[0], v), lerp(a0[0], a1[0], v), u), lerp(lerp(f0[1], f1[1], v), lerp(a0[1], a1[1], v), u)
        d = y - my
        return V(off + math.sin(an) * d + s * bow, my + math.cos(an) * d, z)
    pn = n + 1 if not far else 3
    nu, nv = (4, 2) if not far else (2, 1)
    P.smooth = not far
    # the ribs fan out: close together at the foot of the front edge, evenly up the sail
    for p in range(pn):
        v0, v1 = p / pn, (p + 1) / pn
        for j in range(nv):
            for k in range(nu):
                def g(kk, jj):
                    t = jj / nv
                    full = math.sin(math.pi * t)
                    u = kk / nu
                    w = at(u, lerp(v0, v1, t), .055 * full * (0 if far else 1) + .12 * math.sin(math.pi * u))
                    if kk in (0, nu) and not far:                                   # the edge is cut hollow between ribs
                        w = w.lerp(at(.5, lerp(v0, v1, t)), .035 * full)
                    return w
                A.uvquad(P, SA, [g(k, j), g(k + 1, j), g(k + 1, j + 1), g(k, j + 1)], [(k / nu, j / nv * .5 + p % 2 * .5), ((k + 1) / nu, j / nv * .5 + p % 2 * .5), ((k + 1) / nu, (j + 1) / nv * .5 + p % 2 * .5), (k / nu, (j + 1) / nv * .5 + p % 2 * .5)], None,
                         1 + .10 * math.sin(p * 2.7 + i) + .04 * math.sin(k * 5 + p))
    P.smooth = False
    ext = lambda v: (at(-.035, v), at(.5, v, .10), at(1.035, v))
    for p in range(pn + 1):
        e = ext(p / pn)
        heavy = p in (0, pn)
        if far and not heavy:
            continue
        if heavy:
            tube(P, SP, e, [.06 if not far else .07] * 3, sides=5 if not far else 3, caps=(True, True))
        else:
            for sd in (1, -1):
                tube(P, SP, [q + X * .045 * sd for q in e], [.030] * 3, sides=3)
    if not far:
        for p in range(1, pn, 2):                                                  # the loops that hold it to the mast
            q = at((my - lerp(lerp(f0[0], f1[0], p / pn), lerp(a0[0], a1[0], p / pn), 0)) / (lerp(a0[0], a1[0], p / pn) - lerp(f0[0], f1[0], p / pn)), p / pn)
            A.ring_bar(P, RO, V(q.x / 2, my, q.z), Z, .20, .018, seg=7, sides=3)
        q = at(.5, 1)
        rope(q, V(0, my, mz - .25), .016, P=P)
        rope(at(.12, 1), V(0, my, mz - .3), .012, P=P)
        rope(at(.88, 1), V(0, my, mz - .3), .012, P=P)
    return at


SAILS = []
for i, (my, mz) in enumerate(MAST):
    foot = dz(my) if my < C0 else CZ + .1
    M = H.Mast((0, my, foot - .05), (0, my, mz))
    r = .15 if i != 2 else .18
    M.draw(B, SP, [(foot - .05, r), (lerp(foot, mz, .6), r * .82), (mz, r * .5)])
    M.collar(B, RA, foot, r)
    lathe(B, RA, (0, my, mz - .02), Z, X, [(0, .05, .05), (.05, .12, .12), (.12, .14, .14), (.20, .10, .10), (.24, 0, 0)], sides=8)
    for t in (.12, .58, .95):
        M.band(B, IR if t > .9 else RO, lerp(foot, mz, t), r * (1 - .4 * t), .02)
    for sg in (1, -1):                                                              # stays to the sides
        for d in (-.65, .75):
            y = min(7.6, max(-7.3, my + d + (.4 if i == 2 else 0)))
            y = y if i < 4 else my + d * .9
            e = V(sg * (wide(y) + .02), lean(y, top(y)), top(y) + .05) if i < 4 else V(sg * 1.84, y, CZ + .1)
            rope(e, V(sg * .05, my, mz - .35), .013)
    Q = Part("sail-%d" % (i + 1))
    at = cloth(Q, i)
    SAILS.append((Q, (0, my, CLOTH[i][2][1])))
    # sheets: thin ropes from the back edge of the ribs, gathered at a block and led to the deck
    k = at(1.03, .0)
    g = V(k.x * .8, min(k.y + .30, 9.45), k.z - .75)
    np_ = CLOTH[i][4] + 1
    for p in (0, 2, 4):
        rope(at(1.03, p / np_), g, .010)
    S.block(B, RA, g, .085)
    dn = V(.5 if i % 2 else -.5, min(k.y + .15, 9.3), (dz(k.y) if k.y < C0 else CZ + .1))
    if i == 3:
        dn = V(-.5, 6.3, CZ + .1)
    rope(g, dn, .013)

# ------------------------------------------------------------------ the great rudder, hung on ropes and two straps
R = Part("rudder")
ry = 8.92
o = [(ry - .10, -1.36), (ry + .85, -1.42), (ry + 1.12, -1.18), (ry + 1.20, .55), (ry + 1.02, 1.40), (ry + .72, 1.60), (ry - .02, 1.56)]
for sg in (1, -1):
    q = [V(sg * .075, y, z) for y, z in o]
    for i, j, k, l, t in ((0, 1, 4, 6, 1.0), (1, 2, 3, 4, .92), (6, 4, 5, 5, 1.0)):
        if k == l:
            A.uvquad(R, DA, [q[i], q[j], q[k]], [(0, 0), (.3, 0), (.2, .3)], X * sg, t)
        else:
            A.uvquad(R, DA, [q[i], q[j], q[k], q[l]], [(0, .02), (0, .46), (1, .46), (1, .02)] if t == 1.0 else [(0, .5), (0, .7), (1, .75), (1, .5)], X * sg, t)
for (a, b), (c, d) in zip(o, o[1:] + o[:1]):
    quad(R, DA, [V(.075, a, b), V(-.075, a, b), V(-.075, c, d), V(.075, c, d)], V(0, (a + c) / 2 - ry - .5, ((b + d) / 2 - .1) * .5))
tube(R, RA, [V(0, ry - .16, -1.30), V(0, ry - .16, CZ + .75)], [.10, .085], sides=7, caps=(True, True))
for z in (-.55, .75):
    box(R, IR, (0, ry + .30, z), (.20, 1.05, .085))
    for x in (-.11, .11):
        box(R, IR, (x, ry + .72, z), (.03, .06, .06))
for z in (-1.0, .1, 1.25):
    A.ring_bar(R, RO, V(0, ry - .16, z), Z, .12, .03, seg=7, sides=3)
for sg in (1, -1):
    rope((sg * .08, ry + .55, 1.45), (sg * .55, 9.5, BZ - .02), .024)
    rope((sg * .10, ry - .1, -.2), (sg * 1.1, lean(7.75, 0) - .1, .3), .022)
TI = Part("tiller")
tz = CZ + .72
A.bent(TI, SP, [V(0, ry + .06, tz - .04), V(0, ry - .5, tz + .03), V(0, 7.45, tz + .10)], .08, .09, (0, 0, 1))
lathe(TI, SP, V(0, 7.47, tz + .10), -Y, X, [(0, .04, .04), (.05, .065, .065), (.14, .05, .05)], sides=6, caps=(False, True))
A.ring_bar(TI, IR, V(0, ry - .16, tz - .01), Z, .11, .02, seg=7, sides=3)

# ------------------------------------------------------------------ the red paper lantern on its pole
L = Part("lantern", 1.0, True)
lp = V(0, 9.98, CZ + .56)
A.bent(B, SP, [V(0, 9.40, CZ + .30), V(0, 9.75, CZ + .56), V(0, 10.05, CZ + .60)], .05, .05, (1, 0, 0))
lz = lp.z - .98
prof = [(.10, .13), (.17, .27), (.30, .36), (.42, .385), (.54, .36), (.67, .27), (.74, .13)]
lathe(L, GL, V(0, lp.y, lz), Z, X, [(t, r, r) for t, r in prof], sides=10)
L.smooth = False
for t, r in prof[1:-1]:
    A.ring_bar(L, PA, V(0, lp.y, lz + t), Z, r + .002, .008, seg=10, sides=3)
for t0 in (.05, .72):
    lathe(L, IR, V(0, lp.y, lz + t0), Z, X, [(0, .10, .10), (0.01, .15, .15), (.06, .15, .15), (.07, .10, .10)], sides=10, caps=(True, True))
rope(V(0, lp.y, lz + .78), lp, .012, P=L)
lathe(L, PA, V(0, lp.y, lz - .24), Z, X, [(0, .055, .055), (.22, .03, .03), (.28, .03, .03)], sides=6, caps=(True, False))

# ------------------------------------------------------------------ the two long matted mounds
C = Part("cargo")
for y, Ln, h in ((-2.45, 3.85, 1.18), (3.55, 3.0, 1.22)):
    H.mound(C, (0, y, dz(y) - .06), Ln, 2.75, h, MA, RO, ties=6, n=9, m=8, power=2.8, runs=(-.55, 0, .55), end=.70, rough=.03)
for x, y, z in ((-1.4, -5.1, 0), (-.9, -5.35, 0)):
    H.cask(C, (x, y, dz(y)), .27, .72, SP, IR, 1.0, 8)
H.crate(C, (1.05, -5.1, dz(-5.1) + .30), (.85, .75, .60), DE, RA, .1)
H.coil(B, RO, .95, -6.1, dz(-6.1), .22)

# ------------------------------------------------------------------ the far copy
F = Part("red-lantern-far")
near = [0, 2, 4, 6, 8, 10, 13]
H.far_hull(F, U, [(0, 2, OA), (2, 5, DA)], near, [(0, 2, OA), (2, 4, DA)])
q = [U.pt(0, k, 1) for k in range(5)]
for k0, k1, c in ((0, 2, OA), (2, 4, DA)):
    a, b = q[k0], q[k1]
    A.uvquad(F, c, [V(-b.x, b.y, b.z), V(b.x, b.y, b.z), V(a.x, a.y, a.z), V(-a.x, a.y, a.z)], [(0, 0), (.9, 0), (.9, .8), (0, .8)], (0, -1, -.3))
UF = H.Hull(F, [YS[i] for i in near], section, lean, .10)
UF.deck(DE, dz, DY0, DY1, 1.24, 3.4)
UF.bulwark(RA, dz, DY0, DY1, 4)
UF.cap(RA, .19, .08)
UF.wale(2, RA, .085, .02, 3)
box(F, GN, (0, (C0 + C1) / 2, (1.5 + CZ) / 2), (CX * 2, C1 - C0, CZ - 1.5), skip=(0, 1))
box(F, DE, (0, 7.3, CZ + .05), (3.7, 4.7, .14))
box(F, RA, (0, 9.05, BZ), (3.56, 1.14, .12))
for y in (9.56,):
    box(F, RA, (0, y, CZ + .52), (3.56, .06, .10))
for sg in (1, -1):
    box(F, RA, (sg * 1.78, 8.45, CZ + .52), (.06, 2.2, .10))
    box(F, RA, (sg * 1.72, 9.55, 2.66), (.10, .10, .72), skip=(0, 1))
lathe(F, FU, (0, FY, fz), Z, X, [(0, .5, .5), (.2, .42, .42), (2.2, .42, .42), (2.4, .46, .46)], sides=8, caps=(False, True))
for i, (my, mz) in enumerate(MAST):
    tube(F, SP, [V(0, my, dz(my) if my < C0 else CZ), V(0, my, mz + .15)], [.17, .09], sides=4)
    cloth(F, i, True)
    if i < 4:
        for sg in (1, -1):
            tube(F, RO, [V(sg * wide(my), my + .75, top(my + .75)), V(0, my, mz - .35)], [.018] * 2, sides=3)
box(F, DA, (0, ry + .52, .10), (.15, 1.2, 2.9))
lathe(F, GL, V(0, lp.y, lz), Z, X, [(.08, .12, .12), (.25, .36, .36), (.6, .36, .36), (.76, .12, .12)], sides=6, caps=(True, True))
for y, Ln, h in ((-2.45, 3.85, 1.18), (3.55, 3.0, 1.22)):
    lathe(F, MA, V(0, y, dz(y)), Z, X, [(0, 1.35, Ln / 2), (h * .65, 1.22, Ln * .47), (h, .7, Ln * .36)], sides=8, caps=(False, True))

pieces = {"red-lantern": (B, (0, 0, 0)), "rudder": (R, (0, ry - .16, 0)), "tiller": (TI, (0, ry - .16, tz)), "lantern": (L, tuple(lp)), "cargo": (C, (0, 0, dz(0)))}
pieces.update({"sail-%d" % (i + 1): s for i, s in enumerate(SAILS)})
empties = {"helm": (0, 7.15, CZ + .1), "gangway": (wide(-.4), -.4, top(-.4)), "bow": (0, yb, 2.7), "stern": (0, 9.62, BZ), "funnel": (0, FY, fz + 2.45), "lantern-light": (0, lp.y, lz + .42)}
sys.exit(0 if S.end(CFG, pieces, empties, F) else 1)
