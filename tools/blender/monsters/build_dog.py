"""The farm dog, after docs/art/sheets/animal-dog.png and .md: a lean, shaggy shepherd of no fixed breed. Grey-brown as drawn, or red-brown.

    <python with bpy> tools/blender/bpy_run.py tools/blender/monsters/build_dog.py -- [--coat grey|red] [--shaggy] [--out FILE] [--work DIR]

The skeleton and every move are the pack husky's (Quaternius, CC0). Its tail bones curl up; this tail hangs, so it hangs from the first two.
Units are the skeleton's. Faces -Y, stands on Z = 0.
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
EYE = None
OUT, NOSE = (0.42, -0.88, 0.16), (-0.86, -0.42, -0.26)
TAIL = [(0, 0.98, 2.00), (0, 1.14, 1.80), (0, 1.22, 1.48), (0, 1.29, 1.18), (0, 1.42, 0.92), (0, 1.60, 0.74)]
EAR = [(0.200, -1.72, 2.72), (0.262, -1.73, 2.860), (0.335, -1.79, 2.895), (0.392, -1.87, 2.800), (0.415, -1.93, 2.640)]
MOUTH = [(0, -2.37, 2.275), (0.06, -2.345, 2.240), (0.12, -2.25, 2.222), (0.15, -2.13, 2.220), (0.17, -2.03, 2.224)]
COATS = {
    "grey": dict(deep="#574F43", mid="#7F7666", lit="#A39A87", face="#4A4238", cream="#D8CFBD", tip="#2B2620"),
    "red": dict(deep="#654330", mid="#875E45", lit="#AB8465", face="#51382A", cream="#D9CBB2", tip="#3A2318"),
}


def ahead(F, x, z):
    """The point of the skin straight in front of (x, z)."""
    y = np.linspace(-2.6, -1.7, 600)
    d = F.sample(np.stack([np.full(600, x), y, np.full(600, z)], 1))
    return np.array((x, y[np.argmax(d < 0)], z))


def shape(h, pet=False):
    global EYE, MOUTH
    lo, hi = (-0.72, -2.62, -0.08), (0.72, 1.85, 3.10)
    F = S.Field(lo, hi, h)
    F.loft([(0, 0.92, 1.82), (0, 0.72, 1.82), (0, 0.3, 1.79), (0, -0.15, 1.73), (0, -0.6, 1.70), (0, -0.95, 1.74), (0, -1.20, 1.80)],
           [(0.21, 0.29, 0.26), (0.30, 0.41, 0.36), (0.325, 0.44, 0.45), (0.365, 0.49, 0.54), (0.405, 0.55, 0.61), (0.385, 0.53, 0.56), (0.28, 0.40, 0.42)], 0.05, power=2.1, samples=64)
    F.loft([(0, -0.82, 1.92), (0, -1.12, 2.10), (0, -1.40, 2.32), (0, -1.66, 2.51)], [(0.35, 0.40, 0.50), (0.35, 0.40, 0.46), (0.325, 0.36, 0.38), (0.28, 0.27, 0.30)], 0.16, samples=56)      # neck and ruff
    F.ball((0.27, -0.98, 1.72), (0.17, 0.27, 0.44), 0.10, mirror=True)                                             # shoulder
    F.ball((0.13, -1.27, 1.56), (0.15, 0.13, 0.22), 0.10, mirror=True)                                             # breast
    F.ball((0.21, 0.66, 1.66), (0.19, 0.38, 0.46), 0.12, mirror=True)                                              # haunch
    F.loft([(0.42, 0.24, 1.95), (0.42, 0.22, 1.65), (0.36, 0.20, 1.4)], [0.02, 0.035, 0.03], 0.12, mode="carve", mirror=True)
    F.loft([(0.45, -0.62, 1.95), (0.46, -0.62, 1.6), (0.42, -0.62, 1.3)], [0.012, 0.02, 0.015], 0.10, mode="carve", mirror=True)
    # ---- legs
    F.loft([(0.30, -0.94, 1.55), (0.32, -0.90, 1.26), (0.31, -0.94, 0.98), (0.305, -0.97, 0.70), (0.30, -0.99, 0.46), (0.30, -1.02, 0.26), (0.30, -1.06, 0.14)],
           [(0.15, 0.25), (0.138, 0.205), (0.112, 0.150), (0.093, 0.112), (0.082, 0.090), (0.090, 0.095), (0.105, 0.09)], 0.06, mirror=True, samples=64)
    F.loft([(0.27, 0.62, 1.65), (0.31, 0.52, 1.32), (0.33, 0.68, 1.03), (0.34, 0.95, 0.78), (0.35, 1.11, 0.60), (0.35, 1.04, 0.40), (0.35, 0.94, 0.23), (0.35, 0.88, 0.14)],
           [(0.19, 0.42), (0.185, 0.335), (0.140, 0.225), (0.097, 0.140), (0.083, 0.105), (0.080, 0.088), (0.088, 0.095), (0.105, 0.09)], 0.06, mirror=True, samples=64)
    F.ball((0.35, 1.20, 0.65), (0.040, 0.045, 0.075), 0.05, mirror=True)
    for x, y in ((0.30, -1.13), (0.35, 0.80)):                                                                     # paws: four close toes
        F.ball((x, y + 0.03, 0.085), (0.125, 0.165, 0.085), 0.03, mirror=True)
        for i, (dx, dy) in enumerate(((-0.088, -0.07), (-0.032, -0.135), (0.032, -0.135), (0.088, -0.07))):
            F.ball((x + dx, y + dy, 0.062), (0.036, 0.075, 0.056), 0.014, mirror=True)
    # ---- head
    F.loft([(0, -1.60, 2.56), (0, -1.80, 2.58), (0, -1.94, 2.545), (0, -2.035, 2.455), (0, -2.12, 2.395), (0, -2.20, 2.375), (0, -2.29, 2.365)],
           [(0.270, 0.24, 0.30), (0.290 if pet else 0.305, 0.255, 0.33), (0.262 if pet else 0.285, 0.230, 0.28), (0.188 if pet else 0.205, 0.170, 0.20), (0.152, 0.145, 0.150), (0.134, 0.126, 0.140), (0.118, 0.100, 0.120)], 0.045, power=2.3, samples=60)
    F.ball((0.165, -1.84, 2.43) if pet else (0.190, -1.86, 2.42), (0.095, 0.20, 0.15) if pet else (0.115, 0.22, 0.17), 0.13, mirror=True)                                          # cheek
    F.ball((0.070, -2.235, 2.300), (0.076, 0.140, 0.085), 0.045, mirror=True)                                     # upper lips
    F.loft([(0, -2.265, 2.215), (0, -2.16, 2.200), (0, -2.02, 2.205), (0, -1.84, 2.26)], [(0.062, 0.036), (0.098, 0.046), (0.140, 0.070), (0.19, 0.14)], 0.040)
    EYE = ahead(F, 0.158, 2.560)
    F.ball(EYE + np.array((0.02, -0.025, 0)), (0.050, 0.050, 0.036), 0.05, mode="carve", mirror=True)
    EYE = ahead(F, 0.158, 2.560)
    F.ball(EYE - np.array(OUT) * 0.034, 0.050, 0.018, mirror=True)
    F.loft([EYE + (0.055, 0.050, 0.025), EYE + (0.022, -0.005, 0.062), EYE + (-0.035, -0.030, 0.066), EYE + (-0.075, -0.035, 0.040)], [0.010, 0.012, 0.008, 0.004] if pet else [0.010, 0.020, 0.018, 0.008], 0.045, mirror=True)
    EYE = ahead(F, 0.158, 2.560)
    F.nose = S.Field([-0.3, -2.62, 2.1], [0.3, -2.1, 2.6], h)
    for G, k in ((F.nose, 0.02), (F, 0.018)):
        G.ball((0, -2.375, 2.385), (0.074, 0.052, 0.054), k)
        G.ball((0.048, -2.365, 2.374), (0.037, 0.045, 0.037), k, mirror=True)
    F.hole = S.Field([-0.3, -2.62, 2.1], [0.3, -2.1, 2.6], h)
    for G, m, k in ((F.hole, "add", 0.004), (F, "carve", 0.010)):
        G.loft([(0.044, -2.432, 2.374), (0.063, -2.405, 2.366), (0.088, -2.372, 2.356)], [0.017, 0.016, 0.006], k, mode=m, mirror=True)
    MOUTH = [MOUTH[0]] + [tuple(S.on_skin(F, y, z, 0.02, 0.4)) for _, y, z in MOUTH[1:]]
    F.loft(MOUTH, [0.002, 0.003, 0.004, 0.003, 0.001], 0.012, mode="carve", mirror=True)
    # ---- ears, tipped over forward
    F.loft(EAR, [(0.125, 0.075), (0.150, 0.045), (0.155, 0.030), (0.115, 0.026), (0.020, 0.018)], 0.040, side=(0.62, 0.78, 0.0), mirror=True, up=(1, 0, 1), samples=56)
    F.loft([(0.225, -1.715, 2.62), (0.285, -1.735, 2.72), (0.335, -1.785, 2.84)], [(0.055, 0.034), (0.085, 0.034), (0.070, 0.034)], 0.045, side=(1, 0, 0), mirror=True, samples=40)   # the cup under the fold
    # ---- tail, and the long coat: locks at the ruff, the back of the thighs and the tail
    T = S.Field(lo, hi, h)
    T.loft(TAIL, [(0.085, 0.085), (0.105, 0.110), (0.125, 0.150), (0.130, 0.165), (0.105, 0.130), (0.02, 0.02)], 0.03, samples=72)
    F.tail = T
    S.melt(F, T, 0.05)
    p, i = S.grid(F, 0.12)
    w = shag(p, T.sample(p))
    d = F.d.reshape(-1)
    d[i] += (0.026 * w * S.hairs(p, 0.10, 4, 21, (0, 0.45, -0.90)) + 0.010 * w * S.hairs(p, 0.05, 5, 22, (0, 0.45, -0.90))).astype(np.float32)
    F.d = d.reshape(F.d.shape)
    F.d = np.maximum(F.d, -F.points()[2][None, None, :])
    return F


def shag(p, tail):
    """How long the coat is, 0 to 1."""
    ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    w = 0.18 * sm(0.75, 1.1, z) * sm(-1.75, -1.55, y)
    ruff = sm(-0.72, -1.0, y - 0.35 * (z - 2.1)) * sm(-1.86, -1.68, y - 0.2 * (z - 2.4)) * sm(1.25, 1.5, z) * sm(2.86, 2.70, z)
    seat = sm(0.72, 0.95, y) * sm(0.80, 1.0, z) * sm(2.0, 1.8, z)
    belly = 0.6 * sm(1.42, 1.25, z) * sm(1.0, 1.15, z) * sm(0.35, 0.1, y) * sm(-0.75, -0.6, y)
    return np.maximum.reduce([w, 0.85 * ruff, 0.75 * seat, belly, 0.95 * sm(0.05, 0.0, tail) * sm(0.98, 1.12, y)])


def grow(P, N):
    """Where the pet's loose locks grow, how far apart, how long, how broad, which way and how far off the skin (sculpt.locks)."""
    ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    n = len(P)
    gap, long, wide, lift = np.full(n, np.inf), np.zeros(n), np.zeros(n), np.zeros(n)
    way = np.tile((0.0, 0.62, -0.62), (n, 1))
    _, off = S.along(P, TAIL)
    tail = (off < 0.21) & (y > 1.02) & (ax < 0.19) & (z < 1.95)

    def put(where, g, l, w, up, d=None):
        gap[where], long[where], wide[where], lift[where] = g, l, w, up
        if d is not None:
            way[where] = d

    body = (z > 1.12) & (y > -1.0) & (y < 1.05)
    put(body, 0.120, 0.22, 0.060, 0.13)
    put(body & (N[:, 2] > 0.6), 0.120, 0.21, 0.060, 0.10, (0, 0.95, -0.2))
    ruff = (y - 0.35 * (z - 2.1) < -0.72) & (y - 0.2 * (z - 2.4) > -1.70) & (z > 1.45) & (z < 2.84)
    put(ruff, 0.082, 0.30, 0.066, 0.21, (0, 0.42, -0.88))
    breast = (y < -1.05) & (z < 2.24) & (z > 1.36) & (N[:, 1] < -0.25)
    put(breast, 0.080, 0.22, 0.060, 0.18, (0, 0.05, -1.0))
    belly = (z < 1.42) & (z > 1.12) & (y > -0.8) & (y < 0.32) & (N[:, 2] < 0.1)
    put(belly, 0.078, 0.21, 0.052, 0.34, (0, 0.55, -0.8))
    seat = (y > 0.72 + 0.25 * np.clip(1.4 - z, 0, 1)) & (z > 0.92) & (z < 1.95) & (N[:, 1] > 0.0) & ~tail
    put(seat, 0.075, 0.26, 0.056, 0.26, (0, 0.28, -0.95))
    elbow = (np.abs(y + 0.72) < 0.17) & (z > 0.72) & (z < 1.30) & (N[:, 1] > 0.35)                               # the feather down the back of the foreleg
    put(elbow, 0.070, 0.19, 0.045, 0.40, (0, 0.40, -0.9))
    cheek = (y > -1.92) & (y < -1.66) & (z > 2.16) & (z < 2.50) & (ax > 0.16)
    put(cheek, 0.066, 0.17, 0.046, 0.18, (0, 0.62, -0.78))
    if tail.any():
        at, _ = S.along(P[tail], TAIL)
        T = np.array(TAIL)
        k = np.clip(at.astype(int), 0, len(T) - 2)
        put(tail, 0.066, 0.34, 0.060, 0.27, (T[k + 1] - T[k]) / np.linalg.norm(T[k + 1] - T[k], axis=1, keepdims=True))
        thin_ = np.where(tail)[0][at < 0.6]
        long[thin_] = 0.22
    in_e, _ = in_ear(P)
    gap[(in_e > 0.05) | ((y < -1.70) & ~cheek & ~ruff)] = np.inf
    return gap, long, wide, way, lift


