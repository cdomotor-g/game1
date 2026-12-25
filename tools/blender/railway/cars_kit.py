"""What the five carriages and wagons share (docs/art/sheets/{carriage,mail-van,goods-van,goods-truck,guards-van}.md; tools/blender/briefs/railway-2.md).

Each build_<id>.py gives a config and a `build()` that returns its named pieces; `begin(cfg)` makes the palette, the one 1024 px atlas and the
material, `end(cfg, pieces, empties)` finishes the pieces, adds the two wheel pairs and the empties, writes the GLB to railway/staged/ and reads
it back to check it. The primitives (box, beam, tube, lathe, sweep) are the covered wagon's, from vehicles/build_wagon.py.

Metres. The front faces Blender -Y (glTF +Z), the FRONT BUFFER FACES AT Y = 0, the body runs back to +Y; X = 0 is the middle of the track and
Z = 0 the top of the rail, as the engines are. The vehicle's own right looking forward is Blender -X (`RIGHT`): the side the town sees from the platform.
"""
import json
import math
import os
import struct
import sys

import numpy as np
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "vehicles"))
import build_wagon as W  # noqa: E402

C, bh = W.C, W.bh
ROOT = W.ROOT
STAGED = os.path.join(HERE, "staged")
X, Y, Z = W.X, W.Y, W.Z
Part, tube, box, beam, lathe, sweep, empty = W.Part, W.tube, W.box, W.beam, W.lathe, W.sweep, W.empty
rng = W.rng

RIGHT = -1                      # the vehicle's own right, looking forward, is Blender -X (the platform side)
LEFT = -RIGHT
GAUGE_X = 0.75                  # the plane of each wheel, as the engines'
WHEEL_R = 0.4
BUF_X, BUF_Z = 0.85, 1.0        # buffers 1.7 m apart, centres at Z = 1.0
BUF_HEAD = 0.17                 # radius: heads 0.34 across
BEAM_IN = 0.40                  # the buffers stand 0.4 m clear of the beam
REACH = 1.4                     # nothing stands farther than this from the middle of the track


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def trio(base, dark=0.8, light=1.14):
    """A material's dark, base and light from one hex or sRGB triple."""
    b = hexc(base) if isinstance(base, str) else tuple(base)
    return {"dark": tuple(c * dark for c in b), "base": b, "light": tuple(min(1.0, c * light) for c in b)}


def soften(pal, desat=0.32, gain=1.0):
    """A palette entry taken greyer (the painted swatches light up more orange than the drawn sheet's weathered timber): desat 0..1 toward its own luminance."""
    out = {}
    for tone, c in pal.items():
        lum = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
        out[tone] = tuple(min(1.0, (x + (lum - x) * desat) * gain) for x in c)
    return out


def hexes(dark, base, light):
    return {"dark": hexc(dark), "base": hexc(base), "light": hexc(light)}


# ------------------------------------------------------------------ materials: every one is a painted swatch tinted to a palette entry
CAT = {}                         # name -> category id (what the primitives take)


def cat(name):
    return CAT[name]


def _cells(size=128):
    """128 x 128 cells of the 512 grid, keeping out of the swatch strip along the bottom right (x >= 256, y < 40)."""
    out = []
    for y0 in range(0, 512, size):
        for x0 in range(0, 512, size):
            if x0 + size > 256 and y0 < 40:
                continue
            out.append((x0, y0, x0 + size, y0 + size))
    return out


