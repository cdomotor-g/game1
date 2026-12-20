"""The Forge Wight (MON-03), built to its look sheet and spec: docs/art/sheets/monster-forge-wight.png and .md.

    blender --background --python tools/blender/monsters/build_forge_wight.py -- [--out PATH]

Method: tools/blender/monsters/README.md. It starts from the pack's peasant man (assets/models/quaternius-universal-people/peasant-man.glb)
and keeps its 65-bone person skeleton exactly (names, rest pose) and the clips the world plays (Idle_Loop, Walk_Loop, Jog_Fwd_Loop,
Sword_Attack). The peasant's meshes, hair and eyes are deleted, and two clips are added on the same skeleton: `Hit` (a flinch, 0.6 s)
and `Death` (it slumps to its knees, 1.5 s), each keyed off the idle pose.

The body is empty riveted iron armour with nobody inside:
  * a CORE under everything (a torso, arms and legs lofted over the skeleton, skin weights copied from the peasant's body): it is the
    banked coal, an emissive tile;
  * dark pitted iron plates laid over the core with a gap between them, so the seams glow: a hooded cowl (open at the front, its inside
    dark with the glow deep in it), big rounded pauldrons of three lames, a plated chest and back in lames, a belt with a buckle, plated
    thighs, round hinge bolts at the knees, elbows and ankles, segmented arms, jointed gauntlets, heavy boots, a smith's hammer on the
    right hip; each plate is skinned rigidly to one bone (weight 1), so it moves as iron and never stretches;
  * the glow is a separate 256 px emissive map on UV0 (the game's three.js has no second UV set), masked to the coal and ember tiles
    and held to about half, so it is a warm line and not a lit sign.
An empty node `smoke_point` sits inside the hood on the Head bone.

The file is written at the skeleton's own scale: the hood is 1.9 m to its peak, which is the monster's height (`data/monsters.json`).
Facing Blender -Y (glTF +Z), standing on Z=0.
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

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(ROOT, "assets", "models", "quaternius-universal-people", "peasant-man.glb")
OUT = os.path.join(ROOT, "docs", "world", "models", "animals", "forge-wight.glb")
KEEP = ["Idle_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Sword_Attack", "Hit", "Death"]
DELETE_MESHES = ["Eyebrows", "Eyes", "Hair_SimpleParted", "Icosphere", "Male_Peasant_Arms", "Male_Peasant_Legs", "Male_Peasant_Feet", "SuperHero_Male"]
HOST = "Male_Peasant_Body"
WEIGHT_SRC = ["Male_Peasant_Body", "Male_Peasant_Arms", "Male_Peasant_Legs", "Male_Peasant_Feet"]

rng = random.Random(3001)
W.rng.seed(3002)
bh.rng.seed(3003)

IRON_K = 0.9                            # the spec's iron reads pale in the lit preview and a little dark in the game's own light; this is between
IRON_BASE = tuple(x * IRON_K for x in (0.353, 0.337, 0.314))       # #5A5650
IRON_LIT = tuple(x * IRON_K for x in (0.541, 0.522, 0.486))        # #8A857C
RUST = (0.549, 0.247, 0.133)            # #8C3F22
TEX_AVG = 0.80
GLOW = 0.55                             # the emissive map is held to this much of the coal's own colour

TILES = {
    "iron": (0, 256, 256, 512),
    "coal": (256, 384, 384, 512),
    "ember": (384, 384, 512, 512),
}
SWATCHES = [
    (0.03, 0.03, 0.03),       # 0 near black
    (0.33, 0.22, 0.13),       # 1 wood: the hammer's haft
    (0.17, 0.13, 0.10),       # 2 dark leather: the belt
    (0.17, 0.165, 0.16),      # 3 dark iron: the inside of the hood
]
CAT_IRON, CAT_COAL, CAT_EMBER, CAT_SW, CAT_RIVET = range(5)


# ------------------------------------------------------------------ textures
def iron_cell(h, w):
    """Dark pitted iron: soft blotches, fine grain, hammer dimples, pits, a few scratches. Neutral grey, average TEX_AVG; the vertex
    colours take it to the plate's own tone, with rust at the edges and soot on the shoulders."""
    r = np.random.default_rng(3011)
    big = bh.fbm(h, w, 4, 4, 3, 3012)
    mid = bh.fbm(h, w, 22, 22, 3, 3013)
    fine = bh.fbm(h, w, 70, 70, 2, 3014)
    v = 0.80 + 0.20 * (big - 0.5) * 2 + 0.13 * (mid - 0.5) * 2 + 0.07 * (fine - 0.5) * 2
    a = np.repeat(v[..., None], 3, axis=2) * np.array((1.0, 0.99, 0.97))
    pits = r.random((h, w)) > 0.992
    for dy, dx in ((0, 0), (0, 1), (1, 0), (1, 1)):
        a[np.roll(np.roll(pits, dy, 0), dx, 1)] *= 0.72
    dim = bh.fbm(h, w, 14, 14, 2, 3015)
    a *= (0.92 + 0.16 * np.clip((dim - 0.5) * 6, -1, 1))[..., None]
    fl = r.random((h, w)) > 0.995
    a[fl] = np.clip(a[fl] * 1.35, 0, 1)
    for _ in range(26):                                                   # scratches
        x, y = int(r.random() * w), int(r.random() * h)
        ln, ang = int(r.random() * 40 + 10), r.random() * math.pi
        for s in range(ln):
            xx, yy = int(x + math.cos(ang) * s) % w, int(y + math.sin(ang) * s) % h
            a[yy, xx] *= 1.25
    a *= TEX_AVG / a.mean()
    return np.clip(a, 0, 1)


