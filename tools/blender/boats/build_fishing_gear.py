"""What a fisher holds and what comes up, from docs/art/sheets/fishing-gear.md: the cane rod, its float and hook, the basket, the net gathered over an arm, and the five fish.

    python tools/blender/boats/build_fishing_gear.py            # writes staged/fishing-gear.glb and checks it

Every piece stands at its own origin, the way the game holds it, and they are laid out in a row only so the file can be looked at:
  rod          the grip at the origin, the cane straight along Blender -Y (glTF +Z). The game bends it.
  float, hook  hanging from the origin.        bundle   the net over a forearm, hanging from the origin.
  basket       standing on the origin.         fish-<kind>  the middle of the fish at the origin, nose along Blender -Y (glTF +Z), back up. The game bends the body.
The net itself, spread and thrown, is drawn by the page (docs/js/fishing.js), because it changes shape every moment it is in the air.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "airships"))
sys.path.insert(0, HERE)
import air_kit as A  # noqa: E402
import fish_kit as F  # noqa: E402
from mathutils import Matrix  # noqa: E402
from air_kit import CAT, Part, Vector, X, Y, Z, lathe, tube  # noqa: E402

V = lambda *p: Vector(p)
CFG = {
    "id": "fishing-gear", "seed": 21, "ground": -9.0,
    "materials": {
        "river": (F.pair("carp", "trout"), "#ffffff", 1.0, 256),
        "sea": (F.pair("tunny", "bream"), "#ffffff", 1.0, 256),
        "sardine": (F.cell("sardine"), "#ffffff", 1.0),
        "net": (F.tex_tangle, "#655439", 1.0),
        "wicker": (A.tex_wicker, "#b07f45", 1.0),
        "cane": (A.tex_grain(.9), "#b58c4e", .5),
        "rope": (A.C.tex_rope, "#a08a63", 0.30, 64),
        "red": (A.tex_grain(1.3, 22), "#9a3a2c", 1.0, 64),
        "cork": ("canvas", "#b98d58", 0.25, 64),
        "iron": ("iron", "#4a4743", 0.6, 64),
        "dark": (A.tex_grain(1.5, 8), "#5b4532", 1.0, 64),
    },
    "floor": .60, "reach": .5, "tris": 4200, "mb": .9,
    "sizes": [("rod's length", "b['rod'][1].y - b['rod'][0].y", 3.62, .1), ("tunny's length", "b['fish-tunny'][1].y - b['fish-tunny'][0].y", 2.0, .1), ("carp's length", "b['fish-carp'][1].y - b['fish-carp'][0].y", .6, .05)],
}
A.begin(CFG)
RI, SE, SA, NE, WI, CA, RO, RE, CO, IR, DK = (CAT[n] for n in ("river", "sea", "sardine", "net", "wicker", "cane", "rope", "red", "cork", "iron", "dark"))
rr = A.rng
pieces = {}

G = Part("fishing-gear")                                                                   # an empty hand's worth to hang the rest on: a wooden line winder
tube(G, DK, [V(0, 0, -.06), V(0, 0, .06)], [.012, .012], sides=6, caps=(True, True))
lathe(G, RO, V(0, 0, -.035), Z, X, [(0, .013, .013), (.01, .024, .024), (.06, .024, .024), (.07, .013, .013)], sides=8)
pieces["fishing-gear"] = (G, (0, 0, 0))

# ------------------------------------------------------------------ the rod
P = Part("rod")
o = V(1, 0, 0)
R0, R1 = .019, .0042
rad = lambda L: R0 + (R1 - R0) * min(1, max(0, L / 3.2)) ** .85
Ls = [-.42, -.2, 0, .3, .7, 1.1, 1.5, 1.9, 2.3, 2.65, 2.95, 3.2]
tube(P, CA, [o + V(0, -L, 0) for L in Ls], [rad(L) for L in Ls], sides=6, caps=(True, True))
for L in (.52, .9, 1.3, 1.7, 2.1, 2.5):                                               # the joints of the cane
    lathe(P, DK, o + V(0, -L + .012, 0), -Y, X, [(0, rad(L), rad(L)), (.010, rad(L) + .0045, rad(L) + .0045), (.024, rad(L) + .0045, rad(L) + .0045), (.032, rad(L), rad(L))], sides=6)
lathe(P, RO, o + V(0, .34, 0), -Y, X, [(0, .019, .019), (.01, .026, .026), (.20, .026, .026), (.25, .024, .024), (.44, .024, .024), (.45, .019, .019)], sides=8)
lathe(P, RE, o + V(0, -.115, 0), -Y, X, [(0, .019, .019), (.004, .023, .023), (.04, .023, .023), (.044, .019, .019)], sides=8)
pieces["rod"] = (P, tuple(o))

P = Part("float")
o = V(1.4, 0, 0)
lathe(P, CO, o + V(0, 0, -.12), Z, X, [(0, .006, .006), (.02, .024, .024), (.05, .034, .034), (.075, .034, .034)], sides=10, caps=(True, False))
lathe(P, RE, o + V(0, 0, -.045), Z, X, [(0, .034, .034), (.028, .028, .028), (.045, .010, .010)], sides=10)
tube(P, DK, [o + V(0, 0, -.16), o + V(0, 0, 0)], [.004, .004], sides=5, caps=(True, True))
pieces["float"] = (P, tuple(o))

P = Part("hook")
o = V(1.6, 0, 0)
tube(P, IR, [o, o + V(0, 0, -.045), o + V(.004, 0, -.062), o + V(.016, 0, -.070), o + V(.028, 0, -.062), o + V(.031, 0, -.044)], [.003, .003, .0032, .0032, .003, .001], sides=5, caps=(True, True))
A.ring_bar(P, IR, o + V(0, 0, .005), Y, .006, .002, seg=6, sides=3)
pieces["hook"] = (P, tuple(o))

P = Part("basket")
o = V(2.2, 0, 0)
F.basket(P, o, WI, RO)
pieces["basket"] = (P, tuple(o))

# ------------------------------------------------------------------ the net gathered over a forearm
P = Part("bundle")
o = V(3.0, 0, 0)
n, rows = 16, [(.05, .05, .05), (.03, .09, .08), (-.05, .10, .10), (-.25, .10, .10), (-.48, .12, .11), (-.70, .145, .13), (-.84, .15, .135)]
fold = lambda k, i: 1 + (.06 + .035 * i) * math.cos(k * math.pi) + .05 * math.sin(k * 1.9 + i)
ring = lambda i, k: o + V(rows[i][1] * fold(k, i) * math.cos(2 * math.pi * k / n), rows[i][2] * fold(k, i) * math.sin(2 * math.pi * k / n), rows[i][0] - (.05 * math.sin(k * 2.3) if i > 4 else 0))
for i in range(len(rows) - 1):
    for k in range(n):
        q = [ring(i, k), ring(i, (k + 1) % n), ring(i + 1, (k + 1) % n), ring(i + 1, k)]
        m = sum(q, V(0, 0, 0)) / 4 - o
        A.uvquad(P, NE, q, [((k % 3) / 3, (i % 3) / 3), ((k % 3 + 1) / 3, (i % 3) / 3), ((k % 3 + 1) / 3, (i % 3 + 1) / 3), ((k % 3) / 3, (i % 3 + 1) / 3)], V(m.x, m.y, 0), rr.uniform(.85, 1.1))
A.poly(P, NE, [ring(0, k) for k in range(n)], Z)
A.poly(P, DK, [ring(len(rows) - 1, k) for k in range(n)], -Z)
hem = [ring(len(rows) - 1, k) for k in range(n)]
tube(P, RO, hem + [hem[0]], [.010] * (n + 1), sides=4)
for k in range(0, n, 2):                                                                 # lead weights, a thumbnail each
    lathe(P, IR, hem[k] + V(0, 0, -.045), Z, X, [(0, .008, .008), (.012, .015, .015), (.035, .015, .015), (.045, .008, .008)], sides=5, caps=(True, True))
tube(P, RO, [o + V(.02, 0, .05), o + V(.09, .02, .02), o + V(.17, .05, -.18), o + V(.19, .04, -.42), o + V(.13, .10, -.55)], [.010] * 5, sides=4)
pieces["bundle"] = (P, tuple(o))

# ------------------------------------------------------------------ the five fish
turn = Matrix.Rotation(math.pi / 2, 4, "Z")
x = 4.0
for kind, cat, v, sides, st, cn in (("carp", RI, (0, .5), 8, 10, 26), ("trout", RI, (.5, 1.0), 8, 10, 26), ("bream", SE, (.5, 1.0), 8, 9, 26), ("sardine", SA, (0, 1), 6, 7, 18), ("tunny", SE, (0, .5), 12, 15, 44)):
    P = Part("fish-" + kind)
    F.fish(P, cat, kind, Matrix.Translation((x, 0, 0)) @ turn, sides=sides, stations=st, corners=cn, v=v)
    pieces["fish-" + kind] = (P, (x, 0, 0))
    x += .6
ok = A.end(CFG, pieces, {}, os.path.join(HERE, "staged", CFG["id"] + ".glb"))
sys.exit(0 if ok else 1)
