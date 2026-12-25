"""The prints of the two airships, the mooring mast and the hangar: one watertight solid a file, no supports, the buildings' rules
(components.json buildingModel.print): base 3 mm, foot 0.6 mm, chamfer 0.35 mm, nothing under 0.6 mm, nothing leaning past 45 degrees over nothing.

    python tools/blender/airships/air_print.py <id> [<id> ...]        (needs bpy, numpy, scipy)
    python tools/blender/airships/air_print.py fit                    the room round each printed ship in the printed hangar

Scale 4.175 mm to the metre, the railway prints' scale, so they stand on a shelf together. The hangar has no floor: its base is a frame, open at the great doors,
so a printed ship on its own 3 mm base slides in at the bed's level (`fit` in the hangar's report measures the room round each ship).

How a floating gasbag prints: below its widest part it is carried down at 45 degrees to a keel, and the keel stands on posts that flare at 45 degrees (`webs`).
The model (staged/<id>.glb) is rasterised, what is thinner than 0.25 mm is dropped (rigging, glass bars, wire), what is thin but real is thickened to 0.6 mm,
every overhang is wedged back, and what would still start in mid-air is counted and fails the piece. Last, the skin is drawn back onto the model's own (`true_skin`),
so a round thing is round.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from scipy import ndimage as ND

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "railway"))
import print_solid as PS  # noqa: E402
import rail_print as RP  # noqa: E402

K = RP.MM_PER_M_BIG
B, MINMM = RP.BASE_MM, RP.MIN_MM
STAGED, PRINT = os.path.join(HERE, "staged"), os.path.join(HERE, "print")
UP = 1.2                                                     # a flare rises this much for each step out: just steeper than 45 degrees


def load(kind, sk):
    """The model's triangles in Blender metres, the pieces in `drop` left out, those in `pose` turned about their own pivot."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(STAGED, kind + ".glb"))
    V, T, n0 = [], [], 0
    for o in bpy.data.objects:
        if o.type != "MESH" or any(o.name == d or (d.endswith("*") and o.name.startswith(d[:-1])) for d in sk.get("drop", ())):
            continue
        m = o.data
        m.calc_loop_triangles()
        co = np.array([v.co for v in m.vertices])
        mw = np.array(o.matrix_world)
        co = co @ mw[:3, :3].T + mw[:3, 3]
        for name, deg in sk.get("pose", {}).items():
            if o.name.startswith(name):
                a, c = math.radians(deg), mw[:3, 3]
                R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
                co = (co - c) @ R.T + c
        V.append(co)
        T.append(np.array([t.vertices for t in m.loop_triangles]) + n0)
        n0 += len(co)
    return np.vstack(V), np.vstack(T)


def outside_filled(surf):
    """Surface -> solid: everything the open air cannot reach from the sides or the top."""
    free = ~surf
    lab, _ = ND.label(free)
    rim = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(), lab[:, :, -1].ravel()]))
    keep = np.zeros(lab.max() + 1, bool)
    keep[rim] = True
    keep[0] = False
    return ~keep[lab]


def standing(S, layers):
    """Only what is joined to the lowest `layers` layers."""
    lab, _ = ND.label(S)
    ids = np.unique(lab[:, :, :layers])
    keep = np.zeros(lab.max() + 1, bool)
    keep[ids] = True
    keep[0] = False
    return keep[lab]


def ops(g, sk, when):
    f = lambda m: m * K
    z = lambda m: B + m * K
    for o in sk.get("ops", ()):
        if o.get("when", "after") != when:
            continue
        val = o["op"] == "add"
        if "box" in o:
            x0, x1, y0, y1, z0, z1 = o["box"]
            g.box(f(x0), f(x1), f(y0), f(y1), z(z0), z(z1), val=val)
        else:                                                # a polygon (x, z), run along y
            g.poly_xz([(f(a), z(b)) for a, b in o["xz"]], f(o["y"][0]), f(o["y"][1]), val=val)


