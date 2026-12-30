"""Hair for the extras: a combed shell over the skull, with a few solid locks lying on it to break the outline (locks alone cost ten times the triangles, and at a room's distance look the same).
All of it is laid in the men's head frame (heads.py LIFT), on the finished face. The lock maker is the one the heroes' hair was made with (../characters/).
Each style takes (h, q): h, the maker; q, the recipe. It returns nothing: the hair is in h.P, h.F, h.UV, drawn from one picture of four columns (`picture`).
"""
import math

import numpy as np
from mathutils import Matrix, Vector

import heads
import kit as K
import athena_mentor_head as MH  # noqa: E402
import odysseus_head as OH  # noqa: E402
import villager_hair as VR  # noqa: E402

half = lambda a: (a + 180) % 360 - 180
OUT = Vector((0, -1, 0))

# the edge of the hair: (direction from the face, height), degrees
LINES = {
    "man": [(0, 47), (24, 49), (42, 47), (57, 36), (68, 24), (80, 14), (92, 19), (112, 14), (128, -8), (150, -22), (180, -25)],
    "high": [(0, 60), (16, 58), (32, 66), (46, 58), (58, 40), (70, 26), (80, 16), (92, 20), (112, 15), (128, -8), (150, -22), (180, -25)],
    "bald": [(0, 86), (60, 82), (76, 52), (84, 32), (92, 26), (112, 24), (128, 10), (150, 8), (180, 10)],
    "woman": [(0, 48), (18, 46), (36, 42), (52, 32), (64, 18), (74, 6), (86, 8), (100, 10), (116, 2), (130, -14), (150, -26), (180, -28)],
    "child": [(0, 46), (24, 46), (42, 42), (57, 32), (68, 20), (80, 8), (92, 14), (112, 8), (128, -10), (150, -22), (180, -25)],
}
BALD_LOW = {"bald": [(0, 14), (60, 14), (72, 14), (80, 12), (92, 19), (112, 14), (128, -8), (150, -22), (180, -25)]}   # a bald man's hair is a band: this is its lower edge


class _V:
    def __init__(self, p, i):
        self.co, self.index = Vector(p), i


class _F:
    def __init__(self, f):
        self.vertices = [int(i) for i in f]


class _Head:                                                                         # what the lock maker reads of a Blender object
    def __init__(self, P, F):
        self.data = self
        self.vertices, self.polygons, self.matrix_world = [_V(p, i) for i, p in enumerate(P)], [_F(f) for f in F], Matrix.Identity(4)


