"""Method 1 - Barrow Troll from the MPFB base body: macro shape + targets, rig, hunched pose, nodules, roots, moss as vertex colours, baked atlas.
    blender --background --python tools/blender/living-test/m1_troll.py [-- --out tools/blender/monsters/staged]"""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
import lib_mpfb as M, lib_finish as F
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, "tools", "blender", "monsters", "staged")
SCR = os.path.join(os.environ.get("TEMP", "."), "living-test"); os.makedirs(SCR, exist_ok=True)
random.seed(7); np.random.seed(7)


def _stage(name):
    if os.environ.get("STAGE") == name:
        src = open(os.path.join(HERE, "render6.py")).read().split('if "--use-scene" not in argv:')[0]
        exec(src, {"__name__": "x", "bpy": bpy, "os": os, "sys": sys, "math": math, "Vector": Vector, "argv": []})
        g = {}
        exec(src, g)
        g["setup_and_render"](os.path.join(SCR, "stage-" + name), 8, 300)
        sys.exit(0)
bpy.ops.wm.read_factory_settings(use_empty=True)
T = {}
for side in "lr":
    T.update({f"{side}-upperarm-scale-vert-incr": 1.0, f"{side}-lowerarm-scale-vert-incr": 1.0, f"{side}-upperarm-muscle-incr": 1.0,
              f"{side}-upperarm-fat-incr": 0.9, f"{side}-lowerarm-fat-incr": 0.9, f"{side}-lowerarm-scale-horiz-incr": 0.7, f"{side}-upperarm-scale-horiz-incr": 0.6,
              f"{side}-hand-scale-incr": 1.0, f"{side}-hand-fingers-diameter-incr": 1.0,
              f"{side}-upperleg-scale-vert-decr": 1.0, f"{side}-lowerleg-scale-vert-decr": 1.0, f"{side}-upperleg-fat-incr": 0.9, f"{side}-lowerleg-fat-incr": 0.9,
              f"{side}-upperleg-scale-horiz-incr": 0.6, f"{side}-lowerleg-scale-horiz-incr": 0.7,
              f"{side}-foot-scale-horiz-incr": 1.0, f"{side}-foot-scale-depth-incr": 0.6, f"{side}-ear-shape-pointed": 0.8, f"{side}-ear-scale-incr": 0.5})
T.update({"stomach-pregnant-incr": 1.0, "head-scale-horiz-incr": 0.6, "head-fat-incr": 0.8, "head-scale-vert-decr": 0.3,
          "nose-scale-vert-incr": 1.0, "nose-scale-horiz-incr": 1.0, "nose-scale-depth-incr": 1.0, "nose-hump-incr": 1.0, "nose-flaring-incr": 1.0,
          "forehead-nubian-incr": 1.0, "chin-prominent-incr": 0.6, "neck-scale-horiz-incr": 1.0, "neck-scale-vert-decr": 0.8,
          "hip-scale-horiz-incr": 0.8, "hip-scale-depth-incr": 0.6, "buttocks-volume-incr": 1.0, "torso-scale-horiz-incr": 0.8})
bm, rig = M.create({"gender": 1.0, "age": 0.62, "muscle": 0.85, "weight": 1.0, "height": 1.0, "proportions": 0.1}, T)
print("BODY dims", tuple(bm.dimensions))
FAC = {"spine_01": 1.5, "spine_02": 1.55, "spine_03": 1.5, "pelvis": 1.4, "neck_01": 1.35, "head": 1.12}
for s_ in "lr":
    FAC.update({f"clavicle_{s_}": 1.5, f"upperarm_{s_}": 1.75, f"lowerarm_{s_}": 1.7, f"hand_{s_}": 1.35, f"thigh_{s_}": 1.55, f"calf_{s_}": 1.6, f"foot_{s_}": 1.3, f"ball_{s_}": 1.2})
