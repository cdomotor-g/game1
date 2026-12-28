"""Put the game's skeleton and the seven troll moves into the sculpted body.

    python rig_barrow_troll_body.py <body.npz> <mid.npz> <mesh.npz> <moves.glb> <out.glb>

body.npz is what build_barrow_troll_body.py wrote (its fields beside it), mid.npz a
~90,000 triangle copy the weights are worked out on, mesh.npz the one that is rigged,
and moves.glb the troll whose bone names and clips are carried over. Only turns are
carried over, as the change from each skeleton's own rest, so nothing of the old
troll's shape comes with them; the fingers have a curl of their own, and the hips are
set each frame so the soles stand on the same height the old ones did."""
import json, struct, bpy, sys, os, math, numpy as np
import igl, scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
from mathutils import Matrix, Vector, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_barrow_troll_body import J, FING, LO
a = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
body, mid, mesh, moves, out = a
A = lambda p: np.array(p, float)
ss = lambda lo, hi, x: (lambda t: t*t*(3-2*t))(np.clip((x-lo)/(hi-lo), 0, 1))
bl = lambda p, s=1: Vector((s*p[0], -p[1], p[2]))

# ---- where every bone starts and ends -------------------------------------
H, T, PAR = {}, {}, {}
def bone(n, h, t, par): H[n], T[n], PAR[n] = h, t, par
bone("pelvis", J["pelvis"], J["spine_01"], "root"); bone("spine_01", J["spine_01"], J["spine_02"], "pelvis")
bone("spine_02", J["spine_02"], J["spine_03"], "spine_01"); bone("spine_03", J["spine_03"], J["neck_01"], "spine_02")
bone("neck_01", J["neck_01"], J["Head"], "spine_03"); bone("Head", J["Head"], J["head_leaf"], "neck_01")
bone("clavicle", J["clavicle_l"], J["upperarm_l"], "spine_03"); bone("upperarm", J["upperarm_l"], J["lowerarm_l"], "clavicle")
bone("lowerarm", J["lowerarm_l"], J["hand_l"], "upperarm"); bone("hand", J["hand_l"], tuple(A(J["hand_l"])+A((.03,.0,-.17))), "lowerarm")
for f, P in FING.items():
    for i in range(3): bone(f"{f}_0{i+1}", P[i], P[i+1], "hand" if i == 0 else f"{f}_0{i}")
    bone(f"{f}_04_leaf", P[3], tuple(A(P[3])*1.5 - A(P[2])*.5), f"{f}_03")
bone("thigh", J["thigh_l"], J["calf_l"], "pelvis"); bone("calf", J["calf_l"], J["foot_l"], "thigh")
bone("foot", J["foot_l"], J["ball_l"], "calf"); bone("ball", J["ball_l"], J["ball_leaf_l"], "foot")
bone("ball_leaf", J["ball_leaf_l"], tuple(A(J["ball_leaf_l"])+A((.03,.1,0))), "ball")
MID = {"pelvis","spine_01","spine_02","spine_03","neck_01","Head"}
nm = lambda n, s: n if n in MID or n == "root" else n + ("_l" if s > 0 else "_r")

# ---- weights, worked out once on the left half's geometry, mirrored --------
z = np.load(mid); V, F = z["V"].astype(float), z["F"].astype(np.int64)
P = np.c_[abs(V[:,0]), -V[:,1], V[:,2]]                       # x, forward, up
fld = {k: np.load(body[:-4]+f"_{k}.npy") for k in ("t","a","l","hd")}
from scipy.ndimage import map_coordinates
g = ((P - A(LO))/.008).T
fv = {k: map_coordinates(v.astype(np.float32), g, order=1, mode="nearest") for k, v in fld.items()}
def along(n):                                                 # 0 at the bone's start, 1 at its end
    h, t = A(H[n]), A(T[n]); d = t-h; return ((P-h)@d)/(d@d)
def seg(p, q):
    p, q = A(p), A(q); d = q-p; k = np.clip(((P-p)@d)/(d@d), 0, 1); return np.linalg.norm(P-p-k[:,None]*d, axis=1)
