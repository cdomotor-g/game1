"""Lit pictures of the ruined castle (build_ruin.py), in preview_castle.py's own light, with the game's plants round it.

    blender --background --python tools/blender/preview_ruin.py -- --glb PATH [--only NAME,NAME] [--samples N] [--scale S] [--outdir DIR]

Cameras are in the plan's frame: metres, x east, y up, z towards the gate. Each shot says what is shown: the chest's wall shut or taken down.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PLANTS = os.path.normpath(os.path.join(HERE, "..", "..", "docs", "world", "models", "plants"))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


glb, outdir = os.path.abspath(arg("--glb", "ruin.glb")), os.path.abspath(arg("--outdir", "."))
only, samples, scale = arg("--only", None), int(arg("--samples", "24")), float(arg("--scale", "1.0"))
os.makedirs(outdir, exist_ok=True)
P = lambda p: Vector((p[0], -p[2], p[1]))      # noqa: E731

SHOTS = {                                     # camera, target, lens mm, which (out, in or low), open
    "front": ((11, 3.4, 33), (-.6, 4.3, 2), 31, "out", False), "corner": ((-27, 9.5, 23), (-.6, 3.4, 0), 33, "out", False), "back": ((29, 12, -25), (.2, 5.0, .5), 34, "out", False),
    "air": ((-15, 27, 27), (-.4, 0, 1.2), 34, "out", False), "far": ((-16, 7, 62), (0, 4, 0), 36, "out", False),
    "hall": ((-6.7, 1.75, 3.4), (.9, 2.9, -2.6), 17, "out", False), "hall-back": ((.5, 1.9, -2.6), (-7, 1.4, 3.6), 17, "out", False),
    "kitchen": ((3.0, 1.75, 4.1), (4.2, 1.25, -4.4), 18, "in", False), "chamber": ((5.5, 6.3, -3.3), (2.7, 5.75, 3.2), 15, "in", False), "chamber-north": ((4.6, 6.2, 3.0), (3.4, 5.7, -4.4), 16, "in", False),
    "cellar": ((-6.6, -1.7, -.9), (1.0, -2.3, 1.5), 17, "low", False), "loose": ((-1.5, -2.0, 1.9), (1.0, -2.2, 1.1), 20, "low", False), "chest": ((-.75, -1.72, 1.5), (1.6, -2.85, 1.2), 22, "low", True),
}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
ob = bpy.data.objects
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.cycles.transparent_max_bounces = 48
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = int(1200 * scale), int(760 * scale)
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.62, 0.74, 0.92, 1)
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=200, fill_type="NGON", location=(0, 0, -0.93))
m = bpy.data.materials.new("g")
m.use_nodes = True
m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.20, 0.24, 0.07, 1)
plain = bpy.context.object
plain.data.materials.append(m)
d = bpy.data.lights.new("sun", "SUN")
d.energy, d.angle, d.color = 3.4, 0.02, (1, 0.93, 0.82)
o = ob.new("sun", d)
o.rotation_euler = (math.radians(48), 0, math.radians(-38))
sc.collection.objects.link(o)
lamps = []
for o in list(ob):
    if o.name.startswith(("flame_", "glim_")):
        d = bpy.data.lights.new("l", "POINT")
        f = o.name.startswith("flame_")
        d.energy, d.color, d.shadow_soft_size = (70 if f else 60 if "cellar" not in o.name else 150), ((1, 0.70, 0.40) if f else (0.8, 0.88, 1.0)), 0.25
        l = ob.new("l", d)
        l.location = o.matrix_world.translation
        sc.collection.objects.link(l)
        lamps.append(l)


INK = {                                       # the game tints its grey plant pictures (docs/js/floraform.js); these are near its colours
    "english-oak": dict(leaf=(.17, .23, .07), wood=(.30, .25, .20)), "silver-birch": dict(leaf=(.30, .35, .10), wood=(.80, .76, .70)), "hawthorn": dict(leaf=(.18, .25, .08), bloom=(.85, .82, .74), wood=(.28, .24, .19)),
    "stinging-nettle": dict(leaf=(.17, .26, .08), bloom=(.40, .42, .22)), "wild-oat": dict(leaf=(.52, .45, .21)), "creeping-thistle": dict(leaf=(.22, .28, .13), bloom=(.48, .26, .46)), "fireweed": dict(leaf=(.20, .28, .09), bloom=(.58, .16, .40)),
}


def ink(m, rgb, cut):
    """Their pictures keep the grey in red and the cut-out in green."""
    nt = m.node_tree
    tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    N = nt.nodes.new
    thin = N("ShaderNodeBsdfTranslucent")
    both = N("ShaderNodeMixShader")
    sep, mul, dif, clear, mix, gt = N("ShaderNodeSeparateColor"), N("ShaderNodeVectorMath"), N("ShaderNodeBsdfDiffuse"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"), N("ShaderNodeMath")
    mul.operation, gt.operation, gt.inputs[1].default_value = "SCALE", "GREATER_THAN", .147
    mul.inputs[0].default_value = [v * (1.9 if cut else 1.0) for v in rgb]
    L = nt.links.new
    L(tex.outputs["Color"], sep.inputs[0])
    L(sep.outputs[0], mul.inputs["Scale"])
    L(mul.outputs[0], dif.inputs["Color"])
    L(sep.outputs[1], gt.inputs[0])
    L(mul.outputs[0], thin.inputs["Color"])
    L(dif.outputs[0], both.inputs[1])
    L(thin.outputs[0], both.inputs[2])
    both.inputs[0].default_value = .45                                         # light comes through a leaf
    if cut:
        L(gt.outputs[0], mix.inputs[0])
        L(clear.outputs[0], mix.inputs[1])
        L(both.outputs[0], mix.inputs[2])
        L(mix.outputs[0], out.inputs["Surface"])
    else:
        L(dif.outputs[0], out.inputs["Surface"])


# ------------------------------------------------------------------ the game's own plants: [kind, x, y, z, how big, turn]
def plant(name, spots):
    had = set(ob)
    bpy.ops.import_scene.gltf(filepath=os.path.join(PLANTS, name + ".glb"))
    new = [o for o in ob if o not in had]
    kinds = {}
    for o in new:
        o.hide_render = True
        n = o.name.split(".")                                                  # 0.near.leaf: each plant is a metre high, in three shapes
        if o.type == "MESH" and n[1] == "near" and n[2] in INK[name]:
            ink(o.data.materials[0], INK[name][n[2]], n[2] != "wood")
            kinds.setdefault(n[0], []).append(o)
    for i, (x, y, z, k, t) in enumerate(spots):
        for src in kinds[sorted(kinds)[i % len(kinds)]]:
            c = src.copy()
            c.hide_render = False
            sc.collection.objects.link(c)
            c.matrix_world = Matrix.Translation(P((x, y, z))) @ Matrix.Rotation(t, 4, "Z") @ Matrix.Scale(k, 4)
    for o in new:                                                              # so the next plant's names are its own
        o.name = name + "." + o.name


r = random.Random(5)
land = lambda x, z: -.75 * max(0, min(1, (math.hypot(x, z * .92) - 13.5) / 13.5))       # noqa: E731
if "--bare" not in argv:
    plant("english-oak", [(-25, -.7, -10, 11, 1), (4, -.7, -29, 10, 2), (31, -.8, 5, 9, .4)])
    plant("silver-birch", [(-6.2, .0, -1.0, 6.5, 2.0), (-3, -.2, -19, 8, 1), (-27, -.7, 6, 8, 3)])
    plant("hawthorn", [(-14.2, -.1, -4.5, 3.6, 0), (13.6, -.1, 6.2, 3.2, 1), (-10.6, .0, -9.6, 3.0, 2), (-19.5, -.5, -7.5, 2.8, 4)])
    edge = [(x, z) for x, z in [(r.uniform(-16, 16), r.uniform(-13, 18)) for _ in range(900)] if (abs(x) > 8.9 or abs(z) > 6.1) and not (abs(x + 1.6) < 1.5 and z > 5)]
    near = [(x, z) for x, z in edge if (abs(x) < 10 and abs(z) < 7.4) or abs(x) > 14.6]
    plant("stinging-nettle", [(x, land(x, z), z, r.uniform(.5, .85), r.uniform(0, 6)) for x, z in near[:70]])
    plant("wild-oat", [(x, land(x, z), z, r.uniform(.5, .9), r.uniform(0, 6)) for x, z in edge[:190]])
    plant("creeping-thistle", [(x, land(x, z), z, r.uniform(.5, .8), r.uniform(0, 6)) for x, z in edge[190:225]])
    plant("fireweed", [(x, .02, z, r.uniform(.45, .7), r.uniform(0, 6)) for x, z in [(-6.0, 2.0), (-5.4, 1.5), (-6.4, 1.2), (-7.9, 7.1), (-9.9, 4.0), (-6.6, 6.6), (-4.2, 3.6)]])

cd = bpy.data.cameras.new("c")
cam = ob.new("c", cd)
cd.clip_start = .03
sc.collection.objects.link(cam)
sc.camera = cam
hand = bpy.data.lights.new("lantern", "POINT")                                # yours, held up beside you
hand.energy, hand.color, hand.shadow_soft_size = 38, (1, .78, .52), .08
lantern = ob.new("lantern", hand)
sc.collection.objects.link(lantern)
for name, (a, b, lens, where, opened) in SHOTS.items():
    if only and name not in only.split(","):
        continue
    cam.location = P(a)
    cam.rotation_euler = (P(b) - P(a)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    lantern.hide_render = where != "low"
    lantern.location = P((a[0] + .2, a[1] + .35, a[2] - .7) if name != "cellar" else (-4.9, -1.9, -1.2))
    plain.hide_render = where == "low"
    bg.inputs[1].default_value = .75
    for l in lamps:
        l.hide_render = where == "out"
    for n in ("opened", "chest", "lid"):
        ob[n].hide_render = not opened
    ob["shut"].hide_render = opened
    sc.view_settings.exposure = {"out": 0, "in": .35, "low": 1.0}[where]
    sc.render.filepath = os.path.join(outdir, f"ruin-{name}.png")
    bpy.ops.render.render(write_still=True)
