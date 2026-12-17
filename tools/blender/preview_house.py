"""Lit preview renders of the exported house GLB (what the game will load).

    blender --background --python tools/blender/preview_house.py -- [--glb PATH] [--outdir DIR] [--engine cycles|eevee]

Writes front-corner.png, back-corner.png and close-up.png (1200 px wide).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDINGS = os.path.normpath(os.path.join(HERE, "..", "..", "docs", "world", "models", "buildings"))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


model = arg("--model", "house")           # house | hut: which building's shots, file and file-name prefix
FILES = {"house": ("house-timber-thatch.glb", ""), "hut": ("hut-log-thatch.glb", "hut-")}
glb = os.path.abspath(arg("--glb", os.path.join(BUILDINGS, FILES[model][0])))
prefix = FILES[model][1]
outdir = os.path.abspath(arg("--outdir", os.path.join(BUILDINGS, "previews")))
engine = arg("--engine", "cycles")
only = arg("--only", None)
samples = int(arg("--samples", "48"))
scale = float(arg("--scale", "1.0"))
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene

# ground: a big soft green disc
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=40, fill_type="NGON", location=(0, 0, -0.01))
ground = bpy.context.active_object
gm = bpy.data.materials.new("ground")
gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.26, 0.08, 1)
gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
ground.data.materials.append(gm)

# sun and sky
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 4.0
sun.data.angle = math.radians(4)
sun.rotation_euler = (math.radians(52), 0, math.radians(35))
sc.collection.objects.link(sun)
sc.world = bpy.data.worlds.new("sky")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.55, 0.70, 0.92, 1)
bg.inputs["Strength"].default_value = 0.9

if engine == "eevee":
    sc.render.engine = "BLENDER_EEVEE"
else:
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
try:
    sc.view_settings.view_transform = "Khronos PBR Neutral"
except TypeError:
    sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = int(1200 * scale), int(800 * scale)
sc.render.image_settings.file_format = "PNG"

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam

SHOTS = {
    # both models: the door is on the gable end, which now faces -Y (the camera's "front")
    "house": [
        ("front-corner", (8.2, -9.2, 4.3), (0.0, 0.5, 2.3), 38),
        ("back-corner", (-8.4, 9.6, 4.6), (0.0, 0.8, 2.2), 38),
        ("thatch-edge", (-3.8, -6.0, 2.9), (-2.2, -2.2, 2.0), 42),
        ("front-slope", (7.6, -2.0, 4.6), (1.8, 0.2, 3.2), 45),
        ("close-up", (-0.4, -5.2, 1.7), (0.0, -2.0, 1.3), 40),
    ],
    "hut": [
        ("front-corner", (8.2, -9.2, 4.3), (0.0, 0.5, 2.3), 38),
        ("back-corner", (-8.4, 9.6, 4.6), (0.0, 0.8, 2.2), 38),
        ("thatch-edge", (-3.8, -6.0, 2.9), (-2.2, -2.2, 2.0), 42),
        ("front-slope", (7.6, -2.0, 4.6), (1.8, 0.2, 3.2), 45),
        ("close-up", (-0.4, -5.2, 1.7), (0.0, -2.0, 1.3), 40),
        ("smoke-hole", (3.2, 7.8, 4.2), (0.0, 3.0, 3.4), 42),
        ("log-corners", (4.8, -4.6, 1.8), (2.0, -2.0, 1.3), 40),
    ],
}[model]
for name, loc, target, lens in SHOTS:
    if only and name != only:
        continue
    cam.location = loc
    cam_data.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(outdir, prefix + name + ".png")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", sc.render.filepath)
