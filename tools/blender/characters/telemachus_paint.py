"""Telemachus's cloth, canvas, leather and iron, painted in numpy with villager_paint.py's own helpers. Colours: docs/art/sheets/character-telemachus.md.
Row 0 of every tile is its bottom."""
import math

import numpy as np

import build_corin_vale as C
from odysseus_paint import fray
from villager_paint import cloth, dirt, hexc, hide, luma, patch, rubbed, stitch

noise, fbm = C.noise, C.fbm
PAL = {
    "wool": hexc("#5F7068"), "linen": hexc("#D8CCB4"), "breeches": hexc("#6E654E"), "shin": hexc("#71808A"), "canvas": hexc("#A98F68"), "leather": hexc("#6B4A32"),
    "scabbard": hexc("#4A3A30"), "rust": hexc("#8C4A36"), "iron": hexc("#6E6A62"), "mud": hexc("#4A3C2C"),
}
WOOL = PAL["wool"] * np.array([1.23, 1.055, 0.945])          # held to the green side: a grey green turns blue in the game's light
SHIN = PAL["shin"] * np.array([1.02, 1.00, 0.95])
# build_corin_vale.py's main() asks for every one of the older names; what it dresses with "staff", "belt" and "satchel" is thrown away
TILES = {
    "linen": (0.0, 0.75, 0.5, 1.0), "vest": (0.5, 0.75, 1.0, 1.0), "breeches": (0.0, 0.5, 0.5, 0.75), "wrap": (0.5, 0.5, 1.0, 0.75),
    "cowl": (0.0, 0.3125, 0.5, 0.5), "pack": (0.0, 0.0, 0.5, 0.3125),
    "boot": (0.5, 0.4375, 1.0, 0.5), "strap": (0.5, 0.375, 1.0, 0.4375), "scabbard": (0.5, 0.1875, 0.75, 0.375), "boots": (0.75, 0.1875, 1.0, 0.375),
    "shin": (0.5, 0.0, 0.625, 0.1875), "scarf": (0.625, 0.0, 0.75, 0.1875), "staff": (0.75, 0.0, 0.875, 0.1875), "flap": (0.875, 0.0, 1.0, 0.1875),
}
TILES.update(belt=TILES["strap"], satchel=TILES["flap"], paper=TILES["flap"], cuff=TILES["breeches"])
CAPE_U = (0.36, 0.63)                                      # from here to here round the shoulder nothing hangs below it
CAPE_V = 0.70                                              # the cloak's picture: below this the front fall (left half) and the back fall (right half), v 0 the hem; above it the part over the arm


def tile(name):
    x0, y0, x1, y1 = [int(round(v * C.ATLAS)) for v in TILES[name]]
    return x0, y0, x1, y1, y1 - y0, x1 - x0


def wool(h, w, seed, across=False):
    t = cloth(h, w, WOOL, seed, period=4, thread=0.20, mottle=0.18, slub=0.24, twill=True)
    g = noise(h, 1, 5, seed + 2)[:, 0][:, None] if across else noise(1, w, 5, seed + 2)[0][None, :]
    t *= (0.93 + 0.12 * g)[:, :, None]
    sun = np.clip(fbm(h, w, seed + 4, (70, 26, 9)) * 1.5 - 0.55, 0, 1)[:, :, None]
    return t * (1 - 0.18 * sun) + luma(t) * np.array([1.10, 1.10, 1.02]) * 0.18 * sun


# ------------------------------------------------------------------ where things lie on the pack's tile: u goes round it (0.5 the middle of its back, more = his left), v up it
PACK_Z = (0.885, 1.405)
PACK_A = math.radians(140)


def pack_uv(a, z):
    return 0.5 + 0.48 * a / PACK_A, 0.03 + 0.94 * (z - PACK_Z[0]) / (PACK_Z[1] - PACK_Z[0])


