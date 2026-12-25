"""Old Tunny (VEH-20), from docs/art/sheets/old-tunny.md: the small open fishing boat, one leaning yard and a patched sail, with room amidships to fish.

    python tools/blender/boats/build_old_tunny.py            # writes staged/old-tunny.glb (with `old-tunny-far`, the light copy for a boat seen across the bay) and checks it

The origin is on the waterline amidships; the keel is 0.45 m under it. The bow faces Blender -Y (glTF +Z) and her own left (port) is +X.

Pieces that move: `sail` (yard, sail and sheet) swings about Z on the mast; `rudder` and its tiller about Z on the stern post; `oar-1` (port) and `oar-2`
lie stowed on the rail, blades forward, and turn about Z on their rowlocks; `net-heap`, `rod`, `basket-1`, `basket-2` can be taken away; `catch-1` and
`catch-2` are a full basket's fish, standing on the basket's floor, for the game to sink for a third and two thirds.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "airships"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ships"))
sys.path.insert(0, HERE)
import air_kit as A  # noqa: E402
import fish_kit as F  # noqa: E402
from mathutils import Matrix  # noqa: E402
from air_kit import CAT, Part, Vector, X, Y, Z, beam, box, lathe, tube, panel, quad, rope  # noqa: E402

FAR = "--far" in sys.argv
V = lambda *p: Vector(p)


# ------------------------------------------------------------------ her own painted textures
def tex_planks(h, w, inset):
    """Three strakes a tile, u along the boat: long grain, a tarred seam between strakes, pegs in rows and a butt joint here and there."""
    u, v = A._uv(h, w, inset)
    r = np.random.default_rng(4)
    n = 3
    k = np.floor(v * n).astype(int) % n
    fv = (v * n) % 1.0
    g = A._seamless(A._swatch("timber", h, w, 1.25))
    g = np.clip(g, .55, 1.35) * np.array([1.0, .90, 1.07])[k]
    g = g * (1 + .07 * np.sin(v * 2 * np.pi * 21 + 1.4 * np.sin(u * 2 * np.pi * 2)))
    edge = np.minimum(fv, 1 - fv)
    g = np.where(edge < .035, .34, np.where(edge < .075, g * .80, g))
    g = np.where((fv > .075) & (fv < .13), g * 1.10, g)
    for j, off in enumerate((.12, .62, .37)):                                      # pegs, two abreast, and one butt joint to a strake
        for q in (off, off + .5):
            du = np.abs(((u - q + .5) % 1.0) - .5) * 1.9
            for pv in (.30, .70):
                d = np.hypot(du, (v * n - j - pv) * .165)
                g = np.where(d < .013, .40, np.where(d < .019, g * 1.15, g))
        g = np.where((k == j) & (np.abs(((u - off - .22 + .5) % 1.0) - .5) < .0035), .36, g)
    warm = np.array([.02, -.02, .035])[k]
    return np.stack([g * (1 + warm), g, g * (1 - 1.5 * warm)], axis=-1)


YARD0, YARD1 = (-.04, -2.62, 1.12), (.40, 1.66, 5.72)
CLEW3 = (.62, 1.16, 1.80)


def yard3(f):
    """A point f along the yard's middle line; it bends a little under the sail."""
    k = np.sin(np.pi * f)
    return [a + (b - a) * f + c * k for a, b, c in zip(YARD0, YARD1, (0, .06, -.06))]


def sail_yz(v, w):
    """Along her and up, for v (0 the peak, 1 the foot) and w (0 the yard, 1 the leech)."""
    f = .965 + (.075 - .965) * v
    ly, lz = yard3(f)[1] + .035, yard3(f)[2] - .045
    py, pz = yard3(.965)[1:]
    ey, ez = py + (CLEW3[1] - py) * v - .34 * np.sin(np.pi * v), pz + (CLEW3[2] - pz) * v
    return ly + (ey - ly) * w, lz + (ez - lz) * w + .40 * np.sin(np.pi * w) * v ** 3


def tex_sail(h, w, inset):
    """The whole sail in one picture, painted where each thing really falls on the cloth: `sail_yz` is the same sum the mesh is built with, seen from the side."""
    wd, up = A._uv(h, w, inset)                                                     # wd: yard to leech, up: 0 the foot, 1 the peak
    wd, vv = np.clip(wd, 0, 1), 1 - np.clip(up, 0, 1)
    y, z = sail_yz(vv, wd)
    foot = sail_yz(1.0, wd)[1]
    wide = np.hypot(3.6 * vv, .1)
    a = np.clip(A._swatch("canvas", h, w, .8), .72, 1.22)
    a = a * (.90 + .20 * A.bh.fbm(h, w, 5, 9, 4, 31)) * (.92 + .16 * A.bh.fbm(h, w, 3, 5, 3, 8))
    q = np.abs(((y / .60) % 1.0) - .5) * .60                                         # cloths 0.6 m wide, hanging upright, sewn edge to edge
    seam = .30 - q
    a = np.where(seam < .008, .58, np.where(seam < .028, a * .88, a))
    a = np.where((seam < .022) & (seam > .009) & (((z / .06) % 1.0) < .45), a * .74, a)
    d = np.minimum(np.minimum(wd * wide, (1 - wd) * wide), np.maximum(0, z - foot))   # hems all round
    a = np.where(d < .05, a * .80, a)
    a = np.where((d < .062) & (d > .048) & ((((y + z) / .06) % 1.0) < .5), .45, a)
    for cy, cz, k in ((1.16, 1.80, 1.0), (-2.30, 1.35, .9)):                         # creases run out from the corners that take the strain
        ang = np.arctan2(z - cz, y - cy)
        r = np.hypot(y - cy, z - cz)
        a = a * (1 - .15 * k * np.clip(1.25 - r / 2.4, 0, 1) * (.5 + .5 * np.sin(ang * 34 + 1.7 * np.sin(ang * 9))) ** 2)
    a = a * (1 - .15 * np.clip(1 - (z - foot) / .8, 0, 1)) * (1 - .14 * np.clip(1 - wd / .12, 0, 1))
    c = a[..., None] * np.array([1.0, .985, .93])
    for py, pz, pw, ph, tone, tilt in ((.78, 4.05, .50, .62, (.84, .72, .56), .06), (-.42, 2.78, .46, .50, (.78, .66, .50), .10), (.66, 2.33, .50, .52, (.76, .61, .44), -.03)):
        qx = (y - py) * math.cos(tilt) + (z - pz) * math.sin(tilt)
        qy = -(y - py) * math.sin(tilt) + (z - pz) * math.cos(tilt)
        ex, ey = pw / 2 - np.abs(qx), ph / 2 - np.abs(qy)
        e = np.minimum(ex, ey)
        inn = e > 0
        run = np.where(ex < ey, qy, qx)
        st = (e > -.030) & (e < .045) & (((run / .075) % 1.0) < .30)
        for i in range(3):
            ch = c[..., i]
            ch = np.where((e > -.035) & (e <= 0), ch * .74, ch)
            ch = np.where(inn, a * tone[i], ch)
            ch = np.where(inn & (e < .012), ch * .55, ch)
            c[..., i] = np.where(st, .25, ch)
    return c