lab = np.full(len(P), "", object)
zz = P[:,2]
lab[:] = np.select([zz<1.20, zz<1.46, zz<1.74], ["pelvis","spine_01","spine_02"], "spine_03")
neck = (fv["hd"] < fv["t"]) | ((zz > 2.12) & (P[:,0] < .30) & (P[:,1] > -.02)); lab[neck] = "neck_01"
lab[neck & ((zz > 2.20) | (P[:,1] > .16))] = "Head"
leg = (fv["l"] < fv["t"] + .010) & (zz < 1.10) & (P[:,0] > .02) & (fv["l"] < fv["a"]); lab[leg] = "thigh"
lab[leg & (along("calf") > 0)] = "calf"; lab[leg & (zz < .155)] = "foot"
lab[leg & (zz < .155) & (((P-A(J["ball_l"]))@(A(J["ball_leaf_l"])-A(J["ball_l"]))) > -.004)] = "ball"
arm = (fv["a"] < fv["t"]) & (fv["a"] < fv["l"]) & (zz < 2.30) & (zz > .36) & (P[:,0] > .30); up = along("upperarm")
lab[arm & (up <= .0)] = "clavicle"; lab[arm & (up > .0)] = "upperarm"
lab[(~arm) & (~neck) & (zz > 1.95) & (P[:,0] > .30)] = "clavicle"
lab[arm & (up > .97) & (along("lowerarm") > 0)] = "lowerarm"
low = arm & (along("lowerarm") > 1.0) & (zz < 1.02); lab[low] = "hand"
fd = {f: np.min([seg(Q[i],Q[i+1]) - .045 for i in range(3)], axis=0) for f, Q in FING.items()}
fs = list(fd); D = np.array([fd[f] for f in fs]); w = D.argmin(0)
for k, f in enumerate(fs):
    m = low | (arm & (zz < 1.0)); m = m & (w == k) & (D[k] < .05)
    for i in (1,2,3):
        lab[m & (along(f"{f}_0{i}") > (.10 if i == 1 else 0))] = f"{f}_0{i}"
names = [n for n in H if "leaf" not in n]; W0 = np.array([lab == n for n in names], float).T
side = (V[:,0] > 0).astype(float)
L = -igl.cotmatrix(V, F); M = igl.massmatrix(V, F, igl.MASSMATRIX_TYPE_VORONOI)
def spread(W, s):                                             # heat along the skin, so an arm never warms the belly beside it
    lu = splu((M + s*s*L).tocsc()); return np.clip(lu.solve(M @ W), 0, None)
allw = np.zeros((len(V), 0)); order = []
cols = []
for j, n in enumerate(names):
    if n in MID: cols.append(W0[:,j]); order.append(n)
    else: cols.append(W0[:,j]*side); order.append(nm(n,1)); cols.append(W0[:,j]*(1-side)); order.append(nm(n,-1))
W = np.array(cols).T
wide, big, small, tiny = spread(W, .17), spread(W, .115), spread(W, .055), spread(W, .012)
hz = np.linalg.norm(P - A(J["upperarm_l"]), axis=1); th = np.linalg.norm(P - A(J["thigh_l"]), axis=1)
b = np.maximum.reduce([1-ss(.36,.62,hz), 1-ss(.25,.45,th), ((~arm)&(~leg)&(zz<2.15)).astype(float)])
t_ = np.maximum(ss(1.0,.90,zz)*0 + (1-ss(.86,.97,zz))*arm, (1-ss(.10,.20,zz))*leg)
pit = 1-ss(.12,.26, np.linalg.norm((P - A((.47,-.10,1.72)))*A((1,.75,1)), axis=1)); big = big*(1-pit)[:,None] + wide*pit[:,None]   # softest round the armpit
W = big*b[:,None] + small*(1-b)[:,None]; W = W*(1-t_[:,None]) + tiny*t_[:,None]
print("weights", W.shape, "heaviest share median", np.median(W.max(1)/W.sum(1)).round(3))

# ---- old troll: rest and moves ---------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=moves)
sc = bpy.context.scene; old = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
osk = [o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == old]
feet = {}; clips = {}; REST = {b.name: b.matrix_local.copy() for b in old.data.bones}
ORDER = [b.name for b in old.data.bones]; OPAR = {b.name: (b.parent.name if b.parent else None) for b in old.data.bones}
def low_z(obs):                                              # the lowest point of the feet
    dg = bpy.context.evaluated_depsgraph_get(); zs = []
    for o in obs:
        if o.name not in feet:
            gi = {g.index for g in o.vertex_groups if g.name.startswith(("foot","ball"))}
            feet[o.name] = np.array([any(g.group in gi and g.weight > .6 for g in v.groups) for v in o.data.vertices])
        if not feet[o.name].any(): continue
        e = o.evaluated_get(dg); m = e.to_mesh(); q = np.empty(len(m.vertices)*3, np.float32); m.vertices.foreach_get("co", q); q = q.reshape(-1,3)
        R = np.array(o.matrix_world); zs.append((q[feet[o.name]]@R[2,:3]+R[2,3]).min()); e.to_mesh_clear()
    return min(zs)
