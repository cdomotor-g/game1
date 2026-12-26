"""The Labyrinth's rooms (docs/art/sheets/labyrinth-maze.md): square blocks of stone that fit any way round, dealt afresh every game by docs/js/labyrinth.js.

    blender --background --python tools/blender/build_labyrinth.py -- [--out PATH]

A cell is 5 m, its room 3.5 m, its walls 3 m high; every open side ends in the same low doorway, so any may stand by any. Each piece is centred on its cell
with its floor at y = 0. The sides that are open, before it is turned (s is towards the gate):
    straight s n    broken s n (a wall has fallen)    corner s e    tee s e w    dead s    stair s, and n 2 m lower    chamber s (15 m, three cells by three)
Nodes: room_<piece>, roof_<piece> (its ceiling, so that a plan can be looked at from above), and the loose things the game sets out:
    torch (its back on the wall, looking +z), jars, jar, hay, stones.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C          # noqa: E402
import build_house as bh    # noqa: E402
import round_kit as K       # noqa: E402
import castle_kit as Q      # noqa: E402
import build_observatory_interior as oi  # noqa: E402
import build_castle_interior as ci       # noqa: E402
import labyrinth_kit as L   # noqa: E402

bh.rng.seed(1700)
rng = bh.rng
P, box, quad, wall, flat = Q.P, Q.box, Q.quad, L.wall, L.flat
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "world", "models", "labyrinth", "pieces.glb"))
E, R, H = 2.5, 1.75, 3.0                 # half a cell, half its room, how high
DW, DH, DD = 1.25, 2.45, 0.30            # half a doorway, its height, how deep this block's half of it is
BASE = -0.35
DIR = {"s": (0, 1), "n": (0, -1), "e": (1, 0), "w": (-1, 0)}
FACES = {"s": "n", "n": "s", "e": "w", "w": "e"}          # the wall on that side looks back into the room


def turn(side):
    """Plan points (across, y, out) of a doorway on `side` to plan (x, y, z)."""
    dx, dz = DIR[side]
    return lambda a, y, o: (dx * o + dz * a, y, dz * o - dx * a)


def rect(side, a0, a1, o0, o1):
    f = turn(side)
    (xa, _, za), (xb, _, zb) = f(a0, 0, o0), f(a1, 0, o1)
    return min(xa, xb), max(xa, xb), min(za, zb), max(za, zb)


def doorway(B, side, edge=E, y=0.0, top=H, lintel=True):
    """This block's half of the way through: two thick jambs, a dark timber across them, stone above."""
    for s in (-1, 1):
        x0, x1, z0, z1 = rect(side, s * DW, s * (R + .02), edge - DD, edge + .024)   # its chamfer is lost in the next block's, or the join shows as a bright line
        n = 4
        for i in range(n):                                                # great squared stones, not quite true
            j = .018 * (rng.random() - .5)
            box(B, "dress", x0 + j, x1 + j, y + DH * i / n, y + DH * (i + 1) / n - .006, z0 + j, z1 + j, bevel=.022, edges="all", ref=L.M)
    x0, x1, z0, z1 = rect(side, -R - .02, R + .02, edge - DD + .02, edge + .016)
    box(B, "beam", x0, x1, y + DH, y + DH + .20, z0, z1, orient="long", bevel=.015, ref=1.6)
    box(B, "dress", x0, x1, y + DH + .20, top, z0, z1, ref=L.M)


def arm(B, side, y=0.0, top=H, floor=True):
    """From the room's square out to its doorway."""
    for s in (-1, 1):
        f = turn(side)
        (xa, _, za), (xb, _, zb) = f(s * R, 0, R), f(s * R, 0, E - DD)
        look = {(1, 0): "w", (-1, 0): "e", (0, 1): "n", (0, -1): "s"}[tuple(int(round(v)) for v in (f(s, 0, 0)[0], f(s, 0, 0)[2]))]
        wall(B, rng, (xa, za), (xb, zb), y, top, look)
    if floor:
        flat(B, "paving", *rect(side, -R, R, R, E), y)


def block(B, open_sides, top=H, base=BASE, edge=E, low=()):
    """The outside of the block and the flat tops of its walls: what you see when the ceilings are off."""
    for s, (dx, dz) in DIR.items():
        a, b = ((-edge, dz * edge), (edge, dz * edge)) if dz else ((dx * edge, -edge), (dx * edge, edge))
        holes = []
        if s in open_sides:
            y = low[s] if s in low else 0.0
            holes = [(edge - DW, edge + DW, y, y + DH)]
        Q.wall(B, "stone_c", a, b, base, top, s, ref=L.M, holes=holes, off=a[0] if dz else a[1], step=1)


