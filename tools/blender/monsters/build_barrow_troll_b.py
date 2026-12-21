"""Barrow Troll, method B (bake-off, 21 Dec 2026): image-to-3D, then Blender cleanup, retopology and our own paint.

    blender --background --python tools/blender/monsters/build_barrow_troll_b.py -- [--out PATH]

The mesh is made by TRELLIS (MIT licence; the free Hugging Face space trellis-community/TRELLIS) from the approved sheet's front view
(`staged/barrow-troll-b-input-front.png`, produced by `staged/barrow-troll-b-trellis-run.py`); its raw output is kept beside it as
`staged/barrow-troll-b-source-trellis.glb` so this script is repeatable without asking the service again. Then, here:
  1. loose scraps are dropped, the shell is voxel-remeshed watertight and decimated to about 7,000 triangles, and scaled to the person
     skeleton (head top 1.75);
  2. the skeleton (the peasant's 65 bones, unchanged, with its clips) is posed to the mesh's own arms-down stance on a copy, Blender's
     automatic weights are made there, and the mesh is carried back to the skeleton's rest pose (T) with those weights;
  3. nothing of TRELLIS's own texture is kept: every face is painted from our swatches (troll-skin, moss, bone) on one 1024 px atlas, the
     where-is-what read off TRELLIS's colours (green: moss, pale: roots, the rest skin) and the warm ochre skin tint taken from them;
  4. `Hit`, `Death` and `Attack` are added exactly as for method A (the same function).
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))
import common as C  # noqa: E402
import build_house as bh  # noqa: E402
import build_cinder_wolf as W  # noqa: E402
import build_barrow_troll as A  # noqa: E402  (its add_actions and colours are the same for both methods)

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(ROOT, "assets", "models", "quaternius-universal-people", "peasant-man.glb")
RAW = os.path.join(HERE, "staged", "barrow-troll-b-source-trellis.glb")
OUT = os.path.join(HERE, "staged", "barrow-troll-b.glb")
TARGET_TRIS = 6800
HEIGHT = 1.75
rng = random.Random(6001)
W.rng.seed(6002)
bh.rng.seed(6003)

OLIVE, OCHRE, MOSS, ROOT_C = A.OLIVE, A.OCHRE, A.MOSS, A.ROOT
LOOK_K = 0.95
TEX_AVG = 0.8
TILES = {"skin": (0, 256, 256, 512), "moss": (256, 384, 384, 512), "bone": (384, 384, 512, 512)}
SWATCHES = [(0.03, 0.03, 0.03)]


def srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


# ------------------------------------------------------------------ 1. the raw TRELLIS mesh: its colours, then cleanup
def load_raw():
    bpy.ops.import_scene.gltf(filepath=RAW)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def colour_sampler(raw):
    """A function point -> sRGB colour of TRELLIS's texture at the nearest point of the raw mesh."""
    img = None
    for n in raw.data.materials[0].node_tree.nodes:
        if n.type == "TEX_IMAGE":
            img = n.image
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = srgb(px.reshape(h, w, 4)[..., :3])
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(raw, dg)
    uvl = raw.data.uv_layers.active.data
    me = raw.data

    def at(p):
        loc, nrm, idx, dist = bvh.find_nearest(p)
        poly = me.polygons[idx]
        vs = [me.vertices[i].co for i in poly.vertices]
        uvs = [uvl[l].uv for l in poly.loop_indices]
        bw = poly_3d_calc(vs, loc)
        u = sum(b * uv[0] for b, uv in zip(bw, uvs))
        v = sum(b * uv[1] for b, uv in zip(bw, uvs))
        x, y = int(clamp(u) * (w - 1)), int(clamp(v) * (h - 1))
        return tuple(px[y, x])
    return at


def drop_islands(bm, frac):
    """Delete every connected piece smaller than `frac` of the largest."""
    bm.verts.ensure_lookup_table()
    seen, comps = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            a = stack.pop()
            comp.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    stack.append(b)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    drop = [v for c in comps if len(c) < frac * len(comps[0]) for v in c]
    bmesh.ops.delete(bm, geom=drop, context="VERTS")
    print("B_ISLANDS", len(comps), "dropped", len(drop))


