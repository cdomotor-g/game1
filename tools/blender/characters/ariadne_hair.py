"""Ariadne's hair and the gold in it (build_ariadne.py).

Parted in the middle and combed back over the tops of her ears under a thin gold band; from the band down it hangs loose in long ringlets to the ends of her shoulder blades.

What is new here against Penelope's (penelope_hair.py):
  - a ringlet is a flat lock that swings from side to side AND in and out as it falls, a quarter turn apart, with the light painted on each turn (the "curl" tile): it reads as a curl at a third of what a round one costs;
  - behind the ringlets hangs a plain dark cloth of hair, so that no daylight shows between them;
  - the hair takes its weights by height, from her head to her back: loose hair that went with the head alone would swing through her shoulders whenever she looks down.
"""
import math

import numpy as np
from mathutils import Vector

import athena_goddess_body as B
import athena_goddess_hair as H
import athena_goddess_paint as P
import penelope_hair as PH

TAU = 2 * math.pi
PH.NV = 15                                                                       # more rows than Penelope's: no shawl or bun breaks up the line of this crown
GATHER = np.array([0.0, 0.108, -0.030])                                          # where the combed hair is going: low behind her head, under the ringlets


def cap(hit):
    """Penelope's combed-back body of hair, going lower, with a parting that is really there"""
    keep, PH.BUN = PH.BUN, GATHER
    V = PH.shape(hit)
    PH.BUN = keep
    sk = np.array(H.SK)
    N = len(V)
    for i in range(N):
        at = min(i, N - i) / N                                                   # 0 the middle of her brow
        for j in range(PH.NV):
            f = j / (PH.NV - 1)
            if at < 0.10 and f < 0.62:                                           # the parting: a narrow dip from her brow to the crown
                d = V[i, j] - sk
                k = math.exp(-(V[i, j][0] / 0.0075) ** 2) * (1 - f / 0.62) ** 0.5
                V[i, j] = sk + d * (1 - 0.0035 * k / np.linalg.norm(d))
    r = np.linalg.norm(V - sk, axis=2)                                           # one round crown: no ridge where the columns run together
    m = r.copy()
    for _ in range(8):
        m[:, 1:-1] = (m[:, :-2] + 2 * m[:, 1:-1] + m[:, 2:]) / 4
        m = (np.roll(m, 1, 0) + 2 * m + np.roll(m, -1, 0)) / 4
    k = np.clip((np.arange(PH.NV) / (PH.NV - 1) - 0.22) / 0.2, 0, 1)[None, :]
    r = r * (1 - k) + (m + 0.001) * k
    V[:] = sk + (V - sk) / np.linalg.norm(V - sk, axis=2, keepdims=True) * r[..., None]
    o = PH.cap(V)
    o.name = o.data.name = "Ariadne_HairCap"
    c = V[:, -1].mean(0) - sk                                                    # where the combed hair comes together it is closed, or her scalp shows above the band
    ring = V[:, -1]
    r = np.linalg.norm(ring - sk, axis=1).mean()
    c = sk + c / np.linalg.norm(c) * (r + 0.001)
    lid = B.new_mesh("Ariadne_HairLid", np.concatenate([ring, [c]]), [(i, (i + 1) % N, N) for i in range(N)])
    if sum(f.normal.dot(Vector(c - sk)) for f in lid.data.polygons) < 0:
        lid.data.flip_normals()
    lay = lid.data.uv_layers.new(name="UVMap")
    for f in lid.data.polygons:
        for l in f.loop_indices:
            q = lid.data.loops[l].vertex_index
            lay.data[l].uv = P.at("cap", 0.5 if q == N else q / N, 0.02 if q == N else 0.06)
    return V, B.join([o, lid], "Ariadne_HairCap")


def combed(V):
    """the locks that show in front of the band and above it"""
    S, L = PH.Over(V), PH.Locks(31)
    r = L.rng
    n = 24
    for i in range(n):
        u = ((i + 0.5 + r.uniform(-0.25, 0.25)) / n - 0.5) * 0.66                # from behind one ear over her brow to behind the other
        side = abs(u)
        way = np.sign(u)
        t = np.linspace(0, 1, 13)
        f = r.uniform(0.0, 0.04) + t * r.uniform(0.74, 0.88)
        wave = r.uniform(0.006, 0.010) * np.sin(TAU * r.uniform(1.3, 1.9) * t + r.uniform(0, 6.3)) * np.interp(t, [0, 0.2, 1], [0.3, 1, 0.8])
        p, m = S.at(u + wave + way * 0.022 * np.sin(math.pi * t) * (side < 0.12), f)
        off = np.interp(t, [0, 0.1, 0.5, 0.9, 1], [-0.001, 0.0010, 0.0028, 0.0012, -0.005]) + 0.0016 * np.sin(TAU * 1.6 * t + r.uniform(0, 6.3)) * (t > 0.05)
        L.add(p + m * off[:, None], m, r.uniform(0.014, 0.022), r.uniform(0.0038, 0.0060))
    return L.mesh("Ariadne_Locks")


