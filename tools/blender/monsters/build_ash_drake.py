"""The Ash Drake (MON-02), after docs/art/sheets/monster-ash-drake.png and .md: a legless, eel-bodied drake paved in slate, embers in the cracks.

    <python with bpy> tools/blender/bpy_run.py tools/blender/monsters/build_ash_drake.py -- [--out FILE] [--work DIR]

One closed skin, laid out by hand in rings and columns that run along the cracks between his slabs, so the stone bends where the cracks are and
the slabs stay whole. The head is a sculpt (sculpt.py) that the rings are drawn on to; the mouth is a real one, with a palate and a floor. The
slabs' own shape, the lip scales and the pebbles are in the normal map; the glow is a picture of its own. The skeleton and the moves are in
ash_drake_moves.py. Metres. Faces -Y, his left is +X, lies on Z = 0; `s` is the distance from the snout.
"""
import argparse
import json
import os
import struct
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sculpt as S  # noqa: E402
import ash_drake_moves as V  # noqa: E402
from sculpt import sm, lay, rgb, pchip  # noqa: E402
from ash_drake_moves import Y0, LONG, outline  # noqa: E402

SEAM = 0.46                                                 # where the head ends and the slabs begin
CORNER = 0.345                                              # the corner of the mouth
STEP = 36.0                                                 # ten slabs round him, a crack at each multiple of this (0 is level with his left side)

SLATE, LIT, DEEP = rgb("#6E6B66"), rgb("#9A968E"), rgb("#45423F")
CRACK = rgb("#1C1411")
EMBER, HOT, AMBER = rgb("#D2541E"), rgb("#FFB04A"), rgb("#D9A441")


def line(xs, ys):
    return lambda s: pchip(xs, ys, np.asarray(s, float))


MOUTH = line([0, .10, .20, .30, .345, .46], [.040, .043, .051, .067, .078, .098])            # the height of the mouth's line
BROW = line([0, .06, .10, .18, .26, .34, .42, .46], [.090, .094, .104, .130, .160, .174, .184, .190])      # and of the line from nostril to eye to neck
EYE_S, EYE_Z = 0.254, 0.1580
NOSE = np.array((0.031, 0.036, 0.107))                       # a nostril: across, s, up


# ------------------------------------------------------------------ the head's sculpt
def head(h=0.005):
    F = S.Field((-0.27, Y0 - 0.03, -0.03), (0.27, Y0 + 0.66, 0.40), h)
    s = np.array([0.045, .08, .12, .16, .20, .24, .28, .32, .36, .40, .46, .52, .60, .68])
    w, t, z = outline(s).T
    P = [(0, Y0 + a, c) for a, c in zip(s, z)]
    F.loft(P, [(a, b - c, c * 1.03) for a, b, c in zip(w, t, z)], 0.0, power=2.45)
    F.ball((0, Y0 + 0.050, 0.052), (0.066, 0.050, 0.054), 0.012)                                # the blunt end of the snout
    y = lambda a: Y0 + a
    F.loft([(.050, y(.10), .109), (.066, y(.16), .139), (.083, y(.215), .176), (.109, y(.275), .200), (.139, y(.34), .200), (.144, y(.42), .211)],     # the armoured brow
           [.007, .011, .017, .023, .020, .008], 0.015, mirror=True)
    F.ball((.150, y(.375), .100), (.036, .085, .060), 0.03, mirror=True)                        # the jaw's muscle
    F.ball((.031, y(.038), .101), (.023, .027, .020), 0.012, mirror=True)                       # the swelling round each nostril
    F.ball((.037, y(.030), .115), (.0105, .0145, .013), 0.004, mirror=True, mode="carve")
    e = on(F, EYE_S, EYE_Z)
    F.ball(e + (.012, 0, -.001), (.018, .036, .0185), 0.012, mirror=True, mode="carve")         # the socket under the brow
    F.ball(e + (-.005, -.002, 0), (.0190, .0240, .0175), 0.003, mirror=True)                    # and the eye in it
    return F


def on(F, s, z):
    return S.on_skin(F, Y0 + s, z, 0.02, 0.26)


def axis(s):
    """The height the columns fan out from."""
    s = np.asarray(s, float)
    a, b = MOUTH(np.minimum(s, .46)) + 0.010, outline(s)[..., 2]
    k = sm(0.33, 0.60, s)
    return a * (1 - k) + b * k


def cast(F, o, d, far=0.42):
    """The outermost skin of F along rays from o toward d."""
    t = np.linspace(0, far, 260)
    v = np.stack([F.sample(o + d * k) for k in t], 1)
    i = (v < 0).shape[1] - 1 - np.argmax((v < 0)[:, ::-1], 1)
    i = np.clip(i, 0, len(t) - 2)
    r = np.arange(len(o))
    a, b = v[r, i], v[r, i + 1]
    return o + d * (t[i] + (t[1] - t[0]) * np.clip(a / np.where(np.abs(a - b) < 1e-9, 1e-9, a - b), 0, 1))[:, None]


def body(s, th):
    """The skin of the body, from its outline: a round section a little flat underneath."""
    w, h, z = np.moveaxis(outline(s), -1, 0)
    c, n = np.cos(th), np.sin(th)
    up = np.where(n > 0, h - z, z * 1.03)
    p = 2.15
    r = ((np.abs(c) / w) ** p + (np.abs(n) / up) ** p) ** (-1 / p)
    return np.stack([r * c, Y0 + s, np.maximum(z + r * n, 0.0)], -1)


def surface(F, s, th):
    """The bare skin at s and th (flat arrays), head melted into body."""
    P = body(s, th)
    a = axis(s)
    k = sm(0.44, 0.60, s)
    m = s < 0.60
    if m.any():
        o = np.stack([0 * s[m], Y0 + s[m], a[m]], 1)
        d = np.stack([np.cos(th[m]), 0 * s[m], np.sin(th[m])], 1)
        Q = cast(F, o, d)
        Q[:, 2] = np.maximum(Q[:, 2], 0)
        P[m] = Q * (1 - k[m])[:, None] + P[m] * k[m][:, None]
    return P


# ------------------------------------------------------------------ the slabs
def slab_rows():
    s = [SEAM]
    while s[-1] < LONG - 0.02:
        w, h, _ = outline(np.array([s[-1]]))[0]
        s.append(s[-1] + max(0.58 * (w + h / 2) / 2, 0.034))
    s = np.array(s)
    return SEAM + (s - SEAM) * (LONG - 0.012 - SEAM) / (s[-1] - SEAM)


ROWS = slab_rows()


