"""The Minotaur's skeleton and his moves, in plain numpy: no Blender needed.

The bones carry the people skeleton's names (assets/models/quaternius-universal-people), with a tail, eight bones round the kilt and one for each
shackle link added. Every bone rests unturned. Trunk and arms follow the barrow troll's own clips; the legs are placed here so that no hoof slides or
sinks; the kilt is pushed out by whatever leg is under it; the links hang from the cuff; the death is keyed here.
Blender's axes throughout: he faces -Y, his left is +X, up is +Z, metres. A turn of +a about X leans him forward.
"""
import json
import os
import struct

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TROLL = os.path.join(HERE, "staged", "barrow-troll-old-moves.glb")     # the first troll, whose moves these are; the one in the game stands differently
FPS = 24
KILT = 8

# ------------------------------------------------------------------ the skeleton
FINGERS = {"index": [(0.640, -0.105, 0.985)], "middle": [(0.650, -0.052, 0.965)], "ring": [(0.648, 0.002, 0.970)], "pinky": [(0.636, 0.052, 0.990)]}
for _f, _n, _lean in (("index", 0.150, -0.10), ("middle", 0.165, -0.03), ("ring", 0.152, 0.05), ("pinky", 0.120, 0.13)):      # hanging, a little curled to the thigh
    for _part, _a in ((0.44, 8), (0.31, 26), (0.25, 44)):
        _d = np.array((-np.sin(np.radians(_a)), _lean, -np.cos(np.radians(_a))))
        FINGERS[_f].append(tuple(np.array(FINGERS[_f][-1]) + _d / np.linalg.norm(_d) * _n * _part))
FINGERS["thumb"] = [(0.590, -0.075, 1.095), (0.572, -0.135, 1.045), (0.556, -0.160, 0.985), (0.545, -0.168, 0.930)]
TAIL = [(0.0, 0.300, 1.235), (0.004, 0.385, 1.185), (0.012, 0.450, 1.060), (0.024, 0.490, 0.880), (0.040, 0.505, 0.690), (0.055, 0.500, 0.560), (0.068, 0.490, 0.440), (0.078, 0.478, 0.315)]
CUFF = (np.array((0.630, 0.014, 1.150)), np.array((0.010, 0.022, 0.08)))      # middle and the way up the arm


def skeleton():
    """[(name, parent, place)], parents first."""
    B = [("root", None, (0, 0, 0)), ("pelvis", "root", (0, 0.010, 1.12)), ("spine_01", "pelvis", (0, 0.000, 1.28)), ("spine_02", "spine_01", (0, 0.015, 1.48)),
         ("spine_03", "spine_02", (0, 0.050, 1.72)), ("neck_01", "spine_03", (0, 0.100, 2.03)), ("Head", "neck_01", (0, 0.010, 2.24))]
    for s, x in (("l", 1), ("r", -1)):
        m = lambda p: (p[0] * x, p[1], p[2])
        B += [("clavicle_" + s, "spine_03", m((0.10, 0.030, 1.98))), ("upperarm_" + s, "clavicle_" + s, m((0.480, 0.080, 1.930))),
              ("lowerarm_" + s, "upperarm_" + s, m((0.634, 0.150, 1.550))), ("hand_" + s, "lowerarm_" + s, m((0.626, 0.000, 1.105)))]
        for f, J in FINGERS.items():
            up = "hand_" + s
            for i, p in enumerate(J):
                n = "%s_%02d%s_%s" % (f, i + 1, "_leaf" if i == 3 else "", s)
                B.append((n, up, m(p)))
                up = n
        B += [("thigh_" + s, "pelvis", m((0.190, 0.010, 1.120))), ("calf_" + s, "thigh_" + s, m((0.250, -0.085, 0.670))), ("foot_" + s, "calf_" + s, m((0.262, 0.118, 0.370))),
              ("ball_" + s, "foot_" + s, m((0.268, 0.020, 0.145))), ("ball_leaf_" + s, "ball_" + s, m((0.270, -0.150, 0.0)))]
    up = "pelvis"
    for i, p in enumerate(TAIL[:6]):
        B.append(("tail_%02d" % (i + 1), up, p))
        up = "tail_%02d" % (i + 1)
    for k in range(KILT):
        a = 2 * np.pi * k / KILT                           # 0 in front, round by his left
        B.append(("kilt_%d" % k, "pelvis", (0.435 * np.sin(a), -0.302 * np.cos(a) + 0.004, 1.20)))
    B += [("link_01", "lowerarm_l", (0.722, 0.000, 1.122)), ("link_02", "link_01", (0.726, 0.000, 1.062))]
    return B


