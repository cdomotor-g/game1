"""Pieces no finished person wears, made here: long sleeves, coat tails and a collar, a sailor's, a pirate's and a guard's hats, an eye patch, a cutlass in its sheath.
All of it in the men's resting frame (metres, z up, facing -y, arms straight out along x). mix.py puts them on; README.md says the words a recipe uses.
"""
import math

import numpy as np
from mathutils import Vector

import kit as K
from kit import G, S


def lattice(P, UV, nu, nv, closed=False):
    """points in rows of nu -> faces"""
    F = []
    for j in range(nv - 1):
        for i in range(nu - (0 if closed else 1)):
            a, b = j * nu + i, j * nu + (i + 1) % nu
            F += [(a, b, b + nu), (a, b + nu, a + nu)]
    F = np.array(F)
    return np.array(P, float), F, np.array(UV, float)[F]


def cloth(folds=0.10, seed=5, n=384, along=7, edge=0.0):
    """a plain stuff's picture: the weave, soft folds, a stitched edge at v = 1"""
    r = np.random.default_rng(seed)
    u, v = np.meshgrid((np.arange(n) + 0.5) / n, 1 - (np.arange(n) + 0.5) / n)
    th = np.repeat(r.random((1, n)), n, 0) * 0.5 + np.repeat(r.random((n, 1)), n, 1) * 0.45 + r.random((n, n)) * 0.3 - 0.62
    f = np.sin(2 * math.pi * along * u + 2.2 * np.sin(5 * v + seed) + 1.3 * np.sin(11 * u)) * 0.6 + 0.4 * np.sin(2 * math.pi * 2.3 * along * u + 3 * v)
    l = 0.60 * (1 + folds * f + 0.06 * th)
    if edge:
        l = l * (1 - 0.25 * G((v - edge) / 0.006) * (np.sin(u * 700) > -0.2))
    return np.repeat(l[..., None], 3, 2).astype(np.float32)


def wrap(p):
    """a coat's body gets a picture of its own, laid round it like a label round a jar: what is painted on it stays sharp"""
    P = p.P[p.F]
    y, r = P[..., 1] - 0.025, np.hypot(P[..., 0], P[..., 1] - 0.025)
    a = np.arctan2(P[..., 0], -y)
    a = np.where((np.abs(a) > 1.8) & (np.sign(a) != np.sign(a[:, :1])), a - np.sign(a) * 2 * math.pi, a)        # no face reaches across the seam behind
    v = P[..., 2] + 0.9 * S((P[..., 2] - 1.40) / 0.10) * (0.18 - r)
    p.UV = np.stack([a * 0.155 + 0.6, (v - 0.95) * 0.95 + 0.1], -1)
    p.img = cloth(0.05, 11, along=5)


def near(P, *parts):
    """each point moves as the nearest point of these parts does"""
    t = [(p.P, p.J) for p in parts]
    Q, J = np.concatenate([a for a, _ in t]), np.concatenate([b for _, b in t])
    out = np.zeros((len(P), J.shape[1]))
    for i, v in enumerate(P):
        d = np.linalg.norm(Q - v, axis=1)
        k = np.argsort(d)[:4]
        w = 1 / np.maximum(d[k], 1e-3)
        out[i] = (J[k] * w[:, None]).sum(0) / w.sum()
    return out