def tex_eye(h, w, inset):
    """The painted eye, in the eye's own outline: u from the inner corner (at the stem) to the long tail, v across it from lid to lid."""
    u, v = A._uv(h, w, inset)
    f = v * 2 - 1
    hx = .80
    ey = f * eye_half(u) + 0.0
    ex = (u - .40) * hx
    out = np.ones((h, w, 3)) * np.array((.93, .90, .82))
    red, black = np.array((.60, .16, .13)), np.array((.10, .08, .07))
    edge = np.minimum((1 - np.abs(f)) * eye_half(u), np.minimum(u, 1 - u) * hx * .45)
    r = np.hypot(ex, ey - .008)
    out = np.where((r < .118)[..., None], black, out)
    out = np.where((r < .105)[..., None], np.array((.50, .27, .10)), out)
    out = np.where((r < .062)[..., None], black, out)
    out = np.where((np.hypot(ex + .03, ey - .035) < .014)[..., None], np.array((.95, .93, .88)), out)
    out = np.where((edge < .040)[..., None], black, out)
    out = np.where((edge < .032)[..., None], red, out)
    return out * (np.clip(A._swatch("timber", h, w, .5), .75, 1.15) * (.95 + .1 * A.bh.fbm(h, w, 6, 6, 3, 5)))[..., None]


def eye_half(u):
    """Half the eye's height along it, in metres."""
    u = np.clip(u, 0, 1)
    return .185 * np.sin(np.pi * np.minimum(1, u ** .62)) ** .8 * (1 - .25 * u) + .010


def tex_wicker_big(h, w, inset):
    return A.tex_wicker(h, w, inset)


CFG = {
    "id": "old-tunny" + ("-far" if FAR else ""), "seed": 20, "ground": -9.0,
    "materials": {
        "planks": (tex_planks, "#a8763c", 1.0, 256),
        "sail": (tex_sail, "#c6964f", 1.0, 256),
        "timber": (A.tex_grain(1.8), "#9c7647", 1.1),
        "deck": (A.tex_boards(2, .03, 11, False), "#8f6c44", 1.0, 64),
        "eye": (tex_eye, "#ffffff", 1.0),
        "net": (F.tex_tangle, "#655439", 1.0),
        "wicker": (tex_wicker_big, "#b07f45", 1.0),
        "fish": (F.pair("bream", "sardine"), "#ffffff", 1.0),
        "red": (A.tex_grain(1.3, 22), "#9a3a2c", 1.0, 64),
        "dark": (A.tex_grain(1.5, 8), "#5b4532", 1.0, 64),
        "rope": (A.C.tex_rope, "#a08a63", 0.30, 64),
        "iron": ("iron", "#3e3b38", 0.6, 64),
        "clay": ("canvas", "#a9562f", 0.9, 64),
        "cork": ("canvas", "#b98d58", 0.25, 64),
    },
    "stain": {"planks": (.20, 1.5), "timber": (.16, 1.4), "deck": (.24, .8), "red": (.22, .9), "clay": (.18, .3)},
    "floor": .50, "reach": 1.5, "tris": 1000 if FAR else 8000, "mb": 1.25,
    "moving_out": ("lid", "rudder", "rod", "sail", "oar-1", "oar-2", "net-heap"),
    "sizes": [("stem to stern", "hi.y - lo.y", 7.0, .06), ("across the rail", "hi.x - lo.x", 2.42, .12), ("keel under the water", "lo.z", -.45, .02),
              ("yard over the water", "b['sail'][1].z", 5.75, .06)],
}
A.begin(CFG)
PL, SA, TI, DE, EY, NE, WI, FI, RE, DK, RO, IR, CL, CO = (CAT[n] for n in ("planks", "sail", "timber", "deck", "eye", "net", "wicker", "fish", "red", "dark", "rope", "iron", "clay", "cork"))
rr = A.rng
H = Part("old-tunny")


def wrap(P, c, org, d, r, th, turns, sides=6):
    """Rope served round a spar: one turned skin with a ridge to a turn, a tenth of the triangles of a real coil."""
    rows = [(0, r, r)]
    for i in range(turns):
        rows += [((i + .5) * th * 2, r + th * 1.5, r + th * 1.5), ((i + 1) * th * 2, r + th * .4, r + th * .4)]
    d = Vector(d).normalized()
    lathe(P, c, Vector(org) - d * th * turns, d, X if abs(d.x) < .8 else Z, rows, sides=sides)


