"""What the Labyrinth's gate and its rooms are both made of (docs/art/sheets/labyrinth-gate.md, labyrinth-maze.md): the pale stone, the tiles, the red
column that is wider at the top than at the foot, broken walls, and stone laid so that no two stretches of wall look the same.

The frame is the castle's (castle_kit.py): metres, x east, y up, z towards the gate.
"""
import math

from mathutils import Matrix, Vector

import build_house as bh
import build_observatory_interior as oi
import castle_kit as Q
import castle_stone as W
import common as C
import round_kit as K

P, box, quad = Q.P, Q.box, Q.quad
M = 3.0                                                  # metres a stone tile covers
PALE = {"dark": (0.66, 0.60, 0.48), "base": (0.812, 0.761, 0.635), "light": (0.90, 0.865, 0.76)}     # Stone #CFC2A2
RUST, SLATE, BRONZE = (0.549, 0.290, 0.212), (0.369, 0.431, 0.478), (0.62, 0.40, 0.19)
WALLS = ("stone", "stone_b", "stone_c")

TILES = {                                                # px of a 512 atlas, drawn at 2048
    "stone": (0, 384, 128, 512), "stone_b": (128, 384, 256, 512), "stone_c": (256, 384, 384, 512), "moss": (384, 384, 512, 512),
    "runs": (0, 256, 128, 384), "dress": (128, 256, 256, 384), "paving": (256, 256, 384, 384), "slabs": (384, 256, 512, 384),
    "beam": (0, 192, 64, 256), "wood": (64, 192, 128, 256), "red": (128, 192, 192, 256), "bronze": (192, 192, 256, 256),
    "clay": (256, 192, 320, 256), "straw": (320, 192, 384, 256), "earth": (384, 192, 448, 256), "ground": (448, 192, 512, 256),
    "planks": (0, 128, 64, 192), "carved": (64, 128, 128, 192), "dark_bronze": (128, 128, 192, 192),
}
SWATCHES = [
    (0.022, 0.019, 0.018),   # 0 dark
    (0.13, 0.12, 0.11),      # 1 soot
    (0.30, 0.17, 0.11),      # 2 dark band on a jar
    (0.70, 0.62, 0.46),      # 3 pale band on a jar
    (0.045, 0.040, 0.040),   # 4 black: capitals and bases
]


def textures():
    pave = K.mix_pal(PALE, C.palette("barracks")["stone"], .35, .90)
    return {
        **{n: (lambda h, w, k=k, i=i, a=a: W.old_stone(h, w, PALE, own=i, kind=k, wear=a)) for i, (n, k, a) in enumerate((
            ("stone", "wall", .75), ("stone_b", "wall", .95), ("stone_c", "wall", .6), ("moss", "moss", .8), ("runs", "runs", .8), ("dress", "dress", .6)))},
        "paving": lambda h, w: K.ashlar(h, w, pave, rows=4, per=1.25, seed=1701, contrast=1.25),
        "slabs": lambda h, w: K.ashlar(h, w, K.mix_pal(pave, pave, 0, .80), rows=3, per=2.0, seed=1702, contrast=1.3),
        "beam": lambda h, w: K.swatch("timber", h, w, (0.21, 0.13, 0.075)),
        "wood": lambda h, w: K.swatch("timber", h, w, (0.38, 0.25, 0.14)),
        "red": lambda h, w: .55 * K.swatch("plaster", h, w, tuple(v * 1.08 for v in RUST)) + .45 * K.swatch("timber", h, w, RUST, rot=1),
        "bronze": lambda h, w: .6 * K.swatch("plaster", h, w, BRONZE) + .4 * K.swatch("rock", h, w, tuple(v * .8 for v in BRONZE)),
        "clay": lambda h, w: K.swatch("clay", h, w, (0.60, 0.36, 0.22)),
        "straw": lambda h, w: K.swatch("thatch", h, w, (0.74, 0.58, 0.30)),
        "earth": lambda h, w: K.swatch("sand", h, w, (0.42, 0.33, 0.23)),
        "ground": lambda h, w: K.swatch("grass", h, w, (0.46, 0.50, 0.27)),
        "carved": lambda h, w: .6 * K.swatch("plaster", h, w, (0.74, 0.68, 0.53)) + .4 * K.swatch("rock", h, w, (0.70, 0.64, 0.50)),
        "dark_bronze": lambda h, w: .6 * K.swatch("plaster", h, w, (0.20, 0.135, 0.075)) + .4 * K.swatch("rock", h, w, (0.17, 0.13, 0.08)),
        "planks": lambda h, w: C.tint(C.tex_planks(h, w), (0.38, 0.25, 0.14)),
    }


def pick(rng, damp=0):
    """One of the stone tiles; now and then one with the wet run down it."""
    return "runs" if rng.random() < damp else WALLS[int(rng.random() * 3)]