# ------------------------------------------------------------------ the gold band
def band_place(hit, V):
    """a level loop tipped back: over the front of her head behind the first waves, down behind her ears, and across the back"""
    from mathutils.bvhtree import BVHTree
    N = len(V)
    F = [(i * PH.NV + j, i * PH.NV + j + 1, ((i + 1) % N) * PH.NV + j + 1, ((i + 1) % N) * PH.NV + j) for i in range(N) for j in range(PH.NV - 1)]
    bv = BVHTree.FromPolygons(V.reshape(-1, 3).tolist(), F)
    sk = np.array(H.SK)
    a = np.linspace(0, TAU, 49)
    front, back = np.array([0, -0.044, 0.108]), np.array([0, 0.118, -0.006])     # off the middle of her skull
    mid, along = (front + back) / 2, (front - back) / 2
    pts, nor = [], []
    for t in a:
        d = mid + along * math.cos(t) + np.array([0.100 * math.sin(t), 0, 0])
        d = d / np.linalg.norm(d)
        q = bv.ray_cast(Vector(sk + d * 0.35), Vector(-d))[0]
        s = hit(d, 0.004)
        r = max(np.linalg.norm(np.array(q[:]) - sk) if q else 0, np.linalg.norm(np.array(s[:]) - sk))
        pts.append(r)
        nor.append(d)
    r, d = np.array(pts), np.array(nor)
    for _ in range(3):
        r[:-1] = (np.roll(r[:-1], 1) + 2 * r[:-1] + np.roll(r[:-1], -1)) / 4
        r[-1] = r[0]
    return sk + d * (r + 0.0064)[:, None], d


# ------------------------------------------------------------------ the ringlets
WIDE = ([1.170, 1.215, 1.270, 1.340, 1.430, 1.500, 1.560, 1.620, 1.680], [0.060, 0.092, 0.122, 0.142, 0.146, 0.132, 0.114, 0.100, 0.088])      # height, half as wide as the whole fall of hair is there


class Fall:
    """the hanging hair as one surface: q -1 at her right edge to 1 at her left, z the height, lay 0 on her back to 1 outermost"""

    def __init__(self, solid, hit):
        self.Z = np.linspace(1.150, 1.700, 45)
        self.q = np.linspace(-1, 1, 33)
        Y = np.zeros((45, 33))
        for j, z in enumerate(self.Z):
            hw = np.interp(z, *WIDE)
            for i, q in enumerate(self.q):
                h = solid.ray_cast(Vector((q * hw, 0.5, z)), Vector((0, -1, 0)))[0]
                Y[j, i] = h.y if h else -1
        for i in range(33):                                                      # above her shoulders there is nothing under it: it comes down from her head in a line
            c = Y[:, i]
            root = 0.098 - 0.075 * abs(self.q[i]) ** 2.2
            for j in range(45):
                z = self.Z[j]
                line = np.interp(z, [1.40, 1.58, 1.70], [0.088 - 0.030 * abs(self.q[i]) ** 2, root, root])
                if z > 1.39:
                    c[j] = max(c[j], line)
        for _ in range(6):                                                       # taut over every hollow
            m = Y.copy()
            m[1:-1] = np.maximum(m[1:-1], (Y[:-2] + Y[2:]) / 2)
            m[:, 1:-1] = np.maximum(m[:, 1:-1], (m[:, :-2] + m[:, 2:]) / 2)
            Y = m
        for _ in range(4):
            Y[1:-1] = (Y[:-2] + 2 * Y[1:-1] + Y[2:]) / 4
            Y[:, 1:-1] = (Y[:, :-2] + 2 * Y[:, 1:-1] + Y[:, 2:]) / 4
        self.Y = Y

    def at(self, q, z, lay):
        q, z, lay = np.broadcast_arrays(np.asarray(q, float), np.asarray(z, float), np.asarray(lay, float))
        hw = np.interp(z, *WIDE)
        j, i = np.interp(z, self.Z, np.arange(45)), np.interp(q, self.q, np.arange(33))
        j0, i0 = np.minimum(j.astype(int), 43), np.minimum(i.astype(int), 31)
        fj, fi = j - j0, i - i0
        y = (self.Y[j0, i0] * (1 - fj) + self.Y[j0 + 1, i0] * fj) * (1 - fi) + (self.Y[j0, i0 + 1] * (1 - fj) + self.Y[j0 + 1, i0 + 1] * fj) * fi
        thick = np.interp(z, [1.17, 1.28, 1.42, 1.55, 1.66], [0.020, 0.040, 0.052, 0.046, 0.020]) * np.sqrt(np.clip(1 - 0.85 * q ** 2, 0, 1))
        return np.stack([q * hw, y + 0.008 + thick * lay, z], -1)

    def out(self, q):
        n = np.stack([0.9 * np.asarray(q), np.ones(np.shape(q)), 0.12 * np.ones(np.shape(q))], -1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)


