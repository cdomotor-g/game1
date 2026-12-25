"""The fittings of a locomotive's cab: what the driver looks at and works (docs/world, `?drive=on`; tools/blender/vehicles/README.md).

One model for every engine: it stands at the engine's own `backhead` empty, at that empty's `scale`. Each thing that moves is a node of
its own with its origin on its pivot; `docs/js/drive.js` turns it, and how far is the node's own `a0`/`a1` (degrees), `slide` (metres) or
`fill`. Metres. As a train stands: facing Blender -Y, so the driver looks toward -Y, their right is -X; the backplate's face is Y = 0.

    /path/to/python tools/blender/vehicles/build_cab_fittings.py -- [--out file.glb]
"""
import json
import math
import os
import struct

import bpy
from mathutils import Vector

import train_kit as K
from train_kit import C, W, bh, BRASS, IRON, PAINT, STEEL, TIMBER, ROPE, Part, X, Y, Z, box, empty, lathe, tube, ycyl, zcyl

ENAMEL = STEEL                       # this model has no bright steel: that swatch is the white enamel of the dials
PLATE_R, PLATE_Z0 = 0.6, -1.4
DIALS = {"steam": (-0.27, 0.33, 0.145), "speed": (0.09, 0.42, 0.11)}      # x, z, radius
FIRE = (0.0, -0.55)
GLASS = (-0.5, -0.5, -0.12)          # x, bottom, top
REG = (0.0, 0.05)


def ring(P, cat, x, z, y, r, w, sides=20):
    """A round bar bent into a ring on the backplate."""
    n = sides
    pts = [Vector((x + r * math.cos(2 * math.pi * i / n), y, z + r * math.sin(2 * math.pi * i / n))) for i in range(n + 1)]
    tube(P, cat, pts, [w] * (n + 1), sides=6)


def handwheel(P, x, z, y, r=0.05):
    ycyl(P, BRASS, x, z, 0.02, y, 0.014, sides=6)
    P.tone = 0.95
    ring(P, PAINT, x, z, y, r, 0.009, sides=10)
    for a in (0.3, 0.3 + math.pi / 2):
        d = Vector((math.cos(a) * r, 0, math.sin(a) * r))
        tube(P, PAINT, [Vector((x, y, z)) - d, Vector((x, y, z)) + d], [0.007] * 2, sides=4)


