"""Saltreach Pride (VEH-05), from docs/art/sheets/saltreach-pride.md: the great trader, three masts with their sails rolled up, grey oak with rust-red strakes.

    python tools/blender/ships/build_saltreach_pride.py        # writes staged/saltreach-pride.glb and checks it

Pieces: `yard-fore`, `yard-main`, `yard-mizzen` turn about Z on their masts; show `sails-rolled` in harbour and `sails-set` under way, never both; `tackle` hangs from the
middle spar and carries `hoist-crate`; `rudder` turns about Z, `wheel` about its axle (Y); hide `cargo` for an empty ship. `saltreach-pride-far` is the far copy.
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
    "id": "saltreach-pride", "seed": 51,
    "materials": {
        "oak": (A.tex_grain(1.7, 31, .18), "#8c7f6d", 1.0, 256),
        "red": (A.tex_grain(1.4, 6, .14), "#8b4433", 1.0, 128),
        "tar": (A.tex_grain(1.7, 33, .20), "#574c40", 1.0, 128),
        "deck": (A.tex_boards(6, .025, 14, True), "#8d765a", 1.0, 128),
        "spar": (S.tex_spar(1.3, 9, .10), "#8a6a45", 1.0, 128),
        "rail": (A.tex_grain(1.4, 12, .12), "#6b553d", 1.0, 64),
        "sail": (H.tex_cloth(.3, .7), "#d8c096", 1.0, 128),
        "canvas": ("canvas", "#a3835a", .7, 64),
        "sack": ("canvas", "#bd9c6c", .8, 64),
        "iron": ("iron", "#4c4134", .5, 64),
        "rope": (A.C.tex_rope, "#5d4c3a", .35, 64),
        "plait": (H.tex_plait, "#b0905f", .35, 64),
        "crate": (A.tex_boards(3, .03, 5, True), "#8a693f", .55, 64),
        "glow": (H.tex_leaded, "#d9c48c", .62, 128),
    },
    "glow": "glow",
    "stain": {"oak": (.24, 1.5), "red": (.18, 1.7), "tar": (.2, 1.5), "deck": (.24, 1.3), "sail": (.10, 1.6), "spar": (.14, 1.2)},
    "floor": .5, "tris": 13000, "mb": 1.45, "instead": ("sails-set",),
    "sizes": [("stem to stern", "b['saltreach-pride'][1].y - (-9.1)", 18.45, .3), ("keel under water", "lo.z", -1.4, .02), ("masttop above water", "hi.z", 12.6, .15),
              ("bowsprit past the bow", "-9.1 - b['saltreach-pride'][0].y", 2.3, .25), ("width, with the ropes to the spars", "b['saltreach-pride'][1].x - b['saltreach-pride'][0].x", 6.6, .2)],
}
A.begin(CFG)
OA, RE, TA, DE, SP, RA, SA, CA, SK, IR, RO, PL, CR, GL = (CAT[n] for n in ("oak", "red", "tar", "deck", "spar", "rail", "sail", "canvas", "sack", "iron", "rope", "plait", "crate", "glow"))
B = Part("saltreach-pride")
rope = lambda a, b, r=.016, sag=0.0, n=1, P=B: A.rope(P, V(*a), V(*b), r, sag, n)

# ------------------------------------------------------------------ the hull
top = lambda y: curve([(-9, 3.45), (-7.5, 2.95), (-5, 2.30), (-2, 1.95), (0, 1.90), (3, 1.96), (6, 2.22), (9, 2.62)], y)
wide = lambda y: curve([(-9, .07), (-8.5, .74), (-7.5, 1.48), (-6, 2.05), (-4, 2.42), (-1, 2.55), (3, 2.53), (6, 2.36), (9, 2.02)], y)
low = lambda y: curve([(-9, 3.0), (-8.85, 2.2), (-8.5, 1.1), (-8.1, .2), (-7.6, -.6), (-7.0, -1.05), (-6.2, -1.2), (4.6, -1.2), (6.4, -.95), (7.6, -.42), (8.4, .08), (9, .42)], y)
full = lambda y: curve([(-9, 1.1), (-6.5, 1.5), (-3.5, 2.9), (0, 3.4), (3.5, 3.2), (6.5, 2.0), (9, 2.3)], y)
FR = (0, .24, .44, .55, .74, .90, 1.0)
section = lambda y: H.lines(y, wide(y), top(y), low(y), full(y), FR, .60, .07)
YS = [-9, -8.75, -8.35, -7.8, -7.1, -6.2, -5.0, -3.4, -1.6, .4, 2.4, 4.2, 5.6, 6.8, 7.9, 9.0]
lean = lambda y, z: y + max(0, y - 8) * max(0, z - .3) * .13
U = H.Hull(B, YS, section, lean)
U.band(0, 1, RE, .018, 2)
U.band(1, 2, OA, 0, 3, 1.02)
U.band(2, 3, RE, .012, 1)
U.band(3, 4, OA, 0, 2, .88)
U.band(4, 5, TA, 0, 1)
U.band(5, 6, TA, 0, 1, .92)
for k in (1, 2):
    U.wale(k, RA, .034 if k == 1 else .024, .014)
BRK = 5.05                                                                       # where the raised stern deck begins
dz = lambda y: top(y) - .66
d2 = lambda y: top(y) - .16
U.bulwark(OA, dz, -8.6, BRK)
U.bulwark(OA, d2, BRK, 9.0, 1.4)
U.deck(DE, dz, -8.6, BRK)
U.deck(DE, d2, BRK, 8.95)
panel(B, OA, V(-U.inner(BRK, dz(BRK)), BRK, dz(BRK)), V(U.inner(BRK, dz(BRK)), BRK, dz(BRK)), V(U.inner(BRK, d2(BRK)), BRK, d2(BRK)), V(-U.inner(BRK, d2(BRK)), BRK, d2(BRK)), (2.4, .5), (0, -1, 0))
post(B, RA, V(-2.3, BRK, d2(BRK) + .01), V(2.3, BRK, d2(BRK) + .01), .10, .10)
for k in range(2):                                                               # steps up to it
    box(B, RA, (1.35, BRK - .16 - .24 * (1 - k), dz(BRK) + .12 + .17 * k), (.8, .26, .05))
U.cap(RA, .20, .07)
U.heads(RA, [-7.3 + i * 1.28 for i in range(9)], (.11, .12, .20), .04)
# the stern: planks, four leaded windows in one timber frame, a carved frame under
tr = U.stern([RE, OA, RE, OA, TA, TA])
yb = lambda z, d=.0: lean(9.0, z) + d
sl = V(0, .13, 1).normalized()
back = sl.cross(X).normalized() * -1 if sl.cross(X).y < 0 else sl.cross(X).normalized()
Z0, Z1 = 1.55, 2.28
for sg_ in (0,):
    for i in range(4):
        x = -1.08 + i * .72
        A.uvquad(B, GL, [V(x - .30, yb(Z0, .035), Z0), V(x + .30, yb(Z0, .035), Z0), V(x + .30, yb(Z1, .035), Z1), V(x - .30, yb(Z1, .035), Z1)], [(0, 0), (1, 0), (1, 1), (0, 1)], Y)
    for i in range(5):
        x = -1.44 + i * .72
        post(B, RA, V(x, yb(Z0 - .05, .04), Z0 - .05), V(x, yb(Z1 + .05, .04), Z1 + .05), .12, .10, up=Y)
    for z, w, d in ((Z0 - .10, .16, .16), (Z1 + .08, .16, .16)):
        post(B, RA, V(-1.62, yb(z, .045), z), V(1.62, yb(z, .045), z), d, w, up=Y)
for sg in (1, -1):                                                               # the curved timbers that frame the lower stern, and the corner posts
    A.bent(B, RA, [V(sg * 1.62, yb(1.45, .03), 1.45), V(sg * 1.60, yb(1.0, .03), 1.0), V(sg * 1.30, yb(.74, .03), .74), V(sg * .16, yb(.66, .03), .66)], .07, .13, (0, 1, 0))
    A.bent(B, RA, [V(sg * (p.x - .01), p.y - .01, p.z) for p in (tr[0] + Z * .02, tr[1], tr[2], tr[3], tr[4])], .13, .13, (0, 1, 0))
A.bent(B, RA, [V(sx * tr[0].x, tr[0].y - .02 + (0 if abs(sx) > .5 else .04), tr[0].z + .03) for sx in (-1, -.5, 0, .5, 1)], .07, .20, (0, 0, 1))
# keel, stem and stern post
A.bent(B, OA, [V(0, -6.9, -1.10), V(0, -6.2, -1.27), V(0, 7.6, -1.27)], .26, .20, (1, 0, 0))
A.bent(B, OA, [V(0, y - .06, z) for y, z in ((-6.7, -1.18), (-7.25, -.95), (-7.75, -.45), (-8.2, .25), (-8.55, 1.10), (-8.86, 2.2), (-9.03, 3.0), (-9.08, 3.62))], .20, .30, (1, 0, 0))
post(B, OA, V(0, 7.62, -1.36), V(0, 8.30, .28), .20, .24, up=Y)
for sg in (1, -1):
    lo = [(4.6, -1.17), (6.4, -.90), (7.0, -.66), (7.62, -.36)]
    for (a, za), (b, zb) in zip(lo, lo[1:]):
        quad(B, TA, [V(sg * .07, a, -1.25), V(sg * .07, b, -1.25), V(sg * .07, b, zb + .1), V(sg * .07, a, za + .1)], (sg, 0, 0))
# the raised stern: a turned railing round it
ys = [BRK + .1, 6.0, 6.95, 7.9, 8.85]
U.fence(RA, ys, .62, .055, .03, .06)
ct = [V(x, lean(9, 2.7) - .07, top(9)) for x in (-1.9, -1.15, -.4, .4, 1.15, 1.9)]
for p in ct[1:-1]:
    box(B, RA, p + Z * .31, (.07, .07, .62), skip=(0, 1))
post(B, RA, ct[0] + Z * .62 + V(-.06, 0, 0), ct[-1] + Z * .62 + V(.06, 0, 0), .10, .055)
tube(B, RA, [ct[0] + Z * .32, ct[-1] + Z * .32], [.021] * 2, sides=3)
# the wheel on its stand, before the mast of the stern deck
wh = V(0, 7.35, d2(7.35) + .74)
for sg in (1, -1):
    post(B, RA, V(sg * .0 + sg * .10, 7.62, d2(7.62)), V(sg * .10, 7.62, wh.z + .16), .07, .14, up=Y)
tube(B, RA, [wh + Y * .12, wh + Y * .52], [.06, .06], sides=6, caps=(True, True))
W1 = Part("wheel")
A.ships_wheel(W1, wh, .56, "rail", "iron", 8, .39)

# ------------------------------------------------------------------ bowsprit, and the net under it
b0, b1 = V(0, -6.9, 2.75), V(0, -11.35, 4.42)
bs = lambda t: b0.lerp(b1, t)
tube(B, SP, [b0, bs(.45), bs(.97), b1], [.15, .15, .09, .07], sides=8, caps=(True, True))
for t in (.46, .72, .95):
    A.ring_bar(B, IR, bs(t), b1 - b0, lerp(.158, .10, t), .022, seg=6, sides=3)
box(B, RA, (0, -7.35, dz(-7.35) + .48), (.62, .22, .96), skip=(0,))
for sg in (1, -1):
    A.bent(B, RA, [V(sg * .10, -9.55, 3.42), V(sg * .42, -9.0, 2.98), V(sg * 1.02, -8.2, 2.72), V(sg * 1.62, -7.35, 2.62)], .07, .10, (0, 0, 1))      # the beak's knees
    rope(bs(.93), V(sg * 1.05, -8.05, 2.55), .015)
N0 = [bs(t) - Z * .12 for t in (.52, .66, .80, .94)]                                # a sling of netting: cloth-coloured cords
bag = lambda i, u: N0[i].lerp(N0[i], 0) + V(math.sin(math.pi * u) * 0 + (u - .5) * .0, 0, 0)
prof = (.46, .92, .98, .30)
def net(t, a):
    """The net: t along the spar 0..1, a 0..1 from one side of the spar down round to the other."""
    c = bs(lerp(.52, .95, t)) - Z * .10
    d = curve([(0, .30), (.35, .95), (.65, 1.0), (1, .22)], t)
    w = d * .42
    q = math.pi * a
    return c + V(math.cos(q) * w * (.35 + .65 * math.sin(q) ** .5), 0, -math.sin(q) * d)
for i in range(7):
    tube(B, RO, [net(i / 6, k / 6) for k in range(7)], [.013] * 7, sides=3)
for k in range(1, 6):
    tube(B, RO, [net(i / 6, k / 6) for i in range(7)], [.013] * 7, sides=3)
B.smooth = True
for i in range(4):                                                               # the spare sail lying in it
    for k in range(6):
        g = lambda i, k: net(.10 + .8 * i / 4, .16 + .68 * k / 6).lerp(bs(lerp(.52, .95, .1 + .8 * i / 4)), .07)
        A.uvquad(B, SA, [g(i, k), g(i + 1, k), g(i + 1, k + 1), g(i, k + 1)], [(k / 6, 0), (k / 6, .4), (k / 6 + .16, .4), (k / 6 + .16, 0)], None, .94 + .08 * ((i + k) % 2))
B.smooth = False
tube(B, IR, [bs(.93) - Z * .1, V(0, -9.9, 2.4), V(0, -8.86, 1.5)], [.026] * 3, sides=3)

# ------------------------------------------------------------------ masts, their tops, and the ropes that hold them
FM, MM, ZM = H.Mast((0, -5.60, .8), (0, -5.60, 10.75)), H.Mast((0, -.50, .8), (0, -.42, 12.55)), H.Mast((0, 5.45, 1.2), (0, 5.62, 10.55))
for M, zn, R, h, r0, d0 in ((FM, 8.45, .52, .78, .19, dz(-5.6)), (MM, 9.75, .62, .92, .22, dz(-.5)), (ZM, 8.55, .50, .78, .17, d2(5.45))):
    zt = M.b.z
    M.draw(B, SP, [(d0 - .1, r0), (zn * .55, r0 * .95), (zn + .2, r0 * .74), (zn + .3, r0 * .50), (zt, r0 * .30)])
    M.collar(B, RA, d0, r0)
    for z in (d0 + 1.5, d0 + 3.6):
        M.band(B, IR, z, r0 * lerp(1.03, .82, (z - d0) / (zn - d0)), .024)
    H.nest(B, RA, IR, M, zn, R, h, 2, 7)
    c = M.on(zt - .22)
    post(B, RA, c - X * .26, c + X * .26, .06, .06)
    lathe(B, RA, M.on(zt) - Z * .02, Z, X, [(0, .07, .07), (.05, .09, .09), (.12, 0, 0)], sides=6, caps=(True, False))
H.shrouds(B, RO, RA, IR, U, FM, 8.10, (-5.35, -4.95, -4.55, -4.15), 13)
H.shrouds(B, RO, RA, IR, U, MM, 9.40, (-.25, .15, .55, .95), 15)
H.shrouds(B, RO, RA, IR, U, ZM, 8.20, (5.75, 6.15, 6.55), 12, dead=False)
rope(FM.on(10.3), bs(.95))
rope(FM.on(8.3), bs(.50))
rope(MM.on(12.1), FM.on(8.5))
rope(MM.on(9.5), V(0, -4.9, dz(-4.9)))
rope(ZM.on(10.2), MM.on(9.9))
rope(ZM.on(8.3), V(0, .35, dz(.35)))
for sg in (1, -1):
    rope(ZM.on(10.2), V(sg * 1.85, 8.8, top(8.8) + .65), .013)

# ------------------------------------------------------------------ spars, the sails rolled up on them, and the sails let down
RS, ST = Part("sails-rolled"), Part("sails-set")
def yard(name, M, z, half, turn, r=.095, n=7, foot=3.0, fw=1.0):
    P = Part(name)
    c = M.on(z)
    d = V(math.cos(turn), math.sin(turn), 0)
    fwd = V(math.sin(turn), -math.cos(turn), 0)                                     # the spar rides before the mast
    c = c + fwd * .30
    a, b = c - d * half, c + d * half
    H.spar(P, SP, a, b, r, IR, (.04, .96))
    A.ring_bar(P, RO, c - fwd * .12, Z, .25, .035, seg=9, sides=4)
    for sg in (1, -1):
        rope(c + d * sg * half * .95, M.on(z + 1.75), .013, P=P)
        rope(c + d * sg * half * .5, M.on(z + 1.1), .013, P=P)
        S.block(P, RA, c + d * sg * half * .95 - Z * .16, .085)
    H.rolled(RS, SA, RO, a.lerp(b, .035), a.lerp(b, .965), r, .62, 5, 4, .17)
    t = lambda s, zz, w: M.on(zz) + d * s * half * w + fwd * .32
    S.sail(ST, SA, t(-1, foot, fw), t(1, foot, fw), t(1, z - .10, .93), t(-1, z - .10, .93), fwd * .85 + Z * .05, nu=9, nv=7, hollow=0, foot=-.32, rope=RO, r=.018)
    for sg in (1, -1):
        rope(t(sg, foot, fw), V(sg * 2.45, M.a.y + sg * d.y * 2 + 1.0, top(M.a.y + 1) + .05), .015, P=ST)
    return P, tuple(M.on(z)), (a, b), fwd
Y1, o1, e1, _ = yard("yard-fore", FM, 5.95, 3.35, math.radians(17), .095, 7, 3.05)
Y2, o2, e2, f2 = yard("yard-main", MM, 7.90, 3.45, math.radians(17), .105, 7, 3.35, 1.05)
Y3 = Part("yard-mizzen")
swing = math.radians(16)
zc = ZM.on(6.9) + X * .24
dm = V(math.sin(swing) * .64, math.cos(swing) * .64, .77).normalized()
a3, b3 = zc - dm * 2.75, zc + dm * 2.85
H.spar(Y3, SP, a3, b3, .085, IR, (.04, .96))
A.ring_bar(Y3, RO, zc - X * .12, Z, .23, .032, seg=9, sides=4)
rope(b3, ZM.on(10.0), .013, P=Y3)
rope(zc + dm * 1.4, ZM.on(9.6), .013, P=Y3)
H.rolled(RS, SA, RO, a3.lerp(b3, .04), a3.lerp(b3, .96), .085, .50, 4, 4, .15)
hz = V(dm.x, dm.y, 0).normalized()
S.sail(ST, SA, a3.lerp(b3, .04) - Z * .08, V(hz.x * 3.0, ZM.a.y + hz.y * 3.2, 4.15), a3.lerp(b3, .96) - Z * .08, None, X * .42, nu=6, nv=7, hollow=.22, foot=.10, rope=RO, r=.016)
rope(V(hz.x * 3.0, ZM.a.y + hz.y * 3.2, 4.15), V(.9, 8.8, top(8.8) + .6), .015, P=ST)
# the ropes that turn the two square spars, down to the sides
for (a, b), yy in ((e1, -2.6), (e2, 3.2)):
    for sg, p in ((-1, a), (1, b)):
        rope(p, V(sg * (wide(yy) - .1), yy, top(yy) + .06), .013)
# the tackle on the port end of the middle spar, with a case on it
T = Part("tackle")
th = e2[0].lerp(e2[1], .965) - Z * .10
S.block(T, RA, th - Z * .18, .13)
A.ring_bar(T, IR, th - Z * .02, Y, .07, .018, seg=7, sides=3)
for dx in (-.05, .05):
    rope(th + V(dx, 0, -.30), th + V(dx, 0, -2.55), .014, P=T)
S.block(T, RA, th - Z * 2.70, .12)
A.ring_bar(T, IR, th - Z * 2.98, Y, .08, .018, seg=7, sides=3)
HC = Part("hoist-crate")
ch = th - Z * 3.06
H.crate(HC, ch - Z * .98, (.86, .74, .68), CR, RA, .3)
RT = A.Matrix.Rotation(.3, 3, "Z")
for sx in (1, -1):
    for sy in (1, -1):
        rope(ch, ch + RT @ V(sx * .43, sy * .37, 0) - Z * .64, .015, P=HC)

# ------------------------------------------------------------------ rudder
R = Part("rudder")
o = [(8.02, -1.33), (8.72, -1.33), (8.98, -.70), (9.06, .28), (8.62, .28)]
for sg in (1, -1):
    q = [V(sg * .07, y, z) for y, z in o]
    A.uvquad(R, OA, [q[0], q[1], q[2]], [(0, 0), (0, .4), (.4, .5)], X * sg, .9)
    A.uvquad(R, OA, [q[0], q[2], q[3], q[4]], [(0, 0), (.4, .5), (.85, .5), (.85, .1)], X * sg, .9)
for (a, b), (c, d) in zip(o, o[1:] + o[:1]):
    quad(R, OA, [V(.07, a, b), V(-.07, a, b), V(-.07, c, d), V(.07, c, d)], V(0, (a + c) / 2 - 8.55, (b + d) / 2 + .5))
for z in (-1.0, -.35, .12):
    y = lerp(8.02, 8.62, (z + 1.33) / 1.61)
    box(R, IR, (0, y + .12, z), (.17, .52, .08))
post(R, OA, V(0, 8.72, .2), V(0, 8.86, .80), .13, .13, up=Y)

# ------------------------------------------------------------------ fenders, coils, a hatch, the load
for sg in (1, -1):
    for i, y in enumerate((-6.6, -5.7, -3.3, -2.3, 1.75, 2.15, 3.35, 3.8, 6.35, 6.85)):
        H.fender(B, PL, RO, U, y, sg, .66, .155, .36 + .10 * math.sin(i * 2.7 + sg))
for x, y in ((-1.5, -6.4), (-.95, 8.3)):
    H.coil(B, RO, x, y, (d2 if y > BRK else dz)(y), .21)
C = Part("cargo")
k = dz(-3.0)
H.mound(C, (.05, -3.05, k), 2.5, 2.9, 1.15, SK, RO, 3, 10, 7, 2.2, end=.16, rough=.03)
H.bale(C, (-1.25, -1.35, k + .33), (1.0, .9, .72), CA, RO, .1, 1.0)
H.crate(C, (1.22, -1.38, k + .36), (.92, .82, .72), CR, RA, -.08)
H.bale(C, (-1.4, -4.72, k + .42), (.95, .72, .66), CA, RO, -.1, .92)
H.bale(C, (1.35, -4.72, k + .38), (.95, .72, .66), SK, RO, .1, .95)
k = dz(2.4)
H.mound(C, (0, 1.75, k), 2.0, 3.0, 1.30, CA, RO, 3, 10, 7, 2.2, tone=1.05, end=.16, rough=.03)
for x, y, z, s, yaw, c, t in ((-1.15, 3.45, .36, (1.05, 1.0, .72), .08, SK, 1.0), (1.05, 3.4, .36, (1.05, .95, .72), .12, SK, .92),
                              (-.02, 3.5, .52, (1.12, 1.05, 1.04), -.12, CA, 1.0)):
    H.bale(C, (x, y, k + z), s, c, RO, yaw, t)

# ------------------------------------------------------------------ the far copy
F = Part("saltreach-pride-far")
near = [0, 2, 4, 6, 8, 11, 13, 15]
H.far_hull(F, U, [(0, 1, RE), (1, 2, OA), (2, 3, RE), (3, 6, TA)], near, [(0, 1, RE), (1, 6, OA)])
UF = H.Hull(F, [YS[i] for i in near], section, lean)
UF.deck(DE, lambda y: (dz if y < BRK else d2)(y), -8.6, 8.95, 1.24, 3.4)
UF.bulwark(OA, dz, -8.6, 9.0, 4)
quad(F, GL, [V(-1.4, yb(Z0, .03), Z0), V(1.4, yb(Z0, .03), Z0), V(1.4, yb(Z1, .03), Z1), V(-1.4, yb(Z1, .03), Z1)], Y)
tube(F, SP, [b0, b1], [.14, .08], sides=4)
for M, zn, r0, R0 in ((FM, 8.45, .19, .52), (MM, 9.75, .22, .62), (ZM, 8.55, .17, .5)):
    tube(F, SP, [M.a, M.on(zn), M.b], [r0, r0 * .75, r0 * .35], sides=5)
    lathe(F, RA, M.on(zn - .3), Z, X, [(0, .15, .15), (.33, R0, R0), (1.05, R0, R0)], sides=6)
for (a, b), r in ((e1, .095), (e2, .105), ((a3, b3), .085)):
    tube(F, SP, [a, b], [r, r], sides=4)
    n = 6
    for i in range(n):                                                           # the rolled sail as a hanging strip with scallops
        p, q = a.lerp(b, .04 + .92 * i / n), a.lerp(b, .04 + .92 * (i + 1) / n)
        for s in (1, -1):
            w = (b - a).cross(Z).normalized() * .13 * s
            m = (p + q) / 2 - Z * .5
            A.uvquad(F, SA, [p, q, m + (q - p) * .28 + w * .3, m - (q - p) * .28 + w * .3], [(0, 0), (.6, 0), (.5, .5), (.1, .5)], w)
for M, zb, ys in ((FM, 8.1, (-5.35, -4.15)), (MM, 9.4, (-.25, .95)), (ZM, 8.2, (5.75, 6.55))):
    for sg in (1, -1):
        for y in ys:
            tube(F, RO, [V(sg * (wide(y) + .05), y, top(y)), M.on(zb)], [.022] * 2, sides=3)
tube(F, RO, [FM.on(10.3), b1], [.02] * 2, sides=3)
tube(F, RO, [MM.on(12.1), FM.on(8.5)], [.02] * 2, sides=3)
for y, L, h in ((-3.0, 1.9, 1.25), (2.5, 1.9, 1.40)):
    lathe(F, SK, V(0, y, dz(y)), Z, X, [(0, 1.45, L), (h * .6, 1.35, L * .95), (h, .7, L * .6)], sides=8, caps=(False, True))
for sg in (1, -1):
    for y in (-6.2, -2.8, 1.9, 3.6, 6.6):
        w = wide(y)
        lathe(F, PL, V(sg * (w + .12), y, top(y) - 1.0), Z, X, [(0, .03, .03), (.3, .16, .16), (.62, .05, .05)], sides=4)
U2 = [V(0, y, z) for y, z in o]
box(F, OA, (0, 8.55, -.55), (.12, .7, 1.5))

pieces = {"saltreach-pride": (B, (0, 0, 0)), "yard-fore": (Y1, o1), "yard-main": (Y2, o2), "yard-mizzen": (Y3, tuple(ZM.on(6.9))), "sails-rolled": (RS, (0, 0, 0)), "sails-set": (ST, (0, 0, 0)),
          "tackle": (T, tuple(th)), "hoist-crate": (HC, tuple(ch), "tackle"), "wheel": (W1, tuple(wh)), "rudder": (R, (0, 8.32, -.5)), "cargo": (C, (0, 0, dz(0)))}
empties = {"helm": (0, 6.6, d2(6.6)), "gangway": (wide(-.9), -.9, top(-.9)), "bow": (0, -9.1, top(-9)), "stern": (0, 9.3, top(9)), "lookout": tuple(MM.on(9.85))}
sys.exit(0 if S.end(CFG, pieces, empties, F) else 1)
