"""The printable STLs of the railway scenery that are not made by print_solid.py from a glb: the buffer stop, the railway signal (post and
base) and the station's own base. Everything is built from the numbers in the model scripts, in a voxel grid (numpy), then meshed the way
print_solid.py meshes (blur, surface nets) and checked with its `check_solid`. Runs inside Blender (bpy), through the build scripts' --print.

The print rules (docs/models/README.md, components.json buildingModel.print): base 3 mm, foot 0.6 mm, chamfer 0.35 mm, nothing under 0.6 mm,
nothing leaning more than 45 degrees over nothing, one watertight solid a file, no supports.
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
sys.path.insert(0, os.path.dirname(HERE))
import print_solid as PS  # noqa: E402

ROOT = PS.ROOT
PRINT = os.path.join(HERE, "print")
MM_PER_M_TOWN = 2.0875                 # the town's own scale: the depot's 2.0875 mm to the metre
MM_PER_M_BIG = 2 * MM_PER_M_TOWN       # the two small things, doubled: 4.175
BASE_MM, FOOT_MM, CHAMFER_MM = 3.0, 0.6, 0.35
MIN_MM = 0.6
STROKE_MM, SPACE_MM, LABEL_MIN_MM = 0.5, 0.45, 2.4
MAX_TRIS = 20000                       # the mesher thins to about this many triangles


class Grid:
    """A boolean voxel grid over a box in millimetres; primitives are added with `|=`."""

    def __init__(self, lo, hi, v=0.1):
        self.v = v
        self.lo = np.array(lo, float)
        self.shape = tuple(int(math.ceil((h - l) / v)) for l, h in zip(lo, hi))
        self.c = [self.lo[i] + (np.arange(self.shape[i]) + 0.5) * v for i in range(3)]
        self.S = np.zeros(self.shape, bool)

    def rng(self, i, a, b):
        return (self.c[i] >= a) & (self.c[i] <= b)

    def box(self, x0, x1, y0, y1, z0, z1, val=True):
        self.S[np.ix_(self.rng(0, x0, x1), self.rng(1, y0, y1), self.rng(2, z0, z1))] = val

    def cyl_y(self, x, z, r, y0, y1, val=True):
        m2 = (self.c[0][:, None] - x) ** 2 + (self.c[2][None, :] - z) ** 2 <= r * r
        my = self.rng(1, y0, y1)
        cur = self.S[:, my, :]
        self.S[:, my, :] = (cur | m2[:, None, :]) if val else (cur & ~m2[:, None, :])

    @staticmethod
    def _inside(P, Q, pts):
        pts = list(pts)
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
            pts = pts[::-1]
        m = True
        for a, b in zip(pts, pts[1:] + pts[:1]):
            m = m & ((b[0] - a[0]) * (Q - a[1]) - (b[1] - a[1]) * (P - a[0]) >= 0)
        return m

    def poly_yz(self, pts, x0, x1, val=True):
        m2 = self._inside(self.c[1][:, None], self.c[2][None, :], pts)
        mx = self.rng(0, x0, x1)
        cur = self.S[mx]
        self.S[mx] = (cur | m2[None]) if val else (cur & ~m2[None])

    def poly_xz(self, pts, y0, y1, val=True):
        m2 = self._inside(self.c[0][:, None], self.c[2][None, :], pts)
        my = self.rng(1, y0, y1)
        cur = self.S[:, my, :]
        self.S[:, my, :] = (cur | m2[:, None, :]) if val else (cur & ~m2[:, None, :])

    def poly_xy(self, pts, z0, z1, val=True):
        m2 = self._inside(self.c[0][:, None], self.c[1][None, :], pts)
        mz = self.rng(2, z0, z1)
        cur = self.S[:, :, mz]
        self.S[:, :, mz] = (cur | m2[:, :, None]) if val else (cur & ~m2[:, :, None])


def strokes(text, unit_mm, narrow=1.0):
    """The stroke-font segments of `text` in mm (x along the line, y up), from tools/lib/stroke-font.mjs."""
    gap = (SPACE_MM + STROKE_MM) / unit_mm
    r = subprocess.run(["node", "-e", "import('./tools/lib/stroke-font.mjs').then(m=>console.log(JSON.stringify(m.strokeLine(%s,%s,%s))))" % (
        json.dumps(text), gap, narrow)], cwd=ROOT, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    return [[a * unit_mm for a in s] for s in d["segs"]], d["width"] * unit_mm


def cut_text(g, lines, centre_xy, height_mm=LABEL_MIN_MM, narrow=1.0, along="x", z1=FOOT_MM):
    """Cut `lines` (a list of strings) into the underside of the grid, foot-deep, in strokes STROKE_MM wide, mirrored so it reads right way
    round when the piece is turned over. along 'x': lines read along x and stack in y; 'y': they read along y and stack in -x."""
    unit = height_mm / 6.0
    gapl = height_mm * 0.7
    built = [strokes(t, unit, narrow) for t in lines]
    total_h = len(lines) * height_mm + (len(lines) - 1) * gapl
    cx, cy = centre_xy
    X, Y = np.meshgrid(g.c[0], g.c[1], indexing="ij")
    cut = np.zeros(X.shape, bool)
    for li, (segs, wd) in enumerate(built):
        top = total_h / 2 - li * (height_mm + gapl)               # the line's top edge, relative to the centre (viewer's up)
        for x0, y0, x1, y1 in segs:
            t0, t1 = x0 - wd / 2, x1 - wd / 2                      # along the line, centred
            h0, h1 = top - height_mm + y0, top - height_mm + y1    # across it: up in the viewer's frame
            if along == "x":
                ax, ay, bx, by = cx - t0, cy + h0, cx - t1, cy + h1                 # mirrored in x (turned over about the Y axis)
            else:
                ax, ay, bx, by = cx + h0, cy + t0, cx + h1, cy + t1                 # read up the piece, glyph tops towards +x
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            u = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1) if L2 > 1e-12 else np.zeros_like(X)
            cut |= (X - (ax + u * dx)) ** 2 + (Y - (ay + u * dy)) ** 2 <= (STROKE_MM / 2) ** 2
    zm = g.rng(2, -1, z1)
    g.S[:, :, zm] &= ~cut[:, :, None]
    return cut


def label_extent(lines, height_mm=LABEL_MIN_MM, narrow=1.0):
    unit = height_mm / 6.0
    w = max(strokes(t, unit, narrow)[1] for t in lines)
    return w, len(lines) * height_mm + (len(lines) - 1) * height_mm * 0.7


def base(g, x0, x1, y0, y1, B=BASE_MM, foot=FOOT_MM, ch=CHAMFER_MM):
    """The plain rectangular base: x0..x1 and y0..y1 at its top, the bottom `foot` standing straight and everything above leaning in by `ch`."""
    for iz, z in enumerate(g.c[2]):
        if z > B:
            break
        grow = ch if z <= foot else ch * (1 - (z - foot) / (B - foot))
        g.box(x0 - grow, x1 + grow, y0 - grow, y1 + grow, z - 1e-6, z + 1e-6)


def wedge_fill(S, gl, reach_mm, v, slope_every=PS.SLOPE_EVERY):
    """Under every overhang a 45-degree wedge (print_solid.py's own step 6), reaching `reach_mm` from what holds it up."""
    dmax = int(math.ceil(reach_mm / v))
    for z in range(S.shape[2] - 1, gl, -1):
        below = S[:, :, z - 1]
        near = below
        for _ in range(dmax - 1):
            near = PS.dil4_2d(near)
        S[:, :, z - 1] = below | ((S[:, :, z] if z % slope_every == 0 else PS.ero6_2d(S[:, :, z])) & near)
    return S


def mesh_and_check(S, g, spec, out, report_path, name):
    """Blur, surface nets, a watertight Blender mesh, the STL; then PS.check_solid. Returns the report (with `ok`)."""
    v = g.v
    S = PS.fix_ambiguous(S)
    fld = S.astype(np.float32)
    ker = np.exp(-0.5 * (np.arange(-3, 4) / PS.BLUR_SIGMA) ** 2)
    ker /= ker.sum()
    for ax in range(3):
        c = np.pad(fld, [(3, 3) if i == ax else (0, 0) for i in range(3)], mode="edge")
        acc = np.zeros_like(fld)
        for j, w in enumerate(ker):
            acc += w * c[tuple(slice(j, j + fld.shape[ax]) if i == ax else slice(None) for i in range(3))]
        fld = acc
    f = 0.5 - fld
    neg0 = f < 0
    neg1 = PS.fix_ambiguous(neg0)
    f[neg1 & ~neg0] = -1e-3
    f = np.pad(f, 1, constant_values=1.0)
    verts, quads = PS.surface_nets(f)
    verts = (verts - 1 + 0.5) * v + g.lo
    verts[:, 2] -= verts[:, 2].min()                          # the bed: the lowest point is z = 0
    verts[verts[:, 2] < 0.08, 2] = 0.0                        # and the bottom layer's rounding is flat on it
    me = bpy.data.meshes.new(name)
    tri = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    me.from_pydata(verts.tolist(), [], tri.tolist())
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    md = ob.modifiers.new("collapse", "DECIMATE")
    md.decimate_type = "COLLAPSE"
    md.ratio = min(1.0, MAX_TRIS / max(1, len(me.polygons)))
    md.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=md.name)
    bml = bmesh.new()                                                       # loose specks the thinning leaves floating (a few dozen triangles) go
    bml.from_mesh(ob.data)
    seen, comps = set(), []
    for f0 in bml.faces:
        if f0.index in seen:
            continue
        stack, comp = [f0], []
        seen.add(f0.index)
        while stack:
            f1 = stack.pop()
            comp.append(f1)
            for e in f1.edges:
                for f2 in e.link_faces:
                    if f2.index not in seen:
                        seen.add(f2.index)
                        stack.append(f2)
        comps.append(comp)
    if len(comps) > 1:
        comps.sort(key=len, reverse=True)
        bmesh.ops.delete(bml, geom=[f for c in comps[1:] if len(c) < 400 for f in c], context="FACES")
        bmesh.ops.delete(bml, geom=[v for v in bml.verts if not v.link_faces], context="VERTS")
        bml.to_mesh(ob.data)
    bml.free()
    bmc = bmesh.new()
    bmc.from_mesh(ob.data)
    bad = sum(1 for e in bmc.edges if not e.is_manifold)
    bmc.free()
    rep = PS.check_solid(ob, spec, v)
    rmin = int(math.ceil((MIN_MM / v - 1) / 2))
    thin = S & ~PS.opening(S, rmin)
    rep["voxelMm"] = v
    rep["thinResidueShare"] = round(float(thin.sum()) / max(1, S.sum()), 5)
    rep["nonManifoldAtMesh"] = bad
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.wm.stl_export(filepath=out, export_selected_objects=True, ascii_format=False, apply_modifiers=True, global_scale=1.0, forward_axis="Y", up_axis="Z")
    PS.stamp_header(out)
    rep["file"] = os.path.relpath(out, ROOT).replace("\\", "/")
    rep["bytes"] = os.path.getsize(out)
    rep["ok"] = bool(rep["watertight"] and rep["pieces"] == 1 and rep["offTilePoints"] == 0 and rep["minZ"] <= 0.001 and rep["overhangShare"] < 0.005)
    return rep


