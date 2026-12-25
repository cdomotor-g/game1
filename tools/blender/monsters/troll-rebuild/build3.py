import bpy, numpy as np, sys, os, json, struct
from scipy.spatial import cKDTree
OUT=sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "/tmp/rb/new.glb"
bpy.ops.wm.open_mainfile(filepath="/tmp/rb/stage_uv.blend")
bo=bpy.data.objects["body"]; live=bpy.data.objects["barrow_troll"]; arm=live.parent
L=np.load("/tmp/rb/live.npz"); D=np.load("/tmp/rb/weld.npz")
co=L["co"]; tris=L["tris"]; lmat=L["mat"]; Gn=list(L["G"]); W=L["W"]
C=D["C"]; T=D["T"]; body=D["body"]; comp=D["comp"] if "comp" in D.files else None
inv=D["inv"]
hb=body[T[:,0]]; allhead=(C[T]=="head").all(1)&hb
reg=np.load("/tmp/rb/body_reg.npy")
me=bo.data; V=np.array([v.co[:] for v in me.vertices]); nb=len(V)
bones={b.name:(np.array(b.head_local),np.array(b.tail_local)) for b in arm.data.bones}
def segd(p,a,b):
    ab=b-a; t=np.clip(((p-a)@ab)/max(ab@ab,1e-9),0,1); return np.linalg.norm(p-(a+t[:,None]*ab),axis=1)
armpit={s:bones["upperarm_"+s][0][2]-0.17 for s in "lr"}
hipz=bones["pelvis"][0][2]+0.05
sets={"torso":["pelvis","spine_01","spine_02","spine_03","neck_01","Head","clavicle_l","clavicle_r","upperarm_l","upperarm_r","thigh_l","thigh_r"]}
for s in "lr":
    sets["arm_"+s]=["clavicle_"+s,"upperarm_"+s,"lowerarm_"+s,"hand_"+s,"spine_03"]
    sets["leg_"+s]=["pelvis","thigh_"+s,"calf_"+s,"foot_"+s,"ball_"+s]
BN=sorted({b for v in sets.values() for b in v}); bi={b:i for i,b in enumerate(BN)}
Wb=np.zeros((nb,len(BN)))
for r,bs in sets.items():
    m=reg==r
    if not m.any(): continue
    P=V[m]; d=np.stack([segd(P,*bones[b]) for b in bs],1)
    for j,b in enumerate(bs):
        if r=="torso" and b.startswith("upperarm"):  d[:,j]=np.where(P[:,2]>armpit[b[-1]],d[:,j]*1.3,9)
        if r=="torso" and b.startswith("thigh"):     d[:,j]=np.where(P[:,2]<hipz,d[:,j]*1.2,9)
        if r.startswith("arm") and b=="spine_03":    d[:,j]=np.where(P[:,2]>armpit[r[-1]],d[:,j]*1.4,9)
        if r.startswith("leg") and b=="pelvis":      d[:,j]=d[:,j]*1.2
    w=1/np.maximum(d,0.02)**4
    o=np.argsort(-w,1)[:,3:]; np.put_along_axis(w,o,0,1)
    w/=w.sum(1,keepdims=True)
    for j,b in enumerate(bs): Wb[np.where(m)[0],bi[b]]=w[:,j]
# smooth over the body's own edges, never letting a bone reach skin it may not move
ed=np.array([e.vertices[:] for e in me.edges])
RN=sorted(sets); R=np.zeros((nb,len(RN)),bool)
for i,r in enumerate(RN): R[:,i]=reg==r
for _ in range(int(os.environ.get("RINGS","2"))):
    R2=R.copy(); np.logical_or.at(R2,ed[:,0],R[ed[:,1]]); np.logical_or.at(R2,ed[:,1],R[ed[:,0]]); R=R2
M=np.zeros((nb,len(BN)),bool)
for i,r in enumerate(RN):
    for bnm in sets[r]: M[R[:,i],bi[bnm]]=True
z=V[:,2]
for s_ in "lr":
    M[z<armpit[s_]-0.05,bi["spine_03"]]&=(reg[z<armpit[s_]-0.05]!="arm_"+s_)|True
    tor=(reg=="torso")
    M[tor&(z<armpit[s_]-0.1)&~R[:,RN.index("arm_"+s_)],bi["upperarm_"+s_]]=False
    M[(z>hipz+0.12)&~R[:,RN.index("leg_"+s_)],bi["thigh_"+s_]]=False
Wb*=M; Wb/=np.maximum(Wb.sum(1,keepdims=True),1e-9)
for _ in range(6):
    acc=np.zeros_like(Wb); n=np.zeros(nb)
    np.add.at(acc,ed[:,0],Wb[ed[:,1]]); np.add.at(acc,ed[:,1],Wb[ed[:,0]]); np.add.at(n,ed[:,0],1); np.add.at(n,ed[:,1],1)
    Wb=(0.5*Wb+0.5*acc/np.maximum(n,1)[:,None])*M
    Wb/=np.maximum(Wb.sum(1,keepdims=True),1e-9)
o=np.argsort(-Wb,1)[:,4:]; np.put_along_axis(Wb,o,0,1); Wb/=Wb.sum(1,keepdims=True)
for g in list(bo.vertex_groups): bo.vertex_groups.remove(g)
vg={b:bo.vertex_groups.new(name=b) for b in BN}
for i in range(nb):
    for j in np.nonzero(Wb[i]>0.005)[0]: vg[BN[j]].add([i],float(Wb[i,j]),"REPLACE")
