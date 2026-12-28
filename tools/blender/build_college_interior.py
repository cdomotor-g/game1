"""The rooms of the University and the Library (docs/art/sheets/university.md, library.md), in the middle castle's own materials (build_castle_interior.py):
old limestone, oak, plank doors, leather books. One node a room (`room_<id>`), its panes of daylight apart (`glass_<room>`), markers for the lamps
(`flame_`, `candle_`) and the parts that move. What an experiment does is drawn by the game (docs/js/college.js); here stands what it stands on.

    blender --background --python tools/blender/build_college_interior.py -- --which university|library [--out PATH]

Metres, x to the right, y up, z towards the front; the frame is the outside model's, so a wall in here stands where the wall out there does.
Age: old, both; kinder indoors than out (the castle's rooms: floors and stair edges worn, no moss, no streaks).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_castle_interior as CI  # noqa: E402
from build_castle_interior import C, K, P, Q, REF, bh, box, oi, quad, wall  # noqa: E402

DOCS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "world", "models", "college"))
rng = bh.rng


# ------------------------------------------------------------------ pictures of its own (they take the cells of the castle's banner, tapestry and stained glass)
def tex_page(h, w):
    r = CI.np.random.default_rng(12)
    img = Image.new("RGB", (w * 4, h * 4), (226, 208, 166))
    d = ImageDraw.Draw(img)
    W, H = img.size
    d.rectangle([W * .1, H * .07, W * .34, H * .26], fill=(150, 40, 30))
    d.rectangle([W * .14, H * .095, W * .30, H * .235], outline=(214, 170, 80), width=4)
    y = .085
    while y < .92:
        x0 = .39 if y < .27 else .1
        x = x0
        while x < .88:
            t = min(.9 - x, r.uniform(.03, .10))
            d.line([(W * x, H * y), (W * (x + t), H * y)], fill=(74, 52, 36), width=max(3, int(H * .008)))
            x += t + .02
        y += .042
    return oi.shrink(img, w, h)


def tex_studies(h, w):
    """Six framed studies: a candle in a jar, a tall glass, a lens, a prism, a hump, a pillar and its shadow."""
    img = Image.new("RGB", (w * 4, h * 4), (44, 62, 56))
    d = ImageDraw.Draw(img)
    W, H = img.size
    ink, gold, pap = (62, 42, 30), (196, 150, 62), (226, 210, 170)
    d.rectangle([0, 0, W - 1, H - 1], outline=(70, 42, 24), width=int(W * .03))
    for i in range(6):
        cx, cy = W * (.22 + .28 * (i % 3)), H * (.28 + .44 * (i // 3))
        a, b = W * .115, H * .17
        d.rectangle([cx - a, cy - b, cx + a, cy + b], fill=pap, outline=gold, width=int(W * .012))
        q = lambda px, py: (cx + px * a, cy + py * b)          # noqa: E731
        lw = int(W * .009)
        if i == 0:
            d.arc([*q(-.5, -.75), *q(.5, .3)], 180, 360, fill=ink, width=lw)
            d.line([q(-.5, -.2), q(-.5, .55)], fill=ink, width=lw)
            d.line([q(.5, -.2), q(.5, .55)], fill=ink, width=lw)
            d.line([q(-.7, .58), q(.7, .58)], fill=ink, width=lw * 2)
            d.ellipse([*q(-.24, -.1), *q(.24, .4)], fill=(196, 150, 100), outline=ink, width=lw)
        elif i == 1:
            d.rectangle([*q(-.12, -.8), *q(.12, .6)], outline=ink, width=lw)
            d.rectangle([*q(-.07, -.3), *q(.07, .6)], fill=(130, 136, 142))
            d.arc([*q(-.5, .3), *q(.5, .85)], 0, 180, fill=ink, width=lw)
        elif i == 2:
            d.polygon([q(0, -.5), q(.45, .4), q(-.45, .4)], outline=ink, width=lw)
            for k, c in enumerate(((190, 50, 40), (214, 160, 50), (60, 130, 80), (50, 90, 170))):
                d.line([q(.2, 0), q(.9, -.1 + .2 * k)], fill=c, width=lw)
            d.line([q(-.9, .3), q(-.2, 0)], fill=ink, width=lw)
        elif i == 3:
            d.ellipse([*q(-.5, -.1), *q(.5, .75)], outline=ink, width=lw)
            d.line([q(-.1, -.1), q(-.1, -.6), q(.5, -.75), q(.8, -.2)], fill=ink, width=lw)
        elif i == 4:
            for k, v in enumerate((.12, .3, .6, .95, .6, .3, .12)):
                d.rectangle([*q(-.75 + .21 * k, .7 - v * 1.2), *q(-.58 + .21 * k, .7)], fill=(150, 96, 48))
        else:
            d.arc([*q(-1.2, .1), *q(1.2, 2.4)], 215, 325, fill=ink, width=lw)
            d.line([q(-.3, .15), q(-.36, -.6)], fill=ink, width=lw * 2)
            d.line([q(.4, .18), q(.5, -.55)], fill=ink, width=lw * 2)
    return oi.shrink(img, w, h)


def tex_round(h, w):
    """A round rug: red, blue-green and cream rings."""
    img = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W = img.size[0]
    for r, c in ((.5, (92, 24, 22)), (.475, (142, 38, 32)), (.40, (206, 176, 128)), (.375, (40, 74, 74)), (.27, (206, 176, 128)), (.245, (142, 38, 32)), (.10, (190, 142, 66)), (.07, (58, 18, 24))):
        d.ellipse([W * (.5 - r), W * (.5 - r), W * (.5 + r), W * (.5 + r)], fill=c + (255,))
    for i in range(24):
        a = 2 * math.pi * i / 24
        x, y = W * (.5 + .325 * math.cos(a)), W * (.5 + .325 * math.sin(a))
        s = W * .016
        d.polygon([(x, y - s), (x + s, y), (x, y + s), (x - s, y)], fill=(206, 176, 128, 255))
    return CI.over(CI.cloth(h, w, (0.50, 0.11, 0.10)), img, .92)


def textures():
    T = CI.textures()
    T.update({"banner": tex_page, "tapestry": tex_studies, "stained": tex_round})
    return T


PAGE, STUDIES, ROUND = "banner", "tapestry", "stained"


# ------------------------------------------------------------------ pieces
def window(B, G, x, y, z, look, w, h, deep=0.42, kind="pointed", bars=3, tile="sw7"):
    """As the castle's, round-headed or pointed, with leading across it."""
    spring = y + h - w * (0.5 if kind == "round" else 0.78)
    with K.placed(B, Q.at(x, 0, z, look)):
        Q.opening(B, w, y, spring, y + h, deep, kind=kind, rim=.14, splay=w * .10, ref=REF)
        B.box("stone", (0, deep - .06, y + h * .49), (.06, .07, h * .96), ref=2)
        for i in range(1, bars + 1):
            B.box("sw1", (0, deep - .05, y + (spring - y) * i / bars), (w * .80, .025, .025))
        B.box("stone", (0, -.04, y - .06), (w + .34, .22, .12), ref=2.0)
    with K.placed(G, Q.at(x, 0, z, look)):
        k = .80
        ps = [(w / 2 * k, y)] + [(a * k, b) for a, b in Q.arch_head(G, "stone", w, spring, kind)] + [(-w / 2 * k, y)]
        G.assign([G.quad([G.bm.verts.new((a, deep, b)) for a, b in ps], (0, -1, 0))], tile)


def dado(B, look, at, a, b, y=0.0, h=1.05, gaps=()):
    """Oak panelling along a wall: `at` is where the wall stands, a to b along it, with `gaps` [(from, to)] left for doors."""
    runs, c = [], a
    for g0, g1 in sorted(gaps):
        runs.append((c, g0))
        c = g1
    runs.append((c, b))
    s = {"n": -1, "s": 1, "e": 1, "w": -1}[look]
    for u0, u1 in runs:
        if u1 - u0 < .08:
            continue
        n = max(1, round((u1 - u0) / .62))
        for t0, t1, y0, y1, tile in ((0, .03, 0, h, "planks"), (0, .065, 0, .14, "beam"), (0, .08, h - .08, h, "beam")):
            lo, hi = sorted((at + s * t0, at + s * t1))
            if look in "ns":
                box(B, tile, u0, u1, y + y0, y + y1, lo, hi, orient="long", ref=1.6)
            else:
                box(B, tile, lo, hi, y + y0, y + y1, u0, u1, orient="long", ref=1.6)
        for i in range(n + 1):
            u = u0 + .04 + (u1 - u0 - .08) * i / n
            lo, hi = sorted((at + s * .02, at + s * .06))
            if look in "ns":
                box(B, "beam", u - .04, u + .04, y + .14, y + h - .08, lo, hi, orient="long_v", ref=1.6)
            else:
                box(B, "beam", lo, hi, y + .14, y + h - .08, u - .04, u + .04, orient="long_v", ref=1.6)


