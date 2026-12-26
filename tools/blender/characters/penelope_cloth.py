"""Penelope: her gown's skirt, hung and taught by the villager's cloak tool, the apron that lies on the skirt, and the shawl laid round her.

What is new here against Athena's (athena_goddess_cloth.py):
  - the skirt is CLOSED: the drape's two free edges are tied to each other down the middle of the back, and made one again after the bones are taught;
  - the apron is the skirt's own front let out a finger, with the skirt's own weights, so the two can never cross;
  - the shawl is not hung at all: hung cloth stood off her like a cape. Its grid is laid on her body with her arms at her sides, pulled taut over the hollows, and every row runs from the knot round her and back to the knot, as the folds of a tied
    shawl do.
"""
import hashlib
import math
import os

import bmesh
import numpy as np

import athena_goddess_cloth as K
import villager_cloak as VK

TAU = 2 * math.pi

# ------------------------------------------------------------------ the skirt
SNC, SNR, SHEM = 56, 20, 0.100
SKIRT = [(1.100, 0.124, 0.110, 0.098, 0.004), (1.070, 0.141, 0.118, 0.116, 0.009), (1.030, 0.161, 0.128, 0.140, 0.016), (0.980, 0.177, 0.139, 0.160, 0.023), (0.920, 0.190, 0.149, 0.170, 0.029), (0.800, 0.212, 0.172, 0.192, 0.036),
         (0.500, 0.244, 0.206, 0.218, 0.042), (0.100, 0.276, 0.240, 0.246, 0.046)]                  # height, half width, front, back, centre y
PLEATS = 21


def skirt_z():
    top = [1.100, 1.070, 1.030, 0.985]
    k = SNR - len(top) + 1
    return np.array(top + [top[-1] + (SHEM - top[-1]) * (j + 1) / k for j in range(k)])


def skirt_cut(old_top=None):
    P = np.zeros((SNR + 1, SNC + 1, 3))
    th = math.pi + TAU * np.linspace(0, 1, SNC + 1)                              # from the middle of her back, by her right, her front, her left, and back
    for j, z in enumerate(skirt_z()):
        rx, rf, rb, cy = (VK.lerp_table([(r[0], r[k]) for r in SKIRT], z) for k in (1, 2, 3, 4))
        c = np.cos(th)
        f = np.clip((0.98 - z) / 0.7, 0, 1)
        k = 1 + 0.050 * f * np.sin(th * 11 + 0.4)
        P[j] = np.stack([rx * k * np.sin(th), cy - np.where(c > 0, rf, rb) * k * c, np.full_like(th, z)], 1)
    return P


class Closed(VK.Cloth):
    """a cloth whose first and last columns are one"""

    def __init__(self, P):
        super().__init__(P)
        n, m = P.shape[:2]
        r = np.arange(n)

        def add(ra, ca, rb, cb, k):
            a, b = (ra, np.full(len(ra), ca % m)), (rb, np.full(len(rb), cb % m))
            self.sets.append((a, b, np.linalg.norm(P[a] - P[b], axis=1), k))
        add(r, 0, r, -1, 1.0), add(r, 1, r, -2, 0.16)
        for k in (0, 1):
            q = r[:-1][k::2]
            add(q, 1, q + 1, -1, 0.35), add(q, -2, q + 1, 0, 0.35)


def skirt_solids(M, H):
    x = lambda p: (M["pelvis"] @ np.array([*p, 1.0]))[:3]
    C = []
    for s in "lr":
        t, k, f = H["thigh_" + s], H["calf_" + s], H["foot_" + s]
        C.append((t, t + (k - t) * 0.35, 0.066, 0.082))                          # slimmer at the hip than her own body, which is not there: a ball at the hip joint gives the skirt a corner
        C.append((t + (k - t) * 0.35, k, 0.082, 0.086))
        C.append((k, k + (f - k) * 0.4, 0.088, 0.078))
        C.append((k + (f - k) * 0.4, f, 0.078, 0.060))
        C.append((f, f + (f - k) * 0.10, 0.060, 0.056))                          # her heel, in its shoe
    C.append((x((-0.055, 0.030, 1.00)), x((0.055, 0.030, 1.00)), 0.098, 0.098))
    C.append((x((-0.062, 0.040, 0.93)), x((0.062, 0.040, 0.93)), 0.104, 0.104))
    return [np.concatenate([np.asarray(a), np.asarray(b), [r0, r1]]) for a, b, r0, r1 in C]


# ------------------------------------------------------------------ the shawl
# It is not hung by the drape: a shawl wrapped close is laid on her instead, further down (Shawl), standing with her arms at her sides, and taken back to the bind pose.


