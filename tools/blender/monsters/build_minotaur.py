"""The Minotaur, after docs/art/sheets/monster-minotaur.png and .md: a bull's head and hooves on a man's heavy body, a rust-red kilt, a broken cuff.

    <python with bpy> tools/blender/bpy_run.py tools/blender/monsters/build_minotaur.py -- [--out FILE] [--work DIR]

A body of his own on the people skeleton's bone names, with a tail, the kilt and the shackle's links added (minotaur_moves.py holds the
skeleton and every move). Sculpted with sculpt.py; the skull is build_bull.py's, darker, turned down and set on a man's neck.
Metres. Faces -Y, his left is +X, stands on Z = 0.
"""
import argparse
import io
import json
import os
import struct
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sculpt as S  # noqa: E402
import build_bull as BULL  # noqa: E402
import minotaur_moves as V  # noqa: E402
from sculpt import sm, lay, rgb  # noqa: E402
from minotaur_moves import TAIL, FINGERS  # noqa: E402

FWD = (0, -1, 0)
LO, HI = (-0.92, -0.76, -0.03), (0.92, 0.70, 2.74)

# ------------------------------------------------------------------ the head: the bull's skull in its own units, set on him
HS = 0.300                                             # metres to one of the bull's units
HT = np.radians(-3)                                    # and tipped this much (less than 0 is nose down)
EYE_B = np.array((0, -4.12, 3.90))                     # this place on the bull's head ...
EYE_M = np.array((0, -0.235, 2.342))                   # ... stands here on him
_c, _s = np.cos(HT), np.sin(HT)
HR = np.array(((1, 0, 0), (0, _c, -_s), (0, _s, _c)))  # him to the bull


def pinch(y):
    """His face draws in between the eyes and the muzzle more than the bull's, so that both eyes look forward. The whole head is a tenth broader."""
    return (1 + 0.33 * sm(-3.94, -4.34, y) * sm(-4.98, -4.62, y)) / 1.10


def to_bull(p):
    q = (np.asarray(p, float) - EYE_M) / HS @ HR.T + EYE_B
    q[..., 0] *= pinch(q[..., 1])
    return q


def from_bull(q):
    q = np.array(q, float)
    q[..., 0] /= pinch(q[..., 1])
    return (q - EYE_B) @ HR * HS + EYE_M


HORN = [(0.13, -0.095, 2.455), (0.24, -0.095, 2.445), (0.345, -0.105, 2.425), (0.440, -0.145, 2.435), (0.492, -0.205, 2.490), (0.496, -0.262, 2.565), (0.462, -0.300, 2.645)]
HORN_R = [0.055, 0.053, 0.050, 0.043, 0.034, 0.021, 0.003]
BREAK = (np.array((0.498, -0.246, 2.545)), np.array((0.10, -0.62, 0.78)))         # the left horn ends here: a point and the way the tip went


def hem(a, seed=3):
    """Height of the kilt's ragged edge at the angle a round him."""
    q = np.stack([np.cos(a), np.sin(a), 0 * a], -1).reshape(-1, 3)
    return (0.585 + 0.020 * S.noise(q, 0.42, seed, 2) + 0.024 * np.abs(S.noise(q, 0.055, seed + 1, 2)) - 0.010).reshape(np.shape(a))


def pleat(a, z):
    """The kilt's folds: out and in round him, growing toward the hem, with one broad flat panel in front."""
    down = sm(1.25, 0.70, z)
    flat = sm(0.80, 0.40, np.abs(a))                   # a is 0 in front
    w = a * 11 + 0.7 * np.sin(3 * a + 1.0) + 0.5 * np.sin(z * 4 + 2 * a)
    f = np.sin(w)
    f = np.sign(f) * np.abs(f) ** 0.8
    edge = np.exp(-((np.abs(a) - 0.62) / 0.05) ** 2)
    return down * (0.022 * f * (1 - 0.70 * flat) + 0.018 * edge) + 0.004 * f * (1 - flat)


def kilt_radii(z):
    zs = [0.50, 0.62, 0.80, 1.00, 1.18, 1.30, 1.42]
    return (np.interp(z, zs, [0.502, 0.498, 0.488, 0.470, 0.448, 0.436, 0.430]), np.interp(z, zs, [0.372, 0.362, 0.345, 0.326, 0.308, 0.302, 0.298]),
            np.interp(z, zs, [-0.008, -0.004, 0.002, 0.004, 0.004, 0.004, 0.004]))


def grid(F):
    return np.stack(np.meshgrid(*F.points(), indexing="ij"), -1)


def ring_dist(p, a, b, c):
    """Distance (about) outside an upright oval of half width a, half depth b, centred at y = c."""
    x, y = p[..., 0], p[..., 1] - c
    e = np.sqrt((x / a) ** 2 + (y / b) ** 2) + 1e-6
    return np.sqrt(x * x + y * y) * (1 - 1 / e)


