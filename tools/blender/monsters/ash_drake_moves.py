"""The Ash Drake's skeleton and his moves, in plain numpy: no Blender needed.

One chain of bones from the snout to the tail tip, lying straight in the file. Every clip is written as a curve: how far each place along him is
turned to the side, lifted and rolled. The bones follow the curve, so the body bends as one piece. The clips start and end in the same resting
curve (a lazy bend with the tail curled round, as on his sheet); only the slither and the death leave it.
Blender's axes: he faces -Y, his left is +X, up is +Z, metres. `s` is the distance from the snout, 0 to 3.2.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from minotaur_moves import FPS, quat, rot, sm  # noqa: E402,F401
from sculpt import pchip  # noqa: E402

LONG = 3.2
Y0 = -LONG / 2                                              # where the snout is

# ------------------------------------------------------------------ his outline, read off the sheet: s, half width, height, how high his widest place is
OUTLINE = np.array([
    (0.00, 0.040, 0.085, 0.045), (0.03, 0.062, 0.112, 0.052), (0.08, 0.077, 0.124, 0.056), (0.15, 0.094, 0.146, 0.064), (0.22, 0.120, 0.190, 0.078), (0.30, 0.148, 0.232, 0.095),
    (0.38, 0.166, 0.258, 0.108), (0.46, 0.176, 0.280, 0.120), (0.60, 0.200, 0.328, 0.142), (0.77, 0.232, 0.390, 0.168), (0.92, 0.248, 0.432, 0.188), (1.05, 0.252, 0.448, 0.196),
    (1.26, 0.240, 0.424, 0.186), (1.50, 0.205, 0.358, 0.160), (1.70, 0.166, 0.286, 0.130), (1.95, 0.116, 0.196, 0.092), (2.20, 0.080, 0.134, 0.064), (2.50, 0.054, 0.090, 0.044),
    (2.80, 0.035, 0.058, 0.0285), (3.05, 0.019, 0.031, 0.0155), (3.20, 0.007, 0.012, 0.006)])


def outline(s):
    """(half width, height, height of the widest place) at s."""
    return pchip(OUTLINE[:, 0], OUTLINE[:, 1:], np.clip(s, 0, LONG))


# ------------------------------------------------------------------ the skeleton
FORE = [("Torso", 1.14), ("neck", 0.86), ("neck_02", 0.65), ("Head", 0.44)]                           # each bone starts here and runs toward the snout
AFT = [1.14, 1.34, 1.53, 1.71, 1.88, 2.04, 2.19, 2.34, 2.49, 2.64, 2.79, 2.93]                        # and these run toward the tail tip
JAW = (0.385, 0.088)                                                                                  # s and height of the jaw's hinge
BREATH = 1.00


def _at(s):
    return (0.0, Y0 + s, float(outline(np.array([s]))[0, 2]))


def skeleton():
    """[(name, parent, place)], parents first."""
    B = [("root", None, (0, 0, 0))]
    up = "root"
    for n, s in FORE:
        B.append((n, up, _at(s)))
        up = n
    B.append(("jaw", "Head", (0, Y0 + JAW[0], JAW[1])))
    up = "Torso"
    for i, s in enumerate(AFT):
        B.append(("spine_%02d" % (i + 1), up, _at(s)))
        up = "spine_%02d" % (i + 1)
    B.append(("ribs", "Torso", _at(BREATH)))                                                          # swells when he breathes; nothing hangs from it
    return B


BONES = skeleton()
NAMES = [b[0] for b in BONES]
IX = {n: i for i, n in enumerate(NAMES)}
PAR = [-1 if b[1] is None else IX[b[1]] for b in BONES]
J0 = np.array([b[2] for b in BONES], float)
MOVES = "Torso"                                             # the one bone that also travels

# each bone's stretch of the body, snout to tail: (name, from, to)
SPANS = [("Head", 0.0, 0.44), ("neck_02", 0.44, 0.65), ("neck", 0.65, 0.86), ("Torso", 0.86, 1.14)] + [
    ("spine_%02d" % (i + 1), a, b) for i, (a, b) in enumerate(zip(AFT, AFT[1:] + [LONG]))]


class Move:
    """Turns in the world for every bone, frame by frame, where the Torso stands, and how far the ribs swell."""

    def __init__(self, dur, loop):
        self.n = int(round(dur * FPS)) + 1
        self.t = np.linspace(0, dur, self.n)
        self.dur, self.loop = dur, loop
        self.G = np.tile(np.eye(3), (self.n, len(BONES), 1, 1))
        self.at = np.tile(J0[IX[MOVES]], (self.n, 1)).astype(float)
        self.swell = np.ones(self.n)

    def places(self):
        P = np.zeros((self.n, len(BONES), 3))
        for i, p in enumerate(PAR):
            if NAMES[i] == MOVES:
                P[:, i] = self.at
            elif p >= 0:
                P[:, i] = P[:, p] + np.einsum("nij,j->ni", self.G[:, p], J0[i] - J0[p])
        return P

    def curve(self, side, lift=None, roll=None, jaw=None, nod=None):
        """side, lift, roll: (frame, s) to degrees: toward his left, nose up, over on to his right side. Averaged over each bone's stretch."""
        for n, a, b in SPANS:
            s = np.linspace(a, b, 9)[None]
            f = np.arange(self.n)[:, None]
            g = lambda F: np.zeros(self.n) if F is None else np.broadcast_to(F(f, s), (self.n, 9)).mean(1)
            M = rot((0, 0, 1), np.radians(g(side))) @ rot((1, 0, 0), np.radians(-g(lift))) @ rot((0, 1, 0), np.radians(g(roll)))
            if n == "Head" and nod is not None:
                M = M @ rot((1, 0, 0), np.radians(-nod))
            self.G[:, IX[n]] = M
        self.G[:, IX["ribs"]] = self.G[:, IX["Torso"]]
        self.G[:, IX["root"]] = np.eye(3)
        self.G[:, IX["jaw"]] = self.G[:, IX["Head"]] @ rot((1, 0, 0), np.radians(np.zeros(self.n) if jaw is None else jaw))

    def hold(self, bone, target):
        """Set the Torso so that this bone starts at target (n, 2) on the ground; and at the height it rests at, so that only what is ahead of it rises."""
        P = self.places()
        self.at[:, 2] += J0[IX[bone]][2] - P[:, IX[bone], 2]
        self.at[:, :2] += np.asarray(target, float) - P[:, IX[bone], :2]