def wall(B, rng, a, b, y0, y1, look, holes=(), damp=0):
    """A flat wall from plan (x, z) to (x, z), its courses true to the plan's own metres, every 3 m of it another of the stone tiles (they all join)."""
    along_x = abs(b[0] - a[0]) > abs(b[1] - a[1])
    s, e = (a[0], b[0]) if along_x else (a[1], b[1])
    if s > e:
        a, b, s, e = b, a, e, s
        holes = [(e - s - h[1], e - s - h[0], h[2], h[3]) for h in holes]
    cuts = [s] + [k * M for k in range(math.floor(s / M) + 1, math.ceil(e / M))] + [e]
    for u, v in zip(cuts, cuts[1:]):
        if v - u < 1e-4:
            continue
        p, q = ((u, a[1]), (v, a[1])) if along_x else ((a[0], u), (a[0], v))
        hs = [(max(h[0] + s, u) - u, min(h[1] + s, v) - u, h[2], h[3]) for h in holes if h[0] + s < v - 1e-6 and h[1] + s > u + 1e-6]
        Q.wall(B, pick(rng, damp), p, q, y0, y1, look, ref=M, holes=hs, off=u)


def arc_wall(B, rng, centre, r, deg0, deg1, y0, y1, inward=True, damp=0):
    """A piece of round wall; four faces to a tile, so its courses run on unbroken and its tiles join. Angles are Blender's (-90 is towards the gate)."""
    a0, a1 = math.radians(deg0), math.radians(deg1)
    n = max(4, round((a1 - a0) * r / (M / 4)))
    cx, cy = centre[0], -centre[1]
    rows = [y0] + [k * M / 2 for k in range(math.floor(y0 / (M / 2)) + 1, math.ceil(y1 / (M / 2)))] + [y1]
    for g in range(0, n, 4):
        tile = pick(rng, damp)
        for lo, hi in zip(rows, rows[1:]):
            u0, v0, u1, v1 = bh.tile_uv_rect(tile)
            cv = math.floor((lo + hi) / 2 / M)
            for i in range(g, min(n, g + 4)):
                ps = []
                for k, y, uu in ((i, lo, 0), (i + 1, lo, 1), (i + 1, hi, 1), (i, hi, 0)):
                    t = a0 + (a1 - a0) * k / n
                    ps.append((B.bm.verts.new((cx + r * math.cos(t), cy + r * math.sin(t), y)), (i - g + uu) / 4, y / M - cv))
                t = a0 + (a1 - a0) * (i + .5) / n
                d = Vector((math.cos(t), math.sin(t), 0))
                f = B.quad([p[0] for p in ps], -d if inward else d)
                f.smooth = False
                at = {p[0]: p for p in ps}
                for l in f.loops:
                    _, u, v = at[l.vert]
                    l[B.uv].uv = (u0 + u * (u1 - u0), v0 + v * (v1 - v0))
                f[B.kind] = bh.KIND[tile]


def flat(B, tile, x0, x1, z0, z1, y, up=True, ref=M):
    """An unbroken level floor (or ceiling), its tile true to the plan's own metres."""
    r = ref
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    cut = lambda a, b: [a] + [k * r / 2 for k in range(math.floor(a / (r / 2) + 1e-6) + 1, math.ceil(b / (r / 2) - 1e-6))] + [b]      # noqa: E731
    xs, zs = cut(x0, x1), cut(z0, z1)
    for a, b in zip(xs, xs[1:]):
        for c, e in zip(zs, zs[1:]):
            if b - a < 1e-4 or e - c < 1e-4:
                continue
            f = quad(B, tile, [(a, y, c), (b, y, c), (b, y, e), (a, y, e)], (0, 1 if up else -1, 0), ref=r)
            cu, cv = math.floor((a + b) / 2 / r), math.floor(-(c + e) / 2 / r)
            for l in f.loops:
                l[B.uv].uv = (u0 + (l.vert.co.x / r - cu) * (u1 - u0), v0 + (l.vert.co.y / r - cv) * (v1 - v0))


