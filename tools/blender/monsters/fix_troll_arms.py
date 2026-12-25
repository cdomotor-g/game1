"""Barrow troll: stop his arms dragging sheets of skin down to his legs.

The image-to-3D shape fused each hand and forearm to the thigh beside it, and the
build's weight smoothing then mixed arm and leg weights across that join, so a
raised arm stretched a skin sheet down to the leg (every clip, worst in the attack).

This takes the game's troll as it is (face, ears, skin, size, clips untouched):
  1. welds the split vertices, sorts each into arm (left/right) or body by its weights,
  2. cuts the faces that join an arm to the body below the shoulder and closes the holes
     (new faces textured from a plain patch of belly skin),
  3. strips leg weights from the arms and arm weights from the body below the shoulder,
     and smooths weights only within each side,
then writes a staged GLB. Run: python3 fix_troll_arms.py [-- out.glb [cut_height_m]]
Pictures: tools/blender/monsters/previews/troll-arms-*.jpg
"""
import bpy, bmesh, numpy as np, sys
from collections import defaultdict
import os
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),"..","..",".."))
SRC=os.path.join(ROOT,"docs/world/models/animals/barrow-troll.glb")
A=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
OUT=A[0] if A else os.path.join(ROOT,"tools/blender/monsters/staged/barrow-troll-armfix.glb")
ZSH=float(A[1]) if len(A)>1 else 1.55  # cut joins only below this height (m); 1.55 keeps the shoulders whole
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
body=bpy.data.objects["barrow_troll"]; me=body.data
G=[g.name for g in body.vertex_groups]; NG=len(G)
ARMK=("clavicle","upperarm","lowerarm","hand","thumb","index","middle","ring","pinky")
fam={}
for i,n in enumerate(G):
    s="l" if n.endswith("_l") else ("r" if n.endswith("_r") else None)
    fam[i]=("arm_"+s) if (s and any(k in n for k in ARMK) and "clavicle" not in n) else "body"
def weights():
    W=np.zeros((len(me.vertices),NG))
    for v in me.vertices:
        for g in v.groups: W[v.index,g.group]=g.weight
    return W
W=weights(); co=np.array([v.co[:] for v in me.vertices])
def cls(Wr):
    a_l=sum(Wr[:,i] for i in fam if fam[i]=="arm_l"); a_r=sum(Wr[:,i] for i in fam if fam[i]=="arm_r")
    c=np.zeros(len(Wr),int); c[a_l>0.5]=1; c[a_r>0.5]=2; return c
C=cls(W)
bm=bmesh.new(); bm.from_mesh(me)
print("verts before weld",len(bm.verts)); bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-5); print("after",len(bm.verts))
bm.to_mesh(me); me.update(); bm.free()
W=weights(); C=cls(W)
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
pre_bnd={e.index for e in bm.edges if e.is_boundary}
uvl=bm.loops.layers.uv.active
# strip faces: span arm class and another class, below the shoulder
strip=[f for f in bm.faces if len({C[v.index] for v in f.verts})>1 and f.calc_center_median().z<ZSH]
print("strip faces",len(strip))
# remember a uv per vertex (from any face) before deleting
vuv={}
for f in bm.faces:
    for l in f.loops: vuv.setdefault(l.vert.index,l[uvl].uv.copy())
strip_e={e for f in strip for e in f.edges if e.index not in pre_bnd}
bmesh.ops.delete(bm,geom=strip,context="FACES_ONLY")
bm.verts.ensure_lookup_table()
bnd=[e for e in bm.edges if e.is_boundary and e in strip_e]
adj=defaultdict(list)
for e in bnd:
    a,b=e.verts; adj[a].append(b); adj[b].append(a)
seen=set(); loops=[]
for e in bnd:
    if e in seen: continue
    # walk
    a,b=e.verts; path=[a,b]; seen.add(e)
    while True:
        cur,prev=path[-1],path[-2]
        nxt=[n for n in adj[cur] if n is not prev and bm.edges.get((cur,n)) not in seen]
        if not nxt: break
        n=nxt[0]; seen.add(bm.edges.get((cur,n)))
        if n is path[0]: break
        path.append(n)
    loops.append(path)
print("hole loops",len(loops),sorted(len(p) for p in loops)[-8:])
newf=[]
def zip_run(run):
    i,j=0,len(run)-1; fs=[]
    while j-i>=2:
        for tri in ((run[i],run[i+1],run[j]),(run[i+1],run[j-1],run[j])):
            if len(set(tri))==3:
                try: fs.append(bm.faces.new(tri))
                except ValueError: pass
        i+=1; j-=1
    return fs
for p in loops:
    if len(p)<3: continue
    if len(p)<4: 
        try: newf.append(bm.faces.new(p)) 
        except ValueError: pass
        continue
    c=[C[v.index] for v in p]
    if len(set(c))==1:
        newf+=zip_run(p+[p[0]][:0]); continue
    # rotate so a class change sits at index 0
    k=next(i for i in range(len(p)) if c[i]!=c[i-1]); p=p[k:]+p[:k]; c=c[k:]+c[:k]
    runs=[]; s=0
    for i in range(1,len(p)+1):
        if i==len(p) or c[i]!=c[s]: runs.append(p[s:i]); s=i
    for r in runs:
        if len(r)>=3: newf+=zip_run(r)