def begin(cfg):
    """cfg: id, materials {name: (swatch, {dark, base, light} sRGB, metres per tile)}. Lays the atlas out, makes the one material, empties the scene."""
    mats = cfg["materials"]
    cells = _cells(128 if len(mats) <= 14 else 64)
    assert len(mats) <= len(cells), "too many materials for the atlas"
    CAT.clear()
    W.TILE.clear(), W.REF.clear(), W.PALKEY.clear(), W.PAL.clear()
    tiles = {}
    for i, (name, (swatch, pal, ref)) in enumerate(mats.items()):
        CAT[name] = 20 + i
        W.TILE[20 + i] = name
        W.REF[20 + i] = ref
        W.PALKEY[20 + i] = name
        W.LOOK_K[name] = 1.0
        W.PAL[name] = {k: tuple(v) for k, v in pal.items()}
        tiles[name] = cells[i]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.layout(tiles, W.SWATCHES)
    makers = {}
    for name, (swatch, pal, ref) in mats.items():
        light = tuple(pal[cfg.get("tint", {}).get(name, "light")])                     # cfg["tint"]: a material tinted with its base or dark tone, not the light one
        if swatch is None:                                                     # a plain colour (glass, a lit window)
            makers[name] = (lambda col: (lambda h, w: np.tile(np.array(col, float), (h, w, 1))))(light)
        elif callable(swatch):                                                 # a generated texture, tinted: swatch(h, w, light colour)
            makers[name] = (lambda fn, col: (lambda h, w: fn(h, w, col)))(swatch, light)
        else:
            makers[name] = (lambda sw, col: (lambda h, w: C.swatch_cell(sw, h, w, col)))(swatch, light)
    arr = C.atlas(makers)
    img = bh.make_image(arr)
    W.MAT.clear()
    W.MAT.append(C._atlas_material("house", img)[0])
    rng.seed(cfg.get("seed", 5))
    bh.rng.seed(cfg.get("seed", 5) + 1)


# ------------------------------------------------------------------ small primitives
def quad(P, c, pts, n):
    """One flat face through pts, facing along n."""
    f = P.face([P.bm.verts.new(p) for p in pts], c)
    if f:
        f.normal_update()
        if f.normal.dot(Vector(n)) < 0:
            f.normal_flip()
    return f


def pyramid(P, c, centre, n, size, height):
    """A rivet head or a stud: four triangles on a square base, standing on a wall whose outward normal is n (no base face: it is on the wall)."""
    n = Vector(n).normalized()
    a = X if abs(n.x) < 0.9 else Y
    u = n.cross(a).normalized()
    v = n.cross(u).normalized()
    ctr = Vector(centre)
    h = size / 2
    corners = [ctr + u * h + v * h, ctr - u * h + v * h, ctr - u * h - v * h, ctr + u * h - v * h]
    top = P.bm.verts.new(ctr + n * height)
    vs = [P.bm.verts.new(p) for p in corners]
    for k in range(4):
        f = P.face([vs[k], vs[(k + 1) % 4], top], c)
        if f:
            f.normal_update()
            if f.normal.dot(n) < 0:
                f.normal_flip()


def rivets(P, c, pts, n, size=0.045, height=0.014):
    for p in pts:
        pyramid(P, c, p, n, size, height)


def boarded(P, c, o, u, v, n, la, lb, count, groove=0.012, tones=(0.86, 1.12), tone_seed=None):
    """A wall of `count` boards. o: a corner of the wall; u: unit vector along each board, la its length; v: unit vector across the boards,
    lb the width of the whole wall; n: the outward normal. Each board is a flat face with its two edges bevelled in by `groove`, so the joints
    read as grooves, for six triangles a board. The wall needs a solid slab behind it."""
    o, u, v, n = Vector(o), Vector(u), Vector(v), Vector(n)
    w = lb / count
    for k in range(count):
        P.tone = rng.uniform(*tones)
        b0, b1 = k * w, (k + 1) * w
        d = min(groove, w * 0.3)
        p = lambda a, b, h=0.0: o + u * a + v * b + n * h
        t = P.tone
        quad(P, c, [p(0, b0 + d), p(la, b0 + d), p(la, b1 - d), p(0, b1 - d)], n)
        P.tone = t * 0.62                                                          # the joints, darker
        quad(P, c, [p(0, b0, -d), p(la, b0, -d), p(la, b0 + d), p(0, b0 + d)], n)
        quad(P, c, [p(0, b1 - d), p(la, b1 - d), p(la, b1, -d), p(0, b1, -d)], n)
    P.tone = 1.0


def rail_x(P, c, x, y0, y1, z0, z1, t=0.05, w=0.05):
    """A flat diagonal strap from (y0, z0) to (y1, z1) laid on a side wall at x (an X brace)."""
    beam(P, c, Vector((x, y0, z0)), Vector((x, y1, z1)), w, t, up=X)


def hanging_chain(P, pts, r=0.012):
    tube(P, CAT["iron"], [Vector(p) for p in pts], [r] * len(pts), sides=3)