def roof(B, axis, a0, a1, mid, hw, eaves, ridge, trusses=2, rafters=None):
    """An open timber roof: boards on rafters, purlins, tie-beam trusses with a king post."""
    pt = (lambda u, y, v: (u, y, mid + v)) if axis == "x" else (lambda u, y, v: (mid + v, y, u))

    def bar(u0, u1, y0, y1, v0, v1, ref=1.8):
        p, q = pt(u0, y0, v0), pt(u1, y1, v1)
        box(B, "beam", *sorted((p[0], q[0])), y0, y1, *sorted((p[2], q[2])), orient="long", ref=ref)
    n = max(2, round((a1 - a0) / 1.6))
    m = rafters or max(3, round((a1 - a0) / .8))
    H = ridge - eaves
    for s in (-1, 1):
        for i in range(n):
            ua, ub = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            for j in range(2):
                a, b = j / 2, (j + 1) / 2
                quad(B, "planks", [pt(ua, eaves + H * a, s * hw * (1 - a)), pt(ub, eaves + H * a, s * hw * (1 - a)), pt(ub, eaves + H * b, s * hw * (1 - b)), pt(ua, eaves + H * b, s * hw * (1 - b))],
                     (0, -1, -s) if axis == "x" else (-s, -1, 0), ref=1.6)
        for i in range(m + 1):
            u = a0 + .06 + (a1 - a0 - .12) * i / m
            B.beam(P(*pt(u, eaves - .02, s * hw)), P(*pt(u, ridge - .08, 0)), .10, .08, tile="beam", bevel=0)
        bar(a0, a1, eaves + H * .5 - .24, eaves + H * .5 - .07, s * hw * .5 - .08, s * hw * .5 + .08)
        bar(a0, a1, eaves - .14, eaves + .06, *sorted((s * (hw - .02), s * (hw - .20))))
    for u in trusses if isinstance(trusses, (list, tuple)) else [a0 + (a1 - a0) * (i + 1) / (trusses + 1) for i in range(trusses)]:
        bar(u - .11, u + .11, eaves - .30, eaves - .04, -hw, hw, ref=2.0)
        bar(u - .09, u + .09, eaves - .04, ridge - .1, -.09, .09)
        for s in (-1, 1):
            B.beam(P(*pt(u, eaves - .1, s * (hw - .06))), P(*pt(u, ridge - .16, 0)), .20, .16, tile="beam", bevel=0)
            B.beam(P(*pt(u, eaves - .06, s * .12)), P(*pt(u, eaves + H * .46, s * hw * .46)), .12, .12, tile="beam", bevel=0)
            B.beam(P(*pt(u, eaves - .95, s * (hw - .05))), P(*pt(u, eaves - .20, s * (hw - .8))), .14, .13, tile="beam", bevel=0)
            c = pt(u, 0, s * (hw - .1))
            box(B, "stone", c[0] - .13, c[0] + .13, eaves - 1.2, eaves - .92, c[2] - .13, c[2] + .13, ref=2.4)


def gables(B, axis, a0, a1, lo, hi, eaves, ridge, skip=()):
    for a, k in ((a0, 0), (a1, 1)):
        if k in skip:
            continue
        look = (("e", "w") if axis == "x" else ("s", "n"))[k]
        p, q = ((a, lo), (a, hi)) if axis == "x" else ((lo, a), (hi, a))
        wall(B, "stone", p, q, eaves, eaves, look, ref=REF, roof=(eaves, ridge), off=lo)


def lantern(B, marks, room, x, y, z, up):
    """An iron lantern hung on a rod from `up`; its light is a candle's."""
    n = sum(1 for m, _ in marks if m.startswith("candle_" + room))
    oi.rod(B, "sw1", P(x, y + .44, z), P(x, up, z), .012, n=5)
    for q in (-1, 1):
        for r in (-1, 1):
            box(B, "sw1", x + q * .11 - .012, x + q * .11 + .012, y, y + .32, z + r * .11 - .012, z + r * .11 + .012)
    box(B, "sw1", x - .14, x + .14, y - .03, y, z - .14, z + .14)
    C.frustum(B, "sw1", P(x, y + .32, z), P(x, y + .46, z), .19, .03, n=4)
    C.frustum(B, "sw2", P(x, y, z), P(x, y + .12, z), .028, .024, n=6)
    marks.append((f"candle_{room}_{n}", tuple(P(x, y + .165, z))))


def book(B, x, y, z, deg=0.0, s=1.0, page=True, up=.03):
    """A book open on a table, or on a sloping desk's top."""
    with K.placed(B, Matrix.Translation(P(x, y + up, z)) @ Matrix.Rotation(math.radians(deg), 4, "Z") @ Matrix.Scale(s, 4)):
        openbook(B, page)


def openbook(B, page=True):
    for q in (-1, 1):
        B.box("cloth", (q * .17, 0, 0), (.35, .48, .025), rotm=Matrix.Rotation(q * -.10, 3, "Y"), ref=.8)
        lo, hi = (-.33, 0) if q < 0 else (0, .33)
        a, b = (.055, .03) if q < 0 else (.03, .055)
        oi.pic(B, PAGE if page else "book", [(lo, -.22, a), (hi, -.22, b), (hi, .22, b), (lo, .22, a)], (0, 0, 1))


def pile(B, x, y, z, n, a=0.0):
    for i in range(n):
        B.box(("cloth", "wood", "beam", "clay", "straw")[(i * 2 + n) % 5], P(x, y + .028 + .056 * i, z), (.33, .24, .052), rotm=Matrix.Rotation(a + rng.uniform(-.35, .35), 3, "Z"), ref=.8)


def quill(B, x, y, z):
    C.frustum(B, "sw4", P(x, y, z), P(x, y + .07, z), .036, .026, n=8)
    B.beam(P(x, y + .05, z), P(x + .09, y + .30, z - .05), .035, .004, tile="linen", bevel=0)


def rug(B, tile, x, y, z, w, d):
    oi.pic(B, tile, [tuple(P(x - w / 2, y, z + d / 2)), tuple(P(x + w / 2, y, z + d / 2)), tuple(P(x + w / 2, y, z - d / 2)), tuple(P(x - w / 2, y, z - d / 2))], (0, 0, 1))


def round_rug(B, x, y, z, r):
    u0, v0, u1, v1 = bh.tile_uv_rect(ROUND)
    n = 28
    f = quad(B, ROUND, [(x + r * math.cos(2 * math.pi * i / n), y, z + r * math.sin(2 * math.pi * i / n)) for i in range(n)], (0, 1, 0))
    for l in f.loops:
        p = l.vert.co
        l[B.uv].uv = (u0 + (.5 + (p.x - x) / r * .485) * (u1 - u0), v0 + (.5 + (p.y + z) / r * .485) * (v1 - v0))


def flat_page(B, x, y, z, deg=0.0, w=.22, h=.30):
    with K.placed(B, Matrix.Translation(P(x, y, z)) @ Matrix.Rotation(math.radians(deg), 4, "Z")):
        oi.pic(B, PAGE, [(-w / 2, -h / 2, .004), (w / 2, -h / 2, .004), (w / 2, h / 2, .004), (-w / 2, h / 2, .004)], (0, 0, 1))


def way(B, x, z, look, w, h, y=0.0, wide=.24):
    CI.arch(B, x, y, z, look, w, h, wide, rim=.24)


# ------------------------------------------------------------------ the University
AX, AZ, WE, WR = (3.2, 7.3), (-2.4, 6.3), 4.0, 6.6