for act in list(bpy.data.actions):
    old.animation_data.action = act
    if hasattr(old.animation_data, "action_slot") and act.slots: old.animation_data.action_slot = act.slots[0]
    fr = []
    for f in range(int(act.frame_range[0]), int(act.frame_range[1])+1):
        sc.frame_set(f); fr.append(({b.name: b.matrix.copy() for b in old.pose.bones}, low_z(osk)))
    clips[act.name.split(".")[0]] = fr
floor0 = float(clips["Idle_Loop"][0][1]); print("old lowest", {k: (round(float(min(z for _, z in v)),3), round(float(max(z for _, z in v)),3)) for k, v in clips.items()}); print("clips", {k: len(v) for k, v in clips.items()}, "old sole", round(floor0,3))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for x in list(bpy.data.actions): bpy.data.actions.remove(x)

# ---- new skeleton ------------------------------------------------------------
ad = bpy.data.armatures.new("Armature"); ar = bpy.data.objects.new("Armature", ad); sc.collection.objects.link(ar)
bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode="EDIT"); eb = ad.edit_bones
r = eb.new("root"); r.head = (0,0,0); r.tail = (0,1.0,0)
for n in ORDER:
    if n == "root": continue
    k = n[:-2] if n[-2:] in ("_l","_r") else n; s = -1 if n.endswith("_r") else 1
    b_ = eb.new(n); b_.head = bl(H[k], s); b_.tail = bl(T[k], s); b_.parent = eb[OPAR[n]]; b_.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT"); assert [b.name for b in ad.bones].sort() == ORDER.copy().sort() and len(ad.bones) == 65
NR = {b.name: b.matrix_local.copy() for b in ad.bones}

# ---- the skin ------------------------------------------------------------------
q = np.load(mesh); MV, MF = q["V"], q["F"]
me = bpy.data.meshes.new("barrow-troll"); me.vertices.add(len(MV)); me.vertices.foreach_set("co", MV.astype(np.float32).ravel()); me.loops.add(len(MF)*3)
me.loops.foreach_set("vertex_index", MF.astype(np.int32).ravel()); me.polygons.add(len(MF)); me.polygons.foreach_set("loop_start", np.arange(len(MF))*3); me.update(calc_edges=True); me.shade_smooth()
sk = bpy.data.objects.new("barrow-troll", me); sc.collection.objects.link(sk); sk.parent = ar; feet.clear()
DR = "UV" in q.files                                        # dressed: unwrapped, with an atlas, a bump picture and the see-through cards
if DR:
    base = mesh[:-4]; uvl = me.uv_layers.new(name="UVMap"); uvl.data.foreach_set("uv", q["UV"].astype(np.float32).ravel())
    from PIL import Image as PI
    for n_, ql in (("colour", 86), ("bump", 72)):
        if os.path.exists(f"{base}_{n_}.png"): PI.open(f"{base}_{n_}.png").convert("RGB").save(f"{base}_{n_}.jpg", quality=ql, subsampling=2)
    for o_ in list(bpy.data.materials): o_.name = "old"                    # the live troll's own, whose moves are borrowed
    for n_ in ("atlas", "sapling") if (q["mat"] == 1).any() else ("atlas",):
        mt = bpy.data.materials.new(n_); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = .94; bs.inputs["Metallic"].default_value = 0
        im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(os.path.abspath(f"{base}_colour.jpg" if n_ == "atlas" else f"{base}_cut.png")); nt.links.new(im.outputs[0], bs.inputs["Base Color"])
        if n_ == "atlas" and not os.path.exists(f"{base}_bump.png"): mt.use_backface_culling = False
        elif n_ == "atlas":
            b2 = nt.nodes.new("ShaderNodeTexImage"); b2.image = bpy.data.images.load(os.path.abspath(f"{base}_bump.jpg")); b2.image.colorspace_settings.name = "Non-Color"
            nm_ = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(b2.outputs[0], nm_.inputs["Color"]); nt.links.new(nm_.outputs[0], bs.inputs["Normal"]); mt.use_backface_culling = False
        else:
            gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .42; nt.links.new(im.outputs[1], gt.inputs[0]); nt.links.new(gt.outputs[0], bs.inputs["Alpha"]); mt.use_backface_culling = True
        me.materials.append(mt)
    me.polygons.foreach_set("material_index", q["mat"].astype(np.int32)); me.update()
