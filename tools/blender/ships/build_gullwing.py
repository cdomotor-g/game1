"""Gullwing (VEH-04), from docs/art/sheets/gullwing.md: a sharp two-masted schooner, tarred grey-black with one honey strake under the rail.

    python tools/blender/ships/build_gullwing.py               # writes staged/gullwing.glb and checks it

Pieces that move: `sail-fore` and `sail-main` (each with its boom and gaff) swing about Z on their masts; `jib-1`, `jib-2`, `staysail` swing about their front edges;
`rudder` turns about Z and carries `tiller`; hide `cargo` for an empty ship. `gullwing-far` is the far copy.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ship_kit as S  # noqa: E402
from ship_kit import A, V, lerp, curve  # noqa: E402
from air_kit import CAT, Part, Vector, X, Y, Z, box, lathe, tube, panel, post, quad  # noqa: E402

CFG = {
    "id": "gullwing", "seed": 41,
    "materials": {
        "tar": (A.tex_grain(1.7, 31, .20), "#54473a", 1.0, 256),
        "strake": (A.tex_grain(1.4, 6, .10), "#8f6538", 1.0, 128),
        "deck": (A.tex_boards(6, .025, 14, True), "#8a7052", 1.0, 128),
        "spar": (S.tex_spar(1.3, 9, .10), "#7d6143", 1.0, 128),
        "rail": (A.tex_grain(1.4, 12, .12), "#5a4632", 1.0, 64),
        "sail": (S.tex_sail, "#eed8b6", 1.0, 256),
        "patch": ("canvas", "#d9bd92", .5, 64),
        "iron": ("iron", "#4c4134", .5, 64),
        "rope": (A.C.tex_rope, "#5d4c3a", .35, 64),
        "crate": (A.tex_boards(3, .03, 5, True), "#7b5c3b", .55, 64),
        "canvas": ("canvas", "#93714a", .7, 64),
        "glow": (A.tex_glass, "#f0cf8a", .3, 64),
    },
    "glow": "glow",
    "stain": {"tar": (.24, 1.5), "strake": (.16, 1.7), "deck": (.24, 1.3), "sail": (.05, 2.2), "spar": (.14, 1.2)},
    "floor": .5, "tris": 13000, "mb": 1.25,
    "sizes": [("stem to stern", "b['gullwing'][1].y - (-7.05)", 14.05, .12), ("keel under water", "lo.z", -1.0, .02), ("lantern top above water", "hi.z", 10.1, .15),
              ("bowsprit past the bow", "-7.05 - b['gullwing'][0].y", 2.25, .15)],
}
A.begin(CFG)
TA, ST, DE, SP, RA, SA, PA, IR, RO, CR, CA, GL = (CAT[n] for n in ("tar", "strake", "deck", "spar", "rail", "sail", "patch", "iron", "rope", "crate", "canvas", "glow"))
rr = A.rng
B = Part("gullwing")

# ------------------------------------------------------------------ the hull: lines read off the sheet, and every plank laid between them
BOW, STERN = -6.92, 6.85
rail_z = lambda y: curve([(-7.0, 1.66), (-5.5, 1.30), (-3.5, 1.0), (-1, .84), (1.5, .80), (4, .88), (6, 1.02), (7.0, 1.12)], y)
rail_w = lambda y: curve([(-6.92, .07), (-6.3, .55), (-5.5, .97), (-4.2, 1.36), (-2.5, 1.60), (-.5, 1.68), (2, 1.66), (4, 1.55), (5.6, 1.38), (6.85, 1.18)], y)


def girth(y):
    """The half section at y as [(half width, z)] from the rail down to the keel, in six points: rail, strake foot, bilge top, bilge, garboard, keel."""
    top, w = rail_z(y), rail_w(y)
    t = min(1, max(0, (y - BOW) / 6.4))                                         # 0 at the stem, 1 amidships
    a = min(1, max(0, (y - 1.5) / 5.35))                                        # 0 amidships, 1 at the stern
    full = lerp(.34, 1.0, t ** .75)
    low = lerp(-.80, -.16, a ** 2.2)                                               # the hull's lowest seam rises to the stern
    if y < -5.2:
        low = curve([(-6.92, 1.42), (-6.75, .95), (-6.4, .25), (-6.0, -.35), (-5.6, -.68), (-5.2, -.80)], y)
    h = top - low
    rows = [(1.0, 0.0), (lerp(.97, .965, t), .16), (lerp(.80, .945, full) , .40), (lerp(.58, .84, full) * lerp(1, .88, a), .64), (lerp(.32, .60, full) * lerp(1, .72, a), .84), (0.0, 1.0)]
    out = []
    for f, d in rows:
        out.append((max(.055, w * f), top - h * d))
    return out


ST_Y = [BOW, -6.62, -6.2, -5.6, -4.8, -3.8, -2.6, -1.2, .4, 2.0, 3.4, 4.7, 5.8, STERN]
G = [girth(y) for y in ST_Y]
raked = lambda y, z: y + (max(0, z - .1) * .16 if y == STERN else 0)               # the stern leans back; the stem's rake is in its low line


def pt(i, k, sg, grow=0.0, G=G):
    w, z = G[i][k]
    return V(sg * (w + grow), raked(ST_Y[i], z), z)


def strip(k0, k1, cat, grow, n, tone=1.0, lap=.0, inner=False):
    """Planks between girth lines k0 and k1, `n` of them, each running the length of the ship with its grain."""
    for sg in (1, -1):
        for m in range(n):
            f0, f1 = m / n, (m + 1) / n
            L = 0.0
            B.tone = tone * (1 + .07 * math.sin(m * 7.1 + k0 * 3.3 + sg))
            for i in range(len(ST_Y) - 1):
                a0, a1 = pt(i, k0, sg, grow), pt(i, k1, sg, grow)
                b0, b1 = pt(i + 1, k0, sg, grow), pt(i + 1, k1, sg, grow)
                P0, P1, Q0, Q1 = a0.lerp(a1, f0), a0.lerp(a1, f1), b0.lerp(b1, f0), b0.lerp(b1, f1)
                step = (Q0 - P0).length
                out = Vector((sg, 0, -.4 * (k0 >= 3))) * (-1 if inner else 1)
                panel(B, cat, P1, Q1, Q0, P0, (2.4, 1.0), out, off=L / 2.4 + m * .37 + (sg > 0) * .5, smooth=True)
                L += step
    B.tone = 1.0


strip(0, 1, ST, .022, 1)
strip(1, 2, TA, 0, 2)
strip(2, 3, TA, 0, 2, .97)
strip(3, 4, TA, 0, 1, .92)
strip(4, 5, TA, 0, 1, .86)
for sg in (1, -1):                                                              # the strake's lower edge, and a thin wale to close it
    tube(B, RA, [pt(i, 1, sg, .018) for i in range(len(ST_Y))], [.030] * len(ST_Y), sides=4)
# inside: the bulwark from the rail down to the deck
DZ = lambda y: rail_z(y) - .46
IN = [(max(.02, rail_w(y) - .09), max(.02, rail_w(y) * .985 - .09)) for y in ST_Y]
for sg in (1, -1):
    L = 0
    for i in range(1, len(ST_Y) - 1):
        a, b = ST_Y[i], ST_Y[i + 1]
        wa, wb = IN[i][0], IN[i + 1][0]
        panel(B, TA, V(sg * wa, raked(a, DZ(a)), DZ(a)), V(sg * wb, raked(b, DZ(b)), DZ(b)), V(sg * wb, raked(b, rail_z(b)), rail_z(b)), V(sg * wa, raked(a, rail_z(a)), rail_z(a)), (2.4, .5), (-sg, 0, .1), off=L)
        L += .5
# the deck, its boards fore and aft
outline = [(IN[i][0], ST_Y[i]) for i in range(1, len(ST_Y))]
outline = outline + [(-x, y) for x, y in reversed(outline)]


def deck(P, lift=0.0, dx=1.24, dy=1.5):
    """The deck cut into the board tile's own rectangles, each trimmed to the ship's outline, so the boards run straight fore and aft past every frame."""
    ys = [ST_Y[1] + (ST_Y[-1] - ST_Y[1]) * i / 9 for i in range(10)]
    xs = [-2 * dx + dx * .5 + dx * i for i in range(5)]
    for i, (y0, y1) in enumerate(zip(ys, ys[1:])):
        for x0, x1 in zip(xs, xs[1:]):
            poly = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):
                ins = lambda p: (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) >= -1e-9
                res = []
                for p, q in zip(poly, poly[1:] + poly[:1]):
                    if ins(p):
                        res.append(p)
                    if ins(p) != ins(q):
                        dp, dq = [(bx - ax) * (r[1] - ay) - (by - ay) * (r[0] - ax) for r in (p, q)]
                        t = dp / (dp - dq)
                        res.append((lerp(p[0], q[0], t), lerp(p[1], q[1], t)))
                poly = [p for k, p in enumerate(res) if (V(*p, 0) - V(*res[k - 1], 0)).length > 1e-4] if len(res) > 2 else []
                if len(poly) < 3:
                    break
            if len(poly) > 2:
                z = lambda y: lerp(DZ(y0), DZ(y1), (y - y0) / (y1 - y0)) + lift
                A.uvquad(P, DE, [V(x, raked(y, z(y)), z(y)) for x, y in poly], [((x - x0) / dx, ((y - y0) / (y1 - y0) + i * .0)) for x, y in poly], Z, .94 + .12 * ((i * 7 + int(x0 * 3)) % 3) / 2)


deck(B)
# the rail: a dark cap all round, with timber heads standing through it
for sg in (1, -1):
    e = [V(sg * max(.03, rail_w(y) - .035), raked(y, rail_z(y)), rail_z(y) + .02) for y in ST_Y]
    A.bent(B, RA, e, .06, .17, (0, 0, 1))
    for k in range(15):
        y = -5.7 + k * .86
        if 3.95 < y < 4.05:
            continue
        x, z = sg * (rail_w(y) - .035), rail_z(y)
        box(B, RA, (x, y, z + .085), (.085, .10, .09), skip=(0,))
A.bent(B, RA, [V(sx * rail_w(STERN) * .97, raked(STERN, rail_z(STERN)) - .02 + (.0 if abs(sx) > .5 else .05), rail_z(STERN) + .02) for sx in (-1, -.5, 0, .5, 1)], .06, .17, (0, 0, 1))
# the stern: dark planks across, a honey strake over, two curved honey brackets either side of the post
tr = [pt(len(ST_Y) - 1, k, 1) for k in range(6)]
for k in range(5):
    a, b = tr[k], tr[k + 1]
    m = lambda p, sg, d=0.0: V(sg * p.x, p.y + d, p.z)
    d = .02 if k == 0 else 0
    panel(B, ST if k == 0 else TA, m(b, -1, d), m(b, 1, d), m(a, 1, d), m(a, -1, d), (2.4, .5), (0, 1, -.2), off=k * .4)
    B.tone = 1
panel(B, TA, V(-IN[-1][0], raked(STERN, DZ(STERN)) - .08, DZ(STERN)), V(IN[-1][0], raked(STERN, DZ(STERN)) - .08, DZ(STERN)), V(IN[-1][0], raked(STERN, rail_z(STERN)) - .08, rail_z(STERN)),
      V(-IN[-1][0], raked(STERN, rail_z(STERN)) - .08, rail_z(STERN)), (2.4, .5), (0, -1, 0))
for sg in (1, -1):
    top, bot = tr[1], tr[4]
    pts = [V(sg * .16, raked(STERN, .72) + .05, .74), V(sg * .52, raked(STERN, .55) + .05, .55), V(sg * .66, raked(STERN, .3) + .045, .30), V(sg * .46, raked(STERN, .1) + .045, .08), V(sg * .16, STERN + .03, -.02)]
    A.bent(B, ST, pts, .05, .075, (0, 1, 0))
post(B, ST, V(0, STERN - .02, -.15), V(0, raked(STERN, .72) + .03, .80), .13, .10, up=Y)
for sg in (1, -1):                                                              # quarter posts, closing the corners between the sides and the stern
    A.bent(B, RA, [V(sg * (p.x - .01), p.y - .01, p.z) for p in (tr[0] + Z * .02, tr[1], tr[2], tr[3])], .11, .11, (0, 1, 0))
# keel, stem, stern post: honey timber, one line right round the bottom
KE = [V(0, -5.95, -.60), V(0, -5.45, -.90), V(0, -4.7, -.93), V(0, 5.72, -.93)]
A.bent(B, ST, KE, .17, .14, (1, 0, 0))
stem = [V(0, y - .05, z) for y, z in ((-5.55, -.88), (-5.95, -.52), (-6.32, .02), (-6.62, .60), (-6.84, 1.14), (-7.0, 1.74))]
A.bent(B, ST, stem, .15, .22, (1, 0, 0))
post(B, ST, V(0, 5.70, -1.0), V(0, 5.70, .06), .14, .20, up=Y)                         # stern post, up to the rising bottom
for sg in (1, -1):                                                              # dead wood: the thin fin between the hull's bottom and the keel
    lo = [(-5.5, -.80), (-4.7, -.82), (1.5, -.82), (3.4, -.77), (4.7, -.58), (5.72, -.36)]
    for (a, za), (b, zb) in zip(lo, lo[1:]):
        quad(B, TA, [V(sg * .06, a, -.90), V(sg * .06, b, -.90), V(sg * .06, b, zb + .12), V(sg * .06, a, za + .12)], (sg, 0, 0))

# ------------------------------------------------------------------ bowsprit and its stays
b0, b1 = V(0, -5.45, 1.36), V(0, -9.25, 2.36)
tube(B, SP, [b0, b0.lerp(b1, .42), b0.lerp(b1, .97), b1], [.105, .105, .062, .05], sides=8, caps=(True, True))
for t in (.40, .60, .955):
    A.ring_bar(B, IR, b0.lerp(b1, t), b1 - b0, lerp(.112, .066, t), .016, seg=8, sides=3)
box(B, RA, (0, -6.0, DZ(-6.0) + .32), (.42, .16, .66), skip=(0,))                     # the bitts its heel is stepped in
post(B, IR, b0.lerp(b1, .66), V(0, lerp(b0.y, b1.y, .66) + .05, 1.36), .045, .045)     # the iron spur under it
spur = V(0, lerp(b0.y, b1.y, .66) + .05, 1.37)
rope = lambda a, b, r=.016, sag=0.0, n=1, P=B: A.rope(P, V(*a), V(*b), r, sag, n)
rope(b0.lerp(b1, .955), spur)
rope(spur, (0, -6.42, .12))
for sg in (1, -1):
    rope(b0.lerp(b1, .94), (sg * .62, -6.2, 1.36), .013)

# ------------------------------------------------------------------ masts
FM, MM = (V(0, -2.96, .30), V(0, -2.40, 9.18)), (V(0, 2.10, .30), V(0, 2.80, 8.25))
on = lambda M, z: M[0].lerp(M[1], (z - M[0].z) / (M[1].z - M[0].z))
for M, zb in ((FM, 7.3), (MM, 6.75)):
    up = (M[1] - M[0]).normalized()
    tube(B, SP, [M[0], on(M, 2.0), on(M, zb), on(M, M[1].z)], [.135, .135, .10, .062], sides=8, caps=(False, True))
    lathe(B, RA, V(0, on(M, DZ(M[0].y)).y, DZ(M[0].y) - .01), up, X, [(0, .24, .24), (.09, .22, .22), (.11, .15, .15)], sides=8)        # the wedges at the deck
    A.ring_bar(B, IR, on(M, zb), up, .118, .026, seg=8, sides=4)
    A.ring_bar(B, IR, on(M, zb - .5), up, .118, .020, seg=8, sides=3)
    for z, s in ((zb - .55, 1), (zb + .35, 1)):                                    # cheek blocks for the halyards
        S.block(B, RA, on(M, z) + Y * .17, .085)
    # the lantern on the masthead: an iron stool, four panes and a pointed cap
    top = on(M, M[1].z)
    lathe(B, IR, top - Z * .05, Z, X, [(0, .075, .075), (.07, .17, .17), (.11, .17, .17)], sides=8, caps=(True, True))
    lathe(B, GL, top + Z * .06, Z, X + Y * .01, [(0, .125, .125), (.42, .150, .150)], sides=4, caps=(True, True))
    for k in range(4):
        a = math.pi / 2 * k
        d = V(math.cos(a), math.sin(a), 0)
        post(B, IR, top + d * .135 + Z * .05, top + d * .162 + Z * .50, .035, .035, up=d)
    lathe(B, IR, top + Z * .48, Z, X, [(0, .215, .215), (.04, .215, .215), (.22, .075, .075), (.30, .05, .05), (.34, .065, .065), (.42, .0, .0)], sides=8, caps=(True, False))

# shrouds: three a side to deadeyes on the rail, with rungs tied across
for M, zb, ys in ((FM, 7.3, (-2.80, -2.38, -1.96)), (MM, 6.75, (2.62, 3.04, 3.46))):
    for sg in (1, -1):
        feet = []
        for y in ys:
            x, z = sg * (rail_w(y) + .05), rail_z(y)
            lathe(B, IR, (x - .045, y, z + .30), X, Y, [(0, .062, .062), (.09, .062, .062)], sides=6, caps=(True, True))     # deadeyes: an upper and a lower
            lathe(B, IR, (x - .035, y, z + .11), X, Y, [(0, .058, .058), (.08, .058, .058)], sides=6, caps=(True, True))
            post(B, RO, V(x, y, z + .11), V(x, y, z + .30), .03, .055, up=Y)
            post(B, IR, V(x + sg * .02, y, z + .06), V(sg * (rail_w(y) + .03), y, z - .42), .025, .05, up=Y)               # its chain plate, down over the honey strake
            a, b = V(x, y, z + .34), on(M, zb) + V(sg * .08, 0, 0)
            rope(a, b, .017)
            feet.append((a, b))
        post(B, RA, V(sg * (rail_w(ys[0]) + .02), ys[0] - .18, rail_z(ys[0]) + .05), V(sg * (rail_w(ys[2]) + .02), ys[2] + .18, rail_z(ys[2]) + .05), .16, .05)
        for k in range(12):
            t = .07 + k * .068
            tube(B, RO, [feet[0][0].lerp(feet[0][1], t), feet[2][0].lerp(feet[2][1], t)], [.0125] * 2, sides=3)
# stays: every one runs from a mast to the bowsprit, the deck or the other mast
rope(on(FM, 8.7), b0.lerp(b1, .96))
rope(on(FM, 7.3), b0.lerp(b1, .42))
rope(on(MM, 8.0), on(FM, 8.6), .014)
rope(on(MM, 7.0), V(0, -1.95, DZ(-1.95) + .02))

# ------------------------------------------------------------------ the sails: each fills to port, sewn from upright cloths
swing = math.radians(8)


def out(p, M, a=swing):
    """A point drawn in the ship's middle plane, swung out to port round the mast."""
    p = Vector(p)
    o = on(M, p.z)
    d = p.y - o.y
    return V(d * math.sin(a), o.y + d * math.cos(a), p.z)


