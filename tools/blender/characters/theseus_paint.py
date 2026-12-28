"""Theseus's wool, leather, bronze and thread, painted in numpy with villager_paint.py's own helpers. Colours: docs/art/sheets/character-theseus.md.
Row 0 of every tile is its bottom. His age line there says "established": good clothes a season on the road, an old sword. That wear is all in here, none of it in the shapes."""
import math

import numpy as np

import build_corin_vale as C
from odysseus_paint import fray
from villager_paint import cloth, dirt, hexc, hide, luma, patch, rubbed, stitch

noise, fbm = C.noise, C.fbm
PAL = {
    "wool": hexc("#D8CCB4"), "hem": hexc("#5E6E7A"), "cloak": hexc("#8C4A36"), "leather": hexc("#5A4230"), "bronze": hexc("#8A7440"),
    "thread": hexc("#A8322C"), "ivory": hexc("#CDBE9C"), "dust": hexc("#A08A68"), "mud": hexc("#4A3C2C"),
}
HEM = PAL["hem"] * np.array([1.06, 1.02, 0.96])            # held back from the blue the game's light gives every grey
CLOAK = PAL["cloak"] * np.array([1.10, 1.00, 0.94])
# build_corin_vale.py's main() asks for every one of the older names; what it dresses with some of them is thrown away
TILES = {
    "linen": (0.0, 0.75, 0.5, 1.0), "vest": (0.5, 0.75, 1.0, 1.0), "breeches": (0.0, 0.6875, 0.25, 0.75), "wrap": (0.25, 0.6875, 0.5, 0.75),
    "skirt": (0.0, 0.375, 1.0, 0.6875), "neck": (0.5, 0.6875, 1.0, 0.75),
    "hem": (0.0, 0.28125, 0.25, 0.375), "thread": (0.25, 0.25, 0.5, 0.375),
    "boot": (0.5, 0.3125, 1.0, 0.375), "strap": (0.5, 0.25, 1.0, 0.3125),
    "scabbard": (0.0, 0.0, 0.1875, 0.28125), "sandal": (0.1875, 0.0, 0.5, 0.25), "scarf": (0.5, 0.0, 0.6875, 0.25), "staff": (0.6875, 0.0, 0.8125, 0.25),
    "flap": (0.8125, 0.125, 1.0, 0.25), "boots": (0.8125, 0.0, 1.0, 0.125),
}
TILES.update(belt=TILES["strap"], satchel=TILES["flap"], paper=TILES["flap"], cuff=TILES["breeches"])
CLOAK_V = 0.70                                             # the cloak's picture: below this the fall down his back, v 0 its hem; above it the part gathered round his shoulders


def tile(name):
    x0, y0, x1, y1 = [int(round(v * C.ATLAS)) for v in TILES[name]]
    return x0, y0, x1, y1, y1 - y0, x1 - x0


def dusty(t, m, amt=0.35):
    """The road in it: a pale brown laid over where m says."""
    m = (np.clip(m, 0, 1) * amt)[:, :, None]
    return t * (1 - m) + PAL["dust"] * m


def key(h, w, n=3):
    """n Greek keys, w wide and h high, each closed on itself, so the strip can be laid end to end or turned over."""
    g = np.array([[1, 1, 1, 1, 1, 1, 0], [0, 0, 0, 0, 0, 1, 0], [0, 1, 1, 1, 0, 1, 0], [0, 1, 0, 1, 1, 1, 0], [0, 1, 0, 0, 0, 0, 0], [0, 1, 1, 1, 1, 1, 1]], np.float32)[::-1]
    yy = np.clip((np.arange(h) / h * g.shape[0]).astype(int), 0, g.shape[0] - 1)
    xx = ((np.arange(w) / w * n) % 1.0 * g.shape[1]).astype(int)
    return g[yy][:, xx]


