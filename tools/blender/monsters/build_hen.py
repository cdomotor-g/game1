"""The hen, after docs/art/sheets/animal-chickens.png and .md: a plump red-brown farm hen, black at the tail.

    <python with bpy> tools/blender/bpy_run.py tools/blender/monsters/build_hen.py -- [--out FILE] [--work DIR]

The packs we may use hold no hen, so she has a small skeleton and moves of her own, made here: Idle, Walk, Gallop, Eating, Death.
Units are her own (she stands 3 high). Faces -Y, stands on Z = 0.
"""
import argparse
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sculpt as S  # noqa: E402
from sculpt import sm, lay, rgb  # noqa: E402

EYE = None
OUT, NOSE = (0.95, -0.28, 0.12), (-0.28, -0.93, -0.22)
DEEP, MID, LIT = rgb("#5C2E1C"), rgb("#8E4B2E"), rgb("#B07048")
WING = [(0.52, -0.46, 1.66), (0.645, -0.08, 1.70), (0.655, 0.40, 1.62), (0.53, 0.80, 1.52), (0.40, 1.06, 1.46)]
TAIL = [(0, 0.55, 1.95), (0, 0.85, 2.18), (0, 1.08, 2.45), (0, 1.22, 2.70)]
HIP, HOCK, ANKLE = np.array((0.27, 0.02, 1.15)), np.array((0.27, 0.33, 0.53)), np.array((0.27, 0.20, 0.11))
FOOT = np.array((0.27, 0.19, 0.0))
TOES = [((0.27, 0.13, 0.075), (0.262, -0.08, 0.075), (0.255, -0.30, 0.050)), ((0.225, 0.14, 0.075), (0.135, 0.00, 0.070), (0.06, -0.14, 0.048)),
        ((0.315, 0.14, 0.075), (0.42, 0.02, 0.070), (0.52, -0.09, 0.048)), ((0.27, 0.24, 0.085), (0.272, 0.36, 0.060), (0.275, 0.43, 0.045))]
COMB = [((-0.86, 2.74), (-0.79, 2.93), 0.050), ((-0.96, 2.76), (-0.95, 3.01), 0.055), ((-1.05, 2.72), (-1.09, 2.96), 0.052), ((-1.13, 2.66), (-1.20, 2.84), 0.045)]


