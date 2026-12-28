"""The University, from outside (docs/art/sheets/university.md): a clock tower gate with a slate spire, two wings and a great hall round a small court,
in the middle castle's stone, slate and red doors (college_kit.py). Age: old, as old as the castle: the town's first school, in use for generations.

    blender --background --python tools/blender/build_university.py -- [--out PATH]          (default: tools/blender/staged/university.glb)

Nodes that move: door-l, door-r (the gate's leaves), vane (the brass sun on the spire), hand-hour, hand-min (the front clock).
"""
import math
import os
import sys

from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import college_kit as U     # noqa: E402
from college_kit import BC, C, K, P, Q, REF, W, box, wall     # noqa: E402

T0, T1, TH = 3.0, 7.0, 10.2          # the tower's back, front and wall height
MID = (T0 + T1) / 2


def tower(B):
    for a, b, look in (((-2, T1), (2, T1), "s"), ((-2, T0), (2, T0), "n"), ((-2, T0), (-2, T1), "w"), ((2, T0), (2, T1), "e")):
        wall(B, "stone", a, b, 0, TH, look, ref=REF)
    BC.door(B, 0, 0, T0 - .03, "n", 1.5, 2.5, rim=.24)                       # the passage's inner door: the way out of the court
    for look, z in (("s", T1), ("n", T0)):
        Q.course(B, "stone", -2.14, 2.14, 0, .55, z - .14, z + .14, bevel=.06, ref=REF, each=1.45)
    for x in (-2, 2):
        Q.course(B, "stone", x - .14, x + .14, 0, .55, T0, T1, bevel=.06, ref=REF, each=1.45)
    for y, o, h in ((4.85, .10, .20), (7.72, .12, .22), (TH - .34, .16, .18), (TH - .16, .28, .20)):       # string courses and the cornice
        for z in (T0, T1):
            s = 1 if z == T1 else -1
            Q.course(B, "stone", -2 - o, 2 + o, y, y + h, *sorted((z - s * .05, z + s * o)), ref=2.4, each=1.1)
        for x in (-2, 2):
            s = 1 if x > 0 else -1
            Q.course(B, "stone", *sorted((x - s * .05, x + s * o)), y, y + h, T0 - o, T1 + o, ref=2.4, each=1.1)
    for sx in (-1, 1):
        for z, sz in ((T0, -1), (T1, 1)):
            U.corner(B, sx * 2, z, sx, sz, .56, 4.8)
            U.corner(B, sx * 2, z, sx, sz, 5.06, 7.7)
            U.corner(B, sx * 2, z, sx, sz, 7.95, TH - .36)
    parts = U.leaves(B, 0, 0, T1 + .02, "s", 2.0, 3.15)
    with K.placed(B, Q.at(0, 4.17, T1 + .06, "s")):                                                   # the carved sun over the gate
        U.rays(B, .29, .62)
    hh, hm = C.Builder(), C.Builder()
    for look in "snew":
        x, z = {"s": (0, T1), "n": (0, T0), "e": (2, MID), "w": (-2, MID)}[look]
        M = Q.at(x, 6.24, z, look)
        if look == "s":
            with K.placed(hh, M), K.placed(hm, M), K.placed(B, M):
                U.clock(B, .86, (hh, hm))
            piv = tuple(M.to_translation())
        else:
            with K.placed(B, M):
                U.clock(B, .86)
        for s in (-1, 1):
            dx, dz = {"s": (s * .72, 0), "n": (s * .72, 0), "e": (0, s * .72), "w": (0, s * .72)}[look]
            U.window(B, x + dx, 8.12, z + dz, look, .78, 1.62, louvre=True, rim=.18)
    parts["hand-hour"], parts["hand-min"] = (hh, piv), (hm, piv)
    # the spire, its eaves and the brass sun on top
    r, y0, y1 = 2.42, TH + .02, 14.7
    box(B, "wood", -r + .03, r - .03, y0 - .05, y0 + .03, MID - r + .03, MID + r - .03, ref=2)
    U.spire(B, 0, MID, r, y0, y1)
    U.vane_pole(B, 0, y1 - .15, MID, 1.35)
    V = C.Builder()
    with K.placed(V, Matrix.Translation(P(0, y1 + .95, MID))):
        n = 20
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            V.beam((.27 * math.cos(a), 0, .27 * math.sin(a)), (.27 * math.cos(b), 0, .27 * math.sin(b)), .05, .06, tile="brass", bevel=0)
        for i in range(8):
            a = math.pi * i / 4
            C.frustum(V, "brass", (.28 * math.cos(a), 0, .28 * math.sin(a)), (.50 * math.cos(a), 0, .50 * math.sin(a)), .055, .008, n=5)
        V.beam((0, 0, -.27), (0, 0, .27), .04, .04, tile="brass", bevel=0)
        V.beam((-.27, 0, 0), (.27, 0, 0), .04, .04, tile="brass", bevel=0)
    parts["vane"] = (V, tuple(P(0, y1 + .95, MID)))
    for s in (-1, 1):
        U.lantern(B, s * 1.66, 2.75, T1 + .05, "s")
        # the low screens that join the tower to the wings
        x0, x1 = sorted((s * 1.95, s * 3.1))
        wall(B, "stone", (x0, 6.0), (x1, 6.0), 0, 3.2, "s", ref=REF)
        wall(B, "stone", (x0, 5.3), (x1, 5.3), 0, 3.2, "n", ref=REF)
        Q.course(B, "stone", x0, x1, 3.18, 3.42, 5.2, 6.1, bevel=.03, ref=2.4)
        Q.course(B, "stone", x0, x1, 0, .5, 5.95, 6.12, bevel=.05, ref=REF)
    return parts


