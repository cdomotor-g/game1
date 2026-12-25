"""The guard's van, built to its look sheet and spec: docs/art/sheets/guards-van.png and .md; brief tools/blender/briefs/railway-2.md.

    blender --background --python tools/blender/railway/build_guards_van.py -- [--out PATH]

A short cabin on wheels: faded slate-blue upright boards between rusty brown iron-strapped posts, a lookout box and a capped stovepipe on the roof,
an open porch at the back under the main roof. 5.4 m over the buffers, 2.4 m wide, roof 2.9 m, lookout 3.4 m, stovepipe 3.7 m.
Pieces: body, wheel_F, wheel_B, glass (every pane), tail_lamps (two, on the back beam only); empties hitch_front, hitch_back, smoke, light.
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cars_kit as K  # noqa: E402
from cars_kit import RIGHT, LEFT, X, Y, Z, Part, box, beam, tube, lathe, sweep, rng, quad, pyramid, rivets, boarded  # noqa: E402

L = 5.4
AX = (1.4, 4.0)
HW = 1.2                      # the walls' outer face
WZ0, WZ1 = 1.2, 2.78          # floor top, wall top
YF, YB = 0.45, 3.95           # the cabin: front face, back wall face; the porch runs from YB to the back beam
YE = L - K.BEAM_IN            # the back beam's face, 5.0
ROOF_PEAK = 2.9
WIN_Z0, WIN_Z1 = 1.8, 2.4
WIN_Y = ((0.7, 1.3), (3.1, 3.7))
DOOR_Y = (1.8, 2.6)
DOOR_TOP = 2.6


def materials():
    P = K.C.palette("guards-van")
    return {
        "blue": ("timber", K.soften(K.hexes("#55606b", "#74818f", "#93a0ac"), 0.2, 1.0), 1.0),                # less grey: the brief's blue, eased only a little
        "bluelow": ("timber", K.soften(K.hexes("#575b5c", "#79807f", "#98a09f"), 0.2, 1.0), 1.0),            # the same blue, only a touch browner at the foot
        "post": ("timber", K.soften(P["post"], 0.2), 1.0),
        "timber": ("timber", K.soften(P["timber"], 0.2), 1.0),
        "iron": ("iron", P["iron"], 0.6),
        "roof": ("iron", K.hexes("#2c2925", "#3f3a34", "#5a5249"), 0.8),
        "glass": (None, K.hexes("#1d1612", "#2b211a", "#3a2c22"), 1.0),                                      # dark warm glass by day; the preview's --lit and the game light it
        "red": (None, K.hexes("#6d0f0a", "#a01c14", "#b8281c"), 1.0),                                          # red glass #a01c14, the bright spot weaker
        "rope": (lambda h, w, col: K.C.tint(K.C.tex_rope(h, w), col), K.trio("#927b5e", 0.55, 1.2), 0.5),
    }


CFG = {"tint": {"iron": "base", "blue": "base", "bluelow": "base", "post": "base", "timber": "base"}, "id": "guards-van", "length": L, "axles": AX, "top": 3.7, "tris": 8000, "seed": 77, "materials": None}


# ------------------------------------------------------------------ the walls: upright boards, a browner foot, openings left out
BOARD_W = 0.15
SPANS = {}                                                  # a wall's board grid: (start, count, width), laid once and used by every piece on it
TONES = {}                                                  # one tone a board, whichever piece of the wall it runs through


def panel(P, kind, a0, a1, z0, z1):
    """Boards on a wall, from one grid a wall and one tone a board. kind ('x', sx): the side wall at x = sx * HW, a is Y. ('y', yv, sg): an end wall at y = yv facing sg, a is X.
    A piece that starts or stops inside a board cuts it flat there; only a board's real edges get a joint. The foot (below 1.45) is the same boards in a touch browner paint."""
    c = K.CAT
    if kind[0] == "x":
        sx = kind[1]
        key, lo, hi = ("x", sx), YF, YB
        pt = lambda a, z, h: (sx * (HW + h), a, z)
        nrm = (sx, 0, 0)
    else:
        key, lo, hi = ("y", kind[1]), -1.1, 1.1
        pt = lambda a, z, h: (a, kind[1] + kind[2] * h, z)
        nrm = (0, kind[2], 0)
    if key not in SPANS:
        n = max(1, round((hi - lo) / BOARD_W))
        SPANS[key] = (lo, n, (hi - lo) / n)
    lo, n, w = SPANS[key]
    d = 0.012
    for za, zb, cn in ((z0, min(z1, 1.45), "bluelow"), (max(z0, 1.45), z1, "blue")):
        if zb <= za + 1e-6:
            continue
        for k in range(n):
            ka, kb = lo + k * w, lo + (k + 1) * w
            sa, sb = max(ka, a0), min(kb, a1)
            if sb <= sa + 1e-6:
                continue
            if (key, k) not in TONES:
                TONES[(key, k)] = rng.uniform(0.93, 1.07)
            t = TONES[(key, k)]
            left, right = ka >= a0 - 1e-6, kb <= a1 + 1e-6
            dl, dr = (d if left else 0.0), (d if right else 0.0)
            if sb - sa < dl + dr + 0.01:
                dl = dr = 0.0
            P.tone = t
            quad(P, c[cn], [pt(sa + dl, za, 0), pt(sb - dr, za, 0), pt(sb - dr, zb, 0), pt(sa + dl, zb, 0)], nrm)
            P.tone = t * 0.62
            if left and dl:
                quad(P, c[cn], [pt(ka, za, -d), pt(ka + d, za, 0), pt(ka + d, zb, 0), pt(ka, zb, -d)], nrm)
            if right and dr:
                quad(P, c[cn], [pt(kb - d, za, 0), pt(kb, za, -d), pt(kb, zb, -d), pt(kb - d, zb, 0)], nrm)
    P.tone = 1.0


