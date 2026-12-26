"""The Lighthouse: a tapering limestone tower with a rust-red band, a glazed lantern and a green copper cap, and the
keeper's cottage run into its foot (docs/art/sheets/lighthouse.md).

    blender --background --python tools/blender/build_lighthouse.py -- [--out PATH]

Built with the front gable on -X and turned at the end (round_kit.turn_front), so the right side is -Y here. Metres, on Z = 0.
The lamp is a node of its own, `lamp`, with its pivot in the middle of the lantern.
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

bh.rng.seed(1501)
rng = bh.rng

W, D = 4.5, 4.6                      # the cottage: length (front to back) and gable width
FRONT, HD = -4.25, D / 2
BACK = FRONT + W
ZH, PITCH, EAVE, T = 2.3, 0.85, 0.28, 0.10
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZR = ZE + ROOF_HW * PITCH + T * math.sqrt(1 + PITCH ** 2)       # 4.4 m
TX, FOOT, NECK, DECK = 2.0, 2.0, 1.45, 9.2                      # the tower: centre, radius at the foot and under the gallery, the gallery floor
BAND = (4.7, 6.7)


def tower_r(z):
    return FOOT + (NECK - FOOT) * max(0.0, z - 0.5) / (DECK - 0.5)


TILES = {
    "stone": (0, 256, 256, 512), "slate": (256, 256, 512, 512), "ground": (0, 128, 128, 256), "door": (128, 128, 224, 256),
    "band": (224, 128, 368, 256), "copper": (368, 128, 512, 256), "wood": (0, 0, 128, 128), "barrel": (128, 0, 192, 128),
    "rope": (192, 0, 256, 64), "rock": (192, 64, 256, 128), "ridge": (256, 48, 384, 128), "step": (384, 48, 512, 128),
}
PAL = C.palette("lighthouse")
SLATE = K.mix_pal(PAL["slate"], C.palette("barracks")["slate"], 0.5, 0.85)      # blue-grey, between the sheet's blue and the other roofs' grey
SWATCHES = [
    (0.035, 0.028, 0.025),   # 0 dark
    (0.16, 0.16, 0.17),      # 1 iron
    (0.15, 0.18, 0.19),      # 2 window glass
    (0.98, 0.80, 0.38),      # 3 the lamp, lit
    (0.62, 0.44, 0.18),      # 4 brass
    (0.99, 0.92, 0.68),      # 5 the lamp's heart
]


def walls(B):
    dy = HD
    for s in (-1, 1):
        K.flat_wall(B, "stone", (FRONT, s * dy, 0), (BACK, s * dy, 0), 0, ZH, (0, s, 0))
    K.flat_wall(B, "stone", (FRONT, -dy, 0), (FRONT, dy, 0), 0, ZH, (-1, 0, 0), roof=(ZH, ZH + dy * PITCH), off=0.1)
    K.flat_wall(B, "stone", (BACK, -dy, 0), (BACK, dy, 0), 0, ZH, (1, 0, 0), roof=(ZH, ZH + dy * PITCH), off=0.1)
    # a low plinth, and the corners' long and short stones
    for s in (-1, 1):
        B.box("step", ((FRONT + BACK) / 2, s * (dy + 0.02), 0.14), (W + 0.12, 0.16, 0.28), bevel=0.02, ref=2.0)
    for s in (-1, 1):
        B.box("step", (FRONT - 0.02, s * (dy / 2 + 0.33), 0.14), (0.16, dy - 0.64, 0.28), bevel=0.02, ref=2.0)
    z, k = 0.28, 0
    while z < ZH - 0.12:
        h = 0.30
        for s in (-1, 1):
            a, b = (0.44, 0.24) if k % 2 else (0.24, 0.44)
            B.box("stone", (FRONT + a / 2 - 0.035, s * (dy - b / 2 + 0.035), z + h / 2), (a, b, h - 0.015), bevel=0.012, ref=2.2)
        z, k = z + h, k + 1


def roof(B):
    x0, x1 = FRONT - 0.24, BACK + 0.55
    for s in (-1, 1):
        C.slab_slope(B, "slate", s, x0, x1, ROOF_HW, ZE, PITCH, T, ref=2.4, row=1 / 16)
        # barge boards on the front gable, a gutter board under the eaves
        a, b = Vector((x0 - 0.03, s * ROOF_HW, ZE - 0.02)), Vector((x0 - 0.03, 0, ZE + ROOF_HW * PITCH - 0.02))
        B.beam(a, b, 0.09, 0.22)
        B.beam((x0, s * (ROOF_HW - 0.04), ZE - 0.05), (BACK, s * (ROOF_HW - 0.04), ZE - 0.05), 0.08, 0.12)
    n = 15
    for i in range(n):
        xa, xb = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        C.frustum(B, "ridge", (xa, 0, ZR - 0.05), (xb + 0.02, 0, ZR - 0.05), 0.125, 0.14, n=8, ref=0.9, smooth=True)


def door(B):
    with K.placed(B, K.facing((FRONT, 0, 0.36), 180)):
        w, h = 1.12, 1.98
        with K.placed(B, Matrix.Translation((-w / 2, -0.05, 0))):
            K.leaf(B, w, h, "door", side=-1)
        for sx in (-1, 1):
            for k in range(3):
                B.box("stone", (sx * (w / 2 + 0.12), 0, h * (k + 0.5) / 3), (0.24 + 0.05 * (k % 2), 0.26, h / 3 - 0.012), bevel=0.015, ref=2.0)
        B.box("stone", (0, -0.01, h + 0.13), (w + 0.62, 0.30, 0.26), bevel=0.02, ref=2.0)
    for i, (out, z) in enumerate(((0.72, 0.18), (0.36, 0.36))):
        B.box("step", (FRONT - out / 2, 0, z / 2 + 0.0), (out, 1.75 - 0.2 * i, z), bevel=0.02, ref=1.6)


def tower(B):
    c = (TX, 0)
    K.round_wall(B, "step", c, [(FOOT + 0.14, 0), (FOOT + 0.14, 0.42), (FOOT, 0.52)], n=28, ref=2.0, dv=0.45, smooth=False)
    zs = (0.5, BAND[0], BAND[1], DECK - 0.2)
    for i, tile in enumerate(("stone", "band", "stone")):
        K.round_wall(B, tile, c, [(tower_r(zs[i]), zs[i]), (tower_r(zs[i + 1]), zs[i + 1])], n=28, ref=2.4, dv=0.8)
    # the gallery: a ring of brackets, the floor, an iron rail
    for i in range(12):
        a = math.radians(30 * i + 15)
        R = Matrix.Rotation(a, 3, "Z")
        r = tower_r(8.8)
        for d, z in ((0.20, 8.62), (0.40, 8.86)):
            B.box("stone", (TX + (r + d / 2 - 0.03) * math.cos(a), (r + d / 2 - 0.03) * math.sin(a), z), (d, 0.26, 0.24), rotm=R, bevel=0.015, ref=2.0)
    K.round_wall(B, "stone", c, [(NECK - 0.02, DECK - 0.22), (2.0, DECK - 0.22), (2.0, DECK), (2.06, DECK), (2.06, DECK + 0.1), (1.0, DECK + 0.1)], n=28, ref=2.4, smooth=False)
    K.round_wall(B, "stone", c, [(1.28, DECK + 0.08), (1.24, DECK + 1.0)], n=24, ref=2.4)
    K.round_wall(B, "stone", c, [(1.24, DECK + 1.0), (1.34, DECK + 1.0), (1.34, DECK + 1.12), (0.0, DECK + 1.12)], n=24, ref=2.4, smooth=False)
    for i in range(14):
        a = 2 * math.pi * i / 14
        p = (TX + 1.94 * math.cos(a), 1.94 * math.sin(a))
        B.box("sw1", (p[0], p[1], DECK + 0.58), (0.055, 0.055, 0.98), rotm=Matrix.Rotation(a, 3, "Z"))
    for z in (DECK + 0.42, DECK + 0.74, DECK + 1.06):
        K.hoop(B, "sw1", c, 1.94, z, 0.045, 0.045, n=14)
    # the lantern: eight sides of iron bars (the glass is left open: the game draws nothing see-through), and the copper cap
    zb, zt, r = DECK + 1.12, DECK + 2.42, 1.16
    turn = math.pi / 8
    for z, h in ((zb + 0.05, 0.10), (zt - 0.05, 0.12)):
        K.hoop(B, "sw1", c, r, z, 0.12, h, n=8, rot=turn)
    K.hoop(B, "sw1", c, r, (zb + zt) / 2 + 0.05, 0.045, 0.045, n=8, rot=turn)
    for i in range(8):
        a = turn + 2 * math.pi * i / 8
        B.box("sw1", (TX + r * math.cos(a), r * math.sin(a), (zb + zt) / 2), (0.09, 0.09, zt - zb), rotm=Matrix.Rotation(a, 3, "Z"))
        m = a + math.pi / 8
        rm = r * math.cos(math.pi / 8)
        B.box("sw1", (TX + rm * math.cos(m), rm * math.sin(m), (zb + zt) / 2), (0.04, 0.04, zt - zb), rotm=Matrix.Rotation(m, 3, "Z"))
    K.round_wall(B, "copper", c, [(0.0, zt - 0.04), (1.36, zt - 0.04)], n=8, ref=1.6, smooth=False, rot=turn, inward=True)
    K.round_wall(B, "copper", c, [(1.36, zt - 0.04), (1.36, zt + 0.1), (1.26, zt + 0.14), (1.02, zt + 0.48), (0.62, zt + 0.70), (0.30, zt + 0.78), (0.27, zt + 0.86),
                                  (0.13, zt + 0.90), (0.13, zt + 0.98)], n=8, ref=1.6, smooth=False, rot=turn)
    for i in range(8):
        a = turn + 2 * math.pi * i / 8
        pts = [(1.27, zt + 0.14), (1.03, zt + 0.49), (0.63, zt + 0.71), (0.30, zt + 0.79)]
        for (ra, za), (rb, z2) in zip(pts, pts[1:]):
            B.beam((TX + ra * math.cos(a), ra * math.sin(a), za), (TX + rb * math.cos(a), rb * math.sin(a), z2), 0.06, 0.06, tile="copper", bevel=0)
    C.sphere(B, "copper", (TX, 0, zt + 1.13), (0.24, 0.24, 0.24), seg=12, rings=8, ref=1.6)
    C.frustum(B, "sw1", (TX, 0, zt + 1.33), (TX, 0, zt + 1.42), 0.03, 0.01, n=6)
    # arched windows: two one above the other on the right, one low at the back
    for deg, z in ((-66, 2.55), (-66, 6.35), (0, 2.3)):
        a = math.radians(deg)
        r = tower_r(z + 0.5) + 0.0
        with K.placed(B, K.facing((TX + r * math.cos(a), r * math.sin(a), z), deg)):
            K.arched_window(B, 0.56, 1.12)


def lamp():
    """The light itself: a brass foot and a tall glass, glowing. Its own node, so it can turn and shine."""
    L = C.Builder()
    c, z0 = (TX, 0), DECK + 1.12
    K.round_wall(L, "sw4", c, [(0.42, z0), (0.42, z0 + 0.10), (0.20, z0 + 0.16), (0.16, z0 + 0.28), (0.30, z0 + 0.34)], n=12, smooth=False)
    K.round_wall(L, "sw3", c, [(0.26, z0 + 0.34), (0.38, z0 + 0.52), (0.40, z0 + 0.68), (0.30, z0 + 0.90), (0.12, z0 + 1.08), (0.0, z0 + 1.14)], n=12)
    for i in range(4):
        a = math.pi / 4 + math.pi / 2 * i
        for (ra, za), (rb, zb) in (((0.30, 0.34), (0.42, 0.60)), ((0.42, 0.60), (0.33, 0.90)), ((0.33, 0.90), (0.05, 1.15))):
            L.beam((TX + ra * math.cos(a), ra * math.sin(a), z0 + za), (TX + rb * math.cos(a), rb * math.sin(a), z0 + zb), 0.035, 0.035, tile="sw4", bevel=0)
    for a in (0, 90, 180, 270):          # the bright heart of it, seen through the four sides
        r = math.radians(a)
        with K.placed(L, K.facing((TX + 0.385 * math.cos(r), 0.385 * math.sin(r), z0 + 0.62), a)):
            C.sphere(L, "sw5", (0, 0, 0), (0.12, 0.05, 0.19), seg=8, rings=5)
    return L, (TX, 0, z0 + 0.62)


def yard(B):
    K.yard(B, "ground", -5.35, 4.95, -3.1, 3.1)
    with K.placed(B, K.facing((-1.95, -HD, 0.95), -90)):
        K.shutters(B, 1.0, 0.95)
        B.box("stone", (0, -0.03, -0.2), (1.5, 0.34, 0.14), bevel=0.02, ref=2.0)
        B.box("stone", (0, 0.0, 1.16), (1.5, 0.24, 0.18), bevel=0.02, ref=2.0)
    # the keeper's lantern by the door
    x, y = FRONT - 0.42, -1.25
    K.round_wall(B, "sw1", (x, y), [(0.17, 0.02), (0.17, 0.12), (0.12, 0.16)], n=8, smooth=False)
    K.round_wall(B, "sw3", (x, y), [(0.115, 0.14), (0.115, 0.50)], n=8, smooth=False)
    for i in range(4):
        a = math.pi / 4 + math.pi / 2 * i
        B.box("sw1", (x + 0.135 * math.cos(a), y + 0.135 * math.sin(a), 0.32), (0.035, 0.035, 0.38), rotm=Matrix.Rotation(a, 3, "Z"))
    K.round_wall(B, "sw1", (x, y), [(0.18, 0.49), (0.18, 0.54), (0.08, 0.68), (0.05, 0.74), (0.0, 0.76)], n=8, smooth=False)
    for a, b in (((-0.07, 0.72), (-0.07, 0.84)), ((-0.07, 0.84), (0.07, 0.84)), ((0.07, 0.84), (0.07, 0.72))):
        B.beam((x, y + a[0], a[1]), (x, y + b[0], b[1]), 0.03, 0.03, tile="sw1", bevel=0)
    # rope and two oil barrels at the back
    K.rope_coil(B, (4.35, 1.05, 0.02))
    K.barrel(B, (3.72, 1.95, 0.02))
    K.barrel(B, (3.0, 2.42, 0.02))
    K.stones(B, [(-4.55, 2.2, 0.26), (-4.2, 2.72, 0.17), (-4.7, -2.3, 0.22), (-0.6, -2.75, 0.24), (0.4, -2.55, 0.32), (0.95, -2.85, 0.16),
                 (3.6, -2.0, 0.30), (4.2, -1.3, 0.20), (4.5, -0.5, 0.15), (-2.6, 2.75, 0.2), (0.9, 2.75, 0.26)])


def build():
    B = C.Builder()
    walls(B)
    roof(B)
    door(B)
    tower(B)
    yard(B)
    return B


DK = {k: C.ratio(PAL[k]) for k in ("stone", "band", "copper", "door")}


def extra(p, kd, n, rgb):
    r, g, b = rgb
    KD = bh.KIND

    def dark(tile, amount):
        nonlocal r, g, b
        d = DK[tile]
        r, g, b = (v * (1 - amount + amount * q) for v, q in zip((r, g, b), d))
    if kd in (KD["stone"], KD["band"]):
        noise = bh.vnoise3(p, 0.9)
        dark("stone", 0.30 * noise)
        if abs(n.z) < 0.5:
            dark("stone", 0.35 * (1 - bh._sm(0.2, 1.3, p.z)))                 # damp at the foot
            if p.x > 0.3:
                dark("stone", 0.40 * bh._sm(7.6, 8.9, p.z) * (1 - bh._sm(8.95, 9.0, p.z)))      # under the gallery
    if kd == KD["band"]:
        w = bh.vnoise3(p * 1.7, 1.0)
        r, g, b = (v + (1.0 - v) * 0.0 + 0.10 * (w - 0.5) for v in (r, g, b))
    if kd == KD["copper"]:
        dark("copper", 0.45 * bh.vnoise3(p * 2.1, 0.8))
    if kd == KD["slate"]:
        r, g, b = (v * (0.90 + 0.18 * bh.vnoise3(p, 0.8)) for v in (r, g, b))
    return tuple(min(1.0, max(0.0, v)) for v in (r, g, b))


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.join(K.STAGED, "lighthouse.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    P = PAL
    rust = {"dark": P["band"]["dark"], "base": tuple((a + b) / 2 for a, b in zip(P["band"]["dark"], P["band"]["base"])), "light": P["band"]["base"]}
    rust = {k: (v[0], v[1] * 0.80, v[2] * 0.80) for k, v in rust.items()}
    arr = C.atlas({
        "stone": lambda h, w: K.ashlar(h, w, P["stone"], rows=8), "band": lambda h, w: K.ashlar(h, w, rust, rows=8, seed=1502, contrast=0.8), "step": lambda h, w: K.ashlar(h, w, P["step"], rows=3, seed=1503, swatch_name="rock"),
        "slate": lambda h, w: C.tex_slate(h, w, SLATE, rows=16),
        "ground": lambda h, w: C.tint(C.tex_earth(h, w), P["ground"]["light"]),
        "door": lambda h, w: K.swatch("timber", h, w, P["door"]["base"], rot=1),
        "copper": lambda h, w: C.tint(0.6 * K.swatch("plaster", h, w, P["copper"]["base"]) + 0.4 * K.swatch("rock", h, w, P["copper"]["base"]), K.mix(P["copper"]["base"], P["copper"]["light"], 0.25)),
        "wood": lambda h, w: K.swatch("timber", h, w, K.mix(P["barrel"]["light"], P["barrel"]["base"], 0.6)),
        "barrel": lambda h, w: K.swatch("timber", h, w, P["barrel"]["base"], rot=1),
        "rope": lambda h, w: C.tint(C.tex_rope(h, w), P["rope"]["light"]),
        "rock": lambda h, w: K.swatch("rock", h, w, P["rock"]["light"]),
        "ridge": lambda h, w: K.swatch("clay", h, w, P["ridge"]["light"]),
    })
    B = build()
    L, piv = lamp()
    K.turn_front(B, L)
    tris = K.export(B, {"lamp": (L, K.turned(piv))}, out, arr, lambda b: C.weather(b, extra, ground=0.3))
    print("LIGHTHOUSE_TRIANGLES", tris)
    print("LIGHTHOUSE_BYTES", os.path.getsize(out))
    print("LIGHTHOUSE_OUT", out)


if __name__ == "__main__":
    main()
