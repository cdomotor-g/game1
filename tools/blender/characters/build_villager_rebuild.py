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
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
for sub in ("monsters", "living-test", "."):
    sys.path.insert(0, os.path.join(ROOT, "tools", "blender", sub))
sys.path.insert(0, HERE)
import build_barrow_troll_colab as TC  # noqa: E402
import build_corin_vale as C  # noqa: E402
import villager_head as VH  # noqa: E402
import villager_paint as VP  # noqa: E402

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
BUDGET = {"Corin_Belt": 100, "Corin_Boots": 1060, "Corin_Breeches": 540, "Corin_Sleeves": 780,
          "Corin_Waistcoat": 700, "Eyes": 120, "SuperHero_Male": 1560}
BOOT_ISLAND_MIN = 40                              # round 6: the boots' islands under this many triangles are dropped before the cut (see drop_small_islands)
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
    A = np.clip(A, 0, 1)
    STATE["atlas"] = A.copy()
    return A


ORIG_PAINT = VP.paint_atlas


def small_cloak():
    """The cloak's cutout at 256 x 512 (the file is under 1.5 MB): the same painting, boxed down."""
    a = VP.small_cloak()
    STATE["cloak"] = a.copy()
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


# ------------------------------------------------------------------ the hood and the cloak's own table (shared by the cloak, the hood and the hair that drapes over them)
CL_TABLE = [(1.605, 0.15, 0.135), (1.535, 0.265, 0.175), (1.45, 0.295, 0.195), (1.25, 0.325, 0.225), (1.05, 0.365, 0.255), (0.80, 0.415, 0.295), (0.42, 0.48, 0.34)]
HOOD_Z0, HOOD_Z1 = 1.575, 1.330                   # the hood lies on the back from the collar to here
HOOD_HALF = 46.0                                  # degrees either side of the back at the collar (it narrows to a bag's point)


def cl_radius(z):
    for (z1, rx1, ry1), (z0, rx0, ry0) in zip(CL_TABLE, CL_TABLE[1:]):
        if z0 <= z <= z1:
            t = (z1 - z) / (z1 - z0)
            return rx1 + (rx0 - rx1) * t, ry1 + (ry0 - ry1) * t
    return (CL_TABLE[0][1], CL_TABLE[0][2]) if z > CL_TABLE[0][0] else (CL_TABLE[-1][1], CL_TABLE[-1][2])


def hood_narrow(t):
    """the hood's half-width as a fraction of its width at the collar, down its length: a bag that comes to a rounded point"""
    return 1.0 - 0.80 * t ** 1.4


def hood_bulge(th, z):
    """How far the hood stands off the cloak at azimuth th (radians, pi = the back) and height z: a soft bag, thickest in the middle, flush at its edges."""
    t = (HOOD_Z0 - z) / (HOOD_Z0 - HOOD_Z1)
    if t < 0 or t > 1:
        return 0.0
    half = math.radians(HOOD_HALF) * hood_narrow(t)
    s = (th - math.pi) / half
    if abs(s) >= 1:
        return 0.0
    return (0.014 * (1 - t) ** 0.8 + 0.062 * math.sin(math.pi * min(1.0, 0.15 + 0.85 * t))) * (1 - s * s) ** 0.6