def body(P):
    P.tone = 0.42
    # the backplate: round on top like the firebox behind it, straight below
    ycyl(P, IRON, 0, 0, -0.02, 0.03, PLATE_R, sides=28)
    box(P, IRON, (0, 0.0, PLATE_Z0 / 2), (2 * PLATE_R, 0.036, -PLATE_Z0))
    P.tone = 0.6
    for i in range(15):                                                            # the stay heads round its edge
        a = math.pi * i / 14
        ycyl(P, IRON, 0.545 * math.cos(a), 0.545 * math.sin(a), 0.03, 0.048, 0.018, sides=6, caps=(False, True))
    for z in (-0.18, -0.36, -0.54, -0.72, -0.9, -1.05):
        for s in (-1, 1):
            ycyl(P, IRON, s * 0.545, z, 0.03, 0.048, 0.018, sides=6, caps=(False, True))
    # the firehole: a heavy ring, a shelf to rest the shovel on, the rail the doors run on
    fx, fz = FIRE
    P.tone = 0.7
    ring(P, IRON, fx, fz, 0.045, 0.205, 0.028, sides=24)
    box(P, IRON, (fx, 0.12, fz - 0.24), (0.5, 0.2, 0.025))
    for dz in (0.2, -0.2):
        box(P, IRON, (fx, 0.075, fz + dz), (0.92, 0.02, 0.025))
    # the dials
    P.smooth = True
    for x, z, r in DIALS.values():
        P.tone = 0.95
        ycyl(P, BRASS, x, z, 0.03, 0.1, r + 0.022, sides=24, caps=(False, False), r1=r + 0.014)
        P.tone = 1.0
        ycyl(P, ENAMEL, x, z, 0.03, 0.085, r + 0.01, sides=24, caps=(False, True))
        P.tone = 0.95
        ring(P, BRASS, x, z, 0.1, r + 0.014, 0.012, sides=24)
        P.tone = 0.25
        for i in range(11):                                                       # the marks round the face, seven o'clock round to five
            a = math.radians(225 - 27 * i)
            k = 0.70 if i % 5 == 0 else 0.8
            c, s = math.cos(a), math.sin(a)
            tube(P, IRON, [Vector((x - r * k * c, 0.0875, z + r * k * s)), Vector((x - r * 0.95 * c, 0.0875, z + r * 0.95 * s))], [0.0045 if i % 5 else 0.0065] * 2, sides=4)
    # the steam gauge's red line: the last mark, where the safety valve lifts
    x, z, r = DIALS["steam"]
    P.tone = 1.0
    a = math.radians(225 - 27 * 9.2)
    tube(P, PAINT, [Vector((x - r * 0.62 * math.cos(a), 0.089, z + r * 0.62 * math.sin(a))), Vector((x - r * 0.97 * math.cos(a), 0.089, z + r * 0.97 * math.sin(a)))], [0.008] * 2, sides=4)
    # the water glass: a cock above, a cock below, a pale back plate to read it against
    gx, z0, z1 = GLASS
    P.tone = 0.9
    for z in (z0 - 0.02, z1 + 0.02):
        ycyl(P, BRASS, gx, z, 0.03, 0.12, 0.02, sides=8)
        zcyl(P, BRASS, gx, 0.1, z - 0.025, [(0, 0.026), (0.05, 0.026)], sides=10, caps=(True, True))
        tube(P, BRASS, [Vector((gx, 0.1, z)), Vector((gx - 0.07, 0.13, z - 0.03))], [0.008, 0.008], sides=5, caps=(False, True))
    P.tone = 1.0
    box(P, ENAMEL, (gx, 0.066, (z0 + z1) / 2), (0.075, 0.008, z1 - z0 - 0.03))
    P.tone = 0.3
    for i in range(5):
        box(P, IRON, (gx + 0.026, 0.071, z0 + 0.05 + i * (z1 - z0 - 0.1) / 4), (0.018, 0.004, 0.006))
    # the regulator's boss and its quadrant
    rx, rz = REG
    P.tone = 0.9
    ycyl(P, BRASS, rx, rz, 0.03, 0.12, 0.075, sides=16, r1=0.05)
    P.tone = 0.7
    pts = [Vector((rx - 0.3 * math.cos(math.radians(a)), 0.06, rz + 0.3 * math.sin(math.radians(a)))) for a in range(-52, 33, 7)]
    tube(P, BRASS, pts, [0.011] * len(pts), sides=5)
    # the steam fountain across the top, its valves, and the pipes that drop from it
    P.tone = 0.95
    lathe(P, BRASS, (-0.3, 0.09, 0.62), X, Y, [(0, 0.03, 0.03), (0.03, 0.045, 0.045), (0.57, 0.045, 0.045), (0.6, 0.03, 0.03)], sides=10, caps=(True, True))
    for i, x in enumerate((-0.18, 0.02, 0.2)):
        zcyl(P, BRASS, x, 0.09, 0.66, [(0, 0.022), (0.05, 0.016)], sides=8)
        P.tone = 0.95
        ringz(P, x, 0.09, 0.72, 0.045)
    P.tone = 0.8
    for k, (x0, x1) in enumerate(((0.26, 0.47), (0.2, 0.4))):
        q = [(x0, 0.1, 0.6), (x0 + 0.05, 0.11, 0.5 - 0.05 * k), (x1, 0.09, 0.36 - 0.06 * k), (x1, 0.08, 0.1), (x1, 0.08, -0.4), (x1, 0.08, -1.35)]
        tube(P, BRASS, [Vector(p) for p in q], [0.02 - 0.004 * k] * len(q), sides=7)
    q = [(-0.29, 0.1, 0.6), (-0.42, 0.1, 0.5), (-0.52, 0.09, 0.3), (-0.5, 0.08, 0.02), (-0.5, 0.1, -0.08)]
    tube(P, BRASS, [Vector(p) for p in q], [0.013] * len(q), sides=6)
    tube(P, BRASS, [Vector(p) for p in ((-0.27, 0.05, 0.18), (-0.27, 0.05, 0.1), (-0.4, 0.05, -0.02), (-0.4, 0.05, -1.35))], [0.009] * 4, sides=5)
    P.smooth = False
    # the injector: a brass body low on the fireman's side with its own wheel
    P.tone = 0.85
    zcyl(P, BRASS, 0.4, 0.13, -0.62, [(0, 0.03), (0.04, 0.05), (0.16, 0.05), (0.2, 0.03)], sides=10, caps=(True, True))
    handwheel(P, 0.4, -0.52, 0.24, 0.055)
    handwheel(P, 0.28, 0.12, 0.13, 0.05)
    # the warming shelf over the firehole, with the oil can standing in the heat
    P.tone = 0.8
    box(P, IRON, (0.12, 0.13, -0.24), (0.42, 0.17, 0.018))
    P.smooth = True
    P.tone = 0.95
    lathe(P, BRASS, (0.2, 0.14, -0.231), Z, X, [(0, 0.055, 0.055), (0.07, 0.055, 0.055), (0.12, 0.018, 0.018)], sides=12, caps=(True, True))
    tube(P, BRASS, [Vector((0.2, 0.14, -0.13)), Vector((0.12, 0.15, -0.06)), Vector((0.06, 0.15, -0.045))], [0.01, 0.007, 0.005], sides=5, caps=(False, True))
    P.smooth = False
    # the brake's column and the reverser's frame, on the driver's side
    P.tone = 0.6
    zcyl(P, IRON, -0.62, 0.36, -1.4, [(0, 0.05), (0.06, 0.03), (1.06, 0.028)], sides=10)
    P.tone = 0.9
    zcyl(P, BRASS, -0.62, 0.36, -0.34, [(0, 0.045), (0.07, 0.05), (0.1, 0.03)], sides=12, caps=(False, True))
    P.tone = 0.6
    pts = [Vector((-0.86, 0.34 + 0.36 * math.sin(math.radians(a)), -1.15 + 0.62 * math.cos(math.radians(a)))) for a in range(-34, 35, 8)]
    tube(P, IRON, pts, [0.014] * len(pts), sides=5)
    for a in (-34, 34):
        tube(P, IRON, [Vector((-0.86, 0.34 + 0.36 * math.sin(math.radians(a)), -1.15 + 0.62 * math.cos(math.radians(a)))), Vector((-0.86, 0.34 + 0.2 * math.sin(math.radians(a)), -1.4))], [0.014] * 2, sides=5)


