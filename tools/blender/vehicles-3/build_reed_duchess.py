"""The Reed Duchess, the paddle steamer (VEH-25, proposed), from docs/art/sheets/reed-duchess.md: slate-blue river boat, two big side wheels, a tall black funnel.

    python tools/blender/vehicles-3/build_reed_duchess.py               # writes staged/reed-duchess.glb and checks it

Pieces that move: `paddle-left` (port, +X) and `paddle-right` turn about X, each on its own; `rudder` turns about Z. `cargo-half` is shown in place of `cargo-full`; hide both for
an empty boat. `reed-duchess-far` is the far copy.
"""
import math
import sys

from boat_kit import A, CAT, Hull, Part, S, V, Vector, X, Y, Z, beam, box, cask, curve, deck, lantern, lathe, lerp, panel, post, quad, stow, sweep, tube


def tex_stripes(h, w, inset):
    """Awning cloth: two broad stripes a tile, cream and rust, woven."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    a = np.clip(A._swatch("canvas", h, w, .8), .7, 1.25)[..., None]
    red = ((u % 1.0) >= .5)[..., None]
    return a * np.where(red, np.array((.62, .30, .22)) / np.array((.92, .84, .69)), 1.0)


CFG = {
    "id": "reed-duchess", "seed": 25,
    "materials": {
        "slate": (A.tex_grain(1.3, 31, .12), "#4a5a72", 1.0, 256),
        "cream": (A.tex_boards(6, .022, 7, False, .04, .55, .7), "#fff0cc", 1.0, 128),
        "strake": (A.tex_grain(.9, 6, .05), "#f7e8c4", 1.0, 128),
        "deck": (A.tex_boards(6, .025, 14, True), "#a5845a", 1.0, 128),
        "honey": (A.tex_grain(1.4, 12, .10), "#a8763f", 1.0, 128),
        "rust": ("iron", "#a44b39", .9, 128),
        "ochre": (A.tex_grain(1.0, 17, .06), "#c4892f", 1.0, 128),
        "iron": ("iron", "#45423f", .6, 64),
        "brass": ("iron", "#d2a545", .4, 64),
        "copper": ("iron", "#b56a3a", .4, 64),
        "awning": (tex_stripes, "#ead6b0", 1.0, 64),
        "crate": (A.tex_boards(3, .03, 5, True), "#a9824f", .55, 64),
        "barrel": (A.tex_boards(4, .03, 8, False), "#7f5b36", .5, 64),
        "sack": ("canvas", "#bda273", .7, 64),
        "rope": (A.C.tex_rope, "#6d5a42", .35, 64),
        "glass": (A.tex_glass, "#8fb0bd", .5, 64),
        "dark": (None, "#1d1a18", .5, 64),
        "glow": (A.tex_glass, "#f0cf8a", .3, 64),
    },
    "glow": ("glow",), "stain": {"slate": (.18, 1.5), "cream": (.07, 1.6), "deck": (.20, 1.3), "rust": (.14, 1.1), "ochre": (.12, 1.4), "strake": (.10, 1.6)},
    "floor": .5, "tris": 13000, "mb": 1.25, "instead": ("cargo-half",), "moving_out": ("cargo-half", "rudder"),
    "sizes": [("stem to stern, lantern and all", "hi.y - lo.y", 14.3, .15), ("across the paddle walkways", "hi.x - lo.x", 6.4, .1), ("funnel top above the bottom", "hi.z + .8", 6.6, .06),
              ("lowest board under water", "b['paddle-left'][0].z", -.60, .02), ("paddle wheel", "b['paddle-left'][1].z - b['paddle-left'][0].z", 3.4, .04)],
}
A.begin(CFG)
c = lambda n: CAT[n]
SL, CR, ST, DE, HO, RU, OC, IR, BR, CO, AW, GL, DK, GW, RO = (CAT[n] for n in ("slate", "cream", "strake", "deck", "honey", "rust", "ochre", "iron", "brass", "copper", "awning", "glass", "dark", "glow", "rope"))
B = Part("reed-duchess")

# ------------------------------------------------------------------ the hull: broad and shallow, a sharp raked stem, a rounded stern
rail_z = lambda y: curve([(-7.0, 1.58), (-5.4, 1.30), (-3.2, 1.08), (-1, 1.0), (2, 1.0), (4.6, 1.10), (6.2, 1.24), (7.0, 1.34)], y)
rail_w = lambda y: curve([(-7.0, .07), (-6.4, .55), (-5.5, 1.02), (-4.2, 1.42), (-2.6, 1.66), (-.8, 1.70), (2.4, 1.70), (4.4, 1.58), (5.8, 1.22), (6.6, .74), (7.0, .34)], y)
low_z = lambda y: curve([(-7.0, 1.30), (-6.85, .72), (-6.65, .05), (-6.45, -.40), (-6.1, -.66), (-5.4, -.78), (-4, -.80), (3.6, -.80), (5.0, -.62), (6.0, -.12), (6.6, .42), (7.0, .98)], y)


def girth(y):
    top, w, low = rail_z(y), rail_w(y), low_z(y)
    a = min(1, max(0, (y + 7.0) / 4.8)) ** .8 * min(1, max(0, (7.0 - y) / 4.0)) ** .6     # 0 at the ends (a V), 1 amidships (a box with round corners)
    h = top - low
    k = min(1.0, .19 / h * 1.0)
    rows = [(1.0, 0.0), (lerp(.97, .985, a), k), (lerp(.80, .975, a), .44), (lerp(.56, .93, a), .70), (lerp(.30, .72, a), .90), (.02, 1.0)]
    return [(max(.05, w * f), top - h * d) for f, d in rows]


YS = [-7.0, -6.75, -6.4, -5.9, -5.2, -4.2, -3.0, -1.4, .4, 2.2, 3.6, 4.7, 5.6, 6.3, 6.75, 7.0]
H = Hull(YS, girth)
H.strip(B, 0, 1, ST, 1, .020)
H.strip(B, 1, 2, SL, 2)
H.strip(B, 2, 3, SL, 2, 0, .97)
H.strip(B, 3, 4, SL, 1, 0, .92)
H.strip(B, 4, 5, SL, 1, 0, .86)
for sg in (1, -1):
    tube(B, HO, [H.pt(i, 1, sg, .014) for i in range(len(YS))], [.026] * len(YS), sides=4)
DZ = lambda y: rail_z(y) - .42
inner = lambda y: max(.02, rail_w(y) - .08)
for sg in (1, -1):                                                 # the bulwark's inside, and a slate rail cap
    for i in range(1, len(YS) - 1):
        a, b = YS[i], YS[i + 1]
        panel(B, SL, V(sg * inner(a), a, DZ(a)), V(sg * inner(b), b, DZ(b)), V(sg * inner(b), b, rail_z(b)), V(sg * inner(a), a, rail_z(a)), (2.4, .5), (-sg, 0, .1), off=i * .4)
    A.bent(B, HO, [V(sg * max(.03, rail_w(y) - .03), y, rail_z(y) + .02) for y in YS], .055, .15, Z, skip=(1,))
a = H.pt(len(YS) - 1, 0, 1)
box(B, HO, (0, 6.985, rail_z(7.0) + .02), (.70, .13, .055))
quad(B, SL, [H.pt(-1 % len(YS), 0, 1), H.pt(-1 % len(YS), 0, -1), H.pt(-1 % len(YS), 4, -1), H.pt(-1 % len(YS), 4, 1)], Y)
deck(B, DE, inner, DZ, -6.7, 6.95)
# keel, stem, deadwood and stern post: honey timber
stem = [V(0, y - .04, z) for y, z in ((-6.05, -.80), (-6.42, -.56), (-6.64, -.12), (-6.82, .48), (-6.95, 1.10), (-7.02, 1.70))]
A.bent(B, HO, stem, .13, .17, X)
A.bent(B, HO, [V(0, -6.05, -.80), V(0, -5.2, -.86), V(0, 6.86, -.86)], .10, .14, X)
post(B, HO, V(0, 6.80, -.90), V(0, 7.06, 1.42), .13, .16, up=Y)
for sg in (1, -1):
    lo = [(3.2, -.80), (4.4, -.72), (5.4, -.46), (6.1, -.05), (6.6, .40), (6.92, .86)]
    for (y0, z0), (y1, z1) in zip(lo, lo[1:]):
        quad(B, SL, [V(sg * .05, y0, -.84), V(sg * .05, min(y1, 6.86), -.84), V(sg * .05, y1, z1 + .10), V(sg * .05, y0, z0 + .10)], (sg, 0, 0))

# ------------------------------------------------------------------ paddle boxes and the wheels in them
PY, PZ, PR, X0, X1 = .40, 1.10, 1.86, 1.72, 3.00
WR, WC, WW = 1.70, 2.36, 1.0


def paddle_box(P, sg, seg=18, slots=True):
    at = lambda r, a, x: V(sg * x, PY - r * math.cos(a), PZ + r * math.sin(a))
    for k in range(seg):                                             # the curved roof of red plates, a seam every third
        a0, a1 = math.pi * k / seg, math.pi * (k + 1) / seg
        P.tone = 1 + .04 * ((k // 3) % 2)
        for x0, x1 in ((X0, (X0 + X1) / 2), ((X0 + X1) / 2, X1)):
            A.uvquad(P, RU, [at(PR, a0, x0), at(PR, a1, x0), at(PR, a1, x1), at(PR, a0, x1)], [(0, 0), (.33, 0), (.33, 1), (0, 1)], at(1, (a0 + a1) / 2, 0) - V(0, PY, PZ))
        P.tone = 1.0
        if slots:
            for x in (X0 + .05, X1 - .05):                          # riveted edge bands
                m0, m1 = at(PR + .012, a0, x), at(PR + .012, a1, x)
                A.uvquad(P, RU, [m0 - X * .06, m1 - X * .06, m1 + X * .06, m0 + X * .06], [(0, 0), (1, 0), (1, .3), (0, .3)], at(1, (a0 + a1) / 2, 0) - V(0, PY, PZ), .86)
                if k % 2:
                    A.rivet(P, IR, at(PR + .012, (a0 + a1) / 2, x), at(1, (a0 + a1) / 2, 0) - V(0, PY, PZ), .045, .02)
    out = V(sg, 0, 0)
    if not slots:
        for x in (X0, X1):
            for k in range(seg):
                quad(P, RU, [at(0, 0, x), at(PR, math.pi * k / seg, x), at(PR, math.pi * (k + 1) / seg, x)], out * (1 if x == X1 else -1))
        return
    # the outer face: nine slots like a fan, cut right through, so the wheel shows
    n, tone = 9, .97
    prof = [(.70, 0), (.74, .026), (.86, .040), (1.30, .056), (1.42, .040), (1.48, 0)]
    f = lambda pts, nn=out, t=tone, cat=RU: A.uvquad(P, cat, pts, [(.5 + (p.y - PY) / 4, (p.z - PZ) / 2) for p in pts], nn, t)
    for k in range(n):
        c0, h = math.pi * (k + .5) / n, math.pi / n / 2
        for sd in (1, -1):
            for (r0, w0), (r1, w1) in zip(prof, prof[1:]):
                f([at(r0, c0 + sd * h, X1), at(r1, c0 + sd * h, X1), at(r1, c0 + sd * w1, X1), at(r0, c0 + sd * w0, X1)][: 4])
                quad(P, IR, [at(r0, c0 + sd * w0, X1), at(r1, c0 + sd * w1, X1), at(r1, c0 + sd * w1, X1 - .05), at(r0, c0 + sd * w0, X1 - .05)], at(1, c0 - sd * .9, 0) - at(0, 0, 0))
            m = (1.48, c0), (1.48, c0 + sd * h)
            f([at(*m[0], X1), at(*m[1], X1), at(PR, c0 + sd * h, X1), at(PR, c0, X1)])
            f([at(.70, c0, X1), at(.70, c0 + sd * h, X1), at(.0, c0, X1)])
        A.rivet(P, IR, at(1.66, c0, X1), out, .05, .022)
        pass
    A.ring_bar(P, RU, at(0, 0, X1 - .005), X, PR - .02, .045, seg=seg, sides=4, arc=(0, math.pi)) if False else None
    for k in range(seg):                                             # a raised rim round the face
        a0, a1 = math.pi * k / seg, math.pi * (k + 1) / seg
        beam(P, RU, at(PR - .035, a0, X1 + .012), at(PR - .035, a1, X1 + .012), .07, .035, up=X, ends=False)
    lathe(P, IR, at(0, 0, X1 - .02), out, Y, [(0, .24, .24), (.05, .24, .24), (.07, .15, .15), (.16, .13, .13), (.18, .07, .07), (.19, 0, 0)], sides=12)      # the bearing's cover
    for k in range(4):
        t = math.pi * (k + .5) / 4
        A.rivet(P, BR, at(.195, t, X1 + .03), out, .045, .022)
    for k in range(6):                                               # the inner face, seen from the deck
        a0, a1 = math.pi * k / 6, math.pi * (k + 1) / 6
        quad(P, RU, [at(0, 0, X0), at(PR * .985, a0, X0), at(PR, a1, X0)], -out)
    beam(P, RU, at(PR, 0, X1 - .02), at(PR, math.pi, X1 - .02), .05, .10, up=Z)
    # the walkway round its foot, on brackets from the hull
    wz = PZ - .07
    for e in (1, -1):
        y0, y1, y2 = PY + e * 1.90, PY + e * 2.30, PY + e * 2.95
        hull = lambda y: rail_w(y) - .02
        q = [V(sg * hull(y0), y0, wz), V(sg * (X1 + .20), y0, wz), V(sg * (X1 + .20), y1 - e * .10, wz), V(sg * (X1 - .10), y1 + e * .1, wz), V(sg * hull(y2), y2, wz)]
        A.poly(P, DE, [p + Z * .035 for p in q], Z)
        A.poly(P, SL, [p - Z * .035 for p in q], -Z)
        for p0, p1 in zip(q[1:], q[2:]):
            beam(P, HO, p0, p1, .05, .12, up=Z)
        beam(P, IR, V(sg * (rail_w(y0) * .97), y0 + e * .06, .25), V(sg * (X1 + .05), y0 + e * .06, wz - .04), .06, .08, up=Z)
    box(P, DE, (sg * (X1 + .10), PY, wz), (.20, 3.80, .07))
    beam(P, HO, V(sg * (X1 + .20), PY - 1.9, wz), V(sg * (X1 + .20), PY + 1.9, wz), .05, .12)


NB = 14
SKEW = math.radians(17)                                            # the boards stand a little across the wheel, so they slide into the water and show their faces


def paddle(name, sg, phase):
    """A paddle wheel about X: two iron rims a side braced by fourteen spokes, fourteen honey boards bolted across them."""
    P = Part(name)
    o = V(sg * WC, PY, PZ)

    def ring(x, r, ha, hb, n):
        pts, axes = [], []
        for i in range(n):
            t = 2 * math.pi * i / n + phase
            d = V(0, math.cos(t), math.sin(t))
            pts.append(o + X * x + d * r)
            axes.append((X, d))
        sweep(P, IR, pts, axes, ha, hb, closed=True)
    for x in (-.36, .36):
        ring(x, 1.36, .025, .035, 28)
        ring(x, .86, .020, .025, 14)
        lathe(P, IR, o + X * (x - .06), X, Y, [(0, .20, .20), (.12, .20, .20)], sides=10, caps=(True, True))
        for k in range(NB):
            t = 2 * math.pi * k / NB + phase
            d = V(0, math.cos(t), math.sin(t))
            beam(P, IR, o + X * x + d * .17, o + X * x + d * 1.50, .035, .055, up=X, ends=False)
    lathe(P, IR, V(sg * 1.60 if sg > 0 else -2.98, PY, PZ), X, Y, [(0, .085, .085), (1.38, .085, .085)], sides=8)
    for k in range(NB):
        t = 2 * math.pi * k / NB + phase
        d, s = V(0, math.cos(t), math.sin(t)), V(0, -math.sin(t), math.cos(t))
        P.tone = A.rng.uniform(.86, 1.10)
        for r, w in ((1.36, .20), (1.58, .235)):                    # two planks to a board
            m = o + d * r + s * .045
            e, g = X * math.cos(SKEW) - s * math.sin(SKEW) * sg, s * math.cos(SKEW) + X * math.sin(SKEW) * sg
            q = A.Matrix(((e.x, d.x, g.x), (e.y, d.y, g.y), (e.z, d.z, g.z)))
            box(P, HO, m, (WW, w, .045), q)
        P.tone = 1.0
    return P, tuple(o)


for sg in (1, -1):
    paddle_box(B, sg)
PL, OL = paddle("paddle-left", 1, 0.0)
PRt, OR = paddle("paddle-right", -1, math.pi / 14)

# ------------------------------------------------------------------ the cabin: cream boards, small-paned windows, an ochre roof; its front end is the wheelhouse
CX, C0, C1, CZ = 1.12, -1.95, 2.35, 3.95
foot = lambda y: DZ(y) - .02
plan = [(CX, C0 + .62), (CX, C1), (-CX, C1), (-CX, C0 + .62), (-.56, C0), (.56, C0)]


def window(p, n, w=.50, h=.62):
    """A sash window on a wall: frame, four panes. p its middle on the wall, n the way it looks."""
    n = Vector(n).normalized()
    s = Z.cross(n)
    A.uvquad(B, GL, [p + n * .012 + s * a * w / 2 + Z * b * h / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 0), (1, 0), (1, 1), (0, 1)], n)
    for a in (-1, 1):
        beam(B, ST, p + n * .02 + s * a * w / 2 - Z * (h / 2 + .035), p + n * .02 + s * a * w / 2 + Z * (h / 2 + .035), .07, .05, up=n, ends=False)
        beam(B, ST, p + n * .02 + Z * a * h / 2 - s * w / 2, p + n * .02 + Z * a * h / 2 + s * w / 2, .07, .05, up=n, ends=False)
    beam(B, ST, p + n * .02 - Z * h / 2, p + n * .02 + Z * h / 2, .028, .03, up=n, ends=False)
    beam(B, ST, p + n * .02 - s * w / 2, p + n * .02 + s * w / 2, .028, .03, up=n, ends=False)
    beam(B, ST, p + n * .045 - s * (w / 2 + .07) - Z * (h / 2 + .055), p + n * .045 + s * (w / 2 + .07) - Z * (h / 2 + .055), .05, .10, up=n)


off = 0.0
for (x0, y0), (x1, y1) in zip(plan, plan[1:] + plan[:1]):
    p, q = V(x0, y0, 0), V(x1, y1, 0)
    n = V(y1 - y0, x0 - x1, 0).normalized()
    if n.dot((p + q) / 2 - V(0, .2, 0)) < 0:
        n = -n
    L = (q - p).length
    panel(B, CR, p + Z * foot(y0), q + Z * foot(y1), q + Z * CZ, p + Z * CZ, (1.1, 3.4), n, off=off)
    off += L
    beam(B, ST, p + n * .012 + Z * foot(y0), p + n * .012 + Z * CZ, .10, .06, up=n, ends=False)
    beam(B, HO, p + n * .02 + Z * (foot(y0) + .08), q + n * .02 + Z * (foot(y1) + .08), .05, .16, up=Z, ends=False)
    beam(B, ST, p + n * .02 + Z * 2.70, q + n * .02 + Z * 2.70, .05, .07, up=Z, ends=False)
for sg in (1, -1):
    for y in (-.92, .05, .98, 1.88):
        window(V(sg * CX, y, 3.28), (sg, 0, 0))
    d = V(sg * .62, -.56, 0)
    window(V(sg * (CX + .56) / 2, C0 + .31, 3.28), d, .44)
window(V(0, C0, 3.28), -Y, .62)
# the door in the after wall
box(B, HO, (0, C1 + .015, foot(C1) + .98), (.78, .05, 1.96))
for sx in (1, -1):
    for z, h in ((.50, .70), (1.38, .78)):
        box(B, OC, (sx * .17, C1 + .043, foot(C1) + z), (.27, .02, h))
    box(B, ST, (sx * .43, C1 + .03, foot(C1) + .99), (.08, .07, 1.98))
box(B, ST, (0, C1 + .03, foot(C1) + 2.0), (.98, .08, .09))
lathe(B, BR, V(.30, C1 + .045, foot(C1) + 1.0), Y, X, [(0, .015, .015), (.03, .035, .035), (.06, .03, .03), (.07, 0, 0)], sides=6)
# roof: two ochre steps, a little crown
grow = lambda g: [(x + (g if x > 0 else -g) * (1 if abs(x) > 1 else .75), y + (g if y > 1 else -g * (1 if abs(x) < 1 else .4))) for x, y in plan]
for g, z0, z1, t in ((.20, CZ - .02, CZ + .10, 1.0), (.05, CZ + .10, CZ + .21, 1.06)):
    o = grow(g)
    B.tone = t
    for (x0, y0), (x1, y1) in zip(o, o[1:] + o[:1]):
        panel(B, OC, V(x0, y0, z0), V(x1, y1, z0), V(x1, y1, z1), V(x0, y0, z1), (2.0, .4), V((x0 + x1) / 2, (y0 + y1) / 2 - .2, 0))
    A.poly(B, OC, [V(x, y, z0) for x, y in o], -Z) if g > .1 else None
    for sg in (1, -1):
        half = [(max(0, sg * x) * sg, y) for x, y in o]
        inn = [(x * .55, .2 + (y - .2) * .9) for x, y in o]
    if g > .1:
        A.poly(B, OC, [V(x, y, z1) for x, y in o], Z)
    else:
        inn = [(x * .62, .2 + (y - .2) * .86) for x, y in o]
        for k in range(len(o)):
            j = (k + 1) % len(o)
            panel(B, OC, V(*o[k], z1), V(*o[j], z1), V(*inn[j], z1 + .07), V(*inn[k], z1 + .07), (2.0, .5), Z)
        A.poly(B, OC, [V(x, y, z1 + .07) for x, y in inn], Z)
B.tone = 1.0

# ------------------------------------------------------------------ funnel, whistle, lanterns
FP = V(0, -2.42, DZ(-2.42))
FT = 5.80
r = .27
lathe(B, IR, FP, Z, X, [(0, .44, .44), (.10, .44, .44), (.12, .33, .33), (.34, .31, .31), (.36, r, r), (FT - FP.z - .34, r * .96, r * .96), (FT - FP.z - .12, r * 1.02, r * 1.02), (FT - FP.z - .02, r * 1.38, r * 1.38), (FT - FP.z, r * 1.38, r * 1.38),
                            (FT - FP.z, r * 1.12, r * 1.12), (FT - FP.z - .30, r * .86, r * .86)], sides=16)
lathe(B, DK, FP + Z * (FT - FP.z - .30), Z, X, [(0, r * .86, r * .86), (.001, 0, 0)], sides=16)
for z in (3.35, 5.18):
    lathe(B, CO, FP + Z * (z - FP.z), Z, X, [(0, r * .97, r * .97), (0, r + .030, r + .030), (.10, r + .030, r + .030), (.10, r * .97, r * .97)], sides=16)
for sg in (1, -1):                                                # two iron stays to the wheelhouse roof
    A.rope(B, V(sg * .24, FP.y + .1, 4.9), V(sg * .95, C0 + .75, CZ + .14), .014, c="iron")
WH = V(.62, C0 + .55, CZ + .24)
k = 1.25
lathe(B, BR, WH, Z, X, [(z * k, q * k, q * k) for z, q in ((0, .10), (.03, .10), (.05, .045), (.14, .045), (.16, .11), (.24, .125), (.32, .10), (.36, .045), (.40, .07), (.44, .045), (.50, 0))], sides=10)
tube(B, BR, [WH + V(.10, 0, .26) * k, WH + V(.20, 0, .27) * k, WH + V(.21, 0, .16) * k], [.018 * k] * 3, sides=5, caps=(False, True))
tube(B, HO, [V(0, -6.62, rail_z(-6.62) - .3), V(0, -6.66, rail_z(-6.6) + .10)], [.05, .05], sides=6, caps=(False, True))
LB = V(0, -6.66, rail_z(-6.6) + .10)
lantern(B, LB, 1.0)

# ------------------------------------------------------------------ the stern: a striped awning on iron posts, and a rail
A0, A1 = C1 + .02, 6.45
az = lambda y: curve([(A0, 3.02), (A0 + 1.3, 2.90), (A0 + 2.7, 2.98), (A1, 3.22)], y)
aw = lambda y: curve([(A0, 1.42), (4.4, 1.48), (5.6, 1.34), (A1, 1.05)], y)
crown = lambda x, w: .20 * (1 - (x / w) ** 2)
nu, nv = 8, 12
P3 = lambda i, j: (lambda y: (lambda w: V(lerp(-w, w, i / nu), y, az(y) + crown(lerp(-w, w, i / nu), w) + .02 * math.sin(j * 1.7 + i)))(aw(y)))(lerp(A0, A1, j / nv))
for j in range(nv):
    for i in range(nu):
        A.uvquad(B, AW, [P3(i, j), P3(i + 1, j), P3(i + 1, j + 1), P3(i, j + 1)], [(j % 2 * .5, i / nu), (j % 2 * .5, (i + 1) / nu), (j % 2 * .5 + .5, (i + 1) / nu), (j % 2 * .5 + .5, i / nu)], Z)
for i in (0, nu):                                               # the valance: a scallop to every stripe
    sg = 1 if i else -1
    for j in range(nv):
        a, b = P3(i, j), P3(i, j + 1)
        u = j % 2 * .5
        m = (a + b) / 2
        A.uvquad(B, AW, [a, b, b - Z * .13, m - Z * .20, a - Z * .13], [(u, 1), (u + .5, 1), (u + .5, .4), (u + .25, .1), (u, .4)], X * sg)
for i in range(nu):
    a, b = P3(i, nv), P3(i + 1, nv)
    u = i % 2 * .5
    m = (a + b) / 2
    A.uvquad(B, AW, [a, b, b - Z * .13, m - Z * .20, a - Z * .13], [(u, 1), (u + .5, 1), (u + .5, .4), (u + .25, .1), (u, .4)], Y)
px = lambda y: rail_w(y) - .10
posts = [3.05, 4.15, 5.25, 6.20]
for sg in (1, -1):
    for y in posts:
        x = min(px(y), aw(y) - .06)
        tube(B, IR, [V(sg * px(y), y, rail_z(y)), V(sg * x, y, az(y) + .02)], [.028, .024], sides=5)
        lathe(B, BR, V(sg * x, y, az(y) + .02), Z, X, [(0, .02, .02), (.05, .04, .04), (.09, .028, .028), (.12, 0, 0)], sides=6)
    for dz in (.28, .56):
        tube(B, IR, [V(sg * px(y), y, rail_z(y) + dz) for y in (2.75, 3.6, 4.6, 5.5, 6.2)] + [V(sg * .52, 6.78, rail_z(6.8) + dz), V(0, 6.93, rail_z(6.9) + dz)], [.017 if dz < .5 else .024] * 7, sides=4)
    tube(B, IR, [V(sg * px(2.75), 2.75, rail_z(2.75)), V(sg * px(2.75), 2.75, rail_z(2.75) + .58)], [.024] * 2, sides=5)
    tube(B, IR, [V(sg * .52, 6.78, rail_z(6.8)), V(sg * .52, 6.78, rail_z(6.8) + .58)], [.024] * 2, sides=5)
PA = V(0, 6.86, rail_z(6.9))
tube(B, IR, [PA, V(0, 6.80, 3.62)], [.034, .028], sides=6, caps=(False, True))                              # the after awning post, and the lantern on its arm
tube(B, IR, [V(0, 6.80, 3.28), V(0, A1 - .02, 3.40)], [.02, .02], sides=4)
tube(B, IR, [V(0, 6.80, 3.56), V(0, 7.10, 3.58), V(0, 7.12, 3.48)], [.02, .018, .012], sides=4)
LS = V(0, 7.12, 2.86)
lantern(B, LS, .92)
# benches under the awning, a coil on the foredeck, bollards and fenders
for sg in (1, -1):
    box(B, DE, (sg * 1.02, 4.3, DZ(4.3) + .42), (.36, 2.2, .06))
    for y in (3.4, 4.3, 5.2):
        box(B, HO, (sg * 1.02, y, DZ(4.3) + .20), (.30, .07, .42))
    for y in (-5.7, 5.9):
        lathe(B, IR, V(sg * (rail_w(y) - .30), y, DZ(y)), Z, X, [(0, .12, .12), (.03, .12, .12), (.05, .07, .07), (.24, .065, .065), (.26, .11, .11), (.31, .10, .10), (.33, 0, 0)], sides=8)
A.coil(B, RO, V(.42, -5.35, DZ(-5.3) + .05), Z, .22, .035, 2, 10)

# ------------------------------------------------------------------ the rudder
Ru = Part("rudder")
RP = V(0, 7.10, .2)
A.prism(Ru, HO, [V(0, 7.02, -.80), V(0, 7.44, -.78), V(0, 7.56, -.55), V(0, 7.54, .10), V(0, 7.38, .42), V(0, 7.24, 1.20), V(0, 7.13, 1.74), V(0, 7.06, 1.74)], X * .085)
for z in (-.45, .45, 1.15):
    box(Ru, IR, (0, 7.12, z), (.11, .34, .07))
post(Ru, HO, V(0, 7.12, 1.66), V(0, 6.55, 1.80), .07, .07)

# ------------------------------------------------------------------ cargo on the foredeck
D = DZ(-4)
W = lambda y: DZ(y)
half = [("b", (-.52, -3.55, W(-3.55) + .28), (.85, .75, .56), .04), ("b", (.50, -3.50, W(-3.5) + .32), (.80, .85, .64), -.05), ("c", (-.60, -4.42, W(-4.4) + .36), .27, .72),
        ("s", (.35, -4.42, W(-4.4) + .22), (.78, .62, .44), .3), ("s", (-.05, -5.0, W(-5) + .20), (.66, .56, .40), -.4), ("s", (-.45, -3.5, W(-3.5) + .76), (.70, .55, .36), .2)]
full = [("b", (-.92, -3.42, W(-3.4) + .28), (.80, .78, .56), .02), ("b", (0, -3.50, W(-3.4) + .34), (.86, .80, .68), 0), ("b", (.92, -3.42, W(-3.4) + .28), (.80, .80, .56), -.03),
        ("b", (-.62, -4.32, W(-4.3) + .27), (.80, .74, .54), .06), ("c", (.12, -4.36, W(-4.3) + .37), .28, .74), ("s", (.80, -4.34, W(-4.3) + .24), (.74, .66, .48), -.2),
        ("s", (-.40, -5.02, W(-5) + .22), (.70, .54, .42), .25), ("s", (.36, -5.06, W(-5) + .20), (.62, .52, .40), -.3),
        ("b", (-.72, -3.42, W(-3.4) + .86), (.74, .68, .58), -.05), ("c", (.84, -3.42, W(-3.4) + .92), .27, .72), ("c", (.18, -3.46, W(-3.4) + 1.05), .28, .74),
        ("s", (-.58, -4.26, W(-4.3) + .75), (.72, .60, .42), .4), ("s", (.14, -4.36, W(-4.3) + .96), (.60, .54, .36), .8)]
CF, CH = stow("cargo-full", full), stow("cargo-half", half)

# ------------------------------------------------------------------ the far copy
F = Part("reed-duchess-far")
FH = Hull([-7.0, -6.3, -4.6, -2, 2.4, 5.2, 7.0], girth)
FH.strip(F, 0, 1, ST, 1, .02, tile=(20, 1))
FH.strip(F, 1, 3, SL, 1, tile=(20, 2))
FH.strip(F, 3, 5, SL, 1, 0, .9, tile=(20, 2))
quad(F, SL, [FH.pt(6, 0, 1), FH.pt(6, 0, -1), FH.pt(6, 4, -1), FH.pt(6, 4, 1)], Y)
deck(F, DE, rail_w, lambda y: rail_z(y) - .25, -6.9, 7.0, 3.5, 4.6)
for sg in (1, -1):
    paddle_box(F, sg, 8, False)
    box(F, DE, (sg * 2.6, PY, 1.03), (1.2, 4.4, .08))
    o = V(sg * WC, PY, PZ)
    for q in range(6):
        t = math.pi * (1 + (q + .5) / 6)
        d = V(0, math.cos(t), math.sin(t))
        beam(F, HO, o + d * .9, o + d * 1.68, WW, .06, up=V(0, -d.z, d.y))
    for x in (-.4, .4):
        beam(F, IR, o + V(x, -1.3, -.2), o + V(x, 1.3, -.2), .05, .9)
for (x0, y0), (x1, y1) in zip(plan, plan[1:] + plan[:1]):
    n = V((x0 + x1) / 2, (y0 + y1) / 2 - .2, 0)
    A.uvquad(F, CR, [V(x0, y0, .5), V(x1, y1, .5), V(x1, y1, CZ), V(x0, y0, CZ)], [(0, 0), (1, 0), (1, 1), (0, 1)], n)
for sg in (1, -1):
    for y in (-.92, .05, .98, 1.88):
        A.uvquad(F, GL, [V(sg * (CX + .02), y + a * .25, 3.28 + b * .31) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 0), (1, 0), (1, 1), (0, 1)], X * sg)
o = grow(.18)
A.poly(F, OC, [V(x, y, CZ + .18) for x, y in o], Z)
for (x0, y0), (x1, y1) in zip(o, o[1:] + o[:1]):
    quad(F, OC, [V(x0, y0, CZ - .02), V(x1, y1, CZ - .02), V(x1, y1, CZ + .18), V(x0, y0, CZ + .18)], V((x0 + x1) / 2, (y0 + y1) / 2 - .2, 0))
lathe(F, IR, FP, Z, X, [(0, .4, .4), (.3, r, r), (FT - FP.z - .1, r, r), (FT - FP.z, r * 1.35, r * 1.35)], sides=8, caps=(False, True))
for j in range(6):
    a, b = lerp(A0, A1, j / 6), lerp(A0, A1, (j + 1) / 6)
    for l, nn in ((0, 1), (-.02, -1)):
        A.uvquad(F, AW, [V(-aw(a), a, az(a) + l), V(aw(a), a, az(a) + l), V(aw(b), b, az(b) + l), V(-aw(b), b, az(b) + l)], [(0, 0), (0, 1), (1, 1), (1, 0)], Z * nn)
for sg in (1, -1):
    for y in (3.05, 4.7, 6.2):
        beam(F, IR, V(sg * px(y), y, rail_z(y)), V(sg * px(y), y, az(y)), .07, .07)
    beam(F, IR, V(sg * px(2.8), 2.8, 1.62), V(sg * px(6.2), 6.2, 1.8), .05, .05)
box(F, c("crate"), (0, -3.5, DZ(-3.5) + .5), (2.2, 1.0, 1.0), skip=(0,))
box(F, c("sack"), (0, -4.5, DZ(-4.5) + .3), (1.7, 1.1, .6), skip=(0,))
A.prism(F, HO, [V(0, 7.0, -.8), V(0, 7.55, -.6), V(0, 7.4, .4), V(0, 7.1, 1.7)], X * .08)

pieces = {"reed-duchess": (B, (0, 0, 0)), "paddle-left": (PL, OL), "paddle-right": (PRt, OR), "rudder": (Ru, tuple(RP)), "cargo-full": (CF, (0, -4, D)), "cargo-half": (CH, (0, -4, D))}
empties = {"helm": (0, C0 + .75, 2.05), "funnel": (0, FP.y, FT), "whistle": tuple(WH + Z * .62), "lantern-bow": tuple(LB + Z * .26), "lantern-stern": tuple(LS + Z * .24),
           "churn-left": (WC, PY + 1.5, 0), "churn-right": (-WC, PY + 1.5, 0), "gangway": (1.6, -2.9, rail_z(-2.9)), "bow": (0, -7.0, rail_z(-7)), "stern": (0, 7.0, rail_z(7))}
sys.exit(0 if S.end(CFG, pieces, empties, F) else 1)
