"""Ember Coast Trader (VEH-06), from docs/art/sheets/ember-coast-trader.md: a fat little coaster pointed at both ends, one great patched ochre sail, and a goat.

    python tools/blender/ships/build_ember_coast_trader.py        # writes staged/ember-coast-trader.glb and checks it

Pieces: `yard` (the slanting spar with its sail) turns about Z on the mast; `rudder` and `tiller` turn about Z on the stern post; hide `cargo` for an empty ship;
`washing` and `goat` can be hidden. `ember-coast-trader-far` is the far copy.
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
    "id": "ember-coast-trader", "seed": 63,
    "materials": {
        "oak": (A.tex_grain(1.7, 31, .20), "#8b867b", 1.0, 256),
        "ochre": (A.tex_grain(1.5, 6, .16), "#b98632", 1.0, 128),
        "tar": (A.tex_grain(1.7, 33, .20), "#6d6960", 1.0, 128),
        "deck": (A.tex_boards(6, .025, 14, True), "#8d765a", 1.0, 128),
        "spar": (S.tex_spar(1.3, 9, .10), "#7f6142", 1.0, 128),
        "rail": (A.tex_grain(1.4, 12, .12), "#60492f", 1.0, 64),
        "sail": (H.tex_cloth(.3, .8), "#d6a548", 1.0, 128),
        "patch": ("canvas", "#bd8a35", .7, 64),
        "linen": ("canvas", "#d9cdb4", .8, 64),
        "iron": ("iron", "#4c4134", .5, 64),
        "rope": (A.C.tex_rope, "#5d4c3a", .35, 64),
        "plait": (H.tex_plait, "#8a7350", .35, 64),
        "crate": (A.tex_boards(3, .03, 5, True), "#8a693f", .55, 64),
        "clay": ("canvas", "#a5653c", .8, 64),
        "fleece": ("canvas", "#d6c19c", .6, 64),
    },
    "stain": {"oak": (.28, 1.5), "ochre": (.24, 1.6), "tar": (.2, 1.5), "deck": (.24, 1.3), "sail": (.14, 1.6), "spar": (.14, 1.2)},
    "floor": .5, "tris": 12000, "mb": 1.25,
    "sizes": [("bow to stern", "b['ember-coast-trader'][1].y - (-6.1)", 12.55, .3), ("keel under water", "lo.z", -.8, .03), ("sail tip above water", "hi.z", 8.45, .15),
              ("width with fenders", "b['ember-coast-trader'][1].x - b['ember-coast-trader'][0].x", 4.5, .25)],
}
A.begin(CFG)
OA, OC, TA, DE, SP, RA, SA, PA, LI, IR, RO, PL, CR, CL, FL = (CAT[n] for n in ("oak", "ochre", "tar", "deck", "spar", "rail", "sail", "patch", "linen", "iron", "rope", "plait", "crate", "clay", "fleece"))
B = Part("ember-coast-trader")
rope = lambda a, b, r=.014, sag=0.0, n=1, P=B: A.rope(P, V(*a), V(*b), r, sag, n)

# ------------------------------------------------------------------ the hull: a round belly, sharp at both ends
top = lambda y: curve([(-6, 1.86), (-5, 1.52), (-3.6, 1.20), (-1.6, .96), (.2, .90), (2.2, .95), (4, 1.12), (5, 1.30), (5.8, 1.52)], y)
wide = lambda y: curve([(-6, .06), (-5.6, .46), (-5, .95), (-4, 1.46), (-2.6, 1.80), (-.4, 1.93), (1.8, 1.86), (3.4, 1.62), (4.6, 1.16), (5.3, .68), (5.8, .07)], y)
low = lambda y: curve([(-6, 1.45), (-5.75, .72), (-5.4, .06), (-4.9, -.40), (-4.2, -.58), (4.2, -.60), (4.9, -.46), (5.35, -.04), (5.62, .55), (5.8, 1.1)], y)
full = lambda y: curve([(-6, 1.1), (-4.4, 1.7), (-2.2, 2.6), (0, 2.9), (2.4, 2.5), (4.4, 1.6), (5.8, 1.1)], y)
FR = (0, .14, .29, .45, .70, .88, 1.0)
section = lambda y: H.lines(y, wide(y), top(y), low(y), full(y), FR, .58, .03)
YS = [-6, -5.8, -5.45, -5.0, -4.3, -3.4, -2.2, -.8, .6, 2.0, 3.2, 4.1, 4.8, 5.3, 5.62, 5.8]
U = H.Hull(B, YS, section, thick=.08)
for k, t in ((0, 1.04), (1, .92), (2, 1.06)):
    U.band(k, k + 1, OC, .02 - .006 * k, 1, t, (2.4, .5))
U.band(3, 4, OA, 0, 2)
U.band(4, 5, OA, 0, 1, .9)
U.band(5, 6, TA, 0, 1)
for k in (1, 2, 3):
    U.wale(k, RA, .022 if k < 3 else .032, .012, 3)
dz = lambda y: top(y) - (.40 if abs(y) < 4.5 else .40 - (abs(y) - 4.5) * .12)
U.bulwark(RA, dz, -5.5, 5.4, 1.4)
U.deck(DE, dz, -5.5, 5.4)
U.cap(RA, .17, .075)
U.heads(RA, [-4.7 + i * 1.36 for i in range(8)], (.09, .10, .17), .03)
A.bent(B, OA, [V(0, -4.75, -.55), V(0, -4.2, -.68), V(0, 4.3, -.68), V(0, 5.0, -.60)], .24, .20, (1, 0, 0))
A.bent(B, RA, [V(0, y - .05, z) for y, z in ((-4.55, -.60), (-5.05, -.36), (-5.5, .06), (-5.82, .72), (-6.04, 1.45), (-6.13, 1.98))], .17, .24, (1, 0, 0))
PO = [V(0, 4.75, -.62), V(0, 5.38, -.30), V(0, 5.68, .45), V(0, 5.90, 1.10), V(0, 6.12, 1.80), V(0, 6.24, 2.28)]                       # the tall stern post and its plain knob
A.bent(B, RA, PO, .17, .22, (1, 0, 0))
lathe(B, RA, PO[-1] - Z * .03, V(0, .24, 1).normalized(), X, [(0, .10, .10), (.06, .13, .13), (.17, .13, .13), (.25, .07, .07)], sides=7, caps=(False, True))
# the stub of a bowsprit, with its rope back to the stem
b0, b1 = V(0, -4.9, 1.50), V(0, -7.05, 2.28)
tube(B, SP, [b0, b0.lerp(b1, .6), b1], [.095, .09, .06], sides=7, caps=(True, True))
box(B, RA, (0, -5.0, dz(-5) + .24), (.46, .18, .48), skip=(0,))
for t in (.50, .94):
    A.ring_bar(B, IR, b0.lerp(b1, t), b1 - b0, .10 - .025 * t, .016, seg=6, sides=3)
rope(b0.lerp(b1, .95), V(0, -5.92, .92), .020, .16, 5)

# ------------------------------------------------------------------ the mast, its ropes, the slanting spar and its sail
M = H.Mast((0, 1.45, .2), (0, 1.52, 5.70))
d0 = dz(1.45)
M.draw(B, SP, [(d0 - .1, .135), (4.4, .105), (5.70, .075)])
M.collar(B, RA, d0, .135)
lathe(B, RA, M.on(5.68), Z, X, [(0, .07, .07), (.06, .10, .10), (.13, .08, .08), (.18, 0, 0)], sides=7)
for z in (1.6, 3.0, 5.2):
    M.band(B, IR, z, .115, .018)
H.shrouds(B, RO, RA, IR, U, M, 5.12, (1.65, 2.02, 2.40), 11, .014, .05, .06)
y0, y1 = V(1.02 - .30, -2.10, 8.40), V(-1.12 - .22, 4.90, 2.36)                      # high end over the bow, low end aft
yd = lambda t: y0.lerp(y1, t)
O = yd(.515)
YA = Part("yard")
H.spar(YA, SP, y0, y1, .085, None)
tube(YA, SP, [yd(.36), yd(.66)], [.10, .10], sides=7, caps=(True, True))              # two poles lashed into one
for i in range(15):
    A.ring_bar(YA, RO, yd(.05 + i * .064), y1 - y0, .088 if not 4 < i < 10 else .108, .013, seg=5, sides=3)
A.ring_bar(YA, RO, (O + M.on(O.z)) / 2, Z, .22, .035, seg=8, sides=4)
fore = V(.50, -2.25, 2.02)                                                          # the free corner
at = S.sail(YA, SA, yd(.965) - Z * .08, fore, yd(.045) - Z * .08, None, V(-.72, -.30, 0), nu=8, nv=11, hollow=.55, foot=-.42, cloth=.62, rope=RO, r=.018, tone=(.93, 1.07))
def flat(u, v):
    """The sail as its mesh really is, between its grid lines (8 by 11): a patch laid on this never dips under a facet."""
    a, b = min(7, int(u * 8)), min(10, int(v * 11))
    s, t = u * 8 - a, v * 11 - b
    return at(a / 8, b / 11).lerp(at((a + 1) / 8, b / 11), s).lerp(at(a / 8, (b + 1) / 11).lerp(at((a + 1) / 8, (b + 1) / 11), s), t)
def lines(a, b, n):
    return [a] + [k / n for k in range(1, n) if a + .02 < k / n < b - .02] + [b]
def patch(u0, u1, v0, v1, tone):
    """A patch that follows the sail: sewn on both faces, a little proud of it, and cut on the sail's own grid lines."""
    us, vs = lines(u0, u1, 8), lines(v0, v1, 11)
    q = lambda u, v: ((u - u0) / (u1 - u0), (v - v0) / (v1 - v0))
    for sd in (1, -1):
        g = lambda u, v: flat(u, v) + V(.94, -.34, 0) * .045 * sd
        YA.smooth = True
        for ua, ub in zip(us, us[1:]):
            for va, vb in zip(vs, vs[1:]):
                c = [(ua, va), (ub, va), (ub, vb), (ua, vb)]
                A.uvquad(YA, PA, [g(*k) for k in c], [q(*k) for k in c], V(sd, -.3 * sd, 0), tone)
    YA.smooth = False
    e = [(u, v0) for u in us] + [(u1, v) for v in vs[1:]] + [(u, v1) for u in us[-2::-1]] + [(u0, v) for v in vs[-2::-1]]
    tube(YA, RO, [flat(*k) for k in e], [.020] * len(e), sides=3)
