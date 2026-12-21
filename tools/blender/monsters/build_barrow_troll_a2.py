"""Barrow Troll, method A, round 2 (22 Dec 2026): the sculpt of the bake-off, with the faults the designer named taken out.

    blender --background --python tools/blender/monsters/build_barrow_troll_a2.py -- [--out PATH]

What changed from `build_barrow_troll_a.py`: less hunch (the troll stands nearly upright, shoulders wide); big long-fingered hands (the fingers are longer
and thicker, the palm bigger) in place of fists; a sharp face (a heavy two-part brow, deep eyes under it, a big nose, an underbite with two tusks, bigger
pointed ears); and moss that ends in hair: cutout tufts on the edges of every moss patch and scattered through it, so no patch ends in a flat edge.

(The text below is the first sculpts, which this still is.)


    blender --background --python tools/blender/monsters/build_barrow_troll_a.py -- [--out PATH]

The same skeleton work as `build_barrow_troll.py` (the peasant's 65 bones, posed to the troll's hunch and made its rest pose; its clips, plus
Hit, Death and a two-handed Attack), but the body is no longer a stack of tubes and balls. It is SCULPTED:
  * metaballs: smooth blended masses placed on the bones, one for each muscle group that shows (the belly, the pecs, the shoulder hump and
    deltoids, biceps and forearms, glutes, thighs, calves), polygonised, then re-meshed by Quadriflow to a clean quad mesh and triangulated;
  * the head sculpted the same way at a finer grain on its own (cranium, brow ridge, cheekbones, jaw and chin, a bulbous nose with wings, eye
    sockets cut in and dark eyes set in them) with small pointed ears;
  * nodules, roots, moss (patches and cutout tufts), the brooch, the dagger and the sapling laid on it by ray-casting onto the finished surface,
    so every one of them sits on the skin.
Painted from the swatches (troll-skin warm ochre with olive in the hollows, moss, bone) on one 1024 px atlas plus one small cutout PNG.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))
import common as C  # noqa: E402
import build_house as bh  # noqa: E402
import build_cinder_wolf as W  # noqa: E402
import build_barrow_troll as T  # noqa: E402  (the skeleton work, the clips and the cutout sheet are shared)
import kit as K  # noqa: E402
import build_barrow_troll_b as BB  # noqa: E402  (its cell-aligned UVs: neighbouring faces share their vertices, which keeps the file small)
from kit import X, Y, Z, clamp, lerp  # noqa: E402

OUT = os.path.join(HERE, "staged", "barrow-troll-a2.glb")
rng = random.Random(8001)
W.rng.seed(8002)
bh.rng.seed(8003)

OLIVE, OCHRE, MOSS, ROOT_C = T.OLIVE, T.OCHRE, T.MOSS, T.ROOT
LOOK_K = 0.8
TEX_AVG = 0.8
TILES = T.TILES
SWATCHES = T.SWATCHES
CAT_SKIN, CAT_MOSS, CAT_BONE, CAT_SW, CAT_TUFT = T.CAT_SKIN, T.CAT_MOSS, T.CAT_BONE, T.CAT_SW, T.CAT_TUFT
POSE = dict(spine=(0.07, 0.07, 0.05), neck=-0.1, head=-0.04, thigh=-0.12, calf=0.22, foot=-0.07, bow=0.16, clav=2.0, arm=1.25, hand=2.3, hand_len=1.9)
WARM = (0.70, 0.54, 0.28)                    # the sheet's warm ochre skin, a little more saturated than #A88A55 so it does not wash out grey in a lit render
HOLLOW = (0.45, 0.42, 0.26)                  # olive in the hollows
KMB = 0.574                                  # a metaball ellipsoid of size s stands about KMB * s across, at threshold 0.6 and stiffness 2


# ------------------------------------------------------------------ metaballs
class Blobs:
    def __init__(self, name, res, thr=0.6):
        self.mb = bpy.data.metaballs.new(name)
        self.mb.resolution = res
        self.mb.render_resolution = res
        self.mb.threshold = thr
        self.name = name

    def ball(self, c, half, frame=None, stiff=2.0, negative=False):
        """An ellipsoid centred on c with half-axes `half` along the frame's (x, y, z)."""
        e = self.mb.elements.new(type="ELLIPSOID")
        e.co = Vector(c)
        e.radius = 1.0
        e.size_x, e.size_y, e.size_z = (h / KMB for h in half)
        e.stiffness = stiff
        e.use_negative = negative
        if frame:
            m = Matrix((frame[0], frame[1], frame[2])).transposed()
            e.rotation = m.to_quaternion()
        return e

    def limb(self, p0, p1, r0, r1, n=4, stiff=2.0, up=X, squash=1.0):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        dn = d.normalized()
        u = (up - dn * up.dot(dn))
        if u.length < 1e-3:
            u = Y
        u.normalize()
        v = dn.cross(u).normalized()
        for i in range(n):
            t = (i + 0.5) / n
            r = lerp(r0, r1, t)
            # the long axis along the limb (x of the frame), the two others across
            self.ball(p0 + d * t, (L / n * 0.85 + r * 0.35, r, r * squash), (dn, u, v), stiff)

    def to_mesh(self):
        ob = bpy.data.objects.new(self.name, self.mb)
        bpy.context.scene.collection.objects.link(ob)
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.convert(target="MESH")
        return bpy.context.view_layer.objects.active