def court(B, G, marks, parts):
    """What stands in the court, whose walls are the outside model's own: the noon mark with its brass pole, the table with the curved strip, a bench, a bush."""
    n = 40
    y = .085
    u0, v0, u1, v1 = bh.tile_uv_rect("stone")
    for r0, r1, tile in ((0, 1.34, "stone"), (1.34, 1.42, "gold"), (1.42, 1.62, "stone")):
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            ps = [(r1 * math.cos(a), y, .3 + r1 * math.sin(a)), (r1 * math.cos(b), y, .3 + r1 * math.sin(b)), (r0 * math.cos(b), y, .3 + r0 * math.sin(b)), (r0 * math.cos(a), y, .3 + r0 * math.sin(a))]
            f = quad(B, tile, ps if r0 else ps[:3], (0, 1, 0), ref=2.0)
            if tile == "stone":                                              # one paving laid right across the ring, never a fan of slivers
                for l in f.loops:
                    x, z = l.vert.co.x, l.vert.co.y + .3
                    l[B.uv].uv = (u0 + (.5 + x / 3.4) * (u1 - u0), v0 + (.5 + z / 3.4) * (v1 - v0))
    K.round_wall(B, "stone", (0, -.3), [(1.64, 0), (1.62, y)], n=n, smooth=False)
    for i in range(13):                                                      # the hours, on the side away from the noon sun
        a = math.radians(180 + 15 * i)
        d = Vector((math.cos(a), math.sin(a)))
        B.beam(P(d.x * 1.08, y + .004, .3 + d.y * 1.08), P(d.x * (1.30 if i % 3 else 1.33), y + .004, .3 + d.y * (1.30 if i % 3 else 1.33)), .012, .05 if i % 3 else .08, tile="sw0", bevel=0)
    B.beam(P(0, y + .003, .3), P(0, y + .003, -1.02), .010, .035, tile="gold", bevel=0)
    K.round_wall(B, "stone", (0, -.3), [(.20, 0), (.20, .20), (.15, .26), (0, .26)], n=16, smooth=False)
    oi.rod(B, "gold", P(0, .2, .3), P(0, 1.62, .3), .022, n=8)
    oi.ball(B, "gold", P(0, 1.65, .3), .045, seg=10, rings=7)
    # the strip's stone table, under the right wing's window
    box(B, "stone", 2.14, 2.80, 0, .10, 1.25, 2.55, bevel=.02, ref=2.4)
    for z in (1.45, 2.35):
        box(B, "stone", 2.24, 2.70, .10, .82, z - .12, z + .12, bevel=.02, ref=2.4, orient="long_v")
    box(B, "stone", 2.12, 2.82, .82, .94, 1.20, 2.60, bevel=.02, ref=2.4)
    for z in (1.42, 2.38):
        box(B, "wood", 2.38, 2.56, .94, 1.01, z - .05, z + .05, ref=1.2)
    CI.bench(B, -2.80, -2.38, .85, 2.35, h=.45)
    for x in (-2.45, 2.45):
        K.round_wall(B, "clay", (x, 2.1), [(.17, 0), (.25, .34), (.28, .36), (.28, .42), (.23, .42), (.22, .36), (0, .36)], n=14, smooth=False, ref=1.0)
        C.sphere(B, "sw3", P(x, .72, -2.1), (.30, .30, .33), seg=10, rings=7)


def wing_shell(B, s, west, court_win):
    x0, x1 = sorted((s * AX[0], s * AX[1]))
    out, inn = ("e", "w") if s > 0 else ("w", "e")
    shell_holes = {out: west, inn: [(-1.25, 1.1, 0, 2.2)] + court_win, "s": [(s * 5.25, 1.75, 1.45, 3.75)]}
    CI.shell(B, x0, x1, *AZ, 0, WE, shell_holes)
    gables(B, "z", *AZ, x0, x1, WE, WR)
    roof(B, "z", *AZ, s * 5.25, (x1 - x0) / 2, WE, WR, trusses=(-1.7, .72, 3.28, 5.7))
    look = "e" if s < 0 else "w"                                              # the wall to the court is at the room's inner side
    inner = s * AX[0]
    CI.arch(B, inner, 0, -1.25, "w" if s < 0 else "e", 1.1, 2.2, .3)
    CI.leaf(B, inner, 0, -1.25, "w" if s < 0 else "e", 1.1, 2.2, deep=.24)
    dado(B, "w" if s < 0 else "e", inner, *AZ, gaps=[(-1.98, -.52)])
    dado(B, look, s * AX[1], *AZ)
    dado(B, "s", AZ[0], x0, x1)
    dado(B, "n", AZ[1], x0, x1)


def air(B, G, marks, parts):
    wing_shell(B, -1, [(z, 1.05, 1.35, 3.40) for z in (-.55, 2.0, 4.55)], [(1.9, .9, 1.4, 3.3)])
    for z in (-.55, 2.0, 4.55):
        window(B, G, -7.3, 1.35, z, "e", 1.05, 2.05)
    window(B, G, -3.2, 1.4, 1.9, "w", .9, 1.9)
    window(B, G, -5.25, 1.45, 6.3, "n", 1.75, 2.30, kind="round")
    # the mercury table: two dishes, a white board behind them with its marks and the red string at 0.76 m
    CI.table(B, -6.35, -4.35, .35, 1.15, 0, h=.86)
    box(B, "beam", -6.22, -4.48, .86, 2.06, 1.17, 1.21, orient="long", ref=1.6)
    box(B, "linen", -6.14, -4.56, .92, 2.0, 1.150, 1.171, ref=.9)
    for z0, z1, a, b in ((-6.22, -4.48, 2.0, 2.07), (-6.22, -4.48, .86, .92)):
        box(B, "wood", z0, z1, a, b, 1.12, 1.22, orient="long", ref=1.6)
    for x in (-6.18, -4.52):
        box(B, "wood", x - .04, x + .04, .86, 2.07, 1.12, 1.22, orient="long_v", ref=1.6)
    for i in range(11):
        yy = .93 + .1 * i
        w = .13 if i % 5 == 0 else .08
        for x in (-6.12, -4.58 - w):
            box(B, "sw0", x, x + w, yy - .005, yy + .005, 1.144, 1.152)
    for x in (-5.72, -5.02):
        K.round_wall(B, "clay", (x, -.86), [(.085, .86), (.115, .93), (.12, .935), (.105, .93), (.08, .885)], n=16, ref=.8)
        C.frustum(B, "steel", P(x, .90, .86), P(x, .913, .86), .085, .092, n=16, caps=(False, True))
    # the pump: an oak frame, a brass barrel under the plate, the crank's iron wheel beside it
    px, pz = -6.05, 3.5
    for a in (-1, 1):
        for b in (-1, 1):
            box(B, "wood", px + a * .34 - .05, px + a * .34 + .05, 0, 1.0, pz + b * .28 - .05, pz + b * .28 + .05, orient="long_v", ref=1.4)
        box(B, "wood", px + a * .34 - .04, px + a * .34 + .04, .18, .28, pz - .28, pz + .28, orient="long", ref=1.4)
    box(B, "wood", px - .46, px + .46, 1.0, 1.06, pz - .38, pz + .38, orient="long", ref=1.4)
    box(B, "wood", px - .34, px + .34, .18, .28, pz - .05, pz + .05, orient="long", ref=1.4)
    K.round_wall(B, "gold", (px, -pz), [(.10, .34), (.105, .36), (.085, .38), (.085, .90), (.105, .92), (.10, 1.0)], n=18, ref=.8)
    oi.rod(B, "steel", P(px, .10, pz), P(px, .40, pz), .016, n=6)
    K.round_wall(B, "gold", (px, -pz), [(.30, 1.06), (.30, 1.085), (.285, 1.095), (0, 1.095)], n=28, ref=.8)
    oi.rod(B, "gold", P(px + .28, 1.075, pz), P(px + .44, 1.075, pz), .018, n=8)
    oi.rod(B, "sw1", P(px + .38, .72, pz), P(px + .10, .72, pz), .02, n=6)
    WH = C.Builder()
    oi.torus(WH, "sw1", (0, 0, 0), (1, 0, 0), .27, .022, n=24, m=6)
    for i in range(5):
        a = 2 * math.pi * i / 5
        oi.rod(WH, "sw1", (0, 0, 0), (0, .27 * math.cos(a), .27 * math.sin(a)), .012, n=5)
    C.frustum(WH, "sw1", (-.03, 0, 0), (.03, 0, 0), .045, .045, n=10)
    oi.rod(WH, "wood", (.02, .19, .10), (.17, .19, .10), .02, n=7)
    parts["pump-wheel"] = (WH, tuple(P(px + .42, .72, pz)))
    TP = C.Builder()
    oi.rod(TP, "gold", (0, 0, -.02), (0, 0, .06), .014, n=7)
    TP.box("gold", (0, 0, .07), (.10, .018, .022))
    parts["pump-tap"] = (TP, tuple(P(px + .40, 1.09, pz)))
    # charts, a shelf of jars, a barrel, stools, a lantern
    for x, z, deg in ((-3.23, .55, 0), (-3.23, 3.55, 0), (-3.23, 4.4, 0)):
        with K.placed(B, Q.at(x, 1.35, z, "w")):
            B.box("wood", (0, -.012, .42), (.68, .024, .90), ref=1.2)
            oi.pic(B, PAGE if z != 3.55 else STUDIES, [(-.30, -.028, .03), (.30, -.028, .03), (.30, -.028, .81), (-.30, -.028, .81)], (0, -1, 0), box=(0, 0, 1, 1) if z != 3.55 else (0, .5, .36, 1))
    box(B, "wood", -6.7, -5.0, 1.62, 1.66, -2.4, -2.12, orient="long", ref=1.4)
    for x in (-6.5, -5.2):
        box(B, "sw1", x - .015, x + .015, 1.42, 1.62, -2.4, -2.18)
    for i, (r, h, t) in enumerate(((.07, .22, "clay"), (.055, .30, "steel"), (.08, .18, "copper"), (.06, .26, "clay"), (.075, .20, "straw"), (.05, .28, "gold"), (.07, .16, "clay"))):
        K.round_wall(B, t, (-6.55 + .22 * i, 2.25), [(r * .8, 1.66), (r, 1.66 + h * .3), (r, 1.66 + h * .6), (r * .45, 1.66 + h * .82), (r * .5, 1.66 + h)], n=10, ref=.6, dv=1)
    CI.barrel(B, -3.65, 0, 5.75)
    CI.sack(B, -4.25, 0, 5.85)
    CI.stool(B, -4.05, 0, 2.6)
    CI.stool(B, -5.0, 0, 4.7)
    CI.stool(B, -6.7, 0, -.1)
    CI.shelves(B, -7.3, 0, 5.75, "e", .9, h=2.3, rows=6)
    lantern(B, marks, "air", -5.25, 2.65, 1.95, 3.75)
    lantern(B, marks, "air", -5.25, 2.65, 4.1, 3.75)
    CI.candle(B, marks, "air", -4.55, .87, .52, h=.15, dish=True)


