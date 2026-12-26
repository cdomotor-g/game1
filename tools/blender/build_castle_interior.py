"""The rooms of the middle Castle (docs/art/sheets/castle.md): great hall, library, chapel, kitchen, armoury, lord's chamber, wine cellar, dungeon,
hidden vault, the two stairs in the walls and the tall tower's stair, each at its true place in the castle's own frame (castle_kit.py).

    blender --background --python tools/blender/build_castle_interior.py -- [--out PATH]

One mesh a room (`room_<id>`), so a room nobody can see is not drawn, and one node for each thing that moves or is found:
    bookcase (hinged, the library's secret door), tun (the false barrel's front, hinged), slab (the chapel's loose floor stone), lid (the strongbox's),
    ring, cup, coins (the treasures), cat (in the kitchen), kittens (in the dungeon), eyes (two in the dark), bellrope, glass_<room> (window light).
Markers: flame_<room>_<n> (a torch or a fire, with a light), candle_<room>_<n> (a small flame, no light), glim_<room>_<n> (daylight or a cold light),
    spot_<id> (somewhere to search or something to use; data/castle.json names them).
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C          # noqa: E402
import build_house as bh    # noqa: E402
import round_kit as K       # noqa: E402
import castle_kit as Q      # noqa: E402
import castle_stone as W    # noqa: E402
import build_observatory as ex  # noqa: E402
import build_observatory_interior as oi  # noqa: E402

bh.rng.seed(1611)
rng = bh.rng
P, D, box, quad, wall = Q.P, Q.D, Q.box, Q.quad, Q.wall
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "world", "models", "castle", "castle-interior.glb"))
REF = 3.0
METAL = ("gold", "steel", "copper")

TILES = {
    "stone": (0, 256, 256, 512), "paving": (256, 384, 384, 512), "planks": (384, 384, 512, 512), "beam": (256, 256, 384, 384), "wood": (384, 320, 512, 384),
    "red": (384, 256, 448, 320), "cloth": (448, 256, 512, 320), "banner": (0, 128, 80, 256), "rug": (80, 128, 208, 256), "books": (208, 128, 336, 256),
    "stained": (336, 128, 416, 256), "tapestry": (416, 128, 512, 256), "map": (0, 64, 64, 128), "globe": (64, 64, 192, 128), "gold": (192, 64, 256, 128),
    "steel": (256, 64, 320, 128), "copper": (320, 64, 384, 128), "straw": (384, 64, 448, 128), "linen": (448, 64, 512, 128), "fur": (0, 0, 64, 64),
    "clay": (64, 0, 128, 64), "bread": (128, 0, 192, 64), "book": (192, 0, 256, 64),
}
SWATCHES = [
    (0.030, 0.026, 0.026),   # 0 dark
    (0.14, 0.14, 0.15),      # 1 iron
    (0.86, 0.80, 0.64),      # 2 candle wax
    (0.24, 0.36, 0.15),      # 3 leaves
    (0.05, 0.05, 0.06),      # 4 black
    (1.00, 0.72, 0.30),      # 5 glow
    (0.62, 0.16, 0.10),      # 6 red
    (0.93, 0.93, 0.86),      # 7 daylight
]
LIME = K.mix_pal(ex.LIME, C.palette("manor")["stone"], 0.5, 1.0)
OAK, DARK = (0.40, 0.25, 0.13), (0.25, 0.155, 0.085)


# ------------------------------------------------------------------ pictures drawn for the walls
def raven(d, x, y, s, fill):
    """The lord's crow, standing, looking left."""
    def pts(q):
        return [(x + a * s, y + b * s) for a, b in q]
    d.polygon(pts([(-.44, -.30), (-.27, -.37), (-.16, -.44), (-.02, -.42), (.08, -.31), (.20, -.16), (.36, .06), (.52, .40), (.38, .36), (.30, .30), (.16, .26), (.02, .22), (-.12, .10), (-.18, -.08), (-.20, -.22), (-.28, -.27)]), fill=fill)
    for a in (-.02, .10):
        d.line(pts([(a, .18), (a + .02, .42)]), fill=fill, width=max(2, int(s * .035)))
        d.line(pts([(a - .10, .43), (a + .10, .43)]), fill=fill, width=max(2, int(s * .03)))
    d.ellipse([x - .13 * s, y - .37 * s, x - .09 * s, y - .33 * s], fill=(210, 170, 60))


def cloth(h, w, base):
    return K.swatch("canvas", h, w, base)


def over(tex, img, a=1.0):
    """Lay a drawn picture (with alpha) on a cloth texture."""
    h, w = tex.shape[:2]
    im = np.asarray(img.resize((w, h), Image.LANCZOS), dtype=np.float64)[::-1] / 255.0
    k = im[..., 3:] * a
    grain = np.clip(tex / tex.mean(axis=(0, 1)), .75, 1.25)
    return np.clip(tex * (1 - k) + im[..., :3] * grain * k, 0, 1)


def tex_banner(h, w):
    img = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W, H = img.size
    for k in (0.03, 0.06):
        d.rectangle([W * k, H * k * .6, W * (1 - k), H * (1 - k * .6)], outline=(196, 150, 62, 255), width=int(W * .012))
    raven(d, W * .5, H * .45, W * .72, (18, 16, 20, 255))
    return over(cloth(h, w, (0.52, 0.10, 0.09)), img)


def tex_rug(h, w):
    img = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W, H = img.size
    gold, dark, cream = (190, 142, 66, 255), (58, 18, 24, 255), (206, 176, 128, 255)
    for a, b, c in ((.03, .015, gold), (.06, .05, dark), (.15, .012, gold)):
        d.rectangle([W * a, H * a, W * (1 - a), H * (1 - a)], outline=c, width=int(W * b))
    for i in range(12):
        t = .11 + .78 * (i + .5) / 12
        for x, y in ((t, .105), (t, .895), (.105, t), (.895, t)):
            s = .018
            d.polygon([(W * x, H * (y - s)), (W * (x + s), H * y), (W * x, H * (y + s)), (W * (x - s), H * y)], fill=cream)
    for r, c in ((.24, gold), (.225, dark), (.15, gold), (.135, (120, 26, 26, 255)), (.05, cream)):
        d.polygon([(W * (.5 + r * math.cos(2 * math.pi * k / 16) * (1 if k % 2 else .8)), H * (.5 + r * math.sin(2 * math.pi * k / 16) * (1 if k % 2 else .8))) for k in range(16)], fill=c)
    for sx in (.25, .75):
        for sy in (.25, .75):
            for r, c in ((.06, gold), (.04, dark)):
                d.ellipse([W * (sx - r), H * (sy - r), W * (sx + r), H * (sy + r)], fill=c)
    return over(cloth(h, w, (0.50, 0.11, 0.10)), img, .9)


