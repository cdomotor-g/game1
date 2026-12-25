"""Odysseus's head: a weathered sailor of about fifty on the pack's own (CC0) head. Wild dark brown hair streaked grey, a short full grey beard, a strong straight nose, grey-brown eyes.
athena_mentor_head.py lends its solid tapering locks (Strands); villager_face.py lays the picture and calls warp(), paint() and make_brows() by name, so install() swaps in these."""
import inspect
import math

import numpy as np
from mathutils import Vector

import athena_mentor_head as H
import villager_face as VF
import villager_hair as VR
from villager_face import G, S, ZB, ZE, ZM, ZN, YF, EX, noise

SKIN = np.array([1.095, 1.065, 1.05])                      # what the pack's pale skin is multiplied by: years of sun
GREY = np.array([0.60, 0.565, 0.51])
BROWN = np.array([0.245, 0.180, 0.135])


def install():
    H.SKIN = SKIN
    VF.warp, VF.paint, VF.make_brows = warp, paint, make_brows
    VR.hairline_el = H.hairline_el = hairline_el


def hairline_el(az):
    """A full head of hair, a little higher at the temples; down before the ear; to the nape."""
    a = abs(az)
    pts = [(0, 50), (18, 52), (36, 53), (50, 44), (62, 28), (74, 15), (84, 8), (96, 12), (112, 10), (128, -10), (150, -27), (180, -30)]
    for (a0, e0), (a1, e1) in zip(pts, pts[1:]):
        if a <= a1:
            return e0 + (e1 - e0) * VR.S((a - a0) / (a1 - a0))
    return pts[-1][1]


