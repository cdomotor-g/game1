"""Faces for the extras. One frame for everybody: the men's head as the pack made it. The women's head is lifted into it (LIFT), where its eyes, nose and mouth lie within a millimetre or two
of the men's, so one set of shapes and one paintbox serve both. `shape` moves the points, `paint` paints the skin, `brows` lays the eyebrows, `beard` grows one.

The five finished men's own face shapes (../characters/*_head.py `warp`) are used as ingredients, a little of each and less than the whole of any, so nobody is a copy of a hero.
"""
import math
import os
import sys

import numpy as np

import kit as K
from kit import G, S, noise

sys.path.insert(0, os.path.join(K.HERE, "..", "characters"))
import athena_mentor_head as MH  # noqa: E402
import odysseus_head as OH  # noqa: E402
import telemachus_head as TH  # noqa: E402
import theseus_head as SH  # noqa: E402
import villager_face as VF  # noqa: E402

LIFT = {"m": np.array([0, 0, 0.0]), "w": np.array([0, -0.007, 0.0425])}
ZE, EX, ZM, ZN, ZB, YF = 1.6985, 0.034, 1.6235, 1.657, 1.717, -0.02
VILLAGER = VF.warp
FACES = {"corin": VILLAGER, "mentor": MH.warp, "odysseus": OH.warp, "telemachus": TH.warp, "theseus": SH.warp}


def shape(P, q):
    """P: the resting head in the men's frame -> this person's. q: how much of each (about -1 to 1; 0 is the pack's own face)"""
    out = P.copy()
    for k, a in q.get("mix", {}).items():
        out += a * (FACES[k](P) - P)
    P = out.copy()
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ax, sg = np.abs(x), np.sign(x)
    f = S((YF - y) / 0.04 + 0.2)
    g = lambda k: float(q.get(k, 0.0))
    skull = S((z - 1.585) / 0.03)
    # the nose: long, broad, hooked (+) or turned up (-), standing out
    nose = S((0.026 - ax) / 0.014) * f
    along = S((1.712 - z) / 0.020) * S((z - 1.640) / 0.010)
    out[:, 1] -= 0.0060 * g("noseOut") * nose * along * S((z - 1.645) / 0.01) * G(ax / 0.016)
    tip = G((z - 1.655) / 0.013) * nose
    out[:, 2] -= 0.0055 * g("noseLong") * tip
    out[:, 0] += x * 0.26 * g("noseWide") * G((z - 1.654) / 0.014) * nose
    out[:, 1] -= 0.0042 * g("noseHook") * G((z - 1.684) / 0.010) * G(ax / 0.009) * f
    out[:, 2] -= 0.0030 * g("noseHook") * tip
    # the jaw and chin
    jaw = G((z - 1.608) / 0.024) * S((ax - 0.018) / 0.03) * S((0.05 - y) / 0.06)
    out[:, 0] += sg * 0.0075 * g("jaw") * jaw
    chin = G((z - 1.594) / 0.014) * G(ax / 0.028) * f
    out[:, 1] -= 0.0060 * g("chin") * chin
    out[:, 2] -= 0.0065 * g("chinLong") * S((1.622 - z) / 0.024) * S((0.045 - y) / 0.05) * S((z - 1.560) / 0.02)
    # cheeks full (+) or hollow (-), cheekbones
    ck = G((ax - 0.050) / 0.018) * G((z - 1.634) / 0.018) * S((0.02 - y) / 0.04)
    out[:, 0] += sg * 0.0068 * g("cheek") * ck
    out[:, 1] -= 0.0052 * g("cheek") * ck
    bone = G((ax - 0.050) / 0.016) * G((z - 1.668) / 0.012) * S((0.02 - y) / 0.04)
    out[:, 0] += sg * 0.0040 * g("bones") * bone
    out[:, 1] -= 0.0034 * g("bones") * bone
    # under the chin: a soft throat
    dbl = G((z - 1.580) / 0.016) * G(ax / 0.034) * S((-0.005 - y) / 0.03)
    out[:, 1] -= 0.0085 * g("throat") * dbl
    out[:, 2] -= 0.0050 * g("throat") * dbl
    # the brow, the eyes, the mouth
    out[:, 1] -= 0.0055 * g("brow") * G((z - 1.716) / 0.010) * S((0.056 - ax) / 0.02) * f
    out[:, 2] += 0.0030 * g("browUp") * G((ax - 0.018) / 0.014) * G((z - 1.712) / 0.012) * f                    # the inner end raised: the pack's face frowns
    e = G((ax - EX) / 0.018) * f
    out[:, 2] += 0.0026 * g("eyes") * e * (G((z - (ZE + 0.0080)) / 0.0046) - G((z - (ZE - 0.0085)) / 0.0046))
    out[:, 2] += 0.0030 * g("eyeTilt") * np.clip((ax - EX) / 0.018, -1, 1) * e * G((z - ZE) / 0.016)
    m = G((z - ZM) / 0.014) * f
    out[:, 0] += sg * 0.0060 * g("mouthWide") * S(ax / 0.024) * (1 - S((ax - 0.030) / 0.025)) * m
    out[:, 2] += 0.0060 * g("smile") * S((ax - 0.006) / 0.020) * (1 - S((ax - 0.034) / 0.022)) * m
    out[:, 1] -= 0.0036 * g("lips") * G(ax / 0.020) * (G((z - 1.6295) / 0.0050) + G((z - 1.6165) / 0.0056)) * f
    # the whole head: long or short of face, broad, the ears
    out[:, 2] += 0.10 * g("long") * (z - 1.69) * skull
    out[:, 0] += x * 0.055 * g("broad") * skull
    ear = S((ax - 0.0795) / 0.006) * S((0.040 - np.abs(y)) / 0.02)
    out[:, 0] += sg * 0.0055 * g("ears") * ear
    out[:, 2] += (z - 1.685) * 0.14 * g("ears") * ear
    # a child's: small nose and jaw, round cheeks, a high round forehead, big eyes
    c = g("child")
    if c:
        out[:, 1] += c * 0.0075 * nose * along * G(ax / 0.018)
        out[:, 2] += c * 0.0048 * tip
        out[:, 0] -= c * x * 0.16 * G((z - 1.654) / 0.014) * nose
        out[:, 0] -= sg * c * 0.0062 * jaw
        out[:, 1] += c * 0.0040 * chin
        out[:, 2] += c * 0.0075 * S((1.622 - z) / 0.024) * S((0.045 - y) / 0.05) * S((z - 1.560) / 0.02)
        out[:, 0] += sg * c * 0.0050 * ck
        out[:, 1] -= c * 0.0062 * ck
        out[:, 1] -= c * 0.0062 * G((z - 1.752) / 0.024) * S((0.07 - ax) / 0.03) * f
        out[:, 1] += c * 0.0030 * G((z - 1.716) / 0.010) * S((0.056 - ax) / 0.02) * f
        out[:, 2] += c * 0.0024 * e * (G((z - (ZE + 0.0080)) / 0.0046) - G((z - (ZE - 0.0085)) / 0.0046))
        out[:, 2] += c * 0.0034 * G((ax - 0.018) / 0.014) * G((z - 1.712) / 0.012) * f
    return out