def coal_cell(h, w):
    """The banked coal under the plates: a near-black crust, rust-red, with bright orange cracks (#D2541E to #FF8A3A)."""
    n = bh.fbm(h, w, 7, 7, 4, 3021)
    ridge = 1.0 - np.abs(2 * n - 1)
    cracks = np.clip((ridge - 0.80) * 6.0, 0, 1)
    n2 = bh.fbm(h, w, 20, 20, 3, 3022)
    crack2 = np.clip((1.0 - np.abs(2 * n2 - 1) - 0.84) * 6.0, 0, 1)
    c = np.clip(cracks + 0.6 * crack2, 0, 1)
    base = np.array((0.20, 0.07, 0.04))[None, None, :] * (0.7 + 0.6 * bh.fbm(h, w, 12, 12, 3, 3023))[..., None]
    hot = np.array((0.82, 0.33, 0.12))[None, None, :]
    bright = np.array((1.0, 0.54, 0.23))[None, None, :]
    glow = hot * (1 - c[..., None]) + bright * c[..., None]
    k = np.clip(0.38 + 0.9 * c, 0, 1)[..., None]
    return np.clip(base * (1 - k) + glow * k, 0, 1)


def ember_cell(h, w):
    """The hood's inside: a deep ember, dark at the edges of its blotches and orange in the middle of them."""
    n = bh.fbm(h, w, 5, 5, 4, 3031)
    k = np.clip((n - 0.36) * 2.4, 0, 1)
    dark = np.array((0.12, 0.04, 0.03))[None, None, :]
    glow = np.array((0.85, 0.34, 0.12))[None, None, :]
    hotc = np.array((1.0, 0.52, 0.21))[None, None, :]
    k3 = k[..., None]
    col = dark * (1 - k3) + glow * k3
    hh = np.clip((n - 0.62) * 4, 0, 1)[..., None]
    return np.clip(col * (1 - hh) + hotc * hh, 0, 1)


def emissive_image(atlas):
    n = 256
    k = bh.ATLAS // n
    em = np.zeros((bh.ATLAS, bh.ATLAS, 3))
    for t, gain in (("coal", 1.0), ("ember", 0.8)):                    # a solid orange glow with the painted coals' detail riding on it
        x0, y0, x1, y1 = bh.TILES[t]
        em[y0:y1, x0:x1] = np.clip(np.array((0.55, 0.13, 0.02)) + atlas[y0:y1, x0:x1] * np.array((0.75, 0.45, 0.16)), 0, 1) * gain
    small = em.reshape(n, k, n, k, 3).mean(axis=(1, 3))
    img = bpy.data.images.new("wight_emit", n, n, alpha=False)
    img.colorspace_settings.name = "sRGB"
    rgba = np.concatenate([small, np.ones((n, n, 1))], axis=2).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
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


# ------------------------------------------------------------------ geometry
def lathe(bm, cl, cat, org, w, u, rows, sides=8, rot=0.0, arc=None, caps=(False, False), inward=False, flat=None):
    """A surface of revolution about the axis org + w*t. Each row is (t, rx, ry, dv): an ellipse of half-widths rx (along u) and ry
    (along v = w x u) centred dv along v. A row of zero radius is a point. `arc` (a0, a1) leaves it open as a strip; `caps` closes the
    ends with a fan. Returns (rows of vertices, faces)."""
    org, w = Vector(org), Vector(w).normalized()
    u = Vector(u)
    u = (u - w * u.dot(w)).normalized()
    v = w.cross(u)
    angs = []
    for k in range(sides):
        angs.append(arc[0] + (arc[1] - arc[0]) * k / (sides - 1) if arc else rot + 2 * math.pi * k / sides)
    ringv = []
    for row in rows:
        t, rx, ry = row[0], row[1], row[2]
        dv = row[3] if len(row) > 3 else 0.0
        if rx < 1e-6 and ry < 1e-6:
            p = bm.verts.new(org + w * t + v * dv)
            ringv.append([p] * sides)
        else:
            ringv.append([bm.verts.new(org + w * t + v * dv + u * rx * math.cos(a) + v * ry * math.sin(a)) for a in angs])
    faces = []
    nseg = sides - 1 if arc else sides
    for r0, r1 in zip(ringv, ringv[1:]):
        for k in range(nseg):
            j = (k + 1) % sides
            quad = [r0[k], r0[j], r1[j], r1[k]]
            uniq = list(dict.fromkeys(quad))
            if len(uniq) < 3:
                continue
            try:
                f = bm.faces.new(uniq)
            except ValueError:
                continue
            faces.append(f)
    for ci, (cap, ring, sgn) in enumerate(zip(caps, (ringv[0], ringv[-1]), (-1, 1))):
        if cap and ring[0] is not ring[1]:
            c = bm.verts.new(org + w * rows[0 if ci == 0 else -1][0] + v * (rows[0 if ci == 0 else -1][3] if len(rows[0 if ci == 0 else -1]) > 3 else 0.0))
            for k in range(nseg):
                try:
                    f = bm.faces.new([ring[k], ring[(k + 1) % sides], c])
                except ValueError:
                    continue
                f[cl] = cat
                f.normal_update()
                if f.normal.dot(w * sgn) < 0:
                    f.normal_flip()
                f.smooth = False
    for f in faces:
        f[cl] = cat
        f.normal_update()
        c = f.calc_center_median()
        ap = org + w * (c - org).dot(w)
        out = (c - ap)
        if out.length < 1e-5:
            continue
        flip = f.normal.dot(out) < 0
        if inward:
            flip = not flip
        if flip:
            f.normal_flip()
    verts = list(dict.fromkeys(vv for rr in ringv for vv in rr))
    return ringv, faces, verts


