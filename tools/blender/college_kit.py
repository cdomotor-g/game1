"""Pieces the University and the Library share (build_university.py, build_library.py; docs/art/sheets/university.md, library.md), all in the middle
castle's materials: its weathered limestone, slate, red ridge tiles, red plank doors, dark timber and iron (castle_kit.py, castle_stone.py,
build_castle.py), and the observatory's green copper and brass. The frame is the plan's: metres, x to the right, y up, z towards the front.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C          # noqa: E402
import build_house as bh    # noqa: E402
import round_kit as K       # noqa: E402
import castle_kit as Q      # noqa: E402
import castle_stone as W    # noqa: E402
import build_castle as BC   # noqa: E402
import build_observatory as ex  # noqa: E402
import build_observatory_interior as oi  # noqa: E402

P, box, quad, wall = Q.P, Q.box, Q.quad, Q.wall
REF = 3.0
DRIPS, SOOT, RUNOFF = [], [], []          # where the weather has been: under sills and ledges, at a flue's mouth, below a copper roof
STAGED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "staged")
TILES = {n: BC.TILES[n] for n in ("stone", "stone_b", "stone_c", "runs", "runs_b", "moss", "moss_b", "dress", "slate", "earth", "red", "ridge", "wood", "barrel")}
TILES.update({"copper": BC.TILES["ground"], "leaf": BC.TILES["planks"], "brass": BC.TILES["thatch"], "dial": (160, 128, 224, 192), "flag": (0, 64, 64, 128)})
SWATCHES = [BC.SWATCHES[0], BC.SWATCHES[1], BC.SWATCHES[2], (0.10, 0.08, 0.07), (0.93, 0.70, 0.34), BC.SWATCHES[5], (0.88, 0.82, 0.66)]


def textures(wear=1.0):
    """The castle's own tiles; `wear` is how old the stone looks (1.0 is the castle's)."""
    T, O = BC.textures(), ex.PAL
    cu = K.mix(O["copper"]["base"], O["copper"]["light"], 0.3)
    keep = {k: v for k, v in T.items() if k in TILES}
    keep.update({n: (lambda h, w, k=k, i=i: W.old_stone(h, w, BC.LIME, own=i, kind=k, wear=wear)) for i, (n, k) in enumerate((
        ("stone", "wall"), ("stone_b", "wall"), ("stone_c", "wall"), ("runs", "runs"), ("runs_b", "runs"), ("moss", "moss"), ("moss_b", "moss"), ("dress", "dress")))})
    keep.update({
        "copper": lambda h, w: C.tint(0.5 * K.swatch("plaster", h, w, O["copper"]["base"]) + 0.5 * K.swatch("rock", h, w, O["copper"]["base"]), cu),
        "brass": lambda h, w: K.swatch("plaster", h, w, ex.BRASS["base"]),
        "leaf": lambda h, w: K.swatch("grass", h, w, (0.21, 0.29, 0.12)),
        "dial": lambda h, w: oi.tex_clock(h, w),
        "flag": lambda h, w: W.old_stone(h, w, BC.LIME, own=9, kind="dress", rows=5),
    })
    return keep


def extra(p, kd, n, rgb):
    bh.KIND.setdefault("ground", -1)                                # the castle's own grass, which these two don't carry
    r, g, b = BC.extra(p, kd, n, rgb) if kd != bh.KIND["earth"] else tuple(v * (0.84 + 0.18 * bh.vnoise3(p, 2.4)) for v in rgb)
    K_ = bh.KIND
    if kd == K_["copper"]:                                          # rain down the copper: streaks from the top, darkest beside the seams
        t = math.atan2(p.y, p.x)
        d = min(.85, .55 * bh.vnoise3(Vector((p.x * 1.3, p.y * 1.3, p.z * .5)), .9) + .55 * bh._sm(.45, .75, bh.vnoise3(Vector((math.cos(t) * 9, math.sin(t) * 9, p.z * .22)), 1.0)))
        r, g, b = (v * (1 - d + d * q) for v, q in zip((r, g, b), ex.DK["copper"]))
    if kd in (K_["stone"], K_["dress"]) and abs(n.z) < .6:
        d = max((drip(p, n, s) for s in DRIPS), default=0.0) if kd == K_["stone"] else 0.0
        r, g, b = r * (1 - .86 * d), g * (1 - .875 * d), b * (1 - .89 * d)
        for (x, y, z, rad) in RUNOFF:                               # green from the copper on the stone below it
            if z - .9 < p.z < z + .3 and math.hypot(p.x - x, p.y - y) < rad:
                m = bh._sm(.38, .66, bh.vnoise3(p, 1.1)) * bh._sm(z - .9, z, p.z)
                r, g, b = r * (1 - .42 * m), g * (1 - .10 * m), b * (1 - .26 * m)
    if kd in (K_["stone"], K_["dress"], K_.get("sw5", -9)):
        for (x, y, z, rad) in SOOT:                                 # soot at the chimney's top
            if math.hypot(p.x - x, p.y - y) < rad:
                q = 1 - .62 * bh._sm(z - 2.2, z + .1, p.z)
                r, g, b = r * q, g * q, b * q
    if kd == K_["wood"]:                                            # timber left bare goes silver
        q = .80 + .25 * bh.vnoise3(p, 3.0)
        r, g, b = r * q * .90, g * q * 1.02, b * q * 1.20
    if kd == K_["red"]:                                             # paint faded low down, where the wet and the boots reach
        q = 1 - bh._sm(.1, 1.0, p.z)
        r, g, b = r * (1 - .20 * q), g * (1 - .02 * q), b * (1 - .02 * q)
    if kd == bh.KIND["leaf"]:
        r, g, b = (v * (0.75 + 0.4 * bh.vnoise3(p, 4)) for v in (r, g, b))
    return tuple(min(1.0, max(0.0, v)) for v in (r, g, b))


def drip(p, n, s):
    """How dark the rain has left the wall at `p`, under the ledge `s` = (its frame, its inverse, width, how far down, a number of its own)."""
    M, I, w, L, own = s
    q = I @ p
    if abs(q.y) > .06 or not -L - .01 <= q.z <= .02 or abs(q.x) > w / 2 + .01:
        return 0.0
    k = round((q.x + w / 2) / DW)
    h = (math.sin(((k // 2) * 12.9898 + own * 78.233)) * 43758.5453) % 1.0
    end = math.exp(-((abs(q.x) - w / 2 + .22) / .16) ** 2)          # most of it leaves a sill at its two ends
    a = min(1.0, max(end, .95 * bh._sm(.30, .75, h)) + .16) * (0 if abs(q.x) > w / 2 - .01 else 1)
    return a * max(0.0, 1 + q.z / (L * (.45 + .55 * h))) ** .55


DW = 0.26


def drips(x, y, z, look, w, L, at=None):
    """Mark a ledge that rain runs off: its underside in the middle is at (x, y, z); streaks L long go down the wall below it."""
    M = at or Q.at(x, y, z, look)
    DRIPS.append((M, M.inverted(), w, L, len(DRIPS) + 1))


def wet(B):
    """After W.lay: cut the walls under every marked ledge finely enough for the streaks to be painted. No surface moves."""
    bm, stone = B.bm, bh.KIND["stone"]
    for M, I, w, L, own in DRIPS:
        n = (M.to_3x3() @ Vector((0, -1, 0))).normalized()
        live = []
        for f in bm.faces:
            if f[B.kind] == stone:
                f.normal_update()
                if f.normal.dot(n) > .99:
                    qs = [I @ v.co for v in f.verts]
                    if abs(qs[0].y) < .06 and min(q.x for q in qs) < w / 2 and max(q.x for q in qs) > -w / 2 and min(q.z for q in qs) < 0 and max(q.z for q in qs) > -L:
                        live.append(f)
        m = max(2, round(w / DW))
        cuts = [((-w / 2 + w * i / m, 0, 0), (1, 0, 0)) for i in range(m + 1)] + [((0, 0, zz), (0, 0, 1)) for zz in (0, -.42 * L, -L)]
        cuts.sort(key=lambda c: 0 if c[0] in ((-w / 2, 0, 0), (w / 2, 0, 0), (0, 0, 0), (0, 0, -L)) else 1)
        for co, no in cuts:                                         # the four edges first, then only what lies inside them
            live = [f for f in live if f.is_valid]
            geom = live + list({e for f in live for e in f.edges}) + list({v for f in live for v in f.verts})
            if not geom:
                break
            cut = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-4, plane_co=M @ Vector(co), plane_no=M.to_3x3() @ Vector(no))
            live = []
            for f in cut["geom"]:
                if isinstance(f, bmesh.types.BMFace):
                    c = I @ f.calc_center_median()
                    if abs(c.x) < w / 2 and -L < c.z < 0:
                        live.append(f)


def seams(B, tile="copper", n=12):
    """Cut a round roof on the plan's middle into 2n strips, so that its weather can run down it."""
    for i in range(n):
        a = math.pi * i / n + math.pi / 8 + .01
        live = [f for f in B.bm.faces if f[B.kind] == bh.KIND[tile] and f.calc_area() > .25]
        bmesh.ops.bisect_plane(B.bm, geom=live + list({e for f in live for e in f.edges}) + list({v for f in live for v in f.verts}), dist=1e-4, plane_co=(0, 0, 0), plane_no=(-math.sin(a), math.cos(a), 0))