def warp(a, b):
    """How far the cracks wander from a true grid: (along, round in radians)."""
    r = outline(a)[..., 0]
    k = np.clip(r / 0.25, 0.1, 1)
    q = np.stack([a * 1.0 / np.maximum(k, .35), np.cos(b) * .8, np.sin(b) * .8], -1)
    in_ = sm(SEAM, SEAM + 0.12, a) * sm(LONG, LONG - .25, a)
    return 0.017 * k * S.noise(q, 0.42, 11, 2) * in_, 0.075 * S.noise(q + 5, 0.40, 12, 2) * in_


def unwarp(s, th):
    a, b = s, th
    for _ in range(4):
        u, v = warp(a, b)
        a, b = s - u, th - v
    return a, b


def slab(s, th, r):
    """Which slab a place is on and where: (inside its edge, half size, to the nearest corner, row, column)."""
    a, b = unwarp(s, th)
    k = np.clip(np.searchsorted(ROWS, a, side="right") - 1, 0, len(ROWS) - 2)
    hx = (ROWS[k + 1] - ROWS[k]) / 2
    x = np.abs(a - ROWS[k] - hx)
    st = np.radians(STEP)
    j = np.floor(b / st)
    hy = st / 2 * r
    y = np.abs((b - (j + .5) * st) * r)
    lo = np.minimum(hx, hy)
    rad = 0.34 * lo
    qx, qy = x - hx + rad, y - hy + rad
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad
    return -d, lo, np.hypot(hx - x, hy - y), k, j.astype(int) % 10


# ------------------------------------------------------------------ his stone: colour, fine shape and glow at any place on the skin
def stone(p, n):
    """The painted stone laid on him: a slow mottle and a fine grain, both about 0."""
    b = (S.swatch("boulder"), S._sw["boulder:lum"])[1]
    c = (S.swatch("scales"), S._sw["scales:lum"])[1]
    big = 0.30 * S.noise(p, .16, 61, 4)
    fine = S.tri(b, p + .3, n, 0.24) - 1
    return big, fine, S.tri(c, p, n, 0.30) - 1


def cells2(q, seed):
    """The two nearest seeds of a jittered square grid, one to a cell: distances for (n, 2) places."""
    i = np.floor(q).astype(np.int64)
    d = np.full((len(q), 2), 9.0)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            c = i + (a, b)
            h = (c[:, 0] * 73856093 ^ c[:, 1] * 19349663 ^ seed * 83492791) & 0x7FFFFFFF
            j = np.stack([(h * 48271 % 2147483647) % 1000, (h * 69621 % 2147483647) % 1000], 1) / 1000 * .62 + .19
            k = np.linalg.norm(c + j - q, axis=1)
            d = np.where((k < d[:, 0])[:, None], np.stack([k, d[:, 0]], 1), np.stack([d[:, 0], np.minimum(d[:, 1], k)], 1))
    return d[:, 0], d[:, 1]


def blocks(l, at, thick, long):
    """Lip scales: blocks in a row. l along the lip, at from the band's middle, thick its half height."""
    x = np.abs((l / long) % 1 - .5) * long
    return np.minimum(long / 2 - x, thick - np.abs(at)), np.floor(l / long)