def shape(h, LO=LO, HI=HI):
    F = S.Field(LO, HI, h)
    T = S.Field(LO, HI, h)                             # the trunk, arms and legs also on their own: for the weights
    AR, L = S.Field(LO, HI, h), S.Field(LO, HI, h)
    # ---- trunk: belly, deep chest, the hump of the shoulders, a bull's neck
    T.loft([(0, 0.010, 1.00), (0, 0.010, 1.20), (0, 0.000, 1.40), (0, 0.010, 1.58), (0, 0.035, 1.76), (0, 0.075, 1.92), (0, 0.110, 2.06)],
           [(0.385, 0.265, 0.270), (0.402, 0.290, 0.285), (0.402, 0.290, 0.290), (0.405, 0.275, 0.320), (0.440, 0.270, 0.360), (0.440, 0.260, 0.340), (0.330, 0.220, 0.250)],
           0.02, power=2.35, up=FWD, samples=72)
    T.loft([(0, 0.13, 1.90), (0, 0.10, 2.08), (0, 0.045, 2.23), (0, -0.035, 2.34), (0, -0.075, 2.40)],
           [(0.350, 0.270, 0.270), (0.285, 0.235, 0.265), (0.215, 0.190, 0.225), (0.185, 0.160, 0.175), (0.165, 0.10, 0.13)], 0.10, up=FWD)              # neck
    T.loft([(0.10, 0.10, 2.20), (0.30, 0.10, 2.095), (0.46, 0.085, 1.975)], [0.150, 0.140, 0.110], 0.10, mirror=True)                                      # the slope to the shoulders
    T.ball((0.190, -0.178, 1.812), (0.205, 0.112, 0.138), 0.045, mirror=True)                                         # breast
    T.ball((0.300, 0.060, 1.700), (0.150, 0.250, 0.260), 0.08, mirror=True)                                          # the broad of the back
    T.ball((0.165, 0.270, 1.850), (0.150, 0.110, 0.180), 0.08, mirror=True)                                          # shoulder blade
    T.loft([(0, 0.415, 1.86), (0, 0.375, 1.68), (0, 0.325, 1.50), (0, 0.300, 1.38)], [0.018, 0.022, 0.022, 0.02], 0.06, mode="carve")                       # the line of the spine
    T.loft([(0, -0.300, 1.90), (0, -0.318, 1.78), (0, -0.320, 1.68)], [0.010, 0.014, 0.008], 0.05, mode="carve")       # between the breasts
    T.loft([(0, -0.330, 1.63), (0, -0.330, 1.50), (0, -0.322, 1.42)], [0.004, 0.006, 0.004], 0.035, mode="carve")
    T.loft([(0.040, -0.318, 1.672), (0.140, -0.318, 1.640), (0.250, -0.285, 1.650), (0.360, -0.215, 1.715)], [0.006, 0.010, 0.010, 0.005], 0.032, mode="carve", mirror=True)     # under the breasts
    for z in (1.560, 1.480):
        T.loft([(0.02, -0.330, z), (0.10, -0.318, z + 0.006), (0.19, -0.290, z + 0.02)], [0.004, 0.005, 0.002], 0.030, mode="carve", mirror=True)
    T.loft([(0.205, -0.310, 1.64), (0.225, -0.297, 1.52), (0.215, -0.292, 1.42)], [0.004, 0.006, 0.004], 0.05, mode="carve", mirror=True)
    T.ball((0, -0.318, 1.465), (0.010, 0.02, 0.013), 0.012, mode="carve")                                            # navel
    # ---- arms: long and heavy
    AR.ball((0.485, 0.075, 1.935), (0.165, 0.175, 0.195), 0.02, mirror=True)
    AR.loft([(0.500, 0.085, 1.93), (0.560, 0.120, 1.77), (0.612, 0.150, 1.62), (0.634, 0.150, 1.53)], [(0.150, 0.165), (0.138, 0.150), (0.112, 0.124), (0.096, 0.108)], 0.06, mirror=True, side=(1, 0, 0))
    AR.ball((0.560, 0.045, 1.765), (0.090, 0.090, 0.140), 0.05, mirror=True)                                         # biceps
    AR.ball((0.592, 0.215, 1.755), (0.085, 0.075, 0.150), 0.05, mirror=True)
    AR.loft([(0.634, 0.150, 1.56), (0.655, 0.115, 1.43), (0.650, 0.065, 1.29), (0.632, 0.022, 1.17), (0.624, 0.000, 1.09)],
            [(0.102, 0.112), (0.126, 0.138), (0.109, 0.120), (0.078, 0.089), (0.064, 0.086)], 0.05, mirror=True)
    AR.ball((0.690, 0.070, 1.455), (0.055, 0.075, 0.120), 0.05, mirror=True)
    AR.ball((0.640, 0.245, 1.535), (0.040, 0.030, 0.050), 0.04, mirror=True)                                         # point of the elbow
    AR.loft([(0.626, 0.000, 1.120), (0.632, -0.012, 1.050), (0.640, -0.026, 0.975)], [(0.054, 0.084), (0.056, 0.104), (0.045, 0.104)], 0.03, mirror=True)       # palm
    fr = {"index": (0.0285, 0.0265, 0.0245, 0.0195), "middle": (0.0295, 0.0275, 0.0250, 0.0200), "ring": (0.0285, 0.0265, 0.0240, 0.0190), "pinky": (0.0255, 0.0235, 0.0215, 0.0175),
          "thumb": (0.040, 0.0330, 0.0290, 0.0220)}
    fr = {k: tuple(1.10 * x for x in v) for k, v in fr.items()}
    AX = grid(AR).reshape(-1, 3)
    AX[:, 0] = np.abs(AX[:, 0])
    in_hand = np.where(((AX > (0.47, -0.27, 0.71)) & (AX < (0.75, 0.15, 1.17))).all(1))[0]
    arm = AR.d.reshape(-1)
    for f, J in FINGERS.items():
        J = [np.array(j) for j in J]
        H = S.Field((0.46, -0.28, 0.70), (0.76, 0.16, 1.18), h)
        first = J[0] + (J[0] - J[1]) * (0.5 if f != "thumb" else 0.25)
        H.loft([first] + J, [fr[f][0]] + list(fr[f]), 0.0, samples=40, up=(1, 0, 0), side=(0, 1, 0))
        for i in (1, 2):
            H.ball(J[i] + (0.006, 0, 0), fr[f][i] * 1.10, 0.012)
        arm[in_hand] = S.smin(arm[in_hand], H.sample(AX[in_hand]).astype(np.float32), 0.016 if f != "thumb" else 0.035)
    # ---- legs: a man's to the knee, then a bull's
    L.loft([(0.190, 0.010, 1.12), (0.215, -0.030, 0.92), (0.240, -0.075, 0.74), (0.250, -0.085, 0.66), (0.254, -0.040, 0.55), (0.258, 0.060, 0.43), (0.262, 0.118, 0.36)],
           [(0.165, 0.180), (0.158, 0.175), (0.128, 0.135), (0.118, 0.122), (0.114, 0.128), (0.097, 0.110), (0.084, 0.098)], 0.03, mirror=True, samples=64, up=FWD)
    L.ball((0.262, 0.172, 0.375), (0.044, 0.046, 0.066), 0.05, mirror=True)                                          # the point of the hock
    L.loft([(0.262, 0.118, 0.38), (0.264, 0.085, 0.29), (0.266, 0.045, 0.20), (0.268, 0.020, 0.145), (0.270, -0.005, 0.085)],
           [(0.084, 0.096), (0.076, 0.084), (0.084, 0.090), (0.105, 0.110), (0.112, 0.120)], 0.03, mirror=True, samples=48, up=FWD)
    for s in (-1, 1):
        L.loft([(0.270 + s * 0.050, 0.000, 0.115), (0.270 + s * 0.057, -0.022, 0.060), (0.270 + s * 0.064, -0.040, -0.004)],
               [(0.050, 0.092), (0.058, 0.113), (0.065, 0.134)], 0.006, power=2.5, mirror=True, up=FWD)              # the cleft hoof
        L.ball((0.268 + s * 0.052, 0.140, 0.150), (0.024, 0.024, 0.034), 0.018, mirror=True)                         # dew claws
    # ---- skull and ears
    A = S.Field((-1.7, -5.45, 2.55), (1.7, -3.0, 5.0), 0.030)
    BULL.skull(A)
    # the lids hang heavier than the bull's: a fold over the outer half of each eye
    A.loft([BULL.EYE + np.array(v) for v in ((-0.02, 0.17, 0.055), (0.022, 0.05, 0.075), (0.0, -0.08, 0.055))], [0.020, 0.032, 0.018], 0.04, mirror=True)
    # a thick brow over them, and a bag under each
    A.loft([BULL.EYE + np.array(v) for v in ((-0.02, 0.20, 0.15), (0.03, 0.03, 0.20), (-0.03, -0.17, 0.17))], [0.035, 0.070, 0.035], 0.08, mirror=True)
    A.loft([BULL.EYE + np.array(v) for v in ((-0.02, 0.14, -0.13), (0.0, -0.02, -0.18), (-0.04, -0.16, -0.17))], [0.012, 0.030, 0.012], 0.05, mirror=True)
    A.ball((0, -4.79, 2.945), (0.27, 0.17, 0.125), 0.06)                                                             # his chin
    mouth(A)
    A.ball((0, -3.80, 4.27), (0.42, 0.46, 0.29), 0.15)                                                              # and the crown his hair stands on
    P = grid(F)
    near = (P[..., 1] < 0.30) & (P[..., 2] > 1.92) & (np.abs(P[..., 0]) < 0.55)
    q = to_bull(P[near])
    inside = ((q > A.lo + 0.05) & (q < A.lo + A.h * (A.n - 1) - 0.05)).all(1)
    dh = np.full(len(q), 9.0)
    dh[inside] = A.sample(q[inside]) * HS
    head = np.full(F.d.shape, 9.0, np.float32)
    head[near] = dh
    # ---- melt the parts together: the arm to the trunk, softly at the shoulder only
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    ax = np.abs(x)
    k = 0.012 + 0.065 * sm(1.70, 1.90, z)
    torso = S.smin(T.d, L.d, 0.02)
    e = np.clip(0.5 + 0.5 * (AR.d - torso) / k, 0, 1)
    body = AR.d * (1 - e) + torso * e - k * e * (1 - e)
    # ---- the coat: shaggy locks over the neck, shoulders and down the spine, long at the edges
    p = P.reshape(-1, 3)
    b = body.reshape(-1)
    w = np.abs(b) < 0.12
    fur = np.zeros(len(p))
    fur[w] = shag(p[w])
    b2 = b.copy()
    b2[w] -= fur[w] * (0.018 + 0.030 * locks(p[w])) + 0.0035 * S.noise(p[w], 0.13, 4, 2)
    body = b2.reshape(body.shape).astype(np.float32)
    hd = head.reshape(-1).copy()
    w = np.abs(hd) < 0.10
    qh = to_bull(p[w])
    m = poll(qh) + 0.55 * jowl(qh)
    hd[w] -= m * (0.012 + 0.040 * locks(p[w]))
    head = hd.reshape(head.shape).astype(np.float32)
    F.d = S.smin(body, head, 0.050).astype(np.float32)
    F.skin = F.d.copy()
    # ---- kilt, hollow under its hem, and the belt
    a = np.arctan2(x, -(y + 0.0))
    ra, rb, c = kilt_radii(z)
    out = ring_dist(P, ra, rb, c) - pleat(a, z)
    hm = hem(a[:, :, 0])[:, :, None]
    ki = np.maximum(np.maximum(out, hm - z), z - 1.36)
    inner = np.maximum(out + 0.056, z - 0.80)
    ki = np.maximum(ki, -inner)
    # the slit the tail comes through
    slit = np.maximum(np.hypot(x - 0.0, (z - 1.13) * 0.45) - 0.034, 0.18 - y)
    ki = S.smax(ki, -slit, 0.012)
    F.kilt = ki.astype(np.float32)
    top = np.maximum(ring_dist(P, 0.438, 0.306, 0.004) - 0.010 * sm(0, 1, 0.5 + 0.5 * np.sin(a * 9)), np.abs(z - 1.415) - 0.022)      # a roll of the wool above the belt
    F.kilt = S.smin(F.kilt, top.astype(np.float32), 0.01)
    bl = np.maximum(ring_dist(P, 0.464, 0.332, 0.004), np.abs(z - 1.305) - 0.078)
    rim = np.maximum(ring_dist(P, 0.474, 0.342, 0.004), np.minimum(np.abs(z - 1.374), np.abs(z - 1.236)) - 0.012)
    F.belt = np.minimum(bl, rim).astype(np.float32)
    # ---- horns
    H = S.Field((-0.60, -0.42, 2.32), (0.60, 0.0, 2.70), h)
    H.loft(HORN, HORN_R, 0.0, mirror=True, samples=72)
    g = grid(H)
    c0, n0 = BREAK[0], BREAK[1] / np.linalg.norm(BREAK[1])
    rag = 0.042 * S.cells(g.reshape(-1, 3), 0.032, 9)[0].reshape(H.d.shape) + 0.010 * S.noise(g.reshape(-1, 3), 0.02, 10, 1).reshape(H.d.shape)
    H.d = np.where(g[..., 0] > 0, np.maximum(H.d, (g - c0) @ n0 + rag - 0.026), H.d).astype(np.float32)
    hp = H.sample(np.clip(p, H.lo + 1e-4, H.lo + H.h * (H.n - 1) - 1e-4)).reshape(F.d.shape)
    far = (p < H.lo).any(1) | (p > H.lo + H.h * (H.n - 1)).any(1)
    hp[far.reshape(hp.shape)] = 9
    F.horn = H
    # ---- tail
    TL = S.Field(LO, HI, h)
    TL.loft(TAIL[:6], [0.044, 0.038, 0.030, 0.024, 0.021, 0.020], 0.0, samples=64)
    tuft = S.Field(LO, HI, h)
    tuft.loft(TAIL[4:], [0.020, 0.046, 0.052, 0.012], 0.0, samples=48)
    t = tuft.d.reshape(-1)
    w = t < 0.06
    t[w] -= 0.016 * (locks(p[w] * (1.6, 1.6, 1.0)) - 0.35)
    TL.d = S.smin(TL.d, tuft.d, 0.02)
    F.tail = TL.d
    d = S.smin(F.d, F.kilt, 0.004)
    d = np.minimum(d, F.belt)
    d = S.smin(d, hp.astype(np.float32), 0.010)
    d = S.smin(d, F.tail, 0.006)
    F.d = np.maximum(d, -z).astype(np.float32)
    F.trunk, F.arm, F.leg, F.head, F.nostril = T.d, AR.d, L.d, head, A.nostril
    return F