class trimmed:
    """Whatever is put on a wall inside this block loses the faces that lie hidden against the wall."""

    def __init__(self, B, M):
        self.B, self.n = B, None
        self.M = M

    def __enter__(self):
        self.old = set(self.B.bm.faces)

    def __exit__(self, *a):
        n = (self.M.to_3x3() @ Vector((0, 1, 0))).normalized()
        gone = []
        for f in self.B.bm.faces:
            if f not in self.old:
                f.normal_update()
                if f.normal.dot(n) > .97:
                    gone.append(f)
        bmesh.ops.delete(self.B.bm, geom=gone, context="FACES")


def roof(B, axis, a0, a1, mid, hw, ye, yr, over=0.4, verge=0.14):
    """The castle's roof, with a tile closing each end of its ridge."""
    BC.roof(B, axis, a0, a1, mid, hw, ye, yr, over=over, verge=verge)
    pitch = (yr - ye) / hw
    top = yr + 0.14 * math.sqrt(1 + pitch ** 2) - .05
    for a, s in ((a0 - verge, -1), (a1 + verge, 1)):
        p = P(a, top, mid) if axis == "x" else P(mid, top, a)
        d = Q.D(s, 0, 0) if axis == "x" else Q.D(0, 0, s)
        C.frustum(B, "ridge", p - d * .05, p + d * .02, .215, .205, n=6, caps=(False, True), ref=.9)


