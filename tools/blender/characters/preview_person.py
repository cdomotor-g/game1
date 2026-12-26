"""Previews of any person's GLB, to be looked at before anybody else sees them (README.md here says which sets, and what to look for).

    python tools/blender/bpy_run.py tools/blender/characters/preview_person.py -- --glb PATH --name corin-vale [--older PATH] [--outdir DIR] [--samples 24]
                                                                                    [--sets company,backs,moves,figure,faces,closeups,clips,game,versus]

  company   beside the peasant, the ranger and the woman ranger, all in the GAME'S light (docs/js/world.js: a hemisphere light, white over dark earth, 0.55, and
            a white sun, 0.5, from (30, 60, 20)): the set to judge size, colour and brightness by. Look at this one first.
  moves     every clip at four moments, from the front and from behind: where an arm or a knee comes through the clothes
  backs     every clip's middle, from behind and from both sides
  figure    front, both sides, back and three-quarter, on nothing, to lay beside the look sheet
  faces     the head from the front, both sides, three-quarter and behind
  closeups  eight places close up. They are aimed at Corin's things (hood, satchel, wraps): change them for another person's
  clips     every clip's middle, three-quarter
  versus    beside the round before (--older)
  game      the colour table's three passes (lit, flat, part map). Corin's atlas only: TILES below is his

Writes <outdir>/<name>-<view>.png; picture_sheet.py lays them out. villager_rebuild_sheet.py is Corin's own contact sheet, made from all the sets.
"""
import math
import os
import sys

import bpy

if "--" not in sys.argv:
    sys.argv.append("--")
sys.argv += ["--only", "none"]                         # preview_character.py renders nothing on import then
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import preview_character as P  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]


def one_sided():
    """Cycles draws both sides of everything. The game does not where a material is not double sided, so neither may the pictures"""
    for m in bpy.data.materials:
        if not (m.use_backface_culling and m.node_tree) or "one_sided" in m:
            continue
        m["one_sided"] = 1
        t = m.node_tree
        out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
        was = out.inputs[0].links[0].from_socket
        g, p, x, a, c = (t.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "LightPath", "MixShader", "Math", "BsdfTransparent"))
        a.operation = "MAXIMUM"                                                  # gone from behind, and it casts no shadow of its own
        t.links.new(g.outputs["Backfacing"], a.inputs[0])
        t.links.new(p.outputs["Is Shadow Ray"], a.inputs[1])
        t.links.new(a.outputs[0], x.inputs[0])
        t.links.new(was, x.inputs[1])
        t.links.new(c.outputs[0], x.inputs[2])
        t.links.new(x.outputs[0], out.inputs[0])


_load = P.load


def load(*a, **k):
    r = _load(*a, **k)
    one_sided()
    return r


P.load = load


