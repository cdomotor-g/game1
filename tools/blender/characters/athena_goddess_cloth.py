"""Athena herself: her cloak and her gown's skirt, hung and taught by the villager's cloak tool (villager_cloak.py) with her own cut and her own solids, and the goatskin laid on the cloak."""
import hashlib
import math
import os

import numpy as np

import villager_cloak as VK
from athena_goddess_body import new_mesh

FRONT = [(1.500, 9), (1.487, 11), (1.470, 25), (1.448, 43), (1.420, 58), (1.385, 74), (1.30, 97), (1.20, 108), (1.05, 112), (0.80, 108), (0.27, 100)]      # where the cloak's front edges hang: behind both arms
RIGHT = [(z, a + (4 if z < 1.4 else 0)) for z, a in FRONT]
CZ = [1.500, 1.487, 1.470, 1.448, 1.420, 1.385]
CHEM = 0.27
TOP = [(0.072, 0.062, 0.062), (0.092, 0.076, 0.070), (0.124, 0.088, 0.079), (0.160, 0.096, 0.087), (0.196, 0.100, 0.094)]                                   # half width, front, back of the rings laid down on her shoulders, her arms straight out
TOPY = 0.046


def cloak_z():
    k = VK.NR - len(CZ) + 1
    return np.array(CZ + [CZ[-1] + (CHEM - CZ[-1]) * ((j + 1) / k) ** 0.95 for j in range(k)])


def cloak_top(skin, n=5):
    """rings dropped onto her skin from above, a finger clear of it: they ride her shoulders and upper arms, the rest of the cloak hangs from them"""
    bv = skin
    S = np.linspace(0, 1, VK.NC + 1)
    out = []
    for j in range(n):
        e, r = (math.radians(VK.lerp_table(t, CZ[j])) for t in (FRONT, RIGHT))
        th = e + (2 * math.pi - e - r) * S
        rx, rf, rb = TOP[j]
        c = np.cos(th)
        x, y = rx * np.sin(th), TOPY - np.where(c > 0, rf, rb) * c
        z = []
        for a, b in zip(x, y):
            h = [bv.ray_cast((a * k, 0.05 + (b - 0.05) * k, 1.62), (0, 0, -1))[0] for k in (1.0, 0.88)]
            h = [q.z for q in h if q is not None]
            z.append(max(h) if h else 1.40)
        z = np.clip(np.array(z), 1.385, 1.50 - 0.006 * j)
        for _ in range(2):
            z[1:-1] = (z[:-2] + 2 * z[1:-1] + z[2:]) / 4
        out.append(np.stack([x, y, z + 0.013 + 0.002 * (4 - j) / 4], 1))
    return np.stack(out)


def cloak_cut(old_top):
    Z = cloak_z()
    P = np.zeros((VK.NR + 1, VK.NC + 1, 3))
    S = np.linspace(0, 1, VK.NC + 1)
    sh, el = np.array(VK.SHOULDER), np.array(VK.ELBOW)
    c = np.array([0.0, 0.050])
    ball = 0.078
    for j, z in enumerate(Z):
        t = np.clip((sh[2] - z) / (sh[2] - el[2]), 0, 1)
        a = sh + (el - sh) * t
        r = 0.066 - 0.012 * t + VK.CLEAR
        dz, low = max(0.0, z - sh[2]), max(0.0, el[2] - z)
        discs = []
        if dz < ball:
            rr, k = math.sqrt(max(0.0, ball ** 2 - dz ** 2)), 1 - dz / ball
            discs += [(s * (a[0] * (0.55 + 0.45 * k) + 0.020 * low), a[1] + 0.02 * low, min(r, rr) + 0.055 * low) for s in (1, -1)]
        zs = [0.27, 0.70, 0.95, 1.12, 1.35, 1.44, 1.51]
        tw, tb = np.interp(z, zs, [0.21, 0.20, 0.185, 0.14, 0.150, 0.12, 0.07]), np.interp(z, zs, [0.18, 0.18, 0.165, 0.115, 0.125, 0.095, 0.066])
        discs += [(s * max(0.0, tw - tb), 0.045 + 0.03 * low, tb + 0.012) for s in (1, -1)]
        e, er = math.radians(VK.lerp_table(FRONT, z)), math.radians(VK.lerp_table(RIGHT, z))
        th = e + (2 * math.pi - e - er) * S
        R = VK.hull_radius(discs, c, th)
        f = max(0.0, (1.38 - z) / (1.38 - CHEM))
        R = R * (1 + (0.030 * np.sin(th * 7 + 0.6) + 0.024 * np.sin(th * 11 + 1.9 + f)) * f ** 1.1)
        P[j] = np.stack([c[0] + R * np.sin(th), c[1] - R * np.cos(th), np.full_like(th, z)], 1)
    P[:VK.PIN] = old_top[:VK.PIN]
    return P


