"""The ship with the black sail (the Labyrinth), from docs/art/sheets/black-sail-ship.md: an early Greek open galley, low and slender, thirty oars, one square black sail, and the
white one folded on her stern deck where somebody forgot it.

Age: established. She has made this crossing before and will be sent again: sun has silvered what faces up, hands have polished the oar grips, the red line is chipped, the tar is rubbed
off where she is dragged up beaches, one plank is newer than the rest and the black sail has faded and been patched. All of it is paint; no shape changes for it.

    python tools/blender/black-sail-ship/build_black_sail_ship.py               # writes staged/black-sail-ship.glb and checks it

`oars-left` and `oars-right` are fifteen oars each, the origin on the line of the ports. A stroke is a turn about Y (dip and lift) and a lean along Y that grows with the distance
from the ports (the sweep), as on the Concordia: y' = y + k (x - port). `steer` turns about its own shaft, the line from its origin to the empty `steer-axis`. `sail-black` hangs
from the yard (origin at the yard, on the mast) and may be swayed or hidden; `sail-white` may be hidden. `lid` is a sheet under the rail that
keeps the sea out of her. `black-sail-ship-far` is the far copy, with no oars.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "vehicles-3"))
import boat_kit as BK  # noqa: E402
from boat_kit import A, CAT, Hull, Part, S, V, Vector, X, Y, Z, beam, box, curve, deck, lathe, lerp, panel, post, quad, tube  # noqa: E402

S.STAGED = os.path.join(HERE, "staged")


def tex_black(h, w, inset):
    """Black sailcloth: the weave, long soft creases down it, a lapped seam up each side."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    a = 1 + (np.clip(A._swatch("canvas", h, w, 1.2), .6, 1.3) - 1) * .6
    a = a * (1 + .20 * A.bh.fbm(h, w, 2, 14, 3, 41) - .10) * (1 + .10 * np.sin(u * 19 + 1.5 * np.sin(v * 5)))
    d = np.minimum(u, 1 - u)
    a = np.where(d < .018, a * .45, np.where((d > .05) & (d < .065), a * 1.22, a))
    a = np.where((np.abs((v * 18) % 1.0 - .5) < .22) & (np.abs(d - .036) < .010), a * 1.5, a)
    return np.repeat(a[..., None], 3, -1)


def tex_rust(h, w, inset):
    """Rust-red paint, faded in patches and chipped along both edges to the timber under it."""
    import numpy as np
    u, v = A._uv(h, w, inset)
    a = np.repeat((A.tex_grain(1.0, 6, .07)(h, w, inset)[..., 0] * A._blotch(h, w, 3, 12, .07))[..., None], 3, -1)
    chip = A._blotch(h, w, 9, 77, .30) + .55 * np.clip(1 - np.minimum(v, 1 - v) / .22, 0, 1) > 1.62
    return np.where(chip[..., None], a * np.array([1.08, 1.45, 1.40]), a)


def tex_tar(h, w, inset):
    """Tar over planks: brushed on along her, thin and browner here and there."""
    import numpy as np
    a = np.repeat((A.tex_grain(1.4, 31, .16)(h, w, inset)[..., 0])[..., None], 3, -1)
    thin = np.clip((A._blotch(h, w, 4, 58, .25) - 1.0) / .9, 0, 1)[..., None]
    return a * (1 + thin * np.array([.60, .40, .22]))


CFG = {
    "id": "black-sail-ship", "seed": 30,
    "materials": {
        "tar": (tex_tar, "#2E2A28", 1.0, 256),
        "timber": (A.tex_grain(1.3, 17, .10), "#8E6E44", 1.0, 128),
        "rust": (tex_rust, "#8C4A36", 1.0, 64),
        "deck": (A.tex_boards(6, .025, 14, True), "#87694a", 1.0, 128),
        "inside": (A.tex_boards(3, .03, 23, False), "#6f573a", 1.0, 128),
        "oar": (A.tex_grain(1.2, 9, .10), "#a88557", 1.0, 64),
        "black": (tex_black, "#232122", 1.0, 128),
        "white": ("canvas", "#DDD3BE", .8, 128),
        "rope": (A.C.tex_rope, "#7d684b", .35, 64),
        "leather": (A.tex_grain(.6, 3, .05), "#6b4529", .5, 64),
        "bronze": ("iron", "#9c7a3c", .4, 64),
        "stone": ("iron", "#8d887c", .5, 64),
        "clay": (A.tex_grain(.5, 5, .05), "#a4613f", .5, 64),
        "sack": ("canvas", "#a8926a", .7, 64),
        "eyewhite": (None, "#e8e0cc", .5, 64),
        "blue": (None, "#3c74a8", .5, 64),
        "dark": (None, "#151311", .5, 64),
        "silver": (A.tex_grain(1.5, 17, .14), "#a39a86", 1.0, 128),
        "worn": (A.tex_grain(.5, 9, .03), "#c2a273", 1.0, 64),
        "faded": (A.tex_grain(.5, 3, .04), "#37322f", 1.0, 64),
    },
    "stain": {"tar": (.20, 1.6), "deck": (.22, 1.3), "inside": (.22, 1.1), "timber": (.16, 1.4), "rust": (.12, 1.1), "white": (.14, .6), "black": (.12, 1.7)},
    "floor": .5, "tris": 14000, "mb": 1.25, "moving_out": ("lid",),
    "sizes": [("forefoot to stern", "max(b['black-sail-ship'][1].y, 0) - b['black-sail-ship'][0].y", 18.0, .15), ("hull across the rails", "2 * CFG_W", 3.0, .06),
              ("across the oars", "b['oars-left'][1].x - b['oars-right'][0].x", 9.2, .3), ("masthead above the keel", "hi.z + .8", 12.7, .3)],
}
A.begin(CFG)
TA, TI, RU, DE, IN, OA, BK_, WS, RO, LE, BZ, ST, CL, SK, EW, BL, DK, SI, WN, FA = (CAT[n] for n in ("tar", "timber", "rust", "deck", "inside", "oar", "black", "white", "rope", "leather", "bronze",
                                                                                        "stone", "clay", "sack", "eyewhite", "blue", "dark",
                                                                                                    "silver", "worn", "faded"))
