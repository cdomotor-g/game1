"""The Lumber Camp (building id "lumber-camp", model id "lumber-camp-log"), built to its look sheet and spec:
docs/art/sheets/lumber-camp.png and lumber-camp.md.

    blender --background --python tools/blender/build_lumber_camp.py -- [--out PATH]

A small one-storey cabin of round horizontal logs, 3.6 m across the gables and 4.4 m long, the ridge running front to back, the corner
ends showing growth rings, under steep rough wooden shingles (40 degrees plus). No chimney. Front gable: a plank door, centred (the sheet
draws it left of centre; the spec centres it); a chopping block with an axe left of the door; a two-man crosscut saw hung on the logs
right of it. Right side: one small shuttered window in the middle; a long pile of felled trunks the length of the wall, below the sill,
held by upright stakes at both ends and the middle, the trunk ends showing growth rings. Back: a small shuttered window high in the gable,
a few fresh stumps at the foot of the wall, the pile's ends at the left edge. Ground of grass and wood chips; no standing trees.

Modelled with the ridge along X and the door on the -X gable, then turned (`gable_front`) so the door gable is the front (glTF +z); the
right side is modelled -Y, the left +Y. Centred on the hall: `walls` is [gable width, length] = [3.6, 4.4]. Everything stands on Z = 0.
The model waits in tools/blender/staged/ until it is wired in.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import build_house as bh  # noqa: E402

bh.rng.seed(1301)
rng = bh.rng

L, D = 4.4, 3.6
HW, HD = L / 2, D / 2
R = 0.15                              # a wall log's radius
PITCH_LOG = 0.27                      # course height
NK = 9                                # courses on the long walls
ZH = 0.15 + PITCH_LOG * (NK - 1) + R  # top of the long walls
PITCH = 0.95                          # about 43.5 degrees: steep
EAVE, GABLE = 0.4, 0.35
ROOF_HW = HD + EAVE
ZE = ZH + 0.03 - EAVE * PITCH
ZA = ZE + ROOF_HW * PITCH
ST = 0.07
TV = ST * math.sqrt(1 + PITCH ** 2)
ZR = ZA + TV
XR = HW + GABLE
HX, HY = HW + R - 0.01, HD + R - 0.01       # the logs' outer crowns: where doors, frames and shutters stand
DOOR_HALF, DOOR_H = 0.45, 1.82
Z0D = 0.1

TILES = {
    "logs": (0, 256, 256, 512),
    "shingle": (256, 256, 512, 512),
    "ground": (0, 128, 256, 256),
    "wood": (256, 128, 512, 256),
    "ends": (0, 0, 128, 128),
    "bark": (128, 0, 256, 128),
    "iron": (256, 40, 512, 128),
}
PAL = C.palette("lumber-camp")
SWATCHES = [
    (0.030, 0.030, 0.034),    # 0 dark: shutter gaps, the dark behind the shutters
    (0.14, 0.14, 0.16),       # 1 iron straps and hinges
    (0.10, 0.10, 0.11),       # 2 the saw's teeth
    (0.30, 0.18, 0.09),       # 3 fresh-cut chips and the axe's helve (judged by eye)
    (0.26, 0.30, 0.10),       # 4 grass tufts (judged by eye from the sheet)
]


def zlog(k):
    return 0.15 + PITCH_LOG * k


def zgab(k):
    return 0.285 + PITCH_LOG * k


def roof_cap(zc):
    """How far from the middle a gable log at height zc may run before it meets the roof's underside."""
    return ROOF_HW - (zc + R - ZE) / PITCH


# ------------------------------------------------------------------ one round log
def log(B, p0, p1, r, tile="logs", r1=None, n=10, ends=True):
    """A round log between p0 and p1: bark/grain along its length, a growth-ring disc on each cut end (the 'ends' tile, the
    swatch's one log end laid with the disc filling the face)."""
    p0, p1 = Vector(p0), Vector(p1)
    ln = (p1 - p0).length
    faces = C.frustum(B, tile, p0, p1, r, r if r1 is None else r1, n=n, caps=(ends, ends), ref=1.0, rot=rng.uniform(0, 1))
    B.assign(faces[:n], tile, ref=(max(ln, 0.5) * 1.05, 0.3), orient="long")
    if ends:
        u0, v0, u1, v1 = bh.tile_uv_rect("ends")
        d = (p1 - p0).normalized()
        e1 = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
        e2 = d.cross(e1).normalized()
        for f in faces[n:]:
            f[B.kind] = bh.KIND["ends"]
            c = sum((l.vert.co for l in f.loops), Vector()) / len(f.loops)
            th = rng.uniform(0, 2 * math.pi)
            ct, st = math.cos(th), math.sin(th)
            for l in f.loops:
                rel = l.vert.co - c
                a, b = rel.dot(e1) / (2 * r * 1.02), rel.dot(e2) / (2 * r * 1.02)
                u, v = 0.5 + a * ct - b * st, 0.5 + a * st + b * ct
                l[B.uv].uv = (u0 + max(0.0, min(1.0, u)) * (u1 - u0), v0 + max(0.0, min(1.0, v)) * (v1 - v0))
    return faces