def warp(co):
    out = np.array(co, np.float64)
    x, y, z = out[:, 0].copy(), out[:, 1].copy(), out[:, 2].copy()
    ax, sg = np.abs(x), np.sign(x)
    f = S((YF - y) / 0.04 + 0.2)
    # lean cheeks under broad cheekbones
    out[:, 1] -= 0.0036 * G((ax - 0.046) / 0.016) * G((z - 1.661) / 0.012) * f
    hollow = G((ax - 0.050) / 0.014) * G((z - 1.634) / 0.015) * S((0.02 - y) / 0.04)
    out[:, 0] -= sg * 0.0030 * hollow
    out[:, 1] += 0.0028 * hollow
    # the nose: high and straight from the brow to the tip, no hump
    out[:, 1] -= 0.0058 * G(ax / 0.0088) * f * S((z - 1.655) / 0.010) * S((1.712 - z) / 0.012)
    tip = G(ax / 0.012) * G((z - ZN) / 0.010) * f
    out[:, 2] -= 0.0014 * tip
    out[:, 1] -= 0.0030 * tip
    out[:, 0] += x * 0.12 * G((z - 1.653) / 0.012) * f * S((0.030 - ax) / 0.012)
    # a heavy brow over eyes a little narrowed against the light
    out[:, 1] -= 0.0052 * G((z - (ZB - 0.002)) / 0.009) * S((0.056 - ax) / 0.02) * f
    e = G((ax - EX) / 0.018) * f
    out[:, 2] += 0.0022 * e * G((z - (ZE - 0.0085)) / 0.0042)
    out[:, 2] -= 0.0031 * e * G((z - (ZE + 0.0078)) / 0.0042) * (0.6 + 0.6 * S((ax - 0.030) / 0.018))
    # a broad jaw, the chin forward under its beard
    out[:, 0] += sg * 0.0030 * G((z - 1.612) / 0.022) * S((ax - 0.040) / 0.02) * S((0.05 - y) / 0.05)
    out[:, 1] -= 0.0034 * G((z - 1.598) / 0.013) * G(ax / 0.026) * f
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
    col = col * (1 + 0.050 * noise(p, 95, 3) + 0.030 * noise(p, 260, 8))[..., None]
    red = G((ax - 0.046) / 0.018) * G((z - 1.655) / 0.014) + 0.45 * G(ax / 0.016) * G((z - 1.658) / 0.014) + 0.5 * G((z - 1.752) / 0.016) * S((0.05 - ax) / 0.02)
    col = col + (red * f)[..., None] * np.array([0.020, -0.022, -0.024])                                 # sun on the nose, the cheeks, the forehead
    warm = np.array([0.66, 0.48, 0.39])
    # from the nose to the mouth's corners
    t = np.clip((1.662 - z) / 0.042, 0, 1)
    xc = 0.0225 + 0.0170 * np.sin(t * math.pi * 0.60)
    on = S((1.666 - z) / 0.006) * S((z - 1.622) / 0.010) * f
    col = shade((0.40 * G((ax - xc) / 0.0046) + 0.50 * G((ax - xc) / 0.0015)) * on, warm)
    # crow's feet from looking into the light
    for ang, L in ((0.62, 0.014), (0.26, 0.019), (-0.10, 0.018), (-0.44, 0.014)):
        dx, dz = ax - 0.0545, z - (ZE - 0.002)
        al, pe = dx * math.cos(ang) + dz * math.sin(ang), -dx * math.sin(ang) + dz * math.cos(ang)
        col = shade(0.55 * G(pe / 0.0012) * S(al / 0.003) * S((L - al) / 0.008) * S((0.03 - y) / 0.03), warm)
    # the eyes' hollows
    col = shade(0.36 * G((ax - EX) / 0.020) * G((z - (ZE + 0.012)) / 0.007) * f, warm)
    col = shade(0.40 * G((ax - 0.0165) / 0.006) * G((z - ZE) / 0.010) * f, warm)
    zz = ZE - 0.0155 - 0.0035 * (1 - np.clip(np.abs(ax - EX) / 0.018, 0, 1) ** 2)
    col = shade(0.40 * G((z - zz) / 0.0016) * G((ax - EX) / 0.016) * f, warm)
    # three lines across the brow, two upright ones between the brows
    for z0, a in ((1.7420, 0.48), (1.7520, 0.50), (1.7620, 0.34)):
        zz = z0 + 0.0026 * np.cos(ax / 0.045 * math.pi / 2) + 0.0008 * np.sin(x * 120 + z0 * 900)
        g = S((0.048 - ax) / 0.016) * f
        col = shade(0.62 * a * (0.75 + 0.5 * noise(p, 90, 31)) * G((z - zz) / 0.0014) * g, warm)
        col = np.clip(col * (1 + 0.07 * G((z - zz + 0.0038) / 0.0022) * g)[..., None], 0, 1)
    col = shade(0.55 * G((ax - 0.0065 - 0.05 * (z - 1.722)) / 0.0013) * G((z - 1.722) / 0.009) * f, warm)
    col = shade(0.24 * G((ax - 0.052) / 0.010) * G((z - 1.638) / 0.014) * S((0.03 - y) / 0.03), warm)
    # the lips: set, chapped
    zl = ZM + 0.0008 * np.clip(ax / 0.02, 0, 1) ** 2
    col = lerp(0.40 * G((z - zl) / 0.0052) * S((0.025 - ax) / 0.008) * f, (0.60, 0.35, 0.28))
    col = shade(0.85 * G((z - zl) / 0.0011) * S((0.0300 - ax) / 0.006) * f, (0.34, 0.20, 0.17))
    n = (1 + 0.055 * noise(p, 70, 3) + 0.035 * noise(p, 230, 8))[..., None]                              # the neck in the very colour of the chest it meets, in the jaw's shade
    col = lerp(S((1.592 - z) / 0.030), np.array([0.640, 0.422, 0.294]) * n)
    # the beard's roots in its own grey, dark at the mouth's corners; the hair's in its own brown
    sp = np.clip(0.5 + 0.6 * noise(p, 1300, 17) + 0.35 * noise(p, 2300, 4), 0, 1)[..., None]
    corner = (G((ax - 0.034) / 0.012) * G((z - 1.622) / 0.016))[..., None]
    grey = (GREY * 0.62) * (1 - sp) + (GREY * 0.95) * sp
    grey = grey * (1 - 0.45 * corner) + BROWN * 1.3 * 0.45 * corner
    col = lerp(beard_mask(p) * (0.85 + 0.15 * sp[..., 0]), grey, 0.86)
    az = np.degrees(np.arctan2(x, -(y - 0.004)))
    el = np.degrees(np.arctan2(z - 1.69, np.hypot(x, y - 0.004)))
    h0 = np.interp(np.abs(az), np.arange(0, 181, 2), [hairline_el(a) for a in range(0, 181, 2)])
    strand = noise(p, 900, 5) * 2.4 + noise(p, 380, 9) * 2.4
    scalp = S((el - h0 + 4 + strand) / 9.0)
    burn = S((ax - 0.0635) / 0.007) * S((z - 1.640) / 0.012) * S((0.022 - y) / 0.008) * S((y + 0.034) / 0.012)
    brown = BROWN * 0.8 * (1 - sp) + BROWN * 1.5 * sp
    col = lerp(scalp, brown, 0.96)
    col = lerp(0.9 * burn, 0.5 * brown + 0.5 * grey, 0.92)
    return np.clip(col, 0, 1)


