"""The villager (Corin Vale) rebuilt on the clean ranger-man body, round 5 (25 Dec 2026). STAGED ONLY.

    blender --background --python tools/blender/characters/build_villager_rebuild.py -- [--out PATH]

Output: tools/blender/characters/staged/living-test-villager-colab.glb (Corin's live corin-vale.glb, data/ and docs/world/ are not touched).

What this is: build_corin_vale.py's own build (the clean CC0 ranger-man body, its 65-bone skeleton and seven clips, dressed in the sheet's
clothes: cloak, shirt, waistcoat, breeches, wraps, boots, satchel, hair cards, staff) run in the same Blender session, with
  * the ranger's face replaced by ROUND 4's face: the same Quaternius head (the ranger's SuperHero_Male is the very mesh round 4 grafted), the mouth
    lifted into the slight smile, and the smile lines, crow's feet, forehead lines, eye bags, brows, lips, nostrils and eyes that villager_head.py
    carves on a twice-subdivided copy, PROJECTED (baked) onto the ranger's own head mesh (cut down to about 1,600 triangles) and its eyeballs, into a
    512 px square of the one 1024 px atlas. The head is not moved or scaled: it is the adult 0.216 m chin to crown it always was;
  * a new neckerchief, knotted at the throat with two short ends hanging, sitting low on the collar so the chin never meets it;
  * the cloak's open front narrowed so two bands of it frame the waistcoat in a front view;
  * every part cut down to the budget (under 8,000 triangles for the figure).
build_corin_vale.py is only given three hooks (CLOAK_ARC, HOOK, and a main guard); corin-vale.glb comes out of it byte for byte as before.

Licence: ranger-man and its clips are CC0 (Quaternius); the face is round 4's carving and paint (this repository's, on a Quaternius CC0 head).
No Hunyuan3D output remains in this model, so the Tencent licence no longer applies to it.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
for sub in ("monsters", "living-test", "."):
    sys.path.insert(0, os.path.join(ROOT, "tools", "blender", sub))
sys.path.insert(0, HERE)
import build_barrow_troll_colab as TC  # noqa: E402
import build_corin_vale as C  # noqa: E402
import villager_head as VH  # noqa: E402

OUT = os.path.join(HERE, "staged", "living-test-villager-colab.glb")
TMP = os.path.join(os.environ.get("TEMP", "."), "villager-rebuild")
os.makedirs(TMP, exist_ok=True)
SHIFT = VH.SHIFT                                  # ranger frame -> round 4's frame (the face's numbers are in that frame)

# the atlas: the face takes the bottom-left 512 px square; the clothes tiles are re-laid in the rest (u0, v0, u1, v1; v up)
FACE = (0.0, 0.0, 0.5, 0.5)
HEAD_UV = (0.0, 0.0625, 0.5, 0.5)                 # the head's islands
EYE_UV = (0.0, 0.0, 0.125, 0.0625)                # two eyeballs, 64 px each
TILES = {
    "linen": (0.0, 0.75, 0.5, 1.0), "vest": (0.5, 0.75, 1.0, 1.0),
    "breeches": (0.0, 0.5, 0.5, 0.75), "wrap": (0.5, 0.5, 1.0, 0.75),
    "boot": (0.5, 0.3125, 1.0, 0.5), "satchel": (0.5, 0.1875, 1.0, 0.3125),
    "scarf": (0.5, 0.0, 0.625, 0.1875), "staff": (0.625, 0.0, 0.75, 0.1875), "belt": (0.75, 0.0, 0.875, 0.1875), "paper": (0.875, 0.0, 1.0, 0.1875),
}
BUDGET = {"Corin_Belt": 120, "Corin_Boots": 900, "Corin_Breeches": 620, "Corin_Cloak": 900, "Corin_Sleeves": 1100,
          "Corin_Waistcoat": 800, "Eyes": 160, "SuperHero_Male": 1600}
STATE = {}
SCARF_DROP = 0.022                                # how far the neckerchief sits below where the collar's top would put it (the chin's room)


# ------------------------------------------------------------------ helpers
def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def decimate(o, target):
    n = tri_count(o)
    if n <= target:
        return
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    md = o.modifiers.new("Dec", "DECIMATE")
    md.decimate_type = "COLLAPSE"
    md.ratio = target / n
    md.delimit = {"UV"}
    md.use_collapse_triangulate = True
    bpy.ops.object.modifier_move_to_index(modifier=md.name, index=0)
    bpy.ops.object.modifier_apply(modifier=md.name)
    for p in o.data.polygons:
        p.use_smooth = True
    print("DECIMATE", o.name, n, "->", tri_count(o))


def mesh_arrays(o, weld):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    co = np.array([v.co[:] for v in bm.verts], np.float32)
    tri = np.array([[v.index for v in f.verts] for f in bm.faces], np.int32)
    bm.free()
    return co, tri


def set_co(o, co):
    o.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
    o.data.update()


def get_co(o):
    c = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get("co", c)
    return c.reshape(-1, 3)


def smart_unwrap(o, angle=70):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.004)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=False, margin=0.006)
    bpy.ops.object.mode_set(mode="OBJECT")


def remap_uv(o, box):
    u0, v0, u1, v1 = box
    uvl = o.data.uv_layers.active.data
    uv = np.empty(len(uvl) * 2, np.float32)
    uvl.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    lo, hi = uv.min(0), uv.max(0)
    uv = (uv - lo) / np.maximum(hi - lo, 1e-9)
    uv[:, 0] = u0 + uv[:, 0] * (u1 - u0)
    uv[:, 1] = v0 + uv[:, 1] * (v1 - v0)
    uvl.foreach_set("uv", uv.astype(np.float32).ravel())


def eye_uv(o):
    """Orthographic from the front, one 64 px square per eyeball (the right eye, +x... at the left of the pair): the iris is a disc in it."""
    co = get_co(o) + SHIFT
    uvl = o.data.uv_layers.active.data
    me = o.data
    cen = {}
    for sgn in (-1, 1):
        sel = (co[:, 0] - VH.CX) * sgn > 0
        cen[sgn] = co[sel].mean(0)
    u0, v0, u1, v1 = EYE_UV
    for p in me.polygons:
        for li in p.loop_indices:
            c = co[me.loops[li].vertex_index]
            sgn = 1 if c[0] - VH.CX > 0 else -1
            d = c - cen[sgn]
            r = 0.0125
            sx = (d[0] * (1 if sgn > 0 else 1)) / r
            sz = d[2] / r
            half = 0 if sgn > 0 else 1
            a = 0.5 + 0.46 * np.clip(sx, -1, 1) / 2 * 1.0
            b = 0.5 + 0.46 * np.clip(sz, -1, 1) / 2 * 1.0
            uvl[li].uv = (u0 + (half * 0.5 + a * 0.5) * (u1 - u0), v0 + b * (v1 - v0))


# ------------------------------------------------------------------ the face: carved on a copy, projected onto the ranger's head
def face_atlas():
    """Runs where Corin's atlas is painted (the ranger's meshes are in the scene): cut the head and eyes down, unwrap them into their squares of the atlas,
    and bake round 4's carved and painted face onto them. Returns the 1024 px face image as an array (row 0 at the bottom)."""
    head, eyes = bpy.data.objects["SuperHero_Male"], bpy.data.objects["Eyes"]
    # the high copies (round 4's own functions), moved back into the ranger's frame
    hc, ht = mesh_arrays(head, 0.001)
    ec, et = mesh_arrays(eyes, 1e-5)
    s_co, s_tri, s_col = VH.skin_hi((hc + SHIFT, ht))
    e_co, e_tri, e_col = VH.eyes_hi((ec + SHIFT, et))
    # the low head: cut down, the smile lifted into its vertices, unwrapped
    decimate(head, BUDGET["SuperHero_Male"])
    set_co(head, VH.smile_warp(get_co(head) + SHIFT) - SHIFT)
    smart_unwrap(head)
    remap_uv(head, HEAD_UV)
    decimate(eyes, BUDGET["Eyes"])
    for p in eyes.data.polygons:
        p.use_smooth = True
    if not eyes.data.uv_layers:
        eyes.data.uv_layers.new(name="UVMap")
    eye_uv(eyes)
    # bake
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 1
    img = bpy.data.images.new("face_bake", 1024, 1024, alpha=False)
    img.colorspace_settings.name = "sRGB"
    lm = bpy.data.materials.new("face_bake_mat")
    lm.use_nodes = True
    tex = lm.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    lm.node_tree.nodes.active = tex
    z = np.zeros
    jobs = [("skin", head, s_co - SHIFT, s_tri, s_col, 0.012, 0.04), ("eyes", eyes, e_co - SHIFT, e_tri, e_col, 0.008, 0.03)]
    for i, (nm, low, co, tri, col, ext, dist) in enumerate(jobs):
        hi = TC.hi_object(co.astype(np.float32), tri, col, (z(len(co), np.float32), z(len(co), np.float32)))
        hi.data.materials.append(TC.emit_material("hi_" + nm, "c"))
        dup = low.copy()
        dup.data = low.data.copy()
        for md in list(dup.modifiers):
            dup.modifiers.remove(md)
        sc.collection.objects.link(dup)
        dup.parent = None
        dup.matrix_world = low.matrix_world.copy()
        hi.matrix_world = low.matrix_world.copy()
        dup.data.materials.clear()
        dup.data.materials.append(lm)
        for o in sc.objects:
            o.select_set(False)
        hi.select_set(True)
        dup.select_set(True)
        bpy.context.view_layer.objects.active = dup
        bpy.ops.object.bake(type="EMIT", use_selected_to_active=True, cage_extrusion=ext, max_ray_distance=dist, margin=6, use_clear=(i == 0))
        bpy.data.objects.remove(dup, do_unlink=True)
        bpy.data.objects.remove(hi, do_unlink=True)
        print("BAKED", nm)
    p = os.path.join(TMP, "face-bake.png")
    img.filepath_raw = p
    img.file_format = "PNG"
    img.save()
    im2 = bpy.data.images.load(p)
    im2.colorspace_settings.name = "Non-Color"
    a = np.array(im2.pixels[:], np.float32).reshape(1024, 1024, 4)[:, :, :3]
    bpy.data.images.remove(im2)
    bpy.data.images.remove(img)
    STATE["face"] = a
    return a