# --- live parts kept: head shell, ears, roots, dagger, sapling
keep=(~hb)|allhead
lo=live.data; dele=[p.index for p in lo.polygons if not keep[p.index]]
import bmesh
bm=bmesh.new(); bm.from_mesh(lo); bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[bm.faces[i] for i in dele],context="FACES")
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context="VERTS")
bm.to_mesh(lo); bm.free()
# which kept verts are head shell vs extras: by face material/body flag -> recompute from positions
lv=np.array([v.co[:] for v in lo.vertices]); nl=len(lv)
# components of the kept live mesh
par=np.arange(nl)
def f(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
for e in lo.edges:
    a,b=f(e.vertices[0]),f(e.vertices[1]); par[a]=b
cid=np.array([f(i) for i in range(nl)])
gi={g.index:g.name for g in live.vertex_groups}
LW=np.zeros((nl,len(gi)))
for v in lo.vertices:
    for g in v.groups: LW[v.index,g.group]=g.weight
hidx=[k for k,n in gi.items() if n=="Head"][0]
tree=cKDTree(V)
newW=np.zeros((nl,len(BN)))
report=[]
SEATED=[]; SEAT_EXT=float(__import__('os').environ.get('SEAT_EXT','0.25'))
mn=[ms.name if ms else '' for ms in lo.materials]; pmat=np.array(['']*nl,dtype=object)
for p in lo.polygons:
    for vi in p.vertices: pmat[vi]=mn[p.material_index].split('.')[0]
for c in np.unique(cid):
    m=cid==c; n=m.sum(); P=lv[m]
    headish=(LW[m,hidx]>0.5).mean()>0.6
    if headish:   # head shell and ears: keep their own weights on Head/neck/spine_03 only
        sub=np.zeros((n,len(BN)))
        for k,nm in gi.items():
            if nm in bi and nm in ("Head","neck_01","spine_03"): sub[:,bi[nm]]=LW[m,k]
        s_=sub.sum(1); sub[s_<1e-6,bi["Head"]]=1; newW[m]=sub/sub.sum(1,keepdims=True); report.append((n,"head")); continue
    d,j=tree.query(P,k=1); r=reg[j]
    pm=pmat[m]; ext=np.ptp(P,0).max()
    if (pm!="sapling").all() and d.max()>0.03 and ext>SEAT_EXT:   # a root standing off the new skin: lay it on the skin
        nn=V[j]; t=np.median(nn-P,axis=0)*0.85   # move the whole root, keep its shape
        P2=P+t
        for ii,vi in enumerate(np.where(m)[0]): lo.vertices[vi].co=P2[ii]
        SEATED.append((int(n),round(float(ext),2),round(float(d.max()),3)))
    vals,cts=np.unique(r,return_counts=True); maj=vals[cts.argmax()]
    # a piece that drapes over limb and body follows the body; a piece that lies on one limb follows that limb
    sel=np.where(reg==maj)[0]; t2=cKDTree(V[sel]); d2,j2=t2.query(P,k=4)
    w=1/np.maximum(d2,0.01)**2; w/=w.sum(1,keepdims=True)
    newW[m]=(Wb[sel[j2]]*w[:,:,None]).sum(1)
    report.append((n,maj,dict(zip(vals.tolist(),cts.tolist()))))
print("SEATED",SEATED); print("PIECES",len(report)); [print(" ",x) for x in report if x[1]!="head" and len(x)>2 and len(x[2])>1]
for g in list(live.vertex_groups): live.vertex_groups.remove(g)
lvg={b:live.vertex_groups.new(name=b) for b in BN}
for i in range(nl):
    for j in np.nonzero(newW[i]>0.005)[0]: lvg[BN[j]].add([i],float(newW[i,j]),"REPLACE")
# --- material for the body
mat=bpy.data.materials.new("skin"); mat.use_nodes=True
img=bpy.data.images.load("/tmp/rb/body_atlas.png"); img.name="troll_skin"
tx=mat.node_tree.nodes.new("ShaderNodeTexImage"); tx.image=img
bs=mat.node_tree.nodes["Principled BSDF"]; mat.node_tree.links.new(tx.outputs[0],bs.inputs[0]); bs.inputs["Roughness"].default_value=0.9
bo.data.materials.clear(); bo.data.materials.append(mat)
for p in bo.data.polygons: p.use_smooth=True
# join into the live object (keeps its materials atlas/sapling)
bpy.ops.object.select_all(action="DESELECT")
bo.select_set(True); live.select_set(True); bpy.context.view_layer.objects.active=live
bpy.ops.object.join()
live.data.name="barrow_troll"
print("TRIS",sum(len(p.vertices)-2 for p in live.data.polygons),"mats",[m.name for m in live.data.materials])
bpy.ops.wm.save_as_mainfile(filepath="/tmp/rb/stage_final.blend")
bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); live.select_set(True); bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
    export_texcoords=True, export_normals=True, export_vertex_color="NONE", export_materials="EXPORT", export_image_format="JPEG",
    export_jpeg_quality=78, export_cameras=False, export_lights=False, export_skins=True, export_def_bones=False,
    export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True)
# sapling stays an alpha test
data=open(OUT,"rb").read(); jl=struct.unpack("<I",data[12:16])[0]; j=json.loads(data[20:20+jl])
for m in j["materials"]:
    if m.get("name") in ("sapling","straw"): m["alphaMode"]="MASK"; m["alphaCutoff"]=0.5; m["doubleSided"]=True; m.pop("extensions",None)
js=json.dumps(j,separators=(",",":")).encode(); js+=b" "*(-len(js)%4)
rest=data[20+jl:]
open(OUT,"wb").write(struct.pack("<4sII",b"glTF",2,12+8+len(js)+len(rest))+struct.pack("<II",len(js),0x4E4F534A)+js+rest)
print("OUT",OUT,os.path.getsize(OUT),[ (m["name"],m.get("alphaMode")) for m in j["materials"]],[a["name"] for a in j.get("animations",[])])
