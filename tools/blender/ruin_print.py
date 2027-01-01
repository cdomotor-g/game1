"""The ruined castle as a print (P-128): one solid piece at the town's own scale, 2.0875 mm to the metre, so it stands beside the middle castle and the station.

    blender --background --python tools/blender/ruin_print.py -- [--out FOLDER] [--voxel 0.2]

It is scenery: no tile, no card. The outside model is copied as it is (its rooms are another file and are never printed), its two holes in the hall's floor are
closed, and it is stood on a square base in place of its hill and given to print_solid.py --scenery with OVERRIDES['ruin'].
"""
import json
import os
import subprocess
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "railway")]
import rail_print as R      # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
MODEL = os.path.join(ROOT, "docs", "world", "models", "ruin", "ruin.glb")
MID, HALF = (1.1, 2.4), 18.6        # the middle of its walls, in its own metres (x, z); the plot ends just past the farthest fallen stone


def bare(path):
    """The model with its middle over the base's middle."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=MODEL)
    for o in bpy.data.objects:
        if o.parent is None:
            o.location.x -= MID[0]
            o.location.y += MID[1]
    bpy.ops.export_scene.gltf(filepath=path, export_materials="NONE", export_yup=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    get = lambda f, d: argv[argv.index(f) + 1] if f in argv else d                                             # noqa: E731
    out, v = get("--out", "/tmp/ruin-print"), get("--voxel", "0.2")
    os.makedirs(out, exist_ok=True)
    k, B = R.MM_PER_M_TOWN, R.BASE_MM
    h = HALF * k
    glb = os.path.join(out, "ruin-bare.glb")
    bare(glb)
    top = B + 0.2
    g = R.Grid((-h - 1, -h - 1, 0.0), (h + 1, h + 1, top), 0.15)
    R.base(g, -h, h, -h, h)
    R.cut_text(g, ["RUINED", "CASTLE"], (0.0, 0.0), along="x")
    spec = {"mmPerM": k, "baseMm": B, "tops": R.rect_tops(-h, h, -h, h, k)}
    base = os.path.join(out, "base.stl")
    rep = R.mesh_and_check(g.S, g, spec, base, None, "ruin-base")
    if not rep["ok"]:
        raise SystemExit("PRINT_FAILED ruin base: " + json.dumps(rep))
    sc = {"hero": "ruin", "modelPath": glb, "mmPerM": k, "baseMm": B, "tops": spec["tops"], "baseHulls": [rep["triangles"]], "baseStl": base, "room": None, "keepWithin": [-h + 0.28, h - 0.28, -h + 0.28, h - 0.28],
          "heroSpec": {"fit": [-1, 1, -1, 1], "onto": [-1, 1, -1, 1]}}
    sp = os.path.join(out, "ruin.scenery.json")
    json.dump(sc, open(sp, "w"))
    print("SPEC", sp)
    if "--spec-only" in argv:
        return
    cmd = [sys.executable if "python" in os.path.basename(sys.executable) else bpy.app.binary_path]
    script = os.path.join(HERE, "print_solid.py")
    cmd += [os.path.join(HERE, "bpy_run.py"), script] if "python" in cmd[0] else ["--background", "--python", script]
    cmd += ["--", "ruin", "--scenery", sp, "--voxel", v, "--tris", get("--tris", "60000"), "--out", os.path.join(out, "ruin.stl"), "--report", os.path.join(out, "ruin.report.json")]
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode:
        raise SystemExit("PRINT_FAILED ruin (see above)")


main()