class Hair(OH.Locks):
    cols = (0, 1, 1, 2)

    def __init__(self, P, F, seed, solid=None):
        super().__init__(_Head(P, F), seed)
        self.solid = solid                                                            # the body and clothes: what falls below the jaw lies outside them
        self.zmin = 9.0

    def strand(self, ctl, *a, **k):
        if self.solid is not None:
            ctl = [self.clear(p) for p in ctl]
        self.zmin = min(self.zmin, min(p.z for p in ctl))
        super().strand(ctl, *a, **k)

    def clear(self, p, gap=0.010):
        if p.z > 1.60:
            return p
        o = Vector((0, 0.030, p.z))
        d = p - o
        r = d.length
        d = d / max(r, 1e-6)
        h = self.solid.ray_cast(o + d * 0.30, -d, 0.30)[0]
        if h is None or (h - o).length - r > 0.10:
            return p
        return o + d * max(r, (h - o).length + gap)

    def shell(self, line, vol, NA=44, NE=8, jag=2.0, low=None, comb=0.0012, lift0=-0.003, twist=0.0):
        """one skin of hair from its edge to the crown. line: az -> el of the edge; vol(az, t): how far it stands off the skull, t from 0 at the edge to 1; low: a band's lower edge, `line` the upper"""
        b = len(self.P)
        e = lambda pts, az: float(np.interp(abs(az), *np.array(pts, float).T))
        for i in range(NA):
            az = 360.0 * i / NA - 180
            e0, e1 = (e(low, az), e(line, az)) if low else (e(line, az), 89.0)
            e0 += jag * ((i % 2) - 0.5) + jag * 0.5 * math.sin(i * 2.3)
            e1 = max(e1, e0 + 3)
            for j in range(NE + 1):
                t = j / NE
                s = t ** 1.25
                a = az + twist * (1 - t)
                off = lift0 * (1 - VR.S(t * 6)) + vol(az, t) * VR.S(t * 3.2) + comb * math.sin(i * 2.1 + 3 * t) * VR.S(t * 4) * (1 - t * t)
                if low:
                    off *= 1 - VR.S((t - 0.72) / 0.28)
                self.P.append(self.sk.at(self.sk.d(a, e0 + (e1 - e0) * s), off)[0])
                u = abs((i / NA * 12) % 2 - 1)
                self.UV.append((0.02 + 0.46 * u, 0.10 + 0.86 * t))
        for i in range(NA):
            k = (i + 1) % NA
            if low and abs(360.0 * (i + 0.5) / NA - 180) < 66:                            # no band over the brow
                continue
            for j in range(NE):
                self.F.append((b + i * (NE + 1) + j, b + k * (NE + 1) + j, b + k * (NE + 1) + j + 1, b + i * (NE + 1) + j + 1))

    def lay(self, a0, e0, a1, e1, width, thick, off, n=6, wave=0.003, tip=0.72, rise=0.0, fall=0.0):
        """a lock lying on the shell from one direction to another; fall: how far its end then drops"""
        ctl = []
        d0, d1 = self.sk.d(a0, e0), self.sk.d(a1, e1)
        w = max(1e-3, d0.angle(d1))
        for k in range(6):
            t = k / 5
            d = (d0 * math.sin((1 - t) * w) + d1 * math.sin(t * w)) / math.sin(w)
            ctl.append(self.sk.at(d, off * (0.55 + 0.45 * math.sin(math.pi * min(1, 0.2 + t))) + rise * math.sin(math.pi * t))[0])
        if fall:
            o = (ctl[-1] - self.sk.c)
            o = Vector((o.x, o.y, 0)).normalized()
            m = max(2, int(fall / 0.04))
            p = ctl[-1]
            for k in range(1, m + 1):
                ctl.append(p + Vector((0, 0, -fall * k / m)) + o * (0.006 * math.sin(math.pi * k / m)))
        self.strand(ctl, width, thick, wave, self.R(0, 6.28), self.R(0.08, 0.14), n, tip=tip, rise=0.1)

    def tube(self, pts, rad, sides=6, col=0, vscale=1.0, end=0.15):
        """a round rope through pts. rad(t)"""
        n = len(pts) - 1
        b = len(self.P)
        up = Vector((0, 0, 1))
        L = 0.0
        for i, p in enumerate(pts):
            t = i / n
            T = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
            s = T.cross(up if abs(T.z) < 0.9 else Vector((0, 1, 0))).normalized()
            m = s.cross(T)
            if i:
                L += (p - pts[i - 1]).length
            for k in range(sides):
                a = 2 * math.pi * k / sides
                self.P.append(p + (s * math.cos(a) + m * math.sin(a)) * rad(t))
                self.UV.append((col * 0.25 + 0.02 + 0.21 * abs(2 * k / sides - 1), 0.05 + 0.9 * abs((L * vscale * 6) % 2 - 1)))
        for i in range(n):
            for k in range(sides):
                a, c = b + i * sides + k, b + i * sides + (k + 1) % sides
                self.F.append((a, c, c + sides, a + sides))
        for i0, flip in ((0, True), (n, False)):
            f = [b + i0 * sides + k for k in range(sides)]
            f = f[::-1] if flip else f
            for k in range(1, sides - 1):
                self.F.append((f[0], f[k], f[k + 1]))

    def plait(self, pts, r0, r1, col=0):
        """three strands wound together, as one rope with a beaded outline"""
        c, L = VR.catmull(pts, max(6, int(sum((a - b).length for a, b in zip(pts, pts[1:])) / 0.011)))
        n = len(c) - 1
        pts2 = [self.clear(p, 0.014) if self.solid is not None else p for p in c]
        self.zmin = min(self.zmin, min(p.z for p in pts2))
        self.tube(pts2, lambda t: (r0 + (r1 - r0) * t) * (0.82 + 0.30 * abs(math.sin(t * n * math.pi / 2))) * (1 if t < 0.93 else 0.6), sides=6, col=col, vscale=4)

    def ball(self, c, r, squash=0.8, swirl=5, col=0, seed=0, axis=(0, 1, 0.25)):
        """a bun: a wound ball"""
        ax = Vector(axis).normalized()
        s = ax.cross(Vector((1, 0, 0))).normalized()
        m = ax.cross(s)
        b, NA, NE = len(self.P), 14, 7
        for i in range(NA):
            for j in range(NE + 1):
                t = j / NE
                th = math.pi * t
                a = 2 * math.pi * i / NA + 1.4 * t
                k = 1 + 0.07 * math.sin(swirl * 2 * math.pi * i / NA + 5 * t)
                self.P.append(Vector(c) + (s * math.cos(a) + m * math.sin(a)) * (r * k * math.sin(th)) + ax * (-r * squash * math.cos(th)))
                self.UV.append((col * 0.25 + 0.25 * abs((i / NA * 4) % 2 - 1), 0.05 + 0.9 * t))
        for i in range(NA):
            k = (i + 1) % NA
            for j in range(NE):
                self.F.append((b + i * (NE + 1) + j, b + k * (NE + 1) + j, b + k * (NE + 1) + j + 1, b + i * (NE + 1) + j + 1))

    def tris(self):
        F = []
        for f in self.F:
            for k in range(1, len(f) - 1):
                F.append((f[0], f[k], f[k + 1]))
        P, UV = np.array([p[:] for p in self.P], np.float64), np.array(self.UV, np.float64)
        F = np.array(F, int)
        a = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
        F = F[a > 1e-10]
        return P, F, UV[F]


