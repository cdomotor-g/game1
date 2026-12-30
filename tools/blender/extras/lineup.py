"""Pictures of extras: any number of people side by side, each in a clip, whole figures or faces.

    ~/bv/bin/python tools/blender/bpy_run.py tools/blender/extras/lineup.py -- --out x.png a.glb b.glb ... [--faces] [--clip Idle_Loop] [--frame 8] [--turn 0] [--gap 0.8] [--width 1600] [--samples 12]
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "characters"))
argv = sys.argv[sys.argv.index("--") + 1:]


def opt(n, d):
    if n in argv:
        i = argv.index(n)
        v = argv[i + 1]
        del argv[i:i + 2]
        return type(d)(v)
    return d


out, clip, frame, turn, gap, width, samples = opt("--out", "lineup.png"), opt("--clip", "Idle_Loop"), opt("--frame", 8), opt("--turn", 0.0), opt("--gap", 0.80), opt("--width", 1600), opt("--samples", 4)
high = opt("--high", 0.0)
faces = "--faces" in argv
paths = [a for a in argv if a.endswith(".glb")]
sys.argv = ["blender", "--", "--only", "nothing", "--samples", str(samples), "--outdir", os.path.dirname(os.path.abspath(out))]
import preview_character as PC  # noqa: E402

PC.NAME = "x"
sc, cam = PC.fresh()
sc.cycles.use_denoising = True
heads = []
for i, p in enumerate(paths):
    had = set(bpy.data.actions)
    arm, staff, new = PC.load(p, 0)
    if staff is not None:
        staff.hide_render = True
    for o in new:
        if o.type == "MESH" and o is not staff and o.parent is None and not o.modifiers:
            o.hide_render = True
    arm.animation_data_create()
    a = next(a for a in bpy.data.actions if a not in had and a.name.split(".")[0].startswith(clip))
    arm.animation_data.action = a
    if a.slots:
        arm.animation_data.action_slot = a.slots[0]
    for tr in arm.animation_data.nla_tracks:
        tr.mute = True
    arm.rotation_mode = "XYZ"
    arm.rotation_euler[2] = math.radians(turn)
    arm.location.x = (i - (len(paths) - 1) / 2) * (0.42 if faces else gap)
sc.frame_set(frame)
bpy.context.view_layer.update()
sc.render.film_transparent = False
if faces:
    for ob in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
        h = (ob.matrix_world @ ob.pose.bones["Head"].matrix).translation
        ob.location.x += (round((ob.location.x) / 0.42 * 2) / 2 * 0.42) - h.x
        ob.location.z += 1.62 - h.z
        ob.location.y -= h.y
    w = 0.42 * len(paths)
    PC.OUTDIR, sc.render.resolution_x, sc.render.resolution_y = os.path.dirname(os.path.abspath(out)), width, int(width / w * 0.46)
    cam.data.type, cam.data.ortho_scale = "ORTHO", w
    cam.location, cam.rotation_euler = (0, -3, 1.72), (math.radians(89), 0, 0)
    cam.location.z = 1.70
else:
    w = gap * len(paths)
    sc.render.resolution_x, sc.render.resolution_y = width, int(width / w * 2.12)
    cam.data.type, cam.data.ortho_scale = "ORTHO", max(w, 2.12 * width / sc.render.resolution_y) if w > 2.12 else 2.12
    cam.location, cam.rotation_euler = (0, -5, 1.35), (math.radians(86), 0, 0)
    cam.location.z = 0.98 + 5 * math.tan(math.radians(4))
if high:
    from mathutils import Matrix
    c = Vector((0, 0, cam.location.z - 0.0))
    d = cam.location - c
    cam.location = c + Vector((0, -abs(d.y) * math.cos(math.radians(high)), abs(d.y) * math.sin(math.radians(high))))
    cam.rotation_euler = (math.radians(90 - high), 0, 0)
sc.render.filepath = os.path.abspath(out)
bpy.ops.render.render(write_still=True)
print("SAVED", out)