def finish_face(img):
    """The irises to a watchful grey-brown. Returns the plain skin colour of the brow, for his bare chest and legs."""
    base = H.finish_face(img)
    for ox, oy in VF.EYES.values():
        e = img[oy:oy + VF.EYE_PX, ox:ox + VF.EYE_PX]
        c = (VF.EYE_PX - 1) / 2
        yy, xx = np.mgrid[0:VF.EYE_PX, 0:VF.EYE_PX]
        r = np.hypot(yy - c, xx - c) / VF.EYE_PX
        lum = (e @ np.array([0.30, 0.59, 0.11]))[..., None]
        w = (S((0.200 - r) / 0.02) * S((lum[..., 0] - 0.10) / 0.10) * S((0.72 - lum[..., 0]) / 0.10))[..., None]
        e[:] = e * (1 - w) + np.clip(lum * 0.86, 0, 1) * np.array([1.0, 0.82, 0.62]) * w
    return base


# ------------------------------------------------------------------ the brows and the locks
def make_brows(head, brows):
    """Mentor's brows, less bushy: a man's of fifty."""
    s = inspect.getsource(H.make_brows)
    for a, b in (("(0.45 * (i % 2) - 0.1)", "0.04 * (i % 2)"), ("0.25 * float(r.random())", "0.07 * float(r.random())"), ("0.0052", "0.0034"), ("(0.8 + 0.4 * (i % 2))", "1.0"), ("wide = 0.0070", "wide = 0.0062")):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    exec(s, H.__dict__, ns := {})
    ns["make_brows"](head, brows)


def beard_mask(p):
    """Mentor's, but cut off along the jaw: this beard is short, and the throat under it is bare."""
    low = 1.583 + 0.32 * np.clip(p[..., 1] + 0.065, 0, 0.12)
    return H.beard_mask(p) * S((p[..., 2] - low) / 0.008)