# ------------------------------------------------------------------ running the tool
def run(kind, arm, src):
    """-> rest (rows, cols, 3), weights (rows, cols, bones), bones. Kept in TEMP under a print of everything it depends on."""
    names = ("NC", "NR", "PIN", "BONES", "cut", "solids", "SHOULDER", "ELBOW", "WRIST", "Cloth")
    keep = {k: getattr(VK, k) for k in names}
    VK.SHOULDER, VK.ELBOW, VK.WRIST = (0.160, 0.055, 1.412), (0.226, 0.075, 1.182), (0.255, -0.030, 0.950)
    VK.NC, VK.NR, VK.PIN, VK.cut, VK.solids, VK.Cloth = SNC, SNR, 3, skirt_cut, skirt_solids, Closed
    VK.BONES = list(K.SBONES)
    Closed.catch = lambda self, M, H: None
    top = skirt_cut()
    w = K.near_weights(top[:VK.PIN].reshape(-1, 3), src, VK.BONES)
    w = w.reshape(VK.PIN, VK.NC + 1, -1)
    w[:, 0] = w[:, -1] = (w[:, 0] + w[:, -1]) / 2
    w = w.reshape(-1, w.shape[-1])
    me = open(__file__).read().split("# ---- after the drape")[0]
    cut = me.split("# ------------------------------------------------------------------ the shawl")[0]
    text = open(VK.__file__).read() + cut + "2"
    key = hashlib.sha1((kind + text).encode() + np.round(w, 2).tobytes() + np.round(top, 3).tobytes()).hexdigest()[:12]
    path = os.path.join(os.environ.get("TEMP", "/tmp"), "penelope_%s_%s.npz" % (kind, key))
    if not os.path.exists(path):
        rest, W, T, Ms, So, tag = VK.drape(arm, top, w)
        np.savez(path, rest=rest, W=W, T=T, Ms=Ms, So=np.stack(So), tag=np.array(tag))
    d = np.load(path)
    rest, W, tag = d["rest"], d["W"], [str(t) for t in d["tag"]]
    shape = (VK.NR + 1, VK.NC + 1, -1)
    W = over_heels(rest.reshape(shape), W.reshape(shape).copy(), list(VK.BONES)).reshape(-1, len(VK.BONES))
    rest = settle(d["T"], d["Ms"], rest.copy(), W, d["So"], [VK.COUNT.get(t, 1) / tag.count(t) for t in tag], VK.PIN * (VK.NC + 1), kind)
    n, m, bones = VK.NR + 1, VK.NC + 1, list(VK.BONES)
    for k, v in keep.items():
        setattr(VK, k, v)
    return rest.reshape(n, m, 3), W.reshape(n, m, -1), bones


# ---- after the drape
def over_heels(G, W, bones):
    """the back of the skirt rides the calf that kicks it: her heel goes up behind her at every step of the jog, and a cloth that hung still would let it through"""
    z = G[..., 2]
    a0 = np.interp(-z, [-0.95, -0.75, -0.55, -0.40, -0.10], [0.0, 0.35, 0.75, 0.92, 0.96])
    back = np.clip((G[..., 1] + 0.02) / 0.08, 0, 1)
    knee = np.clip((0.62 - z) / 0.22, 0, 1)
    knee = knee * knee * (3 - 2 * knee)
    out, L = np.zeros_like(W), []
    left = np.clip(G[..., 0] / np.interp(-z, [-0.80, -0.20], [0.12, 0.13]) + 0.5, 0, 1)
    left = left * left * (3 - 2 * left)
    for s, k in (("l", left), ("r", 1 - left)):
        out[..., bones.index("thigh_" + s)], out[..., bones.index("calf_" + s)] = k * (1 - knee), k * knee
    a = (a0 * back)[..., None]
    out = W * (1 - a) + out * a
    for _ in range(4):
        S = wrap(out, 1)
        S = (S[:, :-2] + 2 * S[:, 1:-1] + S[:, 2:]) / 4
        S[1:-1] = (S[:-2] + 2 * S[1:-1] + S[2:]) / 4
        S[:3] = out[:3]
        out = S
    return K.four(out)


def settle(T, Mats, rest, W, solid, count, npin, kind, rounds=7, stiff=0.6):
    """the villager's `teach` with the weights given: only the places in the bind pose are sought, and where the cloth is still inside her it is asked for more"""
    from scipy.sparse import coo_matrix, identity, kron
    from scipy.sparse.linalg import spsolve
    F, V = T.shape[:2]
    T, base, pinned = T.copy(), T.copy(), rest[:npin].copy()
    fw = np.asarray(count, float) * F / np.sum(count)
    L = VK.grid_laplacian(VK.NR + 1, VK.NC + 1)
    LL = kron(L.T @ L, identity(3)).tocsr()
    rows = np.repeat(np.arange(V * 3).reshape(V, 3), 3, axis=1).ravel()
    cols = np.tile(np.arange(V * 3).reshape(V, 3), (1, 3)).ravel()
    MM = np.einsum("vb,fbij->vfij", W, Mats)
    A = MM[:, :, :3, :3]
    N = np.einsum("vfki,f,vfkj->vij", A, fw, A) + 0.01 * F * np.eye(3)
    N[:npin] = 1e7 * np.eye(3)
    Q = (coo_matrix((N.reshape(V, 9).ravel(), (rows, cols)), (3 * V, 3 * V)).tocsr() + stiff * F * LL).tocsc()
    first = rest.copy()
    for rd in range(rounds):
        y = T.transpose(1, 0, 2) - MM[:, :, :3, 3]
        r = np.einsum("vfki,f,vfk->vi", A, fw, y) + 0.01 * F * first
        r[:npin] = 1e7 * pinned
        rest = spsolve(Q, r.ravel()).reshape(V, 3)
        rest[:npin] = pinned
        out = VK.skin(rest, W, Mats)
        pen = 0
        for f in range(F):
            d = VK.push_out(out[f].copy(), solid[f], extra=0.014) - out[f]
            pen += (np.linalg.norm(d, axis=1) > 0.012).sum()
            T[f] = T[f] + 0.8 * d
    err = np.linalg.norm(out - base, axis=2)
    print("SETTLED", kind, "mean mm %.1f p95 %.1f" % (1000 * err.mean(), 1000 * np.percentile(err, 95)), "still in a solid %.2f%%" % (100 * pen / (F * V)))
    return rest