def paint(P, N, F, ao):
    """(colour, height, glow) for points on the skin with smooth normals N; ao None when only the height is wanted."""
    ax, s, z = np.abs(P[:, 0]), P[:, 1] - Y0, P[:, 2]
    oz = axis(np.clip(s, 0, LONG))
    r = np.hypot(P[:, 0], z - oz)
    th = np.arctan2(z - oz, P[:, 0]) % (2 * np.pi)
    size = np.clip(outline(np.clip(s, 0, LONG))[:, 0] / 0.25, 0.10, 1)
    big, fine, tile = stone(P, N)
    lump = S.noise(P, 0.075, 21, 3)
    chip = S.noise(P, 0.022, 22, 2)

    # the slabs of the body
    e, lo, corner, k, j = slab(np.clip(s, SEAM, LONG - 1e-4), th, r)
    e = e - 0.0028 * np.clip(size, .45, 1) + (0.0030 * chip + 0.0016 * lump) * size
    edge = 0.030 * size
    t = np.clip(e / edge, 0, 1)
    rnd = np.random.default_rng(77)
    tone_ = rnd.normal(0, 1, (len(ROWS), 10))[k, j]
    tilt = rnd.normal(0, 1, (3, len(ROWS), 10))[:, k, j]
    deep = 0.0145 * size
    H = -deep + deep * (1 - (1 - t) ** 2.4)
    face = sm(0, 1, t)
    # flat chipped faces: each slab is a few dull facets, not a cushion
    facet = np.abs(S.noise(P + tilt.T * .15, 0.10, 23, 1)) * 0.0050 + np.abs(S.noise(P, 0.045, 24, 1)) * 0.0028
    H = H - facet * size * face + (0.0022 * fine + 0.0016 * big) * size * (0.4 + 0.6 * face)
    # a few hairline cracks across the faces
    w = P + .006 * np.stack([chip, lump, -chip], 1)
    g = .125 * np.clip(size, .35, 1)                                                               # straight breaks, only here and there, each slab its own
    round_ = ((th + np.pi / 2) % (2 * np.pi)) * r
    c1, c2 = cells2(np.stack([s, round_], 1) / g[:, None] + np.stack([chip, lump], 1) * .05 + np.stack([k * 7, j * 11], 1), 41)
    hair = sm(.045, .010, c2 - c1) * sm(.05, .35, S.noise(P, 0.19, 26, 1)) * size * (s > SEAM)
    knock, _ = S.cells(w / (.052 * np.clip(size, .5, 1))[:, None], 1.0, 28)                            # and chips knocked off the faces
    H = H - .0062 * knock * size * face
    H = H - 0.0022 * hair * face
    dark = sm(0.0016, -0.0010, e)
    shade = sm(0.016, 0.0, e / np.maximum(size, .3))

    # the head
    seam = SEAM + 0.011 * S.noise(P, .07, 34, 2) - .03 * np.maximum(.10 - z, 0)
    m = s < SEAM + 0.03
    glow_head = np.zeros(len(P))
    if m.any():
        q, a, zz = P[m], np.maximum(s[m], 0), z[m]
        zm, zb = MOUTH(np.minimum(a, .46)), BROW(np.minimum(a, .46))
        x = ax[m]
        phi = np.arctan2(x, .072 - a)
        l = np.where(a > .072, np.pi / 2 * .066 + a - .072, phi * .066)
        band = np.clip((CORNER + .02 - a) / .06, 0, 1)
        up_, lw_ = 0.021 * band, 0.020 * band
        jit = 0.0014 * chip[m]
        # crown: plates in rows that run together toward the snout, no two rows quite in line
        cth = np.degrees(np.arctan2(zz - oz[m], x))                                              # 90 on the crown, 0 at the side
        rr = np.maximum(r[m], .02)
        w1 = S.noise(q, .05, 31, 2)
        cw = cth + 2.2 * w1
        lane = np.where(cw > 68, np.where(q[:, 0] > 0, 1, 2), np.where(q[:, 0] > 0, 0, 3))
        dl = np.minimum(np.abs(cw - 68), np.abs(90 - cth)) * np.pi / 180 * rr
        d68 = np.abs(cw - 68) * np.pi / 180 * rr
        sk = np.array([.018, .062, .090, .122, .157, .197, .241, .290, .343, .400, .470])
        bow = a + 0.22 * x ** 2 / .15 - 0.009 * w1 + np.array([.012, -.004, .009, -.008])[lane] * sm(.05, .12, a)
        dc = np.min(np.abs(bow[:, None] - sk[None]), 1)
        ec = np.minimum(np.minimum(dl, dc), np.abs(zz - zb) * 1.2) - 0.0011 + jit
        ic = np.searchsorted(sk, bow) * 7 + lane
        # cheeks and under the jaw: scales, small in front and larger behind; laid along the skin, so none is drawn out
        ga, gb = .021, .043                                                                        # their size at the snout and behind
        g = ga + (gb - ga) * np.clip(a / .46, 0, 1)
        fr = l - .066 * np.pi / 2 + .072                                                           # as `a`, but it goes on round the front of the snout
        run = np.where(fr > 0, np.log(np.maximum(ga + (gb - ga) * fr / .46, 1e-3) / ga) * .46 / (gb - ga), fr / ga)      # how many scales from the snout
        arc = (cth - np.degrees(np.arctan2(zm - oz[m], np.maximum(x, .02)))) * np.pi / 180 * rr
        down = np.where(zz > zm, zz - zm, np.minimum(arc, zz - zm)) / g
        c1, c2 = cells2(np.stack([run * .92, down * 1.05], 1), 32)
        ek = np.minimum((c2 - c1) * g * .5, np.where(zz < zb, np.abs(zz - zb), 9)) - 0.0010 + jit
        ik = np.floor(c1 * 40) * 0 + np.floor(run * 1.3) * 5 + np.floor(down * 1.3)
        # the lips
        eu, iu = blocks(l, zz - zm - up_ / 2, up_ / 2, .0235)
        ew, iw = blocks(l + .011, zz - zm + lw_ / 2, lw_ / 2, .0245)
        eh, idn = ek, ik
        crown = zz > zb
        eh = np.where(crown, ec, eh)
        idn = np.where(crown, ic, idn)
        lipu, lipw = (zz >= zm) & (zz < zm + up_), (zz < zm) & (zz > zm - lw_)
        eh = np.where(lipu, eu - .0010 + jit, np.where(lipw, ew - .0010 + jit, eh))
        idn = np.where(lipu, iu + 50, np.where(lipw, iw + 90, idn))
        dm = np.where(a < CORNER, np.abs(zz - zm), np.hypot(a - CORNER, zz - zm))
        wide = np.where(crown, .010, np.where(lipu | lipw, .0065, .0085))
        d0 = np.where(crown, .0034, np.where(lipu | lipw, .0040, .0042))
        tt = np.clip(eh / wide, 0, 1)
        h = -d0 + d0 * (1 - (1 - tt) ** 2.2) - np.abs(S.noise(q, .05, 33, 1)) * .0022 * tt + 0.0009 * fine[m] + .0007 * big[m]
        h = h - 0.0050 * sm(.0050, .0, dm)
        # clear round the eye and the nostrils
        de = np.hypot((a - EYE_S) / 1.35, zz - EYE_Z)
        free = sm(.023, .034, de) * sm(.014, .023, np.linalg.norm(np.stack([x, a, zz], 1) - NOSE, axis=1))
        h = h * free
        hk = sm(0.0012, -0.0006, eh) * free
        sw = seam[m]
        back = sm(sw - .012, sw - .004, a)                                                    # the seam behind the jaw
        es = np.abs(a - sw)
        H[m] = np.where(a < sw, h * (1 - back), H[m]) - .010 * sm(.011, .0, es) * (a < sw)
        dark[m] = np.where(a < sw, np.maximum(hk * np.where(crown, .85, .75), sm(.0032, .0010, dm)), dark[m])
        dark[m] = np.maximum(dark[m], sm(.0042, .002, es))
        dark[m] = np.where((a < sw) & (a > CORNER), np.maximum(dark[m], .8 * sm(.0036, .0014, np.abs(zz - (MOUTH(np.array([CORNER]))[0] + (a - CORNER) * .22) + .004 * w1))), dark[m])
        shade[m] = np.where(a < sw, sm(.0075, 0, eh) * free * .8, shade[m])
        ids = (idn * 7919 % 97).astype(int)
        tone_[m] = np.where(a < sw, rnd.normal(0, 1, 97)[ids] * .8, tone_[m])
        face[m] = np.where(a < sw, tt, face[m])
        hair[m] = np.where(a < sw, 0, hair[m])
        # what glows on the head: the line before and behind the eye, the seam, a breath of it in the crown's long cracks
        lb = np.abs(zz - zb + 0.0) * np.where(crown, .8, 1)
        gh = 0.95 * sm(.0032, .0008, lb) * np.where(a > EYE_S, sm(.46, .30, a) * .5 + .45, sm(.05, .22, a) * .75) * sm(.021, .030, de)
        gh = np.maximum(gh, 0.62 * sm(.0026, .0006, d68) * crown * sm(.06, .30, a))
        gh = np.maximum(gh, 1.1 * np.exp(-((d68 + dc) / .0065) ** 2) * crown * sm(.20, .32, a) * sm(.0045, .0, np.minimum(d68, dc)))
        dk = np.abs(zz - (MOUTH(np.array([CORNER]))[0] + (a - CORNER) * .22) + .004 * w1)          # from the corner of the mouth back to the seam
        gh = np.maximum(gh, .8 * sm(.0034, .0008, dk) * sm(CORNER - .01, CORNER + .02, a))
        gh = np.maximum(gh, 1.0 * sm(.0046, .0012, es) * (.35 + .65 * np.exp(-((zz - .13) / .09) ** 2)))
        gh = np.maximum(gh, 0.35 * sm(.0030, .0008, dm) * sm(.24, .345, a) * sm(.40, .35, a))
        glow_head[m] = gh * (a < sw + .006)
    if ao is None:
        return None, H, None

    # ---- colour
    lit = np.clip(0.40 + 0.36 * N[:, 2] + 0.07 * tone_ + 0.55 * big + 0.22 * fine + 0.20 * lump + .12 * tile + .10 * chip - .20 * (knock - .5), 0, 1)
    col = S.tone(lit, DEEP, SLATE, LIT)
    col = col * (1 + 0.018 * tone_[:, None] * np.array((0.45, 0.1, -0.45)))                             # some slabs warmer, some colder
    col = lay(col, LIT[None] * 1.10, 0.24 * sm(.10, .45, t) * sm(.95, .55, t) * sm(-.1, .5, chip) * (s > seam))     # the worn arris of each slab
    col = lay(col, col * 0.55, 0.75 * shade)
    col = lay(col, col * 0.50, 0.7 * hair)
    col = col * (0.62 + 0.38 * ao)[:, None] * (0.86 + 0.14 * sm(0.0, 0.09, z))[:, None]
    col = lay(col, CRACK[None], dark * .92)
    # ---- glow: fine lines, and a four-pointed spark wherever four slabs meet
    up = np.degrees(np.arcsin(np.clip((z - oz) / np.maximum(r, 1e-4), -1, 1)))
    flank = 0.10 + 0.90 * np.exp(-((up - 14) / 40) ** 2)
    far = 1.0 - 0.80 * sm(1.45, 2.35, s)
    near_c = np.exp(-(corner / np.maximum(0.42 * lo, .004)) ** 2)
    along = 0.62 + 0.5 * S.noise(P, 0.11, 41, 2)
    ember = (S.swatch("embers"), S._sw["embers:lum"])[1]
    flick = np.clip(0.80 + 0.25 * (S.tri(ember, P, N, 0.55) - 1), .5, 1.3)
    inn = sm(0.0010, -0.0016, e) * (s >= seam)
    g = inn * flank * far * np.clip(0.42 * np.clip(along, .15, 1) + 1.05 * near_c, 0, 1.25)
    g = np.maximum(g, glow_head) * flick
    heat = np.clip(np.where(s >= seam, near_c * sm(.000, -.007 * np.clip(size, .4, 1), e), .35) * flank * far + .10, 0, 1)
    fire = EMBER[None] * (1 - heat[:, None]) + HOT[None] * heat[:, None]
    glow = fire ** 1.15 * np.clip(g * 1.15, 0, 1)[:, None]
    halo = np.exp(-(corner / np.maximum(.55 * lo, .004)) ** 2) * sm(.012, 0, e) * flank * far * (s >= seam)
    col = lay(col, EMBER[None] * .55, .24 * halo)
    col = lay(col, fire * .75, np.clip(g, 0, 1) * .85)
    # ---- the eye and the nostrils
    if m.any():
        at = EYE_AT
        nose = np.array((-.35, -1, -.30))
        q = P[m]
        c, _ = S.eye(col[m], q, at, (1, -.10, .10), nose, (.0240, .0138, .0098), AMBER * .80, EMBER * .70, (.0030, .0112), CRACK, 0.6, duct=.35)
        nn = np.linalg.norm((np.stack([np.abs(q[:, 0]), q[:, 1] - Y0, q[:, 2]], 1) - (.036, .032, .110)) / (1, 1.35, 1.1), axis=1)
        c = lay(c, np.array((.05, .035, .03))[None], sm(.0145, .0110, nn))
        col[m] = c
        d = np.hypot(((q[:, 1] - at[1])) / .0140, (q[:, 2] - at[2]) / .0112)
        slit = np.hypot((q[:, 1] - at[1]) / .0030, (q[:, 2] - at[2]) / .0105)
        w = sm(1.1, .7, d) * sm(.9, 1.3, slit) * (np.abs(q[:, 0]) > .06)
        glow[m] = lay(glow[m], (AMBER * .45 + EMBER * .55)[None] * .42, w)
    return col, H, glow