patch(.62, .985, .02, .20, .96)
patch(.55, .97, .46, .60, 1.10)
patch(.60, .96, .62, .73, .90)
patch(.10, .34, .10, .24, 1.12)
# sheets and halyards
rope(fore, V(1.30, -3.3, top(-3.3) + .04), .018)
rope(fore, V(-1.35, -3.0, top(-3.0) + .04), .014)
rope(yd(.98), V(-.62, 5.1, top(5.1) + .05), .018)
for t, x, y in ((.02, .9, -3.9), (.05, 1.15, -3.5)):                                 # the two front ropes, a block in each
    p, q = yd(t), V(x, y, top(y) + .04)
    rope(p, q, .013)
    S.block(B, RA, p.lerp(q, .42 + t * 3), .085)
rope(M.on(5.5), O.lerp(yd(.30), .8), .013, P=B)
rope(M.on(5.45), V(.10, 2.9, dz(2.9)), .013)
S.block(B, RA, M.on(5.45).lerp(V(.10, 2.9, dz(2.9)), .75), .10)

# ------------------------------------------------------------------ rudder and tiller on the post
R = Part("rudder")
o = [(5.22, -.72), (5.92, -.74), (6.20, -.10), (6.22, .70), (6.02, .98), (5.94, .92), (5.80, .45), (5.50, -.30)]
for sg in (1, -1):
    q = [V(sg * .055, y, z) for y, z in o]
    for i, j, k, l in ((0, 1, 2, 7), (7, 2, 3, 6), (6, 3, 4, 5)):
        A.uvquad(R, RA, [q[i], q[j], q[k], q[l]], [(0, 0), (0, .5), (.5, .5), (.5, 0)], X * sg, 1.15)