def dark(B, G, marks, parts):
    wing_shell(B, 1, [(z, 1.05, 1.45, 3.10) for z in (-.55, 2.0, 4.55)], [])
    for z in (-.55, 2.0, 4.55):                                               # the shutters, closed; the middle one has a brass-rimmed hole
        with K.placed(B, Q.at(7.3, 0, z, "w")):
            B.box("sw0", (0, .10, 2.275), (1.05, .02, 1.65))
            for q in (-1, 1):
                B.box("red", (q * .262, .055, 2.275), (.515, .05, 1.63), orient="long_v", ref=1.4)
                for yy in (1.75, 2.80):
                    B.box("sw1", (q * .262, .024, yy), (.47, .014, .06))
            for q in (-1, 1):
                B.box("stone", (q * .60, -.02, 2.275), (.15, .12, 1.80), ref=2.0, orient="long_v")
            for yy in (1.40, 3.15):
                B.box("stone", (0, -.03, yy), (1.40, .16, .12), ref=2.0)
            if z == 2.0:
                oi.torus(B, "gold", (0, .02, 2.30), (0, 1, 0), .075, .022, n=18, m=6)
                B.box("sw7", (0, .026, 2.30), (.07, .006, .07))
    with K.placed(B, Q.at(5.25, 0, 6.3, "n")):                                # the front window behind its red curtain
        oi.rod(B, "wood", (-1.25, -.16, 3.62), (1.25, -.16, 3.62), .03, n=7)
        n = 22
        for i in range(n):
            a, b = -1.15 + 2.3 * i / n, -1.15 + 2.3 * (i + 1) / n
            d = (.10, .20) if i % 2 else (.20, .10)
            B.assign([B.quad([B.bm.verts.new(p) for p in ((a, -d[0], .25), (b, -d[1], .25), (b, -d[1], 3.60), (a, -d[0], 3.60))], (0, -1, 0))], "cloth", ref=1.2)
    # the white board on the court wall, the prism's table, and the rail with the glass on it
    with K.placed(B, Q.at(3.2, 0, 2.0, "e")):
        B.box("beam", (0, -.05, 1.62), (2.40, .06, 1.62), ref=1.6)
        B.box("linen", (0, -.085, 1.62), (2.24, .02, 1.46), ref=1.2)
    CI.table(B, 5.35, 6.35, 1.35, 2.65, 0, h=.86)
    C.frustum(B, "gold", P(5.75, .86, 2.0), P(5.75, .885, 2.0), .11, .09, n=16, ref=.5)
    oi.rod(B, "gold", P(5.75, .88, 2.0), P(5.75, 1.20, 2.0), .014, n=7)
    for q in (-1, 1):
        box(B, "gold", 5.70, 5.80, 1.19, 1.33, 2.0 + q * .115 - .008, 2.0 + q * .115 + .008)
    box(B, "gold", 5.70, 5.80, 1.18, 1.195, 1.88, 2.12)
    CI.table(B, 4.05, 4.65, 1.45, 3.45, 0, h=.86)
    for q in (-1, 1):
        box(B, "gold", 4.35 + q * .09 - .015, 4.35 + q * .09 + .015, .862, .89, 1.55, 3.35, orient="long")
    LN = C.Builder()                                                          # its foot at the node's own origin, on the rail
    C.frustum(LN, "gold", (0, 0, 0), (0, 0, .04), .11, .09, n=14, ref=.5)
    oi.rod(LN, "gold", (0, 0, .03), (0, 0, .26), .016, n=7)
    oi.torus(LN, "gold", (0, 0, .50), (1, 0, 0), .25, .022, n=30, m=8)
    parts["lens"] = (LN, tuple(P(4.35, .89, 3.05)))
    book(B, 5.95, .865, 1.62, deg=80, s=.8, page=False)
    CI.candle(B, marks, "dark", 4.35, .87, 1.52, h=.12, dish=True)
    CI.candle(B, marks, "dark", 6.2, .87, 2.52, h=.16, dish=True)
    CI.shelves(B, 7.3, 0, -1.7, "w", 1.2, h=2.4, rows=6)
    CI.chest(B, 6.6, 0, 5.5, "n")
    CI.stool(B, 6.7, 0, 3.2)
    CI.stool(B, 5.0, 0, .6)
    with K.placed(B, Q.at(3.2, 1.35, 4.3, "e")):
        B.box("wood", (0, -.05, .42), (.68, .03, .90), ref=1.2)
        oi.pic(B, STUDIES, [(-.30, -.07, .03), (.30, -.07, .03), (.30, -.07, .81), (-.30, -.07, .81)], (0, -1, 0), box=(.64, .5, 1, 1))
    lantern(B, marks, "dark", 5.25, 2.65, 4.6, 3.75)
    lantern(B, marks, "dark", 5.25, 2.65, -.8, 3.75)