def lame_rows(rfun, t0, t1, bevel=0.011, inset=0.945):
    rows = []
    for t, k in ((t0, inset), (t0 + bevel, 1.0), (t1 - bevel, 1.0), (t1, inset)):
        rx, ry, dv = rfun(t)
        rows.append((t, rx * k, ry * k, dv))
    return rows


def clamp01(x):
    return max(0.02, min(0.98, x))


def lerp(a, b, t):
    return a + (b - a) * t


def piece(table, z):
    """Piecewise-linear lookup in a table of (z, a, b, c...)."""
    if z <= table[0][0]:
        return table[0][1:]
    for a, b in zip(table, table[1:]):
        if a[0] <= z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return tuple(lerp(x, y, t) for x, y in zip(a[1:], b[1:]))
    return table[-1][1:]


TORSO = [(0.90, .205, .150, .025), (1.00, .205, .150, .025), (1.10, .185, .140, .020), (1.22, .215, .155, .015),
         (1.36, .245, .175, .010), (1.46, .255, .170, .010), (1.545, .190, .135, .020)]


def torso_r(k):
    return lambda z: tuple(x * k for x in piece(TORSO, z)[:2]) + (piece(TORSO, z)[2],)


class Build:
    def __init__(self, bm, cl):
        self.bm, self.cl = bm, cl
        self.parts = []         # rigid iron-like parts: dict(verts, faces, bone, edge, soot)
        self.cores = []         # verts to be skinned by copying the peasant's weights
        self.rivets = []

    def add(self, cat, bone, org, w, u, rows, sides=8, soot=0.0, edge_rows=True, flat=False, **kw):
        ringv, faces, verts = lathe(self.bm, self.cl, cat, org, w, u, rows, sides, **kw)
        edge = set()
        if edge_rows:
            for rr in (ringv[0], ringv[-1]):
                edge.update(rr)
        for f in faces:
            f.smooth = not flat
        self.parts.append(dict(verts=verts, faces=faces, bone=bone, edge=edge, soot=soot, cat=cat))
        return ringv, faces, verts

    def core(self, org, w, u, rows, sides=8, **kw):
        ringv, faces, verts = lathe(self.bm, self.cl, CAT_COAL, org, w, u, rows, sides, **kw)
        for f in faces:
            f.smooth = True
        self.cores.append(verts)
        return ringv, faces, verts

    def rivet(self, bone, p, n, r=0.011, soot=0.0):
        n = Vector(n).normalized()
        a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
        ringv, faces, verts = lathe(self.bm, self.cl, CAT_RIVET, p - n * 0.003, n, a, [(0, r, r), (0.009, 0, 0)], sides=5)
        for f in faces:
            f.smooth = False
        self.parts.append(dict(verts=verts, faces=faces, bone=bone, edge=set(), soot=soot, cat=CAT_IRON, rivet=True))

    def lame(self, bone, org, w, u, rfun, t0, t1, sides=8, rivets=True, soot=0.0, nrivet_every=2, cat=CAT_IRON, bevel=0.011, **kw):
        ringv, faces, verts = self.add(cat, bone, org, w, u, lame_rows(rfun, t0, t1, bevel), sides, soot=soot, **kw)
        if rivets and not kw.get("arc"):
            org_, w_ = Vector(org), Vector(w).normalized()
            uu = Vector(u)
            uu = (uu - w_ * uu.dot(w_)).normalized()
            vv = w_.cross(uu)
            t = t0 + 0.03
            rx, ry, dv = rfun(t)
            for k in range(0, sides, nrivet_every):
                a = 2 * math.pi * (k + 0.5) / sides
                p = org_ + w_ * t + vv * dv + uu * rx * math.cos(a) + vv * ry * math.sin(a)
                n = uu * math.cos(a) / max(rx, 1e-3) + vv * math.sin(a) / max(ry, 1e-3)
                self.rivet(bone, p, n, soot=soot)
        return ringv, faces, verts

    def bolt(self, bone, p, n, r=0.04):
        n = Vector(n).normalized()
        a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
        rows = [(-0.004, r * 0.92), (0.0, r), (0.012, r * 1.02), (0.018, r * 0.7), (0.026, r * 0.32), (0.03, 0.0)]
        self.add(CAT_IRON, bone, p, n, a, [(t, rr, rr) for t, rr in rows], sides=7, edge_rows=False)