def window_frame(P, G, plane, c0, w, zc, size=0.6):
    """A square four-paned window: trim round the opening, a cross of glazing bars, the pane (in G). plane: ('x', sx) with c0 the Y of its middle,
    or ('y', yv, sg) with c0 the X."""
    iron = K.CAT["post"]
    h = size / 2
    t = 0.05
    if plane[0] == "x":
        sx = plane[1]
        xp = sx * (HW + 0.02)
        box(P, iron, (xp, c0, zc + h + t / 2), (0.04, size + 2 * t, t))
        box(P, iron, (xp, c0, zc - h - t / 2 - 0.01), (0.06, size + 2 * t, t + 0.02))          # the sill stands proud
        for s in (-1, 1):
            box(P, iron, (xp, c0 + s * (h + t / 2), zc), (0.04, t, size))
        box(P, iron, (xp, c0, zc), (0.045, 0.03, size))
        box(P, iron, (xp, c0, zc), (0.045, size, 0.03))
        quad(G, K.CAT["glass"], [(sx * (HW + 0.002), c0 - h, zc - h), (sx * (HW + 0.002), c0 + h, zc - h), (sx * (HW + 0.002), c0 + h, zc + h), (sx * (HW + 0.002), c0 - h, zc + h)], (sx, 0, 0))
    else:
        yv, sg = plane[1], plane[2]
        yp = yv + sg * 0.02
        box(P, iron, (c0, yp, zc + h + t / 2), (size + 2 * t, 0.04, t))
        box(P, iron, (c0, yp, zc - h - t / 2 - 0.01), (size + 2 * t, 0.06, t + 0.02))
        for s in (-1, 1):
            box(P, iron, (c0 + s * (h + t / 2), yp, zc), (t, 0.04, size))
        box(P, iron, (c0, yp, zc), (0.03, 0.045, size))
        box(P, iron, (c0, yp, zc), (size, 0.045, 0.03))
        quad(G, K.CAT["glass"], [(c0 - h, yv + sg * 0.002, zc - h), (c0 + h, yv + sg * 0.002, zc - h), (c0 + h, yv + sg * 0.002, zc + h), (c0 - h, yv + sg * 0.002, zc + h)], (0, sg, 0))