# ------------------------------------------------------------------ the cloak, rebuilt: clean front edges, and the hood lying ON the back
def build_cloak(arm, ref):
    """Replaces build_corin_vale.py's cloak. The same grid (u round the back, v up the height) so the painting fits, but the hood is no longer inside the cloak:
    it is a bag of cloth lying on the back below the collar, its own surface standing off the cloak (hood_bulge). The cloak is built at its final density."""
    old = bpy.data.objects.get("Corin_Cloak")
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    TH0, TH1 = math.radians(C.CLOAK_ARC[0]), math.radians(C.CLOAK_ARC[1])
    NC, NR = 30, 15
    ZC, ZH = 1.605, 0.42
    P, UV = [], []
    for i in range(NC + 1):
        s = i / NC
        th = TH0 + (TH1 - TH0) * s
        colP, colU = [], []
        for j in range(NR + 1):
            t = j / NR
            t2 = t ** 0.85                                          # denser near the shoulders, where it bends
            z = ZC + (ZH - ZC) * t2
            rx_, ry_ = cl_radius(z)
            back = max(0.0, -math.cos(th))
            k = 1.0 + 0.10 * back * t2 + 0.02 * math.sin(th * 5 + t2 * 3) + 0.022 * math.sin(th * 9 + 1.3) * t2 ** 1.5       # folds that open toward the hem
            colP.append(Vector((rx_ * k * math.sin(th), -ry_ * k * math.cos(th) + 0.02, z)))
            colU.append((s, 1.0 - t2))
        P.append(colP)
        UV.append(colU)
    cloak = C.mesh_from_grid("Corin_Cloak", P, UV)
    # the hood
    NH, NJ = 12, 7
    HP, HUV = [], []
    for i in range(NH + 1):
        s = i / NH
        col, colu = [], []
        for j in range(NJ + 1):
            t = j / NJ
            z = HOOD_Z0 + (HOOD_Z1 - HOOD_Z0) * t
            half = math.radians(HOOD_HALF) * hood_narrow(t)
            th = math.pi + (s - 0.5) * 2 * half
            rx_, ry_ = cl_radius(z)
            k = 1.0 + 0.10 * max(0.0, -math.cos(th)) * ((1.605 - z) / 1.185) + 0.02 * math.sin(th * 5 + (1.605 - z) * 2.5)
            off = hood_bulge(th, z) + 0.004 * math.sin(s * 11 + t * 4)
            r_ = (rx_ * k, ry_ * k)
            x_ = r_[0] * math.sin(th) + math.sin(th) * off
            y_ = -r_[1] * math.cos(th) + 0.02 - math.cos(th) * off
            col.append(Vector((x_, y_, z)))
            colu.append((0.34 + 0.32 * s, 0.97 - 0.25 * t))
        HP.append(col)
        HUV.append(colu)
    hood = C.mesh_from_grid("Corin_Hood", HP, HUV)
    bpy.ops.object.select_all(action="DESELECT")
    cloak.select_set(True)
    hood.select_set(True)
    bpy.context.view_layer.objects.active = cloak
    bpy.ops.object.join()
    cloak = bpy.context.view_layer.objects.active
    cloak.name = "Corin_Cloak"
    cloak.data.name = "Corin_Cloak"
    cloak.data.materials.append(bpy.data.materials["Corin_Cloak"])
    C.transfer_weights(cloak, ref, smooth=3, pelvis_below=(1.08, 0.88))
    cloak.parent = arm
    cloak.parent_type = "OBJECT"
    md = cloak.modifiers.new("Armature", "ARMATURE")
    md.object = arm
    print("CLOAK", tri_count(cloak), "hood rows", NH, NJ)
    return cloak