def sleeves(name="Made_Sleeves", cuff=0.0, to=0.66, r0=0.080, r1=0.052, n=16):
    """long sleeves, both arms; cuff: how deep a turned-back cuff"""
    o = K.Person("odysseus")
    X = [0.142, 0.17, 0.21, 0.26, 0.33, 0.39, 0.425, 0.46, 0.50, 0.55, 0.60, to]
    ring = lambda x: float(np.interp(x, [0.14, 0.20, 0.30, 0.44, 0.55, 0.66], [r0, r0 - 0.002, r0 - 0.010, r0 - 0.014, r1 + 0.006, r1]))
    rows = [(x, ring(x) * (1 + 0.035 * math.sin(k * 2.4))) for k, x in enumerate(X)]
    if cuff:
        rows += [(to + 0.004, r1 + 0.010), (to - 0.002, r1 + 0.017), (to - cuff * 0.5, r1 + 0.020), (to - cuff, r1 + 0.024), (to - cuff + 0.003, r1 + 0.010)]
    else:
        rows += [(to + 0.002, r1 - 0.006), (to - 0.03, r1 - 0.010)]
    parts = []
    for sg in (1, -1):
        P, UV = [], []
        for j, (x, r) in enumerate(rows):
            up = float(S((0.24 - x) / 0.09))                                            # taller where it meets the shoulder
            cy = float(np.interp(x, [0.14, 0.25, 0.45, 0.68], [0.050, 0.070, 0.073, 0.062]))
            for i in range(n + 1):
                a = 2 * math.pi * i / n
                w = 1 + 0.045 * math.sin(3 * a + 1.7 * j) * (0.4 if j < 2 else 1)
                P.append((sg * x, cy - r * w * math.cos(a) * (1 + 0.10 * up), 1.452 + r * w * math.sin(a) * (1 + 0.06 * up)))
                UV.append((i / n, j / (len(rows) - 1)))
        parts.append(lattice(P, UV, n + 1, len(rows)))
    k = len(parts[0][0])
    P, F, UV = np.concatenate([p[0] for p in parts]), np.concatenate([parts[0][1], parts[1][1][:, ::-1] + k]), np.concatenate([parts[0][2], parts[1][2][:, ::-1]])
    return K.Part(name, P, near(P, o.part("Odysseus_Sleeves"), o.part("Odysseus_Hands")), F, UV, cloth(0.10, 9, along=3), "made")


def tails(body, base, hem=0.46, gap=26, full=1.0, n=44, robe=None):
    """a coat below the waist, open in front: it starts where `body` (the coat's upper part) ends"""
    t = K.tree(body)
    c = Vector((0, 0.025, 0))
    az = np.radians(np.linspace(gap, 360 - gap, n))
    R0 = np.full(n, np.nan)
    for i, a in enumerate(az):
        d = Vector((math.sin(a), -math.cos(a), 0))
        for z in (1.075, 1.09, 1.10):
            h = t.ray_cast(Vector((0, 0.025, z)) + d * 0.5, -d, 0.45)[0]
            if h is not None:
                R0[i] = (Vector((h.x, h.y, 0)) - c).length
                break
    ok = ~np.isnan(R0)
    R0 = np.interp(np.arange(n), np.nonzero(ok)[0], R0[ok])
    under = K.tree(robe) if robe is not None else None                                    # a robe inside pushes it out
    out = np.zeros(n)
    zs = np.concatenate([[1.105, 1.06], np.linspace(1.01, hem, 7 if hem < 0.7 else 5)])
    B = {b: K.BONES.index(b) for b in ("pelvis", "spine_01", "thigh_l", "thigh_r", "calf_l", "calf_r")}
    P, UV, J = [], [], []
    for j, z in enumerate(zs):
        v = (zs[0] - z) / (zs[0] - hem)
        for i, a in enumerate(az):
            hip = (0.032 + 0.016 * max(0.0, -math.cos(a))) * float(S((1.07 - z) / 0.12))
            wave = math.sin(9 * a + 0.8 * math.sin(3 * a)) * 0.011 * v
            r = R0[i] + (0.004 if j else -0.004) + hip + (0.055 * full * v ** 0.9) * (0.65 + 0.35 * abs(math.sin(a))) + wave
            if under and j:
                d = Vector((math.sin(a), -math.cos(a), 0))
                for dz in (0.0, -0.05):
                    g = under.ray_cast(Vector((0, 0.025, z + dz)) + d * 0.8, -d, 0.75)[0]
                    if g is not None:
                        out[i] = max(out[i], (Vector((g.x, g.y, 0)) - c).length + 0.022)
                r = max(r, out[i])
            P.append((r * math.sin(a), 0.025 - r * math.cos(a), z + 0.012 * v * math.sin(3 * a)))
            UV.append((i / (n - 1), v))
            w = np.zeros(len(K.BONES))
            th, ca = 0.75 * float(S((0.99 - z) / 0.27)), 0.70 * float(S((0.58 - z) / 0.26))
            lr, sp = float(S(0.5 + P[-1][0] / 0.20)), 0.6 * float(S((z - 1.0) / 0.10))
            for s, k in (("l", lr), ("r", 1 - lr)):
                w[B["thigh_" + s]] += th * k * (1 - ca)
                w[B["calf_" + s]] += th * k * ca
            w[B["pelvis"]] += (1 - th) * (1 - sp)
            w[B["spine_01"]] += (1 - th) * sp
            J.append(w)
    P, F, uv = lattice(P, UV, n, len(zs))
    return K.Part("Made_Tails", P, np.array(J), F, uv, cloth(0.13, 4, along=9, edge=0.03), "made")