def ringz(P, x, y, z, r):
    n = 10
    pts = [Vector((x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z)) for i in range(n + 1)]
    tube(P, PAINT, pts, [0.009] * (n + 1), sides=5)
    for a in (0.4, 0.4 + math.pi / 2):
        d = Vector((math.cos(a) * r, math.sin(a) * r, 0))
        tube(P, PAINT, [Vector((x, y, z)) - d, Vector((x, y, z)) + d], [0.007] * 2, sides=4)


def moving():
    """Each piece at rest with every angle at nought: name, its pivot, its props, how to draw it (round its own pivot)."""
    out = []

    def add(name, at, props, draw):
        P = Part(name)
        P.tone = 1.0
        draw(P)
        out.append(W.finish(P, at, props=props, built_at_origin=True) + (name,))

    def regulator(P):                                                              # lies to the driver's hand (-X) at nought
        P.tone = 0.8
        box(P, IRON, (-0.13, 0, 0), (0.42, 0.018, 0.04))
        P.tone = 0.95
        ycyl(P, BRASS, 0, 0, -0.015, 0.03, 0.045, sides=12)
        P.smooth = True
        lathe(P, PAINT, (-0.35, 0.0, 0), Y, X, [(0, 0.014, 0.014), (0.03, 0.022, 0.022), (0.1, 0.026, 0.026), (0.13, 0.016, 0.016)], sides=10, caps=(True, True))
    add("regulator", (REG[0], 0.135, REG[1]), {"a0": -48.0, "a1": 28.0}, regulator)

    def needle(r):
        def draw(P):
            P.tone = 0.18
            tube(P, IRON, [Vector((0, 0, -r * 0.22)), Vector((0, 0, r * 0.84))], [0.008, 0.002], sides=4, caps=(True, True))
            P.tone = 0.9
            ycyl(P, BRASS, 0, 0, -0.004, 0.01, 0.014, sides=10)
        return draw
    for k, (x, z, r) in DIALS.items():
        add("needle_" + k, (x, 0.094, z), {"a0": -135.0, "a1": 135.0}, needle(r))

    def brake(P):                                                                  # a brass handle flat over its column, swung from ahead to across
        P.tone = 0.95
        zcyl(P, BRASS, 0, 0, 0, [(0, 0.03), (0.04, 0.03)], sides=10, caps=(True, True))
        P.smooth = True
        tube(P, BRASS, [Vector(p) for p in ((0, 0, 0.02), (0, 0.1, 0.03), (0, 0.19, 0.05))], [0.014, 0.012, 0.012], sides=7)
        lathe(P, TIMBER, (0, 0.19, 0.035), Z, X, [(0, 0.016, 0.016), (0.05, 0.024, 0.024), (0.1, 0.014, 0.014)], sides=9, caps=(True, True))
    add("brake", (-0.62, 0.36, -0.24), {"a0": -62.0, "a1": 40.0}, brake)

    def reverser(P):
        P.tone = 0.75
        W.beam(P, IRON, Vector((0, 0, 0)), Vector((0, 0, 0.78)), 0.022, 0.05)
        P.tone = 0.95
        P.smooth = True
        lathe(P, BRASS, (0, 0, 0.76), Z, X, [(0, 0.018, 0.018), (0.05, 0.026, 0.026), (0.12, 0.022, 0.022), (0.14, 0.01, 0.01)], sides=9, caps=(True, True))
        P.smooth = False
        P.tone = 0.8
        tube(P, IRON, [Vector((0, 0.035, 0.5)), Vector((0, 0.05, 0.72)), Vector((0, 0.03, 0.84))], [0.007] * 3, sides=4)
    add("reverser", (-0.86, 0.34, -1.15), {"a0": -26.0, "a1": 26.0}, reverser)

    def whistle(P):                                                                # the cord, its wooden grip, from the roof
        P.tone = 0.8
        tube(P, ROPE if ROPE in W.TILE and "rope" in K.TILES else TIMBER, [Vector((0, 0, 0)), Vector((0, 0, 0.46))], [0.006] * 2, sides=5)
        P.smooth = True
        P.tone = 1.0
        lathe(P, PAINT, (-0.055, 0, 0), X, Y, [(0, 0.012, 0.012), (0.03, 0.017, 0.017), (0.08, 0.017, 0.017), (0.11, 0.012, 0.012)], sides=8, caps=(True, True))
    add("whistle", (-0.56, 0.42, 0.52), {"slide": -0.09}, whistle)

    def door(s):
        def draw(P):
            P.tone = 0.62
            box(P, IRON, (s * 0.1, 0, 0), (0.2, 0.022, 0.38))
            P.tone = 0.8
            for dz in (0.12, -0.12):
                box(P, IRON, (s * 0.1, 0.014, dz), (0.2, 0.012, 0.03))
            P.tone = 0.95
            tube(P, BRASS, [Vector((s * 0.05, 0.012, 0.05)), Vector((s * 0.05, 0.05, 0.03)), Vector((s * 0.05, 0.05, -0.03)), Vector((s * 0.05, 0.012, -0.05))], [0.009] * 4, sides=5)
        return draw
    for n, s in (("L", 1), ("R", -1)):
        add("door_" + n, (FIRE[0], 0.08, FIRE[1]), {"slide": s * 0.2}, door(s))

    def fire(P):
        P.tone = 1.0
        ycyl(P, PAINT, 0, 0, -0.002, 0.0, 0.2, sides=20)
    add("fire", (FIRE[0], 0.036, FIRE[1]), {}, fire)

    def water(P):                                                                  # one metre tall at a fill of 1: the page scales it to `fill` times the level
        P.tone = 0.8
        zcyl(P, PAINT, 0, 0, 0, [(0, 0.013), (1.0, 0.013)], sides=8, caps=(True, True))
    add("water", (GLASS[0], 0.1, GLASS[1]), {"fill": GLASS[2] - GLASS[1]}, water)

    def glass(P):
        P.tone = 1.0
        zcyl(P, ENAMEL, 0, 0, 0, [(0, 0.017), (GLASS[2] - GLASS[1], 0.017)], sides=10, caps=(False, False))
    add("glass", (GLASS[0], 0.1, GLASS[1]), {}, glass)
    return out