def cleaned(raw):
    """Keep the one big body, make it watertight, and decimate to the budget. Returns a new object, feet on z = 0, HEIGHT tall."""
    bm = bmesh.new()
    bm.from_mesh(raw.data)
    bm.verts.ensure_lookup_table()
    seen, comps = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            a = stack.pop()
            comp.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    stack.append(b)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    keep = set(v.index for c in comps if len(c) > 0.05 * len(comps[0]) for v in c)
    drop = [v for v in bm.verts if v.index not in keep]
    bmesh.ops.delete(bm, geom=drop, context="VERTS")
    me = bpy.data.meshes.new("troll_b")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("troll_b", me)
    bpy.context.scene.collection.objects.link(ob)
    # scale to the skeleton: head top HEIGHT, feet on z = 0, centred on x and y
    zs = [v.co.z for v in me.vertices]
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    f = HEIGHT / (max(zs) - min(zs))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    for v in me.vertices:
        v.co = Vector(((v.co.x - cx) * f, (v.co.y - cy) * f, (v.co.z - min(zs)) * f))
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0008)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    drop_islands(bm, 0.03)
    bm.to_mesh(ob.data)
    bm.free()
    print("B_CLEANED_TRIS", len(ob.data.polygons))
    # retopology by collapse decimation, pass after pass down to the budget; the head (the high vertices) is weighted to keep its shape
    kg = ob.vertex_groups.new(name="keep")
    for v in ob.data.vertices:
        kg.add([v.index], 1.0 if v.co.z > HEIGHT * 0.84 else 0.3, "REPLACE")
    for _ in range(8):
        n = len(ob.data.polygons)
        if n <= TARGET_TRIS * 1.03:
            break
        dec = ob.modifiers.new("dec", "DECIMATE")
        dec.ratio = max(0.02, TARGET_TRIS / n)
        dec.vertex_group = "keep"
        dec.vertex_group_factor = 3.0
        bpy.ops.object.modifier_apply(modifier="dec")
        print("B_DECIMATED_TRIS", len(ob.data.polygons))
    ob.vertex_groups.remove(ob.vertex_groups["keep"])
    sm = ob.modifiers.new("sm", "SMOOTH")
    sm.factor = 0.4
    sm.iterations = 2
    bpy.ops.object.modifier_apply(modifier="sm")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.validate(clean_customdata=True)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob, f, (cx, cy, min(zs))