# ------------------------------------------------------------------ the styles
def crop(h, q):
    """short, combed forward, a ragged fringe"""
    R, L = h.R, q["line"]
    v = q.get("vol", 1.0)
    h.shell(L, lambda az, t: v * (0.0085 + 0.006 * VR.S(t * 1.5)), jag=3.0)
    for i in range(13):
        a = -54 + 108 * (i + R(0.2, 0.8)) / 13
        e = float(np.interp(abs(a), *np.array(L, float).T))
        h.lay(a * 0.8, e + R(24, 32), a * 1.05 + R(-4, 4), e + R(-7, 0), R(0.024, 0.032), 0.008, 0.012 * v, n=5, tip=0.80)
    for i in range(14):
        a = half(70 + 220 * (i + R(0.1, 0.9)) / 14)
        h.lay(a * 0.9, R(56, 72), a + R(-8, 8), R(26, 40), R(0.026, 0.036), 0.008, 0.013 * v, n=5)


def swept(h, q):
    """a hand's length, thrown back off the brow"""
    R, L = h.R, q["line"]
    v = q.get("vol", 1.0)
    h.shell(L, lambda az, t: v * (0.010 + 0.010 * VR.S(t * 2) * (1.2 if abs(az) < 60 else 1.0)), jag=2.0)
    for i in range(12):
        a = -56 + 112 * (i + R(0.2, 0.8)) / 12
        e = float(np.interp(abs(a), *np.array(L, float).T))
        h.lay(a, e + 1, math.copysign(180 - 2.4 * abs(a) * R(0.6, 0.95), a), R(40, 58), R(0.028, 0.038), 0.010, 0.020 * v, n=7, rise=0.005 * v)
    for i in range(14):
        a = half(84 + 192 * (i + R(0.1, 0.9)) / 14)
        h.lay(a * 0.85, R(44, 66), a + R(-6, 6), R(-6, 14), R(0.028, 0.040), 0.010, 0.017 * v, n=6, fall=q.get("fall", 0.02) * R(0.6, 1.3))