def segs(lo, hi, cuts):
    """[lo, hi] with the (a, b) intervals in `cuts` taken out: the pieces of a log with a window or a door in it."""
    out, x = [], lo
    for a, b in sorted(cuts):
        if a > x:
            out.append((x, a))
        x = max(x, b)
    if x < hi:
        out.append((x, hi))
    return out


# ------------------------------------------------------------------ the walls
WIN_R = dict(u=0.0, zc=1.36, w=0.5, h=0.5)           # the right wall's window: modelled on -y, logs 4 and 5 are cut
WIN_B = dict(u=0.0, zc=2.985, w=0.42, h=0.52)        # the back gable's high window: gable logs 9 to 11 are cut


def walls(B):
    # the long walls: a log to a course, the ends run out past the gable wall like a corner's
    for sy in (-1, 1):
        for k in range(NK):
            zc = zlog(k)
            cuts = []
            if sy < 0 and k in (4, 5):
                cuts = [(-0.31, 0.31)]
            ext = HW + 0.2 + rng.uniform(-0.03, 0.04)
            for a, b in segs(-ext, ext, cuts):
                log(B, (a, sy * HD, zc), (b, sy * HD, zc), R * rng.uniform(0.97, 1.04), n=10)
    # the gable walls: a log to a course, half a course above the long walls', up to the roof
    for sx in (-1, 1):
        for k in range(16):
            zc = zgab(k)
            cap = min(HD + 0.2 + rng.uniform(-0.03, 0.04), roof_cap(zc + 0.07 - R))
            if cap < 0.16:
                break
            cuts = []
            if sx < 0 and zc - 0.12 < DOOR_H + Z0D:
                cuts = [(-DOOR_HALF - 0.04, DOOR_HALF + 0.04)]
            if sx > 0 and k in (9, 10, 11):
                cuts = [(-0.3, 0.3)]
            for a, b in segs(-cap, cap, [c for c in cuts if c[0] > -cap and c[1] < cap]):
                log(B, (sx * HW, a, zc), (sx * HW, b, zc), R * rng.uniform(0.97, 1.04), n=10)
    # fat sills: the lowest logs sit on flat footing stones so no log lies in the grass
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * (HW - 0.05), sy * (HD - 0.05), 0.04), (0.5, 0.5, 0.08), bevel=0.02, ref=0.5)


def window(B, ax, s, u, zc, w, h):
    """A small shuttered window, the two leaves closed: frame, leaves of boards with ledges and iron straps; a dark opening."""
    def put(tile, n, a, th, hh, zz, du=0.0, **kw):
        if ax == "y":
            return B.box(tile, (u + du, s * (HY + n), zz), (a, th, hh), **kw)
        return B.box(tile, (s * (HX + n), u + du, zz), (th, a, hh), **kw)
    put("sw0", -0.2, w + 0.1, 0.06, h + 0.1, zc)
    put("wood", 0.04, w + 0.2, 0.08, 0.09, zc + h / 2 + 0.07, bevel=0.008, ref=0.4)
    put("wood", 0.06, w + 0.26, 0.12, 0.08, zc - h / 2 - 0.06, bevel=0.008, ref=0.4)
    for sd in (-1, 1):
        put("wood", 0.04, 0.09, 0.08, h + 0.2, zc, du=sd * (w / 2 + 0.07), bevel=0.008, ref=0.4)
        for k in range(2):
            put("wood", 0.075, w / 4 - 0.006, 0.04, h + 0.06, zc, du=sd * (w / 8 + k * w / 4), bevel=0.005, ref=0.3, orient="long")
        for z in (zc - h * 0.3, zc + h * 0.3):
            put("sw1", 0.105, w / 2 - 0.04, 0.02, 0.05, z, du=sd * (w / 4))


