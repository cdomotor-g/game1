"""The Charcoal Kiln (building id "charcoal-kiln", model id "charcoal-kiln-timber"), built to its look sheet and spec:
docs/art/sheets/charcoal-kiln.png and charcoal-kiln.md.

    blender --background --python tools/blender/build_charcoal_kiln.py -- [--out PATH]

A small colliers' hut of rough grey-brown boards, 3.2 m across the gables and 3.6 m long, the ridge running front to back, under steep
straw thatch at 45 degrees with a bound ridge (a straw cutout fringe, an alpha test, never blended). No chimney. Two charcoal stacks, one
close against each long side, the same size and lower than the eaves: a ring of upright logs (cut ends showing growth rings) round the
foot and a lumpy dome of dark earth and turf above, a small iron vent on the top of each with a `smoke_point` over it. Front gable: a
plank door, centred; a pile of cut billets (ends showing rings) left of it; a long-handled rake leaning right of it. Right side: one
small shuttered window above the nearest stack. Back: a small shuttered window high in the gable and a wicker basket of charcoal at the
foot of the wall.

Slip in the sheet, as the spec says: the right side leaves out the rake at the front end (kept).

Modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the hut: `walls` is [gable width, length] = [3.2, 3.6]. The stacks stand either side of it.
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

bh.rng.seed(1201)
rng = bh.rng

L, D = 3.6, 3.2
HW, HD = L / 2, D / 2
ZH = 2.2
PITCH = 1.0                          # 45 degrees
EAVE, GABLE = 0.4, 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
XR = HW + GABLE
Z0 = 0.1                             # the board walls stand on a low sill
DOOR_HALF, DOOR_H = 0.4, 1.7
CROWN = 0.02
RS = 1.6                             # a stack's radius at the foot (ring of logs)
STACK_Y = HD + RS - 0.15             # a stack's centre, the ring just touching the wall
RING_H, DOME_H = 0.5, 0.95
SMOKES = []

TILES = {
    "planks": (0, 256, 256, 512),
    "thatch": (256, 256, 512, 512),
    "earth": (0, 128, 128, 256),
    "logends": (128, 128, 256, 256),
    "wood": (256, 128, 384, 256),
    "wicker": (384, 128, 512, 256),
    "coal": (0, 0, 128, 128),
    "bark": (128, 0, 256, 128),
    "ground": (256, 40, 384, 128),
}
PAL = C.palette("charcoal-kiln")
SWATCHES = [
    (0.030, 0.030, 0.034),    # 0 dark: shutter gaps
    (0.13, 0.13, 0.15),       # 1 iron: vents, straps, rake head
    (0.05, 0.05, 0.05),       # 2 the basket's black charcoal
]


def retint(a, base):
    return np.clip(a / np.maximum(a.mean(axis=(0, 1)), 1e-4) * np.array(base), 0, 1)


def earth_cell(h, w):
    """Dark crumbly earth and turf: soft clods in the palette's earth, flecked with dry grass and a few green tufts (no hard cells)."""
    pal = PAL["earth"]
    dark, base, light = (np.array(pal[k]) for k in ("dark", "base", "light"))
    t = 0.55 * bh.fbm(h, w, 5, 5, 4, 1202) + 0.45 * bh.fbm(h, w, 14, 14, 3, 1203)
    a = dark[None, None, :] + (base - dark)[None, None, :] * (0.5 + 1.1 * t)[..., None]
    r = np.random.default_rng(1204)
    a = a * (0.9 + 0.2 * r.random((h, w)))[..., None]
    for _ in range(h * w // 70):
        x, y = r.integers(0, w), r.integers(0, h)
        u = r.random()
        c = np.array((0.18, 0.25, 0.09)) if u < 0.45 else np.array((0.30, 0.25, 0.12)) if u < 0.85 else np.array(light)
        for k in range(int(r.integers(3, 9))):
            if y - k >= 0:
                a[y - k, min(w - 1, x + k // 3)] = c * (0.8 + 0.4 * r.random())
    return np.clip(a, 0, 1)


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def put(B, ax, s, u, tile, n, a, th, hh, zz, du=0.0, **kw):
    if ax == "y":
        return B.box(tile, (u + du, s * (HD + n), zz), (a, th, hh), **kw)
    return B.box(tile, (s * (HW + n), u + du, zz), (th, a, hh), **kw)


def window(B, ax, s, u, zc, w=0.5, h=0.6):
    """A small shuttered window, the two leaves closed: frame, leaves of boards with ledges and iron straps."""
    put(B, ax, s, u, "wood", 0.04, w + 0.2, 0.08, 0.09, zc + h / 2 + 0.07, bevel=0.008, ref=0.4)
    put(B, ax, s, u, "wood", 0.06, w + 0.26, 0.12, 0.08, zc - h / 2 - 0.06, bevel=0.008, ref=0.4)
    for sd in (-1, 1):
        put(B, ax, s, u, "wood", 0.04, 0.09, 0.08, h + 0.2, zc, du=sd * (w / 2 + 0.07), bevel=0.008, ref=0.4)
        for k in range(2):
            put(B, ax, s, u, "wood", 0.075, w / 4 - 0.006, 0.04, h + 0.06, zc, du=sd * (w / 8 + k * w / 4), bevel=0.005, ref=0.3)
        for z in (zc - h * 0.3, zc + h * 0.3):
            put(B, ax, s, u, "sw1", 0.105, w / 2 - 0.04, 0.02, 0.05, z, du=sd * (w / 4))
    put(B, ax, s, u, "sw0", 0.02, 0.012, 0.03, h, zc)


# ------------------------------------------------------------------ the hut
def walls(B):
    n = int(L / 0.26)
    C.plank_wall(B, "planks", (-HW, HD, 0), (HW, HD, 0), n, lambda u: ZH, (0, 1, 0), z0=Z0, crown=CROWN)
    C.plank_wall(B, "planks", (HW, -HD, 0), (-HW, -HD, 0), n, lambda u: ZH, (0, -1, 0), z0=Z0, crown=CROWN)
    for sx in (-1, 1):
        a, b = (-HD, HD) if sx < 0 else (HD, -HD)
        C.plank_wall(B, "planks", (sx * HW, a, 0), (sx * HW, b, 0), 12,
                     lambda u, a=a, b=b: peak_y(a + (b - a) * u), (sx, 0, 0), z0=Z0, crown=CROWN)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * HW, sy * HD, (Z0 + ZH + 0.06) / 2), (0.16, 0.16, ZH - Z0 + 0.06), bevel=0.014, orient="long", ends=True, ref=1.0)
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD + 0.04), ZH - 0.09), (L + 0.3, 0.08, 0.13), bevel=0.01, orient="long", ends=True, ref=1.0)
        B.box("wood", (0, sy * (HD + 0.04), Z0 / 2), (L + 0.2, 0.12, Z0), bevel=0.01, orient="long", ends=True, ref=1.0)
    for sx in (-1, 1):
        B.box("wood", (sx * (HW + 0.04), 0, Z0 / 2), (0.12, D + 0.2, Z0), bevel=0.01, orient="long", ends=True, ref=1.0)
        B.box("wood", (sx * (HW + 0.04), 0, ZH - 0.05), (0.09, D + 0.3, 0.12), bevel=0.01, orient="long", ends=True)
    window(B, "y", -1, 0.0, 1.75, w=0.5, h=0.5)                          # the right side (-y): above the nearest stack
    window(B, "x", 1, 0.0, 2.75, w=0.42, h=0.46)                         # back: high in the gable