def hall(B, G, marks, parts):
    x0, x1, z0, z1, ev, rg = -7.3, 7.3, -8.3, -2.7, 6.1, 9.6
    back = (-6, -3, 0, 3, 6)
    CI.shell(B, x0, x1, z0, z1, 0, ev, {"n": [(x, 1.25, 1.7, 5.3) for x in back], "s": [(0, 1.6, 0, 2.7)] + [(x, .95, 1.9, 4.8) for x in (-1.95, 1.95)],
                                       "w": [(-5.5, 2.1, 1.7, 5.7)], "e": [(-5.5, 2.1, 1.7, 5.7)]})
    gables(B, "x", x0, x1, z0, z1, ev, rg)
    roof(B, "x", x0, x1, -5.5, 2.8, ev, rg, trusses=4)
    for x in back:
        window(B, G, x, 1.7, z0, "s", 1.25, 3.6, bars=4)
    for x in (-1.95, 1.95):
        window(B, G, x, 1.9, z1, "n", .95, 2.9, bars=4)
    window(B, G, x0, 1.7, -5.5, "e", 2.1, 4.0, bars=4)
    window(B, G, x1, 1.7, -5.5, "w", 2.1, 4.0, bars=4)
    CI.arch(B, 0, 0, z1, "n", 1.6, 2.7, .3, rim=.28)
    CI.leaf(B, 0, 0, z1, "n", 1.6, 2.7, deep=.24)
    dado(B, "n", z1, x0, x1, gaps=[(-1.1, 1.1)], h=1.2)
    dado(B, "s", z0, x0, x1, h=1.2)
    dado(B, "e", x0, z0, z1, h=1.2)
    dado(B, "w", x1, z0, z1, h=1.2)
    # the demonstration table (the game sets the two flasks on it), an iron tripod and a lamp
    CI.table(B, -.35, 1.75, -5.65, -4.85, 0, h=.88)
    for x in (.15, 1.2):
        oi.torus(B, "sw1", P(x, .935, -5.25), (0, 0, 1), .10, .010, n=16, m=5)
        for i in range(3):
            a = 2 * math.pi * i / 3 + .5
            B.beam(P(x + .10 * math.cos(a), .935, -5.25 + .10 * math.sin(a)), P(x + .13 * math.cos(a), .88, -5.25 + .13 * math.sin(a)), .012, .012, tile="sw1", bevel=0)
    book(B, .68, .885, -5.02, deg=0, s=.62)
    CI.candle(B, marks, "hall", 1.62, .885, -5.5, h=.2, dish=True)
    # the bean machine: a tall shallow case; pins, bins and beans are the game's own
    cx, cz = -4.5, -7.75
    for x in (cx - .74, cx + .74):
        box(B, "wood", x - .05, x + .05, 0, 2.55, cz - .12, cz + .12, orient="long_v", ref=1.6)
        box(B, "wood", x - .06, x + .06, 0, .12, cz - .34, cz + .34, orient="long", ref=1.6)
    box(B, "wood", cx - .84, cx + .84, 2.50, 2.60, cz - .16, cz + .16, orient="long", ref=1.6)
    box(B, "wood", cx - .74, cx + .74, .32, .40, cz - .12, cz + .12, orient="long", ref=1.6)
    box(B, "linen", cx - .70, cx + .70, .40, 2.50, cz - .10, cz - .06, ref=1.2)
    for s in (-1, 1):
        B.beam(P(cx + s * .68, 2.40, cz), P(cx + s * .07, 2.13, cz), .035, .14, tile="wood", bevel=0)
    # the board of six studies, benches, and the scholar's end: books, a rug, a desk with a globe
    with K.placed(B, Q.at(4.6, 1.75, z1, "n")):
        B.box("beam", (0, -.03, .85), (2.50, .06, 1.80), ref=1.6)
        oi.pic(B, STUDIES, [(-1.18, -.065, .02), (1.18, -.065, .02), (1.18, -.065, 1.68), (-1.18, -.065, 1.68)], (0, -1, 0))
    CI.bench(B, -2.6, -2.2, -6.3, -4.3)
    CI.bench(B, 2.5, 2.9, -6.3, -4.3)
    CI.bench(B, -6.9, -6.5, -6.6, -4.3)
    rug(B, "rug", 5.2, .012, -5.5, 2.9, 2.7)
    CI.table(B, 5.0, 5.8, -6.4, -4.8, 0, h=.80)
    CI.chair(B, 6.25, 0, -5.6, "w")
    book(B, 5.42, .805, -5.6, deg=90, s=.8)
    CI.candle(B, marks, "hall", 5.55, .81, -4.98, h=.18, dish=True)
    quill(B, 5.6, .80, -5.15)
    pile(B, 5.3, .80, -6.2, 4)
    C.frustum(B, "gold", P(5.3, .80, -5.02), P(5.3, .83, -5.02), .10, .085, n=10, ref=.5)
    oi.rod(B, "gold", P(5.3, .82, -5.02), P(5.3, .95, -5.02), .016, n=6)
    CI.globe(B, P(5.3, 1.12, -5.02), .165)
    oi.torus(B, "gold", P(5.3, 1.12, -5.02), P(1, .4, 0), .195, .011, n=20, m=5)
    for z in (-7.55, -3.45):
        CI.shelves(B, x1, 0, z, "w", 1.35, h=2.7, rows=7)
        CI.shelves(B, x0, 0, z, "e", 1.35, h=2.7, rows=7)
    for x in (-3.65, 3.65):
        lantern(B, marks, "hall", x, 3.7, -5.5, 5.85)
    CI.torch(B, marks, "hall", -4.5, 2.4, z1, "n")
    CI.stick(B, marks, "hall", 6.7, 0, -4.2)


# ------------------------------------------------------------------ the Library
RA, RH, GY = 4.75, 7.6, 4.3                                                    # the reading room: apothem, wall height, gallery floor
HALF = RA * math.tan(math.pi / 8)


def face(k, y=0.0, ap=RA):
    """The k-th wall of the eight (0 looks east, going round by the north), as a frame looking into the room."""
    a = math.radians(45 * k)
    return K.facing((math.cos(a) * ap, math.sin(a) * ap, y), 45 * k + 180)


def ring8(B, tile, ap0, ap1, y, up, ref=1.6):
    """A flat eight-sided ring."""
    for k in range(8):
        a, b = math.radians(45 * k - 22.5), math.radians(45 * k + 22.5)
        r0, r1 = ap0 / math.cos(math.pi / 8), ap1 / math.cos(math.pi / 8)
        quad(B, tile, [(r0 * math.cos(a), y, -r0 * math.sin(a)), (r1 * math.cos(a), y, -r1 * math.sin(a)), (r1 * math.cos(b), y, -r1 * math.sin(b)), (r0 * math.cos(b), y, -r0 * math.sin(b))], (0, 1 if up else -1, 0), ref=ref)