def rect_tops(x0, x1, y0, y1, k):
    """The top of a rectangular base as check_solid's half-planes (stage metres: sx = x / k, sz = -y / k)."""
    return [[{"n": [1, 0], "d": x1 / k}, {"n": [0, 1], "d": -y0 / k}, {"n": [-1, 0], "d": -x0 / k}, {"n": [0, -1], "d": y1 / k}]]


def save(rep, path, name):
    print("PRINT_REPORT " + json.dumps(rep))
    json.dump(rep, open(path, "w"), indent=1)
    if not rep["ok"]:
        raise SystemExit("PRINT_FAILED %s: see PRINT_REPORT" % name)


# ------------------------------------------------------------------ the buffer stop, at twice the town's scale
def buffer_stop(v=0.10):
    import build_buffer_stop as M
    k, B = MM_PER_M_BIG, BASE_MM
    X0, X1, Y0, Y1 = -1.6 * k, 1.6 * k, -2.0 * k, 2.0 * k            # the plot, 3.2 x 4.0 m: the top of the base
    top = B + 1.95 * k
    g = Grid((X0 - 1, Y0 - 1, 0.0), (X1 + 1, Y1 + 1, top + 0.5), v)
    base(g, X0, X1, Y0, Y1)

    def X(a): return a * k
    def Y(a): return a * k
    def Z(a): return B + a * k
    # the sleepers and the rails, raised on the base (a rail is 0.6 mm: twice its true width at this scale)
    for y in M.SLEEPERS:
        g.box(X(-1.2), X(1.2), Y(y - 0.12), Y(y + 0.12), Z(-0.02), Z(M.SLEEP_TOP))
    rw = MIN_MM / k / 2
    for sx in (-1, 1):
        g.box(X(sx * M.GAUGE / 2 - rw), X(sx * M.GAUGE / 2 + rw), Y(M.RAIL_Y0), Y(M.RAIL_Y1), Z(-0.02), Z(M.RAIL_TOP))
    # the posts
    for sx in (-1, 1):
        g.box(X(sx * M.POST_X - M.POST / 2), X(sx * M.POST_X + M.POST / 2), Y(M.POST_Y - M.POST / 2), Y(M.POST_Y + M.POST / 2), Z(-0.02), Z(M.POST_TOP))
    # the space under the beam, closed with a wall between the posts and one shallow pointed-arch recess in its front
    wy0, wy1 = M.POST_Y - M.POST / 2, M.POST_Y + M.POST / 2
    g.box(X(-M.POST_X), X(M.POST_X), Y(wy0), Y(wy1), Z(-0.02), Z(M.BEAM_Z - M.BEAM_H / 2 + 0.02))
    hw, z0, z1 = 0.36, 0.36, 0.56                                                         # half width, where the sides spring, where the point starts
    pts = [(-hw, z0), (hw, z0), (hw, z1), (0.0, z1 + hw), (-hw, z1)]                       # 45 degrees on both sides of the head
    g.poly_xz([(X(a), Z(b)) for a, b in pts], Y(wy0) - 0.1, Y(wy0 + 0.11), val=False)
    # the beam
    g.box(X(-M.BEAM_W / 2), X(M.BEAM_W / 2), Y(M.BEAM_Y - M.BEAM_D / 2), Y(M.BEAM_Y + M.BEAM_D / 2), Z(M.BEAM_Z - M.BEAM_H / 2), Z(M.BEAM_Z + M.BEAM_H / 2))
    # the buffers: a stem and a round head each; the wedge pass below leans the underside of the head back to the beam at 45 degrees
    by = M.BEAM_Y - M.BEAM_D / 2
    for sx in (-1, 1):
        g.cyl_y(X(sx * M.BUF_X), Z(M.BEAM_Z), 0.08 * k, Y(by - 0.16), Y(by + 0.02))
        g.cyl_y(X(sx * M.BUF_X), Z(M.BEAM_Z), 0.20 * k, Y(by - 0.30), Y(by - 0.12))
    # the braces, solid down to the base: a wedge from the back of each post to its foot on the ground
    py = M.POST_Y + M.POST / 2
    for sx in (-1, 1):
        g.poly_yz([(Y(py - 0.02), Z(-0.02)), (Y(M.BRACE_FOOT_Y + 0.12), Z(-0.02)), (Y(M.BRACE_FOOT_Y + 0.12), Z(0.10)), (Y(py), Z(M.POST_TOP - 0.15))],
                  X(sx * M.POST_X - 0.1), X(sx * M.POST_X + 0.1))
    gl = int(round(B / v))
    # what the underside of the beam, its ends and the buffers hang out over is leaned in at 45 degrees
    g.S[:, :, :gl] |= g.S[:, :, gl:gl + 1]                                        # (the base is solid right through)
    wedge_fill(g.S, gl, 2.4, v)
    label = ["BUFFER", "STOP"]
    cut_text(g, label, ((X0 + X1) / 2, 0.0), narrow=0.7)
    name = "buffer-stop"
    spec = {"mmPerM": k, "baseMm": B, "tops": rect_tops(X0, X1, Y0, Y1, k)}
    rep = mesh_and_check(g.S, g, spec, os.path.join(PRINT, name + ".stl"), None, name)
    rep["scaleMmPerM"] = k
    rep["label"] = "BUFFER / STOP cut under the base, 2.4 mm tall, letters condensed to 0.7"
    save(rep, os.path.join(PRINT, name + ".report.json"), name)
    return rep


