"""Lit preview renders of the Observatory's inside (docs/world/models/buildings/observatory-interior.glb).

    blender --background --python tools/blender/preview_observatory_interior.py -- [--only NAME] [--samples N] [--scale S] [--alt 40] [--turn 25]

Writes observatory-interior-<view>.png into docs/world/models/buildings/previews/. --alt tilts the telescope that many degrees up and --turn
swings it and the dome round to the left of straight ahead, as docs/js/observatory.js does in the game.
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


glb = os.path.abspath(arg("--glb", os.path.join(BUILDINGS, "observatory-interior.glb")))
outdir = os.path.abspath(arg("--outdir", os.path.join(BUILDINGS, "previews")))
only, samples, scale = arg("--only", None), int(arg("--samples", "48")), float(arg("--scale", "1.0"))
alt, turn = math.radians(float(arg("--alt", "40"))), math.radians(float(arg("--turn", "0")))
os.makedirs(outdir, exist_ok=True)

SHOTS = {                                   # camera, target, lens mm
    "door": ((0.0, -6.5, 1.65), (0.0, 0.0, 2.45), 19),
    "room": ((1.6, -3.3, 1.7), (-0.6, 1.2, 2.3), 16),
    "desk": ((-0.6, -1.9, 1.75), (-3.9, 0.2, 1.05), 22),
    "wheels": ((0.3, -2.6, 1.7), (3.4, 0.4, 1.3), 22),
    "eye": ((0.95, -3.1, 2.3), (0.0, 0.2, 2.6), 20),
}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
O = bpy.data.objects
for o in O:
    o.rotation_mode = "XYZ"
O["tube"].rotation_euler.x = alt
O["tube"].parent = O["mount"]
for n in ("weight", "cord"):
    O[n].parent = O["mount"]
for n in ("mount", "dome"):
    O[n].rotation_euler.z = turn
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = int(1200 * scale), int(800 * scale)
sc.render.image_settings.file_format = "PNG"
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
bg.inputs[0].default_value, bg.inputs[1].default_value = (0.03, 0.05, 0.13, 1), 1.0


def lamp(at, watts, colour, r=0.25):
    d = bpy.data.lights.new("l", "POINT")
    d.energy, d.color, d.shadow_soft_size = watts, colour, r
    o = bpy.data.objects.new("l", d)
    o.location = at
    sc.collection.objects.link(o)


WARM = (1.0, 0.72, 0.42)
for i in (0, 1):
    p = O[f"lamp_{i}"].matrix_world.translation
    lamp(p * 0.93 + Vector((0, 0, 0.1)), 130, WARM, 0.12)
lamp((0, -2.6, 3.4), 170, (1.0, 0.86, 0.68), 0.5)
lamp((0, -5.6, 2.6), 26, WARM, 0.3)
lamp((0, 1.2, 6.2), 60, (0.62, 0.74, 1.0), 0.6)
cd = bpy.data.cameras.new("c")
cam = bpy.data.objects.new("c", cd)
sc.collection.objects.link(cam)
sc.camera = cam
for name, (at, to, mm) in SHOTS.items():
    if only and name != only:
        continue
    cam.location = at
    cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = mm
    sc.render.filepath = os.path.join(outdir, f"observatory-interior-{name}.png")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", sc.render.filepath)