# ------------------------------------------------------------------ openings (each stands on the wall, as the castle's do)
def head_y(pts, x):
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if min(xa, xb) - 1e-6 <= x <= max(xa, xb) + 1e-6 and abs(xa - xb) > 1e-6:
            return ya + (yb - ya) * (x - xa) / (xb - xa)
    return pts[0][1]


def ribbon(B, pts, wide, y, deep, tile="stone", out=0.0):
    """Stones set end to end along a line of (x, z) points."""
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, yb - ya)
        if L < 1e-4:
            continue
        nx, ny = (yb - ya) / L, -(xb - xa) / L
        B.box(tile, ((xa + xb) / 2 + nx * out, y, (ya + yb) / 2 + ny * out), (L * (1 + 0.5 * wide / max(L, .2)), deep, wide), rotm=Matrix.Rotation(-math.atan2(yb - ya, xb - xa), 3, "Y"), ref=2.0)


def window(B, x, y, z, look, w, h, kind="pointed", lights=2, bars=4, rim=0.24, louvre=False, at=None):
    """A tall leaded window: stone jambs laid in courses, a stone head, a sill, stone mullions whose lights have heads of their own."""
    M = at or Q.at(x, y, z, look)
    drips(0, 0, 0, None, w + 2 * rim + .22, min(1.25, .55 * h + .2), at=M @ Matrix.Translation((0, 0, -.18)))
    with trimmed(B, M), K.placed(B, M):
        rise = w * (0.72 if kind == "pointed" else 0.5)
        s = h - rise
        pts = Q.arch_head(B, "stone", w, s, kind, rise=rise)
        B.assign([B.quad([B.bm.verts.new((a, -0.03, b)) for a, b in [(w / 2, 0)] + pts + [(-w / 2, 0)]], (0, -1, 0))], "sw0" if louvre else "sw2")
        n = max(2, round(s / 0.56))
        for sx in (-1, 1):
            for i in range(n):
                ww = rim + (0.09 if i % 2 else 0)
                B.box("stone", (sx * (w / 2 + ww / 2 - .01), 0.0, s * (i + .5) / n), (ww, 0.26, s / n - .012), ref=2.0)
        ribbon(B, pts if w > 1.4 else pts[::2], rim, 0.0, 0.26, out=rim / 2 - .01)
        B.box("stone", (0, -0.05, -0.09), (w + 2 * rim + .22, .38, 0.18), bevel=0.02, ref=2.0)
        if louvre:
            m = round((h - .1) / 0.32)
            for i in range(m):
                zz = 0.10 + (h - 0.25) * i / m
                half = w / 2 if zz < s else max(0.05, max((a for a, b in pts if b >= zz), default=0.05))
                B.box("wood", (0, -0.07, zz + .08), (2 * half, 0.17, 0.035), rotm=Matrix.Rotation(math.radians(38), 3, "X"), orient="long")
            return
        for k in range(1, lights):
            xx = -w / 2 + w * k / lights
            top = head_y(pts, xx)
            B.box("stone", (xx, -0.07, top / 2), (0.09, 0.10, top), ref=2)
        if lights > 1 and w > 1.3:                                          # each light's own little arch
            lw = w / lights
            for k in range(lights):
                c = -w / 2 + lw * (k + .5)
                hd = Q.arch_head(B, "stone", lw, s - lw * .15, kind, rise=lw * .7)
                ribbon(B, [(c + a, b) for a, b in hd[::3]], 0.07, -0.065, 0.08)
        for k in range(1, bars):
            B.box("sw1", (0, -0.05, s * k / bars), (w, 0.03, 0.03))


