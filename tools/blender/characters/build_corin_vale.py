"""Corin Vale (CHR-01), the first hero with a model of their own: docs/art/sheets/character-corin-vale.png and .md,
tools/blender/briefs/character-1-corin-vale.md.

    blender --background --python tools/blender/characters/build_corin_vale.py -- [--out PATH]

Starts from assets/models/quaternius-universal-people/ranger-man.glb and keeps its 65-bone skeleton, its head, face and eyes, its
hands and forearms (the skin) and all seven clips untouched. The ranger's own garment meshes are kept as the SHAPES of Corin's
clothes and re-dressed: the ranger jerkin becomes the cream shirt and the brown waistcoat, the sleeves the shirt's sleeves rolled
to the forearm (the forearm and hand are the body's skin), the leggings the tan breeches, the boots the brown laced boots with
grey-green wool wraps up the shin, one belt the belt. The hood, the pauldron, the bracers, the second belt and the beard-and-hair
are dropped. New in this script, skinned to the same bones with weights copied from the body: the cloak (open at the front, a hood
down on the back, a ragged hem of cutout cards), shoulder-length wavy hair (cutout cards), the neckerchief, the satchel and its
strap. The staff is its own node, `staff`, grip at the origin, along glTF +Y, not skinned.

Materials: `Corin_Atlas` (one 1024 px JPEG atlas: shirt, waistcoat, breeches, wraps, boots, belt, satchel, neckerchief, staff, letters),
`Corin_Cloak` (512 px PNG with an alpha hem, alphaMode MASK) and `Corin_Hair` (256 px PNG, painted light grey, alphaMode MASK) beside
the body's own `MI_Superhero_Male`, `MI_Regular_Male` (the game tints these by the people's colour), `MI_Eyes` and `MI_Hair_1`
(the eyebrows).
"""
import json
import math
import os
import struct
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(ROOT, "assets", "models", "quaternius-universal-people", "ranger-man.glb")
# The Corin in the game is build_villager_rebuild.py's, which runs this file with hooks. Run on its own this
# makes the first Corin (Dec 19), so it never writes over the game's model unless --out says so.
DEFAULT_OUT = os.path.join(ROOT, "tools", "blender", "characters", "staged", "corin-vale-first.glb")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else DEFAULT_OUT
TMP = os.path.join(os.environ.get("TEMP", "/tmp"), "corin_vale_tex")
os.makedirs(TMP, exist_ok=True)

rng = np.random.default_rng(1913)
srgb = lambda h: tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5))     # linear, for nothing here: kept for clarity
rgb8 = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], dtype=np.float32) / 255.0

# ------------------------------------------------------------------ palette (the sheet's colours; the cloak's is the spec's #5F7773)
CLOAK = rgb8("#5F7773")
OLIVE = rgb8("#6F7447")
RUST = rgb8("#A04A32")
LINEN = rgb8("#E6D7B6")
LEATHER = rgb8("#7A5334")
LEATHER_D = rgb8("#4F3623")
TAN = rgb8("#B39668")
WRAP = rgb8("#566C66")
BOOT = rgb8("#6B4529")
STAFF = rgb8("#8A6A44")
PAPER = rgb8("#E9DFC4")
HAIRGREY = rgb8("#CFCBC4")


# ------------------------------------------------------------------ numpy painting
def noise(h, w, cell, seed):
    """Smooth value noise in 0..1: random lattice, bilinear."""
    r = np.random.default_rng(seed)
    gh, gw = h // cell + 2, w // cell + 2
    g = r.random((gh, gw)).astype(np.float32)
    ys = np.linspace(0, gh - 2.001, h)
    xs = np.linspace(0, gw - 2.001, w)
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = (ys - y0)[:, None], (xs - x0)[None, :]
    a = g[y0][:, x0] * (1 - fx) + g[y0][:, x0 + 1] * fx
    b = g[y0 + 1][:, x0] * (1 - fx) + g[y0 + 1][:, x0 + 1] * fx
    return a * (1 - fy) + b * fy


def fbm(h, w, seed, cells=(64, 24, 8, 3)):
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for i, c in enumerate(cells):
        out += amp * noise(h, w, c, seed + i)
        tot += amp
        amp *= 0.55
    return out / tot


def weave(h, w, base, seed, fine=2, warp=0.07, grain=0.10, vgrad=0.0):
    """A woven cloth: base colour, a thread pattern, a soft mottling. Row 0 is the bottom of the tile (v = 0)."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    thread = 0.5 + 0.5 * np.sin(x * math.pi / fine) * np.sin(y * math.pi / fine)
    m = fbm(h, w, seed)
    v = 1.0 + warp * (m - 0.5) * 2 + grain * (thread - 0.5) + 0.05 * (noise(h, w, 2, seed + 9) - 0.5)
    img = base[None, None, :] * v[:, :, None]
    if vgrad:
        t = (y / h)[:, :, None]
        img = img * (1.0 - vgrad * (1.0 - t))
    return img


def leather(h, w, base, seed, wear=0.18):
    m = fbm(h, w, seed, (32, 12, 5, 2))
    crack = np.clip(noise(h, w, 4, seed + 5) * 1.6 - 0.9, 0, 1)
    v = 1.0 + 0.30 * (m - 0.5) - 0.12 * crack
    img = base[None, None, :] * v[:, :, None]
    scuff = np.clip(noise(h, w, 9, seed + 7) * 1.7 - 0.95, 0, 1)[:, :, None]
    return img + wear * scuff * (np.array([0.75, 0.65, 0.5], np.float32) - img) * 0.5


def stitches(img, x0, y0, x1, y1, col, gap=5, ln=3):
    """Dashes along a rectangle's border (pixel coordinates, row 0 at the bottom)."""
    h, w = img.shape[:2]
    for x in range(x0, x1, gap):
        for yy in (y0, y1):
            if 0 <= yy < h:
                img[yy, x:min(x + ln, x1), :] = col
    for y in range(y0, y1, gap):
        for xx in (x0, x1):
            if 0 <= xx < w:
                img[y:min(y + ln, y1), xx, :] = col


def patch(img, x0, y0, x1, y1, col, seed, stitch=0.55):
    h, w = img.shape[:2]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(w - 1, x1), min(h - 1, y1)
    ph, pw = y1 - y0, x1 - x0
    base = weave(ph, pw, col, seed, fine=3, warp=0.12)
    img[y0:y1, x0:x1, :] = base
    img[y0:y1, x0:x0 + 1, :] *= 0.6
    img[y0:y1, x1 - 1:x1, :] *= 0.6
    img[y0:y0 + 1, x0:x1, :] *= 0.6
    img[y1 - 1:y1, x0:x1, :] *= 0.6
    stitches(img, x0 + 3, y0 + 3, x1 - 3, y1 - 3, col * stitch, gap=6, ln=3)


