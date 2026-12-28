"""One building from outside in the middle castle's own light, lens and grass (preview_castle.py), so that two buildings' looks can be compared fairly.

    blender --background --python tools/blender/preview_look.py -- --glb FILE [--name NAME] [--only VIEWS] [--samples N] [--scale S] --outdir DIR

Views: front-corner, front, left-corner, back-corner, right, air, near. Each camera is placed from the model's own size.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


glb = os.path.abspath(arg("--glb", None))
name = arg("--name", os.path.splitext(os.path.basename(glb))[0])
outdir, only, scale = os.path.abspath(arg("--outdir", ".")), arg("--only", None), float(arg("--scale", "1"))
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
for o in bpy.data.objects:
    if o.type == "MESH":
        for v in o.data.vertices:
            q = o.matrix_world @ v.co
            lo, hi = Vector(map(min, lo, q)), Vector(map(max, hi, q))
mid, size = (lo + hi) / 2, (hi - lo).length
sc = bpy.context.scene
sc.render.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", int(arg("--samples", "24")), True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = int(1200 * scale), int(760 * scale)
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
bg.inputs[0].default_value, bg.inputs[1].default_value = (0.62, 0.74, 0.92, 1), 0.75
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=200, fill_type="NGON", location=(0, 0, min(0.0, lo.z) - 0.01))
m = bpy.data.materials.new("g")
m.use_nodes = True
m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.20, 0.24, 0.07, 1)
bpy.context.object.data.materials.append(m)
d = bpy.data.lights.new("sun", "SUN")
d.energy, d.angle, d.color = 3.4, 0.02, (1, 0.93, 0.82)
o = bpy.data.objects.new("sun", d)
o.rotation_euler = (math.radians(48), 0, math.radians(-38))
sc.collection.objects.link(o)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
sc.collection.objects.link(cam)
sc.camera = cam
VIEWS = {"front-corner": (40, 7, 1.27), "front": (0, 4, 1.24), "left-corner": (-40, 9, 1.12), "back-corner": (145, 13, 1.25), "right": (90, 5, 1.18), "air": (32, 38, 1.4), "near": (24, 3, .70)}   # degrees round from the front, degrees up, how far
for v, (turn, up, far) in VIEWS.items():
    if only and v not in only.split(","):
        continue
    a, e, r = math.radians(turn), math.radians(up), size * far
    to = Vector((mid.x, mid.y, lo.z + (hi.z - lo.z) * (.44 if v != "near" else .40)))
    cam.location = to + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * r
    cam.location.z = max(cam.location.z, 1.6)
    cam.data.lens = 38
    cam.rotation_euler = (to - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(outdir, f"{name}-{v}.png")
    bpy.ops.render.render(write_still=True)
    print("LOOK", sc.render.filepath)