def paint_atlas():
    A = np.full((C.ATLAS, C.ATLAS, 3), 0.4, np.float32)
    P = PAL
    cream = P["wool"] * np.array([0.99, 0.97, 0.93])

    def wool(h, w, seed, mottle=0.10):
        return cloth(h, w, cream, seed, period=4, thread=0.26, mottle=mottle, slub=0.16)
    # the sleeves and their rolls
    x0, y0, x1, y1, h, w = tile("linen")
    t = wool(h, w, 11)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t *= (0.93 + 0.09 * np.sin(yy / h * 62 + 5 * noise(h, w, 50, 13)))[:, :, None]
    A[y0:y1, x0:x1] = dirt(t, 0.32, 12, power=2.0)
    # the tunic above the belt: folds that run down to it. Front half, back half
    x0, y0, x1, y1, h, w = tile("vest")
    t = wool(h, w, 21)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ax = np.where(xx / w < 0.5, xx / w - 0.25, xx / w - 0.75) / 0.9
    k = np.clip((1.42 - (0.909 + (yy / h - 0.05) / 0.9 * 0.691)) / 0.28, 0, 1)
    t *= (1 - 0.20 * k * (0.5 + 0.5 * np.sin(ax * 150 + 3.5 * noise(h, w, 34, 23))) - 0.10 * np.clip(0.5 - k, 0, 1) * (0.5 + 0.5 * np.sin(ax * 60 + yy / h * 20 + 5 * noise(h, w, 60, 24))))[:, :, None]
    A[y0:y1, x0:x1] = dirt(t, 0.34, 22, power=2.0)
    for name, seed in (("breeches", 31), ("wrap", 41)):
        x0, y0, x1, y1, h, w = tile(name)
        A[y0:y1, x0:x1] = wool(h, w, seed) * 0.62                                           # only ever seen in the shadow under the skirt
    # the skirt, once round: u 0.5 his front. Soft folds from the belt, creases where he sits, the road's dust over the hem
    x0, y0, x1, y1, h, w = tile("skirt")
    t = wool(h, w, 51, 0.13)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v, u = yy / h, xx / w
    ph = u * 2 * math.pi * 22 + 3.2 * noise(h, w, 90, 53) + 1.4 * noise(h, w, 30, 54)
    t *= (1 - 0.20 * (0.5 + 0.5 * np.sin(ph)) ** 1.6 * (0.45 + 0.55 * v) - 0.10 * np.exp(-(1 - v) / 0.05))[:, :, None]
    for vc, uc, s in ((0.80, 0.42, 1), (0.74, 0.58, -1), (0.66, 0.46, 1), (0.86, 0.55, -1)):          # creases across the lap
        d = v - vc - s * 0.25 * (u - uc)
        t *= (1 - 0.13 * np.exp(-(d / 0.010) ** 2) * np.exp(-((u - uc) / 0.07) ** 2))[:, :, None]
    t = dusty(t, np.clip((0.32 - v) / 0.32, 0, 1) * (0.35 + 0.65 * fbm(h, w, 57, (60, 22, 8))), 0.34)
    A[y0:y1, x0:x1] = dirt(t, 0.36, 55, power=1.8)
    # the hem: a slate blue band, a cream key woven into it, a thin line over it; its edge is worn pale
    x0, y0, x1, y1, h, w = tile("hem")
    t = wool(h, w, 61)
    blue = cloth(h, w, HEM, 63, period=4, thread=0.26, mottle=0.20, slub=0.22)
    b0, b1 = int(0.07 * h), int(0.80 * h)
    t[b0:b1] = blue[b0:b1]
    k0, k1 = int(0.18 * h), int(0.69 * h)
    m = key(k1 - k0, w)[:, :, None] * (0.80 - 0.30 * fbm(k1 - k0, w, 65, (24, 8)))[:, :, None]
    t[k0:k1] = t[k0:k1] * (1 - m) + cream * 0.97 * m
    ln = int(0.88 * h)
    t[ln:ln + 4] = blue[ln:ln + 4]
    v = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    t = dusty(t, np.clip((0.30 - v) / 0.30, 0, 1) * (0.3 + 0.7 * noise(h, w, 18, 67)), 0.50)
    A[y0:y1, x0:x1] = dirt(t, 0.30, 66, power=1.6)
    # the neckband: the same blue, only a small check
    x0, y0, x1, y1, h, w = tile("neck")
    t = wool(h, w, 71)
    b = cloth(h, w, HEM, 73, period=4, thread=0.26, mottle=0.16, slub=0.18)
    yy, xx = np.mgrid[0:h, 0:w]
    m = ((yy > 0.12 * h) & (yy < 0.88 * h) & ~((yy > 0.36 * h) & (yy < 0.64 * h) & ((xx // 9) % 2 == 0)))[:, :, None]
    A[y0:y1, x0:x1] = dirt(np.where(m, b, t), 0.30, 74, power=1.8)
    # straps: the belt with its holes, then the thongs of his sandals. u along, v across
    for name, seed, c, wear in (("boot", 81, 1.22, 0.50), ("strap", 85, 1.15, 0.42)):
        x0, y0, x1, y1, h, w = tile(name)
        t = hide(h, w, P["leather"] * c, seed, crease=0.36, wear=wear)
        v = np.linspace(0, 1, h)[:, None]
        t *= (1 - 0.45 * np.exp(-v / 0.07) - 0.45 * np.exp(-(1 - v) / 0.07))[:, :, None]
        t = rubbed(t, (np.exp(-((v - 0.13) / 0.05) ** 2) + np.exp(-((v - 0.87) / 0.05) ** 2)) * np.ones((1, w)) * 0.7, 0.6)
        if name == "strap":
            for q in range(4, w - 4, 26):
                t[h // 2 - 2:h // 2 + 2, q:q + 4] *= 0.35
        A[y0:y1, x0:x1] = t
    # the scabbard: his father's, so the hide is dark and dry, split across and rubbed pale down its edges
    x0, y0, x1, y1, h, w = tile("scabbard")
    t = hide(h, w, P["leather"] * np.array([0.92, 0.86, 0.80]), 91, crease=0.50, wear=0.52)
    u = np.linspace(0, 1, w)[None, :] * np.ones((h, 1))
    t = rubbed(t, (np.abs(np.sin(2 * math.pi * u)) ** 10) * (0.4 + 0.6 * noise(h, w, 20, 92)), 0.55)
    r = np.random.default_rng(93)
    for _ in range(26):                                                                      # cracks
        q, a, n = int(r.uniform(0.03, 0.97) * h), int(r.uniform(0, 0.8) * w), int(r.uniform(0.08, 0.25) * w)
        t[q:q + 1, a:a + n] *= 0.55
    A[y0:y1, x0:x1] = t
    # the soles and the wide straps: scuffed, pale with dust low down
    x0, y0, x1, y1, h, w = tile("sandal")
    t = hide(h, w, P["leather"] * 1.12, 95, crease=0.40, wear=0.50)
    v = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    A[y0:y1, x0:x1] = dusty(t, 0.45 + 0.55 * noise(h, w, 22, 96), 0.22) * (0.86 + 0.18 * v)[:, :, None]
    # bronze: old and brown, a green bloom in the hollows, bright where a hand or a buckle rubs it
    x0, y0, x1, y1, h, w = tile("scarf")
    t = P["bronze"][None, None, :] * np.array([1.05, 0.96, 0.84]) * (0.62 + 0.72 * fbm(h, w, 101, (24, 9, 4)))[:, :, None]
    g = np.clip(fbm(h, w, 103, (30, 11, 4)) * 2.6 - 1.50, 0, 1)[:, :, None]
    t = t * (1 - 0.40 * g) + np.array([0.30, 0.33, 0.22]) * 0.40 * g
    b = np.clip(fbm(h, w, 105, (40, 12, 4)) * 2.4 - 1.35, 0, 1)[:, :, None]
    A[y0:y1, x0:x1] = t * (1 - 0.5 * b) + np.array([0.80, 0.66, 0.38]) * 0.5 * b
    # the grip: ivory gone yellow, brown in the grooves between its rings, a crack or two along it
    x0, y0, x1, y1, h, w = tile("staff")
    s = (np.arange(h)[:, None] / 42.0) % 1.0 * np.ones((1, w))
    t = P["ivory"][None, None, :] * (0.86 + 0.20 * fbm(h, w, 111, (30, 8, 3)))[:, :, None] * (0.45 + 0.60 * np.sin(math.pi * s) ** 0.45)[:, :, None]
    for q in (0.2, 0.55, 0.83):
        c = (q * w + 3 * noise(h, 1, 30, int(100 * q))[:, 0]).astype(int)
        t[np.arange(h), np.clip(c, 0, w - 1)] *= 0.62
    A[y0:y1, x0:x1] = dirt(t, 0.30, 113, power=1.5)
    x0, y0, x1, y1, h, w = tile("flap")
    t = hide(h, w, P["leather"] * 1.16, 63, crease=0.36, wear=0.40)
    stitch(t, 6, 6, w - 7, h - 7, P["leather"] * 0.45, gap=7, ln=4)
    A[y0:y1, x0:x1] = t
    x0, y0, x1, y1, h, w = tile("boots")
    A[y0:y1, x0:x1] = hide(h, w, P["leather"], 71, crease=0.40, wear=0.42)
    # the thread: turn on turn of it, laid at a slant. It is new: Ariadne only just gave it to him
    x0, y0, x1, y1, h, w = tile("thread")
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    s = (yy + 0.18 * xx + 1.6 * noise(h, w, 30, 121)) / 7.0
    f = np.sin(math.pi * (s % 1.0)) ** 0.7
    t = P["thread"] * np.array([0.94, 0.84, 0.86]) * ((0.42 + 0.72 * f) * (0.88 + 0.24 * noise(1, 400, 1, 123)[0][(s.astype(int) * 7) % 400]))[:, :, None]
    t *= (1 + 0.12 * np.sin((xx * 0.9 + yy * 0.5)))[:, :, None]                                # its own twist
    A[y0:y1, x0:x1] = t
    return np.clip(A, 0, 1)


def rust(h, w, seed):
    t = cloth(h, w, CLOAK, seed, period=4, thread=0.24, mottle=0.18, slub=0.24, twill=True)
    sun = np.clip(fbm(h, w, seed + 4, (70, 26, 9)) * 1.5 - 0.55, 0, 1)[:, :, None]            # faded by the sun, in patches
    return t * (1 - 0.24 * sun) + luma(t) * np.array([1.36, 1.08, 0.94]) * 0.24 * sun


def paint_cloak():
    """512 x 1024 RGBA, see CLOAK_V."""
    W, H = 512, 1024
    hb = int(H * CLOAK_V)
    rgb, a = np.zeros((H, W, 3), np.float32), np.ones((H, W), np.float32)
    rng = np.random.default_rng(31)
    t = rust(hb, W, 5)
    t *= (0.88 + 0.15 * np.sin(np.linspace(0, 2 * math.pi * 9, W) + 2.5 * noise(1, W, 46, 7)[0]))[None, :, None]
    v = np.linspace(0, 1, hb)[:, None] * np.ones((1, W))
    t = dusty(t, np.clip((0.26 - v) / 0.26, 0, 1) * (0.3 + 0.7 * fbm(hb, W, 9, (60, 20, 7))), 0.42)
    t = dirt(t, 0.34, 14, power=1.5)
    cut = (0.004 + 0.020 * noise(1, W, 40, 29)[0] + 0.012 * np.repeat(rng.random(W // 5 + 1), 5)[:W] + 0.008 * rng.random(W)) * hb        # a hem gone to threads here and there: a prince's cloak, not a beggar's
    rgb[:hb], a[:hb] = fray(t, cut, 0)
    hf = H - hb
    t = rust(hf, W, 25)
    yy, xx = np.mgrid[0:hf, 0:W].astype(np.float32)
    t *= (0.93 + 0.09 * np.sin(yy / hf * 34 + 4 * noise(hf, W, 70, 27)))[:, :, None]            # folds that run round him
    rgb[hb:] = dirt(t, 0.22, 26, power=1.6)
    return np.clip(np.dstack([rgb, a]), 0, 1)