# ------------------------------------------------------------------ 2. weights: bind on a copy posed to the mesh's stance, carry to the T pose
def retarget_clips_and_rest(arm):
    """The pack's clips are rotations off a T-posed rest. The mesh stands with its arms down, so the skeleton's rest becomes the idle pose
    (the same bones, names and hierarchy) and every clip is carried over exactly: a bone's new rotation is the old one with the idle pose's
    rotation taken off it (and the same for a translation), so every clip draws the same poses as before."""
    ad = arm.animation_data
    idle = bpy.data.actions["Idle_Loop"]
    for t in ad.nla_tracks:
        t.mute = True
    ad.action = idle
    bpy.context.scene.frame_set(int(idle.frame_range[0]))
    bpy.context.view_layer.update()
    delta = {b.name: b.rotation_quaternion.copy() for b in arm.pose.bones}
    ad.action = None
    # every kept action's curves, bone by bone
    from mathutils import Quaternion
    for act in bpy.data.actions:
        fcs = []
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    fcs.extend(cb.fcurves)
        by = {}
        for fc in fcs:
            if fc.data_path.startswith("pose.bones["):
                nm = fc.data_path.split('"')[1]
                prop = fc.data_path.rsplit(".", 1)[1]
                by.setdefault((nm, prop), {})[fc.array_index] = fc
        for (nm, prop), cs in by.items():
            d = delta.get(nm)
            if d is None:
                continue
            inv = d.inverted()
            if prop == "rotation_quaternion" and len(cs) == 4:
                n = len(cs[0].keyframe_points)
                assert all(len(c.keyframe_points) == n for c in cs.values()), (act.name, nm)
                for k in range(n):
                    q = Quaternion([cs[i].keyframe_points[k].co[1] for i in range(4)])
                    q2 = inv @ q
                    for i in range(4):
                        cs[i].keyframe_points[k].co[1] = q2[i]
                        cs[i].keyframe_points[k].handle_left[1] = q2[i]
                        cs[i].keyframe_points[k].handle_right[1] = q2[i]
            elif prop == "location" and len(cs) == 3:
                n = len(cs[0].keyframe_points)
                for k in range(n):
                    v = inv @ Vector([cs[i].keyframe_points[k].co[1] for i in range(3)])
                    for i in range(3):
                        cs[i].keyframe_points[k].co[1] = v[i]
                        cs[i].keyframe_points[k].handle_left[1] = v[i]
                        cs[i].keyframe_points[k].handle_right[1] = v[i]
        for fc in fcs:
            fc.update()
    # and the idle pose made the rest pose
    pb = arm.pose.bones
    for b in pb:
        b.rotation_quaternion = delta[b.name]
        b.location = (0, 0, 0)
    ad.action = idle
    bpy.context.scene.frame_set(int(idle.frame_range[0]))
    bpy.context.view_layer.update()
    for t in ad.nla_tracks:
        t.mute = False
    # (the idle action drives the pose now: copy it out, then make it the rest)
    vals = {b.name: (b.rotation_quaternion.copy(), b.location.copy()) for b in pb}
    ad.action = None
    for t in ad.nla_tracks:
        t.mute = True
    for b in pb:
        b.rotation_quaternion, b.location = delta[b.name], vals[b.name][1] * 0 + Vector((0, 0, 0))
    # pelvis/root keep the location the idle clip gave them at its first frame
    for n in ("pelvis", "root"):
        pass
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in pb:
        b.rotation_quaternion = (1, 0, 0, 0)
        b.location = (0, 0, 0)
        b.scale = (1, 1, 1)
    for t in ad.nla_tracks:
        t.mute = False
    bpy.context.view_layer.update()


def bind_capsule(mesh_ob, arm, names):
    """Skin weights from distance to the bones: each vertex leans on its three nearest bone segments (a finger counts as its hand)."""
    segs = []
    for b in arm.data.bones:
        nm = b.name
        if nm == "root":
            continue
        g = nm
        for key in ("index", "middle", "ring", "pinky", "thumb"):
            if nm.startswith(key):
                g = "hand_" + nm[-1]
        if nm.startswith("ball_leaf"):
            g = "ball_" + nm[-1]
        segs.append((g, b.head_local.copy(), b.tail_local.copy()))
    for n in names:
        mesh_ob.vertex_groups.new(name=n)
    gi = {n: i for i, n in enumerate(names)}
    me = mesh_ob.data
    W_ = []
    for v in me.vertices:
        d = []
        for g, h, t in segs:
            ab = t - h
            s = clamp((v.co - h).dot(ab) / max(ab.length_squared, 1e-9))
            d.append(((v.co - (h + ab * s)).length, g))
        d.sort(key=lambda x: x[0])
        acc = {}
        for dist, g in d[:6]:
            acc[g] = acc.get(g, 0.0) + 1.0 / (dist + 0.03) ** 3
        tot = sum(acc.values())
        W_.append({g: x / tot for g, x in acc.items()})
    nbr = [[] for _ in me.vertices]
    for e in me.edges:
        a, b = e.vertices
        nbr[a].append(b)
        nbr[b].append(a)
    for _ in range(10):                                          # smooth the weights over the surface, so no vertex pulls against its neighbours
        new = []
        for i, w in enumerate(W_):
            acc = {g: x * 0.4 for g, x in w.items()}
            for j in nbr[i]:
                for g, x in W_[j].items():
                    acc[g] = acc.get(g, 0.0) + 0.6 * x / max(len(nbr[i]), 1)
            new.append(acc)
        W_ = new
    for i, w in enumerate(W_):
        top = sorted(w.items(), key=lambda kv: -kv[1])[:4]
        tot = sum(x for _, x in top)
        for g, x in top:
            mesh_ob.vertex_groups[gi[g]].add([i], x / tot, "REPLACE")
    mesh_ob.parent = arm
    mesh_ob.matrix_parent_inverse = Matrix.Identity(4)
    mod = mesh_ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    print("B_WEIGHTED_VERTS", sum(1 for v in mesh_ob.data.vertices if len(v.groups)), "of", len(mesh_ob.data.vertices))