def locks(p):
    """0 to 1: pointed locks of hair that run down and back, ridge by ridge."""
    q = p.copy()
    q = q + 0.018 * np.stack([S.noise(p, 0.14, 70 + k, 2) for k in range(3)], 1)
    d1, d2 = S.cells(q * (1, 1, 0.24), 0.040, 21)
    e1, e2 = S.cells(q * (1, 1, 0.20) + 3.0, 0.021, 22)
    return 0.70 * np.clip((d2 - d1) * 1.5, 0, 1) * (1 - 0.45 * d1) + 0.30 * np.clip((e2 - e1) * 1.4, 0, 1)


def shag(p):
    """How long the hair is, 0 to 1: neck and shoulders, half way down the upper arms, the breastbone, and a tongue down the spine."""
    ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    n = S.noise(p, 0.16, 31, 3)
    front = 1.985 + 0.22 * sm(0.05, 0.42, ax) * 0 - 0.17 * np.exp(-(ax / 0.085) ** 2) - 0.13 * sm(0.30, 0.50, ax)
    back = 1.80 + 0.02 * sm(0, 0.4, ax) - 0.40 * np.exp(-(ax / 0.10) ** 2) - 0.05 * sm(0.35, 0.55, ax)
    edge = front + (back - front) * sm(-0.06, 0.16, y)
    return sm(-0.07, 0.10, z - edge + 0.075 * n)


def poll(q):
    """1 on the crown between the horns and down the back of the head (bull's units)."""
    ax, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
    e = np.linalg.norm((np.stack([ax, y, z], 1) - (0, -3.86, 4.36)) / (0.46, 0.50, 0.42), axis=1)
    lock = np.linalg.norm((np.stack([ax, y, z], 1) - (0, -4.02, 4.34)) / (0.44, 0.42, 0.33), axis=1)           # and hanging over the brow
    e = np.minimum(e, lock + 0.10 * S.noise(q * (1, 0.3, 0.3), 0.07, 8, 1))
    return np.maximum(sm(1.10, 0.70, e + 0.10 * S.noise(q, 0.16, 6, 2)), sm(-3.80, -3.45, y) * sm(0.62, 0.50, ax))


def jowl(q):
    ax, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
    return sm(-4.15, -3.70, y) * sm(3.75, 3.35, z) * sm(0.66, 0.5, ax)


def mouth_line(ax):
    """The height of his mouth, out from the middle (bull's units): level under the nose, then turned down at the corners. Never a smile."""
    return np.interp(ax, (0, 0.10, 0.20, 0.29, 0.36, 0.42), (3.050, 3.040, 3.000, 2.935, 2.880, 2.850))


def mouth(A):
    """His own mouth in place of the bull's: the upper lip hangs over it at the sides, and a full lower lip stands out under it."""
    A.loft([(0, -5.03, 3.115), (0.18, -5.02, 3.105), (0.29, -4.93, 3.055), (0.345, -4.76, 2.995), (0.36, -4.55, 3.03)], [0.075, 0.080, 0.097, 0.095, 0.07], 0.05, mirror=True)
    A.loft([(0, -4.955, 2.915), (0.12, -4.945, 2.918), (0.21, -4.885, 2.912), (0.275, -4.76, 2.900), (0.27, -4.52, 2.960)], [0.105, 0.098, 0.072, 0.045, 0.03], 0.05, mirror=True)
    cut = [(x, BULL.front(A, x, mouth_line(x)) - 0.004, mouth_line(x)) for x in (0, 0.10, 0.20, 0.29)] + [(0.385, -4.76, mouth_line(0.36)), (0.41, -4.58, mouth_line(0.42))]
    A.loft(cut, [0.024, 0.024, 0.024, 0.022, 0.018, 0.008], 0.030, mode="carve", mirror=True)


# ------------------------------------------------------------------ which bone carries what
def parts(F, co):
    """What each point of the skin belongs to, by the field it lies nearest: 0 body, 1 head, 2 horn, 3 kilt, 4 belt, 5 tail."""
    def at(D):
        old, F.d = F.d, D
        v = F.sample(co)
        F.d = old
        return v
    H = F.horn
    inside = ((co > H.lo + 1e-3) & (co < H.lo + H.h * (H.n - 1) - 1e-3)).all(1)
    horn = np.full(len(co), 9.0)
    horn[inside] = H.sample(co[inside])
    d = np.stack([at(F.skin), np.full(len(co), 9.0), horn, at(F.kilt), at(F.belt), at(F.tail)], 1)
    g = np.abs(d).argmin(1)
    g[(g == 0) & (at(F.head) < 0.020)] = 1
    return g, {"trunk": at(F.trunk), "arm": at(F.arm), "leg": at(F.leg)}


def chain(co, bones, joints, soft):
    """Weights along a chain of bones: each gives way to the next across its joint, over `soft` metres."""
    W = np.zeros((len(co), len(V.NAMES)))
    left = np.ones(len(co))
    for i, b in enumerate(bones):
        if i + 1 < len(bones):
            p, n = joints[i]
            w = sm(-soft[i], soft[i], (co - np.array(p)) @ (np.array(n) / np.linalg.norm(n)))
        else:
            w = np.zeros(len(co))
        W[:, V.IX[b]] += left * (1 - w)
        left = left * w
    return W


def weigh(co, part, near):
    J = {n: V.J0[i] for n, i in V.IX.items()}
    q = co * (np.sign(co[:, :1]) * (1, 0, 0) + (0, 1, 1))              # everything on his left
    left = co[:, 0] > 0
    up = (0, 0, 1)
    spine = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head"]
    tilt = {"neck_01": (0, -0.35, 1), "Head": (0, -0.9, 0.7)}
    W = chain(co, spine, [((0, J[b][1], J[b][2]), tilt.get(b, up)) for b in spine[1:]], [0.10, 0.12, 0.13, 0.15, 0.11])

    def sided(bones, joints, soft):
        A = chain(q, [b + "_l" for b in bones], joints, soft)
        B = np.zeros_like(A)
        for b in bones:
            B[:, V.IX[b + "_r"]] = A[:, V.IX[b + "_l"]]
        return np.where(left[:, None], A, B)
    sh, el, wr = J["upperarm_l"], J["lowerarm_l"], J["hand_l"]
    arm = sided(["upperarm", "lowerarm", "hand"], [(el, (0, -0.15, -1)), (wr, wr - el)], [0.085, 0.045])
    # the shoulder: from the trunk over the collar bone to the arm
    d = np.clip((near["trunk"] - near["arm"]) / 0.16 + 0.5, 0, 1)
    out = sm(0.27, 0.52, q[:, 0] + 0.35 * np.clip(1.90 - q[:, 2], 0, 0.4))
    a = np.maximum(sm(0.25, 0.75, d) * out, sm(0.02, 0.05, near["trunk"]) * (near["arm"] < 0.02) * (q[:, 0] > 0.40))
    a = np.where(q[:, 2] < 1.72, sm(0.35, 0.65, d) * (q[:, 0] > 0.36), a)
    a = a * (near["arm"] < np.minimum(near["leg"], 0.2))
    c = np.zeros_like(W)
    for s, m in (("l", left), ("r", ~left)):
        c[m, V.IX["clavicle_" + s]] = 1
    cl = sm(0.10, 0.34, q[:, 0]) * sm(1.72, 1.95, q[:, 2]) * 0.55
    W = W * (1 - cl[:, None]) + c * cl[:, None]
    W = W * (1 - a[:, None]) + arm * a[:, None]
    # fingers
    for f, L in V.FINGERS.items():
        L = np.array(L)
        dist = np.full(len(q), 9.0)
        for u, v in zip(L, L[1:]):
            t = np.clip((q - u) @ (v - u) / ((v - u) @ (v - u)), 0, 1)
            dist = np.minimum(dist, np.linalg.norm(q - u - t[:, None] * (v - u), axis=1))
        V_f = (dist, sided(["%s_%02d" % (f, i) for i in (1, 2, 3)], [(L[1], L[2] - L[0]), (L[2], L[3] - L[1])], [0.014, 0.012]), sm(-0.006, 0.022, (q - L[0]) @ ((L[1] - L[0]) / np.linalg.norm(L[1] - L[0]))))
        weigh.f = getattr(weigh, "f", {})
        weigh.f[f] = V_f
    D = np.stack([weigh.f[f][0] for f in V.FINGERS], 1)
    who = D.argmin(1)
    for k, f in enumerate(V.FINGERS):
        m = (who == k) & (D[:, k] < 0.055) & (a > 0.9)
        w = (weigh.f[f][2] * m)[:, None]
        W = W * (1 - w) + weigh.f[f][1] * w
    # legs
    leg = sided(["thigh", "calf", "foot", "ball"], [(J["calf_l"], (0, 0.10, -1)), (J["foot_l"], (0, 0.35, -1)), (J["ball_l"], (0, -0.35, -1))], [0.075, 0.050, 0.035])
    w = sm(1.16, 1.00, co[:, 2]) * (part == 0) * (a < 0.5) * (near["arm"] > near["leg"])
    W = W * (1 - w[:, None]) + leg * w[:, None]
    one = lambda n: np.eye(len(V.NAMES))[V.IX[n]]
    hq = to_bull(co)
    w = np.maximum(sm(-3.50, -3.92, hq[:, 1] - 0.35 * np.clip(3.55 - hq[:, 2], 0, 0.5)), sm(0.62, 0.72, np.abs(hq[:, 0])) * (hq[:, 2] > 3.4) * (hq[:, 1] < -3.2)) * (part == 1)
    w[part == 2] = 1
    W = W * (1 - w[:, None]) + one("Head") * w[:, None]
    W[part == 4] = one("pelvis")
    # the kilt: fast to the belt, then with the bones round it
    k = part == 3
    ang = np.arctan2(co[:, 0], -co[:, 1]) / (2 * np.pi) * V.KILT
    K = np.zeros_like(W)
    i0 = np.floor(ang).astype(int)
    fr = sm(0, 1, ang - i0)
    r = np.arange(len(co))
    first = V.IX["kilt_0"]
    K[r, first + i0 % V.KILT] = 1 - fr
    K[r, first + (i0 + 1) % V.KILT] += fr
    low = sm(1.24, 1.12, co[:, 2])[:, None]
    K = K * low + one("pelvis") * (1 - low)
    W[k] = K[k]
    t = part == 5
    names = ["pelvis"] + ["tail_%02d" % i for i in range(1, 7)]
    T = np.array(TAIL)
    jn = [(T[0], T[1] - T[0])] + [(T[i], T[i + 1] - T[i - 1]) for i in range(1, 6)]
    W[t] = chain(co[t], names, jn, [0.02, 0.05, 0.07, 0.08, 0.07, 0.05])
    return W