def q_(co):
    return np.stack([np.abs(co[:, 0]), co[:, 1], co[:, 2]], 1)


def in_ear(co):
    at, off = S.along(q_(co), EAR)
    return sm(0.185, 0.16, off) * sm(0.35, 0.8, at) * (co[:, 2] > 2.55), at / 4


def keep(co):
    ax, y, z = q_(co).T
    k = np.full(len(co), 0.30)
    k = np.maximum(k, 0.50 * sm(-1.0, -1.2, y))
    k = np.maximum(k, 0.52 * sm(1.05, 0.85, z))
    k = np.maximum(k, 0.78 * sm(0.20, 0.14, z))
    k = np.maximum(k, 0.55 * sm(1.02, 1.10, y) * (z > 0.68))
    k = np.maximum(k, 0.76 * sm(-1.80, -1.95, y))
    k = np.maximum(k, 0.90 * in_ear(co)[0])
    k = np.maximum(k, 0.95 * sm(-2.20, -2.29, y))
    return np.maximum(k, 1.0 * (np.linalg.norm(q_(co) - EYE, axis=1) < 0.085))


def group(c):
    g = np.zeros(len(c), int)
    g[(c[:, 1] < -1.62) & (c[:, 2] > 1.95)] = 1
    g[c[:, 2] < 0.85] = 2
    g[(c[:, 1] > 1.22) & (c[:, 2] > 0.66)] = 0
    return g