def door(B):
    x, zb = -HW, Z0
    for sy in (-1, 1):
        B.box("wood", (x - 0.05, sy * (DOOR_HALF + 0.08), zb + DOOR_H / 2 + 0.05), (0.1, 0.14, DOOR_H + 0.1), bevel=0.01, orient="long", ref=0.7)
    B.box("wood", (x - 0.05, 0, zb + DOOR_H + 0.08), (0.1, 2 * DOOR_HALF + 0.3, 0.13), bevel=0.01, orient="long", ref=0.7)
    for k in range(4):
        B.box("wood", (x - 0.02, (k - 1.5) * DOOR_HALF / 2, zb + DOOR_H / 2), (0.06, DOOR_HALF / 2 - 0.012, DOOR_H), bevel=0.006, orient="long", ref=0.8)
    for z in (zb + 0.4, zb + DOOR_H - 0.4):
        B.box("sw1", (x - 0.065, 0.0, z), (0.02, 2 * DOOR_HALF - 0.08, 0.07))
    B.box("sw1", (x - 0.08, 0.26, zb + 0.9), (0.03, 0.04, 0.12))
    B.box("wood", (x - 0.35, 0, 0.05), (0.7, 1.1, 0.1), bevel=0.012, ref=0.8)                                         # a plank step