EYE_AT = None


# ------------------------------------------------------------------ the mesh, laid out by hand
UP = [27, 28, 29] + list(range(0, 19))                       # the columns over the top, from the left lip to the right
LOW = list(range(18, 28))                                    # and under the jaw, right to left


def columns():
    c = np.array([STEP * k + d for k in range(10) for d in (0, 8.0, 28.0)])
    return np.radians(c)


def lay_out(F):
    """The whole skin: points, triangles, and for each corner a place on the flat; which island, how far along and round."""
    B0 = columns()
    P, info = [], []                                         # points; (s for the weights, column or -1, kind) kind 0 skin, 1 lower side ahead of the corner, 2 palate, 3 floor
    tris, flat, isl = [], [], []

    def add(p, s, j, kind):
        P.append(p)
        info.append((s, j, kind))
        return len(P) - 1

    # the head's rings: a fan round the end of the snout, then straight across
    hs = [(a, .082) for a in (72, 50, 30, 13)] + [(0, s) for s in (.082, .108, .134, .160, .184, .206, .224, .240, .254, .268, .284, .304, .325, CORNER, .366, .390, .416, .440)]
    rings = []
    for tilt, s in hs:
        k = sm(CORNER, SEAM, s)
        o = np.array((0, Y0 + s, float(axis(np.array([s]))[0]) if tilt == 0 else .050))
        # where the lips are, seen from the axis
        x = np.linspace(.02, .2, 60)
        zl = float(MOUTH(np.array([s]))[0]) if tilt == 0 else .042
        q = np.stack([x, 0 * x + Y0 + s, 0 * x + zl], 1)
        xl = x[np.argmin(np.abs(F.sample(q)))]
        ml = np.arctan2(zl - o[2], xl)                        # the left lip
        want = -np.radians(36) * k + ml * (1 - k)
        up = np.linspace(want, np.pi - want, 22)
        # a few more columns by the eye and the brow
        u = np.linspace(0, 1, 22)
        up = want + (np.pi - 2 * want) * (u + 0.018 * np.sin(4 * np.pi * u))
        bu = np.radians(np.array([-36, -28, -8] + [36 * a + b for a in range(6) for b in (0, 8, 28)] + [216]))
        up = up * (1 - k) + bu * k
        lo = np.linspace(np.pi - want, 2 * np.pi + want, 10)
        bl = np.radians(np.array([36 * a + b for a in (6, 7, 8) for b in (0, 8, 28)] + [324]))
        lo = lo * (1 - k) + bl * k
        th = np.zeros(30)
        th[UP], th[LOW] = up, lo
        c, n = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
        d = np.stack([np.cos(th) * c, 0 * th - n, np.sin(th) * c], 1)
        p = cast(F, np.repeat(o[None], 30, 0), d)
        p[:, 2] = np.maximum(p[:, 2], 0)
        rings.append((s if tilt == 0 else None, p))
    tip = cast(F, np.array([[0, Y0 + .082, .042]]), np.array([[0, -1.0, 0]]))[0]

    idx, low = [], []
    for s, p in rings:
        sv = p[:, 1] - Y0
        open_ = s is None or s <= CORNER + 1e-6
        last = s is not None and abs(s - CORNER) < 1e-6
        row = [add(p[j], sv[j], j, 1 if (j in LOW[1:-1] and open_) else 0) for j in range(30)]
        lw = list(row)
        if open_ and not last:
            for j in (18, 27):
                lw[j] = add(p[j], sv[j], j, 1)
        idx.append(row)
        low.append(lw)
    nose_u, nose_l = add(tip, 0.0, 27, 0), add(tip, 0.0, 27, 1)
    ncorner = next(i for i, (s, _) in enumerate(rings) if s is not None and abs(s - CORNER) < 1e-6)

    # the body's rings follow the cracks: a crack, the slab's two shoulders, the next crack
    brings = []
    for k in range(len(ROWS) - 1):
        a, b = ROWS[k], ROWS[k + 1]
        n = 3 if a < 1.95 else 2 if a < 2.55 else 1
        brings += [(a + (b - a) * u, 30 if a < 1.80 else 20 if a < 2.45 else 10) for u in {3: (0, .20, .80), 2: (0, .5), 1: (0,)}[n]]
    brings.append((ROWS[-1], 10))
    bidx = []
    for a, n in brings:
        b = B0 if n == 30 else np.radians(np.arange(20) * 18.0) if n == 20 else np.radians(np.arange(10) * 36.0)
        aa = np.full(len(b), a)
        ds, dt = warp(aa, b)
        p = surface(F, aa + ds, b + dt)
        bidx.append([add(q, a + d, j, 0) for j, (q, d) in enumerate(zip(p, ds))])
    end = add(np.array((0, Y0 + LONG, outline(np.array([LONG]))[0, 2])), LONG, 0, 0)

    def island(name, rows, spots):
        """Lay rows of points flat: each row centred, as long as it is on him; rows as far apart as they are."""
        out, y, prev = {}, 0.0, None
        for r in rows:
            q = np.array([P[i] for i in r])
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
            mid = q[len(q) // 2]
            if prev is not None:
                y += np.linalg.norm(mid - prev)
            prev = mid
            spots.append([(name, x - d[-1] / 2, y) for x in d])
        return spots

    def quad(a, b, c, d, ta, tb, tc, td, name):
        """a b on one ring, d c on the next."""
        for t, u in (((a, b, c), (ta, tb, tc)), ((a, c, d), (ta, tc, td))) if np.linalg.norm(P[a] - P[c]) <= np.linalg.norm(P[b] - P[d]) else (((a, b, d), (ta, tb, td)), ((b, c, d), (tb, tc, td))):
            if len(set(t)) == 3:
                tris.append(t)
                flat.append([(x[1], x[2]) for x in u])
                isl.append(name)

    # ---- islands 0 the top of the head, 1 the lower jaw
    for name, cols, rows_, nose in ((0, UP, idx, nose_u), (1, LOW, low, nose_l)):
        rows = [[nose] * len(cols)] + [[r[j] for j in cols] for r in rows_] + [[bidx[0][j] for j in cols]]
        f = island(name, rows, [])
        for i in range(len(rows) - 1):
            for j in range(len(cols) - 1):
                quad(rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j], f[i][j], f[i][j + 1], f[i + 1][j + 1], f[i + 1][j], name)
    # ---- island 2 the inside of the mouth: a palate and a floor that meet at the back
    M = 5
    inside = []
    for name, rows_, nose, arch in ((2, idx, nose_u, 1), (3, low, nose_l, -1)):
        rows = [[nose] * (M + 2)]
        for i in range(ncorner + 1):
            L, R = rows_[i][27], rows_[i][18]
            a, b = np.array(P[L]), np.array(P[R])
            w = np.linalg.norm(a - b)
            row = [L]
            for m in range(1, M + 1):
                u = m / (M + 1)
                q = a * (1 - u) + b * u
                deep = (4 * u * (1 - u)) ** .5 * min(1, i / 5)
                q = q + np.array((0, 0, arch * (min(.24 * w, .026) if arch > 0 else min(.16 * w, .013)) * deep))
                q[1] += .016 * max(0, 1 - i / 5) * (4 * u * (1 - u)) ** .5
                q[2] = max(q[2], .012)
                row.append(add(q, q[1] - Y0, -1, 2 if arch > 0 else 3))
            rows.append(row + [R])
        inside.append(rows)
        f = island(name, rows, [])
        for i in range(len(rows) - 1):
            for j in range(M + 1):
                quad(rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j], f[i][j], f[i][j + 1], f[i + 1][j + 1], f[i + 1][j], name)
    u, l = inside[0][-1], inside[1][-1]
    for j in range(M + 1):
        quad(u[j], u[j + 1], l[j + 1], l[j], *[(2, .03 * k, -.05 - .02 * v) for k, v in ((j, 0), (j + 1, 0), (j + 1, 1), (j, 1))], 2)
    # ---- islands 4 the body and 5 the tail, cut along a crack under the belly
    cut = {30: 24, 20: 16, 10: 8}
    rows = [[r[(cut[len(r)] + j) % len(r)] for j in range(len(r) + 1)] for r in bidx]
    part = next(i for i, (a, n) in enumerate(brings) if n == 20)
    half = min(range(part), key=lambda i: abs(brings[i][0] - 1.10) + (0 if any(abs(brings[i][0] - x) < 1e-6 for x in ROWS) else 9))
    thin = next(i for i, (a, n) in enumerate(brings) if n == 10)
    for name, rr in ((4, rows[:half + 1]), (5, rows[half:part + 1]), (6, rows[part:thin + 1]), (7, rows[thin:] + [[end] * 11])):
        f = island(name, rr, [])
        for i in range(len(rr) - 1):
            A, C, fa, fc = rr[i], rr[i + 1], f[i], f[i + 1]
            na, nc = len(A) - 1, len(C) - 1
            if na == nc:
                for j in range(na):
                    quad(A[j], A[j + 1], C[j + 1], C[j], fa[j], fa[j + 1], fc[j + 1], fc[j], name)
            else:                                            # fewer columns from here on: slab by slab
                ka, kc = na // 10, nc // 10
                for g in range(10):
                    i0, i1, ia, ic = g * ka, g * kc, 0, 0
                    while ia < ka or ic < kc:
                        if ic == kc or (ia < ka and (ia + .5) / ka <= (ic + .5) / kc):
                            t = [(A, fa, i0 + ia), (A, fa, i0 + ia + 1), (C, fc, i1 + ic)]
                            ia += 1
                        else:
                            t = [(A, fa, i0 + ia), (C, fc, i1 + ic + 1), (C, fc, i1 + ic)]
                            ic += 1
                        tris.append(tuple(a[k] for a, _, k in t))
                        flat.append([(b[k][1], b[k][2]) for _, b, k in t])
                        isl.append(name)
    P = np.array(P)
    T = np.array(tris)
    isl = np.array(isl)
    flat = np.array(flat, float)
    # every triangle facing out (the mouth's inside faces into the mouth)
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    mid = P[T].mean(1)
    out = mid - np.stack([0 * mid[:, 0], np.maximum(mid[:, 1], Y0 + .07), axis(np.clip(mid[:, 1] - Y0, 0, LONG))], 1)
    want = (n * out).sum(1)
    for k, sgn in ((2, -1), (3, 1)):
        want[isl == k] = n[isl == k][:, 2] * sgn
    back = (isl == 2) & (np.abs(n[:, 2]) < 0.6 * np.linalg.norm(n, axis=1))
    want[back] = -n[back][:, 1]
    # judge a whole island at once, so that no single thin triangle is turned the wrong way
    for k in range(8):
        i = (isl == k) & ~back
        if want[i].sum() < 0:
            T[i] = T[i][:, ::-1]
            flat[i] = flat[i][:, ::-1]
    if want[back].sum() < 0:
        T[back] = T[back][:, ::-1]
        flat[back] = flat[back][:, ::-1]
    return P, T, flat, isl, info


