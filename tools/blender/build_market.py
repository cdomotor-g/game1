"""The Market (building id "market"), built to its look sheet and spec: docs/art/sheets/market.png and market.md.

    blender --background --python tools/blender/build_market.py -- [--out PATH]

One open, square pavilion: no walls, no door. Four square weathered oak posts on square stone pads with curved knee braces
up to the tie beams; a hipped roof of red-brown clay tiles with ridge tiles on the hips, eaves a little past the posts and a
turned wooden finial at the peak; a square of grey stone paving a little larger than the roof; two plank trestle tables
(one with wicker baskets and small wooden crates); a balance scale with a blue-grey iron beam hung from the front tie beam,
right of centre; a small bronze bell under the left end of the front tie beam; a tall pennant pole lashed to the front right
post with rope and a pale cloth pennant; two grain sacks leaning against the front left post.

Units are metres, standing on Z = 0, centred on its footprint; the front (the side with the scale, bell and pennant) is
Blender -Y (glTF +z).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import build_house as bh  # noqa: E402

bh.rng.seed(53)
rng = bh.rng

POST = 2.0                       # posts stand at +-2.0 (4 m apart)
POST_W = 0.24
PAD_H = 0.18
BEAM_Z = 2.72
POST_TOP = 2.82
E = POST + POST_W / 2 + 0.43     # the roof's half-width at the eaves, a little past the posts
ROOF_Z = 2.95
RISE = E * math.tan(math.radians(38))
PAVE = 2.86                      # half-width of the paving, a little larger than the roof
APEX = ROOF_Z + RISE

TILES = {
    "clay": (0, 256, 512, 512),
    "wood": (0, 0, 256, 256),
    "paving": (256, 128, 512, 256),
    "wicker": (256, 40, 384, 128),
    "burlap": (384, 40, 512, 128),
}
PAL = C.palette("market")
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark
    PAL["scale"]["base"],    # 1 blue-grey iron, from the palette
    (0.52, 0.36, 0.15),      # 2 bronze
    (0.86, 0.81, 0.68),      # 3 pale cloth
    (0.50, 0.40, 0.26),      # 4 rope
    PAL["tile"]["dark"],     # 5 ridge tile, the tile's dark colour
]
TILE_ROWS = 15                   # rows of tiles in the clay cell (half the swatch's 30)
COURSE_ROWS = 2                  # a roof course shows two rows of tiles


def posts(B):
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * POST, sy * POST
            B.box("paving", (x, y, PAD_H / 2), (0.56, 0.56, PAD_H), bevel=0.03, edges="vtop", ref=(0.8, 0.8), jitter=0.006)
            B.box("wood", (x, y, (PAD_H + POST_TOP) / 2), (POST_W, POST_W, POST_TOP - PAD_H), bevel=0.02, orient="long", ends=True, ref=1.0)
            # curved knee braces up to the tie beams, one each way
            inx, iny = -sx, -sy
            C.curved_brace(B, (x, y, BEAM_Z - 0.95), (x + inx * 0.95, y, BEAM_Z - 0.1), Vector((inx * 0.5, 0, -0.9)), 0.2,
                           depth=0.13, width=0.13, segs=3)
            C.curved_brace(B, (x, y, BEAM_Z - 0.95), (x, y + iny * 0.95, BEAM_Z - 0.1), Vector((0, iny * 0.5, -0.9)), 0.2,
                           depth=0.13, width=0.13, segs=3)
    # the tie beams: a square round the tops of the posts
    L = 2 * POST + 0.5
    for s in (-1, 1):
        B.box("wood", (0, s * POST, BEAM_Z), (L, 0.2, 0.24), bevel=0.02, orient="long", ends=True)
        B.box("wood", (s * POST, 0, BEAM_Z), (0.2, L, 0.24), bevel=0.02, orient="long", ends=True)


def paving(B):
    B.box("paving", (0, 0, 0.05), (2 * PAVE, 2 * PAVE, 0.10), bevel=0.03, edges="vtop", ref=(2 * PAVE, 2 * PAVE), jitter=0.008)


def roof(B):
    N = 9
    u0, v0, u1, v1 = bh.tile_uv_rect("clay")
    sides = [(Vector((1, 0, 0)), Vector((0, 1, 0))), (Vector((-1, 0, 0)), Vector((0, -1, 0))),
             (Vector((0, 1, 0)), Vector((-1, 0, 0))), (Vector((0, -1, 0)), Vector((1, 0, 0)))]
    apex = Vector((0, 0, APEX))
    for h, t in sides:
        nrm = (h * RISE + Vector((0, 0, 1)) * E).normalized()

        def P(s, u, off=0.0):
            return h * (E * (1 - s)) + t * (E * (1 - s) * u) + Vector((0, 0, ROOF_Z + RISE * s)) + nrm * off

        for k in range(N):
            s0, s1 = k / N, min(1.0, (k + 1) / N + 0.05 / N)
            row = rng.randrange(TILE_ROWS - COURSE_ROWS)
            flip = rng.random() < 0.5
            lo, hi = 0.055, 0.0
            if k < N - 1:
                verts = [B.bm.verts.new(P(s0, -1, lo)), B.bm.verts.new(P(s0, 1, lo)), B.bm.verts.new(P(s1, 1, hi)), B.bm.verts.new(P(s1, -1, hi))]
                pos = [(-1, 0), (1, 0), (1, 1), (-1, 1)]
            else:
                verts = [B.bm.verts.new(P(s0, -1, lo)), B.bm.verts.new(P(s0, 1, lo)), B.bm.verts.new(apex)]
                pos = [(-1, 0), (1, 0), (0, 1)]
            f = B.quad(verts, nrm)
            half = 0.49 * (1 - s0) if k < N - 1 else 0.49 * (1 - s0)
            for l in f.loops:
                u, vv = pos[[v is l.vert for v in verts].index(True)]
                wk = (1 - (s0 + (s1 - s0) * vv))
                uu = 0.5 + 0.49 * u * wk
                if flip:
                    uu = 1 - uu
                l[B.uv].uv = (u0 + uu * (u1 - u0), v0 + (row / TILE_ROWS + vv * (COURSE_ROWS - 0.1) / TILE_ROWS + 0.002) * (v1 - v0))
            f[B.kind] = bh.KIND["clay"]
            # the lip of this course, a thin step down to the course below
            lip = B.quad([B.bm.verts.new(P(s0, -1, lo)), B.bm.verts.new(P(s0, 1, lo)), B.bm.verts.new(P(s0, 1, 0)), B.bm.verts.new(P(s0, -1, 0))],
                         h - Vector((0, 0, 0.3)))
            for l in lip.loops:
                l[B.uv].uv = (u0 + 0.5 * (u1 - u0), v0 + (row / TILE_ROWS + 0.01) * (v1 - v0))
            lip[B.kind] = bh.KIND["clay"]
        # underside: a dark wooden soffit under the tiles
        e = 0.14
        under = B.quad([B.bm.verts.new(P(0, -1, -e)), B.bm.verts.new(P(0, 1, -e)), B.bm.verts.new(apex - nrm * e)], -nrm)
        B.assign([under], "wood", ref=3.0)
        # eave board along this edge
        cx = h * (E - 0.02)
        B.box("wood", (cx.x, cx.y, ROOF_Z - 0.07), (2 * E - 0.06, 0.07, 0.16) if abs(h.x) < 0.5 else (0.07, 2 * E - 0.06, 0.16),
              bevel=0.01, orient="long")
    # ridge tiles on the four hips, and the finial
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.beam((sx * E, sy * E, ROOF_Z + 0.06), (0, 0, APEX + 0.03), 0.17, 0.17, tile="sw5", bevel=0.0)
    z = APEX
    C.frustum(B, "sw1", (0, 0, z - 0.02), (0, 0, z + 0.08), 0.13, 0.1, n=8, ref=0.5)
    C.frustum(B, "wood", (0, 0, z + 0.08), (0, 0, z + 0.2), 0.07, 0.1, n=8, ref=0.5)
    C.frustum(B, "wood", (0, 0, z + 0.2), (0, 0, z + 0.3), 0.1, 0.05, n=8, ref=0.5)
    C.frustum(B, "wood", (0, 0, z + 0.3), (0, 0, z + 0.52), 0.05, 0.0, n=8, ref=0.5)


def table(B, cx, cy):
    top_z = 0.84
    B.box("wood", (cx, cy, top_z), (1.7, 0.74, 0.07), bevel=0.012, edges="all", ref=(1.7, 0.74))
    for sx in (-1, 1):
        x = cx + sx * 0.7
        for sy in (-1, 1):                   # splayed legs at each end
            C.curved_brace(B, (x + sx * 0.04, cy + sy * 0.34, 0.10), (x, cy + sy * 0.2, top_z - 0.03), Vector((0, 1, 0)), 0.0,
                           depth=0.075, width=0.075, segs=1)
        B.box("wood", (x, cy, 0.42), (0.05, 0.62, 0.06))
    B.box("wood", (cx, cy, 0.30), (1.3, 0.06, 0.06))


def basket(B, x, y, z):
    C.frustum(B, "wicker", (x, y, z), (x, y, z + 0.2), 0.13, 0.19, n=8, ref=0.5)
    for sx in (-1, 1):
        C.curved_brace(B, (x + sx * 0.18, y, z + 0.2), (x, y, z + 0.4), Vector((sx, 0, 0.5)), 0.04, depth=0.025, width=0.025, segs=2, tile="wicker")


def crate(B, x, y, z, w=0.32, d=0.24, h=0.2, turn=0.0):
    B.box("wood", (x, y, z + h / 2), (w, d, h), rotm=Matrix.Rotation(turn, 3, "Z"), ref=0.5)


def props(B):
    table(B, -1.05, 0.35)
    table(B, 1.0, 0.25)
    basket(B, -1.55, 0.35, 0.875)
    basket(B, -1.1, 0.45, 0.875)
    crate(B, -0.55, 0.3, 0.875, turn=0.15)
    crate(B, -0.5, 0.33, 1.075, 0.28, 0.2, 0.18, turn=-0.2)
    crate(B, -0.95, 0.15, 0.875, 0.26, 0.2, 0.16, turn=0.4)
    # the balance scale, hung from the front tie beam right of centre
    bx, by = 0.75, -POST + 0.02
    B.box("sw1", (bx, by, BEAM_Z - 0.3), (0.025, 0.025, 0.36))
    B.box("sw1", (bx, by, BEAM_Z - 0.5), (1.3, 0.04, 0.05))
    for sx, drop in ((-1, 0.62), (1, 0.78)):
        x = bx + sx * 0.62
        B.box("sw1", (x, by, BEAM_Z - 0.5 - drop / 2), (0.014, 0.014, drop))
        C.frustum(B, "sw2", (x, by, BEAM_Z - 0.5 - drop - 0.06), (x, by, BEAM_Z - 0.5 - drop), 0.1, 0.24, n=10, ref=0.5)
    # the bell, under the left end of the front tie beam
    qx = -1.3
    B.box("sw4", (qx, by, BEAM_Z - 0.25), (0.03, 0.03, 0.2))
    C.frustum(B, "sw2", (qx, by, BEAM_Z - 0.52), (qx, by, BEAM_Z - 0.34), 0.16, 0.06, n=10, ref=0.5)
    C.frustum(B, "sw2", (qx, by, BEAM_Z - 0.55), (qx, by, BEAM_Z - 0.52), 0.17, 0.16, n=10, ref=0.5)
    C.sphere(B, "sw2", (qx, by, BEAM_Z - 0.56), (0.03, 0.03, 0.03), seg=6, rings=4)
    # the pennant pole, lashed to the front right post, and the pennant
    px, py = POST + 0.20, -POST - 0.2
    B.box("wood", (px, py, 2.95), (0.07, 0.07, 5.8), bevel=0.01, orient="long")
    for z in (1.5, 2.5):
        B.box("sw4", (POST + 0.1, -POST - 0.1, z), (0.34, 0.34, 0.06))
    zt = 5.6                                  # the pennant hangs from the top of the pole, drooping a little
    rows = []
    for i in range(6):
        t = i / 5
        z = zt - 1.15 * t
        wid = 0.55 * (1 - 0.45 * t)
        wave = 0.06 * math.sin(t * 5.0 + 0.6)
        rows.append(((px + 0.04, py + wave * 0.3, z), (px + 0.04 + wid, py + wave, z - 0.03 * t)))
    for (la, ra), (lb, rb) in zip(rows, rows[1:]):
        f = B.quad([B.bm.verts.new(la), B.bm.verts.new(ra), B.bm.verts.new(rb), B.bm.verts.new(lb)], (0, -1, 0))
        B.assign([f], "sw3")
    # two grain sacks leaning against the front left post
    for k, (x, y, lean) in enumerate(((-2.42, -2.42, 0.28), (-2.05, -2.62, 0.22))):
        rot = Matrix.Rotation(lean + 0.1, 3, "X") @ Matrix.Rotation(0.5 * k, 3, "Z")
        C.sphere(B, "burlap", (x, y, 0.36), (0.34, 0.27, 0.32), seg=10, rings=6, ref=0.6, rot=rot)
        C.frustum(B, "burlap", (x, y + 0.1, 0.64), (x, y + 0.13, 0.74), 0.1, 0.06, n=8, ref=0.3)         # the tied neck
        C.frustum(B, "sw4", (x, y + 0.1, 0.66), (x, y + 0.11, 0.69), 0.105, 0.105, n=8, caps=(False, False))


def build():
    B = bh.Builder()
    paving(B)
    posts(B)
    roof(B)
    props(B)
    return B


DK_PAVING, DK_TILE, DK_TIMBER = C.ratio(PAL["paving"]), C.ratio(PAL["tile"]), C.ratio(PAL["timber"])


def to_dark(rgb, dk, amount):
    """Move a colour towards the material's own dark colour (the palette's dark over its base)."""
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["paving"]:                                   # grime in the joints and round the edges
        m = max(0.0, bh.vnoise3(p, 0.35) * 1.4 - 0.45) + 0.5 * bh._sm(PAVE - 0.5, PAVE, max(abs(p.x), abs(p.y)))
        return to_dark(rgb, DK_PAVING, min(1.0, m))
    if kd == K["clay"]:                                     # weathered tiles: darker, older patches
        return to_dark(rgb, DK_TILE, 0.7 * max(0.0, bh.vnoise3(p, 0.6) * 1.5 - 0.5))
    if kd == K["wood"]:                                     # weathered oak, darker under the roof
        return to_dark(rgb, DK_TIMBER, 0.9 if n.z < -0.2 else 0.3 * bh.vnoise3(p, 0.4))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "market-pavilion.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "clay": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "paving": lambda h, w: C.swatch_cell("stone", h, w, PAL["paving"]["base"], mask=C.structure(C.tex_paving(h, w), 0.7, 1.15)),
        "wicker": lambda h, w: C.tint(C.tex_wicker(h, w), PAL["basket"]["base"]),
        "burlap": lambda h, w: C.tint(C.tex_burlap(h, w), PAL["sack"]["base"]),
    })
    B = build()
    tris = C.export(B, out, arr, lambda b: C.weather(b, extra, ground=0.2))
    print("MARKET_TRIANGLES", tris)
    print("MARKET_BYTES", os.path.getsize(out))
    print("MARKET_OUT", out)


if __name__ == "__main__":
    main()
