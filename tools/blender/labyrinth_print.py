"""The Labyrinth to print (P-120): its gate, and the seven room tiles that are laid against each other to make a maze.

    blender --background --python tools/blender/labyrinth_print.py -- [gate] [tiles] [straight ...] [--out FOLDER] [--voxel 0.15]

Everything is at twice the town's scale, 4.175 mm to the metre, so the gate and the rooms go together: a room is 20.9 mm square, the round chamber
62.6 mm (three rooms by three). The gate is its own model, made solid by print_solid.py --scenery with OVERRIDES['labyrinth-gate']. The tiles are drawn
here from the rooms' own numbers (data/labyrinth.json, build_labyrinth.py): no ceilings, walls two metres high instead of three so that fingers and
figures get in, and the doorways open at the top, so nothing hangs over anything. A stair is a floor of treads: on the table it stays level.
"""
import json
import math
import os
import subprocess
import sys

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "railway")]
import rail_print as R      # noqa: E402
import build_labyrinth_gate as H      # noqa: E402  (the gate's own hill and sizes)

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
MODEL = os.path.join(ROOT, "docs", "world", "models", "labyrinth", "gate.glb")
DATA = json.load(open(os.path.join(ROOT, "data", "labyrinth.json"), encoding="utf8"))
K, B = R.MM_PER_M_BIG, R.BASE_MM
UP, BACK = 0.7, 4.94                     # the gate's ground is 0.7 m under its threshold; the middle of its plot is 4.94 m behind it
PLOT = (12.15, 8.40)                     # half the plot, m
CELL, ROOM, DOOR = DATA["cellM"] / 2, DATA["roomM"], DATA["doorM"]
WALL = 2.0                               # m
GAP = 0.10                               # mm each tile stands back from the line between two
JOINT = 0.55                             # mm: how wide the joints between the stones are cut
NAMES = {"straight": ["PASSAGE"], "broken": ["FALLEN", "WALL"], "corner": ["TURN"], "tee": ["THREE", "WAYS"], "dead": ["DEAD", "END"], "stair": ["STAIR"],
         "chamber": ["THE ROUND", "CHAMBER"]}


# ------------------------------------------------------------------ the gate
def earth():
    """The hill the gate stands in, with a skirt down into the base: in the game it is only a skin of turf, which would print as a wall round nothing."""
    st, roof = .2, H.TOP + .62
    at = {}
    for i in range(-62, 63):
        for j in range(94):
            x, z = i * st, 5.2 - j * st
            y = H.height(x, z) - .04 + UP
            if abs(x) < H.HW - .5 and H.BK + .5 < z < H.F - .5 and y <= roof - 1.2 + UP:
                y = .12                                  # under the roof: the building is solid there anyway
            if y >= .1:                                  # lower than this print_solid.py takes it for the ground
                at[i, j] = (x, -z - BACK, y)
    bm = bmesh.new()
    vs = {q: bm.verts.new(p) for q, p in at.items()}
    for i, j in at:
        q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        if all(k in at for k in q):
            bm.faces.new([vs[k] for k in q])
    rim = [e for e in bm.edges if e.is_boundary]
    down = bmesh.ops.extrude_edge_only(bm, edges=rim)["geom"]
    for v in down:
        if isinstance(v, bmesh.types.BMVert):
            v.co.z = -.4
    me = bpy.data.meshes.new("earth")
    bm.to_mesh(me)
    bm.free()
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("earth", me))