BONES = skeleton()
NAMES = [b[0] for b in BONES]
IX = {n: i for i, n in enumerate(NAMES)}
PAR = [-1 if b[1] is None else IX[b[1]] for b in BONES]
J0 = np.array([b[2] for b in BONES], float)


# ------------------------------------------------------------------ turns
def rot(axis, a):
    a = np.asarray(a, float)
    x, y, z = np.array(axis, float) / np.linalg.norm(axis)
    c, s = np.cos(a), np.sin(a)
    k = 1 - c
    return np.stack([np.stack([c + x * x * k, x * y * k - z * s, x * z * k + y * s], -1), np.stack([y * x * k + z * s, c + y * y * k, y * z * k - x * s], -1),
                     np.stack([z * x * k - y * s, z * y * k + x * s, c + z * z * k], -1)], -2)


RX, RY, RZ = (lambda a: rot((1, 0, 0), np.radians(a))), (lambda a: rot((0, 1, 0), np.radians(a))), (lambda a: rot((0, 0, 1), np.radians(a)))


def quat(M):
    """Rotation matrices to x y z w."""
    M = np.asarray(M, float)
    t = np.stack([1 + M[..., 0, 0] - M[..., 1, 1] - M[..., 2, 2], 1 - M[..., 0, 0] + M[..., 1, 1] - M[..., 2, 2], 1 - M[..., 0, 0] - M[..., 1, 1] + M[..., 2, 2],
                  1 + M[..., 0, 0] + M[..., 1, 1] + M[..., 2, 2]], -1)
    a, b, c = M[..., 2, 1] - M[..., 1, 2], M[..., 0, 2] - M[..., 2, 0], M[..., 1, 0] - M[..., 0, 1]
    d, e, f = M[..., 0, 1] + M[..., 1, 0], M[..., 0, 2] + M[..., 2, 0], M[..., 1, 2] + M[..., 2, 1]
    Q = np.stack([np.stack([t[..., 0], d, e, a], -1), np.stack([d, t[..., 1], f, b], -1), np.stack([e, f, t[..., 2], c], -1), np.stack([a, b, c, t[..., 3]], -1)], -2)
    q = np.take_along_axis(Q, t.argmax(-1)[..., None, None], -2)[..., 0, :]
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def unquat(q):
    x, y, z, w = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def mix(A, B, w):
    """From turn A to turn B, the short way."""
    a, b = quat(A), quat(B)
    a, b = np.broadcast_arrays(a, b)
    b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b)
    w = np.asarray(w, float)[..., None]
    q = a * (1 - w) + b * w
    return unquat(q / np.linalg.norm(q, axis=-1, keepdims=True))


