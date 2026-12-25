"""Pictures and films of the third batch of vehicles.

    python tools/blender/vehicles-3/show.py <id> still <view> [<view> ...] [--samples 24] [--t 0.2]
    python tools/blender/vehicles-3/show.py <id> film [--from 0 --to 32] [--size 960,540] [--samples 8]      # writes frames, one loop

Each scene_<id>() builds its stage once and returns pose(t), t in loops (0 to 1); a loop joins on to itself. Writes previews/<id>-<view>.png, or frames into $TEMP/film/<id>/.
"""
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import stage as G  # noqa: E402

a = sys.argv[1:]
one = lambda n, d: a[a.index(n) + 1] if n in a else d
vid, what = a[0], a[1]
S = importlib.import_module("scene_" + vid.replace("-", "_"))
sc = G.reset(int(one("--samples", "24" if what == "still" else "8")))
pose = S.build(sc)
cam = sc.camera
if what == "still":
    for v in a[2:]:
        if v.startswith("--"):
            break
        tgt, dist, az, el, lens, (w, h), t = S.VIEWS[v]
        pose(float(one("--t", t)))
        G.aim(cam, tgt, dist, az, el, lens)
        sc.render.resolution_x, sc.render.resolution_y = w, h
        k = float(one("--scale", "1"))
        sc.render.resolution_percentage = int(100 * k)
        sc.render.filepath = os.path.join(G.HERE, "previews", "%s-%s.png" % (vid, v))
        bpy.ops.render.render(write_still=True)
        print("PREVIEW", sc.render.filepath)
else:
    out = os.path.join(os.environ.get("TEMP", "/tmp"), "film", vid)
    os.makedirs(out, exist_ok=True)
    w, h = (int(x) for x in one("--size", "960,540").split(","))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    for f in range(int(one("--from", "0")), int(one("--to", str(S.FRAMES)))):
        pose(f / S.LOOP)
        S.camera(cam, f / S.FRAMES)
        sc.render.filepath = os.path.join(out, "%04d.png" % f)
        bpy.ops.render.render(write_still=True)
