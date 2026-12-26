"""Penelope: her gown's skirt and her shawl, hung and taught by the villager's cloak tool, and the apron that lies on the skirt.

What is new here against Athena's (athena_goddess_cloth.py):
  - the skirt is CLOSED: the drape's two free edges are tied to each other down the middle of the back, and made one again after the bones are taught;
  - the apron is the skirt's own front let out a finger, with the skirt's own weights, so the two can never cross;
  - the shawl is a short cloth whose lower edge is not level: every column of the grid has its own length (a point behind, short over the arms, both front edges held at the knot).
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
WNC, WNR, WPIN = 60, 16, 4
FRONT = [(1.500, 62), (1.487, 58), (1.470, 50), (1.448, 42), (1.420, 34), (1.395, 25), (1.365, 14), (1.340, 6), (1.250, 5)]                     # where the front edges run: from the sides of her neck down to the knot
CZ = [1.500, 1.487, 1.470, 1.448]
TOP = [(0.076, 0.066, 0.066), (0.098, 0.080, 0.076), (0.128, 0.094, 0.086), (0.164, 0.104, 0.094), (0.196, 0.110, 0.100)]
KNOT = 1.338


def shawl_foot(s):
    """how low the shawl hangs: x 0 down the middle of her back, 1 at the front edges"""
    x = np.abs(np.asarray(s) - 0.5) * 2
    return np.interp(x, [0, 0.08, 0.20, 0.36, 0.50, 0.68, 0.84, 1.0], [1.090, 1.116, 1.164, 1.216, 1.232, 1.236, 1.268, KNOT - 0.022])


def shawl_ring(z, th):
    """the outline round her and her hanging arms at height z, in direction th"""
    sh, el = np.array(VK.SHOULDER), np.array(VK.ELBOW)
    c, ball = np.array([0.0, 0.050]), 0.088
    t = np.clip((sh[2] - z) / (sh[2] - el[2]), 0, 1)
    a = sh + (el - sh) * t
    r = 0.076 - 0.006 * t + VK.CLEAR
    dz, low = max(0.0, z - sh[2]), max(0.0, el[2] - z)
    discs = []
    if dz < ball:
        rr, k = math.sqrt(max(0.0, ball ** 2 - dz ** 2)), 1 - dz / ball
        discs += [(s * (a[0] * (0.55 + 0.45 * k) + 0.02 * low), a[1], min(r, rr)) for s in (1, -1)]
    zs = [1.05, 1.12, 1.24, 1.33, 1.40, 1.44, 1.51]
    tw, tb = np.interp(z, zs, [0.165, 0.150, 0.160, 0.165, 0.160, 0.13, 0.08]), np.interp(z, zs, [0.125, 0.120, 0.135, 0.140, 0.125, 0.100, 0.072])
    discs += [(s * max(0.0, tw - tb), 0.040, tb + 0.010) for s in (1, -1)]
    if 1.18 < z < 1.42:                                                          # her breast
        discs += [(s * 0.060, -0.022, 0.120 * math.sqrt(max(0.05, 1 - ((z - 1.30) / 0.13) ** 2))) for s in (1, -1)]
    return VK.hull_radius(discs, c, np.atleast_1d(th))


def shawl_cut(old_top):
    P = np.zeros((WNR + 1, WNC + 1, 3))
    S = np.linspace(0, 1, WNC + 1)
    foot = shawl_foot(S)
    c = np.array([0.0, 0.050])
    P[:WPIN] = old_top[:WPIN]
    for i, s in enumerate(S):
        for j in range(WPIN, WNR + 1):
            q = (j - WPIN + 1) / (WNR - WPIN + 1)
            z = CZ[-1] + (foot[i] - CZ[-1]) * q
            e = math.radians(VK.lerp_table(FRONT, z))
            th = e + (TAU - 2 * e) * s
            R = shawl_ring(z, th)[0]
            f = q ** 1.2
            R *= 1 + (0.020 * math.sin(th * 7 + 0.6) + 0.012 * math.sin(th * 13 + 1.9)) * f * min(1, 4 * s, 4 * (1 - s))
            P[j, i] = (c[0] + R * math.sin(th), c[1] - R * math.cos(th), z)
    return P


def shawl_solids(M, H):
    x = lambda n, p: (M[n] @ np.array([*p, 1.0]))[:3]
    C = []
    for s, q in (("l", 1), ("r", -1)):
        u, e, h = H["upperarm_" + s], H["lowerarm_" + s], H["hand_" + s]
        C.append((u, u + (e - u) * 0.45, 0.050, 0.061))
        C.append((u + (e - u) * 0.45, e, 0.061, 0.074))
        C.append((e, e + (h - e) * 0.35, 0.078, 0.070))
        C.append((e + (h - e) * 0.35, h, 0.054, 0.048))
        C.append((x("clavicle_" + s, (q * 0.06, 0.05, 1.416)), u, 0.052, 0.050))
        C.append((x("spine_03", (q * 0.060, -0.022, 1.30)), x("spine_03", (q * 0.050, -0.002, 1.35)), 0.126, 0.118))
        C.append((x("clavicle_" + s, (q * 0.045, -0.024, 1.392)), x("clavicle_" + s, (q * 0.115, -0.010, 1.392)), 0.098, 0.088))
    C.append((x("spine_03", (-0.075, 0.040, 1.33)), x("spine_03", (0.075, 0.040, 1.33)), 0.142, 0.142))
    C.append((x("spine_02", (-0.045, 0.030, 1.20)), x("spine_02", (0.045, 0.030, 1.20)), 0.130, 0.130))
    C.append((x("pelvis", (-0.05, 0.040, 1.03)), x("pelvis", (0.05, 0.040, 1.03)), 0.140, 0.140))
    return [np.concatenate([np.asarray(a), np.asarray(b), [r0, r1]]) for a, b, r0, r1 in C]


HELD = np.array([1.0, 1.0, 0.6, 0.3, 0.12])                                      # how firmly the columns next to the front edge are held


class Knotted(VK.Cloth):
    """the front edges are tied at her breast from the first moment: they go where her breast goes, as the rows round her neck show it"""

    def __init__(self, P):
        super().__init__(P)
        self.ref = P.copy()
        self.free[:, :2] = self.free[:, -2:] = 0

    def step(self, top, caps, sub=1, iters=22, g=0.010, M=None):
        a, b = self.ref[:VK.PIN].reshape(-1, 3), np.asarray(top).reshape(-1, 3)
        ca, cb = a.mean(0), b.mean(0)
        u, _, vt = np.linalg.svd((a - ca).T @ (b - cb))
        d = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))])
        want = (self.ref - ca) @ (u @ d @ vt) + cb
        k = len(HELD)
        for _ in range(sub):
            for q, h in enumerate(HELD):
                for c in (q, -1 - q):
                    self.P[VK.PIN:, c] += h * (want[VK.PIN:, c] - self.P[VK.PIN:, c])
            super().step(top, caps, 1, iters, g, M)
        for q in (0, 1):
            for c in (q, -1 - q):
                self.P[VK.PIN:, c] = want[VK.PIN:, c]


# ------------------------------------------------------------------ running the tool
def run(kind, arm, src, skin=None):
    """-> rest (rows, cols, 3), weights (rows, cols, bones), bones. Kept in TEMP under a print of everything it depends on."""
    names = ("NC", "NR", "PIN", "BONES", "cut", "solids", "SHOULDER", "ELBOW", "WRIST", "Cloth")
    keep = {k: getattr(VK, k) for k in names}
    kk = {k: getattr(K, k) for k in ("FRONT", "RIGHT", "CZ", "TOP")}
    VK.SHOULDER, VK.ELBOW, VK.WRIST = (0.160, 0.055, 1.412), (0.226, 0.075, 1.182), (0.255, -0.030, 0.950)
    if kind == "shawl":
        VK.NC, VK.NR, VK.PIN, VK.cut, VK.solids, VK.Cloth = WNC, WNR, WPIN, shawl_cut, shawl_solids, Knotted
        K.FRONT = K.RIGHT = FRONT
        K.TOP = TOP
        top = K.cloak_top(skin, 5)
    else:
        VK.NC, VK.NR, VK.PIN, VK.cut, VK.solids, VK.Cloth = SNC, SNR, 3, skirt_cut, skirt_solids, Closed
        VK.BONES = list(K.SBONES)
        Closed.catch = lambda self, M, H: None
        top = skirt_cut()
    w = K.near_weights(top[:VK.PIN].reshape(-1, 3), src, VK.BONES)
    if kind == "skirt":
        w = w.reshape(VK.PIN, VK.NC + 1, -1)
        w[:, 0] = w[:, -1] = (w[:, 0] + w[:, -1]) / 2
        w = w.reshape(-1, w.shape[-1])
    me = open(__file__).read().split("# ---- after the drape")[0]
    cut = {"skirt": (me.split("# ------------------------------------------------------------------ the shawl")[0]), "shawl": me[me.index("the shawl\nWNC"):]}[kind]
    text = open(VK.__file__).read() + cut + "2"
    key = hashlib.sha1((kind + text).encode() + np.round(w, 2).tobytes() + np.round(top, 3).tobytes()).hexdigest()[:12]
    path = os.path.join(os.environ.get("TEMP", "/tmp"), "penelope_%s_%s.npz" % (kind, key))
    if not os.path.exists(path):
        rest, W, T, Ms, So, tag = VK.drape(arm, top, w)
        np.savez(path, rest=rest, W=W, T=T, Ms=Ms, So=np.stack(So), tag=np.array(tag))
    d = np.load(path)
    rest, W, tag = d["rest"], d["W"], [str(t) for t in d["tag"]]
    shape = (VK.NR + 1, VK.NC + 1, -1)
    W = (over_heels if kind == "skirt" else over_arms)(rest.reshape(shape), W.reshape(shape).copy(), list(VK.BONES)).reshape(-1, len(VK.BONES))
    rest = settle(d["T"], d["Ms"], rest.copy(), W, d["So"], [VK.COUNT.get(t, 1) / tag.count(t) for t in tag], VK.PIN * (VK.NC + 1), kind, stiff=0.6 if kind == "skirt" else 1.0)
    n, m, bones = VK.NR + 1, VK.NC + 1, list(VK.BONES)
    for k, v in keep.items():
        setattr(VK, k, v)
    for k, v in kk.items():
        setattr(K, k, v)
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


def over_arms(G, W, bones):
    """the shawl's shoulders go with her arms, its front edges and its middle with her breast"""
    ax = np.abs(G[..., 0])
    a = np.clip((ax - 0.100) / 0.150, 0, 1)
    a = 0.92 * a * a * (3 - 2 * a)
    out = W.copy()
    for s, q in (("l", 1), ("r", -1)):
        k = (a * (q * G[..., 0] > 0))[..., None]
        E = np.zeros(W.shape[-1])
        E[bones.index("upperarm_" + s)] = 1
        out = out * (1 - k) + E * k
    n = W.shape[1] - 1
    edge = np.minimum(np.arange(n + 1), n - np.arange(n + 1))
    k = np.interp(edge, [0, 1, 3, 9], [1, 1, 0.85, 0])[None, :, None] * np.ones(W.shape[:2] + (1,))
    E = np.zeros(W.shape[-1])
    E[bones.index("spine_03")] = 1
    for _ in range(8):
        S = out.copy()
        S[1:-1] = (out[:-2] + 2 * out[1:-1] + out[2:]) / 4
        S[:, 1:-1] = (S[:, :-2] + 2 * S[:, 1:-1] + S[:, 2:]) / 4
        out = S
    out[VK.PIN:] = (out * (1 - k) + E * k)[VK.PIN:]
    out[:VK.PIN] = W[:VK.PIN]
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
            d = VK.push_out(out[f].copy(), solid[f], extra=0.014 if kind == "skirt" else 0.010) - out[f]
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