def bob(P, c, p, d, r=.046, L=.10, sides=6):
    """A cork float."""
    d = Vector(d).normalized()
    lathe(P, c, Vector(p) - d * L / 2, d, Z if abs(d.z) < .8 else X, [(0, r * .55, r * .55), (L * .28, r, r), (L * .72, r, r), (L, r * .55, r * .55)][::1] if sides > 5 else [(0, r * .5, r * .5), (L * .5, r * 1.05, r * 1.05), (L, r * .5, r * .5)], sides=sides, caps=(True, True))

# ------------------------------------------------------------------ the hull: s runs bow (0) to stern (1), t keel (0) to rail (1)
FULL = .55                                                                          # where along her she is widest
HALF = 1.17
SHARE = [(0, .04), (.10, .38), (.24, .68), (.42, .88), (.62, .97), (.82, 1.0), (1.0, 1.0)]  # the round section amidships


def far_s(s):
    return (FULL - s) / FULL if s < FULL else (s - FULL) / (1 - FULL)


def breadth(s):
    e = far_s(s)
    return HALF * max(0.0, 1 - e ** (2.25 if s < FULL else 2.5)) ** .82


def rail_z(s):
    e = far_s(s)
    return .55 + (.40 if s < FULL else .27) * e ** 2.1


def keel_z(s):
    return -.45 + .05 * far_s(s) ** 4


def share(t, s):
    for (t0, w0), (t1, w1) in zip(SHARE, SHARE[1:]):
        if t <= t1 + 1e-9:
            r = w0 + (w1 - w0) * (t - t0) / (t1 - t0)
            break
    vee = t ** .95                                                                   # the ends are a plain V
    k = far_s(s) ** 2.0 * .80
    return r * (1 - k) + vee * k


def hull(s, t, sg=1, grow=0.0):
    x = breadth(s) * share(t, s) + grow
    y0 = -2.98 - .44 * t ** .9
    y1 = 2.98 + .36 * t ** .9
    z = keel_z(s) + (rail_z(s) - keel_z(s)) * t
    return V(sg * max(.028, x), y0 + (y1 - y0) * s, z)


def s_at(y, t=1.0):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if hull(m, t).y < y else (lo, m)
    return (lo + hi) / 2


def inside(s, z, thick=.06):
    """Half the room inside her at height z."""
    t = (z - keel_z(s)) / (rail_z(s) - keel_z(s))
    return max(.02, breadth(s) * share(min(1, max(0, t)), s) - thick)


ST = [0, .07, .2, .36, .54, .72, .88, 1.0] if FAR else [0, .025, .06, .11, .18, .26, .35, .45, .55, .65, .74, .82, .89, .945, .98, 1.0]
TT = [0, .24, .62, .845, 1.0] if FAR else [0, .10, .24, .42, .62, .845, 1.0]
for sg in (1, -1):
    for i, (t0, t1) in enumerate(zip(TT, TT[1:])):
        top = i == len(TT) - 2
        run = rr.uniform(0, 2)
        for s0, s1 in zip(ST, ST[1:]):
            a, b, c, d = hull(s0, t0, sg), hull(s1, t0, sg), hull(s1, t1, sg), hull(s0, t1, sg)
            mid = (a + b + c + d) / 4
            y0, y1 = (a.y + d.y) / 2 + 4, (b.y + c.y) / 2 + 4
            H.tone = 1.02 if top else (.78 + .26 * t1)
            n = V(sg, (-.8 if s0 < .1 else .8 if s1 > .9 else 0), -.3)
            if top:
                panel(H, RE, a, b, c, d, (1.6, .5), n, jitter=.05, off=y0)
            else:
                A.uvquad(H, PL, [a, b, c, d], [((y0 / 1.9) % 1, (i % 3) / 3), 0, 0, 0] if 0 else None or
                         [(u, w) for u, w in (((y0 / 1.9) - math.floor(y0 / 1.9 + 1e-6), (i % 3) / 3), (min(1, (y1 / 1.9) - math.floor(y0 / 1.9 + 1e-6)), (i % 3) / 3),
                                              (min(1, (y1 / 1.9) - math.floor(y0 / 1.9 + 1e-6)), (i % 3 + 1) / 3), ((y0 / 1.9) - math.floor(y0 / 1.9 + 1e-6), (i % 3 + 1) / 3))], n, H.tone * rr.uniform(.96, 1.04))
H.tone = 1.0

# keel, stem post and stern post in one run, square in section
tone = lambda k: setattr(H, "tone", k)
stem = [hull(0, t) * 1 for t in (0, .3, .65, 1.0)]
spine = [V(0, -3.49, 1.50), V(0, -3.445, 1.10), V(0, -3.41, .80), V(0, -3.32, .40), V(0, -3.16, -.05), V(0, -3.00, -.36), V(0, -2.82, -.395), V(0, 0, -.395),
         V(0, 2.84, -.395), V(0, 3.00, -.36), V(0, 3.12, -.05), V(0, 3.28, .45), V(0, 3.38, .84), V(0, 3.43, 1.02)]
spine = [V(p.x, p.y * 1.0, p.z) for p in spine]
axes = []
for i, p in enumerate(spine):
    d = (spine[min(i + 1, len(spine) - 1)] - spine[max(i - 1, 0)]).normalized()
    axes.append((X, X.cross(d).normalized()))
A.sweep(H, TI, spine, axes, .058, .055)
if not FAR:
    box(H, TI, spine[0] + V(0, .01, .02), (.15, .15, .07), rot=Matrix.Rotation(-.17, 3, "X"))
    for z0 in (.62, .16):                                                              # iron straps where the planks meet the stem
        yy = -3.40 if z0 > .5 else -3.24
        box(H, IR, (0, yy, z0), (.134, .11, .035), rot=Matrix.Rotation(.3, 3, "X"))

# rail cap, rubbing strips
RS = ST if FAR else ST
for sg in (1, -1):
    for t, ha, hb, c, up in ((1.0, .052, .026, TI, .018), (.845, .022, .022, TI, 0)) if not FAR else ((1.0, .05, .025, TI, .02),):
        pts = [hull(s, t, sg, .008) + V(0, 0, up) for s in RS[1:-1]]
        pts = [V(sg * .035, hull(0, t).y + .03, hull(0, t).z + up)] + pts + [V(sg * .035, hull(1, t).y - .03, hull(1, t).z + up)]
        ax = []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = d.cross(Z).normalized()
            ax.append((side, side.cross(d).normalized()))
        A.sweep(H, c, pts, ax, ha, hb)