def web(g, w):
    """A thin upright keel: in every column within `half` of the middle, the gap under a solid is filled down to the flare of the nearest post."""
    S = g.S
    ix = np.where(np.abs(g.c[0] - w.get("x", 0) * K) <= w["half"] * K)[0]
    Y = g.c[1] / K
    Z = (g.c[2] - B) / K
    line = np.full(len(Y), 1e9)
    for y0, y1, zs in w["posts"]:
        line = np.minimum(line, zs + UP * np.maximum(0, np.maximum(y0 - Y, Y - y1)))
    sl = S[ix]
    over = np.logical_or.accumulate(sl[:, :, ::-1], axis=2)[:, :, ::-1]
    zone = (Z[None, :] >= line[:, None]) & (Z >= w["z"][0])[None, :] & (Z <= w["z"][1])[None, :]
    S[ix] = sl | (over & zone[None])


def core(S, inset, zs):
    """Inside a lattice tower: each layer is filled between its outermost timbers, `inset` voxels in, so legs and braces stand proud of a solid core."""
    A = S[:, :, zs[0]:zs[1]]
    span = lambda a, ax: np.logical_or.accumulate(a, axis=ax) & np.flip(np.logical_or.accumulate(np.flip(a, ax), axis=ax), ax)
    F = span(A, 0) & span(A, 1)
    F = ND.binary_erosion(F, structure=np.ones((2 * inset + 1, 2 * inset + 1, 1), bool))
    A |= F


def in_air(S, gl, fix=False):
    """Voxels that start with nothing under them or beside what is under them: a printer would lay them on air."""
    st = np.ones((3, 3), bool)
    n, spots = 0, []
    for z in range(gl + 1, S.shape[2]):
        bad = S[:, :, z] & ~ND.binary_dilation(S[:, :, z - 1], structure=st)
        if bad.any():
            lab, k = ND.label(S[:, :, z], structure=st)
            on = np.unique(lab[S[:, :, z - 1]])
            for i in set(np.unique(lab[bad])) - set(on) - {0}:
                m = lab == i
                n += int(m.sum())
                if fix:                                      # a speck is carried straight down to what is under it
                    S[:, :, gl:z] |= m[:, :, None] & ~np.logical_or.accumulate(S[:, :, gl:z][:, :, ::-1], axis=2)[:, :, ::-1]
                spots.append((tuple(int(round(q)) for q in ND.center_of_mass(m)), z, int(m.sum())))
    return n, spots


def true_skin(P, T, g, off):
    """Surface nets, then every point that lies on the model's own skin put back exactly `off` mm outside it: a gasbag comes out round, not in steps of a voxel.
    Points the rules made (keels, flares, thickened rails) have no skin to go to and are only smoothed."""
    from mathutils.bvhtree import BVHTree
    tree, nets, v = BVHTree.FromPolygons(P.tolist(), T.tolist()), PS.surface_nets, g.v

    def smooth(X, E, deg, lam):
        acc = np.zeros_like(X)
        for k in range(3):
            acc[:, k] = np.bincount(E[:, 0], X[E[:, 1], k], len(X)) + np.bincount(E[:, 1], X[E[:, 0], k], len(X))
        return X + lam * (acc / deg[:, None] - X)

    def f(field):
        X, Q = nets(field)
        W = (X - 1 + .5) * v + g.lo
        W0 = W.copy()
        E = np.unique(np.sort(np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]), axis=1), axis=0)
        deg = np.maximum(1, np.bincount(E.ravel(), minlength=len(W))).astype(float)
        free = np.clip((W[:, 2] - B - .15) / .5, 0, 1)[:, None]                      # the base, its edges and its name stay as they are
        for _ in range(10):                                                       # Taubin: evens out the steps without shrinking anything
            for lam in (.5, -.52):
                W = W + free * (smooth(W, E, deg, lam) - W)
        push = np.zeros_like(W)
        for i in np.where(free[:, 0] > 0)[0]:
            q, _, _, d = tree.find_nearest(W[i].tolist(), off + 2.2 * v)
            if q is not None and d > 1e-4:
                e, n = off - d, (W[i] - np.array(q)) / d
                push[i] = n * e * min(1.0, max(0.0, (n[2] + .72) / .2)) * min(1.0, max(0.0, (2.2 * v - abs(e)) / (1.0 * v)))
        for _ in range(3):
            push = smooth(push, E, deg, .5)
        W = W + free * push
        for lam in (.5, -.52):
            W = W + free * (smooth(W, E, deg, lam) - W)
        keep = np.ones(len(W))
        for _ in range(12):                                                       # where the evening-out would lean something past 45 degrees over nothing, the rules' own steps stay
            Y = W0 + keep[:, None] * (W - W0)
            n = np.cross(Y[Q[:, 2]] - Y[Q[:, 0]], Y[Q[:, 3]] - Y[Q[:, 1]])
            nz = n[:, 2] / np.maximum(1e-12, np.linalg.norm(n, axis=1))
            bad = np.zeros(len(W))
            bad[Q[(nz < -.68) & (Y[Q].mean(1)[:, 2] > B)].ravel()] = 1
            for _ in range(2):
                np.maximum.at(bad, E[:, 0], .7 * bad[E[:, 1]])
                np.maximum.at(bad, E[:, 1], .7 * bad[E[:, 0]])
            keep = np.minimum(keep, 1 - bad)
        W = W0 + keep[:, None] * (W - W0)
        return (W - g.lo) / v + .5, Q
    return f


