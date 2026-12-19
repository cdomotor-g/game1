"""The Tannery (building id "tannery", model id "tannery-plaster"), built to its look sheet and spec:
docs/art/sheets/tannery.png and tannery.md.

    blender --background --python tools/blender/build_tannery.py -- [--out PATH]

A long low one-storey workshop of timber framing with pale lime-washed plaster panels, 3.6 m across the gables and 6.0 m long, the
ridge running front to back, under steep shaggy ochre thatch at 45 degrees (a straw cutout fringe, an alpha test, never blended).
No chimney. Front gable: a plank door, centred, on a stone step; one small shuttered window high in the gable above it; a tall
stack of folded hides on a board left of the door; a scraping beam (a smooth log sloped on two legs, a hide over it) right of it.
Right side: two small shuttered windows; a long timber drying rack on brackets under the eave, fixed to the wall, with five
stretched hides hanging straight down from its rail; three square stone-lined soaking pits side by side along the wall foot, dark
water in each, a paddle leaning in one. Back: one small shuttered window, plain thatch; the rack and the end pit end-on at the
left foot.

Slips in the sheet, as the spec says: three pits, not four; the hide stack is left of the door; the scraping beam is right of it.
The pits are sunk in look only: stone rims standing on the ground with the dark water just below their tops.

Modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [3.6, 6.0].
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

bh.rng.seed(941)
rng = bh.rng

L, D = 6.0, 3.6
HW, HD = L / 2, D / 2
ZH = 2.5
PITCH = 1.0                        # 45 degrees
EAVE, GABLE = 0.5, 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
XR = HW + GABLE
DOOR_HALF, DOOR_H = 0.45, 2.0
STEP_H = 0.12
RACK_Z = 1.75
PIT_X = (-1.8, 0.0, 1.8)
PIT_S, PIT_W = 1.7, 0.26            # a pit's outer size and rim width
PIT_Y = -(HD + 0.15 + PIT_S / 2)    # the pits' centre line along the right wall (modelled -y)
RIM_H, WATER_Z = 0.5, 0.42
HIDES = []                          # (x) of each hanging hide, for the stain under the rack

TILES = {
    "plaster": (0, 256, 256, 512),
    "thatch": (256, 256, 512, 512),
    "stone": (0, 128, 256, 256),
    "wood": (256, 128, 512, 256),
    "hide": (0, 0, 256, 128),
}
PAL = C.palette("tannery")
SWATCHES = [
    (0.030, 0.030, 0.034),    # 0 dark: shutters' gaps, panes
    (0.14, 0.14, 0.16),       # 1 iron: hinges, straps
    (0.055, 0.075, 0.085),    # 2 pit water, darker still than the sawmill's channel (judged by eye from the sheet)
    (0.44, 0.37, 0.24),       # 3 rope
]


def hide_cell(h, w):
    """Reddish-brown hide with faint veining, in the palette's hide colours."""
    dark, base, light = (np.array(PAL["hide"][k]) for k in ("dark", "base", "light"))
    t = bh.fbm(h, w, 7, 14, 4, 942)
    col = dark + (base - dark) * (0.45 + 1.0 * t)[..., None]
    v = bh.fbm(h, w, 20, 20, 2, 943)
    col = col + (light - base) * np.clip(v - 0.62, 0, 1)[..., None] * 1.8
    return np.clip(col, 0, 1)


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def poly(B, tile, pts, want, ref=1.0):
    f = B.quad([B.bm.verts.new(p) for p in pts], want)
    B.assign([f], tile, ref=ref)
    return f


def hide(B, cx, y, ztop, w, ln, flip=1):
    """One stretched hide hanging straight down from the rail: a ragged outline, two-sided."""
    u = [(-0.5, 0), (0.5, 0), (0.6, -0.3), (0.48, -0.6), (0.56, -0.86), (0.3, -1.0), (0.1, -0.85), (-0.12, -1.0), (-0.38, -0.84), (-0.55, -0.52), (-0.46, -0.26)]
    for side in (1, -1):
        pts = [(cx + a * w, y + side * 0.012 + 0.015 * math.sin(a * 5 + b * 4), ztop + b * ln) for a, b in u]
        poly(B, "hide", pts if side > 0 else pts[::-1], (0, side, 0), ref=0.9)