def paint_atlas():
    A = np.full((C.ATLAS, C.ATLAS, 3), 0.4, np.float32)
    P = PAL
    # the sleeves, their rolls and the shirt's tail: cream linen
    x0, y0, x1, y1, h, w = tile("linen")
    t = cloth(h, w, P["linen"], 11, period=4, thread=0.24, mottle=0.08, slub=0.12)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t *= (0.94 + 0.08 * np.sin(yy / h * 62 + 5 * noise(h, w, 50, 13)))[:, :, None]
    lo = slice(int(0.34 * h), int(0.545 * h))                                               # the tail: folds that run down it, a stitched hem
    k = np.linspace(1.0, 0.0, lo.stop - lo.start)[:, None]
    t[lo, :w // 2] = cloth(lo.stop - lo.start, w // 2, P["linen"], 14, period=4, thread=0.24, mottle=0.08, slub=0.12)
    t[lo, :w // 2] *= (1 - 0.20 * (0.5 + 0.5 * np.sin(np.linspace(0, 60, w // 2) + 4 * noise(1, w // 2, 20, 15)[0]))[None, :] * (0.45 + 0.55 * k))[:, :, None]
    t[lo.start + 8:lo.start + 10, :w // 2:2] *= 0.72
    A[y0:y1, x0:x1] = dirt(t, 0.28, 12, power=2.0)
    # the shirt: folds running down to the belt. Front half, back half
    x0, y0, x1, y1, h, w = tile("vest")
    t = cloth(h, w, P["linen"], 21, period=4, thread=0.24, mottle=0.08, slub=0.12)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ax = np.where(xx / w < 0.5, xx / w - 0.25, xx / w - 0.75) / 0.9
    k = np.clip((1.42 - (0.909 + (yy / h - 0.05) / 0.9 * 0.691)) / 0.25, 0, 1)
    t *= (1 - 0.17 * k * (0.5 + 0.5 * np.sin(ax * 150 + 3.5 * noise(h, w, 34, 23))))[:, :, None]
    c = np.abs(ax) * (xx / w < 0.5) + 9 * (xx / w >= 0.5)
    t *= (1 - 0.30 * np.exp(-((c - 0.013) / 0.0016) ** 2) - 0.22 * np.exp(-(c / 0.0014) ** 2))[:, :, None]          # the placket down the front
    A[y0:y1, x0:x1] = dirt(t, 0.30, 22, power=2.0)
    # the trousers: the front on "breeches" (the patch), the back on "wrap"
    for name, seed in (("breeches", 31), ("wrap", 41)):
        x0, y0, x1, y1, h, w = tile(name)
        t = cloth(h, w, P["breeches"] * np.array([1.04, 1.03, 0.98]), seed, period=4, thread=0.28, mottle=0.17, slub=0.20)
        t *= (0.90 + 0.12 * noise(1, w, 7, seed + 1)[0][None, :])[:, :, None]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        low = np.clip((0.40 - yy / h) / 0.30, 0, 1)
        t *= (0.95 + 0.07 * np.sin(yy / h * 34 + 6 * noise(h, w, 60, seed + 3)) - 0.13 * low * (0.5 + 0.5 * np.sin(yy / h * 105 + 9 * noise(h, w, 40, seed + 7))))[:, :, None]       # crumpled where it gathers at the knee
        if name == "breeches":                                                              # his left is x > 0
            cx, cy, pw, ph = 0.112, 0.625, 0.082, 0.104
            u, v = 0.5 + cx * 2.35, (cy - 0.423) / 0.628 * 0.9 + 0.05
            du, dv = pw * 2.35 / 2, ph / 0.628 * 0.9 / 2
            patch(t, int((u - du) * w), int((v - dv) * h), int((u + du) * w), int((v + dv) * h), P["rust"], 303)
            c = int(0.5 * w)
            t[int(0.62 * h):, c - 1:c + 1] *= 0.55                                          # the seam at the front
        A[y0:y1, x0:x1] = dirt(t, 0.45, seed + 5, power=1.6)
    # straps: the belt with its holes, then the strap across the chest and the pack's. u along, v across
    for name, seed in (("boot", 51), ("strap", 55)):
        x0, y0, x1, y1, h, w = tile(name)
        t = hide(h, w, P["leather"] * 1.08, seed, crease=0.30, wear=0.34)
        v = np.linspace(0, 1, h)[:, None]
        t *= (1 - 0.45 * np.exp(-v / 0.07) - 0.45 * np.exp(-(1 - v) / 0.07))[:, :, None]
        t = rubbed(t, (np.exp(-((v - 0.13) / 0.05) ** 2) + np.exp(-((v - 0.87) / 0.05) ** 2)) * np.ones((1, w)) * 0.6, 0.5)
        for q in range(4, w - 4, 26):
            t[h // 2 - 2:h // 2 + 2, q:q + 4] *= 0.35
        A[y0:y1, x0:x1] = t
    x0, y0, x1, y1, h, w = tile("scabbard")
    A[y0:y1, x0:x1] = hide(h, w, P["scabbard"] * 1.10, 61, crease=0.34, wear=0.36)
    # the boots: brown hide, scuffed pale at the toe and muddy at the sole. Bottom fifth: the sole's edge
    x0, y0, x1, y1, h, w = tile("boots")
    t = hide(h, w, P["leather"] * np.array([0.90, 0.93, 0.96]), 71, crease=0.40, wear=0.42)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t *= (0.94 + 0.08 * np.sin(yy / h * 40 + 6 * noise(h, w, 40, 72)))[:, :, None]
    t = rubbed(t, np.clip(fbm(h, w, 73, (40, 14, 5)) * 1.8 - 0.8, 0, 1), 0.35)
    m = (np.clip((0.42 - yy / h) / 0.22, 0, 1) * (0.4 + 0.6 * noise(h, w, 14, 74)))[:, :, None] * 0.35
    t = t * (1 - m) + P["canvas"] * 0.75 * m
    t[:int(0.18 * h)] = hide(int(0.18 * h), w, P["mud"] * 0.85, 75, crease=0.3, wear=0.2)
    A[y0:y1, x0:x1] = t
    # the shin wraps: faded slate-blue bands, one lapped over the next
    x0, y0, x1, y1, h, w = tile("shin")
    t = cloth(h, w, SHIN, 77, period=4, thread=0.30, mottle=0.18, slub=0.22)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    s = (yy / h * 5) % 1.0
    t *= (1 - 0.42 * np.exp(-s / 0.09) + 0.08 * np.exp(-(1 - s) / 0.12))[:, :, None]
    A[y0:y1, x0:x1] = dirt(t, 0.35, 78, power=1.6)
    # iron: dull, rust in the hollows
    x0, y0, x1, y1, h, w = tile("scarf")
    t = P["iron"][None, None, :] * (0.72 + 0.62 * fbm(h, w, 71, (24, 9, 4)))[:, :, None]
    r = np.clip(fbm(h, w, 73, (30, 11, 4)) * 2.4 - 1.25, 0, 1)[:, :, None]
    A[y0:y1, x0:x1] = t * (1 - 0.45 * r) + P["rust"] * 0.75 * 0.45 * r
    # the grip: turns of dark leather
    x0, y0, x1, y1, h, w = tile("staff")
    s = (np.arange(h)[:, None] / 24.0 + np.arange(w)[None, :] / w) % 1.0
    A[y0:y1, x0:x1] = hide(h, w, P["leather"] * 0.86, 81, crease=0.3, wear=0.3) * (0.55 + 0.55 * np.sin(math.pi * s) ** 0.6)[:, :, None]
    x0, y0, x1, y1, h, w = tile("flap")
    t = hide(h, w, P["leather"] * 1.16, 63, crease=0.36, wear=0.40)
    stitch(t, 6, 6, w - 7, h - 7, P["leather"] * 0.45, gap=7, ln=4)
    A[y0:y1, x0:x1] = t
    x0, y0, x1, y1, h, w = tile("cowl")
    A[y0:y1, x0:x1] = wool(h, w, 91, across=True)
    x0, y0, x1, y1, h, w = tile("pack")
    A[y0:y1, x0:x1] = paint_pack(h, w)
    return np.clip(A, 0, 1)


def paint_pack(h, w):
    P = PAL
    t = cloth(h, w, P["canvas"], 101, period=5, thread=0.30, mottle=0.16, slub=0.18)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v, u = yy / h, xx / w
    fold = 0.5 + 0.5 * np.sin(u * 82 + 3 * noise(h, w, 40, 103))
    t *= (1 - 0.26 * fold * np.clip((v - 0.38) / 0.45, 0, 1) - 0.07 * fold)[:, :, None]           # gathered at the mouth
    for a in (-1.22, -0.42, 0.42, 1.22):                                                       # the seams of its gores
        q = 0.5 + 0.48 * a / PACK_A
        t *= (1 - 0.38 * np.exp(-((u - q) / 0.0035) ** 2))[:, :, None]
        c = int(q * w)
        t[::7, c - 4:c + 5] *= 0.80
    t *= (1 - 0.40 * np.exp(-((v - 0.135) / 0.008) ** 2))[:, :, None]                            # the seam round its foot
    t = dirt(t, 0.55, 104, power=1.4)
    pu, pv = pack_uv(0.78, 1.075)
    dw, dh = 0.060, 0.120
    patch(t, int((pu - dw) * w), int((pv - dh) * h), int((pu + dw) * w), int((pv + dh) * h), P["rust"], 305)
    return t


def paint_cloak():
    """512 x 1024 RGBA, see CAPE_V."""
    W, H = 512, 1024
    hb = int(H * CAPE_V)
    rgb, a = np.zeros((H, W, 3), np.float32), np.ones((H, W), np.float32)
    rng = np.random.default_rng(31)
    half = W // 2
    for k in range(2):
        t = wool(hb, half, 5 + 9 * k)
        t *= (0.90 + 0.13 * np.sin(np.linspace(0, 2 * math.pi * 6, half) + 2.5 * noise(1, half, 40, 7 + k)[0]))[None, :, None]
        t = dirt(t, 0.42, 14 + k, power=1.5)
        tooth = np.repeat(rng.random(half // 6 + 1), 6)[:half]                                     # torn into tongues of all lengths, and threads between them
        cut = (0.012 + 0.105 * noise(1, half, 34, 29 + k)[0] + 0.050 * tooth + 0.030 * rng.random(half)) * hb
        q, al = fray(t, cut, 0)
        edge = (3 + 7 * noise(hb, 1, 34, 41 + k)[:, 0]).astype(int)
        xx = np.arange(half)[None, :]
        al *= (xx > edge[:, None]) * (xx < half - 1 - np.roll(edge, 37)[:, None])
        rgb[:hb, k * half:(k + 1) * half], a[:hb, k * half:(k + 1) * half] = q, al
    hf = H - hb
    t = wool(hf, W, 25)
    t *= (0.92 + 0.11 * np.sin(np.linspace(0, 2 * math.pi * 9, W) + 2.5 * noise(1, W, 60, 27)[0]))[None, :, None]
    cut = (0.015 + 0.080 * noise(1, W, 26, 39)[0] + 0.045 * np.repeat(rng.random(W // 5 + 1), 5)[:W] + 0.02 * rng.random(W)) * hf
    u = np.linspace(0, 1, W)
    cut *= np.clip((u - CAPE_U[0]) / 0.02, 0, 1) * np.clip((CAPE_U[1] - u) / 0.02, 0, 1)                      # only where it hangs free, over the arm
    cut -= 1.0
    rgb[hb:], a[hb:] = fray(t, cut, 0)
    return np.clip(np.dstack([rgb, a]), 0, 1)
