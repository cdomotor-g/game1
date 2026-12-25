"""The goods truck and its four loads, built to its look sheet and spec: docs/art/sheets/goods-truck.png and .md; brief tools/blender/briefs/railway-2.md.

    blender --background --python tools/blender/railway/build_goods_truck.py -- [--out PATH]

An open truck, 5.9 m over the buffers, 2.4 m wide, sides 2.1 m above the rail. Five thick boards a side between riveted uprights and corner plates,
two braces, a chain and ring at each corner, the middle third of each side a shut drop-door hinged along its foot. A real board floor and board inner faces.
Pieces: body, wheel_F, wheel_B, load_stone, load_logs, load_coal, load_crates (one origin: the middle of the board floor), empties hitch_front, hitch_back, light.
"""
import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cars_kit as K  # noqa: E402
from cars_kit import RIGHT, X, Y, Z, Part, box, beam, tube, lathe, rng, quad, pyramid, rivets, boarded, K_ycyl  # noqa: E402

L = 5.9
AX = (1.5, 4.4)
DECK, RIM, TOP_LOAD = 1.2, 2.1, 2.7
Y0, Y1 = 0.45, L - 0.45
YM = L / 2
HW = 1.2                                    # the sides' outer face
IN = 1.1                                    # their inner face
D0, D1 = Y0 + (Y1 - Y0) / 3, Y1 - (Y1 - Y0) / 3        # the door: the middle third


def S(name, sw, pal, ref=1.0):
    return name, (sw, pal, ref)


def materials():
    P = K.C.palette("goods-truck")
    rope = lambda h, w, col: K.C.tint(K.C.tex_rope(h, w), col)
    return dict([
        S("timber", "timber", K.soften(P["timber"], 0.2)), S("iron", "iron", P["iron"], 0.6), S("stone", "rock", P["stone"], 1.2), S("bark", "timber", K.soften(P["bark"], 0.3), 0.8),
        S("endgrain", "endgrain", P["endgrain"], 0.5), S("rope", rope, P["rope"], 0.5), S("coal", "iron", K.hexes("#12100e", "#24211f", "#4b4742"), 0.6),
        S("canvas", "canvas", K.trio("#b89871", 0.7, 1.12), 0.8), S("plank", "timber", K.soften(K.hexes("#8a6a47", "#b08d62", "#c7a577"), 0.2), 1.0),
        S("brass", "iron", K.C.palette("reach-flyer")["brass"], 0.5),
    ])


CFG = {"tint": {"iron": "base", "stone": "base", "timber": "base", "plank": "base"}, "id": "goods-truck", "length": L, "axles": AX, "top": RIM + 0.0, "tris": 6000, "load_tris": 1500, "load_top": 2.7, "seed": 31, "materials": None}


def side_walls(P):
    c = K.CAT
    for sx in (-1, 1):
        box(P, c["timber"], (sx * 1.15, YM, (DECK - 0.04 + RIM - 0.02) / 2), (0.05, Y1 - Y0 - 0.05, RIM - 0.02 - DECK + 0.04))   # the core: 1.1 cm behind both joints, 2.5 cm short of the ends, 2 cm under the top
        P.smooth = False
        boarded(P, c["timber"], (sx * HW, Y0, DECK), Y, Z, (sx, 0, 0), Y1 - Y0, RIM - DECK, 5, groove=0.014)       # outside, five thick boards
        boarded(P, c["timber"], (sx * IN, Y0, DECK), Y, Z, (-sx, 0, 0), Y1 - Y0, RIM - DECK, 5, groove=0.014)      # and the inside
        box(P, c["timber"], (sx * 1.15, YM, RIM + 0.015), (0.12, Y1 - Y0, 0.03))                                  # the top edge
    # the end walls: plain boards, the two sides' inner faces and outer faces
    for yo, sg in ((Y0, -1), (Y1, 1)):
        box(P, c["timber"], (0, yo - sg * 0.05, (DECK - 0.04 + RIM - 0.02) / 2), (2 * 1.13, 0.05, RIM - 0.02 - DECK + 0.04))   # between the outer joints and the inner ones
        yf = yo if sg < 0 else yo
        boarded(P, c["timber"], (-IN, yf, DECK), X, Z, (0, sg, 0), 2 * IN, RIM - DECK, 5, groove=0.014)             # outside
        yi = yo - sg * 0.1
        boarded(P, c["timber"], (-IN, yi, DECK), X, Z, (0, -sg, 0), 2 * IN, RIM - DECK, 5, groove=0.014)           # inside
    # the board floor, planks running along the truck
    box(P, c["timber"], (0, YM, DECK - 0.08), (2 * HW, Y1 - Y0, 0.12))                  # its top 2 cm under the floor boards
    boarded(P, c["timber"], (-IN, Y0 + 0.1, DECK), Y, X, (0, 0, 1), Y1 - Y0 - 0.2, 2 * IN, 11, groove=0.012)
    boarded(P, c["timber"], (-HW, Y0, DECK - 0.1), Y, X, (0, 0, 1), Y1 - Y0, HW - IN, 1, groove=0.0)
    boarded(P, c["timber"], (IN, Y0, DECK - 0.1), Y, X, (0, 0, 1), Y1 - Y0, HW - IN, 1, groove=0.0)


