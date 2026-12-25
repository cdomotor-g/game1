"""Barrow Troll from the Colab (Hunyuan3D-2 mini) shape, 25 Dec 2026: fix the back, colour from the look sheet, cut down, rig, stage.

    blender --background --python tools/blender/monsters/build_barrow_troll_colab.py -- [--out PATH] [--from-cache] [--until prep|low|fit]

Input : tools/blender/living-test/colab-out/troll-hunyuan-mini.glb (git-ignored; the notebook's grey shape, 821,746 faces).
Output: docs/world/models/animals/barrow-troll.glb (in the game since 25 Dec 2026, round 5, the designer's "Use the troll now").
Steps (each a function below):
  1. prep_high  : keep the body (drop the 54 loose scraps and the floor sliver), 2.6 m tall, feet on Z=0, centred, facing -Y;
                  FILL THE CREASE down the middle of the back (the approved sheet's back is one broad hump).
  2. colour_high: the sheet's front, side and back panels projected onto the high mesh (by normal), pulled to the spec colours, detail from
                  the painted troll-skin / moss / bone swatches (tri-planar), the brooch bronze.
  3. low        : decimate under 8,000 triangles keeping the face, belly, hands and toes, UV, bake colour to one 1024 px atlas (JPEG q74).
  4. rig        : the people skeleton (peasant-man.glb) with its joints moved to this body, weights by distance to the bone segments, smoothed;
                  clips Idle_Loop, Walk_Loop, Jog_Fwd_Loop, Sword_Attack kept, Hit, Death and a two-handed Attack added.
  5. extras     : roots (bone swatch, #C9B48A), rusted dagger, the dead sapling as a cutout card (alphaMode MASK, cutoff 0.5).
Licence: the shape is Hunyuan3D-2 mini output (Tencent Hunyuan 3D 2.0 Community License); see assets/models/README.md.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))
sys.path.insert(0, os.path.join(HERE, "..", "living-test"))

GLB = os.path.join(ROOT, "tools", "blender", "living-test", "colab-out", "troll-hunyuan-mini.glb")
OUT = os.path.join(ROOT, "docs", "world", "models", "animals", "barrow-troll.glb")
SHEET = os.path.join(ROOT, "docs", "art", "sheets", "monster-barrow-troll.png")
SWATCH_DIR = os.path.join(ROOT, "docs", "art", "swatches")
SCR = os.path.join(os.environ.get("TEMP", "."), "living-test", "troll-colab")
os.makedirs(SCR, exist_ok=True)
HEIGHT = 2.6
rng = random.Random(9001)


def argv():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    a = argv()
    return a[a.index(name) + 1] if name in a else default


# ------------------------------------------------------------------ 1. the high mesh
def mesh_arrays(ob):
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", tri)
    return co.reshape(-1, 3), tri.reshape(-1, 3)


def mesh_from_arrays(name, co, tri):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.loops.add(len(tri) * 3)
    me.loops.foreach_set("vertex_index", tri.astype(np.int32).ravel())
    me.polygons.add(len(tri))
    me.polygons.foreach_set("loop_start", np.arange(0, len(tri) * 3, 3, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(tri), 3, np.int32))
    me.update(calc_edges=True)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def components(n, tri):
    """Label vertices by connected component (breadth-first over the triangle edges, in a bmesh)."""
    ob = mesh_from_arrays("tmp_cc", np.zeros((n, 3), np.float32), tri)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    lab = -np.ones(n, np.int64)
    c = 0
    for v in bm.verts:
        if lab[v.index] >= 0:
            continue
        lab[v.index] = c
        st = [v]
        while st:
            a = st.pop()
            for e in a.link_edges:
                w = e.other_vert(a)
                if lab[w.index] < 0:
                    lab[w.index] = c
                    st.append(w)
        c += 1
    bm.free()
    bpy.data.objects.remove(ob, do_unlink=True)
    return lab


def fill_crease(co):
    """The Colab shape has a deep crease straight down the middle of the back. Rebuild the back there as the broad hump the sheet draws:
    a heightfield of the back surface (median of y per x,z cell, so moss flecks do not matter), the crease's cells replaced by a line
    drawn between the shoulders of the crease, and every vertex in the band lifted to it (never lowered), then smoothed."""
    H = co[:, 2].max()
    back = co[:, 1] > 0.0
    CELL = 0.012
    x0, z0 = -1.0, co[:, 2].min()
    nx, nz = int(2.0 / CELL) + 1, int((H - z0) / CELL) + 1
    ix = ((co[:, 0] - x0) / CELL).astype(int)
    iz = ((co[:, 2] - z0) / CELL).astype(int)
    grid = np.full((nz, nx), np.nan, np.float32)
    sel = np.where(back)[0]
    order = np.lexsort((co[sel, 1], iz[sel] * nx + ix[sel]))        # sort by cell, then y
    key = (iz[sel] * nx + ix[sel])[order]
    ys = co[sel, 1][order]
    starts = np.r_[0, np.where(np.diff(key) != 0)[0] + 1]
    ends = np.r_[starts[1:], len(key)]
    for s, e in zip(starts, ends):
        grid[key[s] // nx, key[s] % nx] = ys[s + int((e - s) * 0.75)]    # the 75th percentile: the skin, not the flecks above it
    # the crease's columns: where the middle (|x|<0.05) sits below its shoulders (0.09 < |x| < 0.16)
    xs = x0 + (np.arange(nx) + 0.5) * CELL
    sh_l = (xs > -0.23) & (xs < -0.12)
    sh_r = (xs > 0.12) & (xs < 0.23)
    target = np.full((nz, nx), np.nan, np.float32)
    zb = (np.arange(nz) + 0.5) * CELL + z0
    for r in range(nz):
        if not (0.38 * H < zb[r] < 0.86 * H):        # the band the crease runs through (measured: waist to the shoulder blades)
            continue
        yl = np.nanmedian(grid[r, sh_l]) if np.isfinite(grid[r, sh_l]).any() else np.nan
        yr = np.nanmedian(grid[r, sh_r]) if np.isfinite(grid[r, sh_r]).any() else np.nan
        if not (np.isfinite(yl) and np.isfinite(yr)):
            continue
        for c in np.where(np.abs(xs) < 0.23)[0]:
            t = (xs[c] + 0.23) / 0.46
            base = yl + (yr - yl) * t
            bump = 0.016 * math.cos((xs[c] / 0.23) * math.pi / 2) ** 2      # a touch of hump over the line
            target[r, c] = base + bump
    # smooth the target field and lift the vertices to it
    t2 = target.copy()
    for _ in range(3):
        pad = np.pad(t2, 1, mode="edge")
        stack = np.stack([pad[1:-1, 1:-1], pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]])
        t2 = np.where(np.isfinite(target), np.nanmean(stack, axis=0), np.nan)
    out = co.copy()
    r_i = np.clip(iz, 0, nz - 1)
    c_i = np.clip(ix, 0, nx - 1)
    tv = t2[r_i, c_i]
    gv = grid[r_i, c_i]
    xv = co[:, 0]
    wx = np.clip(1 - (np.abs(xv) - 0.08) / 0.14, 0, 1)                    # full over the middle, fading to nothing by 0.22
    wx = wx * wx * (3 - 2 * wx)
    zv = co[:, 2]
    wz = np.clip(np.minimum((zv - 0.38 * H) / 0.15, (0.86 * H - zv) / 0.15), 0, 1)
    wz = wz * wz * (3 - 2 * wz)
    ok = back & np.isfinite(tv)
    lift = np.where(ok, np.maximum(tv - co[:, 1], 0.0), 0.0) * wx * wz
    # move only the surface vertices: those near the heightfield's skin (a vertex deep inside the shape is none of the back's)
    near = np.isfinite(gv) & (np.abs(co[:, 1] - gv) < 0.07)
    out[:, 1] = co[:, 1] + np.where(near, lift, 0.0)
    return out


def prep_high():
    cache = os.path.join(SCR, "troll-hi.npz")
    if "--from-cache" in argv() and os.path.exists(cache):
        d = np.load(cache)
        global NBODY, LUMPS
        NBODY, LUMPS = int(d["nbody"]), d["lumps"]
        return d["co"], d["tri"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB)
    src = bpy.data.objects["geometry_0"]
    co, tri = mesh_arrays(src)
    bpy.data.objects.remove(src, do_unlink=True)
    lab = components(len(co), tri)
    ids, counts = np.unique(lab, return_counts=True)
    keep_id = ids[np.argmax(counts)]
    keep_v = lab == keep_id
    remap = -np.ones(len(co), np.int64)
    remap[keep_v] = np.arange(keep_v.sum())
    tri = remap[tri[keep_v[tri].all(axis=1)]].astype(np.int32)
    co = co[keep_v]
    print("COLAB_KEPT", int(keep_v.sum()), "of", len(keep_v), "verts;", len(tri), "triangles")
    # 2.6 m tall, feet on Z=0, centred on the body in X and Y
    lo, hi = co.min(0), co.max(0)
    k = HEIGHT / (hi[2] - lo[2])
    co = (co - np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]], np.float32)) * k
    # the floor sliver the generator left under the left foot (a thin plate, z < 0.09 and out past the foot's own edge)
    bad = (co[:, 2] < 0.09) & (co[:, 0] > 0.60)
    keep_t = ~bad[tri].any(axis=1)
    tri = tri[keep_t]
    used = np.zeros(len(co), bool)
    used[tri.ravel()] = True
    remap = -np.ones(len(co), np.int64)
    remap[used] = np.arange(used.sum())
    tri = remap[tri].astype(np.int32)
    co = co[used]
    print("COLAB_SLIVER_CUT", int(bad.sum()), "verts")
    co = fill_crease(co)
    co = face_relief(co, troll_face, (1.98, 2.62), 0.30, -0.15, cell=0.005, quarter=0.15, y_gate=0.035)
    co = flatten_ear_stubs(co)
    co = head_lumps(co)
    co, tri = add_ears(co, tri)
    np.savez(cache, co=co, tri=tri, nbody=NBODY, lumps=LUMPS)
    return co, tri



# ------------------------------------------------------------------ the skin and the ears (round 4)
NBODY = 0                           # vertices before the ears were added (the ears are the vertices from here on)
LUMPS = np.zeros((0, 4), np.float32)  # the head's stony lumps: x, y, z, radius (carved in head_lumps, painted in colour_high from the same list)
HEAD_C = np.array([0.0, -0.05, 2.30], np.float32)


def head_lumps(co, n=95, seed=4004):
    """Round stony lumps raised on the head's skin (crown, sides and back; never the round-3 face or the ears), a few centimetres across, 1 to 2 cm high.
    Moved radially from the head's centre. The centres are kept in LUMPS so the colour is laid on the same ones."""
    global LUMPS
    r = np.random.RandomState(seed)
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    face = (y < -0.12) & (np.abs(x) < 0.27) & (z < 2.58)
    ear = (np.abs(x) > 0.20) & (np.abs(x) < 0.36) & (np.abs(y + 0.04) < 0.11) & (z > 2.30) & (z < 2.58)
    cand = np.where((z > 2.27) & (z < 2.66) & ~face & ~ear & (np.hypot(x - HEAD_C[0], y - HEAD_C[1]) > 0.17) | ((z > 2.58) & ~face))[0]
    # surface only: keep the vertices that are the outermost in their direction from the head's centre
    d = co[cand] - HEAD_C
    ang = np.stack([np.round(np.arctan2(d[:, 1], d[:, 0]) * 14), np.round(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])) * 14)], 1)
    key = ang[:, 0] * 1000 + ang[:, 1]
    rad = np.linalg.norm(d, axis=1)
    order = np.lexsort((-rad, key))
    first = np.r_[True, np.diff(key[order]) != 0]
    cand = cand[order][first]
    cand = cand[r.permutation(len(cand))]
    chosen = []
    for ci in cand:
        rr = r.uniform(0.026, 0.050)
        if all(np.linalg.norm(co[ci] - c[:3]) > (rr + c[3]) * 0.85 for c in chosen):
            chosen.append(np.r_[co[ci], rr])
        if len(chosen) >= n:
            break
    LUMPS = np.array(chosen, np.float32)
    out = co.copy()
    dirv = co - HEAD_C
    dirv /= np.linalg.norm(dirv, axis=1)[:, None] + 1e-9
    # only the skin: a vertex well inside the head (below the surface) is left; the lump lifts the surface vertices near its centre
    lift = np.zeros(len(co), np.float32)
    for c in LUMPS:
        dd = np.linalg.norm(co - c[:3], axis=1) / c[3]
        m = dd < 1.0
        lift[m] = np.maximum(lift[m], (0.012 + 0.010 * (c[3] - 0.026) / 0.024) * (1 - dd[m] ** 2) ** 1.3)
    out += dirv * lift[:, None]
    print("HEAD_LUMPS", len(LUMPS), "raised,", int((lift > 0).sum()), "vertices")
    return out