class Locks(H.Strands):
    """Flat, soft locks with four sides. Their picture has four columns: 0 and 1 brown, 2 brown going grey, 3 the beard's grey; `cols` says which this lot draws from."""
    cols = (0, 1, 1, 1, 2)
    SEC = (((0.0, 1.0), 0.50), ((1.0, -0.10), 0.95), ((0.0, -0.55), 0.50), ((-1.0, -0.10), 0.05))

    def strand(self, ctl, width, thick, wave, ph, lam, n, out=None, hood=None, tip=0.74, rise=0.10):
        c, L = VR.catmull(ctl, n)
        cen = self.sk.c
        T = [(c[min(i + 1, n)] - c[max(i - 1, 0)]).normalized() for i in range(n + 1)]
        N = []
        for i, p in enumerate(c):
            o = out(p) if out else Vector((p.x - cen.x, p.y - cen.y, max(0.0, p.z - 1.68) * 1.2)).normalized()
            N.append((o - T[i] * o.dot(T[i])).normalized())
        pts = []
        for i, p in enumerate(c):
            t = i / n
            a = wave * (0.45 * VR.S((t - rise) / 0.3) + 0.85 * VR.S((t - 0.35) / 0.45))
            s = 2 * math.pi * L * t / lam
            pts.append(p + T[i].cross(N[i]) * a * math.sin(ph + s) + N[i] * (0.6 * a * math.sin(ph + 1.3 + s)))
        if hood is not None:
            up = [0.0] * (n + 1)
            for i, p in enumerate(pts):
                h = hood.ray_cast(p + Vector((0, 0, 0.12)), Vector((0, 0, -1)), 0.30)
                if h[0] is not None:
                    up[i] = max(0.0, h[0].z + 0.6 * thick - p.z)
            for _ in range(4):                                                              # lifted as a whole, so it never kinks where it meets the hood
                up = [max(up[i], 0.82 * max(up[max(i - 1, 0)], up[min(i + 1, n)])) for i in range(n + 1)]
            pts = [p + Vector((0, 0, u)) for p, u in zip(pts, up)]
        u0 = self.cols[int(self.rng.integers(0, len(self.cols)))] / 4
        b, m = len(self.P), len(self.SEC)
        for i in range(n):
            t = i / n
            tan = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
            nn = (N[i] - tan * N[i].dot(tan)).normalized()
            sd = tan.cross(nn)
            k = (0.50 + 0.50 * VR.S(t / 0.22)) * (1 - tip * VR.S((t - 0.50) / 0.50))
            for (x, y), u in self.SEC:
                self.P.append(pts[i] + sd * (x * k * width * 0.56) + nn * (y * k * thick * 0.40))
                self.UV.append((u0 + 0.25 * u, 0.02 + 0.96 * (1 - t)))
        self.P.append(pts[n])
        self.UV.append((u0 + 0.125, 0.02))
        for i in range(n - 1):
            for q in range(m):
                a0, a1 = b + i * m + q, b + i * m + (q + 1) % m
                self.F.append((a0, a1, a1 + m, a0 + m))
        for q in range(m):
            self.F.append((b + (n - 1) * m + q, b + (n - 1) * m + (q + 1) % m, len(self.P) - 1))
        self.n += 1

    def cap(self, *a, **k):
        b = len(self.UV)
        super().cap(*a, **k)
        self.UV[b:] = [(u * 0.5, v) for u, v in self.UV[b:]]