B = Part("black-sail-ship")


def horn(P, cat, pts, ws, ds, tile=(2.4, .5), ridge=.35):
    """A carved timber following pts in the plane x = 0: ws across the ship, ds in the plane, tapering, its edges taken off. Its grain runs along it."""
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        o = X.cross(t).normalized()
        w, d, c = ws[i] / 2, ds[i] / 2, ridge
        rings.append([p + X * a * w + o * b * d for a, b in ((1, -c), (1, c), (c, 1), (-c, 1), (-1, c), (-1, -c), (-c, -1), (c, -1))])
    run = 0.0
    for i in range(n - 1):
        m = (pts[i] + pts[i + 1]) / 2
        for k in range(8):
            q = [rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % 8], rings[i][(k + 1) % 8]]
            panel(P, cat, *q, tile, sum(q, Vector()) / 4 - m, jitter=.03, off=run + k * .31, smooth=True)
        run += (pts[i + 1] - pts[i]).length
    for r, s in ((rings[0], -1), (rings[-1], 1)):
        A.poly(P, cat, r, (pts[1] - pts[0]) * -1 if s < 0 else pts[-1] - pts[-2])


def band(P, c, n, r, h, cat=None, sides=8, u=None):
    lathe(P, cat or RO, Vector(c) - n * h / 2, n, u or (Y if abs(n.y) < .8 else X), [(0, r, r), (h * .3, r * 1.10, r * 1.10), (h * .7, r * 1.10, r * 1.10), (h, r, r)], sides=sides)


# ------------------------------------------------------------------ the hull: long, low, open amidships
YS = [-8.30, -8.0, -7.5, -6.8, -5.9, -4.8, -3.2, -1.2, .8, 2.8, 4.4, 5.5, 6.3, 7.0, 7.6, 8.1, 8.5, 8.78]
rail_z = lambda y: curve([(-8.3, 1.78), (-7.5, 1.52), (-6.4, 1.26), (-4.8, 1.09), (-2, 1.03), (2, 1.03), (4.4, 1.10), (5.6, 1.28), (6.6, 1.56), (7.5, 1.95), (8.1, 2.32), (8.5, 2.64), (8.78, 2.95)], y)
rail_w = lambda y: curve([(-8.3, .08), (-8.0, .30), (-7.5, .62), (-6.8, .98), (-5.9, 1.28), (-4.8, 1.44), (-3.2, 1.50), (2.8, 1.50), (4.4, 1.46), (5.5, 1.33), (6.3, 1.13), (7.0, .90), (7.6, .67), (8.1, .45), (8.5, .25), (8.78, .10)], y)
low_z = lambda y: curve([(-8.3, -.30), (-8.0, -.52), (-7.5, -.68), (-6.8, -.75), (-5, -.78), (4.2, -.78), (5.5, -.70), (6.3, -.45), (7.0, -.02), (7.6, .55), (8.1, 1.18), (8.5, 1.78), (8.78, 2.35)], y)
CFG_W = rail_w(0)
A.CFG_W = CFG_W                                                      # (the size check reads it)


def girth(y):
    top, w, low = rail_z(y), rail_w(y), low_z(y)
    h = top - low
    a = min(1, max(0, (y + 8.4) / 4.4)) ** .8 * min(1, max(0, (8.9 - y) / 4.2)) ** .7      # how full she is: 1 amidships
    k1, k2 = min(.43 / h, .34), min(.575 / h, .47)
    rows = [(1.0, 0), (lerp(.95, .985, a), k1), (lerp(.92, .97, a), k2), (lerp(.76, .93, a), .64), (lerp(.52, .80, a), .81), (lerp(.26, .52, a), .94), (.03, 1.0)]
    return [(max(.04, w * f), top - h * d) for f, d in rows]


H = Hull(YS, girth)


def skin(y, z):
    """Half width of the hull at y and height z."""
    g = girth(y)
    for (w0, z0), (w1, z1) in zip(g, g[1:]):
        if z1 <= z <= z0:
            return lerp(w0, w1, (z0 - z) / max(1e-6, z0 - z1))
    return g[0][0] if z > g[0][1] else g[-1][0]


H.strip(B, 0, 1, TI, 2, .012)
H.strip(B, 1, 2, RU, 1, .018)
H.strip(B, 2, 3, TA, 2)
H.strip(B, 3, 4, TA, 2, 0, .95)
H.strip(B, 4, 5, TA, 1, 0, .9)
H.strip(B, 5, 6, TA, 1, 0, .86)
for sg in (1, -1):                                                   # a thin wale over the painted line
    tube(B, TI, [H.pt(i, 1, sg, .018) for i in range(len(YS))], [.026] * len(YS), sides=3)
inner = lambda y, z=None: max(.02, (rail_w(y) if z is None else min(rail_w(y), skin(y, z))) - .085)