def relax_fingers(keep=0.2):
    """The pack's clips close the hand into a loose fist, which hid the troll's long fingers. Every finger rotation in every clip is eased toward
    the straight finger, keeping `keep` of it, so the hands hang open with their fingers long and a little curled."""
    for act in bpy.data.actions:
        by = {}
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        if fc.data_path.startswith("pose.bones[") and fc.data_path.endswith("rotation_quaternion"):
                            nm = fc.data_path.split('"')[1]
                            if nm.startswith(("index", "middle", "ring", "pinky", "thumb")):
                                by.setdefault(nm, {})[fc.array_index] = fc
        for nm, cs in by.items():
            n = len(cs[0].keyframe_points)
            for k in range(n):
                q = Quaternion([cs[i].keyframe_points[k].co[1] for i in range(4)])
                q2 = Quaternion((1, 0, 0, 0)).slerp(q, keep)
                for i in range(4):
                    cs[i].keyframe_points[k].co[1] = q2[i]
                    cs[i].keyframe_points[k].handle_left[1] = q2[i]
                    cs[i].keyframe_points[k].handle_right[1] = q2[i]
            for fc in cs.values():
                fc.update()


def retopo(ob, quads):
    """Quadriflow to a clean quad mesh with about `quads` faces, then triangles; falls back on collapse decimation."""
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)      # (the polygonised metaballs are a soup of unjoined triangles)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    n0 = len(ob.data.polygons)
    res = bpy.ops.object.quadriflow_remesh(mode="FACES", target_faces=quads, use_mesh_symmetry=False, use_preserve_sharp=False, use_preserve_boundary=False,
                                           smooth_normals=True, seed=4)
    how = "quadriflow"
    if res != {"FINISHED"} or len(ob.data.polygons) > quads * 1.4:
        how = "decimate"
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.to_mesh(ob.data)
        bm.free()
        for _ in range(8):
            n = len(ob.data.polygons)
            if n <= quads * 2 * 1.04:
                break
            dec = ob.modifiers.new("dec", "DECIMATE")
            dec.ratio = max(0.02, quads * 2 / n)
            bpy.ops.object.modifier_apply(modifier="dec")
    sm = ob.modifiers.new("sm", "SMOOTH")
    sm.factor = 0.5
    sm.iterations = 1
    bpy.ops.object.modifier_apply(modifier="sm")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    print("A_RETOPO", ob.name, how, n0, "->", len(ob.data.polygons), "tris")
    return ob


