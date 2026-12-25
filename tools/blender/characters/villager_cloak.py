"""The villager's cloak, round 8 (25 Dec 2026): it falls over his arms, in every clip.

Up to round 7 the cloak was one tapered tube that took its weights from the body's nearest face, so the arms came through its sides. Here it is draped and then taught:

  1. design: the cloth is cut (its rest lengths) round a figure standing with his arms down: at each height the hull of the chest and both arms, let out a little, open at the
     front from the collarbone out past the arms, so the forearms come out in front of it as on the look sheet;
  2. drape: that cloth is hung, by position-based dynamics, on simple solids (capsules for the arms, legs and trunk, the satchel) through every one of the seven clips;
  3. teach: the bones the cloak rides and how much (four a point, all glTF allows) and its points' places in the bind pose are solved, so that plain skinning gives the drape
     back in all the frames at once (skinning decomposition with the bones given), then pushed out again wherever the skinned cloth still touches an arm.

No simulation reaches the game: the result is an ordinary skinned mesh.
"""
import math

import numpy as np

NC, NR = 44, 24                                 # columns round the back, rows down
PIN = 3                                         # the rows under the hood that keep the old cloak's own places and weights
ZTOP, ZHEM = 1.588, 0.40
BONES = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "clavicle_l", "upperarm_l", "lowerarm_l", "clavicle_r", "upperarm_r", "lowerarm_r", "thigh_l", "calf_l", "thigh_r", "calf_r"]
CLEAR = 0.012
HOLD = 0.6
FOLD = 0.024
EDGE_R = None                                    # a table like `edge` in cut(), for a right side drawn back further so that a staff or spear in that hand stands clear of the cloth
SHOULDER, ELBOW, WRIST = (0.205, 0.062, 1.450), (0.300, 0.085, 1.195), (0.33, -0.04, 0.95)      # the left arm of a figure standing with the arms down, for the cut and the start of the drape
COUNT = {"Idle_Loop": 5, "Walk_Loop": 5, "Interact": 3, "Jog_Fwd_Loop": 2.5, "PickUp_Table": 2, "Fixing_Kneeling": 1, "Sword_Attack": 1}      # how much each clip counts: he stands and walks most


def rows_z():
    top = [1.588, 1.570, 1.548, 1.520, 1.485, 1.445]
    k = NR - len(top) + 1
    return np.array(top + [1.445 + (ZHEM - 1.445) * ((j + 1) / k) ** 0.97 for j in range(k)])


def lerp_table(tab, z):
    zs = [a for a, _ in tab][::-1]
    return float(np.interp(z, zs, [b for _, b in tab][::-1]))


# ------------------------------------------------------------------ 1. the cut
def hull_radius(discs, c, th):
    """distance from c, in direction th (0 = the front, + = his left), to the convex hull of discs (x, y, r)"""
    ph = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    pts = np.concatenate([np.stack([x + r * np.sin(ph), y - r * np.cos(ph)], 1) for x, y, r in discs]) - c
    a = np.linspace(0, 2 * math.pi, 360, endpoint=False)
    N = np.stack([np.sin(a), -np.cos(a)], 1)
    h = (pts @ N.T).max(0)                                              # the support function
    d = np.stack([np.sin(th), -np.cos(th)], 1)
    dn = d @ N.T
    return np.where(dn > 1e-3, h[None, :] / np.maximum(dn, 1e-3), 1e9).min(1)


