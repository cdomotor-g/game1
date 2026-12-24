"""Clean up a generated or sculpted mesh into a staged test model: orient, scale to true height, decimate under 8,000 triangles, one UV, bake the
colours (vertex colours or the generator's texture) onto ONE 1024 px atlas, pull the atlas towards the sheet's palette, export a GLB.

  blender --background --python finish_obj.py -- --in X.obj --out Y.glb --height 2.6 [--raw] [--rotz DEG] [--sheet PNG --box x0,y0,x1,y1]
        [--tris 7600] [--name NAME] [--lighten]
--raw: the OBJ is already Z-up, facing -Y (our own SDF sculpt).  No rig is attached here: a test model is judged on shape and colour first.
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, numpy as np
from mathutils import Vector
import lib_finish as F
argv = sys.argv[sys.argv.index("--") + 1:]
def arg(n, d=None): return argv[argv.index(n) + 1] if n in argv else d
src, out, H = arg("--in"), arg("--out"), float(arg("--height", "2.6"))
tris = int(arg("--tris", "7600")); name = arg("--name", "model")
SCR = os.path.join(os.environ.get("TEMP", "."), "living-test"); os.makedirs(SCR, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
if "--raw" in argv: bpy.ops.wm.obj_import(filepath=src, forward_axis="Y", up_axis="Z")
else: bpy.ops.wm.obj_import(filepath=src)
objs = [o for o in bpy.data.objects if o.type == "MESH"]
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
if len(objs) > 1: bpy.ops.object.join()
hi = bpy.context.active_object; hi.name = name + "_hi"
rz = float(arg("--rotz", "0"))
if rz: hi.rotation_euler[2] = math.radians(rz); bpy.ops.object.transform_apply(rotation=True)
# scale to height, feet on Z=0, centred
co = np.array([v.co[:] for v in hi.data.vertices]); lo_, hi_ = co.min(0), co.max(0)
k = H / (hi_[2] - lo_[2])
for v in hi.data.vertices: v.co = ((v.co.x - (lo_[0] + hi_[0]) / 2) * k, (v.co.y - (lo_[1] + hi_[1]) / 2) * k, (v.co.z - lo_[2]) * k)
hi.data.update()
for p in hi.data.polygons: p.use_smooth = True
# the high mesh's colour as an emission material (vertex colours or the generator's image)
me = hi.data
img = None
for m in me.materials:
    if m and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image: img = n.image
mat = bpy.data.materials.new("hi_col"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
em = nt.nodes.new("ShaderNodeEmission"); outn = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], outn.inputs[0])
if me.color_attributes:
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = me.color_attributes[0].name; nt.links.new(vc.outputs[0], em.inputs[0])
elif img:
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.links.new(t.outputs[0], em.inputs[0])
else:
    em.inputs[0].default_value = (0.5, 0.45, 0.35, 1)
me.materials.clear(); me.materials.append(mat)
n_hi = F.tri_count(hi)
# low mesh: a copy, decimated, with fresh UVs
lo = hi.copy(); lo.data = hi.data.copy(); lo.name = name; bpy.context.scene.collection.objects.link(lo)
lo.data.materials.clear()
for ca in list(lo.data.color_attributes): lo.data.color_attributes.remove(ca)
if "--keep-detail" in argv:        # protect the head, hands and feet: heavier weights there so the decimator spends its triangles on them
    vg = lo.vertex_groups.new(name="keep")
    for v in lo.data.vertices:
        z = v.co.z / H
        w = 1.0 if z > 0.80 else (0.55 if (z < 0.42 and abs(v.co.x) > 0.5 * H / 2.6 * 0.8) or z < 0.06 else 0.12)
        vg.add([v.index], w, "REPLACE")
    n0 = F.tri_count(lo); md = lo.modifiers.new("dec", "DECIMATE"); md.ratio = tris / n0; md.vertex_group = "keep"; md.vertex_group_factor = 4.0
    bpy.context.view_layer.objects.active = lo; bpy.ops.object.modifier_apply(modifier=md.name)
    n_lo = F.tri_count(lo)
else:
    n_lo = F.decimate_to(lo, tris)
F.uv_smart(lo, 0.003)
# bake hi -> lo
aimg = bpy.data.images.new("atlas", 1024, 1024, alpha=False)
lm = bpy.data.materials.new("lo_bake"); lm.use_nodes = True; lt = lm.node_tree
tex = lt.nodes.new("ShaderNodeTexImage"); tex.image = aimg; lt.nodes.active = tex
lo.data.materials.append(lm)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 1
for o in bpy.context.scene.objects: o.select_set(False)
hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
bpy.ops.object.bake(type="EMIT", use_selected_to_active=True, cage_extrusion=0.04 * H / 2.6, max_ray_distance=0.2 * H / 2.6, margin=8, use_clear=True)
atl = os.path.join(SCR, name + "-atlas.png"); aimg.filepath_raw = atl; aimg.file_format = "PNG"; aimg.save()
if arg("--sheet"):
    F.palette_pull(atl, arg("--sheet"), tuple(int(x) for x in arg("--box").split(",")))
F.atlas_material(lo, atl, 0.95)
bpy.data.objects.remove(hi, do_unlink=True)
size = F.export_glb(out, [lo])
print("RESULT", name, "tris_hi", n_hi, "tris", F.tri_count(lo), "bytes", size)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCR, name + ".blend"))
