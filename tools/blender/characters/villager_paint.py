"""The villager's textures, round 6 (26 Dec 2026): muted, earthy, worn. Pure numpy; imported by build_villager_rebuild.py, which hands them to
build_corin_vale.py through its existing hooks (C.paint_atlas, C.paint_cloak, C.paint_hair), so corin-vale.glb still comes out as before.

What changed from round 5 (and from Corin's own painting in build_corin_vale.py):
  * every colour is brought down to the look sheet and the swatches (docs/art/swatches, docs/art/palettes): dull brick-rust, mid-brown leather,
    grey-green wool, linen the colour of old cream, tan breeches the colour of dry mud;
  * `cloth` weaves a real thread pattern (warp and weft threads of slightly different brightness and thickness, slubs and a soft mottle), visible
    in a close-up, for the wool (cloak, wraps), the linen (shirt) and the breeches;
  * `hide` is worn leather: creases where it bends, rubbed pale edges and seams, darker where it is handled;
  * `dirt` builds the dust up toward a hem, a knee, a boot;
  * the cloak is painted with CLEAN front edges (a turned, stitched hem band) and a ragged hem only.
Row 0 of every tile is its bottom (v = 0).
"""
import math

import numpy as np

import build_corin_vale as C

noise, fbm = C.noise, C.fbm


def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255.0


# ------------------------------------------------------------------ the palette (albedo, sRGB). Judged against the sheet and the swatches.
PAL = {
    "cloak": hexc("#7C8067"), "wrap": hexc("#7F7E64"), "olive": hexc("#68694A"), "rust": hexc("#8C4D39"),
    "linen": hexc("#D8CBA8"), "vest": hexc("#8C6444"), "belt": hexc("#6A4C30"), "breeches": hexc("#B49B70"),
    "boot": hexc("#92683F"), "satchel": hexc("#8A6848"), "scarf": hexc("#8E503B"), "staff": hexc("#A38158"),
    "paper": hexc("#DDD2B6"), "dust": hexc("#8E8873"), "mud": hexc("#4E3E2A"), "hair": hexc("#CFCBC4"),
}


def luma(img):
    return img.mean(2, keepdims=True)