# ------------------------------------------------------------------ the hair: layered cards of locks, swept back off the brow, parted off centre, to the shoulders
def hair_cards(arm):
    """Loose, wavy, shoulder-length, dark brown. Locks are cutout cards on three layers; each card takes its own window of the strand texture, curls as it
    falls and narrows to a point, so the outline breaks into locks. The hairline is set by height on the head (a clear forehead): no fringe. A dark scalp
    underlay sits beneath, from a little behind the roots."""
    for o in list(bpy.data.objects):
        if o.name.startswith("Corin_Hair"):
            bpy.data.objects.remove(o, do_unlink=True)
    head = bpy.data.objects["SuperHero_Male"]
    hv = np.array([(head.matrix_world @ v.co)[:] for v in head.data.vertices])
    band = hv[(hv[:, 2] > 1.64) & (hv[:, 2] < 1.70)]
    cx, cy = (band[:, 0].min() + band[:, 0].max()) / 2, (band[:, 1].min() + band[:, 1].max()) / 2
    rx, ry = (band[:, 0].max() - band[:, 0].min()) / 2, (band[:, 1].max() - band[:, 1].min()) / 2
    zc, rz = 1.69, (hv[:, 2].max() - 1.69) * 1.10
    rng = np.random.default_rng(1226)
    S = VH.S
    hbvh = surface_bvh(["SuperHero_Male"])
    axis = Vector((cx, cy, zc))

    def skull(az, el, off):
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))
        hit = hbvh.ray_cast(axis + d * 0.30, -d, 0.40)
        if hit[0] is None:
            p = Vector((cx + (rx + off) * d.x, cy + (ry + off) * d.y, zc + (rz + off) * d.z))
            return p, d
        n = hit[1] if hit[1].dot(d) > 0 else -hit[1]
        return hit[0] + n.normalized() * off, n.normalized()

    def el_for_z(az, z):
        """the elevation at which the skull's surface (azimuth az) is at height z"""
        lo, hi = 0.0, 88.0
        for _ in range(14):
            mid = (lo + hi) / 2
            if skull(az, mid, 0.0)[0].z < z:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    ztop = hv[:, 2].max()
    zh0 = ztop - 0.043                                             # the hairline's height at the middle of the brow: a clear forehead
    def hairline_el(az, jit=0.0):
        return el_for_z(az, zh0 + 0.004 - 0.034 * (min(abs(az), 78.0) / 78.0) ** 1.5 + (0.006 if az < -2 and az > -22 else 0.0) + jit)

    def cloak_xy(az, z):
        rxc, ryc = cl_radius(z)
        th = math.radians(az)
        return Vector((rxc * math.sin(th), -ryc * math.cos(th) + 0.02))

    PART = -6.0
    locks = []
    for i in range(20):                                              # over the top: from the hairline up, over the crown, back to the nape
        locks.append(("top", -78 + 156 * (i + rng.random() * 0.7) / 20, None))
    for i in range(8):                                               # the sides, above the ear and back behind it
        sg = -1 if i % 2 else 1
        locks.append(("side", sg * (66 + 36 * rng.random()), 26 + 14 * rng.random()))
    for i in range(8):                                               # the upper sides, from the temple up to the crown, then back
        sg = -1 if i % 2 else 1
        locks.append(("side", sg * (60 + 36 * rng.random()), 44 + 16 * rng.random()))
    for i in range(12):                                              # the back, down over the hood
        locks.append(("back", 118 + 124 * (i + rng.random() * 0.7) / 12, None))
    P, UVS, FACES = [], [], []
    for k, (kind, az0, e0side) in enumerate(locks):
        layer = k % 3
        off = 0.010 + 0.0055 * layer + 0.002 * rng.random()
        width = 0.048 + 0.044 * rng.random() ** 1.3
        ztip = 1.510 - 0.110 * rng.random() ** 0.85 - (0.01 if kind == "back" else 0.0)
        ph = az0 * 0.07 + rng.random() * 1.0                         # neighbouring locks wave together, so they flow side by side and do not cross
        wave_a = math.radians(1.2 + 1.6 * rng.random())                # the waviness on the head
        curl = (0.012 + 0.010 * rng.random()) * (1 if math.sin(az0 * 0.045) > 0 else -1)
        pts, nrm, tpar = [], [], []
        n_sk, n_fall = 7, 5
        for r in range(n_sk + n_fall + 1):
            if r <= n_sk:
                t = r / n_sk
                if kind == "top":
                    e0 = hairline_el(az0, (rng.random() - 0.5) * 0.014)
                    a = e0 + (180 + 8 - e0) * t
                    el = a if a <= 90 else 180 - a
                    az = az0 + (az0 * 0.55 + 180 - az0) * float(S((a - 80) / 40))
                    az += (-5.0 if az0 < PART else 5.0) * math.sin(math.pi * min(1.0, max(0.0, (a - 20) / 140.0)))        # parted: the two sides sweep apart
                    az += math.degrees(wave_a) * math.sin(ph + t * 8.5) * (0.4 + t)
                elif kind == "side":
                    sg = 1 if az0 > 0 else -1
                    az = az0 + (sg * 176 - az0) * t
                    el = e0side * (1 - float(S(t * 1.1))) - 8.0 * t                          # sweeps back AND down behind the ear, a diagonal, not a ring
                    el += math.degrees(wave_a) * 0.6 * math.sin(ph + t * 7.0)
                else:
                    az = az0 + math.degrees(wave_a) * 0.8 * math.sin(ph + t * 6.0)
                    el = 50.0 - 58.0 * t
                p, nn = skull(az, el, off * min(1.0, 0.30 + 0.70 * r / 2.0))          # the roots hug the skull and lift as they go: a soft hairline, no wall
            else:
                t = (r - n_sk) / n_fall
                p0, nn = skull(az, el, off)
                z = p0.z + (ztip - p0.z) * t
                out = Vector((p0.x - cx, p0.y - cy, 0)).normalized()
                spread = 0.006 + (0.030 if kind == "back" else 0.036) * t ** 1.2
                wob = curl * math.sin(ph + t * 9.0) + 0.006 * math.sin(ph * 2 + t * 17)
                p = Vector((p0.x, p0.y, z)) + out * spread + Vector((-out.y, out.x, 0)) * wob
                if z < 1.63 and abs(az) > 80:                                  # it drapes over the cloak's shoulders and the hood, not inside them
                    th = math.radians(az if az > 0 else az + 360)
                    cxy = cloak_xy(az, z) * 1.04
                    hb = hood_bulge(th % (2 * math.pi), z) + 0.010
                    cxy = Vector((cxy.x + math.sin(th) * hb, cxy.y - math.cos(th) * hb))
                    b = float(S((p0.z - z) / 0.10))
                    p.x, p.y = p.x * (1 - b) + cxy.x * b + (-out.y) * wob * 0.5, p.y * (1 - b) + cxy.y * b + out.x * wob * 0.5
                nn = Vector((out.x, out.y, 0.2)).normalized()
            pts.append(p)
            nrm.append(nn)
            tpar.append(r / (n_sk + n_fall))
        rows = []
        for r, (p, nn) in enumerate(zip(pts, nrm)):
            tdir = (pts[min(r + 1, len(pts) - 1)] - pts[max(r - 1, 0)]).normalized()
            w = tdir.cross(nn)
            fall_t = max(0.0, (r - n_sk) / n_fall)
            taper = ((0.70 + 0.30 * min(1.0, r / 2.0)) * (1 - 0.42 * float(S((r / n_sk - 0.5) / 0.5)) * (kind == "top"))) if r <= n_sk else (1.0 + 0.18 * fall_t - 0.62 * fall_t ** 1.6)       # narrow roots, wider mid-lock, a point at the tip
            w = w.normalized() * (width * taper / 2)
            rows.append((p - w, p + w))
        base = len(P)
        wu = 0.38 + 0.42 * rng.random()
        u0 = (0.02 + (0.96 - wu) * rng.random())
        flip = rng.random() < 0.5
        ua, ub = (u0 + wu, u0) if flip else (u0, u0 + wu)
        for r, (a_, b_) in enumerate(rows):
            if r <= n_sk:
                v = (0.40 + 0.60 * min(1.0, r / 2.0)) if kind != "back" else 1.0
            else:
                v = 0.97 - 0.85 * (r - n_sk) / n_fall
            P += [a_, b_]
            UVS += [(ua, v), (ub, v)]
        for r in range(len(rows) - 1):
            i0 = base + 2 * r
            FACES.append((i0, i0 + 1, i0 + 3, i0 + 2))
    NA, NE = 16, 4
    cap_p, cap_f, cap_uv = [], [], []
    for i in range(NA):
        az = 360.0 * i / NA - 180
        e0 = hairline_el(az) + 9.0 if abs(az) < 90 else 14.0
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
    for f in cap_f:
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
    fr = [(i, q) for i, q in enumerate(P) if q.y < cy - 0.05 and q.z < zh0 - 0.01]
    print("HAIR", tri_count(o), "locks", len(locks), "hairline z", round(zh0, 3), "front verts below hairline:", len(fr), [(i, tuple(round(c, 3) for c in q)) for i, q in fr[:6]],
          "cards end at", n0, "hairline el az0", round(hairline_el(0), 1), "az60", round(hairline_el(60), 1), "az-60", round(hairline_el(-60), 1))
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


