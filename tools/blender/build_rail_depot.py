"""The Rail Depot (building id "rail-depot", model id "rail-depot-brick"), built to its look sheet and spec:
docs/art/sheets/rail-depot.png and rail-depot.md.

    blender --background --python tools/blender/build_rail_depot.py -- [--out PATH]

A two-storey goods shed of red brick, 4.2 m across the gables and 7.4 m long, the ridge running front to back, under dark slate at 38
degrees with a row of rounded terracotta ridge tiles. Front gable: one big round-arched opening, centred, the pair of plank doors folded
back either side, a round window high in the gable; a pair of iron rails on timber sleepers runs straight out of the opening to the edge of
the plot. Right side: a row of arched windows upstairs; along the whole wall a low timber platform under a slate lean-to canopy on timber
posts with braces, two plank sliding doors onto it, and a timber jib crane with an iron hook at the front end of the platform. A round brick
water tower with a cone slate roof, a little taller than the ridge, stands at the back end of the right side. Back: a pair of tall arched
plank doors, centred, a round window high in the gable. No chimney, no `smoke_point`.

Slips in the sheet, as the spec says: the side view leaves out the crane (kept at the front end); the front view leaves out the tower
(kept); the back view shows the crane at the back end (kept at the front only); the back doors are tall and arched (as drawn).

Modelled with the ridge along X and the opening on the -X gable, then turned (`gable_front`) so that gable is the front (glTF +z); the
right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [4.2, 7.4]. The platform, tower and rails stand outside.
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

bh.rng.seed(1203)
rng = bh.rng

L, D = 7.4, 4.2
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
FLOOR = 2.5
PLAT_W, PLAT_Z = 2.0, 0.5                             # the platform: its depth from the wall and the height of its deck
PLAT_X0, PLAT_X1 = -HW - 0.4, 3.2
CAN_HI, CAN_LO = 3.5, 2.85                            # the canopy's high edge at the wall and low edge on its posts
TW_X, TW_Y, TW_R, TW_H, TW_TOP = HW + 0.8, -(HD + 0.8), 1.3, 5.3, 7.6     # the water tower: centre, radius, wall height, tip of the cone
GAUGE = 1.0
W = Walls(HW, HD)

TILES = {
    "brick": (0, 256, 256, 512),
    "slate": (256, 256, 512, 512),
    "wood": (0, 128, 128, 256),
    "deck": (128, 128, 256, 256),
    "stone": (256, 128, 384, 256),
    "ridge": (384, 128, 512, 256),
    "iron": (0, 0, 128, 128),
    "ground": (128, 0, 256, 128),
    "timber": (256, 40, 384, 128),
}
PAL = C.palette("rail-depot")
IRON = C.palette("steelworks")["iron"]
SWATCHES = [
    (0.030, 0.030, 0.034),    # 0 dark: glass, the opening's dark
    IRON["dark"],             # 1 black iron: straps, hinges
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
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("brick", (sx * (HW + 0.02), sy * (HD + 0.02), ZH / 2), (0.3, 0.3, ZH), bevel=0.014, edges="vtop", ref=(0.6, 0.6), jitter=0.005)
    for sy in (-1, 1):
        B.box("brick", (0, sy * (HD + 0.045), FLOOR + 1.0), (L + 0.1, 0.1, 0.14), bevel=0.01, ref=(1.0, 0.3))        # a string course under the upper windows
    for sx in (-1, 1):
        B.box("brick", (sx * (HW + 0.045), 0, ZH - 0.1), (0.1, D + 0.05, 0.14), bevel=0.01, ref=(1.0, 0.3))
    ups = (-2.8, -1.4, 0.0, 1.4, 2.8)
    for u in ups:
        W.arched_window(B, "y", -1, u, 4.0, 0.7, 1.25)                                          # right side: five upstairs
        W.arched_window(B, "y", 1, u, 4.0, 0.7, 1.25)                                           # left side
    for u in (-2.4, 0.0, 2.4):
        W.arched_window(B, "y", 1, u, 1.55, 0.7, 1.5)                                           # left side, downstairs
    W.round_window(B, "x", -1, 0.0, 5.75, 0.42)                                                 # the front gable
    W.round_window(B, "x", 1, 0.0, 5.75, 0.42)                                                  # the back gable


def front_opening(B):
    """The big round-arched opening on the front gable, centred: a dark mouth in a ring of brick, the pair of plank doors folded back."""
    R, rect_h = 1.2, 2.4
    W.arched_window(B, "x", -1, 0.0, rect_h / 2 + R / 2, 2 * R, rect_h + R, bars=False, ring=0.3)
    for sd in (-1, 1):
        put(B, "x", -1, 0.0, "brick", 0.04, 0.3, 0.12, rect_h, rect_h / 2, du=sd * (R + 0.15))
        hinge = Vector((-HW - 0.12, sd * (R + 0.08), 0.0))                                      # a leaf, swung out and back toward its side
        d = Vector((-0.45, sd * 0.89, 0.0)).normalized()
        c = hinge + d * 0.62
        rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
        B.box("wood", (c.x, c.y, 1.45), (1.24, 0.08, 2.9), rotm=rot, bevel=0.008, orient="long", ref=0.8)
        for z in (0.5, 1.45, 2.4):                                                              # iron straps across, and a diagonal brace
            B.box("sw1", (c.x - 0.04 * d.y, c.y + 0.04 * d.x, z), (1.2, 0.04, 0.09), rotm=rot)
        B.box("sw1", (hinge.x, hinge.y, 0.5), (0.08, 0.08, 0.12))
        B.box("sw1", (hinge.x, hinge.y, 2.4), (0.08, 0.08, 0.12))


def back_doors(B):
    R, rect_h = 1.0, 2.6
    W.plank_door(B, "x", 1, 0.0, 0.0, 2 * R, rect_h, tile="wood")
    W.arch_ring(B, "x", 1, 0.0, rect_h, R + 0.04, 0.26, "brick", n=11, depth=0.14, out=0.055, a0=0.0, a1=math.pi)
    for sd in (-1, 1):
        put(B, "x", 1, 0.0, "brick", 0.055, 0.26, 0.14, rect_h, rect_h / 2, du=sd * (R + 0.04 + 0.13))
    B.box("stone", (HW + 0.2, 0, 0.06), (0.4, 2 * R + 0.6, 0.12), bevel=0.012, edges="vtop", ref=(1.0, 1.0))


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, -XR, XR, ROOF_HW, ZE, PITCH, ST, 2.4, row=1.0 / 14, under="wood", du=1.3, dv=1.7)
    n = 30
    for k in range(n):                                                                        # a row of rounded terracotta ridge tiles
        x = -XR + (k + 0.5) * 2 * XR / n
        C.sphere(B, "ridge", (x, 0, ZR + 0.08), (XR / n * 1.05, 0.2, 0.15), seg=8, rings=4, smooth=True, ref=0.4)
    for sx in (-1, 1):
        x = sx * (XR + 0.02)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.06), ZE - 0.1 - 0.06 * PITCH), (x, 0.0, ZR + 0.05), 0.06, 0.2, bevel=0.01, tile="timber")
    for sy in (-1, 1):
        B.box("timber", (0, sy * (ROOF_HW + 0.03), ZE - 0.07), (2 * XR + 0.08, 0.12, 0.12), bevel=0.01, orient="long", ref=0.8)


# ------------------------------------------------------------------ the platform, canopy, crane
def platform(B):
    """A low timber platform along the right wall (modelled -y) on short posts, boards laid along it; two plank sliding doors on the wall
    above it; a slate lean-to canopy on posts with braces."""
    y0, y1 = -HD, -(HD + PLAT_W)
    xa, xb = PLAT_X0, PLAT_X1
    cx, ln = (xa + xb) / 2, xb - xa
    B.box("timber", (cx, y1 + 0.06, PLAT_Z - 0.17), (ln, 0.1, 0.34), bevel=0.01, orient="long", ref=0.8)                  # the front skirt board
    B.box("timber", (cx, (y0 + y1) / 2, PLAT_Z - 0.2), (ln - 0.2, 0.1, 0.12), bevel=0.01, orient="long", ref=0.8)
    for x in np.linspace(xa + 0.3, xb - 0.3, 8):                                                                           # joists, posts
        B.box("timber", (x, (y0 + y1) / 2, PLAT_Z - 0.12), (0.1, PLAT_W - 0.1, 0.1), bevel=0.008, ref=0.5)
        B.box("timber", (x, y1 + 0.12, 0.15), (0.14, 0.14, 0.3), bevel=0.008, ref=0.5)
    nb = round((PLAT_W - 0.08) / 0.2)
    for k in range(nb):
        y = y0 - 0.04 - (k + 0.5) * (PLAT_W - 0.08) / nb
        B.box("deck", (cx, y, PLAT_Z - 0.03), (ln, (PLAT_W - 0.08) / nb - 0.012, 0.05), bevel=0.004, orient="long", ref=(1.6, 0.4), jitter=0.003)
    # two plank sliding doors hung on an iron rail
    for u in (-1.5, 1.2):
        for k in range(7):
            B.box("wood", (u + (k - 3) * 0.21, -(HD + 0.07), PLAT_Z + 1.2), (0.2, 0.06, 2.3), bevel=0.004, orient="long", ref=0.7)
        for z in (PLAT_Z + 0.4, PLAT_Z + 1.95):
            B.box("sw1", (u, -(HD + 0.105), z), (1.45, 0.03, 0.08))
        B.box("sw1", (u + 0.45, -(HD + 0.12), PLAT_Z + 0.95), (0.07, 0.03, 0.2))
        B.box("timber", (u, -(HD + 0.1), PLAT_Z + 2.42), (1.6, 0.1, 0.12), bevel=0.008, ref=0.5)
    B.box("sw1", (cx, -(HD + 0.15), PLAT_Z + 2.55), (ln - 0.4, 0.05, 0.05))                                                 # the door rail
    # the canopy: a slate slope from the wall down to a beam on posts
    dep = PLAT_W + 0.1
    ang = math.atan2(CAN_HI - CAN_LO, dep + 0.15)
    sl = math.hypot(dep + 0.15, CAN_HI - CAN_LO) + 0.1
    B.box("slate", (cx, -(HD + (dep + 0.15) / 2 - 0.05), (CAN_HI + CAN_LO) / 2 + 0.05), (ln + 0.3, sl, 0.07), rotm=Matrix.Rotation(ang, 3, "X"), ref=2.4)
    B.box("timber", (cx, -(HD + dep + 0.08), CAN_LO - 0.06), (ln + 0.2, 0.12, 0.14), bevel=0.01, orient="long", ends=True, ref=0.7)
    B.box("timber", (cx, -(HD + 0.06), CAN_HI - 0.12), (ln, 0.1, 0.16), bevel=0.01, orient="long", ends=True, ref=0.7)
    for x in np.linspace(xa + 0.25, xb - 0.25, 5):
        py = -(HD + PLAT_W - 0.1)
        B.box("timber", (x, py, (PLAT_Z + CAN_LO - 0.06) / 2), (0.15, 0.15, CAN_LO - 0.06 - PLAT_Z), bevel=0.01, orient="long", ends=True, ref=0.5)
        for dx in (-0.55, 0.55):                                                                                            # braces from post to beam
            B.beam((x, py, CAN_LO - 0.55), (x + dx, py, CAN_LO - 0.06), 0.07, 0.08, bevel=0.005, tile="timber")


def crane(B):
    """A timber jib crane with an iron hook on the front end of the platform: a mast on the deck, a slanted jib out over the front, a brace, a chain."""
    mx, my = PLAT_X0 + 0.25, -(HD + 1.6)
    B.box("timber", (mx, my, PLAT_Z + 0.07), (0.7, 0.7, 0.14), bevel=0.01, ref=0.5)
    B.box("timber", (mx, my, PLAT_Z + 1.65), (0.18, 0.18, 3.3), bevel=0.012, orient="long", ends=True, ref=0.8)
    tip = Vector((mx - 0.9, my - 0.15, 3.55))
    B.beam(Vector((mx, my, PLAT_Z + 0.9)), tip, 0.13, 0.15, tile="timber", bevel=0.008)
    B.beam(Vector((mx, my, PLAT_Z + 2.95)), Vector((mx - 0.6, my - 0.1, 3.0)), 0.08, 0.09, tile="timber", bevel=0.005)
    B.box("sw1", (tip.x, tip.y, tip.z - 0.02), (0.1, 0.1, 0.1))                                                             # a pulley wheel at the tip
    chain_len = tip.z - 1.35
    B.box("sw1", (tip.x, tip.y, tip.z - 0.1 - chain_len / 2), (0.025, 0.025, chain_len))
    C.sphere(B, "iron", (tip.x, tip.y, 1.3), (0.06, 0.05, 0.09), seg=8, rings=4, ref=0.3)                                    # the hook: a bead and a bend
    B.box("iron", (tip.x, tip.y, 1.22), (0.035, 0.1, 0.035))
    B.box("iron", (tip.x, tip.y + 0.05, 1.17), (0.035, 0.035, 0.14))


def tower(B):
    """A round brick water tower with a cone slate roof, tucked against the back end of the right side: stone bands, a narrow window, a small
    door at the foot, an iron band under the eave."""
    cx, cy = TW_X, TW_Y
    segs = 6
    for k in range(segs):
        z0, z1 = TW_H * k / segs, TW_H * (k + 1) / segs
        C.frustum(B, "brick", (cx, cy, z0), (cx, cy, z1), TW_R, TW_R, n=20, caps=(False, False), ref=(1.6, 1.2), rot=0.05 * k)
    for z in (0.9, 3.4, TW_H - 0.12):
        C.frustum(B, "stone", (cx, cy, z), (cx, cy, z + 0.14), TW_R + 0.07, TW_R + 0.07, n=20, caps=(False, True), ref=(1.2, 0.2))
    for a_deg, zc in ((100, 2.2), (200, 4.3), (320, 4.3)):                                                                 # narrow slit windows
        a = math.radians(a_deg)
        rot = Matrix.Rotation(a, 3, "Z")
        px, py = cx + math.cos(a) * (TW_R + 0.01), cy + math.sin(a) * (TW_R + 0.01)
        B.box("sw0", (px, py, zc), (0.05, 0.22, 0.7), rotm=rot)
        B.box("stone", (px, py, zc - 0.4), (0.1, 0.34, 0.07), rotm=rot, bevel=0.006, ref=0.3)
    B.box("wood", (cx + TW_R * math.cos(math.radians(250)), cy + TW_R * math.sin(math.radians(250)), 0.85), (0.1, 0.7, 1.5), rotm=Matrix.Rotation(math.radians(250), 3, "Z"), ref=0.6)
    # the cone: a few frusta of slate to a point, with a lip that overhangs the wall at 45 degrees or less
    zr0 = TW_H + 0.14
    rings = [(zr0 - 0.12, TW_R + 0.16), (zr0, TW_R + 0.16), (TW_TOP - 0.18, 0.1), (TW_TOP, 0.0)]
    for (za, ra), (zb, rb) in zip(rings, rings[1:]):
        C.frustum(B, "slate", (cx, cy, za), (cx, cy, zb), ra, max(rb, 0.001), n=20, caps=(False, za < zr0 - 0.1), ref=(2.0, 1.4), smooth=False)
    C.frustum(B, "sw1", (cx, cy, TW_TOP - 0.02), (cx, cy, TW_TOP + 0.28), 0.03, 0.01, n=6, caps=(False, True))
    C.sphere(B, "sw1", (cx, cy, TW_TOP + 0.1), (0.07, 0.07, 0.07), seg=6, rings=3, ref=0.2)


def rails(B):
    """A pair of iron rails on timber sleepers running straight out of the front opening to the edge of the plot, kept 5 cm or more above the ground."""
    x0, x1 = -HW + 0.4, -HW - 1.0
    n = 4
    for k in range(n):
        x = x0 - (k + 0.4) * (x0 - x1) / n * 0.99
        B.box("timber", (x + 0.02, 0, 0.07), (0.2, GAUGE + 0.55, 0.1), bevel=0.01, ref=0.5, jitter=0.004)
    for sd in (-1, 1):
        B.box("iron", ((x0 + x1) / 2, sd * GAUGE / 2, 0.17), (abs(x0 - x1), 0.09, 0.1), bevel=0.012, orient="long", ref=0.5)
        B.box("iron", ((x0 + x1) / 2, sd * GAUGE / 2, 0.215), (abs(x0 - x1), 0.05, 0.03), ref=0.3)
    B.box("deck", (-HW - 0.12, 0, 0.04), (0.5, 1.9, 0.08), ref=0.5)                                                          # the doorstep, planks


def ground(B):
    C.ground_patch(B, "ground", (0.6, -1.2), HW + 2.3, HD + 3.4, n=44, z=0.02, jitter=0.06)


def build():
    B = C.Builder()
    ground(B)
    walls(B)
    front_opening(B)
    back_doors(B)
    roof(B)
    platform(B)
    crane(B)
    tower(B)
    rails(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("brick", "slate", "timber", "planks", "ground")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["brick"]:
        damp = (1 - bh._sm(0.1, 1.0, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["brick"], 0.8 * damp + 0.2 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
    elif kd == K["slate"]:
        if n.z > 0.2 and n.y > 0.2:                                                          # moss on the north slope
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["slate"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["deck"]:
        rgb = to_dark(rgb, DK["planks"], 0.3 * bh.vnoise3(p, 0.4))
        if p.y < -HD and n.z > 0.5:                                                          # boards worn paler along the doors
            worn = max(0.0, 1 - abs(p.y + HD + 0.5) / 0.75) * (max(0.0, 1 - abs(p.x + 1.5) / 1.1) + max(0.0, 1 - abs(p.x - 1.2) / 1.1))
            rgb = tuple(min(1.0, c * (1 + 0.28 * min(1.0, worn))) for c in rgb)
    elif kd == K["wood"] or kd == K["timber"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.5)
    elif kd == K["ground"]:
        rgb = to_dark(rgb, DK["ground"], 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, 0)), 0.5))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "rail-depot-brick.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "brick": lambda h, w: np.clip(0.88 * C.tex_brick(h, w, PAL["brick"], course=22, brick=62, seed=1213), 0, 1),
        "slate": lambda h, w: np.clip(0.8 * C.tex_slate(h, w, PAL["slate"], rows=14), 0, 1),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["door"]["base"]) * 0.9),
        "deck": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["planks"]["base"]) * 1.0, rot=1),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, np.array((0.36, 0.34, 0.30))),
        "ridge": lambda h, w: C.swatch_cell("tile", h, w, np.array(PAL["ridge"]["base"]) * 0.85),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, np.array(IRON["base"])),
        "ground": lambda h, w: C.tex_grass(h, w, PAL["ground"]),
        "timber": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["timber"]["base"]) * 0.9),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[])
    print("DEPOT_TRIANGLES", tris)
    print("DEPOT_BYTES", os.path.getsize(out))
    print("DEPOT_OUT", out)


if __name__ == "__main__":
    main()