def door(B):
    x = -HX
    for sy in (-1, 1):
        B.box("wood", (x - 0.05, sy * (DOOR_HALF + 0.07), Z0D + DOOR_H / 2 + 0.05), (0.1, 0.14, DOOR_H + 0.1), bevel=0.01, orient="long", ref=0.7)
    B.box("wood", (x - 0.05, 0, Z0D + DOOR_H + 0.08), (0.1, 2 * DOOR_HALF + 0.3, 0.14), bevel=0.01, orient="long", ref=0.7)
    for k in range(5):                                                                    # the plank leaf
        B.box("wood", (x - 0.02, (k - 2) * DOOR_HALF * 0.4, Z0D + DOOR_H / 2), (0.06, DOOR_HALF * 0.4 - 0.012, DOOR_H), bevel=0.006, orient="long", ref=0.8)
    for z in (Z0D + 0.4, Z0D + DOOR_H - 0.4):                                               # two ledges with iron straps
        B.box("wood", (x - 0.075, 0.0, z), (0.03, 2 * DOOR_HALF - 0.1, 0.12), bevel=0.004, orient="long", ref=0.5)
        B.box("sw1", (x - 0.1, 0.0, z), (0.02, 2 * DOOR_HALF - 0.08, 0.045))
    B.box("sw1", (x - 0.1, 0.3, Z0D + 0.95), (0.03, 0.04, 0.12))                          # the latch
    B.box("wood", (x - 0.45, 0, 0.05), (0.8, 1.3, 0.1), bevel=0.012, ref=0.8)             # a squared-log step


# ------------------------------------------------------------------ the roof
def roof(B):
    for s in (-1, 1):
        C.slab_slope(B, "shingle", s, -XR, XR, ROOF_HW, ZE, PITCH, ST, 3.0, under="wood", du=2.4, dv=1.7)
    for sx in (-1, 1):                                                                      # the barge boards up each gable
        x = sx * (XR + 0.03)
        for s in (-1, 1):
            B.beam((x, s * (ROOF_HW + 0.08), ZE - 0.1 - 0.08 * PITCH), (x, 0.0, ZR + 0.03), 0.06, 0.2, bevel=0.01)
    log(B, (-XR - 0.06, 0, ZR + 0.07), (XR + 0.06, 0, ZR + 0.07), 0.13, n=8)               # the ridge, a round pole with ringed ends
    for s in (-1, 1):                                                                       # purlin ends under the gable overhang
        yy = s * 1.25
        zz = ZE + (ROOF_HW - abs(yy)) * PITCH - 0.17
        for sx in (-1, 1):
            log(B, (sx * (HW - 0.05), yy, zz), (sx * (XR - 0.02), yy, zz), 0.085, n=8)
    for s in (-1, 1):                                                                       # rafter tails under the eaves
        for x in np.linspace(-HW + 0.3, HW - 0.3, 6):
            B.box("wood", (x, s * (ROOF_HW - 0.2), ZE - 0.03), (0.08, 0.45, 0.08), bevel=0.01, orient="long", ref=0.5, ends=True)


# ------------------------------------------------------------------ the yard
def chopping_block(B):
    """A thick round block left of the door (modelled +y), its top a growth-ring disc, an axe stuck in it with the helve leaning out."""
    bx, by = -HX - 0.9, 1.1
    r, h = 0.28, 0.46
    log(B, (bx, by, 0.0), (bx, by, h), r, r1=r * 0.94, n=10)
    for k in range(5):                                                                      # the roots flare a little at the foot
        a = k * 2 * math.pi / 5 + 0.4
        C.frustum(B, "bark", (bx + math.cos(a) * r * 0.9, by + math.sin(a) * r * 0.9, 0.0), (bx + math.cos(a) * r * 0.95, by + math.sin(a) * r * 0.95, 0.15), 0.07, 0.04, n=5, caps=(False, False), ref=0.3)
    head = Vector((bx - 0.02, by - 0.02, h + 0.0))
    B.box("iron", head + Vector((0, 0, 0.0)), (0.035, 0.19, 0.13), bevel=0.006, ref=0.3)  # the blade bit into the top
    B.box("iron", head + Vector((0.0, 0.1, 0.09)), (0.06, 0.07, 0.1), bevel=0.006, ref=0.3)       # the poll
    B.beam(head + Vector((0.0, 0.11, 0.09)), head + Vector((-0.42, 0.34, 0.56)), 0.045, 0.045, tile="sw3", bevel=0.004)