FL = lambda y: .02                                                   # the bottom boards
BOW_Z = lambda y: curve([(-8.1, 1.30), (-7.4, 1.08), (-6.1, .88)], y)
STERN_Z = lambda y: curve([(5.95, 1.02), (7.0, 1.20), (7.8, 1.60), (8.4, 2.15)], y)
Y0, Y1 = -6.10, 5.98                                                 # where the end decks begin
floor_at = lambda y: BOW_Z(y) if y <= Y0 else STERN_Z(y) if y >= Y1 else FL(y)
ys = sorted(set([y for y in YS[1:-1] if y < Y0 or y > Y1] + [Y0 - 1e-4, Y0, Y1, Y1 + 1e-4] + [-5.0, -3.4, -1.7, 0, 1.7, 3.4, 5.0]))
for sg in (1, -1):
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        if b - a < .01:
            continue
        za, zb = floor_at(a), floor_at(b)
        if Y0 <= a and b <= Y1:
            rows = [(za, zb), (.47, .47), (rail_z(a), rail_z(b))]
        else:
            rows = [(za, zb), (rail_z(a), rail_z(b))]
        for (z0, z1), (z2, z3) in zip(rows, rows[1:]):
            panel(B, IN, V(sg * inner(a, z0), a, z0), V(sg * inner(b, z1), b, z1), V(sg * inner(b, z3), b, z3), V(sg * inner(a, z2), a, z2), (2.4, .6), (-sg, 0, .1), off=i * .4)
    A.bent(B, TI, [V(sg * max(.03, rail_w(y) - .035), y, rail_z(y) + .02) for y in YS], .06, .15, Z, skip=(1,))
deck(B, DE, lambda y: inner(y, FL(y)) + .02, FL, Y0, Y1, 1.4, 1.6)
deck(B, DE, lambda y: inner(y, BOW_Z(y)) + .02, BOW_Z, -8.05, Y0, 1.4, 1.0)
deck(B, DE, lambda y: inner(y, STERN_Z(y)) + .02, STERN_Z, Y1, 8.45, 1.4, 1.25)
for y, f, n in ((Y0, BOW_Z, 1), (Y1, STERN_Z, -1)):                  # the bulkhead under the edge of each deck, and its beam
    w0, w1 = inner(y, .02), inner(y, f(y))
    panel(B, IN, V(-w0, y, .02), V(w0, y, .02), V(w1, y, f(y)), V(-w1, y, f(y)), (2.4, .6), (0, n, 0))
    beam(B, TI, V(-w1, y + n * .03, f(y) - .03), V(w1, y + n * .03, f(y) - .03), .10, .12)

# ------------------------------------------------------------------ keel, bow post, stern post
keel = [V(0, -8.55, -.70), V(0, -7.4, -.80), V(0, 0, -.84), V(0, 4.8, -.82), V(0, 5.9, -.70), V(0, 6.6, -.40), V(0, 7.2, .08), V(0, 7.75, .66), V(0, 8.25, 1.28), V(0, 8.62, 1.86)]
A.bent(B, TA, keel[:6], .13, .20, X)
post_s = keel[5:] + [V(0, 8.86, 2.42), V(0, 8.95, 2.92), V(0, 8.86, 3.38), V(0, 8.60, 3.72), V(0, 8.26, 3.86), V(0, 7.95, 3.78), V(0, 7.80, 3.56), V(0, 7.86, 3.37), V(0, 8.02, 3.33), V(0, 8.10, 3.45)]
k = len(post_s)
horn(B, TI, post_s, [lerp(.24, .15, i / (k - 1)) for i in range(k)], [.20, .26, .30, .34, .36, .36, .34, .31, .27, .23, .20, .17, .15, .13, .11][:k])
post_b = [V(0, -8.98, -.80), V(0, -8.86, -.62), V(0, -8.66, -.30), V(0, -8.50, .08), V(0, -8.42, .55), V(0, -8.40, 1.05), V(0, -8.40, 1.8), V(0, -8.38, 2.7), V(0, -8.33, 3.6), V(0, -8.24, 4.28),
          V(0, -8.09, 4.66), V(0, -7.87, 4.86), V(0, -7.65, 4.84), V(0, -7.52, 4.68), V(0, -7.56, 4.52), V(0, -7.69, 4.50)]
k = len(post_b)
horn(B, TI, post_b, [lerp(.22, .15, i / (k - 1)) for i in range(k)], [.12, .22, .34, .38, .36, .34, .31, .28, .25, .22, .20, .18, .16, .15, .13, .11])
A.prism(B, TA, [V(0, -8.75, -.72), V(0, -8.2, -.80), V(0, -7.1, -.74), V(0, -7.3, -.60), V(0, -8.05, -.30), V(0, -8.42, .10), V(0, -8.52, -.20)], X * .12)      # the plain forefoot
A.prism(B, TA, [V(0, 5.2, -.68), V(0, 5.3, -.80), V(0, 7.35, -.78), V(0, 6.98, -.52), V(0, 6.82, -.22)], X * .11)                                               # her heel
for z in (.98, 1.86):                                                # the two collars on the bow post
    for q in (-.055, .055):
        lathe(B, RO, V(0, -8.40, z + q - .045), Z, X, [(0, .125, .200), (.045, .150, .225), (.09, .125, .200)], sides=8)
for c, r in ((post_b[-1], .085), (post_s[-1], .095)):                # the eye of each curl
    lathe(B, TI, c - X * .095, X, Y, [(0, 0, 0), (.001, r, r), (.189, r, r), (.19, 0, 0)], sides=8)

# ------------------------------------------------------------------ painted eyes, on the bow alone
for sg in (1, -1):
    ey, ez = -6.95, .62
    on = lambda u, v, o: V(sg * (skin(ey + u, ez + v) + o), ey + u, ez + v)
    rd = lambda a, b, n: [(a * math.cos(2 * math.pi * i / n), b * math.sin(2 * math.pi * i / n)) for i in range(n)]
    alm = lambda a, b, n: [(p, q * (1 - .55 * abs(p / a) ** 3)) for p, q in rd(a, b, n)]
    for cat, a, b, o, n, f in ((RU, .43, .235, .030, 16, alm), (EW, .355, .175, .042, 14, alm), (BL, .145, .145, .054, 12, rd), (DK, .072, .072, .064, 8, rd)):
        q = f(a, b, n)
        for i in range(n):
            quad(B, cat, [on(*q[i], o), on(*q[(i + 1) % n], o), on(0, 0, o)], (sg, -.3, 0))