GOWN, GOWN_SHAPE = None, None
SBONES = ["pelvis", "spine_01", "thigh_l", "calf_l", "thigh_r", "calf_r", "spine_02"]


def cloak_solids(M, H):
    x = lambda n, p: (M[n] @ np.array([*p, 1.0]))[:3]
    C = []
    for s, q in (("l", 1), ("r", -1)):
        u, e, h = H["upperarm_" + s], H["lowerarm_" + s], H["hand_" + s]
        C.append((u, u + (e - u) * 0.45, 0.056, 0.058))
        C.append((u + (e - u) * 0.45, e, 0.058, 0.062))
        C.append((e, h, 0.062, 0.048))
        C.append((x("clavicle_" + s, (q * 0.06, 0.05, 1.415)), u, 0.056, 0.054))
        t, k, f = H["thigh_" + s], H["calf_" + s], H["foot_" + s]
        C.append((t, k, 0.125, 0.112))                                          # the legs with the skirt round them
        C.append((k, f, 0.112, 0.105))
    k = (H["calf_l"] + H["calf_r"]) / 2
    C.append((x("pelvis", (0, 0.07, 0.90)), k, 0.130, 0.110))
    C.append((k, (H["foot_l"] + H["foot_r"]) / 2 * 0.7 + k * 0.3, 0.110, 0.095))
    C.append((x("spine_03", (-0.075, 0.040, 1.33)), x("spine_03", (0.075, 0.040, 1.33)), 0.130, 0.130))
    C.append((x("spine_02", (-0.045, 0.030, 1.20)), x("spine_02", (0.045, 0.030, 1.20)), 0.122, 0.122))
    if GOWN:                                                                    # the back of the gown itself, wherever the legs have thrown it: the cloak goes outside it
        P, W = GOWN
        A = np.einsum("vb,bij->vij", W, np.stack([M[n] for n in SBONES]))
        Q = (np.einsum("vij,vj->vi", A[:, :3, :3], P) + A[:, :3, 3]).reshape(GOWN_SHAPE)
        for i in range(Q.shape[1]):
            for j in range(Q.shape[0] - 1):
                C.append((Q[j, i], Q[j + 1, i], 0.045, 0.045))
    C.append((x("pelvis", (-0.05, 0.040, 1.00)), x("pelvis", (0.05, 0.040, 1.00)), 0.135, 0.135))
    return [np.concatenate([np.asarray(a), np.asarray(b), [r0, r1]]) for a, b, r0, r1 in C]


# ------------------------------------------------------------------ the skirt
SNC, SNR = 48, 17
SHEM = 0.285
SKIRT = [(1.100, 0.128, 0.106, 0.096, 0.006), (1.070, 0.140, 0.112, 0.108, 0.010), (1.030, 0.158, 0.120, 0.128, 0.018), (0.980, 0.176, 0.128, 0.150, 0.026), (0.920, 0.186, 0.132, 0.162, 0.032), (0.800, 0.204, 0.150, 0.166, 0.036), (0.270, 0.236, 0.186, 0.182, 0.046)]
GAP = [(1.10, 0), (0.920, 0), (0.88, 2), (0.80, 6), (0.60, 13), (0.27, 17)]        # half the opening on her right, in degrees


def skirt_z():
    top = [1.100, 1.070, 1.030, 0.985]
    k = SNR - len(top) + 1
    return np.array(top + [top[-1] + (SHEM - top[-1]) * (j + 1) / k for j in range(k)])