FLOOR = -.20
if not FAR:
    # the inside planking, down to the bottom boards
    tone(.80)
    for sg in (1, -1):
        for i, (t0, t1) in enumerate(((.22, .42), (.42, .62), (.62, .82), (.82, 1.0))):
            for s0, s1 in zip(ST[1:-1], ST[2:-1]):
                q = [hull(s, t, sg, -.045 if s not in (ST[1], ST[-2]) else -.02) for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))]
                for p in q:
                    p.x = sg * max(.02, sg * p.x)
                mid = sum(q, Vector()) / 4
                y0, y1 = q[0].y + 4, q[1].y + 4
                b0 = math.floor(y0 / 1.9 + 1e-6)
                k = (i % 3) / 3
                A.uvquad(H, PL, q, [(y0 / 1.9 - b0, k), (min(1, y1 / 1.9 - b0), k), (min(1, y1 / 1.9 - b0), k + 1 / 3), (y0 / 1.9 - b0, k + 1 / 3)], V(-sg, 0, .3), H.tone * rr.uniform(.94, 1.05))
    # ribs
    tone(.92)
    for y in (-2.65, -2.25, -1.62, -.70, -.22, .26, .74, 1.95, 2.42, 2.78):
        for sg in (1, -1):
            s = s_at(y, .6)
            pts = [hull(s, t, sg, -.075) for t in (.24, .48, .74, .985)]
            for p in pts:
                p.y = y
                p.x = sg * max(.05, sg * p.x)
            for p, q in zip(pts, pts[1:]):
                w = V(0, .038, 0)
                nn = V(-(q - p).z * sg, 0, (q - p).x * sg).normalized() * 1
                nn = nn if nn.x * sg < 0 else -nn
                o = -nn * .05
                quad(H, TI, [p - w, p + w, q + w, q - w], nn)
                quad(H, TI, [p - w, q - w, q - w + o, p - w + o], (0, -1, 0))
                quad(H, TI, [p + w, q + w, q + w + o, p + w + o], (0, 1, 0))
    # bottom boards
    tone(.88)
    ys = [-2.70, -2.2, -1.6, -1.0, -.4, .3, 1.0, 1.7, 2.3, 2.78]
    for y0, y1 in zip(ys, ys[1:]):
        w0, w1 = (min(inside(s_at(y, .35), FLOOR, .05), .92) for y in (y0, y1))
        n = 4
        for i in range(n):
            f0, f1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
            A.uvquad(H, DE, [V(w0 * f0, y0, FLOOR), V(w0 * f1, y0, FLOOR), V(w1 * f1, y1, FLOOR), V(w1 * f0, y1, FLOOR)], [(0, 0), (1, 0), (1, 1), (0, 1)], Z, rr.uniform(.80, 1.0))

    def bench(y0, y1, z, t=.045, c=DE, tn=1.0):
        w0, w1 = inside(s_at(y0, .8), z, .05), inside(s_at(y1, .8), z, .05)
        P = H
        q = [V(-w0, y0, z), V(w0, y0, z), V(w1, y1, z), V(-w1, y1, z)]
        d = V(0, 0, -t)
        was, P.tone = P.tone, tn
        n = max(1, round((y1 - y0) / .15))
        for i in range(n):                                                             # its boards run across her
            f0, f1 = i / n, (i + 1) / n
            a, b, c1, d1 = q[0].lerp(q[3], f0), q[1].lerp(q[2], f0), q[1].lerp(q[2], f1), q[0].lerp(q[3], f1)
            panel(P, TI, a, b, c1, d1, (1.8, .3), Z, off=rr.uniform(0, 1.5), jitter=.10)
        quad(P, TI, [q[0], q[1], q[1] + d, q[0] + d], (0, -1, 0))
        quad(P, TI, [q[3], q[2], q[2] + d, q[3] + d], (0, 1, 0))
        quad(P, DK, [p + d for p in q], -Z)
        P.tone = was
    bench(-2.02, -1.80, .27)
    bench(-1.19, -.92, .26)                                                             # the mast stands through this one
    bench(1.18, 1.76, .27, tn=.96)                                                      # broad, for the baskets and the net
    bench(-3.10, -2.50, .36, tn=.94)                                                     # a little deck in the bow
    bench(2.45, 3.08, .34, tn=.94)                                                       # and the steersman's seat in the stern
    for y, z in ((-1.91, .24), (-1.05, .23), (1.47, .24)):                                # a post under each bench
        box(H, TI, (0 if y > 0 else .0, y, (z + FLOOR) / 2 - .02), (.07, .07, z - FLOOR - .02), skip=(0, 1))
    tone(1.0)
    # rowlock pins and mooring posts on the rail
    for y, h in ((-2.62, .20), (2.52, .18)):
        for sg in (1, -1):
            p = hull(s_at(y), 1.0, sg)
            lathe(H, TI, p + V(-sg * .02, 0, -.02), V(sg * .10, 0, 1), X, [(0, .036, .036), (h * .70, .032, .032), (h * .76, .046, .046), (h, .036, .036)], sides=6, caps=(False, True))
OARLOCK = .12
for sg in (1, -1):
    if FAR:
        break
    for dy in (-.075, .075):
        p = hull(s_at(OARLOCK + dy), 1.0, sg)
        beam(H, TI, p + V(0, 0, .02), p + V(0, 0, .17), .034, .034)

