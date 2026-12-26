"""The Observatory: a limestone hall in front of a round drum, and on the drum a ribbed green copper dome with one open slit and
a short, fat brass telescope looking out of it to the back (docs/art/sheets/observatory.md).

    blender --background --python tools/blender/build_observatory.py -- [--out PATH]

Built with the front gable on -X and turned at the end (round_kit.turn_front), so the right side is -Y here. Metres, on Z = 0.
The dome and its telescope are one node, `dome`, with its pivot in the middle of the drum's top, so they turn together.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C          # noqa: E402
import build_house as bh    # noqa: E402
import round_kit as K       # noqa: E402

bh.rng.seed(1510)
rng = bh.rng

CX, R, TOP = 2.68, 3.0, 5.0          # the drum: centre, radius, the dome's foot
FRONT, HD, LEN = -5.68, 3.0, 5.5     # the hall: front, half its width, its length
BACK = FRONT + LEN
ZH, PITCH, EAVE, T = 2.62, 0.60, 0.30, 0.10
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZR = ZE + ROOF_HW * PITCH + T * math.sqrt(1 + PITCH ** 2)
SLIT = 0.80                          # half the slit's width
DR, DH = 2.98, 2.95                  # the dome's radius at its foot, and its height above the copper skirt

TILES = {
    "stone": (0, 256, 256, 512), "slate": (256, 256, 512, 512), "copper": (0, 128, 192, 256), "ground": (192, 128, 320, 256),
    "step": (320, 128, 448, 256), "door": (448, 128, 512, 256), "wood": (0, 0, 128, 128), "brass": (128, 0, 192, 128),
    "brasslight": (192, 0, 256, 128), "ridge": (256, 48, 384, 128), "rock": (384, 48, 512, 128),
}
PAL = C.palette("observatory")
LIME = K.mix_pal(PAL["stone"], C.palette("lighthouse")["stone"], 0.6)          # the lighthouse's limestone, a touch lighter
BRASS = K.mix_pal(PAL["brass"], {n: PAL["brass"]["light"] for n in ("dark", "base", "light")}, 0.35)
SLATE = K.mix_pal(PAL["slate"], C.palette("barracks")["slate"], 0.5, 0.85)
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark
    (0.16, 0.16, 0.17),      # 1 iron
    (0.15, 0.18, 0.19),      # 2 window glass
    (0.30, 0.39, 0.45),      # 3 the lens
    (0.72, 0.80, 0.82),      # 4 light on the lens
    (0.055, 0.060, 0.055),   # 5 inside the dome
]


def hall(B):
    for s in (-1, 1):
        K.flat_wall(B, "stone", (FRONT, s * HD, 0), (BACK, s * HD, 0), 0, ZH, (0, s, 0), off=0.2)
        B.box("stone", ((FRONT + BACK) / 2, s * (HD + 0.02), 0.17), (LEN + 0.14, 0.16, 0.34), bevel=0.02, ref=2.4)
        B.box("stone", (FRONT - 0.02, s * (HD / 2 + 0.33), 0.17), (0.16, HD - 0.64, 0.34), bevel=0.02, ref=2.4)
        for x in (FRONT + 0.16, BACK - 0.16):                       # flat corner piers
            B.box("stone", (x, s * (HD - 0.16), ZH / 2), (0.40, 0.40, ZH), bevel=0.02, orient="long_v", ref=2.4)
    gable = (ZH, ZH + HD * PITCH)
    K.flat_wall(B, "stone", (FRONT, -HD, 0), (FRONT, HD, 0), 0, ZH, (-1, 0, 0), roof=gable, off=0.6)
    K.flat_wall(B, "stone", (BACK, -HD, 0), (BACK, HD, 0), 0, ZH, (1, 0, 0), roof=gable, off=0.6)


def roof(B):
    x0, x1 = FRONT - 0.26, BACK + 0.32
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, x0, x1, ROOF_HW, ZE, PITCH, T, ref=2.4, row=1 / 16)
        # the ridge reaches the drum further in than the eaves do
        a, b = Vector((x0 - 0.03, s * ROOF_HW, ZE - 0.03)), Vector((x0 - 0.03, 0, ZE + ROOF_HW * PITCH - 0.03))
        B.beam(a, b, 0.09, 0.22)
        off = Vector((0.10, 0, -0.15))
        B.beam(a + off, b + off, 0.10, 0.12)
        # an iron gutter, and a pipe down each front corner
        yg = s * (ROOF_HW + 0.05)
        B.beam((x0, yg, ZE - 0.01), (x1, yg, ZE - 0.01), 0.12, 0.09, tile="sw1", bevel=0)
        C.frustum(B, "sw1", (FRONT + 0.10, yg, ZE - 0.02), (FRONT + 0.10, s * (HD + 0.10), ZE - 0.28), 0.045, 0.045, n=6)
        C.frustum(B, "sw1", (FRONT + 0.10, s * (HD + 0.10), ZE - 0.26), (FRONT + 0.10, s * (HD + 0.10), 0.05), 0.045, 0.045, n=6)
    x1 = CX - math.sqrt(R * R - 0.04) + 0.05
    n = 15
    for i in range(n):
        xa, xb = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        C.frustum(B, "ridge", (xa, 0, ZR - 0.05), (xb + 0.02, 0, ZR - 0.05), 0.125, 0.14, n=8, ref=0.9, smooth=True)


def front(B):
    with K.placed(B, K.facing((FRONT, 0, 0.18), 180)):
        w, h = 1.16, 2.12
        with K.placed(B, Matrix.Translation((-w / 2, -0.05, 0))):
            K.leaf(B, w, h, "door", side=-1, ref=0.9)
        for sx in (-1, 1):
            B.box("stone", (sx * (w / 2 + 0.12), 0, h / 2), (0.24, 0.26, h), bevel=0.02, orient="long_v", ref=2.4)
        B.box("stone", (0, -0.01, h + 0.12), (w + 0.62, 0.30, 0.24), bevel=0.02, ref=2.4)
    B.box("step", (FRONT - 0.29, 0, 0.09), (0.58, 1.9, 0.18), bevel=0.02, ref=1.6)
    for y in (-1.85, 1.85):
        with K.placed(B, K.facing((FRONT, y, 0.98), 180)):
            K.paned_window(B, 0.68, 1.18)
    with K.placed(B, K.facing((FRONT, 0, 3.22), 180)):
        K.star(B, "stone", 0.36)
    for x in (-4.25, -2.05):
        with K.placed(B, K.facing((x, -HD, 0.98), -90)):
            K.paned_window(B, 0.68, 1.18)


def drum(B):
    c = (CX, 0)
    K.round_wall(B, "stone", c, [(R + 0.12, 0), (R + 0.12, 0.30), (R, 0.38)], n=36, ref=2.4, smooth=False)
    K.round_wall(B, "stone", c, [(R, 0.38), (R, 2.96)], n=36, ref=2.4)
    K.round_wall(B, "stone", c, [(R, 2.96), (R + 0.10, 2.98), (R + 0.10, 3.14), (R, 3.18)], n=36, ref=2.4, smooth=False)
    K.round_wall(B, "stone", c, [(R, 3.18), (R, TOP - 0.24)], n=36, ref=2.4)
    K.round_wall(B, "stone", c, [(R, TOP - 0.24), (R + 0.14, TOP - 0.18), (R + 0.14, TOP), (0.0, TOP)], n=36, ref=2.4, smooth=False)
    for deg, z, w, h in ((-62, 3.52, 0.60, 0.98), (0, 3.52, 0.60, 0.98), (0, 1.10, 0.68, 1.18)):
        a = math.radians(deg)
        with K.placed(B, K.facing((CX + (R - 0.03) * math.cos(a), (R - 0.03) * math.sin(a), z), deg)):
            K.paned_window(B, w, h, sill=z < 3)


def dome():
    """The copper dome, slit, covers and telescope. Built round the origin at the drum's top, moved to it at the end."""
    D = C.Builder()
    n, o = 36, (0, 0)
    skirt = 0.28
    prof = [(DR * math.cos(t), skirt + DH * math.sin(t)) for t in (math.radians(9 * i) for i in range(10))] + [(0.0, skirt + DH)]
    prof = [p for p in prof[:10]] + [(0.0, skirt + DH + 0.02)]
    K.round_wall(D, "copper", o, [(DR + 0.10, 0), (DR + 0.10, skirt - 0.06), (DR, skirt)], n=n, ref=1.8, smooth=False)
    shell = K.round_wall(D, "copper", o, prof, n=n, ref=1.8, dv=0.9)
    inner = K.round_wall(D, "sw5", o, [(r * 0.965, z * 0.965) for r, z in prof], n=n, dv=0.9, inward=True)

    def cut(faces, back):
        for co, no in (((0, SLIT, 0), (0, 1, 0)), ((0, -SLIT, 0), (0, 1, 0)), ((back, 0, 0), (1, 0, 0))):
            vs = {v for f in faces for v in f.verts}
            es = {e for f in faces for e in f.edges}
            g = bmesh.ops.bisect_plane(D.bm, geom=list(vs) + list(es) + list(faces), plane_co=co, plane_no=no, dist=1e-4)
            faces = {f for f in g["geom"] if isinstance(f, bmesh.types.BMFace)} | {f for f in faces if f.is_valid}
        gone = [f for f in faces if abs(f.calc_center_median().y) < SLIT and f.calc_center_median().x > back]
        bmesh.ops.delete(D.bm, geom=gone, context="FACES")
    cut(shell, -0.75)
    cut(inner, -0.75)
    K.disc(D, "sw5", o, DR - 0.02, 0.06, n=n)
    # the slit's low sill, and the raised covers slid back on each side
    D.box("copper", (DR - 0.10, 0, skirt + 0.06), (0.22, 2 * SLIT + 0.1, 0.26), bevel=0, ref=1.8)

    def pt(y, t, up):
        r = math.sqrt(max(0.01, 1 - (y / DR) ** 2))
        return Vector(((DR * r + up) * math.cos(t), y, skirt + (DH * r + up) * math.sin(t)))
    t0, t1, m = math.radians(3), math.radians(112), 12
    for s in (-1, 1):
        ys = (SLIT - 0.04, SLIT + 0.58)
        ring = []
        for i in range(m + 1):
            t = t0 + (t1 - t0) * i / m
            ring.append([pt(s * ys[0], t, -0.10), pt(s * ys[0], t, 0.15), pt(s * ys[1], t, 0.15), pt(s * ys[1], t, -0.10)])
        fs = []
        for i in range(m):
            for a, b, w in ((0, 1, (0, -s, 0)), (1, 2, None), (2, 3, (0, s, 0))):
                q = [ring[i][a], ring[i][b], ring[i + 1][b], ring[i + 1][a]]
                want = w or (q[0] + q[2]) / 2 - Vector((0, 0, skirt))
                fs.append(D.quad([D.bm.verts.new(v) for v in q], want))
        for i, w in ((0, (0, 0, -1)), (m, (-1, 0, -0.3))):
            fs.append(D.quad([D.bm.verts.new(v) for v in ring[i]], w))
        D.assign(fs, "copper", ref=1.8)
        # a bead along both edges of each cover, and the stop at its foot
        for y in ys:
            ps = [pt(s * y, t0 + (t1 - t0) * i / m, 0.16) for i in range(0, m + 1)]
            for a, b in zip(ps, ps[1:]):
                D.beam(a, b, 0.07, 0.06, tile="copper", bevel=0)
        e = pt(s * (SLIT + 0.27), t0, 0.06)
        D.box("copper", (e.x + 0.02, e.y, e.z), (0.32, 0.74, 0.20), bevel=0.02, ref=1.8)
    # standing seams
    for i in range(24):
        a = 2 * math.pi * (i + 0.5) / 24
        y = DR * math.sin(a)
        ps = []
        for k in range(6):
            t = math.radians(2 + 14.6 * k)
            p = Vector(((DR * math.cos(t) + 0.015) * math.cos(a), (DR * math.cos(t) + 0.015) * math.sin(a), skirt + DH * math.sin(t) + 0.015))
            if math.cos(a) > 0 and abs(p.y) < SLIT + 0.60 or p.x > -0.9 and abs(p.y) < SLIT + 0.6:
                break
            ps.append(p)
        for a_, b_ in zip(ps, ps[1:]):
            D.beam(a_, b_, 0.055, 0.06, tile="copper", bevel=0)
    # the telescope: short and fat, brass, with a heavy rim, two bands and the lens
    p0, p1 = Vector((0.95, 0, 0.55)), Vector((3.98, 0, 2.22))
    ax = (p1 - p0).normalized()
    Q = Matrix.Translation(p0) @ ax.to_track_quat("Z", "Y").to_matrix().to_4x4()
    L = (p1 - p0).length
    with K.placed(D, Q):
        K.round_wall(D, "brass", o, [(0.52, 0), (0.55, L - 0.5)], n=20, ref=1.0, dv=0.6)
        K.round_wall(D, "brasslight", o, [(0.55, L - 0.55), (0.63, L - 0.50), (0.63, L - 0.40), (0.58, L - 0.36), (0.58, L - 0.10), (0.655, L - 0.06), (0.655, L + 0.06),
                                          (0.60, L + 0.09), (0.53, L + 0.05), (0.51, L - 0.06)], n=20, ref=1.0, dv=0.5, smooth=False)
        for z in (L * 0.30, L * 0.56):
            K.round_wall(D, "brasslight", o, [(0.53, z), (0.605, z + 0.02), (0.605, z + 0.13), (0.53, z + 0.15)], n=20, ref=1.0, smooth=False)
        K.round_wall(D, "sw3", o, [(0.515, L - 0.05), (0.40, L - 0.005), (0.22, L + 0.025), (0.0, L + 0.03)], n=16)
        for x, y, r in ((-0.20, 0.16, 0.10), (-0.05, 0.29, 0.045)):
            K.disc(D, "sw4", (x, y), r, L + 0.034, n=8)
        K.disc(D, "brass", o, 0.52, 0.0, n=20, up=False)
    # its iron fork, and the brass gauge under the barrel
    for s in (-1, 1):
        D.beam((1.35, s * 0.64, 0.06), (1.62, s * 0.64, 1.2), 0.10, 0.22, tile="sw1", bevel=0)
    D.box("sw1", (1.4, 0, 0.12), (0.9, 1.4, 0.14))
    bmesh.ops.translate(D.bm, verts=D.bm.verts[:], vec=(CX, 0, TOP))
    return D, (CX, 0, TOP)