def saw(B):
    """A two-man crosscut saw hung on the logs right of the door (modelled -y): a long toothed blade, a handle at each end."""
    x, y = -HX - 0.1, -1.1
    z0, z1 = 0.62, 1.82
    B.box("iron", (x, y, (z0 + z1) / 2), (0.014, 0.15, z1 - z0), ref=0.4)                      # the steel blade
    for k in range(int((z1 - z0) / 0.04)):                                                       # the teeth down the right edge
        B.box("sw2", (x - 0.008, y - 0.085, z0 + 0.02 + k * 0.04), (0.016, 0.04, 0.03), rotm=bh.Matrix.Rotation(0.78, 3, "Y"))
    for z, sg in ((z0 - 0.07, -1), (z1 + 0.07, 1)):                                            # a handle at each end
        B.box("wood", (x - 0.02, y, z), (0.05, 0.05, 0.16), bevel=0.01, ref=0.3, orient="long")
        B.beam((x - 0.02, y - 0.1, z + sg * 0.02), (x - 0.02, y + 0.1, z + sg * 0.02), 0.05, 0.05, tile="wood", bevel=0.004)
    C.frustum(B, "wood", (x + 0.02, y + 0.02, z1 - 0.12), (x - 0.1, y + 0.02, z1 - 0.12), 0.025, 0.022, n=6)    # the peg


def pile(B):
    """The long pile of felled trunks along the right wall (modelled -y), three rows of three, two, one, below the window's sill,
    the ends of every trunk showing growth rings; three upright stakes on its outer side, at both ends and the middle."""
    y0 = -(HY + 0.02)
    r = 0.155
    rows = [(0.0, [0.0, 1.0, 2.0]), (0.5, [0.5, 1.5]), (1.0, [1.0])]
    for ri, (off, js) in enumerate(rows):
        for j in js:
            rr = r * rng.uniform(0.93, 1.07)
            y = y0 - r - j * 2 * r * 1.01
            z = rr + ri * 2 * r * 0.88
            ln = rng.uniform(3.6, 4.15)
            xc = rng.uniform(-0.12, 0.12) + (0.1 if ri == 1 else 0.0)
            log(B, (xc - ln / 2, y, z), (xc + ln / 2, y, z), rr, tile="bark", r1=rr * 0.96, n=9)
    ys = y0 - 6 * r * 1.01 - 0.12
    for x in (-HW + 0.18, 0.0, HW - 0.18):
        C.frustum(B, "wood", (x, ys, 0.0), (x, ys, 0.96), 0.05, 0.042, n=6, caps=(False, True), ref=0.4)


def stumps(B):
    """A few fresh stumps at the foot of the back gable (modelled +x), the cut tops pale with rings."""
    for (dx, dy, r, h) in ((0.72, -0.15, 0.27, 0.34), (1.1, 0.62, 0.2, 0.25), (0.62, 1.15, 0.17, 0.18)):
        x, y = HX + dx, dy
        log(B, (x, y, 0.0), (x, y, h), r, tile="bark", r1=r * 1.1, n=9)
        for k in range(4):                                                                  # roots
            a = rng.uniform(0, 2 * math.pi)
            C.frustum(B, "bark", (x + math.cos(a) * r, y + math.sin(a) * r, h * 0.45), (x + math.cos(a) * r * 1.6, y + math.sin(a) * r * 1.6, 0.0), 0.05, 0.03, n=5, caps=(False, False), ref=0.3)


def chips(B):
    """Wood chips and bits of bark scattered about the block and the pile."""
    spots = [(-HX - 0.9, 1.1, 0.9, 26), (0.0, -(HY + 1.2), 2.0, 14), (HX + 0.8, 0.5, 1.0, 14)]
    for cx, cy, rr, n in spots:
        for _ in range(n):
            a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.28, 1.0) * rr
            x, y = cx + math.cos(a) * d * (2.0 if rr > 1.5 else 1.0), cy + math.sin(a) * d
            tile = "sw3" if rng.random() < 0.6 else "bark"
            B.box(tile, (x, y, 0.045), (rng.uniform(0.07, 0.15), rng.uniform(0.03, 0.06), 0.025), rotm=bh.Matrix.Rotation(rng.uniform(0, 3.14), 3, "Z"), ref=0.2)
    for _ in range(14):                                                                     # tufts of grass
        x, y = rng.uniform(-HW - 1.4, HW + 1.2), rng.uniform(-(HY + 1.0), HY + 0.9)
        if abs(x) < HW + 0.2 and abs(y) < HD + 0.2:
            continue
        for j in range(4):
            a = rng.uniform(0, 2 * math.pi)
            C.frustum(B, "sw4", (x, y, 0.02), (x + math.cos(a) * 0.07, y + math.sin(a) * 0.07, 0.02 + rng.uniform(0.12, 0.22)), 0.018, 0.0, n=3, caps=(True, False))


