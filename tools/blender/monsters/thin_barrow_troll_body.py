"""Thin the barrow troll's plain body: python thin_barrow_troll_body.py <body.npz> <mid.npz> <low.npz> [triangles]
Writes a 90,000 triangle copy (kept if newer than the body) and a light one, with most of the light one's
triangles spent on the face, ears, hands and feet. Needs bpy. Step 2 of 3: build, thin, rig."""
import bpy,sys,time,numpy as np
BODY,MID,LOW=sys.argv[1:4]; tgt=int(sys.argv[4]) if len(sys.argv)>4 else 8000
z=np.load(BODY); V,F=z["V"],z["F"]
bpy.ops.wm.read_factory_settings(use_empty=True)
def mk(V,F):
    me=bpy.data.meshes.new("t"); me.vertices.add(len(V)); me.vertices.foreach_set("co",V.ravel()); me.loops.add(len(F)*3); me.loops.foreach_set("vertex_index",F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start",np.arange(len(F))*3); me.update(calc_edges=True); return me
t0=time.time(); o=bpy.data.objects.new("t",mk(V,F)); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active=o
def dec(r,vg=None,f=1,sym=False):
    m=o.modifiers.new("d","DECIMATE"); m.ratio=r; m.use_symmetry=sym; m.symmetry_axis="X"
    if vg: m.vertex_group=vg; m.vertex_group_factor=f; m.invert_vertex_group=False
    bpy.ops.object.modifier_apply(modifier="d")
import os
if os.path.exists(MID) and os.path.getmtime(MID)>os.path.getmtime(BODY):
    z=np.load(MID); o.data=mk(z["V"],z["F"])
else:
    dec(90000/len(F)); m=o.data; q=np.empty(len(m.vertices)*3,np.float32); m.vertices.foreach_get("co",q); np.savez(MID,V=q.reshape(-1,3),F=np.array([p.vertices[:] for p in m.polygons],np.int32))
print("pre",len(o.data.polygons),time.time()-t0)
me=o.data; P=np.empty(len(me.vertices)*3); me.vertices.foreach_get("co",P); P=P.reshape(-1,3); x,y,h=abs(P[:,0]),P[:,1],P[:,2]
w=np.full(len(P),.0)
w[(h>2.03)&(y<-.15)&(x<.21)]=.72; w[(x>.17)&(x<.33)&(y<.12)&(y>-.14)&(h>2.26)]=.70
w[(x>.5)&(h<.93)&(h>.4)]=.42; w[(h<.17)&(y<.0)]=.52; w[(x<.14)&(h>2.13)&(h<2.42)&(y<-.24)]=.86
g=o.vertex_groups.new(name="k")
for v in np.unique(w): g.add(np.where(w==v)[0].tolist(),1-float(v),"REPLACE")
dec(tgt/len(me.polygons),"k",1.0,True); me=o.data
P=np.empty(len(me.vertices)*3); me.vertices.foreach_get("co",P); T=np.array([p.vertices[:] for p in me.polygons if len(p.vertices)==3]); print(len(me.polygons),len(T),time.time()-t0)
np.savez(LOW,V=P.reshape(-1,3).astype(np.float32),F=T.astype(np.int32))
c=P.reshape(-1,3)[T].mean(1); print("face",((c[:,2]>2.03)&(c[:,1]<-.15)&(abs(c[:,0])<.21)).sum(),"hands",((abs(c[:,0])>.5)&(c[:,2]<.95)&(c[:,2]>.4)).sum(),"feet",(c[:,2]<.17).sum())
