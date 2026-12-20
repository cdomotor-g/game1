"""The Stone Boar (MON-05), built to its look sheet and spec: docs/art/sheets/monster-stone-boar.png and .md.

    blender --background --python tools/blender/monsters/build_stone_boar.py -- [--out PATH]

Method: tools/blender/monsters/README.md. It starts from the pack pig (assets/models/quaternius-farm/glTF/Pig.gltf) and keeps its
skeleton exactly (24 bones, names, rest pose) and the clips the world plays (Idle, Walk, Run, Death). The pig has no attack and no
flinch, so two are added on the same skeleton: `Attack` (a rear-up, a head-down charge and a toss of the tusks, 1 s) and `Hit` (a
flinch, 0.6 s), each ending back in the idle pose. The pig's body mesh is replaced by the monster's own:
  * a massive barrel body on short thick legs, the head carried low, lofted over the skeleton: the base hide, dark in the seams and
    mossy (#6E7A3A) on the back and shoulders;
  * the hide's mosaic of rounded boulder plates (a hand to a forearm across, biggest over the shoulders and haunch, small on the legs
    and face): real domed bumps in the mesh, pale stone grey (#7B7870 at the rim, #A8A398 lit at the crown), each skinned rigidly to one
    bone so it moves as stone and never stretches;
  * a crest of flat stone blades along the spine from behind the head to the rump, tallest over the shoulders, rigid too;
  * a long snout with a flat disc nose, small dark eyes, short pricked ears; two ivory tusks (#E4DAC0) curving up and back from the
    lower jaw; short plated legs on dark cloven hooves; a short tufted tail, a little hair at the chin and the fetlocks (cutout cards:
    a small RGBA PNG, `alphaMode: MASK`, never blended).
The skin weights of the base hide, the legs and the tufts are copied from the nearest vertices of the pig's body.

The file is written at the pig's own scale; the game sizes a hero off its loaded box (1.9 m snout to rump, 1.15 m to the top of
the crest, `data/monsters.json`). Facing Blender -Y (glTF +Z), standing on Z=0.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))
import common as C  # noqa: E402
import build_house as bh  # noqa: E402
import build_cinder_wolf as W  # noqa: E402  (its helpers: skin-weight copying, planar UVs, fur cards, colour maths)

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(ROOT, "assets", "models", "quaternius-farm", "glTF", "Pig.gltf")
OUT = os.path.join(ROOT, "docs", "world", "models", "animals", "stone-boar.glb")
KEEP = ["Idle", "Walk", "Run", "Death", "Attack", "Hit"]

rng = random.Random(2001)
W.rng.seed(2002)
bh.rng.seed(2003)

# colours (sRGB), from the spec
# The spec's colours (#7B7870 base, #A8A398 lit, #5E5A52 seams, #6E7A3A moss) read pale in a lit render next to the look sheet's
# mid-dark warm grey stone (designer, 21 Dec 2026), so the plates and the hide sit at LOOK_K of them.
LOOK_K = 0.68
PLATE_EDGE = tuple(x * LOOK_K for x in (0.482, 0.471, 0.439))      # #7B7870 base
PLATE_LIT = tuple(x * LOOK_K for x in (0.659, 0.639, 0.596))       # #A8A398 lit
SEAM = (0.369, 0.353, 0.322)            # #5E5A52 in the seams
MOSS = (0.431, 0.478, 0.227)            # #6E7A3A
TEX_AVG = 0.80

TILES = {
    "stone": (0, 256, 256, 512),
    "seam": (256, 384, 384, 512),
    "moss": (384, 384, 512, 512),
    "skin": (256, 256, 384, 384),
    "bone": (384, 256, 512, 384),
}
SWATCHES = [
    (0.03, 0.03, 0.03),       # 0 near black: eyes, nostrils
    (0.894, 0.855, 0.753),    # 1 ivory #E4DAC0: the tusks
    (0.13, 0.11, 0.10),       # 2 dark horn: the cloven hooves
    (0.30, 0.25, 0.22),       # 3 dark hide: the tail
]
CAT_HIDE, CAT_PLATE, CAT_BLADE, CAT_TUSK, CAT_EYE, CAT_HOOF, CAT_TUFT, CAT_NOSE, CAT_EAR, CAT_TAIL = range(10)
assert CAT_TUFT == W.CAT_TUFT


# ------------------------------------------------------------------ textures
def stone_cell(h, w):
    """River-boulder stone: soft blotches and faint strata, fine grain, dark pits and pale flecks, a little lichen. Neutral grey; the
    vertex colours take it to the plate's own tone. The average is TEX_AVG."""
    r = np.random.default_rng(2011)
    big = bh.fbm(h, w, 5, 5, 3, 2012)
    mid = bh.fbm(h, w, 24, 24, 3, 2019)
    strata = 0.5 + 0.5 * np.sin(np.linspace(0, 9 * math.pi, h))[:, None] * (0.6 + 0.4 * bh.fbm(h, w, 3, 3, 2, 2020))
    v = 0.78 + 0.22 * (big - 0.5) * 2 + 0.12 * (mid - 0.5) * 2 + 0.05 * (strata - 0.5)
    a = np.repeat(v[..., None], 3, axis=2) * np.array((1.0, 0.99, 0.96))
    pits = r.random((h, w)) > 0.985
    for dy, dx in ((0, 0), (0, 1), (1, 0), (1, 1), (0, 2)):
        a[np.roll(np.roll(pits, dy, 0), dx, 1)] *= 0.55
    fl = r.random((h, w)) > 0.994
    a[fl] = np.clip(a[fl] * 1.3, 0, 1)
    lich = np.clip(bh.fbm(h, w, 9, 9, 3, 2013) - 0.64, 0, 1) * 3
    a[..., 0] -= 0.04 * lich
    a[..., 1] += 0.02 * lich
    a[..., 2] -= 0.06 * lich
    a *= TEX_AVG / a.mean()
    return np.clip(a, 0, 1)


