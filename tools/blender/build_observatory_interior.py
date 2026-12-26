"""The Observatory's inside (model id "observatory-interior"): the round room under the dome, with the brass telescope, as in the picture the
player's guide was agreed from (docs/world/sky/README.md says what in it is real sky).

    blender --background --python tools/blender/build_observatory_interior.py -- [--out PATH]

A separate model from build_observatory.py (the outside, which is not changed), and the same parts made hollow: the limestone drum with its
one ribbed green copper dome and open slit, the short fat brass telescope on its iron fork, the red door at the end of the hall. It is bigger
than the outside, as the cathedral's is, because it is drawn in a scene of its own (docs/js/observatory.js).

The frame: metres, on Z = 0, the middle of the drum on the origin, the door towards -Y (glTF +z). An angle here is from +X towards +Y, so the
door is at -90 and the desk is along the left wall as you come in.

Nodes that move, each with its origin where it turns:
  dome          the dome, its slit and its toothed ring; built with the slit to +Y
  mount         the iron fork, its turning plate, the wooden step and rail and the weight's arm; built with the telescope to +Y
  tube          the telescope, lying flat, pointing to +Y; its origin is the fork's axle
  weight, cord  the clock drive's weight, and its cord (one metre long, to be stretched)
  wheel_tilt, wheel_turn, hand_hour, hand_minute, orrery    each turns about the line from it to its own `<name>_axis` marker (the orrery: straight up)
Markers: book (the logbook on the desk), eye (where you stand to look), lamp_0, lamp_1 (the lanterns' flames).
The star map in the floor, the globe and the charts are drawn from the real stars in docs/world/sky/stars.js.
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C          # noqa: E402
import build_house as bh    # noqa: E402
import round_kit as K       # noqa: E402
import build_observatory as ex  # noqa: E402   (the outside's own colours)

bh.rng.seed(1519)
rng = bh.rng
HERE = os.path.dirname(os.path.abspath(__file__))
STARS = os.path.join(HERE, "..", "..", "docs", "world", "sky", "stars.js")

R, WALL = 4.2, 3.35                  # the room: its radius, and its wall's height
RING = 0.34                          # the iron ring the dome runs on
DR, DH = 4.12, 3.95                  # the dome inside: radius at its foot, height
SLIT, SBACK = 0.78, -0.75            # half the slit's width, and how far behind the top it runs
HW, SPRING = 1.2, 1.85               # the passage in: half its width, where its round head starts
DOOR_Y = -6.9
PIER_R, PIER_H = 1.38, 0.34
AXLE = 2.48                          # the telescope's axle
WINDOW, LAMPS = 127, (146, 38)       # angles on the wall
DESK = (150, 214)                    # the desk's two ends
WHEELS = ((24, 3.30), (-17, 3.10))   # tilt and turn: angle, how far out
CLOCK = (4, 3.45)
MAP_AT, MAP_R = (-1.35, -2.72), 1.06
UP = Vector((0, 0, 1))

TILES = {
    "stone": (0, 256, 256, 512), "map": (256, 256, 512, 512), "floor": (0, 128, 192, 256), "copper": (192, 128, 352, 256), "wood": (352, 128, 512, 256),
    "brass": (0, 64, 64, 128), "brasslight": (64, 64, 128, 128), "iron": (0, 0, 64, 64), "chart": (64, 0, 128, 64), "clock": (128, 0, 256, 128),
    "globe": (256, 48, 384, 128), "paper": (384, 48, 448, 128), "red": (448, 48, 512, 128),
}
PAL = ex.PAL
LIME, BRASS = ex.LIME, ex.BRASS
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark
    (0.16, 0.16, 0.17),      # 1 iron
    (0.10, 0.17, 0.38),      # 2 the night in the window
    (0.30, 0.39, 0.45),      # 3 the lens
    (0.72, 0.80, 0.82),      # 4 light on the lens
    (1.00, 0.80, 0.46),      # 5 the lanterns' glass (it glows)
    (0.93, 0.86, 0.70),      # 6 paper edge
    (0.36, 0.09, 0.07),      # 7 book leather
]
METAL = ("brass", "brasslight")


def pol(a, r, z=0.0):
    a = math.radians(a)
    return Vector((r * math.cos(a), r * math.sin(a), z))


# ------------------------------------------------------------------ small builders
def pic(B, tile, ps, want, box=(0, 0, 1, 1)):
    """A flat panel that shows the whole tile, or the part `box` of it. ps: bottom left, bottom right, top right, top left as you look at it."""
    vs = [B.bm.verts.new(p) for p in ps]
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    at = dict(zip(vs, ((box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3]))))
    f = B.quad(vs, Vector(want))
    for l in f.loops:
        s, t = at[l.vert]
        l[B.uv].uv = (u0 + s * (u1 - u0), v0 + t * (v1 - v0))
    f[B.kind] = bh.KIND[tile]
    return f


def round_pic(B, tile, centre, x_dir, y_dir, r, n=40, rim=0.98):
    """A round panel that shows the round picture in the middle of a tile."""
    c, X, Y = Vector(centre), Vector(x_dir).normalized(), Vector(y_dir).normalized()
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    um, vm, uh, vh = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2 * rim, (v1 - v0) / 2 * rim
    want = X.cross(Y)
    for k0, k1 in ((0, 0.5), (0.5, 1.0)):
        for i in range(n):
            q = []
            for k, a in ((k0, i), (k1, i), (k1, i + 1), (k0, i + 1)):
                t = 2 * math.pi * a / n
                if k == 0 and q and q[0][1] == (0.0, 0.0):
                    continue
                q.append((c + (X * math.cos(t) + Y * math.sin(t)) * r * k, (k * math.cos(t), k * math.sin(t)) if k else (0.0, 0.0)))
            vs = [B.bm.verts.new(p) for p, _ in q]
            at = dict(zip(vs, [e for _, e in q]))
            f = B.quad(vs, want)
            for l in f.loops:
                s, t = at[l.vert]
                l[B.uv].uv = (um + s * uh, vm + t * vh)
            f[B.kind] = bh.KIND[tile]


def arc(B, tile, a0, a1, r0, r1, z0, z1, n=10, ref=1.0, ends=True, bottom=False, inner=True, outer=False):
    """A curved block round the room's middle: a desk top, a plinth, a kerb."""
    ps = [[pol(a0 + (a1 - a0) * i / n, r, z) for r, z in ((r0, z0), (r0, z1), (r1, z1), (r1, z0))] for i in range(n + 1)]
    for i in range(n):
        m = pol(a0 + (a1 - a0) * (i + 0.5) / n, 1)
        for a, b, w, on in ((0, 1, -m, inner), (1, 2, UP, True), (2, 3, m, outer), (3, 0, -UP, bottom)):
            if on:
                f = B.quad([B.bm.verts.new(p) for p in (ps[i][a], ps[i + 1][a], ps[i + 1][b], ps[i][b])], w)
                B.assign([f], tile, ref=ref, orient="long")
    if ends:
        s = 1 if a1 > a0 else -1
        for i, k in ((0, -s), (n, s)):
            t = pol(a0 if i == 0 else a1, 1)
            B.assign([B.quad([B.bm.verts.new(p) for p in ps[i]], Vector((-t.y, t.x, 0)) * k)], tile, ref=ref)


def rod(B, tile, a, b, r, n=8, caps=(True, True)):
    return C.frustum(B, tile, a, b, r, r, n=n, caps=caps, ref=0.8, smooth=True)


def ball(B, tile, at, r, seg=10, rings=7):
    C.sphere(B, tile, at, (r, r, r), seg=seg, rings=rings, ref=0.6)


def torus(B, tile, centre, axis, r, thick, n=28, m=8):
    """A ring of round bar, laid about `axis`."""
    Q = Vector(axis).normalized().to_track_quat("Z", "Y").to_matrix()
    c = Vector(centre)
    ring = []
    for i in range(n):
        t = 2 * math.pi * i / n
        d = Q @ Vector((math.cos(t), math.sin(t), 0))
        ring.append(([B.bm.verts.new(c + d * (r + thick * math.cos(2 * math.pi * j / m)) + Q @ Vector((0, 0, thick * math.sin(2 * math.pi * j / m)))) for j in range(m)], c + d * r))
    fs = []
    for i in range(n):
        (a, ca), (b, cb) = ring[i], ring[(i + 1) % n]
        for j in range(m):
            k = (j + 1) % m
            q = [a[j], b[j], b[k], a[k]]
            f = B.quad(q, sum((v.co for v in q), Vector()) / 4 - (ca + cb) / 2)
            f.smooth = True
            fs.append(f)
    B.assign(fs, tile, ref=0.8)


def lathe(B, tile, M, prof, n=24, smooth=True, inward=False, ref=0.9, dv=0.5):
    """A turned piece: `prof` [(radius, along), ...] about the +Z of the frame `M`."""
    with K.placed(B, M):
        for pr in ([prof] if smooth else [prof[i:i + 2] for i in range(len(prof) - 1)]):
            K.round_wall(B, tile, (0, 0), pr, n=n, ref=ref, dv=dv, smooth=True, inward=inward)


def along(at, d):
    return Matrix.Translation(Vector(at)) @ Vector(d).to_track_quat("Z", "Y").to_matrix().to_4x4()