def yard(B):
    K.yard(B, "ground", -6.6, 6.95, -3.65, 3.65)
    x = CX + R + 0.75
    K.round_wall(B, "stone", (x, 0), [(0.34, 0.02), (0.34, 0.14), (0.26, 0.20), (0.22, 0.30), (0.20, 0.72), (0.24, 0.80), (0.38, 0.86), (0.38, 0.96), (0.0, 0.96)], n=14, ref=2.0, smooth=False)
    K.round_wall(B, "brasslight", (x, 0), [(0.27, 0.96), (0.27, 0.98), (0.0, 0.98)], n=14, ref=1.0, smooth=False)
    C.prism(B, "sw1", [(x - 0.16, 0.975), (x + 0.12, 0.975), (x + 0.12, 1.24)], -0.018, 0.018)
    K.stones(B, [(FRONT - 0.35, 2.7, 0.20), (FRONT - 0.1, 3.3, 0.14), (FRONT - 0.3, -2.9, 0.17), (0.5, -3.1, 0.26), (0.9, -2.85, 0.14), (0.55, 3.1, 0.22), (5.4, 1.9, 0.16)])


def build():
    B = C.Builder()
    hall(B)
    roof(B)
    front(B)
    drum(B)
    yard(B)
    return B


DK = {k: C.ratio(PAL[k]) for k in ("stone", "copper", "brass")}
DK["stone"] = C.ratio(LIME)