def arg(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


GLB = os.path.abspath(arg("--glb", os.path.join(HERE, "staged", "living-test-villager-colab.glb")))
OLDER = os.path.abspath(arg("--older", os.path.join(os.environ.get("TEMP", "."), "villager-round6.glb")))       # the round before, to stand beside
SETS = arg("--sets", "company,moves,backs,figure,faces,closeups,clips,game,versus").split(",")                              # split them to run several at once
OUTDIR = os.path.abspath(arg("--outdir", os.path.join(HERE, "previews")))
NAME = arg("--name", "living-test-villager-colab")
P.NAME = NAME
P.OUTDIR = OUTDIR
P.SAMPLES = int(arg("--samples", "24"))
os.makedirs(OUTDIR, exist_ok=True)
CLIPS = ["Idle_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Fixing_Kneeling", "Sword_Attack", "Interact", "PickUp_Table"]


def head_mesh():
    """the head: the skinned mesh wearing the pack's head skin (MI_Superhero_...), whatever it is called"""
    return next(o for o in bpy.data.objects if o.type == "MESH" and ("Superhero" in o.name or any(m and "Superhero" in m.name for m in o.data.materials)))


def scene(transparent=False, ground=True):
    sc, cam = P.fresh()
    if not ground:
        bpy.data.objects.remove(bpy.data.objects["Plane"], do_unlink=True)
    sc.render.film_transparent = transparent
    return sc, cam


def figure_views():
    sc, cam = scene(transparent=True, ground=False)
    arm, staff, _ = P.load(GLB)
    P.pose(arm, "Idle_Loop", 8)
    P.hold(arm, staff)
    ctr, D = (0, 0.02, 0.95), 4.6
    P.shoot(cam, "front", (0, -D, 1.0), ctr, res=(560, 760))
    P.shoot(cam, "right", (-D, 0, 1.0), ctr, res=(560, 760))
    P.shoot(cam, "left", (D, 0, 1.0), ctr, res=(560, 760))
    P.shoot(cam, "back", (0, D, 1.0), ctr, res=(560, 760))
    a = math.radians(38)
    P.shoot(cam, "three-quarter", (-D * math.sin(a), -D * math.cos(a), 1.1), ctr, res=(560, 760))


def faces():
    sc, cam = scene(ground=False)
    sc.render.film_transparent = False
    arm, staff, _ = P.load(GLB)
    P.pose(arm, "Idle_Loop", 8)
    P.hold(arm, staff)
    import numpy as np
    dg = bpy.context.evaluated_depsgraph_get()
    hd = head_mesh().evaluated_get(dg)
    pts = np.array([(hd.matrix_world @ v.co)[:] for v in hd.data.vertices])
    up = pts[pts[:, 2] > pts[:, 2].max() - 0.20]                        # the head itself, not the neck
    c = (up.min(0) + up.max(0)) / 2
    print("HEAD_CENTRE", c)
    t, d = (c[0], c[1], c[2] - 0.02), 0.95
    P.shoot(cam, "face-front", (c[0], c[1] - d, c[2] - 0.01), t, lens=85, res=(560, 560))
    P.shoot(cam, "face-side", (c[0] - d, c[1], c[2] - 0.01), t, lens=85, res=(560, 560))
    P.shoot(cam, "face-left", (c[0] + d, c[1], c[2] - 0.01), t, lens=85, res=(560, 560))
    a = math.radians(40)
    P.shoot(cam, "face-three-quarter", (c[0] - d * math.sin(a), c[1] - d * math.cos(a), c[2] + 0.04), t, lens=85, res=(560, 560))
    P.shoot(cam, "face-back", (c[0], c[1] + d, c[2] + 0.02), (c[0], c[1], c[2] - 0.05), lens=85, res=(560, 560))


def clips():
    sc, cam = scene()
    arm, staff, _ = P.load(GLB)
    for c in CLIPS:
        a = bpy.data.actions[c]
        f0, f1 = int(a.frame_range[0]), int(a.frame_range[1])
        P.pose(arm, c, (f0 + f1) // 2 + (3 if c in ("Walk_Loop", "Jog_Fwd_Loop") else 0))
        P.hold(arm, staff)
        if staff is not None and staff.location.z < 0:
            staff.location.z = 0.0
        P.shoot(cam, "clip-" + c, (-4.8, -2.4, 1.0), (0, 0.0, 0.85), res=(420, 520))


def backs():
    """round 8: every clip from behind and from both sides, where the arms used to come through the cloak"""
    sc, cam = scene()
    arm, staff, _ = P.load(GLB)
    for c in CLIPS:
        a = bpy.data.actions[c]
        f0, f1 = int(a.frame_range[0]), int(a.frame_range[1])
        P.pose(arm, c, (f0 + f1) // 2 + (3 if c in ("Walk_Loop", "Jog_Fwd_Loop") else 0))
        if staff is not None:
            staff.hide_render = True
        for nm, at in (("back", (0.0, 5.4, 1.1)), ("right", (-5.4, 0.0, 1.1)), ("left", (5.4, 0.0, 1.1))):
            P.shoot(cam, "%s-%s" % (nm, c), at, (0, 0.05, 0.85), res=(380, 480))


def moves():
    """every clip at four moments, front and back: one frame of a clip hides the frame where the arm comes through"""
    sc, cam = scene()
    arm, staff, _ = P.load(GLB)
    for c in CLIPS:
        a = bpy.data.actions[c]
        f0, f1 = a.frame_range
        for k in range(4):
            P.pose(arm, c, int(round(f0 + (f1 - f0) * (k + 0.5) / 4)))
            P.hold(arm, staff)
            for nm, at in (("front", (-2.2, -4.9, 1.1)), ("back", (1.4, 5.2, 1.1))):
                P.shoot(cam, "move-%s-%s-%d" % (nm, c, k + 1), at, (0, 0.05, 0.95), lens=78, res=(300, 400))


def versus():
    sc, cam = scene()
    old, sold, _ = P.load(OLDER, dx=-0.55)              # loaded first: its clips keep their plain names; the new one's get ".001"
    new, snew, _ = P.load(GLB, dx=0.55)
    P.pose(old, "Idle_Loop", 8)
    P.pose(new, "Idle_Loop.001", 8)
    P.hold(old, sold)
    P.hold(new, snew)
    P.shoot(cam, "vs-older", (0.0, -6.4, 1.0), (0, 0.0, 0.92), res=(900, 760))
    P.shoot(cam, "vs-older-faces", (0.0, -3.0, 1.66), (0.0, 0.0, 1.66), lens=60, res=(900, 520))
    P.shoot(cam, "vs-older-back", (0.0, 6.4, 1.0), (0, 0.0, 0.92), res=(900, 760))


# ------------------------------------------------------------------ close-ups
def closeups():
    sc, cam = scene(ground=False)
    sc.render.film_transparent = False
    arm, staff, _ = P.load(GLB)
    P.pose(arm, "Idle_Loop", 8)
    P.hold(arm, staff)
    P.shoot(cam, "closeup-cloak-back", (0.55, 1.05, 1.34), (0.0, 0.10, 1.20), lens=60, res=(640, 640))        # the weave, the hood lying on the back, the patches
    P.shoot(cam, "closeup-hood", (-0.35, 0.75, 1.62), (0.0, 0.12, 1.46), lens=70, res=(640, 640))
    P.shoot(cam, "closeup-hem", (-0.9, 1.1, 0.55), (0.0, 0.1, 0.5), lens=60, res=(640, 640))                    # the ragged hem, dust and mud
    P.shoot(cam, "closeup-front-edge", (0.85, -0.95, 1.05), (0.22, -0.12, 1.0), lens=60, res=(640, 640))       # the clean, turned, stitched front edge
    P.shoot(cam, "closeup-leather", (-0.55, -1.15, 1.18), (-0.05, -0.1, 1.12), lens=60, res=(640, 640))         # waistcoat, belt, satchel
    P.shoot(cam, "closeup-satchel", (-0.95, -0.55, 1.05), (-0.25, -0.10, 1.0), lens=60, res=(640, 640))
    P.shoot(cam, "closeup-boots", (-1.0, -1.25, 0.40), (0.0, -0.02, 0.28), lens=55, res=(640, 640))
    P.shoot(cam, "closeup-boots-back", (1.0, 1.25, 0.40), (0.0, 0.0, 0.28), lens=55, res=(640, 640))


# ------------------------------------------------------------------ the game's light
TILES = {"linen": (0.0, 0.75, 0.5, 1.0), "vest": (0.5, 0.75, 1.0, 1.0), "breeches": (0.0, 0.5, 0.5, 0.75), "wrap": (0.5, 0.5, 1.0, 0.75),
         "boot": (0.5, 0.3125, 1.0, 0.5), "satchel": (0.5, 0.1875, 1.0, 0.3125), "scarf": (0.5, 0.0, 0.625, 0.1875), "staff": (0.625, 0.0, 0.75, 0.1875),
         "belt": (0.75, 0.0, 0.875, 0.1875), "paper": (0.875, 0.0, 1.0, 0.1875), "hood": (0.0, 0.0, 0.5, 0.5)}
PARTS = list(TILES) + ["cloak", "hair", "hands", "skinface", "eyes"]
ID_RGB = {n: (40 + 14 * i, 250 - 11 * i, (30 + 37 * i) % 256) for i, n in enumerate(PARTS)}   # distinct colours, one per part


def game_lights(sc):
    """world.js: HemisphereLight(0xffffff, 0x444033, 0.55) and DirectionalLight(0xffffff, 0.5) at (30, 60, 20) (three's y up, z toward the viewer = Blender -y).
    three's lights are not physical: diffuse = albedo x (hemisphere mix x 0.55 + sun x 0.5 x cos). In Blender that is a world gradient of radiance 0.55 (white above,
    0x444033 below) and a sun of strength 0.5 x pi."""
    for n in ("sun", "fill"):
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    w = sc.world
    nt = w.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_WORLD":
            nt.nodes.remove(n)
    out = nt.nodes["World Output"]
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0x44 / 255, 0x40 / 255, 0x33 / 255, 1)       # the ground colour (three uses these numbers as they are)
    mix.inputs["B"].default_value = (1, 1, 1, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1.0, 1.0
    nt.links.new(mr.outputs["Result"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.55
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    sun = bpy.data.lights.new("gsun", "SUN")
    sun.energy = 0.5 * math.pi
    sun.angle = math.radians(3)
    so = bpy.data.objects.new("gsun", sun)
    sc.collection.objects.link(so)
    from mathutils import Vector
    so.rotation_euler = Vector((30, -20, 60)).to_track_quat("Z", "Y").to_euler()       # +Z points at the sun, light travels down -Z
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"


def mat_flat(m, idrgb=None, id_image=None):
    """Turn a material into 'what colour is this paint': emission of its base colour (kept cutout alpha); for the ID pass the atlas is swapped for a flat-coloured
    copy read with nearest sampling, and the other materials get one colour each."""
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    out = nt.nodes.get("Material Output")
    if bsdf is None or out is None:
        return
    col_in = bsdf.inputs["Base Color"]
    src = col_in.links[0].from_socket if col_in.links else None
    emit = nt.nodes.new("ShaderNodeEmission")
    if idrgb is not None:
        # the ID colours are sRGB numbers: Standard view sends them out unchanged once linearised
        lin = lambda c: (c / 255) / 12.92 if c / 255 <= 0.04045 else (((c / 255) + 0.055) / 1.055) ** 2.4
        emit.inputs["Color"].default_value = tuple(lin(c) for c in idrgb) + (1,)
    elif src is not None:
        nt.links.new(src, emit.inputs["Color"])
    else:
        emit.inputs["Color"].default_value = col_in.default_value
    a_in = bsdf.inputs["Alpha"]
    if a_in.links:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(a_in.links[0].from_socket, mx.inputs["Fac"])
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(emit.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(emit.outputs[0], out.inputs["Surface"])


def id_atlas():
    """A 1024 px copy of the atlas laid out as flat tiles of ID colour."""
    import numpy as np
    img = bpy.data.images.new("id_atlas", 1024, 1024, alpha=False)
    arr = np.zeros((1024, 1024, 4), np.float32)
    arr[..., 3] = 1
    for n, (u0, v0, u1, v1) in TILES.items():
        arr[int(v0 * 1024):int(v1 * 1024), int(u0 * 1024):int(u1 * 1024), :3] = [c / 255 for c in ID_RGB[n]]
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(arr.ravel())
    img.update()
    return img


def game_scene(transparent=True, ground=True):
    sc, cam = scene(transparent=transparent, ground=ground)
    game_lights(sc)
    return sc, cam


def game_views():
    """front and back, lit (the game's light), flat (albedo) and as a part-ID map; plus the front/back lit on the plane for the look."""
    import numpy as np
    for mode in ("lit", "flat", "id"):
        sc, cam = game_scene(transparent=True, ground=False)
        if mode == "lit":
            P.NAME = NAME
        arm, staff, new = P.load(GLB)
        P.pose(arm, "Idle_Loop", 8)
        P.hold(arm, staff)
        if mode != "lit":
            sc.cycles.samples = 1
            sc.cycles.use_denoising = False
            sc.render.filter_size = 0.01
            idimg = id_atlas() if mode == "id" else None
            for m in bpy.data.materials:
                if not m.use_nodes or m.name in ("ground",):
                    continue
                if mode == "flat":
                    mat_flat(m)
                else:
                    nm = m.name
                    if nm.startswith("Corin_Atlas"):
                        tex = next((n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"), None)
                        if tex:
                            tex.image = idimg
                            tex.interpolation = "Closest"
                        mat_flat(m)
                    else:
                        part = "cloak" if "Cloak" in nm else "eyes" if "Eyes" in nm else "hands" if "Regular" in nm else "skinface" if "Superhero" in nm else "hair"
                        mat_flat(m, idrgb=ID_RGB[part])
        tag = {"lit": "game", "flat": "flat", "id": "id"}[mode]
        ctr, D = (0, 0.02, 0.95), 4.6
        P.shoot(cam, tag + "-front", (0, -D, 1.0), ctr, res=(560, 760))
        P.shoot(cam, tag + "-back", (0, D, 1.0), ctr, res=(560, 760))
        P.shoot(cam, tag + "-right", (-D, 0, 1.0), ctr, res=(560, 760))
    # a small legend of the ID colours for the sheet script
    import json
    with open(os.path.join(OUTDIR, "part-ids.json"), "w") as f:
        json.dump(ID_RGB, f)


def company():
    """In the game's own light beside people already in it: the peasant, the ranger and the woman ranger from docs/world/models/people/.
    Each stands in its idle (P.load tints their hair as the page does)."""
    PEOPLE = os.path.join(HERE, "..", "..", "..", "docs", "world", "models", "people")
    sc, cam = game_scene(transparent=False, ground=True)
    who = [(os.path.join(PEOPLE, "peasant-man.glb"), -0.95), (GLB, 0.0), (os.path.join(PEOPLE, "ranger-man.glb"), 0.95), (os.path.join(PEOPLE, "ranger-woman.glb"), 1.9)]
    for path, dx in who:
        before = set(bpy.data.actions)
        arm, staff, new = P.load(path, dx=dx)
        idle = next(a for a in bpy.data.actions if a not in before and a.name.startswith("Idle_Loop"))
        P.pose(arm, idle.name, 8)
        if staff is not None:
            P.hold(arm, staff)
    P.shoot(cam, "company", (0.45, -6.2, 1.25), (0.45, 0.0, 0.98), res=(1200, 760))
    P.shoot(cam, "company-back", (0.45, 6.2, 1.25), (0.45, 0.0, 0.98), res=(1200, 760))
    P.shoot(cam, "company-far", (-4.05, -12.5, 3.2), (0.45, 0.0, 0.9), res=(1000, 560))                              # about as far off as a player sees him
    P.shoot(cam, "company-heads", (0.45, -3.9, 1.66), (0.45, 0.0, 1.62), lens=52, res=(1000, 520))


RUN = {"figure": figure_views, "faces": faces, "closeups": closeups, "clips": clips, "backs": backs, "game": game_views, "versus": versus, "company": company, "moves": moves}
for n in SETS:
    if n != "versus" or os.path.exists(OLDER):
        RUN[n]()