def big(name, M, tack, clew, peak, throat, boom, gaff, belly, gy):
    P = Part(name)
    f = lambda p, a=swing: out(p, M, a)
    at = S.sail(P, SA, f(tack), f(clew), f(peak, swing * 1.6), f(throat), V(belly, .05, 0), nu=8, nv=9, hollow=.10, foot=.10, rope=RO, r=.017,
                patches=((.30, .33, .10, .07), (.72, .62, .09, .07)), patch=PA)
    a, b = f(boom[0]), f(boom[1])
    d = (b - a).normalized()
    tube(P, SP, [a - d * .02, a.lerp(b, .5), b], [.058, .066, .050], sides=7, caps=(True, True))
    A.ring_bar(P, IR, b - d * .10, d, .056, .014, seg=6, sides=3)
    g0, g1 = f(gaff[0], swing * 1.6), f(gaff[1], swing * 1.6)
    e = (g1 - g0).normalized()
    tube(P, SP, [g0 - e * .02, g0.lerp(g1, .5), g1], [.055, .058, .040], sides=7, caps=(True, True))
    for o, q in ((a, d), (g0, e)):                                              # the jaws that ride the mast
        for sg in (1, -1):
            side = q.cross(Z).normalized() * sg
            post(P, RA, o + q * .10 + side * .05, o - q * .26 + side * .15, .05, .10, up=Z)
    for k in range(1, 9):                                                         # lacing round the gaff, and hoops up the mast
        p = at(k / 9, 1.0)
        t = max(0, min(1, (p - g0).dot(e) / (g1 - g0).length))
        c = g0.lerp(g1, t)
        A.ring_bar(P, RO, c.lerp(p, .35), e, .085, .010, seg=6, sides=3)
    for k in range(1, 7):
        z = lerp(tack[2], throat[2], k / 7)
        A.ring_bar(P, RA, on(M, z) + Y * .035, M[1] - M[0], .165, .015, seg=8, sides=3)
    for t in (.0, 1.0):                                                          # the two lower corners are tied down to the boom
        p = at(t, 0)
        rope(p, a.lerp(b, .02 if t == 0 else (p - a).dot(d) / (b - a).length), .018, P=P)
    return P, on(M, boom[0][2]), at, (a, b), (g0, g1)


