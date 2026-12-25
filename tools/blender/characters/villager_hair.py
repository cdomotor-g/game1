"""The villager's hair, round 7 (25 Dec 2026): solid locks, not flat cards.

Rounds 4 to 6 drew the hair on flat cutout cards and it always read as a stiff cap with a fringe. Here every lock is a small solid: a curved, tapered
tube with a flattened, crested section (six sides), rooted at the hairline or the parting, lifted off the brow, swept back over the ear, waved as it falls
and closed to a point, so it catches the light the way the sculpted hair of the game's other people does. Under the locks lies a smooth scalp in the same
colour, and the skin at the hairline is painted into it (villager_face.py), so there is no hard edge.

The texture (paint_locks) is opaque and carries his own dark brown, so the material is NOT called Hair: the game multiplies materials with that name by the
people's hair colour (townlife.js tinted), which turned round 6's painted grey nearly black on the page while the previews showed it brown.

  locks(head, cloak_r)  -> the mesh data (points, uvs, faces)
  paint_locks()         -> 256 x 256 x 3
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

PART = -14.0                                    # the parting, degrees round from the middle of the brow (his right)
SIDES = 6


def S(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Skull:
    """The head's surface by direction from the axis: az 0 = the face, + = his left (+x); el 90 = the crown."""

    def __init__(self, head):
        import bpy
        bpy.context.view_layer.update()
        hv = [head.matrix_world @ v.co for v in head.data.vertices]
        self.bvh = BVHTree.FromPolygons(hv, [tuple(p.vertices) for p in head.data.polygons])
        band = np.array([v[:] for v in hv if 1.64 < v.z < 1.70])
        self.c = Vector((0.0, float(band[:, 1].min() + band[:, 1].max()) / 2, 1.69))
        self.top = max(v.z for v in hv)

    @staticmethod
    def d(az, el):
        a, e = math.radians(az), math.radians(el)
        return Vector((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))

    def at(self, d, off=0.0):
        """The skull along direction d, standing off by `off`; smoothed over the ear (an ellipsoid takes over where the ear sticks out)."""
        d = d.normalized()
        hit = self.bvh.ray_cast(self.c + d * 0.30, -d, 0.40)
        ell = 1.0 / math.sqrt((d.x / 0.0815) ** 2 + (d.y / 0.1165) ** 2 + (d.z / (self.top - 1.69)) ** 2)
        r = ell if hit[0] is None else (hit[0] - self.c).length
        if abs(d.x) > 0.75:
            r = min(r, ell)                                              # not out to the ear's rim
        n = Vector((d.x / 0.0815 ** 2, d.y / 0.1165 ** 2, d.z / (self.top - 1.69) ** 2)).normalized()
        return self.c + d * r + n * off, n


def hairline_el(az):
    """The hairline: a clear forehead, a little back at the temples, then down in front of the ear, over it, and down to the nape."""
    a = abs(az)
    pts = [(0, 49), (22, 51), (42, 50), (58, 40), (70, 26), (80, 16), (92, 20), (112, 16), (128, -8), (150, -24), (180, -27)]
    for (a0, e0), (a1, e1) in zip(pts, pts[1:]):
        if a <= a1:
            return e0 + (e1 - e0) * S((a - a0) / (a1 - a0))
    return pts[-1][1]


def catmull(P, n):
    """n+1 points, evenly spaced along a smooth curve through P."""
    Q = [P[0] * 2 - P[1]] + list(P) + [P[-1] * 2 - P[-2]]
    fine = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        for k in range(12):
            t = k / 12
            fine.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    fine.append(P[-1])
    L = [0.0]
    for p, q in zip(fine, fine[1:]):
        L.append(L[-1] + (q - p).length)
    out, j = [], 0
    for k in range(n + 1):
        s = L[-1] * k / n
        while j < len(L) - 2 and L[j + 1] < s:
            j += 1
        f = (s - L[j]) / max(1e-9, L[j + 1] - L[j])
        out.append(fine[j].lerp(fine[j + 1], min(1.0, max(0.0, f))))
    return out, L[-1]