def side(h, q):
    """parted on one side and combed over"""
    R, L = h.R, q["line"]
    v, sg = q.get("vol", 1.0), q.get("sg", 1)
    h.shell(L, lambda az, t: v * (0.010 + 0.007 * VR.S(t * 2)), jag=1.5)
    for i in range(12):                                                                # over the top, away from the parting
        f = (i + R(0.2, 0.8)) / 12
        h.lay(sg * (34 + 60 * f), 60 + 18 * f, -sg * (30 + 70 * f), 42 - 14 * f + R(-3, 3), R(0.030, 0.040), 0.010, 0.019 * v, n=7, rise=0.006 * v)
    for i in range(6):                                                                 # the short side
        f = (i + R(0.2, 0.8)) / 6
        h.lay(sg * (42 + 60 * f), 58 + 10 * f, sg * (68 + 50 * f), 24 + R(-4, 4), R(0.026, 0.034), 0.008, 0.014 * v, n=5)
    for i in range(8):
        a = half(110 + 140 * (i + R(0.1, 0.9)) / 8)
        h.lay(a * 0.9, R(50, 66), a, R(2, 14), R(0.030, 0.040), 0.009, 0.015 * v, n=5)


def curls(h, q):
    """tight curls: a knobbly shell and short wound ends"""
    R, L = h.R, q["line"]
    v = q.get("vol", 1.0)
    h.shell(L, lambda az, t: v * (0.012 + 0.012 * VR.S(t * 2.2)) + 0.0042 * math.sin(az * 0.42 + 7 * t) * math.sin(t * 19 + az * 0.21), NA=60, NE=12, jag=3.5, comb=0)
    n = int(60 * q.get("many", 1.0))
    for i in range(n):
        z = 1 - (i + 0.5) / n * 1.42
        el, az = math.degrees(math.asin(z)), half(i * 137.508 + R(-8, 8))
        e = float(np.interp(abs(az), *np.array(L, float).T))
        if el < e + 3:
            continue
        r = R(0.010, 0.014)
        d = h.sk.d(az, el)
        p, m = h.sk.at(d, v * (0.018 + 0.006 * VR.S((el - e) / 30)))
        s = m.cross(Vector((0, 0, 1)) if abs(m.z) < 0.9 else Vector((0, 1, 0))).normalized()
        w = m.cross(s)
        ph, sg = R(0, 6.28), 1 if h.rng.random() < 0.5 else -1
        ctl = [p + s * (r * (1 - 0.5 * k / 4) * math.cos(ph + sg * 1.5 * k)) + w * (r * (1 - 0.5 * k / 4) * math.sin(ph + sg * 1.5 * k)) + m * (0.0015 * k - 0.004) for k in range(5)]
        h.strand(ctl, R(0.018, 0.024), 0.014, 0, 0, 1.0, 5, tip=0.5)


def ring(h, q):
    """bald on top: a band of hair from temple to temple round the back"""
    R = h.R
    v = q.get("vol", 1.0)
    h.shell(LINES["bald"], lambda az, t: v * 0.012 * VR.S((abs(az) - 66) / 12), low=BALD_LOW["bald"], NA=48, NE=6, jag=2.5, lift0=-0.004)
    for i in range(18):
        a = half(84 + 192 * (i + R(0.1, 0.9)) / 18)
        h.lay(a, R(22, 28) if abs(a) > 110 else R(28, 40), a + R(-6, 6), R(-12, 6) if abs(a) > 116 else R(18, 24), R(0.024, 0.034), 0.009, 0.013 * v, n=5, fall=0.010 * R(0.4, 1.4))


def back(h, q):
    """long, drawn back and tied at the nape, a tail behind"""
    R, L = h.R, q["line"]
    h.shell(L, lambda az, t: 0.0075 + 0.006 * VR.S(t * 2), jag=1.0, comb=0.0016)
    for i in range(12):
        a = -78 + 156 * (i + R(0.2, 0.8)) / 12
        e = float(np.interp(abs(a), *np.array(L, float).T))
        h.lay(a, e + 2, math.copysign(176 - 0.12 * abs(a), a), R(-6, 8), R(0.022, 0.030), 0.007, 0.012, n=8, tip=0.4)
    c = h.sk.at(h.sk.d(180, -14), 0.012)[0]
    n = q.get("tail", 0.16)
    for i in range(4):
        x = (i - 1.5) * 0.008
        h.strand([c + Vector((x * 0.4, -0.004, 0.004)), c + Vector((x, 0.014, -0.010)), c + Vector((x * 1.6, 0.018, -0.45 * n)), c + Vector((x * 1.2, 0.012, -n * R(0.85, 1.1)))], 0.026, 0.016, 0.004, R(0, 6), 0.10, 7, tip=0.8)


