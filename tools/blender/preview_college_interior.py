"""Lit preview renders of the University's and the Library's rooms (build_college_interior.py), in the castle previews' light.

    blender --background --python tools/blender/preview_college_interior.py -- --which university|library [--only NAMES] [--samples N] [--scale S] --outdir DIR
"""
import math
import os
import re
import sys

import bpy
from mathutils import Vector

DOCS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "world", "models"))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


which, only, scale = arg("--which", "library"), arg("--only", None), float(arg("--scale", "1"))
outdir = os.path.abspath(arg("--outdir", "."))
os.makedirs(outdir, exist_ok=True)
P = lambda p: Vector((p[0], -p[2], p[1]))      # noqa: E731
SHOTS = {
    "university": {"court": ((-2.3, 1.75, 2.5), (1.5, 1.1, -.9), 18), "air": ((-3.8, 1.7, -2.0), (-6.3, 1.25, 2.6), 17), "dark": ((6.6, 1.75, -1.9), (4.2, 1.25, 4.2), 18),
                   "hall": ((-6.6, 1.75, -3.6), (3.5, 2.4, -6.6), 17), "hall-back": ((6.4, 1.75, -7.2), (-4, 2.4, -4.4), 17)},
    "library": {"read": ((2.7, 1.7, 2.9), (-1.4, 3.6, -2.4), 14), "gallery": ((-3.4, 6.0, 2.6), (2.2, 4.4, -1.6), 15), "copy": ((-5.3, 1.7, -.6), (-8.4, 1.25, .5), 16),
                "maps": ((5.5, 1.7, 1.2), (9.0, 1.5, -1.0), 16), "story": ((.9, 1.6, -5.3), (-.5, 1.1, -8.2), 16), "porch": ((.6, 1.7, 6.6), (-.2, 1.8, 0), 18)}}[which]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(DOCS, "college", which + "-rooms.glb"))
lamps = [(o.name, o.matrix_world.translation.copy()) for o in bpy.data.objects if re.match(r"(flame|candle|glim)_", o.name)]
if which == "university":
    bpy.ops.import_scene.gltf(filepath=os.path.join(DOCS, "buildings", "university-stone.glb"))
sc = bpy.context.scene
sc.render.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = "CYCLES", "CPU", int(arg("--samples", "16")), True, 4
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = int(1200 * scale), int(760 * scale)
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
bg.inputs[0].default_value, bg.inputs[1].default_value = (0.62, 0.74, 0.92, 1), 0.75
d = bpy.data.lights.new("sun", "SUN")
d.energy, d.angle, d.color = 3.2, 0.02, (1, 0.93, 0.82)
sun = bpy.data.objects.new("sun", d)
sun.rotation_euler = (math.radians(32), 0, math.radians(-20))
sc.collection.objects.link(sun)


def lamp(at, w, c):
    d = bpy.data.lights.new("l", "POINT")
    d.energy, d.color, d.shadow_soft_size = w, c, .25
    o = bpy.data.objects.new("l", d)
    o.location = at
    sc.collection.objects.link(o)


for n, at in lamps:
    lamp(at + Vector((0, 0, .06)), 60 if n.startswith("flame") else 14, (1, .70, .40))
for at, w in ({"university": [((-5.25, 3.2, 1.9), 130), ((5.25, 3.2, 1.9), 30), ((-3.6, 5.2, -5.5), 260), ((3.6, 5.2, -5.5), 260)],
               "library": [((0, 6.6, 0), 420), ((0, 3.2, 0), 120), ((-7.1, 2.7, 0), 110), ((7.1, 2.7, 0), 110), ((0, 2.7, -6.6), 60), ((0, 2.8, 5.9), 60)]}[which]):
    lamp(P(at), w, (.86, .91, 1.0))
cd = bpy.data.cameras.new("c")
cam = bpy.data.objects.new("c", cd)
sc.collection.objects.link(cam)
sc.camera = cam
for n, (a, b, lens) in SHOTS.items():
    if only and n not in only.split(","):
        continue
    out = n != "court"
    for o in bpy.data.objects:
        if o.type == "MESH" and which == "university" and not o.name.startswith(("room_", "glass_", "pump", "lens")):
            o.hide_render = out
    sun.hide_render = out
    bg.inputs[1].default_value = .10 if out else .75
    cam.location = P(a)
    cam.rotation_euler = (P(b) - P(a)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    sc.render.filepath = os.path.join(outdir, f"{which}-{n}.png")
    bpy.ops.render.render(write_still=True)
