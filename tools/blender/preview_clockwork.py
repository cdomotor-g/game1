"""Lit pictures of the abandoned castle (build_clockwork.py), in preview_ruin.py's own light, with the game's plants round it.

    python3 tools/blender/bpy_run.py tools/blender/preview_clockwork.py -- --glb PATH [--only NAME,NAME] [--samples N] [--scale S] [--outdir DIR] [--bare]

Cameras are in the plan's frame: metres, x east, y up, z towards the gate. What moves is moved by the numbers the game moves it by (data/clockwork.json).
"""
import json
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


glb, outdir = os.path.abspath(arg("--glb", "clockwork.glb")), os.path.abspath(arg("--outdir", "."))
only, samples, scale = arg("--only", None), int(arg("--samples", "24")), float(arg("--scale", "1.0"))
os.makedirs(outdir, exist_ok=True)
P = lambda p: Vector((p[0], -p[2], p[1]))      # noqa: E731

SHOTS = {                                     # camera, target, lens mm, which (out or in), what has been done: "" nothing, "lift" the beam, "open" the gear door, "bird" it has gone home with them
    "front": ((12, 4.2, 40), (-.2, 5.2, 2), 34, "out", ""), "corner": ((32, 12, 27), (1.5, 5.0, 0), 34, "out", ""), "back": ((-26, 13, -31), (0, 5.5, -2), 34, "out", ""),
    "air": ((-17, 31, 34), (0, 1, 1), 34, "out", ""), "yard": ((-10, 1.9, 13.6), (1.5, 4.6, 3), 20, "out", ""),
    "hall": ((-.1, 1.75, 2.6), (-7.2, 1.3, -1.6), 17, "in", ""), "hall-back": ((-7.5, 1.8, -2.1), (.5, 1.3, 2.2), 17, "in", ""),
    "kitchen": ((2.2, 1.75, 2.6), (5.6, 1.3, -2.4), 17, "in", ""), "bedchamber": ((6.3, 5.95, 2.6), (2.6, 4.9, -2.0), 17, "in", ""),
    "gallery": ((-6.9, 1.7, -5.0), (.6, 1.2, -5.7), 19, "in", ""), "gallery-lifted": ((-6.9, 1.7, -5.0), (.6, 1.2, -5.7), 19, "in", "lift"),
    "door": ((-2.9, 1.65, -6.5), (.5, 1.25, -4.0), 19, "in", "lift"), "door-open": ((-2.9, 1.65, -6.5), (.5, 1.25, -4.0), 19, "in", "open"),
    "workshop": ((2.3, 1.75, -4.7), (6.0, 1.9, -10.6), 16, "in", "open"), "workshop-back": ((7.3, 1.9, -9.5), (2.8, 1.3, -4.4), 16, "in", "open"),
    "bench": ((4.9, 1.65, -8.7), (4.9, 1.1, -10.8), 20, "in", "open"), "bird": ((5.9, 1.45, -8.7), (5.9, 1.27, -9.45), 42, "in", "open"),
    "windmill": ((6.45, 1.35, -6.2), (6.5, 1.25, -7.7), 30, "in", "open"), "crane": ((3.3, 1.6, -5.4), (3.5, 1.3, -8.3), 22, "in", "open"),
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
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=200, fill_type="NGON", location=(0, 0, -0.08))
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
land = lambda x, z: -.08      # noqa: E731
if "--bare" not in argv:
    ring = [(a, 25 + 6 * r.random()) for a in (r.uniform(0, 6.28) for _ in range(46))]
    ring = [(q * math.cos(a), q * math.sin(a) * 1.08) for a, q in ring]
    ring = [(x, z) for x, z in ring if not (-9 < x - z * .28 < 7 and z > 0) and not (x > 12 and z > 12) and not (x < -12 and z < -14)]
    plant("english-oak", [(x, -.7, z, r.uniform(9, 14), r.uniform(0, 6)) for x, z in ring[::2]])
    plant("silver-birch", [(x, -.7, z, r.uniform(7, 10), r.uniform(0, 6)) for x, z in ring[1::2]] + [(-12.5, 0, 9.5, 7.5, 2)])
    plant("hawthorn", [(-18.2, -.1, -4.5, 3.4, 0), (18.6, -.1, 6.2, 3.2, 1), (-19, 0, 9.6, 3.0, 2), (12.6, 0, -11.5, 3.2, 4)])
    edge = [(x, z) for x, z in [(r.uniform(-20, 20), r.uniform(-19, 22)) for _ in range(1500)] if not (-9.4 < x < 9.5 and -12.4 < z < 4.5) and not (abs(x + 1.3) < 1.8 and z > 4) and not (abs(abs(x) - 15.4) < 1.0) and not (15.4 < z < 17.4) and not (-15.4 < z < -13.4) and math.hypot(x - 9.9, z - 4.9) > 2.9]
    plant("stinging-nettle", [(x, land(x, z), z, r.uniform(.5, .85), r.uniform(0, 6)) for x, z in edge[:60]])
    plant("wild-oat", [(x, land(x, z), z, r.uniform(.5, .9), r.uniform(0, 6)) for x, z in edge[60:330]])
    plant("creeping-thistle", [(x, land(x, z), z, r.uniform(.5, .8), r.uniform(0, 6)) for x, z in edge[330:365]])
    plant("fireweed", [(x, land(x, z), z, r.uniform(.5, .8), r.uniform(0, 6)) for x, z in edge[365:400]])

