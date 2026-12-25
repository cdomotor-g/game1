import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="/home/user/game1/docs/world/models/animals/barrow-troll.glb")
o=bpy.data.objects["barrow_troll"]; me=o.data
arm=o.parent
me.calc_loop_triangles()
nv=len(me.vertices); co=np.array([v.co[:] for v in me.vertices],np.float32)
G=[g.name for g in o.vertex_groups]
W=np.zeros((nv,len(G)),np.float32)
for v in me.vertices:
    for g in v.groups: W[v.index,g.group]=g.weight
tris=np.array([t.vertices[:] for t in me.loop_triangles],np.int32)
tl=np.array([t.loops[:] for t in me.loop_triangles],np.int32)
mat=np.array([t.material_index for t in me.loop_triangles],np.int32)
uv=np.array([d.uv[:] for d in me.uv_layers.active.data],np.float32)
tuv=uv[tl]
bones=[b.name for b in arm.data.bones]
bh=np.array([b.head_local[:] for b in arm.data.bones],np.float32); bt=np.array([b.tail_local[:] for b in arm.data.bones],np.float32)
bp=np.array([bones.index(b.parent.name) if b.parent else -1 for b in arm.data.bones])
np.savez("live.npz",co=co,W=W,G=np.array(G),tris=tris,tuv=tuv,mat=mat,bones=np.array(bones),bh=bh,bt=bt,bp=bp, mw=np.array(o.matrix_world), amw=np.array(arm.matrix_world))
for img in bpy.data.images:
    if img.size[0]>0:
        img.filepath_raw=f"/tmp/rb/{img.name}.png"; img.file_format="PNG"; img.save()
print("ok",nv,len(tris), arm.name, [a.name for a in bpy.data.actions], arm.animation_data.action if arm.animation_data else None)
