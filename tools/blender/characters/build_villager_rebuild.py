"""The villager (Corin Vale) rebuilt on the clean ranger-man body, round 7 (25 Dec 2026). STAGED ONLY.

    blender --background --python tools/blender/characters/build_villager_rebuild.py -- [--out PATH]

Output: tools/blender/characters/staged/living-test-villager-colab.glb (Corin's live corin-vale.glb, data/ and docs/world/ are not touched).

What this is: build_corin_vale.py's own build (the clean CC0 ranger-man body, its 65-bone skeleton and seven clips, dressed in the sheet's
clothes: cloak, shirt, waistcoat, breeches, wraps, boots, satchel, staff) run in the same Blender session, with
  * a face of its own (villager_face.py): the pack's own head, shaped a little older, painted on a 1024 px picture, brown eyes, brows laid on the skin;
  * hair of about sixty solid locks (villager_hair.py), parted, swept back, loose to the neck, with its own 256 px picture;
  * a neckerchief wound round the neck and knotted, low enough that the chin never meets it;
  * a cloak that lies on the shoulders, and a hood, down, as a soft cowl of its own;
  * the other clothes cut down (BUDGET). The figure is about 22,600 triangles, most of it hair; the people in the game are 18,800 to 32,600.
build_corin_vale.py is only given three hooks (CLOAK_ARC, HOOK, and a main guard); corin-vale.glb comes out of it byte for byte as before.

Licence: ranger-man and its clips are CC0 (Quaternius); the face, hair and hood are this repository's, on a Quaternius CC0 head.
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
import build_corin_vale as C  # noqa: E402
import villager_cloak as VK  # noqa: E402
import villager_face as VF  # noqa: E402
import villager_hair as VR  # noqa: E402
import villager_head as VH  # noqa: E402
import villager_paint as VP  # noqa: E402

OUT = os.path.join(HERE, "staged", "living-test-villager-colab.glb")
TMP = os.path.join(os.environ.get("TEMP", "."), "villager-rebuild")
os.makedirs(TMP, exist_ok=True)
SHIFT = VH.SHIFT                                  # ranger frame -> round 4's frame (the face's numbers are in that frame)

# the atlas: the hood takes the bottom-left 512 px square; the clothes tiles are re-laid in the rest (u0, v0, u1, v1; v up)
TILES = {
    "linen": (0.0, 0.75, 0.5, 1.0), "vest": (0.5, 0.75, 1.0, 1.0),
    "breeches": (0.0, 0.5, 0.5, 0.75), "wrap": (0.5, 0.5, 1.0, 0.75),
    "boot": (0.5, 0.3125, 1.0, 0.5), "satchel": (0.5, 0.1875, 1.0, 0.3125),
    "scarf": (0.5, 0.0, 0.625, 0.1875), "staff": (0.625, 0.0, 0.75, 0.1875), "belt": (0.75, 0.0, 0.875, 0.1875), "paper": (0.875, 0.0, 1.0, 0.1875),
}
BUDGET = {"Corin_Belt": 100, "Corin_Boots": 1060, "Corin_Breeches": 540, "Corin_Sleeves": 780,
          "Corin_Waistcoat": 700, "Eyes": 300, "Eyebrows": 420}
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


# ------------------------------------------------------------------ the painting
def patched_paint_atlas():
    """Runs where Corin's atlas is painted (the ranger's meshes are in the scene): the face goes on a square of its own (villager_face.py), so its quarter of the
    atlas is free."""
    o = bpy.data.objects
    STATE["face"] = VF.make(o["SuperHero_Male"], o["Eyes"], o["Eyebrows"], TMP)
    A = np.clip(ORIG_PAINT(), 0, 1)
    A[C.ATLAS // 2:] *= 1.04                                                  # in the game's light he stood a shade darker than the people beside him
    A[:C.ATLAS // 2, C.ATLAS // 2:] *= 1.12
    A = np.clip(A, 0, 1)
    A[:C.ATLAS // 2, :C.ATLAS // 2] = VP.paint_hood(C.ATLAS // 2)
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
    """Round 7: a folded kerchief wound round the neck itself, over the collar's torn edge: a soft roll that dips to a knot at the throat, and two pointed tails.
    It rides the neck bone and dips low enough at the front that the chin (even bowed) never reaches it."""
    for o in list(bpy.data.objects):
        if o.name.startswith("Corin_Neckerchief"):
            bpy.data.objects.remove(o, do_unlink=True)
    neck = surface_bvh(["SuperHero_Male"])
    bvh = surface_bvh(["Corin_Waistcoat", "SuperHero_Male", "Corin_Sleeves"])
    cy = 0.012

    def r_neck(th, z):
        h = neck.ray_cast(Vector((0.30 * math.sin(th), cy - 0.30 * math.cos(th), z)), Vector((-math.sin(th), math.cos(th), 0)), 0.30)
        return 0.30 - h[3] if h[0] is not None else 0.06
    for nm in ("Corin_Waistcoat", "Corin_Sleeves"):                          # the torn rim of the shirt's collar, all under the kerchief now
        o = bpy.data.objects[nm]
        b2 = bmesh.new()
        b2.from_mesh(o.data)
        M = o.matrix_world
        kill = [f for f in b2.faces if all((lambda q: q.z > 1.500 and math.hypot(q.x, q.y - cy) < 0.112)(M @ v.co) for v in f.verts)]
        if nm == "Corin_Sleeves":                                               # and the shirt's shoulders, which came through the cloak now that it lies on them
            kill = [f for f in b2.faces if all((lambda q: q.z > 1.455 and abs(q.x) < 0.255)(M @ v.co) for v in f.verts)]
        print("COLLAR", nm, len(kill))
        bmesh.ops.delete(b2, geom=kill, context="FACES")
        if nm == "Corin_Waistcoat":                                             # its shoulder tips stood through the cloak
            Mi = M.inverted()
            for v in b2.verts:
                q = M @ v.co
                if abs(q.x) > 0.17 and q.z > 1.515:
                    q.z = 1.515
                    v.co = Mi @ q
        b2.to_mesh(o.data)
        b2.free()
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")

    def grid(P, uv, close=False, tile="scarf"):
        V = [[bm.verts.new(p) for p in col] for col in P]
        for i in range(len(P) - (0 if close else 1)):
            j = (i + 1) % len(P)
            for k in range(len(P[0]) - 1):
                f = bm.faces.new([V[i][k], V[j][k], V[j][k + 1], V[i][k + 1]])
                for l, (ii, kk) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))):
                    l[uvl].uv = C.tile_uv(tile, *uv(ii / len(P), kk / (len(P[0]) - 1)))
    NT = 32
    prof = [(0.001, 0.009), (0.007, 0.015), (0.014, 0.012), (0.017, 0.005), (0.012, 0.000), (0.019, -0.005), (0.021, -0.013), (0.015, -0.021), (0.004, -0.022)]     # round 8: a thin cloth, two narrow folds
    P = []
    for i in range(NT):
        th = 2 * math.pi * i / NT
        fr = max(0.0, math.cos(th))
        zc = 1.566 - 0.049 * fr ** 1.6
        r0 = min(0.085, r_neck(th, zc + 0.012))
        col = []
        for q, (dr, dz) in enumerate(prof):
            t = q / (len(prof) - 1)
            r = r0 + 0.004 + dr * (1 + 0.16 * math.sin(th * 7 + q)) + 0.006 * t + 0.014 * fr * t
            z = zc + dz * (1 - 0.18 * fr) + 0.0028 * math.sin(th * 5 + q * 0.9)
            col.append(Vector((r * math.sin(th), cy - r * math.cos(th), z)))
        P.append(col)
    grid(P, lambda u, v: ((u * 3) % 1.0 if False else 0.03 + 0.94 * abs(((u * 2) % 2) - 1), 0.55 + 0.40 * (1 - v)), close=True)
    # round 8: the shirt's open collar under it, cream linen lying on the chest, so the dark body beneath never shows between the kerchief and the hood
    P, na, nr = [], 24, 5
    for i in range(na + 1):
        th = math.radians(-125 + 250 * i / na)
        cap = 1.552 - 0.045 * max(0.0, math.cos(th)) ** 1.2                    # just under the kerchief
        r0 = min(0.085, r_neck(th, cap)) + 0.001
        col = [Vector((0.015 * math.sin(th), cy - 0.015 * math.cos(th), cap + 0.006))]    # closes the hole at the foot of the neck, behind the knot
        for k in range(nr + 1):
            r = r0 + 0.085 * k / nr
            x, y = r * math.sin(th), cy - r * math.cos(th)
            h = bvh.ray_cast(Vector((x, y, cap + 0.004)), Vector((0, 0, -1)), 0.3)
            z = h[0].z if h[0] is not None else 1.40
            col.append(Vector((x, y, min(cap, z + 0.007) + 0.002 * math.sin(th * 9 + k))))
        P.append(col)
    grid(P, lambda u, v: (0.62 + 0.26 * u, 0.55 + 0.35 * v), tile="linen")
    # the knot
    r = min(0.085, r_neck(0.0, 1.535)) + 0.026
    kn = Vector((0.0, cy - r, 1.506))
    res = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=0.0125)
    for v in res["verts"]:
        c = v.co
        pinch = 1 - 0.16 * math.cos(c.z / 0.0125 * 3.0)
        v.co = kn + Vector((c.x * 1.02 * pinch, c.y * 0.80, c.z * 1.05))
    for f in {f for v in res["verts"] for f in v.link_faces}:
        for l in f.loops:
            q = l.vert.co - kn
            l[uvl].uv = C.tile_uv("scarf", 0.5 + q.x * 9, 0.30 + q.z * 6)
    # two tails: cloth gathered in the knot, fanning out to a point, one longer
    for sg, length, width, lean in ((-1, 0.088, 0.046, 0.036), (1, 0.124, 0.048, 0.022)):
        rows = []
        n, m = 7, 4
        for j in range(n + 1):
            t = j / n
            z = kn.z - 0.006 - length * t
            w = width * (0.26 + 0.74 * math.sin(min(1.0, t / 0.62) * math.pi / 2)) * (1.0 if t < 0.62 else max(0.04, 1 - (t - 0.62) / 0.38))
            xc = sg * (0.006 + lean * t) + 0.003 * math.sin(t * 6 + sg)
            row = []
            for k in range(m + 1):
                s = k / m - 0.5
                x = xc + s * w
                hit = bvh.ray_cast(Vector((x, -0.40, z)), Vector((0, 1, 0)), 0.6)
                y = (hit[0].y if hit[0] is not None else kn.y + 0.01) - 0.010 - 0.006 * math.cos(s * 9 + sg) * (1 - 0.4 * t)
                y = y + (kn.y - y) * max(0.0, 1 - t * 4)
                row.append(Vector((x, y, z + 0.010 * abs(s) * t)))
            rows.append(row)
        back = [[p + Vector((0, 0.0045, 0)) for p in row] for row in rows]
        grid(rows, lambda u, v: (0.2 + 0.6 * v, 0.95 - 0.9 * u))
        grid(back, lambda u, v: (0.2 + 0.6 * v, 0.95 - 0.9 * u))
        for k in (0, m):                                                    # the edges, so the cloth has a thickness
            grid([[a[k], b_[k]] for a, b_ in zip(rows, back)], lambda u, v: (0.2, 0.95 - 0.9 * u))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("Corin_Neckerchief")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    sc = bpy.data.objects.new("Corin_Neckerchief", me)
    bpy.context.scene.collection.objects.link(sc)
    sc.data.materials.append(bpy.data.materials["Corin_Atlas"])

    def w(i, p):
        t = min(1.0, max(0.0, (1.535 - p.z) / 0.05))
        return {"neck_01": 0.75 * (1 - t) + 0.05, "spine_03": 0.20 + 0.75 * t}
    C.set_weights(sc, w)
    sc.parent = arm
    sc.parent_type = "OBJECT"
    md = sc.modifiers.new("Armature", "ARMATURE")
    md.object = arm
    print("NECKERCHIEF", tri_count(sc))
    return sc


# ------------------------------------------------------------------ the hood and the cloak's own table (shared by the cloak, the hood and the hair that drapes over them)
CL_TABLE = [(1.588, 0.100, 0.098), (1.568, 0.170, 0.122), (1.545, 0.232, 0.150), (1.505, 0.292, 0.185), (1.45, 0.328, 0.205), (1.25, 0.372, 0.235), (1.05, 0.392, 0.262), (0.80, 0.415, 0.295), (0.42, 0.48, 0.34)]


def cl_radius(z):
    for (z1, rx1, ry1), (z0, rx0, ry0) in zip(CL_TABLE, CL_TABLE[1:]):
        if z0 <= z <= z1:
            t = (z1 - z) / (z1 - z0)
            return rx1 + (rx0 - rx1) * t, ry1 + (ry0 - ry1) * t
    return (CL_TABLE[0][1], CL_TABLE[0][2]) if z > CL_TABLE[0][0] else (CL_TABLE[-1][1], CL_TABLE[-1][2])


# ------------------------------------------------------------------ the cloak, rebuilt: clean front edges, lying on the shoulders; and the hood, a cowl of its own
def build_cloak(arm, ref):
    """Replaces build_corin_vale.py's cloak. The same grid (u round the back, v up the height) so the painting fits. Round 7: it no longer stands up round the neck
    like a bucket's rim, it lies on the shoulders, and the hood over it covers its top."""
    old = bpy.data.objects.get("Corin_Cloak")
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    TH0, TH1 = math.radians(C.CLOAK_ARC[0]), math.radians(C.CLOAK_ARC[1])
    NC, NR = 30, 18
    ZC, ZH = 1.588, 0.42
    P, UV = [], []
    for i in range(NC + 1):
        s = i / NC
        th = TH0 + (TH1 - TH0) * s
        colP, colU = [], []
        for j in range(NR + 1):
            t = j / NR
            t2 = t ** 0.85                                          # denser near the shoulders, where it bends
            z = [1.588, 1.570, 1.548, 1.518, 1.480][j] if j < 5 else 1.480 + (ZH - 1.480) * ((j - 4) / (NR - 4)) ** 0.95
            t2 = (ZC - z) / (ZC - ZH)
            rx_, ry_ = cl_radius(z)
            back = max(0.0, -math.cos(th))
            k = 1.0 + 0.10 * back * t2 + 0.02 * math.sin(th * 5 + t2 * 3) + 0.022 * math.sin(th * 9 + 1.3) * t2 ** 1.5       # folds that open toward the hem
            colP.append(Vector((rx_ * k * math.sin(th), -ry_ * k * math.cos(th) + 0.02, z - 0.040 * max(0.0, math.cos(th)) * max(0.0, 1 - t2 * 5))))
            colU.append((s, 1.0 - t2))
        P.append(colP)
        UV.append(colU)
    cloak = C.mesh_from_grid("Corin_Cloak", P, UV)
    cloak.data.materials.append(bpy.data.materials["Corin_Cloak"])
    C.transfer_weights(cloak, ref, smooth=3, pelvis_below=(1.08, 0.88))
    cloak.parent = arm
    cloak.parent_type = "OBJECT"
    md = cloak.modifiers.new("Armature", "ARMATURE")
    md.object = arm
    print("CLOAK", tri_count(cloak))
    return cloak


