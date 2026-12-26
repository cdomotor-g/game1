"""
The crops: what is sown in a town's field (docs/js/townlife.js field), from seedling to ripe.

A crop's file has one node a STAGE instead of one a variant: 0 the seedling, 1 grown and green (in ear, in
flower), 2 ripe. The kitchen garden's are its KINDS instead (cabbage, carrots, leeks, beet), a row of each.
A stage's plants are cards cut from one cell of the crop's sheet; `bloom` is the ear, flower, boll, cone or
root on the same cards, which the page paints a colour of its own. No flat pictures: a bed is never far off.
"""
import numpy as np
from PIL import Image, ImageDraw
import grow as G
from leaves import Sheet, CELLS, stalk, leaves_on, flower, sheet

UP = -np.pi / 2
SIDE, HEAD = .18, .10  # room round a crop's cell, so no ear or leaf is cut off straight at its edge


class Field(Sheet):
    """A sheet with room at the sides and the top; the plant is squeezed into its cell and the card is as much wider (cards)."""
    def __init__(s, px):
        super().__init__(px); s.im = Image.new('RGBA', (int(s.S * (1 + 2 * SIDE)), int(s.S * (1 + HEAD))), (0, 0, 0, 0)); d, o = ImageDraw.Draw(s.im), (SIDE * s.S, HEAD * s.S); s.d = s
        s.polygon = lambda q, **k: d.polygon([(x + o[0], y + o[1]) for x, y in q], **k); s.ellipse = lambda q, **k: d.ellipse([(x + o[0], y + o[1]) for x, y in q], **k)
        s.lines = d.line; s.o = o
    def line(s, pts, w=None, v=None, fill=None, width=None):
        if fill is None: q, fill, width = [np.asarray(p) * s.S for p in pts], (int(min(v, 255)),) * 3 + (255,), max(1, int(w * s.S))
        else: q = pts
        s.lines([(x + s.o[0], y + s.o[1]) for x, y in q], fill=fill, width=width, joint='curve')




def _blades(s, rand, n, spread, hi, wide, v=(80, 235), x0=.06):
    """A fan of grass blades, each arching over near its end."""
    for j in range(n):
        f = j / n; x = .5 + rand.normal() * x0; lean = rand.uniform(-1, 1) * spread; L = rand.uniform(*hi) * (1 - .22 * abs(lean) / max(spread, .01)); t = np.linspace(0, 1, 14)
        c = np.c_[x + lean * L * t ** 1.7, 1 - L * (t - .34 * abs(lean) * t ** 3.2)]; n_ = np.gradient(c, axis=0); n_ = np.c_[-n_[:, 1], n_[:, 0]]; n_ /= np.linalg.norm(n_, axis=1, keepdims=True); w = (wide * np.sin(np.pi * (t * .84 + .12)) ** .6 * (1 - t ** 3))[:, None]
        for i in range(13):
            for sd, k in ((1, 1.), (-1, .84)):
                q = np.array([c[i], c[i + 1], c[i + 1] + sd * n_[i + 1] * w[i + 1], c[i] + sd * n_[i] * w[i]]); g = int((v[0] + (v[1] - v[0]) * f) * (.74 + .30 * t[i]) * k); s.d.polygon([tuple(p * s.S) for p in q], fill=(min(g, 255),) * 3 + (255,))


def _seedling(s, rand, kind, n=3, tall=.80, leaf=.30, pairs=3, wide=1.):
    """A few young stems with leaves in pairs."""
    jobs = []
    for j in range(n):
        x = .5 + (j - (n - 1) / 2) * .22; h = tall * rand.uniform(.82, 1.); at = stalk(s, [(.5 + (x - .5) * .5, 1.), (x, 1 - h * .5), (x + rand.normal() * .02, 1 - h)], .016, 165)
        for i in range(pairs):
            for sd in (-1, 1): jobs.append((at(.30 + .70 * (i + 1) / pairs - .02), UP + sd * (1.25 - .55 * i / pairs), leaf * (1.1 - .15 * i) * rand.uniform(.85, 1.1)))
    leaves_on(s, rand, jobs, kind, 140, 250, wide, .35)