def walls(P, G):
    c = K.CAT
    P.smooth = False
    for sx in (-1, 1):
        box(P, c["blue"], (sx * 1.14, (YF + YB) / 2, (WZ0 - 0.04 + WZ1 - 0.02) / 2), (0.05, YB - YF - 0.06, WZ1 - 0.02 - WZ0 + 0.04))   # the core: 2 cm behind the joints, short of the ends, under the top
        door = sx == RIGHT
        lo = [(YF, DOOR_Y[0]), (DOOR_Y[1], YB)] if door else [(YF, YB)]
        for a, b in lo:                                                                                       # under the windows
            panel(P, ("x", sx), a, b, WZ0, WIN_Z0)
            panel(P, ("x", sx), a, b, WIN_Z1, WZ1)
        if door:
            panel(P, ("x", sx), DOOR_Y[0], DOOR_Y[1], DOOR_TOP, WZ1)
        edges = [YF, WIN_Y[0][0], WIN_Y[0][1], WIN_Y[1][0], WIN_Y[1][1], YB]
        piers = [(edges[0], edges[1]), (edges[2], edges[3]), (edges[4], edges[5])]
        for a, b in piers:
            if door and a < DOOR_Y[1] and b > DOOR_Y[0]:
                for a2, b2 in ((a, DOOR_Y[0]), (DOOR_Y[1], b)):
                    if b2 > a2 + 1e-6:
                        panel(P, ("x", sx), a2, b2, WIN_Z0, WIN_Z1)
            else:
                panel(P, ("x", sx), a, b, WIN_Z0, WIN_Z1)
        for yc in (sum(WIN_Y[0]) / 2, sum(WIN_Y[1]) / 2):
            window_frame(P, G, ("x", sx), yc, 0, 2.1)
    # the front: plain boards with one lit window in the middle, no lamps
    box(P, c["blue"], (0, YF + 0.05, (WZ0 - 0.04 + WZ1 - 0.02) / 2), (2 * 1.13, 0.05, WZ1 - 0.02 - WZ0 + 0.04))
    panel(P, ("y", YF, -1), -1.1, 1.1, WZ0, WIN_Z0)
    panel(P, ("y", YF, -1), -1.1, 1.1, WIN_Z1, WZ1)
    panel(P, ("y", YF, -1), -1.1, -0.3, WIN_Z0, WIN_Z1)
    panel(P, ("y", YF, -1), 0.3, 1.1, WIN_Z0, WIN_Z1)
    window_frame(P, G, ("y", YF, -1), 0.0, 0, 2.1)
    # the back wall of the cabin, on the porch: boards either side of a plank door
    box(P, c["blue"], (0, YB - 0.05, (WZ0 - 0.04 + WZ1 - 0.02) / 2), (2 * 1.13, 0.05, WZ1 - 0.02 - WZ0 + 0.04))
    panel(P, ("y", YB, 1), -1.1, -0.4, WZ0, WZ1)
    panel(P, ("y", YB, 1), 0.4, 1.1, WZ0, WZ1)
    panel(P, ("y", YB, 1), -0.4, 0.4, DOOR_TOP, WZ1)
    plank_door(P, ("y", YB, 1), 0.0, 0.8)
    plank_door(P, ("x", RIGHT), (DOOR_Y[0] + DOOR_Y[1]) / 2, DOOR_Y[1] - DOOR_Y[0])