# ------------------------------------------------------------------ the railway signal: a post lying on its back, and an upright base
def railway_signal(v=0.10):
    import build_railway_signal as M
    k = MM_PER_M_BIG
    thick = 1.6                                           # nothing here is thinner than 1.6 mm, flat behind (z = 0 is the post's back, on the bed)
    foot_z = M.BASE_H
    Y = lambda zm: (zm - foot_z) * k                      # along the post: the foot of the shaft is y = 0
    peg_len, peg = 3.0, 1.2
    arm_y = Y(M.PIVOT.z)
    tip_x = M.ARM_TIP * k
    g = Grid((tip_x - 1.2, -peg_len - 1.0, 0.0), (3.4, Y(M.POST_H) + 1.2, thick + 0.4), v)
    # the post, tapering from 2.2 mm to 1.6 mm wide
    g.poly_xy([(-1.1, 0.0), (1.1, 0.0), (0.8, 20.0), (-0.8, 20.0)], 0.0 - 1e-6, thick)
    # the finial, a flat-backed point (its tip 0.6 mm across)
    g.poly_xy([(-0.8, 19.9), (0.8, 19.9), (0.3, Y(M.POST_H)), (-0.3, Y(M.POST_H))], 0.0 - 1e-6, thick)
    # the arm, level (stop), on the left, with the fishtail's notch cut through it
    aw = 1.8
    g.box(tip_x, -0.7, arm_y - aw / 2, arm_y + aw / 2, -1e-6, thick)
    g.poly_xy([(tip_x - 0.2, arm_y + 0.3), (tip_x + 1.2, arm_y), (tip_x - 0.2, arm_y - 0.3)], -1.0, thick + 1.0, val=False)
    # the lamp, a plain lump beside the post at the arm's height
    g.box(0.7, 2.7, arm_y - 1.0, arm_y + 1.0, -1e-6, thick)
    # the square peg at the foot, 3 mm long, flat behind
    g.box(-peg / 2, peg / 2, -peg_len, 0.2, -1e-6, peg)
    spec = {"mmPerM": k, "baseMm": 0.0, "tops": rect_tops(tip_x - 2, 4, -peg_len - 2, Y(M.POST_H) + 2, k)}
    out = os.path.join(PRINT, "railway-signal.stl")
    rep = mesh_and_check(g.S, g, spec, out, None, "railway-signal")
    share = float(g.S[:, :, 0].sum()) / max(1, int(g.S.any(axis=2).sum()))              # the back: how much of the part's footprint is solid on the bed
    rep.update(scaleMmPerM=k, flatBackShare=round(share, 3),
               thinnestMm=thick, pegMm=[peg, peg, peg_len + 0.2],
               note="lies on its back with no base; check_solid takes the bed as the base (B=0), so it sees every overhang and the one-piece/watertight tests, but not the bed adhesion or warping: the flat back is checked here (flatBackShare)")
    rep["ok"] = bool(rep["ok"] and rep["flatBackShare"] > 0.95)
    save(rep, os.path.join(PRINT, "railway-signal.report.json"), "railway-signal")

    # the base, upright: a plate with the brick block on it and a square hole for the peg
    B = BASE_MM
    P = 5.0
    block, hole = 4.0, peg + 0.4                       # 1.2 mm of wall all round the 1.6 mm hole
    bh_ = 0.5 * k                                      # the brick block, 0.5 m high
    g2 = Grid((-P - 1, -P - 1, 0.0), (P + 1, P + 1, B + bh_ + 0.5), v)
    base(g2, -P, P, -P, P)
    g2.box(-block / 2, block / 2, -block / 2, block / 2, B - 0.05, B + bh_)
    g2.box(-hole / 2, hole / 2, -hole / 2, hole / 2, B + bh_ - (peg_len + 0.2), B + bh_ + 1.0, val=False)
    spec2 = {"mmPerM": k, "baseMm": B, "tops": rect_tops(-P, P, -P, P, k)}
    rep2 = mesh_and_check(g2.S, g2, spec2, os.path.join(PRINT, "railway-signal-base.stl"), None, "railway-signal-base")
    rep2.update(scaleMmPerM=k, holeMm=hole, wallMm=(block - hole) / 2, pegMm=peg, holeDepthMm=peg_len + 0.2,
                note="plate 10 x 10 mm, block 4.0 mm square 2.1 mm high, hole 1.6 mm square 3.2 mm deep (the 1.2 mm peg and 0.2 mm all round)")
    save(rep2, os.path.join(PRINT, "railway-signal-base.report.json"), "railway-signal-base")