def flatten_ear_stubs(co):
    """The generator's ears are rounded stubs on the side of the head; press them back to the skull so the new ears stand on a clean side."""
    out = co.copy()
    ax = np.abs(co[:, 0])
    w = G((co[:, 1] + 0.04) / 0.10) * G((co[:, 2] - 2.42) / 0.11) * np.clip((ax - 0.20) / 0.03, 0, 1) * (ax < 0.42)
    target = 0.245 - 0.5 * np.maximum(co[:, 2] - 2.40, 0)                           # the skull's side narrows going up
    out[:, 0] = np.where(ax > target, np.sign(co[:, 0]) * (ax - w * (ax - target) * 0.95), co[:, 0])
    print("EAR_STUBS flattened", int((w > 0.1).sum()), "vertices")
    return out


def _smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def ear_fold(uu, vv):
    """How deep in the ear's folds a point is (0 = raised rim or outer skin, 1 = the bottom of a groove), at spine position uu and width vv (both 0..1 / -1..1).
    The same numbers shape the geometry and darken the colour, so the paint sits in the grooves."""
    groove = np.exp(-(((vv + 0.30 - 0.55 * (1 - uu)) / 0.17) ** 2)) * _smooth(uu, 0.08, 0.2) * (1 - _smooth(uu, 0.72, 0.92))   # the groove inside the rim
    pit = np.exp(-(((vv - 0.05) / 0.28) ** 2 + ((uu - 0.22) / 0.14) ** 2))                                                      # the deep pit at the ear hole
    return np.clip(0.75 * groove + pit, 0, 1)


def ear_shell(side, nu=15, nv=9):
    """One small gnarled troll ear (side = +1 right of the body, -1 left): a thick-rimmed leaf with a ridge and a pit inside, standing a hand's width from the
    skull, tilted back and tucked close, the tip a little above the eye line. Returns (verts, tris) with the base buried in the skull."""
    u = np.linspace(0, 1, nu)[:, None]
    v = np.linspace(-1, 1, nv)[None, :]
    base = np.array([0.228, -0.030, 2.385], np.float32)
    # the spine: mostly up the side of the head, leaning out a little and back, with a gnarled wobble
    C = np.stack([base[0] + 0.060 * u ** 1.3 + 0.006 * np.sin(5.0 * u),
                  base[1] - 0.040 * u ** 1.2 + 0.006 * np.sin(7.0 * u + 1.0),
                  base[2] - 0.02 + 0.115 * u], -1)[:, 0, :]
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    W = np.array([0.30, 0.95, 0], np.float32)[None, :].repeat(nu, 0)             # the width runs fore-and-aft, only a little out, so the ear lies close to the head
    W = W - T * (W * T).sum(1)[:, None]
    W /= np.linalg.norm(W, axis=1)[:, None]
    N = np.cross(W, T)
    N *= np.where((N @ np.array([0.85, -0.5, 0], np.float32)) < 0, -1.0, 1.0)[:, None]      # +N is the cupped side, facing out and a little forward
    uu = u[:, 0]
    vv = v[0]
    gnarl = 1.0 + 0.16 * np.sin(9.0 * uu + 0.7) + 0.08 * np.sin(17.0 * uu + 2.0)               # a lumpy outline
    hw = 0.044 * np.sin(np.pi * np.clip(0.12 + 0.88 * uu, 0, 1) ** 0.85) ** 0.75 * (1 - uu) ** 0.15 * gnarl + 0.010
    hw = np.where(uu > 0.96, hw * (1 - uu) / 0.04, hw)
    th = 0.030 * (1 - 0.45 * uu)                                                               # a thick leaf
    P = C[:, None, :] + hw[:, None, None] * vv[None, :, None] * W[:, None, :]
    UU, VV = np.broadcast_arrays(uu[:, None], vv[None, :])
    fold = ear_fold(UU, VV)
    edge = _smooth(np.abs(VV), 0.62, 0.95) * (1 - 0.5 * _smooth(UU, 0.85, 1.0))                # the thick rolled rim
    cup = -0.020 * (1 - VV ** 2) * (hw[:, None] / 0.05) - 0.016 * fold + 0.003 * np.sin(23 * UU + 4 * VV)
    front = P + N[:, None, :] * (cup + th[:, None] / 2 + 0.020 * edge)[:, :, None]
    back = P + N[:, None, :] * (-0.004 * (1 - VV ** 2) - th[:, None] / 2 - 0.012 * edge)[:, :, None]
    verts = np.concatenate([front.reshape(-1, 3), back.reshape(-1, 3)], 0)
    idx = np.arange(nu * nv).reshape(nu, nv)
    tris = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            a, b, c, d = idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]
            tris += [(a, b, c), (a, c, d)]                                        # the +N face
            o = nu * nv
            tris += [(o + a, o + c, o + b), (o + a, o + d, o + c)]                # the -N face, flipped
    for j in (0, nv - 1):                                                         # the rim joins the two faces
        for i in range(nu - 1):
            a, d = idx[i, j], idx[i + 1, j]
            o = nu * nv
            tris += [(a, o + a, o + d), (a, o + d, d)] if j == 0 else [(a, d, o + d), (a, o + d, o + a)]
    tris = np.array(tris, np.int32)
    verts = verts.astype(np.float32)
    ev = verts[tris]
    vol = np.einsum("ij,ij->i", ev[:, 0], np.cross(ev[:, 1], ev[:, 2])).sum()
    if vol < 0:
        tris = tris[:, ::-1]
    if side < 0:
        verts = verts * np.array([-1, 1, 1], np.float32)
        tris = tris[:, ::-1]
    return verts, np.ascontiguousarray(tris)


EAR_HI = (64, 34)