def wrap(A, k):
    """k more columns on each side of a closed grid"""
    return np.concatenate([A[:, -1 - k:-1], A, A[:, 1:1 + k]], 1)


def weld(G, W, rounds=6, reach=5):
    """the two edges down her back made one, and the join eased out over a hand's breadth"""
    for A in (G, W):
        A[:, 0] = A[:, -1] = (A[:, 0] + A[:, -1]) / 2
        m = A.shape[1] - 1
        near = np.minimum(np.arange(m + 1), m - np.arange(m + 1))
        k = np.clip(1 - near / reach, 0, 1)[None, :, None]
        for _ in range(rounds):
            B = wrap(A, 1)
            S = (B[:, :-2] + 2 * B[:, 1:-1] + B[:, 2:]) / 4
            A[:] = A * (1 - k) + S * k
            A[:, 0] = A[:, -1]
    return G, W


def own_leg(W, G, bones, hard=1.45):
    """low on the front each half goes with its own leg, and the change from one to the other is quick: a slow one left the shin bare on the inner side when she runs"""
    i = {n: bones.index(n) for n in ("thigh_l", "thigh_r", "calf_l", "calf_r", "pelvis", "spine_02")}
    out = W.copy()
    a = np.clip((0.72 - G[..., 2]) / 0.25, 0, 1) * np.clip((0.02 - G[..., 1]) / 0.06, 0, 1)
    l, rr = W[..., i["thigh_l"]] + W[..., i["calf_l"]], W[..., i["thigh_r"]] + W[..., i["calf_r"]]
    legs = np.maximum(l + rr, 1e-6)
    share = np.clip((l / legs - 0.5) * (1 + (hard - 1) * a) + 0.5, 0, 1)
    calf = (W[..., i["calf_l"]] + W[..., i["calf_r"]]) / legs
    h = 0.6 * a * (1 - 0.8 * np.exp(-(G[..., 0] / 0.045) ** 2))                   # and less of her hips, but for the middle, which hangs between her knees
    rest = (W[..., i["pelvis"]] + W[..., i["spine_02"]]) * h
    out[..., i["pelvis"]] *= 1 - h
    out[..., i["spine_02"]] *= 1 - h
    for q, k in (("l", share), ("r", 1 - share)):
        out[..., i["thigh_" + q]] = (legs + rest) * k * (1 - calf)
        out[..., i["calf_" + q]] = (legs + rest) * k * calf
    return K.four(out)


class Skirt:
    """the skirt's surface before its pleats: s 0 to 1 round her from the middle of her back by her right side, r down in rows"""

    def __init__(self, arm, src):
        G, W, self.bones = run("skirt", arm, src)
        G, W = weld(G, W)
        keep = K.skirt_cut
        K.skirt_cut = skirt_cut
        G, W = K.over_knees(G, W, self.bones)
        K.skirt_cut = keep
        G, W = weld(G, W, 2, 3)
        W = own_leg(W, G, self.bones)
        G = G.copy()
        low = np.clip((0.75 - G[..., 2]) / 0.3, 0, 1) * np.clip((0.0 - G[..., 1]) / 0.08, 0, 1)
        G[..., 1] -= 0.016 * low * np.exp(-((np.abs(G[..., 0]) - 0.07) / 0.07) ** 2)   # room for her shins
        G[..., 1] += 0.020 * np.clip((0.32 - G[..., 2]) / 0.12, 0, 1) * np.clip((G[..., 1] - 0.08) / 0.08, 0, 1)   # and for her heels
        for _ in range(10):                                                       # the hip in one round line from the waist: no corner where the held rows end
            G[2:7, :, :2] = 0.5 * G[2:7, :, :2] + 0.25 * (G[1:6, :, :2] + G[3:8, :, :2])
        self.Z = Z = skirt_z()
        mid = (G[:, 1:] + G[:, :-1]) / 2                                         # the drape's cloth shared out evenly along each row (see athena_goddess_cloth.skirt)
        give = 1 + 1.2 * np.exp(-(mid[..., 0] / 0.10) ** 2) * np.clip((0.06 - mid[..., 1]) / 0.06, 0, 1) * np.clip((1.00 - mid[..., 2]) / 0.65, 0, 1)
        arc = np.concatenate([np.zeros((G.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2) * give, axis=1)], 1)
        arc /= arc[:, -1:]
        for _ in range(16):
            arc[1:-1] = (arc[:-2] + 2 * arc[1:-1] + arc[2:]) / 4
        self.arc = arc
        self.pad = 3
        self.G, self.W = wrap(G, 3), wrap(W, 3)
        self.n = K.normals(self.G)

    def at(self, r, s):
        """places, outward directions and weights at rows r (fractional) and s"""
        r, s = np.broadcast_arrays(np.asarray(r, float), np.asarray(s, float))
        c = np.zeros(r.shape)
        R = self.arc.shape[0]
        cols = np.arange(self.arc.shape[1])
        r0 = np.clip(np.floor(r).astype(int), 0, R - 2)
        for q in np.unique(r0):
            m = r0 == q
            f = r[m] - q
            c[m] = np.interp(s[m], self.arc[q], cols) * (1 - f) + np.interp(s[m], self.arc[q + 1], cols) * f
        c = c + self.pad
        P, n, w = K.resample(self.G, r, c), K.resample(self.n, r, c), K.resample(self.W, r, c)
        return P, n / np.linalg.norm(n, axis=-1, keepdims=True), w

    def row(self, z):
        return np.interp(-np.asarray(z, float), -self.Z, np.arange(len(self.Z)))