def cloth(h, w, base, seed, period=4, slub=0.10, mottle=0.10, thread=0.20, twill=False):
    """A woven cloth: warp threads run up the tile, weft threads across; each thread has its own brightness, the over-under pattern shows as a
    checker of light and shade, and a soft mottle and a few thick slubs break it up. `period` is pixels per thread pair."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.random.default_rng(seed)
    nx, ny = int(w // (period / 2)) + 2, int(h // (period / 2)) + 2
    colv = 1.0 + 0.10 * (r.random(nx) - 0.5) * 2                              # per-thread brightness
    rowv = 1.0 + 0.10 * (r.random(ny) - 0.5) * 2
    xi, yi = (x / (period / 2)).astype(int), (y / (period / 2)).astype(int)
    over = ((xi + (yi if not twill else 0) + (yi // 2 if twill else 0)) % 2).astype(np.float32)      # plain weave: a checker; twill: a diagonal
    fx = np.abs(((x / (period / 2)) % 1.0) - 0.5) * 2                          # across a thread: 0 at its middle, 1 at the gap
    fy = np.abs(((y / (period / 2)) % 1.0) - 0.5) * 2
    shade = np.where(over > 0.5, 1.0 - 0.5 * fx ** 2, 1.0 - 0.5 * fy ** 2)    # a round thread: light on its crown, dark at the gaps
    th = shade * np.where(over > 0.5, colv[xi.clip(0, nx - 1)], rowv[yi.clip(0, ny - 1)])
    sl = np.clip(noise(h, w, 7, seed + 3) * 2.2 - 1.15, 0, 1)                  # slubs: patches where the thread is thick and pale
    m = fbm(h, w, seed + 11, (48, 16, 6, 2))
    v = 1.0 + thread * (th - 0.85) + mottle * (m - 0.5) * 2 + slub * sl * 0.8
    return base[None, None, :] * v[:, :, None]


def hide(h, w, base, seed, crease=0.22, wear=0.22):
    """Worn leather: big soft mottling, fine grain, creases (dark lines where it bends), scuffs paler than the hide."""
    m = fbm(h, w, seed, (48, 16, 6, 2))
    grain = noise(h, w, 2, seed + 4)
    n1 = noise(h, w, 22, seed + 8)
    n2 = noise(h, w, 9, seed + 12)
    cr = np.exp(-np.abs(n1 - 0.5) / 0.035) * 0.9 + np.exp(-np.abs(n2 - 0.5) / 0.03) * 0.6              # a web of crease lines
    v = 1.0 + 0.26 * (m - 0.5) + 0.07 * (grain - 0.5) - crease * np.clip(cr, 0, 1)
    img = base[None, None, :] * v[:, :, None]
    scuff = np.clip(noise(h, w, 6, seed + 7) * 1.9 - 1.1, 0, 1)[:, :, None]
    return img + wear * scuff * (np.array([0.62, 0.50, 0.38], np.float32)[None, None, :] - img) * 0.55


def rubbed(img, mask, amount=0.5):
    """Paler, dry, worn leather where `mask` (0..1, h x w) is: the edges and the seams."""
    pale = np.array([0.60, 0.48, 0.35], np.float32)[None, None, :]
    return img + amount * mask[:, :, None] * (pale - img)


def dirt(img, amount, seed, dust=None, power=1.6, vgrad=None):
    """Dust and mud building up toward the bottom of the tile (v = 0), or toward `vgrad` (a function of v in 0..1 returning 0..1)."""
    h, w = img.shape[:2]
    v = np.linspace(0, 1, h)[:, None]
    build = (1.0 - v) ** power if vgrad is None else vgrad(v)
    n = fbm(h, w, seed, (40, 14, 5, 2))
    dm = np.clip(build * (0.50 + 0.8 * n) * amount, 0, 0.70)[:, :, None]
    dc = (PAL["dust"] if dust is None else dust)[None, None, :]
    return img * (1 - dm) + dc * (0.62 + 0.38 * luma(img).clip(0.0, 1.0)) * dm


def stitch(img, x0, y0, x1, y1, col, gap=6, ln=3):
    C.stitches(img, x0, y0, x1, y1, col, gap=gap, ln=ln)


def patch(img, x0, y0, x1, y1, col, seed):
    """A square of woven cloth sewn on: its own weave, darker folded edges, a line of stitches just inside, a little frayed."""
    h, w = img.shape[:2]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w - 1, x1), min(h - 1, y1)
    ph, pw = y1 - y0, x1 - x0
    if ph < 8 or pw < 8:
        return
    p = cloth(ph, pw, col, seed, period=6, thread=0.28, mottle=0.14)
    p[:2, :], p[-2:, :], p[:, :2], p[:, -2:] = p[:2, :] * 0.62, p[-2:, :] * 0.62, p[:, :2] * 0.62, p[:, -2:] * 0.62
    img[y0:y1, x0:x1, :] = p
    stitch(img, x0 + 5, y0 + 5, x1 - 5, y1 - 5, col * 0.52, gap=8, ln=4)


# ------------------------------------------------------------------ the atlas
def paint_atlas():
    """1024 x 1024, tiles as build_corin_vale.TILES (build_villager_rebuild.py re-lays them and draws the face over its square)."""
    A = np.full((C.ATLAS, C.ATLAS, 3), 0.5, np.float32)
    P = PAL

    # linen: the shirt and its sleeves. left half the front (laces), right half the back; the sleeves' rolled cuffs. Plain weave, plainly visible.
    x0, y0, x1, y1 = C.px("linen")
    h, cw = y1 - y0, x1 - x0
    t = cloth(h, cw, P["linen"], 11, period=4, thread=0.24, mottle=0.07, slub=0.10)
    t *= (0.78 + 0.22 * np.linspace(0, 1, h)[:, None, None])
    for k in range(5):                                                                    # the rolled cuff: fold lines near the top of the sleeve mapping
        yy = int(h * (0.86 + 0.02 * k))
        t[yy:yy + 2, cw // 2:, :] *= 0.78
    for k in range(7):                                                                    # laces at the throat
        yy = int(h * (0.78 - k * 0.022))
        t[yy:yy + 2, int(cw * 0.20):int(cw * 0.30), :] *= 0.52
    sweat = np.clip(fbm(h, cw, 19, (30, 10, 4)) * 1.7 - 0.85, 0, 1)[:, :, None]            # creases and old sweat stains: a pale tea colour, no big blotches
    t = t * (1 - 0.10 * sweat) + np.array([0.62, 0.52, 0.34], np.float32)[None, None, :] * 0.10 * sweat * luma(t)
    A[y0:y1, x0:x1] = dirt(t, 0.25, 12, power=2.2)

    # the torso: a mid-brown worn leather waistcoat, the linen at the V of the neck, collar and shoulders (layout as build_corin_vale.py paint_atlas)
    x0, y0, x1, y1 = C.px("vest")
    h, cw = y1 - y0, x1 - x0
    lea = hide(h, cw, P["vest"], 21, crease=0.28, wear=0.20)
    lin = cloth(h, cw, P["linen"], 12, period=4, thread=0.24, mottle=0.07)
    lea *= (0.78 + 0.22 * np.linspace(0, 1, h)[:, None, None])
    yy, xx = np.mgrid[0:h, 0:cw].astype(np.float32)
    bb = (yy / h - 0.05) / 0.9
    half = (xx / cw) < 0.5
    ax = np.where(half, (xx / cw - 0.25) / 0.9, (xx / cw - 0.75) / 0.9)
    zz = 0.909 + bb * (1.60 - 0.909)
    shirt_front = zz > (1.36 + 4.2 * np.abs(ax))
    shirt_back = zz > 1.545
    shoulder = (np.abs(ax) > 0.185) & (zz > 1.33)
    shirt = np.where(half, shirt_front, shirt_back) | shoulder
    # rubbed pale at the front opening, the hem and where the strap crosses; darker, greasy where the hands handle it (the lower front)
    frontline = np.exp(-np.abs(xx / cw - 0.25) / 0.012) * half * (zz < 1.36)
    hem = np.exp(-np.abs(zz - 0.93) / 0.012) * 0.8
    edge_v = np.exp(-np.abs(np.abs(ax) - 0.185) / 0.010) * (zz < 1.33) * 0.5                  # the armhole
    lea = rubbed(lea, np.clip(frontline * 0.9 + hem + edge_v, 0, 1), 0.55)
    handled = np.clip(1 - np.abs(bb - 0.22) / 0.22, 0, 1) * half[:, :] * np.clip(fbm(h, cw, 33, (30, 10, 4)) * 1.6 - 0.4, 0, 1)
    lea = lea * (1 - 0.22 * handled[:, :, None])
    t = np.where(shirt[:, :, None], lin, lea)
    edge = (shirt != np.roll(shirt, 1, 0)) | (shirt != np.roll(shirt, 1, 1))
    t = np.where(edge[:, :, None], t * 0.62, t)
    for k in range(6):                                                                    # buttons down the front (horn, dark)
        cy, cx = int(h * (0.12 + 0.105 * k)), int(cw * 0.25) + 14
        t[cy - 4:cy + 4, cx - 4:cx + 4, :] = np.array([0.24, 0.17, 0.11], np.float32)
        t[cy - 1:cy + 1, cx - 1:cx + 1, :] = np.array([0.38, 0.30, 0.20], np.float32)
    for k in range(5):
        cy = int(h * (0.80 - 0.022 * k))
        t[cy:cy + 2, int(cw * 0.22):int(cw * 0.28), :] *= 0.52
    stitch(t, int(cw * 0.25) - 10, 8, int(cw * 0.25) - 10, h - 9, P["vest"] * 0.55, gap=7, ln=3)
    A[y0:y1, x0:x1] = dirt(t, 0.18, 22, power=2.4)

    # tan breeches: dry-mud tan, worn knees, a dull brick-rust patch on the right knee and one on the left thigh, dust at the hem
    x0, y0, x1, y1 = C.px("breeches")
    h, cw = y1 - y0, x1 - x0
    t = cloth(h, cw, P["breeches"], 31, period=4, thread=0.20, mottle=0.10)
    t *= (0.84 + 0.16 * np.linspace(0, 1, h)[:, None, None])
    kn = np.clip(fbm(h, cw, 77, (40, 14, 5)) * 1.8 - 0.8, 0, 1)
    kb = np.clip(1 - np.abs(np.linspace(0, 1, h) - 0.29) / 0.09, 0, 1)[:, None]            # the knees: rubbed paler, then creased darker behind
    t = t * (1 - 0.10 * kb[:, :, None] * kn[:, :, None]) + 0.05 * kb[:, :, None] * kn[:, :, None]
    patch(t, int(cw * 0.31), int(h * 0.12), int(cw * 0.45), int(h * 0.27), P["rust"] * 0.95, 33)       # the right knee
    patch(t, int(cw * 0.60), int(h * 0.62), int(cw * 0.72), int(h * 0.75), P["rust"] * 0.88, 34)       # the left thigh
    A[y0:y1, x0:x1] = dirt(t, 0.7, 35, power=1.7, vgrad=lambda v: np.clip(1 - v / 0.45, 0, 1) ** 1.3 + 0.45 * np.exp(-((v - 0.29) / 0.07) ** 2))

    # grey-green wool leg wraps: wound bands one over the other, a thicker twill, dust and mud toward the boot
    x0, y0, x1, y1 = C.px("wrap")
    h, cw = y1 - y0, x1 - x0
    t = cloth(h, cw, P["wrap"], 41, period=5, thread=0.28, mottle=0.12, slub=0.14, twill=True)
    for k in range(9):                                                                    # the wrapping's overlapping bands: a lit upper edge, a shadowed lower edge
        yy = int(h * (0.10 + 0.10 * k))
        t[yy:yy + 3, :, :] *= 0.70
        t[yy + 3:yy + 6, :, :] *= 1.06
    t *= (0.82 + 0.18 * np.linspace(0, 1, h)[:, None, None])
    A[y0:y1, x0:x1] = dirt(t, 0.55, 42, dust=PAL["mud"] * 1.3, power=1.4)

    # laced leather walking boots: scuffed, creased at the ankle and across the toe, the lacing pale, dirt toward the sole
    x0, y0, x1, y1 = C.px("boot")
    h, cw = y1 - y0, x1 - x0
    t = hide(h, cw, P["boot"], 51, crease=0.34, wear=0.34)
    t *= (0.78 + 0.22 * np.linspace(0, 1, h)[:, None, None])
    vv = np.linspace(0, 1, h)[:, None]
    toe = np.exp(-((vv - 0.20) / 0.07) ** 2) * np.clip(fbm(h, cw, 52, (30, 10, 4)) * 2.0 - 0.7, 0, 1)
    t = rubbed(t, np.clip(toe, 0, 1), 0.7)
    for k in range(8):                                                                    # the laces: pale cord in X's up the front
        yy = int(h * (0.35 + 0.075 * k))
        t[yy:yy + 3, int(cw * 0.18):int(cw * 0.32), :] = np.array([0.66, 0.58, 0.42], np.float32)
        t[yy + 3:yy + 4, int(cw * 0.18):int(cw * 0.32), :] *= 0.5
    ank = np.exp(-((vv - 0.52) / 0.05) ** 2)                                               # ankle creases: dark folds
    t = t * (1 - 0.30 * (ank * np.clip(noise(h, cw, 5, 53) * 2.2 - 0.5, 0, 1)))[:, :, None]
    A[y0:y1, x0:x1] = dirt(t, 0.7, 54, dust=PAL["mud"] * 1.2, power=1.3)

    # satchel: worn brown leather, a flap, two buckles, stitching, rubbed edges
    x0, y0, x1, y1 = C.px("satchel")
    h, cw = y1 - y0, x1 - x0
    t = hide(h, cw, P["satchel"], 61, crease=0.26, wear=0.26)
    yy, xx = np.mgrid[0:h, 0:cw].astype(np.float32)
    edgem = np.exp(-np.minimum.reduce([xx, cw - xx, yy, h - yy]) / 5.0)
    flap_e = np.exp(-np.abs(yy - h * 0.40) / 3.0)
    t = rubbed(t, np.clip(edgem * 0.9 + flap_e * 0.5, 0, 1), 0.55)
    stitch(t, 8, 8, cw - 9, h - 9, P["belt"] * 0.9, gap=7, ln=4)
    t[int(h * 0.40):int(h * 0.40) + 2, :, :] *= 0.52
    for bx in (0.28, 0.72):
        cx, cy = int(cw * bx), int(h * 0.43)
        t[cy - 11:cy + 11, cx - 8:cx + 8, :] = np.array([0.46, 0.40, 0.24], np.float32)     # an old brass-grey buckle
        t[cy - 6:cy + 6, cx - 3:cx + 3, :] = np.array([0.20, 0.17, 0.12], np.float32)
        t[cy + 11:cy + 17, cx - 5:cx + 5, :] = P["belt"]
    A[y0:y1, x0:x1] = dirt(t, 0.55, 62, power=1.5)

    # neckerchief: dull brick-rust cotton, a soft weave
    x0, y0, x1, y1 = C.px("scarf")
    t = cloth(y1 - y0, x1 - x0, P["scarf"], 71, period=4, thread=0.18, mottle=0.10)
    A[y0:y1, x0:x1] = t

    # the staff: long grain, knots, worn pale where the hand grips, dark with age near the foot
    x0, y0, x1, y1 = C.px("staff")
    h, cw = y1 - y0, x1 - x0
    g = noise(h, cw, 40, 81)
    g2 = noise(1, cw, 3, 82)[0]
    t = P["staff"][None, None, :] * (0.82 + 0.38 * (0.5 * g + 0.5 * g2[None, :]))[:, :, None]
    t *= (0.95 - 0.30 * np.exp(-np.linspace(0, 1, h) / 0.12))[:, None, None]
    for k in range(5):
        yy = int(h * (0.12 + 0.19 * k))
        t[yy:yy + 4, :, :] *= 0.60
    grip = np.exp(-((np.linspace(0, 1, h) - 0.55) / 0.10) ** 2)[:, None, None]
    t = t * (1 - 0.12 * grip) + 0.10 * grip * np.array([0.9, 0.75, 0.55], np.float32)
    A[y0:y1, x0:x1] = t

    # belt: dark, creased leather, a worn brass-grey buckle
    x0, y0, x1, y1 = C.px("belt")
    h, cw = y1 - y0, x1 - x0
    t = hide(h, cw, P["belt"], 91, crease=0.3, wear=0.3)
    t = rubbed(t, np.exp(-np.minimum(np.arange(h), h - np.arange(h))[:, None] / 3.0) * np.ones((1, cw), np.float32), 0.5)
    t[int(h * 0.30):int(h * 0.70), int(cw * 0.42):int(cw * 0.58), :] = np.array([0.46, 0.40, 0.24], np.float32)
    t[int(h * 0.38):int(h * 0.62), int(cw * 0.46):int(cw * 0.54), :] = np.array([0.17, 0.14, 0.10], np.float32)
    A[y0:y1, x0:x1] = t

    # folded letters: old cream paper, ruled lines, a rust wax dab
    x0, y0, x1, y1 = C.px("paper")
    h, cw = y1 - y0, x1 - x0
    t = cloth(h, cw, P["paper"], 101, period=5, thread=0.04, mottle=0.06, slub=0.0)
    for k in range(10):
        yy = int(h * (0.2 + 0.07 * k))
        t[yy:yy + 1, int(cw * 0.12):int(cw * 0.88), :] *= 0.55
    t[int(h * 0.45):int(h * 0.55), int(cw * 0.45):int(cw * 0.55), :] = P["rust"] * 0.9
    A[y0:y1, x0:x1] = t
    return np.clip(A, 0, 1)


# ------------------------------------------------------------------ the cloak
def paint_cloak():
    """512 x 1024 RGBA. u runs round the back from the left front edge (u = 0) to the right (u = 1); v is 0 at the hem, 1 at the collar.
    Worn grey-green wool, a visible weave, patches (back and right side), dust toward the hem. The FRONT EDGES are clean: a turned hem band,
    stitched; only the hem is ragged."""
    W, H = 512, 1024
    P = PAL
    img = np.zeros((H, W, 4), np.float32)
    rgb = cloth(H, W, P["cloak"], 5, period=5, thread=0.26, mottle=0.12, slub=0.16, twill=True)
    streak = noise(1, W, 6, 17)[0]
    rgb *= (0.92 + 0.16 * streak[None, :])[:, :, None]
    fold = 0.5 + 0.5 * np.sin(np.linspace(0, 2 * math.pi * 7, W) + 2 * noise(1, W, 30, 3)[0])
    rgb *= (0.90 + 0.10 * fold[None, :])[:, :, None]
    sun = np.clip(fbm(H, W, 9, (80, 30, 10)) * 1.5 - 0.55, 0, 1)[:, :, None]                # sun-faded, paler, greyer patches
    rgb = rgb * (1 - 0.18 * sun) + luma(rgb) * 1.08 * 0.18 * sun
    rgb = dirt(rgb, 0.60, 14, power=1.55)                                                    # dust and mud, thick at the hem
    # the hood's square (u .34 .. .66, v .72 .. .97) stays plain wool; patches go on the back and the right side around it
    # round 7: four, in worn tan and brown like the sheet's (two on the back, one on each side), not eight in red and olive
    tan = np.array(hexc("#94795A"), np.float32)
    for (cu, cv, pw_, ph_, col, sd) in ((0.66, 0.50, 0.10, 0.13, tan, 1), (0.60, 0.68, 0.07, 0.08, tan * 0.90, 2), (0.10, 0.62, 0.08, 0.10, tan * 0.95, 3), (0.36, 0.27, 0.09, 0.08, tan * 0.86, 5)):
        patch(rgb, int((cu - pw_ / 2) * W), int((cv - ph_ / 2) * H), int((cu + pw_ / 2) * W), int((cv + ph_ / 2) * H), col, 200 + sd)
    sy = int(H * 0.13)                                                                      # a hem seam and its stitches
    for x in range(0, W, 6):
        rgb[sy:sy + 1, x:x + 3, :] *= 0.60
    # the turned hem along both front edges and the collar: a doubled band, a stitched line, a little darker and flatter
    B = 16
    band = np.zeros((H, W), np.float32)
    band[:, :B] = 1
    band[:, W - B:] = 1
    rgb = rgb * (1 - 0.18 * band[:, :, None]) + 0.0
    for xs in (B - 1, W - B):
        rgb[:, xs:xs + 1, :] *= 0.62                                                        # the fold's shadow
    for xs in (B // 2, W - 1 - B // 2):
        for y in range(0, H, 8):
            rgb[y:y + 4, xs:xs + 1, :] *= 0.50                                              # a line of stitches
    rgb[H - 12:H - 11, :, :] *= 0.62
    for y in (H - 16,):
        for x in range(0, W, 8):
            rgb[y:y + 1, x:x + 4, :] *= 0.55
    img[:, :, :3] = np.clip(rgb * 1.10, 0, 1)
    # alpha: only the hem is ragged. Strands of different length, a few long threads hanging from the lowest.
    col_cut = (0.012 + 0.07 * noise(1, W, 5, 29)[0] + 0.045 * np.random.default_rng(31).random(W)) * H
    fray = np.arange(H)[:, None]
    a = (fray > col_cut[None, :]).astype(np.float32)
    edge = np.clip((col_cut[None, :] + 16 - fray) / 16.0, 0, 1) * (a > 0.5)
    img[:, :, :3] = img[:, :, :3] * (1 - 0.45 * edge[:, :, None]) + np.array([0.50, 0.48, 0.38], np.float32)[None, None, :] * 0.45 * edge[:, :, None]
    img[:, :, 3] = a
    return np.clip(img, 0, 1)


def paint_hood(size):
    """The hood's own square: the cloak's wool, u round the neck, v from the lining at the neck (1) over the rim to the tuck (0); the crease between its two rolls darker, the
    rim's stitches, worn pale along the crests, a small patch."""
    W = H = size
    rgb = cloth(H, W, PAL["cloak"], 5, period=5, thread=0.22, mottle=0.12, slub=0.14, twill=True)
    v = ((np.arange(H) + 0.5) / H)[:, None]
    u = ((np.arange(W) + 0.5) / W)[None, :]
    wob = 0.012 * np.sin(u * 40) + 0.008 * np.sin(u * 95 + 1)
    g = lambda c, w: np.exp(-((v + wob - c) / w) ** 2)
    k = 1 - 0.30 * g(0.47, 0.030) - 0.25 * np.clip((v - 0.86) / 0.14, 0, 1) - 0.20 * np.clip((0.10 - v) / 0.10, 0, 1) + 0.12 * g(0.70, 0.07) + 0.08 * g(0.34, 0.06)
    for c, a in ((0.27, 0.12), (0.17, 0.12)):                                                # folds sagging across the bag
        k = k - a * np.exp(-((v - c - 0.05 * np.cos((u - 0.5) * 9)) / 0.012) ** 2) * np.exp(-((u - 0.5) / 0.22) ** 2)
    rgb = rgb * k[:, :, None]
    y = int(0.60 * H)
    for x in range(0, W, 9):
        rgb[y:y + 2, x:x + 5] *= 0.62
    patch(rgb, int(0.60 * W), int(0.20 * H), int(0.67 * W), int(0.32 * H), np.array(hexc("#94795A"), np.float32) * 0.95, 231)
    return np.clip(rgb, 0, 1)