def thatch(B):
    N = round(2 * XR / 0.7)
    for s in (-1, 1):
        n_out = Vector((0, s * PITCH, 1)).normalized()
        d_up = Vector((0, -s, PITCH)).normalized()

        def P(t, u, s=s):
            return Vector((-XR + 2 * XR * u, s * ROOF_HW * (1 - t), ZE + ROOF_HW * PITCH * t - 0.04 * math.sin(math.pi * u) * t))
        C.thatch_slab(B, P, n_out, d_up, 7, N, T=0.2, step=0.02)
        B.assign([B.quad([B.bm.verts.new(P(0, 0)), B.bm.verts.new(P(0, 1)), B.bm.verts.new(P(1, 1)), B.bm.verts.new(P(1, 0))], -n_out)], "wood", ref=2.0)
        for sx in (-1, 1):                                                                                      # a shaggy edge up each gable
            xe = sx * (XR - 0.03)
            a, b = Vector((xe, s * ROOF_HW, ZE)), Vector((xe, 0, ZA))
            B.beam(a + n_out * 0.1, b + n_out * 0.1, 0.1, 0.3, tile="thatch", bevel=0.0)
    zc = ZA + 0.2
    C.frustum(B, "thatch", (-XR - 0.05, 0, zc), (XR + 0.05, 0, zc), 0.28, 0.28, n=8, ref=(0.6, 0.6), smooth=True, rot=math.pi / 8)    # the bound ridge
    for x in np.linspace(-XR + 0.3, XR - 0.3, 7):
        C.frustum(B, "wood", (x, 0, zc), (x + 0.04, 0, zc), 0.31, 0.31, n=8, caps=(False, False), ref=0.3)


# ------------------------------------------------------------------ the two stacks
def log_up(B, x, y, h, r):
    """An upright log: bark on its sides, a cut end with growth rings on top."""
    C.frustum(B, "bark", (x, y, 0.0), (x, y, h), r, r * 0.97, n=7, caps=(False, False), ref=(0.8, 0.8), rot=rng.uniform(0, 1))
    C.frustum(B, "logends", (x, y, h), (x, y, h + 0.012), r * 0.97, r * 0.97, n=7, ref=0.35)


