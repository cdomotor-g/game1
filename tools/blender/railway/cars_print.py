"""The prints of the five carriages and wagons and the truck's four loads: one watertight solid a file, no supports, the buildings' rules
(components.json buildingModel.print): base 3 mm, foot 0.6 mm, chamfer 0.35 mm, nothing under 0.6 mm, nothing leaning past 45 degrees over nothing.

    blender --background --python tools/blender/railway/cars_print.py -- <id> [<id> ...]      (ids: goods-truck goods-van mail-van guards-van carriage truck-loads)

Scale 4.175 mm to the metre (twice the town's, as the printed signal and buffer stop), so a train stands on a shelf with them.
Each stands on a plain rectangular base with the two rails and the sleepers raised on it; the base ends exactly at the buffer faces (Y = 0 and the length),
so prints set end to end make a train. The model (staged/<id>.glb: body and the two wheel pairs) is rasterised into a voxel grid; what is thinner than
0.25 mm is dropped (chains, hooks, lamps, rungs), what is thin but real is thickened to 0.6 mm, the underframe becomes one solid block down to the base between
the wheels, the porches are filled, recesses are cut where windows and openings are, and every overhang is wedged back at 45 degrees. Then rail_print's mesher
and print_solid's `check_solid`; the report is saved as <file>.report.json and must read ok.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import print_solid as PS  # noqa: E402
import rail_print as RP  # noqa: E402

K = RP.MM_PER_M_BIG                  # 4.175 mm to the metre
B, FOOT, CH, MINMM = RP.BASE_MM, RP.FOOT_MM, RP.CHAMFER_MM, RP.MIN_MM
STAGED = os.path.join(HERE, "staged")
PRINT = os.path.join(HERE, "print")
V = 0.10                             # voxel, mm

RAIL_H, SLEEP_H = 0.245, 0.19        # metres above the base (the game's own track: rail head at 0.245)
GAUGE_X = 0.75
BASE_HALF_W = 5.0                    # mm: the base is 10 mm wide
BEAM_IN = 0.4
WEDGE_REACH_MM = 3.0

# Per kind: the length (the buffer faces), the axles, the height of the frame's underside, whatever must be added or cut (model metres: x across, y from the front
# buffer faces, z above the rail head) and the label cut underneath. The per-kind lists are filled in below, next to each model's own numbers.
KINDS = {
    "goods-truck": dict(L=5.9, label=["GOODS", "TRUCK"], axles=(1.5, 4.4), frame_z=0.84, ops=[]),
    "goods-van": dict(L=5.9, label=["GOODS", "VAN"], axles=(1.5, 4.4), frame_z=0.84, ops=[]),
    "mail-van": dict(L=5.9, label=["MAIL", "VAN"], axles=(1.5, 4.4), frame_z=0.84, ops=[]),
    "guards-van": dict(reach=4.5, L=5.4, label=["GUARDS", "VAN"], axles=(1.4, 4.0), frame_z=0.84, ops=[]),
    "carriage": dict(L=8.0, label=["CARRIAGE"], axles=(2.0, 6.0), frame_z=0.84, ops=[]),
}


def load_glb(path, pieces):
    """The named pieces' triangles in Blender metres (x across, y along, z up), their node placements applied."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    verts, tris, n0 = [], [], 0
    for o in bpy.data.objects:
        if o.type != "MESH" or not any(o.name == p or o.name.startswith(p + ".") for p in pieces):
            continue
        m = o.data
        m.calc_loop_triangles()
        co = np.empty(len(m.vertices) * 3)
        m.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        mw = np.array(o.matrix_world)
        co = co @ mw[:3, :3].T + mw[:3, 3]
        lt = np.empty(len(m.loop_triangles) * 3, dtype=np.int64)
        m.loop_triangles.foreach_get("vertices", lt)
        verts.append(co)
        tris.append(lt.reshape(-1, 3) + n0)
        n0 += len(co)
    return np.vstack(verts), np.vstack(tris)