def _part(h, q, off=0.0095, sweep=1.0, e1=(2, 16), fall=0.0, n=13):
    """combed down either side of a middle parting: the start of most of the women's hair"""
    R, L = h.R, q["line"]
    v = q.get("vol", 1.0)
    h.shell(L, lambda az, t: v * (off + 0.005 * VR.S(t * 1.6)) * (1 - 0.35 * VR.S((14 - abs(az)) / 12) * VR.S((t - 0.1) * 4)), jag=0.8, comb=0.0016)
    for sg in (-1, 1):
        for i in range(n):
            f = (i + R(0.2, 0.8)) / n
            h.lay(sg * (4 + 150 * f * f), 54 + 34 * math.sin(math.pi * min(1, f * 1.1) * 0.5), sg * (58 + 100 * f * sweep), R(*e1) + 14 * (1 - f), R(0.026, 0.034), 0.0075, (off + 0.006) * v, n=6, fall=fall * R(0.75, 1.1), wave=0.003 + 0.02 * fall, tip=0.55)


def bun(h, q):
    """parted, drawn back into a bun: low (height 0) or on the crown (1)"""
    _part(h, q, e1=(-6, 8), sweep=1.1)
    k = q.get("height", 0.0)
    d = h.sk.d(180, -8 + 52 * k)
    c = h.sk.at(d, 0.024)[0]
    h.ball(c, q.get("size", 1.0) * 0.040, axis=(0, d.y, d.z + 0.1), col=0)


def loose(h, q):
    """parted, loose over the shoulders"""
    _part(h, q, off=0.012, e1=(0, 10), fall=q.get("fall", 0.16))
    R = h.R
    for i in range(12):
        a = half(112 + 136 * (i + R(0.1, 0.9)) / 12)
        h.lay(a, R(30, 60), a + R(-5, 5), R(-4, 8), R(0.036, 0.046), 0.012, 0.016, n=9, fall=q.get("fall", 0.16) * R(0.85, 1.15), wave=0.007, tip=0.6)


def bob(h, q):
    """parted, cut at the jaw"""
    _part(h, q, off=0.012, e1=(0, 8), fall=0.050)
    R = h.R
    for i in range(12):
        a = half(104 + 152 * (i + R(0.1, 0.9)) / 12)
        h.lay(a, R(30, 60), a + R(-4, 4), R(-2, 6), R(0.034, 0.044), 0.012, 0.016, n=6, fall=0.050 * R(0.9, 1.1), wave=0.003, tip=0.35)


def plait(h, q):
    """one thick plait: down the back, or forward over a shoulder (over: -1 or 1)"""
    _part(h, q, e1=(-8, 6), sweep=1.1)
    o, n = q.get("over", 0), q.get("tail", 0.28)
    c = h.sk.at(h.sk.d(180 - 30 * o if o else 180, -20), 0.008)[0]
    if o:
        pts = [c, c + Vector((o * 0.030, 0.008, -0.030)), Vector((o * 0.105, 0.020, 1.500)), Vector((o * 0.105, -0.070, 1.450)), Vector((o * 0.085, -0.115, 1.450 - n * 0.45)), Vector((o * 0.080, -0.120, 1.450 - n * 0.8))]
    else:
        pts = [c, c + Vector((0, 0.022, -0.030)), Vector((0, 0.115, 1.52)), Vector((0, 0.13, 1.52 - n * 0.5)), Vector((0, 0.13, 1.52 - n))]
    h.plait(pts, 0.021, 0.012)


def crown(h, q):
    """a plait wound round the head"""
    _part(h, q, e1=(-4, 10), sweep=1.1)
    pts = [h.sk.at(h.sk.d(a, 45 - 14 * math.cos(math.radians(a)) + (6 if abs(a) < 60 else 0)), 0.020)[0] for a in range(-180, 181, 20)]
    z, h.solid = h.solid, None
    h.plait(pts, 0.0155, 0.0155)
    h.solid = z