ARCH = [(-3.25, -1.0), (3.25, -1.0), (3.25, 5.4), (2.75, 7.0), (1.8, 8.5), (0.0, 10.45), (-1.8, 8.5), (-2.75, 7.0), (-3.25, 5.4)]      # the pointed doorway, never flatter than a printer can close
VAULT = [(-4.3, -1.0), (4.3, -1.0), (4.3, 5.9), (0.0, 10.5), (-4.3, 5.9)]
KINDS = {
    "pilgrims-patience": dict(
        label=["PILGRIMS", "PATIENCE"], v=0.08, tris=70000, half=(2.35, -9.1, 9.1), drop=("rope-ladder", "steer-rope*", "lever*"),
        ops=[{"op": "add", "box": (-1.0, 1.0, -4.3, 4.5, .75, 3.1)}, {"op": "add", "box": (-.8, .8, -4.1, 4.3, -.1, .8)},
             {"op": "add", "box": (-.42, .42, -7.7, -7.0, -.1, 3.4)}, {"op": "add", "box": (-.2, .2, 4.4, 8.85, -.1, 1.75)}, {"op": "add", "box": (-.42, .42, 7.0, 7.7, -.1, 3.4)}],
        webs=[dict(half=.3, z=(2.6, 6.0), posts=[(-4.7, 4.9, 2.6), (-7.7, -7.0, 2.6), (7.0, 7.7, 2.6)])]),
    "sweep-of-vossgard": dict(
        label=["SWEEP OF", "VOSSGARD"], v=0.10, tris=70000, half=(2.35, -7.2, 7.2), drop=("rope-ladder", "lever*"), pose={"oar-l": 75, "oar-r": -75},
        ops=[{"op": "add", "box": (-.8, .8, -4.4, 4.9, .7, 1.9)}]
            + [{"op": "add", "box": (-.3, .3, y - .3, y + .3, 1.5, 3.6)} for y in (-4.6, -1.55, 1.5, 4.55)]
            + [{"op": "add", "box": (-.55, .55, -4.2, 4.7, -.1, .9)}],
        webs=[dict(half=.3, z=(1.8, 6.4), posts=[(y - .3, y + .3, 1.9) for y in (-4.6, -1.55, 1.5, 4.55)]),
              dict(half=.18, z=(-.1, 2.3), posts=[(-4.4, 6.25, -.1)])], sail=dict(x=(1.0, 2.2), y=(-4.1, 6.6), z=(3.0, 6.4))),
    "mooring-mast": dict(
        label=["MOORING", "MAST"], v=0.08, tris=64000, half=(2.05, -2.05, 2.9), drop=("haul-rope", "sock"), core=dict(inset=.17, z=(.3, 7.3))),
    "airship-hangar": dict(
        label=["AIRSHIP", "HANGAR"], v=0.12, half=(6.15, -15.0, 12.1), drop=("hoist-hook",), tris=80000,
        ops=[{"op": "add", "when": "before", "xz": [(-4.7, -.1), (4.7, -.1), (4.7, 7.0), (0, 10.6), (-4.7, 7.0)], "y": (-11.3, 11.2)},
             {"op": "add", "xz": [(-3.6, 0), (3.6, 0), (3.6, 6.35), (0, 10.6), (-3.6, 6.35)], "y": (-11.62, -11.2)},
             {"op": "add", "box": (3.06, 3.43, -11.8, -11.2, -.1, 6.0)}, {"op": "add", "box": (-3.43, -3.06, -11.8, -11.2, -.1, 6.0)},
             {"op": "cut", "xz": ARCH, "y": (-12.2, -10.0)}, {"op": "cut", "xz": VAULT, "y": (-10.9, 10.9)}],
        slots=[(-3.02, 3.02, -20, -10.0), (-4.3, 4.3, -10.9, 10.9)]),
}