mt = bpy.data.materials.new("plain"); mt.use_nodes = True; bs = mt.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = (.30,.235,.13,1); bs.inputs["Roughness"].default_value = .9; 
if not DR: me.materials.append(mt)
# what hangs on him moves with the skin it grows from
d, ix = cKDTree(V).query(q["WP"] if DR else MV, k=4); kk = 1/(d+1e-4); kk /= kk.sum(1)[:,None]; w = (W[ix]*kk[:,:,None]).sum(1)
w /= w.sum(1)[:,None]; w = np.clip(w - np.sort(w, 1)[:,-5][:,None], 0, None)     # the fifth bone's share taken off all: four bones a point, and no jump where the four change
top = np.argsort(-w, 1)[:,:4]; keep = np.zeros_like(w); np.put_along_axis(keep, top, np.take_along_axis(w, top, 1), 1); keep[keep < .01*keep.max(1)[:,None]] = 0; keep /= keep.sum(1)[:,None]
for j, n in enumerate(order):
    vg = sk.vertex_groups.new(name=n)
    for i in np.where(keep[:,j] > 0)[0]: vg.add([int(i)], float(keep[i,j]), "REPLACE")
if DR: me.normals_split_custom_set_from_vertices(q["N"].tolist())
elif len(MV) < 20000:                                         # the light copy is shaded by the full shape's own slopes
    z = np.load(body); BV, BF = z["V"].astype(float), z["F"]; n = np.cross(BV[BF[:,1]]-BV[BF[:,0]], BV[BF[:,2]]-BV[BF[:,0]]); vn = np.zeros_like(BV)
    for i in range(3): np.add.at(vn, BF[:,i], n)
    _, i8 = cKDTree(BV).query(MV, k=12); nn = vn[i8]; nn /= np.linalg.norm(nn, axis=2)[:,:,None]+1e-12; nn = nn.sum(1); nn /= np.linalg.norm(nn, axis=1)[:,None]
    f0 = np.cross(MV[MF[:,1]]-MV[MF[:,0]], MV[MF[:,2]]-MV[MF[:,0]]); o_ = np.zeros_like(MV)
    for i in range(3): np.add.at(o_, MF[:,i], f0)
    if (o_*nn).sum() < 0: nn = -nn
    me.normals_split_custom_set_from_vertices(nn.tolist())
md = sk.modifiers.new("Armature", "ARMATURE"); md.object = ar

# ---- the moves -------------------------------------------------------------------
SC = J["pelvis"][2]/REST["pelvis"].translation.z
CURL = {"Attack": (.12,.55), "Sword_Attack": (.55,.35), "Death": (.10,-.05), "Hit": (.12,.30), "Idle_Loop": (.06,.05), "Walk_Loop": (.10,.06), "Jog_Fwd_Loop": (.30,.08)}
STAND = {"Idle_Loop", "Attack", "Hit"}                       # both feet stay flat on the ground all through these
def plant(X):
    # hips low enough to reach, then each leg bent to put its sole flat where it already stands
    for s in ("_l","_r"):
        l1 = (NR["calf"+s].translation-NR["thigh"+s].translation).length; l2 = (NR["foot"+s].translation-NR["calf"+s].translation).length
        h, k, f = (X[n+s].translation.copy() for n in ("thigh","calf","foot"))
        tz = NR["foot"+s].translation.z; goal = Vector((f.x, f.y, tz)); d = goal-h; far = min(d.length, (l1+l2)*.997); d.normalize(); goal = h+d*far
        c = (l1*l1+far*far-l2*l2)/(2*l1*far); out = (k-h) - d*((k-h)@d); fwd = X["foot"+s].to_3x3() @ NR["foot"+s].to_3x3().inverted() @ Vector((0,-1,0))
        if out.length < .02: out = fwd - d*(fwd@d)
        kn = h + d*(l1*c) + out.normalized()*(l1*math.sqrt(max(0,1-c*c)))
        for n, a0, a1, b0, b1 in (("thigh",h,k,h,kn),("calf",k,f,kn,goal)):
            q_ = (a1-a0).rotation_difference(b1-b0); X[n+s] = Matrix.Translation(b0) @ (q_.to_matrix() @ X[n+s].to_3x3()).to_4x4()
        yaw = Matrix.Rotation(math.atan2(fwd.x, -fwd.y), 3, "Z"); X["foot"+s] = Matrix.Translation(goal) @ (yaw @ NR["foot"+s].to_3x3()).to_4x4()
        for n in ("ball","ball_leaf"):
            X[n+s] = Matrix.Translation(goal + yaw @ (NR[n+s].translation-NR["foot"+s].translation)) @ (yaw @ NR[n+s].to_3x3()).to_4x4()
