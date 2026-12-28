"""Theseus's cloak: one piece of wool gathered right round his shoulders and pinned at the right collarbone, falling behind him to the knee.

Mantle: laid as he stands with his arms at his sides, by telemachus_cloth.py's own method (cast onto what he wears, pulled taut, folded, weighted as the garments under it, turned back to
the bind pose), but a closed ring that starts and ends under the brooch, with folds that run round him and one wide fall behind. Cape's clear(), of(), back_to() and mesh() do the rest."""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import telemachus_cloth as Q
from telemachus_cloth import CEN, MIDDLE, S, arms_down, bones, four, matrices, nearest, rest, skin, skirt_w, verts, weights

K, CAP, FALL = 89, 14, 16                                                    # columns round him, rows of the part on his shoulders, rows of the fall
A0, A1 = -48.0, 320.0                                                        # from the brooch over his chest, his left arm, his back and his right arm to the brooch again, and 8 degrees under itself
LEFT, RIGHT = 104.0, 240.0                                                   # between these it goes on down
# degrees: how low the part on his shoulders comes
EDGE = ((-48, 1.418), (-30, 1.392), (0, 1.358), (30, 1.318), (58, 1.272), (84, 1.222), (104, 1.205), (180, 1.215), (240, 1.232), (262, 1.262), (286, 1.318), (304, 1.372), (320, 1.412))


