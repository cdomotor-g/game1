"""Old Mentor's cloth, leather and wood (Athena in disguise), painted in numpy with villager_paint.py's own helpers.
Colours come from docs/art/sheets/character-athena-mentor.md. Row 0 of every tile is its bottom."""
import math

import numpy as np

import build_corin_vale as C
import villager_paint as VP
from villager_paint import cloth, dirt, hexc, hide, luma, patch, rubbed, stitch

noise, fbm = C.noise, C.fbm
PAL = {
    "cloak": hexc("#5C6462"), "rust": hexc("#8C4A36"), "brown": hexc("#7B6247"), "tunic": hexc("#7A6248"), "breeches": hexc("#6E5A42"),
    "linen": hexc("#D8CCB4"), "rag": hexc("#64696A"), "patch": hexc("#7C5341"), "leather": hexc("#5A4230"), "scarf": hexc("#8C4A36"), "staff": hexc("#8A6A48"),
    "rope": hexc("#8E7A58"), "dust": hexc("#857E70"), "mud": hexc("#4A3C2C"), "hair": hexc("#A39C90"),
}
# hood: bottom-left 512 px. "satchel" is only there because build_corin_vale.py's main() asks for it (that satchel is thrown away)
TILES = {
    "linen": (0.0, 0.75, 0.5, 1.0), "vest": (0.5, 0.75, 1.0, 1.0), "breeches": (0.0, 0.5, 0.5, 0.75), "wrap": (0.5, 0.5, 1.0, 0.75),
    "boot": (0.5, 0.3125, 1.0, 0.5), "skirt": (0.5, 0.1875, 1.0, 0.3125), "scarf": (0.5, 0.0, 0.625, 0.1875), "staff": (0.625, 0.0, 0.75, 0.1875),
    "belt": (0.75, 0.0, 0.875, 0.1875), "paper": (0.875, 0.0, 1.0, 0.1875), "satchel": (0.875, 0.0, 1.0, 0.1875),
}


def tile(name):
    x0, y0, x1, y1 = [int(round(v * C.ATLAS)) for v in TILES[name]]
    return x0, y0, x1, y1, y1 - y0, x1 - x0