ar.animation_data_create(); worst = {}; tops = {}; BACK = {}; REACH = 1.55
for cn, fr in clips.items():
    act = bpy.data.actions.new(cn); ar.animation_data.action = act; N = len(fr); prev = {}
    for i, (pose, lz) in enumerate(fr):
        X = {"root": NR["root"].copy()}; ph = i/(N-1); c0, c1 = CURL[cn]; cu = c0 + c1*math.sin(math.pi*ph)**2
        for n in ORDER:
            if n == "root": continue
            R = NR[n].to_3x3(); pa = PAR_ = OPAR[n]
            loc = X[pa] @ (NR[pa].inverted() @ NR[n].translation)
            fing = n.split("_")[0] in FING
            if fing:
                f = n.split("_")[0]; s = -1 if n.endswith("_r") else 1
                ax = Vector((0, s, 0)) if f != "thumb" else Vector((s*.7, s*.35 , -.5)).normalized()     # fingers close towards the palm
                turn = Matrix.Rotation(cu*(.8 if f == "thumb" else 1), 3, ax)
                world = (X[pa].to_3x3() @ NR[pa].to_3x3().inverted()) @ turn
            else: world = pose[n].to_3x3() @ REST[n].to_3x3().inverted()
            if n.startswith("clavicle"):                 # a raised arm lifts its shoulder with it, so the armpit never folds
                u = "upperarm" + n[-2:]; d0 = (NR["lowerarm"+n[-2:]].translation - NR[u].translation).normalized()
                d1 = pose[u].to_3x3() @ REST[u].to_3x3().inverted() @ d0; d0 = X[pa].to_3x3() @ NR[pa].to_3x3().inverted() @ d0
                q_ = d0.rotation_difference(d1); over = max(0, q_.angle - REACH); big_ = over - over/(1+over*1.6); tops[cn] = max(tops.get(cn, 0), q_.angle)
                BACK[n[-2:]] = Matrix.Rotation(-big_, 3, q_.axis) if big_ > 1e-4 else Matrix.Identity(3)     # past there the skin of so broad an armpit tears, so the whole arm is let down a little
                k_ = min((q_.angle-big_)*.30, .66)
                if q_.angle > 1e-3: world = Matrix.Rotation(k_*float(ss(.5,1.3,q_.angle)), 3, q_.axis) @ X[pa].to_3x3() @ NR[pa].to_3x3().inverted()
                else: world = X[pa].to_3x3() @ NR[pa].to_3x3().inverted()
            if n[:-2] in ("upperarm","lowerarm","hand"): world = BACK[n[-2:]] @ world
            if n == "pelvis": loc = NR[n].translation + (pose[n].translation - REST[n].translation)*SC
            X[n] = Matrix.Translation(loc) @ (world @ R).to_4x4()
        if cn in STAND:
            up_ = min(NR["foot"+s].translation.z - X["foot"+s].translation.z for s in ("_l","_r"))
            for n in ORDER:
                if n != "root": X[n].translation.z += up_ - .012
            plant(X)
        for n in ORDER:
            pb = ar.pose.bones[n]; pa = OPAR[n]
            basis = NR[n].inverted() @ X[n] if pa is None else (NR[pa].inverted() @ NR[n]).inverted() @ (X[pa].inverted() @ X[n])
            pb.rotation_mode = "QUATERNION"; qn = basis.to_quaternion()
            if n in prev and prev[n].dot(qn) < 0: qn.negate()
            prev[n] = qn; pb.rotation_quaternion = qn; pb.location = basis.translation if n in ("root","pelvis") else (0,0,0)
        bpy.context.view_layer.update(); me_low = low_z([sk]); want = max(0, lz - floor0)*SC
        pb = ar.pose.bones["pelvis"]; pb.location += (0 if cn in STAND else 1)*(NR["pelvis"].to_3x3().inverted() @ Vector((0,0,want-me_low)))
        worst[cn] = max(worst.get(cn, 0), abs(want-me_low))
        for n in ORDER:
            ar.pose.bones[n].keyframe_insert("rotation_quaternion", frame=i)
            if n == "pelvis": ar.pose.bones[n].keyframe_insert("location", frame=i)
    act.use_fake_user = True