def caps(B, open_sides, top=H):
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sorted((sx * R, sx * E)), sorted((sz * R, sz * E))
            flat(B, "dress", *x, *z, top)
    for s in DIR:
        if s not in open_sides:
            flat(B, "dress", *rect(s, -R, R, R, E), top)


def ceiling(T, sides, y=H, beams=2):
    flat(T, "slabs", -R, R, -R, R, y, up=False)
    for s in sides:
        flat(T, "slabs", *rect(s, -R, R, R, E), y, up=False)
    for i in range(beams):
        z = -R + 2 * R * (i + .5) / beams
        box(T, "beam", -R - .05, R + .05, y - .17, y, z - .10, z + .10, orient="long", bevel=.012, ref=1.7)


def room(B, T, sides, holes=None):
    flat(B, "paving", -R, R, -R, R, 0)
    for s in DIR:
        if s in sides:
            arm(B, s)
            doorway(B, s)
        else:
            dx, dz = DIR[s]
            a, b = ((-R, dz * R), (R, dz * R)) if dz else ((dx * R, -R), (dx * R, R))
            wall(B, rng, a, b, 0, H, FACES[s], holes=(holes or {}).get(s, ()))
    caps(B, sides)
    block(B, sides)
    ceiling(T, sides)


def straight(B, T):
    room(B, T, "sn")


def corner(B, T):
    room(B, T, "se")


def tee(B, T):
    room(B, T, "sew")


def dead(B, T):
    room(B, T, "s")


def broken(B, T):
    """A stretch of the wall has come down, and the hill has come in behind it."""
    hs = [(.45, .95, 1.15, 2.15), (.95, 1.55, .55, 2.6), (1.55, 2.2, .30, 2.45), (2.2, 2.65, .70, 2.0), (2.65, 3.0, 1.5, 1.95)]
    room(B, T, "sn", {"e": hs})
    L.broken(B, "w", R, -R, hs, deep=.6)
    for z, r in ((-.5, .55), (.15, .62)):
        C.sphere(B, "earth", P(R + .12, .30, z), (.55, r, .62), seg=10, rings=6, ref=1.4)
    L.rubble(B, rng, R - .25, -.1, .95, 20, big=.44, up=.75)
    L.rubble(B, rng, R - .75, .35, .85, 7, big=.26, up=.05)


def stair(B, T):
    """Ten broad steps down between two red columns."""
    D = 2.0
    zt, zb = 1.45, -1.55
    flat(B, "paving", -R, R, zt, E, 0)
    flat(B, "paving", -R, R, -E, zb, -D)
    Q.stair(B, "dress", "z", zt, zb, -R, R, 0, -D, 10, ref=L.M)
    for s in (-1, 1):
        wall(B, rng, (s * R, -E + DD), (s * R, E - DD), -D, H, "w" if s > 0 else "e")
        L.column(B, s * (R - .34), 0, 1.80, 2.72, r=.155)
    doorway(B, "s")
    doorway(B, "n", y=-D, top=H)
    box(B, "beam", -R, R, 2.72, H, 1.62, 1.98, orient="long", bevel=.015, ref=1.6)
    caps(B, "sn")
    block(B, "sn", base=BASE - D, low={"n": -D})
    # the ceiling comes down with the steps, in three great slabs
    steps = [(E, .55, H), (.55, -.65, H - 2 / 3), (-.65, -E, H - 4 / 3)]
    for a, b, y in steps:
        flat(T, "slabs", -R, R, b, a, y, up=False)
        if b > -E:
            box(T, "beam", -R - .05, R + .05, y - 2 / 3 - .16, y - 2 / 3 + .06, b - .12, b + .12, orient="long", bevel=.012, ref=1.7)
            quad(T, "dress", [(-R, y - 2 / 3, b), (R, y - 2 / 3, b), (R, y, b), (-R, y, b)], (0, 0, 1), ref=L.M)