# ------------------------------------------------------------------ the stone
def head(x):
    """The height of the passage's round head at x."""
    return SPRING + math.sqrt(max(0.0, HW * HW - x * x))


def walls(B):
    ref = 2.4
    u0, v0, u1, v1 = bh.tile_uv_rect("stone")

    def face(ps, uv, want):
        """uv: metres along the wall and up it; the tile repeats, so a face never crosses a tile's edge."""
        vs = [B.bm.verts.new(p) for p in ps]
        at = dict(zip(vs, uv))
        f = B.quad(vs, want)
        lo = [min(q[k] for q in uv) / ref for k in (0, 1)]
        cu, cv = (max(math.floor(lo[k] + 1e-6), max(q[k] for q in uv) / ref - 1) for k in (0, 1))
        for l in f.loops:
            a, b = at[l.vert]
            l[B.uv].uv = (u0 + max(0.0, a / ref - cu) * (u1 - u0), v0 + max(0.0, b / ref - cv) * (v1 - v0))
        f[B.kind] = bh.KIND["stone"]
        return f
    # the drum: 11 tiles round, each in 8 columns; the columns by the passage are cut to its head
    n = 88
    step = 11 * ref / n
    gap = math.asin(HW / R)
    marks = sorted([2 * math.pi * i / n - math.pi for i in range(n + 1)] + [-math.pi / 2 + gap * k / 6 for k in range(-6, 7)])
    marks = [a for i, a in enumerate(marks) if i == 0 or a - marks[i - 1] > 1e-4]
    zs = [0, 0.3, 0.6, 1.2, 1.8, 2.4, 3.0, WALL]
    for a, b in zip(marks, marks[1:]):
        mid = (a + b) / 2
        inside_gap = abs(mid + math.pi / 2) < gap
        want = Vector((-math.cos(mid), -math.sin(mid), 0))
        P = lambda t, z: (R * math.cos(t), R * math.sin(t), z)                                      # noqa: E731
        U = lambda t: (t + math.pi) * n / (2 * math.pi) * step                                      # noqa: E731
        lo = [head(R * math.cos(t)) if inside_gap else 0.0 for t in (a, b)]
        for z0, z1 in zip(zs, zs[1:]):
            za, zb = max(z0, lo[0]), max(z0, lo[1])
            if za >= z1 - 1e-4 and zb >= z1 - 1e-4:
                continue
            q = [(a, min(za, z1)), (b, min(zb, z1)), (b, z1), (a, z1)]
            q = [p for i, p in enumerate(q) if i == 0 or abs(p[0] - q[i - 1][0]) + abs(p[1] - q[i - 1][1]) > 1e-4]
            if len(q) > 3 and abs(q[0][1] - q[-1][1]) < 1e-4 and q[0][0] == q[-1][0]:
                q = q[:-1]
            if len(q) >= 3:
                face([P(t, z) for t, z in q], [(U(t), z) for t, z in q], want)
    # a plain skirting course, and a string course under the ring
    for z0, z1, out in ((0, 0.26, 0.07), (WALL - 0.16, WALL + 0.02, 0.10)):
        arc(B, "stone", -90 + math.degrees(gap) + (2.2 if z0 == 0 else 0), 270 - math.degrees(gap) - (2.2 if z0 == 0 else 0), R - out, R + 0.02, z0, z1, n=64, ref=2.4, ends=True, bottom=True) if z0 == 0 else \
            arc(B, "stone", -90, 270, R - out, R + 0.02, z0, z1, n=72, ref=2.4, ends=False, bottom=True)
    # the passage: two walls and a round head, from the drum to the door
    m = 12
    sec = [(HW, z) for z in (0, 0.6, 1.2, SPRING)] + [(HW * math.cos(math.pi * i / m), SPRING + HW * math.sin(math.pi * i / m)) for i in range(1, m)] + [(-HW, z) for z in (SPRING, 1.2, 0.6, 0)]
    run = [0]
    for p, q in zip(sec, sec[1:]):
        run.append(run[-1] + math.hypot(p[0] - q[0], p[1] - q[1]))
    y0s = [-math.sqrt(R * R - x * x) for x, _ in sec]
    ys = [DOOR_Y, -6.6, -6.0, -5.4, -4.8]
    for i in range(len(sec) - 1):
        (xa, za), (xb, zb) = sec[i], sec[i + 1]
        want = Vector((-(xa + xb) / 2, 0, SPRING - (za + zb) / 2 if (za + zb) / 2 > SPRING else 0))
        line_a, line_b = [y0s[i]] + ys[::-1], [y0s[i + 1]] + ys[::-1]
        for j in range(len(line_a) - 1):
            ya0, ya1, yb0, yb1 = line_a[j], line_a[j + 1], line_b[j], line_b[j + 1]
            face([(xa, ya0, za), (xb, yb0, zb), (xb, yb1, zb), (xa, ya1, za)], [(-ya0, run[i]), (-yb0, run[i + 1]), (-yb1, run[i + 1]), (-ya1, run[i])], want)
    # the arch's own stones, standing a hand's breadth proud of the drum and lining the passage's mouth
    def stone(four, mid):
        """One dressed stone: its four corners (x, z) seen from the room, inner edge first; its face follows the drum's curve."""
        front = [(x, -math.sqrt(R * R - x * x) + 0.17, z) for x, z in four]
        back = [(x, -math.sqrt(R * R - x * x) - 0.42, z) for x, z in four]
        cx, cz = sum(x for x, _ in four) / 4, sum(z for _, z in four) / 4
        n = Vector((-mid[0], 0, -mid[1])).normalized()
        flat = lambda p: ((p[0] - cx) * n.z - (p[2] - cz) * n.x, (p[0] - cx) * n.x + (p[2] - cz) * n.z)
        face(front, [flat(p) for p in front], Vector((0, 1, 0)))
        for i in range(4):
            j = (i + 1) % 4
            long = math.dist(four[i], four[j])
            out = Vector(((four[i][0] + four[j][0]) / 2 - cx, 0, (four[i][1] + four[j][1]) / 2 - cz))
            face([front[i], front[j], back[j], back[i]], [(0, 0), (long, 0), (long, 0.59), (0, 0.59)], out)
    lap, joint = 0.05, 0.006
    for s in (-1, 1):
        for k in range(5):
            x0, x1 = HW - lap, HW - lap + (0.44 if k % 2 else 0.32)
            z0, z1 = SPRING * k / 5 + joint, SPRING * (k + 1) / 5 - joint
            stone([(s * x0, z0), (s * x0, z1), (s * x1, z1), (s * x1, z0)], (s, 0))
    nv = 13
    for i in range(nv):
        t0, t1 = math.pi * i / nv, math.pi * (i + 1) / nv
        r0, r1 = HW - lap, HW - lap + (0.46 if i == nv // 2 else 0.36)
        at = lambda r, t: (r * math.cos(t), SPRING + r * math.sin(t))
        e0, e1 = joint / r0, joint / r1
        stone([at(r0, t0 + e0), at(r0, t1 - e0), at(r1, t1 - e1), at(r1, t0 + e1)], at(1, (t0 + t1) / 2)[:1] + (math.sin((t0 + t1) / 2),))
    # the far end: the red door, shut
    B.box("sw0", (0, DOOR_Y - 0.10, 1.5), (2 * HW + 0.1, 0.1, 3.2))
    K.flat_wall(B, "stone", (HW, DOOR_Y, 0), (-HW, DOOR_Y, 0), 2.32, SPRING + HW, (0, 1, 0))
    for s in (-1, 1):
        K.flat_wall(B, "stone", (s * HW, DOOR_Y, 0), (s * 0.72, DOOR_Y, 0), 0, 2.32, (0, 1, 0))
        B.box("stone", (s * 0.72, DOOR_Y + 0.04, 1.14), (0.22, 0.22, 2.28), bevel=0.02, orient="long_v", ref=2.4)
    B.box("stone", (0, DOOR_Y + 0.05, 2.36), (1.72, 0.26, 0.22), bevel=0.02, orient="long", ref=2.4)
    with K.placed(B, Matrix.Translation((0.61, DOOR_Y + 0.02, 0.02)) @ Matrix.Rotation(math.pi, 4, "Z")):
        K.leaf(B, 1.22, 2.22, "red", side=-1, ref=0.8)


def floor(B):
    c = (0, 0)
    K.round_wall(B, "floor", c, [(R + 0.05, 0), (3.6, 0), (3.0, 0), (2.4, 0), (1.9, 0), (PIER_R + 0.12, 0), (PIER_R - 0.3, 0)], n=48, ref=2.0, dv=0.7, smooth=False)
    for i in range(3):
        for j in range(4):
            x0, x1 = -HW + 2 * HW * i / 3, -HW + 2 * HW * (i + 1) / 3
            y0, y1 = DOOR_Y + 3.0 * j / 4, DOOR_Y + 3.0 * (j + 1) / 4
            f = B.quad([B.bm.verts.new(p) for p in ((x0, y0, -0.004), (x1, y0, -0.004), (x1, y1, -0.004), (x0, y1, -0.004))], UP)
            B.assign([f], "floor", ref=2.0)
    # the star map let into the floor: a stone rim, a brass line, the map
    x, y = MAP_AT
    K.round_wall(B, "stone", (x, y), [(MAP_R + 0.17, -0.002), (MAP_R + 0.165, 0.012), (MAP_R + 0.02, 0.012)], n=44, ref=2.4, smooth=False)
    K.round_wall(B, "brasslight", (x, y), [(MAP_R + 0.022, 0.012), (MAP_R + 0.02, 0.018), (MAP_R - 0.01, 0.018), (MAP_R - 0.012, 0.008)], n=44, ref=1.0, smooth=False)
    round_pic(B, "map", (x, y, 0.011), (1, 0, 0), (0, 1, 0), MAP_R, n=44)
    # the pier the telescope stands on, and the rail its step runs on
    K.round_wall(B, "stone", c, [(PIER_R, 0), (PIER_R, PIER_H - 0.10), (PIER_R + 0.06, PIER_H - 0.08), (PIER_R + 0.06, PIER_H - 0.01), (PIER_R + 0.03, PIER_H), (0.9, PIER_H), (0.3, PIER_H), (0, PIER_H)], n=40, ref=2.0, smooth=False)
    K.round_wall(B, "brasslight", c, [(2.05, -0.002), (2.05, 0.02), (2.0, 0.02), (2.0, -0.002)], n=64, ref=1.0, smooth=False)


def ring(B):
    """The iron ring on top of the wall: the track the dome runs on, its brackets and its rollers."""
    c = (0, 0)
    K.round_wall(B, "iron", c, [(R + 0.02, WALL), (R - 0.20, WALL), (R - 0.24, WALL + 0.04), (R - 0.24, WALL + 0.10), (R - 0.10, WALL + 0.12), (R - 0.06, WALL + RING - 0.02)], n=72, ref=0.9, smooth=False, inward=True)
    for i in range(18):
        a = 360 * i / 18 + 10
        p, d = pol(a, R - 0.17, WALL + 0.20), pol(a, -1)
        lathe(B, "iron", along(p, d), [(0.105, -0.05), (0.115, -0.03), (0.115, 0.03), (0.105, 0.05), (0.0, 0.05)], n=14, smooth=False)
        lathe(B, "brass", along(p + d * 0.05, d), [(0.045, 0), (0.04, 0.03), (0, 0.035)], n=8)
        B.box("iron", p + Vector((0, 0, -0.12)) - d * 0.02, (0.10, 0.12, 0.16), rotm=Matrix.Rotation(math.radians(a), 3, "Z"))


def window(B):
    at = pol(WINDOW, R - 0.02, 1.35)
    with K.placed(B, K.facing(at, WINDOW + 180)):
        w, h = 0.86, 1.18
        B.box("sw2", (0, 0.02, h / 2), (w, 0.06, h))
        for sx in (-1, 1):
            B.box("stone", (sx * (w / 2 + 0.10), -0.02, h / 2), (0.20, 0.16, h + 0.02), bevel=0.02, orient="long_v", ref=2.0)
            B.box("wood", (sx * (w / 2 - 0.035), -0.03, h / 2), (0.07, 0.07, h), orient="long")
        B.box("stone", (0, -0.02, h + 0.10), (w + 0.40, 0.18, 0.20), bevel=0.02, ref=2.0)
        B.box("stone", (0, -0.07, -0.07), (w + 0.50, 0.30, 0.14), bevel=0.02, ref=2.0)
        for z in (0.035, h - 0.035):
            B.box("wood", (0, -0.03, z), (w, 0.07, 0.07), orient="long")
        B.box("wood", (0, -0.03, h / 2), (0.05, 0.05, h), orient="long")
        for z in (h / 3, 2 * h / 3):
            B.box("wood", (0, -0.03, z), (w, 0.05, 0.035), orient="long")


def lanterns(B, marks):
    for i, a in enumerate(LAMPS):
        d = pol(a, -1)
        p = pol(a, R - 0.34, 2.18)
        w = pol(a, R - 0.01, 2.62)
        lathe(B, "brass", along(w, d), [(0.09, 0), (0.09, 0.02), (0.03, 0.04), (0, 0.04)], n=10)
        C.curved_brace(B, w, p + Vector((0, 0, 0.44)), (0, 0, 1), 0.12, depth=0.028, width=0.028, segs=5, tile="brass")
        M = Matrix.Translation(p)
        lathe(B, "brass", M, [(0.0, -0.17), (0.10, -0.17), (0.115, -0.15), (0.115, -0.07), (0.075, -0.05), (0.085, -0.02)], n=14)
        lathe(B, "sw5", M, [(0.080, -0.02), (0.105, 0.06), (0.095, 0.15), (0.062, 0.21)], n=12)
        lathe(B, "brass", M, [(0.085, 0.205), (0.10, 0.22), (0.055, 0.27), (0.05, 0.32), (0.065, 0.335), (0.0, 0.38)], n=14)
        torus(B, "brass", p + Vector((0, 0, 0.41)), Vector((-d.y, d.x, 0)), 0.045, 0.008, n=12, m=5)
        for k in range(4):
            t = 90 * k + a
            q = [p + pol(t, r, z) for r, z in ((0.10, -0.03), (0.135, 0.06), (0.12, 0.16), (0.075, 0.22))]
            for s, e in zip(q, q[1:]):
                rod(B, "brass", s, e, 0.007, n=5)
        marks.append((f"lamp_{i}", p + Vector((0, 0, 0.07))))


# ------------------------------------------------------------------ the desk and what is on it
def desk(B, marks):
    a0, a1 = DESK
    top = 0.86
    ri, ro = 3.32, 4.13
    arc(B, "wood", a0 - 1, a1 + 1, ri - 0.05, ro, top - 0.05, top, n=16, bottom=True)
    arc(B, "wood", a0 - 0.4, a1 + 0.4, ri - 0.02, ro, top - 0.09, top - 0.05, n=16, bottom=True)
    lay = [(a0, a0 + 13), (a0 + 13, a0 + 24), None, (a1 - 13, a1)]
    for part in lay:
        if not part:
            continue
        s, e = part
        arc(B, "wood", s, e, ri + 0.05, ro - 0.1, 0.07, top - 0.09, n=3)
        arc(B, "wood", s + 0.3, e - 0.3, ri + 0.10, ro - 0.1, 0.0, 0.07, n=3)
        mid = (s + e) / 2
        half = math.radians(e - s) / 2 * (ri + 0.05)
        fr = K.facing(pol(mid, ri + 0.05, 0), mid + 180)
        with K.placed(B, fr):
            if part[1] - part[0] > 12 and s != a0:
                fronts = [(0.12, 0.50), (0.54, 0.74)]
            else:
                fronts = [(0.12, 0.31), (0.33, 0.52), (0.54, 0.74)]
            for z0, z1 in fronts:
                B.box("wood", (0, -0.02, (z0 + z1) / 2), (2 * half - 0.08, 0.05, z1 - z0), bevel=0.012, orient="long")
                B.box("wood", (0, -0.045, (z0 + z1) / 2), (2 * half - 0.20, 0.02, z1 - z0 - 0.09), bevel=0.006, orient="long")
                C.frustum(B, "brasslight", (0, -0.05, (z0 + z1) / 2), (0, -0.10, (z0 + z1) / 2), 0.022, 0.030, n=8, smooth=True)
    # the drawer over the knee hole
    s, e = a0 + 24, a1 - 13
    arc(B, "wood", s, e, ri + 0.05, ro - 0.1, 0.60, top - 0.09, n=6, bottom=True, ends=False)
    for a in (s + (e - s) * 0.28, s + (e - s) * 0.72):
        with K.placed(B, K.facing(pol(a, ri + 0.05, 0), a + 180)):
            B.box("wood", (0, -0.02, 0.685), (0.60, 0.05, 0.13), bevel=0.01, orient="long")
            C.frustum(B, "brasslight", (0, -0.04, 0.685), (0, -0.09, 0.685), 0.020, 0.028, n=8, smooth=True)
    # the logbook, open
    a = 190
    c = pol(a, 3.62, top)
    M = K.facing(c, a + 180) @ Matrix.Rotation(math.radians(7), 4, "Z")
    with K.placed(B, M):
        B.box("sw7", (0, 0, 0.012), (0.66, 0.44, 0.022))
        for s_ in (-1, 1):
            m = 5
            for i in range(m):
                x0, x1 = 0.31 * i / m, 0.31 * (i + 1) / m
                zf = lambda x: 0.026 + 0.045 * math.sin(math.pi * min(1, x / 0.31 * 0.86 + 0.14)) ** 0.8          # noqa: E731
                ps = [(s_ * x0, -0.205, zf(x0)), (s_ * x1, -0.205, zf(x1)), (s_ * x1, 0.205, zf(x1)), (s_ * x0, 0.205, zf(x0))]
                bx = (0.5 + s_ * 0.5 * i / m, 0, 0.5 + s_ * 0.5 * (i + 1) / m, 1)
                pic(B, "paper", ps, (0, 0, 1), bx)
                f = B.quad([B.bm.verts.new(p) for p in ((s_ * x0, -0.205, 0.02), (s_ * x1, -0.205, 0.02), ps[1], ps[0])], (0, -1, 0))
                B.assign([f], "sw6")
            f = B.quad([B.bm.verts.new(p) for p in ((s_ * 0.31, -0.205, 0.02), (s_ * 0.31, 0.205, 0.02), (s_ * 0.31, 0.205, zf(0.31)), (s_ * 0.31, -0.205, zf(0.31)))], (s_, 0, 0))
            B.assign([f], "sw6")
        rod(B, "brass", (0.16, -0.27, 0.012), (0.40, -0.21, 0.012), 0.008, n=6)
    marks.append(("book", c + Vector((0, 0, 0.08))))
    # the star globe on its stand
    a = 172
    c = pol(a, 3.74, top)
    lathe(B, "wood", Matrix.Translation(c), [(0.16, 0), (0.16, 0.03), (0.06, 0.06), (0.045, 0.14), (0.07, 0.17), (0.0, 0.18)], n=16)
    g = c + Vector((0, 0, 0.47))
    tilt = Matrix.Rotation(math.radians(24), 3, "X")
    globe(B, g, 0.26, tilt)
    torus(B, "brasslight", g, tilt @ Vector((1, 0, 0)), 0.285, 0.013, n=36, m=6)
    ax = tilt @ UP
    rod(B, "brass", g + ax * 0.25, g + ax * 0.33, 0.014, n=6)
    rod(B, "brass", g - ax * 0.25, g - ax * 0.32, 0.014, n=6)
    rod(B, "brass", c + Vector((0, 0, 0.16)), c + Vector((0, 0, 0.19)), 0.03, n=8)
    # rolled charts, and one that lies flat under the orrery
    for a, r, z, turn, L in ((163, 3.93, 0.045, 12, 0.62), (165, 3.78, 0.04, 28, 0.55), (164.4, 3.86, 0.115, 20, 0.58)):
        c = pol(a, r, top + z)
        d = Vector((math.cos(math.radians(a + 90 + turn)), math.sin(math.radians(a + 90 + turn)), 0))
        K_ = 0.038
        lathe(B, "sw6", along(c - d * L / 2, d), [(0.012, 0.01), (K_, 0), (K_, L), (0.012, L - 0.01)], n=10)
    with K.placed(B, K.facing(pol(156.5, 3.70, top + 0.006), 156.5 + 180)):
        pic(B, "chart", [(-0.32, -0.24, 0), (0.32, -0.24, 0), (0.32, 0.24, 0), (-0.32, 0.24, 0)], (0, 0, 1))
    # a small stack of books, and a lens
    c = pol(205, 3.80, top)
    for k, (w, d_, h, t) in enumerate(((0.34, 0.25, 0.05, "red"), (0.30, 0.23, 0.045, "sw7"), (0.27, 0.20, 0.06, "wood"))):
        z = sum(x[2] for x in ((0.34, 0.25, 0.05), (0.30, 0.23, 0.045), (0.27, 0.20, 0.06))[:k])
        with K.placed(B, K.facing(c + Vector((0, 0, z)), 25 + 11 * k)):
            B.box(t, (0, 0, h / 2), (w, d_, h), bevel=0.006)
            B.box("sw6", (0.006, -0.012, h / 2), (w - 0.02, d_ - 0.01, h - 0.016))
    c = pol(199, 3.52, top + 0.012)
    torus(B, "brass", c, UP, 0.05, 0.007, n=16, m=5)
    rod(B, "wood", c + pol(120, 0.055), c + pol(120, 0.17), 0.009, n=6)
    # charts in frames on the wall over it
    for a, z, w, h, t in ((161, 1.62, 0.92, 0.92, "map"), (184, 1.70, 0.78, 0.78, "chart"), (17, 1.80, 0.60, 0.60, "chart")):
        with K.placed(B, K.facing(pol(a, math.sqrt(R * R - w * w / 4) - 0.02, z), a + 180)):
            pic(B, t, [(-w / 2, -0.02, -h / 2), (w / 2, -0.02, -h / 2), (w / 2, -0.02, h / 2), (-w / 2, -0.02, h / 2)], (0, -1, 0))
            for s_ in (-1, 1):
                B.box("wood", (s_ * w / 2, -0.03, 0), (0.045, 0.05, h + 0.045), orient="long")
                B.box("wood", (0, -0.03, s_ * h / 2), (w + 0.045, 0.05, 0.045), orient="long")


def globe(B, c, r, M, n=24, m=12):
    """The star globe: the whole sky seen from outside, its map the "globe" tile (right ascension round, declination up)."""
    u0, v0, u1, v1 = bh.tile_uv_rect("globe")
    P = lambda i, j: c + M @ Vector((r * math.cos(2 * math.pi * i / n) * math.cos(math.pi * (j / m - 0.5)), r * math.sin(2 * math.pi * i / n) * math.cos(math.pi * (j / m - 0.5)), r * math.sin(math.pi * (j / m - 0.5))))  # noqa: E731
    for i in range(n):
        for j in range(m):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if j == 0:
                q = [q[0], q[2], q[3]]
            elif j == m - 1:
                q = q[:3]
            vs = [B.bm.verts.new(P(*e)) for e in q]
            at = dict(zip(vs, q))
            f = B.quad(vs, sum((v.co for v in vs), Vector()) / len(vs) - c)
            f.smooth = True
            for l in f.loops:
                a, b = at[l.vert]
                l[B.uv].uv = (u0 + a / n * (u1 - u0), v0 + b / m * (v1 - v0))
            f[B.kind] = bh.KIND["globe"]


def orrery():
    """The little brass model of the planets, on the desk. Its rings turn; its foot goes with them, being round."""
    D = C.Builder()
    c = pol(157.5, 3.76, 0.86)
    lathe(D, "wood", Matrix.Translation(c), [(0.12, 0), (0.12, 0.025), (0.05, 0.045), (0.0, 0.05)], n=16)
    rod(D, "brass", c + Vector((0, 0, 0.04)), c + Vector((0, 0, 0.27)), 0.013)
    g = c + Vector((0, 0, 0.30))
    ball(D, "brasslight", g, 0.055)
    for r, t, k in ((0.14, 84, 20), (0.19, -68, 150), (0.245, 12, 270)):
        ax = Matrix.Rotation(math.radians(t), 3, "X") @ UP
        torus(D, "brass", g, ax, r, 0.006, n=32, m=5)
        X = Vector((1, 0, 0))
        Y = ax.cross(X)
        p = g + (X * math.cos(math.radians(k)) + Y * math.sin(math.radians(k))) * r
        ball(D, ("sw2", "red", "brasslight")[(k // 100) % 3], p, 0.022 + 0.008 * (r > 0.2), seg=8, rings=5)
    return D, c


# ------------------------------------------------------------------ the two wheels, the clock and the stool
def column(B, a, r, h, base=0.24):
    p = pol(a, r)
    lathe(B, "iron", Matrix.Translation(p), [(base, 0), (base, 0.05), (base - 0.05, 0.09), (0.10, 0.13), (0.075, 0.22), (0.058, h - 0.25), (0.085, h - 0.20), (0.085, h - 0.14), (0.06, h - 0.10), (0.06, h), (0, h)], n=16, smooth=False)
    return p


def wheel_at(a, r, towards=(0.4, -2.6)):
    p = pol(a, r, 1.28)
    d = Vector((towards[0], towards[1], 1.28)) - p
    d.z = 0
    return p, d.normalized()


def wheels(B, parts, marks):
    for name, (a, r) in zip(("wheel_tilt", "wheel_turn"), WHEELS):
        p, d = wheel_at(a, r)
        column(B, a, r, 1.20)
        B.box("iron", p + Vector((0, 0, -0.02)), (0.13, 0.13, 0.20), rotm=Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z"), bevel=0.02)
        rod(B, "brass", p - d * 0.10, p + d * 0.14, 0.035)
        W = C.Builder()
        hub = p + d * 0.17
        torus(W, "brasslight", hub, d, 0.27, 0.026, n=30, m=8)
        lathe(W, "brass", along(hub - d * 0.04, d), [(0.065, 0), (0.07, 0.03), (0.055, 0.08), (0.03, 0.10), (0, 0.105)], n=14)
        X = UP.cross(d).normalized()
        for k in range(6):
            t = math.radians(60 * k)
            e = X * math.cos(t) + UP * math.sin(t)
            C.frustum(W, "brass", hub + e * 0.05, hub + e * 0.255, 0.018, 0.013, n=6, caps=(False, False), smooth=True)
            C.frustum(W, "brass", hub + e * 0.28, hub + e * 0.335, 0.014, 0.012, n=6, smooth=True)
            C.frustum(W, "brasslight", hub + e * 0.325, hub + e * 0.41, 0.022, 0.015, n=8, smooth=True)
        parts[name] = (W, tuple(hub))
        marks.append((name + "_axis", hub + d))


def clock(B, parts, marks):
    a, r = CLOCK
    p = pol(a, r)
    d = (Vector((0.4, -2.6, 0)) - p).normalized()
    B.box("iron", p + Vector((0, 0, 0.04)), (0.46, 0.46, 0.08), rotm=Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z"), bevel=0.015)
    lathe(B, "iron", Matrix.Translation(p), [(0.19, 0.08), (0.16, 0.14), (0.125, 0.18), (0.115, 0.86), (0.15, 0.92), (0.17, 0.98), (0, 0.98)], n=20, smooth=False)
    with K.placed(B, Matrix.Translation(p + Vector((0, 0, 1.08))) @ Matrix.Rotation(math.atan2(d.y, d.x) + math.pi / 2, 4, "Z")):
        B.box("brass", (0, 0.02, 0), (0.42, 0.22, 0.17), bevel=0.02)
        for s in (-1, 1):
            C.frustum(B, "brasslight", (s * 0.20, 0.02, 0), (s * 0.31, 0.02, 0), 0.05, 0.045, n=12, smooth=True)
            C.frustum(B, "brass", (s * 0.30, 0.02, 0), (s * 0.34, 0.02, 0), 0.075, 0.075, n=12)
        C.frustum(B, "brass", (0.11, -0.10, -0.02), (0.11, -0.17, -0.02), 0.03, 0.025, n=8, smooth=True)
        C.frustum(B, "brass", (-0.11, -0.10, -0.02), (-0.11, -0.17, -0.02), 0.03, 0.025, n=8, smooth=True)
    c = p + Vector((0, 0, 1.40))
    lathe(B, "brass", along(c - d * 0.17, d), [(0, 0), (0.22, 0.0), (0.235, 0.03), (0.235, 0.27), (0.265, 0.29), (0.265, 0.33), (0.235, 0.345), (0.222, 0.325)], n=30, smooth=False)
    X = UP.cross(d).normalized()
    face = c + d * 0.155
    round_pic(B, "clock", face, X, UP, 0.224, n=30)
    ball(B, "brass", c + Vector((0, 0, 0.255)), 0.035)
    for name, L, w, off in (("hand_hour", 0.115, 0.020, 0.008), ("hand_minute", 0.175, 0.014, 0.014)):
        H = C.Builder()
        o = face + d * off
        ps = [o - UP * 0.03 - X * w * 0.4, o - UP * 0.03 + X * w * 0.4, o + UP * L * 0.7 + X * w * 0.6, o + UP * L, o + UP * L * 0.7 - X * w * 0.6]
        H.assign([H.quad([H.bm.verts.new(q) for q in ps], d)], "sw0")
        lathe(H, "sw0", along(o, d), [(0.016, 0), (0.012, 0.006), (0, 0.007)], n=8)
        parts[name] = (H, tuple(o))
        marks.append((name + "_axis", o + d))


def stool(B):
    p = pol(-4, 2.72)
    M = Matrix.Translation(p)
    lathe(B, "red", M, [(0.205, 0.60), (0.225, 0.62), (0.225, 0.68), (0.19, 0.715), (0.0, 0.73)], n=20, ref=0.9)
    lathe(B, "brasslight", M, [(0.0, 0.575), (0.205, 0.575), (0.232, 0.59), (0.232, 0.625)], n=20)
    lathe(B, "brass", M, [(0.05, 0.10), (0.035, 0.16), (0.030, 0.30), (0.05, 0.33), (0.03, 0.36), (0.03, 0.55), (0.07, 0.58)], n=12)
    torus(B, "brass", p + Vector((0, 0, 0.24)), UP, 0.20, 0.013, n=26, m=6)
    for k in range(4):
        e = pol(45 + 90 * k, 1)
        rod(B, "brass", p + Vector((0, 0, 0.24)), p + e * 0.20 + Vector((0, 0, 0.24)), 0.010, n=6)
        q = [p + Vector((0, 0, 0.16)), p + e * 0.13 + Vector((0, 0, 0.12)), p + e * 0.22 + Vector((0, 0, 0.02))]
        rod(B, "brass", q[0], q[1], 0.018, n=6)
        rod(B, "brass", q[1], q[2], 0.018, n=6)
        ball(B, "brass", q[2] + Vector((0, 0, 0.005)), 0.026, seg=8, rings=5)


# ------------------------------------------------------------------ the telescope and what carries it
def mount():
    D = C.Builder()
    z = PIER_H
    K.round_wall(D, "iron", (0, 0), [(1.12, z), (1.12, z + 0.06), (1.05, z + 0.08), (0.62, z + 0.08), (0.60, z + 0.03), (0, z + 0.03)], n=36, ref=0.9, smooth=False)
    K.round_wall(D, "brass", (0, 0), [(1.125, z + 0.015), (1.14, z + 0.02), (1.14, z + 0.05), (1.125, z + 0.055)], n=36, ref=0.9, smooth=False)
    g = 0.80
    for s in (-1, 1):
        x = s * g
        topz = AXLE - 0.16
        for e in (-1, 1):
            D.beam((x, e * 0.66, z + 0.10), (x, e * 0.10, topz), 0.11, 0.13, tile="iron", bevel=0.02)
            D.box("iron", (x, e * 0.68, z + 0.12), (0.26, 0.28, 0.09), bevel=0.015)
            for q in (-0.08, 0.08):
                C.frustum(D, "iron", (x + q, e * 0.74, z + 0.16), (x + q, e * 0.74, z + 0.19), 0.025, 0.025, n=6)
        D.beam((x, -0.50, z + 0.55), (x, 0.50, z + 0.55), 0.09, 0.10, tile="iron", bevel=0.015)
        D.beam((x, -0.31, z + 1.16), (x, 0.31, z + 1.16), 0.08, 0.09, tile="iron", bevel=0.012)
        D.beam((x, -0.46, z + 0.58), (x, 0.28, z + 1.14), 0.05, 0.06, tile="iron", bevel=0)
        D.beam((x, 0.46, z + 0.58), (x, -0.28, z + 1.14), 0.05, 0.06, tile="iron", bevel=0)
        # the axle's bearing
        lathe(D, "iron", along((x - s * 0.09, 0, AXLE), (s, 0, 0)), [(0.17, 0), (0.19, 0.02), (0.19, 0.16), (0.17, 0.18), (0, 0.18)], n=20, smooth=False)
        lathe(D, "brass", along((x + s * 0.09, 0, AXLE), (s, 0, 0)), [(0.12, 0), (0.12, 0.03), (0.06, 0.05), (0.05, 0.09), (0, 0.10)], n=16)
    for e in (-1, 1):
        D.beam((-g, e * 0.62, z + 0.18), (g, e * 0.62, z + 0.18), 0.09, 0.11, tile="iron", bevel=0.015)
    # the arm the clock weight hangs from, on the right-hand side
    x = g + 0.02
    pts = [Vector((x, 0.10, AXLE + 0.12)), Vector((x + 0.10, 0.36, AXLE + 0.42)), Vector((x + 0.26, 0.60, AXLE + 0.58)), Vector((x + 0.44, 0.78, AXLE + 0.62))]
    for a, b in zip(pts, pts[1:]):
        D.beam(a, b, 0.07, 0.08, tile="iron", bevel=0.012)
    lathe(D, "brass", along(pts[-1] + Vector((-0.03, -0.03, 0)), (0.7, 0.7, 0)), [(0.05, 0), (0.075, 0.01), (0.06, 0.03), (0.075, 0.05), (0.05, 0.06), (0, 0.06)], n=14, smooth=False)
    # the wooden step behind it, with its brass rail; its wheels run on the rail in the floor
    y0, y1, w, h = -2.42, -1.50, 0.98, 0.66
    D.box("wood", (0, (y0 + 0.44 + y1) / 2, h - 0.03), (w, y1 - y0 - 0.44, 0.06), bevel=0.012, orient="long")
    for s in (-1, 1):
        D.box("wood", (s * (w / 2 - 0.03), (y0 + 0.46 + y1) / 2, h / 2 + 0.02), (0.05, y1 - y0 - 0.48, h - 0.10), orient="long")
    D.box("wood", (0, y0 + 0.47, h / 2 + 0.02), (w - 0.04, 0.05, h - 0.10), orient="long")
    for k in (0, 1):
        zt = h * (2 - k) / 3
        yk = y0 + 0.44 - 0.22 * k
        D.box("wood", (0, yk - 0.10, zt - 0.025), (w, 0.26, 0.05), bevel=0.01, orient="long")
        D.box("wood", (0, yk - 0.19, zt / 2), (w - 0.05, 0.035, zt - 0.05), orient="long")
        for s in (-1, 1):
            D.box("wood", (s * (w / 2 - 0.03), yk - 0.09, zt / 2), (0.045, 0.22, zt - 0.05), orient="long")
    for s in (-1, 1):
        ps = [Vector((s * (w / 2 - 0.05), y, h)) for y in (y0 + 0.52, y1 - 0.05)]
        low = Vector((s * (w / 2 - 0.05), y0 + 0.06, h / 3))
        for p in ps:
            lathe(D, "brasslight", Matrix.Translation(p), [(0.045, 0), (0.045, 0.03), (0.022, 0.05), (0.020, 0.40), (0.030, 0.42), (0.020, 0.45), (0.020, 0.78)], n=10)
            ball(D, "brasslight", p + Vector((0, 0, 0.81)), 0.042)
        lathe(D, "brasslight", Matrix.Translation(low), [(0.045, 0), (0.045, 0.03), (0.022, 0.05), (0.020, 0.78)], n=10)
        ball(D, "brasslight", low + Vector((0, 0, 0.81)), 0.042)
        rod(D, "brasslight", ps[0] + Vector((0, 0, 0.80)), ps[1] + Vector((0, 0, 0.80)), 0.019, n=8)
        rod(D, "brasslight", low + Vector((0, 0, 0.80)), ps[0] + Vector((0, 0, 0.80)), 0.019, n=8)
    return D, pts[-1]


def tube():
    """The telescope, lying flat and pointing to +Y, round the origin; moved up to its axle at the end."""
    D = C.Builder()
    M = along((0, 0, 0), (0, 1, 0))
    F = 2.55
    lathe(D, "brass", M, [(0.47, -0.55), (0.50, 0.0), (0.53, F - 0.45)], n=36, ref=1.0, dv=0.6)
    # the heavy rim, the dew cap and the glass
    lathe(D, "brasslight", M, [(0.53, F - 0.55), (0.60, F - 0.50), (0.60, F - 0.42), (0.555, F - 0.38), (0.565, F - 0.06), (0.63, F - 0.02), (0.63, F + 0.06), (0.59, F + 0.10), (0.53, F + 0.07), (0.515, F - 0.12)], n=36, smooth=False)
    lathe(D, "sw0", M, [(0.515, F - 0.12), (0.50, F - 0.40), (0.47, F - 0.41)], n=24, inward=True)
    lathe(D, "sw3", M, [(0.48, F - 0.41), (0.36, F - 0.375), (0.20, F - 0.355), (0.0, F - 0.35)], n=24)
    # bands: a broad one where the axle meets it, narrow ones along the barrel
    for z, w, r in ((-0.20, 0.40, 0.575), (0.72, 0.10, 0.555), (1.40, 0.10, 0.575)):
        lathe(D, "brasslight", M, [(r - 0.07, z - 0.01), (r, z), (r + 0.012, z + w * 0.12), (r + 0.012, z + w * 0.88), (r, z + w), (r - 0.07, z + w + 0.01)], n=36, smooth=False)
    # stepping down to the eyepiece
    lathe(D, "brasslight", M, [(0.0, -0.56), (0.30, -0.56), (0.49, -0.56), (0.52, -0.52), (0.52, -0.44), (0.47, -0.40)], n=36, smooth=False)
    lathe(D, "brass", M, [(0.265, -1.08), (0.30, -0.56)], n=28, dv=0.3)
    lathe(D, "brasslight", M, [(0.0, -1.12), (0.18, -1.12), (0.29, -1.10), (0.305, -1.06), (0.295, -1.00), (0.265, -0.98)], n=28, smooth=False)
    lathe(D, "brasslight", M, [(0.275, -0.64), (0.325, -0.62), (0.325, -0.57), (0.28, -0.55)], n=28, smooth=False)
    lathe(D, "brass", M, [(0.155, -1.52), (0.175, -1.10)], n=24, dv=0.25)
    lathe(D, "brasslight", M, [(0.0, -1.55), (0.10, -1.55), (0.17, -1.54), (0.182, -1.50), (0.172, -1.45), (0.155, -1.43)], n=24, smooth=False)
    lathe(D, "brass", M, [(0.075, -1.84), (0.075, -1.54)], n=18)
    lathe(D, "brasslight", M, [(0.045, -1.92), (0.085, -1.92), (0.10, -1.90), (0.10, -1.85), (0.08, -1.83)], n=18, smooth=False)
    lathe(D, "sw0", M, [(0.045, -1.92), (0.03, -1.90), (0, -1.90)], n=12)
    # focus wheels, the finder on its two feet, a hand ring at the back
    for s in (-1, 1):
        lathe(D, "brass", along((s * 0.15, -1.32, 0), (s, 0, 0)), [(0.018, 0), (0.018, 0.08), (0.055, 0.085), (0.055, 0.115), (0.02, 0.12), (0, 0.12)], n=14, smooth=False)
    fm = Matrix.Translation((0.0, 0, 0.66)) @ M
    lathe(D, "brass", fm, [(0.0, -1.02), (0.030, -1.02), (0.034, -0.88), (0.045, -0.86), (0.048, 0.10), (0.066, 0.13), (0.066, 0.24), (0.052, 0.24)], n=14)
    lathe(D, "sw3", fm, [(0.055, 0.22), (0.0, 0.225)], n=12)
    for y in (-0.42, -0.02):
        D.beam((0, y, 0.50), (0, y, 0.64), 0.05, 0.05, tile="brasslight", bevel=0)
        torus(D, "brasslight", (0, y, 0.66), (0, 1, 0), 0.062, 0.013, n=16, m=6)
    # the axle's stubs
    for s in (-1, 1):
        lathe(D, "brass", along((s * 0.54, 0, 0), (s, 0, 0)), [(0.20, 0), (0.20, 0.05), (0.11, 0.09), (0.11, 0.20)], n=20, smooth=False)
    bmesh.ops.translate(D.bm, verts=D.bm.verts[:], vec=(0, 0, AXLE))
    return D, (0, 0, AXLE)


def weight(at):
    top = at - Vector((0, 0, 0.03))
    P = C.Builder()
    lathe(P, "sw1", Matrix.Translation(top - Vector((0, 0, 1))), [(0.008, 0), (0.008, 1.0)], n=5)
    W = C.Builder()
    c = top - Vector((0, 0, 1.0))
    d = Vector((-0.35, -0.94, 0)).normalized()
    lathe(W, "brass", along(c - Vector((0, 0, 0.19)) - d * 0.05, d), [(0, 0), (0.15, 0), (0.17, 0.02), (0.17, 0.08), (0.15, 0.10), (0.06, 0.10), (0.05, 0.12), (0, 0.12)], n=24, smooth=False)
    rod(W, "brass", c - Vector((0, 0, 0.03)), c, 0.014, n=6)
    return (P, tuple(top)), (W, tuple(c))


def dome():
    """The dome from inside: copper plates between iron ribs, the slit and its iron cheeks, and the toothed ring at its foot. Slit to +Y."""
    D = C.Builder()
    o = (0, 0)
    z0 = 0.06
    prof = [(DR * math.cos(t), z0 + DH * math.sin(t)) for t in (math.radians(9 * i) for i in range(10))] + [(0.0, z0 + DH + 0.01)]
    shell = set(K.round_wall(D, "copper", o, prof, n=48, ref=1.6, dv=0.7, inward=True))
    K.clip_out(D, shell, [((SLIT, 0, 0), (1, 0, 0)), ((-SLIT, 0, 0), (1, 0, 0)), ((0, SBACK, 0), (0, 1, 0))], lambda c: abs(c.x) < SLIT and c.y > SBACK)

    def pt(x, t, d=0.0):
        r = math.sqrt(max(0.01, 1 - (x / DR) ** 2))
        return Vector((x, (DR * r - d) * math.cos(t), z0 + (DH * r - d) * math.sin(t)))
    # ribs, each stopping at the slit's cheeks
    n = 22
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        ps = []
        for k in range(9):
            t = math.radians(1 + 10.6 * k)
            rr, zz = (DR - 0.05) * math.cos(t), z0 + (DH - 0.05) * math.sin(t)
            p = Vector((rr * math.cos(a), rr * math.sin(a), zz))
            if abs(p.x) < SLIT + 0.05 and p.y > SBACK - 0.05:
                break
            ps.append(p)
        for a_, b_ in zip(ps, ps[1:]):
            mid = (a_ + b_) / 2
            out = Vector((mid.x, mid.y, mid.z * DR / DH)).normalized()
            dd = (b_ - a_).normalized()
            side = dd.cross(out).normalized()
            B_ = Matrix((dd, side, dd.cross(side))).transposed()
            D.box("iron", mid, ((b_ - a_).length + 0.02, 0.055, 0.11), rotm=B_, orient="long", ref=0.9)
    for t in (30, 58):                                      # two hoops of plate laps
        r, z = (DR - 0.02) * math.cos(math.radians(t)), z0 + (DH - 0.02) * math.sin(math.radians(t))
        m = 60
        for i in range(m):
            a, b = 2 * math.pi * i / m, 2 * math.pi * (i + 1) / m
            p, q = Vector((r * math.cos(a), r * math.sin(a), z)), Vector((r * math.cos(b), r * math.sin(b), z))
            c = (p + q) / 2
            if abs(c.x) < SLIT + 0.08 and c.y > 0:
                continue
            D.beam(p, q, 0.05, 0.05, tile="copper", bevel=0)
    # the slit's cheeks: deep iron beams, and the bar across its far end
    m = 16
    t1 = math.acos(max(-1, SBACK / (DR * math.sqrt(1 - (SLIT / DR) ** 2))))
    for s in (-1, 1):
        line = [pt(s * (SLIT + 0.05), t1 * i / m, 0.02) for i in range(m + 1)]
        for a_, b_ in zip(line, line[1:]):
            mid = (a_ + b_) / 2
            dd = (b_ - a_).normalized()
            side = Vector((1, 0, 0))
            B_ = Matrix((dd, side, dd.cross(side))).transposed()
            D.box("iron", mid, ((b_ - a_).length + 0.03, 0.11, 0.30), rotm=B_, orient="long", ref=0.9)
            e = mid - dd.cross(side).normalized() * (0.17 if dd.cross(side).dot(mid) > 0 else -0.17)
            D.box("brass", e, ((b_ - a_).length + 0.02, 0.05, 0.025), rotm=B_)
    p = pt(0, t1, 0.05)
    D.box("iron", p, (2 * SLIT + 0.2, 0.14, 0.28), rotm=Matrix.Rotation(-0.2, 3, "X"))
    D.box("iron", (0, DR - 0.09, z0 + 0.10), (2 * SLIT + 0.2, 0.16, 0.24), bevel=0.01)
    # the shutter's catch, on the right-hand cheek
    q = pt(SLIT + 0.16, math.radians(9), 0.14)
    D.box("iron", q, (0.20, 0.12, 0.34), bevel=0.015)
    D.box("brass", q + Vector((0, -0.08, 0)), (0.07, 0.05, 0.40), bevel=0.012)
    # the toothed ring
    K.round_wall(D, "iron", o, [(DR + 0.06, -0.06), (DR - 0.13, -0.06), (DR - 0.13, 0.05), (DR - 0.02, 0.10)], n=72, ref=0.9, smooth=False, inward=True)
    nt = 120
    for i in range(nt):
        a = 360 * (i + 0.5) / nt
        D.box("iron", pol(a, DR - 0.115, -0.085), (0.09, 0.085, 0.055), rotm=Matrix.Rotation(math.radians(a), 3, "Z"))
    z = WALL + RING
    bmesh.ops.translate(D.bm, verts=D.bm.verts[:], vec=(0, 0, z))
    return D, (0, 0, z)


# ------------------------------------------------------------------ the pictures: drawn from the real stars
def sky():
    s = open(STARS, encoding="utf8").read()
    return json.JSONDecoder().raw_decode(s[s.index("SkyStars = ") + 11:])[0]


INK, SEA, GOLD, PAPER = (236, 222, 182), (24, 44, 84), (222, 178, 98), (232, 214, 172)


def shrink(img, w, h):
    return np.asarray(img.resize((w, h), Image.LANCZOS).convert("RGB"), dtype=np.float64)[::-1] / 255.0


def tex_map(h, w):
    """The southern sky as you see it looking up with the pole in the middle, out to 40 degrees north."""
    S, k = sky(), 3
    n = w * k
    im = Image.new("RGB", (n, n), PAPER)
    g = ImageDraw.Draw(im)
    c, rr = n / 2, n / 2 * 0.86

    def at(ra, dec):
        r = (dec + 90) / 130 * rr
        return c + r * math.cos(math.radians(ra)), c - r * math.sin(math.radians(ra)), r

    def ring_(r, col, wd):
        g.ellipse((c - r, c - r, c + r, c + r), outline=col, width=wd)
    g.ellipse((c - rr, c - rr, c + rr, c + rr), fill=SEA)
    for i in range(0, len(S["milky"]), 3):
        ra, dec, b = S["milky"][i:i + 3]
        x, y, r = at(ra, dec)
        if r < rr:
            q = 5 * k / 2
            t = min(1.0, 0.10 + 0.07 * b) if b > 1 else 0.10 * b
            g.ellipse((x - q, y - q, x + q, y + q), fill=tuple(int(p + (o - p) * min(0.36, t)) for p, o in zip(SEA, (150, 176, 214))))
    for d in (-60, -30, 0, 30):
        ring_((d + 90) / 130 * rr, (96, 120, 160) if d else GOLD, k if d else 2 * k)
    for i in range(12):
        t = math.radians(30 * i)
        g.line((c + rr * 0.08 * math.cos(t), c - rr * 0.08 * math.sin(t), c + rr * math.cos(t), c - rr * math.sin(t)), fill=(78, 102, 144), width=k)
    for f in S["constellations"].values():
        for l in f["lines"]:
            p = [at(l[i], l[i + 1]) for i in range(0, len(l), 2)]
            for a, b in zip(p, p[1:]):
                if a[2] < rr and b[2] < rr:
                    g.line((a[0], a[1], b[0], b[1]), fill=GOLD, width=k)
    st = S["stars"]
    for i in range(0, len(st), 4):
        ra, dec, m = st[i], st[i + 1], st[i + 2]
        if m > 4.6:
            break
        x, y, r = at(ra, dec)
        if r < rr:
            q = max(0.9, 3.4 - 0.62 * m) * k / 1.5
            g.ellipse((x - q, y - q, x + q, y + q), fill=(255, 250, 232))
    ring_(rr, GOLD, 3 * k)
    ring_(n / 2 * 0.975, (150, 120, 70), 2 * k)
    for i in range(72):
        t, long_ = math.radians(5 * i), i % 6 == 0
        a, b = n / 2 * 0.975, n / 2 * (0.915 if long_ else 0.945)
        g.line((c + a * math.cos(t), c - a * math.sin(t), c + b * math.cos(t), c - b * math.sin(t)), fill=(120, 92, 52), width=(3 if long_ else 2) * k // 2)
    return shrink(im, w, h)


def tex_chart(h, w):
    """A square chart of Orion and his neighbours."""
    S, k = sky(), 5
    n = w * k
    im = Image.new("RGB", (n, n), SEA)
    g = ImageDraw.Draw(im)
    at = lambda ra, dec: (n / 2 - (ra - 84) / 62 * n, n / 2 - (dec - 0) / 62 * n)           # noqa: E731
    for i in range(-3, 4):
        g.line((n / 2 + i * n / 6, 0, n / 2 + i * n / 6, n), fill=(64, 88, 132), width=2)
        g.line((0, n / 2 + i * n / 6, n, n / 2 + i * n / 6), fill=(64, 88, 132), width=2)
    for f in S["constellations"].values():
        for l in f["lines"]:
            p = [at(l[i], l[i + 1]) for i in range(0, len(l), 2)]
            if all(-n < x < 2 * n and -n < y < 2 * n for x, y in p):
                g.line(p, fill=GOLD, width=k)
    for i in range(0, len(S["stars"]), 4):
        ra, dec, m = S["stars"][i:i + 3]
        if m > 5:
            break
        x, y = at(ra, dec)
        q = max(1.0, 3.2 - 0.55 * m) * k / 1.7
        g.ellipse((x - q, y - q, x + q, y + q), fill=(255, 250, 232))
    e = int(n * 0.03)
    g.rectangle((0, 0, n - 1, n - 1), outline=PAPER, width=e)
    return shrink(im, w, h)


def tex_globe(h, w):
    S, k = sky(), 3
    W, H = w * k, h * k
    im = Image.new("RGB", (W, H), (30, 58, 104))
    g = ImageDraw.Draw(im)
    at = lambda ra, dec: ((ra % 360) / 360 * W, (90 - dec) / 180 * H)                         # noqa: E731
    for i in range(0, len(S["milky"]), 3):
        ra, dec, b = S["milky"][i:i + 3]
        x, y = at(ra, dec)
        g.rectangle((x - k, y - k, x + k, y + k), fill=(64, 96, 146))
    for i in range(12):
        g.line((i * W / 12, 0, i * W / 12, H), fill=(84, 110, 150), width=k // 2)
    for d in (-60, -30, 0, 30, 60):
        g.line((0, (90 - d) / 180 * H, W, (90 - d) / 180 * H), fill=GOLD if d == 0 else (84, 110, 150), width=k if d == 0 else k // 2)
    for f in S["constellations"].values():
        for l in f["lines"]:
            p = [at(l[i], l[i + 1]) for i in range(0, len(l), 2)]
            for a, b in zip(p, p[1:]):
                if abs(a[0] - b[0]) < W / 2:
                    g.line((a, b), fill=GOLD, width=k)
    for i in range(0, len(S["stars"]), 4):
        ra, dec, m = S["stars"][i:i + 3]
        if m > 3.6:
            break
        x, y = at(ra, dec)
        q = max(0.8, 2.2 - 0.45 * m) * k / 1.5
        g.ellipse((x - q, y - q, x + q, y + q), fill=(255, 248, 226))
    return shrink(im, w, h)


def tex_clock(h, w):
    k = 3
    n = w * k
    im = Image.new("RGB", (n, n), (240, 230, 204))
    g = ImageDraw.Draw(im)
    c = n / 2
    for r, wd in ((0.97, 3), (0.86, 1)):
        g.ellipse((c - c * r, c - c * r, c + c * r, c + c * r), outline=(40, 32, 26), width=wd * k)
    for i in range(60):
        t = math.radians(6 * i)
        g.line([(c + c * r * math.sin(t), c - c * r * math.cos(t)) for r in (0.86, 0.95)], fill=(40, 32, 26), width=k if i % 5 else 3 * k)
    # the hours in Roman figures, drawn as strokes with their feet to the middle; four is IIII, as on most old clocks
    sh = {"I": [((0, 0), (0, 1))], "V": [((-0.34, 1), (0, 0)), ((0, 0), (0.34, 1))], "X": [((-0.32, 1), (0.32, 0)), ((0.32, 1), (-0.32, 0))]}
    wide = {"I": 0.30, "V": 0.74, "X": 0.74}
    for i, s in enumerate(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
        t = math.radians(30 * i)
        x = -sum(wide[q] for q in s) / 2
        for q in s:
            x += wide[q] / 2
            for (x0, y0), (x1, y1) in sh[q]:
                pts = []
                for u, v in ((x0, y0), (x1, y1)):
                    r, off = c * (0.60 + 0.22 * v), c * 0.20 * (x + u)
                    pts.append((c + r * math.sin(t) + off * math.cos(t), c - r * math.cos(t) + off * math.sin(t)))
                g.line(pts, fill=(34, 28, 24), width=int(2.4 * k))
            x += wide[q] / 2
    return shrink(im, w, h)


def tex_paper(h, w):
    """Two open pages of the logbook: ruled lines of writing and a few small drawings."""
    k = 3
    W, H = w * k, h * k
    im = Image.new("RGB", (W, H), (240, 226, 190))
    g = ImageDraw.Draw(im)
    r = np.random.default_rng(1519)
    for side in (0, 1):
        x0, x1 = (0.05 + 0.5 * side) * W, (0.45 + 0.5 * side) * W
        for j in range(9):
            y = (0.10 + 0.092 * j) * H
            if side == 1 and j in (1, 2, 3):
                continue
            x = x0
            while x < x1 - 8 * k:
                L = r.uniform(5, 13) * k
                g.line([(x + L * q / 4, y + r.uniform(-1, 1) * k) for q in range(5)], fill=(92, 70, 52), width=k)
                x += L + 3 * k
        if side == 1:
            cx, cy = (x0 + x1) / 2, 0.29 * H
            g.ellipse((cx - 7 * k, cy - 7 * k, cx + 7 * k, cy + 7 * k), outline=(92, 70, 52), width=k)
            g.ellipse((cx - 16 * k, cy - 4 * k, cx + 16 * k, cy + 4 * k), outline=(92, 70, 52), width=k)
    g.line((W / 2, 0, W / 2, H), fill=(196, 176, 138), width=2 * k)
    return shrink(im, w, h)


def stone(h, w, pal):
    """The drum's limestone: coursed blocks with a mottled, chalky face and dark joints, as in the picture."""
    a = K.ashlar(h, w, pal, rows=9, per=2.1, contrast=2.6)
    m = K.swatch("rock", h, w, (1, 1, 1))
    m = np.clip(m / m.mean(), 0.5, 1.5)
    f = np.clip(np.minimum(np.minimum(np.arange(h), np.arange(h)[::-1])[:, None] / (h * 0.1), np.minimum(np.arange(w), np.arange(w)[::-1])[None, :] / (w * 0.1)), 0, 1)[..., None]
    m = m * f + np.roll(np.roll(m, h // 2, 0), w // 2, 1) * (1 - f)            # so it repeats without a seam
    a = a * (0.42 + 0.58 * m)
    ys = [round(h * i / 9) for i in range(9)]
    for y in ys:
        a[y] *= 0.72
    return C.tint(a, tuple(v * 0.90 for v in pal["base"]))


def textures():
    P = PAL
    warm = {n: K.mix(LIME[n], (0.84, 0.74, 0.56), 0.35) for n in LIME}
    timber = tuple(v * 0.60 for v in (0.52, 0.30, 0.17))
    green = K.mix(P["copper"]["base"], (0.20, 0.42, 0.34), 0.70)
    gold = K.mix(BRASS["base"], (0.80, 0.56, 0.22), 0.75)

    def copper(h, w):
        a = 0.5 * K.swatch("plaster", h, w, green) + 0.5 * K.swatch("rock", h, w, green)
        a = np.array(a)
        for x in (0, w // 2):                                       # plate laps and rivets
            a[:, x:x + 2] *= 0.62
            a[::h // 8, x + 5:x + 8] *= 0.7
        a[:2] *= 0.62
        return C.tint(a, green)
    return {
        "stone": lambda h, w: stone(h, w, warm),
        "map": tex_map, "chart": tex_chart, "globe": tex_globe, "clock": tex_clock, "paper": tex_paper,
        "floor": lambda h, w: C.tint(np.clip(C.tex_paving(h, w) * (0.45 + 0.55 * K.swatch("rock", h, w, (1, 1, 1))), 0, 1), tuple(v * 0.82 for v in warm["base"])),
        "copper": copper,
        "wood": lambda h, w: K.swatch("timber", h, w, timber),
        "brass": lambda h, w: 0.6 * np.full((h, w, 3), gold) + 0.4 * K.swatch("plaster", h, w, gold),
        "brasslight": lambda h, w: 0.6 * np.full((h, w, 3), K.mix(gold, (0.98, 0.82, 0.48), 0.45)) + 0.4 * K.swatch("plaster", h, w, K.mix(gold, (0.98, 0.82, 0.48), 0.45)),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, (0.20, 0.205, 0.215)),
        "red": lambda h, w: K.swatch("timber", h, w, (0.46, 0.13, 0.09)),
    }


# ------------------------------------------------------------------ shade: how closed-in each corner is, baked into the colours
def shade(every):
    """Vertex colours from the room itself: each corner is as dark as the things close round it make it (rays, not a lamp)."""
    verts, polys = [], []
    for b in every:
        off = len(verts)
        b.bm.verts.index_update()
        verts += [v.co.copy() for v in b.bm.verts]
        polys += [[off + v.index for v in f.verts] for f in b.bm.faces]
    tree = BVHTree.FromPolygons(verts, polys)
    dirs = []
    for i in range(26):
        z = 1 - (i + 0.5) / 26
        t = i * 2.399963
        dirs.append(Vector((math.sqrt(1 - z * z) * math.cos(t), math.sqrt(1 - z * z) * math.sin(t), z)))
    KD = bh.KIND
    metal = {KD[m] for m in METAL}
    glow = {KD.get("sw5", 6)}
    seen = {}
    for b in every:
        for f in b.bm.faces:
            f.normal_update()
        for f in b.bm.faces:
            kd = f[b.kind]
            reach = 0.9 if kd not in metal else 0.5
            mid = f.calc_center_median()
            for l in f.loops:
                n = f.normal if not f.smooth else l.vert.normal if l.vert.normal.dot(f.normal) > 0.2 else f.normal
                p = l.vert.co + (mid - l.vert.co) * 0.06 + n * 0.012
                key = (round(p.x, 2), round(p.y, 2), round(p.z, 2), round(n.x, 1), round(n.y, 1), round(n.z, 1), reach)
                if key not in seen:
                    Q = n.to_track_quat("Z", "Y").to_matrix()
                    s = 0.0
                    for d in dirs:
                        hit = tree.ray_cast(p, Q @ d, reach)
                        s += 1.0 if hit[0] is None else (hit[3] / reach) ** 1.0
                    seen[key] = s / len(dirs)
                k = seen[key]
                k = 0.30 + 0.70 * k ** 1.1 if kd not in metal else 0.45 + 0.55 * k
                r = g = bl = k
                if kd == KD["stone"]:
                    q = 0.90 + 0.10 * bh.vnoise3(l.vert.co, 0.9)
                    r, g, bl = r * q, g * q * 0.995, bl * q * 0.97
                elif kd == KD["copper"]:
                    q = 0.78 + 0.30 * bh.vnoise3(Vector((l.vert.co.x * 1.6, l.vert.co.y * 1.6, l.vert.co.z * 0.6)), 0.8)
                    r, g, bl = r * q * 0.95, g * q, bl * q
                elif kd == KD["floor"]:
                    q = 0.86 + 0.14 * bh.vnoise3(l.vert.co, 0.7)
                    r, g, bl = r * q, g * q, bl * q * 0.98
                l[b.col] = (r, g, bl, 1.0)


# ------------------------------------------------------------------ export
def export(B, parts, marks, out, arr):
    img = bh.make_image(arr)
    house = C._atlas_material("house", img)[0]
    brass, _, bs, *_ = C._atlas_material("brass", img)
    bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = 0.92, 0.30
    KD = bh.KIND
    metal = {KD[m] for m in METAL}
    tris = 0
    for name, (b, pivot) in [("model", (B, (0, 0, 0)))] + list(parts.items()):
        used = sorted({1 if f[b.kind] in metal else 0 for f in b.bm.faces})
        for f in b.bm.faces:
            f.material_index = used.index(1 if f[b.kind] in metal else 0)
        bmesh.ops.triangulate(b.bm, faces=b.bm.faces[:])
        tris += len(b.bm.faces)
        bmesh.ops.translate(b.bm, verts=b.bm.verts[:], vec=-Vector(pivot))
        me = bpy.data.meshes.new(name)
        b.bm.to_mesh(me)
        b.bm.free()
        for i in used:
            me.materials.append((house, brass)[i])
        ob = bpy.data.objects.new(name, me)
        ob.location = pivot
        bpy.context.scene.collection.objects.link(ob)
    for name, loc in marks:
        m = bpy.data.objects.new(name, None)
        m.location = loc
        bpy.context.scene.collection.objects.link(m)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True, export_apply=True, export_texcoords=True,
        export_vertex_color="MATERIAL", export_normals=True, export_materials="EXPORT", export_image_format="AUTO",
        export_jpeg_quality=82, export_cameras=False, export_lights=False, export_animations=False)
    house_first(out)
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    return tris


def house_first(path):
    from build_cathedral_interior import house_first as go
    go(path)


def build():
    marks, parts = [], {}
    B = C.Builder()
    walls(B)
    floor(B)
    ring(B)
    window(B)
    lanterns(B, marks)
    desk(B, marks)
    parts["orrery"] = orrery()
    wheels(B, parts, marks)
    clock(B, parts, marks)
    stool(B)
    m, arm = mount()
    parts["mount"] = (m, (0, 0, 0))
    parts["tube"] = tube()
    parts["cord"], parts["weight"] = weight(arm)
    parts["dome"] = dome()
    marks.append(("eye", (0, -1.95, 0.66)))
    return B, parts, marks


def main():
    argv = C.argv()
    out = C.out_path(argv, "observatory-interior.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas(textures())
    B, parts, marks = build()
    shade([B] + [b for b, _ in parts.values()])
    tris = export(B, parts, marks, out, arr)
    print("INTERIOR_TRIANGLES", tris)
    print("INTERIOR_BYTES", os.path.getsize(out))
    print("INTERIOR_OUT", out)


if __name__ == "__main__":
    main()