def solid_of(P, T, g, v):
    """Surface -> solid: every voxel a triangle passes through, thickened one, then what the outside cannot reach."""
    surf = PS.dil6(PS.rasterise(P, T, g.lo, g.S.shape, v, np.zeros(len(T), bool)))
    seed = np.zeros(g.S.shape, bool)
    seed[0] = seed[-1] = True
    seed[:, 0] = seed[:, -1] = True
    seed[:, :, -1] = True
    outside = PS.grow_within(seed & ~surf, ~surf)
    return ~outside


class Frame:
    """Model metres -> the grid's millimetres."""

    def __init__(self, z_rail, k=K):
        self.z_rail, self.k = z_rail, k

    def x(self, m):
        return m * self.k

    def y(self, m):
        return m * self.k

    def z(self, m):
        return self.z_rail + m * self.k


def apply_ops(g, F, ops, when):
    for op in ops:
        if op.get("when", "after") != when:
            continue
        val = op["op"] == "add"
        kind = op["shape"]
        if kind == "box":
            x0, x1, y0, y1, z0, z1 = op["v"]
            g.box(F.x(x0), F.x(x1), F.y(y0), F.y(y1), F.z(z0), F.z(z1), val=val)
        elif kind == "xz":                                    # a polygon (x, z) extruded along y
            g.poly_xz([(F.x(a), F.z(b)) for a, b in op["pts"]], F.y(op["y"][0]), F.y(op["y"][1]), val=val)
        elif kind == "yz":                                    # a polygon (y, z) extruded along x
            g.poly_yz([(F.y(a), F.z(b)) for a, b in op["pts"]], F.x(op["x"][0]), F.x(op["x"][1]), val=val)


def label_fits(label, L_mm, narrow):
    w, h = RP.label_extent(label, narrow=narrow)
    return w <= L_mm - 2.0 and h <= 2 * BASE_HALF_W - 1.5