def ironwork(P):
    c = K.CAT
    iron = c["iron"]
    P.tone = 1.0
    h = RIM - DECK
    zc = (DECK + RIM) / 2
    for sx in (-1, 1):
        xo = sx * (HW + 0.02)
        # the corner plates: a plate up the side and a plate round the end, at each end
        for yo, sg in ((Y0, -1), (Y1, 1)):
            yc = yo - sg * 0.09
            box(P, iron, (xo, yc, zc), (0.045, 0.22, h + 0.02))                                                  # the plate wraps the corner: up the side ...
            rivets(P, iron, [(sx * (HW + 0.0425), yc, DECK + 0.1 + k * 0.2) for k in range(5)], (sx, 0, 0), 0.045, 0.014)
            box(P, iron, (sx * (HW - 0.0575), yo + sg * 0.02, zc), (0.2, 0.045, h + 0.02))                        # ... and round the end, over the raw core ends
            rivets(P, iron, [(sx * (HW - 0.1), yo + sg * 0.0425, DECK + 0.1 + k * 0.2) for k in range(5)], (0, sg, 0), 0.045, 0.014)
        # the uprights each side of the door, a pair a side
        for yd in (D0, D1):
            for dy in (-0.07, 0.07):
                box(P, iron, (xo - sx * 0.005, yd + dy, zc), (0.04, 0.06, h + 0.02))
            rivets(P, iron, [(sx * (HW + 0.04), yd + dy, DECK + 0.12 + k * 0.28) for dy in (-0.07, 0.07) for k in range(3)], (sx, 0, 0), 0.04, 0.012)
        # two diagonal braces, one each end: from the top corner down to the foot of the door's post
        for a, b in ((Y0 + 0.2, D0 - 0.12), (Y1 - 0.2, D1 + 0.12)):
            beam(P, iron, Vector((xo - sx * 0.005, a, RIM - 0.1)), Vector((xo - sx * 0.005, b, DECK + 0.2)), 0.07, 0.035, up=X)
            for t in (0.15, 0.5, 0.85):
                yy, zz = a + (b - a) * t, RIM - 0.1 + (DECK + 0.2 - RIM + 0.1) * t
                pyramid(P, iron, (sx * (HW + 0.0375), yy, zz), (sx, 0, 0), 0.04, 0.012)
        # the door, shut: strap hinges along its foot, a pin at each top corner, a hasp
        zf = DECK + 0.1
        box(P, iron, (xo - sx * 0.005, (D0 + D1) / 2, zf), (0.04, D1 - D0 - 0.2, 0.05))                       # the hinge line along the foot
        for yd in (D0 + 0.35, D1 - 0.35):
            box(P, iron, (xo - sx * 0.005, yd, DECK + 0.3), (0.035, 0.07, 0.4))                                # the strap rising from it
        for yd in (D0 + 0.1, D1 - 0.1):
            tube(P, iron, [Vector((sx * (HW + 0.02), yd, RIM - 0.12)), Vector((sx * (HW + 0.08), yd, RIM - 0.12))], [0.03, 0.03], sides=6, caps=(True, True))     # the pins
        box(P, iron, (xo - sx * 0.005, (D0 + D1) / 2, RIM - 0.12), (0.04, 0.3, 0.05))
        box(P, iron, (sx * (HW + 0.05), (D0 + D1) / 2, RIM - 0.12), (0.03, 0.06, 0.1))
        # the chain with a ring at each end's top corner
        for yo, sg in ((Y0, -1), (Y1, 1)):
            yc = yo - sg * 0.09
            ring = [Vector((sx * (HW + 0.08), yc + 0.05 * math.sin(a), RIM - 0.05 + 0.05 * math.cos(a))) for a in [k * math.pi / 3 for k in range(7)]]
            tube(P, iron, ring, [0.012] * 7, sides=3)
            K.hanging_chain(P, [(sx * (HW + 0.08), yc, RIM - 0.1), (sx * (HW + 0.1), yc + sg * 0.03, RIM - 0.25), (sx * (HW + 0.08), yc, RIM - 0.4),
                                (sx * (HW + 0.1), yc - sg * 0.03, RIM - 0.55)], 0.012)
    # the front and back: two uprights each and a plate along the top of the corner
    for yo, sg in ((Y0, -1), (Y1, 1)):
        for xx in (-0.4, 0.4):
            box(P, iron, (xx, yo + sg * 0.0225, zc), (0.07, 0.04, h + 0.02))                                     # standing out from the boards
            rivets(P, iron, [(xx, yo + sg * 0.0425, DECK + 0.12 + k * 0.28) for k in range(3)], (0, sg, 0), 0.04, 0.012)
        box(P, iron, (0, yo + sg * 0.0225, DECK + 0.03), (2 * IN, 0.04, 0.06))
    # the brake lever along the right side
    xr = RIGHT * (HW + 0.1)
    box(P, iron, (RIGHT * (HW + 0.05), 1.2, 1.1), (0.08, 0.1, 0.36))
    box(P, iron, (RIGHT * (HW + 0.05), 1.2, 1.1), (0.1, 0.2, 0.05))
    tube(P, iron, [Vector((xr, 1.6, 1.0)), Vector((xr, 1.2, 1.12)), Vector((xr, 0.82, 1.4))], [0.025, 0.025, 0.025], sides=5)
    box(P, iron, (xr, 0.8, 1.44), (0.05, 0.09, 0.1))
    # the lantern on a bracket at the back
    yb = Y1 + 0.05
    beam(P, iron, Vector((0, yb, 1.86)), Vector((0, yb + 0.3, 1.86)), 0.04, 0.05, up=Z)
    beam(P, iron, Vector((0, yb + 0.05, 1.68)), Vector((0, yb + 0.28, 1.84)), 0.03, 0.03, up=Z)
    K.lathe(P, iron, (0, yb + 0.3, 1.66), Z, X, [(0, 0.075, 0.075), (0.02, 0.09, 0.09), (0.2, 0.09, 0.09), (0.26, 0.05, 0.05), (0.3, 0.0, 0.0)], sides=6, caps=(True, False))
    box(P, iron, (0, yb + 0.3, 1.88), (0.04, 0.04, 0.04))