ROOM = {0: 1.95, 1: 1.25, 2: .45, 3: .45, 4: 1.0, 5: 1.0, 6: 1.15, 7: 1.3}


def pack(flat, isl, n=256, gap=2):
    """The islands' places on the picture, each at its own scale and turned by quarters: the largest that will go in, tried on a coarse grid."""
    parts = sorted(set(isl), key=lambda k: -np.ptp(flat[isl == k].reshape(-1, 2) * ROOM[k], 0).prod())
    raw = {k: flat[isl == k] * ROOM[k] for k in parts}
    rng = np.random.default_rng(5)
    best = (0, None)

    def stamp(uv):
        """The cells an island covers, with a rim of `gap`."""
        g = np.zeros(np.ceil(uv.reshape(-1, 2).max(0)).astype(int)[::-1] + 1 + 2 * gap, bool)
        k = np.linspace(0, 1, 24)
        a, b = [x.ravel() for x in np.meshgrid(k, k)]
        a, b = a[a + b <= 1.001], b[a + b <= 1.001]
        p = uv[:, :1] + (uv[:, 1:2] - uv[:, :1]) * a[None, :, None] + (uv[:, 2:] - uv[:, :1]) * b[None, :, None]
        p = p.reshape(-1, 2).astype(int) + gap
        g[p[:, 1], p[:, 0]] = True
        for _ in range(gap):
            h = g.copy()
            h[1:] |= g[:-1]
            h[:-1] |= g[1:]
            h[:, 1:] |= g[:, :-1]
            h[:, :-1] |= g[:, 1:]
            g = h
        return g

    def turned(uv, q):
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[q]
        uv = uv @ np.array(((c, s), (-s, c)), float)
        return uv - uv.reshape(-1, 2).min(0)

    def fit(scale, order, turns):
        used = np.zeros((n, n), bool)
        FU = np.fft.rfft2(used, (2 * n, 2 * n))
        out = {}
        for k in order:
            uv = turned(raw[k] * scale, turns[k])
            g = stamp(uv)
            if max(g.shape) > n:
                return None
            hit = np.fft.irfft2(FU * np.conj(np.fft.rfft2(g, (2 * n, 2 * n))), (2 * n, 2 * n))[:n - g.shape[0] + 1, :n - g.shape[1] + 1]
            free = np.argwhere(hit < .5)
            if not len(free):
                return None
            y, x = free[np.argmin(free.max(1) * 1000 + free.sum(1))]
            used[y:y + g.shape[0], x:x + g.shape[1]] |= g
            FU = np.fft.rfft2(used, (2 * n, 2 * n))
            out[k] = uv + gap + (x, y)
        return out
    top = np.sqrt(n * n / sum(np.abs(np.cross(np.append(r[:, 1] - r[:, 0], 0 * r[:, 0, :1], 1), np.append(r[:, 2] - r[:, 0], 0 * r[:, 0, :1], 1))[:, 2]).sum() / 2 for r in raw.values()))
    scale = .60 * top
    for t in range(260):
        order = list(parts) if t < 60 else [parts[i] for i in np.argsort(np.arange(len(parts)) + rng.normal(0, 1.6, len(parts)))]
        turns = {k: int(rng.integers(4)) for k in parts}
        while (got := fit(scale, order, turns)) is not None:
            best = (scale, got)
            scale *= 1.02
    out = np.zeros_like(flat)
    for k, uv in best[1].items():
        out[isl == k] = uv / n
    return out


