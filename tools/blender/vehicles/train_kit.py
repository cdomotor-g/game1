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
PAINT, BRASS, STEEL = 4, 5, 6
rng = W.rng

GAUGE_X = 0.75                       # the plane of each wheel (gauge 1.435 m between the flanges)
TILES = {"timber": (0, 256, 256, 512), "iron": (256, 384, 384, 512), "paint": (256, 256, 384, 384), "brass": (384, 256, 512, 384), "steel": (384, 384, 512, 512)}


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


def window_wall(P, cat, y, thick, hw, z0, z1, win):
    """A cab's front wall across X at y, with the same window (x0, x1, z0, z1) each side of the boiler."""
    a, b, c, d = win
    box(P, cat, (0, y, (z0 + c) / 2), (2 * hw, thick, c - z0))
    box(P, cat, (0, y, (d + z1) / 2), (2 * hw, thick, z1 - d))
    box(P, cat, (0, y, (c + d) / 2), (2 * a, thick, d - c))
    for s in (-1, 1):
        box(P, cat, (s * (b + hw) / 2, y, (c + d) / 2), (hw - b, thick, d - c))


def studs(P, cat, centre, r, n, y_face, size=0.035):
    """A ring of rivet heads on a round face standing across Y (a smokebox door)."""
    cx, cz = centre
    for k in range(n):
        a = 2 * math.pi * k / n
        box(P, cat, (cx + r * math.cos(a), y_face, cz + r * math.sin(a)), (size, size, size))


# ------------------------------------------------------------------ a locomotive wheel (built round its own hub, axle along X)
def loco_wheel(name, R, phase, kind, spoke_cat, crank=None, seg_d=28):
    """`crank` (its angle, its throw, how far out the pin stands) puts a crank and its pin on a driver, with the weight opposite."""
    P = Part(name)
    P.tone = rng.uniform(0.95, 1.05)
    big = kind == "D"
    seg, nsp = (seg_d, 10) if big else (14, 6)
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
        a = phase + math.pi * 0.9 if crank is None else crank[0] + math.pi
        for s in (-1, 1):
            d = Vector((0, math.cos(a), math.sin(a)))
            beam(P, IRON, d * (R * 0.4), d * (R * 0.72), 0.2, 0.06, up=X)
            break
    if crank is not None:                                                          # the crank: a web out from the hub, and the pin the rods ride on
        a, throw, x0, x1 = crank
        d, side = Vector((0, math.cos(a), math.sin(a))), (1 if x1 > 0 else -1)
        beam(P, spoke_cat, d * h * 0.5 + X * side * 0.075, d * (throw + 0.07) + X * side * 0.075, 0.15, 0.05, up=X)
        lathe(P, BRASS, d * throw + X * x0, X, Y, [(0, 0.045, 0.045), (x1 - x0, 0.045, 0.045)], sides=6, caps=(False, True) if side > 0 else (False, True))
    return P


# ------------------------------------------------------------------ the motion: what moves between the cylinder and the wheels
CRANK_AT = {"L": math.pi, "R": math.pi / 2}      # where each side's crank stands at rest (from +Y toward +Z): the right a quarter turn from the left, as real ones are


def crank_of(cfg, stub, side):
    M = cfg.get("motion")
    if not M or stub not in M["coupled"] + [M["main"]]:
        return None
    s = 1 if side == "L" else -1
    out = (M["x_main"] if stub == M["main"] else M["x_side"]) + 0.03
    return (CRANK_AT[side], M["throw"], s * 0.08, s * (out - GAUGE_X))


