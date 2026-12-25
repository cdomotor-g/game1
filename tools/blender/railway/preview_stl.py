"""Lit renders of printable STLs (millimetres) for the print sheets.

    blender --background --python tools/blender/railway/preview_stl.py -- --stl PATH [--stl PATH2] --prefix buffer-stop [--samples 24]
        --view NAME:cx,cy,cz:dist:az:el [--view ...]        (centre in mm; az 0 = looking along +Y from -Y, 90 = from +X; el < 0 looks up from underneath)

Writes previews/<prefix>-stl-<view>.png. The STL is shown in clay grey; there is no ground, so the underside (the cut name) can be photographed.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def many(name):
    return [argv[i + 1] for i, a in enumerate(argv) if a == name]


prefix = many("--prefix")[0]
samples = int(many("--samples")[0]) if many("--samples") else 24
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
S = 0.01                                                    # 1 mm = 0.01 scene units
mat = bpy.data.materials.new("clay")
mat.use_nodes = True
b = mat.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.62, 0.60, 0.56, 1)
b.inputs["Roughness"].default_value = 0.75
for p in many("--stl"):
    at = (0.0, 0.0, 0.0)
    if "@" in p:                                            # path@x,y,z: placed at this offset in mm (a load seated in its truck)
        p, a = p.split("@")
        at = tuple(float(x) for x in a.split(","))
    bpy.ops.wm.stl_import(filepath=os.path.abspath(p), global_scale=S)
    o = bpy.context.selected_objects[0]
    o.location = (at[0] * S, at[1] * S, at[2] * S)
    o.data.materials.append(mat)
    for poly in o.data.polygons:
        poly.use_smooth = False
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
sc.collection.objects.link(sun)
sun2 = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN"))
sun2.data.energy = 1.4
sun2.rotation_euler = (math.radians(130), 0, math.radians(210))
sc.collection.objects.link(sun2)
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.9, 0.9, 0.92, 1)
bg.inputs["Strength"].default_value = 0.8
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
try:
    sc.view_settings.view_transform = "Standard"
except TypeError:
    pass
sc.render.resolution_x, sc.render.resolution_y = 1000, 750
cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
for spec in many("--view"):
    name, c, d, az, el = spec.split(":")
    tgt = Vector([float(x) * S for x in c.split(",")])
    a, e = math.radians(float(az)), math.radians(float(el))
    loc = tgt + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * float(d) * S
    cam.location = loc
    cam_data.lens = 60
    cam_data.clip_start, cam_data.clip_end = 0.001, 100
    up = "Y" if abs(float(el)) < 80 else "Y"
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(HERE, "previews", f"{prefix}-stl-{name}.png")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", sc.render.filepath)