class Mantle(Q.Cape):
    def __init__(self, arm, garments, trunk, uv, edge):
        """garments: all it lies on; trunk: those of them that are not on the arms. uv(part, across, down) -> (u, v); edge(angle): the neck of his tunic"""
        import bpy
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
        cols = np.where((deg >= LEFT) & (deg <= RIGHT))[0]
        back = (1 - np.cos(ang)) / 2                                         # 0 at his breastbone, 1 at his spine
        N = np.array([edge(a)[:] for a in ang]) + flat * (0.024 - 0.006 * back)[:, None] - np.array([0, 0, 0.018])
        zh = np.interp(deg, *zip(*EDGE))
        E = np.array([CEN + [0, 0, z] + d * max(far(CEN + [0, 0, z], d, 0.5), 0.10) for d, z in zip(flat, zh)])
        rows = np.linspace(0, 1, CAP)
        DD, rad = np.zeros((CAP, K, 3)), np.zeros((CAP, K))
        wide = np.zeros(K)
        for i in range(K):
            a, b = N[i] - MIDDLE, E[i] - MIDDLE
            wide[i] = np.linalg.norm(N[i] - E[i])
            a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
            w = math.acos(np.clip(a @ b, -1, 1))
            for j, f in enumerate(rows):
                d = (math.sin((1 - f) * w) * a + math.sin(f * w) * b) / math.sin(w)
                DD[j, i], rad[j, i] = d, far(MIDDLE, d, 0.6)
        body = rad + 0.010
        r = body.copy()

        def chord(a, b, da, db):
            q = np.sqrt(np.clip((1 + (da * db).sum(-1)) / 2, 0, 1))
            return 2 * a * b * q / (a + b)
        for _ in range(250):                                                 # taut
            m = r.copy()
            m[1:-1] = np.maximum(m[1:-1], chord(r[:-2], r[2:], DD[:-2], DD[2:]) - 0.0004)
            m[:, 1:-1] = np.maximum(m[:, 1:-1], chord(r[:, :-2], r[:, 2:], DD[:, :-2], DD[:, 2:]) - 0.0004)
            r = m
        for _ in range(3):
            m = r.copy()
            m[1:-1, 1:-1] = (r[:-2, 1:-1] + r[2:, 1:-1] + r[1:-1, :-2] + r[1:-1, 2:]) / 4
            r = np.maximum(m, body - 0.002)
        up = DD * r[..., None] + MIDDLE
        # folds: they run round him from the brooch and back to it, close there and deep over the arms
        f = rows[:, None]
        ph = 2 * math.pi * (3.1 * f ** 0.85) + 0.9 * np.sin(1.3 * ang + 0.6)[None] + 0.5 * np.sin(2.9 * ang + 1)[None]
        fold = np.sin(ph)
        amp = np.clip(wide / 0.22, 0.30, 1.0)[None] * (0.0045 + 0.0075 * S(f / 0.6))
        run = S((deg - LEFT) / 20) * S((RIGHT - deg) / 20)                    # behind, the folds of the fall take over lower down
        amp = amp * (1 - 0.75 * run[None] * S((f - 0.35) / 0.4))
        up = up + DD * (amp * (0.5 + 0.8 * fold))[..., None]
        lap = S((deg - 306) / 10)                                            # the last of it lies on the first
        up = up + DD * (0.0065 * lap)[None, :, None]
        up[0] = up[1] + (N - up[1]) * 0.0 - DD[1] * 0.012 + np.array([0, 0, 0.002])          # the top edge turned in

        # the fall
        t = (cols - cols[0]) / (cols[-1] - cols[0])                           # 0 behind his left arm, 1 behind his right
        P = np.zeros((FALL + 1, len(cols), 3))
        P[0] = up[-1][cols]
        v = P[0] - CEN
        a0, r0, z0 = np.arctan2(v[:, 0], -v[:, 1]) % (2 * math.pi), np.hypot(v[:, 0], v[:, 1]), v[:, 2]
        mid, lo = np.radians(102 + 156 * t), np.radians(82 + 192 * t)
        hem = 0.440 + 0.080 * t + 0.020 * np.sin(6 * t + 1) + 0.010 * np.sin(17 * t)
        dn = np.arange(FALL + 1)[:, None] / FALL
        zz = z0[None] + (hem - z0)[None] * dn
        AA, B = np.zeros((FALL + 1, len(cols))), np.zeros((FALL + 1, len(cols)))
        for j in range(FALL + 1):
            q = S((z0 - zz[j]) / 0.16)
            AA[j] = a0 * (1 - q) + (mid + (lo - mid) * S((1.02 - zz[j]) / 0.5)) * q
            for i in range(len(cols)):
                d = np.array([math.sin(AA[j, i]), -math.cos(AA[j, i]), 0])
                B[j, i] = far(CEN + [0, 0, zz[j, i]], d, 0.5, trunk) if j else 0
        for _ in range(4):
            B[1:] = np.maximum(B[1:], 0.25 * (np.roll(B, 1, 1) + np.roll(B, -1, 1))[1:] + 0.5 * B[1:])
        R = B + 0.012
        R[0] = r0
        for j in range(1, FALL + 1):                                         # it hangs: straight down from what it last lay on
            R[j] = np.maximum(R[j], R[j - 1] - (0.022 if j < 4 else 0.002))
        for _ in range(3):
            R[1:-1] = np.maximum(R[1:-1] * 0.5 + 0.25 * (R[:-2] + R[2:]), B[1:-1] + 0.008)
        g = np.sin(2 * math.pi * 5.2 * t + 1.6 * np.sin(2.2 * t * math.pi) + 0.9 * dn)
        g = g * 0.8 + 0.25 * np.sin(2 * math.pi * 10.7 * t + 2 * dn)
        R = R + S(dn / 0.3) * (0.006 + 0.020 * dn) * (g + 0.35)
        for j in range(1, FALL + 1):
            P[j] = CEN + np.stack([R[j] * np.sin(AA[j]), -R[j] * np.cos(AA[j]), zz[j]], 1)

        # one mesh
        F, U = [], []

        def quad(ids, uvs):
            F.append(ids)
            U.append(uvs)
        for j in range(CAP - 1):
            for i in range(K - 1):
                quad([j * K + i, (j + 1) * K + i, (j + 1) * K + i + 1, j * K + i + 1], [uv("cap", c[i], rows[j]), uv("cap", c[i], rows[j + 1]), uv("cap", c[i + 1], rows[j + 1]), uv("cap", c[i + 1], rows[j])])
        m = len(cols)
        ids = np.zeros((FALL + 1, m), int)
        ids[0] = (CAP - 1) * K + cols
        ids[1:] = CAP * K + np.arange(FALL * m).reshape(FALL, m)
        for j in range(FALL):
            for i in range(m - 1):
                q = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)]
                quad([int(ids[a, b]) for a, b in q], [uv("back", b / (m - 1), a / FALL) for a, b in q])
        P = np.concatenate([up.reshape(-1, 3), P[1:].reshape(-1, 3)])
        GP, GW = np.concatenate([G[n][0] for n in garments]), np.concatenate([G[n][1] for n in garments])
        W = nearest(P, GP, GW)
        nb = [[] for _ in P]
        for q in F:
            for k in range(4):
                nb[q[k]] += [q[k - 1], q[(k + 1) % 4]]
        nb = [sorted(set(q)) for q in nb]
        ip, jp = np.concatenate([[i] * len(q) for i, q in enumerate(nb)]), np.concatenate(nb)
        count = np.bincount(ip, minlength=len(P))[:, None]

        def ease(X, k=0.5):
            Y = np.zeros_like(X)
            np.add.at(Y, ip, X[jp])
            return X * (1 - k) + k * Y / count
        armb = [k for k, n in enumerate(names) if n.startswith(("upperarm", "lowerarm", "hand", "clavicle"))]
        for j in range(FALL + 1):                                            # the fall hangs from his back and hips, not from his arms, and lies on a calf when he bends the knee
            q = ids[j]
            w = W[q].copy()
            w[:, armb] *= 1 - S(j / 3)
            w += 1e-6
            w /= w.sum(1, keepdims=True)
            k = S((1.06 - P[q, 2]) / 0.05)[:, None]
            h = skirt_w(P[q], names)
            low = 0.50 * S((0.68 - P[q, 2]) / 0.16)
            left = 0.5 + 0.5 * np.tanh(P[q, 0] / 0.045)
            h = h * (1 - low[:, None])
            h[:, names.index("calf_l")] += low * left
            h[:, names.index("calf_r")] += low * (1 - left)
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
        self.free[:K] = 0
        self.free[K:2 * K] = 0.4
        for i in (0, 1, 2, K - 3, K - 2, K - 1):                             # held by the pin
            self.free[i:CAP * K:K] *= 0.3
        self.pin = (P[5 * K + 2], [int(5 * K + 2), int(5 * K + K - 3)])