def stack(B, sy):
    """One charcoal stack against the long side `sy` (-1 right, 1 left): a ring of upright logs, a dome of dark earth and turf with a few
    lumps and tufts, a small iron vent with a cap on the top and a smoke point over it."""
    cy = sy * STACK_Y
    n = 26
    for i in range(n):
        a = 2 * math.pi * i / n
        lh = RING_H * rng.uniform(0.9, 1.08)
        log_up(B, math.cos(a) * (RS - 0.1), cy + math.sin(a) * (RS - 0.1), lh, rng.uniform(0.095, 0.115))
    base = RING_H * 0.92
    rings = 11
    prev = None
    for k in range(rings):
        t0, t1 = k / rings, (k + 1) / rings
        a0, a1 = t0 * math.pi / 2, t1 * math.pi / 2
        r0, r1 = (RS - 0.08) * math.cos(a0), (RS - 0.08) * math.cos(a1)
        z0, z1 = base + DOME_H * math.sin(a0), base + DOME_H * math.sin(a1)
        C.frustum(B, "earth", (0, cy, z0), (0, cy, z1), r0, max(r1, 0.001), n=18, caps=(False, False), ref=(1.4, 1.4), smooth=True, rot=0.1 * k)
    top = base + DOME_H
    for _ in range(30):                                                                                         # clods and tufts on the dome
        a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(0.05, 0.92) * (RS - 0.2)
        zz = base + DOME_H * math.sqrt(max(0.0, 1 - (rr / (RS - 0.08)) ** 2))
        C.sphere(B, "earth", (math.cos(a) * rr, cy + math.sin(a) * rr, zz), (rng.uniform(0.07, 0.14), rng.uniform(0.07, 0.14), rng.uniform(0.04, 0.08)), seg=6, rings=3, smooth=False)
    # the vent: a short iron tube with a little cap on struts
    C.frustum(B, "sw1", (0, cy, top - 0.04), (0, cy, top + 0.2), 0.085, 0.07, n=8, caps=(False, False))
    C.frustum(B, "sw1", (0, cy, top + 0.2), (0, cy, top + 0.27), 0.14, 0.02, n=8, caps=(False, True))
    SMOKES.append(Vector((0, cy, top + 0.5)))


# ------------------------------------------------------------------ the yard
def billets(B):
    """A neat pile of cut billets left of the door (modelled +y), lying with their ends toward the front: rows 5, 4, 3, 2, 1."""
    px, py = -HW - 0.75, HD - 0.1
    r = 0.115
    rows = (5, 4, 3, 2)
    for ri, cnt in enumerate(rows):
        for k in range(cnt):
            y = py + (k - (cnt - 1) / 2) * (2 * r + 0.012)
            z = r + 0.01 + ri * (2 * r - 0.02)
            ln = rng.uniform(0.9, 1.05)
            C.frustum(B, "bark", (px + 0.5 * ln - 0.2, y, z), (px - 0.5 * ln + 0.2, y, z), r, r * 0.96, n=8, caps=(False, False), ref=(0.8, 0.8), rot=rng.uniform(0, 1))
            C.frustum(B, "logends", (px - 0.5 * ln + 0.2, y, z), (px - 0.5 * ln + 0.19, y, z), r * 0.96, r * 0.96, n=8, ref=0.3)
    for cnt, z in ((5, 0.0),):                                                                                     # chocks under the end rows
        B.box("wood", (px, py - 0.7, 0.03), (0.12, 0.06, 0.06), ref=0.2)


def rake(B):
    """A long-handled rake leaning on the wall right of the door (modelled -y): a pole, a crossbar with iron tines."""
    p0, p1 = Vector((-HW - 0.45, -HD + 0.42, 0.04)), Vector((-HW - 0.05, -HD + 0.78, 2.0))
    B.beam(p0, p1, 0.05, 0.05, tile="wood", bevel=0.004)
    hd = Vector((p0.x + 0.1, p0.y - 0.03, 0.11))
    B.box("wood", (hd.x, hd.y, hd.z), (0.05, 0.52, 0.05), bevel=0.004, ref=0.3)
    for k in range(7):
        B.box("sw1", (hd.x - 0.02, hd.y - 0.22 + k * 0.073, 0.05), (0.02, 0.02, 0.1))
    B.beam((p0.x + 0.06, p0.y + 0.01, 0.35), (hd.x, hd.y, hd.z), 0.03, 0.03, tile="wood", bevel=0.0)