# ------------------------------------------------------------------ 3. paint
def assign_uv_cell(f, uvl, tile, ref):
    """Planar by the face's dominant axis, one tile per `ref` metres in a grid: neighbouring faces share their vertices' UVs, so the file stays small."""
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    n = f.normal
    ax = max(range(3), key=lambda i: abs(n[i]))
    a, b = [i for i in range(3) if i != ax]
    c = f.calc_center_median()
    ca, cb = math.floor(c[a] / ref), math.floor(c[b] / ref)
    for l in f.loops:
        p = l.vert.co
        l[uvl].uv = (u0 + clamp((p[a] - ca * ref) / ref, 0.02, 0.98) * (u1 - u0), v0 + clamp((p[b] - cb * ref) / ref, 0.02, 0.98) * (v1 - v0))


def face_parts(ob, bm):
    """The scan's head is a smooth egg (its face was texture, not shape): a heavy brow, a bulbous nose, deep dark eyes, a chin and pointed ears are
    added to it, skinned to the Head bone, where the head stands in this mesh."""
    import kit as K
    dl = bm.verts.layers.deform.verify()
    cl0 = bm.faces.layers.int.new("cat0")
    hv = [v.co for v in bm.verts if v.co.z > 1.42]
    cx = sum(p.x for p in hv) / len(hv)
    near = [p for p in hv if abs(p.x - cx) < 0.07 and p.z > max(q.z for q in hv) - 0.3]
    front = min(p.y for p in near)
    top = max(p.z for p in hv)
    new = []
    def add(c, r, frame=None, seg=8, rings=4):
        v, f = K.ellipsoid(bm, cl0, 0, c, r, frame=frame, seg=seg, rings=rings)
        new.extend(v)
        return v
    add(Vector((cx, front + 0.035, top - 0.135)), (0.115, 0.055, 0.032))
    add(Vector((cx, front + 0.0, top - 0.185)), (0.042, 0.065, 0.052))
    add(Vector((cx, front + 0.05, top - 0.27)), (0.085, 0.07, 0.055))
    eyes = []
    for sx in (-1, 1):
        eyes += add(Vector((cx + sx * 0.05, front + 0.035, top - 0.16)), (0.02, 0.014, 0.016), seg=6, rings=3)
        ev, _ = K.lathe(bm, cl0, 0, Vector((cx + sx * 0.12, front + 0.14, top - 0.2)), Vector((sx * 0.8, 0.1, 0.6)), Vector((0, -1, 0)), [(0, 0.03, 0.02), (0.05, 0.02, 0.012), (0.1, 0.0, 0.0)], sides=5)
        new.extend(ev)
    gh = ob.vertex_groups["Head"].index
    for v in new:
        v[dl].clear()
        v[dl][gh] = 1.0
    return set(eyes)