def read(B, G, marks, parts):
    CI.slab(B, "planks", -4.75, 4.75, -4.75, 4.75, 0)
    ways = {0: (1.7, 2.6), 2: (1.7, 2.6), 4: (1.7, 2.6), 6: (1.7, 2.75)}
    for k in range(8):
        up = (0, 1.5, 5.05, 7.15)
        holes = [(HALF - up[1] / 2, HALF + up[1] / 2, up[2], up[3])]
        if k in ways:
            w, h = ways[k]
            holes.append((HALF - w / 2, HALF + w / 2, 0, h))
        else:
            holes.append((HALF - .6, HALF + .6, 1.35, 3.45))
        M = face(k)
        with K.placed(B, M), K.placed(G, M):
            wall(B, "stone", (-HALF, 0), (HALF, 0), 0, RH, "s", ref=REF, holes=holes, off=0)
            window(B, G, 0, up[2], 0, "s", up[1], up[3] - up[2], kind="round")
            if k in ways:
                CI.arch(B, 0, 0, 0, "s", *ways[k], .26, rim=.24)
                for q in (-1, 1):                                              # books either side of a way through
                    CI.shelves(B, q * 1.50, 0, 0, "s", .82, h=3.1, d=.30, rows=8)
            else:
                window(B, G, 0, 1.35, 0, "s", 1.2, 2.1, kind="round")
                for q in (-1, 1):
                    CI.shelves(B, q * 1.27, 0, 0, "s", 1.22, h=3.7, d=.34, rows=9)
                CI.shelves(B, 0, 0, 0, "s", 1.30, h=1.10, d=.34, rows=3)
            for q in (-1, 1):                                                  # the gallery's own
                CI.shelves(B, q * 1.36, GY, 0, "s", 1.05, h=2.7, d=.30, rows=7)
    # the gallery: boards, a moulded edge, posts, a rail
    ring8(B, "planks", 3.72, RA, GY, True)
    ring8(B, "planks", 3.72, RA, GY - .16, False)
    for k in range(8):
        L = 2 * 3.72 * math.tan(math.pi / 8)
        with K.placed(B, face(k, ap=3.72)):
            B.box("beam", (0, .04, GY - .13), (L + .06, .14, .30), orient="long", ref=1.8)
            gap = k == 1                                                       # where the ladder comes up
            for a, b in (((-L / 2, -.42), (.42, L / 2)) if gap else ((-L / 2, L / 2),)):
                B.box("wood", ((a + b) / 2, .05, GY + .98), (b - a, .10, .06), orient="long", ref=1.6)
                B.box("wood", ((a + b) / 2, .05, GY + .10), (b - a, .06, .05), orient="long", ref=1.6)
                n = max(2, round((b - a) / .26))
                for i in range(n):
                    B.box("wood", (a + (b - a) * (i + .5) / n, .05, GY + .54), (.035, .035, .84), orient="long_v", ref=1.2)
            if gap:
                for q in (-1, 1):
                    B.box("wood", (q * .42, .05, GY + .52), (.08, .08, 1.04), orient="long_v", ref=1.2)
            for q in (-1, 1):
                B.beam((q * .55, .98, GY - .75), (q * .55, .30, GY - .16), .12, .10, tile="beam", bevel=0)
        a = math.radians(45 * k + 22.5)
        r = 3.80 / math.cos(math.pi / 8)
        x, z = r * math.cos(a), -r * math.sin(a)
        box(B, "stone", x - .16, x + .16, 0, .18, z - .16, z + .16, bevel=.02, ref=2.4)
        with K.placed(B, Matrix.Translation(P(x, .18, z))):
            K.round_wall(B, "beam", (0, 0), [(.115, 0), (.115, .10), (.085, .16), (.095, 1.6), (.075, 3.5), (.11, 3.58), (.13, GY - .46)], n=10, ref=1.2, dv=1.4)
        box(B, "wood", x - .06, x + .06, GY, GY + 1.10, z - .06, z + .06, orient="long_v", ref=1.2)
        oi.ball(B, "wood", P(x, GY + 1.17, z), .08, seg=8, rings=6)
    # the dome: oak boards between ribs, up to a round light
    prof = [((RA * math.cos(t)) if t < 1.33 else 1.12, RH + 3.7 * math.sin(t)) for t in (math.radians(76.3 * i / 7) for i in range(8))]
    for k in range(8):
        a, b = math.radians(45 * k - 22.5), math.radians(45 * k + 22.5)
        f = 1 / math.cos(math.pi / 8)
        for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
            quad(B, "planks", [(r0 * f * math.cos(a), y0, -r0 * f * math.sin(a)), (r0 * f * math.cos(b), y0, -r0 * f * math.sin(b)), (r1 * f * math.cos(b), y1, -r1 * f * math.sin(b)), (r1 * f * math.cos(a), y1, -r1 * f * math.sin(a))],
                 (-math.cos((a + b) / 2), -.6, math.sin((a + b) / 2)), ref=1.6, orient="long")
            for j, wd in ((0, .20), (.5, .09)):
                p = [Vector((r * f * math.cos(a), r * f * math.sin(a), y)).lerp(Vector((r * f * math.cos(b), r * f * math.sin(b), y)), j) for r, y in ((r0, y0), (r1, y1))]
                B.beam(p[0], p[1], wd, wd, tile="beam", bevel=0)
        with K.placed(B, face(k)):
            B.box("stone", (0, -.06, RH - .02), (2 * HALF, .22, .26), ref=2.4)
    r1, y1 = prof[-1]
    for k in range(8):
        a, b = math.radians(45 * k - 22.5), math.radians(45 * k + 22.5)
        f = 1 / math.cos(math.pi / 8)
        quad(G, "sw7", [(r1 * f * math.cos(a), y1, -r1 * f * math.sin(a)), (r1 * f * math.cos(b), y1, -r1 * f * math.sin(b)), (r1 * f * math.cos(b), y1 + 1.4, -r1 * f * math.sin(b)), (r1 * f * math.cos(a), y1 + 1.4, -r1 * f * math.sin(a))],
             (-math.cos((a + b) / 2), 0, math.sin((a + b) / 2)))
        c = Vector((r1 * f * math.cos(a), r1 * f * math.sin(a), y1))
        B.beam(c, c + Vector((0, 0, 1.4)), .14, .14, tile="beam", bevel=0)
    quad(B, "planks", [(1.3 * math.cos(math.pi / 4 * i + .39), y1 + 1.4, 1.3 * math.sin(math.pi / 4 * i + .39)) for i in range(8)], (0, -1, 0), ref=1.6)
    # the round table, its globe, chairs, books, the rug, and the crown of candles over it
    round_rug(B, 0, .012, 0, 2.35)
    K.round_wall(B, "wood", (0, 0), [(1.05, .74), (1.07, .765), (1.05, .80), (0, .80)], n=32, ref=1.6, smooth=False)
    K.round_wall(B, "wood", (0, 0), [(.62, 0), (.62, .07), (.20, .12), (.13, .30), (.18, .50), (.13, .62), (.40, .74)], n=16, ref=1.2, dv=1)
    C.frustum(B, "gold", P(0, .80, 0), P(0, .84, 0), .17, .14, n=16, ref=.5)
    oi.rod(B, "gold", P(0, .83, 0), P(0, 1.02, 0), .024, n=8)
    CI.globe(B, P(0, 1.30, 0), .27, n=22, m=13)
    oi.torus(B, "gold", P(0, 1.30, 0), P(1, .4, 0), .315, .016, n=30, m=6)
    for i, (deg, pg) in enumerate(((30, True), (150, False), (265, True))):
        a = math.radians(deg)
        book(B, .74 * math.cos(a), .805, -.74 * math.sin(a), deg=deg + 90, s=.62, page=pg)
    pile(B, .72, .80, .42, 3)
    CI.candle(B, marks, "read", -.35, .81, .62, h=.17, dish=True)
    for x, z, look in ((0, 1.45, "n"), (0, -1.45, "s"), (1.45, 0, "w"), (-1.45, 0, "e")):
        CI.chair(B, x, 0, z, look)
    oi.torus(B, "gold", P(0, 5.55, 0), (0, 0, 1), 1.05, .035, n=36, m=7)
    for i in range(8):
        a = 2 * math.pi * i / 8
        x, z = 1.05 * math.cos(a), 1.05 * math.sin(a)
        C.frustum(B, "gold", P(x, 5.57, z), P(x, 5.62, z), .04, .06, n=8, ref=.5)
        CI.candle(B, marks, "read", x, 5.62, z, h=.15)
        if i % 2 == 0:
            oi.rod(B, "sw1", P(x, 5.56, z), P(0, 7.4, 0), .010, n=5)
    oi.rod(B, "sw1", P(0, 7.35, 0), P(0, y1 + 1.4, 0), .014, n=5)
    # the ladder to the gallery
    d = Vector((math.cos(math.pi / 4), math.sin(math.pi / 4)))
    n_ = Vector((-d.y, d.x))
    lo, hi = d * 2.72, d * 3.62
    for q in (-1, 1):
        B.beam((lo.x + n_.x * .24 * q, lo.y + n_.y * .24 * q, 0), (hi.x + n_.x * .24 * q, hi.y + n_.y * .24 * q, GY + .75), .09, .05, tile="wood", bevel=0)
    for i in range(14):
        t = (i + 1) * .3 / (GY + .75)
        c = lo.lerp(hi, t)
        B.beam((c.x - n_.x * .24, c.y - n_.y * .24, (i + 1) * .3), (c.x + n_.x * .24, c.y + n_.y * .24, (i + 1) * .3), .05, .035, tile="wood", bevel=0)


def small(B, axis, x0, x1, z0, z1, holes, ev=3.0, rg=4.45, skip=(), floor="planks", trusses=2):
    CI.shell(B, x0, x1, z0, z1, 0, ev, holes, floor=floor)
    mid, hw = ((z0 + z1) / 2, (z1 - z0) / 2) if axis == "x" else ((x0 + x1) / 2, (x1 - x0) / 2)
    a0, a1 = (x0, x1) if axis == "x" else (z0, z1)
    gables(B, axis, a0, a1, mid - hw, mid + hw, ev, rg)
    roof(B, axis, a0, a1, mid, hw, ev, rg, trusses=trusses)


