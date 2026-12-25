"""The five fish, cut out of the approved gear sheet (docs/art/sheets/fishing-gear.png): their painted sides become the texture, and their outlines become the
shape. A fish is a rounded body (the outline with the fins opened away) with one flat silhouette through its middle for the fins and the tail.

    import fish_kit as F
    F.cell("carp")            # a texture function for air_kit's materials: the fish's own side, its colours bled out past its edge
    F.fish(P, cat, "carp", place, length, sides=8, stations=9)

No numbers are typed for any one fish but where it lies on the sheet and how long and how thick the real one is.
"""
import math
import os

import numpy as np
import bpy  # noqa: F401  (gives mathutils)
from mathutils import Matrix, Vector  # noqa: F401
from mathutils.geometry import tessellate_polygon
from PIL import Image, ImageDraw, ImageFilter

import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "airships"))
import air_kit as A  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, "..", "..", "..", "docs", "art", "sheets", "fishing-gear.png")
# metres long, how thick for its depth, its outline on the sheet with the fins and the tail, and its body alone (x, back, belly), nose to tail, in the sheet's pixels
KINDS = {
    "sardine": dict(m=0.2, thick=0.5,
         edge=[(47.5, 511.5), (58.5, 500.5), (76, 491.5), (103.5, 487.5), (131, 484), (149.5, 474), (149.5, 482.5), (173.5, 488.5), (186, 485.5), (197.5, 492.5), (208.5, 497), (219.5, 496.5), (236, 489), (250, 482.5), (236, 505.5), (247.5, 528), (233.5, 522.5), (217.5, 513), (203.5, 516.5), (186, 527.5), (163.5, 531.5), (141, 533), (128.5, 538), (118.5, 534.5), (93.5, 531.5), (68.5, 527.5), (54.5, 518), (48.5, 513.5)],
         body=[(47.5, 508.5, 513.5), (58.5, 500.5, 521.5), (76, 492.5, 528.5), (98.5, 488.5, 532), (128.5, 485.5, 533), (158.5, 487.5, 531), (188.5, 494, 522.5), (208.5, 498.5, 515.5), (219.5, 499.5, 511.5)]),
    "carp": dict(m=0.6, thick=0.46,
         edge=[(269, 509), (284, 491), (304, 479), (326.5, 471), (364, 466.5), (390.5, 447), (409, 462.5), (431.5, 485), (440.5, 491), (456.5, 489), (474, 476), (489.5, 473), (478, 505), (485.5, 543), (469, 532.5), (457.5, 521), (439, 526), (439, 545), (419, 536), (409, 533), (391.5, 540), (383, 561.5), (366.5, 542.5), (356.5, 541), (334, 539), (309, 532.5), (286.5, 522.5), (271.5, 516)],
         body=[(269, 505, 515), (284, 491.5, 522.5), (304, 480, 531), (334, 472, 539), (364, 468, 541), (394, 471, 540), (419, 480, 535), (439, 491, 527), (457.5, 496, 519)]),
    "trout": dict(m=0.5, thick=0.56,
         edge=[(507, 507), (520.5, 495), (543, 486), (565.5, 481), (618, 476), (647, 458), (663, 477), (698, 486), (707, 484), (714, 492), (733, 490), (766.5, 478.5), (761, 506), (764.5, 537), (748, 531), (738, 518.5), (714, 521), (714, 527), (706, 543), (690.5, 536), (678, 528.5), (663, 534), (657, 549.5), (638, 535), (573, 535), (548, 532), (523, 525), (508, 515)],
         body=[(507, 503.5, 517), (523, 494, 526), (545.5, 485.5, 532), (573, 480.5, 535), (618, 477.5, 536), (663, 479.5, 533), (698, 487, 527), (718, 493, 521), (738, 495, 517)]),
    "bream": dict(m=0.4, thick=0.36,
         edge=[(795.5, 515.5), (807.5, 489), (830, 471.5), (867.5, 452.5), (895, 434), (910, 444), (932.5, 454), (960, 475.5), (978.5, 495.5), (987.5, 496.5), (1005, 486.5), (1036.5, 471.5), (1016.5, 506.5), (1032.5, 544), (1015, 536.5), (987.5, 516.5), (972.5, 524), (962.5, 536.5), (935, 549), (930, 546.5), (898.5, 551.5), (898.5, 570.5), (885, 561.5), (870, 546.5), (847.5, 544), (822.5, 535.5), (807.5, 525), (796.5, 520.5)],
         body=[(795.5, 513.5, 522.5), (807.5, 491.5, 526.5), (827.5, 474.5, 536.5), (857.5, 461.5, 545.5), (887.5, 455.5, 548), (917.5, 461.5, 545.5), (947.5, 477.5, 536.5), (972.5, 496.5, 521.5), (990, 504, 515.5)]),
    "tunny": dict(m=2.0, thick=0.66,
         edge=[(1061, 497.6), (1087.8, 475.2), (1125.2, 454.3), (1181.2, 440.9), (1205.8, 411), (1238.7, 437.9), (1289.5, 443.1), (1336.5, 419.9), (1320.8, 446.8), (1356.7, 461.8), (1405.2, 479.7), (1438.8, 491.6), (1453.8, 484.2), (1483.6, 445.3), (1510.5, 417), (1485.1, 486.4), (1509.8, 570.8), (1472.4, 542.4), (1452.3, 505.1), (1416.4, 516.3), (1371.6, 531.2), (1330.5, 543.9), (1349.2, 570.8), (1305.9, 549.9), (1267.1, 553.6), (1222.3, 555.9), (1218.5, 585.7), (1184.9, 555.9), (1147.6, 552.1), (1110.2, 546.2), (1076.6, 531.2), (1053.5, 518.5)],
         body=[(1055, 505.1, 520), (1087.8, 476.7, 536.4), (1125.2, 456.5, 547.6), (1181.2, 443.8, 554.4), (1238.7, 440.9, 555.9), (1289.5, 446.8, 552.1), (1341.7, 460.3, 539.4), (1386.5, 475.2, 527.5), (1431.4, 491.6, 511.1), (1452.3, 493.9, 503.6)]),
}
_memo = {}


