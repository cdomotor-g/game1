"""Lit preview renders of one railway model's GLB.

    blender --background --python tools/blender/railway/preview.py -- --glb PATH --prefix buffer-stop --target 0,0,1 --dist 7 [--samples 24]
        [--person x,y,rotdeg] [--track] [--arm-drop] [--closeup NAME:cx,cy,cz:dist:az:el ...] [--closeup-dropped ...] [--only NAME]

Writes previews/<prefix>-<view>.png: front, right-side, left-side, back, front-corner, back-corner, with-person (a 1.75 m peasant beside it),
and for the signal the arm dropped (--arm-drop), for the buffer stop its rails joined to a length of the game's track (--track).
The model faces Blender -Y; the viewer's right, looking at the front, is +X.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def many(name):
    return [argv[i + 1] for i, a in enumerate(argv) if a == name]


glb = os.path.abspath(arg("--glb"))
prefix = arg("--prefix")
target = Vector([float(x) for x in arg("--target", "0,0,1").split(",")])
dist = float(arg("--dist", "7"))
samples = int(arg("--samples", "24"))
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


def shot(name, loc, tgt, lens=45, w=1200, h=800):
    if only and name != only:
        return
    sc.render.resolution_x, sc.render.resolution_y = w, h
    cam.location = loc
    cam_data.lens = lens
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(outdir, f"{prefix}-{name}.png")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", sc.render.filepath)


def around(az_deg, el_deg=14, d=None, tgt=None, lens=45):
    """A camera `d` from the target at azimuth az (0 = in front, looking along +Y; 90 = off the model's right side, +X)."""
    d = d or dist
    tgt = Vector(tgt) if tgt is not None else target
    a, e = math.radians(az_deg), math.radians(el_deg)
    loc = tgt + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d
    return loc, tgt, lens


if "--track" in argv:                                    # the game's own track, joined on at the rails' front end: gauge 1.435, 0.07 rails, sleepers 0.7 apart
    import bmesh
    mat = bpy.data.materials.new("track")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.18, 0.16, 0.14, 1)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(location=(sx * 1.435 / 2, -2.0 - 3.0, 0.245), scale=(0.035, 3.0, 0.035))
        bpy.context.active_object.data.materials.append(mat)
    for k in range(1, 9):
        bpy.ops.mesh.primitive_cube_add(location=(0, -1.4 - 0.7 * k, 0.15), scale=(1.2, 0.12, 0.06))
        bpy.context.active_object.data.materials.append(mat)

if only in (None, "front", "all"):
    pass
shot("front", *around(0))
shot("right-side", *around(90))
shot("left-side", *around(-90))
shot("back", *around(180))
shot("front-corner", *around(-40, 22))
shot("back-corner", *around(145, 22))
shot("front-corner-right", *around(40, 22))
if "--track" in argv:
    shot("track", *around(-25, 20, d=dist * 1.5, tgt=target + Vector((0, -2.5, -0.3))))
if "--arm-drop" in argv:
    arm = objs["arm"]
    arm.rotation_mode = "XYZ"
    arm.rotation_euler.y = math.radians(-45)               # the free end (on -X) drops: go
    shot("arm-dropped", *around(0))
    shot("arm-dropped-corner", *around(-40, 22))
    shot("arm-dropped-back", *around(180))
    for spec in many("--closeup-dropped"):
        name, c, d, az, el = spec.split(":")
        shot("closeup-" + name, *around(float(az), float(el), d=float(d), tgt=Vector([float(x) for x in c.split(",")]), lens=50))
    arm.rotation_euler.y = 0
for spec in many("--closeup"):
    name, c, d, az, el = spec.split(":")
    shot("closeup-" + name, *around(float(az), float(el), d=float(d), tgt=Vector([float(x) for x in c.split(",")]), lens=50))

person = arg("--person")
if person and (not only or only == "with-person"):
    pv = [float(x) for x in person.split(",")]
    px, py, pr = pv[:3]
    pz = pv[3] if len(pv) > 3 else 0.0
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "assets", "models", "quaternius-universal-people", "peasant-man.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    arm_o = next(o for o in new if o.type == "ARMATURE")
    for o in new:
        if o.type == "MESH" and o.name == "Icosphere":
            bpy.data.objects.remove(o, do_unlink=True)
    arm_o.location = (px, py, pz)
    arm_o.rotation_euler.z = math.radians(pr)
    act = next((a for a in bpy.data.actions if a.name == "Idle_Loop"), None)
    if act:
        arm_o.animation_data_create()
        arm_o.animation_data.action = act
        sc.frame_set(0)
    shot("with-person", *around(-30, 12, d=dist * 1.1, tgt=target))