# ------------------------------------------------------------------ the wheels: each pair with its axle is one piece
def wheel_pair(name, y, phase):
    """Two spoked iron wheels 0.8 m across, treads 1.435 m apart, on one axle; built round the axle's middle, which is (0, y, 0.4)."""
    P = Part(name)
    P.tone = rng.uniform(0.95, 1.05)
    iron = CAT["iron"]
    R = WHEEL_R
    for sx in (-1, 1):
        x0 = sx * GAUGE_X
        seg = 20
        pts, axes = [], []
        for i in range(seg):
            a = 2 * math.pi * i / seg + phase
            r = Vector((0, math.cos(a), math.sin(a)))
            pts.append(r * (R - 0.03) + X * x0)
            axes.append((X, r))
        sweep(P, iron, pts, axes, 0.06, 0.03, closed=True)                            # the tyre
        pts2 = [p - X * sx * 0.045 for p in pts]                                       # the flange, a thin ring on the inner side
        sweep(P, iron, pts2, [(X, r) for _, r in axes], 0.015, 0.045, closed=True)
        lathe(P, iron, (x0, 0, 0), X, Y, [(-0.1, 0.07, 0.07), (-0.07, 0.115, 0.115), (0.07, 0.115, 0.115), (0.1, 0.07, 0.07)], sides=8, caps=(True, True))
        P.smooth = False
        for k in range(8):
            a = 2 * math.pi * k / 8 + phase
            d = Vector((0, math.cos(a), math.sin(a)))
            beam(P, iron, d * 0.1 + X * x0, d * (R - 0.04) + X * x0, 0.04, 0.05, up=X)
    P.smooth = True
    lathe(P, iron, (-1.0, 0, 0), X, Y, [(0, 0.05, 0.05), (2.0, 0.05, 0.05)], sides=8, caps=(True, True))      # the axle, out to the boxes
    return P, (0, y, R)


# ------------------------------------------------------------------ the underframe, the buffers and the coupling, from one set of numbers
def buffer_at(P, x, y_beam, sg, L=None):
    """One iron buffer: a stem from the beam face and a round head, whose face is 0.4 m from the beam. sg is -1 at the front, +1 at the back."""
    iron = CAT["iron"]
    y_face = y_beam + sg * (BEAM_IN - 0.12)
    y_head = y_beam + sg * BEAM_IN
    W_ = lambda a, b: (min(a, b), max(a, b))
    ya, yb = W_(y_beam, y_face)
    K_ycyl(P, iron, x, BUF_Z, ya, yb + 1e-6, 0.075, 8)                          # the stem
    ya, yb = W_(y_face, y_head)
    K_ycyl(P, iron, x, BUF_Z, ya, yb, BUF_HEAD, 14)                               # the head
    ya, yb = W_(y_beam, y_beam + sg * 0.05)
    K_ycyl(P, iron, x, BUF_Z, ya, yb, 0.13, 10)                                   # the collar against the beam


def K_ycyl(P, c, x, z, y0, y1, r, sides=10, caps=(True, True)):
    return lathe(P, c, (x, y0, z), Y, X, [(0, r, r), (y1 - y0, r, r)], sides=sides, caps=caps)


def coupling(P, y_beam, sg):
    """A hook in the middle of the beam and a short chain hanging from it; it reaches no further than the buffer faces."""
    iron = CAT["iron"]
    yo = y_beam + sg * 0.20
    tube(P, iron, [Vector((0, y_beam, BUF_Z)), Vector((0, yo, BUF_Z)), Vector((0, yo + sg * 0.03, BUF_Z - 0.09))], [0.034, 0.03, 0.026], sides=5)
    hanging_chain(P, [(0.09, y_beam + sg * 0.14, BUF_Z - 0.10), (0.13, y_beam + sg * 0.15, BUF_Z - 0.26), (0.05, y_beam + sg * 0.16, BUF_Z - 0.36),
                      (-0.05, y_beam + sg * 0.16, BUF_Z - 0.36), (-0.13, y_beam + sg * 0.15, BUF_Z - 0.26), (-0.09, y_beam + sg * 0.14, BUF_Z - 0.10)], 0.014)