# ------------------------------------------------------------------ the resting curve
def rest(s):
    """Degrees to the side at s: an easy bend through the body, then the tail curls round to his left."""
    return pchip([0, 0.45, 1.0, 1.7, 2.1, 2.5, 2.9, 3.2], [-4.0, -6.0, 5.0, 16.0, -16.0, -72.0, -132.0, -172.0], np.asarray(s, float).ravel()).reshape(np.shape(s))


def keys(mv, at, v, ease=True):
    """A value through the keys, eased."""
    t = mv.t
    if ease:
        i = np.clip(np.searchsorted(at, t, side="right") - 1, 0, len(at) - 2)
        a, b = np.array(at)[i], np.array(at)[i + 1]
        u = np.clip((t - a) / (b - a), 0, 1)
        u = u * u * (3 - 2 * u)
        return np.array(v, float)[i] * (1 - u) + np.array(v, float)[i + 1] * u
    return pchip(at, v, t)


FEET = "spine_04"                                          # what stays put while the front end moves


def home():
    """Where FEET stands in the resting curve, with the middle of the body over the root."""
    m = Move(1 / FPS, False)
    m.curve(lambda f, s: rest(s))
    m.at[:, :2] = J0[IX[MOVES]][:2]
    P = m.places()[0]
    return P[IX[FEET], :2].copy()


HOME = home()


# ------------------------------------------------------------------ the clips
def idle():
    m = Move(4.0, True)
    w = 2 * np.pi * m.t / m.dur
    m.curve(lambda f, s: rest(s) + (2.0 * np.sin(w[f] - 1.6 * s) * sm(0.2, 1.0, s) + 5.0 * np.sin(w[f] - 2.2 * s) * sm(1.8, 3.0, s) - 3.0 * np.sin(w[f]) * sm(0.7, 0.3, s)),
            lift=lambda f, s: 3.5 * (0.5 - 0.5 * np.cos(w[f])) * sm(1.0, 0.62, s) * sm(0.30, 0.55, s),
            nod=0.5 * np.sin(w))
    m.hold(FEET, np.tile(HOME, (m.n, 1)))
    m.swell = 1 + 0.035 * (0.5 - 0.5 * np.cos(w))
    return m


WAVE = 2.05                                                # one whole S, measured along him


def sway(s):
    """How far he swings to the side at s, in degrees: the heavy front a little, the tail a lot."""
    return pchip([0, 0.4, 1.0, 1.6, 2.2, 2.8, 3.2], [9.0, 12.0, 17.0, 25.0, 36.0, 44.0, 48.0], np.asarray(s, float).ravel()).reshape(np.shape(s))


def slither():
    """The wave runs back along him as fast as he goes forward, so every part follows the same track and nothing skids."""
    m = Move(1.5, True)
    u = m.t / m.dur
    m.curve(lambda f, s: sway(s) * np.sin(2 * np.pi * (u[f] - s / WAVE)), nod=None)
    # the head looks ahead
    a = np.radians(-0.45 * 9.0 * np.sin(2 * np.pi * (u - 0.2 / WAVE)))
    for b in ("Head", "jaw"):
        m.G[:, IX[b]] = rot((0, 0, 1), a) @ m.G[:, IX[b]]
    # where the middle of the body is on its track
    A = np.radians(float(sway(np.array([1.14]))[0]))
    q = np.linspace(0, 1, 2001)
    h = A * np.sin(2 * np.pi * (q - 1.14 / WAVE))
    x, y = np.cumsum(np.sin(h)) / 2000 * WAVE, -np.cumsum(np.cos(h)) / 2000 * WAVE
    x -= x.mean()
    y -= np.linspace(0, y[-1], len(y))
    y -= y.mean()
    m.at[:, 0] = np.interp(u, q, x)
    m.at[:, 1] = J0[IX[MOVES]][1] + np.interp(u, q, y)
    m.stride = WAVE * np.cos(h).mean()
    return m