for (a, b), (c, d) in zip(o, o[1:] + o[:1]):
    quad(R, RA, [V(.055, a, b), V(-.055, a, b), V(-.055, c, d), V(.055, c, d)], V(0, (b - d) * -1, (a - c)) if False else V(0, (a + c) / 2 - 5.85, (b + d) / 2 - .1))
for z, y in ((-.32, 5.42), (.52, 5.76)):
    box(R, IR, (0, y + .16, z), (.27, .62, .07))
TI = Part("tiller")
tv = V(0, 6.05, 1.62)
A.bent(TI, SP, [V(0, 6.30, 1.63), tv, V(0, 5.2, 1.72), V(0, 4.45, 1.70)], .08, .09, (0, 0, 1))
lathe(TI, SP, V(0, 4.47, 1.70), -Y, X, [(0, .04, .04), (.05, .065, .065), (.14, .05, .05)], sides=6, caps=(False, True))
A.ring_bar(TI, IR, V(0, 6.08, 1.63), Y, .075, .016, seg=6, sides=3)

# ------------------------------------------------------------------ eight fenders a side, coils
for sg in (1, -1):
    for i, y in enumerate((-4.85, -3.75, -2.05, -.55, .85, 2.2, 3.55, 4.72)):
        H.fender(B, PL, RO, U, y, sg, .84, .185, .10 + .06 * math.sin(i * 2.7 + sg))
H.coil(B, RO, .55, 4.1, dz(4.1), .19)