def collar(gap=38, tall=0.046, n=26):
    """a turned-down collar round the neck, open at the throat"""
    P, UV, J = [], [], []
    rows = [(1.492, 0.098, 0.100), (1.525, 0.080, 0.086), (1.525 + tall, 0.079, 0.086), (1.530 + tall, 0.085, 0.093), (1.512 + tall * 0.5, 0.106, 0.112), (1.497, 0.122, 0.126)]
    s3, nk = K.BONES.index("spine_03"), K.BONES.index("neck_01")
    for j, (z, rx, ry) in enumerate(rows):
        for i, a in enumerate(np.radians(np.linspace(gap, 360 - gap, n))):
            back = 0.5 - 0.5 * math.cos(a)                                                 # it stands higher behind
            P.append((rx * math.sin(a), 0.030 - ry * math.cos(a), z - 0.018 * (1 - back) + 0.014 * back))
            UV.append((i / (n - 1), j / 5))
            w = np.zeros(len(K.BONES))
            w[nk] = 0.35 * (j in (1, 2, 3))
            w[s3] = 1 - w[nk]
            J.append(w)
    P, F, uv = lattice(P, UV, n, len(rows))
    return K.Part("Made_Collar", P, np.array(J), F, uv, cloth(0.03, 6), "made")


def cutlass(side=1):
    """a short curved sword in its sheath at the hip: (sheath, hilt)"""
    out = []
    pel, th = K.BONES.index("pelvis"), K.BONES.index("thigh_" + ("l" if side > 0 else "r"))
    o, d = np.array([side * 0.205, -0.035, 1.045]), np.array([side * 0.05, 0.56, -0.80])                # from the mouth of the sheath, down and back
    d = d / np.linalg.norm(d)
    e = np.cross(d, [side, 0, 0]); e = e / np.linalg.norm(e)                                              # the edge's way, up its curve
    f = np.cross(d, e)

    def loft(rows, sides, name, img):
        P, UV = [], []
        for j, (s, bend, w, t) in enumerate(rows):
            for i in range(sides + 1):
                a = 2 * math.pi * i / sides
                P.append(o + d * s + e * (bend + w * math.cos(a)) + f * t * math.sin(a))
                UV.append((i / sides, j / (len(rows) - 1)))
        P, F, uv = lattice(P, UV, sides + 1, len(rows))
        J = np.zeros((len(P), len(K.BONES)))
        J[:, pel], J[:, th] = 0.75, 0.25
        return K.Part(name, P, J, F, uv, img, "made")
    curve = lambda s: 0.20 * (s / 0.62) ** 2 * 0.62 * 0.45
    out.append(loft([(0.0, 0, 0.001, 0.001)] + [(s, curve(s), 0.027 - 0.008 * (s / 0.62), 0.011) for s in np.linspace(0, 0.58, 8)] + [(0.62, curve(0.62), 0.003, 0.003)], 8, "Made_Sheath", cloth(0.02, 8)))
    grip = [(-0.004, 0, 0.034, 0.030), (-0.012, 0, 0.036, 0.032), (-0.020, 0, 0.013, 0.011), (-0.060, -0.004, 0.015, 0.012), (-0.105, 0.000, 0.013, 0.011), (-0.118, 0.004, 0.020, 0.018), (-0.135, 0.004, 0.012, 0.012), (-0.140, 0.004, 0.001, 0.001)]
    out.append(loft(grip, 8, "Made_Hilt", cloth(0.02, 3)))
    P, UV = [], []                                                                                       # the bow that guards the knuckles
    for j, t in enumerate(np.linspace(0, 1, 8)):
        c = o + d * (-0.010 - 0.112 * t) - e * (0.008 + 0.046 * math.sin(math.pi * (0.12 + 0.88 * t)))
        w = 0.013 - 0.006 * t
        for i in range(5):
            a = 2 * math.pi * i / 4
            P.append(c + f * w * math.cos(a) + e * 0.004 * math.sin(a))
            UV.append((i / 4, j / 7))
    P, F, uv = lattice(P, UV, 5, 8)
    J = np.zeros((len(P), len(K.BONES)))
    J[:, pel], J[:, th] = 0.75, 0.25
    out.append(K.Part("Made_Bow", P, J, F, uv, cloth(0.02, 3), "made"))
    return out