def sm(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ the troll's clips
class Clips:
    """How far each of the troll's bones has turned from its rest, over time, in Blender's axes."""
    C = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0.0)))        # Blender to glTF
    KIND = {5126: np.float32, 5122: np.int16}

    def __init__(self, path=TROLL):
        b = open(path, "rb").read()
        n = struct.unpack("<I", b[12:16])[0]
        self.j, self.b = json.loads(b[20:20 + n]), b[28 + n:]
        N = self.j["nodes"]
        self.up = {c: i for i, m in enumerate(N) for c in m.get("children", [])}
        self.at = {m.get("name"): i for i, m in enumerate(N)}
        self.rest = [unquat(m.get("rotation", (0, 0, 0, 1))) for m in N]
        self.clip = {a["name"]: a for a in self.j["animations"]}

    def acc(self, i):
        a = self.j["accessors"][i]
        v = self.j["bufferViews"][a["bufferView"]]
        n = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
        x = np.frombuffer(self.b, self.KIND[a["componentType"]], a["count"] * n, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n).astype(float)
        return x if a["componentType"] == 5126 else x / 32767

    def turns(self, name, t):
        """{bone: turn from rest in the world, one a time}."""
        L = {i: np.repeat(r[None], len(t), 0) for i, r in enumerate(self.rest)}
        self.dur = 0
        for c in self.clip[name]["channels"]:
            s = self.clip[name]["samplers"][c["sampler"]]
            x = self.acc(s["input"])[:, 0]
            self.dur = max(self.dur, x[-1])
            if c["target"]["path"] != "rotation":
                continue
            q = self.acc(s["output"])
            for k in range(1, len(q)):
                if q[k] @ q[k - 1] < 0:
                    q[k] = -q[k]
            q = np.stack([np.interp(t, x, q[:, k]) for k in range(4)], 1)
            L[c["target"]["node"]] = unquat(q / np.linalg.norm(q, axis=1, keepdims=True))
        W, R = {}, {}

        def world(i, A, M):
            if i not in M:
                M[i] = world(self.up[i], A, M) @ A[i] if i in self.up else A[i]
            return M[i]
        return {n: self.C.T @ world(i, L, W) @ np.swapaxes(world(i, self.rest, R), -1, -2) @ self.C for n, i in self.at.items() if n}


# ------------------------------------------------------------------ putting a move together
class Move:
    """Turns in the world for every bone, frame by frame, and where the hips stand."""

    def __init__(self, dur, loop):
        self.n = int(round(dur * FPS)) + 1
        self.t = np.linspace(0, dur, self.n)
        self.dur, self.loop = dur, loop
        self.G = np.tile(np.eye(3), (self.n, len(BONES), 1, 1))
        self.hip = np.tile(J0[IX["pelvis"]], (self.n, 1)).astype(float)
        self.fist = np.zeros((self.n, 2))

    def turn(self, name, M):
        self.G[:, IX[name]] = M

    def places(self):
        P = np.zeros((self.n, len(BONES), 3))
        for i, p in enumerate(PAR):
            if NAMES[i] == "pelvis":
                P[:, i] = self.hip
            elif p >= 0:
                P[:, i] = P[:, p] + np.einsum("nij,j->ni", self.G[:, p], J0[i] - J0[p])
        return P

    def soft(self, x, lag):
        """x a little late and evened out, for what trails behind; round the loop when it is one."""
        r = lag * FPS
        k = np.exp(-0.5 * ((np.arange(-12, 25) - r) / max(0.6 * r, 0.7)) ** 2)
        k /= k.sum()
        m = self.n - 1 if self.loop else self.n
        i = np.arange(self.n)[:, None] - np.arange(-12, 25)[None]
        i = i % m if self.loop else np.clip(i, 0, m - 1)
        return (x[i] * k.reshape((1, -1) + (1,) * (x.ndim - 1))).sum(1)


L1, L2 = np.linalg.norm(J0[IX["calf_l"]] - J0[IX["thigh_l"]]), np.linalg.norm(J0[IX["foot_l"]] - J0[IX["calf_l"]])


def aim(a, b, a2, b2):
    """The turn that takes direction a to b, and a2 as near as it can to b2."""
    def frame(u, v):
        u = u / np.linalg.norm(u, axis=-1, keepdims=True)
        w = np.cross(u, v)
        w = w / np.linalg.norm(w, axis=-1, keepdims=True)
        return np.stack([u, w, np.cross(u, w)], -1)
    return frame(b, b2) @ np.swapaxes(frame(np.broadcast_to(a, b.shape), np.broadcast_to(a2, b.shape)), -1, -2)


