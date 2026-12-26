"""Telemachus's head: a serious youth of about twenty on the pack's own (CC0) head. Clean-shaven, fine-boned, no lines, dark brown eyes, and a thick mop of loose dark brown curls.
odysseus_head.py lends its flat four-sided locks (Locks); villager_face.py lays the picture and calls warp(), paint() and make_brows() by name, so install() swaps in these."""
import inspect
import math

import numpy as np
from mathutils import Vector

import athena_mentor_head as H
import odysseus_head as OH
import villager_face as VF
import villager_hair as VR
from villager_face import G, S, ZB, ZE, ZM, ZN, YF, EX, noise

SKIN = np.array([1.125, 1.135, 1.150])                     # a little sun on the pack's pale skin
BROWN = np.array([0.215, 0.150, 0.105])
NECK = np.array([0.729, 0.514, 0.379])                     # the skin of the chest the neck runs into; build_telemachus.py prints it (SKIN)


def install():
    H.SKIN = SKIN
    VF.warp, VF.paint, VF.make_brows = warp, paint, make_brows
    VR.hairline_el = H.hairline_el = OH.hairline_el = hairline_el


def hairline_el(az):
    """A youth's hairline: low and full, down before the ear, to the nape."""
    a = abs(az)
    pts = [(0, 45), (20, 46), (38, 44), (52, 36), (64, 24), (75, 12), (85, 5), (97, 9), (112, 8), (128, -11), (150, -28), (180, -31)]
    for (a0, e0), (a1, e1) in zip(pts, pts[1:]):
        if a <= a1:
            return e0 + (e1 - e0) * VR.S((a - a0) / (a1 - a0))
    return pts[-1][1]


def warp(co):
    out = np.array(co, np.float64)
    x, y, z = out[:, 0].copy(), out[:, 1].copy(), out[:, 2].copy()
    ax, sg = np.abs(x), np.sign(x)
    f = S((YF - y) / 0.04 + 0.2)
    # a narrow jaw and a small chin
    out[:, 0] -= sg * 0.0068 * G((z - 1.612) / 0.024) * S((ax - 0.026) / 0.03) * S((0.045 - y) / 0.05)
    out[:, 0] -= x * 0.10 * G((z - 1.598) / 0.014) * f
    out[:, 1] += 0.0016 * G((z - 1.598) / 0.012) * G(ax / 0.030) * f
    # lean cheeks, no hollows
    c = G((ax - 0.050) / 0.015) * G((z - 1.634) / 0.016) * S((0.02 - y) / 0.04)
    out[:, 0] -= sg * 0.0020 * c
    # the nose: narrow, straight from the brow to the tip
    out[:, 1] -= 0.0034 * G(ax / 0.0080) * f * S((z - 1.655) / 0.010) * S((1.712 - z) / 0.012)
    out[:, 0] -= x * 0.13 * G((z - 1.662) / 0.018) * f * S((0.030 - ax) / 0.012)
    out[:, 1] += 0.0010 * G(ax / 0.012) * G((z - ZN) / 0.010) * f
    # a smooth brow, a little lower over the nose: he is serious, not cross
    out[:, 1] += 0.0010 * G((z - (ZB + 0.002)) / 0.010) * S((0.056 - ax) / 0.02) * f
    e = G((ax - EX) / 0.018) * f
    out[:, 2] -= 0.0006 * e * G((z - (ZE + 0.0078)) / 0.0042)                                 # the upper lid a little low
    # fuller lips, the corners level
    out[:, 1] -= 0.0018 * G((z - (ZM - 0.0055)) / 0.0050) * S((0.022 - ax) / 0.012) * f
    out[:, 1] -= 0.0010 * G((z - (ZM + 0.0050)) / 0.0040) * S((0.020 - ax) / 0.012) * f
    return out