def underframe(P, L, axles, beam_cat=None, beam_w=2.3, sole_x=0.92, deck_top=1.2, truss=False):
    """The beams, buffers, couplings, solebars, springs and axle boxes. `axles` are the two axles' Y. The beam faces are at BEAM_IN and L - BEAM_IN."""
    iron = CAT["iron"]
    bc = CAT[beam_cat] if beam_cat else iron
    yb0, yb1 = BEAM_IN, L - BEAM_IN
    P.tone = 1.0
    for yb, sg in ((yb0, -1), (yb1, 1)):
        box(P, bc, (0, yb + sg * 0.09 * -1, BUF_Z), (beam_w, 0.18, 0.32))                # the buffer beam (its face at yb, its body behind)
        for sx in (-1, 1):
            buffer_at(P, sx * BUF_X, yb, sg)
        coupling(P, yb, sg)
    for sx in (-1, 1):
        box(P, iron, (sx * sole_x, L / 2, 1.0), (0.09, L - 0.7, 0.28))                       # the solebars
        for y in (axles[0], axles[1]):
            box(P, iron, (sx * 0.985, y, 0.4), (0.12, 0.24, 0.22))                           # the axle box
            for k, (ln, z) in enumerate(((1.4, 0.64), (1.1, 0.69), (0.8, 0.74))):         # the leaf spring, three leaves
                box(P, iron, (sx * 0.985, y, z), (0.07, ln, 0.045))
            for dy in (-0.55, 0.55):
                box(P, iron, (sx * 0.985, y + dy, 0.8), (0.06, 0.07, 0.3))                  # its hangers up to the solebar
            box(P, iron, (sx * 0.985, y, 0.55), (0.05, 0.2, 0.1))
    for y in (yb0 + 0.3, axles[0] - 0.3, L / 2, axles[1] + 0.3, yb1 - 0.3):
        box(P, iron, (0, y, 1.0), (2 * sole_x, 0.12, 0.22))                                 # cross members
    # the brake gear: a pull rod each side and a cross shaft
    for sx in (-1, 1):
        box(P, iron, (sx * 0.78, L / 2, 0.82), (0.04, axles[1] - axles[0] - 0.5, 0.05))
    if truss:
        for sx in (-1, 1):
            tube(P, iron, [Vector((sx * 0.7, axles[0] + 0.2, 0.9)), Vector((sx * 0.7, L / 2 - 0.5, 0.66)), Vector((sx * 0.7, L / 2 + 0.5, 0.66)), Vector((sx * 0.7, axles[1] - 0.2, 0.9))],
                 [0.018] * 4, sides=4)
            box(P, iron, (sx * 0.7, L / 2 - 0.5, 0.8), (0.04, 0.05, 0.22))
            box(P, iron, (sx * 0.7, L / 2 + 0.5, 0.8), (0.04, 0.05, 0.22))
    return P


# ------------------------------------------------------------------ round fittings shared by several kinds (railway 3)
def arch_plate(P, c, y, sg, hw, z0, ze, rise, n=8, xr=None):
    """A flat plate closing the end of a curved roof: flat foot at z0, top following the roof's arch ze + rise * (1 - (x/hw)^2), facing sg along Y."""
    xr = xr or hw                                                                  # the plate spans -xr..xr; the arch itself is hw wide
    xs = [-xr + 2 * xr * i / n for i in range(n + 1)]
    zt = [max(z0 + 1e-4, ze + rise * (1 - (x / hw) ** 2)) for x in xs]
    for i in range(n):
        quad(P, c, [(xs[i], y, z0), (xs[i + 1], y, z0), (xs[i + 1], y, zt[i + 1]), (xs[i], y, zt[i])], (0, sg, 0))


def brass_vent(P, c, x, y, z0, scale=1.0):
    """The sheet's ventilator: a round brass base, a louvred drum, a small cap and a knob."""
    s = scale
    rows = [(0, .15, .15), (.03, .15, .15), (.05, .105, .105), (.065, .11, .11), (.09, .125, .125), (.11, .105, .105), (.14, .125, .125), (.16, .105, .105),
            (.19, .125, .125), (.2, .125, .125), (.215, .18, .18), (.25, .165, .165), (.27, .06, .06), (.29, .05, .05), (.31, .05, .05), (.33, 0.0, 0.0)]
    lathe(P, c, (x, y, z0), Z, X, [(t * s, a * s, b * s) for t, a, b in rows], sides=8, caps=(True, False))