def grain_card(rand, px, k):
    """Wheat: young blades; stems with upright green ears and flat blades; then dry stems, and full ears that nod, each grain in its two rows with its beard."""
    s, b = Field(px), Field(px)
    if k == 0: _blades(s, rand, 44, .62, (.60, .98), .017); return s.done(), b.done()
    ripe = k > 1; n = [0, 13, 13, 11][k]; _blades(s, rand, 30 if not ripe else 14, .55 if not ripe else .75, (.45, .74) if not ripe else (.30, .60), .0125 if not ripe else .009, (70, 215), .13)
    xs = np.linspace(.09, .91, n) + rand.normal(size=n) * .018; order = rand.permutation(n)
    for j in order:
        x = xs[j]; top = rand.uniform(.17, .32) if ripe else rand.uniform(.22, .36); at = stalk(s, [(.5 + (x - .5) * .72, 1.), (.5 + (x - .5) * .90, .6), (x, top + .02)], .0105, 175 + int(50 * rand.uniform())); sd = np.sign(x - .5 + rand.normal() * .25) or 1.
        bend = rand.uniform(.35, 1.55) if ripe else rand.uniform(0, .22); L = rand.uniform(.19, .24); a = UP; p = np.array([x, top + .02]); m = 9
        for i in range(m):
            a = UP + sd * bend * ((i + 1) / m) ** 1.1; d = np.array([np.cos(a), np.sin(a)]); side = np.array([-d[1], d[0]]); r = .060 * (1 - .45 * abs(i / m - .4)); v = 175 + 75 * i / m
            for e in (-1, 1):
                tip = p + d * .11 + side * e * .034; b.line([p + side * e * .008, tip + d * .015], .0026, 215)  # the beard
                b.leaf('oval', p + side * e * .003, a + e * .42, r, v * (1 if e > 0 else .84), 0, ink=.42, wide=1.05)
            p = p + d * L / m
    return s.done(), b.done()


def flax_card(rand, px, k):
    """Flax: many hair-thin stems with narrow leaves, branched only at the top; sky-blue flowers of five petals, then round seed bolls."""
    s, b = Field(px), Field(px); jobs, ends = [], []
    n = [9, 17, 17, 15][k]
    for j in range(n):
        x = .5 + (j - (n - 1) / 2) * (.80 / n) + rand.normal() * .012; top = rand.uniform(.06, .22) if k else rand.uniform(.05, .35); at = stalk(s, [(.5 + (x - .5) * .62, 1.), (.5 + (x - .5) * .82, .55), (x, top)], .0085 if k else .012, 160 + int(50 * rand.uniform()))
        for i in range([13, 13, 5, 4][k]): t = .10 + .72 * (i + rand.uniform(-.4, .4)) / 12 if k < 2 else rand.uniform(.35, .7); jobs.append((at(t), UP + rand.choice([-1, 1]) * rand.uniform(.2, .95), rand.uniform(.07, .125) * (1.5 if k == 0 else 1)))
        if k:
            for i in range(4): p = at([.72, .82, .92, 1.][i]); q = np.clip(p + np.array([(1 if i % 2 else -1) * rand.uniform(.02, .055) * (i < 3), -.055 * (i < 3)]), .035, .965); s.line([p, q], .0052, 195); ends.append(q)
    leaves_on(s, rand, jobs, 'lance', 120, 240, .95, .25); rand.shuffle(ends)
    for i, c in enumerate(ends):
        if k == 1 and i % 5 < 3: flower(b, c, .036, 245, rand)
        if k > 1: v = 165 + 85 * rand.uniform(); r = .0165; b.d.ellipse([tuple((c - r) * b.S), tuple((c + r) * b.S)], fill=(int(v),) * 3 + (255,)); b.d.ellipse([tuple((c - [r * .75, r * .8]) * b.S), tuple((c + [r * .15, r * .2]) * b.S)], fill=(min(255, int(v * 1.18)),) * 3 + (255,)); b.line([c - [0, r], c - [0, r * 1.9]], .004, int(v * .8))
    return s.done(), b.done()