# ------------------------------------------------------------------ inside her: ribs, thwarts, the plank down the middle
N, GAP, C0 = 15, .74, .20
PX, PZ = 1.47, .80                                                   # the ports: out from the middle, up from the water
oy = lambda i: (i - (N - 1) / 2) * GAP + C0
seat = lambda i: oy(i) - .53                                         # a rower faces the stern, his bench ahead of his port
MY = .5 * (seat(7) + seat(8))                                        # the mast stands between two benches
for sg in (1, -1):
    for i in range(N + 1):                                           # ribs, between the ports
        y = oy(i) - GAP / 2
        if not Y0 + .1 < y < Y1 - .1:
            continue
        p = [V(sg * (inner(y, z) - .025), y, z) for z in (.03, .55, rail_z(y) - .02)]
        A.bent(B, TI, p, .055, .08, Y, skip=(2 if sg > 0 else 3,))
    A.bent(B, TI, [V(sg * (inner(y, .61) - .03), y, .61) for y in (-5.95, -4.6, -3, 0, 3, 4.6, 5.85)], .07, .09, Z, skip=(1, 3 if sg > 0 else 2))                         # the shelf the thwarts rest on
for i in range(N):
    y = seat(i)
    w = inner(y, .67) - .01
    B.tone = A.rng.uniform(.88, 1.1)
    beam(B, TI, V(-w, y, .675), V(w, y, .675), .235, .055, ends=False)
    B.tone = 1.0
    box(B, TI, (0, y, .345), (.07, .09, .63), skip=(0, 1))
    yb = y + .70                                                     # what he braces his feet on
    if yb < Y1 - .1:
        for sg in (1, -1):
            beam(B, TI, V(sg * .30, yb, .28), V(sg * (inner(yb, .28) - .02), yb, .28), .05, .10, up=V(0, -.6, 1), ends=False)
for a, b in ((Y0 + .02, MY - .24), (MY + .24, Y1 - .02)):            # the gang plank, two boards wide
    for sg in (1, -1):
        B.tone = A.rng.uniform(.92, 1.08)
        post(B, TI, V(sg * .115, a, .73), V(sg * .115, b, .73), .215, .05)
        B.tone = 1.0
box(B, TI, (0, MY, .715), (.74, .46, .13))                           # the mast's partners
box(B, TI, (0, MY, .11), (.46, 1.10, .20), skip=(0,))                # and its step

# ------------------------------------------------------------------ the oars
TIP, DIP = 4.60, -.36


def oar(P, y, tone):
    P.tone = tone
    a, b = V(PX - 1.06, y, PZ + 1.06 * (PZ - DIP) / (TIP - PX)), V(TIP, y, DIP)
    d = (b - a).normalized()
    L = (b - a).length
    n = Y.cross(d).normalized()
    tube(P, WN, [a, a + d * .32], [.021, .023], sides=5, caps=(True, False))                  # the grip, pale and smooth from hands
    tube(P, OA, [a + d * .30, a + d * (L - .92)], [.043, .028], sides=5, caps=(True, False))
    prof = [(1.02, .026), (.55, .088), (.10, .092), (0, .045)]                  # a leaf, upright to the stroke
    L0 = [(a + d * (L - q), w) for q, w in prof]
    for f in (1, -1):
        for (p, w0), (q, w1) in zip(L0, L0[1:]):
            for s in (1, -1):
                quad(P, OA, [p + Y * f * .022, q + Y * f * .020, q + n * s * w1 + Y * f * .006, p + n * s * w0 + Y * f * .006], Y * f)
    lathe(P, LE, a + d * ((PX - .14 - a.x) / d.x), d, Y, [(0, .057, .057), (.28, .052, .052)], sides=5)            # the leather where it rubs
    P.tone = 1.0


oars = {}
for sg, side in ((1, "left"), (-1, "right")):
    P = Part("oars-" + side)
    for i in range(N):
        y = oy(i)
        oar(P, y, A.rng.uniform(.88, 1.10))
        for z, x, o in ((PZ, skin(y, PZ), 1), (PZ, inner(y, PZ), -1)):             # the port: a dark oval in a wooden ring, inside and out
            c = V(sg * x, y, z)
            s = X * sg * o
            lathe(B, TI, c + s * .008, s, Y, [(0, .175, .118), (.034, .130, .084)], sides=8 if o > 0 else 6)
            A.poly(B, DK, [c + s * .014 + Y * .13 * math.cos(q) + Z * .084 * math.sin(q) for q in (2 * math.pi * j / m for m in (8 if o > 0 else 6,) for j in range(m))], s)
        lathe(B, TI, V(sg * (rail_w(y) + .035), y + .13, PZ + .02), Z, X, [(0, .026, .026), (.20, .026, .026), (.22, 0, 0)], sides=4)                      # its thole pin
        tube(B, LE, [V(sg * (rail_w(y) + .035), y + .13, PZ + .13), V(sg * (rail_w(y) + .055), y + .01, PZ + .05)], [.014] * 2, sides=3)
    if sg < 0:                                                       # built to port; turned over to starboard
        for v in P.bm.verts:
            v.co.x = -v.co.x
        for f in P.bm.faces:
            f.normal_flip()
    oars["oars-" + side] = (P, (sg * PX, C0, PZ))