def skirt_cut(old_top=None):
    Z = skirt_z()
    P = np.zeros((SNR + 1, SNC + 1, 3))
    for j, z in enumerate(Z):
        g = math.radians(VK.lerp_table(GAP, z))
        th = -math.pi / 2 + g + (2 * math.pi - 2 * g) * np.linspace(0, 1, SNC + 1)
        rx, rf, rb, cy = (VK.lerp_table([(r[0], r[k]) for r in SKIRT], z) for k in (1, 2, 3, 4))
        c = np.cos(th)
        f = np.clip((0.98 - z) / 0.7, 0, 1)
        k = 1 + 0.035 * f * np.sin(th * 9 + 0.4)
        P[j] = np.stack([rx * k * np.sin(th), cy - np.where(c > 0, rf, rb) * k * c, np.full_like(th, z)], 1)
    return P


def skirt_solids(M, H):
    x = lambda p: (M["pelvis"] @ np.array([*p, 1.0]))[:3]
    C = []
    for s, q in (("l", 1), ("r", -1)):
        t, k, f = H["thigh_" + s], H["calf_" + s], H["foot_" + s]
        C.append((t, t + (k - t) * 0.5, 0.096, 0.094))
        C.append((t + (k - t) * 0.5, k, 0.094, 0.090))
        C.append((k, k + (f - k) * 0.4, 0.092, 0.080))
        C.append((k + (f - k) * 0.4, f, 0.080, 0.058))
    C.append((x((-0.055, 0.030, 1.00)), x((0.055, 0.030, 1.00)), 0.112, 0.112))
    C.append((x((-0.060, 0.045, 0.93)), x((0.060, 0.045, 0.93)), 0.115, 0.115))
    return [np.concatenate([np.asarray(a), np.asarray(b), [r0, r1]]) for a, b, r0, r1 in C]


# ------------------------------------------------------------------ running the tool
def near_weights(P, src, bones):
    """weights for the pinned rows: the three nearest points of a skinned mesh"""
    from mathutils.kdtree import KDTree
    kd = KDTree(len(src.data.vertices))
    for i, v in enumerate(src.data.vertices):
        kd.insert(src.matrix_world @ v.co, i)
    kd.balance()
    names = {g.index: g.name for g in src.vertex_groups}
    W = np.zeros((len(P), len(bones)))
    for i, p in enumerate(P):
        for _, j, d in kd.find_n(p, 8):
            for g in src.data.vertices[j].groups:
                if names[g.group] in bones:
                    W[i, bones.index(names[g.group])] += g.weight / (d + 0.004)
    c4 = np.sort(W, axis=1)[:, -4][:, None]
    W = np.where(W >= c4, W, 0)
    return W / W.sum(1, keepdims=True)


def run(kind, arm, src, skin=None):
    """-> rest (rows, cols, 3), weights (rows, cols, bones), bones. The answer is kept in TEMP under a print of everything it depends on."""
    keep = {k: getattr(VK, k) for k in ("NC", "NR", "PIN", "BONES", "cut", "solids", "SHOULDER", "ELBOW", "WRIST")}
    global GOWN, GOWN_SHAPE
    extra = b""
    catch = VK.Cloth.catch
    VK.SHOULDER, VK.ELBOW, VK.WRIST = (0.160, 0.055, 1.412), (0.226, 0.075, 1.182), (0.255, -0.030, 0.950)
    if kind == "cloak":
        VK.NC, VK.NR, VK.PIN, VK.cut, VK.solids = 44, 24, 5, cloak_cut, cloak_solids
        top = cloak_top(skin)
        G, SW, _ = run("skirt", arm, src)
        VK.NC, VK.NR, VK.PIN = 44, 24, 5
        r, c = np.ix_([3, 6, 9, 13, 17], range(25, 49, 3))
        GOWN_SHAPE = r.shape[:1] + c.shape[1:] + (3,)
        GOWN = ((G - normals(G) * 0.030)[r, c].reshape(-1, 3), SW[r, c].reshape(-1, SW.shape[-1]))
        extra = np.round(GOWN[0], 4).tobytes()
    else:
        VK.NC, VK.NR, VK.PIN, VK.cut, VK.solids = SNC, SNR, 3, skirt_cut, skirt_solids
        VK.BONES = list(SBONES)
        VK.Cloth.catch = lambda self, M, H: None
        top = skirt_cut()
    w = near_weights(top[:VK.PIN].reshape(-1, 3), src, VK.BONES)
    text = open(VK.__file__).read() + open(__file__).read().split("# ---- after the drape")[0]
    key = hashlib.sha1((kind + text).encode() + np.round(w, 2).tobytes() + np.round(top, 4).tobytes() + extra).hexdigest()[:12]
    path = os.path.join(os.environ.get("TEMP", "/tmp"), "goddess_%s_%s.npz" % (kind, key))
    if os.path.exists(path):
        d = np.load(path)
        rest, W = d["rest"], d["W"]
    else:
        rest, W, *_ = VK.drape(arm, top, w)
        np.savez(path, rest=rest, W=W)
    n, m, bones = VK.NR + 1, VK.NC + 1, list(VK.BONES)
    VK.Cloth.catch = catch
    for k, v in keep.items():
        setattr(VK, k, v)
    return rest.reshape(n, m, 3), W.reshape(n, m, -1), bones


