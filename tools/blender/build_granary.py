"""The Granary (building id "granary", model id "granary-staddle"), built to its look sheet and spec:
docs/art/sheets/granary.png and granary.md.

    blender --background --python tools/blender/build_granary.py -- [--out PATH]

A long one-storey store of vertical weathered oak boards on a timber sill, 4.4 m across the gables and 8.0 m long, raised
about knee high on mushroom staddle stones (one about every 1.2 m along each long side, plus one under the middle of each
gable) with daylight under the floor. Plank door centred on the front gable at floor level, a short wooden ladder up to it
from the ground. A slatted vent in the middle of each long side and one near the peak of the back gable. No chimney.
Steep golden thatch at 48 degrees, a plain smooth ridge, straw cutout cards on the eaves like the house and the farm, the
barge boards crossing at each gable peak and sticking up a hand's width.

The sheet's slips are fixed as the spec says: the sill is set on top of the stones with the door at floor level and the
ladder reaching from the ground to the sill, and the thatch is one thickness all round.

Built like the farm: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door
gable is the front (glTF +z). Centred on its footprint: `walls` is [gable width, length] = [4.4, 8.0], the built hall's.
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

bh.rng.seed(79)
rng = bh.rng

# ---- the store: 8.0 m long, 4.4 m across the gables, on staddle stones
bh.W, bh.D = 8.0, 4.4
bh.HW, bh.HD = bh.W / 2, bh.D / 2
bh.WALL_Z0 = 0.80                 # boards start on the sill
bh.WALL_H = 3.05
bh.PITCH = 1.11                   # 48 degrees
bh.EAVE = 0.5
bh.GABLE = 0.35
bh.ROOF_HW = bh.HD + bh.EAVE
bh.ZE = bh.WALL_H - bh.EAVE * bh.PITCH
bh.ZA = bh.ZE + bh.ROOF_HW * bh.PITCH
bh.XL = bh.HW + bh.GABLE
W, D, HW, HD = bh.W, bh.D, bh.HW, bh.HD
Z0, ZH, PITCH, ZA, ZE, XL = bh.WALL_Z0, bh.WALL_H, bh.PITCH, bh.ZA, bh.ZE, bh.XL
STONE_TOP = 0.50                  # the staddle stones' flat tops
DECK = 0.12
SILL_TOP = 0.80
CROWN = 0.022

TILES = {
    "planks": (0, 256, 256, 512),
    "wood": (256, 256, 512, 512),
    "thatch": (0, 0, 256, 256),
    "stone": (256, 128, 512, 256),
    "ground": (256, 40, 512, 128),
}
PAL = C.palette("granary")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark: vents, door recess
    (0.15, 0.15, 0.17),      # 1 iron: hinge straps
]
# the straw cards and the thatch use the palette's straw colours: old (dark), golden (base) and bleached (light) strands
bh.THATCH_DARK = np.array(PAL["thatch"]["dark"])
bh.THATCH_LIGHT = np.array(PAL["thatch"]["base"])
bh.THATCH_BLEACH = np.array(PAL["thatch"]["light"])


# ------------------------------------------------------------------ the stones and the floor
def staddle(B, x, y, jitter=0.03):
    """A mushroom staddle stone: a stem narrowing up, then a broad flat cap, the cap's top level with the sill's underside."""
    x += rng.uniform(-jitter, jitter)
    y += rng.uniform(-jitter, jitter)
    h = STONE_TOP
    r = rng.uniform(0.95, 1.05)
    C.frustum(B, "stone", (x, y, 0.0), (x, y, h * 0.58), 0.22 * r, 0.15 * r, n=9, ref=(0.4, 0.4), smooth=False, rot=rng.uniform(0, 1))
    C.frustum(B, "stone", (x, y, h * 0.58), (x, y, h * 0.84), 0.15 * r, 0.33 * r, n=9, ref=(0.4, 0.4), smooth=False, rot=rng.uniform(0, 1))
    C.frustum(B, "stone", (x, y, h * 0.84), (x, y, h), 0.33 * r, 0.30 * r, n=9, ref=(0.4, 0.4), smooth=False, rot=rng.uniform(0, 1))


def stones(B):
    n = 7
    for sy in (-1, 1):
        for i in range(n):
            staddle(B, -3.6 + i * 7.2 / (n - 1), sy * (HD - 0.28))
    for sx in (-1, 1):
        staddle(B, sx * (HW - 0.3), 0.0)


def floor(B):
    """The floor deck on the stones, joists showing under it, and the timber sill all round it."""
    B.box("wood", (0, 0, STONE_TOP + DECK / 2), (W + 0.1, D + 0.1, DECK), bevel=0.012, edges="long", ref=(2.0, 2.0))
    for x in np.linspace(-HW + 0.3, HW - 0.3, 7):
        B.box("wood", (x, 0, STONE_TOP - 0.07), (0.14, D - 0.3, 0.14), bevel=0.01, orient="long", ends=True)
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD - 0.02), (STONE_TOP + DECK + SILL_TOP) / 2), (W + 0.3, 0.2, SILL_TOP - STONE_TOP - DECK), bevel=0.012, orient="long", ends=True, ref=(2.0, 0.5))
    for sx in (-1, 1):
        B.box("wood", (sx * (HW - 0.02), 0, (STONE_TOP + DECK + SILL_TOP) / 2), (0.2, D + 0.3, SILL_TOP - STONE_TOP - DECK), bevel=0.012, orient="long", ends=True, ref=(2.0, 0.5))


# ------------------------------------------------------------------ walls
def walls(B):
    # the two gables: vertical boards to the peak
    for sx in (-1, 1):
        x = sx * HW
        C.plank_wall(B, "planks", (x, -HD, 0), (x, HD, 0), 15, lambda u: ZH + (HD - abs(-HD + 2 * HD * u)) * PITCH, (sx, 0, 0), z0=Z0, crown=CROWN)
    n = int(W / 0.30)
    C.plank_wall(B, "planks", (-HW, HD, 0), (HW, HD, 0), n, lambda u: ZH, (0, 1, 0), z0=Z0, crown=CROWN)
    C.plank_wall(B, "planks", (HW, -HD, 0), (-HW, -HD, 0), n, lambda u: ZH, (0, -1, 0), z0=Z0, crown=CROWN)
    # corner posts to the eaves
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * HW, sy * HD, (Z0 + ZH + 0.06) / 2), (0.2, 0.2, ZH - Z0 + 0.06), bevel=0.02, orient="long", ends=True, ref=1.0)
    # one rail round the building at about waist height, and the eaves plate
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD + 0.045), 1.5), (W + 0.4, 0.08, 0.13), bevel=0.012, orient="long", ends=True)
        B.box("wood", (0, sy * (HD + 0.045), ZH - 0.1), (W + 0.4, 0.08, 0.14), bevel=0.012, orient="long", ends=True)
    for sx in (-1, 1):
        B.box("wood", (sx * (HW + 0.045), 0, 1.5), (0.08, D + 0.4, 0.13), bevel=0.012, orient="long", ends=True)


def door(B):
    """A plank door centred on the front (-X) gable at floor level, in a squared frame, with iron strap hinges."""
    x = -HW - CROWN - 0.03
    B.box("sw0", (-HW - 0.005, 0, Z0 + 0.95), (0.04, 1.0, 1.9))
    for i in range(4):
        y = -0.3375 + i * 0.225
        B.box("wood", (x, y, Z0 + 0.92), (0.06, 0.215, 1.82), bevel=0.01, orient="long", ref=1.0)
    for z in (0.4, 1.4):
        B.box("sw1", (x - 0.04, 0, Z0 + z), (0.02, 0.86, 0.08))
    B.box("sw1", (x - 0.05, 0.33, Z0 + 0.95), (0.03, 0.05, 0.16))
    for sy in (-1, 1):
        B.box("wood", (x + 0.01, sy * 0.55, Z0 + 1.0), (0.13, 0.15, 2.0), bevel=0.015, orient="long", ends=True)
    B.box("wood", (x + 0.01, 0, Z0 + 2.0), (0.13, 1.3, 0.16), bevel=0.015, orient="long", ends=True)


def ladder(B):
    """A short wooden ladder from the ground up to the door's sill, leaning on the sill."""
    top = Vector((-HW - 0.2, 0.0, SILL_TOP + 0.12))
    foot = Vector((-HW - 1.15, 0.0, 0.0))
    for sy in (-1, 1):
        B.beam(foot + Vector((0, sy * 0.3, 0)), top + Vector((0, sy * 0.3, 0)), 0.05, 0.07, bevel=0.006)
    n = 4
    for i in range(n):
        t = (i + 0.7) / (n + 0.4)
        p = foot.lerp(top, t)
        B.box("wood", (p.x, 0, p.z), (0.05, 0.62, 0.05), bevel=0.006, orient="long", ref=0.5)