# ------------------------------------------------------------------ walls and frame
def window(B, ax, s, u, zc, w=0.5, h=0.6):
    """A small shuttered window, the two leaves closed: frame, leaves of boards with ledges and iron straps."""
    def put(tile, n, a, th, hh, zz, du=0.0, **kw):
        if ax == "y":
            return B.box(tile, (u + du, s * (HD + n), zz), (a, th, hh), **kw)
        return B.box(tile, (s * (HW + n), u + du, zz), (th, a, hh), **kw)
    put("wood", 0.04, w + 0.2, 0.08, 0.09, zc + h / 2 + 0.07, bevel=0.008, ref=0.4)
    put("wood", 0.06, w + 0.26, 0.12, 0.08, zc - h / 2 - 0.06, bevel=0.008, ref=0.4)
    for sd in (-1, 1):
        put("wood", 0.04, 0.09, 0.08, h + 0.2, zc, du=sd * (w / 2 + 0.07), bevel=0.008, ref=0.4)
        for k in range(2):
            put("wood", 0.075, w / 4 - 0.006, 0.04, h + 0.06, zc, du=sd * (w / 8 + k * w / 4), bevel=0.005, ref=0.3)
        for z in (zc - h * 0.3, zc + h * 0.3):
            put("sw1", 0.105, w / 2 - 0.04, 0.02, 0.05, z, du=sd * (w / 4))
    put("sw0", 0.02, 0.012, 0.03, h, zc)


def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "plaster", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0.0, ZH, (0, sy, 0), ref=2.4, du=1.5, dv=1.25)
    for sx in (-1, 1):
        C.panel_wall(B, "plaster", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0.0, ZH + 0.001, (sx, 0, 0), ref=2.4, du=1.2, dv=1.25)
        C.panel_wall(B, "plaster", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=2.4, du=HD / 2, top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    # the timber frame, proud of the plaster
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * (HW + 0.02), sy * (HD + 0.02), ZH / 2), (0.17, 0.17, ZH + 0.04), bevel=0.012, orient="long", ends=True)
    for sy in (-1, 1):
        B.box("wood", (0, sy * (HD + 0.035), 0.1), (L + 0.2, 0.09, 0.2), bevel=0.01, orient="long", ends=True)
        B.box("wood", (0, sy * (HD + 0.035), ZH - 0.1), (L + 0.2, 0.09, 0.18), bevel=0.01, orient="long", ends=True)
        B.box("wood", (0, sy * (HD + 0.03), 1.25), (L, 0.07, 0.1), bevel=0.008, orient="long")
        for xx in (-1.0, 1.0, -2.95 + 0.0, 2.95):
            B.box("wood", (xx, sy * (HD + 0.03), ZH / 2), (0.12, 0.08, ZH), bevel=0.01, orient="long", ends=True)
    for sx in (-1, 1):
        B.box("wood", (sx * (HW + 0.035), 0, 0.1), (0.09, D + 0.2, 0.2), bevel=0.01, orient="long", ends=True)
        B.box("wood", (sx * (HW + 0.035), 0, ZH - 0.05), (0.1, D + 0.3, 0.16), bevel=0.01, orient="long", ends=True)       # the tie beam
        B.box("wood", (sx * (HW + 0.03), 0, ZH + 0.9), (0.09, 0.12, 1.8), bevel=0.01, orient="long", ends=True)          # king post
        for sy in (-1, 1):
            B.beam((sx * (HW + 0.035), sy * (HD - 0.05), ZH + 0.1), (sx * (HW + 0.035), sy * 0.12, peak_y(0) - 0.15), 0.08, 0.11, bevel=0.01)
        B.box("wood", (sx * (HW + 0.03), 0, 1.25), (0.08, D, 0.1), bevel=0.008, orient="long")
    # windows: two shuttered on each long side, one high in the front gable, one small one on the back
    for sy in (-1, 1):
        for u in (-1.95, 1.95):
            window(B, "y", sy, u, 1.45)
    window(B, "x", -1, 0.0, 3.35, w=0.5, h=0.55)
    window(B, "x", 1, 0.0, 1.45)


def door(B):
    x, zb = -HW, STEP_H
    for sy in (-1, 1):
        B.box("wood", (x - 0.06, sy * (DOOR_HALF + 0.09), zb + DOOR_H / 2 + 0.05), (0.12, 0.16, DOOR_H + 0.1), bevel=0.01, orient="long", ref=0.7)
    B.box("wood", (x - 0.06, 0, zb + DOOR_H + 0.08), (0.12, 2 * DOOR_HALF + 0.34, 0.14), bevel=0.01, orient="long", ref=0.7)
    for k in range(4):
        B.box("wood", (x - 0.03, (k - 1.5) * DOOR_HALF / 2, zb + DOOR_H / 2), (0.07, DOOR_HALF / 2 - 0.012, DOOR_H), bevel=0.006, orient="long", ref=0.8)
    for z in (zb + 0.4, zb + DOOR_H - 0.4):
        B.box("sw1", (x - 0.075, -0.02, z), (0.02, 2 * DOOR_HALF - 0.1, 0.07))
    B.box("sw1", (x - 0.085, 0.3, zb + 1.0), (0.03, 0.04, 0.12))
    for xa, xb, h in ((x - 0.35, x, STEP_H * 2), (x - 0.7, x - 0.35, STEP_H)):                               # a stone step, two courses
        B.box("stone", ((xa + xb) / 2, 0, h / 2), (xb - xa, 1.4, h), bevel=0.015, edges="vtop", ref=(1.0, 1.0), jitter=0.004)