def cut(old_top):
    """the cloth on a figure standing straight, arms down: (rows + 1, columns + 1, 3) in the bind pose's own frame"""
    Z = rows_z()
    P = np.zeros((NR + 1, NC + 1, 3))
    S = np.linspace(0, 1, NC + 1)
    sh, el = np.array(SHOULDER), np.array(ELBOW)
    c = np.array([0.0, 0.055])
    edge = [(1.60, 42), (1.53, 44), (1.47, 50), (1.40, 60), (1.30, 76), (1.20, 86), (1.05, 88), (0.80, 82), (0.40, 74)]
    for j, z in enumerate(Z):
        t = np.clip((sh[2] - z) / (sh[2] - el[2]), 0, 1)
        a = sh + (el - sh) * t
        r = 0.085 - 0.012 * t + CLEAR
        dz = max(0.0, z - sh[2])                                        # over the shoulder the arm's disc shrinks away: a ball
        low = max(0.0, el[2] - z)
        discs = []
        if dz < 0.10:
            rr = math.sqrt(max(0.0, 0.10 ** 2 - dz ** 2))
            k = 1 - dz / 0.10
            discs += [(s * (a[0] * (0.55 + 0.45 * k) + 0.030 * low), a[1] + 0.02 * low, min(r, rr) + 0.055 * low) for s in (1, -1)]
        tw, tb = np.interp(z, [0.4, 0.95, 1.18, 1.38, 1.50, 1.60], [0.16, 0.16, 0.15, 0.17, 0.11, 0.08]), np.interp(z, [0.4, 0.95, 1.18, 1.38, 1.50, 1.60], [0.15, 0.15, 0.13, 0.15, 0.11, 0.08])
        discs += [(s * max(0.0, tw - tb), 0.045 + 0.06 * low, tb + 0.015 + 0.05 * low) for s in (1, -1)]
        e = math.radians(lerp_table(edge, z))
        er = math.radians(lerp_table(EDGE_R, z)) if EDGE_R else e
        th = e + (2 * math.pi - e - er) * S
        R = hull_radius(discs, c, th)
        f = max(0.0, (1.42 - z) / (1.42 - ZHEM))                        # folds that open toward the hem
        R = R * (1 + (0.030 * np.sin(th * 7 + 0.6) + 0.024 * np.sin(th * 11 + 1.9 + f)) * f ** 1.1)
        P[j] = np.stack([c[0] + R * np.sin(th), c[1] - R * np.cos(th), np.full_like(th, z)], 1)
    P[:PIN] = old_top[:PIN]
    for q, w in ((PIN, 0.6), (PIN + 1, 0.25)):
        P[q] = P[q] * (1 - w) + old_top[q] * w
    return P


# ------------------------------------------------------------------ the solids
def solids(M, H):
    """capsules (a, b, r) in the world for one frame. M: bone -> 4x4 from the bind pose to this frame; H: joint name -> its place in this frame"""
    x = lambda n, p: (M[n] @ np.array([*p, 1.0]))[:3]
    C = []
    for s, q in (("l", 1), ("r", -1)):
        u, e, h = H["upperarm_" + s], H["lowerarm_" + s], H["hand_" + s]
        C.append((u, u + (e - u) * 0.45, 0.052, 0.074))
        C.append((u + (e - u) * 0.45, e, 0.074, 0.074))
        C.append((e, h, 0.074, 0.056))
        C.append((x("clavicle_" + s, (q * 0.06, 0.05, 1.450)), u, 0.062, 0.052))
        t, k, f = H["thigh_" + s], H["calf_" + s], H["foot_" + s]
        C.append((t, k, 0.105, 0.075))
        C.append((k, f, 0.075, 0.075))
    C.append((x("spine_03", (-0.055, 0.045, 1.38)), x("spine_03", (0.055, 0.045, 1.38)), 0.135, 0.135))
    C.append((x("spine_02", (-0.045, 0.045, 1.22)), x("spine_02", (0.045, 0.045, 1.22)), 0.130, 0.130))
    C.append((x("pelvis", (-0.05, 0.06, 1.00)), x("pelvis", (0.05, 0.06, 1.00)), 0.130, 0.130))
    C.append((x("pelvis", (-0.05, 0.06, 0.90)), x("pelvis", (0.05, 0.06, 0.90)), 0.125, 0.125))
    return [np.concatenate([np.asarray(a), np.asarray(b), [r0, r1]]) for a, b, r0, r1 in C]


def push_out(P, caps, extra=CLEAR):
    """move points out of the capsules; the place goes with the deepest"""
    a, b = caps[:, 0:3], caps[:, 3:6]
    d = b - a
    L2 = np.maximum((d * d).sum(1), 1e-9)
    F = P.reshape(-1, 3)
    for _ in range(2):
        v = F[:, None, :] - a[None]
        t = np.clip((v * d[None]).sum(2) / L2[None], 0, 1)
        q = v - t[:, :, None] * d[None]
        dist = np.linalg.norm(q, axis=2)
        rad = caps[None, :, 6] * (1 - t) + caps[None, :, 7] * t + extra
        pen = rad - dist
        k = pen.argmax(1)
        i = np.arange(len(F))
        p = np.maximum(pen[i, k], 0.0)
        F += (q[i, k] / np.maximum(dist[i, k], 1e-6)[:, None]) * p[:, None]
    return F.reshape(P.shape)


