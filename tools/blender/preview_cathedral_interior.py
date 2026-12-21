"""Lit preview renders of the cathedral's inside (docs/world/models/buildings/cathedral-interior.glb).

    blender --background --python tools/blender/preview_cathedral_interior.py -- [--only NAME] [--samples N] [--scale S]

Writes cathedral-interior-<view>.png into docs/world/models/buildings/previews/ (six views; see SHOTS), then
python tools/blender/contact_sheet.py cathedral-interior builds the sheet. The last view loads the exterior too, cut off at 9 m, to
show the walls and the inside together.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDINGS = os.path.normpath(os.path.join(HERE, "..", "..", "docs", "world", "models", "buildings"))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


glb = os.path.abspath(arg("--glb", os.path.join(BUILDINGS, "cathedral-interior.glb")))
outdir = os.path.abspath(arg("--outdir", os.path.join(BUILDINGS, "previews")))
only = arg("--only", None)
samples = int(arg("--samples", "48"))
scale = float(arg("--scale", "1.0"))
os.makedirs(outdir, exist_ok=True)

# name: (camera, target, lens mm, lights [(position, watts, colour)], needs the exterior)
WARM, COOL = (1.0, 0.86, 0.66), (0.80, 0.88, 1.0)
NAVE_LIGHTS = [((0, y, 9.0), 1100, WARM) for y in (-11.5, -6, 0, 6, 10)] + [((0, -11.0, 7.5), 300, COOL)]
SHOTS = {
    "nave-to-organ": ((0.0, 12.0, 1.7), (0.0, -13.2, 6.4), 19, NAVE_LIGHTS + [((0, 3.5, 9), 1000, WARM), ((0, 12, 3), 300, WARM)], False),
    "gallery-to-transept": ((-2.0, -10.1, 8.0), (3.35, 5.2, 4.4), 24,
                            NAVE_LIGHTS + [((4.9, 2.2, 5.5), 600, WARM), ((0, 3.5, 11), 1000, WARM), ((6, 3, 8), 700, WARM)], False),
    "transept-organ": ((4.9, 3.62, 4.25), (4.9, 5.2, 4.0), 21, [((4.9, 2.4, 7.5), 700, WARM), ((3.5, 2.0, 3.5), 250, WARM), ((7.5, 2.5, 5), 200, WARM), ((4.9, 3.0, 3.8), 150, WARM)], False),
    "bellows-room": ((-3.85, -10.0, 1.6), (-5.5, -12.4, 1.0), 17, [((-3.55, -12.2, 2.4), 260, (1.0, 0.72, 0.42)), ((-4.8, -11.2, 3.6), 90, WARM)], False),
    "behind-pipes": ((-2.1, -12.85, 8.1), (2.5, -12.6, 8.6), 14, [((-2.0, -12.8, 10.0), 500, WARM), ((0.5, -12.8, 7.5), 120, COOL), ((-2.6, -12.5, 8.2), 60, WARM)], False),
    "cutaway": ((-26.0, -30.0, 34.0), (0.0, -1.0, 4.0), 36, [], True),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
inner = [o for o in bpy.context.scene.objects]
sc = bpy.context.scene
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
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
lights = []


def clip_z(ob, z):
    """Cut a mesh object off above z (in world space)."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(ob.matrix_world)
    res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_outer=True)
    bm.transform(ob.matrix_world.inverted())
    bm.to_mesh(me)
    bm.free()


def add_light(pos, watts, col, kind="POINT"):
    l = bpy.data.lights.new("l", kind)
    l.energy = watts
    l.color = col
    if kind == "POINT":
        l.shadow_soft_size = 0.25
    ob = bpy.data.objects.new("l", l)
    ob.location = pos
    sc.collection.objects.link(ob)
    lights.append(ob)


for name, (loc, tgt, lens, lts, outer) in SHOTS.items():
    if only and only != name:
        continue
    for l in lights:
        bpy.data.objects.remove(l)
    lights.clear()
    extra = []
    if outer:
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(BUILDINGS, "cathedral-stone.glb"))
        extra = [o for o in bpy.context.scene.objects if o not in before]
        for o in extra:
            if o.type == "MESH":
                clip_z(o, 9.0)
        for o in inner:
            if o.type == "MESH" and o.name.split(".")[0] == "model":
                clip_z(o, 9.0)
        bg.inputs["Color"].default_value = (0.62, 0.72, 0.9, 1)
        bg.inputs["Strength"].default_value = 1.1
        sun = bpy.data.lights.new("sun", "SUN")
        sun.energy = 4.0
        so = bpy.data.objects.new("sun", sun)
        so.rotation_euler = (math.radians(40), 0, math.radians(35))
        sc.collection.objects.link(so)
        lights.append(so)
        bpy.ops.mesh.primitive_circle_add(vertices=64, radius=70, fill_type="NGON", location=(0, 0, -0.05))
        gm = bpy.data.materials.new("g")
        gm.use_nodes = True
        gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.2, 0.28, 0.1, 1)
        bpy.context.active_object.data.materials.append(gm)
        lights.append(bpy.context.active_object)
    else:
        bg.inputs["Color"].default_value = (0.5, 0.48, 0.45, 1)
        bg.inputs["Strength"].default_value = 0.55
        for (p, w, c) in lts:
            add_light(p, w, c)
    cam.location = loc
    d = Vector(tgt) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_start = 0.05
    sc.render.filepath = os.path.join(outdir, "cathedral-interior-%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", sc.render.filepath)
    for o in extra:
        bpy.data.objects.remove(o)
    if outer:
        for o in list(sc.objects):
            if o.type == "MESH" and o.name.startswith("Circle"):
                bpy.data.objects.remove(o)