def ground(B):
    C.ground_patch(B, "ground", (-0.1, -0.5), 3.15, 2.85, n=40, z=0.02, jitter=0.07)


def build():
    B = C.Builder()
    ground(B)
    walls(B)
    window(B, "y", -1, WIN_R["u"], WIN_R["zc"], WIN_R["w"], WIN_R["h"])
    window(B, "x", 1, WIN_B["u"], WIN_B["zc"], WIN_B["w"], WIN_B["h"])
    door(B)
    roof(B)
    chopping_block(B)
    saw(B)
    pile(B)
    stumps(B)
    chips(B)
    return B


# ------------------------------------------------------------------ weathering
DK = {k: C.ratio(PAL[k]) for k in ("logs", "shingle", "door", "ground")}


def to_dark(rgb, dk, amount):
    return tuple(c * (1 - amount * (1 - d)) for c, d in zip(rgb, dk))


def extra(p, kd, n, rgb):
    K = bh.KIND
    if kd in (K["logs"], K["wood"], K["bark"]):
        rgb = to_dark(rgb, DK["logs"], 0.25 * bh.vnoise3(p, 0.4) + 0.55 * (1 - bh._sm(0.05, 0.75, p.z)))      # damp at the foot of every wall
        if n.z < -0.2:
            rgb = to_dark(rgb, DK["logs"], 0.55)
    elif kd == K["shingle"]:
        rgb = to_dark(rgb, DK["shingle"], 0.35 * bh.vnoise3(Vector((p.x * 1.4, p.y * 1.4, p.z)), 0.5))
        if n.z > 0.2:                                                                  # moss, mostly on the north (+y modelled) slope
            m = max(0.0, bh.vnoise3(p, 0.7) * 1.5 - 0.45) * (1.0 if n.y > 0 else 0.4)
            rgb = (rgb[0] * (1 - 0.22 * m), rgb[1] * (1 + 0.06 * m), rgb[2] * (1 - 0.32 * m))
    elif kd == K["ground"]:
        rgb = to_dark(rgb, DK["ground"], 0.3 * bh.vnoise3(Vector((p.x * 2, p.y * 2, 0)), 0.5))
        d = min(abs(p.x + HX + 0.9) + abs(p.y - 1.1), 3.0)
        if d < 1.4:                                                                    # trodden, chip-strewn earth round the block
            rgb = to_dark(rgb, DK["ground"], 0.4 * (1 - d / 1.4))
    return rgb


def endgrain_cell(h, w):
    """The swatch's one sawn log end, the disc filling the cell, tinted from the wood's own colour (#e7d3ae) to the sheet's endgrain."""
    a = C.load_swatch("endgrain")
    k = max(1, a.shape[1] // w)
    a = a[:h * k, :w * k].reshape(h, k, w, k, 3).mean(axis=(1, 3))
    return np.clip(a * (np.array(PAL["endgrain"]["base"]) * 0.93 / np.array((0.906, 0.827, 0.682))), 0, 1)


def main():
    argv = C.argv()
    out = C.out_path(argv, "lumber-camp-log.glb") if "--out" in argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "staged", "lumber-camp.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, SWATCHES)
    logs = np.array(PAL["logs"]["base"])
    arr = C.atlas({
        "logs": lambda h, w: C.swatch_cell("timber", h, w, logs * np.array((0.97, 0.97, 1.0))),
        "shingle": lambda h, w: C.swatch_cell("shingle", h, w, np.array(PAL["shingle"]["base"]) * 0.88),
        "ground": lambda h, w: C.swatch_cell("grass", h, w, np.array(PAL["ground"]["base"]) * 0.92),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, np.array(PAL["door"]["base"]) * 0.95),
        "ends": endgrain_cell,
        "bark": lambda h, w: C.swatch_cell("timber", h, w, (np.array(PAL["logs"]["dark"]) + np.array(PAL["logs"]["base"])) / 2 * np.array((1.2, 1.1, 1.0))),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, np.array([0.40, 0.40, 0.41])),
    })
    B = build()
    G = bh.gable_front()

    def weather_then_turn(b):
        C.weather(b, extra, ground=0.3)
        bmesh.ops.transform(b.bm, matrix=G, verts=list(b.bm.verts))
    tris = C.export(B, out, arr, weather_then_turn, markers=[], straw=False)
    print("LUMBERCAMP_TRIANGLES", tris)
    print("LUMBERCAMP_BYTES", os.path.getsize(out))
    print("LUMBERCAMP_OUT", out)


if __name__ == "__main__":
    main()