print("new faces",len(newf))
left=[e for e in bm.edges if e.is_boundary and e in strip_e]
print("open edges after zip",len(left))
r=bmesh.ops.holes_fill(bm,edges=left,sides=0); newf+=r["faces"]
tf=bmesh.ops.triangulate(bm,faces=r["faces"]); newf=[f for f in newf if f.is_valid]+tf["faces"]
print("open edges after fill",sum(1 for e in bm.edges if e.is_boundary and e.is_valid))
# skin patch: map new faces onto a plain belly patch of the texture at the belly's texel density
bm.verts.ensure_lookup_table()
import mathutils
bel=min((v for v in bm.verts if C[v.index]==0 if v.index<len(C)),key=lambda v:(v.co-mathutils.Vector((0,-0.45,1.15))).length)
bf=bel.link_faces[0]; bl=[l for l in bf.loops if l.vert==bel][0]
ul=[];wl=[]
for f in bel.link_faces:
    for e in f.edges:
        a,b=e.verts; la=[l for l in f.loops if l.vert==a][0][uvl].uv; lb=[l for l in f.loops if l.vert==b][0][uvl].uv
        ul.append((la-lb).length); wl.append((a.co-b.co).length)
dens=sum(ul)/max(sum(wl),1e-6); ub=bl[uvl].uv.copy(); print("belly uv",tuple(ub),"density",round(dens,3))
for f in newf:
    f.smooth=True
    if body.data.materials: f.material_index=0
    n=f.normal; ax=max(range(3),key=lambda i:abs(n[i])); p=[i for i in range(3) if i!=ax]
    c0=f.calc_center_median()
    for l in f.loops:
        dv=l.vert.co
        l[uvl].uv=(ub.x+(dv[p[0]]-c0[p[0]])*dens, ub.y+(dv[p[1]]-c0[p[1]])*dens)
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
bm.to_mesh(me); bm.free(); me.update()
# reweight: no cross weights below the shoulder, smooth within a class
W=weights(); co=np.array([v.co[:] for v in me.vertices]); C=cls(W)
for s,ci in (("arm_l",1),("arm_r",2)):
    idx=[i for i in fam if fam[i]==s]; other=[i for i in range(NG) if fam[i]!=s]
    low=co[:,2]<ZSH
    m=(C==ci)&low; W[np.ix_(m,other)]=0
    m=(C!=ci)&low; W[np.ix_(m,idx)]=0
ed=np.array([e.vertices[:] for e in me.edges])
same=(C[ed[:,0]]==C[ed[:,1]])|((co[ed[:,0],2]>ZSH)&(co[ed[:,1],2]>ZSH))
ed=ed[same]; deg=np.bincount(ed.ravel(),minlength=len(co)).astype(float)
for _ in range(2):
    acc=np.zeros_like(W); np.add.at(acc,ed[:,0],W[ed[:,1]]); np.add.at(acc,ed[:,1],W[ed[:,0]])
    W=np.where(deg[:,None]>0,0.5*W+0.5*acc/np.maximum(deg,1)[:,None],W)
top=np.argsort(-W,axis=1)[:,4:]; np.put_along_axis(W,top,0,axis=1); W[W<0.02]=0
W/=np.maximum(W.sum(1,keepdims=True),1e-6)
for g in body.vertex_groups: g.remove(list(range(len(co))))
for gi in range(NG):
    for vi in np.where(W[:,gi]>0)[0]: body.vertex_groups[gi].add([int(vi)],float(W[vi,gi]),"REPLACE")
print("unweighted",int((W.sum(1)==0).sum()))
# measure stretch
ed=np.array([e.vertices[:] for e in me.edges]); L0=np.linalg.norm(co[ed[:,0]]-co[ed[:,1]],axis=1)+1e-6
for a in bpy.data.actions:
    arm.animation_data.action=a; worst=0; n3=0
    for f in np.linspace(*a.frame_range,12):
        bpy.context.scene.frame_set(int(f)); dg=bpy.context.evaluated_depsgraph_get(); ev=body.evaluated_get(dg); m=ev.to_mesh()
        c=np.array([v.co[:] for v in m.vertices]); ev.to_mesh_clear()
        r=np.linalg.norm(c[ed[:,0]]-c[ed[:,1]],axis=1)/L0; worst=max(worst,r.max()); n3=max(n3,(r>3).sum())
    print("CLIP",a.name,"max %.1f  edges>3x %d"%(worst,n3))
tris=sum(len(p.vertices)-2 for o in bpy.data.objects if o.type=="MESH" for p in o.data.polygons)
print("TRIS",tris)
bpy.ops.export_scene.gltf(filepath=OUT,export_format="GLB",export_animations=True,export_image_format="JPEG",export_jpeg_quality=74,export_apply=False)
