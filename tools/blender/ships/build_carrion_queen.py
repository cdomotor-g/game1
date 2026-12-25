"""The Carrion Queen (VEH-15), from docs/art/sheets/carrion-queen.md: a black three-masted pirate steamer, her sails in ribbons, a tall funnel and a gun in her bow.

    python tools/blender/ships/build_carrion_queen.py        # writes staged/carrion-queen.glb and checks it

Pieces: `yards-fore`, `yards-main`, `yards-mizzen` (three spars and their sails) turn about Z on their masts; `gun` slides back along Y; `rudder` turns about Z, `wheel`
about its axle; `grapnel-1` to `grapnel-4` lift out of their rack. Hide `cargo` for an empty ship. Empties `funnel` (smoke) and `gun-muzzle`. `carrion-queen-far` is the far copy.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ship_kit as S  # noqa: E402
import hull as H  # noqa: E402
from ship_kit import A, V, lerp, curve  # noqa: E402
from air_kit import CAT, Part, Vector, X, Y, Z, box, lathe, tube, panel, post, quad  # noqa: E402

CFG = {
    "id": "carrion-queen", "seed": 95,
    "materials": {
        "tar": (A.tex_grain(1.9, 31, .22), "#45403b", 1.0, 256),
        "white": (A.tex_grain(1.4, 6, .16), "#cfc6b2", 1.0, 128),
        "red": (A.tex_grain(1.4, 33, .14), "#83342a", 1.0, 128),
        "deck": (A.tex_boards(6, .025, 14, True), "#7d6a52", 1.0, 128),
        "spar": (S.tex_spar(1.3, 9, .10), "#75583a", 1.0, 128),
        "rail": (A.tex_grain(1.4, 12, .12), "#57452f", 1.0, 64),
        "sail": (H.tex_cloth(.3, .7), "#3d3a3a", 1.0, 128),
        "patch": ("canvas", "#ab9267", .7, 64),
        "iron": ("iron", "#3b3a3b", .8, 128),
        "bronze": ("iron", "#4d4334", .6, 64),
        "rope": (A.C.tex_rope, "#5d4c3a", .35, 64),
        "dark": ("iron", "#17171a", 1.0, 64),
        "crate": (A.tex_boards(3, .03, 5, True), "#7d6038", .55, 64),
    },
    "stain": {"tar": (.28, 1.5), "white": (.30, 1.0), "red": (.24, 1.4), "deck": (.24, 1.3), "sail": (.22, 1.3), "spar": (.14, 1.2), "iron": (.35, .8), "patch": (.2, .7)},
    "floor": .5, "tris": 14000, "mb": 1.4,
    "sizes": [("stem to stern", "b['carrion-queen'][1].y - (-9.5)", 19.0, .3), ("keel under water", "lo.z", -1.2, .1), ("masttop above water", "hi.z", 13.8, .15),
              ("bowsprit past the bow", "-9.5 - b['carrion-queen'][0].y", 3.0, .2), ("width, with the ropes to the spars", "b['carrion-queen'][1].x - b['carrion-queen'][0].x", 6.5, .2)],
}
A.begin(CFG)
TA, WH, RE, DE, SP, RA, SA, PA, IR, BR, RO, DK, CR = (CAT[n] for n in ("tar", "white", "red", "deck", "spar", "rail", "sail", "patch", "iron", "bronze", "rope", "dark", "crate"))
B = Part("carrion-queen")
rope = lambda a, b, r=.015, sag=0.0, n=1, P=B: A.rope(P, V(*a), V(*b), r, sag, n)
rng = random.Random(15)

# ------------------------------------------------------------------ the hull
top = lambda y: curve([(-9.4, 2.38), (-7.5, 2.10), (-5, 1.84), (-2, 1.68), (0, 1.64), (3, 1.70), (6, 1.98), (9.0, 2.42)], y)
wide = lambda y: curve([(-9.4, .07), (-8.9, .62), (-7.9, 1.22), (-6.3, 1.74), (-4, 2.06), (-1, 2.2), (3, 2.19), (6, 2.02), (9.0, 1.66)], y)
low = lambda y: curve([(-9.4, 2.0), (-9.25, 1.3), (-9.0, .6), (-8.7, -.1), (-8.3, -.7), (-7.8, -.98), (-7.0, -1.05), (4.8, -1.05), (6.4, -.84), (7.6, -.36), (8.4, .10), (9.0, .46)], y)
full = lambda y: curve([(-9.4, 1.1), (-6.5, 1.5), (-3.5, 2.7), (0, 3.2), (3.5, 3.0), (6.5, 1.9), (9.0, 2.2)], y)
s0 = lambda y: curve([(-9.4, .40), (0, .36), (5, .42), (9.0, .66)], y)
WS = .36


def section(y):
    t, l = top(y), low(y)
    d = t - l
    red = max(.0, min(.93, (t - .2) / d))
    a = s0(y) / d
    b = a + WS / d
    if b > .74:
        a, b = a * .74 / b, .74
    red = max(red, b + .10)
    fr = (0, a, b, lerp(b, red, .5), red, lerp(red, 1, .42), lerp(red, 1, .8), 1.0)
    return H.lines(y, wide(y), t, l, full(y), fr, .60, .05)


YS = [-9.4, -9.15, -8.75, -8.2, -7.5, -6.5, -5.2, -3.6, -1.7, .4, 2.4, 4.2, 5.7, 6.9, 7.95, 9.0]
lean = lambda y, z: y + max(0, y - 8) * max(0, z - .4) * .20
U = H.Hull(B, YS, section, lean)
U.band(0, 1, TA, .014, 1, 1.05)
U.band(1, 2, WH, .012, 1)
U.band(2, 4, TA, 0, 3)
U.band(4, 6, RE, 0, 2, .97)
U.band(6, 7, RE, 0, 1, .85)
for k, r in ((1, .040), (2, .040), (4, .026)):
    U.wale(k, RA if k < 4 else TA, r, .014, 3)
dz = lambda y: top(y) - .66
U.bulwark(TA, dz, -8.9, 9.0)
U.deck(DE, dz, -8.9, 8.95)
U.cap(RA, .20, .07)
U.heads(RA, [-8.1 + i * 1.65 for i in range(11)], (.10, .11, .17), .04)
tr = U.stern([TA, WH, TA, TA, RE, RE, RE])
yb = lambda z, d=.0: lean(9.0, z) + d
for sg in (1, -1):
    A.bent(B, RA, [V(sg * (p.x - .01), p.y - .01, p.z) for p in (tr[0] + Z * .02, tr[1], tr[2], tr[3], tr[4])], .10, .11, (0, 1, 0))
A.bent(B, RA, [V(sx * tr[0].x, tr[0].y - .02 + (0 if abs(sx) > .5 else .04), tr[0].z + .03) for sx in (-1, -.5, 0, .5, 1)], .07, .20, (0, 0, 1))
for k in (1, 2):
    post(B, RA, V(-tr[k].x, tr[k].y + .02, tr[k].z), V(tr[k].x, tr[k].y + .02, tr[k].z), .05, .06, up=Y)
def port(c, out, along, s=.15, gun=True):
    """A square port: dark inside, a frame round it and a muzzle showing."""
    c, out, along = Vector(c), Vector(out).normalized(), Vector(along).normalized()
    up = out.cross(along) if out.cross(along).z > 0 else along.cross(out)
    q = [c + out * .022 + along * a * s + up * b * s for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    quad(B, DK, q, out)
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
        d = (q[b] - q[a]).normalized()
        post(B, RA, q[a] - d * .04, q[b] + d * .04, .045, .05, up=out, ends=False)
    if gun:
        lathe(B, BR, c + out * .0, out, up, [(0, .07, .07), (.15, .082, .082), (.15, .045, .045)], sides=6)
        lathe(B, DK, c + out * .148, out, up, [(0, .045, .045), (.001, 0, 0)], sides=6)
PORTS = [-6.55 + i * 1.92 for i in range(8)]
for y in PORTS:
    for sg in (1, -1):
        z = top(y) - s0(y) - WS / 2
        w, w1 = U.side(y, z), U.side(y + .2, top(y + .2) - s0(y + .2) - WS / 2)
        w = w[0] if isinstance(w, tuple) else w
        w1 = w1[0] if isinstance(w1, tuple) else w1
        al = V(sg * (w1 - w), .2, 0)
        port((sg * w, y, z), (sg, -(w1 - w) / .2, .03), al)
for x in (-.72, .72):
    zc = (tr[1].z + tr[2].z) / 2
    port((x, (tr[1].y + tr[2].y) / 2, zc), (0, 1, -.2), X)
for i in range(5):                                                                  # the small dark windows over them
    x = -1.04 + i * .52
    zc = lerp(tr[1].z, tr[0].z, .50)
    q = [V(x + a * .15, yb(zc + b * .13, .022), zc + b * .13) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    quad(B, DK, q, Y)
    post(B, RA, V(x, yb(zc - .13, .025), zc - .13), V(x, yb(zc + .13, .025), zc + .13), .025, .02, up=Y, ends=False)
for z in (lerp(tr[1].z, tr[0].z, .5) - .165, lerp(tr[1].z, tr[0].z, .5) + .165):
    post(B, RA, V(-1.34, yb(z, .025), z), V(1.34, yb(z, .025), z), .05, .06, up=Y)
# keel, stem, stern post
A.bent(B, RE, [V(0, -7.7, -.98), V(0, -7.0, -1.09), V(0, 7.7, -1.09)], .20, .20, (1, 0, 0))
A.bent(B, TA, [V(0, y - .06, z) for y, z in ((-7.55, -1.0), (-7.95, -.88), (-8.40, -.62), (-8.78, -.05), (-9.08, .6), (-9.32, 1.3), (-9.44, 2.0), (-9.50, 2.50))], .19, .26, (1, 0, 0))
post(B, RE, V(0, 7.72, -1.18), V(0, 8.38, .34), .18, .20, up=Y)
for sg in (1, -1):
    lo = [(4.8, -1.02), (6.4, -.80), (7.0, -.60), (7.72, -.28)]
    for (a, za), (b, zb) in zip(lo, lo[1:]):
        quad(B, RE, [V(sg * .07, a, -1.08), V(sg * .07, b, -1.08), V(sg * .07, b, zb + .1), V(sg * .07, a, za + .1)], (sg, 0, 0))

# ------------------------------------------------------------------ bowsprit and the gun beneath it
b0, b1 = V(0, -7.6, 1.98), V(0, -12.48, 3.98)
bs = lambda t: b0.lerp(b1, t)
tube(B, SP, [b0, bs(.5), bs(.97), b1], [.15, .145, .08, .06], sides=8, caps=(True, True))
for t in (.42, .68, .94):
    A.ring_bar(B, IR, bs(t), b1 - b0, lerp(.158, .088, t), .022, seg=6, sides=3)
box(B, RA, (0, -7.95, dz(-7.9) + .40), (.56, .22, .84), skip=(0,))
G = Part("gun")
gz = 1.36
g0 = V(0, -8.6, gz)
gd = V(0, -1, .02).normalized()
lathe(G, BR, g0, gd, X, [(0, .13, .13), (.02, .21, .21), (.9, .215, .215), (1.0, .235, .235), (1.10, .235, .235), (1.14, .20, .20), (1.9, .180, .180), (1.94, .200, .200), (2.02, .200, .200), (2.06, .168, .168), (2.76, .150, .150), (2.82, .178, .178), (2.95, .182, .182), (2.98, .165, .165), (2.98, .112, .112), (2.75, .108, .108)], sides=12)
lathe(G, DK, g0 + gd * 2.78, gd, X, [(0, .109, .109), (.001, 0, 0)], sides=12)
lathe(B, IR, V(0, -9.12, gz), gd, X, [(0, .44, .40), (.16, .40, .36), (.30, .30, .29), (.42, .275, .27), (.42, .23, .23)], sides=10)
def chain(pts, r=.085, P=B, every=.23):
    """A chain along a line of points: every other link turned on edge."""
    pts = [Vector(p) for p in pts]
    n = max(2, round(sum((b - a).length for a, b in zip(pts, pts[1:])) / every))
    L = [0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + (b - a).length)
    def on(s):
        for i in range(len(pts) - 1):
            if s <= L[i + 1] + 1e-6:
                return pts[i].lerp(pts[i + 1], (s - L[i]) / (L[i + 1] - L[i])), (pts[i + 1] - pts[i]).normalized()
        return pts[-1], (pts[-1] - pts[-2]).normalized()
    for i in range(n):
        p, d = on(L[-1] * (i + .5) / n)
        s = d.cross(Z)
        s = s.normalized() if s.length > .2 else X
        A.ring_bar(P, IR, p, s if i % 2 else s.cross(d), r, .022, seg=5, sides=3)
hang = lambda a, b, d, n=5: [V(*a).lerp(V(*b), i / n) - Z * d * math.sin(math.pi * i / n) for i in range(n + 1)]
for sg in (1, -1):
    w = U.side(-7.9, 1.5)
    w = w[0] if isinstance(w, tuple) else w
    chain(hang((sg * .27, -9.9, gz - .02), (sg * (w + .06), -7.9, 1.50), .46, 6))
    rope(bs(.92), (sg * (wide(-8.2) + .02), -8.2, top(-8.2) - .3), .016)
chain([V(0, -10.55, gz - .21), V(0, -10.55, gz - .72)])
tube(B, IR, [bs(.93) - Z * .08, V(0, -10.4, 1.95), V(0, -9.42, .95)], [.024] * 3, sides=3)
tube(B, IR, [bs(.62) - Z * .1, V(0, -9.55, 1.95)], [.024] * 2, sides=3)

# ------------------------------------------------------------------ the funnel, its base and its four stays
FY = 1.02
fz = dz(1.0)
lathe(B, IR, (0, FY, fz), Z, X, [(0, .66, .66), (.16, .66, .66), (.18, .58, .58), (.52, .56, .56), (.56, .62, .62), (.64, .62, .62), (.70, .38, .38), (4.55, .345, .345), (4.58, .40, .40), (4.70, .40, .40), (4.72, .355, .355), (4.97, .355, .355), (5.05, .40, .40), (5.05, .32, .32), (4.4, .31, .31)], sides=12)
for z in (1.45, 2.35, 3.30):
    lathe(B, IR, (0, FY, fz + z), Z, X, [(0, .36, .36), (.03, .392, .392), (.085, .36, .36)], sides=12)
lathe(B, DK, (0, FY, fz + 4.45), Z, X, [(0, .312, .312), (.001, 0, 0)], sides=12)
tube(B, BR, [V(.30, FY + .30, fz + .6), V(.30, FY + .30, fz + 4.9), V(.30, FY + .30, fz + 5.2)], [.045, .045, .06], sides=5, caps=(False, True))
for x, y in ((1, -.35), (-1, -.35), (1, 2.3), (-1, 2.3)):
    rope((x * .28, FY + (.2 if y > 1 else -.2), fz + 4.25), (x * (wide(y) - .08), y, top(y) + .04), .017)

# ------------------------------------------------------------------ masts and tops
M1, M2, M3 = H.Mast((0, -6.30, .7), (0, -6.42, 12.75)), H.Mast((0, -1.30, .6), (0, -1.24, 13.72)), H.Mast((0, 4.90, .7), (0, 5.05, 12.75))
MS = ((M1, 5.45, 9.05, .19), (M2, 5.75, 9.55, .21), (M3, 5.55, 9.25, .18))
for M, z1, z2, r0 in MS:
    d0 = dz(M.a.y)
    zt = M.b.z
    M.draw(B, SP, [(d0 - .1, r0), (z1 + .1, r0 * .86), (z1 + .9, r0 * .70), (z2 + .2, r0 * .56), (z2 + .8, r0 * .44), (zt, r0 * .24)])
    M.collar(B, RA, d0, r0)
    for z in (d0 + 1.9, z1 + 1.9):
        M.band(B, IR, z, r0 * (1.02 if z < z1 else .70), .024)
    for zn, R in ((z1, .60), (z2, .40)):
        c = M.on(zn)
        lathe(B, RA, c - Z * .30, Z, X, [(0, r0 * .8, r0 * .8), (.27, R * .92, R * .92), (.30, R, R), (.37, R, R), (.37, .08, .08)], sides=8)
        if R > .5:
            for k in range(6):
                a = 2 * math.pi * (k + .5) / 6
                p = c + V(math.cos(a), math.sin(a), 0) * R * .93 + Z * .05
                box(B, RA, p + Z * .24, (.05, .05, .48), skip=(0, 1))
            A.ring_bar(B, RA, c + Z * .52, Z, R * .94, .035, seg=8, sides=3)
    lathe(B, IR, M.on(zt) - Z * .02, Z, X, [(0, .06, .06), (.05, .088, .088), (.13, 0, 0)], sides=6)
    for sg in (1, -1):                                                                # the upper ropes with their rungs
        f = [c1 for c1 in (M.on(z1 + .08) + V(sg * .56, .10, 0), M.on(z1 + .08) + V(sg * .50, .40, 0))]
        e = M.on(z2 - .22) + V(sg * .06, .06, 0)
        for p in f:
            rope(p, e, .013)
        for k in range(1, 5):
            t = k / 5.5
            rope(f[0].lerp(e, t), f[1].lerp(e, t), .010)
        rope(M.on(z2 + .06) + V(sg * .38, .08, 0), M.on(zt - .2), .012)
H.shrouds(B, RO, RA, IR, U, M1, 5.20, (-6.15, -5.75, -5.35, -4.95), 7)
H.shrouds(B, RO, RA, IR, U, M2, 5.50, (-1.15, -.75, -.35, .05), 7)
H.shrouds(B, RO, RA, IR, U, M3, 5.30, (5.05, 5.45, 5.85, 6.25), 7)
rope(M1.on(12.4), bs(.96))
rope(M1.on(9.0), bs(.74))
rope(M1.on(5.5), bs(.46))
rope(M2.on(13.4), M1.on(9.3))
rope(M2.on(9.5), M1.on(5.7))
rope(M2.on(5.7), V(0, -5.6, dz(-5.6) + .05))
rope(M3.on(12.4), M2.on(9.8))
rope(M3.on(9.2), M2.on(6.0))
for sg in (1, -1):
    rope(M3.on(12.4), V(sg * 1.5, lean(8.9, 2.4), top(8.9)), .013)

# ------------------------------------------------------------------ the spars and the sails, torn to rags along the foot
def ragged(P, c, d, fwd, half, h, seed, n=13, rows=4, patch=(), far=False):
    """A square sail hanging `h` below its spar, joined down to about the middle and torn into tails below. c: the middle of the spar, d: along it, fwd: ahead."""
    q = random.Random(seed)
    full = lambda u, v: math.sin(math.pi * min(1, .10 + v * .72)) * (1 - .45 * u * u)
    def at(u, v, w=0.0):
        """u -1..1 along the spar, v 0..1 down."""
        return c + d * u * half * (.96 + .05 * v) - Z * (.09 + h * v) + fwd * (.10 + .62 * full(u, v) + w)
    us = [-1 + 2 * i / n for i in range(n + 1)]
    us = [u if i in (0, n) else u + q.uniform(-.25, .25) / n for i, u in enumerate(us)]
    edge = lambda u: .16 * abs(u) ** 2                                              # the outer cloths hang lower
    cut = [max(.30, min(.80, q.uniform(.42, .70) + edge(u))) for u in us]
    P.smooth = not far
    for i in range(n):
        u0, u1, a, b = us[i], us[i + 1], cut[i], cut[i + 1]
        t = .90 + .14 * q.random()
        for j in range(rows):
            v0, v1 = j / rows, (j + 1) / rows
            g = [at(u0, a * v1), at(u1, b * v1), at(u1, b * v0), at(u0, a * v0)]
            k = (i + j) % 2 * .5
            uv = [(0, k), (1, k), (1, k + .5), (0, k + .5)]
            if not far and 0 < i < n - 1 and j == rows - 2 and q.random() < .28:                         # a hole: one half of a cloth gone, less a corner
                m = (g[0] + g[1] + g[2]) / 3
                A.uvquad(P, SA, [g[0], g[2], g[3]], [uv[0], uv[2], uv[3]], None, t)
                A.uvquad(P, SA, [g[0], g[1], m.lerp(g[1], .3)], [uv[0], uv[1], (.7, k + .1)], None, t)
            else:
                A.uvquad(P, SA, g, uv, None, t)
        L = q.uniform(.72, 1.02) + edge((u0 + u1) / 2) * .7
        L = max(L, max(a, b) + .10)
        um = lerp(u0, u1, q.uniform(.2, .8))
        w = q.uniform(-.10, .10)
        m = lerp(max(a, b), L, .45)
        hw = (u1 - u0) * q.uniform(.17, .27)
        uc = lerp((u0 + u1) / 2, um, .5)
        A.uvquad(P, SA, [at(uc - hw, m, w * .4), at(uc + hw, m, w * .4), at(u1, b), at(u0, a)], [(.25, .2), (.75, .2), (1, .5), (0, .5)], None, t)
        A.uvquad(P, SA, [at(um, L, w), at(uc + hw, m, w * .4), at(uc - hw, m, w * .4)], [(.5, 0), (.75, .3), (.25, .3)], None, t)
    for (u, v, su, sv) in patch:
        for sd in (1, -1):
            K = 3
            f = lambda a, b: at(u + (a - .5) * su, v + (b - .5) * sv, .035 * sd)
            for a in range(K):
                for b in range(K):
                    A.uvquad(P, PA, [f(a / K, b / K), f((a + 1) / K, b / K), f((a + 1) / K, (b + 1) / K), f(a / K, (b + 1) / K)],
                             [(a / K, b / K), ((a + 1) / K, b / K), ((a + 1) / K, (b + 1) / K), (a / K, (b + 1) / K)], fwd * sd, 1.0)
    P.smooth = False
    return at


#        mast, (spar height, half length, sail height, patches) x 3, swing in degrees
RIG = [("yards-fore", M1, ((11.45, 1.75, 2.6, ()), (8.72, 2.70, 3.5, ()), (5.05, 3.15, 2.35, ())), 15),
       ("yards-main", M2, ((12.30, 2.00, 2.85, ((.42, .32, .52, .42),)), (9.25, 3.00, 3.7, ((-.32, .42, .36, .28),)), (5.35, 3.45, 2.5, ())), 13),
       ("yards-mizzen", M3, ((11.60, 1.75, 2.5, ()), (8.95, 2.70, 3.4, ()), (5.15, 3.15, 2.45, ())), 15)]
def rig(P, i, far=False):
    name, M, rows, deg = RIG[i]
    for j, (z, half, h, patch) in enumerate(rows):
        an = math.radians(deg + (j - 1) * 2)
        d, fwd = V(math.cos(an), math.sin(an), 0), V(math.sin(an), -math.cos(an), 0)
        off = (.26, .30, .36)[j]
        c = M.on(z) + fwd * off
        r = (.065, .082, .095)[j]
        if far:
            tube(P, SP, [c - d * half, c + d * half], [r, r], sides=3, caps=(True, True))
            ragged(P, c, d, fwd, half, h, 40 + i * 10 + j, 5, 1, (), True)
            continue
        H.spar(P, SP, c - d * half, c + d * half, r, sides=6)
        cuff = lambda u, cat, wd, g: lathe(P, cat, c + d * (u * half - wd / 2), d, Z, [(0, r + g * .4, r + g * .4), (wd * .5, r + g, r + g), (wd, r + g * .4, r + g * .4)], sides=5, caps=(False, False))
        for u in (-.97, .97):
            cuff(u, IR, .07, .012)
        A.ring_bar(P, IR, c - fwd * off * .5, Z, off * .62, .024, seg=6, sides=3)
        at = ragged(P, c, d, fwd, half, h, 40 + i * 10 + j, (9, 11, 11)[j], (3, 3, 3)[j], patch)
        for k in range(7):                                                              # the ties that hold it to the spar
            u = -.94 + 1.88 * k / 6
            lathe(P, RO, c + d * (u * half - .025) - Z * .012, d, Z, [(0, r + .020, r + .020), (.05, r + .020, r + .020)], sides=5, caps=(False, False))
        for sg in (1, -1):
            rope(c + d * sg * half * .95, M.on(z + (1.0, 1.25, 1.35)[j]), .012, P=P)
            if j:
                rope(at(sg, .80), c + d * sg * half * .5 + V(0, 0, .02), .010, P=P)
    return M


YP = []
for i in range(3):
    P = Part(RIG[i][0])
    rig(P, i)
    YP.append((P, tuple(RIG[i][1].on(RIG[i][2][1][0]))))
for (nm, M, rows, deg), ys in zip(RIG, (-3.6, 2.0, 7.4)):                                 # the ropes that turn the lowest spars
    z, half = rows[2][0], rows[2][1]
    an = math.radians(deg + 2)
    for sg in (1, -1):
        e = M.on(z) + V(math.cos(an), math.sin(an), 0) * sg * half * .97 + V(math.sin(an), -math.cos(an), 0) * .36
        rope(e, V(sg * (wide(ys) - .06), ys, top(ys) + .05), .012)

# ------------------------------------------------------------------ rudder and wheel
R = Part("rudder")
o = [(8.0, -1.16), (8.70, -1.16), (8.96, -.72), (9.02, .30), (8.62, .30)]
for sg in (1, -1):
    q = [V(sg * .07, y, z) for y, z in o]
    A.uvquad(R, RE, [q[0], q[1], q[2]], [(0, 0), (0, .4), (.4, .5)], X * sg, .92)
    A.uvquad(R, RE, [q[0], q[2], q[3], q[4]], [(0, 0), (.4, .5), (.85, .5), (.85, .1)], X * sg, .92)
for (a, b), (c, d) in zip(o, o[1:] + o[:1]):
    quad(R, RE, [V(.07, a, b), V(-.07, a, b), V(-.07, c, d), V(.07, c, d)], V(0, (a + c) / 2 - 8.55, (b + d) / 2 + .45))
for z in (-.85, -.25, .15):
    y = lerp(8.0, 8.62, (z + 1.16) / 1.46)
    box(R, IR, (0, y + .12, z), (.17, .52, .08))
post(R, TA, V(0, 8.74, .2), V(0, 8.90, .70), .13, .13, up=Y)
box(B, RA, (0, 7.75, dz(7.75) + .09), (1.5, 1.5, .16), skip=(0,))
wh = V(0, 7.45, dz(7.45) + .98)
for x in (.10, -.10):
    post(B, RA, V(x, 7.72, dz(7.7) + .15), V(x, 7.72, wh.z + .15), .07, .13, up=Y)
tube(B, RA, [wh + Y * .10, wh + Y * .46], [.055, .055], sides=6, caps=(True, True))
W1 = Part("wheel")
A.ships_wheel(W1, wh, .54, "rail", "bronze", 8, .39)

# ------------------------------------------------------------------ the grapnels in their rack, chain, deck gear
GR = []
gy = [2.55 + i * .40 for i in range(4)]
rx = wide(3.1) - .34
for z in (.42, .92):
    post(B, RA, V(rx - .10, gy[0] - .30, dz(3.1) + z), V(rx - .10, gy[-1] + .30, dz(3.1) + z), .06, .09, up=X)
for y in (gy[0] - .26, gy[-1] + .26):
    post(B, RA, V(rx - .10, y, dz(3.1) - .02), V(rx - .10, y, dz(3.1) + 1.0), .08, .08, up=X)
for i, y in enumerate(gy):
    P = Part("grapnel-%d" % (i + 1))
    zf = dz(y) + .02
    c = V(rx, y, zf)
    tube(P, IR, [c, c + Z * 1.30], [.034, .030], sides=5, caps=(True, True))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        e = V(math.cos(a), math.sin(a), 0)
        tube(P, IR, [c + Z * 1.28, c + Z * 1.38 + e * .17, c + Z * 1.12 + e * .25], [.030, .028, .006], sides=4)
    GR.append((P, (rx, y, zf + .65)))
for x, y in ((.75, -7.2), (1.0, 6.4), (-1.55, 2.3)):
    H.coil(B, RO, x, y, dz(y), .20)
box(B, DE, (0, -3.55, dz(-3.55) + .10), (1.5, 1.7, .24), skip=(0,))                    # the main hatch
for x in (-.78, .78):
    box(B, RA, (x, -3.55, dz(-3.55) + .13), (.09, 1.86, .30), skip=(0,))
for y in (-4.43, -2.67):
    box(B, RA, (0, y, dz(-3.55) + .125), (1.47, .09, .28), skip=(0,))
for y in (-.55, 3.9):                                                               # deck guns are inside; a few shot racks by the masts
    box(B, RA, (0, y, dz(y) + .05), (.9, .26, .12), skip=(0,))
    for k in range(4):
        lathe(B, IR, V(-.30 + k * .20, y, dz(y) + .09), Z, X, [(0, .05, .05), (.06, .085, .085), (.13, .06, .06), (.16, 0, 0)], sides=6)
C = Part("cargo")
H.crate(C, (-1.15, -4.9, dz(-4.9) + .32), (.95, .8, .64), CR, RA, .12)
H.cask(C, (1.25, -4.75, dz(-4.7)), .29, .78, SP, IR, 1.0, 8)
H.cask(C, (.78, -5.15, dz(-5.1)), .27, .72, SP, IR, .95, 8)
H.cask(C, (-1.25, 3.35, dz(3.3)), .29, .78, SP, IR, .95, 8)

# ------------------------------------------------------------------ the far copy
F = Part("carrion-queen-far")
near = [0, 2, 4, 6, 8, 11, 13, 15]
H.far_hull(F, U, [(0, 1, TA), (1, 2, WH), (2, 4, TA), (4, 7, RE)], near, [(0, 1, TA), (1, 2, WH), (2, 4, TA), (4, 7, RE)])
UF = H.Hull(F, [YS[i] for i in near], section, lean)
UF.deck(DE, dz, -8.9, 8.95, 1.24, 3.4)
UF.bulwark(TA, dz, -8.9, 9.0, 4)
for y in PORTS:
    for sg in (1, -1):
        z = top(y) - s0(y) - WS / 2
        w = U.side(y, z)
        w = w[0] if isinstance(w, tuple) else w
        quad(F, DK, [V(sg * (w + .06), y + a * .16, z + b * .15) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (sg, 0, 0))
tube(F, SP, [b0, b1], [.14, .07], sides=4)
lathe(F, BR, V(0, -9.0, gz), gd, X, [(0, .30, .30), (.5, .24, .24), (2.55, .17, .17)], sides=5, caps=(False, True))
lathe(F, IR, (0, FY, fz), Z, X, [(0, .6, .6), (.62, .6, .6), (.68, .37, .37), (5.05, .37, .37)], sides=7, caps=(False, True))
for M, z1, z2, r0 in MS:
    tube(F, SP, [M.a, M.on(z1), M.b], [r0, r0 * .8, r0 * .35], sides=4)
    lathe(F, RA, M.on(z1 - .2), Z, X, [(0, .15, .15), (.2, .58, .58), (.6, .58, .58)], sides=5, caps=(False, True))
for i in range(3):
    rig(F, i, True)
for M, zb, ys in ((M1, 5.2, (-6.15, -4.95)), (M2, 5.5, (-1.15, .05)), (M3, 5.3, (5.05, 6.25))):
    for sg in (1, -1):
        for y in ys:
            tube(F, RO, [V(sg * (wide(y) + .05), y, top(y)), M.on(zb)], [.022] * 2, sides=3)
tube(F, RO, [M1.on(12.4), b1], [.02] * 2, sides=3)
tube(F, RO, [M2.on(13.4), M1.on(9.3)], [.02] * 2, sides=3)
box(F, RE, (0, 8.5, -.45), (.12, .75, 1.35))

pieces = {"carrion-queen": (B, (0, 0, 0)), "gun": (G, tuple(g0)), "rudder": (R, (0, 8.30, -.4)), "wheel": (W1, tuple(wh)), "cargo": (C, (0, 0, dz(0)))}
pieces.update({RIG[i][0]: YP[i] for i in range(3)})
pieces.update({"grapnel-%d" % (i + 1): g for i, g in enumerate(GR)})
empties = {"helm": (0, 8.05, dz(8) + .17), "gangway": (wide(-2.6), -2.6, top(-2.6)), "bow": (0, -9.5, top(-9.4)), "stern": (0, 9.4, top(9)), "funnel": (0, FY, fz + 5.1), "gun-muzzle": tuple(g0 + gd * 3.02)}
sys.exit(0 if S.end(CFG, pieces, empties, F) else 1)
