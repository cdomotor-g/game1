"""The Labyrinth's gate (docs/art/sheets/labyrinth-gate.md): a low square block of pale stone let into a grassy hill, bulls' horns of cream stone along its
roof, two red columns wider at the top than at the foot, bronze doors standing open on the dark. The rooms behind it are build_labyrinth.py's.

    blender --background --python tools/blender/build_labyrinth_gate.py -- [--out PATH]

The threshold is the origin, z out of the gate, the ground 0.7 m below it. Markers torch_0 and torch_1 for the game's flames.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C          # noqa: E402
import build_house as bh    # noqa: E402
import round_kit as K       # noqa: E402
import castle_kit as Q      # noqa: E402
import build_observatory_interior as oi  # noqa: E402
import labyrinth_kit as L   # noqa: E402

bh.rng.seed(1709)
rng = bh.rng
P, box, quad, wall, flat = Q.P, Q.box, Q.quad, L.wall, L.flat
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "world", "models", "labyrinth", "gate.glb"))
GY = -0.7                                # the ground
HW, F, BK = 5.2, 1.7, -6.4               # half its width, its front and its back
PW, PH = 2.45, 3.95                      # half the porch, its ceiling
DW, DH = 1.25, 2.75                      # half the doorway, its height
TOP = 4.25                               # where the cornice starts
SHAFT = (-.75, .60, 1.75, 1.45)          # the air shaft on its right side: z of its middle, width, sill, height


def body(B):
    wall(B, rng, (-HW, BK), (HW, BK), GY - .5, TOP + .6, "n")
    for s in (-1, 1):
        wall(B, rng, (s * PW, F), (s * HW, F), GY - .5, TOP, "s")
        wall(B, rng, (s * PW, 0), (s * PW, F), 0, TOP, "w" if s > 0 else "e")
        z, w, y, h = SHAFT
        wall(B, rng, (s * HW, BK), (s * HW, F), GY - .5, TOP, "e" if s > 0 else "w", holes=[(z - w / 2 - BK, z + w / 2 - BK, y, y + h)] if s > 0 else ())
    # great squared corner stones, a little proud
    for s in (-1, 1):
        for x in (s * (HW - .32), s * (PW + .30)):
            y, i = GY - .3, 0
            while y < TOP - .05:
                h = min(.50 + .12 * rng.random(), TOP - y)
                w = .74 if i % 2 else .56
                cx = s * (HW + .035 - w / 2) if abs(x) > 4 else s * (PW - .025 + w / 2)
                box(B, "dress", cx - w / 2, cx + w / 2, y, y + h - .012, F - .30, F + .04 + .015 * rng.random(), bevel=.022, edges="all", ref=2.4)
                y, i = y + h, i + 1
    # the barred air shaft
    z, w, y, h = SHAFT
    x = HW
    for a, b, c, d in ((y - .16, y, z - w / 2 - .16, z + w / 2 + .16), (y + h, y + h + .20, z - w / 2 - .16, z + w / 2 + .16)):
        box(B, "dress", x - .3, x + .06, a, b, c, d, bevel=.02, ref=2.4)
    for q, c in ((z - w / 2, -1), (z + w / 2, 1)):
        quad(B, "dress", [(x, y, q), (x - .5, y, q), (x - .5, y + h, q), (x, y + h, q)], (0, 0, -c), ref=2.4)
    quad(B, "sw0", [(x - .5, y, z - w), (x - .5, y, z + w), (x - .5, y + h, z + w), (x - .5, y + h, z - w)], (1, 0, 0))
    for i in range(3):
        q = z + w * (i - 1) * .3
        C.frustum(B, "sw4", P(x - .14, y, q), P(x - .14, y + h, q), .022, .022, n=6)
    for i in range(3):
        v = y + h * (i + 1) / 4
        B.box("sw4", P(x - .14, v, z), (.035, w, .05))


def horns(B, x, z, along, s=1.0):
    """A pair of blunt stone horns on a squared stone, spread `along` x or z."""
    y = TOP + .86
    q = lambda a, h, o=0: P(x + a, y + h, z + o) if along == "x" else P(x + o, y + h, z + a)          # noqa: E731
    w, d = .62 * s, .40 * s
    if along == "x":
        box(B, "carved", x - w, x + w, y - .06, y + .30 * s, z - d, z + d, bevel=.05, edges="all", ref=2.2)
    else:
        box(B, "carved", x - d, x + d, y - .06, y + .30 * s, z - w, z + w, bevel=.05, edges="all", ref=2.2)
    for k in (-1, 1):
        pts = [(.20, .20), (.46, .40), (.62, .70), (.60, 1.02), (.47, 1.30)]
        rad = [.23, .235, .205, .155, .10]
        for (a0, h0), (a1, h1), r0, r1 in zip(pts, pts[1:], rad, rad[1:]):
            C.frustum(B, "carved", q(k * a0 * s, h0 * s), q(k * a1 * s, h1 * s), r0 * s, r1 * s, n=10, ref=2.2, smooth=True)
            C.sphere(B, "carved", q(k * a1 * s, h1 * s), (r1 * s * .99,) * 3, seg=10, rings=6, ref=2.2)


def cornice(B):
    """Two ledges with a band of small red stones between, round the front and both sides, and the horns above."""
    o = .12
    for y0, y1, out in ((TOP, TOP + .20, o + .10), (TOP + .56, TOP + .80, o + .20)):
        box(B, "dress", -HW - out, HW + out, y0, y1, F - .5, F + out, bevel=.03, ref=2.6)
        for s in (-1, 1):
            a, b = sorted((s * (HW - .5), s * (HW + out)))
            box(B, "dress", a, b, y0, y1, BK, F - .5, bevel=.03, ref=2.6)
    box(B, "dress", -HW - o, HW + o, TOP + .2, TOP + .56, F - .5, F + o, ref=2.6)
    for s in (-1, 1):
        a, b = sorted((s * (HW - .5), s * (HW + o)))
        box(B, "dress", a, b, TOP + .2, TOP + .56, BK, F - .5, ref=2.6)
    n = 26
    for i in range(n):
        x = -HW + 2 * HW * (i + .5) / n
        if rng.random() > .04:
            box(B, "red", x - .095, x + .095, TOP + .24, TOP + .52, F + o - .02, F + o + .04, bevel=.012, ref=1.0)
    m = 19
    for s in (-1, 1):
        for i in range(m):
            z = BK + (F - BK) * (i + .5) / m
            a, b = sorted((s * (HW + o - .02), s * (HW + o + .04)))
            if rng.random() > .05:
                box(B, "red", a, b, TOP + .24, TOP + .52, z - .095, z + .095, bevel=.012, ref=1.0)
    flat(B, "slabs", -HW + .4, HW - .4, BK, F - .4, TOP + .62)
    for x in (-4.45, -1.5, 1.5, 4.45):
        horns(B, x, F - .28, "x")
    for s in (-1, 1):
        for z in (-1.55, -3.9):
            horns(B, s * (HW - .28), z, "z", .92)


def porch(B):
    # the back wall of the porch, of old timber, with the doorway in it
    for s in (-1, 1):
        a, b = sorted((s * (DW + .22), s * PW))
        wall(B, rng, (a, 0), (b, 0), 0, DH + .1, "s")
        a, b = sorted((s * DW, s * (DW + .24)))
        box(B, "beam", a, b, 0, DH + .02, -.35, .07, orient="long", bevel=.015, ref=1.6)
    for i in range(4):
        y = DH + .02 + i * (PH - DH - .02) / 4
        box(B, "wood", -PW, PW, y, y + (PH - DH - .02) / 4 - .012, -.3, .05 + .012 * rng.random(), orient="long", bevel=.012, ref=1.7)
    flat(B, "slabs", -PW, PW, 0, F, PH, up=False)
    box(B, "dress", -PW - .02, PW + .02, PH, TOP + .01, F - .55, F + .015, ref=2.4)
    flat(B, "slabs", -PW, PW, -.1, F, 0)
    # the dark beyond
    for s in (-1, 1):
        quad(B, "sw0", [(s * DW, 0, 0), (s * DW, 0, -1.2), (s * DW, DH, -1.2), (s * DW, DH, 0)], (-s, 0, 0))
    quad(B, "sw0", [(-DW, 0, -1.2), (DW, 0, -1.2), (DW, DH, -1.2), (-DW, DH, -1.2)], (0, 0, 1))
    quad(B, "sw0", [(-DW, DH, 0), (DW, DH, 0), (DW, DH, -1.2), (-DW, DH, -1.2)], (0, -1, 0))
    flat(B, "slabs", -DW, DW, -1.2, -.1, 0)
    for s in (-1, 1):
        L.column(B, s * 1.80, 0, 1.12, PH, r=.27, n=22)
    axe(B, 0, DH + .62, .09)
    # four broad steps
    for i in range(4):
        t = GY + .7 * (4 - i) / 4
        y1 = -.7 * (i + 1) / 5
        box(B, "dress", -2.75 - .10 * i, 2.75 + .10 * i, GY - .3, y1, F, F + .42 * (i + 1), bevel=.03, edges="all", ref=2.6)
        del t
    box(B, "dress", -2.7, 2.7, GY - .3, 0, F - .2, F + .06, bevel=.03, ref=2.6)


def axe(B, x, y, z):
    """The double axe, carved in pale stone on the timbers over the door."""
    n, th = 12, .07
    for s in (-1, 1):
        rim = []
        for i in range(n + 1):
            a = math.radians(-52 + 104 * i / n)
            rim.append((x + s * (.10 + .60 * math.cos(a)), y + .56 * math.sin(a)))
        inner = [(x + s * .05, y + .10), (x + s * .05, y - .10)]
        for i in range(n):                                             # fans to the waist
            (ax, ay), (bx, by) = rim[i], rim[i + 1]
            f = i / n
            ix0, iy0 = x + s * .05, y - .10 + .20 * f
            ix1, iy1 = x + s * .05, y - .10 + .20 * (i + 1) / n
            quad(B, "carved", [(ix0, iy0, z + th), (ax, ay, z + th * .4), (bx, by, z + th * .4), (ix1, iy1, z + th)], (0, 0, 1), ref=2.0)
            quad(B, "carved", [(ax, ay, z - .05), (bx, by, z - .05), (bx, by, z + th * .4), (ax, ay, z + th * .4)], (s, 0, 0), ref=2.0)
        for (ix, iy), (rx, ry), d in ((inner[0], rim[-1], 1), (inner[1], rim[0], -1)):
            quad(B, "carved", [(ix, iy, z - .05), (rx, ry, z - .05), (rx, ry, z + th * .4), (ix, iy, z + th)], (0, d, 0), ref=2.0)
    box(B, "carved", x - .055, x + .055, y - .60, y + .52, z - .05, z + th + .035, bevel=.02, edges="all", ref=2.0)


def leaf(s):
    """A bronze door, its hinge at the origin, shut along x towards the middle; rivets and a ring."""
    B = C.Builder()
    w, h = DW - .02, DH - .05
    a, b = sorted((0, -s * w))
    box(B, "dark_bronze", a, b, .03, h, -.05, .05, bevel=.012, edges="all", ref=1.4)
    for y0, y1 in ((.03, .22), (h * .36, h * .36 + .14), (h * .68, h * .68 + .14), (h - .19, h)):
        for z0, z1 in ((.05, .07), (-.07, -.05)):
            box(B, "dark_bronze", a, b, y0, y1, z0, z1, bevel=.006, ref=.7)
    for x0, x1 in ((a, a + .12), (b - .12, b)):
        for z0, z1 in ((.05, .068), (-.068, -.05)):
            box(B, "dark_bronze", x0, x1, .03, h, z0, z1, bevel=.006, ref=.7)
    for y in (.12, h * .36 + .07, h * .68 + .07, h - .10):
        for i in range(7):
            for z in (.072, -.072):
                C.sphere(B, "dark_bronze", P(a + .06 + (b - a - .12) * i / 6, y, z), (.026, .016, .026), seg=6, rings=4, ref=.4)
    q = -s * (w - .22)
    for z, d in ((.10, 1), (-.10, -1)):
        C.sphere(B, "dark_bronze", P(q, h * .47, z * .8), (.05, .04, .05), seg=8, rings=5, ref=.4)
        oi.torus(B, "dark_bronze", P(q, h * .47 - .12, z + .01 * d), (0, 1, .12 * d), .11, .016, n=14, m=5)
    return B


def height(x, z):
    """The hill over the ground: highest behind the gate, its shoulders coming forward either side of it."""
    r = math.hypot(x / 12.4, (z + 6.6) / (12.0 if z > -6.6 else 6.6))
    h = 7.4 * (math.cos(math.pi * min(r, 1)) + 1) / 2
    front = bh._sm(HW + 2.6, HW + .2, abs(x))                          # level ground before the gate, the shoulders coming on past it
    h *= 1 - bh._sm(F - 2.6 + 1.9 * (1 - front), F + .1 + 2.6 * (1 - front), z)
    n = bh.vnoise3(Vector((x, z, 3.1)), 2.4) - .5 + .5 * (bh.vnoise3(Vector((x, z, 8.7)), .9) - .5)
    return GY - .06 + h + n * .55 * min(1, h / 1.2)


def hill(B):
    st = .55
    xs = [i * st for i in range(-23, 24)]
    zs = [5.0 - i * st for i in range(0, 34)]
    roof = TOP + .62
    keep = {}
    for i, x in enumerate(xs):
        for j, z in enumerate(zs):
            y = height(x, z)
            if abs(x) < HW - .5 and z > BK + .5 and z < F - .5:
                y = y if y > roof - 1.2 else None                      # deep under the roof there is no turf
            keep[i, j] = None if y is None else B.bm.verts.new(P(x, y, z))
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            vs = [keep[i, j], keep[i + 1, j], keep[i + 1, j + 1], keep[i, j + 1]]
            if any(v is None for v in vs) or all(v.co.z < GY - .04 for v in vs):
                continue
            f = B.quad(vs, Vector((0, 0, 1)))
            f.smooth = True
            B.assign([f], "ground", ref=2.4)
    # turf laps the roof's back edge in a low roll
    for x in range(-4, 5):
        C.sphere(B, "ground", P(x * 1.0, roof + .02, BK + 2.0 + .3 * rng.random()), (.95, .9 + .4 * rng.random(), .30 + .12 * rng.random()), seg=12, rings=6, ref=2.4)
    # stones shed down the shoulders
    for s in (-1, 1):
        L.rubble(B, rng, s * (HW + .95), .9, 1.0, 13, y=GY, big=.42, up=.35)
        L.rubble(B, rng, s * (HW + 1.7), -.9, 1.3, 10, y=height(s * (HW + 1.7), -.9) - .1, big=.36, up=.1)
        L.rubble(B, rng, s * 3.55, F + .75, .5, 5, y=GY - .04, big=.24, up=.05)
    for _ in range(26):
        a, q = rng.random() * 6.3, .55 + .42 * rng.random()
        x, z = 12.0 * q * math.cos(a), -6.6 + 7.2 * q * math.sin(a)
        if abs(x) < HW + .6 and z > BK - .3:
            continue
        L.rubble(B, rng, x, z, .35, 2, y=height(x, z) - .10, big=.34, up=0)
    # the stone air shaft, out on the hill
    x, z = 2.6, -9.2
    y = height(x, z)
    for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        box(B, "dress", x + dx * .42 - .14, x + dx * .42 + .14, y - .5, y + .62, z + dz * .42 - .14, z + dz * .42 + .14, bevel=.02, ref=2.2)
    box(B, "sw0", x - .4, x + .4, y - .3, y + .60, z - .4, z + .4)
    box(B, "dress", x - .76, x + .76, y + .62, y + .84, z - .76, z + .76, bevel=.04, edges="all", ref=2.2)
    box(B, "dress", x - .70, x + .70, y - .6, y + .14, z - .70, z + .70, bevel=.04, ref=2.2)


def extra(p, kd, n, rgb):
    r, g, b = rgb
    KD = bh.KIND
    if kd in (KD["stone"], KD["dress"], KD["carved"]):
        q = .86 + .17 * bh.vnoise3(p, 1.7)
        if abs(n.z) < .5:
            q *= .82 + .18 * bh._sm(-.9, 1.6, p.z)
            q *= 1 - .13 * bh.vnoise3(Vector((p.x * 1.3, p.y * 1.3, p.z * .2)), 1.0)
        r, g, b = r * q, g * q, b * q * .98
        if n.z > .5:
            m = max(0.0, bh.vnoise3(p, .9) * 1.6 - (.65 if p.z < 1 else .95))
            r, g, b = r * (1 - .36 * m), g * (1 - .18 * m), b * (1 - .50 * m)
    if kd == KD["ground"]:
        q = .80 + .28 * bh.vnoise3(p, 2.2)
        bare = bh._sm(.60, .80, bh.vnoise3(Vector((p.x, p.y, p.z * 2 + 40)), 1.5)) * bh._sm(-.3, .8, p.z)      # worn through to the earth here and there
        r, g, b = ((v * (1 - .55 * bare) + e * .55 * bare) * q for v, e in ((r, .36), (g, .28), (b, .19)))
    if kd == KD["red"]:
        q = .80 + .30 * bh.vnoise3(p, .6)
        r, g, b = r * q, g * q, b * q
    return tuple(min(1.0, max(0.0, v)) for v in (r, g, b))


def build():
    B = C.Builder()
    body(B)
    porch(B)
    cornice(B)
    hill(B)
    parts, marks = {}, []
    for i, s in enumerate((-1, 1)):
        parts[f"leaf_{i}"] = (leaf(s), P(s * DW, 0, .09))
        # a bronze torch on the front, either side
        M = Q.at(s * (PW + 1.15), 1.55, F, "s") if False else Matrix.Translation(P(s * (PW + 1.15), 1.55, F + .04))
        with K.placed(B, M):
            B.box("bronze", (0, -.02, 0), (.15, .05, .40), bevel=.014, edges="all", ref=.5)
            B.beam((0, -.03, -.06), (0, -.28, .02), .04, .05, tile="bronze", bevel=0)
            T = oi.along((0, -.29, -.40), (0, -.09, 1))
            oi.lathe(B, "bronze", T, [(0, 0), (.026, .02), (.036, .24), (.048, .43), (.06, .53), (.115, .70), (.125, .72)], n=12, ref=.5, dv=1)
            oi.lathe(B, "sw0", T, [(.115, .72), (.07, .66), (0, .66)], n=12, dv=1, inward=False)
        marks.append((f"torch_{i}", tuple(M @ Vector((0, -.355, .34)))))
    return B, parts, marks


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(L.TILES, L.SWATCHES, scale=4)
    bh.INSET = 6
    arr = C.atlas(L.textures())
    B, parts, marks = build()
    tris = K.export(B, parts, out, arr, lambda b: C.weather(b, extra, ground=.25), markers=marks)
    Q.pack(out)
    print("GATE_TRIANGLES", tris)
    print("GATE_BYTES", os.path.getsize(out))


if __name__ == "__main__":
    main()