# ------------------------------------------------------------------ animation: two clips the peasant does not have
def add_actions(arm):
    """`Hit` (a flinch, 0.6 s) and `Death` (it slumps to its knees, 1.5 s), keyed off the idle pose on the person skeleton."""
    ad = arm.animation_data
    pb = arm.pose.bones
    fps = bpy.context.scene.render.fps
    idle = bpy.data.actions["Idle_Loop"]
    muted = [(tr, tr.mute) for tr in ad.nla_tracks]
    for tr, _ in muted:
        tr.mute = True
    ad.action = idle
    bpy.context.scene.frame_set(int(idle.frame_range[0]))
    bpy.context.view_layer.update()
    base = {b.name: (b.rotation_quaternion.copy(), b.location.copy()) for b in pb}
    mats = {b.name: arm.data.bones[b.name].matrix_local.to_3x3() for b in pb}

    def dq(bone, axis, ang):
        m = mats[bone]
        return (m.inverted() @ Matrix.Rotation(ang, 3, axis) @ m).to_quaternion()

    def key_pose(frame, spec):
        """spec: {bone: {"x": rad, "y": rad, "z": rad, "move": (dx, dy, dz) in armature space}}."""
        for b in pb:
            q = base[b.name][0].copy()
            loc = base[b.name][1].copy()
            s = spec.get(b.name)
            if s:
                for ax in ("X", "Y", "Z"):
                    if ax.lower() in s:
                        q = q @ dq(b.name, ax, s[ax.lower()])
                if "move" in s:
                    loc = loc + mats[b.name].inverted() @ Vector(s["move"])
            b.rotation_quaternion = q
            b.location = loc
            b.keyframe_insert("rotation_quaternion", frame=frame)
            b.keyframe_insert("location", frame=frame)

    def make(name, keys):
        act = bpy.data.actions.new(name)
        ad.action = act
        for f, spec in keys:
            key_pose(f, spec)
        ad.action = None
        tr = ad.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 0, act)

    def spine(a, b, c, n, h):
        return {"spine_01": {"x": a}, "spine_02": {"x": b}, "spine_03": {"x": c}, "neck_01": {"x": n}, "Head": {"x": h}}

    N = fps
    hit_pk = spine(-0.10, -0.12, -0.14, -0.16, -0.26)
    hit_pk["pelvis"] = {"move": (0, 0.05, -0.03)}
    hit_pk["clavicle_l"] = {"z": -0.12}
    hit_pk["clavicle_r"] = {"z": 0.12}
    hit_mid = spine(-0.04, -0.05, -0.06, -0.07, -0.1)
    hit_mid["pelvis"] = {"move": (0, 0.02, -0.01)}
    hit_after = spine(0.02, 0.02, 0.03, 0.03, 0.04)
    make("Hit", [(0, {}), (4, hit_pk), (8, hit_mid), (12, hit_after), (int(N * 0.6), {})])

    d1 = spine(0.06, 0.07, 0.08, 0.10, 0.12)
    d1["pelvis"] = {"move": (0, 0, -0.04)}
    d2 = spine(0.12, 0.14, 0.14, 0.20, 0.25)
    d2["pelvis"] = {"move": (0, -0.05, -0.2)}
    for s in ("l", "r"):
        d2["thigh_" + s] = {"x": -0.55}
        d2["calf_" + s] = {"x": 1.15}
    d3 = spine(0.18, 0.2, 0.2, 0.3, 0.35)
    d3["pelvis"] = {"move": (0, -0.04, -0.39)}
    d4 = spine(0.22, 0.24, 0.24, 0.34, 0.4)
    d4["pelvis"] = {"move": (0, -0.04, -0.39)}
    for d in (d3, d4):
        for s in ("l", "r"):
            d["thigh_" + s] = {"x": -0.08}
            d["calf_" + s] = {"x": 1.25}
            d["foot_" + s] = {"x": -0.2}
            d["upperarm_" + s] = {"x": 0.1}
    make("Death", [(0, {}), (10, d1), (22, d2), (34, d3), (int(N * 1.5), d4)])
    for tr, m in muted:
        tr.mute = m
    for tr in ad.nla_tracks:
        tr.mute = False
    for b in pb:
        b.rotation_quaternion = (1, 0, 0, 0)
        b.location = (0, 0, 0)