# ------------------------------------------------------------------ the bones' hold on the skin
def weigh(P, info):
    s = np.array([i[0] for i in info])
    col = np.array([i[1] for i in info])
    kind = np.array([i[2] for i in info])
    W = np.zeros((len(P), len(V.NAMES)))
    # stone gives less than the cracks: a slab's own points are held a little nearer to its middle
    k = np.clip(np.searchsorted(ROWS, s, side="right") - 1, 0, len(ROWS) - 2)
    mid = (ROWS[k] + ROWS[k + 1]) / 2
    inside = np.clip(np.minimum(s - ROWS[k], ROWS[k + 1] - s) / (0.10 * (ROWS[k + 1] - ROWS[k])), 0, 1) * (s > SEAM)
    a = s + (mid - s) * 0.22 * inside
    n = [b for b, _, _ in V.SPANS]
    c = np.array([(x + y) / 2 for _, x, y in V.SPANS])
    c[0] = 0.40                                              # the skull is all one piece
    a = np.clip(a, c[0], c[-1])
    i = np.clip(np.searchsorted(c, a, side="right") - 1, 0, len(c) - 2)
    u = (a - c[i]) / (c[i + 1] - c[i])
    r = np.arange(len(P))
    ix = np.array([V.IX[b] for b in n])
    W[r, ix[i]] += 1 - u
    W[r, ix[i + 1]] += u
    # the lower jaw
    j = np.zeros(len(P))
    under = np.isin(col, LOW[1:-1])
    lip = np.isin(col, (18, 27))
    f = sm(.445, .33, s)
    j[under] = f[under]
    j[lip & (s >= CORNER - 1e-6)] = .5 * f[lip & (s >= CORNER - 1e-6)]
    near = np.isin(col, (28, 17)) & (s > CORNER - .03)
    j[near] = .18 * f[near]
    j[(kind == 1) | (kind == 3)] = np.where(s < CORNER - .001, 1, f)[(kind == 1) | (kind == 3)]
    j[kind == 2] = 0
    j[(s > SEAM - .001) & (kind == 0)] = 0
    W *= (1 - j)[:, None]
    W[:, V.IX["jaw"]] += j
    # his ribs swell with his breath
    z = P[:, 2]
    b = .85 * np.exp(-((s - V.BREATH) / .30) ** 4) * sm(.02, .16, z) * (s > .6)
    W *= (1 - b)[:, None]
    W[:, V.IX["ribs"]] += b
    return W