def ear_fold_vertices():
    """Per-vertex fold depth for the high ears, in the order add_ears lays them down (right ear, then left; front face then back face)."""
    nu, nv = EAR_HI
    UU, VV = np.broadcast_arrays(np.linspace(0, 1, nu)[:, None], np.linspace(-1, 1, nv)[None, :])
    f = ear_fold(UU, VV).reshape(-1)
    one = np.concatenate([f, f * 0.5])                                          # the back face is only a little dark
    return np.concatenate([one, one]).astype(np.float32)


def add_ears(co, tri):
    global NBODY
    NBODY = len(co)
    for side in (1, -1):
        v, t = ear_shell(side, nu=EAR_HI[0], nv=EAR_HI[1])
        tri = np.concatenate([tri, t + len(co)], 0).astype(np.int32)
        co = np.concatenate([co, v], 0)
    print("EARS", len(co) - NBODY, "vertices")
    return co, tri


# ------------------------------------------------------------------ the face (round 3)
def G(a):
    return np.exp(-np.asarray(a, np.float32) ** 2)


def line_dist(x, z, p0, p1):
    """Distance from (x, z) to the segment p0-p1, and how far along it (0..1)."""
    d = np.array(p1, np.float32) - np.array(p0, np.float32)
    t = np.clip(((x - p0[0]) * d[0] + (z - p0[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(x - (p0[0] + t * d[0]), z - (p0[1] + t * d[1])), t


def troll_face(x, z):
    """The troll's face as one set of numbers: returns (dy, paint). dy = displacement in Y in metres (negative = toward the viewer) and `paint` the masks
    (0..1) the colour is laid with, both worked out from the SAME coordinates so the dark of an eye socket is where the socket is. Symmetrical (|x|).
    Metres on the 2.6 m body: eyes at z 2.40, nose tip 2.30, mouth 2.135, chin 2.04, brow 2.44-2.47."""
    ax = np.abs(x)
    P = {}
    ze, ex = 2.40, 0.105
    sock = G((ax - ex) / 0.050) * G((z - ze) / 0.028)
    ball = G((ax - ex) / 0.030) * G((z - ze + 0.003) / 0.015)
    zb = 2.428 + 0.048 * np.clip(ax / 0.17, 0, 1) ** 0.8                          # the brow line: low at the nose, up and out (a scowl)
    brow = G((z - zb) / 0.024) * np.clip(1 - ax / 0.225, 0, 1) ** 0.6
    under = G((z - (zb - 0.042)) / 0.013) * np.clip(1 - ax / 0.20, 0, 1)
    d = 0.036 * sock - 0.014 * ball - 0.050 * brow + 0.012 * under
    glab = G((ax - 0.016) / 0.007) * np.clip((z - 2.44) / 0.03, 0, 1) * np.clip((2.53 - z) / 0.03, 0, 1)
    d += 0.012 * glab                                                               # frown lines between the brows
    bag = G((ax - ex) / 0.055) * G((z - (ze - 0.048)) / 0.013)
    bagline = G((ax - ex) / 0.055) * G((z - (ze - 0.075)) / 0.0075)
    d += -0.012 * bag + 0.012 * bagline
    d += -0.020 * G((ax - 0.165) / 0.055) * G((z - 2.315) / 0.045)                  # cheekbones
    d += -0.022 * G((ax - 0.050) / 0.026) * G((z - 2.272) / 0.020)                  # nostril wings
    nostril = G((ax - 0.030) / 0.014) * G((z - 2.247) / 0.009)
    d += 0.016 * nostril
    dist, t = line_dist(ax, z, (0.075, 2.285), (0.158, 2.115))
    fold = G(dist / 0.0105) * np.clip(1.6 - np.abs(t - 0.5) * 2.2, 0, 1)            # nose-to-mouth folds
    d += 0.022 * fold
    zm = 2.138 - 0.034 * np.clip(ax / 0.15, 0, 1.25) ** 2                           # the mouth line, corners down
    mline = G((z - zm) / 0.0065) * np.clip(1 - ax / 0.175, 0, 1) ** 0.5
    d += 0.024 * mline
    d += -0.015 * G((z - (zm + 0.028)) / 0.015) * np.clip(1 - ax / 0.14, 0, 1)      # the upper lip
    d += -0.028 * G((z - (zm - 0.034)) / 0.021) * np.clip(1 - ax / 0.125, 0, 1)     # the heavy lower lip
    d += -0.032 * G(x / 0.075) * G((z - 2.040) / 0.030)                             # the chin
    chinline = G((z - 2.083) / 0.0065) * np.clip(1 - ax / 0.09, 0, 1)
    d += 0.012 * chinline
    d += -0.020 * G((ax - 0.185) / 0.040) * G((z - 2.095) / 0.035)                  # jowls
    fw = np.clip(1 - ax / 0.23, 0, 1) ** 0.5
    wr = np.zeros_like(x)
    for zf, a in ((2.505, 1.0), (2.532, 0.85), (2.559, 0.6)):                       # forehead wrinkles, broken and wavy
        zz = zf + 0.005 * np.sin(ax * 38 + zf * 90)
        wr = np.maximum(wr, a * G((z - zz) / 0.0058) * fw * np.clip(np.sin(ax * 27 + zf * 51) * 1.6 + 1.1, 0, 1))
    d += 0.010 * wr
    crow = np.zeros_like(x)
    for k in (-1, 0, 1):                                                            # crow's feet, three lines out from each eye
        dd, tt = line_dist(ax, z, (ex + 0.040, ze + 0.004 * k), (ex + 0.095, ze + 0.034 * k + 0.002))
        crow = np.maximum(crow, G(dd / 0.0042) * np.clip(1.4 - tt, 0, 1))
    d += 0.007 * crow
    P.update(sock=sock, ball=ball, brow=brow, glab=glab, bag=bagline, fold=fold, mline=mline, nostril=nostril, wr=wr, crow=crow,
             chin=chinline, lowlip=G((z - (zm - 0.032)) / 0.019) * np.clip(1 - ax / 0.11, 0, 1), upplip=G((z - (zm + 0.026)) / 0.012) * np.clip(1 - ax / 0.12, 0, 1),
             ze=ze, ex=ex, zb=zb, zm=zm)
    return d.astype(np.float32), P


def face_relief(co, feature_fn, zr, xr, ymax, cell=0.005, quarter=0.25, fade=0.03, y_gate=0.03):
    """Make the face's front surface symmetrical (the surface heightfield averaged with its mirror) and carve feature_fn(x, z)'s displacement into it.
    Only vertices on the face's own surface move (within y_gate of the heightfield), feathered at the edge of the box (zr, xr)."""
    out = co.copy()
    reg = (co[:, 2] > zr[0]) & (co[:, 2] < zr[1]) & (np.abs(co[:, 0]) < xr) & (co[:, 1] < ymax)
    nx, nz = int(2 * (xr + 0.05) / cell) + 1, int((zr[1] - zr[0] + 0.1) / cell) + 1
    ix = np.round((co[:, 0] + xr + 0.05) / cell).astype(int)
    iz = np.round((co[:, 2] - zr[0] + 0.05) / cell).astype(int)
    grid = np.full((nz, nx), np.nan, np.float32)
    sel = np.where(reg)[0]
    key = iz[sel] * nx + ix[sel]
    order = np.lexsort((co[sel, 1], key))
    ks, ys = key[order], co[sel, 1][order]
    starts = np.r_[0, np.where(np.diff(ks) != 0)[0] + 1]
    for s, e in zip(starts, np.r_[starts[1:], len(ks)]):
        grid[ks[s] // nx, ks[s] % nx] = ys[s + int((e - s) * quarter)]
    for _ in range(3):
        pad = np.pad(grid, 1, constant_values=np.nan)
        nb = np.stack([pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]])
        fill = np.isnan(grid) & (~np.isnan(nb)).any(0)
        grid = np.where(fill, np.nanmean(nb, axis=0), grid)
    sym = np.where(np.isnan(grid), np.nan, 0.5 * (grid + grid[:, ::-1]))
    r, c = np.clip(iz, 0, nz - 1), np.clip(ix, 0, nx - 1)
    h0, h1 = grid[r, c], sym[r, c]
    near = reg & np.isfinite(h0) & (np.abs(co[:, 1] - h0) < y_gate)
    w = (np.clip((xr - np.abs(co[:, 0])) / fade, 0, 1) * np.clip((co[:, 2] - zr[0]) / fade, 0, 1) * np.clip((zr[1] - co[:, 2]) / fade, 0, 1))
    dy = np.where(near, np.where(np.isfinite(h1), h1 - h0, 0.0) + feature_fn(co[:, 0], co[:, 2])[0], 0.0)
    out[:, 1] = co[:, 1] + dy * w
    print("FACE_RELIEF", int(near.sum()), "vertices moved")
    return out


def paint_troll_face(co, col):
    """Eyes, brow, mouth, wrinkles and shadow painted from the very masks troll_face() carves with."""
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    front = ((y < -0.20) & (z > 2.0) & (z < 2.62) & (np.abs(x) < 0.30)).astype(np.float32)
    front *= np.clip((0.30 - np.abs(x)) / 0.04, 0, 1)
    _, P = troll_face(x, z)
    ax = np.abs(x)
    out = col.copy()

    def mul(m, k):
        out[:] = out * (1 - (front * np.clip(m, 0, 1))[:, None] * (1 - np.array(k, np.float32)))

    def lerp(m, c, a=1.0):
        w = (front * np.clip(m, 0, 1) * a)[:, None]
        out[:] = out * (1 - w) + np.array(c, np.float32) * w

    g = np.minimum(out[:, 1], out[:, 0] * 0.96)                                      # the face is skin, not moss: no green over the lips and chin
    out[:, 1] = out[:, 1] * (1 - front * (z < 2.46)) + g * front * (z < 2.46)
    ze, ex = P["ze"], P["ex"]
    mul(P["sock"] * 1.25, (0.48, 0.44, 0.42))                                       # the sockets in shadow
    mul(P["brow"] * 0.8, (0.62, 0.58, 0.55))
    lerp(P["brow"] * np.clip((z - (P["zb"] - 0.015)) / 0.03, 0, 1) * 0.7, (0.20, 0.16, 0.10))   # a fringe of dark brow hair on the ridge
    e = ((ax - ex) / 0.031) ** 2 + ((z - ze + 0.002) / 0.0125) ** 2
    lerp(np.clip((1 - e) * 5, 0, 1), (0.66, 0.60, 0.40))                             # the whites, yellowed
    iris = ((ax - ex + 0.004) / 0.0105) ** 2 + ((z - ze + 0.002) / 0.0105) ** 2
    lerp(np.clip((1 - iris) * 5, 0, 1), (0.34, 0.20, 0.06))
    lerp(np.clip((1 - iris * 4) * 5, 0, 1), (0.03, 0.02, 0.02))                      # the pupil
    lid = G((z - (ze + 0.012 - 0.006 * ((ax - ex) / 0.03) ** 2)) / 0.0032) * (np.abs(ax - ex) < 0.036)
    lerp(lid, (0.10, 0.07, 0.04), 0.95)                                               # the heavy upper lid
    lerp(G((z - (ze - 0.016)) / 0.0025) * (np.abs(ax - ex) < 0.034), (0.20, 0.14, 0.09), 0.6)
    for k, m in (("bag", 0.45), ("fold", 0.5), ("glab", 0.45), ("wr", 0.55), ("crow", 0.5), ("chin", 0.5)):
        mul(P[k] * 1.2, (m + 0.1, m + 0.06, m + 0.05))                               # the creases darkened
    lerp(P["lowlip"] * 0.55, (0.36, 0.24, 0.17))                                       # lips a shade ruddier than the skin
    lerp(P["upplip"] * 0.45, (0.34, 0.23, 0.17))
    lerp(np.clip(P["mline"] * 1.6, 0, 1), (0.06, 0.035, 0.03), 0.97)                                 # the mouth line
    lerp(P["nostril"] * 1.2, (0.08, 0.05, 0.04), 0.95)
    return out

# ------------------------------------------------------------------ 2. colour on the high mesh
BRONZE = (0.40, 0.27, 0.10)
BROOCH = (-0.21, 1.85)            # the chest ring's hole centre (x, z) on the 2.6 m shape, and its outer radius
BROOCH_R = 0.14
PANELS = ("--front", "20,25,520,745", "--side", "530,25,850,745", "--back", "860,25,1345,745")


def worley(co, cell, seed):
    """Cellular noise at points co: (F1, F2 distances in cell units, a random 0..1 per nearest cell). Jittered grid, 27 neighbours."""
    g = np.floor(co / cell).astype(np.int64)
    best = np.full((len(co), 2), 9.0, np.float32)
    rid = np.zeros(len(co), np.float32)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = g + np.array([dx, dy, dz])
                h = (c[:, 0] * 73856093 ^ c[:, 1] * 19349663 ^ c[:, 2] * 83492791 ^ seed * 2654435761) & 0xFFFFFFFF
                r = [((h * m + k) & 0xFFFF) / 65535.0 for m, k in ((1103515245, 12345), (214013, 2531011), (22695477, 1))]
                fp = (c + np.stack(r, 1)) * cell
                d = np.linalg.norm(co - fp, axis=1) / cell
                rr = (((h * 1664525 + 1013904223) & 0xFFFF) / 65535.0).astype(np.float32)
                closer = d < best[:, 0]
                second = (~closer) & (d < best[:, 1])
                best[:, 1] = np.where(closer, best[:, 0], np.where(second, d, best[:, 1]))
                best[:, 0] = np.where(closer, d, best[:, 0])
                rid = np.where(closer, rr, rid)
    return best[:, 0], best[:, 1], rid


def stony_skin(co, col, face_k):
    """Round 4: the sheet's stony, pitted skin. Three scales of cellular noise on the colour: pebbles (a tone each, dark cracks between), small pits and
    a fine grit. Gentler on the face (face_k) so the round-3 features stay clear."""
    out = col.copy()
    f1, f2, rid = worley(co.astype(np.float64), 0.034, 11)
    crack = np.clip(1 - (f2 - f1) / 0.16, 0, 1) ** 1.5
    dome = np.clip(1 - f1 / 0.75, 0, 1)
    tone = (0.86 + 0.30 * rid) * (0.92 + 0.12 * dome)
    g1, g2, rid2 = worley(co.astype(np.float64), 0.015, 23)
    pit = np.clip(1 - g1 / 0.30, 0, 1)
    crack2 = np.clip(1 - (g2 - g1) / 0.22, 0, 1) ** 1.5
    h1, _, rid3 = worley(co.astype(np.float64), 0.0065, 37)
    grit = (rid3 - 0.5) * 0.22 + np.clip(1 - h1 / 0.35, 0, 1) * -0.14
    shade = tone * (1 - 0.46 * crack) * (1 - 0.36 * pit) * (1 - 0.14 * crack2) * (1 + grit)
    shade = 1 + (shade - 1) * face_k
    out = np.clip(out * shade[:, None], 0, 1)
    return out


def colour_high(co, tri):
    """Vertex colours for every high-mesh vertex, from the sheet (colour_project.py) plus a mask of the brooch's vertices."""
    import subprocess
    npz = os.path.join(SCR, "troll-hi.npz")
    outp = os.path.join(SCR, "troll-vcol.npy")
    if not ("--from-cache" in argv() and os.path.exists(outp)):
        r = subprocess.run(["python", "-I", os.path.join(HERE, "colour_project.py"), npz, SHEET, outp, *PANELS, "--fallback", "0.6,0.5,0.33",
                            "--detail", "troll-skin,moss,bone", "--moss", "--detail-k", "1.3"], capture_output=True, text=True)
        print(r.stdout.strip(), r.stderr.strip()[-400:])
    col = np.load(outp)
    d2 = (co[:, 0] - BROOCH[0]) ** 2 + (co[:, 2] - BROOCH[1]) ** 2
    brooch = (d2 < BROOCH_R ** 2) & (co[:, 1] < -0.31)
    moss = np.load(outp.replace(".npy", "-moss.npy"))
    moss = np.where(brooch, 0.0, moss)
    moss = np.where((co[:, 2] > 1.98) & (co[:, 1] < -0.20) & (np.abs(co[:, 0]) < 0.32), 0.0, moss)       # round 3: no moss on the face
    moss = np.where(co[:, 2] > 2.22, moss * 0.30, moss)                                                  # round 4: the head is mostly bare skin, as on the sheet
    # round stony nodules (the spec: "pitted with small round stony nodules"): pale domes with a dark rim, on the bare skin below the face
    r = np.random.RandomState(9003)
    cand = np.where((moss < 0.3) & (co[:, 2] < 2.15) & (co[:, 2] > 0.15) & ~brooch & (np.arange(len(co)) < NBODY))[0]
    col = col.copy()
    for ci in r.choice(cand, 260, replace=False):
        rad = r.uniform(0.022, 0.05)
        d = np.linalg.norm(co - co[ci], axis=1) / rad
        m = d < 1.15
        t = d[m]
        shade = np.where(t < 0.72, 1.13, np.where(t < 1.0, 0.70, 0.90))
        col[m] = np.clip(col[m] * shade[:, None], 0, 1)
    # round 4: the head's stony lumps (the same ones head_lumps raised), pale domes with a dark rim; less moss on the head so the bumps show
    for c in LUMPS:
        d = np.linalg.norm(co - c[:3], axis=1) / (c[3] * 1.25)
        m = d < 1.15
        t = d[m]
        shade = np.where(t < 0.70, 1.16, np.where(t < 0.92, 0.66, 0.88))
        col[m] = np.clip(col[m] * shade[:, None], 0, 1)
    fx, fy, fz = co[:, 0], co[:, 1], co[:, 2]
    in_face = (fy < -0.12) & (np.abs(fx) < 0.27) & (fz > 1.98) & (fz < 2.62)
    face_k = np.where(in_face, 0.6, 1.0).astype(np.float32)
    col = stony_skin(co, col, face_k)
    col = paint_troll_face(co, col)
    ear = np.arange(len(co)) >= NBODY
    fskin = np.median(col[(fy < -0.2) & (fz > 2.15) & (fz < 2.45) & (np.abs(fx) < 0.2)], axis=0)
    if ear.any():                                    # the ears: the head's own stony skin, a paler rim, the folds darkened
        head = (~ear) & (fz > 2.25) & (fz < 2.5) & (np.abs(fx) < 0.3) & (fy > -0.1)
        ratio = fskin / np.maximum(np.median(col[head], axis=0), 1e-3)                      # the ears keep the projected colour and its swatch grain, brought to the face's skin tone
        col[ear] = np.clip(col[ear] * ratio[None, :], 0, 1)
        col[ear] = stony_skin(co[ear], col[ear], np.float32(1.0))
        fold = ear_fold_vertices()[:, None]
        col[ear] = np.clip(col[ear] * (1 - 0.45 * fold), 0, 1)
    # the back and sides of the head are the face's skin with the sheet's pale nodules, not the moss-green the back panel gives
    backw = np.clip((fz - 2.15) / 0.08, 0, 1) * np.clip((fy + 0.10) / 0.15, 0, 1) * (~ear)
    col = col * (1 - 0.65 * backw[:, None]) + fskin[None, :] * (0.65 * backw[:, None]) * (0.85 + 0.3 * (col.mean(1, keepdims=True) / max(col.mean(), 1e-3)) ** 0.5)
    bk = (fz > 2.3) & (fy > 0.05) & ~ear
    print('BACKHEAD col', col[bk].mean(0).round(3), 'moss', float(moss[bk].mean()))
    print("BROOCH_VERTS", int(brooch.sum()), "MOSS mean", float(moss.mean()), "nodules 260")
    return col, (brooch.astype(np.float32), moss)


def hi_object(co, tri, col, brooch):
    ob = mesh_from_arrays("troll_hi", co, tri)
    me = ob.data
    for p in me.polygons:
        p.use_smooth = True
    for name, arr in (("c", col), ("m", np.stack([brooch[0], brooch[1], np.zeros_like(brooch[0])], 1))):
        ca = me.color_attributes.new(name, "FLOAT_COLOR", "POINT")
        rgba = np.concatenate([arr ** 2.2 if name == "c" else arr, np.ones((len(arr), 1), np.float32)], 1)   # (the bake reads linear)
        ca.data.foreach_set("color", rgba.astype(np.float32).ravel())
    return ob


def emit_material(name, layer):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = layer
    nt.links.new(vc.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


# ------------------------------------------------------------------ 3. the low mesh and its atlas
TARGET_TRIS = 5900                 # the body; roots, dagger and sapling bring it to just under 7,500
STRIP = 0.9                        # the atlas's lower 90% is the body's UVs; the top strip holds the swatch patches (bronze, rust, grip, roots)


def region_of(v):
    x, y, z = v.co
    if z > 2.1:
        return "head"
    if z < 0.32 or (abs(x) > 0.55 and 0.45 < z < 1.2):
        return "ext"                                            # the feet and toes, the hands and forearms
    return "body"


def decimate_regions(lo, want, region_fn=None):
    """Decimate one region at a time: its vertices free, every other vertex locked (weight 0), so the head, hands and feet keep the
    triangles they are given and the body takes the rest of the cut. `want` maps region -> triangles it should end with."""
    import lib_finish as F
    region_fn = region_fn or region_of
    reg = [region_fn(v) for v in lo.data.vertices]
    for name in ("body", "head", "ext"):
        vg = lo.vertex_groups.get("free") or lo.vertex_groups.new(name="free")
        for v in lo.data.vertices:
            vg.add([v.index], 1.0 if reg[v.index] == name else 0.0, "REPLACE")
        lo.data.calc_loop_triangles()
        tri_free = sum(1 for t in lo.data.loop_triangles if any(reg[i] == name for i in t.vertices))
        n0 = len(lo.data.loop_triangles)
        F.select_only(lo)
        md = lo.modifiers.new("dec", "DECIMATE")
        md.ratio = min(1.0, (n0 - tri_free + want[name]) / n0)
        md.vertex_group = "free"
        bpy.ops.object.modifier_apply(modifier=md.name)
        lo.data.calc_loop_triangles()
        reg = [region_fn(v) for v in lo.data.vertices]
        print("DECIMATE", name, "free tris", tri_free, "->", sum(1 for t in lo.data.loop_triangles if any(reg[i] == name for i in t.vertices)),
              "total", len(lo.data.loop_triangles))
    lo.vertex_groups.clear()


def boost_uv(lo, is_face, k, margin=0.004):
    """Give the face more of the atlas: scale the UV islands whose faces are_face(centre) by k about their own centres, then pack every island again
    (relative sizes kept), so the eyes, brows and lips get k times the texels the body has."""
    me = lo.data
    uvl = me.uv_layers.active.data
    parent = list(range(len(me.polygons)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    seen = {}
    for p in me.polygons:
        for li in p.loop_indices:
            u = uvl[li].uv
            key = (me.loops[li].vertex_index, round(u[0], 5), round(u[1], 5))
            if key in seen:
                parent[find(p.index)] = find(seen[key])
            else:
                seen[key] = p.index
    isl = {}
    for p in me.polygons:
        isl.setdefault(find(p.index), []).append(p.index)
    n = 0
    for polys in isl.values():
        zc = np.mean([me.polygons[i].center for i in polys], axis=0)
        if not is_face(zc):
            continue
        loops = [li for i in polys for li in me.polygons[i].loop_indices]
        uvs = np.array([uvl[li].uv[:] for li in loops], np.float32)
        c = (uvs.min(0) + uvs.max(0)) / 2
        for li, u in zip(loops, uvs):
            uvl[li].uv = tuple(c + (u - c) * k)
        n += 1
    import lib_finish as F
    F.select_only(lo)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=False, margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")
    print("UV_BOOST", n, "face islands of", len(isl), "x", k)


def make_low(co, tri, col, brooch):
    import lib_finish as F
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hi = hi_object(co, tri, col, brooch)
    hi.data.materials.append(emit_material("hi_col", "c"))
    hi_mask_mat = emit_material("hi_mask", "m")
    # round 4: the low mesh is the body only; the ears are added after the cut-down as their own clean low-poly leaves (a decimated thin shell goes to
    # slivers with no room for colour). The high mesh keeps the full ears for the bake.
    body_tri = tri[~(tri >= NBODY).any(axis=1)]
    used = np.zeros(NBODY, bool)
    used[body_tri.ravel()] = True
    remap = -np.ones(NBODY, np.int64)
    remap[used] = np.arange(used.sum())
    lo = mesh_from_arrays("barrow_troll", co[:NBODY][used], remap[body_tri].astype(np.int32))
    F.decimate_to(lo, 120000)
    decimate_regions(lo, {"body": 3000, "head": 2800, "ext": 1100})
    ear_tris = 0
    for side in (1, -1):
        ev, et = ear_shell(side, nu=10, nv=7)
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in ev]
        for t in et:
            try:
                bm.faces.new([vs[i] for i in t])
            except ValueError:
                pass
        ebm = bpy.data.meshes.new("ear")
        bm.to_mesh(ebm)
        bm.free()
        eo = bpy.data.objects.new("ear", ebm)
        bpy.context.scene.collection.objects.link(eo)
        bpy.ops.object.select_all(action="DESELECT")
        eo.select_set(True)
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo
        bpy.ops.object.join()
        lo = bpy.context.active_object
        ear_tris += len(et)
    lo.name = "barrow_troll"
    print("EAR_LOW_TRIS", ear_tris)
    for p in lo.data.polygons:
        p.use_smooth = True
    print("LOW_TRIS", F.tri_count(lo))
    F.uv_smart(lo, 0.004)
    boost_uv(lo, lambda c: c[2] > 2.0 and c[1] < 0.05, 1.9)
    boost_uv(lo, lambda c: abs(c[0]) > 0.255 and 2.32 < c[2] < 2.55 and abs(c[1] + 0.04) < 0.12, 1.7)      # the ears get a share of their own
    uvl = lo.data.uv_layers.active.data
    uv = np.empty(len(uvl) * 2, np.float32)
    uvl.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    uv[:, 1] *= STRIP
    uvl.foreach_set("uv", uv.ravel())
    # bake the colour, then the brooch mask, hi -> lo
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 1
    paths = {}
    for nm, mat in (("colour", hi.data.materials[0]), ("mask", hi_mask_mat)):
        hi.data.materials.clear()
        hi.data.materials.append(mat)
        img = bpy.data.images.new("atlas_" + nm, 1024, 1024, alpha=False)
        lm = bpy.data.materials.new("lo_" + nm)
        lm.use_nodes = True
        tex = lm.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        lm.node_tree.nodes.active = tex
        lo.data.materials.clear()
        lo.data.materials.append(lm)
        for o in bpy.context.scene.objects:
            o.select_set(False)
        hi.select_set(True)
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo
        bpy.ops.object.bake(type="EMIT", use_selected_to_active=True, cage_extrusion=0.04, max_ray_distance=0.2, margin=10, use_clear=True)
        p = os.path.join(SCR, f"atlas-{nm}.png")
        img.filepath_raw = p
        img.file_format = "PNG"
        img.save()
        paths[nm] = p
    bpy.data.objects.remove(hi, do_unlink=True)
    lo.data.materials.clear()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCR, "troll-lo.blend"))
    return lo, paths


def swatch_rel(name):
    """A swatch's brightness variation (1.0 = its average), as a 1024 x 1024 array."""
    im = bpy.data.images.load(os.path.join(SWATCH_DIR, name + ".png"))
    im.colorspace_settings.name = "Non-Color"
    px = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4)[..., :3]
    lum = px @ np.array([0.3, 0.55, 0.15], np.float32)
    bpy.data.images.remove(im)
    return lum / lum.mean()


ROOT_C = (0.788, 0.706, 0.541)            # #C9B48A
MOSS_C = (0.31, 0.32, 0.225)                      # #5E6A40 taken down and greyed: a lit render brings a swatch's green up
PATCH_COLOURS = {"bronze": BRONZE, "rust": (0.36, 0.18, 0.09), "grip": (0.18, 0.13, 0.10), "roots": ROOT_C}
BODY_K = 0.9
PATCH_ORDER = ["bronze", "rust", "grip", "roots"]


def patch_uv(name):
    return ((PATCH_ORDER.index(name) + 0.5) / len(PATCH_ORDER), 0.5 + STRIP / 2 + 0.04)     # a point in the middle of the patch


def finish_atlas(paths):
    """Pull the baked colour to the sheet's (pal_pull.py), stamp the brooch bronze, lay the swatch patches in the top strip, save a JPEG q74."""
    import shutil
    import lib_finish as F
    atl = os.path.join(SCR, "atlas.png")
    shutil.copy(paths["colour"], atl)
    F.palette_pull(atl, SHEET, (20, 25, 520, 745))
    im = bpy.data.images.load(atl)
    im.colorspace_settings.name = "Non-Color"
    a = np.array(im.pixels[:], np.float32).reshape(1024, 1024, 4)
    mk = bpy.data.images.load(paths["mask"])
    mk.colorspace_settings.name = "Non-Color"
    m = np.array(mk.pixels[:], np.float32).reshape(1024, 1024, 4)[..., 0] > 0.5
    a[: int(STRIP * 1024), :, :3] *= BODY_K                                      # as dark as the sheet's ink and wash (a lit render brings a swatch up)
    mo = np.array(mk.pixels[:], np.float32).reshape(1024, 1024, 4)[..., 1]
    lum = a[..., :3] @ np.array([0.3, 0.55, 0.15], np.float32)
    rel = np.clip(lum / max(float(lum[m].mean()), 1e-3), 0.55, 1.5) if m.any() else np.ones_like(lum)
    rel_m = np.tile(swatch_rel("moss")[::2, ::2], (2, 2))                        # the moss swatch's detail, twice across the atlas
    for k in range(3):                                                         # moss over the skin, by the baked weight (#5E6A40, taken down for the lit render)
        a[..., k] = np.clip(a[..., k] * (1 - mo) + MOSS_C[k] * (0.55 + 0.45 * rel_m) * mo, 0, 1)
    for k in range(3):
        a[..., k] = np.where(m, np.clip(BRONZE[k] * (0.6 + 0.4 * rel), 0, 1), a[..., k])
    y0 = int(STRIP * 1024) + 8
    rel_b = swatch_rel("bone")
    for i, nm in enumerate(PATCH_ORDER):
        x0, x1 = i * 256, (i + 1) * 256
        for k in range(3):
            base = PATCH_COLOURS[nm][k]
            a[y0:, x0:x1, k] = np.clip(base * (0.9 + 0.1 * rel_b[: 1024 - y0, :256]) if nm == "roots" else base, 0, 1)
    a[..., 3] = 1.0
    im.pixels.foreach_set(a.ravel())
    im.update()
    jpg = os.path.join(SCR, "atlas.jpg")
    im.file_format = "JPEG"
    im.save(filepath=jpg, quality=74)
    print("ATLAS_JPG", os.path.getsize(jpg), "bytes; atlas mean", a[: int(STRIP * 1024), :, :3].reshape(-1, 3).mean(0).round(3))
    return jpg


# ------------------------------------------------------------------ 4. the rig: the people skeleton, moved to this body
PEASANT = os.path.join(ROOT, "assets", "models", "quaternius-universal-people", "peasant-man.glb")
KEEP_CLIPS = ["Idle_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Sword_Attack"]
ARM_PARTS = ("clavicle", "upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb")
FINGERS = ("index", "middle", "ring", "pinky", "thumb")


def fcurves(act):
    return [fc for L in act.layers for st in L.strips for cb in st.channelbags for fc in cb.fcurves]


def is_arm(name):
    return name.split("_")[0] in ARM_PARTS and name.endswith(("_l", "_r"))


def import_skeleton(keep=None):
    keep = keep or KEEP_CLIPS
    bpy.ops.import_scene.gltf(filepath=PEASANT)
    arm = bpy.data.objects["Armature"]
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.parent is arm:
            bpy.data.objects.remove(o, do_unlink=True)
    ad = arm.animation_data
    for tr in list(ad.nla_tracks):
        if tr.name not in keep:
            ad.nla_tracks.remove(tr)
    for a in list(bpy.data.actions):
        if a.name not in keep:
            bpy.data.actions.remove(a)
    return arm


def rebase_arms(arm):
    """The peasant's rest pose is a T (arms out); this troll's arms hang. Make the arm chain's rest pose the idle's first frame (arms down), and
    re-base every clip's arm channels against it (q' = q0^-1 q), so each clip still plays the same absolute poses it always did."""
    from mathutils import Quaternion
    ad = arm.animation_data
    for t in ad.nla_tracks:
        t.mute = True
    ad.action = None
    idle = bpy.data.actions["Idle_Loop"]
    q0 = {}
    for fc in fcurves(idle):
        if fc.data_path.endswith("rotation_quaternion"):
            nm = fc.data_path.split('"')[1]
            if is_arm(nm):
                q0.setdefault(nm, [1, 0, 0, 0])[fc.array_index] = fc.evaluate(0)
    pb = arm.pose.bones
    for b in pb:
        b.rotation_quaternion = (1, 0, 0, 0)
        b.location = (0, 0, 0)
        b.scale = (1, 1, 1)
    for nm, q in q0.items():
        pb[nm].rotation_quaternion = Quaternion(q)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.pose.armature_apply(selected=False)         # every other bone's pose is the identity, so only the arms move
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in pb:
        b.rotation_quaternion = (1, 0, 0, 0)
    for act in bpy.data.actions:
        groups = {}
        for fc in fcurves(act):
            if fc.data_path.endswith("rotation_quaternion"):
                nm = fc.data_path.split('"')[1]
                if is_arm(nm):
                    groups.setdefault(nm, {})[fc.array_index] = fc
        for nm, g in groups.items():
            inv = Quaternion(q0[nm]).inverted()
            n = len(g[0].keyframe_points)
            for i in range(n):
                q = Quaternion([g[k].keyframe_points[i].co[1] for k in range(4)])
                r = inv @ q
                for k in range(4):
                    kp = g[k].keyframe_points[i]
                    kp.co[1] = r[k]
                    kp.handle_left[1] = r[k]
                    kp.handle_right[1] = r[k]
            for k in range(4):
                g[k].update()
    for t in ad.nla_tracks:
        t.mute = False
    print("REBASED_ARMS", sorted(q0))


# joints of this troll (metres, Z up, facing -Y; the left side's x is positive, the right mirrored), read off the shape
JOINTS = {
    "pelvis": ((0, 0.05, 1.28), (0, 0.04, 1.40)),
    "spine_01": ((0, 0.04, 1.40), (0, 0.00, 1.64)),
    "spine_02": ((0, 0.00, 1.64), (0, -0.03, 1.88)),
    "spine_03": ((0, -0.03, 1.88), (0, -0.05, 2.10)),
    "neck_01": ((0, -0.05, 2.10), (0, -0.07, 2.24)),
    "Head": ((0, -0.07, 2.24), (0, 0.00, 2.60)),
    "clavicle": ((0.05, -0.05, 2.07), (0.42, 0.00, 2.07)),
    "upperarm": ((0.45, 0.02, 2.03), (0.64, 0.04, 1.38)),
    "lowerarm": ((0.64, 0.04, 1.38), (0.62, -0.06, 0.84)),
    "hand": ((0.62, -0.06, 0.84), (0.62, -0.10, 0.68)),
    "thigh": ((0.28, 0.03, 1.24), (0.33, -0.06, 0.66)),
    "calf": ((0.33, -0.06, 0.66), (0.34, 0.05, 0.18)),
    "foot": ((0.34, 0.05, 0.18), (0.34, -0.30, 0.07)),
    "ball": ((0.34, -0.30, 0.07), (0.34, -0.46, 0.05)),
    "ball_leaf": ((0.34, -0.46, 0.05), (0.34, -0.58, 0.05)),
}
FINGER_REACH = 0.36               # the wrist to the fingertips on this hand


def scale_skeleton(arm, k):
    """Scale the whole skeleton about the origin (a person of this height), the pelvis and root bob in the clips with it."""
    bpy.context.view_layer.objects.active = arm
    arm.scale = (k, k, k)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for act in bpy.data.actions:
        for fc in fcurves(act):
            if fc.data_path in ('pose.bones["pelvis"].location', 'pose.bones["root"].location'):
                for kp in fc.keyframe_points:
                    kp.co[1] *= k
                    kp.handle_left[1] *= k
                    kp.handle_right[1] *= k
                fc.update()


def fit_skeleton(arm):
    """Edit every bone's head and tail to this body: the main chains to JOINTS, the fingers carried with their hand (turned and scaled)."""
    from mathutils import Vector
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for b in eb:
        b.use_connect = False
    old = {b.name: (b.head.copy(), b.tail.copy()) for b in eb}
    moved = {}
    for key, (h, t) in JOINTS.items():
        for side, sx in (("l", 1), ("r", -1)):
            nm = key if key in ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head") else f"{key}_{side}"
            if nm in moved or nm not in eb:
                continue
            if key in ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head"):
                moved[nm] = (Vector(h), Vector(t))
            else:
                moved[nm] = (Vector((h[0] * sx, h[1], h[2])), Vector((t[0] * sx, t[1], t[2])))
    for side in ("l", "r"):
        h0, h1 = old[f"hand_{side}"]
        wrist_new, dir_new = moved[f"hand_{side}"][0], (moved[f"hand_{side}"][1] - moved[f"hand_{side}"][0]).normalized()
        tip_old = max(((old[f"{f}_04_leaf_{side}"][1] if f != "thumb" else old[f"{f}_04_leaf_{side}"][1]) for f in FINGERS), key=lambda p: (p - h0).length)
        k = FINGER_REACH / (tip_old - h0).length
        rot = (h1 - h0).normalized().rotation_difference(dir_new)
        for f in FINGERS:
            for nm in (f"{f}_01_{side}", f"{f}_02_{side}", f"{f}_03_{side}", f"{f}_04_leaf_{side}"):
                moved[nm] = tuple(wrist_new + rot @ ((p - h0) * k) for p in old[nm])
    for nm, (h, t) in moved.items():
        b = eb[nm]
        b.head, b.tail = h, t
    bpy.ops.object.mode_set(mode="OBJECT")
    # a bob in the clips (pelvis, root) is in the peasant's metres: stretch it to this body's legs
    k = 1.28 / 0.95
    for act in bpy.data.actions:
        for fc in fcurves(act):
            if fc.data_path in ('pose.bones["pelvis"].location', 'pose.bones["root"].location'):
                for kp in fc.keyframe_points:
                    kp.co[1] *= k
                    kp.handle_left[1] *= k
                    kp.handle_right[1] *= k
                fc.update()


def attach_mesh(arm, lo):
    """Skin the low mesh to the skeleton: Blender's bone-heat weights on the main body bones (fingers and toe tips carry nothing, their hand and
    foot move them), the strongest four influences kept and smoothed."""
    for b in arm.data.bones:
        b.use_deform = not (b.name.startswith(FINGERS) or b.name.startswith("ball_leaf") or b.name == "root")
    for o in bpy.context.scene.objects:
        o.select_set(False)
    lo.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    bpy.context.view_layer.objects.active = lo
    # a vertex the heat map missed takes the nearest body bone (below); then the weights are smoothed over the mesh's edges, the strongest four kept
    # a vertex the heat map missed takes the nearest body bone
    names = [g.name for g in lo.vertex_groups]
    heads = {b.name: (b.head_local, b.tail_local) for b in arm.data.bones if b.use_deform}
    miss = 0
    for v in lo.data.vertices:
        if sum(g.weight for g in v.groups) > 0.01:
            continue
        miss += 1
        best, bd = None, 1e9
        for nm, (h, t) in heads.items():
            ab = t - h
            tt = max(0.0, min(1.0, (v.co - h).dot(ab) / max(ab.length_squared, 1e-9)))
            d = (v.co - (h + ab * tt)).length
            if d < bd:
                best, bd = nm, d
        lo.vertex_groups[best].add([v.index], 1.0, "REPLACE")
    me = lo.data
    nv, ng = len(me.vertices), len(lo.vertex_groups)
    W = np.zeros((nv, ng), np.float32)
    for v in me.vertices:
        for g in v.groups:
            W[v.index, g.group] = g.weight
    ed = np.array([e.vertices[:] for e in me.edges])
    deg = np.bincount(ed.ravel(), minlength=nv).astype(np.float32)
    for _ in range(3):
        acc = np.zeros_like(W)
        np.add.at(acc, ed[:, 0], W[ed[:, 1]])
        np.add.at(acc, ed[:, 1], W[ed[:, 0]])
        W = 0.5 * W + 0.5 * acc / np.maximum(deg, 1)[:, None]
    top = np.argsort(-W, axis=1)[:, 4:]
    np.put_along_axis(W, top, 0.0, axis=1)
    W[W < 0.02] = 0.0
    W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
    for g in lo.vertex_groups:
        g.remove(list(range(nv)))
    for gi in range(ng):
        for vi in np.where(W[:, gi] > 0)[0]:
            lo.vertex_groups[gi].add([int(vi)], float(W[vi, gi]), "REPLACE")
    for b in arm.data.bones:
        b.use_deform = True
    print("WEIGHTS vertices the heat map missed:", miss, "of", len(lo.data.vertices))


# ------------------------------------------------------------------ 5. roots, dagger, sapling
def tube(bm, uvl, uv, pts, radii, sides=3, jump=0.34):
    """A thin tube along `pts` (radius per point), tris, every corner at the swatch patch `uv`. Cut where the points jump (a ray that missed)."""
    cuts = [0] + [i for i in range(1, len(pts)) if (pts[i] - pts[i - 1]).length > jump] + [len(pts)]
    out = []
    for a, b in zip(cuts, cuts[1:]):
        if b - a >= 4:
            out += _tube(bm, uvl, uv, pts[a:b], radii[a:b], sides)
    return out


def _tube(bm, uvl, uv, pts, radii, sides=3):
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = t.cross(Vector((0, 0, 1)))
        if u.length < 1e-4:
            u = t.cross(Vector((1, 0, 0)))
        u.normalize()
        v = t.cross(u)
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / sides) + v * math.sin(2 * math.pi * k / sides)) * radii[i]) for k in range(sides)])
    out = [v for r in rings for v in r]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            for tri in ((r0[k], r0[j], r1[j]), (r0[k], r1[j], r1[k])):
                try:
                    f = bm.faces.new(tri)
                except ValueError:
                    continue
                f.smooth = True
                for l in f.loops:
                    l[uvl].uv = uv
    return out