def hairline(style):
    """the height of the hair's edge by direction, from (az, el) pairs"""
    a, e = np.array(style, float).T
    return lambda az: np.interp(np.abs(az), a, e)


def paint(col, p, q):
    """col: the pack's own painting of the head (sRGB); p: where on the resting head each texel lies, in the men's frame"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    ax = np.abs(x)
    f = S((YF - y) / 0.03 + 0.3)
    g = lambda k, d=0.0: float(q.get(k, d))
    tone, base = np.asarray(q["tone"]), np.asarray(q["base"])
    age, child = g("age"), g("child")
    front = S((0.03 - y) / 0.03) * S((1.775 - z) / 0.02)
    # the pack paints a shaven scalp and a scowl: ease both toward the plain skin
    plain = 0.30 + 0.45 * S((z - 1.762) / 0.012) * (1 - 0) + 0.35 * child + 0.6 * S((1.600 - z) / 0.05)
    r = 0.35 * col / base + 0.65 * (K.lum(col) / K.lum(base))[..., None]
    r = r * (1 - np.clip(plain, 0, 0.9))[..., None] + np.clip(plain, 0, 0.9)[..., None]
    col = tone * np.clip(r, 0.25, 1.35) ** 0.92
    dark = 1 - K.lum(tone) / 0.60                                                     # 0 for a fair skin, up to 0.6 for a dark one

    def shade(m, k):
        w = np.clip(m, 0, 1)[..., None]
        return col * (1 - w * (1 - np.asarray(k)))

    def lerp(m, c):
        w = np.clip(m, 0, 1)[..., None]
        return col * (1 - w) + np.asarray(c, np.float64) * w
    sd = int(q.get("seed", 1))
    col = col * (1 + (0.030 + 0.030 * age) * noise(p, 95, 3 + sd % 7) + (0.015 + 0.02 * age) * noise(p, 260, 8 + sd % 5))[..., None]
    red = G((ax - 0.046) / 0.018) * G((z - 1.652) / 0.016) + 0.5 * G(ax / 0.016) * G((z - 1.656) / 0.012) + 0.5 * S((ax - 0.080) / 0.006)
    col = col * (1 + (red * f + 0.4 * S((ax - 0.080) / 0.006))[..., None] * np.array([0.045, -0.085, -0.080]) * (0.5 + g("blush", 0.5)) * (1 - 0.5 * dark))
    warm = np.array([0.66, 0.48, 0.39]) if dark < 0.35 else np.array([0.60, 0.48, 0.42])
    a = age
    t = np.clip((1.662 - z) / 0.042, 0, 1)
    xc = 0.0225 + 0.0175 * np.sin(t * math.pi * 0.60)
    on = S((1.666 - z) / 0.006) * S((z - 1.618) / 0.010) * f
    col = shade((0.45 * G((ax - xc) / 0.0046) + 0.50 * G((ax - xc) / 0.0015)) * on * (0.12 + 0.95 * a) * (1 - child), warm)
    for ang, L in ((0.55, 0.014), (0.15, 0.018), (-0.30, 0.015)):
        dx, dz = ax - 0.0548, z - (ZE - 0.002)
        al, pe = dx * math.cos(ang) + dz * math.sin(ang), -dx * math.sin(ang) + dz * math.cos(ang)
        col = shade(0.60 * a * G(pe / 0.0012) * S(al / 0.003) * S((L - al) / 0.008) * S((0.03 - y) / 0.03), warm)
    zz = ZE - 0.0158 - 0.0035 * (1 - np.clip(np.abs(ax - EX) / 0.018, 0, 1) ** 2)
    col = shade((0.10 + 0.45 * a) * (1 - child) * G((z - zz) / 0.0018) * G((ax - EX) / 0.016) * f, warm)
    col = shade(0.24 * G((ax - EX) / 0.020) * G((z - (ZE + 0.012)) / 0.007) * f, warm)
    for z0, k in ((1.7420, 0.50), (1.7525, 0.48), (1.7625, 0.32)):
        zz = z0 + 0.0026 * np.cos(ax / 0.045 * math.pi / 2) + 0.0006 * np.sin(x * (90 + sd) + z0 * 900)
        g1 = S((0.048 - ax) / 0.016) * f
        col = shade(0.75 * max(0.0, a - 0.15) * k * (0.75 + 0.5 * noise(p, 90, 31 + sd)) * G((z - zz) / 0.0015) * g1, warm)
    col = shade(0.5 * max(0.0, a - 0.3) * G((ax - 0.0065 - 0.05 * (z - 1.722)) / 0.0013) * G((z - 1.722) / 0.009) * f, warm)
    col = shade(0.30 * a * G((ax - 0.052) / 0.010) * G((z - 1.636) / 0.014) * S((0.03 - y) / 0.03), warm)
    # lips
    lip = tone * np.array([0.96, 0.66, 0.64]) if dark < 0.35 else tone * np.array([0.92, 0.66, 0.66])
    zl = ZM + 0.0009 * np.clip(ax / 0.02, 0, 1) ** 2
    up, lo = G((z - zl - 0.0040) / 0.0036), G((z - zl + 0.0052) / 0.0048)
    col = lerp((0.62 * up + 0.55 * lo) * S((0.0275 - ax) / 0.008) * f * g("lipRed", 0.6), lip)
    col = shade(0.80 * G((z - zl) / 0.0011) * S((0.0290 - ax) / 0.006) * f, (0.40, 0.26, 0.24))
    # freckles
    if g("freckles"):
        n = noise(p, 1050, 40 + sd) + 0.6 * noise(p, 1700, 12)
        col = shade(g("freckles") * 0.55 * S((n - 0.75) / 0.25) * G((z - 1.672) / 0.022) * S((0.066 - ax) / 0.02) * f, (0.74, 0.56, 0.44))
    # stubble and the roots of a beard
    hair = np.asarray(q["hair"])
    sp = np.clip(0.5 + 0.7 * noise(p, 1500, 17) + 0.3 * noise(p, 2600, 4), 0, 1)
    if g("stubble"):
        jaw = S((1.622 - z) / 0.014) * S((z - 1.566) / 0.014) * S((0.045 - y) / 0.03) + 0.75 * G((z - 1.6365) / 0.0055) * S((0.032 - ax) / 0.008) * f
        jaw = np.maximum(jaw, S((ax - 0.050) / 0.012) * S((1.645 - z) / 0.02) * S((z - 1.566) / 0.014) * S((0.045 - y) / 0.03))
        col = lerp(np.clip(jaw, 0, 1) * (0.18 + 0.30 * sp) * g("stubble"), hair * 0.9 + 0.1 * tone)
    if q.get("beard"):
        col = lerp(MH.beard_mask(p) * S((z - (1.583 + 0.32 * np.clip(y + 0.065, 0, 0.12))) / 0.008) * (0.80 + 0.15 * sp), np.asarray(q["beardHair"]) * (0.65 + 0.35 * sp)[..., None])
    # the scalp under the hair, thinning out in strands at the edge; the sideburn
    if q.get("line"):
        az, el = np.degrees(np.arctan2(x, -(y - 0.004))), np.degrees(np.arctan2(z - 1.69, np.hypot(x, y - 0.004)))
        h0 = hairline(q["line"])(az)
        st = noise(p, 900, 5) * 2.0 + noise(p, 380, 9) * 2.0
        scalp = S((el - h0 + 3 + st) / 7.0)
        if q.get("top"):                                                               # bald on top: a band, and hardly a shadow of one if it is shaven
            scalp = scalp * S((hairline(q["top"])(az) - el + st) / 9.0) * S((np.abs(az) - 62) / 14) * (0.30 if q.get("shaven") else 1.0)
        burn = S((ax - 0.0645) / 0.007) * S((z - 1.655) / 0.012) * S((0.022 - y) / 0.008) * S((y + 0.032) / 0.012) * g("burn", 0.6)
        col = lerp(np.maximum(scalp, burn) * 0.96, hair * (0.62 + 0.45 * sp)[..., None])
    col = shade(0.35 * S((1.585 - z) / 0.03) * S((-0.01 - y) / 0.04), (0.80, 0.70, 0.66))                     # the jaw's shadow on the throat
    return np.clip(col, 0, 1)


def iris(img, colour):
    """the pack's brown eye in another colour: the white and the pupil stay"""
    c = img[..., :3]
    mx, mn = c.max(-1), c.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    w = (S((sat - 0.30) / 0.2) * S((mx - 0.08) / 0.1))[..., None]
    l = K.lum(c)[..., None]
    ref = max(1e-3, float((l * w).sum() / max(1e-6, w.sum())))
    return c * (1 - w) + np.clip(np.asarray(colour) * (l / ref) ** 0.8, 0, 1) * w


