"""The sheep, after docs/art/sheets/animal-sheep.png and .md: an upland sheep in a deep curled fleece on slim dark legs.

    <python with bpy> tools/blender/bpy_run.py tools/blender/monsters/build_sheep.py -- [--out FILE] [--work DIR]

The skeleton and every move are the pack sheep's (Quaternius, CC0); its body is only read for the weights and is not in the result.
Sculpted with sculpt.py. Units are the skeleton's: 0.22 m each. Faces -Y, stands on Z = 0.
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sculpt as S  # noqa: E402
from sculpt import sm, lay, rgb  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
MOVES = ["Idle", "Walk", "Run", "Death"]
EYE = np.array((0.38, -2.72, 3.70))            # its place on the skin is found once the skull is made
OUT, NOSE = (0.84, -0.52, 0.12), (0, -0.90, -0.44)
K = 0.97                                     # the spec's colours, a little darker: the game lights them brightly


def tail_edge(p):
    """1 along both sides of the tail, where it lies on the rump."""
    wide = np.interp(p[:, 2], [1.85, 2.1, 2.4, 2.8, 3.1], [0.05, 0.15, 0.25, 0.28, 0.22]) + 0.05 * S.noise(p, 0.25, 51, 2)
    return sm(0.13, 0.0, np.abs(np.abs(p[:, 0]) - wide)) * sm(1.95, 2.1, p[:, 1]) * sm(1.85, 1.95, p[:, 2]) * sm(3.1, 2.8, p[:, 2])


def shape(h):
    lo, hi = (-1.45, -3.8, -0.12), (1.45, 2.95, 4.75)
    W, B = S.Field(lo, hi, h), S.Field(lo, hi, h)          # the fleece, and the bare skin under it
    # ---- fleece
    W.loft([(0, 1.55, 2.5), (0, 1.0, 2.47), (0, 0.2, 2.42), (0, -0.7, 2.44), (0, -1.35, 2.5), (0, -1.6, 2.55)],
           [(0.88, 0.90, 0.90), (1.14, 1.02, 1.02), (1.25, 1.0, 1.08), (1.19, 1.0, 1.06), (0.98, 0.95, 0.98), (0.76, 0.78, 0.80)], 0.1, power=2.2)
    W.loft([(0, -1.2, 2.72), (0, -1.65, 3.05), (0, -1.98, 3.42), (0, -2.12, 3.62)],
           [(0.84, 0.72, 0.8), (0.64, 0.56, 0.66), (0.49, 0.44, 0.5), (0.44, 0.40, 0.40)], 0.35)
    W.loft([(0.5, 1.2, 2.6), (0.62, 1.55, 2.0), (0.62, 1.70, 1.55), (0.61, 1.70, 1.42)],
           [(0.52, 0.72, 0.72), (0.40, 0.56, 0.5), (0.27, 0.32, 0.33), (0.2, 0.25, 0.25)], 0.22, mirror=True)
    W.loft([(0.45, -1.15, 2.4), (0.6, -1.28, 1.8), (0.62, -1.32, 1.42), (0.62, -1.32, 1.3)],
           [(0.45, 0.55, 0.55), (0.34, 0.40, 0.40), (0.25, 0.28, 0.28), (0.2, 0.23, 0.23)], 0.22, mirror=True)
    W.loft([(0, 2.02, 3.02), (0, 2.27, 2.8), (0, 2.38, 2.4), (0, 2.38, 1.98)], [(0.17, 0.17), (0.23, 0.17), (0.19, 0.15), (0.07, 0.07)], 0.06)
    skull(B)
    W.ball((0, -2.32, 3.97), (0.37, 0.38, 0.25), 0.16)                                        # the cap of wool on the poll
    W.ball((0, -2.64, 3.92), (0.20, 0.27, 0.15), 0.12)                                        # and the forelock over the brow
    # the fleece grows out of the skull: deep on the poll, thinning to nothing where the face begins
    p = np.stack(np.meshgrid(*W.points(), indexing="ij"), -1).reshape(-1, 3)
    near = p[:, 1] < -1.7
    q = p[near]
    s = face_edge(q)
    deep = 0.02 + 0.09 * sm(0.02, -0.28, s)
    w = W.d.reshape(-1)
    b = B.d.reshape(-1)[near]
    ears(B)
    w[near] = S.smax(S.smin(w[near], b - deep, 0.10), 0.9 * s, 0.05).astype(np.float32)
    # curls: round lumps with creases between, larger on the back, small on the head
    ax = np.stack(np.meshgrid(*W.points(), indexing="ij"), -1).reshape(-1, 3)
    d = W.d.reshape(-1)
    near = np.abs(d) < 0.35
    p = ax[near]
    q = p + 0.10 * np.stack([S.noise(p, 0.7, s) for s in (1, 2, 3)], 1)
    small = sm(-1.9, -2.3, p[:, 1]) * sm(3.2, 3.6, p[:, 2])
    hem = sm(1.75, 1.35, p[:, 2])
    a1, _ = S.cells(q * (1, 1, 0.75), 0.40, 5)
    b1, _ = S.cells(q * (1, 1, 0.8), 0.20, 6)
    c1, c2 = S.cells(q * (1, 1, 0.8), 0.115, 7)
    lump = (0.56 - a1) * 0.17 * (1 - 0.45 * small) + 0.05 * S.noise(p, 1.1, 9, 2) * (1 - small)
    lump += hem * (0.07 * S.noise(p * (1, 1, 0.35), 0.18, 12, 1) - 0.02)
    lump -= 0.085 * tail_edge(p)
    b = 0.5 - b1
    fine = lump + b * 0.085 + np.clip(c2 - c1, 0, 0.45) * 0.035
    lump += b * (0.02 + 0.03 * small)
    W.fine = W.d.copy()
    e = W.fine.reshape(-1)
    e[near] -= fine.astype(np.float32)
    d[near] -= lump.astype(np.float32)
    # ---- legs
    B.loft([(0.60, -1.3, 1.85), (0.62, -1.33, 1.2), (0.62, -1.27, 0.9), (0.62, -1.23, 0.55), (0.62, -1.22, 0.36), (0.62, -1.27, 0.22)],
           [(0.19, 0.22), (0.15, 0.165), (0.105, 0.12), (0.092, 0.11), (0.115, 0.135), (0.105, 0.12)], 0.04, mirror=True)
    B.ball((0.62, -1.41, 1.16), (0.11, 0.07, 0.15), 0.07, mirror=True)
    B.loft([(0.61, 1.68, 1.9), (0.61, 1.80, 1.38), (0.61, 1.77, 1.05), (0.61, 1.68, 0.62), (0.61, 1.65, 0.36), (0.61, 1.59, 0.22)],
           [(0.2, 0.26), (0.135, 0.185), (0.105, 0.135), (0.092, 0.11), (0.115, 0.135), (0.105, 0.12)], 0.04, mirror=True)
    B.ball((0.61, 1.96, 1.40), (0.055, 0.06, 0.13), 0.07, mirror=True)
    for x, y in ((0.62, -1.27), (0.61, 1.59)):
        for s in (-1, 1):
            B.loft([(x + s * 0.058, y - 0.01, 0.25), (x + s * 0.068, y - 0.07, 0.14), (x + s * 0.075, y - 0.10, 0.0)],
                   [(0.055, 0.10), (0.064, 0.135), (0.068, 0.165)], 0.012, power=2.4, mirror=True)
            B.ball((x + s * 0.055, y + 0.145, 0.34), (0.033, 0.035, 0.045), 0.03, mirror=True)      # dew claws
    F = S.Field(lo, hi, h)
    F.d = S.smin(W.d, B.d, 0.02)
    z = F.points()[2]
    F.d = np.maximum(F.d, -z[None, None, :] + 0.0)
    D = S.Field(lo, hi, h)
    D.d = np.maximum(S.smin(W.fine, B.d, 0.02), -z[None, None, :])
    F.wool, F.bare, F.detail = W, B, D
    return F


def face_edge(p):
    """How far in front of the wool's edge a point is: the edge runs over the brow in a tongue, behind the eye and down behind the jaw."""
    ax, z = np.abs(p[:, 0]), p[:, 2]
    y = np.interp(z, [2.6, 2.95, 3.3, 3.65, 3.9, 4.05], [2.86, 2.74, 2.60, 2.44, 2.42, 2.44])
    y = y + 0.50 * np.exp(-(ax / 0.17) ** 2) * sm(3.60, 3.8, z)
    return -p[:, 1] - y + 0.07 * S.noise(p, 0.15, 61, 2)