def make(kind, v=V):
    sk = KINDS[kind]
    L = sk["L"]
    k = K
    Vt, T = load_glb(os.path.join(STAGED, kind + ".glb"), ("body", "wheel_F", "wheel_B"))
    z_rail = B + RAIL_H * k                                     # the rail head, which is the model's Z = 0
    P = np.stack([Vt[:, 0] * k, Vt[:, 1] * k, Vt[:, 2] * k + z_rail], axis=1)
    F = Frame(z_rail)
    X0, X1, Y0, Y1 = -BASE_HALF_W, BASE_HALF_W, 0.0, L * k
    top = float(P[:, 2].max()) + 0.6
    g = RP.Grid((X0 - 1, Y0 - 1, 0.0), (X1 + 1, Y1 + 1, top), v)
    shape = g.S.shape
    t0 = time.time()
    print("PRINT: %s model tris %d, grid %s, height %.1f mm" % (kind, len(T), shape, top), flush=True)
    S = solid_of(P, T, g, v)
    gl = int(round(B / v))
    S[:, :, :gl] = False
    r1 = max(1, int(round(PS.DROP_MM / v / 2)))
    S = PS.opening(S, r1)                                        # what is thinner than 0.25 mm is not a part: chains, hooks, wire, lamps' glass
    g.S[:] = S
    apply_ops(g, F, sk["ops"], "before")                         # solids that must be there before thin parts are thickened (a wall the model draws as a sheet)
    S = g.S
    # the underframe: one solid block between the wheels down to the base, from the beams' faces
    g.box(F.x(-0.6), F.x(0.6), F.y(BEAM_IN), F.y(L - BEAM_IN), B - 0.05, F.z(sk["frame_z"]) + 0.2)
    S = g.S
    # keep what stands on the base; thicken what is real but thin up to 0.6 mm; close the hairline gaps
    floor = np.zeros(shape, bool)
    floor[:, :, gl - 1:gl + 1] = True
    S1 = S.copy()
    S1[:, :, gl - 1:gl + 1] |= False
    rmin = int(math.ceil((MINMM / v - 1) / 2))
    thick = PS.opening(S1, rmin)
    thin = S1 & ~thick
    S2 = S1 | PS.dil(thin, rmin)
    S2 = PS.ero(PS.dil(S2, PS.CLOSE_R), PS.CLOSE_R) | S2
    g.S[:] = S2
    print("PRINT: thickened %d voxels  %.0fs" % (int(thin.sum()), time.time() - t0), flush=True)
    apply_ops(g, F, sk["ops"], "after")
    # the rails and sleepers, the base, then everything below the base solid
    RP.base(g, X0, X1, Y0, Y1)
    z_rail_top = z_rail
    rw = MINMM / 2
    for sx in (-1, 1):
        g.box(sx * GAUGE_X * k - rw, sx * GAUGE_X * k + rw, Y0, Y1, B - 0.05, z_rail_top - 0.05)
    y = 0.35 * k
    while y < Y1 - 0.2 * k:
        g.box(-1.1 * k, 1.1 * k, y - 0.15 * k, y + 0.15 * k, B - 0.05, B + SLEEP_H * k)
        y += 0.7 * k
    g.S[:, :, :gl] |= g.S[:, :, gl:gl + 1]
    # on the tile: nothing past the base's top outline
    XX, YY = np.meshgrid(g.c[0], g.c[1], indexing="ij")
    on = (XX >= X0 + 0.02) & (XX <= X1 - 0.02) & (YY >= Y0 + 0.02) & (YY <= Y1 - 0.02)
    chamf = np.zeros(shape, bool)
    chamf[:, :, :gl] = True
    g.S &= on[:, :, None] | chamf
    # one piece: whatever does not stand on the base is dropped
    stand = PS.grow_within(g.S & (np.arange(shape[2]) < gl + 1)[None, None, :], g.S)
    lost = int((g.S & ~stand).sum())
    g.S[:] = stand
    print("PRINT: loose bits dropped %d voxels" % lost, flush=True)
    RP.wedge_fill(g.S, gl, sk.get("reach", WEDGE_REACH_MM), v)
    g.S &= on[:, :, None] | chamf
    # the name, cut under the base, 2.4 mm tall, reading along the base (narrowed to fit if need be)
    label, note = sk["label"], None
    for narrow in (1.0, 0.8, 0.7, 0.6):
        if label_fits(label, Y1, narrow):
            RP.cut_text(g, label, (0.0, (Y0 + Y1) / 2), narrow=narrow, along="y")
            note = "%s cut under the base, 2.4 mm tall%s, reading along the base" % (" / ".join(label), "" if narrow == 1.0 else ", letters condensed to %.1f" % narrow)
            break
    if note is None:
        note = "name not cut: 2.4 mm letters do not fit under a base this size"
    spec = {"mmPerM": k, "baseMm": B, "tops": RP.rect_tops(X0, X1, Y0, Y1, k)}
    out = os.path.join(PRINT, kind + ".stl")
    rep = RP.mesh_and_check(g.S, g, spec, out, None, kind)
    rep.update(scaleMmPerM=k, label=note, lengthMm=round(L * k, 2), looseDropped=lost, solidMm3=round(float(g.S.sum()) * v ** 3, 1))
    os.makedirs(PRINT, exist_ok=True)
    print("PRINT_REPORT " + json.dumps(rep))
    json.dump(rep, open(os.path.join(PRINT, kind + ".report.json"), "w"), indent=1)
    print("PRINT: %s %s  %.0fs" % (kind, "OK" if rep["ok"] else "FAILED", time.time() - t0), flush=True)
    return rep