def step(mv, s, toe, pitch, yaw=0.0, lift=0.35):
    """Stand a leg on its hoof: the toe's place on the ground (or above it), how far the hoof is tipped (+ is heel up), and the rest by reach."""
    x = 1 if s == "l" else -1
    j = {k: J0[IX[k + "_" + s]] for k in ("thigh", "calf", "foot", "ball", "ball_leaf")}
    H = RZ(yaw * x * np.ones(mv.n)) @ RX(pitch)
    fet = toe + np.einsum("nij,j->ni", H, j["ball"] - j["ball_leaf"])
    hip = mv.hip + np.einsum("nij,j->ni", mv.G[:, IX["pelvis"]], j["thigh"] - J0[IX["pelvis"]])
    v = fet - hip
    lean = np.degrees(np.arctan2(v[:, 1], -v[:, 2]) - np.arctan2(j["ball"][1] - j["thigh"][1], j["thigh"][2] - j["ball"][2]))
    can = 0.75 * lean + lift * np.maximum(pitch, 0)
    for _ in range(4):                                       # tip the cannon until the thigh and shin can reach
        C = RZ(yaw * x * np.ones(mv.n)) @ RX(can)
        hock = fet + np.einsum("nij,j->ni", C, j["foot"] - j["ball"])
        d = np.linalg.norm(hock - hip, axis=1)
        can = can + np.degrees(np.maximum(d - 0.985 * (L1 + L2), 0) / 0.18)
    d = np.minimum(d, 0.995 * (L1 + L2))
    u = (hock - hip) / np.linalg.norm(hock - hip, axis=1, keepdims=True)
    a = (L1 ** 2 + d ** 2 - L2 ** 2) / (2 * d)
    fwd = np.einsum("nij,j->ni", RZ(yaw * x * np.ones(mv.n)), np.array((0.18 * x, -1, 0)))
    w = fwd - u * (fwd * u).sum(1, keepdims=True)
    w /= np.linalg.norm(w, axis=1, keepdims=True)
    knee = hip + u * a[:, None] + w * np.sqrt(np.maximum(L1 ** 2 - a ** 2, 0))[:, None]
    f0 = np.array((0.18 * x, -1, 0))
    mv.turn("thigh_" + s, aim(j["calf"] - j["thigh"], knee - hip, f0, fwd))
    mv.turn("calf_" + s, aim(j["foot"] - j["calf"], hock - knee, f0, fwd))
    mv.turn("foot_" + s, C)
    mv.turn("ball_" + s, H)
    mv.turn("ball_leaf_" + s, H)
    return hock


def finish(mv, tail=None, kilt=True):
    """What follows of itself: fingers, tail, kilt, links."""
    n = mv.n
    for k, s in enumerate("lr"):
        x = 1 if s == "l" else -1
        hand = mv.G[:, IX["hand_" + s]]
        for f in FINGERS:
            for i in range(4):
                if f == "thumb":
                    a = mv.fist[:, k] * (0, 20, 45, 45)[i]
                    c = rot((0.75, 0.6 * x, 0.2 * x), np.radians(-a * x)) if x < 0 else rot((0.75, 0.6, 0.2), np.radians(a * 0.8))
                else:
                    c = RY(x * mv.fist[:, k] * (62, 130, 175, 175)[i])
                mv.turn("%s_%02d%s_%s" % (f, i + 1, "_leaf" if i == 3 else "", s), hand @ c)
    pel = mv.G[:, IX["pelvis"]]
    if tail is None:
        w = 2 * np.pi / mv.dur
        tail = lambda i: (2.0 * np.sin(w * mv.t - 0.5 * i), 7.0 * np.sin(w * mv.t - 0.6 * i + 1.0))
    for i in range(6):
        p, y = tail(i)
        hang = mix(np.eye(3)[None], mv.soft(pel, 0.04 + 0.03 * i), np.full(n, max(0.75 - 0.15 * i, 0)))
        mv.turn("tail_%02d" % (i + 1), hang @ RY(-y * np.ones(n)) @ RX(p * np.ones(n)))
    P = mv.places()
    if kilt:
        up = np.swapaxes(pel, -1, -2)
        loc = lambda q: np.einsum("nij,nj->ni", up, q - mv.hip)
        pts = []
        for s in "lr":
            a, b, c = (loc(P[:, IX[k + "_" + s]]) for k in ("thigh", "calf", "foot"))
            for u in np.linspace(0.35, 1.0, 6):
                pts.append((a + (b - a) * u, 0.190 - 0.030 * u))
            for u in np.linspace(0.15, 1.0, 5):
                pts.append((b + (c - b) * u, 0.150 - 0.045 * u))
        for k in range(KILT):
            ang = 2 * np.pi * k / KILT
            d, side = np.array((np.sin(ang), -np.cos(ang), 0)), np.array((np.cos(ang), np.sin(ang), 0))
            h = J0[IX["kilt_%d" % k]] - J0[IX["pelvis"]]
            need = np.full(n, -4.0)
            for q, r in pts:
                v = q - h
                l = np.abs(v @ side)
                near = sm(0.50, 0.27, l)
                a = np.max([np.degrees(np.arctan2(v @ d + r * np.cos(e), np.maximum(-v[:, 2] - r * np.sin(e), 0.10))) for e in (-0.4, 0.0, 0.5, 1.0)], axis=0)
                rest = 1.0 + 3.0 * np.abs(np.sin(ang))
                need = np.maximum(need, (a - rest) * near - 4 * (1 - near))
            need = np.maximum(mv.soft(need, 0.05), need)
            need = mv.soft(np.clip(need, -4, 75), 0.0)
            mv.turn("kilt_%d" % k, pel @ rot(np.cross((0, 0, -1), d), np.radians(need)))
    arm = P[:, IX["link_01"]]
    acc = np.gradient(np.gradient(mv.soft(arm, 0.0), axis=0), axis=0) * FPS ** 2
    sw = mv.soft(np.clip(-acc / 9.8, -1.2, 1.2), 0.08)
    for k, n1 in enumerate(("link_01", "link_02")):
        g = 0.5 + 0.35 * k
        mv.turn(n1, rot((1, 0, 0), -np.arctan(sw[:, 1] * g) * -1) @ rot((0, 1, 0), -np.arctan(sw[:, 0] * g)))
    return mv


