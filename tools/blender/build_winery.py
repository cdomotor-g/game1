"""The Winery (building id "winery", model id "winery-stone"), built to its look sheet and spec:
docs/art/sheets/winery.png and winery.md.

    blender --background --python tools/blender/build_winery.py -- [--out PATH]

A squat, broad press house of one and a half storeys in warm honey-coloured rubble stone laid in uneven courses with larger, squarer,
paler dressed corners, 3.6 m across the gables and 5.6 m long, the ridge running front to back, under low-pitched muted red clay
tile at 30 degrees. A short square stone stack with a hooded cap stands on the peak of the back gable (`smoke_point` on it). Front
gable: a wide arched double door of ochre planks, centred, under a round stone arch of voussoirs, on a worn flagged threshold; one
small round window in the gable above it; two big oak barrels lying on a timber cradle left of the door; a shallow wooden grape
tub on legs, heaped with dark grapes, right of it, a dark purple stain on the flags round it. Right side: two small arched windows
high on the wall; grapevines trained flat on a wooden trellis between the windows and the ground, three stems, leaves and
bunches of grapes; a low arched cellar hatch at the wall foot in the middle, its wooden flap propped open. Back: the stack on the
peak, one small window; the trellised vine end-on at the left edge.

Slip in the sheet, as the spec says: the side view's one barrel on a cradle and two standing up; two barrels lie on the cradle, as in
the front view.

Grapes have no palette swatch: a dark purple (sRGB 0.15, 0.07, 0.21) judged by eye against the sheet.

Modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z);
the right side is modelled -Y. Centred on the hall: `walls` is [gable width, length] = [3.6, 5.6].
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

bh.rng.seed(951)
rng = bh.rng

L, D = 5.6, 3.6
HW, HD = L / 2, D / 2
ZH = 3.5
PITCH = 0.577                      # 30 degrees
EAVE, GABLE = 0.4, 0.3
ROOF_HW = HD + EAVE
ZE = ZH - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
TT = 0.1
ZR = ZA + TT * math.sqrt(1 + PITCH ** 2)
XR = HW + GABLE
DOOR_R, SPRING, ZB = 0.85, 2.3, 0.12
CH_X0, CH_X1 = HW - 0.7, HW - 0.1
CH_TOP = ZR + 0.75
WINDOWS = []

TILES = {
    "rubble": (0, 256, 256, 512),
    "tile": (256, 256, 512, 512),
    "wood": (0, 128, 256, 256),          # ochre planks: the doors, the hatch flap
    "oak": (256, 128, 512, 256),         # oak: barrels, tub, cradle, trellis
    "dress": (0, 0, 256, 128),           # dressed stone: corners, arches, threshold
}
PAL = C.palette("winery")
SWATCHES = [
    (0.030, 0.030, 0.034),    # 0 dark: panes, the cellar's mouth
    (0.14, 0.14, 0.16),       # 1 iron: hoops, hinges, straps
    PAL["tile"]["base"],      # 2 clay: ridge cap
    (0.30, 0.38, 0.22),       # 3 vine leaf (judged by eye: grey-green on the sheet)
    PAL["vine"]["base"],      # 4 vine stem
    (0.15, 0.07, 0.21),       # 5 grapes (judged by eye)
    (0.55, 0.42, 0.28),       # 6 wine stain on the flags: set by the weathering, the flat colour is just oak
]


def rubble_cell(h, w):
    """Honey rubble in uneven courses: blocks of different heights and lengths, dark mortar lines."""
    base = np.array(PAL["stone"]["base"])
    a = C.swatch_cell("stone", h, w, base)
    a = 0.5 * a + 0.5 * base * C.structure(a, 0.8, 1.15)[..., None] ** 0.5
    r = np.random.default_rng(952)
    mortar = np.array(PAL["stone"]["dark"]) * 0.8
    y = 0
    while y < h:
        rh = int(r.integers(h // 11, h // 6))
        y1 = min(h, y + rh)
        x = -int(r.integers(0, 30))
        while x < w:
            bw = int(r.integers(int(rh * 0.9), int(rh * 2.6)))
            x0, x1 = max(0, x), min(w, x + bw)
            if x1 > x0:
                a[y:y1, x0:x1] *= 0.88 + 0.22 * r.random()
                a[y:y1, x0:x0 + 3] = mortar
                a[y:y + 3, x0:x1] *= 0.6
            x += bw
        a[y:y + 3] = mortar
        y = y1
    return np.clip(a, 0, 1)


def dress_cell(h, w):
    """Larger, squarer, paler dressed blocks with fine joints."""
    base = np.clip(np.array(PAL["stone"]["light"]) * 1.0, 0, 1)
    a = C.swatch_cell("stone", h, w, base)
    a = 0.3 * a + 0.7 * base * C.structure(a, 0.85, 1.12)[..., None] ** 0.5
    r = np.random.default_rng(953)
    joint = np.array(PAL["stone"]["dark"]) * 1.0
    rows = 3
    rh = h // rows
    for ry in range(rows):
        y0 = ry * rh
        x = -int(r.integers(0, 30))
        while x < w:
            bw = int(r.integers(int(rh * 1.2), int(rh * 2.0)))
            if 0 <= x < w:
                a[y0:y0 + rh, x:x + 2] = joint
            a[y0:y0 + rh, max(0, x):min(w, x + bw)] *= 0.94 + 0.12 * r.random()
            x += bw
        a[y0:y0 + 2] = joint
    return np.clip(a, 0, 1)


def peak_y(y):
    return ZH + (HD - abs(y)) * PITCH


def put(B, ax, s, u, tile, n, a, th, hh, zz, du=0.0, **kw):
    """A box on a wall: ax 'y' = the long wall at y = s*HD (u along x); ax 'x' = the gable at x = s*HW (u along y)."""
    if ax == "y":
        return B.box(tile, (u + du, s * (HD + n), zz), (a, th, hh), **kw)
    return B.box(tile, (s * (HW + n), u + du, zz), (th, a, hh), **kw)


def arch(B, ax, s, u, zspr, R, th=0.12, depth=0.24, n=9, tile="dress"):
    """A round arch of voussoirs over an opening of radius R springing at height zspr."""
    rc = R + depth / 2
    tang = 2 * rc * math.sin(math.pi / (2 * n)) * 1.04
    for k in range(n):
        a = math.pi * (k + 0.5) / n
        du, dz = rc * math.cos(a), rc * math.sin(a)
        if ax == "x":
            B.box(tile, (s * (HW + th / 2), u + du, zspr + dz), (th, tang, depth), rotm=Matrix.Rotation(a - math.pi / 2, 3, "X"), bevel=0.01, ref=0.5)
        else:
            B.box(tile, (u + du, s * (HD + th / 2), zspr + dz), (tang, th, depth), rotm=Matrix.Rotation(math.pi / 2 - a, 3, "Y"), bevel=0.01, ref=0.5)


def arched_dark(B, ax, s, u, z0, zspr, R, n=10):
    """The dark of an arched opening: a polygon with a round head."""
    pts = [(-R, z0), (R, z0)] + [(R * math.cos(math.pi * k / n), zspr + R * math.sin(math.pi * k / n)) for k in range(0, n + 1)]
    out = []
    for du, z in pts:
        out.append((s * (HW + 0.01), u + du, z) if ax == "x" else (u + du, s * (HD + 0.01), z))
    f = B.quad([B.bm.verts.new(p) for p in out], (s, 0, 0) if ax == "x" else (0, s, 0))
    B.assign([f], "sw0")


def arched_window(B, s, u, zc=2.35, w=0.19, h=0.64):
    WINDOWS.append((u, s, zc))
    zspr = zc + h / 2 - w
    arched_dark(B, "y", s, u, zc - h / 2, zspr, w)
    arch(B, "y", s, u, zspr, w, th=0.1, depth=0.14, n=7)
    put(B, "y", s, u, "dress", 0.05, 2 * w + 0.28, 0.12, 0.09, zc - h / 2 - 0.05, bevel=0.01, ref=0.5)
    put(B, "y", s, u, "oak", 0.035, 0.025, 0.03, h - w, zc - w / 2, ref=0.3)
    put(B, "y", s, u, "oak", 0.035, 2 * w, 0.03, 0.025, zc, ref=0.3)


# ------------------------------------------------------------------ the hall
def walls(B):
    for sy in (-1, 1):
        C.panel_wall(B, "rubble", (-HW, sy * HD, 0), (HW, sy * HD, 0), 0.0, ZH, (0, sy, 0), ref=2.4, du=1.4, dv=1.2)
    for sx in (-1, 1):
        C.panel_wall(B, "rubble", (sx * HW, -HD, 0), (sx * HW, HD, 0), 0.0, ZH + 0.001, (sx, 0, 0), ref=2.4, du=1.2, dv=1.2)
        C.panel_wall(B, "rubble", (sx * HW, -HD, 0), (sx * HW, HD, 0), ZH, 0, (sx, 0, 0), ref=2.4, du=HD / 2, top_fn=lambda u: peak_y(-HD + 2 * HD * u))
    # dressed corners: larger, squarer, paler blocks in long and short turns
    for sx in (-1, 1):
        for sy in (-1, 1):
            z, k = 0.0, 0
            while z < ZH - 0.1:
                hh = 0.42 + 0.1 * (k % 2)
                lx, ly = (0.6, 0.36) if k % 2 else (0.36, 0.6)
                B.box("dress", (sx * (HW - lx / 2 + 0.04), sy * (HD - ly / 2 + 0.04), z + hh / 2), (lx, ly, hh - 0.03), bevel=0.014, edges="vtop",
                      ref=(0.8, 0.5), jitter=0.005)
                z += hh
                k += 1
    # two small arched windows high on each long side, one small one on the back gable
    for sy in (-1, 1):
        for u in (-1.6, 1.6):
            arched_window(B, sy, u)
    zc = 2.35                                                                                  # the back window is a plain small one
    put(B, "x", 1, 0.0, "sw0", 0.01, 0.38, 0.05, 0.6, zc)
    put(B, "x", 1, 0.0, "dress", 0.05, 0.66, 0.12, 0.09, zc - 0.34, bevel=0.01, ref=0.5)
    put(B, "x", 1, 0.0, "dress", 0.05, 0.62, 0.12, 0.1, zc + 0.35, bevel=0.01, ref=0.5)
    for sd in (-1, 1):
        put(B, "x", 1, 0.0, "dress", 0.05, 0.1, 0.12, 0.7, zc, du=sd * 0.25, bevel=0.01, ref=0.4)


def door(B):
    """A wide arched double door of ochre planks under a round stone arch of voussoirs, a flagged threshold worn pale in the middle."""
    x = -HW
    arched_dark(B, "x", -1, 0.0, ZB, SPRING, DOOR_R)
    for sy in (-1, 1):                                                                       # the two leaves, planks cut to the arch
        for k in range(5):
            yc = sy * (k + 0.5) * DOOR_R / 5
            edge = abs(yc) + DOOR_R / 10
            top = SPRING + math.sqrt(max(0.0, DOOR_R ** 2 - edge ** 2))
            B.box("wood", (x - 0.03, yc, (ZB + top) / 2), (0.07, DOOR_R / 5 - 0.012, top - ZB), bevel=0.006, orient="long", ref=0.8)
        for z in (0.55, 1.85):
            B.box("sw1", (x - 0.075, sy * DOOR_R / 2, z), (0.02, DOOR_R - 0.1, 0.07))
    B.box("sw1", (x - 0.09, 0.0, 1.15), (0.03, 0.03, 0.2))
    arch(B, "x", -1, 0.0, SPRING, DOOR_R, th=0.16, depth=0.3, n=13)
    for sy in (-1, 1):
        z = ZB
        while z < SPRING - 0.05:
            hh = 0.38 + 0.08 * ((int(z / 0.4)) % 2)
            B.box("dress", (x - 0.08, sy * (DOOR_R + 0.15), min(z + hh, SPRING) / 2 + z / 2), (0.16, 0.3, min(hh, SPRING - z)), bevel=0.012, ref=0.5)
            z += hh
    # the round window in the gable: a ring of stones, a dark pane, a cross of muntins
    zc, r = 3.65, 0.27
    C.frustum(B, "sw0", (x - 0.02, 0, zc), (x - 0.04, 0, zc), r, r, n=14)
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        B.box("dress", (x - 0.07, math.cos(a) * (r + 0.1), zc + math.sin(a) * (r + 0.1)), (0.14, 0.2, 0.19), rotm=Matrix.Rotation(a - math.pi / 2, 3, "X"),
              bevel=0.01, ref=0.5)
    B.box("oak", (x - 0.06, 0, zc), (0.03, 2 * r, 0.03), ref=0.3)
    B.box("oak", (x - 0.06, 0, zc), (0.03, 0.03, 2 * r), ref=0.3)
    # the threshold: three flags, the middle one worn
    B.box("dress", (x - 0.35, 0, 0.05), (0.7, 2.4, 0.1), bevel=0.012, edges="vtop", ref=(1.2, 1.2), jitter=0.003)


def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "tile", s, -XR, XR, ROOF_HW, ZE, PITCH, TT, 2.4, under="oak", du=1.3, dv=1.7)
    n = int(2 * XR / 0.3)
    for i in range(n):
        xa, xb = -XR + 2 * XR * i / n, -XR + 2 * XR * (i + 1) / n
        r = 0.12 if i % 2 else 0.115
        C.frustum(B, "sw2", (xa, 0, ZR + 0.035), (xb + 0.01, 0, ZR + 0.035), r, r, n=8, ref=(0.6, 0.5), smooth=True, rot=math.pi / 8)
    for sx in (-1, 1):
        x = sx * (XR + 0.02)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.06), ZE - 0.1 - 0.06 * PITCH), (x, 0.0, ZR + 0.05), 0.06, 0.2, tile="oak", bevel=0.01)
    for sy in (-1, 1):
        for x in np.linspace(-HW + 0.3, HW - 0.3, 6):
            B.box("oak", (x, sy * (ROOF_HW - 0.2), ZE + 0.02), (0.08, 0.45, 0.09), bevel=0.01, orient="long", ref=0.5, ends=True)
    for sx in (-1, 1):                                                                        # the gable's little brackets
        for sy in (-1, 1):
            B.box("oak", (sx * (HW + 0.1), sy * 1.0, ZH + 0.18), (0.14, 0.14, 0.2), bevel=0.01, ref=0.4)


SMOKE = None


def chimney(B):
    """A short square stone stack on the peak of the back gable, a hooded cap on four small posts."""
    global SMOKE
    cx = (CH_X0 + CH_X1) / 2
    zb = ZA - 0.7
    B.box("rubble", (cx, 0, (zb + CH_TOP) / 2), (CH_X1 - CH_X0, 0.8, CH_TOP - zb), bevel=0.025, edges="vtop", ref=(1.0, 1.0), jitter=0.006)
    B.box("dress", (cx, 0, CH_TOP + 0.04), (CH_X1 - CH_X0 + 0.12, 0.92, 0.08), bevel=0.015, ref=0.6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("dress", (cx + sx * 0.23, sy * 0.3, CH_TOP + 0.2), (0.1, 0.1, 0.24), bevel=0.008, ref=0.4)
    C.frustum(B, "dress", (cx, 0, CH_TOP + 0.32), (cx, 0, CH_TOP + 0.5), 0.5, 0.12, n=4, rot=math.pi / 4, ref=(0.6, 0.6))
    SMOKE = Vector((cx, 0.0, CH_TOP + 0.6))


# ------------------------------------------------------------------ the vine, the hatch, the barrels, the tub
def vine(B):
    """Three vines trained flat on a wooden trellis on the right wall (modelled -y): rails, posts, stems, leaves, bunches of grapes."""
    yt = -(HD + 0.12)
    x0, x1 = -HW + 0.3, HW - 0.3
    for z in (0.75, 1.3, 1.85):
        B.box("oak", ((x0 + x1) / 2, yt, z), (x1 - x0, 0.04, 0.05), bevel=0.005, orient="long", ref=0.8)
    for xx in np.linspace(x0, x1, 7):
        B.box("oak", (xx, yt, 1.3), (0.05, 0.05, 1.3), bevel=0.005, orient="long", ref=0.5)
        B.box("oak", (xx, yt + 0.06, 1.3), (0.04, 0.07, 0.04), ref=0.3)
    stems = (-1.6, 0.0, 1.7)
    for sx in stems:                                                                       # twisted stems from the ground to the top rail
        p = [(sx, yt - 0.04, 0.0), (sx + 0.05, yt - 0.06, 0.55), (sx - 0.04, yt - 0.04, 1.1), (sx + 0.03, yt - 0.05, 1.7)]
        for a, b in zip(p, p[1:]):
            B.beam(a, b, 0.09, 0.09, tile="sw4", bevel=0.0)
    for a, b in ((stems[0], stems[1]), (stems[1], stems[2])):                              # arms along the middle rail
        B.beam((a, yt - 0.03, 1.32), (b, yt - 0.03, 1.38), 0.05, 0.05, tile="sw4", bevel=0.0)
        B.beam((a - 0.3, yt - 0.03, 1.32), (a, yt - 0.03, 1.32), 0.05, 0.05, tile="sw4", bevel=0.0)
    B.beam((stems[2], yt - 0.03, 1.36), (x1, yt - 0.03, 1.3), 0.05, 0.05, tile="sw4", bevel=0.0)
    for i in range(30):                                                                    # leaves, flat against the trellis
        x = rng.uniform(x0 - 0.1, x1 + 0.1)
        z = rng.uniform(0.9, 2.1)
        a = rng.uniform(0, math.pi)
        C.sphere(B, "sw3", (x, yt - 0.07 - rng.uniform(0, 0.05), z), (0.17, 0.025, 0.14), seg=6, rings=3, smooth=False, rot=Matrix.Rotation(a, 3, "Y"))
    for i in range(9):                                                                     # bunches of grapes
        x = rng.uniform(x0 + 0.2, x1 - 0.2)
        z0 = rng.uniform(1.05, 1.3)
        for j in range(4):
            C.sphere(B, "sw5", (x + rng.uniform(-0.04, 0.04), yt - 0.12, z0 - j * 0.06), (0.055 - 0.006 * j, 0.055 - 0.006 * j, 0.055), seg=6, rings=3, smooth=False)


def hatch(B):
    """A low arched cellar hatch in the middle of the right wall's foot, its wooden flap propped open (modelled -y)."""
    y = -HD
    R = 0.42
    arched_dark(B, "y", -1, 0.0, 0.05, 0.38, R)
    arch(B, "y", -1, 0.0, 0.38, R, th=0.14, depth=0.2, n=9)
    for sx in (-1, 1):
        B.box("dress", (sx * (R + 0.1), y - 0.07, 0.2), (0.2, 0.14, 0.4), bevel=0.01, ref=0.5)
    B.box("dress", (0.0, y - 0.55, 0.06), (1.2, 1.0, 0.12), bevel=0.012, edges="vtop", ref=(1.0, 1.0), jitter=0.003)           # the kerb and floor of the well
    B.box("sw0", (0.0, y - 0.5, 0.125), (0.8, 0.8, 0.02))
    th = math.radians(34)
    for k in range(4):                                                                                                          # the flap: boards, propped against the wall
        xk = (k - 1.5) * 0.21
        B.box("wood", (xk, y - 0.45, 0.4), (0.2, 0.05, 0.9), rotm=Matrix.Rotation(-th, 3, "X"), bevel=0.005, orient="long", ref=0.6)
    for dz in (-0.25, 0.2):
        B.box("sw1", (0.0, y - 0.45 - 0.035 * math.cos(th) + dz * math.sin(th) * 0.0, 0.4 + dz), (0.8, 0.02, 0.05), rotm=Matrix.Rotation(-th, 3, "X"))


