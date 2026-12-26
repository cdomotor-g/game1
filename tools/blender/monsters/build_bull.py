"""The bull, after docs/art/sheets/animal-bull.png and .md: the cow's mate, heavy in front, with a high crest, a broad cream face and a mat of curls.

    <python with bpy> tools/blender/bpy_run.py tools/blender/monsters/build_bull.py -- [--out FILE] [--work DIR]

The skeleton and every move are the pack bull's (Quaternius, CC0); its body is only read for the weights and is not in the result.
Sculpted with sculpt.py. Units are the skeleton's: 0.26 m each. Faces -Y, stands on Z = 0.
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
EYE = np.array((0.54, -4.10, 3.90))            # its place on the skin is found once the skull is made
NOSTRIL = np.array((0.24, -5.0, 3.28))         # so is this
OUT, NOSE = (0.88, -0.48, 0.10), (0, -0.86, -0.50)
SACK = np.array((0, 1.74, 2.02))
K = 0.90


def head_space(p):
    """The head is sculpted and painted at one size and stands a little bigger on him: from a place on the animal to the place on that head."""
    c, s = np.array((0, -3.70, 3.95)), np.array((1.10, 1.02, 1.13))
    return p + ((p - c) / s + c - p) * sm(-3.15, -3.75, p[:, 1])[:, None]


def shape(h):
    lo, hi = (-1.68, -5.35, -0.15), (1.68, 3.45, 5.35)
    F = S.Field(lo, hi, h)
    # ---- barrel, from the rump to the chest: deep in front, tucked up behind
    F.loft([(0, 2.2, 3.50), (0, 1.75, 3.36), (0, 1.1, 3.22), (0, 0.2, 3.10), (0, -0.8, 3.05), (0, -1.6, 3.08), (0, -2.2, 3.05)],
           [(0.76, 0.90, 0.80), (0.96, 1.07, 0.98), (1.04, 1.22, 1.03), (1.14, 1.32, 1.18), (1.24, 1.40, 1.40), (1.16, 1.46, 1.46), (0.92, 1.30, 1.36)],
           0.1, power=2.35, samples=64)
    F.loft([(0, -1.4, 3.50), (0, -2.1, 3.60), (0, -2.75, 3.70), (0, -3.30, 3.80), (0, -3.72, 3.88)],
           [(0.98, 1.12, 1.2), (0.84, 1.17, 1.12), (0.71, 1.13, 0.98), (0.59, 0.80, 0.80), (0.49, 0.50, 0.60)], 0.35)                 # neck
    F.loft([(0, -1.2, 4.34), (0, -1.9, 4.53), (0, -2.45, 4.62), (0, -3.05, 4.41), (0, -3.5, 4.10)],
           [(0.34, 0.14), (0.46, 0.20), (0.50, 0.22), (0.46, 0.20), (0.32, 0.12)], 0.40)                                             # its crest
    F.loft([(0, -3.70, 3.10), (0, -3.36, 2.60), (0, -3.06, 2.08), (0, -2.76, 1.66), (0, -2.15, 1.50)],
           [(0.085, 0.22), (0.10, 0.27), (0.13, 0.30), (0.20, 0.27), (0.28, 0.2)], 0.28)                                              # dewlap and brisket
    F.ball((0.86, -1.80, 3.30), (0.42, 0.52, 1.02), 0.22, mirror=True)                                            # shoulder
    F.ball((0.92, -1.42, 2.62), (0.34, 0.42, 0.50), 0.20, mirror=True)                                            # upper arm
    F.ball((0.52, -2.42, 2.36), (0.36, 0.30, 0.44), 0.25, mirror=True)                                            # breast
    F.ball((0.80, 1.85, 3.12), (0.43, 0.70, 0.86), 0.22, mirror=True)                                             # thigh
    F.ball((0.38, 2.28, 3.30), (0.36, 0.44, 0.74), 0.22, mirror=True)                                             # rump
    F.ball((0.42, 1.05, 4.20), (0.36, 0.9, 0.20), 0.3, mirror=True)                                               # the broad loin
    F.ball((0, 1.9, 4.28), (0.20, 0.8, 0.13), 0.25)
    F.loft([(1.22, 0.82, 4.02), (1.27, 0.80, 3.3), (1.20, 1.02, 2.5)], [0.14, 0.17, 0.15], 0.26, mode="carve", mirror=True)                               # the hollow of the flank
    F.loft([(1.30, -0.98, 4.15), (1.40, -0.92, 3.4), (1.36, -0.88, 2.5)], [0.12, 0.14, 0.12], 0.24, mode="carve", mirror=True)                               # behind the shoulder
    # ---- legs, short and strong
    F.loft([(0.68, -1.66, 2.9), (0.70, -1.84, 2.2), (0.65, -1.98, 1.62), (0.63, -2.0, 1.2), (0.62, -1.95, 0.92), (0.62, -1.92, 0.62), (0.62, -1.90, 0.42), (0.62, -1.97, 0.27)],
           [(0.46, 0.70), (0.39, 0.52), (0.275, 0.33), (0.23, 0.26), (0.165, 0.185), (0.15, 0.175), (0.19, 0.21), (0.18, 0.195)], 0.16, mirror=True, samples=64)
    F.ball((0.63, -2.13, 1.18), (0.16, 0.10, 0.19), 0.08, mirror=True)
    F.loft([(0.62, 1.72, 3.4), (0.72, 1.98, 2.75), (0.69, 2.25, 2.1), (0.62, 2.48, 1.55), (0.60, 2.50, 1.28), (0.60, 2.44, 0.9), (0.60, 2.34, 0.6), (0.60, 2.29, 0.42), (0.60, 2.22, 0.27)],
           [(0.46, 0.96), (0.45, 0.84), (0.33, 0.56), (0.20, 0.33), (0.185, 0.265), (0.145, 0.185), (0.145, 0.18), (0.185, 0.21), (0.175, 0.195)], 0.16, mirror=True, samples=72)
    F.ball((0.60, 2.75, 1.50), (0.075, 0.09, 0.18), 0.09, mirror=True)
    for x, y in ((0.62, -1.97), (0.60, 2.22)):
        for s in (-1, 1):
            F.loft([(x + s * 0.098, y - 0.01, 0.30), (x + s * 0.112, y - 0.09, 0.17), (x + s * 0.124, y - 0.14, 0.0)],
                   [(0.092, 0.17), (0.104, 0.21), (0.114, 0.26)], 0.014, power=2.5, mirror=True)
            F.ball((x + s * 0.09, y + 0.24, 0.44), (0.05, 0.05, 0.065), 0.03, mirror=True)
    # ---- sheath and scrotum
    F.loft([(0, 0.95, 2.18), (0, 0.55, 1.93), (0, 0.32, 1.76)], [(0.13, 0.12), (0.115, 0.10), (0.06, 0.055)], 0.13)
    F.loft([(0, 1.72, 2.55), (0, 1.75, 2.22), (0, 1.75, 2.00)], [0.12, 0.15, 0.15], 0.08)
    F.ball((0.095, 1.75, 1.98), (0.135, 0.165, 0.23), 0.05, mirror=True)
    # ---- tail
    F.loft([(0, 2.35, 4.28), (0, 2.76, 4.22), (0, 3.02, 3.92), (0, 3.10, 3.45), (0, 3.08, 2.5), (0, 3.06, 1.95)],
           [(0.18, 0.14), (0.145, 0.12), (0.11, 0.095), (0.085, 0.08), (0.066, 0.064), (0.062, 0.062)], 0.05, samples=64)
    F.loft([(0, 3.06, 2.1), (0, 3.06, 1.72), (0, 3.05, 1.35), (0, 3.03, 0.98)], [(0.06, 0.06), (0.125, 0.11), (0.115, 0.10), (0.03, 0.03)], 0.03)
    A, H = S.Field(lo, hi, h), S.Field(lo, hi, h)
    skull(A)
    H.loft([(0.34, -3.72, 4.22), (0.68, -3.75, 4.23), (0.99, -3.87, 4.26), (1.22, -4.06, 4.38), (1.31, -4.20, 4.57)],
           [0.158, 0.150, 0.118, 0.076, 0.020], 0.02, mirror=True, samples=60)
    # ---- the skin's own detail: soft folds low on the neck, strands of the brush, the close curls, a little unevenness
    p = np.stack(np.meshgrid(*F.points(), indexing="ij"), -1).reshape(-1, 3)
    d = F.d.reshape(-1)
    F.nostril = A.nostril
    near = (np.abs(d) < 0.3) | (p[:, 1] < -3.0)
    p = p[near]
    ax = np.abs(p[:, 0])
    x, y, z = p.T
    q = head_space(p)
    d[near] = S.smin(d[near], (A.sample(q) * 1.08).astype(np.float32), 0.10)
    lump = 0.030 * S.noise(p, 0.9, 4, 2)
    fold = sm(-3.65, -3.35, y) * sm(-2.3, -2.7, y) * sm(3.7, 3.2, z) * sm(1.6, 2.0, z)
    lump += fold * 0.022 * np.sin((y + 0.35 * np.sin(z * 1.5) + 0.07 * S.noise(p, 0.5, 8, 1)) * 2 * np.pi / 0.36)
    ang = np.arctan2(p[:, 0], y - 3.06)
    brush = sm(1.95, 1.75, z) * sm(2.75, 2.85, y) * sm(0.35, 0.25, ax)
    lump += brush * 0.030 * np.sin(ang * 7 + z * 3 + 2 * S.noise(p, 0.3, 11, 1))
    lump *= sm(-4.0, -3.5, y)                                                                                     # the face is modelled as it is
    m = mat(q)
    i = m > 0
    lump[i] += m[i] * (0.026 + 0.034 * (0.5 - S.cells(q[i], 0.12, 5)[0]))
    d[near] -= lump.astype(np.float32)
    F.d = d.reshape(F.d.shape)
    F.skin = F.d.copy()
    P = np.stack(np.meshgrid(*F.points(), indexing="ij"), -1)[:, F.points()[1] < -3.0]
    B = F.d[:, F.points()[1] < -3.0]
    F.d[:, F.points()[1] < -3.0] = S.smin(B, (H.sample(head_space(P.reshape(-1, 3))) * 1.08).reshape(B.shape).astype(np.float32), 0.035)
    F.horn = H
    F.d = np.maximum(F.d, -F.points()[2][None, None, :])
    return F


def mat(p):
    """1 under the mat of curls: over the poll and down the forehead between the horns."""
    ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    e = np.linalg.norm((np.stack([ax, y, z], 1) - (0, -3.93, 4.34)) / (0.41, 0.47, 0.40), axis=1)
    return sm(1.08, 0.80, e + 0.10 * S.noise(p, 0.16, 6, 2)) * sm(-3.50, -3.66, y)


def curls(p, size, seed):
    """Little coils: the way round and out from the nearest scattered point, as a height between -1 and 1."""
    T = np.random.default_rng(seed).random((24, 24, 24, 3))
    q = p / size
    i = np.floor(q).astype(int)
    best, off, turn = np.full(len(p), 9.0), np.zeros((len(p), 3)), np.zeros(len(p))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                j = i + (dx, dy, dz)
                t = T[j[:, 0] % 24, j[:, 1] % 24, j[:, 2] % 24]
                v = q - (j + t)
                r = np.linalg.norm(v, axis=1)
                w = r < best
                best[w], off[w], turn[w] = r[w], v[w], t[w, 0]
    a = np.arctan2(off[:, 0], off[:, 2] - off[:, 1])                       # seen from in front and above
    return np.sin(2 * np.pi * (2.3 * best + turn) + a * np.where(turn > 0.5, 1, -1)), best


def front(F, x, z):
    """Where the front of F is at this x and z."""
    y = np.linspace(-5.3, -4.4, 500)
    return y[np.argmax(F.sample(np.stack([np.full(500, x), y, np.full(500, z)], 1)) < 0)]


def skull(F):
    """The head: short, broad and blocky, wide between the eyes, a square muzzle with open nostrils, the eyes set in under a heavy brow."""
    global EYE, NOSTRIL
    F.loft([(0, -3.68, 3.90), (0, -4.00, 3.83), (0, -4.32, 3.63), (0, -4.58, 3.43), (0, -4.80, 3.29), (0, -4.94, 3.21)],
           [(0.49, 0.48, 0.60), (0.565, 0.48, 0.64), (0.485, 0.42, 0.54), (0.415, 0.32, 0.41), (0.405, 0.255, 0.31), (0.365, 0.19, 0.235)], 0.08, power=2.7)
    F.ball((0.38, -3.92, 3.44), (0.18, 0.36, 0.34), 0.18, mirror=True)                                            # jaw
    F.loft([(0.46, -4.14, 3.68), (0.40, -4.38, 3.52), (0.31, -4.58, 3.40)], [0.03, 0.03, 0.01], 0.20, mirror=True)      # the crest of the cheek
    F.loft([(0.52, -4.44, 3.78), (0.47, -4.66, 3.62)], [0.012, 0.01], 0.20, mode="carve", mirror=True)             # the hollow beside the nose
    EYE = S.on_skin(F, -4.12, 3.90)
    F.ball(EYE + (0.03, -0.02, 0), (0.05, 0.13, 0.08), 0.09, mode="carve", mirror=True)                            # its socket
    EYE = S.on_skin(F, -4.12, 3.90)
    F.ball(EYE - np.array(OUT) * 0.085, 0.105, 0.04, mirror=True)                                                 # the ball under its lids
    F.loft([EYE + (-0.02, 0.26, 0.05), EYE + (0.015, 0.08, 0.135), EYE + (-0.02, -0.08, 0.13), EYE + (-0.13, -0.19, 0.11)], [0.03, 0.055, 0.050, 0.02], 0.12,
           mirror=True)                                                                                           # the brow
    EYE = S.on_skin(F, -4.12, 3.90)
    F.ball((0.20, -4.92, 3.27), (0.22, 0.15, 0.18), 0.08, mirror=True)                                            # the muzzle, square across
    F.ball((0, -4.98, 3.30), (0.24, 0.09, 0.12), 0.05)
    F.loft([(0, -4.84, 3.01), (0, -4.62, 2.99), (0, -4.25, 3.04), (0, -3.95, 3.16)], [(0.24, 0.09), (0.31, 0.125), (0.35, 0.19), (0.38, 0.28)], 0.10)     # chin and lower jaw
    way = [(0.130, 3.245, 0.022), (0.175, 3.305, 0.047), (0.250, 3.335, 0.052), (0.330, 3.305, 0.026)]              # a comma, open to the side
    at = [(x, front(F, x, z), z) for x, z, _ in way]
    F.loft([(x + 0.01, y + 0.035, z + 0.062) for x, y, z in at[1:]], [0.03, 0.04, 0.03], 0.05, mirror=True)       # its raised rim
    N = S.Field([-0.5, -5.3, 3.0], [0.5, -4.6, 3.6], F.h)
    N.loft([(x, y + 0.012, z) for x, y, z in at], [r for *_, r in way], 0.01, mirror=True)
    F.loft([(x, y + 0.012, z) for x, y, z in at], [r for *_, r in way], 0.025, mode="carve", mirror=True)
    F.loft([(x * 0.98, y + 0.075, z) for x, y, z in at[1:3]], [0.040, 0.040], 0.02, mode="carve", mirror=True)
    F.nostril, NOSTRIL = N, np.array(at[2])
    F.loft([(0, front(F, 0, 3.03), 3.035), (0.20, front(F, 0.20, 3.03), 3.03), (0.37, -4.80, 3.02), (0.42, -4.52, 3.03)], [0.012, 0.012, 0.012, 0.006], 0.035, mode="carve", mirror=True)
    # ears, held out under the horns, cupped to the front
    E0, E1 = np.array((0.46, -3.60, 3.95)), np.array((1.17, -3.58, 3.80))
    at = lambda t, x=0, y=0, z=0: E0 + (E1 - E0) * t + np.array((x, y, z))
    F.loft([at(0), at(0.28), at(0.62, 0, 0, 0.01), at(1)], [(0.11, 0.09), (0.175, 0.095), (0.205, 0.08), (0.10, 0.045)], 0.06, side=(0, 0.35, 0.93), mirror=True)
    F.loft([at(0.24, 0, -0.12), at(0.5, 0, -0.12, 0.01), at(0.72, 0, -0.105, 0.01), at(0.90, 0, -0.08)], [(0.07, 0.095), (0.135, 0.11), (0.13, 0.09), (0.03, 0.045)], 0.03,
           side=(0, 0.35, 0.93), mode="carve", mirror=True)


def on_tail(p):
    """1 on the tail, 0 on the rump behind it: near the line down its middle."""
    way = np.array([(2.45, 4.27), (2.76, 4.22), (3.02, 3.92), (3.10, 3.45), (3.08, 2.5), (3.06, 1.95), (3.03, 0.98)])
    wide = np.array([0.15, 0.145, 0.115, 0.09, 0.075, 0.14, 0.22])
    q, best = p[:, 1:], np.full(len(p), 9.0)
    for a, b, u, v in zip(way, way[1:], wide, wide[1:]):
        t = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        best = np.minimum(best, np.hypot(p[:, 0], np.linalg.norm(q - a - t[:, None] * (b - a), axis=1)) / (u + (v - u) * t))
    return sm(1.55, 1.2, best)


def keep(co):
    co = head_space(co)
    ax, y, z = np.abs(co[:, 0]), co[:, 1], co[:, 2]
    q = np.stack([ax, y, z], 1)
    k = np.full(len(co), 0.34)
    k = np.maximum(k, 0.72 * sm(1.75, 1.5, z))
    k = np.maximum(k, 0.78 * sm(-3.55, -3.8, y))
    k = np.maximum(k, 0.92 * sm(0.62, 0.70, ax) * sm(-3.3, -3.4, y) * sm(3.5, 3.6, z))
    k = np.maximum(k, 0.86 * sm(-4.45, -4.65, y))
    k = np.maximum(k, 0.66 * sm(2.9, 2.96, y))
    k = np.maximum(k, 0.72 * (np.linalg.norm((co - SACK) / (0.32, 0.32, 0.5), axis=1) < 1))
    k = np.maximum(k, 1.0 * (np.linalg.norm(q - NOSTRIL, axis=1) < 0.17))
    return np.maximum(k, 1.0 * (np.linalg.norm(q - EYE, axis=1) < 0.18))


def group(c):
    c = head_space(c)
    g = np.zeros(len(c), int)
    g[((c[:, 1] < -3.62) & (c[:, 2] > 2.85)) | ((np.abs(c[:, 0]) > 0.62) & (c[:, 1] < -3.3) & (c[:, 2] > 3.5))] = 1
    g[c[:, 2] < 1.5] = 2
    return g


COAT, LIT, DEEP = rgb("#90603F"), rgb("#B4825C"), rgb("#694430")
DARK = rgb("#5E3826")
CREAM = rgb("#E6D8C2")


def paint(P, N, F, ao):
    p = head_space(P.astype(np.float64))
    ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    horn = sm(0.03, 0.0, F.horn.sample(p)) * sm(0.36, 0.44, ax + 0.03 * S.noise(p, 0.1, 13, 1))
    curl = mat(p) * (1 - horn)
    coil = curls(p + 0.035 * np.stack([S.noise(p, 0.09, 60 + k, 2) for k in range(3)], 1), 0.105, 12)[0] * (0.55 + 0.45 * S.noise(p, 0.12, 64, 2))
    coil = np.clip(coil + 0.5 * S.noise(p, 0.035, 65, 1), -1, 1)
    brush = sm(1.98, 1.72, z + 0.12 * S.noise(p * (1, 1, 0.3), 0.08, 14, 1)) * sm(2.72, 2.86, y) * sm(0.35, 0.25, ax)
    c = S.tri(S.shrink(S.swatch("coat"), 2), p, N, 2.6, turn=0.18)
    fc = S.tri(S.shrink(S.swatch("coat"), 2), p, N, 1.3, turn=0.35)                                                # shorter hair on the face
    c = lay(c, np.clip(1 + 1.7 * (fc - 1), 0.3, 1.8), sm(-3.7, -4.0, y))
    hair = c.mean(1)
    hoof = sm(0.33, 0.29, z + 0.02 * S.noise(p, 0.12, 15, 1))
    sack = sm(1.10, 0.92, np.linalg.norm((p - SACK) / (0.27, 0.27, 0.36), axis=1)) * sm(2.42, 2.22, z)
    n0 = 0.05 * S.noise(p, 0.10, 18, 2)
    muz = sm(1.06, 0.94, np.linalg.norm((np.stack([ax, y, z], 1) - (0, -5.02, 3.27)) / (0.365, 0.21, 0.185), axis=1) + n0) * sm(3.05, 3.08, z)
    furry = (1 - horn) * (1 - hoof) * (1 - sack) * (1 - muz)
    strands = S.noise(p * (1, 1, 0.12), 0.035, 16, 2)
    relief = furry * (1 - curl) * 0.030 * hair + brush * 0.02 * strands + curl * 0.010 * coil + muz * 0.02 * S.cells(p, 0.05, 17)[0]
    relief = relief + horn * sm(0.95, 0.6, ax) * 0.004 * np.sin(ax * 60) + sack * 0.006 * S.noise(p * (1, 1, 2.5), 0.10, 20, 2)
    if ao is None:
        return None, relief
    n1, n2 = S.noise(p, 0.55, 41, 3), S.noise(p, 0.16, 42, 2)
    # ---- russet, lighter on the top and the round of the flanks, darkening over the crest, neck and shoulders
    lit = np.clip(0.45 + 0.35 * N[:, 2] + 0.40 * S.noise(p, 1.1, 43, 3) + 0.9 * (hair - 1), 0, 1)
    r = np.where((lit < 0.5)[:, None], DEEP + (COAT - DEEP) * (lit * 2)[:, None], COAT + (LIT - COAT) * (lit * 2 - 1)[:, None])
    dark = sm(-0.7, -2.1, y + 0.45 * n1 - 0.25 * (z - 3.4)) * sm(1.7, 2.5, z)
    r = lay(r, DARK * (0.80 + 0.45 * lit)[:, None], 0.80 * dark)
    r = r * (0.35 + 0.65 * c)
    # ---- cream: the face, throat, chest, belly, inside the hind legs, and every leg from the knee or hock down
    edge = 0.13 * n1 + 0.09 * n2 + 0.07 * (hair - 1)
    m = sm(-3.76, -3.90, y - 0.16 * (z - 3.7) + 0.7 * edge)                                                           # face
    m = np.maximum(m, sm(0.08, -0.08, (z - 3.22) + 0.9 * (y + 3.40) * (y > -3.40) + 0.5 * ax + edge) * sm(-2.3, -2.6, y))       # throat
    m = np.maximum(m, sm(0.12, -0.12, z - (2.62 - 0.55 * np.clip(ax - 0.25, 0, 1)) + 1.5 * edge) * sm(-1.75, -2.2, y + 0.3 * n1))    # chest
    m = np.maximum(m, sm(0.12, -0.12, z - 2.02 + 1.6 * edge) * sm(-2.2, -1.4, y) * sm(2.0, 1.4, y))             # belly
    m = np.maximum(m, sm(0.18, -0.18, z - 1.45 + 1.8 * edge) * sm(1.5, 1.7, y))                                 # hind legs
    m = np.maximum(m, sm(0.14, -0.14, ax - 0.48 - 0.22 * sm(3.1, 2.0, z) + 0.7 * edge) * sm(1.3, 1.6, y) * sm(3.95, 3.4, z) * (1 - on_tail(p)))  # between them
    m = m * (1 - sm(-1.2, -1.4, y) * sm(-2.62, -2.42, y) * sm(1.10, 1.34, z + 1.7 * edge) * sm(0.36, 0.48, ax) * sm(2.6, 2.3, z))
    m = np.maximum(m, sm(1.34, 1.04, z + 1.7 * edge) * (y < -1) * (z < 1.6))                                    # front legs
    w = CREAM * (0.35 + 0.65 * (0.45 + 0.55 * c / 1.0))
    w = w * (1 + 0.05 * n1 + 0.04 * n2)[:, None]
    w = lay(w, w * (0.90, 0.82, 0.70), sm(0.0, 0.9, n1) * 0.6 * sm(2.4, 0.8, z))
    w = lay(w, w * (0.80, 0.71, 0.60), sm(1.75, 0.5, z) * np.clip(0.36 + 0.40 * n1 + 0.35 * n2, 0, 0.7))
    col = lay(r, w, m)
    # the face: warmer down the cheek and beside the nose, so its bones read
    warm = sm(0.20, 0.42, ax) * sm(3.95, 3.70, z) * sm(3.10, 3.35, z) * sm(-4.0, -4.25, y) * sm(-4.95, -4.65, y)
    col = lay(col, col * (0.84, 0.74, 0.63), m * warm * np.clip(0.75 + 0.5 * n2 + 0.35 * np.sin((z * 0.8 - y * 0.6) * 9), 0, 1) * 0.7)
    # the curls: a little warmer than the face, dark between the coils
    base = rgb("#D8C3A4") * (0.90 + 0.15 * coil)[:, None] * (1 + 0.08 * n2)[:, None]
    base = lay(base, base * (0.80, 0.72, 0.62), sm(0.0, -0.8, coil) * 0.6)
    col = lay(col, base, curl)
    # ears are russet, paler inside
    ear = sm(0.62, 0.70, ax) * sm(3.45, 3.55, z) * sm(-3.28, -3.38, y) * sm(-3.92, -3.84, y) * (1 - horn)
    col = lay(col, r * 0.95, ear)
    col = lay(col, rgb("#C79A78") * (0.5 + 0.5 * hair)[:, None], ear * sm(-0.2, -0.7, N[:, 1]) * 0.6)
    mid = np.abs(z - np.interp(ax, [0.46, 0.90, 1.17], [3.95, 3.868, 3.80])) / np.interp(ax, [0.55, 0.7, 0.98, 1.12], [0.10, 0.15, 0.15, 0.03])
    col = lay(col, col * (0.30, 0.26, 0.24), ear * sm(1.0, 0.35, mid + 0.35 * n2) * sm(-0.1, -0.5, N[:, 1]) * sm(1.12, 0.85, ax) * 0.85)
    # tail: a brown rope with a dark brush
    rope = on_tail(p) * sm(1.7, 1.9, z)
    col = lay(col, r * 0.95, rope)
    col = lay(col, rgb("#3A2C22") * (1 + 0.45 * strands)[:, None], brush)
    # scrotum, muzzle, hooves, horns
    col = lay(col, rgb("#B98974") * (1 + 0.08 * n2)[:, None], sack * 0.9)
    pink = rgb("#A98880") * (1 + 0.10 * n2 + 0.14 * (S.cells(p, 0.05, 17)[0] - 0.5))[:, None]
    pink = lay(pink, rgb("#7F645F")[None], sm(0.05, 0.6, S.noise(p, 0.2, 45, 2)) * 0.5)
    col = lay(col, pink, muz)
    deep = F.nostril.sample(p)
    col = lay(col, rgb("#6E4A45")[None], sm(0.045, 0.012, deep) * 0.6 * (y < -4.6))
    col = lay(col, rgb("#1A0F0E")[None], sm(0.016, -0.006, deep) * (y < -4.6))
    mouth = np.abs(z - 3.03)
    col = lay(col, rgb("#2C1B18")[None], sm(0.026, 0.008, mouth) * sm(-4.50, -4.62, y) * 0.9)
    lip = sm(3.02, 2.99, z) * sm(-4.60, -4.82, y)
    col = lay(col, rgb("#A48C7C") * (0.5 + 0.5 * hair)[:, None], lip * 0.55)
    col = lay(col, rgb("#3B332C") * (1 + 0.16 * S.noise(p * (0.25, 0.25, 3), 0.2, 46, 2))[:, None], hoof)
    t = np.interp(ax, [0.4, 0.99, 1.22, 1.31], [0, 0.55, 0.85, 1.05])
    h = rgb("#CDBD9E") + (rgb("#2E2722") - rgb("#CDBD9E")) * sm(0.50, 0.92, t + 0.05 * n2)[:, None]
    h = h * (1 + 0.10 * S.noise(p * (0.5, 1, 1), 0.07, 47, 3) + 0.025 * np.sin(ax * 50 + 3 * S.noise(p, 0.2, 48, 1)) * sm(0.95, 0.6, ax))[:, None]
    col = lay(col, h, horn)
    # ---- eyes
    a = 0.34 + 0.66 * ao
    col = col * a[:, None] ** np.array((0.85, 1.0, 1.15)) * K
    col, _ = S.eye(col, p, EYE, OUT, NOSE, (0.112, 0.048, 0.042), rgb("#33200F"), rgb("#5E4A3E"), (0.048, 0.032), rgb("#1C120E"), 0.45, duct=0.6)
    return col, relief


def fix(W, co, names):
    """The head with its horns and ears goes with the head bone, the hanging tail with the tail bones, the scrotum with the belly."""
    i = {n: k for k, n in enumerate(names)}
    ax, y, z = np.abs(head_space(co)).T * np.array((1, -1, 1))[:, None]

    def give(W, w, row):
        return W * (1 - w[:, None]) + row * w[:, None]
    top = np.zeros_like(W)                                          # the crest bends evenly along the neck
    ends, at = ["Torso3", "Neck1", "Neck2", "Neck3"], np.array([0.9, 1.8, 2.5, 3.1])
    for k, n in enumerate(ends):
        top[:, i[n]] = np.interp(-co[:, 1], at, np.eye(4)[k])
    W = give(W, sm(3.5, 4.2, co[:, 2]) * sm(-0.7, -1.5, co[:, 1]), top)
    head = sm(-3.05, -3.98, y - 0.22 * (z - 3.8))
    head = np.maximum(head, sm(0.60, 0.72, ax) * sm(3.45, 3.6, z) * sm(-3.2, -3.4, y))
    H = np.zeros_like(W)
    H[:, i["Head"]] = 1
    W = give(W, head, H)
    ends = ["Tail2", "Tail3", "Tail4", "Tail5", "Tail6", "Tail7"]
    mid = np.array([4.05, 3.76, 3.4, 3.07, 2.65, 2.17])
    T = np.zeros_like(W)
    for k, n in enumerate(ends):
        lo = mid[k + 1] if k + 1 < len(mid) else -9
        up = mid[k - 1] if k else 99
        T[:, i[n]] = np.where(z >= mid[k], np.clip((up - z) / (up - mid[k]), 0, 1), np.clip((z - lo) / (mid[k] - lo), 0, 1) if lo > -9 else 1)
    T /= T.sum(1, keepdims=True)
    B = W.copy()                                                    # the rump stays on the hips when the tail lifts
    tails = [k for k, n in enumerate(names) if n.startswith("Tail")]
    B[:, i["Back"]] += B[:, tails].sum(1)
    B[:, tails] = 0
    W = give(B, on_tail(co) * sm(2.60, 2.86, co[:, 1]), T)
    U = np.zeros_like(W)
    U[:, i["Torso"]] = 1
    return give(W, sm(1.05, 0.85, np.linalg.norm((co - SACK) / (0.30, 0.32, 0.55), axis=1)), U)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "staged", "animal-bull.glb"))
    ap.add_argument("--work")
    ap.add_argument("--h", type=float, default=0.028)
    ap.add_argument("--tris", type=int, default=7800)
    ap.add_argument("--px", type=int, default=1024, help="picture size; 512 for a quick look")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    F = shape(a.h)
    arm, src = S.load_pack(os.path.join(ROOT, "assets/models/quaternius-animals/glTF/Bull.gltf"), "Cow", MOVES)      # the pack calls the bull's mesh Cow too
    S.build("bull", F, arm, src, a.out, target=a.tris, keep=keep, group=group, scale={0: 1.0, 1: 2.0, 2: 1.2}, paint=paint, fix=fix, work=a.work,
            reach=1.3, size=a.px, nsize=a.px)


if __name__ == "__main__":
    main()