def settle(W, f, part, rounds):
    """Even the weights out along the skin inside each part, and keep the four strongest."""
    part = np.where(part == 1, 0, part)
    e, _ = S.neighbours(f, len(W))
    e = e[part[e[:, 0]] == part[e[:, 1]]]
    cnt = np.maximum(np.bincount(e[:, 0], minlength=len(W)), 1)
    lone = np.bincount(e[:, 0], minlength=len(W)) == 0
    out = S.spread(W, e, cnt, rounds)
    out[lone] = W[lone]
    top = np.sort(out, 1)[:, -4][:, None]
    out = np.where(out >= np.maximum(top, 0.01), out, 0)
    return out / out.sum(1, keepdims=True)


# ------------------------------------------------------------------ colour
HIDE, SKIN, WOOL, BRONZE, HORNC, HOOF, AMBER = (rgb(c) for c in ("#3A302A", "#8A6A4C", "#8C4A36", "#8A7440", "#A89468", "#40362E", "#B87A2C"))
BRONZE, HORNC, AMBER, SKIN = BRONZE * (0.90, 0.79, 0.84), HORNC * (0.95, 0.86, 0.94), AMBER * (1.08, 0.86, 0.62), SKIN * (1.01, 0.93, 0.89)        # out in the game's daylight they lean green; this holds them where he is drawn
SCARS = [((0.16, -0.31, 1.86), (0.30, -0.24, 1.70)), ((0.10, -0.31, 1.62), (0.27, -0.26, 1.55)), ((-0.24, -0.29, 1.80), (-0.10, -0.32, 1.66)), ((-0.30, -0.22, 1.60), (-0.16, -0.30, 1.48)),
         ((0.05, -0.32, 1.54), (0.13, -0.31, 1.44)), ((0.66, 0.03, 1.72), (0.70, 0.08, 1.58)), ((-0.68, 0.0, 1.45), (-0.72, 0.09, 1.33)), ((-0.62, 0.02, 1.78), (-0.69, 0.10, 1.66)),
         ((0.15, 0.36, 1.66), (0.31, 0.31, 1.50)), ((-0.14, 0.36, 1.60), (-0.30, 0.31, 1.70)), ((-0.22, 0.34, 1.50), (-0.10, 0.35, 1.42)), ((0.69, 0.05, 1.36), (0.67, -0.03, 1.24))]