def plank_door(P, plane, c0, w):
    c = K.CAT
    h = DOOR_TOP - WZ0
    zc = WZ0 + h / 2
    if plane[0] == "x":
        sx = plane[1]
        box(P, c["timber"], (sx * (HW + 0.004), c0, zc), (0.012, w, h))
        boarded(P, c["timber"], (sx * (HW + 0.024), c0 - w / 2, WZ0), Z, Y, (sx, 0, 0), h, w, 6, groove=0.01, tones=(0.85, 1.1))
        for s in (-1, 1):
            box(P, c["iron"], (sx * (HW + 0.03), c0 + s * (w / 2 + 0.03), zc), (0.05, 0.06, h + 0.06))
        box(P, c["iron"], (sx * (HW + 0.03), c0, DOOR_TOP + 0.03), (0.05, w + 0.12, 0.06))
        box(P, c["iron"], (sx * (HW + 0.04), c0 + w / 2 - 0.1, zc), (0.04, 0.05, 0.14))                  # the handle
    else:
        yv, sg = plane[1], plane[2]
        box(P, c["timber"], (c0, yv + sg * 0.004, zc), (w, 0.012, h))
        boarded(P, c["timber"], (c0 - w / 2, yv + sg * 0.024, WZ0), Z, X, (0, sg, 0), h, w, 6, groove=0.01, tones=(0.85, 1.1))
        for s in (-1, 1):
            box(P, c["iron"], (c0 + s * (w / 2 + 0.03), yv + sg * 0.03, zc), (0.06, 0.05, h + 0.06))
        box(P, c["iron"], (c0, yv + sg * 0.03, DOOR_TOP + 0.03), (w + 0.12, 0.05, 0.06))
        box(P, c["iron"], (c0 + w / 2 - 0.1, yv + sg * 0.04, zc), (0.05, 0.04, 0.14))


def posts(P):
    """Rusty brown posts with iron straps: at the corners of the cabin and each side of the door and windows."""
    c = K.CAT
    h = WZ1 - WZ0
    for sx in (-1, 1):
        for y in (YF + 0.05, 1.55, 2.85, YB - 0.05):
            P.tone = rng.uniform(0.9, 1.1)
            box(P, c["post"], (sx * (HW + 0.02), y, (WZ0 + WZ1) / 2), (0.05, 0.11, h))
            for z in (1.35, 2.0, 2.65):
                box(P, c["iron"], (sx * (HW + 0.03), y, z), (0.05, 0.14, 0.045))
            rivets(P, c["iron"], [(sx * (HW + 0.0575), y, z) for z in (1.35, 2.0, 2.65)], (sx, 0, 0), 0.035, 0.012)
    for yv, sg in ((YF, -1), (YB, 1)):                                                                      # the posts round the end corners
        for sx in (-1, 1):
            box(P, c["post"], (sx * 1.14, yv + sg * 0.03, (WZ0 + WZ1) / 2), (0.1, 0.05, h))
            for z in (1.35, 2.0, 2.65):
                box(P, c["iron"], (sx * 1.14, yv + sg * 0.04, z), (0.12, 0.045, 0.045))
    P.tone = 1.0


# ------------------------------------------------------------------ the roofs
def arch(P, cat, y0, y1, hw, ze, zp, th, n=8):
    xs = [-hw + 2 * hw * i / n for i in range(n + 1)]
    f = lambda x: ze + (zp - ze) * (1 - (x / hw) ** 2)
    for i in range(n):
        a, b = xs[i], xs[i + 1]
        mx = (a + b) / 2
        nz = (0, 0, 1)
        quad(P, cat, [(a, y0, f(a)), (b, y0, f(b)), (b, y1, f(b)), (a, y1, f(a))], (-(f(b) - f(a)) / (b - a) * 0.0 + 0, 0, 1))
        quad(P, cat, [(a, y0, f(a) - th), (b, y0, f(b) - th), (b, y1, f(b) - th), (a, y1, f(a) - th)], (0, 0, -1))
        quad(P, cat, [(a, y0, f(a)), (b, y0, f(b)), (b, y0, f(b) - th), (a, y0, f(a) - th)], (0, -1, 0))
        quad(P, cat, [(a, y1, f(a)), (b, y1, f(b)), (b, y1, f(b) - th), (a, y1, f(a) - th)], (0, 1, 0))
    for x, sg in ((-hw, -1), (hw, 1)):
        quad(P, cat, [(x, y0, f(x)), (x, y1, f(x)), (x, y1, f(x) - th), (x, y0, f(x) - th)], (sg, 0, 0))


