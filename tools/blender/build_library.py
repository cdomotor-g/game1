"""The Library, from outside (docs/art/sheets/library.md): an eight-sided reading room under a green copper dome, a low wing each side, a story corner
with a chimney at the back and a gabled porch, in the middle castle's stone, slate and red doors (college_kit.py). Age: established: added for the University's books, in daily use for fifty years, long enough for copper to go green.

    blender --background --python tools/blender/build_library.py -- [--out PATH]          (default: tools/blender/staged/library.glb)

Nodes that move: door-l, door-r (the porch doors). Marker: smoke_point (the chimney).
"""
import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import college_kit as U     # noqa: E402
from college_kit import C, K, P, Q, REF, W, box, wall     # noqa: E402

AP, TOP = 5.0, 7.5                        # the reading room: middle to wall, wall height
R8 = AP / math.cos(math.pi / 8)
ROT = math.pi / 8


def face(k, y=0.0, off=0.0):
    """A frame on the k-th wall of the eight (0 is the front, going round to the right), looking out."""
    a = math.radians(-90 + 45 * k)
    return K.facing((math.cos(a) * (AP + off), math.sin(a) * (AP + off), y), -90 + 45 * k)


def eight(B, tile, prof, **k):
    return K.round_wall(B, tile, (0, 0), prof, n=8, ref=REF, smooth=False, rot=ROT, **k)


def reading_room(B):
    half = AP * math.tan(math.pi / 8)
    for k in range(8):
        M = face(k)
        a, b = M @ Vector((-half, 0, 0)), M @ Vector((half, 0, 0))
        K.flat_wall(B, "stone", a, b, 0, TOP, M.to_3x3() @ Vector((0, -1, 0)), ref=REF, step=1, off=REF / 2 - half)
        for y0, y1, o in ((0, .58, .14), (4.42, 4.66, .12), (TOP - .30, TOP - .08, .16), (TOP - .08, TOP + .16, .32)):      # foot, string course, cornice
            L = 2 * (half + o * math.tan(math.pi / 8))
            n = 4
            with K.placed(B, M):
                for i in range(n):
                    B.box("stone", (-L / 2 + L * (i + .5) / n, -o / 2 + .03, (y0 + y1) / 2), (L / n - .006, o + .06, y1 - y0), bevel=.02, ref=2.4)
    for k in range(8):                                                       # long-and-short stones up each corner, and a stone ball on it
        a = ROT + math.pi / 4 * k
        for y0, y1 in ((.58, 4.42), (4.66, TOP - .3)):
            n = round((y1 - y0) / .42)
            for i in range(n):
                w = .74 if i % 2 else .52
                B.box("stone", ((R8 - .12) * math.cos(a), (R8 - .12) * math.sin(a), y0 + (y1 - y0) * (i + .5) / n), (.36, w, (y1 - y0) / n - .012), rotm=Matrix.Rotation(a, 3, "Z"), ref=2.4)
        c = Vector(((R8 + .06) * math.cos(a), (R8 + .06) * math.sin(a), 0))
        B.box("stone", c + Vector((0, 0, TOP + .42)), (.44, .44, .54), rotm=Matrix.Rotation(a, 3, "Z"), bevel=.03, ref=2.4)
        B.box("stone", c + Vector((0, 0, TOP + .73)), (.54, .54, .10), rotm=Matrix.Rotation(a, 3, "Z"), bevel=.02, ref=2.4)
        C.sphere(B, "dress", c + Vector((0, 0, TOP + .97)), (.22, .22, .22), seg=12, rings=8, ref=2.0)
    for k in range(8):                                                       # a low wall between them
        with K.placed(B, face(k, TOP + .16, -.05)):
            for i in range(4):
                L = 2 * half - .3
                B.box("stone", (-L / 2 + L * (i + .5) / 4, .1, .20), (L / 4 - .008, .24, .40), ref=2.4)
                B.box("stone", (-L / 2 + L * (i + .5) / 4, .1, .44), (L / 4 - .006, .34, .10), bevel=.02, ref=2.4)
    for k in range(8):
        U.window(B, 0, 0, 0, "s", 1.7, 2.25, kind="round", lights=3, bars=3, at=face(k, 4.92, .02))
        if k % 2:
            U.window(B, 0, 0, 0, "s", 1.5, 2.55, kind="round", lights=3, bars=4, at=face(k, 1.35, .02))