# ------------------------------------------------------------------ the mast and what holds it
MF, MT = V(0, -1.055, -.36), V(0, -1.25, 4.10)
mast = lambda z: MF.lerp(MT, (z - MF.z) / (MT.z - MF.z))
tone(.92)
lathe(H, DK if FAR else TI, MF, MT - MF, X, [(0, .078, .078), (1.2, .076, .076), (4.38, .056, .056), (4.40, .072, .072), (4.47, .062, .062)], sides=5 if FAR else 9, caps=(False, True))
tone(1.0)
if not FAR:
    for z, n in ((.42, 4), (1.62, 2), (3.90, 4)):                                     # served with rope
        wrap(H, RO, mast(z), MT - MF, .074, .014, n, 8)
    for sg, y in ((1, -.45), (-1, -.45), (1, -1.75), (-1, -1.75)):                    # shrouds
        p = hull(s_at(y), .97, sg, -.03)
        rope(H, mast(3.90), p, r=.011, sag=0, n=1)
        A.knot(H, p + V(0, 0, .03), .034)

# ------------------------------------------------------------------ the sail on its long yard (one piece, turning on the mast)
S = Part("sail")
yard = lambda f: V(*yard3(f))
yr = lambda f: .030 + .022 * math.sin(math.pi * min(1, f * 1.1 + .06))
n = 4 if FAR else 11
tube(S, TI, [yard(i / n) for i in range(n + 1)], [yr(i / n) for i in range(n + 1)], sides=4 if FAR else 7, caps=(True, True))
if not FAR:
    for i in range(1, 15):                                                              # the yard's lashings and the sail's lacing round it
        f = i / 15
        d = (yard(f + .01) - yard(f - .01)).normalized()
        wrap(S, RO, yard(f), d, yr(f) + .002, .013, 1 if i % 4 else 2, 6)
CLEW = V(*CLEW3)


def cloth(v, w):
    """v: 0 at the peak, 1 at the foot; w: 0 at the yard, 1 at the leech."""
    f = .965 + (.075 - .965) * v
    x = yard(f).x + (yard(.965).x + (CLEW.x - yard(.965).x) * v - yard(f).x) * w
    x += .34 * math.sin(math.pi * w ** .85) * (.25 + .75 * math.sin(math.pi * min(1, v * .62 + .10))) * min(1, v * 1.6)
    y, z = sail_yz(v, w)
    return V(x, y, z)


NV, NW = (4, 2) if FAR else (12, 8)
g = [[S.bm.verts.new(cloth(max(i, .12) / NV, j / NW)) for j in range(NW + 1)] for i in range(NV + 1)]
r0 = A.bh.tile_uv_rect("sail")
S.smooth = True
for i in range(NV):
    for j in range(NW):
        ids = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
        f = S.face([g[a][b] for a, b in ids], SA)
        for l in f.loops:
            a, b = next(q for q in ids if g[q[0]][q[1]] is l.vert)
            l[S.uv].uv = (r0[0] + b / NW * (r0[2] - r0[0]), r0[1] + (1 - max(a, .12) / NV) * (r0[3] - r0[1]))
        f[S.keep] = 1
        f.normal_update()
        if f.normal.x < 0:
            f.normal_flip()
if not FAR:
    edge = [cloth(1, j / 8) for j in range(9)]
    tube(S, RO, edge, [.011] * 9, sides=3)
    tube(S, RO, [cloth(max(i, .12) / 8, 1) for i in range(9)], [.011] * 9, sides=3)
    A.ring_bar(S, IR, CLEW + V(0, .03, -.02), X, .035, .009, seg=8, sides=3)
    cleat = V(.86, 2.42, .70)
    rope(S, CLEW + V(0, .05, -.03), cleat, r=.010, sag=.06, n=4)                          # the sheet, to the port quarter
    rope(S, yard(0), V(.03, -3.22, .93), r=.011, sag=.02, n=2)                             # the tack, to the stem
    rope(S, yard(0), V(-.25, -2.95, .84), r=.009, sag=.02, n=1)
    rope(S, mast(3.98) + V(.06, 0, 0), yard(.52), r=.011, n=1)                              # halyard and lift
    rope(S, mast(3.98) + V(.06, 0, 0), yard(.30), r=.009, n=1)
    wrap(S, RO, yard(.345) * .5 + mast(yard(.345).z) * .5, MT - MF, .115, .013, 2, 8)
    rope(S, yard(.985), yard(.985) + V(.02, .05, -.42), r=.008, sag=.03, n=2)
    A.knot(S, yard(.985) + V(.02, .05, -.42), .022)

# ------------------------------------------------------------------ rudder and tiller
R = Part("rudder")
hinge = V(0, 3.30, 0)
edge = [(3.10, -.40), (3.20, -.05), (3.35, .45), (3.45, .84), (3.49, 1.10), (3.55, 1.24), (3.63, 1.24), (3.67, 1.08), (3.65, .72), (3.68, .42), (3.78, .16), (3.85, -.08), (3.85, -.26), (3.76, -.39), (3.58, -.45), (3.32, -.45)]
edge = [(y + .015, z) for y, z in edge]
A.prism(R, TI, [V(0, y, z) for y, z in edge], (.052, 0, 0))
if not FAR:
    for z, y in ((.05, 3.235), (.72, 3.425)):
        box(R, IR, (0, y + .09, z), (.075, .26, .045), rot=Matrix.Rotation(.20, 3, "X"))
    tube(R, TI, [V(0, 3.62, 1.10), V(0, 3.40, 1.16), V(0, 3.05, 1.16), V(0, 2.65, 1.07), V(0, 2.28, 1.02), V(0, 2.12, 1.05)], [.030, .032, .030, .026, .023, .026], sides=6, caps=(True, True))

pieces = {CFG["id"]: (H, (0, 0, 0)), "sail": (S, (0, mast(2.6).y, 0)), "rudder": (R, hinge)}
empties = {"helm": (-.10, 2.02, FLOOR), "cast": (.42, .10, FLOOR), "haul": (.62, .55, FLOOR), "gangway": (-1.22, .55, .60), "bow": (0, -3.5, .8), "stern": (0, 3.43, .8)}