def gate(out, v):
    glb = os.path.join(out, "gate-bare.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=MODEL)
    for o in list(bpy.data.objects):
        if o.name.startswith("leaf"):                    # the bronze doors are thinner than a line and stand open: the doorway is a recess
            bpy.data.objects.remove(o)
    for o in bpy.data.objects:
        if o.parent is None:
            o.location.z += UP
            o.location.y -= BACK
    earth()
    bpy.ops.export_scene.gltf(filepath=glb, export_materials="NONE", export_yup=True)
    hx, hy = PLOT[0] * K, PLOT[1] * K
    g = R.Grid((-hx - 1, -hy - 1, 0.0), (hx + 1, hy + 1, B + .2), 0.15)
    R.base(g, -hx, hx, -hy, hy)
    R.cut_text(g, ["THE", "LABYRINTH"], (0.0, 0.0), height_mm=4.0, along="x")
    spec = {"mmPerM": K, "baseMm": B, "tops": R.rect_tops(-hx, hx, -hy, hy, K)}
    base = os.path.join(out, "base.stl")
    rep = R.mesh_and_check(g.S, g, spec, base, None, "gate-base")
    if not rep["ok"]:
        raise SystemExit("PRINT_FAILED gate base: " + json.dumps(rep))
    sc = {"hero": "labyrinth-gate", "modelPath": glb, "mmPerM": K, "baseMm": B, "tops": spec["tops"], "baseHulls": [rep["triangles"]], "baseStl": base, "room": None,
          "keepWithin": [-hx + .28, hx - .28, -hy + .28, hy - .28], "heroSpec": {"fit": [-1, 1, -1, 1], "onto": [-1, 1, -1, 1]}}
    sp = os.path.join(out, "gate.scenery.json")
    json.dump(sc, open(sp, "w"))
    cmd = [sys.executable if "python" in os.path.basename(sys.executable) else bpy.app.binary_path]
    script = os.path.join(HERE, "print_solid.py")
    cmd += [os.path.join(HERE, "bpy_run.py"), script] if "python" in cmd[0] else ["--background", "--python", script]
    cmd += ["--", "labyrinth-gate", "--scenery", sp, "--voxel", str(v), "--tris", "50000", "--out", os.path.join(out, "gate.stl"), "--report", os.path.join(out, "gate.report.json")]
    if subprocess.run(cmd, cwd=ROOT).returncode:
        raise SystemExit("PRINT_FAILED gate (see above)")


# ------------------------------------------------------------------ the tiles
DIR = {"s": (0, -1), "n": (0, 1), "e": (1, 0), "w": (-1, 0)}        # on the print, y is up the plan: s, towards the gate, is -y


def tile(name, out, v=0.1):
    spec = DATA["pieces"][name]
    cells = spec.get("cells", 1)
    h = cells * CELL * K - GAP - R.CHAMFER_MM                        # half the top of the base; its foot stands CHAMFER further out
    top = B + WALL * K
    g = R.Grid((-h - 1, -h - 1, 0.0), (h + 1, h + 1, top + 1.0), v)
    R.base(g, -h, h, -h, h)
    X, Y = np.meshgrid(g.c[0], g.c[1], indexing="ij")
    onto = (np.abs(X) <= h) & (np.abs(Y) <= h)
    r, d, open_ = ROOM * K, DOOR * K, spec["open"]
    Rr = 6.0 * K                                                     # the round chamber's wall
    big = name == "chamber"

    # the floor's plan: the room, and a way out through each open side between two jambs
    clear = (np.hypot(X, Y) <= Rr) if big else (np.abs(X) <= r) & (np.abs(Y) <= r)
    jamb = (cells * CELL - DATA["jambM"]) * K
    for s in open_:
        dx, dy = DIR[s]
        a, o = (np.abs(X), Y * dy) if dy else (np.abs(Y), X * dx)
        clear |= (a <= r) & (o > 0) & (o <= jamb)
        clear |= (a <= d) & (o > 0)
    wall = onto & ~clear
    zc = g.c[2]
    height = np.where(wall, top, 0.0)

    if name == "broken":                                             # the wall on the east has come down into the room: a torn top, and a slope of stones
        t = Y / K
        torn = np.interp(t, [-1.75, -1.3, -.8, -.45, .1, .55, .9, 1.35, 1.75], [2.0, 1.55, 1.6, .75, .45, .8, .7, 1.5, 2.0])
        height = np.where(wall & (X > 0) & (np.abs(Y) < r), B + torn * K, height)
        for x, y, q, z in ((1.55, .1, .62, .75), (1.30, -.45, .40, .50), (1.25, .62, .38, .46), (.92, .15, .36, .40), (.62, -.40, .22, .26), (.55, .55, .20, .24), (1.35, 1.10, .26, .30), (.95, -.95, .22, .24)):
            a = .7 * x + 2.1 * y                                     # a squared stone, turned, its top not level
            u, w = (X - x * K) * math.cos(a) + (Y - y * K) * math.sin(a), -(X - x * K) * math.sin(a) + (Y - y * K) * math.cos(a)
            m = (np.maximum(np.abs(u), np.abs(w) * 1.25) <= q * K) & onto
            height = np.where(m, np.maximum(height, B + z * K + .16 * u), height)
    if big:                                                          # the low stone block, straw heaped behind it, a column each side of the way in
        m = np.hypot(X, Y - 2.5 * K)
        height = np.where(m <= 1.24 * K, np.maximum(height, B + .75 * K), height)
        for x, y, a, b, z in ((-2.0, 4.6, 1.1, .85, .42), (-.7, 5.0, 1.25, .75, .55), (.6, 4.95, 1.05, .7, .38), (3.3, 3.8, .95, .9, .34)):
            q = ((X / K - x) / a) ** 2 + ((Y / K - y) / b) ** 2
            height = np.where(q < 1, np.maximum(height, B + z * K * np.sqrt(np.clip(1 - q, 0, 1))), height)
        yc = -(math.sqrt(36 - ROOM ** 2) - .62)
        for s in (-1, 1):
            m = np.hypot(X - s * (ROOM + .42) * K, Y - yc * K)
            height = np.where(m <= .28 * K, top + .35, height)

    # the joints between the stones, cut into the floor and into the tops of the walls
    j = JOINT / 2
    line = lambda q, p, off=0.0: np.abs((q - off + p / 2) % p - p / 2) <= j                                                       # noqa: E731
    p = .875 * K
    row = np.floor(Y / p).astype(int)
    paving = line(Y, p) | (np.abs((X - np.where(row % 2 == 0, 0, p / 2) + p / 2) % p - p / 2) <= j)
    if name == "stair":                                              # ten treads, each leaning down away from the gate; the stones of a tread are long
        q = (Y / K + 1.55) / .31
        on = (q >= 0) & (q < 10) & (np.abs(X) <= r) & ~wall
        height = np.where(on, B + 1.5 * (1 - (q % 1)) * .62, height)
        paving = paving & ~on
        for s in (-1, 1):                                            # its two red columns stand in the corners by the way in
            m = np.hypot(X - s * (ROOM - .16) * K, Y + 2.02 * K)
            height = np.where(m <= .24 * K, top + .35, height)
    solid = zc[None, None, :] <= height[:, :, None]
    g.S |= solid & onto[:, :, None]
    floor_ = onto & (height == 0)
    lay = g.rng(2, B - .40, B + .05)
    g.S[:, :, lay] &= ~(floor_ & paving)[:, :, None]
    whole = wall & (height >= top - 1e-6)
    if big:
        ang = np.degrees(np.arctan2(Y, X))
        rad = np.hypot(X, Y)
        cuts = (np.abs((ang + 5) % 10 - 5) * math.pi / 180 * rad <= j) & (rad < 7.05 * K) | (np.abs(rad - 7.05 * K) <= j)
        cuts |= (rad > 7.05 * K) & (line(X, 1.875 * K) | line(Y, 1.875 * K))          # and squared blocks out to the corners
    else:
        shut = {s: s not in open_ for s in DIR}                      # a jamb is one stone: only a whole wall has joints
        cuts = line(X, 1.05 * K, .52 * K) & (np.abs(Y) >= np.abs(X)) & np.where(Y > 0, shut["n"], shut["s"]) \
            | line(Y, 1.05 * K, .52 * K) & (np.abs(X) > np.abs(Y)) & np.where(X > 0, shut["e"], shut["w"])
    lay = g.rng(2, top - .45, top + .05)
    g.S[:, :, lay] &= ~(whole & cuts)[:, :, None]
    # its name, cut under it
    R.cut_text(g, NAMES[name], (0.0, 0.0), height_mm=4.0 if big else 2.6, along="x", narrow=1.0 if big else .85)
    sp = {"mmPerM": K, "baseMm": B, "tops": R.rect_tops(-h, h, -h, h, K)}
    R.MAX_TRIS = 40000 if big else 16000
    f = "room-%s" % name
    rep = R.mesh_and_check(g.S, g, sp, os.path.join(out, f + ".stl"), None, f)
    rep["scaleMmPerM"] = K
    R.save(rep, os.path.join(out, f + ".report.json"), f)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[argv.index("--out") + 1] if "--out" in argv else "/tmp/labyrinth-print"
    v = float(argv[argv.index("--voxel") + 1]) if "--voxel" in argv else 0.15
    os.makedirs(out, exist_ok=True)
    names = [n for n in NAMES if n in argv or "tiles" in argv or not {"gate", "tiles", *NAMES} & set(argv)]
    for n in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        tile(n, out)
    if "gate" in argv or len(names) == len(NAMES) and "tiles" not in argv:
        gate(out, v)


main()
