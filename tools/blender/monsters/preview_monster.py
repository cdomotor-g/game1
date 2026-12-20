"""Lit preview renders of a monster's GLB (what the game will load), for the designer's look.

    blender --background --python tools/blender/monsters/preview_monster.py -- --glb PATH --prefix cinder-wolf
        [--pack assets/models/quaternius-animals/glTF/Wolf.gltf] [--outdir DIR] [--samples 32] [--scale 1.0] [--only NAME]

Writes <outdir>/<prefix>-<view>.png (default outdir tools/blender/monsters/previews/):
front, right-side, back, front-corner (idle), face and ribs close-ups, walk-1..4, attack-1..2, and vs-pack (the monster beside the pack
animal it started from, at the same scale). The animal faces Blender -Y; its right side is -X.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


glb = os.path.abspath(arg("--glb"))
prefix = arg("--prefix", "monster")
pack = arg("--pack")
outdir = os.path.abspath(arg("--outdir", os.path.join(HERE, "previews")))
samples = int(arg("--samples", "32"))
scale = float(arg("--scale", "1.0"))
only = arg("--only")
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def load(path):
    before = set(bpy.data.objects)
    if path.lower().endswith(".gltf") or path.lower().endswith(".glb"):
        bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next((o for o in new if o.type == "ARMATURE"), None)
    return new, arm


objs, arm = load(glb)
for o in objs:                                   # the pack's bone-shape icosphere is not part of the animal
    if o.type == "MESH" and not o.data.materials:
        bpy.data.objects.remove(o, do_unlink=True)
for m in bpy.data.materials:                      # preview only: no sky or ground reflection on the dark cards, so a tuft shows its own colour
    if m.use_nodes and "Principled BSDF" in m.node_tree.nodes:
        m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
def fix_vertex_colours():
    """Blender reads a glTF's COLOR_0 bytes as sRGB, so the preview came out darker and more saturated than the game: three.js reads
    them as linear. Put each byte colour back as the linear value it was written as (float colours store linear unchanged)."""
    import numpy as np
    for me in bpy.data.meshes:
        for ca in list(me.color_attributes):
            if ca.data_type != "BYTE_COLOR":
                continue
            name = ca.name
            n = len(ca.data)
            buf = np.empty(n * 4, np.float32)
            ca.data.foreach_get("color", buf)
            c = buf.reshape(n, 4)
            rgb = np.clip(c[:, :3], 0.0, 1.0)
            c[:, :3] = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(rgb, 1 / 2.4) - 0.055)
            me.color_attributes.remove(ca)
            fa = me.color_attributes.new(name, "FLOAT_COLOR", "CORNER")
            fa.data.foreach_set("color", c.ravel())


fix_vertex_colours()
actions = {a.name: a for a in bpy.data.actions}


def pose(armature, action, frame):
    if armature is None or action not in actions:
        return
    armature.animation_data_create()
    armature.animation_data.action = actions[action]
    sc.frame_set(int(frame))
    bpy.context.view_layer.update()


bpy.ops.mesh.primitive_circle_add(vertices=64, radius=60, fill_type="NGON", location=(0, 0, -0.01))
gm = bpy.data.materials.new("ground")
gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.36, 0.37, 0.32, 1)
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
bg.inputs["Color"].default_value = (0.58, 0.58, 0.60, 1)          # a soft, dusk-leaning sky so the glow shows
bg.inputs["Strength"].default_value = 0.7
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = arg("--denoise", "1") == "1"      # thin fur cards can pick up colour fringes from the denoiser at low samples
try:
    sc.view_settings.view_transform = "Khronos PBR Neutral"
except TypeError:
    sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "PNG"
cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam


def shot(name, loc, target, lens=38, w=1200, h=800):
    if only and name != only:
        return
    sc.render.resolution_x, sc.render.resolution_y = int(w * scale), int(h * scale)
    cam.location = loc
    cam_data.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(outdir, f"{prefix}-{name}.png")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", sc.render.filepath)


# camera sets, framed for each animal's size in the pack's own units (the wolf 5.3 long, the boar 10)
CAMS = {
    "wolf": dict(front=((0, -9.5, 2.5), (0, 0, 1.8), 50), side=((-10.8, 0.3, 2.1), (0, 0.3, 1.5), 50), back=((0, 10.5, 2.6), (0, 0, 1.8), 50),
                 corner=((-6.2, -7.4, 3.1), (0, -0.4, 1.5), 45), face=((-1.9, -5.0, 2.9), (0, -2.2, 2.0), 60),
                 detail=("ribs", (-3.7, -0.4, 2.2), (0, -0.45, 1.62), 60), vs=((-1.0, -12.5, 3.0), (3.0, 0, 1.5), 45), dx=6.0, attack=(0.31, 0.62)),
    "boar": dict(front=((0, -17.5, 3.6), (0, 0, 2.7), 50), side=((-19.5, -0.3, 3.3), (0, -0.3, 2.6), 50), back=((0, 17.5, 3.6), (0, 0, 2.7), 50),
                 corner=((-11.5, -12.5, 5.8), (0, -0.5, 2.6), 45), face=((-3.9, -9.8, 3.9), (0, -4.4, 2.7), 60),
                 detail=("plates", (-7.0, -1.8, 5.0), (-1.7, -1.0, 3.7), 55), vs=((-2.0, -21.0, 5.0), (5.0, 0, 2.6), 45), dx=10.0, attack=(0.4, 0.55)),
    "drake": dict(front=((0, -6.2, 0.9), (0, -0.4, 0.25), 50), side=((-6.6, 0.0, 0.8), (0, 0, 0.25), 50), back=((0, 6.2, 0.9), (0, 0.4, 0.25), 50),
                  corner=((-4.0, -4.4, 1.7), (0, 0, 0.2), 45), face=((-1.0, -2.8, 0.55), (0, -1.35, 0.2), 60),
                  detail=("scales", (-1.5, -0.6, 0.85), (0, 0, 0.25), 55), vs=((-4.2, -6.0, 1.9), (1.6, 0, 0.4), 42), dx=3.2, attack=(0.3, 0.5),
                  idle="Idle", walk="Slither", attack_clip="Attack"),
    "troll": dict(front=((0, -8.5, 1.5), (0, 0, 1.3), 50), side=((-9.5, 0.0, 1.5), (0, 0, 1.3), 50), back=((0, 8.5, 1.5), (0, 0, 1.3), 50),
                  corner=((-5.3, -6.0, 1.9), (0, 0, 1.3), 45), face=((-0.9, -3.0, 2.2), (0, 0, 2.0), 60),
                  detail=("roots", (-1.9, -2.2, 1.8), (0, 0, 1.6), 55), vs=((0.8, -9.0, 1.4), (1.0, 0, 1.2), 45), dx=2.1, attack=(0.45, 0.65),
                  idle="Idle_Loop", walk="Walk_Loop", attack_clip="Attack"),
    "wight": dict(front=((0, -5.3, 1.0), (0, 0, 0.95), 50), side=((-5.3, 0.0, 1.0), (0, 0, 0.95), 50), back=((0, 5.3, 1.0), (0, 0, 0.95), 50),
                  corner=((-3.5, -3.9, 1.3), (0, 0, 0.95), 45), face=((-0.55, -1.9, 1.8), (0, 0, 1.68), 60),
                  detail=("seams", (-1.5, -1.5, 1.35), (0, 0, 1.2), 55), vs=((0.5, -5.8, 1.0), (0.55, 0, 0.95), 45), dx=1.15, attack=(0.35, 0.62),
                  idle="Idle_Loop", walk="Walk_Loop", attack_clip="Sword_Attack"),
}
cfg = CAMS[arg("--cam", "wolf")]
if arg("--objscale") and arm is not None:                 # a monster modelled at its skeleton's size, shown at its true size
    f = float(arg("--objscale"))
    arm.scale = (f, f, f)
    bpy.context.view_layer.update()
IDLE, WALK, ATTACK = arg("--idle", cfg.get("idle", "Idle")), cfg.get("walk", "Walk"), cfg.get("attack_clip", "Attack")


def at(action, frac):
    a = actions.get(action)
    return a.frame_range[0] + frac * (a.frame_range[1] - a.frame_range[0]) if a else 0


pose(arm, IDLE, 0)
shot("front", *cfg["front"])
shot("right-side", *cfg["side"])
shot("back", *cfg["back"])
shot("front-corner", *cfg["corner"])
shot("face", *cfg["face"])
shot(cfg["detail"][0], *cfg["detail"][1:])
for i, fr in enumerate((0.0, 0.25, 0.5, 0.75), 1):
    pose(arm, WALK, at(WALK, fr))
    shot(f"walk-{i}", *cfg["side"], 900, 600)
for i, fr in enumerate(cfg["attack"], 1):
    pose(arm, ATTACK, at(ATTACK, fr))
    shot(f"attack-{i}", *cfg["side"], 900, 600)
pose(arm, IDLE, 0)
if pack and (not only or only == "vs-pack"):
    pobjs, parm = load(os.path.abspath(pack))
    for o in list(pobjs):
        if o.type == "MESH" and not o.data.materials:
            bpy.data.objects.remove(o, do_unlink=True)
            pobjs.remove(o)
    pf = 1.0
    if arg("--packlen"):                                         # scale the pack animal so its body is this long (metres)
        ms = [m for m in pobjs if m.type == "MESH"]
        ys = [(m.matrix_world @ Vector(c)).y for m in ms for c in m.bound_box]
        pf = float(arg("--packlen")) / max(1e-6, max(ys) - min(ys))
    for o in pobjs:
        if o.parent is None:
            o.location.x += cfg["dx"]
            o.scale = (pf,) * 3
    pose(parm, IDLE, 0)
    shot("vs-pack", *cfg["vs"])