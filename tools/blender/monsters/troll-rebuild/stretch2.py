import bpy,numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/tmp/rb/new.glb")
ob=[o for o in bpy.data.objects if o.type=="MESH"][0]; arm=ob.parent; sc=bpy.context.scene
me=ob.data; rest=np.array([v.co[:] for v in me.vertices]); E=np.array([e.vertices[:] for e in me.edges])
vm={}
for p in me.polygons:
    for v in p.vertices: vm[v]=me.materials[p.material_index].name
gn={g.index:g.name for g in ob.vertex_groups}
def wt(i): return sorted([(gn[g.group],round(g.weight,2)) for g in me.vertices[i].groups],key=lambda x:-x[1])[:3]
L0=np.linalg.norm(rest[E[:,0]]-rest[E[:,1]],axis=1)
skin=np.array([vm.get(a)=="skin" for a,b in E])
dg=bpy.context.evaluated_depsgraph_get()
for an in ("Jog_Fwd_Loop","Death","Sword_Attack","Attack"):
    act=bpy.data.actions[an]; arm.animation_data.action=act; worst=np.zeros(len(E))
    for f in range(int(act.frame_range[0]),int(act.frame_range[1])+1,2):
        sc.frame_set(f); P=np.array([v.co[:] for v in ob.evaluated_get(dg).data.vertices])
        worst=np.maximum(worst,np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1)/np.maximum(L0,1e-4))
    bad=np.where(skin&(worst>3))[0]
    print(an,"skin edges >3x:",len(bad),">2x:",(skin&(worst>2)).sum())
    for k in bad[np.argsort(-worst[bad])][:3]:
        a,b=E[k]; print("  ",round(worst[k],1),rest[a].round(2),wt(a),"|",wt(b))
