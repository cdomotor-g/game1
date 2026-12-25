import os
import bpy, sys, math, json, mathutils
a=sys.argv[sys.argv.index("--")+1:]; glb,out,mode=a[0],a[1],a[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
for o in list(bpy.data.objects):
    if o.name.startswith("Icosphere"): bpy.data.objects.remove(o)
sc=bpy.context.scene; sc.render.engine="CYCLES"; sc.cycles.device="CPU"; sc.cycles.samples=12; sc.cycles.use_denoising=True
sc.render.resolution_x=360; sc.render.resolution_y=440; sc.view_settings.view_transform="Standard"
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; nt=w.node_tree; N=nt.nodes
tc=N.new("ShaderNodeTexCoord"); sep=N.new("ShaderNodeSeparateXYZ"); mr=N.new("ShaderNodeMapRange"); mr.inputs[1].default_value=-1; mr.inputs[2].default_value=1
mx=N.new("ShaderNodeMix"); mx.data_type="RGBA"; mx.inputs[6].default_value=(0x44/255,0x40/255,0x33/255,1); mx.inputs[7].default_value=(1,1,1,1)
bg=N["Background"]; bg.inputs[1].default_value=0.75
L=nt.links; L.new(tc.outputs["Generated"],sep.inputs[0]); L.new(sep.outputs[2],mr.inputs[0]); L.new(mr.outputs[0],mx.inputs[0]); L.new(mx.outputs[2],bg.inputs[0])
sd=bpy.data.lights.new("s","SUN"); sd.energy=2.2; so=bpy.data.objects.new("s",sd); sc.collection.objects.link(so)
d=mathutils.Vector((30,-20,60)).normalized(); so.rotation_euler=d.to_track_quat('Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=12); g=bpy.context.object; m=bpy.data.materials.new("g"); m.use_nodes=True
m.node_tree.nodes["Principled BSDF"].inputs[0].default_value=(0.36,0.33,0.25,1); g.data.materials.append(m)
cd=bpy.data.cameras.new("c"); cd.type="ORTHO"; cd.ortho_scale=3.5; cam=bpy.data.objects.new("c",cd); sc.collection.objects.link(cam); sc.camera=cam
arm=[o for o in bpy.data.objects if o.type=="ARMATURE"][0]
V={"under":(2.4,-1.6,0.55),"front":(0,-8,1.35),"side":(8,0,1.35),"back":(0,8,1.35),"q":(5.6,-5.6,1.6)}
def look(v):
    cam.location=V[v]; tgt=mathutils.Vector((0.45,0,1.85)) if v=="under" else mathutils.Vector((0,0,1.35)); cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
def hand_z(act,f):
    arm.animation_data.action=act; sc.frame_set(f)
    return max((arm.matrix_world@arm.pose.bones[b].head).z for b in ("hand_l","hand_r"))
if mode=="set":
    plan={}
    for act in bpy.data.actions:
        fs=range(int(act.frame_range[0]),int(act.frame_range[1])+1)
        zs=[(hand_z(act,f),f) for f in fs]; plan[act.name]=(max(zs)[1],min(zs)[1])
    json.dump(plan,open(out+"-plan.json","w"))
    only=os.environ.get("ONLY")
    for act in bpy.data.actions:
        if only and act.name not in only.split(","): continue
        for tag,f in zip(("high","low"),plan[act.name]):
            arm.animation_data.action=act; sc.frame_set(f)
            for v in ("front","side","back")+(("under",) if tag=="high" else ()):
                look(v); sc.render.filepath=f"{out}-{act.name}-{tag}-{v}.png"; bpy.ops.render.render(write_still=True)
elif mode=="video":
    sc.render.resolution_x=400; sc.render.resolution_y=480; sc.cycles.samples=8
    act=bpy.data.actions["Attack"]; arm.animation_data.action=act; look("q")
    for f in range(int(act.frame_range[0]),int(act.frame_range[1])+1):
        sc.frame_set(f); sc.render.filepath=f"{out}-vid-{f:03d}.png"; bpy.ops.render.render(write_still=True)
