"""Penelope's hair and the fine lines of her face (build_penelope.py).

Her hair is drawn loosely BACK from a soft parting: a full body (shape), waving locks lying on it (waves), a coiled bun, and the hairs that have come loose (wisps). Every lock starts at the hairline and runs over the skull
to one place low at the back, where the bun sits, so the locks themselves show which way it was combed.
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import athena_goddess_body as B
import athena_goddess_hair as H
import athena_goddess_paint as P

BUN = np.array([0.0, 0.104, -0.008])                                              # off the middle of the skull (H.SK): where every lock is going
SEAT = Vector((0.0, 0.132, 1.645))                                               # the middle of the bun
SIZE = (0.060, 0.047, 0.057)
# her hairline from the middle of her brow to the nape, off H.SK: a soft M, and over the tops of her ears
EDGE = [(0.000, -0.091, 0.061), (0.012, -0.089, 0.066), (0.030, -0.084, 0.063), (0.046, -0.073, 0.049), (0.059, -0.058, 0.028), (0.068, -0.040, 0.008), (0.078, -0.016, -0.002), (0.084, 0.006, -0.001), (0.084, 0.030, -0.006),
        (0.076, 0.052, -0.030), (0.062, 0.070, -0.056), (0.042, 0.088, -0.067), (0.020, 0.095, -0.070), (0.000, 0.096, -0.071)]
HALF, NV = 34, 11
TAU = 2 * math.pi


def slerp(a, b, t):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    w = math.acos(max(-1, min(1, a @ b)))
    return (math.sin((1 - t) * w) * a + math.sin(t * w) * b) / max(1e-6, math.sin(w))


def shape(hit):
    """the body of her hair, columns from the hairline to the bun: full, loose, parted softly in the middle. The locks lie on it"""
    e = np.array(EDGE)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]
    q = np.linspace(0, t[-1], HALF + 1)
    one = np.stack([np.interp(q, t, e[:, k]) for k in range(3)], 1)
    loop = np.concatenate([one, (one[1:-1] * [-1, 1, 1])[::-1]])                 # by her left to the nape and back by her right
    N = len(loop)
    at = np.arange(N) / N
    ph = 2.2 * np.sin(at * TAU * 3 + 0.5) + 1.3 * np.sin(at * TAU * 7 + 2)       # her waves do not run in step
    V = np.zeros((N, NV, 3))
    for i in range(N):
        a = loop[i]
        up = np.clip((a[2] + 0.02) / 0.05, 0, 1)                                 # the locks from her temples go up over the ear before they go back
        low = np.clip((a[2] + 0.055) / 0.07, 0, 1)
        reach = 0.74 + 0.12 * low
        for j in range(NV):
            f = j / (NV - 1)
            d = slerp(a, BUN, f * reach)
            d = d + np.array([0, 0, 0.16 * up * math.sin(math.pi * f) * abs(a[0]) / 0.08])
            d[0] += 0.10 * d[0] / 0.09 * np.clip(d[2], 0, 1) * math.sin(math.pi * f) * low      # swept out to the sides
            full = math.sin(math.pi * min(1, 0.05 + 0.77 * f)) ** 0.7
            hgt = np.clip(d[2] / np.linalg.norm(d), 0, 1)
            lift = 0.0030 + (0.0165 + 0.0065 * hgt) * full
            lift += 0.0030 * math.sin(TAU * 2.1 * f + ph[i]) * min(1, 4 * f)
            lift *= 0.55 + 0.45 * low
            lift -= 0.0075 * math.exp(-(d[0] / 0.010) ** 2) * hgt * max(0, 1 - 1.7 * f)      # the parting, lost at the crown
            if j == 0:
                lift = -0.0015
            v = np.array(hit(d, lift)[:])
            wide = np.interp(v[2] - H.SK[2], [-0.06, -0.03, -0.012, 0.03, 0.06], [0.072, 0.082, 0.094, 0.094, 0.098])
            if abs(v[0]) > wide:                                                 # the ray met her ear, not her head
                v[0] = math.copysign(wide + 0.10 * (abs(v[0]) - wide), v[0])
            V[i, j] = v
    return V


class Over:
    """places on the body of her hair: u once round the hairline (0 the middle of her brow, 0.5 the nape), f from the hairline to the bun"""

    def __init__(self, V):
        self.V = V
        du = np.roll(V, -1, 0) - np.roll(V, 1, 0)
        dv = np.gradient(V, axis=1)
        n = np.cross(du, dv)
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
        out = V - np.array(H.SK)
        n *= np.sign((n * out).sum(2, keepdims=True))
        n[:, 0] = n[:, 1]
        self.n = n

    def at(self, u, f):
        N = len(self.V)
        u, f = np.asarray(u, float) % 1 * N, np.clip(f, 0, 1) * (NV - 1)
        i, j = np.floor(u).astype(int) % N, np.minimum(np.floor(f).astype(int), NV - 2)
        a, b = (u - np.floor(u))[:, None], (f - j)[:, None]
        k = (i + 1) % N
        g = lambda A: (A[i, j] * (1 - a) + A[k, j] * a) * (1 - b) + (A[i, j + 1] * (1 - a) + A[k, j + 1] * a) * b
        n = g(self.n)
        return g(self.V), n / np.linalg.norm(n, axis=1, keepdims=True)


class Locks:
    """flat locks of hair, open underneath: a ridge and two edges that lie in what is below them. Four triangles a step"""

    def __init__(self, seed):
        self.V, self.F, self.U = [], [], []
        self.rng = np.random.default_rng(seed)

    def add(self, p, n, width, thick, sink=0.0015, grey=None):
        m = len(p)
        t = np.linspace(0, 1, m)
        tg = np.gradient(p, axis=0)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        n = n - tg * (n * tg).sum(1, keepdims=True)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        sd = np.cross(tg, n)
        w = (width * np.interp(t, [0, 0.12, 0.6, 1], [0.45, 0.9, 1.0, 0.25]))[:, None] / 2
        h = (thick * np.interp(t, [0, 0.12, 0.8, 1], [0.35, 1, 1, 0.2]))[:, None]
        lean = self.rng.uniform(-0.35, 0.35)
        b = len(self.V)
        self.V += np.stack([p - sd * w - n * sink, p + sd * w * lean + n * h, p + sd * w - n * sink], 1).reshape(-1, 3).tolist()
        c = self.rng.uniform(0.06, 0.94) if grey is None else grey
        hw = 0.055
        for i in range(m - 1):
            for k in (0, 1):
                a = b + i * 3 + k
                self.F.append((a, a + 1, a + 4, a + 3))
                self.U.append([P.at("plait", c + hw * (x - 1), 1 - y) for x, y in ((k, t[i]), (k + 1, t[i]), (k + 1, t[i + 1]), (k, t[i + 1]))])

    def ribbon(self, p, n, width):
        """a few hairs together: one flat strip that turns as it goes"""
        m = len(p)
        t = np.linspace(0, 1, m)
        tg = np.gradient(p, axis=0)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        n = np.broadcast_to(n, p.shape)
        sd = np.cross(tg, n)
        sd /= np.maximum(np.linalg.norm(sd, axis=1, keepdims=True), 1e-6)
        a = np.linspace(0, 1.2, m)[:, None]
        sd = sd * np.cos(a) + np.cross(tg, sd) * np.sin(a)
        w = (width * np.interp(t, [0, 0.15, 0.5, 1], [0.7, 1, 0.75, 0.08]))[:, None] / 2
        b = len(self.V)
        self.V += np.stack([p - sd * w, p + sd * w], 1).reshape(-1, 3).tolist()
        c = self.rng.uniform(0.05, 0.95)
        for i in range(m - 1):
            q = b + 2 * i
            self.F.append((q, q + 1, q + 3, q + 2))
            self.U.append([P.at("wisp", 0.5 * c + 0.05 * x, 1 - y) for x, y in ((0, t[i]), (1, t[i]), (1, t[i + 1]), (0, t[i + 1]))])

    def mesh(self, name):
        o = B.new_mesh(name, np.array(self.V), self.F)
        lay = o.data.uv_layers.new(name="UVMap")
        for p in o.data.polygons:
            for l, a in zip(p.loop_indices, self.U[p.index]):
                lay.data[l].uv = a
        return o


def cap(V):
    N = len(V)
    F, U = [], []
    for i in range(N):
        k = (i + 1) % N
        for j in range(NV - 1):
            f = (i * NV + j, i * NV + j + 1, k * NV + j + 1, k * NV + j)
            F.append(f[::-1])
            uv = [(i / N, 1 - j / (NV - 1)), (i / N, 1 - (j + 1) / (NV - 1)), ((i + 1) / N, 1 - (j + 1) / (NV - 1)), ((i + 1) / N, 1 - j / (NV - 1))]
            U.append([P.at("cap", *p) for p in uv][::-1])
    o = B.new_mesh("Penelope_HairCap", V.reshape(-1, 3), F)
    lay = o.data.uv_layers.new(name="UVMap")
    for p in o.data.polygons:
        for l, a in zip(p.loop_indices, U[p.index]):
            lay.data[l].uv = a
    return o


def waves(V):
    """the locks that show: from the hairline over the body of her hair to the bun, each with its own wave, none quite beside the next"""
    S, L = Over(V), Locks(23)
    r = L.rng
    way = lambda u: np.sign((u + 0.5) % 1 - 0.5)                                 # her left or her right
    n = 40
    for i in range(n):
        u = (i + 0.5 + r.uniform(-0.30, 0.30)) / n
        side = min(u, 1 - u)
        nape = side > 0.34
        t = np.linspace(0, 1, 16)
        f = r.uniform(0.0, 0.05) + t * r.uniform(0.86, 0.98)
        amp = r.uniform(0.007, 0.013) * (0.5 if nape else 1)
        wave = amp * np.sin(TAU * r.uniform(1.1, 1.7) * t + r.uniform(0, 6.3)) * np.interp(t, [0, 0.2, 1], [0.3, 1, 0.8])
        p, m = S.at(u + wave + way(u) * 0.020 * np.sin(math.pi * t) * (side < 0.12), f)
        off = np.interp(t, [0, 0.1, 0.5, 0.9, 1], [-0.001, 0.0008, 0.0024, 0.0010, -0.005]) + 0.0016 * np.sin(TAU * 1.6 * t + r.uniform(0, 6.3)) * (t > 0.05)
        L.add(p + m * off[:, None], m, r.uniform(0.012, 0.023) * (0.85 if nape else 1), r.uniform(0.0034, 0.0056))
    for i in range(11):                                                          # shorter ones that start further back
        u = r.uniform(-0.30, 0.30)
        t = np.linspace(0, 1, 13)
        f = r.uniform(0.15, 0.35) + t * r.uniform(0.45, 0.60)
        p, m = S.at(u + r.uniform(0.005, 0.010) * np.sin(TAU * r.uniform(0.7, 1.1) * t + r.uniform(0, 6.3)), f)
        L.add(p + m * (0.0070 * np.sin(math.pi * t) ** 0.7 - 0.0045)[:, None], m, r.uniform(0.009, 0.014), 0.0036)
    return L.mesh("Penelope_Locks")


def bun(tubes):
    """a loose knot of coiled locks over a dark core, no two wound alike"""
    L = Locks(9)
    r = L.rng
    c, R = np.array(SEAT), np.array(SIZE)
    k, m = 12, 7                                                                 # the core
    b = len(L.V)
    for j in range(m):
        a = math.pi * j / (m - 1)
        for i in range(k):
            q = TAU * i / k
            L.V.append((c + R * 0.86 * np.array([math.sin(a) * math.cos(q), math.cos(a), math.sin(a) * math.sin(q)])).tolist())
    for j in range(m - 1):
        for i in range(k):
            L.F.append((b + j * k + i, b + j * k + (i + 1) % k, b + (j + 1) * k + (i + 1) % k, b + (j + 1) * k + i))
            L.U.append([P.at("plait", 0.40 + 0.02 * x, 0.1 + 0.1 * y) for x, y in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
    # coils: (where the coil's middle looks, how wide it is, where it starts, how far round it goes)
    coils = [((0.05, 0.9, 0.10), 1.18, 0.0, 5.2), ((-0.25, 0.9, -0.15), 1.05, 2.0, 5.0), ((0.35, 0.8, 0.30), 0.80, 4.0, 5.0), ((-0.45, 0.8, 0.35), 0.72, 1.0, 5.2), ((0.10, 0.9, -0.55), 0.74, 3.0, 5.0), ((-0.05, 1.0, 0.10), 0.42, 5.0, 5.6),
             ((0.75, 0.5, -0.25), 0.62, 0.5, 5.0), ((-0.80, 0.5, -0.20), 0.60, 2.5, 5.0), ((0.05, 0.5, 0.95), 0.62, 1.5, 5.0), ((0.55, 0.9, -0.05), 0.40, 2.0, 5.5), ((-0.40, 0.9, -0.55), 0.46, 0.3, 5.5)]
    for ax, wide, a0, turn in coils:
        ax = np.array(ax) / np.linalg.norm(ax)
        e = np.cross(ax, [0.3, 0.1, 0.9])
        e /= np.linalg.norm(e)
        g = np.cross(ax, e)
        t = np.linspace(0, 1, 12)
        a = a0 + turn * t
        w = wide * (1 - 0.22 * t) * (1 + 0.07 * np.sin(3 * a + a0))
        d = ax * np.cos(w)[:, None] + (e * np.cos(a)[:, None] + g * np.sin(a)[:, None]) * np.sin(w)[:, None]
        p = c + d * R * (0.93 + 0.05 * np.sin(2 * a + a0) + 0.07 * (wide < 0.7) * np.sin(math.pi * t))[:, None]
        L.add(p, d / R / np.linalg.norm(d / R, axis=1, keepdims=True), r.uniform(0.019, 0.026) * (0.8 if wide < 0.5 else 1), r.uniform(0.0065, 0.0090), sink=0.004)
    return L.mesh("Penelope_Bun")


def wisps(V, hit):
    """soft curling hairs that have come loose: at her temples, before and behind her ears, at her nape, over the crown and round the bun"""
    L = Locks(11)
    r = L.rng
    sk = np.array(H.SK)
    # start and end off the skull, how far off the skin at the end, breadth, how much it curls, for one side
    sets = [((0.050, -0.070, 0.044), (0.068, -0.052, -0.020), 0.012, 0.0024, 0.0085), ((0.056, -0.062, 0.034), (0.076, -0.036, -0.058), 0.013, 0.0021, 0.0100), ((0.062, -0.050, 0.020), (0.080, -0.024, -0.078), 0.015, 0.0022, 0.0105),
            ((0.066, -0.044, 0.012), (0.074, -0.030, -0.040), 0.009, 0.0020, 0.0080), ((0.078, 0.046, -0.030), (0.078, 0.034, -0.098), 0.012, 0.0032, 0.0070),
            ((0.066, 0.064, -0.050), (0.064, 0.060, -0.112), 0.010, 0.0030, 0.0070), ((0.072, -0.030, 0.010), (0.092, -0.014, -0.030), 0.020, 0.0028, 0.0090), ((0.080, 0.010, 0.004), (0.090, 0.030, -0.075), 0.018, 0.0030, 0.0090), ((0.058, -0.060, 0.034), (0.086, -0.044, -0.004), 0.016, 0.0026, 0.0070), ((0.040, 0.088, -0.062), (0.040, 0.082, -0.104), 0.008, 0.0028, 0.0060), ((0.014, 0.094, -0.066), (0.020, 0.088, -0.108), 0.008, 0.0028, 0.0060)]
    for s in (1, -1):
        for a, b, off, w, curl in sets:
            a, b = np.array(a) + r.normal(0, 0.002, 3), np.array(b) + r.normal(0, 0.006, 3)
            t = np.linspace(0, 1, 15)
            ph, turns = r.uniform(0, 6.3), r.uniform(1.2, 2.0)
            pts = []
            for q in t:
                d = a * (1 - q) + b * q
                k = curl * min(1, 2.5 * q)
                side = k * math.sin(TAU * turns * q + ph) - k * math.sin(ph) * (1 - q)
                h = hit((d[0] * s, d[1], max(d[2], -0.070)), 0.002 + off * q + 0.6 * k * (1 + math.cos(TAU * turns * q + ph)))
                pts.append([h.x, h.y + side, h.z + min(0, d[2] + 0.070)])
            pts = np.array(pts)
            for _ in range(3):                                                   # hair does not turn corners
                pts[1:-1] = (pts[:-2] + 2 * pts[1:-1] + pts[2:]) / 4
            L.ribbon(pts, np.array([s * 0.8, -0.6 if a[1] < 0 else 0.6, 0]), w)
    S = Over(V)
    for i in range(9):                                                           # over the crown
        u, f0 = r.uniform(-0.22, 0.22), r.uniform(0.1, 0.5)
        t = np.linspace(0, 1, 8)
        p, m = S.at(u + r.uniform(-0.03, 0.03) * t, f0 + t * 0.32)
        L.ribbon(p + m * (-0.002 + r.uniform(0.006, 0.009) * np.sin(math.pi * t) ** 0.6)[:, None], np.cross(m, np.gradient(p, axis=0)), 0.0020)
    c, R = np.array(SEAT), np.array(SIZE)
    for k in range(7):                                                           # and out of the bun
        a = TAU * (k + r.uniform(0, 0.8)) / 7
        t = np.linspace(0, 1, 8)
        q = a + r.choice([-1, 1]) * 1.1 * t
        d = np.stack([np.cos(q), 0.25 + 0 * q, np.sin(q)], 1)
        L.ribbon(c + d * R * (0.98 + 0.17 * np.sin(math.pi * 0.75 * t))[:, None], np.array([0, 1, 0]), 0.0028)
    return L.mesh("Penelope_Wisps")


def hair(ho, tubes, set_weights):
    bv, hit = H.skull(ho)
    V = shape(hit)
    out = [cap(V), waves(V), bun(tubes), wisps(V, hit)]
    for o in out:
        set_weights(o, lambda i, p: {"Head": 1.0})
    return out


# ------------------------------------------------------------------ the years
# lines on her face, (x, z) from the front, one side: strength, breadth, points
EASE = 0.60                                                                      # of the strengths below: at 1 she is past sixty
LINES = [(0.95, 2.8, [(0.0555, 1.6600), (0.0610, 1.6630), (0.0665, 1.6680)]), (1.00, 2.8, [(0.0560, 1.6560), (0.0625, 1.6560), (0.0685, 1.6580)]), (0.95, 2.8, [(0.0550, 1.6520), (0.0610, 1.6490), (0.0665, 1.6465)]),
         (0.70, 2.6, [(0.0530, 1.6480), (0.0580, 1.6430), (0.0620, 1.6380)]),                                                     # crow's feet
         (0.85, 3.4, [(0.0175, 1.6450), (0.0260, 1.6385), (0.0380, 1.6370), (0.0480, 1.6420)]), (0.55, 3.2, [(0.0200, 1.6400), (0.0280, 1.6325), (0.0380, 1.6300)]),      # under the eye
         (0.95, 4.4, [(0.0165, 1.6170), (0.0225, 1.6090), (0.0270, 1.6000), (0.0295, 1.5930)]), (0.32, 3.6, [(0.0290, 1.5800), (0.0305, 1.5740), (0.0305, 1.5680)]),      # from the nose to the mouth's corner and below it
         (0.42, 3.4, [(0.0000, 1.6985), (0.0140, 1.7000), (0.0300, 1.6985), (0.0420, 1.6950)]), (0.48, 3.4, [(0.0000, 1.7070), (0.0150, 1.7080), (0.0340, 1.7060)]), (0.34, 3.2, [(0.0020, 1.7155), (0.0140, 1.7165), (0.0260, 1.7150)]),
         (0.55, 2.8, [(0.0062, 1.6790), (0.0070, 1.6850), (0.0060, 1.6910)]),                                                     # between the brows
         (0.40, 2.4, [(0.0060, 1.6005), (0.0070, 1.5965)]), (0.40, 2.4, [(0.0130, 1.5990), (0.0145, 1.5950)]), (0.45, 3.0, [(0.0000, 1.5665), (0.0100, 1.5670), (0.0170, 1.5640)]),
         (0.15, 5.0, [(0.0440, 1.6200), (0.0465, 1.6060), (0.0440, 1.5930)])]                                                     # the hollow of the cheek
LINES = [(a * EASE, b, c) for a, b, c in LINES]
RUDDY = [(0.62, 44, [(0.034, 1.632), (0.050, 1.637)]), (0.50, 26, [(0.000, 1.622), (0.006, 1.616)]), (0.30, 30, [(0.000, 1.553), (0.008, 1.552)])]
SUNK = [(0.45, 26, [(0.047, 1.612), (0.047, 1.594)]), (0.32, 13, [(0.020, 1.651), (0.032, 1.642), (0.044, 1.643)]), (0.35, 20, [(0.055, 1.690), (0.060, 1.700)])]      # shade: hollow cheeks, under the eyes, the temples


AH_BROW = np.array([(0.0120, 1.6748, 0.0008), (0.0150, 1.6754, 0.0026), (0.0220, 1.6764, 0.0032), (0.0300, 1.6777, 0.0031), (0.0380, 1.6787, 0.0027), (0.0440, 1.6787, 0.0021), (0.0500, 1.6776, 0.0014), (0.0555, 1.6758, 0.0004)])
AH_BROW[:, 2] *= 1.25
H.BROW = AH_BROW                                                                 # straighter than Athena's, and full


def older(o):
    """the head's own shape, some fifteen years on: hollow cheeks under the bone, a squarer jaw, a longer chin, thin closed lips, folds from the nose, pouches under the eyes, heavier lids"""
    X = np.array([v.co[:] for v in o.data.vertices])
    x, y, z = X.T.copy()
    ax, sg = np.abs(x), np.sign(x)
    G = lambda t: np.exp(-t * t)
    S = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    f = S((-0.035 - y) / 0.03)                                                   # the front of the face
    dx, dy, dz = 0 * x, 0 * x, 0 * x
    k = G((ax - 0.048) / 0.015) * G((z - 1.601) / 0.019) * S((0.01 - y) / 0.04)
    dx -= sg * 0.0034 * k
    dy += 0.0026 * k
    k = G((ax - 0.047) / 0.013) * G((z - 1.637) / 0.010) * f                     # the cheekbone
    dy -= 0.0026 * k
    dx += sg * 0.0010 * k
    k = G((ax - 0.050) / 0.014) * G((z - 1.567) / 0.016) * S((0.045 - y) / 0.05) * (y > -0.075)      # the jaw's corner
    dx += sg * 0.0046 * k
    dz -= 0.0015 * k
    k = S((1.606 - z) / 0.035) * S((-0.015 - y) / 0.03)                          # a longer lower face
    dz -= 0.0050 * k
    dy -= 0.0016 * k * G(ax / 0.020) * S((1.566 - z) / 0.012)
    m = S((0.034 - ax) / 0.010) * f                                              # the mouth: closed, thinner, drawn in
    near = np.clip(1 - np.abs(z - 1.5860) / 0.0032, 0, 1)
    dz += m * (1.5860 - z) * 0.85 * S(near * 2)
    dz += m * (1.5860 - z) * 0.26 * G((z - 1.586) / 0.012) * (near <= 0)
    dy += m * 0.0026 * G((z - 1.586) / 0.012) * G(ax / 0.022)
    dz += 0.0014 * G((ax - 0.026) / 0.009) * G((z - 1.586) / 0.008) * f            # its corners level: she is composed, not sour
    t = np.clip((1.619 - z) / 0.034, 0, 1)                                       # the fold from the nose past the mouth: a groove, and the cheek full beside it
    xc = 0.0165 + 0.0155 * np.sin(t * math.pi / 2)
    on = S((1.624 - z) / 0.008) * S((z - 1.590) / 0.014) * f
    dy += 0.0012 * G((ax - xc) / 0.0035) * on
    dy -= 0.0014 * G((ax - xc - 0.0085) / 0.0060) * on
    k = G((ax - 0.032) / 0.013) * f                                              # under the eye: a pouch and the groove below it
    dy -= 0.0009 * k * G((z - 1.6425) / 0.0035)
    dy += 0.0011 * k * G((z - 1.6345) / 0.0040)
    k = G((ax - 0.036) / 0.016) * f                                              # the lid under the brow comes down a little, most at its outer end
    dy -= 0.0022 * k * G((z - 1.6700) / 0.0050)
    dz -= 0.0016 * k * G((z - 1.6700) / 0.0050) * (0.6 + 0.6 * S((ax - 0.030) / 0.015))
    dy -= 0.0012 * G(ax / 0.007) * G((z - 1.644) / 0.012) * f                    # the nose: higher in the bridge, its tip lower
    k = G(ax / 0.012) * G((z - 1.614) / 0.008) * f
    dz -= 0.0010 * k
    k = G((ax - 0.056) / 0.010) * G((z - 1.694) / 0.016) * f                     # the temples
    dx -= sg * 0.0020 * k
    for v, d in zip(o.data.vertices, np.stack([dx, dy, dz], 1)):
        v.co = v.co + Vector(d)
    o.data.update()