# ------------------------------------------------------------------ the sculpt
def sculpt_body(B):
    head, tail = (lambda n: B[n][0]), (lambda n: B[n][1])
    mid = lambda n: (B[n][0] + B[n][1]) / 2
    bl = Blobs("body", 0.03)
    # --- the trunk: hips, belly, ribcage, chest and the hump of the shoulders and back
    pts = [head("pelvis") + Vector((0, 0, -0.1)), head("spine_01"), head("spine_02"), head("spine_03"), head("neck_01")]
    hx = [(0.22, 0.18, 0.16), (0.25, 0.24, 0.16), (0.28, 0.25, 0.16), (0.32, 0.26, 0.15), (0.15, 0.14, 0.1)]
    for i, (p, h) in enumerate(zip(pts, hx)):
        d = (pts[min(i + 1, 4)] - pts[max(i - 1, 0)]).normalized()
        u = (X - d * X.dot(d)).normalized()
        v = d.cross(u).normalized()
        bl.ball(p, (h[0], h[1], h[2] + 0.1), (u, v, d))
    d_t = (head("spine_03") - head("spine_01")).normalized()
    fwd = Vector((0, -1, 0))
    bl.ball(head("spine_01") + fwd * 0.13 + Vector((0, 0, -0.07)), (0.24, 0.19, 0.21))                                      # the round belly
    bl.ball(head("spine_02") + Vector((0, 0.1, 0.0)), (0.26, 0.15, 0.19))                                                  # the back
    for sx in (-1, 1):
        bl.ball(head("spine_03") + Vector((sx * 0.14, -0.11, 0.0)), (0.13, 0.09, 0.1))                                    # the pecs
        bl.ball(head("spine_03") + Vector((sx * 0.2, 0.08, 0.04)), (0.15, 0.12, 0.12))                                   # the muscle of the upper back
        bl.ball(head("pelvis") + Vector((sx * 0.13, 0.12, -0.03)), (0.17, 0.15, 0.16))                                   # the glutes
    bl.ball(head("neck_01") + Vector((0, 0.1, -0.03)), (0.24, 0.16, 0.13))                                               # the hump behind the neck
    # --- arms: great shoulders, biceps, thick forearms
    for s in ("l", "r"):
        sx = 1 if s == "l" else -1
        bl.ball(head("upperarm_" + s) + Vector((sx * 0.03, 0, 0.03)), (0.2, 0.19, 0.19))
        bl.limb(head("upperarm_" + s), head("lowerarm_" + s), 0.15, 0.12, 5)
        bl.ball(mid("upperarm_" + s) + Vector((0, -0.03, 0.0)), (0.22, 0.17, 0.16))
        bl.ball(head("lowerarm_" + s), (0.15, 0.14, 0.14))
        bl.limb(head("lowerarm_" + s), head("hand_" + s), 0.135, 0.085, 5)
        fingers = [head(f"{n}_01_{s}") for n in ("index", "middle", "ring", "pinky")]
        pc = (head("hand_" + s) + sum(fingers, Vector()) / 4) / 2
        dd = (sum(fingers, Vector()) / 4 - head("hand_" + s)).normalized()
        bl.ball(pc, (0.13, 0.115, 0.075), (dd, Z.cross(dd).normalized() if abs(dd.z) < 0.9 else Y, Z))
    # --- legs: short and thick and bowed, a knee, a calf
    for s in ("l", "r"):
        bl.limb(head("thigh_" + s) + Vector((0, 0, 0.05)), head("calf_" + s), 0.185, 0.14, 5, squash=0.95)
        bl.ball(mid("thigh_" + s) + Vector((0, -0.05, 0)), (0.19, 0.18, 0.22))
        bl.ball(head("calf_" + s) + Vector((0, -0.03, 0)), (0.14, 0.13, 0.13))
        bl.limb(head("calf_" + s), tail("calf_" + s), 0.14, 0.085, 4)
        bl.ball(head("calf_" + s) + (tail("calf_" + s) - head("calf_" + s)) * 0.3 + Vector((0, 0.08, 0)), (0.13, 0.12, 0.17))
        fh, bh_, bl_ = head("foot_" + s), head("ball_" + s), tail("ball_leaf_" + s)
        dfd = (bl_ - fh).normalized()
        bl.ball(fh + (bl_ - fh) * 0.45 + Vector((0, 0, 0.01)), (0.14, (bl_ - fh).length * 0.62, 0.085), (X, dfd, X.cross(dfd).normalized() * -1))
        for k in range(5):
            tx = lerp(-0.075, 0.075, k / 4) * (1 if s == "l" else -1)
            bl.ball(bl_ + X * tx + Vector((0, 0.05 - 0.03 * abs(k - 2) / 2, 0.025)), (0.03, 0.05, 0.028), stiff=2.5)
    return bl.to_mesh()