def hair(head, hood):
    """Wild and wavy, over the ears to the nape: no two locks the same length, the ends turning out."""
    s = Locks(head, 811)
    R = s.R
    half = lambda az: az if az <= 180 else az - 360
    for i in range(10):                                                                     # the back, underneath, to the nape
        a = half(106 + 148 * (i + R(0.2, 0.8)) / 10)
        s.lock((a, R(34, 48)), (a, R(-4, 4)), R(1.580, 1.600), R(0.038, 0.048), 0.014, 0.006, R(0.010, 0.022), 0.005, 9, 0.004, hood=hood)
    for i in range(19):                                                                     # the back over that, from the crown
        a = half(98 + 164 * (i + R(0.0, 1.0)) / 19)
        k = i % 3
        s.lock((a * 0.92, R(52, 86)), (a + R(-10, 10), R(4, 24)), R(1.596, 1.612) if k == 0 else R(1.618, 1.642) if k == 1 else R(1.648, 1.680), R(0.030, 0.042), R(0.012, 0.015),
               R(0.012, 0.020), R(0.014, 0.034), R(0.006, 0.010), 13, R(0.010, 0.017), curl=R(1.0, 1.35), hood=hood)
    for sg in (-1, 1):                                                                      # the sides: forward and down over the ears
        for i in range(9):
            f = (i + R(0.1, 0.9)) / 9
            s.lock((sg * (40 + 70 * f), 60 + 22 * f), (sg * (70 + 50 * f + R(-5, 5)), R(12, 26)), R(1.612, 1.652), R(0.028, 0.038), R(0.012, 0.015), 0.014, R(0.010, 0.026), R(0.006, 0.010), 13,
                   R(0.008, 0.014), curl=R(0.95, 1.25))
        for i in range(5):                                                                  # and curls that stand off
            f = (i + R(0.1, 0.9)) / 5
            s.lock((sg * (60 + 46 * f), R(34, 52)), (sg * (74 + 40 * f + R(-6, 8)), R(6, 18)), R(1.636, 1.676), R(0.022, 0.030), 0.011, 0.014, R(0.018, 0.034), R(0.007, 0.010), 11, 0.013, curl=0.95)
    for i in range(9):                                                                      # the crown, laid straight back
        a = half(180 + 74 * ((i + R(0.1, 0.9)) / 9 * 2 - 1))
        s.lock((R(-60, 60), R(76, 88)), (a, R(24, 46)), R(1.655, 1.700), R(0.036, 0.046), 0.015, 0.012, R(0.010, 0.022), R(0.005, 0.008), 11, 0.013, curl=R(1.0, 1.4))
    for i in range(15):                                                                     # the top, thrown back off the brow
        a = -58 + 116 * (i + R(0.2, 0.8)) / 15
        s.lock((a, hairline_el(a) + R(0, 5)), (math.copysign(180 - 2.6 * abs(a) * R(0.5, 0.95), a), R(38, 60)), R(1.690, 1.725), R(0.030, 0.042), R(0.013, 0.016), R(0.016, 0.024), R(0.008, 0.020), R(0.005, 0.009), 13,
               0.008, curl=R(1.0, 1.4))
    for a0, a1, e1, zt in ((-30, -47, 32, 1.732), (-14, -27, 36, 1.748), (14, 29, 35, 1.744), (32, 49, 30, 1.722), (44, 62, 20, 1.690), (-46, -63, 20, 1.692)):       # a few that fall on the forehead
        s.lock((a0, hairline_el(a0) + 9), (a1, e1), zt, R(0.016, 0.022), 0.0085, 0.013, 0.006, 0.005, 10, 0.007, curl=0.6)
    for i in range(7):                                                                      # flyaways
        a = half(64 + 232 * (i + R(0.1, 0.9)) / 7)
        s.lock((a, R(50, 74)), (a + R(-8, 8), R(18, 38)), R(1.640, 1.700), R(0.012, 0.016), 0.007, 0.022, R(0.026, 0.044), R(0.008, 0.011), 12, 0.018, curl=0.90, hood=hood)
    s.cap()
    return s