# ------------------------------------------------------------------ the thatch
def thatch(B):
    N = round(2 * XR / 0.7)
    for s in (-1, 1):
        n_out = Vector((0, s * PITCH, 1)).normalized()
        d_up = Vector((0, -s, PITCH)).normalized()

        def P(t, u, s=s):
            return Vector((-XR + 2 * XR * u, s * ROOF_HW * (1 - t), ZE + ROOF_HW * PITCH * t - 0.04 * math.sin(math.pi * u) * t))
        C.thatch_slab(B, P, n_out, d_up, 6, N, T=0.2, step=0.02)
        B.assign([B.quad([B.bm.verts.new(P(0, 0)), B.bm.verts.new(P(0, 1)), B.bm.verts.new(P(1, 1)), B.bm.verts.new(P(1, 0))], -n_out)], "wood", ref=2.0)
        for sx in (-1, 1):                                                                                      # a shaggy edge up each gable
            xe = sx * (XR - 0.03)
            a, b = Vector((xe, s * ROOF_HW, ZE)), Vector((xe, 0, ZA))
            B.beam(a + n_out * 0.1, b + n_out * 0.1, 0.1, 0.3, tile="thatch", bevel=0.0)
    zc = ZA + 0.2
    C.frustum(B, "thatch", (-XR - 0.05, 0, zc), (XR + 0.05, 0, zc), 0.3, 0.3, n=8, ref=(0.6, 0.6), smooth=True, rot=math.pi / 8)    # the ridge roll


# ------------------------------------------------------------------ the rack, the pits, the hides
def rack(B):
    """A long timber drying rack on brackets under the eave of the right wall, five stretched hides hanging straight down."""
    y = -(HD + 0.4)
    B.box("wood", (0, y, RACK_Z), (4.6, 0.1, 0.1), bevel=0.01, orient="long", ref=0.7, ends=True)
    for xx in (-2.2, -0.75, 0.75, 2.2):
        B.beam((xx, -HD - 0.02, RACK_Z + 0.55), (xx, y, RACK_Z + 0.03), 0.08, 0.08, bevel=0.008)
        B.box("wood", (xx, -HD - 0.04, RACK_Z + 0.2), (0.09, 0.09, 0.5), bevel=0.006, ref=0.4)
    for i in range(5):
        x = -1.9 + i * 0.95 + rng.uniform(-0.05, 0.05)
        HIDES.append(x)
        hide(B, x, y - 0.02, RACK_Z - 0.04, rng.uniform(0.62, 0.8), rng.uniform(1.0, 1.25))


def pits(B):
    """Three square stone-lined soaking pits side by side along the foot of the right wall; dark water just below each rim; a paddle."""
    for px in PIT_X:
        for sy in (-1, 1):
            B.box("stone", (px, PIT_Y + sy * (PIT_S - PIT_W) / 2, RIM_H / 2), (PIT_S, PIT_W, RIM_H), bevel=0.02, edges="vtop", ref=(1.0, 0.5), jitter=0.006)
        for sx in (-1, 1):
            B.box("stone", (px + sx * (PIT_S - PIT_W) / 2, PIT_Y, RIM_H / 2), (PIT_W, PIT_S - 2 * PIT_W + 0.02, RIM_H), bevel=0.02, edges="vtop", ref=(1.0, 0.5), jitter=0.006)
        B.box("stone", (px, PIT_Y, 0.06), (PIT_S - 2 * PIT_W + 0.04, PIT_S - 2 * PIT_W + 0.04, 0.12), ref=0.6)                  # the floor
        B.box("sw2", (px, PIT_Y, WATER_Z - 0.02), (PIT_S - 2 * PIT_W, PIT_S - 2 * PIT_W, 0.04))
    # a paddle leaning in the right-hand pit against the wall
    px = PIT_X[2]
    B.beam((px + 0.1, PIT_Y + 0.35, 0.3), (px + 0.1, -HD - 0.14, 1.75), 0.06, 0.06, bevel=0.005)
    B.box("wood", (px + 0.1, PIT_Y + 0.5, 0.52), (0.26, 0.06, 0.38), rotm=Matrix.Rotation(0.0, 3, "Y"), bevel=0.006, ref=0.4)


