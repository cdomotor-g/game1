"""The passenger carriage, built to its look sheet and spec: docs/art/sheets/carriage.png and .md; brief tools/blender/briefs/railway-2.md.

    blender --background --python tools/blender/railway/build_carriage.py -- [--out PATH]

8 m over the buffers, 2.5 m wide. A panelled saloon (deep red boards below, golden varnish above, a brass line between, seven round-topped windows a side
with cream curtains tied back) and an open porch at each end under one long curved roof with a raised louvred middle and five brass ventilators.
Pieces: body, wheel_F, wheel_B, glass (every pane and curtain), tail_lamps (two brass lamps with red glass on the back beam); empties hitch_front,
hitch_back, light_front, light_back.
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cars_kit as K  # noqa: E402
from cars_kit import RIGHT, X, Y, Z, Part, box, beam, tube, lathe, quad, boarded, rivets  # noqa: E402

L = 8.0
AX = (2.0, 6.0)
DECK = 1.2
HW = 1.25                                   # the saloon's outer face
SY0, SY1 = 1.6, 6.4                         # the saloon between its porches
EAVE = 3.0
YM = L / 2


def materials():
    P = K.C.palette("carriage")
    red = K.hexes("#6d2f27", "#8f4036", "#a44f43")
    brass = K.C.palette("reach-flyer")["brass"]
    return {
        "red": ("timber", red, 1.0), "varnish": ("timber", P["varnish"], 1.0), "iron": ("iron", P["iron"], 0.6), "roof": ("iron", P["roof"], 0.8),
        "brass": ("iron", brass, 0.5), "timber": ("timber", P["timber"], 1.0), "curtain": ("canvas", P["curtain"], 0.8),
        "glass": (None, K.hexes("#2e343a", "#3d454d", "#566069"), 1.0), "redglass": (None, K.hexes("#7a130d", "#a01c14", "#b8281c"), 1.0),
    }


CFG = {"tint": {"iron": "base", "varnish": "base"}, "id": "carriage", "length": L, "axles": AX, "top": 3.6, "tris": 9000, "seed": 41}


def arch_poly(cy, hw, z0, zs, rise, n=3):
    """A round-topped opening in the (y, z) plane: bottom left, bottom right, right spring, the arch, left spring."""
    pts = [(cy - hw, z0), (cy + hw, z0), (cy + hw, zs)]
    for k in range(1, n + 1):
        a = math.pi * k / (n + 1)
        pts.append((cy + hw * math.cos(a), zs + rise * math.sin(a)))
    pts.append((cy - hw, zs))
    return pts


def windows(P, G):
    c = K.CAT
    for sx in (-1, 1):
        for i in range(7):
            cy = YM + (i - 3) * 0.64
            inner = arch_poly(cy, 0.2, 2.15, 2.62, 0.24)
            outer = arch_poly(cy, 0.27, 2.08, 2.62, 0.31)
            n = len(inner)
            xs = lambda pt, d: (sx * (HW + d), pt[0], pt[1])
            P.tone = 1.0
            for k in range(n):
                k2 = (k + 1) % n
                quad(P, c["varnish"], [xs(inner[k], 0.03), xs(inner[k2], 0.03), xs(outer[k2], 0.03), xs(outer[k], 0.03)], (sx, 0, 0))      # the frame, raised
                P.tone = 0.6
                quad(P, c["varnish"], [xs(outer[k], 0.0), xs(outer[k2], 0.0), xs(outer[k2], 0.03), xs(outer[k], 0.03)], (sx * 0.3, 0, 0))   # its edge
                P.tone = 1.0
            quad(G, c["glass"], [xs(p, 0.005) for p in inner], (sx, 0, 0))
            for s in (-1, 1):                                                                       # the curtain tied back at each side
                y_in = cy + s * 0.2
                quad(G, c["curtain"], [xs((y_in, 2.19), 0.012), xs((y_in - s * 0.11, 2.19), 0.012), xs((y_in - s * 0.06, 2.66), 0.012), xs((y_in, 2.75 if abs(s) else 2.7), 0.012)], (sx, 0, 0))


def saloon(P, G):
    c = K.CAT
    P.smooth = False
    for sx in (-1, 1):
        box(P, c["red"], (sx * (HW - 0.055), YM, 1.6), (0.05, SY1 - SY0 - 0.06, 0.8))                  # the core: 3 cm back from the joints, 3 cm short of the ends
        box(P, c["varnish"], (sx * (HW - 0.055), YM, 2.49), (0.05, SY1 - SY0 - 0.06, 0.98))             # and 2 cm under the eave
        boarded(P, c["red"], (sx * HW, SY0, DECK), Z, Y, (sx, 0, 0), 0.8, SY1 - SY0, 22, groove=0.012)
        boarded(P, c["varnish"], (sx * HW, SY0, 2.0), Z, Y, (sx, 0, 0), 1.0, SY1 - SY0, 30, groove=0.01, tones=(0.95, 1.08))
        box(P, c["brass"], (sx * (HW + 0.012), YM, 2.01), (0.03, SY1 - SY0 + 0.04, 0.03))             # the thin brass line between
        box(P, c["varnish"], (sx * (HW + 0.02), YM, 2.07), (0.04, SY1 - SY0 + 0.04, 0.06))
        for yy in (SY0, SY1):                                                                          # the corner posts
            box(P, c["varnish"], (sx * (HW + 0.02), yy, 2.1), (0.05, 0.1, 1.8))
    # the saloon's ends, facing the porches, each with a glazed door and a brass lamp over it
    for yy, sg in ((SY0, -1), (SY1, 1)):
        box(P, c["red"], (0, yy - sg * 0.06, 1.6), (2 * (HW - 0.04), 0.05, 0.8))
        box(P, c["varnish"], (0, yy - sg * 0.06, 2.49), (2 * (HW - 0.04), 0.05, 0.98))
        boarded(P, c["varnish"], (-HW, yy, DECK), Z, X, (0, sg, 0), 1.8, 2 * HW, 14, groove=0.01)
        box(P, c["timber"], (0, yy + sg * 0.03, 2.03), (0.84, 0.05, 1.7))
        box(P, c["varnish"], (0, yy + sg * 0.06, 2.03), (0.66, 0.03, 1.52))
        P.tone = 1.0
        yl = yy + sg * 0.5
        tube(P, c["brass"], [Vector((0, yl, 3.02)), Vector((0, yl, 2.9))], [0.012, 0.012], sides=3)
        K.round_lamp(P, c["brass"], c["glass"], c["brass"], (0, yl, 2.64), (0, sg, 0), r=0.075, h=0.2, G=G)


def porch(P, y_out, sg):
    """One open porch: sg = -1 at the front, +1 at the back. y_out is the line of its outer posts."""
    c = K.CAT
    iron = c["iron"]
    y_in = SY0 if sg < 0 else SY1
    for sx in (-1, 1):
        box(P, iron, (sx * 1.2, y_out, 2.1), (0.07, 0.07, 1.8))                                       # the outer posts
        rail_y = (y_out + y_in) / 2
        # the side railing, with a gap in the middle for the steps
        for a, b in ((y_out, rail_y - 0.28), (rail_y + 0.28, y_in - sg * 0.0)):
            lo, hi = (min(a, b), max(a, b))
            if hi - lo < 0.1:
                continue
            box(P, iron, (sx * 1.2, (lo + hi) / 2, 2.1), (0.04, hi - lo, 0.04))
            box(P, iron, (sx * 1.2, (lo + hi) / 2, 1.5), (0.03, hi - lo, 0.03))
            for t in (0.25, 0.75):
                box(P, iron, (sx * 1.2, lo + (hi - lo) * t, 1.8), (0.025, 0.025, 0.6))
        # two steps down each side
        for k, (z, dx) in enumerate(((0.95, 0.0), (0.7, 0.06))):
            box(P, iron, (sx * (1.2 + dx), rail_y, z), (0.22, 0.6, 0.035))
        for yy in (rail_y - 0.28, rail_y + 0.28):
            box(P, iron, (sx * 1.2, yy, 0.98), (0.03, 0.03, 0.46))
    # the end railing with a gate in the middle
    box(P, iron, (0, y_out, 2.1), (2.4, 0.04, 0.04))
    box(P, iron, (0, y_out, 1.5), (2.4, 0.03, 0.03))
    for x in (-0.9, -0.62, -0.3, 0.3, 0.62, 0.9):
        box(P, iron, (x, y_out, 1.8), (0.025, 0.025, 0.6))
    for x in (-0.38, 0.38):
        box(P, iron, (x, y_out, 1.85), (0.05, 0.05, 1.3))
    box(P, c["brass"], (0, y_out, 1.92), (0.62, 0.03, 0.03))                                           # the gate's brass bar
    box(P, iron, (0, y_out, 1.7), (0.7, 0.025, 0.025))
    P.tone = 1.0


def roof_shell(P, cat, y0, y1, hw, z0, rise, th, n=9, hw_in=None):
    """A curved roof: a closed shell, its eaves at z0 and its crest rise above."""
    prof = []
    for i in range(n + 1):
        x = -hw + 2 * hw * i / n
        prof.append((x, z0 + rise * (1 - (x / hw) ** 2)))
    inner = [(x, z - th) for x, z in prof]
    mid = Vector((0, (y0 + y1) / 2, z0 - 1.0))
    V = lambda x, y, z: P.bm.verts.new((x, y, z))
    ro = [(V(x, y0, z), V(x, y1, z)) for x, z in prof]
    ri = [(V(x, y0, z), V(x, y1, z)) for x, z in inner]
    for i in range(n):
        P.face([ro[i][0], ro[i][1], ro[i + 1][1], ro[i + 1][0]], cat, mid)
        P.face([ri[i][0], ri[i][1], ri[i + 1][1], ri[i + 1][0]], cat, mid, outward=False)
    for e, yy in ((0, y0), (1, y1)):
        ctr = Vector((0, yy + (-1 if e == 0 else 1), z0))
        for i in range(n):
            P.face([ro[i][e], ro[i + 1][e], ri[i + 1][e], ri[i][e]], cat, Vector((0, (y0 + y1) / 2, z0)))
        for s in (0, n):
            P.face([ro[s][0], ro[s][1], ri[s][1], ri[s][0]], cat, Vector((0, (y0 + y1) / 2, z0 - 1)))
    return prof


def roof(P):
    c = K.CAT
    P.smooth = False
    P.tone = 0.62
    roof_shell(P, c["roof"], 0.4, L - 0.4, 1.36, EAVE, 0.12, 0.05)
    raised_roof(P)
    P.tone = 1.0
    for y in (2.4, 3.2, 4.0, 4.8, 5.6):                                                             # five brass ventilators along the crest
        K.brass_vent(P, c["brass"], 0, y, 3.385, 0.65)


RW = 0.62                                                       # the raised roof's half width
RY0, RFY0, RFY1, RY1 = 1.2, 2.0, 6.0, 6.8                         # 5.6 m: a straight 4 m with a curved, sloping end of 0.8 m each way


def raised_roof(P):
    """The raised middle: a solid ridge on the main roof, its sides varnished with louvred openings, its top curved, and at each end it sweeps down
    (smoothly, along its length) to the main roof's own surface, so it is closed at both ends and reaches past the saloon."""
    c = K.CAT
    zmain = lambda x: EAVE + 0.12 * (1 - (x / 1.36) ** 2)
    zfull = lambda x: 3.26 + 0.14 * (1 - (x / RW) ** 2)
    ys = [RY0 + 0.16 * k for k in range(6)] + [RFY1 + 0.16 * k for k in range(6)]
    def sm(y):
        t = 1.0 if RFY0 <= y <= RFY1 else ((y - RY0) / (RFY0 - RY0) if y < RFY0 else (RY1 - y) / (RY1 - RFY1))
        t = max(0.0, min(1.0, t))
        return t * t * (3 - 2 * t)
    zt = lambda x, y: zmain(x) + 0.015 + sm(y) * (zfull(x) - zmain(x) - 0.015)
    xs = [-RW + 2 * RW * i / 6 for i in range(7)]
    P.tone = 0.62
    for j in range(len(ys) - 1):
        for i in range(6):
            quad(P, c["roof"], [(xs[i], ys[j], zt(xs[i], ys[j])), (xs[i + 1], ys[j], zt(xs[i + 1], ys[j])), (xs[i + 1], ys[j + 1], zt(xs[i + 1], ys[j + 1])),
                                (xs[i], ys[j + 1], zt(xs[i], ys[j + 1]))], (0, 0, 1))
    P.tone = 1.0
    for sx in (-1, 1):
        x = sx * RW
        for j in range(len(ys) - 1):
            quad(P, c["varnish"], [(x, ys[j], zmain(x) - 0.01), (x, ys[j + 1], zmain(x) - 0.01), (x, ys[j + 1], zt(x, ys[j + 1])), (x, ys[j], zt(x, ys[j]))], (sx, 0, 0))
        P.tone = 0.35
        for k in range(12):                                                                          # the louvred openings, dark slots
            y = RFY0 + 0.15 + k * (RFY1 - RFY0 - 0.3) / 11
            quad(P, c["iron"], [(sx * (RW + 0.004), y - 0.12, 3.12), (sx * (RW + 0.004), y + 0.12, 3.12), (sx * (RW + 0.004), y + 0.12, 3.22), (sx * (RW + 0.004), y - 0.12, 3.22)], (sx, 0, 0))
        P.tone = 1.0
        box(P, c["brass"], (sx * (RW + 0.006), (RFY0 + RFY1) / 2, 3.258), (0.02, RFY1 - RFY0, 0.025))


