"""The pig, after docs/art/sheets/animal-pig.png and .md: a long, heavy sow with a low belly, big thin ears and a flat round snout.

    <python with bpy> tools/blender/bpy_run.py tools/blender/monsters/build_pig.py -- [--out FILE] [--work DIR]

The skeleton and every move are the pack pig's (Quaternius, CC0). Units are the skeleton's. Faces -Y, stands on Z = 0.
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
EYE = np.array((0.70, -4.05, 3.80))
OUT, NOSE = (0.84, -0.48, 0.22), (-0.35, -0.85, -0.30)
SNOUT = np.array((0, -5.42, 3.04))
FACE = np.array((0, -0.985, 0.17))                                  # the way the flat of the snout looks
EAR = [(0.60, -3.36, 4.05), (0.80, -3.38, 4.36), (1.00, -3.46, 4.68), (1.17, -3.58, 4.96), (1.27, -3.70, 5.14)]
BROAD = (0.72, 0.30, -0.62)                                         # the way an ear is wide
MOUTH = [(0, -5.20, 2.690), (0.20, -5.16, 2.690), (0.36, -5.00, 2.695), (0.47, -4.75, 2.70), (0.56, -4.48, 2.705)]
TEATS = [(0.27, y) for y in (-1.15, -0.45, 0.25, 0.95, 1.6)]
CURL = [(0, 3.55, 4.02), (0.0, 3.86, 4.02), (0.02, 4.14, 3.92), (0.07, 4.37, 4.08), (0.09, 4.33, 4.38), (0.05, 4.07, 4.47), (-0.03, 3.90, 4.26), (-0.12, 4.00, 4.03), (-0.17, 4.18, 3.90)]


def front(F, x, z):
    y = np.append(np.linspace(-5.9, -3.0, 900), -3.0)
    return y[np.argmax(np.append(F.sample(np.stack([np.full(900, float(x)), y[:900], np.full(900, float(z))], 1)) < 0, True))]


def shape(h):
    global EYE, MOUTH
    lo, hi = (-1.75, -5.85, -0.15), (1.75, 4.65, 5.45)
    F = S.Field(lo, hi, h)
    F.loft([(0, 3.22, 3.28), (0, 2.95, 3.26), (0, 2.45, 3.18), (0, 1.6, 3.06), (0, 0.5, 2.98), (0, -0.6, 2.98), (0, -1.6, 3.05), (0, -2.5, 3.18), (0, -3.15, 3.30)],
           [(0.86, 0.92, 0.86), (1.12, 1.18, 1.06), (1.33, 1.46, 1.30), (1.45, 1.70, 1.58), (1.52, 1.82, 1.74), (1.50, 1.80, 1.70), (1.36, 1.66, 1.42), (1.16, 1.36, 1.12), (0.96, 1.05, 0.98)],
           0.10, power=2.15, samples=72)
    F.ball((0.70, 2.82, 2.70), (0.66, 0.98, 1.40), 0.34, mirror=True)                                             # ham
    F.ball((0.86, -1.75, 2.75), (0.52, 0.72, 1.05), 0.28, mirror=True)                                            # shoulder
    F.loft([(0, 3.70, 3.4), (0, 3.68, 2.9), (0, 3.45, 2.2)], [0.02, 0.06, 0.08], 0.22, mode="carve")               # between the hams
    F.loft([(1.55, 1.55, 3.3), (1.55, 1.60, 2.7), (1.45, 1.70, 2.1)], [0.06, 0.09, 0.08], 0.30, mode="carve", mirror=True)    # flank
    F.loft([(1.50, -2.55, 4.0), (1.42, -2.65, 3.3), (1.25, -2.6, 2.6)], [0.05, 0.08, 0.07], 0.30, mode="carve", mirror=True)  # before the shoulder
    F.loft([(1.62, -1.0, 3.4), (1.62, -1.0, 2.7), (1.50, -1.05, 2.0)], [0.04, 0.06, 0.05], 0.25, mode="carve", mirror=True)   # behind it
    j = int((1.9 - lo[1]) / h)                                                                                       # even out the joins of the hams
    for _ in range(int(0.10 / h) * 4):
        d = F.d[:, j:]
        m = d.copy()
        m[1:-1, 1:-1, 1:-1] = (d[2:, 1:-1, 1:-1] + d[:-2, 1:-1, 1:-1] + d[1:-1, 2:, 1:-1] + d[1:-1, :-2, 1:-1] + d[1:-1, 1:-1, 2:] + d[1:-1, 1:-1, :-2]) / 6
        F.d[:, j:] = m
    # ---- legs
    F.loft([(0.95, -1.75, 2.45), (1.00, -1.85, 1.90), (1.03, -1.93, 1.40), (1.04, -1.98, 0.95), (1.05, -1.95, 0.60), (1.05, -1.98, 0.32)],
           [(0.52, 0.70), (0.44, 0.56), (0.335, 0.40), (0.265, 0.300), (0.235, 0.265), (0.265, 0.290)], 0.16, mirror=True, samples=64)
    F.loft([(0.92, 2.60, 2.60), (0.98, 2.70, 2.05), (1.02, 3.00, 1.60), (1.05, 3.20, 1.22), (1.06, 3.16, 0.85), (1.07, 3.02, 0.55), (1.07, 2.95, 0.32)],
           [(0.58, 0.95), (0.52, 0.80), (0.37, 0.50), (0.275, 0.345), (0.240, 0.275), (0.235, 0.265), (0.265, 0.290)], 0.16, mirror=True, samples=64)
    F.ball((1.05, 3.44, 1.36), (0.12, 0.10, 0.18), 0.12, mirror=True)
    for x, y in ((1.05, -2.02), (1.07, 2.90)):
        for s in (-1, 1):                                                                                          # cloven trotters
            F.loft([(x + 0.10 * s, y + 0.05, 0.40), (x + 0.125 * s, y - 0.07, 0.20), (x + 0.115 * s, y - 0.17, 0.0)], [(0.135, 0.20), (0.125, 0.23), (0.115, 0.26)], 0.018, power=2.3, mirror=True)
            F.ball((x + 0.15 * s, y + 0.30, 0.38), (0.065, 0.065, 0.12), 0.03, mirror=True)
        F.loft([(x, y - 0.45, 0.02), (x, y - 0.30, 0.16), (x, y - 0.24, 0.34)], [0.022, 0.026, 0.010], 0.03, mode="carve", mirror=True)
    # ---- the head: a wedge with full cheeks
    F.loft([(0, -2.95, 3.40), (0, -3.45, 3.50), (0, -3.90, 3.44), (0, -4.30, 3.28), (0, -4.70, 3.13), (0, -5.05, 3.05), (0, -5.30, 3.04)],
           [(0.92, 1.02, 0.95), (0.90, 0.99, 0.95), (0.81, 0.96, 0.88), (0.65, 0.84, 0.72), (0.50, 0.58, 0.52), (0.415, 0.39, 0.41), (0.39, 0.330, 0.35)], 0.14, power=2.2, samples=72)
    F.ball((0.52, -3.72, 3.05), (0.44, 0.62, 0.56), 0.18, mirror=True)                                            # cheek
    F.loft([(0, -3.25, 2.55), (0, -3.8, 2.50), (0, -4.4, 2.54), (0, -4.85, 2.60), (0, -5.10, 2.63)], [(0.62, 0.34), (0.60, 0.30), (0.50, 0.24), (0.37, 0.18), (0.25, 0.11)], 0.20)       # jaw
    F.loft([(0.60, -4.22, 3.42), (0.66, -4.02, 3.44), (0.78, -3.78, 3.46)], [0.012, 0.022, 0.012], 0.14, mode="carve", mirror=True)     # the bag under the eye
    EYE = S.on_skin(F, -4.05, 3.80, 0.1, 1.3)
    F.ball(EYE + (0.06, -0.02, 0), (0.06, 0.13, 0.085), 0.09, mode="carve", mirror=True)
    EYE = S.on_skin(F, -4.05, 3.80, 0.1, 1.3)
    F.ball(EYE - np.array(OUT) * 0.082, 0.100, 0.035, mirror=True)
    F.loft([EYE + (0.02, 0.22, 0.05), EYE + (0.035, 0.08, 0.135), EYE + (-0.01, -0.08, 0.13), EYE + (-0.10, -0.19, 0.05)], [0.018, 0.042, 0.040, 0.016], 0.10, mirror=True)
    EYE = S.on_skin(F, -4.05, 3.80, 0.1, 1.3)
    # ---- the snout: a flat round pad with a rolled rim
    up = np.cross(FACE, (1, 0, 0))
    up *= np.sign(up[2])
    F.loft([SNOUT - FACE * 0.20, SNOUT - FACE * 0.10, SNOUT, SNOUT + FACE * 0.075], [(0.385, 0.330), (0.415, 0.355), (0.425, 0.362), (0.385, 0.325)], 0.028, power=2.2)
    g, i = S.grid(F, 0.4)
    at = (g - SNOUT) @ FACE
    d = F.d.reshape(-1)
    near = (g[:, 1] < -5.0) & (g[:, 2] > 2.6)
    q = np.hypot(g[:, 0] / 0.36, (g[:, 2] - SNOUT[2]) / 0.30)
    flat = at - 0.05 - 0.018 * np.clip(q, 0, 1.2) ** 4                                                              # a shallow dish inside the rim
    d[i[near]] = S.smax(d[i[near]], flat[near], 0.05).astype(np.float32)
    F.d = d.reshape(F.d.shape)
    F.nose = S.Field([-0.6, -5.8, 2.5], [0.6, -5.0, 3.6], h)
    for G, m, k in ((F.nose, "add", 0.01), (F, "carve", 0.03)):
        G.loft([SNOUT + FACE * 0.16 + (0.150, 0, 0.005), SNOUT - FACE * 0.02 + (0.160, 0, 0.02)], [(0.062, 0.088), (0.060, 0.085)], k, mode=m, mirror=True)
    MOUTH = [(x, front(F, x, z), z) for x, _, z in MOUTH[:2]] + [tuple(S.on_skin(F, y, z, 0.05, 1.2)) for _, y, z in MOUTH[2:]]
    F.loft(MOUTH, [0.010, 0.012, 0.012, 0.010, 0.003], 0.045, mode="carve", mirror=True)
    # ---- ears
    F.loft(EAR, [(0.29, 0.105), (0.42, 0.078), (0.43, 0.066), (0.29, 0.055), (0.05, 0.035)], 0.07, side=BROAD, mirror=True, up=(0, 1, 0), samples=56)
    c = np.array((0.0, -0.10, 0.02))
    F.loft([np.array(e) + c for e in EAR], [(0.12, 0.060), (0.28, 0.085), (0.31, 0.070), (0.19, 0.050), (0.02, 0.02)], 0.04, side=BROAD, mode="carve", mirror=True, up=(0, 1, 0), samples=56)
    # ---- teats, tail
    for x, y in TEATS:
        zz = np.linspace(0.6, 3.0, 600)
        z = zz[np.argmax(F.sample(np.stack([np.full(600, x), np.full(600, y), zz], 1)) < 0)]
        F.loft([(x, y, z + 0.08), (x + 0.01, y, z - 0.03), (x + 0.015, y, z - 0.13)], [0.085, 0.060, 0.040], 0.06, mirror=True, samples=16)
    F.loft(CURL, [0.17, 0.125, 0.098, 0.088, 0.080, 0.074, 0.066, 0.058, 0.036], 0.08, samples=110)
    p, i = S.grid(F, 0.3)
    d = F.d.reshape(-1)
    fold = np.sin(p[:, 1] * 9 + 2.5 * p[:, 2] + 3 * S.noise(p, 1.2, 6, 2)) * sm(-2.2, -2.6, p[:, 1]) * sm(-3.6, -3.1, p[:, 1])
    d[i] -= (0.030 * S.noise(p, 0.9, 4, 3) * sm(-3.6, -3.0, p[:, 1]) + 0.012 * fold).astype(np.float32)
    F.d = d.reshape(F.d.shape)
    F.d = np.maximum(F.d, -F.points()[2][None, None, :])
    return F


def q_(co):
    return np.stack([np.abs(co[:, 0]), co[:, 1], co[:, 2]], 1)


def in_ear(co):
    at, off = S.along(q_(co), EAR)
    return sm(0.44, 0.36, off) * sm(0.10, 0.45, at) * (co[:, 1] < -3.0) * (co[:, 1] > -4.05), at / 4


def in_tail(co):
    at, off = S.along(co, CURL)
    return sm(0.20, 0.13, off) * sm(0.55, 1.1, at)


def keep(co):
    ax, y, z = q_(co).T
    k = np.full(len(co), 0.24)
    k = np.maximum(k, 0.62 * sm(1.3, 1.0, z))
    k = np.maximum(k, 0.72 * in_tail(co))
    k = np.maximum(k, 0.68 * sm(-3.5, -3.9, y))
    k = np.maximum(k, 0.80 * in_ear(co)[0])
    k = np.maximum(k, 0.92 * sm(-5.05, -5.2, y) * (z > 2.6))
    k = np.maximum(k, 0.60 * (z < 1.36) * (np.abs(y - 0.2) < 1.7) * (ax < 0.45))
    return np.maximum(k, 1.0 * (np.linalg.norm(q_(co) - EYE, axis=1) < 0.20))


def group(c):
    g = np.zeros(len(c), int)
    g[(c[:, 1] < -3.25)] = 1
    g[(c[:, 2] < 1.15) & (np.abs(c[:, 0]) > 0.6)] = 2
    return g


SKIN, DEEP, LIT = rgb("#C19D8D"), rgb("#A47B6D"), rgb("#D9B8A7")
FLUSH, PALE, MUD = rgb("#B58677"), rgb("#E9D8C4"), rgb("#6B5B48")


def paint(P, N, F, ao):
    p = P.astype(np.float64)
    ax, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    c = S.tri(S.shrink(S.swatch("hide"), 2), p, N, 2.6)
    c = lay(c, S.tri(S.shrink(S.swatch("hide"), 2), p, N, 1.5), sm(-3.3, -3.7, y))
    c = 1 + 0.38 * (c - 1)                                             # skin, not fur: the grain barely shows
    hair = S.tri(S.shrink(S.swatch("coat"), 2), p, N, 2.0, turn=0.5).mean(1)
    fine = S.hairs(p, 0.024, 16, 31, (0, 0.80, -0.60))
    ridge = sm(0.30, 0.05, ax + 0.06 * fine) * sm(0.45, 0.8, N[:, 2]) * sm(-3.6, -3.0, y) * sm(3.4, 2.4, y)
    ear, et = in_ear(p)
    at = (p - SNOUT) @ FACE
    pad = sm(-0.16, -0.10, at) * (y < -5.0) * (z > 2.62)
    hoof = sm(0.30, 0.25, z + 0.03 * S.noise(p, 0.2, 15, 2))
    relief = (1 - pad) * (1 - hoof) * (0.022 * c.mean(1) + 0.004 * hair + 0.008 * np.clip(fine, 0, 1) * (1 + 1.5 * ridge)) + pad * 0.010 * S.noise(p, 0.06, 8, 2)
    if ao is None:
        return None, relief
    n1, n2, n3 = S.noise(p, 0.8, 41, 3), S.noise(p, 0.20, 42, 2), S.noise(p, 1.7, 43, 3)
    col = S.tone(0.50 + 0.26 * N[:, 2] + 0.30 * n3 + 0.8 * (c.mean(1) - 1), DEEP, SKIN, LIT) * (0.45 + 0.55 * c)
    # the blood shows where the skin is thin: the belly, the folds, the ears, round the snout and the eyes
    flush = 0.55 * sm(2.0, 1.4, z + 0.25 * n1) * sm(0.05, -0.5, N[:, 2])
    flush = np.maximum(flush, 0.65 * ear * sm(-0.1, 0.5, -N[:, 1]))
    flush = np.maximum(flush, 0.45 * sm(-4.5, -5.1, y + 0.1 * n1))
    flush = np.maximum(flush, 0.50 * sm(0.36, 0.16, np.linalg.norm(q_(p) - EYE, axis=1) + 0.05 * n1))
    flush = np.maximum(flush, 0.35 * sm(0.4, 0.9, n1))
    col = lay(col, FLUSH * (0.45 + 0.55 * c), flush)
    col = lay(col, col * 0.90, ear * sm(0.1, 0.5, N[:, 1]) * 0.4)
    # pale bristles, thin all over and thick along the back
    b = sm(0.18, 0.55, fine + 0.1 * (hair - 1) + 0.25 * n2) * (1 - pad) * (1 - ear * 0.6)
    col = lay(col, PALE[None] * (0.88 + 0.16 * n2)[:, None], b * (0.20 + 0.08 * (y < -3.3) * (z > 3.0)))
    col = lay(col, PALE[None] * (0.72 + 0.30 * fine)[:, None], ridge * (0.45 + 0.35 * b))
    # the wet pink pad
    col = lay(col, rgb("#AF8175")[None] * (1.0 + 0.10 * n2 + 0.10 * N[:, 2])[:, None], pad * 0.85)
    # dried mud to the ankle, splashed higher in places
    wet = z + 0.34 * n1 + 0.16 * n2
    mud = np.maximum(sm(0.85, 0.50, wet), 0.75 * sm(0.30, 0.55, n2 + 0.3 * n1) * sm(1.55, 1.0, z)) * (ax > 0.55)
    crack = 1 - 0.35 * sm(0.10, 0.02, np.abs(S.noise(p, 0.12, 47, 2)))
    col = lay(col, MUD[None] * (crack * (1.0 + 0.22 * n2 + 0.15 * n3))[:, None], mud * 0.80)
    col = lay(col, rgb("#4B4138")[None] * (1 + 0.25 * n2)[:, None], hoof * 0.85)
    deep = F.nose.sample(p)
    col = lay(col, rgb("#2A1613")[None], sm(0.012, -0.008, deep) * (y < -5.2))
    _, off = S.along(q_(p), MOUTH)
    col = lay(col, rgb("#5C332B")[None], sm(0.030, 0.006, off) * 0.70)
    a = 0.30 + 0.70 * ao
    col = col * a[:, None] ** np.array((0.80, 1.05, 1.15)) * 0.97
    col, _ = S.eye(col, p, EYE, OUT, NOSE, (0.108, 0.050, 0.040), rgb("#2A1A10"), rgb("#8A6A58"), (0.044, 0.036), rgb("#4A2A22"), 0.62, duct=0.5)
    # pale lashes over the eye
    r = q_(p) - EYE
    lash = sm(0.06, 0.02, np.abs(r[:, 2] - 0.105)) * sm(0.14, 0.09, np.abs(r[:, 1])) * (np.abs(r[:, 0]) < 0.2) * sm(-0.1, 0.4, S.noise(p * (1, 1, 0.25), 0.028, 51, 1))
    col = lay(col, PALE[None], lash * 0.40)
    return col, relief


def fix(W, co, names):
    ax, y, z = q_(co).T
    G = np.zeros_like(W)
    G[:, names.index("Head")] = 1
    w = sm(-2.95, -3.45, y + 0.30 * (z - 3.2))[:, None]
    W = W * (1 - w) + G * w
    G = np.zeros_like(W)
    G[:, names.index("Back")] = 1
    w = np.maximum(in_tail(co), sm(3.35, 3.6, y) * (z > 2.2))[:, None]
    W = W * (1 - w) + G * w
    # a stride must not drag the belly along: away from a leg its bones let go
    for f, to, w in (("Front", "Shoulders", sm(-0.75, -1.45, y) * sm(-3.3, -2.9, y)), ("Back", "Hips", sm(1.5, 2.2, y))):
        legs = [k for k, n in enumerate(names) if n.startswith(f) and n[-2:] in (".L", ".R")]
        w = np.maximum(w, sm(1.5, 1.2, z) * (ax > 0.6))[:, None]
        W[:, names.index(to)] += (W[:, legs] * (1 - w)).sum(1)
        W[:, legs] *= w
    # below the ankle all with the foot, so the trotters stay stiff
    for s, n in ((1, "L"), (-1, "R")):
        for q, f in ((y < 0.5, "Front"), (y > 0.5, "Back")):
            w = (sm(0.60, 0.25, z) * q * (co[:, 0] * s > 0) * (ax > 0.5))[:, None]
            G = np.zeros_like(W)
            G[:, names.index("%sLowLeg.%s" % (f, n))] = 1
            W = W * (1 - w) + G * w
    return W


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "staged", "animal-pig.glb"))
    ap.add_argument("--work")
    ap.add_argument("--h", type=float, default=0.034)
    ap.add_argument("--tris", type=int, default=7800)
    ap.add_argument("--px", type=int, default=1024, help="picture size; 512 for a quick look")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    F = shape(a.h)
    arm, src = S.load_pack(os.path.join(ROOT, "assets/models/quaternius-farm/glTF/Pig.gltf"), "Pig", MOVES)
    S.build("pig", F, arm, src, a.out, target=a.tris, keep=keep, group=group, scale={0: 1.0, 1: 2.0, 2: 1.4}, paint=paint, fix=fix, work=a.work,
            reach=1.2, size=a.px, nsize=a.px)


if __name__ == "__main__":
    main()
