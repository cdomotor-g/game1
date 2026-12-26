"""Penelope: every picture painted for her, one 1024 px atlas and one cut-out picture for the cloths with ragged edges (apron, shawl, fringe). Arrays are rows from the bottom, as Blender keeps them."""
import math

import numpy as np
from PIL import Image, ImageDraw

import athena_goddess_paint as P
import build_corin_vale as C
import penelope_cloth as K

N = 1024
P.TILES.clear()
P.TILES.update({k: tuple(q / N for q in v) for k, v in {                         # left, bottom, right, top in pixels
    "face": (0, 400, 416, 1024), "scalp": (416, 864, 736, 1024), "hands": (416, 534, 736, 864), "skin": (736, 832, 1024, 1024), "plait": (736, 534, 1024, 832), "eye": (416, 416, 512, 512), "cap": (512, 336, 1024, 534),
    "skirt": (0, 0, 512, 400), "gown": (512, 0, 832, 336), "cuff": (832, 208, 1024, 336), "leather": (832, 80, 960, 208), "brow": (960, 80, 1008, 208), "wisp": (1008, 80, 1024, 208), "cord": (832, 0, 1024, 80)}.items()})
CLOTH = {k: tuple(q / N for q in v) for k, v in {"shawl": (0, 656, 1024, 1024), "apron": (0, 0, 640, 640), "fringe": (656, 0, 1024, 128), "tail": (656, 144, 1024, 400), "bib": (656, 416, 1024, 640)}.items()}
hexc = P.hexc
P.SKIN, P.HAIR = hexc("#C49675"), hexc("#46362C")
SKIN, HAIR = P.SKIN, P.HAIR
GREY, GOWN, LINEN, APRON, SHAWL, SHOE, SLATE = map(hexc, ("#9A9084", "#616B70", "#DDD0B6", "#C2AC86", "#8A3E2E", "#6B4A32", "#5F6B73"))
at = P.at


def cloth_at(tile, a, b, inset=2.0):
    u0, v0, u1, v1 = CLOTH[tile]
    i = inset / N
    a, b = min(1.0, max(0.0, a)), min(1.0, max(0.0, b))
    return (u0 + i + a * (u1 - u0 - 2 * i), v0 + i + b * (v1 - v0 - 2 * i))


