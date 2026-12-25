"""The Steppe Hauler (VEH-02), engine and tender, built to its look sheet and spec: docs/art/sheets/steppe-hauler.png and .md.

    blender --background --python tools/blender/vehicles/build_steppe_hauler.py -- [--out PATH]

A heavy freight 4-6-0: per side, front to back, 2 small pony wheels (0.8 m), 3 big coupled drivers (1.4 m), then the tender's 4 (0.9 m, two bogies).
Method: tools/blender/vehicles/README.md, tools/blender/briefs/vehicle-2-trains.md, shared parts in train_kit.py.
Thick slate-blue boiler, funnel chimney, brass domes and boss, a boxy timber cab, a deep timber tender heaped with coal and hung with chains.
About 17 m, chimney top 3.9 m.
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train_kit as K  # noqa: E402
from train_kit import TIMBER, IRON, PAINT, BRASS, X, Y, Z, box, tube, beam, lathe, ycyl, zcyl, dome, band, chain, studs, guides, window_wall  # noqa: E402

rng = K.rng
AX = 2.4                                      # the boiler's axis height
BR = 0.95                                     # its radius
DRIVERS = [5.1, 6.65, 8.2]
PONY = [1.75, 2.65]
RD, RP, RT = 0.7, 0.4, 0.45
CAB_Y0, CAB_Y1, CAB_HW = 8.85, 11.05, 1.2
T_Y0, T_Y1, T_HW = 11.35, 16.7, 1.25
T_WHEELS = [12.35, 13.4, 14.65, 15.7]

CFG = {
    "id": "steppe-hauler", "palette": "steppe-hauler", "length": 17.0, "chimney_top": 3.9,
    "wheels": ([("F1", PONY[0], RP, "F", IRON), ("F2", PONY[1], RP, "F", IRON)]
               + [("D%d" % (i + 1), y, RD, "D", IRON) for i, y in enumerate(DRIVERS)]
               + [("T%d" % (i + 1), y, RT, "T", IRON) for i, y in enumerate(T_WHEELS)]),
    "per_side": {"F": 2, "D": 3, "T": 4},
    "empties": {"hitch_front": (0, 1.0, 1.05), "hitch_back": (0, 17.0, 1.1), "seat": (-0.6, 10.1, 1.4), "cargo": (0, 14.0, 2.85),
                "smoke": (0, 1.5, 3.9), "light": (0, 1.1, AX + BR + 0.14),
                "steam_L": (1.05, 3.04, 0.86), "steam_R": (-1.05, 3.04, 0.86), "whistle": (0, 8.3, 3.72),
                "eye": (-0.93, 10.45, 2.82), "lean": (-1.62, 9.9, 2.75), "backhead": (0, CAB_Y0 + 0.08, AX)},
    # what moves: cylinder place, the crank's throw, the connecting rod's length, how far out each rod runs (README, Named pieces)
    "motion": {"main": "D2", "coupled": ["D1", "D2", "D3"], "throw": 0.3, "len": 1.95, "cyl_x": 1.05, "cyl_z": 1.15, "cyl_back": 4.15, "gap": 0.05,
               "x_side": 0.895, "x_main": 1.0, "cross": (0.12, 0.3, 0.17), "rod_h": 0.12, "rod_r": 0.05, "tone": 1.35},
    "empty_props": {"backhead": {"scale": 1.18, "footplate": AX - 1.35}},
    "driver_segments": 24,
}


def planks(P, x, y0, y1, z0, z1, n, thick, axis, tone=(0.9, 1.08)):
    """Horizontal boards one above the other between z0 and z1, each its own tone; a wall along y at x (axis 'y') or across x at y (axis 'x')."""
    h = (z1 - z0) / n
    for k in range(n):
        P.tone = rng.uniform(*tone)
        z = z0 + h * (k + 0.5)
        if axis == "y":
            box(P, TIMBER, (x, (y0 + y1) / 2, z), (thick, y1 - y0, h - 0.012))
        else:
            box(P, TIMBER, ((y0 + y1) / 2, x, z), (y1 - y0, thick, h - 0.012))
    P.tone = 1.0


def body(P):
    P.tone = 1.0
    P.smooth = True
    # ---- the boiler: the round smokebox, then the thick barrel
    rows = [(0.0, 0.82, 0.82), (0.05, 0.9, 0.9), (1.45, 0.9, 0.9), (1.5, BR, BR), (7.5, BR, BR), (7.62, 1.04, 1.04)]
    P.tone = 0.95
    lathe(P, PAINT, (0, 0.98, AX), Y, X, rows, sides=20, caps=(True, False))
    P.smooth = False
    P.tone = 1.0
    for y in (2.8, 4.1, 5.4, 6.7):                                                    # brass lagging bands
        band(P, BRASS, y, AX, BR, 0.08)
    band(P, IRON, 2.3, AX, BR, 0.05)
    band(P, IRON, 7.2, AX, BR, 0.05)
    for y in (3.45, 4.75, 6.05):                                                      # riveted seams
        band(P, IRON, y, AX, BR - 0.003, 0.03)
    # the smokebox door: a round plate, a big brass boss, a ring of studs, a cross strap
    ycyl(P, PAINT, 0, AX, 0.9, 1.02, 0.7, sides=20)
    ycyl(P, BRASS, 0, AX, 0.82, 0.92, 0.16, sides=12)
    ycyl(P, BRASS, 0, AX, 0.77, 0.82, 0.07, sides=8)
    studs(P, IRON, (0, AX), 0.62, 12, 0.89, 0.045)
    box(P, IRON, (0, 0.89, AX), (1.1, 0.03, 0.06))
    box(P, IRON, (0, 0.89, AX), (0.06, 0.03, 1.1))
    # ---- the funnel chimney, domes, headlamp, steam pipe and safety valve
    zcyl(P, IRON, 0, 1.5, AX + 0.75, [(0, 0.3), (0.07, 0.24), (0.36, 0.22), (0.46, 0.26), (0.59, 0.36), (0.65, 0.42), (0.71, 0.42), (0.73, 0.34), (0.75, 0.34)], sides=16, caps=(True, True))
    dome(P, BRASS, 0, 5.4, AX + BR - 0.05, 0.34, 0.5)                                 # the steam dome
    dome(P, BRASS, 0, 3.7, AX + BR - 0.05, 0.22, 0.34)                                # the sand dome
    box(P, BRASS, (0, 1.22, AX + BR + 0.14), (0.34, 0.34, 0.48))                       # the headlamp: a lantern
    box(P, IRON, (0, 1.22, AX + BR + 0.4), (0.38, 0.38, 0.05))
    zcyl(P, BRASS, 0, 1.22, AX + BR + 0.42, [(0, 0.1), (0.06, 0.07), (0.1, 0.0)], sides=6)
    box(P, BRASS, (0, 1.04, AX + BR + 0.14), (0.22, 0.02, 0.32))
    tube(P, IRON, [Vector((0.0, 8.3, AX + BR - 0.1)), Vector((0.0, 8.3, 3.55))], [0.05, 0.04], sides=6, caps=(False, True))   # the steam pipe
    zcyl(P, BRASS, 0.0, 8.3, 3.55, [(0, 0.09), (0.05, 0.07), (0.14, 0.05), (0.16, 0.0)], sides=6)                             # its safety valve
    zcyl(P, IRON, 0.0, 7.0, AX + BR - 0.04, [(0, 0.07), (0.14, 0.05), (0.2, 0.0)], sides=6)
    # ---- running board, rails, handrail
    for s in (-1, 1):
        box(P, IRON, (s * 1.15, 4.95, 1.95), (0.5, 7.7, 0.07))
        box(P, BRASS, (s * 1.38, 4.95, 2.0), (0.03, 7.7, 0.03))
        tube(P, BRASS, [Vector((s * 0.97, 1.6, AX + 0.2)), Vector((s * 1.0, 4.9, AX + 0.3)), Vector((s * 0.97, 8.5, AX + 0.2))], [0.02] * 3, sides=5)
        for y in (1.8, 4.9, 8.3):
            tube(P, BRASS, [Vector((s * 0.97, y, AX + 0.2)), Vector((s * 1.15, y, 1.98))], [0.016] * 2, sides=4)
        # the sand boxes
        box(P, IRON, (s * 1.0, 4.05, 2.15), (0.34, 0.5, 0.36))
        zcyl(P, BRASS, s * 1.0, 4.05, 2.33, [(0, 0.1), (0.05, 0.12), (0.12, 0.06), (0.14, 0.0)], sides=6)
    # ---- heavy plate frames, cylinders, rods
    for s in (-1, 1):
        box(P, IRON, (s * 0.6, 5.6, 1.15), (0.08, 9.4, 0.7))
        box(P, IRON, (s * 0.8, 3.5, 1.65), (0.5, 1.0, 0.55))                         # the saddle
        ycyl(P, IRON, s * 1.05, 1.15, 3.1, 4.15, 0.24, sides=12)
        ycyl(P, BRASS, s * 1.05, 1.15, 2.98, 3.1, 0.25, sides=12)
        for y in PONY:
            box(P, IRON, (s * 0.66, y, RP), (0.05, 0.14, 0.14))
        box(P, IRON, (s * 0.62, 2.2, 0.5), (0.05, 1.2, 0.1))                          # the pony truck frame
    guides(P, CFG, 1.94)
    for y in (1.9, 4.7, 7.4, 10.0):
        box(P, IRON, (0, y, 1.05), (1.2, 0.22, 0.34))                                 # cross stretchers
    box(P, IRON, (0, 1.1, 1.0), (2.6, 0.2, 0.5))                                      # the front buffer beam
    for s in (-1, 1):
        ycyl(P, IRON, s * 0.95, 1.05, 0.86, 1.1, 0.09, sides=8)
        ycyl(P, BRASS, s * 0.95, 1.05, 0.8, 0.86, 0.14, sides=10)
    # ---- the slatted cowcatcher, tip at Y = 0, and the chain hung across it
    n = 9
    for i in range(n):
        f = i / (n - 1) * 2 - 1
        beam(P, IRON, Vector((f * 0.4, 0.03, 0.34)), Vector((f * 1.15, 1.0, 0.85)), 0.06, 0.06, up=Z)
    for t, z in ((0.3, 0.5), (0.7, 0.72)):
        beam(P, IRON, Vector((-0.45 - 0.7 * t, t, z)), Vector((0.45 + 0.7 * t, t, z)), 0.05, 0.05)
    for s in (-1, 1):
        beam(P, IRON, Vector((s * 0.4, 0.03, 0.3)), Vector((s * 1.15, 1.0, 0.8)), 0.07, 0.06)
    chain(P, [(-0.55, 0.62, 0.9), (-0.42, 0.66, 0.72), (-0.2, 0.68, 0.6), (0.0, 0.69, 0.55), (0.2, 0.68, 0.6), (0.42, 0.66, 0.72), (0.55, 0.62, 0.9)], 0.018)
    box(P, IRON, (0, 0.68, 1.0), (0.18, 0.1, 0.24))                                   # the coupler pocket
    # ---- the cab: boxy timber, side windows, a roof
    box(P, IRON, (0, 9.95, 1.3), (2.5, 2.4, 0.1))                                     # the footplate
    for s in (-1, 1):
        x = s * (CAB_HW - 0.04)
        planks(P, x, CAB_Y0 + 0.08, CAB_Y1 - 0.08, 1.35, 2.2, 4, 0.06, "y")           # the lower side boards
        for y in (CAB_Y0 + 0.04, CAB_Y1 - 0.04):
            box(P, IRON, (x, y, 2.35), (0.09, 0.09, 2.0))                              # posts
        box(P, IRON, (x, (CAB_Y0 + CAB_Y1) / 2, 2.22), (0.09, CAB_Y1 - CAB_Y0, 0.07))
        box(P, IRON, (x, (CAB_Y0 + CAB_Y1) / 2, 3.1), (0.09, CAB_Y1 - CAB_Y0, 0.07))
        box(P, IRON, (x, (CAB_Y0 + CAB_Y1) / 2 + 0.1, 2.66), (0.09, 0.05, 0.88))     # a window mullion
        planks(P, x, CAB_Y0 + 0.08, CAB_Y0 + 0.5, 2.25, 3.08, 2, 0.06, "y")           # the front boards beside the window
        planks(P, x, CAB_Y1 - 0.5, CAB_Y1 - 0.08, 2.25, 3.08, 2, 0.06, "y")
    planks(P, CAB_Y0 + 0.04, -CAB_HW + 0.05, CAB_HW - 0.05, 1.35, 2.4, 3, 0.07, "x")  # the front wall, open each side of the boiler above
    planks(P, CAB_Y0 + 0.04, -0.72, 0.72, 2.4, 3.1, 2, 0.07, "x")
    for s in (-1, 1):
        planks(P, CAB_Y1 - 0.04, s * 0.55 + (-0.35), s * 0.55 + 0.35, 1.35, 3.1, 5, 0.07, "x")   # the rear wall, two panels with a gap for the tender
    box(P, IRON, (0, (CAB_Y0 + CAB_Y1) / 2, 3.2), (2.7, CAB_Y1 - CAB_Y0 + 0.5, 0.09))   # the roof
    box(P, TIMBER, (0, (CAB_Y0 + CAB_Y1) / 2, 3.28), (2.5, CAB_Y1 - CAB_Y0 + 0.4, 0.07))
    box(P, IRON, (0, (CAB_Y0 + CAB_Y1) / 2, 3.35), (1.5, CAB_Y1 - CAB_Y0 + 0.2, 0.06))
    # ---- the drawbar and the tender: a deep boarded box, heaped with coal, hung with chains
    box(P, IRON, (0, 11.1, 1.05), (0.2, 0.5, 0.1))
    for s in (-1, 1):
        box(P, IRON, (s * 0.7, (T_Y0 + T_Y1) / 2, 0.95), (0.08, T_Y1 - T_Y0, 0.4))   # the tender frame
        planks(P, s * (T_HW - 0.04), T_Y0 + 0.08, T_Y1 - 0.08, 1.12, 2.42, 4, 0.08, "y")
        for y in (T_Y0 + 0.04, T_Y1 - 0.04, (T_Y0 + T_Y1) / 2):
            box(P, IRON, (s * (T_HW + 0.0), y, 1.77), (0.1, 0.09, 1.38))              # the straps
        for z in (1.2, 2.34):
            box(P, IRON, (s * (T_HW + 0.0), (T_Y0 + T_Y1) / 2, z), (0.1, T_Y1 - T_Y0, 0.06))
        for y0 in (T_Y0 + 0.5, T_Y0 + 2.2, T_Y0 + 3.9):                               # load chains: zig-zag across each side
            chain(P, [(s * (T_HW + 0.09), y0, 2.4), (s * (T_HW + 0.12), y0 + 0.4, 1.8), (s * (T_HW + 0.09), y0 + 0.8, 1.3), (s * (T_HW + 0.12), y0 + 1.2, 1.8), (s * (T_HW + 0.09), y0 + 1.5, 2.4)], 0.02)
            box(P, IRON, (s * (T_HW + 0.1), y0, 2.4), (0.06, 0.1, 0.1))               # a load-binder
    planks(P, T_Y0 + 0.04, -T_HW + 0.08, T_HW - 0.08, 1.12, 2.5, 4, 0.08, "x")
    planks(P, T_Y1 - 0.04, -T_HW + 0.08, T_HW - 0.08, 1.12, 2.42, 4, 0.08, "x")
    box(P, IRON, (0, (T_Y0 + T_Y1) / 2, 1.1), (2.5, T_Y1 - T_Y0, 0.08))
    # the coal heap
    P.tone = 0.28
    nx, ny = 8, 10
    x0, x1, y0, y1 = -T_HW + 0.08, T_HW - 0.08, T_Y0 + 0.1, T_Y1 - 0.1
    grid = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            fx, fy = i / nx, j / ny
            edge = min(fx, 1 - fx, fy, 1 - fy)
            h = 2.42 + 0.5 * min(1.0, edge * 3.0) * (0.6 + 0.4 * math.sin(fx * 5.0 + fy * 4.0)) + (rng.random() - 0.5) * 0.1
            row.append(P.bm.verts.new((x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy, h)))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            P.face([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]], IRON, Vector((0, 14.0, 0.5)))
    P.tone = 1.0
    # the tender's two bogies: frames and axle boxes
    for s in (-1, 1):
        for a, b in ((T_WHEELS[0], T_WHEELS[1]), (T_WHEELS[2], T_WHEELS[3])):
            box(P, IRON, (s * 0.62, (a + b) / 2, 0.62), (0.07, b - a + 0.5, 0.14))
            for y in (a, b):
                box(P, IRON, (s * 0.66, y, RT), (0.05, 0.16, 0.16))
    for a, b in ((T_WHEELS[0], T_WHEELS[1]), (T_WHEELS[2], T_WHEELS[3])):
        box(P, IRON, (0, (a + b) / 2, 0.7), (1.3, 0.2, 0.2))
    # the back: buffer beam, two buffers, a chain coupling, two lamps, a ladder
    box(P, IRON, (0, T_Y1 + 0.1, 1.05), (2.5, 0.16, 0.44))
    for s in (-1, 1):
        ycyl(P, IRON, s * 0.9, 1.05, T_Y1 + 0.18, 16.92, 0.08, sides=8)
        ycyl(P, BRASS, s * 0.9, 1.05, 16.92, 17.0, 0.13, sides=10)
        zcyl(P, BRASS, s * 0.95, T_Y1 + 0.1, 1.45, [(0, 0.07), (0.05, 0.1), (0.26, 0.1), (0.32, 0.06), (0.36, 0.0)], sides=8)       # the lamps on the end boards
        tube(P, IRON, [Vector((s * 0.22, T_Y1 + 0.1, 1.2)), Vector((s * 0.22, T_Y1 + 0.1, 2.4))], [0.025, 0.025], sides=4)        # the ladder rails
    for z in (1.4, 1.65, 1.9, 2.15):
        box(P, IRON, (0, T_Y1 + 0.1, z), (0.44, 0.03, 0.03))
    tube(P, IRON, [Vector((0, T_Y1 + 0.18, 1.05)), Vector((0, 16.96, 1.05))], [0.05, 0.035], sides=5)
    chain(P, [(0.2, 16.98, 1.0), (0.3, 16.99, 0.82), (0.05, 16.99, 0.74), (-0.3, 16.99, 0.82), (-0.2, 16.98, 1.0)], 0.02)


if __name__ == "__main__":
    K.run(CFG, body)