# ------------------------------------------------------------------ painted eyes
for sg in (1, -1):
    m = 4 if FAR else 12
    ey0, ey1, ez = -3.06, -2.20, .27
    P0 = lambda u, f: None

    def on(u, f):
        y = ey0 + (ey1 - ey0) * u
        z = ez + .10 * (1 - u) ** 1.5 - .05 * u + f * float(eye_half(np.array(u)))
        s = s_at(y, .55)
        t = (z - keel_z(s)) / (rail_z(s) - keel_z(s))
        s = s_at(y, t)
        # sit on the flat faces of the planks as they are built, not on the smooth curve
        i = next(i for i in range(len(ST) - 1) if ST[i + 1] >= s)
        j = next(j for j in range(len(TT) - 1) if TT[j + 1] >= t)
        a, b, c, d = hull(ST[i], TT[j], sg), hull(ST[i + 1], TT[j], sg), hull(ST[i + 1], TT[j + 1], sg), hull(ST[i], TT[j + 1], sg)
        fs, ft = (s - ST[i]) / (ST[i + 1] - ST[i]), (t - TT[j]) / (TT[j + 1] - TT[j])
        p = a.lerp(b, fs).lerp(d.lerp(c, fs), ft)
        n = (b - a).cross(d - a).normalized()
        n = n if n.x * sg > 0 else -n
        return p + n * .012
    FN = 2 if FAR else 4
    for i in range(m):
        for j in range(FN):
            u0, u1, f0, f1 = i / m, (i + 1) / m, -1 + 2 * j / FN, -1 + 2 * (j + 1) / FN
            A.uvquad(H, EY, [on(u0, f0), on(u1, f0), on(u1, f1), on(u0, f1)], [(u0, (f0 + 1) / 2), (u1, (f0 + 1) / 2), (u1, (f1 + 1) / 2), (u0, (f1 + 1) / 2)], V(sg, -.6, -.2), 1.0)

# ------------------------------------------------------------------ the net, heaped on the port quarter with its edge over the rail
N = Part("net-heap")
NC = V(.62, 1.62, .30)
seedn = A.W.noise if hasattr(A.W, "noise") else None
from mathutils import noise  # noqa: E402


def heap(a, r):
    x, y = r * math.cos(a), r * math.sin(a)
    lump = 1 + .20 * noise.noise(V(x * 2.4, y * 2.4, 3.1)) + .10 * noise.noise(V(x * 6, y * 6, 1.7))
    z = .60 * max(0.0, 1 - r ** 2.4) ** .75 * lump
    p = NC + V(x * .50, y * .62, z)
    lim = hull(s_at(p.y), 1.0).x - .10
    if p.x > lim and p.z < .62:
        p.x = lim
    return p


RA, RI = (6, 2) if FAR else (16, 5)
rings = [[N.bm.verts.new(heap(2 * math.pi * k / RA, (1 - i / RI) if i else 1.0)) for k in range(RA)] for i in range(RI)]
topv = N.bm.verts.new(heap(0, 0))
nr = A.bh.tile_uv_rect("net")


def netface(vs, uvs):
    f = N.face(vs, NE)
    if f is None:
        return
    for l in f.loops:
        q = uvs[vs.index(l.vert)]
        l[N.uv].uv = (nr[0] + q[0] * (nr[2] - nr[0]), nr[1] + q[1] * (nr[3] - nr[1]))
    f[N.keep] = 1
    f.normal_update()
    if f.normal.dot(f.calc_center_median() - NC + V(0, 0, .2)) < 0:
        f.normal_flip()


for i in range(RI):
    for k in range(RA):
        kk = (k + 1) % RA
        u0, u1 = (k % 4) / 4, (k % 4 + 1) / 4
        v0, v1 = (i % 3) / 3, (i % 3 + 1) / 3
        if i < RI - 1:
            netface([rings[i][k], rings[i][kk], rings[i + 1][kk], rings[i + 1][k]], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        else:
            netface([rings[i][k], rings[i][kk], topv], [(u0, v0), (u1, v0), ((u0 + u1) / 2, v1)])
if not FAR:
    over = []                                                                            # the edge that hangs outside her
    for k in range(7):
        y = 1.42 + k * .115
        s = s_at(y)
        rail = hull(s, 1.0)
        drop = (.30, .46, .60, .52, .66, .40, .22)[k]
        t = max(.2, 1 - drop / (rail_z(s) - keel_z(s)))
        over.append([V(rail.x - .22, y, .80), V(rail.x + .02, y, rail.z + .085), hull(s, .93, 1, .075) + V(0, .02, 0), hull(s, (t + .93) / 2, 1, .06), hull(s, t, 1, .045)])
    for k in range(6):
        for i in range(4):
            A.uvquad(N, NE, [over[k][i], over[k + 1][i], over[k + 1][i + 1], over[k][i + 1]], [((k % 3) / 3, i / 4), ((k % 3 + 1) / 3, i / 4), ((k % 3 + 1) / 3, (i + 1) / 4), ((k % 3) / 3, (i + 1) / 4)],
                     V(1, 0, .4), rr.uniform(.9, 1.1))
    for k in (0, 2, 4, 6):
        tube(N, RO, [p + V(.012, 0, .008) for p in over[k][1:]], [.008] * 4, sides=3)
    tube(N, RO, [q[-1] + V(.014, 0, 0) for q in over], [.012] * 7, sides=3)
    for k in (0, 2, 3, 5):
        p = over[k][-1] + V(.03, 0, -.03)
        bob(N, CO, p, Y, .044, .10, 5)
    for k in range(6):                                                                     # loose cords over the heap
        a, r, turn = rr.uniform(0, 6.28), rr.uniform(.35, .85), rr.uniform(1.2, 2.6) * rr.choice((1, -1))
        pts = [heap(a + turn * i / 5, min(.97, r + .16 * math.sin(i * 1.3 + k))) + V(0, 0, .018) for i in range(6)]
        tube(N, RO, pts, [.0095] * 6, sides=3)
    for a, r in ((.5, .5), (1.5, .75), (2.4, .45), (3.3, .8), (4.2, .55), (5.0, .85), (5.7, .35), (.1, .9)):
        p = heap(a, r) + V(0, 0, .02)
        d = V(rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-.3, .3)).normalized()
        bob(N, CO, p, d, .048, .11, 6)