def sack(P, c, base, r, h, lean=(0.0, 0.0), tone=1.0, sides=8):
    """A slumped sack: wider than tall, a tied neck, leaning by `lean` (x, y metres of top over its foot)."""
    w = Vector((lean[0], lean[1], 1.0)).normalized()
    P.tone = tone
    rows = [(0, .5 * r, .45 * r), (.13 * h, .95 * r, .88 * r), (.42 * h, r, .94 * r), (.7 * h, .78 * r, .72 * r), (.84 * h, .3 * r, .28 * r),
            (.88 * h, .36 * r, .34 * r), (.92 * h, .22 * r, .2 * r), (h, .34 * r, .3 * r), (1.04 * h, 0, 0)]
    lathe(P, c, Vector(base), w, X, rows, sides=sides, caps=(True, False))
    P.tone = 1.0


def round_lamp(P, body_c, glass_c, cap_c, pos, out, r=0.075, h=0.2, sides=8, G=None, spot=None):
    """A round lamp: an upright drum, a round glass facing `out` (a unit vector across the drum), a cap and a ring handle. pos is the drum's foot."""
    pos, out = Vector(pos), Vector(out).normalized()
    lathe(P, body_c, pos, Z, X, [(0, r * .85, r * .85), (.03, r, r), (h, r, r), (h + .015, r * .75, r * .75)], sides=sides, caps=(False, True))
    ctr = pos + Vector((0, 0, h * 0.5))
    GP = G or P                                                                     # the glass can be a piece of its own (the game lights it)
    lathe(GP, glass_c, ctr + out * (r - 0.01), out, Z, [(0, r * .62, r * .62), (0.022, r * .5, r * .5), (0.022, 0, 0)], sides=sides, caps=(True, False))
    if spot:                                                                        # a small bright spot on the lens
        GP.tone = spot
        lathe(GP, glass_c, ctr + out * (r + 0.008), out, Z, [(0, r * .2, r * .2), (0.004, r * .2, r * .2), (0.004, 0, 0)], sides=6, caps=(True, False))
        GP.tone = 1.0
    lathe(P, cap_c, pos + Vector((0, 0, h + .01)), Z, X, [(0, r * 1.18, r * 1.18), (.025, r * 1.1, r * 1.1), (.07, 0, 0)], sides=sides, caps=(False, False))
    side = out.cross(Z).normalized()
    top = pos + Vector((0, 0, h + .07))
    ring = [top + side * (math.cos(a) * .04) + Vector((0, 0, math.sin(a) * .04 + .03)) for a in [k * math.pi / 3 for k in range(6)]]
    tube(P, cap_c, ring + [ring[0]], [0.008] * 7, sides=3)


# ------------------------------------------------------------------ export, report, check
def end(cfg, pieces, empties, out=None):
    """pieces: {name: (Part, origin)}, 'body' first. Adds wheel_F and wheel_B and the two hitches; writes staged/<id>.glb; prints and checks."""
    L = cfg["length"]
    ax = cfg["axles"]
    tris = {}
    ph = 0.0
    allp = dict(pieces)
    allp["wheel_F"] = wheel_pair("wheel_F", ax[0], 0.0)
    allp["wheel_B"] = wheel_pair("wheel_B", ax[1], 0.19)
    order = ["body"] + [k for k in allp if k not in ("body", "wheel_F", "wheel_B")] + ["wheel_F", "wheel_B"]
    info = {}
    for name in order:
        P, org = allp[name]
        props = {"r": WHEEL_R} if name.startswith("wheel") else None
        obj, tris[name] = W.finish(P, org, props=props, built_at_origin=name.startswith("wheel"))
        info[name] = (org, obj)
    emp = {"hitch_front": (0, 0.0, BUF_Z), "hitch_back": (0, L, BUF_Z)}
    emp.update(empties)
    for n, loc in emp.items():
        empty(n, loc)
    total = sum(tris.values())
    out = out or os.path.join(STAGED, cfg["id"] + ".glb")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True, export_apply=True, export_extras=True,
        export_texcoords=True, export_normals=True, export_vertex_color="MATERIAL",
        export_materials="EXPORT", export_image_format="AUTO", export_jpeg_quality=82,
        export_cameras=False, export_lights=False, export_animations=False,
    )
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    bpy.context.view_layer.update()
    for name in order:
        org, obj = info[name]
        co = np.array([(obj.matrix_world @ v.co)[:] for v in obj.data.vertices])
        lo, hi = co.min(0), co.max(0)
        print("PIECE %-11s origin (%.2f, %.2f, %.2f)  size %.2f x %.2f x %.2f  tris %d" % (name, *obj.location, *(hi - lo), tris[name]))
    for n, loc in emp.items():
        print("EMPTY %-11s at (%.2f, %.2f, %.2f)" % (n, *loc))
    print("CARS_TRIANGLES", cfg["id"], total, {k: v for k, v in tris.items()})
    print("CARS_BYTES", os.path.getsize(out))
    ok = check(cfg, out, tris, emp, list(allp))
    print("CARS_CHECKS", cfg["id"], "PASS" if ok else "FAIL")
    print("CARS_OUT", out)
    return ok