def lobed(s, at, a, L, v, lobes=3, ink=.5):
    """A leaf of broad pointed lobes on a stalk: cotton's three, a hop's three to five."""
    at = np.asarray(at, float); foot = at + np.array([np.cos(a), np.sin(a)]) * L * .28; s.line([at, foot], .0055, int(v * .8))
    for i in sorted(range(lobes), key=lambda i: -abs(i - (lobes - 1) / 2)): o = (i - (lobes - 1) / 2) * (1.05 if lobes == 3 else .72); s.leaf('oval', foot, a + o, L * (.74 - .10 * abs(o)), v * (1 - .06 * abs(o)), 0, ink=ink, wide=1.12)


def cotton_card(rand, px, k):
    """Cotton: a small upright bush, three-lobed leaves on side branches, cream flowers; then few leaves, brown and thin, and the bolls burst open white."""
    s, b = Field(px), Field(px)
    if k == 0: _seedling(s, rand, 'oval', 3, .78, .26, 2, 1.25); return s.done(), b.done()
    jobs, ends = [], []; m = 3
    for j in range(m):
        x = .5 + (j - 1) * .20; at = stalk(s, [(.5 + (x - .5) * .35, 1.), (.5 + (x - .5) * .8, .55), (x, .07 + .07 * abs(j - 1))], .020, 140)
        for i in range(8):
            t = .20 + .78 * i / 7; p = at(t); sd = 1 if (i + j) % 2 else -1; L = .27 * (1.06 - .62 * t); q = np.clip(p + np.array([sd * L, -L * rand.uniform(.35, .75)]), [.09, .06], [.91, .95]); s.line([p, (p + q) / 2 + [0, .012], q], .0085, 150); ends += [q, (p * .42 + q * .58)]
            if k == 1 or rand.uniform() < .55: jobs.append((q, np.arctan2(*(q - p)[::-1]) + rand.normal() * .5)); jobs.append(((p + q) / 2, UP + rand.uniform(-1.4, 1.4)))
    rand.shuffle(jobs)
    for i, (p, a) in enumerate(jobs): lobed(s, p, a, rand.uniform(.17, .22) * (1 if k == 1 else .68), (120 + 128 * i / len(jobs)) * (.82 + .18 * min(1, 1.6 * (1 - p[1]))))
    rand.shuffle(ends)
    if k == 1:
        for c in ends[:7]: flower(b, np.clip(c, .06, .94), .046, 248, rand)
    else:
        for c in ends[:15]:
            c = np.clip(c, .075, .925); r = rand.uniform(.036, .046)
            for a in range(5): s.leaf('petal', c + [0, r * .5], np.pi / 2 + (a - 2) * .62, r * 1.55, 95, 0, wide=.9)  # the dry husk
            for z in range(7): a = z * 2.4; o = c + np.array([np.cos(a), np.sin(a) * .85]) * r * (.62 if z else 0); q = r * .62; v = int(222 + 33 * rand.uniform()); b.d.ellipse([tuple((o - q) * b.S), tuple((o + q) * b.S)], fill=(int(v * .86),) * 3 + (255,)); b.d.ellipse([tuple((o - q * .86 - [q * .08, q * .1]) * b.S), tuple((o + q * .70) * b.S)], fill=(v,) * 3 + (255,))
    return s.done(), b.done()


