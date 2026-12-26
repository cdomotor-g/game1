"""Pictures and films of the submarines.

    python tools/blender/vehicles-4/show.py <id> still <view> [<view> ...] [--samples 24] [--scale 1]
    python tools/blender/vehicles-4/show.py <id> film <shot> [--from 0 --to 32] [--size 960,540] [--samples 8]      # writes $TEMP/film/<id>/<shot>/0000.png ...

A scene has SHOTS (frames in each), build(sc, shot) -> pose(seconds), camera(cam, shot, seconds) and VIEWS.
"""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "vehicles-3")]
import bpy  # noqa: E402
import depths as D  # noqa: E402

a = sys.argv[1:]
one = lambda n, d: a[a.index(n) + 1] if n in a else d
vid, what = a[0], a[1]
S = importlib.import_module("scene_" + vid.replace("-", "_"))
if what == "still":
    for v in a[2:]:
        if v.startswith("--"):
            break
        shot, sec, (tgt, dist, az, el, lens, (w, h)) = S.VIEWS[v]
        sc = D.G.reset(int(one("--samples", "24")))
        sc.cycles.transparent_max_bounces = 24
        S.build(sc, shot)(sec)
        sc.frame_set(int(sec * 24))
        D.G.aim(sc.camera, tgt, dist, az, el, lens)
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.resolution_percentage = int(100 * float(one("--scale", "1")))
        sc.render.filepath = os.path.join(HERE, "previews", "%s-%s.png" % (vid, v))
        bpy.ops.render.render(write_still=True)
        print("PREVIEW", sc.render.filepath)
else:
    shot = a[2]
    sc = D.G.reset(int(one("--samples", "8")))
    sc.cycles.transparent_max_bounces = 24
    sc.cycles.denoising_quality = sc.cycles.denoising_prefilter = "FAST"
    sc.render.use_persistent_data = shot != "under"                      # there everything moves, so nothing is worth keeping
    out = os.path.join(os.environ.get("TEMP", "/tmp"), "film", vid, shot)
    os.makedirs(out, exist_ok=True)
    pose = S.build(sc, shot)
    sc.render.resolution_x, sc.render.resolution_y = (int(x) for x in one("--size", "960,540").split(","))
    for f in range(int(one("--from", "0")), int(one("--to", str(S.SHOTS[shot]))), int(one("--step", "1"))):
        sc.frame_set(f)
        pose(f / S.FPS)
        S.camera(sc.camera, shot, f / S.FPS)
        sc.render.filepath = os.path.join(out, "%04d.png" % f)
        bpy.ops.render.render(write_still=True)