class Curls(PH.Locks):
    def curl(self, p, n, width, thick, ph):
        """a lock whose picture keeps time with its turns: ph is how many half turns it has made at each step"""
        m = len(p)
        t = np.linspace(0, 1, m)
        tg = np.gradient(p, axis=0)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        n = n - tg * (n * tg).sum(1, keepdims=True)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        sd = np.cross(tg, n)
        w = (width * np.interp(t, [0, 0.08, 0.75, 0.93, 1], [0.6, 1.0, 1.0, 0.62, 0.10]))[:, None] / 2
        h = (thick * np.interp(t, [0, 0.08, 0.9, 1], [0.5, 1, 0.9, 0.2]))[:, None]
        b = len(self.V)
        self.V += np.stack([p - sd * w - n * h * 0.5, p + n * h, p + sd * w - n * h * 0.5], 1).reshape(-1, 3).tolist()
        c = self.rng.uniform(0.10, 0.90)
        for i in range(m - 1):
            for k in (0, 1):
                a = b + i * 3 + k
                self.F.append((a, a + 1, a + 4, a + 3))
                self.U.append([P.at("curl", c + 0.08 * (x - 1), 1 - abs(y % 2 - 1)) for x, y in ((k, ph[i]), (k + 1, ph[i]), (k + 1, ph[i + 1]), (k, ph[i + 1]))])


def ringlets(fall):
    L = Curls(47)
    r = L.rng
    way = []
    for i in range(17):                                                          # the outer ones, side by side
        way.append(((i - 8) / 8.6 + r.uniform(-0.03, 0.03), 0.92, 1.0))
    for i in range(13):                                                          # between and under them, ending higher or lower
        way.append(((i - 6) / 6.3 + r.uniform(-0.05, 0.05), 0.50, 0.8))
    for i in range(9):                                                           # short ones over the top, from under the band
        way.append(((i - 4) / 5.0 + r.uniform(-0.05, 0.05), 1.12, 0.45))
    for q0, lay, part in way:
        a = abs(q0)
        z0 = 1.640 - 0.022 * a - r.uniform(0, 0.012) + (0.012 if lay > 1 else 0)
        end = np.interp(a, [0, 0.4, 0.75, 1.0], [1.185, 1.200, 1.262, 1.335]) + r.uniform(-0.018, 0.022)
        z1 = z0 - (z0 - end) * part
        pitch = r.uniform(0.050, 0.064)
        turns = (z0 - z1) / pitch
        m = max(8, int(round(turns * 4.7)))
        t = np.linspace(0, 1, m)
        z = z0 + (z1 - z0) * t
        g = TAU * turns * t + r.uniform(0, TAU)
        amp = r.uniform(0.0070, 0.0100) * np.interp(t, [0, 0.12, 0.9, 1], [0.35, 1, 1, 0.7])
        q = q0 + 0.06 * np.sin(3 * t + r.uniform(0, 6)) * t
        c = fall.at(np.clip(q, -1.02, 1.02), z, lay)
        o = fall.out(np.clip(q, -1, 1))
        side = np.cross(o, [0, 0, 1.0])
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        p = c + side * (amp * np.sin(g))[:, None] + o * (0.62 * amp * np.cos(g))[:, None]
        n = o + side * (0.55 * np.sin(g))[:, None]
        L.curl(p, n, r.uniform(0.0185, 0.0245) * (0.9 if lay > 1 else 1), r.uniform(0.0050, 0.0068), g / math.pi)
    # two that lie forward of the rest on each side, behind her shoulder's edge
    return L.mesh("Ariadne_Ringlets")


def behind(fall):
    """the dark cloth of hair behind the ringlets"""
    z = np.linspace(1.655, 1.262, 10)
    q = np.linspace(-0.93, 0.93, 15)
    G = np.array([fall.at(q, np.full(15, a) + 0.075 * q ** 2 * (0 if k == 0 else k / 9), 0.42) for k, a in enumerate(z)])
    V = G.reshape(-1, 3)
    F = [(j * 15 + i, (j + 1) * 15 + i, (j + 1) * 15 + i + 1, j * 15 + i + 1) for j in range(9) for i in range(14)]
    o = B.new_mesh("Ariadne_HairBehind", V, F)
    lay = o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops:
        j, i = divmod(l.vertex_index, 15)
        lay.data[l.index].uv = P.at("curl", 0.02 + 0.96 * i / 14, 0.03 + 0.02 * (j % 2))
    return o