NODES = {"body", "regulator", "needle_steam", "needle_speed", "brake", "reverser", "whistle", "door_L", "door_R", "fire", "water", "glass"}


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.join(K.ROOT, "docs", "world", "models", "vehicles", "cab-fittings.glb")
    pal = K.prepare_palette("reach-flyer")
    pal["steel"] = {"dark": (0.72, 0.68, 0.58), "base": (0.88, 0.84, 0.74), "light": (0.95, 0.92, 0.83)}
    W.PAL.clear(); W.PAL.update(pal)
    W.TILE.update({PAINT: "paint", BRASS: "brass", STEEL: "steel"})
    W.REF.update({PAINT: 0.6, BRASS: 0.5, STEEL: 0.6})
    W.PALKEY.update({PAINT: "paint", BRASS: "brass", STEEL: "steel"})
    W.LOOK_K.update({"paint": 1.0, "brass": 1.0, "steel": 1.0})
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(K.TILES, W.SWATCHES)
    t = lambda key: tuple(pal[key]["light"])
    arr = C.atlas({"timber": lambda h, w: C.swatch_cell("timber", h, w, t("timber")), "iron": lambda h, w: C.swatch_cell("iron", h, w, t("iron")),
                   "paint": lambda h, w: K.polished(C.swatch_cell("iron", h, w, t("paint"))), "brass": lambda h, w: K.polished(C.swatch_cell("iron", h, w, t("brass"))),
                   "steel": lambda h, w: K.polished(K.polished(C.swatch_cell("iron", h, w, t("steel"))))})
    W.MAT.append(C._atlas_material("house", bh.make_image(arr))[0])
    P = Part("body")
    body(P)
    total = W.finish(P)[1] + sum(x[1] for x in moving())
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_apply=True, export_extras=True, export_texcoords=True, export_normals=True,
                              export_vertex_color="MATERIAL", export_materials="EXPORT", export_image_format="AUTO", export_jpeg_quality=82,
                              export_cameras=False, export_lights=False, export_animations=False)
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    data = open(out, "rb").read()
    j = json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])
    names = {n.get("name") for n in j["nodes"]}
    ok = NODES <= names and total < 8000 and len(data) < 1_000_000
    print("CAB_FITTINGS", "PASS" if ok else "FAIL", total, "triangles", round(len(data) / 1e6, 2), "MB", "missing", NODES - names)


main()
