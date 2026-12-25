"""The mooring mast, from docs/art/sheets/mooring-mast.md: a braced timber tower, and an iron cup at its head that a moored airship swings from.

    python tools/blender/airships/build_mooring_mast.py                 # writes staged/mooring-mast.glb and checks it

Pieces that move: `swivel` turns about Z with the moored ship (it carries the empty `cup`, where the ship's `nose` goes); `winch-drum` about X;
`vane` and `sock` about Z with the wind. `haul-rope` is the rope from the winch to the cup: hide it while no ship is being hauled in, or when the arm has turned.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import air_kit as A  # noqa: E402
from air_kit import CAT, Part, Vector, X, Y, Z, beam, box, lathe, tube, panel, quad  # noqa: E402

CFG = {
    "id": "mooring-mast", "seed": 8, "floor": .5,
    "materials": {
        "timber": (A.tex_grain(2.0), "#83705b", 1.2, 256),
        "brick": (A.tex_brick, "#a4664a", 1.0, 256),
        "ladder": (A.tex_grain(1.6, 22), "#927858", 1.0),
        "iron": ("iron", "#3b3c40", 0.7),
        "red": ("iron", "#964434", 0.8),
        "rope": (A.C.tex_rope, "#8a714c", 0.35),
        "ochre": ("canvas", "#c29a4b", 0.7),
        "stripe": ("canvas", "#a3523f", 0.7),
        "brass": ("iron", "#b08a4c", 0.5, 64),
        "glow": (A.tex_glass, "#eadfc4", 1.0, 64),
    },
    "stain": {"timber": (.18, 1.4), "brick": (.2, .8), "red": (.18, .5)}, "glow": ("glow",), "tris": 9000, "mb": 0.9,
    "sizes": [("vane top", "hi.z", 10.0, 0.08), ("foot across", "hi.x - lo.x", 5.05, 0.4), ("on the ground", "lo.z", 0.0, 0.01)],
}
A.begin(CFG)
TI, BK, LA, IR, RE, RO, OC, SR, BR = (CAT[n] for n in ("timber", "brick", "ladder", "iron", "red", "rope", "ochre", "stripe", "brass"))
B = Part("mooring-mast")
rr = A.rng
V = lambda *p: Vector(p)
FOOT, TOP = .50, 7.45
half = lambda z: 1.50 - (z - FOOT) / (TOP - FOOT) * 1.24                              # the middle of a post, out from the centre

# ------------------------------------------------------------------ footings and posts
for sx in (1, -1):
    for sy in (1, -1):
        c = V(sx * 1.50, sy * 1.50, 0)
        w = .40
        for n, a, b in ((V(0, -1, 0), (-w, -w), (w, -w)), (V(1, 0, 0), (w, -w), (w, w)), (V(0, 1, 0), (w, w), (-w, w)), (V(-1, 0, 0), (-w, w), (-w, -w))):
            panel(B, BK, c + V(*a, 0), c + V(*b, 0), c + V(*b, .42), c + V(*a, .42), (1.0, .72), n, off=rr.uniform(0, 1))
        box(B, BK, c + Z * .46, (.86, .86, .08))
        p, q = c + Z * FOOT, V(sx * half(TOP), sy * half(TOP), TOP)
        B.tone = rr.uniform(.92, 1.08)
        A.post(B, TI, p, q, .32, .32, up=Y)
        B.tone = 1.0
        d = (q - p).normalized()
        u = (Y - d * d.y).normalized()
        R = A.Matrix((d.cross(-u), u, d)).transposed()
        lift = lambda z: p + d * ((z - FOOT) / d.z)
        box(B, IR, lift(FOOT + .03), (.46, .46, .06), rot=R)
        for z, h in ((FOOT + .24, .40), (3.55, .85)):
            m = lift(z)
            box(B, IR, m, (.10 if h > .5 else .34, .355, h), rot=R)
            box(B, IR, m, (.355, .10 if h > .5 else .34, h), rot=R)
            for dz in (-h * .36, 0, h * .36):
                for ax in (X, Y):
                    s = sx if ax is X else sy
                    A.rivet(B, IR, m + d * dz + (R @ ax) * s * .178, (R @ ax) * s, .055, .025)
        for ax in (X, Y):                                                       # a bracket under each end of the gallery
            o = V(sx * half(4.2), sy * half(4.2), 4.2)
            beam(B, TI, o, o + ax * (sx if ax is X else sy) * .52 + Z * .66, .13, .13, up=(Y if ax is X else X))


def onface(k, s, z, out=0.0):
    """A point on one of the four sides: k = which, s = -1 to 1 between the posts."""
    h = half(z)
    x, y = s * h, -(h + out)
    for _ in range(k):
        x, y = -y, x
    return V(x, y, z)


for k in range(4):                                                              # girts and crossed braces, side by side with the posts
    up = (Y, X, Y, X)[k]
    beam(B, TI, onface(k, -1, 3.05), onface(k, 1, 3.05), .16, .18)
    beam(B, TI, onface(k, -1, 3.12, .04), onface(k, 1, 4.70, .04), .13, .08, up=Z)
    beam(B, TI, onface(k, 1, 3.12, -.05), onface(k, -1, 4.70, -.05), .13, .08, up=Z)
    m = onface(k, 0, 3.92, .10)
    A.rivet(B, IR, m, onface(k, 0, 0, 1) - onface(k, 0, 0), .10, .05)
    beam(B, TI, onface(k, -1, 6.72), onface(k, 1, 6.72), .14, .14)

# ------------------------------------------------------------------ the gallery, five metres up
G = 5.0
for s in (1, -1):
    beam(B, TI, (-1.36, s * (half(G) + .02), G - .20), (1.36, s * (half(G) + .02), G - .20), .16, .18)
    beam(B, TI, (s * (half(G) + .02), -1.36, G - .19), (s * (half(G) + .02), 1.36, G - .19), .16, .16)
n = 11
for i in range(n):                                                              # floorboards, cut round the posts
    x = -1.4 + 2.8 * (i + .5) / n
    B.tone = rr.uniform(.86, 1.1)
    box(B, TI, (x, 0, G - .055), (2.8 / n - .015, 2.8, .055))
B.tone = 1.0
for s in (1, -1):
    box(B, TI, (0, s * 1.42, G - .06), (2.92, .06, .16))
    box(B, TI, (s * 1.42, 0, G - .06), (.06, 2.80, .16))
RP = [(-.42, 1.30), (-1.30, 1.30), (-1.30, 0), (-1.30, -1.30), (0, -1.30), (1.30, -1.30), (1.30, 0), (1.30, 1.30), (.42, 1.30)]
for x, y in RP:
    box(B, IR, (x, y, G + .06), (.15, .15, .14), skip=(0,))
    tube(B, LA, [(x, y, G), (x, y, G + .98)], [.05, .045], sides=6, caps=(False, True))
    A.knot(B, V(x, y, G + 1.02), .075)
for (x0, y0), (x1, y1) in zip(RP, RP[1:]):
    for z in (.94, .50):
        A.rope(B, (x0, y0, G + z), (x1, y1, G + z), .026, sag=.10, n=4)

# ------------------------------------------------------------------ the ladder up the back
l0, l1 = V(0, 2.72, .02), V(0, 1.40, G + .02)
ld = (l1 - l0).normalized()
for s in (1, -1):
    A.post(B, LA, l0 + X * s * .25, l1 + ld * .98 + X * s * .25, .06, .10, up=Y, size=(2.0, .5))
for i in range(18):
    p = l0 + ld * (.30 + i * .30)
    if p.z < G + .9:
        beam(B, LA, p - X * .24, p + X * .24, .055, .04, ends=False)
for s in (1, -1):
    box(B, IR, (s * .25, 1.46, G - .06), (.10, .10, .08))

# ------------------------------------------------------------------ the iron cap, the lantern and the pole the sock flies from
lathe(B, IR, (0, 0, TOP - .10), Z, X, [(0, .50, .50), (.10, .50, .50), (.12, .44, .44), (.22, .40, .40), (.24, .34, .34), (.55, .30, .30), (.56, .36, .36), (.62, .36, .36), (.65, .16, .16), (1.08, .11, .11), (1.09, .21, .21), (1.18, .21, .21)], sides=16, caps=(True, True))
Gp = Part("lamp")
A.lantern(B, (0, 0, 8.52), 1.45)
tube(B, IR, [(0, 0, 9.22), (0, 0, 9.55)], [.035, .03], sides=6, caps=(True, True))
W = Part("vane")
wo = (0, 0, 9.52)
tube(W, IR, [(0, 0, 9.50), (0, 0, 9.82)], [.045, .03], sides=6, caps=(True, True))
lathe(W, IR, (0, 0, 9.80), Z, X, [(0, .025, .025), (.02, .06, .06), (.20, 0, 0)], sides=4)
tube(W, IR, [(-.52, 0, 9.68), (.40, 0, 9.68)], [.022] * 2, sides=5, caps=(True, True))
A.prism(W, IR, [(-.74, 0, 9.68), (-.50, 0, 9.79), (-.54, 0, 9.68), (-.50, 0, 9.57)], (0, .03, 0))
A.prism(W, IR, [(.30, 0, 9.68), (.42, 0, 9.80), (.68, 0, 9.80), (.58, 0, 9.68), (.68, 0, 9.56), (.42, 0, 9.56)], (0, .025, 0))
PX = V(1.16, 1.12, 0)
tube(B, LA, [PX + Z * (G - .2), PX + Z * 9.0], [.055, .035], sides=6, caps=(True, True))
for z in (G + .15, G + .98):
    lathe(B, IR, PX + Z * z, Z, X, [(0, .075, .075), (.08, .075, .075)], sides=6, caps=(True, True))
A.rope(B, PX + V(-.03, .06, 5.9 + .4), PX + V(0, .05, 8.8), .012)
lathe(B, IR, PX + Z * 9.0, Z, X, [(0, .05, .05), (.05, .05, .05), (.10, 0, 0)], sides=6)
S = Part("sock")
so = PX + Z * 8.66
for z in (.26, -.26):
    tube(S, IR, [so + Z * z + V(0, 0, 0), so + V(.10, 0, z * 1.05)], [.018] * 2, sides=4)
    lathe(S, IR, so + Z * (z - .03), Z, X, [(0, .06, .06), (.06, .06, .06)], sides=6, caps=(True, True))
rows = [(0, 0, .29), (.42, .02, .275), (.84, -.05, .245), (1.24, -.20, .205), (1.60, -.42, .16), (1.92, -.64, .11)]
A.ring_bar(S, IR, so + X * .10, X, .285, .02, seg=14, sides=4)
S.smooth = True
N = 12
for i, ((a, za, ra), (b, zb, rb)) in enumerate(zip(rows, rows[1:])):
    for inside in (0, 1):
        k = .985 if inside else 1
        S.tone = .72 if inside else 1.0
        for j in range(N):
            f = lambda x, z, r, t: so + V(.10 + x, r * k * math.cos(t), z + r * k * math.sin(t))
            t0, t1 = 2 * math.pi * j / N, 2 * math.pi * (j + 1) / N
            q = [f(a, za, ra, t0), f(b, zb, rb, t0), f(b, zb, rb, t1), f(a, za, ra, t1)]
            m = sum(q, Vector()) / 4 - (so + V(.10 + (a + b) / 2, 0, (za + zb) / 2))
            quad(S, SR if i % 2 else OC, q, m * (-1 if inside else 1))
S.tone = 1.0

# ------------------------------------------------------------------ the swivel: a ring that turns round the cap, its arm and the cup
SW = Part("swivel")
ZR = 7.70
CUP = V(0, -1.80, 6.80)
A.ring_bar(SW, IR, (0, 0, ZR), Z, .80, .055, seg=24, sides=6)
lathe(SW, IR, (0, 0, ZR - .09), Z, X, [(0, .345, .345), (0, .43, .43), (.18, .43, .43), (.18, .345, .345)], sides=16)
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    d = V(math.cos(a), math.sin(a), 0)
    tube(SW, IR, [d * .40 + Z * ZR, d * .80 + Z * ZR], [.04] * 2, sides=5)
back = CUP + V(0, .52, 0)
for s in (1, -1):
    tube(SW, IR, [V(s * .22, -.76, ZR), V(s * .20, -.98, ZR - .22), back + V(s * .12, 0, .10)], [.05] * 3, sides=6, caps=(True, True))
tube(SW, IR, [V(0, -.64, ZR), V(0, -.98, 6.98), back + V(0, .0, -.06)], [.045] * 3, sides=6, caps=(True, True))
box(SW, IR, (0, -.67, ZR), (.60, .16, .16))
lathe(SW, IR, back + Y * .08, -Y, X, [(0, .13, .13), (.07, .20, .20), (.14, .20, .20)], sides=10, caps=(True, False))
C_ = back
prof = [(.05, .18), (.14, .34), (.28, .43), (.55, .46), (.90, .42)]
lathe(SW, RE, C_, -Y, X, [(a, r, r) for a, r in prof], sides=16, caps=(True, False))
SW.tone = .55
lathe(SW, RE, C_, -Y, X, [(.90, .42, .42), (.90, .375, .375), (.55, .41, .41), (.20, .25, .25), (.14, 0, 0)], sides=16)
SW.tone = 1.0
for a in (.30, .55, .86):
    A.ring_bar(SW, IR if a == .55 else RE, C_ - Y * a, Y, {.30: .44, .55: .465, .86: .43}[a], .028, seg=18, sides=4)
for k in range(8):
    t = 2 * math.pi * (k + .5) / 8
    A.rivet(SW, IR, C_ + V(.462 * math.cos(t), -.70, .462 * math.sin(t)) * 1.0, (math.cos(t), 0, math.sin(t)), .05, .03)
WH = V(0, -1.62, 6.16)
for s in (1, -1):
    box(SW, IR, WH + V(s * .065, 0, .10), (.025, .10, .34))
lathe(SW, IR, WH - X * .045, X, Y, [(0, .13, .13), (.02, .13, .13), (.045, .09, .09), (.07, .13, .13), (.09, .13, .13)], sides=12, caps=(True, True))

# ------------------------------------------------------------------ the winch, and the rope it hauls a ship in with
WI = V(0, -1.36, .74)
for s in (1, -1):
    for dy in (-.36, .36):
        beam(B, IR, WI + V(s * .42, dy, -.72), WI + V(s * .42, dy * .12, .06), .07, .05, up=X)
    beam(B, IR, WI + V(s * .42, -.40, -.69), WI + V(s * .42, .40, -.69), .09, .06)
    lathe(B, IR, WI + X * (s * .42 - .05), X, Y, [(0, .09, .09), (.10, .09, .09)], sides=8, caps=(True, True))
for dy in (-.32, .32):
    beam(B, IR, WI + V(-.42, dy, -.64), WI + V(.42, dy, -.64), .05, .05)
D = Part("winch-drum")
lathe(D, LA, WI - X * .33, X, Y, [(0, .19, .19), (.66, .19, .19)], sides=10)
for s in (1, -1):
    lathe(D, IR, WI + X * (s * .32 - .02), X, Y, [(0, .36, .36), (.04, .36, .36)], sides=16, caps=(True, True))
A.coil(D, RO, WI, X, .235, .043, turns=7, seg=12, gap=.084)
tube(D, IR, [WI - X * .58, WI + X * .66], [.035] * 2, sides=6, caps=(True, True))
beam(D, IR, WI + X * .64, WI + V(.64, .10, .34), .05, .035, up=X)
tube(D, LA, [WI + V(.62, .10, .33), WI + V(.88, .10, .33)], [.032] * 2, sides=6, caps=(True, True))
H = Part("haul-rope")
tube(H, RO, [WI + V(.0, -.27, .05), WH + V(0, -.12, 0), WH + V(0, -.10, .08), WH + V(0, .0, .14), WH + V(0, .02, .30)], [.026] * 5, sides=5)
tube(H, RO, [CUP + V(0, .15, -.36), CUP + V(0, -.36, -.33), CUP + V(.02, -.50, -.50), CUP + V(.03, -.52, -1.00)], [.026] * 4, sides=5)
A.ring_bar(H, RO, CUP + V(.03, -.52, -1.08), X, .08, .022, seg=8, sides=4)

pieces = {"mooring-mast": (B, (0, 0, 0)), "swivel": (SW, (0, 0, ZR)), "winch-drum": (D, tuple(WI)), "vane": (W, wo), "sock": (S, tuple(so)), "haul-rope": (H, tuple(WI))}
empties = {"cup": (tuple(CUP), "swivel"), "lantern": (0, 0, 8.80)}
sys.exit(0 if A.end(CFG, pieces, empties) else 1)