M.radial(bm, rig, FAC)
dirs = [("spine_01", (0, -.45, 1)), ("spine_02", (0, -.5, 1)), ("spine_03", (0, -.45, 1)), ("neck_01", (0, -.25, 1)), ("head", (0, -.05, 1))]
for s_, x in (("l", 1), ("r", -1)):
    dirs += [(f"clavicle_{s_}", (x * 1, -.1, .12)), (f"upperarm_{s_}", (x * .10, -.12, -1)), (f"lowerarm_{s_}", (x * .06, -.30, -1)),
             (f"thigh_{s_}", (x * .12, -.18, -1)), (f"calf_{s_}", (x * .02, .22, -1))]
M.aim_pose(rig, dirs)
M.bake_pose(bm, rig)
M.strip_helpers(bm)
bpy.context.view_layer.update()
_stage('posed')

# nodules: round stony bumps pushed out along the normal at scattered verts, bigger on shoulders/knees
me = bm.data
bmm = bmesh.new(); bmm.from_mesh(me); bmm.verts.ensure_lookup_table(); bmm.normal_update()
co = np.array([v.co[:] for v in bmm.verts]); nrm = np.array([v.normal[:] for v in bmm.verts])
H = co[:, 2].max() - co[:, 2].min()
disp = np.zeros(len(co))
hz0 = (co[:, 2] - co[:, 2].min()) / H
ok = np.where((hz0 > 0.07) & (hz0 < 0.78) & (np.abs(co[:, 0]) < 0.62))[0]      # not the feet, hands or head
for i in np.random.choice(ok, 150, replace=False):
    r = random.choice([0.03, 0.04, 0.05, 0.07]) * H / 2.6 * 1.2
    d = np.linalg.norm(co - co[i], axis=1)
    disp += np.clip(1 - (d / r) ** 2, 0, 1) ** 1.5 * r * 0.5
disp += (np.random.rand(len(co)) - 0.5) * 0.004     # pitting
hz = (co[:, 2] - co[:, 2].min()) / H
disp *= np.where(hz > 0.87, 0.0, 1.0)
for v, d in zip(bmm.verts, disp):
    v.co += v.normal * d
bmm.to_mesh(me); bmm.free()
_stage('bumps')
# scale to the spec's 2.6 m (height to the top of the head, hunched) 
lo, hi = np.array([v.co[:] for v in me.vertices]).min(0), np.array([v.co[:] for v in me.vertices]).max(0)
k = 2.6 / (hi[2] - lo[2])
bm.scale = (k, k, k); rig.scale = (k, k, k)
bpy.context.view_layer.objects.active = bm; bm.select_set(True); rig.select_set(True)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

# vertex colours: olive-grey / ochre skin with noise, moss on the shoulders/back/top faces, pale roots wrap added below
co = np.array([bm.matrix_world @ v.co for v in me.vertices]); me.calc_loop_triangles()
me.update(); nrm = np.array([v.normal[:] for v in me.vertices])
zmin, zmax = co[:, 2].min(), co[:, 2].max(); h = (co[:, 2] - zmin) / (zmax - zmin)
ys = co[:, 1]
def noise(f, seed):
    rng = np.random.RandomState(seed); ph = rng.rand(6, 3) * 6.28; out = np.zeros(len(co))
    for i in range(6):
        d = rng.randn(3); d /= np.linalg.norm(d); out += np.sin(co @ d * f * (1 + i * .7) + ph[i, 0]) / (1 + i * .4)
    return out / 3
n1, n2 = noise(9, 1), noise(30, 2)
lin = lambda c: np.array(c) ** 2.2
olive, ochre, moss = lin([.43, .43, .35]), lin([.66, .54, .33]), lin([.37, .42, .25])
t = np.clip(0.5 + n1 * 0.55, 0, 1)[:, None]
col = olive * (1 - t) + ochre * t
moss_w = np.clip((nrm[:, 2] * 0.9 + (h[:, None].ravel() - 0.35) * 1.2 + (ys * 1.0 + 0.1) * 0.8 + n2 * 0.5) - 0.55, 0, 1)   # top-facing, high, and on the back (+Y)
moss_w = np.clip(moss_w * 2.2, 0, 1)[:, None]
col = col * (1 - moss_w) + moss * moss_w
col *= (0.86 + 0.14 * np.clip(0.5 + n2, 0, 1))[:, None]
ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
rgba = np.concatenate([col, np.ones((len(co), 1))], 1)
ca.data.foreach_set("color", rgba.ravel())