UPPER = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head"] + [b + "_" + s for s in "lr" for b in ("clavicle", "upperarm", "lowerarm", "hand")]
TOE = {s: J0[IX["ball_leaf_" + s]] for s in "lr"}
STAND = {"l": np.array((0.045, -0.100, 0)), "r": np.array((-0.045, 0.110, 0))}      # one hoof a little ahead


def base():
    """How he stands: heavy, upright, the head carried forward, arms hanging wide of the kilt."""
    G = {b: np.eye(3) for b in UPPER}
    G["pelvis"], G["spine_01"], G["spine_02"], G["spine_03"] = RZ(-3) @ RX(1), RZ(-2) @ RX(2), RX(3), RX(4)
    G["neck_01"], G["Head"] = RX(4), RX(3)
    for s, x in (("l", 1), ("r", -1)):
        G["clavicle_" + s] = RX(9)
        G["upperarm_" + s] = RY(-6 * x) @ RX(6 + 5 * x)
        G["lowerarm_" + s] = RY(-3 * x) @ RX(-12 + 4 * x)
        G["hand_" + s] = RY(2 * x) @ RX(-10 + 4 * x)
    return G


def stand(mv, drop=0.012):
    mv.hip[:, 2] -= drop
    for s in "lr":
        step(mv, s, np.tile(TOE[s] + STAND[s], (mv.n, 1)), np.zeros(mv.n), yaw=8)


def idle(T):
    mv = Move(2.5, True)
    D, B = T.turns("Idle_Loop", mv.t), base()
    for b in UPPER:                                          # the troll's breathing, on this one's own stance
        k = 0.6 if b in ("Head", "neck_01") else 1.0
        mid = mix(D[b][:1], D[b], np.full(mv.n, 0.5)).mean(0)
        u, _, v = np.linalg.svd(mid)
        mv.turn(b, mix(np.eye(3)[None], D[b] @ (u @ v).T, np.full(mv.n, k)) @ B[b])
    w = 2 * np.pi * mv.t / mv.dur
    mv.hip[:, 2] += 0.006 * np.sin(2 * w)
    mv.turn("Head", RZ(3.0 * np.sin(w)) @ RX(1.5 * np.sin(2 * w + 0.8)) @ mv.G[:, IX["Head"]])
    stand(mv)
    return finish(mv, tail=lambda i: (1.5 * np.sin(2 * w - 0.5 * i), 5 + 8.0 * np.sin(w - 0.55 * i)))