F1, of, atf, fb, fg = big("sail-fore", FM, (0, -2.70, 1.95), (0, .88, 2.10), (0, -.02, 7.22), (0, -2.36, 6.12), ((0, -2.72, 1.78), (0, 1.20, 1.92)), ((0, -2.42, 6.18), (0, .20, 7.42)), .42, 0)
F2, om, atm, mb, mg = big("sail-main", MM, (0, 2.36, 1.95), (0, 6.55, 2.28), (0, 5.42, 6.76), (0, 2.76, 5.82), ((0, 2.34, 1.78), (0, 6.92, 2.12)), ((0, 2.70, 5.88), (0, 5.62, 6.96)), .46, 0)
# gear that belongs to the swinging spars but ends on the ship: drawn from where they stand
for M, (g0, g1), (a, b), zt, yh in ((FM, fg, fb, 8.4, 1.35), (MM, mg, mb, 7.7, 6.2)):
    rope(g0.lerp(g1, .72), on(M, zt), .013)
    rope(g0.lerp(g1, .36), on(M, zt), .013)
    rope(a.lerp(b, .90), on(M, zt - .9), .012)                                     # topping lift
    foot = V(0, yh, DZ(yh) + .05)
    rope(a.lerp(b, .86), foot, .014)                                               # sheet, down to a block on deck
    S.block(B, RA, foot + Z * .10, .08)