def seam_cell(h, w):
    """The dark hide in the seams between the plates: #5E5A52 with cracks, and only a few specks of moss."""
    t = bh.fbm(h, w, 16, 16, 4, 2014)
    col = np.array(SEAM)[None, None, :] * (0.7 + 0.6 * t)[..., None]
    m = np.clip(bh.fbm(h, w, 10, 10, 3, 2015) - 0.6, 0, 1) * 2.5
    m = np.clip(m, 0, 0.7)
    col = col * (1 - m)[..., None] + np.array(MOSS)[None, None, :] * m[..., None]
    return np.clip(col, 0, 1)


def moss_cell(h, w):
    """Moss over the back and the shoulders: #6E7A3A in patches over the seam grey."""
    t = bh.fbm(h, w, 14, 14, 4, 2016)
    m = np.clip(0.0 + 1.5 * (t - 0.45), 0, 0.85)
    col = np.array(SEAM)[None, None, :] * (1 - m)[..., None] + np.array(MOSS)[None, None, :] * m[..., None]
    col *= (0.88 + 0.24 * bh.fbm(h, w, 40, 40, 2, 2017))[..., None]
    return np.clip(col, 0, 1)


def skin_cell(h, w):
    t = bh.fbm(h, w, 18, 18, 3, 2018)
    return np.clip(np.array((0.26, 0.25, 0.23))[None, None, :] * (0.75 + 0.5 * t)[..., None], 0, 1)

# ------------------------------------------------------------------ the loft: the body's barrel
# stations along the spine: (y, centre height, half width, half height). The head is carried low.
STATIONS = [
    (4.0, 3.0, 0.7, 0.75),
    (3.7, 3.0, 1.2, 1.25),
    (3.1, 3.0, 1.75, 1.75),
    (1.8, 3.0, 1.98, 1.85),
    (0.3, 3.0, 2.05, 1.88),
    (-1.0, 3.05, 2.05, 1.9),
    (-2.2, 3.0, 1.9, 1.82),
    (-3.1, 2.85, 1.75, 1.7),
    (-3.9, 2.6, 1.5, 1.5),
    (-4.55, 2.35, 1.08, 1.05),
    (-5.1, 2.25, 0.78, 0.76),
    (-5.3, 2.23, 0.72, 0.7),
]
NSEG = 16


def station(y):
    ys = [s[0] for s in STATIONS]
    if y >= ys[0]:
        return STATIONS[0][1:]
    if y <= ys[-1]:
        return STATIONS[-1][1:]
    for a, b in zip(STATIONS, STATIONS[1:]):
        if a[0] >= y >= b[0]:
            t = (a[0] - y) / (a[0] - b[0])
            t = t * t * (3 - 2 * t)
            return tuple(a[k] + (b[k] - a[k]) * t for k in (1, 2, 3))


def body_pt(y, th):
    zc, rx, rz = station(y)
    return Vector((rx * math.cos(th), y, zc + rz * math.sin(th)))


def body_nrm(y, th):
    e = 0.06
    p = body_pt(y, th)
    dy = body_pt(y + e, th) - body_pt(y - e, th)
    dt = body_pt(y, th + 0.03) - body_pt(y, th - 0.03)
    n = dt.cross(dy).normalized()
    zc = station(y)[0]
    if n.dot(p - Vector((0, y, zc))) < 0:
        n = -n
    return n