def tex_books(h, w):
    """Four shelves of leather spines."""
    r = np.random.default_rng(77)
    img = Image.new("RGB", (w * 3, h * 3), (22, 13, 9))
    d = ImageDraw.Draw(img)
    W, H = img.size
    cols = [(112, 44, 28), (84, 30, 24), (120, 76, 38), (66, 44, 30), (52, 60, 44), (44, 52, 70), (138, 98, 56), (96, 56, 34), (74, 24, 28)]
    for row in range(4):
        base = H * (row + 1) / 4 - 2
        x = 2
        while x < W - 6:
            t, hh = int(r.uniform(.022, .05) * W), H / 4 * r.uniform(.70, .93)
            c = cols[r.integers(len(cols))]
            k = r.uniform(.75, 1.2)
            c = tuple(int(min(255, v * k)) for v in c)
            t = min(t, W - 2 - x)
            d.rectangle([x, base - hh, x + t - 2, base], fill=c)
            d.rectangle([x + 1, base - hh, x + max(2, t // 4), base], fill=tuple(int(min(255, v * 1.25)) for v in c))
            for q in (.16, .3, .72, .86):
                if r.random() < .75:
                    d.line([(x, base - hh * q), (x + t - 3, base - hh * q)], fill=(188, 146, 74) if r.random() < .6 else tuple(int(v * .6) for v in c), width=3)
            x += t
    return oi.shrink(img, w, h)


def tex_stained(h, w):
    r = np.random.default_rng(5)
    img = Image.new("RGB", (w * 4, h * 4), (20, 18, 24))
    d = ImageDraw.Draw(img)
    W, H = img.size
    cols = [(42, 82, 190), (66, 122, 214), (28, 52, 140), (186, 40, 40), (232, 188, 74), (236, 226, 190), (54, 104, 200), (120, 160, 220)]
    n, m = 7, 14
    for j in range(-1, m + 1):
        for i in range(-1, n + 1):
            for o in (0, .5):
                cx, cy = (i + .5 + o) * W / n, (j + .5 + o) * H / m
                a, b = W / n / 2 - 3, H / m / 2 - 3
                c = cols[r.choice(len(cols), p=[.22, .18, .16, .12, .11, .06, .1, .05])]
                k = r.uniform(.8, 1.15)
                d.polygon([(cx, cy - b), (cx + a, cy), (cx, cy + b), (cx - a, cy)], fill=tuple(int(min(255, v * k)) for v in c))
    e = int(W * .07)
    for q in (0, 1):
        for j in range(16):
            c = (190, 44, 40) if j % 2 else (226, 180, 70)
            x = 0 if q == 0 else W - e
            d.rectangle([x, H * j / 16, x + e, H * (j + 1) / 16 - 4], fill=c)
    d.ellipse([W * .2, H * .36, W * .8, H * .36 + W * .6], fill=(226, 190, 96), outline=(20, 18, 24), width=8)
    raven(d, W * .52, H * .36 + W * .3, W * .5, (22, 20, 28))
    return oi.shrink(img, w, h)


def tex_tapestry(h, w):
    """A stag in a wood, under the lord's border."""
    r = np.random.default_rng(9)
    img = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W, H = img.size
    d.rectangle([0, 0, W, H], fill=(120, 30, 28, 255))
    d.rectangle([W * .06, H * .06, W * .94, H * .94], fill=(54, 74, 66, 255), outline=(196, 152, 70, 255), width=int(W * .015))
    d.rectangle([W * .075, H * .62, W * .925, H * .925], fill=(94, 100, 52, 255))
    for i in range(9):
        x = W * (.12 + .095 * i) + r.uniform(-8, 8)
        d.rectangle([x - 5, H * .3, x + 5, H * .7], fill=(78, 54, 34, 255))
        for _ in range(7):
            q, v, s = x + r.uniform(-.06, .06) * W, H * r.uniform(.12, .42), W * r.uniform(.03, .06)
            d.ellipse([q - s, v - s, q + s, v + s], fill=(int(60 + r.uniform(0, 50)), int(88 + r.uniform(0, 40)), 48, 255))
    c = (206, 160, 100, 255)
    X, Y, S = W * .5, H * .62, W * .3
    d.ellipse([X - .5 * S, Y - .22 * S, X + .42 * S, Y + .22 * S], fill=c)
    d.polygon([(X - .30 * S, Y - .1 * S), (X - .62 * S, Y - .62 * S), (X - .48 * S, Y - .68 * S), (X - .1 * S, Y - .12 * S)], fill=c)
    d.polygon([(X - .46 * S, Y - .72 * S), (X - .84 * S, Y - .56 * S), (X - .80 * S, Y - .48 * S), (X - .50 * S, Y - .52 * S)], fill=c)
    for a in (-.38, -.24, .22, .34):
        d.line([(X + a * S, Y), (X + a * S - .04 * S, Y + .72 * S)], fill=c, width=int(S * .07))
    for k in (-1, 1):
        for a, b, e, f in ((0, 0, .1, -.4), (.05, -.2, .22, -.3), (.1, -.4, .02, -.55), (.1, -.4, .22, -.52)):
            d.line([(X + (-.54 + k * a) * S, Y - .70 * S + b * S), (X + (-.54 + k * e) * S, Y - .70 * S + f * S)], fill=(226, 204, 150, 255), width=int(S * .035))
    for _ in range(60):
        x, y = W * r.uniform(.09, .91), H * r.uniform(.7, .91)
        c2 = [(220, 190, 90, 255), (190, 60, 50, 255), (222, 214, 190, 255)][r.integers(3)]
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=c2)
    return over(cloth(h, w, (0.55, 0.50, 0.42)), img, .92)


def tex_map(h, w):
    img = Image.new("RGBA", (w * 6, h * 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W, H = img.size
    ink = (92, 56, 30, 255)
    for x, y, s in ((.3, .32, .13), (.42, .28, .17), (.56, .33, .12), (.7, .26, .10)):
        d.line([(W * (x - s), H * (y + s)), (W * x, H * (y - s)), (W * (x + s), H * (y + s))], fill=ink, width=7)
    p = [(W * (.14 + .72 * t), H * (.82 - .26 * t + .07 * math.sin(9 * t))) for t in np.linspace(0, 1, 26)]
    for a, b in list(zip(p, p[1:]))[::2]:
        d.line([a, b], fill=(168, 40, 30, 255), width=9)
    for q in (-1, 1):
        d.line([(W * .86 - 22 * q, H * .57 - 22), (W * .86 + 22 * q, H * .57 + 22)], fill=(168, 40, 30, 255), width=10)
    raven(d, W * .24, H * .62, W * .2, ink)
    return over(K.swatch("hide", h, w, (0.80, 0.68, 0.46)), img)


def tex_book(h, w):
    img = Image.new("RGB", (w * 6, h * 6), (232, 214, 172))
    d = ImageDraw.Draw(img)
    W, H = img.size
    d.rectangle([W * .485, 0, W * .515, H], fill=(176, 150, 108))
    raven(d, W * .25, H * .36, W * .30, (30, 24, 26))
    for i in range(5):
        d.line([(W * .07, H * (.66 + .055 * i)), (W * (.40 + .03 * (i % 3)), H * (.66 + .055 * i))], fill=(96, 70, 48), width=5)
    for i in range(14):
        d.line([(W * .57, H * (.10 + .058 * i)), (W * (.86 + .04 * ((i * 7) % 3 - 1)), H * (.10 + .058 * i))], fill=(96, 70, 48), width=5)
    return oi.shrink(img, w, h)


def tex_globe(h, w):
    r = np.random.default_rng(12)
    img = Image.new("RGB", (w * 3, h * 3), (74, 112, 118))
    d = ImageDraw.Draw(img)
    W, H = img.size
    for _ in range(10):
        x, y = r.uniform(.05, .95) * W, r.uniform(.2, .8) * H
        d.polygon([(x + math.cos(t) * W * r.uniform(.04, .11), y + math.sin(t) * H * r.uniform(.08, .2)) for t in np.linspace(0, 2 * math.pi, 14)[:-1]], fill=(196, 160, 96), outline=(116, 78, 44))
    for i in range(12):
        d.line([(W * i / 12, 0), (W * i / 12, H)], fill=(150, 132, 90), width=2)
    for i in range(1, 6):
        d.line([(0, H * i / 6), (W, H * i / 6)], fill=(150, 132, 90), width=2)
    return oi.shrink(img, w, h)


def metal(base, k=.35):
    return lambda h, w: (1 - k) * np.full((h, w, 3), base) + k * K.swatch("plaster", h, w, base)


def textures():
    pave = K.mix_pal(LIME, C.palette("barracks")["stone"], .5, .92)
    return {
        "stone": lambda h, w: W.old_stone(h, w, LIME, own=2, wear=.42),                     # the same old stone as outside, kept out of the rain
        "paving": lambda h, w: K.ashlar(h, w, pave, rows=4, per=1.15, seed=1612, contrast=1.3),
        "planks": lambda h, w: C.tint(C.tex_planks(h, w), OAK),
        "beam": lambda h, w: K.swatch("timber", h, w, DARK),
        "wood": lambda h, w: K.swatch("timber", h, w, OAK),
        "red": lambda h, w: K.swatch("timber", h, w, (0.50, 0.14, 0.10), rot=1),
        "cloth": lambda h, w: cloth(h, w, (0.50, 0.10, 0.09)),
        "banner": tex_banner, "rug": tex_rug, "books": tex_books, "stained": tex_stained, "tapestry": tex_tapestry, "map": tex_map, "globe": tex_globe, "book": tex_book,
        "gold": metal((0.93, 0.66, 0.24)), "steel": metal((0.62, 0.63, 0.65)), "copper": metal((0.80, 0.42, 0.22)),
        "straw": lambda h, w: K.swatch("thatch", h, w, (0.74, 0.58, 0.30)),
        "linen": lambda h, w: cloth(h, w, (0.84, 0.79, 0.68)),
        "fur": lambda h, w: K.swatch("fur", h, w, (0.52, 0.40, 0.28)),
        "clay": lambda h, w: K.swatch("clay", h, w, (0.56, 0.31, 0.19)),
        "bread": lambda h, w: K.swatch("endgrain", h, w, (0.74, 0.47, 0.20)),
    }


# ------------------------------------------------------------------ the room itself
def shell(B, x0, x1, z0, z1, y0, y1, holes=None, floor="paving", skip="", step=2):
    """Four walls looking in and a floor. `holes`: {'n': [(centre along the wall, width, sill, top)], ...} measured in plan numbers."""
    holes = holes or {}
    for k, a, b, look, base in (("n", (x0, z0), (x1, z0), "s", x0), ("s", (x0, z1), (x1, z1), "n", x0), ("w", (x0, z0), (x0, z1), "e", z0), ("e", (x1, z0), (x1, z1), "w", z0)):
        if k in skip:
            continue
        hs = [(c - w / 2 - base, c + w / 2 - base, s, t) for c, w, s, t in holes.get(k, [])]
        wall(B, "stone", a, b, y0, y1, look, ref=REF, holes=hs, step=step, off=base)
    if floor:
        slab(B, floor, x0, x1, z0, z1, y0)


def slab(B, tile, x0, x1, z0, z1, y, d=1.5, up=True, ref=None):
    nx, nz = max(1, math.ceil((x1 - x0) / d)), max(1, math.ceil((z1 - z0) / d))
    r = ref or (2.4 if tile == "paving" else 1.6)
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    if tile in ("paving", "stone"):                      # unbroken paving: cut on the tile's own edges
        cuts = lambda a, b: [a] + [k * r / 2 for k in range(math.floor(a / (r / 2)) + 1, math.ceil(b / (r / 2)))] + [b]      # noqa: E731
        xs, zs = cuts(x0, x1), cuts(z0, z1)
        for a, b in zip(xs, xs[1:]):
            for c, e in zip(zs, zs[1:]):
                if b - a < 1e-4 or e - c < 1e-4:
                    continue
                f = quad(B, tile, [(a, y, c), (b, y, c), (b, y, e), (a, y, e)], (0, 1 if up else -1, 0), ref=r)
                cu, cv = math.floor((a + b) / 2 / r), math.floor((c + e) / 2 / r)
                for l in f.loops:
                    l[B.uv].uv = (u0 + (l.vert.co.x / r - cu) * (u1 - u0), v0 + (-l.vert.co.y / r - cv) * (v1 - v0))
        return
    for i in range(nx):
        for j in range(nz):
            a, b, c, e = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
            quad(B, tile, [(a, y, c), (b, y, c), (b, y, e), (a, y, e)], (0, 1 if up else -1, 0), ref=r)


def beams(B, axis, x0, x1, z0, z1, y, n, s=0.24, h=0.28, joists=0, brace=True):
    """A flat timber ceiling at y on `n` great beams across `axis`."""
    slab(B, "planks", x0, x1, z0, z1, y, up=False, d=1.6)
    for i in range(n):
        t = (i + .5) / n
        if axis == "x":
            z = z0 + (z1 - z0) * t
            box(B, "beam", x0, x1, y - h, y, z - s / 2, z + s / 2, orient="long", ref=1.8)
            ends = [((x0, z), (1, 0)), ((x1, z), (-1, 0))]
        else:
            x = x0 + (x1 - x0) * t
            box(B, "beam", x - s / 2, x + s / 2, y - h, y, z0, z1, orient="long", ref=1.8)
            ends = [((x, z0), (0, 1)), ((x, z1), (0, -1))]
        for (ex_, ez), (dx, dz) in ends if brace else []:
            B.beam(P(ex_, y - h - .62, ez), P(ex_ + dx * .75, y - h + .02, ez + dz * .75), .16, .14, tile="beam", bevel=0)
            box(B, "stone", ex_ - .14, ex_ + .14, y - h - .85, y - h - .58, ez - .14, ez + .14, ref=2.4)
    for i in range(joists):
        t = (i + .5) / joists
        if axis == "x":
            x = x0 + (x1 - x0) * t
            box(B, "beam", x - .05, x + .05, y - .12, y, z0, z1, orient="long", ref=1.8)
        else:
            z = z0 + (z1 - z0) * t
            box(B, "beam", x0, x1, y - .12, y, z - .05, z + .05, orient="long", ref=1.8)


def window(B, G, x, y, z, look, w, h, deep=0.75, tile="sw7", glim=None, marks=None, seat=False):
    """A pointed window in a wall that looks `look`; its light is a pane in the room's glass node `G`. Give the wall a hole (w, sill y, top y + h)."""
    spring = y + h - w * 0.78
    with K.placed(B, Q.at(x, 0, z, look)):
        Q.opening(B, w, y, spring, y + h, deep, kind="pointed", rim=.16, splay=w * .12, ref=REF)
        k = 1 - .24
        for q in (-1, 1):
            pass
        B.box("stone", (0, deep - .06, y + (h * .5)), (.07, .08, h * .96), ref=2)
        for i in range(1, 4):
            B.box("sw1", (0, deep - .05, y + (spring - y) * i / 3), (w * k, .03, .03))
    with K.placed(G, Q.at(x, 0, z, look)):
        ps = [(w / 2 * k, y)] + [(a * k, b) for a, b in Q.arch_head(G, "stone", w, spring, "pointed")] + [(-w / 2 * k, y)]
        if tile == "stained":
            u0, v0, u1, v1 = bh.tile_uv_rect("stained")
            vs = [G.bm.verts.new((a, deep, b)) for a, b in ps]
            f = G.quad(vs, (0, -1, 0))
            for l in f.loops:
                l[G.uv].uv = (u0 + (l.vert.co.x / (w * k) + .5) * (u1 - u0), v0 + (l.vert.co.z - y) / h * (v1 - v0))
            f[G.kind] = bh.KIND["stained"]
        else:
            n = 4
            G.assign([G.quad([G.bm.verts.new((a, deep, b)) for a, b in ps], (0, -1, 0))], tile)
    if marks is not None and glim:
        marks.append((glim, tuple(P(x, 0, z) + Q.at(0, 0, 0, look).to_3x3() @ Vector((0, -.5, y + h * .5)))))


def arch(B, x, y, z, look, w, h, deep, back=None, rim=.2, trim="stone"):
    """A round-headed way through a wall; give the wall a hole (w, y, y + h)."""
    with K.placed(B, Q.at(x, 0, z, look)):
        Q.opening(B, w, y, y + h - w / 2, y + h, deep, kind="round", rim=rim, back=back, ref=REF, trim=trim)


def leaf(B, x, y, z, look, w, h, deep=.35, tile="red"):
    """A closed plank door in an arch, seen from inside the room."""
    with K.placed(B, Q.at(x, y, z, look)):
        s = h - w / 2
        pts = [(w / 2, 0)] + Q.arch_head(B, "stone", w, s) + [(-w / 2, 0)]
        B.assign([B.quad([B.bm.verts.new((a, deep, b)) for a, b in pts], (0, -1, 0))], tile, ref=1.8, orient="long_v")
        n = max(4, round(w / .24))
        for i in range(1, n):
            xx = -w / 2 + w * i / n
            top = s + math.sqrt(max(0, w * w / 4 - xx * xx))
            B.box("sw0", (xx, deep - .004, top / 2), (.016, .012, top - .02))
        for zf in (.2, .72):
            B.box("sw1", (0, deep - .02, h * zf), (w * .94, .03, .08))
        oi.torus(B, "sw1", (w * .32, deep - .06, h * .45), (0, 1, 0), .08, .014, n=12, m=5)


def torch(B, marks, room, x, y, z, look):
    n = sum(1 for m, _ in marks if m.startswith("flame_" + room))
    M = Q.at(x, y, z, look)
    with K.placed(B, M):
        B.box("sw1", (0, -.02, -.05), (.10, .04, .34))
        B.beam((0, -.02, -.12), (0, -.24, -.02), .03, .03, tile="sw1", bevel=0)
        oi.torus(B, "sw1", (0, -.25, 0), (0, -.25, 1), .06, .012, n=10, m=4)
        C.frustum(B, "beam", (0, -.20, -.28), (0, -.30, .22), .028, .042, n=6, ref=.8)
        C.frustum(B, "sw0", (0, -.29, .18), (0, -.315, .32), .055, .065, n=7)
    marks.append((f"flame_{room}_{n}", tuple(M @ Vector((0, -.32, .36)))))


def candle(B, marks, room, x, y, z, h=.16, r=.022, dish=False):
    n = sum(1 for m, _ in marks if m.startswith("candle_" + room))
    C.frustum(B, "sw2", P(x, y, z), P(x, y + h, z), r, r * .92, n=6, caps=(False, True))
    if dish:
        C.frustum(B, "gold", P(x, y, z), P(x, y + .02, z), .06, .075, n=8, ref=.5)
    marks.append((f"candle_{room}_{n}", tuple(P(x, y + h + .045, z))))


def stick(B, marks, room, x, y, z, h=1.35):
    """A tall iron candle stand of three."""
    for i in range(3):
        a = 2 * math.pi * i / 3
        B.beam(P(x, y + .18, z), P(x + .22 * math.cos(a), y, z + .22 * math.sin(a)), .03, .03, tile="sw1", bevel=0)
    oi.rod(B, "sw1", P(x, y + .15, z), P(x, y + h, z), .016, n=6)
    B.box("sw1", P(x, y + h - .03, z), (.44, .03, .03))
    for i in (-1, 0, 1):
        C.frustum(B, "sw1", P(x + i * .2, y + h - .02, z), P(x + i * .2, y + h + .02, z), .05, .06, n=8)
        candle(B, marks, room, x + i * .2, y + h + .02, z, h=.14 + .04 * (i == 0))


def turned(B, x, y, z, h, r=.05, tile="wood"):
    with K.placed(B, Matrix.Translation(P(x, y, z))):
        K.round_wall(B, tile, (0, 0), [(r * 1.2, 0), (r * 1.2, h * .12), (r * .7, h * .18), (r * 1.1, h * .45), (r * .7, h * .75), (r * 1.2, h * .82), (r * 1.2, h)], n=8, ref=.8, dv=1, smooth=True)


def table(B, x0, x1, z0, z1, y, h=.78, tile="wood", legs=2, top=.07):
    n = max(2, round((z1 - z0) / .28))
    along_x = x1 - x0 > z1 - z0
    n = max(3, round((min(x1 - x0, z1 - z0)) / .28))
    for i in range(n):
        if along_x:
            a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
            box(B, tile, x0, x1, y + h - top, y + h, a + .004, b - .004, orient="long", ref=1.6)
        else:
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            box(B, tile, a + .004, b - .004, y + h - top, y + h, z0, z1, orient="long", ref=1.6)
    box(B, tile, x0 + .1, x1 - .1, y + h - top - .12, y + h - top, z0 + .1, z0 + .14, orient="long", ref=1.6)
    box(B, tile, x0 + .1, x1 - .1, y + h - top - .12, y + h - top, z1 - .14, z1 - .1, orient="long", ref=1.6)
    for i in range(legs):
        t = i / (legs - 1)
        for u, v in ((x0 + .14 + (x1 - x0 - .28) * t, z0 + .13), (x0 + .14 + (x1 - x0 - .28) * t, z1 - .13)):
            turned(B, u, y, v, h - top, .06, tile)


def bench(B, x0, x1, z0, z1, y=0, h=.46, tile="wood"):
    box(B, tile, x0, x1, y + h - .06, y + h, z0, z1, bevel=.01, orient="long", ref=1.6)
    along_x = x1 - x0 > z1 - z0
    for t in (.08, .92) if max(x1 - x0, z1 - z0) < 3.4 else (.04, .5, .96):
        if along_x:
            c = x0 + (x1 - x0) * t
            box(B, tile, c - .04, c + .04, y, y + h - .06, z0 + .04, z1 - .04, ref=1.6)
        else:
            c = z0 + (z1 - z0) * t
            box(B, tile, x0 + .04, x1 - .04, y, y + h - .06, c - .04, c + .04, ref=1.6)


SUITS = []                    # (room, spot, arm, matrix): every suit of armour is one of two meshes, drawn where each stands


def suit(marks, room, n, x, y, z, look, arm):
    M = Q.at(x, y, z, look)
    SUITS.append((room, n, arm, M))
    marks.append((f"spot_suit_{n}", tuple(P(x, y + 1.3, z))))


def armour(B, arm="halberd"):
    """A standing suit of plate on its stone foot, about 1.85 m."""
    M = Matrix.Identity(4)
    s = "steel"
    with K.placed(B, M):
        B.box("stone", (0, 0, .07), (.72, .62, .14), bevel=.02, ref=2.0)
        T = lambda px, py, pz: Matrix.Translation((px, py, pz + .14))                                          # noqa: E731
        for q in (-1, 1):
            C.sphere(B, s, (q * .12, -.06, .20), (.07, .15, .06), seg=8, rings=4)
            oi.lathe(B, s, T(q * .12, 0, .05), [(.055, 0), (.078, .18), (.066, .36), (.088, .43), (.07, .50), (.10, .74), (.09, .84)], n=8, dv=1)
            oi.lathe(B, s, Matrix.Translation((q * .25, 0, 1.52)) @ Matrix.Rotation(q * -.10 + math.pi, 4, "Y"), [(.04, -.06), (.085, .02), (.062, .24), (.076, .30), (.058, .36), (.068, .56), (.05, .62)], n=8, dv=1)
            C.sphere(B, s, (q * .25, 0, 1.52), (.125, .13, .11), seg=8, rings=5)
            C.sphere(B, s, (q * .32, -.03, .86), (.05, .065, .06), seg=6, rings=4)
        oi.lathe(B, s, T(0, 0, .78), [(.19, 0), (.205, .06), (.165, .20), (.205, .42), (.20, .56), (.13, .68), (.07, .72)], n=12, dv=1)
        C.frustum(B, "cloth", (0, 0, 1.12), (0, 0, .74), .18, .235, n=12, caps=(False, False), ref=.8)
        oi.lathe(B, s, T(0, 0, 1.46), [(.075, 0), (.10, .05), (.125, .15), (.12, .24), (.07, .32), (.0, .35)], n=12, dv=1)
        C.frustum(B, s, (0, -.05, 1.70), (0, -.21, 1.665), .10, .006, n=8, smooth=True)
        B.box("sw4", (0, -.112, 1.755), (.15, .05, .018))
        C.sphere(B, "sw6", (0, .05, 2.02), (.03, .13, .09), seg=6, rings=4)
        if arm == "halberd":
            oi.rod(B, "wood", (.40, -.10, .02), (.40, -.10, 2.35), .018, n=6)
            C.frustum(B, s, (.40, -.10, 2.33), (.40, -.10, 2.70), .03, .003, n=4)
            f = [(.40, 2.12), (.62, 2.02), (.66, 2.20), (.62, 2.38), (.40, 2.30)]
            for sg in (-1, 1):
                B.assign([B.quad([B.bm.verts.new((a, -.10 + sg * .008, b)) for a, b in f], (0, sg, 0))], s)
        else:
            B.box(s, (0, -.26, .62), (.055, .014, .92))
            B.box("gold", (0, -.26, 1.10), (.30, .03, .04))
            oi.rod(B, "beam", (0, -.26, 1.10), (0, -.26, 1.30), .016, n=6)
            oi.ball(B, "gold", (0, -.26, 1.32), .03, seg=6, rings=4)


def banner(B, x, y, z, look, w=1.3, h=3.0, tile="banner"):
    """A hanging cloth, `y` its top."""
    with K.placed(B, Q.at(x, y, z, look)):
        oi.rod(B, "wood", (-w / 2 - .12, -.08, 0), (w / 2 + .12, -.08, 0), .025, n=6)
        for q in (-1, 1):
            oi.ball(B, "gold", (q * (w / 2 + .14), -.08, 0), .045, seg=6, rings=4)
        n = 4
        wave = lambda t: -.07 - .035 * math.sin(t * 9)                                                          # noqa: E731
        for i in range(n):
            a, b = i / n, (i + 1) / n
            oi.pic(B, tile, [(-w / 2, wave(b), -h * b), (w / 2, wave(b), -h * b), (w / 2, wave(a), -h * a), (-w / 2, wave(a), -h * a)], (0, -1, 0), box=(0, 1 - b, 1, 1 - a))
        if tile == "banner":
            for q in (-1, 1):
                B.assign([B.quad([B.bm.verts.new(p) for p in ((q * w / 2, wave(1), -h), (0, wave(1), -h), (q * w / 2, wave(1), -h - .45))], (0, -1, 0))], "cloth", ref=.8)


def fireplace(B, marks, room, x, y, z, look, w=2.2, h=1.45, top=5.0, logs=True, hood=True, foot=.92):
    """A great stone chimney-piece standing out .8 m from the wall."""
    M = Q.at(x, y, z, look)
    n = sum(1 for m, _ in marks if m.startswith("flame_" + room))
    with K.placed(B, M):
        B.box("stone", (0, -.55, .08), (w + 1.0, 1.35, .16), bevel=.02, ref=2.4)
        for q in (-1, 1):
            B.box("stone", (q * (w / 2 + .2), -.36, h / 2 + .1), (.40, .72, h), ref=2.4, bevel=.02, orient="long_v")
            B.box("stone", (q * (w / 2 + .2), -.44, h - .12), (.48, .92, .30), ref=2.4, bevel=.03)
        B.box("stone", (0, -.44, h + .22), (w + 1.0, .96, .36), bevel=.03, ref=2.4)
        B.box("stone", (0, -.48, h + .45), (w + 1.2, 1.10, .12), bevel=.03, ref=2.4)
        B.box("sw0", (0, -.02, h / 2 + .1), (w, .02, h))
        B.box("sw0", (0, -.35, h + .03), (w, .7, .02))
        if hood:
            for a, b in (((w / 2 + .45, foot), (.55, .42)),):
                (wa, da), (wb, db) = a, b
                y0, y1 = h + .5, top - y
                q = [((-wa, -da), (wa, -da), (wb, -db), (-wb, -db), (0, -1, 0)), ((wa, -da), (wa, 0), (wb, 0), (wb, -db), (1, 0, 0)), ((-wa, 0), (-wa, -da), (-wb, -db), (-wb, 0), (-1, 0, 0))]
                m = 3
                for p0, p1, p2, p3, wnt in q:
                    for i in range(m):
                        s, t = i / m, (i + 1) / m
                        L = lambda e, f, k: (e[0] + (f[0] - e[0]) * k, e[1] + (f[1] - e[1]) * k, y0 + (y1 - y0) * k)      # noqa: E731
                        B.assign([B.quad([B.bm.verts.new(v) for v in (L(p0, p3, s), L(p1, p2, s), L(p1, p2, t), L(p0, p3, t))], wnt)], "stone", ref=REF)
        for q in (-1, 1):
            B.beam((q * w * .3, -.62, .16), (q * w * .3, -.12, .16), .04, .04, tile="sw1", bevel=0)
            oi.rod(B, "sw1", (q * w * .3, -.64, .16), (q * w * .3, -.64, .52), .02, n=6)
            oi.ball(B, "gold", (q * w * .3, -.64, .55), .04, seg=6, rings=4)
        for i, (a, b, c, d) in enumerate(((-.5, -.42, .5, -.36), (-.42, -.2, .55, -.26), (-.45, -.30, .3, -.34))):
            C.frustum(B, "beam", (a * w * .75, b, .27 + .13 * (i == 2)), (c * w * .75, d, .27 + .13 * (i == 2)), .08, .075, n=7, ref=.8, smooth=True)
        B.box("sw5", (0, -.32, .18), (w * .55, .32, .03))
    marks.append((f"flame_{room}_{n}", tuple(M @ Vector((0, -.32, .52)))))
    return M


def barrel(B, x, y, z, r=.3, h=.85):
    K.barrel(B, P(x, y, z), r, h, tile="wood")


def sack(B, x, y, z, s=1.0, tile="linen"):
    C.sphere(B, tile, P(x, y + .30 * s, z), (.27 * s, .24 * s, .34 * s), seg=9, rings=6, ref=.8)
    C.frustum(B, tile, P(x, y + .56 * s, z), P(x + .02, y + .72 * s, z), .10 * s, .16 * s, n=8, caps=(False, False), ref=.8)


def pot(B, x, y, z, s=1.0, tile="clay"):
    with K.placed(B, Matrix.Translation(P(x, y, z))):
        K.round_wall(B, tile, (0, 0), [(.10 * s, 0), (.20 * s, .16 * s), (.22 * s, .30 * s), (.13 * s, .44 * s), (.10 * s, .50 * s), (.14 * s, .55 * s)], n=10, ref=.6, dv=1)
        K.disc(B, "sw0", (0, 0), .11 * s, .52 * s, n=10)


def chest(B, x, y, z, look, w=1.1, d=.6, h=.42, lid=True, L=None):
    """An iron-bound chest; its rounded lid goes in `L` (a Builder of its own) when it moves."""
    M = Q.at(x, y, z, look)
    with K.placed(B, M):
        t = .05
        B.box("wood", (0, 0, .03), (w, d, .06), orient="long", ref=1.2)
        for s in (-1, 1):
            B.box("wood", (0, s * (d / 2 - t / 2), h / 2), (w, t, h), orient="long", ref=1.2)
            B.box("wood", (s * (w / 2 - t / 2), 0, h / 2), (t, d, h), orient="long", ref=1.2)
        for q in (-.38, 0, .38):
            B.box("sw1", (q * w, -d / 2 - .008, h / 2), (.07, .02, h))
        for s in (-1, 1):
            B.box("sw1", (s * (w / 2 + .006), 0, h / 2), (.02, .08, h))
        B.box("sw1", (0, -d / 2 - .012, .05), (w + .02, .02, .07))
        B.box("sw1", (0, -d / 2 - .012, h - .03), (w + .02, .02, .05))
        B.box("gold", (0, -d / 2 - .03, h - .10), (.13, .03, .16))
    X = L if L is not None else B
    with K.placed(X, M):
        n = 6
        pts = [(-d / 2 * math.cos(math.pi * i / n), h + .20 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for (ya, za), (yb, zb) in zip(pts, pts[1:]):
            mid = Vector((0, (ya + yb) / 2, (za + zb) / 2 - h + .02))
            for a, b, tl, o in ((-w / 2, w / 2, "wood", 0), *[(q * w - .035, q * w + .035, "sw1", .008) for q in (-.38, 0, .38)]):
                k = 1 + o / .2
                f = X.quad([X.bm.verts.new((u, v * k, h + (e - h) * k)) for u, v, e in ((a, ya, za), (b, ya, za), (b, yb, zb), (a, yb, zb))], mid)
                X.assign([f], tl, ref=1.2, orient="long")
                if L is not None and tl == "wood":
                    X.assign([X.quad([X.bm.verts.new((u, v * .92, h + (e - h) * .9)) for u, v, e in ((a, ya, za), (b, ya, za), (b, yb, zb), (a, yb, zb))], -mid)], tl, ref=1.2, orient="long")
        for s in (-1, 1):
            X.assign([X.quad([X.bm.verts.new((s * w / 2, a, b)) for a, b in pts], (s, 0, 0))], "wood", ref=1.2)
    return M


def cat(B, x, y, z, a=0.0, s=1.0, tile="fur", curled=False):
    M = Matrix.Translation(P(x, y, z)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Scale(s, 4)
    with K.placed(B, M):
        if curled:
            C.sphere(B, tile, (0, 0, .10), (.24, .19, .11), seg=12, rings=7, ref=.7)
            hx, hy, hz = .15, -.12, .13
            oi.torus(B, tile, (0, -.02, .05), (0, 0, 1), .21, .035, n=14, m=6)
        else:
            C.sphere(B, tile, (0, .05, .17), (.105, .15, .17), seg=10, rings=7, ref=.7)
            for q in (-1, 1):
                C.frustum(B, tile, (q * .05, -.09, 0), (q * .045, -.05, .20), .028, .035, n=6, ref=.7, smooth=True)
            hx, hy, hz = 0, -.06, .38
            pts = [(0, .18, .03), (.12, .24, .03), (.20, .16, .04), (.22, .04, .04)]
            for p, q in zip(pts, pts[1:]):
                C.frustum(B, tile, p, q, .024, .024, n=6, ref=.7, smooth=True)
        C.sphere(B, tile, (hx, hy, hz), (.085, .08, .075), seg=10, rings=7, ref=.7)
        C.sphere(B, "linen", (hx, hy - .065, hz - .02), (.035, .03, .025), seg=6, rings=4)
        for q in (-1, 1):
            C.frustum(B, tile, (hx + q * .048, hy, hz + .045), (hx + q * .058, hy, hz + .12), .032, .002, n=4, ref=.7)
            if not curled:
                oi.ball(B, "sw5", (hx + q * .032, hy - .072, hz + .012), .012, seg=6, rings=4)


# ------------------------------------------------------------------ the rooms
def hall(B, G, marks, parts):
    x0, x1, z0, z1 = -11.3, 11.3, -15.7, -6.7
    back, front = (-9, -3, 3, 9), (-7, -2.4, 2.4, 7)
    eaves, ridge, mid = 9.0, 14.5, (z0 + z1) / 2
    hw = (z1 - z0) / 2
    k = (ridge - eaves) / hw
    shell(B, x0, x1, z0, z1, 0, eaves, {"n": [(x, 1.5, 2.6, 6.4) for x in back], "s": [(x, 1.2, 4.5, 7.3) for x in front] + [(0, 2.0, 0, 3.0), (-10.3, 1.2, 4.4, 6.7), (10.3, 1.2, 4.4, 6.7)]})
    for x, look in ((x0, "e"), (x1, "w")):
        wall(B, "stone", (x, z0), (x, z1), eaves, eaves, look, ref=REF, roof=(eaves, ridge), off=z0)
    for x in back:
        window(B, G, x, 2.6, z0, "s", 1.5, 3.8, glim=f"glim_hall_{back.index(x)}" if abs(x) < 4 else None, marks=marks, deep=1.0)
    for x in front:
        window(B, G, x, 4.5, z1, "n", 1.2, 2.8, deep=.6)
    arch(B, 0, 0, z1, "n", 2.0, 3.0, .7, rim=.3)
    leaf(B, 0, 0, z1, "n", 2.0, 3.0)
    for x in (-10.3, 10.3):
        arch(B, x, 4.4, z1, "n", 1.2, 2.3, .7, rim=.2)
    # the roof: boards on rafters, over trusses
    n = 7
    for s in (-1, 1):
        for i in range(n * 2):
            xa, xb = x0 + (x1 - x0) * i / (n * 2), x0 + (x1 - x0) * (i + 1) / (n * 2)
            for j in range(3):
                a, b = j / 3, (j + 1) / 3
                quad(B, "beam", [(xa, eaves + (ridge - eaves) * a, mid + s * hw * (1 - a)), (xb, eaves + (ridge - eaves) * a, mid + s * hw * (1 - a)), (xb, eaves + (ridge - eaves) * b, mid + s * hw * (1 - b)), (xa, eaves + (ridge - eaves) * b, mid + s * hw * (1 - b))], (0, -1, -s * .8), ref=1.7)
        for i in range(n * 3 + 1):                                          # common rafters
            x = x0 + .06 + (x1 - x0 - .12) * i / (n * 3)
            B.beam(P(x, eaves - .02, mid + s * hw), P(x, ridge - .1, mid), .12, .09, tile="beam", bevel=0)
        for t in (.36, .70):
            box(B, "beam", x0, x1, eaves + (ridge - eaves) * t - .30, eaves + (ridge - eaves) * t - .08, mid + s * hw * (1 - t) - .1, mid + s * hw * (1 - t) + .1, orient="long", ref=1.8)
        box(B, "beam", x0, x1, eaves - .14, eaves + .10, mid + s * (hw - .12) - .12, mid + s * (hw - .12) + .12, orient="long", ref=1.8)
    for i in range(1, 6):
        x = x0 + (x1 - x0) * i / 6
        box(B, "beam", x - .15, x + .15, 8.15, 8.5, z0, z1, orient="long", ref=2.0)
        for s in (-1, 1):
            B.beam(P(x, 8.4, mid + s * (hw - .1)), P(x, ridge - .25, mid), .26, .22, tile="beam", bevel=0)
            C.curved_brace(B, P(x, 6.5, mid + s * (hw - .12)), P(x, 8.2, mid + s * (hw - 1.7)), P(0, 0, 0) - P(0, 1, s) * 1.0, .28, .2, .2, tile="beam", n=4) if False else B.beam(P(x, 6.5, mid + s * (hw - .12)), P(x, 8.2, mid + s * (hw - 1.7)), .22, .2, tile="beam", bevel=0)
            B.beam(P(x, 8.45, mid + s * .2), P(x, 11.4, mid + s * 2.35), .16, .16, tile="beam", bevel=0)
            box(B, "stone", x - .2, x + .2, 6.1, 6.55, mid + s * (hw - .16) - .2, mid + s * (hw - .16) + .2, bevel=.04, ref=2.4)
        box(B, "beam", x - .12, x + .12, 8.4, ridge - .2, mid - .12, mid + .12, orient="long", ref=1.8)
    # a stair along each end, and the landing it climbs to
    for s in (-1, 1):
        lo, hi = sorted((s * 9.3, s * 11.3))
        Q.stair(B, "stone", "z", -14.5, -8.5, lo, hi, 0, 4.4, 22, ref=2.4)
        slab(B, "paving", lo, hi, -8.5, z1, 4.4)
        look = "e" if s < 0 else "w"
        for i in range(11):                                                 # the wall under it, stepped to the parapet's slope
            za, zb = -14.5 + 6 * i / 11, -14.5 + 6 * (i + 1) / 11
            ya, yb = .95 + 4.4 * i / 11, .95 + 4.4 * (i + 1) / 11
            for xx, w in ((s * 9.3, -s), (s * 9.5, s)):
                quad(B, "stone", [(xx, 0, za), (xx, 0, zb), (xx, yb / 2, zb), (xx, ya / 2, za)], (w, 0, 0), ref=REF)
                quad(B, "stone", [(xx, ya / 2, za), (xx, yb / 2, zb), (xx, yb, zb), (xx, ya, za)], (w, 0, 0), ref=REF)
            quad(B, "stone", [(s * 9.25, ya + .06, za), (s * 9.55, ya + .06, za), (s * 9.55, yb + .06, zb), (s * 9.25, yb + .06, zb)], (0, 1, -.7), ref=REF)
            for xx, w in ((s * 9.25, -s), (s * 9.55, s)):
                quad(B, "stone", [(xx, ya - .1, za), (xx, yb - .1, zb), (xx, yb + .06, zb), (xx, ya + .06, za)], (w, 0, 0), ref=REF)
        wall(B, "stone", (s * 9.3, -8.5), (s * 9.3, z1), 0, 5.35, look, ref=REF)
        wall(B, "stone", (s * 9.5, -8.5), (s * 9.5, z1), 4.4, 5.35, "w" if s < 0 else "e", ref=REF)
        box(B, "stone", *sorted((s * 9.22, s * 9.58)), 5.35, 5.5, -8.5, z1, bevel=.02, ref=2.4)
        box(B, "stone", *sorted((s * 9.2, s * 9.6)), 0, 1.25, -14.75, -14.45, bevel=.03, ref=2.4)
        oi.ball(B, "stone", P(s * 9.4, 1.38, -14.6), .17, seg=10, rings=7)
    # the lord's chair on its dais, under the crow
    box(B, "stone", 6.7, 9.3, 0, .16, -13.1, -9.3, bevel=.02, ref=2.4)
    box(B, "stone", 7.1, 9.3, .16, .32, -12.7, -9.7, bevel=.02, ref=2.4)
    with K.placed(B, Q.at(8.45, .32, -11.2, "w")):
        for q in (-1, 1):
            for yy, h in ((-.34, .66), (.30, 2.25)):
                B.box("wood", (q * .42, yy, h / 2), (.10, .10, h), orient="long_v", ref=1.2)
            B.box("wood", (q * .42, -.03, .68), (.12, .78, .07), orient="long", ref=1.2)
            oi.ball(B, "gold", (q * .42, .30, 2.31), .07, seg=8, rings=5)
            oi.ball(B, "gold", (q * .42, -.40, .73), .06, seg=8, rings=5)
        B.box("wood", (0, -.02, .42), (.84, .70, .08), orient="long", ref=1.2)
        B.box("cloth", (0, -.04, .49), (.72, .60, .08), bevel=.02, ref=.8)
        B.box("wood", (0, .31, 1.25), (.78, .06, 1.75), orient="long_v", ref=1.2)
        oi.pic(B, "banner", [(-.30, .265, .60), (.30, .265, .60), (.30, .265, 1.75), (-.30, .265, 1.75)], (0, -1, 0), box=(.06, .06, .94, .94))
        B.assign([B.quad([B.bm.verts.new(p) for p in ((-.46, .28, 2.05), (.46, .28, 2.05), (0, .28, 2.62))], (0, -1, 0))], "gold", ref=.8)
        B.box("wood", (0, .31, 2.10), (.98, .10, .10), ref=1.2)
    for z in (-12.45, -9.95):                                               # a red cloth behind it, on a frame with a little roof
        box(B, "wood", 9.08, 9.2, .32, 3.75, z - .06, z + .06, orient="long_v", ref=1.2)
        oi.ball(B, "gold", P(9.14, 3.83, z), .09, seg=8, rings=5)
        B.beam(P(9.14, 3.1, z), P(8.3, 3.62, z), .07, .07, bevel=0)
    box(B, "cloth", 8.0, 9.2, 3.60, 3.68, -12.5, -9.9, ref=1.2)
    for a, b, c, d in ((7.98, 8.02, -12.5, -9.9), (8.0, 9.1, -12.52, -12.48), (8.0, 9.1, -9.92, -9.88)):
        box(B, "cloth", a, b, 3.36, 3.68, c, d, ref=.8)
    n = 10
    for i in range(n):                                                      # hung in folds
        za, zb = -12.4 + 2.4 * i / n, -12.4 + 2.4 * (i + 1) / n
        xa, xb = 9.05 - .07 * (i % 2), 9.05 - .07 * ((i + 1) % 2)
        quad(B, "cloth", [(xa, .34, za), (xb, .34, zb), (xb, 3.6, zb), (xa, 3.6, za)], (-1, 0, 0), ref=1.2)
    marks.append(("spot_chair", tuple(P(8.0, 1.2, -11.2))))
    for x in (-6, 0, 6):
        banner(B, x, 7.0, z0, "s", 1.35, 3.1)
    banner(B, x0, 8.2, -11.2, "e", 3.0, 2.7, "tapestry")
    banner(B, x1, 8.2, -11.2, "w", 3.0, 2.7, "tapestry")
    # the long table, laid
    table(B, -6, 5, -11.85, -10.55, 0, legs=5)
    bench(B, -5.8, 4.8, -12.75, -12.4)
    bench(B, -5.8, 4.8, -10.0, -9.65)
    for i in range(8):
        for s in (-1, 1):
            x, z = -5.3 + 1.37 * i, -11.2 + s * .43
            C.frustum(B, "steel", P(x, .78, z), P(x, .80, z), .13, .16, n=10, ref=.5)
            C.frustum(B, "steel", P(x + .26, .78, z - s * .1), P(x + .26, .92, z - s * .1), .035, .05, n=7, ref=.5)
    for i, x in enumerate((-4.4, -1.6, 1.1, 3.8)):
        for q in (-1, 0, 1):
            candle(B, marks, "hall", x + q * .13, .84, -11.2, h=.24 + .06 * (q == 0))
        box(B, "gold", x - .2, x + .2, .78, .84, -11.25, -11.15, ref=.6)
    for x in (-3, -.2, 2.5):
        C.frustum(B, "wood", P(x, .78, -11.2), P(x, .85, -11.2), .16, .24, n=10, ref=.8)
        for j in range(4):
            C.sphere(B, "bread", P(x + .11 * math.cos(j * 1.6), .90, -11.2 + .11 * math.sin(j * 1.6)), (.10, .075, .06), seg=8, rings=5, ref=.5)
    for x in (-8, -7.2):
        pass
    fireplace(B, marks, "hall", 4.7, 0, z1, "n", w=2.2, h=1.5, top=8.9)
    marks.append(("spot_hearth", tuple(P(4.7, 1.0, z1 - .9))))
    for i, (x, z, look) in enumerate(((-1.9, -7.12, "n"), (1.9, -7.12, "n"), (-6, -15.28, "s"), (6, -15.28, "s"))):
        suit(marks, "hall", i, x, 0, z, look, "halberd" if i < 2 else "sword")
    for x, z, look in ((-6.2, z1, "n"), (9.25, -8.0, "w"), (-9.25, -8.0, "e"), (0, z0, "s")):
        if (x, look) != (0, "s"):
            torch(B, marks, "hall", x, 2.5, z, look)
    for x in (-4.6, 3.4):                                                   # two iron rings of candles hung from the beams
        oi.torus(B, "sw1", P(x, 5.0, -11.2), (0, 0, 1), .85, .035, n=20, m=5)
        for i in range(4):
            a = math.pi / 2 * i
            oi.rod(B, "sw1", P(x + .85 * math.cos(a), 5.0, -11.2 + .85 * math.sin(a)), P(x, 6.0, -11.2), .012, n=4)
        oi.rod(B, "sw1", P(x, 6.0, -11.2), P(x, 8.2, -11.2), .015, n=4)
        for i in range(8):
            a = math.pi / 4 * (i + .5)
            candle(B, marks, "hall", x + .85 * math.cos(a), 5.03, -11.2 + .85 * math.sin(a), h=.15, r=.028)
    chest(B, -8.2, 0, -7.25, "n", 1.3, .65, .5)
    marks.append(("spot_hall_chest", tuple(P(-8.2, .6, -7.4))))
    oi.pic(B, "rug", [tuple(P(5.0, .012, -9.0)), tuple(P(5.0, .012, -13.4)), tuple(P(6.6, .012, -13.4)), tuple(P(6.6, .012, -9.0))], (0, 0, 1))


def shelves(B, x, y, z, look, w, h=3.1, d=.36, rows=8):
    """A bookcase against a wall, `w` wide, centred at x or z."""
    with K.placed(B, Q.at(x, y, z, look)):
        B.box("beam", (0, -d / 2, .06), (w, d, .12), orient="long", ref=1.6)
        B.box("beam", (0, -d / 2 - .02, h + .05), (w + .06, d + .08, .12), orient="long", ref=1.6)
        for q in (-1, 1):
            B.box("beam", (q * (w / 2 - .03), -d / 2, h / 2), (.06, d, h), orient="long_v", ref=1.6)
        n = max(1, round(w / 1.15))
        gap = (h - .12) / rows
        for r in range(rows):
            zz = .12 + gap * r
            B.box("beam", (0, -d / 2, zz + .015), (w - .1, d - .02, .03), orient="long", ref=1.6)
            q = (r * 3 + int(abs(x * 7 + z * 5))) % 4
            for i in range(n):
                a, b = -w / 2 + .06 + (w - .12) * i / n, -w / 2 + .06 + (w - .12) * (i + 1) / n
                q2 = (q + i * 2) % 4
                oi.pic(B, "books", [(a, -d + .07, zz + .03), (b, -d + .07, zz + .03), (b, -d + .07, zz + gap), (a, -d + .07, zz + gap)], (0, -1, 0), box=(0, q2 / 4 + .004, 1, (q2 + 1) / 4 - .004))


def library(B, G, marks, parts):
    x0, x1, z0, z1, y = -15.3, -8.7, -5.3, 6.3, 4.4
    shell(B, x0, x1, z0, z1, y, 8.3, {"n": [(-10.3, 1.2, y, y + 2.3)], "w": [(1.5, 1.2, y, y + 2.3)], "e": [(-3, 1.0, 5.4, 7.4), (4.4, 1.0, 5.4, 7.4)], "s": [(-12, 1.3, 5.4, 7.8)]}, floor="planks")
    arch(B, -10.3, y, z0, "s", 1.2, 2.3, .7)
    arch(B, x0, y, 1.5, "e", 1.2, 2.3, 1.15, rim=0)
    window(B, G, x1, 5.4, -3, "w", 1.0, 2.0, glim="glim_library_0", marks=marks)
    window(B, G, x1, 5.4, 4.4, "w", 1.0, 2.0)
    window(B, G, -12, 5.4, z1, "n", 1.3, 2.4, glim="glim_library_1", marks=marks)
    beams(B, "x", x0, x1, z0, z1, 8.3, 4, joists=7)
    for z, w in ((-4.0, 2.3), (-1.85, 1.9), (0.0, 1.7), (3.2, 2.1), (5.25, 1.9)):
        shelves(B, x0, y, z, "e", w)
    for x, w in ((-14.0, 1.8), (-12.3, 1.5)):
        shelves(B, x, y, z0, "s", w)
    shelves(B, -14.1, y, z1, "n", 2.0)
    shelves(B, x1, y, .7, "w", 2.6)
    shelves(B, x1, y, -4.6, "w", 1.1)
    S = C.Builder()                                                         # the case that is a door, hung on its north side
    shelves(S, x0, y, 1.5, "e", 1.30)
    parts["bookcase"] = (S, tuple(P(x0 + .02, y, .86)))
    marks.append(("spot_bookcase", tuple(P(x0 + .4, y + 1.4, 1.5))))
    oi.pic(B, "rug", [tuple(P(-14.0, y + .012, 4.2)), tuple(P(-10.0, y + .012, 4.2)), tuple(P(-10.0, y + .012, -.6)), tuple(P(-14.0, y + .012, -.6))], (0, 0, 1))
    # the reading desk: the crow's book, a globe, a quill and a candle
    table(B, -12.7, -10.9, 1.3, 2.3, y, h=.80)
    with K.placed(B, Matrix.Translation(P(-12.15, y + .83, 1.8)) @ Matrix.Rotation(math.radians(90), 4, "Z")):
        for s in (-1, 1):
            B.box("cloth", (s * .19, 0, 0), (.38, .5, .03), rotm=Matrix.Rotation(s * -.12, 3, "Y"), ref=.8)
            oi.pic(B, "book", [(min(0, s * .36), -.23, .03 + (.0 if s > 0 else .045)), (max(0, s * .36), -.23, .03 + (.045 if s > 0 else 0)), (max(0, s * .36), .23, .03 + (.045 if s > 0 else 0)), (min(0, s * .36), .23, .03 + (0 if s > 0 else .045))][::1], (0, 0, 1), box=((0, 0, .5, 1) if s < 0 else (.5, 0, 1, 1)))
    marks.append(("spot_book", tuple(P(-12.15, y + .95, 1.8))))
    candle(B, marks, "library", -11.5, y + .82, 2.1, h=.18, dish=True)
    candle(B, marks, "library", -12.5, y + .82, 2.15, h=.12, dish=True)
    gx, gy, gz = -11.25, y + .80, 1.65
    C.frustum(B, "gold", P(gx, gy, gz), P(gx, gy + .03, gz), .11, .09, n=10, ref=.5)
    oi.rod(B, "gold", P(gx, gy, gz), P(gx, gy + .14, gz), .018, n=6)
    globe(B, P(gx, gy + .32, gz), .17)
    oi.torus(B, "gold", P(gx, gy + .32, gz), P(1, .4, 0), .20, .012, n=20, m=5)
    C.frustum(B, "sw4", P(-11.75, y + .80, 1.45), P(-11.75, y + .87, 1.45), .035, .025, n=8)
    B.beam(P(-11.75, y + .85, 1.45), P(-11.66, y + 1.10, 1.40), .035, .004, tile="linen", bevel=0)
    chair(B, -11.8, y, 2.85, "n")
    chair(B, -9.8, y, -1.2, "s")
    # a second globe on the floor, a ladder, a trunk and piles of books
    for i in range(3):
        a = 2 * math.pi * i / 3
        B.beam(P(-9.7, y + .5, 2.5), P(-9.7 + .3 * math.cos(a), y, 2.5 + .3 * math.sin(a)), .05, .05, bevel=0)
    globe(B, P(-9.7, y + .82, 2.5), .36, n=16, m=10)
    oi.torus(B, "wood", P(-9.7, y + .82, 2.5), (0, 0, 1), .43, .035, n=20, m=5)
    for q in (-1, 1):
        B.beam(P(-14.45, y, -1.85 + q * .24), P(-14.96, y + 3.0, -1.85 + q * .2), .07, .05, bevel=0)
    for i in range(8):
        t = (i + .7) / 8.6
        B.beam(P(-14.45 - .51 * t, y + 3 * t, -2.08), P(-14.45 - .51 * t, y + 3 * t, -1.62), .04, .04, bevel=0)
    for x, z, n in ((-13.6, -3.9, 5), (-9.4, 5.5, 4), (-10.4, 1.4, 3)):
        for i in range(n):
            a = rng.uniform(-.4, .4)
            B.box(("cloth", "wood", "beam", "clay")[(i + n) % 4], P(x, y + .03 + .06 * i, z), (.34, .24, .055), rotm=Matrix.Rotation(a, 3, "Z"), ref=.8)
    chest(B, -9.3, y, -.95 + 1.0, "w", .1, .1, .1) if False else None
    stick(B, marks, "library", -13.9, y, 4.9)
    torch(B, marks, "library", x1, y + 2.0, 2.35, "w")
    torch(B, marks, "library", -11.35, y + 2.1, z0, "s") if False else None


def globe(B, c, r, n=16, m=10):
    u0, v0, u1, v1 = bh.tile_uv_rect("globe")
    ring = [[B.bm.verts.new(c + Vector((r * math.sin(math.pi * j / m) * math.cos(2 * math.pi * i / n), r * math.sin(math.pi * j / m) * math.sin(2 * math.pi * i / n), -r * math.cos(math.pi * j / m)))) for i in range(n)] for j in range(m + 1)]
    for j in range(m):
        for i in range(n):
            k = (i + 1) % n
            q = [(ring[j][i], i, j), (ring[j][k], i + 1, j), (ring[j + 1][k], i + 1, j + 1), (ring[j + 1][i], i, j + 1)]
            if j == 0:
                q = [q[0], q[2], q[3]]
            elif j == m - 1:
                q = [q[0], q[1], q[2]]
            at = {v: (a, b) for v, a, b in q}
            f = B.quad([v for v, _, _ in q], sum((v.co for v, _, _ in q), Vector()) / len(q) - c)
            f.smooth = True
            for l in f.loops:
                a, b = at[l.vert]
                l[B.uv].uv = (u0 + a / n * (u1 - u0), v0 + b / m * (v1 - v0))
            f[B.kind] = bh.KIND["globe"]


def chair(B, x, y, z, look):
    with K.placed(B, Q.at(x, y, z, look)):
        for q in (-1, 1):
            B.box("wood", (q * .21, -.19, .22), (.05, .05, .44), orient="long_v", ref=1.2)
            B.box("wood", (q * .21, .20, .52), (.05, .05, 1.04), orient="long_v", ref=1.2)
        B.box("wood", (0, 0, .45), (.48, .46, .05), ref=1.2)
        B.box("cloth", (0, -.01, .49), (.42, .40, .04), ref=.8)
        for h in (.72, .95):
            B.box("wood", (0, .20, h), (.40, .035, .12), orient="long", ref=1.2)


def chapel(B, G, marks, parts):
    x0, x1, z0, z1 = -15.3, -8.7, -5.3, 6.3
    top = 3.0
    shell(B, x0, x1, z0, z1, 0, top, {"e": [(1.0, 1.4, 0, 2.5), (-3, 1.0, 1.2, 3.0), (4.4, 1.0, 1.2, 3.0)], "s": [(-12, 1.5, 1.3, 3.0)]}, floor=None)
    # the walls stop at the springing; a boarded pointed ceiling on four pairs of curved ribs goes up from there
    mid, hw, rise = -12, 3.3, 1.12
    n = 10
    cur = [(mid + hw * math.cos(math.pi * i / n), top + rise * math.sin(math.pi * i / n) ** .8) for i in range(n + 1)]
    m = 8
    for (u0, ya), (u1, yb) in zip(cur, cur[1:]):
        for j in range(m):
            za, zb = z0 + (z1 - z0) * j / m, z0 + (z1 - z0) * (j + 1) / m
            quad(B, "planks", [(u0, ya, za), (u0, ya, zb), (u1, yb, zb), (u1, yb, za)], (mid - (u0 + u1) / 2, -2, 0), ref=1.6)
        for z, s in ((z0, 1), (z1, -1)):
            ps = [(u0, top, z), (u1, top, z), (u1, yb, z), (u0, ya, z)]
            ps = [p for i, p in enumerate(ps) if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 1e-5 for q in ps[:i])]
            quad(B, "stone", ps, (0, 0, s), ref=REF)
        for k in range(5):
            z = z0 + .15 + (z1 - z0 - .3) * k / 4
            B.beam(P(u0, ya - .07, z), P(u1, yb - .07, z), .16, .18, tile="beam", bevel=0)
    for k in range(5):
        z = z0 + .15 + (z1 - z0 - .3) * k / 4
        for s in (-1, 1):
            B.beam(P(mid + s * hw, 2.2, z), P(mid + s * (hw - .5), 3.35, z), .16, .16, tile="beam", bevel=0)
            box(B, "stone", mid + s * (hw - .12) - .14, mid + s * (hw - .12) + .14, 1.9, 2.25, z - .15, z + .15, ref=2.4, bevel=.03)
    # the floor, with one flag that lifts: `slab`, and the hollow under it
    hx0, hx1, hz0, hz1 = -14.6, -13.7, 3.6, 4.4
    for a, b, c, d in ((x0, hx0, z0, z1), (hx1, x1, z0, z1), (hx0, hx1, z0, hz0), (hx0, hx1, hz1, z1)):
        slab(B, "paving", a, b, c, d, 0)
    for ps, w in (([(hx0, 0, hz0), (hx0, 0, hz1), (hx0, -.35, hz1), (hx0, -.35, hz0)], (1, 0, 0)), ([(hx1, 0, hz0), (hx1, 0, hz1), (hx1, -.35, hz1), (hx1, -.35, hz0)], (-1, 0, 0)),
                  ([(hx0, 0, hz0), (hx1, 0, hz0), (hx1, -.35, hz0), (hx0, -.35, hz0)], (0, 0, 1)), ([(hx0, 0, hz1), (hx1, 0, hz1), (hx1, -.35, hz1), (hx0, -.35, hz1)], (0, 0, -1)),
                  ([(hx0, -.35, hz0), (hx1, -.35, hz0), (hx1, -.35, hz1), (hx0, -.35, hz1)], (0, 1, 0))):
        quad(B, "stone", ps, w, ref=2.4)
    S = C.Builder()
    box(S, "stone", hx0 + .015, hx1 - .015, -.10, .015, hz0 + .015, hz1 - .015, bevel=.015, ref=3)
    parts["slab"] = (S, tuple(P(hx0 + .02, 0, (hz0 + hz1) / 2)))
    marks.append(("spot_stone_0", tuple(P((hx0 + hx1) / 2, .1, (hz0 + hz1) / 2))))
    for i, (x, z) in enumerate(((-14.4, -1.2), (-9.6, 3.9), (-12.0, -4.4)), 1):       # other flags that look as if they might
        box(B, "stone", x - .4, x + .4, -.02, .02 + .01 * i, z - .36, z + .36, bevel=.012, ref=3)
        marks.append((f"spot_stone_{i}", tuple(P(x, .1, z))))
    arch(B, x1, 0, 1.0, "w", 1.4, 2.5, .7, rim=.24)
    leaf(B, x1, 0, 1.0, "w", 1.4, 2.5)
    for z, h, g in ((-3, 1.8, "glim_chapel_0"), (4.4, 1.8, None)):
        window(B, G, x1, 1.2, z, "w", 1.0, h, tile="stained", glim=g, marks=marks)
    window(B, G, -12, 1.3, z1, "n", 1.5, 1.7, tile="stained", glim="glim_chapel_1", marks=marks)
    # the altar, up two steps
    box(B, "stone", -14.2, -9.8, 0, .14, 4.55, z1, bevel=.02, ref=2.4)
    box(B, "stone", -13.8, -10.2, .14, .28, 4.95, z1, bevel=.02, ref=2.4)
    box(B, "stone", -13.1, -10.9, .28, 1.18, 5.35, 6.05, bevel=.02, ref=2.4)
    box(B, "linen", -13.2, -10.8, 1.18, 1.21, 5.28, 6.08, ref=.9)
    quad(B, "linen", [(-13.2, 1.2, 5.275), (-10.8, 1.2, 5.275), (-10.8, .86, 5.265), (-13.2, .86, 5.265)], (0, 0, -1), ref=.9)
    quad(B, "gold", [(-13.2, .90, 5.262), (-10.8, .90, 5.262), (-10.8, .86, 5.262), (-13.2, .86, 5.262)], (0, 0, -1), ref=.9)
    for s in (-1, 1):
        C.frustum(B, "gold", P(-12 + s * .85, 1.21, 5.7), P(-12 + s * .85, 1.55, 5.7), .055, .02, n=8, ref=.5)
        candle(B, marks, "chapel", -12 + s * .85, 1.55, 5.7, h=.26, r=.026)
        stick(B, marks, "chapel", -12 + s * 2.4, 0 if s else 0, 4.95 - .1, h=1.45)
    marks.append(("spot_altar", tuple(P(-12, 1.3, 5.3))))
    # benches either side of the way
    for i in range(4):
        z = -2.9 + 1.55 * i
        for a, b in ((-14.3, -12.6), (-11.4, -9.7)):
            if not (i >= 2 and a > -12 and z > .2 and z < 1.8):
                bench(B, a, b, z - .17, z + .17)
    # the first lord, asleep in stone, with his crow at his feet
    box(B, "stone", -10.9, -9.9, 0, .72, -5.0, -3.0, bevel=.04, ref=2.4) if False else None
    box(B, "stone", -15.1, -14.3, 0, .62, -4.9, -2.7, bevel=.03, ref=2.4)
    box(B, "stone", -15.15, -14.22, .62, .74, -4.95, -2.65, bevel=.03, ref=2.4)
    for q in (-1, 1):
        C.sphere(B, "stone", P(-14.7 + q * .09, .80, -3.35), (.075, .52, .08), seg=8, rings=5, ref=2.4)
    C.sphere(B, "stone", P(-14.7, .84, -4.1), (.20, .42, .13), seg=10, rings=6, ref=2.4)
    C.sphere(B, "stone", P(-14.7, .86, -4.62), (.11, .13, .11), seg=10, rings=6, ref=2.4)
    box(B, "stone", -14.95, -14.45, .74, .82, -4.85, -4.45, bevel=.02, ref=2.4)
    B.beam(P(-14.7, .97, -4.2), P(-14.7, .92, -3.1), .02, .05, tile="stone", bevel=0)
    marks.append(("spot_tomb", tuple(P(-14.5, .9, -3.8))))
    R = C.Builder()                                                         # the bell's rope, by the wall
    oi.rod(R, "straw", P(-9.3, 3.7, -4.7), P(-9.3, 1.0, -4.7), .017, n=5)
    C.frustum(R, "cloth", P(-9.3, 1.75, -4.7), P(-9.3, 1.2, -4.7), .032, .032, n=6, ref=.6)
    C.sphere(R, "straw", P(-9.3, .97, -4.7), (.045, .045, .07), seg=6, rings=4)
    parts["bellrope"] = (R, tuple(P(-9.3, 3.7, -4.7)))
    marks.append(("spot_bell", tuple(P(-9.3, 1.4, -4.7))))
    banner(B, x0, 2.75, 1.9, "e", 1.8, 1.4, "tapestry")
    torch(B, marks, "chapel", x0, 1.95, -1.1, "e")
    torch(B, marks, "chapel", x1, 1.95, 2.6, "w")


def kitchen(B, G, marks, parts):
    x0, x1, z0, z1 = 8.7, 15.3, -5.3, 6.3
    shell(B, x0, x1, z0, z1, 0, 4.1, {"w": [(1.0, 1.4, 0, 2.5), (-3, 1.0, 1.5, 3.5), (4.4, 1.0, 1.5, 3.5)], "s": [(12, 1.2, 1.4, 3.6)]})
    arch(B, x0, 0, 1.0, "e", 1.4, 2.5, .7, rim=.24)
    leaf(B, x0, 0, 1.0, "e", 1.4, 2.5)
    window(B, G, x0, 1.5, -3, "e", 1.0, 2.0, glim="glim_kitchen_0", marks=marks)
    window(B, G, x0, 1.5, 4.4, "e", 1.0, 2.0)
    window(B, G, 12, 1.4, z1, "n", 1.2, 2.2, glim="glim_kitchen_1", marks=marks)
    beams(B, "x", x0, x1, z0, z1, 4.1, 4, joists=7)
    M = fireplace(B, marks, "kitchen", x1, 0, -1.1, "w", w=2.7, h=1.6, top=4.0, foot=.62)
    with K.placed(B, M):                                                    # a spit, a pot over the fire, copper on the shelf
        for q in (-1, 1):
            oi.rod(B, "sw1", (q * 1.0, -.72, .16), (q * 1.0, -.72, 1.0), .022, n=6)
        oi.rod(B, "sw1", (-1.15, -.72, .92), (1.2, -.72, .92), .016, n=6)
        C.sphere(B, "bread", (-.35, -.72, .92), (.30, .17, .17), seg=12, rings=7, ref=.7)
        for q in (-1, 1):
            C.sphere(B, "bread", (-.05, -.72 + q * .1, .84), (.14, .05, .05), seg=6, rings=4)
        oi.rod(B, "sw1", (.7, -.4, 1.6), (.7, -.4, 1.1), .012, n=5)
        oi.lathe(B, "sw1", Matrix.Translation((.7, -.4, .70)), [(0, 0), (.16, .04), (.21, .18), (.18, .32), (.2, .36)], n=12, dv=1)
        for i, (px, s) in enumerate(((-1.4, .8), (-.95, 1.0), (.1, .9), (.75, 1.25), (1.35, .8))):
            oi.lathe(B, "copper", Matrix.Translation((px, -.86, 2.11)), [(.10 * s, 0), (.13 * s, .05 * s), (.13 * s, .16 * s), (.145 * s, .18 * s)], n=12, dv=1)
            K.disc(B, "sw0", (px, -.86), .125 * s, 2.11 + .17 * s, n=12)
    marks.append(("spot_oven", tuple(P(x1 - 1.0, 1.0, -1.1))))
    # the cook's table
    table(B, 11.0, 13.4, 1.6, 2.9, 0, h=.86, top=.10)
    for x, z, a, b in ((11.45, 2.05, .19, .13), (11.8, 2.5, .15, .11), (12.9, 2.55, .14, .14)):
        C.sphere(B, "bread", P(x, .92, z), (a, b, .10), seg=10, rings=6, ref=.6)
    box(B, "gold" if False else "straw", 12.2, 12.5, .87, 1.02, 2.0, 2.2, bevel=.01, ref=.8)
    C.frustum(B, "wood", P(12.9, .86, 1.95), P(12.9, .98, 1.95), .12, .20, n=12, ref=.8)
    for i in range(5):
        oi.ball(B, "sw6" if i % 2 else "sw3", P(12.9 + .09 * math.cos(i * 1.26), 1.02, 1.95 + .09 * math.sin(i * 1.26)), .055, seg=7, rings=5)
    C.frustum(B, "linen", P(11.35, .86, 2.7), P(11.35, .93, 2.7), .09, .14, n=10, ref=.5)
    B.box("steel", P(12.25, .875, 2.62), (.34, .05, .012), rotm=Matrix.Rotation(.4, 3, "Z"))
    marks.append(("spot_larder", tuple(P(12.2, 1.0, 1.9))))
    candle(B, marks, "kitchen", 13.15, .86, 2.75, dish=True)
    # copper pans on the wall, a shelf of jars, onions, herbs, sacks, barrels
    oi.rod(B, "sw1", P(9.6, 2.45, z0 + .12), P(12.9, 2.45, z0 + .12), .02, n=6)
    for i in range(5):
        x, r = 9.9 + .66 * i, .24 - .022 * i
        with K.placed(B, Q.at(x, 2.05 - r * .3, z0 + .08, "s")):
            oi.lathe(B, "copper", Matrix.Rotation(math.pi / 2, 4, "X"), [(0, .0), (r * .9, .0), (r, .10)], n=14, dv=1)
            B.beam((0, -.03, r * .8), (0, -.03, r + .30), .035, .015, tile="copper", bevel=0)
    box(B, "wood", 13.3, 15.2, 1.75, 1.81, z0, z0 + .3, orient="long", ref=1.2)
    for i in range(6):
        pot(B, 13.5 + .3 * i, 1.81, z0 + .15, .42 + .08 * (i % 3), tile=("clay", "linen", "clay", "steel", "clay", "linen")[i])
    box(B, "wood", 13.2, 15.2, 0, .9, z0, z0 + .55, ref=1.2)
    for k, x in enumerate((9.2, 10.55)):
        for i in range(7):
            C.sphere(B, "bread", P(x + .05 * math.cos(i * 2.3), 3.3 - .1 * i, z1 - .35 + .05 * math.sin(i * 2.3)), (.06, .06, .055), seg=6, rings=4, ref=.4)
    for i in range(4):
        C.frustum(B, "sw3", P(13.4 + .35 * i, 3.55, z1 - .2), P(13.4 + .35 * i, 3.1, z1 - .2), .03, .11, n=7)
    oi.rod(B, "wood", P(13.0, 3.58, z1 - .2), P(15.0, 3.58, z1 - .2), .02, n=5)
    for x, z in ((9.2, -4.8), (14.8, 5.7), (14.1, 5.85)):
        barrel(B, x, 0, z)
    for x, z, s in ((14.85, 4.9, 1.0), (14.4, 4.5, .85), (9.15, -3.95, .9), (15.0, 1.5, .9)):
        sack(B, x, 0, z, s)
    marks.append(("spot_sacks", tuple(P(14.6, .5, 4.8))))
    # the trap to the cellar, its lid thrown back
    tx, tz = 10.0, 4.6
    box(B, "sw0", tx - .5, tx + .5, -.02, .012, tz - .5, tz + .5)
    for a, b, c, d in ((-.62, -.5, -.62, .62), (.5, .62, -.62, .62), (-.5, .5, -.62, -.5), (-.5, .5, .5, .62)):
        box(B, "wood", tx + a, tx + b, 0, .05, tz + c, tz + d, orient="long", ref=1.2)
    for q in (-.2, .2):
        B.beam(P(tx + q, .02, tz + .3), P(tx + q, .75, tz + .47), .05, .05, bevel=0)
    B.box("planks", P(tx, .53, tz + .74), (1.1, .06, 1.05), rotm=Matrix.Rotation(math.radians(78), 3, "X"), ref=1.4)
    marks.append(("spot_trap_cellar", tuple(P(tx, .2, tz))))
    K_ = C.Builder()
    cat(K_, 14.2, .16, .75, a=-1.8, curled=True)
    parts["cat"] = (K_, tuple(P(14.2, .16, .75)))
    marks.append(("spot_cat", tuple(P(14.2, .4, .75))))
    torch(B, marks, "kitchen", x0, 1.95, 2.5, "e")


def armoury(B, G, marks, parts):
    x0, x1, z0, z1 = 8.6, 15.4, 9.6, 15.5
    ya, yb = 3.75, 6.2
    shell(B, x0, x1, z0, z1, 0, ya, {"w": [(12.5, 1.4, 0, 2.5)]})
    wall(B, "stone", (x1, z0), (x1, z1), ya, yb, "w", ref=REF, off=z0)
    for z, look in ((z0, "s"), (z1, "n")):
        s = 1 if look == "s" else -1
        for i in range(4):
            a, b = i / 4, (i + 1) / 4
            quad(B, "stone", [(x0 + (x1 - x0) * a, ya, z), (x0 + (x1 - x0) * b, ya, z), (x0 + (x1 - x0) * b, ya + (yb - ya) * b, z)] + ([(x0 + (x1 - x0) * a, ya + (yb - ya) * a, z)] if a else []), (0, 0, s), ref=REF)
    for i in range(4):
        for j in range(4):
            a, b, c, d = i / 4, (i + 1) / 4, z0 + (z1 - z0) * j / 4, z0 + (z1 - z0) * (j + 1) / 4
            quad(B, "planks", [(x0 + (x1 - x0) * a, ya + (yb - ya) * a, c), (x0 + (x1 - x0) * b, ya + (yb - ya) * b, c), (x0 + (x1 - x0) * b, ya + (yb - ya) * b, d), (x0 + (x1 - x0) * a, ya + (yb - ya) * a, d)], (.3, -1, 0), ref=1.7)
    for i in range(5):
        z = z0 + .3 + (z1 - z0 - .6) * i / 4
        B.beam(P(x0, ya - .1, z), P(x1, yb - .1, z), .2, .18, tile="beam", bevel=0)
    box(B, "beam", 11.9, 12.1, 4.55, 4.85, z0, z1, orient="long", ref=1.8)
    arch(B, x0, 0, 12.5, "e", 1.4, 2.5, .6, rim=.24)
    leaf(B, x0, 0, 12.5, "e", 1.4, 2.5)
    for i, (x, z, look) in enumerate(((9.3, 10.05, "s"), (15.0, 11.4, "w"), (9.3, 15.05, "n")), 4):
        suit(marks, "armoury", i, x, 0, z, look, "sword" if i == 5 else "halberd")
    # spears in a rack, shields and crossed swords over it
    box(B, "wood", 10.2, 14.4, .0, .12, z0 + .05, z0 + .55, orient="long", ref=1.4)
    for h in (.9, 1.6):
        box(B, "wood", 10.2, 14.4, h, h + .09, z0 + .12, z0 + .22, orient="long", ref=1.4)
    for x in (10.25, 14.35):
        box(B, "wood", x - .05, x + .05, 0, 1.75, z0 + .06, z0 + .24, orient="long_v", ref=1.4)
    for i in range(9):
        x = 10.6 + .43 * i
        oi.rod(B, "wood", P(x, .12, z0 + .42), P(x + .03, 2.35, z0 + .28), .017, n=5, caps=(False, False))
        C.frustum(B, "steel", P(x + .03, 2.32, z0 + .28), P(x + .035, 2.66, z0 + .27), .045, .002, n=4)
    for i, x in enumerate((10.7, 12.3, 13.9)):
        with K.placed(B, Q.at(x, 3.25, z0 + .02, "s")):
            pts = [(-.36, .42), (.36, .42), (.36, .02), (.24, -.30), (0, -.50), (-.24, -.30), (-.36, .02)]
            u0, v0, u1, v1 = bh.tile_uv_rect("banner")
            f = B.quad([B.bm.verts.new((a, -.10, b)) for a, b in pts], (0, -1, 0))
            for l in f.loops:
                l[B.uv].uv = (u0 + (.5 + l.vert.co.x * 1.2) * (u1 - u0), v0 + (.60 + l.vert.co.z * .8) * (v1 - v0))
            f[B.kind] = bh.KIND["banner"]
            for (a, b), (c, d) in zip(pts, pts[1:] + pts[:1]):
                B.beam((a, -.08, b), (c, -.08, d), .06, .05, tile="steel", bevel=0)
            for s in (-1, 1):
                pass
    # a bench with a sword on the grindstone, an anvil, arrows, chests
    table(B, 10.4, 12.6, 14.75, 15.4, 0, h=.82)
    B.box("steel", P(11.4, .86, 15.05), (1.0, .06, .015))
    B.box("gold", P(11.92, .86, 15.05), (.04, .24, .03))
    oi.rod(B, "beam", P(11.94, .86, 15.05), P(12.14, .86, 15.05), .016, n=6)
    C.frustum(B, "steel", P(10.75, .82, 15.0), P(10.75, .98, 15.0), .14, .12, n=10, ref=.5)
    C.sphere(B, "steel", P(10.75, .98, 15.0), (.12, .13, .12), seg=10, rings=6)
    C.frustum(B, "beam", P(13.1, 0, 12.6), P(13.1, .5, 12.6), .26, .24, n=10, ref=.8)
    box(B, "sw1", 12.9, 13.3, .5, .58, 12.5, 12.7)
    box(B, "sw1", 13.02, 13.18, .58, .68, 12.53, 12.67)
    box(B, "sw1", 12.82, 13.42, .68, .80, 12.5, 12.7, bevel=.02)
    C.frustum(B, "sw1", P(13.42, .74, 12.6), P(13.68, .77, 12.6), .06, .01, n=8)
    with K.placed(B, Matrix.Translation(P(10.4, .55, 13.4))):                # the grindstone in its frame
        C.frustum(B, "stone", (-.06, 0, .12), (.06, 0, .12), .34, .34, n=18, ref=2.4)
        for s in (-1, 1):
            B.box("wood", (s * .18, 0, -.2), (.07, .6, .09), ref=1.2)
            for q in (-1, 1):
                B.box("wood", (s * .18, q * .27, -.38), (.07, .07, .36), ref=1.2)
        oi.rod(B, "sw1", (-.3, 0, .12), (.3, 0, .12), .02, n=6)
    chest(B, 15.0, 0, 10.2, "w", 1.0, .55, .42) if False else chest(B, 12.4, 0, 10.55, "s", 1.0, .55, .42)
    marks.append(("spot_arms_chest", tuple(P(12.4, .5, 10.7))))
    for x, z in ((9.0, 13.9), (9.1, 11.0)):
        barrel(B, x, 0, z, .24, .7)
        for i in range(7):
            a = i * 2.4
            oi.rod(B, "wood", P(x + .06 * math.cos(a), .5, z + .06 * math.sin(a)), P(x + .14 * math.cos(a), 1.12, z + .14 * math.sin(a)), .007, n=4, caps=(False, False))
            C.frustum(B, "linen", P(x + .13 * math.cos(a), 1.0, z + .13 * math.sin(a)), P(x + .14 * math.cos(a), 1.12, z + .14 * math.sin(a)), .02, .024, n=4)
    # the iron grating over the dungeon's ladder
    tx, tz = 14.0, 14.0
    box(B, "sw0", tx - .5, tx + .5, -.02, .012, tz - .5, tz + .5)
    for a, b, c, d in ((-.64, -.5, -.64, .64), (.5, .64, -.64, .64), (-.5, .5, -.64, -.5), (-.5, .5, .5, .64)):
        box(B, "stone", tx + a, tx + b, 0, .06, tz + c, tz + d, ref=2.4)
    for i in range(5):
        for t in (0, 1):
            a = -.48 + .24 * i
            z = tz + a if t else tz
            ps = (P(tx + .62, .06 + .96 * (t and 0), tz), 0)
        B.beam(P(tx + .56, .08, tz - .48 + .24 * i), P(tx + .78, 1.04, tz - .48 + .24 * i), .03, .03, tile="sw1", bevel=0)
        B.beam(P(tx + .56 + .055 * i, .08 + .24 * i, tz - .5), P(tx + .56 + .055 * i, .08 + .24 * i, tz + .5), .03, .03, tile="sw1", bevel=0)
    for q in (-.2, .2):
        B.beam(P(tx - .3, .02, tz + q), P(tx - .44, .8, tz + q), .05, .05, bevel=0)
    marks.append(("spot_trap_dungeon", tuple(P(tx, .2, tz))))
    torch(B, marks, "armoury", x0, 1.95, 11.2, "e")
    torch(B, marks, "armoury", 13.6, 2.1, z1, "n")


def chamber(B, G, marks, parts):
    x0, x1, z0, z1, y = 8.7, 15.3, -5.3, 6.3, 4.4
    shell(B, x0, x1, z0, z1, y, 8.3, {"n": [(10.3, 1.2, y, y + 2.3)], "w": [(-3, 1.0, 5.4, 7.4), (4.4, 1.0, 5.4, 7.4)], "s": [(12, 1.3, 5.4, 7.8)], "e": [(3.5, 1.0, y, y + 2.1)]}, floor="planks")
    arch(B, 10.3, y, z0, "s", 1.2, 2.3, .7)
    arch(B, x1, y, 3.5, "w", 1.0, 2.1, .9, rim=.18)
    window(B, G, x0, 5.4, -3, "e", 1.0, 2.0, glim="glim_chamber_0", marks=marks)
    window(B, G, x0, 5.4, 4.4, "e", 1.0, 2.0)
    window(B, G, 12, 5.4, z1, "n", 1.3, 2.4, glim="glim_chamber_1", marks=marks)
    beams(B, "x", x0, x1, z0, z1, 8.3, 4, joists=7)
    fireplace(B, marks, "chamber", x1, y, -1.1, "w", w=1.7, h=1.2, top=8.2)
    # the great bed, its curtains tied back
    bx, bz = 10.0, 1.0                                                      # head against the west wall
    bx0, bx1, bz0, bz1 = x0 + .1, x0 + 2.35, .15, 2.05
    for x in (bx0 + .06, bx1 - .06):
        for z in (bz0 + .06, bz1 - .06):
            turned(B, x, y, z, 2.35, .055, "beam")
    box(B, "wood", bx0, bx1, y + .25, y + .42, bz0, bz1, orient="long", ref=1.2)
    box(B, "linen", bx0 + .08, bx1 - .08, y + .42, y + .60, bz0 + .06, bz1 - .06, bevel=.05, ref=1.2)
    box(B, "cloth", bx0 + .75, bx1 - .03, y + .46, y + .66, bz0 + .01, bz1 - .01, bevel=.06, ref=1.2)
    for z in (bz0 + .5, bz1 - .5):
        C.sphere(B, "linen", P(bx0 + .42, y + .68, z), (.20, .34, .10), seg=10, rings=6, ref=.8)
    box(B, "wood", bx0, bx0 + .06, y + .4, y + 1.7, bz0, bz1, ref=1.2)
    oi.pic(B, "banner", [tuple(P(bx0 + .068, y + .75, bz1 - .55)), tuple(P(bx0 + .068, y + .75, bz0 + .55)), tuple(P(bx0 + .068, y + 1.65, bz0 + .55)), tuple(P(bx0 + .068, y + 1.65, bz1 - .55))], tuple(D(1, 0, 0)), box=(.08, .2, .92, .85))
    box(B, "cloth", bx0 - .02, bx1 + .02, y + 2.32, y + 2.42, bz0 - .02, bz1 + .02, ref=1.2)
    for a, b, c, d in ((bx0, bx1, bz0 - .02, bz0 + .02), (bx0, bx1, bz1 - .02, bz1 + .02), (bx1 - .02, bx1 + .02, bz0, bz1)):
        box(B, "cloth", a, b, y + 2.08, y + 2.34, c, d, ref=.8)
    for x, z in ((bx1 - .06, bz0 + .06), (bx1 - .06, bz1 - .06), (bx0 + .1, bz0 + .06), (bx0 + .1, bz1 - .06)):
        for (a, r0), (b, r1) in (((2.3, .17), (1.1, .07)), ((1.1, .07), (.45, .13))):
            C.frustum(B, "cloth", P(x, y + a, z), P(x, y + b, z), r0, r1, n=8, caps=(False, False), ref=.9, smooth=True)
    marks.append(("spot_bed", tuple(P(bx1 - .2, y + .6, bz1))))
    oi.pic(B, "rug", [tuple(P(11.4, y + .012, 3.0)), tuple(P(14.0, y + .012, 3.0)), tuple(P(14.0, y + .012, -.6)), tuple(P(11.4, y + .012, -.6))], (0, 0, 1))
    chest(B, 11.55, y, 1.1, "e", 1.2, .55, .42)
    marks.append(("spot_lord_chest", tuple(P(11.8, y + .5, 1.1))))
    # a writing table under the window, two chairs by the fire
    table(B, 11.2, 13.0, 5.2, 6.0, y, h=.80)
    chair(B, 12.1, y, 4.75, "s")
    candle(B, marks, "chamber", 11.5, y + .8, 5.7, dish=True)
    with K.placed(B, Matrix.Translation(P(12.1, y + .81, 5.55))):
        oi.pic(B, "map", [(-.32, -.22, .004), (.32, -.22, .004), (.32, .22, .004), (-.32, .22, .004)], (0, 0, 1))
    chair(B, 13.3, y, -2.4, "s")
    chair(B, 13.3, y, .3, "n")
    for i, (x, z, look) in enumerate(((13.0, -4.85, "s"), (14.9, 5.3, "w")), 7):
        suit(marks, "chamber", i, x, y, z, look, "sword")
    banner(B, 14.4, y + 3.3, z0, "s", 1.1, 2.0)
    banner(B, x1, y + 2.62, 1.45, "w", 1.7, 1.75, "tapestry")
    box(B, "wood", 8.75, 9.35, y, y + 2.1, -4.95, -4.05, ref=1.4, bevel=.02)
    box(B, "beam", 8.7, 9.42, y + 2.1, y + 2.2, -5.0, -4.0, ref=1.4)
    box(B, "sw0", 9.352, 9.36, y + .1, y + 2.0, -4.506, -4.494)
    marks.append(("spot_wardrobe", tuple(P(9.4, y + 1.2, -4.5))))
    stick(B, marks, "chamber", 11.6, y, -.95)
    torch(B, marks, "chamber", x1, y + 1.95, 4.45, "w")


def cellar(B, G, marks, parts):
    x0, x1, z0, z1, y = 8.7, 15.3, -5.3, 6.3, -4
    sp = -2.7
    shell(B, x0, x1, z0, z1, y, sp, {"n": [(11.0, 1.4, y, sp)]})
    Q.barrel_vault(B, "stone", "z", z0, z1, x0, x1, sp, rise=1.9, n=12, ref=REF)
    Q.vault_end(B, "stone", "z", z1, x0, x1, sp, "n", rise=1.9)
    # the end wall over the false barrel's way: the arch of it closed
    Q.vault_end(B, "stone", "z", z0, x0, x1, sp, "s", rise=1.9)
    for z in (z0 + 2.9, z0 + 5.8, z0 + 8.7):
        ribs(B, "z", z, x0, x1, sp, 1.9)
    # great tuns along the north end; the one at x = 11 is the way
    for x in (13.25,):
        tun(B, x, y, z0, 1.05, 1.55)
    tun(B, 11.0, y, z0, 1.05, 1.55, hollow=True)
    L = C.Builder()
    with K.placed(L, Matrix.Translation(P(11.0, y + 1.17, z0 + 1.50)) @ Matrix.Rotation(math.pi / 2, 4, "X")):
        K.disc(L, "planks", (0, 0), .90, .0, n=28, ref=1.6)
        K.disc(L, "planks", (0, 0), .90, -.07, n=28, up=False, ref=1.6)
        K.round_wall(L, "wood", (0, 0), [(.90, -.07), (.90, 0)], n=28, ref=1, smooth=False)
        L.box("wood", (0, 0, .03), (1.55, .16, .06), orient="long", ref=1.2)
        C.frustum(L, "beam", (.0, -.45, .0), (.0, -.45, .2), .05, .04, n=8)
    parts["tun"] = (L, tuple(P(11.0 - .92, y + 1.17, z0 + 1.50)))
    marks.append(("spot_tun", tuple(P(11.0, y + 1.3, z0 + 1.7))))
    # racks of bottles down the east side, barrels on the west
    for z in (-.9, 1.5, 3.9):
        for h in range(4):
            box(B, "beam", x1 - .5, x1 - .02, y + .1 + .38 * h, y + .14 + .38 * h, z - 1.05, z + 1.05, orient="long", ref=1.4)
            for i in range(9):
                zz = z - .92 + .23 * i
                if (i * 7 + h * 3 + int(z * 10)) % 5:
                    C.frustum(B, "sw3" if (i + h) % 3 else "sw4", P(x1 - .06, y + .21 + .38 * h, zz), P(x1 - .42, y + .21 + .38 * h, zz), .055, .05, n=6, caps=(False, True))
                    C.frustum(B, "sw4" if (i + h) % 3 else "sw6", P(x1 - .42, y + .21 + .38 * h, zz), P(x1 - .58, y + .21 + .38 * h, zz), .02, .02, n=5, caps=(False, True))
        for zz in (z - 1.05, z + 1.05):
            box(B, "beam", x1 - .5, x1, y, y + 1.4, zz - .04, zz + .04, orient="long_v", ref=1.4)
    marks.append(("spot_racks", tuple(P(x1 - .5, y + 1.0, 1.5))))
    for i, z in enumerate((-2.6, -1.5, -.4, .7)):
        with K.placed(B, Matrix.Translation(P(x0 + .1, y + .55, z)) @ Matrix.Rotation(math.pi / 2, 4, "Y")):
            K.barrel(B, (0, 0, 0), .42, 1.1, tile="wood")
        for q in (.25, .95):
            box(B, "beam", x0 + q, x0 + q + .1, y, y + .2, z - .5, z + .5, ref=1.2)
    for x, z in ((9.2, 2.2), (9.3, 3.0), (12.2, 5.8), (13.0, 5.9)):
        barrel(B, x, y, z)
    for x, z in ((12.0, 4.9), (9.1, 5.9), (13.6, 5.4)):
        pot(B, x, y, z, 1.1)
    ladder(B, 10.0, y, 4.6, "s", 3.05)
    marks.append(("spot_ladder_cellar", tuple(P(10.0, y + 1.3, 4.6))))
    torch(B, marks, "cellar", 12.15, y + 1.85, z0, "s") if False else torch(B, marks, "cellar", x0, y + 1.25, 1.5, "e")
    torch(B, marks, "cellar", x1, y + 1.25, -2.6, "w")
    torch(B, marks, "cellar", x1, y + 1.25, 5.6, "w")


def ribs(B, axis, a, lo, hi, spring, rise, n=12, w=.34, t=.16):
    c, h = (lo + hi) / 2, (hi - lo) / 2
    pts = [(c + h * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    inn = [(c + (h - t) * math.cos(math.pi * i / n), spring + (rise - t) * math.sin(math.pi * i / n)) for i in range(n + 1)]
    V = (lambda u, y, s: (a + s, y, u)) if axis == "x" else (lambda u, y, s: (u, y, a + s))
    for i in range(n):
        (u0, y0), (u1, y1), (p0, q0), (p1, q1) = pts[i], pts[i + 1], inn[i], inn[i + 1]
        want = (0, spring - (q0 + q1) / 2 - .01, c - (p0 + p1) / 2) if axis == "x" else (c - (p0 + p1) / 2, spring - (q0 + q1) / 2 - .01, 0)
        quad(B, "stone", [V(p0, q0, -w / 2), V(p1, q1, -w / 2), V(p1, q1, w / 2), V(p0, q0, w / 2)], want, ref=2.4)
        for s in (-1, 1):
            quad(B, "stone", [V(u0, y0, s * w / 2), V(u1, y1, s * w / 2), V(p1, q1, s * w / 2), V(p0, q0, s * w / 2)], (s, 0, 0) if axis == "x" else (0, 0, s), ref=2.4)
    for u, s in ((lo, 1), (hi, -1)):
        x = [a - w / 2 - .04, a + w / 2 + .04]
        z = sorted((u, u + s * (t + .10)))
        if axis == "x":
            box(B, "stone", x[0], x[1], spring - .28, spring + .02, z[0], z[1], bevel=.04, ref=2.4)
        else:
            box(B, "stone", z[0], z[1], spring - .28, spring + .02, x[0], x[1], bevel=.04, ref=2.4)


def tun(B, x, y, z0, r, L, hollow=False):
    """A great cask lying with its head to the room, on its cradle."""
    c = P(x, y + r + .12, z0)
    M = Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, "X")
    prof = [(r * .93, 0), (r, L * .33), (r, L * .67), (r * .93, L)]
    with K.placed(B, M):
        K.round_wall(B, "planks", (0, 0), prof, n=28, ref=1.6, dv=.5)
        for q in (.08, .36, .70, .94):
            rr = r * (.94 if q in (.08, .94) else 1.0) + .015
            K.round_wall(B, "sw1", (0, 0), [(rr, L * q - .04), (rr, L * q + .04)], n=28, smooth=True)
        K.round_wall(B, "wood", (0, 0), [(r * .93, L), (r * .87, L), (r * .87, L - .09)], n=28, ref=1, smooth=False)
        if hollow:
            K.round_wall(B, "planks", (0, 0), [(r * .87, 0), (r * .87, L)], n=28, ref=1.6, dv=.6, inward=True)
        else:
            K.disc(B, "planks", (0, 0), r * .88, L - .08, n=28, ref=1.6)
            B.box("wood", (0, 0, L - .05), (r * 1.6, .16, .06), orient="long", ref=1.2)
            C.frustum(B, "beam", (0, -r * .5, L - .08), (0, -r * .5, L + .12), .05, .04, n=8)
    for q in (.3, L - .35):
        for s in (-1, 1):
            B.beam(P(x + s * (r + .1), y + .08, z0 + q), P(x + s * .35, y + .08, z0 + q), .18, .16, tile="beam", bevel=0) if hollow else None
        if not hollow:
            box(B, "beam", x - r * .9, x + r * .9, y, y + .22, z0 + q - .1, z0 + q + .1, ref=1.4)


def ladder(B, x, y, z, look, h, lean=.55, w=.5, hatch=True):
    """A ladder that leans up through a hatch; `look` is the way its climber's back faces."""
    with K.placed(B, Q.at(x, y, z, look)):
        for s in (-1, 1):
            B.beam((s * w / 2, -lean, 0), (s * w / 2, 0, h), .08, .06, tile="wood", bevel=0)
        n = int(h / .32)
        for i in range(1, n):
            t = i / n
            B.beam((-w / 2, -lean * (1 - t), h * t), (w / 2, -lean * (1 - t), h * t), .045, .045, tile="wood", bevel=0)
        if hatch:
            B.box("sw0", (0, .1, h - .04), (1.0, 1.0, .02))
            for a, b, c, d in ((-.56, 0, .12, 1.24), (.56, 0, .12, 1.24), (0, -.56, 1.0, .12), (0, .56, 1.0, .12)):
                B.box("beam", (a, b + .1, h - .10), (c, d, .16), ref=1.4)


def dungeon(B, G, marks, parts):
    x0, x1, z0, z1, y = 8.6, 15.4, 9.6, 15.5, -4
    sp, rise = -2.4, 1.6
    shell(B, x0, x1, z0, z1, y, sp, {"w": [(13.7, 1.6, y, sp)]})
    Q.barrel_vault(B, "stone", "x", x0, x1, z0, z1, sp, rise=rise, n=12, ref=REF)
    for x, look in ((x0, "e"), (x1, "w")):
        Q.vault_end(B, "stone", "x", x, z0, z1, sp, look, rise=rise)
    for x in (10.3, 12.0, 13.7):
        ribs(B, "x", x, z0, z1, sp, rise)
    arch(B, x0, y, 13.7, "e", 1.6, 1.6, .5, rim=.26) if False else None
    # the dark way west, barred, with something looking out of it
    with K.placed(B, Q.at(x0, 0, 13.7, "e")):
        Q.opening(B, 1.6, y, sp - .8, sp, 3.2, kind="round", rim=.26, ref=REF, back="sw4")
        for i in range(7):
            u = -.72 + .24 * i
            oi.rod(B, "sw1", (u, .18, y), (u, .18, sp - .8 + math.sqrt(max(0, .64 - u * u))), .022, n=6, caps=(False, False))
        for h in (.5, 1.1):
            B.box("sw1", (0, .18, y + h), (1.58, .03, .05))
    E = C.Builder()
    for q in (-1, 1):
        oi.ball(E, "sw5", P(x0 - 2.6, y + .62, 13.6 + q * .075), .035, seg=8, rings=5)
    parts["eyes"] = (E, tuple(P(x0 - 2.6, y + .62, 13.6)))
    # two cells along the north side; the second one's door stands open
    zb, h = 11.7, 2.5
    for x in (8.6, 11.0, 13.4):
        box(B, "stone", x, x + .28, y, y + 2.9, z0, zb + .14, ref=REF, bevel=.02)
    for a, b, open_ in ((8.88, 11.0, False), (11.28, 13.4, True)):
        box(B, "sw1", a, b, y + h, y + h + .07, zb - .03, zb + .04)
        box(B, "sw1", a, b, y + .9, y + .95, zb - .02, zb + .02) if not open_ else box(B, "sw1", b - .85, b, y + .9, y + .95, zb - .02, zb + .02)
        n = 12
        for i in range(n + 1):
            x = a + (b - a) * i / n
            if open_ and x < b - .86:
                continue
            oi.rod(B, "sw1", P(x, y, zb), P(x, y + h, zb), .018, n=5, caps=(False, False))
        if open_:
            with K.placed(B, Matrix.Translation(P(a + .04, y, zb)) @ Matrix.Rotation(math.radians(-72), 4, "Z")):
                for i in range(7):
                    oi.rod(B, "sw1", (.03 + .195 * i, 0, .04), (.03 + .195 * i, 0, h - .06), .018, n=5, caps=(False, False))
                for zz in (.05, .95, h - .06):
                    B.box("sw1", (.61, 0, zz), (1.24, .04, .06))
                B.box("sw1", (1.12, 0, 1.05), (.16, .06, .22))
    for x, z, a in ((9.5, 10.3, .2), (12.9, 10.2, -.3), (14.6, 13.0, .5), (12.6, 12.6, 1.2)):
        heap(B, x, y, z, a)
    box(B, "wood", 8.95, 10.8, y + .35, y + .42, z0 + .05, z0 + .7, orient="long", ref=1.2)
    for x in (9.2, 10.55):
        box(B, "wood", x - .04, x + .04, y, y + .35, z0 + .1, z0 + .65, ref=1.2)
    for x in (9.6, 12.2):                                                   # rings and chains on the cell walls
        oi.torus(B, "sw1", P(x, y + 1.5, z0 + .05), P(0, 0, 1), .08, .014, n=12, m=5)
        for i in range(6):
            B.beam(P(x + .01 * i, y + 1.42 - .1 * i, z0 + .05), P(x + .01 * i, y + 1.34 - .1 * i, z0 + .05), .045 if i % 2 else .015, .015 if i % 2 else .045, tile="sw1", bevel=0)
    C.frustum(B, "wood", P(14.9, y, 11.9), P(14.9, y + .34, 11.9), .15, .19, n=10, ref=.8)
    K.disc(B, "sw0", (14.9, -11.9), .17, y + .28, n=10)
    stool(B, 14.6, y, 12.6)
    with K.placed(B, Q.at(x1, y + 1.5, 12.4, "w")):                          # the gaoler's keys
        oi.torus(B, "sw1", (0, -.05, 0), (0, 1, 0), .09, .012, n=14, m=5)
        for i in (-1, 0, 1):
            B.beam((i * .03, -.05, -.09), (i * .06, -.05, -.30), .018, .012, tile="steel", bevel=0)
            B.box("steel", (i * .06 + .025, -.05, -.28), (.05, .012, .05))
    marks.append(("spot_keys", tuple(P(x1 - .1, y + 1.4, 12.4))))
    K_ = C.Builder()                                                        # the cook's cat and what she was hiding
    C.frustum(K_, "straw", P(12.2, y, 10.5), P(12.2, y + .22, 10.5), .34, .42, n=14, caps=(False, False), ref=.7)
    C.frustum(K_, "straw", P(12.2, y + .22, 10.5), P(12.2, y + .05, 10.5), .40, .32, n=14, caps=(False, True), ref=.7) if False else K.disc(K_, "straw", (12.2, -10.5), .40, y + .16, n=14, ref=.8)
    cat(K_, 12.25, y + .14, 10.55, a=.3, curled=True)
    for i, (dx, dz) in enumerate(((-.22, .12), (-.16, -.16), (.1, .26))):
        cat(K_, 12.2 + dx, y + .16, 10.5 + dz, a=i * 1.7, s=.42, tile=("fur", "linen", "beam")[i])
    parts["kittens"] = (K_, tuple(P(12.2, y, 10.5)))
    marks.append(("spot_noise", tuple(P(12.2, y + .5, 10.6))))
    ladder(B, 14.0, y, 14.0, "w", 3.0)
    marks.append(("spot_ladder_dungeon", tuple(P(14.0, y + 1.3, 14.0))))
    torch(B, marks, "dungeon", 11.14, y + 1.55, zb + .14, "s")
    torch(B, marks, "dungeon", 13.54, y + 1.55, zb + .14, "s")
    barrel(B, 9.0, y, 15.1)
    barrel(B, 9.7, y, 15.15)


def heap(B, x, y, z, a, s=1.0):
    with K.placed(B, Matrix.Translation(P(x, y, z)) @ Matrix.Rotation(a, 4, "Z")):
        C.sphere(B, "straw", (0, 0, 0), (.75 * s, .5 * s, .14 * s), seg=12, rings=6, ref=.9)
        for i in range(8):
            t = i * 2.4
            B.beam((.6 * math.cos(t), .4 * math.sin(t), .03), (.9 * math.cos(t + .3), .65 * math.sin(t + .3), .03), .025, .012, tile="straw", bevel=0)


def stool(B, x, y, z):
    C.frustum(B, "wood", P(x, y + .40, z), P(x, y + .45, z), .17, .18, n=12, ref=.8)
    for i in range(3):
        a = 2 * math.pi * i / 3
        B.beam(P(x + .08 * math.cos(a), y + .41, z + .08 * math.sin(a)), P(x + .16 * math.cos(a), y, z + .16 * math.sin(a)), .035, .035, bevel=0)


def vault(B, G, marks, parts):
    x0, x1, z0, z1, y = -5.9, 3.9, -14.9, -7.7, -4
    sp, rise = -2.2, 1.75
    shell(B, x0, x1, z0, z1, y, sp, {"w": [(-12.8, 1.1, y, y + 1.8)], "e": [(-10.0, 1.1, y, y + 1.8)]})
    Q.barrel_vault(B, "stone", "x", x0, x1, z0, z1, sp, rise=rise, n=14, ref=REF)
    for x, look in ((x0, "e"), (x1, "w")):
        Q.vault_end(B, "stone", "x", x, z0, z1, sp, look, rise=rise, n=14)
    for x in (-4.6, -1.0, 2.6):
        ribs(B, "x", x, z0, z1, sp, rise, n=14)
    arch(B, x0, y, -12.8, "e", 1.1, 1.8, .4, rim=.22)
    arch(B, x1, y, -10.0, "w", 1.1, 1.8, .4, rim=.22)
    # the strongbox on its plinth, steps up to it
    px, pz = -1.0, -12.9
    box(B, "stone", px - 1.7, px + 1.7, y, y + .18, pz - 1.0, pz + 1.15, bevel=.03, ref=2.4)
    box(B, "stone", px - 1.25, px + 1.25, y + .18, y + .55, pz - .75, pz + .62, bevel=.03, ref=2.4)
    L = C.Builder()
    M = chest(B, px, y + .55, pz, "s", 1.35, .80, .55, L=L)
    parts["lid"] = (L, tuple(M @ Vector((0, .40, .55))))
    marks.append(("spot_strongbox", tuple(M @ Vector((0, -.45, .5)))))
    T = C.Builder()                                                         # what is in it: coin heaped up, and a piece of a map
    with K.placed(T, M):
        C.sphere(T, "gold", (0, 0, .40), (.58, .30, .16), seg=14, rings=6, ref=.4)
        for i in range(46):
            a, r = i * 2.39996, .055 * math.sqrt(i) * 1.02
            X, Y = r * math.cos(a) * 1.35, r * math.sin(a) * .66
            zz = .40 + .16 * math.sqrt(max(0, 1 - (X / .58) ** 2 - (Y / .30) ** 2))
            with K.placed(T, Matrix.Translation((X, Y, zz)) @ Matrix.Rotation(rng.uniform(-.7, .7), 4, "X") @ Matrix.Rotation(rng.uniform(-.7, .7), 4, "Y")):
                C.frustum(T, "gold", (0, 0, 0), (0, 0, .01), .036, .036, n=7, ref=.4)
        with K.placed(T, Matrix.Translation((.1, -.02, .60)) @ Matrix.Rotation(.25, 4, "Z") @ Matrix.Rotation(math.radians(24), 4, "X")):
            oi.pic(T, "map", [(-.24, -.16, 0), (.24, -.16, 0), (.24, .18, 0), (-.24, .18, 0)], (0, 0, 1))
            oi.pic(T, "linen", [(-.24, -.16, -.004), (.24, -.16, -.004), (.24, .18, -.004), (-.24, .18, -.004)], (0, 0, -1))
    parts["coins"] = (T, tuple(M @ Vector((0, 0, .3))))
    # old things: jars, rolled carpets, a broken statue, a rack of nothing, webs
    for x, z, s in ((-5.4, -8.3, 1.4), (-4.9, -8.6, 1.0), (-5.5, -9.0, .9), (3.3, -14.3, 1.5), (2.7, -14.5, 1.1), (3.4, -13.6, .9), (.9, -14.4, 1.0), (-3.2, -14.4, 1.2)):
        pot(B, x, y, z, s)
    for i, (x, z, c) in enumerate(((-2.6, -8.1, "cloth"), (-2.3, -8.35, "linen"), (-2.5, -8.25, "clay"))):
        C.frustum(B, c, P(x - 1.0, y + .14 + .22 * (i == 2), z), P(x + 1.0, y + .14 + .22 * (i == 2), z + .06), .13, .13, n=10, ref=.8, smooth=True)
    for x, z in ((1.6, -8.2), (2.5, -8.3)):
        chest(B, x, y, z, "n", .8, .5, .36)
    marks.append(("spot_old_chests", tuple(P(2.0, y + .5, -8.4))))
    C.frustum(B, "steel", P(-2.6, y + .01, -11.4), P(-2.6, y + .04, -11.4), .16, .24, n=14, ref=.6)
    for i in range(14):
        a, r = i * 2.4, .7 + .12 * (i % 7)
        C.frustum(B, "gold", P(px + r * math.cos(a) * 1.6, y + .003 + (.18 if abs(r * math.cos(a) * 1.6) < 1.7 and r * math.sin(a) + 1.0 < 1.1 else 0), pz + 1.0 + r * math.sin(a)), P(px + r * math.cos(a) * 1.6, y + .012 + (.18 if abs(r * math.cos(a) * 1.6) < 1.7 and r * math.sin(a) + 1.0 < 1.1 else 0), pz + 1.0 + r * math.sin(a)), .036, .036, n=7, ref=.4)
    for cx, cz, sx, sz in ((x0, z0, 1, 1), (x1, z1, -1, -1), (x0, z1, 1, -1)):       # webs across the corners
        for k in range(3):
            r = .35 + .28 * k
            B.beam(P(cx + sx * r, sp - .2, cz + sz * .02), P(cx + sx * .02, sp - .2 - r * .2, cz + sz * r), .006, .006, tile="linen", bevel=0)
    marks.append(("glim_vault_0", tuple(P(-5.2, y + 1.7, -12.2))))
    torch(B, marks, "vault", 1.6, y + 1.5, z0, "s")
    torch(B, marks, "vault", -4.0, y + 1.5, z1, "n")


def tunnel(B, axis, a0, a1, lo, hi, y, h=2.05, tile="stone"):
    """A low vaulted way along `axis`."""
    r = (hi - lo) / 2
    sp = y + h - r
    for c, look in ((lo, "s" if axis == "x" else "e"), (hi, "n" if axis == "x" else "w")):
        a, b = ((a0, c), (a1, c)) if axis == "x" else ((c, a0), (c, a1))
        wall(B, tile, a, b, y, sp, look, ref=REF, off=a0)
    Q.barrel_vault(B, tile, axis, a0, a1, lo, hi, sp, n=8, ref=REF)
    if axis == "x":
        slab(B, "paving", a0, a1, lo, hi, y)
    else:
        slab(B, "paving", lo, hi, a0, a1, y)


def end(B, axis, a, lo, hi, y, look, h=2.05):
    r = (hi - lo) / 2
    A, Z = ((a, lo), (a, hi)) if axis == "x" else ((lo, a), (hi, a))
    wall(B, "stone", A, Z, y, y + h - r, look, ref=REF)
    Q.vault_end(B, "stone", axis, a, lo, hi, y + h - r, look, n=8)


def mouth(B, axis, a, lo, hi, y, top, look, h=2.05, n=8):
    """The wall over a tunnel's arch, where the tunnel opens into something taller or square."""
    c, r = (lo + hi) / 2, (hi - lo) / 2
    sp = y + h - r
    pts = [(c + r * math.cos(math.pi * i / n), sp + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    w = {"n": (0, 0, -1), "s": (0, 0, 1), "e": (1, 0, 0), "w": (-1, 0, 0)}[look]
    for (u0, y0), (u1, y1) in zip(pts, pts[1:]):
        ps = [(u0, y0), (u1, y1), (u1, top), (u0, top)]
        if top - max(y0, y1) < 1e-4:
            ps = [ps[0], ps[1], ps[3]] if y0 < y1 else [ps[0], ps[1], ps[2]]
        quad(B, "stone", [(a, v, u) if axis == "x" else (u, v, a) for u, v in ps], w, ref=2.4)


def wallstair(B, x0, x1, za, zb, ya, yb, n, h=2.2):
    """A stair in the thickness of a wall, from (za, ya) to (zb, yb), roofed with stone."""
    Q.stair(B, "stone", "z", za, zb, x0, x1, ya, yb, n, ref=2.4)
    m = max(4, abs(round((za - zb) / 1.5)))
    for i in range(m):
        z0, z1 = za + (zb - za) * i / m, za + (zb - za) * (i + 1) / m
        y0, y1 = ya + (yb - ya) * i / m, ya + (yb - ya) * (i + 1) / m
        lo, hi = min(y0, y1) - .3, max(y0, y1) + h + .15
        a, b = sorted((z0, z1))
        wall(B, "stone", (x0, a), (x0, b), lo, hi, "e", ref=REF, off=a)
        wall(B, "stone", (x1, a), (x1, b), lo, hi, "w", ref=REF, off=a)
        quad(B, "stone", [(x0, y0 + h, z0), (x1, y0 + h, z0), (x1, y1 + h, z1), (x0, y1 + h, z1)], (0, -1, 0), ref=2.4)


def secret(B, G, marks, parts):
    """Behind the bookcase: a stair down inside the west wall, and the passage to the vault."""
    x0, x1 = -17.5, -16.45
    # the head of the stair, behind the case
    slab(B, "paving", x0, -15.3, .9, 2.1, 4.4)
    wall(B, "stone", (x0, 2.1), (-15.3, 2.1), 4.4, 6.75, "n", ref=REF)
    wall(B, "stone", (x1, .9), (-15.3, .9), 4.4, 6.75, "s", ref=REF)
    wall(B, "stone", (x0, .9), (x0, 2.1), 4.4, 6.75, "e", ref=REF)
    quad(B, "stone", [(x0, 6.6, .9), (-15.3, 6.6, .9), (-15.3, 6.6, 2.1), (x0, 6.6, 2.1)], (0, -1, 0), ref=2.4)
    wallstair(B, x0, x1, .9, -12.1, 4.4, -4.0, 42)
    # the turn at the bottom, and the passage under the hall
    z0, z1 = -13.4, -12.2
    slab(B, "paving", x0, x1, z0, -12.1, -4)
    wall(B, "stone", (x0, z0), (x0, -12.1), -4, -1.6, "e", ref=REF)
    wall(B, "stone", (x0, z0), (x1, z0), -4, -1.6, "s", ref=REF)
    quad(B, "stone", [(x0, -1.8, z0), (x1, -1.8, z0), (x1, -1.8, -12.1), (x0, -1.8, -12.1)], (0, -1, 0), ref=2.4)
    tunnel(B, "x", x1, -6.3, z0, z1, -4)
    mouth(B, "x", x1, z0, z1, -4, -1.6, "w")
    wall(B, "stone", (x1, z1), (x1, -12.1), -4, -1.6, "w", ref=REF)
    for x in (-13.6, -10.2):
        ribs(B, "x", x, z0, z1, -4 + 2.05 - .6, .6, n=8, w=.25, t=.09)
    torch(B, marks, "secret", x0, 5.9, 1.5, "e")
    torch(B, marks, "secret", x0, 1.55, -5.4, "e")
    torch(B, marks, "secret", -12.0, -2.75, z0, "s")
    marks.append(("glim_secret_0", tuple(P(-7.2, -2.6, -12.8))))


def passage(B, G, marks, parts):
    """From the vault to the back of the false barrel."""
    tunnel(B, "x", 4.3, 10.45, -10.55, -9.45, -4)
    slab(B, "paving", 10.45, 11.55, -10.55, -9.45, -4)
    wall(B, "stone", (10.45, -10.55), (11.55, -10.55), -4, -1.9, "s", ref=REF)
    wall(B, "stone", (11.55, -10.55), (11.55, -9.45), -4, -1.9, "w", ref=REF)
    quad(B, "stone", [(10.45, -1.95, -10.55), (11.55, -1.95, -10.55), (11.55, -1.95, -9.45), (10.45, -1.95, -9.45)], (0, -1, 0), ref=2.4)
    tunnel(B, "z", -9.45, -5.3, 10.45, 11.55, -4)
    mouth(B, "x", 10.45, -10.55, -9.45, -4, -1.9, "e")
    mouth(B, "z", -9.45, 10.45, 11.55, -4, -1.9, "n")
    for x in (6.4, 8.6):
        ribs(B, "x", x, -10.55, -9.45, -4 + 2.05 - .55, .55, n=8, w=.25, t=.09)
    torch(B, marks, "passage", 11.55, -2.7, -10.0, "w")
    pot(B, 10.75, -4, -10.25, 1.0)


def wallwalk(B, G, marks, parts):
    """From the lord's chamber up inside the east wall to the wall walk."""
    x0, x1 = 16.2, 17.25
    slab(B, "paving", 15.3, x1, 3.0, 4.0, 4.4)
    slab(B, "paving", x0, x1, 2.5, 3.0, 4.4)
    slab(B, "paving", x0, x1, 4.0, 4.1, 4.4)
    wall(B, "stone", (x1, 2.5), (x1, 4.1), 4.4, 6.75, "w", ref=REF)
    wall(B, "stone", (x0, 4.1), (x1, 4.1), 4.4, 6.75, "n", ref=REF)
    wall(B, "stone", (x0, 2.5), (x0, 3.0), 4.4, 6.75, "e", ref=REF)
    wall(B, "stone", (x0, 4.0), (x0, 4.1), 4.4, 6.75, "e", ref=REF)
    wall(B, "stone", (x0, 3.0), (x0, 4.0), 6.5, 6.75, "e", ref=REF)
    quad(B, "stone", [(x0, 6.62, 2.5), (x1, 6.62, 2.5), (x1, 6.62, 4.1), (x0, 6.62, 4.1)], (0, -1, 0), ref=2.4)
    wallstair(B, x0, x1, 2.5, -4.5, 4.4, 8.0, 18)
    shell(B, x0, x1, -6.45, -4.5, 8.0, 10.2, {"n": [(16.78, .95, 8.0, 9.95)]}, skip="s")
    slab(B, "beam", x0, x1, -6.45, -4.5, 10.2, up=False)
    arch(B, 16.78, 8.0, -6.45, "s", .95, 1.95, .16, rim=0)
    leaf(B, 16.78, 8.0, -6.45, "s", .95, 1.95, deep=.14)
    torch(B, marks, "wallwalk", x1, 6.0, 3.3, "w")
    torch(B, marks, "wallwalk", x1, 9.2, -5.4, "w")


def tower(B, G, marks, parts):
    """The tall tower from the wall walk to its top: a timber stair round a square well."""
    cx, cz, r = 17, -17, 3.9
    c, n = (cx, -cz), 32
    for ya, yb in ((8, 21.8),):
        faces = K.round_wall(B, "stone", c, [(r, ya), (r, yb)], n=n, ref=REF, dv=1.5, inward=True)
    K.disc(B, "paving", c, r, 8.0, n=n, ref=2.4)
    K.disc(B, "planks", c, r, 21.7, n=n, up=False, ref=1.6)
    for i in range(5):
        x = cx - 2.6 + 1.3 * i
        w = math.sqrt(r * r - (x - cx) ** 2)
        box(B, "beam", x - .12, x + .12, 21.36, 21.7, cz - w, cz + w, orient="long", ref=1.8)
    # its door, seen from inside
    with K.placed(B, Q.at(cx, 8.0, cz + r - .06, "n")):
        for s in (-1, 1):
            for i in range(5):
                B.box("stone", (s * .72, .04, .2 + .36 * i), (.3 + .08 * (i % 2), .2, .35), ref=2.0)
        B.box("stone", (0, .04, 2.05), (1.75, .2, .36), ref=2.0)
        B.box("red", (0, .02, .93), (1.12, .10, 1.86), orient="long_v", ref=1.8)
        for h in (.35, 1.45):
            B.box("sw1", (0, -.04, h), (1.08, .03, .08))
        oi.torus(B, "sw1", (.38, -.07, .95), (0, 1, 0), .08, .014, n=12, m=5)
    H, W = 2.3, 1.3                                                         # half the stair's square, and half its well
    corner = [(1, 1), (1, -1), (-1, -1), (-1, 1)]                           # SE, NE, NW, SW
    rise, steps = 11.5 / 7, 9
    for k in range(7):
        (ax, az), (bx, bz) = corner[k % 4], corner[(k + 1) % 4]
        y0 = 8 + rise * k
        axis = "z" if ax == bx else "x"
        if axis == "z":
            lo, hi = sorted((cx + ax * W, cx + ax * H))
            a0, a1 = cz + az * W, cz + bz * W
        else:
            lo, hi = sorted((cz + az * W, cz + az * H))
            a0, a1 = cx + ax * W, cx + bx * W
        for i in range(steps):
            u0, u1 = a0 + (a1 - a0) * i / steps, a0 + (a1 - a0) * (i + 1) / steps
            yy = y0 + rise * (i + 1) / steps
            u0, u1 = sorted((u0, u1))
            q = (lo, hi, yy - .06, yy, u0 - .02, u1 + .02) if axis == "z" else (u0 - .02, u1 + .02, yy - .06, yy, lo, hi)
            box(B, "wood", *q, orient="long", ref=1.2)
        for v in (lo + .03, hi - .03):                                      # strings
            p = (lambda u, y: P(v, y, u)) if axis == "z" else (lambda u, y: P(u, y, v))
            B.beam(p(a0, y0 - .02), p(a1, y0 + rise - .02), .22, .06, tile="beam", bevel=0)
        v = (cx + ax * (W + .02)) if axis == "z" else (cz + az * (W + .02))
        p = (lambda u, y: P(v, y, u)) if axis == "z" else (lambda u, y: P(u, y, v))
        B.beam(p(a0, y0 + .95), p(a1, y0 + rise + .95), .06, .07, tile="wood", bevel=0)
        for i in range(1, 4):
            u = a0 + (a1 - a0) * i / 4
            B.beam(p(u, y0 + rise * i / 4), p(u, y0 + rise * i / 4 + .95), .04, .04, tile="wood", bevel=0)
        # the landing at its head
        yl = y0 + rise
        xa, xb = sorted((cx + bx * W, cx + bx * (H + .12)))
        zc, zd = sorted((cz + bz * W, cz + bz * (H + .12)))
        box(B, "planks", xa, xb, yl - .10, yl, zc, zd, ref=1.4)
        for px, pz, qx, qz in ((bx * W, bz * W, bx * 2.95, bz * 2.72),):
            B.beam(P(cx + bx * 1.4, yl - .18, cz + bz * 1.4), P(cx + bx * 2.72, yl - .18, cz + bz * 2.72), .16, .14, tile="beam", bevel=0)
            B.beam(P(cx + bx * 2.72, yl - 1.0, cz + bz * 2.72), P(cx + bx * 1.9, yl - .2, cz + bz * 1.9), .12, .12, tile="beam", bevel=0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(B, "beam", cx + sx * W - .09, cx + sx * W + .09, 8, 21.4 if (sx, sz) != (-1, 1) else 21.4, cz + sz * W - .09, cz + sz * W + .09, orient="long_v", ref=1.8)
    # the last ladder, through the hatch
    for q in (-.25, .25):
        B.beam(P(14.75, 19.5, cz + W + .5 + q), P(14.35, 21.75, cz + W + .5 + q), .07, .05, bevel=0)
    for i in range(6):
        t = (i + .6) / 6.6
        B.beam(P(14.75 - .4 * t, 19.5 + 2.25 * t, cz + W + .25), P(14.75 - .4 * t, 19.5 + 2.25 * t, cz + W + .75), .04, .04, bevel=0)
    box(B, "sw7", 14.05, 15.15, 21.62, 21.66, cz + .65, cz + 2.15)
    for a, b, c0, d in ((13.95, 14.07, cz + .55, cz + 2.25), (15.13, 15.25, cz + .55, cz + 2.25), (14.07, 15.13, cz + .55, cz + .67), (14.07, 15.13, cz + 2.13, cz + 2.25)):
        box(B, "beam", a, b, 21.5, 21.7, c0, d, ref=1.4)
    marks.append(("spot_hatch", tuple(P(14.6, 20.9, cz + W + .5))))
    # slits of daylight, and what is kept at the foot
    for k, (deg, y) in enumerate(((0, 11.6), (100, 14.6), (60, 17.3), (200, 12.8), (-60, 17.3), (150, 19.6))):
        with K.placed(B, K.facing(P(cx + (r - .02) * math.cos(math.radians(deg)), y, cz - (r - .02) * math.sin(math.radians(deg))), deg + 180)):
            B.box("stone", (0, .06, .7), (.78, .12, 1.75), ref=2.4)
        with K.placed(G, K.facing(P(cx + (r - .02) * math.cos(math.radians(deg)), y, cz - (r - .02) * math.sin(math.radians(deg))), deg + 180)):
            G.box("sw7", (0, -.004, .7), (.20, .02, 1.45))
    for x, z in ((15.0, -19.3), (15.6, -19.7), (14.6, -18.7)):
        barrel(B, x, 8, z)
    for k, row in enumerate((5, 4, 3)):
        for i in range(row):
            C.frustum(B, "beam", P(19.0 - (i + k / 2) * .27, 8.14 + .23 * k, -19.75), P(19.0 - (i + k / 2) * .27, 8.14 + .23 * k, -18.75), .13, .13, n=7, ref=.8, smooth=True)
    marks.append(("spot_logs", tuple(P(18.5, 8.5, -18.8))))
    a = math.radians(-40)
    with K.placed(B, Matrix.Identity(4)):
        torch(B, marks, "tower", cx + 0, 10.3, cz + r - .1, "n")
        torch(B, marks, "tower", cx + r - .06, 15.2, cz, "w")
        torch(B, marks, "tower", cx - r + .06, 19.9, cz, "e") if False else torch(B, marks, "tower", cx, 20.6, cz - r + .1, "s")


def treasures(marks, parts):
    """The lord's ring and the silver cup, each at the origin of its own node; the game sets them where the game's seed hides them."""
    R = C.Builder()
    oi.torus(R, "gold", (0, 0, .055), (0, 1, 0), .045, .010, n=20, m=7)
    C.frustum(R, "gold", (0, 0, .10), (0, 0, .118), .016, .024, n=8, ref=.4)
    C.sphere(R, "sw6", (0, 0, .128), (.022, .022, .018), seg=8, rings=5)
    parts["ring"] = (R, (0, 0, 0))
    U = C.Builder()
    oi.lathe(U, "steel", Matrix.Identity(4), [(.075, 0), (.07, .012), (.02, .03), (.016, .10), (.03, .12), (.075, .16), (.09, .22), (.088, .27)], n=18, dv=1)
    oi.lathe(U, "steel", Matrix.Identity(4), [(.02, .14), (.08, .20), (.084, .27)], n=18, dv=1, inward=True)
    oi.torus(U, "gold", (0, 0, .27), (0, 0, 1), .087, .005, n=18, m=5)
    parts["cup"] = (U, (0, 0, 0))


ROOMS = {"hall": hall, "library": library, "chapel": chapel, "kitchen": kitchen, "armoury": armoury, "chamber": chamber, "cellar": cellar, "dungeon": dungeon, "vault": vault,
         "secret": secret, "passage": passage, "wallwalk": wallwalk, "tower": tower}
TINT = {"vault": (.82, .90, 1.10), "secret": (.90, .94, 1.04), "passage": (.86, .92, 1.06), "dungeon": (.88, .92, 1.0), "cellar": (.95, .95, .98)}


def build():
    marks, parts, rooms, glass = [], {}, {}, {}
    for name, fn in ROOMS.items():
        B, G = C.Builder(), C.Builder()
        fn(B, G, marks, parts)
        rooms[name] = B
        if len(G.bm.faces):
            glass[name] = G
    treasures(marks, parts)
    for arm in ("halberd", "sword"):
        parts["suit_" + arm] = (C.Builder(), (0, 0, 0))
        armour(parts["suit_" + arm][0], arm)
    return rooms, glass, parts, marks


# ------------------------------------------------------------------ shade: how closed-in each corner is, baked into the colours (as in the observatory)
def shade(rooms, parts):
    KD = bh.KIND
    metal = {KD[m] for m in METAL}
    dirs = []
    for i in range(20):
        z = 1 - (i + .5) / 20
        t = i * 2.399963
        dirs.append(Vector((math.sqrt(1 - z * z) * math.cos(t), math.sqrt(1 - z * z) * math.sin(t), z)))
    for name, b in list(rooms.items()) + [(None, b) for b, _ in parts.values()]:
        b.bm.verts.index_update()
        tree = BVHTree.FromPolygons([v.co.copy() for v in b.bm.verts], [[v.index for v in f.verts] for f in b.bm.faces])
        tr, tg, tb = TINT.get(name, (1, 1, 1))
        seen = {}
        for f in b.bm.faces:
            f.normal_update()
        for f in b.bm.faces:
            kd = f[b.kind]
            big = f.calc_area() > .12
            reach = 1.2 if big else .5
            mid = f.calc_center_median()
            for l in f.loops:
                n = f.normal if not f.smooth else l.vert.normal if l.vert.normal.dot(f.normal) > .2 else f.normal
                p = l.vert.co + (mid - l.vert.co) * .08 + n * .012
                key = (round(p.x, 2), round(p.y, 2), round(p.z, 2), round(n.x, 1), round(n.y, 1), round(n.z, 1), big)
                if key not in seen:
                    R = n.to_track_quat("Z", "Y").to_matrix()
                    s = 0.0
                    for d in dirs:
                        hit = tree.ray_cast(p, R @ d, reach)
                        s += 1.0 if hit[0] is None else hit[3] / reach
                    seen[key] = s / len(dirs)
                k = seen[key]
                k = .34 + .66 * k ** 1.15 if kd not in metal else .5 + .5 * k
                r = g = bl = k
                if kd in (KD["stone"], KD["paving"]):
                    q = .82 + .18 * bh.vnoise3(l.vert.co, 1.3)
                    r, g, bl = r * q * tr, g * q * tg, bl * q * tb
                elif kd in (KD["planks"], KD["beam"], KD["wood"]):
                    q = .86 + .14 * bh.vnoise3(l.vert.co, .8)
                    r, g, bl = r * q, g * q, bl * q
                l[b.col] = (min(1, r), min(1, g), min(1, bl), 1.0)


def export(rooms, glass, parts, marks, out, arr):
    img = bh.make_image(arr)
    house = C._atlas_material("house", img)[0]
    brass, _, bs, *_ = C._atlas_material("metal", img)
    bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = .88, .34
    metal = {bh.KIND[m] for m in METAL}
    tris = 0
    lot = [(f"room_{k}", b, (0, 0, 0)) for k, b in rooms.items()] + [(f"glass_{k}", b, (0, 0, 0)) for k, b in glass.items()] + [(k, b, p) for k, (b, p) in parts.items()]
    for name, b, pivot in lot:
        used = sorted({1 if f[b.kind] in metal else 0 for f in b.bm.faces})
        for f in b.bm.faces:
            f.material_index = used.index(1 if f[b.kind] in metal else 0)
        bmesh.ops.triangulate(b.bm, faces=b.bm.faces[:])
        print("ROOM", name, len(b.bm.faces))
        tris += len(b.bm.faces)
        bmesh.ops.translate(b.bm, verts=b.bm.verts[:], vec=-Vector(pivot))
        me = bpy.data.meshes.new(name)
        b.bm.to_mesh(me)
        b.bm.free()
        for i in used:
            me.materials.append((house, brass)[i])
        if name.startswith("suit_"):
            for room, n, arm, M in SUITS:
                if name == "suit_" + arm:
                    ob = bpy.data.objects.new(f"suit_{n}_{room}", me)
                    ob.matrix_world = M
                    bpy.context.scene.collection.objects.link(ob)
            continue
        ob = bpy.data.objects.new(name, me)
        ob.location = pivot
        bpy.context.scene.collection.objects.link(ob)
    for name, loc in marks:
        m = bpy.data.objects.new(name, None)
        m.location = loc
        bpy.context.scene.collection.objects.link(m)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True, export_apply=True, export_texcoords=True,
        export_vertex_color="MATERIAL", export_normals=True, export_materials="EXPORT", export_image_format="AUTO",
        export_jpeg_quality=82, export_cameras=False, export_lights=False, export_animations=False)
    oi.house_first(out)
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    Q.pack(out, squeeze=("room_", "glass_"))
    return tris


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas(textures())
    rooms, glass, parts, marks = build()
    shade(rooms, parts)
    tris = export(rooms, glass, parts, marks, out, arr)
    print("INTERIOR_TRIANGLES", tris)
    print("INTERIOR_BYTES", os.path.getsize(out))
    print("INTERIOR_OUT", out)


if __name__ == "__main__":
    main()
