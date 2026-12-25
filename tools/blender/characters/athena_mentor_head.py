"""Old Mentor's head: an older face on the pack's own (CC0) head, grey eyes, wild grey hair, a short beard, bushy brows.
villager_face.py lays the face's picture and calls warp(), paint() and make_brows() by name, so install() swaps in these ones; villager_hair.py lends the skull."""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import villager_face as VF
import villager_hair as VR
from villager_face import G, S, ZB, ZE, ZM, ZN, YF, EX, noise

SKIN = np.array([0.88, 0.835, 0.80])          # what the pack's pale skin is multiplied by: weathered brown
SWATCH = (900, 60, 1010, 170)                  # a square of plain skin on the face's picture, for his bare forearms and hands


def install():
    VF.warp, VF.paint, VF.make_brows = warp, paint, make_brows
    VR.hairline_el = hairline_el


def hairline_el(az):
    """High at the forehead and far back at the temples; down before the ear; to the nape."""
    a = abs(az)
    pts = [(0, 63), (16, 66), (34, 69), (50, 58), (62, 36), (74, 18), (84, 10), (96, 14), (112, 12), (128, -8), (150, -24), (180, -27)]
    for (a0, e0), (a1, e1) in zip(pts, pts[1:]):
        if a <= a1:
            return e0 + (e1 - e0) * VR.S((a - a0) / (a1 - a0))
    return pts[-1][1]


# ------------------------------------------------------------------ the shape and the paint of the face
def warp(co):
    out = np.array(co, np.float64)
    x, y, z = out[:, 0].copy(), out[:, 1].copy(), out[:, 2].copy()
    ax, sg = np.abs(x), np.sign(x)
    f = S((YF - y) / 0.04 + 0.2)
    # a small kind smile
    m = G((z - ZM) / 0.012) * f
    corner = S((ax - 0.006) / 0.020) * (1 - S((ax - 0.034) / 0.022))
    out[:, 2] += 0.0045 * corner * m
    out[:, 1] += 0.0022 * corner * m
    # lean cheeks under high cheekbones
    out[:, 1] -= 0.0042 * G((ax - 0.046) / 0.016) * G((z - 1.660) / 0.012) * f
    hollow = G((ax - 0.050) / 0.014) * G((z - 1.632) / 0.016) * S((0.02 - y) / 0.04)
    out[:, 0] -= sg * 0.0045 * hollow
    out[:, 1] += 0.0035 * hollow
    # a strong nose: a high bridge with a hump, a longer tip, wide wings
    br = G(ax / 0.0095) * f
    out[:, 1] -= 0.0062 * br * G((z - 1.687) / 0.015)
    tip = G(ax / 0.013) * G((z - ZN) / 0.010) * f
    out[:, 2] -= 0.0042 * tip
    out[:, 1] -= 0.0030 * tip
    out[:, 0] += x * 0.20 * G((z - 1.653) / 0.012) * f * S((0.030 - ax) / 0.012)
    # a heavy brow bone, the eyes set deeper, tired upper lids
    out[:, 1] -= 0.0046 * G((z - (ZB - 0.002)) / 0.009) * S((0.056 - ax) / 0.02) * f
    e = G((ax - EX) / 0.018) * f
    out[:, 2] += 0.0026 * e * G((z - (ZE - 0.0085)) / 0.0042)
    out[:, 2] -= 0.0020 * e * G((z - (ZE + 0.0078)) / 0.0042) * (0.5 + 0.9 * S((ax - 0.030) / 0.018))
    # the temples in, the jaw's corner a little out, the chin forward (its beard stands on it)
    out[:, 0] -= sg * 0.0025 * G((z - 1.735) / 0.020) * S((ax - 0.045) / 0.02) * S((0.04 - y) / 0.05)
    out[:, 1] -= 0.0030 * G((z - 1.598) / 0.013) * G(ax / 0.026) * f
    return out