def painter(coat, pet=False):
    C = {k: rgb(v) for k, v in COATS[coat].items()}

    def paint(P, N, F, ao):
        p = P.astype(np.float64)
        ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        sw = S.shrink(S.swatch("coat"), 2)
        c = S.tri(sw, p, N, 1.15, turn=0.45)
        head = sm(-1.72, -1.86, y) * (z > 2.0)
        c = lay(c, np.clip(1 + 0.18 * (S.tri(sw, p, N, 0.42, turn=0.3) - 1), 0.4, 1.7), head)
        td = F.tail.sample(p)
        tail = sm(0.05, 0.0, td) * sm(0.98, 1.12, y)
        w = shag(p, td)
        way = (0, 0.45, -0.90)
        top = sm(0.55, 0.85, N[:, 2]) * (1 - head)
        long, locks = [a * (1 - top) * (1 - head) + b * top + c_ * head for a, b, c_ in
                       ([S.hairs(p, q, n, 31, d) for d in (way, (0, 0.96, -0.28), (0, 0.86, 0.50))] for q, n in ((0.018, 12), (0.05, 7)))]
        nose = sm(0.010, 0.0, F.nose.sample(p)) * (y < -2.28)
        relief = (1 - nose) * (0.010 * c.mean(1) + (0.005 + 0.010 * w) * long + 0.006 * w * locks) + nose * 0.004 * S.noise(p, 0.02, 8, 1)
        if ao is None:
            return None, relief
        n1, n2, n3 = S.noise(p, 0.28, 41, 3), S.noise(p, 0.07, 42, 2), S.noise(p, 0.65, 43, 3)
        e = 0.05 * n1 + 0.028 * long + 0.03 * locks                                                                 # every edge between colours is broken by hair
        fur = 0.40 + 0.60 * c
        col = S.tone(0.44 + 0.16 * N[:, 2] + 0.26 * n3 + 0.9 * (c.mean(1) - 1) + (0.18 + 0.26 * w) * long + 0.14 * w * locks, C["deep"], C["mid"], C["lit"])
        saddle = sm(1.92, 2.12, z + e - 0.10 * np.abs(y + 0.1)) * sm(-1.35, -1.05, y)
        col = lay(col, C["deep"][None], 0.60 * saddle)
        col = lay(col, C["tip"][None], tail * np.maximum(0.55 * sm(1.0, 0.8, z + e), 0.35 * sm(0.0, -0.9, -N[:, 1]) * 0 + 0.30 * sm(0.4, 0.9, N[:, 1])))
        # cream: breast and throat, belly, inside and front of the legs, the seat, the paws
        cream = sm(-1.12, -1.26, y + e) * sm(0.30, 0.18, ax + e) * sm(1.98, 1.72, z + e) * sm(-1.95, -1.7, y)
        cream = np.maximum(cream, sm(0.24, 0.12, ax + e) * sm(-1.45, -1.62, y + e) * sm(2.36, 2.25, z + e) * sm(1.85, 1.95, z))
        cream = np.maximum(cream, sm(1.40, 1.24, z + e) * sm(0.55, 0.40, y) * sm(-0.8, -0.65, y) * sm(0.36, 0.26, ax))
        inner = sm(-0.1, -0.6, N[:, 0] * np.sign(p[:, 0])) * sm(1.45, 1.25, z)
        front = np.where(y < 0, sm(1.12, 0.80, z + 1.5 * e + 0.35 * np.clip(y + 0.98, -0.2, 0.2) * -1), sm(1.05, 0.62, z + 1.5 * e + 0.8 * (y - 0.85)))
        cream = np.maximum.reduce([cream, inner * 0.85, front * 0.92, 0.70 * sm(0.86, 1.0, y + e) * sm(1.86, 1.66, z) * sm(0.7, 0.9, z) * (1 - tail) * sm(0.05, 0.12, ax)])
        # the face: a dark mask, cream cheeks and lips, a spot over each eye
        face = sm(-1.76, -1.92, y + 0.6 * e) * sm(2.24, 2.32, z)
        col = lay(col, C["face"] * (1.04 + 0.20 * long + 0.04 * n2 + 0.2 * N[:, 2])[:, None], 0.93 * face)
        r = q_(p)
        cheek = sm(1.15, 0.45, np.hypot((y + 2.00 - 0.5 * (z - 2.35)) / 0.26, (z - 2.355) / 0.150) + 3.2 * e + 0.12 * n2) * sm(0.07, 0.15, ax)
        cheek = np.maximum(cheek, sm(2.265, 2.215, z + 0.5 * e) * sm(-1.7, -1.8, y) * (z > 2.0) * (0.95 - 0.30 * sm(-2.18, -2.26, y)))
        spot = sm(0.050, 0.016, np.linalg.norm((r - (EYE + (-0.040, 0.02, 0.095))) * (1.10, 0.4, 0.80), axis=1) + 0.25 * e)
        cream = np.maximum.reduce([cream, 0.92 * cheek * (y > -2.30), 0.62 * spot * (y < -1.8)])
        muz = sm(-2.10, -2.22, y + 0.4 * e) * sm(2.22, 2.27, z)
        cream = cream * (1 - 0.35 * muz)
        col = lay(col, C["cream"] * (0.92 + 0.20 * long + 0.12 * w * locks + 0.08 * n2)[:, None], cream)
        ear, et = in_ear(p)
        col = lay(col, C["face"] * (1.05 + 0.4 * long + 0.15 * n2)[:, None], ear * 0.75)
        cup = sm(0.095, 0.060, np.linalg.norm((r - (0.300, -1.79, 2.755)) / (1, 1, 1.2), axis=1)) * sm(0.1, -0.3, N[:, 1])
        col = lay(col, C["cream"] * (0.62 + 0.3 * long)[:, None], cup * 0.85)
        col = col * fur
        # claws and the gaps between the toes
        for x0, y0 in ((0.30, -1.13), (0.35, 0.80)):
            for dx, dy in ((-0.088, -0.07), (-0.032, -0.135), (0.032, -0.135), (0.088, -0.07)):
                k = np.linalg.norm((r - (x0 + dx, y0 + dy - 0.070, 0.045)) / (0.013, 0.022, 0.026), axis=1)
                col = lay(col, rgb("#211C18")[None], sm(1.15, 0.8, k))
            for dx in (-0.060, 0.0, 0.060):
                k = np.abs(ax - x0 - dx) + 0.4 * np.clip(z - 0.08, 0, 1)
                col = lay(col, col * 0.45, sm(0.012, 0.003, k) * (np.abs(y - y0 + 0.11) < 0.10) * (z < 0.13))
        # nose, lips, the dots of the whiskers
        col = lay(col, rgb("#2B2726")[None] * (1 + 0.7 * np.clip(N[:, 2], 0, 1))[:, None], nose)
        col = lay(col, rgb("#060505")[None], sm(0.010, -0.001, F.hole.sample(p)) * (y < -2.28))
        col = lay(col, rgb("#14110F")[None], sm(0.007, 0.002, ax) * (y < -2.33) * (z < 2.35) * (z > 2.24) * 0.8)
        _, off = S.along(r, MOUTH)
        col = lay(col, rgb("#1C1613")[None], sm(0.013, 0.003, off) * 0.80)
        dots = np.minimum.reduce([np.hypot(y - a, z - b) for a, b in ((-2.27, 2.325), (-2.25, 2.30), (-2.215, 2.33), (-2.20, 2.30), (-2.23, 2.278), (-2.17, 2.32))])
        col = lay(col, col * 0.45, sm(0.008, 0.004, dots) * (ax > 0.05))
        a = 0.32 + 0.68 * ao
        col = col * a[:, None] ** np.array((0.88, 1.0, 1.12)) * (1.14 if pet else 0.98)     # locks shade one another, so the skin under them is painted lighter
        col, _ = S.eye(col, p, EYE, OUT, NOSE, (0.053, 0.031, 0.022) if pet else (0.050, 0.027, 0.020), rgb("#38230F"), rgb("#4A3D30"), (0.015, 0.016), rgb("#120D0B"), 0.55, duct=0.6)
        return col, relief
    return paint