def front_props(B):
    # a tall stack of folded hides on a board, left of the door (modelled +y): the stack stays under the window sills
    bx, by = -HW - 0.75, 1.55
    B.box("wood", (bx, by, 0.05), (1.15, 1.0, 0.1), bevel=0.008, ref=0.7)
    for k in range(11):
        B.box("hide", (bx + rng.uniform(-0.03, 0.03), by + rng.uniform(-0.03, 0.03), 0.13 + k * 0.09), (0.88 + rng.uniform(-0.03, 0.03), 0.74, 0.085),
              bevel=0.012, edges="vtop", ref=0.9, jitter=0.012)
    # a scraping beam, right of the door (modelled -y): a smooth log sloped on two legs, a hide over it
    p0 = Vector((-HW - 1.0, -1.25, 0.62))
    p1 = Vector((-HW - 1.0, -2.95, 1.0))
    C.frustum(B, "wood", p0, p1, 0.17, 0.17, n=10, ref=(1.2, 0.5), smooth=True)
    for t, hh in ((0.25, 0.55), (0.78, 0.8)):
        c = p0 + (p1 - p0) * t
        for dx in (-0.3, 0.3):
            B.beam((c.x + dx * 0.9, c.y, 0.0), (c.x, c.y, c.z - 0.08), 0.07, 0.07, bevel=0.005)
    cm = p0 + (p1 - p0) * 0.45
    for sx in (-1, 1):
        B.box("hide", (cm.x + sx * 0.08, cm.y, cm.z + 0.12 - 0.04), (0.16, 0.8, 0.03), rotm=Matrix.Rotation(sx * 0.55, 3, "Y"), jitter=0.01, ref=0.8)
    B.box("hide", (cm.x - 0.42, cm.y + 0.05, cm.z - 0.2), (0.03, 0.55, 0.45), jitter=0.015, ref=0.8)


def build():
    B = C.Builder()
    walls(B)
    door(B)
    thatch(B)
    rack(B)
    pits(B)
    front_props(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("plaster", "timber", "thatch", "stone")}
BROWN = (0.62, 0.42, 0.28)


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["plaster"]:
        damp = (1 - bh._sm(0.1, 0.9, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["plaster"], 0.9 * damp + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        if n.y < -0.5 and p.z < RACK_Z + 0.2:                                                          # brown stains below the rack
            for hx in HIDES:
                t = max(0.0, 1 - abs(p.x - hx) / 0.5) * (0.5 + 0.5 * bh.vnoise3(Vector((p.x * 6, 0, p.z)), 0.3))
                t *= 0.7 * (1 - 0.5 * bh._sm(0.4, 1.8, RACK_Z + 0.2 - p.z))
                rgb = tuple(c * (1 - t) + c * b * t for c, b in zip(rgb, BROWN))
    elif kd == K["wood"]:
        rgb = to_dark(rgb, DK["timber"], 0.3 * bh.vnoise3(p, 0.4) + 0.35 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.6)
    elif kd == K["stone"]:
        damp = (1 - bh._sm(0.0, 0.7, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.4))
        rgb = to_dark(rgb, DK["stone"], 0.6 * damp + 0.3 * bh.vnoise3(p, 0.3))
        if p.y < -HD - 0.1 and p.z > 0.3:                                                              # the rims stained dark by the soaking
            rgb = to_dark(rgb, DK["stone"], 0.35)
    elif kd == K["thatch"]:
        rgb = to_dark(rgb, DK["thatch"], 0.45 * bh.vnoise3(p, 0.6) + (0.5 if n.z < -0.2 else 0))
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "tannery-plaster.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "plaster": lambda h, w: C.swatch_cell("plaster", h, w, PAL["plaster"]["base"]),
        "thatch": lambda h, w: C.tint(bh.tex_thatch(h, w), PAL["thatch"]["base"]),
        "stone": lambda h, w: C.tex_slabs(h, w, PAL["stone"], rows=5, seed=944),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"]),
        "hide": hide_cell,
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[], straw=True)
    print("TANNERY_TRIANGLES", tris)
    print("TANNERY_BYTES", os.path.getsize(out))
    print("TANNERY_OUT", out)


if __name__ == "__main__":
    main()