def sculpt_head(B):
    hb, ht = B["Head"]
    up = (ht - hb).normalized()
    hfwd = (Vector((0, -1, 0)) - up * Vector((0, -1, 0)).dot(up)).normalized()
    side = up.cross(hfwd)
    hp = lambda a, b, c: hb + side * a + hfwd * b + up * c
    fr = (side, hfwd, up)
    bl = Blobs("head", 0.0105)
    bl.ball(hp(0, -0.02, 0.105), (0.145, 0.165, 0.17), fr)                                 # the cranium, a low sloping forehead
    bl.ball(hp(0, 0.085, 0.03), (0.115, 0.11, 0.085), fr)                                  # the upper face
    bl.ball(hp(0, 0.17, -0.05), (0.105, 0.075, 0.06), fr, 2.5)                             # the lower jaw, thrust out past the upper lip: an underbite
    bl.ball(hp(0, 0.12, 0.0), (0.12, 0.09, 0.06), fr)                                      # the jaw's hinge and the heavy cheeks
    for sx in (-1, 1):
        bl.ball(hp(sx * 0.085, 0.145, 0.15), (0.085, 0.06, 0.045), fr, 3.2)                # the brow ridge, one heavy bar over each eye
        bl.ball(hp(sx * 0.085, 0.115, 0.06), (0.06, 0.05, 0.04), fr)                       # the cheekbone
        bl.ball(hp(sx * 0.06, 0.165, 0.105), (0.05, 0.065, 0.04), fr, 3.5, True)           # the deep eye socket under the brow
        bl.ball(hp(sx * 0.05, 0.215, 0.065), (0.04, 0.045, 0.04), fr)                      # the wings of the nose
    bl.ball(hp(0, 0.2, 0.095), (0.034, 0.05, 0.07), fr, 2.5)                               # the bridge of the nose
    bl.ball(hp(0, 0.235, 0.065), (0.06, 0.07, 0.06), fr, 2.5)                              # the big nose
    bl.ball(hp(0, 0.17, -0.005), (0.075, 0.05, 0.012), fr, 2.0, True)                      # the mouth, a slot
    bl.ball(hp(0, 0.0, 0.0), (0.13, 0.12, 0.1), fr)                                        # the neck into the head
    return bl.to_mesh(), (hp, fr, up, side, hfwd)