# ------------------------------------------------------------------ the truck's loads: flat-bottomed blocks that drop into the truck
def make_load(name, v=V):
    """A load is a flat-bottomed block with the load modelled on top: the model's solid, every column filled down to the floor, 0.25 mm smaller all round than the hole."""
    k = K
    Vt, T = load_glb(os.path.join(STAGED, "goods-truck.glb"), (name,))
    spec = TRUCK_HOLE
    z0 = 1.2                                                    # the truck's floor, model metres
    P = np.stack([Vt[:, 0] * k, (Vt[:, 1] - spec["y0"]) * k + 0.25, (Vt[:, 2] - z0) * k], axis=1)
    hx = spec["hx"] * k - 0.25
    wy = (spec["y1"] - spec["y0"]) * k - 0.5
    top = float(P[:, 2].max()) + 0.4
    g = RP.Grid((-hx - 1, -1.0, 0.0), (hx + 1, wy + 1.5, top), v)
    shape = g.S.shape
    S = solid_of(P, T, g, v)
    S = np.logical_or.accumulate(S[:, :, ::-1], axis=2)[:, :, ::-1]          # every column filled down to the floor: no overhang anywhere
    XX, YY = np.meshgrid(g.c[0], g.c[1], indexing="ij")
    on = (np.abs(XX) <= hx) & (YY >= 0.25) & (YY <= wy + 0.25)
    S &= on[:, :, None]
    S[:, :, 0] = on
    r1 = max(1, int(round(PS.DROP_MM / v / 2)))
    S = PS.opening(S, r1)
    rmin = int(math.ceil((MINMM / v - 1) / 2))
    thin = S & ~PS.opening(S, rmin)
    S = S | PS.dil(thin, rmin)
    S &= on[:, :, None]
    S[:, :, 0] = on
    S = PS.opening(S, rmin) | (S & (np.arange(shape[2]) < 3)[None, None, :])        # spikes and necks thinner than 0.6 mm go
    S = PS.grow_within(S & (np.arange(shape[2]) < 2)[None, None, :], S)           # one piece: what does not stand on the floor goes
    seed = np.zeros(shape, bool)
    seed[0] = seed[-1] = True
    seed[:, 0] = seed[:, -1] = True
    seed[:, :, -1] = True
    S = ~PS.grow_within(seed & ~S, ~S)                                              # no cavity inside it
    st = PS.grow_within(S & (np.arange(shape[2]) < 1)[None, None, :], S)
    print("PRINT: %s voxels %d, standing on the floor %d" % (name, int(S.sum()), int(st.sum())), flush=True)
    S = st
    g.S[:] = S
    spec2 = {"mmPerM": k, "baseMm": 0.0, "tops": RP.rect_tops(-hx - 0.1, hx + 0.1, 0.25 - 0.1, wy + 0.25 + 0.1, k)}
    out = os.path.join(PRINT, "goods-truck-" + name.replace("_", "-") + ".stl")
    RP.MAX_TRIS = 60000
    rep = RP.mesh_and_check(g.S, g, spec2, out, None, name)
    rep.update(scaleMmPerM=k, holeMm=[round(2 * spec["hx"] * k, 2), round((spec["y1"] - spec["y0"]) * k, 2)], fitsInMm=[round(2 * hx, 2), round(wy, 2)], clearanceMm=0.25,
               note="flat bottom on the truck's floor; a block to the rim with the load modelled above it; 0.25 mm smaller all round than the hole")
    print("PRINT_REPORT " + json.dumps(rep))
    json.dump(rep, open(out.replace(".stl", ".report.json"), "w"), indent=1)
    print("PRINT: %s %s" % (name, "OK" if rep["ok"] else "FAILED"), flush=True)
    return rep


# The truck prints open: its walls at least 1.2 mm thick (0.29 m here), its floor flat. The hole the loads drop into is what is left inside.
WALL = 0.29
TRUCK_HOLE = {"hx": 1.2 - WALL, "y0": 0.45 + WALL, "y1": 5.45 - WALL}
KINDS["goods-truck"]["ops"] = [
    {"op": "add", "shape": "box", "v": (-1.2, -1.2 + WALL, 0.45, 5.45, 1.2, 2.1)},           # the left wall, thick
    {"op": "add", "shape": "box", "v": (1.2 - WALL, 1.2, 0.45, 5.45, 1.2, 2.1)},             # the right wall
    {"op": "add", "shape": "box", "v": (-1.2, 1.2, 0.45, 0.45 + WALL, 1.2, 2.1)},            # the front wall
    {"op": "add", "shape": "box", "v": (-1.2, 1.2, 5.45 - WALL, 5.45, 1.2, 2.1)},            # the back wall
    {"op": "add", "shape": "box", "v": (-1.2, 1.2, 0.45, 5.45, 0.84, 1.2)},                  # the floor, flat and solid down to the frame
]


