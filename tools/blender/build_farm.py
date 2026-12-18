"""The Farm (building id "farm"), built to its look sheet and spec: docs/art/sheets/farm.png and farm.md.

    blender --background --python tools/blender/build_farm.py -- [--out PATH]

A long one-storey longhouse and nothing else (no chimney, no cart shed). Weathered vertical oak planks; a low plinth of
field stones all round; the front gable is vertical planks to the peak with a centred rust-red plank door in a squared frame
and one flat stone step, no other opening; the back gable is vertical planks to the peak, no openings. On the right-hand
long side, in the middle, a pair of wide plank wagon doors with iron strap hinges under their own small thatched gable that
rises from the main roof, and one small shuttered window on each side of them. On the left-hand long side one small
shuttered window in the front half. Steep golden straw thatch, eaves low over the long walls, crossed ridge rods along the
ridge and on the wagon-door gable.

Built like the timber house: modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the
door gable is the front (glTF +z). Centred on its footprint: `walls` is [gable width, length].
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

bh.rng.seed(67)
rng = bh.rng

# ---- the longhouse: 11.5 m long, 4.25 m across the gables (the width the tile's waist allows), one storey
bh.W, bh.D = 11.5, 4.25
bh.HW, bh.HD = bh.W / 2, bh.D / 2
bh.WALL_Z0 = 0.30
bh.WALL_H = 2.5
bh.PITCH = 1.28
bh.EAVE = 0.55
bh.GABLE = 0.35
bh.ROOF_HW = bh.HD + bh.EAVE
bh.ZE = bh.WALL_H - bh.EAVE * bh.PITCH
bh.ZA = bh.ZE + bh.ROOF_HW * bh.PITCH
bh.XL = bh.HW + bh.GABLE
W, D, HW, HD = bh.W, bh.D, bh.HW, bh.HD
Z0, ZH, PITCH, ZA = bh.WALL_Z0, bh.WALL_H, bh.PITCH, bh.ZA

CROWN = 0.025                   # how far a plank's crown stands out of the joint
DORMER_X = 0.0                  # the wagon-door gable, in the middle of the right-hand long side
DORMER_HALF = 1.55              # half its width
DORMER_PITCH = 1.0
DORMER_FRONT = HD + 0.12        # its gable face, a little proud of the wall

TILES = {
    "planks": (0, 256, 256, 512),
    "wood": (256, 256, 512, 512),
    "thatch": (0, 0, 256, 256),
    "stone": (256, 128, 512, 256),
}
PAL = C.palette("farm")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark
    (0.15, 0.15, 0.17),      # 1 iron
    (0.13, 0.16, 0.16),      # 2 window glass, slate
    PAL["door"]["base"],     # 3 door red, from the palette
    PAL["door"]["dark"],     # 4 door red, darker
]
# the straw cards and the thatch use the palette's straw colours: old (dark), golden (base) and bleached (light) strands
bh.THATCH_DARK = np.array(PAL["thatch"]["dark"])
bh.THATCH_LIGHT = np.array(PAL["thatch"]["base"])
bh.THATCH_BLEACH = np.array(PAL["thatch"]["light"])


# ------------------------------------------------------------------ walls
def plank_wall(B, p0, p1, nplanks, top_fn, want, z0=Z0):
    """A wall of vertical planks from p0 to p1 (a horizontal line, z ignored): every plank is a groove column and a
    crown column, so each board is a real bulge. `top_fn(u)` is the height of the top edge, u from 0 to 1 along the wall.
    Each board samples one board of the plank texture, so the grain runs up and down it."""
    p0, p1, want = Vector(p0), Vector(p1), Vector(want)
    u0, v0, u1, v1 = bh.tile_uv_rect("planks")
    cols = []
    for i in range(2 * nplanks + 1):
        u = i / (2 * nplanks)
        base = p0.lerp(p1, u)
        inner = 0 < i < 2 * nplanks
        off = (CROWN if i % 2 else 0.0) + (rng.uniform(-0.006, 0.006) if inner else 0.0)
        pos = Vector((base.x, base.y, 0)) + want * off
        bot = B.bm.verts.new((pos.x, pos.y, z0))
        top = B.bm.verts.new((pos.x, pos.y, top_fn(u) + (rng.uniform(-0.01, 0.01) if inner else 0.0)))
        cols.append((bot, top))
    faces = []
    board = {}
    for i in range(2 * nplanks):
        k = i // 2
        if k not in board:
            board[k] = (rng.randrange(15) / 16.0, rng.random() < 0.5, rng.random() * 0.4)
        bu, flip, bv = board[k]
        q = B.quad([cols[i][0], cols[i + 1][0], cols[i + 1][1], cols[i][1]], want)
        for l in q.loops:
            idx = i if (l.vert is cols[i][0] or l.vert is cols[i][1]) else i + 1
            fu = (idx - 2 * k) / 2.0
            uu = bu + 0.0625 * ((1 - fu) if flip else fu)
            vv = bv + min(0.6, (l.vert.co.z - z0) / 5.0)
            l[B.uv].uv = (u0 + uu * (u1 - u0), v0 + min(1.0, vv) * (v1 - v0))
        q[B.kind] = bh.KIND["planks"]
        faces.append(q)
    return faces


def walls(B):
    # the two gables: planks to the peak
    for sx in (-1, 1):
        x = sx * HW
        p0, p1 = (x, -HD, 0), (x, HD, 0)
        plank_wall(B, p0, p1, 15, lambda u: ZH + (HD - abs(-HD + 2 * HD * u)) * PITCH, (sx, 0, 0))
    # the long walls
    n = int(W / 0.30)
    plank_wall(B, (-HW, HD, 0), (HW, HD, 0), n, lambda u: ZH, (0, 1, 0))
    plank_wall(B, (HW, -HD, 0), (-HW, -HD, 0), n, lambda u: ZH, (0, -1, 0))
    # corner posts, squared, to the eaves
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * HW, sy * HD, (Z0 + ZH + 0.06) / 2), (0.2, 0.2, ZH - Z0 + 0.06), bevel=0.02, orient="long", ends=True, ref=1.0)
    # horizontal rails near the foot and under the eaves, all round
    for sy in (-1, 1):
        for z in (0.45, ZH - 0.12):
            B.box("wood", (0, sy * (HD + 0.045), z), (W + 0.4, 0.08, 0.14), bevel=0.012, orient="long", ends=True)
    for sx in (-1, 1):
        for z in (0.45, ZH - 0.12):
            B.box("wood", (sx * (HW + 0.045), 0, z), (0.08, D + 0.4, 0.14), bevel=0.012, orient="long", ends=True)
        # barge boards up the gable edges
        for sy in (-1, 1):
            B.beam((sx * (HW + 0.05), sy * (HD + 0.08), ZH - 0.12), (sx * (HW + 0.05), 0.0, ZA + 0.04), 0.07, 0.17, bevel=0.01)


def plinth(B):
    """A low plinth of field stones all round, with a few larger stones set in it."""
    h = Z0 + 0.02
    for sy in (-1, 1):
        B.box("stone", (0, sy * (HD + 0.05), h / 2), (W + 0.3, 0.3, h), bevel=0.03, edges="vtop", ref=(2.6, 0.4), jitter=0.004)
    for sx in (-1, 1):
        B.box("stone", (sx * (HW + 0.05), 0, h / 2), (0.3, D - 0.2, h), bevel=0.03, edges="vtop", ref=(1.3, 0.4), jitter=0.004)
    for _ in range(26):
        side = rng.choice((-1, 1, 2, 3))
        if side in (-1, 1):
            x, y = rng.uniform(-HW, HW), side * (HD + 0.17)
        else:
            x, y = (side - 2.5) * 2 * (HW + 0.17), rng.uniform(-HD, HD)
        s = rng.uniform(0.22, 0.4)
        hh = rng.uniform(0.12, 0.24)
        B.box("stone", (x, y, hh / 2), (s, s * rng.uniform(0.7, 1.0), hh), bevel=0.03, edges="vtop", ref=0.5, jitter=0.01)


def door(B):
    """The rust-red plank door, centred on the front gable, in a squared frame with one flat stone step."""
    before = set(B.bm.faces)
    yc = -(HD + CROWN + 0.03)
    B.box("sw0", (0, -HD - 0.005, 1.15), (0.94, 0.04, 1.9))
    for i in range(4):
        x = -0.3375 + i * 0.225
        B.box("sw3" if i % 2 == 0 else "sw4", (x, yc, 1.15), (0.215, 0.07, 1.8))
    B.box("sw1", (0.33, yc - 0.045, 1.05), (0.05, 0.03, 0.16))
    for sx in (-1, 1):
        B.box("wood", (sx * 0.54, yc - 0.01, 1.22), (0.15, 0.13, 1.95), bevel=0.015, orient="long", ends=True)
    B.box("wood", (0, yc - 0.01, 2.22), (1.3, 0.13, 0.16), bevel=0.015, orient="long", ends=True)
    B.box("stone", (0, -(HD + 0.35), 0.06), (1.3, 0.6, 0.12), bevel=0.03, edges="vtop", ref=0.6, jitter=0.005)
    moved = {v for f in B.bm.faces if f not in before for v in f.verts}
    bmesh.ops.transform(B.bm, matrix=bh.door_to_gable(), verts=list(moved))


def windows(B):
    # right-hand long side: one on each side of the wagon doors; left-hand long side: one in the front half
    bh.window(B, DORMER_X - 2.55, -1, 1.5)
    bh.window(B, DORMER_X + 2.55, -1, 1.5)
    bh.window(B, -2.9, 1, 1.5)


# ------------------------------------------------------------------ the wagon-door gable
def thatch_slab(B, P, n_out, d_up, K, N, T=0.2, step=0.02, cards=True):
    """A thatched slope for a small roof: P(t, u) with t up the slope (0 eave to 1 ridge) and u along it (0..1).
    Courses with shallow steps and straw cards hanging from the lips, like the main roof."""
    for k in range(K):
        t_low = k / K * 0.98
        t_high = min(1.0, t_low + 1.6 / K)
        out, out_prev = T + step * k, T + step * (k - 1)
        Ao, Ai, Bo, Bi = [], [], [], []
        for i in range(N + 1):
            u = i / N
            dt = rng.uniform(-0.012, 0.012)
            thick = out * rng.uniform(0.94, 1.06)
            Pl = P(max(0.0, t_low + dt), u)
            Ai.append(B.bm.verts.new(Pl))
            Ao.append(B.bm.verts.new(Pl + n_out * thick))
            Ph = P(t_high, u)
            Bi.append(B.bm.verts.new(Ph))
            Bo.append(B.bm.verts.new(Ph + n_out * out))
        faces = []
        for i in range(N):
            faces.append(B.quad([Ao[i], Ao[i + 1], Bo[i + 1], Bo[i]], n_out))
            faces.append(B.quad([Ai[i], Ai[i + 1], Ao[i + 1], Ao[i]], -d_up))
        B.assign(faces, "thatch", ref=1.0)
        if cards:
            u = rng.uniform(0.0, 0.06)
            while u < 0.97:
                wdt = rng.uniform(0.10, 0.2)
                ub = min(1.0, u + wdt)
                pa, pb = Ao[0].co.lerp(Ao[-1].co, u), Ao[0].co.lerp(Ao[-1].co, ub)
                hl = rng.uniform(0.14, 0.28) * (1.5 if k == 0 else 1.0)
                hr = hl * rng.uniform(0.7, 1.3)
                dn = (out_prev + 0.010 - out) if k > 0 else -0.07
                bl = pa - d_up * hl + n_out * dn + Vector((rng.uniform(-0.04, 0.04), 0, 0))
                br = pb - d_up * hr + n_out * dn
                bh.straw_card(B, pa, pb, bl, br, n_out)
                u += wdt * rng.uniform(0.65, 0.9)


def dormer(B):
    """A pair of wide plank wagon doors under their own small thatched gable that rises from the main roof."""
    y_face = -DORMER_FRONT
    eave_z = ZH - 0.05
    peak = eave_z + DORMER_HALF * DORMER_PITCH
    # the gable face: planks from the plinth up to the peak
    plank_wall(B, (DORMER_X - DORMER_HALF, y_face, 0), (DORMER_X + DORMER_HALF, y_face, 0), 11,
               lambda u: eave_z + (DORMER_HALF - abs(-DORMER_HALF + 2 * DORMER_HALF * u)) * DORMER_PITCH, (0, -1, 0))
    # the wagon doors: two leaves of planks in an oak frame, iron strap hinges
    yd = y_face - 0.05
    dh, dw = 2.15, 1.3
    for sx in (-1, 1):
        for i in range(5):
            x = DORMER_X + sx * (0.02 + (i + 0.5) * dw / 5)
            B.box("wood", (x, yd, Z0 + dh / 2), (dw / 5 - 0.012, 0.06, dh), bevel=0.01, orient="long", ref=1.0)
        for z in (0.7, 1.75):                       # strap hinges, from the hinge side across the leaf
            B.box("sw1", (DORMER_X + sx * (dw * 0.62 + 0.02), yd - 0.04, Z0 + z), (dw * 0.76, 0.02, 0.09))
            B.box("sw1", (DORMER_X + sx * (dw + 0.03), yd - 0.02, Z0 + z), (0.06, 0.05, 0.11))
        B.box("sw1", (DORMER_X + sx * 0.14, yd - 0.05, Z0 + 1.05), (0.05, 0.03, 0.2))     # the handles
        B.box("wood", (DORMER_X + sx * (dw + 0.12), yd - 0.01, Z0 + 1.2), (0.16, 0.12, dh + 0.1), bevel=0.012, orient="long", ends=True)
    B.box("wood", (DORMER_X, yd - 0.01, Z0 + dh + 0.1), (2 * dw + 0.5, 0.12, 0.16), bevel=0.012, orient="long", ends=True)
    # barge boards up the gable face
    for sx in (-1, 1):
        B.beam((DORMER_X + sx * (DORMER_HALF + 0.05), y_face - 0.04, eave_z - 0.1), (DORMER_X, y_face - 0.04, peak + 0.05), 0.06, 0.15, bevel=0.01)
    # the little roof: two thatched slopes from the eaves up to the ridge, back to the main roof
    y_front = -(DORMER_FRONT + 0.42)
    y_back = -0.95
    half_out = DORMER_HALF + 0.3
    z_e, z_r = eave_z - 0.12, peak + 0.3
    for s in (-1, 1):
        def P(t, u, s=s):
            return Vector((DORMER_X + s * half_out * (1 - t), y_front + (y_back - y_front) * u, z_e + (z_r - z_e) * t))
        d_up = (P(1, 0.5) - P(0, 0.5)).normalized()
        n_out = Vector((s * (z_r - z_e), 0, half_out)).normalized()
        thatch_slab(B, P, n_out, d_up, 3, 4)
        B.assign([B.quad([B.bm.verts.new(P(0, 0)), B.bm.verts.new(P(0, 1)), B.bm.verts.new(P(1, 1)), B.bm.verts.new(P(1, 0))], -n_out)], "wood", ref=2.0)
        # the thick front edge of the slope, over the gable face
        e = [B.bm.verts.new(P(0, 0)), B.bm.verts.new(P(1, 0)), B.bm.verts.new(P(1, 0) + n_out * 0.3), B.bm.verts.new(P(0, 0) + n_out * 0.2)]
        B.assign([B.quad(e, (0, -1, 0))], "thatch", ref=1.0)
    # the ridge roll, and the crossed rods on its end
    zr = peak + 0.3 + 0.17
    C.frustum(B, "thatch", (DORMER_X, y_front - 0.03, zr), (DORMER_X, y_back + 0.2, zr - 0.05), 0.17, 0.17, n=8, ref=0.8, smooth=True)
    rods(B, DORMER_X, y_front - 0.02, zr, along="y")


def rods(B, c, y_or_x, z, along="x"):
    """One pair of crossed ridge rods over the ridge."""
    for s in (-1, 1):
        if along == "x":
            a, b = Vector((c, -0.42 * s, z - 0.2)), Vector((c, 0.32 * s, z + 0.5))
        else:
            a, b = Vector((-0.42 * s + c, y_or_x, z - 0.2)), Vector((0.32 * s + c, y_or_x, z + 0.5))
        B.beam(a, b, 0.05, 0.05, bevel=0.0)


def ridge_rods(B):
    """Crossed ridge rods along the main ridge and over each gable peak."""
    xs = [-bh.XL + 0.55 + i * 0.95 for i in range(int((2 * bh.XL - 1.0) / 0.95) + 1)]
    zr = ZA + bh.THATCH_T + 0.07 + 0.31 - 0.04
    for x in xs:
        rods(B, x, 0.0, zr, along="x")
    for sx in (-1, 1):
        rods(B, sx * (bh.XL + 0.05), 0.0, zr, along="x")


def build():
    B = bh.Builder()
    plinth(B)
    walls(B)
    door(B)
    windows(B)
    dormer(B)
    bh.GAP = {"s": -1, "x0": DORMER_X - 1.8, "x1": DORMER_X + 1.8, "kcut": 2}   # the two lowest courses in front of the doors go
    bh.thatch(B)
    ridge_rods(B)
    return B


DK_PLANK, DK_STONE, DK_THATCH = C.ratio(PAL["planks"]), C.ratio(PAL["stone"]), C.ratio(PAL["thatch"])


def to_dark(rgb, dk, amount):
    """Move a colour towards the material's own dark colour (the palette's dark over its base)."""
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["planks"]:                                   # boards: rising damp at the foot, patchy darker boards
        wd = (1 - bh._sm(0.3, 1.1, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK_PLANK, 0.9 * wd + 0.5 * (1 - bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z * 0.6)), 0.5)))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK_PLANK, 0.25 * bh.vnoise3(p, 0.4))
    elif kd == K["stone"]:
        m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.35)
        rgb = to_dark(rgb, DK_STONE, 0.8 * m)
    elif kd in (K["thatch"], 7) and n.z < -0.2:
        rgb = to_dark(rgb, DK_THATCH, 1.0)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "farm-longhouse.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "planks": lambda h, w: C.swatch_cell("timber", h, w, PAL["planks"]["base"], rot=1),     # the grain turned to run up and down
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["planks"]["base"]),
        "thatch": lambda h, w: C.swatch_cell("thatch", h, w, PAL["thatch"]["base"]),
        "stone": lambda h, w: C.swatch_cell("stone", h, w, PAL["stone"]["base"]),
    })
    B = build()
    G = bh.gable_front()
    # weather first (positions are in the modelled frame), then turn the door gable to the front
    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, straw=True)
    print("FARM_TRIANGLES", tris)
    print("FARM_BYTES", os.path.getsize(out))
    print("FARM_OUT", out)


if __name__ == "__main__":
    main()