def shape(h):
    global EYE
    lo, hi = (-0.98, -1.55, -0.07), (0.98, 1.62, 3.14)
    F = S.Field(lo, hi, h)
    F.loft([(0, -0.42, 1.58), (0, -0.20, 1.55), (0, 0.10, 1.50), (0, 0.50, 1.45), (0, 0.80, 1.38)],
           [(0.60, 0.50, 0.60), (0.70, 0.58, 0.78), (0.72, 0.62, 0.86), (0.66, 0.62, 0.76), (0.48, 0.52, 0.56)], 0.10, power=2.15, samples=64)
    F.ball((0, -0.56, 1.66), (0.66, 0.60, 0.70), 0.20)                                                              # breast
    F.loft([(0, -0.56, 1.95), (0, -0.70, 2.18), (0, -0.83, 2.40), (0, -0.92, 2.58)], [(0.45, 0.46, 0.46), (0.315, 0.36, 0.38), (0.225, 0.24, 0.26), (0.185, 0.18, 0.20)], 0.16, samples=56, up=(0, 1, 0))
    F.ball((0, -0.98, 2.62), (0.178, 0.215, 0.185), 0.05)                                                           # head
    F.ball((0, 0.62, 2.02), (0.34, 0.42, 0.32), 0.22, rot=[[1, 0, 0], [0, .8, .6], [0, -.6, .8]])                    # saddle, up to the tail
    # fluff of the thighs and under the tail
    F.ball((0.36, 0.24, 1.00), (0.33, 0.46, 0.50), 0.14, mirror=True)
    F.ball((0, 0.80, 1.20), (0.42, 0.40, 0.42), 0.16)
    F.ball((0.20, 0.50, 0.90), (0.34, 0.40, 0.36), 0.16, mirror=True)
    F.ball((0, -0.12, 1.02), (0.50, 0.55, 0.36), 0.16)
    F.ball((0.28, 0.27, 0.66), (0.17, 0.21, 0.22), 0.14, mirror=True)
    for _ in range(int(0.10 / h) * 3):                                                                               # even out the joins
        d = F.d
        d[1:-1, 1:-1, 1:-1] = (d[2:, 1:-1, 1:-1] + d[:-2, 1:-1, 1:-1] + d[1:-1, 2:, 1:-1] + d[1:-1, :-2, 1:-1] + d[1:-1, 1:-1, 2:] + d[1:-1, 1:-1, :-2]) / 6
    # ---- wings, shut
    W = S.Field(lo, hi, h)
    W.loft(WING, [(0.08, 0.16, 0.20), (0.125, 0.33, 0.34), (0.125, 0.33, 0.34), (0.085, 0.20, 0.20), (0.030, 0.05, 0.06)], 0.03, side=(1, 0.10, 0.35), mirror=True, samples=64)
    F.wing = W
    S.melt(F, W, 0.045)
    # ---- tail: a tent of feathers
    T = S.Field(lo, hi, h)
    T.loft(TAIL, [(0.24, 0.30, 0.42), (0.175, 0.34, 0.42), (0.110, 0.27, 0.34), (0.040, 0.09, 0.13)], 0.04, samples=56, power=1.7)
    for (a, b), r in zip((((0.72, 2.30), (1.06, 2.88)), ((0.86, 2.20), (1.25, 2.72)), ((0.92, 2.05), (1.36, 2.50)), ((0.94, 1.90), (1.40, 2.24)), ((0.92, 1.75), (1.34, 1.97))), (0.10, 0.11, 0.11, 0.105, 0.10)):
        T.loft([(0.05, a[0], a[1]), (0.045, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.015), (0.03, b[0], b[1])], [(0.045, r), (0.045, r * 1.08), (0.022, r * 0.50)], 0.02, mirror=True, samples=32)
    F.tail = T
    S.melt(F, T, 0.05)
    # ---- face
    EYE = S.on_skin(F, -1.015, 2.650, 0.03, 0.5)
    F.ball(EYE + np.array((0.030, 0, 0)), (0.030, 0.060, 0.050), 0.04, mode="carve", mirror=True)
    EYE = S.on_skin(F, -1.015, 2.650, 0.03, 0.5)
    F.ball(EYE - np.array(OUT) * 0.034, 0.045, 0.012, mirror=True)
    EYE = S.on_skin(F, -1.015, 2.650, 0.03, 0.5)
    box = ([-0.4, -1.55, 2.0], [0.4, -0.6, 3.14])
    F.beak, F.comb = S.Field(*box, h), S.Field(*box, h)
    for G, k in ((F.beak, 0.02), (F, 0.018)):
        G.loft([(0, -1.13, 2.605), (0, -1.24, 2.592), (0, -1.34, 2.545), (0, -1.395, 2.480)], [(0.068, 0.062, 0.030), (0.052, 0.050, 0.026), (0.030, 0.030, 0.022), (0.009, 0.012, 0.012)], k)
        G.loft([(0, -1.12, 2.550), (0, -1.23, 2.540), (0, -1.325, 2.510)], [(0.056, 0.032), (0.042, 0.030), (0.020, 0.018)], 0.012)
    for G, k in ((F.comb, 0.03), (F, 0.025)):
        G.loft([(0, -0.80, 2.76), (0, -0.95, 2.80), (0, -1.08, 2.755), (0, -1.17, 2.665)], [(0.034, 0.055), (0.036, 0.085), (0.036, 0.085), (0.036, 0.05)], k)
        for a, b, r in COMB:
            G.loft([(0, *a), (0, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2), (0, *b)], [(0.032, r), (0.028, r * 0.72), (0.016, r * 0.28)], 0.03, samples=24)
        G.loft([(0.050, -1.115, 2.49), (0.060, -1.120, 2.41), (0.064, -1.112, 2.345), (0.062, -1.105, 2.295)], [(0.022, 0.045), (0.030, 0.068), (0.030, 0.062), (0.022, 0.030)], 0.02, mirror=True, samples=32, up=(0, -1, 0))
        G.ball((0.150, -0.885, 2.53), (0.040, 0.050, 0.075), 0.03, mirror=True)
    # ---- legs and toes
    L = S.Field(lo, (0.98, 1.0, 0.95), h)
    for G in (L, F):
        G.loft([HOCK + (0, -0.02, 0.10), HOCK, (HOCK + ANKLE) / 2, ANKLE], [(0.080, 0.085), (0.068, 0.078), (0.053, 0.058), (0.066, 0.066)], 0.05, mirror=True, samples=40, up=(0, -1, 0))
        for t in TOES:
            G.loft(t, [0.052, 0.043, 0.030], 0.03, mirror=True, samples=32)
            a, b = np.array(t[1]), np.array(t[2])
            u = (b - a) / np.linalg.norm(b - a)
            G.loft([b + u * 0.005, b + u * 0.055, b + u * 0.095 - (0, 0, 0.022)], [0.026, 0.018, 0.006], 0.008, mirror=True, samples=20)
    F.legs = L
    F.d = np.maximum(F.d, -F.points()[2][None, None, :])
    return F