def vent(B, p, normal, turn, w=0.5, h=0.6):
    """A small slatted vent: a dark opening, angled slats across it, and a timber frame. `normal` is the way it faces."""
    rot = Matrix.Rotation(math.radians(turn), 3, "Z")
    c = Vector(p)
    B.box("sw0", c + Vector(normal) * 0.0, (0.04, w, h) if abs(normal[0]) > 0.5 else (w, 0.04, h), rotm=None)
    n_v = Vector(normal)
    side = Vector((-n_v.y, n_v.x, 0))
    sh, sw = (0.06, 0.07)
    for sgn in (-1, 1):
        B.box("wood", c + n_v * 0.05 + side * sgn * (w / 2 + 0.03), (0.08, 0.08, h + 0.12) if abs(normal[0]) > 0.5 else (0.08, 0.08, h + 0.12), bevel=0.008, orient="long", ref=0.5)
    for sz in (-1, 1):
        B.box("wood", c + n_v * 0.05 + Vector((0, 0, sz * (h / 2 + 0.03))), (0.08, w + 0.14, 0.08) if abs(normal[0]) > 0.5 else (w + 0.14, 0.08, 0.08), bevel=0.008, orient="long", ref=0.5)
    for i in range(5):
        z = (i - 2) * h / 5.2
        B.box("wood", c + n_v * 0.045 + Vector((0, 0, z)), (0.07, w, 0.05) if abs(normal[0]) > 0.5 else (w, 0.07, 0.05), rotm=None, ref=0.3)


