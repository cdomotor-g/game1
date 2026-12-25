"""Hob and Nob, the pump cart (VEH-24, proposed), from docs/art/sheets/hob-and-nob.md: a small open rail cart that two people pump along.

    python tools/blender/vehicles-3/build_hob_and_nob.py               # writes staged/hob-and-nob.glb and checks it

Z = 0 is the top of the rail; the front faces -Y. Everything that moves turns about X:
`beam` rocks 20 degrees each way on its pin; `rod` hangs from the beam and its foot rides the crank; `crank` and `gear` turn together, once a pump;
`wheels-rear` carries the small gear and turns twice, the other way; `wheels-front` rolls along; `brake` is the pedal, `bell` swings, `cargo` can be hidden.
With the crank at angle t (0 = pin at the top), pose.py gives the beam and the rod.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "airships"))
import air_kit as A  # noqa: E402
from air_kit import CAT, Part, Vector, X, Y, Z, box, beam, lathe, tube, sweep, panel, post, quad  # noqa: E402

V = lambda *p: Vector(p)
CFG = {
    "id": "hob-and-nob", "seed": 24,
    "materials": {
        "deck": (A.tex_grain(1.5, 14, .12), "#92704a", .8, 128),
        "timber": (A.tex_grain(1.5, 8, .10), "#7a5c3c", .8, 128),
        "bar": (A.tex_grain(1.3, 5, .08), "#bd8c50", .7, 128),
        "iron": ("iron", "#56514c", .6, 128),
        "steel": ("iron", "#8b8680", .5, 64),
        "red": ("iron", "#a53c2e", .7, 128),
        "brass": ("iron", "#d2a545", .4, 64),
        "canvas": ("canvas", "#cbb58c", .7, 64),
        "rope": (A.C.tex_rope, "#7d6644", .3, 64),
        "glow": (A.tex_glass, "#f4d794", .3, 64),
        "redglass": (A.tex_glass, "#d23a28", .3, 64),
    },
    "glow": ("glow", "redglass"), "stain": {"deck": (.16, .8), "timber": (.18, .9), "red": (.12, .6), "iron": (.12, .6)},
    "floor": .5, "reach": .9, "ground": -.15, "tris": 10000, "mb": 1.0,
    "sizes": [("deck and buffers long", "hi.y - lo.y", 2.86, .06), ("wheel foot on the rail", "lo.z", -.03, .01), ("beam pin height", "b['beam'][3].z", 1.65, .005),
              ("beam long", "b['beam'][1].y - b['beam'][0].y", 1.95, .06), ("crossbar wide", "b['beam'][1].x - b['beam'][0].x", .80, .02), ("wheel with its flange", "b['wheels-front'][1].z", .528, .01)],
}
A.begin(CFG)
DE, TI, BA, IR, ST, RE, BR, CA, RO, GL, RG = (CAT[n] for n in ("deck", "timber", "bar", "iron", "steel", "red", "brass", "canvas", "rope", "glow", "redglass"))
rr = A.rng
TOP, AX_Y, R, WX = .65, .66, .25, .741                       # deck top, axle from the middle, wheel radius, middle of the tread
CR = V(0, .32, .33)                                          # the crank shaft
THROW, ARM = .118, .345                                      # crank throw = ARM x sin 20
PIN = V(0, 0, 1.65)
B = Part("hob-and-nob")


def ring(P, c, ctr, r, ha, hb, n=28):
    ctr = Vector(ctr)
    pts, axes = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        d = V(0, math.cos(a), math.sin(a))
        pts.append(ctr + d * r)
        axes.append((X, d))
    sweep(P, c, pts, axes, ha, hb, closed=True)


def disc(P, c, x0, x1, ctr, r, sides=12):
    lathe(P, c, V(x0, ctr[1], ctr[2]), X, Y, [(0, r, r), (x1 - x0, r, r)], sides=sides, caps=(True, True))


def gear(P, c, ctr, r, teeth, w, spokes, hub, phase=0.0):
    """An open iron gear about X: rim, teeth, spokes, hub. r is where the teeth meet."""
    ctr = Vector(ctr)
    ring(P, c, ctr, r - .034, w / 2, .014, 20 if teeth > 20 else 12)
    for k in range(teeth):
        a = 2 * math.pi * k / teeth + phase
        d = V(0, math.cos(a), math.sin(a))
        s = V(0, -math.sin(a), math.cos(a))
        q = 2 * math.pi * r / teeth
        i, o = ctr + d * (r - .022), ctr + d * (r + .015)
        a0, a1, b1, b0 = i - s * q * .32, i + s * q * .32, o + s * q * .17, o - s * q * .17
        h = X * w / 2
        for pts, n in (((a0 + h, a1 + h, b1 + h, b0 + h), X), ((a0 - h, a1 - h, b1 - h, b0 - h), -X), ((b0 - h, b1 - h, b1 + h, b0 + h), d), ((a0 - h, b0 - h, b0 + h, a0 + h), -s), ((a1 - h, b1 - h, b1 + h, a1 + h), s)):
            quad(P, c, pts, n)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes + phase
        d = V(0, math.cos(a), math.sin(a))
        beam(P, c, ctr + d * hub * .7, ctr + d * (r - .044), .016, .030, up=X, ends=False)
    disc(P, c, ctr.x - w * .75, ctr.x + w * .75, ctr, hub)


# ------------------------------------------------------------------ deck and frame
for i in range(12):                                            # twelve planks across the cart, each its own tone, their ends not quite in line
    y0, y1 = -1.2 + i * .2 + .004, -1.0 + i * .2 - .004
    B.tone = rr.uniform(.90, 1.08)
    slot = i in (6, 7, 8)                                       # the rod's slot
    for x0, x1 in (((-.8, -.055), (.055, .8)) if slot else ((-.8, .8),)):
        j0, j1 = (rr.uniform(0, .012) if x0 < -.7 else 0), (rr.uniform(0, .012) if x1 > .7 else 0)
        post(B, DE, V(x0 + j0, (y0 + y1) / 2, TOP - .025), V(x1 - j1, (y0 + y1) / 2, TOP - .025), y1 - y0, .05, size=(1.1, .25))
    for x in (-.70, .70, -.30, .30):
        for dy in ((-.05, .05) if abs(x) > .5 else (0,)):
            A.rivet(B, IR, (x, (y0 + y1) / 2 + dy, TOP), Z, .026, .006)
B.tone = 1.0
for sg in (1, -1):                                              # sole bars: a dark channel with a row of rivets
    box(B, IR, (sg * .782, 0, .545), (.036, 2.32, .11))
    box(B, IR, (sg * .795, 0, .597), (.05, 2.32, .012))
    box(B, IR, (sg * .795, 0, .494), (.05, 2.32, .012))
    for k in range(12):
        A.rivet(B, ST, (sg * .80, -1.10 + k * .2, .565), (sg, 0, 0), .024, .010)
    box(B, TI, (sg * .30, 0, .55), (.09, 2.24, .10))
    # headstocks and buffers at both ends
    box(B, TI, (0, sg * 1.165, .515), (1.56, .07, .17))
    box(B, IR, (0, sg * 1.204, .515), (1.40, .012, .14))
    for x in (-.66, -.30, -.12, .12, .30, .66):
        for z in (.47, .56):
            A.rivet(B, ST, (x, sg * 1.21, z), (0, sg, 0), .026, .010)
    for x in (-.48, .48):
        d = Y * sg
        lathe(B, IR, V(x, sg * 1.205, .52), d, X, [(0, .075, .075), (.02, .075, .075), (.03, .05, .05), (.11, .045, .045)], sides=8, caps=(False, False))
        lathe(B, ST, V(x, sg * 1.315, .52), d, X, [(0, .03, .03), (.03, .03, .03), (.05, .085, .085), (.075, .095, .095), (.10, .08, .08), (.118, 0, 0)], sides=12)
    # the hook, and a short chain hanging from it
    tube(B, ST, [V(0, sg * 1.21, .52), V(0, sg * 1.29, .52), V(0, sg * 1.335, .50), V(0, sg * 1.335, .46), V(0, sg * 1.30, .445), V(0, sg * 1.27, .462)], [.020, .020, .019, .017, .014, .008], sides=6, caps=(True, True))
    for k in range(4):
        c = V(.012 * math.sin(k * 2), sg * (1.30 - .004 * k), .425 - .045 * k)
        A.ring_bar(B, IR, c, X if k % 2 else Y, .024, .008, seg=6, sides=3, squash=1.0)
for y in (-.92, -.40, .06, .92):                                 # cross timbers under the deck
    box(B, TI, (0, y, .55), (1.50, .08, .09), skip=(3, 5))
# axle boxes in their horn plates, hung from leaf springs, outside the wheels
for sg in (1, -1):
    for sy in (1, -1):
        c = V(sg * .815, sy * AX_Y, R)
        box(B, IR, c, (.055, .11, .13))
        box(B, ST, c + V(sg * .032, 0, 0), (.012, .075, .07))
        for dy in (-.075, .075):
            box(B, IR, c + V(-sg * .012, dy, .10), (.022, .028, .30))
        box(B, IR, c + V(-sg * .012, 0, -.075), (.022, .18, .022))
        for k, hw in enumerate((.25, .19, .13)):               # four leaves, each shorter, all bowed
            z = R + .180 - k * .020
            pts = [V(sg * .822, sy * AX_Y + hw * t, z + .055 * (hw * t / .25) ** 2) for t in ((-1, -.5, 0, .5, 1) if k == 0 else (-1, 0, 1))]
            A.bent(B, IR, pts, .015, .045, X, skip=(1,))
        box(B, ST, V(sg * .822, sy * AX_Y, R + .155), (.055, .035, .085))
        for dy in (-.25, .25):
            box(B, IR, V(sg * .822, sy * AX_Y + dy, .47), (.030, .022, .07))
            A.rivet(B, ST, V(sg * .838, sy * AX_Y + dy, .485), (sg, 0, 0), .026, .012)
# the crank shaft's bearings, hung from the two long timbers
for sg in (1, -1):
    x = sg * .30
    for dy in (-.13, .13):
        beam(B, IR, V(x, CR.y + dy, .51), V(x, CR.y + dy * .25, CR.z + .02), .03, .03)
    lathe(B, IR, V(x - .035, CR.y, CR.z), X, Y, [(0, .055, .055), (.07, .055, .055)], sides=10, caps=(True, True))
    A.rivet(B, BR, V(x, CR.y, CR.z + .052), Z, .03, .02)
# guard rails of flat iron round the rod's slot
for sg in (1, -1):
    box(B, IR, (sg * .068, .30, TOP + .006), (.026, .62, .012))

# ------------------------------------------------------------------ the stand: four splayed red legs, two A frames, bolted down
for sx in (1, -1):
    for sy in (1, -1):
        foot, head = V(sx * .27, sy * .27, TOP + .02), V(sx * .092, sy * .045, 1.66)
        A.beam(B, RE, foot, head, .062, .040, up=X)
        A.beam(B, RE, foot + V(sx * .026, 0, 0), head + V(sx * .026, 0, 0), .024, .030, up=X)     # the web, so a leg is a T and not a plank
        lathe(B, RE, foot - Z * .02, Z, X, [(0, .085, .085), (.018, .085, .085), (.022, .06, .06), (.05, .045, .045)], sides=10, caps=(True, False))
        for a in range(4):
            t = math.pi / 4 + a * math.pi / 2
            A.rivet(B, ST, foot + V(.066 * math.cos(t), .066 * math.sin(t), -.002), Z, .022, .012)
    at = lambda sy, z: V(sx * .27, sy * .27, TOP + .02).lerp(V(sx * .092, sy * .045, 1.66), (z - TOP - .02) / (1.66 - TOP - .02))
    for z in (1.02, 1.36):                                         # the crossbar of the A
        A.beam(B, RE, at(1, z), at(-1, z), .036, .045)
        for sy in (1, -1):
            A.rivet(B, ST, at(sy, z) + X * sx * .040, (sx, 0, 0), .026, .012)
    lathe(B, RE, PIN + X * (sx * .064), X * sx, Y, [(0, .075, .075), (.055, .075, .075), (.062, .058, .058)], sides=14, caps=(True, True))    # the bearing at the top
    lathe(B, ST, PIN + X * (sx * .120), X * sx, Y, [(0, .034, .034), (.02, .034, .034), (.028, .018, .018), (.03, 0, 0)], sides=6)
for sy in (1, -1):                                                # and the ties between the two frames, clear of the rod
    A.beam(B, RE, V(-.215, sy * .195, 1.02), V(.215, sy * .195, 1.02), .036, .045) if sy < 0 else None
    A.beam(B, RE, V(-.145, sy * .112, 1.36), V(.145, sy * .112, 1.36), .030, .036) if sy < 0 else None

# ------------------------------------------------------------------ the lanterns at the corners
G = B


def hand_lantern(ctr, body, glass, s=1.0):
    f = Vector(ctr)
    k = lambda rows: [(a * s, b * s, b * s) for a, b in rows]
    lathe(B, body, f, Z, X, k([(0, .062), (.012, .066), (.055, .060), (.066, .040), (.082, .040)]), sides=10, caps=(True, True))
    lathe(B, glass, f + Z * .082 * s, Z, X, k([(0, .034), (.035, .050), (.085, .046), (.115, .032)]), sides=8)
    lathe(B, body, f + Z * .195 * s, Z, X, k([(0, .036), (.012, .056), (.030, .050), (.045, .026), (.070, .026), (.078, .038), (.092, .030), (.100, 0)]), sides=10)
    for sx in (1, -1):
        tube(B, body, [f + V(sx * .058, 0, .05) * s, f + V(sx * .066, 0, .13) * s, f + V(sx * .045, 0, .215) * s], [.0075 * s] * 3, sides=4)
    A.ring_bar(B, body, f + Z * .24 * s, Y, .075 * s, .005 * s, seg=10, sides=3, arc=(math.pi * .5, math.pi * 1.5))
    for t in range(4):
        a = t * math.pi / 2 + .4
        d = V(math.cos(a), math.sin(a), 0) * .053 * s
        tube(B, body, [f + d + Z * .08 * s, f + d + Z * .20 * s], [.0035 * s] * 2, sides=3)


LF, LR = V(-.70, -1.10, TOP), V(-.70, 1.10, TOP)
hand_lantern(LF, IR, GL, 1.15)
hand_lantern(LR, RE, RG, 1.10)
# the bell's stand on the other front corner
BELL = V(.69, -1.09, TOP + .265)
lathe(B, IR, V(.69, -1.09, TOP), Z, X, [(0, .05, .05), (.012, .05, .05), (.02, .018, .018)], sides=8)
tube(B, IR, [V(.76, -1.09, TOP), V(.765, -1.09, TOP + .20), V(.745, -1.09, TOP + .275), V(.69, -1.09, TOP + .292)], [.012, .012, .011, .010], sides=6, caps=(False, True))
Bl = Part("bell")
lathe(Bl, BR, BELL + Z * .02, -Z, X, [(0, .012, .012), (.012, .026, .026), (.03, .038, .038), (.075, .046, .046), (.105, .062, .062), (.118, .070, .070), (.120, .060, .060), (.10, .045, .045)], sides=14)
tube(Bl, IR, [BELL - Z * .04, BELL - Z * .115], [.005, .005], sides=4)
lathe(Bl, IR, BELL - Z * .115, -Z, X, [(0, .006, .006), (.012, .014, .014), (.024, 0, 0)], sides=6)
tube(Bl, RO, [BELL - Z * .13, BELL - Z * .165 + Y * .01], [.004, .006], sides=4, caps=(False, True))

# ------------------------------------------------------------------ the beam: a dark iron walking beam, a wooden bar across each end
Be = Part("beam")
L = .95
prof = [(-L, .028), (-.60, .036), (-.25, .052), (-.09, .072), (0, .082), (.09, .072), (.25, .052), (.60, .036), (L, .028)]
for (y0, h0), (y1, h1) in zip(prof, prof[1:]):                       # deep in the middle, slim at the ends, a rib along each side
    a, b = V(0, y0, 0) + PIN, V(0, y1, 0) + PIN
    for sx in (1, -1):
        quad(Be, IR, [a + V(sx * .015, 0, -h0), b + V(sx * .015, 0, -h1), b + V(sx * .015, 0, h1), a + V(sx * .015, 0, h0)], (sx, 0, 0))
    for sz in (1, -1):
        c0, c1 = a + Z * sz * h0, b + Z * sz * h1
        A.beam(Be, IR, c0, c1, .052, .014, ends=False)
A.ring_bar(Be, IR, PIN, X, .045, .014, seg=14, sides=4)
lathe(Be, ST, PIN - X * .062, X, Y, [(0, .036, .036), (.124, .036, .036)], sides=12, caps=(True, True))
for sy in (1, -1):
    c = PIN + Y * sy * L
    lathe(Be, BA, c - X * .40, X, Y, [(0, .020, .020), (.012, .027, .027), (.12, .026, .026), (.32, .031, .031), (.48, .031, .031), (.68, .026, .026), (.788, .027, .027), (.80, .020, .020)],
          sides=10, caps=(True, True))
    lathe(Be, IR, c - X * .045, X, Y, [(0, .040, .040), (.09, .040, .040)], sides=10, caps=(True, True))
    for x in (-.36, .36):
        lathe(Be, IR, c + X * (x - .012), X, Y, [(0, .0305, .0305), (.024, .0305, .0305)], sides=10)
lathe(Be, ST, PIN + V(-.040, ARM, 0), X, Y, [(0, .020, .020), (.080, .020, .020)], sides=8, caps=(True, True))        # the rod's pin

# ------------------------------------------------------------------ rod, crank and gears
TOPPIN, LOWPIN = PIN + Y * ARM, CR + Z * THROW * 0             # at rest the beam is level, so the crank pin stands a quarter turn round
LEN = ((PIN.z - CR.z) ** 2 + (PIN.y + ARM - CR.y - THROW) ** 2) ** .5      # crank pin at the rear when the beam is level
Rd = Part("rod")
p, q = TOPPIN, CR + Y * THROW
for sx in (1, -1):                                                # a fork at the top, a big end at the crank
    A.beam(Rd, ST, p + X * sx * .034, p.lerp(q, .16) + X * sx * .020, .010, .034, up=Y)
    lathe(Rd, ST, p + X * (sx * .034 - .008), X, Y, [(0, .032, .032), (.016, .032, .032)], sides=10, caps=(True, True))
A.beam(Rd, ST, p.lerp(q, .15), q, .030, .030, up=Y)
A.beam(Rd, BR, p.lerp(q, .13), p.lerp(q, .17), .056, .042, up=Y)
lathe(Rd, BR, q - X * .030, X, Y, [(0, .042, .042), (.060, .042, .042)], sides=12, caps=(True, True))
box(Rd, ST, q - Z * .036, (.052, .07, .03))
Cr = Part("crank")
for x0, x1 in ((-.36, -.036), (.036, .36)):
    disc(Cr, ST, x0, x1, CR, .022, 10)
for sg in (1, -1):
    A.prism(Cr, IR, [CR + V(sg * .048, y, z) for y, z in ((-.075, -.045), (-.03, -.045), (THROW + .02, -.030), (THROW + .034, 0), (THROW + .02, .030), (-.03, .045), (-.075, .045))], X * .022)
disc(Cr, ST, -.05, .05, CR + Y * THROW, .020, 10)
Ge = Part("gear")
RBIG, RSML = .2370, .1185
dist = ((AX_Y - CR.y) ** 2 + (R - CR.z) ** 2) ** .5
RBIG, RSML = dist * 2 / 3, dist / 3
GX = .19
th = math.atan2(R - CR.z, AX_Y - CR.y)
gear(Ge, IR, V(GX, CR.y, CR.z), RBIG, 28, .040, 6, .045, th)
disc(Ge, BR, GX + .03, GX + .038, CR, .028, 8)


def wheels(name, y, small):
    P = Part(name)
    c = V(0, y, R)
    disc(P, ST, -.80, .80, c, .026, 10)
    for sg in (1, -1):
        w = V(sg * WX, y, R)
        ring(P, ST, w, R - .022, .026, .022, 24)                      # tread
        ring(P, IR, w - X * sg * .032, R - .002, .007, .030, 24)       # flange, inside the rail
        lathe(P, IR, w - X * .040, X, Y, [(0, .045, .045), (.012, .055, .055), (.068, .055, .055), (.080, .045, .045)], sides=8, caps=(True, True))
        for k in range(8):
            a = math.pi / 4 * k + .2
            d = V(0, math.cos(a), math.sin(a))
            A.beam(P, IR, w + d * .04, w + d * (R - .044), .030, .024, up=X, ends=False)
    if small:
        gear(P, IR, V(GX, y, R), RSML, 14, .046, 0, .085, th + math.pi + math.pi / 14)
        disc(P, BR, GX + .036, GX + .044, c, .04, 8)
    return P


Wf, Wr = wheels("wheels-front", -AX_Y, False), wheels("wheels-rear", AX_Y, True)

# ------------------------------------------------------------------ the foot brake: a pedal at the rear end, its block against a rear wheel
Bk = Part("brake")
PV = V(.52, .98, .545)
tube(Bk, IR, [PV, PV + V(0, .03, .11), PV + V(0, .06, .165)], [.013, .013, .012], sides=6)
box(Bk, IR, PV + V(0, .075, .172), (.10, .13, .016), A.Matrix.Rotation(math.radians(-14), 3, "X"))
for k in range(3):
    box(Bk, ST, PV + V(0, .040 + k * .035, .190 - k * .0085), (.088, .010, .008), A.Matrix.Rotation(math.radians(-14), 3, "X"))
lathe(Bk, IR, PV - X * .04, X, Y, [(0, .026, .026), (.30, .026, .026)], sides=8, caps=(True, True))
tube(Bk, IR, [PV + X * .22, PV + V(.22, .005, -.16)], [.016, .014], sides=6)
A.prism(Bk, TI, [V(.741, AX_Y + (R + r) * math.cos(a), R + (R + r) * math.sin(a)) for r, a in ((.006, .05), (.006, .20), (.006, .36), (.05, .33), (.05, .08))], X * .055)

# ------------------------------------------------------------------ what she carries: a tool chest one side, two sacks the other
Ca = Part("cargo")


def chest(P, c, w, d, h):
    c = Vector(c)
    box(P, BA, c + Z * h * .39, (w, d, h * .78), skip=(0,))
    box(P, BA, c + Z * h * .90, (w + .014, d + .014, h * .20))
    for y in (-.36, .36):
        for sx in (1, -1):
            box(P, IR, c + V(sx * (w / 2 + .003), y * d, h * .39), (.010, .036, h * .78))
        box(P, IR, c + V(0, y * d, h * .915), (w + .026, .036, h * .20 + .008))
    for sx in (1, -1):
        for sy in (1, -1):
            box(P, IR, c + V(sx * w / 2, sy * d / 2, .03), (.034, .034, .06))
    box(P, IR, c + V(-w / 2 - .012, 0, h * .76), (.014, .05, .07))
    lathe(P, BR, c + V(-w / 2 - .018, 0, h * .72), -X, Y, [(0, .013, .013), (.006, .013, .013), (.007, 0, 0)], sides=6)
    for sy in (1, -1):
        A.ring_bar(P, IR, c + V(0, sy * (d / 2 + .012), h * .52), Y, .038, .006, seg=8, sides=4, arc=(math.pi, 2 * math.pi))


def sack(P, c, r, h, lean=(0, 0), tone=1.0):
    c = Vector(c)
    P.tone = tone
    w = V(lean[0], lean[1], 1).normalized()
    lathe(P, CA, c, w, X, [(0, r * .72, r * .66), (h * .10, r * .98, r * .92), (h * .32, r * 1.04, r), (h * .55, r * .86, r * .84), (h * .70, r * .50, r * .48), (h * .77, r * .20, r * .19), (h * .84, r * .24, r * .24), (h * .95, r * .42, r * .36), (h * 1.0, r * .30, r * .22)], sides=11, caps=(True, True), rot=rr.random())
    P.tone = 1.0
    lathe(P, RO, c + w * h * .75, w, X, [(0, r * .20, r * .20), (h * .025, r * .27, r * .27), (h * .05, r * .20, r * .20)], sides=8)


chest(Ca, (-.56, .02, TOP), .34, .62, .30)
sack(Ca, (.56, .19, TOP), .185, .42, (-.05, .06), 1.0)
sack(Ca, (.57, -.19, TOP), .175, .38, (-.10, -.10), .93)
tube(Ca, BA, [V(-.44, -.30, TOP + .315), V(-.62, .30, TOP + .315)], [.014, .016], sides=6, caps=(True, True))           # a track hammer lying on the chest
A.beam(Ca, IR, V(-.68, .285, TOP + .325), V(-.56, .32, TOP + .325), .04, .045)

ZERO = (0, 0, 0)
ok = A.end(CFG, {
    "hob-and-nob": (B, ZERO), "beam": (Be, tuple(PIN)), "rod": (Rd, tuple(TOPPIN)), "crank": (Cr, tuple(CR)), "gear": (Ge, tuple(CR)),
    "wheels-front": (Wf, (0, -AX_Y, R)), "wheels-rear": (Wr, (0, AX_Y, R)), "brake": (Bk, tuple(PV)), "bell": (Bl, tuple(BELL + Z * .02)), "cargo": (Ca, ZERO),
}, {
    "pumper-front": (0, -1.02, TOP), "pumper-rear": (0, 1.02, TOP),
    "hands-front": ((0, -L, PIN.z), "beam"), "hands-rear": ((0, L, PIN.z), "beam"),
    "lantern": tuple(LF + Z * .15), "tail-lantern": tuple(LR + Z * .14),
}, os.path.join(HERE, "staged", "hob-and-nob.glb"))
print("ROD length %.4f, gears %.3f and %.3f" % (LEN, RBIG, RSML))
sys.exit(0 if ok else 1)