def locks(head, seed=1231, hood=None):
    sk = Skull(head)
    rng = np.random.default_rng(seed)
    R = lambda a, b: a + (b - a) * float(rng.random())
    P, UV, F = [], [], []

    def lock(root, end, ztip, width, thick, lift, flare, wave, n=11, base=0.004, kind="", curl=1.0, rest=False):
        """root, end: (az, el); the lock crosses the skull from one to the other, then falls to ztip."""
        d0, d1 = sk.d(*root), sk.d(*end)
        ang = d0.angle(d1)
        ctl = [sk.at(d0, -0.006)[0]]
        ns = 6
        for k in range(1, ns + 1):
            t = k / ns
            d = (d0 * math.sin((1 - t) * ang) + d1 * math.sin(t * ang)) / math.sin(ang)
            ctl.append(sk.at(d, base + lift * math.sin(math.pi * min(1.0, t * 1.15) ** 0.7) + 0.004 * t)[0])
        p0 = ctl[-1]
        out = Vector((p0.x - sk.c.x, p0.y - sk.c.y, 0)).normalized()
        drop = p0.z - ztip
        nf = max(1, int(round(drop / 0.035)))
        for k in range(1, nf + 1):
            t = k / nf
            tuck = -0.012 * math.sin(math.pi * min(1.0, t * 1.2))           # in under the skull toward the neck, then out at the ends
            ctl.append(Vector((p0.x, p0.y, p0.z - drop * t)) + out * (tuck + flare * t ** 2.2))
        c, L = catmull(ctl, n)
        # the wave: side to side and a little in and out, in step with its neighbours (the phase goes by where it falls)
        ph = math.radians(end[0]) * 2.2 + R(-1.3, 1.3)
        lam = R(0.085, 0.115) * curl
        T0 = [(c[min(i + 1, n)] - c[max(i - 1, 0)]).normalized() for i in range(n + 1)]
        N0 = []
        for i, p in enumerate(c):
            o = Vector((p.x - sk.c.x, p.y - sk.c.y, max(0.0, p.z - 1.68) * 1.2)).normalized()
            N0.append((o - T0[i] * o.dot(T0[i])).normalized())
        pts = []
        for i, p in enumerate(c):
            t = i / n
            s = L * t
            a = wave * (0.35 * S((t - 0.10) / 0.3) + 1.15 * S((t - 0.40) / 0.45))       # smooth where it is combed back, curling as it falls
            side = T0[i].cross(N0[i])
            pts.append(p + side * a * math.sin(ph + 2 * math.pi * s / lam) + N0[i] * (0.55 * a * math.sin(ph + 1.3 + 2 * math.pi * s / lam)))
        u0 = float(rng.integers(0, 4)) / 4
        if rest and hood is not None:                                    # where it reaches the hood it lies on it, never through it
            up = [0.0] * (n + 1)
            for i, p in enumerate(pts):
                h = hood.ray_cast(p + Vector((0, 0, 0.12)), Vector((0, 0, -1)), 0.30)
                if h[0] is not None:
                    up[i] = max(0.0, h[0].z + 0.6 * thick - p.z)
            for i in range(n + 1):
                up[i] = max(up[i], 0.6 * max(up[max(i - 1, 0)], up[min(i + 1, n)]))
            pts = [p + Vector((0, 0, u)) for p, u in zip(pts, up)]
        bi = len(P)
        for i in range(n):
            t = i / n
            tan = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
            nn = (N0[i] - tan * N0[i].dot(tan)).normalized()
            sd = tan.cross(nn)
            w = width * (0.50 + 0.50 * S(t / 0.22)) * (1 - 0.74 * S((t - 0.62) / 0.38))
            h = thick * (0.45 + 0.55 * S(t / 0.20)) * (1 - 0.70 * S((t - 0.60) / 0.40))
            # six points: a crest, two shoulders, two edges low down, a flat underside
            sec = [(0.0, 1.0), (0.60, 0.70), (1.0, -0.05), (0.0, -0.45), (-1.0, -0.05), (-0.60, 0.70)]
            for q, (a_, b_) in enumerate(sec):
                P.append(pts[i] + sd * (a_ * w / 2) + nn * (b_ * h / 2 + 0.0))
                uu = (0.5, 0.72, 0.93, 0.98, 0.07, 0.28)[q]
                UV.append((u0 + uu * 0.25, 0.02 + 0.96 * (1 - t)))
        tip = len(P)
        P.append(pts[n])
        UV.append((u0 + 0.125, 0.02))
        for i in range(n - 1):
            for q in range(SIDES):
                a0, a1 = bi + i * SIDES + q, bi + i * SIDES + (q + 1) % SIDES
                F.append((a0, a1, a1 + SIDES, a0 + SIDES))
        for q in range(SIDES):
            F.append((bi + (n - 1) * SIDES + q, bi + (n - 1) * SIDES + (q + 1) % SIDES, tip))

    N_ = 0
    # 1. the back, underneath: from below the crown down to the nape and the collar
    for i in range(12):
        az = 112 + 136 * (i + R(0.1, 0.9)) / 12
        a = az if az <= 180 else az - 360
        lock((a, R(38, 52)), (a, R(-2, 6)), R(1.545, 1.575), R(0.037, 0.046), R(0.013, 0.017), 0.004, R(0.010, 0.030), R(0.005, 0.009), n=11, base=0.002)
    # 2. the back over that: from the crown, longer waves
    for i in range(12):
        az = 118 + 124 * (i + R(0.0, 1.0)) / 12
        a = az if az <= 180 else az - 360
        lock((a * 0.9, R(74, 84)), (a, R(6, 16)), R(1.575, 1.625), R(0.030, 0.046), R(0.010, 0.014), 0.008, R(0.022, 0.044), R(0.009, 0.015), n=16, base=0.008)
    # 2b. round 8: uneven waves over those, no two the same length, their ends lying out over the hood's rim, so the back has no straight edge
    front, rng = rng, np.random.default_rng(88)                         # its own dice, so the hair in front stays as it was approved
    for i in range(26):
        az = 110 + 140 * (i + R(0.0, 1.0)) / 26
        a = az if az <= 180 else az - 360
        k = i % 4
        lock((a * 0.92, R(46, 80)), (a + R(-7, 7), R(0, 20)), R(1.560, 1.580) if k == 1 else R(1.585, 1.615) if k < 3 else R(1.620, 1.650), R(0.018, 0.030), R(0.008, 0.012),
             R(0.006, 0.013), R(0.046, 0.066) if k == 1 else R(0.018, 0.046), R(0.008, 0.014), n=18, base=R(0.009, 0.015), curl=R(0.75, 1.05), rest=True)
    rng = front
    # 3. each side: from the parting over the temple's top and behind the ear, falling to the jaw and curling out
    for sg in (-1, 1):
        for i in range(7):
            f = (i + R(0.1, 0.9)) / 7
            root = (PART + sg * 3 + (1 - f) * 0, 56 + 30 * f)
            lock(root, (sg * (100 + 42 * f), R(16, 24)), R(1.560, 1.605), R(0.036, 0.047), R(0.014, 0.018), 0.010 + 0.006 * (1 - f), R(0.016, 0.038), R(0.007, 0.012), n=16, base=0.008)
    # 4. the brow: rooted along the hairline, lifted, swept back and out over the first ones
    fr = [-62, -49, -37, -26, -17, -9, 2, 14, 26, 38, 50, 62]
    for a0 in fr:
        a0 += R(-3, 3)
        sg = -1 if a0 < PART else 1
        f = abs(a0 - PART) / 76.0
        lock((a0, hairline_el(a0) + R(-1.5, 2.5)), (sg * (126 - 22 * f + R(-6, 6)), R(18, 30) - 4 * f), R(1.575, 1.620), R(0.031, 0.042), R(0.012, 0.016), 0.013 * (1 - 0.55 * f) + 0.002,
             R(0.016, 0.038), R(0.006, 0.011), n=16, base=0.007)
    # 5. the temples: over the top of the ear and back
    for sg in (-1, 1):
        for a0, e0 in ((68, 30), (75, 22), (80, 15)):
            lock((sg * a0, e0), (sg * R(112, 124), R(14, 22)), R(1.585, 1.625), R(0.020, 0.027), R(0.010, 0.013), 0.003, R(0.014, 0.028), R(0.004, 0.006), n=10, base=0.004)
    # 6. loose ends: thin curls that break the outline at the jaw and the nape
    for i in range(12):
        a = -160 + 320 * (i + R(0.2, 0.8)) / 12
        if abs(a) < 96:
            a = math.copysign(R(98, 118), a)
        lock((a * 0.92, R(40, 62)), (a, R(8, 20)), R(1.545, 1.605), R(0.013, 0.019), R(0.007, 0.009), 0.010, R(0.030, 0.048), R(0.009, 0.014), n=13, base=0.010, rest=True)
    n_lock = len(P)
    # the scalp under them
    NA, NE = 40, 7
    b = len(P)
    for i in range(NA):
        az = 360.0 * i / NA - 180
        e0 = hairline_el(az) + (1.5 if abs(az) < 100 else 0)
        for j in range(NE + 1):
            t = j / NE
            el = e0 + (89.0 - e0) * t
            P.append(sk.at(sk.d(az, el), 0.0012 + 0.006 * S(t * 4))[0])
            UV.append((0.06 + 0.88 * ((i * 5) % NA) / NA, 0.88 - 0.25 * t))
    for i in range(NA):
        k = (i + 1) % NA
        for j in range(NE):
            F.append((b + i * (NE + 1) + j, b + k * (NE + 1) + j, b + k * (NE + 1) + j + 1, b + i * (NE + 1) + j + 1))
    return P, UV, F, n_lock