def arch_xz(hw, z0, zs):
    """A shallow pointed-arch opening, 45 degrees at the head: (x, z) points, spring at zs, rising hw above it."""
    return [(-hw, z0), (hw, z0), (hw, zs), (0.0, zs + hw), (-hw, zs)]


def arch_yz(yc, hw, z0, zs):
    return [(yc - hw, z0), (yc + hw, z0), (yc + hw, zs), (yc, zs + hw), (yc - hw, zs)]


def add_box(v):
    return {"op": "add", "shape": "box", "v": v}


def cut_box(v):
    return {"op": "cut", "shape": "box", "v": v}


# the carriage: the porches filled behind their posts and railings with a shallow pointed-arch recess where each opening is; seven round-topped windows a side cut 0.1 m (0.4 mm) in
# (the fill reaches the posts and railings, which are thickened to 0.6 mm about their lines at X +-1.2 and Y 0.62: so it stops 0.6 mm short of their outer faces and no slit stands beside a post)
_car = [add_box((-1.13, 1.13, 0.69, 1.6, 1.2, 3.0)), add_box((-1.13, 1.13, 6.4, 7.31, 1.2, 3.0))]
for _yo, _sg in ((0.69, 1), (7.31, -1)):
    _a, _b = sorted((_yo, _yo + _sg * 0.11))
    _car.append({"op": "cut", "shape": "xz", "pts": arch_xz(0.5, 1.5, 2.2), "y": (_a - 0.02 if _sg < 0 else _a - 0.02, _b + 0.02)})
for _yc in (1.11, 8.0 - 1.11):
    for _sx in (-1, 1):
        _car.append({"op": "cut", "shape": "yz", "pts": arch_yz(_yc, 0.4, 1.5, 2.2), "x": ((0.93, 1.07) if _sx > 0 else (-1.07, -0.93))})
for _sx in (-1, 1):
    for _i in range(7):
        _cy = 4.0 + (_i - 3) * 0.64
        _car.append({"op": "cut", "shape": "yz", "pts": arch_yz(_cy, 0.2, 2.15, 2.42), "x": ((1.15, 1.5) if _sx > 0 else (-1.5, -1.15))})
KINDS["carriage"]["ops"] = _car

# the mail van: the right side's open door is a recess
KINDS["mail-van"]["ops"] = [cut_box((-1.5, -1.15, 1.5, 3.1, 1.3, 2.8))]

# the guard's van: the back porch filled, with its arch recesses; the stovepipe a post 1.6 mm thick; the windows and the right door cut in
_gv = [add_box((-1.07, 1.07, 4.0, 4.86, 1.2, 2.9)), add_box((-0.19, 0.19, 2.81, 3.19, 2.8, 3.62)),             # the porch fill reaches the posts (X +-1.14) and the railing (Y 4.93)
       {"op": "cut", "shape": "xz", "pts": arch_xz(0.5, 1.5, 2.1), "y": (4.74, 4.88)}]
for _sx in (-1, 1):
    _gv.append({"op": "cut", "shape": "yz", "pts": arch_yz(4.4, 0.25, 1.5, 2.0), "x": ((0.95, 1.1) if _sx > 0 else (-1.1, -0.95))})
    for _y0, _y1 in ((0.7, 1.3), (3.1, 3.7)):
        _gv.append(cut_box(((1.1, 1.5) if _sx > 0 else (-1.5, -1.1)) + (_y0, _y1, 1.8, 2.4)))
_gv.append(cut_box((-1.5, -1.1, 1.8, 2.6, 1.3, 2.6)))
KINDS["guards-van"]["ops"] = _gv


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ok = True
    for kind in a:
        if kind == "truck-loads":
            for n in ("load_stone", "load_logs", "load_coal", "load_crates"):
                ok = make_load(n)["ok"] and ok
        elif kind.startswith("load_"):
            ok = make_load(kind)["ok"] and ok
        else:
            ok = make(kind)["ok"] and ok
    if not ok:
        raise SystemExit("PRINT_FAILED")


if __name__ == "__main__":
    main()