def moss_amount(p, n):
    """The same sum colour_project.py paints the moss with, without its noise: shoulders, upper back, tops of the arms."""
    sh = max(0.0, min(1.0, (p.z - 1.15) / 0.7))
    top = max(0.0, min(1.0, n.z * 1.3 + 0.1))
    back = max(0.0, min(1.0, n.y * 1.5 + 0.2))
    arm = 1.0 if abs(p.x) > 0.45 else 0.0
    return sh * max(top, back) * (0.7 + 0.3 * arm)


def add_extras(arm, lo):
    """Pale roots over the chest and arms, a rusted dagger at the waist, and the dead sapling on one shoulder (a cutout card)."""
    import kit as K
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    bpy.context.view_layer.update()
    bvh = BVHTree.FromObject(lo, bpy.context.evaluated_depsgraph_get())

    def hit(o, d):
        loc, nrm, idx, dist = bvh.ray_cast(Vector(o), Vector(d).normalized())
        return (loc, nrm) if loc is not None else (None, None)
    bm = bmesh.new()
    cl = bm.faces.layers.int.new("cat")
    uvl = bm.loops.layers.uv.new(lo.data.uv_layers.active.name)
    uv_root, uv_rust, uv_grip = patch_uv("roots"), patch_uv("rust"), patch_uv("grip")
    r = random.Random(9002)
    root_v, rigid = [], []

    def walk(x, z, ang, steps, front=True):
        """A root laid on the surface: ray-cast onto the chest (or back) at each step, wander a little, mostly downhill."""
        pts = []
        for i in range(steps):
            loc, nrm = hit((x, -1.6 if front else 1.6, z), (0, 1 if front else -1, 0))
            if loc is None or abs(x) > 0.85:
                break
            pts.append(loc + nrm * 0.013)
            ang += r.uniform(-0.35, 0.35)
            x += 0.065 * math.sin(ang)
            z -= 0.065 * math.cos(ang)
        return pts
    paths = []
    for k in range(8):                                      # across the chest and belly from the right shoulder (the sheet's roots run from there, down and across)
        paths.append((-0.30 + r.uniform(-0.1, 0.55), 1.98 + r.uniform(0, 0.08), r.uniform(-0.1, 0.7), 15, True))
    for k in range(5):                                      # down the back
        paths.append((r.uniform(-0.55, 0.55), 2.15 + r.uniform(0, 0.1), r.uniform(-0.5, 0.5), 12, False))
    for (x, z, ang, steps, front) in paths:
        pts = walk(x, z, ang, steps, front)
        if len(pts) > 4:
            root_v += tube(bm, uvl, uv_root, pts, [0.019 - 0.009 * (i / len(pts)) for i in range(len(pts))])
            if r.random() < 0.7 and len(pts) > 7:           # a branch off the middle
                j = len(pts) // 2
                bp = walk(pts[j].x, pts[j].z, r.choice((-1, 1)) * 0.9, 6, front)
                if len(bp) > 3:
                    root_v += tube(bm, uvl, uv_root, bp, [0.011 - 0.006 * (i / len(bp)) for i in range(len(bp))])
    for sx in (1, -1):                                      # and spiralling the arms
        for k in range(2):
            pts, a0 = [], r.uniform(0, 2 * math.pi)
            for i in range(11):
                f = i / 10
                ax = Vector((0.62 * sx, 0.0, 1.95 - 1.1 * f))
                ang = a0 + (2.4 + k) * f * (1 if k % 2 else -1)
                rd = Vector((0, math.cos(ang), math.sin(ang)))
                loc, nrm = hit(ax + rd * 0.6, -rd)
                if loc is not None:
                    pts.append(loc + nrm * 0.013)
            if len(pts) > 5:
                root_v += tube(bm, uvl, uv_root, pts, [0.015 - 0.006 * (i / len(pts)) for i in range(len(pts))])
    # the dagger, stuck in the roots at the waist (the sheet: just right of the belly's top, blade down and across)
    loc, nrm = hit(Vector((0.16, -1.2, 1.62)), Vector((0, 1, 0)))
    dag = []
    if loc is not None:
        dd = (nrm * -0.55 + Vector((0, 0, -0.55)) + Vector((-0.3, 0, 0))).normalized()
        dv, df = K.lathe(bm, cl, 3, loc + nrm * 0.015, -dd, Vector((1, 0, 0)), [(-0.08, 0.024, 0.026), (0.0, 0.028, 0.02), (0.0, 0.09, 0.024), (0.016, 0.09, 0.024),
                         (0.017, 0.034, 0.012), (0.26, 0.028, 0.010), (0.34, 0.0, 0.0)], sides=4)
        dag = dv
        for f in df:
            for l in f.loops:
                l[uvl].uv = uv_grip if (l.vert.co - (loc + nrm * 0.015)).dot(-dd) < 0.013 else uv_rust
    # the dead sapling on the right shoulder: two crossed cards, a cutout
    top = Vector((-0.52, 0.0, 3.0))
    loc, nrm = hit(top, Vector((0, 0, -1)))
    sap_f = []
    if loc is not None:
        sp = loc + Vector((0, 0, -0.02))
        import build_barrow_troll as T
        import build_cinder_wolf as W
        for ang in (0.0, math.pi / 2):
            d = Vector((math.cos(ang), math.sin(ang), 0))
            vs = [bm.verts.new(sp - d * 0.14), bm.verts.new(sp + d * 0.14), bm.verts.new(sp + d * 0.14 + Vector((0, 0, 0.44))), bm.verts.new(sp - d * 0.14 + Vector((0, 0, 0.44)))]
            f = bm.faces.new(vs)
            f.material_index = 1
            for l, q in zip(f.loops, [(0.76, 0.51), (0.99, 0.51), (0.99, 0.99), (0.76, 0.99)]):
                l[uvl].uv = q
            sap_f.append(f)
    # moss with hair: cutout tufts hanging off the moss (the sheet's fringe)
    lo_faces = [(p.center, p.normal) for p in lo.data.polygons]
    tuft_f = []
    for _ in range(4000):
        if len(tuft_f) >= 110:
            break
        c, nrm = r.choice(lo_faces)
        if moss_amount(c, nrm) < 0.45 or c.z > 2.3:
            continue
        if c.z > 1.88 and abs(c.x) < 0.40 and nrm.y < 0.3:        # round 3: none hanging in front of the face and chin
            continue
        d = Vector((r.uniform(-0.25, 0.25), 0.15, -1)) - nrm * Vector((r.uniform(-0.25, 0.25), 0.15, -1)).dot(nrm)
        if d.length < 1e-3:
            continue
        d.normalize()
        t = nrm.cross(d).normalized()
        ln, wd = r.uniform(0.11, 0.2), r.uniform(0.1, 0.16)
        root = c - nrm * 0.015
        tip = c + d * ln + nrm * ln * 0.2
        vs = [bm.verts.new(root - t * wd / 2), bm.verts.new(root + t * wd / 2), bm.verts.new(tip + t * wd * 0.45), bm.verts.new(tip - t * wd * 0.45)]
        f = bm.faces.new(vs)
        f.material_index = 1
        cell = r.randrange(0, 7)
        cx, cy = cell % 4, cell // 4
        u0, u1 = (cx * 0.25 + 0.004), ((cx + 1) * 0.25 - 0.004)
        v0, v1 = (cy * 0.5 + 0.004), ((cy + 1) * 0.5 - 0.004)
        if r.random() < 0.5:
            u0, u1 = u1, u0
        for l, q in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
            l[uvl].uv = q
        tuft_f.append(f)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new("extras")
    bm.to_mesh(mesh)
    sap_idx = {v.index for f in sap_f if f.is_valid for v in f.verts}
    n_dag = len(dag)
    bm.free()
    ex = bpy.data.objects.new("extras", mesh)
    bpy.context.scene.collection.objects.link(ex)
    # weights: roots take the nearest surface vertex's; the dagger rides the waist, the sapling the right clavicle
    kd = KDTree(len(lo.data.vertices))
    for v in lo.data.vertices:
        kd.insert(v.co, v.index)
    kd.balance()
    names = {g.index: g.name for g in lo.vertex_groups}
    for g in lo.vertex_groups:
        ex.vertex_groups.new(name=g.name)
    for v in mesh.vertices:
        if v.index in sap_idx:
            ex.vertex_groups["clavicle_r"].add([v.index], 1.0, "REPLACE")
            continue
        co, i, d = kd.find(v.co)
        for g in lo.data.vertices[i].groups:
            ex.vertex_groups[names[g.group]].add([v.index], g.weight, "REPLACE")
    return ex