def beard(head):
    """Short and full: one combed shell over the jaw with a ragged edge just past the chin, loose locks lying on it, and the moustache in two sweeps. (Locks alone look like the scales of a pine cone.) It stops short of the throat,
    so it needs no moving parts: the whole of it rides the head."""
    s = Locks(head, 303)
    R = s.R
    ay = -0.010

    def skin(az, z, off):
        a = math.radians(az)
        d = Vector((math.sin(a), -math.cos(a), 0))
        h = s.sk.bvh.ray_cast(Vector((0, ay, z)) + d * 0.25, -d, 0.30)
        q = h[0] if h[0] is not None else Vector((0, ay, z)) + d * 0.05
        return q + d * off
    out = lambda p: Vector((p.x, p.y - ay, -0.012)).normalized()
    top_z = lambda f: 1.612 + 0.056 * VR.S((f - 0.26) / 0.74)
    # the mass of it: one soft shell over the jaw, combed into ridges, its lower edge ragged and turned in under the chin
    NA, b = 66, len(s.P)
    prof = ((0.0, -0.002), (0.10, 0.005), (0.28, 0.0085), (0.50, 0.0105), (0.74, 0.0110), (0.92, 0.0095), (1.0, 0.0050), (0.93, -0.012))
    for i in range(NA + 1):
        az = -94 + 188 * i / NA
        f = min(1.0, abs(az) / 90)
        tp, bt = top_z(f) - (0.004 if f < 0.18 else 0) + 0.0022 * math.sin(i * 2.4), 1.573 + 0.058 * VR.S((f - 0.30) / 0.70)
        jag = 0.0052 * (i % 2) + 0.004 * math.sin(i * 1.7)
        thin = 1 - 0.45 * VR.S((f - 0.55) / 0.45)
        for k, (t, off) in enumerate(prof):
            z = tp + (bt + jag - tp) * t
            comb = 0.0016 * math.sin(i * 2.1 + 2.2 * t + math.sin(i * 0.9)) * math.sin(math.pi * min(1.0, t * 0.9))
            q = skin(az, max(z, 1.594), off * thin + comb)
            s.P.append(Vector((q.x, q.y, z)))
            u = abs((i / NA * 10) % 2 - 1)
            s.UV.append((0.76 + 0.23 * u, 0.96 - 0.88 * t))
    m = len(prof)
    for i in range(NA):
        for k in range(m - 1):
            s.F.append((b + i * m + k, b + i * m + k + 1, b + (i + 1) * m + k + 1, b + (i + 1) * m + k))
    # and locks lying on it: (how many, the root's height, how far each runs, how far it stands off, width)
    for n, dz, L, off, wd in ((14, -0.010, 0.034, 0.0118, 0.019), (13, 0.002, 0.030, 0.0118, 0.017)):
        for i in range(n):
            az = -84 + 168 * (i + R(0.1, 0.9)) / n
            f = abs(az) / 90
            s.cols = (2, 3) if 0.20 < f < 0.42 else (3,)
            tp, ln = top_z(f) + dz + R(-0.005, 0.005), L * (1.0 - 0.30 * f) * R(0.80, 1.20)
            ctl = [skin(az, tp, 0.002)]
            for k in range(1, 5):
                t = k / 4
                z = tp - ln * t
                q = skin(az * (1 - 0.05 * t) + R(-1.5, 1.5) * t, max(z, 1.594), off * (1 - 0.45 * VR.S((f - 0.55) / 0.45)) * math.sin(math.pi * (0.30 + 0.45 * t)))
                ctl.append(Vector((q.x, q.y, z)))
            s.strand(ctl, wd * R(0.8, 1.2), 0.0040, 0.0018, R(0, 6.28), R(0.045, 0.060), 6, out=out, tip=0.92)
    for sg in (-1, 1):                                                                      # the moustache
        for i in range(6):
            s.cols = (3, 3, 2) if i < 4 else (2,)
            x0 = 0.0030 + 0.0052 * i
            ctl = []
            for k in range(5):
                t = k / 4
                x = x0 + (0.036 - 0.35 * x0) * t
                z = 1.6425 - 0.0012 * i - (0.006 + 0.020 * t) * t - 0.002 * (i % 2)
                h = s.sk.bvh.ray_cast(Vector((sg * x, -0.30, z)), Vector((0, 1, 0)), 0.40)
                y = h[0].y if h[0] is not None else -0.09
                ctl.append(Vector((sg * x, y - (0.001 if k == 0 else 0.0066 - 0.002 * t), z)))
            s.strand(ctl, 0.0125, 0.0080, 0.0010, R(0, 6.28), 0.05, 6, out=lambda p: Vector((p.x * 0.6, -1, 0.1)).normalized(), tip=0.68)
    return s


def paint_locks(size=256):
    """villager_hair.py's strands, each quarter of the picture in its own colours."""
    a = H._paint_locks(size)
    m = np.clip((a @ np.array([0.30, 0.59, 0.11]) - 0.13) / 0.32, 0, 1)[..., None]
    out = np.zeros_like(a)
    q = size // 4
    ramps = (((0.105, 0.078, 0.058), (0.250, 0.184, 0.136), (0.400, 0.315, 0.245)), ((0.110, 0.082, 0.062), (0.285, 0.220, 0.170), (0.480, 0.405, 0.335)),
             ((0.185, 0.145, 0.112), (0.390, 0.322, 0.258), (0.590, 0.520, 0.440)), ((0.330, 0.298, 0.258), (0.500, 0.465, 0.415), (0.665, 0.635, 0.580)))
    for k, (d, i, l) in enumerate(np.array(ramps)):
        s = np.s_[:, k * q:(k + 1) * q]
        out[s] = np.where(m[s] < 0.5, d + (i - d) * m[s] * 2, i + (l - i) * (m[s] - 0.5) * 2)
    return np.clip(out, 0, 1)