def jib(name, head, tack, clew, belly, to, nu=5, nv=7):
    P = Part(name)
    head, tack, clew = V(*head), V(*tack), V(*clew)
    at = S.sail(P, SA, tack, clew, head, None, V(belly, .02, 0), nu=nu, nv=nv, hollow=.10, foot=.10, rope=RO, r=.015)
    rope(clew, to, .015, .05, 2, P)
    return P, tuple(tack), at


J1, o1, _ = jib("jib-1", (.02, -3.42, 6.95), (0, -8.62, 2.36), (.34, -5.35, 2.98), .34, (1.25, -4.35, rail_z(-4.35) + .06))
J2, o2, _ = jib("jib-2", (.02, -3.02, 6.05), (0, -6.95, 1.90), (.30, -3.75, 2.02), .28, (1.42, -3.3, rail_z(-3.3) + .06), 5, 6)
SS, o3, _ = jib("staysail", (.02, 2.42, 6.50), (0, -1.10, 1.98), (.20, 1.72, 1.88), .14, (1.60, 2.2, rail_z(2.2) + .06), 5, 6)
rope(on(FM, 7.2), (0.02, -3.42, 6.95), .013)

# ------------------------------------------------------------------ rudder and tiller
R = Part("rudder")
rp = V(0, 5.86, -.40)
o = [(5.81, -.98), (6.30, -.98), (6.42, -.70), (6.30, -.10), (6.02, -.02), (5.81, -.02)]
for sg in (1, -1):
    q = [V(sg * .05, y, z) for y, z in o]
    A.uvquad(R, TA, [q[0], q[1], q[3], q[5]], [(0, 0), (0, .5), (.45, .5), (.45, 0)], X * sg)
    A.uvquad(R, TA, [q[1], q[2], q[3]], [(0, .5), (.1, .6), (.45, .5)], X * sg)
    A.uvquad(R, TA, [q[5], q[3], q[4]], [(.45, 0), (.45, .5), (.5, .2)], X * sg)