def dome(B):
    r = R8 * .955
    y0, H = TOP + .30, 4.15
    prof = [(r + .10, y0 - .1), (r + .10, y0 + .30), (r, y0 + .36)]
    eight(B, "copper", prof)
    arc = [(r * math.cos(t), y0 + .36 + H * math.sin(t)) for t in (math.radians(74 * i / 9) for i in range(10))]
    eight(B, "copper", arc, dv=1.2)
    for k in range(8):
        for j, wd in ((0, .15), (1 / 3, .055), (2 / 3, .055)):               # a heavy rib on each corner, two standing seams on each side
            a, b = ROT + math.pi / 4 * k, ROT + math.pi / 4 * (k + 1)
            ps = []
            for q, y in arc:
                p = Vector((q * math.cos(a), q * math.sin(a), y)).lerp(Vector((q * math.cos(b), q * math.sin(b), y)), j)
                ps.append(p + Vector((p.x, p.y, 0)).normalized() * .02 + Vector((0, 0, .02)))
            for p, q in zip(ps, ps[1:]):
                B.beam(p, q, wd, wd, tile="copper", bevel=0)
    # the glazed lantern on top, its copper cap and the brass book
    q, y = arc[-1]
    eight(B, "dress", [(q + .16, y - .14), (q + .16, y + .14), (0, y + .14)], dv=.5)
    y += .14
    eight(B, "sw2", [(1.0, y), (1.0, y + 1.5)])
    for k in range(8):
        a = ROT + math.pi / 4 * k
        B.box("stone", (1.05 * math.cos(a), 1.05 * math.sin(a), y + .75), (.17, .20, 1.5), rotm=Matrix.Rotation(a, 3, "Z"), ref=2.4)
        m = a + math.pi / 8
        B.box("sw1", (.95 * math.cos(m), .95 * math.sin(m), y + .75), (.05, .035, 1.5), rotm=Matrix.Rotation(m, 3, "Z"))
        B.box("sw1", (.95 * math.cos(m), .95 * math.sin(m), y + .85), (.05, .72, .035), rotm=Matrix.Rotation(m, 3, "Z"))
    y += 1.5
    eight(B, "dress", [(1.12, y - .02), (1.32, y + .10), (1.32, y + .22), (1.2, y + .22)], dv=.5)
    eight(B, "copper", [(1.30, y + .20), (1.02, y + .62), (.55, y + .98), (.12, y + 1.16), (0, y + 1.17)], dv=.6)
    C.sphere(B, "brass", (0, 0, y + 1.32), (.19, .19, .19), seg=12, rings=8)
    C.frustum(B, "brass", (0, 0, y + 1.4), (0, 0, y + 1.9), .05, .04, n=6)
    for s in (1, -1):
        U.book(B, .50, .62, tile="brass", lines=(s == 1), at=Matrix.Translation((0, 0, y + 1.86)) @ Matrix.Rotation(0 if s == 1 else math.pi, 4, "Z"))


def wing(B, s):
    x0, x1 = sorted((s * 4.6, s * 9.4))
    EV, RG, hz = 3.0, 4.55, 2.6
    out = "e" if s > 0 else "w"
    for z, look in ((hz, "s"), (-hz, "n")):
        q = 1 if z > 0 else -1
        wall(B, "stone", (x0, z), (x1, z), 0, EV, look, ref=REF)
        Q.course(B, "stone", *sorted((s * 5.0, s * 9.5)), 0, .5, *sorted((z - q * .1, z + q * .12)), bevel=.05, ref=REF)
        U.corner(B, s * 9.4, z, s, q, .5, EV - .05)
    wall(B, "stone", (s * 9.4, -hz), (s * 9.4, hz), 0, EV, out, ref=REF, roof=(EV, RG))
    Q.course(B, "stone", *sorted((s * 9.32, s * 9.54)), 0, .5, -hz - .1, hz + .1, bevel=.05, ref=REF)
    U.roof(B, "x", *sorted((s * 4.4, s * 9.4)), 0, hz, EV, RG, over=.34)
    for x in (6.45, 8.25):
        U.window(B, s * x, 1.05, hz + .02, "s", .95, 1.65, kind="round", lights=2, bars=4, rim=.20)
    if s < 0:                                                                # the copy room wants light; the map room keeps its walls for maps
        U.window(B, -9.42, 1.05, 0, "w", 1.6, 2.3, kind="round", lights=3, bars=4)
        for x in (6.45, 8.25):
            U.window(B, s * x, 1.05, -hz - .02, "n", .95, 1.65, kind="round", lights=2, bars=4, rim=.20)
    else:
        U.rose(B, 9.42, 2.75, 0, "e", .46)