def wing(B, s):
    """One wing: s is -1 for the left (the air room, glazed) and 1 for the right (the dark room, shuttered)."""
    x0, x1 = sorted((s * 3.0, s * 7.5))
    out, court = ("e", "w") if s > 0 else ("w", "e")
    EV, RG = 4.1, 7.0
    wall(B, "stone", (s * 7.5, -2.6), (s * 7.5, 6.5), 0, EV, out, ref=REF)
    wall(B, "stone", (s * 3.0, -2.6), (s * 3.0, 6.5), 0, EV, court, ref=REF)
    wall(B, "stone", (x0, 6.5), (x1, 6.5), 0, EV, "s", ref=REF, roof=(EV, RG))

    U.roof(B, "z", -3.9, 6.5, s * 5.25, 2.25, EV, RG, over=.35)
    Q.course(B, "stone", x0 - .12, x1 + .12, 0, .55, 6.42, 6.64, bevel=.06, ref=REF)
    Q.course(B, "stone", *sorted((s * 7.42, s * 7.64)), 0, .55, -2.6, 6.5, bevel=.06, ref=REF)
    for x, sx in ((x0, -1), (x1, 1)):
        U.corner(B, x, 6.5, sx, 1, .56, EV - .1)
    U.window(B, s * 5.25, 1.45, 6.52, "s", 1.75, 3.15, lights=3, bars=4)
    U.rose(B, s * 5.25, 5.75, 6.52, "s", .36)
    for z in (-.55, 2.0, 4.55):
        if s > 0:
            U.shutters(B, 7.52, 1.45, z, "e", 1.05, 1.65, hole=(z == 2.0), mended=(-2 if z == -.55 else None))
        else:
            U.window(B, -7.52, 1.35, z, "w", 1.05, 2.05, lights=2, bars=4)
    for z in (-1.85, .72, 3.27, 5.85):
        U.buttress(B, s * 7.5, z, out, 3.3, .5, .46)
    BC.door(B, s * 2.97, 0, -1.25, court, 1.1, 2.2, rim=.22)
    U.window(B, s * 2.98, 1.4, 1.9, court, .9, 1.9)