def sapling_material(img):
    m = bpy.data.materials.new("straw")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    t.extension = "EXTEND"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.95
    m.use_backface_culling = False
    return m


def sapling_image():
    """The cutout sheet (moss tufts in cells 0-6, the dead sapling in cell 7), tinted: moss green for the tufts, grey-brown for the twigs."""
    import build_barrow_troll as T
    import build_cinder_wolf as W
    full = T.cutout_image().astype(np.float32)
    h, w = full.shape[:2]
    lum = full[..., :3] @ np.array([0.3, 0.55, 0.15], np.float32)
    rgba = full.copy()
    moss = np.array(MOSS_C, np.float32) * 1.15
    rgba[..., :3] = moss[None, None, :] * (0.55 + 0.7 * lum[..., None])
    cx0, cy0 = 3 * W.CELL_W, 1 * W.CELL_H
    rgba[cy0:cy0 + W.CELL_H, cx0:cx0 + W.CELL_W, :3] = np.array([0.45, 0.40, 0.33], np.float32)
    img = bpy.data.images.new("troll_sapling", w, h, alpha=True)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(np.clip(rgba, 0, 1).astype(np.float32).ravel())
    img.pack()
    img.file_format = "PNG"
    return img


def finish_glb(path, atlas_jpg, cutoff=0.5, prefix="troll"):
    """The sapling's material is alphaMode MASK, cutoff 0.5, double sided (an alpha test, never blended); the atlas is the JPEG (q74)."""
    import json
    import struct
    data = open(path, "rb").read()
    jlen = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + jlen])
    blen = struct.unpack("<I", data[20 + jlen:24 + jlen])[0]
    blob = data[28 + jlen:28 + jlen + blen]
    for m in j["materials"]:
        if m.get("name") == "straw":
            m["name"] = "sapling"
            m["alphaMode"] = "MASK"
            m["alphaCutoff"] = cutoff
            m["doubleSided"] = True
    views = j["bufferViews"]
    chunks = [blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in views]
    mi = next(i for i, m in enumerate(j["materials"]) if m.get("name") == "atlas")
    atlas = j["textures"][j["materials"][mi]["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]
    chunks[j["images"][atlas]["bufferView"]] = open(atlas_jpg, "rb").read()
    j["images"][atlas]["mimeType"] = "image/jpeg"
    for idx, im in enumerate(j["images"]):
        im["name"] = prefix + "_atlas" if idx == atlas else prefix + "_sapling"
    new, off = b"", 0
    for v, c in zip(views, chunks):
        v["byteOffset"], v["byteLength"] = off, len(c)
        new += c + b"\x00" * (-len(c) % 4)
        off += len(c) + (-len(c) % 4)
    j["buffers"][0]["byteLength"] = len(new)
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    out = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(new))
    out += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(new), 0x004E4942) + new
    open(path, "wb").write(out)