def beard_mask(p):
    """Where the beard grows, 0 to 1, on the resting head."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    ax = np.abs(x)
    top = 1.608 + 0.052 * S((ax - 0.024) / 0.040)                        # low under the lip, up the cheek to the ear
    jaw = S((top - z) / 0.022) * S((z - 1.566) / 0.010) * S((0.030 - y) / 0.02)
    lip = G((z - 1.6375) / 0.0060) * S((0.036 - ax) / 0.008) * S((YF - y) / 0.03 + 0.3)
    side = G((ax - 0.036) / 0.010) * S((1.640 - z) / 0.006) * S((z - 1.60) / 0.01) * S((YF - y) / 0.03 + 0.3)
    return np.clip(np.maximum(np.maximum(jaw, lip), side), 0, 1)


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
    col = col * (1 + 0.045 * noise(p, 95, 3) + 0.026 * noise(p, 260, 8))[..., None]
    spots = np.clip(noise(p, 330, 14) * 1.6 - 0.95, 0, 1) * S((z - 1.70) / 0.03)                       # age spots at the brow and temple
    col = shade(0.35 * spots, (0.80, 0.68, 0.58))
    red = G((ax - 0.046) / 0.018) * G((z - 1.652) / 0.014) + 0.8 * G(ax / 0.016) * G((z - 1.655) / 0.012)
    col = col + (red * f)[..., None] * np.array([0.022, -0.016, -0.016])
    warm = np.array([0.66, 0.49, 0.41])
    # the lines from the nose to the mouth's corners, deep
    t = np.clip((1.662 - z) / 0.042, 0, 1)
    xc = 0.0225 + 0.0170 * np.sin(t * math.pi * 0.60)
    on = S((1.666 - z) / 0.006) * S((z - 1.622) / 0.010) * f
    col = shade((0.50 * G((ax - xc) / 0.0046) + 0.60 * G((ax - xc) / 0.0016)) * on, warm)
    col = np.clip(col * (1 + 0.10 * G((ax - xc - 0.008) / 0.006) * on)[..., None], 0, 1)
    # crow's feet, five of them, long
    for ang, L in ((0.72, 0.014), (0.40, 0.019), (0.08, 0.021), (-0.24, 0.019), (-0.55, 0.015)):
        dx, dz = ax - 0.0545, z - (ZE - 0.002)
        al, pe = dx * math.cos(ang) + dz * math.sin(ang), -dx * math.sin(ang) + dz * math.cos(ang)
        col = shade(0.62 * G(pe / 0.0012) * S(al / 0.003) * S((L - al) / 0.008) * S((0.03 - y) / 0.03), warm)
    # the eye's hollow and the bags beneath, two folds
    col = shade(0.34 * G((ax - EX) / 0.020) * G((z - (ZE + 0.012)) / 0.007) * f, warm)
    col = shade(0.40 * G((ax - 0.0165) / 0.006) * G((z - ZE) / 0.010) * f, warm)
    for dz, a in ((0.0150, 0.46), (0.0215, 0.30)):
        zz = ZE - dz - 0.0035 * (1 - np.clip(np.abs(ax - EX) / 0.018, 0, 1) ** 2)
        col = shade(a * G((z - zz) / 0.0016) * G((ax - EX) / 0.016) * f, warm)
    # the brow's lines, and two upright ones between the brows
    for z0, a in ((1.7395, 0.46), (1.7485, 0.52), (1.7580, 0.46), (1.7680, 0.34), (1.7780, 0.20)):
        zz = z0 + 0.0030 * np.cos(ax / 0.045 * math.pi / 2) + 0.0008 * np.sin(x * 120 + z0 * 900)
        g = S((0.052 - ax) / 0.016) * f
        col = shade(0.66 * a * (0.75 + 0.5 * noise(p, 90, 31)) * G((z - zz) / 0.0015) * g, warm)
        col = np.clip(col * (1 + 0.08 * G((z - zz + 0.0040) / 0.0022) * g)[..., None], 0, 1)
    col = shade(0.50 * G((ax - 0.0065 - 0.05 * (z - 1.722)) / 0.0013) * G((z - 1.722) / 0.009) * f, warm)
    # cheeks: a hollow and thin creases
    col = shade(0.26 * G((ax - 0.052) / 0.010) * G((z - 1.638) / 0.014) * S((0.03 - y) / 0.03), warm)
    for k in range(3):
        xx = 0.047 + 0.0065 * k + 0.004 * np.sin((z - 1.63) * 60 + k)
        col = shade(0.26 * G((ax - xx) / 0.0010) * G((z - 1.642) / 0.012) * S((0.02 - y) / 0.03), warm)
    # the lips: thin, closed
    zl = ZM + 0.0010 * np.clip(ax / 0.02, 0, 1) ** 2
    col = lerp(0.40 * G((z - zl) / 0.0052) * S((0.025 - ax) / 0.008) * f, (0.62, 0.36, 0.29))
    col = shade(0.85 * G((z - zl) / 0.0011) * S((0.0300 - ax) / 0.006) * f, (0.36, 0.21, 0.18))
    # the beard's roots: its own grey, so no skin shows between the locks
    sp = np.clip(0.5 + 0.6 * noise(p, 1300, 17) + 0.35 * noise(p, 2300, 4), 0, 1)[..., None]
    grey = np.array([0.36, 0.33, 0.29]) * (1 - sp) + np.array([0.56, 0.53, 0.48]) * sp
    col = lerp(beard_mask(p) * (0.80 + 0.2 * sp[..., 0]), grey, 0.80)
    # the scalp: thin at the front, so the skin shows through between the hairs
    az = np.degrees(np.arctan2(x, -(y - 0.004)))
    el = np.degrees(np.arctan2(z - 1.69, np.hypot(x, y - 0.004)))
    h0 = np.interp(np.abs(az), np.arange(0, 181, 2), [hairline_el(a) for a in range(0, 181, 2)])
    strand = noise(p, 900, 5) * 2.4 + noise(p, 380, 9) * 2.4
    scalp = S((el - h0 + 5 + strand) / 11.0)
    burn = S((ax - 0.0635) / 0.007) * S((z - 1.640) / 0.012) * S((0.022 - y) / 0.008) * S((y + 0.034) / 0.012)
    col = lerp(np.maximum(scalp, 0.85 * burn), grey, 0.92)
    # the neck: creased, in the scarf's shadow
    for z0 in (1.560, 1.548):
        col = shade(0.35 * G((z - z0 - 0.15 * ax) / 0.0016), warm)
    col = shade(0.45 * S((1.572 - z) / 0.02), (0.72, 0.60, 0.55))
    return np.clip(col, 0, 1)


def finish_face(img):
    """After villager_face.make(): the irises to a clear grey, and the swatch of plain skin for the arms."""
    for ox, oy in VF.EYES.values():
        e = img[oy:oy + VF.EYE_PX, ox:ox + VF.EYE_PX]
        c = (VF.EYE_PX - 1) / 2
        yy, xx = np.mgrid[0:VF.EYE_PX, 0:VF.EYE_PX]
        sat = e.max(2) - e.min(2)
        lum = e @ np.array([0.30, 0.59, 0.11])
        w = np.clip((sat - 0.05) / 0.06, 0, 1) * (np.hypot(yy - c, xx - c) < VF.EYE_PX * 0.36)
        w = w[..., None]
        grey = np.clip(lum * 1.55 + 0.10, 0, 1)[..., None] * np.array([0.93, 0.93, 0.90])
        e[:] = e * (1 - w) + grey * w
    x0, y0, x1, y1 = SWATCH
    gy, gx = np.mgrid[y0:y1, x0:x1]
    p = np.stack([gx * 0.0016, gy * 0.0016, (gx + gy) * 0.0008], -1)
    base = np.median(img[620:660, 230:330].reshape(-1, 3), 0)               # the brow's own colour as it came out
    img[y0:y1, x0:x1] = np.clip(base * (0.93 + 0.06 * noise(p, 60, 3) + 0.05 * noise(p, 210, 9))[..., None], 0, 1)
    return base


def make_brows(head, brows):
    """Bushy grey brows: a thick ridge, ragged along its top, the ends curling down over the eye's corner."""
    hv = [v.co.copy() for v in head.data.vertices]
    bvh = BVHTree.FromPolygons(hv, [tuple(p.vertices) for p in head.data.polygons])
    r = np.random.default_rng(5)
    N1, sec = 18, ((-1.0, -0.5), (-0.55, 0.75), (0.1, 1.0), (0.70, 0.55), (1.0, -0.5))
    P, UV, F = [], [], []
    for sg in (-1, 1):
        b0 = len(P)
        for i in range(N1 + 1):
            t = i / N1
            x = 0.0095 + 0.0540 * t
            z = ZB - 0.0042 + 0.0062 * math.sin(math.pi * min(1.0, t * 0.95) ** 1.1) - 0.0105 * max(0.0, t - 0.60) / 0.40
            wide = 0.0070 * (0.60 + 0.40 * min(1.0, t / 0.2)) * (1 - 0.72 * max(0.0, (t - 0.6) / 0.4) ** 1.4)
            j = 1 + (0.45 * (i % 2) - 0.1) + 0.25 * float(r.random())
            for a, h in sec:
                zz = z + a * wide * (j if a > 0 else 1.0)
                d = Vector((-sg * x * 0.75, 1.0, 0.0)).normalized()
                hit = bvh.ray_cast(Vector((sg * x, 0.0, zz)) - d * 0.30, d, 0.40)
                q = hit[0] if hit[0] is not None else Vector((sg * x, -0.09, zz))
                P.append(q - d * (0.0008 + 0.0052 * h * (1 - 0.35 * t) * (0.8 + 0.4 * (i % 2))))
                UV.append((0.125 + 0.10 * a, 0.90 - 0.75 * t))
        for i in range(N1):
            for k in range(4):
                q = [b0 + i * 5 + k, b0 + i * 5 + k + 1, b0 + (i + 1) * 5 + k + 1, b0 + (i + 1) * 5 + k]
                F.append(q if sg < 0 else q[::-1])
    me = bpy.data.meshes.new("Brows")
    me.from_pydata(P, [], F)
    lay = me.uv_layers.new(name="UVMap")
    for l in me.loops:
        lay.data[l.index].uv = UV[l.vertex_index]
    if sum(p.normal.y for p in me.polygons) > 0:
        me.flip_normals()
    for m in brows.data.materials:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    brows.vertex_groups.clear()
    brows.data = me
    brows.vertex_groups.new(name="Head").add(list(range(len(P))), 1.0, "REPLACE")