def motion(cfg):
    """rod_side_L/R, rod_main_L/R and piston_L/R (the crosshead and its rod), each round its own pivot, standing where the cranks put them at rest.
    The game turns them by the crank alone: a wheel says `crank` (its throw) and `crank_at` (its angle at rest, from the back toward the top)."""
    M, tris = cfg["motion"], {}
    hub = {w[0]: (w[1], w[2]) for w in cfg["wheels"]}
    cx, cz, throw, L = M["cyl_x"], M["cyl_z"], M["throw"], M["len"]
    h, t = M["rod_h"], 0.035
    for side, s in (("L", 1), ("R", -1)):
        a = CRANK_AT[side]
        off = Vector((0, math.cos(a) * throw, math.sin(a) * throw))
        if len(M["coupled"]) > 1:
            y0, z0 = hub[M["coupled"][0]]
            P = Part("rod_side_" + side)
            P.tone = M["tone"]
            ys = [hub[k][0] - y0 for k in M["coupled"]]
            beam(P, STEEL, Vector((0, 0, 0)), Vector((0, ys[-1], 0)), h, t, up=X)
            for y in ys:
                box(P, BRASS, (0, y, 0), (t + 0.012, 0.17, h * 1.5))
            o, tris[P.name] = W.finish(P, Vector((s * M["x_side"], y0, z0)) + off, props={"wheel": "wheel_%s_%s" % (M["coupled"][0], side)}, built_at_origin=True)
        my, mz = hub[M["main"]]
        pin = Vector((s * M["x_main"], my, mz)) + off
        cross_y = pin.y - math.sqrt(L * L - (cz - pin.z) ** 2)
        P = Part("rod_main_" + side)
        P.tone = M["tone"]
        beam(P, STEEL, Vector((0, 0, 0)), Vector((0, -L, 0)), h * 1.1, t, up=X)
        box(P, BRASS, (0, 0, 0), (t + 0.02, 0.2, h * 1.7))
        o, tris[P.name] = W.finish(P, pin, props={"wheel": "wheel_%s_%s" % (M["main"], side), "len": L}, built_at_origin=True)
        o.rotation_euler = (math.atan2(-(cz - pin.z), -(cross_y - pin.y)), 0, 0)
        P = Part("piston_" + side)
        P.tone = M["tone"]
        w, ln, hh = M["cross"]
        box(P, STEEL, (0, 0, 0), (w, ln, hh))
        ycyl(P, STEEL, 0, 0, -ln / 2 - 2 * throw - M["gap"] - 0.06, -ln / 2, M["rod_r"], sides=6, caps=(False, False))
        o, tris[P.name] = W.finish(P, Vector((s * cx, cross_y, cz)), built_at_origin=True)
    return tris


def guides(P, cfg, z_top):
    """The two bars the crosshead slides between, and the bracket they hang from (in the body: they stand still)."""
    M = cfg["motion"]
    my = {w[0]: w[1] for w in cfg["wheels"]}[M["main"]]
    y1 = my - M["len"] + M["throw"] + M["cross"][1] / 2 + 0.08
    for s in (-1, 1):
        for k in (-1, 1):
            box(P, IRON, (s * M["cyl_x"], (M["cyl_back"] + y1) / 2, M["cyl_z"] + k * (M["cross"][2] / 2 + 0.018)), (M["cross"][0] * 0.8, y1 - M["cyl_back"], 0.03))
        box(P, IRON, (s * M["cyl_x"], y1, (M["cyl_z"] - M["cross"][2] / 2 - 0.03 + z_top) / 2), (M["cross"][0] * 0.8, 0.05, z_top - M["cyl_z"] + M["cross"][2] / 2 + 0.03))


# ------------------------------------------------------------------ palette and atlas
def prepare_palette(name, extra=None, desat_over=None):
    pal = C.palette(name)
    if "timber" not in pal:                      # reach-flyer's sheet palette has no timber box: borrow steppe-hauler's, the same grey-brown boards
        pal["timber"] = C.palette("steppe-hauler")["timber"]
    if "paint" not in pal:                       # steppe-hauler's has no paint box: its slate boiler is the iron, shifted toward blue (the sheet's cold slate)
        pal["paint"] = {t: tuple(min(1.0, c * k) for c, k in zip(pal["iron"][t], (0.96, 1.03, 1.14))) for t in ("dark", "base", "light")}
    if extra:
        pal.update(extra(pal))
    pal["steel"] = {t: tuple(min(0.92, 0.3 + 0.86 * c) for c in pal["iron"][t]) for t in ("dark", "base", "light")}      # the working rods: the iron rubbed bright, so the eye can follow them round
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