# ------------------------------------------------------------------ mast, yard and standing rope
MT, YZ, YL = 11.35, 9.50, 4.65
yy = MY - .24
tube(B, TI, [V(0, MY, .15), V(0, MY, 3.5), V(0, MY, 7.5), V(0, MY, MT)], [.155, .145, .118, .080], sides=8)
for z in (1.05, 3.0, 5.6, 7.9):
    band(B, V(0, MY, z), Z, lerp(.158, .092, z / 11.4), .14)
lathe(B, TI, V(0, MY, MT - .04), Z, X, [(0, .085, .085), (.05, .14, .14), (.14, .14, .14), (.19, .07, .07), (.26, .095, .095), (.40, .070, .070), (.62, 0, 0)], sides=8)
tube(B, TI, [V(-YL, yy, YZ), V(-2.6, yy, YZ), V(0, yy, YZ), V(2.6, yy, YZ), V(YL, yy, YZ)], [.050, .080, .095, .080, .050], sides=7)
for sg in (1, -1):
    lathe(B, TI, V(sg * YL, yy, YZ), X * sg, Y, [(0, .052, .052), (.03, .080, .080), (.09, .075, .075), (.13, 0, 0)], sides=7)
    for x in (.60,):
        band(B, V(sg * x, yy, YZ), X * sg, .090, .10, sides=7)
A.ring_bar(B, RO, V(0, MY - .10, YZ), Y, .20, .035, seg=8, sides=4)
A.ring_bar(B, RO, V(0, MY - .10, YZ + .03), V(.5, 1, 0), .21, .030, seg=8, sides=4)
HD = V(0, MY, MT - .12)
for sg in (1, -1):
    for x in (1.7, 3.1, 4.5):                                        # lifts
        A.rope(B, HD, V(sg * x, yy, YZ + .07), .012)
    for y in (.55, 1.30, 2.05, 2.80):                                # shrouds, all abaft the mast, clear of the sail
        f = V(sg * (inner(y) - .02), y, rail_z(y) + .04)
        A.rope(B, f.lerp(HD, .045), HD - Z * .1, .016)
        S.block(B, TI, f.lerp(HD, .040), .10)
        tube(B, RO, [f - Z * .05, f.lerp(HD, .035)], [.022] * 2, sides=3)
    A.rope(B, V(sg * (YL - .12), yy, YZ - .02), V(sg * (rail_w(6.0) - .05), 6.0, rail_z(6.0) + .05), .012)                  # braces, back to the helmsman
    box(B, TI, (sg * (rail_w(6.0) - .04), 6.0, rail_z(6.0) + .10), (.055, .30, .05))
for z, f in ((MT - .12, V(0, -7.95, rail_z(-7.95) - .02)), (MT - .12, V(0, 7.95, STERN_Z(7.95) + .20))):                   # forestay and backstay
    A.rope(B, V(0, MY, z), f, .019)
    A.knot(B, f + Z * .05, .06)

# ------------------------------------------------------------------ the black sail, set and full of wind from astern
SB = Part("sail-black")
HW, FW, ZT, ZB, CLY = 4.20, 3.55, YZ - .13, 2.50, yy - .10
NU, NV = 14, 12


def cloth(u, v):
    """u -1 to 1 across her, v 0 at the foot to 1 at the yard."""
    e = 1 - u * u
    w = lerp(FW, HW, v ** .8) - .16 * math.sin(math.pi * v)
    z = lerp(ZB + .52 * e, ZT - .035 * math.sin(u * 22) ** 2 * (v > .99), v)
    deep = 1.30 * e ** .55 * (math.sin(math.pi * (.16 + .84 * v)) ** .8 if v < 1 else 0) + .30 * (1 - v) * abs(u) ** 3
    fold = .050 * math.sin(u * 15 + v * 3) * math.sin(math.pi * min(1, v * 1.02)) * (.5 + .5 * v) + .030 * math.sin(u * 31 + 1) * v ** 2 * (v < .999)
    return V(u * w, lerp(CLY, yy, v) - deep + fold, z)


