"""What the three locomotives share (docs/art/sheets/{reach-flyer,steppe-hauler,old-smoke}.md; tools/blender/briefs/vehicle-2-trains.md).

Each build_<id>.py gives a config and a `body(P)` function; `run(cfg, body)` does the rest: the palette, the one 1024 px atlas, the
named wheels, the empties, the GLB, and the checks read back from the file. The wagon's primitives (tube, box, beam, lathe, sweep) are
reused from build_wagon.py; a train adds two materials-by-tint of `iron` (paint, brass) so the atlas stays one image and one material.

Metres, true size. Facing Blender -Y (glTF +Z), the front of the engine at Y = 0, the tender running back to +Y, rail head on Z = 0,
left (+X) and right (-X) as seen from the cab looking forward.
"""
import json
import math
import os
import struct
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_wagon as W  # noqa: E402

C, bh = W.C, W.bh
ROOT = W.ROOT
X, Y, Z = W.X, W.Y, W.Z
Part, tube, box, beam, lathe, sweep, empty = W.Part, W.tube, W.box, W.beam, W.lathe, W.sweep, W.empty
TIMBER, IRON, CANVAS, ROPE = W.TIMBER, W.IRON, W.CANVAS, W.ROPE
PAINT, BRASS = 4, 5
rng = W.rng

GAUGE_X = 0.75                       # the plane of each wheel (gauge 1.435 m between the flanges)
TILES = {"timber": (0, 256, 256, 512), "iron": (256, 384, 384, 512), "paint": (256, 256, 384, 384), "brass": (384, 256, 512, 384)}


def ycyl(P, cat, x, z, y0, y1, r, sides=12, caps=(True, True), r1=None):
    """A cylinder lying along Y: from y0 to y1, radius r (r1 at the far end if given)."""
    return lathe(P, cat, (x, y0, z), Y, X, [(0, r, r), (y1 - y0, r if r1 is None else r1, r if r1 is None else r1)], sides=sides, caps=caps)


def zcyl(P, cat, x, y, z0, rows, sides=10, caps=(True, False)):
    """A turned piece standing on Z: rows are (height above z0, radius)."""
    return lathe(P, cat, (x, y, z0), Z, X, [(h, r, r) for h, r in rows], sides=sides, caps=caps)


def dome(P, cat, x, y, z0, r, h, sides=10):
    rows = [(0, r * 1.15), (0.1 * h, r * 1.15), (0.14 * h, r), (0.6 * h, r * 0.95), (0.82 * h, r * 0.62), (h, 0.0)]
    return zcyl(P, cat, x, y, z0, rows, sides=sides, caps=(True, False))


def band(P, cat, y, z, r, w, sides=16, x=0.0):
    """A ring round the boiler (or a stack): w long, a hair proud of radius r."""
    return ycyl(P, cat, x, z, y - w / 2, y + w / 2, r + 0.014, sides=sides, caps=(False, False))


def chain(P, pts, r=0.012):
    tube(P, IRON, [Vector(p) for p in pts], [r] * len(pts), sides=3)


def studs(P, cat, centre, r, n, y_face, size=0.035):
    """A ring of rivet heads on a round face standing across Y (a smokebox door)."""
    cx, cz = centre
    for k in range(n):
        a = 2 * math.pi * k / n
        box(P, cat, (cx + r * math.cos(a), y_face, cz + r * math.sin(a)), (size, size, size))


# ------------------------------------------------------------------ a locomotive wheel (built round its own hub, axle along X)
def loco_wheel(name, R, phase, kind, spoke_cat):
    P = Part(name)
    P.tone = rng.uniform(0.95, 1.05)
    big = kind == "D"
    seg, nsp = (28, 10) if big else (14, 6)
    pts, axes = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg + phase
        r = Vector((0, math.cos(a), math.sin(a)))
        pts.append(r * (R - 0.032))
        axes.append((X, r))
    sweep(P, IRON, pts, axes, 0.075 if big else 0.06, 0.032, closed=True)          # the tyre
    h = 0.17 if big else 0.12
    lathe(P, IRON, (0, 0, 0), X, Y, [(-0.1, h * 0.7, h * 0.7), (-0.07, h, h), (0.07, h, h), (0.1, h * 0.7, h * 0.7)], sides=8, caps=(True, True))
    P.smooth = False
    for k in range(nsp):
        a = 2 * math.pi * k / nsp + phase
        d = Vector((0, math.cos(a), math.sin(a)))
        beam(P, spoke_cat, d * h * 0.8, d * (R - 0.05), 0.045 if big else 0.04, 0.05, up=X)
    if big:                                                                        # a counterweight on the crank side
        a = phase + math.pi * 0.9
        for s in (-1, 1):
            d = Vector((0, math.cos(a), math.sin(a)))
            beam(P, IRON, d * (R * 0.4), d * (R * 0.72), 0.2, 0.06, up=X)
            break
    return P


# ------------------------------------------------------------------ palette and atlas
def prepare_palette(name, extra=None, desat_over=None):
    pal = C.palette(name)
    if "timber" not in pal:                      # reach-flyer's sheet palette has no timber box: borrow steppe-hauler's, the same grey-brown boards
        pal["timber"] = C.palette("steppe-hauler")["timber"]
    if "paint" not in pal:                       # steppe-hauler's has no paint box: its slate boiler is the iron, shifted toward blue (the sheet's cold slate)
        pal["paint"] = {t: tuple(min(1.0, c * k) for c, k in zip(pal["iron"][t], (0.96, 1.03, 1.14))) for t in ("dark", "base", "light")}
    if extra:
        pal.update(extra(pal))
    gain = {"timber": 1.0, "iron": 1.0, "paint": 1.0, "brass": 1.0}
    desat = {"timber": 0.32, "iron": 0.0, "paint": 0.0, "brass": 0.0}
    desat.update(desat_over or {})
    for k in pal:
        for tone in pal[k]:
            c = pal[k][tone]
            lum = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
            d, g = desat.get(k, 0.0), gain.get(k, 1.0)
            pal[k][tone] = tuple(min(1.0, (x + (lum - x) * d) * g) for x in c)
    return pal