def export(arm, lo, out, jpg, prefix="troll", extra=()):
    bpy.ops.object.select_all(action="DESELECT")
    for o in (arm, lo, *extra):
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_texcoords=True, export_normals=True, export_vertex_color="NONE",
        export_materials="EXPORT", export_image_format="AUTO", export_jpeg_quality=74,
        export_cameras=False, export_lights=False, export_skins=True, export_def_bones=False,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        export_optimize_animation_size=True,
    )
    finish_glb(out, jpg, prefix=prefix)


def main():
    co, tri = prep_high()
    print("HIGH", co.shape, tri.shape, co.min(0), co.max(0))
    if arg("--until") == "prep":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mesh_from_arrays("troll_hi", co, tri)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCR, "troll-hi.blend"))
        return
    col, brooch = colour_high(co, tri)
    lo, paths = make_low(co, tri, col, brooch)
    jpg = finish_atlas(paths)
    import lib_finish as F
    F.atlas_material(lo, jpg, 0.95)
    arm = import_skeleton()
    rebase_arms(arm)
    fit_skeleton(arm)
    attach_mesh(arm, lo)
    ex = add_extras(arm, lo)
    sap = sapling_image()
    ex.data.materials.append(lo.data.materials[0])
    ex.data.materials.append(sapling_material(sap))
    bpy.ops.object.select_all(action="DESELECT")
    ex.select_set(True)
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.join()
    lo = bpy.context.active_object
    import build_barrow_troll as T
    T.add_actions(arm)
    tris = sum(len(p.vertices) - 2 for p in lo.data.polygons)
    print("TROLL_TRIANGLES", tris)
    assert tris < 8000, tris
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCR, "troll-rigged.blend"))
    if arg("--until") == "fit":
        return
    out = os.path.abspath(arg("--out", OUT))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    export(arm, lo, out, jpg)
    print("TROLL_OUT", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