def make(kind):
    sk = KINDS[kind]
    v, t0 = sk["v"], time.time()
    hx, y0, y1 = sk["half"]
    X0, X1, Y0, Y1 = -hx * K, hx * K, y0 * K, y1 * K
    V, T = load(kind, sk)
    P = V * K + np.array([0, 0, B])
    top = float(P[:, 2].max()) + 0.8
    g = RP.Grid((X0 - 1, Y0 - 1, 0.0), (X1 + 1, Y1 + 1, top), v)
    say = lambda s: print("PRINT %s: %s  %.0fs" % (kind, s, time.time() - t0), flush=True)
    say("%d triangles, grid %s" % (len(T), g.S.shape))
    gl = int(round(B / v))
    g.S = PS.dil6(PS.rasterise(P, T, g.lo, g.S.shape, v, np.zeros(len(T), bool)))
    ops(g, sk, "before")
    g.S = outside_filled(g.S)
    g.S[:, :, :gl] = False
    r1 = max(1, int(round(PS.DROP_MM / v / 2)))
    S = PS.opening(g.S, r1)
    rmin = int(math.ceil((MINMM / v - 1) / 2))
    thin = S & ~PS.opening(S, rmin)
    lab, n = ND.label(thin, np.ones((3, 3, 3)))                                    # a crumb left on a curved skin is no part of the ship: only what is a rope's or a bar's length is thickened
    real = np.array([False] + [max(b.stop - b.start for b in s) * v >= 1.6 for s in ND.find_objects(lab)])
    thin = real[lab]
    near = ND.distance_transform_edt(~thin) * v < 1.4                              # and the crumbs that close the gaps in one
    thin = thin | ((lab > 0) & near)
    say("%d thin parts thickened, %d crumbs left alone" % (real.sum(), n - real.sum()))
    S |= PS.dil(thin, rmin)
    S |= PS.ero(PS.dil(S, 3), 3)
    g.S = S
    say("solid, thin parts thickened")
    if "core" in sk:
        core(g.S, int(round(sk["core"]["inset"] * K / v)), [int(round((B + z * K) / v)) for z in sk["core"]["z"]])
    if "sail" in sk:                                         # the slit between the sail and the gasbag closed, so the sail is a raised panel
        s = sk["sail"]
        ix, iy, iz = (np.where(g.rng(i, s[a][0] * K + (B if a == "z" else 0), s[a][1] * K + (B if a == "z" else 0)))[0] for i, a in enumerate("xyz"))
        A = g.S[np.ix_(ix, iy, iz)]
        fill = np.logical_or.accumulate(A, axis=0) & np.logical_or.accumulate(A[::-1], axis=0)[::-1]
        g.S[np.ix_(ix, iy, iz)] = fill
    ops(g, sk, "after")
    for w in sk.get("webs", ()):
        web(g, w)
    RP.base(g, X0, X1, Y0, Y1)
    XX, YY = np.meshgrid(g.c[0], g.c[1], indexing="ij")
    on = (XX >= X0 + .02) & (XX <= X1 - .02) & (YY >= Y0 + .02) & (YY <= Y1 - .02)
    g.S[:, :, gl:] &= on[:, :, None]
    for a, b, c, d in sk.get("slots", ()):
        g.box(a * K, b * K, c * K, d * K, -1, B + .01, val=False)
    n0 = int(g.S.sum())
    g.S = standing(g.S, 2)
    lost = n0 - int(g.S.sum())
    say("loose bits dropped: %d voxels" % lost)
    for z in range(g.S.shape[2] - 1, gl, -1):                # every overhang carried down at 45 degrees, as far as it takes
        fill = g.S[:, :, z] if z % PS.SLOPE_EVERY == 0 else PS.ero6_2d(g.S[:, :, z])
        if "slots" in sk:                                    # a hall is hollow: only what truly hangs past its support is carried down, never the vault
            hang = g.S[:, :, z] & ~g.S[:, :, z - 1]
            lab, _ = ND.label(hang)
            need = np.unique(lab[hang & ~PS.dil4_2d(g.S[:, :, z - 1])])
            fill = fill & np.isin(lab, need[need > 0])
        g.S[:, :, z - 1] |= fill
    for a, b, c, d in sk.get("slots", ()):
        g.box(a * K, b * K, c * K, d * K, -1, B + .01, val=False)
    air, spots = in_air(g.S, gl, fix=True)
    say("specks propped: %d voxels" % air)
    air, spots = in_air(g.S, gl)
    say("starting in mid-air: %d voxels %s" % (air, [(tuple(round(float(g.lo[i] + c[i] * v) / K, 2) for i in (0, 1)), round((z * v - B) / K, 2), n) for c, z, n in spots[:12]]))
    note = "no room for a name under a frame"
    if "slots" not in sk:
        along = "y" if (Y1 - Y0) > (X1 - X0) * 1.5 else "x"
        room = ((Y1 - Y0) if along == "y" else (X1 - X0)) - 2
        for narrow in (1.0, .8, .7, .6):
            if RP.label_extent(sk["label"], narrow=narrow)[0] <= room:
                RP.cut_text(g, sk["label"], (0.0, (Y0 + Y1) / 2), narrow=narrow, along=along)
                note = "%s cut under the base, 2.4 mm tall" % " / ".join(sk["label"])
                break
    RP.MAX_TRIS = sk.get("tris", 40000)
    nets, PS.surface_nets = PS.surface_nets, true_skin(P, T, g, 1.0 * v)
    out = os.path.join(PRINT, kind + ".stl")
    rep = RP.mesh_and_check(g.S, g, {"mmPerM": K, "baseMm": B, "tops": RP.rect_tops(X0, X1, Y0, Y1, K)}, out, None, kind)
    PS.surface_nets = nets
    rep.update(scaleMmPerM=K, label=note, looseDropped=lost, startsInAirVoxels=air, solidMm3=round(float(g.S.sum()) * v ** 3, 1), leftOut=list(sk.get("drop", ())))
    rep["ok"] = bool(rep["ok"] and air == 0)
    json.dump(rep, open(os.path.join(PRINT, kind + ".report.json"), "w"), indent=1)
    print("PRINT_REPORT " + json.dumps(rep))
    say("OK" if rep["ok"] else "FAILED")
    return rep