for (a, b), (c, d) in zip(o, o[1:] + o[:1]):
    quad(R, TA, [V(.05, a, b), V(-.05, a, b), V(-.05, c, d), V(.05, c, d)], (V(0, (a + c) / 2, (b + d) / 2) - V(0, 6.05, -.5)))
tube(R, TA, [V(0, 5.86, -.10), V(0, 5.86, 1.26)], [.062, .062], sides=6, caps=(True, True))
for z in (-.80, -.25):
    box(R, IR, (0, 5.92, z), (.13, .34, .07))
T = Part("tiller")
tube(T, SP, [V(0, 5.98, 1.22), V(0, 5.72, 1.24), V(0, 5.0, 1.30), V(0, 4.38, 1.44)], [.05, .055, .042, .034], sides=6, caps=(True, True))
box(T, IR, (0, 5.86, 1.225), (.15, .15, .09))
lathe(B, RA, (0, 5.86, DZ(5.86) - .01), Z, X, [(0, .15, .15), (.08, .12, .12)], sides=8)                # where the stock comes through the deck

# ------------------------------------------------------------------ the deck: a hatch, a small companion, and the load
HY0, HY1 = -1.35, 1.35
hz = DZ(0)
for sg in (1, -1):
    post(B, RA, (sg * .62, HY0, hz + .08), (sg * .62, HY1, hz + .08), .10, .22)