def paint(col, p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    ax = np.abs(x)
    f = S((YF - y) / 0.03 + 0.3)

    def lerp(m, c, a=1.0):
        w = (np.clip(m, 0, 1) * a)[..., None]
        return col * (1 - w) + np.asarray(c, np.float64) * w

    def shade(m, k):
        w = np.clip(m, 0, 1)[..., None]
        return col * (1 - w * (1 - np.asarray(k)))
    col = col * SKIN
    col = col * (1 + 0.026 * noise(p, 95, 3) + 0.014 * noise(p, 260, 8))[..., None]
    red = G((ax - 0.045) / 0.020) * G((z - 1.655) / 0.016) + 0.55 * G(ax / 0.014) * G((z - 1.658) / 0.013)
    col = col + (red * f)[..., None] * np.array([0.010, -0.010, -0.010])                                 # young blood in the cheeks and the nose
    warm = np.array([0.72, 0.55, 0.47])
    col = shade(0.30 * G((ax - 0.0165) / 0.006) * G((z - ZE) / 0.010) * f, warm)                         # beside the nose, over the lids: deep-set, a sleepless night or two
    col = shade(0.26 * G((ax - EX) / 0.020) * G((z - (ZE + 0.012)) / 0.006) * f, warm)
    zz = ZE - 0.0150 - 0.0030 * (1 - np.clip(np.abs(ax - EX) / 0.018, 0, 1) ** 2)
    col = shade(0.16 * G((z - zz) / 0.0030) * G((ax - EX) / 0.016) * f, warm)
    col = shade(0.20 * G((ax - 0.054) / 0.012) * G((z - 1.632) / 0.016) * S((0.03 - y) / 0.03), warm)    # under the cheekbone
    col = shade(0.26 * G((z - 1.6085) / 0.0035) * S((0.018 - ax) / 0.010) * f, warm)                     # under the lower lip
    zl = ZM + 0.0006 * np.clip(ax / 0.02, 0, 1) ** 2
    lip = np.maximum(G((z - (zl - 0.0050)) / 0.0046) * S((0.0205 - ax) / 0.007), 0.85 * G((z - (zl + 0.0036)) / 0.0032) * S((0.0215 - ax) / 0.008))
    col = lerp(0.62 * lip * f, (0.640, 0.375, 0.315))
    col = shade(0.80 * G((z - zl) / 0.0010) * S((0.0255 - ax) / 0.006) * f, (0.40, 0.24, 0.21))
    n = (1 + 0.040 * noise(p, 70, 3) + 0.020 * noise(p, 230, 8))[..., None]                              # the neck in the very colour of the chest it meets
    col = lerp(S((1.592 - z) / 0.030), NECK * n)
    sp = np.clip(0.5 + 0.6 * noise(p, 1300, 17) + 0.35 * noise(p, 2300, 4), 0, 1)[..., None]
    az = np.degrees(np.arctan2(x, -(y - 0.004)))
    el = np.degrees(np.arctan2(z - 1.69, np.hypot(x, y - 0.004)))
    h0 = np.interp(np.abs(az), np.arange(0, 181, 2), [hairline_el(a) for a in range(0, 181, 2)])
    scalp = S((el - h0 + 4 + noise(p, 900, 5) * 2.4 + noise(p, 380, 9) * 2.4) / 9.0)
    burn = S((ax - 0.0635) / 0.007) * S((z - 1.662) / 0.012) * S((0.022 - y) / 0.008) * S((y + 0.034) / 0.012)
    brown = BROWN * 0.8 * (1 - sp) + BROWN * 1.5 * sp
    col = lerp(scalp, brown, 0.96)
    col = lerp(0.8 * burn, brown, 0.85)
    return np.clip(col, 0, 1)


def finish_face(img):
    """The irises to a dark brown. Returns the plain skin colour of the brow, for his chest and arms."""
    base = H.finish_face(img)
    for ox, oy in VF.EYES.values():
        e = img[oy:oy + VF.EYE_PX, ox:ox + VF.EYE_PX]
        c = (VF.EYE_PX - 1) / 2
        yy, xx = np.mgrid[0:VF.EYE_PX, 0:VF.EYE_PX]
        r = np.hypot(yy - c, xx - c) / VF.EYE_PX
        lum = (e @ np.array([0.30, 0.59, 0.11]))[..., None]
        w = (S((0.200 - r) / 0.02) * S((lum[..., 0] - 0.06) / 0.08) * S((0.76 - lum[..., 0]) / 0.08))[..., None]
        e[:] = e * (1 - w) + np.clip(lum * 0.72, 0, 1) * np.array([1.0, 0.66, 0.40]) * w
    return base


def make_brows(head, brows):
    """Mentor's brows made a youth's: dark, smooth, nearly straight."""
    s = inspect.getsource(H.make_brows)
    for a, b in (("(0.45 * (i % 2) - 0.1)", "0.03 * (i % 2)"), ("0.25 * float(r.random())", "0.05 * float(r.random())"), ("0.0052", "0.0024"), ("(0.8 + 0.4 * (i % 2))", "1.0"),
                 ("wide = 0.0070", "wide = 0.0050"), ("0.0105 * max", "0.0060 * max"), ("0.0062 * math.sin", "0.0050 * math.sin")):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    exec(s, H.__dict__, ns := {})
    ns["make_brows"](head, brows)


class Curls(OH.Locks):
    """The same flat locks, wound: each swings as far in and out as it does from side to side, on a short turn, so it reads as a curl and not a wave."""
    cols = (0, 1, 1, 2)

    def curl(self, root, end, ztip, width, lift, flare, r, base, n=11, turn=None, tip=0.70):
        ctl = self.over(root, end, ztip, lift + 0.004, flare, base)
        lam = turn or self.R(0.066, 0.096)
        self.strand(ctl, width, width * 0.62, 1.25 * r, self.R(0, 6.28), lam, n, tip=tip, rise=0.02)


def hair(head):
    """A thick mop, a hand's breadth deep all round: over the brow, half over the ears, to the nape; no two curls the same length."""
    s = Curls(head, 2207)
    R = s.R
    half = lambda az: az if az <= 180 else az - 360
    for i in range(13):                                                                     # the back, underneath, to the nape
        a = half(100 + 160 * (i + R(0.2, 0.8)) / 13)
        s.curl((a, R(30, 46)), (a, R(-8, 2)), R(1.600, 1.616), R(0.030, 0.038), 0.008, R(0.004, 0.016), R(0.005, 0.008), 0.008, n=9)
    for i in range(20):                                                                     # over that, two rows of them
        a = half(92 + 176 * (i + R(0.0, 1.0)) / 20)
        k = i % 2
        s.curl((a * 0.95, R(56, 84)), (a + R(-10, 10), R(10, 26)), R(1.624, 1.646) if k else R(1.650, 1.684), R(0.026, 0.036), R(0.016, 0.026), R(0.004, 0.020), R(0.007, 0.011), R(0.018, 0.028), n=14)
    for sg in (-1, 1):                                                                      # the sides, over the top of the ear
        for i in range(9):
            f = (i + R(0.1, 0.9)) / 9
            s.curl((sg * (30 + 74 * f), 62 + 20 * f), (sg * (62 + 50 * f + R(-5, 5)), R(16, 30)), R(1.652, 1.684), R(0.026, 0.034), R(0.012, 0.022), R(0.004, 0.016), R(0.006, 0.010), R(0.013, 0.024), n=12)
        for i in range(5):                                                                  # shorter ones before the ear and at the temple
            f = (i + R(0.1, 0.9)) / 5
            s.curl((sg * (50 + 26 * f), R(34, 46)), (sg * (62 + 22 * f + R(-3, 3)), R(8, 18)), R(1.664, 1.690), R(0.018, 0.024), 0.008, R(0.002, 0.010), R(0.005, 0.007), 0.008, n=9)
    for i in range(16):                                                                     # the crown: short, every way
        a = -180 + 360 * (i + R(0.1, 0.9)) / 17
        s.curl((a * 0.5 + R(-40, 40), R(74, 88)), (a, R(40, 62)), R(1.728, 1.765), R(0.028, 0.038), R(0.016, 0.028), R(0.002, 0.016), R(0.008, 0.012), R(0.018, 0.028), n=11)
    for i in range(13):                                                                     # the front: thrown up off the parting and over, side-swept
        a = -56 + 112 * (i + R(0.2, 0.8)) / 13
        s.curl((a * 0.8 - 6, R(66, 80)), (a * 1.10 + R(-5, 5), R(42, 50)), R(1.742, 1.762), R(0.026, 0.034), R(0.020, 0.030), R(0.004, 0.012), R(0.007, 0.010), R(0.014, 0.022), n=11)
    for a0, a1, e1, zt in ((-34, -46, 31, 1.716), (-22, -31, 32, 1.722), (-9, -17, 34, 1.732), (5, -3, 36, 1.744), (16, 14, 35, 1.738), (27, 28, 33, 1.726), (38, 43, 30, 1.714), (-46, -60, 24, 1.712), (50, 61, 24, 1.710)):
        s.curl((a0, hairline_el(a0) + 16), (a1, e1), zt, R(0.016, 0.021), 0.016, 0.004, R(0.004, 0.006), 0.010, n=11, tip=0.88)       # and those that fall on the forehead
    for i in range(12):                                                                     # loose ends that break the outline
        a = -180 + 360 * (i + R(0.1, 0.9)) / 12
        if abs(a) < 30:
            a = math.copysign(R(40, 60), a)
        s.curl((a, R(48, 72)), (a + R(-8, 8), R(20, 44)), R(1.665, 1.725), R(0.020, 0.026), R(0.016, 0.024), R(0.012, 0.026), R(0.006, 0.009), R(0.018, 0.026), n=12, turn=R(0.060, 0.080), tip=0.70)
    s.cap()
    return s


def paint_locks(size=256):
    """villager_hair.py's strands, each quarter of the picture its own brown."""
    a = H._paint_locks(size)
    m = np.clip((a @ np.array([0.30, 0.59, 0.11]) - 0.13) / 0.32, 0, 1)[..., None]
    out = np.zeros_like(a)
    q = size // 4
    ramps = (((0.100, 0.070, 0.050), (0.250, 0.180, 0.130), (0.410, 0.305, 0.222)), ((0.115, 0.080, 0.057), (0.290, 0.212, 0.150), (0.480, 0.365, 0.265)),
             ((0.130, 0.092, 0.065), (0.335, 0.247, 0.175), (0.545, 0.420, 0.308)), ((0.130, 0.092, 0.065), (0.335, 0.247, 0.175), (0.545, 0.420, 0.308)))
    for k, (d, i, l) in enumerate(np.array(ramps)):
        s = np.s_[:, k * q:(k + 1) * q]
        out[s] = np.where(m[s] < 0.5, d + (i - d) * m[s] * 2, i + (l - i) * (m[s] - 0.5) * 2)
    return np.clip(out, 0, 1)
