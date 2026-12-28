"""Theseus's head: a prince of about twenty-five on the pack's own (CC0) head. Clean-shaven, sun-browned, a strong jaw, a straight nose, level brows, and a close cap of tight chestnut curls.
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

SKIN = np.array([1.060, 1.000, 0.950])                     # sun-browned: he has walked the coast road from Troezen
BROWN = np.array([0.255, 0.145, 0.085])
NECK = np.array([0.695, 0.437, 0.286])                     # the skin of the chest the neck runs into; build_theseus.py prints it (SKIN)


def install():
    H.SKIN = SKIN
    VF.warp, VF.paint, VF.make_brows = warp, paint, make_brows
    VR.hairline_el = H.hairline_el = OH.hairline_el = hairline_el


def hairline_el(az):
    """Cropped clear of the brow, square at the temple, short before and behind the ear."""
    a = abs(az)
    pts = [(0, 41), (20, 41), (38, 39), (52, 33), (62, 23), (73, 13), (84, 6), (97, 10), (112, 6), (128, -10), (150, -24), (180, -27)]
    for (a0, e0), (a1, e1) in zip(pts, pts[1:]):
        if a <= a1:
            return e0 + (e1 - e0) * VR.S((a - a0) / (a1 - a0))
    return pts[-1][1]


def warp(co):
    out = np.array(co, np.float64)
    x, y, z = out[:, 0].copy(), out[:, 1].copy(), out[:, 2].copy()
    ax, sg = np.abs(x), np.sign(x)
    f = S((YF - y) / 0.04 + 0.2)
    # a square jaw, a broad flat chin
    out[:, 0] += sg * 0.0048 * G((z - 1.618) / 0.016) * S((ax - 0.030) / 0.02) * S((0.040 - y) / 0.04)
    out[:, 0] += x * 0.06 * G((z - 1.598) / 0.012) * f
    out[:, 1] -= 0.0022 * G((z - 1.600) / 0.011) * S((0.028 - ax) / 0.014) * f
    # firm cheeks under a high cheekbone
    c = G((ax - 0.050) / 0.014) * G((z - 1.634) / 0.015) * S((0.02 - y) / 0.04)
    out[:, 0] -= sg * 0.0026 * c
    out[:, 1] += 0.0012 * c
    # the nose: straight from the brow to the tip, as on a statue
    out[:, 1] -= 0.0046 * G(ax / 0.0090) * f * S((z - 1.655) / 0.010) * S((1.716 - z) / 0.012)
    out[:, 0] -= x * 0.06 * G((z - 1.662) / 0.018) * f * S((0.030 - ax) / 0.012)
    out[:, 1] += 0.0006 * G(ax / 0.012) * G((z - ZN) / 0.010) * f
    # the brow: level and set
    out[:, 1] -= 0.0014 * G((z - (ZB + 0.001)) / 0.008) * S((0.056 - ax) / 0.02) * f
    e = G((ax - EX) / 0.018) * f
    out[:, 2] -= 0.0008 * e * G((z - (ZE + 0.0078)) / 0.0042)
    # a firm mouth
    out[:, 1] -= 0.0012 * G((z - (ZM - 0.0055)) / 0.0050) * S((0.022 - ax) / 0.012) * f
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
    col = col * (1 + 0.030 * noise(p, 95, 3) + 0.016 * noise(p, 260, 8))[..., None]
    red = G((ax - 0.045) / 0.020) * G((z - 1.655) / 0.016) + 0.35 * G(ax / 0.014) * G((z - 1.658) / 0.013) + 0.4 * G((z - 1.735) / 0.015)
    col = col + (red * f)[..., None] * np.array([0.012, -0.014, -0.014])                                 # the sun on his cheekbones, nose and brow
    warm = np.array([0.70, 0.52, 0.44])
    col = shade(0.34 * G((ax - 0.0165) / 0.006) * G((z - ZE) / 0.010) * f, warm)
    col = shade(0.30 * G((ax - EX) / 0.020) * G((z - (ZE + 0.012)) / 0.006) * f, warm)
    col = shade(0.30 * G((ax - 0.054) / 0.012) * G((z - 1.632) / 0.016) * S((0.03 - y) / 0.03), warm)    # under the cheekbone
    col = shade(0.30 * G((z - 1.6085) / 0.0035) * S((0.018 - ax) / 0.010) * f, warm)                     # under the lower lip
    col = shade(0.16 * G((ax - 0.0045) / 0.0022) * G((z - (ZB + 0.004)) / 0.007) * f, warm)              # two faint lines between his brows
    jaw = S((1.640 - z) / 0.022) * S((z - 1.575) / 0.012) * S((0.045 - y) / 0.03)                        # shaved this morning
    col = shade(0.11 * jaw * (0.7 + 0.3 * noise(p, 1700, 21)), (0.55, 0.52, 0.54))
    zl = ZM + 0.0005 * np.clip(ax / 0.02, 0, 1) ** 2
    lip = np.maximum(G((z - (zl - 0.0048)) / 0.0042) * S((0.0215 - ax) / 0.007), 0.80 * G((z - (zl + 0.0034)) / 0.0028) * S((0.0225 - ax) / 0.008))
    col = lerp(0.55 * lip * f, (0.585, 0.335, 0.265))
    col = shade(0.80 * G((z - zl) / 0.0010) * S((0.0265 - ax) / 0.006) * f, (0.40, 0.24, 0.21))
    n = (1 + 0.040 * noise(p, 70, 3) + 0.020 * noise(p, 230, 8))[..., None]                              # the neck in the very colour of the chest it meets
    col = lerp(S((1.592 - z) / 0.030), NECK * n)
    sp = np.clip(0.5 + 0.6 * noise(p, 1300, 17) + 0.35 * noise(p, 2300, 4), 0, 1)[..., None]
    az = np.degrees(np.arctan2(x, -(y - 0.004)))
    el = np.degrees(np.arctan2(z - 1.69, np.hypot(x, y - 0.004)))
    h0 = np.interp(np.abs(az), np.arange(0, 181, 2), [hairline_el(a) for a in range(0, 181, 2)])
    scalp = S((el - h0 + 4 + noise(p, 900, 5) * 2.4 + noise(p, 380, 9) * 2.4) / 9.0)
    burn = S((ax - 0.0635) / 0.007) * S((z - 1.668) / 0.012) * S((0.022 - y) / 0.008) * S((y + 0.030) / 0.012)
    brown = BROWN * 0.8 * (1 - sp) + BROWN * 1.5 * sp
    col = lerp(scalp, brown, 0.96)
    col = lerp(0.85 * burn, brown, 0.85)
    return np.clip(col, 0, 1)


def finish_face(img):
    """The irises to a clear hazel. Returns the plain skin colour of the brow, for his chest, arms and legs."""
    base = H.finish_face(img)
    for ox, oy in VF.EYES.values():
        e = img[oy:oy + VF.EYE_PX, ox:ox + VF.EYE_PX]
        c = (VF.EYE_PX - 1) / 2
        yy, xx = np.mgrid[0:VF.EYE_PX, 0:VF.EYE_PX]
        r = np.hypot(yy - c, xx - c) / VF.EYE_PX
        lum = (e @ np.array([0.30, 0.59, 0.11]))[..., None]
        w = (S((0.200 - r) / 0.02) * S((lum[..., 0] - 0.06) / 0.08) * S((0.76 - lum[..., 0]) / 0.08))[..., None]
        e[:] = e * (1 - w) + np.clip(lum * 0.95, 0, 1) * np.array([1.0, 0.80, 0.48]) * w
    return base


def make_brows(head, brows):
    """Mentor's brows made a young man's: thick, smooth, level."""
    s = inspect.getsource(H.make_brows)
    for a, b in (("(0.45 * (i % 2) - 0.1)", "0.04 * (i % 2)"), ("0.25 * float(r.random())", "0.06 * float(r.random())"), ("0.0052", "0.0024"), ("(0.8 + 0.4 * (i % 2))", "1.0"),
                 ("wide = 0.0070", "wide = 0.0047"), ("0.0105 * max", "0.0060 * max"), ("0.0062 * math.sin", "0.0030 * math.sin"),
                 ("ZB - 0.0042", "ZB - 0.0048 + 0.0046 * t")):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    exec(s, H.__dict__, ns := {})
    ns["make_brows"](head, brows)


class Ringlets(OH.Locks):
    """The same flat locks, each wound once and a bit round itself close to the scalp: a cap of snail curls, as the old carvers cut them."""
    cols = (0, 1, 1, 2)

    def ringlet(self, az, el, rad, off, width, thick, turns=1.15, n=9, drop=0.0):
        d = self.sk.d(az, el)
        p, m = self.sk.at(d, off)
        a = m.cross(Vector((0, 0, 1)) if abs(m.z) < 0.9 else Vector((0, 1, 0))).normalized()
        b = m.cross(a)
        ph, sg = self.R(0, 2 * math.pi), 1 if self.rng.random() < 0.5 else -1
        ctl = []
        for k in range(8):
            t = k / 7
            r = rad * (1.0 - 0.72 * t)                                                      # from the outside in, the middle standing highest
            w = ph + sg * 2 * math.pi * turns * t
            q = p + a * (r * math.cos(w)) + b * (r * math.sin(w))
            s, mm = self.sk.at((q - self.sk.c).normalized(), off - 0.006 + 0.008 * t)
            ctl.append(s + Vector((0, 0, -drop * (1 - t))))
        self.strand(ctl, width, thick, 0.0, 0.0, 1.0, n, tip=0.45, rise=0.1)

    def loose(self, az, el, az1, el1, off, width, thick, wave, n=7):
        """a short end that breaks the outline"""
        ctl = []
        for k in range(5):
            t = k / 4
            s, m = self.sk.at(self.sk.d(az + (az1 - az) * t, el + (el1 - el) * t), off + 0.010 * math.sin(math.pi * t) * (1 - 0.4 * t))
            ctl.append(s)
        self.strand(ctl, width, thick, wave, self.R(0, 6.28), 0.044, n, tip=0.70, rise=0.02)


def hair(head):
    """Tight curls all over: deepest on the crown and over the brow, close at the sides and the nape."""
    s = Ringlets(head, 4127)
    R = s.R
    half = lambda a: (a + 180) % 360 - 180
    n, k = 268, 0
    for i in range(n):                                                                      # spread evenly over the scalp
        z = 1 - (i + 0.5) / n * 1.50
        el, az = math.degrees(math.asin(z)), half(i * 137.508 + R(-6, 6))
        h0 = hairline_el(az)
        if el < h0 + 5:
            continue
        up = VR.S((el - h0) / 34)
        front = VR.S((62 - abs(az)) / 30)
        k += 1
        s.ringlet(az, el, R(0.0112, 0.0146), 0.0095 + 0.009 * up + 0.005 * front + R(-0.002, 0.004), R(0.0160, 0.0205), R(0.0115, 0.0150), turns=R(1.0, 1.35), n=8)
    for a in np.linspace(-172, 172, 40):                                                    # a row along the hairline itself, smaller
        a = float(a) + R(-3, 3)
        front = abs(a) < 50
        s.ringlet(a, hairline_el(a) + (4.5 if front else 3.0) + R(-1.5, 1.5), R(0.0072, 0.0095), 0.0105 if front else 0.0075, R(0.0110, 0.0135), R(0.0080, 0.0100), turns=R(0.9, 1.2), n=8, drop=0.002 if front else 0.0)
    for i in range(16):                                                                     # loose ends
        a = half(-180 + 360 * (i + R(0.1, 0.9)) / 16)
        e = hairline_el(a) + R(14, 40)
        s.loose(a, e, a + R(-12, 12), e - R(8, 14), R(0.018, 0.024), R(0.009, 0.012), 0.008, 0.005)
    b = len(s.P)
    s.cap()                                                                                 # the scalp under them, thick and dark, so what shows between two curls is shadow
    for i in range(b, len(s.P)):
        d = s.P[i] - s.sk.c
        e = math.degrees(math.asin(max(-1, min(1, d.normalized().z)))) - hairline_el(math.degrees(math.atan2(d.x, -d.y)))
        s.P[i] = s.P[i] + d.normalized() * 0.0080 * VR.S(e / 26)
        s.UV[i] = (0.77 + 0.42 * s.UV[i][0], s.UV[i][1])
    print("RINGLETS", k)
    return s


def paint_locks(size=256):
    """villager_hair.py's strands, each quarter of the picture its own chestnut."""
    a = H._paint_locks(size)
    m = np.clip((a @ np.array([0.30, 0.59, 0.11]) - 0.13) / 0.32, 0, 1)[..., None]
    out = np.zeros_like(a)
    q = size // 4
    ramps = (((0.120, 0.066, 0.040), (0.310, 0.185, 0.110), (0.500, 0.325, 0.200)), ((0.145, 0.080, 0.046), (0.370, 0.225, 0.132), (0.580, 0.385, 0.240)),
             ((0.170, 0.096, 0.055), (0.430, 0.268, 0.158), (0.650, 0.445, 0.285)), ((0.085, 0.048, 0.030), (0.165, 0.095, 0.058), (0.240, 0.145, 0.090)))
    for k, (d, i, l) in enumerate(np.array(ramps)):
        s = np.s_[:, k * q:(k + 1) * q]
        out[s] = np.where(m[s] < 0.5, d + (i - d) * m[s] * 2, i + (l - i) * (m[s] - 0.5) * 2)
    return np.clip(out, 0, 1)
