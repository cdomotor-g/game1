# Blender: body from mc_s.npz + live head shell, ears and extras -> rebuilt troll
import bpy, bmesh, numpy as np, sys, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
sys.path.insert(0,"/tmp/rb"); sys.argv=["x"]
TARGET_BODY=int(os.environ.get("BODY_TRIS","4600"))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/tmp/rb/live.glb")
live=bpy.data.objects["barrow_troll"]; arm=live.parent
for o in list(bpy.data.objects):
    if o.type=="MESH" and o is not live: bpy.data.objects.remove(o)   # the stray icosphere
L=np.load("/tmp/rb/live.npz"); D=np.load("/tmp/rb/weld.npz")
co=L["co"].astype(np.float64); tris=L["tris"]; tuv=L["tuv"]; lmat=L["mat"]; Gn=list(L["G"]); W=L["W"]
C=D["C"]; T=D["T"]; body=D["body"]; inv=D["inv"]
tcls=np.array([max(set(c),key=list(c).count) for c in C[T]])
hb=body[T[:,0]]
allhead=(C[T]=="head").all(1)&hb
keep_live=(~hb)|allhead          # head shell, ears, roots, dagger, sapling and straw
# --- body mesh
M=np.load("/tmp/rb/mc_s.npz"); bv=M["v"]; bf=M["f"]
me=bpy.data.meshes.new("body"); me.from_pydata(bv.tolist(),[],bf.tolist()); me.update()
bo=bpy.data.objects.new("body",me); bpy.context.collection.objects.link(bo)
bpy.context.view_layer.objects.active=bo; bo.select_set(True)
m=bo.modifiers.new("dec","DECIMATE"); m.ratio=TARGET_BODY/len(bf); m.use_collapse_triangulate=True
bpy.ops.object.modifier_apply(modifier="dec")
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=0.002); bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")
# relax a little so the decimated faces are even
sm=bo.modifiers.new("sm","SMOOTH"); sm.factor=0.35; sm.iterations=2; bpy.ops.object.modifier_apply(modifier="sm")
me=bo.data; me.calc_loop_triangles()
nb=len(me.vertices); V=np.array([v.co[:] for v in me.vertices])
print("BODY", nb, len(me.loop_triangles))
import sdf
d_,o_,armd,legd,tord=sdf.body_sdf(V,True)
R={"torso":tord}
for s in "lr": R["arm_"+s]=armd[s]; R["leg_"+s]=legd[s]
names=list(R); reg=np.array(names)[np.array([R[k] for k in names]).argmin(0)]
np.save("/tmp/rb/body_reg.npy",reg); np.save("/tmp/rb/body_v.npy",V)
bpy.ops.wm.save_as_mainfile(filepath="/tmp/rb/stage_body.blend")
print("OK")