def gait(T, name, dur, reach, stance, high, tip, bob, sink, ahead, wide, head, swing):
    mv = Move(dur, True)
    D = T.turns(name, np.minimum(mv.t, dur - 1e-4))
    for b in UPPER:
        M = D[b]
        if b == "Head":
            M = RX(head) @ mix(np.eye(3)[None], M, np.full(mv.n, 0.35))
        elif b == "neck_01":
            M = mix(np.eye(3)[None], M, np.full(mv.n, 0.7))
        elif b == "pelvis":
            M = mix(np.eye(3)[None], M, np.full(mv.n, 0.7))
        elif b[:-2] in ("upperarm", "lowerarm", "hand"):         # his arms swing clear of the kilt
            x = 1 if b.endswith("l") else -1
            M = RY(-wide * x) @ mix(np.eye(3)[None], M, np.full(mv.n, swing))
        M = M.copy()
        M[-1] = M[0]
        mv.turn(b, M)
    ph = mv.t / dur
    mv.hip[:, 2] += -sink + bob * np.sin(4 * np.pi * (ph - (0.09 if stance > 0.5 else 0.17)) - np.pi / 2) * (1 if stance > 0.5 else -1)
    mv.hip[:, 0] += 0.022 * np.sin(2 * np.pi * ph) * (stance > 0.5)
    mv.hip[:, 1] -= ahead
    for s, off in (("l", 0.0), ("r", 0.5)):
        p = (ph + off) % 1.0
        q = np.clip((p - stance) / (1 - stance), 0, 1)              # 0 to 1 while the hoof is in the air
        on = p < stance
        y = np.where(on, -reach + 2 * reach * p / stance, reach * np.cos(np.pi * (q ** 0.9)) - 0.10 * np.sin(np.pi * q) * reach)
        z = np.where(on, 0, high * np.sin(np.pi * q ** 0.85) ** 1.2)
        tipd = np.where(on, tip * sm(0.72, 1.0, p / stance) - 0 * p, tip * (1 + 0.6 * np.sin(np.pi * np.minimum(q * 1.4, 1))) * (1 - sm(0.35, 0.95, q)) - 12 * np.sin(np.pi * sm(0.5, 1.0, q)))
        toe = np.stack([np.full(mv.n, TOE[s][0] * 0.86), TOE[s][1] + y, z], 1)
        step(mv, s, toe, tipd, yaw=4)
    w = 2 * np.pi * ph
    big = 1.0 if stance > 0.5 else 2.0
    return finish(mv, tail=lambda i: (6 * (big - 1) * (3 - 0.3 * i) + 3 * big * np.sin(2 * w - 0.7 * i), 9 * np.sin(w - 0.6 * i)))


def from_troll(T, name, dur, head=0.6, rise=0.12, fall=0.2, twist=0.4):
    """A move that starts and ends in his own stance and follows the troll between."""
    mv = Move(dur, False)
    D, B = T.turns(name, mv.t), base()
    w = sm(0, rise * dur, mv.t) * sm(dur, dur * (1 - fall), mv.t)
    for b in UPPER:
        M = D[b]
        if b in ("pelvis", "spine_01"):
            M = mix(np.eye(3)[None], M, np.full(mv.n, twist))
        if b == "Head":
            M = mix(np.eye(3)[None], M, np.full(mv.n, head))
        mv.turn(b, mix(B[b][None], M, w))
    return mv, w


def attack(T):
    mv, w = from_troll(T, "Attack", 1.25)
    hit = np.exp(-((mv.t - 0.95) / 0.13) ** 2)
    mv.hip[:, 2] -= 0.16 * hit
    mv.hip[:, 1] -= 0.10 * hit
    mv.fist[:] = (sm(0.05, 0.4, mv.t) * sm(1.25, 1.1, mv.t))[:, None]
    stand(mv)
    return finish(mv)


