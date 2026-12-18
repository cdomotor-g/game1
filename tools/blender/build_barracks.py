"""The Barracks (building id "barracks", model id "barracks-stone"), built to its look sheet and spec:
docs/art/sheets/barracks.png and barracks.md (front and back only: the spec sets the ends and the yard).

    blender --background --python tools/blender/build_barracks.py -- [--out PATH]

A long, plain two-storey range of grey rubble stone, 6.6 m long and 3.9 m deep, under a grey slate gable roof at 38 degrees. A plank
door centred on the front LONG side, up one stone step, under a small slate hood on timber brackets (a door on a long side is
allowed here: the eave is a full storey above it and the door has its own little roof). Front: two shuttered windows each side of
the door, five small square windows upstairs, a row of small low arched cellar vents at the foot of the wall. A plain stone stack at
the peak of each end gable (`smoke_point` on each). Ends: plain rubble, one small window on each floor under the stack. Back: five
small windows upstairs, five shuttered below, the row of vents, no door. A drill yard in front: trodden earth inside a low,
knee-high drystone wall that starts at the two front corners and runs straight out, with a gateway in line with the door and a stone
pier each side; inside it a spear rack (an A-frame with spears stood in it) and a wooden practice post with a worn ring of earth
round it, and a worn path from the gate to the door.

Modelled directly in its final frame (no turn): the front long side faces glTF +z (Blender -Y). `walls` is [6.6, 3.9] (x extent, z
extent of the hall) and `doorAt` is 0. The yard is 3.4 m deep, inside the triad's lower cell. Two chimneys, so two markers:
`smoke_point` on the +X stack and `smoke_point_2` on the other. The hood is only in the Blender model.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import build_house as bh  # noqa: E402

bh.rng.seed(137)
rng = bh.rng

W, D = 6.6, 3.9
HW, HD = W / 2, D / 2
ZH = 5.6
PITCH = 0.781                       # 38 degrees
EAVE = 0.35
XR = HW + 0.2
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
SLATE_T = 0.12
ZR = ZA + SLATE_T * math.sqrt(1 + PITCH ** 2)
YARD = 3.4                          # how far the wall runs out from the front
GATE = 1.0                          # half the gateway
STACK_TOP = ZR + 0.95
SLATE_ROWS = 16
SLATE_REF = 2.4

TILES = {
    "stone": (0, 256, 256, 512),
    "slate": (256, 256, 512, 512),
    "wood": (256, 128, 512, 256),
    "shutter": (256, 40, 384, 128),
    "yard": (0, 0, 128, 128),
    "worn": (128, 0, 256, 128),
    "ground": (384, 40, 512, 128),
}
PAL = C.palette("barracks")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: window and vent openings
    (0.15, 0.15, 0.17),      # 1 iron: hinges, latch
    PAL["slate"]["light"],   # 2 spear heads, bright
]




# ------------------------------------------------------------------ walls
def bx(B, face, tile, u, v, n, w, t, h, **kw):
    """A box on a wall: `u` along the wall (to the right looking at it), v height, n out of the wall, w wide, t thick, h tall."""
    if face == "F":
        return B.box(tile, (u, -(HD + n), v), (w, t, h), **kw)
    if face == "B":
        return B.box(tile, (-u, HD + n, v), (w, t, h), **kw)
    if face == "R":
        return B.box(tile, (HW + n, u, v), (t, w, h), **kw)
    return B.box(tile, (-(HW + n), -u, v), (t, w, h), **kw)


def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "stone", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0, ZH, (0, sy, 0), ref=2.2, du=1.2, dv=1.15)
    for sx in (-1, 1):
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0, ZH + 0.001, (sx, 0, 0), ref=2.2, du=1.05, dv=1.15)
        C.panel_wall(B, "stone", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=2.2, du=HD / 2, top_fn=lambda u: ZH + (HD - abs(-HD + 2 * HD * u)) * PITCH)
    for sy in (-1, 1):                                                  # a plain timber eaves plate
        B.box("wood", (0, sy * (HD + 0.05), ZH - 0.08), (W + 0.3, 0.1, 0.14), bevel=0.01, orient="long", ends=True, ref=1.0)


def small_window(B, face, u, z, d=0.0):
    """A small square window: a dark opening in a stone surround with a sill."""
    bx(B, face, "stone", u, z, 0.02, 0.62, 0.08, 0.62, bevel=0.01, ref=0.6)
    bx(B, face, "sw0", u, z, 0.065, 0.44, 0.03, 0.44)
    bx(B, face, "stone", u, z - 0.37, 0.09, 0.78, 0.15, 0.08, bevel=0.01, ref=0.6)


def shuttered(B, face, u, z):
    """A shuttered window, shutters closed: a stone sill, a timber frame, two shutter leaves with strap hinges."""
    bx(B, face, "wood", u, z, 0.03, 0.9, 0.07, 1.14, bevel=0.01, orient="long", ref=0.8)
    for s in (-1, 1):
        bx(B, face, "shutter", u + s * 0.21, z, 0.085, 0.38, 0.05, 1.0, orient="long", ref=0.8)
        for dz in (-0.3, 0.3):
            bx(B, face, "sw1", u + s * 0.21, z + dz, 0.115, 0.4, 0.015, 0.07)
    bx(B, face, "stone", u, z - 0.62, 0.1, 1.1, 0.16, 0.09, bevel=0.01, ref=0.6)


def vent(B, face, u):
    """A small low arched opening at the foot of the wall: a cellar vent."""
    bx(B, face, "stone", u, 0.27, 0.02, 0.52, 0.07, 0.4, bevel=0.01, ref=0.5)
    bx(B, face, "sw0", u, 0.25, 0.06, 0.36, 0.03, 0.26)
    for i in range(5):
        a = math.pi * (i + 0.5) / 5
        bx(B, face, "stone", u - math.cos(a) * 0.18, 0.37 + math.sin(a) * 0.12, 0.07, 0.1, 0.06, 0.1, ref=0.3)


def openings(B):
    for x in (-2.6, -1.3, 1.3, 2.6):                    # the front: two shuttered windows each side of the door
        shuttered(B, "F", x, 1.75)
        vent(B, "F", x)
    for x in (-2.6, -1.3, 0.0, 1.3, 2.6):               # five small square windows upstairs, front and back
        small_window(B, "F", x, 4.3)
        small_window(B, "B", x, 4.3)
        shuttered(B, "B", x, 1.75)                      # the back: five shuttered below, five vents, no door
        vent(B, "B", x)
    for face in ("R", "L"):                             # the ends: one small window a floor, under the stack
        small_window(B, face, 0.0, 1.9)
        small_window(B, face, 0.0, 4.3)


def door(B):
    """A plank door centred on the front long side, up one stone step, under a small slate hood on timber brackets."""
    x, y = 0.0, -HD
    B.box("sw0", (x, y + 0.04, 1.05), (1.06, 0.08, 2.1))
    for i in range(4):
        B.box("wood", (x - 0.375 + i * 0.25, y - 0.04, 1.03), (0.24, 0.06, 2.04), bevel=0.008, orient="long", ref=1.0)
    for z in (0.5, 1.6):
        B.box("sw1", (x, y - 0.075, z), (0.95, 0.025, 0.09))
    B.box("sw1", (x + 0.36, y - 0.085, 1.0), (0.05, 0.03, 0.15))
    for s in (-1, 1):
        B.box("wood", (x + s * 0.58, y - 0.06, 1.1), (0.15, 0.13, 2.25), bevel=0.012, orient="long", ends=True, ref=1.0)
    B.box("wood", (x, y - 0.06, 2.2), (1.32, 0.13, 0.15), bevel=0.012, orient="long", ends=True, ref=1.0)
    B.box("stone", (x, y - 0.4, 0.09), (1.5, 0.7, 0.18), bevel=0.025, edges="vtop", ref=0.8, jitter=0.004)      # the one step
    # the hood: a slate slope on two timber brackets, with a small slate cheek each side
    hz, drop, out, half = 2.85, 0.45, 0.95, 0.95
    top0, top1 = Vector((0, y, hz)), Vector((0, y - out, hz - drop))
    a0, a1 = Vector((-half, y, hz)), Vector((half, y, hz))
    b0, b1 = Vector((-half, y - out, hz - drop)), Vector((half, y - out, hz - drop))
    n_ = Vector((0, -drop, out)).normalized()
    f = B.quad([B.bm.verts.new(a0), B.bm.verts.new(a1), B.bm.verts.new(b1), B.bm.verts.new(b0)], n_)
    u0, v0, u1, v1 = bh.tile_uv_rect("slate")
    for l in f.loops:
        l[B.uv].uv = (u0 + (0.1 + (l.vert.co.x + 1) / 2.4) * (u1 - u0), v0 + (0.1 + (l.vert.co.y - y) / -2.4) * (v1 - v0))
    f[B.kind] = bh.KIND["slate"]
    th = 0.07
    B.assign([B.quad([B.bm.verts.new(a0 - Vector((0, 0, th))), B.bm.verts.new(a1 - Vector((0, 0, th))), B.bm.verts.new(b1 - Vector((0, 0, th))), B.bm.verts.new(b0 - Vector((0, 0, th)))], -n_)], "wood", ref=1.0)
    B.assign([B.quad([B.bm.verts.new(b0), B.bm.verts.new(b1), B.bm.verts.new(b1 - Vector((0, 0, th))), B.bm.verts.new(b0 - Vector((0, 0, th)))], (0, -1, 0))], "slate", ref=1.5)
    for s in (-1, 1):
        B.assign([B.quad([B.bm.verts.new((s * half, y, hz)), B.bm.verts.new((s * half, y - out, hz - drop)), B.bm.verts.new((s * half, y - out, hz - drop - th)), B.bm.verts.new((s * half, y, hz - th))], (s, 0, 0))], "slate", ref=1.5)
        B.beam((s * (half - 0.1), y - 0.02, hz - 0.62), (s * (half - 0.1), y - out + 0.12, hz - drop - th - 0.02), 0.07, 0.09, bevel=0.0)


# ------------------------------------------------------------------ roof and stacks
def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, -XR, XR, ROOF_HW, ZE, PITCH, SLATE_T, SLATE_REF, row=1.0 / SLATE_ROWS, under="wood")
    C.frustum(B, "slate", (-XR, 0, ZR + 0.03), (XR, 0, ZR + 0.03), 0.12, 0.12, n=8, ref=(2.4, 0.6), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):
        x = sx * (XR + 0.01)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.03), ZE - 0.05), (x, 0.0, ZR + 0.04), 0.06, 0.13, bevel=0.008)


SMOKES = []


def stacks(B):
    """A plain stone stack at the peak of each end gable, flush with the gable face, with a flat capping stone."""
    for sx in (-1, 1):
        xo, xi = sx * (HW + 0.05), sx * (HW - 0.6)
        x0, x1 = min(xo, xi), max(xo, xi)
        z0 = ZH + 0.5
        for fx, nx in ((x0, -1), (x1, 1)):
            C.panel_wall(B, "stone", (fx, -0.42, 0), (fx, 0.42, 0), z0, STACK_TOP, (nx, 0, 0), ref=2.2, du=0.9, dv=1.2)
        for sy in (-1, 1):
            C.panel_wall(B, "stone", (x0, sy * 0.42, 0), (x1, sy * 0.42, 0), z0, STACK_TOP, (0, sy, 0), ref=2.2, du=0.7, dv=1.2)
        cx = (x0 + x1) / 2
        B.box("stone", (cx, 0, STACK_TOP + 0.04), (x1 - x0 + 0.16, 0.98, 0.09), bevel=0.01, ref=0.8)
        B.box("sw0", (cx, 0, STACK_TOP + 0.09), (x1 - x0 - 0.2, 0.4, 0.02))
        SMOKES.append((sx, Vector((cx, 0.0, STACK_TOP + 0.2))))


# ------------------------------------------------------------------ the drill yard
def wall_run(B, p0, p1, h=0.55, t=0.42):
    p0, p1 = Vector(p0), Vector(p1)
    L = (p1 - p0).length
    d = (p1 - p0).normalized()
    rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
    c = (p0 + p1) / 2
    B.box("stone", (c.x, c.y, h / 2), (L, t, h), rotm=rot, bevel=0.02, edges="vtop", ref=(1.6, 0.55), jitter=0.01)
    k = max(1, int(L / 0.55))                                           # coping stones along the top, uneven, drystone
    for i in range(k):
        q = p0.lerp(p1, (i + 0.5) / k)
        B.box("stone", (q.x, q.y, h + 0.04), (L / k - 0.02, t + 0.04, 0.09 + rng.uniform(0.0, 0.05)), rotm=rot, bevel=0.01, ref=0.4)


def pier(B, x, y):
    B.box("stone", (x, y, 0.5), (0.5, 0.5, 1.0), bevel=0.02, edges="vtop", orient="long", ref=(0.8, 1.2), jitter=0.006)
    B.box("stone", (x, y, 1.06), (0.62, 0.62, 0.1), bevel=0.015, ref=0.6)
    C.frustum(B, "stone", (x, y, 1.1), (x, y, 1.24), 0.3, 0.05, n=4, ref=0.5, rot=math.pi / 4)


def yard(B):
    yf = -(HD + YARD)
    wall_run(B, (-HW, -HD), (-HW, yf))
    wall_run(B, (HW, -HD), (HW, yf))
    wall_run(B, (-HW, yf), (-GATE - 0.25, yf))
    wall_run(B, (GATE + 0.25, yf), (HW, yf))
    pier(B, -GATE, yf)
    pier(B, GATE, yf)
    # the earth floor of the yard, trodden bare, a worn ring round the practice post and a worn path from the gate to the door
    u0, v0, u1, v1 = bh.tile_uv_rect("yard")
    xs = np.linspace(-HW + 0.2, HW - 0.2, 5)
    ys = np.linspace(-HD - 0.05, yf + 0.2, 4)
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            f = B.quad([B.bm.verts.new((xs[i], ys[j], 0.012)), B.bm.verts.new((xs[i + 1], ys[j], 0.012)), B.bm.verts.new((xs[i + 1], ys[j + 1], 0.012)), B.bm.verts.new((xs[i], ys[j + 1], 0.012))], (0, 0, 1))
            ou, ov = rng.random() * 0.5, rng.random() * 0.5
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + (l.vert.co.x - xs[i]) / 3.5) * (u1 - u0), v0 + (ov + (l.vert.co.y - ys[j]) / 3.5) * (v1 - v0))
            f[B.kind] = bh.KIND["yard"]
    wu0, wv0, wu1, wv1 = bh.tile_uv_rect("worn")
    px, py = 1.9, -(HD + 2.3)
    n = 14
    for i in range(n):                                                    # the worn ring
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        pts = [(px + math.cos(a0) * 0.25, py + math.sin(a0) * 0.25), (px + math.cos(a0) * 0.85, py + math.sin(a0) * 0.85),
               (px + math.cos(a1) * 0.85, py + math.sin(a1) * 0.85), (px + math.cos(a1) * 0.25, py + math.sin(a1) * 0.25)]
        f = B.quad([B.bm.verts.new((x, y, 0.02)) for x, y in pts], (0, 0, 1))
        for l in f.loops:
            l[B.uv].uv = (wu0 + (0.2 + (l.vert.co.x - px + 1) / 2 * 0.5) * (wu1 - wu0), wv0 + (0.2 + (l.vert.co.y - py + 1) / 2 * 0.5) * (wv1 - wv0))
        f[B.kind] = bh.KIND["worn"]
    ypath = np.linspace(yf + 0.1, -HD - 0.1, 5)
    for j in range(len(ypath) - 1):                                      # the path, a little wider at the gate and at the step
        wa, wb = 0.55 + 0.1 * rng.random(), 0.55 + 0.1 * rng.random()
        f = B.quad([B.bm.verts.new((-wa, ypath[j], 0.021)), B.bm.verts.new((wa, ypath[j], 0.021)), B.bm.verts.new((wb, ypath[j + 1], 0.021)), B.bm.verts.new((-wb, ypath[j + 1], 0.021))], (0, 0, 1))
        for l in f.loops:
            l[B.uv].uv = (wu0 + (0.2 + (l.vert.co.x + 1) / 2 * 0.5) * (wu1 - wu0), wv0 + (0.2 + (l.vert.co.y - ypath[j]) / 1.2 * 0.5) * (wv1 - wv0))
        f[B.kind] = bh.KIND["worn"]
    # the practice post: a stout post with a few cut notches
    C.frustum(B, "wood", (px, py, 0.0), (px, py, 1.85), 0.15, 0.13, n=10, ref=(0.6, 1.8), smooth=False)
    for z in (1.1, 1.4, 1.65):
        B.box("sw0", (px, py - 0.14, z), (0.06, 0.03, 0.07))
    B.box("wood", (px, py, 1.9), (0.22, 0.22, 0.05), ref=0.3)
    # the spear rack: two A-frames joined by rails, with spears stood in it
    rx, ry = -2.15, -(HD + 0.95)
    for dx in (-0.65, 0.65):
        for dy in (-0.3, 0.3):
            B.beam((rx + dx, ry + dy, 0.0), (rx + dx, ry, 1.05), 0.07, 0.08, bevel=0.0)
        B.box("wood", (rx + dx, ry, 1.05), (0.1, 0.12, 0.08), ref=0.3)
    B.box("wood", (rx, ry, 1.05), (1.45, 0.07, 0.07), bevel=0.006, orient="long", ref=0.6)
    for dy in (-0.22, 0.22):
        B.box("wood", (rx, ry + dy, 0.45), (1.45, 0.06, 0.06), bevel=0.006, orient="long", ref=0.6)
    for i in range(8):
        x = rx - 0.56 + i * 0.16
        lean = rng.uniform(-0.04, 0.04)
        foot = Vector((x, ry + 0.04, 0.12))
        tip = Vector((x + lean, ry - 0.1, 2.05))
        B.beam(foot, tip, 0.035, 0.035, bevel=0.0)
        C.frustum(B, "sw2", tip, tip + Vector((0, -0.01, 0.2)), 0.04, 0.0, n=4, rot=math.pi / 4)


def ground(B):
    """A thin skirt of grass tufts round the foot of the yard wall, inside the tile."""
    u0, v0, u1, v1 = bh.tile_uv_rect("ground")
    for _ in range(30):
        tx = rng.choice((-1, 1)) * rng.uniform(HW - 0.1, HW + 0.7)
        ty = rng.uniform(-HD - YARD, HD + 0.6)
        for k in range(4):
            a = rng.uniform(0, 2 * math.pi)
            lean = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.05, 0.14)
            base = Vector((tx + rng.uniform(-0.05, 0.05), ty + rng.uniform(-0.05, 0.05), 0.0))
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.018
            f = B.quad([B.bm.verts.new(base - side), B.bm.verts.new(base + side), B.bm.verts.new(base + lean + Vector((0, 0, rng.uniform(0.16, 0.3))))], lean + Vector((0, 0, 0.5)))
            for l in f.loops:
                l[B.uv].uv = (u0 + rng.random() * 0.3 * (u1 - u0), v0 + rng.random() * 0.3 * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]


def build():
    B = C.Builder()
    ground(B)
    walls(B)
    openings(B)
    door(B)
    roof(B)
    stacks(B)
    yard(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("stone", "slate", "timber", "yard")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["stone"]:
        damp = (1 - bh._sm(0.0, 1.0, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.4) * (1 - bh._sm(0.1, 0.9, p.z))
        rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.03 * m), rgb[2] * (1 - 0.4 * m))
        if abs(p.x) > HW - 0.8 and p.z > ZR - 0.6:                                 # soot under each cap, running down the stack
            so = min(1.0, bh._sm(STACK_TOP - 1.4, STACK_TOP, p.z) + 0.3 * bh.vnoise3(p, 0.2))
            k_ = 1 - 0.75 * so
            rgb = (rgb[0] * k_, rgb[1] * k_ * 0.97, rgb[2] * k_ * 0.93)
    elif kd == K["slate"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.55)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.05 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["slate"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd in (K["wood"], K["shutter"]):
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "barracks-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    worn = tuple(c * 0.78 for c in PAL["yard"]["base"])
    arr = C.atlas({
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
        "slate": lambda h, w: C.tex_slate(h, w, PAL["slate"], rows=SLATE_ROWS),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "shutter": lambda h, w: C.swatch_cell("timber", h, w, PAL["shutter"]["base"]),
        "yard": lambda h, w: C.tint(C.tex_earth(h, w), PAL["yard"]["base"]),
        "worn": lambda h, w: C.tint(C.tex_earth(h, w), worn),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), PAL["ground"]["base"]),
    })
    B = build()
    markers = [("smoke_point" if sx > 0 else "smoke_point_2", tuple(p)) for sx, p in SMOKES]

    def weather_only(b):
        C.weather(b, extra, ground=0.3)
    tris = C.export(B, out, arr, weather_only, markers=markers)
    print("BARRACKS_TRIANGLES", tris)
    print("BARRACKS_BYTES", os.path.getsize(out))
    print("BARRACKS_OUT", out)


if __name__ == "__main__":
    main()