def q_(co):
    return np.stack([np.abs(co[:, 0]), co[:, 1], co[:, 2]], 1)


def plumes(p, F):
    """Feathers over the body: how high each stands (0 at its root, 1 at its rounded tip), which one it is, and where there are any."""
    q = q_(p)
    ax, y, z = q.T
    tail, wing = sm(0.05, 0.0, F.tail.sample(p)) * sm(0.70, 0.86, y), sm(0.05, 0.0, F.wing.sample(p))
    n1 = S.noise(p, 0.30, 5, 2)
    # along: back and down the body; across: round it
    neck = sm(1.95, 2.25, z) * sm(-0.05, -0.25, y)
    a = 0.80 * y - 0.60 * z + 0.05 * n1
    c = np.where(ax > 0.30, z * 0.75 + y * 0.62, ax * 1.0 + 0.031)
    u, v = a / 0.115, c / 0.120
    row = np.floor(u)
    best, idx = np.zeros(len(p)), np.zeros(len(p))
    for k in (0, -1):                                                                                                # the row above lies over the next
        r = row + k
        t = u - r                                                                                                    # 0..1 own row, 1..2 where it overlaps
        s = v + 0.5 * (r % 2)
        m = s - np.floor(s) - 0.5
        tip = 1.62 - 3.4 * m * m
        on = (t < tip)
        f = np.where(on, t / tip, 0)
        take = on & (idx == 0) if k == 0 else on
        best = np.where(take, f, best)
        idx = np.where(take, np.floor(s) * 7.13 + r * 3.77 + 1, idx)
    w = sm(2.72, 2.50, z) * sm(0.50, 0.75, z) * (1 - 0.75 * sm(1.25, 1.0, z) * sm(-0.4, 0.0, y)) * (1 - tail) * (1 - 0.65 * neck)
    return best, idx, w


def wing_at(p):
    return S.along(q_(p), WING)


def keep(co):
    ax, y, z = q_(co).T
    k = np.full(len(co), 0.32)
    k = np.maximum(k, 0.62 * sm(0.62, 0.50, z))
    k = np.maximum(k, 0.80 * sm(0.20, 0.13, z))
    k = np.maximum(k, 0.72 * sm(2.30, 2.45, z) * (y < -0.4))
    k = np.maximum(k, 0.86 * (z > 2.40) * (y < -1.05))
    k = np.maximum(k, 0.90 * (z > 2.76) * (y < -0.6))
    k = np.maximum(k, 0.50 * (y > 1.05))
    return np.maximum(k, 1.0 * (np.linalg.norm(q_(co) - EYE, axis=1) < 0.09))


def group(c):
    g = np.zeros(len(c), int)
    g[(c[:, 1] < -0.55) & (c[:, 2] > 2.36)] = 1
    g[c[:, 2] < 0.50] = 2
    return g