for y in (HY0, HY1):
    post(B, RA, (-.57, y, hz + .08), (.57, y, hz + .08), .10, .22)
panel(B, DE, (-.6, HY0, hz + .15), (.6, HY0, hz + .15), (.6, HY1, hz + .15), (-.6, HY1, hz + .15), (2.0, .5), Z)
for x, y, R0 in ((-.95, -4.3, .20), (.95, 4.3, .18)):                              # coils of rope put away on deck
    for k, q in enumerate((1.0, .66, .84)):
        A.ring_bar(B, RO, (x, y, DZ(y) + .03 + .045 * (k == 2)), Z, R0 * q, .028, seg=9, sides=3)
C = Part("cargo")
zt = hz + .155
n = 14
rows = [(-1.02, .74), (-.94, .95), (-.35, 1.0), (.35, .99), (.94, .95), (1.02, .74)]
ring = []
for y, k in rows:                                                               # the long bale: a rounded bundle lying on the hatch
    r = []
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        ca, sa = math.cos(a), math.sin(a)
        m = (abs(ca) ** 3 + abs(sa) ** 3) ** (-1 / 3)
        r.append((V(.46 * ca * m * k, y, zt + .31 + .31 * sa * m * k * (1 if sa > 0 else 1.0)), i / n))
    ring.append((y, r))
