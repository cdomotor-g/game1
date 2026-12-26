"""Lit preview renders of the exported house GLB (what the game will load).

    blender --background --python tools/blender/preview_house.py -- [--glb PATH] [--outdir DIR] [--engine cycles|eevee]

Writes front-corner.png, back-corner.png and close-up.png (1200 px wide).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDINGS = os.path.normpath(os.path.join(HERE, "..", "..", "docs", "world", "models", "buildings"))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


model = arg("--model", "house")           # house | hut: which building's shots, file and file-name prefix
FILES = {"house": ("house-timber-thatch.glb", ""), "hut": ("hut-log-thatch.glb", "hut-"),
         "well": ("well-stone.glb", "well-"), "market": ("market-pavilion.glb", "market-"), "farm": ("farm-longhouse.glb", "farm-"),
         "town-hall": ("town-hall-arcade.glb", "town-hall-"), "bakery": ("bakery-brick.glb", "bakery-"), "granary": ("granary-staddle.glb", "granary-"),
         "inn": ("inn-timber.glb", "inn-"), "smithy": ("smithy-stone.glb", "smithy-"), "trading-house": ("trading-house-brick.glb", "trading-house-"),
         "brick-house": ("brick-house-terrace.glb", "brick-house-"), "warehouse": ("warehouse-timber.glb", "warehouse-"), "guildhall": ("guildhall-timber.glb", "guildhall-"),
         "carpenter": ("carpenter-timber.glb", "carpenter-"), "shrine": ("shrine-canopy.glb", "shrine-"), "weaver": ("weaver-stone.glb", "weaver-"),
         "manor": ("manor-stone.glb", "manor-"), "watchtower": ("watchtower-stone.glb", "watchtower-"), "barracks": ("barracks-stone.glb", "barracks-"),
         "infirmary": ("infirmary-stone.glb", "infirmary-"), "brewery": ("brewery-brick.glb", "brewery-"), "dairy": ("dairy-stone.glb", "dairy-"),
         "mill": ("mill-stone.glb", "mill-"), "butcher": ("butcher-plaster.glb", "butcher-"), "tailor": ("tailor-brick.glb", "tailor-"),
         "bank": ("bank-stone.glb", "bank-"), "alchemist": ("alchemist-stone.glb", "alchemist-"), "embassy": ("embassy-stone.glb", "embassy-"),
         "sawmill": ("sawmill-timber.glb", "sawmill-"), "tannery": ("tannery-plaster.glb", "tannery-"), "winery": ("winery-stone.glb", "winery-"),
         "brickworks": ("brickworks-timber.glb", "brickworks-"), "glassworks": ("glassworks-stone.glb", "glassworks-"),
         "lumber-camp": ("lumber-camp-log.glb", "lumber-camp-"),
         "smelter": ("smelter-stone.glb", "smelter-"), "cathedral": ("cathedral-stone.glb", "cathedral-"),
         "sand-pit": ("sand-pit-planks.glb", "sand-pit-"), "mine": ("mine-hill.glb", "mine-"), "oil-derrick": ("oil-derrick-timber.glb", "oil-derrick-"),
         "charcoal-kiln": ("charcoal-kiln-timber.glb", "charcoal-kiln-"), "steelworks": ("steelworks-brick.glb", "steelworks-"),
         "rail-depot": ("rail-depot-brick.glb", "rail-depot-"),
         "quarry": ("quarry-stone.glb", "quarry-")}
# models that wait for the designer's word: tools/blender/staged/<id>.glb, previews beside them
STAGED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "staged")
WAITING = ("lighthouse", "observatory", "stables", "theatre")
FILES.update({m: (os.path.join(STAGED, m + ".glb"), m + "-") for m in WAITING})
glb = os.path.abspath(arg("--glb", os.path.join(BUILDINGS, FILES[model][0])))
prefix = FILES[model][1]
outdir = os.path.abspath(arg("--outdir", os.path.join(STAGED if model in WAITING else BUILDINGS, "previews")))
engine = arg("--engine", "cycles")
only = arg("--only", None)
samples = int(arg("--samples", "48"))
scale = float(arg("--scale", "1.0"))
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene

# ground: a big soft green disc
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=40, fill_type="NGON", location=(0, 0, -0.01))
ground = bpy.context.active_object
gm = bpy.data.materials.new("ground")
gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.26, 0.08, 1)
gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
ground.data.materials.append(gm)

# sun and sky
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 4.0
sun.data.angle = math.radians(4)
sun.rotation_euler = (math.radians(52), 0, math.radians(35))
sc.collection.objects.link(sun)
sc.world = bpy.data.worlds.new("sky")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.55, 0.70, 0.92, 1)
bg.inputs["Strength"].default_value = 0.9

if engine == "eevee":
    sc.render.engine = "BLENDER_EEVEE"
else:
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
try:
    sc.view_settings.view_transform = "Khronos PBR Neutral"
except TypeError:
    sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = int(1200 * scale), int(800 * scale)
sc.render.image_settings.file_format = "PNG"

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam

SHOTS = {
    "lighthouse": [
        ("front-corner", (15.0, -20.0, 9.0), (0.0, -0.2, 6.0), 38),
        ("back-corner", (-13.0, 21.0, 9.0), (0.0, 0.4, 6.0), 38),
        ("front", (0.0, -26.0, 6.0), (0.0, 0.0, 6.3), 38),
        ("right-side", (26.0, 0.0, 6.0), (0.0, 0.0, 6.3), 38),
        ("door", (2.6, -10.2, 2.4), (0.0, -4.0, 1.9), 40),
        ("lantern", (5.0, -7.0, 13.2), (0.0, 2.0, 10.9), 40),
    ],
    "observatory": [
        ("front-corner", (13.0, -17.5, 7.5), (0.0, -0.2, 3.6), 38),
        ("back-corner", (15.0, 16.0, 7.5), (0.0, 0.6, 3.8), 38),
        ("front", (0.0, -21.0, 4.0), (0.0, 0.0, 4.0), 40),
        ("right-side", (22.0, 0.4, 4.4), (0.0, 0.4, 4.0), 40),
        ("telescope", (7.5, 12.5, 9.5), (0.0, 4.6, 6.4), 42),
        ("door-and-star", (3.0, -12.4, 2.8), (0.0, -5.4, 2.1), 42),
    ],
    "stables": [
        ("front-corner", (13.0, -17.5, 6.5), (0.4, -0.6, 2.5), 38),
        ("back-corner", (-13.0, 17.5, 6.5), (0.0, 0.6, 2.5), 38),
        ("front", (0.0, -18.0, 3.0), (0.0, 0.0, 2.8), 40),
        ("right-side", (21.0, 0.0, 3.6), (0.0, 0.0, 2.7), 40),
        ("stalls", (9.0, -4.0, 2.6), (2.6, 0.6, 1.3), 42),
        ("back", (0.0, 18.0, 3.0), (0.0, 0.0, 2.8), 40),
    ],
    "theatre": [
        ("front-corner", (17.0, -23.0, 14.0), (0.0, -0.3, 4.0), 38),
        ("back-corner", (17.0, 23.0, 13.0), (0.0, 0.3, 4.2), 38),
        ("front", (0.0, -28.0, 9.0), (0.0, 0.0, 4.6), 38),
        ("right-side", (29.0, 0.0, 6.0), (0.0, 0.0, 4.6), 38),
        ("stage", (0.0, -13.0, 11.0), (0.0, 4.0, 3.6), 36),
        ("masks", (1.6, -12.8, 3.6), (0.0, -7.6, 2.9), 48),
    ],
    "cathedral": [
        ("front-corner", (30.0, -40.0, 14.0), (0.0, 0.0, 10.5), 42),
        ("back-corner", (-30.0, 42.0, 15.0), (0.0, 1.0, 9.5), 42),
        ("front", (0.0, -50.0, 12.0), (0.0, 0.0, 13.5), 36),
        ("right-side", (58.0, 1.0, 10.0), (0.0, 1.0, 11.0), 36),
        ("west-door", (3.0, -23.0, 3.2), (0.0, -14.0, 4.6), 42),
        ("rose-and-gable", (8.0, -27.0, 13.0), (0.0, -14.0, 11.0), 40),
        ("east-end", (0.0, 42.0, 7.0), (0.0, 12.0, 8.5), 40),
    ],
    # both models are centred on their footprint with the door on the gable end, which faces -Y (the camera's "front")
    "house": [
        ("front-corner", (11.0, -14.0, 6.5), (0.0, -0.5, 3.8), 38),
        ("back-corner", (-11.0, 15.0, 7.5), (0.0, 0.5, 3.8), 38),
        ("thatch-edge", (-5.2, -8.8, 4.6), (-2.4, -4.8, 5.2), 42),
        ("front-slope", (9.5, -4.5, 7.8), (2.0, -1.5, 6.2), 45),
        ("close-up", (-0.6, -8.3, 1.9), (0.0, -4.8, 1.3), 40),
        ("windows", (9.2, -2.0, 3.2), (2.2, -1.0, 3.0), 45),
    ],
    "hut": [
        ("front-corner", (8.2, -9.2, 4.3), (0.0, 0.0, 2.3), 38),
        ("back-corner", (-8.4, 9.6, 4.6), (0.0, 0.3, 2.2), 38),
        ("thatch-edge", (-3.8, -6.0, 2.9), (-2.2, -2.7, 2.0), 42),
        ("front-slope", (7.6, -2.0, 4.6), (1.8, -0.3, 3.2), 45),
        ("close-up", (-0.4, -5.2, 1.7), (0.0, -2.5, 1.3), 40),
        ("smoke-hole", (6.8, 4.2, 6.0), (1.2, 1.0, 4.3), 45),
        ("log-corners", (4.8, -5.0, 1.8), (2.0, -2.5, 1.3), 40),
        ("log-ends", (3.5, -3.9, 1.3), (2.1, -2.5, 1.05), 60),
        ("side-window", (7.4, -1.0, 2.0), (2.4, 0.0, 1.5), 40),
    ],
    "well": [
        ("front", (0.6, -8.0, 2.4), (0.9, 0.0, 1.7), 38),
        ("front-corner", (6.0, -6.5, 3.4), (0.9, 0.0, 1.5), 38),
        ("back-corner", (-5.5, 6.5, 3.4), (0.9, 0.0, 1.6), 38),
        ("right-side", (9.0, 0.3, 2.4), (0.6, 0.0, 1.6), 36),
        ("windlass", (3.2, -3.0, 2.3), (0.7, 0.0, 2.0), 48),
        ("trough", (4.8, -3.6, 1.2), (2.0, 0.0, 0.5), 45),
        ("roof", (2.5, -3.6, 4.4), (0.0, 0.0, 3.2), 42),
    ],
    "market": [
        ("front", (0.0, -13.0, 3.2), (0.0, 0.0, 2.5), 40),
        ("front-corner", (9.5, -11.0, 5.4), (0.0, 0.0, 2.4), 38),
        ("back-corner", (-9.5, 11.0, 5.4), (0.0, 0.0, 2.4), 38),
        ("right-side", (13.0, 0.0, 3.2), (0.0, 0.0, 2.5), 40),
        ("scale-and-bell", (2.8, -5.4, 2.6), (0.0, -1.9, 2.0), 50),
        ("tables", (0.6, -5.2, 2.0), (0.0, 0.3, 0.9), 45),
        ("roof", (7.0, -7.0, 7.8), (0.0, 0.0, 4.0), 40),
        ("pennant-and-sacks", (-4.5, -6.0, 2.6), (0.0, -2.2, 2.4), 45),
    ],
    "farm": [
        ("front", (0.0, -18.0, 3.4), (0.0, 0.0, 2.6), 38),
        ("front-corner", (14.0, -16.0, 7.0), (0.0, 0.0, 2.6), 38),
        ("back-corner", (-14.0, 16.0, 7.0), (0.0, 0.0, 2.6), 38),
        ("right-side", (18.5, 0.0, 3.6), (0.0, 0.0, 2.6), 40),
        ("left-side", (-18.5, 0.0, 3.6), (0.0, 0.0, 2.6), 40),
        ("wagon-doors", (7.4, 0.2, 2.0), (2.4, 0.0, 1.8), 42),
        ("wagon-gable", (9.0, -2.6, 6.2), (2.2, 0.0, 3.6), 42),
        ("thatch-edge", (-5.2, -9.6, 3.3), (-2.4, -5.9, 2.6), 42),
        ("ridge-rods", (7.0, -9.0, 8.0), (0.0, -1.0, 5.2), 40),
    ],
    "town-hall": [
        ("front-corner", (15.0, -19.0, 8.5), (0.0, -2.5, 3.8), 38),
        ("back-corner", (-14.0, 17.0, 9.0), (0.0, 0.0, 4.2), 38),
        ("front", (0.0, -27.0, 4.6), (0.0, -3.0, 3.9), 38),
        ("right-side", (24.0, 0.0, 4.8), (0.0, 0.0, 4.2), 40),
        ("stair-and-door", (6.5, -12.5, 5.2), (-0.5, -7.0, 3.4), 40),
        ("arcade", (8.5, -9.5, 1.7), (0.0, 0.5, 1.5), 40),
        ("bell-cote", (4.5, -4.5, 10.8), (0.0, 0.0, 9.0), 50),
        ("chimney", (-5.5, 12.0, 10.5), (0.0, 5.4, 8.6), 45),
    ],
    "bakery": [
        ("front-corner", (7.5, -9.5, 4.4), (0.6, 0.0, 1.8), 38),
        ("back-corner", (-7.0, 9.5, 4.6), (0.4, 0.4, 1.7), 38),
        ("front", (0.0, -11.5, 2.4), (0.4, 0.0, 1.8), 38),
        ("right-side", (11.5, 0.0, 2.6), (0.4, 0.0, 1.6), 38),
        ("oven", (1.5, 6.5, 1.5), (0.0, 2.6, 1.0), 40),
        ("lean-to", (6.0, -4.0, 1.8), (1.8, 0.4, 1.1), 42),
        ("roof-ridge", (4.2, -5.2, 5.4), (0.0, 0.5, 3.2), 45),
    ],
    "granary": [
        ("front-corner", (10.0, -13.0, 6.0), (0.0, 0.0, 2.8), 38),
        ("back-corner", (-9.5, 13.0, 6.2), (0.0, 0.0, 2.9), 38),
        ("front", (0.0, -15.0, 3.0), (0.0, 0.0, 2.8), 38),
        ("right-side", (16.0, 0.0, 3.2), (0.0, 0.0, 2.8), 38),
        ("staddle-stones", (6.0, -4.0, 0.6), (1.5, -0.8, 0.5), 42),
        ("door-and-ladder", (2.8, -8.0, 1.9), (0.0, -4.3, 1.5), 42),
        ("thatch-edge", (-4.5, -8.6, 3.6), (-2.2, -4.6, 3.6), 42),
    ],
    "inn": [
        ("front-corner", (11.0, -13.5, 7.0), (0.3, 0.0, 4.4), 38),
        ("back-corner", (-10.0, 13.5, 8.0), (0.0, 0.5, 4.8), 38),
        ("front", (0.0, -15.0, 3.8), (0.0, 0.0, 3.8), 38),
        ("right-side", (15.0, 0.0, 3.8), (0.0, 0.0, 3.8), 38),
        ("door-and-sign", (3.4, -7.0, 3.3), (0.0, -3.3, 2.6), 42),
        ("stable", (8.5, -1.0, 2.6), (3.0, 2.0, 1.3), 42),
        ("chimney", (-4.5, 9.5, 9.5), (0.0, 4.0, 8.0), 45),
        ("thatch-ridge", (4.5, -5.5, 10.0), (0.0, 0.0, 7.6), 45),
    ],
    "smithy": [
        ("front-corner", (9.0, -11.0, 4.6), (1.0, 0.0, 2.2), 38),
        ("back-corner", (-9.0, 11.0, 5.2), (0.0, 0.5, 2.4), 38),
        ("front", (0.0, -13.5, 2.6), (0.0, 0.0, 2.4), 38),
        ("right-side", (13.0, 0.0, 3.0), (0.5, 0.0, 2.2), 38),
        ("forge-doors", (2.4, -6.5, 1.8), (0.0, -3.0, 1.4), 42),
        ("chimney", (-5.0, 9.0, 6.4), (0.0, 3.4, 4.2), 45),
        ("yard", (10.0, -5.0, 3.2), (4.0, 0.0, 0.7), 42),
    ],
    "trading-house": [
        ("front-corner", (13.0, -13.5, 7.0), (0.0, 0.0, 3.4), 38),
        ("back-corner", (-13.0, 14.0, 7.5), (0.0, 0.0, 3.4), 38),
        ("front", (0.0, -19.0, 3.8), (0.0, 0.0, 3.6), 38),
        ("gable", (19.0, 0.0, 3.8), (0.0, 0.0, 3.8), 38),
        ("door-and-steps", (-4.0, -6.5, 1.8), (-3.5, -2.2, 1.3), 42),
        ("arch", (0.0, -7.5, 1.7), (0.0, 0.0, 1.5), 42),
        ("bay", (6.5, -6.5, 2.2), (3.5, -2.3, 1.5), 42),
        ("chimneys", (6.5, -5.0, 10.0), (4.2, 0.0, 7.8), 45),
    ],
    "brick-house": [
        ("front-corner", (12.0, -12.5, 6.5), (0.0, 0.0, 3.4), 38),
        ("back-corner", (-12.0, 13.0, 7.0), (0.0, 0.0, 3.4), 38),
        ("front", (0.0, -17.5, 3.6), (0.0, 0.0, 3.6), 38),
        ("gable", (17.5, 0.0, 3.8), (0.0, 0.0, 3.8), 38),
        ("doors-and-hoods", (-3.6, -6.0, 1.9), (-2.2, -2.2, 1.7), 42),
        ("chimneys", (6.5, -4.5, 10.0), (4.7, 0.0, 7.6), 45),
        ("back", (0.0, 17.5, 3.6), (0.0, 0.0, 3.6), 38),
    ],
    "warehouse": [
        ("front-corner", (13.0, -15.0, 7.0), (0.0, 0.0, 3.8), 38),
        ("back-corner", (-12.0, 14.0, 7.0), (0.0, 0.0, 3.8), 38),
        ("front", (0.0, -19.0, 4.2), (0.0, 0.0, 4.0), 38),
        ("long-side", (19.0, 0.0, 4.0), (0.0, 0.0, 3.8), 38),
        ("cart-doors", (3.2, -9.0, 2.2), (-0.5, -4.5, 1.8), 42),
        ("hoist", (3.5, -9.0, 8.2), (0.0, -4.6, 6.6), 42),
        ("crates", (4.5, -9.5, 2.6), (2.0, -5.6, 0.7), 45),
    ],
    "guildhall": [
        ("front-corner", (11.0, -14.0, 8.0), (0.5, 0.0, 4.6), 38),
        ("back-corner", (-11.5, 13.0, 9.0), (0.5, 0.0, 5.2), 38),
        ("front", (0.0, -18.0, 5.0), (0.0, 0.0, 5.0), 38),
        ("long-side", (18.5, 0.0, 5.0), (0.5, 0.0, 5.2), 38),
        ("porch-and-door", (5.0, -9.5, 2.6), (0.0, -4.2, 2.0), 42),
        ("tower", (-6.5, 9.0, 8.0), (0.0, 5.2, 7.2), 42),
        ("weathervane", (3.0, 7.0, 12.8), (0.0, 5.2, 11.2), 50),
        ("jetty", (5.5, -5.0, 2.0), (1.5, -2.0, 3.4), 45),
    ],
    "carpenter": [
        ("front-corner", (7.5, -9.0, 4.4), (0.3, 0.0, 1.8), 38),
        ("back-corner", (-7.0, 9.0, 4.6), (0.3, 0.0, 1.8), 38),
        ("front", (0.0, -11.0, 2.5), (0.0, 0.0, 1.9), 38),
        ("long-side", (11.0, 0.0, 2.8), (0.5, 0.0, 1.8), 38),
        ("open-doors", (2.8, -5.8, 1.8), (0.0, -2.4, 1.3), 42),
        ("lean-to", (7.0, 2.5, 1.8), (2.6, 1.4, 1.0), 42),
        ("staves", (-3.8, 6.0, 1.5), (0.5, 2.4, 0.7), 45),
    ],
    "shrine": [
        ("front-corner", (8.5, -9.5, 5.5), (0.0, 0.0, 2.4), 38),
        ("back-corner", (-8.5, 9.5, 5.5), (0.0, 0.0, 2.4), 38),
        ("front", (0.0, -12.0, 3.2), (0.0, 0.0, 2.3), 38),
        ("side", (12.0, 0.0, 3.2), (0.0, 0.0, 2.3), 38),
        ("standing-stone", (1.8, -6.0, 1.6), (0.0, 0.0, 1.2), 42),
        ("offerings", (0.6, -4.3, 1.5), (0.0, -1.3, 0.7), 50),
        ("roof-and-finial", (4.0, -5.0, 6.8), (0.0, 0.0, 4.2), 42),
    ],
    "weaver": [
        ("front-corner", (8.5, -10.0, 5.6), (0.8, 0.0, 3.4), 38),
        ("back-corner", (-8.0, 10.0, 6.0), (0.0, 0.0, 3.6), 38),
        ("front", (0.0, -13.0, 3.8), (0.0, 0.0, 3.6), 38),
        ("long-side", (13.0, 0.0, 4.0), (1.5, 0.0, 3.4), 38),
        ("window-band", (6.5, -1.0, 4.6), (2.0, 0.0, 4.3), 42),
        ("chimney", (-4.0, 8.0, 9.0), (0.0, 2.8, 7.8), 45),
        ("tenter-frame", (8.5, -4.5, 2.4), (3.4, 0.0, 1.5), 42),
    ],
    "manor": [
        ("front-corner", (14.0, -17.0, 9.0), (0.0, 0.0, 4.5), 38),
        ("back-corner", (-14.0, 17.0, 9.0), (0.0, 0.0, 4.5), 38),
        ("front", (0.0, -22.0, 5.0), (0.0, 0.0, 4.6), 38),
        ("right-end", (22.0, 0.0, 5.0), (0.0, 0.0, 4.6), 38),
        ("back", (0.0, 22.0, 5.0), (0.0, 0.0, 4.6), 38),
        ("porch", (3.2, -7.5, 2.6), (0.0, -3.4, 2.0), 42),
        ("kitchen-wing", (11.0, 9.0, 3.8), (3.2, 4.2, 2.0), 40),
        ("garden", (-1.0, 12.5, 4.5), (-3.2, 4.6, 0.6), 40),
    ],
    "watchtower": [
        ("front-corner", (19.0, -23.0, 14.0), (0.0, 0.0, 7.4), 38),
        ("back-corner", (-19.0, 23.0, 14.0), (0.0, 0.0, 7.4), 38),
        ("front", (0.0, -24.0, 8.0), (0.0, 0.0, 7.4), 38),
        ("right-side", (24.0, 0.0, 8.0), (0.0, 0.0, 7.4), 38),
        ("back", (0.0, 24.0, 8.0), (0.0, 0.0, 7.4), 38),
        ("bell-frame", (4.5, -5.5, 17.0), (0.0, 0.0, 14.2), 45),
        ("door", (2.6, -6.0, 1.8), (0.0, -2.0, 1.4), 42),
    ],
    "barracks": [
        ("front-corner", (10.0, -13.0, 7.0), (0.0, -1.5, 3.0), 38),
        ("back-corner", (-10.0, 11.0, 7.0), (0.0, 0.0, 3.4), 38),
        ("front", (0.0, -17.0, 4.0), (0.0, -1.5, 3.2), 38),
        ("end", (16.0, 0.0, 4.0), (0.0, 0.0, 3.4), 38),
        ("back", (0.0, 14.0, 4.0), (0.0, 0.0, 3.4), 38),
        ("yard-and-gate", (6.0, -11.5, 3.2), (0.0, -5.0, 0.8), 42),
        ("spear-rack", (-0.5, -8.0, 1.6), (-2.4, -5.0, 0.8), 45),
        ("practice-post", (5.5, -8.0, 1.8), (2.2, -5.6, 0.9), 45),
    ],
    "infirmary": [
        ("front-corner", (11.0, -14.0, 6.0), (1.0, -1.0, 1.8), 38),
        ("back-corner", (-9.0, 12.0, 6.0), (0.5, 1.0, 1.8), 38),
        ("front", (0.0, -15.5, 3.2), (0.0, -1.0, 2.0), 38),
        ("right-side", (15.0, 0.0, 3.4), (1.2, 0.0, 1.8), 38),
        ("back", (0.0, 15.5, 3.2), (0.0, 1.0, 2.0), 38),
        ("porch", (3.6, -8.8, 2.4), (0.0, -4.0, 1.4), 42),
        ("herb-garden", (8.5, -4.5, 4.0), (3.0, -0.8, 0.4), 45),
    ],
    "brewery": [
        ("front-corner", (11.0, -13.0, 7.0), (1.0, -0.5, 3.4), 38),
        ("back-corner", (-9.0, 12.0, 7.0), (0.5, 0.5, 3.4), 38),
        ("front", (0.0, -15.0, 4.0), (0.0, -0.5, 3.8), 38),
        ("right-side", (15.0, 0.0, 4.2), (1.2, 0.0, 3.4), 38),
        ("back", (0.0, 15.0, 4.0), (0.0, 0.5, 3.8), 38),
        ("cupola", (5.5, -4.5, 10.5), (0.0, 0.0, 8.2), 45),
        ("doorway-and-tun", (2.2, -8.5, 1.9), (0.0, -3.6, 1.5), 42),
        ("ramp-and-barrels", (8.0, -3.5, 2.8), (3.0, -0.5, 0.6), 45),
    ],
    "mill": [
        ("front-corner", (11.0, -12.0, 6.5), (1.0, 0.0, 2.8), 38),
        ("back-corner", (-10.0, 11.0, 6.5), (0.5, 0.0, 2.8), 38),
        ("front", (0.0, -14.5, 3.4), (0.0, 0.0, 3.0), 38),
        ("right-side", (15.5, 0.0, 3.2), (1.0, 0.0, 2.8), 38),
        ("back", (0.0, 14.5, 3.4), (0.0, 0.0, 3.0), 38),
        ("wheel-and-channel", (8.5, -5.0, 2.6), (2.4, 0.3, 1.8), 45),
        ("hoist-and-loading-door", (-3.5, -8.0, 5.8), (0.0, -3.0, 4.4), 42),
    ],
    "butcher": [
        ("front-corner", (8.5, -10.5, 4.4), (0.3, 0.0, 1.8), 38),
        ("back-corner", (-8.0, 9.5, 4.4), (0.3, 0.0, 1.8), 38),
        ("front", (0.0, -11.5, 2.6), (0.0, 0.0, 2.0), 38),
        ("right-side", (13.0, 0.0, 2.6), (0.0, 0.0, 2.0), 38),
        ("back", (0.0, 11.5, 2.6), (0.0, 0.0, 2.2), 38),
        ("doorway", (2.4, -5.8, 2.1), (0.0, -2.4, 1.4), 45),
        ("hide-frame", (8.0, -1.5, 2.6), (1.8, -1.0, 1.3), 42),
    ],
    "tailor": [
        ("front-corner", (10.0, -11.5, 5.6), (0.3, 0.0, 3.0), 38),
        ("back-corner", (-9.5, 10.5, 5.6), (0.3, 0.0, 3.0), 38),
        ("front", (0.0, -14.0, 3.6), (0.0, 0.0, 3.3), 38),
        ("right-side", (15.0, 0.0, 3.4), (0.0, 0.0, 3.3), 38),
        ("back", (0.0, 14.0, 3.6), (0.0, 0.0, 3.3), 38),
        ("shop-window", (8.0, -2.5, 2.2), (1.8, -0.9, 1.4), 45),
        ("jetty", (5.0, -7.0, 2.2), (0.5, -2.0, 2.6), 42),
    ],
    "bank": [
        ("front-corner", (9.5, -11.0, 6.0), (0.0, 1.5, 2.6), 38),
        ("back-corner", (-10.0, 13.0, 6.0), (0.0, 1.8, 2.6), 38),
        ("front", (0.0, -14.0, 3.4), (0.0, 0.0, 2.8), 38),
        ("right-side", (15.0, 1.8, 3.4), (0.0, 1.8, 2.6), 38),
        ("back", (0.0, 17.0, 3.2), (0.0, 3.0, 2.6), 38),
        ("doorway", (2.8, -6.2, 2.0), (-0.3, -2.8, 1.3), 45),
        ("strongroom", (3.0, 11.0, 2.2), (0.0, 5.7, 1.3), 45),
    ],
    "alchemist": [
        ("front-corner", (8.0, -9.5, 6.4), (0.0, 0.0, 3.2), 38),
        ("back-corner", (-8.0, 10.0, 6.4), (0.0, 0.5, 3.4), 38),
        ("front", (0.0, -13.0, 3.8), (0.0, 0.0, 3.4), 38),
        ("right-side", (13.0, 0.0, 3.8), (0.0, 0.0, 3.2), 38),
        ("back", (0.0, 13.5, 4.0), (0.0, 0.0, 3.6), 38),
        ("oriel", (2.6, -6.2, 3.7), (-0.2, -2.8, 3.1), 45),
        ("pot-chimney", (4.0, 6.5, 8.4), (0.0, 1.9, 7.2), 50),
    ],
    "embassy": [
        ("front-corner", (8.5, -10.5, 6.0), (0.0, -0.5, 2.8), 38),
        ("back-corner", (-8.5, 10.5, 6.0), (0.0, 0.0, 2.8), 38),
        ("front", (0.0, -13.5, 3.6), (0.0, 0.0, 3.0), 38),
        ("right-side", (13.5, 0.0, 3.6), (0.0, 0.0, 3.0), 38),
        ("back", (0.0, 13.5, 3.6), (0.0, 0.0, 3.0), 38),
        ("porch", (3.4, -7.4, 2.8), (0.0, -2.7, 2.3), 45),
        ("pennant", (4.2, -6.8, 4.6), (0.0, -3.0, 3.8), 45),
    ],
    "sawmill": [
        ("front-corner", (10.5, -12.0, 6.5), (0.5, 0.0, 2.8), 38),
        ("back-corner", (-10.0, 12.0, 6.5), (0.5, 0.0, 2.8), 38),
        ("front", (0.0, -15.0, 3.6), (0.0, 0.0, 3.0), 38),
        ("right-side", (16.0, 0.0, 3.6), (0.5, 0.0, 2.8), 38),
        ("back", (0.0, 15.0, 3.6), (0.0, 0.0, 3.0), 38),
        ("wheel", (9.5, -4.5, 3.6), (2.0, 0.0, 2.2), 50),
        ("logs", (-3.6, -8.0, 1.6), (-0.6, -4.6, 0.7), 45),
    ],
    "tannery": [
        ("front-corner", (9.5, -11.0, 5.4), (0.5, 0.0, 1.8), 38),
        ("back-corner", (-9.5, 11.0, 5.4), (0.5, 0.0, 1.8), 38),
        ("front", (0.0, -14.0, 3.0), (0.0, 0.0, 2.0), 38),
        ("right-side", (15.0, 0.0, 3.2), (0.5, 0.0, 1.8), 38),
        ("back", (0.0, 14.0, 3.0), (0.0, 0.0, 2.0), 38),
        ("rack", (7.0, -3.2, 2.6), (2.4, 0.0, 1.2), 45),
        ("pits", (6.8, -5.8, 2.6), (2.6, -0.4, 0.5), 42),
    ],
    "winery": [
        ("front-corner", (8.5, -10.0, 5.0), (0.0, 0.0, 2.0), 38),
        ("back-corner", (-8.5, 10.0, 5.0), (0.0, 0.0, 2.0), 38),
        ("front", (0.0, -13.0, 3.0), (0.0, 0.0, 2.2), 38),
        ("right-side", (13.5, 0.0, 3.0), (0.0, 0.0, 2.0), 38),
        ("back", (0.0, 13.0, 3.2), (0.0, 0.0, 2.2), 38),
        ("doorway", (3.4, -6.8, 1.9), (0.0, -2.9, 1.4), 45),
        ("vine", (7.4, -3.8, 1.8), (1.9, -0.3, 1.2), 42),
    ],
    "lumber-camp": [
        ("front-corner", (8.5, -9.5, 4.8), (0.0, -0.4, 1.7), 38),
        ("back-corner", (-8.5, 9.5, 4.8), (0.0, -0.4, 1.7), 38),
        ("front", (0.0, -12.0, 2.8), (0.0, 0.0, 1.9), 38),
        ("right-side", (12.5, -0.3, 2.8), (0.0, -0.3, 1.9), 38),
        ("back", (0.0, 12.0, 2.8), (0.0, 0.0, 1.9), 38),
        ("log-pile", (6.8, -5.2, 1.8), (2.6, -0.6, 0.6), 42),
        ("endgrain", (4.6, -5.4, 1.0), (2.7, -2.1, 0.6), 55),
    ],
    "sand-pit": [
        ("front-corner", (8.5, -10.0, 5.0), (-0.5, -0.5, 1.2), 38),
        ("back-corner", (-8.5, 10.0, 5.0), (-0.5, -0.5, 1.2), 38),
        ("front", (0.0, -12.5, 2.6), (-0.5, 0.0, 1.5), 38),
        ("right-side", (13.0, -0.5, 3.0), (-0.5, -0.5, 1.4), 38),
        ("back", (0.0, 12.5, 2.8), (-0.5, 0.0, 1.5), 38),
        ("pit", (7.0, -7.0, 3.6), (0.0, -2.2, 0.3), 42),
        ("sieve-and-barrow", (6.0, -6.5, 2.6), (-0.3, -1.2, 0.8), 45),
    ],
    "mine": [
        ("front-corner", (9.5, -11.0, 6.0), (0.0, 0.0, 2.0), 38),
        ("back-corner", (-9.5, 11.0, 6.0), (0.0, 0.0, 2.0), 38),
        ("front", (0.0, -13.5, 3.2), (0.0, 0.0, 2.0), 38),
        ("right-side", (14.0, 0.0, 3.4), (0.0, 0.0, 2.0), 38),
        ("back", (0.0, 13.5, 3.4), (0.0, 0.0, 2.0), 38),
        ("headframe", (7.5, -6.0, 3.4), (2.0, -0.8, 2.0), 45),
        ("portal", (2.5, -7.0, 1.7), (0.0, -2.0, 1.3), 42),
    ],
    "oil-derrick": [
        ("front-corner", (14.0, -17.0, 9.0), (0.0, 0.0, 4.5), 38),
        ("back-corner", (-14.0, 17.0, 9.0), (0.0, 0.0, 4.5), 38),
        ("front", (0.0, -21.0, 6.0), (0.0, 0.0, 4.5), 38),
        ("right-side", (22.0, 0.0, 6.0), (0.0, 0.0, 4.5), 38),
        ("back", (0.0, 21.0, 6.0), (0.0, 0.0, 4.5), 38),
        ("derrick-top", (11.0, -5.0, 11.5), (3.45, 0.9, 9.0), 40),
        ("tanks", (-10.0, -9.0, 4.2), (-4.0, 0.0, 1.8), 40),
    ],
    "brickworks": [
        ("front-corner", (10.0, -12.0, 5.6), (0.8, 0.0, 2.4), 38),
        ("back-corner", (-10.0, 12.0, 6.0), (0.8, 0.0, 2.6), 38),
        ("front", (0.0, -15.0, 3.8), (0.0, 0.0, 3.4), 38),
        ("right-side", (16.0, 0.0, 3.6), (0.8, 0.0, 3.0), 38),
        ("back", (0.0, 15.0, 3.8), (0.0, 0.0, 3.4), 38),
        ("kiln", (-3.0, 9.0, 3.6), (0.0, 3.8, 2.6), 42),
        ("lean-to", (7.0, -3.0, 2.0), (2.6, 0.0, 1.0), 42),
    ],
    "glassworks": [
        ("front-corner", (9.5, -11.5, 6.5), (1.0, 0.5, 3.4), 38),
        ("back-corner", (-9.5, 12.5, 6.5), (1.0, 0.5, 3.4), 38),
        ("front", (0.0, -15.0, 4.6), (0.0, 0.0, 4.2), 38),
        ("right-side", (16.0, 0.0, 4.4), (1.0, 0.0, 3.8), 38),
        ("back", (0.0, 16.0, 4.4), (0.0, 0.0, 3.8), 38),
        ("cone", (-5.0, 9.5, 5.0), (0.0, 4.2, 4.0), 45),
        ("woodstore", (7.0, -4.0, 2.2), (2.8, 0.0, 1.1), 45),
    ],
    "smelter": [
        ("front-corner", (10.0, -12.0, 6.8), (1.0, 0.5, 3.2), 38),
        ("back-corner", (-10.0, 13.0, 6.8), (1.0, 0.5, 3.2), 38),
        ("front", (0.0, -15.0, 4.6), (0.0, 0.0, 4.0), 38),
        ("right-side", (16.0, 0.0, 4.4), (1.0, 0.0, 3.6), 38),
        ("back", (0.0, 17.0, 4.2), (0.0, 0.0, 3.6), 38),
        ("furnace", (-4.5, 10.0, 4.4), (0.0, 4.0, 3.2), 45),
        ("bellows", (7.5, 3.5, 2.6), (1.2, 2.2, 1.2), 45),
    ],
    "charcoal-kiln": [
        ("front-corner", (8.5, -9.0, 4.6), (0.0, 0.0, 1.7), 38),
        ("back-corner", (-8.5, 9.0, 4.8), (0.0, 0.0, 1.7), 38),
        ("front", (0.0, -11.0, 2.8), (0.0, 0.0, 1.6), 38),
        ("right-side", (11.5, 0.0, 2.8), (0.0, 0.0, 1.6), 38),
        ("back", (0.0, 11.0, 2.8), (0.0, 0.0, 1.6), 38),
        ("stack", (5.5, -5.0, 2.6), (3.0, 0.0, 1.0), 45),
        ("billets", (-2.4, -5.6, 1.6), (-1.6, -2.4, 0.5), 45),
    ],
    "steelworks": [
        ("front-corner", (17.0, -19.0, 9.5), (0.0, 1.5, 5.8), 32),
        ("back-corner", (-17.0, 20.0, 9.5), (0.0, 1.5, 5.8), 32),
        ("front", (0.0, -27.0, 7.5), (0.0, 0.0, 6.4), 30),
        ("right-side", (26.0, 0.0, 7.0), (0.0, 1.5, 6.0), 30),
        ("back", (0.0, 28.0, 8.0), (0.0, 0.0, 6.4), 30),
        ("chimney", (8.0, -3.0, 12.0), (0.0, 4.4, 11.6), 45),
        ("furnace", (9.5, -3.0, 3.4), (3.2, 2.2, 1.7), 45),
    ],
    "rail-depot": [
        ("front-corner", (11.0, -13.0, 6.5), (-0.5, 0.0, 3.0), 38),
        ("back-corner", (-11.0, 13.0, 6.5), (0.0, 0.0, 3.0), 38),
        ("front", (0.0, -17.0, 4.5), (-0.5, 0.0, 3.0), 38),
        ("right-side", (17.0, 0.0, 4.5), (0.0, 0.0, 3.0), 38),
        ("back", (0.0, 17.0, 4.5), (-0.5, 0.0, 3.0), 38),
        ("platform", (6.5, -5.5, 2.4), (1.6, -2.0, 1.2), 45),
        ("water-tower", (7.5, 8.0, 6.0), (2.0, 3.6, 4.5), 45),
    ],
    "quarry": [
        ("front-corner", (9.0, -11.0, 5.2), (0.3, 0.3, 1.9), 38),
        ("back-corner", (-9.0, 11.0, 5.6), (0.3, 0.3, 1.9), 38),
        ("front", (0.0, -13.0, 3.0), (0.3, 0.0, 2.0), 38),
        ("right-side", (14.0, 0.0, 3.2), (0.0, -0.6, 2.0), 38),
        ("back", (0.0, 12.5, 3.0), (0.0, 0.0, 1.9), 38),
        ("rock-face", (-4.0, 8.0, 3.6), (0.0, 3.2, 1.5), 42),
        ("derrick", (8.5, -5.5, 4.0), (3.0, -0.2, 2.2), 45),
    ],
    "dairy": [
        ("front-corner", (8.0, -10.0, 4.4), (0.3, 0.0, 1.5), 38),
        ("back-corner", (-7.5, 9.0, 4.2), (0.3, 0.0, 1.5), 38),
        ("front", (0.0, -11.5, 2.4), (0.0, 0.0, 1.8), 38),
        ("right-side", (11.5, 0.0, 2.6), (0.3, 0.0, 1.5), 38),
        ("back", (0.0, 11.5, 2.4), (0.0, 0.0, 1.8), 38),
        ("press-and-churn", (-5.5, -6.0, 1.7), (-2.4, -2.6, 1.0), 45),
        ("well-cover", (6.0, 5.5, 1.9), (2.0, 2.0, 0.5), 45),
    ],
}[model]
for name, loc, target, lens in SHOTS:
    if only and name != only:
        continue
    cam.location = loc
    cam_data.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(outdir, prefix + name + ".png")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", sc.render.filepath)