def small_cloak():
    """The cutout at 256 x 512 (the file is under 1.5 MB): the same painting, boxed down; the alpha cut at a half."""
    a = paint_cloak()
    h, w = a.shape[:2]
    a = a.reshape(h // 2, 2, w // 2, 2, 4).mean((1, 3))
    a[:, :, 3] = (a[:, :, 3] > 0.5).astype(np.float32)
    return a


# ------------------------------------------------------------------ the hair's strand texture
def paint_hair():
    """256 x 256 RGBA, light grey (the game multiplies it by the hair colour): wavy strands in locks, each lock a different brightness, darker
    roots, and tips that come to ragged points. u across, v 1 at the roots, 0 at the tips. Each card takes a different window of u."""
    S = 256
    img = np.zeros((S, S, 4), np.float32)
    r = np.random.default_rng(7)
    streak = np.zeros((S, S), np.float32)
    ys = np.arange(S)
    for i in range(240):
        x0 = r.random() * S
        amp, ph, fr = r.random() * 6 + 2, r.random() * 6.28, r.random() * 2.2 + 0.8
        shade = 0.40 + 0.60 * r.random()
        for y, x in zip(ys, x0 + amp * np.sin(ph + ys / S * fr * 6.28)):
            xi = int(x) % S
            streak[y, xi] = max(streak[y, xi], shade)
            streak[y, (xi + 1) % S] = max(streak[y, (xi + 1) % S], shade * 0.75)
    lockshade = 0.88 + 0.12 * noise(1, S, 28, 4)[0]                                          # one lock paler than the next
    base = 0.70 + 0.30 * fbm(S, S, 3, (32, 10, 4))
    v = np.linspace(0, 1, S)[:, None]
    rgb = PAL["hair"][None, None, :] * (0.62 + 0.38 * streak)[:, :, None] * base[:, :, None] * lockshade[None, :, None]
    rgb *= (0.60 + 0.40 * v)[:, :, None]                                                      # roots darker, ends a little lighter
    img[:, :, :3] = np.clip(rgb, 0, 1)
    # tips come to points: the strand's length varies by column and each lock narrows to a few strands at its end
    cut = (0.05 + 0.34 * noise(1, S, 9, 5)[0] ** 1.2 + 0.14 * r.random(S)) * S
    a = (np.arange(S)[:, None] > cut[None, :]).astype(np.float32)
    thin = np.clip((np.arange(S)[:, None] / S) / 0.62, 0, 1)                                  # near the tips only the strands remain
    a *= np.where(streak > 0, 1.0, thin ** 2.2)
    a = np.where(np.arange(S)[:, None] > 0.62 * S, 1.0, a)
    img[:, :, 3] = (a > 0.5).astype(np.float32)
    return img