# ------------------------------------------------------------------ the pictures
def smooth_normals(F, P):
    """The bare skin's own direction at points of it."""
    s = np.clip(P[:, 1] - Y0, 0, LONG)
    out = np.zeros_like(P)
    m = s < .60
    if m.any():
        out[m] = F.grad(P[m], 0.004)
    b = s > .44
    if b.any():
        z0 = outline(s[b])[:, 2]
        th = np.arctan2(P[b][:, 2] - z0, P[b][:, 0])
        e, g = .01, .02
        a = body(np.minimum(s[b] + e, LONG), th) - body(np.maximum(s[b] - e, 0), th)
        c = body(s[b], th + g) - body(s[b], th - g)
        n = np.cross(c, a)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        o = np.stack([np.cos(th), 0 * th, np.sin(th)], 1)
        n *= np.sign((n * o).sum(1, keepdims=True) + 1e-9)
        k = sm(.44, .60, s[b])[:, None]
        out[b] = out[b] * (1 - k) + n * k
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


def _quarter(rows):
    return shared.work(rows)


def shared(work, n, parts=16):
    """work(rows) for n rows, four at once."""
    import multiprocessing
    shared.work = work
    with multiprocessing.get_context("fork").Pool(4) as pool:
        got = pool.map(_quarter, np.array_split(np.arange(n), parts), chunksize=1)
    return tuple(np.concatenate(x) for x in zip(*got)) if isinstance(got[0], tuple) else np.concatenate(got)


def mouth_paint(P, s, px):
    """The inside of the mouth: dark, and hotter toward the throat."""
    k = sm(.16, .345, s) * sm(.11, .03, np.abs(P[:, 0]))
    n = S.noise(P, .03, 51, 3)
    col = lay(np.repeat(rgb("#33211B")[None], len(P), 0) * (1 + .25 * n)[:, None], (EMBER * .55)[None], .75 * k)
    ridge = np.sin(s / .020 * 2 * np.pi + 6 * np.abs(P[:, 0]) / .1 + n) 
    col = col * (1 + .28 * ridge * (1 - .6 * k))[:, None]
    return col, EMBER[None] ** 1.1 * np.clip(.75 * k ** 1.5 * (1 + .5 * n), 0, 1)[:, None]


def pictures(F, P, T, uv, isl, vn, bare, px):
    """Colour, fine shape and glow, painted from the full shape on to the skin laid flat. `bare` is the skin before the slabs were pressed in."""
    C3, N3, G3 = (np.zeros((px, px, 3), np.float32) for _ in range(3))
    N3[...] = (.5, .5, 1)
    mask = np.zeros((px, px), bool)
    inner = np.isin(isl, (2, 3))
    R, C, p, N, U, W_ = S.texels(uv[inner], T[inner], P, vn, px)
    c, g = mouth_paint(p, p[:, 1] - Y0, px)
    C3[R, C], G3[R, C] = c, g
    mask[R, C] = True
    R, C, p, N, U, W_ = S.texels(uv[~inner], T[~inner], bare, smooth_normals(F, bare), px)     # where on the bare skin
    _, _, _, Nl, _, _ = S.texels(uv[~inner], T[~inner], P, vn, px)                              # and how the finished mesh faces there
    mask[R, C] = True

    def one(i):
        q = p[i]
        n = smooth_normals(F, q)
        n = np.where(((n * N[i]).sum(1) < .1)[:, None], N[i], n)
        s = q[:, 1] - Y0
        hd = s < .60
        q = q.copy()
        q[hd] -= (n[hd] * np.clip(F.sample(q[hd]), -.012, .012)[:, None]) * sm(.60, .50, s[hd])[:, None]
        ao = np.ones(len(q))
        ao[hd] = F.ao(q[hd], n[hd], .05)
        ao = 1 + (ao - 1) * sm(.58, .47, s)
        ao = ao * (0.72 + 0.28 * sm(-.75, .1, n[:, 2]))
        col, _, glow = paint(q, n, F, ao)
        t = U[i] - n * (U[i] * n).sum(1, keepdims=True)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        b = np.cross(n, t)
        e = 0.0011
        h = [paint(q + d * e, n, F, None)[1] for d in (t, -t, b, -b)]
        nn = n - t * ((h[0] - h[1]) / (2 * e))[:, None] - b * ((h[2] - h[3]) / (2 * e))[:, None]
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        return col, S.tangent_map(nn, Nl[i], U[i], W_[i]) * .5 + .5, glow
    c, n, g = shared(one, len(p))
    C3[R, C], N3[R, C], G3[R, C] = c, n, g
    return S.dilate(C3, mask, 10), S.dilate(N3, mask, 10), S.dilate(G3, mask, 10)