def skull(B):
    """The skull and its muzzle, after the drawing: a broad brow, a straight nose, a deep jaw that runs level to the chin."""
    global EYE
    B.loft([(0, -2.20, 3.62), (0, -2.52, 3.52), (0, -2.82, 3.37), (0, -3.08, 3.23), (0, -3.28, 3.13), (0, -3.40, 3.07)],
           [(0.37, 0.40, 0.42), (0.415, 0.44, 0.44), (0.35, 0.37, 0.41), (0.262, 0.29, 0.345), (0.228, 0.225, 0.275), (0.20, 0.16, 0.21)], 0.05, power=2.3)
    B.ball((0.25, -2.50, 3.24), (0.12, 0.30, 0.25), 0.16, mirror=True)                        # the jaw muscle
    B.ball((0, -3.02, 3.44), (0.105, 0.36, 0.09), 0.12, rot=[(1, 0, 0), (0, 0.80, 0.60), (0, -0.60, 0.80)])   # the nose bone
    B.loft([(0.35, -2.66, 3.46), (0.29, -2.88, 3.36), (0.20, -3.10, 3.24)], [0.02, 0.02, 0.01], 0.20, mirror=True)       # the cheekbone, down from the eye
    B.loft([(0.34, -2.98, 3.52), (0.25, -3.14, 3.34)], [0.03, 0.02], 0.16, mode="carve", mirror=True)                # the hollow beside the nose
    EYE = S.on_skin(B, -2.80, 3.65)
    B.ball(EYE - np.array(OUT) * 0.085, 0.105, 0.05, mirror=True)                             # the ball under its lids
    B.loft([EYE + (-0.04, 0.24, 0.02), EYE + (-0.012, 0.06, 0.115), EYE + (-0.07, -0.05, 0.105), EYE + (-0.15, -0.13, 0.085)], [0.02, 0.034, 0.026, 0.01], 0.15, mirror=True)      # the brow
    B.ball((0.085, -3.40, 3.06), (0.125, 0.125, 0.115), 0.06, mirror=True)                    # the upper lip, parted under the nose
    B.ball((0, -3.44, 3.15), (0.12, 0.085, 0.085), 0.05)                                      # the nose pad
    B.ball((0, -3.30, 2.935), (0.175, 0.185, 0.095), 0.06)                                    # the lower lip and chin
    B.loft([(0.05, -3.56, 3.12), (0.105, -3.50, 3.165), (0.16, -3.42, 3.16)], [0.018, 0.032, 0.018], 0.03, mode="carve", mirror=True)
    B.loft([(0, -3.56, 2.985), (0.14, -3.49, 2.975), (0.215, -3.33, 2.975), (0.235, -3.14, 3.015)], [0.016, 0.016, 0.016, 0.01], 0.03, mode="carve", mirror=True)
    B.loft([(0, -3.55, 3.07), (0, -3.545, 2.99)], [0.012, 0.012], 0.03, mode="carve")