def chamber(B, T):
    """The round room: curved walls under a corbelled dome, the low stone block, straw. He stands in the clear middle, facing the only way in."""
    S, r = 7.5, 6.0
    gap = math.degrees(math.asin(R / r))
    L.arc_wall(B, rng, (0, 0), r, -90 + gap, 270 - gap, 0, H)
    zc = r * math.cos(math.radians(gap))
    for s in (-1, 1):
        wall(B, rng, (s * R, zc), (s * R, S - DD), 0, H, "w" if s > 0 else "e")
        L.column(B, s * (R + .42), 0, zc - .62, H, r=.17)
    doorway(B, "s", edge=S)
    flat(B, "paving", -r, r, -r, zc - .3, 0)                          # its corners are under the walls
    flat(B, "paving", -R, R, zc - .3, S, 0)
    # the block's outside, and the top of its walls, cut round
    block(B, "s", edge=S)
    m = 36
    for i in range(m):
        a, b = 2 * math.pi * i / m - math.pi / 2, 2 * math.pi * (i + 1) / m - math.pi / 2
        ps = []
        for t in (a, b):
            c, s = math.cos(t), math.sin(t)
            k = S / max(abs(c), abs(s))
            ps.append(((r * c, H, -r * s), (k * c, H, -k * s)))
        mid = (a + b) / 2
        if abs(math.cos(mid)) * r < R and math.sin(mid) < 0:
            continue
        poly = [ps[0][0], ps[0][1]]
        ca, cb = (math.cos(a), math.sin(a)), (math.cos(b), math.sin(b))
        if (abs(ca[0]) > abs(ca[1]) + 1e-6) != (abs(cb[0]) > abs(cb[1]) + 1e-6) and abs(abs(ca[0]) - abs(ca[1])) > 1e-6 and abs(abs(cb[0]) - abs(cb[1])) > 1e-6:
            poly.append((math.copysign(S, math.cos(mid)), H, -math.copysign(S, math.sin(mid))))
        poly += [ps[1][1], ps[1][0]]
        quad(B, "dress", poly, (0, 1, 0), ref=L.M)
    for s in (-1, 1):                                                     # and beside the way in, where the ring stops short of it
        t = math.radians(20)
        quad(B, "dress", [(s * R, H, zc), (s * r * math.sin(t), H, r * math.cos(t)), (s * S * math.tan(t), H, S), (s * R, H, S)], (0, 1, 0), ref=L.M)
    # the low stone block, on a foot, with a worn rim
    with K.placed(B, Matrix.Translation(P(0, 0, -2.5))):
        for pr in ([(1.16, 0), (1.16, .10)], [(1.16, .10), (.88, .18), (.86, .40), (1.20, .52)], [(1.20, .52), (1.24, .56), (1.24, .70), (1.19, .745)], [(1.19, .745), (.98, .745)], [(.98, .745), (.94, .70), (0, .70)]):
            K.round_wall(B, "dress", (0, 0), pr, n=28, ref=L.M, dv=1, smooth=False)
    # straw: trodden thin round the block and heaped against the wall behind it
    for x, z, a, b, h in ((-1.9, -2.9, 1.0, .9, .10), (1.9, -2.7, .95, 1.0, .10), (-.6, -4.1, 1.5, .7, .14), (1.5, -3.9, 1.0, .7, .12),
                          (-2.0, -4.6, 1.1, .85, .42), (-.7, -5.0, 1.25, .75, .55), (.6, -4.95, 1.05, .7, .38), (3.3, -3.8, .95, .9, .30)):
        heap(B, x, z, a, b, h)
    wisps(B, 0, -2.6, 3.4, 420)
    # the dome: rings of stone, each standing in a little over the one below
    rr, y = r, H
    k = 0
    while rr > .9:
        nxt = 6.0 * math.sqrt(max(0, 1 - ((y + .62 - H) / 5.1) ** 1.7))
        nxt = max(.75, min(rr - .10, nxt))
        L.arc_wall(T, rng, (0, 0), nxt, 0, 360, y, y + .62)
        n = 40
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            quad(T, "dress", [(rr * math.cos(a), y, rr * math.sin(a)), (rr * math.cos(b), y, rr * math.sin(b)), (nxt * math.cos(b), y, nxt * math.sin(b)), (nxt * math.cos(a), y, nxt * math.sin(a))], (0, -1, 0), ref=L.M)
        rr, y, k = nxt, y + .62, k + 1
    K.disc(T, "dress", (0, 0), rr, y, n=24, up=False, ref=L.M)
    flat(T, "slabs", -R, R, zc - .02, S, H, up=False)