# ------------------------------------------------------------------ locks of hair, as solid tapering strands
_paint_locks = VR.paint_locks


class Strands:
    def __init__(self, head, seed):
        self.sk = VR.Skull(head)
        self.rng = np.random.default_rng(seed)
        self.P, self.UV, self.F = [], [], []
        self.n = 0

    def R(self, a, b):
        return a + (b - a) * float(self.rng.random())

    def strand(self, ctl, width, thick, wave, ph, lam, n, out=None, hood=None, tip=0.74, rise=0.10):
        """ctl: points the strand runs through; width, thick: at its fullest; wave: how far it swings; six sides, closed to a point."""
        c, L = VR.catmull(ctl, n)
        cen = self.sk.c
        T0 = [(c[min(i + 1, n)] - c[max(i - 1, 0)]).normalized() for i in range(n + 1)]
        N0 = []
        for i, p in enumerate(c):
            o = out(p) if out else Vector((p.x - cen.x, p.y - cen.y, max(0.0, p.z - 1.68) * 1.2)).normalized()
            N0.append((o - T0[i] * o.dot(T0[i])).normalized())
        pts = []
        for i, p in enumerate(c):
            t = i / n
            a = wave * (0.35 * VR.S((t - rise) / 0.3) + 1.15 * VR.S((t - 0.35) / 0.45))
            side = T0[i].cross(N0[i])
            s = 2 * math.pi * L * t / lam
            pts.append(p + side * a * math.sin(ph + s) + N0[i] * (0.6 * a * math.sin(ph + 1.3 + s)))
        if hood is not None:
            up = [0.0] * (n + 1)
            for i, p in enumerate(pts):
                h = hood.ray_cast(p + Vector((0, 0, 0.12)), Vector((0, 0, -1)), 0.30)
                if h[0] is not None:
                    up[i] = max(0.0, h[0].z + 0.6 * thick - p.z)
            for _ in range(4):                                                            # lifted as a whole, so it never kinks where it meets the hood
                up = [max(up[i], 0.82 * max(up[max(i - 1, 0)], up[min(i + 1, n)])) for i in range(n + 1)]
            pts = [p + Vector((0, 0, u)) for p, u in zip(pts, up)]
        u0 = float(self.rng.integers(0, 4)) / 4
        P, UV, F, bi = self.P, self.UV, self.F, len(self.P)
        for i in range(n):
            t = i / n
            tan = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
            nn = (N0[i] - tan * N0[i].dot(tan)).normalized()
            sd = tan.cross(nn)
            w = width * (0.50 + 0.50 * VR.S(t / 0.22)) * (1 - tip * VR.S((t - 0.60) / 0.40))
            h = thick * (0.45 + 0.55 * VR.S(t / 0.20)) * (1 - tip * VR.S((t - 0.60) / 0.40))
            for (a, b), uu in zip(((0.0, 1.0), (0.60, 0.70), (1.0, -0.05), (0.0, -0.45), (-1.0, -0.05), (-0.60, 0.70)), (0.5, 0.72, 0.93, 0.98, 0.07, 0.28)):
                P.append(pts[i] + sd * (a * w / 2) + nn * (b * h / 2))
                UV.append((u0 + uu * 0.25, 0.02 + 0.96 * (1 - t)))
        P.append(pts[n])
        UV.append((u0 + 0.125, 0.02))
        e = len(P) - 1
        for i in range(n - 1):
            for q in range(6):
                a0, a1 = bi + i * 6 + q, bi + i * 6 + (q + 1) % 6
                F.append((a0, a1, a1 + 6, a0 + 6))
        for q in range(6):
            F.append((bi + (n - 1) * 6 + q, bi + (n - 1) * 6 + (q + 1) % 6, e))
        self.n += 1

    def over(self, root, end, ztip, lift, flare, base):
        """The path of a lock of hair: over the skull from root to end (az, el), then falling to ztip and curling out."""
        sk = self.sk
        d0, d1 = sk.d(*root), sk.d(*end)
        ang = max(1e-3, d0.angle(d1))
        ctl = [sk.at(d0, -0.006)[0]]
        for k in range(1, 7):
            t = k / 6
            d = (d0 * math.sin((1 - t) * ang) + d1 * math.sin(t * ang)) / math.sin(ang)
            ctl.append(sk.at(d, base + lift * math.sin(math.pi * min(1.0, t * 1.15) ** 0.7) + 0.004 * t)[0])
        p0 = ctl[-1]
        o = Vector((p0.x - sk.c.x, p0.y - sk.c.y, 0)).normalized()
        drop = p0.z - ztip
        nf = max(1, int(round(drop / 0.035)))
        for k in range(1, nf + 1):
            t = k / nf
            ctl.append(Vector((p0.x, p0.y, p0.z - drop * t)) + o * (-0.008 * math.sin(math.pi * min(1.0, t * 1.2)) + flare * t ** 1.8))
        return ctl

    def lock(self, root, end, ztip, width, thick, lift, flare, wave, n, base, curl=1.0, hood=None):
        self.strand(self.over(root, end, ztip, lift, flare, base), width, thick, wave, math.radians(end[0]) * 2.2 + self.R(-1.6, 1.6), self.R(0.105, 0.150) * curl, n, hood=hood)

    def cap(self, NA=40, NE=7):
        """The scalp under the locks."""
        sk, P, UV, F = self.sk, self.P, self.UV, self.F
        b = len(P)
        for i in range(NA):
            az = 360.0 * i / NA - 180
            e0 = hairline_el(az) + (5 if abs(az) < 60 else 1.5)
            for j in range(NE + 1):
                t = j / NE
                P.append(sk.at(sk.d(az, e0 + (89.0 - e0) * t), 0.0008 + 0.005 * VR.S(t * 3))[0])
                UV.append((0.06 + 0.88 * ((i * 5) % NA) / NA, 0.88 - 0.25 * t))
        for i in range(NA):
            k = (i + 1) % NA
            for j in range(NE):
                F.append((b + i * (NE + 1) + j, b + k * (NE + 1) + j, b + k * (NE + 1) + j + 1, b + i * (NE + 1) + j + 1))