print("hips moved to keep the soles down, most per clip", {k: round(v,3) for k, v in worst.items()})
print("arm lifted, degrees", {k: round(math.degrees(v)) for k, v in tops.items()})
ar.animation_data.action = bpy.data.actions["Idle_Loop"]; sc.frame_set(0)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_animation_mode="ACTIONS", export_force_sampling=True, export_yup=True, export_image_format="AUTO", export_tangents=False)
def slim(path):
    """The same model in fewer bytes: weights as bytes, and no track for a bone that never leaves its rest."""
    d = open(path, "rb").read(); n = struct.unpack("<I", d[12:16])[0]; j = json.loads(d[20:20+n]); B = d[28+n:]; bv, ac = j["bufferViews"], j["accessors"]; new = {}
    raw = lambda i: B[bv[i].get("byteOffset",0):bv[i].get("byteOffset",0)+bv[i]["byteLength"]]
    for m in j["meshes"]:
        for q in m["primitives"]:
            a = ac[q["attributes"]["WEIGHTS_0"]]; w = np.frombuffer(raw(a["bufferView"]), np.float32).reshape(-1,4); w = w/w.sum(1)[:,None]*255; f = np.floor(w).astype(int); o = np.argsort(f-w, axis=1); need = 255-f.sum(1)
            for k in range(4): f[np.arange(len(f)), o[:,k]] += (need > k)
            assert (f.sum(1) == 255).all(); new[a["bufferView"]] = f.astype(np.uint8).tobytes(); a["componentType"] = 5121; a["normalized"] = True; a.pop("min", 0); a.pop("max", 0)
    for an in j["animations"]:
        keep = []
        for c in an["channels"]:
            v = ac[an["samplers"][c["sampler"]]["output"]]; k = {"VEC3":3,"VEC4":4}[v["type"]]; x = np.frombuffer(raw(v["bufferView"]), np.float32)[v.get("byteOffset",0)//4:][:v["count"]*k].reshape(-1,k); nd = j["nodes"][c["target"]["node"]]
            rest = nd.get(c["target"]["path"], {"translation":[0,0,0],"scale":[1,1,1],"rotation":[0,0,0,1]}[c["target"]["path"]])
            if abs(x-np.array(rest)).max() > 2e-4: keep.append(c)
        old = an["samplers"]; an["samplers"] = [old[c["sampler"]] for c in keep]; an["channels"] = [dict(c, sampler=i) for i, c in enumerate(keep)]
    # what nothing points at any more goes
    ua = sorted({v for m in j["meshes"] for q in m["primitives"] for v in [*q["attributes"].values(), q["indices"]]} | {v for a in j["animations"] for q in a["samplers"] for v in (q["input"], q["output"])} | {k["inverseBindMatrices"] for k in j["skins"]}); ma = {o: i for i, o in enumerate(ua)}
    for m in j["meshes"]:
        for q in m["primitives"]: q["attributes"] = {k: ma[v] for k, v in q["attributes"].items()}; q["indices"] = ma[q["indices"]]
    for a in j["animations"]:
        for q in a["samplers"]: q["input"], q["output"] = ma[q["input"]], ma[q["output"]]
    for k in j["skins"]: k["inverseBindMatrices"] = ma[k["inverseBindMatrices"]]
    j["accessors"] = ac = [ac[i] for i in ua]; ub = sorted({a["bufferView"] for a in ac} | {i["bufferView"] for i in j.get("images", [])}); mb = {o: i for i, o in enumerate(ub)}; blob = b""; nb = []
    for i in ub: v = dict(bv[i]); b = new.get(i) or raw(i); v["byteOffset"] = len(blob); v["byteLength"] = len(b); v.pop("byteStride", 0); nb.append(v); blob += b + b"\0"*(-len(b) % 4)
    for a in ac: a["bufferView"] = mb[a["bufferView"]]
    for i in j.get("images", []): i["bufferView"] = mb[i["bufferView"]]
    j["bufferViews"] = nb; j["buffers"] = [{"byteLength": len(blob)}]; t = json.dumps(j, separators=(",",":")).encode(); t += b" "*(-len(t) % 4)
    open(path, "wb").write(struct.pack("<III", 0x46546C67, 2, 28+len(t)+len(blob)) + struct.pack("<II", len(t), 0x4E4F534A) + t + struct.pack("<II", len(blob), 0x004E4942) + blob)
slim(out)
print("wrote", out, os.path.getsize(out)//1024, "KB", len(MF), "triangles")