def hops_card(rand, px, k):
    """A length of hop bine: a stem that winds round its pole, pairs of broad lobed leaves, and hanging clusters of papery cones. Stands on itself, end to end."""
    s, b = Field(px), Field(px); t = np.linspace(0, 1, 30); wind = lambda q: .5 + .10 * np.sin(q * 2 * np.pi)
    if k == 0:
        for j in range(4): x = .5 + (j - 1.5) * .10; stalk(s, [(.5, 1.), (x, .6), (x + rand.normal() * .06, .08 + .1 * j)], .018, 165)
        jobs = [(np.array([.5 + rand.normal() * .11, rand.uniform(.18, .85)]), UP + rand.uniform(-1.3, 1.3)) for _ in range(16)]
        for i, (p, a) in enumerate(jobs): lobed(s, p, a, .24, 130 + 115 * i / 16)
        return s.done(), b.done()
    s.line([(wind(q), 1 - q) for q in t], .018, 120); jobs = []
    for i in range(9):
        q = (i + .5) / 9; p = np.array([wind(q), 1 - q])
        for sd in (-1, 1): jobs += [(p, (0 if sd > 0 else np.pi) + rand.normal() * .5 - sd * .15, rand.uniform(.25, .33)), (p + [sd * rand.uniform(.08, .22), rand.normal() * .05], UP + sd * rand.uniform(.6, 2.2), rand.uniform(.19, .27))]
    rand.shuffle(jobs)
    for i, (p, a, L) in enumerate(jobs): p = np.clip(p, [.12, .13], [.88, .80]); lobed(s, p, a, L, 105 + 140 * i / len(jobs), 3 if rand.uniform() < .5 else 5)
    if k > 1:
        for _ in range(15):
            c = np.array([.5 + rand.uniform(-.36, .36), rand.uniform(.04, .80)])
            for j in range(3):
                q = c + np.array([(j - 1) * .043, .020 * (j % 2) + rand.uniform(0, .02)]); s.line([c - [0, .02], q], .004, 170)
                for row in range(5):  # a cone: overlapping scales, widest in the middle
                    w = [.020, .027, .027, .021, .012][row]; y = q[1] + row * .0165
                    for e in (-1, 0, 1): b.leaf('petal', (q[0] + e * w * .45, y), np.pi / 2 - e * .45, .036, (165 + 16 * row) * (1 if e >= 0 else .86), 0, ink=.62, wide=.85)
    return s.done(), b.done()