def cut(kind):
    """The fish's rectangle of the sheet at twice its size, with everything outside its edge painted over in its own edge colours; and that rectangle's
    left, top and scale, to turn a place on the sheet into one in the picture."""
    if kind in _memo:
        return _memo[kind]
    e = np.array(KINDS[kind]["edge"])
    x0, y0, x1, y1 = int(e[:, 0].min()) - 2, int(e[:, 1].min()) - 2, int(e[:, 0].max()) + 3, int(e[:, 1].max()) + 3
    im = np.asarray(Image.open(SHEET).convert("RGB").crop((x0, y0, x1, y1)).resize(((x1 - x0) * 2, (y1 - y0) * 2), Image.LANCZOS), float)
    mask = Image.new("L", (im.shape[1], im.shape[0]))
    ImageDraw.Draw(mask).polygon([((x - x0) * 2, (y - y0) * 2) for x, y in e], fill=255)
    known = np.asarray(mask.filter(ImageFilter.MinFilter(5))) > 128
    paper = np.median(np.concatenate([im[0], im[-1], im[:, 0], im[:, -1]]), axis=0)     # the sheet's own paper, reached from outside the fish: a fin's corner cut across it is painted over too
    like = np.abs(im - paper).max(axis=2) < 26
    out0 = np.zeros(like.shape, bool)
    out0[[0, -1]] = like[[0, -1]]
    out0[:, [0, -1]] = like[:, [0, -1]]
    while True:
        g = out0.copy()
        for ax in (0, 1):
            for d in (1, -1):
                g |= np.roll(out0, d, ax)
        g &= like
        if (g == out0).all():
            break
        out0 = g
    for _ in range(3):                                                         # and the soft edge between ink and paper
        out0 = out0 | np.roll(out0, 1, 0) | np.roll(out0, -1, 0) | np.roll(out0, 1, 1) | np.roll(out0, -1, 1)
    known &= ~out0
    out = im.copy()
    for _ in range(400):
        if known.all():
            break
        acc, cnt = np.zeros_like(out), np.zeros(known.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            kk = np.roll(known, (dy, dx), (0, 1))
            acc += np.roll(out, (dy, dx), (0, 1)) * kk[..., None]
            cnt += kk
        new = ~known & (cnt > 0)
        out[new] = acc[new] / cnt[new][:, None]
        known = known | new
    _memo[kind] = (out, x0, y0, x1, y1)
    return _memo[kind]


def cell(kind):
    def f(h, w, inset):
        im = Image.fromarray(np.clip(cut(kind)[0], 0, 255).astype(np.uint8)).resize((w - 2 * inset, h - 2 * inset), Image.LANCZOS)
        a = np.asarray(im, float) / 255
        return np.pad(a, ((inset, inset), (inset, inset), (0, 0)), mode="edge")
    return f


def pair(top, under):
    """Two fish in one cell, one over the other: v 0 to 0.5 the first, 0.5 to 1 the second."""
    def f(h, w, inset):
        a = np.concatenate([cell(top)(h // 2, w, inset), cell(under)(h - h // 2, w, inset)])
        return a
    return f


def thin(edge, n):
    """The outline with only its n sharpest corners, for a fish seen in a heap or from far off."""
    e = [Vector(p) for p in edge]
    while len(e) > n:
        area = [abs((e[i - 1] - e[i]).cross(e[(i + 1) % len(e)] - e[i])) for i in range(len(e))]
        e.pop(area.index(min(area)))
    return [tuple(p) for p in e]


def fish(P, cat, kind, place, length=None, sides=8, stations=9, corners=None, v=(0.0, 1.0), bend=0.0, tone=1.0, lift=0.0):
    """A fish along local X (nose at -X, back up +Z), centred, put where `place` (a Matrix) says. bend: how far the tail swings, as a share of its length."""
    _, x0, y0, x1, y1 = cut(kind)
    k = KINDS[kind]
    L = length or k["m"]
    edge = k["edge"]
    ex = [p[0] for p in edge]
    s = L / (max(ex) - min(ex))
    cx = (max(ex) + min(ex)) / 2
    cy = sum((a + b) / 2 for _, a, b in k["body"]) / len(k["body"])
    uv = lambda x, y: (min(1, max(0, (x - x0) / (x1 - x0))), v[0] + (v[1] - v[0]) * min(1, max(0, (y - y0) / (y1 - y0))))

    def at(x, y, side=0.0):
        X = (x - cx) * s
        t = max(0.0, X / L + .1)
        return place @ Vector((X, side + bend * L * t * t * 2.2, (cy - y) * s))
    made = []
    st = k["body"]
    rows = []
    for i in range(stations + 1):                                              # the nose and the wrist of the tail are always kept
        f = i / stations * (len(st) - 1)
        a, b = st[int(min(f, len(st) - 2))], st[int(min(f, len(st) - 2)) + 1]
        g = f - int(min(f, len(st) - 2))
        rows.append(tuple(p + (q - p) * g for p, q in zip(a, b)))
    deep = max(b - a for _, a, b in rows)
    rings = []
    for c, a, b in rows:
        r = []
        hh = (b - a) / 2
        for j in range(sides):
            t = 2 * math.pi * (j + .5) / sides
            th = k["thick"] * s * (hh * .55 + deep / 2 * .45 * (hh * 2 / deep) ** .5 * 1.0)
            r.append((c, (a + b) / 2 - hh * math.sin(t) * .97, th * math.cos(t)))
        rings.append(r)
    was, P.smooth = P.smooth, True
    vs = [[P.bm.verts.new(at(*q)) for q in r] for r in rings]
    u0, v0, u1, v1 = A.bh.tile_uv_rect(A.W.TILE[cat])

    def face(ids):
        q = [vs[i][j] for i, j in ids]
        f = P.face(q, cat)
        if f is None:
            return
        for l in f.loops:
            i, j = ids[q.index(l.vert)]
            a, b = uv(rings[i][j][0], rings[i][j][1])
            l[P.uv].uv = (u0 + a * (u1 - u0), v0 + b * (v1 - v0))
        f[P.keep] = 1
        f[P.tl] = tone
        f.normal_update()
        c = sum((vs[i][jj].co for i in {i for i, _ in ids} for jj in range(sides)), Vector()) / (sides * len({i for i, _ in ids}))
        if f.normal.dot(f.calc_center_median() - c) < 0:
            f.normal_flip()
        f.smooth = True
        made.append(f)
    for i in range(stations):
        for j in range(sides):
            jj = (j + 1) % sides
            face([(i, j), (i, jj), (i + 1, jj), (i + 1, j)])
    out = edge if corners is None else thin(edge, corners)
    P.smooth = False
    for tri in tessellate_polygon([[Vector((x, y, 0)) for x, y in out]]):
        p = [out[i] for i in tri]
        A.uvquad(P, cat, [at(x, y) for x, y in p], [uv(x, y) for x, y in p], None, tone)
    P.smooth = was
    return made


def tex_tangle(h, w, inset):
    """A heap of tarred net seen close: layer over layer of cords, knots where they cross, dark between."""
    u, v = A._uv(h, w, inset)
    a = np.full((h, w), .22)
    r = np.random.default_rng(12)
    for layer in range(4):
        n = 7
        ph1, ph2 = r.uniform(0, 1, 2)
        wob = .030 * np.sin(2 * np.pi * (u * 2 + ph1)) + .026 * np.sin(2 * np.pi * (v * 2 + ph2 + layer * .3))
        for sg in (1, -1):
            q = (u + sg * v) * n / 1.0 + ph1 * 3 + wob * n * (1 + .4 * layer) * 1.0
            d = np.abs((q % 1.0) - .5) / n
            wd = .0105
            c = np.clip(1 - d / wd, 0, 1)
            tw = .82 + .25 * np.sin((u - sg * v) * 2 * np.pi * 46)
            lit = (.42 + .19 * layer) * tw
            a = np.where(d < wd * 1.9, a * .72, a)
            a = np.where(c > 0, lit * (.55 + .45 * np.sqrt(np.clip(c, 0, 1))), a)
    return a[..., None] * np.array((1.0, .95, .86))


def basket(P, o, wicker, rope):
    """The fish basket, 0.48 m across the rim and 0.34 m high, standing on o, a rope handle fore and aft."""
    Z, Y = A.Z, A.Y
    V = lambda *p: A.Vector(p)
    o = A.Vector(o)
    rows = [(0, .175), (.10, .205), (.22, .228), (.33, .238)]
    n = 12
    for inn in (0, 1):
        rw = rows if not inn else [rows[1], rows[-1]]
        for (z0, a0), (z1, a1) in zip(rw, rw[1:]):
            for k in range(n):
                t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
                c = lambda r, t, z: o + V((r - inn * .018) * math.cos(t), (r - inn * .018) * math.sin(t), z)
                u0, u1 = (k % 6) / 6, (k % 6 + 1) / 6
                m = V(math.cos((t0 + t1) / 2), math.sin((t0 + t1) / 2), 0) * (-1 if inn else 1)
                A.uvquad(P, wicker, [c(a0, t0, z0), c(a0, t1, z0), c(a1, t1, z1), c(a1, t0, z1)], [(u0, z0 / .34), (u1, z0 / .34), (u1, z1 / .34), (u0, z1 / .34)], m, .70 + .1 * z0 if inn else 1.0)
    A.poly(P, wicker, [o + V(.186 * math.cos(2 * math.pi * k / 8), .186 * math.sin(2 * math.pi * k / 8), .10) for k in range(8)], Z)
    A.ring_bar(P, wicker, o + V(0, 0, .335), Z, .234, .024, seg=12, sides=4)
    for sg in (1, -1):
        A.ring_bar(P, rope, o + V(0, sg * .235, .335), Y, .072, .016, seg=5, sides=3, arc=(0, math.pi))
