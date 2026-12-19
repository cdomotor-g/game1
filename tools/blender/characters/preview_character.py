"""Lit previews of a character GLB with its clips: stills at rest, a walk strip, a kneel, and the figure beside ranger-man.

    blender --background --python tools/blender/characters/preview_character.py -- [--glb PATH] [--name corin-vale] [--outdir DIR]
                                                                                    [--samples 24] [--only stills|walk|kneel|compare|swing|jog]

Writes <name>-front.png, -right.png, -back.png, -three-quarter.png, -walk-1..4.png, -kneel-1..2.png, -compare.png, -swing-1..2.png and -jog-1..2.png.
The staff (a node of its own, grip at the origin, along +Z in Blender) is held at the hand_r bone for the pictures, upright.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PEOPLE = os.path.join(ROOT, "assets", "models", "quaternius-universal-people")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


GLB = os.path.abspath(arg("--glb", os.path.join(PEOPLE, "corin-vale.glb")))
NAME = arg("--name", "corin-vale")
OUTDIR = os.path.abspath(arg("--outdir", os.path.join(HERE, "previews")))
SAMPLES = int(arg("--samples", "24"))
ONLY = arg("--only", None)
os.makedirs(OUTDIR, exist_ok=True)


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = 560, 760
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.70, 0.76, 0.84, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    sc.world = w
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 3.2
    sun.angle = math.radians(8)
    so = bpy.data.objects.new("sun", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(52), math.radians(8), math.radians(-35))
    fill = bpy.data.lights.new("fill", "SUN")
    fill.energy = 0.9
    fo = bpy.data.objects.new("fill", fill)
    sc.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(70), 0, math.radians(150))
    bpy.ops.mesh.primitive_plane_add(size=30)
    gr = bpy.context.active_object
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.36, 0.45, 0.25, 1)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    gr.data.materials.append(gm)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 60
    return sc, cam


def load(path, dx=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    for o in new:
        if o.type == "MESH":
            for m in o.data.materials:
                if m and m.use_nodes:
                    b = m.node_tree.nodes.get("Principled BSDF")
                    if b:
                        b.inputs["Roughness"].default_value = max(b.inputs["Roughness"].default_value, 0.8)
                        if "Specular IOR Level" in b.inputs:
                            b.inputs["Specular IOR Level"].default_value = 0.15
    for m in bpy.data.materials:
        if "Hair" in m.name and m.use_nodes and any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes):                  # the game multiplies the painted grey by the hair colour
            b = m.node_tree.nodes["Principled BSDF"]
            tex = next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
            mix = m.node_tree.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["B"].default_value = (0.30, 0.19, 0.11, 1.0)
            m.node_tree.links.new(tex.outputs["Color"], mix.inputs["A"])
            m.node_tree.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    staff = next((o for o in new if o.name.startswith("staff")), None)
    if dx:
        arm.location.x += dx
        if staff is not None:
            staff.location.x += dx
    return arm, staff, new


def pose(arm, action, frame):
    a = bpy.data.actions[action]
    arm.animation_data_create()
    arm.animation_data.action = a
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()


def hold(arm, staff, dx=0.0):
    if staff is None:
        return
    pb = arm.pose.bones["hand_r"]
    head = arm.matrix_world @ pb.head
    tail = arm.matrix_world @ pb.tail
    p = head + (tail - head) * 0.55
    staff.rotation_euler = (0, 0, 0)
    staff.location = (p.x, p.y, p.z)


def shoot(cam, name, loc, target, lens=60, res=None):
    sc = bpy.context.scene
    cam.location = loc
    cam.data.lens = lens
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(OUTDIR, f"{NAME}-{name}.png")
    bpy.ops.render.render(write_still=True)
    print("SAVED", sc.render.filepath)


def stills():
    sc, cam = fresh()
    arm, staff, _ = load(GLB)
    pose(arm, "Idle_Loop", 8)
    hold(arm, staff)
    ctr = (0, 0.02, 0.95)
    D = 4.6
    # front = glTF +Z = Blender -Y
    shoot(cam, "front", (0, -D, 1.0), ctr)
    shoot(cam, "right", (-D, 0, 1.0), ctr)
    shoot(cam, "back", (0, D, 1.0), ctr)
    a = math.radians(38)
    shoot(cam, "three-quarter", (-D * math.sin(a), -D * math.cos(a), 1.1), ctr)
    shoot(cam, "face", (-0.7, -1.25, 1.72), (0, 0.0, 1.62), lens=70, res=(560, 560))


def walk():
    sc, cam = fresh()
    arm, staff, _ = load(GLB)
    a = bpy.data.actions["Walk_Loop"]
    f0, f1 = int(a.frame_range[0]), int(a.frame_range[1])
    for i in range(4):
        pose(arm, "Walk_Loop", f0 + (f1 - f0) * i // 4)
        hold(arm, staff)
        shoot(cam, f"walk-{i + 1}", (-5.4, -1.2, 1.0), (0, 0.0, 0.95), res=(420, 640))


def kneel():
    sc, cam = fresh()
    arm, staff, _ = load(GLB)
    a = bpy.data.actions["Fixing_Kneeling"]
    f0, f1 = int(a.frame_range[0]), int(a.frame_range[1])
    for i, t in enumerate((0.3, 0.7)):
        pose(arm, "Fixing_Kneeling", int(f0 + (f1 - f0) * t))
        hold(arm, staff)
        staff.location.z = max(staff.location.z, 0.0)
        shoot(cam, f"kneel-{i + 1}", (-4.6, -2.0, 0.8), (0, 0.0, 0.7), res=(520, 560))
    shoot(cam, "kneel-3", (3.2, 3.2, 1.2), (0, 0.0, 0.7), res=(520, 560))


def action_strip(action, label, n=2):
    sc, cam = fresh()
    arm, staff, _ = load(GLB)
    a = bpy.data.actions[action]
    f0, f1 = int(a.frame_range[0]), int(a.frame_range[1])
    for i in range(n):
        pose(arm, action, f0 + (f1 - f0) * (i + 1) // (n + 1))
        hold(arm, staff)
        shoot(cam, f"{label}-{i + 1}", (-4.8, -2.4, 1.0), (0, 0.0, 0.95), res=(520, 640))


def compare():
    sc, cam = fresh()
    arm, staff, _ = load(GLB, dx=-0.55)
    arm2, _, _ = load(os.path.join(PEOPLE, "ranger-man.glb"), dx=0.55)
    pose(arm, "Idle_Loop", 8)
    pose(arm2, "Idle_Loop", 8)
    hold(arm, staff)
    shoot(cam, "compare", (0.6, -6.4, 1.0), (0, 0.0, 0.92), res=(900, 760))


if ONLY in (None, "stills"):
    stills()
if ONLY in (None, "walk"):
    walk()
if ONLY in (None, "kneel"):
    kneel()
if ONLY in (None, "jog"):
    action_strip("Jog_Fwd_Loop", "jog")
if ONLY in (None, "swing"):
    action_strip("Sword_Attack", "swing")
if ONLY in (None, "compare"):
    compare()
