"""Method 1 - Corin Vale (the villager test) from the MPFB base body dressed in MakeHuman CC0 clothes, hair and shoes, plus a cloak, staff, satchel and
neckerchief built here. Flat per-part colours (a test; no atlas).
    blender --background --python tools/blender/living-test/m1_villager.py"""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh, numpy as np
from mathutils import Vector
import lib_mpfb as M, lib_finish as F
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, "tools", "blender", "characters", "staged")
SCR = os.path.join(os.environ.get("TEMP", "."), "living-test"); os.makedirs(SCR, exist_ok=True)
random.seed(3); np.random.seed(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
bm, rig = M.create({"gender": 1.0, "age": 0.52, "muscle": 0.42, "weight": 0.42, "height": 0.5, "proportions": 0.5},
                   {"nose-scale-vert-incr": 0.2, "chin-prominent-incr": 0.2})
dirs = [("spine_01", (0, -.03, 1)), ("spine_02", (0, -.03, 1)), ("neck_01", (0, -.02, 1)), ("head", (0, 0, 1))]
dirs += [("clavicle_l", (1, -.02, .1)), ("upperarm_l", (.10, .02, -1)), ("lowerarm_l", (.08, -.18, -1)),
         ("clavicle_r", (-1, -.02, .1)), ("upperarm_r", (-.30, -.10, -1)), ("lowerarm_r", (-.22, -.75, -.45))]
for s_, x in (("l", 1), ("r", -1)):
    dirs += [(f"thigh_{s_}", (x * .05, 0, -1)), (f"calf_{s_}", (x * .02, .02, -1))]
M.aim_pose(rig, dirs)
M.bake_pose(bm, rig)
hr = rig.data.bones["hand_r"]; hand_r = Vector(hr.head_local)
# the baked rig rest pose is the posed one now
hand_r = rig.matrix_world @ rig.data.bones["hand_r"].head_local
print("HAND_R", tuple(hand_r))

from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.locationservice import LocationService
D = LocationService.get_user_data("")
def asset(kind, name):
    p = os.path.join(LocationService.get_user_data(kind), name, name + ".mhclo")
    return HumanService.add_mhclo_asset(p, bm, asset_type=("Hair" if kind == "hair" else "Clothes"), material_type="GAMEENGINE" if False else "MAKESKIN")
suit = asset("clothes", "male_casualsuit03"); boots = asset("clothes", "shoes04"); hair = asset("hair", "bob02")
print("ASSETS", suit, boots, hair)
M.strip_helpers(bm)

def flat(obj, rgb, rough=0.9, name=None):
    obj.data.materials.clear()
    m = bpy.data.materials.new(name or obj.name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[c ** 2.2 for c in rgb], 1); b.inputs["Roughness"].default_value = rough
    obj.data.materials.append(m)
flat(bm, (0.80, 0.60, 0.47), 0.7, "skin")
for o, c in ((suit, (0.86, 0.78, 0.60)), (boots, (0.34, 0.22, 0.14)), (hair, (0.17, 0.11, 0.08))):
    obj = o if hasattr(o, "data") else bpy.data.objects.get(str(o))
    flat(obj, c)

# suit: shirt above the waist, breeches below
tan = bpy.data.materials.new("breeches"); tan.use_nodes = True
tb = tan.node_tree.nodes["Principled BSDF"]; tb.inputs["Base Color"].default_value = (*[c ** 2.2 for c in (0.70, 0.58, 0.38)], 1); tb.inputs["Roughness"].default_value = 0.9
suit.data.materials.append(tan)
wz = bm.dimensions.z
zl = min((bm.matrix_world @ v.co).z for v in bm.data.vertices)
for poly in suit.data.polygons:
    c = suit.matrix_world @ poly.center
    poly.material_index = 1 if c.z < zl + wz * 0.54 else 0
# bounds
co = np.array([bm.matrix_world @ v.co for v in bm.data.vertices]); zmin, zmax = co[:, 2].min(), co[:, 2].max(); Hh = zmax - zmin
print("HEIGHT", Hh)
def zat(f): return zmin + Hh * f
def mesh_obj(name, verts, faces, rgb, rough=0.9):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); flat(o, rgb, rough, name)
    for p in me.polygons: p.use_smooth = True
    return o