for (ya, a), (yb, b) in zip(ring, ring[1:]):
    for i in range(n):
        j = (i + 1) % n
        C.smooth = True
        c0 = V(0, (ya + yb) / 2, zt + .31)
        q = [a[i][0], a[j][0], b[j][0], b[i][0]]
        A.uvquad(C, CA, q, [(ya * .45 + .5, i % 3 * .33), (ya * .45 + .5, (i % 3 + 1) * .33), (yb * .45 + .5, (i % 3 + 1) * .33), (yb * .45 + .5, i % 3 * .33)], (q[0] + q[2]) / 2 - c0)
C.smooth = False
for e, y in ((0, -1), (-1, 1)):
    A.poly(C, CA, [p for p, _ in ring[e][1]], (0, y, 0))
for y in (-.62, 0, .62):
    tube(C, RO, [V(.465 * (abs(math.cos(t)) ** 3 + abs(math.sin(t)) ** 3) ** (-1 / 3) * math.cos(t) * 1.03, y, zt + .315 + .325 * (abs(math.cos(t)) ** 3 + abs(math.sin(t)) ** 3) ** (-1 / 3) * math.sin(t)) for t in [2 * math.pi * i / 12 for i in range(13)]], [.022] * 13, sides=3)
tube(C, RO, [V(.0, -1.04, zt + .3), V(0, -.96, zt + .63), V(0, .96, zt + .64), V(0, 1.04, zt + .3)], [.02] * 4, sides=3)
for x, y, s, h, t in ((-.27, -1.30 + .02, .42, .40, 4), (.24, -1.26, .44, .34, -6), (.0, 1.30, .50, .42, 3), (.02, 1.29, .36, .30, 14)):
    z = zt + h / 2 + (.42 if t == 14 else 0)
    rot = A.Matrix.Rotation(math.radians(t), 3, "Z")
    box(C, CR, (x, y, z), (s, min(s, .42), h), rot=rot, skip=(0,))
    for dz in (-1, 1):
        for ax in (0, 1):
            q = rot @ V(0, (min(s, .42) / 2 + .008) * (1 if ax else -1), 0)
            box(C, RA, V(x, y, z + dz * (h / 2 - .035)) + q, (s + .02, .025, .06), rot=rot)

# ------------------------------------------------------------------ the far copy: the same outlines in under fifteen hundred triangles
F = Part("gullwing-far")
F.smooth = True
near = [0, 2, 4, 6, 8, 10, 12, 13]
for sg in (1, -1):
    for k0, k1, cat in ((0, 1, ST), (1, 3, TA), (3, 5, TA)):
        for i, j in zip(near, near[1:]):
            q = [pt(i, k1, sg, .01), pt(j, k1, sg, .01), pt(j, k0, sg, .01), pt(i, k0, sg, .01)]
            A.uvquad(F, cat, q, [(0, 0), (.8, 0), (.8, .8), (0, .8)], (sg, 0, -.2))
    quad(F, TA, [V(sg * .05, -5.6, -1.0), V(sg * .05, 5.75, -1.0), V(sg * .05, 5.75, -.2), V(sg * .05, -5.6, -.6)], (sg, 0, 0))