def roofs(P, G):
    c = K.CAT
    P.smooth = False
    ze = WZ1
    arch(P, c["roof"], YF - 0.03, YE, 1.3, ze, ROOF_PEAK, 0.07)
    K.arch_plate(P, c["blue"], YF - 0.0, -1, 1.3, ze, ze - 0.07, 0.12, n=8, xr=0.8)                      # the front's arched head under the roof
    # ribs over the sheet, an iron edge along each eave
    for y in (0.9, 3.4, 3.95, 4.5):
        pts = [Vector((x, y, ze + (ROOF_PEAK - ze) * (1 - (x / 1.3) ** 2) + 0.02)) for x in (-1.3, -0.65, 0, 0.65, 1.3)]
        tube(P, c["iron"], pts, [0.018] * len(pts), sides=3)
    for sx in (-1, 1):
        box(P, c["iron"], (sx * 1.3, (YF + YE) / 2, ze - 0.035), (0.04, YE - YF, 0.05))
    # the lookout: a plinth, glazing all round between little posts, a curved roof of its own
    y0, y1, hw = 1.45, 2.65, 0.6
    zb, zt = 2.88, 3.28
    box(P, c["post"], (0, (y0 + y1) / 2, zb + 0.075), (2 * hw, y1 - y0, 0.15))
    zg0, zg1 = zb + 0.15, zt - 0.04
    for sx in (-1, 1):
        for yy in (y0, (y0 + y1) / 2 - 0.3, (y0 + y1) / 2, (y0 + y1) / 2 + 0.3, y1):
            box(P, c["post"], (sx * hw, yy, (zg0 + zg1) / 2), (0.07, 0.07, zg1 - zg0))
    for yv, sg in ((y0, -1), (y1, 1)):
        for xx in (-hw, -0.2, 0.2, hw):
            box(P, c["post"], (xx, yv, (zg0 + zg1) / 2), (0.07, 0.07, zg1 - zg0))
    box(P, c["post"], (0, (y0 + y1) / 2, zt - 0.02), (2 * hw + 0.07, y1 - y0 + 0.07, 0.05))
    for sx in (-1, 1):                                                                                      # the panes
        for k in range(4):
            ya = y0 + 0.035 + k * (y1 - y0 - 0.07) / 4
            yb = ya + (y1 - y0 - 0.07) / 4 - 0.035
            quad(G, c["glass"], [(sx * hw, ya + 0.0175, zg0), (sx * hw, yb, zg0), (sx * hw, yb, zg1), (sx * hw, ya + 0.0175, zg1)], (sx, 0, 0))
    for yv, sg in ((y0, -1), (y1, 1)):
        for xa, xb in ((-hw + 0.035, -0.2 - 0.035), (-0.2 + 0.035, 0.2 - 0.035), (0.2 + 0.035, hw - 0.035)):
            quad(G, c["glass"], [(xa, yv, zg0), (xb, yv, zg0), (xb, yv, zg1), (xa, yv, zg1)], (0, sg, 0))
    arch(P, c["roof"], y0 - 0.12, y1 + 0.12, hw + 0.12, zt, 3.4, 0.06, n=6)
    for yv, sg in ((y0 - 0.02, -1), (y1 + 0.02, 1)):                                                         # an arched head closes each end under the curved roof
        K.arch_plate(P, c["post"], yv, sg, hw + 0.12, zt + 0.005, zt - 0.06, 0.12, n=8, xr=0.48)
    # the stovepipe behind it, capped
    yp = 3.0
    lathe(P, c["iron"], (0, yp, 2.84), Z, X, [(0, 0.065, 0.065), (0.55, 0.065, 0.065), (0.57, 0.1, 0.1), (0.62, 0.1, 0.1), (0.64, 0.065, 0.065), (0.7, 0.065, 0.065),
                                              (0.72, 0.13, 0.13), (0.84, 0.13, 0.13)], sides=8, caps=(True, True))
    lathe(P, c["iron"], (0, yp, 2.84), Z, X, [(0.0, 0.1, 0.1), (0.1, 0.1, 0.1)], sides=8)


