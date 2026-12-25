"""The goods van, built to its look sheet and spec: docs/art/sheets/goods-van.png and .md; brief tools/blender/briefs/railway-2.md.

    blender --background --python tools/blender/railway/build_goods_van.py -- [--out PATH]

A closed van, 5.9 m over the buffers, 2.5 m wide, roof 3.2 m, walkway 3.3 m. Horizontal brown boards in a riveted iron frame (corner plates, two uprights
and two diagonal braces a side), one sliding plank door in the middle on a top rail, hasp and chain, shut, both sides. A brake lever along the right.
Dark tarred cloth curved roof with one flat plank walkway on short blocks along the ridge. Front: iron ladder, small grilled vent. Back: brake wheel on
an iron post, iron lantern. Pieces: body, wheel_F, wheel_B; empties hitch_front, hitch_back, light.
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cars_kit as K  # noqa: E402
from cars_kit import RIGHT, X, Y, Z, Part, box, beam, tube, lathe, rng, quad, pyramid, rivets, boarded  # noqa: E402

L = 5.9
AX = (1.5, 4.4)
DECK, WALL = 1.2, 2.9
Y0, Y1 = 0.45, L - 0.45
YM = L / 2
HW = 1.25                                    # the walls' outer face
CORE = 1.17
DY0, DY1 = YM - 0.7, YM + 0.7                # the door's frame
UP = (1.3, 4.6)                              # the two uprights each side
ROOF_Y0, ROOF_Y1 = Y0 - 0.04, Y1 + 0.04
ROOF_W = 1.3
TH = 0.06


def materials():
    P = K.C.palette("goods-van")
    sf = lambda p: K.soften(p, 0.2)
    return {"timber": ("timber", sf(P["timber"]), 1.0), "doorwood": ("timber", sf(P["door"]), 1.0), "iron": ("iron", P["iron"], 0.6),
            "roof": ("canvas", P["roof"], 0.8), "walkway": ("timber", sf(P["walkway"]), 0.8)}


CFG = {"tint": {"iron": "base", "timber": "base", "doorwood": "base", "walkway": "base"}, "id": "goods-van", "length": L, "axles": AX, "top": 3.3, "tris": 7000, "seed": 41, "materials": None}


def roof_z(x):
    return 2.92 + 0.28 * (1 - (x / ROOF_W) ** 2)


def roof(P):
    c = K.CAT["roof"]
    iron = K.CAT["iron"]
    n = 10
    xs = [-ROOF_W + 2 * ROOF_W * i / n for i in range(n + 1)]
    P.smooth = False
    for i in range(n):
        x0, x1 = xs[i], xs[i + 1]
        z0, z1 = roof_z(x0), roof_z(x1)
        nrm = (-(z1 - z0) / (x1 - x0), 0, 1)
        P.tone = 0.92 + 0.12 * (i % 2)
        quad(P, c, [(x0, ROOF_Y0, z0), (x1, ROOF_Y0, z1), (x1, ROOF_Y1, z1), (x0, ROOF_Y1, z0)], nrm)
        P.tone = 0.5
        quad(P, c, [(x0, ROOF_Y0, z0 - TH), (x1, ROOF_Y0, z1 - TH), (x1, ROOF_Y1, z1 - TH), (x0, ROOF_Y1, z0 - TH)], (-nrm[0], 0, -1))
        P.tone = 0.8
        for yy, sg in ((ROOF_Y0, -1), (ROOF_Y1, 1)):
            quad(P, c, [(x0, yy, z0), (x1, yy, z1), (x1, yy, z1 - TH), (x0, yy, z0 - TH)], (0, sg, 0))
    P.tone = 1.0
    # the end walls' arched heads, filling the gap under the roof, and an iron rib round each roof end
    for yy, sg in ((Y0, -1), (Y1, 1)):
        for i in range(n):
            x0, x1 = xs[i], xs[i + 1]
            a, b = roof_z(x0) - TH, roof_z(x1) - TH
            if min(a, b) > WALL:
                quad(P, K.CAT["timber"], [(x0, yy, WALL), (x1, yy, WALL), (x1, yy, b), (x0, yy, a)], (0, sg, 0))
            beam(P, iron, Vector((x0, yy + sg * 0.0 + (ROOF_Y0 - Y0 if sg < 0 else ROOF_Y1 - Y1), roof_z(x0) + 0.005)),
                 Vector((x1, yy + (ROOF_Y0 - Y0 if sg < 0 else ROOF_Y1 - Y1), roof_z(x1) + 0.005)), 0.0, 0.0, up=Z) if False else None
        for i in range(n):
            x0, x1 = xs[i], xs[i + 1]
            yb = ROOF_Y0 - 0.01 if sg < 0 else ROOF_Y1 + 0.01
            beam(P, iron, Vector((x0, yb, roof_z(x0) - TH / 2)), Vector((x1, yb, roof_z(x1) - TH / 2)), 0.02, 0.1, up=Y)
    # the ridge walkway: one flat plank on short blocks, stopping short of both ends
    wk = K.CAT["walkway"]
    for y in (1.0, 2.0, 2.95, 3.9, 4.9):
        box(P, wk, (0, y, 3.2 + 0.03), (0.3, 0.12, 0.08))
    P.tone = 1.0
    box(P, wk, (0, YM, 3.3 - 0.015 - 0.015), (0.62, 4.3, 0.03))
    boarded(P, wk, (-0.31, YM - 2.15, 3.3), Y, X, (0, 0, 1), 4.3, 0.62, 4, groove=0.01)
    for sx in (-1, 1):
        box(P, wk, (sx * 0.31, YM, 3.3 - 0.04), (0.03, 4.3, 0.06))
        for y in (YM - 2.05, YM + 2.05):
            box(P, wk, (0, y, 3.3 - 0.04), (0.62, 0.05, 0.06))


def walls(P):
    c = K.CAT
    h = WALL - DECK
    for sx in (-1, 1):
        box(P, c["timber"], (sx * (CORE - 0.02), YM, DECK + (h - 0.02) / 2), (0.08, Y1 - Y0 - 0.05, h - 0.02))       # 2.5 cm short of the end boards, 2 cm under their top
        P.smooth = False
        boarded(P, c["timber"], (sx * HW, Y0 + 0.014, DECK), Y, Z, (sx, 0, 0), Y1 - Y0 - 0.028, h, 14, groove=0.012)
    for yo, sg in ((Y0, -1), (Y1, 1)):
        box(P, c["timber"], (0, yo - sg * 0.075, DECK + (h - 0.03) / 2), (2 * (HW - 0.035), 0.08, h - 0.03))        # 3.5 cm in; 2.5 cm short of the side boards
        boarded(P, c["timber"], (-HW, yo, DECK), X, Z, (0, sg, 0), 2 * HW, h, 14, groove=0.012)
    for sx in (-1, 1):                                                           # a solid post in each corner closes the board ends
        for yo, sg in ((Y0, -1), (Y1, 1)):
            box(P, c["timber"], (sx * (HW - 0.077), yo - sg * 0.077, DECK + (h - 0.04) / 2), (0.1, 0.1, h - 0.04))
    box(P, c["timber"], (0, YM, DECK - 0.06), (2 * HW, Y1 - Y0, 0.12))
    # the sliding plank door, shut, with vertical planks, on a top rail
    for sx in (-1, 1):
        P.tone = 1.0
        o = (sx * (HW + 0.03), DY0 + 0.1, DECK + 0.1)
        box(P, c["doorwood"], (sx * (HW + 0.012), YM, DECK + 0.7), (0.024, DY1 - DY0 - 0.2, 1.2))
        boarded(P, c["doorwood"], o, Z, Y, (sx, 0, 0), 1.2 + 0.0, DY1 - DY0 - 0.2, 8, groove=0.01)


def ironwork(P):
    c = K.CAT
    iron = c["iron"]
    h = WALL - DECK
    zc = DECK + h / 2
    P.tone = 1.0
    for sx in (-1, 1):
        xo = sx * (HW + 0.02)
        for yo, sg in ((Y0, -1), (Y1, 1)):
            yc = yo - sg * 0.09
            box(P, iron, (sx * (HW + 0.025), yc, zc), (0.05, 0.22, h + 0.04))                                                  # the plate wraps the corner: side ...
            rivets(P, iron, [(sx * (HW + 0.05), yc, DECK + 0.1 + k * 0.28) for k in range(6)], (sx, 0, 0), 0.045, 0.014)
            box(P, iron, (sx * (HW - 0.0575), yo + sg * 0.02, zc), (0.2, 0.045, h + 0.04))                        # ... and end, over the board ends
            rivets(P, iron, [(sx * (HW - 0.1), yo + sg * 0.0425, DECK + 0.1 + k * 0.28) for k in range(6)], (0, sg, 0), 0.045, 0.014)
        for yu in UP:
            box(P, iron, (xo, yu, zc), (0.04, 0.09, h))
            rivets(P, iron, [(sx * (HW + 0.04), yu, DECK + 0.12 + k * 0.3) for k in range(5)], (sx, 0, 0), 0.04, 0.012)
        # the door frame, a top rail, a hasp and a chain
        for yd in (DY0, DY1):
            box(P, iron, (xo, yd, DECK + 0.65), (0.04, 0.07, 1.3))
        box(P, iron, (sx * (HW + 0.05), YM, DECK + 1.36), (0.05, DY1 - DY0 + 0.5, 0.07))                     # the top rail
        box(P, iron, (sx * (HW + 0.045), YM, DECK + 0.04), (0.045, DY1 - DY0 + 0.1, 0.07))
        box(P, iron, (sx * (HW + 0.05), YM, DECK + 0.68), (0.03, DY1 - DY0 - 0.1, 0.05))                     # the door's middle band
        for t in (-0.45, 0.45):
            box(P, iron, (sx * (HW + 0.05), YM + t, DECK + 1.30), (0.05, 0.06, 0.12))                       # hangers
        rivets(P, iron, [(sx * (HW + 0.075), YM + t * 0.1, DECK + 1.36) for t in range(-12, 13, 4)], (sx, 0, 0), 0.04, 0.012)
        yh = DY1 - 0.1 if sx == RIGHT else DY0 + 0.1
        box(P, iron, (sx * (HW + 0.06), yh, DECK + 0.65), (0.03, 0.05, 0.1))                                    # the hasp
        K.hanging_chain(P, [(sx * (HW + 0.09), yh, DECK + 0.6), (sx * (HW + 0.1), yh + 0.04, DECK + 0.45), (sx * (HW + 0.09), yh, DECK + 0.33), (sx * (HW + 0.1), yh - 0.03, DECK + 0.25)], 0.014)
        # two diagonal braces, from the top corner down to the door frame's foot
        for a, b in ((Y0 + 0.22, DY0 - 0.06), (Y1 - 0.22, DY1 + 0.06)):
            beam(P, iron, Vector((xo, a, WALL - 0.1)), Vector((xo, b, DECK + 0.22)), 0.09, 0.035, up=X)
            for t in (0.12, 0.38, 0.62, 0.88):
                pyramid(P, iron, (sx * (HW + 0.0375), a + (b - a) * t, WALL - 0.1 + (DECK + 0.22 - WALL + 0.1) * t), (sx, 0, 0), 0.04, 0.012)
        box(P, iron, (xo - 0.01, YM, WALL - 0.02), (0.045, Y1 - Y0, 0.05))
    # the front: iron ladder and a grilled vent; the back: brake wheel on a post, lantern
    for sg, yo in ((-1, Y0), (1, Y1)):
        for xx in (-0.5, 0.0, 0.5):
            pass
    yf = Y0 - 0.06
    for xx in (-0.85, -0.6):
        box(P, iron, (xx, yf, 2.05), (0.04, 0.08, 1.7))
    for k in range(7):
        box(P, iron, (-0.725, yf, 1.3 + k * 0.25), (0.25, 0.04, 0.035))
    box(P, iron, (0.45, Y0 - 0.03, 2.3), (0.6, 0.05, 0.42))
    P.tone = 0.35
    box(P, iron, (0.45, Y0 - 0.056, 2.3), (0.5, 0.012, 0.32))
    P.tone = 1.0
    for k in range(6):
        box(P, iron, (0.25 + k * 0.08, Y0 - 0.07, 2.3), (0.025, 0.025, 0.34))
    for k in range(5):
        box(P, iron, (0.45, Y0 - 0.07, 2.18 + k * 0.06 if False else 2.16 + k * 0.07), (0.5, 0.02, 0.02))
    # the back
    yb = Y1 + 0.1
    box(P, iron, (0.55, yb - 0.02, 1.85), (0.1, 0.05, 1.3))
    for z in (1.3, 2.4):
        box(P, iron, (0.55, Y1 + 0.03, z), (0.1, 0.14, 0.08))
    cx, cz, r = 0.55, 2.5, 0.28
    ring = [Vector((cx + r * math.cos(a * math.pi / 6), yb + 0.08, cz + r * math.sin(a * math.pi / 6))) for a in range(13)]
    tube(P, iron, ring, [0.02] * 13, sides=4)
    for k in range(4):
        a = k * math.pi / 4
        beam(P, iron, Vector((cx - r * math.cos(a), yb + 0.08, cz - r * math.sin(a))), Vector((cx + r * math.cos(a), yb + 0.08, cz + r * math.sin(a))), 0.035, 0.035, up=Y)
    box(P, iron, (cx, yb + 0.08, cz), (0.1, 0.1, 0.1))
    lx = -0.6
    beam(P, iron, Vector((lx, Y1 + 0.02, 2.1)), Vector((lx, Y1 + 0.3, 2.1)), 0.04, 0.05, up=Z)
    beam(P, iron, Vector((lx, Y1 + 0.05, 1.9)), Vector((lx, Y1 + 0.28, 2.08)), 0.03, 0.03, up=Z)
    lathe(P, iron, (lx, Y1 + 0.3, 1.86), Z, X, [(0, 0.075, 0.075), (0.02, 0.09, 0.09), (0.2, 0.09, 0.09), (0.26, 0.05, 0.05), (0.3, 0.0, 0.0)], sides=8, caps=(True, False))
    # the brake lever along the right side
    xr = RIGHT * (HW + 0.07)
    box(P, iron, (RIGHT * (HW + 0.04), 1.0, 1.1), (0.08, 0.1, 0.36))
    tube(P, iron, [Vector((xr, 1.4, 1.0)), Vector((xr, 1.0, 1.12)), Vector((xr, 0.7, 1.4))], [0.025] * 3, sides=5)
    box(P, iron, (xr, 0.68, 1.44), (0.05, 0.09, 0.1))


def body():
    P = Part("body")
    P.tone = 1.0
    P.smooth = False
    walls(P)
    ironwork(P)
    roof(P)
    K.underframe(P, L, AX, deck_top=DECK)
    return P


def main():
    CFG["materials"] = materials()
    K.begin(CFG)
    pieces = {"body": (body(), (0, 0, 0))}
    ok = K.end(CFG, pieces, {"light": (-0.6, Y1 + 0.35, 1.95)}, out=(os.path.abspath(K.argv()[K.argv().index("--out") + 1]) if "--out" in K.argv() else None))
    if not ok:
        raise SystemExit("CHECKS FAILED")


if __name__ == "__main__":
    main()
