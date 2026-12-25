"""The mail van, built to its look sheet and spec: docs/art/sheets/mail-van.png and .md; brief tools/blender/briefs/railway-2.md.

    blender --background --python tools/blender/railway/build_mail_van.py -- [--out PATH]

5.9 m over the buffers, 2.5 m wide, roof 3.2 m, ventilators 3.5 m. Upright red boards, golden corner posts, a brass line at the foot, red end beams,
two brass ventilators on a dark grey curved roof. The right side's one sliding door is slid open to the rear on its top rail (sacks and trunks inside);
the left side's is shut. Each side: a long step, a small barred window, a brass letter slot, a brass lantern. Front: ladder and a round window in a red ring.
Back: a ladder only. Pieces: body, wheel_F, wheel_B, empties hitch_front, hitch_back, light.
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cars_kit as K  # noqa: E402
from cars_kit import RIGHT, X, Y, Z, Part, box, beam, tube, lathe, rng, quad, rivets, boarded, K_ycyl  # noqa: E402

L = 5.9
AX = (1.5, 4.4)
DECK = 1.2
WALL_TOP = 3.0
Y0, Y1 = 0.45, L - 0.45
YM = L / 2
HW = 1.25
CORE = 1.235                         # the wall's solid face, just under the boards
D0, D1 = 1.5, 3.1                    # the door's opening
OZ0, OZ1 = 1.3, 2.8                  # its sill and header
LS = -RIGHT                          # the left side's sign in x

# the colours the carriage shares (same red, gold, brass): simple dicts so build_carriage can copy them
RED = K.hexes("#6d2f27", "#8f4036", "#a44f43")
GOLD = K.hexes("#805b2e", "#c9994a", "#ddb05e")
BRASS = None                          # the Reach Flyer's own brass, read in materials()


def materials():
    P = K.C.palette("mail-van")
    brass = K.C.palette("reach-flyer")["brass"]
    return {
        "red": ("timber", RED, 1.0), "iron": ("iron", P["iron"], 0.6), "roof": ("canvas", K.hexes("#2f2b27", "#4d4741", "#625b53"), 0.9), "gold": ("timber", GOLD, 1.0),
        "brass": ("iron", brass, 0.5), "sack": ("canvas", P["sack"], 0.8), "leather": ("hide", P["leather"], 0.6),
        "glass": (None, K.hexes("#1c1f22", "#2c3235", "#3a4246"), 1.0),
    }


CFG = {"id": "mail-van", "length": L, "axles": AX, "top": 3.5, "tris": 7000, "seed": 41, "materials": None}


def roof_prism(P, c, y0, y1, hw, ze, rise, thick, n=10):
    xs = [-hw + 2 * hw * i / n for i in range(n + 1)]
    zt = [ze + rise * (1 - (x / hw) ** 2) for x in xs]
    for i in range(n):
        P.tone = 1.0
        a, b = xs[i], xs[i + 1]
        quad(P, c, [(a, y0, zt[i]), (b, y0, zt[i + 1]), (b, y1, zt[i + 1]), (a, y1, zt[i])], (0, 0, 1))
        quad(P, c, [(a, y0, zt[i] - thick), (b, y0, zt[i + 1] - thick), (b, y1, zt[i + 1] - thick), (a, y1, zt[i] - thick)], (0, 0, -1))
        quad(P, c, [(a, y0, zt[i]), (b, y0, zt[i + 1]), (b, y0, zt[i + 1] - thick), (a, y0, zt[i] - thick)], (0, -1, 0))
        quad(P, c, [(a, y1, zt[i]), (b, y1, zt[i + 1]), (b, y1, zt[i + 1] - thick), (a, y1, zt[i] - thick)], (0, 1, 0))
    for sx, i in ((-1, 0), (1, n)):
        quad(P, c, [(xs[i], y0, zt[i]), (xs[i], y1, zt[i]), (xs[i], y1, zt[i] - thick), (xs[i], y0, zt[i] - thick)], (sx, 0, 0))
    # a thin iron trim along each eave
    P.tone = 0.8


def vent(P, y):
    br = K.CAT["brass"]
    z0 = 3.2
    lathe(P, br, (0, y, z0), Z, X, [(0, 0.13, 0.13), (0.04, 0.13, 0.13), (0.08, 0.07, 0.07), (0.16, 0.07, 0.07), (0.2, 0.16, 0.16), (0.26, 0.15, 0.15), (0.3, 0.0, 0.0)],
          sides=8, caps=(True, False))


def window(P, sx, y, zc):
    """A small barred window outside the wall on side sx: a frame, a dark pane, three bars."""
    iron, glass = K.CAT["iron"], K.CAT["glass"]
    xo = sx * (HW + 0.012)
    w, h = 0.42, 0.55
    for dy in (-w / 2, w / 2):
        box(P, iron, (xo, y + dy, zc), (0.04, 0.045, h + 0.06))
    for dz in (-h / 2, h / 2):
        box(P, iron, (xo, y, zc + dz), (0.04, w + 0.06, 0.045))
    box(P, glass, (sx * (HW + 0.002), y, zc), (0.02, w, h))
    for k in (-1, 0, 1):
        box(P, iron, (sx * (HW + 0.02), y + k * 0.11, zc), (0.02, 0.025, h))
    box(P, iron, (sx * (HW + 0.025), y, zc), (0.02, w, 0.025))


def fittings(P, sx):
    """The window, letter slot, lantern and long step on side sx."""
    iron, br = K.CAT["iron"], K.CAT["brass"]
    window(P, sx, 0.9, 2.45)
    box(P, br, (sx * (HW + 0.01), 0.9, 1.78), (0.025, 0.34, 0.12))                          # the letter slot's plate
    box(P, K.CAT["glass"], (sx * (HW + 0.025), 0.9, 1.78), (0.01, 0.24, 0.025))
    xl = sx * 1.31
    beam(P, iron, Vector((sx * HW, 1.28, 2.05)), Vector((xl, 1.28, 2.05)), 0.03, 0.03, up=Z)           # the lantern on its bracket
    lathe(P, br, (xl, 1.28, 1.78), Z, X, [(0, 0.05, 0.05), (0.02, 0.065, 0.065), (0.2, 0.065, 0.065), (0.25, 0.04, 0.04), (0.29, 0.0, 0.0)], sides=6, caps=(True, False))
    ys = (D0 + D1) / 2
    box(P, iron, (sx * 1.265, ys, 0.96), (0.26, 1.9, 0.05))                                   # the long step under the door
    for dy in (-0.8, 0.8):
        box(P, iron, (sx * 1.1, ys + dy, 1.04), (0.05, 0.05, 0.2))
        box(P, iron, (sx * 1.23, ys + dy, 0.99), (0.2, 0.05, 0.04))
    box(P, iron, (sx * 1.38, ys, 0.99), (0.03, 1.9, 0.08))


def door_panel(P, sx, xo, y0, y1, z0, z1):
    """A plank door on the outside of the wall: a slab, upright boards, a middle rail and two stiles, a brass handle."""
    red, iron, br = K.CAT["red"], K.CAT["iron"], K.CAT["brass"]
    t = 0.05
    box(P, red, (xo - sx * 0.0, (y0 + y1) / 2, (z0 + z1) / 2), (t, y1 - y0, z1 - z0))
    boarded(P, red, (xo + sx * (t / 2 + 0.006), y0 + 0.06, z0 + 0.06), Z, Y, (sx, 0, 0), z1 - z0 - 0.12, y1 - y0 - 0.12, 8, groove=0.01)
    xf = xo + sx * (t / 2 + 0.012)
    P.tone = 0.9
    for yy in (y0 + 0.03, y1 - 0.03):
        box(P, red, (xf, yy, (z0 + z1) / 2), (0.03, 0.07, z1 - z0))
    for zz in (z0 + 0.03, z1 - 0.03, (z0 + z1) / 2):
        box(P, red, (xf + sx * 0.006, (y0 + y1) / 2, zz), (0.03, y1 - y0, 0.09))
    box(P, br, (xf + sx * 0.02, y1 - 0.14, (z0 + z1) / 2 + 0.05), (0.03, 0.03, 0.2))
    P.tone = 1.0


def body_walls(P):
    c = K.CAT
    R = RIGHT
    # the core: the whole van but the right side's wall, then the right wall in pieces round the opening
    box(P, c["red"], ((R * 0.8 + LS * CORE) / 2, YM, (DECK + WALL_TOP) / 2), (abs(R * 0.8 - LS * CORE), Y1 - Y0, WALL_TOP - DECK))
    xc = R * (0.8 + CORE) / 2
    wid = CORE - 0.8
    for ya, yb, za, zb in ((Y0, D0, DECK, WALL_TOP), (D1, Y1, DECK, WALL_TOP), (D0, D1, DECK, OZ0), (D0, D1, OZ1, WALL_TOP)):
        box(P, c["red"], (xc, (ya + yb) / 2, (za + zb) / 2), (wid, yb - ya, zb - za))
    P.tone = 0.4
    box(P, c["iron"], (R * 0.795, (D0 + D1) / 2, (OZ0 + OZ1) / 2), (0.02, D1 - D0, OZ1 - OZ0))        # the dark back of the opening
    P.tone = 1.0
    P.smooth = False
    # the boards, upright
    wb = 0.2
    for ya, yb in ((Y0, D0), (D1, Y1)):                                                          # right side, either side of the opening
        boarded(P, c["red"], (R * HW, ya, DECK), Z, Y, (R, 0, 0), WALL_TOP - DECK, yb - ya, max(2, round((yb - ya) / wb)), groove=0.012)
    boarded(P, c["red"], (R * HW, D0, DECK), Z, Y, (R, 0, 0), OZ0 - DECK, D1 - D0, 8, groove=0.012)
    boarded(P, c["red"], (R * HW, D0, OZ1), Z, Y, (R, 0, 0), WALL_TOP - OZ1, D1 - D0, 8, groove=0.012)
    # the left side: boards either side of the shut door, which has its own
    for ya, yb in ((Y0, D0), (D1, Y1)):
        boarded(P, c["red"], (LS * HW, ya, DECK), Z, Y, (LS, 0, 0), WALL_TOP - DECK, yb - ya, max(2, round((yb - ya) / wb)), groove=0.012)
    boarded(P, c["red"], (LS * HW, D0, DECK), Z, Y, (LS, 0, 0), OZ0 - DECK, D1 - D0, 8, groove=0.012)
    boarded(P, c["red"], (LS * HW, D0, OZ1), Z, Y, (LS, 0, 0), WALL_TOP - OZ1, D1 - D0, 8, groove=0.012)
    door_panel(P, LS, LS * (HW + 0.03), D0 + 0.04, D1 - 0.04, OZ0 + 0.0, OZ1)
    # the right door, slid open to the rear on its top rail
    door_panel(P, R, R * (HW + 0.06), D1 - 0.05, D1 - 0.05 + (D1 - D0) - 0.04, OZ0, OZ1)
    for sx in (-1, 1):
        beam(P, c["iron"], Vector((sx * (HW + 0.1), D0 - 0.12, OZ1 + 0.1)), Vector((sx * (HW + 0.1), (D1 + (D1 - D0) if sx == R else D1) + 0.1, OZ1 + 0.1)), 0.07, 0.05, up=Z)
        box(P, c["iron"], (sx * (HW + 0.06), D0 - 0.05, OZ1 + 0.06), (0.1, 0.04, 0.1))
        box(P, c["iron"], (sx * (HW + 0.06), (D1 + (D1 - D0) - 0.2) if sx == R else D1 - 0.1, OZ1 + 0.06), (0.1, 0.04, 0.1))
    # the ends
    for yo, sg in ((Y0, -1), (Y1, 1)):
        box(P, c["red"], (0, yo - sg * 0.06, (DECK + WALL_TOP) / 2), (2 * CORE, 0.1, WALL_TOP - DECK))
        boarded(P, c["red"], (-HW, yo, DECK), Z, X, (0, sg, 0), WALL_TOP - DECK, 2 * HW, 12, groove=0.012)
    # the golden corner posts, the brass line at the foot, the floor
    for sx in (-1, 1):
        for yo, sg in ((Y0, -1), (Y1, 1)):
            box(P, c["gold"], (sx * (HW - 0.02), yo - sg * 0.06, (DECK + WALL_TOP) / 2), (0.1, 0.1, WALL_TOP - DECK))
        box(P, c["brass"], (sx * (HW + 0.012), YM, 1.26), (0.02, Y1 - Y0 - 0.1, 0.035))
    for yo, sg in ((Y0, -1), (Y1, 1)):
        box(P, c["brass"], (0, yo - sg * 0.09, 1.26), (2 * HW - 0.1, 0.02, 0.035))
    box(P, c["iron"], (0, YM, DECK - 0.05), (2 * HW, Y1 - Y0, 0.1))
    # the roof: dark grey, curved, overhanging
    roof_prism(P, c["roof"], Y0 - 0.12, Y1 + 0.12, 1.3, WALL_TOP, 0.2, 0.09)
    for sx in (-1, 1):
        box(P, c["iron"], (sx * 1.27, YM, WALL_TOP - 0.01), (0.03, Y1 - Y0 + 0.2, 0.05))
    vent(P, 1.5)
    vent(P, 4.4)


def body_ends(P):
    c = K.CAT
    iron = c["iron"]
    for yo, sg in ((Y0, -1), (Y1, 1)):
        yw = yo + sg * 0.12
        for xx in (-0.45, -0.25):                                                           # the ladder's rails
            box(P, iron, (xx, yw, 2.15), (0.04, 0.04, 1.6))
        for k in range(7):
            box(P, iron, (-0.35, yw, 1.5 + k * 0.22), (0.24, 0.035, 0.035))
        for xx in (-0.45, -0.25):
            box(P, iron, (xx, yw - sg * 0.05, 1.4), (0.04, 0.1, 0.04))
    # the round window in a red ring, front only
    yw = Y0 - 0.02
    K_ycyl(P, c["red"], 0.35, 2.2, yw + 0.0, yw + 0.05, 0.24, 14)
    K_ycyl(P, c["red"], 0.35, 2.2, yw - 0.02, yw + 0.0, 0.2, 14)
    K_ycyl(P, c["glass"], 0.35, 2.2, yw - 0.035, yw - 0.02, 0.16, 12)
    K_ycyl(P, c["brass"], 0.35, 2.2, yw - 0.02, yw - 0.012, 0.21, 14, caps=(True, True))


def interior(P):
    """What shows through the open door: cream sacks and two brown trunks against the dark back."""
    c = K.CAT
    R = RIGHT
    x = R * 1.0
    z = OZ0
    for k, (y, n) in enumerate(((D0 + 0.4, 3), (D0 + 1.12, 2))):
        for j in range(n):
            P.tone = rng.uniform(0.92, 1.1)
            r, h = 0.21, 0.48
            lathe(P, c["sack"], (x + rng.uniform(-0.04, 0.04), y + rng.uniform(-0.03, 0.03), z + j * 0.47), Z, X,
                  [(0, r * 0.75, r * 0.75), (0.12 * h, r, r * 0.95), (0.55 * h, r * 1.08, r), (0.9 * h, r * 0.8, r * 0.75), (h, r * 0.3, r * 0.3)], sides=8, caps=(True, False))
    P.tone = 1.0
    for zz, w in ((z, 0.6), (z + 0.36, 0.5)):
        box(P, c["leather"], (R * 0.95, D0 + 1.25, zz + 0.18), (0.4, w, 0.34))
        box(P, c["brass"], (R * 0.95 + R * 0.205, D0 + 1.25, zz + 0.24), (0.02, 0.07, 0.06))
        box(P, c["iron"], (R * 0.95, D0 + 1.25, zz + 0.18), (0.42, 0.04, 0.35))


def body():
    P = Part("body")
    P.tone = 1.0
    P.smooth = False
    body_walls(P)
    body_ends(P)
    interior(P)
    for sx in (-1, 1):
        fittings(P, sx)
    K.underframe(P, L, AX, beam_cat="red", deck_top=DECK)
    return P


def main():
    CFG["materials"] = materials()
    K.begin(CFG)
    pieces = {"body": (body(), (0, 0, 0))}
    out = os.path.abspath(K.argv()[K.argv().index("--out") + 1]) if "--out" in K.argv() else None
    ok = K.end(CFG, pieces, {"light": (RIGHT * 1.31, 1.28, 1.9)}, out=out)
    if not ok:
        raise SystemExit("CHECKS FAILED")


if __name__ == "__main__":
    main()