# ------------------------------------------------------------------ the satchel: a rounded bag that sags, and a flap that drapes over it
def rebuild_satchel(ref):
    """build_corin_vale.py's satchel is two bevelled boxes, a strap and two letters. The two boxes are replaced here by a rounded, sagging bag and a flap
    that curves over its top and down its outer face; the strap and the letters stay as they were."""
    o = bpy.data.objects["Corin_Satchel"]
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    seen, isl = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        st, comp = [f], []
        seen.add(f.index)
        while st:
            c = st.pop()
            comp.append(c)
            for e in c.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        st.append(g)
        isl.append(comp)
    isl.sort(key=lambda c: -sum(len(f.verts) - 2 for f in c))
    bmesh.ops.delete(bm, geom=[f for c in isl[:2] for f in c], context="FACES")
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    SB = Vector((-0.255, -0.14, 0.98))
    R = Matrix.Translation(SB) @ Matrix.Rotation(math.radians(-14), 4, "Z")
    uvl = bm.loops.layers.uv.verify()

    def uv_of(p):
        return C.tile_uv("satchel", 0.5 + (p.y - SB.y) * 1.2, 0.5 + (p.z - SB.z) * 1.6)
    # the bag: a superellipsoid (a soft box), thicker toward the bottom where the letters and the day's bread sag it
    NU, NV = 10, 7
    HX, HY, HZ = 0.0425, 0.118, 0.098
    rows = []
    for j in range(NV + 1):
        th = math.pi * j / NV                                   # 0 top .. pi bottom
        row = []
        for i in range(NU):
            ph = 2 * math.pi * i / NU
            cz, rr = math.cos(th), math.sin(th)
            cx_, cy_ = rr * math.cos(ph), rr * math.sin(ph)
            e = 0.55
            sx = math.copysign(abs(cx_) ** e, cx_)
            sy = math.copysign(abs(cy_) ** e, cy_)
            sz = math.copysign(abs(cz) ** e, cz)
            sag = 1.0 + 0.42 * max(0.0, -sz) + 0.10 * (1 - abs(sy))               # thicker below, a little belly
            p = Vector((sx * HX * sag, sy * HY * (1 + 0.06 * max(0.0, -sz)), sz * HZ - 0.008 * max(0.0, -sz)))
            row.append(R @ p)
        rows.append(row)
    vs = [[bm.verts.new(p) for p in row] for row in rows]
    for j in range(NV):
        for i in range(NU):
            a, b = vs[j][i], vs[j][(i + 1) % NU]
            c, d = vs[j + 1][(i + 1) % NU], vs[j + 1][i]
            if j == 0:
                if a is not b:
                    bm.faces.new([a, b, c, d]) if len({a, b, c, d}) == 4 else None
            else:
                bm.faces.new([a, b, c, d])
    # the flap: from the back of the top, over it, down the outer face (the -x side) to a little below the middle
    prof = [(0.020, 0.096), (-0.010, 0.108), (-0.048, 0.094), (-0.062, 0.050), (-0.066, 0.000), (-0.067, -0.040), (-0.066, -0.062)]
    fv = []
    NW = 5
    for (px_, pz_) in prof:
        row = []
        for k in range(NW + 1):
            yy = (-0.5 + k / NW) * 0.236
            edge = 1.0 - 0.10 * (abs(yy) / 0.118) ** 2                       # the flap's corners round away
            row.append(bm.verts.new(R @ Vector((px_ * edge, yy, pz_ - 0.006 * (abs(yy) / 0.118) ** 2 * (pz_ < 0.0)))))
        fv.append(row)
    for j in range(len(prof) - 1):
        for k in range(NW):
            bm.faces.new([fv[j][k], fv[j][k + 1], fv[j + 1][k + 1], fv[j + 1][k]])
    for f in bm.faces:
        for l in f.loops:
            if all(abs(l[uvl].uv[i]) < 1e-9 for i in (0, 1)):
                l[uvl].uv = uv_of(l.vert.co)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    for p in o.data.polygons:
        p.use_smooth = True
    C.transfer_weights(o, ref, smooth=1)
    print("SATCHEL", tri_count(o))