def check(cfg, path, tris, emp, names_wanted):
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
        t = nodes[i].get("translation", [0, 0, 0])
        return Vector(acc["min"]) + Vector(t), Vector(acc["max"]) + Vector(t)
    want = list(names_wanted) + list(emp)
    report("every named piece and empty is in the file", all(n in names for n in want), "missing: " + ", ".join(n for n in want if n not in names))
    L = cfg["length"]
    for n, y in zip(("wheel_F", "wheel_B"), cfg["axles"]):
        i = names[n]
        t = nodes[i].get("translation", [0, 0, 0])
        lo, hi = bounds(i)
        rr = nodes[i].get("extras", {}).get("r")
        c = (lo + hi) / 2
        report(n + " origin on the axle (0, %.2f, %.2f), r = 0.4" % (y, WHEEL_R), abs(t[0]) < 0.01 and abs(t[1] - WHEEL_R) < 0.01 and abs(t[2] + y) < 0.01 and rr is not None and abs(rr - WHEEL_R) < 0.02,
               "at (%.3f, %.3f, %.3f) r=%s" % (t[0], t[1], t[2], rr))
        report(n + " measured 0.8 m across", abs((hi.y - lo.y) - 0.8) < 0.04 and abs(c.y - WHEEL_R) < 0.01, "%.3f" % (hi.y - lo.y))
    # the world bounds of everything but the wheels
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for n, i in names.items():
        if n.startswith("load_"):
            a, b = bounds(i)
            report("%s no higher than %.1f m and inside the sides" % (n, cfg["load_top"]), b.y <= cfg["load_top"] + 0.01 and max(abs(a.x), abs(b.x)) <= 1.1, "top %.3f, x %.3f..%.3f" % (b.y, a.x, b.x))
        if "mesh" in nodes[i] and not n.startswith("wheel") and not n.startswith("load_"):
            a, b = bounds(i)
            lo = Vector(map(min, lo, a))
            hi = Vector(map(max, hi, b))
    for n in ("wheel_F", "wheel_B"):
        a, b = bounds(names[n])
        lo.x, hi.x = min(lo.x, a.x), max(hi.x, b.x)
    report("front buffer faces at Y = 0", abs(hi.z) < 0.01, "%.3f" % hi.z)
    report("%.1f m over the buffers" % L, abs(-lo.z - L) < 0.02, "%.3f" % -lo.z)
    report("nothing more than %.1f m from the middle of the track" % REACH, max(abs(lo.x), abs(hi.x)) <= REACH + 1e-3, "x %.3f .. %.3f" % (lo.x, hi.x))
    report("body top %.2f m" % cfg["top"], abs(hi.y - cfg["top"]) < 0.05, "%.3f" % hi.y)
    loads = {k: v for k, v in tris.items() if k.startswith("load_")}
    total = sum(v for k, v in tris.items() if k not in loads)
    report("under %d triangles%s" % (cfg["tris"], " (empty)" if loads else ""), total < cfg["tris"], str(total))
    for k, v in loads.items():
        report("%s under %d triangles" % (k, cfg["load_tris"]), v < cfg["load_tris"], str(v))
    size = os.path.getsize(path)
    report("file under 1 MB", size < 1_000_000, "%.2f MB" % (size / 1e6))
    imgs = j.get("images", [])
    report("one image, JPEG", len(imgs) == 1 and imgs[0].get("mimeType") == "image/jpeg", str([i.get("mimeType") for i in imgs]))
    report("no blended material", all(m.get("alphaMode", "OPAQUE") != "BLEND" for m in j.get("materials", [])))
    return ok


def argv():
    a = sys.argv
    return a[a.index("--") + 1:] if "--" in a else []