F.smooth = False
deck(F, 0, 1.24)
for i, j in zip(near[1:], near[2:]):
    a, b = ST_Y[i], ST_Y[j]
    q = [V(-IN[i][0], a, DZ(a)), V(IN[i][0], a, DZ(a)), V(IN[j][0], b, DZ(b)), V(-IN[j][0], b, DZ(b))]
    for sg in (1, -1):
        quad(F, TA, [q[1] if sg > 0 else q[0], q[2] if sg > 0 else q[3], V(sg * IN[j][0], b, rail_z(b)), V(sg * IN[i][0], a, rail_z(a))], (-sg, 0, 0))
for k in range(5):
    a, b = tr[k], tr[k + 1]
    quad(F, ST if k == 0 else TA, [V(-b.x, b.y, b.z), V(b.x, b.y, b.z), V(a.x, a.y, a.z), V(-a.x, a.y, a.z)], (0, 1, 0))
tube(F, SP, [b0, b1], [.10, .05], sides=4)
for M in (FM, MM):
    tube(F, SP, [M[0], M[1]], [.13, .06], sides=5)
    lathe(F, IR, M[1], Z, X, [(0, .17, .17), (.5, .20, .20), (.82, 0, 0)], sides=5)
for fn, nu, nv in ((atf, 4, 4), (atm, 4, 4)):
    F.smooth = True
    for i in range(nu):
        for j in range(nv):
            q = [fn(i / nu, j / nv), fn((i + 1) / nu, j / nv), fn((i + 1) / nu, (j + 1) / nv), fn(i / nu, (j + 1) / nv)]
            A.uvquad(F, SA, q, [(0, 0), (1, 0), (1, 1), (0, 1)], None)
for t, c, h, bl in ((o1, (.34, -5.35, 2.98), (.02, -3.42, 6.95), .34), (o2, (.30, -3.75, 2.02), (.02, -3.02, 6.05), .28), (o3, (.20, 1.72, 1.88), (.02, 2.42, 6.50), .14)):
    t, c, h = V(*t), V(*c), V(*h)
    m = (t + c + h) / 3 + X * bl * .9
    for a, b in ((t, c), (c, h), (h, t)):
        A.uvquad(F, SA, [a, b, m], [(0, 0), (1, 0), (.5, 1)], None)
F.smooth = False
for (a, b) in (fb, fg, mb, mg):
    tube(F, SP, [a, b], [.06, .05], sides=4)
for M, zb, ys in ((FM, 7.3, (-2.80, -1.96)), (MM, 6.75, (2.62, 3.46))):
    for sg in (1, -1):
        for y in ys:
            tube(F, RO, [V(sg * (rail_w(y) + .05), y, rail_z(y)), on(M, zb)], [.02] * 2, sides=3)
tube(F, RO, [on(FM, 8.7), b1], [.018] * 2, sides=3)
lathe(F, CA, V(0, 0, hz), Z, X, [(0, .5, 1.45), (.5, .46, 1.3), (.72, .25, .9)], sides=6, caps=(False, True))
box(F, TA, (0, 6.05, -.5), (.10, .5, .95))
tube(F, SP, [V(0, 5.86, 1.2), V(0, 4.38, 1.44)], [.05, .035], sides=3)

pieces = {"gullwing": (B, (0, 0, 0)), "sail-fore": (F1, tuple(of)), "sail-main": (F2, tuple(om)), "jib-1": (J1, o1), "jib-2": (J2, o2), "staysail": (SS, o3),
          "rudder": (R, tuple(rp)), "tiller": (T, (0, 5.86, 1.225), "rudder"), "cargo": (C, (0, 0, zt))}
empties = {"helm": (-.45, 4.5, DZ(4.5)), "gangway": (rail_w(-1.2), -1.2, rail_z(-1.2)), "bow": (0, -7.0, rail_z(-7.0)), "stern": (0, 6.95, rail_z(6.9)),
           "lantern-1": tuple(on(FM, FM[1].z) + Z * .3), "lantern-2": tuple(on(MM, MM[1].z) + Z * .3)}
sys.exit(0 if S.end(CFG, pieces, empties, F) else 1)
