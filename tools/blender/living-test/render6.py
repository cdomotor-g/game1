"""Six-angle lit renders of a model, for the living-being method test (troll and villager).

    blender --background --python tools/blender/living-test/render6.py -- --model PATH(.glb/.obj/.blend-scene-already-loaded=none) --prefix OUT/name
        [--samples 24] [--size 640] [--use-scene]

Views: front, three-quarter (front-right), right-side, back, back-left three-quarter, face close-up. The model must face Blender -Y,
stand on Z=0. Writes <prefix>-<view>.png.  --use-scene renders whatever is already in the open scene (used between sculpt steps).
"""
import math, os, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d=None): return argv[argv.index(n) + 1] if n in argv else d


def setup_and_render(prefix, samples=24, size=640, head_frac=0.93):
    sc = bpy.context.scene
    meshes = [o for o in sc.objects if o.type == "MESH" and o.name not in ("ground",)]
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        eo = o.evaluated_get(dg)
        for c in eo.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    h = hi.z - lo.z
    mid = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + h / 2))
    if "ground" not in bpy.data.objects:
        bpy.ops.mesh.primitive_circle_add(vertices=64, radius=40, fill_type="NGON", location=(0, 0, lo.z - 0.005))
        g = bpy.context.active_object; g.name = "ground"
        gm = bpy.data.materials.new("ground"); gm.use_nodes = True
        gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.36, 0.37, 0.32, 1)
        gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
        g.data.materials.append(gm)
    if "sun" not in bpy.data.objects:
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy = 2.6; sun.data.angle = math.radians(4)
        sun.rotation_euler = (math.radians(55), 0, math.radians(35))
        sc.collection.objects.link(sun)
    sc.world = bpy.data.worlds.new("sky"); sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.58, 0.58, 0.60, 1); bg.inputs["Strength"].default_value = 0.7
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    try: sc.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError: sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x = size; sc.render.resolution_y = int(size * 1.2); sc.render.image_settings.file_format = "PNG"
    cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.lens = 55
    dist = h * 2.55
    head = Vector((mid.x, mid.y, lo.z + h * head_frac))
    # azimuth: 0 = looking at the front (camera at -Y), +90 = camera at +X (the figure's left? facing -Y, its right side is -X)
    views = [("front", 0, mid, 1.0), ("front-3q", -40, mid, 1.0), ("right-side", -90, mid, 1.0), ("back", 180, mid, 1.0),
             ("back-3q", 140, mid, 1.0), ("face", 0, head, 0.28)]
    for name, az, tgt, k in views:
        a = math.radians(az); d = dist * k
        cam.location = (tgt.x + math.sin(a) * d, tgt.y - math.cos(a) * d, tgt.z + (0.05 * d if name != "face" else 0.0))
        dirv = tgt - cam.location
        cam.rotation_euler = dirv.to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.abspath(f"{prefix}-{name}.png")
        bpy.ops.render.render(write_still=True)
    return h


if "--use-scene" not in argv:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = os.path.abspath(arg("--model"))
    if m.endswith((".glb", ".gltf")): bpy.ops.import_scene.gltf(filepath=m)
    elif m.endswith(".obj"):
        if "--obj-raw" in argv: bpy.ops.wm.obj_import(filepath=m, forward_axis="Y", up_axis="Z")    # our own Z-up files: coordinates as written
        else: bpy.ops.wm.obj_import(filepath=m)
        for o in bpy.data.objects:
            if o.type == "MESH":
                me = o.data
                if not me.materials:
                    mat = bpy.data.materials.new("m"); mat.use_nodes = True; b = mat.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.9
                    if me.color_attributes:
                        vc = mat.node_tree.nodes.new("ShaderNodeVertexColor"); vc.layer_name = me.color_attributes[0].name
                        mat.node_tree.links.new(vc.outputs["Color"], b.inputs["Base Color"])
                    else: b.inputs["Base Color"].default_value = (0.62, 0.58, 0.5, 1)
                    me.materials.append(mat)
                for poly in me.polygons: poly.use_smooth = True
    for o in list(bpy.data.objects):                         # drop bone-shape helper meshes with no material
        if o.type == "MESH" and not o.data.materials and "Icosphere" in o.name: bpy.data.objects.remove(o)
    setup_and_render(arg("--prefix"), int(arg("--samples", "24")), int(arg("--size", "640")))