def side_rolls(hit):
    """the hair from her temples, twisted back over the top of each ear"""
    L = PH.Locks(5)
    r = L.rng
    for s in (1, -1):
        for a, b, c, off in (((0.062, -0.060, 0.030), (0.086, 0.004, 0.012), (0.066, 0.086, -0.020), 0.013), ((0.066, -0.048, 0.016), (0.086, 0.016, -0.002), (0.058, 0.090, -0.036), 0.012),
                             ((0.056, -0.066, 0.044), (0.086, -0.004, 0.030), (0.070, 0.080, 0.000), 0.016)):
            t = np.linspace(0, 1, 12)[:, None]
            d = (1 - t) ** 2 * np.array(a) + 2 * t * (1 - t) * np.array(b) * 1.25 + t ** 2 * np.array(c)
            t = t[:, 0]
            wob = 0.004 * np.sin(TAU * 2.2 * t + r.uniform(0, 6))
            p = np.array([hit((q[0] * s, q[1], q[2] + w), off * math.sin(math.pi * (0.10 + 0.72 * k)) + 0.002)[:] for q, w, k in zip(d, wob, t)])
            wide = np.interp(p[:, 2] - H.SK[2], [-0.05, 0.0, 0.05], [0.090, 0.097, 0.098])
            p[:, 0] = np.where(np.abs(p[:, 0]) > wide, np.sign(p[:, 0]) * (wide + 0.12 * (np.abs(p[:, 0]) - wide)), p[:, 0])
            for _ in range(2):
                p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
            n = p - np.array(H.SK)
            L.add(p, n / np.linalg.norm(n, axis=1, keepdims=True), r.uniform(0.017, 0.021), 0.0075)
    return L.mesh("Ariadne_Rolls")


def tendrils(hit):
    """small curls that have come out at her temples and in front of her ears"""
    L = PH.Locks(17)
    r = L.rng
    sets = [((0.050, -0.072, 0.046), (0.066, -0.058, 0.002), 0.010, 0.0034, 0.0075), ((0.060, -0.058, 0.028), (0.076, -0.040, -0.040), 0.011, 0.0034, 0.0085), ((0.068, -0.044, 0.012), (0.078, -0.028, -0.074), 0.012, 0.0036, 0.0085),
            ((0.036, -0.060, 0.084), (0.055, -0.072, 0.030), 0.010, 0.0030, 0.0060), ((0.074, 0.040, -0.030), (0.074, 0.030, -0.100), 0.012, 0.0040, 0.0080)]
    for s in (1, -1):
        for a, b, off, w, curl in sets:
            a, b = np.array(a) + r.normal(0, 0.002, 3), np.array(b) + r.normal(0, 0.005, 3)
            t = np.linspace(0, 1, 17)
            ph, turns = r.uniform(0, 6.3), r.uniform(1.8, 2.6)
            pts = []
            for q in t:
                d = a * (1 - q) + b * q
                k = curl * min(1, 2.5 * q)
                h = hit((d[0] * s, d[1], max(d[2], -0.070)), 0.002 + off * q + 0.6 * k * (1 + math.cos(TAU * turns * q + ph)))
                pts.append([h.x, h.y + k * math.sin(TAU * turns * q + ph) - k * math.sin(ph) * (1 - q), h.z + min(0, d[2] + 0.070)])
            pts = np.array(pts)
            for _ in range(2):
                pts[1:-1] = (pts[:-2] + 2 * pts[1:-1] + pts[2:]) / 4
            L.ribbon(pts, np.array([s * 0.8, -0.6 if a[1] < 0 else 0.6, 0]), w)
    return L.mesh("Ariadne_Tendrils")


def hanging(i, p):
    """by height: her head's down to the nape, then more and more her back's"""
    k = max(0.0, min(1.0, (1.610 - p[2]) / 0.190))
    k = k * k * (3 - 2 * k)
    n = 0.55 * math.sin(math.pi * k)
    low = max(0.0, min(1.0, (1.33 - p[2]) / 0.14)) * 0.5
    back = k * (1 - 0.5 * n)
    return {q: w for q, w in {"Head": (1 - k) * (1 - 0.5 * n), "neck_01": 0.5 * n, "spine_03": back * (1 - low), "spine_02": back * low}.items() if w > 1e-3}


def hair(ho, solid, set_weights):
    bv, hit = H.skull(ho)
    V, c = cap(hit)
    fall = Fall(solid, hit)
    on_head = [c, combed(V), side_rolls(hit), tendrils(hit)]
    loose = [ringlets(fall), behind(fall)]
    for o in on_head:
        set_weights(o, lambda i, p: {"Head": 1.0})
    for o in loose:
        set_weights(o, hanging)
    return on_head + loose, band_place(hit, V), hit