def paint(P, N, F, ao):
    p = P.astype(np.float64)
    q = q_(p)
    ax, y, z = q.T
    f, idx, w = plumes(p, F)
    tail = sm(0.03, 0.0, F.tail.sample(p)) * sm(0.62, 0.80, y)
    wing = sm(0.035, 0.0, F.wing.sample(p))
    beak, comb = sm(0.008, -0.002, F.beak.sample(p)) * (z > 2.2), sm(0.010, -0.002, F.comb.sample(p)) * (z > 2.2)
    leg = sm(0.012, 0.0, F.legs.sample(p)) * sm(0.56, 0.50, z)
    down = S.hairs(p, 0.020, 8, 11, (0, 0.62, -0.78))
    fluff = sm(1.35, 1.05, z) * sm(-0.35, 0.0, y) * (1 - wing)
    plain = np.maximum.reduce([beak, comb, leg])
    # long feathers of the wing and the tail: lines that run out from the root
    at, off = wing_at(p)
    wq = sm(1.75, 2.15, at + 0.45 * (1.62 - z) * 0 + 0.55 * sm(0.0, 0.30, 1.70 - z)) * wing
    ln = z * 0.98 + y * 0.30
    quill = np.abs((ln / 0.085) % 1 - 0.5) * 2
    ang = np.arctan2(z - 1.75, y - 0.35)
    tq = np.abs((ang / 0.155) % 1 - 0.5) * 2
    rows = f * w * (1 - wq) * (1 - tail)
    toe = sm(0.12, 0.10, z)
    scale = np.where(z > 0.13, np.abs((z / 0.040) % 1 - 0.5) * 2, np.abs((np.hypot(ax - 0.27, y - 0.2) / 0.040) % 1 - 0.5) * 2)
    pebble = S.noise(p, 0.020, 21, 2)
    relief = 0.011 * rows + 0.004 * down * (1 - plain) - 0.012 * wq * sm(0.80, 1.0, quill) - 0.014 * tail * sm(0.82, 1.0, tq) \
        + comb * 0.006 * pebble - leg * 0.007 * sm(0.75, 1.0, scale)
    if ao is None:
        return None, relief
    n1, n2 = S.noise(p, 0.45, 31, 3), S.noise(p, 0.08, 32, 2)
    each = np.modf(np.abs(np.sin(idx * 12.9898) * 43758.5453))[0] - 0.5
    t = 0.46 + 0.12 * N[:, 2] + 0.22 * n1 + 0.20 * down + 0.16 * each * w
    col = S.tone(t, DEEP, MID, LIT)
    edge = sm(0.70, 0.95, f) * w * (1 - wq) * (1 - tail)
    col = lay(col, col * 1.22, edge * 0.55)
    col = lay(col, col * 0.62, sm(0.22, 0.02, f) * w * (1 - wq) * (1 - tail) * 0.65)
    col = lay(col, rgb("#8C3E1E")[None] * (1.05 + 0.35 * down)[:, None], 0.35 * sm(1.15, 0.8, z))
    col = lay(col, rgb("#B37F5E")[None] * (0.95 + 0.4 * down)[:, None], 0.35 * fluff * sm(0.55, 0.9, z))
    hackle = sm(2.0, 2.3, z) * sm(0.0, -0.2, y)
    col = lay(col, rgb("#9A5836")[None] * (0.95 + 0.6 * S.hairs(p, 0.028, 9, 12, (0, 0.35, -0.94)))[:, None], 0.45 * hackle)
    col = lay(col, col * 0.50, wq * sm(0.78, 1.0, quill) * 0.8)
    col = lay(col, rgb("#2A1C16")[None], wq * sm(2.6, 3.4, at) * sm(1.60, 1.46, z - 0.05 * n2) * 0.75)
    edge_t = np.hypot(y - 0.55, z - 1.95)
    col = lay(col, col * 0.55, tail * sm(0.80, 1.0, tq) * 0.8)
    col = lay(col, rgb("#231A17")[None] * (1 + 0.8 * down)[:, None], tail * sm(0.62, 0.80, edge_t + 0.10 * n2 + 0.05 * tq) * 0.92)
    # the bare face
    e = p * 0
    r = q - EYE
    bare = sm(1.10, 0.80, np.hypot((r[:, 1] + 0.005) / 0.115, (r[:, 2] + 0.035) / 0.100) + 0.12 * n2) * (ax > 0.06) * (y < -0.80)
    lores = sm(-1.06, -1.12, y) * sm(2.42, 2.50, z) * (z < 2.75)
    skin = np.maximum(bare, lores)
    col = lay(col, rgb("#A8493A")[None] * (0.95 + 0.25 * pebble + 0.10 * n2)[:, None], 0.88 * skin)
    col = lay(col, rgb("#A03A32")[None] * (0.96 + 0.22 * pebble + 0.10 * n2)[:, None], comb)
    ear = sm(1.05, 0.7, np.linalg.norm((q - (0.150, -0.885, 2.53)) / (0.07, 0.055, 0.080), axis=1))
    col = lay(col, rgb("#A84238")[None], ear * 0.8)
    horn = S.tone(0.5 + 0.8 * (z - 2.55) / 0.1 + 0.15 * n2, rgb("#9C7038"), rgb("#C79A4C"), rgb("#D9B878"))
    horn = lay(horn, rgb("#7A5630")[None], 0.6 * sm(-1.32, -1.40, y))
    col = lay(col, horn, beak * (1 - comb))
    gape = np.abs(z - (2.548 - 0.10 * np.clip(-1.20 - y, 0, 1)))
    col = lay(col, rgb("#4A2E1C")[None], sm(0.010, 0.003, gape) * sm(-1.10, -1.14, y) * (y > -1.36) * 0.85)
    nos = np.hypot((y + 1.205) / 0.022, (z - 2.612) / 0.010)
    col = lay(col, rgb("#3A2418")[None], sm(1.2, 0.8, nos) * (ax > 0.02) * beak)
    # scaly legs, horn claws
    lg = S.tone(0.5 + 0.35 * n2 + 0.2 * N[:, 2], rgb("#8A6A38"), rgb("#B8925A"), rgb("#D0B07A"))
    lg = lay(lg, lg * 0.58, sm(0.72, 1.0, scale) * 0.75)
    claw = np.zeros(len(p))
    for a in TOES:
        claw = np.maximum(claw, sm(0.105, 0.085, np.linalg.norm(q - (np.array(a[2]) + 0.09 * (np.array(a[2]) - a[1]) / np.linalg.norm(np.array(a[2]) - a[1])), axis=1)) *
                          sm(-0.005, 0.012, (q - a[2]) @ ((np.array(a[2]) - a[1]) / np.linalg.norm(np.array(a[2]) - a[1]))))
    lg = lay(lg, rgb("#6B4E30")[None], claw * 0.8)
    col = lay(col, lg, leg)
    a = 0.34 + 0.66 * ao
    col = col * a[:, None] ** np.array((0.88, 1.0, 1.10))
    col, _ = S.eye(col, p, EYE, OUT, NOSE, (0.046, 0.034, 0.030), rgb("#A5642A"), rgb("#6E4420"), (0.0175, 0.0175), rgb("#3A1712"), 0.72, duct=0.3)
    return col, relief