# ---- after the drape
def normals(G, c=(0.0, 0.05)):
    n = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    if (n * ((G - [c[0], c[1], 0]) * [1, 1, 0])).sum(2).mean() < 0:
        n = -n
    return n


def resample(A, r, c):
    """A (rows, cols, k) at fractional rows r and columns c (arrays of the same shape), Catmull-Rom across, straight down"""
    R, K = A.shape[:2]
    r0 = np.clip(np.floor(r).astype(int), 0, R - 2)
    fr = (r - r0)[..., None]
    c0 = np.clip(np.floor(c).astype(int), 0, K - 2)
    t = (c - c0)[..., None]
    g = lambda i, j: A[np.clip(i, 0, R - 1), np.clip(j, 0, K - 1)]

    def row(i):
        p0, p1, p2, p3 = g(i, c0 - 1), g(i, c0), g(i, c0 + 1), g(i, c0 + 2)
        return 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)
    return row(r0) * (1 - fr) + row(r0 + 1) * fr


def four(W):
    W = np.maximum(W, 0)
    s = W.reshape(-1, W.shape[-1])
    c = np.sort(s, axis=1)[:, -4][:, None]
    s = np.where(s >= c, s, 0)
    return (s / s.sum(1, keepdims=True)).reshape(W.shape)


def grid_mesh(name, G, W, bones, uv, flip=False):
    """G (rows, cols, 3), W the same with bones; uv(row, col) -> (u, v) arrays"""
    R, K = G.shape[:2]
    F = []
    for j in range(R - 1):
        for i in range(K - 1):
            a, b = j * K + i, j * K + i + 1
            q = (a, a + K, b + K, b)
            F.append(q[::-1] if flip else q)
    o = new_mesh(name, G.reshape(-1, 3), F)
    lay = o.data.uv_layers.new(name="UVMap")
    U = np.asarray(uv).reshape(-1, 2)
    for l in o.data.loops:
        lay.data[l.index].uv = U[l.vertex_index]
    Wv = four(W).reshape(R * K, -1)
    for k, n in enumerate(bones):
        idx = np.where(Wv[:, k] > 1e-3)[0]
        if len(idx):
            g = o.vertex_groups.new(name=n)
            for i in idx:
                g.add([int(i)], float(Wv[i, k]), "REPLACE")
    return o


def cloak(arm, src, skin):
    G, W, B = run("cloak", arm, src, skin)
    Z = cloak_z()
    n = normals(G)
    f = np.clip((1.33 - Z) / 0.9, 0, 1) ** 0.75
    s = np.linspace(0, 1, G.shape[1])
    wave = 0.5 + 0.5 * np.sin(2 * math.pi * 6.5 * s[None, :] + 0.8 + 0.5 * np.sin(Z * 4.0)[:, None]) * (0.75 + 0.25 * np.sin(2 * math.pi * 2.3 * s + 1.0))[None, :]
    base = G.copy()
    G = G + n * (0.022 * f[:, None] * wave ** 1.3)[:, :, None]
    v = 1 - (Z[0] - Z) / (Z[0] - Z[-1])
    uv = np.stack(np.broadcast_arrays(s[None, :], v[:, None]), 2)
    return grid_mesh("Goddess_Cloak", G, W, B, uv), base, W, B