# ------------------------------------------------------------------ the build
def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    arm = bpy.data.objects["Armature"]
    host = bpy.data.objects[HOST]
    # the weights to copy, from the peasant's own skin
    bm0 = bmesh.new()
    names0 = [g.name for g in host.vertex_groups]
    for n in WEIGHT_SRC:
        o = bpy.data.objects[n]
        assert [g.name for g in o.vertex_groups] == names0, n
        bm0.from_mesh(o.data)
    dl0 = bm0.verts.layers.deform.verify()
    bm0.verts.index_update()                       # (appended meshes leave the indices stale)
    wts = W.Weights(bm0, dl0)
    bm0.free()
    for n in DELETE_MESHES:
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o is not host:
            bpy.data.objects.remove(o, do_unlink=True)
    host.shape_key_clear()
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
    # the painted swatches (docs/art/swatches/): the armour taken to a neutral grey (the vertex colours still give iron, rust and soot),
    # the embers as painted, brightened (they are the emissive map too)
    def soft(a, k):
        m = a.reshape(-1, 3).mean(axis=0)
        return np.clip(m + (a - m) * k, 0, 1)
    arr = C.atlas({
        "iron": lambda h, w: soft(C.swatch_cell("armour", h, w, (TEX_AVG * 1.02, TEX_AVG, TEX_AVG * 0.96)), 1.0),
        "coal": lambda h, w: np.clip(C.swatch_cell("embers", h, w, (0.215, 0.14, 0.114)) * 2.4, 0, 1),
        "ember": lambda h, w: np.clip(C.swatch_cell("embers", h, w, (0.215, 0.14, 0.114)) * 1.8, 0, 1),
    })
    img_atlas = bh.make_image(arr)
    img_emit = emissive_image(arr)

    gidx = {n: i for i, n in enumerate(names0)}
    bm = bmesh.new()
    dl = bm.verts.layers.deform.verify()
    cl = bm.faces.layers.int.new("cat")
    uv0 = bm.loops.layers.uv.new("UVMap")
    col = bm.loops.layers.float_color.new("Color")
    B = Build(bm, cl)
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

    # ---------------------------------------------------------- the core: the banked coal, lofted over the skeleton
    torso_rows = [(z, *piece(TORSO, z)[:2], piece(TORSO, z)[2]) for z in (0.90, 1.0, 1.1, 1.22, 1.36, 1.46, 1.545)]
    torso_rows = [(z, rx * 0.9, ry * 0.9, dv) for z, rx, ry, dv in torso_rows]
    B.core((0, 0, 0), Z, X, torso_rows, sides=12)
    top = bm.verts.new((0, torso_rows[-1][3], 1.545))                        # the top of the torso: an ember under the hood
    ring = B.cores[-1][-12:]
    for k in range(12):
        try:
            f = bm.faces.new([ring[(k + 1) % 12], ring[k], top])
        except ValueError:
            continue
        f[cl] = CAT_EMBER
        f.smooth = False
    B.cores[-1].append(top)

    for sx, s in ((1, "l"), (-1, "r")):
        # arm core along the arm bones
        arm_rows = [(0.17, 0.10, 0.10), (0.30, 0.098, 0.098), (0.443, 0.092, 0.092), (0.56, 0.08, 0.08), (0.69, 0.066, 0.066)]
        B.core((0, 0.069, 1.456), Vector((sx, 0, 0)), Y, arm_rows, sides=8)
        # leg core: thigh and calf
        B.core((sx * 0.091, 0.036, 0.975), -Z, X, [(0.0, 0.112, 0.112), (0.2, 0.106, 0.106), (0.43, 0.094, 0.094)], sides=8)
        B.core((sx * 0.091, 0.036, 0.542), Vector((0, 0.113, -0.994)), X, [(0.0, 0.086, 0.088), (0.2, 0.076, 0.08), (0.46, 0.06, 0.064)], sides=8)
        # the pauldron's core: a dome of coal under its lames
        B.add(CAT_COAL, "clavicle_" + s, (sx * 0.20, 0.065, 1.456), Z, X,
              [(0.18 * math.sin(math.radians(e)), 0.215 * math.cos(math.radians(e)), 0.185 * math.cos(math.radians(e))) for e in (0, 25, 50, 75)] + [(0.18, 0.0, 0.0)],
              sides=10, edge_rows=False)

    # ---------------------------------------------------------- the hood: a pointed cowl, open at the front
    HR = [(1.50, .205, .205, .025), (1.55, .170, .185, .030), (1.62, .158, .190, .030), (1.70, .155, .195, .030),
          (1.77, .130, .170, .040), (1.83, .090, .120, .055), (1.875, .045, .060, .070), (1.90, .012, .012, .080)]
    S = 16
    def hood_ring(z, rx, ry, dv, sc):
        if rx < 0.02:                                                           # the peak: one vertex
            return [bm.verts.new((0, dv, z))] * S
        return [bm.verts.new((rx * sc * math.cos(2 * math.pi * k / S), dv + ry * sc * math.sin(2 * math.pi * k / S), z)) for k in range(S)]
    ov = [hood_ring(z, rx, ry, dv, 1.0) for z, rx, ry, dv in HR]
    iv = [hood_ring(z, rx, ry, dv, 0.9) for z, rx, ry, dv in HR]
    R = len(HR)
    kept = {}
    for i in range(R - 1):
        zc = (HR[i][0] + HR[i + 1][0]) / 2
        for k in range(S):
            ang = 2 * math.pi * (k + 0.5) / S
            az = (ang - 1.5 * math.pi + math.pi) % (2 * math.pi) - math.pi
            half = 0.95 * math.sqrt(max(0.0, 1 - ((zc - 1.66) / 0.17) ** 2))
            kept[(i, k)] = not (i >= 1 and abs(az) < half)
    hood_verts = set()
    hood_faces = []
    for i in range(R - 1):
        for k in range(S):
            if not kept[(i, k)]:
                continue
            j = (k + 1) % S
            quad = [ov[i][k], ov[i][j], ov[i + 1][j], ov[i + 1][k]]
            f = bm.faces.new(list(dict.fromkeys(quad)))
            hood_faces.append((f, "o", i, k))
            iq = [iv[i][k], iv[i + 1][k], iv[i + 1][j], iv[i][j]]
            g = bm.faces.new(list(dict.fromkeys(iq)))
            hood_faces.append((g, "i", i, k))
    # the rim: the open front edges and the bottom edge, joining outer to inner
    def nb(i, k):
        return kept.get((i, k % S), False) if 0 <= i < R - 1 else False
    rim = []
    for i in range(R - 1):
        for k in range(S):
            if not kept[(i, k)]:
                continue
            j = (k + 1) % S
            if not nb(i, k + 1):         # the edge on the k+1 side
                rim.append((ov[i][j], ov[i + 1][j], iv[i + 1][j], iv[i][j], (i, k)))
            if not nb(i, k - 1):
                rim.append((ov[i + 1][k], ov[i][k], iv[i][k], iv[i + 1][k], (i, k)))
            if not nb(i - 1, k):
                rim.append((ov[i][k], ov[i][j], iv[i][j], iv[i][k], (i, k)))
            if i + 1 < R - 1 and not nb(i + 1, k):
                rim.append((ov[i + 1][j], ov[i + 1][k], iv[i + 1][k], iv[i + 1][j], (i, k)))
    for a, b, c, d, (i, k) in rim:
        try:
            f = bm.faces.new([a, b, c, d])
        except ValueError:
            continue
        hood_faces.append((f, "r", i, k))
    hv = list(dict.fromkeys(v for r in ov + iv for v in r))
    hood_edge = set(ov[0]) | set(v for a, b, c, d, _ in rim for v in (a, b))
    for f, kind, i, k in hood_faces:
        f.normal_update()
        c = f.calc_center_median()
        axp = Vector((0, HR[min(i, R - 1)][3], c.z))
        away = c - axp
        if kind == "o":
            if f.normal.dot(away) < 0:
                f.normal_flip()
        elif kind == "i":
            if f.normal.dot(away) > 0:
                f.normal_flip()
        else:
            kc = Vector((0, HR[i][3], HR[i][0]))
            kn = (ov[i][k].co + ov[i + 1][k].co + ov[i][(k + 1) % S].co + ov[i + 1][(k + 1) % S].co) / 4
            if f.normal.dot(c - kn) < 0:
                f.normal_flip()
        f.smooth = True
        if kind == "i":
            ang = 2 * math.pi * (k + 0.5) / S
            az = abs((ang - 1.5 * math.pi + math.pi) % (2 * math.pi) - math.pi)
            deep = az > 1.45 and 1.58 < c.z < 1.80
            f[cl] = CAT_EMBER if deep else CAT_SW
        else:
            f[cl] = CAT_IRON
    B.parts.append(dict(verts=hv, faces=[h[0] for h in hood_faces], bone="Head", edge=hood_edge, soot=0.55, cat=CAT_IRON, hood=True))
    # the cowl's seam: a raised brow ridge (a lame) round the opening's top and a collar ring
    B.lame("Head", (0, 0.028, 0), Z, X, lambda z: (0.185 + 0.0 * z, 0.205, 0.03), 1.505, 1.545, sides=16, rivets=False, soot=0.5)

    # ---------------------------------------------------------- the torso: lames of iron, with a gap between each for the glow
    tr = torso_r
    B.lame("spine_03", (0, 0, 0), Z, X, tr(1.07), 1.455, 1.545, sides=12, soot=0.6)             # the yoke
    B.lame("spine_03", (0, 0, 0), Z, X, tr(1.075), 1.33, 1.445, sides=12)
    B.lame("spine_02", (0, 0, 0), Z, X, tr(1.075), 1.215, 1.32, sides=12)
    B.lame("spine_01", (0, 0, 0), Z, X, tr(1.075), 1.105, 1.205, sides=12)
    # the belt: dark leather with an iron buckle
    B.add(CAT_SW, "spine_01", (0, 0, 0), Z, X, lame_rows(tr(1.09), 0.985, 1.095), sides=12)
    fy = piece(TORSO, 1.04)
    B.add(CAT_IRON, "spine_01", (0, fy[2] - fy[1] * 1.09 - 0.004, 1.04), -Y, X, [(0, 0.058, 0.045), (0.016, 0.058, 0.045), (0.016, 0.034, 0.024), (0.026, 0.034, 0.024)],
          sides=4, rot=math.pi / 4, caps=(False, True), edge_rows=False, flat=True)
    # the aprons: front and back, hung from the belt
    for sgn, a0, a1 in ((-1, math.radians(-146), math.radians(-34)), (1, math.radians(34), math.radians(146))):
        def apron(z, _s=sgn):
            rx, ry, dv = piece(TORSO, 0.99)
            f = 1.14 + 0.25 * (0.985 - z)
            return (rx * f, ry * f * 1.05, dv)
        B.add(CAT_IRON, "pelvis", (0, 0, 0), Z, X, lame_rows(apron, 0.62 if sgn < 0 else 0.70, 0.975, bevel=0.012), sides=9, arc=(a0, a1))
    B.lame("pelvis", (0, 0, 0), Z, X, tr(1.07), 0.84, 0.978, sides=12, rivets=False)                  # the hip ring under the aprons
    # ---------------------------------------------------------- the arms, hands, pauldrons and the legs, each side
    for sx, s in ((1, "l"), (-1, "r")):
        w = Vector((sx, 0, 0))
        org = Vector((0, 0.069, 1.456))
        up = lambda t: (lerp(0.128, 0.112, (t - 0.19) / 0.25),) * 2 + (0.0,)
        fo = lambda t: (lerp(0.108, 0.082, (t - 0.443) / 0.24),) * 2 + (0.0,)
        B.lame("upperarm_" + s, org, w, Y, up, 0.225, 0.325, sides=8)
        B.lame("upperarm_" + s, org, w, Y, up, 0.335, 0.43, sides=8)
        B.lame("lowerarm_" + s, org, w, Y, fo, 0.462, 0.558, sides=8)
        B.lame("lowerarm_" + s, org, w, Y, fo, 0.568, 0.64, sides=8)
        B.lame("lowerarm_" + s, org, w, Y, lambda t: (0.102, 0.102, 0.0), 0.65, 0.705, sides=8)       # the gauntlet's cuff
        ep = Vector((sx * 0.443, 0.072, 1.456))
        B.add(CAT_IRON, "upperarm_" + s, ep + Vector((0, 0.01, 0)), Y, X,
              [(-0.01, 0.108, 0.108), (0.03, 0.112, 0.112), (0.062, 0.085, 0.085), (0.082, 0.048, 0.048), (0.092, 0.0, 0.0)], sides=8)       # the elbow cup
        B.bolt("upperarm_" + s, ep + Vector((0, 0.0, 0.106)), Z, 0.04)
        # the hand: a palm and three knuckle plates, a thumb
        hy = 0.069
        B.lame("hand_" + s, Vector((0, hy, 1.447)), w, Y, lambda t: (0.047, 0.027, 0.0), 0.705, 0.80, sides=8, rivets=False)
        for (t0, t1, bone) in ((0.806, 0.842, "middle_01_" + s), (0.848, 0.884, "middle_02_" + s), (0.89, 0.935, "middle_03_" + s)):
            B.lame(bone, Vector((0, hy, 1.447)), w, Y, lambda t: (0.045, 0.019, 0.0), t0, t1, sides=8, rivets=False, bevel=0.007)
        th0 = Vector((sx * 0.705, 0.04, 1.434))
        th1 = Vector((sx * 0.794, -0.009, 1.373))
        B.lame("thumb_02_" + s, th0 + (th1 - th0) * 0.1, (th1 - th0), Y, lambda t: (0.022, 0.02, 0.0), 0.0, 0.1, sides=6, rivets=False, bevel=0.007)
        # the pauldron: three lames of a dome, the shoulder's own round
        c = Vector((sx * 0.20, 0.065, 1.456))
        def paul(e0, e1, k, sides=10):
            def rf(e):
                rad = math.radians(e)
                return (0.25 * math.cos(rad) * k, 0.215 * math.cos(rad) * k, 0.0)
            rows = []
            for e, ins in ((e0, 0.95), (e0 + 3, 1.0), (e1 - 3, 1.0), (e1, 0.95)):
                rx, ry, dv = rf(e)
                rows.append((0.19 * k * math.sin(math.radians(e)), rx * ins, ry * ins, dv))
            return rows
        for (e0, e1, k) in ((0, 32, 1.0), (29, 60, 0.98), (57, 84, 0.95)):
            rows = paul(e0, e1, k)
            B.add(CAT_IRON, "clavicle_" + s, c + Vector((0, 0, 0)), Z, X, rows, sides=10, soot=0.8)
        B.add(CAT_IRON, "clavicle_" + s, c, Z, X, [(0.19 * 0.95 * math.sin(math.radians(81)), 0.25 * math.cos(math.radians(81)) * 0.95 * 0.95, 0.215 * math.cos(math.radians(81)) * 0.95 * 0.95), (0.19, 0.0, 0.0)], sides=10, soot=0.9, edge_rows=False)
        # rivets round the pauldron's lower lame
        for k in range(0, 10, 2):
            a = 2 * math.pi * (k + 0.5) / 10
            p = c + Vector((math.cos(a) * 0.25 * 0.95, math.sin(a) * 0.215 * 0.95, 0.19 * math.sin(math.radians(18))))
            B.rivet("clavicle_" + s, p, Vector((math.cos(a), math.sin(a), 0.5)), 0.012, soot=0.8)

        # the legs
        thigh_org = Vector((sx * 0.091, 0.036, 0.971))
        thr = lambda t: (lerp(0.136, 0.116, t / 0.43),) * 2 + (0.0,)
        for (t0, t1) in ((0.075, 0.19), (0.2, 0.31), (0.32, 0.405)):
            B.lame("thigh_" + s, thigh_org, -Z, X, thr, t0, t1, sides=8)
        kn = Vector((sx * 0.091, 0.036, 0.542))
        B.add(CAT_IRON, "thigh_" + s, kn + Vector((0, 0.0, 0.0)), -Y, X,
              [(-0.03, 0.116, 0.108), (0.0, 0.124, 0.116), (0.045, 0.108, 0.106), (0.082, 0.06, 0.06), (0.1, 0.0, 0.0)], sides=8)       # the knee cop
        for sgn in (-1, 1):
            B.bolt("thigh_" + s, kn + Vector((sgn * 0.13, 0.01, 0.0)), Vector((sgn, 0, 0)), 0.044)
        cw = Vector((0, 0.113, -0.994)).normalized()
        cr = lambda t: (lerp(0.108, 0.08, t / 0.46), lerp(0.116, 0.086, t / 0.46), 0.0)
        for (t0, t1) in ((0.065, 0.17), (0.18, 0.285), (0.295, 0.395)):
            B.lame("calf_" + s, kn, cw, X, cr, t0, t1, sides=8)
        B.lame("calf_" + s, kn, cw, X, lambda t: (0.092, 0.098, 0.0), 0.4, 0.455, sides=8)            # the boot's shaft
        ank = Vector((sx * 0.091, 0.088, 0.086))
        B.bolt("calf_" + s, ank + Vector((sx * 0.094, 0.0, 0.0)), Vector((sx, 0, 0)), 0.034)
        # the boot: a heavy toe-capped block on the foot bone
        B.add(CAT_IRON, "foot_" + s, Vector((sx * 0.091, 0.125, 0.052)), -Y, X,
              [(0.0, 0.062, 0.058), (0.025, 0.082, 0.062), (0.15, 0.092, 0.06), (0.26, 0.09, 0.054), (0.315, 0.066, 0.04), (0.35, 0.026, 0.02), (0.36, 0.0, 0.0)], sides=8)
        B.rivet("foot_" + s, Vector((sx * 0.091, 0.125 - 0.2, 0.052 + 0.058)), Z, 0.012)

    # ---------------------------------------------------------- the hammer on the right hip, head up
    hx = -0.245
    B.add(CAT_SW, "pelvis", Vector((hx, 0.0, 0.93)), -Z, X, [(0.0, 0.016, 0.016), (0.4, 0.02, 0.02), (0.41, 0.0, 0.0)], sides=6)
    B.add(CAT_IRON, "pelvis", Vector((hx - 0.065, 0.0, 0.955)), X, Y, [(0.0, 0.034, 0.034), (0.012, 0.048, 0.048), (0.118, 0.048, 0.048), (0.13, 0.034, 0.034)],
          sides=8, caps=(True, True), edge_rows=False, rot=math.pi / 8)

    # ---------------------------------------------------------- skin weights
    for verts in B.cores:
        for v in verts:
            wts.apply(v, dl)
    for p in B.parts:
        g = gidx[p["bone"]]
        for v in p["verts"]:
            v[dl].clear()
            v[dl][g] = 1.0

    # ---------------------------------------------------------- UVs and colours
    bm.normal_update()
    for f in bm.faces:
        cat = f[cl]
        if cat in (CAT_IRON, CAT_RIVET):
            W.assign_uv(f, uv0, "iron", 0.7)
        elif cat == CAT_COAL:
            W.assign_uv(f, uv0, "coal", 0.45)
        elif cat == CAT_EMBER:
            W.assign_uv(f, uv0, "ember", 0.4)
    swatch_of = {}
    for p in B.parts:
        if p["cat"] == CAT_SW:
            pass
    u0_, v0_, u1_, v1_ = bh.tile_uv_rect("ember")                  # the hood's glow is one picture over the whole inside, not a tile a face
    for f in bm.faces:
        if f[cl] == CAT_EMBER and f.calc_center_median().z > 1.55:
            for l in f.loops:
                p = l.vert.co
                l[uv0].uv = (u0_ + (u1_ - u0_) * clamp01((p.x + 0.17) / 0.34), v0_ + (v1_ - v0_) * clamp01((p.z - 1.56) / 0.3))
    for f in bm.faces:
        if f[cl] == CAT_SW:
            # belt (leather), hammer haft (wood), the hood's inside (dark iron): by which part owns the face's bone
            owner = next((p for p in B.parts if p["cat"] == CAT_SW and f.verts[0] in p["verts"]), None)
            sw = 3
            if owner:
                sw = 2 if owner["bone"] == "spine_01" else 1 if owner["bone"] == "pelvis" else 3
            for l in f.loops:
                l[uv0].uv = W.swatch_uv(sw)

    def clamp(x):
        return max(0.0, min(1.0, x))
    vtone = {}
    for p in B.parts:
        tone = rng.uniform(0.92, 1.07)
        for v in p["verts"]:
            vtone[v] = (tone, p)
    for f in bm.faces:
        cat = f[cl]
        for l in f.loops:
            if cat in (CAT_COAL, CAT_EMBER):
                l[col] = (1.0, 1.0, 1.0, 1.0)
            elif cat == CAT_SW:
                l[col] = (1.0, 1.0, 1.0, 1.0)
            else:
                v = l.vert
                tone, p = vtone.get(v, (1.0, None))
                nz = v.normal.z
                t = clamp(0.5 + 0.5 * nz) ** 1.4 * 0.75
                c = [IRON_BASE[i] + (IRON_LIT[i] - IRON_BASE[i]) * t for i in range(3)]
                if p is not None and v in p["edge"] and not p.get("rivet"):
                    k = 0.30 + 0.25 * rng.random()
                    c = [c[i] + (RUST[i] - c[i]) * k for i in range(3)]
                if p is not None and p.get("rivet"):
                    c = [c[i] + (RUST[i] - c[i]) * 0.2 for i in range(3)]
                soot = p["soot"] if p else 0.0
                if soot and nz > -0.2:
                    s = soot * clamp(0.4 + nz)
                    c = [c[i] * (1 - 0.45 * s) for i in range(3)]
                c = [min(1.0, x * tone) for x in c]
                l[col] = (*W.vcol(tuple(c), TEX_AVG), 1.0)
    for f in bm.faces:
        f.material_index = 0
        if f[cl] == CAT_RIVET:
            f.smooth = False

    mesh = host.data
    host.vertex_groups.clear()
    mesh.clear_geometry()
    mesh.materials.clear()
    for n in names0:
        host.vertex_groups.new(name=n)
    mesh.materials.append(build_materials(img_atlas, img_emit))
    bm.to_mesh(mesh)
    bm.free()
    if "custom_normal" in mesh.attributes:
        mesh.attributes.remove(mesh.attributes["custom_normal"])
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    print("FORGE_WIGHT_TRIANGLES", tris)
    host.name = "forge_wight"

    # the smoke point: an empty inside the hood, on the Head bone
    emp = bpy.data.objects.new("smoke_point", None)
    emp.empty_display_type = "PLAIN_AXES"
    bpy.context.scene.collection.objects.link(emp)
    emp.parent = arm
    emp.parent_type = "BONE"
    emp.parent_bone = "Head"
    emp.matrix_world = Matrix.Translation((0, 0.03, 1.70))

    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (arm, host, emp):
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
    print("FORGE_WIGHT_BYTES", os.path.getsize(out))
    print("FORGE_WIGHT_OUT", out)


if __name__ == "__main__":
    main()