def rise(s, lo=0.50, hi=1.74):
    """The lift of a rearing front end: none at the belly, fullest at the neck."""
    return sm(hi, lo, s)


def attack():
    m = Move(1.1, False)
    up = keys(m, [0, 0.36, 0.44, 0.60, 0.74, 1.1], [0, 1.0, 1.0, 0.10, 0.04, 0])
    draw = keys(m, [0, 0.36, 0.44, 0.60, 0.74, 1.1], [0, 1.0, 1.0, -0.9, -0.7, 0])         # drawn back in an S, then flung straight
    nod = keys(m, [0, 0.36, 0.44, 0.58, 0.74, 1.1], [0, -9, -8, 3, 1, 0])
    jaw = keys(m, [0, 0.20, 0.42, 0.54, 0.62, 0.76, 1.1], [0, 4, 24, 34, 8, 3, 0])
    pull = lambda s: 20 * np.sin(2 * np.pi * (s - 0.44) / 1.5) * sm(0.30, 0.60, s) * sm(2.0, 1.6, s)
    m.curve(lambda f, s: rest(s) * (1 - 0.75 * np.clip(-draw[f], 0, 1) * sm(1.9, 1.5, s)) + pull(s) * np.clip(draw[f], 0, 1),
            lift=lambda f, s: up[f] * (41 * rise(s) - 17 * sm(0.86, 0.36, s)), jaw=jaw, nod=nod)
    m.hold(FEET, HOME + np.stack([0 * m.t, -0.10 * np.clip(-draw, 0, 1) + 0.04 * np.clip(draw, 0, 1)], 1))
    return m


def hit():
    m = Move(0.6, False)
    k = keys(m, [0, 0.12, 0.30, 0.6], [0, 1.0, 0.35, 0])
    late = keys(m, [0, 0.08, 0.22, 0.42, 0.6], [0, 0.25, 1.0, 0.3, 0])
    m.curve(lambda f, s: rest(s) + 24 * k[f] * sm(1.3, 0.5, s) - 15 * k[f] * np.exp(-((s - 1.35) / 0.35) ** 2) + 18 * late[f] * sm(1.7, 2.6, s),
            lift=lambda f, s: 20 * k[f] * rise(s, 0.5, 1.66), roll=lambda f, s: -9 * k[f] * sm(1.5, 0.7, s), jaw=16 * k, nod=8 * k)
    m.hold(FEET, HOME + np.stack([0 * m.t, 0.05 * k], 1))
    return m


def death():
    """The front lifts once, drops, and he lies slack, a little over on one side, with the tail let go."""
    m = Move(1.5, False)
    up = keys(m, [0, 0.30, 0.78, 0.92, 1.05, 1.5], [0, 1.0, 0.03, 0.10, 0, 0])
    slack = keys(m, [0, 0.25, 1.15, 1.5], [0, 0, 1, 1])
    over = keys(m, [0, 0.35, 0.95, 1.5], [0, 0, 1, 1])
    jaw = keys(m, [0, 0.28, 0.80, 0.95, 1.5], [0, 20, 9, 6, 6])
    loose = lambda s: pchip([0, 0.45, 1.0, 1.7, 2.1, 2.5, 2.9, 3.2], [-24.0, -20.0, -2.0, 14.0, 4.0, -20.0, -44.0, -52.0], np.asarray(s, float).ravel()).reshape(np.shape(s))
    m.curve(lambda f, s: rest(s) * (1 - slack[f]) + loose(s) * slack[f] + 8 * up[f] * np.sin(3 * s) * sm(1.6, 0.8, s),
            lift=lambda f, s: 24 * up[f] * rise(s), roll=lambda f, s: 8 * over[f] * sm(1.7, 0.6, s), jaw=jaw, nod=-10 * up + 5 * over)
    m.hold(FEET, np.tile(HOME, (m.n, 1)))
    return m


def clips():
    return {"Idle": idle(), "Slither": slither(), "Attack": attack(), "Hit": hit(), "Death": death()}


# ------------------------------------------------------------------ the skin on the bones
def skin(co, W, mv, f):
    """The points of the skin at frame f of a move."""
    P = mv.places()[f]
    G = mv.G[f]
    out = np.zeros_like(co)
    for b in np.where(W.max(0) > 0)[0]:
        i = W[:, b] > 0
        k = mv.swell[f] if NAMES[b] == "ribs" else 1.0
        out[i] += W[i, b][:, None] * (((co[i] - J0[b]) * (k, 1, k)) @ G[b].T + P[b])
    return out