# ------------------------------------------------------------------ geometry builders
def orient(faces, centre_of):
    for f in faces:
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - centre_of(f.calc_center_median())) < 0:
            f.normal_flip()


def tube(bm, cl, cat, pts, radii, sides=8, caps=(False, True), flatten=1.0):
    """A tapered tube through the points; the cross-section rings are perpendicular to the path. Returns (verts, faces)."""
    rings, verts, faces = [], [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 1, 0))
        u = d.cross(a).normalized()
        v = d.cross(u).normalized()
        ring = []
        for k in range(sides):
            ang = 2 * math.pi * k / sides
            ring.append(bm.verts.new(p + u * math.cos(ang) * radii[i] + v * math.sin(ang) * radii[i] * flatten))
        rings.append(ring)
        verts += ring
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides):
            f = bm.faces.new([r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]])
            f[cl] = cat
            faces.append(f)
    for ci, (cap, ring, p) in enumerate(zip(caps, (rings[0], rings[-1]), (pts[0], pts[-1]))):
        if cap:
            c = bm.verts.new(p)
            verts.append(c)
            for k in range(sides):
                f = bm.faces.new([ring[k], ring[(k + 1) % sides], c])
                f[cl] = cat
                faces.append(f)
    path = pts
    orient(faces, lambda q: min((path[i] + (path[i + 1] - path[i]) * t for i in range(len(path) - 1) for t in (0, 0.25, 0.5, 0.75, 1)), key=lambda c: (c - q).length_squared))
    return verts, faces


def dome(bm, cl, cat, p, n, R, h, seg=None, elong=1.0, rot=0.0, sink=0.12):
    """A rounded boulder plate: a low dome of radius R and height h standing on the surface at p along the normal n, its rim sunk a
    little into the hide. Two rings and a crown: 21 triangles."""
    seg = seg or (7 if R > 0.45 else 6)
    t = n.cross(Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized()
    b = n.cross(t).normalized()
    c, s = math.cos(rot), math.sin(rot)
    t, b = t * c + b * s, b * c - t * s
    rings = []
    for rf, hf in ((1.0, -sink), (0.8, 0.55)):
        ring = []
        for k in range(seg):
            ang = 2 * math.pi * k / seg + rng.uniform(-0.12, 0.12)
            rr = R * rf * rng.uniform(0.93, 1.07)
            ring.append(bm.verts.new(p + n * (h * hf) + t * math.cos(ang) * rr * elong + b * math.sin(ang) * rr))
        rings.append(ring)
    crown = bm.verts.new(p + n * h + t * rng.uniform(-0.1, 0.1) * R + b * rng.uniform(-0.1, 0.1) * R)
    faces = []
    for k in range(seg):
        j = (k + 1) % seg
        faces.append(bm.faces.new([rings[0][k], rings[0][j], rings[1][j], rings[1][k]]))
        faces.append(bm.faces.new([rings[1][k], rings[1][j], crown]))
    for f in faces:
        f[cl] = cat
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - p) < 0 and f.normal.dot(n) < 0:
            f.normal_flip()
    return rings[0] + rings[1] + [crown], faces


def blade(bm, cl, p, n, wid, thick, h, lean):
    """A flat blade of stone standing on the spine: a thin tapering slab leaning back (+y)."""
    up = n
    along = Vector((0, 1, 0)) - up * up.y
    along.normalize()
    side = along.cross(up).normalized()
    base = [p - along * wid / 2 - side * thick / 2, p + along * wid / 2 - side * thick / 2, p + along * wid / 2 + side * thick / 2, p - along * wid / 2 + side * thick / 2]
    tip = p + up * h + along * lean
    top = [tip - along * wid * 0.1 - side * thick * 0.15, tip + along * wid * 0.1 - side * thick * 0.15, tip + along * wid * 0.1 + side * thick * 0.15, tip - along * wid * 0.1 + side * thick * 0.15]
    bv = [bm.verts.new(q - up * 0.05) for q in base]
    tv = [bm.verts.new(q) for q in top]
    faces = [bm.faces.new([bv[k], bv[(k + 1) % 4], tv[(k + 1) % 4], tv[k]]) for k in range(4)]
    faces.append(bm.faces.new(tv))
    for f in faces:
        f[cl] = CAT_BLADE
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - (p + up * h * 0.4)) < 0:
            f.normal_flip()
    return bv + tv, faces


