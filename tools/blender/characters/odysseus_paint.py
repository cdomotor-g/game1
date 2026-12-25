"""Odysseus's cloth, leather, rope and iron, painted in numpy with villager_paint.py's own helpers. Colours: docs/art/sheets/character-odysseus.md.
Row 0 of every tile is its bottom."""
import math

import numpy as np

import build_corin_vale as C
import villager_paint as VP
from villager_paint import cloth, dirt, hexc, hide, luma, patch, rubbed, stitch

noise, fbm = C.noise, C.fbm
PAL = {
    "coat": hexc("#66706A"), "linen": hexc("#D8CCB4"), "breeches": hexc("#6E654E"), "leather": hexc("#5A4230"), "scabbard": hexc("#4A3A30"),
    "blue": hexc("#5E6E7A"), "rust": hexc("#8C4A36"), "rope": hexc("#A98F68"), "iron": hexc("#6E6A62"), "dust": hexc("#8E8672"), "mud": hexc("#4A3C2C"),
}
COAT = np.array([1.08, 1.04, 0.95]) * PAL["coat"]          # held to the olive side: a plain grey turns blue in the game's light
# the hood has the bottom-left 512 px. build_corin_vale.py's main() asks for every one of the older names; what it dresses with "staff" and "satchel" is thrown away
TILES = {
    "linen": (0.0, 0.75, 0.5, 1.0), "vest": (0.5, 0.75, 1.0, 1.0), "breeches": (0.0, 0.5, 0.5, 0.75), "wrap": (0.5, 0.5, 1.0, 0.75),
    "boot": (0.5, 0.4375, 1.0, 0.5), "strap": (0.5, 0.375, 1.0, 0.4375), "scabbard": (0.5, 0.1875, 0.75, 0.375), "cuff": (0.75, 0.1875, 1.0, 0.375),
    "belt": (0.5, 0.0, 0.625, 0.1875), "scarf": (0.625, 0.0, 0.75, 0.1875), "staff": (0.75, 0.0, 0.875, 0.1875), "paper": (0.875, 0.0, 1.0, 0.1875), "satchel": (0.875, 0.0, 1.0, 0.1875),
}
COAT_V = 0.78                                              # the coat's picture: below this the body of it (v 0 the hem), above it the two shoulder flaps side by side


def tile(name):
    x0, y0, x1, y1 = [int(round(v * C.ATLAS)) for v in TILES[name]]
    return x0, y0, x1, y1, y1 - y0, x1 - x0


def wool(h, w, seed):
    t = cloth(h, w, COAT, seed, period=5, thread=0.34, mottle=0.18, slub=0.26, twill=True)
    t *= (0.88 + 0.22 * noise(1, w, 5, seed + 2)[0][None, :])[:, :, None]                 # long uneven threads, as drawn
    sun = np.clip(fbm(h, w, seed + 4, (70, 26, 9)) * 1.5 - 0.55, 0, 1)[:, :, None]
    return t * (1 - 0.20 * sun) + luma(t) * np.array([1.12, 1.10, 1.0]) * 0.20 * sun