def fit():
    """Room round each printed ship as it slides into the printed hangar, front to back: written into the hangar's report as `fit`."""
    def points(kind):
        t = np.fromfile(os.path.join(PRINT, kind + ".stl"), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84)["v"]
        w = [(i / 8, j / 8) for i in range(9) for j in range(9 - i)]
        return np.concatenate([t[:, 0] * (1 - a - b) + t[:, 1] * a + t[:, 2] * b for a, b in w])

    def outline(p, q=.1):
        g = np.zeros((600, 600), bool)
        g[((p[:, 0] + 30) / q).astype(int), (p[:, 2] / q).clip(0, 599).astype(int)] = True
        return g
    hall = points("airship-hangar")
    room = ND.distance_transform_edt(~outline(hall[hall[:, 1] < hall[:, 1].max() - 9])) * .1        # all but the back wall, seen end on
    path = os.path.join(PRINT, "airship-hangar.report.json")
    rep = json.load(open(path))
    rep["fit"] = {k: round(float(room[outline(points(k))].min()), 2) for k in ("pilgrims-patience", "sweep-of-vossgard")}
    json.dump(rep, open(path, "w"), indent=1)
    print("PRINT_FIT mm of room each side", rep["fit"])
    return min(rep["fit"].values()) >= .4


def main():
    ok = True
    if "fit" in sys.argv[1:]:
        ok = fit()
    for kind in [a for a in sys.argv[1:] if a in KINDS]:
        ok = make(kind)["ok"] and ok
    if not ok:
        raise SystemExit("PRINT_FAILED")


if __name__ == "__main__":
    main()