def run(cfg, body_fn):
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.join(ROOT, "docs", "world", "models", "vehicles", cfg["id"] + ".glb")
    pal = prepare_palette(cfg["palette"], cfg.get("palette_extra"), cfg.get("desat"))
    W.PAL.clear()
    W.PAL.update(pal)
    W.TILE.update({PAINT: "paint", BRASS: "brass"})
    W.REF.update({PAINT: 0.6, BRASS: 0.5})
    W.PALKEY.update({PAINT: "paint", BRASS: "brass"})
    W.LOOK_K.update({"paint": 1.0, "brass": 1.0})
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, W.SWATCHES)
    tint = lambda key: tuple(pal[key]["light"])
    arr = C.atlas({
        "timber": lambda h, w: C.swatch_cell("timber", h, w, tint("timber")),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, tint("iron")),
        "paint": lambda h, w: C.swatch_cell("iron", h, w, tint("paint")),
        "brass": lambda h, w: C.swatch_cell("iron", h, w, tint("brass")),
    })
    img = bh.make_image(arr)
    W.MAT.append(C._atlas_material("house", img)[0])
    tris = {}

    P = Part("body")
    body_fn(P)
    body_obj, tris["body"] = W.finish(P)
    hubs = {}
    i = 0
    for stub, y, r, kind, spoke in cfg["wheels"]:
        for side, sx in (("L", 1), ("R", -1)):
            name = "wheel_%s_%s" % (stub, side)
            hubs[name] = (sx * GAUGE_X, y, r, r)
            o, tris[name] = W.finish(loco_wheel(name, r, 0.11 * i, kind, spoke), (sx * GAUGE_X, y, r), props={"r": r}, built_at_origin=True)
            i += 1
    for n, loc in cfg["empties"].items():
        empty(n, loc)
    total = sum(tris.values())
    print("TRAIN_TRIANGLES", cfg["id"], total, {k: v for k, v in tris.items() if not k.startswith("wheel")}, "wheels", sum(v for k, v in tris.items() if k.startswith("wheel")))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True, export_apply=True, export_extras=True,
        export_texcoords=True, export_normals=True, export_vertex_color="MATERIAL",
        export_materials="EXPORT", export_image_format="AUTO", export_jpeg_quality=82,
        export_cameras=False, export_lights=False, export_animations=False,
    )
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    print("TRAIN_BYTES", os.path.getsize(out))
    check(cfg, out, hubs, total)
    print("TRAIN_OUT", out)


# ------------------------------------------------------------------ the checks the brief lists, read back from the file
def check(cfg, path, hubs, total):
    data = open(path, "rb").read()
    jl = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + jl])
    nodes = j["nodes"]
    names = {n.get("name"): i for i, n in enumerate(nodes)}
    ok = True

    def report(label, good, extra=""):
        nonlocal ok
        ok = ok and good
        print("CHECK", "ok  " if good else "FAIL", label, extra)

    def bounds(i):
        acc = j["accessors"][j["meshes"][nodes[i]["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
        return Vector(acc["min"]), Vector(acc["max"])
    want = ["body", "hitch_front", "hitch_back", "seat", "cargo", "smoke", "light"] + list(hubs)
    report("every named piece is in the file (%d wheels + body + 6 empties)" % len(hubs), all(n in names for n in want), "missing: " + ", ".join(n for n in want if n not in names))
    for n, (x, y, r, _) in hubs.items():
        i = names[n]
        t = nodes[i].get("translation", [0, 0, 0])
        lo, hi = bounds(i)
        c = (lo + hi) / 2
        rr = nodes[i].get("extras", {}).get("r")
        report(n + " origin on its axle", abs(t[1] - r) < 0.01 and abs(t[2] + y) < 0.01 and abs(t[0] - x) < 0.01, "at (%.3f, %.3f, %.3f), r %.2f" % (t[0], t[1], t[2], r))
        report(n + " mesh centred on the hub, r within 2 cm", max(abs(c.x), abs(c.y), abs(c.z)) < 0.01 and rr is not None and abs(rr - (hi.y - lo.y) / 2) < 0.02, "r=%s measured %.3f" % (rr, (hi.y - lo.y) / 2))
    lo, hi = bounds(names["body"])
    length = -lo.z
    report("length about %.0f m" % cfg["length"], abs(length - cfg["length"]) < 0.35, "%.2f m, front at %.2f" % (length, hi.z))
    report("front of the engine at Y = 0", abs(hi.z) < 0.03, "%.3f" % hi.z)
    report("chimney top %.1f m (the tallest part)" % cfg["chimney_top"], abs(hi.y - cfg["chimney_top"]) < 0.05, "%.3f" % hi.y)
    for stub, count in cfg["per_side"].items():
        n = sum(1 for k in hubs if k.startswith("wheel_" + stub) and k.endswith("_L"))
        n2 = sum(1 for k in hubs if k.startswith("wheel_" + stub) and k.endswith("_R"))
        report("wheels a side %s: %d" % (stub, count), n == count and n2 == count, "L %d R %d" % (n, n2))
    report("under budget: triangles < 10,000", total < 10000, str(total))
    size = os.path.getsize(path)
    report("under budget: file < 1 MB", size < 1_000_000, "%.2f MB" % (size / 1e6))
    print("TRAIN_CHECKS", cfg["id"], "PASS" if ok else "FAIL")