for i in range(NU):
    for j in range(NV):
        q = [cloth(-1 + 2 * (i + a) / NU, (j + b) / NV) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
        SB.smooth = True
        A.uvquad(SB, BK_, q, [(i % 2 / 2, j % 4 / 4), (i % 2 / 2 + .5, j % 4 / 4), (i % 2 / 2 + .5, j % 4 / 4 + .25), (i % 2 / 2, j % 4 / 4 + .25)], None, 1 + .10 * math.sin(i // 2 * 5.3 + 1) + .04 * math.sin(j * 2.2))
edge = [cloth(-1 + 2 * i / 10, 0) for i in range(11)] + [cloth(1, j / 7) for j in range(1, 8)]
tube(SB, RO, edge, [.024] * len(edge), sides=3)
tube(SB, RO, [cloth(-1, j / 7) for j in range(8)], [.024] * 8, sides=3)
for i in range(10):                                                  # laced to the yard
    x = lerp(-HW + .1, HW - .1, i / 9)
    A.ring_bar(SB, RO, V(x, yy, YZ - .035), X, .125, .016, seg=5, sides=3)
for i in range(5):                                                   # brails: the lines that gather her sail up, through rings down its face
    u = lerp(-.76, .76, i / 4)
    pts = [cloth(u, j / 7) - Y * .035 for j in range(8)]
    tube(SB, RO, pts, [.013] * 8, sides=3)
    for j in (1, 3, 5):
        A.ring_bar(SB, BZ, pts[j] - Y * .012, X, .044, .013, seg=4, sides=3)
for sg in (1, -1):                                                   # clews and sheets
    c = cloth(sg, 0)
    A.knot(SB, c, .07)
    A.rope(SB, c, V(sg * (rail_w(3.35) - .04), 3.35, rail_z(3.35) + .06), .017)
    box(B, TI, (sg * (rail_w(3.35) - .04), 3.35, rail_z(3.35) + .10), (.055, .30, .05))

# ------------------------------------------------------------------ the white sail, folded and forgotten on the stern deck
SW = Part("sail-white")
WC = V(-.24, 6.80, 0)
WC.z = STERN_Z(6.80)
TILT = math.atan((STERN_Z(7.4) - STERN_Z(6.45)) / .95)
RX = A.Matrix.Rotation(TILT, 3, "X")


def fold(cz, hx, hy, h, yaw, off, tone, seed):
    """One fold of the pile: a flat cushion of cloth, its long edges round, creased."""
    n, q = 14, 7.0
    R = RX @ A.Matrix.Rotation(yaw, 3, "Z")
    rows = []
    for t, k in ((-.5, .93), (-.22, 1.0), (.22, 1.0), (.5, .93), (.62, .55)):
        ring = []
        for i in range(n):
            a = 2 * math.pi * (i + .5) / n
            m = (abs(math.cos(a)) ** q + abs(math.sin(a)) ** q) ** (-1 / q) * k
            w = .020 * math.sin(a * 5 + seed * 2.1) + .014 * math.sin(a * 9 + seed)
            s = .30 * abs(math.sin(a)) ** 6                          # the short ends sag
            ring.append(WC + R @ V(off[0] + math.cos(a) * m * (hx + w), off[1] + math.sin(a) * m * (hy + w), cz + h * t - s * h + .012 * math.sin(a * 7 + seed * 3) * (abs(t) > .3)))
        rows.append(ring)
    c = WC + R @ V(off[0], off[1], cz)
    SW.smooth = True
    for j, (p, r) in enumerate(zip(rows, rows[1:])):
        for i in range(n):
            i1 = (i + 1) % n
            A.uvquad(SW, WS, [p[i], p[i1], r[i1], r[i]], [(i % 3 / 3, j / 4), (i % 3 / 3 + .333, j / 4), (i % 3 / 3 + .333, j / 4 + .25), (i % 3 / 3, j / 4 + .25)], (p[i] + r[i1]) / 2 - c, tone * (.80 if j == 0 else 1))
    top = c + R @ V(0, 0, h * .66)
    for i in range(n):
        A.uvquad(SW, WS, [rows[-1][i], rows[-1][(i + 1) % n], top], [(.1, .1), (.5, .1), (.3, .8)], Z, tone)
    SW.smooth = False


for i, (hx, hy, yaw, ox, oy_) in enumerate(((.50, .76, .02, 0, 0), (.485, .75, -.05, .02, .01), (.495, .73, .04, -.03, -.02), (.47, .74, -.02, .02, .02), (.46, .70, .10, -.01, -.02))):
    fold(.052 + i * .092, hx * .88, hy * .82, .094, yaw, (ox, oy_), .93 + .05 * (i % 2) + .02 * i, i + 1)
# one corner has slipped off the pile and lies over its edge onto the boards
u0 = [(0, .10, .515), (0, .30, .520), (0, .47, .50), (0, .56, .40), (0, .60, .24), (0, .66, .09), (0, .80, .035), (0, .97, .025)]
cl = []
for i, (_, x, z) in enumerate(u0):
    t = i / (len(u0) - 1)
    w = lerp(.52, .12, t ** 1.6)
    cl.append([WC + RX @ V(x * .92 + .02 * math.sin(k * 2 + i), .16 + (k / 6 - .5) * 1.7 * w + .16 * t, max(.018, z + .028 * math.sin(k * 2.6 + i * .7) * (.4 + t))) for k in range(7)])
SW.smooth = True
for i, (p, r) in enumerate(zip(cl, cl[1:])):
    for k in range(6):
        for s in (1, -1):
            A.uvquad(SW, WS, [v + V(.006, 0, .006) * s for v in (p[k], p[k + 1], r[k + 1], r[k])], [(k / 6, i / 7), (k / 6 + 1 / 6, i / 7), (k / 6 + 1 / 6, i / 7 + 1 / 7), (k / 6, i / 7 + 1 / 7)], V(.7, 0, .7) * s, 1.04)
SW.smooth = False
for off, L in ((-.36, .44), (.32, .44)):                             # tied round twice
    pts = [(-L - .035, .0), (-L - .035, .40), (-L + .10, .525), (0, .550), (L - .10, .525), (L + .035, .40), (L + .035, .0)]
    tube(SW, RO, [WC + RX @ V(x, off + .02 * math.sin(i), z) for i, (x, z) in enumerate(pts)], [.020] * 7, sides=4)
A.knot(SW, WC + RX @ V(-.12, .32, .56), .05)

# ------------------------------------------------------------------ the steering oar, on her port quarter
ST_ = Part("steer")
a, b = V(.909, 6.227, 2.44), V(1.52, 8.80, -1.02)
d = (b - a).normalized()
L = (b - a).length
tube(ST_, OA, [a, a + d * .5, a + d * 1.2, a + d * (L - 1.7), a + d * (L - .3)], [.040, .048, .060, .056, .034], sides=7, caps=(True, True))
n = d.cross(X).normalized()
pr = [(1.95, .055), (1.62, .150), (1.25, .215), (.50, .235), (.14, .195), (0, .09)]
for f in (1, -1):
    for (q0, w0), (q1, w1) in zip(pr, pr[1:]):
        p0, p1 = a + d * (L - q0), a + d * (L - q1)
        for s0, s1 in ((-1, 0), (0, 1)):
            t = lambda s: X * f * (.046 if s == 0 else .013)
            quad(ST_, OA, [p0 + n * s0 * w0 + t(s0), p1 + n * s0 * w1 + t(s0), p1 + n * s1 * w1 + t(s1), p0 + n * s1 * w0 + t(s1)], X * f)
tube(ST_, TI, [a + d * .16, a + d * .16 - X * .46 - Z * .04], [.030, .024], sides=6, caps=(True, True))      # the tiller
SY = 6.92
PV = a + d * ((SY - a.y) / d.y)                                      # where the oar crosses the beam that holds it
beam(B, TI, V(rail_w(SY) - .40, SY, PV.z - .02), V(PV.x + .13, SY, PV.z - .02), .12, .13)
box(B, TI, (PV.x + .10, SY, PV.z + .12), (.07, .11, .26))
for q in (-.10, .06):
    band(B, PV + d * q, d, .078, .10)
box(B, TI, (rail_w(SY) - .06, SY, rail_z(SY) + .06), (.13, .26, .10))

# ------------------------------------------------------------------ what lies about in her
for sg in (1, -1):                                                   # mooring posts at the bow and stern
    for y in (-6.62, 7.62):
        z = floor_at(y)
        c = V(sg * (inner(y, z) - .07), y, z)
        lathe(B, TI, c, Z, X, [(0, .058, .058), (rail_z(y) - z + .16, .058, .058), (rail_z(y) - z + .19, .080, .080), (rail_z(y) - z + .30, .080, .080), (rail_z(y) - z + .36, 0, 0)], sides=7)
for x, y, yaw in ((.20, -7.05, .3), (-.22, -6.78, -.5)):              # two stone anchors: a slab with a hole for the rope and one for a wooden fluke
    z = BOW_Z(y) + .075
    R = A.Matrix.Rotation(yaw, 3, "Z")
    o = V(x, y, z)
    A.prism(B, ST, [o + R @ V(p, q, 0) for p, q in ((-.21, -.26), (.21, -.26), (.17, .10), (.09, .27), (-.09, .27), (-.17, .10))], Z * .13)
    A.ring_bar(B, RO, o + R @ V(0, .25, .04), R @ V(1, 0, .3), .085, .020, seg=7, sides=4)
    beam(B, TI, o + R @ V(-.32, -.14, .08), o + R @ V(.32, -.14, .08), .055, .055)
A.coil(B, RO, V(.0, -7.55, BOW_Z(-7.55) + .05), Z, .19, .032, 2, 8)
A.coil(B, RO, V(.0, -7.55, BOW_Z(-7.55) + .13), Z, .12, .030, 1, 8)


def jar(c, s=1.0, lean=(0, 0, 1), tone=1.0):
    """A wine jar with two handles, standing on its toe in a ring of straw."""
    ax = V(*lean).normalized()
    B.tone, was, B.smooth = tone, B.smooth, True
    lathe(B, CL, c, ax, X, [(0, .03 * s, .03 * s), (.06 * s, .05 * s, .05 * s), (.25 * s, .150 * s, .150 * s), (.43 * s, .145 * s, .145 * s), (.53 * s, .055 * s, .055 * s), (.68 * s, .068 * s, .068 * s), (.68 * s, 0, 0)], sides=8)
    B.smooth, B.tone = was, 1.0
    for sg in (1, -1):
        tube(B, CL, [c + ax * .64 * s + X * sg * .05 * s, c + ax * .63 * s + X * sg * .13 * s, c + ax * .47 * s + X * sg * .13 * s], [.015 * s] * 3, sides=4)


for x, y, q in ((-.42, 5.72, .1), (-.76, 5.70, -.1), (.44, 5.73, .05), (.80, 5.68, -.1)):          # stores, under the edge of the stern deck
    jar(V(x, y, .03), .98, (q, .10, 1), A.rng.uniform(.88, 1.1))
for x, y, s, yaw in ((-.55, -5.78, (.60, .42, .34), .1), (.35, -5.80, (.66, .40, .30), -.1), (.92, -5.74, (.40, .36, .32), .2)):
    BK.sack(B, V(x, y, .02 + s[2] / 2), s, yaw, A.rng.uniform(.88, 1.08))
la, lb = V(-(rail_w(6.05) - .10), 6.05, rail_z(6.05) + .10), V(-(rail_w(7.75) - .10), 7.75, rail_z(7.75) + .12)             # the landing ladder, lashed along her starboard quarter
up = V(.55, 0, .84)
for s in (0, 1):
    post(B, TI, la + up * .30 * s, lb + up * .30 * s, .05, .045, up=Z)
for i in range(6):
    p = la.lerp(lb, (i + .5) / 6)
    tube(B, TI, [p, p + up * .30], [.016] * 2, sides=4)

# ------------------------------------------------------------------ wear: paint alone, and only where something caused it
def recolour(P, f, to):
    """Move a face to another material; faces that carry their own texture coordinates keep their place in the tile."""
    u0, v0, u1, v1 = A.bh.tile_uv_rect(A.W.TILE[f[P.cl]])
    p0, q0, p1, q1 = A.bh.tile_uv_rect(A.W.TILE[to])
    if f[P.keep]:
        for l in f.loops:
            t = l[P.uv].uv
            l[P.uv].uv = (p0 + (t.x - u0) / (u1 - u0) * (p1 - p0), q0 + (t.y - v0) / (v1 - v0) * (q1 - q0))
    f[P.cl] = to


B.bm.normal_update()
for f in B.bm.faces:
    m = f.calc_center_median()
    if f[B.cl] == TI and f.normal.z > .62 and m.z > .45:             # sun, on what faces the sky: rails, benches, the gang plank, the curls, the yard
        recolour(B, f, SI)
    elif f[B.cl] == TI and m.y < -8.2 and m.z < .12:                 # the foot of the bow post is tarred with the hull
        recolour(B, f, TA)
    elif f[B.cl] == TA and m.z < -.62 and f.normal.z < -.6:           # beaches, along the bottom of the keel: the tar is gone and the wood shows
        recolour(B, f, TI)
        f[B.tl] *= .62
i0 = 6                                                               # a repair: one new plank let into her port side, and its pegs
for i in (i0, i0 + 1):
    q = [H.pt(j, 0, 1, .020).lerp(H.pt(j, 1, 1, .024), t) for j, t in ((i, .94), (i + 1, .94), (i + 1, .54), (i, .54))]
    B.tone = 1.0
    panel(B, WN, *q, (2.4, .5), X, jitter=.02, off=i * .7)
for u, v in ((-.36, .30),):                                          # and a patch on the black sail, sewn on from ahead
    for a_ in range(2):
        for b_ in range(2):
            q = [cloth(u + (a_ + p) * .105, v + (b_ + r) * .060) - Y * .022 for p, r in ((0, 0), (1, 0), (1, 1), (0, 1))]
            SB.smooth = True
            A.uvquad(SB, FA, q, [((a_ + p) / 2, (b_ + r) / 2) for p, r in ((0, 0), (1, 0), (1, 1), (0, 1))], -Y, 1.0)
            SB.smooth = False

# ------------------------------------------------------------------ the far copy
F = Part("black-sail-ship-far")
FH = Hull([-8.3, -7.5, -5.9, -3.2, 2.8, 5.5, 7.0, 8.1, 8.78], girth)
FH.strip(F, 0, 1, TI, 1, .01, tile=(30, 1))
FH.strip(F, 1, 2, RU, 1, .012, tile=(30, 1))
FH.strip(F, 2, 4, TA, 1, tile=(30, 3))
FH.strip(F, 4, 6, TA, 1, 0, .88, tile=(30, 3))
for sg in (1, -1):
    for a_, b_ in zip([-8.0, -5.9, -2, 2, 5.5], [-5.9, -2, 2, 5.5, 8.4]):
        quad(F, IN, [V(sg * inner(a_, .3), a_, .25), V(sg * inner(b_, .3), b_, .25), V(sg * inner(b_), b_, rail_z(b_)), V(sg * inner(a_), a_, rail_z(a_))], (-sg, 0, .1))
deck(F, IN, lambda y: inner(y) + .03, lambda y: .42, Y0, Y1, 4.4, 6.1)
deck(F, DE, lambda y: inner(y) + .03, BOW_Z, -8.0, Y0, 4.4, 2)
deck(F, DE, lambda y: inner(y) + .03, STERN_Z, Y1, 8.4, 4.4, 1.3)
A.bent(F, TI, [post_s[i] for i in (0, 2, 4, 6, 8, 10, 12, 13)], .24, .16, X)
A.bent(F, TI, [post_b[i] for i in (0, 2, 4, 6, 8, 10, 12, 14)], .24, .16, X)
for sg in (1, -1):                                                   # no oars on it: she is seen from afar only at her mooring, with them in
    quad(F, EW, [V(sg * (skin(-7.3, .62) + .05), -7.3, .62), V(sg * (skin(-6.95, .8) + .05), -6.95, .8), V(sg * (skin(-6.6, .62) + .05), -6.6, .62), V(sg * (skin(-6.95, .45) + .05), -6.95, .45)], X * sg)
beam(F, OA, a, b - d * 1.8, .10, .10)
beam(F, OA, b - d * 1.9, b, .06, .44)
beam(F, TI, V(0, MY, .1), V(0, MY, MT + .5), .22, .22)
beam(F, TI, V(-YL, yy, YZ), V(YL, yy, YZ), .15, .15)
F.smooth = True
for i in range(8):
    for j in range(6):
        A.uvquad(F, BK_, [cloth(-1 + 2 * (i + p) / 8, (j + q) / 6) for p, q in ((0, 0), (1, 0), (1, 1), (0, 1))], [(0, 0), (1, 0), (1, 1), (0, 1)], None, 1 + .1 * math.sin(i * 5.3))
F.smooth = False
box(F, WS, WC + Z * .26, (.86, 1.22, .46), RX)

real_check = A.check
A.check = lambda c, *r: real_check({**c, "sizes": [(n, e.replace("CFG_W", repr(CFG_W)), w, t) for n, e, w, t in c["sizes"]]}, *r)
LID = Part("lid")                                                    # never drawn: the game writes only its depth, so no sea shows inside her (docs/js/vehicleform.js)
ls = [-8.4, -7.6, -6.6, -5.4, -3.6, -1.7, 0, 1.7, 3.6, 5.4, 6.6, 7.6, 8.4]
for a_, b_ in zip(ls, ls[1:]):
    quad(LID, IN, [V(inner(a_), a_, rail_z(a_) - .03), V(inner(b_), b_, rail_z(b_) - .03), V(-inner(b_), b_, rail_z(b_) - .03), V(-inner(a_), a_, rail_z(a_) - .03)], Z)
pieces = {"black-sail-ship": (B, (0, 0, 0)), **oars, "steer": (ST_, tuple(PV)), "sail-black": (SB, (0, yy, YZ)), "sail-white": (SW, tuple(WC)), "lid": (LID, (0, 0, 0))}
empties = {"helm": (.36, 6.62, STERN_Z(6.62)), "steer-axis": tuple(a), "gangway": (1.45, 5.6, rail_z(5.6)), "bow": tuple(post_b[11]), "stern": tuple(post_s[9])}
if __name__ == "__main__":
    sys.exit(0 if S.end(CFG, pieces, empties, F) else 1)