def body(G):
    P = Part("body")
    P.tone = 1.0
    P.smooth = False
    c = K.CAT
    box(P, c["timber"], (0, YM, DECK - 0.07), (2 * HW + 0.02, L - 0.9, 0.1))                          # its top 2 cm under the floor boards                          # the deck, running right through both porches
    boarded(P, c["timber"], (-HW + 0.05, 0.48, DECK), Y, X, (0, 0, 1), L - 0.96, 2 * HW - 0.1, 12, groove=0.01)
    saloon(P, G)
    windows(P, G)
    porch(P, 0.62, -1)
    porch(P, L - 0.62, 1)
    roof(P)
    K.underframe(P, L, AX, beam_cat="red", beam_w=2.4, deck_top=DECK, truss=True)
    # the porch lamps' windows: the glazed doors
    for yy, sg in ((SY0, -1), (SY1, 1)):
        quad(G, c["glass"], [(-0.22, yy + sg * 0.08, 1.9), (0.22, yy + sg * 0.08, 1.9), (0.22, yy + sg * 0.08, 2.62), (-0.22, yy + sg * 0.08, 2.62)], (0, sg, 0))
    return P


def tail_lamps():
    P = Part("tail_lamps")
    c = K.CAT
    for sx in (-1, 1):
        K.round_lamp(P, c["brass"], c["redglass"], c["brass"], (sx * 0.7, L - 0.52, DECK), (0, 1, 0), r=0.075, h=0.2, spot=1.25, sides=8)
    return P


def main():
    CFG["materials"] = materials()
    K.begin(CFG)
    G = Part("glass")
    G.smooth = False
    pieces = {"body": (body(G), (0, 0, 0)), "glass": (G, (0, 0, 0)), "tail_lamps": (tail_lamps(), (0, 0, 0))}
    out = os.path.abspath(K.argv()[K.argv().index("--out") + 1]) if "--out" in K.argv() else None
    ok = K.end(CFG, pieces, {"light_front": (0, SY0 - 0.5, 2.7), "light_back": (0, SY1 + 0.5, 2.7)}, out=out)
    if not ok:
        raise SystemExit("CHECKS FAILED")


if __name__ == "__main__":
    main()
