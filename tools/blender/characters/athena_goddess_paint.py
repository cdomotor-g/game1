"""Athena herself: every picture painted for her, in one 1024 px atlas and two cut-outs (cloak, goatskin). Arrays are rows from the bottom, as Blender keeps them."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import build_corin_vale as C

N = 1024
TILES = {k: tuple(q / N for q in v) for k, v in {        # left, bottom, right, top in pixels
    "face": (0, 400, 416, 1024), "scalp": (416, 864, 736, 1024), "hands": (416, 534, 736, 864), "skin": (736, 832, 1024, 1024), "plait": (736, 534, 1024, 832),
    "eye": (416, 416, 512, 512), "cap": (512, 336, 1024, 534), "skirt": (0, 0, 512, 400), "bodice": (512, 0, 768, 256), "girdle": (512, 256, 1024, 336),
    "leather": (768, 0, 896, 128), "bronze": (896, 0, 1024, 128), "wood": (768, 128, 896, 256), "brow": (896, 128, 1024, 256)}.items()}
hexc = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
SKIN, LINEN, RUST, GOAT, CLOAK, OCHRE, BRONZE, LEATHER, WOOD, HAIR = map(hexc, ("#B07C56", "#D6C7A9", "#7E4535", "#A37848", "#68705A", "#A07036", "#7E6334", "#6B4A32", "#80633F", "#3A2C22"))


def at(tile, a, b, inset=2.0):
    u0, v0, u1, v1 = TILES[tile]
    i = inset / N
    a, b = min(1.0, max(0.0, a)), min(1.0, max(0.0, b))
    return (u0 + i + a * (u1 - u0 - 2 * i), v0 + i + b * (v1 - v0 - 2 * i))


def crop(img, u0, v0, u1, v1, w, h):
    H, W = img.shape[:2]
    a = img[int(v0 * H):int(v1 * H), int(u0 * W):int(u1 * W), :3]
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), np.float32) / 255


def to_skin(a, mean, depth=1.0, floor=0.0):
    """the pack's painted skin in her colour: its own light and dark kept, and a little of its own warmth"""
    lum = a @ np.array([0.30, 0.59, 0.11], np.float32)
    k = np.clip(lum / mean, 0, 1.7) ** depth
    k = np.where(k < floor, floor - (floor - k) * 0.40, k)                       # the pack paints her eyes round with black: hers are bare
    hue = a / np.maximum(lum[..., None], 1e-3)
    hue = hue / np.maximum(hue.mean(axis=(0, 1)), 1e-3)
    return np.clip(SKIN * k[..., None] * (0.55 + 0.45 * np.clip(hue, 0.7, 1.35)), 0, 1)


