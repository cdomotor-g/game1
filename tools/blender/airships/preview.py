"""Lit preview renders of the airships, the mast and the hangar, alone or standing together.

    python tools/blender/airships/preview.py -- --put FILE[:x,y,z[:turn]] ... --prefix NAME [--samples 20] [--flat]
        [--pose PIECE:axis:degrees ...] [--slide PIECE:x,y,z ...] [--hide PIECE ...] [--person x,y,z,turn ...] [--lamp x,y,z,watts ...]
        --shot NAME:tx,ty,tz:dist:az:el[:lens[:w,h]] ... [--water]

--water paints the ground as the sea, for a boat. FILE is a name in staged/ (pilgrims-patience) or a path. az 0 is in front (looking along +Y), 90 off the +X side. Writes previews/<prefix>-<shot>.png.
The light is the game's own (docs/js/world.js: a hemisphere light and one sun, straight to sRGB), so a colour here is the colour the game will show. --flat shows the
paint alone: each surface's own colour with no light on it.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
one = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d
many = lambda n: [argv[i + 1] for i, a in enumerate(argv) if a == n]
nums = lambda s: [float(x) for x in s.split(",")]
prefix = one("--prefix")
outdir = os.path.join(HERE, "previews")
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for spec in many("--put"):
    f, *rest = spec.split(":")
    path = f if f.endswith(".glb") else os.path.join(HERE, "staged", f + ".glb")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    new = [o for o in bpy.data.objects if o not in before]
    if rest:
        m = Matrix.Translation(Vector(nums(rest[0]))) @ Matrix.Rotation(math.radians(float(rest[1]) if len(rest) > 1 else 0), 4, "Z")
        for o in new:
            if o.parent is None:
                o.matrix_world = m @ o.matrix_world
for m in bpy.data.materials:
    if m.use_nodes and "Principled BSDF" in m.node_tree.nodes:
        m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
for me in bpy.data.meshes:                                                      # Blender reads COLOR_0 bytes as sRGB, three.js as linear: put them back
    for ca in list(me.color_attributes):
        if ca.data_type != "BYTE_COLOR":
            continue
        name, n = ca.name, len(ca.data)
        buf = np.empty(n * 4, np.float32)
        ca.data.foreach_get("color", buf)
        c = buf.reshape(n, 4)
        rgb = np.clip(c[:, :3], 0, 1)
        c[:, :3] = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(rgb, 1 / 2.4) - 0.055)
        me.color_attributes.remove(ca)
        me.color_attributes.new(name, "FLOAT_COLOR", "CORNER").data.foreach_set("color", c.ravel())
for spec in many("--pose"):
    n, ax, deg = spec.split(":")
    o = bpy.data.objects[n]
    o.rotation_mode = "XYZ"
    setattr(o.rotation_euler, ax, getattr(o.rotation_euler, ax) + math.radians(float(deg)))
for spec in many("--slide"):
    n, d = spec.split(":")
    bpy.data.objects[n].location += Vector(nums(d))
for n in many("--hide"):
    for o in bpy.data.objects:
        if o.name.split(".")[0] == n:
            o.hide_render = True


def flat(name, col):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*col, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    return m


GZ, *GC = [float(q) for q in one("--ground", "-0.012,0.17,0.33,0.36" if "--water" in argv else "-0.012,0.36,0.34,0.27").split(",")]     # --ground z,r,g,b: water at 0, or the hard under a keel
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=160, fill_type="NGON", location=(0, 0, GZ))
bpy.context.active_object.data.materials.append(flat("ground", tuple(GC)))
bpy.context.active_object.visible_diffuse = False                                # the game's ground throws no light back and hides no sky


def game_lights():
    """world.js: HemisphereLight(0xffffff, 0x444033, 0.55) and DirectionalLight(0xffffff, 0.5) from (30, 60, 20) (three's y up, z toward the viewer = Blender -y): diffuse =
    paint x (sky-to-ground mix x 0.55 + sun x 0.5 x cos). Here: a world gradient of strength 0.55 and a sun of 0.5 x pi (../characters/preview_villager_rebuild.py)."""
    sc.world = bpy.data.worlds.new("sky")
    sc.world.use_nodes = True
    nt = sc.world.node_tree
    N, L = nt.nodes.new, nt.links.new
    bg = nt.nodes["Background"]
    tc, sep, mr, mix, lp, seen = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMapRange"), N("ShaderNodeMix"), N("ShaderNodeLightPath"), N("ShaderNodeMix")
    mix.data_type = seen.data_type = "RGBA"
    mix.inputs["A"].default_value, mix.inputs["B"].default_value = (0x44 / 255, 0x40 / 255, 0x33 / 255, 1), (1, 1, 1, 1)
    seen.inputs["B"].default_value = (1.05, 1.12, 1.16, 1)                       # what the camera sees behind the model: a pale sky, no part of the light
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1.0, 1.0
    L(tc.outputs["Generated"], sep.inputs["Vector"])
    L(sep.outputs["Z"], mr.inputs["Value"])
    L(mr.outputs["Result"], mix.inputs["Factor"])
    L(lp.outputs["Is Camera Ray"], seen.inputs["Factor"])
    L(mix.outputs["Result"], seen.inputs["A"])
    L(seen.outputs["Result"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.55
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 0.5 * math.pi, math.radians(3)
    sun.rotation_euler = Vector((30, -20, 60)).to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(sun)


game_lights()
if "--flat" in argv:
    for m in bpy.data.materials:
        nt = m.node_tree
        if not m.use_nodes or "Principled BSDF" not in nt.nodes or not nt.nodes["Principled BSDF"].inputs["Base Color"].links:
            continue
        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(nt.nodes["Principled BSDF"].inputs["Base Color"].links[0].from_socket, em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
for m in bpy.data.materials:                                                     # a one-sided pane is not there at all from behind, as in the game
    if m.use_backface_culling and m.name.startswith("glazing"):
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"]
        mix, back, clear = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeBsdfTransparent")
        face = out.links[0].from_socket
        nt.links.new(back.outputs["Backfacing"], mix.inputs[0])
        nt.links.new(face, mix.inputs[1])
        nt.links.new(clear.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out)
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = int(one("--samples", "20"))
sc.cycles.use_denoising = True
sc.render.threads_mode = "FIXED"
sc.render.threads = int(one("--threads", "4"))
sc.cycles.diffuse_bounces = 0                                                    # the game has no bounced light
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "PNG"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.clip_start = 0.05
sc.collection.objects.link(cam)
sc.camera = cam
for spec in many("--lamp"):                                                      # a soft lamp, for looking inside a building: x,y,z,watts
    lx, ly, lz, lw = (float(v) for v in spec.split(","))
    o = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
    o.data.energy, o.data.shadow_soft_size, o.location = lw, 1.0, (lx, ly, lz)
    sc.collection.objects.link(o)
for k, spec in enumerate(many("--person")):
    x, y, z, t = nums(spec)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "assets", "models", "quaternius-universal-people", "peasant-man.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    for o in new:
        if o.type == "MESH" and o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o, do_unlink=True)
    arm.location, arm.rotation_euler.z = (x, y, z), math.radians(t)
    act = next((a for a in bpy.data.actions if a.name.startswith("Idle_Loop")), None)
    if act:
        arm.animation_data_create()
        arm.animation_data.action = act
        sc.frame_set(0)
for spec in many("--shot"):
    p = spec.split(":")
    tgt, d, az, el = Vector(nums(p[1])), float(p[2]), math.radians(float(p[3])), math.radians(float(p[4]))
    lens = float(p[5]) if len(p) > 5 else 45
    w, h = (int(x) for x in nums(p[6])) if len(p) > 6 else (1200, 800)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    cam.location = tgt + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * d
    cam.data.lens = lens
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(outdir, "%s-%s.png" % (prefix, p[0]))
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", sc.render.filepath)