def round_patch(img, cx, cy, rx, ry, col, seed):
    """A round scrap sewn on: its own weave, a dark folded edge, big stitches."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wob = 1 + 0.05 * np.sin(np.arctan2(yy - cy, xx - cx) * 5 + seed)
    r = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) / wob
    p = cloth(h, w, col, seed, period=6, thread=0.28, mottle=0.14)
    img[r < 1] = p[r < 1]
    img[(r >= 0.93) & (r < 1.05)] *= 0.60
    ang = np.arctan2((yy - cy) / ry, (xx - cx) / rx)
    st = (np.abs(r - 0.86) < 0.045) & (np.sin(ang * 16) > 0.1)
    img[st] = col * 0.48


def tunic_cloth(h, w, seed):
    return cloth(h, w, PAL["tunic"], seed, period=6, thread=0.30, mottle=0.16, slub=0.20)


def paint_atlas():
    A = np.full((C.ATLAS, C.ATLAS, 3), 0.4, np.float32)
    P = PAL
    # the shirt's sleeves
    x0, y0, x1, y1, h, w = tile("linen")
    t = cloth(h, w, P["linen"], 11, period=4, thread=0.24, mottle=0.08, slub=0.12)
    t *= (0.80 + 0.20 * np.linspace(0, 1, h)[:, None, None])
    for k in range(5):
        yy = int(h * (0.84 + 0.025 * k))
        t[yy:yy + 2, w // 2:, :] *= 0.74
    A[y0:y1, x0:x1] = dirt(t, 0.35, 12, power=2.0)

    # the tunic: rough brown wool, no sleeves, his left side crossed over his right, linen at the neck
    x0, y0, x1, y1, h, w = tile("vest")
    wool = tunic_cloth(h, w, 21)
    lin = cloth(h, w, P["linen"], 12, period=4, thread=0.24, mottle=0.08)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    z = 0.909 + (yy / h - 0.05) / 0.9 * (1.60 - 0.909)
    half = xx / w < 0.5
    ax = np.where(half, (xx / w - 0.25) / 0.9, (xx / w - 0.75) / 0.9)
    cross = 0.095 - (1.50 - z) * 0.62                                    # the upper edge of the left side: from his left collar down to his right hip
    under = -0.085 + (1.50 - z) * 0.50                                   # the right side's own edge, seen only above the crossing
    vee = half & (ax > under) & (ax < cross) & (z > 1.24)
    shoulder = (np.abs(ax) > 0.195) & (z > 1.33)
    shirt = vee | shoulder | (~half & (z > 1.55))
    wool *= (0.82 + 0.18 * np.linspace(0, 1, h)[:, None, None])
    d = np.where(half, ax - cross, 9)
    shade = 1 - 0.42 * np.exp(-np.clip(-d, 0, None) / 0.012) * (d < 0) + 0.16 * np.exp(-((d - 0.008) / 0.006) ** 2)
    folds = 1 - 0.10 * (0.5 + 0.5 * np.sin((d + 0.02) * 95 + 2 * noise(h, w, 40, 7))) * half * (d > 0) * np.exp(-np.clip(d, 0, 9) / 0.10)
    wool *= (shade * folds)[:, :, None]
    band = half & (d > 0.012) & (d < 0.016) & ((yy.astype(int) // 5) % 2 == 0)
    wool[band] *= 0.55
    t = np.where(shirt[:, :, None], lin, wool)
    edge = (shirt != np.roll(shirt, 1, 0)) | (shirt != np.roll(shirt, 1, 1))
    t = np.where(edge[:, :, None], t * 0.55, t)
    A[y0:y1, x0:x1] = dirt(t, 0.30, 22, power=2.0)

    # the tunic's skirt: the same wool in soft pleats, worn pale on their crests, mud at the hem
    x0, y0, x1, y1, h, w = tile("skirt")
    t = tunic_cloth(h, w, 24)
    u = np.linspace(0, 1, w)[None, :]
    pl = 0.5 + 0.5 * np.sin(2 * math.pi * 22 * u + 3 * noise(1, w, 60, 25)[0][None, :])
    v = np.linspace(0, 1, h)[:, None]
    t *= (0.84 + 0.20 * pl * (0.6 + 0.4 * v))[:, :, None]
    t[int(h * 0.10):int(h * 0.10) + 1, ::2] *= 0.6
    A[y0:y1, x0:x1] = dirt(t, 0.65, 26, dust=P["mud"] * 1.4, power=1.5)

    # breeches, plain, one round rust patch on the right knee
    x0, y0, x1, y1, h, w = tile("breeches")
    t = cloth(h, w, P["breeches"], 31, period=4, thread=0.22, mottle=0.14)
    t *= (0.82 + 0.18 * np.linspace(0, 1, h)[:, None, None])
    round_patch(t, w * 0.345, h * 0.215, w * 0.055, h * 0.085, P["rust"], 33)
    A[y0:y1, x0:x1] = dirt(t, 0.6, 35, power=1.7)

    # the rags round his shins: strips of faded grey-blue wool wound slantwise, edges frayed
    x0, y0, x1, y1, h, w = tile("wrap")
    t = cloth(h, w, P["rag"], 41, period=5, thread=0.28, mottle=0.16, slub=0.18)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    s = (yy / h * 7 + 0.05 * noise(h, w, 24, 43)) % 1.0                    # seven turns, each darker where it goes under the next (build_athena_mentor.py shins)
    t *= (1.04 - 0.48 * np.exp(-s / 0.10) + 0.14 * np.exp(-((s - 0.86) / 0.08) ** 2))[:, :, None]
    tint = (np.floor(yy / h * 7) % 3)[:, :, None]
    t *= np.where(tint == 1, 1.08, np.where(tint == 2, 0.93, 1.0))
    A[y0:y1, x0:x1] = dirt(t, 0.55, 42, dust=P["mud"] * 1.4, power=1.4)

    # old laced boots to just above the ankle, scuffed pale at the toe
    x0, y0, x1, y1, h, w = tile("boot")
    t = hide(h, w, P["leather"] * 1.12, 51, crease=0.34, wear=0.34)
    t *= (0.80 + 0.20 * np.linspace(0, 1, h)[:, None, None])
    vv = np.linspace(0, 1, h)[:, None]
    toe = np.exp(-((vv - 0.28) / 0.12) ** 2) * np.clip(fbm(h, w, 52, (30, 10, 4)) * 2.2 - 0.6, 0, 1)
    t = rubbed(t, np.clip(toe, 0, 1), 0.8)
    for k in range(5):
        r = int(h * (0.52 + 0.085 * k))
        t[r:r + 3, int(w * 0.19):int(w * 0.31)] = hexc("#8C7857")
        t[r + 3:r + 4, int(w * 0.19):int(w * 0.31)] *= 0.5
    t[: int(h * 0.10)] *= 0.62                                          # the sole
    A[y0:y1, x0:x1] = dirt(t, 0.6, 54, dust=P["mud"] * 1.4, power=1.4)

    x0, y0, x1, y1, h, w = tile("scarf")
    t = cloth(h, w, P["scarf"], 71, period=6, thread=0.34, mottle=0.16, slub=0.22)
    t *= (0.92 + 0.12 * np.sin(np.linspace(0, 2 * math.pi * 5, w))[None, :])[:, :, None]
    A[y0:y1, x0:x1] = t

    # the staff: a plain branch, long grain, dark knots, worn where the hand holds it
    x0, y0, x1, y1, h, w = tile("staff")
    g = noise(h, w, 40, 81)
    g2 = noise(1, w, 3, 82)[0]
    t = P["staff"][None, None, :] * (0.72 + 0.50 * (0.4 * g + 0.6 * g2[None, :]))[:, :, None]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for cx, cy in ((0.3, 0.16), (0.7, 0.33), (0.25, 0.63), (0.6, 0.78), (0.4, 0.92)):
        r = np.sqrt(((xx / w - cx) / 0.16) ** 2 + ((yy / h - cy) / 0.030) ** 2)
        t *= (1 - 0.50 * np.exp(-r ** 2) + 0.18 * np.exp(-((r - 1.5) / 0.3) ** 2))[:, :, None]
    t *= (0.95 - 0.35 * np.exp(-np.linspace(0, 1, h) / 0.10))[:, None, None]
    A[y0:y1, x0:x1] = t

    # rope: the twist repeats along the tile's height, so one tile can follow another
    x0, y0, x1, y1, h, w = tile("belt")
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    s = (yy / h * 3 + xx / w * 3) % 1.0
    t = P["rope"][None, None, :] * (0.55 + 0.60 * np.sin(math.pi * s) ** 0.6)[:, :, None]
    t *= (0.90 + 0.20 * noise(h, w, 3, 92))[:, :, None]
    A[y0:y1, x0:x1] = t

    # the pouch: a flap over a small bag, a thong
    x0, y0, x1, y1, h, w = tile("paper")
    t = hide(h, w, P["leather"] * 1.15, 61, crease=0.30, wear=0.30)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    lip = 0.42 + 0.10 * np.abs(xx / w - 0.5) * 2
    t *= (1 - 0.55 * np.exp(-np.clip(lip - yy / h, 0, 1) / 0.03) * (yy / h < lip))[:, :, None]
    t = rubbed(t, np.exp(-np.abs(yy / h - lip) / 0.012) * 0.8, 0.5)
    stitch(t, 8, 8, w - 9, h - 9, P["rope"] * 0.8, gap=8, ln=4)
    t[int(h * 0.34):int(h * 0.56), int(w * 0.48):int(w * 0.52)] = P["rope"] * 0.9
    A[y0:y1, x0:x1] = dirt(t, 0.4, 62, power=1.6)
    return np.clip(A, 0, 1)


def paint_cloak():
    """512 x 1024 RGBA. u from the left front edge round the back to the right; v 0 at the hem. Rough blue-grey wool, square rust and brown patches, a ragged hem."""
    W, H = 512, 1024
    rgb = cloth(H, W, PAL["cloak"], 5, period=6, thread=0.30, mottle=0.16, slub=0.20, twill=True)
    rgb *= (0.90 + 0.18 * noise(1, W, 6, 17)[0][None, :])[:, :, None]
    fold = 0.5 + 0.5 * np.sin(np.linspace(0, 2 * math.pi * 7, W) + 2 * noise(1, W, 30, 3)[0])
    rgb *= (0.90 + 0.10 * fold[None, :])[:, :, None]
    sun = np.clip(fbm(H, W, 9, (80, 30, 10)) * 1.5 - 0.55, 0, 1)[:, :, None]
    rgb = rgb * (1 - 0.18 * sun) + luma(rgb) * 1.08 * 0.18 * sun
    rgb = dirt(rgb, 0.60, 14, power=1.55)
    rust, br = PAL["patch"], PAL["brown"]
    for cu, cv, pw, ph, col, sd in ((0.80, 0.90, 0.10, 0.085, rust, 1), (0.44, 0.63, 0.085, 0.085, rust, 2), (0.57, 0.49, 0.10, 0.09, br, 3),
                                    (0.40, 0.36, 0.09, 0.10, br * 0.9, 4), (0.56, 0.24, 0.10, 0.10, rust * 0.92, 5)):
        patch(rgb, int((cu - pw / 2) * W), int((cv - ph / 2) * H), int((cu + pw / 2) * W), int((cv + ph / 2) * H), col, 200 + sd)
    for xs in (0, W - 9):
        rgb[:, xs:xs + 9] *= 0.84
    for y in range(0, H, 9):                                              # a rough whipped edge, not a tailor's hem
        rgb[y:y + 4, 6:9] *= 0.55
        rgb[y:y + 4, W - 9:W - 6] *= 0.55
    cut = (0.012 + 0.085 * noise(1, W, 5, 29)[0] + 0.055 * np.random.default_rng(31).random(W)) * H
    f = np.arange(H)[:, None]
    a = (f > cut[None, :]).astype(np.float32)
    edge = np.clip((cut[None, :] + 18 - f) / 18.0, 0, 1) * (a > 0.5)
    rgb = rgb * (1 - 0.35 * edge[:, :, None]) + PAL["dust"] * 0.35 * edge[:, :, None]
    return np.clip(np.dstack([rgb, a]), 0, 1)


def paint_hood(size):
    """villager_paint.py's hood in this cloak's wool, with one rust patch at the back."""
    keep = VP.PAL
    VP.PAL = dict(keep, cloak=PAL["cloak"])
    img = VP.paint_hood(size)
    VP.PAL = keep
    s = size
    patch(img, int(0.42 * s), int(0.19 * s), int(0.54 * s), int(0.36 * s), PAL["patch"], 231)
    return np.clip(img, 0, 1)
