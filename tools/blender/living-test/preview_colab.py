"""Previews of a staged, rigged model (the Colab troll and villager): six lit angles at the idle pose, a face close-up, and one frame each of its clips.

    blender --background --python tools/blender/living-test/preview_colab.py -- --model X.glb --prefix OUT/name [--clips Walk_Loop:0,8,16,24;Attack:14,24;Hit:4;Death:36]
        [--samples 16] [--size 560] [--face-z 0.93]

Writes <prefix>-{front,front-3q,right-side,back,back-3q,face}.png (idle, frame 0) and <prefix>-clip-<n>.png (a 3/4 view each, in the order given).
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from mathutils import Vector
sys.argv.append("--use-scene")
import render6 as R
a = sys.argv[sys.argv.index("--") + 1:]
def arg(n, d=None): return a[a.index(n) + 1] if n in a else d
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(arg("--model")))
for o in list(bpy.data.objects):
    if o.type == "MESH" and not o.data.materials and "Icosphere" in o.name: bpy.data.objects.remove(o)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
ad = arm.animation_data
if ad:
    for t in ad.nla_tracks: t.mute = True
def play(name, frame):
    act = bpy.data.actions[name]; ad.action = act
    if act.slots: ad.action_slot = act.slots[0]
    bpy.context.scene.frame_set(int(float(frame))); bpy.context.view_layer.update()
prefix = os.path.abspath(arg("--prefix")); samples = int(arg("--samples", "16")); size = int(arg("--size", "560"))
ad.action = None
for pb in arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
# the six angles are the rest pose (standing, as built); the clips follow
bpy.context.view_layer.update()
R.setup_and_render(prefix, samples, size, head_frac=float(arg("--face-z", "0.93")))
sc = bpy.context.scene; cam = sc.camera
for spec in (arg("--detail", "") or "").split(";"):          # name,x,y,z,distance,azimuth : a close-up looking at that point
    if not spec: continue
    nm, x, y, z, d, az = spec.split(","); az = math.radians(float(az)); tgt = Vector((float(x), float(y), float(z))); d = float(d)
    cam.location = (tgt.x + math.sin(az) * d, tgt.y - math.cos(az) * d, tgt.z); cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    sun = bpy.data.objects.get("sun")                       # a view from behind (a name with 'back') is lit from behind, so the back is seen and not only its shadow
    if sun: sun.rotation_euler[2] = math.radians(35 + (180 if "back" in nm else 0))
    sc.render.filepath = f"{prefix}-{nm}.png"; bpy.ops.render.render(write_still=True)
    if sun: sun.rotation_euler[2] = math.radians(35)
n = 0
for spec in (arg("--clips", "") or "").split(";"):
    if not spec: continue
    name, frames = spec.split(":")
    for f in frames.split(","):
        play(name, f)
        az = math.radians(-40); d = 2.6 * 2.55 if False else 6.6; tgt = Vector((0, 0, 1.3))
        meshes = [o for o in sc.objects if o.type == "MESH" and o.name != "ground"]
        cam.location = (tgt.x + math.sin(az) * d, tgt.y - math.cos(az) * d, tgt.z + 0.35)
        cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{prefix}-clip-{n}-{name}-{f}.png"; bpy.ops.render.render(write_still=True); n += 1