def heap(B, x, z, a, b, h):
    """A heap of straw, ragged at the foot and lumpy on top: no two alike."""
    n, m, o = 22, 6, rng.random() * 40
    ring = []
    for j in range(m + 1):
        q, row = j / m, []
        for i in range(n):
            t = 2 * math.pi * i / n
            k = q * (1 + .34 * (bh.vnoise3(Vector((math.cos(t) * 2 + o, math.sin(t) * 2, 0)), 1.0) - .5) * 2 + (.12 * (rng.random() - .5) if j == m else 0))
            y = h * (1 - q ** 1.7) * (.72 + .56 * bh.vnoise3(Vector((x + k * a * math.cos(t) + o, z + k * b * math.sin(t), 5)), .28))
            row.append(B.bm.verts.new(P(x + k * a * math.cos(t), y if j < m else -.01, z + k * b * math.sin(t))))
            if j == 0:
                row = row * n
                break
        ring.append(row)
    fs = []
    for j in range(m):
        for i in range(n):
            e = (i + 1) % n
            vs = [ring[j][i], ring[j + 1][i], ring[j + 1][e], ring[j][e]] if j else [ring[0][0], ring[1][i], ring[1][e]]
            f = B.quad(vs, Vector((0, 0, 1)))
            f.smooth = True
            fs.append(f)
    B.assign(fs, "straw", ref=.7)


def wisps(B, x, z, r, n):
    """Loose straws on the floor."""
    for _ in range(n):
        t, q, s = rng.random() * 6.3, r * math.sqrt(rng.random()), .10 + .16 * rng.random()
        cx, cz, a = x + q * math.cos(t), z + q * math.sin(t), rng.random() * 3.2
        dx, dz = math.cos(a) * s, math.sin(a) * s
        nx, nz = -math.sin(a) * .011, math.cos(a) * .011
        quad(B, "straw", [(cx - dx - nx, .02, cz - dz - nz), (cx + dx - nx, .02, cz + dz - nz), (cx + dx + nx, .02, cz + dz + nz), (cx - dx + nx, .02, cz - dz + nz)], (0, 1, 0), ref=.6)


def torch():
    """A bronze torch in a bronze arm, its back on the wall at the origin, looking +z."""
    B = C.Builder()
    B.box("bronze", (0, -.02, 0), (.13, .04, .34), bevel=.014, edges="all", ref=.5)
    for s in (-1, 1):
        C.sphere(B, "bronze", (0, -.045, s * .12), (.022, .016, .022), seg=6, rings=4, ref=.4)
    B.beam((0, -.03, -.06), (0, -.24, .02), .035, .045, tile="bronze", bevel=0)
    oi.torus(B, "bronze", (0, -.27, .02), (0, -.12, 1), .058, .014, n=12, m=5)
    M = oi.along((0, -.245, -.34), (0, -.09, 1))
    oi.lathe(B, "bronze", M, [(0, 0), (.022, .015), (.030, .20), (.040, .36), (.050, .44), (.095, .58), (.105, .60)], n=12, ref=.5, dv=1)
    oi.lathe(B, "sw0", M, [(.098, .60), (.06, .55), (0, .55)], n=12, dv=1, inward=False)
    for i in range(6):
        a = 2 * math.pi * i / 6
        with K.placed(B, M):
            B.beam((.052 * math.cos(a), .052 * math.sin(a), .45), (.112 * math.cos(a), .112 * math.sin(a), .66), .010, .018, tile="bronze", bevel=0)
    return B


def props():
    out = {"torch": torch()}
    B = C.Builder()
    L.jar(B, 0, 0, 0, 1.2)
    L.jar(B, -.72, 0, .16, .92)
    L.jar(B, -.22, 0, .62, .60, bands=False)
    out["jars"] = B
    B = C.Builder()
    L.jar(B, 0, 0, 0, 1.05)
    out["jar"] = B
    B = C.Builder()
    for x, z, a, b, h in ((0, 0, .72, .60, .52), (.42, .18, .48, .42, .30), (-.40, .22, .50, .40, .26)):
        heap(B, x, z, a * 1.25, b * 1.25, h)
    wisps(B, 0, .3, 1.15, 26)
    out["hay"] = B
    B = C.Builder()
    L.rubble(B, rng, 0, 0, .62, 10, big=.36, up=.35)
    out["stones"] = B
    return {k: (b, (0, 0, 0)) for k, b in out.items()}


PIECES = {"straight": straight, "broken": broken, "corner": corner, "tee": tee, "dead": dead, "stair": stair, "chamber": chamber}


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(L.TILES, L.SWATCHES, scale=4)
    bh.INSET = 6
    arr = C.atlas(L.textures())
    ci.METAL = ("bronze",)
    rooms, parts = {}, props()
    for name, fn in PIECES.items():
        B, T = C.Builder(), C.Builder()
        fn(B, T)
        rooms[name] = B
        parts["roof_" + name] = (T, (0, 0, 0))
    ci.shade(rooms, parts)
    tris = ci.export(rooms, {}, parts, [], out, arr)
    print("PIECES_TRIANGLES", tris)
    print("PIECES_BYTES", os.path.getsize(out))


if __name__ == "__main__":
    main()
