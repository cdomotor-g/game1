"""Lit preview renders of the castle, outside (castle.glb) or inside (castle-interior.glb).

    blender --background --python tools/blender/preview_castle.py -- [--inside] [--only NAME] [--samples N] [--scale S] [--outdir DIR]

Cameras are in the plan's frame: metres, x east, y up, z towards the gate. Writes castle-<view>.png into docs/world/models/castle/previews/.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.normpath(os.path.join(HERE, "..", "..", "docs", "world", "models", "castle"))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


inside = "--inside" in argv
glb = os.path.abspath(arg("--glb", os.path.join(DIR, "castle-interior.glb" if inside else "castle.glb")))
outdir = os.path.abspath(arg("--outdir", os.path.join(DIR, "previews")))
only, samples, scale = arg("--only", None), int(arg("--samples", "24")), float(arg("--scale", "1.0"))
os.makedirs(outdir, exist_ok=True)
P = lambda p: Vector((p[0], -p[2], p[1]))      # noqa: E731

OUTSIDE = {                                   # camera, target, lens mm
    "air": ((-30, 34, 52), (1, 4, 1), 38), "front": ((0, 9, 74), (0, 8, 0), 38), "front-corner": ((46, 12, 48), (2, 7, 2), 34), "back-corner": ((-44, 26, -46), (0, 6, 0), 38),
    "gate": ((3.5, 1.4, 36), (0, 4.6, 18), 24), "courtyard": ((-3.4, 1.7, 13.2), (3.4, 4.2, -6), 18), "tower-top": ((14.2, 24.4, -13.6), (18, 22.6, -18.4), 20), "wall-walk": ((17, 9.7, -7.2), (17, 9.6, -14), 22),
}
INSIDE = {
    "hall": ((-8, 1.7, -11.2), (7, 2.9, -11.2), 18), "hall-door": ((4, 1.7, -14.6), (-7, 2.6, -7.6), 17), "library": ((-9.2, 6.1, 5.6), (-15, 5.7, -1.5), 17), "vault": ((3.0, -2.4, -8.4), (-4, -3.1, -13), 17),
    "chapel": ((-10.2, 1.7, -4.8), (-12.4, 1.7, 6), 17), "kitchen": ((9.2, 1.7, -4.9), (13.4, 1.2, 3), 17), "armoury": ((9.2, 1.7, 14.2), (14.5, 1.5, 10.6), 16), "chamber": ((9.3, 6.1, 5.8), (14, 5.4, -4), 17),
    "cellar": ((14.6, -2.3, 5.8), (10.8, -2.7, -5), 17), "dungeon": ((14.7, -2.3, 14.9), (10.2, -2.9, 11.6), 16), "secret": ((-17, 1.7, -4.5), (-17, -2, -12), 20), "tower": ((17, 9.7, -13.6), (17, 12, -19), 15),
}
SHOTS = INSIDE if inside else OUTSIDE
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = int(1200 * scale), int(760 * scale)
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
bg.inputs[0].default_value, bg.inputs[1].default_value = (0.62, 0.74, 0.92, 1), 0.75
if not inside:
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=200, fill_type="NGON", location=(0, 0, -0.61))
    m = bpy.data.materials.new("g")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.20, 0.24, 0.07, 1)
    bpy.context.object.data.materials.append(m)
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.angle, d.color = 3.4, 0.02, (1, 0.93, 0.82)
    o = bpy.data.objects.new("sun", d)
    o.rotation_euler = (math.radians(48), 0, math.radians(-38))
    sc.collection.objects.link(o)
else:
    bg.inputs[1].default_value = 0.25
    for o in list(bpy.data.objects):
        if o.name.startswith(("flame_", "glim_")):
            d = bpy.data.lights.new("l", "POINT")
            d.energy, d.color, d.shadow_soft_size = (90 if o.name.startswith("flame_") else 160), ((1, 0.70, 0.40) if o.name.startswith("flame_") else (0.8, 0.88, 1.0)), 0.25
            l = bpy.data.objects.new("l", d)
            l.location = o.matrix_world.translation
            sc.collection.objects.link(l)
cd = bpy.data.cameras.new("c")
cam = bpy.data.objects.new("c", cd)
sc.collection.objects.link(cam)
sc.camera = cam
for name, (a, b, lens) in SHOTS.items():
    if only and name not in only.split(","):
        continue
    cam.location = P(a)
    cam.rotation_euler = (P(b) - P(a)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    sc.render.filepath = os.path.join(outdir, f"castle-{name}.png")
    if bpy.context.scene.render.engine == "CYCLES" and samples < 12:
        sc.cycles.max_bounces = 3
    bpy.ops.render.render(write_still=True)