APRON = 0.232                                                                    # how far the apron reaches round her each way, as a part of the whole round
AHEM = 0.196


def phase(s, v):
    """the skirt's folds (v 1 at the waist, 0 at the hem): shared with the painting"""
    return s * PLEATS + (0.22 * np.sin(s * TAU * 4) + 0.10 * np.sin(s * TAU * 9 + 1)) * np.clip(1.15 - v, 0, 1)


def fold(s, v):
    a = np.abs(np.cos(np.pi * phase(s, v))) ** 0.8
    return a * (0.75 + 0.25 * np.sin(s * TAU * 5 + 2.0 * v))


def aphase(a, v):
    return a * 11 + (0.55 * np.sin(a * 9.0) + 0.22 * np.sin(a * 23 + 1)) * np.clip(1.2 - v, 0, 1)


def afold(a, v):
    return np.abs(np.cos(np.pi * aphase(a, v))) ** 0.9 * (0.62 + 0.38 * np.sin(a * 17 + 3 * v))


def under_apron(s, z):
    return np.clip((APRON + 0.004 - np.abs(s - 0.5)) / 0.02, 0, 1) * np.clip((z - AHEM + 0.02) / 0.05, 0, 1)


def skirt(S, uv):
    """the gown's skirt; uv(a, b) places the picture"""
    k = SNC * 2 + 1
    s = np.linspace(0, 1, k)[None, :]
    r = np.arange(SNR + 1, dtype=float)[:, None]
    P, n, w = S.at(r, s)
    v = ((S.Z - S.Z[-1]) / (S.Z[0] - S.Z[-1]))[:, None]
    f = np.interp(-S.Z, [-1.10, -1.05, -0.95, -0.6, -0.10], [0.003, 0.005, 0.0075, 0.0125, 0.0190])[:, None]
    hid = under_apron(s, S.Z[:, None])
    P = P + n * ((fold(s, v) - 0.40) * 1.4 * f * (1 - 0.85 * hid) - 0.004 * hid)[..., None]
    P[-1, :, 2] += 0.005 * np.sin(s[0] * TAU * 5) + 0.003 * np.sin(s[0] * TAU * 12)
    P[:, 0] = P[:, -1] = (P[:, 0] + P[:, -1]) / 2
    U = np.stack(np.broadcast_arrays(s, v), 2)
    U = np.array([[uv(a, b) for a, b in q] for q in U])
    o = K.grid_mesh("Penelope_Skirt", P, w, S.bones, U)
    # what the apron always covers is left out: two cloths that turn together over a knee cannot then show through each other
    keep = lambda q: abs(q % k / (k - 1) - 0.5) > APRON - 0.020 or S.Z[q // k] < AHEM + 0.020
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.index_update()
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if not any(keep(v.index) for v in q.verts)], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    return o


def turned(arm, bones, P, n, W, F):
    """which of the faces F a movement turns over, where the cloth folds between her legs"""
    import bpy                                                                   # here, not above: what stands above is part of the drape's print in TEMP
    P, n, W, F = P.reshape(-1, 3), n.reshape(-1, 3), K.four(np.asarray(W).reshape(-1, len(bones))), np.asarray(F)
    bad = np.zeros(len(F), bool)
    H = np.concatenate([P, np.ones((len(P), 1))], 1)
    arm.animation_data_create()
    for c in ("Walk_Loop", "Jog_Fwd_Loop", "Fixing_Kneeling", "Sword_Attack", "Idle_Loop"):
        a = bpy.data.actions[c]
        arm.animation_data.action = a
        arm.animation_data.action_slot = a.slots[0]
        for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1, 2):
            bpy.context.scene.frame_set(f)
            M = np.array([np.array(arm.pose.bones[b].matrix @ arm.data.bones[b].matrix_local.inverted()) for b in bones])
            V = np.einsum("vb,bij->vij", W, M)
            q, m = np.einsum("vij,vj->vi", V, H)[:, :3], np.einsum("vij,vj->vi", V[:, :3, :3], n)
            g = np.cross(q[F[:, 1]] - q[F[:, 0]], q[F[:, 2]] - q[F[:, 0]])
            bad |= (g * m[F].sum(1)).sum(1) < 0
    arm.animation_data.action = None
    bpy.context.scene.frame_set(0)
    return bad


