"""Ariadne: every picture painted for her, one 1024 px atlas and one cut-out picture for the cloths with worn edges (the five tiers, the sash). Arrays are rows from the bottom, as Blender keeps them.
Colours: docs/art/sheets/character-ariadne.md. Age: established, a dress worn for a few summers: the dyes a little faded where the folds stand out, the hems dusty and coming to threads. The ball of thread is new.
"""
import math

import numpy as np
from PIL import Image

import athena_goddess_paint as P
import build_corin_vale as C
import penelope_paint as PP
import ariadne_cloth as K

N = 1024
P.TILES.clear()
P.TILES.update({k: tuple(q / N for q in v) for k, v in {                         # left, bottom, right, top in pixels
    "face": (0, 400, 416, 1024), "scalp": (416, 864, 736, 1024), "hands": (416, 534, 736, 864), "skin": (736, 832, 1024, 1024), "plait": (736, 534, 1024, 832), "eye": (416, 416, 512, 512), "cap": (512, 336, 1024, 534),
    "gown": (0, 0, 512, 400), "cuff": (512, 256, 768, 336), "curl": (768, 208, 1024, 336), "leather": (512, 128, 640, 256), "thread": (640, 128, 768, 256), "gold": (768, 128, 896, 208), "brow": (896, 128, 944, 208),
    "wisp": (944, 128, 960, 208), "cord": (960, 128, 1024, 208), "knot": (512, 0, 768, 128), "trim": (768, 64, 1024, 128)}.items()})
CLOTH = {"ochre": (0, 0, 1024, 136), "cream_a": (0, 136, 1024, 272), "rust": (0, 272, 1024, 408), "cream_b": (0, 408, 1024, 544), "slate": (0, 544, 1024, 680), "sash": (0, 688, 640, 848), "end0": (656, 688, 832, 1024), "end1": (848, 688, 1024, 1024)}
CLOTH = {k: tuple(q / N for q in v) for k, v in CLOTH.items()}
hexc = P.hexc
P.SKIN, P.HAIR = hexc("#A4714A"), hexc("#221C1A")
SKIN, HAIR = P.SKIN, P.HAIR
OCHRE, CREAM, RUST, SLATE, GOLD, THREAD, SHOE, DUST = map(hexc, ("#A8823E", "#D8CCB4", "#8C4A36", "#646F77", "#B0903C", "#A8322C", "#7E5A3C", "#8A7658"))
WORN = np.array([0.93, 0.88, 0.79], np.float32)                                  # undyed wool yellows with the summers
DYE = {"ochre": OCHRE * 1.04, "cream_a": CREAM * WORN, "rust": RUST, "cream_b": CREAM * WORN * 0.985, "slate": SLATE}
at = P.at


def cloth_at(tile, a, b, inset=1.5):
    u0, v0, u1, v1 = CLOTH[tile]
    i = inset / N
    a, b = min(1.0, max(0.0, a)), min(1.0, max(0.0, b))
    return (u0 + i + a * (u1 - u0 - 2 * i), v0 + i + b * (v1 - v0 - 2 * i))


def faded(a, high, amount=0.16):
    """sun and washing: the dye has gone from where the cloth stands out"""
    g = (a @ np.array([0.30, 0.59, 0.11], np.float32))[..., None]
    k = (amount * np.clip(high, 0, 1))[..., None]
    return a * (1 - k) + (g * 0.55 + np.array([0.80, 0.74, 0.62], np.float32) * 0.45) * k


