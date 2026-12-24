"""Method 4 - the sculpt, as a signed-distance sculpt in steps, so each step can be rendered from 6 angles and held against the sheet.
Measured off the approved sheet's front view (2.6 m = 686 px, so 1 px = 0.38 cm): head 150 px tall (0.57 m), shoulder to shoulder over arms 1.76 m,
knuckles at 595 px (knee height), legs 230 px (0.87 m) from crotch to floor, belly the widest point, feet 130 px wide.  Facing -Y, Z up.
    TripoSR-env python (scikit-image):  python sdf_troll.py STEP OUT.obj      STEP 1 blockout, 2 limbs and hands, 3 head, 4 surface + colour
"""
import sys, math
import numpy as np
from skimage import measure
step, out = int(sys.argv[1]), sys.argv[2]
rng = np.random.RandomState(11)
RES = 0.016
xs = np.arange(-1.15, 1.15, RES); ys = np.arange(-0.65, 0.7, RES); zs = np.arange(-0.02, 2.75, RES)
X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
P = np.stack([X, Y, Z], -1)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def ell(c, r):                      # ellipsoid, r = semi-axes, approximate SDF
    q = (P - np.array(c)) / np.array(r)
    return (np.linalg.norm(q, axis=-1) - 1) * min(r)


def cone(a, b, ra, rb):             # round cone from a to b
    a, b = np.array(a, float), np.array(b, float)
    ba = b - a; L2 = ba @ ba
    t = np.clip(((P - a) @ ba) / L2, 0, 1)
    r = ra + (rb - ra) * t
    return np.linalg.norm(P - (a + t[..., None] * ba), axis=-1) - r


def ell_rot(c, r, ax):              # ellipsoid tilted about X by ax degrees
    ca, sa = math.cos(math.radians(ax)), math.sin(math.radians(ax))
    d = P - np.array(c)
    y = d[..., 1] * ca - d[..., 2] * sa; z = d[..., 1] * sa + d[..., 2] * ca
    q = np.stack([d[..., 0] / r[0], y / r[1], z / r[2]], -1)
    return (np.linalg.norm(q, axis=-1) - 1) * min(r)


D = np.full(X.shape, 9.0)
def add(f, k=0.12):
    global D
    D = smin(D, f, k)

# ---- STEP 1: blockout - the big masses, true proportions off the sheet
for sx in (-1, 1):
    add(ell((sx * .31, -.10, .075), (.19, .31, .085)), .05)                        # feet
    add(cone((sx * .31, 0, .20), (sx * .33, -.03, .60), .22, .25), .05)            # shin and calf (thick, bowed)
    add(cone((sx * .33, -.03, .60), (sx * .29, 0.0, 1.20), .26, .29), .05)          # thigh
add(ell((0, .05, 1.30), (.46, .34, .28)), .08)                                     # pelvis and rump
add(ell((0, -.13, 1.50), (.46, .38, .40)), .14)                                    # the belly, widest point
add(ell((0, -.02, 1.88), (.54, .36, .42)), .14)                                    # chest
add(ell((0, .14, 2.06), (.50, .30, .26)), .14)                                     # upper-back hump
for sx in (-1, 1):
    add(ell((sx * .66, 0, 1.99), (.30, .27, .27)), .10)                            # round shoulders
add(cone((0, -.02, 2.10), (0, -.10, 2.30), .28, .26), .07)                         # neck
add(ell((0, -.13, 2.32), (.27, .28, .30)), .05)                                 # head (the top lands at about 2.62)

# ---- STEP 2: limbs and hands
if step >= 2:
    for sx in (-1, 1):
        add(cone((sx * .72, 0, 1.98), (sx * .86, -.05, 1.42), .23, .19), .07)       # upper arm
        add(ell((sx * .86, -.05, 1.42), (.19, .18, .19)), .05)                      # elbow
        add(cone((sx * .86, -.05, 1.42), (sx * .82, -.12, .95), .19, .16), .06)    # forearm
        add(ell((sx * .81, -.13, .78), (.17, .13, .26)), .05)                     # hand
        for i, fx in enumerate((-.085, -.03, .03, .085)):                         # four thick fingers, curled a little
            add(cone((sx * .81 + fx * 1.5, -.16, .64), (sx * .81 + fx * 1.6, -.24, .42 - abs(fx) * .8), .045, .036), .02)
        add(cone((sx * .73, -.16, .76), (sx * .71, -.26, .62), .04, .03), .02)      # thumb
        for tx in (-.11, -.055, 0, .055, .11):                                      # toes
            add(ell((sx * .31 + tx * 1.1, -.36, .05), (.036, .065, .04)), .03)
        add(ell((sx * .33, -.07, .60), (.17, .15, .16)), .07)                       # knees, knobbly
        add(ell((sx * .27, .12, .17), (.13, .13, .12)), .08)                        # heel