def paint(P, N, F, ao, px=None):
    p = P.astype(np.float64)
    g, near = parts(F, p)
    ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    body, head, horn, kilt, belt, tail = (g == k for k in range(6))
    q = to_bull(p)
    n1, n2, n3 = S.noise(p, 0.17, 41, 3), S.noise(p, 0.05, 42, 2), S.noise(p, 0.40, 43, 2)
    lock = locks(p)
    fur = S.tri(S.shrink(S.swatch("fur"), 2), p, N, 0.62)
    fine = S.tri(S.shrink(S.swatch("coat"), 2), p, N, 0.62)
    hair = fur.mean(1)
    sk = S.tri(S.shrink(S.swatch("troll-skin"), 2), p, N, 0.85)
    lines = S.tri(S.shrink(S.swatch("hide"), 2), p, N, 0.55)
    # ---- how much hair: the shag, then thinning over the arms, back and lower legs
    long = shag(p) * body
    sparse = 0.85 * sm(0.30, 0.0, shag_edge(p)) * body
    arms = (near["arm"] < 0.015) * body
    out = sm(-0.2, 0.7, np.sign(p[:, 0]) * N[:, 0] + 0.5 * N[:, 1])
    sparse = np.maximum(sparse, arms * out * 0.42 * sm(1.10, 1.25, z))
    shin = body * sm(0.72, 0.45, z)
    sparse = np.maximum(sparse, shin * 0.70)
    wisps = np.clip(sparse + 0.55 * n1 + 0.9 * (0.95 - hair) + 0.35 * n2 - 0.42, 0, 1) * (sparse > 0.02)
    wisps = np.where(sm(0.0, 1.0, wisps) > 0, sm(0.0, 0.55, wisps), 0)
    coat = np.maximum(long, 0.80 * wisps)
    hoof = body * sm(0.108, 0.094, z + 0.010 * S.noise(p, 0.05, 15, 1) - 0.012 * sm(-0.1, 0.1, y))
    muz = head * sm(1.06, 0.94, np.linalg.norm((np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1) - (0, -5.02, 3.27)) / (0.365, 0.21, 0.185), axis=1) + 0.05 * S.noise(q, 0.10, 18, 2)) * sm(3.05, 3.08, q[:, 2])
    pl = np.maximum(poll(q), 0.6 * jowl(q)) * head
    weave = np.sin(z * 2 * np.pi / 0.0085) * 0.5 + np.sin((np.arctan2(p[:, 0], -y) * 0.42) * 2 * np.pi / 0.0085) * 0.5
    a = np.arctan2(p[:, 0], -y)
    coil = BULL.curls(np.stack([a * 0.40, 0 * a, z], 1) + 0.006 * n1[:, None], 0.055, 12)[0]
    chase = coil * sm(0.066, 0.052, np.abs(z - 1.305))
    stud = sm(0.016, 0.010, np.hypot(((a * 0.38 + 0.12) % 0.24) - 0.12, z - 1.305))
    scar = np.zeros(len(p))
    for u, v in SCARS:
        u, v = np.array(u), np.array(v)
        t = np.clip((p - u) @ (v - u) / ((v - u) @ (v - u)), 0, 1)
        r = np.linalg.norm((p - u - t[:, None] * (v - u)) * (1, 0.45, 1) + 0.010 * n1[:, None], axis=1)
        scar = np.maximum(scar, sm(0.0125, 0.004, r / (0.45 + 0.55 * np.sin(np.pi * np.clip(t, 0.03, 0.97)))))
    scar *= body * (1 - long)
    st, fold, lid = np.zeros(len(p)), np.zeros(len(p)), np.zeros(len(p))
    if head.any():
        st[head] = face_hair(q[head], np.abs(N[head, 0]))
        fold[head], lid[head] = folds(q[head])
    leg_hair = S.noise(p * (1, 1, 0.16) + 0.02 * S.noise(p, 0.10, 55, 2)[:, None], 0.016, 54, 2) * sm(0.85, 0.6, z)
    relief = (body + head) * (1 - hoof) * (1 - muz) * (0.0030 * hair * (0.35 + coat + 0.6 * pl) + 0.0020 * (1 - coat) * lines.mean(1) + 0.0015 * n2)
    relief = relief + kilt * (0.0007 * weave + 0.0012 * S.noise(p * (1, 1, 0.07), 0.012, 58, 2) + 0.0015 * lines.mean(1)) + belt * (0.0028 * chase + 0.006 * stud) + scar * 0.0035 + tail * 0.004 * hair
    relief = relief + horn * 0.0010 * np.sin(ax * 210 + 5 * n1) * sm(0.42, 0.30, ax) + muz * 0.004 * S.cells(q, 0.05, 17)[0]
    relief = relief + head * (1 - muz) * (1 - pl) * 0.0009 * st - head * 0.0055 * fold + body * (1 - hoof) * 0.0020 * leg_hair
    if ao is None:
        return None, relief
    # ---- skin: brown, warmer where the bones and muscles stand out, dusted and lined
    c = SKIN * (0.62 + 0.38 * np.clip(sk, 0.3, 1.9)) * (0.72 + 0.28 * np.clip(lines, 0.4, 1.7)) * 1.04
    c = c * (1 + 0.16 * n1 + 0.10 * n3)[:, None]
    c = lay(c, c * (1.10, 0.86, 0.76), sm(0.15, 0.75, n3 + 0.6 * n1) * 0.35)
    c = lay(c, c * (0.62, 0.58, 0.58), sm(0.15, 0.8, S.noise(p, 0.10, 44, 3)) * 0.45)
    grain = S.noise(p * (1, 1, 0.30) + 0.03 * S.noise(p, 0.12, 56, 2)[:, None], 0.013, 57, 2)                        # the pen's short strokes on the drawing's skin
    c = c * (1 - 0.30 * sm(0.05, 0.75, grain + 0.5 * n1))[:, None]
    c = lay(c, rgb("#B98C70")[None] * (1 + 0.1 * n2)[:, None], scar * 0.85)
    nip = np.hypot(ax - 0.225, z - 1.745)
    c = lay(c, c * (0.62, 0.45, 0.40), body * (y < -0.15) * sm(0.030, 0.018, nip) * 0.8)
    # ---- hide: dark umber, lighter where the locks catch the light
    lit = np.clip(0.40 + 0.75 * (hair - 1) + 0.35 * (lock - 0.4) + 0.25 * N[:, 2] + 0.25 * n1, 0, 1)
    dk = HIDE * (0.40 + 1.15 * lit)[:, None] * np.array((1.0, 0.98, 0.96))
    dk = lay(dk, rgb("#6A5140") * (0.6 + 0.6 * lit)[:, None], sm(0.35, 0.9, n3 + 0.5 * n1) * 0.30)
    c = lay(c, dk, coat)
    c = lay(c, rgb("#6E543E") * ((0.62 + 0.5 * np.clip(hair, 0.4, 1.7)) * (1 + 0.35 * leg_hair + 0.12 * n1 + 0.25 * sm(0.34, 0.14, z)))[:, None], sm(0.80, 0.52, z) * body * 0.85)
    face = HIDE * (0.95 + 0.30 * st + 0.35 * (np.clip(fine.mean(1), 0.3, 1.8) - 1))[:, None]
    face = lay(face, rgb("#6A5140") * (0.95 + 0.4 * st)[:, None], sm(0.35, 1.0, st + 0.8 * S.noise(q, 0.30, 53, 2)) * 0.35)
    face = face * (1 + 0.20 * S.noise(q, 0.35, 52, 3))[:, None]
    face = lay(face, face * 1.55, lid * 0.6)
    face = face * (1 - 0.62 * np.clip(fold, 0, 1))[:, None]
    bone = head * sm(0.30, 0.10, np.abs(q[:, 0])) * sm(3.5, 3.9, q[:, 2]) * sm(-4.0, -4.3, q[:, 1])
    face = lay(face, face * 1.35, np.maximum(bone, 0) * 0.5)
    c = lay(c, face, head * 1.0)
    c = lay(c, dk, pl)
    qx = np.abs(q[:, 0])
    ear = head * sm(0.60, 0.70, qx) * sm(3.40, 3.5, q[:, 2]) * sm(-3.25, -3.35, q[:, 1]) * sm(-3.95, -3.86, q[:, 1])
    c = lay(c, rgb("#7A5444") * (0.55 + 0.45 * hair)[:, None], ear * sm(-0.1, -0.6, N[:, 1]) * 0.65)
    # ---- muzzle, nostrils, mouth
    c = lay(c, rgb("#7E6351") * (1 + 0.12 * n2 + 0.25 * (S.cells(q, 0.05, 17)[0] - 0.5))[:, None], muz)
    N3 = F.nostril
    deep = np.where(head & (q[:, 1] < -4.6), N3.sample(q), 9)
    c = lay(c, rgb("#1A0F0E")[None], sm(0.020, -0.006, deep))
    up = q[:, 2] - mouth_line(qx)                              # above the line of his mouth, and below it
    face_ = head * sm(-4.40, -4.72, q[:, 1] + 0.06 * n2)
    spot = 1 + 0.16 * n2 + 0.35 * (S.cells(q, 0.05, 17)[0] - 0.5)
    c = lay(c, rgb("#7A604E") * spot[:, None], face_ * sm(-0.01, 0.02, up) * sm(0.25, 0.12, up + 0.05 * n2) * sm(0.10, 0.20, qx) * (deep > 0.02) * 0.9)
    c = lay(c, rgb("#46362D") * spot[:, None], face_ * sm(0.0, 0.02, up) * sm(0.17, 0.12, up) * sm(0.19, 0.13, qx))        # in shadow under the nose, behind the ring
    c = lay(c, rgb("#846C5A") * (0.6 * spot + 0.4 * hair)[:, None], face_ * sm(-0.015, -0.04, up) * sm(-0.23, -0.11, up + 0.06 * n2) * sm(0.33, 0.25, qx))
    c = lay(c, rgb("#140C0B")[None], head * sm(0.034, 0.016, np.abs(up)) * sm(-4.42, -4.60, q[:, 1]))
    # ---- hooves, tail, horns
    c = lay(c, HOOF * (0.85 + 0.30 * S.noise(p * (0.25, 0.25, 3), 0.06, 46, 2))[:, None], hoof)
    rope = SKIN * (0.62, 0.60, 0.58) * (0.55 + 0.45 * hair)[:, None]
    strands = S.noise(p * (1, 1, 0.10), 0.012, 16, 2)
    tuft = sm(0.66, 0.56, z + 0.03 * n1)
    c = lay(c, lay(rope, HIDE * (0.75 + 0.55 * strands + 0.3 * lock)[:, None], tuft), tail)
    hc = HORNC * (1 + 0.10 * S.noise(p * (0.5, 1, 1), 0.03, 47, 3) + 0.03 * np.sin(ax * 210 + 5 * n1) * sm(0.42, 0.30, ax))[:, None]
    along = np.interp(ax + 0.6 * np.clip(z - 2.47, 0, 1), [0.12, 0.20, 0.44, 0.56], [0.40, 0.05, 0.15, 0.88])
    hc = lay(hc, rgb("#4A3A2A")[None], np.maximum(along, 0.92 * sm(2.47, 2.60, z)))
    c0, n0 = BREAK[0], BREAK[1] / np.linalg.norm(BREAK[1])
    raw = horn * (p[:, 0] > 0) * sm(-0.075, -0.045, (p - c0) @ n0 + 0.03 * n2)
    hc = lay(hc, rgb("#7E6A56") * (0.40 + 0.75 * S.cells(p, 0.022, 9)[0])[:, None], raw)
    core = np.linalg.norm(np.cross(p - c0, n0), axis=1)
    hc = lay(hc, rgb("#5A4534")[None], raw * sm(0.024, 0.010, core) * 0.8)
    c = lay(c, hc, horn)
    # ---- kilt and belt
    wool = S.tri(S.shrink(S.swatch("wool"), 2), p, N, 0.34)
    warp = S.noise(p * (1, 1, 0.07), 0.012, 58, 2)
    k = WOOL * (0.86 + 0.14 * np.clip(wool, 0.3, 1.8) + 0.24 * warp[:, None]) * (0.70 + 0.30 * np.clip(lines, 0.4, 1.7)) * (1 + 0.05 * weave + 0.14 * n1 + 0.12 * n3)[:, None] * 0.90
    k = k * (1 - 0.42 * sm(0.010, -0.016, pleat(np.arctan2(p[:, 0], -y), z)) * sm(1.24, 1.05, z))[:, None]                 # dark in the folds
    k = lay(k, k * (0.60, 0.52, 0.50), sm(0.76, 0.56, z + 0.07 * n1) * 0.55)
    k = lay(k, rgb("#6B5743")[None] * (0.8 + 0.3 * wool.mean(1))[:, None], sm(0.68, 0.55, z + 0.10 * n1) * sm(-0.1, 0.6, n2 + n1) * 0.5)
    inside = kilt * ((p[:, 0] * N[:, 0] / 0.45 ** 2 + y * N[:, 1] / 0.33 ** 2) < 0) * (z < 0.86)
    k = lay(k, k * 0.35, inside)
    c = lay(c, k, kilt)
    b = BRONZE * (0.60 + 0.40 * S.tri(S.shrink(S.swatch("armour"), 2), p, N, 0.40)) * (1 + 0.18 * chase + 0.10 * n2)[:, None] * 0.98
    b = lay(b, b * (0.50, 0.49, 0.45), sm(0.1, -0.8, chase) * 0.45 * (np.abs(z - 1.305) < 0.062))
    b = lay(b, b * 1.55, np.maximum(stud, sm(0.010, 0.003, np.abs(np.abs(z - 1.305) - 0.069))) * 0.55)
    b = lay(b, rgb("#5A5A48")[None], sm(0.35, 0.9, n1 + 0.5 * n2) * 0.25)
    c = lay(c, b, belt)
    # ---- shade in the hollows, then the eyes
    s = 0.22 + 0.78 * ao ** 1.25
    c = c * s[:, None] ** np.array((0.85, 1.0, 1.15))
    m = head & (q[:, 1] < -3.7)
    e, _ = S.eye(c[m], q[m], BULL.EYE, EYE_OUT, EYE_NOSE, (0.130, 0.022, 0.050), AMBER * 0.92, rgb("#5A3A26"), (0.040, 0.040), rgb("#120B09"), 0.40, duct=0.55)
    c[m] = e
    return np.clip(c, 0, 1), relief


def face_hair(q, side):
    """-1 to 1: the short hair of his face as strokes, down the nose and fanning out, back and down over the cheeks (bull's units)."""
    w = 0.055 * S.noise(q, 0.30, 60, 2)
    ax = np.abs(q[:, 0])
    down = -0.75 * q[:, 1] - 0.66 * q[:, 2]
    a = S.noise(np.stack([ax + 0.22 * down * sm(0.05, 0.4, ax) + w, down * 0.32, 0 * ax], 1), 0.019, 61, 2) * 0.75
    across, along = 0.80 * q[:, 1] + 0.60 * q[:, 2] + w, 0.60 * q[:, 1] - 0.80 * q[:, 2]
    b = S.noise(np.stack([across, along * 0.20, 0 * ax + 5], 1), 0.019, 62, 2)
    t = sm(0.45, 0.80, side)
    return np.clip(1.35 * (a * (1 - t) + b * t) * (0.55 + 0.9 * np.clip(0.5 + S.noise(q, 0.09, 64, 2), 0, 1)), -1, 1)