def basket(B):
    """A wicker basket of charcoal at the foot of the back wall (modelled +x)."""
    cx, cy = HW + 0.4, 0.95
    C.frustum(B, "wicker", (cx, cy, 0.0), (cx, cy, 0.42), 0.26, 0.34, n=12, caps=(True, False), ref=(0.6, 0.6), smooth=False)
    C.frustum(B, "wicker", (cx, cy, 0.4), (cx, cy, 0.46), 0.35, 0.34, n=12, caps=(False, False), ref=(0.6, 0.2))
    for k in range(10):
        a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(0.0, 0.2)
        C.sphere(B, "coal", (cx + math.cos(a) * rr, cy + math.sin(a) * rr, 0.46 + 0.1 * (1 - rr / 0.2)), (rng.uniform(0.07, 0.1), rng.uniform(0.07, 0.1), rng.uniform(0.05, 0.08)), seg=5, rings=3, smooth=False, ref=0.4)
    B.beam((cx, cy - 0.34, 0.42), (cx, cy + 0.34, 0.42), 0.03, 0.03, tile="wicker", bevel=0.0)


def ground(B):
    C.ground_patch(B, "ground", (0.0, 0.0), HW + 1.9, STACK_Y + RS + 0.6, n=44, z=0.02, jitter=0.07)


def build():
    B = C.Builder()
    ground(B)
    walls(B)
    door(B)
    thatch(B)
    for sy in (-1, 1):
        stack(B, sy)
    billets(B)
    rake(B)
    basket(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("timber", "thatch", "earth", "ground")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["planks"] or kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.35 * (1 - bh._sm(0.1, 0.9, p.z)))
        near = max(0.0, (abs(p.y) - (HD - 0.5)) / 0.9)                                                     # soot on the boards nearest the stacks
        rgb = to_dark(rgb, DK["timber"], 0.55 * min(1.0, near) * (1 - bh._sm(1.0, 2.4, p.z)) * (0.6 + 0.4 * bh.vnoise3(p, 0.5)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.5)
    elif kd == K["thatch"]:
        rgb = to_dark(rgb, DK["thatch"], 0.4 * bh.vnoise3(p, 0.6) + (0.5 if n.z < -0.2 else 0))
        if n.z > 0.2 and n.y < -0.1 and p.y < -0.3:                    # a little moss/damp on the shaded (north, -y) slope
            m = max(0.0, bh.vnoise3(p, 0.8) * 1.4 - 0.5)
            rgb = (rgb[0] * (1 - 0.25 * m), rgb[1] * (1 + 0.04 * m), rgb[2] * (1 - 0.3 * m))
    elif kd == 7:                                                                                               # the straw cards: older and browner than the cutout's own tone
        rgb = (rgb[0] * 0.62, rgb[1] * 0.50, rgb[2] * 0.36)
    elif kd == K["earth"]:
        rgb = to_dark(rgb, DK["earth"], 0.35 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5) + 0.4 * bh._sm(1.0, 1.5, p.z))   # sooty near the vent
    elif kd == K["ground"]:
        coal = max(0.0, 1 - math.hypot(p.x, abs(p.y) - STACK_Y) / (RS + 0.4))
        rgb = to_dark(rgb, DK["ground"], 0.6 * coal + 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, 0)), 0.5))   # charcoal dust under the stacks
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "charcoal-kiln-timber.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "planks": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["timber"]["base"]) * 0.8, rot=1),
        "thatch": lambda h, w: C.swatch_cell("thatch", h, w, np.array(PAL["thatch"]["base"]) * 0.74),
        "earth": earth_cell,
        "logends": lambda h, w: C.tex_logends(h, w, PAL["endgrain"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["door"]["base"]) * 0.9),
        "wicker": lambda h, w: retint(C.tex_wicker(h, w), PAL["basket"]["base"]),
        "coal": lambda h, w: np.clip(C.structure(C._cells(h, w, 40, 1204, tone=(0.5, 0.5), edge=3.0), 0.5, 1.5)[..., None] * np.array(PAL["charcoal"]["base"]) * 1.1, 0, 1),
        "bark": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["logs"]["base"]) * 0.9, rot=1),
        "ground": lambda h, w: C.tex_grass(h, w, PAL["ground"]),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ s)) for s in SMOKES], straw=True)
    print("KILN_TRIANGLES", tris)
    print("KILN_BYTES", os.path.getsize(out))
    print("KILN_OUT", out)


if __name__ == "__main__":
    main()