def garden_card(rand, px, k):
    """The kitchen garden, a kind a cell: 0 one great cabbage leaf (its heart is the same leaf, paler), 1 carrot tops and their shoulders, 2 leeks and their white shanks, 3 beet and its red stalks."""
    s, b = (Sheet(px), Sheet(px)) if k == 0 else (Field(px), Field(px))
    if k == 0:
        for q in (s, b):
            t = np.linspace(0, 1, 60); w = np.where(t < .14, .05, .47 * np.sin(np.pi * np.clip((t - .06) / 1.02, 0, 1) ** .62) ** .55) * np.clip((1 - t) / .10, 0, 1) ** .5 * (1 + .035 * np.sin(t * 47)); A, B = np.c_[.5 + w, 1 - t * .97], np.c_[.5 - w, 1 - t * .97]
            q.d.polygon([tuple(p * q.S) for p in np.r_[A, B[::-1]]], fill=(205,) * 3 + (255,)); q.d.polygon([tuple(p * q.S) for p in np.r_[B, np.c_[np.full(60, .5), 1 - t * .97][::-1]]], fill=(188,) * 3 + (255,))
            for i in range(6):
                y = .10 + .13 * i
                for sd in (-1, 1):
                    e = .43 * np.sin(np.pi * min(1, (y + .20)) ** .7) ** .6; P = [(.5, 1 - y), (.5 + sd * e * .55, 1 - y - .10), (.5 + sd * e * .92, 1 - y - .24)]; q.line(P, .0125, 245); q.line([(x, z + .014) for x, z in P], .007, 158)
                    for j in (1, 2): u = np.array(P[1]) * (1 - .4 * j + .2) + np.array(P[2]) * (.4 * j - .2); q.line([u, u + [sd * .05, .055]], .006, 236)
            q.line([(.5, 1.), (.5, .55), (.5, .08)], .040, 250); q.line([(.525, 1.), (.518, .2)], .008, 160); q.line([tuple(p) for p in np.r_[A[8:], B[::-1][:-8]]], .010, 238)
        return s.done(), b.done()
    if k == 1:
        for j in range(15):
            a = UP + rand.uniform(-1.05, 1.05); L = rand.uniform(.62, .92) * (.78 + .22 * abs(np.cos(a - UP))); p0 = np.array([.5 + rand.normal() * .02, .97]); d = np.array([np.cos(a), np.sin(a)]); at = lambda t: np.clip(p0 + d * L * t + np.array([d[0] * .12, .16 * abs(d[0])]) * t ** 2.4, .02, .98); v = 125 + 8 * j
            s.line([at(t) for t in np.linspace(0, 1, 8)], .010, int(v * .9))
            for i in range(9):
                t = .34 + .64 * i / 8; p = at(t)
                for sd in (-1, 1):
                    c = a + sd * .95; r = .19 * (1.12 - t); s.line([p, p + np.array([np.cos(c), np.sin(c)]) * r], .0045, v)
                    for z in (.35, .6, .82, 1.):
                        o = p + np.array([np.cos(c), np.sin(c)]) * r * z
                        for e in (-1, 1): s.leaf('lance', o, c + e * rand.uniform(.2, 1.), rand.uniform(.030, .052), v * rand.uniform(.85, 1.12), 0, ink=.75, wide=1.3)
        for j in range(3): x = .5 + (j - 1) * .105; b.d.ellipse([tuple(np.array([x - .050, .925]) * b.S), tuple(np.array([x + .050, 1.03]) * b.S)], fill=(225,) * 3 + (255,)); b.line([(x - .04, .955), (x + .035, .950)], .006, 170)
    if k == 2:
        for j in range(3):
            x = .5 + (j - 1) * .24; stem = [(x, 1.), (x, .60)]; s.line(stem, .070, 175); s.line([(x + .018, 1.), (x + .018, .6)], .016, 220)
            b.line([(x, 1.02), (x, .76)], .072, 225); b.line([(x + .016, 1.02), (x + .016, .77)], .018, 252)
            for i in range(9):  # flat blades in one plane, folded, the outer ones bent over
                sd = -1 if i % 2 else 1; o = .13 + .115 * (8 - i) ; L = rand.uniform(.46, .60); t = np.linspace(0, 1, 12); a = UP + sd * o * (1 + .9 * t ** 2.2 * (1 if i < 5 else .4)); P = np.array([x, .66 - .012 * i]) + np.c_[np.cumsum(np.cos(a)), np.cumsum(np.sin(a))] * L / 12; w = .030 * (1 - t ** 2.6) + .002; n_ = np.c_[-np.sin(a), np.cos(a)]; v = 105 + 15 * i
                for e, q in ((1, 1.), (-1, .80)): s.d.polygon([tuple(z * s.S) for z in np.r_[P, (P + e * n_ * w[:, None])[::-1]]], fill=(int(v * q),) * 3 + (255,))
    if k == 3:
        jobs = []
        for j in range(13): a = UP + (j - 6) * .19 + rand.normal() * .07; r = rand.uniform(.22, .40); p = np.array([.5, .98]); q = p + np.array([np.cos(a), np.sin(a)]) * r; b.line([p, q], .019, 215); b.line([p + [.004, 0], q + [.004, 0]], .006, 250); jobs.append((q, a, rand.uniform(.46, .58)))
        for i, (q, a, L) in enumerate(jobs[::2] + jobs[1::2]): s.leaf('wavy', q - np.array([np.cos(a), np.sin(a)]) * .05, a, L, 120 + 10 * i, rand.uniform(-.2, .2) + .5 * np.cos(a), ink=.45, wide=1.25); b.line([q, q + np.array([np.cos(a), np.sin(a)]) * L * .45], .009, 205)
        b.d.ellipse([tuple(np.array([.41, .925]) * b.S), tuple(np.array([.59, 1.06]) * b.S)], fill=(200,) * 3 + (255,))
    return s.done(), b.done()