def pigtails(h, q):
    """two plaits, one behind each ear"""
    _part(h, q, off=0.010, e1=(-4, 8), sweep=0.72)
    n = q.get("tail", 0.16)
    for sg in (-1, 1):
        c = h.sk.at(h.sk.d(sg * 116, -10), 0.012)[0]
        h.plait([c, c + Vector((sg * 0.024, 0.004, -0.016)), c + Vector((sg * 0.034, 0.0, -0.45 * n)), c + Vector((sg * 0.026, -0.004, -n))], 0.0175, 0.0100)


def mop(h, q):
    """a child's thick mop, over the brow and the tops of the ears"""
    R, L = h.R, q["line"]
    v = q.get("vol", 1.0)
    h.shell(L, lambda az, t: v * (0.015 + 0.010 * VR.S(t * 1.6)), jag=4.0)
    for i in range(12):
        a = -58 + 116 * (i + R(0.2, 0.8)) / 12
        e = float(np.interp(abs(a), *np.array(L, float).T))
        h.lay(a * 0.6 + R(-8, 8), e + R(28, 36), a * 1.1 + R(-6, 6), e + R(-14, -7), R(0.026, 0.036), 0.011, 0.020 * v, n=6, tip=0.82)
    for i in range(18):
        a = half(62 + 236 * (i + R(0.0, 1.0)) / 18)
        h.lay(a * 0.85, R(48, 76), a + R(-10, 10), R(6, 26), R(0.030, 0.042), 0.011, 0.022 * v, n=6, wave=0.005, fall=0.012 * R(0.3, 1.6))


STYLES = {f.__name__: f for f in (crop, swept, side, curls, ring, back, bun, loose, bob, plait, crown, pigtails, mop)}


def under(h, q):
    """what shows below a hat or a scarf: the shell alone, close"""
    h.shell(q["line"], lambda az, t: 0.006, NA=36, NE=5, jag=2.0)


STYLES["under"] = under