def paint_atlas():
    A = np.full((C.ATLAS, C.ATLAS, 3), 0.4, np.float32)
    P = PAL
    # the sleeves: cream linen, soft creases round the arm
    x0, y0, x1, y1, h, w = tile("linen")
    t = cloth(h, w, P["linen"], 11, period=4, thread=0.24, mottle=0.08, slub=0.12)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t *= (0.93 + 0.09 * np.sin(yy / h * 62 + 5 * noise(h, w, 50, 13)))[:, :, None]
    A[y0:y1, x0:x1] = dirt(t, 0.30, 12, power=2.0)
    # the shirt: linen drawn in at the belt, folds running down to it. Front half, back half
    x0, y0, x1, y1, h, w = tile("vest")
    t = cloth(h, w, P["linen"], 21, period=4, thread=0.24, mottle=0.08, slub=0.12)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ax = np.where(xx / w < 0.5, xx / w - 0.25, xx / w - 0.75) / 0.9
    k = np.clip((1.40 - (0.909 + (yy / h - 0.05) / 0.9 * 0.691)) / 0.25, 0, 1)
    t *= (1 - 0.17 * k * (0.5 + 0.5 * np.sin(ax * 150 + 3.5 * noise(h, w, 34, 23))))[:, :, None]
    A[y0:y1, x0:x1] = dirt(t, 0.35, 22, power=2.0)
    # the trousers: the front on "breeches" (the patches), the back on "wrap". u: x, v: height, see build_odysseus.py trouser_uv
    for name, seed in (("breeches", 31), ("wrap", 41)):
        x0, y0, x1, y1, h, w = tile(name)
        t = cloth(h, w, P["breeches"], seed, period=4, thread=0.28, mottle=0.17, slub=0.20)
        t *= (0.90 + 0.12 * noise(1, w, 7, seed + 1)[0][None, :])[:, :, None]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        t *= (0.95 + 0.07 * np.sin(yy / h * 34 + 6 * noise(h, w, 60, seed + 3)))[:, :, None]
        if name == "breeches":                                                              # his right is x < 0, the left of the tile
            for cx, cy, pw, ph, col, sd in ((-0.086, 0.548, 0.084, 0.098, P["blue"], 1), (-0.103, 0.655, 0.055, 0.048, P["rust"], 2), (0.096, 0.560, 0.088, 0.094, P["rust"], 3)):
                u, v = 0.5 + cx * 2.35, (cy - 0.423) / 0.628 * 0.9 + 0.05
                du, dv = pw * 2.35 / 2, ph / 0.628 * 0.9 / 2
                patch(t, int((u - du) * w), int((v - dv) * h), int((u + du) * w), int((v + dv) * h), col, 300 + sd)
            c = int(0.5 * w)
            t[int(0.62 * h):, c - 1:c + 1] *= 0.55                                          # the seam at the front
        A[y0:y1, x0:x1] = dirt(t, 0.55, seed + 5, power=1.6)
    x0, y0, x1, y1, h, w = tile("cuff")
    t = cloth(h, w, P["breeches"] * 1.08, 44, period=4, thread=0.28, mottle=0.17, slub=0.20)
    A[y0:y1, x0:x1] = dirt(t, 0.35, 45, power=1.6)
    # straps: the belt with its holes, then the strap across the chest. u along, v across
    for name, seed in (("boot", 51), ("strap", 55)):
        x0, y0, x1, y1, h, w = tile(name)
        t = hide(h, w, P["leather"] * 1.12, seed, crease=0.30, wear=0.34)
        v = np.linspace(0, 1, h)[:, None]
        t *= (1 - 0.45 * np.exp(-v / 0.07) - 0.45 * np.exp(-(1 - v) / 0.07))[:, :, None]
        t = rubbed(t, np.exp(-((v - 0.13) / 0.05) ** 2) * np.ones((1, w)) * 0.6 + np.exp(-((v - 0.87) / 0.05) ** 2) * np.ones((1, w)) * 0.6, 0.5)
        for q in range(4, w - 4, 26):
            t[h // 2 - 2:h // 2 + 2, q:q + 4] *= 0.35
        A[y0:y1, x0:x1] = t
    # the scabbard: dark hide, a seam down its middle, worn at the edges
    x0, y0, x1, y1, h, w = tile("scabbard")
    t = hide(h, w, P["scabbard"] * 1.10, 61, crease=0.34, wear=0.36)
    A[y0:y1, x0:x1] = t
    # iron: dull, rust in the hollows
    x0, y0, x1, y1, h, w = tile("scarf")
    g = fbm(h, w, 71, (24, 9, 4))
    t = P["iron"][None, None, :] * (0.72 + 0.62 * g)[:, :, None]
    r = np.clip(fbm(h, w, 73, (30, 11, 4)) * 2.4 - 1.25, 0, 1)[:, :, None]
    A[y0:y1, x0:x1] = t * (1 - 0.55 * r) + P["rust"] * 0.75 * 0.55 * r
    # the wire grip: turns of wire over leather
    x0, y0, x1, y1, h, w = tile("staff")
    yy = np.arange(h)[:, None]
    s = (yy / 7.0) % 1.0
    t = P["leather"][None, None, :] * 0.75 + (np.sin(math.pi * s) ** 2)[:, :, None] * (P["iron"] - P["leather"] * 0.3) * 0.75
    A[y0:y1, x0:x1] = t * (0.9 + 0.2 * noise(h, w, 9, 82))[:, :, None]
    # rope: the twist repeats along the tile's height, so one tile can follow another
    x0, y0, x1, y1, h, w = tile("belt")
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    s = (yy / h * 3 + xx / w * 3) % 1.0
    t = P["rope"][None, None, :] * (0.50 + 0.62 * np.sin(math.pi * s) ** 0.6)[:, :, None]
    A[y0:y1, x0:x1] = t * (0.90 + 0.20 * noise(h, w, 3, 92))[:, :, None]
    x0, y0, x1, y1, h, w = tile("paper")
    A[y0:y1, x0:x1] = hide(h, w, P["leather"] * 1.05, 63, crease=0.30, wear=0.30)
    A[:512, :512] = paint_hood(512)
    return np.clip(A, 0, 1)


def paint_hood(size):
    keep = VP.PAL
    VP.PAL = dict(keep, cloak=COAT)
    img = VP.paint_hood(size)
    VP.PAL = keep
    return np.clip(img * 0.45 + wool(size, size, 91) * 0.55, 0, 1)


def paint_coat():
    """512 x 1024 RGBA. Below COAT_V: u from his left front edge round the back to his right, v 0 at the hem. Above: the shoulder flaps, u round the arm, v 0 at the frayed edge."""
    W, H = 512, 1024
    hb = int(H * COAT_V)
    rgb = np.zeros((H, W, 3), np.float32)
    a = np.ones((H, W), np.float32)
    rng = np.random.default_rng(31)
    t = wool(hb, W, 5)
    t = dirt(t, 0.62, 14, power=1.55)
    for x in (int(0.27 * W), int(0.73 * W)):                                                 # side seams
        t[:, x:x + 2] *= 0.62
        t[::7, x - 3:x + 5] *= 0.75
    patch(t, int(0.60 * W), int(0.30 * hb), int(0.70 * W), int(0.40 * hb), COAT * np.array([0.90, 0.86, 0.80]), 206)
    for xs in (0, W - 8):
        t[:, xs:xs + 8] *= 0.80
    cut = (0.010 + 0.052 * noise(1, W, 9, 29)[0] + 0.040 * rng.random(W) * (np.arange(W) % 3 > 0)) * H
    rgb[:hb], a[:hb] = fray(t, cut, 0)
    hf = H - hb
    for k in range(2):
        f = wool(hf, W // 2, 15 + 7 * k)
        f[-18:-15:2, ::3] = PAL["rust"] * 0.8                                                # the stitches that hold the flap on
        cut = (0.020 + 0.090 * noise(1, W // 2, 11, 39 + k)[0] + 0.060 * rng.random(W // 2)) * hf
        q, aa = fray(f, cut, 0)
        rgb[hb:, k * W // 2:(k + 1) * W // 2], a[hb:, k * W // 2:(k + 1) * W // 2] = q, aa
    return np.clip(np.dstack([rgb, a]), 0, 1)


def fray(t, cut, _):
    h = t.shape[0]
    f = np.arange(h)[:, None]
    a = (f > cut[None, :]).astype(np.float32)
    edge = np.clip((cut[None, :] + 16 - f) / 16.0, 0, 1) * (a > 0.5)
    return t * (1 - 0.40 * edge[:, :, None]) + PAL["dust"] * 0.40 * edge[:, :, None], a