# cloak: an open-fronted cone from the shoulders to mid-calf, ragged hem, hood bunched on the back
nth, nz = 40, 14
sh_z, hem_z = zat(0.82), zat(0.27)
verts, faces = [], []
for j in range(nz + 1):
    t = j / nz; z = sh_z + (hem_z - sh_z) * t
    r_x = 0.23 + 0.30 * t ** 0.8; r_y = 0.17 + 0.14 * t
    for i in range(nth + 1):
        a = math.radians(-125 + 250 * i / nth)          # 0 = straight back (+Y)
        fold = 1 + 0.07 * math.sin(a * 9 + j * 0.6) * t
        rag = (random.random() - 0.5) * 0.05 * (t > 0.92)
        verts.append((math.sin(a) * r_x * fold, 0.02 + math.cos(a) * r_y * fold, z + rag))
for j in range(nz):
    for i in range(nth):
        a = j * (nth + 1) + i; faces.append((a, a + 1, a + nth + 2, a + nth + 1))
cloak = mesh_obj("cloak", verts, faces, (0.42, 0.50, 0.47), 1.0)
md = cloak.modifiers.new("solid", "SOLIDIFY"); md.thickness = 0.012
bpy.context.view_layer.objects.active = cloak; bpy.ops.object.modifier_apply(modifier=md.name)
# hood
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(0, 0.16, sh_z - 0.02), segments=16, ring_count=8)
hood = bpy.context.active_object; hood.scale = (1.0, 0.7, 0.9); bpy.ops.object.transform_apply(scale=True); flat(hood, (0.42, 0.50, 0.47), 1.0, "hood")
# patches on the cloak back
for k, (ax, az, w) in enumerate(((0.10, 0.62, .09), (-0.12, 0.46, .08), (0.08, 0.40, .07))):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(ax, 0.02 + 0.30, zat(az)))
    pt = bpy.context.active_object; pt.scale = (w, 0.006, w); bpy.ops.object.transform_apply(scale=True)
    flat(pt, (0.62, 0.50, 0.30) if k != 1 else (0.55, 0.30, 0.22), 1.0, f"patch{k}")
# staff in the right hand
bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=Hh * 1.12, location=(hand_r.x - 0.01, hand_r.y - 0.04, zmin + Hh * 1.12 / 2 - 0.0), vertices=10)
staff = bpy.context.active_object; flat(staff, (0.45, 0.33, 0.20), 0.9, "staff")
# satchel (right hip) and strap over the left shoulder
bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.27, -0.02, zat(0.50)))
sat = bpy.context.active_object; sat.scale = (0.09, 0.22, 0.20); bpy.ops.object.transform_apply(scale=True); flat(sat, (0.42, 0.26, 0.15), 0.8, "satchel")
p0, p1 = Vector((-0.26, -0.08, zat(0.50))), Vector((0.13, -0.10, zat(0.80)))
cu = bpy.data.curves.new("strap", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.013; cu.resolution_u = 2
sp = cu.splines.new("POLY"); sp.points.add(3)
for k, q in enumerate([p0, p0 + (p1 - p0) * .33 + Vector((0, -0.07, 0)), p0 + (p1 - p0) * .66 + Vector((0, -0.075, 0)), p1]): sp.points[k].co = (*q, 1)
strap = bpy.data.objects.new("strap", cu); bpy.context.scene.collection.objects.link(strap)
bpy.context.view_layer.objects.active = strap; strap.select_set(True); bpy.ops.object.convert(target="MESH"); strap = bpy.context.active_object
flat(strap, (0.42, 0.26, 0.15), 0.8, "strap")
# neckerchief
bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.022, location=(0, -0.01, zat(0.835)), major_segments=16, minor_segments=6)
nk = bpy.context.active_object; flat(nk, (0.68, 0.30, 0.20), 0.9, "neckerchief")

parts = [bm, suit, boots, hair, cloak, hood, staff, sat, strap, nk] + [o for o in bpy.data.objects if o.name.startswith("patch")]
for o in bpy.context.scene.objects: o.select_set(False)
tris = 0
for o in parts:
    if o and o.type == "MESH": tris += F.tri_count(o)
print("TRIS total (undecimated)", tris)
path = os.path.join(OUT, "living-test-villager-m1-mpfb.glb")
objs = [o for o in parts if o and o.type == "MESH"] + [rig]
size = F.export_glb(path, objs)
print("RESULT m1-villager tris", tris, "bytes", size)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCR, "m1_villager.blend"))
