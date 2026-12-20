"""Lit preview renders of a vehicle's GLB (what the game will load), for the designer's look.

    blender --background --python tools/blender/vehicles/preview_vehicle.py -- --glb PATH --prefix wagon [--samples 32] [--scale 1.0] [--only NAME]

Writes tools/blender/vehicles/previews/<prefix>-<view>.png: front, right-side, back, front-corner (at rest); moved (every wheel turned 15
degrees, the front axle steered 25 degrees left, the pole lifted level); empties (a marker and a label at each); closeup-wheel and
closeup-tilt (the laced tilt and the brake); with-person (the peasant, 1.75 m, beside it). The vehicle faces Blender -Y; its right side is -X.
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


glb = os.path.abspath(arg("--glb"))
prefix = arg("--prefix", "vehicle")
samples = int(arg("--samples", "32"))
scale = float(arg("--scale", "1.0"))
only = arg("--only")
outdir = os.path.join(HERE, "previews")
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=glb)
objs = {o.name: o for o in bpy.data.objects}
for m in bpy.data.materials:
    if m.use_nodes and "Principled BSDF" in m.node_tree.nodes:
        m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0


def fix_vertex_colours():
    """Blender reads a glTF's COLOR_0 bytes as sRGB; three.js reads them as linear: put each back as the linear value it was written as."""
    import numpy as np
    for me in bpy.data.meshes:
        for ca in list(me.color_attributes):
            if ca.data_type != "BYTE_COLOR":
                continue
            name, n = ca.name, len(ca.data)
            buf = np.empty(n * 4, np.float32)
            ca.data.foreach_get("color", buf)
            c = buf.reshape(n, 4)
            rgb = np.clip(c[:, :3], 0.0, 1.0)
            c[:, :3] = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(rgb, 1 / 2.4) - 0.055)
            me.color_attributes.remove(ca)
            fa = me.color_attributes.new(name, "FLOAT_COLOR", "CORNER")
            fa.data.foreach_set("color", c.ravel())


fix_vertex_colours()
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=60, fill_type="NGON", location=(0, 0, -0.01))
gm = bpy.data.materials.new("ground")
gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.36, 0.34, 0.27, 1)
gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
bpy.context.active_object.data.materials.append(gm)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 2.6
sun.data.angle = math.radians(4)
sun.rotation_euler = (math.radians(55), 0, math.radians(35))
sc.collection.objects.link(sun)
sc.world = bpy.data.worlds.new("sky")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.58, 0.58, 0.60, 1)
bg.inputs["Strength"].default_value = 0.7
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
try:
    sc.view_settings.view_transform = "Khronos PBR Neutral"
except TypeError:
    sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "PNG"
cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam


def shot(name, loc, target, lens=40, w=1200, h=800):
    if only and name != only:
        return
    sc.render.resolution_x, sc.render.resolution_y = int(w * scale), int(h * scale)
    cam.location = loc
    cam_data.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    for o in bpy.data.objects:                       # labels turn to face the camera
        if o.name.startswith("label_"):
            o.rotation_euler = cam.rotation_euler
    sc.render.filepath = os.path.join(outdir, f"{prefix}-{name}.png")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", sc.render.filepath)


def rot_x(o, deg):
    o.rotation_mode = "XYZ"
    o.rotation_euler.x = math.radians(deg)


MID = (0, 1.4, 1.3)
shot("front", (0, -8.2, 1.9), (0, 0.8, 1.3), 50)
shot("right-side", (-10.0, 0.7, 1.5), (0, 0.7, 1.3), 50)
shot("back", (0, 10.4, 1.9), MID, 50)
shot("front-corner", (-6.4, -6.6, 3.0), (0, 1.0, 1.3), 40)
shot("front-corner-left", (6.4, -6.6, 3.0), (0, 1.0, 1.3), 40)

# the moving pieces moved
for n in ("wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR"):
    rot_x(objs[n], 15)
fa = objs["front_axle"]
fa.rotation_mode = "XYZ"
fa.rotation_euler.z = math.radians(25)                       # left (+X) is left when facing -Y
pole = objs["pole"]
pole.rotation_mode = "XYZ"
a = math.asin((0.62 - 0.04) / 2.6)
pole.rotation_euler.x = -a                                   # tip lifted until the pole is level
shot("moved", (-6.4, -6.6, 3.0), (0, 0.6, 1.1), 40)
shot("moved-top", (0, -3.5, 7.5), (0, 0.9, 0.6), 45)
for n in ("wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR"):
    rot_x(objs[n], 0)
fa.rotation_euler.z = 0
pole.rotation_euler.x = 0

# the empties, each with a marker and a label
COLS = {"hitch": (1, 0.05, 0.05), "hitch_L": (1, 0.05, 0.05), "hitch_R": (1, 0.05, 0.05), "seat": (0.1, 0.25, 1), "cargo": (0.1, 0.9, 0.15), "light": (1, 0.85, 0.05)}
if not only or only == "empties":
    for n, c in COLS.items():
        e = objs[n]
        loc = e.matrix_world.translation
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=loc)
        s = bpy.context.active_object
        mat = bpy.data.materials.new("mk_" + n)
        mat.use_nodes = True
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*c, 1)
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = 6.0
        s.data.materials.append(mat)
        bpy.ops.object.text_add(location=loc + Vector((0.12, 0, 0.14)))
        t = bpy.context.active_object
        t.name = "label_" + n
        t.data.body = n
        t.data.size = 0.17
        t.data.materials.append(mat)
    for m in bpy.data.materials:                      # the body ghosted, so the markers inside the tilt show
        if m.name.startswith("house") and m.use_nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.28
    shot("empties", (-5.6, -5.4, 3.7), (0, 1.0, 1.3), 40)
    for m in bpy.data.materials:
        if m.name.startswith("house") and m.use_nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 1.0
    for o in [o for o in bpy.data.objects if o.name.startswith("label_") or o.name.startswith("Sphere")]:
        bpy.data.objects.remove(o, do_unlink=True)

# close-ups: a wheel, and the laced tilt with the brake
shot("closeup-wheel", (-3.6, 2.55, 0.95), (-0.96, 2.55, 0.65), 50)
shot("closeup-tilt", (-3.4, -0.5, 2.5), (-0.5, 0.9, 1.75), 45)
shot("closeup-back", (2.6, 6.2, 2.1), (0, 3.4, 1.55), 50)

# a person beside it
if not only or only == "with-person":
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "assets", "models", "quaternius-universal-people", "peasant-man.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    for o in new:
        if o.type == "MESH" and o.name == "Icosphere":
            bpy.data.objects.remove(o, do_unlink=True)
    arm.location = (-1.9, 1.5, 0)
    arm.rotation_euler.z = math.radians(90)                   # facing the wagon
    act = next((a for a in bpy.data.actions if a.name == "Idle_Loop"), None)
    if act:
        arm.animation_data_create()
        arm.animation_data.action = act
        sc.frame_set(0)
    shot("with-person", (-7.2, -2.4, 1.5), (-0.9, 1.4, 1.2), 45)