def marks(o, lines, blur=1.6):
    """lines drawn on the face from the front, as a mask in the face tile (0 to 1): run before the head's picture is laid out again"""
    from mathutils.interpolate import poly_3d_calc
    from PIL import Image, ImageDraw, ImageFilter
    u0, v0, u1, v1 = P.TILES["face"]
    w, h = round((u1 - u0) * 1024) * 3, round((v1 - v0) * 1024) * 3
    out = np.zeros((h, w), np.float32)
    me = o.data
    lay = me.uv_layers.active
    bv = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [p.vertices[:] for p in me.polygons])

    def dot(x, z):
        q, n, f, _ = bv.ray_cast(Vector((x, -0.3, z)), Vector((0, 1, 0)))
        if q is None:
            return None
        p = me.polygons[f]
        k = poly_3d_calc([me.vertices[i].co for i in p.vertices], q)
        a, b = (np.array(k)[:, None] * np.array([lay.data[l].uv[:] for l in p.loop_indices])).sum(0)
        return (a / 0.449 * w, (b - 0.34) / 0.656 * h) if a < 0.4495 else None
    for s in (1, -1):
        for amt, br, pts in lines:
            m = Image.new("L", (w, h), 0)
            d = ImageDraw.Draw(m)
            t = np.linspace(0, 1, 15)
            T = np.linspace(0, 1, len(pts))
            q = [dot(s * x, z) for x, z in zip(np.interp(t, T, [p[0] for p in pts]), np.interp(t, T, [p[1] for p in pts]))]
            for a, b, c in zip(q, q[1:], t):
                if a and b and abs(a[0] - b[0]) + abs(a[1] - b[1]) < 90:
                    d.line([a, b], fill=int(255 * amt * min(1, math.sin(math.pi * (0.12 + 0.76 * c)) * 1.3)), width=round(br * 1.5))
            out = np.maximum(out, np.asarray(m.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255)
    return np.asarray(Image.fromarray((out * 255).astype(np.uint8)).resize((w // 3, h // 3), Image.LANCZOS), np.float32) / 255