def vents(B):
    for sy in (-1, 1):
        vent(B, (0, sy * (HD + CROWN + 0.02), 1.95), (0, sy, 0), 0)
    vent(B, (HW + CROWN + 0.02, 0, 4.25), (1, 0, 0), 0, w=0.46, h=0.5)


def barge_boards(B):
    """Barge boards up the edge of each gable, crossing at the peak and sticking up past the ridge."""
    for sx in (-1, 1):
        x = sx * (XL + 0.05)
        for s in (-1, 1):
            n_out = Vector((0, s * PITCH, 1)).normalized()
            d = Vector((0, -s, PITCH)).normalized()
            e = Vector((x, s * bh.ROOF_HW, ZE)) + n_out * 0.3 - d * 0.1
            apex = Vector((x, 0.0, ZA)) + Vector((0, 0, 0.3 * math.sqrt(1 + PITCH ** 2)))
            tip = apex + d * 0.45
            B.beam(e, tip, 0.07, 0.15, bevel=0.01)


# ------------------------------------------------------------------ ground
def ground(B):
    """A patch of grass round the store, with a ragged edge and tufts."""
    x0, x1, y0, y1 = -HW - 2.8, HW + 2.2, -HD - 2.2, HD + 2.2
    step = 1.9
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    u0, v0, u1, v1 = bh.tile_uv_rect("ground")
    ref = 2.4
    for i in range(nx):
        for j in range(ny):
            xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            ya, yb = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny

            def at(x, y):
                edge = x in (x0, x1) or y in (y0, y1)
                k = rng.uniform(0.0, 0.6) if edge else 0.0
                return Vector((x - math.copysign(k, x - (x0 + x1) / 2) * (x in (x0, x1)), y - math.copysign(k, y - (y0 + y1) / 2) * (y in (y0, y1)), 0.015))
            f = B.quad([B.bm.verts.new(at(xa, ya)), B.bm.verts.new(at(xb, ya)), B.bm.verts.new(at(xb, yb)), B.bm.verts.new(at(xa, yb))], (0, 0, 1))
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, (yb - ya) / ref * 3)
            ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
            for l in f.loops:
                l[B.uv].uv = (u0 + (ou + min(fw, (l.vert.co.x - xa) / ref)) * (u1 - u0), v0 + (ov + min(fh, (l.vert.co.y - ya) / ref * 3)) * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]
    for _ in range(40):                                                     # tufts of tall grass at the foot of the stones
        tx, ty = rng.uniform(x0 + 0.6, x1 - 0.6), rng.uniform(y0 + 0.6, y1 - 0.6)
        if abs(tx) < HW + 0.3 and abs(ty) < HD + 0.2 and rng.random() < 0.7:
            continue
        for k in range(5):
            a = rng.uniform(0, 2 * math.pi)
            lean = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.05, 0.18)
            hgt = rng.uniform(0.2, 0.4)
            base = Vector((tx + rng.uniform(-0.06, 0.06), ty + rng.uniform(-0.06, 0.06), 0.012))
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.02
            f = B.quad([B.bm.verts.new(base - side), B.bm.verts.new(base + side), B.bm.verts.new(base + lean + Vector((0, 0, hgt)))], lean + Vector((0, 0, 0.5)))
            for l in f.loops:
                l[B.uv].uv = (u0 + rng.random() * 0.3 * (u1 - u0), v0 + rng.random() * 0.3 * (v1 - v0))
            f[B.kind] = bh.KIND["ground"]


