"""Old Smoke (VEH-03), engine and tender, built to its look sheet and spec: docs/art/sheets/old-smoke.png and .md.

    blender --background --python tools/blender/vehicles/build_old_smoke.py -- [--out PATH]

An elderly small 2-2-2: per side, front to back, 1 small wheel (0.7 m), 1 big driver (1.3 m), 1 small wheel under the cab (0.7 m), then the tender's 2 (0.7 m).
Method: tools/blender/vehicles/README.md, tools/blender/briefs/vehicle-2-trains.md, shared parts in train_kit.py.
Grey riveted boiler with mismatched rust patches, a tall banded chimney, a small brass dome, a tall boxy riveted cab, one iron buffer and one timber.
About 9 m, chimney top 3.5 m (the tallest part). The steam leaks and the engineer are not in the model.
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train_kit as K  # noqa: E402
from train_kit import TIMBER, IRON, PAINT, BRASS, X, Y, Z, box, tube, beam, lathe, ycyl, zcyl, dome, band, chain, studs, guides, window_wall  # noqa: E402

rng = K.rng
AX = 1.62                                      # the boiler's axis height
BR = 0.56                                      # its radius
F_Y, D_Y, R_Y = 1.15, 3.55, 4.95               # small front wheel, the driver, the small wheel under the cab
RS, RD, RT = 0.35, 0.65, 0.35
CAB_Y0, CAB_Y1, CAB_HW = 4.2, 5.85, 0.95
T_Y0, T_Y1, T_HW = 5.95, 8.7, 0.95
T_WHEELS = [6.65, 7.95]

CFG = {
    "id": "old-smoke", "palette": "old-smoke", "length": 9.0, "chimney_top": 3.5,
    "desat": {"iron": 0.6},                      # the sheet's boiler is a cold grey; the measured iron is warmer
    "wheels": [("F1", F_Y, RS, "F", IRON), ("D1", D_Y, RD, "D", IRON), ("R1", R_Y, RS, "F", IRON),
               ("T1", T_WHEELS[0], RT, "T", IRON), ("T2", T_WHEELS[1], RT, "T", IRON)],
    "per_side": {"F": 1, "D": 1, "R": 1, "T": 2},
    "empties": {"hitch_front": (0, 0.32, 0.75), "hitch_back": (0, 9.0, 0.8), "seat": (-0.4, 5.1, 1.0), "cargo": (0, 7.3, 1.95),
                "smoke": (0, 1.45, 3.5), "light": (0, 0.78, AX + 0.36),
                "steam_L": (0.93, 1.5, 0.6), "steam_R": (-0.93, 1.5, 0.6), "whistle": (0, 3.4, AX + BR + 0.18),
                "eye": (-0.5, 5.15, 2.5), "lean": (-1.35, 4.95, 2.45), "backhead": (0, CAB_Y0 + 0.065, AX)},
    # what moves: cylinder place, the crank's throw, the connecting rod's length, how far out each rod runs (README, Named pieces)
    "motion": {"main": "D1", "coupled": ["D1"], "throw": 0.25, "len": 0.86, "cyl_x": 0.93, "cyl_z": 0.78, "cyl_back": 2.25, "gap": 0.04,
               "x_side": 0.88, "x_main": 0.91, "cross": (0.1, 0.2, 0.13), "rod_h": 0.09, "rod_r": 0.035, "tone": 1.3},
    "empty_props": {"backhead": {"scale": 0.74, "footplate": AX - 1.02}},
}


def patch(P, x, y, z, sx, sy, sz):
    """A rust red patch panel laid on a wall: a plate a hair proud of it."""
    box(P, PAINT, (x, y, z), (sx, sy, sz))


def planks_side(P, x, y0, y1, z0, z1, n, tones=(0.82, 1.1)):
    h = (z1 - z0) / n
    for k in range(n):
        P.tone = rng.uniform(*tones)
        box(P, TIMBER, (x, (y0 + y1) / 2, z0 + h * (k + 0.5)), (0.06, y1 - y0, h - 0.012))
    P.tone = 1.0


def body(P):
    P.tone = 0.85
    P.smooth = True
    # ---- the boiler: round smokebox, then the barrel, then the firebox
    rows = [(0.0, 0.5, 0.5), (0.04, 0.55, 0.55), (0.85, 0.55, 0.55), (0.9, BR, BR), (3.0, BR, BR), (3.08, 0.64, 0.64)]
    lathe(P, IRON, (0, 0.82, AX), Y, X, rows, sides=16, caps=(True, False))
    P.smooth = False
    P.tone = 1.0
    for y, w in ((1.55, 0.3), (2.75, 0.28)):                                       # the mismatched rust bands
        band(P, PAINT, y, AX, BR, w)
    band(P, PAINT, 1.18, AX, 0.55, 0.16)
    for y in (1.0, 2.1, 3.35 - 0.2):                                              # riveted iron straps
        band(P, IRON, y, AX, BR, 0.04)
    patch(P, 0.0, 2.2, AX + BR + 0.006, 0.34, 0.4, 0.02)                           # a patch on top
    patch(P, -(BR + 0.006), 3.0, AX + 0.05, 0.02, 0.36, 0.3)                       # a patch on the right side
    patch(P, BR + 0.006, 0.95, AX - 0.1, 0.02, 0.28, 0.26)
    # the smokebox door: a round plate, a handle, studs
    P.tone = 0.8
    ycyl(P, IRON, 0, AX, 0.76, 0.84, 0.46, sides=16)
    ycyl(P, BRASS, 0, AX, 0.72, 0.76, 0.05, sides=8)
    studs(P, IRON, (0, AX), 0.4, 12, 0.75, 0.032)
    box(P, IRON, (0, 0.73, AX), (0.5, 0.03, 0.05))
    P.tone = 1.0
    # ---- the tall chimney with its riveted collar, the small brass dome, a safety valve, the small front lamp
    zcyl(P, IRON, 0, 1.45, AX + 0.42, [(0, 0.26), (0.06, 0.2), (0.9, 0.18), (0.96, 0.22), (1.35, 0.21), (1.4, 0.26), (1.45, 0.26), (1.47, 0.22)], sides=12, caps=(True, True))
    zcyl(P, PAINT, 0, 1.45, AX + 1.12, [(0, 0.225), (0.16, 0.225)], sides=12, caps=(False, False))     # the riveted collar
    for k in range(9):
        a = 2 * math.pi * k / 9
        box(P, IRON, (0.234 * math.cos(a), 1.45 + 0.234 * math.sin(a), AX + 1.13), (0.03, 0.03, 0.03))
        box(P, IRON, (0.234 * math.cos(a), 1.45 + 0.234 * math.sin(a), AX + 1.26), (0.03, 0.03, 0.03))
    P.tone = 0.9
    dome(P, BRASS, 0, 2.25, AX + BR - 0.04, 0.2, 0.34)
    zcyl(P, BRASS, 0, 3.4, AX + BR - 0.03, [(0, 0.06), (0.1, 0.05), (0.2, 0.0)], sides=6)
    box(P, BRASS, (0, 0.77, AX + 0.36), (0.18, 0.12, 0.2))                         # the lamp, above the smokebox door
    box(P, IRON, (0, 0.77, AX + 0.48), (0.2, 0.14, 0.03))
    P.tone = 1.0
    # steam pipes along the boiler side, each side
    for s in (-1, 1):
        tube(P, BRASS, [Vector((s * (BR + 0.08), 1.0, AX - 0.1)), Vector((s * (BR + 0.1), 2.2, AX - 0.1)), Vector((s * (BR + 0.08), 3.3, AX - 0.06))], [0.022] * 3, sides=5)
        for y in (1.3, 2.2, 3.0):
            tube(P, BRASS, [Vector((s * (BR + 0.09), y, AX - 0.1)), Vector((s * (BR + 0.01), y, AX - 0.02))], [0.015] * 2, sides=4)
    # ---- the frames, the cylinder, the rods, the running plate
    for s in (-1, 1):
        box(P, IRON, (s * 0.55, 3.0, 0.8), (0.07, 5.2, 0.42))                         # frames
        box(P, IRON, (s * 0.85, 3.0, 1.05), (0.4, 4.6, 0.06))                         # running plate, each side
        box(P, PAINT, (s * 0.85, 1.55, 1.08), (0.4, 0.7, 0.07))                       # a repaired length
        ycyl(P, IRON, s * 0.93, 0.78, 1.55, 2.25, 0.15, sides=10)                       # the cylinder
        ycyl(P, BRASS, s * 0.93, 0.78, 1.47, 1.55, 0.16, sides=10)
        box(P, IRON, (s * 0.66, F_Y, RS), (0.05, 0.12, 0.12))
        box(P, IRON, (s * 0.66, R_Y, RS), (0.05, 0.12, 0.12))
        box(P, IRON, (s * 0.7, D_Y, RD), (0.06, 0.16, 0.16))
        box(P, IRON, (s * 0.5, 3.0, 0.65), (0.04, 3.9, 0.07))
    guides(P, CFG, 1.03)
    for y in (1.0, 2.4, 3.7):
        box(P, IRON, (0, y, 0.95), (1.1, 0.2, 0.2))
    # ---- the front buffer beam: one iron buffer, one timber, a hook and a chain
    P.tone = 0.9
    box(P, IRON, (0, 0.33, 0.72), (1.9, 0.16, 0.34))
    patch(P, 0.3, 0.255, 0.72, 0.5, 0.02, 0.22)
    ycyl(P, IRON, 0.65, 0.72, 0.1, 0.25, 0.07, sides=8)                           # the iron buffer, with its head
    ycyl(P, IRON, 0.65, 0.72, 0.0, 0.1, 0.12, sides=10)
    box(P, TIMBER, (-0.65, 0.12, 0.72), (0.22, 0.22, 0.22))                         # its timber replacement on the other side
    box(P, TIMBER, (-0.65, 0.255, 0.72), (0.14, 0.1, 0.14))
    tube(P, IRON, [Vector((0, 0.2, 0.72)), Vector((0, 0.06, 0.72))], [0.035, 0.03], sides=5)
    chain(P, [(0.08, 0.2, 0.62), (0.12, 0.1, 0.5), (0.0, 0.07, 0.43), (-0.12, 0.1, 0.5), (-0.08, 0.2, 0.62)], 0.015)
    P.tone = 1.0
    # ---- the cab: tall, boxy, riveted; rust patches over grey boards; a window opening where the engineer leans
    box(P, IRON, (0, 5.05, 0.98), (1.95, 1.9, 0.08))                               # the footplate
    for s in (-1, 1):
        x = s * (CAB_HW - 0.03)
        planks_side(P, x, CAB_Y0 + 0.06, CAB_Y1 - 0.06, 1.0, 1.8, 4)                # lower boards
        for y in (CAB_Y0 + 0.03, CAB_Y1 - 0.03):
            box(P, IRON, (x, y, 1.95), (0.08, 0.08, 1.95))                         # posts
        box(P, IRON, (x, (CAB_Y0 + CAB_Y1) / 2, 1.82), (0.08, CAB_Y1 - CAB_Y0, 0.06))    # window sill
        box(P, IRON, (x, (CAB_Y0 + CAB_Y1) / 2, 2.78), (0.08, CAB_Y1 - CAB_Y0, 0.06))
        planks_side(P, x, CAB_Y0 + 0.06, CAB_Y0 + 0.28, 1.84, 2.76, 3)              # a strip of boards each side of the window
        planks_side(P, x, CAB_Y1 - 0.28, CAB_Y1 - 0.06, 1.84, 2.76, 3)
    patch(P, -(CAB_HW + 0.002), 4.9, 1.45, 0.02, 0.5, 0.45)                         # rust patches, each side different
    patch(P, -(CAB_HW + 0.002), 5.5, 2.3, 0.02, 0.2, 0.4)
    patch(P, CAB_HW + 0.002, 4.5, 2.25, 0.02, 0.3, 0.5)
    patch(P, CAB_HW + 0.002, 5.35, 1.35, 0.02, 0.4, 0.3)
    for z in (1.4, 2.06):
        box(P, IRON, (0, CAB_Y0 + 0.02, z), (1.9, 0.04, 0.04))
    window_wall(P, TIMBER, CAB_Y0 + 0.03, 0.06, 0.9, 1.0, 2.9, (0.24, 0.78, 2.1, 2.76))   # the front wall, a window each side
    patch(P, 0.45, CAB_Y0 - 0.002, 1.5, 0.45, 0.02, 0.4)
    box(P, IRON, (0, CAB_Y1 - 0.03, 2.0), (1.8, 0.06, 2.0))                          # the rear wall, with a coaling opening
    box(P, IRON, (0, (CAB_Y0 + CAB_Y1) / 2, 2.95), (2.2, CAB_Y1 - CAB_Y0 + 0.4, 0.08))     # the roof
    box(P, TIMBER, (0, (CAB_Y0 + CAB_Y1) / 2, 3.01), (2.0, CAB_Y1 - CAB_Y0 + 0.3, 0.05))
    P.tone = 0.85
    for k in range(7):                                                              # a row of rivets along each roof edge
        box(P, IRON, (1.08, CAB_Y0 - 0.1 + k * 0.3, 2.99), (0.04, 0.04, 0.04))
        box(P, IRON, (-1.08, CAB_Y0 - 0.1 + k * 0.3, 2.99), (0.04, 0.04, 0.04))
    P.tone = 1.0
    # ---- the drawbar and the short tender: boarded sides with X braces, coal above, rust edges
    box(P, IRON, (0, 5.9, 0.95), (0.16, 0.3, 0.08))
    for s in (-1, 1):
        box(P, IRON, (s * 0.55, (T_Y0 + T_Y1) / 2, 0.7), (0.07, T_Y1 - T_Y0, 0.34))
        x = s * (T_HW - 0.03)
        planks_side(P, x, T_Y0 + 0.06, T_Y1 - 0.06, 0.88, 1.62, 4)
        box(P, PAINT, (s * (T_HW + 0.0), (T_Y0 + T_Y1) / 2, 0.9), (0.08, T_Y1 - T_Y0, 0.06))     # rust edge bands
        box(P, PAINT, (s * (T_HW + 0.0), (T_Y0 + T_Y1) / 2, 1.62), (0.08, T_Y1 - T_Y0, 0.06))
        for y in (T_Y0 + 0.03, T_Y1 - 0.03, (T_Y0 + T_Y1) / 2):
            box(P, PAINT, (s * (T_HW + 0.0), y, 1.25), (0.08, 0.07, 0.8))
        beam(P, IRON, Vector((s * (T_HW + 0.02), T_Y0 + 0.2, 0.95)), Vector((s * (T_HW + 0.02), (T_Y0 + T_Y1) / 2 - 0.12, 1.58)), 0.05, 0.03, up=X)      # the X braces
        beam(P, IRON, Vector((s * (T_HW + 0.02), (T_Y0 + T_Y1) / 2 + 0.12, 1.58)), Vector((s * (T_HW + 0.02), T_Y1 - 0.2, 0.95)), 0.05, 0.03, up=X)
    box(P, TIMBER, (0, T_Y0 + 0.03, 1.28), (1.8, 0.06, 0.76))
    box(P, TIMBER, (0, T_Y1 - 0.03, 1.28), (1.8, 0.06, 0.76))
    box(P, PAINT, (0, T_Y1 + 0.005, 1.62), (1.9, 0.04, 0.06))
    box(P, IRON, (0, (T_Y0 + T_Y1) / 2, 0.84), (1.8, T_Y1 - T_Y0, 0.06))
    # the coal
    P.tone = 0.28
    nx, ny = 8, 8
    x0, x1, y0, y1 = -T_HW + 0.08, T_HW - 0.08, T_Y0 + 0.08, T_Y1 - 0.08
    grid = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            fx, fy = i / nx, j / ny
            edge = min(fx, 1 - fx, fy, 1 - fy)
            h = 1.62 + 0.36 * min(1.0, edge * 3.0) * (0.6 + 0.4 * math.sin(fx * 4.0 + fy * 3.0)) + (rng.random() - 0.5) * 0.07
            row.append(P.bm.verts.new((x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy, h)))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            P.face([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]], IRON, Vector((0, 7.3, 0.4)))
    P.tone = 1.0
    for s in (-1, 1):
        for y in T_WHEELS:
            box(P, IRON, (s * 0.64, y, RT), (0.05, 0.12, 0.12))
    for y in T_WHEELS:
        box(P, IRON, (0, y, 0.55), (1.2, 0.08, 0.08))
    # the back: a timber buffer each side of the hook, a chain coupling, a lamp, a bucket hung below
    box(P, TIMBER, (0, T_Y1 + 0.1, 0.8), (1.9, 0.16, 0.3))
    for s in (-1, 1):
        box(P, TIMBER, (s * 0.62, 8.88, 0.8), (0.2, 0.2, 0.2))
    tube(P, IRON, [Vector((0, T_Y1 + 0.18, 0.8)), Vector((0, 8.96, 0.8))], [0.04, 0.03], sides=5)
    chain(P, [(0.15, 8.97, 0.74), (0.22, 8.98, 0.6), (0.0, 8.98, 0.54), (-0.22, 8.98, 0.6), (-0.15, 8.97, 0.74)], 0.015)
    zcyl(P, BRASS, 0, T_Y1 - 0.05, 1.62, [(0, 0.06), (0.04, 0.09), (0.2, 0.09), (0.26, 0.05), (0.3, 0.0)], sides=8)          # the rear lamp
    bk = Vector((0.0, 8.72, 0.28))
    lathe(P, IRON, bk, Z, X, [(0.0, 0.1, 0.1), (0.18, 0.14, 0.14), (0.19, 0.0, 0.0)], sides=8, caps=(True, False))
    tube(P, IRON, [bk + Vector((-0.14, 0, 0.18)), bk + Vector((0, 0, 0.3)), bk + Vector((0.14, 0, 0.18))], [0.01] * 3, sides=3)
    tube(P, IRON, [bk + Vector((0, 0, 0.3)), Vector((0, 8.72, 0.65))], [0.012, 0.012], sides=3)


if __name__ == "__main__":
    K.run(CFG, body)