def paint_locks(size=256):
    """Four locks side by side (each a quarter of the width: its crest in the middle, its undersides at the edges), v 1 at the roots, 0 at the tips. Dark warm brown:
    darker at the roots and in the folds, sun-lightened strands on the crest and toward the ends."""
    W = H = size
    r = np.random.default_rng(12)
    u = (np.arange(W) + 0.5) / W * 4
    q = u % 1.0
    v = ((np.arange(H) + 0.5) / H)[:, None]
    crest = np.exp(-((q - 0.5) / 0.23) ** 2)[None, :]
    st = np.zeros((H, W), np.float32)
    y = np.arange(H)
    for i in range(300):
        x0 = r.random() * W
        k = int(x0 // (W / 4))
        amp, ph, fr, sh, w = r.random() * 3, r.random() * 6.28, r.random() * 1.6 + 0.5, r.normal() * 0.5, r.random() * 1.0 + 0.6
        xs = x0 + amp * np.sin(ph + y / H * fr * 6.28)
        for dx in (-1, 0, 1):
            xi = np.clip((xs + dx).astype(int), k * W // 4, (k + 1) * W // 4 - 1)
            st[y, xi] += sh * (1.0 if dx == 0 else 0.35 * w)
    st = np.clip(st, -1.2, 1.2)
    dark, mid, lite = (np.array(c, np.float32) / 255 for c in ((50, 36, 27), (90, 66, 48), (134, 102, 73)))
    m = np.clip(0.26 + 0.38 * crest + 0.19 * st + 0.16 * (1 - v) - 0.22 * np.clip((v - 0.80) / 0.2, 0, 1), 0, 1)[:, :, None]
    rgb = np.where(m < 0.5, dark + (mid - dark) * m * 2, mid + (lite - mid) * (m - 0.5) * 2)
    tone = np.repeat(np.array([1.0, 0.90, 1.08, 0.96], np.float32), W // 4)[None, :, None]
    return np.clip(rgb * tone, 0, 1)