# ---- STEP 3: head and face
if step >= 3:
    add(ell((0, -.405, 2.43), (.22, .09, .06)), .035)                                 # heavy brow
    add(ell((0, -.47, 2.28), (.085, .10, .125)), .035)                              # big bulbous nose
    for sx in (-1, 1):
        add(ell((sx * .09, -.45, 2.21), (.055, .045, .05)), .025)                  # nostril wings
        add(ell((sx * .26, -.08, 2.36), (.035, .06, .11)), .03)                    # pointed ears
        add(ell((sx * .29, -.07, 2.48), (.022, .04, .08)), .02)                    # ear tips
        add(ell((sx * .16, -.39, 2.17), (.10, .08, .09)), .04)                      # cheeks
    add(ell((0, -.38, 2.07), (.16, .12, .10)), .04)                                 # heavy jaw
    add(ell((0, -.30, 2.01), (.15, .13, .09)), .04)                                 # chin and dewlap
    for sx in (-1, 1):                                                              # deep tired eye sockets under the brow
        sock = ell((sx * .10, -.40, 2.37), (.06, .05, .035))
        D = np.maximum(D, -sock + 0.012)

# ---- STEP 4: surface - lumpy skin, stony nodules, deep creases
Nn = []
if step >= 4:
    def noise(freq, seed, oct=3):
        r = np.random.RandomState(seed); out = np.zeros(X.shape)
        for o in range(oct):
            f = freq * 2 ** o; ph = r.rand(3) * 6.28; d = r.randn(3); d /= np.linalg.norm(d)
            out += np.sin((P @ d) * f + ph[0]) * np.sin((P @ r.randn(3)) * f * .7 + ph[1]) / (o + 1.2)
        return out
    D = D + 0.012 * noise(14, 1) + 0.006 * noise(40, 2)
    # nodules: round pale lumps scattered over the body, big on knees/shoulders/back
    near = np.where(np.abs(D) < 0.03)
    idx = rng.choice(len(near[0]), 420, replace=False)
    nod = np.full(X.shape, 9.0)
    for i in idx:
        c = np.array([X[near[0][i], near[1][i], near[2][i]], Y[near[0][i], near[1][i], near[2][i]], Z[near[0][i], near[1][i], near[2][i]]])
        if c[2] > 2.2 or c[2] < 0.15: continue                                         # not on the face or the soles
        rad = rng.choice([.03, .035, .045, .06])
        sub = (slice(max(0, near[0][i] - 6), near[0][i] + 7), slice(max(0, near[1][i] - 6), near[1][i] + 7), slice(max(0, near[2][i] - 6), near[2][i] + 7))
        d = np.linalg.norm(P[sub] - c, axis=-1) - rad
        nod[sub] = np.minimum(nod[sub], d)
        Nn.append(c)
    D = smin(D, nod + 0.0, 0.025)

v, f, n, _ = measure.marching_cubes(D, 0.0, spacing=(RES, RES, RES))
v = v + np.array([xs[0], ys[0], zs[0]])
v[:, 1] = v[:, 1]                       # y stays: -Y is the front
print("mesh", len(v), "verts", len(f), "faces", "top", v[:, 2].max().round(3))
cols = None
if step >= 4:
    # colour: olive-grey / ochre, moss on top-facing, high and back-facing parts; nodules paler; roots wrap added in Blender
    lin = lambda c: np.array(c)
    olive, ochre, moss, pale = lin([.43, .43, .35]), lin([.66, .54, .33]), lin([.37, .42, .25]), lin([.72, .64, .45])
    r = np.random.RandomState(5)
    def vn(freq, seed):
        r = np.random.RandomState(seed); ph = r.rand(5, 3) * 6.28; o = np.zeros(len(v))
        for i in range(5):
            d = r.randn(3); d /= np.linalg.norm(d); o += np.sin(v @ d * freq * (1 + i * .6) + ph[i, 0]) / (1 + i * .5)
        return o / 2.5
    t = np.clip(.5 + vn(7, 1) * .6, 0, 1)[:, None]
    col = olive * (1 - t) + ochre * t
    nrm = n[:, ::-1] * 1.0
    nrm = np.stack([n[:, 0], n[:, 1], n[:, 2]], 1)
    mw = np.clip((nrm[:, 2] * .8 + (v[:, 2] - 1.2) * .7 + (v[:, 1] + .02) * 1.4 + vn(11, 3) * .4) - .45, 0, 1) * 2.2
    mw = np.clip(mw, 0, 1)[:, None]
    col = col * (1 - mw) + moss * mw
    if Nn:
        dn = np.min(np.stack([np.linalg.norm(v - c, axis=1) for c in Nn[:200]], 1), 1)
        col = col * (1 - np.clip(1.2 - dn / .06, 0, 1)[:, None] * .5) + pale * (np.clip(1.2 - dn / .06, 0, 1)[:, None] * .5)
    col *= (.85 + .15 * np.clip(.5 + vn(35, 4), 0, 1))[:, None]
    cols = np.clip(col, 0, 1)
with open(out, "w") as fh:
    for i, p in enumerate(v):
        # OBJ: facing -Y, Z up  (Blender's OBJ import converts Y-up; write it so import with forward=Y up=Z keeps coordinates)
        fh.write("v %.4f %.4f %.4f%s\n" % (p[0], p[1], p[2], (" %.4f %.4f %.4f" % tuple(cols[i])) if cols is not None else ""))
    for t in f:
        fh.write("f %d %d %d\n" % (t[0] + 1, t[1] + 1, t[2] + 1))
