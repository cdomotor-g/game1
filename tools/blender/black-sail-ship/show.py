"""Pictures and film of the black-sailed ship.

    python tools/blender/black-sail-ship/show.py still <view> [<view> ...] [--samples 24] [--scale 1]
    python tools/blender/black-sail-ship/show.py film <shot> [--from 0 --to 32] [--size 960,540] [--samples 8]      # writes $TEMP/film/black-sail-ship/<shot>/0000.png ...
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "vehicles-3")]
import bpy  # noqa: E402
import scene_black_sail_ship as S  # noqa: E402
import stage as G  # noqa: E402

a = sys.argv[1:]
one = lambda n, d: a[a.index(n) + 1] if n in a else d
sc = G.reset(int(one("--samples", "24" if a[0] == "still" else "8")))
if a[0] == "still":
    kind = "dry" if a[1].startswith("dry") else "beside" if a[1] == "beside" else None      # these need a stage of their own
    pose = S.build(sc, kind)
    for v in a[1:]:
        if v.startswith("--"):
            break
        tgt, dist, az, el, lens, (w, h), t = S.VIEWS[v]
        pose(t * S.LOOP / 24)
        for o in getattr(pose, "helm", ()):
            o.hide_render = v == "white"                             # he stands in front of it
        G.aim(sc.camera, tgt, dist, az, el, lens)
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.resolution_percentage = int(100 * float(one("--scale", "1")))
        sc.render.filepath = os.path.join(HERE, "previews", "black-sail-ship-%s.png" % v)
        bpy.ops.render.render(write_still=True)
        print("PREVIEW", sc.render.filepath)
else:
    shot = a[1]
    out = os.path.join(os.environ.get("TEMP", "/tmp"), "film", "black-sail-ship", shot)
    os.makedirs(out, exist_ok=True)
    pose = S.build(sc, shot)
    sc.render.resolution_x, sc.render.resolution_y = (int(x) for x in one("--size", "960,540").split(","))
    for f in range(int(one("--from", "0")), int(one("--to", str(S.SHOTS[shot])))):
        pose(f / 24)
        S.camera(sc.camera, shot, f / 24)
        sc.render.filepath = os.path.join(out, "%04d.png" % f)
        bpy.ops.render.render(write_still=True)