def build():
    B = C.Builder()
    ground(B)
    stones(B)
    floor(B)
    walls(B)
    door(B)
    ladder(B)
    vents(B)
    barge_boards(B)
    bh.GAP = None
    bh.thatch(B)
    return B


# ------------------------------------------------------------------ weathering
DK_PLANK, DK_STONE, DK_THATCH = C.ratio(PAL["timber"]), C.ratio(PAL["staddle"]), C.ratio(PAL["thatch"])


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["planks"]:                                   # boards: rising damp at the foot, patchy darker boards
        wd = (1 - bh._sm(0.8, 1.7, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK_PLANK, 0.9 * wd + 0.5 * (1 - bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z * 0.6)), 0.5)))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK_PLANK, 0.25 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.4, 1.1, p.z)))
    elif kd == K["stone"]:                                  # damp and moss at the foot of the stones
        m = max(0.0, bh.vnoise3(p, 0.2) * 1.4 - 0.3) * (1 - bh._sm(0.05, 0.4, p.z))
        rgb = to_dark(rgb, DK_STONE, 0.7 * m + 0.25 * bh.vnoise3(p, 0.3))
        rgb = (rgb[0] * (1 - 0.25 * m), rgb[1] * (1 + 0.03 * m), rgb[2] * (1 - 0.4 * m))
    elif kd in (K["thatch"], 7):
        if n.z < -0.2:
            rgb = to_dark(rgb, DK_THATCH, 1.0)
        elif n.y > 0.3 and n.z > 0.2 and kd == K["thatch"]:                       # the north (modelled +y) slope: a little moss and age
            m = max(0.0, bh.vnoise3(p, 0.8) * 1.5 - 0.7) * 0.6
            rgb = (rgb[0] * (1 - 0.2 * m), rgb[1] * (1 - 0.02 * m), rgb[2] * (1 - 0.35 * m))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "granary-staddle.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "planks": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"], rot=1),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "thatch": lambda h, w: C.swatch_cell("thatch", h, w, PAL["thatch"]["base"]),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["staddle"]["base"]),
        "ground": lambda h, w: C.tex_grass(h, w, PAL["ground"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, straw=True)
    print("GRANARY_TRIANGLES", tris)
    print("GRANARY_BYTES", os.path.getsize(out))
    print("GRANARY_OUT", out)


if __name__ == "__main__":
    main()