# ------------------------------------------------------------------ 2. the drape
class Cloth:
    def __init__(self, P):
        self.P = P.copy()
        self.sets = []
        n, m = P.shape[:2]

        def add(di, dj, k):
            I, J = np.mgrid[0:n - di, max(0, -dj):m - max(0, dj)]
            I, J = I.ravel(), J.ravel()
            col = ((I // di) % 2) if di else ((J // dj) % 2)
            for c in (0, 1):
                a = (I[col == c], J[col == c])
                b = (a[0] + di, a[1] + dj)
                self.sets.append((a, b, np.linalg.norm(P[a] - P[b], axis=1), k))
        add(1, 0, 1.0), add(0, 1, 0.9), add(1, 1, 0.35), add(1, -1, 0.35), add(2, 0, 0.12), add(0, 2, 0.16), add(0, 3, 0.05)
        self.free = np.ones((n, m, 1))
        self.free[:PIN] = 0
        self.cling = None

    def catch(self, M, H):
        """wool does not slide off a sleeve: remember where the cloth lies on each upper arm, and how firmly"""
        self.cling = []
        for s in "lr":
            u, e = H["upperarm_" + s], H["lowerarm_" + s]
            d = e - u
            t = ((self.P - u) @ d) / (d @ d)
            q = self.P - u - np.clip(t, 0, 1)[..., None] * d
            far = np.linalg.norm(q, axis=2) - 0.085
            w = np.clip(1 - (far - 0.02) / 0.07, 0, 1) * np.clip((t + 0.15) / 0.3, 0, 1) * np.clip((1.35 - t) / 0.3, 0, 1)
            w[:PIN] = 0
            loc = np.concatenate([self.P, np.ones(self.P.shape[:2] + (1,))], 2) @ np.linalg.inv(M["upperarm_" + s]).T
            self.cling.append(("upperarm_" + s, w[..., None], loc))

    def step(self, top, caps, sub=1, iters=22, g=0.010, M=None):
        for _ in range(sub):
            P = self.P
            P[:PIN] = top
            P[PIN:, :, 2] -= g
            if M is not None and self.cling:
                for n, w, loc in self.cling:
                    P += HOLD * w * ((loc @ M[n].T)[..., :3] - P)
            for it in range(iters):
                for a, b, L, k in self.sets:
                    d = P[b] - P[a]
                    l = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
                    wa, wb = self.free[a][:, 0], self.free[b][:, 0]
                    s = (k * (l - L) / l / np.maximum(wa + wb, 1e-6))[:, None] * d
                    P[a] += s * wa[:, None]
                    P[b] -= s * wb[:, None]
                if it % 3 == 2 or it == iters - 1:
                    P[PIN:] = push_out(P[PIN:], caps)
                    P[PIN:, :, 2] = np.maximum(P[PIN:, :, 2], 0.015)
            self.P = P


# ------------------------------------------------------------------ 3. the bones
def simplex_weights(A, y, w0, keep=4, ridge=1e-4):
    """w >= 0, sum 1, at most `keep` non-zero, min |A w - y|^2 (+ a pull toward w0). A: (3F, B)"""
    from scipy.optimize import nnls
    B = A.shape[1]
    big = 30.0 * math.sqrt(len(y))

    def solve(idx):
        r = math.sqrt(ridge * len(y))
        M = np.concatenate([A[:, idx], big * np.ones((1, len(idx))), r * np.eye(len(idx))])
        q = np.concatenate([y, [big], r * w0[idx]])
        w, _ = nnls(M, q)
        return w
    idx = np.arange(B)
    w = solve(idx)
    top = idx[np.argsort(-w)[:keep]]
    w = solve(top)
    out = np.zeros(B)
    out[top] = w / max(1e-9, w.sum())
    return out


def grid_laplacian(n, m):
    from scipy.sparse import coo_matrix
    V, I, J, X = n * m, [], [], []
    ix = np.arange(V).reshape(n, m)
    for a, b in ((ix[1:], ix[:-1]), (ix[:, 1:], ix[:, :-1])):
        for p, q in ((a.ravel(), b.ravel()), (b.ravel(), a.ravel())):
            I += [p, p]
            J += [p, q]
            X += [np.ones(len(p)), -np.ones(len(p))]
    L = coo_matrix((np.concatenate(X), (np.concatenate(I), np.concatenate(J))), (V, V)).tocsr()
    d = L.diagonal()
    from scipy.sparse import diags
    return diags(1 / d) @ L


def teach(T, Mats, rest, W, rounds=10, solid=None, count=None, stiff=0.6, blur=0.5):
    """T: targets (F, V, 3); Mats: (F, B, 4, 4); rest (V, 3) and W (V, B) the first guess. Returns rest, W.
    solid: the capsules a frame; count: how much each frame counts; stiff: how hard the cloth keeps to its smooth places; blur: how far weights are shared with neighbours"""
    from scipy.sparse import bmat, identity, block_diag, coo_matrix, kron
    from scipy.sparse.linalg import spsolve
    F, V = T.shape[:2]
    n, m = NR + 1, NC + 1
    npin = PIN * m
    base, pinned = T.copy(), rest[:npin].copy()
    fw = np.ones(F) if count is None else np.asarray(count, float) * F / np.sum(count)
    sw = np.repeat(np.sqrt(fw), 3)
    L = grid_laplacian(n, m)
    share = identity(V) - L                                              # the mean of a point's neighbours
    LL = kron(L.T @ L, identity(3)).tocsr()
    rows = np.repeat(np.arange(V * 3).reshape(V, 3), 3, axis=1).ravel()
    cols = np.tile(np.arange(V * 3).reshape(V, 3), (1, 3)).ravel()
    for rd in range(rounds):
        late = rd >= rounds - 4
        hp = np.concatenate([rest, np.ones((V, 1))], 1)
        Q = np.einsum("fbij,vj->fbvi", Mats[:, :, :3, :], hp)            # each bone's own opinion of each point
        if not late:
            nb = share @ W
            for v in range(npin, V):
                A = Q[:, :, v, :].transpose(0, 2, 1).reshape(3 * F, -1)
                W[v] = simplex_weights(A * sw[:, None], T[:, v, :].reshape(-1) * sw, nb[v], ridge=0.004)
        if rd == rounds - 5 or rd == rounds - 4:                         # weights that change gently from point to point, four bones each
            keepW = W[:npin].copy()
            for _ in range(3):
                W = (1 - blur) * W + blur * (share @ W)
                W[:npin] = keepW
            cut4 = np.sort(W, axis=1)[:, -4][:, None]
            W = np.where(W >= cut4, W, 0)
            W /= W.sum(1, keepdims=True)
        # the bind places, given the weights: one least squares for the whole cloth, which must also lie smooth
        MM = np.einsum("vb,fbij->vfij", W, Mats)
        A = MM[:, :, :3, :3]
        y = T.transpose(1, 0, 2) - MM[:, :, :3, 3]
        N = np.einsum("vfki,f,vfkj->vij", A, fw, A)
        r = np.einsum("vfki,f,vfk->vi", A, fw, y) + 0.01 * F * rest
        N += 0.01 * F * np.eye(3)
        N[:npin] = 1e7 * np.eye(3)
        r[:npin] = 1e7 * pinned
        K = coo_matrix((N.reshape(V, 9).ravel(), (rows, cols)), (3 * V, 3 * V)).tocsr() + stiff * F * LL
        rest = spsolve(K.tocsc(), r.ravel()).reshape(V, 3)
        rest[:npin] = pinned
        out = skin(rest, W, Mats)
        err = np.linalg.norm(out - base, axis=2)
        print("TEACH", rd, "mean mm %.1f" % (1000 * err.mean()), "p95 %.1f" % (1000 * np.percentile(err, 95)), "worst %.0f" % (1000 * err.max()))
        if solid is not None and rd >= 1:                                # where skinning still leaves it inside an arm, ask for more than was missed
            pen = 0
            for f in range(F):
                fixed = push_out(out[f].copy(), solid[f], extra=0.018)
                d = fixed - out[f]
                pen += (np.linalg.norm(d, axis=1) > 0.012).sum()
                T[f] = T[f] + (0.9 if late else 0.6) * d
            print("   points still in a solid: %.2f%%" % (100 * pen / (F * V)))
    return rest, W


def skin(rest, W, Mats):
    MM = np.einsum("vb,fbij->fvij", W, Mats)
    return np.einsum("fvij,vj->fvi", MM[:, :, :3, :3], rest) + MM[:, :, :3, 3]


# ------------------------------------------------------------------ all of it
def drape(arm, old_top, old_w, every=3):
    """old_top: the old cloak's formula on this grid's first rows (rows, cols, 3); old_w: (V, bones) weights for them, by BONES. -> rest (V, 3), W (V, B)"""
    import bpy
    sc = bpy.context.scene
    mw = np.array(arm.matrix_world)
    mwi = np.linalg.inv(mw)
    joints = ["upperarm_", "lowerarm_", "hand_", "thigh_", "calf_", "foot_"]
    restm = {b.name: mw @ np.array(b.matrix_local) for b in arm.data.bones}

    def snap():
        M, H = {}, {}
        for n in BONES:
            M[n] = mw @ np.array(arm.pose.bones[n].matrix) @ np.linalg.inv(restm[n])
        for j in joints:
            for s in "lr":
                H[j + s] = (mw @ np.array(arm.pose.bones[j + s].matrix))[:3, 3]
        return M, H
    if arm.animation_data is None:
        arm.animation_data_create()
    was = arm.animation_data.action
    clips = {}
    for act in sorted(bpy.data.actions, key=lambda a: a.name):
        arm.animation_data.action = act
        if getattr(act, "slots", None):
            arm.animation_data.action_slot = act.slots[0]
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        ev = max(1, min(every if f1 - f0 < 70 else 6, (f1 - f0) // 8))
        fr = []
        for f in range(f0, f1 + 1, ev):
            sc.frame_set(f)
            bpy.context.view_layer.update()
            fr.append(snap())
        clips[act.name] = fr
    arm.animation_data.action = was
    ref = cut(old_top)
    V = (NR + 1) * (NC + 1)
    cl0 = Cloth(ref)
    hp = np.concatenate([ref[:PIN].reshape(-1, 3), np.ones((PIN * (NC + 1), 1))], 1)

    def top(M):
        MM = np.einsum("vb,bij->vij", old_w[:PIN * (NC + 1)], np.stack([M[n] for n in BONES]))
        return np.einsum("vij,vj->vi", MM[:, :3, :], hp).reshape(PIN, NC + 1, 3)
    eye = {n: np.eye(4) for n in BONES}
    H0 = {}
    for s, q in (("l", 1), ("r", -1)):
        side = np.array([q, 1.0, 1.0])
        H0.update({"upperarm_" + s: side * SHOULDER, "lowerarm_" + s: side * ELBOW, "hand_" + s: side * WRIST,
                   "thigh_" + s: restm["thigh_" + s][:3, 3], "calf_" + s: restm["calf_" + s][:3, 3], "foot_" + s: restm["foot_" + s][:3, 3]})

    def mix(a, b, t):
        return ({n: a[0][n] * (1 - t) + b[0][n] * t for n in BONES}, {n: a[1][n] * (1 - t) + b[1][n] * t for n in a[1]})
    caps = lambda s: np.stack(solids(*s))
    cur = (eye, H0)
    cl0.step(top(eye), caps(cur), sub=30)
    idle = clips["Idle_Loop"][0]
    for k in range(1, 25):
        s = mix(cur, idle, k / 24)
        cl0.step(top(s[0]), caps(s), sub=1)
    cl0.step(top(idle[0]), caps(idle), sub=25)
    cl0.catch(*idle)
    T, Ms, So, tag = [], [], [], []
    for name, fr in clips.items():
        c = Cloth(ref)
        c.P, c.cling = cl0.P.copy(), cl0.cling
        prev = idle
        for k in range(1, 13):
            s = mix(idle, fr[0], k / 12)
            c.step(top(s[0]), caps(s), sub=1, M=s[0])
        prev = fr[0]
        got = []
        for lap in range(2 if name.endswith("_Loop") else 1):
            for f in fr:
                for k in (1, 2, 3):
                    s = mix(prev, f, k / 3)
                    c.step(top(s[0]), caps(s), sub=1, M=s[0])
                prev = f
                if lap == (1 if name.endswith("_Loop") else 0):
                    got.append((c.P.copy(), f))
        for P, f in got:
            T.append(P.reshape(-1, 3)), Ms.append(np.stack([f[0][n] for n in BONES])), So.append(caps(f)), tag.append(name)
        print("DRAPED", name, len(got))
    T, Ms = np.stack(T), np.stack(Ms)
    # the first guess: the cut itself in the bind pose, riding the trunk
    W = np.zeros((V, len(BONES)))
    z = ref.reshape(-1, 3)[:, 2]
    t = np.clip((z - 1.0) / 0.35, 0, 1)
    W[:, BONES.index("spine_03" if "spine_03" in BONES else "spine_01")], W[:, BONES.index("pelvis")] = t, 1 - t      # a skirt has no use for the upper back
    W[:PIN * (NC + 1)] = old_w[:PIN * (NC + 1)]
    rest, W = teach(T.copy(), Ms, ref.reshape(-1, 3).copy(), W, solid=So, count=[COUNT.get(t, 1) / tag.count(t) for t in tag])
    return rest, W, T, Ms, So, tag


def refine(arm, old, cl_radius):
    """Swap the old tube for the draped cloth. `old`: build_cloak's mesh, whose first rows and weights are kept under the hood; the uvs run the same way, so the painting fits."""
    import bpy
    from mathutils.kdtree import KDTree
    Z = rows_z()
    th = np.radians(42) + np.radians(276) * np.linspace(0, 1, NC + 1)
    top = []
    for z in Z[:6]:
        rx, ry = cl_radius(float(z))
        t2 = (ZTOP - z) / (ZTOP - 0.42)
        top.append(np.stack([rx * np.sin(th), -ry * np.cos(th) + 0.02, z - 0.040 * np.maximum(0, np.cos(th)) * max(0.0, 1 - t2 * 5)], 1))
    top = np.stack(top)
    kd = KDTree(len(old.data.vertices))
    for i, v in enumerate(old.data.vertices):
        kd.insert(old.matrix_world @ v.co, i)
    kd.balance()
    names = {g.index: g.name for g in old.vertex_groups}
    ow = np.zeros((PIN * (NC + 1), len(BONES)))
    for i, p in enumerate(top[:PIN].reshape(-1, 3)):
        for _, j, d in kd.find_n(p, 3):
            for g in old.data.vertices[j].groups:
                if names[g.group] in BONES:
                    ow[i, BONES.index(names[g.group])] += g.weight / (d + 1e-4)
    c4 = np.sort(ow, axis=1)[:, -4][:, None]
    ow = np.where(ow >= c4, ow, 0)
    ow /= ow.sum(1, keepdims=True)
    rest, W, T, Ms, So, tag = drape(arm, top, ow)
    # folds the solving smoothed away, put back outward only, so nothing under the cloth comes nearer to it
    G = rest.reshape(NR + 1, NC + 1, 3)
    n = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    c = np.array([0.0, 0.05, 0.0])
    if (n * ((G - c) * [1, 1, 0])).sum(2).mean() < 0:
        n = -n
    f = np.clip((1.40 - Z) / 1.0, 0, 1) ** 0.75
    s = np.linspace(0, 1, NC + 1)
    ph = 0.5 * np.sin(Z * 4.0)[:, None]
    wave = 0.5 + 0.5 * np.sin(2 * math.pi * 6.5 * s[None, :] + 0.8 + ph) * (0.75 + 0.25 * np.sin(2 * math.pi * 2.3 * s + 1.0))[None, :]
    G = G + n * (FOLD * f[:, None] * wave ** 1.3)[:, :, None]
    G[:PIN] = rest.reshape(NR + 1, NC + 1, 3)[:PIN]
    verts = G.transpose(1, 0, 2).reshape(-1, 3)                          # column by column, as mesh_from_grid orders them
    Wv = W.reshape(NR + 1, NC + 1, -1).transpose(1, 0, 2).reshape(-1, len(BONES))
    faces, nv = [], NR + 1
    for i in range(NC):
        for j in range(NR):
            a, b = i * nv + j, (i + 1) * nv + j
            faces.append((a, b, b + 1, a + 1))
    me = bpy.data.meshes.new("Corin_Cloak")
    me.from_pydata(verts.tolist(), [], faces)
    me.update()
    lay = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            i, j = divmod(me.loops[li].vertex_index, nv)
            lay.data[li].uv = (i / NC, 1.0 - float((ZTOP - Z[j]) / (ZTOP - ZHEM)))
    mats = list(old.data.materials)
    bpy.data.objects.remove(old, do_unlink=True)
    o = bpy.data.objects.new("Corin_Cloak", me)
    bpy.context.scene.collection.objects.link(o)
    for m in mats:
        me.materials.append(m)
    for k, nme in enumerate(BONES):
        g = o.vertex_groups.new(name=nme)
        for i in np.where(Wv[:, k] > 1e-4)[0]:
            g.add([int(i)], float(Wv[i, k]), "REPLACE")
    o.parent = arm
    md = o.modifiers.new("Armature", "ARMATURE")
    md.object = arm
    return o