# ------------------------------------------------------------------ the porch
def porch(P, G):
    c = K.CAT
    P.smooth = False
    ylen = YE - YB
    box(P, c["timber"], (0, (YB + YE) / 2 - 0.015, WZ0 - 0.08), (2 * HW, ylen - 0.03, 0.12))                       # its top 2 cm under the boards
    boarded(P, c["timber"], (-1.15, YB, WZ0), Y, X, (0, 0, 1), ylen, 2.3, 12, groove=0.01, tones=(0.8, 1.1))
    # the back corner posts hold up the roof
    for sx in (-1, 1):
        box(P, c["post"], (sx * 1.14, YE - 0.07, (WZ0 + ROOF_PEAK - 0.1) / 2 + 0.0), (0.1, 0.1, WZ1 - WZ0))
        for z in (1.4, 2.1, 2.7):
            box(P, c["iron"], (sx * 1.14, YE - 0.07, z), (0.12, 0.12, 0.04))
    # the railing: across the whole back, and along each side from the cabin to the gap where the steps go down
    rz0, rz1 = WZ0 + 0.05, 2.1
    yb = YE - 0.07
    box(P, c["iron"], (0, yb, rz1), (2.3, 0.045, 0.05))
    box(P, c["iron"], (0, yb, 1.65), (2.3, 0.035, 0.03))
    box(P, c["iron"], (0, yb, WZ0 + 0.1), (2.3, 0.035, 0.05))
    for i in range(8):
        x = -1.1 + i * 2.2 / 7
        tube(P, c["iron"], [Vector((x, yb, rz0)), Vector((x, yb, rz1))], [0.015, 0.015], sides=4)
    for sx in (-1, 1):
        xs = sx * 1.14
        ya, yz = YB + 0.05, 4.35
        box(P, c["iron"], (xs, (ya + yz) / 2, rz1), (0.045, yz - ya, 0.05))
        box(P, c["iron"], (xs, (ya + yz) / 2, 1.65), (0.035, yz - ya, 0.03))
        box(P, c["iron"], (xs, (ya + yz) / 2, WZ0 + 0.1), (0.035, yz - ya, 0.05))
        box(P, c["iron"], (xs, yz, (rz0 + rz1) / 2), (0.06, 0.06, rz1 - rz0))
        for yy in (4.1, 4.22):
            tube(P, c["iron"], [Vector((xs, yy, rz0)), Vector((xs, yy, rz1))], [0.015, 0.015], sides=4)
        # the two steps down in the gap
        for z in (1.0, 0.78):
            box(P, c["iron"], (sx * 1.27, 4.6, z), (0.22, 0.5, 0.04))
        for yy in (4.38, 4.82):
            box(P, c["iron"], (sx * 1.27, yy, 1.0), (0.22, 0.04, 0.46))
    # the door's two steps below it, on the right
    for z in (1.0, 0.78):
        box(P, c["iron"], (RIGHT * 1.27, (DOOR_Y[0] + DOOR_Y[1]) / 2, z), (0.22, 0.9, 0.04))
    for yy in (DOOR_Y[0] + 0.03, DOOR_Y[1] - 0.03):
        box(P, c["iron"], (RIGHT * 1.27, yy, 1.0), (0.22, 0.04, 0.46))
    # the bench against the back wall on the right, with a coil of rope on it
    bx = RIGHT * 0.78
    box(P, c["timber"], (bx, YB + 0.25, 1.6), (0.8, 0.34, 0.05))
    box(P, c["timber"], (bx, YB + 0.09, 1.85), (0.8, 0.04, 0.35))
    for dx in (-0.36, 0.36):
        for dy in (0.12, 0.38):
            box(P, c["timber"], (bx + dx, YB + dy, 1.4), (0.045, 0.045, 0.4))
    lathe(P, c["rope"], (bx - 0.05, YB + 0.27, 1.625), Z, X, [(0, 0.16, 0.16), (0.04, 0.17, 0.17), (0.12, 0.15, 0.15), (0.14, 0.09, 0.09)], sides=10, caps=(True, True))
    lathe(P, c["rope"], (bx - 0.05, YB + 0.27, 1.625), Z, X, [(0.1, 0.17, 0.17), (0.13, 0.17, 0.17)], sides=10)
    # the brake wheel on its post, and a bucket, on the left
    wx = LEFT * 0.8
    wy = YB + 0.3
    tube(P, c["iron"], [Vector((wx, wy, WZ0)), Vector((wx, wy, 2.0))], [0.03, 0.03], sides=6, caps=(True, True))
    pts, axes = [], []
    for i in range(16):
        a = 2 * math.pi * i / 16
        r = Vector((math.cos(a), 0, math.sin(a)))
        pts.append(Vector((wx, wy + 0.04, 2.15)) + r * 0.2)
        axes.append((Y, r))
    sweep(P, c["iron"], pts, axes, 0.012, 0.012, closed=True)
    for k in range(4):
        a = math.pi * k / 4
        d = Vector((math.cos(a), 0, math.sin(a)))
        beam(P, c["iron"], Vector((wx, wy + 0.04, 2.15)) - d * 0.2, Vector((wx, wy + 0.04, 2.15)) + d * 0.2, 0.02, 0.02, up=Y)
    lathe(P, c["iron"], (wx + LEFT * 0.0, YB + 0.55, WZ0), Z, X, [(0, 0.11, 0.11), (0.28, 0.15, 0.15), (0.29, 0.0, 0.0)], sides=10, caps=(True, False))
    tube(P, c["iron"], [Vector((wx - 0.14, YB + 0.55, WZ0 + 0.26)), Vector((wx, YB + 0.55, WZ0 + 0.38)), Vector((wx + 0.14, YB + 0.55, WZ0 + 0.26))], [0.008] * 3, sides=3)
    # the warm lantern on a bracket by the door
    lx, ly, lz = RIGHT * 0.8, YB + 0.2, 2.15
    beam(P, c["iron"], Vector((lx, YB, lz + 0.1)), Vector((lx, ly, lz + 0.1)), 0.03, 0.03, up=Z)
    K.round_lamp(P, c["iron"], c["glass"], c["iron"], (lx, ly, lz - 0.14), (1, 0, 0), r=0.075, h=0.2, G=G)
    K.round_lamp(G, c["glass"], c["glass"], c["glass"], (lx, ly, lz - 0.14), (-1, 0, 0), r=0.01, h=0.01) if False else None