# ------------------------------------------------------------------ the 1024 px atlas
ATLAS = 1024
TILES = {                                  # u0, v0, u1, v1 (v up; v = 0 is the bottom row of the image)
    "linen": (0.0, 0.75, 0.5, 1.0),
    "vest": (0.5, 0.75, 1.0, 1.0),
    "breeches": (0.0, 0.5, 0.5, 0.75),
    "wrap": (0.5, 0.5, 1.0, 0.75),
    "boot": (0.0, 0.25, 0.5, 0.5),
    "satchel": (0.5, 0.25, 1.0, 0.5),
    "scarf": (0.0, 0.0, 0.25, 0.25),
    "staff": (0.25, 0.0, 0.5, 0.25),
    "belt": (0.5, 0.0, 0.75, 0.25),
    "paper": (0.75, 0.0, 1.0, 0.25),
}


def px(tile):
    u0, v0, u1, v1 = TILES[tile]
    return int(u0 * ATLAS), int(v0 * ATLAS), int(u1 * ATLAS), int(v1 * ATLAS)


def paint_atlas():
    A = np.zeros((ATLAS, ATLAS, 3), np.float32)
    A[:] = 0.5
    # linen: the shirt and its sleeves. left half front (the lacing), right half back
    x0, y0, x1, y1 = px("linen")
    t = weave(y1 - y0, x1 - x0, LINEN, 11, fine=3, warp=0.06, grain=0.12)
    h = y1 - y0
    t *= (0.80 + 0.20 * np.linspace(0, 1, h)[:, None, None])             # a duskier hem
    cw = (x1 - x0)
    for k in range(5):                                                   # the sleeve's rolled cuff: darker fold lines near the top of the sleeve mapping
        yy = int(h * (0.86 + 0.02 * k))
        t[yy:yy + 2, cw // 2:, :] *= 0.80
    for k in range(7):                                                   # laces at the throat
        yy = int(h * (0.78 - k * 0.022))
        t[yy:yy + 2, int(cw * 0.20):int(cw * 0.30), :] *= 0.55
    A[y0:y1, x0:x1] = t
    # the torso: a brown leather waistcoat (buttons, the front opening), the cream linen shirt showing at the V of the neck, the collar and the
    # shoulders. Left half of the tile the front, right half the back (so the buttons are only on the front). u = 0.5 + x*0.9 per half, v from z.
    x0, y0, x1, y1 = px("vest")
    h, cw = y1 - y0, x1 - x0
    lea = leather(h, cw, LEATHER, 21)
    lin = weave(h, cw, LINEN, 12, fine=3, warp=0.06, grain=0.12)
    lea *= (0.80 + 0.20 * np.linspace(0, 1, h)[:, None, None])
    yy, xx = np.mgrid[0:h, 0:cw].astype(np.float32)
    bb, aa = (yy / h - 0.05) / 0.9, None
    half = (xx / cw) < 0.5
    ax = np.where(half, (xx / cw - 0.25) / 0.9, (xx / cw - 0.75) / 0.9)             # x in metres (0.9 per tile-fraction)
    zz = 0.909 + bb * (1.60 - 0.909)
    shirt_front = zz > (1.36 + 4.2 * np.abs(ax))                                   # a V neckline down to z 1.36
    shirt_back = zz > 1.545
    shoulder = (np.abs(ax) > 0.185) & (zz > 1.33)
    shirt = np.where(half, shirt_front, shirt_back) | shoulder
    t = np.where(shirt[:, :, None], lin, lea)
    edge = (shirt != np.roll(shirt, 1, 0)) | (shirt != np.roll(shirt, 1, 1))
    t = np.where(edge[:, :, None], t * 0.65, t)
    for k in range(6):                                                                # buttons down the front
        cy, cx = int(h * (0.12 + 0.105 * k)), int(cw * 0.25)
        t[cy - 3:cy + 3, cx - 3:cx + 3, :] = np.array([0.30, 0.22, 0.14])
    for k in range(5):                                                                # the laces of the shirt at the throat
        cy = int(h * (0.80 - 0.022 * k))
        t[cy:cy + 2, int(cw * 0.22):int(cw * 0.28), :] *= 0.55
    t[:, int(cw * 0.25) - 1:int(cw * 0.25) + 1, :] = np.where(shirt[:, int(cw * 0.25) - 1:int(cw * 0.25) + 1, None], t[:, int(cw * 0.25) - 1:int(cw * 0.25) + 1, :], t[:, int(cw * 0.25) - 1:int(cw * 0.25) + 1, :] * 0.7)
    A[y0:y1, x0:x1] = t
    # tan breeches, a rust patch on the right knee, one on the left thigh, worn knees and a dusty hem
    x0, y0, x1, y1 = px("breeches")
    t = weave(y1 - y0, x1 - x0, TAN, 31, fine=3, warp=0.07)
    h, cw = y1 - y0, x1 - x0
    t *= (0.74 + 0.26 * np.linspace(0, 1, h)[:, None, None])
    kn = fbm(h, cw, 77) > 0.62
    t[kn & (np.abs(np.linspace(0, 1, h)[:, None] - 0.29) < 0.07)] *= 0.86
    patch(t, int(cw * 0.31), int(h * 0.12), int(cw * 0.45), int(h * 0.27), RUST * 0.92, 33)      # the right knee
    patch(t, int(cw * 0.60), int(h * 0.62), int(cw * 0.72), int(h * 0.75), RUST * 0.85, 34)   # the left thigh
    A[y0:y1, x0:x1] = t
    # grey-green wool wraps
    x0, y0, x1, y1 = px("wrap")
    t = weave(y1 - y0, x1 - x0, WRAP, 41, fine=4, warp=0.10, grain=0.22)
    h, cw = y1 - y0, x1 - x0
    for k in range(9):                                                   # the wrapping's diagonal bands
        yy = int(h * (0.12 + 0.10 * k))
        t[yy:yy + 3, :, :] *= 0.72
    t *= (0.72 + 0.28 * np.linspace(0, 1, h)[:, None, None])
    A[y0:y1, x0:x1] = t
    # boots: brown leather, laces, scuffed toes
    x0, y0, x1, y1 = px("boot")
    t = leather(y1 - y0, x1 - x0, BOOT, 51, wear=0.3)
    h, cw = y1 - y0, x1 - x0
    t *= (0.62 + 0.38 * np.linspace(0, 1, h)[:, None, None])
    for k in range(8):
        yy = int(h * (0.35 + 0.075 * k))
        t[yy:yy + 3, int(cw * 0.18):int(cw * 0.32), :] = np.array([0.82, 0.74, 0.58])
    A[y0:y1, x0:x1] = t
    # satchel leather: flap, two buckles, stitching, folded letters at the top (the paper tile)
    x0, y0, x1, y1 = px("satchel")
    t = leather(y1 - y0, x1 - x0, LEATHER * 0.95, 61, wear=0.22)
    h, cw = y1 - y0, x1 - x0
    stitches(t, 6, 6, cw - 7, h - 7, LEATHER_D, gap=7, ln=4)
    t[int(h * 0.55):int(h * 0.55) + 2, :, :] *= 0.55                     # the flap's edge
    for bx in (0.28, 0.72):
        cx, cy = int(cw * bx), int(h * 0.44)
        t[cy - 9:cy + 9, cx - 7:cx + 7, :] = np.array([0.62, 0.54, 0.30])
        t[cy - 5:cy + 5, cx - 3:cx + 3, :] = np.array([0.30, 0.25, 0.16])
    A[y0:y1, x0:x1] = t
    # neckerchief: rust cotton
    x0, y0, x1, y1 = px("scarf")
    t = weave(y1 - y0, x1 - x0, RUST, 71, fine=3, warp=0.10)
    A[y0:y1, x0:x1] = t
    # staff wood: long grain
    x0, y0, x1, y1 = px("staff")
    h, cw = y1 - y0, x1 - x0
    g = noise(h, cw, 40, 81)
    g2 = noise(1, cw, 3, 82)[0]
    t = STAFF[None, None, :] * (0.85 + 0.35 * (0.5 * g + 0.5 * g2[None, :]))[:, :, None]
    for k in range(5):
        yy = int(h * (0.12 + 0.19 * k))
        t[yy:yy + 4, :, :] *= 0.62                                      # worn bands where the hand grips
    A[y0:y1, x0:x1] = t
    # belt leather, dark, a buckle
    x0, y0, x1, y1 = px("belt")
    t = leather(y1 - y0, x1 - x0, LEATHER_D, 91, wear=0.25)
    h, cw = y1 - y0, x1 - x0
    t[int(h * 0.30):int(h * 0.70), int(cw * 0.42):int(cw * 0.58), :] = np.array([0.66, 0.58, 0.32])
    t[int(h * 0.38):int(h * 0.62), int(cw * 0.46):int(cw * 0.54), :] = np.array([0.20, 0.17, 0.12])
    A[y0:y1, x0:x1] = t
    # folded letters: cream paper with a few ruled lines and a wax dab
    x0, y0, x1, y1 = px("paper")
    t = weave(y1 - y0, x1 - x0, PAPER, 101, fine=5, warp=0.05, grain=0.03)
    h, cw = y1 - y0, x1 - x0
    for k in range(10):
        yy = int(h * (0.2 + 0.07 * k))
        t[yy:yy + 1, int(cw * 0.12):int(cw * 0.88), :] *= 0.55
    t[int(h * 0.45):int(h * 0.55), int(cw * 0.45):int(cw * 0.55), :] = RUST
    A[y0:y1, x0:x1] = t
    return np.clip(A, 0, 1)


def paint_cloak():
    """512 wide x 1024 tall RGBA. u runs round the back from the left front edge (u=0) to the right front edge (u=1); v is 0 at the
    ragged hem, 1 at the collar. Patches, stitching, a dusty hem, and an alpha that is 0 outside the frayed edges."""
    W, H = 512, 1024
    img = np.zeros((H, W, 4), np.float32)
    rgb = weave(H, W, CLOAK, 5, fine=3, warp=0.11, grain=0.2)
    streak = noise(1, W, 6, 17)[0]
    rgb *= (0.92 + 0.16 * streak[None, :])[:, :, None]
    t = np.linspace(0, 1, H)[:, None]
    dust = np.clip(1.0 - t * 2.6, 0, 1)[:, :, None]                       # the dusty hem, darker and browner
    rgb = rgb * (1 - 0.35 * dust) + np.array([0.30, 0.25, 0.17])[None, None, :] * 0.35 * dust * rgb.mean(2, keepdims=True) * 1.8
    fold = 0.5 + 0.5 * np.sin(np.linspace(0, 2 * math.pi * 7, W) + 2 * noise(1, W, 30, 3)[0])
    rgb *= (0.90 + 0.10 * fold[None, :])[:, :, None]
    # patches: duller olive and rust squares, mostly on the back (u about 0.5) and the right side (u about 0.8)
    for (cu, cv, pw_, ph_, col, sd) in ((0.60, 0.73, 0.10, 0.10, OLIVE, 1), (0.48, 0.50, 0.11, 0.09, RUST * 0.9, 2), (0.76, 0.62, 0.09, 0.11, OLIVE, 3),
                                        (0.42, 0.26, 0.09, 0.08, RUST * 0.85, 4), (0.84, 0.36, 0.10, 0.09, OLIVE * 0.95, 5), (0.30, 0.55, 0.08, 0.10, OLIVE, 6),
                                        (0.55, 0.14, 0.10, 0.06, RUST * 0.8, 7)):
        patch(rgb, int((cu - pw_ / 2) * W), int((cv - ph_ / 2) * H), int((cu + pw_ / 2) * W), int((cv + ph_ / 2) * H), col, 200 + sd)
    # a hem seam line, and tiny repair stitches
    sy = int(H * 0.13)
    for x in range(0, W, 6):
        rgb[sy:sy + 1, x:x + 3, :] *= 0.62
    img[:, :, :3] = np.clip(rgb, 0, 1)
    # alpha: a ragged hem (strands of different length), and ragged front edges
    a = np.ones((H, W), np.float32)
    col_cut = (0.012 + 0.07 * noise(1, W, 5, 29)[0] + 0.045 * np.random.default_rng(31).random(W)) * H            # pixels cut off the bottom, per column
    fray = np.arange(H)[:, None]
    a = (fray > col_cut[None, :]).astype(np.float32)
    ec = (0.012 + 0.05 * noise(H, 1, 6, 41)[:, 0] + 0.03 * np.random.default_rng(43).random(H)) * W
    xx = np.arange(W)[None, :]
    a *= (xx > ec[:, None]).astype(np.float32) * (xx < (W - 1 - ec)[:, None]).astype(np.float32)
    img[:, :, 3] = a
    # pale fraying threads along the edges, just inside the cut
    edge = np.zeros((H, W), np.float32)
    edge[:] = np.clip((col_cut[None, :] + 14 - fray) / 14.0, 0, 1) * (a > 0.5)
    img[:, :, :3] = img[:, :, :3] * (1 - 0.5 * edge[:, :, None]) + np.array([0.50, 0.50, 0.38])[None, None, :] * 0.5 * edge[:, :, None]
    return np.clip(img, 0, 1)


def paint_hair():
    """256 x 256 RGBA, painted light grey: the game multiplies it by the hair colour. u across, v 1 at the roots, 0 at the tips."""
    S = 256
    img = np.zeros((S, S, 4), np.float32)
    r = np.random.default_rng(7)
    streak = np.zeros((S, S), np.float32)
    for i in range(70):                                                   # wavy strands
        x0 = r.random() * S
        amp, ph, fr = r.random() * 5 + 2, r.random() * 6.28, r.random() * 2 + 1
        shade = 0.55 + 0.45 * r.random()
        wid = 1.0 + r.random() * 1.6
        ys = np.arange(S)
        xs = x0 + amp * np.sin(ph + ys / S * fr * 6.28)
        for y, x in zip(ys, xs):
            xi = int(x) % S
            streak[y, xi] = max(streak[y, xi], shade)
            if wid > 1.6:
                streak[y, (xi + 1) % S] = max(streak[y, (xi + 1) % S], shade * 0.8)
    base = 0.78 + 0.22 * fbm(S, S, 3, (32, 10, 4))
    v = np.linspace(0, 1, S)[:, None]
    rgb = HAIRGREY[None, None, :] * (0.62 + 0.38 * streak)[:, :, None] * base[:, :, None]
    rgb *= (0.78 + 0.22 * v)[:, :, None]                                  # roots darker (below, the scalp), tips a little lighter
    img[:, :, :3] = np.clip(rgb, 0, 1)
    cut = (0.04 + 0.22 * noise(1, S, 4, 5)[0] + 0.12 * r.random(S)) * S    # ragged tips: per-column length
    a = (np.arange(S)[:, None] > cut[None, :]).astype(np.float32)
    gap = (streak > 0.0)
    a *= np.clip(0.0 + (streak > 0).astype(np.float32) + 0.35, 0, 1)      # a little translucency between strands is cut away
    a = np.where(np.arange(S)[:, None] > 0.62 * S, 1.0, a)                # the upper part (roots, cap) is fully opaque
    img[:, :, 3] = (a > 0.5).astype(np.float32)
    return img


def save_image(name, arr, path, fmt):
    h, w = arr.shape[:2]
    ch = arr.shape[2]
    rgba = np.ones((h, w, 4), np.float32)
    rgba[:, :, :ch] = arr
    img = bpy.data.images.new(name, w, h, alpha=(ch == 4))
    img.colorspace_settings.name = "sRGB"
    # painted in sRGB: the pixels are stored as they are
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    sc = bpy.context.scene
    sc.render.image_settings.file_format = fmt
    sc.render.image_settings.color_mode = "RGBA" if (fmt == "PNG" and ch == 4) else "RGB"
    if fmt == "JPEG":
        sc.render.image_settings.quality = 74
    sc.render.image_settings.compression = 100
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    img.save_render(path)
    bpy.data.images.remove(img)
    return bpy.data.images.load(path)


def make_material(name, image, rough=0.95):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = image
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if image.alpha_mode != "NONE" and image.filepath.endswith(".png"):
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = 0.0
    return m


# ------------------------------------------------------------------ scene helpers
def tile_uv(tile, a, b):
    u0, v0, u1, v1 = TILES[tile]
    a = min(0.96, max(0.04, a))
    b = min(0.96, max(0.04, b))
    return (u0 + a * (u1 - u0), v0 + b * (v1 - v0))


def obj_world(o):
    return o.matrix_world


def set_uvs(o, fn):
    """fn(face) -> (tile, [(a,b) per loop])  ; rewrites the object's UVs."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        tile, ab = fn(f)
        for l, (a, b) in zip(f.loops, ab):
            l[uvl].uv = tile_uv(tile, a, b)
    bm.to_mesh(o.data)
    bm.free()


def vgroup_names(o):
    return {g.index: g.name for g in o.vertex_groups}


def transfer_weights(target, ref, smooth=2, pelvis_below=None):
    """Copy skin weights from `ref` (the body, a joined copy) to `target`: nearest face, interpolated by inverse distance."""
    names = vgroup_names(ref)
    for n in names.values():
        if n not in target.vertex_groups:
            target.vertex_groups.new(name=n)
    bm = bmesh.new()
    bm.from_mesh(ref.data)
    bm.faces.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bm)
    deform = bm.verts.layers.deform.verify()
    mw_t = target.matrix_world
    verts = target.data.vertices
    result = []
    for v in verts:
        loc, nrm, fi, dist = tree.find_nearest(mw_t @ v.co)
        face = bm.faces[fi]
        ws = {}
        tot = 0.0
        for fv in face.verts:
            d = max(1e-5, (fv.co - loc).length)
            wgt = 1.0 / d
            tot += wgt
            for gi, w in fv[deform].items():
                ws[gi] = ws.get(gi, 0.0) + w * wgt
        result.append({names[g]: w / tot for g, w in ws.items() if g in names})
    bm.free()
    # smooth over the mesh edges, so a hem or a strap does not tear
    adj = [set() for _ in verts]
    for e in target.data.edges:
        a, b = e.vertices
        adj[a].add(b)
        adj[b].add(a)
    for _ in range(smooth):
        new = []
        for i, w in enumerate(result):
            acc = {k: v * 2.0 for k, v in w.items()}
            tot = 2.0
            for j in adj[i]:
                for k, v in result[j].items():
                    acc[k] = acc.get(k, 0.0) + v
                tot += 1.0
            new.append({k: v / tot for k, v in acc.items()})
        result = new
    if pelvis_below is not None:
        z_hi, z_lo = pelvis_below
        for i, v in enumerate(verts):
            z = (mw_t @ v.co).z
            if z < z_hi:
                t = 1.0 if z <= z_lo else (z_hi - z) / (z_hi - z_lo)
                w = result[i]
                result[i] = {k: val * (1 - t) for k, val in w.items()}
                result[i]["pelvis"] = result[i].get("pelvis", 0.0) + t
    for i, w in enumerate(result):
        top = sorted(w.items(), key=lambda kv: -kv[1])[:4]
        s = sum(v for _, v in top) or 1.0
        for name, val in top:
            target.vertex_groups[name].add([i], val / s, "REPLACE")


def set_weights(target, per_vertex):
    """per_vertex(v_index, world_co) -> {bone: weight}"""
    mw = target.matrix_world
    for i, v in enumerate(target.data.vertices):
        w = per_vertex(i, mw @ v.co)
        s = sum(w.values()) or 1.0
        for name, val in w.items():
            if name not in target.vertex_groups:
                target.vertex_groups.new(name=name)
            target.vertex_groups[name].add([i], val / s, "REPLACE")


def mesh_from_grid(name, P, uv, close_u=False):
    """P[i][j] -> Vector, uv[i][j] -> (u, v); quads between (i, j), (i+1, j), (i+1, j+1), (i, j+1). Double sided by export."""
    nu, nv = len(P), len(P[0])
    verts = [P[i][j] for i in range(nu) for j in range(nv)]
    faces = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            a, b = i * nv + j, (i + 1) * nv + j
            faces.append((a, b, b + 1, a + 1))
    if close_u:
        i = nu - 1
        for j in range(nv - 1):
            a, b = i * nv + j, 0 * nv + j
            faces.append((a, b, b + 1, a + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    lay = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            i, j = divmod(vi, nv)
            lay.data[li].uv = uv[i][j]
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


# ------------------------------------------------------------------ the figure
CLOAK_ARC = (52, 308)          # the cloak's open front, degrees round the body (build_villager_rebuild.py closes it a little)
HOOK = None                    # build_villager_rebuild.py: called with the armature just before the export (None: nothing changes)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    M = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
    for n in ("Icosphere", "Male_Ranger_Acc_Pauldron", "Male_Ranger_Arms_Bracer", "Male_Ranger_Head_Hood", "Hair_Beard", "Male_Ranger_Body_Belt_2"):
        bpy.data.objects.remove(M.pop(n), do_unlink=True)

    # ---- the reference body for the weights: a joined copy of the garments as they were (the surface the new meshes ride on)
    refs = []
    for n in ("Male_Ranger_Body", "Male_Ranger_Arms", "Male_Ranger_Legs"):
        c = M[n].copy()
        c.data = M[n].data.copy()
        bpy.context.scene.collection.objects.link(c)
        refs.append(c)
    bpy.ops.object.select_all(action="DESELECT")
    for c in refs:
        c.select_set(True)
    bpy.context.view_layer.objects.active = refs[0]
    bpy.ops.object.join()
    ref = bpy.context.view_layer.objects.active
    ref.name = "ref_body"

    # ---- materials
    atlas_img = save_image("corin_atlas", paint_atlas(), os.path.join(TMP, "corin_atlas.jpg"), "JPEG")
    cloak_img = save_image("corin_cloak", paint_cloak(), os.path.join(TMP, "corin_cloak.png"), "PNG")
    hair_img = save_image("corin_hair", paint_hair(), os.path.join(TMP, "corin_hair.png"), "PNG")
    mat_atlas = make_material("Corin_Atlas", atlas_img)
    mat_cloak = make_material("Corin_Cloak", cloak_img)
    mat_hair = make_material("Corin_Hair", hair_img, rough=0.8)
    skin_mat = bpy.data.materials["MI_Regular_Male"]

    # ---- dress the ranger's own shapes
    def set_single_material(o, mat):
        o.data.materials.clear()
        o.data.materials.append(mat)

    # torso: the waistcoat (leather) over the chest and belly, the shirt (linen) at the neck and the shoulders. Front half of a tile for the
    # front, the back half for the back, so the buttons are only on the front.
    body = M["Male_Ranger_Body"]
    set_single_material(body, mat_atlas)

    def body_uv(f):
        front = f.normal.y < 0
        out = []
        for l in f.loops:
            p = l.vert.co
            out.append(((0.25 if front else 0.75) + p.x * 0.9, (p.z - 0.909) / (1.60 - 0.909) * 0.9 + 0.05))
        return "vest", out
    set_uvs(body, body_uv)

    # sleeves and hands
    arms = M["Male_Ranger_Arms"]
    names = [m.name for m in arms.data.materials]
    arms.data.materials.clear()
    arms.data.materials.append(mat_atlas)
    arms.data.materials.append(skin_mat)
    skin_uv = None
    bm = bmesh.new()
    bm.from_mesh(arms.data)
    uvl = bm.loops.layers.uv.active
    skin_pts = []
    for f in bm.faces:
        if names[f.material_index] == "MI_Regular_Male":
            skin_pts.extend(l[uvl].uv.copy() for l in f.loops)
    skin_uv = sum(skin_pts, Vector((0, 0))) / max(1, len(skin_pts))
    ROLL = 0.52
    for f in bm.faces:
        c = f.calc_center_median()
        if names[f.material_index] == "MI_Regular_Male":
            f.material_index = 1                                          # the hands, unchanged
            continue
        if abs(c.x) < ROLL:
            f.material_index = 0
            for l in f.loops:
                p = l.vert.co
                a = 0.75 + (p.y - 0.07) * 1.4
                b = 0.55 + (abs(p.x) - 0.2) * 1.1
                l[uvl].uv = tile_uv("linen", a, b)
        else:
            f.material_index = 1                                          # the forearm, bare: the body's own skin
            for l in f.loops:
                l[uvl].uv = skin_uv
    bm.to_mesh(arms.data)
    bm.free()

    # breeches (tan), and the wraps and boots
    legs = M["Male_Ranger_Legs"]
    set_single_material(legs, mat_atlas)
    set_uvs(legs, lambda f: ("breeches", [(0.5 + l.vert.co.x * 1.4, (l.vert.co.z - 0.423) / 0.628 * 0.9 + 0.05) for l in f.loops]))
    boots = M["Male_Ranger_Feet_Boots"]
    set_single_material(boots, mat_atlas)

    def boot_uv(f):
        c = f.calc_center_median()
        wrap = c.z > 0.32
        out = []
        front = f.normal.y < 0
        for l in f.loops:
            p = l.vert.co
            a = (0.25 if front else 0.75) + p.x * 1.2
            b = ((p.z - 0.30) / 0.28 * 0.9 + 0.05) if wrap else (p.z / 0.32 * 0.9 + 0.05)
            out.append((a, b))
        return ("wrap" if wrap else "boot"), out
    set_uvs(boots, boot_uv)
    belt = M["Male_Ranger_Body_Belt_1"]
    set_single_material(belt, mat_atlas)
    set_uvs(belt, lambda f: ("belt", [(0.5 + l.vert.co.x * 1.2, 0.5 + (l.vert.co.z - 1.21) * 9.0) for l in f.loops]))
    belt.name = "Corin_Belt"
    body.name, arms.name, legs.name, boots.name = "Corin_Waistcoat", "Corin_Sleeves", "Corin_Breeches", "Corin_Boots"

    head = M["SuperHero_Male"]
    hv = np.array([(head.matrix_world @ v.co)[:] for v in head.data.vertices])
    band = hv[(hv[:, 2] > 1.64) & (hv[:, 2] < 1.70)]
    cx, cy = (band[:, 0].min() + band[:, 0].max()) / 2, (band[:, 1].min() + band[:, 1].max()) / 2
    rx, ry = (band[:, 0].max() - band[:, 0].min()) / 2, (band[:, 1].max() - band[:, 1].min()) / 2
    ztop = hv[:, 2].max()
    print("HEAD", round(cx, 3), round(cy, 3), round(rx, 3), round(ry, 3), round(ztop, 3), "band y", round(band[:, 1].min(), 3), round(band[:, 1].max(), 3))

    # ---- the cloak: open at the front, hood down on the back, to mid-calf
    def cl_radius(z):
        """(rx, ry) of the cloak's ellipse at height z"""
        pts = [(1.605, 0.15, 0.135), (1.535, 0.265, 0.175), (1.45, 0.295, 0.195), (1.25, 0.325, 0.225), (1.05, 0.365, 0.255), (0.80, 0.415, 0.295), (0.42, 0.48, 0.34)]
        for (z1, rx1, ry1), (z0, rx0, ry0) in zip(pts, pts[1:]):
            if z <= z1 and z >= z0:
                t = (z1 - z) / (z1 - z0)
                return rx1 + (rx0 - rx1) * t, ry1 + (ry0 - ry1) * t
        return (pts[0][1], pts[0][2]) if z > pts[0][0] else (pts[-1][1], pts[-1][2])
    TH0, TH1 = math.radians(CLOAK_ARC[0]), math.radians(CLOAK_ARC[1])
    NC, NR = 34, 22
    ZC, ZH = 1.605, 0.42
    P, UV = [], []
    for i in range(NC + 1):
        s = i / NC
        th = TH0 + (TH1 - TH0) * s
        colP, colU = [], []
        for j in range(NR + 1):
            t = j / NR
            z = ZC + (ZH - ZC) * t
            rx_, ry_ = cl_radius(z)
            # the back hangs a little wider and flutters; the sides hold nearer the body
            back = max(0.0, -math.cos(th))
            k = 1.0 + 0.10 * back * t + 0.02 * math.sin(th * 5 + t * 3)
            colP.append(Vector((rx_ * k * math.sin(th), -ry_ * k * math.cos(th) + 0.02, z)))
            colU.append((s, 1.0 - t))
        P.append(colP)
        UV.append(colU)
    cloak = mesh_from_grid("Corin_Cloak", P, UV)
    # the hood, down: a soft bag at the back of the neck
    HP, HUV = [], []
    NH, NJ = 14, 7
    for i in range(NH + 1):
        s = i / NH
        th = math.radians(112) + math.radians(136) * s
        col, colu = [], []
        for j in range(NJ + 1):
            t = j / NJ
            z = 1.575 - 0.25 * t
            r = (0.115 + 0.05 * math.sin(math.pi * min(1.0, t * 1.1 + 0.15)) + 0.03 * t) * (1.0 + 0.1 * math.sin(s * 9))
            col.append(Vector((r * 1.15 * math.sin(th), -r * 0.95 * math.cos(th) + 0.035, z)))
            colu.append((0.30 + 0.40 * s, 0.97 - 0.30 * t))
        HP.append(col)
        HUV.append(colu)
    hood = mesh_from_grid("Corin_Hood", HP, HUV)
    bpy.ops.object.select_all(action="DESELECT")
    cloak.select_set(True)
    hood.select_set(True)
    bpy.context.view_layer.objects.active = cloak
    bpy.ops.object.join()
    cloak = bpy.context.view_layer.objects.active
    cloak.data.materials.append(mat_cloak)
    transfer_weights(cloak, ref, smooth=3, pelvis_below=(1.08, 0.88))

    # ---- hair: shoulder-length, wavy
    HZ0 = 1.69
    rzt = (ztop - HZ0) * 1.10
    HP, HUV = [], []
    NPHI, NE = 36, 7
    cap_edge = []
    def e_start(phi):
        front = abs(((phi + 180) % 360) - 180)           # the angle from the face: 0 at the face, 180 at the back
        if front < 50:
            return 40.0
        if front < 88:
            return 40.0 + (-6.0 - 40.0) * (front - 50) / 38.0
        return -6.0
    for i in range(NPHI + 1):
        phi = math.radians(360.0 * i / NPHI)             # 0 front, +x first
        es = math.radians(e_start(math.degrees(phi)))
        col, colu = [], []
        for j in range(NE + 1):
            t = j / NE
            e = es + (math.radians(90) - es) * t
            s_ = 1.065
            col.append(Vector((cx + rx * s_ * math.cos(e) * math.sin(phi), cy - ry * s_ * math.cos(e) * math.cos(phi) * 1.04, HZ0 + rzt * math.sin(e))))
            colu.append((i / NPHI * 2.0, 0.55 + 0.45 * t))
        HP.append(col)
        HUV.append(colu)
    cap = mesh_from_grid("Corin_HairCap", HP, HUV, close_u=False)
    # the curtain: from the cap's lower edge, falling at the back and the sides, widening and waving
    CP, CUV = [], []
    NR2 = 9
    phis = [math.radians(55 + 250.0 * i / 40) for i in range(41)]
    for i, phi in enumerate(phis):
        es = math.radians(e_start(math.degrees(phi)))
        base = Vector((cx + rx * 1.065 * math.cos(es) * math.sin(phi), cy - ry * 1.065 * math.cos(es) * math.cos(phi) * 1.04, HZ0 + rzt * math.sin(es)))
        back = max(0.0, -math.cos(phi))
        side = abs(math.sin(phi))
        ztip = 1.50 + 0.08 * (1 - back) + 0.035 * math.sin(i * 1.7)
        col, colu = [], []
        for j in range(NR2 + 1):
            t = j / NR2
            z = base.z + (ztip - base.z) * t
            spread = 1.0 + (0.45 + 0.45 * back) * t ** 1.3
            ph = phi + math.radians(3.5) * math.sin(t * 6.5 + i * 0.55)
            r_x, r_y = rx * 1.065 * spread, ry * 1.065 * spread * 1.04
            wob = 0.010 * math.sin(t * 9 + i * 0.8)
            x_ = cx + (r_x + wob) * math.sin(ph) * (math.cos(es) * (1 - t) + t * 1.0)
            y_ = cy - (r_y + wob) * math.cos(ph) * (math.cos(es) * (1 - t) + t * 1.0) + 0.015 * t
            col.append(Vector((x_, y_, z)))
            colu.append((i / 40 * 2.0, 0.60 - 0.60 * t))
        CP.append(col)
        CUV.append(colu)
    curtain = mesh_from_grid("Corin_HairCurtain", CP, CUV)
    bpy.ops.object.select_all(action="DESELECT")
    cap.select_set(True)
    curtain.select_set(True)
    bpy.context.view_layer.objects.active = cap
    bpy.ops.object.join()
    hair = bpy.context.view_layer.objects.active
    hair.name = "Corin_Hair"
    hair.data.materials.append(mat_hair)

    def hair_w(i, p):
        t = min(1.0, max(0.0, (1.66 - p.z) / 0.16))
        return {"Head": 1.0 - t, "neck_01": t} if t < 1 else {"neck_01": 1.0}
    set_weights(hair, hair_w)

    # ---- neckerchief: a knotted band round the neck with a point hanging at the front
    NP, NU = 18, 3
    SP, SUV = [], []
    for i in range(NP + 1):
        th = 2 * math.pi * i / NP
        col, colu = [], []
        for j in range(NU + 1):
            t = j / NU
            z = 1.600 - 0.040 * t
            r = 0.070 + 0.012 * t
            col.append(Vector((r * math.sin(th), 0.025 - r * 1.05 * math.cos(th), z)))
            colu.append((i / NP * 0.8 + 0.1, 0.3 + 0.4 * t))
        SP.append(col)
        SUV.append(colu)
    scarf = mesh_from_grid("Corin_Neckerchief", SP, SUV, close_u=True)
    # the hanging point: a V from the knot down the chest
    verts = [Vector((-0.04, -0.060, 1.585)), Vector((0.04, -0.060, 1.585)), Vector((0.0, -0.080, 1.525)), Vector((-0.015, -0.075, 1.595)), Vector((0.015, -0.075, 1.595))]
    me = bpy.data.meshes.new("Corin_ScarfPoint")
    me.from_pydata([tuple(v) for v in verts], [], [(0, 1, 2), (3, 4, 1, 0)])
    lay = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            lay.data[li].uv = tile_uv("scarf", 0.5, 0.5)
    pt = bpy.data.objects.new("Corin_ScarfPoint", me)
    bpy.context.scene.collection.objects.link(pt)
    for o in (scarf,):
        o.data.materials.append(mat_atlas)
    pt.data.materials.append(mat_atlas)
    # a knot: a small bump at the front of the throat
    bk = bmesh.new()
    bmesh.ops.create_uvsphere(bk, u_segments=8, v_segments=5, radius=0.020, matrix=Matrix.Translation((0.0, -0.07, 1.595)) @ Matrix.Diagonal((1.2, 0.9, 1.0, 1.0)))
    me2 = bpy.data.meshes.new("Corin_Knot")
    bk.to_mesh(me2)
    bk.free()
    lay = me2.uv_layers.new(name="UVMap")
    for li in range(len(me2.loops)):
        lay.data[li].uv = tile_uv("scarf", 0.5, 0.5)
    knot = bpy.data.objects.new("Corin_Knot", me2)
    bpy.context.scene.collection.objects.link(knot)
    knot.data.materials.append(mat_atlas)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (scarf, pt, knot):
        o.select_set(True)
    bpy.context.view_layer.objects.active = scarf
    bpy.ops.object.join()
    scarf = bpy.context.view_layer.objects.active
    set_weights(scarf, lambda i, p: {"neck_01": 1.0} if p.z > 1.55 else {"neck_01": 0.5, "spine_03": 0.5})

    # ---- satchel on the right hip (x < 0), strap over the left shoulder
    SB = Vector((-0.255, -0.14, 0.98))
    bs = bmesh.new()
    bmesh.ops.create_cube(bs, size=1.0, matrix=Matrix.Translation(SB) @ Matrix.Rotation(math.radians(-14), 4, "Z") @ Matrix.Diagonal((0.085, 0.24, 0.20, 1.0)))
    bmesh.ops.create_cube(bs, size=1.0, matrix=Matrix.Translation(SB + Vector((-0.010, 0, 0.098))) @ Matrix.Rotation(math.radians(-14), 4, "Z") @ Matrix.Diagonal((0.10, 0.25, 0.035, 1.0)))   # the flap's lip over the top
    bmesh.ops.bevel(bs, geom=bs.edges[:], offset=0.011, segments=2, affect="EDGES")
    me3 = bpy.data.meshes.new("Corin_Satchel")
    bs.to_mesh(me3)
    bs.free()
    lay = me3.uv_layers.new(name="UVMap")
    for poly in me3.polygons:
        for li in poly.loop_indices:
            co = me3.vertices[me3.loops[li].vertex_index].co
            lay.data[li].uv = tile_uv("satchel", 0.5 + (co.y - SB.y) * 1.2, 0.5 + (co.z - SB.z) * 1.6)
    satchel = bpy.data.objects.new("Corin_Satchel", me3)
    bpy.context.scene.collection.objects.link(satchel)
    satchel.data.materials.append(mat_atlas)
    # letters sticking out of the top: two folded sheets
    bl_ = bmesh.new()
    for k, (dy, dz) in enumerate(((-0.04, 0.125), (0.03, 0.13))):
        bmesh.ops.create_cube(bl_, size=1.0, matrix=Matrix.Translation(SB + Vector((-0.012, dy, dz))) @ Matrix.Rotation(math.radians(-14 + (8 if k else -6)), 4, "Z") @ Matrix.Rotation(math.radians(10 if k else -8), 4, "X") @ Matrix.Diagonal((0.055, 0.10, 0.05, 1.0)))
    me4 = bpy.data.meshes.new("Corin_Letters")
    bl_.to_mesh(me4)
    bl_.free()
    lay = me4.uv_layers.new(name="UVMap")
    for li in range(len(me4.loops)):
        lay.data[li].uv = tile_uv("paper", 0.3, 0.8)
    letters = bpy.data.objects.new("Corin_Letters", me4)
    bpy.context.scene.collection.objects.link(letters)
    letters.data.materials.append(mat_atlas)

    # the strap: from the satchel's top, up across the chest to the left shoulder, over, and down the back to the bag
    def push(p, off):
        """a point pushed out to the clothed surface at its height plus `off`"""
        z = p.z
        th = math.atan2(p.x, -(p.y - 0.02))
        rxc, ryc = cl_radius(z)
        on_cloak = math.radians(52) <= th % (2 * math.pi) <= math.radians(308)
        if on_cloak:
            return Vector((rxc * 1.0 * math.sin(th), -ryc * math.cos(th) + 0.02, z)) + Vector((math.sin(th) * off, -math.cos(th) * off, 0))
        bx = 0.205 if z < 1.45 else 0.17
        by = 0.135
        return Vector((bx * math.sin(th), -by * math.cos(th) + 0.02, z)) + Vector((math.sin(th) * off, -math.cos(th) * off, 0))
    path_xy = []
    # front diagonal: from the bag's top (right hip, x -0.20) to the left shoulder (x +0.14), then the back diagonal down to the bag
    front = [(-0.22, -0.14, 1.07), (-0.11, -0.145, 1.20), (0.00, -0.15, 1.34), (0.08, -0.14, 1.47), (0.15, -0.10, 1.56)]
    over = [(0.17, 0.00, 1.585), (0.155, 0.06, 1.565)]
    backs = [(0.14, 0.13, 1.48), (0.06, 0.20, 1.34), (-0.06, 0.22, 1.20), (-0.18, 0.19, 1.08), (-0.27, 0.07, 1.02)]
    pts = [push(Vector(p), 0.026) for p in front + over] + [push(Vector(p), -0.06) for p in backs]
    # a ribbon: two rows along the path, 0.035 wide, perpendicular to the path in the surface
    PP, PUV = [], []
    for k, p in enumerate(pts):
        d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        nrm = Vector((p.x, p.y - 0.02, 0)).normalized() if abs(p.x) + abs(p.y) > 0.01 else Vector((0, -1, 0))
        side = d.cross(nrm).normalized() * 0.019
        PP.append([p - side, p + side])
        PUV.append([(0.5 - 0.10, k / len(pts)), (0.5 + 0.10, k / len(pts))])
    strap = mesh_from_grid("Corin_Strap", [[Vector(a_), Vector(b_)] for a_, b_ in PP], [[tile_uv("satchel", 0.42, 0.30 + 0.01 * (k % 3)), tile_uv("satchel", 0.58, 0.30 + 0.01 * (k % 3))] for k in range(len(PP))])
    strap.data.materials.append(mat_atlas)
    for o in (satchel, letters, strap):
        pass
    bpy.ops.object.select_all(action="DESELECT")
    for o in (satchel, letters, strap):
        o.select_set(True)
    bpy.context.view_layer.objects.active = satchel
    bpy.ops.object.join()
    satchel = bpy.data.objects[satchel.name]
    satchel.name = "Corin_Satchel"
    transfer_weights(satchel, ref, smooth=1)

    # ---- the staff: its own node, grip at the origin, along +Z in Blender (+Y in glTF), 1.85 m
    SL, SBOT, STOP = 1.85, -0.90, 0.95
    bst = bmesh.new()
    NSEG = 10
    rings = [(SBOT, 0.022), (SBOT + 0.06, 0.026), (-0.2, 0.026), (0.2, 0.027), (STOP - 0.12, 0.028), (STOP - 0.05, 0.036), (STOP, 0.030)]
    vs = []
    for z, r in rings:
        vs.append([bst.verts.new((r * math.cos(2 * math.pi * k / NSEG), r * math.sin(2 * math.pi * k / NSEG), z)) for k in range(NSEG)])
    for a, b in zip(vs, vs[1:]):
        for k in range(NSEG):
            bst.faces.new((a[k], a[(k + 1) % NSEG], b[(k + 1) % NSEG], b[k]))
    bst.faces.new(vs[0][::-1])
    bst.faces.new(vs[-1])
    uvl = bst.loops.layers.uv.new("UVMap")
    for f in bst.faces:
        for l in f.loops:
            ang = math.atan2(l.vert.co.y, l.vert.co.x) / (2 * math.pi) + 0.5
            l[uvl].uv = tile_uv("staff", ang * 0.8 + 0.1, (l.vert.co.z - SBOT) / SL * 0.9 + 0.05)
    me5 = bpy.data.meshes.new("staff")
    bst.to_mesh(me5)
    bst.free()
    for p in me5.polygons:
        p.use_smooth = True
    staff = bpy.data.objects.new("staff", me5)
    bpy.context.scene.collection.objects.link(staff)
    staff.data.materials.append(mat_atlas)

    # ---- join the atlas-clothes into the armature, set the skin modifiers
    bpy.data.objects.remove(ref, do_unlink=True)
    for o in (cloak, hair, scarf, satchel):
        o.parent = arm
        o.parent_type = "OBJECT"
        mod = o.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
    # the body-derived meshes keep their own armature modifiers

    for o in bpy.data.objects:
        if o.type == "MESH":
            o.data.name = o.name
    if HOOK:
        HOOK(arm)
    # ---- export
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.data.objects:
        if o.type in ("MESH", "ARMATURE"):
            o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".raw.glb"
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    kw = dict(filepath=tmp, export_format="GLB", use_selection=True, export_yup=True, export_apply=False, export_texcoords=True, export_normals=True,
              export_materials="EXPORT", export_image_format="AUTO", export_cameras=False, export_lights=False, export_skins=True,
              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True)
    if "export_vertex_color" in props:
        kw["export_vertex_color"] = "NONE"
    bpy.ops.export_scene.gltf(**kw)
    finish(tmp, OUT)
    os.remove(tmp)
    print("CORIN_OUT", OUT)


def finish(src, dst):
    """alphaMode MASK (cutoff 0.5, double sided) for the cloak and the hair; leave the rest as the exporter wrote it."""
    data = open(src, "rb").read()
    jlen = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + jlen])
    rest = data[20 + jlen:]
    for m in j.get("materials", []):
        if m.get("name") in ("Corin_Cloak", "Corin_Hair"):
            m["alphaMode"] = "MASK"
            m["alphaCutoff"] = 0.5
            m["doubleSided"] = True
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    total = 12 + 8 + len(js) + len(rest)
    open(dst, "wb").write(data[:8] + struct.pack("<I", total) + struct.pack("<I", len(js)) + data[16:20] + js + rest)


if __name__ == "__main__":
    main()