# ------------------------------------------------------------------ cutting the ranger's meshes down without tearing them
def drop_small_islands(o, min_tris):
    """The ranger's boots are 1,192 separate islands (eyelets, lace tips, stitches). Cutting that to a budget shreds the small ones into loose shards, so the
    islands under `min_tris` triangles are dropped first; the lacing is painted on the boot tile instead."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    seen, kill = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        st, comp = [f], []
        seen.add(f.index)
        while st:
            c = st.pop()
            comp.append(c)
            for e in c.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        st.append(g)
        if sum(len(c.verts) - 2 for c in comp) < min_tris:
            kill += comp
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    bm.to_mesh(o.data)
    bm.free()
    print("ISLANDS dropped from", o.name, len(kill), "faces; left", tri_count(o))


def decimate_free(o, target):
    """The collapse cut with no UV delimit (the UVs are laid again afterwards from position, as build_corin_vale.py laid them)."""
    n = tri_count(o)
    if n <= target:
        return
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    md = o.modifiers.new("Dec", "DECIMATE")
    md.decimate_type = "COLLAPSE"
    md.ratio = target / n
    md.use_collapse_triangulate = True
    bpy.ops.object.modifier_move_to_index(modifier=md.name, index=0)
    bpy.ops.object.modifier_apply(modifier=md.name)
    for p in o.data.polygons:
        p.use_smooth = True
    print("DECIMATE", o.name, n, "->", tri_count(o))


def reuv(o, kind):
    """Lay an object's UVs again, from position, exactly as build_corin_vale.py main() did before the cut."""
    if kind == "waistcoat":
        def fn(f):
            front = f.normal.y < 0
            return "vest", [((0.25 if front else 0.75) + l.vert.co.x * 0.9, (l.vert.co.z - 0.909) / (1.60 - 0.909) * 0.9 + 0.05) for l in f.loops]
        C.set_uvs(o, fn)
    elif kind == "breeches":
        C.set_uvs(o, lambda f: ("breeches", [(0.5 + l.vert.co.x * 1.4, (l.vert.co.z - 0.423) / 0.628 * 0.9 + 0.05) for l in f.loops]))
    elif kind == "belt":
        C.set_uvs(o, lambda f: ("belt", [(0.5 + l.vert.co.x * 1.2, 0.5 + (l.vert.co.z - 1.21) * 9.0) for l in f.loops]))
    elif kind == "boots":
        def fn(f):
            c = f.calc_center_median()
            wrap = c.z > 0.32
            front = f.normal.y < 0
            out = []
            for l in f.loops:
                p = l.vert.co
                a = (0.25 if front else 0.75) + p.x * 1.2
                b = ((p.z - 0.30) / 0.28 * 0.9 + 0.05) if wrap else (p.z / 0.32 * 0.9 + 0.05)
                out.append((a, b))
            return ("wrap" if wrap else "boot"), out
        C.set_uvs(o, fn)
    elif kind == "sleeves":
        skin_uv = STATE["skin_uv"]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        uvl = bm.loops.layers.uv.active
        for f in bm.faces:
            for l in f.loops:
                if f.material_index == 0:
                    p = l.vert.co
                    l[uvl].uv = C.tile_uv("linen", 0.75 + (p.y - 0.07) * 1.4, 0.55 + (abs(p.x) - 0.2) * 1.1)
                else:
                    l[uvl].uv = skin_uv
        bm.to_mesh(o.data)
        bm.free()


