"""The Barrow Troll (MON-04), built to its look sheet and spec: docs/art/sheets/monster-barrow-troll.png and .md.

    blender --background --python tools/blender/monsters/build_barrow_troll.py -- [--out PATH]

Method: tools/blender/monsters/README.md and the brief tools/blender/briefs/monster-2-forge-wight-barrow-troll-ash-drake.md. It starts from
the pack's peasant man (assets/models/quaternius-universal-people/peasant-man.glb) and keeps its 65-bone person skeleton (every bone and
every name) and the clips the world plays (Idle_Loop, Walk_Loop, Jog_Fwd_Loop, Sword_Attack). The brief lets the troll's joints move to its
build, so the rest pose is POSED and applied as the new rest: the spine hunched forward, the knees bent and bowed, the arms and hands
made longer and bigger (the arms reach the knees). The peasant's skin weights are carried over to the new rest pose and copied to the
troll's own body. Clips are rotations off the rest pose, so they play as before from the hunch.

Added clips: `Hit` (a flinch, 0.6 s), `Death` (it buckles and falls forward, 1.5 s) and `Attack` (a two-handed overhead smash, 1.2 s:
Sword_Attack is a one-armed lunge).

The body, all over the skeleton, in the painted swatches (troll-skin, moss, bone):
  * a heavy lofted body: a round belly, great shoulders, arms to the knees ending in huge knuckled hands, short thick bowed legs and broad
    bare feet with toes; a bald lumpy head with a heavy brow, a bulbous nose, deep dark eyes and small pointed ears;
  * round stony nodules all over (real bumps), grey-green moss matted over the shoulders and back with cutout tufts along its edges,
    pale dry roots wrapped round the chest and the arms, a dead sapling (a cutout card) on the right shoulder, a bronze ring brooch
    caught in the roots on the chest and a rusted dagger stuck in them at the waist.
No emissive parts and no smoke_point. The game sizes it to its height (`data/monsters.json`).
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
SRC = os.path.join(ROOT, "assets", "models", "quaternius-universal-people", "peasant-man.glb")
OUT = os.path.join(ROOT, "docs", "world", "models", "animals", "barrow-troll.glb")
KEEP = ["Idle_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Sword_Attack", "Hit", "Death", "Attack"]
HOST = "Male_Peasant_Body"
WEIGHT_SRC = ["Male_Peasant_Body", "Male_Peasant_Arms", "Male_Peasant_Legs", "Male_Peasant_Feet", "SuperHero_Male"]
DELETE = ["Eyebrows", "Eyes", "Hair_SimpleParted", "Icosphere"]

rng = random.Random(4001)
W.rng.seed(4002)
bh.rng.seed(4003)

# colours (sRGB) from the spec, taken down a little: a swatch comes out paler in a lit render than the sheet's ink
LOOK_K = 0.7
OLIVE = (0.435, 0.431, 0.345)       # #6F6E58
OCHRE = (0.659, 0.541, 0.333)       # #A88A55
MOSS = (0.369, 0.416, 0.251)        # #5E6A40
ROOT = (0.788, 0.706, 0.541)        # #C9B48A
TEX_AVG = 0.80

TILES = {"skin": (0, 256, 256, 512), "moss": (256, 384, 384, 512), "bone": (384, 384, 512, 512)}
SWATCHES = [(0.03, 0.03, 0.03), (0.50, 0.33, 0.12), (0.32, 0.17, 0.08), (0.16, 0.12, 0.10)]       # black (eyes), bronze, rust, dark grip
CAT_SKIN, CAT_MOSS, CAT_BONE, CAT_SW, CAT_TUFT = 0, 1, 2, 3, W.CAT_TUFT
assert CAT_TUFT not in (0, 1, 2, 3)


# ------------------------------------------------------------------ the new rest pose
def pose_to_new_rest(arm, sources, cfg=None):
    """Pose the skeleton to the troll's build, carry the peasant's meshes (their weights) to that pose, and make it the rest pose."""
    ad = arm.animation_data
    muted = [(t, t.mute) for t in ad.nla_tracks]
    for t, _ in muted:
        t.mute = True
    ad.action = None
    pb = arm.pose.bones
    for b in pb:                                   # (the importer leaves a clip's pose on the bones)
        b.rotation_quaternion = (1, 0, 0, 0)
        b.location = (0, 0, 0)
        b.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    rest = {b.name: b.matrix_local.to_3x3() for b in arm.data.bones}

    def rot(name, ang, axis="X"):
        m = rest[name]
        pb[name].rotation_quaternion = (m.inverted() @ Matrix.Rotation(ang, 3, axis) @ m).to_quaternion()

    c = dict(spine=(0.22, 0.22, 0.2), neck=-0.34, head=-0.24, thigh=-0.5, calf=0.78, foot=-0.28, bow=0.2, clav=1.0, arm=1.2, hand=1.85)
    c.update(cfg or {})
    for n, a in (("spine_01", c["spine"][0]), ("spine_02", c["spine"][1]), ("spine_03", c["spine"][2]), ("neck_01", c["neck"]), ("Head", c["head"])):
        rot(n, a)
    for s in ("l", "r"):
        rot("thigh_" + s, c["thigh"])
        rot("calf_" + s, c["calf"])
        rot("foot_" + s, c["foot"])
        rot("thigh_" + s, -c["bow"] if s == "l" else c["bow"], "Y")           # bowed: the knees apart
        rot("calf_" + s, 0.85 * c["bow"] if s == "l" else -0.85 * c["bow"], "Y")
        pb["upperarm_" + s].scale = (1.0, c["arm"] / c["clav"], 1.0)
        pb["clavicle_" + s].scale = (1.0, c["clav"], 1.0)
        pb["hand_" + s].scale = (c["hand"], c.get("hand_len", c["arm"]), c["hand"])
        rot("clavicle_" + s, 0.1, "Y" if s == "l" else "Y")
    bpy.context.view_layer.update()

    def low(side_names):
        return min(min(pb[n].head.z, pb[n].tail.z) for n in side_names)
    names = ["foot_l", "ball_l", "ball_leaf_l", "foot_r", "ball_r", "ball_leaf_r"]
    rest_low = min(min(arm.data.bones[n].head_local.z, arm.data.bones[n].tail_local.z) for n in names)
    dz = rest_low - low(names)
    pb["pelvis"].location = rest["pelvis"].inverted() @ Vector((0, 0, dz))
    bpy.context.view_layer.update()
    # the peasant's meshes in this pose: their vertices where the skeleton now puts them, with their weights
    dg = bpy.context.evaluated_depsgraph_get()
    bm0 = bmesh.new()
    for o in sources:
        base = len(bm0.verts)
        bm0.from_mesh(o.data)
        ev = o.evaluated_get(dg).to_mesh()
        bm0.verts.ensure_lookup_table()
        for i, v in enumerate(ev.vertices):
            bm0.verts[base + i].co = o.matrix_world @ v.co
        o.evaluated_get(dg).to_mesh_clear()
    # make the pose the rest pose
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in pb:
        b.rotation_quaternion = (1, 0, 0, 0)
        b.location = (0, 0, 0)
        b.scale = (1, 1, 1)
    for t, m in muted:
        t.mute = m
    bpy.context.view_layer.update()
    return bm0


# ------------------------------------------------------------------ the cutout sheet: moss tufts and a dead sapling
def cutout_image():
    img = W.tuft_image()
    cx0, cy0 = 3 * W.CELL_W, 1 * W.CELL_H
    img[cy0:cy0 + W.CELL_H, cx0:cx0 + W.CELL_W] = 0
    r = random.Random(4010)

    def line(x0, y0, x1, y1, w):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for dx in range(-int(w), int(w) + 1):
                for dy in range(-int(w), int(w) + 1):
                    xx, yy = int(x + dx), int(y + dy)
                    if 0 <= xx < W.CELL_W and 0 <= yy < W.CELL_H:
                        img[cy0 + yy, cx0 + xx, :3] = 0.82
                        img[cy0 + yy, cx0 + xx, 3] = 1.0

    def branch(x, y, ang, ln, w, depth):
        x1, y1 = x + math.sin(ang) * ln, y + math.cos(ang) * ln
        line(x, y, x1, y1, w)
        if depth > 0:
            for da, f in ((-0.55, 0.7), (0.5, 0.65), (0.05, 0.6)):
                if r.random() < 0.85:
                    branch(x1, y1, ang + da + r.uniform(-0.15, 0.15), ln * f, max(0.6, w * 0.7), depth - 1)
    branch(W.CELL_W / 2, 3, 0.0, 34, 1.7, 4)
    return np.clip(img, 0, 1)


def make_cutout():
    img = bpy.data.images.new("troll_cutout", W.TUFT_W, W.TUFT_H, alpha=True)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(cutout_image().astype(np.float32).ravel())
    img.file_format = "PNG"
    img.update()
    img.pack()
    return img


def build_mats(img_atlas, img_cut):
    mat, nt, bsdf, tex, vc, mix_ = C._atlas_material("house", img_atlas)
    mat2, nt2, bsdf2, tex_t, vc2, mix2 = C._atlas_material("straw", img_cut)
    tex_t.extension = "EXTEND"
    nt2.links.new(tex_t.outputs["Alpha"], bsdf2.inputs["Alpha"])
    mat2.use_backface_culling = False
    return mat, mat2


# ------------------------------------------------------------------ animation
def add_actions(arm):
    """`Hit` (a flinch), `Death` (it buckles and falls forward) and `Attack` (a two-handed overhead smash), keyed off the idle pose."""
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

    def reset():
        for b in pb:
            b.rotation_quaternion = base[b.name][0].copy()
            b.location = base[b.name][1].copy()

    def apply_small(spec):
        for name, s in spec.items():
            b = pb[name]
            q = base[name][0].copy()
            for ax in ("X", "Y", "Z"):
                if ax.lower() in s:
                    q = q @ dq(name, ax, s[ax.lower()])
            b.rotation_quaternion = q
            if "move" in s:
                b.location = base[name][1] + mats[name].inverted() @ Vector(s["move"])

    def world_rot(name, ang, axis="X"):
        """Turn a bone about an armature axis from where it now stands (its parents already posed)."""
        b = pb[name]
        bpy.context.view_layer.update()
        par = b.parent
        rel = par.bone.matrix_local.inverted() @ b.bone.matrix_local
        pm = (par.matrix @ rel).to_3x3()
        cur = b.matrix.to_3x3()
        target = Matrix.Rotation(ang, 3, axis) @ cur
        b.rotation_quaternion = (pm.inverted() @ target).to_quaternion()

    def key_all(frame):
        for b in pb:
            b.keyframe_insert("rotation_quaternion", frame=frame)
            b.keyframe_insert("location", frame=frame)

    def make(name, keys):
        act = bpy.data.actions.new(name)
        ad.action = act
        for f, fn in keys:
            reset()
            fn()
            key_all(f)
        ad.action = None
        tr = ad.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 0, act)

    def spine(a, b, c, n, h):
        return {"spine_01": {"x": a}, "spine_02": {"x": b}, "spine_03": {"x": c}, "neck_01": {"x": n}, "Head": {"x": h}}

    N = fps
    hp = spine(-0.12, -0.14, -0.16, -0.14, -0.3)
    hp["pelvis"] = {"move": (0, 0.05, -0.03)}
    hm = spine(-0.05, -0.06, -0.07, -0.06, -0.1)
    ha = spine(0.02, 0.02, 0.03, 0.03, 0.04)
    make("Hit", [(0, lambda: None), (4, lambda: apply_small(hp)), (8, lambda: apply_small(hm)), (12, lambda: apply_small(ha)), (int(N * 0.6), lambda: None)])

    def d_mid():
        s = spine(0.12, 0.14, 0.14, 0.1, 0.12)
        s["pelvis"] = {"move": (0, 0, -0.06)}
        for k in ("l", "r"):
            s["thigh_" + k] = {"x": -0.3}
            s["calf_" + k] = {"x": 0.5}
        apply_small(s)

    def d_fall(extra):
        def fn():
            s = spine(0.3 + extra, 0.34 + extra, 0.34 + extra, 0.3, 0.4)
            s["pelvis"] = {"move": (0, -0.1, -0.34)}
            for k in ("l", "r"):
                s["thigh_" + k] = {"x": -0.55}
                s["calf_" + k] = {"x": 1.05}
                s["foot_" + k] = {"x": -0.2}
            apply_small(s)
        return fn
    make("Death", [(0, lambda: None), (10, d_mid), (24, d_fall(0.0)), (36, d_fall(0.1)), (int(N * 1.5), d_fall(0.16))])

    def a_wind():
        apply_small(spine(-0.25, -0.3, -0.3, -0.1, -0.2))
        for k in ("l", "r"):
            world_rot("upperarm_" + k, -2.5)
            world_rot("lowerarm_" + k, -0.3)

    def a_slam():
        apply_small(spine(0.32, 0.4, 0.4, 0.2, 0.3))
        pb["pelvis"].location = base["pelvis"][1] + mats["pelvis"].inverted() @ Vector((0, -0.05, -0.08))
        for k in ("l", "r"):
            world_rot("upperarm_" + k, -0.7)
            world_rot("lowerarm_" + k, -0.15)

    def a_after():
        apply_small(spine(0.18, 0.2, 0.2, 0.1, 0.15))
        for k in ("l", "r"):
            world_rot("upperarm_" + k, -0.5)
    make("Attack", [(0, lambda: None), (14, a_wind), (19, a_wind), (24, a_slam), (30, a_after), (int(N * 1.2), lambda: None)])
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
    names0 = [g.name for g in host.vertex_groups]
    sources = [bpy.data.objects[n] for n in WEIGHT_SRC]
    for o in sources:
        assert [g.name for g in o.vertex_groups] == names0, o.name
    ad = arm.animation_data
    for tr in list(ad.nla_tracks):
        if tr.name not in KEEP:
            ad.nla_tracks.remove(tr)
    for a in list(bpy.data.actions):
        if a.name not in KEEP:
            bpy.data.actions.remove(a)
    bm0 = pose_to_new_rest(arm, sources)
    dl0 = bm0.verts.layers.deform.verify()
    bm0.verts.index_update()
    wts = W.Weights(bm0, dl0)
    bm0.free()
    for n in DELETE:
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o is not host:
            bpy.data.objects.remove(o, do_unlink=True)
    host.shape_key_clear()
    ad.action = None
    add_actions(arm)
    gidx = {n: i for i, n in enumerate(names0)}

    C.layout(TILES, SWATCHES)

    def soft(a, k):
        m = a.reshape(-1, 3).mean(axis=0)
        return np.clip(m + (a - m) * k, 0, 1)
    arr = C.atlas({
        "skin": lambda h, w: soft(C.swatch_cell("troll-skin", h, w, (TEX_AVG,) * 3), 1.0),
        "moss": lambda h, w: C.swatch_cell("moss", h, w, (0.27, 0.31, 0.20)),
        "bone": lambda h, w: C.swatch_cell("bone", h, w, tuple(x * LOOK_K for x in ROOT)),
    })
    img_atlas = bh.make_image(arr)
    img_cut = make_cutout()

    B = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in arm.data.bones}
    for n in ("pelvis", "spine_03", "neck_01", "Head", "upperarm_l", "lowerarm_l", "hand_l", "index_01_l", "thigh_l", "calf_l", "foot_l", "ball_l"):
        print("BONE", n, [round(x, 3) for x in B[n][0]], [round(x, 3) for x in B[n][1]])
    head = lambda n: B[n][0]
    tail = lambda n: B[n][1]
    mid = lambda n: (B[n][0] + B[n][1]) / 2

    bm = bmesh.new()
    dl = bm.verts.layers.deform.verify()
    cl = bm.faces.layers.int.new("cat")
    uv0 = bm.loops.layers.uv.new("UVMap")
    col = bm.loops.layers.float_color.new("Color")
    soft_verts = []                      # skinned by copying the peasant's weights
    rigid = []                           # (verts, bone): one bone, weight 1
    nodule_sites = []                    # (tube, t range, angle range, count, R range)
    created = []

    def body(cat, verts):
        soft_verts.extend(verts)

    # ---- torso, belly, shoulders, neck
    torso_pts = [head("pelvis") + Vector((0, 0.0, -0.08)), head("spine_01"), head("spine_02"), head("spine_03"), head("neck_01")]
    torso = K.Tube(bm, cl, CAT_SKIN, torso_pts, [0.29, 0.30, 0.33, 0.41, 0.2], [0.21, 0.26, 0.29, 0.27, 0.17], sides=12, caps=(True, True), up=X, per=2)
    soft_verts += torso.verts
    fwd = Vector((0, -1, 0))
    for p, r in ((head("spine_01") + fwd * 0.12 + Vector((0, 0, -0.07)), (0.26, 0.2, 0.22)),):
        v, _ = K.ellipsoid(bm, cl, CAT_SKIN, p, r, seg=10, rings=5)
        soft_verts += v
    for s in ("l", "r"):
        v, _ = K.ellipsoid(bm, cl, CAT_SKIN, head("upperarm_" + s) + Vector((0, 0.0, 0.02)), (0.2, 0.18, 0.18), seg=8, rings=4)
        soft_verts += v
    neck = K.Tube(bm, cl, CAT_SKIN, [head("neck_01") + Vector((0, 0, -0.03)), tail("neck_01"), head("Head") + (tail("Head") - head("Head")) * 0.2], [0.15, 0.135, 0.13], sides=8, per=1)
    soft_verts += neck.verts
    nodule_sites.append((torso, (0.1, 0.95), (0, 2 * math.pi), 34, (0.03, 0.055), "torso"))

    # ---- arms, hands
    arm_tubes = {}
    for s in ("l", "r"):
        pts = [head("upperarm_" + s) + Vector((0.0, 0, 0)), mid("upperarm_" + s), head("lowerarm_" + s), mid("lowerarm_" + s), head("hand_" + s) + (head("hand_" + s) - mid("lowerarm_" + s)) * 0.1]
        t = K.Tube(bm, cl, CAT_SKIN, pts, [0.15, 0.145, 0.125, 0.115, 0.09], sides=8, per=2)
        arm_tubes[s] = t
        soft_verts += t.verts
        v, _ = K.ellipsoid(bm, cl, CAT_SKIN, head("lowerarm_" + s), (0.13, 0.13, 0.13), seg=8, rings=4)
        soft_verts += v
        nodule_sites.append((t, (0.1, 0.95), (0, 2 * math.pi), 16, (0.025, 0.045), "arm"))
        fing = [head("index_01_" + s), head("middle_01_" + s), head("ring_01_" + s), head("pinky_01_" + s), head("thumb_01_" + s)]
        palm_c = (head("hand_" + s) + sum(fing[:4], Vector()) / 4) / 2
        d = (sum(fing[:4], Vector()) / 4 - head("hand_" + s)).normalized()
        v, _ = K.ellipsoid(bm, cl, CAT_SKIN, palm_c, (0.1, 0.1, 0.065), frame=(d.cross(Z).normalized() if abs(d.z) < 0.9 else X, d, Z), seg=8, rings=4)
        soft_verts += v
        for fn, chain in (("index", 3), ("middle", 3), ("ring", 3), ("pinky", 3), ("thumb", 3)):
            pts = [head(f"{fn}_01_{s}"), head(f"{fn}_02_{s}"), head(f"{fn}_03_{s}"), head(f"{fn}_04_leaf_{s}"), tail(f"{fn}_04_leaf_{s}")]
            r0 = 0.036 if fn != "thumb" else 0.042
            ft = K.Tube(bm, cl, CAT_SKIN, pts, [r0, r0 * 0.92, r0 * 0.82, r0 * 0.7, r0 * 0.4], sides=5, caps=(False, True), up=Z)
            soft_verts += ft.verts

    # ---- legs and feet
    for s in ("l", "r"):
        pts = [head("thigh_" + s) + Vector((0, 0, 0.04)), mid("thigh_" + s), head("calf_" + s), mid("calf_" + s), tail("calf_" + s)]
        lt = K.Tube(bm, cl, CAT_SKIN, pts, [0.15, 0.145, 0.125, 0.105, 0.08], sides=8, per=2)
        soft_verts += lt.verts
        v, _ = K.ellipsoid(bm, cl, CAT_SKIN, head("calf_" + s) + Vector((0, -0.03, 0)), (0.125, 0.12, 0.12), seg=8, rings=4)
        soft_verts += v
        nodule_sites.append((lt, (0.05, 0.95), (0, 2 * math.pi), 12, (0.025, 0.045), "leg"))
        fh, bh_, bl = head("foot_" + s), head("ball_" + s), tail("ball_leaf_" + s)
        d = (bl - fh)
        L = d.length
        d.normalize()
        c = fh + d * L * 0.5 + Vector((0, 0, 0.01))
        fr = (X, d, d.cross(X).normalized() * -1)
        ev, _ = K.ellipsoid(bm, cl, CAT_SKIN, c, (0.115, L * 0.58, 0.075), frame=fr, seg=8, rings=4)
        soft_verts += ev
        for k in range(5):
            tx = lerp(-0.075, 0.075, k / 4) * (1 if s == "l" else -1)
            tp = bl + d * 0.0 + X * tx + Vector((0, 0, 0.02)) + d * (0.04 - 0.03 * abs(k - 2) / 2)
            tv, _ = K.ellipsoid(bm, cl, CAT_SKIN, tp, (0.03, 0.05, 0.028), frame=fr, seg=6, rings=3)
            soft_verts += tv

    # ---- the head: a bald lumpy skull, a jutting jaw, a heavy brow, a bulbous nose, deep eyes, small pointed ears
    hb, ht = head("Head"), tail("Head")
    up = (ht - hb).normalized()
    hfwd = (Vector((0, -1, 0)) - up * Vector((0, -1, 0)).dot(up)).normalized()
    side = up.cross(hfwd)

    def hp(a, b, c):
        return hb + side * a + hfwd * b + up * c
    hf = (side, hfwd, up)
    head_parts = []
    eye_verts = set()
    for centre, radii in ((hp(0, -0.01, 0.1), (0.15, 0.17, 0.175)), (hp(0, 0.085, 0.01), (0.12, 0.115, 0.095)), (hp(0, 0.14, 0.155), (0.14, 0.055, 0.04)),
                          (hp(0, 0.17, 0.085), (0.048, 0.07, 0.062)), (hp(0, 0.03, 0.22), (0.08, 0.09, 0.055))):
        v, _ = K.ellipsoid(bm, cl, CAT_SKIN, centre, radii, frame=hf, seg=10, rings=5)
        head_parts += v
    for sgn in (-1, 1):
        v, _ = K.ellipsoid(bm, cl, CAT_SW, hp(sgn * 0.058, 0.15, 0.112), (0.022, 0.016, 0.018), frame=hf, seg=6, rings=3)
        eye_verts.update(v)
        head_parts += v
        ev, ef = K.lathe(bm, cl, CAT_SKIN, hp(sgn * 0.13, 0.0, 0.1), side * sgn * 0.8 + up * 0.7, hfwd, [(0, 0.032, 0.02), (0.05, 0.02, 0.012), (0.1, 0.0, 0.0)], sides=5)
        head_parts += ev
    rigid.append((head_parts, "Head"))

    # ---- the grave goods: a bronze brooch on the chest, a rusted dagger at the waist, a dead sapling on the right shoulder
    tp, tn = torso.at(0.72, 3 * math.pi / 2, 0.02)
    ring_pts = []
    nu = tn.cross(X).normalized()
    nv = tn.cross(nu).normalized()
    for k in range(13):
        a = 2 * math.pi * k / 12
        ring_pts.append(tp + (nu * math.cos(a) + nv * math.sin(a)) * 0.05)
    brooch = K.Tube(bm, cl, CAT_SW, ring_pts, [0.011] * 13, sides=6)
    soft_verts_brooch = brooch.verts
    rigid_p = []
    rigid.append((soft_verts_brooch, ("at", tp)))
    wp, wn = torso.at(0.22, 7 * math.pi / 4 + 0.35, 0.0)
    dd = (wn * -0.35 + Vector((0, 0, 1)) * 0.1 + Vector((-1, 0, 0)) * 0.4).normalized()
    dv, _ = K.lathe(bm, cl, CAT_SW, wp + wn * 0.0, -dd, X, [(-0.06, 0.016, 0.02), (-0.0, 0.02, 0.014), (0.0, 0.075, 0.016), (0.014, 0.075, 0.016), (0.015, 0.024, 0.008), (0.2, 0.02, 0.007), (0.26, 0.0, 0.0)],
                    sides=4)
    # (the blade runs into the body along -dd; the handle stands out)
    rigid.append((dv, ("at", wp)))

    # ---- the nodules: round stony bumps over the body
    nod = []
    for tube, (t0, t1), (a0, a1), count, (r0, r1), region in nodule_sites:
        for _ in range(count):
            t, ang = rng.uniform(t0, t1), rng.uniform(a0, a1)
            p, n = tube.at(t, ang)
            if region == "torso" and n.y < -0.5 and 0.3 < t < 0.85 and abs(p.x) < 0.1:
                continue                                                   # leave the belly's middle bare, as on the sheet
            R = rng.uniform(r0, r1)
            v, f = K.dome(bm, cl, CAT_SKIN, p, n, R, R * rng.uniform(0.5, 0.75), seg=5, elong=rng.uniform(1.0, 1.25), rot=rng.uniform(0, 3))
            nod.append((v, p))
    for v, p in nod:
        rigid.append((v, ("at", p)))

    # ---- roots: pale dry roots wrapped round the chest and the arms
    root_verts = []
    for k in range(5):
        pts = []
        a0 = rng.uniform(0, 2 * math.pi)
        turns = rng.uniform(0.35, 0.7) * (1 if k % 2 else -1)
        t0, t1 = rng.uniform(0.15, 0.4), rng.uniform(0.8, 0.98)
        for i in range(14):
            f = i / 13
            p, n = torso.at(lerp(t0, t1, f), a0 + turns * 2 * math.pi * f, 0.012)
            pts.append(p)
        rt = K.Tube(bm, cl, CAT_BONE, pts, [0.013 - 0.006 * (i / 13) for i in range(14)], sides=3)
        root_verts += rt.verts
    for s in ("l", "r"):
        for k in range(3):
            pts = []
            a0 = rng.uniform(0, 2 * math.pi)
            for i in range(11):
                f = i / 10
                p, n = arm_tubes[s].at(lerp(0.05, 0.9, f), a0 + (2.6 + k) * f * (1 if k % 2 else -1), 0.01)
                pts.append(p)
            rt = K.Tube(bm, cl, CAT_BONE, pts, [0.011 - 0.005 * (i / 10) for i in range(11)], sides=3)
            root_verts += rt.verts
    for v in root_verts:
        wts.apply(v, dl)

    # ---- moss tufts along the shoulders and the back, hanging off the edges
    tufts = []
    sites = []
    for _ in range(46):
        sites.append(torso.at(rng.uniform(0.6, 0.95), rng.uniform(0.15 * math.pi, 0.95 * math.pi), 0.0))
    for s in ("l", "r"):
        for _ in range(14):
            sites.append(arm_tubes[s].at(rng.uniform(0.02, 0.5), rng.uniform(-0.2, math.pi + 0.2), 0.0))
    for p, n in sites:
        if n.z < -0.3:
            continue
        fc = W.tuft(bm, uv0, dl, cl, p, n, Vector((0, 0.15, -1)), rng.uniform(0.09, 0.17), rng.uniform(0.07, 0.12), bend=0.5, lift=0.01, created=created,
                    cell=rng.randrange(0, 7))
        tufts.append(fc)
    # the sapling: two crossed cards on the right shoulder
    sp = head("upperarm_r") + Vector((0.0, 0.03, 0.17))
    sap = []
    for ang in (0.0, math.pi / 2):
        d = Vector((math.cos(ang), math.sin(ang), 0))
        vs = [bm.verts.new(sp - d * 0.11), bm.verts.new(sp + d * 0.11), bm.verts.new(sp + d * 0.11 + Z * 0.34), bm.verts.new(sp - d * 0.11 + Z * 0.34)]
        f = bm.faces.new(vs)
        f[cl] = CAT_TUFT
        u0, u1 = (3 * W.CELL_W + 1) / W.TUFT_W, (4 * W.CELL_W - 1) / W.TUFT_W
        v0, v1 = (1 * W.CELL_H + 1) / W.TUFT_H, (2 * W.CELL_H - 1) / W.TUFT_H
        for l, q in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
            l[uv0].uv = q
        sap.append((f, vs))
    sap_verts = [v for _, vs in sap for v in vs]
    rigid.append((sap_verts, "clavicle_r"))

    # ---- skin weights
    for v in soft_verts:
        wts.apply(v, dl)
    for verts, tag in rigid:
        for v in verts:
            v[dl].clear()
        if isinstance(tag, tuple):
            wts.apply(verts[0], dl, tag[1])
            wgt = dict(verts[0][dl].items())
            for v in verts:
                v[dl].clear()
                for g, x in wgt.items():
                    v[dl][g] = x
        else:
            for v in verts:
                v[dl][gidx[tag]] = 1.0
    for root, vs in created:
        for v in vs:
            wts.apply(v, dl, root)

    # ---- UVs and colours
    bm.normal_update()
    waist_z = head("pelvis").z + 0.1

    def moss_amount(p, n):
        if p.z < waist_z or (p - head("Head")).length < 0.3:
            return 0.0
        sh = clamp((p.z - waist_z) / 0.35)
        top = clamp(n.z * 1.3 + 0.1)
        back = clamp(n.y * 1.5 + 0.2)
        arm = 1.0 if abs(p.x) > 0.22 else 0.0
        a = sh * max(top, back) * (0.65 + 0.35 * arm)
        return clamp((a - 0.32) * 2.4 + (bh.vnoise3(p, 0.22) - 0.5) * 0.9)

    for f in bm.faces:
        cat = f[cl]
        if cat == CAT_SKIN:
            m = sum(moss_amount(l.vert.co, l.vert.normal) for l in f.loops) / len(f.loops)
            if m > 0.5 and f.calc_center_median().y > -0.4:
                f[cl] = CAT_MOSS
    for f in bm.faces:
        cat = f[cl]
        if cat == CAT_SKIN:
            W.assign_uv(f, uv0, "skin", 0.7)
        elif cat == CAT_MOSS:
            W.assign_uv(f, uv0, "moss", 0.7)
        elif cat == CAT_BONE:
            W.assign_uv(f, uv0, "bone", 0.4)
    # solid swatches: the brooch bronze, the dagger rust and grip, the eyes black
    sw_of = {}
    for verts, tag in rigid:
        pass
    for v in brooch.verts:
        sw_of[v] = 1
    for v in dv:
        sw_of[v] = 2
    for v in eye_verts:
        sw_of[v] = 0
    for f in bm.faces:
        if f[cl] == CAT_SW:
            k = sw_of.get(f.verts[0], 0)
            for l in f.loops:
                l[uv0].uv = W.swatch_uv(k)
    for f in bm.faces:
        cat = f[cl]
        for l in f.loops:
            v = l.vert
            if cat in (CAT_SKIN, CAT_MOSS):
                n = v.normal
                p = v.co
                patch = clamp((bh.vnoise3(p, 0.35) - 0.3) * 2.2)
                c = tuple(lerp(OLIVE[i], OCHRE[i], patch * 0.8) for i in range(3))
                low = clamp((p.z - waist_z) / 0.3) if False else 1.0
                shade = 0.7 + 0.3 * clamp(0.5 + 0.6 * n.z)
                if cat == CAT_MOSS:
                    c = tuple(x * rng.uniform(0.93, 1.07) for x in (1, 1, 1))
                    l[col] = (*c, 1.0)
                else:
                    c = tuple(x * LOOK_K * shade for x in c)
                    l[col] = (*W.vcol(c, TEX_AVG), 1.0)
            elif cat == CAT_BONE:
                l[col] = (*W.vcol(tuple(x * rng.uniform(0.85, 1.0) for x in (1, 1, 1)), 1.0), 1.0) if False else (rng.uniform(0.82, 1.0),) * 3 + (1.0,)
            else:
                l[col] = (1.0, 1.0, 1.0, 1.0)
    for fc in tufts:
        c = tuple(x * LOOK_K * rng.uniform(0.85, 1.1) for x in MOSS)
        for k, l in enumerate(fc.loops):
            tone = 1.0 if k < 2 else 0.8
            l[col] = (*W.vcol(tuple(x * tone for x in c), 0.80), 1.0)
        fc.material_index = 1
    for f, vs in sap:
        for l in f.loops:
            l[col] = (*W.vcol((0.45 * 1, 0.4, 0.33), 0.80), 1.0)
        f.material_index = 1
    for f in bm.faces:
        if f[cl] != CAT_TUFT:
            f.material_index = 0

    mesh = host.data
    host.vertex_groups.clear()
    mesh.clear_geometry()
    mesh.materials.clear()
    for n in names0:
        host.vertex_groups.new(name=n)
    mat, mat2 = build_mats(img_atlas, img_cut)
    mesh.materials.append(mat)
    mesh.materials.append(mat2)
    bm.to_mesh(mesh)
    bm.free()
    if "custom_normal" in mesh.attributes:
        mesh.attributes.remove(mesh.attributes["custom_normal"])
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    print("BARROW_TROLL_TRIANGLES", tris)
    host.name = "barrow_troll"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (arm, host):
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
    print("BARROW_TROLL_BYTES", os.path.getsize(out))
    top = max(v.co.z for v in mesh.vertices)
    print("BARROW_TROLL_TOP_Z", round(top, 3))
    print("BARROW_TROLL_OUT", out)


if __name__ == "__main__":
    main()
