"""Put the game's skeleton and the seven troll moves into the sculpted body.

    python rig_barrow_troll_body.py <body.npz> <mid.npz> <mesh.npz> <moves.glb> <out.glb>

body.npz is what build_barrow_troll_body.py wrote (its fields beside it), mid.npz a
~90,000 triangle copy the weights are worked out on, mesh.npz the one that is rigged,
and moves.glb the troll whose bone names and clips are carried over. Only turns are
carried over, as the change from each skeleton's own rest, so nothing of the old
troll's shape comes with them; the fingers have a curl of their own, and the hips are
set each frame so the soles stand on the same height the old ones did."""
import bpy, sys, os, math, numpy as np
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
big, small, tiny = spread(W, .095), spread(W, .045), spread(W, .012)
hz = np.linalg.norm(P - A(J["upperarm_l"]), axis=1); th = np.linalg.norm(P - A(J["thigh_l"]), axis=1)
b = np.maximum.reduce([1-ss(.30,.52,hz), 1-ss(.25,.45,th), ((~arm)&(~leg)&(zz<2.15)).astype(float)])
t_ = np.maximum(ss(1.0,.90,zz)*0 + (1-ss(.86,.97,zz))*arm, (1-ss(.10,.20,zz))*leg)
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
mt = bpy.data.materials.new("plain"); mt.use_nodes = True; bs = mt.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = (.30,.235,.13,1); bs.inputs["Roughness"].default_value = .9; me.materials.append(mt)
d, ix = cKDTree(V).query(MV, k=4); kk = 1/(d+1e-4); kk /= kk.sum(1)[:,None]; w = (W[ix]*kk[:,:,None]).sum(1)
top = np.argsort(-w, 1)[:,:4]; keep = np.zeros_like(w); np.put_along_axis(keep, top, np.take_along_axis(w, top, 1), 1); keep[keep < .01*keep.max(1)[:,None]] = 0; keep /= keep.sum(1)[:,None]
for j, n in enumerate(order):
    vg = sk.vertex_groups.new(name=n)
    for i in np.where(keep[:,j] > 0)[0]: vg.add([int(i)], float(keep[i,j]), "REPLACE")
if len(MV) < 20000:                                         # the light copy is shaded by the full shape's own slopes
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
ar.animation_data_create(); worst = {}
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
ar.animation_data.action = bpy.data.actions["Idle_Loop"]; sc.frame_set(0)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_animation_mode="ACTIONS", export_force_sampling=True, export_yup=True)
print("wrote", out, os.path.getsize(out)//1024, "KB", len(MF), "triangles")