def cards(R, rand, stage):
    """One stage's plant, one tall: crossed cards leaning out of the middle, in `tiers` one on another for a climber; or, for a cabbage, single leaves in rings."""
    A = dict(R, **R['stages'][stage]); cells = A['cells']; out = {}; a0 = rand.uniform(0, 6.28)
    for level in ('near', 'mid'):
        near = level == 'near'; m = G.Mesh(); r = np.random.default_rng(int(a0 * 1e6))
        squeeze = 1. if A.get('rosette') else (1 + 2 * SIDE) / (1 + HEAD)
        if A.get('rosette'):
            h = G.Mesh(); cell = CELLS[cells[0]]
            for n, reach, a1, a2, wide, y0 in ((8 if near else 5, .92, .20, .75, 1.0, .02), (6 if near else 4, .82, .62, 1.05, 1.0, .06)):
                for k in range(n):
                    a = a0 + k * 6.283 / n + r.normal() * .10 + reach * 5; d = np.array([np.cos(a), 0, np.sin(a)]); s = np.array([-d[2], 0, d[0]]); seg = 4 if near else 2; p = d * .10 + [0, y0, 0]; P, U = [], []; L = reach * r.uniform(.90, 1.06); E = (-.5, 0, .5) if near else (-.5, .5)
                    for i in range(seg + 1):
                        t = i / seg; an = a1 + a2 * max(0, t - .5 / seg)
                        if i: p = p + (d * np.cos(an) + np.array([0, np.sin(an), 0])) * L / seg
                        up = np.array([0, np.cos(an), 0]) - d * np.sin(an)
                        for e in E: P.append(p + s * e * wide * L + up * abs(e) * .30 * L); U.append([cell[0] + cell[2] * (e + .5), cell[1] + cell[3] * (1 - t)])
                    q = len(E); f = [t for i in range(seg) for j in range(q - 1) for t in ([i * q + j, i * q + j + 1, i * q + j + q], [i * q + j + 1, i * q + j + q + 1, i * q + j + q])]; P = np.array(P)
                    N = G.unit(P * [.9, .5, .9] + [0, .55, 0]); g = .50 + .50 * np.clip(np.hypot(P[:, 0], P[:, 2]) / .8 + P[:, 1] * .3, 0, 1); m.add(P, N, U, np.repeat(g[:, None], 3, 1), f)
            u, v = (12, 6) if near else (6, 3); P, U = [], []  # the heart: a ball wrapped in three of the same leaf, meeting on top
            for i in range(v + 1):
                for j in range(u + 1): th = np.pi * .86 * i / v; ph = 6.283 * j / u; w = 3 * j / u; P.append([.37 * np.sin(th) * np.cos(ph), .43 + .35 * np.cos(th), .37 * np.sin(th) * np.sin(ph)]); U.append([cell[0] + cell[2] * (.12 + .76 * abs((w % 2) - 1)), cell[1] + cell[3] * (.14 + .80 * i / v)])
            P = np.array(P); N = G.unit(P - [0, .43, 0]); h.add(P, N, U, np.repeat((.62 + .42 * np.clip(P[:, 1:2] / .78, 0, 1)), 3, 1), [t for i in range(v) for j in range(u) for t in ([i * (u + 1) + j, i * (u + 1) + j + 1, (i + 1) * (u + 1) + j], [i * (u + 1) + j + 1, (i + 1) * (u + 1) + j + 1, (i + 1) * (u + 1) + j])])
            k = 1 / max(m.arrays()[0][:, 1].max(), h.arrays()[0][:, 1].max())
            for q in (m, h): q.p = [p * k for p in q.p]
            out[level] = dict(leaf=m, bloom=h); continue
        n = A['near'] if near else A['mid']; tiers = A.get('tiers', 1); H = 1 / (tiers - (tiers - 1) * .12)
        for z in range(tiers):
            for k in range(n):
                a = a0 + z * .9 + k * np.pi / n * (2 if near and n > 3 else 1) + r.normal() * .12; d = np.array([np.cos(a), 0, np.sin(a)]); s = np.array([-d[2], 0, d[0]]); w = squeeze * A['wide'] * r.uniform(.92, 1.08) * (1 - .22 * z / tiers); h = H * (1 if k == 0 or tiers > 1 else r.uniform(.84, 1.)); off = A.get('off', .05) if near else 0; lean = A.get('lean', .10) * r.uniform(.6, 1.3) if near else 0; flip = r.choice([-1, 1])
                c = CELLS[cells[(k + z) % len(cells)]]; rows = np.linspace(0, 1, 3 if near else 2); E = (-.5, 0, .5) if near else (-.5, .5); P, U = [], []
                for t in rows:
                    for e in E: P.append(d * (off + lean * t ** 1.7 - .10 * abs(e) * 2 * w) + s * w * e + np.array([0, z * H * .88 + h * t, 0])); U.append([c[0] + c[2] * (e * flip + .5), c[1] + c[3] * (1 - t)])
                P = np.array(P); q = len(E); f = [t for i in range(len(rows) - 1) for j in range(q - 1) for t in ([i * q + j, i * q + j + 1, i * q + j + q], [i * q + j + 1, i * q + j + q + 1, i * q + j + q])]
                N = G.unit(np.array([0, 1., 0]) + P * np.array([.9, .1, .9])); g = A.get('foot', .55) + (1 - A.get('foot', .55)) * np.clip(P[:, 1:2] / .5, 0, 1); m.add(P, N, U, np.repeat(g, 3, 1), f)
        out[level] = dict(leaf=m, bloom=m)
    return out


