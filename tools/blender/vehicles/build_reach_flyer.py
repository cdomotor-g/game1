"""The Reach Flyer (VEH-01), engine and tender, built to its look sheet and spec: docs/art/sheets/reach-flyer.png and .md.

    blender --background --python tools/blender/vehicles/build_reach_flyer.py -- [--out PATH]

An express 4-6-0: per side, front to back, 2 small bogie wheels (0.8 m), 3 big coupled drivers (1.7 m), then the tender's 2 (0.9 m).
Method: tools/blender/vehicles/README.md, tools/blender/briefs/vehicle-2-trains.md, shared parts in train_kit.py.
Black boiler with three brass domes, rust red frames, cab and tender, a slatted cowcatcher. About 14 m, chimney top 3.6 m.
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import train_kit as K  # noqa: E402
from train_kit import TIMBER, IRON, PAINT, BRASS, X, Y, Z, box, tube, beam, lathe, ycyl, zcyl, dome, band, chain, studs  # noqa: E402

rng = K.rng
AX = 2.12                                    # the boiler's axis height
BR = 0.78                                    # its radius
DRIVERS = [4.0, 5.75, 7.5]
BOGIE = [1.25, 2.1]
RD, RB, RT = 0.85, 0.4, 0.45
TENDER_Y0, TENDER_Y1, TENDER_W = 9.3, 13.7, 1.15
CAB_Y0, CAB_Y1, CAB_HW = 6.15, 8.75, 1.15

CFG = {
    "id": "reach-flyer", "palette": "reach-flyer", "length": 14.0, "chimney_top": 3.6,
    "wheels": ([("F1", BOGIE[0], RB, "F", PAINT), ("F2", BOGIE[1], RB, "F", PAINT)]
               + [("D%d" % (i + 1), y, RD, "D", PAINT) for i, y in enumerate(DRIVERS)]
               + [("T1", 10.6, RT, "T", PAINT), ("T2", 12.5, RT, "T", PAINT)]),
    "per_side": {"F": 2, "D": 3, "T": 2},
    "empties": {"hitch_front": (0, 0.78, 0.95), "hitch_back": (0, 14.0, 1.0), "seat": (-0.6, 7.5, 1.2), "cargo": (0, 11.5, 2.5),
                "smoke": (0, 1.55, 3.6), "light": (0, 0.74, AX + BR + 0.32)},
}


def body(P):
    P.tone = 1.0
    P.smooth = True
    # ---- the boiler: smokebox, boiler, firebox
    rows = [(0.0, 0.70, 0.70), (0.04, 0.745, 0.745), (1.2, 0.745, 0.745), (1.25, BR, BR), (5.2, BR, BR), (5.35, 0.9, 0.9)]
    P.tone = 0.4                                                                                    # black iron, darker than the swatch
    lathe(P, IRON, (0, 0.78, AX), Y, X, rows, sides=18, caps=(True, False))
    P.smooth = False
    P.tone = 0.85
    for y in (1.9, 3.05, 4.3, 5.35):                              # brass lagging bands
        band(P, BRASS, y, AX, BR, 0.07)
    band(P, BRASS, 1.12, AX, 0.745, 0.06)
    P.tone = 0.45
    # the smokebox door: a boss, a ring of studs and two hinge straps
    ycyl(P, IRON, 0, AX, 0.7, 0.8, 0.5, sides=18)
    ycyl(P, BRASS, 0, AX, 0.65, 0.72, 0.1, sides=10)
    studs(P, IRON, (0, AX), 0.56, 14, 0.7)
    for s in (-1, 1):
        box(P, IRON, (s * 0.34, 0.69, AX + 0.18), (0.4, 0.025, 0.05))
        box(P, IRON, (s * 0.34, 0.69, AX - 0.18), (0.4, 0.025, 0.05))
    # ---- chimney, domes, headlamp, bell, whistle
    zcyl(P, IRON, 0, 1.55, AX + 0.62, [(0, 0.23), (0.06, 0.2), (0.34, 0.16), (0.62, 0.15), (0.77, 0.16), (0.8, 0.25), (0.85, 0.25), (0.86, 0.18)], sides=14, caps=(True, True))
    P.tone = 0.85
    dome(P, BRASS, 0, 2.75, AX + BR - 0.05, 0.19, 0.42)                                              # sand dome
    dome(P, BRASS, 0, 3.95, AX + BR - 0.05, 0.3, 0.55)                                               # steam dome
    dome(P, BRASS, 0, 5.15, AX + BR - 0.05, 0.3, 0.55)                                               # whistle dome
    zcyl(P, BRASS, 0, 5.15, AX + BR + 0.5, [(0, 0.045), (0.1, 0.03), (0.14, 0.04)], sides=6)         # the whistle
    zcyl(P, BRASS, 0, 5.82, AX + BR - 0.02, [(0, 0.1), (0.05, 0.12), (0.18, 0.2), (0.26, 0.14), (0.3, 0.0)], sides=10)   # the bell
    box(P, BRASS, (0, 0.74, AX + BR + 0.22), (0.3, 0.3, 0.4))                                        # the headlamp lantern
    box(P, IRON, (0, 0.74, AX + BR + 0.46), (0.34, 0.34, 0.04))
    box(P, BRASS, (0, 0.57, AX + BR + 0.22), (0.2, 0.02, 0.28))
    # ---- running board, handrails, sand pipes
    P.tone = 0.9
    for s in (-1, 1):
        box(P, PAINT, (s * 1.0, 3.55, 1.78), (0.44, 5.3, 0.06))
        box(P, BRASS, (s * 1.22, 3.55, 1.82), (0.025, 5.3, 0.025))
        tube(P, BRASS, [Vector((s * 0.84, 0.95, AX + 0.28)), Vector((s * 0.88, 3.4, AX + 0.34)), Vector((s * 0.84, 6.05, AX + 0.28))], [0.016] * 3, sides=5)
        for y in (1.0, 3.5, 6.0):
            tube(P, BRASS, [Vector((s * 0.85, y, AX + 0.3)), Vector((s * 1.0, y, 1.82))], [0.014] * 2, sides=4)
        tube(P, BRASS, [Vector((s * 0.9, 2.2, 1.78)), Vector((s * 0.7, 2.2, 1.0))], [0.03, 0.03], sides=5)           # sand pipe
    # ---- frames, buffer beam, cylinders, saddles, rods
    for s in (-1, 1):
        box(P, PAINT, (s * 0.58, 4.9, 1.0), (0.06, 8.2, 0.5))
        box(P, PAINT, (s * 0.85, 2.85, 1.5), (0.45, 0.8, 0.5))                                       # the cylinder saddle
        ycyl(P, IRON, s * 0.97, 1.0, 2.35, 3.25, 0.2, sides=12)
        ycyl(P, BRASS, s * 0.97, 1.0, 2.25, 2.35, 0.2, sides=12)                                      # the front cover
        ycyl(P, BRASS, s * 0.97, 1.0, 3.25, 3.65, 0.045, sides=6)                                     # the piston rod
        box(P, IRON, (s * 0.97, 3.8, 1.0), (0.1, 0.3, 0.14))                                          # the crosshead
        d2 = Vector((s * 0.86, DRIVERS[1] - 0.34, RD))                                                # the main rod, to driver two's pin
        beam(P, IRON, Vector((s * 0.9, 3.85, 1.0)), d2, 0.07, 0.03, up=X)
        for y in DRIVERS:                                                                             # the coupling rod and its pins
            box(P, BRASS, (s * 0.88, y - 0.34, RD), (0.06, 0.08, 0.08))
        beam(P, IRON, Vector((s * 0.9, DRIVERS[0] - 0.34, RD)), Vector((s * 0.9, DRIVERS[2] - 0.34, RD)), 0.07, 0.03, up=X)
        for y, r in ((BOGIE[0], RB), (BOGIE[1], RB)):
            box(P, IRON, (s * 0.66, y, r), (0.04, 0.12, 0.12))                                        # the bogie axle boxes
    box(P, PAINT, (0, 0.8, 0.88), (2.35, 0.16, 0.44))                                                 # the front buffer beam
    for s in (-1, 1):
        ycyl(P, IRON, s * 0.75, 0.88, 0.62, 0.8, 0.08, sides=8)
        ycyl(P, BRASS, s * 0.75, 0.88, 0.58, 0.62, 0.12, sides=8)
    for y in (1.2, 5.0, 8.4):
        box(P, PAINT, (0, y, 1.0), (1.2, 0.18, 0.3))                                                  # cross stretchers
    box(P, IRON, (0, 3.9, 1.0), (1.2, 0.2, 0.3))
    # the bogie frame
    for s in (-1, 1):
        box(P, IRON, (s * 0.6, 1.7, 0.45), (0.05, 1.2, 0.1))
    # ---- the cowcatcher: a slatted wedge, tip at Y = 0
    n = 9
    for i in range(n):
        f = i / (n - 1) * 2 - 1
        beam(P, PAINT, Vector((f * 0.36, 0.03, 0.34)), Vector((f * 1.0, 0.82, 0.78)), 0.05, 0.05, up=Z)
    for t, z in ((0.28, 0.45), (0.65, 0.68)):
        beam(P, IRON, Vector((-0.4 - 0.6 * t, t * 0.82, z)), Vector((0.4 + 0.6 * t, t * 0.82, z)), 0.04, 0.04)
    for s in (-1, 1):
        beam(P, IRON, Vector((s * 0.36, 0.0, 0.3)), Vector((s * 1.0, 0.82, 0.74)), 0.06, 0.05)
    # ---- the cab: open at the back, rust red panels, a slim roof
    box(P, IRON, (0, 7.55, 1.1), (2.3, 3.0, 0.1))                                                      # the footplate
    for s in (-1, 1):
        for y in (CAB_Y0 + 0.04, CAB_Y1 - 0.04):
            box(P, TIMBER, (s * (CAB_HW - 0.04), y, 2.15), (0.08, 0.08, 2.0))                          # posts
        box(P, PAINT, (s * (CAB_HW - 0.03), (CAB_Y0 + CAB_Y1) / 2, 1.55), (0.05, CAB_Y1 - CAB_Y0 - 0.1, 0.8))      # lower side panel
        box(P, TIMBER, (s * (CAB_HW - 0.03), (CAB_Y0 + CAB_Y1) / 2, 2.0), (0.06, CAB_Y1 - CAB_Y0, 0.05))          # window sill
        box(P, TIMBER, (s * (CAB_HW - 0.03), (CAB_Y0 + CAB_Y1) / 2, 2.78), (0.06, CAB_Y1 - CAB_Y0, 0.06))
        box(P, PAINT, (s * (CAB_HW - 0.03), CAB_Y0 + 0.15, 2.4), (0.05, 0.28, 0.75))                  # the front pillar panel
    box(P, PAINT, (0, CAB_Y0 + 0.04, 2.3), (2.3, 0.06, 1.7))                                          # the front wall
    box(P, TIMBER, (0, (CAB_Y0 + CAB_Y1) / 2, 3.18), (2.7, CAB_Y1 - CAB_Y0 + 0.3, 0.07))              # the roof
    box(P, TIMBER, (0, (CAB_Y0 + CAB_Y1) / 2, 3.25), (1.7, CAB_Y1 - CAB_Y0 + 0.1, 0.07))
    box(P, BRASS, (0, CAB_Y1 + 0.12, 3.1), (2.3, 0.03, 0.03))
    for s in (-1, 1):
        box(P, IRON, (s * 0.55, CAB_Y0 + 0.14, 2.5), (0.25, 0.04, 0.25))                              # the gauge
    # ---- the drawbar and the tender
    box(P, IRON, (0, 9.1, 0.95), (0.18, 0.5, 0.1))
    for s in (-1, 1):
        box(P, PAINT, (s * 0.62, (TENDER_Y0 + TENDER_Y1) / 2, 0.88), (0.06, TENDER_Y1 - TENDER_Y0, 0.3))    # the tender frame
        box(P, PAINT, (s * (TENDER_W - 0.03), (TENDER_Y0 + TENDER_Y1) / 2, 1.55), (0.06, TENDER_Y1 - TENDER_Y0, 1.1))   # its sides
        box(P, BRASS, (s * (TENDER_W - 0.01), (TENDER_Y0 + TENDER_Y1) / 2, 2.12), (0.05, TENDER_Y1 - TENDER_Y0 + 0.02, 0.04))    # the brass edge rail
        for y in (9.7, 10.6, 11.5, 12.4, 13.3):
            box(P, IRON, (s * (TENDER_W + 0.005), y, 1.55), (0.015, 0.07, 1.1))                       # straps
        box(P, IRON, (s * (TENDER_W + 0.005), (TENDER_Y0 + TENDER_Y1) / 2, 1.05), (0.015, TENDER_Y1 - TENDER_Y0, 0.05))
    box(P, PAINT, (0, TENDER_Y0 + 0.03, 1.75), (2.3, 0.06, 1.5))                                      # front wall
    box(P, PAINT, (0, TENDER_Y1 - 0.03, 1.55), (2.3, 0.06, 1.1))                                       # back wall
    box(P, IRON, (0, 11.5, 1.04), (2.3, TENDER_Y1 - TENDER_Y0, 0.08))                                 # floor
    box(P, BRASS, (0, TENDER_Y0 + 0.01, 2.12), (2.3, 0.04, 0.04))
    box(P, BRASS, (0, TENDER_Y1 + 0.01, 2.12), (2.3, 0.04, 0.04))
    # the coal: a heap of lumps, boarded in at the front
    P.tone = 0.28
    nx, ny = 12, 10
    x0, x1, y0, y1 = -TENDER_W + 0.08, TENDER_W - 0.08, TENDER_Y0 + 0.1, TENDER_Y1 - 0.08
    grid = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            fx, fy = i / nx, j / ny
            edge = min(fx, 1 - fx, fy, 1 - fy)
            h = 2.12 + 0.42 * min(1.0, edge * 3.2) * (0.55 + 0.45 * math.sin(fx * 5.0 + fy * 3.0)) + (rng.random() - 0.5) * 0.08
            row.append(P.bm.verts.new((x0 + (x1 - x0) * fx, y0 + (y1 - y0) * fy, h)))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            P.face([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]], IRON, Vector((0, 11.5, 0.5)))
    P.tone = 1.0
    # the back: buffer beam, two buffers, a coupling, two lamps, a ladder
    box(P, PAINT, (0, TENDER_Y1 + 0.08, 0.98), (2.3, 0.14, 0.4))
    for s in (-1, 1):
        ycyl(P, IRON, s * 0.8, 0.98, TENDER_Y1 + 0.14, 13.93, 0.07, sides=8)
        ycyl(P, BRASS, s * 0.8, 0.98, 13.93, 14.0, 0.12, sides=10)
        zcyl(P, BRASS, s * 0.92, TENDER_Y1 + 0.06, 2.12, [(0, 0.07), (0.05, 0.1), (0.24, 0.1), (0.3, 0.06), (0.34, 0.0)], sides=8)    # a lamp on each top corner
        tube(P, IRON, [Vector((s * 0.2, TENDER_Y1 + 0.05, 1.0)), Vector((s * 0.2, TENDER_Y1 + 0.07, 2.1))], [0.022, 0.022], sides=4)    # the ladder rails
    for z in (1.25, 1.5, 1.75, 2.0):
        box(P, IRON, (0, TENDER_Y1 + 0.06, z), (0.4, 0.03, 0.03))
    tube(P, IRON, [Vector((0, TENDER_Y1 + 0.14, 0.98)), Vector((0, 13.97, 0.98))], [0.04, 0.03], sides=5)   # the coupling
    chain(P, [(0.15, 13.98, 0.9), (0.25, 13.99, 0.78), (0.0, 13.98, 0.72), (-0.25, 13.99, 0.78), (-0.15, 13.98, 0.9)])
    # the tender's axle boxes
    for s in (-1, 1):
        for y in (10.6, 12.5):
            box(P, IRON, (s * 0.62, y, RT), (0.05, 0.14, 0.14))


if __name__ == "__main__":
    K.run(CFG, body)
