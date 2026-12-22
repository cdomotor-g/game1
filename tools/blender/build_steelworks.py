"""The Steelworks (building id "steelworks", model id "steelworks-brick"), built to its look sheet and spec:
docs/art/sheets/steelworks.png and steelworks.md.

    blender --background --python tools/blender/build_steelworks.py -- [--out PATH]

A tall two-storey hall of dark red brick, 4.69 m across the gables and 7.94 m long, the ridge running front to back, under dark slate at
38 degrees with iron gutters and four downpipes. Front gable: a pair of big plank doors under a brick arch, centred, one round window high
in the gable; a heap of black coal left of the doors and a stack of grey iron bars on timber chocks right of them. Right side: two rows
of four tall arched windows; a squat round brick furnace with a domed iron hood against the wall at the back end and an iron pipe from
the hood into the wall. Back: one very tall square brick chimney (about twice the ridge) standing on the middle of the gable with a
`smoke_point` at its top, and a small arched window either side of its foot.

Slips in the sheet, as the spec says: the side view leaves out the bars and draws three windows a floor (kept: bars, four windows); it has
the chimney just in front of the back gable (stood on the gable).

Modelled with the ridge along X and the doors on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [4.69, 7.94]. The chimney and furnace stand outside.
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
from brick_kit import Walls  # noqa: E402

bh.rng.seed(1202)
rng = bh.rng

L, D = 7.94, 4.69
HW, HD = L / 2, D / 2
ZH = 5.0
PITCH = 0.781                      # 38 degrees
EAVE, GABLE = 0.35, 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
ST = 0.07
ZR = ZA + ST * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
CH_HS0, CH_HS1, CH_TOP = 0.66, 0.42, 13.4       # the chimney's half-width at the foot and the top, and its height
CH_X = HW + CH_HS0 - 0.1                         # it stands on the back gable (+x)
FUR_X, FUR_Y, FUR_R = HW - 1.77, -(HD + 0.9), 0.95
FLOOR = 2.5                                       # the first floor's level
SMOKE = None
W = Walls(HW, HD)

TILES = {
    "brick": (0, 256, 256, 512),
    "slate": (256, 256, 512, 512),
    "cbrick": (0, 128, 128, 256),
    "wood": (128, 128, 256, 256),
    "stone": (256, 128, 384, 256),
    "coal": (384, 128, 512, 256),
    "iron": (0, 0, 128, 128),
    "ground": (128, 0, 256, 128),
}
PAL = C.palette("steelworks")
SWATCHES = [
    (0.030, 0.030, 0.034),    # 0 dark: glass, the furnace's fire doors
    PAL["iron"]["dark"],      # 1 black iron: straps, hinges, pipes
    (0.46, 0.25, 0.09),       # 2 a faint glow in the furnace's mouth (judged by eye)
]


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def put(B, ax, s, u, tile, n, a, th, hh, zz, du=0.0, **kw):
    return W.put(B, ax, s, u, tile, n, a, th, hh, zz, du=du, **kw)


# ------------------------------------------------------------------ the hall
def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "brick", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0.0, ZH, (0, sy, 0), ref=1.6, du=1.3, dv=1.4)
    for sx in (-1, 1):
        C.panel_wall(B, "brick", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0.0, ZH + 0.001, (sx, 0, 0), ref=1.6, du=1.3, dv=1.4)
        C.panel_wall(B, "brick", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=1.6, du=HD / 2, top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    for sx in (-1, 1):                                                                       # corner pilasters
        for sy in (-1, 1):
            B.box("brick", (sx * (HW + 0.02), sy * (HD + 0.02), ZH / 2), (0.3, 0.3, ZH), bevel=0.014, edges="vtop", ref=(0.6, 0.6), jitter=0.005)
    us = (-2.85, -0.95, 0.95, 2.85)
    for sy in (-1, 1):
        for xb in np.linspace(-HW + 1.9, HW - 1.9, 3):                                         # piers between the bays
            B.box("brick", (xb, sy * (HD + 0.04), ZH / 2), (0.28, 0.12, ZH), bevel=0.01, edges="vtop", ref=(0.6, 0.6), jitter=0.004)
        B.box("brick", (0, sy * (HD + 0.045), FLOOR), (L + 0.1, 0.1, 0.16), bevel=0.01, ref=(1.0, 0.3))      # the string course
        for u in us:
            W.arched_window(B, "y", sy, u, 1.45, 0.8, 1.7)
            W.arched_window(B, "y", sy, u, 3.85, 0.8, 1.7)
    for sx in (-1, 1):
        B.box("brick", (sx * (HW + 0.045), 0, FLOOR), (0.1, D + 0.1, 0.16), bevel=0.01, ref=(1.0, 0.3))
    W.round_window(B, "x", -1, 0.0, 5.7, 0.5)                                                  # the front gable
    for u in (-1.6, 1.6):                                                                      # the back gable: a small arched window each side of the chimney
        W.arched_window(B, "x", 1, u, 1.9, 0.6, 1.1, ring=0.1)
    # eaves-level bands on the gables
    for sx in (-1, 1):
        B.box("brick", (sx * (HW + 0.04), 0, ZH - 0.1), (0.1, D + 0.05, 0.14), bevel=0.01, ref=(1.0, 0.3))


def doors(B):
    x = -HW
    R, rect_h = 1.1, 2.05
    W.plank_door(B, "x", -1, 0.0, 0.0, 2 * R, rect_h, tile="wood")
    W.arch_ring(B, "x", -1, 0.0, rect_h, R + 0.04, 0.28, "brick", n=13, depth=0.14, out=0.055, a0=0.0, a1=math.pi)
    for sd in (-1, 1):
        put(B, "x", -1, 0.0, "brick", 0.055, 0.28, 0.14, rect_h, rect_h / 2, du=sd * (R + 0.04 + 0.14))
    B.box("stone", (x - 0.22, 0, 0.06), (0.44, 2 * R + 0.6, 0.12), bevel=0.012, edges="vtop", ref=(1.0, 1.0))        # the threshold


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, -XR, XR, ROOF_HW, ZE, PITCH, ST, 2.4, row=1.0 / 14, under="wood", du=1.3, dv=1.7)
    B.box("slate", (0, 0, ZR + 0.07), (2 * XR + 0.1, 0.22, 0.14), bevel=0.012, orient="long", ref=0.8)             # a lead-grey ridge roll
    for sx in (-1, 1):
        x = sx * (XR + 0.02)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.06), ZE - 0.1 - 0.06 * PITCH), (x, 0.0, ZR + 0.05), 0.06, 0.2, bevel=0.01)
    for sy in (-1, 1):
        B.box("iron", (0, sy * (ROOF_HW + 0.03), ZE - 0.07), (2 * XR + 0.08, 0.13, 0.12), bevel=0.01, orient="long", ref=0.8)      # the gutters
        for sx in (-1, 1):                                                                                          # downpipes at the corners
            x, y = sx * (HW + 0.05), sy * (HD + 0.2)
            B.box("iron", (x, y, (ZE - 0.1) / 2), (0.09, 0.09, ZE - 0.1), bevel=0.008, orient="long", ref=0.8)
            B.box("iron", (x, y + sy * 0.03, 0.06), (0.16, 0.16, 0.1), bevel=0.008, ref=0.4)
            B.box("iron", (x, y - sy * 0.07, ZE - 0.12), (0.09, 0.16, 0.09), bevel=0.008, ref=0.4)


# ------------------------------------------------------------------ the chimney and the furnace
def chimney(B):
    """One very tall square brick chimney standing on the middle of the back gable, tapering as it rises, with two string courses, a corbelled
    cap and a dark throat; `smoke_point` over it."""
    global SMOKE
    segs = 10
    for k in range(segs):
        z0, z1 = CH_TOP * k / segs, CH_TOP * (k + 1) / segs
        h0 = CH_HS0 + (CH_HS1 - CH_HS0) * (z0 / CH_TOP)
        h1 = CH_HS0 + (CH_HS1 - CH_HS0) * (z1 / CH_TOP)
        C.frustum(B, "cbrick", (CH_X, 0, z0), (CH_X, 0, z1), h0 * math.sqrt(2), h1 * math.sqrt(2), n=4, rot=math.pi / 4, ref=(1.6, 1.2), caps=(False, False))
    for z in (4.2, 8.4):                                                                       # string courses
        h = CH_HS0 + (CH_HS1 - CH_HS0) * (z / CH_TOP) + 0.06
        B.box("cbrick", (CH_X, 0, z), (2 * h, 2 * h, 0.2), bevel=0.01, ref=(0.8, 0.3))
    for k in range(3):                                                                         # a corbelled cap: each step overhangs no more than it rises
        hs = CH_HS1 + 0.06 + 0.06 * k
        B.box("cbrick", (CH_X, 0, CH_TOP + 0.05 + 0.09 * k), (2 * hs, 2 * hs, 0.1), bevel=0.008, ref=(0.8, 0.3))
    top = CH_TOP + 0.33
    hs = CH_HS1 + 0.2
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):                                          # a plain rim round the throat
        B.box("cbrick", (CH_X + sx * (hs - 0.07), sy * (hs - 0.07), top + 0.06), ((0.14 if sx else 2 * hs), (0.14 if sy else 2 * hs), 0.12), ref=0.4)
    B.box("sw0", (CH_X, 0, top + 0.005), (2 * hs - 0.3, 2 * hs - 0.3, 0.01))
    SMOKE = Vector((CH_X, 0.0, top + 0.5))


def furnace(B):
    """A squat round brick furnace with a domed iron hood against the right wall at the back end, two small iron fire doors in its face and an
    iron pipe running from the hood into the wall."""
    cx, cy, R = FUR_X, FUR_Y, FUR_R
    zb = 1.25
    C.frustum(B, "brick", (cx, cy, 0.0), (cx, cy, zb), R, R * 0.98, n=18, caps=(False, False), ref=(1.6, 1.2), smooth=False)
    C.frustum(B, "stone", (cx, cy, zb), (cx, cy, zb + 0.1), R + 0.08, R + 0.08, n=18, caps=(False, True), ref=(1.2, 0.2))                 # a stone cap-ring
    n = 9                                                                                                       # the iron hood: stacked rings to a dome
    for k in range(n):
        a0, a1 = k / n * (math.pi / 2), (k + 1) / n * (math.pi / 2)
        r0, r1 = (R + 0.04) * math.cos(a0) * 0.96, (R + 0.04) * math.cos(a1) * 0.96
        C.frustum(B, "iron", (cx, cy, zb + 0.1 + 0.85 * math.sin(a0)), (cx, cy, zb + 0.1 + 0.85 * math.sin(a1)), r0, max(r1, 0.001), n=18,
                  caps=(False, False), ref=(1.2, 1.0), smooth=True)
    for z in (zb + 0.32, zb + 0.62):                                                                           # iron bands round the hood
        a = math.asin((z - zb - 0.1) / 0.85)
        C.frustum(B, "sw1", (cx, cy, z), (cx, cy, z + 0.04), (R + 0.04) * math.cos(a) * 0.96 + 0.025, (R + 0.04) * math.cos(a) * 0.96 + 0.025, n=18, caps=(False, False))
    # the fire doors: two small arched iron doors in the front-facing side (toward -x, the door gable), one glowing faintly
    for k, ang in enumerate((math.radians(205), math.radians(235))):
        dx, dy = math.cos(ang), math.sin(ang)
        px, py = cx + dx * (R + 0.01), cy + dy * (R + 0.01)
        rot = Matrix.Rotation(ang, 3, "Z")
        B.box("sw1", (px, py, 0.46), (0.07, 0.4, 0.56), rotm=rot, bevel=0.01, ref=0.4)
        B.box("sw2" if k == 0 else "sw0", (px + dx * 0.04, py + dy * 0.04, 0.46), (0.03, 0.3, 0.44), rotm=rot)
        B.box("sw1", (px + dx * 0.06, py + dy * 0.06, 0.46), (0.03, 0.025, 0.46), rotm=rot)
    # the pipe: up from the top of the hood, then across into the wall (the hood is under the right wall's windows)
    ptop = zb + 0.1 + 0.85
    C.frustum(B, "sw1", (cx - 0.15, cy + 0.05, ptop - 0.1), (cx - 0.15, cy + 0.05, ptop + 0.5), 0.09, 0.09, n=8, caps=(False, False))
    C.frustum(B, "sw1", (cx - 0.15, cy + 0.05, ptop + 0.5), (cx - 0.15, -HD - 0.02, ptop + 0.5), 0.09, 0.09, n=8, caps=(False, False))
    C.sphere(B, "sw1", (cx - 0.15, cy + 0.05, ptop + 0.5), (0.11, 0.11, 0.11), seg=8, rings=4, ref=0.3)
    B.box("sw1", (cx - 0.15, -HD - 0.04, ptop + 0.5), (0.2, 0.06, 0.2), bevel=0.01)                              # its collar in the wall


# ------------------------------------------------------------------ the yard
def lumps(B, tile, cx, cy, rad, hgt, n):
    for k in range(n):
        a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(0.0, 1.0)
        C.sphere(B, tile, (cx + math.cos(a) * rr * rad, cy + math.sin(a) * rr * rad * 1.1, 0.1 + hgt * (1 - rr) ** 0.9 * rng.uniform(0.7, 1.0)),
                 (rng.uniform(0.1, 0.18), rng.uniform(0.1, 0.18), rng.uniform(0.09, 0.15)), seg=5, rings=3, smooth=False, ref=0.5)


def yard(B):
    lumps(B, "coal", -HW - 0.95, 1.5, 0.9, 0.7, 42)                                            # coal left of the doors (modelled +y), low
    bx, by = -HW - 0.95, -1.7                                                                  # iron bars on two timber chocks right of the doors (-y)
    for dy in (-0.42, 0.42):
        B.box("wood", (bx, by + dy, 0.09), (0.9, 0.16, 0.18), bevel=0.008, ref=0.5)
    for r_, cnt in enumerate((4, 3, 2, 1)):
        for k in range(cnt):
            x = bx + (k - (cnt - 1) / 2) * 0.2
            B.box("iron", (x, by, 0.28 + r_ * 0.16), (0.16, 1.5, 0.14), bevel=0.012, edges="all", jitter=0.002, ref=0.4)


def ground(B):
    C.ground_patch(B, "ground", (0.5, 0.0), HW + 2.7, HD + 3.4, n=44, z=0.02, jitter=0.07)


def build():
    B = C.Builder()
    ground(B)
    walls(B)
    doors(B)
    roof(B)
    chimney(B)
    furnace(B)
    yard(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("brick", "slate", "chimney", "iron", "ground")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["brick"] or kd == K["cbrick"]:
        dk = DK["brick"] if kd == K["brick"] else DK["chimney"]
        damp = (1 - bh._sm(0.1, 1.0, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, dk, 0.8 * damp + 0.2 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        if p.x > HW - 0.1 and abs(p.y) < CH_HS0 + 0.3:                                       # soot on the chimney: its top and its flanks
            streak = 0.5 + 0.5 * bh.vnoise3(Vector((p.x * 3, p.y * 3, 0)), 0.5)
            rgb = to_dark(rgb, dk, 0.85 * bh._sm(CH_TOP - 4.5, CH_TOP + 0.3, p.z) * streak)
        near = max(0.0, 1 - math.hypot(p.x - FUR_X, p.y - FUR_Y) / 1.8)
        rgb = to_dark(rgb, dk, 0.5 * near * (1 - bh._sm(0.4, 2.8, p.z)))                      # blackened round the furnace
    elif kd == K["slate"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["slate"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["iron"]:
        near = max(0.0, 1 - math.hypot(p.x - FUR_X, p.y - FUR_Y) / 1.4)
        rgb = to_dark(rgb, DK["iron"], 0.6 * near)                                             # soot over the furnace's hood
    elif kd == K["wood"]:
        rgb = to_dark(rgb, C.ratio(PAL["door"]), 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, C.ratio(PAL["door"]), 0.5)
    elif kd == K["ground"]:
        coal = max(0.0, 1 - math.hypot(p.x + HW + 0.95, p.y - 1.5) / 2.2)
        rgb = to_dark(rgb, DK["ground"], 0.7 * coal + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, 0)), 0.5))   # coal dust round the heap
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "steelworks-brick.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "brick": lambda h, w: np.clip(0.8 * C.tex_brick(h, w, PAL["brick"], course=22, brick=62, seed=1203), 0, 1),
        "slate": lambda h, w: np.clip(0.88 * C.tex_slate(h, w, PAL["slate"], rows=14), 0, 1),
        "cbrick": lambda h, w: np.clip(0.82 * C.tex_brick(h, w, PAL["chimney"], course=22, brick=62, seed=1204), 0, 1),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["door"]["base"]) * 0.9),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, np.array((0.36, 0.34, 0.30))),
        "coal": lambda h, w: np.clip(C.structure(C._cells(h, w, 40, 1205, tone=(0.5, 0.5), edge=3.0), 0.5, 1.6)[..., None] * np.array(PAL["coal"]["base"]) * 1.15, 0, 1),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, np.array(PAL["iron"]["base"])),
        "ground": lambda h, w: C.tex_grass(h, w, PAL["ground"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("STEEL_TRIANGLES", tris)
    print("STEEL_BYTES", os.path.getsize(out))
    print("STEEL_OUT", out)


if __name__ == "__main__":
    main()