CROPS = {
    'crop-grain': dict(card=grain_card, near=4, mid=2, lean=.10, off=.05, stages=[dict(cells=[0], wide=1.15, near=3), dict(cells=[1], wide=.62), dict(cells=[2, 3], wide=.64)]),
    'crop-flax': dict(card=flax_card, near=4, mid=2, lean=.12, stages=[dict(cells=[0], wide=1., near=3), dict(cells=[1], wide=.66), dict(cells=[2, 3], wide=.66)]),
    'crop-cotton': dict(card=cotton_card, near=4, mid=2, lean=.10, foot=.62, stages=[dict(cells=[0], wide=1., near=3), dict(cells=[1], wide=.92), dict(cells=[2, 3], wide=.92)]),
    'crop-hops': dict(card=hops_card, near=3, mid=2, lean=0., off=.012, foot=.7, stages=[dict(cells=[0], wide=1.), dict(cells=[1], wide=.34, tiers=3), dict(cells=[2, 3], wide=.36, tiers=3)]),
    'crop-vegetables': dict(card=garden_card, near=4, mid=2, foot=.75, stages=[dict(cells=[0], rosette=True), dict(cells=[1], wide=1.3, lean=.22), dict(cells=[2], wide=.95, lean=.08), dict(cells=[3], wide=1.15, lean=.18)]),
}


def make(name, rand):
    """(sheets, [a stage: {level: {part: mesh}}])."""
    R = CROPS[name]; px = 256; pairs = [R['card'](rand, px, k) for k in range(4)]
    return dict(leaf=sheet([p[0] for p in pairs], px), bloom=sheet([p[1] for p in pairs], px)), [cards(R, np.random.default_rng(int(rand.integers(1 << 30))), i) for i in range(len(R['stages']))]