def hair(head, hood):
    s = Strands(head, 1477)
    R = s.R
    half = lambda az: az if az <= 180 else az - 360
    for i in range(12):                                                                     # the back, underneath, to the collar
        a = half(108 + 144 * (i + R(0.1, 0.9)) / 12)
        s.lock((a, R(38, 52)), (a, R(-2, 6)), R(1.550, 1.580), R(0.036, 0.046), R(0.013, 0.017), 0.004, R(0.014, 0.034), R(0.006, 0.010), 9, 0.002)
    for i in range(20):                                                                     # the back over that, wild: no two the same length
        a = half(108 + 144 * (i + R(0.0, 1.0)) / 20)
        k = i % 3
        s.lock((a * 0.92, R(44, 82)), (a + R(-10, 10), R(0, 20)), R(1.562, 1.585) if k == 0 else R(1.590, 1.622) if k == 1 else R(1.625, 1.660), R(0.020, 0.034), R(0.009, 0.013),
               R(0.008, 0.017), R(0.026, 0.052), R(0.009, 0.014), 12, R(0.008, 0.015), curl=R(0.8, 1.15), hood=hood)
    for sg in (-1, 1):                                                                      # the sides: from the bald front's edge down past the ear, standing out
        for i in range(10):
            f = (i + R(0.1, 0.9)) / 10
            s.lock((sg * (56 + 66 * f), 44 + 38 * f), (sg * (84 + 50 * f + R(-6, 6)), R(8, 20)), R(1.566, 1.622), R(0.024, 0.038), R(0.011, 0.016), 0.012, R(0.022, 0.056), R(0.010, 0.016), 11,
                   R(0.006, 0.011))
        for i in range(6):                                                                  # short curls that stand off over the ear
            f = (i + R(0.1, 0.9)) / 6
            s.lock((sg * (66 + 40 * f), R(20, 34)), (sg * (76 + 40 * f + R(-6, 8)), R(-2, 10)), R(1.615, 1.650), R(0.017, 0.026), R(0.009, 0.012), 0.010, R(0.022, 0.042), R(0.008, 0.012), 9, 0.010)
    for i in range(14):                                                                     # the top: thin strands combed back off the forehead
        a = -52 + 104 * (i + R(0.1, 0.9)) / 14
        s.lock((a, hairline_el(a) + R(0, 5)), (math.copysign(R(118, 172), a), R(24, 44)), R(1.640, 1.690), R(0.016, 0.026), R(0.007, 0.010), R(0.006, 0.013), R(0.020, 0.044), R(0.005, 0.010), 11, 0.004)
    for i in range(5):                                                                      # flyaways
        a = half(100 + 160 * (i + R(0.1, 0.9)) / 5)
        s.lock((a, R(46, 70)), (a + R(-8, 8), R(12, 30)), R(1.600, 1.670), R(0.012, 0.017), R(0.007, 0.009), 0.014, R(0.036, 0.056), R(0.009, 0.013), 11, 0.011, hood=hood)
    s.cap()
    return s