def hall(B):
    EV, RG, zf, zb = 6.2, 10.0, -2.5, -8.5
    wall(B, "stone", (-7.5, zf), (7.5, zf), 0, EV, "s", ref=REF)
    wall(B, "stone", (-7.5, zb), (7.5, zb), 0, EV, "n", ref=REF)
    for s, look in ((-1, "w"), (1, "e")):
        wall(B, "stone", (s * 7.5, zb), (s * 7.5, zf), 0, EV, look, ref=REF, roof=(EV, RG))
        Q.course(B, "stone", *sorted((s * 7.42, s * 7.66)), 0, .55, zb - .12, zf, bevel=.06, ref=REF)
        U.window(B, s * 7.52, 1.7, -5.5, look, 2.1, 4.2, lights=3, bars=5)
        U.rose(B, s * 7.52, 7.75, -5.5, look, .52)
        U.corner(B, s * 7.5, zb, s, -1, .56, EV - .1)
        U.corner(B, s * 7.5, zf, s, 1, .56, EV - .1)
    Q.course(B, "stone", -7.6, 7.6, 0, .55, zb - .16, zb + .08, bevel=.06, ref=REF)
    U.roof(B, "x", -7.5, 7.5, -5.5, 3.0, EV, RG, over=.35)
    for x in (-6, -3, 0, 3, 6):
        U.window(B, x, 1.7, zb - .02, "n", 1.25, 3.6, lights=2, bars=5)
    for x in (-7.1, -4.5, -1.5, 1.5, 4.5, 7.1):
        U.buttress(B, x, zb, "n", 5.5, .62, .58)
    BC.door(B, 0, 0, zf + .03, "s", 1.6, 2.7, rim=.28)
    for s in (-1, 1):
        U.window(B, s * 1.95, 1.9, zf + .02, "s", .95, 2.9)
        x = s * 3.8                                                          # the two slate-capped vents on the ridge
        box(B, "wood", x - .42, x + .42, RG - .5, RG + .85, -5.92, -5.08, ref=1.6)
        for look in "nsew":
            with K.placed(B, Q.at(x, RG + .22, -5.5, look) @ Matrix.Translation((0, -.43, 0))):
                B.box("sw0", (0, 0, .26), (.60, .02, .50))
                for i in range(4):
                    B.box("wood", (0, -.03, .06 + .125 * i), (.60, .10, .025), rotm=Matrix.Rotation(math.radians(38), 3, "X"), orient="long")
        U.spire(B, x, -5.5, .64, RG + .85, RG + 1.75)
        C.sphere(B, "brass", P(x, RG + 1.83, -5.5), (.09, .09, .09), seg=8, rings=6)


def zones():
    return [dict(hit=lambda x, y, z: abs(x) < 2.2 and T0 - .3 < z < T1 + .3, top=TH, foot=TH - 12, round=None),
            dict(hit=lambda x, y, z: True, top=None, foot=-1.2, round=None)]


def build():
    B = W.Builder()
    U.yard(B, -8.45, 8.45, -9.55, 8.1)
    U.paving(B, -1.2, 1.2, 7.1, 8.05)
    U.paving(B, -3, 3, -2.5, 5.3)
    parts = tower(B)
    hall(B)
    for s in (-1, 1):
        wing(B, s)
        U.bench(B, s * 5.25, 7.2, "s")
    for look, (x, z) in {"s": (0, T1), "n": (0, T0), "e": (2, MID), "w": (-2, MID)}.items():               # rain off the string courses
        U.drips(x, 7.72, z, look, 3.4, 1.7)
        U.drips(x, 4.85, z, look, 3.4, 1.1)
    W.lay(B, zones())
    U.wet(B)
    return B, parts, []


if __name__ == "__main__":
    U.main("university", build)