def polished(cell):
    """A swatch with most of its grain rubbed out: on a rod ten centimetres deep the iron's grain reads as the lay of a rope."""
    m = cell.reshape(-1, cell.shape[-1]).mean(axis=0)
    return m + (cell - m) * 0.25


def run(cfg, body_fn):
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.join(ROOT, "docs", "world", "models", "vehicles", cfg["id"] + ".glb")
    pal = prepare_palette(cfg["palette"], cfg.get("palette_extra"), cfg.get("desat"))
    W.PAL.clear()
    W.PAL.update(pal)
    W.TILE.update({PAINT: "paint", BRASS: "brass", STEEL: "steel"})
    W.REF.update({PAINT: 0.6, BRASS: 0.5, STEEL: 0.6})
    W.PALKEY.update({PAINT: "paint", BRASS: "brass", STEEL: "steel"})
    W.LOOK_K.update({"paint": 1.0, "brass": 1.0, "steel": 1.0})
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(TILES, W.SWATCHES)
    tint = lambda key: tuple(pal[key]["light"])
    arr = C.atlas({
        "timber": lambda h, w: C.swatch_cell("timber", h, w, tint("timber")),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, tint("iron")),
        "paint": lambda h, w: C.swatch_cell("iron", h, w, tint("paint")),
        "brass": lambda h, w: C.swatch_cell("iron", h, w, tint("brass")),
        "steel": lambda h, w: polished(C.swatch_cell("iron", h, w, tint("steel"))),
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
            cr = crank_of(cfg, stub, side)
            props = {"r": r} if cr is None else {"r": r, "crank": cr[1], "crank_at": cr[0]}
            o, tris[name] = W.finish(loco_wheel(name, r, 0.11 * i if cr is None else cr[0], kind, spoke, cr, cfg.get("driver_segments", 28)), (sx * GAUGE_X, y, r), props=props, built_at_origin=True)
            i += 1
    if cfg.get("motion"):
        tris.update(motion(cfg))
    for n, loc in cfg["empties"].items():
        e = empty(n, loc)
        for k, v in cfg.get("empty_props", {}).get(n, {}).items():
            e[k] = v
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
    M = cfg.get("motion")
    want = ["body"] + list(cfg["empties"]) + list(hubs)
    if M:
        want += [k + side for side in "LR" for k in (["rod_main_", "piston_"] + (["rod_side_"] if len(M["coupled"]) > 1 else []))]
        main_y = {w[0]: w[1] for w in cfg["wheels"]}[M["main"]]
        front = main_y - M["len"] - M["throw"] - 0.06 - M["cross"][1] / 2
        report("the crosshead clears the cylinder at the end of its stroke", front > M["cyl_back"], "%.2f m past it" % (front - M["cyl_back"]))
        report("the connecting rod is at least 3 cranks long", M["len"] / M["throw"] >= 3, "%.1f" % (M["len"] / M["throw"]))
    report("every named piece is in the file (%d wheels + body + %d more)" % (len(hubs), len(want) - len(hubs) - 1), all(n in names for n in want), "missing: " + ", ".join(n for n in want if n not in names))
    for n, (x, y, r, _) in hubs.items():
        i = names[n]
        t = nodes[i].get("translation", [0, 0, 0])
        lo, hi = bounds(i)
        c = (lo + hi) / 2
        rr = nodes[i].get("extras", {}).get("r")
        report(n + " origin on its axle", abs(t[1] - r) < 0.01 and abs(t[2] + y) < 0.01 and abs(t[0] - x) < 0.01, "at (%.3f, %.3f, %.3f), r %.2f" % (t[0], t[1], t[2], r))
        side = 0 if nodes[i].get("extras", {}).get("crank") else abs(c.x)   # a crank pin stands out on one side only
        report(n + " mesh centred on the hub, r within 2 cm", max(side, abs(c.y), abs(c.z)) < 0.01 and rr is not None and abs(rr - (hi.y - lo.y) / 2) < 0.02, "r=%s measured %.3f" % (rr, (hi.y - lo.y) / 2))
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