def beard(head):
    """Short and close: rows of small locks from the cheek down over the jaw, the lowest hanging a finger's width past the chin; the moustache in two sweeps."""
    s = Strands(head, 303)
    R = s.R
    ax0 = Vector((0.0, -0.010, 0.0))

    def skin(az, z, off):
        a = math.radians(az)
        d = Vector((math.sin(a), -math.cos(a), 0))
        h = s.sk.bvh.ray_cast(Vector((ax0.x, ax0.y, z)) + d * 0.25, -d, 0.30)
        q = h[0] if h[0] is not None else Vector((ax0.x, ax0.y, z)) + d * 0.05
        return q + d * off
    out = lambda p: Vector((p.x, p.y - ax0.y, -0.15 * 0.1)).normalized()
    # rows: (how many, the root's height, how far it runs, how far it stands off, width)
    for n, dz, L, off, wd in ((17, -0.016, 0.032, 0.006, 0.017), (17, -0.006, 0.034, 0.009, 0.016), (15, 0.004, 0.032, 0.010, 0.015)):
        for i in range(n):
            az = -84 + 168 * (i + R(0.2, 0.8)) / n
            f = abs(az) / 84
            top = 1.612 + 0.046 * VR.S((f - 0.28) / 0.72) + dz + R(-0.003, 0.003)
            ln = L * (1.0 - 0.30 * f) * R(0.85, 1.2)
            ctl = [skin(az, top, -0.003)]
            for k in range(1, 5):
                t = k / 4
                z = top - ln * t
                q = skin(az + R(-2, 2), max(z, 1.594), off * math.sin(math.pi * min(1, 0.25 + 0.75 * t) * 0.62) + 0.002)
                ctl.append(Vector((q.x * (1 - 0.05 * t), q.y - (0.006 * t if f < 0.45 else 0), z)))
            s.strand(ctl, wd * R(0.85, 1.15), 0.0095, 0.0028, R(0, 6.28), R(0.03, 0.045), 6, out=out, tip=0.70)
    for sg in (-1, 1):                                                                      # the moustache
        for i in range(5):
            x0 = 0.0035 + 0.0055 * i
            ctl = []
            for k in range(5):
                t = k / 4
                x = x0 + (0.034 - 0.35 * x0) * t
                z = 1.6425 - 0.0012 * i - (0.006 + 0.016 * t) * t - 0.002 * (i % 2)
                h = s.sk.bvh.ray_cast(Vector((sg * x, -0.30, z)), Vector((0, 1, 0)), 0.40)
                y = h[0].y if h[0] is not None else -0.09
                ctl.append(Vector((sg * x, y - (0.001 if k == 0 else 0.0062 - 0.002 * t), z)))
            s.strand(ctl, 0.0105, 0.0075, 0.0012, R(0, 6.28), 0.04, 6, out=lambda p: Vector((p.x * 0.6, -1, 0.1)).normalized(), tip=0.72)
    return s


def paint_locks(size=256):
    """villager_hair.py's strands in his greys: darker at the root, near white along the crest."""
    a = _paint_locks(size)
    m = np.clip((a @ np.array([0.30, 0.59, 0.11]) - 0.13) / 0.32, 0, 1)[..., None]
    dark, mid, lite = np.array([0.30, 0.275, 0.245]), np.array([0.60, 0.572, 0.525]), np.array([0.82, 0.80, 0.755])
    return np.clip(np.where(m < 0.5, dark + (mid - dark) * m * 2, mid + (lite - mid) * (m - 0.5) * 2), 0, 1)