def apron(S, uv, inside, arm):
    """breast cloth apart, the apron is the skirt's front let out: it can only go where the skirt goes. With it comes its low half once more, 1 mm
    further in, in the gown's blue: what is seen from behind when a run lifts the hem there"""
    k, R = 53, 19
    a = np.linspace(0, 1, k)
    s = (0.5 - APRON + 2 * APRON * a)[None, :]
    z = np.linspace(1.104, AHEM, R)[:, None]
    r = S.row(np.minimum(z, 1.0999))
    P, n, w = S.at(r, s)
    v = (z - AHEM) / (1.104 - AHEM)
    f = np.interp(-z, [-1.10, -1.02, -0.9, -0.5, -0.19], [0.0035, 0.0060, 0.0085, 0.0120, 0.0150])
    off = 0.0085 + 0.0055 * np.clip((1.05 - z) / 0.3, 0, 1) + 0.012 * np.clip((0.36 - z) / 0.12, 0, 1) + f * afold(a[None, :], v)
    edge = np.minimum(np.arange(k), k - 1 - np.arange(k))[None, :]
    off = np.where(edge == 0, 0.003, np.where(edge == 1, np.maximum(off * 0.8, 0.010), off))
    P = P + n * off[..., None]
    P[0, :, 2] = 1.104
    U = np.stack(np.broadcast_arrays(a[None, :], v), 2)
    U = np.array([[uv(p, q) for p, q in row] for row in U])
    j = R - 5
    IU = np.stack(np.broadcast_arrays(s, (z - S.Z[-1]) / (S.Z[0] - S.Z[-1])), 2)[j:]
    o = K.grid_mesh("Penelope_Lining", (P - n * 0.0008)[j:], np.asarray(w)[j:], S.bones, np.array([[inside(p, q) for p, q in row] for row in IU]))
    out = K.grid_mesh("Penelope_Apron", P, w, S.bones, U)
    for q in (out, o):                                                           # cut along the same corners, or one stands before the other wherever a square is bent
        bm = bmesh.new()
        bm.from_mesh(q.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="FIXED")
        bm.to_mesh(q.data)
        bm.free()
    F = np.array([f.vertices[:] for f in o.data.polygons])
    side = np.cross(P[j:].reshape(-1, 3)[F[:, 1]] - P[j:].reshape(-1, 3)[F[:, 0]], P[j:].reshape(-1, 3)[F[:, 2]] - P[j:].reshape(-1, 3)[F[:, 0]])
    if (side * n[j:].reshape(-1, 3)[F[:, 0]]).sum() < 0:
        F = F[:, ::-1]
    bad = turned(arm, S.bones, P[j:], n[j:], np.asarray(w)[j:], F)
    print("LINING left out where a fold turns over:", int(bad.sum()), "of", len(bad))
    bm = bmesh.new()                                                             # there its blue would show in front
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(bad)], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    o.data.flip_normals()                                                        # it faces her legs
    return out, o


# half of the shawl's inner edge, from the knot at her breast up the side of her neck to the nape (across, back, height; back None: it lies on her there), and half of its outer one (angle from the front, height)
INNER = [(0.003, None, 1.368), (0.012, None, 1.390), (0.027, None, 1.418), (0.042, None, 1.448), (0.0590, -0.006, 1.478), (0.0655, 0.024, 1.500), (0.0645, 0.056, 1.514), (0.0490, 0.088, 1.523), (0.0250, 0.1055, 1.527), (0.0, 0.1095, 1.528)]
OUTER = [(3, 1.340), (14, 1.322), (32, 1.303), (55, 1.288), (80, 1.272), (103, 1.254), (120, 1.212), (136, 1.158), (150, 1.126), (165, 1.104), (180, 1.088)]
MIDDLE = np.array([0.0, 0.045, 1.22])                                            # what it is wrapped round, seen from here
ROLL = 0.0100                                                                    # how thick its folded edge is