# ------------------------------------------------------------------ her skeleton
BONES = [  # name, head, tail, parent
    ("Root", (0, 0, 0), (0, 0, 0.3), None),
    ("Body", (0, 0.05, 1.20), (0, 0.05, 1.70), "Root"),
    ("Neck1", (0, -0.52, 1.80), (0, -0.70, 2.12), "Body"),
    ("Neck2", (0, -0.70, 2.12), (0, -0.88, 2.46), "Neck1"),
    ("Head", (0, -0.88, 2.46), (0, -1.05, 2.75), "Neck2"),
    ("Tail", (0, 0.62, 1.90), (0, 1.15, 2.50), "Body"),
] + [b for s, n in ((1, "L"), (-1, "R")) for b in (
    ("Wing." + n, (0.60 * s, -0.45, 1.90), (0.55 * s, 0.70, 1.55), "Body"),
    ("Leg." + n, tuple(HIP * (s, 1, 1)), tuple(HOCK * (s, 1, 1)), "Body"),
    ("Shank." + n, tuple(HOCK * (s, 1, 1)), tuple(ANKLE * (s, 1, 1)), "Leg." + n),
    ("Foot." + n, tuple(ANKLE * (s, 1, 1)), (0.26 * s, -0.10, 0.05), "Shank." + n))]
NAMES = [b[0] for b in BONES]
FPS = 24