# ------------------------------------------------------------------ the finished file
def write_glb(path, co, nn, uv, f, W, pics, moves, smoke):
    """pics: {colour, normal, glow} as (bytes, mime). smoke: where the smoke leaves each nostril, by side."""
    G = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0.0)))                          # Blender's axes to glTF's
    buf, views, acc = bytearray(), [], []

    def put(a, target=None):
        while len(buf) % 4:
            buf.append(0)
        views.append({"buffer": 0, "byteOffset": len(buf), "byteLength": len(a)} | ({"target": target} if target else {}))
        buf.extend(a)
        return len(views) - 1

    def add(a, kind, target=None, norm=False, box=False):
        a = np.ascontiguousarray(a)
        t = {"float32": 5126, "uint16": 5123, "uint8": 5121, "int16": 5122}[a.dtype.name]
        d = {"bufferView": put(a.tobytes(), target), "componentType": t, "count": len(a), "type": kind}
        if norm:
            d["normalized"] = True
        if box:
            d["min"], d["max"] = np.atleast_1d(a.min(0)).tolist(), np.atleast_1d(a.max(0)).tolist()
        acc.append(d)
        return len(acc) - 1
    J = V.J0 @ G.T
    nodes = []
    for i, n in enumerate(V.NAMES):
        p = V.PAR[i]
        d = {"name": n, "translation": np.round(J[i] - (J[p] if p >= 0 else 0), 6).tolist()}
        kids = [k for k, q in enumerate(V.PAR) if q == i] + ([len(V.NAMES) + k for k in range(len(smoke))] if n == "Head" else [])
        nodes.append(d | ({"children": kids} if kids else {}))
    for side, at in smoke.items():
        nodes.append({"name": "smoke_point_" + side, "translation": np.round(np.array(at) @ G.T - J[V.IX["Head"]], 6).tolist()})
    ib = np.tile(np.eye(4, dtype=np.float32), (len(J), 1, 1))
    ib[:, 3, :3] = -J                                                           # columns first
    skin = {"name": "ash_drake", "joints": list(range(len(J))), "skeleton": 0, "inverseBindMatrices": add(ib.reshape(-1, 16), "MAT4")}
    images, textures = [], []

    def tex(img):
        images.append({"bufferView": put(img[0]), "mimeType": img[1]})
        textures.append({"source": len(images) - 1, "sampler": 0})
        return {"index": len(textures) - 1}
    top = np.argsort(-W, 1, kind="stable")[:, :4]
    w = np.take_along_axis(W, top, 1)
    w = w / w.sum(1, keepdims=True)
    b = np.round(w * 255).astype(int)
    b[:, 0] += 255 - b.sum(1)
    top = np.where(b > 0, top, 0)
    at = {"POSITION": add((co @ G.T).astype(np.float32), "VEC3", 34962, box=True), "NORMAL": add((nn @ G.T).astype(np.float32), "VEC3", 34962),
          "TEXCOORD_0": add(uv.astype(np.float32), "VEC2", 34962), "JOINTS_0": add(top.astype(np.uint8), "VEC4", 34962), "WEIGHTS_0": add(b.astype(np.uint8), "VEC4", 34962, norm=True)}
    mat = {"name": "slate", "pbrMetallicRoughness": {"baseColorTexture": tex(pics["colour"]), "metallicFactor": 0, "roughnessFactor": 0.92},
           "normalTexture": tex(pics["normal"]), "emissiveTexture": tex(pics["glow"]), "emissiveFactor": [1, 1, 1]}
    prims = [{"attributes": at, "indices": add(f.reshape(-1).astype(np.uint16), "SCALAR", 34963), "material": 0}]
    nodes.append({"name": "ash_drake", "mesh": 0, "skin": 0})
    anims = []
    for name, mv in moves.items():
        S_, C_ = [], []
        times = add(mv.t.astype(np.float32), "SCALAR", box=True)
        once = add(np.zeros(1, np.float32), "SCALAR", box=True)

        def channel(i, path, v, kind, norm=False):
            still = np.abs(v.astype(float) - v[:1]).max() <= (3 if norm else 1e-5)
            S_.append({"input": once if still else times, "interpolation": "LINEAR", "output": add(v[:1] if still else v, kind, norm=norm)})
            C_.append({"sampler": len(S_) - 1, "target": {"node": i, "path": path}})
        for i, p in enumerate(V.PAR):
            R = mv.G[:, i] if p < 0 else np.swapaxes(mv.G[:, p], -1, -2) @ mv.G[:, i]
            q = V.quat(G @ R @ G.T)
            for k in range(1, len(q)):
                if q[k] @ q[k - 1] < 0:
                    q[k] = -q[k]
            channel(i, "rotation", np.round(q * 32767).astype(np.int16), "VEC4", True)
        channel(V.IX[V.MOVES], "translation", (mv.at @ G.T).astype(np.float32), "VEC3")
        k = mv.swell
        channel(V.IX["ribs"], "scale", np.stack([k, k, 1 + 0 * k], 1).astype(np.float32), "VEC3")
        anims.append({"name": name, "samplers": S_, "channels": C_})
    while len(buf) % 4:
        buf.append(0)
    j = {"asset": {"version": "2.0", "generator": "build_ash_drake.py"}, "scene": 0, "scenes": [{"nodes": [0, len(nodes) - 1]}], "nodes": nodes, "skins": [skin],
         "meshes": [{"name": "ash_drake", "primitives": prims}], "materials": [mat], "textures": textures, "images": images, "samplers": [{"magFilter": 9729, "minFilter": 9987}],
         "animations": anims, "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(buf)}]}
    s = json.dumps(j, separators=(",", ":")).encode()
    s += b" " * (-len(s) % 4)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as o:
        o.write(struct.pack("<4sII", b"glTF", 2, 28 + len(s) + len(buf)) + struct.pack("<I4s", len(s), b"JSON") + s + struct.pack("<I4s", len(buf), b"BIN\0") + bytes(buf))


def shape(h=0.005):
    """The whole skin, slabs pressed in: (sculpt, points, triangles, flat, islands, info, bare points)."""
    global EYE_AT
    F = head(h)
    EYE_AT = on(F, EYE_S, EYE_Z)
    P, T, flat, isl, info = lay_out(F)
    kind = np.array([i[2] for i in info])
    bare = P.copy()
    n = smooth_normals(F, P)
    out = kind < 2
    H = paint(P[out], n[out], F, None)[1]
    P[out] += n[out] * np.clip(H, -.014, .004)[:, None]
    P[:, 2] = np.maximum(P[:, 2], 0)
    # the lips meet: both edges take the same place
    return F, P, T, flat, isl, info, bare


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "staged", "ash-drake.glb"))
    ap.add_argument("--work", help="also keep the pictures here")
    ap.add_argument("--px", type=int, default=1024)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    import bpy
    from build_minotaur import corners, encode
    t0 = time.time()
    say = lambda *x: print("[%5.1fs]" % (time.time() - t0), *x, flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    F, P, T, flat, isl, info, bare = shape()
    say(len(P), "points", len(T), "triangles; by part", np.bincount(isl).tolist())
    uv = pack(flat, isl)
    A, B = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    say("flattened, atlas use %.0f%%" % (50 * np.abs(A[:, 0] * B[:, 1] - A[:, 1] * B[:, 0]).sum()))
    vn = S.vnormals(P, T)
    colour, normal, glow = pictures(F, P, T, uv, isl, vn, bare, a.px)
    say("painted")
    W = weigh(bare, info)
    c, n, u, ff, w = corners(P, vn, W, T, uv)
    small = S.shrink(glow, 2)
    if a.work:
        from PIL import Image
        os.makedirs(a.work, exist_ok=True)
        for name, x in (("colour", colour), ("normal", normal), ("glow", glow)):
            Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)).save(os.path.join(a.work, "ash-drake-%s.png" % name))
        np.savez(os.path.join(a.work, "ash-drake.npz"), co=P, f=T, W=W, isl=isl, s=bare[:, 1] - Y0, kind=[i[2] for i in info])
    write_glb(a.out, c, n, u, ff, w, {"colour": encode(colour, quality=80), "normal": encode(normal, quality=82), "glow": encode(small, quality=86)}, V.clips(),
              {"L": (.033, Y0 + .030, .116), "R": (-.033, Y0 + .030, .116)})
    say("wrote", os.path.basename(a.out), os.path.getsize(a.out) // 1024, "KB;", len(c), "points in the file")


if __name__ == "__main__":
    main()
