"""Method 4 for the villager (Corin Vale): the same signed-distance sculpt in steps. Measured off the sheet's front view (1.78 m = 700 px).
Facing -Y, Z up.   python sdf_villager.py STEP OUT.obj   STEP 1 body blockout, 2 clothes, cloak and kit, 3 face, hair, patches and colour."""
import sys, math
import numpy as np
from skimage import measure
step, out = int(sys.argv[1]), sys.argv[2]
RES = 0.012
xs = np.arange(-.80, .80, RES); ys = np.arange(-.55, .50, RES); zs = np.arange(-.02, 1.98, RES)
X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij"); P = np.stack([X, Y, Z], -1)
rng = np.random.RandomState(4)
def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def ell(c, r):
    q = (P - np.array(c)) / np.array(r); return (np.linalg.norm(q, axis=-1) - 1) * min(r)
def cone(a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float); ba = b - a; t = np.clip(((P - a) @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(P - (a + t[..., None] * ba), axis=-1) - (ra + (rb - ra) * t)
D = np.full(X.shape, 9.0); HARD = np.full(X.shape, 9.0); ID = np.zeros(X.shape, np.int8)
SKIN, SHIRT, WAIST, BREECH, WRAP, BOOT, CLOAK, HAIR, STAFF, LEATHER, RUST, PATCH = range(1, 13)
def add(f, k, i):
    global D, HARD, ID
    D = smin(D, f, k); m = f < HARD; ID = np.where(m, i, ID); HARD = np.minimum(HARD, f)

# STEP 1: the body, nude of kit: stands easy, left arm down, right hand up on the staff
for s in (-1, 1):
    add(cone((s * .10, -.07, .07), (s * .10, -.20, .05), .075, .06), .03, BOOT)           # boot toe
    add(cone((s * .10, -.01, .06), (s * .10, 0, .30), .075, .085), .03, BOOT)              # boot shaft (laced, mid-shin)
    add(cone((s * .10, 0, .29), (s * .10, 0, .45), .082, .075), .03, WRAP)                 # grey-green leg wrap
    add(cone((s * .10, 0, .44), (s * .10, 0, .92), .09, .105), .04, BREECH)                # thigh in breeches
add(ell((0, 0, .96), (.185, .115, .12)), .06, BREECH)
add(ell((0, 0, 1.10), (.165, .10, .13)), .06, SHIRT)
add(ell((0, -.005, 1.30), (.195, .115, .20)), .06, SHIRT)
for s in (-1, 1):
    add(ell((s * .19, 0, 1.46), (.075, .07, .07)), .04, SHIRT)                              # shoulders
add(cone((0, 0, 1.50), (0, -.01, 1.62), .058, .052), .04, SKIN)                           # neck
add(ell((0, -.005, 1.71), (.092, .105, .115)), .04, SKIN)                                 # head
# arms
add(cone((.20, 0, 1.45), (.265, 0, 1.19), .052, .046), .03, SHIRT)                         # left upper arm
add(cone((.265, 0, 1.19), (.29, -.03, 1.00), .046, .04), .03, SHIRT)                       # sleeve rolled to mid forearm
add(cone((.29, -.03, 1.00), (.30, -.05, .90), .036, .03), .02, SKIN)
add(ell((.305, -.055, .84), (.03, .035, .075)), .02, SKIN)                                 # left hand
add(cone((-.20, 0, 1.45), (-.27, -.04, 1.19), .052, .046), .03, SHIRT)                     # right upper arm
add(cone((-.27, -.04, 1.19), (-.32, -.20, 1.08), .046, .04), .03, SHIRT)
add(cone((-.32, -.20, 1.08), (-.335, -.27, 1.02), .036, .03), .02, SKIN)
add(ell((-.34, -.285, 1.00), (.033, .04, .07)), .02, SKIN)                                 # right hand on the staff

if step >= 2:
    # waistcoat: a front-only shell over the chest, belt and buckle
    ch = ell((0, -.005, 1.30), (.205, .125, .205)); ch = np.maximum(ch, Y - .035); ch = np.maximum(ch, np.abs(Z - 1.28) - .17)
    add(ch, .01, WAIST)
    belt = ell((0, -.005, 1.02), (.185, .118, .032)); add(belt, .01, LEATHER)
    add(ell((0, -.118, 1.02), (.03, .012, .028)), .005, PATCH)
    # neckerchief
    add(ell((0, -.012, 1.535), (.085, .08, .035)), .02, RUST); add(ell((0, -.075, 1.47), (.032, .02, .075)), .02, RUST)
    # patches on the breeches (right knee)
    add(np.maximum(ell((-.10, -.075, .66), (.05, .03, .055)), 0) + 0, .005, RUST) if False else None
    # cloak: open-fronted cone from shoulders to mid-calf, thickness 2.4 cm
    t = np.clip((1.50 - Z) / (1.50 - .36), 0, 1)
    rx = .21 + .26 * t ** .8; ry = .15 + .13 * t
    q = np.sqrt((X / rx) ** 2 + ((Y - .015) / ry) ** 2)
    fold = 1 + .06 * np.sin(np.arctan2(X, Y - .015) * 9 + Z * 8) * t
    shell = (np.abs(q * fold - 1)) * np.minimum(rx, ry) - .012
    shell = np.maximum(shell, (-(Y - .015)) - .45 * ry)                                        # open at the front
    shell = np.maximum(shell, np.maximum(Z - 1.52, .36 - Z + .03 * np.sin(X * 40) * (Z < .5)))   # ragged hem
    add(shell, .01, CLOAK)
    add(ell((0, .12, 1.52), (.12, .09, .10)), .04, CLOAK)                                       # hood hanging on the back
    # staff in the right hand, taller than Corin
    add(cone((-.345, -.285, 0), (-.345, -.285, 1.90), .018, .02), .005, STAFF)
    # satchel on the right hip, strap over the left shoulder
    sat = np.maximum(np.maximum(np.abs(X + .27) - .045, np.abs(Y + .02) - .11), np.abs(Z - .85) - .10) - .015
    add(sat, .005, LEATHER)
    for k in range(10):
        a = np.array((-.26, -.08, .88)); b = np.array((.15, -.12, 1.43)); p = a + (b - a) * k / 9
    add(cone((-.255, -.07, .93), (.14, -.12, 1.43), .011, .011), .005, LEATHER)

if step >= 3:
    # face: nose, brow, chin, ears; hair on top and to the shoulders at the back
    add(ell((0, -.105, 1.69), (.017, .028, .032)), .015, SKIN)
    add(ell((0, -.085, 1.745), (.075, .03, .018)), .015, SKIN)
    add(ell((0, -.08, 1.62), (.05, .04, .03)), .02, SKIN)
    for s in (-1, 1):
        add(ell((s * .092, -.005, 1.70), (.012, .025, .04)), .01, SKIN)
    hair = np.maximum(ell((0, .02, 1.735), (.103, .118, .125)), -.045 - Y)                         # skull cap, front left bare
    hair = smin(hair, np.maximum(ell((0, .075, 1.62), (.108, .075, .15)), -.02 - Y), .03)       # shoulder-length hair at the back
    hair = smin(hair, np.maximum(ell((0, -.045, 1.775), (.098, .04, .04)), 0), .02)            # fringe
    add(hair, .01, HAIR)

v, f, n, _ = measure.marching_cubes(D, 0.0, spacing=(RES,) * 3)
v = v + np.array([xs[0], ys[0], zs[0]])
print("mesh", len(v), "verts", len(f), "faces", "height", v[:, 2].max().round(3))
ix = np.clip(((v[:, 0] - xs[0]) / RES).round().astype(int), 0, len(xs) - 1); iy = np.clip(((v[:, 1] - ys[0]) / RES).round().astype(int), 0, len(ys) - 1)
iz = np.clip(((v[:, 2] - zs[0]) / RES).round().astype(int), 0, len(zs) - 1)
ids = ID[ix, iy, iz]
lin = lambda c: np.array(c)
pal = {0: (.5, .5, .5), SKIN: (.80, .60, .47), SHIRT: (.86, .78, .62), WAIST: (.47, .30, .18), BREECH: (.72, .60, .40), WRAP: (.38, .45, .42), BOOT: (.38, .25, .16),
       CLOAK: (.38, .47, .45), HAIR: (.20, .13, .09), STAFF: (.52, .38, .24), LEATHER: (.42, .26, .15), RUST: (.70, .32, .20), PATCH: (.70, .60, .30)}
col = np.array([lin(pal[int(i)]) for i in ids])
r = np.random.RandomState(2); ph = r.rand(4, 3) * 6.28
nz = sum(np.sin(v @ r.randn(3) * 18 + ph[i, 0]) for i in range(4)) / 4
col *= (.92 + .08 * nz)[:, None]
if step >= 3:                                   # cloak patches and rust knee patch
    for (cx, cy, cz, w, c) in ((.10, .27, 1.05, .08, (.62, .50, .30)), (-.12, .30, .80, .07, (.55, .30, .22)), (.08, .33, .60, .06, (.62, .50, .30)), (-.10, -.075, .64, .05, (.70, .32, .20))):
        m = (np.abs(v[:, 0] - cx) < w) & (np.abs(v[:, 2] - cz) < w) & (np.abs(v[:, 1] - cy) < .06)
        col[m] = lin(c)
with open(out, "w") as fh:
    for i, p in enumerate(v): fh.write("v %.4f %.4f %.4f %.4f %.4f %.4f\n" % (p[0], p[1], p[2], *col[i]))
    for t in f: fh.write("f %d %d %d\n" % (t[0] + 1, t[1] + 1, t[2] + 1))