def goatskin(base, W, B):
    """The fur lies on the cloak: the cloak's own surface let out, with its own weights, its lower edge ragged and running to a point down the back; then three rows of tufts."""
    Z = cloak_z()
    n = normals(base)
    K, R = 57, 9
    s = np.linspace(0, 1, K)
    c = s * (base.shape[1] - 1)
    x = np.abs(s - 0.5) * 2                                                     # 0 down the middle of the back, 1 at the front edges
    foot = np.interp(x, [0, 0.10, 0.25, 0.45, 0.60, 0.75, 0.90, 1.0], [1.075, 1.105, 1.170, 1.225, 1.222, 1.235, 1.275, 1.330])
    top = Z[0] + 0.004
    out = []

    def lay(z, off):
        r = np.interp(-z, -Z, np.arange(len(Z)))
        cc = np.broadcast_to(c, z.shape)
        return resample(base, r, cc) + resample(n, r, cc) * np.asarray(off)[..., None], resample(W, r, cc)
    q = np.linspace(0, 1, R)[:, None] ** 0.9
    z = top + (foot[None, :] - top) * q
    G, w = lay(z, 0.010 + 0.008 * np.sin(np.pi * np.clip(q * 1.0, 0, 1)) + 0 * z)
    uv = np.stack(np.broadcast_arrays(s[None, :], 1.0 - 0.5 * q), 2)
    out.append(grid_mesh("Goddess_Goat", G, w, B, uv))
    # the hide turned in at her neck, so that no one looks down inside the collar
    a, wa = G[0], w[0]
    mid = np.array([0.0, 0.036, 0.0])
    lip = np.stack([a, (a - mid) * [0.86, 0.88, 1] + mid + [0, 0, 0.002], (a - mid) * [0.66, 0.70, 1] + mid - [0, 0, 0.012]])
    uv = np.stack(np.broadcast_arrays(s[None, :], np.array([[1.0], [0.92], [0.80]])), 2)
    out.append(grid_mesh("Goddess_Collar", lip, np.stack([wa] * 3), B, uv))
    # the tufts: strips rooted on the hide, tips standing off it; the lowest hangs past the hide's edge
    K2 = 57
    for k, (q0, dq, lift) in enumerate(((0.0, 0.20, 0.012), (0.16, 0.24, 0.017), (0.36, 0.26, 0.019), (0.58, 0.26, 0.020), (0.80, 0.27, 0.018))):
        qq = np.array([[q0], [q0 + dq * 0.5], [q0 + dq]])
        wob = 0.012 * np.sin(np.arange(K2) * 2.4 + k * 1.7)[None, :] * np.array([[0], [0.5], [1.0]])
        z = top + (foot[None, :] - top) * qq + wob
        G, w = lay(z, np.array([[0.010 + 0.007 * math.sin(math.pi * min(q0, 1))], [0.016 + lift * 0.7], [0.013 + lift]]) + 0 * z)
        uv = np.stack(np.broadcast_arrays((s[None, :] * 1.0 + 0.137 * k) , np.array([[0.49], [0.25], [0.01]])), 2)
        out.append(grid_mesh("Goddess_Tufts%d" % k, G, w, B, uv))
    return out


PLEATS = 17


