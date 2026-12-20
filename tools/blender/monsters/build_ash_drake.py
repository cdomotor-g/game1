"""The Ash Drake (MON-02), built to its look sheet and spec: docs/art/sheets/monster-ash-drake.png and .md.

    blender --background --python tools/blender/monsters/build_ash_drake.py -- [--out PATH]

Method: tools/blender/monsters/README.md and the brief tools/blender/briefs/monster-2-forge-wight-barrow-troll-ash-drake.md. No pack animal is
near a legless drake, so it has its OWN SKELETON (the designer's choice, 20 Dec 2026): fourteen bones in one chain from the snout to the tail tip,
`root`, `Torso` at the middle of the body (the game hangs its effects on it), `neck`, `Head` with a `jaw` under it, and `spine_01` to
`spine_09` down the tail. Its own clips: `Idle` (a slow breathing coil), `Slither` (one full S-wave down the body, looping; the game plays it
for walk and run), `Attack` (rears the front third and snaps forward, jaw open, 1 s), `Hit` (a recoil, 0.6 s) and `Death` (it goes still,
1.5 s). Every one but Death ends where it began.

The body (3.2 m snout to tail tip, 0.45 m high) is built the way the Forge Wight is, so the cracks are real gaps:
  * a CORE lofted along the spine: the embers swatch, with a solid emissive map (the glow of the cracks, held strong);
  * over it ROWS OF FLAT SLATE PLATES like paving (the scales swatch, tinted to #6E6B66, lit #9A968E), each shrunk so a thin crack shows
    between plates; the cracks are wider on the flanks, which is where the glow is brightest;
  * a long flat crocodile head with heavy armoured brows, a blunt snout, a small amber eye and nostrils, and a separate lower jaw on its
    own bone.
An empty `smoke_point` sits at the nostrils on the Head bone. The game draws the smoke.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))
import common as C  # noqa: E402
import build_house as bh  # noqa: E402
import build_cinder_wolf as W  # noqa: E402
import kit as K  # noqa: E402
from kit import X, Y, Z, clamp, lerp  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "docs", "world", "models", "animals", "ash-drake.glb")
rng = random.Random(5001)
W.rng.seed(5002)
bh.rng.seed(5003)

SLATE = (0.431, 0.420, 0.400)       # #6E6B66
SLATE_LIT = (0.604, 0.588, 0.557)   # #9A968E
LOOK_K = 0.9                        # against the sheet's slate in a lit render
TEX_AVG = 0.80
GLOW = ((0.50, 0.11, 0.015), (0.78, 0.46, 0.17))        # the crack glow: a solid orange base, the swatch's detail on top

TILES = {"scales": (0, 256, 256, 512), "embers": (256, 384, 384, 512), "bone": (256, 256, 384, 384)}
SWATCHES = [(0.03, 0.03, 0.03), (0.85, 0.64, 0.25), (0.12, 0.11, 0.10)]       # black (nostrils), amber eye, dark mouth
CAT_PLATE, CAT_CORE, CAT_HEAD, CAT_SW, CAT_BONE = range(5)

BONES = [  # name, head, tail, parent
    ("root", (0, 0, 0.05), (0, 0, 0.2), None),
    ("Torso", (0, -0.2, 0.22), (0, 0.2, 0.22), "root"),
    ("neck", (0, -0.2, 0.22), (0, -0.7, 0.21), "Torso"),
    ("Head", (0, -0.7, 0.21), (0, -1.05, 0.19), "neck"),
    ("jaw", (0, -0.95, 0.15), (0, -1.55, 0.12), "Head"),
]
SPINE_Y = [0.2 + 1.4 * i / 9 for i in range(10)]
for i in range(9):
    BONES.append((f"spine_{i + 1:02d}", (0, SPINE_Y[i], 0.22 - 0.012 * i), (0, SPINE_Y[i + 1], 0.22 - 0.012 * (i + 1)), "Torso" if i == 0 else f"spine_{i:02d}"))
CHAIN = ["Head", "neck", "Torso"] + [f"spine_{i:02d}" for i in range(1, 10)]          # snout to tail tip: what the clips bend


# ------------------------------------------------------------------ the body's shape along its length
def station(y):
    """(half width, half height, centre height) of the body at y (snout at -1.6, tail tip at +1.6)."""
    def piece(table):
        for (y0, *a), (y1, *b) in zip(table, table[1:]):
            if y0 <= y <= y1:
                t = (y - y0) / (y1 - y0)
                t = t * t * (3 - 2 * t)
                return tuple(lerp(p, q, t) for p, q in zip(a, b))
        return tuple(table[-1][1:]) if y > table[-1][0] else tuple(table[0][1:])
    rx, rz, zc = piece([(-1.6, 0.03, 0.028, 0.16), (-1.35, 0.06, 0.04, 0.16), (-1.1, 0.1, 0.065, 0.17), (-0.9, 0.135, 0.085, 0.19), (-0.55, 0.19, 0.16, 0.21),
                        (-0.2, 0.245, 0.215, 0.225), (0.2, 0.25, 0.225, 0.225), (0.65, 0.205, 0.19, 0.19), (1.1, 0.12, 0.11, 0.115), (1.45, 0.05, 0.048, 0.05),
                        (1.6, 0.012, 0.012, 0.015)])
    return rx, rz, zc


def point(y, th, off=0.0):
    rx, rz, zc = station(y)
    return Vector(((rx + off) * math.cos(th), y, zc + (rz + off) * math.sin(th)))


def normal_at(y, th):
    e = 0.02
    dy = point(y + e, th) - point(y - e, th)
    dt = point(y, th + 0.04) - point(y, th - 0.04)
    n = dt.cross(dy).normalized()
    rx, rz, zc = station(y)
    if n.dot(point(y, th) - Vector((0, y, zc))) < 0:
        n = -n
    return n


# ------------------------------------------------------------------ weights: smooth along the chain
CENTRES = [(-0.875, "Head"), (-0.45, "neck"), (0.0, "Torso")] + [((SPINE_Y[i] + SPINE_Y[i + 1]) / 2, f"spine_{i + 1:02d}") for i in range(9)]


def weights_at(y):
    if y <= CENTRES[0][0]:
        return {"Head": 1.0}
    if y >= CENTRES[-1][0]:
        return {CENTRES[-1][1]: 1.0}
    for (y0, b0), (y1, b1) in zip(CENTRES, CENTRES[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            t = t * t * (3 - 2 * t)
            return {b0: 1 - t, b1: t}


# ------------------------------------------------------------------ animation
def add_actions(arm):
    ad = arm.animation_data_create()
    pb = arm.pose.bones
    mats = {b.name: arm.data.bones[b.name].matrix_local.to_3x3() for b in arm.data.bones}
    fps = bpy.context.scene.render.fps

    def q(name, ax, ang):
        m = mats[name]
        return (m.inverted() @ Matrix.Rotation(ang, 3, ax) @ m).to_quaternion()

    def pose(spec):
        for b in pb:
            b.rotation_quaternion = (1, 0, 0, 0)
            b.location = (0, 0, 0)
        for name, rots in spec.items():
            r = pb[name].rotation_quaternion.copy()
            for ax, ang in rots:
                r = r @ q(name, ax, ang)
            pb[name].rotation_quaternion = r

    def make(name, keys):
        act = bpy.data.actions.new(name)
        ad.action = act
        for f, spec in keys:
            pose(spec)
            for b in pb:
                b.keyframe_insert("rotation_quaternion", frame=f)
        ad.action = None
        tr = ad.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 0, act)
        pose({})

    def wave(t, amp, tail_gain=1.4, phase=1.0):
        """One S-wave down the whole chain: a bone's yaw is a sine of time less its place along the chain."""
        spec = {}
        n = len(CHAIN)
        for i, b in enumerate(CHAIN):
            a = amp * (1.0 + (tail_gain - 1.0) * i / (n - 1))
            spec[b] = [("Z", a * math.sin(2 * math.pi * (t - phase * i / n)))]
        return spec

    def merge(a, b):
        out = {k: list(v) for k, v in a.items()}
        for k, v in b.items():
            out.setdefault(k, []).extend(v)
        return out

    N = 60
    make("Idle", [(f, merge(wave(f / N, 0.045, 1.3, 0.9), {"Torso": [("X", 0.012 * math.sin(2 * math.pi * f / N))], "neck": [("X", 0.03 * math.sin(2 * math.pi * f / N + 0.5))]}))
                  for f in range(0, N + 1, 6)])
    M = 36
    make("Slither", [(f, merge(wave(f / M, 0.2, 1.5, 1.0), {"Head": [("Z", -0.05 * math.sin(2 * math.pi * (f / M - 0.2)))]})) for f in range(0, M + 1, 3)])

    def rear(a):
        return {"Torso": [("X", -0.2 * a)], "neck": [("X", -0.75 * a)], "Head": [("X", 0.5 * a)], "jaw": [("X", 0.12 * a)], "spine_01": [("X", 0.08 * a)], "spine_02": [("X", 0.05 * a)]}

    def strike(a):
        return {"Torso": [("X", 0.05 * a)], "neck": [("X", 0.45 * a)], "Head": [("X", -0.2 * a)], "jaw": [("X", 0.85 * a)], "spine_01": [("Z", 0.12 * a)], "spine_02": [("Z", -0.12 * a)]}
    make("Attack", [(0, {}), (7, rear(1.0)), (10, rear(1.1)), (13, strike(1.0)), (18, strike(0.6)), (24, rear(0.2)), (fps, {})])
    make("Hit", [(0, {}), (3, {"neck": [("X", -0.35)], "Head": [("X", -0.25)], "jaw": [("X", 0.3)], "Torso": [("Z", 0.12)], "spine_02": [("Z", -0.2)], "spine_05": [("Z", 0.2)]}),
                 (7, {"neck": [("X", -0.12)], "Head": [("X", -0.1)], "Torso": [("Z", -0.05)], "spine_02": [("Z", 0.08)]}), (11, {"neck": [("X", 0.05)]}), (int(fps * 0.6), {})])
    dead = {"neck": [("X", 0.3)], "Head": [("X", 0.25)], "jaw": [("X", 0.2)]}
    for i, b in enumerate(CHAIN):
        dead.setdefault(b, []).append(("Z", 0.16))
    half = {k: [(ax, ang * 0.5) for ax, ang in v] for k, v in dead.items()}
    make("Death", [(0, {}), (14, half), (30, dead), (int(fps * 1.5), dead)])


