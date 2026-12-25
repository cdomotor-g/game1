"""The cow, after docs/art/sheets/animal-cow.png and .md: a russet milk cow with a cream face and legs, upturned horns and an udder.

    <python with bpy> tools/blender/bpy_run.py tools/blender/monsters/build_cow.py -- [--out FILE] [--work DIR]

The skeleton and every move are the pack cow's (Quaternius, CC0); its body is only read for the weights and is not in the result.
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
EYE = np.array((0.455, -4.06, 3.98))
EB = np.array((0.02, 0, 0))                  # the ball sits this far in from the lids
ER = np.array((0.10, 0.115, 0.10))
K = 0.90


def shape(h):
    lo, hi = (-1.62, -5.35, -0.15), (1.62, 3.45, 5.35)
    F = S.Field(lo, hi, h)
    # ---- barrel, from the rump to the chest
    F.loft([(0, 2.2, 3.55), (0, 1.75, 3.35), (0, 1.1, 3.16), (0, 0.2, 3.02), (0, -0.8, 3.02), (0, -1.65, 3.08), (0, -2.15, 3.02)],
           [(0.70, 0.86, 0.80), (0.88, 1.08, 1.02), (0.99, 1.23, 1.13), (1.24, 1.30, 1.46), (1.20, 1.29, 1.46), (0.92, 1.32, 1.36), (0.68, 1.05, 1.15)],
           0.1, power=2.3, samples=64)
    F.loft([(0, -1.5, 3.42), (0, -2.3, 3.50), (0, -3.0, 3.66), (0, -3.55, 3.82)],
           [(0.66, 1.0, 1.1), (0.52, 0.86, 0.98), (0.43, 0.68, 0.72), (0.38, 0.52, 0.52)], 0.4)
    F.loft([(0, -3.62, 3.25), (0, -3.2, 2.80), (0, -2.85, 2.30), (0, -2.55, 1.86), (0, -2.05, 1.66)],
           [(0.075, 0.20), (0.085, 0.24), (0.10, 0.26), (0.15, 0.24), (0.2, 0.2)], 0.24)                          # dewlap and brisket
    F.ball((0.76, -1.80, 3.30), (0.32, 0.46, 0.95), 0.2, mirror=True)                                             # shoulder
    F.ball((0.0, -1.55, 4.28), (0.22, 0.6, 0.14), 0.25)                                                           # withers
    F.ball((0.70, 1.20, 4.16), (0.22, 0.40, 0.17), 0.24, mirror=True)                                             # hip bones
    F.ball((0.33, 2.62, 4.02), (0.13, 0.20, 0.13), 0.2, mirror=True)                                              # pin bones
    F.ball((0, 1.9, 4.30), (0.16, 0.8, 0.13), 0.25)
    F.ball((1.24, 0.84, 3.82), (0.36, 0.30, 0.34), 0.26, mode="carve", mirror=True)                               # the hollow of the flank
    F.ball((0.98, 1.74, 3.95), (0.28, 0.42, 0.18), 0.22, mode="carve", mirror=True)
    # ---- legs
    F.loft([(0.62, -1.68, 2.9), (0.66, -1.86, 2.2), (0.63, -1.98, 1.62), (0.62, -2.0, 1.2), (0.62, -1.95, 0.92), (0.62, -1.92, 0.62), (0.62, -1.90, 0.42), (0.62, -1.97, 0.27)],
           [(0.36, 0.62), (0.31, 0.44), (0.215, 0.27), (0.185, 0.215), (0.13, 0.15), (0.12, 0.145), (0.155, 0.18), (0.15, 0.165)], 0.16, mirror=True, samples=64)
    F.ball((0.62, -2.10, 1.17), (0.13, 0.09, 0.17), 0.08, mirror=True)
    F.loft([(0.60, 1.75, 3.4), (0.68, 2.05, 2.75), (0.66, 2.28, 2.1), (0.61, 2.50, 1.55), (0.60, 2.52, 1.28), (0.60, 2.45, 0.9), (0.60, 2.34, 0.6), (0.60, 2.29, 0.42), (0.60, 2.22, 0.27)],
           [(0.42, 0.90), (0.40, 0.74), (0.28, 0.46), (0.165, 0.27), (0.15, 0.225), (0.115, 0.155), (0.115, 0.15), (0.15, 0.18), (0.145, 0.165)], 0.16, mirror=True, samples=72)
    F.ball((0.60, 2.74, 1.48), (0.065, 0.08, 0.17), 0.09, mirror=True)
    for x, y in ((0.62, -1.97), (0.60, 2.22)):
        for s in (-1, 1):
            F.loft([(x + s * 0.082, y - 0.01, 0.30), (x + s * 0.095, y - 0.09, 0.17), (x + s * 0.105, y - 0.14, 0.0)],
                   [(0.078, 0.145), (0.088, 0.185), (0.096, 0.235)], 0.014, power=2.5, mirror=True)
            F.ball((x + s * 0.075, y + 0.21, 0.44), (0.045, 0.045, 0.06), 0.03, mirror=True)
    # ---- udder
    F.ball((0, 1.30, 1.92), (0.40, 0.52, 0.46), 0.10)
    F.ball((0.17, 1.32, 1.72), (0.22, 0.42, 0.26), 0.08, mirror=True)
    for y in (1.10, 1.50):
        F.loft([(0.18, y, 1.55), (0.195, y - 0.01, 1.38), (0.20, y - 0.01, 1.27)], [0.085, 0.056, 0.045], 0.05, mirror=True)
    # ---- tail
    F.loft([(0, 2.35, 4.32), (0, 2.80, 4.24), (0, 3.06, 3.90), (0, 3.12, 3.45), (0, 3.09, 2.5), (0, 3.06, 1.95)],
           [(0.15, 0.13), (0.125, 0.11), (0.095, 0.085), (0.075, 0.07), (0.062, 0.06), (0.06, 0.06)], 0.035, samples=64)
    F.loft([(0, 3.06, 2.1), (0, 3.06, 1.72), (0, 3.05, 1.35), (0, 3.03, 0.98)], [(0.06, 0.06), (0.125, 0.11), (0.115, 0.10), (0.03, 0.03)], 0.03)
    # ---- head
    F.loft([(0, -3.70, 3.88), (0, -4.05, 3.80), (0, -4.42, 3.56), (0, -4.72, 3.34), (0, -4.86, 3.24)],
           [(0.40, 0.50, 0.56), (0.43, 0.46, 0.55), (0.315, 0.35, 0.36), (0.31, 0.25, 0.28), (0.30, 0.22, 0.25)], 0.06, power=2.35)
    F.ball((0.30, -3.88, 3.52), (0.15, 0.32, 0.30), 0.16, mirror=True)                                            # jaw
    F.loft([(0.40, -4.05, 3.78), (0.32, -4.32, 3.56), (0.25, -4.55, 3.40)], [0.05, 0.06, 0.03], 0.10, mirror=True)       # cheekbone
    F.ball((0.33, -4.03, 4.10), (0.13, 0.20, 0.06), 0.10, mirror=True)                                            # brows
    F.ball((0, -4.94, 3.31), (0.31, 0.17, 0.20), 0.08)                                                            # muzzle
    F.ball((0.17, -4.98, 3.30), (0.17, 0.14, 0.18), 0.06, mirror=True)
    F.ball((0, -4.80, 3.02), (0.25, 0.24, 0.10), 0.05)                                                            # chin
    F.loft([(0.11, -5.16, 3.30), (0.18, -5.12, 3.37), (0.265, -5.02, 3.39)], [0.035, 0.066, 0.035], 0.035, mode="carve", mirror=True)
    F.loft([(0, -5.14, 3.095), (0.18, -5.08, 3.095), (0.32, -4.90, 3.11), (0.35, -4.62, 3.16)], [0.035, 0.035, 0.035, 0.02], 0.035, mode="carve", mirror=True)
    F.ball(EYE + (0.03, -0.005, 0), (0.115, 0.135, 0.105), 0.045, mode="carve", mirror=True)
    F.ball(EYE - EB, ER, 0.012, mirror=True)
    F.loft([EYE + (0.02, 0.15, -0.02), EYE + (0.05, 0.0, 0.098), EYE + (-0.02, -0.15, 0.0)], [0.02, 0.032, 0.018], 0.035, mirror=True)
    F.loft([EYE + (0.02, 0.15, -0.02), EYE + (0.04, 0.0, -0.098), EYE + (-0.02, -0.15, 0.0)], [0.018, 0.026, 0.018], 0.035, mirror=True)
    # ears, wide and held out under the horns
    E0, E1 = np.array((0.36, -3.66, 4.10)), np.array((1.17, -3.62, 4.02))
    F.loft([E0, E0 * 0.72 + E1 * 0.28, E0 * 0.4 + E1 * 0.6 + (0, 0, 0.01), E1],
           [(0.10, 0.08), (0.17, 0.075), (0.215, 0.06), (0.07, 0.035)], 0.06, side=(0, 0.35, 0.93), mirror=True)
    F.loft([E0 * 0.72 + E1 * 0.28 + (0, -0.10, 0), E0 * 0.45 + E1 * 0.55 + (0, -0.10, 0.01), E0 * 0.14 + E1 * 0.86 + (0, -0.075, 0.0)],
           [(0.09, 0.06), (0.14, 0.06), (0.04, 0.035)], 0.03, side=(0, 0.35, 0.93), mode="carve", mirror=True)
    # forelock
    F.ball((0, -3.86, 4.36), (0.27, 0.30, 0.17), 0.12)
    H = S.Field(lo, hi, h)
    H.loft([(0.24, -3.72, 4.32), (0.62, -3.76, 4.40), (0.98, -3.84, 4.60), (1.14, -3.88, 4.90), (1.16, -3.84, 5.17)],
           [0.135, 0.125, 0.10, 0.065, 0.022], 0.02, mirror=True, samples=60)
    # ---- the skin's own detail: ribs, neck folds, strands of the tuft, brush and forelock, a little unevenness
    p = np.stack(np.meshgrid(*F.points(), indexing="ij"), -1).reshape(-1, 3)
    d = F.d.reshape(-1)
    near = np.abs(d) < 0.3
    p = p[near]
    ax = np.abs(p[:, 0])
    x, y, z = p.T
    lump = 0.035 * S.noise(p, 0.8, 4, 2)
    rib = sm(-0.9, -0.4, y) * sm(1.0, 0.6, y) * sm(2.2, 2.7, z) * sm(4.05, 3.6, z) * sm(0.6, 0.95, ax)
    lump += rib * 0.022 * np.sin((y + 0.22 * z) * 2 * np.pi / 0.34)
    fold = sm(-3.55, -3.3, y) * sm(-2.1, -2.5, y) * sm(4.3, 3.9, z) * sm(1.9, 2.4, z)
    lump += fold * 0.030 * np.sin((y + 0.30 * np.sin(z * 1.7) + 0.05 * S.noise(p, 0.5, 8, 1)) * 2 * np.pi / 0.27)
    ang = np.arctan2(p[:, 0], y - 3.06)
    brush = sm(1.95, 1.75, z) * sm(2.75, 2.85, y) * sm(0.35, 0.25, ax)
    lump += brush * 0.030 * np.sin(ang * 7 + z * 3 + 2 * S.noise(p, 0.3, 11, 1))
    lock = sm(1.25, 0.95, np.linalg.norm((p - (0, -3.92, 4.36)) / (0.30, 0.34, 0.24), axis=1))
    lump += lock * (0.055 * S.noise(p * (1, 0.5, 0.6), 0.13, 12, 1) + 0.03)
    lump *= sm(0.16, 0.30, np.linalg.norm(np.stack([ax, y, z], 1) - EYE, axis=1))
    d[near] -= lump.astype(np.float32)
    F.d = d.reshape(F.d.shape)
    F.skin = F.d.copy()
    F.d = S.smin(F.d, H.d, 0.03)
    F.horn = H
    F.d = np.maximum(F.d, -F.points()[2][None, None, :])
    return F


def on_tail(p):
    """1 on the tail, 0 on the rump behind it."""
    z = p[:, 2]
    cy = np.interp(z, [0.98, 1.95, 2.5, 3.45, 3.90, 4.24], [3.03, 3.06, 3.09, 3.12, 3.06, 2.80])
    wide = np.interp(z, [1.7, 2.1, 3.2, 3.90, 4.24], [0.16, 0.09, 0.09, 0.11, 0.14])
    return sm(1.75, 1.25, np.hypot(p[:, 0], p[:, 1] - cy) / wide)


def keep(co):
    ax, y, z = np.abs(co[:, 0]), co[:, 1], co[:, 2]
    k = np.full(len(co), 0.34)
    k = np.maximum(k, 0.74 * sm(1.75, 1.5, z))
    k = np.maximum(k, 0.80 * sm(-3.55, -3.8, y))
    k = np.maximum(k, 0.86 * sm(-4.5, -4.7, y))
    k = np.maximum(k, 0.66 * sm(2.9, 2.96, y))
    k = np.maximum(k, 0.60 * sm(0.5, 0.42, ax) * sm(1.75, 1.6, z) * (np.abs(y - 1.3) < 0.7))
    d = np.linalg.norm(co * (np.sign(co[:, :1]) * (1, 0, 0) + (0, 1, 1)) - EYE, axis=1)
    return np.maximum(k, 1.0 * (d < 0.18))


def group(c):
    g = np.zeros(len(c), int)
    g[(c[:, 1] < -3.62) | ((np.abs(c[:, 0]) > 0.5) & (c[:, 1] < -3.3) & (c[:, 2] > 3.75))] = 1
    g[c[:, 2] < 1.5] = 2
    return g


COAT, LIT, DEEP = rgb("#90603F"), rgb("#B4825C"), rgb("#694430")
CREAM = rgb("#E6D8C2")


def paint(P, N, F, ao):
    p = P.astype(np.float64)
    ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    horn = np.maximum(sm(0.03, 0.0, F.horn.sample(p)) * sm(0.36, 0.44, ax), sm(0.5, 0.6, ax) * sm(4.38, 4.46, z) * (y < -3.3))
    tuft = sm(1.15, 0.95, np.linalg.norm((p - (0, -3.92, 4.38)) / (0.32, 0.36, 0.26), axis=1) + 0.12 * S.noise(p, 0.12, 13, 1))
    brush = sm(1.98, 1.72, z + 0.12 * S.noise(p * (1, 1, 0.3), 0.08, 14, 1)) * sm(2.72, 2.86, y) * sm(0.35, 0.25, ax)
    c = S.tri(S.shrink(S.swatch("coat"), 2), p, N, 2.6, turn=0.18)
    hair = c.mean(1)
    hoof = sm(0.33, 0.29, z + 0.02 * S.noise(p, 0.12, 15, 1))
    udder = sm(1.12, 0.98, np.linalg.norm((p - (0, 1.30, 1.80)) / (0.44, 0.58, 0.60), axis=1)) * sm(2.35, 2.05, z)
    muz = sm(1.08, 0.92, np.linalg.norm((np.stack([ax, y, z], 1) - (0, -5.03, 3.29)) / (0.37, 0.27, 0.235), axis=1) + 0.06 * S.noise(p, 0.15, 18, 2)) * sm(3.04, 3.09, z)
    furry = (1 - horn) * (1 - hoof) * (1 - udder) * (1 - muz)
    strands = S.noise(p * (1, 1, 0.12), 0.035, 16, 2)
    relief = furry * 0.030 * hair + (brush + tuft) * 0.02 * strands + muz * 0.02 * S.cells(p, 0.05, 17)[0] + horn * sm(0.8, 0.5, ax) * 0.01 * np.sin(ax * 70)
    if ao is None:
        return None, relief
    n1, n2 = S.noise(p, 0.55, 41, 3), S.noise(p, 0.16, 42, 2)
    # ---- russet, lighter on the top and the round of the flanks
    lit = np.clip(0.45 + 0.35 * N[:, 2] + 0.40 * S.noise(p, 1.1, 43, 3) + 0.9 * (hair - 1), 0, 1)
    r = np.where((lit < 0.5)[:, None], DEEP + (COAT - DEEP) * (lit * 2)[:, None], COAT + (LIT - COAT) * (lit * 2 - 1)[:, None])
    r = r * (0.35 + 0.65 * c)
    # ---- cream: the face, throat, chest, belly, inside the hind legs, and every leg from the knee or hock down
    edge = 0.10 * n1 + 0.07 * n2 + 0.05 * (hair - 1)
    m = sm(-3.80, -3.90, y - 0.16 * (z - 3.7) - 0.10 * (ax > 9) + edge)                                        # face
    m = np.maximum(m, sm(0.06, -0.06, (z - 3.28) + 0.9 * (y + 3.35) * (y > -3.35) + edge) * sm(-2.3, -2.6, y))       # throat
    m = np.maximum(m, sm(0.10, -0.10, z - (2.42 - 0.35 * np.clip(ax - 0.3, 0, 1)) + 1.3 * edge) * sm(-1.6, -2.15, y + 0.3 * n1))    # chest
    m = np.maximum(m, sm(0.10, -0.10, z - 2.02 + 1.4 * edge) * sm(-2.2, -1.4, y) * sm(2.0, 1.4, y))             # belly
    m = np.maximum(m, sm(0.10, -0.10, z - 1.42 + 1.3 * edge) * sm(1.5, 1.7, y))                                 # hind legs
    m = np.maximum(m, sm(0.12, -0.12, ax - 0.40 - 0.24 * sm(2.9, 1.7, z) + 0.9 * edge) * sm(1.3, 1.6, y) * sm(3.95, 3.5, z) * (1 - on_tail(p)))  # between them
    m = m * (1 - sm(-1.3, -1.5, y) * sm(-2.6, -2.4, y) * sm(1.12, 1.24, z + 1.2 * edge) * sm(0.32, 0.42, ax) * sm(2.7, 2.4, z))
    m = np.maximum(m, sm(1.24, 1.12, z + 1.2 * edge) * (y < -1))                                                # front legs
    w = CREAM * (0.35 + 0.65 * (0.45 + 0.55 * c / 1.0))
    w = w * (1 + 0.05 * n1 + 0.04 * n2)[:, None]
    w = lay(w, w * (0.90, 0.82, 0.70), sm(0.0, 0.9, n1) * 0.6 * sm(2.4, 0.8, z))
    col = lay(r, w, m)
    # ears are russet, paler inside; the brown runs round behind them
    ear = sm(0.50, 0.58, ax) * sm(3.7, 3.8, z) * sm(-3.3, -3.4, y) * sm(-3.92, -3.84, y) * (1 - horn)
    col = lay(col, r * 0.92, ear)
    col = lay(col, rgb("#C79A78") * (0.5 + 0.5 * hair)[:, None], ear * sm(-0.35, -0.8, N[:, 1]) * 0.7)
    # tail: a brown rope with a dark brush
    rope = on_tail(p) * sm(1.7, 1.9, z)
    col = lay(col, r * 0.95, rope)
    col = lay(col, rgb("#3A2C22") * (1 + 0.45 * strands)[:, None], brush)
    col = lay(col, rgb("#CDB48C") * (1 + 0.30 * strands)[:, None], tuft * 0.95)
    # udder and teats, muzzle, hooves, horns
    col = lay(col, rgb("#D9A48E") * (1 + 0.06 * n2)[:, None], udder)
    col = lay(col, rgb("#C98A78")[None], udder * sm(1.5, 1.35, z))
    pink = rgb("#A5857B") * (1 + 0.10 * n2 + 0.12 * (S.cells(p, 0.05, 17)[0] - 0.5))[:, None]
    pink = lay(pink, rgb("#8A6A64")[None], sm(0.05, 0.6, S.noise(p, 0.2, 45, 2)) * 0.5)
    col = lay(col, pink, muz)
    q3 = np.stack([ax, y, z], 1)
    nost = np.linalg.norm((q3 - (0.185, -5.10, 3.355)) / (0.085, 0.13, 0.05), axis=1)
    col = lay(col, rgb("#2A1917")[None], sm(1.15, 0.7, nost))
    mouth = sm(0.034, 0.012, np.abs(z - 3.095 - 0.06 * np.clip((ax - 0.2) / 0.15, 0, 1))) * sm(-4.6, -4.72, y)
    col = lay(col, rgb("#3A2521")[None], 0.8 * mouth)
    col = lay(col, rgb("#3B332C") * (1 + 0.16 * S.noise(p * (0.25, 0.25, 3), 0.2, 46, 2))[:, None], hoof)
    t = np.clip((ax - 0.3) / 0.9 + np.clip(z - 4.6, 0, 1) * 0.6, 0, 1.4)
    h = np.where((t < 0.75)[:, None], rgb("#DDD0B8")[None], rgb("#DDD0B8") + (rgb("#3A322B") - rgb("#DDD0B8")) * sm(0.75, 1.2, t)[:, None])
    h = h * (1 + 0.07 * np.sin(ax * 70) * sm(0.8, 0.5, ax) + 0.07 * S.noise(p, 0.1, 47, 2))[:, None]
    col = lay(col, h, horn)
    # ---- eyes
    q = q3 - EYE
    d = np.linalg.norm(q, axis=1)
    col = lay(col, col * (0.50, 0.42, 0.38), sm(0.19, 0.12, d))
    ball = (np.abs(np.linalg.norm((q + EB) / ER, axis=1) - 1) < 0.10) & (d < 0.125)
    e = np.hypot(q[:, 1], q[:, 2])
    iris = lay(np.repeat(rgb("#2E1D14")[None], len(p), 0), rgb("#100A08")[None], np.maximum(sm(0.05, 0.035, e), sm(0.085, 0.095, e)))
    iris = lay(iris, np.array((0.92, 0.92, 0.9))[None], sm(0.022, 0.011, np.hypot(q[:, 1] + 0.032, q[:, 2] - 0.036)))
    a = 0.34 + 0.66 * ao
    col = col * a[:, None] ** np.array((0.85, 1.0, 1.15)) * K
    col[ball] = iris[ball]
    return col, relief


def fix(W, co, names):
    """The head with its horns, ears and tuft goes with the head bone, the hanging tail with the tail bones, the udder with the belly."""
    i = {n: k for k, n in enumerate(names)}
    ax, y, z = np.abs(co[:, 0]), co[:, 1], co[:, 2]

    def give(W, w, row):
        return W * (1 - w[:, None]) + row * w[:, None]
    head = sm(-3.42, -3.95, y - 0.30 * (z - 3.8))
    head = np.maximum(head, sm(0.42, 0.55, ax) * sm(3.7, 3.85, z) * sm(-3.2, -3.35, y))
    H = np.zeros_like(W)
    H[:, i["Head"]] = 1
    W = give(W, head, H)
    ends = [("Tail2", 3.96), ("Tail3", 3.56), ("Tail4", 3.25), ("Tail5", 2.9), ("Tail6", 2.41), ("Tail7", 1.93)]
    mid = np.array([4.05, 3.76, 3.4, 3.07, 2.65, 2.17])
    T = np.zeros_like(W)
    for k, (n, _) in enumerate(ends):
        lo = mid[k + 1] if k + 1 < len(mid) else -9
        up = mid[k - 1] if k else 99
        T[:, i[n]] = np.where(z >= mid[k], np.clip((up - z) / (up - mid[k]), 0, 1), np.clip((z - lo) / (mid[k] - lo), 0, 1) if lo > -9 else 1)
    T /= T.sum(1, keepdims=True)
    B = W.copy()                                                    # the rump stays on the hips when the tail lifts
    tails = [k for k, n in enumerate(names) if n.startswith("Tail")]
    B[:, i["Back"]] += B[:, tails].sum(1)
    B[:, tails] = 0
    W = give(B, on_tail(co) * sm(4.25, 4.0, z), T)
    U = np.zeros_like(W)
    U[:, i["Torso"]] = 1
    return give(W, sm(1.0, 0.85, np.linalg.norm((co - (0, 1.30, 1.75)) / (0.50, 0.66, 0.62), axis=1)) * sm(2.35, 2.05, z), U)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "staged", "animal-cow.glb"))
    ap.add_argument("--work")
    ap.add_argument("--h", type=float, default=0.030)
    ap.add_argument("--tris", type=int, default=7700)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    F = shape(a.h)
    arm, src = S.load_pack(os.path.join(ROOT, "assets/models/quaternius-animals/glTF/Cow.gltf"), "Cow", MOVES)
    S.build("cow", F, arm, src, a.out, target=a.tris, keep=keep, group=group, scale={0: 1.0, 1: 2.0, 2: 1.2}, paint=paint, fix=fix, work=a.work,
            reach=1.3)


if __name__ == "__main__":
    main()
