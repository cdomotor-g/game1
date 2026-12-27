"""The donkey, after docs/art/sheets/animal-donkey.png and .md: small, round-bellied, slim in the leg, with a big plain head and long ears.

    <python with bpy> tools/blender/bpy_run.py tools/blender/monsters/build_donkey.py -- [--out FILE] [--work DIR]

The skeleton and every move are the pack donkey's (Quaternius, CC0). Its skull is the horse's (build_horse.py), a little smaller and set on
this neck. Units are the skeleton's. Faces -Y, stands on Z = 0.
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_horse as H  # noqa: E402
import sculpt as S  # noqa: E402
from sculpt import sm, lay, rgb  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
MOVES = ["Idle", "Walk", "Gallop", "Eating", "Death"]
TAIL = [(0, 1.40, 2.66), (0, 1.55, 2.55), (0, 1.64, 2.25), (0, 1.66, 1.85), (0, 1.66, 1.45), (0, 1.67, 1.05)]
CREST = [(-0.98, 2.93), (-1.25, 3.12), (-1.52, 3.33), (-1.78, 3.50), (-1.98, 3.56), (-2.12, 3.54)]
EAR = [(0.185, -1.99, 3.33), (0.235, -2.03, 3.50), (0.285, -2.08, 3.70), (0.325, -2.14, 3.90), (0.350, -2.20, 4.08)]
HEAD = dict(size=0.93, of=(0, -2.87, 4.045), at=(0, -2.38, 3.04))
EYE = None


def shape(h):
    global EYE
    lo, hi = (-1.0, -3.15, -0.12), (1.0, 2.0, 4.25)
    F = S.Field(lo, hi, h)
    F.loft([(0, 1.42, 2.36), (0, 1.18, 2.38), (0, 0.85, 2.33), (0, 0.35, 2.24), (0, -0.15, 2.19), (0, -0.65, 2.22), (0, -1.05, 2.30), (0, -1.35, 2.33)],
           [(0.28, 0.36, 0.36), (0.48, 0.55, 0.50), (0.62, 0.60, 0.64), (0.70, 0.60, 0.76), (0.735, 0.61, 0.80), (0.67, 0.64, 0.72), (0.52, 0.60, 0.56), (0.34, 0.42, 0.40)], 0.07, power=2.1, samples=64)
    F.loft([(0, -0.90, 2.40), (0, -1.20, 2.58), (0, -1.48, 2.80), (0, -1.75, 2.99), (0, -1.98, 3.09)],
           [(0.46, 0.52, 0.56), (0.36, 0.47, 0.50), (0.275, 0.40, 0.42), (0.23, 0.35, 0.37), (0.21, 0.30, 0.31)], 0.24, samples=64)                  # neck
    F.loft([(0, 0.7, 2.76), (0, 1.02, 2.72), (0, 1.30, 2.54)], [(0.26, 0.16), (0.28, 0.18), (0.18, 0.16)], 0.2)                                       # croup
    F.ball((0.37, -0.92, 2.38), (0.24, 0.32, 0.50), 0.16, mirror=True)                                             # shoulder
    F.ball((0.39, -1.00, 1.92), (0.17, 0.23, 0.27), 0.13, mirror=True)
    F.ball((0.20, -1.32, 2.08), (0.19, 0.15, 0.25), 0.14, mirror=True)                                             # breast
    F.ball((0.36, 1.00, 2.34), (0.27, 0.42, 0.52), 0.16, mirror=True)                                              # quarter
    F.ball((0.22, 1.20, 2.20), (0.22, 0.29, 0.48), 0.17, mirror=True)
    F.loft([(0.72, 0.50, 2.55), (0.74, 0.52, 2.15), (0.68, 0.56, 1.82)], [0.04, 0.055, 0.045], 0.18, mode="carve", mirror=True)
    F.loft([(0.63, -1.28, 2.82), (0.62, -1.35, 2.5), (0.56, -1.35, 2.15)], [0.025, 0.04, 0.03], 0.18, mode="carve", mirror=True)
    F.loft([(0.79, -0.56, 2.55), (0.79, -0.55, 2.15), (0.74, -0.56, 1.85)], [0.025, 0.04, 0.03], 0.16, mode="carve", mirror=True)
    # ---- legs
    F.loft([(0.36, -0.96, 2.05), (0.35, -1.03, 1.68), (0.34, -1.04, 1.33), (0.34, -1.05, 1.10), (0.34, -1.06, 0.97), (0.34, -1.02, 0.80), (0.34, -1.00, 0.55), (0.34, -1.00, 0.36), (0.34, -1.05, 0.21)],
           [(0.21, 0.32), (0.18, 0.26), (0.130, 0.165), (0.108, 0.125), (0.122, 0.142), (0.086, 0.102), (0.080, 0.096), (0.103, 0.118), (0.092, 0.100)], 0.08, mirror=True, samples=72)
    F.ball((0.34, -1.11, 0.985), (0.082, 0.055, 0.105), 0.05, mirror=True)
    F.loft([(0.34, 0.94, 2.35), (0.37, 0.97, 1.95), (0.35, 1.15, 1.58), (0.34, 1.35, 1.28), (0.34, 1.46, 1.09), (0.34, 1.44, 0.86), (0.34, 1.45, 0.57), (0.34, 1.46, 0.37), (0.34, 1.39, 0.21)],
           [(0.27, 0.54), (0.27, 0.46), (0.19, 0.29), (0.118, 0.180), (0.115, 0.170), (0.090, 0.112), (0.083, 0.103), (0.105, 0.122), (0.094, 0.102)], 0.08, mirror=True, samples=72)
    F.ball((0.34, 1.59, 1.17), (0.045, 0.05, 0.10), 0.055, mirror=True)
    for y in (-1.08, 1.35):
        F.loft([(0.34, y + 0.02, 0.20), (0.34, y - 0.02, 0.10), (0.34, y - 0.04, 0.0)], [(0.105, 0.115), (0.122, 0.142), (0.135, 0.165)], 0.010, power=2.2, mirror=True)
    # ---- head
    q = S.Placed(F, **HEAD)
    H.skull(q, ears=False)
    EYE = q.out(H.EYE)
    F.horse = q
    out = np.array((0.75, -0.62, 0.05))
    F.loft(EAR, [(0.085, 0.080), (0.120, 0.085), (0.132, 0.075), (0.098, 0.050), (0.018, 0.016)], 0.05, side=(1, 0.10, -0.2), mirror=True, up=(0, 1, 0), samples=56)
    c = np.array((0.012, -0.075, 0.005))
    F.loft([np.array(e) + c for e in EAR[1:]] + [np.array(EAR[4]) + c * 0.6 - (0, 0, 0.03)], [(0.055, 0.050), (0.092, 0.062), (0.066, 0.045), (0.012, 0.016), (0.004, 0.004)], 0.025, side=(1, 0.10, -0.2),
           mode="carve", mirror=True, up=(0, 1, 0), samples=56)
    # ---- the brush of the mane, the tail with its tuft
    M = S.Field(lo, hi, h)
    M.loft([(0, y, z) for y, z in CREST], [(0.035, 0.10), (0.045, 0.17), (0.050, 0.19), (0.050, 0.19), (0.048, 0.18), (0.03, 0.12)], 0.02, power=2.6, samples=72)
    T = S.Field(lo, hi, h)
    T.loft(TAIL, [(0.085, 0.08), (0.070, 0.065), (0.055, 0.052), (0.075, 0.066), (0.105, 0.088), (0.03, 0.025)], 0.03, samples=72)
    p, i = S.grid(M, 0.2)
    d = M.d.reshape(-1)
    d[i] += (0.040 * S.hairs(p, 0.07, 6, 21, (0, -0.55, 0.85)) + 0.02 * np.sin(p[:, 1] * 38 + 5 * S.noise(p, 0.3, 3, 2))).astype(np.float32)
    M.d = d.reshape(M.d.shape)
    p, i = S.grid(T, 0.2)
    d = T.d.reshape(-1)
    d[i] += (0.020 * S.hairs(p, 0.07, 14, 22) * sm(2.0, 1.7, p[:, 2])).astype(np.float32)
    T.d = d.reshape(T.d.shape)
    p, i = S.grid(F, 0.2)
    d = F.d.reshape(-1)
    d[i] -= (0.012 * S.noise(p, 0.45, 4, 2) * sm(-1.9, -1.6, p[:, 1])).astype(np.float32)
    F.d = d.reshape(F.d.shape)
    F.mane, F.tail = M, T
    S.melt(F, M, 0.02)
    S.melt(F, T, 0.05)
    F.d = np.maximum(F.d, -F.points()[2][None, None, :])
    return F


q_ = H.q_


def in_ear(co):
    at, off = S.along(q_(co), EAR)
    return (off < 0.19) & (co[:, 2] > 3.36 + 0.25 * sm(0.14, 0.05, np.abs(co[:, 0]))), at / 4


def keep(co):
    ax, y, z = q_(co).T
    k = np.full(len(co), 0.32)
    k = np.maximum(k, 0.64 * sm(1.2, 1.05, z))
    k = np.maximum(k, 0.60 * sm(1.52, 1.58, y))
    k = np.maximum(k, 0.76 * sm(-1.95, -2.15, y))
    k = np.maximum(k, 0.90 * in_ear(co)[0])
    k = np.maximum(k, 0.86 * sm(-2.62, -2.74, y))
    k = np.maximum(k, 0.72 * (ax < 0.07) * (y < -0.95) * (z > 2.95) * (y > -2.2))
    k = np.maximum(k, 1.0 * (np.linalg.norm(q_(co) - S.Placed(None_(), **HEAD).out(H.NOSTRIL), axis=1) < 0.085))
    return np.maximum(k, 1.0 * (np.linalg.norm(q_(co) - EYE, axis=1) < 0.12))


class None_:
    h = 1.0


def group(c):
    g = np.zeros(len(c), int)
    g[(c[:, 1] < -1.92) & (c[:, 2] > 2.0)] = 1
    g[c[:, 2] < 1.1] = 2
    g[c[:, 1] > 1.56] = 0
    return g


GREY, DEEP, LIT = rgb("#7E7467"), rgb("#5A5146"), rgb("#9C9182")
PALE, DARK, LEG = rgb("#CBC4B7"), rgb("#2E2A26"), rgb("#A79E91")


def paint(P, N, F, ao):
    p = P.astype(np.float64)
    ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    sw = S.shrink(S.swatch("coat"), 2)
    c = S.tri(sw, p, N, 1.35, turn=0.18)
    c = lay(c, np.clip(1 + 1.3 * (S.tri(sw, p, N, 0.85, turn=0.35) - 1), 0.4, 1.7), sm(-1.95, -2.15, y))
    hair = c.mean(1)
    long = S.hairs(p, 0.026, 14, 31)
    ear, et = in_ear(p)
    mane = sm(0.030, 0.006, F.mane.sample(p) - 0.02 * np.clip(long, 0, 1)) * (z > 2.7) * (1 - ear * sm(0.07, 0.10, ax))
    tail = sm(0.03, 0.0, F.tail.sample(p)) * sm(1.46, 1.56, y)
    tuft = tail * sm(2.05, 1.65, z + 0.15 * long)
    hoof = sm(0.165, 0.140, z + 0.010 * S.noise(p, 0.1, 15, 1))
    hq = F.horse.back(p)
    hq2 = np.stack([np.abs(hq[:, 0]), hq[:, 1], hq[:, 2]], 1)
    relief = (1 - hoof) * (0.016 * hair + 0.016 * long * np.maximum(mane, tail)) + 0.008 * long * ear
    if ao is None:
        return None, relief
    n1, n2, n3 = S.noise(p, 0.35, 41, 3), S.noise(p, 0.10, 42, 2), S.noise(p, 0.8, 43, 3)
    col = S.tone(0.45 + 0.28 * N[:, 2] + 0.30 * n3 + 1.0 * (hair - 1), DEEP, GREY, LIT)
    soft = lambda e: 0.35 + 0.65 * c * e
    col = col * soft(1)
    # paler legs, a pale belly with a soft edge, pale inside the legs and at the breast
    legs = np.where(y < 0, sm(1.75, 1.25, z + 0.12 * n1), sm(1.85, 1.40, z + 0.12 * n1))
    col = lay(col, LEG * soft(1) * (0.95 + 0.10 * n2)[:, None], legs * 0.85)
    inner = sm(-0.15, -0.55, N[:, 0] * np.sign(p[:, 0])) * sm(1.95, 1.7, z) * (ax < 0.5)
    pale = np.maximum(sm(1.90, 1.68, z + 0.10 * n1 + 0.05 * long + 0.10 * np.abs(y)) * sm(-0.95, -0.7, y) * sm(1.15, 0.8, y), inner)
    pale = np.maximum(pale, 0.7 * sm(0.42, 0.10, np.hypot(ax / 1.1, (z - 2.05) / 1.3) + 0.1 * n1) * sm(-1.15, -1.3, y) * (z < 2.6))
    pale = np.maximum(pale, 0.6 * sm(0.24, 0.05, np.hypot((y + 1.98) / 0.6, (z - 2.75) / 1.2) + 0.06 * n1))
    muzzle = sm(-3.02, -3.17, hq[:, 1] + 0.10 * (hq[:, 2] - 3.4) + 0.05 * n1 + 0.02 * long)
    at = hq2 - H.EYE
    ring = sm(0.215, 0.125, np.sqrt((at[:, 1] * 0.95) ** 2 + (at[:, 2] * 1.25) ** 2 + (at[:, 0] * 0.8) ** 2) + 0.03 * n1) * (y < -2.1)
    pale = np.maximum(pale, np.maximum(muzzle, ring * 0.85))
    col = lay(col, PALE * soft(1) * (0.97 + 0.06 * n2)[:, None], pale * 0.92)
    snout = sm(0.17, 0.05, np.linalg.norm((hq2 - (0.06, -3.47, 3.38)) / (1.4, 1, 1.5), axis=1) + 0.03 * n1)
    col = lay(col, rgb("#8C8279") * soft(1), snout * 0.55)
    # the dark stripe down the back and the cross over the shoulders
    top = np.interp(y, [-1.1, 0, 1.0, 1.5], [2.7, 2.6, 2.6, 2.3])
    stripe = sm(0.062, 0.030, ax + 0.014 * long + 0.012 * n2) * (z > top) * sm(-1.2, -0.9, y + 0) * (1 - mane)
    t = np.clip((2.90 - z) / 0.95, 0, 1)
    cross = sm(0.058, 0.026, np.abs(y + 0.86 + 0.13 * t) / np.maximum(1.15 - 0.75 * t, 0.2) + 0.012 * long + 0.010 * n2) * sm(1.0, 0.8, t + 0.08 * n1) * (z > 1.9) * (ax > 0.02)
    col = lay(col, DARK * soft(1), np.maximum(stripe, cross) * 0.90)
    # ears: dark at the rims and the tips, pale fur within
    front = sm(0.0, 0.35, -N[:, 1])
    rim = np.maximum(sm(0.80, 0.93, et + 0.05 * n2), 0)
    col = lay(col, PALE * (0.72 + 0.25 * long + 0.1 * n2)[:, None], ear * front * sm(0.0, 0.2, et) * 0.75)
    col = lay(col, DARK[None] * (1 + 0.3 * long)[:, None], ear * rim * 0.9)
    lock = DARK * (1.05 + 0.55 * np.clip(long, -0.6, 1) + 0.35 * N[:, 2])[:, None]
    col = lay(col, lock, np.maximum(mane, tuft))
    col = lay(col, rgb("#3E3933") * (1 + 0.14 * S.noise(p * (0.3, 0.3, 3), 0.10, 46, 2) + 0.10 * np.sin(z * 110))[:, None], hoof)
    deep = F.nostril_at(p)
    col = lay(col, col * 0.62, sm(0.035, 0.010, deep) * (hq[:, 1] < -3.2))
    col = lay(col, rgb("#1A1412")[None], sm(0.012, -0.004, deep) * (hq[:, 1] < -3.2))
    _, off = S.along(hq2, H.MOUTH)
    col = lay(col, rgb("#2A211C")[None], sm(0.015, 0.003, off) * 0.62)
    a = 0.30 + 0.70 * ao
    col = col * a[:, None] ** np.array((0.88, 1.0, 1.12)) * 0.97
    col, _ = S.eye(col, hq, H.EYE, H.OUT, H.NOSE, (0.092, 0.045, 0.036), rgb("#28180B"), rgb("#4A3626"), (0.040, 0.022), rgb("#1F1713"), 0.5, duct=0.5)
    return col, relief


def fix(W, co, names):
    ax, y, z = q_(co).T
    neck = [(0, -0.84, 2.19), (0, -1.18, 2.35), (0, -1.42, 2.62), (0, -1.66, 2.85), (0, -1.96, 3.03), (0, -2.22, 3.14)]
    W = S.chain(W, co, names, sm(-0.85, -1.42, y - 0.55 * (z - 2.55)) * sm(1.92, 2.25, z), ["Torso2", "Torso3", "Neck1", "Neck2", "Neck3", "Head"], neck)
    G = np.zeros_like(W)
    G[:, names.index("Head")] = 1
    w = sm(-1.95, -2.15, y - 0.25 * (z - 3.0))[:, None]
    W = W * (1 - w) + G * w
    ear, _ = in_ear(co)
    for s, n in ((1, "L"), (-1, "R")):
        e = ear * (co[:, 0] * s > 0) * sm(3.38, 3.55, z)
        W = S.chain(W, co, names, e, ["Head", "Ear1." + n, "Ear2." + n, "Ear3." + n], [(x * s, yy, zz) for x, yy, zz in EAR[:4]])
    tails = [k for k, n in enumerate(names) if n.startswith("Tail")]
    W[:, names.index("Back")] += W[:, tails].sum(1)
    W[:, tails] = 0
    _, off = S.along(co, TAIL)
    on = sm(0.20, 0.14, off) * sm(1.42, 1.56, y)
    return S.chain(W, co, names, on, ["Back", "Tail2", "Tail3", "Tail4", "Tail5", "Tail6", "Tail7"],
                   [(0, 1.40, 2.66), (0, 1.52, 2.56), (0, 1.61, 2.30), (0, 1.65, 2.05), (0, 1.66, 1.82), (0, 1.66, 1.55), (0, 1.67, 1.2)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "staged", "animal-donkey.glb"))
    ap.add_argument("--work")
    ap.add_argument("--h", type=float, default=0.018)
    ap.add_argument("--tris", type=int, default=7800)
    ap.add_argument("--px", type=int, default=1024, help="picture size; 512 for a quick look")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    F = shape(a.h)
    F.nostril_at = lambda p: F.horse.nostril.sample(F.horse.back(p))
    arm, src = S.load_pack(os.path.join(ROOT, "assets/models/quaternius-animals/glTF/Donkey.gltf"), "Donkey", MOVES)
    S.build("donkey", F, arm, src, a.out, target=a.tris, keep=keep, group=group, scale={0: 1.0, 1: 2.0, 2: 1.2}, paint=paint, fix=fix, work=a.work,
            reach=0.75, size=a.px, nsize=a.px)


if __name__ == "__main__":
    main()