class Shawl:
    def __init__(self, arm, src, skin):
        self.G, self.W, self.bones = run("shawl", arm, src, skin)
        self.n = K.normals(self.G)

    def at(self, r, s):
        r, s = np.broadcast_arrays(np.asarray(r, float), np.asarray(s, float))
        c = s * WNC
        P, n, w = (K.resample(A, r, c) for A in (self.G, self.n, self.W))
        return P, n / np.linalg.norm(n, axis=-1, keepdims=True), w


def wfold(s, q):
    """the shawl's folds (q 0 at her neck, 1 at the edge): they run from the knot up over her shoulders and round her neck, and die away down the back"""
    x = np.abs(s - 0.5) * 2
    front = np.clip((x - 0.35) / 0.45, 0, 1)
    wave = 0.5 + 0.5 * np.sin(TAU * (3.4 * q ** 0.8 + 0.30 * np.sin(s * TAU * 2 + 0.7) + 0.10 * np.sin(s * 40)))
    return np.sin(np.pi * np.clip(q * 1.02, 0, 1)) ** 0.5 * wave ** 1.2, front


def shawl(H, uv, uv_fringe):
    """-> the shawl, its fringe, and the line of its edge (places, weights) for the rolled rim"""
    k, R = 77, 24
    s = np.linspace(0, 1, k)[None, :]
    q = np.linspace(0, 1, R)[:, None]
    P, n, w = H.at(q * WNR, s)
    f, front = wfold(s, q)
    P = P + n * (0.004 + (0.0035 + 0.0085 * front) * f)[..., None]
    U = np.stack(np.broadcast_arrays(s, 1 - q), 2)
    U = np.array([[uv(a, b) for a, b in row] for row in U])
    cloth = K.grid_mesh("Penelope_Shawl", P, w, H.bones, U)
    # the fringe goes on down from the last row, a little fuller than the edge it hangs from
    d = P[-1] - P[-3]
    d = d / np.linalg.norm(d, axis=1, keepdims=True)
    d = d * 0.55 + np.array([0, 0, -0.45])
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    F = np.stack([P[-1] - d * 0.004 + n[-1] * 0.003, P[-1] + d * 0.022 + n[-1] * 0.005, P[-1] + d * 0.046 + n[-1] * 0.004])
    a = np.abs(((np.arange(k) / 11) % 2) - 1)
    U = np.array([[uv_fringe(p, b) for p in a] for b in (1.0, 0.5, 0.0)])
    fr = K.grid_mesh("Penelope_Fringe", F, np.stack([w[-1]] * 3), H.bones, U)
    rim = np.concatenate([P[::-1, 0], P[0, 1:-1], P[:, -1]])
    rw = np.concatenate([w[::-1, 0], w[0, 1:-1], w[:, -1]])
    return cloth, fr, rim, rw