def fix(W, co, names):
    G = np.zeros_like(W)
    ax, y, z = q_(co).T
    G[:, names.index("Body")] = 1
    G = S.chain(G, co, names, sm(-0.10, -0.42, y - 0.55 * (z - 1.95)) * sm(1.60, 1.95, z), ["Body", "Neck1", "Neck2", "Head"],
                [(0, -0.44, 1.62), (0, -0.62, 1.98), (0, -0.78, 2.28), (0, -0.92, 2.54)])
    G = put(G, names, "Head", sm(2.44, 2.56, z) * (y < -0.4))
    G = put(G, names, "Tail", sm(0.66, 1.00, y + 0.55 * (z - 1.9)) * sm(1.60, 1.86, z))
    for s, n in ((1, "L"), (-1, "R")):
        side = co[:, 0] * s > 0
        at, off = wing_at(co)
        G = put(G, names, "Wing." + n, side * sm(0.34, 0.24, off - 0.10 * (at > 0.7) * (at < 2.6)) * sm(0.52, 0.62, ax + 0.18 * sm(0.4, 0.9, y)) * sm(0.15, 0.7, at))
        G = put(G, names, "Leg." + n, side * 0.80 * sm(1.10, 0.70, z) * sm(0.02, 0.22, ax) * sm(1.0, 0.6, y) * sm(-0.5, -0.2, y))
        G = put(G, names, "Shank." + n, side * sm(0.58, 0.48, z) * (y < 0.60))
        G = put(G, names, "Foot." + n, side * sm(0.15, 0.09, z))
    return G


def put(G, names, n, w):
    G = G * (1 - w)[:, None]
    G[:, names.index(n)] += w
    return G