def tail_lamps():
    """Two red lamps standing on the back beam: an iron housing and a red lens with a bright spot, facing back."""
    P = Part("tail_lamps")
    c = K.CAT
    P.smooth = False
    for sx in (-1, 1):
        K.round_lamp(P, c["iron"], c["red"], c["iron"], (sx * 0.55, YE - 0.1, 1.16), (0, 1, 0), r=0.075, h=0.2, spot=1.25, sides=6)
    return P


def body():
    SPANS.clear()
    TONES.clear()
    P = Part("body")
    G = Part("glass")
    P.tone = 1.0
    walls(P, G)
    posts(P)
    roofs(P, G)
    porch(P, G)
    P.smooth = False
    box(P, K.CAT["timber"], (0, (YF + YB) / 2, WZ0 - 0.08), (2 * HW, YB - YF, 0.12))
    K.underframe(P, L, AX, beam_cat="iron", deck_top=WZ0)
    return P, G


def main():
    CFG["materials"] = materials()
    K.begin(CFG)
    b, g = body()
    pieces = {"body": (b, (0, 0, 0)), "glass": (g, (0, 0, 0)), "tail_lamps": (tail_lamps(), (0, 0, 0))}
    out = os.path.abspath(K.argv()[K.argv().index("--out") + 1]) if "--out" in K.argv() else None
    ok = K.end(CFG, pieces, {"smoke": (0, 3.0, 3.7), "light": (RIGHT * 0.8, YB + 0.2, 2.05)}, out=out)
    if not ok:
        raise SystemExit("CHECKS FAILED")


if __name__ == "__main__":
    main()