def extra(p, kd, n, rgb):
    r, g, b = rgb
    KD = bh.KIND

    def dark(tile, amount):
        nonlocal r, g, b
        r, g, b = (v * (1 - amount + amount * q) for v, q in zip((r, g, b), DK[tile]))
    if kd == KD["stone"]:
        dark("stone", 0.28 * bh.vnoise3(p, 0.9))
        if abs(n.z) < 0.5:
            dark("stone", 0.30 * (1 - bh._sm(0.2, 1.1, p.z)))
            dark("stone", 0.25 * bh._sm(4.2, 4.8, p.z))
    if kd == KD["copper"]:
        dark("copper", 0.55 * bh.vnoise3(Vector((p.x * 1.3, p.y * 1.3, p.z * 0.5)), 0.9))     # streaks down the dome
    if kd == KD["slate"]:
        r, g, b = (v * (0.90 + 0.18 * bh.vnoise3(p, 0.8)) for v in (r, g, b))
    return tuple(min(1.0, max(0.0, v)) for v in (r, g, b))


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.join(K.STAGED, "observatory.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    P = PAL
    arr = C.atlas({
        "stone": lambda h, w: K.ashlar(h, w, LIME, rows=8), "step": lambda h, w: K.ashlar(h, w, P["step"], rows=3, seed=1503, swatch_name="rock"),
        "slate": lambda h, w: C.tex_slate(h, w, SLATE, rows=16),
        "ground": lambda h, w: K.swatch("grass", h, w, K.mix(P["ground"]["base"], P["ground"]["light"], 0.5)),
        "door": lambda h, w: K.swatch("timber", h, w, P["door"]["base"], rot=1),
        "copper": lambda h, w: C.tint(0.5 * K.swatch("plaster", h, w, P["copper"]["base"]) + 0.5 * K.swatch("rock", h, w, P["copper"]["base"]), K.mix(P["copper"]["base"], P["copper"]["light"], 0.3)),
        "wood": lambda h, w: K.swatch("timber", h, w, P["windowframe"]["light"]),
        "brass": lambda h, w: K.swatch("plaster", h, w, BRASS["base"]),
        "brasslight": lambda h, w: K.swatch("plaster", h, w, K.mix(BRASS["base"], P["brass"]["light"], 0.6)),
        "ridge": lambda h, w: K.swatch("clay", h, w, P["ridge"]["light"]),
        "rock": lambda h, w: K.swatch("rock", h, w, P["step"]["light"]),
    })
    B = build()
    D, piv = dome()
    K.turn_front(B, D)
    tris = K.export(B, {"dome": (D, K.turned(piv))}, out, arr, lambda b: C.weather(b, extra, ground=0.3))
    print("OBSERVATORY_TRIANGLES", tris)
    print("OBSERVATORY_BYTES", os.path.getsize(out))
    print("OBSERVATORY_OUT", out)


if __name__ == "__main__":
    main()
