"""The Pilgrim's Patience (VEH-16), from docs/art/sheets/pilgrims-patience.md: the passenger airship, a wicker gondola under a netted silk bag.

    python tools/blender/airships/build_pilgrims_patience.py            # writes staged/pilgrims-patience.glb and checks it

Pieces that move: `outrigger` swings about Z through its origin (35 degrees either way) and carries `propeller` (turns about Y); `wheel` and
`winch-drum` turn about Y and X; the `lever-*` lean about X; `sandbag-1` to `-8` (three bags each) and `rope-ladder` drop away. The two
`steer-rope-*` run from a pulley on the stern corner (their origin) to `boom-eye`, a child of the outrigger: the game re-aims and stretches them.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import air_kit as A  # noqa: E402
from air_kit import CAT, Part, Vector, X, Y, Z, beam, box, lathe, tube, sweep, panel, quad, poly  # noqa: E402

CFG = {
    "id": "pilgrims-patience", "seed": 16, "glow": ("glow",),
    "materials": {
        "silk": (A.tex_net(2, 2, 0.045), "#e2ab5c", 1.0, 256),
        "wicker": (A.tex_wicker, "#92704a", 0.8, 256),
        "timber": (A.tex_grain(1.8), "#9c7347", 1.1),
        "leather": ("hide", "#935c3c", 0.8),
        "red": (A.tex_grain(1.3, 22), "#ab5e44", 1.0),
        "iron": ("iron", "#4a4743", 0.7),
        "canvas": ("canvas", "#cfa671", 0.8),
        "rope": (A.C.tex_rope, "#6e5740", 0.35),
        "brass": ("iron", "#b08a4c", 0.5, 64),
        "glow": (A.tex_glass, "#e8d9b4", 1.0, 64),
        "glass": (A.tex_glass, "#d2cdc0", 1.0, 64),
        "coal": (None, "#1c1a19", 1.0, 64),
    },
    "stain": {"silk": (.20, 3.1), "wicker": (.18, 1.3), "timber": (.16, 1.7), "canvas": (.22, .25)}, "clear": ("glass",),
    "floor": .55, "tris": 13000, "mb": 1.25, "sizes": [("nose to tail", "hi.y - lo.y", 18.0, 0.08), ("bag across", "hi.x - lo.x", 4.5, 0.12), ("skids to top", "hi.z", 8.2, 0.06), ("on the ground", "lo.z", 0.0, 0.01)],
}
A.begin(CFG)
SI, WI, TI, LE, RE, IR, CA, RO, BR, GL, CO, GS = (CAT[n] for n in ("silk", "wicker", "timber", "leather", "red", "iron", "canvas", "rope", "brass", "glow", "coal", "glass"))
B = Part("pilgrims-patience")
CZ = 6.0
YM = 0.1                                                                       # the middle of the gondola
FLOOR = 0.70

# ------------------------------------------------------------------ the gas bag
rr = A.rng
panel_tone = [rr.uniform(0.94, 1.06) for _ in range(24)]
r, at = A.bag(B, SI, (0, 0, CZ), 8.95, 2.2, 24, 20, power=2.9, rot=math.pi / 24, tone=lambda i, k: panel_tone[k] * rr.uniform(0.97, 1.03))
ys = [-8.5 + 17.0 * i / 16 for i in range(17)]
for a in (0, math.pi):                                                          # the rope band along the waist: two ropes, whipped together
    for dz in (-.028, .028):
        tube(B, RO, [at(y, a, .015) + Z * dz for y in ys], [.032] * len(ys), sides=4)
for a in (math.pi / 2, -math.pi / 2):                                             # one rope along the ridge and one along the keel
    tube(B, RO, [at(y, a, .01) for y in ys], [.026] * len(ys), sides=3)
STATIONS = [-5.6, -3.6, -1.4, 1.4, 3.6, 5.9]
for y in STATIONS:                                                              # rope girths
    pts = [at(y, 2 * math.pi * k / 24 + math.pi / 24, .012) for k in range(25)]
    tube(B, RO, pts, [.026] * 25, sides=3)
for y in STATIONS[1:5]:                                                         # four leather straps a side, over the band
    for a in (0, math.pi):
        sg = 1 if a == 0 else -1
        A.bag_strip(B, LE, at, y, a - sg * .30, a + sg * .42, .24, .035, n=4, lift=.055)
        for da in (-.20, .28):
            p = at(y, a + sg * da, .085)
            box(B, IR, p, (.03, .29, .06), None)
for sg, y0 in ((-1, -8.95), (1, 8.95)):                                          # nose cone and tail cap
    if sg < 0:
        q = lambda d, k=.02: r(y0 + .05 + d) + k                                    # a small iron cap that sits close on the silk
        rows = [(0, .10, .10), (.09, .135, .135), (.12, .17, .17)] + [(d, max(.18, q(d - .05, k)), max(.18, q(d - .05, k))) for d, k in ((.26, .02), (.42, .02), (.46, .045), (.50, .01))]
        lathe(B, IR, (0, y0, CZ), Y, X, rows, sides=16, caps=(True, False))
        for k in range(8):
            t = 2 * math.pi * k / 8
            A.rivet(B, IR, ((r(y0 + .36) + .02) * math.cos(t), y0 + .36, CZ + (r(y0 + .36) + .02) * math.sin(t)), (math.cos(t), -.42, math.sin(t)), .045, .025)
        A.ring_bar(B, IR, (0, y0 - .005, CZ), Z, .075, .022, seg=10, sides=4)
    else:
        lathe(B, IR, (0, y0 + .05, CZ), -Y, X, [(0, .05, .05), (.06, .09, .09), (.12, .10, .10), (.40, r(y0 - .35) + .02, r(y0 - .35) + .02), (.45, r(y0 - .40) + .045, r(y0 - .40) + .045), (.48, r(y0 - .43) + .01, r(y0 - .43) + .01)], sides=14, caps=(True, False))


# ------------------------------------------------------------------ the gondola: a long eight-sided basket, its sides leaning in above and below the rail
LV = {  # level: (z, half width, half width of the end face, half length, half length of the straight side)
    0: (.42, .78, .36, 4.75, 4.10), 1: (.84, 1.08, .48, 5.28, 4.45), 2: (1.45, 1.17, .56, 5.48, 4.62), 3: (2.62, 1.10, .52, 5.40, 4.56), 4: (2.80, .72, .34, 5.02, 4.30)}


def ringpts(lv, inset=0.0):
    z, hx, ex, ly, sy = LV[lv]
    hx, ex, ly, sy = hx - inset, ex - inset * .45, ly - inset, sy - inset * .45
    return [Vector(p) for p in ((ex, YM - ly, z), (hx, YM - sy, z), (hx, YM + sy, z), (ex, YM + ly, z), (-ex, YM + ly, z), (-hx, YM + sy, z), (-hx, YM - sy, z), (-ex, YM - ly, z))]


def edges(lv, inset=0.0):
    p = ringpts(lv, inset)
    return [(p[i], p[(i + 1) % 8]) for i in range(8)]                           # 0 bow left, 1 left side, 2 stern left, 3 stern, 4 stern right, 5 right side, 6 bow right, 7 bow


def outward(i, lv=2):
    a, b = edges(lv)[i]
    m = (a + b) / 2
    d = (b - a).cross(Z).normalized()
    return d if d.dot(m - Vector((0, m.y if i in (1, 5) else YM, m.z))) > 0 else -d


DOOR = (-.78, .98)                                                              # y of the doorway, both sides
SIDE_W = [(-4.24, -3.26), (-2.90, -1.16), (1.36, 3.10), (3.46, 4.44)]              # y of the window bays
WZ = (1.56, 2.50)
size = (.80, .80)
for i in range(8):
    n = outward(i)
    side = i in (1, 5)
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 4)):
        for inner in (False, True):
            if inner and a in (0, 3):
                continue
            ins = .07 if inner else 0.0
            (p0, p1), (q0, q1) = edges(a, ins)[i], edges(b, ins)[i]
            holes = []
            L = ((p1 - p0).length + (q1 - q0).length) / 2
            H = ((q0 - p0).length + (q1 - p1).length) / 2
            y_at = lambda y: (y - (p0.y + q0.y) / 2) / ((p1.y + q1.y) / 2 - (p0.y + q0.y) / 2) * L
            if side and a in (1, 2):
                h = sorted((y_at(DOOR[0]), y_at(DOOR[1])))
                holes.append((h[0], h[1], -1, 99))
            if a == 2:
                k = H / (LV[3][0] - LV[2][0])
                z0, z1 = (WZ[0] - LV[2][0]) * k, (WZ[1] - LV[2][0]) * k
                if side:
                    for w in SIDE_W:
                        h = sorted((y_at(w[0]), y_at(w[1])))
                        holes.append((h[0], h[1], z0, z1))
                else:
                    m = .15 if i in (3, 7) else .17
                    holes.append((m, L - m, z0, z1))
            B.tone = .80 if inner else (.92 if a == 3 else 1.0)
            panel(B, WI, p0, p1, q1, q0, size, n * (-1 if inner else 1) + (Z * .6 if a == 3 else Z * 0), holes=holes)
B.tone = 1.0
# floor, ceiling, roof, belly
fl = [Vector((p.x, p.y, FLOOR)) for p in ringpts(1, .10)]
cl = [Vector((p.x, p.y, 2.58)) for p in ringpts(3, .07)]


def deck(P, c, pts, n, w=.5, tone=1.0):
    """The eight-sided floor or roof as planks lying across the ship."""
    y0, y1 = pts[0].y, pts[3].y
    ya, yb = pts[1].y, pts[2].y
    ex, hx, z = abs(pts[0].x), abs(pts[1].x), pts[0].z
    half = lambda y: ex + (hx - ex) * A.W.clamp((y - y0) / (ya - y0)) if y < ya else ex + (hx - ex) * A.W.clamp((y1 - y) / (y1 - yb))
    cuts = [y0, ya] + [ya + (yb - ya) * k / round((yb - ya) / w) for k in range(1, round((yb - ya) / w))] + [yb, y1]
    for a, b in zip(cuts, cuts[1:]):
        P.tone = tone * A.rng.uniform(.9, 1.08)
        quad(P, c, [(half(a), a, z), (half(b), b, z), (-half(b), b, z), (-half(a), a, z)], n)
    P.tone = 1.0


deck(B, TI, fl, (0, 0, 1), .45, .86)
deck(B, TI, cl, (0, 0, -1), .9, .80)
top = ringpts(4)
for sx in (1, -1):                                                              # the roof's flat top, two rows of wicker
    panel(B, WI, (0, top[1].y, 2.80), (0, top[2].y, 2.80), (sx * .72, top[2].y, 2.80), (sx * .72, top[1].y, 2.80), size, (0, 0, 1))
for s in (0, 3):
    a, b, c_, d = (top[0], top[1], top[6], top[7]) if s == 0 else (top[3], top[2], top[5], top[4])
    panel(B, WI, a, d, c_, b, size, (0, 0, 1))
deck(B, TI, ringpts(0), (0, 0, -1), 1.6, .8)

# the timber frame
for lv, w, h in ((0, .10, .10), (1, .09, .08), (2, .12, .13), (3, .13, .12)):
    for i, (p, q) in enumerate(edges(lv, -.02)):
        B.tone = A.rng.uniform(.92, 1.08)
        if i in (1, 5) and lv in (1, 2):                                        # the rails stop at the doorway
            for a, b in ((p.y, DOOR[0]) if i == 1 else (p.y, DOOR[1]), (DOOR[1], q.y) if i == 1 else (DOOR[0], q.y)):
                beam(B, TI, (p.x, a, p.z), (p.x, b, p.z), w, h)
        else:
            beam(B, TI, p, q, w, h, ends=False)
side_posts = [-4.42, -3.08, -.86, 1.06, 3.28, 4.62]


def on_side(sg, y, lv):
    return Vector((sg * (LV[lv][1] + .03), y, LV[lv][0]))


for sg in (1, -1):
    for y in side_posts:
        w = .13
        B.tone = A.rng.uniform(.90, 1.08)
        beam(B, TI, on_side(sg, y, 2), on_side(sg, y, 3), w, .08, up=X, ends=False)
        beam(B, TI, on_side(sg, y, 1), on_side(sg, y, 2), w, .08, up=X, ends=False)
        beam(B, TI, on_side(sg, min(max(y, YM - 4.08), YM + 4.08), 0), on_side(sg, y, 1), w, .07, up=X, ends=False)
        for lv in (2, 3):                                                       # iron straps where the frame is joined
            p = on_side(sg, y, lv) + Vector((sg * .045, 0, 0))
            box(B, IR, p, (.02, .20, .06), skip=(5,) if sg > 0 else (3,))
            box(B, IR, p + Z * (.10 if lv == 2 else -.10), (.02, .05, .16), skip=(5,) if sg > 0 else (3,))
    # the doorway's lintel and sill
    B.tone = 1.0
    beam(B, TI, (sg * 1.15, DOOR[0] - .1, 2.46), (sg * 1.15, DOOR[1] + .1, 2.46), .10, .14)
    beam(B, TI, (sg * 1.10, DOOR[0] - .1, .80), (sg * 1.10, DOOR[1] + .1, .80), .16, .10)
for i in (0, 2, 4, 6, 3, 7):                                                     # posts on the corners of the bow and stern
    for e in (0, 1):
        if i in (3, 7):
            continue
        for a, b in ((0, 1), (1, 2), (2, 3)):
            p, q = edges(a, -.03)[i][e], edges(b, -.03)[i][e]
            B.tone = A.rng.uniform(.92, 1.06)
            if (i in (0, 6) and e == (0 if i == 0 else 1)) or (i in (2, 4) and e == (1 if i == 2 else 0)):
                beam(B, TI, p, q, .11, .09, up=outward(i), ends=False)
B.tone = 1.0


def window(P, a, b, c_, d, n, mull=1):
    """A glazed bay: a, b along the bottom, c_, d along the top (b under c_), a frame, a bar or two, and a pane between each pair of bars. The panes are seen
    from outside only, so whoever stands at the helm looks straight out through them."""
    n = Vector(n)
    for p, q in ((a, b), (b, c_), (c_, d), (d, a)):
        beam(P, TI, p, q, .05, .10, up=n, ends=False)
    for k in range(1, mull + 1):
        t = k / (mull + 1)
        beam(P, TI, a.lerp(b, t), d.lerp(c_, t), .03, .04, up=n, ends=False)
    for k in range(mull + 1):
        s, t = k / (mull + 1), (k + 1) / (mull + 1)
        A.uvquad(P, GS, [q + n * .004 for q in (a.lerp(b, s), a.lerp(b, t), d.lerp(c_, t), d.lerp(c_, s))], [(0, 0), (1, 0), (1, 1), (0, 1)], n, A.rng.uniform(.94, 1.10))


def wall_pt(i, s, z):
    t = (z - LV[2][0]) / (LV[3][0] - LV[2][0])
    p = edges(2, .03)[i][0].lerp(edges(3, .03)[i][0], t)
    q = edges(2, .03)[i][1].lerp(edges(3, .03)[i][1], t)
    return p, q


B.tone = 1.05
for i, wins in ((1, SIDE_W), (5, SIDE_W)):
    for w in wins:
        x = [abs(wall_pt(i, 0, z)[0].x) * (1 if i == 1 else -1) for z in WZ]
        window(B, Vector((x[0], w[0], WZ[0])), Vector((x[0], w[1], WZ[0])), Vector((x[1], w[1], WZ[1])), Vector((x[1], w[0], WZ[1])), outward(i), 2 if w[1] - w[0] > 1.3 else 1)
for i in (0, 2, 3, 4, 6, 7):
    m = .15 if i in (3, 7) else .17
    c4 = []
    for z in WZ:
        p, q = wall_pt(i, 0, z)
        L = (q - p).length
        c4.append((p.lerp(q, m / L), p.lerp(q, 1 - m / L)))
    window(B, c4[0][0], c4[0][1], c4[1][1], c4[1][0], outward(i), 0 if i == 7 else 1)
B.tone = 1.0

# ------------------------------------------------------------------ the ropes: net to turnbuckle to gondola
RY = [-4.42, -3.08, -1.97, -.86, 1.06, 2.17, 3.28, 4.62]
for sg in (1, -1):
    for y in RY:
        foot = Vector((sg * 1.06, y, 2.70))
        aim = at(y, 0 if sg > 0 else math.pi) * 1
        ang = -math.radians(46)
        P0 = at(y, ang if sg > 0 else math.pi - ang)
        tie = A.turnbuckle(B, foot, P0 - foot)
        for dy, aa in ((-.62, 40), (0, 30), (.62, 40)):
            q = at(y + dy * (1.0 if abs(y) < 4 else .9), -math.radians(aa) if sg > 0 else math.pi + math.radians(aa), .02)
            A.rope(B, tie, q, .015)
            A.rivet(B, RO, q, q - Vector((0, q.y, CZ)), .10, .04)
    for yb, yf in ((-5.05, -7.5), (5.25, 7.6)):                                   # lines out to the nose and tail
        foot = Vector((sg * .62, yb, 2.70))
        q = at(yf, -math.radians(50) if sg > 0 else math.pi + math.radians(50), .02)
        tie = A.turnbuckle(B, foot, q - foot)
        A.rope(B, tie, q, .016)
        A.rope(B, tie, at(yf * .87, -math.radians(38) if sg > 0 else math.pi + math.radians(38), .02), .015)
        A.rivet(B, RO, q, q - Vector((0, q.y, CZ)), .11, .04)
for y in (-2.5, .1, 2.7):                                                        # three down the middle, short and heavy
    A.rope(B, A.turnbuckle(B, (0, y, 2.80), Z, 1.25), at(y, -math.pi / 2), .024, sides=4)
    box(B, IR, (0, y, 2.82), (.22, .16, .04))
for x in (-1, 1):                                                               # the roof's own long timbers, which the ropes pull on
    beam(B, TI, (x * .72, YM - 4.3, 2.82), (x * .72, YM + 4.3, 2.82), .08, .06)

# ------------------------------------------------------------------ skids and lantern
for sg in (1, -1):
    pts = [(-2.50, .20), (-2.25, .09), (-1.8, .055), (0, .055), (1.8, .055), (2.25, .09), (2.50, .20)]
    path = [Vector((sg * .80, YM + y, z)) for y, z in pts]
    B.tone = .95
    sweep(B, TI, path, [(X, Z)] * len(path), .085, .055)
    B.tone = 1.0
    for y in (-1.35, 1.35):
        beam(B, TI, (sg * .80, YM + y, .08), (sg * .66, YM + y, .46), .11, .09, up=Y)
        box(B, IR, (sg * .80, YM + y, .095), (.21, .13, .05))
        beam(B, IR, (sg * .80, YM + y - .42, .10), (sg * .68, YM + y - .06, .44), .03, .03)
        beam(B, IR, (sg * .80, YM + y + .42, .10), (sg * .68, YM + y + .06, .44), .03, .03)
for y in (-1.35, 1.35):
    beam(B, IR, (-.78, YM + y, .13), (.78, YM + y, .13), .035, .035)
tube(B, IR, [(0, YM - 5.40, 1.42), (0, YM - 5.60, 1.44), (0, YM - 5.66, 1.36)], [.022] * 3, sides=4)
LANT = (0, YM - 5.66, .74)
A.lantern(B, LANT, .92)

# ------------------------------------------------------------------ inside: the helm, the hold, the stern bay
HY = YM - 4.72
beam(B, TI, (0, HY + .16, FLOOR), (0, HY + .16, 1.72), .15, .11, up=Y)                # the wheel's post
box(B, TI, (0, HY + .16, FLOOR + .05), (.42, .34, .10))
lathe(B, BR, (0, HY + .11, 1.65), -Y, X, [(0, .07, .07), (.10, .05, .05)], sides=8)
lathe(B, BR, (.52, HY + .02, 1.40), Vector((0, .55, 1)), X, [(-.04, .09, .09), (.03, .135, .135), (.05, .115, .115)], sides=12, caps=(True, False))   # the height glass
lathe(B, CA, (.52, HY + .02, 1.40), Vector((0, .55, 1)), X, [(.043, .118, .118), (.0431, .0, .0)], sides=12)
beam(B, IR, (.52, HY + .035, 1.43), (.52 + .06, HY - .01, 1.47), .014, .01)
beam(B, TI, (.52, HY, FLOOR), (.52, HY, 1.36), .10, .10, up=Y)
box(B, TI, (-.57, HY + .10, 1.05), (.44, .30, .70))                                # the lever stand
box(B, IR, (-.57, HY + .10, 1.41), (.47, .33, .03))
WH = Part("wheel")
hub = (0, HY - .04, 1.65)
A.ships_wheel(WH, hub, .40, "timber", "brass")
levers = [A.lever("lever-" + n, (x, HY + .10, 1.42), .46, knob=k, lean=l) for n, x, k, l in (("engine", -.43, "red", -.10), ("gas", -.57, "brass", .02), ("ballast", -.71, "leather", .10))]

for sg in (1, -1):                                                              # benches under the windows
    for y0, y1 in ((-3.9, -1.3), (1.6, 3.2)):
        beam(B, TI, (sg * .84, y0, FLOOR + .44), (sg * .84, y1, FLOOR + .44), .36, .05)
        for y in (y0 + .15, y1 - .15):
            box(B, TI, (sg * .84, y, FLOOR + .21), (.30, .06, .42))


def sack(P, base, r0, h, lean=(0, 0), tone=1.0):
    P.tone = tone
    b = Vector(base)
    lathe(P, CA, b, Vector((lean[0], lean[1], 1)), X, [(0, r0 * .7, r0 * .6), (h * .18, r0, r0 * .88), (h * .5, r0 * .95, r0 * .84), (h * .74, r0 * .55, r0 * .5), (h * .82, r0 * .24, r0 * .22), (h, r0 * .42, r0 * .36)], sides=7, caps=(False, True), rot=A.rng.random())
    P.tone = 1.0


for sg in (1, -1):
    for x, y, z, q, h, l, t in ((.80, .30, 0, .25, .56, (.1, 0), 1), (.80, .76, 0, .24, .60, (0, .1), .92), (.48, .52, 0, .24, .5, (-.15, 0), 1.06), (.72, .55, .40, .23, .52, (.12, .1), 1.03)):
        if sg > 0 and x == .80:
            continue
        sack(B, (sg * x, y, FLOOR + z), q, h, (l[0] * sg, l[1]), t)
box(B, RE, (.80, .55, FLOOR + .22), (.42, .72, .42))                               # the red chest at the left door
box(B, RE, (.80, .55, FLOOR + .46), (.45, .75, .08))
for y in (.30, .80):
    box(B, IR, (.80, y, FLOOR + .25), (.46, .05, .52))
box(B, BR, (1.025, .55, FLOOR + .38), (.02, .10, .12))
# the stern bay: the card's own wheel, and the charcoal stove
beam(B, TI, (.35, YM + 4.55, FLOOR), (.35, YM + 4.55, 1.62), .12, .10, up=Y)
A.ring_bar(B, TI, (.35, YM + 4.44, 1.62), Y, .28, .026, seg=14, sides=4)
for k in range(4):
    a = math.pi * k / 4
    d = Vector((math.cos(a), 0, math.sin(a))) * .37
    beam(B, TI, Vector((.35, YM + 4.44, 1.62)) - d, Vector((.35, YM + 4.44, 1.62)) + d, .03, .03, up=Y)
SX, SY = -.66, YM + 3.95
lathe(B, IR, (SX, SY, FLOOR), Z, X, [(0, .20, .20), (.10, .24, .24), (.62, .24, .24), (.66, .28, .28), (.70, .28, .28), (.78, .10, .10)], sides=10, caps=(False, True))
box(B, GL, (SX, SY - .235, FLOOR + .30), (.18, .03, .14))
box(B, CO, (SX + .42, SY + .1, FLOOR + .10), (.30, .40, .20))
PIPE = (-1.10, YM + 5.02, 3.42)
tube(B, IR, [(SX, SY, FLOOR + .74), (SX, SY, 1.95), (SX - .02, SY + .10, 2.10), (PIPE[0] + .02, PIPE[1] - .12, 2.14), (PIPE[0], PIPE[1], 2.24), (PIPE[0], PIPE[1], 3.30)], [.075] * 6, sides=8)
lathe(B, IR, (PIPE[0], PIPE[1], 3.22), Z, X, [(0, .105, .105), (.10, .105, .105), (.105, .16, .16), (.13, .16, .16), (.24, .0, .0)], sides=8)
box(B, IR, (PIPE[0] + .06, PIPE[1] - .03, 2.62), (.26, .20, .05))

# ------------------------------------------------------------------ the outrigger, its winch, and the propeller
PV = Vector((0, YM + 5.66, 1.62))
for z in (1.22, 2.02):                                                          # the pivot's two iron brackets on the stern
    box(B, IR, (0, YM + 5.56, z), (.34, .24, .07))
    box(B, IR, (0, YM + 5.47, z), (.70, .04, .12))
O = Part("outrigger")
tube(O, IR, [PV + Z * -.48, PV + Z * .48], [.055, .055], sides=8, caps=(True, True))
for z in (-.27, .22):
    lathe(O, IR, PV + Z * (z - .08), Z, X, [(0, .10, .10), (.16, .10, .10)], sides=8, caps=(True, True))
E_ = Vector((0, 8.36, 1.84))
beam(O, TI, PV + Vector((0, .06, .22)), E_, .17, .17)
beam(O, TI, PV + Vector((0, .06, -.27)), (0, 7.62, 1.35), .12, .12)
beam(O, TI, (0, 7.45, 1.35), (0, 7.85, 1.78), .11, .11)
beam(O, TI, (0, 6.62, 1.33), (0, 6.62, 1.80), .10, .12, up=Y)
for y, z, s in ((6.05, 1.84, .20), (6.62, 1.84, .20), (7.78, 1.84, .20), (8.28, 1.84, .21), (6.62, 1.35, .15), (7.5, 1.35, .15)):
    box(O, IR, (0, y, z), (s, .07, s))
lathe(O, IR, (0, 8.20, 1.84), Y, X, [(0, .11, .11), (.22, .13, .13), (.26, .06, .06), (.44, .045, .045)], sides=8, caps=(True, True))
for sg in (1, -1):
    A.ring_bar(O, IR, (sg * .11, 7.78, 1.84), Z, .045, .014, seg=6, sides=3)
PR, po = A.propeller("propeller", (0, 8.64, 1.84), .90, "red", twist=30)
WD = Part("winch-drum")                                                         # bolted to the stern above the pivot
wc = Vector((0, YM + 5.62, 2.36))
lathe(WD, TI, wc - X * .24, X, Y, [(0, .15, .15), (.04, .15, .15), (.041, .085, .085), (.44, .085, .085), (.441, .15, .15), (.48, .15, .15)], sides=8, caps=(True, True))
A.coil(WD, RO, wc, X, .10, .022, turns=6, seg=8, gap=.052)
tube(WD, IR, [wc + X * .24, wc + X * .36, wc + X * .36 + Z * .20, wc + X * .46 + Z * .20], [.018] * 4, sides=4, caps=(False, True))
for sx in (-.29, .29):
    beam(B, TI, (sx, YM + 5.38, 2.36), (sx, YM + 5.66, 2.36), .06, .16)
ropes = []
for nm, sg in (("steer-rope-l", 1), ("steer-rope-r", -1)):                       # drum to corner pulley (still), corner pulley to boom (moves)
    c0 = Vector((sg * 1.02, YM + 4.98, 1.98))
    lathe(B, IR, c0 - X * .03, X, Y, [(0, .07, .07), (.06, .07, .07)], sides=8, caps=(True, True))
    A.rope(B, wc + Vector((sg * .15, .05, -.09)), c0 + Vector((0, .06, .05)), .014)
    P = Part(nm)
    A.rope(P, c0, (sg * .14, 7.78, 1.84), .016)
    ropes.append((nm, P, tuple(c0)))

# ------------------------------------------------------------------ ballast and the ladder
bags = {}
trios = [(-4.17, -3.75, -3.33), (-2.70, -2.18, -1.66), (1.66, 2.18, 2.70), (3.54, 3.94, 4.34)]
for si, sg in enumerate((1, -1)):
    for k, ys3 in enumerate(trios):
        P = Part("sandbag-%d" % (si * 4 + k + 1))
        for y in ys3:
            tp = Vector((sg * 1.30, y, 1.42))
            A.sandbag(P, tp, .165, .46, tone=A.rng.uniform(.80, 1.06), sides=6)
        P_o = (sg * 1.30, ys3[1], 1.42)
        bags[P.name] = (P, P_o)
LD, lo = A.rope_ladder("rope-ladder", (1.22, -.36, .82), .76)

pieces = {"pilgrims-patience": (B, (0, 0, 0)), "outrigger": (O, tuple(PV)), "propeller": (PR, po, "outrigger"), "wheel": (WH, hub), "winch-drum": (WD, tuple(wc)), "rope-ladder": (LD, lo)}
for (P, o), n in zip(levers, ("engine", "gas", "ballast")):
    pieces["lever-" + n] = (P, o)
for nm, P, o in ropes:
    pieces[nm] = (P, o)
pieces.update(bags)
empties = {"helm": (0, HY + .72, FLOOR), "nose": (0, -9.0, CZ), "door": (1.30, -.30, .80), "lantern": (LANT[0], LANT[1], LANT[2] + .24), "pipe": PIPE,
           "boom-eye": ((0, 7.78, 1.84), "outrigger")}
sys.exit(0 if A.end(CFG, pieces, empties) else 1)