UV_KIND = {"Corin_Waistcoat": "waistcoat", "Corin_Breeches": "breeches", "Corin_Belt": "belt", "Corin_Boots": "boots", "Corin_Sleeves": "sleeves"}


# ------------------------------------------------------------------ ambient occlusion, baked into the atlas and the cloak
def eval_world(o):
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    mw = e.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles] if me.loop_triangles else []
    me.calc_loop_triangles()
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    nrm = [(mw.to_3x3() @ v.normal).normalized() for v in me.vertices]
    e.to_mesh_clear()
    return verts, tris, nrm


def vertex_ao(objs, occluders, rays=48, dist=0.13, seed=5):
    """Per-vertex ambient occlusion (1 = open, 0 = shut) of each object in the posed scene: cosine-weighted rays from just above the surface, the normal turned to face
    away from the body's axis for thin cloth, hits counted within `dist` metres of any occluder."""
    verts, polys = [], []
    for n in occluders:
        v, t, _ = eval_world(bpy.data.objects[n])
        base = len(verts)
        verts += v
        polys += [tuple(base + i for i in tr) for tr in t]
    bvh = BVHTree.FromPolygons([tuple(v) for v in verts], polys)
    r = np.random.default_rng(seed)
    u1, u2 = r.random(rays), r.random(rays)
    loc = np.stack([np.sqrt(u1) * np.cos(2 * math.pi * u2), np.sqrt(u1) * np.sin(2 * math.pi * u2), np.sqrt(1 - u1)], 1)
    out = {}
    for name in objs:
        o = bpy.data.objects[name]
        v, t, nrm = eval_world(o)
        ao = []
        for p, n in zip(v, nrm):
            if name in ("Corin_Cloak", "Corin_Hair") and (n.x * p.x + n.y * (p.y - 0.02)) < 0:
                n = -n                                          # thin cloth: the side that faces away from the body
            up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
            tx = n.cross(up).normalized()
            ty = n.cross(tx)
            hit = 0.0
            for lx, ly, lz in loc:
                d = tx * lx + ty * ly + n * lz
                h = bvh.ray_cast(p + n * 0.004, d, dist)
                if h[0] is not None:
                    hit += 1.0 - (h[3] / dist) ** 0.5 * 0.35          # near hits shut the light more than far ones
            ao.append(1.0 - hit / rays)
        out[name] = (ao, [tuple(x.vertices) for x in o.data.polygons], o)
        print("AO", name, round(float(np.mean(ao)), 3))
    return out