def ears(B):
    # held out to the side and a little down, cupped to the front
    E0, E1 = np.array((0.34, -2.34, 3.84)), np.array((1.04, -2.26, 3.76))
    at = lambda t, x=0, y=0, z=0: E0 + (E1 - E0) * t + np.array((x, y, z))
    B.loft([at(0), at(0.3, 0, 0, 0.02), at(0.65, 0, 0, 0.03), at(1)], [(0.09, 0.08), (0.145, 0.065), (0.15, 0.05), (0.05, 0.03)], 0.05, side=(0, 0.45, 0.9),
           mirror=True)
    B.loft([at(0.2, 0, -0.085, 0), at(0.45, 0, -0.085, 0.02), at(0.7, 0, -0.07, 0.02), at(0.93, 0, -0.045, 0.01)],
           [(0.05, 0.065), (0.105, 0.07), (0.10, 0.055), (0.02, 0.025)], 0.03, side=(0, 0.45, 0.9), mode="carve", mirror=True)


def keep(co):
    k = 0.30 + 0.0 * co[:, 0]
    head = sm(-2.45, -2.6, co[:, 1]) * sm(4.1, 3.95, co[:, 2] - 0.25 * (-2.6 - co[:, 1]))
    ear = sm(0.42, 0.5, np.abs(co[:, 0])) * sm(-1.9, -2.05, co[:, 1]) * sm(3.4, 3.55, co[:, 2])
    leg = sm(1.35, 1.2, co[:, 2])
    k = np.maximum(k, 0.72 * leg)
    k = np.maximum(k, 0.88 * head)
    k = np.maximum(k, 0.90 * ear)
    d = np.linalg.norm(np.stack([np.abs(co[:, 0]), co[:, 1], co[:, 2]], 1) - EYE, axis=1)
    return np.maximum(k, 1.0 * (d < 0.17))


