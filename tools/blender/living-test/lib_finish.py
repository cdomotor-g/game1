"""Shared finishing steps for the living-being method test: decimate, UV, bake vertex colours to one 1024 atlas, pull to a palette, export GLB.
Imported by the per-method scripts (they put this folder on sys.path)."""
import math, os
import bpy, bmesh
import numpy as np
from mathutils import Vector


def tri_count(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    me = obj.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    obj.evaluated_get(dg).to_mesh_clear()
    return n


def select_only(obj):
    for o in bpy.context.scene.objects: o.select_set(False)
    obj.select_set(True); bpy.context.view_layer.objects.active = obj


def decimate_to(obj, tris):
    select_only(obj)
    n = tri_count(obj)
    if n > tris:
        md = obj.modifiers.new("dec", "DECIMATE"); md.ratio = tris / n
        bpy.ops.object.modifier_apply(modifier=md.name)
    return tri_count(obj)


def uv_smart(obj, margin=0.004):
    select_only(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake_vcol_atlas(obj, path_png, size=1024, vcol_name=None):
    """Bake the active vertex colours to a size x size image on the object's active UV map (emission bake: colour exactly as stored)."""
    me = obj.data
    ca = me.color_attributes.get(vcol_name) if vcol_name else (me.color_attributes.active_color or me.color_attributes[0])
    img = bpy.data.images.new("atlas", size, size, alpha=False)
    img.filepath_raw = path_png; img.file_format = "PNG"
    mat = bpy.data.materials.new("bake_mat"); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = ca.name
    em = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img; nt.nodes.active = tex
    nt.links.new(vc.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    me.materials.clear(); me.materials.append(mat)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 1
    sc.cycles.bake_type = "EMIT"
    select_only(obj)
    bpy.ops.object.bake(type="EMIT", margin=6, use_clear=True)
    img.save()
    return img


def palette_pull(atlas_png, sheet_png, box):
    """Pull an atlas towards the sheet's colours (per-channel mean/std transfer) with the system Python (Blender's has no Pillow)."""
    import subprocess
    r = subprocess.run(["python", "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "pal_pull.py"), atlas_png, sheet_png, ",".join(map(str, box))],
                       capture_output=True, text=True)
    print("PALPULL", r.stdout.strip(), r.stderr.strip()[-300:])


def atlas_material(obj, img_path, rough=0.9):
    me = obj.data; me.materials.clear()
    mat = bpy.data.materials.new("atlas"); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(img_path)
    tex.image.colorspace_settings.name = "sRGB"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    try: bsdf.inputs["Specular IOR Level"].default_value = 0.1
    except KeyError: pass
    me.materials.append(mat)
    # drop the bake colour attributes so the export carries only the atlas
    for ca in list(me.color_attributes): me.color_attributes.remove(ca)


def export_glb(path, objs=None, jpeg=True):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if objs:
        for o in bpy.context.scene.objects: o.select_set(False)
        for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=bool(objs),
                              export_image_format="JPEG" if jpeg else "AUTO", export_jpeg_quality=80,
                              export_yup=True, export_apply=True)
    return os.path.getsize(path)