def story_corner(B):
    EV, RG = 3.0, 4.55
    for s, look in ((-1, "w"), (1, "e")):
        wall(B, "stone", (s * 2.5, -8.6), (s * 2.5, -4.6), 0, EV, look, ref=REF)
        Q.course(B, "stone", *sorted((s * 2.42, s * 2.62)), 0, .5, -8.7, -4.9, bevel=.05, ref=REF)
        U.window(B, s * 2.52, 1.05, -6.85, look, 1.3, 1.75, kind="round", lights=2, bars=4, rim=.20)
        U.corner(B, s * 2.5, -8.6, s, -1, .5, EV - .05)
        Q.course(B, "stone", *sorted((s * .9, s * 2.6)), 0, .5, -8.72, -8.5, bevel=.05, ref=REF)
    wall(B, "stone", (-2.5, -8.6), (2.5, -8.6), 0, EV, "n", ref=REF, roof=(EV, RG))
    U.roof(B, "z", -8.6, -4.4, 0, 2.5, EV, RG, over=.34)
    # the chimney: a broad breast, sloping shoulders, a stack with two pots
    for i in range(6):
        w = .92 + (.03 if i % 2 else 0)
        box(B, "stone", -w, 0, .55 * i, .55 * (i + 1) - .01, -9.12, -8.4, ref=2.4)
        box(B, "stone", 0, w, .55 * i, .55 * (i + 1) - .01, -9.12, -8.4, ref=2.4)
    C.prism(B, "dress", [(-.92, 3.3), (.92, 3.3), (.55, 4.0), (-.55, 4.0)], 8.4, 9.12, ref=2.4)
    for i in range(5):
        a, b = 3.95 + .5 * i, 3.95 + .5 * (i + 1) - .01
        for q in ((-.55, .12 if i % 2 else -.12), (.12 if i % 2 else -.12, .55)):
            box(B, "stone", *q, a, b, -9.10, -8.42, ref=2.4)
    box(B, "stone", -.68, .68, 6.42, 6.66, -9.22, -8.30, bevel=.04, ref=2.4)
    for x in (-.27, .27):
        K.round_wall(B, "sw5", (x, 8.76), [(.20, 6.64), (.165, 7.08), (.215, 7.11), (.215, 7.22), (.13, 7.22), (.12, 6.9)], n=12, smooth=False)
        K.disc(B, "sw0", (x, 8.76), .125, 7.08, n=10)


def porch(B):
    EV, RG, zf = 3.35, 4.75, 7.0
    for s, look in ((-1, "w"), (1, "e")):
        wall(B, "stone", (s * 1.9, 4.8), (s * 1.9, zf), 0, EV, look, ref=REF)
        Q.course(B, "stone", *sorted((s * 1.82, s * 2.02)), 0, .5, 4.9, zf + .1, bevel=.05, ref=REF)
        Q.course(B, "stone", *sorted((s * 1.42, s * 2.02)), 0, .5, zf - .1, zf + .12, bevel=.05, ref=REF)
        U.corner(B, s * 1.9, zf, s, 1, .5, EV - .05, a=.36, b=.22)
        U.lantern(B, s * 1.56, 2.45, zf + .04, "s")
        x, z = s * 2.95, 7.45                                                # a clipped bush in a stone tub
        K.round_wall(B, "dress", (x, -z), [(.34, 0), (.34, .10), (.30, .14), (.38, .50), (.44, .53), (.44, .62), (.36, .62), (.34, .54), (0, .54)], n=14, ref=2.0, smooth=False)
        C.sphere(B, "leaf", P(x, 1.02, z), (.50, .50, .52), seg=14, rings=10, ref=1.2)
    wall(B, "stone", (-1.9, zf), (1.9, zf), 0, EV, "s", ref=REF, roof=(EV, RG))
    U.roof(B, "z", 4.4, zf, 0, 1.9, EV, RG, over=.30)
    parts = U.leaves(B, 0, .12, zf + .02, "s", 1.8, 2.65, rim=.28, step=False)
    U.book(B, .58, .62, at=Q.at(0, 3.36, zf + .03, "s"))
    box(B, "stone", -.72, .72, 3.22, 3.36, zf - .05, zf + .30, bevel=.03, ref=2.4)
    for w, y0, y1, z in ((3.0, 0, .12, 7.95), (2.5, .12, .22, 7.5)):
        Q.course(B, "stone", -w / 2, w / 2, y0, y1, 6.95, z, bevel=.02, ref=2.4)
    return parts


def zones():
    return [dict(hit=lambda x, y, z: math.hypot(x, z) < 5.45 and y < TOP + .01 and abs(x * math.cos(round(math.atan2(z, x) / (math.pi / 4)) * math.pi / 4) + z * math.sin(round(math.atan2(z, x) / (math.pi / 4)) * math.pi / 4) - AP) < .02, top=TOP, foot=TOP - 9, round=None, moss=False),
            dict(hit=lambda x, y, z: True, top=None, foot=-1.2, round=None, moss=False)]


def build():
    B = W.Builder()
    U.yard(B, -10.3, 10.3, -9.9, 8.6)
    U.paving(B, -1.2, 1.2, 7.9, 8.55)
    reading_room(B)
    dome(B)
    for s in (-1, 1):
        wing(B, s)
    story_corner(B)
    parts = porch(B)
    for k in range(8):
        U.drips(0, 0, 0, None, 3.6, 1.1, at=face(k, 4.42))
    U.SOOT.append((0, 8.76, 6.7, .95))
    U.RUNOFF.append((0, 0, TOP + .3, 6.2))
    W.lay(B, zones())
    U.wet(B)
    U.seams(B)
    return B, parts, [("smoke_point", tuple(P(0, 7.4, -8.76)))]


if __name__ == "__main__":
    U.main("library", build, wear=0.75)