def group(c):
    g = np.zeros(len(c), int)
    g[(c[:, 1] < -2.5) | ((np.abs(c[:, 0]) > 0.42) & (c[:, 1] < -1.95) & (c[:, 2] > 3.5))] = 1
    g[c[:, 2] < 1.3] = 2
    return g


FLEECE = [rgb(c) for c in ("#A89A82", "#D9CDB8", "#E8DFCF")]
SKIN = rgb("#6B5643")                       # the drawing's brown; the shade in the creases brings it to the spec's #4E3C2E


def paint(P, N, F, ao):
    p = P.astype(np.float64)
    wool, wl = S.swatch("wool"), S._sw["wool:lum"]
    size = 1.5
    inside = F.wool.sample(p) - F.bare.sample(p)
    head = sm(-2.2, -2.5, p[:, 1])
    w = sm(0.09, 0.03, inside + 0.02 * S.noise(p, 0.12, 3, 1))                   # 1 = fleece
    lum = S.tri(wl, p, N, size)
    hair = S.tri(S.shrink(S.swatch("coat"), 2).mean(2), p, N, 1.1, turn=-0.5)
    hair = np.clip(1 + 1.5 * (hair - 1), 0.3, 1.8)
    relief = w * 0.055 * np.clip(lum, 0.3, 1.5) + (1 - w) * 0.026 * hair
    if ao is None:
        return None, relief
    ax = np.abs(p[:, 0])
    # ---- fleece: dark between the locks, light on them
    c = S.tri(wool, p, N, size)
    t = np.clip((c.mean(1) - 0.45) / 0.72, 0, 1)
    f = np.where((t < 0.5)[:, None], FLEECE[0] * 1.0 + (FLEECE[1] - FLEECE[0]) * (t * 2)[:, None], FLEECE[1] + (FLEECE[2] - FLEECE[1]) * (t * 2 - 1)[:, None])
    f = f * (0.55 + 0.45 * c / np.maximum(c.mean(1, keepdims=True), 0.05))
    grey = sm(2.2, 1.35, p[:, 2]) * 0.45 + 0.10 * S.noise(p, 1.0, 21, 2)
    f = lay(f, f * rgb("#A79C8C") / FLEECE[1], np.clip(grey, 0, 0.8))
    f *= (1 + 0.07 * S.noise(p, 0.45, 22, 2))[:, None]
    f = f * (1.0, 0.95, 0.885)
    f = f * (1 - 0.06 * tail_edge(p))[:, None]                                    # shade down both sides of the tail
    # ---- bare skin
    s = SKIN * (0.35 + 0.65 * hair)[:, None] * (1 + 0.20 * S.noise(p, 0.35, 31, 3))[:, None]
    up = sm(0.0, 0.9, N[:, 2]) * head
    s = s * (1 + 0.22 * up)[:, None]
    leg = sm(1.5, 1.2, p[:, 2])
    s = lay(s, s * 1.12, leg * sm(0.2, 0.9, S.noise(p * (1, 1, 0.25), 0.2, 33, 2)))
    # the face, after the drawing: pale down the nose and round the lips, dark at the nostrils, the parted lip and the mouth
    y, z = -p[:, 1], p[:, 2]
    n1 = S.noise(p, 0.10, 35, 2)
    wide = np.interp(z, [3.16, 3.26, 3.45, 3.75], [0.17, 0.13, 0.06, 0.02])
    pale = sm(wide + 0.07, wide - 0.05, ax + 0.04 * n1) * sm(3.80, 3.5, z) * sm(3.17, 3.22, z) * sm(2.85, 3.0, y)
    s = lay(s, rgb("#CDB79C") * (0.45 + 0.55 * hair)[:, None], 0.80 * pale)
    s = lay(s, rgb("#94806A") * (0.45 + 0.55 * hair)[:, None], 0.65 * sm(3.10, 3.34, y + 0.05 * n1) * sm(3.24, 3.14, z))
    s = lay(s, s * 0.72, sm(0.08, 0.24, ax) * sm(3.0, 3.25, z + 0.1 * n1) * sm(3.7, 3.35, z) * sm(3.3, 3.0, y) * sm(2.6, 2.95, y) * 0.6)
    pad = sm(3.46, 3.50, y) * sm(0.125, 0.10, ax + 0.5 * np.abs(z - 3.17)) * sm(3.06, 3.10, z) * sm(3.235, 3.21, z)
    s = lay(s, rgb("#3A2D27")[None], pad * 0.9)
    k = np.clip((ax - 0.05) / 0.11, 0, 1)
    slit = np.abs(z - (3.125 + 0.045 * np.sin(k * 2.2))) - 0.026 * np.sin(np.pi * np.clip(k * 0.9 + 0.1, 0, 1))
    s = lay(s, rgb("#140D0B")[None], sm(0.012, -0.006, slit) * sm(0.02, 0.045, ax) * sm(0.185, 0.165, ax) * sm(3.34, 3.38, y))
    s = lay(s, rgb("#1E1512")[None], sm(0.014, 0.004, ax) * sm(3.46, 3.49, y) * sm(2.98, 2.99, z) * sm(3.12, 3.10, z) * 0.9)
    mouth = np.abs(z - 2.978 - 0.04 * sm(3.35, 3.12, y))
    s = lay(s, rgb("#1A1310")[None], sm(0.022, 0.007, mouth) * sm(3.08, 3.16, y) * 0.9)
    ear = sm(0.5, 0.6, ax) * sm(3.4, 3.5, p[:, 2]) * sm(-0.1, -0.6, N[:, 1])
    s = lay(s, rgb("#7A5C4A") * (0.6 + 0.4 * hair)[:, None], 0.25 * ear)
    mid = np.abs(p[:, 2] - np.interp(ax, [0.34, 0.8, 1.04], [3.85, 3.82, 3.77])) / np.interp(ax, [0.45, 0.6, 0.85, 1.0], [0.08, 0.11, 0.11, 0.03])
    s = lay(s, s * 0.42, sm(0.44, 0.54, ax) * sm(3.4, 3.5, p[:, 2]) * sm(0.0, -0.5, N[:, 1]) * sm(1.0, 0.3, mid + 0.3 * n1) * sm(1.02, 0.8, ax) * 0.85)
    hoof = sm(0.27, 0.23, p[:, 2])
    s = lay(s, rgb("#2B2420") * (1 + 0.15 * S.noise(p * (0.3, 0.3, 3), 0.2, 37, 2))[:, None], hoof)
    col = lay(s, f, w)
    a = 0.30 + 0.70 * ao
    a = np.where(w > 0.5, 0.62 + 0.38 * ao, a)
    col = col * a[:, None] ** np.array((0.85, 1.0, 1.2))                          # shade in wool and hair is warm
    col = col * K
    col, _ = S.eye(col, p, EYE, OUT, NOSE, (0.105, 0.043, 0.038), rgb("#6E4A20"), rgb("#4A3526"), (0.036, 0.019), rgb("#17100C"), 0.45)
    return col, relief


