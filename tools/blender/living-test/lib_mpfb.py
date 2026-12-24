"""MPFB (MakeHuman for Blender) helpers for method 1: a parametric base body, a rig, a pose, helpers hidden. MPFB code GPL-3.0, its bundled
MakeHuman system assets CC0. Run inside Blender with the MPFB 2 extension enabled (the helper enables it)."""
import math
import bpy, addon_utils
from mathutils import Vector, Euler


def enable():
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=False, persistent=False)


def create(macros, targets, rig="game_engine"):
    """macros: dict gender/age/muscle/weight/proportions/height 0..1; targets: {stem: weight} (negative weight = the decr target of the stem named without incr/decr is not used: give full stems)."""
    enable()
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService
    md = TargetService.get_default_macro_info_dict()
    for k, v in macros.items():
        md[k] = v
    bm = HumanService.create_human(mask_helpers=False, scale=0.1, macro_detail_dict=md)
    for stem, w in targets.items():
        p = TargetService.target_full_path(stem)
        if p:
            TargetService.load_target(bm, p, weight=w)
        else:
            print("MISSING TARGET", stem)
    # bake the shape keys into the mesh, then rig the final shape
    bpy.context.view_layer.objects.active = bm
    bm.select_set(True)
    bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    r = HumanService.add_builtin_rig(bm, rig) if rig else None
    return bm, r


def pose(rig, rots):
    """rots: {bone: (rx, ry, rz) degrees, local euler}."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    for name, e in rots.items():
        pb = rig.pose.bones.get(name)
        if pb:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler([math.radians(a) for a in e], "XYZ")
    bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode="OBJECT")


def bake_pose(bm, rig):
    """Apply the armature modifier (mesh keeps the pose) and make the pose the rig's rest pose."""
    bpy.context.view_layer.objects.active = bm
    for m in list(bm.modifiers):
        if m.type == "ARMATURE":
            bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.armature_apply()
    bpy.ops.object.mode_set(mode="OBJECT")
    # re-attach the armature modifier so the model stays rigged
    md = bm.modifiers.new("Armature", "ARMATURE"); md.object = rig


def strip_helpers(bm):
    """Delete the helper geometry (everything not in the 'body' vertex group)."""
    import bmesh
    g = bm.vertex_groups.get("body")
    me = bm.data
    bmm = bmesh.new(); bmm.from_mesh(me)
    dl = bmm.verts.layers.deform.active
    kill = [v for v in bmm.verts if not (dl and g.index in v[dl] and v[dl][g.index] > 0.5)]
    bmesh.ops.delete(bmm, geom=kill, context="VERTS")
    bmm.to_mesh(me); bmm.free()


def aim(rig, bone, target):
    """Rotate a pose bone (in armature space) so its head->tail points along target (a Vector); call parents first."""
    from mathutils import Matrix
    pb = rig.pose.bones[bone]
    bpy.context.view_layer.update()
    m = pb.matrix.copy()
    cur = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
    R = cur.rotation_difference(Vector(target).normalized())
    m3 = R.to_matrix() @ m.to_3x3()
    pb.matrix = Matrix.Translation(m.translation) @ m3.to_4x4()
    bpy.context.view_layer.update()


def aim_pose(rig, dirs):
    """dirs: ordered list of (bone, (x,y,z) direction) applied in order (parents first). Blender -Y is forward."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    for b, d in dirs:
        aim(rig, b, d)
    bpy.ops.object.mode_set(mode="OBJECT")


def radial(bm, rig, bone_factors):
    """Thicken (or thin) the body in the rest pose: every vertex is pushed away from (or towards) each bone's axis by that bone's weight times
    its factor. bone_factors: {bone: (f_xy_around_axis)}. Run before posing."""
    import numpy as np
    me = bm.data
    co = np.array([v.co[:] for v in me.vertices])
    new = co.copy()
    gi = {g.name: g.index for g in bm.vertex_groups}
    wsum = np.zeros(len(co)); acc = np.zeros_like(co)
    for bone, f in bone_factors.items():
        if bone not in gi: continue
        b = rig.data.bones[bone]
        a = np.array(b.head_local[:]); t = np.array(b.tail_local[:]); ax = t - a; L = np.linalg.norm(ax); ax /= L
        w = np.zeros(len(co))
        for i, v in enumerate(me.vertices):
            for g in v.groups:
                if g.group == gi[bone]: w[i] = g.weight
        rel = co - a; along = rel @ ax; foot = a + np.outer(along, ax); radial_v = co - foot
        acc += w[:, None] * (radial_v * (f - 1.0)); wsum += w
    new = co + acc
    for v, p in zip(me.vertices, new): v.co = p.tolist()
    me.update()