def broken(B, look, fixed, base, holes, deep=.55, back="earth"):
    """The torn edges of a wall that has partly fallen, and the earth behind it. `holes`: columns side by side, [(from, to, bottom, top)] along the wall from
    `base`; the wall stands at `fixed` on the other axis."""
    s = {"w": 1, "e": -1, "n": 1, "s": -1}[look]                          # which way is into the wall
    ew = look in "ew"
    pt = lambda u, y, d: (fixed + s * d, y, base + u) if ew else (base + u, y, fixed + s * d)                                          # noqa: E731
    way = lambda du, dy: (0, dy, du) if ew else (du, dy, 0)                                                                            # noqa: E731
    cols = [(None, holes[0][0], 0, 0)] + list(holes) + [(holes[-1][1], None, 0, 0)]
    for u0, u1, b, t in holes:
        quad(B, "dress", [pt(u0, b, 0), pt(u1, b, 0), pt(u1, b, deep), pt(u0, b, deep)], way(0, 1), ref=M)
        quad(B, "dress", [pt(u0, t, 0), pt(u1, t, 0), pt(u1, t, deep), pt(u0, t, deep)], way(0, -1), ref=M)
        quad(B, back, [pt(u0, b, deep), pt(u1, b, deep), pt(u1, t, deep), pt(u0, t, deep)], {"w": (-1, 0, 0), "e": (1, 0, 0), "n": (0, 0, -1), "s": (0, 0, 1)}[look], ref=1.6)
    for (_, u, b0, t0), (_, _, b1, t1) in zip(cols, cols[1:]):
        u = u if u is not None else holes[-1][1]
        for lo, hi, d in ((b0, min(b1, t0), -1), (max(t1, b0), t0, -1), (b1, min(b0, t1), 1), (max(t0, b1), t1, 1)):
            if hi - lo > 1e-4:
                quad(B, "dress", [pt(u, lo, 0), pt(u, hi, 0), pt(u, hi, deep), pt(u, lo, deep)], way(d, 0), ref=M)


def rubble(B, rng, x, z, r, n, y=0.0, big=.42, up=.5):
    """Fallen stones in a heap: the big ones low, a few that rolled."""
    for i in range(n):
        t, q = rng.random() * 2 * math.pi, r * math.sqrt(rng.random())
        s = big * (.45 + .6 * rng.random()) * (1.15 - .5 * q / r)
        h = up * max(0.0, 1 - q / r) * rng.random()
        R = Matrix.Rotation(rng.random() * 6.3, 3, "Z") @ Matrix.Rotation((rng.random() - .5) * .9, 3, "X") @ Matrix.Rotation((rng.random() - .5) * .9, 3, "Y")
        B.box("dress", P(x + q * math.cos(t), y + h + s * .28, z + q * math.sin(t)), (s * 1.35, s, s * .72), rotm=R, bevel=.03, edges="all", ref=2.2)


def column(B, x, y, z, h, r=.17, n=16):
    """A Minoan column: rust red, thinner at the foot than at the head, a black cushion under a square black slab, a black ring at the foot."""
    M4 = Matrix.Translation(P(x, y, z))
    s = r / .17
    cap = .34 * s
    with K.placed(B, M4):
        B.box("dress", (0, 0, .05 * s), (.62 * s, .62 * s, .10 * s), bevel=.02, ref=2.2)
        K.round_wall(B, "sw4", (0, 0), [(.20 * s, .10 * s), (.225 * s, .14 * s), (.20 * s, .19 * s), (.155 * s, .21 * s)], n=n)
        K.round_wall(B, "red", (0, 0), [(.150 * s, .20 * s), (.225 * s, h - cap)], n=n, ref=1.1, dv=1.2)
        K.round_wall(B, "sw4", (0, 0), [(.225 * s, h - cap), (.245 * s, h - cap + .03 * s), (.235 * s, h - cap + .05 * s), (.29 * s, h - cap + .09 * s), (.33 * s, h - cap + .15 * s), (.29 * s, h - .13 * s)], n=n)
        B.box("sw4", (0, 0, h - .07 * s), (.74 * s, .74 * s, .14 * s), bevel=.012)


def jar(B, x, y, z, h=1.15, bands=True, n=14):
    """A great clay storage jar, with rope bands and small handles."""
    k = h / 1.15
    with K.placed(B, Matrix.Translation(P(x, y, z))):
        K.round_wall(B, "clay", (0, 0), [(.17 * k, 0), (.30 * k, .30 * k), (.375 * k, .62 * k), (.35 * k, .84 * k), (.235 * k, 1.0 * k), (.20 * k, 1.05 * k), (.26 * k, 1.12 * k), (.255 * k, 1.15 * k)], n=n, ref=1.0, dv=1)
        K.round_wall(B, "sw0", (0, 0), [(.21 * k, 1.15 * k), (.15 * k, 1.0 * k)], n=n, inward=True)
        K.disc(B, "sw0", (0, 0), .22 * k, 1.10 * k, n=n)
        if bands:
            for v, r, c in ((.36, .325, "sw2"), (.62, .386, "sw3"), (.80, .368, "sw2")):
                oi.torus(B, c, (0, 0, v * k), (0, 0, 1), r * k - .012, .022 * k, n=n, m=5)
        for i in range(4):
            a = math.pi * (.25 + .5 * i)
            oi.torus(B, "clay", (.33 * k * math.cos(a), .33 * k * math.sin(a), .90 * k), (-math.sin(a), math.cos(a), 0), .065 * k, .020 * k, n=8, m=4)