def wfold(s, q):
    """the shawl's folds (q 0 at her neck, 1 at the edge). Every row runs from the knot round her and back to the knot, so a fold that keeps to its row fans out from the knot, over her shoulder and round behind her neck. They are deep near the
    knot and near her neck, and die away down her back and over her arms"""
    x = np.abs(s - 0.5) * 2
    front = np.clip((x - 0.30) / 0.45, 0, 1)
    wob = 0.10 * np.sin(s * TAU * 2 + 0.7) + 0.05 * np.sin(s * TAU * 5 + 2)
    wave = (0.5 + 0.5 * np.sin(TAU * (4.4 * q ** 0.72 + wob + 0.05))) ** 0.75
    deep = np.maximum(np.clip(1.15 - 1.5 * q, 0, 1), front * np.clip(1.25 - q, 0, 1) ** 0.7)
    return wave * deep, front, deep


class Shawl:
    """laid on her as she stands with her arms at her sides: taut from her neck over her shoulders and upper arms, straight across every hollow, and weighted as the gown under it"""

    def __init__(self, arm, gown, extra, over):
        import bpy
        from mathutils import Matrix, Vector
        from mathutils.bvhtree import BVHTree
        names = [b.name for b in arm.data.bones]
        if arm.animation_data:                                                   # whatever clip it was left in
            arm.animation_data.action = None
        for pb in arm.pose.bones:
            pb.matrix_basis = Matrix()
        bpy.context.view_layer.update()
        for s, a in (("l", 1), ("r", -1)):
            pb = arm.pose.bones["upperarm_" + s]
            h = arm.data.bones["upperarm_" + s].head_local
            pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(70 * a), 4, "Y") @ Matrix.Translation(-h) @ arm.data.bones["upperarm_" + s].matrix_local
        bpy.context.view_layer.update()
        M = np.array([np.array(arm.pose.bones[b].matrix @ arm.data.bones[b].matrix_local.inverted()) for b in names])

        def posed(o):
            W = np.zeros((len(o.data.vertices), len(names)))
            g = {q.index: names.index(q.name) for q in o.vertex_groups if q.name in names}
            for v in o.data.vertices:
                for q in v.groups:
                    if q.group in g:
                        W[v.index, g[q.group]] = q.weight
            W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
            P = np.array([v.co[:] + (1.0,) for v in o.data.vertices])
            return np.einsum("vb,bij,vj->vi", W, M, P)[:, :3], W, [p.vertices[:] for p in o.data.polygons]
        GP, GW, GF = posed(gown)
        print("ARM side", GP[np.argmax(GP[:, 0])].round(3))
        trees = [BVHTree.FromPolygons(GP.tolist(), GF)]
        for o in extra:
            P, _, F = posed(o)
            trees.append(BVHTree.FromPolygons(P.tolist(), F))

        def far(a, d, reach):                                                    # the first thing met coming in along -d toward a
            h = [t.ray_cast(Vector(a + d * reach), Vector(-d), reach) for t in trees]
            h = [reach - q[3] for q in h if q[0] is not None]
            return max(h) if h else 0.0
        k, R = 77, 23
        self.k, self.R = k, R
        s = np.linspace(0, 1, k)
        half = 1 - np.abs(2 * s - 1)                                             # 0 at the knot, 1 at the nape
        sg = np.where(s < 0.5, 1.0, -1.0)
        inn = np.array([(x, 0 if y is None else y, z) for x, y, z in INNER])
        for i, (x, y, z) in enumerate(INNER):
            if y is None:
                r = far(np.array([x, 0.06, z]), np.array([0, -1.0, 0]), 0.4)
                inn[i, 1] = 0.06 - r - 0.013
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(inn, axis=0), axis=1))]
        t /= t[-1]
        q = np.interp(half, [0, 0.25, 0.5, 1], [0, 0.30, 0.58, 1])
        N = np.stack([np.interp(q, t, inn[:, c]) for c in range(3)], 1)
        N[:, 0] *= sg
        ang = np.interp(half, np.linspace(0, 1, len(OUTER)), [a for a, _ in OUTER])
        z = np.interp(ang, [a for a, _ in OUTER], [b for _, b in OUTER])
        ang = np.radians(ang)
        ax = np.array([0, 0.045, 0.0])
        E = []
        for a, h, g in zip(ang, z, sg):
            d = np.array([math.sin(a) * g, -math.cos(a), 0])
            E.append(ax + [0, 0, h] + d * max(far(ax + [0, 0, h], d, 0.5), 0.10))
        E = np.array(E)
        rows = np.linspace(0, 1, R) ** 1.15                                      # closer together at her neck, where the folds are
        self.q = rows
        D = np.zeros((R, k, 3))
        rad = np.zeros((R, k))
        for i in range(k):
            a, b = N[i] - MIDDLE, E[i] - MIDDLE
            ra, rb = np.linalg.norm(a), np.linalg.norm(b)
            a, b = a / ra, b / rb
            w = math.acos(np.clip(a @ b, -1, 1))
            for j, f in enumerate(rows):
                d = (math.sin((1 - f) * w) * a + math.sin(f * w) * b) / math.sin(w)
                D[j, i] = d
                rad[j, i] = far(MIDDLE, d, 0.6) if j else ra
        body = rad.copy()
        body[1:] += 0.015
        body[-6:] += 0.004                                                       # it stands off a little at the edge
        low = D * body[..., None] + MIDDLE
        body += 0.014 * np.clip((1.150 - low[..., 2]) / 0.03, 0, 1) * (low[..., 1] > 0.05)      # room for the cord and its bow at the point
        r = body.copy()

        def chord(a, b, da, db):                                                 # where a string pulled straight from one neighbour to the other passes
            c = np.sqrt(np.clip((1 + (da * db).sum(-1)) / 2, 0, 1))
            return 2 * a * b * c / (a + b)
        for _ in range(400):                                                     # taut: no lower than the string
            m = r.copy()
            m[1:-1] = np.maximum(m[1:-1], chord(r[:-2], r[2:], D[:-2], D[2:]) - 0.00015)
            m[:, 1:-1] = np.maximum(m[:, 1:-1], chord(r[:, :-2], r[:, 2:], D[:, :-2], D[:, 2:]) - 0.00015)
            m[0] = body[0]
            r = m
        for _ in range(3):
            m = r.copy()
            m[1:-1, 1:-1] = (r[:-2, 1:-1] + r[2:, 1:-1] + r[1:-1, :-2] + r[1:-1, 2:]) / 4
            r = np.maximum(m, body - 0.004)
            r[0] = body[0]
        r = r + 0.016 * np.sin(math.pi * np.clip(rows / 0.42, 0, 1))[:, None] * np.interp(half, [0.15, 0.45], [0, 1])[None, :]       # thick and loose about her neck: it slopes up to it, it does not stand like a collar
        P = D * r[..., None] + MIDDLE
        n = K.normals(P)
        out = P - MIDDLE
        n *= np.sign((n * out).sum(-1, keepdims=True))
        for _ in range(2):
            n[1:-1] = n[:-2] + 2 * n[1:-1] + n[2:]
            n /= np.linalg.norm(n, axis=-1, keepdims=True)
        f, front, _ = wfold(s[None, :], rows[:, None])
        amp = 0.0040 + 0.0150 * np.maximum(front, np.clip(1 - 1.6 * rows[:, None], 0, 1))
        amp = amp * np.interp(half, [0, 0.12, 0.3], [0.35, 0.8, 1])[None, :]
        P = P + n * (amp * f)[..., None]
        # its weights are the gown's under it, eased
        A = P.reshape(-1, 3)
        W = np.zeros((len(A), len(names)))
        for i in range(0, len(A), 200):
            d = ((A[i:i + 200, None] - GP[None]) ** 2).sum(-1)
            c = np.argsort(d, 1)[:, :10]
            wt = 1 / (np.take_along_axis(d, c, 1) + 2e-4)
            W[i:i + 200] = (GW[c] * wt[..., None]).sum(1) / wt.sum(1, keepdims=True)
        W = W.reshape(R, k, -1)
        for _ in range(8):
            S = W.copy()
            S[1:-1] = (W[:-2] + 2 * W[1:-1] + W[2:]) / 4
            S[:, 1:-1] = (S[:, :-2] + 2 * S[:, 1:-1] + S[:, 2:]) / 4
            W = S
        t = np.interp(half, [0, 0.10, 0.28], [1, 1, 0])[None, :, None]                 # both ends go where the knot goes
        W = W * (1 - t) + np.eye(len(names))[names.index("spine_03")] * t
        W = K.four(W)
        # the folded edge: two rows more, turned in under the first
        up = N - MIDDLE
        up /= np.linalg.norm(up, axis=1, keepdims=True)
        tn = np.gradient(N, axis=0)
        inw = np.cross(tn, up)
        inw /= np.linalg.norm(inw, axis=1, keepdims=True)
        inw *= np.sign((inw * (np.array([0, 0.045, 0]) - N * [1, 1, 0])).sum(1, keepdims=True))
        th = (ROLL * np.interp(half, [0, 0.10, 0.4], [0.4, 0.8, 1.0]))[:, None]
        P[0] = P[0] + up * th * 0.5
        lip = [N + inw * th * 0.45 - up * th * 1.6, N + inw * th * 0.75 - up * th * 0.35]
        P = np.concatenate([np.stack(lip), P])
        W = np.concatenate([W[:1], W[:1], W])
        # what of the gown it always covers, with a hand's breadth to spare at its edges: left out, so that a sleeve cannot come through it
        d = GP - MIDDLE
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        flat = D.reshape(-1, 3)
        near = np.array([np.argmax(flat @ q) for q in d])
        j, i = near // k, near % k
        self.hid = (rows[j] > 0.16) & (rows[j] < 0.80) & (half[i] > 0.12) & ((d * flat[near]).sum(1) > 0.99) & (np.linalg.norm(GP - MIDDLE, axis=1) > 0.6 * r[j, i])
        inv = np.linalg.inv(np.einsum("...b,bij->...ij", W, M))
        self.P = np.einsum("...ij,...j->...i", inv, np.concatenate([P, np.ones(P.shape[:2] + (1,))], -1))[..., :3]
        self.clear(arm, names, W, gown, over)
        self.W, self.bones, self.s = W, names, s
        self.v = np.r_[0.985, 0.995, 1 - rows * 0.98]
        for pb in arm.pose.bones:
            pb.matrix_basis = Matrix()
        bpy.context.view_layer.update()
        self.G = self.P[2:]

    def clear(self, arm, names, W, gown, over):
        """let out wherever a sleeve comes through it in one of her movements"""
        import bpy
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        V, G, F = [], [], []
        for o in [gown] + over:
            w = np.zeros((len(o.data.vertices), len(names)))
            g = {q.index: names.index(q.name) for q in o.vertex_groups if q.name in names}
            for v in o.data.vertices:
                for q in v.groups:
                    if q.group in g:
                        w[v.index, g[q.group]] = q.weight
            b = sum(len(x) for x in V)
            F += [[i + b for i in p.vertices] for p in o.data.polygons if o is not gown or not all(self.hid[i] for i in p.vertices)]
            V.append(np.array([v.co[:] + (1.0,) for v in o.data.vertices]))
            G.append(w / np.maximum(w.sum(1, keepdims=True), 1e-9))
        V, G = np.concatenate(V), np.concatenate(G)
        frames = []
        for c, k in (("Idle_Loop", 5), ("Walk_Loop", 6), ("Jog_Fwd_Loop", 6), ("Fixing_Kneeling", 6), ("Sword_Attack", 6), ("Interact", 5), ("PickUp_Table", 5)):
            a = bpy.data.actions[c]
            arm.animation_data_create()
            arm.animation_data.action = a
            arm.animation_data.action_slot = a.slots[0]
            for f in np.linspace(*a.frame_range, k):
                bpy.context.scene.frame_set(int(f))
                M = np.array([np.array(arm.pose.bones[b].matrix @ arm.data.bones[b].matrix_local.inverted()) for b in names])
                frames.append((c, M, BVHTree.FromPolygons(np.einsum("vb,bij,vj->vi", G, M, V)[:, :3].tolist(), F)))
        arm.animation_data.action = None
        n0 = K.normals(self.P)
        sg = np.sign((n0[12, 38] * (self.P[12, 38] - [0, 0.045, 1.3])).sum())
        for rd in range(9):
            D, L, bad = np.zeros_like(self.P), np.zeros(self.P.shape[:2]), 0
            H = np.concatenate([self.P, np.ones(self.P.shape[:2] + (1,))], -1)
            for c, M, T in frames:
                MM = np.einsum("...b,bij->...ij", W, M)
                Q = np.einsum("...ij,...j->...i", MM, H)[..., :3]
                n = K.normals(Q) * sg
                for j in range(4, Q.shape[0]):
                    for i in range(6, Q.shape[1] - 6):
                        q, m = Vector(Q[j, i]), Vector(n[j, i])
                        push = 0.0
                        h = T.ray_cast(q, m, 0.030)
                        if h[0] is not None and h[1] @ m > 0.2:
                            push = h[3] + 0.007
                            bad += 1
                        else:
                            h = T.ray_cast(q, -m, 0.007)
                            if h[0] is not None:
                                push = 0.007 - h[3]
                        if push > L[j, i]:
                            L[j, i] = push
                            d = np.linalg.solve(MM[j, i, :3, :3], np.array(m) * push)      # where a blend of two bones has squashed it, no further than that all the same
                            D[j, i] = d * min(1, push / max(np.linalg.norm(d), 1e-9))
            print("SHAWL clear", rd, "through", bad, "most %.1f mm" % (1000 * L.max()))
            for _ in range(5):                                                   # its neighbours give with it
                S = D.copy()
                S[3:-1] = (D[2:-2] + 2 * D[3:-1] + D[4:]) / 4
                S[-1] = (D[-2] + 3 * D[-1]) / 4
                S[:, 1:-1] = (S[:, :-2] + 2 * S[:, 1:-1] + S[:, 2:]) / 4
                D = S
            self.P = self.P + 1.6 * D
        for pb in arm.pose.bones:
            pb.matrix_basis.identity()
        bpy.context.view_layer.update()


def shawl(H, uv, uv_fringe):
    """-> the shawl and its fringe"""
    P, w, k = H.P, H.W, H.k
    U = np.array([[uv(a, b) for a in H.s] for b in H.v])
    cloth = K.grid_mesh("Penelope_Shawl", P, w, H.bones, U)
    # the fringe goes on down from the last row, a little fuller than the edge it hangs from
    n = K.normals(P)
    n *= np.sign((n * (P - [0, 0.045, 1.30])).sum(-1, keepdims=True))
    d = P[-1] - P[-3]
    d = d / np.linalg.norm(d, axis=1, keepdims=True)
    F = np.stack([P[-1] - d * 0.004 + n[-1] * 0.002, P[-1] + d * 0.022 + n[-1] * 0.007, P[-1] + d * 0.046 + n[-1] * 0.011])
    a = np.abs(((np.arange(k) / 11) % 2) - 1)
    U = np.array([[uv_fringe(p, b) for p in a] for b in (1.0, 0.5, 0.0)])
    return cloth, K.grid_mesh("Penelope_Fringe", F, np.stack([w[-1]] * 3), H.bones, U)