def over_knees(G, W, B):
    """the front of the gown rides the leg that lifts it, by the leg's own weights, so that no knee can come through"""
    t = np.clip((0.985 - G[..., 2]) / 0.15, 0, 1)                                # how far down from the hip
    knee = np.clip((0.64 - G[..., 2]) / 0.26, 0, 1)                            # cloth turns over a knee slowly: a short bend puts a kink in every pleat
    knee = knee * knee * (3 - 2 * knee)
    front = np.clip((0.09 - G[..., 1]) / 0.07, 0, 1)
    low = np.interp(-G[..., 2], [-0.50, -0.30], [1.0, 0.90])                     # the hem swings more on its own
    wide = np.interp(-G[..., 2], [-0.80, -0.30], [0.095, 0.20])                  # low down the cloth is shared between the two legs over a hand's breadth or more, or all of the stretch lands in one place
    out, all_a = W.copy(), 0
    for s, q in (("l", 1), ("r", -1)):
        near = np.clip((q * G[..., 0] - 0.0075) / wide + 0.5, 0, 1)
        a = 0.88 * low * t * front * near * near * (3 - 2 * near)
        L = np.zeros_like(W)
        L[..., B.index("thigh_" + s)], L[..., B.index("calf_" + s)] = 1 - knee, knee
        out = out * (1 - a[..., None]) + L * a[..., None]
        all_a = np.maximum(all_a, a)
    for i in range(10):
        S = out.copy()
        S[1:-1] = (out[:-2] + 2 * out[1:-1] + out[2:]) / 4
        if i % 3 == 0:
            S[:, 1:-1] = (S[:, :-2] + 2 * S[:, 1:-1] + S[:, 2:]) / 4
        k = np.clip(all_a / 0.3, 0, 1)[..., None]
        out = out * (1 - k) + S * k
    slim = skirt_cut() * [0.90, 1, 1]                                           # and hangs close there: the drape let it out to clear knees it now moves with
    slim[..., 1] = np.where(slim[..., 1] < 0, slim[..., 1] * np.interp(-slim[..., 2], [-0.95, -0.75, -0.50, -0.28], [1.12, 1.00, 0.88, 0.84]), slim[..., 1])      # it falls straight from the hips: any more and she stands with a belly at her knees
    b = 0.85 * np.clip(all_a / 0.6, 0, 1)[..., None]
    slim[..., 1] -= 0.010 * np.clip(-slim[..., 1] / 0.08, 0, 1) * np.clip((0.55 - slim[..., 2]) / 0.12, 0, 1)      # a little more room at the shin
    H = G * (1 - b) + slim * b
    for _ in range(14):                                                          # the folds of the drape and the cut do not lie on each other: ease one into the other, or a pleat turns inside out
        S = H.copy()
        S[:, 1:-1] = (H[:, :-2] + 2 * H[:, 1:-1] + H[:, 2:]) / 4
        S[1:-1] = 0.5 * S[1:-1] + 0.25 * (S[:-2] + S[2:])
        k = 0.8 * np.clip(b / 0.4, 0, 1)
        k[:, 0] = k[:, -1] = 0
        H = H * (1 - k) + S * k
    return H, four(out)


def skirt(arm, src, tile):
    G, W, B = run("skirt", arm, src)
    G, W = over_knees(G, W, B)
    Z = skirt_z()
    K = SNC * 2 + 1
    s = np.linspace(0, 1, K)
    r = np.arange(len(Z), dtype=float)[:, None]
    # the drape leaves the cloth stretched over the front and bunched at the sides: share it out evenly along each row, or the pleats vanish over her shins
    mid = (G[:, 1:] + G[:, :-1]) / 2                                             # with more of it between her legs, which stand apart and pull it wide
    give = 1 + 1.6 * np.exp(-((mid[..., 0] + 0.02) / 0.10) ** 2) * np.clip((0.06 - mid[..., 1]) / 0.06, 0, 1) * np.clip((1.00 - mid[..., 2]) / 0.65, 0, 1)
    arc = np.r_["1", np.zeros((G.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2) * give, axis=1)]
    arc /= arc[:, -1:]
    for _ in range(16):
        arc[1:-1] = (arc[:-2] + 2 * arc[1:-1] + arc[2:]) / 4
    c = np.stack([np.interp(s, a, np.arange(SNC + 1)) for a in arc])
    r2, c2 = np.broadcast_arrays(r, c)
    P, n, w = resample(G, r2, c2), resample(normals(G), r2, c2), resample(W, r2, c2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    f = np.interp(-Z, [-1.10, -1.05, -0.95, -0.6, -0.28], [0.0015, 0.003, 0.0055, 0.0095, 0.0125])
    ph = s[None, :] * PLEATS + 0.18 * np.sin(s * 23)[None, :] * np.clip((1.0 - Z) / 0.5, 0, 1)[:, None]
    wave = np.abs(np.cos(np.pi * ph)) ** 0.8
    P = P + n * ((wave - 0.35) * 1.4 * f[:, None])[:, :, None]
    # a hem that is not ruled
    P[-1, :, 2] += 0.006 * np.sin(s * 31) + 0.004 * np.sin(s * 77)
    v = (Z - Z[-1]) / (Z[0] - Z[-1])
    uv = np.stack(np.broadcast_arrays(ph / PLEATS, v[:, None]), 2)
    u0, v0, u1, v1 = tile
    uv = np.stack([u0 + (0.004 + 0.992 * uv[:, :, 0]) * (u1 - u0), v0 + (0.004 + 0.992 * uv[:, :, 1]) * (v1 - v0)], 2)
    return grid_mesh("Goddess_Skirt", P, w, B, uv)