def surface(P, F):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons([Vector(p) for p in P], [tuple(int(i) for i in f) for f in F]), Vector


def brows(P, F, q):
    """two soft ridges of hair laid on the skin. q: browThick, browArch, browTilt, browLong. Returns points, faces, uvs (on the hair's picture)"""
    bvh, V = surface(P, F)
    g = lambda k, d=0.0: float(q.get(k, d))
    N1, sec = 9, ((-1.0, -0.5), (-0.35, 0.8), (0.45, 0.9), (1.0, -0.5))
    pts, uv, fc = [], [], []
    for sg in (-1, 1):
        b0 = len(pts)
        for i in range(N1 + 1):
            t = i / N1
            xx = 0.0125 + (0.0430 + 0.004 * g("browLong")) * t
            z = ZB - 0.0012 + 0.0025 * g("browUp") + (0.0034 + 0.0030 * g("browArch")) * math.sin(math.pi * min(1.0, t * 0.95) ** 1.2) - 0.0050 * max(0.0, t - 0.62) / 0.38 + 0.004 * g("browTilt") * (t - 0.4)
            wide = 0.0042 * (1 + 0.55 * g("browThick")) * (0.66 + 0.34 * min(1.0, t / 0.22)) * (1 - 0.80 * max(0.0, (t - 0.45) / 0.55) ** 1.2)
            for a, h in sec:
                zz = z + a * wide
                d = V((-sg * xx * 0.75, 1.0, 0.0)).normalized()
                hit = bvh.ray_cast(V((sg * xx, 0.0, zz)) - d * 0.30, d, 0.40)[0]
                p0 = hit if hit is not None else V((sg * xx, -0.09, zz))
                pts.append((p0 - d * (0.0003 + (0.0017 + 0.0010 * g("browThick")) * h * (1 - 0.5 * t)))[:])
                uv.append((0.125 + 0.10 * a, 0.95 - 0.6 * t))
        m = len(sec)
        for i in range(N1):
            for k in range(m - 1):
                r = [b0 + i * m + k, b0 + i * m + k + 1, b0 + (i + 1) * m + k + 1, b0 + (i + 1) * m + k]
                r = r if sg < 0 else r[::-1]
                fc += [(r[0], r[1], r[2]), (r[0], r[2], r[3])]
    return np.array(pts), np.array(fc), np.array(uv)