def body():
    P = Part("body")
    P.tone = 1.0
    P.smooth = False
    side_walls(P)
    ironwork(P)
    K.underframe(P, L, AX, deck_top=DECK)
    return P


# ------------------------------------------------------------------ the loads: all four share one origin, the middle of the board floor
ORG = (0.0, YM, DECK)
LX, LY0, LY1 = 1.07, Y0 + 0.13, Y1 - 0.13               # inside the sides and ends with 3 cm to spare


def rot(rx, ry, rz):
    from mathutils import Euler
    return Euler((rx, ry, rz)).to_matrix()


def lump(P, c, ctr, size, jit=0.2, r=None):
    """A rough lump: a box with its corners pushed about, rotated."""
    sx, sy, sz = size
    m = r if r is not None else rot(rng.uniform(-.4, .4), rng.uniform(-.4, .4), rng.uniform(0, 6.28))
    cs = []
    for dz in (-1, 1):
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            cs.append(Vector((dx * sx / 2 * (1 + rng.uniform(-jit, jit)), dy * sy / 2 * (1 + rng.uniform(-jit, jit)), dz * sz / 2 * (1 + rng.uniform(-jit, jit)))))
    v = [P.bm.verts.new(Vector(ctr) + m @ q) for q in cs]
    for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        P.face([v[i] for i in idx], c, Vector(ctr))