# ------------------------------------------------------------------ the station: its base, then print_solid.py --scenery
def station(v=0.10):
    import build_station as M
    k, B = MM_PER_M_TOWN, BASE_MM                                         # the town's own scale, 2.0875 mm to the metre, so it stands beside the depot
    xa, xb = -3.6 * k, 2.0 * k                                            # the plot: hall and platform inside 5.4 m, the platform on the left (-x)
    ya, yb = -4.5 * k, 4.5 * k
    top = B + 0.2
    g = Grid((xa - 1, ya - 1, 0.0), (xb + 1, yb + 1, top), v)
    base(g, xa, xb, ya, yb)
    lw, lh = label_extent(["STATION"])
    cut_text(g, ["STATION"], ((xa + xb) / 2, 0.0), along="y")
    spec = {"mmPerM": k, "baseMm": B, "tops": rect_tops(xa, xb, ya, yb, k)}
    base_stl = os.path.join(PRINT, "station-base.tmp.stl")
    rep = mesh_and_check(g.S, g, spec, base_stl, None, "station-base")
    if not rep["ok"]:
        raise SystemExit("PRINT_FAILED station base: " + json.dumps(rep))
    sc = {
        "hero": "station", "modelPath": os.path.join(M.K.STAGED, "station.glb"), "mmPerM": k, "baseMm": B, "tops": spec["tops"],
        "baseHulls": [rep["triangles"]], "baseStl": base_stl, "room": None,
        "heroSpec": {"fit": [-1, 1, -1, 1], "onto": [-1, 1, -1, 1]},         # (no hall to fit by: the model goes on at its own scale, origin on the plot's middle)
    }
    spec_path = os.path.join(PRINT, "station.scenery.tmp.json")
    json.dump(sc, open(spec_path, "w"))
    cmd = [bpy.app.binary_path, "--background", "--python", os.path.join(os.path.dirname(HERE), "print_solid.py"), "--", "station", "--scenery", spec_path,
           "--tris", "30000", "--out", os.path.join(PRINT, "station.stl"), "--report", os.path.join(PRINT, "station.report.json")]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = r.stdout + r.stderr
    for line in out.splitlines():
        if line.startswith(("PRINT", "PRINT_REPORT", "PRINT_FAILED")) or "Error" in line or "Traceback" in line:
            print(line)
    for f in (base_stl, spec_path):
        if os.path.exists(f):
            os.remove(f)
    if r.returncode:
        raise SystemExit("PRINT_FAILED station (see above)")
    rep2 = json.load(open(os.path.join(PRINT, "station.report.json")))
    rep2.update(scaleMmPerM=k, label="STATION cut under the base, 2.4 mm tall, reading up the long side",
                note="made by print_solid.py --scenery with OVERRIDES['station'] (platform, under-canopy solid with three pointed-arch recesses, raised clock disc and name plate)")
    json.dump(rep2, open(os.path.join(PRINT, "station.report.json"), "w"), indent=1)
    return rep2