def fix(W, co, names):
    ax, y, z = q_(co).T
    neck = [(0, -0.65, 1.73), (0, -1.12, 1.86), (0, -1.38, 2.08), (0, -1.55, 2.30), (0, -1.70, 2.50), (0, -1.88, 2.60)]
    W = S.chain(W, co, names, sm(-0.70, -1.12, y - 0.55 * (z - 2.0)) * sm(1.45, 1.72, z), ["Torso2", "Torso3", "Neck1", "Neck2", "Neck3", "Head"], neck)
    G = np.zeros_like(W)
    G[:, names.index("Head")] = 1
    w = sm(-1.62, -1.80, y - 0.25 * (z - 2.55))[:, None]
    W = W * (1 - w) + G * w
    ear, at = in_ear(co)
    for s, n in ((1, "L"), (-1, "R")):
        e = ear * (co[:, 0] * s > 0) * sm(0.08, 0.30, at)
        W = S.chain(W, co, names, e, ["Ear1." + n, "Ear2." + n], [(EAR[1][0] * s, *EAR[1][1:]), (EAR[4][0] * s, *EAR[4][1:])])
    tails = [k for k, n in enumerate(names) if n.startswith("Tail")]
    W[:, names.index("Back")] += W[:, tails].sum(1)
    W[:, tails] = 0
    _, off = S.along(co, TAIL)
    on = sm(0.22, 0.16, off) * sm(1.00, 1.14, y + 0.12 * (2.0 - z)) * (ax < 0.17)
    return S.chain(W, co, names, on, ["Back", "Tail1", "Tail2"], [(0, 0.98, 2.00), (0, 1.16, 1.72), (0, 1.55, 0.78)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coat", default="grey", choices=sorted(COATS))
    ap.add_argument("--shaggy", action="store_true", help="the pet's long coat: loose locks at the ruff, breast, belly, seat and tail")
    ap.add_argument("--out")
    ap.add_argument("--work")
    ap.add_argument("--h", type=float, default=0.015)
    ap.add_argument("--tris", type=int, default=7800)
    ap.add_argument("--px", type=int, default=1024, help="picture size; 512 for a quick look")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    out = a.out or os.path.join(HERE, "staged", "animal-%s%s.glb" % ("pet" if a.shaggy else "dog", "" if a.coat == "grey" else "-" + a.coat))
    F = shape(a.h, a.shaggy)
    arm, src = S.load_pack(os.path.join(ROOT, "assets/models/quaternius-animals/glTF/Husky.gltf"), "Cube", MOVES)
    S.build("dog", F, arm, src, out, target=a.tris, keep=keep, group=group, scale={0: 1.0, 1: 1.8, 2: 1.15}, paint=painter(a.coat, a.shaggy), fix=fix, work=a.work,
            reach=0.45, size=a.px, nsize=a.px, grow=grow if a.shaggy else None)


if __name__ == "__main__":
    main()