def raster_ao(res, o, ao, size, skip_faces=None, uv_box=None):
    """Rasterise vertex AO into an array (size[1] x size[0], row 0 = v 0) through the object's UVs; texels shared by two faces take their mean."""
    me = o.data
    uvl = me.uv_layers.active.data
    acc = np.zeros(size[::-1], np.float32)
    cnt = np.zeros(size[::-1], np.float32)
    W, H = size
    for p in me.polygons:
        if skip_faces and skip_faces(p):
            continue
        idx = list(p.loop_indices)
        for k in range(1, len(idx) - 1):
            ls = (idx[0], idx[k], idx[k + 1])
            uv = np.array([uvl[l].uv[:] for l in ls], np.float32) * [W, H]
            a = np.array([ao[me.loops[l].vertex_index] for l in ls], np.float32)
            area = (uv[1, 0] - uv[0, 0]) * (uv[2, 1] - uv[0, 1]) - (uv[2, 0] - uv[0, 0]) * (uv[1, 1] - uv[0, 1])
            if abs(area) < 1.5:
                continue
            x0, x1 = int(max(0, math.floor(uv[:, 0].min()))), int(min(W - 1, math.ceil(uv[:, 0].max())))
            y0, y1 = int(max(0, math.floor(uv[:, 1].min()))), int(min(H - 1, math.ceil(uv[:, 1].max())))
            if x1 < x0 or y1 < y0:
                continue
            gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            px_, py_ = gx + 0.5, gy + 0.5
            w0 = ((uv[1, 0] - px_) * (uv[2, 1] - py_) - (uv[2, 0] - px_) * (uv[1, 1] - py_)) / area
            w1 = ((uv[2, 0] - px_) * (uv[0, 1] - py_) - (uv[0, 0] - px_) * (uv[2, 1] - py_)) / area
            w2 = 1 - w0 - w1
            m = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
            val = w0 * a[0] + w1 * a[1] + w2 * a[2]
            acc[y0:y1 + 1, x0:x1 + 1][m] += val[m]
            cnt[y0:y1 + 1, x0:x1 + 1][m] += 1
    return acc, cnt


