"""Lit preview renders of the carriages and wagons and of each engine with its train. Blender, Cycles, a few seconds a picture.

    blender --background --python tools/blender/railway/cars_preview.py -- kind  --id goods-van [--loads] [--lit] [--samples 24]
    blender --background --python tools/blender/railway/cars_preview.py -- train --id reach-flyer [--samples 24]

kind: writes previews/<id>-{front,right-side,left-side,back,front-corner,back-corner,with-person}.jpg (the truck: also -empty and -load-<name>; --lit: also
-lit-right-side and -lit-back-corner, the glass and the lamps glowing at dusk). Looking at the vehicle's right side is from Blender -X, the side the town sees.
train: writes previews/train-<id>.jpg (a long right-side view), train-<id>-corner.jpg (a front corner), train-<id>-join.jpg (the join behind the engine), train-<id>-back-corner.jpg (the last vehicle's back corner).
Two rails lie under it for the eye (the preview's, not the model's).
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
STAGED = os.path.join(HERE, "staged")
OUT = os.path.join(HERE, "previews")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
mode = argv[0]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


vid = arg("--id")
samples = int(arg("--samples", "24"))
os.makedirs(OUT, exist_ok=True)

TRAINS = {
    "reach-flyer": [("mail-van", {}), ("carriage", {"tail_lamps": False}), ("carriage", {})],
    "steppe-hauler": [("goods-van", {}), ("goods-truck", {"load": "load_logs"}), ("guards-van", {})],
    "old-smoke": [("goods-truck", {"load": "load_coal"}), ("goods-van", {}), ("guards-van", {})],
}
LENGTH = {"goods-truck": 5.9, "goods-van": 5.9, "mail-van": 5.9, "guards-van": 5.4, "carriage": 8.0}


def fix_vertex_colours():
    """Blender reads a glTF's COLOR_0 bytes as sRGB; three.js reads them as linear: put each back as the linear value it was written as."""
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


sc = None
cam = cam_data = None
sun = None


def setup(dusk=False):
    global sc, cam, cam_data, sun
    sc = bpy.context.scene
    for m in bpy.data.materials:
        if m.use_nodes and "Principled BSDF" in m.node_tree.nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
    fix_vertex_colours()
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=80, fill_type="NGON", location=(0, 0, -0.01))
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
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"                      # the game uses no tone mapping; Khronos PBR Neutral took the colour out of dim faces
    sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    day(not dusk)


def day(is_day=True):
    bg = sc.world.node_tree.nodes["Background"]
    if is_day:
        bg.inputs["Color"].default_value = (0.66, 0.67, 0.70, 1)
        bg.inputs["Strength"].default_value = 1.1
        sun.data.energy = 2.6
    else:
        bg.inputs["Color"].default_value = (0.20, 0.23, 0.36, 1)
        bg.inputs["Strength"].default_value = 0.5
        sun.data.energy = 0.25


def track(y0, y1):
    mat = bpy.data.materials.new("track")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.17, 0.15, 0.13, 1)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(location=(sx * 0.75, (y0 + y1) / 2, -0.12), scale=(0.035, (y1 - y0) / 2, 0.12))
        bpy.context.active_object.data.materials.append(mat)
    y = y0 + 0.3
    while y < y1:
        bpy.ops.mesh.primitive_cube_add(location=(0, y, -0.24), scale=(1.25, 0.13, 0.06))
        bpy.context.active_object.data.materials.append(mat)
        y += 0.7


SUN_DAY = True


def face_sun(loc, tgt, shoulder=28.0, elev=52.0):
    """Turn the sun for this view so it stands behind the camera's left shoulder and well up: every face the picture is about is lit, none is photographed in shade."""
    d = Vector(tgt) - Vector(loc)
    h = math.atan2(d.y, d.x) + math.radians(shoulder)
    e = math.radians(elev)
    sun.rotation_euler = Vector((math.cos(h) * math.cos(e), math.sin(h) * math.cos(e), -math.sin(e))).to_track_quat("-Z", "Y").to_euler()


def shot(name, loc, tgt, lens=45, w=1200, h=800):
    sc.render.resolution_x, sc.render.resolution_y = w, h
    cam.location = loc
    cam_data.lens = lens
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    face_sun(loc, tgt)
    sc.render.filepath = os.path.join(OUT, name + ".jpg")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", sc.render.filepath)


def around(tgt, az_deg, el_deg, d, lens=45):
    """A camera d from tgt at azimuth az (0 = in front looking along +Y, 90 = off the +X side = the vehicle's LEFT, -90 = its RIGHT) and elevation el."""
    a, e = math.radians(az_deg), math.radians(el_deg)
    tgt = Vector(tgt)
    return tgt + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d, tgt, lens