def grey_locks(a, seed, places, along=0):
    """whole locks gone grey, lying with the hair (up the tile); places: (u, breadth, strength)"""
    h, w = a.shape[:2]
    x = (np.arange(w) + 0.5) / w
    y = np.linspace(0, 1, h)[:, None]
    n = C.noise(max(8, h // 24), w, 2, seed)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    k = np.zeros((h, w), np.float32)
    for u, b, s in places:
        d = np.abs(x[None, :] - u - 0.004 * np.sin(y * 9 + u * 50)) / b
        k = np.maximum(k, s * np.clip(1.4 - d * 1.4, 0, 1) * (0.35 + 0.9 * n))
    return a * (1 - k[..., None]) + GREY * (0.75 + 0.4 * n[..., None]) * k[..., None]


def wool(h, w, base, seed, fine=2, grain=0.10, warp=0.08):
    a = C.weave(h, w, base, seed, fine, warp, grain)
    fleck = C.noise(h, w, 2, seed + 21)
    return a * (1 + 0.10 * (fleck - 0.5))[..., None]


def atlas(head, hands, hands_box, plain, brow, lids, lines, blush, sunk):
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
    a = P.to_skin(P.crop(head, 0, .34, .449, .996, w, h), mean, 0.95, 0.66)
    a = a * (1 - plain[..., None]) + SKIN * plain[..., None]
    a = a + (np.maximum(SKIN * 0.97, a) - a) * 0.72 * lids[..., None]
    m = C.fbm(h, w, 5, (60, 24, 9, 3))                                           # weathered: never one even colour
    a = a * (1 + (m - 0.5)[..., None] * np.array([0.10, 0.20, 0.20], np.float32))
    a = a * (1 - blush[..., None] * np.array([0.03, 0.24, 0.26], np.float32))
    a = a * (1 - sunk[..., None] * np.array([0.20, 0.27, 0.27], np.float32))
    a = a * (1 - lines[..., None] * np.array([0.34, 0.44, 0.46], np.float32))
    a = a * (1 - 0.30 * brow[..., None]) + HAIR * 0.80 * 0.30 * brow[..., None]
    put("face", a)
    h, w = size("scalp")
    put("scalp", P.to_skin(P.crop(head, .45, .575, .995, .856, w, h), mean))
    h, w = size("hands")
    a = P.crop(hands, *hands_box, w, h)
    l2 = a @ np.array([0.30, 0.59, 0.11], np.float32)
    put("hands", P.to_skin(a, float(np.median(l2[l2 > 0.05]))))
    h, w = size("skin")
    m = C.fbm(h, w, 3, (90, 40, 14, 4))
    put("skin", SKIN * (1 + 0.10 * (m - 0.5))[..., None])
    h, w = size("plait")
    put("plait", grey_locks(P.strands(h, w, HAIR * 1.50, 21, spread=0.46), 5, [(0.10, 0.025, 0.55), (0.24, 0.05, 0.75), (0.45, 0.02, 0.45), (0.58, 0.03, 0.6), (0.76, 0.05, 0.75), (0.92, 0.02, 0.5)]))
    h, w = size("cap")
    a = P.strands(h, w, HAIR * 1.20, 31, spread=0.46)
    a = grey_locks(a, 7, [(0.052, 0.010, 0.75), (0.118, 0.012, 0.80), (0.150, 0.006, 0.6), (0.262, 0.008, 0.45), (0.420, 0.008, 0.4), (0.965, 0.007, 0.6), (0.893, 0.012, 0.80), (0.850, 0.007, 0.6), (0.730, 0.008, 0.45)])
    v = np.linspace(0, 1, h)[:, None, None]                                      # v 1 is the hairline: it thins into her skin there
    a = a * (1 - 0.22 * np.clip((v - 0.90) / 0.1, 0, 1))
    put("cap", a)
    h, w = size("brow")
    a = P.strands(h, w, HAIR * 1.12, 41, spread=0.3)
    a[-h // 4:] = HAIR * 0.55 + SKIN * 0.45                                      # her lashes: soft, never a drawn line
    put("brow", a)
    h, w = size("wisp")
    put("wisp", P.strands(h, w, HAIR * 1.75, 43, spread=0.3))
    # the eye: white, a clear hazel iris (brown by the pupil, green-grey at the edge)
    h, w = size("eye")
    y, x = (np.mgrid[0:h, 0:w].astype(np.float32) + 0.5) / h
    r = np.hypot(x - 0.5, y - 0.5) / 0.22
    an = np.arctan2(y - 0.5, x - 0.5)
    white = np.array([0.82, 0.79, 0.75], np.float32) * (1 - 0.10 * np.clip(r - 1.2, 0, 1))[..., None]
    fib = 0.5 + 0.25 * np.sin(an * 23) + 0.25 * np.sin(an * 41 + 2)
    t = np.clip((r - 0.45 - 0.10 * fib) / 0.35, 0, 1)[..., None]
    iris = (hexc("#8A5F30") * (1 - t) + hexc("#7C7D52") * t) * (0.86 + 0.30 * fib * np.clip(r, 0, 1))[..., None]
    iris = iris * (1 - 0.58 * np.clip((r - 0.76) / 0.2, 0, 1))[..., None]
    s = lambda e, k=0.10: np.clip((r - e) / k + 0.5, 0, 1)[..., None]
    a = iris * (1 - s(1.0)) + white * s(1.0)
    put("eye", np.array([0.03, 0.03, 0.03]) * (1 - s(0.40)) + a * s(0.40))
    # the gown
    h, w = size("skirt")
    a = wool(h, w, GOWN, 51)
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    a = a * (0.70 + 0.36 * K.fold(u, v))[..., None]
    a *= (1 + 0.05 * (C.noise(3, w, 7, 53)[0][None, :] - 0.5))[..., None]
    dust = np.clip(1 - v / 0.12, 0, 1) * (0.4 + 0.8 * C.noise(h, w, 20, 77))
    a = a * (1 - 0.30 * dust[..., None]) + hexc("#7A6A52") * 0.30 * dust[..., None]
    for q in (9, 10):
        a[q, (np.arange(w) // 3) % 2 == 0] *= 0.72                               # the hem's stitches
    a[:2] *= 0.8
    put("skirt", a)
    h, w = size("gown")
    a = wool(h, w, GOWN, 61)
    m = C.fbm(h, w, 63, (50, 22, 9))
    put("gown", a * (0.92 + 0.16 * m)[..., None])
    h, w = size("cuff")                                                          # u round the arm, v along it
    a = C.weave(h, w, LINEN, 71, 2, 0.05, 0.08)
    v = np.linspace(0, 1, h)[:, None]
    u = np.linspace(0, 1, w)[None, :]
    crease = 0.5 + 0.5 * np.sin(2 * math.pi * (v * 3.2 + 0.10 * np.sin(u * 2 * math.pi * 2 + 1) + 0.05 * np.sin(u * 2 * math.pi * 5)))
    put("cuff", a * (0.78 + 0.24 * crease ** 0.6)[..., None])
    h, w = size("leather")
    put("leather", C.leather(h, w, SHOE, 81))
    h, w = size("cord")
    a = C.weave(h, w, APRON * 1.02, 91, 2, 0.06, 0.12)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    put("cord", a * (0.82 + 0.20 * np.abs(np.sin((x * 0.5 + y) * math.pi / 14)))[..., None])
    return np.clip(A, 0, 1)


def fray(alpha, h_hem, lo, hi, seed, step=2):
    """a cut edge along the bottom rows: threads of uneven length with gaps"""
    r = np.random.default_rng(seed)
    w = alpha.shape[1]
    n = w // step + 1
    wander = C.noise(1, w, 46, seed + 1)[0] * (hi - lo) * 0.7
    cut = np.repeat(r.uniform(lo, hi, n) * (r.random(n) > 0.4), step)[:w] + wander
    y = np.arange(alpha.shape[0])[:, None]
    alpha[(y < cut[None, :] + h_hem)] = 0
    return cut + h_hem


def cloths():
    rgb = np.zeros((N, N, 3), np.float32) + APRON
    al = np.ones((N, N), np.float32)
    px = {k: tuple(int(round(q * N)) for q in v) for k, v in CLOTH.items()}
    # the apron: a = across from her right to her left, v up
    x0, y0, x1, y1 = px["apron"]
    h, w = y1 - y0, x1 - x0
    a = C.weave(h, w, APRON, 111, 2, 0.05, 0.10)
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    a *= (0.82 + 0.22 * K.afold(u, v))[..., None]
    a *= (1 + 0.10 * (C.noise(3, w, 6, 113)[0][None, :] - 0.5))[..., None] * (1 + 0.12 * (C.fbm(h, w, 117, (120, 50, 20)) - 0.5))[..., None]
    dust = np.clip(1 - v / 0.18, 0, 1) * C.noise(h, w, 26, 131)
    a *= (1 - 0.20 * dust)[..., None]
    pw, ph = int(0.120 * w), int(0.120 * h)
    cx, cy = int(0.170 * w), int(0.400 * h)
    pa = wool(ph, pw, SLATE, 141, 2)
    pa *= (0.92 + 0.12 * C.noise(ph, pw, 18, 143))[..., None]
    a[cy:cy + ph, cx:cx + pw] = pa
    r = np.random.default_rng(6)
    thread = hexc("#3F474C")
    for t in range(3, pw - 2, 7):                                                # big plain stitches over its edges
        for y in (cy, cy + ph):
            a[y - 4:y + 5, cx + t:cx + t + 2] = thread
    for t in range(3, ph - 2, 7):
        for x in (cx, cx + pw):
            a[cy + t:cy + t + 2, x - 4:x + 5] = thread
    for y in (20, 21):
        a[y, (np.arange(w) // 4) % 2 == 0] *= 0.74
    for e in (0, 1):                                                             # the selvedges
        q = slice(0, 5) if e == 0 else slice(w - 5, w)
        a[:, q] *= 0.88
    b = np.ones((h, w), np.float32)
    fray(b, 1, 2, 13, 151)
    rgb[y0:y1, x0:x1], al[y0:y1, x0:x1] = a, b
    # its breast: the same cloth, held flatter
    x2, y2, x3, y3 = px["bib"]
    h, w = y3 - y2, x3 - x2
    u = (np.arange(w) + 0.5) / w
    a = C.weave(h, w, APRON, 113, 2, 0.05, 0.10) * (0.88 + 0.14 * np.abs(np.cos(np.pi * (u * 6 + 0.3 * np.sin(u * 9)))) ** 0.8)[None, :, None]
    rgb[y2:y3, x2:x3] = a * (1 + 0.12 * (C.fbm(h, w, 119, (120, 50, 20)) - 0.5))[..., None]
    # the shawl: u round her from her left front edge, v up; knitted in rows, two reds
    x0, y0, x1, y1 = px["shawl"]
    h, w = y1 - y0, x1 - x0
    a = wool(h, w, SHAWL, 161, 2, 0.16, 0.12)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    row = 0.5 + 0.5 * np.sin(2 * math.pi * y / 11)
    a *= (0.96 + 0.06 * row)[..., None]
    f, front, deep = K.wfold((x + 0.5) / w, 1 - (y + 0.5) / h)
    a *= (0.52 + 0.58 * np.clip(f / np.maximum(deep, 0.05) * np.clip(deep * 1.4, 0, 1) + 1 - np.clip(deep * 1.4, 0, 1), 0, 1) ** 0.8)[..., None]      # the hollows between the folds, dark
    fl = C.noise(h, w, 3, 171)
    a = np.where(((fl > 0.80) & (row > 0.5))[..., None], a * 0.55 + hexc("#B4694F") * 0.45, a)
    a *= (0.93 + 0.14 * C.fbm(h, w, 173, (70, 30, 12)))[..., None]
    a[:5] *= 0.8
    rgb[y0:y1, x0:x1] = a
    # the fringe: twisted threads
    x0, y0, x1, y1 = px["fringe"]
    h, w = y1 - y0, x1 - x0
    S = 3
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(9)
    d.rectangle([0, 0, w * S, 14 * S], fill=tuple(int(q * 230) for q in SHAWL) + (255,))
    for x in np.arange(5, w, 11.5):
        ln = r.uniform(0.62, 0.97) * h
        lean = r.normal(0, 5)
        col = SHAWL * r.uniform(0.80, 1.18) * 255
        for k in range(2):
            pts = [((x + lean * t ** 1.5 + 2.2 * math.sin(t * 14 + k * math.pi + x)) * S, (4 + (ln - 4) * t) * S) for t in np.linspace(0, 1, 16)]
            d.line(pts, fill=tuple(int(q) for q in np.clip(col * (1 - 0.18 * k), 0, 255)) + (255,), width=int(5.2 * S), joint="curve")
    q = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32)[::-1] / 255
    c = q[..., :3] / np.maximum(q[..., 3:], 1e-3)
    rgb[y0:y1, x0:x1] = np.where(q[..., 3:] > 0.3, c, SHAWL * 0.9)
    al[y0:y1, x0:x1] = q[..., 3]
    # the tail of the knot: cloth that runs to a fringed point (v 1 at the knot)
    x0, y0, x1, y1 = px["tail"]
    h, w = y1 - y0, x1 - x0
    a = np.asarray(Image.fromarray((np.clip(rgb[px["shawl"][1]:px["shawl"][3], 0:w], 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), np.float32) / 255
    b = np.ones((h, w), np.float32)
    rr = np.random.default_rng(12)
    u = (np.arange(w) + 0.5) / w
    hem = 0.10 + 0.30 * np.abs(u - 0.42) ** 1.2                                  # the cloth's own edge, then threads
    y = ((np.arange(h) + 0.5) / h)[:, None]
    th = np.repeat(rr.uniform(0.02, 0.10, w // 12 + 1), 12)[:w]
    gap = (np.arange(w) % 12) < 8
    b[(y < hem[None, :]) & ~(gap[None, :] & (y > hem[None, :] - 0.10 + th[None, :] * 0.5))] = 0
    a = np.where((y < hem[None, :])[..., None], SHAWL * (0.82 + 0.3 * rr.random(w // 12 + 1).repeat(12)[:w])[None, :, None], a)
    rgb[y0:y1, x0:x1], al[y0:y1, x0:x1] = a, b
    return np.dstack([np.clip(rgb, 0, 1), (al > 0.5).astype(np.float32)])