# ------------------------------------------------------------------ build
def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=T.SRC)
    arm = bpy.data.objects["Armature"]
    host = bpy.data.objects[T.HOST]
    names0 = [g.name for g in host.vertex_groups]
    sources = [bpy.data.objects[n] for n in T.WEIGHT_SRC]
    ad = arm.animation_data
    for tr in list(ad.nla_tracks):
        if tr.name not in T.KEEP:
            ad.nla_tracks.remove(tr)
    for a in list(bpy.data.actions):
        if a.name not in T.KEEP:
            bpy.data.actions.remove(a)
    bm0 = T.pose_to_new_rest(arm, sources, POSE)
    dl0 = bm0.verts.layers.deform.verify()
    bm0.verts.index_update()
    wts = W.Weights(bm0, dl0)
    bm0.free()
    for n in T.DELETE:
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o is not host:
            bpy.data.objects.remove(o, do_unlink=True)
    host.shape_key_clear()
    ad.action = None
    relax_fingers(0.2)
    T.add_actions(arm)
    gidx = {n: i for i, n in enumerate(names0)}
    B = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in arm.data.bones}

    for n in ("lowerarm_l", "hand_l", "index_01_l", "index_04_leaf_l", "thumb_01_l"):
        print("A2_BONE", n, [round(x, 3) for x in B[n][0]], [round(x, 3) for x in B[n][1]])
    C.layout(TILES, SWATCHES)

    def soft(a, k):
        m = a.reshape(-1, 3).mean(axis=0)
        return np.clip(m + (a - m) * k, 0, 1)
    arr = C.atlas({
        "skin": lambda h, w: soft(C.swatch_cell("troll-skin", h, w, (TEX_AVG,) * 3), 1.4),
        "moss": lambda h, w: C.swatch_cell("moss", h, w, (0.26, 0.29, 0.20)),
        "bone": lambda h, w: C.swatch_cell("bone", h, w, tuple(x * 0.8 for x in ROOT_C)),
    })
    img_atlas = bh.make_image(arr)
    img_cut = T.make_cutout()

    # ---- the sculpted body and head, retopologised
    body = retopo(sculpt_body(B), 1350)
    body.name = "sc_body"
    headob, (hp, hfr, hup, hside, hfwd) = sculpt_head(B)
    headob = retopo(headob, 800)
    headob.name = "sc_head"

    bm = bmesh.new()
    dl = bm.verts.layers.deform.verify()
    cl = bm.faces.layers.int.new("cat")
    uv0 = bm.loops.layers.uv.new("UVMap")
    col = bm.loops.layers.float_color.new("Color")
    soft_verts, rigid, created = [], [], []

    def absorb(ob):
        """Move an object's mesh into the working bmesh; returns (its vertices, its faces)."""
        m = ob.data
        base_v = len(bm.verts)
        vs = [bm.verts.new(ob.matrix_world @ v.co) for v in m.vertices]
        fs = []
        for p in m.polygons:
            try:
                f = bm.faces.new([vs[i] for i in p.vertices])
            except ValueError:
                continue
            f[cl] = CAT_SKIN
            f.smooth = True
            fs.append(f)
        return vs, fs

    bvs, bfs = absorb(body)
    hvs, hfs = absorb(headob)
    soft_verts += bvs
    for v in hvs:                                                       # the head is the Head bone's, softened at the neck by the copied weights
        v[dl].clear()
    soft_verts += hvs
    bpy.data.objects.remove(body, do_unlink=True)
    bpy.data.objects.remove(headob, do_unlink=True)
    bm.normal_update()

    # ---- a surface to lay things on: ray-cast against the sculpt itself
    tmp = bpy.data.meshes.new("surf")
    bm.to_mesh(tmp)
    tob = bpy.data.objects.new("surf", tmp)
    bpy.context.scene.collection.objects.link(tob)
    bvh = BVHTree.FromObject(tob, bpy.context.evaluated_depsgraph_get())

    def hit(origin, direction):
        loc, nrm, idx, dist = bvh.ray_cast(Vector(origin), Vector(direction).normalized())
        return (loc, nrm) if loc is not None else (None, None)

    def torso_axis(t):
        a, b = head("pelvis") if False else B["pelvis"][0], B["neck_01"][0]
        return a.lerp(b, t)

    def arm_axis(s, t):
        a, b = B["upperarm_" + s][0], B["hand_" + s][0]
        return a.lerp(b, t)

    # ---- nodules
    surf_faces = [f for f in bm.faces]
    nods = []
    count = 0
    tries = 0
    while count < 40 and tries < 4000:
        tries += 1
        f = rng.choice(surf_faces)
        c = f.calc_center_median()
        n = f.normal
        if c.z > B["Head"][0].z - 0.02:                 # none on the face
            continue
        if n.y < -0.5 and abs(c.x) < 0.12 and 1.0 < c.z < 1.3:
            continue                                      # the belly's middle stays bare
        R = rng.uniform(0.025, 0.05)
        v, ff = K.dome(bm, cl, CAT_SKIN, c, n, R, R * rng.uniform(0.5, 0.75), seg=5, elong=rng.uniform(1.0, 1.25), rot=rng.uniform(0, 3))
        nods.append((v, c))
        count += 1
    for v, c in nods:
        rigid.append((v, ("at", c)))

    # ---- roots: round the chest and back, and spiralling the arms, laid on the surface
    root_verts = []
    for k in range(4):
        pts = []
        a0 = rng.uniform(0, 2 * math.pi)
        turns = rng.uniform(0.35, 0.8) * (1 if k % 2 else -1)
        t0, t1 = rng.uniform(0.2, 0.5), rng.uniform(0.85, 1.0)
        for i in range(16):
            f = i / 15
            t = lerp(t0, t1, f)
            ang = a0 + turns * 2 * math.pi * f
            ax = torso_axis(t)
            rd = Vector((math.cos(ang), math.sin(ang), 0))
            loc, nrm = hit(ax + rd * 0.9, -rd)
            if loc is not None:
                pts.append(loc + nrm * 0.012)
        if len(pts) > 4:
            rt = K.Tube(bm, cl, CAT_BONE, pts, [0.0075 - 0.003 * (i / len(pts)) for i in range(len(pts))], sides=3)
            root_verts += rt.verts
    for s in ("l", "r"):
        for k in range(2):
            pts = []
            a0 = rng.uniform(0, 2 * math.pi)
            for i in range(12):
                f = i / 11
                ax = arm_axis(s, lerp(0.08, 0.9, f))
                ang = a0 + (2.6 + k) * f * (1 if k % 2 else -1)
                rd = Vector((0, math.cos(ang), math.sin(ang)))
                loc, nrm = hit(ax + rd * 0.6, -rd)
                if loc is not None:
                    pts.append(loc + nrm * 0.01)
            if len(pts) > 4:
                rt = K.Tube(bm, cl, CAT_BONE, pts, [0.008 - 0.003 * (i / len(pts)) for i in range(len(pts))], sides=3)
                root_verts += rt.verts
    for v in root_verts:
        wts.apply(v, dl)

    # ---- the brooch and the dagger, on the chest and at the waist
    loc, nrm = hit(Vector((0, -2.0, B["spine_03"][0].z - 0.05)), Vector((0, 1, 0)))
    brooch = []
    if loc is not None:
        nu = nrm.cross(X).normalized()
        nv = nrm.cross(nu).normalized()
        ring = [loc + nrm * 0.02 + (nu * math.cos(2 * math.pi * k / 12) + nv * math.sin(2 * math.pi * k / 12)) * 0.05 for k in range(13)]
        bt = K.Tube(bm, cl, CAT_SW, ring, [0.011] * 13, sides=6)
        brooch = bt.verts
        rigid.append((brooch, ("at", loc)))
    loc2, nrm2 = hit(Vector((-1.0, -1.0, B["spine_01"][0].z + 0.02)), Vector((0.6, 0.8, 0)))
    dag = []
    if loc2 is not None:
        dd = (nrm2 * -0.5 + Vector((0, 0, -0.35)) + Vector((-1, 0, 0)) * 0.2).normalized()
        dv, _ = K.lathe(bm, cl, CAT_SW, loc2, -dd, X, [(-0.04, 0.011, 0.014), (0.0, 0.014, 0.01), (0.0, 0.05, 0.011), (0.01, 0.05, 0.011), (0.011, 0.017, 0.006), (0.13, 0.014, 0.005), (0.17, 0.0, 0.0)], sides=4)
        dag = dv
        rigid.append((dv, ("at", loc2)))

    # ---- fingers and eyes, ears
    for s in ("l", "r"):
        for fn in ("index", "middle", "ring", "pinky", "thumb"):
            pts = [B[f"{fn}_01_{s}"][0], B[f"{fn}_02_{s}"][0], B[f"{fn}_03_{s}"][0], B[f"{fn}_04_leaf_{s}"][0], B[f"{fn}_04_leaf_{s}"][1]]
            r0 = 0.05 if fn != "thumb" else 0.058
            ft = K.Tube(bm, cl, CAT_SKIN, pts, [r0, r0 * 0.95, r0 * 0.86, r0 * 0.76, r0 * 0.45], sides=5, caps=(False, True), up=Z)
            soft_verts += ft.verts
    head_parts = []
    eye_verts = set()
    tusk_verts = []
    for sx in (-1, 1):
        v, _ = K.ellipsoid(bm, cl, CAT_SW, hp(sx * 0.06, 0.142, 0.108), (0.022, 0.018, 0.02), frame=hfr, seg=6, rings=3)      # the eye, set deep in its socket
        eye_verts.update(v)
        head_parts += v
        v, _ = K.ellipsoid(bm, cl, CAT_SKIN, hp(sx * 0.063, 0.165, 0.128), (0.05, 0.03, 0.018), frame=hfr, seg=6, rings=3)    # the heavy lid over it
        head_parts += v
        ev, _ = K.lathe(bm, cl, CAT_SKIN, hp(sx * 0.14, 0.0, 0.1), hside * sx * 0.8 + hup * 0.75, hfwd, [(0, 0.045, 0.028), (0.07, 0.03, 0.017), (0.15, 0.0, 0.0)], sides=5)
        head_parts += ev                                                                                                     # the ear, long and pointed
        tv, _ = K.lathe(bm, cl, CAT_BONE, hp(sx * 0.078, 0.215, -0.085), hup * 1.0 + hfwd * 0.1 + hside * sx * 0.32, hside, [(-0.03, 0.03, 0.03), (0.06, 0.024, 0.024), (0.19, 0.0, 0.0)], sides=6)
        tusk_verts += tv
    head_parts += tusk_verts
    rigid.append((head_parts, "Head"))

    # ---- moss tufts and the sapling
    tufts = []                                                   # (the moss tufts are laid after the patches are known, below)
    sp = B["upperarm_r"][0] + Vector((0.0, 0.03, 0.17))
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
    rigid.append(([v for _, vs in sap for v in vs], "clavicle_r"))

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
    waist_z = B["pelvis"][0].z + 0.1
    head_c = B["Head"][0]

    def moss_amount(p, n):
        if p.z < waist_z:
            return 0.0
        sh = clamp((p.z - waist_z) / 0.35)
        top = clamp(n.z * 1.3 + 0.1)
        back = clamp(n.y * 1.5 + 0.2)
        arm = 1.0 if abs(p.x) > 0.22 else 0.0
        a = sh * max(top, back) * (0.65 + 0.35 * arm) * (0.7 if arm else 1.0)
        if (p - head_c).length < 0.3:                     # the head: patches on the crown and the back of the skull, never over the face
            a = clamp(n.z * 1.1 + n.y * 0.8 - 0.2) * 0.9 if n.y > -0.35 else 0.0
        return clamp((a - 0.32) * 1.6 + (bh.vnoise3(p, 0.16) - 0.5) * 2.0 + (bh.vnoise3(p, 0.07) - 0.5) * 0.8)

    for f in bm.faces:
        if f[cl] == CAT_SKIN:
            m = sum(moss_amount(l.vert.co, l.vert.normal) for l in f.loops) / len(f.loops)
            if m > 0.5:
                f[cl] = CAT_MOSS
    # moss with hair: cutout tufts along the edge of every patch and a few through it, hanging down off the surface
    moss_faces = set(f for f in bm.faces if f[cl] == CAT_MOSS)
    n_tuft = 0
    for f in list(moss_faces):
        edge = any(g not in moss_faces and g[cl] == CAT_SKIN for e in f.edges for g in e.link_faces if g is not f)
        if rng.random() > (0.8 if edge else 0.16) or n_tuft >= 170:
            continue
        c, n = f.calc_center_median(), f.normal
        ln = rng.uniform(0.11, 0.2) if edge else rng.uniform(0.07, 0.12)
        fc = W.tuft(bm, uv0, dl, cl, c, n, Vector((rng.uniform(-0.2, 0.2), 0.15, -1)), ln, rng.uniform(0.07, 0.12), bend=0.55, lift=0.012, created=created, cell=rng.randrange(0, 7))
        tufts.append(fc)
        n_tuft += 1
    for root, vs in created:
        for v in vs:
            wts.apply(v, dl, root)
    print("A2_TUFTS", n_tuft, "moss faces", len(moss_faces))
    for f in bm.faces:
        cat = f[cl]
        if cat == CAT_SKIN:
            BB.assign_uv_cell(f, uv0, "skin", 0.7)
        elif cat == CAT_MOSS:
            BB.assign_uv_cell(f, uv0, "moss", 0.7)
        elif cat == CAT_BONE:
            W.assign_uv(f, uv0, "bone", 0.4)
    sw_of = {}
    for v in brooch:
        sw_of[v] = 1
    for v in dag:
        sw_of[v] = 2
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
                n, p = v.normal, v.co
                if cat == CAT_MOSS:
                    t = rng.uniform(0.93, 1.07)
                    l[col] = (t, t, t, 1.0)
                else:
                    patch = clamp((bh.vnoise3(p, 0.33) - 0.25) * 2.2)
                    hollow = clamp(0.45 - 0.55 * n.z)                       # olive in the hollows and undersides, ochre on top
                    c = tuple(lerp(WARM[i], HOLLOW[i], clamp(0.1 + 0.55 * hollow + 0.25 * (1 - patch))) * LOOK_K * (0.8 + 0.2 * clamp(0.5 + 0.6 * n.z)) for i in range(3))
                    l[col] = (*W.vcol(c, TEX_AVG), 1.0)
            elif cat == CAT_BONE:
                t = rng.uniform(0.82, 1.0)
                l[col] = (t, t, t, 1.0)
            else:
                l[col] = (0.02, 0.02, 0.02, 1.0) if v in eye_verts else (1.0, 1.0, 1.0, 1.0)
    for fc in tufts:
        c = tuple(x * 1.0 * rng.uniform(0.85, 1.1) for x in MOSS)
        for k, l in enumerate(fc.loops):
            tone = 1.0 if k < 2 else 0.8
            l[col] = (*W.vcol(tuple(x * tone for x in c), 0.80), 1.0)
        fc.material_index = 1
    for f, vs in sap:
        for l in f.loops:
            l[col] = (*W.vcol((0.45, 0.4, 0.33), 0.80), 1.0)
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
    mat, mat2 = T.build_mats(img_atlas, img_cut)
    mesh.materials.append(mat)
    mesh.materials.append(mat2)
    bm.to_mesh(mesh)
    bm.free()
    bpy.data.objects.remove(tob, do_unlink=True)
    if "custom_normal" in mesh.attributes:
        mesh.attributes.remove(mesh.attributes["custom_normal"])
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    print("BARROW_TROLL_A_TRIANGLES", tris)
    host.name = "barrow_troll_a"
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
    print("BARROW_TROLL_A_BYTES", os.path.getsize(out))
    print("BARROW_TROLL_A_OUT", out)


if __name__ == "__main__":
    main()