def desk(B, x, z, look):
    """A copyist's sloping desk: a page, a line of ink, a quill in the horn."""
    with K.placed(B, Q.at(x, 0, z, look)):
        for q in (-1, 1):
            for r in (-1, 1):
                B.box("wood", (q * .36, r * .22, .43 + .06 * r), (.06, .06, .86 + .12 * r), orient="long_v", ref=1.2)
            B.box("wood", (q * .36, 0, .22), (.045, .42, .06), orient="long", ref=1.2)
        R = Matrix.Rotation(math.radians(17), 3, "X")
        B.box("wood", (0, 0, .97), (.92, .62, .035), rotm=R, orient="long", ref=1.4)
        B.box("wood", (0, -.30, .905), (.92, .025, .05), rotm=R, orient="long", ref=1.4)
        with K.placed(B, Matrix.Translation((-.02, -.01, .99)) @ R.to_4x4()):
            openbook(B)
        C.frustum(B, "sw4", (.39, .21, 1.05), (.39, .21, 1.13), .034, .025, n=8)
        B.beam((.39, .21, 1.10), (.45, .15, 1.36), .035, .004, tile="linen", bevel=0)


def copy(B, G, marks, parts):
    x0, x1, z0, z1 = -9.2, -4.95, -2.42, 2.42
    wins = [(-6.45, .95, 1.05, 2.70), (-8.25, .95, 1.05, 2.70)]
    small(B, "x", x0, x1, z0, z1, {"n": wins, "s": wins, "w": [(0, 1.6, 1.05, 2.85)], "e": [(0, 1.7, 0, 2.6)]}, trusses=(-7.35, -5.45))
    for x, *_ in wins:
        window(B, G, x, 1.05, z0, "s", .95, 1.65, kind="round")
        window(B, G, x, 1.05, z1, "n", .95, 1.65, kind="round")
    window(B, G, x0, 1.05, 0, "e", 1.6, 1.80, kind="round")
    CI.arch(B, x1, 0, 0, "w", 1.7, 2.6, .02, rim=.24)
    desk(B, -8.45, 1.55, "s")
    desk(B, -8.45, -1.35, "s")
    desk(B, -6.55, -1.55, "s")
    for x, z in ((-8.45, 2.12), (-8.45, -.75), (-6.55, -.95)):
        CI.stool(B, x, 0, z)
    # the visitor's table: the big first letter is the game's own page, laid on it
    CI.table(B, -7.1, -5.6, .95, 1.75, 0, h=.80)
    for i in range(6):
        flat_page(B, -6.85, .803 + .006 * i, 1.42, deg=(i * 7) % 11 - 5, w=.24, h=.32)
    quill(B, -5.78, .80, 1.12)
    CI.candle(B, marks, "copy", -6.9, .81, 1.10, h=.17, dish=True)
    # finished pages hung to dry
    oi.rod(B, "beam", P(-9.1, 2.42, .95), P(-5.05, 2.42, .95), .008, n=4)
    for i in range(6):
        x = -8.75 + .52 * i
        with K.placed(B, Q.at(x, 2.05, .95, "s")):
            for q, w in ((-1, (0, -1, 0)), (1, (0, 1, 0))):
                oi.pic(B, PAGE, [(-.13 * -q, q * .003, 0), (.13 * -q, q * .003, 0), (.13 * -q, q * .003, .34), (-.13 * -q, q * .003, .34)], w)
            for s in (-1, 1):
                B.box("wood", (s * .08, 0, .36), (.018, .03, .07), ref=1.0)
    for z in (-1.72, 1.72):
        CI.shelves(B, x1, 0, z, "w", 1.2, h=2.5, rows=7)
    CI.shelves(B, -7.35, 0, z0, "s", .75, h=2.5, rows=7)
    CI.shelves(B, -7.35, 0, z1, "n", .75, h=2.5, rows=7)
    pile(B, -5.35, 0, -.98, 5)
    lantern(B, marks, "copy", -7.1, 2.05, 0, 2.75)


def scroll(B, x, y, z, look, r=.045, L=.34, tile="linen"):
    with K.placed(B, Q.at(x, y, z, look)):
        C.frustum(B, tile, (0, .30, 0), (0, .30 - L, 0), r, r, n=8, ref=.6, smooth=True)
        oi.rod(B, "wood", (0, .32, 0), (0, .30 - L - .04, 0), .012, n=5)


def maps(B, G, marks, parts):
    x0, x1, z0, z1 = 4.95, 9.2, -2.42, 2.42
    wins = [(6.45, .95, 1.05, 2.70), (8.25, .95, 1.05, 2.70)]
    small(B, "x", x0, x1, z0, z1, {"s": wins, "w": [(0, 1.7, 0, 2.6)]}, trusses=(7.35, 5.45))
    for x, *_ in wins:
        window(B, G, x, 1.05, z1, "n", .95, 1.65, kind="round")
    CI.arch(B, x0, 0, 0, "e", 1.7, 2.6, .02, rim=.24)
    # the great map's frame on the end wall; the map in it is the town's own, drawn by the game
    with K.placed(B, Q.at(x1, 0, 0, "w")):
        B.box("beam", (0, -.03, 1.92), (3.24, .06, 2.04), ref=1.6)
        B.box("linen", (0, -.062, 1.92), (3.06, .01, 1.86), ref=1.2)
        for yy in (.95, 2.89):
            B.box("wood", (0, -.06, yy), (3.30, .12, .09), orient="long", ref=1.6)
        for q in (-1, 1):
            B.box("wood", (q * 1.60, -.06, 1.92), (.09, .12, 1.9), orient="long_v", ref=1.6)
    # pigeonholes of scrolls along the back wall
    with K.placed(B, Q.at(7.1, 0, z0, "s")):
        w, h, d, n, m = 3.6, 2.6, .42, 9, 6
        B.box("beam", (0, -.01, h / 2), (w, .02, h), ref=1.6)
        for i in range(n + 1):
            B.box("beam", (-w / 2 + w * i / n, -d / 2, h / 2), (.035, d, h), orient="long_v", ref=1.6)
        for j in range(m + 1):
            B.box("beam", (0, -d / 2 - (.02 if j in (0, m) else 0), h * j / m + .02), (w + .04, d + (.04 if j in (0, m) else 0), .04), orient="long", ref=1.6)
        for i in range(n):
            for j in range(m):
                k = (i * 5 + j * 3 + i * j) % 4
                for q in range(k):
                    x = -w / 2 + w * (i + .5) / n + (-.10, .02, -.04)[q]
                    z = h * j / m + (.09, .09, .165)[q]
                    C.frustum(B, "linen", (x, -.05, z), (x, -.40 - .03 * ((i + q) % 3), z), .043, .043, n=7, ref=.6, smooth=True)
                    C.frustum(B, "wood", (x, -.40, z), (x, -.47 - .03 * ((i + q) % 3), z), .014, .018, n=5, ref=.6)
    # the map chest: ten shallow drawers, a chart and dividers on it
    X0, X1, Z0, Z1 = 6.55, 8.05, -.35, .55
    box(B, "beam", X0, X1, 0, .08, Z0, Z1, ref=1.6)
    box(B, "wood", X0 + .03, X1 - .03, .08, .84, Z0 + .03, Z1 - .03, ref=1.6, orient="long")
    box(B, "wood", X0 - .04, X1 + .04, .84, .89, Z0 - .04, Z1 + .04, ref=1.6, orient="long", bevel=.01)
    for i in range(2):
        for j in range(5):
            a, b = X0 + .07 + i * .70, X0 + .73 + i * .70
            y = .12 + .145 * j
            for z, q in ((Z1 - .03, 1), (Z0 + .03, -1)):
                box(B, "wood", a, b, y, y + .125, *sorted((z, z + q * .015)), orient="long", ref=1.3)
                box(B, "gold", (a + b) / 2 - .06, (a + b) / 2 + .06, y + .05, y + .07, *sorted((z + q * .015, z + q * .035)))
    with K.placed(B, Matrix.Translation(P(7.2, .892, .1)) @ Matrix.Rotation(math.radians(-90), 4, "Z")):
        oi.pic(B, "map", [(-.30, -.42, .003), (.30, -.42, .003), (.30, .42, .003), (-.30, .42, .003)], (0, 0, 1))
    B.beam(P(7.30, .90, .22), P(7.36, 1.02, .18), .012, .012, tile="gold", bevel=0)
    B.beam(P(7.42, .90, .16), P(7.36, 1.02, .18), .012, .012, tile="gold", bevel=0)
    CI.candle(B, marks, "maps", 7.88, .89, -.2, h=.16, dish=True)
    scroll(B, 6.75, .935, .1, "s", L=.5)
    # a globe on a stand, a model of the Pharos of Alexandria, stools
    for i in range(3):
        a = 2 * math.pi * i / 3 + .4
        B.beam(P(8.65, .5, 1.75), P(8.65 + .28 * math.cos(a), 0, 1.75 + .28 * math.sin(a)), .05, .05, bevel=0)
    CI.globe(B, P(8.65, .92, 1.75), .34, n=22, m=13)
    oi.torus(B, "wood", P(8.65, .92, 1.75), (0, 0, 1), .41, .032, n=26, m=6)
    px, pz = 5.45, 1.95
    box(B, "wood", px - .28, px + .28, 0, .80, pz - .28, pz + .28, ref=1.4, orient="long_v")
    box(B, "wood", px - .33, px + .33, .80, .85, pz - .33, pz + .33, ref=1.4)
    box(B, "stone", px - .20, px + .20, .85, .93, pz - .20, pz + .20, ref=1.6)
    C.frustum(B, "stone", P(px, .93, pz), P(px, 1.30, pz), .20, .165, n=4, ref=1.6)
    C.frustum(B, "stone", P(px, 1.30, pz), P(px, 1.52, pz), .10, .09, n=8, ref=1.6)
    C.frustum(B, "stone", P(px, 1.52, pz), P(px, 1.64, pz), .06, .055, n=12, ref=1.6)
    C.frustum(B, "gold", P(px, 1.64, pz), P(px, 1.72, pz), .05, .01, n=8, ref=.5)
    CI.stool(B, 6.15, 0, .9)
    CI.stool(B, 8.45, 0, -.6)
    CI.shelves(B, x0, 0, -1.7, "e", 1.1, h=2.5, rows=7)
    CI.torch(B, marks, "maps", 7.35, 1.75, z1, "n")