EYE_OUT, EYE_NOSE = (0.74, -0.66, 0.12), (0, -0.965, 0.17)


def folds(q):
    """The creases round his eyes and over his nose, 0 to 1 deep, and the heavy upper lid (bull's units)."""
    d = np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1) - BULL.EYE
    o = np.array(EYE_OUT) / np.linalg.norm(EYE_OUT)
    u = np.array(EYE_NOSE) - o * (np.array(EYE_NOSE) @ o)
    u /= np.linalg.norm(u)
    v = np.cross(o, u) * np.sign(np.cross(o, u)[2])
    a, b = d @ u, d @ v
    near = sm(0.34, 0.24, np.abs(d @ o))
    out = np.zeros(len(q))
    for at, bow, half, wide, deep in ((0.078, 0.030, 0.17, 0.016, 1.0), (0.175, 0.050, 0.21, 0.018, 0.45), (0.265, 0.050, 0.17, 0.018, 0.35),      # over the eye
                                      (-0.075, -0.030, 0.16, 0.014, 0.75), (-0.130, -0.055, 0.22, 0.018, 0.70), (-0.205, -0.075, 0.26, 0.018, 0.45)):        # and under it
        t = a / half
        out = np.maximum(out, deep * sm(wide, 0.25 * wide, np.abs(b - at - bow * (1 - t * t) + 0.02 * t)) * sm(1.0, 0.55, np.abs(t)) * near)
    lid = sm(0.018, 0.036, b) * sm(0.105, 0.085, b) * sm(0.15, 0.08, np.abs(a)) * near
    e = np.linalg.norm((np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1) - (0, -5.02, 3.27)) / (0.365, 0.21, 0.185), axis=1) + 0.06 * S.noise(q, 0.12, 63, 2)
    for r_, deep in ((1.22, 0.55), (1.52, 0.40), (1.90, 0.28)):                 # wrinkles behind the nose
        out = np.maximum(out, deep * sm(0.055, 0.015, np.abs(e - r_)) * sm(3.22, 3.36, q[:, 2]))
    return out, lid


def shag_edge(p):
    """0 inside the shag, growing with the distance (about, in metres) below its edge."""
    ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    front = 1.985 - 0.17 * np.exp(-(ax / 0.085) ** 2) - 0.13 * sm(0.30, 0.50, ax)
    back = 1.80 + 0.02 * sm(0, 0.4, ax) - 0.40 * np.exp(-(ax / 0.10) ** 2) - 0.05 * sm(0.35, 0.55, ax)
    return np.clip(front + (back - front) * sm(-0.06, 0.16, y) - z, 0, 9)