def block(P, c, ctr, size, jit=0.08, cut=0.2, r=None):
    """A blunt block: a box with its eight corners knocked off (a truncated cube, 44 triangles), a little out of true, rotated."""
    sx, sy, sz = size
    m = r if r is not None else rot(rng.uniform(-.25, .25), rng.uniform(-.25, .25), rng.uniform(0, 6.28))
    ext = (sx / 2, sy / 2, sz / 2)
    corner = {}
    for dx in (-1, 1):
        for dy in (-1, 1):
            for dz in (-1, 1):
                q = [d * e * (1 + rng.uniform(-jit, jit)) for d, e in zip((dx, dy, dz), ext)]
                vs = []
                for ax in range(3):                                         # the vertex on the corner's edge along axis ax, knocked in
                    v = list(q)
                    v[ax] -= (dx, dy, dz)[ax] * 2 * ext[ax] * cut
                    vs.append(P.bm.verts.new(Vector(ctr) + m @ Vector(v)))
                corner[(dx, dy, dz)] = vs
    cen = Vector(ctr)
    for a in range(3):
        b, c2 = (a + 1) % 3, (a + 2) % 3
        for sgn in (-1, 1):
            ring = []
            for db, dc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                d = [0, 0, 0]
                d[a], d[b], d[c2] = sgn, db, dc
                vs = corner[tuple(d)]
                ring += [vs[c2], vs[b]] if (db, dc) in ((-1, -1), (1, 1)) else [vs[b], vs[c2]]
            P.face(ring, c, cen)
    for k, vs in corner.items():
        P.face(vs, c, cen)


def fill(P, c, h, tone=0.9):
    """The load's body inside the truck, from the floor to the height h: one block, the load's own material."""
    P.tone = tone
    box(P, c, (0, YM, h / 2), (2 * LX, LY1 - LY0, h))
    P.tone = 1.0


def load_stone():
    P = Part("load_stone")
    c = K.CAT["stone"]
    P.smooth = False
    fill(P, c, 0.88, 0.8)
    n = 0
    # cut blocks and rough ore in a heap above the rim (up to 2.7 m)
    spots = []
    for iy in range(8):
        for ix in range(4):
            x = -0.8 + ix * 0.53 + rng.uniform(-0.06, 0.06)
            y = LY0 + 0.3 + iy * (LY1 - LY0 - 0.6) / 7 + rng.uniform(-0.08, 0.08)
            e = max(0.0, 1 - ((x / LX) ** 2 * 0.8 + ((y - YM) / 2.35) ** 2))
            spots.append((x, y, e))
    for x, y, e in spots:
        if e < 0.12:
            continue
        top = 0.95 + 0.5 * e                                    # the heap's top there: the rim is 0.9 above the floor, the highest point 1.5
        size = rng.uniform(0.48, 0.66)
        x = max(-(LX - size * 0.6 - 0.02), min(LX - size * 0.6 - 0.02, x))                      # whole inside the sides: nothing is clipped flat against them
        y = max(LY0 + size * 0.6 + 0.02, min(LY1 - size * 0.6 - 0.02, y))
        P.tone = rng.uniform(0.8, 1.05)
        if rng.random() < 0.5:
            block(P, c, (x, y, top - 0.25), (size * 1.1, size * 1.15, 0.5), jit=0.04, cut=0.16)  # a cut block, squarer
        else:
            block(P, c, (x, y, top - 0.25), (size, size * 1.1, 0.5), jit=0.09, cut=0.26)         # a rough one, corners well off
        n += 1
    for k in range(4):                                           # a few big ones on the top
        P.tone = rng.uniform(0.9, 1.08)
        block(P, c, (rng.uniform(-0.55, 0.55), rng.uniform(YM - 1.5, YM + 1.5), 1.2), (0.7, 0.65, 0.5), jit=0.05, cut=0.22)
    P.tone = 1.0
    return P


