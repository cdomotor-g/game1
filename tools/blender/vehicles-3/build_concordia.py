"""The Concordia, the great war galley (VEH-18), from docs/art/sheets/concordia.md: tarred hull, bronze ram, three banks of oars a side, a wall of shields, a carved fan astern.

    python tools/blender/vehicles-3/build_concordia.py               # writes staged/concordia.glb and checks it

Each bank of fourteen oars is one piece with its origin on its line of ports. A stroke is a turn about Y (dip and lift) and a lean along Y that grows with the distance from the
ports (the sweep): matrix y' = y + k (x - port), so every oar swings about its own port. A whole side can be given the stroke backwards. `steer-left` and `steer-right` turn about
Z; `bridge` falls forward about X; `cargo` may be hidden. `concordia-far` is the far copy.
"""
import math
import sys

from boat_kit import A, CAT, Hull, Part, S, V, Vector, X, Y, Z, beam, box, cask, clip, crate, curve, deck, lantern, lathe, lerp, panel, post, quad, sack, stow, sweep, tube


def tex_feather(h, w, inset):
    """Half a carved feather: u from the rib to the edge, v along it, barbs slanting out."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    a = np.clip(A._swatch("timber", h, w, .6), .75, 1.2)
    f = ((v * 5 - u * 1.4) % 1.0)
    a = a * np.where(f < .20, .52, np.where(f < .34, 1.10, 1.0)) * np.where(u < .12, .72, 1.0)
    return np.repeat(a[..., None], 3, -1)


def band(P, c, n, r, h):
    """A rope lashing, wound flat round a spar."""
    lathe(P, RO, Vector(c) - n * h / 2, n, Y if abs(n.y) < .8 else X, [(0, r, r), (h * .5, r * 1.12, r * 1.12), (h, r, r)], sides=6)


CFG = {
    "id": "concordia", "seed": 18,
    "materials": {
        "tar": (A.tex_grain(1.4, 31, .14), "#3b3835", 1.0, 256),
        "rust": (A.tex_grain(1.0, 6, .07), "#a5452f", 1.0, 128),
        "ochre": (A.tex_grain(1.0, 17, .07), "#c08a38", 1.0, 128),
        "deck": (A.tex_boards(6, .025, 14, True), "#9c7b52", 1.0, 128),
        "honey": (A.tex_grain(1.4, 12, .10), "#a57a48", 1.0, 128),
        "oar": (A.tex_grain(1.2, 9, .10), "#c39a63", 1.0, 64),
        "shield": (A.tex_grain(.6, 5, .06), "#b04a34", .6, 64),
        "bronze": ("iron", "#c39443", .4, 64),
        "green": ("iron", "#5f9279", .5, 128),
        "iron": ("iron", "#45423f", .6, 64),
        "leather": (A.tex_grain(.6, 3, .05), "#8a5a34", .5, 64),
        "canvas": ("canvas", "#c98f3e", .8, 128),
        "sack": ("canvas", "#bda273", .7, 64),
        "crate": (A.tex_boards(3, .03, 5, True), "#a9824f", .55, 64),
        "barrel": (A.tex_boards(4, .03, 8, False), "#7f5b36", .5, 64),
        "rope": (A.C.tex_rope, "#7d684b", .35, 64),
        "feather": (tex_feather, "#cf9a42", 1.0, 64),
        "white": (None, "#e8e0cc", .5, 64),
        "blue": (None, "#3c74a8", .5, 64),
        "dark": (None, "#151311", .5, 64),
        "glow": (A.tex_glass, "#f0cf8a", .3, 64),
    },
    "glow": ("glow",), "stain": {"tar": (.20, 1.6), "deck": (.20, 1.3), "ochre": (.12, 1.4), "green": (.18, .5), "canvas": (.16, .9), "rust": (.10, 1.1)},
    "floor": .5, "tris": 14000, "mb": 1.25, "moving_out": (),
    "sizes": [("ram to fan", "hi.y - lo.y", 20.0, .30), ("across the oars", "hi.x - lo.x", 9.5, .25), ("masthead above the keel", "hi.z + 1.0", 10.0, .10), ("keel under water", "lo.z", -1.05, .08)],
}
A.begin(CFG)
TA, RU, OC, DE, HO, OA, SH, BZ, GR, IR, LE, CV, RO, FE, WH, BL, DK = (CAT[n] for n in ("tar", "rust", "ochre", "deck", "honey", "oar", "shield", "bronze", "green", "iron", "leather", "canvas", "rope", "feather", "white", "blue", "dark"))
B = Part("concordia")

# ------------------------------------------------------------------ the hull: long and wall-sided, hollow at the bow, the stern sweeping up into its post
YS = [-8.35, -8.05, -7.5, -6.7, -5.7, -4.4, -2.4, 0, 2.4, 4.4, 5.6, 6.6, 7.3, 7.85, 8.25, 8.5]
rail_z = lambda y: curve([(-8.35, 1.95), (-7.5, 1.78), (-6.2, 1.56), (-4.4, 1.43), (0, 1.40), (4.4, 1.46), (5.6, 1.62), (6.6, 1.90), (7.3, 2.24), (7.85, 2.66), (8.25, 3.10), (8.5, 3.50)], y)
rail_w = lambda y: curve([(-8.35, .07), (-8.05, .34), (-7.5, .78), (-6.7, 1.30), (-5.7, 1.84), (-4.4, 2.05), (-2.4, 2.10), (2.4, 2.10), (4.4, 2.05), (5.6, 1.82), (6.6, 1.30), (7.3, .90), (7.85, .56), (8.25, .30), (8.5, .11)], y)
low_z = lambda y: curve([(-8.35, -.28), (-8.05, -.62), (-7.5, -.86), (-6.4, -.96), (-4.4, -.98), (4.4, -.98), (5.6, -.84), (6.6, -.40), (7.3, .28), (7.85, 1.12), (8.25, 2.06), (8.5, 2.95)], y)


def girth(y):
    top, w, low = rail_z(y), rail_w(y), low_z(y)
    h = top - low
    a = min(1, max(0, (y + 8.4) / 4.6)) ** .8 * min(1, max(0, (8.6 - y) / 4.4)) ** .7
    k1, k2 = min(.20 / h, .16), min(.33 / h, .27)
    rows = [(1.0, 0), (lerp(.985, .995, a), k1), (lerp(.96, .99, a), k2), (lerp(.82, .97, a), .50), (lerp(.58, .90, a), .74), (lerp(.30, .66, a), .91), (.03, 1.0)]
    return [(max(.045, w * f), top - h * d) for f, d in rows]


H = Hull(YS, girth)


def skin(y, z):
    """Half width of the hull at y and height z."""
    g = girth(y)
    for (w0, z0), (w1, z1) in zip(g, g[1:]):
        if z1 <= z <= z0:
            return lerp(w0, w1, (z0 - z) / max(1e-6, z0 - z1))
    return g[0][0] if z > g[0][1] else g[-1][0]


H.strip(B, 0, 1, OC, 1, .022)
H.strip(B, 1, 2, RU, 1, .012)
H.strip(B, 2, 3, TA, 3)
H.strip(B, 3, 4, TA, 2, 0, .95)
H.strip(B, 4, 5, TA, 1, 0, .9)
H.strip(B, 5, 6, TA, 1, 0, .86)
for sg in (1, -1):                                                 # a honey wale between the paint and the tar
    tube(B, HO, [H.pt(i, 2, sg, .012) for i in range(len(YS))], [.040] * len(YS), sides=3)
    for i in range(1, len(YS) - 2):
        a, b = H.pt(i, 0, sg, .024), H.pt(i + 1, 0, sg, .024)
        n = max(1, round((b - a).length / 3.2))
        for q in range(n):
            p = a.lerp(b, (q + .5) / n) - Z * .10
            A.rivet(B, BZ, p, X * sg, .075, .03)
DZ = lambda y: curve([(-8.3, 1.40), (-6.2, 1.02), (-4.4, .92), (4.4, .92), (5.2, 1.02), (6.4, 1.34), (7.4, 1.72), (8.2, 2.3)], y)
inner = lambda y: max(.02, rail_w(y) - .10)
for sg in (1, -1):
    for i in range(1, len(YS) - 2):
        a, b = YS[i], YS[i + 1]
        panel(B, HO, V(sg * inner(a), a, DZ(a)), V(sg * inner(b), b, DZ(b)), V(sg * inner(b), b, rail_z(b)), V(sg * inner(a), a, rail_z(a)), (2.4, .7), (-sg, 0, .1), off=i * .4)
    A.bent(B, HO, [V(sg * max(.03, rail_w(y) - .04), y, rail_z(y) + .02) for y in YS], .06, .17, Z, skip=(1,))
deck(B, DE, lambda y: max(.02, min(inner(y), skin(y, DZ(y)) - .05)), DZ, -7.9, 7.6, 1.4, 1.6)
# keel, stem and the great curved stern post
A.bent(B, HO, [V(0, -8.30, -.72), V(0, -7.4, -.95), V(0, 4.6, -1.03), V(0, 5.7, -.92), V(0, 6.70, -.42), V(0, 7.38, .28), V(0, 7.90, 1.12), V(0, 8.30, 2.06), V(0, 8.55, 3.0), V(0, 8.66, 3.62)], .14, .26, X)
A.bent(B, OC, [V(0, -8.42, -.30), V(0, -8.44, .55), V(0, -8.40, 1.2), V(0, -8.45, 1.85), V(0, -8.54, 2.18), V(0, -8.70, 2.42), V(0, -8.92, 2.53), V(0, -9.13, 2.47), V(0, -9.23, 2.29), V(0, -9.16, 2.13), V(0, -9.02, 2.12)], .16, .20, X)     # the stem, curled over at the top
# ram: a green bronze sheath and three fins, one above another
sheath = [(-8.05, .32, .62, -.44), (-8.55, .25, .46, -.34), (-9.35, .16, .34, -.22), (-9.86, .10, .28, -.16)]
B.smooth = False
for (y0, w0, t0, b0), (y1, w1, t1, b1) in zip(sheath, sheath[1:]):
    for sg in (1, -1):
        quad(B, GR, [V(sg * w0, y0, t0), V(sg * w1, y1, t1), V(sg * w1, y1, b1), V(sg * w0, y0, b0)], (sg, 0, 0))
    quad(B, GR, [V(-w0, y0, t0), V(w0, y0, t0), V(w1, y1, t1), V(-w1, y1, t1)], Z)
    quad(B, GR, [V(-w0, y0, b0), V(w0, y0, b0), V(w1, y1, b1), V(-w1, y1, b1)], -Z)
for z, dz in ((.29, .05), (.06, 0), (-.17, -.05)):
    A.prism(B, GR, [V(-.22, -8.55, z), V(.22, -8.55, z), V(.33, -9.75, z + dz), V(.30, -9.98, z + dz), V(-.30, -9.98, z + dz), V(-.33, -9.75, z + dz)], Z * .085)
box(B, GR, (0, -9.93, .06), (.11, .13, .56))
for sg in (1, -1):
    for y, z in ((-8.18, .48), (-8.18, .10), (-8.18, -.28), (-8.75, .30), (-8.75, -.18)):
        A.rivet(B, BZ, V(sg * lerp(.32, .24, (-8.05 - y) / .7), y, z), X * sg, .07, .035)
box(B, BZ, (0, -8.28, .60), (.60, .10, .09))
B.smooth = True
# painted eyes
for sg in (1, -1):
    ey, ez = -7.02, .86
    on = lambda u, v, o: V(sg * (skin(ey + u, ez + v) + o), ey + u, ez + v)
    alm = lambda a, b, n: [(a * math.cos(2 * math.pi * i / n), b * math.sin(2 * math.pi * i / n) * (1 - .55 * abs(math.cos(2 * math.pi * i / n)) ** 3)) for i in range(n)]
    for cat, a, b, o, n in ((RU, .50, .27, .016, 16), (WH, .42, .20, .028, 14), (BL, .165, .165, .040, 12), (DK, .085, .085, .050, 8)):
        q = alm(a, b, n) if a > .2 else [(a * math.cos(2 * math.pi * i / n), b * math.sin(2 * math.pi * i / n)) for i in range(n)]
        for i in range(n):
            quad(B, cat, [on(*q[i], o), on(*q[(i + 1) % n], o), on(0, 0, o)], (sg, -.3, 0))

# ------------------------------------------------------------------ ports, cuffs and the banks of oars
N, GAP = 14, .69
BANK = [(.34, 3.78, -.42, -.23), (.66, 4.28, -.40, 0.0), (.98, 4.75, -.38, .23)]            # height of the ports, reach of the blades from her middle, depth, step along
PX = 1.96


def oar(P, y, z, tip, dz, tone):
    """One oar out of the port at (y, z), its tip `tip` out from her middle line and at height dz."""
    P.tone = tone
    a, b = V(PX - .30, y, z + .16), V(tip, y, dz)
    d = (b - a).normalized()
    L = (b - a).length
    n = Y.cross(d).normalized()
    tube(P, OA, [a, a + d * (L - .72)], [.040, .029], sides=3, caps=(False, False))
    # the blade: a leaf, upright to the stroke
    prof = [(.86, .024), (.30, .128), (0, .066)]
    L0 = [(a + d * (L - q), w) for q, w in prof]
    for f in (1, -1):
        for (p, w0), (q, w1) in zip(L0, L0[1:]):
            quad(P, OA, [p + n * w0 + Y * f * .012, q + n * w1 + Y * f * .012, q - n * w1 + Y * f * .012, p - n * w0 + Y * f * .012], Y * f)
    P.tone = 1.0


oars, places = {}, {}
for sg, side in ((1, "left"), (-1, "right")):
    for k, (z, tip, dz, step) in enumerate(BANK):
        P = Part("oars-%s-%d" % (side, k + 1))
        for i in range(N):
            y = (i - (N - 1) / 2) * GAP + step
            oar(P, y, z, tip, dz, A.rng.uniform(.88, 1.10))
            x = skin(y, z)
            c = V(sg * (x - .02), y, z)                              # the cuff: a leather sleeve on a wooden ring
            lathe(B, HO, c, X * sg, Y, [(0, .165, .165), (.055, .118, .118)], sides=6)
            lathe(B, LE, c + X * sg * .055, X * sg, Y, [(0, .118, .118), (.10, .066, .066)], sides=6)
        if sg < 0:                                                   # built to port; turned over to starboard
            for v in P.bm.verts:
                v.co.x = -v.co.x
            for f in P.bm.faces:
                f.normal_flip()
        name = "oars-%s-%d" % (side, k + 1)
        oars[name] = (P, (sg * PX, 0, z))

# ------------------------------------------------------------------ twenty-two shields along each rail
def shield(P, c, n, up, a=.235, b=.43, tone=1.0):
    c, n, up = Vector(c), Vector(n).normalized(), Vector(up).normalized()
    s = up.cross(n).normalized()
    up = n.cross(s)
    m = 10
    at = lambda k, r, h: c + s * a * r * math.cos(2 * math.pi * k / m) + up * b * r * math.sin(2 * math.pi * k / m) + n * h
    was, P.smooth, t0, P.tone = P.smooth, True, P.tone, tone
    lathe(P, SH, c, n, s, [(.035, a * .92, b * .92), (.095, 0, 0)], sides=m)
    lathe(P, BZ, c, n, s, [(0, a, b), (.048, a * .91, b * .91)], sides=m)
    A.poly(P, LE, [at(k, 1, 0) for k in range(m)], -n)
    P.smooth = True
    lathe(P, BZ, c + n * .075, n, s, [(0, .080, .080), (.07, 0, 0)], sides=5)
    P.smooth, P.tone = was, t0


for sg in (1, -1):
    for i in range(22):
        y = -5.25 + i * .50
        e = .05
        t = V(rail_w(y + e) - rail_w(y - e), 2 * e, 0)
        n = V(t.y, -t.x, 0).normalized()
        shield(B, V(sg * (rail_w(y) + .055), y, rail_z(y) + .10), V(sg * n.x, n.y, .10), V(-sg * .10, 0, 1), tone=A.rng.uniform(.86, 1.12))

# ------------------------------------------------------------------ mast, yard and the sail rolled up along it
MY = -.55
lathe(B, HO, V(0, MY, .86), Z, X, [(0, .30, .30), (.10, .30, .30), (.12, .21, .21), (.62, .20, .20)], sides=10)
tube(B, HO, [V(0, MY, .9), V(0, MY, 4.6), V(0, MY, 8.45)], [.165, .150, .095], sides=8)
for z in (1.85, 4.7):
    band(B, V(0, MY, z), Z, lerp(.170, .115, z / 9), .16)
lathe(B, BZ, V(0, MY, 8.36), Z, X, [(0, .13, .13), (.08, .15, .15), (.14, .08, .08), (.20, .10, .10), (.62, 0, 0)], sides=8)
YZ, YL = 6.75, 3.55
yy = MY - .20
tube(B, HO, [V(-YL, yy, YZ), V(-1.6, yy, YZ), V(1.6, yy, YZ), V(YL, yy, YZ)], [.055, .088, .088, .055], sides=8)
for sg in (1, -1):
    lathe(B, BZ, V(sg * YL, yy, YZ), X * sg, Y, [(0, .07, .07), (.06, .075, .075), (.10, 0, 0)], sides=6)
A.ring_bar(B, RO, V(0, MY - .08, YZ), Y, .17, .03, seg=8, sides=3)
ns, na = 18, 7                                                       # the furled sail: a fat, uneven roll with ties
mid, wide = [], []
for i in range(ns + 1):
    e = 1 - abs(2 * i / ns - 1) ** 7
    tie = i % 4 == 2
    r = (.235 + .03 * math.sin(i * 2.3) + .02 * math.sin(i * 5.1)) * (.45 + .55 * e) * (.74 if tie else 1) * (1 if tie else A.rng.uniform(.94, 1.06))
    mid.append(V(lerp(-3.05, 3.05, i / ns), yy - .02 + .02 * math.sin(i * 1.7), YZ - .30 - .05 * e))
    wide.append(r)
tube(B, CV, mid, wide, sides=na, caps=(True, True))
for i in range(2, ns, 4):
    x = lerp(-3.05, 3.05, i / ns)
    tube(B, RO, [V(x + .02 * math.cos(a), yy - .02 + .20 * math.cos(a), YZ - .22 + .34 * math.sin(a)) for a in [2 * math.pi * q / 6 for q in range(7)]], [.018] * 7, sides=3)
HD = V(0, MY, 8.25)
for sg in (1, -1):
    for x in (1.55, 3.4):                                            # lifts
        A.rope(B, HD, V(sg * x, yy, YZ + .06), .012, c="rope")
    for y in (-2.6, -1.3, .35, 1.6):                                 # shrouds, each to a block on the rail
        f = V(sg * (inner(y) - .03), y, rail_z(y) + .06)
        t = f.lerp(HD, .06)
        A.rope(B, t, HD - Z * .1, .016, c="rope")
        box(B, HO, f.lerp(HD, .035), (.07, .10, .15))
    A.rope(B, V(sg * (YL - .1), yy, YZ), V(sg * 1.45, 5.2, rail_z(5.2) + .05), .012, c="rope")          # braces
A.rope(B, HD, V(0, -7.7, rail_z(-7.7) + .05), .018, c="rope")
A.rope(B, HD, V(0, 7.55, 2.52), .018, c="rope")

# ------------------------------------------------------------------ the boarding bridge at the bow
PY = -5.95
BP = V(0, PY, DZ(PY))
tube(B, HO, [BP, BP + Z * 3.75], [.15, .11], sides=8, caps=(False, True))
lathe(B, HO, BP, Z, X, [(0, .27, .27), (.09, .27, .27), (.10, .16, .16)], sides=8)
lathe(B, BZ, BP + Z * 3.75, Z, X, [(0, .12, .12), (.06, .15, .15), (.12, .07, .07), (.22, .10, .10), (.32, 0, 0)], sides=8)
for z in (.6, 1.9, 3.3):
    lathe(B, IR, BP + Z * z, Z, X, [(0, .160 - z * .009, .160 - z * .009), (.07, .158 - z * .009, .158 - z * .009)], sides=8)
G = Part("bridge")
HG = V(0, PY - .42, DZ(PY - .4) + .10)
BL_ = 3.35
for i in range(4):                                                   # four long planks, crossed by battens
    x = (i - 1.5) * .225
    G.tone = A.rng.uniform(.88, 1.1)
    post(G, HO, HG + V(x, 0, 0), HG + V(x, 0, BL_), .215, .055, up=Y)
G.tone = 1.0
for i in range(8):
    z = .22 + i * .41
    beam(G, HO, HG + V(-.47, .045, z), HG + V(.47, .045, z), .07, .05, up=Y)
for sg in (1, -1):
    beam(G, HO, HG + V(sg * .47, .21, .35), HG + V(sg * .47, .21, BL_ - .1), .045, .05, up=Y)
    for z in (.4, 1.35, 2.3, 3.2):
        beam(G, HO, HG + V(sg * .47, .02, z), HG + V(sg * .47, .21, z), .045, .045, up=Z)
    A.ring_bar(G, IR, HG + V(sg * .30, .06, BL_ - .06), Y, .06, .014, seg=8, sides=3)
lathe(G, IR, HG + V(-.55, 0, 0), X, Y, [(0, .045, .045), (1.10, .045, .045)], sides=6, caps=(True, True))
box(G, IR, HG + V(0, -.035, BL_ - .22), (.34, .03, .24))
lathe(G, IR, HG + V(0, -.04, BL_ - .22), -Y, X, [(0, .075, .075), (.12, .055, .055), (.52, 0, 0)], sides=4)
for sg in (1, -1):
    box(B, IR, HG + V(sg * .60, 0, -.03), (.08, .14, .20))
top = HG + V(0, .06, BL_ - .06)
for sg in (1, -1):
    A.rope(B, BP + Z * 3.55, top + V(sg * .30, 0, 0), .014, c="rope")
A.rope(B, BP + V(0, .05, 3.5), V(.35, PY + 1.2, DZ(PY + 1.2) + .05), .014, c="rope")
A.coil(B, RO, V(.42, PY + 1.25, DZ(PY + 1.2) + .05), Z, .2, .035, 2, 8)
LB = V(-.62, -7.05, rail_z(-7.0) + .06)
LB.x = -(rail_w(-7.05) - .05)
lantern(B, LB, 1.05, metal="bronze")

# ------------------------------------------------------------------ the stern: a fan of five carved feathers, a curl at its foot, an awning for the captain
root = V(0, 8.42, 3.30)


def feather(P, x, ang, L, wide, curl, tone):
    m = 7
    p, a, pts = root + V(x * .25, 0, 0), math.radians(ang), []
    for i in range(m + 1):
        t = i / m
        pts.append((p.copy(), a))
        a -= curl * (t ** 1.6) * 2.2 / m
        p += V(x * .75 / m * 1.0, math.cos(a), math.sin(a)) * (L / m) if False else V(x * .75 / m, math.cos(a) * L / m, math.sin(a) * L / m)
    w = lambda t: wide * (.35 + .65 * math.sin(math.pi * min(1, t * .80 + .06)) ** .8) * (1 if t < .93 else .72)
    for i in range(m):
        (p0, a0), (p1, a1) = pts[i], pts[i + 1]
        n0, n1 = V(0, -math.sin(a0), math.cos(a0)), V(0, -math.sin(a1), math.cos(a1))
        w0, w1 = w(i / m), w((i + 1) / m)
        for sd in (1, -1):
            for f in (1, -1):
                A.uvquad(P, FE, [p0 + X * f * .062, p1 + X * f * .062, p1 + n1 * sd * w1 + X * f * .022, p0 + n0 * sd * w0 + X * f * .022], [(0, i % 2 / 2), (0, i % 2 / 2 + .5), (1, i % 2 / 2 + .5), (1, i % 2 / 2)], X * f, tone)
            quad(P, OC, [p0 + n0 * sd * w0 + X * .022, p1 + n1 * sd * w1 + X * .022, p1 + n1 * sd * w1 - X * .022, p0 + n0 * sd * w0 - X * .022], n0 * sd)
    e, ae = pts[-1]
    lathe(P, OC, e - X * .075, X, Y, [(0, 0, 0), (.001, w(1) * .8, w(1) * .8), (.149, w(1) * .8, w(1) * .8), (.15, 0, 0)], sides=8)


for x, ang, L, wide, curl, tone in ((0, 118, 2.35, .20, 1.15, 1.0), (.42, 96, 2.30, .19, 1.10, .94), (-.42, 77, 2.12, .185, 1.05, 1.05), (.72, 57, 1.86, .175, .95, .97), (-.72, 36, 1.62, .165, .90, 1.03)):
    feather(B, x, ang, L, wide, curl, tone)
for sg in (1, -1):                                                   # the curl where the rails meet the fan
    sp = [root + V(sg * (.17 + .03 * i / 14), -.02 + (.30 - .017 * i) * math.cos(.55 * i), .02 + (.30 - .017 * i) * math.sin(.55 * i)) for i in range(15)]
    tube(B, OC, sp, [.055 - .0022 * i for i in range(15)], sides=5, caps=(True, True))
lathe(B, OC, root - X * .20, X, Y, [(0, 0, 0), (.001, .16, .16), (.399, .16, .16), (.40, 0, 0)], sides=10)
# awning
A0, A1, AX = 5.25, 7.15, .98
tz = lambda y: DZ(6.0) + 1.95 + .06 * (y - A0)
for sg in (1, -1):
    for y in (A0 + .05, A1 - .05):
        x = min(AX, rail_w(y) - .06)
        tube(B, HO, [V(sg * x, y, rail_z(y) - .05), V(sg * x, y, tz(y) + .08)], [.045, .038], sides=6)
        lathe(B, BZ, V(sg * x, y, tz(y) + .08), Z, X, [(0, .04, .04), (.05, .06, .06), (.12, 0, 0)], sides=6)
ridge = lambda t: V(0, lerp(A0 - .15, A1 + .15, t), tz(lerp(A0, A1, t)) + .52 - .10 * math.sin(math.pi * t))
eave = lambda t, sg: (lambda y: V(sg * (lerp(1.12, .92, t)), y, tz(y) - .02 - .10 * math.sin(math.pi * t)))(lerp(A0 - .15, A1 + .15, t))
for sg in (1, -1):
    for i in range(6):
        t0, t1 = i / 6, (i + 1) / 6
        for q in range(2):
            f = lambda t, k: ridge(t).lerp(eave(t, sg), k) - Z * .09 * math.sin(math.pi * k)
            p = [f(t0, q / 2), f(t1, q / 2), f(t1, q / 2 + .5), f(t0, q / 2 + .5)]
            quad(B, CV, p, V(sg * .5, 0, 1))
            quad(B, CV, [v - Z * .012 for v in p], V(-sg * .5, 0, -1))
        a, b = eave(t0, sg), eave(t1, sg)
        quad(B, RU, [a, b, b - Z * .13, (a + b) / 2 - Z * .19, a - Z * .13], (sg, 0, 0))
        quad(B, RU, [v - X * sg * .012 for v in (a, b, b - Z * .13, (a + b) / 2 - Z * .19, a - Z * .13)], (-sg, 0, 0))
tube(B, HO, [ridge(0) - Y * .08 - Z * .03, ridge(.5) + Z * .02, ridge(1) + Y * .08 - Z * .03], [.034] * 3, sides=6, caps=(True, True))
for t in (.10, .90):
    r = ridge(t)
    tube(B, HO, [V(-.95, r.y, tz(r.y) + .02), V(.95, r.y, tz(r.y) + .02)], [.028] * 2, sides=5)
    tube(B, HO, [V(0, r.y, tz(r.y)), r], [.028] * 2, sides=5)
box(B, HO, (0, 6.75, DZ(6.75) + .30), (.62, .50, .09))                # the captain's chair
box(B, RU, (0, 6.75, DZ(6.75) + .37), (.54, .44, .06))
box(B, HO, (0, 7.00, DZ(6.75) + .66), (.62, .07, .80))
for sx in (1, -1):
    for y in (6.55, 6.95):
        box(B, HO, (sx * .26, y, DZ(6.75) + .12), (.07, .07, .34))
LS = V(-(min(AX, rail_w(A0) - .06)) , A0 - .20, tz(A0) - .40)
tube(B, IR, [V(LS.x, A0 + .05, tz(A0) + .02), V(LS.x, LS.y, tz(A0) + .04), V(LS.x, LS.y, tz(A0) - .06)], [.018] * 3, sides=4)
lantern(B, LS, .92, metal="bronze")
# the drum that gives the beat
DR = V(0, 3.75, DZ(3.7))
lathe(B, RU, DR, Z, X, [(0, .30, .30), (.18, .36, .36), (.52, .34, .34)], sides=10)
lathe(B, CAT["sack"], DR + Z * .52, Z, X, [(0, .355, .355), (.03, .345, .345), (.035, 0, 0)], sides=10)
for z, r in ((.03, .325), (.47, .36)):
    lathe(B, HO, DR + Z * z, Z, X, [(0, r, r), (.05, r, r)], sides=10)
for k in range(6):
    a = 2 * math.pi * k / 6
    b = a + math.pi / 6
    for q, r in ((a, b), (b, a + math.pi / 3)):
        z0, z1 = (.07, .48) if q == a else (.48, .07)
        tube(B, RO, [DR + V(.350 * math.cos(q), .350 * math.sin(q), z0), DR + V(.350 * math.cos(r), .350 * math.sin(r), z1)], [.012] * 2, sides=3)
for y in (-3.4, 2.2):                                               # gratings that let air down to the benches
    box(B, HO, (0, y, .94), (1.5, 1.1, .10), skip=(0,))
    box(B, DK, (0, y, .955), (1.32, .92, .08), skip=(0,))
    for i in range(3):
        beam(B, HO, V(-.66, y + (i - 1) * .23, 1.0), V(.66, y + (i - 1) * .23, 1.0), .05, .03, ends=False)
    for i in range(5):
        beam(B, HO, V((i - 2) * .22, y - .46, 1.008), V((i - 2) * .22, y + .46, 1.008), .05, .03, ends=False)

# ------------------------------------------------------------------ steering oars
steer, SP = {}, V(1.62, 6.45, 1.98)
for sg, side in ((1, "left"), (-1, "right")):
    P = Part("steer-" + side)
    a, b = V(sg * 1.40, 5.95, 2.78), V(sg * 1.98, 7.78, -.86)
    d = (b - a).normalized()
    L = (b - a).length
    tube(P, OA, [a, a + d * 1.0, a + d * (L - 1.35), a + d * (L - .2)], [.045, .062, .058, .035], sides=6, caps=(True, True))
    n = d.cross(X * sg).normalized()
    pr = [(1.55, .06), (1.25, .17), (.55, .235), (.12, .20), (0, .10)]
    for f in (1, -1):
        for (q0, w0), (q1, w1) in zip(pr, pr[1:]):
            p0, p1 = a + d * (L - q0), a + d * (L - q1)
            for s0, s1 in ((-1, 0), (0, 1)):
                t = lambda s: X * f * (.045 if s == 0 else .012)
                quad(P, OA, [p0 + n * s0 * w0 + t(s0), p1 + n * s0 * w1 + t(s0), p1 + n * s1 * w1 + t(s1), p0 + n * s1 * w0 + t(s1)], X * f)
    tube(P, HO, [a + d * .12, a + d * .12 - X * sg * .42 + Z * .02], [.032, .028], sides=5, caps=(True, True))
    steer["steer-" + side] = (P, (sg * SP.x, SP.y, SP.z))
    c = a + d * ((SP.z - a.z) / d.z)
    beam(B, HO, V(sg * (rail_w(6.45) - .15), 6.45, 1.80), V(sg * 1.74, 6.45, 1.86), .12, .12)
    band(B, c + d * .12, d, .080, .18)

# ------------------------------------------------------------------ cargo amidships
z = .92
CG = stow("cargo", [("b", (-.75, .75, z + .30), (.85, .80, .60), .05), ("s", (.15, .85, z + .24), (.72, .80, .48), 1.4), ("s", (.95, .75, z + .24), (.62, .74, .48), .1), ("s", (-.72, 1.55, z + .24), (.80, .66, .48), .2),
                    ("s", (.55, 1.50, z + .22), (.72, .60, .44), -.3), ("s", (-.55, -1.80, z + .25), (.80, .70, .50), -.2), ("s", (.40, -1.80, z + .24), (.84, .70, .48), .1)])

# ------------------------------------------------------------------ the far copy
F = Part("concordia-far")
FH = Hull([-8.35, -7.5, -5.7, -2.4, 2.4, 5.6, 7.3, 8.5], girth)
FH.strip(F, 0, 1, OC, 1, .02, tile=(30, 1))
FH.strip(F, 1, 2, RU, 1, .01, tile=(30, 1))
FH.strip(F, 2, 4, TA, 1, tile=(30, 3))
FH.strip(F, 4, 6, TA, 1, 0, .88, tile=(30, 3))
deck(F, DE, rail_w, DZ, -8.0, 8.0, 4.4, 4.0)
A.bent(F, HO, [V(0, 6.75, -.46), V(0, 7.98, 1.08), V(0, 8.62, 3.0), V(0, 8.7, 3.6)], .14, .17, X)
A.bent(F, OC, [V(0, -8.4, .5), V(0, -8.46, 1.9), V(0, -8.9, 2.5), V(0, -9.1, 2.2)], .17, .22, X)
A.prism(F, GR, [V(-.3, -8.1, .06), V(.3, -8.1, .06), V(.3, -9.98, .06), V(-.3, -9.98, .06)], Z * .5)
for sg in (1, -1):
    for i in range(11):
        y = -5.0 + i
        quad(F, SH, [V(sg * (rail_w(y) + .12), y - .22, rail_z(y) - .30), V(sg * (rail_w(y) + .12), y + .22, rail_z(y) - .30), V(sg * (rail_w(y) + .08), y + .22, rail_z(y) + .50), V(sg * (rail_w(y) + .08), y - .22, rail_z(y) + .50)], X * sg)
        quad(F, LE, [V(sg * (rail_w(y) + .06), y - .22, rail_z(y)), V(sg * (rail_w(y) + .06), y + .22, rail_z(y)), V(sg * (rail_w(y) + .06), y + .22, rail_z(y) + .5), V(sg * (rail_w(y) + .06), y - .22, rail_z(y) + .5)], -X * sg)
    for z, tip, dz, step in BANK:
        for i in range(7):
            y = (i - 3) * GAP * 2 + step
            a, b = V(sg * 1.95, y, z), V(sg * tip, y, dz)
            for f in (1, -1):
                quad(F, OA, [a + Z * .04 + Y * .01 * f, b + Z * .14 + Y * .01 * f, b - Z * .10 + Y * .01 * f, a - Z * .04 + Y * .01 * f], Y * f)
            quad(F, OA, [a + Y * .05, b + Y * .10, b - Y * .10, a - Y * .05], Z)
    beam(F, OA, V(sg * 1.4, 5.95, 2.78), V(sg * 1.98, 7.78, -.86), .10, .22)
beam(F, HO, V(0, MY, .9), V(0, MY, 8.6), .24, .24)
beam(F, HO, V(-YL, yy, YZ), V(YL, yy, YZ), .14, .14)
beam(F, CV, V(-3.0, yy, YZ - .30), V(3.0, yy, YZ - .30), .42, .44)
beam(F, HO, HG + Z * .05, HG + Z * BL_, .10, .92, up=X)
beam(F, HO, BP, BP + Z * 3.9, .22, .22)
for x, ang, L in ((0, 100, 2.3), (.4, 72, 2.1), (-.4, 45, 1.8), (.1, 20, 1.6)):
    d = V(x * .3, math.cos(math.radians(ang)), math.sin(math.radians(ang)))
    n = V(0, -d.z, d.y)
    for f in (1, -1):
        quad(F, FE, [root + X * f * .04, root + d * L * .6 + n * .18 + X * (f * .04 + x * .6), root + d * L + V(x * .3, .25, -.1), root + d * L * .6 - n * .18 + X * (f * .04 + x * .6)], X * f)
for sg in (1, -1):
    for l, m in ((0, 1), (-.02, -1)):
        quad(F, CV, [ridge(0) + Z * l, ridge(1) + Z * l, eave(1, sg) + Z * l, eave(0, sg) + Z * l], V(sg * .5, 0, 1) * m)
    for y in (A0, A1):
        beam(F, HO, V(sg * .85, y, rail_z(y) - .1), V(sg * .85, y, tz(y)), .08, .08)

pieces = {"concordia": (B, (0, 0, 0)), **oars, **steer, "bridge": (G, tuple(HG)), "cargo": (CG, (0, 0, .92))}
empties = {"helm": (0, 6.1, DZ(6.1)), "drum": tuple(DR + Z * .55), "lantern-bow": tuple(LB + Z * .27), "lantern-stern": tuple(LS + Z * .24), "gangway": (2.0, 5.3, rail_z(5.3)),
           "bow": (0, -8.4, 1.95), "stern": (0, 8.6, 3.5)}
sys.exit(0 if S.end(CFG, pieces, empties, F) else 1)