def story(B, G, marks, parts):
    x0, x1, z0, z1 = -2.32, 2.32, -8.4, -4.95
    small(B, "z", x0, x1, z0, z1, {"w": [(-6.85, 1.3, 1.05, 2.80)], "e": [(-6.85, 1.3, 1.05, 2.80)], "s": [(0, 1.7, 0, 2.6)]}, trusses=(-5.6, -7.72))
    window(B, G, x0, 1.05, -6.85, "e", 1.3, 1.75, kind="round")
    window(B, G, x1, 1.05, -6.85, "w", 1.3, 1.75, kind="round")
    CI.arch(B, 0, 0, z1, "n", 1.7, 2.6, .02, rim=.24)
    CI.fireplace(B, marks, "story", 0, 0, z0, "s", w=1.15, h=.95, top=4.3, foot=.60)
    round_rug(B, 0, .012, -6.35, 1.35)
    # the reading stand, its picture book open on it (the book opens as a page of its own)
    sx, sz = -1.05, -6.25
    K.round_wall(B, "wood", (sx, -sz), [(.24, 0), (.24, .05), (.07, .10), (.045, .30), (.065, .55), (.045, .80), (.07, 1.0)], n=12, ref=1.0, dv=1)
    with K.placed(B, Q.at(sx, 1.05, sz, "e")):
        R = Matrix.Rotation(math.radians(30), 3, "X")
        B.box("wood", (0, 0, 0), (.76, .52, .035), rotm=R, ref=1.2)
        with K.placed(B, Matrix.Translation((0, -.005, .035)) @ R.to_4x4()):
            openbook(B, False)
        B.box("wood", (0, -.25, -.10), (.76, .03, .06), rotm=R, orient="long", ref=1.2)
    marks.append(("spot_cyclops", tuple(P(sx, 1.15, sz))))
    # an armchair in red cloth, cushions, a low shelf with places still waiting, a basket of logs
    ax, az = 1.35, -6.75
    with K.placed(B, Q.at(ax, 0, az, "w")):
        B.box("cloth", (0, 0, .30), (.74, .70, .22), bevel=.04, ref=.9)
        B.box("cloth", (0, -.03, .45), (.56, .60, .12), bevel=.05, ref=.9)
        B.box("cloth", (0, .30, .72), (.74, .16, .74), rotm=Matrix.Rotation(-.12, 3, "X"), bevel=.05, ref=.9)
        for q in (-1, 1):
            B.box("cloth", (q * .35, -.02, .50), (.14, .68, .36), bevel=.05, ref=.9)
            for r in (-1, 1):
                B.box("wood", (q * .30, r * .27, .10), (.06, .06, .20), ref=1.0)
    for x, z, t in ((.62, -5.55, "cloth"), (-.35, -5.45, "linen"), (1.15, -5.75, "straw")):
        C.sphere(B, t, P(x, .10, z), (.25, .25, .10), seg=12, rings=6, ref=.8)
    for x, look in ((-1.62, "n"), (1.62, "n")):
        with K.placed(B, Q.at(x, 0, z1, look)):
            w, h = 1.1, .78
            for yy in (.06, .40, h):
                B.box("wood", (0, -.16, yy), (w, .32, .035), orient="long", ref=1.4)
            for q in (-1, 0, 1):
                B.box("wood", (q * (w / 2 - .02), -.16, h / 2), (.035, .32, h), orient="long_v", ref=1.4)
            if x < 0:
                B.box("cloth", (-.42, -.17, .565), (.045, .22, .28), ref=.6)      # one book has come home; the other places wait
    K.round_wall(B, "wood", (-1.25, 7.95), [(.17, 0), (.21, .28), (.18, .28), (.15, .05)], n=12, ref=.8, smooth=False)
    for i in range(4):
        C.frustum(B, "beam", P(-1.33 + .055 * i, .06, -7.98 + .04 * (i % 2)), P(-1.36 + .07 * i, .46, -7.93), .036, .036, n=6, ref=.8)
    CI.cat(B, .45, .02, -7.05, a=.6)
    for x in (-.82, .82):
        CI.candle(B, marks, "story", x, 1.46, -8.05, h=.18, dish=True)


def porch(B, G, marks, parts):
    x0, x1, z0, z1 = -1.72, 1.72, 4.95, 6.82
    CI.shell(B, x0, x1, z0, z1, 0, 3.35, {"n": [(0, 1.7, 0, 2.75)], "s": [(0, 1.8, 0, 2.65)]}, floor="paving")
    gables(B, "z", z0, z1, x0, x1, 3.35, 4.65)
    roof(B, "z", z0, z1, 0, 1.72, 3.35, 4.65, trusses=1)
    CI.arch(B, 0, 0, z0, "s", 1.7, 2.75, .02, rim=.24)
    CI.arch(B, 0, 0, z1, "n", 1.8, 2.65, .3, rim=.24)
    CI.leaf(B, 0, 0, z1, "n", 1.8, 2.65, deep=.22)
    for s in (-1, 1):
        CI.bench(B, *sorted((s * 1.68, s * 1.32)), 5.15, 6.5)
    lantern(B, marks, "porch", 0, 2.35, 5.9, 3.1)


BOTH = {"university": ({"court": court, "air": air, "dark": dark, "hall": hall}, {"dark": (.92, .95, 1.02)}, "university-rooms.glb"),
        "library": ({"read": read, "copy": copy, "maps": maps, "story": story, "porch": porch}, {}, "library-rooms.glb")}


def main():
    argv = C.argv()
    which = argv[argv.index("--which") + 1]
    fns, tint, name = BOTH[which]
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.join(DOCS, name)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(CI.TILES, CI.SWATCHES)
    arr = C.atlas(textures())
    CI.TINT = tint
    marks, parts, rooms, glass = [], {}, {}, {}
    for n, fn in fns.items():
        B, G = C.Builder(), C.Builder()
        fn(B, G, marks, parts)
        rooms[n] = B
        if len(G.bm.faces):
            glass[n] = G
    for b, pivot in parts.values():                                          # a part is modelled about its own origin; export wants it where it stands
        bmesh.ops.translate(b.bm, verts=b.bm.verts[:], vec=Vector(pivot))
    CI.shade(rooms, parts)
    tris = CI.export(rooms, glass, parts, marks, out, arr)
    print("ROOMS_TRIANGLES", tris, "BYTES", os.path.getsize(out), "OUT", out)


if __name__ == "__main__":
    main()