def load_logs():
    P = Part("load_logs")
    bark, end = K.CAT["bark"], K.CAT["endgrain"]
    fill(P, K.CAT["bark"], 0.12, 0.7)
    P.smooth = False
    rows = [(0.21, 5), (0.565, 4), (0.92, 3), (1.28, 2)]
    for zi, (z, n) in enumerate(rows):
        span = (n - 1) * 0.43
        for i in range(n):
            x = -span / 2 + i * 0.43 + rng.uniform(-0.015, 0.015)
            r = rng.uniform(0.18, 0.21)
            y0 = LY0 + rng.uniform(0.05, 0.25)
            y1 = LY1 - rng.uniform(0.05, 0.25)
            P.tone = rng.uniform(0.85, 1.1)
            lathe(P, bark, (x, y0, z), Y, X, [(0, r, r), (y1 - y0, r, r)], sides=10, caps=(False, False))
            for yy, sg in ((y0, -1), (y1, 1)):
                P.tone = rng.uniform(0.92, 1.08)
                cx, cz = x, z
                vs = [P.bm.verts.new(Vector((cx + r * math.cos(2 * math.pi * k / 10), yy, cz + r * math.sin(2 * math.pi * k / 10)))) for k in range(10)]
                f = P.face(vs, end)
                if f:
                    f.normal_update()
                    if f.normal.y * sg < 0:
                        f.normal_flip()
    P.tone = 1.0
    # two ropes over the stack, tied down
    rope = K.CAT["rope"]
    for y in (YM - 1.45, YM + 1.45):
        pts = [Vector((-1.05, y, 0.2)), Vector((-1.0, y, 0.55)), Vector((-0.65, y, 0.98)), Vector((-0.3, y, 1.38)), Vector((0.0, y, 1.55)), Vector((0.3, y, 1.38)), Vector((0.65, y, 0.98)),
               Vector((1.0, y, 0.55)), Vector((1.05, y, 0.2))]
        tube(P, rope, pts, [0.025] * len(pts), sides=4)
    return P


def load_coal():
    P = Part("load_coal")
    c = K.CAT["coal"]
    P.smooth = False
    fill(P, c, 0.88, 0.7)
    nx, ny = 10, 26
    grid = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            fx, fy = i / nx, j / ny
            e = min(fx, 1 - fx, fy, 1 - fy)
            h = 0.88 + 0.5 * min(1.0, e * 3.2) * (0.75 + 0.25 * math.sin(fx * 5.0 + fy * 11.0)) + (rng.random() - 0.5) * 0.08
            row.append(P.bm.verts.new((-LX + 2 * LX * fx, LY0 + (LY1 - LY0) * fy, h)))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            P.tone = rng.uniform(0.7, 1.25)
            P.face([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]], c, Vector((0, YM, 0)))
    for k in range(16):                                                                      # big lumps, a few catching the light
        P.tone = rng.uniform(1.1, 1.9) if k % 4 == 0 else rng.uniform(0.8, 1.2)
        x, y = rng.uniform(-0.8, 0.8), rng.uniform(YM - 1.9, YM + 1.9)
        e = max(0.0, 1 - ((x / LX) ** 2 + ((y - YM) / 2.4) ** 2))
        lump(P, c, (x, y, 1.12 + 0.2 * e), (rng.uniform(0.25, 0.4), rng.uniform(0.25, 0.4), rng.uniform(0.2, 0.26)), jit=0.2)
    P.tone = 1.0
    return P


def crate(P, x, y, z0, sx, sy, sz, ang):
    c = K.CAT["plank"]
    m = Matrix.Rotation(ang, 3, "Z")
    P.tone = rng.uniform(0.9, 1.1)
    box(P, c, (x, y, z0 + sz / 2), (sx, sy, sz), m)
    iron_like = K.CAT["timber"]
    P.tone = 0.7
    for off in (-sx / 2 + 0.07, sx / 2 - 0.07):
        v = m @ Vector((off, 0, 0))
        box(P, iron_like, (x + v.x, y + v.y, z0 + sz / 2), (0.1, sy + 0.04, sz + 0.04), m)
    box(P, iron_like, (x, y, z0 + sz / 2), (sx + 0.04, 0.1, sz + 0.03), m)
    P.tone = 1.0