pieces["net-heap"] = (N, (NC.x, NC.y, .27))

if not FAR:
    # ------------------------------------------------------------------ baskets and their fish
    for i, (x, y) in enumerate(((-.70, 1.47), (-.19, 1.47))):
        P = Part("basket-%d" % (i + 1))
        o = V(x, y, .272)
        F.basket(P, o, WI, RO)
        pieces["basket-%d" % (i + 1)] = (P, tuple(o))
        K = Part("catch-%d" % (i + 1))
        c = o + V(0, 0, .025)
        lay = [(-.06, .07, .27, .3), (.07, .06, .27, -.5), (.0, -.07, .275, .1), (-.06, -.03, .305, 2.6), (.06, -.02, .31, 3.6), (.0, .04, .335, .7), (-.01, -.03, .355, 2.9)]
        A.poly(K, FI, [c + V(.208 * math.cos(2 * math.pi * k / 8), .208 * math.sin(2 * math.pi * k / 8), .235) for k in range(8)], Z)
        for j, (fx, fy, fz, turn) in enumerate(lay):
            big = j % 3 != 1
            M = Matrix.Translation(c + V(fx, fy, fz - .045)) @ Matrix.Rotation(turn + i * 1.1, 4, "Z") @ Matrix.Rotation(rr.uniform(-.18, .18), 4, "Y") @ Matrix.Rotation(rr.choice((1, -1)) * rr.uniform(1.15, 1.45), 4, "X")
            F.fish(K, FI, "bream" if big else "sardine", M, .28 if big else .23, sides=5, stations=5, corners=10, v=(0, .5) if big else (.5, 1.0), bend=rr.uniform(-.12, .12), tone=rr.uniform(.88, 1.05))
        pieces["catch-%d" % (i + 1)] = (K, tuple(c))

    # ------------------------------------------------------------------ the rod in its holder on the starboard quarter
    P = Part("rod")
    b = hull(s_at(2.36), 1.0, -1) + V(.10, 0, -.12)
    d = V(-.10, .34, 1).normalized()
    pts = [b + d * L + V(-.02, .10, -.05) * (L / 3.4) ** 2.2 * 5.0 for L in (0, .5, 1.0, 1.5, 2.0, 2.5, 2.9, 3.25, 3.5)]
    tube(P, TI, pts, [.021, .020, .018, .016, .013, .010, .008, .006, .004], sides=5, caps=(True, True))
    for L in (.42, .9, 1.4, 1.9):                                                # the joints of the cane
        i = min(int(L / .5), 7)
        p = pts[i].lerp(pts[i + 1], L / .5 - i)
        lathe(P, DK, p - d * .012, d, X, [(0, .017, .017), (.012, .026 - L * .004, .026 - L * .004), (.024, .017, .017)], sides=5)
    for k in range(3):
        rope(P, pts[-1].lerp(b + d * .55, k / 3) + V(-.03, .13, 0) * math.sin(math.pi * k / 3), pts[-1].lerp(b + d * .55, (k + 1) / 3) + V(-.03, .13, 0) * math.sin(math.pi * (k + 1) / 3), r=.004, n=1)
    wrap(P, RO, b + d * .55, d, .020, .008, 3, 5)
    pieces["rod"] = (P, tuple(b))
    lathe(H, TI, b - d * .06, d, X, [(0, .036, .036), (.26, .040, .040)], sides=7, caps=(True, False))
    A.ring_bar(H, IR, b + d * .16, d, .041, .008, seg=8, sides=3)

    # ------------------------------------------------------------------ oars, stowed on the rail with their blades forward
    for i, sg in ((1, 1), (2, -1)):
        P = Part("oar-%d" % i)
        lock = hull(s_at(OARLOCK), 1.0, sg) + V(0, 0, .085)
        fwd = hull(s_at(-1.75), 1.0, sg) + V(-sg * .03, 0, .075)
        ax = (fwd - lock).normalized()
        q = lambda L: lock + ax * L
        side = ax.cross(Z).normalized()
        up = side.cross(ax).normalized()
        up = up if up.z > 0 else -up
        tube(P, TI, [q(-.82), q(-.60), q(-.58), q(0), q(1.25), q(1.45)], [.017, .017, .026, .027, .022, .014], sides=6, caps=(True, True))
        out = [(1.20, .022), (1.34, .060), (1.60, .085), (1.88, .088), (1.93, .070)]
        A.prism(P, TI, [q(L) + side * w for L, w in out] + [q(L) - side * w for L, w in reversed(out)], up * .022)
        wrap(P, RO, q(0), ax, .027, .011, 3, 6)
        pieces["oar-%d" % i] = (P, tuple(lock))

    # ------------------------------------------------------------------ the water jar at the mast foot
    j = V(.20, -.70, FLOOR)
    lathe(H, CL, j, Z, X, [(0, .055, .055), (.03, .085, .085), (.14, .135, .135), (.24, .148, .148), (.33, .120, .120), (.39, .062, .062), (.45, .050, .050), (.475, .066, .066), (.49, .064, .064), (.485, .040, .040)], sides=11, caps=(True, False))
    lathe(H, CO, j + V(0, 0, .46), Z, X, [(0, .042, .042), (.05, .046, .046)], sides=7, caps=(False, True))
    for sg in (1, -1):
        tube(H, CL, [j + V(0, sg * .055, .43), j + V(0, sg * .13, .42), j + V(0, sg * .145, .36), j + V(0, sg * .118, .30)], [.014] * 4, sides=5)
    A.ring_bar(H, RO, j + V(0, 0, .225), Z, .153, .012, seg=12, sides=3)
    rope(H, j + V(-.11, -.10, .225), mast(.02) + V(.03, .06, 0), r=.011, n=1)

    # ------------------------------------------------------------------ one anchor, hung on the starboard bow
    s = s_at(-1.86)
    a = hull(s, 1.0, -1) + V(-.10, 0, -.10)
    tube(H, RO, [hull(s, 1.0, -1) + V(.05, 0, .04), hull(s, 1.0, -1) + V(-.03, 0, .06), hull(s, 1.0, -1) + V(-.095, 0, .02), a], [.013] * 4, sides=4)
    A.ring_bar(H, IR, a + V(0, 0, -.04), X, .040, .010, seg=8, sides=4)
    shank = lambda z: a + V(-.01, 0, -.07 - z)
    tube(H, IR, [shank(0), shank(.42)], [.016, .021], sides=5, caps=(True, True))
    tube(H, IR, [shank(.06) + V(-.12, 0, 0) * 0 + V(0, -.15, 0), shank(.06) + V(0, .15, 0)], [.012, .012], sides=5, caps=(True, True))
    arm = [shank(.42) + V(0, .23 * math.sin(t), .20 - .20 * math.cos(t)) for t in (-1.15, -.75, -.35, 0, .35, .75, 1.15)]
    tube(H, IR, arm, [.010, .018, .021, .024, .021, .018, .010], sides=5, caps=(True, True))
    for p, q in ((arm[0], arm[1]), (arm[-1], arm[-2])):
        d = (p - q).normalized()
        A.poly(H, IR, [p + d * .05, p + X * .045 - d * .05, p - X * .045 - d * .05], (0, -d.y, .5))

    # ------------------------------------------------------------------ coiled rope on the bow deck, and the basket of floats
    for i, (r, z) in enumerate(((.17, .387), (.128, .390), (.16, .424), (.115, .428))):
        A.ring_bar(H, RO, (-.05, -2.70, z), Z, r, .021, seg=11, sides=3)
    f = V(-.42, -1.52, FLOOR)
    lathe(H, WI, f, Z, X, [(0, .13, .13), (.12, .165, .165), (.22, .175, .175), (.235, .185, .185), (.25, .165, .165)], sides=10)
    lathe(H, DK, f + V(0, 0, .17), Z, X, [(0, .16, .16), (.001, .0, .0)], sides=8)
    for k in range(6):
        t = k * 2.399
        r = .0 if k == 0 else .10
        p = f + V(r * math.cos(t), r * math.sin(t), .25 if k == 0 else .205)
        bob(H, CO if k % 3 else RE, p, V(rr.uniform(-.5, .5), rr.uniform(-.5, .5), 1), .054, .10, 5)