def hit(T):
    mv, w = from_troll(T, "Hit", 0.5833, rise=0.25, fall=0.45)
    k = np.sin(np.pi * np.clip(mv.t / 0.42, 0, 1)) ** 1.5
    mv.hip[:, 1] += 0.07 * k
    mv.hip[:, 2] -= 0.05 * k
    mv.turn("Head", RZ(14 * k) @ RX(-10 * k) @ mv.G[:, IX["Head"]])
    stand(mv)
    return finish(mv)


def keyed(t, at, rows):
    """Smooth through the keys: rows of numbers, one row a time in `at`; eases in and out of every key where it turns."""
    rows = np.array(rows, float)
    if rows.ndim == 1:
        rows = rows[:, None]
    at = np.array(at, float)
    h = np.diff(at)
    d = np.diff(rows, axis=0) / h[:, None]
    m = np.zeros_like(rows)
    for i in range(1, len(at) - 1):
        same = d[i - 1] * d[i] > 0
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        with np.errstate(divide="ignore", invalid="ignore"):
            m[i] = np.where(same, (w1 + w2) / (w1 / d[i - 1] + w2 / d[i]), 0)
    i = np.clip(np.searchsorted(at, t, side="right") - 1, 0, len(at) - 2)
    u = ((t - at[i]) / h[i])[:, None]
    hh = h[i][:, None]
    return rows[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * hh * u * (1 - u) ** 2 + rows[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * hh * u * u * (u - 1)


def death(T):
    """The head comes up, the knees go, and he falls forward on to his chest with the shackled arm flung out."""
    mv = Move(1.9, False)
    B = base()
    at = [0, 0.28, 0.72, 1.00, 1.35, 1.55, 1.90]
    X = {"pelvis": (0, -6, 4, 23, 86, 84, 84), "spine_01": (0, -8, 9, 28, 88, 88, 88), "spine_02": (0, -8, 13, 34, 90, 93, 93), "spine_03": (0, -8, 19, 40, 86, 93, 93),
         "neck_01": (0, -14, 30, 35, 52, 62, 62), "Head": (0, -26, 32, 20, 4, 21, 22)}
    for b, k in X.items():
        a = keyed(mv.t, at, k)[:, 0]
        twist = keyed(mv.t, at, {"neck_01": (0, 4, -4, -6, 8, 14, 14), "Head": (0, 8, -8, -8, 14, 28, 30)}.get(b, (0, 3, -3, -4, 3, 3, 3)))[:, 0]
        mv.turn(b, RZ(twist) @ RX(a) @ B[b])
    arms = {"l": {"upperarm": [(0, 0), (24, 16), (6, 12), (-30, 16), (-82, 16), (-85, 20), (-85, 21)], "lowerarm": [(0, 0), (4, 20), (-20, 10), (-64, 8), (-76, 2), (-73, -2), (-73, -2)],
                  "hand": [(0, 0), (10, 10), (0, 0), (-40, 0), (-50, 0), (-78, 0), (-78, 0)]},
            "r": {"upperarm": [(0, 0), (28, 20), (10, 14), (10, 26), (70, 40), (79, 28), (80, 28)], "lowerarm": [(0, 0), (-10, 24), (-8, 10), (0, 16), (72, 30), (84, 10), (85, 10)],
                  "hand": [(0, 0), (0, 10), (0, 0), (10, 0), (84, 10), (94, 0), (94, 0)]}}
    for s, x in (("l", 1), ("r", -1)):
        mv.turn("clavicle_" + s, mv.G[:, IX["spine_03"]] @ B["spine_03"].T @ B["clavicle_" + s])
        for b, k in arms[s].items():
            a = keyed(mv.t, at, k)
            mv.turn(b + "_" + s, RY(-x * a[:, 1]) @ RX(a[:, 0]) @ B[b + "_" + s])
    h = keyed(mv.t, at, [(0.010, 1.10), (0.055, 1.07), (0.10, 0.62), (0.02, 0.60), (-0.16, 0.41), (-0.18, 0.352), (-0.18, 0.350)])
    mv.hip[:, 1:] = h
    legs = {}
    for s in "lr":
        toe = np.tile(TOE[s] + STAND[s], (mv.n, 1))
        toe[:, 1] += keyed(mv.t, at, (0, 0, 0.30, 0.36, 0.50, 0.55, 0.55))[:, 0]
        step(mv, s, toe, keyed(mv.t, at, (0, 0, 60, 80, 100, 110, 110))[:, 0], yaw=8)
        legs[s] = {b: mv.G[:, IX[b + "_" + s]].copy() for b in ("thigh", "calf", "foot", "ball")}
        w = sm(0.36, 0.72, mv.t)
        x = 1 if s == "l" else -1
        for b, k in {"thigh": (0, 0, 14, 28, 90, 90, 90), "calf": (0, 0, 54, 55, 55, 53, 53), "foot": (0, 0, 108, 114, 114, 113, 113), "ball": (0, 0, 118, 130, 130, 128, 128)}.items():
            a = keyed(mv.t, at, k)[:, 0]
            M = RZ((6 if b == "thigh" else 9) * x * np.ones(mv.n)) @ RX(a)
            mv.turn(b + "_" + s, mix(legs[s][b], M, w))
        mv.turn("ball_leaf_" + s, mv.G[:, IX["ball_" + s]])
    P = mv.places()                                          # whatever is lowest rests on the ground, never under it
    low = np.min([P[:, IX[b + "_" + s], 2] - r for s in "lr" for b, r in (("calf", 0.125), ("foot", 0.090), ("ball", 0.110), ("ball_leaf", 0.0))], axis=0)
    mv.hip[:, 2] -= np.minimum(low, 0)
    mv.fist[:, 0] = keyed(mv.t, at, (0, 0.5, 0.4, 0.2, 0, 0.12, 0.12))[:, 0]
    mv.fist[:, 1] = keyed(mv.t, at, (0, 0.6, 0.5, 0.4, 0.3, 0.25, 0.25))[:, 0]
    down = sm(0.9, 1.5, mv.t)
    finish(mv, tail=lambda i: (10 * np.sin(2.2 * np.pi * np.clip(mv.t - 0.06 * i, 0, 1)) + 0.8 * sm(0.35, 0.8, mv.t) * np.cumsum((0, 16, 38, 38, 26, 10))[i], 5 * np.ones(mv.n)))
    for k in (0, 1, 7):                                      # the front of the kilt is pressed flat under him
        a = 2 * np.pi * k / KILT
        b = "kilt_%d" % k
        mv.turn(b, mv.G[:, IX[b]] @ rot(np.cross((0, 0, -1), (np.sin(a), -np.cos(a), 0)), np.radians(-(9 if k == 0 else 6) * sm(0.80, 1.15, mv.t))))
    for i, a in enumerate((94, 92, 91, 86, 66, 48)):         # and the tail comes down along the back of the kilt
        d = np.subtract(TAIL[i + 1], TAIL[i])
        b = "tail_%02d" % (i + 1)
        flat = RZ(4 + 3 * i) @ RX(a - np.degrees(np.arctan2(d[1], -d[2])))
        mv.turn(b, mix(mv.G[:, IX[b]], flat, sm(0.85 + 0.03 * i, 1.45 + 0.03 * i, mv.t)))
    return mv


def clips():
    T = Clips()
    return {"Idle_Loop": idle(T), "Walk_Loop": gait(T, "Walk_Loop", 1.3333, 0.40, 0.60, 0.13, 30, 0.018, 0.045, 0.02, 7, 5, 0.85),
            "Jog_Fwd_Loop": gait(T, "Jog_Fwd_Loop", 0.9167, 0.50, 0.40, 0.26, 42, 0.045, 0.06, 0.05, 5, 2, 0.58),
            "Attack": attack(T), "Hit": hit(T), "Death": death(T)}


# ------------------------------------------------------------------ the skin on the bones
def skin(co, W, mv, f):
    """The points of the skin at frame f of a move."""
    P = mv.places()[f]
    G = mv.G[f]
    out = np.zeros_like(co)
    for b in np.where(W.max(0) > 0)[0]:
        i = W[:, b] > 0
        out[i] += W[i, b][:, None] * ((co[i] - J0[b]) @ G[b].T + P[b])
    return out