# ------------------------------------------------------------------ the build
def emissive_image(atlas):
    n = 256
    k = bh.ATLAS // n
    em = np.zeros((bh.ATLAS, bh.ATLAS, 3))
    x0, y0, x1, y1 = bh.TILES["embers"]
    t = atlas[y0:y1, x0:x1]
    em[y0:y1, x0:x1] = np.clip(np.array(GLOW[0]) + t * np.array(GLOW[1]), 0, 1)
    sx = bh.SW_X0 + bh.SW_CELL                                         # swatch 1, the amber eye: a little glow
    em[0:bh.SW_H, sx:sx + bh.SW_CELL] = (0.3, 0.22, 0.07)
    small = em.reshape(n, k, n, k, 3).mean(axis=(1, 3))
    img = bpy.data.images.new("drake_emit", n, n, alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(np.concatenate([small, np.ones((n, n, 1))], axis=2).astype(np.float32).ravel())
    img.file_format = "PNG"
    img.update()
    img.pack()
    return img


def build_materials(img_atlas, img_emit):
    mat, nt, bsdf, tex, vc, mix_ = C._atlas_material("house", img_atlas)
    tex2 = nt.nodes.new("ShaderNodeTexImage")
    tex2.image = img_emit
    tex2.interpolation = "Linear"
    nt.links.new(tex2.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.0
    return mat


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # ---- the skeleton
    ad_ = bpy.data.armatures.new("Armature")
    arm = bpy.data.objects.new("Armature", ad_)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, h, t, par in BONES:
        eb = ad_.edit_bones.new(name)
        eb.head, eb.tail = h, t
        if par:
            eb.parent = ad_.edit_bones[par]
        eb.roll = 0
    bpy.ops.object.mode_set(mode="OBJECT")
    names = [b[0] for b in BONES]
    gidx = {n: i for i, n in enumerate(names)}

    C.layout(TILES, SWATCHES)

    def soft(a, k):
        m = a.reshape(-1, 3).mean(axis=0)
        return np.clip(m + (a - m) * k, 0, 1)
    arr = C.atlas({
        "scales": lambda h, w: soft(C.swatch_cell("scales", h, w, (TEX_AVG,) * 3), 1.0),
        "embers": lambda h, w: np.clip(C.swatch_cell("embers", h, w, (0.215, 0.14, 0.114)) * 2.4, 0, 1),
        "bone": lambda h, w: C.swatch_cell("bone", h, w, (0.85, 0.8, 0.7)),
    })
    img_atlas = bh.make_image(arr)
    img_emit = emissive_image(arr)

    bm = bmesh.new()
    dl = bm.verts.layers.deform.verify()
    cl = bm.faces.layers.int.new("cat")
    uv0 = bm.loops.layers.uv.new("UVMap")
    col = bm.loops.layers.float_color.new("Color")
    verts_y = []                                              # (vertex, y) to be skinned along the chain

    def skin(v, y=None):
        y = v.co.y if y is None else y
        v[dl].clear()
        for b, w in weights_at(y).items():
            v[dl][gidx[b]] = w

    # ---- the stations: rows about as long as a plate is wide
    NC = 14
    ys = [-0.86]
    while ys[-1] < 1.59:
        rx, rz, zc = station(ys[-1])
        circ = 2 * math.pi * math.sqrt((rx * rx + rz * rz) / 2)
        ys.append(min(1.6, ys[-1] + clamp(circ / NC * 1.02, 0.034, 0.11)))
    ys[-1] = 1.6
    # ---- the core: lofted along the spine; this is what glows in the cracks
    core_rows = []
    for y in ys:
        rx, rz, zc = station(y)
        k = 0.985
        core_rows.append([bm.verts.new((max(rx * k - 0.012, 0.004) * math.cos(2 * math.pi * j / NC), y, zc + max(rz * k - 0.012, 0.004) * math.sin(2 * math.pi * j / NC))) for j in range(NC)])
    for r0, r1, y0 in zip(core_rows, core_rows[1:], ys):
        for j in range(NC):
            K._face(bm, cl, CAT_CORE, [r0[j], r0[(j + 1) % NC], r1[(j + 1) % NC], r1[j]], lambda c: Vector((0, c.y, station(c.y)[2])), smooth=True)
    capv = bm.verts.new((0, 1.6, station(1.6)[2]))
    for j in range(NC):
        K._face(bm, cl, CAT_CORE, [core_rows[-1][j], core_rows[-1][(j + 1) % NC], capv], lambda c: Vector((0, c.y - 0.05, station(1.55)[2])))
    # the neck's end where the head joins
    for j in range(NC):
        pass
    # ---- the plates: rows of flat slate paving, shrunk so a crack shows between them
    plates = []
    for i in range(len(ys) - 1):
        y0, y1 = ys[i], ys[i + 1]
        if station((y0 + y1) / 2)[0] < 0.03:
            continue
        for j in range(NC):
            th0, th1 = 2 * math.pi * j / NC, 2 * math.pi * (j + 1) / NC
            thm = (th0 + th1) / 2
            flank = abs(math.cos(thm)) ** 1.4                                # the flanks: wider cracks, so more glow
            gy = 0.02 + 0.04 * flank
            gt = 0.02 + 0.05 * flank
            ya, yb = lerp(y0, y1, gy), lerp(y0, y1, 1 - gy)
            ta, tb = lerp(th0, th1, gt), lerp(th0, th1, 1 - gt)
            h = 0.006
            cs = [point(ya, ta, h * 0.4), point(ya, tb, h * 0.4), point(yb, tb, h * 0.4), point(yb, ta, h * 0.4)]
            ctr = point((ya + yb) / 2, thm, h * 1.6)
            vs = [bm.verts.new(c) for c in cs]
            cv = bm.verts.new(ctr)
            fs = []
            for k in range(4):
                f = K._face(bm, cl, CAT_PLATE, [vs[k], vs[(k + 1) % 4], cv], lambda c: Vector((0, c.y, station(c.y)[2])), smooth=False)
                if f:
                    fs.append(f)
            plates.append((vs + [cv], fs, (y0 + y1) / 2, thm))
    # ---- the head: a long flat crocodile head, heavy armoured brows, a blunt snout, the eye, the nostrils, and a lower jaw on its own bone
    head_rows = []
    hy = [-1.6, -1.5, -1.38, -1.25, -1.12, -1.0, -0.92, -0.86]
    NH = 10
    for y in hy:
        rx, rz, zc = station(y)
        head_rows.append([bm.verts.new((rx * math.cos(2 * math.pi * j / NH), y, zc + rz * math.sin(2 * math.pi * j / NH) * (1.0 if math.sin(2 * math.pi * j / NH) > 0 else 0.55) + (0.012 if math.sin(2 * math.pi * j / NH) < 0 else 0))) for j in range(NH)])
    head_verts = [v for r in head_rows for v in r]
    for r0, r1 in zip(head_rows, head_rows[1:]):
        for j in range(NH):
            K._face(bm, cl, CAT_HEAD, [r0[j], r0[(j + 1) % NH], r1[(j + 1) % NH], r1[j]], lambda c: Vector((0, c.y, station(c.y)[2] + 0.01)))
    tipc = bm.verts.new((0, -1.615, station(-1.6)[2]))
    for j in range(NH):
        K._face(bm, cl, CAT_HEAD, [head_rows[0][(j + 1) % NH], head_rows[0][j], tipc], lambda c: Vector((0, c.y + 0.05, station(-1.55)[2])))
    head_verts.append(tipc)
    detail = []
    for sx in (-1, 1):
        zc = station(-1.0)[2]
        v, _ = K.ellipsoid(bm, cl, CAT_HEAD, (sx * 0.075, -1.02, zc + 0.062), (0.05, 0.12, 0.028), seg=8, rings=3)       # the heavy brow
        detail += v
        v, _ = K.ellipsoid(bm, cl, CAT_SW, (sx * 0.083, -1.065, zc + 0.052), (0.014, 0.014, 0.012), seg=6, rings=3)      # the small amber eye
        for vv in v:
            vv_sw = 1
        detail += v
        eyev = v
        for f in bm.faces:
            pass
        v2, _ = K.ellipsoid(bm, cl, CAT_SW, (sx * 0.02, -1.585, station(-1.58)[2] + 0.012), (0.01, 0.012, 0.008), seg=5, rings=3)       # a nostril
        detail += v2
        for vv in v:
            pass
        K.dome(bm, cl, CAT_HEAD, (sx * 0.028, -1.3, station(-1.3)[2] + 0.034), Vector((sx * 0.2, 0, 1)).normalized(), 0.022, 0.012, seg=5)
    # eyes and nostrils get their own swatches by remembering which vertices they are
    sw_k = {}
    # the lower jaw: a flat wedge under the snout
    jy = [-1.57, -1.45, -1.3, -1.15, -1.0, -0.92]
    jaw_rows = []
    for y in jy:
        rx, rz, zc = station(y)
        w = rx * 0.86
        z0 = zc - rz * 0.45
        jaw_rows.append([bm.verts.new((w * math.cos(2 * math.pi * j / 8), y, z0 - 0.02 + 0.03 * math.sin(2 * math.pi * j / 8) - (0.0 if math.sin(2 * math.pi * j / 8) < 0 else 0))) for j in range(8)])
    jaw_verts = [v for r in jaw_rows for v in r]
    for r0, r1 in zip(jaw_rows, jaw_rows[1:]):
        for j in range(8):
            K._face(bm, cl, CAT_HEAD, [r0[j], r0[(j + 1) % 8], r1[(j + 1) % 8], r1[j]], lambda c: Vector((0, c.y, station(c.y)[2] - 0.05)))
    jt = bm.verts.new((0, -1.585, station(-1.57)[2] - 0.045))
    for j in range(8):
        K._face(bm, cl, CAT_HEAD, [jaw_rows[0][(j + 1) % 8], jaw_rows[0][j], jt], lambda c: Vector((0, c.y + 0.05, station(-1.5)[2] - 0.045)))
    jaw_verts.append(jt)

    # ---- skin weights
    for v in core_rows[0] + [vv for r in core_rows for vv in r] + [capv]:
        skin(v)
    for vs, fs, y, thm in plates:
        for v in vs:
            skin(v, y)
    for v in head_verts + detail:
        v[dl].clear()
        v[dl][gidx["Head"]] = 1.0
    for v in jaw_verts:
        v[dl].clear()
        v[dl][gidx["jaw"]] = 1.0
    for v in [vv for r in core_rows for vv in r][:0]:
        pass
    # the part of the core under the head is the head's: the neck end of the loft stays on the chain, which is right

    # ---- UVs and colours
    bm.normal_update()
    sw_of = {}
    for f in bm.faces:
        cat = f[cl]
        if cat == CAT_PLATE:
            W.assign_uv(f, uv0, "scales", 0.09)
        elif cat == CAT_CORE:
            W.assign_uv(f, uv0, "embers", 0.4)
        elif cat == CAT_HEAD:
            W.assign_uv(f, uv0, "scales", 0.12)
        elif cat == CAT_SW:
            c = f.calc_center_median()
            k = 1 if (abs(c.x) > 0.06 and c.y < -1.0 and c.y > -1.12) else 0
            for l in f.loops:
                l[uv0].uv = W.swatch_uv(k)
    tone_of = {}
    for vs, fs, y, thm in plates:
        t = rng.uniform(0.88, 1.08)
        for f in fs:
            tone_of[f] = t
    for f in bm.faces:
        cat = f[cl]
        for l in f.loops:
            if cat == CAT_PLATE:
                n = l.vert.normal
                t = clamp(0.45 + 0.55 * n.z) ** 1.3
                c = tuple(min(1.0, (SLATE[i] + (SLATE_LIT[i] - SLATE[i]) * t) * LOOK_K * tone_of.get(f, 1.0)) for i in range(3))
                l[col] = (*W.vcol(c, TEX_AVG), 1.0)
            elif cat == CAT_HEAD:
                n = l.vert.normal
                t = clamp(0.45 + 0.55 * n.z) ** 1.3
                c = tuple(min(1.0, (SLATE[i] * 0.9 + (SLATE_LIT[i] - SLATE[i]) * t) * LOOK_K) for i in range(3))
                l[col] = (*W.vcol(c, TEX_AVG), 1.0)
            else:
                l[col] = (1.0, 1.0, 1.0, 1.0)
    for f in bm.faces:
        f.material_index = 0

    # ---- the mesh and its vertex groups, then the clips, the smoke point and the export
    mesh = bpy.data.meshes.new("ash_drake")
    obj = bpy.data.objects.new("ash_drake", mesh)
    bpy.context.scene.collection.objects.link(obj)
    for n in names:
        obj.vertex_groups.new(name=n)
    mesh.materials.append(build_materials(img_atlas, img_emit))
    bm.to_mesh(mesh)
    bm.free()
    obj.parent = arm
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    if "custom_normal" in mesh.attributes:
        mesh.attributes.remove(mesh.attributes["custom_normal"])
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    print("ASH_DRAKE_TRIANGLES", tris)
    add_actions(arm)
    emp = bpy.data.objects.new("smoke_point", None)
    emp.empty_display_type = "PLAIN_AXES"
    bpy.context.scene.collection.objects.link(emp)
    emp.parent = arm
    emp.parent_type = "BONE"
    emp.parent_bone = "Head"
    emp.matrix_world = Matrix.Translation((0, -1.58, station(-1.58)[2] + 0.025))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (arm, obj, emp):
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_texcoords=True, export_normals=True, export_vertex_color="MATERIAL",
        export_materials="EXPORT", export_image_format="AUTO", export_jpeg_quality=82,
        export_cameras=False, export_lights=False, export_skins=True, export_def_bones=False,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        export_optimize_animation_size=True,
    )
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    print("ASH_DRAKE_BYTES", os.path.getsize(out))
    print("ASH_DRAKE_OUT", out)


if __name__ == "__main__":
    main()