def barrel(P, x, y, z0, r, h):
    c = K.CAT["timber"]
    P.tone = rng.uniform(0.9, 1.05)
    rows = [(0, r * 0.84, r * 0.84), (0.2 * h, r, r), (0.5 * h, r * 1.08, r * 1.08), (0.8 * h, r, r), (h, r * 0.84, r * 0.84)]
    lathe(P, c, (x, y, z0), Z, X, rows, sides=12, caps=(True, True))
    P.tone = 0.55
    for t in (0.18, 0.82):
        rr = r * (1.0 + 0.0 if t < 0.3 else 1.0) * 1.03
        lathe(P, K.CAT["iron"], (x, y, z0 + t * h - 0.025), Z, X, [(0, rr, rr), (0.05, rr, rr)], sides=12)
    P.tone = 1.0


def sack(P, x, y, z0, r, h, tilt=0.0):
    c = K.CAT["canvas"]
    P.tone = rng.uniform(0.9, 1.12)
    rows = [(0, r * 0.7, r * 0.7), (0.12 * h, r, r * 0.92), (0.55 * h, r * 1.05, r), (0.85 * h, r * 0.7, r * 0.64), (h, r * 0.22, r * 0.2)]
    o = lathe(P, c, (x, y, z0), Z, X, rows, sides=8, caps=(True, False), rot=rng.uniform(0, 1))
    P.tone = 1.0


def load_crates():
    P = Part("load_crates")
    P.smooth = False
    fill(P, K.CAT["plank"], 0.45, 0.8)
    z = 0.45
    # the lower layer, packed over the floor to about the rim; the upper layer and the barrels lift it to the 1.5 m top
    for (x, y, sx, sy, sz, a) in ((-0.55, YM - 1.75, 0.95, 1.1, 0.5, 0.03), (0.5, YM - 1.75, 0.85, 1.0, 0.45, -0.05), (-0.5, YM - 0.6, 0.9, 0.95, 0.45, 0.0),
                                  (0.5, YM + 0.65, 0.95, 0.9, 0.5, 0.04), (-0.5, YM + 1.8, 1.0, 1.1, 0.5, -0.03), (0.55, YM + 1.8, 0.85, 0.95, 0.45, 0.05)):
        crate(P, x, y, z, sx, sy, sz, a)
    barrel(P, 0.55, YM - 0.5, z, 0.38, 1.05)
    barrel(P, -0.5, YM + 0.65, z, 0.4, 1.0)
    crate(P, -0.52, YM - 1.75, z + 0.5, 0.8, 0.9, 0.5, -0.06)
    crate(P, 0.5, YM - 1.75, z + 0.45, 0.7, 0.8, 0.45, 0.1)
    crate(P, -0.5, YM + 1.8, z + 0.5, 0.75, 0.8, 0.5, 0.0)
    crate(P, 0.55, YM + 0.65, z + 0.5, 0.7, 0.7, 0.45, 0.12)
    sack(P, -0.5, YM - 0.6, z + 0.45, 0.34, 0.55)
    sack(P, 0.0, YM + 0.0, z + 0.45, 0.34, 0.6)
    sack(P, 0.5, YM + 1.8, z + 0.45, 0.3, 0.55)
    sack(P, 0.1, YM + 1.0, z + 0.45, 0.3, 0.5)
    return P


def main():
    CFG["materials"] = materials()
    K.begin(CFG)
    pieces = {"body": (body(), (0, 0, 0))}
    for fn in (load_stone, load_logs, load_coal, load_crates):
        p = fn()
        for v in p.bm.verts:                                                          # (built with the floor at z = 0)
            v.co.x = max(-LX, min(LX, v.co.x))
            v.co.y = max(LY0, min(LY1, v.co.y))
            v.co.z = min(v.co.z, TOP_LOAD - DECK - 0.012)                              # nothing past the stated top, 2.7 m
            v.co.z += DECK
        pieces[p.name] = (p, ORG)
    lant = (0, Y1 + 0.35, 1.88)
    ok = K.end(CFG, pieces, {"light": lant}, out=(os.path.abspath(K.argv()[K.argv().index("--out") + 1]) if "--out" in K.argv() else None))
    if not ok:
        raise SystemExit("CHECKS FAILED")


if __name__ == "__main__":
    main()
