"""Pictures and a film of the farm animals, side by side at their true sizes.

    <python with bpy> preview_animals.py -- stills OUTDIR            each animal from the side, front, back and corner, its face, and the old one
    <python with bpy> preview_animals.py -- film OUTDIR PART PARTS [bull]   the film's frames, sheep and cow or bull and cow (share the work: run PARTS of these at once)
    <python with bpy> preview_animals.py -- join OUTDIR FILE.mp4     captions on the frames, then the film
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.normpath(os.path.join(HERE, "..", "..", "..", "docs", "world", "models", "animals"))
UNIT = {"sheep": 1.3 / 5.92, "cow": 2.1 / 8.07, "bull": 2.1 / 8.07}
FPS = 24
FILM = [("Standing", "Idle", "Idle", 2.2), ("Walking", "Walk", "Walk", 3.4), ("Running", "Run", "Gallop", 2.4), ("Grazing", "Idle", "Eating", 3.6), ("Down", "Death", "Death", 1.6)]


def bring(path, scale, at=(0, 0, 0), turn=0):
    before = set(bpy.data.objects)
    acts = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type == "MESH" and "Ico" in o.name:
            bpy.data.objects.remove(o)
    arm = next(o for o in bpy.data.objects if o not in before and o.type == "ARMATURE")
    for t in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(t)
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    e = bpy.data.objects.new("at", None)
    bpy.context.scene.collection.objects.link(e)
    root = arm
    while root.parent:
        root = root.parent
    root.parent = e
    e.scale = (scale,) * 3
    e.location = at
    e.rotation_euler = (0, 0, turn)
    return arm, {a.name.split("_Arm")[0].split(".")[0]: a for a in bpy.data.actions if a not in acts}


def stage(w, h, samples=16, threads=2):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    world = sc.world = bpy.data.worlds.new("w")
    world.use_nodes = True
    b = world.node_tree.nodes["Background"].inputs
    b[0].default_value, b[1].default_value = (.75, .82, .95, 1), .75
    sun = bpy.data.lights.new("s", "SUN")
    sun.energy, sun.angle, sun.color = 3.2, .05, (1, .95, .86)
    o = bpy.data.objects.new("s", sun)
    o.rotation_euler = (math.radians(48), 0, math.radians(35))
    sc.collection.objects.link(o)
    bpy.ops.mesh.primitive_plane_add(size=60)
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.22, .24, .11, 1)
    bpy.context.object.data.materials.append(m)
    c = bpy.data.cameras.new("c")
    c.lens = 70
    cam = sc.camera = bpy.data.objects.new("c", c)
    sc.collection.objects.link(cam)
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = samples, True
    r.threads_mode, r.threads = "FIXED", threads
    r.resolution_x, r.resolution_y = w, h
    r.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Khronos PBR Neutral"
    return sc, cam


def aim(cam, d, target, dist):
    d = Vector(d).normalized()
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def shoot(sc, path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def stills(out, which=None):
    for n in ("sheep", "cow", "bull"):
        if which and n != which:
            continue
        k = 1.0 if n == "sheep" else 1.62
        for kind, path in (("new", os.path.join(HERE, "staged", "animal-%s.glb" % n)), ("old", os.path.join(OLD, n + ".glb"))):
            sc, cam = stage(640, 520, 24)
            bring(path, UNIT[n])
            mid = (0, -0.12 * k, 0.47 * k)
            for v, d in (("side", (-1, 0, .06)), ("front", (0, -1, .08)), ("back", (0, 1, .1)), ("corner", (-.8, -1, .25))):
                if kind == "old" and v != "corner":
                    continue
                aim(cam, d, mid, 3.3 * k)
                shoot(sc, os.path.join(out, "%s-%s-%s.png" % (n, kind, v)))
            if kind == "new":
                aim(cam, (-.7, -1, .12), (0, -2.75 * UNIT[n], 3.5 * UNIT[n]) if n == "sheep" else (0, -4.1 * UNIT[n], 3.9 * UNIT[n]), 1.35 * k)
                shoot(sc, os.path.join(out, n + "-new-face.png"))


def film(out, part, parts, first="sheep"):
    sc, cam = stage(704, 396, 6, 1)
    sc.render.use_persistent_data = True
    bull = first == "bull"
    A = [bring(os.path.join(HERE, "staged", "animal-%s.glb" % first), UNIT[first], (-0.80 if bull else -0.72, -0.15, 0)),
         bring(os.path.join(HERE, "staged", "animal-cow.glb"), UNIT["cow"], (0.80 if bull else 0.62, 0.15, 0))]
    total = sum(int(s[3] * FPS) for s in FILM)
    f = 0
    for cap, a, b, secs in FILM:
        a = b if bull else a
        for i in range(int(secs * FPS)):
            if f % parts == part:
                for (arm, acts), name in zip(A, (a, b)):
                    act = acts[name]
                    if arm.animation_data.action != act:
                        arm.animation_data.action = act
                        if act.slots:
                            arm.animation_data.action_slot = act.slots[0]
                lens = [acts[n].frame_range[1] - acts[n].frame_range[0] for (_, acts), n in zip(A, (a, b))]
                # each animal keeps its own beat: the frame is set for one, then its pose is held while the other is set
                for (arm, acts), n, L in zip(A, (a, b), lens):
                    t = min(i, L) if cap == "Down" else i % L if cap != "Grazing" or n == "Idle" else i * 1.45 % L
                    ad = arm.animation_data
                    for o, _ in A:
                        o.animation_data.action_influence = 1
                    arm["t"] = t
                poses = []
                for arm, _ in A:
                    sc.frame_set(int(arm["t"]), subframe=arm["t"] % 1)
                    poses.append({p.name: p.matrix_basis.copy() for p in arm.pose.bones})
                keep = [arm.animation_data.action for arm, _ in A]
                for (arm, _), pose in zip(A, poses):
                    arm.animation_data.action = None
                    for p in arm.pose.bones:
                        p.matrix_basis = pose[p.name]
                ang = math.radians(-62 + 400 * f / total)
                aim(cam, (math.sin(ang), -math.cos(ang), 0.24), (0, -0.05, 0.56), 7.8 if bull else 7.0)
                shoot(sc, os.path.join(out, "f%04d.png" % f))
            f += 1


def join(out, path):
    from PIL import Image, ImageDraw, ImageFont
    fr = sorted(x for x in os.listdir(out) if x.startswith("f") and x.endswith(".png"))
    caps = [s[0] for s in FILM for _ in range(int(s[3] * FPS))]
    font = ImageFont.load_default(24)
    d = os.path.join(out, "cap")
    os.makedirs(d, exist_ok=True)
    for x, c in zip(fr, caps):
        im = Image.open(os.path.join(out, x)).convert("RGB")
        g = ImageDraw.Draw(im)
        g.text((24, im.height - 48), c, font=font, fill="white", stroke_width=3, stroke_fill=(40, 34, 26))
        im.save(os.path.join(d, x))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    se = sc.sequence_editor_create()
    st = (se.strips if hasattr(se, "strips") else se.sequences).new_image("f", os.path.join(d, fr[0]), 1, 1)
    for x in fr[1:]:
        st.elements.append(x)
    st.frame_final_duration = len(fr)
    sc.frame_start, sc.frame_end = 1, len(fr)
    r = sc.render
    r.fps, r.resolution_x, r.resolution_y = FPS, 704, 396
    sc.view_settings.view_transform = "Standard"
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
    r.filepath = path
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    os.makedirs(a[1], exist_ok=True)
    if a[0] == "stills":
        stills(*a[1:])
    elif a[0] == "film":
        film(a[1], int(a[2]), int(a[3]), *a[4:])
    else:
        join(a[1], a[2])