def barrel(B, c, ln=0.95, r=0.4):
    """A big oak barrel lying along x: a bulging body of staves in rings, iron hoops, two heads."""
    n = 6
    prev = None
    for i in range(n + 1):
        t = i / n
        rr = r * (0.84 + 0.16 * (1 - (2 * t - 1) ** 2))
        p = Vector((c[0] - ln / 2 + ln * t, c[1], c[2]))
        if prev is not None:
            C.frustum(B, "oak", prev[0], p, prev[1], rr, n=12, ref=(0.8, 0.5), smooth=True, caps=(i == 1, i == n))
        prev = (p, rr)
    for t in (0.17, 0.33, 0.67, 0.83):
        rr = r * (0.84 + 0.16 * (1 - (2 * t - 1) ** 2)) + 0.012
        x = c[0] - ln / 2 + ln * t
        C.frustum(B, "sw1", (x - 0.03, c[1], c[2]), (x + 0.03, c[1], c[2]), rr, rr, n=12, caps=(False, False))
    B.box("sw1", (c[0] - ln / 2 - 0.01, c[1], c[2] - 0.06), (0.02, 0.05, 0.05))                                                 # the tap


def props(B):
    # two oak barrels lying on a timber cradle, left of the door (modelled +y): the ends face the door
    cx = -HW - 0.85
    cy = 1.45
    for yy in (-0.1, 0.98):
        for dx in (-0.38, 0.38):
            B.box("oak", (cx + dx, cy + yy, 0.16), (0.14, 0.14, 0.32), ref=0.4)
    for dx in (-0.38, 0.38):
        B.box("oak", (cx + dx, cy + 0.44, 0.34), (0.14, 1.5, 0.1), bevel=0.008, orient="long", ref=0.6)
    for k, yy in enumerate((0.0, 0.88)):
        barrel(B, (cx, cy + yy, 0.82))
    # a shallow wooden tub on legs heaped with dark grapes, right of the door (modelled -y)
    tx, ty = -HW - 0.95, -1.85
    B.box("dress", (tx, ty, 0.03), (1.35, 1.35, 0.06), bevel=0.01, edges="vtop", ref=(1.0, 1.0), jitter=0.003)                  # the flags, stained purple
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        B.beam((tx + math.cos(a) * 0.5, ty + math.sin(a) * 0.5, 0.06), (tx + math.cos(a) * 0.4, ty + math.sin(a) * 0.4, 0.62), 0.08, 0.08, bevel=0.005)
    C.frustum(B, "oak", (tx, ty, 0.6), (tx, ty, 1.0), 0.5, 0.56, n=14, ref=(0.8, 0.5), smooth=True)
    for z in (0.7, 0.92):
        rr = 0.5 + 0.06 * (z - 0.6) / 0.4 + 0.012
        C.frustum(B, "sw1", (tx, ty, z - 0.025), (tx, ty, z + 0.025), rr, rr, n=14, caps=(False, False))
    for k in range(26):                                                                                                         # the heap of grapes
        rr = rng.uniform(0.0, 0.46) ** 1.0
        a = rng.uniform(0, 2 * math.pi)
        zz = 0.98 + 0.2 * (1 - rr / 0.5) + rng.uniform(0, 0.05)
        C.sphere(B, "sw5", (tx + math.cos(a) * rr, ty + math.sin(a) * rr, zz), (0.075, 0.075, 0.07), seg=6, rings=3, smooth=False)


