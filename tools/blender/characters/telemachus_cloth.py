"""Telemachus's scarf-cloak: one piece of cloth laid over his right shoulder and upper arm as he stands with his arms at his sides, whose front and back ends go on down to the knee.

Cape: laid in that pose by casting onto whatever he wears, pulled taut, folded, weighted as the garments under it, and turned back to the bind pose; then let out wherever something
comes through it in one of his movements. The method is penelope_cloth.py's Shawl. Needs numpy only."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

CEN = np.array([0.0, 0.035, 0.0])
MIDDLE = np.array([0.0, 0.040, 1.300])
K, CAP, FALL = 65, 15, 15                                                    # columns round the shoulder, rows of the part over it, rows of each end
A0, A1 = -5.0, -174.0                                                        # from the middle of the chest round his right side to the spine
AF, AB = -66.0, -110.0                                                       # the front end hangs from A0 to AF, the back end from AB to A1
HEM = (0.440, 0.450)
CLIPS = (("Idle_Loop", 4), ("Walk_Loop", 8), ("Jog_Fwd_Loop", 8), ("Fixing_Kneeling", 6), ("Sword_Attack", 7), ("Interact", 5), ("PickUp_Table", 5))


def S(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def bones(arm):
    return [b.name for b in arm.data.bones]


def weights(o, names):
    W = np.zeros((len(o.data.vertices), len(names)))
    g = {q.index: names.index(q.name) for q in o.vertex_groups if q.name in names}
    for v in o.data.vertices:
        for q in v.groups:
            if q.group in g:
                W[v.index, g[q.group]] = q.weight
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


def verts(o):
    M = np.array(o.matrix_world)
    return np.array([v.co[:] for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3]


def matrices(arm, names):
    return np.array([np.array(arm.pose.bones[b].matrix @ arm.data.bones[b].matrix_local.inverted()) for b in names])


def rest(arm):
    if arm.animation_data:
        arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix()
    bpy.context.view_layer.update()


def arms_down(arm, deg=70):
    rest(arm)
    for s, a in (("l", 1), ("r", -1)):
        pb, b = arm.pose.bones["upperarm_" + s], arm.data.bones["upperarm_" + s]
        h = b.head_local
        pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg * a), 4, "Y") @ Matrix.Translation(-h) @ b.matrix_local
    bpy.context.view_layer.update()


def skin(P, W, M):
    return np.einsum("vb,bij,vj->vi", W, M, np.c_[P, np.ones(len(P))])[:, :3]


def nearest(P, GP, GW, k=10):
    out = np.zeros((len(P), GW.shape[1]))
    for i in range(0, len(P), 200):
        d = ((P[i:i + 200, None] - GP[None]) ** 2).sum(-1)
        c = np.argsort(d, 1)[:, :k]
        w = 1 / (np.take_along_axis(d, c, 1) + 2e-4)
        out[i:i + 200] = (GW[c] * w[..., None]).sum(1) / w.sum(1, keepdims=True)
    return out


def four(W):
    W = np.maximum(W, 0)
    c = np.sort(W, 1)[:, -4][:, None]
    W = np.where(W >= c, W, 0)
    return W / W.sum(1, keepdims=True)


def put_weights(o, W, names):
    o.vertex_groups.clear()
    for k, n in enumerate(names):
        idx = np.where(W[:, k] > 1e-3)[0]
        if len(idx):
            g = o.vertex_groups.new(name=n)
            for i in idx:
                g.add([int(i)], float(W[i, k]), "REPLACE")


def skirt_w(P, names, side=None):
    """what hangs below the belt: from the hips, and more and more with the thigh under it"""
    t = S((1.03 - P[:, 2]) / 0.22)
    s = 0.5 + 0.5 * np.tanh(P[:, 0] / 0.045) if side is None else np.full(len(P), 1.0 if side == "l" else 0.0)
    W = np.zeros((len(P), len(names)))
    W[:, names.index("pelvis")] = 1 - t
    W[:, names.index("thigh_l")] = t * s
    W[:, names.index("thigh_r")] = t * (1 - s)
    return W


class Cape:
    def __init__(self, arm, garments, trunk, uv):
        """garments: all it lies on; trunk: those of them that are not on the arms. uv(part, across, down) -> (u, v)"""
        names = bones(arm)
        D = bpy.data.objects
        arms_down(arm)
        M = matrices(arm, names)
        G = {n: (skin(verts(D[n]), weights(D[n], names), M), weights(D[n], names), [p.vertices[:] for p in D[n].data.polygons]) for n in garments}
        tree = {n: BVHTree.FromPolygons(G[n][0].tolist(), G[n][2]) for n in garments}

        def far(a, d, reach, which=garments):
            h = [tree[n].ray_cast(Vector(a + d * reach), Vector(-d), reach) for n in which]
            h = [reach - q[3] for q in h if q[0] is not None]
            return max(h) if h else 0.0
        c = np.linspace(0, 1, K)
        deg = A0 + (A1 - A0) * c
        ang = np.radians(deg)
        flat = np.stack([np.sin(ang), -np.cos(ang), 0 * ang], 1)
        self.front, self.back = int((deg >= AF).sum()), int((deg > AB).sum())        # columns 0..front-1 and back..K-1 go on down
        side = S(np.interp(deg, [-120, -100, -76, -58], [0, 1, 1, 0]))
        N = np.array([0, 0.024, 0]) + flat * np.array([0.074, 0.072, 0])
        N[:, 2] = 1.548 + 0.022 * (1 + np.cos(ang + math.pi)) / 2
        E = []
        zh = 1.200 + 0.062 * side
        for d, z in zip(flat, zh):
            a = CEN + [0, 0, z]
            E.append(a + d * max(far(a, d, 0.5), 0.10))
        E = np.array(E)
        rows = np.linspace(0, 1, CAP)
        DD, rad = np.zeros((CAP, K, 3)), np.zeros((CAP, K))
        for i in range(K):
            a, b = N[i] - MIDDLE, E[i] - MIDDLE
            ra, rb = np.linalg.norm(a), np.linalg.norm(b)
            a, b = a / ra, b / rb
            w = math.acos(np.clip(a @ b, -1, 1))
            for j, f in enumerate(rows):
                d = (math.sin((1 - f) * w) * a + math.sin(f * w) * b) / math.sin(w)
                DD[j, i], rad[j, i] = d, (far(MIDDLE, d, 0.6) if j else ra)
        body = rad.copy()
        body[1:] += 0.012
        r = body.copy()

        def chord(a, b, da, db):
            q = np.sqrt(np.clip((1 + (da * db).sum(-1)) / 2, 0, 1))
            return 2 * a * b * q / (a + b)
        for _ in range(250):                                                 # taut
            m = r.copy()
            m[1:-1] = np.maximum(m[1:-1], chord(r[:-2], r[2:], DD[:-2], DD[2:]) - 0.0004)
            m[:, 1:-1] = np.maximum(m[:, 1:-1], chord(r[:, :-2], r[:, 2:], DD[:, :-2], DD[:, 2:]) - 0.0004)
            m[0] = body[0]
            r = m
        for _ in range(3):
            m = r.copy()
            m[1:-1, 1:-1] = (r[:-2, 1:-1] + r[2:, 1:-1] + r[1:-1, :-2] + r[1:-1, 2:]) / 4
            r = np.maximum(m, body - 0.003)
        up = DD * r[..., None] + MIDDLE
        # folds: they run out from the neck and down
        ph = 2.2 * np.sin(3.1 * ang) + 0.9 * np.sin(7 * ang + 1)
        amp = 0.0030 + 0.0095 * S(rows / 0.8)
        fold = np.sin(24 * ang + ph)[None, :] * 0.75 + 0.35 * np.sin(41 * ang + 1.7 * ph + 3 * rows[:, None])
        fold = np.where(fold > 0, fold ** 1.0, fold * 0.45)
        up = up + DD * (amp[:, None] * fold)[..., None]
        # the two ends
        parts = []
        for name, cols, hem in (("front", range(0, self.front), HEM[0]), ("back", range(self.back, K), HEM[1])):
            cols = np.array(cols)
            t = (cols - cols[0]) / (cols[-1] - cols[0])                       # 0 at the chest's middle (front) or at the slit (back)
            lo = np.radians((-20 - 62 * t) if name == "front" else (-104 - 62 * t))
            wid = np.radians((-13 - 57 * t) if name == "front" else (-108 - 62 * t))
            P = np.zeros((FALL + 1, len(cols), 3))
            P[0] = up[-1][cols]
            v = P[0] - CEN
            a0, r0, z0 = np.arctan2(v[:, 0], -v[:, 1]), np.hypot(v[:, 0], v[:, 1]), v[:, 2]
            a0 = np.where(a0 > 0.5, a0 - 2 * math.pi, a0)
            uneven = (0.030 * np.sin(5 * t + 1) - 0.055 * (t if name == "front" else 1 - t)) * 1.0
            zz = z0[None] + (hem + uneven - z0)[None] * (np.arange(FALL + 1)[:, None] / FALL)
            B = np.zeros((FALL + 1, len(cols)))
            AA = np.zeros_like(B)
            for j in range(FALL + 1):
                q = S((z0 - zz[j]) / 0.16)
                mid = wid + (lo - wid) * S((1.02 - zz[j]) / 0.5)
                AA[j] = a0 * (1 - q) + mid * q
                for i in range(len(cols)):
                    d = np.array([math.sin(AA[j, i]), -math.cos(AA[j, i]), 0])
                    B[j, i] = far(CEN + [0, 0, zz[j, i]], d, 0.5, trunk) if j else 0
            for _ in range(4):
                B[1:] = np.maximum(B[1:], 0.25 * (np.roll(B, 1, 1) + np.roll(B, -1, 1))[1:] + 0.5 * B[1:])
            R = B + 0.016
            R[0] = r0
            for j in range(1, FALL + 1):                                     # it hangs: straight down from what it last lay on, drifting in no faster than a heavy cloth would
                R[j] = np.maximum(R[j], R[j - 1] - (0.022 if j < 4 else 0.002))
            for _ in range(3):
                R[1:-1] = np.maximum(R[1:-1] * 0.5 + 0.25 * (R[:-2] + R[2:]), B[1:-1] + 0.010)
            dn = np.arange(FALL + 1)[:, None] / FALL
            f = np.sin(2 * math.pi * 4.3 * t + 1.6 * np.sin(2.2 * t * math.pi) + 1.1 * dn + (0 if name == "front" else 1.3))
            f = f * 0.8 + 0.3 * np.sin(2 * math.pi * 9.1 * t + 2 * dn)
            R = R + S(dn / 0.3) * (0.007 + 0.017 * dn) * (f + 0.35)
            for j in range(1, FALL + 1):
                P[j] = CEN + np.stack([R[j] * np.sin(AA[j]), -R[j] * np.cos(AA[j]), zz[j]], 1)
            parts.append((name, cols, P))
        # one mesh
        V, F, U = [up.reshape(-1, 3)], [], []

        def quad(ids, uvs):
            F.append(ids[::-1])                                              # outward
            U.append(uvs[::-1])
        for j in range(CAP - 1):
            for i in range(K - 1):
                quad([j * K + i, (j + 1) * K + i, (j + 1) * K + i + 1, j * K + i + 1], [uv("cap", c[i], rows[j]), uv("cap", c[i], rows[j + 1]), uv("cap", c[i + 1], rows[j + 1]), uv("cap", c[i + 1], rows[j])])
        n0 = CAP * K
        ends = {}
        for name, cols, P in parts:
            m = len(cols)
            ids = np.zeros((FALL + 1, m), int)
            ids[0] = (CAP - 1) * K + cols
            ids[1:] = n0 + np.arange(FALL * m).reshape(FALL, m)
            n0 += FALL * m
            V.append(P[1:].reshape(-1, 3))
            ends[name] = ids
            for j in range(FALL):
                for i in range(m - 1):
                    q = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)]
                    quad([int(ids[a, b]) for a, b in q], [uv(name, b / (m - 1), a / FALL) for a, b in q])
        P = np.concatenate(V)
        GP, GW = np.concatenate([G[n][0] for n in garments]), np.concatenate([G[n][1] for n in garments])
        W = nearest(P, GP, GW)
        nb = [[] for _ in P]
        for f in F:
            for k in range(4):
                nb[f[k]] += [f[k - 1], f[(k + 1) % 4]]
        nb = [sorted(set(q)) for q in nb]
        ip, jp = np.concatenate([[i] * len(q) for i, q in enumerate(nb)]), np.concatenate(nb)
        deg_ = np.bincount(ip, minlength=len(P))[:, None]

        def ease(X, k=0.5):
            Y = np.zeros_like(X)
            np.add.at(Y, ip, X[jp])
            return X * (1 - k) + k * Y / deg_
        armb = [k for k, n in enumerate(names) if n.startswith(("upperarm", "lowerarm", "hand", "clavicle"))]
        for name, ids in ends.items():                                       # the ends hang from his chest and hips, not from the arm
            for j in range(FALL + 1):
                q = ids[j]
                w = W[q].copy()
                w[:, armb] *= 1 - S(j / 3)
                w += 1e-6
                w /= w.sum(1, keepdims=True)
                k = S((1.06 - P[q, 2]) / 0.05)[:, None]
                h = skirt_w(P[q], names, "r")
                if name == "back":                                           # and lies on his calf when he bends the knee
                    low = 0.55 * S((0.68 - P[q, 2]) / 0.16)[:, None]
                    h = h * (1 - low)
                    h[:, names.index("calf_r")] += low[:, 0]
                W[q] = w * (1 - k) + h * k
        for _ in range(8):
            W = ease(W)
        W = four(W)
        inv = np.linalg.inv(np.einsum("vb,bij->vij", W, M))
        self.P = np.einsum("vij,vj->vi", inv, np.c_[P, np.ones(len(P))])[:, :3]
        self.W, self.F, self.U, self.names, self.ease = W, F, U, names, ease
        self.laid = P
        rest(arm)
        self.free = np.ones(len(P))
        self.free[:3 * K] = 0

    def clear(self, arm, over, rounds=7, gap=0.006):
        names, W, F = self.names, self.W, np.array(self.F)
        D = bpy.data.objects
        V, G, T = [], [], []
        for n in over:
            b = sum(len(x) for x in V)
            T += [[i + b for i in p.vertices] for p in D[n].data.polygons]
            V.append(verts(D[n]))
            G.append(weights(D[n], names))
        V, G = np.concatenate(V), np.concatenate(G)
        fr = []
        arm.animation_data_create()
        for c, k in CLIPS:
            a = bpy.data.actions[c]
            arm.animation_data.action = a
            arm.animation_data.action_slot = a.slots[0]
            for f in np.linspace(*a.frame_range, k):
                bpy.context.scene.frame_set(int(f))
                M = matrices(arm, names)
                fr.append((c, np.einsum("vb,bij->vij", W, M), BVHTree.FromPolygons(skin(V, G, M).tolist(), T)))
        rest(arm)
        moved = np.zeros(len(self.P))
        for rd in range(rounds):
            H = np.c_[self.P, np.ones(len(self.P))]
            Dv, L, bad = np.zeros_like(self.P), np.zeros(len(self.P)), 0
            for c, MM, tree in fr:
                Q = np.einsum("vij,vj->vi", MM, H)[:, :3]
                fn = np.cross(Q[F[:, 2]] - Q[F[:, 0]], Q[F[:, 3]] - Q[F[:, 1]])
                n = np.zeros_like(Q)
                for k in range(4):
                    np.add.at(n, F[:, k], fn)
                n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
                for i in np.where(self.free > 0)[0]:
                    q, m = Vector(Q[i]), Vector(n[i])
                    push = 0.0
                    h = tree.ray_cast(q, m, 0.032)
                    if h[0] is not None and h[1] @ m > 0.2:
                        push = h[3] + gap
                        bad += 1
                    else:
                        h = tree.ray_cast(q, -m, gap)
                        if h[0] is not None:
                            push = gap - h[3]
                    if push > L[i] and moved[i] < 0.045:
                        L[i] = push
                        d = np.linalg.solve(MM[i, :3, :3], np.array(m) * push)
                        Dv[i] = d * min(1, push / max(np.linalg.norm(d), 1e-9))
            print("CAPE clear", rd, "through", bad, "most %.1f mm" % (1000 * L.max()))
            for _ in range(4):
                Dv = self.ease(Dv, 0.6) * self.free[:, None]
            self.P = self.P + 1.6 * Dv
            moved += np.linalg.norm(1.6 * Dv, axis=1)
        return self

    @classmethod
    def of(cls, o, arm, fixed):
        """a garment already made and weighted, to be let out the same way; fixed(points) says which stay"""
        s = cls.__new__(cls)
        s.names = bones(arm)
        s.P, s.W = verts(o), weights(o, s.names)
        s.F = [(list(p.vertices) + [p.vertices[-1]])[:4] for p in o.data.polygons]
        nb = [set() for _ in s.P]
        for f in s.F:
            for k in range(4):
                nb[f[k]] |= {f[k - 1], f[(k + 1) % 4]}
        for i, q in enumerate(nb):
            q.discard(i)
            if not q:
                q.add(i)
        ip, jp = np.concatenate([[i] * len(q) for i, q in enumerate(nb)]), np.concatenate([sorted(q) for q in nb])
        dg = np.bincount(ip, minlength=len(s.P))[:, None]

        def ease(X, k=0.5):
            Y = np.zeros_like(X)
            np.add.at(Y, ip, X[jp])
            return X * (1 - k) + k * Y / dg
        s.ease, s.free = ease, np.where(fixed(s.P), 0.0, 1.0)
        return s

    def back_to(self, o):
        Mi = np.linalg.inv(np.array(o.matrix_world))
        for v, p in zip(o.data.vertices, self.P):
            v.co = Mi[:3, :3] @ p + Mi[:3, 3]

    def press(self, under, z0=0.86, z1=1.47):
        """flat against his back where the pack lies on it"""
        D = bpy.data.objects
        T = []
        for n in under:
            T.append(BVHTree.FromPolygons(verts(D[n]).tolist(), [p.vertices[:] for p in D[n].data.polygons]))
        P = self.P.copy()
        for i, p in enumerate(self.P):
            if p[1] < 0.05 or not self.free[i]:
                continue
            h = [t.ray_cast(Vector((p[0], 0.6, p[2])), Vector((0, -1, 0)), 0.6) for t in T]
            h = [q[0].y for q in h if q[0] is not None]
            if not h:
                continue
            k = S((0.175 - abs(p[0])) / 0.045) * S((p[2] - z0) / 0.05) * S((z1 - p[2]) / 0.05)
            y = max(h) + 0.009
            if p[1] > y:
                P[i, 1] = y + (p[1] - y) * (1 - 0.88 * k)
        d = P - self.P
        self.P = self.P + 0.7 * d + 0.3 * self.ease(d, 0.6) * self.free[:, None]
        return self

    def mesh(self, name, material):
        me = bpy.data.meshes.new(name)
        F, U = [], []
        P = self.P
        for f, u in zip(self.F, self.U):                                     # cut each square along its shorter side
            k = 0 if np.linalg.norm(P[f[0]] - P[f[2]]) <= np.linalg.norm(P[f[1]] - P[f[3]]) else 1
            for t in ((0, 1, 2), (0, 2, 3)):
                F.append([f[(q + k) % 4] for q in t])
                U += [u[(q + k) % 4] for q in t]
        me.from_pydata([tuple(p) for p in P], [], F)
        lay = me.uv_layers.new(name="UVMap")
        for l, u in zip(lay.data, U):
            l.uv = u
        for p in me.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        me.materials.append(bpy.data.materials[material])
        put_weights(o, self.W, self.names)
        return o
