"""Ariadne: the five flounced tiers of her skirt, her sleeves and her sash (build_ariadne.py).

What is new here against Penelope's (penelope_cloth.py):
  - the skirt is Penelope's own closed surface, hung and taught once, used only as a CARRIER: no part of it is seen. Every tier is that surface let out a little and more toward its own hem, with the carrier's own
    weights, so five cloths that lie on each other can never cross however she moves;
  - a tier starts well up under the one above it, and there it lies closer in: no gap shows where one ends;
  - the sleeve is a shape of its own (sleeve_r), wide and open at the elbow, and its band and its inside are the same shape let out or in.
"""
import math

import numpy as np

import athena_goddess_cloth as K
import penelope_cloth as Q

TAU = 2 * math.pi

# ------------------------------------------------------------------ the tiers
# name, top, hem, how far it stands off the carrier at its top and at its hem, how deep its pleats are at the hem, how many pleats go round her
TIERS = [("ochre", 1.100, 0.884, 0.0035, 0.0170, 0.0130, 22), ("cream_a", 0.935, 0.676, 0.0050, 0.0260, 0.0150, 24), ("rust", 0.728, 0.482, 0.0085, 0.0330, 0.0165, 26),
         ("cream_b", 0.534, 0.300, 0.0125, 0.0380, 0.0175, 28), ("slate", 0.352, 0.112, 0.0160, 0.0430, 0.0190, 30)]
COLS = 128


def phase(k, s, v):
    """where the pleats of tier k run (v 1 at its top, 0 at its hem); shared with the painting. No two pleats are quite as wide"""
    n = TIERS[k][6]
    return s * n + 0.34 * np.sin(s * TAU * 3 + 1.7 * k) + 0.22 * np.sin(s * TAU * 7 + 0.6 * k) + 0.10 * np.sin(s * TAU * 5 + k) * np.clip(1 - v, 0, 1)


def pleat(k, s, v):
    """0 in the hollow, 1 on the crest: round crests and narrow hollows, as gathered cloth hangs"""
    a = np.abs(np.cos(np.pi * phase(k, s, v))) ** 0.75
    return a * (0.72 + 0.28 * np.sin(s * TAU * 6 + 2.1 * k + 0.8 * v))


def covered(k):
    """the part of tier k, from its top, that the tier above hides"""
    return (TIERS[k][1] - TIERS[k - 1][2]) / (TIERS[k][1] - TIERS[k][2]) if k else 0.0


def lift(k, v, crest):
    """how far tier k stands off the carrier: close in and nearly flat as long as it is covered, then out at once, as a flounce does from its gathers"""
    _, _, _, o0, o1, amp, _ = TIERS[k]
    h = covered(k)
    q = np.clip((1 - np.asarray(v, float) - h) / (1 - h), 0, 1) ** (0.8 if k else 1.25)
    return o0 + (o1 - o0) * q + amp * (0.15 + 0.85 * q) * crest


def stand(k, z):
    """how far tier k's crests stand off the carrier at height z"""
    _, top, hem = TIERS[k][:3]
    return lift(k, np.clip((np.asarray(z, float) - hem) / (top - hem), 0, 1), 1.0)


def ease(S, passes):
    """the carrier's weights evened out round her, most between her knees: one cloth hangs between two legs there, it does not break along a line"""
    p = S.pad
    W = S.W[:, p:-p][:, :-1]                                                     # one round, its first column not repeated
    z = S.Z[:, None, None]
    k = np.clip((0.95 - z) / 0.25, 0, 1) * np.clip((0.05 - S.G[:, p:-p][:, :-1, 1:2]) / 0.08, 0, 1)                  # in front only: behind, her heels need the room
    for _ in range(passes):
        W = W * (1 - k) + k * (np.roll(W, 1, 1) + 2 * W + np.roll(W, -1, 1)) / 4
    W = np.concatenate([W, W[:, :1]], 1)
    S.W = Q.wrap(K.four(W), p)