# ------------------------------------------------------------------ on the head: (points, faces, uv) of the hat, and its trimmings [(points, faces, uv, slot)]
def _rings(R, n=32):
    P, UV = [], []
    for j, (z, rx, ry, cy) in enumerate(R):
        for i in range(n + 1):
            a = 2 * math.pi * i / n
            P.append((rx * math.sin(a), cy - ry * math.cos(a), z))
            UV.append((i / n, j / (len(R) - 1)))
    return lattice(P, UV, n + 1, len(R))


def _join(*L):
    P, F, U, o = [], [], [], 0
    for p, f, u in L:
        P.append(p); F.append(f + o); U.append(u)
        o += len(p)
    return np.concatenate(P), np.concatenate(F), np.concatenate(U)


def tricorn(cy, z0=1.748):
    crown = _rings([(z0 - 0.004, 0.100, 0.127, cy), (z0 + 0.030, 0.099, 0.125, cy), (z0 + 0.066, 0.090, 0.114, cy), (z0 + 0.086, 0.066, 0.086, cy), (z0 + 0.093, 0.001, 0.001, cy)])
    n, m = 48, 7
    P, UV, edge = [], [], []
    for j in range(m):
        t = j / (m - 1)
        for i in range(n + 1):
            a = 2 * math.pi * i / n
            k = 0.5 - 0.5 * math.cos(3 * a)                                                # 0 at the three points, 1 where it is cocked up between them
            k = k ** 0.7
            wide = 0.118 - 0.022 * k
            flat, up = 0.012 + (1 - k) * wide * t + k * (0.026 * math.sin(math.pi * min(1, 1.15 * t)) + 0.004), (1 - k) * (0.030 * t * t) + k * wide * t
            q = (math.sin(a) * (0.099 + flat), cy - math.cos(a) * (0.126 + flat), z0 - 0.004 + up)
            P.append(q)
            UV.append((i / n, t))
            if j == m - 1:
                edge.append((q, a))
    brim = lattice(P, UV, n + 1, m)
    P, UV = [], []
    for j in range(5):                                                                       # the braid along its edge
        b = 2 * math.pi * j / 4
        for i, (q, a) in enumerate(edge):
            P.append((q[0] + math.sin(a) * 0.0045 * math.cos(b), q[1] - math.cos(a) * 0.0045 * math.cos(b), q[2] + 0.0065 * math.sin(b)))
            UV.append((i / n, j / 4))
    return _join(crown, brim), [lattice(P, UV, n + 1, 5) + ("M",)]