# roots (pale tubes across the chest and arm), brooch ring, dagger, sapling
def tube(pts, r, name, colour):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 1; cu.resolution_u = 4
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (q[0], q[1], q[2], 1)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.active_object
    ca = o.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.tile([*colour, 1], len(o.data.vertices)).ravel())
    return o
# anchor points on the body surface (front chest) from the mesh
def surf(x, z, front=True):
    sel = np.where((np.abs(co[:, 0] - x) < 0.06) & (np.abs(co[:, 2] - z) < 0.06))[0]
    if not len(sel): return Vector((x, 0, z))
    i = sel[np.argmin(co[sel, 1])] if front else sel[np.argmax(co[sel, 1])]
    return Vector(co[i]) + Vector(nrm[i]) * 0.012
extras = []
root = tuple(np.array((0.79, 0.71, 0.54)) ** 2.2)
Hh = zmax - zmin
for sx in (-1, 1):
    for dz, dx in ((0.62, 0.05), (0.57, 0.12), (0.52, 0.02)):
        pts = [surf(sx * (0.22 - j * 0.045 + dx * 0.4), zmin + Hh * (dz + 0.04 - j * 0.045), True) + Vector((0, 0.0, 0)) for j in range(6)]
        extras.append(tube(pts, 0.011, "root", root))
for k in range(4):
    pts = [surf(-0.20 + k * 0.03 + j * 0.03, zmin + Hh * (0.82 - j * 0.06), False) for j in range(5)]
    extras.append(tube(pts, 0.010, "rootb", root))
# sapling on the right shoulder (viewer's left in front view)
base = surf(-0.30, zmin + Hh * 0.80, False) + Vector((0, 0.02, 0.05))
sap = [base, base + Vector((0, 0, 0.18)), base + Vector((-0.04, 0, 0.30))]
extras.append(tube(sap, 0.008, "sap", (0.17, 0.11, 0.05)))
for dx in (-0.10, 0.09):
    extras.append(tube([base + Vector((0, 0, 0.14)), base + Vector((dx, 0, 0.24)), base + Vector((dx * 1.5, 0, 0.30))], 0.005, "sapb", (0.17, 0.11, 0.05)))
# brooch ring
bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.012, major_segments=20, minor_segments=6, location=surf(0.0, zmin + Hh * 0.68, True) + Vector((0, -0.02, 0)), rotation=(math.radians(90), 0, 0))
br = bpy.context.active_object; ca = br.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.tile([.34, .17, .04, 1], len(br.data.vertices)).ravel()); extras.append(br)
bpy.ops.mesh.primitive_cube_add(size=1, location=surf(0.10, zmin + Hh * 0.55, True) + Vector((0, -0.03, 0)), rotation=(math.radians(-10), 0, math.radians(25)))
dg = bpy.context.active_object; dg.scale = (0.02, 0.012, 0.16)
bpy.ops.object.transform_apply(scale=True); ca = dg.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", np.tile([.13, .07, .05, 1], len(dg.data.vertices)).ravel()); extras.append(dg)

# join body + extras into one mesh for the atlas (the rig stays; extras ride the torso)
for o in extras: o.select_set(True)
bm.select_set(True); bpy.context.view_layer.objects.active = bm
bpy.ops.object.join()
body = bpy.context.active_object
body.name = "BarrowTroll"
body.shape_key_clear() if body.data.shape_keys else None
print("TRIS before", F.tri_count(body))
tris = F.decimate_to(body, 7600)
F.uv_smart(body)
atl = os.path.join(SCR, "troll-m1-atlas.png")
F.bake_vcol_atlas(body, atl, 1024)
SHEET = os.path.join(REPO, "docs", "art", "sheets", "monster-barrow-troll.png")
F.palette_pull(atl, SHEET, (20, 25, 520, 745))
F.atlas_material(body, atl, 0.95)
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, "living-test-troll-m1-mpfb.glb")
size = F.export_glb(path, [body, rig])
print("RESULT m1-troll tris", F.tri_count(body), "bytes", size)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCR, "m1_troll.blend"))