def outside(z):
    """how far the outermost tier stands off at height z"""
    z = np.asarray(z, float)
    out = np.zeros(z.shape)
    for k, t in enumerate(TIERS):
        out = np.maximum(out, np.where((z <= t[1] + 1e-6) & (z >= t[2] - 0.004), stand(k, z), 0))
    return out


def tier(S, k, uv):
    name, top, hem, o0, o1, amp, _ = TIERS[k]
    s = np.linspace(0, 1, COLS + 1)[None, :]
    h = 1 - covered(k)
    v = np.array([1.0, h, 0.70 * h, 0.40 * h, 0.13 * h, 0.0] if k else [1.0, 0.84, 0.66, 0.46, 0.25, 0.08, 0.0])[:, None]
    z = hem + (top - hem) * v
    P, n, w = S.at(S.row(np.minimum(z, 1.0999)), s)
    off = lift(k, v, pleat(k, s, v))
    P = P + n * off[..., None]
    low = np.clip(1 - v / 0.3, 0, 1)
    P[..., 2] += low * (0.0045 * np.sin(s * TAU * 4 + 1.9 * k) + 0.0025 * np.sin(s * TAU * 9 + k) - 0.004 * pleat(k, s, v))      # no hem is dead level
    P[:, 0] = P[:, -1] = (P[:, 0] + P[:, -1]) / 2
    U = np.stack(np.broadcast_arrays(s, v), 2)
    U = np.array([[uv(a, b) for a, b in q] for q in U])
    return K.grid_mesh("Ariadne_Tier_%s" % name, P, w, S.bones, U)


# ------------------------------------------------------------------ the sleeves
AY, AZ = 0.056, 1.417                                                            # the middle line of her arm in the bind pose
SLEEVE_END = 0.418


def sleeve_r(x, a, side):
    """how far the sleeve stands off the arm's middle line; a: round the arm, 0 toward her back, a quarter turn = up. When her arm hangs, "up" is its outer side and "down" the one toward her body"""
    base = np.interp(x, [0.17, 0.22, 0.28, 0.34, 0.39, 0.42], [0.0530, 0.0560, 0.0635, 0.0735, 0.0830, 0.0875])
    k = np.clip((x - 0.20) / 0.18, 0, 1)
    base = base * (1 - 0.13 * k * np.clip(-np.sin(a), 0, 1) ** 1.5 + 0.05 * k * np.clip(np.sin(a), 0, 1))
    f = 0.0068 * k * np.sin(5 * a + 0.9 * side + 1.5 * np.sin(x * 9)) + 0.0036 * k * np.sin(9 * a + 2.1 * side)
    f = f + 0.0030 * np.sin(x * 62 + 2.4 * np.sin(a + 0.5) + side) * np.clip((x - 0.16) / 0.05, 0, 1) * (1 - 0.5 * k)
    return base + f


def hem_x(a, side):
    return 0.0055 * np.sin(a + 0.6 * side) + 0.0025 * np.sin(3 * a + side)


def sleeve_rows(rows, side, M):
    """rows (x along the arm, how much further out): a tube open at both ends, from the back over the top"""
    a = np.linspace(0, TAU, M)
    G = []
    for x, out in rows:
        xx = x + hem_x(a, side) * np.clip((x - 0.30) / 0.10, 0, 1)
        r = sleeve_r(x, a, side) + out
        G.append(np.stack([side * xx, AY + r * np.cos(a), AZ + r * np.sin(a)], 1))
        G[-1][-1] = G[-1][0]
    return np.array(G)


# ------------------------------------------------------------------ the sash
SASH = (1.094, 1.186)                                                            # its lower and its upper edge


def wraps(th, v):
    """the pleats of the wound sash (v 0 at its lower edge, 1 at its upper), slanting a little as they go round, and drawn together at the knot in front"""
    y = 4 * v + 0.35 * np.sin(th + 0.6) + 0.18 * np.sin(2 * th + 1)
    return np.abs(np.cos(np.pi * y)) ** 0.7


def end_fold(a, t, k):
    return 0.5 + 0.5 * np.cos(np.pi * (a * (2.6 + 0.3 * k) + 0.5 * k + 0.25 * np.sin(3 * t + k)))