# ------------------------------------------------------------------ what is made by hand: nose ring, cuff, two links, tufts of hair
def tube(path, r, sides, closed=True, up=None):
    """A round bar along a path of points: (points, normals, faces)."""
    path = np.array(path, float)
    n = len(path)
    d = np.roll(path, -1, 0) - np.roll(path, 1, 0) if closed else np.gradient(path, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    u = np.cross(d, np.array(up, float))
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(d, u)
    a = np.arange(sides) * 2 * np.pi / sides
    N = u[:, None] * np.cos(a)[None, :, None] + v[:, None] * np.sin(a)[None, :, None]
    P = path[:, None] + r * N
    f = []
    for i in range(n if closed else n - 1):
        for k in range(sides):
            A, B, C, D = i * sides + k, i * sides + (k + 1) % sides, (i + 1) % n * sides + (k + 1) % sides, (i + 1) % n * sides + k
            f += [(A, B, C), (A, C, D)]
    P, N, f = P.reshape(-1, 3), N.reshape(-1, 3), np.array(f)
    fn = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
    return P, N, f if ((fn * N[f].sum(1)).sum(1)).mean() > 0 else f[:, ::-1]


def cuff():
    """A bronze band on the left wrist, forced open at the side: a gap with torn ends."""
    c, ax = V.CUFF[0], V.CUFF[1] / np.linalg.norm(V.CUFF[1])
    u = np.array((1, 0, 0)) - ax * ax[0]
    u /= np.linalg.norm(u)
    v = np.cross(ax, u)
    a = np.radians(np.linspace(-62, 270, 17))                # the gap is in front, to the outside, where it shows
    P, N, f = [], [], []
    tear = {0: (0.012, -0.010), 1: (0.002, 0.004), 15: (-0.004, 0.002), 16: (0.006, -0.014)}
    for i, t in enumerate(a):
        o = u * np.cos(t) * 0.083 + v * np.sin(t) * 0.099 + c
        n = u * np.cos(t) / 0.083 + v * np.sin(t) / 0.099
        n /= np.linalg.norm(n)
        lo, hi = tear.get(i, (0, 0))
        for r, h, m in ((0.0, -0.036 + lo, -n), (0.0, 0.036 + hi, -n), (0.013, 0.036 + hi, n), (0.013, -0.036 + lo, n)):
            P.append(o + n * r + ax * h)
            N.append(m * 0.8 + ax * np.sign(h) * 0.6)
    for i in range(16):
        for k in range(4):
            A, B, C, D = i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k
            f += [(A, B, C), (A, C, D)]
    f += [(0, 2, 1), (0, 3, 2), (64, 65, 66), (64, 66, 67)]
    P, N, f = np.array(P), np.array(N), np.array(f)
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    m = P[f].mean(1)
    fn = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
    flip = (fn[:128] * N[f[:128]].sum(1)).sum(1).mean() < 0
    return P, N, f[:, ::-1] if flip else f


def link(top, r, long, bar, face):
    """One chain link hanging from `top`: an oval of bar, seen flat along `face`."""
    a = np.arange(10) * 2 * np.pi / 10
    side = np.cross((0, 0, 1), face)
    return tube([np.array(top) + side * r * np.cos(t) + np.array((0, 0, 1)) * (np.sin(t) * (r + long) - r - long + bar) for t in a], bar, 5, up=face)


def bronze():
    """[(points, normals, faces, bone)]"""
    s = from_bull((0, -5.06, 3.21))                           # it hangs in front of his mouth, no lower than the line of it, so that the mouth shows
    a = np.radians(np.linspace(150, 390, 17))                 # the ring's ends go up into the nostrils
    ring = tube([s + np.array((0.055 * np.cos(t), -0.037 + 0.024 * (1 + np.sin(t)) + 0.018 * sm(0.12, 0.50, np.sin(t)), 0.050 * np.sin(t))) for t in a], 0.0100, 6, closed=False, up=(0, 1, 0))
    l1, l2 = V.J0[V.IX["link_01"]], V.J0[V.IX["link_02"]]
    return [(*ring, "Head"), (*cuff(), "lowerarm_l"), (*link(l1, 0.024, 0.016, 0.0088, (0, 1, 0)), "link_01"), (*link(l2, 0.024, 0.016, 0.0088, (1, 0, 0)), "link_02")]


TRIM = (256, 128)                                       # the trim's picture: four locks of hair above, bronze in the bottom quarter


def trim_picture():
    w, h = TRIM
    rng = np.random.default_rng(5)
    hh = h * 3 // 4
    A = np.zeros((h, w, 4), np.float32)
    y, x = np.mgrid[0:h, 0:w]
    col = np.zeros((h, w, 3)) + HIDE * 1.15
    for lockn in range(4):
        cx = (lockn + 0.5) * w / 4
        for _ in range(26):
            x0, x1 = cx + rng.uniform(-22, 22), cx + rng.normal(0, 9)
            end = hh * rng.uniform(0.62, 0.97) * (1 - 0.35 * abs(x0 - cx) / 22)
            t = np.clip(y / end, 0, 1)
            mid = x0 + (x1 - x0) * t ** 1.4 + 3 * np.sin(t * 4 + rng.uniform(0, 6)) * t
            wide = 3.4 * (1 - t) ** 0.55 + 0.5
            on = (np.abs(x - mid) < wide) & (y < end)
            tone = HIDE * rng.uniform(0.90, 1.75) * np.array((1.03, 0.98, 0.94))
            col[on] = (tone * (0.80 + 0.35 * (1 - np.abs(x - mid)[on] / wide[on]))[:, None]) * (0.75 + 0.35 * t[on])[:, None]
            A[on, 3] = 1
    metal = y >= hh
    p = np.stack([x * 0.004, y * 0.004, 0 * x], -1).reshape(-1, 3).astype(float)
    n1, n2 = S.noise(p, 0.05, 61, 3).reshape(h, w), S.noise(p * (1, 6, 1), 0.02, 62, 2).reshape(h, w)
    b = BRONZE * (0.92 + 0.22 * n1 + 0.14 * n2)[..., None]
    b = b + (rgb("#5A5A48") - b) * (0.25 * sm(0.3, 0.9, n1))[..., None]
    col[metal] = b[metal]
    A[metal, 3] = 1
    A[..., :3] = np.clip(col, 0, 1)
    return A


def tufts(F, seed=8):
    """Small cut-out locks where the hair ends: along the edge of the shag, the mane's ridge, the brow, the elbows, the fetlocks and the tail."""
    rng = np.random.default_rng(seed)
    out = []

    def add(at, down, long, wide, lift=0.35):
        at = np.array(at, float)[None]
        for _ in range(4):
            at = at - F.grad(at) * np.clip(F.sample(at), -0.05, 0.05)[:, None]
        n = F.grad(at)[0]
        d = np.array(down, float)
        d = d - n * (d @ n)
        d /= np.linalg.norm(d)
        s = np.cross(d, n)
        k = rng.integers(4)
        L, w = long * rng.uniform(0.85, 1.2), wide * rng.uniform(0.85, 1.15)
        o = at[0] - n * 0.010
        P = [o - s * w / 2, o + s * w / 2, o + (d + n * lift) * L * 0.5 - s * w * 0.45, o + (d + n * lift) * L * 0.5 + s * w * 0.45,
             o + (d + n * lift * 0.55) * L - s * w * 0.30, o + (d + n * lift * 0.55) * L + s * w * 0.30]
        u = np.array((k, k + 1)) / 4
        out.append((np.array(P), np.tile(n, (6, 1)), np.array([(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4)]), np.array([(u[i % 2], (i // 2) * 0.375) for i in range(6)]), at[0]))

    def ring(z, a):                                          # a point on him at this height and way round (0 in front)
        d = np.array((np.sin(a), -np.cos(a), 0))
        r = np.linspace(0.62, 0.05, 240)
        q = d * r[:, None] + (0, 0.02, z)
        return q[np.argmax(F.sample(q) < 0)]
    for x in np.linspace(-0.36, 0.36, 11):                   # the bib and the breast
        z = 1.985 - 0.17 * np.exp(-(x / 0.085) ** 2) - 0.13 * sm(0.30, 0.50, abs(x)) + rng.uniform(-0.01, 0.04)
        add(ring(z, np.arcsin(np.clip(x / 0.42, -1, 1)) * 0.8), (0, 0, -1), 0.12, 0.085, 0.2)
    for x in np.linspace(-0.38, 0.38, 11):                   # across the back
        z = 1.80 + 0.02 - 0.40 * np.exp(-(x / 0.10) ** 2) + rng.uniform(0.0, 0.05)
        add(ring(z, np.pi - x * 1.9), (0, 0, -1), 0.13, 0.08, 0.13)
    for z in (1.50, 1.58, 1.67, 1.76, 1.86):                 # down the spine
        for s in (-0.05, 0.05):
            add(ring(z, np.pi - s * 3), (s, 0, -1), 0.13, 0.07, 0.13)
    for x, y, z, l in ((-0.09, -0.17, 2.485, 0.08), (-0.045, -0.195, 2.475, 0.10), (0.0, -0.205, 2.47, 0.11), (0.045, -0.195, 2.475, 0.10), (0.09, -0.17, 2.485, 0.08)):      # the forelock
        add((x, y, z), (x, -0.4, -1), l, 0.07, 0.3)
    for x, y, d in ((-0.12, -0.09, -0.9), (-0.08, -0.13, -0.5), (-0.03, -0.15, -0.2), (0.03, -0.15, 0.3), (0.08, -0.13, 0.5), (0.12, -0.08, 0.9), (-0.09, -0.02, -0.7), (-0.03, 0.0, -0.2), (0.04, -0.01, 0.3),
                    (0.09, -0.02, 0.7), (-0.06, -0.07, -0.4), (0.05, -0.07, 0.5)):    # and the wild top of it
        add((x, y, 2.61), (d, -0.5 if y < -0.05 else 0.6, 0.2), 0.09, 0.055, 0.6)
    for s in (-1, 1):
        for y, z in ((-0.03, 1.80), (0.10, 1.77), (0.23, 1.80)):               # round the upper arm
            add((s * 0.72, y, z), (0, 0, -1), 0.12, 0.09)
        add((s * 0.655, 0.26, 1.53), (0, 0.2, -1), 0.10, 0.07)                 # elbow
        for k in range(8):                                                     # the hair that hangs over the hoof
            a = 2 * np.pi * (k + 0.5) / 8
            u, w = np.sin(a), -np.cos(a)
            add((s * 0.270 + u * 0.12, 0.005 + w * 0.12, 0.150), (u * 0.45, w * 0.45, -1), 0.085, 0.095, 0.25)
        for x, z in ((0.27, 2.355), (0.33, 2.335)):                            # the ears' lower edge
            add((s * x, -0.10, z), (s * 0.5, -0.1, -1), 0.05, 0.05, 0.2)
    T = np.array(TAIL)
    for k, (dx, dy) in enumerate(((0.05, 0), (-0.05, 0), (0, 0.05), (0, -0.05))):
        add(T[6] + (dx, dy, 0.02 * k), (dx, dy, -3), 0.13, 0.08, 0.15)
    return out


def trim(F, co, W):
    """The bronze and the tufts as one mesh: points, normals, uv, faces, weights."""
    P, N, U, f, w, n = [], [], [], [], [], 0
    for p, nn, ff, bone in bronze():
        P.append(p); N.append(nn); f.append(ff + n)
        q = p - p.mean(0)
        U.append(np.stack([(np.arctan2(q[:, 0], q[:, 2]) / (2 * np.pi) + 0.5) * 0.98 + 0.01, 0.80 + 0.17 * (0.5 + 0.5 * np.sin(q[:, 1] * 60 + q[:, 2] * 25))], 1))
        k = np.zeros((len(p), W.shape[1]))
        k[:, V.IX[bone]] = 1
        w.append(k)
        n += len(p)
    for p, nn, ff, uv, at in tufts(F):
        P.append(p); N.append(nn); U.append(uv); f.append(ff + n)
        w.append(np.repeat(W[np.linalg.norm(co - at, axis=1).argmin()][None], 6, 0))
        n += 6
    return tuple(np.concatenate(x) for x in (P, N, U, f, w))


# ------------------------------------------------------------------ the finished file, written straight from the arrays
def write_glb(path, meshes, moves):
    """meshes: [(name, points, normals, uv, faces, weights, {colour, normal, rough, cut})], pictures as (bytes, mime). moves: {name: Move}."""
    G = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0.0)))                          # Blender's axes to glTF's
    buf, views, acc = bytearray(), [], []

    def put(a, target=None):
        while len(buf) % 4:
            buf.append(0)
        views.append({"buffer": 0, "byteOffset": len(buf), "byteLength": len(a)} | ({"target": target} if target else {}))
        buf.extend(a)
        return len(views) - 1

    def add(a, kind, target=None, norm=False, box=False):
        a = np.ascontiguousarray(a)
        t = {"float32": 5126, "uint16": 5123, "uint8": 5121, "int16": 5122}[a.dtype.name]
        d = {"bufferView": put(a.tobytes(), target), "componentType": t, "count": len(a), "type": kind}
        if norm:
            d["normalized"] = True
        if box:
            d["min"], d["max"] = np.atleast_1d(a.min(0)).tolist(), np.atleast_1d(a.max(0)).tolist()
        acc.append(d)
        return len(acc) - 1
    J = V.J0 @ G.T
    nodes = []
    for i, n in enumerate(V.NAMES):
        p = V.PAR[i]
        d = {"name": n, "translation": np.round(J[i] - (J[p] if p >= 0 else 0), 6).tolist()}
        kids = [k for k, q in enumerate(V.PAR) if q == i]
        nodes.append(d | ({"children": kids} if kids else {}))
    ib = np.tile(np.eye(4, dtype=np.float32), (len(J), 1, 1))
    ib[:, 3, :3] = -J                                                           # columns first
    skin = {"name": "minotaur", "joints": list(range(len(J))), "skeleton": 0, "inverseBindMatrices": add(ib.reshape(-1, 16), "MAT4")}
    images, textures, mats, prims = [], [], [], []

    def tex(img):
        images.append({"bufferView": put(img[0]), "mimeType": img[1]})
        textures.append({"source": len(images) - 1, "sampler": 0})
        return {"index": len(textures) - 1}
    for name, co, nn, uv, f, W, m in meshes:
        top = np.argsort(-W, 1, kind="stable")[:, :4]
        w = np.take_along_axis(W, top, 1)
        w = w / w.sum(1, keepdims=True)
        b = np.round(w * 255).astype(int)
        b[:, 0] += 255 - b.sum(1)
        top = np.where(b > 0, top, 0)
        at = {"POSITION": add((co @ G.T).astype(np.float32), "VEC3", 34962, box=True), "NORMAL": add((nn @ G.T).astype(np.float32), "VEC3", 34962),
              "TEXCOORD_0": add(uv.astype(np.float32), "VEC2", 34962), "JOINTS_0": add(top.astype(np.uint8), "VEC4", 34962), "WEIGHTS_0": add(b.astype(np.uint8), "VEC4", 34962, norm=True)}
        mat = {"name": name, "pbrMetallicRoughness": {"baseColorTexture": tex(m["colour"]), "metallicFactor": 0, "roughnessFactor": m["rough"]}}
        if m.get("normal"):
            mat["normalTexture"] = tex(m["normal"])
        if m.get("cut"):
            mat |= {"alphaMode": "MASK", "alphaCutoff": 0.5, "doubleSided": True}
        mats.append(mat)
        prims.append({"attributes": at, "indices": add(f.reshape(-1).astype(np.uint16), "SCALAR", 34963), "material": len(mats) - 1})
    nodes.append({"name": "minotaur", "mesh": 0, "skin": 0})
    anims = []
    for name, mv in moves.items():
        S_, C_ = [], []
        times = add(mv.t.astype(np.float32), "SCALAR", box=True)
        once = add(np.zeros(1, np.float32), "SCALAR", box=True)

        def channel(i, path, v, kind, norm=False):
            still = np.abs(v.astype(float) - v[:1]).max() <= (3 if norm else 1e-5)
            S_.append({"input": once if still else times, "interpolation": "LINEAR", "output": add(v[:1] if still else v, kind, norm=norm)})
            C_.append({"sampler": len(S_) - 1, "target": {"node": i, "path": path}})
        for i, p in enumerate(V.PAR):
            R = mv.G[:, i] if p < 0 else np.swapaxes(mv.G[:, p], -1, -2) @ mv.G[:, i]
            q = V.quat(G @ R @ G.T)
            for k in range(1, len(q)):
                if q[k] @ q[k - 1] < 0:
                    q[k] = -q[k]
            channel(i, "rotation", np.round(q * 32767).astype(np.int16), "VEC4", True)
        channel(V.IX["pelvis"], "translation", (mv.hip @ G.T).astype(np.float32), "VEC3")
        anims.append({"name": name, "samplers": S_, "channels": C_})
    while len(buf) % 4:
        buf.append(0)
    j = {"asset": {"version": "2.0", "generator": "build_minotaur.py"}, "scene": 0, "scenes": [{"nodes": [0, len(nodes) - 1]}], "nodes": nodes, "skins": [skin],
         "meshes": [{"name": "minotaur", "primitives": prims}], "materials": mats, "textures": textures, "images": images, "samplers": [{"magFilter": 9729, "minFilter": 9987}],
         "animations": anims, "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(buf)}]}
    s = json.dumps(j, separators=(",", ":")).encode()
    s += b" " * (-len(s) % 4)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as o:
        o.write(struct.pack("<4sII", b"glTF", 2, 28 + len(s) + len(buf)) + struct.pack("<I4s", len(s), b"JSON") + s + struct.pack("<I4s", len(buf), b"BIN\0") + bytes(buf))


def encode(a, kind="JPEG", quality=76):
    from PIL import Image
    b = io.BytesIO()
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    im.save(b, kind, **({"quality": quality, "optimize": True} if kind == "JPEG" else {"optimize": True}))
    return b.getvalue(), "image/" + kind.lower()


# ------------------------------------------------------------------ from the sculpt to the game
def keep(co):
    """0 to 1: where the triangles should stay when the skin is thinned."""
    q = to_bull(co)
    ax, y, z = np.abs(co[:, 0]), co[:, 1], co[:, 2]
    qa = np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1)
    k = np.full(len(co), 0.30)
    k = np.maximum(k, 0.60 * sm(1.92, 2.02, z) * sm(0.45, 0.30, ax))
    k = np.maximum(k, 0.80 * sm(-3.8, -4.1, q[:, 1]) * (z > 2.0))
    k = np.maximum(k, 0.92 * sm(-4.75, -4.9, q[:, 1]) * (z > 2.0))
    k = np.maximum(k, 0.97 * sm(-4.70, -4.80, q[:, 1]) * (z > 2.0) * sm(0.17, 0.12, np.abs(q[:, 2] - mouth_line(np.abs(q[:, 0])))))
    k = np.maximum(k, 0.86 * (ax > 0.30) * (z > 2.36))
    k = np.maximum(k, 0.98 * ((np.linalg.norm(qa - BULL.EYE, axis=1) < 0.20) | (np.linalg.norm(qa - BULL.NOSTRIL, axis=1) < 0.17)))
    k = np.maximum(k, 0.88 * sm(1.12, 1.05, z) * sm(0.50, 0.53, ax))
    k = np.maximum(k, 0.62 * sm(0.52, 0.40, z) * sm(0.40, 0.30, y))
    k = np.maximum(k, 0.72 * sm(0.17, 0.13, z))
    hem_ = (np.abs(z - 0.60) < 0.05) & (ring_dist(co, 0.46, 0.33, 0) > -0.01)
    return np.maximum(k, 0.55 * hem_)


def group(c, part):
    """0 body, 1 head and horns, 2 hands, 3 kilt and belt, 4 tail and lower legs, 5 the kilt's inside."""
    g = np.zeros(len(c), int)
    g[(part == 1) | (part == 2)] = 1
    g[(np.abs(c[:, 0]) > 0.50) & (c[:, 2] < 1.12) & (part == 0)] = 2
    g[(part == 3) | (part == 4)] = 3
    g[(part == 5) | ((part == 0) & (c[:, 2] < 0.62))] = 4
    return g


SCALE = {0: 1.0, 1: 1.9, 2: 1.25, 3: 0.9, 4: 0.9, 5: 0.35}


def shared(work, n):
    """work(rows) for n rows, a quarter in each of four processes."""
    import multiprocessing
    shared.work = work
    with multiprocessing.get_context("fork").Pool(4) as pool:
        return np.concatenate(pool.map(_quarter, np.array_split(np.arange(n), 4)))


def _quarter(rows):
    return shared.work(rows)


def pictures(F, D, co, f, uv, vn, px, relief=1.0, reach=0.35):
    """The colour and the fine shape, painted from the sculpt on to the thinned skin's flat."""
    R, C, P, N, U, W_ = S.texels(uv, f, co, vn, px)
    nh = D.grad(P, F.h * 0.8)
    lost = ~(np.linalg.norm(nh, axis=1) > 0.5)
    nh[lost] = N[lost]
    flat = np.linalg.norm(N, axis=1) < 0.5                   # a sliver has no direction of its own: take the sculpt's
    N[flat] = nh[flat]
    N[np.linalg.norm(N, axis=1) < 0.5] = (0, 0, 1)
    nh = np.where(((nh * N).sum(1) < 0.1)[:, None], N, nh)
    mask = np.zeros((px, px), bool)
    mask[R, C] = True
    on = P - nh * np.clip(D.sample(P), -0.05, 0.05)[:, None]
    ao = D.ao(on, nh, reach)
    colour = np.zeros((px, px, 3), np.float32)
    colour[R, C] = shared(lambda i: paint(P[i], nh[i], F, ao[i])[0], len(P))
    t = U - N * (U * N).sum(1, keepdims=True)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    b = np.cross(N, t)
    s = 0.0035
    hh = [shared(lambda i: paint(P[i] + d[i] * s, nh[i], F, None)[1], len(P)) for d in (t, -t, b, -b)]
    nn = nh - relief * (t * ((hh[0] - hh[1]) / (2 * s))[:, None] + b * ((hh[2] - hh[3]) / (2 * s))[:, None])
    nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    normal = np.zeros((px, px, 3), np.float32)
    normal[...] = (0.5, 0.5, 1)
    normal[R, C] = S.tangent_map(nn, N, U, W_) * 0.5 + 0.5
    return S.dilate(colour, mask, 10), S.dilate(normal, mask, 10)


def corners(co, vn, W, f, uv):
    """One point for each place and uv, as the file wants them."""
    k = np.concatenate([f.reshape(-1, 1).astype(float), np.round(uv.reshape(-1, 2), 6)], 1)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    v = f.reshape(-1)[first]
    u = uv.reshape(-1, 2)[first] * (1, -1) + (0, 1)
    return co[v], vn[v], u, inv.reshape(-1, 3), W[v]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "staged", "minotaur.glb"))
    ap.add_argument("--work", help="also keep the pictures here")
    ap.add_argument("--h", type=float, default=0.012, help="the sculpt's grid, metres")
    ap.add_argument("--fine", type=float, default=0.009, help="the grid the pictures are taken from")
    ap.add_argument("--tris", type=int, default=6900)
    ap.add_argument("--px", type=int, default=1024)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    import bpy
    t0 = time.time()
    say = lambda *x: print("[%5.1fs]" % (time.time() - t0), *x, flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    F = shape(a.h)
    co, q = F.mesh(1)
    say("sculpt", len(co), "points")
    o = S.new_mesh("minotaur", co, q)
    S.thin(o, a.tris, keep(co))
    co, f = S.arrays(o)
    co = co - F.grad(co) * np.clip(F.sample(co), -0.015, 0.015)[:, None]
    co[:, 2] = np.maximum(co[:, 2], 0)
    o.data.vertices.foreach_set("co", co.ravel())
    o.data.update()
    say("thinned to", len(f), "triangles")
    part, near = parts(F, co)
    W = settle(weigh(co, part, near), f, part, 3)
    mid = co[f].mean(1)
    g = group(mid, parts(F, mid)[0])
    vn = S.vnormals(co, f)
    fn = np.cross(co[f[:, 1]] - co[f[:, 0]], co[f[:, 2]] - co[f[:, 0]])
    g[(g == 3) & (mid[:, 2] < 0.90) & ((fn[:, :2] * mid[:, :2]).sum(1) < 0)] = 5
    uv = S.unwrap(o, g, SCALE, soften=8)
    A, B = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    say("flattened, atlas use %.0f%%" % (50 * np.abs(A[:, 0] * B[:, 1] - A[:, 1] * B[:, 0]).sum()))
    D = shape(a.fine) if a.fine < a.h else F
    colour, normal = pictures(F, D, co, f, uv, vn, a.px)
    say("painted")
    finish(a.out, F, co, f, uv, vn, W, colour, normal, a.work)
    say("wrote", os.path.basename(a.out), os.path.getsize(a.out) // 1024, "KB")


def finish(out, F, co, f, uv, vn, W, colour, normal, work=None):
    P, N, U, tf, tw = trim(F, co, W)
    print(len(f), "+", len(tf), "=", len(f) + len(tf), "triangles")
    c, n, u, ff, w = corners(co, vn, W, f, uv)
    if work:
        from PIL import Image
        os.makedirs(work, exist_ok=True)
        for name, a in (("colour", colour), ("normal", normal), ("trim", trim_picture())):
            Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(work, "minotaur-%s.png" % name))
    write_glb(out, [("hide", c, n, u, ff, w, {"colour": encode(colour), "normal": encode(normal, quality=80), "rough": 0.9}),
                    ("trim", P, N, U, tf, tw, {"colour": encode(trim_picture(), "PNG"), "rough": 0.75, "cut": True})], V.clips())


if __name__ == "__main__":
    main()