def rot(ax, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    M = np.eye(4)
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[ax]
    M[i, i], M[i, j], M[j, i], M[j, j] = c, -s, s, c
    return M


def about(p, *Ms):
    T, U = np.eye(4), np.eye(4)
    T[:3, 3], U[:3, 3] = p, -np.array(p, float)
    M = T
    for m in Ms:
        M = M @ m
    return M @ U


def move(d):
    M = np.eye(4)
    M[:3, 3] = d
    return M


def legs(D, s, foot, pitch):
    """Bend a leg so that the ankle lands at foot (its place at rest plus foot); pitch tips the foot, toes down."""
    side = np.array((s, 1, 1))
    hip = (D @ np.r_[HIP * side, 1])[:3]
    F = np.array(foot, float)
    ankle = ANKLE * side + F
    # the foot tips about the tip of its middle toe
    toe = np.array((0.26 * s, -0.25, 0.0)) + F
    foot_D = about(toe, rot("x", pitch)) @ move(F)
    ankle = (foot_D @ np.r_[ANKLE * side, 1])[:3]
    a, b = np.linalg.norm(HOCK - HIP), np.linalg.norm(ANKLE - HOCK)
    v = (ankle - hip)[1:]
    L = min(np.linalg.norm(v), (a + b) * 0.998)
    th = math.atan2(v[1], v[0])
    k = math.acos(np.clip((a * a + L * L - b * b) / (2 * a * L), -1, 1))
    ku = th + k                                                                                                      # the hock points back (+y)
    hock = hip + np.array((0, a * math.cos(ku), a * math.sin(ku)))
    ang = lambda u: math.degrees(math.atan2(u[2], u[1]))
    dl = about(hip, rot("x", ang(hock - hip) - ang(HOCK - HIP))) @ move(hip - HIP * side)
    ds = about(hock, rot("x", ang(ankle - hock) - ang(ANKLE - HOCK))) @ move(hock - HOCK * side)
    end = (ds @ np.r_[ANKLE * side, 1])[:3]
    return dl, ds, move(end - ankle) @ foot_D


def pose(body=(0, 0, 0), pitch=0, reach=0, roll=0, yaw=0, neck=(0, 0, 0), turn=0, tilt=0, tail=0, wing=0, feet=None, stiff=None):
    """One pose as a move of every bone from its place at rest. Angles in degrees; forward and down are positive."""
    H = {b[0]: np.array(b[1], float) for b in BONES}
    D = {"Root": np.eye(4)}
    D["Body"] = move(body) @ about(H["Body"], rot("z", yaw), rot("y", roll), rot("x", pitch))
    D["Neck1"] = D["Body"] @ move(reach * np.array((0, -0.45, 0.9))) @ about(H["Neck1"], rot("z", turn * 0.25), rot("x", neck[0]))
    D["Neck2"] = D["Neck1"] @ move(reach * np.array((0, -0.45, 0.9))) @ about(H["Neck2"], rot("z", turn * 0.30), rot("x", neck[1]))
    D["Head"] = D["Neck2"] @ move(reach * np.array((0, -0.45, 0.9))) @ about(H["Head"], rot("z", turn * 0.45), rot("y", tilt), rot("x", neck[2]))
    D["Tail"] = D["Body"] @ about(H["Tail"], rot("x", tail))
    for s, n in ((1, "L"), (-1, "R")):
        D["Wing." + n] = D["Body"] @ about(H["Wing." + n], rot("z", wing * s), rot("y", -0.4 * wing * s))
        if stiff:
            a, b, c = stiff[0 if s > 0 else 1]
            D["Leg." + n] = D["Body"] @ about(H["Leg." + n], rot("x", a))
            D["Shank." + n] = D["Leg." + n] @ about(H["Shank." + n], rot("x", b))
            D["Foot." + n] = D["Shank." + n] @ about(H["Foot." + n], rot("x", c))
        else:
            f, p = (feet or {}).get(n, ((0, 0, 0), 0))
            D["Leg." + n], D["Shank." + n], D["Foot." + n] = legs(D["Body"], s, f, p)
    return D


def step(t, stride, lift, mid, duty):
    """Where a foot is at t (0 to 1) of its stride: on the ground it slides back evenly, then swings forward."""
    t %= 1
    if t < duty:
        u = t / duty
        late = max(0, (u - 0.72) / 0.28)
        return (0, mid + stride * (2 * u - 1), 0), 38 * late * late
    u = (t - duty) / (1 - duty)
    e = u * u * (3 - 2 * u)
    return (0, mid + stride * (1 - 2 * e), lift * math.sin(math.pi * u)), 38 * (1 - u) ** 2 + 30 * math.sin(math.pi * u) * (1 - u)


def ease(t, a, b):
    t = min(max((t - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


def walk(t):
    w = 2 * math.pi * t
    feet = {n: step(t + o, 0.29, 0.24, -0.11, 0.62) for n, o in (("L", 0), ("R", 0.5))}
    # the head waits while the body walks on under it, then darts forward: twice a stride
    k = (2 * t + 0.10) % 1
    hold = 1 - 2 * k / 0.68 if k < 0.68 else -1 + 2 * ease(k, 0.68, 1.0)
    a = 9 * hold
    return pose((0.045 * math.sin(w), 0, -0.045 + 0.025 * math.cos(2 * w + 0.6)), 3, 0, 3.0 * math.sin(w), 0, (a + 3, a * 0.55, -1.55 * a - 6), tail=2 * math.sin(2 * w), feet=feet)


def run(t):
    w = 2 * math.pi * t
    feet = {n: step(t + o, 0.40, 0.40, -0.14, 0.46) for n, o in (("L", 0), ("R", 0.5))}
    return pose((0.03 * math.sin(w), 0, -0.05 + 0.055 * math.cos(2 * w + 2.2)), 12, 0, 4 * math.sin(w), 0, (15 + 3 * math.sin(2 * w), 8, -32 - 3 * math.sin(2 * w)),
                tail=-8 + 4 * math.sin(2 * w), wing=9 + 4 * math.sin(2 * w), feet=feet)


def idle(t):
    looks = [(0.00, 0, 0), (0.12, -34, 0), (0.30, -34, 9), (0.42, 12, 0), (0.62, 38, -6), (0.80, 0, 0)]                # quick turns, then still
    turn = tilt = 0
    for (a, u0, v0), (b, u1, v1) in zip(looks, looks[1:] + [(1.0, 0, 0)]):
        if a <= t <= b:
            k = ease(t, b - 0.035, b)
            turn, tilt = u0 + (u1 - u0) * k, v0 + (v1 - v0) * k
    br = math.sin(2 * math.pi * t * 2)
    return pose((0, 0, 0.008 * br - 0.008), 0.6 * br, 0, 0, 0, (-0.6 * br, 0, 0), turn=turn, tilt=tilt, tail=1.5 * br, wing=0.6 * br)


PECK = (0.10, -0.24, 53, 0.055, 31, 11, -29)                                                                          # back, down, tip, neck out, neck, neck, head


def eat(t):
    pecks = [0.16, 0.27, 0.36, 0.60, 0.70]
    low = ease(t, 0.0, 0.10) * (1 - ease(t, 0.86, 1.0))
    low *= 1 - 0.55 * ease(t, 0.42, 0.47) * (1 - ease(t, 0.52, 0.57))                                                 # half up to look round
    hit = max(max(0, 1 - abs(t - p) / 0.035) for p in pecks)
    g = low * (0.86 + 0.14 * hit)
    turn = 18 * ease(t, 0.42, 0.47) * (1 - ease(t, 0.52, 0.57)) + low * 8 * math.sin(2 * math.pi * t * 1.5)
    return pose((0, PECK[0] * g, PECK[1] * g), PECK[2] * g, PECK[3] * g, 0, 0, tuple(v * g for v in PECK[4:]), turn=turn, tail=-10 * g)


def death(t):
    """She tips over on her side round the edge of her foot, then goes limp."""
    k = ease(t, 0.05, 0.70) ** 1.5
    limp = ease(t, 0.40, 1.0)
    roll = -86 * k + 5 * math.sin(math.pi * ease(t, 0.70, 0.92))
    c, pv = np.array((0, 0.05, 1.20)), np.array((-0.38, 0.05, 0))
    d = (rot("y", roll)[:3, :3] @ (c - pv)) + pv - c + (0, 0, 0.30 * ease(k, 0.45, 1.0))
    return pose(tuple(d), 5 * k, 0, roll, 0, (10 * k + 6 * limp, 16 * limp, 20 * limp), turn=-12 * limp, tilt=-6 * limp, tail=8 * limp, wing=6 * limp,
                stiff=((-14 * k - 8 * limp, 20 * k - 4 * limp, 40 * limp), (-4 * k - 26 * limp, 18 * k + 8 * limp, 50 * limp)))


CLIPS = [("Idle", idle, 96), ("Walk", walk, 20), ("Gallop", run, 12), ("Eating", eat, 84), ("Death", death, 24)]


def skeleton():
    """The armature with its moves, and a stand-in body that carries the names of the bones."""
    import bpy
    from mathutils import Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    arm = bpy.data.objects.new("HenArmature", bpy.data.armatures.new("HenArmature"))
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for n, a, b, par in BONES:
        e = arm.data.edit_bones.new(n)
        e.head, e.tail = a, b
        if par:
            e.parent = arm.data.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    R = {n: np.array(arm.data.bones[n].matrix_local) for n in NAMES}
    up = {n: par for n, _, _, par in BONES}
    arm.animation_data_create()
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    for name, f, n in CLIPS:
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        last = {}
        for i in range(n + 1):
            D = f(i / n)
            for b in NAMES:
                P = np.eye(4) if up[b] is None else np.linalg.inv(D[up[b]])
                M = Matrix(np.linalg.inv(R[b]) @ P @ D[b] @ R[b])
                pb = arm.pose.bones[b]
                loc, q, _ = M.decompose()
                if b in last and last[b].dot(q) < 0:
                    q.negate()
                last[b] = q
                pb.location, pb.rotation_quaternion = loc, q
                pb.keyframe_insert("rotation_quaternion", frame=i)
                if b.startswith(("Body", "Neck", "Head", "Leg", "Foot", "Shank")):
                    pb.keyframe_insert("location", frame=i)
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    src = S.new_mesh("stand-in", np.array([(0, 0, 0), (1, 0, 0), (0, 0, 1.0)]), np.array([(0, 1, 2)]))
    for n in NAMES:
        src.vertex_groups.new(name=n).add([0, 1, 2], 1.0 / len(NAMES), "REPLACE")
    bpy.context.view_layer.update()
    return arm, src


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "staged", "animal-hen.glb"))
    ap.add_argument("--work")
    ap.add_argument("--h", type=float, default=0.014)
    ap.add_argument("--tris", type=int, default=6000)
    ap.add_argument("--px", type=int, default=1024, help="picture size; 512 for a quick look")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    F = shape(a.h)
    arm, src = skeleton()
    S.build("hen", F, arm, src, a.out, target=a.tris, keep=keep, group=group, scale={0: 1.0, 1: 2.2, 2: 1.3}, paint=paint, fix=fix, work=a.work,
            reach=0.45, size=a.px, nsize=a.px)


if __name__ == "__main__":
    main()
