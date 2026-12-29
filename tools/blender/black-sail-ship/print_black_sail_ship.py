"""The print of the black-sailed ship: one watertight solid, no supports, afloat in a base that is the water, by the ship prints' own steps (ships/ship_print.py).

    python tools/blender/black-sail-ship/print_black_sail_ship.py        (needs bpy, numpy, scipy)

4.175 mm to the metre, like every ship and train. For the printer her black sail is braced nearly in line with her and made a slab with thin arched webs under it, rope is left
out, her thirty oars lie on a ribbed slab of water, and her bow post, mast and steering oar are made two millimetres thick.
"""
import os
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ships"))
import ship_print as SP  # noqa: E402

AP = SP.AP
STAGED, PRINT = os.path.join(HERE, "staged"), os.path.join(HERE, "print")
os.makedirs(PRINT, exist_ok=True)
both = lambda f: [q for sg in (1, -1) for q in f(sg)]
OAR = [(i - 7) * .74 + .20 for i in range(15)]
TURN = 14                                      # degrees from fore-and-aft the yard is braced to
s, c = np.sin(np.radians(TURN)), np.cos(np.radians(TURN))
YARD = [(k * 4.35 * s, .04 + k * 4.35 * c, 9.5) for k in (-1, 1)]

KINDS = {"black-sail-ship": dict(
    label=["THE BLACK-SAILED SHIP"], v=.10, tris=90000, half=(4.95, -9.75, 9.75), drop=("black-sail-ship-far", "lid", "oars-*"),
    rig=[dict(pieces=("sail-black",), y=(-9, 9), at=(0, .04), turn=TURN, thick=.13, squash=.3)],
    masts=[((0, .04, .2), (0, .04, 11.6), .27)],
    rods=[((0, -8.44, -.4), (0, -8.40, 1.2), .24), ((0, -8.40, 1.1), (0, -8.36, 3.7), .23), (YARD[0], YARD[1], .17), ((.92, 6.25, 2.40), (1.50, 8.70, -.9), .18)],
    ops=both(lambda k: [{"op": "add", "xz": [(k * 1.3, -.3), (k * 4.50, -.3), (k * 4.50, -.02), (k * 1.3, .72)], "y": (-5.3, 5.7)}])
        + both(lambda k: [{"op": "add", "xz": [(k * 1.3, -.3), (k * 4.66, -.3), (k * 4.66, .10), (k * 1.3, .98)], "y": (y - .12, y + .12)} for y in OAR]),
    webs=[dict(half=.14, z=(0, 6), posts=[(8.75, 9.1, 2.3)]), dict(half=.14, z=(0, 6), posts=[(-9.1, -8.6, 3.1)])],
    braces=[dict(at=(0, .04), turn=TURN, half=.12, z=(.6, 9.6), posts=[(-3.6, -3.3, .6), (-1.9, -1.6, .6), (-.25, .25, .6), (1.6, 1.9, .6), (3.3, 3.6, .6)])])}


def load(kind, sk):
    """The ship with everything that hangs from the masthead (rope, yard, thin mast) taken off, her sail braced round, and the thick rods laid in."""
    real = SP.real_load

    def bare(k, q):
        V, T = real(k, q)
        _, w = np.unique(np.round(V, 4), axis=0, return_inverse=True)
        w = w.ravel()
        e = np.vstack([w[T[:, :2]], w[T[:, 1:]]])
        _, part = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(w.max() + 1,) * 2), directed=False)
        high = np.zeros(part.max() + 1)
        np.maximum.at(high, part[w], V[:, 2])
        aft = np.full(part.max() + 1, -99.0)
        np.maximum.at(aft, part[w], V[:, 1])
        mine = part[w[T[:, 0]]]
        return V, T[high[mine] < 6.2 if "ops" in q else aft[mine] < 1.2]                  # the whole ship, or a piece on its own: the sail without its sheets
    SP.real_load = bare
    V, F = SP.rigged(kind, sk)
    SP.real_load = real
    out, tri, n = [V], [F], len(V)
    for a, b, r in sk["rods"]:
        W, G = SP.tube(a, b, r, top=1.0)
        out.append(W)
        tri.append(G + n)
        n += len(W)
    return np.vstack(out), np.vstack(tri)


if __name__ == "__main__":
    AP.STAGED, AP.PRINT = STAGED, PRINT
    AP.KINDS.update(KINDS)
    AP.load = load
    AP.K = SP.K = 4.175
    if not AP.make("black-sail-ship")["ok"]:
        raise SystemExit("PRINT_FAILED")