# ------------------------------------------------------------------ what she carries
C = Part("cargo")
def jar(P, x, y, z, h, r, tone=1.0):
    t0, P.tone = P.tone, tone
    P.smooth = True
    lathe(P, CL, (x, y, z), Z, X, [(0, r * .45, r * .45), (h * .34, r * .96, r * .96), (h * .60, r, r), (h * .80, r * .55, r * .55), (h * .88, r * .42, r * .42), (h, r * .60, r * .60)], sides=8)
    P.smooth = False
    lathe(P, LI, (x, y, z + h * .97), Z, X, [(0, r * .62, r * .62), (.05, r * .45, r * .45), (.07, 0, 0)], sides=6)
    A.ring_bar(P, RO, (x, y, z + h * .88), Z, r * .45, .016, seg=6, sides=3)
    P.tone = t0
f = lambda y: dz(y)
H.crate(C, (.30, -3.40, f(-3.4) + .42), (.98, .92, .84), CR, RA, .08)
H.crate(C, (-.72, -3.30, f(-3.3) + .30), (.80, .74, .60), CR, RA, -.12, .94)
H.bale(C, (0, -4.22, f(-4.2) + .24), (1.1, .56, .48), LI, RO, .05, .82)
for x, y, h, r, t in ((.82, -2.36, .84, .30, 1.0), (.18, -2.42, .84, .30, .92), (-.48, -2.36, .84, .30, 1.06), (-1.08, -2.20, .66, .24, .96), (.55, -1.72, .72, .27, 1.04)):
    H.cask(C, (x, y, f(y)), r, h, CR, IR, t, 8)
for x, y, h, r, t in ((-.06, -1.70, .80, .27, 1.0), (-.66, -1.62, .70, .24, 1.12), (1.12, -1.62, .58, .21, .92), (-1.20, -1.55, .56, .20, 1.05), (.32, -1.14, .60, .21, 1.15)):
    jar(C, x, y, f(y), h, r, t)
H.crate(C, (-.60, 2.62, f(2.6) + .30), (.74, .70, .60), CR, RA, .1)
H.crate(C, (.62, 3.30, f(3.3) + .36), (.86, .78, .72), CR, RA, -.1, 1.05)
H.cask(C, (-.14, 3.38, f(3.4)), .27, .74, CR, IR, .95, 8)
jar(C, -.74, 3.30, f(3.3), .74, .25, 1.05)
jar(C, .55, 2.55, f(2.5), .58, .20, .95)
H.bale(C, (.02, 3.98, f(4) + .22), (.9, .5, .44), LI, RO, -.05, .8)

# ------------------------------------------------------------------ the washing: a line from the bow post to the front rope
WA = Part("washing")
post(B, RA, V(.20, -5.02, dz(-5)), V(.20, -5.02, 2.62), .07, .07, up=Y)
w0, w1 = V(.20, -5.02, 2.60), yd(.05).lerp(V(1.15, -3.5, top(-3.5)), .62)
lp = lambda t: w0.lerp(w1, t) - Z * .20 * math.sin(math.pi * t)
tube(WA, RO, [lp(i / 6) for i in range(7)], [.012] * 7, sides=3)
ld = (w1 - w0)
ld = V(ld.x, ld.y, 0).normalized()
nrm = ld.cross(Z).normalized()
for t, s, tone in ((.24, .92, 1.0), (.50, 1.10, 1.06), (.76, .95, .95)):                # a shirt pegged by its hem: arms hang
    c = lp(t)
    rise = (w1 - w0).z / V(ld.x, ld.y, 0).length / (V((w1 - w0).x, (w1 - w0).y, 0).length)
    g = lambda a, b, k: c + ld * a * s + Z * (a * s * rise + b * s) + nrm * .05 * math.sin(a * 9 + b * 5 + k)
    WA.smooth = True
    outline = [(-.22, 0), (-.08, .0), (.08, 0), (.22, 0)]
    rows = [[(x * k, z) for x, _ in outline] for z, k in ((0, 1), (-.26, .92), (-.50, .95), (-.58, .55))]
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(3):
            A.uvquad(WA, LI, [g(*r0[i], t), g(*r0[i + 1], t), g(*r1[i + 1], t), g(*r1[i], t)], [(0, 0), (.4, 0), (.4, .4), (0, .4)], None, tone * (1 - .05 * i))
    for sd in (1, -1):
        A.uvquad(WA, LI, [g(sd * .20, -.36, t), g(sd * .21, -.52, t), g(sd * .36, -.70, t), g(sd * .43, -.62, t)], [(0, 0), (.3, 0), (.3, .5), (0, .5)], None, tone * .93)
        box(WA, RA, g(sd * .17, .02, t), (.03, .03, .09))
    WA.smooth = False