def apply_ao(arm):
    """Bake the occlusion of the posed figure into the atlas (not the face's square) and the cloak, and write both files again."""
    sc = bpy.context.scene
    arm.animation_data_create()
    arm.animation_data.action = bpy.data.actions["Idle_Loop"]
    sc.frame_set(8)
    bpy.context.view_layer.update()
    names = [o.name for o in bpy.data.objects if o.type == "MESH" and o.name != "Eyes"]
    on_atlas = ["Corin_Waistcoat", "Corin_Sleeves", "Corin_Breeches", "Corin_Boots", "Corin_Belt", "Corin_Satchel"]
    res = vertex_ao(on_atlas + ["Corin_Cloak"], [n for n in names if n not in ("staff",)])
    # the atlas
    A = STATE["atlas"].copy()
    acc = np.zeros((C.ATLAS, C.ATLAS), np.float32)
    cnt = np.zeros((C.ATLAS, C.ATLAS), np.float32)
    for n in on_atlas:
        ao, _, o = res[n]
        skip = (lambda p: p.material_index != 0) if n == "Corin_Sleeves" else None
        a_, c_ = raster_ao(res, o, ao, (C.ATLAS, C.ATLAS), skip)
        acc += a_
        cnt += c_
    occ = np.where(cnt > 0, acc / np.maximum(cnt, 1), 1.0)
    occ = np.minimum(occ + 0.0, 1.0)
    fx0, fy0, fx1, fy1 = [int(v * C.ATLAS) for v in FACE]
    occ[fy0:fy1, fx0:fx1] = 1.0
    # grow it a few texels into the empty margin so a seam never shows a pale rim, and soften it
    for _ in range(3):
        grown = occ.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(occ, (dy, dx), (0, 1))
            shc = np.roll(cnt, (dy, dx), (0, 1))
            grown = np.where((cnt == 0) & (shc > 0), np.minimum(grown, sh), grown)
        occ = grown
        cnt = np.where((cnt == 0) & (occ < 1.0), 1, cnt)
    k = 0.55
    A *= (1.0 - k * (1.0 - occ))[:, :, None]
    STATE["atlas_ao"] = A
    # the cloak
    cao, cc = None, None
    ao, _, o = res["Corin_Cloak"]
    cw, ch = STATE["cloak"].shape[1], STATE["cloak"].shape[0]
    a_, c_ = raster_ao(res, o, ao, (cw, ch))
    occ_c = np.where(c_ > 0, a_ / np.maximum(c_, 1), 1.0)
    for _ in range(3):
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(occ_c, (dy, dx), (0, 1))
            shc = np.roll(c_, (dy, dx), (0, 1))
            occ_c = np.where((c_ == 0) & (shc > 0), np.minimum(occ_c, sh), occ_c)
            c_ = np.where((c_ == 0) & (shc > 0), 1, c_)
    cl = STATE["cloak"].copy()
    cl[:, :, :3] *= (1.0 - 0.60 * (1.0 - occ_c))[:, :, None]
    STATE["cloak_ao"] = cl
    arm.animation_data.action = None
    sc.frame_set(0)
    # write both files again over the first ones and reload the images the materials use
    ap = os.path.join(C.TMP, "corin_atlas.jpg")
    cp = os.path.join(C.TMP, "corin_cloak.png")
    C.save_image("ao_atlas_tmp", np.clip(A, 0, 1), ap, "JPEG")
    C.save_image("ao_cloak_tmp", np.clip(cl, 0, 1), cp, "PNG")
    for nm in ("corin_atlas.jpg", "corin_cloak.png"):
        bpy.data.images[nm].reload()
    for im in list(bpy.data.images):
        if im.name.endswith(".001") or im.name.endswith(".002"):
            bpy.data.images.remove(im)
    print("AO_BAKED atlas", round(float((1 - occ).mean()), 3), "cloak", round(float((1 - occ_c).mean()), 3))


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
    # the weights' reference: the bodice, sleeves and breeches as they were, before the cut (build_corin_vale.py made one and threw it away)
    refs = []
    for n in ("Corin_Waistcoat", "Corin_Sleeves", "Corin_Breeches"):
        c = bpy.data.objects[n].copy()
        c.data = bpy.data.objects[n].data.copy()
        bpy.context.scene.collection.objects.link(c)
        refs.append(c)
    bpy.ops.object.select_all(action="DESELECT")
    for c in refs:
        c.select_set(True)
    bpy.context.view_layer.objects.active = refs[0]
    bpy.ops.object.join()
    ref = bpy.context.view_layer.objects.active
    ref.name = "ref_body6"
    sl = bpy.data.objects["Corin_Sleeves"]
    skin_uv = None
    uvl = sl.data.uv_layers.active.data
    for p in sl.data.polygons:
        if p.material_index == 1:
            skin_uv = tuple(uvl[p.loop_indices[0]].uv)
            break
    STATE["skin_uv"] = skin_uv
    scarf = neckerchief(arm)
    build_cloak(arm, ref)
    hair_cards(arm)
    rebuild_satchel(ref)
    bpy.data.objects.remove(ref, do_unlink=True)
    drop_small_islands(bpy.data.objects["Corin_Boots"], BOOT_ISLAND_MIN)
    for n, t in BUDGET.items():
        if n in bpy.data.objects and n not in ("SuperHero_Male", "Eyes", "Corin_Cloak"):
            decimate_free(bpy.data.objects[n], t)
            if n in UV_KIND:
                reuv(bpy.data.objects[n], UV_KIND[n])
    apply_ao(arm)
    chin_check(arm, scarf)
    total = 0
    for o in bpy.data.objects:
        if o.type == "MESH":
            t = tri_count(o)
            total += t
            print("TRIS", o.name, t)
    print("FIGURE_TRIANGLES", total)
    STATE["total"] = total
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
    VH.FACE6 = True
    C.paint_atlas = patched_paint_atlas
    C.paint_cloak = small_cloak
    C.paint_hair = VP.paint_hair
    C.HOOK = hook
    C.main()
    print("VILLAGER_OUT", C.OUT, os.path.getsize(C.OUT), "bytes")


main()