def patched_paint_atlas():
    A = ORIG_PAINT()
    f = face_atlas()
    x0, y0, x1, y1 = [int(v * 1024) for v in FACE]
    A[y0:y1, x0:x1] = f[y0:y1, x0:x1]
    return np.clip(A, 0, 1)


ORIG_PAINT = C.paint_atlas
ORIG_CLOAK = C.paint_cloak


def small_cloak():
    """The cloak's cutout at 256 x 512 (the file is under 1.5 MB): the same painting, boxed down."""
    a = ORIG_CLOAK()
    h, w = a.shape[:2]
    a = a.reshape(h // 2, 2, w // 2, 2, 4).mean((1, 3))
    a[:, :, 3] = (a[:, :, 3] > 0.5).astype(np.float32)
    return a


# ------------------------------------------------------------------ the neckerchief
def surface_bvh(names):
    verts, polys = [], []
    for n in names:
        o = bpy.data.objects[n]
        mw = o.matrix_world
        base = len(verts)
        verts += [mw @ v.co for v in o.data.vertices]
        polys += [[base + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons([tuple(v) for v in verts], polys)


def neckerchief(arm):
    """A band round the collar, a knot at the front and two short ends hanging down the chest. All of it rides the neck bone and sits low enough that the
    chin (even bowed) never reaches it."""
    for o in list(bpy.data.objects):
        if o.name.startswith("Corin_Neckerchief"):
            bpy.data.objects.remove(o, do_unlink=True)
    head = bpy.data.objects["SuperHero_Male"]
    hv = np.array([(head.matrix_world @ v.co)[:] for v in head.data.vertices])
    ring = hv[(hv[:, 2] > 1.535) & (hv[:, 2] < 1.55)]
    cx, cy = ring[:, 0].mean(), ring[:, 1].mean()
    bvh = surface_bvh(["Corin_Waistcoat", "SuperHero_Male"])

    def radius(th, z):
        """farthest body surface from the neck's axis along direction th (0 = the front, -y), within 0.15 m"""
        d = Vector((math.sin(th), -math.cos(th), 0.0))
        o = Vector((cx, cy, z))
        best = 0.0
        for _ in range(6):
            hit = bvh.ray_cast(o, d, 0.15)
            if hit[0] is None:
                break
            best = max(best, (hit[0] - Vector((cx, cy, z))).length)
            o = hit[0] + d * 0.002
        return best

    NT = 20
    DZ = SCARF_DROP
    zs = [1.552 - DZ, 1.538 - DZ, 1.522 - DZ, 1.508 - DZ]
    rows = [(0.0, 0.0), (0.0, 0.5), (0.0, 0.3), (-0.002, -0.5)]
    P = []
    for i in range(NT):
        th = 2 * math.pi * i / NT
        col = []
        for z, (_, bulge) in zip(zs, rows):
            r = radius(th, z) + 0.007 + 0.006 * bulge
            col.append((cx + r * math.sin(th), cy - r * math.cos(th), z))
        P.append(col)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    V = [[bm.verts.new(p) for p in col] for col in P]
    for i in range(NT):
        j = (i + 1) % NT
        for k in range(len(zs) - 1):
            bm.faces.new([V[i][k], V[j][k], V[j][k + 1], V[i][k + 1]])
    # the knot: a small flattened bead at the throat's front, and a cloth tuck above and below it
    rf = radius(0.0, 1.528 - DZ) + 0.007
    kn = (cx, cy - rf - 0.010, 1.526 - DZ)
    res = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.0215)
    for v in res["verts"]:
        v.co = Vector((kn[0] + v.co.x * 1.15, kn[1] + v.co.y * 0.85, kn[2] + v.co.z * 0.95))
    # two short ends from the knot down the chest: a slab each, bent over the chest
    ends = [(-0.010, 0.082, 0.040, 0.0), (0.014, 0.112, 0.036, 1.0)]
    for off_x, length, width, lean in ends:
        rowsE = []
        n = 5
        for j in range(n + 1):
            t = j / n
            z = 1.514 - DZ - length * t
            w = width * (0.55 + 0.45 * (1 - t) ** 0.6) * (1.0 if j < n else 0.9)
            xc = cx + off_x + (0.012 * (1 if lean else -1)) * t + 0.004 * math.sin(t * 5 + lean)
            for_side = []
            for sx in (-1, 1):
                x = xc + sx * w / 2
                hit = bvh.ray_cast(Vector((x, cy - 0.30, z)), Vector((0, 1, 0)), 0.5)
                y = (hit[0].y if hit[0] is not None else cy - 0.08) - 0.007 - 0.004 * math.sin(t * math.pi) - 0.004 * t
                for_side.append((x, y, z))
            rowsE.append(for_side)
        outer = [[bm.verts.new(p) for p in row] for row in rowsE]
        inner = [[bm.verts.new((p[0], p[1] + 0.006, p[2])) for p in row] for row in rowsE]
        for j in range(n):
            bm.faces.new([outer[j][0], outer[j][1], outer[j + 1][1], outer[j + 1][0]])
            bm.faces.new([inner[j][1], inner[j][0], inner[j + 1][0], inner[j + 1][1]])
            bm.faces.new([outer[j][1], outer[j][0], inner[j][0], inner[j][1]][::-1] if False else [outer[j][0], outer[j + 1][0], inner[j + 1][0], inner[j][0]])
            bm.faces.new([outer[j + 1][1], outer[j][1], inner[j][1], inner[j + 1][1]])
        bm.faces.new([outer[n][1], outer[n][0], inner[n][0], inner[n][1]])
        bm.faces.new([outer[0][0], outer[0][1], inner[0][1], inner[0][0]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for f in bm.faces:
        for l in f.loops:
            l[uvl].uv = C.tile_uv("scarf", 0.5, 0.5)
    me = bpy.data.meshes.new("Corin_Neckerchief")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    sc = bpy.data.objects.new("Corin_Neckerchief", me)
    bpy.context.scene.collection.objects.link(sc)
    sc.data.materials.append(bpy.data.materials["Corin_Atlas"])
    C.set_weights(sc, lambda i, p: {"neck_01": 1.0} if p.z > 1.52 - DZ else ({"neck_01": 0.7, "spine_03": 0.3} if p.z > 1.50 - DZ else {"neck_01": 0.4, "spine_03": 0.6}))
    sc.parent = arm
    sc.parent_type = "OBJECT"
    md = sc.modifiers.new("Armature", "ARMATURE")
    md.object = arm
    print("NECKERCHIEF", tri_count(sc), "centre", round(cx, 3), round(cy, 3))
    return sc


# ------------------------------------------------------------------ the hair: layered cards of locks, swept back, no cap, no fringe
def hair_cards(arm):
    """Shoulder-length, loose, wavy, parted a little off centre, swept back from the hairline over the crown and behind the ears. Locks are cutout cards
    (the hair PNG: roots opaque, ragged tips) on three layers; a dark scalp underlay sits beneath them so no skin shows through the gaps."""
    for o in list(bpy.data.objects):
        if o.name.startswith("Corin_Hair"):
            bpy.data.objects.remove(o, do_unlink=True)
    head = bpy.data.objects["SuperHero_Male"]
    hv = np.array([(head.matrix_world @ v.co)[:] for v in head.data.vertices])
    band = hv[(hv[:, 2] > 1.64) & (hv[:, 2] < 1.70)]
    cx, cy = (band[:, 0].min() + band[:, 0].max()) / 2, (band[:, 1].min() + band[:, 1].max()) / 2
    rx, ry = (band[:, 0].max() - band[:, 0].min()) / 2, (band[:, 1].max() - band[:, 1].min()) / 2
    zc, rz = 1.69, (hv[:, 2].max() - 1.69) * 1.10
    rng = np.random.default_rng(1225)
    S = VH.S

    hbvh = surface_bvh(["SuperHero_Male"])
    axis = Vector((cx, cy, zc))

    def skull(az, el, off):
        """the point `off` above the head's own surface in the direction (az, el) from its centre, and the outward normal there"""
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))
        hit = hbvh.ray_cast(axis + d * 0.30, -d, 0.40)
        if hit[0] is None:
            p = Vector((cx + (rx + off) * d.x, cy + (ry + off) * d.y, zc + (rz + off) * d.z))
            return p, d
        n = hit[1] if hit[1].dot(d) > 0 else -hit[1]
        return hit[0] + n.normalized() * off, n.normalized()

    def hairline(az):
        return 50.0 - 24.0 * (min(abs(az), 70.0) / 70.0) ** 1.6

    CL = [(1.605, 0.15, 0.135), (1.535, 0.265, 0.175), (1.45, 0.295, 0.195), (1.25, 0.325, 0.225), (1.05, 0.365, 0.255)]

    def cloak_xy(az, z):
        """the cloak's surface (build_corin_vale.py's table) at azimuth az and height z"""
        for (z1, rx1, ry1), (z0, rx0, ry0) in zip(CL, CL[1:]):
            if z0 <= z <= z1:
                t = (z1 - z) / (z1 - z0)
                rxc, ryc = rx1 + (rx0 - rx1) * t, ry1 + (ry0 - ry1) * t
                break
        else:
            rxc, ryc = (CL[0][1], CL[0][2]) if z > CL[0][0] else (CL[-1][1], CL[-1][2])
        th = math.radians(az)
        return Vector((rxc * math.sin(th), -ryc * math.cos(th) + 0.02))

    PART = -6.0
    locks = []
    for i in range(18):                                              # over the top, from the hairline to the nape
        locks.append(("top", -64 + 128 * (i + rng.random() * 0.6) / 18, None))
    for i in range(10):                                              # the sides, back behind the ear
        sg = -1 if i % 2 else 1
        locks.append(("side", sg * (66 + 36 * rng.random()), 26 + 14 * rng.random()))
    for i in range(14):                                              # the upper sides, from over the temple up to the crown, then back
        sg = -1 if i % 2 else 1
        locks.append(("side", sg * (52 + 44 * rng.random()), 44 + 18 * rng.random()))
    for i in range(12):                                              # the back, down over the hood
        locks.append(("back", 120 + 120 * (i + rng.random() * 0.7) / 12, None))
    P, UVS, FACES = [], [], []
    for k, (kind, az0, e0side) in enumerate(locks):
        layer = k % 3
        off = 0.010 + 0.0060 * layer + 0.002 * rng.random()
        width = 0.044 + 0.022 * rng.random()
        ztip = 1.51 - 0.085 * rng.random() ** 0.8 - (0.03 if kind == "back" else 0.0)
        ph = rng.random() * 6.28
        pts, nrm = [], []
        n_sk, n_fall = 5, 4
        for r in range(n_sk + n_fall + 1):
            if r <= n_sk:
                t = r / n_sk
                if kind == "top":
                    e0 = hairline(az0)
                    a = e0 + (180 + 8 - e0) * t
                    el = a if a <= 90 else 180 - a
                    az = az0 + (az0 * 0.55 + 180 - az0) * float(S((a - 80) / 40))
                    az += (-4.0 if az0 < PART else 4.0) * math.sin(math.pi * min(1.0, max(0.0, (a - 20) / 140.0)))
                elif kind == "side":
                    sg = 1 if az0 > 0 else -1
                    e0 = e0side
                    az = az0 + (sg * 176 - az0) * t
                    el = e0 - (e0 + 8) * float(S((abs(az) - 100) / 70))
                else:
                    el0 = 50.0
                    az = az0
                    el = el0 - (el0 + 8) * t
                p, nn = skull(az, el, off)
                if r == 0 and kind == "top":
                    pass
            else:
                t = (r - n_sk) / n_fall
                p0, nn = skull(az, el, off)
                z = p0.z + (ztip - p0.z) * t
                out = Vector((p0.x - cx, p0.y - cy, 0)).normalized()
                spread = 0.006 + (0.075 if kind == 'back' else 0.045) * t ** 1.2
                wob = 0.009 * math.sin(ph + t * 7.5)
                p = Vector((p0.x, p0.y, z)) + out * spread + Vector((-out.y, out.x, 0)) * wob
                if z < 1.62 and abs(az) > 85:                       # it drapes over the cloak's shoulders and the hood, not inside them
                    cxy = cloak_xy(az, z) * 1.05
                    b = float(S((p0.z - z) / 0.10))
                    p.x, p.y = p.x * (1 - b) + cxy.x * b + (-out.y) * wob * 0.5, p.y * (1 - b) + cxy.y * b + out.x * wob * 0.5
                nn = Vector((out.x, out.y, 0.2)).normalized()
            pts.append(p)
            nrm.append(nn)
        rows = []
        for r, (p, nn) in enumerate(zip(pts, nrm)):
            tdir = (pts[min(r + 1, len(pts) - 1)] - pts[max(r - 1, 0)]).normalized()
            w = tdir.cross(nn)
            w = w.normalized() * (width * (1.0 if r < n_sk else 1.0 + 0.45 * (r - n_sk) / n_fall) / 2)
            rows.append((p - w, p + w))
        base = len(P)
        for r, (a_, b_) in enumerate(rows):
            if r <= n_sk:
                v = (0.30 + 0.70 * min(1.0, r / 2.0)) if kind != "back" else 1.0     # a soft, ragged hairline at the front, opaque over the skull
            else:
                v = 0.96 - 0.84 * (r - n_sk) / n_fall
            P += [a_, b_]
            UVS += [(0.04 + 0.92 * 0.0, v), (0.04 + 0.92, v)]
        for r in range(len(rows) - 1):
            i0 = base + 2 * r
            FACES.append((i0, i0 + 1, i0 + 3, i0 + 2))
    # the scalp underlay: a dark skin of the same skull, from a hairline a little behind the cards' roots, so the gaps between locks are hair, not scalp
    NA, NE = 16, 4
    cap_p, cap_f, cap_uv = [], [], []
    for i in range(NA):
        az = 360.0 * i / NA - 180
        e0 = hairline(az) + 6.0 if abs(az) < 90 else 14.0
        for j in range(NE + 1):
            el = e0 + (82 - e0) * j / NE if abs(az) < 150 else (-4.0 + (82 + 4.0) * j / NE)
            cap_p.append(skull(az, el, 0.0065)[0])
            cap_uv.append((0.5, 0.95))
    for i in range(NA):
        k = (i + 1) % NA
        for j in range(NE):
            cap_f.append((i * (NE + 1) + j, k * (NE + 1) + j, k * (NE + 1) + j + 1, i * (NE + 1) + j + 1))
    n0 = len(P)
    P += cap_p
    UVS += cap_uv
    for f in cap_f:                                                  # the underlay's faces look outward (lit from outside, never black)
        q = [P[n0 + x] for x in f]
        nrm_ = (q[1] - q[0]).cross(q[3] - q[0])
        mid = sum(q, Vector()) / 4
        if nrm_.dot(mid - axis) < 0:
            f = f[::-1]
        FACES.append(tuple(n0 + x for x in f))
    me = bpy.data.meshes.new("Corin_Hair")
    me.from_pydata([tuple(p) for p in P], [], FACES)
    me.update()
    lay = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            lay.data[li].uv = UVS[me.loops[li].vertex_index]
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("Corin_Hair", me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(bpy.data.materials["Corin_Hair"])

    def hair_w(i, p):
        t = min(1.0, max(0.0, (1.66 - p.z) / 0.16))
        return {"Head": 1.0 - t, "neck_01": t} if t < 1 else {"neck_01": 1.0}
    C.set_weights(o, hair_w)
    o.parent = arm
    o.parent_type = "OBJECT"
    md = o.modifiers.new("Armature", "ARMATURE")
    md.object = arm
    print("HAIR", tri_count(o), "locks", len(locks))
    return o


# ------------------------------------------------------------------ the check: the chin against the neckerchief in every clip
def chin_check(arm, scarf):
    head = bpy.data.objects["SuperHero_Male"]
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    worst = {}
    chin_idx = None
    hv = np.array([v.co[:] for v in head.data.vertices])
    mw = np.array(head.matrix_world)
    hw = (hv @ mw[:3, :3].T) + mw[:3, 3]
    fr = hw[:, 1] < hw[:, 1].mean() - 0.05                       # the face's side of the head
    chin_z = hw[fr, 2].min() if fr.any() else 1.58
    front = [i for i in range(len(hw)) if fr[i] and hw[i, 2] < chin_z + 0.035]       # the chin and the jaw's front
    chin_idx = front
    arm.animation_data_create()
    for act in list(bpy.data.actions):
        arm.animation_data.action = act
        fr0, fr1 = int(act.frame_range[0]), int(act.frame_range[1])
        md = 9e9
        for fr in range(fr0, fr1 + 1, max(1, (fr1 - fr0) // 12)):
            sc.frame_set(fr)
            dg = bpy.context.evaluated_depsgraph_get()
            se = scarf.evaluated_get(dg)
            sv = [se.matrix_world @ v.co for v in se.data.vertices]
            polys = [list(p.vertices) for p in se.data.polygons]
            bvh = BVHTree.FromPolygons([tuple(v) for v in sv], polys)
            he = head.evaluated_get(dg)
            hm = he.matrix_world
            for i in chin_idx:
                p = hm @ he.data.vertices[i].co
                loc, nrm, idx, dist = bvh.find_nearest(p)
                if loc is not None:
                    # a vertex inside the cloth is on the back of the nearest face
                    md = min(md, dist)
        worst[act.name] = md
    print("CHIN_CLEARANCE_MM", {k: round(v * 1000, 1) for k, v in worst.items()})
    arm.animation_data.action = None
    sc.frame_set(0)
    return worst


# ------------------------------------------------------------------ the hook
def hook(arm):
    for n in ("Eyebrows",):
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    head, eyes = bpy.data.objects["SuperHero_Male"], bpy.data.objects["Eyes"]
    atlas = bpy.data.images["corin_atlas.jpg"]
    if "MI_Superhero_Male" in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials["MI_Superhero_Male"])
    m = C.make_material("MI_Superhero_Male", atlas)
    head.data.materials.clear()
    head.data.materials.append(m)
    eyes.data.materials.clear()
    eyes.data.materials.append(bpy.data.materials["Corin_Atlas"])
    scarf = neckerchief(arm)
    hair_cards(arm)
    for n, t in BUDGET.items():
        if n in bpy.data.objects and n not in ("SuperHero_Male", "Eyes"):
            decimate(bpy.data.objects[n], t)
    chin_check(arm, scarf)
    total = 0
    for o in bpy.data.objects:
        if o.type == "MESH":
            t = tri_count(o)
            total += t
            print("TRIS", o.name, t)
    print("FIGURE_TRIANGLES", total)
    STATE["total"] = total
    # the group weights must have survived the cut: every vertex still has some
    bad = 0
    for o in bpy.data.objects:
        if o.type == "MESH" and o.vertex_groups:
            for v in o.data.vertices:
                if not any(g.weight > 0 for g in v.groups):
                    bad += 1
    print("UNWEIGHTED_VERTICES", bad)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    C.OUT = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    C.TILES = TILES
    C.CLOAK_ARC = (42, 318)
    C.paint_atlas = patched_paint_atlas
    C.paint_cloak = small_cloak
    C.HOOK = hook
    C.main()
    print("VILLAGER_OUT", C.OUT, os.path.getsize(C.OUT), "bytes")


main()