# the hood's section, (radius, height): from the lining at the neck up over a soft rim, down in two rolls, and tucked under. FRONT is what lies on the collarbone,
# BACK the bag that hangs behind. (Heights over the shoulder line; radii from the neck's axis.)
HOOD_FRONT = [(0.084, -0.022), (0.086, 0.006), (0.094, 0.026), (0.108, 0.034), (0.122, 0.028), (0.130, 0.014), (0.136, 0.010), (0.148, 0.010), (0.158, 0.000), (0.160, -0.014), (0.150, -0.024), (0.136, -0.026)]
HOOD_BACK = [(0.092, 0.000), (0.094, 0.030), (0.104, 0.052), (0.122, 0.060), (0.146, 0.050), (0.160, 0.024), (0.170, 0.012), (0.202, 0.004), (0.240, -0.048), (0.254, -0.118), (0.240, -0.180), (0.200, -0.192)]


def build_hood(arm, ref):
    """The hood, down: a thick soft cowl round the neck, rolled at the rim, lying on both shoulders and coming together under the throat; behind, it hangs in a wide U."""
    NS, SUB = 44, 2
    A0 = math.radians(24)
    P, UV = [], []
    for i in range(NS + 1):
        s = i / NS
        th = A0 + (2 * math.pi - 2 * A0) * s
        az = abs((math.degrees(th) + 180) % 360 - 180)                        # 0 the front, 180 the back
        b = float(np.clip((az - 78) / 84, 0, 1))
        b = b * b * (3 - 2 * b)
        z0 = float(np.interp(az, [24, 45, 65, 90, 125, 180], [1.492, 1.512, 1.534, 1.556, 1.564, 1.556]))
        end = min(s, 1 - s) / 0.10
        e = 0.42 + 0.58 * math.sin(min(1.0, end) * math.pi / 2)
        ctl = []
        for q, (f, k) in enumerate(zip(HOOD_FRONT, HOOD_BACK)):
            r, z = f[0] + (k[0] - f[0]) * b, f[1] + (k[1] - f[1]) * b
            r = 0.118 + (r - 0.118) * e
            z *= e
            t = q / (len(HOOD_FRONT) - 1)
            r += (0.0045 * math.sin(th * 6 + q * 1.1) + 0.003 * math.sin(th * 11 + q * 0.7 + 1)) * math.sin(math.pi * t)
            if q >= 7:                                                         # folds that sag across the bag, one side to the other
                r += 0.007 * b * math.sin(q * 2.1 + 3.0 * math.cos(th - math.pi) + 0.8 * math.sin(th * 3))
            z += 0.004 * math.sin(th * 5 + 1.0) * (1 - t) + 0.005 * b * math.sin(th * 7) * t
            side = 1 + 0.10 * abs(math.sin(th)) * (1 - b)                      # broader over the shoulders
            ctl.append(Vector((r * side * math.sin(th), 0.014 - r * math.cos(th), z0 + z)))
        fine, _ = VR.catmull(ctl, SUB * (len(ctl) - 1))
        P.append(fine)
        UV.append([(0.01 + 0.98 * s, 0.98 - 0.96 * j / (len(fine) - 1)) for j in range(len(fine))])
    hood = C.mesh_from_grid("Corin_Hood", P, [[(u * 0.5, v * 0.5) for u, v in col] for col in UV])
    for f in (0, NS):                                                          # close the two ends
        idx = [f * len(P[0]) + j for j in range(len(P[0]))]
        bm = bmesh.new()
        bm.from_mesh(hood.data)
        bm.verts.ensure_lookup_table()
        lay = bm.loops.layers.uv.active
        nf = bm.faces.new([bm.verts[i] for i in idx])
        for l, j in zip(nf.loops, range(len(idx))):
            l[lay].uv = [c * 0.5 for c in UV[f][j]]
        bmesh.ops.triangulate(bm, faces=[nf])
        bm.to_mesh(hood.data)
        bm.free()
    bm = bmesh.new()
    bm.from_mesh(hood.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(hood.data)
    bm.free()
    for p in hood.data.polygons:
        p.use_smooth = True
    hood.data.materials.clear()
    hood.data.materials.append(bpy.data.materials["Corin_Atlas"])

    def w(i, p):                                                               # it rides the chest, with a little of the neck at the rim and of each collarbone at its side
        n = 0.35 * min(1.0, max(0.0, (p.z - 1.55) / 0.05)) * (1 - min(1.0, max(0.0, (math.hypot(p.x, p.y) - 0.11) / 0.05)))
        c = 0.45 * min(1.0, max(0.0, (abs(p.x) - 0.07) / 0.09))
        return {"neck_01": n, ("clavicle_l" if p.x > 0 else "clavicle_r"): c * (1 - n), "spine_03": (1 - n) * (1 - c)}
    C.set_weights(hood, w)
    hood.parent = arm
    hood.parent_type = "OBJECT"
    md = hood.modifiers.new("Armature", "ARMATURE")
    md.object = arm
    print("HOOD", tri_count(hood))
    return hood


# ------------------------------------------------------------------ the hair: solid locks (villager_hair.py)
def build_locks(arm):
    for o in list(bpy.data.objects):
        if o.name.startswith("Corin_Hair"):
            bpy.data.objects.remove(o, do_unlink=True)
    P, UV, F, n_lock = VR.locks(bpy.data.objects["SuperHero_Male"], hood=surface_bvh(["Corin_Hood"]))
    me = bpy.data.meshes.new("Corin_Locks")
    me.from_pydata([tuple(p) for p in P], [], F)
    lay = me.uv_layers.new(name="UVMap")
    for l in me.loops:
        lay.data[l.index].uv = UV[l.vertex_index]
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("Corin_Locks", me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(STATE["locks_mat"])

    def w(i, p):
        t = min(1.0, max(0.0, (1.64 - p.z) / 0.14))
        return {"Head": 1.0 - 0.75 * t, "neck_01": 0.75 * t} if t > 0 else {"Head": 1.0}
    C.set_weights(o, w)
    o.parent = arm
    o.parent_type = "OBJECT"
    md = o.modifiers.new("Armature", "ARMATURE")
    md.object = arm
    print("LOCKS", tri_count(o), "of them the scalp", 40 * 7 * 2)
    return o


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
    that curves over its top and down its outer face; the letters stay as they were, and round 7 lays the strap again."""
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
    old_strap = [c for c in isl[2:] if max(v.co.z for f in c for v in f.verts) > 1.40]
    bmesh.ops.delete(bm, geom=[f for c in isl[:2] + old_strap for f in c], context="FACES")
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    SB = Vector((-0.255, -0.14, 0.98))
    R = Matrix.Translation(SB) @ Matrix.Rotation(math.radians(-14), 4, "Z")
    uvl = bm.loops.layers.uv.verify()

    def uv_of(p):
        return C.tile_uv("satchel", 0.5 + (p.y - SB.y) * 1.2, 0.5 + (p.z - SB.z) * 1.6)
    # the strap: a belt with a thickness, laid on the waistcoat from the bag up across the chest, and in under the cloak at his left shoulder
    bvh = surface_bvh(["Corin_Waistcoat", "Corin_Sleeves", "SuperHero_Male"])
    A, B = Vector((-0.222, 0, 1.085)), Vector((0.150, 0, 1.535))
    NS_ = 18
    mid = []
    for k in range(NS_ + 1):
        q = A.lerp(B, k / NS_)
        ys = []
        for dx, dz in ((0, 0), (-0.016, 0.014), (0.016, -0.014), (0.0, 0.02), (0.0, -0.02)):
            h_ = bvh.ray_cast(Vector((q.x + dx, -0.45, q.z + dz)), Vector((0, 1, 0)), 0.9)
            if h_[0] is not None:
                ys.append(h_[0].y)
        mid.append(Vector((q.x, min(ys) if ys else -0.12, q.z)))
    mid[0].y = min(mid[0].y, -0.150)
    for _ in range(3):                                                        # a belt spans the hollows: never inside, smoothed over them
        mid = [mid[0]] + [Vector((b_.x, min(b_.y, (a_.y + c_.y) / 2), b_.z)) for a_, b_, c_ in zip(mid, mid[1:], mid[2:])] + [mid[-1]]
    ring = []
    for k, p in enumerate(mid):
        d = (mid[min(k + 1, NS_)] - mid[max(k - 1, 0)]).normalized()
        out = Vector((p.x * 1.2, -0.14, 0)).normalized()
        out = (out - d * out.dot(d)).normalized()
        sd = d.cross(out).normalized() * 0.019
        ring.append([bm.verts.new(p + out * o_ + sd * a_) for a_, o_ in ((-1, 0.004), (-0.9, 0.012), (0.9, 0.012), (1, 0.004))])
    for k in range(NS_):
        for q in range(4):
            f = bm.faces.new([ring[k][q], ring[k][(q + 1) % 4], ring[k + 1][(q + 1) % 4], ring[k + 1][q]])
            for l, (kk, qq) in zip(f.loops, ((k, q), (k, q + 1), (k + 1, q + 1), (k + 1, q))):
                l[uvl].uv = C.tile_uv("satchel", (0.42, 0.44, 0.58, 0.60, 0.42)[qq], 0.05 + 0.85 * abs((kk / 9) % 2 - 1))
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
    on_atlas = ["Corin_Waistcoat", "Corin_Sleeves", "Corin_Breeches", "Corin_Boots", "Corin_Belt", "Corin_Satchel", "Corin_Hood", "Corin_Neckerchief"]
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
    # grow it a few texels into the empty margin so a seam never shows a pale rim, and soften it
    for _ in range(3):
        grown = occ.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(occ, (dy, dx), (0, 1))
            shc = np.roll(cnt, (dy, dx), (0, 1))
            grown = np.where((cnt == 0) & (shc > 0), np.minimum(grown, sh), grown)
        occ = grown
        cnt = np.where((cnt == 0) & (occ < 1.0), 1, cnt)
    k = 0.45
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
    cl[:, :, :3] *= (1.0 - 0.45 * (1.0 - occ_c))[:, :, None]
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
    head, eyes, brows = (bpy.data.objects[n] for n in ("SuperHero_Male", "Eyes", "Eyebrows"))
    face = C.save_image("villager_face", STATE["face"], os.path.join(C.TMP, "villager_face.jpg"), "JPEG")
    locks = C.save_image("villager_locks", VR.paint_locks(), os.path.join(C.TMP, "villager_locks.jpg"), "JPEG")
    if "MI_Superhero_Male" in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials["MI_Superhero_Male"])
    STATE["locks_mat"] = C.make_material("Corin_Locks", locks, 0.72)
    for o, m in ((head, C.make_material("MI_Superhero_Male", face, 0.78)), (eyes, C.make_material("Corin_Eyes", face, 0.35)), (brows, STATE["locks_mat"])):
        o.data.materials.clear()
        o.data.materials.append(m)
    decimate_free(brows, BUDGET["Eyebrows"])
    decimate_free(eyes, BUDGET["Eyes"])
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
    VK.refine(arm, build_cloak(arm, ref), cl_radius)
    build_hood(arm, ref)
    build_locks(arm)
    rebuild_satchel(ref)
    bpy.data.objects.remove(ref, do_unlink=True)
    drop_small_islands(bpy.data.objects["Corin_Boots"], BOOT_ISLAND_MIN)
    for n, t in BUDGET.items():
        if n in bpy.data.objects and n not in ("Eyebrows", "Eyes", "Corin_Cloak"):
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