def block(bm, cl, cat, c, size, taper=0.8):
    """A small tapering block (a hoof half): bottom a little narrower at the front."""
    sx, sy, sz = size
    v = []
    for dz, k in ((-0.5, 1.0), (0.5, taper)):
        for dx, dy in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
            v.append(bm.verts.new(c + Vector((dx * sx * k, dy * sy, dz * sz))))
    faces = [bm.faces.new([v[0], v[1], v[2], v[3]]), bm.faces.new([v[4], v[7], v[6], v[5]])]
    for k in range(4):
        faces.append(bm.faces.new([v[k], v[(k + 1) % 4], v[4 + (k + 1) % 4], v[4 + k]]))
    for f in faces:
        f[cl] = cat
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - c) < 0:
            f.normal_flip()
    return v, faces


# ------------------------------------------------------------------ animation: two clips the pig does not have
def add_actions(arm):
    """`Attack` (a rear-up, a head-down charge, a toss of the tusks; 1 s) and `Hit` (a flinch; 0.6 s), keyed on the pig's own bones as
    rotations (and the body's forward-and-back) off the rest pose, each ending where it began."""
    pb = arm.pose.bones
    ad = arm.animation_data
    fps = bpy.context.scene.render.fps
    bones = ["Body", "Torso", "Hips", "Shoulders", "Neck", "Head", "FrontUpLeg.L", "FrontUpLeg.R", "BackUpLeg.L", "BackUpLeg.R"]

    def pose(spec):
        for n in bones:
            pb[n].rotation_quaternion = (1, 0, 0, 0)
            pb[n].location = (0, 0, 0)
        for n, v in spec.items():
            if n == "Body_z":
                pb["Body"].location = (0, 0, v)
            else:
                pb[n].rotation_quaternion = Euler((v, 0, 0)).to_quaternion()

    def make(name, n_frames, keys):
        act = bpy.data.actions.new(name)
        ad.action = act
        for f, spec in keys:
            pose(spec)
            for n in bones:
                pb[n].keyframe_insert("rotation_quaternion", frame=f)
                pb[n].keyframe_insert("location", frame=f)
        ad.action = None
        tr = ad.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 0, act)
        pose({})

    N = fps                                                    # one second
    make("Attack", N, [
        (0, {}),
        (int(N * 0.2), {"Neck": 0.30, "Head": 0.22, "Shoulders": 0.14, "Body": -0.10, "Body_z": -0.32, "FrontUpLeg.L": -0.08, "FrontUpLeg.R": -0.08}),
        (int(N * 0.4), {"Neck": -0.42, "Head": -0.38, "Shoulders": -0.16, "Body": 0.14, "Body_z": 0.85, "FrontUpLeg.L": -0.3, "FrontUpLeg.R": -0.3, "BackUpLeg.L": 0.22, "BackUpLeg.R": 0.22}),
        (int(N * 0.55), {"Neck": 0.5, "Head": 0.4, "Shoulders": 0.18, "Body": -0.04, "Body_z": 0.65, "FrontUpLeg.L": -0.12, "FrontUpLeg.R": -0.12, "BackUpLeg.L": 0.1, "BackUpLeg.R": 0.1}),
        (int(N * 0.78), {"Neck": 0.18, "Head": 0.1, "Body_z": 0.22}),
        (N, {}),
    ])
    make("Hit", int(N * 0.6), [
        (0, {}),
        (3, {"Neck": 0.42, "Head": 0.38, "Shoulders": 0.12, "Body": -0.12, "Body_z": -0.4}),
        (7, {"Neck": 0.14, "Head": 0.08, "Body": -0.03, "Body_z": -0.12}),
        (10, {"Neck": -0.07, "Head": -0.05, "Body_z": 0.05}),
        (int(N * 0.6), {}),
    ])


