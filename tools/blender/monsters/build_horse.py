"""The horse, after docs/art/sheets/animal-horse.png and .md: a sturdy working cob, bay as drawn, or grey-white for the second one.

    <python with bpy> tools/blender/bpy_run.py tools/blender/monsters/build_horse.py -- [--coat bay|grey] [--out FILE] [--work DIR]

The skeleton and every move are the pack horse's (Quaternius, CC0); its body is only read for the weights and is not in the result.
Sculpted with sculpt.py. Units are the skeleton's. Faces -Y, stands on Z = 0; the horse's left is +X, the side its mane falls on.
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
MOVES = ["Idle", "Walk", "Gallop", "Eating", "Death"]
EYE = np.array((0.30, -2.86, 4.05))
OUT, NOSE = (0.93, -0.34, 0.14), (0, -0.70, -0.72)
TAIL = [(0, 1.70, 3.40), (0, 1.95, 3.30), (0, 2.10, 2.95), (0, 2.14, 2.45), (0, 2.14, 1.9), (0, 2.14, 1.4), (0, 2.15, 0.75)]
CREST = [(-1.05, 3.66), (-1.35, 3.92), (-1.65, 4.17), (-1.95, 4.38), (-2.22, 4.50), (-2.46, 4.53)]       # y and z of the line the mane grows from
COATS = {
    "bay": dict(deep="#54382A", mid="#775441", lit="#987159", mane="#2A1F18", shine="#4A3A2E", points="#2A1F18", muzzle="#4B3C36", pale="#B48A66", dapple=0.0),
    "grey": dict(deep="#8F8B86", mid="#C2BDB4", lit="#E0DBD1", mane="#7D7974", shine="#B9B4AB", points="#77726C", muzzle="#57504D", pale="#E8E2D6", dapple=0.5),
}


def shape(h):
    lo, hi = (-1.15, -3.85, -0.12), (1.15, 2.55, 5.05)
    F = S.Field(lo, hi, h)
    F.loft([(0, 1.80, 2.95), (0, 1.50, 2.97), (0, 1.05, 2.93), (0, 0.4, 2.83), (0, -0.3, 2.78), (0, -0.9, 2.82), (0, -1.4, 2.90), (0, -1.72, 2.92)],
           [(0.36, 0.46, 0.44), (0.62, 0.74, 0.62), (0.80, 0.82, 0.78), (0.88, 0.70, 0.92), (0.91, 0.69, 0.95), (0.84, 0.80, 0.88), (0.68, 0.80, 0.72), (0.44, 0.52, 0.52)],
           0.08, power=2.15, samples=64)
    F.loft([(0, -1.20, 2.95), (0, -1.55, 3.30), (0, -1.85, 3.67), (0, -2.13, 3.97), (0, -2.42, 4.12)],
           [(0.62, 0.68, 0.70), (0.50, 0.60, 0.66), (0.375, 0.50, 0.56), (0.30, 0.43, 0.46), (0.255, 0.38, 0.36)], 0.30, samples=64)                 # neck
    F.loft([(0, -0.35, 3.30), (0, -0.85, 3.42), (0, -1.25, 3.42)], [(0.20, 0.18), (0.24, 0.24), (0.22, 0.28)], 0.30)     # withers
    F.loft([(0, 0.9, 3.48), (0, 1.35, 3.42), (0, 1.72, 3.20)], [(0.34, 0.20), (0.36, 0.22), (0.24, 0.20)], 0.25)            # croup
    F.ball((0.50, -1.15, 2.95), (0.30, 0.42, 0.66), 0.20, mirror=True)                                             # shoulder
    F.ball((0.52, -1.28, 2.35), (0.23, 0.30, 0.34), 0.16, mirror=True)                                             # upper arm
    F.ball((0.27, -1.70, 2.60), (0.25, 0.20, 0.32), 0.18, mirror=True)                                             # breast
    F.ball((0.48, 1.25, 2.92), (0.36, 0.56, 0.66), 0.20, mirror=True)                                              # quarter
    F.ball((0.30, 1.50, 2.75), (0.30, 0.38, 0.62), 0.22, mirror=True)                                              # its back
    F.loft([(0.90, 0.62, 3.2), (0.94, 0.66, 2.7), (0.86, 0.72, 2.25)], [0.05, 0.07, 0.06], 0.22, mode="carve", mirror=True)                        # hollow of the flank
    F.loft([(0.80, -1.62, 3.55), (0.78, -1.72, 3.1), (0.70, -1.72, 2.7)], [0.03, 0.05, 0.04], 0.22, mode="carve", mirror=True)                     # before the shoulder
    F.loft([(0.99, -0.72, 3.2), (0.99, -0.70, 2.7), (0.92, -0.72, 2.3)], [0.03, 0.05, 0.04], 0.20, mode="carve", mirror=True)                      # behind it
    F.loft([(0, -1.98, 2.9), (0, -2.02, 2.5), (0, -1.75, 2.1)], [0.015, 0.03, 0.02], 0.12, mode="carve")                                            # between the breasts
    # ---- legs
    F.loft([(0.46, -1.20, 2.55), (0.45, -1.30, 2.1), (0.43, -1.32, 1.65), (0.42, -1.33, 1.38), (0.42, -1.34, 1.20), (0.42, -1.29, 1.0), (0.42, -1.26, 0.72), (0.42, -1.26, 0.46), (0.42, -1.33, 0.28)],
           [(0.28, 0.42), (0.25, 0.36), (0.185, 0.235), (0.158, 0.18), (0.170, 0.195), (0.130, 0.155), (0.118, 0.145), (0.150, 0.165), (0.145, 0.155)], 0.10, mirror=True, samples=72)
    F.ball((0.42, -1.42, 1.23), (0.115, 0.075, 0.14), 0.06, mirror=True)
    F.loft([(0.42, 1.18, 2.95), (0.47, 1.20, 2.45), (0.45, 1.42, 1.98), (0.42, 1.68, 1.58), (0.42, 1.78, 1.34), (0.42, 1.75, 1.05), (0.42, 1.76, 0.72), (0.42, 1.77, 0.46), (0.42, 1.68, 0.28)],
           [(0.36, 0.70), (0.36, 0.62), (0.26, 0.40), (0.165, 0.25), (0.160, 0.235), (0.130, 0.165), (0.122, 0.155), (0.150, 0.170), (0.145, 0.155)], 0.10, mirror=True, samples=72)
    F.ball((0.42, 1.94, 1.45), (0.06, 0.07, 0.13), 0.07, mirror=True)
    for y in (-1.38, 1.62):
        F.loft([(0.42, y + 0.03, 0.27), (0.42, y - 0.02, 0.14), (0.42, y - 0.05, 0.0)], [(0.165, 0.18), (0.188, 0.215), (0.205, 0.245)], 0.012, power=2.2, mirror=True)
    G = S.Field(lo, hi, h)                                                                                          # the feathering
    for y, b in ((-1.26, -1.13), (1.77, 1.90)):
        G.loft([(0.42, b - 0.02, 0.88), (0.42, b + 0.05, 0.62), (0.42, b + 0.05, 0.38), (0.42, b - 0.01, 0.13)], [(0.05, 0.04), (0.11, 0.07), (0.17, 0.12), (0.15, 0.07)], 0.05, mirror=True)
        G.ball((0.42, y - 0.06, 0.27), (0.195, 0.20, 0.10), 0.06, mirror=True)
    skull(F)
    # ---- hair: the crest and its locks over the near side, the forelock, the tail
    M = S.Field(lo, hi, h)
    M.loft([(0, y, z - 0.05) for y, z in CREST], [(0.05, 0.06), (0.065, 0.085), (0.07, 0.095), (0.07, 0.095), (0.07, 0.085), (0.06, 0.06)], 0.02, samples=60)
    rng = np.random.default_rng(3)
    for i, t in enumerate(np.linspace(0.45, 4.75, 9)):
        y, z = S.pchip(np.arange(6), np.array(CREST), np.array([t]))[0]
        n = 0.62 + 0.16 * np.sin(np.pi * (i + 1) / 10) + 0.09 * rng.uniform(-1, 1)
        way, wide = [(0.0, y, z + 0.02)], [(0.10, 0.04)]
        for k, u in enumerate(np.linspace(0.14, 1, 5)):
            yy, zz = y + 0.04 * u + 0.05 * u * rng.uniform(-1, 1), z - n * u
            q = S.on_skin(F, yy, zz, 0.02, 1.1)
            way.append((q[0] + 0.022, yy, zz))
            wide.append((0.135 * (1 - u ** 3) + 0.02, 0.050 * (1 - 0.6 * u)))
        M.loft(way, wide, 0.028, side=(0, 1, 0.3), samples=40)
    fy = lambda z: front(F, 0, z)
    for x, n in ((-0.055, 0.50), (0.05, 0.56), (0.0, 0.62)):
        zs = np.linspace(4.52, 4.52 - n, 5)
        M.loft([(x * (1 + 0.5 * i), min(fy(z), -2.55) - 0.006, z) for i, z in enumerate(zs)], [(0.07, 0.03), (0.085, 0.045), (0.08, 0.042), (0.06, 0.035), (0.02, 0.012)], 0.03, samples=40)
    T = S.Field(lo, hi, h)
    T.loft(TAIL, [(0.10, 0.09), (0.13, 0.12), (0.20, 0.15), (0.255, 0.175), (0.26, 0.17), (0.22, 0.14), (0.05, 0.035)], 0.03, samples=72)
    for X, amp, size, seed in ((M, 0.020, 0.075, 21), (T, 0.030, 0.10, 22), (G, 0.018, 0.07, 23)):
        p, i = S.grid(X, 0.2)
        d = X.d.reshape(-1)
        d[i] += (amp * S.hairs(p, size, 14, seed)).astype(np.float32)
        X.d = d.reshape(X.d.shape)
    p, i = S.grid(F, 0.2)
    d = F.d.reshape(-1)
    d[i] -= (0.018 * S.noise(p, 0.6, 4, 2) * sm(-2.3, -2.0, p[:, 1])).astype(np.float32)
    F.d = d.reshape(F.d.shape)
    F.mane, F.tail, F.feather = M, T, G
    S.melt(F, G, 0.05)
    S.melt(F, M, 0.012)
    S.melt(F, T, 0.05)
    F.d = np.maximum(F.d, -F.points()[2][None, None, :])
    return F


def front(F, x, z):
    y = np.linspace(-3.8, -2.0, 700)
    y = np.append(y, -2.45)
    x, z = float(x), float(z)
    return y[np.argmax(np.append(F.sample(np.stack([np.full(700, x), y[:700], np.full(700, z)], 1)) < 0, True))]


NOSTRIL = np.array((0.13, -3.42, 3.43))
MOUTH = [(0, -3.47, 3.225), (0.10, -3.42, 3.215), (0.165, -3.30, 3.225), (0.185, -3.16, 3.29), (0.19, -3.05, 3.36)]


def skull(F, ears=True):
    """Long and straight-faced, a flat round cheek, the eye out at the side under its brow, a soft square muzzle."""
    global EYE, NOSTRIL, MOUTH
    F.loft([(0, -2.45, 4.17), (0, -2.70, 4.10), (0, -2.92, 3.90), (0, -3.10, 3.69), (0, -3.24, 3.51), (0, -3.33, 3.39)],
           [(0.255, 0.31, 0.32), (0.305, 0.315, 0.42), (0.250, 0.27, 0.40), (0.200, 0.225, 0.30), (0.190, 0.200, 0.21), (0.185, 0.165, 0.17)], 0.07, power=2.35, samples=60)
    F.ball((0.155, -2.66, 3.86), (0.115, 0.27, 0.27), 0.09, mirror=True)                                           # cheek
    F.loft([(0.255, -2.95, 3.97), (0.215, -3.08, 3.80), (0.17, -3.19, 3.66)], [0.012, 0.016, 0.006], 0.09, mirror=True)      # the crest of the cheek
    F.loft([(0.235, -3.10, 3.92), (0.205, -3.24, 3.74)], [0.010, 0.010], 0.12, mode="carve", mirror=True)          # beside the nose
    F.loft([(0.27, -2.72, 4.36), (0.27, -2.80, 4.27)], [0.006, 0.006], 0.10, mode="carve", mirror=True)            # the hollow over the eye
    EYE = S.on_skin(F, -2.87, 4.045, 0.05, 0.6)
    F.ball(EYE + (0.03, -0.01, 0), (0.035, 0.09, 0.06), 0.06, mode="carve", mirror=True)
    EYE = S.on_skin(F, -2.87, 4.045, 0.05, 0.6)
    F.ball(EYE - np.array(OUT) * 0.058, 0.074, 0.025, mirror=True)
    F.loft([EYE + (-0.01, 0.13, 0.03), EYE + (0.012, 0.04, 0.095), EYE + (-0.005, -0.06, 0.085), EYE + (-0.05, -0.12, 0.04)], [0.015, 0.030, 0.028, 0.012], 0.07, mirror=True)
    EYE = S.on_skin(F, -2.87, 4.045, 0.05, 0.6)
    # ---- muzzle: two soft pads, the lip over a smaller lower one
    F.ball((0.095, -3.36, 3.40), (0.095, 0.105, 0.135), 0.05, mirror=True)
    F.ball((0, -3.39, 3.29), (0.150, 0.085, 0.075), 0.05)
    F.loft([(0, -3.385, 3.165), (0, -3.25, 3.160), (0, -3.05, 3.31), (0, -2.80, 3.52)], [(0.130, 0.060), (0.160, 0.078), (0.165, 0.14), (0.17, 0.18)], 0.085)
    y = front(F, 0.115, 3.44)
    way = [(0.075, 3.385, 0.014), (0.095, 3.440, 0.030), (0.140, 3.475, 0.033), (0.170, 3.440, 0.018)]
    at = [(x, front(F, x, z), z) for x, z, _ in way]
    F.loft([(x + 0.004, yy + 0.012, z + 0.030) for x, yy, z in at[1:]], [0.018, 0.026, 0.018], 0.03, mirror=True)
    at = [(x, front(F, x, z), z) for x, z, _ in way]
    N = S.Field([-0.35, -3.75, 3.2], [0.35, -3.1, 3.65], F.h)
    N.loft([(x, yy + 0.006, z) for x, yy, z in at], [r for *_, r in way], 0.008, mirror=True)
    F.loft([(x, yy + 0.010, z) for x, yy, z in at], [r for *_, r in way], 0.016, mode="carve", mirror=True)
    F.nostril, NOSTRIL = N, np.array(at[2])
    MOUTH = [(x, front(F, x, z), z) for x, z in ((0, 3.215), (0.07, 3.212), (0.125, 3.215))] + [tuple(S.on_skin(F, y, z, 0.02, 0.5)) for y, z in ((-3.26, 3.222), (-3.17, 3.228))]
    F.loft(MOUTH, [0.006, 0.007, 0.007, 0.006, 0.002], 0.030, mode="carve", mirror=True)
    if not ears:
        return
    # ---- ears: upright, a little forward, cupped to the front and out
    E0, E1, E2 = np.array((0.150, -2.47, 4.40)), np.array((0.185, -2.52, 4.66)), np.array((0.175, -2.60, 4.90))
    F.loft([E0, (E0 + E1) / 2, E1, (E1 + E2) / 2 + (0.012, 0, 0), E2], [(0.070, 0.065), (0.088, 0.062), (0.092, 0.050), (0.066, 0.036), (0.012, 0.012)], 0.035, side=(1, -0.35, 0), mirror=True, up=(0, 1, 0))
    c = np.array((0.018, -0.058, 0))
    F.loft([(E0 + E1) / 2 + c + (0, 0, 0.02), E1 + c, (E1 + E2) / 2 + c * 0.9 + (0.012, 0, 0), E2 + c * 0.8 - (0, 0, 0.05)], [(0.032, 0.045), (0.060, 0.050), (0.042, 0.036), (0.008, 0.012)], 0.02,
           side=(1, -0.35, 0), mode="carve", mirror=True, up=(0, 1, 0))


def q_(co):
    return np.stack([np.abs(co[:, 0]), co[:, 1], co[:, 2]], 1)


def keep(co):
    ax, y, z = q_(co).T
    k = np.full(len(co), 0.32)
    k = np.maximum(k, 0.62 * sm(1.5, 1.3, z))
    k = np.maximum(k, 0.55 * sm(2.0, 2.08, y))
    k = np.maximum(k, 0.76 * sm(-2.5, -2.7, y))
    k = np.maximum(k, 0.88 * (z > 4.45) * (ax > 0.07) * (y < -2.3))
    k = np.maximum(k, 0.86 * sm(-3.15, -3.28, y))
    k = np.maximum(k, 0.60 * (co[:, 0] > 0.1) * sm(-1.2, -1.3, y) * sm(3.2, 3.4, z))
    k = np.maximum(k, 1.0 * (np.linalg.norm(q_(co) - NOSTRIL, axis=1) < 0.09))
    return np.maximum(k, 1.0 * (np.linalg.norm(q_(co) - EYE, axis=1) < 0.13))


def group(c):
    g = np.zeros(len(c), int)
    g[(c[:, 1] < -2.45) & (c[:, 2] > 2.9)] = 1
    g[c[:, 2] < 1.4] = 2
    g[c[:, 1] > 2.02] = 0
    return g


def painter(coat):
    C = {k: rgb(v) if isinstance(v, str) else v for k, v in COATS[coat].items()}

    def paint(P, N, F, ao):
        p = P.astype(np.float64)
        ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        sw = S.shrink(S.swatch("coat"), 2)
        c = S.tri(sw, p, N, 1.9, turn=0.18)
        fc = S.tri(sw, p, N, 0.95, turn=0.35)
        c = lay(c, np.clip(1 + 1.3 * (fc - 1), 0.4, 1.7), sm(-2.45, -2.7, y))
        hair = c.mean(1)
        long = S.hairs(p, 0.028, 16, 31)
        md = F.mane.sample(p) - 0.030 * np.clip(long, -0.3, 1) * (p[:, 0] > 0.02)
        mane = sm(0.020, 0.004, md) * (z > 3.0)
        tail = sm(0.03, 0.0, F.tail.sample(p)) * sm(1.72, 1.86, y + 0.05 * long)
        feather = sm(0.045, 0.005, F.feather.sample(p) - 0.02 * long)
        hoof = sm(0.215, 0.185, z + 0.05 * long * feather + 0.012 * S.noise(p, 0.1, 15, 1))
        locks = np.maximum(mane, tail)
        relief = (1 - hoof) * (1 - locks) * 0.018 * hair + np.maximum(locks, 0.7 * feather) * 0.016 * long * (1 - hoof)
        if ao is None:
            return None, relief
        n1, n2, n3 = S.noise(p, 0.45, 41, 3), S.noise(p, 0.12, 42, 2), S.noise(p, 1.0, 43, 3)
        lit = 0.45 + 0.30 * N[:, 2] + 0.32 * n3 + 0.9 * (hair - 1)
        # muscles catch the light: the round of the quarter, the barrel and the shoulder
        col = S.tone(lit, C["deep"], C["mid"], C["lit"])
        if C["dapple"]:
            d1, _ = S.cells(p + 0.05 * n1[:, None], 0.22, 9)
            col = col * (1 - C["dapple"] * 0.24 * sm(0.42, 0.70, d1) * sm(1.5, 2.0, z) * sm(-2.0, -1.4, y) * np.clip(0.6 + 0.8 * n1, 0, 1))[:, None]
        col = col * (0.35 + 0.65 * c)
        # paler in the soft places: flank, belly, behind the elbow, round the muzzle and the eye
        soft = sm(2.35, 1.95, z + 0.10 * n1) * sm(1.2, 0.8, y) * sm(-1.3, -1.0, y)
        soft = np.maximum(soft, 0.8 * sm(0.30, 0.0, np.hypot((y - 0.72) / 0.8, (z - 2.3) / 1.2) - 0.1 + 0.1 * n1))
        soft = np.maximum(soft, 0.9 * sm(-3.02, -3.14, y + 0.05 * n1) * sm(3.60, 3.45, z))
        col = lay(col, C["pale"] * (0.4 + 0.6 * c), soft * 0.40)
        # dark points: the legs from knee and hock, the muzzle, the ears' rims
        edge = 0.16 * n1 + 0.10 * n2 + 0.05 * long
        pts = np.where(y < 0, sm(1.50, 1.12, z + edge), sm(1.68, 1.28, z + edge))
        dark = C["points"] * (0.75 + 0.35 * hair + 0.18 * long)[:, None]
        col = lay(col, dark, pts * 0.94)
        muz = sm(1.05, 0.62, np.linalg.norm((q_(p) - (0, -3.42, 3.29)) / (0.28, 0.25, 0.28), axis=1) + 0.10 * n1)
        col = lay(col, C["muzzle"] * (0.85 + 0.25 * n2 + 0.2 * (hair - 1))[:, None], muz * 0.90)
        ear = (z > 4.50) * (ax > 0.06) * (y < -2.3) * (1 - mane)
        t = np.clip((z - 4.5) / 0.4, 0, 1)
        col = lay(col, C["points"][None], ear * sm(0.70, 1.0, t + 0.1 * n2) * 0.8)
        col = lay(col, col * 0.45, ear * sm(-0.15, -0.6, N[:, 1]) * 0.75)
        # hair
        glow = np.clip(0.30 + 0.55 * long + 0.25 * N[:, 2] + 0.15 * n1, 0, 1)
        lock = C["mane"] + (C["shine"] - C["mane"]) * glow[:, None]
        col = lay(col, lock, locks)
        col = lay(col, lock * 0.95, feather * 0.85)
        hf = rgb("#4A4037") * (1 + 0.14 * S.noise(p * (0.3, 0.3, 3), 0.12, 46, 2) + 0.10 * np.sin(z * 90))[:, None]
        col = lay(col, hf, hoof)
        # nostrils and the line of the mouth
        deep = F.nostril.sample(p)
        col = lay(col, col * 0.62, sm(0.035, 0.010, deep) * (y < -3.2))
        col = lay(col, rgb("#120C0A")[None], sm(0.012, -0.004, deep) * (y < -3.2))
        _, off = S.along(q_(p), MOUTH)
        col = lay(col, rgb("#17100D")[None], sm(0.016, 0.004, off) * 0.70)
        a = 0.30 + 0.70 * ao
        col = col * a[:, None] ** np.array((0.85, 1.0, 1.15)) * 0.95
        rim = rgb("#1A110D")
        col, _ = S.eye(col, p, EYE, OUT, NOSE, (0.086, 0.042, 0.034), rgb("#2B1A0D"), rgb("#4A3626"), (0.040, 0.022), rim, 0.5, duct=0.5)
        return col, relief
    return paint


def fix(W, co, names):
    """The neck bends evenly, the head goes with its bone, each ear and the tail with their own rows of bones."""
    ax, y, z = q_(co).T
    neck = [(0, -1.02, 2.74), (0, -1.45, 2.95), (0, -1.70, 3.30), (0, -1.95, 3.60), (0, -2.33, 3.95), (0, -2.60, 4.15)]
    W = S.chain(W, co, names, sm(-1.05, -1.75, y - 0.55 * (z - 3.2)) * sm(2.4, 2.8, z), ["Torso2", "Torso3", "Neck1", "Neck2", "Neck3", "Head"], neck)
    H = np.zeros_like(W)
    H[:, names.index("Head")] = 1
    w = sm(-2.36, -2.62, y - 0.25 * (z - 4.1))[:, None]
    W = W * (1 - w) + H * w
    for s, n in ((1, "L"), (-1, "R")):
        e = (z > 4.42) * (ax > 0.07) * (y < -2.36) * (co[:, 0] * s > 0) * sm(4.45, 4.62, z)
        W = S.chain(W, co, names, e, ["Head", "Ear1." + n, "Ear2." + n, "Ear3." + n], [(0.15 * s, -2.47, 4.40), (0.17 * s, -2.50, 4.55), (0.18 * s, -2.54, 4.70), (0.18 * s, -2.58, 4.84)])
    tails = [k for k, n in enumerate(names) if n.startswith("Tail")]
    back = names.index("Back")
    W[:, back] += W[:, tails].sum(1)
    W[:, tails] = 0
    _, off = S.along(co, TAIL)
    on = sm(0.36, 0.27, off * np.interp(z, [0.7, 1.5, 2.4, 3.0, 3.3], [1, 1, 1, 1.35, 1.9])) * sm(1.80, 1.98, y)
    return S.chain(W, co, names, on, ["Back", "Tail2", "Tail3", "Tail4", "Tail5", "Tail6", "Tail7"],
                   [(0, 1.72, 3.38), (0, 1.90, 3.28), (0, 2.05, 2.92), (0, 2.12, 2.56), (0, 2.12, 2.2), (0, 2.12, 1.8), (0, 2.14, 1.3)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coat", default="bay", choices=sorted(COATS))
    ap.add_argument("--out")
    ap.add_argument("--work")
    ap.add_argument("--h", type=float, default=0.021)
    ap.add_argument("--tris", type=int, default=7800)
    ap.add_argument("--px", type=int, default=1024, help="picture size; 512 for a quick look")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    out = a.out or os.path.join(HERE, "staged", "animal-horse%s.glb" % ("" if a.coat == "bay" else "-" + a.coat))
    F = shape(a.h)
    arm, src = S.load_pack(os.path.join(ROOT, "assets/models/quaternius-animals/glTF/Horse.gltf"), "Horse", MOVES)
    S.build("horse", F, arm, src, out, target=a.tris, keep=keep, group=group, scale={0: 1.0, 1: 2.1, 2: 1.2}, paint=painter(a.coat), fix=fix, work=a.work,
            reach=0.9, size=a.px, nsize=a.px)


if __name__ == "__main__":
    main()