# ------------------------------------------------------------------ the goat
G = Part("goat", 1.0, True)
gz = f(.35)
go = V(-.62, .30, gz)
def limb(cat, pts, rs, sides=6, caps=(True, True)):
    tube(G, cat, [go + V(*p) for p in pts], rs, sides=sides, caps=caps)
limb(FL, [(0, .42, .60), (0, .36, .61), (0, .12, .60), (0, -.16, .61), (0, -.34, .65), (0, -.40, .67)], [.07, .15, .185, .175, .14, .06], 8)
limb(FL, [(0, -.28, .68), (.02, -.42, .84), (.05, -.50, .97)], [.115, .085, .070])
limb(FL, [(.04, -.44, 1.02), (.08, -.56, 1.00), (.12, -.70, .92), (.13, -.74, .90)], [.055, .078, .046, .034])
G.smooth = False
limb(LI, [(.11, -.68, .89), (.10, -.67, .74)], [.030, .006], 4)
for s in (1, -1):
    limb(IR, [(.05 + s * .035, -.47, 1.06), (.05 + s * .06, -.40, 1.19), (.05 + s * .10, -.28, 1.22)], [.024, .018, .006], 4)
    limb(FL, [(.05 + s * .05, -.47, 1.02), (.05 + s * .17, -.44, .98)], [.030, .008], 4)
    for y in (-.22, .30):
        limb(FL, [(s * .09, y, .56), (s * .095, y + (.02 if y > 0 else 0), .30), (s * .095, y, .07)], [.060, .034, .026], 5, (False, False))
        limb(IR, [(s * .095, y, .07), (s * .095, y - .015, 0)], [.030, .034], 5, (False, True))
limb(FL, [(0, .42, .66), (0, .50, .74)], [.032, .010], 4)

# ------------------------------------------------------------------ the far copy
F = Part("ember-coast-trader-far")
near = [0, 2, 4, 6, 8, 10, 12, 13, 15]
H.far_hull(F, U, [(0, 3, OC), (3, 6, OA)], near)
UF = H.Hull(F, [YS[i] for i in near], section, thick=.08)
UF.deck(DE, dz, -5.5, 5.4, 1.24, 2.8)
UF.bulwark(RA, dz, -5.5, 5.4, 3)
UF.cap(RA, .17, .075)
post(F, RA, PO[2], PO[-1] + Z * .2, .18, .18, up=Y)
post(F, RA, V(0, -5.6, .3), V(0, -6.14, 1.98), .16, .2, up=Y)
tube(F, SP, [b0, b1], [.09, .06], sides=4)
tube(F, SP, [M.a, M.b + Z * .1], [.13, .08], sides=5)
tube(F, SP, [y0, y1], [.09, .07], sides=4)
S.sail(F, SA, yd(.965) - Z * .08, fore, yd(.045) - Z * .08, None, V(-.72, -.30, 0), nu=5, nv=5, hollow=.55, foot=-.42, rope=None)
for sg in (1, -1):
    for y in (1.65, 2.4):
        tube(F, RO, [V(sg * (wide(y) + .05), y, top(y)), M.on(5.12)], [.02] * 2, sides=3)
    for y in (-4.85, -3.75, -2.05, -.55, .85, 2.2, 3.55, 4.72):
        lathe(F, PL, V(sg * (wide(y) + .10), y, top(y) - .95), Z, X, [(0, .05, .05), (.35, .19, .19), (.84, .05, .05)], sides=4)
for x, y, s in ((.3, -3.4, (1.0, .9, .84)), (-.7, -3.3, (.8, .74, .6)), (0, -2.1, (2.1, 1.0, .72)), (0, 3.0, (1.8, 1.3, .62))):
    box(F, CR, (x, y, f(y) + s[2] / 2), s, skip=(0,))
box(F, RA, (0, 5.85, .1), (.1, .6, 1.5))

pieces = {"ember-coast-trader": (B, (0, 0, 0)), "yard": (YA, tuple(M.on(O.z))), "rudder": (R, (0, 5.62, .1)), "tiller": (TI, tuple(tv)), "washing": (WA, tuple(w0)), "goat": (G, tuple(go)),
          "cargo": (C, (0, 0, dz(0)))}
empties = {"helm": (0, 4.3, dz(4.3)), "gangway": (wide(.2), .2, top(.2)), "bow": (0, -6.1, top(-6)), "stern": (0, 6.3, top(5.8))}
sys.exit(0 if S.end(CFG, pieces, empties, F) else 1)
