"""Preview renders for the clay pit: preview_house.py with this model's file and camera shots added.

    blender --background --python tools/blender/preview_clay_pit.py -- [--glb PATH] [--samples N] [--scale S] [--only NAME]

Writes docs/world/models/buildings/previews/clay-pit-<view>.png (the staged model by default).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STAGED = os.path.join(HERE, "staged", "clay-pit-boards.glb")
SHOTS = '''    "clay-pit": [
        ("front-corner", (8.5, -10.0, 5.0), (0.4, -0.3, 1.1), 38),
        ("back-corner", (-8.5, 10.0, 5.0), (0.4, -0.3, 1.1), 38),
        ("front", (0.0, -12.5, 2.6), (0.4, 0.0, 1.4), 38),
        ("right-side", (13.0, -0.5, 3.0), (0.5, -0.3, 1.1), 38),
        ("back", (0.0, 12.5, 2.8), (0.4, 0.0, 1.4), 38),
        ("pit", (7.5, 4.5, 3.4), (2.6, 0.3, 0.1), 42),
        ("ramp", (6.0, -5.5, 2.6), (2.4, -1.2, 0.4), 45),
    ],
'''
src = open(os.path.join(HERE, "preview_house.py"), encoding="utf8").read()
src = src.replace('FILES = {', 'FILES = {"clay-pit": ("clay-pit-boards.glb", "clay-pit-"), ', 1)
src = src.replace('SHOTS = {\n', 'SHOTS = {\n' + SHOTS, 1)
for flag, val in (("--model", "clay-pit"), ("--glb", STAGED)):
    if flag not in sys.argv:
        sys.argv += ([] if "--" in sys.argv else ["--"]) + [flag, val]
__file__ = os.path.join(HERE, "preview_house.py")
exec(compile(src, __file__, "exec"))