for nm, pc in pieces.items():
    d = {}
    for f in pc[0].bm.faces:
        d[f.material_index] = d.get(f.material_index, 0) + len(f.verts) - 2
    if "--count" in sys.argv:
        print("COUNT", nm, sum(d.values()), sorted(d.values(), reverse=True)[:9])
L = Part("lid")                                                                      # never drawn: the game writes only its depth, so no water shows inside her
for s0, s1 in zip(ST, ST[1:]):
    a, b = hull(s0, .97, 1, -.02), hull(s1, .97, 1, -.02)
    quad(L, DK, [V(max(.005, a.x), a.y, a.z), V(max(.005, b.x), b.y, b.z), V(-max(.005, b.x), b.y, b.z), V(-max(.005, a.x), a.y, a.z)], Z)
pieces["lid"] = (L, (0, 0, 0))

# ------------------------------------------------------------------ the light copy, for a boat seen across the water: decked over below the rail, so no water shows
import ship_kit as SHIP  # noqa: E402
W = Part("old-tunny-far")
FS = [0, .06, .2, .36, .54, .72, .88, .96, 1.0]
for sg in (1, -1):
    for t0, t1, c in ((0, .24, PL), (.24, .62, PL), (.62, .845, PL), (.845, 1.0, RE)):
        W.tone = 1.0 if c is RE else .8 + .26 * t1
        for s0, s1 in zip(FS, FS[1:]):
            A.uvquad(W, c, [hull(s0, t0, sg), hull(s1, t0, sg), hull(s1, t1, sg), hull(s0, t1, sg)], [(0, 0), (.5, 0), (.5, .33), (0, .33)], (sg, 0, -.3))
W.tone = .7
for s0, s1 in zip(FS, FS[1:]):
    a, b = hull(s0, .8, 1, -.03), hull(s1, .8, 1, -.03)
    A.uvquad(W, DE, [a, b, V(-b.x, b.y, b.z), V(-a.x, a.y, a.z)], [(0, 0), (.4, 0), (.4, 1), (0, 1)], Z)
W.tone = 1.0
tube(W, TI, [V(0, -2.98, -.36), V(0, -3.32, .40), V(0, -3.49, 1.50)], [.06] * 3, sides=4)
tube(W, TI, [MF, MT], [.078, .06], sides=5)
tube(W, TI, [yard(i / 4) for i in range(5)], [yr(i / 4) for i in range(5)], sides=4)
bob(W, NE, V(.62, 1.62, .55), Z, .5, .5, 7)
for x in (.70, .19):
    lathe(W, WI, V(x, 1.47, .27), Z, X, [(0, .2, .2), (.42, .24, .24)], sides=6, caps=(False, True))
for i in range(4):
    for j in range(3):
        A.uvquad(W, SA, [cloth(max(i + a, .12) / 4, (j + b) / 3) for a, b in ((0, 0), (0, 1), (1, 1), (1, 0))],
                 [((j + b) / 3, 1 - max(i + a, .12) / 4) for a, b in ((0, 0), (0, 1), (1, 1), (1, 0))], X)
SHIP.STAGED = os.path.join(HERE, "staged")
ok = SHIP.end(CFG, pieces, empties, W)
sys.exit(0 if ok else 1)
