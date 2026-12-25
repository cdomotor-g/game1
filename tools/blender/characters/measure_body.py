"""Measure the base bodies, so a new person's numbers are read off their own body and not guessed or copied from Corin Vale's.

    python tools/blender/bpy_run.py tools/blender/characters/measure_body.py -- [ranger-man ranger-woman ...]

For each body in assets/models/quaternius-universal-people/ it prints, side by side, in the bind pose (Blender's axes: z up, he looks along -y, x is his left):
  joints   where each joint is that the clothes, cloak and hood hang from
  slices   at each height the trunk's half width and how far it reaches to the front and the back, arms left out (the collar, hood, waistcoat, skirt and cloak tables)
  limbs    the clothed radius round each arm and leg bone (the capsules in villager_cloak.py `solids`)
  head     the skull's box (the face's `warp`, the hair's scalp)
All in metres. Every number table in Corin's scripts was measured on ranger-man: where a column here differs, that table must be made again.
"""
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = os.path.normpath(os.path.join(HERE, "..", "..", "..", "assets", "models", "quaternius-universal-people"))
who = (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) or ["ranger-man", "ranger-woman"]
JOINTS = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "thigh_l", "calf_l", "foot_l"]
LIMBS = [("upperarm_l", "lowerarm_l"), ("lowerarm_l", "hand_l"), ("thigh_l", "calf_l"), ("calf_l", "foot_l")]
SLICES = [1.60, 1.56, 1.52, 1.48, 1.44, 1.38, 1.30, 1.22, 1.14, 1.06, 0.98, 0.90]


def measure(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(PEOPLE, name + ".glb"))
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    J = {b.name: np.array(arm.matrix_world @ b.head_local) for b in arm.data.bones}
    P, B, isface = [], [], []
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.vertex_groups:
            continue
        g = {i.index: i.name for i in o.vertex_groups}
        face = "superhero" in o.name.lower()
        for v in o.data.vertices:
            if v.groups:
                P.append(np.array(o.matrix_world @ v.co))
                B.append(g[max(v.groups, key=lambda w: w.weight).group])
                isface.append(face)
    P, B, isface = np.array(P), np.array(B), np.array(isface)
    out = {}
    for j in JOINTS:
        out["joint " + j] = "%6.3f %6.3f %6.3f" % tuple(J[j]) if j in J else "-"
    armish = np.array([any(k in b for k in ("arm", "hand", "thumb", "index", "middle", "ring", "pinky")) for b in B])
    for z in SLICES:
        q = P[(abs(P[:, 2] - z) < 0.025) & ~armish]
        out["slice z %.2f" % z] = "half %.3f front %.3f back %.3f" % (abs(q[:, 0]).max(), -q[:, 1].min(), q[:, 1].max()) if len(q) else "-"
    for a, b in LIMBS:
        A, d = J[a], J[b] - J[a]
        t = ((P - A) @ d) / (d @ d)
        r = np.linalg.norm(P - A - t[:, None] * d, axis=1)
        for lab, lo, hi in (("top", 0.1, 0.35), ("low", 0.65, 0.9)):
            q = r[(B == a) & (t > lo) & (t < hi)]
            out["limb %s %s" % (a, lab)] = "mean %.3f most %.3f" % (q.mean(), q.max()) if len(q) else "-"
    h = P[isface & (B == "Head")]
    if len(h):
        out["head box x"], out["head box y"], out["head box z"] = ["%.3f to %.3f" % (h[:, k].min(), h[:, k].max()) for k in range(3)]
    return out


R = {n: measure(n) for n in who}
print("BODY %-24s" % "" + "".join("%-38s" % n for n in who))
for k in dict.fromkeys(k for r in R.values() for k in r):
    print("BODY %-24s" % k + "".join("%-38s" % r.get(k, "-") for r in R.values()))