CLOCK = json.load(open(os.path.join(HERE, "..", "..", "data", "clockwork.json")))
MOVES, GEARS = CLOCK["moves"], CLOCK["gears"]


def turned(at, axis, deg, slide=(0, 0, 0)):
    a, x = P(at), P(axis)
    return Matrix.Translation(P(slide)) @ Matrix.Translation(a) @ Matrix.Rotation(math.radians(deg), 4, x) @ Matrix.Translation(-a)


REST = {n: ob[n].matrix_world.copy() for n in ("beam", "pole", "door", "sails", "arm") if n in ob}
LENT = []


def teeth(pins, crank=12):
    """Lend the gears out to the pins they stand on, each turned so that its teeth fall between its neighbour's (docs/js/clockwork.js train)."""
    for o in LENT:
        bpy.data.objects.remove(o)
    LENT.clear()
    on = [[GEARS["handle"]["at"], crank, 0.0]] + [[GEARS["posts"][p], T, None] for p, T in pins.items()] + [[GEARS["wheel"]["at"], 24, None]]
    todo = [on[0]]
    while todo:
        a = todo.pop(0)
        for g in on:
            if g[2] is None and abs(math.dist(a[0], g[0]) - (a[1] + g[1]) / 2) < .3:
                line, pitch = math.atan2(g[0][1] - a[0][1], g[0][0] - a[0][0]), 2 * math.pi / a[1]
                g[2] = line + math.pi + (((line - a[2]) % pitch) / pitch - .5) * 2 * math.pi / g[1]
                todo.append(g)
    b = MOVES["board"]
    for (x, y), T, ph in on:
        c = ob[f"g{T}"].copy()
        sc.collection.objects.link(c)
        c.hide_render = False
        mid, new = P((b["eastM"], b["upM"], b["z"])), P((b["eastM"] - x * b["m"], b["upM"] + y * b["m"], b["z"]))
        c.matrix_world = Matrix.Translation(new) @ Matrix.Rotation(ph or 0, 4, P((0, 0, -1))) @ Matrix.Translation(-mid) @ ob[f"g{T}"].matrix_world
        LENT.append(c)
    for T in (8, 12, 16, 20, 24):
        ob[f"g{T}"].hide_render = True

cd = bpy.data.cameras.new("c")
cam = ob.new("c", cd)
cd.clip_start = .03
sc.collection.objects.link(cam)
sc.camera = cam
for name, (a, b, lens, where, opened) in SHOTS.items():
    if only and name not in only.split(","):
        continue
    cam.location = P(a)
    cam.rotation_euler = (P(b) - P(a)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    for l in lamps:
        l.hide_render = where == "out"
    bg.inputs[1].default_value = .75
    for n, m in REST.items():
        ob[n].matrix_world = m
    if opened:
        v = MOVES["beam"]
        ob["beam"].matrix_world = turned(v["at"], v["axis"], v["liftDeg"]) @ REST["beam"]
        v = MOVES["pole"]
        ob["pole"].matrix_world = turned(v["at"], v["axis"], v["deg"], v["slide"]) @ REST["pole"]
    if opened == "open":
        v = MOVES["door"]
        ob["door"].matrix_world = turned(v["at"], (1, 0, 0), -math.degrees(v["roll"] / v["at"][1]), (0, 0, -v["roll"])) @ REST["door"]
    ob["prop"].hide_render = not opened
    teeth({"A": 8, "B": 16} if opened == "open" else {})
    sc.view_settings.exposure = {"out": 0, "in": .9}[where]
    sc.render.filepath = os.path.join(outdir, f"clockwork-{name}.png")
    bpy.ops.render.render(write_still=True)