def atlas(head, hands, hands_box, plain, brow, lids, lips, blush):
    A = np.zeros((N, N, 3), np.float32) + SKIN
    px = {k: tuple(int(round(q * N)) for q in v) for k, v in P.TILES.items()}

    def put(k, a):
        x0, y0, x1, y1 = px[k]
        assert a.shape[:2] == (y1 - y0, x1 - x0), (k, a.shape)
        A[y0:y1, x0:x1] = a
    size = lambda k: (px[k][3] - px[k][1], px[k][2] - px[k][0])
    lum = head[..., :3] @ np.array([0.30, 0.59, 0.11], np.float32)
    mean = float(np.median(lum[int(.70 * lum.shape[0]):int(.80 * lum.shape[0]), int(.10 * lum.shape[1]):int(.27 * lum.shape[1])]))
    h, w = size("face")
    a = P.to_skin(P.crop(head, 0, .34, .449, .996, w, h), mean, 1.0, 0.62)
    a = a * (1 - plain[..., None]) + SKIN * plain[..., None]
    a = a + (np.maximum(SKIN * 0.96, a) - a) * 0.55 * lids[..., None]
    a = a * (1 + (C.fbm(h, w, 5, (60, 24, 9, 3)) - 0.5)[..., None] * np.array([0.05, 0.09, 0.09], np.float32))
    a = a * (1 - blush[..., None] * np.array([0.02, 0.17, 0.19], np.float32))
    a = a * (1 - lips[..., None] * np.array([0.10, 0.34, 0.34], np.float32))
    a = a * (1 - 0.50 * brow[..., None]) + HAIR * 0.50 * brow[..., None]
    put("face", a)
    h, w = size("scalp")
    put("scalp", P.to_skin(P.crop(head, .45, .575, .995, .856, w, h), mean))
    h, w = size("hands")
    a = P.crop(hands, *hands_box, w, h)
    l2 = a @ np.array([0.30, 0.59, 0.11], np.float32)
    put("hands", P.to_skin(a, float(np.median(l2[l2 > 0.05]))))
    h, w = size("skin")
    put("skin", SKIN * (1 + 0.10 * (C.fbm(h, w, 3, (90, 40, 14, 4)) - 0.5))[..., None])
    # hair: black with a cold gleam, never one flat dark
    h, w = size("plait")
    put("plait", P.strands(h, w, HAIR * 1.30, 21, spread=0.62) + 0.006)
    h, w = size("cap")
    a = P.strands(h, w, HAIR * 1.12, 31, spread=0.55)
    v = np.linspace(0, 1, h)[:, None, None]                                      # v 1 is the hairline: it thins into her skin there
    a = a * (1 - 0.10 * np.clip((v - 0.90) / 0.1, 0, 1)) + SKIN * 0.10 * np.clip((v - 0.95) / 0.05, 0, 1)
    x = (np.arange(w) + 0.5) / w
    x = np.minimum(x, 1 - x)[None, :, None]                                      # the parting, from the middle of her brow to the crown
    part = np.clip(1.4 - x / (0.0026 + 0.004 * (1 - v)), 0, 1) * np.clip((v - 0.42) / 0.10, 0, 1)
    a = a * (1 - 0.62 * part) + SKIN * 0.66 * 0.62 * part
    put("cap", a)
    h, w = size("curl")                                                          # v: one half turn of a ringlet, bright where it comes round to the light
    a = P.strands(h, w, HAIR * 1.10, 51, spread=0.60)
    v = np.linspace(0, 1, h)[:, None]
    n = C.noise(1, w, 5, 53)[0][None, :]
    g = np.exp(-((v - 0.60 - 0.12 * (n - 0.5)) / 0.17) ** 2)
    put("curl", a * (0.52 + 0.75 * np.clip(v * 1.5, 0, 1))[..., None] + (g * (0.35 + 0.9 * n))[..., None] * np.array([0.100, 0.090, 0.086], np.float32))
    h, w = size("brow")
    a = P.strands(h, w, HAIR * 1.25, 41, spread=0.3)
    a[-h // 4:] = HAIR * 0.85 + SKIN * 0.15
    put("brow", a)
    h, w = size("wisp")
    put("wisp", P.strands(h, w, HAIR * 1.35, 43, spread=0.3))
    # the eye: dark brown, a warmer ring low in it
    h, w = size("eye")
    y, x = (np.mgrid[0:h, 0:w].astype(np.float32) + 0.5) / h
    r = np.hypot(x - 0.5, y - 0.5) / 0.23
    an = np.arctan2(y - 0.5, x - 0.5)
    white = np.array([0.83, 0.80, 0.76], np.float32) * (1 - 0.10 * np.clip(r - 1.2, 0, 1))[..., None]
    fib = 0.5 + 0.25 * np.sin(an * 23) + 0.25 * np.sin(an * 41 + 2)
    iris = hexc("#4A2E1A") * (0.80 + 0.36 * fib * np.clip(r, 0, 1) + 0.25 * np.clip(-(y - 0.5) / 0.2, 0, 1))[..., None]
    iris = iris * (1 - 0.55 * np.clip((r - 0.76) / 0.2, 0, 1))[..., None]
    s = lambda e, k=0.10: np.clip((r - e) / k + 0.5, 0, 1)[..., None]
    a = iris * (1 - s(1.0)) + white * s(1.0)
    put("eye", np.array([0.025, 0.022, 0.020]) * (1 - s(0.42)) + a * s(0.42))
    # bodice and sleeves
    h, w = size("gown")
    a = PP.wool(h, w, OCHRE, 61, 2, 0.12, 0.10)
    m = C.fbm(h, w, 63, (70, 30, 11))
    a = a * (0.90 + 0.20 * m)[..., None]
    x, y = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)       # the body's part is its upper half: gathers running up from the sash, and a few down from the neck
    wob = x + 0.010 * np.sin(y * 21 + x * 30) + 0.006 * np.sin(y * 47)
    cr = np.abs(np.sin(math.pi * (wob * 34 + 0.8 * np.sin(wob * 40)))) ** 0.6
    up = np.exp(-np.clip(y - 0.60, 0, 1) / (0.045 + 0.07 * C.noise(1, w, 9, 65)[0][None, :])) * (y > 0.50)
    dn = np.exp(-np.clip(0.88 - y, 0, 1) / 0.05) * (y > 0.70)
    a = a * (1 - (0.34 * up + 0.16 * dn) * (1 - cr))[..., None]
    put("gown", faded(a, C.fbm(h, w, 67, (120, 50)) * 0.9, 0.16))
    # the slate band of the sleeve: u round it, v along it from its gold line (1) to its hem (0)
    h, w = size("cuff")
    a = PP.wool(h, w, SLATE, 71, 2, 0.12, 0.10) * (0.90 + 0.20 * C.fbm(h, w, 73, (40, 15)))[..., None]
    a = faded(a, C.fbm(h, w, 75, (60, 25)), 0.18)
    x = np.arange(w)
    a[4:7, (x // 4) % 2 == 0] *= 0.70
    a[:3] = a[:3] * 0.6 + DUST * 0.2
    gold = GOLD * (0.78 + 0.34 * np.abs(np.sin(x * math.pi / 7)))[:, None]
    a[-9:-3] = gold[None] * np.array([0.75, 0.95, 1.10, 1.05, 0.90, 0.70], np.float32)[:, None, None]
    a[-3:] = OCHRE * 0.62
    put("cuff", a)
    h, w = size("trim")                                                          # the narrow slate edge round her neck
    a = PP.wool(h, w, SLATE, 77, 2, 0.12, 0.10)
    x = np.arange(w)
    a[6:9, (x // 4) % 2 == 0] *= 0.72
    a[-9:-6, (x // 4) % 2 == 0] *= 0.72
    put("trim", a)
    h, w = size("leather")
    put("leather", C.leather(h, w, SHOE, 81) * (0.90 + 0.22 * C.fbm(h, w, 83, (30, 12)))[..., None])
    h, w = size("cord")
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    put("cord", (hexc("#5A4028")[None, None] * (0.75 + 0.45 * np.abs(np.sin((x * 0.5 + y) * math.pi / 8)))[..., None]))
    h, w = size("gold")                                                          # a twisted band: light on each turn
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    tw = np.abs(np.sin((x * 0.9 + y) * math.pi / 13))
    put("gold", GOLD * (0.62 + 0.62 * tw ** 0.8)[..., None] * (0.92 + 0.16 * C.noise(h, w, 6, 87))[..., None])
    h, w = size("thread")                                                        # new, and brighter than anything she wears
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    s = (y + 0.10 * x) / 7.0
    f = np.abs(np.sin(np.pi * s)) ** 0.7
    put("thread", THREAD * np.array([1.0, 0.88, 0.90]) * ((0.40 + 0.74 * f) * (0.88 + 0.24 * C.noise(1, 400, 1, 123)[0][(s.astype(int) * 7) % 400]))[..., None])
    h, w = size("knot")
    a = PP.wool(h, w, RUST, 91, 2, 0.12, 0.10)
    y = np.linspace(0, 1, h)[:, None] + 0.04 * np.sin(np.linspace(0, 9, w))[None, :]
    put("knot", a * (0.66 + 0.42 * np.abs(np.sin(np.pi * y * 5)) ** 0.7)[..., None])
    return np.clip(A, 0, 1)


def cloths():
    rgb = np.zeros((N, N, 3), np.float32) + SLATE
    al = np.ones((N, N), np.float32)
    px = {k: tuple(int(round(q * N)) for q in v) for k, v in CLOTH.items()}
    for k, t in enumerate(K.TIERS):
        x0, y0, x1, y1 = px[t[0]]
        h, w = y1 - y0, x1 - x0
        u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
        a = PP.wool(h, w, DYE[t[0]], 111 + k, 1, 0.10, 0.09)
        pl = K.pleat(k, u, v)
        fine = 0.5 + 0.5 * np.sin(TAU * (u * t[6] * 3.0 + 0.8 * np.sin(u * TAU * 5 + k) + 0.10 * np.sin(v * 5 + u * 90)))       # small creases between the pleats, dying out toward the hem
        deep = (0.30 if k else 0.20) + 0.14 * np.clip(v / 0.8, 0, 1)
        a *= (1 - deep + (deep + 0.06) * np.clip(pl * 1.25, 0, 1))[..., None]
        a *= (0.94 + 0.09 * fine * (0.35 + 0.65 * v))[..., None]
        a *= (0.93 + 0.14 * C.fbm(h, w, 121 + k, (90, 36, 12)))[..., None]
        a = faded(a, pl * (0.4 + 0.8 * C.fbm(h, w, 127 + k, (70, 26))), 0.20)
        n = C.noise(h, w, 24, 131 + k)
        rise = np.interp(k, [0, 4], [0.16, 0.42])                                # the lower the tier, the more dust its hem has taken up
        d = np.clip(1 - v / rise, 0, 1) * (0.35 + 0.9 * n) * np.interp(k, [0, 4], [0.22, 0.46])
        a = a * (1 - d[..., None]) + DUST * (0.62 + 0.2 * k / 4) * d[..., None]
        x = np.arange(w)
        for q in (8, 9):                                                       # the hem is turned up once and stitched
            a[q, (x // 3) % 2 == 0] *= 0.62
        a[10] *= 0.88
        b = np.ones((h, w), np.float32)
        cut = PP.fray(b, 1, 0, 3.2, 151 + k, 1)
        edge = (np.arange(h)[:, None] < (cut + 2)[None, :])
        a = np.where(edge[..., None], a * 0.74, a)
        rgb[y0:y1, x0:x1], al[y0:y1, x0:x1] = a, b
    # the sash: u round her from the middle of her back, v up; the pleats are the shape's own
    x0, y0, x1, y1 = px["sash"]
    h, w = y1 - y0, x1 - x0
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    a = PP.wool(h, w, RUST, 161, 2, 0.12, 0.10)
    f = K.wraps(math.pi + TAU * u, v)
    a *= (0.56 + 0.50 * f)[..., None] * (0.92 + 0.16 * C.fbm(h, w, 163, (70, 26, 9)))[..., None]
    rgb[y0:y1, x0:x1] = faded(a, f * C.fbm(h, w, 167, (60, 24)), 0.18)
    for k in (0, 1):                                                             # its two ends, v 1 at the knot
        x0, y0, x1, y1 = px["end%d" % k]
        h, w = y1 - y0, x1 - x0
        u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
        a = PP.wool(h, w, RUST, 171 + k, 2, 0.12, 0.10)
        f = K.end_fold(u * 2 - 1, 1 - v, k)
        a *= (0.62 + 0.44 * f)[..., None] * (0.92 + 0.16 * C.fbm(h, w, 175 + k, (60, 24, 9)))[..., None]
        a = faded(a, f * C.fbm(h, w, 177 + k, (50, 20)), 0.18)
        d = np.clip(1 - v / 0.16, 0, 1) * (0.3 + 0.8 * C.noise(h, w, 16, 179 + k))
        a = a * (1 - 0.22 * d[..., None]) + DUST * 0.7 * 0.22 * d[..., None]
        x = np.arange(w)
        a[10:12, (x // 3) % 2 == 0] *= 0.66
        a[:, :3] *= 0.8
        a[:, -3:] *= 0.8
        b = np.ones((h, w), np.float32)
        PP.fray(b, 1, 0, 4, 181 + k, 1)
        rgb[y0:y1, x0:x1], al[y0:y1, x0:x1] = a, b
    return np.dstack([np.clip(rgb, 0, 1), (al > 0.5).astype(np.float32)])


TAU = 2 * math.pi