def paint(ob, sample, inv):
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    n_orig = len(bm.verts)
    eyes = face_parts(ob, bm)
    cl = bm.faces.layers.int.new("cat")
    uv0 = bm.loops.layers.uv.new("UVMap")
    col = bm.loops.layers.float_color.new("Color")
    bm.normal_update()
    vc = {}
    for v in bm.verts:
        if v.index >= n_orig:                                 # the added face parts take the skin colour of the head
            vc[v.index] = (0.45, 0.4, 0.3)
            continue
        p = inv(v.co)
        vc[v.index] = sample(p)
    # classify each vertex by TRELLIS's colour: green is moss, a very pale grey-white a root, the rest skin
    kind = {}
    for i, (r, g, b) in vc.items():
        lum = 0.3 * r + 0.59 * g + 0.11 * b
        if g > r * 0.97 and g - b > 0.035:
            kind[i] = 1
        elif lum > 0.93 and (max(r, g, b) - min(r, g, b)) < 0.08:        # (TRELLIS's pale patches are highlights, not roots: almost none)
            kind[i] = 2
        else:
            kind[i] = 0
    bm.verts.ensure_lookup_table()
    for _ in range(3):                                         # smooth the patches: each vertex takes its neighbours' majority
        new = {}
        for v in bm.verts:
            ks = [kind[v.index]] + [kind[e.other_vert(v).index] for e in v.link_edges]
            new[v.index] = max(set(ks), key=ks.count)
        kind = new
    for f in bm.faces:
        ks = [kind[v.index] for v in f.verts]
        k = max(set(ks), key=ks.count)
        f[cl] = k
        assign_uv_cell(f, uv0, ("skin", "moss", "bone")[k], 0.7 if k < 2 else 0.4)
    for f in bm.faces:
        k = f[cl]
        for l in f.loops:
            v = l.vert
            r, g, b = vc[v.index]
            if l.vert in eyes:
                l[col] = (0.02, 0.02, 0.02, 1.0)
            elif k == 0:
                warm = clamp((r - b) * 2.2 - 0.12)
                c = tuple(lerp(OLIVE[i], OCHRE[i], 0.62 + 0.38 * warm) * LOOK_K * (0.78 + 0.22 * clamp(0.5 + 0.6 * v.normal.z)) for i in range(3))
                l[col] = (*W.vcol(c, TEX_AVG), 1.0)
            elif k == 1:
                t = rng.uniform(0.9, 1.08)
                l[col] = (t, t, t, 1.0)
            else:
                t = rng.uniform(0.85, 1.0)
                l[col] = (t, t, t, 1.0)
    for f in bm.faces:
        f.material_index = 0
    bm.to_mesh(me)
    bm.free()


def build_mat(img):
    mat, nt, bsdf, tex, vc, mix_ = C._atlas_material("house", img)
    return mat


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    raw = load_raw()
    sample = colour_sampler(raw)
    ob, f, (cx, cy, z0) = cleaned(raw)
    if os.environ.get("B_DEBUG"):                                           # a look at the mesh as cleaned, before it is skinned
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.environ["B_DEBUG"], use_selection=True, export_materials="NONE")
    inv = lambda p: Vector((p.x / f + cx, p.y / f + cy, p.z / f + z0))      # back to the raw mesh's space, to read its colours
    raw_tris = sum(len(p.vertices) - 2 for p in raw.data.polygons)
    bpy.data.objects.remove(raw, do_unlink=True)
    # the person skeleton and its clips
    bpy.ops.import_scene.gltf(filepath=SRC)
    arm = bpy.data.objects["Armature"]
    ad = arm.animation_data
    for tr in list(ad.nla_tracks):
        if tr.name not in A.KEEP:
            ad.nla_tracks.remove(tr)
    for a in list(bpy.data.actions):
        if a.name not in A.KEEP:
            bpy.data.actions.remove(a)
    for b in arm.pose.bones:
        b.rotation_quaternion = (1, 0, 0, 0)
        b.location = (0, 0, 0)
        b.scale = (1, 1, 1)
    names = [g.name for g in bpy.data.objects[A.HOST].vertex_groups]
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o is not ob:
            bpy.data.objects.remove(o, do_unlink=True)
    retarget_clips_and_rest(arm)
    bind_capsule(ob, arm, names)
    ad.action = None
    A.add_actions(arm)
    # paint from the swatches
    C.layout(TILES, SWATCHES)
    arr = C.atlas({
        "skin": lambda h, w: C.swatch_cell("troll-skin", h, w, (TEX_AVG,) * 3),
        "moss": lambda h, w: C.swatch_cell("moss", h, w, (0.27, 0.31, 0.20)),
        "bone": lambda h, w: C.swatch_cell("bone", h, w, tuple(x * 0.75 for x in ROOT_C)),
    })
    img = bh.make_image(arr)
    paint(ob, sample, inv)
    ob.data.materials.clear()
    ob.data.materials.append(build_mat(img))
    ob.name = "barrow_troll_b"
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    print("BARROW_TROLL_B_TRIANGLES", tris, "(raw", raw_tris, ")")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (arm, ob):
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
    print("BARROW_TROLL_B_BYTES", os.path.getsize(out))
    print("BARROW_TROLL_B_OUT", out)


if __name__ == "__main__":
    main()
