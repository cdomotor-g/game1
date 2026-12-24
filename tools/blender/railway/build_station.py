"""The passenger station (look sheet docs/art/sheets/station.png and .md, brief tools/blender/briefs/railway-1.md).

    blender --background --python tools/blender/railway/build_station.py -- [--out PATH] [--print]

A small one-storey booking hall of the depot's red brick, 3.6 m wide and 8 m deep, 2.8 m to the eaves, the ridge running front to back under dark
slate at 38 degrees with red ridge tiles and bare timber bargeboards. Front gable (towards the town): one round-arched opening with a pair of plank
doors, the clock high above, a blank plank name board between them. Back gable: one round-arched window, the chimney above it. Along the platform
side a timber platform (8 x 1.6 x 0.6) under a slate lean-to canopy on four timber posts with curved brackets and iron collars, a plank door in the
middle of the wall and a round-arched window either side, a bench, two trunks, a lantern at each end of the canopy. The other long wall: three
round-arched windows, evenly spaced, no door. One mesh `station`... named `body`; empties `smoke_point`, `light_front`, `light_back`, `name`.

THE PLATFORM IS ON THE LEFT, seen from the front, the other way round from the sheet: `PLATFORM_SIDE = -1` (Blender -X); +1 gives the sheet's.
Metres, Z = 0 on the ground, front towards Blender -Y (glTF +Z). Origin: the middle of the hall, on the ground. The hall is modelled with the ridge
along X and the front gable on -X (like the rail depot), then turned by bh.gable_front() so that gable is the front.
`--print` also makes the station's STL (print/station.stl) with print_solid.py --scenery.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rail_kit as K  # noqa: E402
from rail_kit import C, bh  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from brick_kit import Walls  # noqa: E402

bh.rng.seed(2514)
rng = bh.rng

PLATFORM_SIDE = -1                  # -1: the platform on the viewer's LEFT (Blender -X), the game's side; +1: the sheet's, on the right
PS = -PLATFORM_SIDE                 # in the hall's own frame (ridge along X, front gable on -X, turned +90 deg about Z at the end): +1 is the +Y side

L, D = 8.0, 3.6
HW, HD = L / 2, D / 2
ZH = 2.8                            # the eaves: to the top of the walls
PITCH = 0.781                       # 38 degrees
ST = 0.07
EAVE_FAR, EAVE_PLAT, GABLE = 0.15, 0.05, 0.3
ZA = ZH + HD * PITCH                # the underside of the slate at the ridge
PLAT_W, PLAT_Z = 1.6, 0.6           # the platform: its depth from the wall, the height of its deck
CAN_HI, CAN_LO = 2.75, 2.15         # the canopy's high edge on the wall, and its low edge on the posts
XR = HW + GABLE
GAUGE_X = None
W = Walls(HW, HD)

TILES = {
    "brick": (0, 256, 256, 512), "slate": (256, 256, 512, 512), "wood": (0, 128, 128, 256), "deck": (128, 128, 256, 256),
    "stone": (256, 128, 384, 256), "ridge": (384, 128, 512, 256), "iron": (0, 0, 128, 128), "ground": (128, 0, 256, 128),
    "timber": (256, 40, 384, 128),
}
PAL = C.palette("station")
IRON = C.palette("steelworks")["iron"]
SWATCHES = [
    (0.030, 0.030, 0.034),      # 0 dark: glass, a dark mouth
    IRON["dark"],               # 1 black iron: straps, hinges, hands
    K.srgb("#efe3c6"),          # 2 the clock's face
    K.srgb("#ffd36a"),          # 3 the lanterns' glass, warm and bright
]
OUT = os.path.join(K.STAGED, "station.glb")
DK = {k: C.ratio(PAL[k]) for k in ("brick", "slate", "timber", "planks", "ground")}


def put(B, ax, s, u, tile, n, a, th, hh, zz, du=0.0, **kw):
    return W.put(B, ax, s, u, tile, n, a, th, hh, zz, du=du, **kw)


def peak(y):
    return ZH + (HD - abs(y)) * PITCH


# ------------------------------------------------------------------ the hall
def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "brick", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0.0, ZH, (0, sy, 0), ref=1.6, du=1.3, dv=1.4)
    for sx in (-1, 1):
        C.panel_wall(B, "brick", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0.0, ZH + 0.001, (sx, 0, 0), ref=1.6, du=1.3, dv=1.4)
        C.panel_wall(B, "brick", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=1.6, du=HD / 2, top_fn=lambda u: peak(-HD + 2 * HD * u))
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("brick", (sx * (HW + 0.02), sy * (HD + 0.02), ZH / 2), (0.3, 0.3, ZH), bevel=0.014, edges="vtop", ref=(0.6, 0.6), jitter=0.005)
    B.box("stone", (0, 0, 0.1), (L + 0.1, D + 0.1, 0.2), bevel=0.01, edges="vtop", ref=(1.0, 0.3))          # a low plinth: the walls stand on stone
    for sx in (-1, 1):
        B.box("brick", (sx * (HW + 0.045), 0, ZH - 0.1), (0.1, D + 0.05, 0.14), bevel=0.01, ref=(1.0, 0.3))      # a course under the eaves, on the gables
    # the platform wall (hall frame: PS side): a plank door in the middle, a round-arched window either side
    for u in (-1.6, 1.6):
        W.arched_window(B, "y", PS, u, 1.7, 0.7, 1.3)
    rect_h, R = 1.25, 0.55
    W.plank_door(B, "y", PS, 0.0, PLAT_Z, 2 * R, rect_h, tile="wood")
    W.arch_ring(B, "y", PS, 0.0, PLAT_Z + rect_h, R + 0.04, 0.2, "brick", n=11, depth=0.14, out=0.055, a0=0.0, a1=math.pi)
    for sd in (-1, 1):
        put(B, "y", PS, 0.0, "brick", 0.055, 0.2, 0.14, rect_h, PLAT_Z + rect_h / 2, du=sd * (R + 0.04 + 0.1))
    # the other long wall: three round-arched windows, evenly spaced, no door
    for k in range(3):
        W.arched_window(B, "y", -PS, L * (k + 0.5) / 3 - HW, 1.5, 0.75, 1.5)
    # the back gable: one round-arched window, the chimney above it
    W.arched_window(B, "x", 1, 0.0, 1.6, 0.8, 1.6)


def front(B):
    """The front gable: one round-arched opening with a pair of plank doors, the clock high above, a blank plank name board between them."""
    R, rect_h = 0.7, 1.9
    W.plank_door(B, "x", -1, 0.0, 0.0, 2 * R, rect_h, tile="wood")
    W.arch_ring(B, "x", -1, 0.0, rect_h, R + 0.04, 0.24, "brick", n=11, depth=0.14, out=0.055, a0=0.0, a1=math.pi)
    for sd in (-1, 1):
        put(B, "x", -1, 0.0, "brick", 0.055, 0.24, 0.14, rect_h, rect_h / 2, du=sd * (R + 0.04 + 0.12))
    B.box("stone", (-HW - 0.2, 0, 0.06), (0.4, 2 * R + 0.6, 0.12), bevel=0.012, edges="vtop", ref=(1.0, 1.0))        # the step
    # the name board: blank planks on two timber cleats, left for the game to write on
    zc, bw, bh_ = 3.12, 1.7, 0.32
    for k in range(5):
        put(B, "x", -1, 0.0, "wood", 0.04, bw / 5 - 0.006, 0.05, bh_, zc, du=(k - 2) * bw / 5, bevel=0.004, ref=0.6)
    for dz in (-0.12, 0.12):
        put(B, "x", -1, 0.0, "timber", 0.075, bw + 0.08, 0.035, 0.04, zc + dz, bevel=0.004, ref=0.6)
    for sd in (-1, 1):
        put(B, "x", -1, 0.0, "timber", 0.065, 0.06, 0.05, bh_ + 0.08, zc, du=sd * (bw / 2 + 0.03), bevel=0.004, ref=0.5)
    # the clock: a round face in an iron rim, hands, twelve ticks
    cz, cr = 3.68, 0.27
    px = -(HW + 0.0)
    C.frustum(B, "iron", (px - 0.0, 0, cz), (px - 0.07, 0, cz), cr + 0.045, cr + 0.045, n=24, caps=(False, True), ref=0.4)
    C.frustum(B, "sw2", (px - 0.065, 0, cz), (px - 0.08, 0, cz), cr, cr, n=24, caps=(False, True))
    for k in range(12):
        a = 2 * math.pi * k / 12
        r0, r1 = cr * (0.78 if k % 3 else 0.7), cr * 0.93
        B.box("sw1", (px - 0.09, math.sin(a) * (r0 + r1) / 2, cz + math.cos(a) * (r0 + r1) / 2), (0.01, 0.02, r1 - r0), rotm=Matrix.Rotation(-a, 3, "X"))
    B.box("sw1", (px - 0.095, 0.0, cz + 0.07), (0.01, 0.026, 0.16))
    B.box("sw1", (px - 0.095, -0.07, cz + 0.0), (0.01, 0.16, 0.026), rotm=Matrix.Rotation(math.radians(-25), 3, "X"))


def chimney(B):
    """One brick chimney on the back gable above its window: corbelled out of the wall, through the ridge, with a cap and a pot."""
    cx = HW - 0.05
    z0, z1 = 2.7, 5.3
    B.box("brick", (cx + 0.1, 0, z0 + 0.06), (0.62, 0.92, 0.12), bevel=0.01, ref=(0.6, 0.3))
    B.box("brick", (cx + 0.08, 0, (z0 + z1) / 2), (0.5, 0.78, z1 - z0), bevel=0.012, edges="vtop", ref=(0.6, 0.6), jitter=0.004)
    B.box("brick", (cx + 0.08, 0, z1 + 0.05), (0.6, 0.88, 0.1), bevel=0.01, ref=(0.6, 0.2))
    C.frustum(B, "iron", (cx + 0.08, 0, z1 + 0.1), (cx + 0.08, 0, z1 + 0.32), 0.17, 0.14, n=10, caps=(False, False), ref=0.3)
    C.frustum(B, "sw0", (cx + 0.08, 0, z1 + 0.315), (cx + 0.08, 0, z1 + 0.325), 0.12, 0.12, n=10, caps=(False, True))


def roof(B):
    hw = {1: HD + EAVE_PLAT, -1: HD + EAVE_FAR}
    hw = {PS: HD + EAVE_PLAT, -PS: HD + EAVE_FAR}
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, -XR, XR, hw[s], ZA - hw[s] * PITCH, PITCH, ST, 2.4, row=1.0 / 14, under="wood", du=1.3, dv=1.7)
    zr = ZA + ST * math.sqrt(1 + PITCH ** 2)
    n = 20
    for k in range(n):                                                                        # a row of rounded red ridge tiles
        x = -XR + (k + 0.5) * 2 * XR / n
        C.sphere(B, "ridge", (x, 0, zr + 0.08), (XR / n * 1.05, 0.2, 0.15), seg=8, rings=4, smooth=True, ref=0.4)
    for sx in (-1, 1):                                                                        # bare timber bargeboards on each gable
        x = sx * (XR + 0.02)
        for s in (-1, 1):
            ze = ZA - hw[s] * PITCH
            B.beam((x, s * (hw[s] + 0.06), ze - 0.1 - 0.06 * PITCH), (x, 0.0, zr + 0.05), 0.06, 0.2, bevel=0.01, tile="timber")
    for s in (-1, 1):
        B.box("timber", (0, s * (hw[s] + 0.03), ZA - hw[s] * PITCH - 0.07), (2 * XR + 0.08, 0.12, 0.12), bevel=0.01, orient="long", ref=0.8)


# ------------------------------------------------------------------ the platform, canopy and what stands on it
def platform(B):
    sgn = PS
    y0, y1 = sgn * HD, sgn * (HD + PLAT_W)
    xa, xb = -HW, HW
    cx, ln = (xa + xb) / 2, xb - xa
    B.box("timber", (cx, y1 - sgn * 0.06, PLAT_Z - 0.17), (ln, 0.1, 0.34), bevel=0.01, orient="long", ref=0.8)             # the front skirt board
    B.box("timber", (cx, (y0 + y1) / 2, PLAT_Z - 0.2), (ln - 0.2, 0.1, 0.12), bevel=0.01, orient="long", ref=0.8)
    for x in np.linspace(xa + 0.3, xb - 0.3, 9):                                                                              # joists, posts
        B.box("timber", (x, (y0 + y1) / 2, PLAT_Z - 0.12), (0.1, PLAT_W - 0.1, 0.1), bevel=0.008, ref=0.5)
        B.box("timber", (x, y1 - sgn * 0.12, 0.15), (0.14, 0.14, 0.3), bevel=0.008, ref=0.5)
    nb = round((PLAT_W - 0.08) / 0.2)
    for k in range(nb):
        y = y0 + sgn * (0.04 + (k + 0.5) * (PLAT_W - 0.08) / nb)
        B.box("deck", (cx, y, PLAT_Z - 0.03), (ln, (PLAT_W - 0.08) / nb - 0.012, 0.05), bevel=0.004, orient="long", ref=(1.6, 0.4), jitter=0.003)


def canopy(B):
    """A slate lean-to from the wall down to a beam on four timber posts, each with a pair of curved brackets and iron collars."""
    sgn = PS
    dep = PLAT_W - 0.1
    ang = math.atan2(CAN_HI - CAN_LO, dep + 0.05)
    sl = math.hypot(dep + 0.05, CAN_HI - CAN_LO) + 0.1
    B.box("slate", (0, sgn * (HD + (dep + 0.05) / 2 - 0.0), (CAN_HI + CAN_LO) / 2 + 0.05), (L + 0.3, sl, 0.07), rotm=Matrix.Rotation(-sgn * ang, 3, "X"), ref=2.4)
    B.box("timber", (0, sgn * (HD + dep + 0.03), CAN_LO - 0.06), (L + 0.2, 0.12, 0.14), bevel=0.01, orient="long", ends=True, ref=0.7)        # the beam on the posts
    B.box("timber", (0, sgn * (HD + 0.06), CAN_HI - 0.12), (L, 0.1, 0.16), bevel=0.01, orient="long", ends=True, ref=0.7)                  # the wall plate
    py = sgn * (HD + dep - 0.02)
    for x in (-3.3, -1.1, 1.1, 3.3):
        B.box("timber", (x, py, (PLAT_Z + CAN_LO - 0.06) / 2), (0.15, 0.15, CAN_LO - 0.06 - PLAT_Z), bevel=0.01, orient="long", ends=True, ref=0.5)
        for z in (PLAT_Z + 0.08, CAN_LO - 0.2):                                                                                              # iron collars
            B.box("iron", (x, py, z), (0.19, 0.19, 0.07), bevel=0.005, ref=0.3)
        for dx in (-1, 1):                                                                                                               # a curved bracket from post to beam each way
            C.curved_brace(B, (x, py, CAN_LO - 0.62), (x + dx * 0.55, py, CAN_LO - 0.13), (0, 0, -1), 0.07, depth=0.08, width=0.09, segs=4, tile="timber")


def things(B):
    sgn = PS
    yw = sgn * (HD + 0.33)
    B.box("timber", (0.0, yw, 0.6 + 0.45), (1.7, 0.42, 0.05), bevel=0.006, orient="long", ref=0.8)                      # the bench against the wall: seat, back, legs
    B.box("timber", (0.0, sgn * (HD + 0.14), 0.6 + 0.8), (1.7, 0.05, 0.34), bevel=0.006, orient="long", ref=0.8)
    for dx in (-0.78, 0.78):
        B.box("timber", (dx, yw, 0.6 + 0.22), (0.06, 0.36, 0.44), bevel=0.006, ref=0.4)
    for x, z, w, d, h in ((2.55, 0.6, 0.9, 0.52, 0.42), (2.5, 0.6 + 0.42, 0.7, 0.42, 0.34)):                        # two trunks, one on the other
        yt = sgn * (HD + 0.55)
        B.box("timber", (x, yt, z + h / 2), (w, d, h), bevel=0.012, edges="all", ref=0.6)
        for dx in (-0.3 * w, 0.3 * w):
            B.box("iron", (x + dx, yt, z + h / 2), (0.05, d + 0.03, h + 0.03), bevel=0.003, ref=0.2)
        B.box("iron", (x, yt - sgn * (d / 2 + 0.012), z + h * 0.6), (0.08, 0.02, 0.06))
    for x in (-3.65, 3.65):                                                                                                     # a hanging lantern at each end of the canopy
        yl = sgn * (HD + PLAT_W - 0.3)
        zt = CAN_LO - 0.14
        B.box("iron", (x, yl, zt - 0.1), (0.015, 0.015, 0.2), ref=0.1)
        B.box("iron", (x, yl, zt - 0.3), (0.2, 0.2, 0.03), bevel=0.003, ref=0.2)
        for dx in (-1, 1):
            for dy in (-1, 1):
                B.box("iron", (x + dx * 0.085, yl + dy * 0.085, zt - 0.47), (0.025, 0.025, 0.3), ref=0.15)
        B.box("sw3", (x, yl, zt - 0.47), (0.14, 0.14, 0.26))
        B.box("iron", (x, yl, zt - 0.64), (0.2, 0.2, 0.03), bevel=0.003, ref=0.2)
        C.frustum(B, "iron", (x, yl, zt - 0.28), (x, yl, zt - 0.2), 0.2, 0.04, n=4, caps=(False, True), rot=math.pi / 4, ref=0.2)


def ground(B):
    C.ground_patch(B, "ground", (0.0, sgn_c := PS * 0.8), 4.45, 3.2, n=44, z=0.02, jitter=0.04)


def build():
    B = K.new_piece()
    ground(B)
    walls(B)
    front(B)
    chimney(B)
    roof(B)
    platform(B)
    canopy(B)
    things(B)
    return B


# ------------------------------------------------------------------ weathering
def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    Kd = bh.KIND
    if kd == Kd["brick"]:
        damp = (1 - bh._sm(0.1, 1.0, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["brick"], 0.8 * damp + 0.2 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
    elif kd == Kd["slate"]:
        if n.z > 0.2 and n.y * (-PS) > 0.2:                                                  # moss on the north slope
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.08 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["slate"], 0.35 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == Kd["deck"]:
        rgb = to_dark(rgb, DK["planks"], 0.3 * bh.vnoise3(p, 0.4))
        if p.y * PS > HD and n.z > 0.5:                                                      # boards worn paler along the door
            worn = max(0.0, 1 - abs(p.y * PS - HD - 0.5) / 0.75) * max(0.0, 1 - abs(p.x) / 1.6)
            rgb = tuple(min(1.0, c * (1 + 0.28 * min(1.0, worn))) for c in rgb)
    elif kd == Kd["wood"] or kd == Kd["timber"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.5)
    elif kd == Kd["ground"]:
        rgb = to_dark(rgb, DK["ground"], 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, 0)), 0.5))
    return rgb


LOOK_K = {"brick": 0.84, "slate": 1.05, "timber": 0.9, "planks": 1.0}


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)                                                       # a 1024 px atlas
    arr = C.atlas({
        "brick": lambda h, w: np.clip(LOOK_K["brick"] * C.tex_brick(h, w, PAL["brick"], course=22, brick=62, seed=1214), 0, 1),
        "slate": lambda h, w: np.clip(LOOK_K["slate"] * C.tex_slate(h, w, PAL["slate"], rows=14), 0, 1),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["door"]["base"]) * 0.9),
        "deck": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["planks"]["base"]) * LOOK_K["planks"], rot=1),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, np.array((0.36, 0.34, 0.30))),
        "ridge": lambda h, w: C.swatch_cell("tile", h, w, np.array(PAL["ridge"]["base"]) * 0.85),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, np.array(IRON["base"])),
        "ground": lambda h, w: C.tex_grass(h, w, PAL["ground"]),
        "timber": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["timber"]["base"]) * LOOK_K["timber"]),
    })
    B = build()
    G = bh.gable_front()
    hall_pts = {                                                                      # the empties, in the hall's frame, then turned like the model
        "smoke_point": Vector((HW + 0.03, 0, 5.3 + 0.33)),
        "light_front": Vector((-3.65, PS * (HD + PLAT_W - 0.3), CAN_LO - 0.14 - 0.47)),
        "light_back": Vector((3.65, PS * (HD + PLAT_W - 0.3), CAN_LO - 0.14 - 0.47)),
        "name": Vector((-HW - 0.065, 0, 3.12)),
    }
    markers = [(n, tuple(G @ v)) for n, v in hall_pts.items()]

    class _Turn:
        """Weather in the hall's frame (the moss side, the worn boards), then turn every vertex so the -X gable is the front."""
    pieces = [("body", B, (0, 0, 0))]

    def turn(b):
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))

    def weather_turn(p, kd, n, rgb):
        return extra(p, kd, n, rgb)

    # export_pieces weathers each piece itself: weather first on the hall-frame mesh, then turn, via a wrapper around C.weather
    orig = C.weather

    def wt(b, ex=None, ground=0.25):
        orig(b, ex, ground=ground)
        turn(b)
    C.weather = wt
    tris = K.export_pieces(pieces, out, arr, extra, markers)
    C.weather = orig
    K.report("station", out, tris, pieces, markers)
    if "--print" in argv:
        import rail_print
        rail_print.station()


if __name__ == "__main__":
    main()
