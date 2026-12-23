"""Lit preview renders of a locomotive's GLB (what the game will load), for the designer's look. The wagon's preview_vehicle.py, framed by length.

    blender --background --python tools/blender/vehicles/preview_train.py -- --glb PATH --prefix reach-flyer --length 14 [--samples 32] [--scale 1.0] [--only NAME]

Writes tools/blender/vehicles/previews/<prefix>-<view>.png: front, right-side, back, front-corner, back-corner (at rest); moved (every wheel
turned 15 degrees); empties (a marker and a label at each); closeup-wheel, closeup-cab, closeup-front; with-person (the peasant, 1.75 m).
Two rails lie under it for the eye (the preview's, not the model's). The engine faces Blender -Y; its right side is -X.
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
L = float(arg("--length", "12"))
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



# rails and sleepers, so the gauge and the height read (these are the preview's own, not part of the model)
rm = bpy.data.materials.new("rail")
rm.use_nodes = True
rm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.11, 0.10, 1)
sm = bpy.data.materials.new("sleeper")
sm.use_nodes = True
sm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.2, 0.15, 0.1, 1)
for sx in (-0.7175, 0.7175):
    bpy.ops.mesh.primitive_cube_add(location=(sx, L / 2, -0.07), scale=(0.035, L / 2 + 6, 0.07))
    bpy.context.active_object.data.materials.append(rm)
for k in range(int((L + 12) / 0.75)):
    bpy.ops.mesh.primitive_cube_add(location=(0, -6 + k * 0.75, -0.14), scale=(1.3, 0.12, 0.07))
    bpy.context.active_object.data.materials.append(sm)

H = 1.7
M = (0, L / 2, H)
tanh = math.tan(math.radians(24.5))                       # half the horizontal field at a 40 mm lens
Dside = (L / 2 * 1.12) / tanh
shot("front", (0, -17, 2.4), (0, 2.0, 1.9), 50)
shot("right-side", (-Dside, L / 2, 1.9), (0, L / 2, 1.9), 40)
shot("back", (0, L + 15, 2.4), (0, L - 2, 1.9), 50)
shot("front-corner", (-0.62 * L - 3, -0.5 * L - 3, 0.28 * L + 2), (0, L * 0.32, 1.7), 40)
shot("back-corner", (0.5 * L + 3, L * 1.05 + 3, 0.26 * L + 2), (0, L * 0.7, 1.7), 40)

# the moving pieces moved: every wheel turned 15 degrees from rest
wheels = sorted(n for n in objs if n.startswith("wheel_"))
for n in wheels:
    rot_x(objs[n], 15)
shot("moved", (-0.62 * L - 3, -0.5 * L - 3, 0.28 * L + 2), (0, L * 0.32, 1.7), 40)
for n in wheels:
    rot_x(objs[n], 0)

# the empties, each with a marker and a label
COLS = {"hitch_front": (1, 0.05, 0.05), "hitch_back": (1, 0.05, 0.05), "seat": (0.1, 0.25, 1), "cargo": (0.1, 0.9, 0.15), "light": (1, 0.85, 0.05), "smoke": (0.9, 0.2, 0.9)}
if not only or only == "empties":
    for n, c in COLS.items():
        e = objs[n]
        loc = e.matrix_world.translation
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=loc)
        s = bpy.context.active_object
        mat = bpy.data.materials.new("mk_" + n)
        mat.use_nodes = True
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*c, 1)
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = 6.0
        s.data.materials.append(mat)
        bpy.ops.object.text_add(location=loc + Vector((0.0, 0, 0.3)))
        t = bpy.context.active_object
        t.name = "label_" + n
        t.data.body = n
        t.data.size = 0.3
        t.data.materials.append(mat)
    for m in bpy.data.materials:                      # the body ghosted, so the markers inside show
        if m.name.startswith("house") and m.use_nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.3
    shot("empties", (-Dside * 0.95, L / 2 - 0.5, 4.5), (0, L / 2, 1.9), 40)
    for m in bpy.data.materials:
        if m.name.startswith("house") and m.use_nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 1.0
    for o in [o for o in bpy.data.objects if o.name.startswith("label_") or o.name.startswith("Sphere")]:
        bpy.data.objects.remove(o, do_unlink=True)

# close-ups: a driving wheel with its rods, the cab and the front
dws = [objs[n].matrix_world.translation for n in wheels if n.startswith("wheel_D") and n.endswith("_R")]
if not dws:
    dws = [objs[n].matrix_world.translation for n in wheels if n.endswith("_R")]
mid = sum(dws, Vector()) / len(dws)
shot("closeup-wheel", (mid.x - 4.2, mid.y - 1.2, 1.3), (mid.x, mid.y, 0.95), 40)
seat = objs["seat"].matrix_world.translation
shot("closeup-cab", (-4.8, seat.y - 4.2, 3.2), (-0.4, seat.y - 0.6, 2.1), 40)
shot("closeup-front", (-3.6, -4.6, 2.2), (0, 1.5, 1.6), 40)
shot("closeup-back", (3.4, L + 4.2, 2.4), (0, L - 1.2, 1.5), 40)

# a person beside it
if not only or only == "with-person":
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "assets", "models", "quaternius-universal-people", "peasant-man.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    for o in new:
        if o.type == "MESH" and o.name == "Icosphere":
            bpy.data.objects.remove(o, do_unlink=True)
    arm.location = (-1.9, seat.y - 1.6, 0)
    arm.rotation_euler.z = math.radians(90)                   # facing the engine
    act = next((a for a in bpy.data.actions if a.name == "Idle_Loop"), None)
    if act:
        arm.animation_data_create()
        arm.animation_data.action = act
        sc.frame_set(0)
    shot("with-person", (-9.5, seat.y - 6.5, 1.9), (-0.5, seat.y - 1.0, 1.7), 40)