def peaked(cy, z0=1.742):
    cap = _rings([(z0 - 0.004, 0.0985, 0.126, cy), (z0 + 0.034, 0.101, 0.129, cy), (z0 + 0.052, 0.118, 0.146, cy), (z0 + 0.064, 0.121, 0.150, cy + 0.002), (z0 + 0.076, 0.108, 0.136, cy + 0.004), (z0 + 0.082, 0.060, 0.080, cy + 0.006), (z0 + 0.083, 0.001, 0.001, cy)])
    n, m = 20, 4
    P, UV = [], []
    for j in range(m):
        t = j / (m - 1)
        for i in range(n + 1):
            a = math.radians(-66 + 132 * i / n)
            out = 0.043 * t * max(0.0, math.cos(a * 1.30)) ** 0.8
            P.append((math.sin(a) * (0.099 + out * 0.8), cy - math.cos(a) * (0.1265 + out), z0 + 0.004 - 0.012 * t * t))
            UV.append((i / n, t))
    peak = lattice(P, UV, n + 1, m)
    band = _rings([(z0 + 0.000, 0.1002, 0.1278, cy), (z0 + 0.012, 0.1018, 0.1294, cy)])
    c = np.array([0, cy - 0.133, z0 + 0.026])                                                 # a brass badge
    P, UV = [c + [0, -0.004, 0]], [(0.5, 0.5)]
    for i in range(10):
        a = 2 * math.pi * i / 10
        P.append(c + [0.012 * math.cos(a), 0.002, 0.012 * math.sin(a)])
        UV.append((0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
    F = np.array([(0, 1 + i, 1 + (i + 1) % 10) for i in range(10)])
    badge = (np.array(P), F, np.array(UV)[F])
    tip = math.radians(7)                                                                      # worn a little back, off the eyes

    def back(g):
        q = g[0] - [0, cy, z0]
        return (np.stack([q[:, 0], q[:, 1] * math.cos(tip) + q[:, 2] * math.sin(tip), q[:, 2] * math.cos(tip) - q[:, 1] * math.sin(tip)], 1) + [0, cy, z0 + 0.004],) + tuple(g[1:])
    return back(cap), [back(peak) + ("X",), back(band) + ("M",), back(badge) + ("M",)]


def kettle(cy, z0=1.748):
    R = [(z0 - 0.026, 0.166, 0.192, cy), (z0 - 0.022, 0.168, 0.194, cy), (z0 + 0.002, 0.112, 0.140, cy), (z0 + 0.012, 0.106, 0.133, cy), (z0 + 0.045, 0.101, 0.127, cy), (z0 + 0.082, 0.076, 0.097, cy), (z0 + 0.102, 0.040, 0.052, cy), (z0 + 0.108, 0.001, 0.001, cy)]
    P, F, U = _rings(R)
    q, t = P - [0, cy, z0], math.radians(5)
    return (np.stack([q[:, 0], q[:, 1] * math.cos(t) + q[:, 2] * math.sin(t), q[:, 2] * math.cos(t) - q[:, 1] * math.sin(t)], 1) + [0, cy, z0 + 0.010], F, U), []


def patch(h, side=1):
    """an eye patch and its cord, laid on the skull h (hairs.Hair)"""
    from heads import EX, ZE
    c = h.sk.c
    v = Vector((side * EX, -0.09, ZE)) - c
    a0, e0 = math.degrees(math.atan2(v.x, -v.y)), math.degrees(math.atan2(v.z, math.hypot(v.x, v.y)))
    P, UV, n = [], [], 14
    for j, (r, off) in enumerate(((0.02, 0.0165), (0.55, 0.0150), (0.92, 0.0090), (1.0, 0.0015))):
        for i in range(n):
            t = 2 * math.pi * i / n
            y = math.sin(t)
            P.append(h.sk.at(h.sk.d(a0 + 15.5 * r * math.cos(t), e0 + 10.0 * r * (y if y > 0 else 1.25 * y)), off)[0])
            UV.append((0.5 + 0.5 * r * math.cos(t), 0.5 + 0.5 * r * math.sin(t)))
    disc = lattice(P, UV, n, 4, closed=True)
    P, UV, m = [], [], 40
    for i in range(m + 1):                                                                   # the cord: over the brow, round behind, under the far ear's top
        t = i / m * 2 * math.pi
        el = e0 + 5 + 17 * (0.5 - 0.5 * math.cos(t)) * (1 if side else 1) - 6 * math.sin(t) * side
        for j, w in enumerate((-1.3, 1.3)):
            P.append(h.sk.at(h.sk.d((a0 + math.degrees(t) + 180) % 360 - 180, el + w), 0.0045)[0])
            UV.append((j, i / m))
    cord = lattice(P, UV, 2, m + 1)
    return _join(disc, cord)
