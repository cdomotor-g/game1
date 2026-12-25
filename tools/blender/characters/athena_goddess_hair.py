"""Athena herself: her hair and her brows (build_athena_goddess.py).

What the second round taught (README.md, "Hair that is plaited" and "Brows"):
  - a cap needs its own relief: locks combed from the parting, or it reads as a helmet however well it is painted;
  - a plait is fat where a strand crosses in front and thin where it dives, and it hangs CLEAR of the head from behind the ear down, or it reads as a rope stuck on;
  - brows: the INNER end is never the high one. Inner ends up is a sad face at any thickness.
"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import athena_goddess_body as B
import athena_goddess_paint as P

SK = Vector((0, 0.012, 1.655))                                                  # the middle of her skull, standing in the bind pose

# the parting, brow to nape (y, z off SK), and the hairline below it (x, y, z off SK)
PART = [(-0.090, 0.060), (-0.083, 0.078), (-0.070, 0.098), (-0.035, 0.118), (0.010, 0.124), (0.055, 0.112), (0.090, 0.080), (0.110, 0.035), (0.108, -0.010), (0.104, -0.036), (0.097, -0.060)]
EDGE = [(0.008, -0.091, 0.056), (0.034, -0.084, 0.049), (0.054, -0.068, 0.034), (0.066, -0.048, 0.010), (0.074, -0.024, -0.004), (0.080, 0.002, 0.012), (0.080, 0.028, 0.010), (0.074, 0.050, -0.026),
        (0.062, 0.070, -0.054), (0.042, 0.090, -0.066), (0.012, 0.096, -0.068)]


def skull(ho):
    bv = BVHTree.FromObject(ho, bpy.context.evaluated_depsgraph_get())

    def hit(d, off):
        d = Vector(d).normalized()
        p, *_ = bv.ray_cast(SK + d * 0.35, -d)
        return (p if p else SK + d * 0.09) + d * off
    return bv, hit


def smooth_line(pts, n, rounds=6):
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    tt = np.linspace(0, t[-1], n)
    m = np.stack([np.interp(tt, t, pts[:, k]) for k in range(3)], 1)
    for _ in range(rounds):
        m[1:-1] = (m[:-2] + 2 * m[1:-1] + m[2:]) / 4
    return m, tt, t[-1]


def cap(hit):
    """her hair combed back from the parting: a full, thick cap cut into locks, each with its own height"""
    NU, NV = 45, 11
    rng = np.random.default_rng(5)
    q = np.linspace(0, len(PART) - 1, NU)
    I = np.arange(len(PART))
    pa = np.stack([0 * q, np.interp(q, I, [a for a, _ in PART]), np.interp(q, I, [b for _, b in PART])], 1)
    ed = np.stack([np.interp(q, I, [e[i] for e in EDGE]) for i in range(3)], 1)
    V, F, U = [], [], []
    for s in (1, -1):
        b0 = len(V)
        # locks: every column a crest or a hollow, no two alike
        crest = np.where(np.arange(NU) % 2 == 0, 1.0, -0.8) * rng.uniform(0.55, 1.25, NU) + 0.7 * np.sin(np.arange(NU) * 0.9 + s)
        for i in range(NU):
            a = pa[i] / np.linalg.norm(pa[i])
            for j in range(NV):
                t = j / (NV - 1)
                k = min(NU - 1, max(0, i + 3.0 * math.sin(math.pi * t) * (0.4 if i > 24 else 1.0)))      # combed back as it falls, not straight down
                e = np.array([np.interp(k, np.arange(NU), ed[:, c]) for c in range(3)])
                e /= np.linalg.norm(e)
                d = a * (1 - t) + e * t
                full = math.sin(math.pi * min(1.0, 0.16 + 0.80 * t))
                lift = 0.0045 + (0.0165 - 0.0050 * t) * full ** 0.8
                lift += 0.0030 * crest[i] * math.sin(math.pi * min(1, 0.06 + 0.90 * t)) ** 0.7
                lift *= min(1.0, 0.16 + i / 9)
                if j == NV - 1:
                    lift = -0.0015
                p = hit((d[0] * s, d[1], d[2]), lift)
                if j == 0:
                    p.x = 0
                    p.z -= 0.0022                                                # the parting lies in a dip
                V.append(p[:])
        for i in range(NU - 1):
            for j in range(NV - 1):
                a, b = b0 + i * NV + j, b0 + (i + 1) * NV + j
                f = (a, a + 1, b + 1, b)
                F.append(f if s < 0 else f[::-1])
                uv = [(i / (NU - 1), 1 - j / (NV - 1)), (i / (NU - 1), 1 - (j + 1) / (NV - 1)), ((i + 1) / (NU - 1), 1 - (j + 1) / (NV - 1)), ((i + 1) / (NU - 1), 1 - j / (NV - 1))]
                uv = [P.at("cap", (0.5 * u if s > 0 else 0.5 + 0.5 * u), v) for u, v in uv]
                U.append(uv if s < 0 else uv[::-1])
    o = B.new_mesh("Goddess_HairCap", np.array(V), F)
    lay = o.data.uv_layers.new(name="UVMap")
    for p in o.data.polygons:
        for l, a in zip(p.loop_indices, U[p.index]):
            lay.data[l].uv = a
    return o


# her right plait: over the temple, behind the ear and down beside the neck. d: a direction off SK and how far off the skin; p: a place
WAY = [("d", 0.046, -0.054, 0.092, .000), ("d", 0.060, -0.028, 0.092, .009), ("d", 0.071, 0.006, 0.080, .015), ("d", 0.076, 0.038, 0.054, .017), ("d", 0.078, 0.062, 0.018, .017),
       ("p", 0.081, 0.088, 1.636), ("p", 0.076, 0.099, 1.604), ("p", 0.069, 0.102, 1.572), ("p", 0.063, 0.099, 1.544), ("p", 0.059, 0.093, 1.518)]


def plaits(hit, tubes):
    runs, ties = [], []
    for s in (1, -1):
        pts = np.array([hit((s * w[1], w[2], w[3]), w[4])[:] if w[0] == "d" else (s * w[1], w[2], w[3]) for w in WAY])
        n = 66
        m, tt, L = smooth_line(pts, n, 5)
        tg = np.gradient(m, axis=0)
        tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        out = m - np.array(SK) - [0, 0.0, 0]
        out[:, 2] *= 0.35                                                        # where it hangs, its face looks out and back, not down
        out -= tg * (out * tg).sum(1, keepdims=True)
        out /= np.linalg.norm(out, axis=1, keepdims=True)
        up = np.cross(tg, out)
        size = np.interp(tt / L, [0, 0.10, 0.35, 0.72, 0.93, 1], [0.35, 0.74, 1.0, 1.02, 0.66, 0.50])
        turns = np.cumsum(1 / np.interp(tt / L, [0, 0.4, 0.75, 1], [0.052, 0.068, 0.064, 0.046])) * (tt[1] - tt[0])      # tighter where it is thin
        for k in range(3):
            a = 2 * math.pi * (turns + k / 3)
            c = m + (up * np.sin(a)[:, None] * 0.0146 + out * np.sin(2 * a)[:, None] * 0.0070) * size[:, None]
            r = (0.0112 + 0.0028 * np.sin(2 * a)) * size                        # full in front, thin where it dives
            runs.append((c, r, 3))
        end, dr = m[-1], tg[-1]
        ties.append((np.stack([end + dr * h for h in (-0.0035, -0.002, 0.002, 0.0035)]), [0.0068, 0.0086, 0.0086, 0.0068], 1))
        for k in range(4):                                                       # the loose ends below the tie
            a = k * 1.57 + 0.4
            sp = (up[-1] * math.cos(a) + out[-1] * math.sin(a))
            runs.append((np.stack([end + dr * h + sp * w for h, w in ((0, 0.002), (0.009, 0.0045), (0.018, 0.005), (0.027, 0.003 + 0.002 * (k % 2)))]), [0.0042, 0.0052, 0.0038, 0.0006], 1))
    return tubes("Goddess_Plaits", runs, 6, "plait"), tubes("Goddess_HairTies", ties, 6, "leather")


def wisps(hit, tubes):
    """the short hairs that will not stay in: they break the hard edge at the temples, the nape and along the plaits"""
    rng = np.random.default_rng(11)
    runs = []
    # start (x, y, z off SK), end, how far off the skin at start and end
    sets = [((0.046, -0.076, 0.046), (0.066, -0.058, -0.012), .004, .007), ((0.060, -0.058, 0.026), (0.071, -0.046, -0.040), .004, .006), ((0.070, -0.036, 0.012), (0.074, -0.028, -0.052), .003, .007),
            ((0.030, -0.080, 0.064), (0.058, -0.066, 0.030), .010, .013), ((0.052, 0.082, -0.048), (0.050, 0.080, -0.090), .004, .008), ((0.030, 0.092, -0.056), (0.026, 0.084, -0.098), .004, .006)]
    for s in (1, -1):
        for a, b, o0, o1 in sets:
            a, b = np.array(a) + rng.normal(0, 0.003, 3), np.array(b) + rng.normal(0, 0.005, 3)
            p = []
            for t in np.linspace(0, 1, 6):
                d = a * (1 - t) + b * t
                p.append(hit((d[0] * s, d[1], d[2]), (o0 * (1 - t) + o1 * t) + 0.005 * math.sin(math.pi * t) + 0.0015 * math.sin(7 * t + 3 * o1 * 100))[:])
            runs.append((np.array(p), [0.0013, 0.0019, 0.0018, 0.0014, 0.0009, 0.0002], 1))
    return tubes("Goddess_Wisps", runs, 3, "plait")


def hair(ho, tubes, set_weights):
    bv, hit = skull(ho)
    c = cap(hit)
    pl, ti = plaits(hit, tubes)
    w = wisps(hit, tubes)
    for o in (c, pl, ti, w):
        set_weights(o, lambda i, p: {"Head": 1.0})
    return [c, pl, ti, w]


# ------------------------------------------------------------------ brows
# x, height of the middle line, half its height: low and full by the nose, rising to a corner two thirds out, then down a little to a point
BROW = np.array([(0.0125, 1.6750, 0.0005), (0.0155, 1.6753, 0.0019), (0.0220, 1.6764, 0.0026), (0.0300, 1.6780, 0.0026), (0.0380, 1.6794, 0.0023), (0.0440, 1.6799, 0.0019), (0.0500, 1.6793, 0.0014), (0.0555, 1.6778, 0.0009), (0.0605, 1.6760, 0.0003)])


def brow_line(x):
    return np.interp(x, BROW[:, 0], BROW[:, 1]), np.interp(x, BROW[:, 0], BROW[:, 2])


def brows(ho):
    """a thin raised strip on each brow, lying in the skin at its edges; brow_hairs() paints the soft edge round it"""
    bv = BVHTree.FromObject(ho, bpy.context.evaluated_depsgraph_get())
    xs = np.linspace(BROW[0, 0], BROW[-1, 0], 15)
    prof = [(-0.9, -0.0005), (-0.4, 0.0006), (0.4, 0.0007), (0.9, -0.0005)]
    V, F, U = [], [], []
    for s in (1, -1):
        b0 = len(V)
        for i, x in enumerate(xs):
            z, h = brow_line(x)
            for k, off in prof:
                jag = 0.0004 * math.sin(i * 2.7 + k * 5) * (abs(k) == 1)
                p, n, *_ = bv.ray_cast(Vector((s * x, -0.3, z + k * h + jag)), Vector((0, 1, 0)))
                V.append((p + n * off * min(1, h / 0.0018))[:])
        for i in range(len(xs) - 1):
            for j in range(3):
                a = b0 + i * 4 + j
                f = (a, a + 4, a + 5, a + 1)
                F.append(f if s > 0 else f[::-1])
                uv = [P.at("brow", i / 14, j / 3), P.at("brow", (i + 1) / 14, j / 3), P.at("brow", (i + 1) / 14, (j + 1) / 3), P.at("brow", i / 14, (j + 1) / 3)]
                U.append(uv if s > 0 else uv[::-1])
    o = B.new_mesh("Goddess_Brows", np.array(V), F)
    lay = o.data.uv_layers.new(name="UVMap")
    for p in o.data.polygons:
        for l, a in zip(p.loop_indices, U[p.index]):
            lay.data[l].uv = a
    return o


def brow_hairs(o):
    """fine hairs in the face tile round each brow (0 to 1): run before the head's picture is laid out again"""
    from mathutils.interpolate import poly_3d_calc
    from PIL import Image, ImageDraw, ImageFilter
    u0, v0, u1, v1 = P.TILES["face"]
    w, h = round((u1 - u0) * 1024) * 3, round((v1 - v0) * 1024) * 3
    m = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(m)
    me = o.data
    lay = me.uv_layers.active
    bv = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [p.vertices[:] for p in me.polygons])
    rng = np.random.default_rng(3)

    def dot(x, z):
        q, n, f, _ = bv.ray_cast(Vector((x, -0.3, z)), Vector((0, 1, 0)))
        if q is None:
            return None
        p = me.polygons[f]
        k = poly_3d_calc([me.vertices[i].co for i in p.vertices], q)
        U = np.array([lay.data[l].uv[:] for l in p.loop_indices])
        a, b = (np.array(k)[:, None] * U).sum(0)
        return (a / 0.449 * w, (b - 0.34) / 0.656 * h) if a < 0.4495 else None
    for s in (1, -1):
        for _ in range(420):
            x = rng.uniform(BROW[0, 0] - 0.0015, BROW[-1, 0])
            z, hh = brow_line(x)
            z += rng.normal(0, 1) * (hh * 0.55 + 0.0003)
            ln, sl = rng.uniform(0.003, 0.006), (0.9 if x < 0.018 else 0.45 if x < 0.040 else -0.25)
            a, b = dot(s * x, z - ln * sl * 0.3), dot(s * (x + ln), z + ln * sl * 0.3)
            if a and b and abs(a[0] - b[0]) + abs(a[1] - b[1]) < 90:
                dr.line([a, b], fill=int(rng.uniform(150, 255)), width=3)
    m = m.filter(ImageFilter.GaussianBlur(1.2)).resize((w // 3, h // 3), Image.LANCZOS)
    return np.asarray(m, np.float32) / 255


def lids(o):
    """the shade the pack paints on her eyelids (0 to 1), to be lifted: it reads as tired"""
    from PIL import Image, ImageDraw, ImageFilter
    u0, v0, u1, v1 = P.TILES["face"]
    w, h = round((u1 - u0) * 1024), round((v1 - v0) * 1024)
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    lay = o.data.uv_layers.active
    for p in o.data.polygons:
        c = sum((o.data.vertices[i].co for i in p.vertices), Vector()) / len(p.vertices)
        U = [lay.data[l].uv for l in p.loop_indices]
        if 0.012 < abs(c.x) < 0.062 and 1.643 < c.z < 1.6735 and c.y < -0.04 and all(q[0] < 0.4495 for q in U):
            d.polygon([(a / 0.449 * w, (b - 0.34) / 0.656 * h) for a, b in U], fill=255, outline=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
