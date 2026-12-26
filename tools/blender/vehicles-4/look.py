"""A quick look at a staged model on plain paper, from the sides the look sheet shows: python look.py <id> [out.png] [--moves]"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "vehicles-3"))
import bpy  # noqa: E402
import stage as G  # noqa: E402

vid, out = sys.argv[1], sys.argv[2]
sc = G.reset(10)
P, _ = G.load(os.path.join(HERE, "staged", vid + ".glb"))
if "--far" in sys.argv:
    for o in P.values():
        o.hide_render = "-far" not in o.name
G.ground(-1.12 if vid == "lantern-fish" else -.92, (.62, .55, .42))
views = {"side": ((0, 0, .9), 21, 90, 3, 60, 1500, 640), "bow": ((0, 0, .9), 15, 0, 3, 60, 750, 640), "stern": ((0, 0, .9), 15, 180, 3, 60, 750, 640),
         "a": ((0, -.6 if vid == "lantern-fish" else -.4, .7), 14 if vid == "lantern-fish" else 11.5, 40, 20, 45, 1500, 940), "b": ((0, .5, .7), 13.5 if vid == "lantern-fish" else 11.5, 142, 26, 45, 1500, 940)}
if "--close" in sys.argv:
    k = [float(x) for x in sys.argv[sys.argv.index("--close") + 1].split(",")]
    views = {"c": (tuple(k[:3]), k[3], k[4], k[5], 45, 1400, 1000)}
for n, (tgt, d, az, el, lens, w, h) in views.items():
    G.aim(sc.camera, tgt, d, az, el, lens)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = "/tmp/look/%s-%s.png" % (vid, n)
    bpy.ops.render.render(write_still=True)
from PIL import Image  # noqa: E402
im = {n: Image.open("/tmp/look/%s-%s.png" % (vid, n)).convert("RGB") for n in views}
if "c" in im:
    im["c"].save(out)
else:
    s = Image.new("RGB", (3000, 640 + 940))
    s.paste(im["bow"], (0, 0)), s.paste(im["side"], (750, 0)), s.paste(im["stern"], (2250, 0)), s.paste(im["a"], (0, 640)), s.paste(im["b"], (1500, 640))
    s.resize((1800, 948), Image.LANCZOS).save(out)
