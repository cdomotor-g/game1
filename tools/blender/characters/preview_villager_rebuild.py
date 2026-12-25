"""Previews of the rebuilt villager (staged GLB): whole figure front / right / back (transparent, to sit beside the look sheet), the head from four sides,
a frame of each of the seven clips, and round 4's villager beside this one at the same scale.

    blender --background --python tools/blender/characters/preview_villager_rebuild.py -- [--glb PATH] [--round4 PATH] [--outdir DIR] [--samples 24]

Writes <outdir>/living-test-villager-colab-<view>.png. Then: python tools/blender/characters/villager_rebuild_sheet.py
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


def arg(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


GLB = os.path.abspath(arg("--glb", os.path.join(HERE, "staged", "living-test-villager-colab.glb")))
ROUND4 = os.path.abspath(arg("--round4", os.path.join(os.environ.get("TEMP", "."), "villager-round4.glb")))
OUTDIR = os.path.abspath(arg("--outdir", os.path.join(HERE, "previews")))
P.NAME = "living-test-villager-colab"
P.OUTDIR = OUTDIR
P.SAMPLES = int(arg("--samples", "24"))
os.makedirs(OUTDIR, exist_ok=True)
CLIPS = ["Idle_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Fixing_Kneeling", "Sword_Attack", "Interact", "PickUp_Table"]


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
    hd = bpy.data.objects["SuperHero_Male"].evaluated_get(dg)
    pts = np.array([(hd.matrix_world @ v.co)[:] for v in hd.data.vertices])
    up = pts[pts[:, 2] > pts[:, 2].max() - 0.20]                        # the head itself, not the neck
    c = (up.min(0) + up.max(0)) / 2
    print("HEAD_CENTRE", c)
    t, d = (c[0], c[1], c[2] - 0.02), 0.95
    P.shoot(cam, "face-front", (c[0], c[1] - d, c[2] - 0.01), t, lens=85, res=(560, 560))
    P.shoot(cam, "face-side", (c[0] - d, c[1], c[2] - 0.01), t, lens=85, res=(560, 560))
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
        if staff.location.z < 0:
            staff.location.z = 0.0
        P.shoot(cam, "clip-" + c, (-4.8, -2.4, 1.0), (0, 0.0, 0.85), res=(420, 520))


def versus():
    sc, cam = scene()
    old, sold, _ = P.load(ROUND4, dx=-0.55)              # loaded first: its clips keep their plain names; the new one's get ".001"
    new, snew, _ = P.load(GLB, dx=0.55)
    P.pose(old, "Idle_Loop", 8)
    P.pose(new, "Idle_Loop.001", 8)
    P.hold(old, sold)
    P.hold(new, snew)
    P.shoot(cam, "vs-round4", (0.0, -6.4, 1.0), (0, 0.0, 0.92), res=(900, 760))
    P.shoot(cam, "vs-round4-faces", (0.0, -3.0, 1.66), (0.0, 0.0, 1.66), lens=60, res=(900, 520))


figure_views()
faces()
clips()
if os.path.exists(ROUND4):
    versus()
