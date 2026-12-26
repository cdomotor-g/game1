"""Penelope's hair and the fine lines of her face (build_penelope.py).

Her hair is drawn BACK: no parting. Every lock starts at the hairline and runs over the skull to one place low at the back, where the bun sits, so the locks themselves show which way it was combed.
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import athena_goddess_body as B
import athena_goddess_hair as H
import athena_goddess_paint as P

BUN = np.array([0.0, 0.104, -0.010])                                              # off the middle of the skull (H.SK): where every lock is going
SEAT = Vector((0.0, 0.133, 1.642))                                               # the middle of the bun
SIZE = (0.050, 0.041, 0.047)
# her hairline from the middle of her brow to the nape, off H.SK
EDGE = [(0.000, -0.091, 0.060), (0.018, -0.089, 0.057), (0.036, -0.083, 0.050), (0.052, -0.070, 0.038), (0.063, -0.054, 0.018), (0.071, -0.036, 0.004), (0.078, -0.014, 0.004), (0.080, 0.006, 0.014), (0.080, 0.028, 0.010),
        (0.074, 0.050, -0.026), (0.062, 0.070, -0.054), (0.042, 0.088, -0.066), (0.020, 0.095, -0.069), (0.000, 0.096, -0.070)]


def slerp(a, b, t):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    w = math.acos(max(-1, min(1, a @ b)))
    return (math.sin((1 - t) * w) * a + math.sin(t * w) * b) / max(1e-6, math.sin(w))


def cap(hit):
    half, NV = 46, 14
    rng = np.random.default_rng(8)
    e = np.array(EDGE)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]
    q = np.linspace(0, t[-1], half + 1)
    one = np.stack([np.interp(q, t, e[:, k]) for k in range(3)], 1)
    loop = np.concatenate([one, (one[1:-1] * [-1, 1, 1])[::-1]])                 # by her left to the nape and back by her right
    N = len(loop)
    ph = np.cumsum(rng.uniform(0.6, 1.5, N))                                     # locks of uneven breadth
    ph = ph / ph[-1] * 27
    crest = 0.5 + 0.5 * np.cos(TAU_(ph))
    big = 0.6 * np.sin(np.arange(N) / N * 2 * math.pi * 5 + 1) + 0.4 * np.sin(np.arange(N) / N * 2 * math.pi * 11)
    V, F, U = [], [], []
    for i in range(N):
        a = loop[i]
        up = np.clip((a[2] + 0.02) / 0.05, 0, 1)                                 # the locks from her temples go up over the ear before they go back
        low = np.clip((a[2] + 0.055) / 0.07, 0, 1)
        reach = 0.74 + 0.12 * low
        for j in range(NV):
            f = j / (NV - 1)
            d = slerp(a, BUN, f * reach)
            d = d + np.array([0, 0, 0.22 * up * math.sin(math.pi * f) * abs(a[0]) / 0.08])
            full = math.sin(math.pi * min(1, 0.03 + 0.79 * f)) ** 0.8
            lift = 0.0025 + (0.0130 + 0.0055 * np.clip(d[2] / np.linalg.norm(d), 0, 1)) * full
            lift += (0.0050 * (crest[i] - 0.45) + 0.0020 * big[i]) * math.sin(math.pi * min(1, 0.05 + 0.85 * f)) ** 0.6
            lift *= 0.62 + 0.38 * low
            lift += 0.0055 * math.exp(-(d[0] / 0.040) ** 2) * full * low           # rounded over the crown
            if j == 0:
                lift = -0.0015
            v = np.array(hit(d, lift)[:])
            wide = np.interp(v[2] - H.SK[2], [-0.06, 0.0, 0.03, 0.06], [0.072, 0.081, 0.086, 0.095])
            if abs(v[0]) > wide:                                                 # the ray met her ear, not her head
                v[0] = math.copysign(wide + 0.10 * (abs(v[0]) - wide), v[0])
            V.append(v)
    for i in range(N):
        k = (i + 1) % N
        for j in range(NV - 1):
            f = (i * NV + j, i * NV + j + 1, k * NV + j + 1, k * NV + j)
            F.append(f[::-1])
            uv = [(i / N, 1 - j / (NV - 1)), (i / N, 1 - (j + 1) / (NV - 1)), ((i + 1) / N, 1 - (j + 1) / (NV - 1)), ((i + 1) / N, 1 - j / (NV - 1))]
            U.append([P.at("cap", *p) for p in uv][::-1])
    o = B.new_mesh("Penelope_HairCap", np.array(V), F)
    lay = o.data.uv_layers.new(name="UVMap")
    for p in o.data.polygons:
        for l, a in zip(p.loop_indices, U[p.index]):
            lay.data[l].uv = a
    return o


def TAU_(x):
    return 2 * math.pi * x


def bun(tubes):
    """a ball of thick twisted locks, each wound its own way round it, loose and not quite round"""
    rng = np.random.default_rng(4)
    runs = []
    c = np.array(SEAT)
    r = np.array(SIZE)
    # a core, so that nobody sees through it
    t = np.linspace(0, 1, 7)
    runs.append((c + np.stack([0 * t, (t - 0.5) * 2 * r[1] * 0.80, 0 * t], 1), np.sqrt(np.clip(1 - ((t - 0.5) * 2) ** 2, 0.02, 1)) * r[0] * 0.80, 3))
    for tilt, spin, size, off, thick in ((0.15, 0.0, 1.00, 0.10, 0.0125), (0.55, 1.1, 0.96, 0.25, 0.0120), (0.60, 3.3, 0.95, 0.30, 0.0120), (0.45, 5.0, 0.92, 0.42, 0.0115), (0.20, 2.2, 0.62, 0.86, 0.0115), (0.35, 4.2, 0.36, 1.06, 0.0105)):
        a = np.linspace(0, 2 * math.pi * 1.04, 17) + spin
        ring = np.stack([np.cos(a) * size, 0 * a + off * 0.8, np.sin(a) * size], 1)                    # round the line that points back
        ax = np.array([math.cos(spin), 0, math.sin(spin)])
        k = tilt * 0.6
        ring = ring * math.cos(k) + np.cross(ax, ring) * math.sin(k) + ax * (ring @ ax)[:, None] * (1 - math.cos(k))
        p = c + ring * r * (0.86 + 0.05 * np.sin(a * 3 + spin))[:, None]
        rad = thick * (0.80 + 0.22 * np.sin(a * 1.5 + spin)) * np.interp(np.linspace(0, 1, 17), [0, 0.1, 0.9, 1], [0.5, 1, 1, 0.4])
        runs.append((p, rad, 4))
    return tubes("Penelope_Bun", runs, 6, "plait")


def wisps(hit, tubes):
    """soft hairs that have come loose at her temples and her nape, and round the bun"""
    rng = np.random.default_rng(11)
    runs = []
    # one soft lock from each temple, that falls before her ear and turns in at the end, a hair beside it, and two short ones at her nape
    sets = [((0.060, -0.052, 0.026), (0.073, -0.034, -0.060), .002, .007, 0.0030), ((0.057, -0.058, 0.030), (0.074, -0.044, -0.034), .002, .009, 0.0016),
            ((0.046, 0.080, -0.052), (0.044, 0.078, -0.082), .003, .007, 0.0018), ((0.012, 0.092, -0.062), (0.016, 0.086, -0.092), .003, .007, 0.0018)]
    for s in (1, -1):
        for a, b, o0, o1, w in sets:
            a, b = np.array(a) + rng.normal(0, 0.0015, 3), np.array(b) + rng.normal(0, 0.004, 3)
            p = []
            ph = rng.uniform(-0.5, 0.5)
            for t in np.linspace(0, 1, 8):
                d = a * (1 - t) + b * t
                d[1] += 0.007 * math.sin(5.0 * t + ph) * t
                p.append(hit((d[0] * s, d[1], d[2]), (o0 * (1 - t) + o1 * t) + 0.004 * math.sin(math.pi * t))[:])
            runs.append((np.array(p), w * np.array([0.5, 0.9, 1.0, 1.0, 0.85, 0.65, 0.4, 0.1]), 1))
    c, r = np.array(SEAT), np.array(SIZE)
    for k in range(5):                                                           # ends that stand out of the bun
        a = rng.uniform(0, 6.28)
        q = np.array([math.cos(a), rng.uniform(-0.1, 0.5), math.sin(a)])
        q /= np.linalg.norm(q)
        t = np.array([-math.sin(a), 0.2, math.cos(a)])
        runs.append((np.stack([c + q * r * 0.98 + t * 0.028 * u + q * (0.010 * u + 0.006 * math.sin(3 * u)) for u in np.linspace(0, 1, 5)]), [0.0016, 0.0018, 0.0014, 0.0009, 0.0002], 1))
    return tubes("Penelope_Wisps", runs, 3, "plait")


def hair(ho, tubes, set_weights):
    bv, hit = H.skull(ho)
    out = [cap(hit), bun(tubes), wisps(hit, tubes)]
    for o in out:
        set_weights(o, lambda i, p: {"Head": 1.0})
    return out


# ------------------------------------------------------------------ the years
# lines on her face, (x, z) from the front, one side: strength, breadth, points
LINES = [(0.80, 2.6, [(0.0555, 1.6600), (0.0610, 1.6625), (0.0655, 1.6660)]), (0.85, 2.6, [(0.0560, 1.6565), (0.0620, 1.6565), (0.0670, 1.6575)]), (0.75, 2.6, [(0.0550, 1.6530), (0.0605, 1.6505), (0.0650, 1.6490)]),
         (0.55, 3.4, [(0.0190, 1.6440), (0.0280, 1.6395), (0.0400, 1.6400)]), (0.42, 4.2, [(0.0165, 1.6215), (0.0225, 1.6120), (0.0270, 1.6010)]),
         (0.26, 3.0, [(0.0000, 1.7030), (0.0160, 1.7040), (0.0330, 1.7020)]), (0.22, 3.0, [(0.0000, 1.7140), (0.0140, 1.7150), (0.0280, 1.7130)])]


AH_BROW = np.array([(0.0135, 1.6752, 0.0004), (0.0165, 1.6756, 0.0016), (0.0220, 1.6766, 0.0021), (0.0300, 1.6783, 0.0021), (0.0380, 1.6796, 0.0018), (0.0440, 1.6798, 0.0014), (0.0490, 1.6788, 0.0009), (0.0530, 1.6772, 0.0003)])
H.BROW = AH_BROW                                                                 # finer and shorter than Athena's


def baby_hairs():
    """short hairs that run from her hairline out on to the skin, so that the cap has no cut edge"""
    rng = np.random.default_rng(17)
    out = []
    e = np.array(EDGE[:7])
    t = np.linspace(0, 1, len(e))
    for q in rng.uniform(0, 1, 60):
        x, y, z = (np.interp(q, t, e[:, k]) for k in range(3))
        p = np.array([x, z + H.SK[2]]) * [1.10, 1] + rng.normal(0, 0.0012, 2)
        d = np.array([0.25 + 0.5 * q, -1.0 + 0.4 * q])
        ln = rng.uniform(0.002, 0.006)
        out.append((rng.uniform(0.15, 0.45), 1.8, [tuple(p - d * 0.008), tuple(p + d * ln * 0.5), tuple(p + d * ln + rng.normal(0, 0.0012, 2))]))
    return out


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