def fix(W, co, names):
    """The wool skirts and the tail go with the body, the whole head with the head bone."""
    i = {n: k for k, n in enumerate(names)}
    head = sm(-2.28, -2.55, co[:, 1] - 0.25 * (co[:, 2] - 3.6)) * sm(2.7, 2.9, co[:, 2])
    head = np.maximum(head, sm(0.42, 0.55, np.abs(co[:, 0])) * sm(3.45, 3.6, co[:, 2]) * sm(-1.85, -2.0, co[:, 1]))
    H = np.zeros_like(W)
    H[:, i["Head"]] = 1
    return W * (1 - head[:, None]) + H * head[:, None]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "staged", "animal-sheep.glb"))
    ap.add_argument("--work")
    ap.add_argument("--h", type=float, default=0.026)
    ap.add_argument("--tris", type=int, default=7400)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    F = shape(a.h)
    arm, src = S.load_pack(os.path.join(ROOT, "assets/models/quaternius-farm/glTF/Sheep.gltf"), "Sheep", MOVES)
    S.build("sheep", F, arm, src, a.out, target=a.tris, keep=keep, group=group, scale={0: 1.0, 1: 2.3, 2: 1.25}, paint=paint, fix=fix, work=a.work)


if __name__ == "__main__":
    main()