def build():
    B = C.Builder()
    walls(B)
    door(B)
    roof(B)
    chimney(B)
    vine(B)
    hatch(B)
    props(B)
    return B


DK = {k: C.ratio(PAL[k]) for k in ("stone", "tile", "timber")}
PURPLE = (0.35, 0.18, 0.4)


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd == K["rubble"] or kd == K["dress"]:
        damp = (1 - bh._sm(0.1, 1.0, p.z)) * (0.35 + 0.65 * bh.vnoise3(p, 0.5))
        rgb = to_dark(rgb, DK["stone"], 0.8 * damp + 0.25 * bh.vnoise3(Vector((p.x * 2, p.y * 2, p.z)), 0.5))
        if p.z > ZA - 0.7 and p.x > HW - 1.0 and abs(p.y) < 0.6:                                           # soot on the stack
            rgb = to_dark(rgb, DK["stone"], 0.7 * bh._sm(ZA - 0.7, CH_TOP, p.z))
        if kd == K["dress"] and p.x < -HW - 0.05 and p.z < 0.14 and n.z > 0.5:
            if abs(p.y) < 1.3 and p.x > -HW - 0.75:
                rgb = to_dark(rgb, DK["stone"], 0.5 * min(1.0, abs(p.y) / 1.2) ** 2)                      # the threshold worn pale in the middle
            elif p.y < -1.05:                                                                              # the flags round the grape tub: purple stain
                d = math.hypot(p.x + HW + 0.95, p.y + 1.85)
                t = 0.75 * max(0.0, 1 - d / 0.85) * (0.7 + 0.3 * bh.vnoise3(p, 0.2))
                rgb = tuple(c * (1 - t) + c * q * t for c, q in zip(rgb, PURPLE))
    elif kd == K["tile"]:
        if n.z > 0.2 and n.y > 0.2:
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.5)
            rgb = (rgb[0] * (1 - 0.3 * m), rgb[1] * (1 + 0.1 * m), rgb[2] * (1 - 0.45 * m))
        rgb = to_dark(rgb, DK["tile"], 0.3 * bh.vnoise3(Vector((p.x * 1.5, p.y * 1.5, p.z)), 0.5))
    elif kd == K["wood"] or kd == K["oak"]:
        rgb = to_dark(rgb, DK["timber"], 0.25 * bh.vnoise3(p, 0.4) + 0.3 * (1 - bh._sm(0.1, 0.8, p.z)))
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["timber"], 0.5)
        if p.x < -HW - 0.2 and p.y < -1.2 and 0.5 < p.z < 1.1:                                            # the tub, stained by the juice
            rgb = to_dark(rgb, DK["timber"], 0.35)
    return rgb


def main():
    argv = C.argv()
    out = C.out_path(argv, "winery-stone.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "rubble": rubble_cell,
        "tile": lambda h, w: C.swatch_cell("tile", h, w, PAL["tile"]["base"]),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, PAL["timber"]["base"], rot=1),
        "oak": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["timber"]["dark"]) * 0.9),
        "dress": dress_cell,
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[("smoke_point", tuple(G @ SMOKE))])
    print("WINERY_TRIANGLES", tris)
    print("WINERY_BYTES", os.path.getsize(out))
    print("WINERY_OUT", out)


if __name__ == "__main__":
    main()