def strands(h, w, base, seed, along=0, spread=0.30, cells=((2, 0.5), (5, 0.3), (14, 0.2))):
    """hair lying along the rows (along=0: up the tile)"""
    if along:
        return strands(w, h, base, seed, 0, spread, cells).transpose(1, 0, 2)
    v = np.zeros((h, w), np.float32)
    for i, (c, a) in enumerate(cells):
        n = C.noise(max(8, h // 24), w, max(1, c), seed + i)
        n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
        v += a * n
    k = 1 + spread * 2 * (v - 0.5)
    glint = np.clip(v - 0.62, 0, 1)[..., None] * np.array([0.55, 0.42, 0.30], np.float32)
    return np.clip(base * k[..., None] + glint * 0.35, 0, 1)


def atlas(head, hands, hands_box, plain=None, brow=None, lids=None):
    """plain: how far (0 to 1) each dot of the face tile gives way to bare skin, for the foot of her neck"""
    A = np.zeros((N, N, 3), np.float32) + SKIN
    px = {k: tuple(int(round(q * N)) for q in v) for k, v in TILES.items()}

    def put(k, a):
        x0, y0, x1, y1 = px[k]
        assert a.shape[:2] == (y1 - y0, x1 - x0), (k, a.shape)
        A[y0:y1, x0:x1] = a
    size = lambda k: (px[k][3] - px[k][1], px[k][2] - px[k][0])
    lum = head[..., :3] @ np.array([0.30, 0.59, 0.11], np.float32)
    mean = float(np.median(lum[int(.70 * lum.shape[0]):int(.80 * lum.shape[0]), int(.10 * lum.shape[1]):int(.27 * lum.shape[1])]))
    h, w = size("face")
    a = to_skin(crop(head, 0, .34, .449, .996, w, h), mean, 1.05, 0.62)
    if plain is not None:
        a = a * (1 - plain[..., None]) + SKIN * plain[..., None]
    if lids is not None:                                                         # her eyelids: the pack's dark shadow lifted half way to skin
        t = SKIN * 0.98
        a = a + (np.maximum(t, a) - a) * 0.62 * lids[..., None]
    if brow is not None:                                                         # the fine hairs round her brows
        a = a * (1 - 0.85 * brow[..., None]) + HAIR * 0.85 * 0.85 * brow[..., None]
    put("face", a)
    h, w = size("scalp")
    put("scalp", to_skin(crop(head, .45, .575, .995, .856, w, h), mean))
    h, w = size("hands")
    a = crop(hands, *hands_box, w, h)
    l2 = a @ np.array([0.30, 0.59, 0.11], np.float32)
    put("hands", to_skin(a, float(np.median(l2[l2 > 0.05]))))
    h, w = size("skin")
    m = C.fbm(h, w, 3, (90, 40, 14, 4))
    put("skin", SKIN * (1 + 0.10 * (m - 0.5))[..., None] * (1 + 0.03 * (C.noise(h, w, 2, 8) - 0.5))[..., None])
    # hair
    h, w = size("plait")
    put("plait", strands(h, w, HAIR * 1.15, 21, spread=0.42))
    h, w = size("cap")
    a = strands(h, w, HAIR * 1.1, 31, spread=0.40)
    v = np.linspace(0, 1, h)[:, None, None]                                      # v 1 is the parting
    u = (np.arange(w) + 0.5) / w                                                 # the parting runs from her brow to the crown; behind it the hair is drawn straight back
    along = np.where(u < 0.5, u * 2, (u - 0.5) * 2)[None, :, None]
    part = np.clip((v - 0.965) / 0.02, 0, 1) * np.clip((0.52 - along) / 0.08, 0, 1)
    a = a * (1 - 0.25 * np.clip((v - 0.86) / 0.1, 0, 1)) * (1 - part) + SKIN * 0.82 * part
    put("cap", a)
    h, w = size("brow")
    put("brow", strands(h, w, HAIR * 1.15, 41, spread=0.3))
    # the eye: white, a pale grey iris with a dark rim, the pupil
    h, w = size("eye")
    y, x = (np.mgrid[0:h, 0:w].astype(np.float32) + 0.5) / h
    r = np.hypot(x - 0.5, y - 0.5) / 0.22                                        # the iris is 0.22 of the tile
    an = np.arctan2(y - 0.5, x - 0.5)
    white = np.array([0.80, 0.77, 0.73], np.float32) * (1 - 0.10 * np.clip(r - 1.2, 0, 1))[..., None]
    fib = 0.5 + 0.25 * np.sin(an * 23) + 0.25 * np.sin(an * 41 + 2)
    iris = np.array([0.52, 0.52, 0.47], np.float32) * (0.80 + 0.28 * fib * np.clip(r, 0, 1))[..., None]
    iris = iris * (1 - 0.62 * np.clip((r - 0.74) / 0.2, 0, 1))[..., None]
    s = lambda e, k=0.10: np.clip((r - e) / k + 0.5, 0, 1)[..., None]
    a = iris * (1 - s(1.0)) + white * s(1.0)
    a = np.array([0.03, 0.03, 0.03]) * (1 - s(0.40)) + a * s(0.40)
    put("eye", a)
    # linen: a loose weave, soft streaks down it
    def linen(h, w, seed, streak=0.05):
        a = C.weave(h, w, LINEN, seed, 2, 0.05, 0.05)
        s = C.noise(3, w, 5, seed + 3)[0][None, :, None]
        return a * (1 + streak * 2 * (s - 0.5))
    h, w = size("skirt")
    a = linen(h, w, 51)
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    drift = 0.18 * np.sin(u * 23) * np.clip((1 - v) * 1.6 - 0.25, 0, 1)
    wave = np.abs(np.cos(np.pi * (u * 17 + drift))) ** 0.8
    a = a * (0.72 + 0.30 * wave)[..., None]
    a *= (1 - 0.16 * np.clip(1 - v / 0.10, 0, 1) * (0.6 + 0.8 * C.noise(h, w, 20, 77)))[..., None]
    a[6:8] *= 0.80
    a[:, :4] *= 0.86
    a[:, -4:] *= 0.86
    put("skirt", a)
    h, w = size("bodice")                                                        # u once round her from the back, v up
    a = linen(h, w, 61, 0.03)
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    k = np.abs(np.cos(np.pi * (u * 26 + 0.6 * np.sin(v * 5 + u * 9)))) ** 0.7
    f = 0.35 + 0.65 * np.clip((0.55 - v) / 0.5, 0, 1)
    a = a * (1 - 0.22 * f * (1 - k))[..., None]
    a[-3:] *= 0.84
    put("bodice", a)
    h, w = size("girdle")
    a = C.weave(h, w, RUST, 71, 2, 0.08, 0.13)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    per = 512 / 24
    tri = np.abs(((x / per) % 1) - 0.5) * 2
    for off, col in ((0.0, RUST * 0.52), (0.13, hexc("#B98A5A") * 0.86)):
        d = np.abs(y / h - (0.30 + off + 0.26 * tri))
        a = np.where((d < 0.035)[..., None], col, a)
    for e in (0.10, 0.90):
        a = np.where((np.abs(y / h - e) < 0.025)[..., None], RUST * 0.55, a)
    a = a * (0.94 + 0.10 * C.noise(h, w, 24, 74))[..., None]
    put("girdle", a)
    h, w = size("leather")
    put("leather", C.leather(h, w, LEATHER, 81))
    h, w = size("bronze")
    m = C.fbm(h, w, 91, (30, 10, 4, 2))
    a = BRONZE * (0.72 + 0.62 * m)[..., None]
    a = a + np.clip(C.noise(h, w, 14, 95) - 0.72, 0, 1)[..., None] * (hexc("#5F7358") - a) * 1.2
    put("bronze", a)
    h, w = size("wood")
    put("wood", strands(h, w, WOOD, 101, spread=0.30, cells=((2, 0.4), (6, 0.4), (20, 0.2))))
    return np.clip(A, 0, 1)


def cloak(w=1024, h=1024):
    """u along the cloak from her left front edge round the back, v up. Whole and plain, a narrow ochre border on every edge, a few short threads at the hem."""
    a = C.weave(h, w, CLOAK, 111, 2, 0.10, 0.10)
    s = C.noise(3, w, 9, 113)[0][None, :, None]
    a = a * (1 + 0.14 * (s - 0.5)) * (1 + 0.10 * (C.fbm(h, w, 117, (160, 60, 20, 6)) - 0.5))[..., None]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum(np.minimum(x, w - 1 - x) * 1.45, (y - 10) * 1.22)              # the same width in millimetres on the edges and the hem
    b = C.weave(h, w, OCHRE, 121, 2, 0.10, 0.16)
    a = np.where((d < 27)[..., None], b, a)
    a = np.where(((d > 24) & (d < 29))[..., None], OCHRE * 0.55, a)
    for q in (6, 20):
        dash = ((x + y) // 7) % 2 == 0
        a = np.where((np.abs(d - q) < 1.2)[..., None] & dash[..., None], OCHRE * 0.6, a)
    a *= (1 - 0.18 * np.clip(1 - y / 90, 0, 1) * C.noise(h, w, 30, 131))[..., None]
    r = np.random.default_rng(5)
    alpha = np.ones((h, w), np.float32)
    fr = np.repeat(r.integers(0, 10, w // 3 + 1), 3)[:w] * (r.random(w) > 0.35)
    alpha[y < fr[None, :] * 0.9] = 0
    return np.dstack([np.clip(a, 0, 1), alpha])


def goat(w=1024, h=512):
    """top half: the hide, fur lying down it, ragged at its foot. Bottom half: a row of long locks, rooted at the top, that wraps round sideways."""
    r = np.random.default_rng(12)
    S = 2
    W, H = w * S, h * S
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    base = GOAT * 255
    d.rectangle([0, 0, W, int(H * 0.455)], fill=tuple((base * 0.70).astype(int)) + (255,))

    def lock(x, y, ln, wd, col, lean):
        """a tapering lock, hanging from (x, y)"""
        pl, pr = [], []
        for t in np.linspace(0, 1, 7):
            cx = x + lean * t ** 1.6 + 1.5 * math.sin(t * 5 + x)
            k = wd * (1 - t ** 1.7) * min(1.0, 0.25 + 2.2 * t) * 0.5
            pl.append((cx - k, y + ln * t))
            pr.append((cx + k, y + ln * t))
        for o in (0, -W, W):
            d.polygon([(a + o, b) for a, b in pl + pr[::-1]], fill=tuple(int(q) for q in np.clip(col, 0, 255)) + (255,))
    for part, (y0, y1, lmin, lmax) in enumerate(((-60 * S, H * 0.38, 50 * S, 110 * S), (H * 0.5 - 4, H * 0.5 + 30 * S, 120 * S, 212 * S))):
        n = 2600 if part == 0 else 620
        for y in np.sort(r.uniform(y0, y1, n)):
            x = r.uniform(0, W)
            ln = r.uniform(lmin, lmax)
            if part == 0:
                ln = min(ln, H * 0.493 - y)
            c = base * (0.80 + 0.30 * r.random()) * (1, 0.99 + 0.03 * r.random(), 0.92 + 0.12 * r.random())
            if r.random() < 0.10:
                c = base * 0.66
            wd = r.uniform(7, 15) * S * (1.0 if part == 0 else 1.25)
            ln = max(8, ln)
            lean = r.normal(0, 8) * S
            lock(x, y, ln, wd, c * 0.80, lean)
            for _ in range(3 if part == 0 else 5):                               # the hairs in it
                q = r.uniform(-0.36, 0.36) * wd
                lock(x + q, y, ln * r.uniform(0.7, 0.98), 1.7 * S, c * r.uniform(0.84, 1.16), lean - q * 0.6)
    a = np.asarray(img.resize((w, h), Image.LANCZOS), np.float32)[::-1] / 255
    a = a.copy()
    al = a[..., 3]
    # colour under the clear parts, so an edge never shows black
    rgb = a[..., :3] / np.maximum(al, 1e-3)[..., None]
    rgb = np.where((al > 0.4)[..., None], rgb, GOAT * 0.8)
    v = (np.arange(h) + 0.5) / h
    rgb *= np.where(v > 0.5, 1.0, 0.84 + 0.16 * np.clip((0.5 - v) / 0.2, 0, 1))[:, None, None]
    return np.dstack([np.clip(rgb, 0, 1), (al > 0.5).astype(np.float32)])