# ------------------------------------------------------------------ the build
def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    arm = bpy.data.objects["Armature"]
    pig = bpy.data.objects["Pig"]
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o is not pig:
            bpy.data.objects.remove(o, do_unlink=True)
    ad = arm.animation_data
    for tr in list(ad.nla_tracks):
        if tr.name not in KEEP:
            ad.nla_tracks.remove(tr)
    for a in list(bpy.data.actions):
        if a.name not in KEEP:
            bpy.data.actions.remove(a)
    ad.action = None
    add_actions(arm)

    C.layout(TILES, SWATCHES)
    # the painted swatches (docs/art/swatches/), each taken to the spec's colour; the stone goes to a neutral grey so the plates' own
    # vertex colours still tone them, the rest are the final colours
    def soft(a, k):
        m = a.reshape(-1, 3).mean(axis=0)
        return np.clip(m + (a - m) * k, 0, 1)
    arr = C.atlas({
        "stone": lambda h, w: soft(C.swatch_cell("boulder", h, w, (TEX_AVG * 1.03, TEX_AVG * 0.99, TEX_AVG * 0.92)), 0.8),
        "seam": lambda h, w: C.swatch_cell("hide", h, w, tuple(x * LOOK_K for x in SEAM)),
        "moss": lambda h, w: C.swatch_cell("moss", h, w, tuple(x * LOOK_K for x in MOSS)),
        "skin": lambda h, w: C.swatch_cell("hide", h, w, (0.2, 0.19, 0.17)),
        "bone": lambda h, w: C.swatch_cell("bone", h, w, tuple(x * 0.95 for x in (0.894, 0.855, 0.753))),
    })
    img_atlas = bh.make_image(arr)
    img_tuft = W.make_tuft_image()

    # the pig's skin weights, for copying
    bm0 = bmesh.new()
    bm0.from_mesh(pig.data)
    dl0 = bm0.verts.layers.deform.verify()
    wts = W.Weights(bm0, dl0)
    bm0.free()

    bm = bmesh.new()
    dl = bm.verts.layers.deform.verify()
    cl = bm.faces.layers.int.new("cat")
    uv0 = bm.loops.layers.uv.new("UVMap")
    col = bm.loops.layers.float_color.new("Color")
    smooth_ids = set()

    # --- the base hide: the loft
    rings = []
    ys = []
    for st in STATIONS:
        ys.append(st[0])
    # more rings between the stations so the barrel is round and the plates sit well
    ylist = []
    for a, b in zip(STATIONS, STATIONS[1:]):
        for k in range(2):
            ylist.append(a[0] + (b[0] - a[0]) * k / 2)
    ylist.append(STATIONS[-1][0])
    for y in ylist:
        rings.append([bm.verts.new(body_pt(y, 2 * math.pi * k / NSEG)) for k in range(NSEG)])
    hide_faces = []
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(NSEG):
            f = bm.faces.new([r0[k], r0[(k + 1) % NSEG], r1[(k + 1) % NSEG], r1[k]])
            f[cl] = CAT_HIDE
            hide_faces.append(f)
    cap = bm.verts.new((0, ylist[0] + 0.12, station(ylist[0])[0]))
    for k in range(NSEG):
        f = bm.faces.new([rings[0][k], rings[0][(k + 1) % NSEG], cap])
        f[cl] = CAT_HIDE
        hide_faces.append(f)
    orient(hide_faces, lambda q: Vector((0, q.y, station(max(min(q.y, STATIONS[0][0]), STATIONS[-1][0]))[0])))
    loft_verts = [v for r in rings for v in r] + [cap]

    # --- legs: short thick plated tubes on dark cloven hooves
    legs = {
        "FR": [Vector((-1.3, -1.9, 2.4)), Vector((-1.35, -2.1, 1.0)), Vector((-1.35, -1.9, 0.38))],
        "FL": [Vector((1.3, -1.9, 2.4)), Vector((1.35, -2.1, 1.0)), Vector((1.35, -1.9, 0.38))],
        "BR": [Vector((-1.2, 2.65, 2.4)), Vector((-1.25, 3.25, 1.05)), Vector((-1.25, 2.95, 0.38))],
        "BL": [Vector((1.2, 2.65, 2.4)), Vector((1.25, 3.25, 1.05)), Vector((1.25, 2.95, 0.38))],
    }
    leg_radii = [1.0, 0.8, 0.64]
    leg_pts = {}
    leg_verts, leg_faces = [], []
    for name, p in legs.items():
        pts = []                                           # a smooth path: subdivide the three points
        for i in range(2):
            for t in (0.0, 0.5):
                pts.append(p[i] + (p[i + 1] - p[i]) * t)
        pts.append(p[2])
        radii = [leg_radii[0], (leg_radii[0] + leg_radii[1]) / 2, leg_radii[1], (leg_radii[1] + leg_radii[2]) / 2, leg_radii[2]]
        v, f = tube(bm, cl, CAT_HIDE, pts, radii, sides=8, caps=(False, True))
        leg_verts += v
        leg_faces += f
        leg_pts[name] = (pts, radii)
        base = p[2]
        for dx in (-0.25, 0.25):                              # the cloven hooves
            hv, hf = block(bm, cl, CAT_HOOF, Vector((base.x + dx, base.y - 0.1, 0.15)), (0.4, 0.66, 0.3))
            leg_verts += hv
            leg_faces += hf
    # --- the head: ears, eyes, a flat disc nose, two ivory tusks
    parts = []                                              # (verts, kind) to skin rigidly
    for sx in (-1, 1):
        th_ = math.pi / 2 - sx * 0.62
        ep = body_pt(-3.45, th_)
        en = body_nrm(-3.45, th_)
        et = en.cross(Vector((0, 1, 0))).normalized() * 0.36
        eb = en.cross(et).normalized() * 0.3
        base = [bm.verts.new(ep + et * dx + eb * dy - en * 0.05) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        apex = bm.verts.new(ep + en * 0.95 + Vector((0, 0.35, 0)) + Vector((sx * 0.15, 0, 0)))
        fs = [bm.faces.new([base[k], base[(k + 1) % 4], apex]) for k in range(4)]
        for f in fs:
            f[cl] = CAT_EAR
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - (ep + en * 0.2)) < 0:
                f.normal_flip()
        parts.append((base + [apex], "ear", ep))
    for sx in (-1, 1):
        th_ = (0.42 if sx > 0 else math.pi - 0.42)
        ey = body_pt(-4.15, th_)
        n = body_nrm(-4.15, th_)
        v, f = dome(bm, cl, CAT_EYE, ey, n, 0.13, 0.08, seg=6)
        parts.append((v, "eye", ey))
    nose = Vector((0, -5.5, 2.23))
    nv, nf = tube(bm, cl, CAT_NOSE, [nose + Vector((0, 0.18, 0)), nose + Vector((0, -0.12, 0))], [0.74, 0.74], sides=12, caps=(False, True))
    parts.append((nv, "nose", nose))
    for sx in (-1, 1):
        for dx in (-0.16, 0.16):
            v, f = dome(bm, cl, CAT_EYE, nose + Vector((dx * 1.8, -0.14, -0.04)), Vector((0, -1, 0)), 0.1, 0.04, seg=5)
            parts.append((v, "nostril", nose))
        break
    for sx in (-1, 1):
        path = [Vector((sx * 0.55, -4.85, 1.75)), Vector((sx * 0.78, -5.1, 2.1)), Vector((sx * 0.86, -5.08, 2.55)), Vector((sx * 0.84, -4.85, 2.9)), Vector((sx * 0.8, -4.6, 3.05))]
        tv, tf = tube(bm, cl, CAT_TUSK, path, [0.17, 0.15, 0.11, 0.065, 0.015], sides=6, caps=(False, True))
        parts.append((tv, "tusk", path[0]))
    # --- the tail: a short tube, tufted
    tail = [Vector((0, 4.0, 3.55)), Vector((0, 4.45, 3.35)), Vector((0, 4.7, 2.85)), Vector((0, 4.75, 2.3))]
    tv, tf = tube(bm, cl, CAT_TAIL, tail, [0.16, 0.13, 0.1, 0.07], sides=6, caps=(False, True))
    parts.append((tv, "tail", tail[0]))

    # --- the boulder plates: dart-throwing over the body, the head and the legs
    plate_sets = []
    placed = [(p, 0.5) for _, kind, p in parts if kind in ("eye", "ear", "tusk")]       # (point, radius): keep plates off the eyes, ears and tusks

    def room(p, R):
        return all((p - q).length >= 0.64 * (R + r) for q, r in placed)

    def plate_R(y):
        if y < -4.9:
            return 0.0
        if y < -3.3:
            return rng.uniform(0.3, 0.44)
        if -2.4 < y < 0.2 or 1.5 < y < 3.4:
            return rng.uniform(0.62, 0.9)
        return rng.uniform(0.48, 0.68)
    for _ in range(16000):
        y = rng.uniform(-4.9, 3.95)
        th = rng.uniform(0, 2 * math.pi)
        R = plate_R(y)
        if R <= 0:
            continue
        p = body_pt(y, th)
        n = body_nrm(y, th)
        if n.z < -0.55:
            continue
        if y > 3.5:
            R *= 0.7
        if room(p, R):
            placed.append((p, R))
            v, f = dome(bm, cl, CAT_PLATE, p, n, R, R * rng.uniform(0.42, 0.55), elong=rng.uniform(1.0, 1.3), rot=rng.uniform(0, math.pi))
            plate_sets.append((v, f, p, n))
    for name, (pts, radii) in leg_pts.items():
        for _ in range(900):
            i = rng.randrange(len(pts) - 1)
            t = rng.random()
            c = pts[i] + (pts[i + 1] - pts[i]) * t
            r = radii[i] + (radii[i + 1] - radii[i]) * t
            if c.z < 0.55:
                continue
            ang = rng.uniform(0, 2 * math.pi)
            d = (pts[i + 1] - pts[i]).normalized()
            u = d.cross(Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 1, 0))).normalized()
            v_ = d.cross(u)
            n = (u * math.cos(ang) + v_ * math.sin(ang)).normalized()
            R = rng.uniform(0.26, 0.36) if c.z < 1.4 else rng.uniform(0.34, 0.46)
            p = c + n * r
            if c.z > 2.0 and p.z > 1.9:
                continue                                       # inside the barrel
            if room(p, R) and (c.z < 1.6 or abs(n.x) > 0.3 or n.y < 0):
                placed.append((p, R))
                v, f = dome(bm, cl, CAT_PLATE, p, n, R, R * rng.uniform(0.42, 0.55), elong=rng.uniform(1.0, 1.25), rot=rng.uniform(0, math.pi), sink=0.2)
                plate_sets.append((v, f, p, n))

    # --- the crest: flat blades from the back of the head to the rump, tallest over the shoulders
    blade_sets = []
    y = -3.55
    while y < 3.7:
        h = 0.4 + 0.5 * math.exp(-((y + 1.1) / 1.9) ** 2)
        h *= rng.uniform(0.85, 1.1)
        p = body_pt(y, math.pi / 2)
        n = Vector((0, 0.0, 1.0))
        v, f = blade(bm, cl, p + Vector((rng.uniform(-0.05, 0.05), 0, 0.05)), n, rng.uniform(0.42, 0.55), rng.uniform(0.12, 0.17), h, 0.22 + 0.1 * h)
        blade_sets.append((v, f, p))
        y += rng.uniform(0.2, 0.28)
    bm.normal_update()

    # --- hair: a beard at the chin, fetlocks at each foot, the tail's tuft
    tufts = []
    created = []
    spots = []
    for _ in range(10):
        spots.append((body_pt(rng.uniform(-4.6, -4.0), rng.uniform(1.15 * math.pi, 1.85 * math.pi)), Vector((0, 0.3, -1)), (0.22, 0.34), (0.14, 0.22), (0.2, 0.17, 0.14)))
    for name, (pts, radii) in leg_pts.items():
        for _ in range(7):
            ang = rng.uniform(0, 2 * math.pi)
            c = pts[3] + (pts[4] - pts[3]) * rng.random()
            spots.append((c + Vector((math.cos(ang), math.sin(ang), 0)) * 0.46, Vector((0, 0.25, -1)), (0.3, 0.44), (0.2, 0.3), (0.2, 0.17, 0.14)))
    for _ in range(9):
        spots.append((tail[3] + Vector((rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), 0.05)), Vector((rng.uniform(-0.25, 0.25), 0.2, -1)), (0.45, 0.8), (0.18, 0.28), (0.25, 0.2, 0.16)))
    for _ in range(14):                                       # a hairy skirt where the barrel meets the legs
        y = rng.uniform(-2.5, 3.0)
        spots.append((body_pt(y, rng.choice((-0.25, math.pi + 0.25)) + 2 * math.pi), Vector((0, 0.1, -1)), (0.34, 0.5), (0.24, 0.34), (0.18, 0.16, 0.13)))
    for p, hang, lr, wr, c in spots:
        n = (p - Vector((0, p.y, station(max(min(p.y, STATIONS[0][0]), STATIONS[-1][0]))[0]))).normalized()
        fc = W.tuft(bm, uv0, dl, cl, p, n, hang, rng.uniform(*lr), rng.uniform(*wr), bend=0.4, lift=0.02, created=created)
        tufts.append((fc, c))

    # --- skin weights
    for v in loft_verts + leg_verts:
        wts.apply(v, dl)
    for verts, faces, p, n in plate_sets:                     # a plate is stone: one bone, weight 1
        wts.apply(verts[0], dl, p)
        g = max(verts[0][dl].items(), key=lambda kv: kv[1])[0]
        for v in verts:
            v[dl].clear()
            v[dl][g] = 1.0
    for verts, faces, p in blade_sets:
        wts.apply(verts[0], dl, p)
        g = max(verts[0][dl].items(), key=lambda kv: kv[1])[0]
        for v in verts:
            v[dl].clear()
            v[dl][g] = 1.0
    for verts, kind, p in parts:
        wts.apply(verts[0], dl, p)
        if kind == "tail":
            for v in verts:
                wts.apply(v, dl)
            continue
        g = max(verts[0][dl].items(), key=lambda kv: kv[1])[0]
        for v in verts:
            v[dl].clear()
            v[dl][g] = 1.0
    for root, vs in created:
        for v in vs:
            wts.apply(v, dl, root)
    # hooves: rigid to the lowest leg bone nearby (done above with the leg tubes' weights, then made rigid)
    for f in bm.faces:
        if f[cl] == CAT_HOOF:
            g = max(f.verts[0][dl].items(), key=lambda kv: kv[1])[0] if f.verts[0][dl] else None
            if g is not None:
                for v in f.verts:
                    v[dl].clear()
                    v[dl][g] = 1.0

    # --- UVs and colours
    bm.normal_update()
    for f in bm.faces:
        cat = f[cl]
        if cat == CAT_HIDE:
            up = f.normal.z > 0.35
            W.assign_uv(f, uv0, "moss" if up else "seam", 1.4)
        elif cat in (CAT_PLATE, CAT_BLADE):
            W.assign_uv(f, uv0, "stone", 2.4)
        elif cat == CAT_EAR:
            W.assign_uv(f, uv0, "stone", 2.4)
        elif cat in (CAT_NOSE, CAT_TAIL):
            W.assign_uv(f, uv0, "skin", 1.0)
        elif cat == CAT_TUSK:
            W.assign_uv(f, uv0, "bone", 0.5)
        elif cat == CAT_EYE:
            for l in f.loops:
                l[uv0].uv = W.swatch_uv(0)
        elif cat == CAT_HOOF:
            for l in f.loops:
                l[uv0].uv = W.swatch_uv(2)
    for f in bm.faces:
        cat = f[cl]
        if cat in (CAT_PLATE, CAT_BLADE):
            continue                                                                  # coloured below, plate by plate
        for l in f.loops:
            if cat == CAT_HIDE:
                shade = 1.0 if f.normal.z > -0.2 else 0.62                         # the underside in shadow, hairy
                l[col] = (shade, shade, shade, 1.0)
            elif cat == CAT_EAR:
                l[col] = (*W.vcol(PLATE_EDGE, TEX_AVG), 1.0)
            else:
                l[col] = (1.0, 1.0, 1.0, 1.0)
    # plates and blades: the rim a stone base grey, the crown lit, each with its own tone
    for verts, faces, p, n in plate_sets:
        tone = rng.uniform(0.9, 1.08)
        crown = verts[-1]
        for f in faces:
            for l in f.loops:
                if l.vert is crown:
                    c = tuple(min(1.0, (e + (lit_ - e) * 0.45) * tone) for e, lit_ in zip(PLATE_EDGE, PLATE_LIT))
                else:
                    k = 0.0 if l.vert in verts[:(len(verts) - 1) // 2] else 0.18
                    c = tuple(min(1.0, (e + (lit_ - e) * k) * tone) for e, lit_ in zip(PLATE_EDGE, PLATE_LIT))
                l[col] = (*W.vcol(c, TEX_AVG), 1.0)
    for verts, faces, p in blade_sets:
        tone = rng.uniform(0.88, 1.05)
        for f in faces:
            for l in f.loops:
                top = l.vert.co.z > p.z + 0.12
                c = tuple(min(1.0, x * tone) for x in (PLATE_LIT if top else PLATE_EDGE))
                l[col] = (*W.vcol(c, TEX_AVG), 1.0)
    for fc, c in tufts:
        for k, l in enumerate(fc.loops):
            tone = 1.0 if k < 2 else 0.8
            l[col] = (*W.vcol(tuple(x * tone for x in c), 0.80), 1.0)
        fc.material_index = 1
    for f in bm.faces:
        if f[cl] != CAT_TUFT:
            f.material_index = 0
            f.smooth = f[cl] in (CAT_HIDE, CAT_PLATE, CAT_TAIL, CAT_NOSE, CAT_EYE)

    mesh = pig.data
    group_names = [g.name for g in pig.vertex_groups]               # (clearing the geometry drops the groups; their order is the weights' index)
    mesh.clear_geometry()
    mesh.materials.clear()
    for n in group_names:
        pig.vertex_groups.new(name=n)
    mat, mat2 = build_mats(img_atlas, img_tuft)
    mesh.materials.append(mat)
    mesh.materials.append(mat2)
    bm.to_mesh(mesh)
    bm.free()
    if "custom_normal" in mesh.attributes:
        mesh.attributes.remove(mesh.attributes["custom_normal"])
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    print("STONE_BOAR_TRIANGLES", tris)
    pig.name = "stone_boar"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (arm, pig):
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
    print("STONE_BOAR_BYTES", os.path.getsize(out))
    print("STONE_BOAR_OUT", out)


def build_mats(img_atlas, img_tuft):
    mat, nt, bsdf, tex, vc, mix_ = C._atlas_material("house", img_atlas)
    mat2, nt2, bsdf2, tex_t, vc2, mix2 = C._atlas_material("straw", img_tuft)
    tex_t.extension = "EXTEND"
    nt2.links.new(tex_t.outputs["Alpha"], bsdf2.inputs["Alpha"])
    mat2.use_backface_culling = False
    return mat, mat2


if __name__ == "__main__":
    main()