def person(at, rot_deg):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "assets", "models", "quaternius-universal-people", "peasant-man.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    arm_o = next(o for o in new if o.type == "ARMATURE")
    for o in new:
        if o.type == "MESH" and o.name == "Icosphere":
            bpy.data.objects.remove(o, do_unlink=True)
    arm_o.location = at
    arm_o.rotation_euler.z = math.radians(rot_deg)
    act = next((a for a in bpy.data.actions if a.name == "Idle_Loop"), None)
    if act:
        arm_o.animation_data_create()
        arm_o.animation_data.action = act
        sc.frame_set(0)
    return new


def objs():
    return {o.name: o for o in bpy.data.objects}


def emissive(o, colour, strength):
    m = bpy.data.materials.new(o.name + "-glow")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = colour
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    o.data.materials.clear()
    o.data.materials.append(m)


def show_loads(O, which):
    for n, o in O.items():
        if n.startswith("load_"):
            o.hide_render = o.hide_viewport = (n != which)


# ------------------------------------------------------------------ one vehicle
def kind():
    L = LENGTH[vid]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(STAGED, vid + ".glb"))
    O = objs()
    setup()
    track(-1.5, L + 1.5)
    show_loads(O, None)
    tgt = (0, L / 2, 1.55)
    d = 7.5 + L * 1.05
    p = {"front": (0, 12), "right-side": (-90, 8), "left-side": (90, 8), "back": (180, 12), "front-corner": (-38, 20), "back-corner": (142, 20)}
    only = arg("--only")
    for name, (az, el) in p.items():
        if only and name != only:
            continue
        dd = d * (0.62 if name in ("front", "back") else 1.0)
        shot(f"{vid}-{name}", *around(tgt, az, el, dd))
    if vid == "goods-truck":
        shot(f"{vid}-empty", *around(tgt, -38, 24, d * 0.9))
        for n in [n for n in O if n.startswith("load_")]:
            show_loads(O, n)
            shot(f"{vid}-{n.replace('_', '-')}", *around(tgt, -38, 24, d * 0.9))
            shot(f"{vid}-{n.replace('_', '-')}-side", *around(tgt, -90, 6, d))
        show_loads(O, None)
    if "--lit" in argv:
        day(False)
        for n in ("glass",):
            if n in O:
                emissive(O[n], (1.0, 0.55, 0.20, 1), 1.8)
        for n in O:
            if n.startswith("tail_lamps"):
                emissive(O[n], (0.72, 0.05, 0.03, 1), 1.6)
        shot(f"{vid}-lit-right-side", *around(tgt, -90, 8, d))
        shot(f"{vid}-lit-back-corner", *around(tgt, 142, 20, d))
        day(True)
    pe = person((-2.6, L * 0.3, 0.0), -90)
    shot(f"{vid}-with-person", *around(tgt, -62, 12, d * 1.0))


# ------------------------------------------------------------------ an engine with its whole train
def train():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    eng_path = os.path.join(ROOT, "docs", "world", "models", "vehicles", vid + ".glb")
    bpy.ops.import_scene.gltf(filepath=eng_path)
    eng = [o for o in bpy.data.objects]
    ehitch = next(o for o in eng if o.name == "hitch_back")
    y = ehitch.location.y if ehitch.parent is None else ehitch.matrix_world.translation.y
    print("ENGINE", vid, "rear buffer face at", y)
    joins = [y]
    cars = []
    for idx, (cid, opts) in enumerate(TRAINS[vid]):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(STAGED, cid + ".glb"))
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            if o.parent is None:
                o.location.y += y
        for o in new:
            if o.name.startswith("load_"):
                o.hide_render = o.hide_viewport = o.name != opts.get("load")
            if o.name.startswith("tail_lamps") and (opts.get("tail_lamps") is False or idx != len(TRAINS[vid]) - 1):
                o.hide_render = o.hide_viewport = True
        cars.append((cid, y, new))
        y += LENGTH[cid]
        joins.append(y)
    end = y
    setup()
    track(-2, end + 2)
    mid = end / 2
    shot(f"train-{vid}", *around((0, mid, 1.5), -90, 4, end * 1.75 + 4, lens=50), w=1800, h=620)
    shot(f"train-{vid}-corner", *around((0, mid * 0.5, 1.6), -35, 14, end * 0.85 + 5, lens=40), w=1500, h=800)
    shot(f"train-{vid}-back-corner", *around((0, end - end * 0.22, 1.5), 142, 16, end * 0.5 + 6, lens=40), w=1500, h=800)
    j = joins[1]
    shot(f"train-{vid}-join", *around((-0.3, j, 1.1), -55, 14, 5.2, lens=50), w=1200, h=800)
    print("TRAIN", vid, "length", round(end, 2), [c[0] for c in cars])


if mode == "kind":
    kind()
else:
    train()