# ------------------------------------------------------------------ beards
def beard(P, F, q):
    """kind: short (close to the jaw), full, long. A combed shell with a ragged edge, a few locks on it, the moustache"""
    kind = q["beard"]
    h = Hair(P, F, int(q.get("seed", 1)) + 50)
    h.cols = (2, 3)
    R, ay = h.R, -0.010
    drop, thick = {"short": (0.0, 0.75), "full": (0.012, 1.15), "long": (0.075, 1.3), "tash": (0, 0)}[kind]

    def skin(az, z, off):
        a = math.radians(az)
        d = Vector((math.sin(a), -math.cos(a), 0))
        hit = h.sk.bvh.ray_cast(Vector((0, ay, z)) + d * 0.25, -d, 0.30)[0]
        return (hit if hit is not None else Vector((0, ay, z)) + d * 0.05) + d * off
    out = lambda p: Vector((p.x, p.y - ay, -0.012)).normalized()
    top_z = lambda f: 1.612 + 0.056 * VR.S((f - 0.26) / 0.74)
    if kind != "tash":
        NA, b = 40, len(h.P)
        prof = ((0.0, -0.002), (0.14, 0.006), (0.36, 0.0095), (0.66, 0.0110), (0.90, 0.0095), (1.0, 0.0045), (0.93, -0.012))
        for i in range(NA + 1):
            az = -94 + 188 * i / NA
            f = min(1.0, abs(az) / 90)
            tp = top_z(f) - (0.004 if f < 0.18 else 0) + 0.0022 * math.sin(i * 2.4)
            bt = 1.573 + 0.058 * VR.S((f - 0.30) / 0.70) - drop * (1 - VR.S(f / 0.62)) - 0.25 * drop * (1 - f)
            jag = 0.0052 * (i % 2) + 0.004 * math.sin(i * 1.7)
            thin = (1 - 0.45 * VR.S((f - 0.55) / 0.45)) * thick
            for t, off in prof:
                z = tp + (bt + jag - tp) * t
                comb = 0.0016 * math.sin(i * 2.1 + 2.2 * t + math.sin(i * 0.9)) * math.sin(math.pi * min(1.0, t * 0.9))
                p = skin(az, max(z, 1.594), (off if off > 0 else off * (1 + drop * 14)) * thin + comb)
                k = VR.S((1.594 - z) / 0.08)
                h.P.append(Vector((p.x * (1 - 0.35 * k), p.y + 0.010 * k, z)))
                h.UV.append((0.51 + 0.48 * abs((i / NA * 10) % 2 - 1), 0.96 - 0.88 * t))
        m = len(prof)
        for i in range(NA):
            for k in range(m - 1):
                h.F.append((b + i * m + k, b + i * m + k + 1, b + (i + 1) * m + k + 1, b + (i + 1) * m + k))
        for i in range(10):
            az = -76 + 152 * (i + R(0.1, 0.9)) / 10
            f = abs(az) / 90
            tp, ln = top_z(f) + R(-0.012, 0.0), (0.034 + drop * (1 - f)) * (1.0 - 0.30 * f) * R(0.8, 1.15)
            ctl = []
            for k in range(5):
                t = k / 4
                z = tp - ln * t
                p = skin(az * (1 - 0.05 * t), max(z, 1.594), (0.003 if k == 0 else 0.0125 * thick * (1 - 0.45 * VR.S((f - 0.55) / 0.45)) * math.sin(math.pi * (0.30 + 0.45 * t))))
                kk = VR.S((1.594 - z) / 0.08)
                ctl.append(Vector((p.x * (1 - 0.35 * kk), p.y + 0.010 * kk, z)))
            h.strand(ctl, R(0.015, 0.022), 0.0045, 0.0018, R(0, 6.28), 0.05, 5, out=out, tip=0.90)
    for sg in (-1, 1):
        for i in range(3 if kind == "short" else 4):
            x0 = 0.0035 + 0.0080 * i
            ctl = []
            for k in range(4):
                t = k / 3
                x = x0 + (0.036 - 0.35 * x0) * t
                z = 1.6425 - 0.0014 * i - (0.006 + 0.020 * t) * t
                y = h.sk.bvh.ray_cast(Vector((sg * x, -0.30, z)), Vector((0, 1, 0)), 0.40)[0]
                y = y.y if y is not None else -0.09
                ctl.append(Vector((sg * x, y - (0.001 if k == 0 else 0.0060 - 0.002 * t), z)))
            h.strand(ctl, 0.0130, 0.0075, 0.0010, R(0, 6.28), 0.05, 5, out=lambda p: Vector((p.x * 0.6, -1, 0.1)).normalized(), tip=0.68)
    return h


_lum = None


def picture(colour, beard_colour, grey=0.0, size=256, seed=3):
    """four columns of strands: 0 and 1 the hair, 2 between the two, 3 the beard. grey: how many strands have gone white"""
    global _lum
    if _lum is None:
        a = K.lum(MH._paint_locks(size))
        _lum = np.clip((a - 0.13) / 0.32, 0, 1)
    c0, c1 = np.asarray(colour), np.asarray(beard_colour)
    q = size // 4
    out = np.zeros((size, size, 3))
    r = np.random.default_rng(seed)
    st = np.repeat(r.random(size // 2), 2)[None, :] + 0.10 * np.sin(np.arange(size)[:, None] / 17 + np.arange(size)[None, :] / 5)
    for k, (c, t) in enumerate(((c0, 0.92), (c0, 1.05), (c0 * 0.55 + c1 * 0.45, 1.0), (c1, 1.05))):
        s = np.s_[:, k * q:(k + 1) * q]
        m = _lum[s][..., None]
        base = np.asarray(c) * t
        d, l = base * 0.50, np.minimum(1, base * 1.42 + 0.025)
        v = np.where(m < 0.5, d + (base - d) * m * 2, base + (l - base) * (m - 0.5) * 2)
        g = K.S((grey * 1.25 - st[s]) / 0.16)[..., None]
        out[s] = v * (1 - g) + (0.34 + 0.46 * m) * np.array([1.0, 0.975, 0.93]) * g
    return np.clip(out, 0, 1)