def rose(B, x, y, z, look, r, spokes=8, at=None):
    """A small round window with stone spokes."""
    M = at or Q.at(x, y, z, look)
    with trimmed(B, M), K.placed(B, M):
        ring = lambda q, n: [(q * math.cos(2 * math.pi * i / n), q * math.sin(2 * math.pi * i / n)) for i in range(n)]      # noqa: E731
        B.assign([B.quad([B.bm.verts.new((a, -.03, b)) for a, b in ring(r, 20)], (0, -1, 0))], "sw2")
        n = 14
        for i in range(n):
            a = 2 * math.pi * (i + .5) / n
            q = r + .10
            B.box("stone", (q * math.cos(a), 0, q * math.sin(a)), (.24, .26, 2 * math.pi * (r + .2) / n - .01), rotm=Matrix.Rotation(-a, 3, "Y"), ref=2.0)
        for i in range(spokes // 2):
            a = math.pi * i / (spokes // 2)
            B.box("stone", (0, -.05, 0), (2 * r, .06, .06), rotm=Matrix.Rotation(-a, 3, "Y"), ref=2.0)


def shutters(B, x, y, z, look, w, h, hole=False, mended=None):
    """A pair of closed red plank shutters in a stone frame, with iron straps."""
    M = Q.at(x, y, z, look)
    drips(0, 0, 0, None, w + .60, 1.0, at=M @ Matrix.Translation((0, 0, -.18)))
    with trimmed(B, M), K.placed(B, M):
        n = 3
        for s in (-1, 1):
            for i in range(n):
                q = w / 2 / n
                B.box("barrel" if mended == s * (i + 1) else "red", (s * q * (i + .5), -0.05, h / 2), (q - .014, .07, h), orient="long_v", ref=1.8)
            for zf in (.18, .82):
                B.box("sw1", (s * w * .26, -.095, h * zf), (w * .42, .025, .06))
            for i in range(4):
                ww = .22 + (.08 if i % 2 else 0)
                B.box("stone", (s * (w / 2 + ww / 2), 0, h * (i + .5) / 4), (ww, .26, h / 4 - .012), ref=2.0)
        B.box("sw0", (0, -.02, h / 2), (w, .06, h))
        B.box("stone", (0, 0, h + .13), (w + .66, .28, .26), bevel=.02, ref=2.0)
        B.box("stone", (0, -.05, -.09), (w + .60, .38, .18), bevel=.02, ref=2.0)
        if hole:
            F = Matrix.Translation((w * .20, -.09, h * .55)) @ Matrix.Rotation(math.pi / 2, 4, "X")
            with K.placed(B, F):
                K.round_wall(B, "brass", (0, 0), [(.15, 0), (.15, .04), (.09, .04)], n=16, ref=1, smooth=False)
                K.disc(B, "sw0", (0, 0), .09, .02, n=14)


def leaves(B, x, y, z, look, w, h, rim=0.34, step=True):
    """A pair of red plank leaves under a round stone head; the leaves come back as builders of their own, hung on their hinges."""
    s0 = h - w / 2
    out = {}
    M0 = Q.at(x, y, z, look)
    with trimmed(B, M0), K.placed(B, M0):
        pts = Q.arch_head(B, "stone", w, s0, "round")
        B.assign([B.quad([B.bm.verts.new((a, -.01, b)) for a, b in [(w / 2, 0)] + pts + [(-w / 2, 0)]], (0, -1, 0))], "sw0")
        m = max(3, round(s0 / .42))
        for s in (-1, 1):
            for i in range(m):
                ww = rim + (.10 if i % 2 else 0)
                B.box("stone", (s * (w / 2 + ww / 2 - .01), -.02, s0 * (i + .5) / m), (ww, .34, s0 / m - .012), ref=2.0)
        ribbon(B, pts, rim, -.02, .34, out=rim / 2 - .01)
        if step:
            B.box("stone", (0, -.42, .06), (w + 1.0, .74, .12), bevel=.02, ref=2.0)
            B.box("stone", (0, -.26, .16), (w + .6, .42, .10), bevel=.02, ref=2.0)
    for s, name in ((-1, "door-l"), (1, "door-r")):
        L = C.Builder()
        M = Q.at(x, y, z, look) @ Matrix.Translation((s * w / 2, -.08, 0))
        with K.placed(L, M):
            n = max(3, round(w / 2 / .24))
            q = w / 2 / n
            for i in range(n):
                xi, xo = w / 2 - q * (i + 1), w / 2 - q * i                 # from the hinge towards the middle, measured from the door's own middle
                top = s0 + math.sqrt(max(0, w * w / 4 - ((xi + xo) / 2) ** 2)) - .02
                L.box("red", (-s * q * (i + .5), 0, top / 2 + .02), (q - .014, .09, top - .02), orient="long_v", ref=1.8)
            for zz in (h * .16, h * .52):
                L.box("sw1", (-s * w * .235, -.055, zz), (w * .43, .025, .09))
                for i in range(4):
                    L.box("sw1", (-s * w * (.07 + .11 * i), -.07, zz), (.05, .03, .05))
            with K.placed(L, Matrix.Translation((-s * (w / 2 - .17), -.06, h * .40)) @ Matrix.Rotation(math.pi / 2, 4, "X")):
                K.round_wall(L, "brass", (0, 0), [(.11, 0), (.11, .04), (.07, .04), (.07, 0)], n=12, ref=1, smooth=False)
        out[name] = (L, tuple(M @ Vector((0, 0, 0))))
    return out


def buttress(B, x, z, look, h, d=0.6, w=0.6, y=0.0):
    """A stepped buttress with sloping tops."""
    M = Q.at(x, y, z, look)
    with trimmed(B, M), K.placed(B, M):
        for y0, y1, dd in ((0, h * .52, d), (h * .52, h * .88, d * .62)):
            n = max(1, round((y1 - y0) / .75))
            for i in range(n):
                B.box("stone", (0, -dd / 2 + .02, y0 + (y1 - y0) * (i + .5) / n), (w - (0 if i % 2 else .03), dd, (y1 - y0) / n - .01), ref=2.4)
        for y0, y1, dd, back in ((h * .52, h * .52 + .30, d + .04, d * .62 - .04), (h * .88, h, d * .62 + .04, 0)):
            a = w / 2 + .03
            v = [B.bm.verts.new(q) for q in ((-a, -dd, y0), (a, -dd, y0), (a, -back, y1), (-a, -back, y1), (-a, -back, y0), (a, -back, y0))]
            B.assign([B.quad([v[0], v[1], v[2], v[3]], (0, -1, 1)), B.quad([v[0], v[3], v[4]], (-1, 0, 0)), B.quad([v[1], v[2], v[5]], (1, 0, 0))], "dress", ref=2.4)


def corner(B, x, z, sx, sz, y0, y1, a=0.42, b=0.26, t=0.05):
    """Long-and-short corner stones on a building's corner; (sx, sz) is the way the corner points."""
    n = max(2, round((y1 - y0) / .58))
    for i in range(n):
        p, q = (a, b) if i % 2 else (b, a)
        ya, yb = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n - .012
        box(B, "stone", *sorted((x + sx * t, x - sx * p)), ya, yb, *sorted((z + sz * t, z - sz * q)), ref=2.4)


def lantern(B, x, y, z, look):
    with K.placed(B, Q.at(x, y, z, look)):
        B.beam((0, 0, .12), (0, -.42, .22), .05, .05, tile="sw1", bevel=0)
        B.beam((0, 0, -.15), (0, -.34, .18), .035, .035, tile="sw1", bevel=0)
        B.box("sw4", (0, -.42, -.12), (.17, .17, .30))
        for a in (-1, 1):
            for c in (-1, 1):
                B.box("sw1", (a * .10, -.42 + c * .10, -.12), (.028, .028, .34))
        C.frustum(B, "sw1", (0, -.42, .05), (0, -.42, .19), .17, .03, n=4, rot=math.pi / 4)
        B.box("sw1", (0, -.42, -.30), (.25, .25, .04))


def bench(B, x, z, look):
    with K.placed(B, Q.at(x, 0, z, look)):
        B.box("stone", (0, 0, .46), (1.7, .46, .12), bevel=.025, ref=2.0)
        for s in (-1, 1):
            B.box("stone", (s * .58, 0, .2), (.24, .38, .4), ref=2.0)


def spire(B, x, z, r, y0, y1, tile="slate", over=0.0):
    """A square slate spire with red tiles down its hips."""
    L = 2 * r
    slant = math.hypot(r, y1 - y0)
    lean = math.atan2(r, y1 - y0)
    for look in "nsew":
        M = Q.at(x, y0, z, look) @ Matrix.Translation((0, -r, 0)) @ Matrix.Rotation(-lean, 4, "X")
        with K.placed(B, M):
            K.flat_wall(B, tile, (-r, 0, 0), (r, 0, 0), 0, 0, (0, -1, 0), ref=3.4, roof=(0, slant), step=2, off=.5)
    top = P(x, y1, z)
    for sx in (-1, 1):
        for sz in (-1, 1):
            a = P(x + sx * r, y0, z + sz * r)
            n = max(3, round((top - a).length / .42))
            for i in range(n):
                C.frustum(B, "ridge", a.lerp(top, i / n), a.lerp(top, (i + 1.08) / n), .13, .115, n=6, caps=(i == 0, False), ref=.9, smooth=True)


def book(B, w, h, tile="dress", lines=True, at=None):
    """An open book, its pages curling up from the middle, facing -Y and centred on the frame's floor."""
    with K.placed(B, at or Matrix()):
        n = 6
        prof = [(w * i / n, .05 + .17 * math.sin(math.pi * (i / n) ** .7 * .92)) for i in range(n + 1)]
        for s in (-1, 1):
            fs = []
            for (xa, da), (xb, db) in zip(prof, prof[1:]):
                V = lambda a, d, zz: B.bm.verts.new((s * a, -d, zz))                                   # noqa: E731
                fs.append(B.quad([V(xa, da, 0), V(xb, db, 0), V(xb, db, h), V(xa, da, h)], (0, -1, 0)))
                fs.append(B.quad([V(xa, da, h), V(xb, db, h), V(xb, 0, h), V(xa, 0, h)], (0, 0, 1)))
                fs.append(B.quad([V(xa, da, 0), V(xb, db, 0), V(xb, 0, 0), V(xa, 0, 0)], (0, 0, -1)))
                fs.append(B.quad([V(xa, 0, 0), V(xb, 0, 0), V(xb, 0, h), V(xa, 0, h)], (0, 1, 0)))
            d = prof[-1][1]
            fs.append(B.quad([B.bm.verts.new(q) for q in ((s * w, -d, 0), (s * w, 0, 0), (s * w, 0, h), (s * w, -d, h))], (s, 0, 0)))
            B.assign(fs, tile, ref=2.0)
            if lines:
                for k in range(5):
                    zz = h * (.20 + .15 * k)
                    for (xa, da), (xb, db) in zip(prof[1:-1], prof[2:-1] + [(w * .86, prof[-1][1] + .03)]):
                        B.beam((s * xa, -da - .002, zz), (s * xb, -db - .002, zz), .010, .016, tile="sw3", bevel=0)
        B.box(tile, (0, -.01, h / 2), (.06, .10, h + .03))


def rays(B, r0, r1, n=12, tile="dress"):
    """A carved sun, facing -Y, centred on the frame's origin: a round face and pointed rays, long and short by turns."""
    with K.placed(B, Matrix.Rotation(math.pi / 2, 4, "X")):
        K.round_wall(B, tile, (0, 0), [(r0, 0), (r0, .10), (r0 * .82, .16), (r0 * .4, .20), (0, .21)], n=20, ref=2.0, dv=.3)
    fs = []
    for i in range(n):
        a, R, d = 2 * math.pi * i / n, r1 if i % 2 == 0 else r0 + (r1 - r0) * .66, math.pi / n * .82
        p = [(r0 * .97 * math.sin(a - d), -.03, r0 * .97 * math.cos(a - d)), (r0 * .97 * math.sin(a + d), -.03, r0 * .97 * math.cos(a + d)), (R * math.sin(a), -.04, R * math.cos(a)), (r0 * .97 * math.sin(a), -.15, r0 * .97 * math.cos(a))]
        for q in ((p[0], p[3], p[2]), (p[3], p[1], p[2])):
            fs.append(B.quad([B.bm.verts.new(v) for v in q], (0, -1, 0)))
    B.assign(fs, tile, ref=2.0)


def clock(B, r, hands=None):
    """A clock face in a brass and stone ring, facing -Y. `hands`: (hour builder, minute builder) to put the hands in, or None for fixed ones."""
    oi.round_pic(B, "dial", (0, -.05, 0), (1, 0, 0), (0, 0, 1), r, n=28)
    n = 20
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        B.box("stone", ((r + .16) * math.cos(a), -.02, (r + .16) * math.sin(a)), (.22, .20, 2 * math.pi * (r + .27) / n - .008), rotm=Matrix.Rotation(-a, 3, "Y"), ref=2.0)
    with K.placed(B, Matrix.Rotation(math.pi / 2, 4, "X")):
        K.round_wall(B, "brass", (0, 0), [(r + .055, .02), (r + .055, .15), (r - .01, .13), (r - .01, .05)], n=28, ref=1, smooth=False)
    for k, (L, wd, a, y) in enumerate(((r * .50, .085, math.radians(305), -.075), (r * .76, .055, math.radians(60), -.095))):
        H = hands[k] if hands else B
        H.box("sw3", (math.sin(a) * L * .42, y, math.cos(a) * L * .42), (wd, .015, L * 1.16), rotm=Matrix.Rotation(a, 3, "Y"))


def yard(B, x0, x1, z0, z1):
    K.yard(B, "earth", x0, x1, -z1, -z0, z=.03, n=56, power=9)


def paving(B, x0, x1, z0, z1, y=.055):
    nx, nz = max(1, round((x1 - x0) / 1.5)), max(1, round((z1 - z0) / 1.5))
    for i in range(nx):
        for j in range(nz):
            a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            c, d = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
            quad(B, "flag", [(a, y, c), (b, y, c), (b, y, d), (a, y, d)], (0, 1, 0), ref=3.0)


def vane_pole(B, x, y, z, h):
    C.frustum(B, "sw1", P(x, y, z), P(x, y + h, z), .05, .04, n=6)
    C.sphere(B, "brass", P(x, y + .28, z), (.17, .17, .17), seg=12, rings=8)


LEAN = [0.0]                              # boxes thinner than this get square edges (the outsides: a bevel of a hand's breadth is never seen from the street)
_box = bh.Builder.box


def _lean_box(self, tile, centre, size, rotm=None, bevel=0.0, *a, **k):
    return _box(self, tile, centre, size, rotm, 0.0 if min(size) < LEAN[0] else bevel, *a, **k)


bh.Builder.box = _lean_box


def cull(B, joint=0.03, deep=0.3):
    """Take out the faces nobody can see: the ends where two stones of a course meet, and whatever stands inside a wall."""
    from mathutils.bvhtree import BVHTree
    bm = B.bm
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    tree, gone = BVHTree.FromBMesh(bm), []
    for f in bm.faces:
        n, c = f.normal, f.calc_center_median()
        hid = f[B.kind] != bh.KIND.get("sw2", -1) and f.calc_area() < 1.0
        vs = [v.co for v in f.verts] if hid else []
        for p in [c] + [v.lerp(c, .04) for v in vs] + [((a + b) / 2).lerp(c, k) for a, b in zip(vs, vs[1:] + vs[:1]) for k in (.04, .5)]:
            at, m, i, d = tree.ray_cast(p + n * 2e-4, n, deep)
            if at is None or i == f.index or (d > joint and bm.faces[i].normal.dot(n) < .05):
                hid = False
                break
        if hid:
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    return len(gone)


def main(name, build, wear=1.0, atlas_scale=2, lean=0.30):
    LEAN[0] = lean
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.join(STAGED, name + ".glb")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES, scale=atlas_scale)
    bh.INSET = 6 if atlas_scale == 4 else 3
    bh.JPEG_Q = 54
    arr = C.atlas(textures(wear))
    B, parts, marks = build()
    print("HIDDEN_FACES", cull(B))
    tris = K.export(B, parts, out, arr, lambda b: C.weather(b, extra, ground=0.3), markers=marks)
    Q.pack(out, squeeze=("model",))
    print(name.upper() + "_TRIANGLES", tris)
    print(name.upper() + "_BYTES", os.path.getsize(out))
    print(name.upper() + "_OUT", out)
