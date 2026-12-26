"""The pictures on a plant, drawn here and in GREY: the game tints them with the species' own colours.

A leaf sheet is a square of four cells, each one spray of leaves on its stalk, held at the middle of its
bottom edge. Bark is a square that repeats both ways. Drawn four times over size and shrunk, so an edge is soft.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
OVER = 4


def shape(kind):
    """Half an outline, stalk (0,0) to tip (1,0): (along, out) pairs."""
    t = np.linspace(0, 1, 40)
    if kind == 'oak':
        w = .30 * np.sin(np.pi * np.clip(t * .93 + .05, 0, 1)) ** .7 * (.55 + .55 * t)
        w = w * (1 - .42 * (.5 + .5 * np.cos(t * 2 * np.pi * 4.2 + .6)))
        return np.c_[t, np.maximum(w, .012)]
    if kind == 'sickle':
        return np.c_[t, .075 * np.sin(np.pi * t ** .75) + .004]
    if kind == 'leaflet':
        return np.c_[t, .20 * np.sin(np.pi * t ** .9) ** .8 + .01]
    if kind == 'lance': return np.c_[t, .085 * np.sin(np.pi * t ** .85) ** .85 + .004]
    if kind == 'needle': return np.c_[t, .085 * np.sin(np.pi * np.clip(t * .96 + .04, 0, 1)) ** .45 + .004]
    if kind == 'petal': return np.c_[t, .36 * np.sin(np.pi * t ** 1.25) ** .8 + .01]
    if kind == 'oval': return np.c_[t, .29 * np.sin(np.pi * t ** .92) ** .72 * (1 - .10 * t) + .006]
    if kind == 'triangle': return np.c_[t, np.where(t < .22, .36 * (t / .22) ** .7, .36 * ((1 - t) / .78) ** .85) * (1 + .10 * np.cos(t * 44)) + .004]
    if kind == 'finger': return np.c_[t, .155 * np.sin(np.pi * t ** 1.35) ** .85 + .006]
    if kind == 'spiny':  # a thistle's leaf: deep lobes, each drawn out to a spine
        k = np.abs((t * 5.5) % 1 - .5) * 2; return np.c_[t, np.sin(np.pi * np.clip(t * .97 + .02, 0, 1)) ** .6 * (.045 + .20 * k ** 2.2) + .006]
    raise KeyError(kind)


class Sheet:
    def __init__(s, px):
        s.px, s.S = px, px * OVER
        s.im = Image.new('RGBA', (s.S, s.S), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def line(s, pts, w, v):
        q = [tuple(np.asarray(p) * s.S) for p in pts]
        s.d.line(q, fill=(v, v, v, 255), width=max(1, int(w * s.S)), joint='curve')
    def leaf(s, kind, at, ang, L, v, curl=0., ink=.45, wide=1.):
        h = shape(kind); t, w = h[:, 0], h[:, 1] * wide
        a = ang + curl * (t - .3); dx, dy = np.cos(a), np.sin(a)
        mx, my = np.r_[0, np.cumsum(dx[:-1] * np.diff(t))], np.r_[0, np.cumsum(dy[:-1] * np.diff(t))]
        mid = np.asarray(at) + np.c_[mx, my] * L
        nrm = np.c_[-dy, dx] * (w * L)[:, None]
        A, B = mid + nrm, mid - nrm
        P = lambda q: [tuple(x) for x in q * s.S]
        g = lambda k: (int(np.clip(v * k, 0, 255)),) * 3 + (255,)
        s.d.polygon(P(np.r_[mid, A[::-1]]), fill=g(1.0)); s.d.polygon(P(np.r_[mid, B[::-1]]), fill=g(.86))
        e = max(1, int(s.S * .0016))
        s.d.line(P(np.r_[A, B[::-1], A[:1]]), fill=g(ink), width=e); s.d.line(P(mid), fill=g(.62), width=e)
    def done(s): return s.im.resize((s.px, s.px), Image.LANCZOS)


def bleed(im):
    """Fill the clear parts with the nearest leaf's grey, so no dark line rings a leaf when it is seen small."""
    a = np.asarray(im).astype('f4'); al = a[..., 3:] / 255; c = a[..., :3] * al; w = al.copy()
    acc, tot = c.copy(), w.copy()
    for r in (1, 2, 4, 8, 16, 32):
        def blur(x):
            for ax in (0, 1):
                q = np.pad(x, [(r + 1, r) if k == ax else (0, 0) for k in range(3)], mode='edge').cumsum(ax, dtype='f8'); m = x.shape[ax]
                x = (np.take(q, range(2 * r + 1, m + 2 * r + 1), ax) - np.take(q, range(m), ax)) / (2 * r + 1)
            return x
        b, bw = blur(c), blur(w); need = (tot < .02) & (bw > 1e-4)
        acc = np.where(need, b / np.maximum(bw, 1e-6), acc); tot = np.where(need, 1, tot)
    solid = np.where(al > .02, a[..., :3], acc)
    rest = tot < .02
    solid = np.where(rest, 170, solid)
    return Image.fromarray(np.concatenate([solid, a[..., 3:]], -1).round().astype('u1'), 'RGBA')


def sheet(cells, px):
    """Four cells in a square."""
    out = Image.new('RGBA', (px * 2, px * 2))
    for k, c in enumerate(cells): out.paste(c, ((k % 2) * px, (k // 2) * px))
    return bleed(out)
CELLS = [(.004 + .5 * (k % 2), .004 + .5 * (k // 2), .492, .492) for k in range(4)]


def oak_spray(rand, px):
    s = Sheet(px); main = [(.5, 1.0), (.5 + rand.uniform(-.03, .03), .68), (.5 + rand.uniform(-.06, .06), .30)]
    s.line(main, .009, 135)
    ends = [(np.array(main[2]), -np.pi / 2 + rand.uniform(-.2, .2)), (np.array([.5, .52]), -np.pi / 2)]
    for y, sd in ((.84, -1), (.80, 1), (.70, -1), (.66, 1), (.56, -1), (.52, 1), (.42, -1), (.38, 1), (.32, -1)):
        a = -np.pi / 2 + sd * rand.uniform(.8, 1.3); L = rand.uniform(.24, .38); p = np.array([.5, y + rand.uniform(-.03, .03)])
        q = p + np.array([np.cos(a), np.sin(a)]) * L; s.line([p, q], .005, 135); ends += [(q, a), (p + (q - p) * .66, a), (p + (q - p) * .33, a)]
    jobs = []
    for q, a in ends:
        for k in range(rand.integers(7, 11)): jobs.append((q, a + rand.uniform(-1.9, 1.9), rand.uniform(.080, .118)))
    rand.shuffle(jobs)
    for k, (q, a, L) in enumerate(jobs): s.leaf('oak', np.array(q) + rand.normal(size=2) * .03, a, L, 158 + 97 * (k / len(jobs)) ** .8, rand.uniform(-.5, .5), wide=1.15)
    return s.done()


def needle_spray(rand, px):
    """A pine's shoot: a forked twig, and at every end a tuft of stiff needles with sky between the tufts."""
    s = Sheet(px); jobs = []; hub = np.array([.5 + rand.uniform(-.04, .04), .60]); s.line([(.5, 1.0), hub], .011, 125); ends = [(hub, np.array([.5 + rand.uniform(-.08, .08), .30]))]
    for y, sd in ((.88, -1), (.82, 1), (.72, -1), (.66, 1), (.58, -1), (.54, 1)):
        p = np.array([.5, y]); a = -np.pi / 2 + sd * rand.uniform(.55, 1.05); ends.append((p, p + np.array([np.cos(a), np.sin(a)]) * rand.uniform(.22, .36)))
    for a, b in ends:
        s.line([a, b], .007, 125); ax = np.arctan2(*(b - a)[::-1])
        for _ in range(64):
            t = 1 - rand.random() ** 1.6 * .62; jobs.append((a + (b - a) * t, ax + rand.normal() * (.62 if t > .85 else .5) + (0 if t > .85 else rand.choice([-1, 1]) * .55), rand.uniform(.085, .135)))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs):
        e = p + np.array([np.cos(a), np.sin(a)]) * L; s.line([p, e], .0052, int(125 + 130 * (k / len(jobs))))
    return s.done()


def gum_spray(rand, px):
    """Drawn hanging from its stalk: sickle leaves, all falling."""
    s = Sheet(px); main = [(.5, 1.0), (.5 + rand.uniform(-.08, .08), .8), (.5 + rand.uniform(-.1, .1), .52)]; s.line(main, .009, 120); jobs = []
    for k in range(8):
        t = .02 + .93 * k / 7; p = np.array([np.interp(t, [0, .5, 1], [m[0] for m in main]), np.interp(t, [0, .5, 1], [m[1] for m in main])]); sd = -1 if k % 2 else 1
        q = p + np.array([sd * rand.uniform(.16, .40), -rand.uniform(.0, .14)]); s.line([p, q], .006, 125)
        for _ in range(15): u = rand.uniform(.15, 1.05); jobs.append((p + (q - p) * u, -np.pi / 2 + rand.normal() * .34, rand.uniform(.17, .28)))
    for _ in range(16): jobs.append((np.array(main[2]), -np.pi / 2 + rand.normal() * .5, rand.uniform(.18, .30)))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): s.leaf('sickle', p, a, L, 160 + 95 * (k / len(jobs)) ** .8, rand.uniform(-.9, .9), wide=1.05)
    return s.done()


def lentisk_spray(rand, px):
    """Stalks of paired blunt leaflets."""
    s = Sheet(px); stalks = []
    s.line([(.5, 1), (.5, .5)], .011, 100)
    for k in range(34):
        y = rand.uniform(.34, .92); a = -np.pi / 2 + rand.uniform(-1.35, 1.35) * (1 if y > .55 else .8); stalks.append((np.array([.5 + rand.normal() * .03, y]), a, rand.uniform(.22, .32)))
    for k, (p, a, L) in enumerate(stalks):
        v = 155 + 100 * (k / len(stalks)); e = p + np.array([np.cos(a), np.sin(a)]) * L; s.line([p, e], .006, int(v * .7))
        for j in range(5):
            q = p + (e - p) * (.2 + .19 * j)
            for sd in (-1, 1): s.leaf('leaflet', q, a + sd * rand.uniform(.75, 1.05), L * rand.uniform(.30, .38), v * rand.uniform(.92, 1.03), 0, wide=.95)
    return s.done()


def grass_card(rand, px, heads):
    """A fan of long thin blades from the middle of the bottom edge, and nodding seed sprays above them."""
    s = Sheet(px); jobs = []
    for k in range(46):
        x = .5 + rand.normal() * .13; lean = rand.normal() * .42 + (x - .5) * 1.4; L = rand.uniform(.45, .86) * (1 - .25 * min(1, abs(lean))); jobs.append((x, lean, L))
    def blade(x, lean, L, w, v0, v1, flop):
        t = np.linspace(0, 1, 18); px_ = x + lean * L * t ** 1.8 * .9; py = 1 - L * (t - flop * t ** 3.2 * .5); ww = w * np.sin(np.pi * (t * .86 + .12)) ** .6 * (1 - t ** 3)
        c = np.c_[px_, py]; n = np.gradient(c, axis=0); n = np.c_[-n[:, 1], n[:, 0]]; n /= np.linalg.norm(n, axis=1, keepdims=True); A, B = c + n * ww[:, None], c - n * ww[:, None]
        for i in range(17):
            v = int(v0 + (v1 - v0) * t[i]); s.d.polygon([tuple(q * s.S) for q in (A[i], A[i + 1], c[i + 1], c[i])], fill=(v, v, v, 255)); v = int(v * .84); s.d.polygon([tuple(q * s.S) for q in (B[i], B[i + 1], c[i + 1], c[i])], fill=(v, v, v, 255))
        return c
    for k, (x, lean, L) in enumerate(jobs): f = k / len(jobs); blade(x, lean, L, rand.uniform(.0075, .0115), 70 + 60 * f, 165 + 88 * f, rand.uniform(0, .75))
    for _ in range(heads):
        x = .5 + rand.normal() * .07; lean = rand.normal() * .3; c = blade(x, lean, rand.uniform(.82, .97), .0035, 120, 225, .12)
        for t in np.linspace(.62, .99, 9):
            p = np.array([np.interp(t, np.linspace(0, 1, 18), c[:, 0]), np.interp(t, np.linspace(0, 1, 18), c[:, 1])]); sd = rand.choice([-1, 1]); w = (1.05 - t) * .28 + .02
            q = p + np.array([sd * w * rand.uniform(.6, 1.1), rand.uniform(-.02, .02)]); e = q + np.array([sd * .008, .022]); s.line([p, q, e], .0025, 200); s.leaf('leaflet', e, np.pi / 2 + rand.normal() * .15, .062, rand.uniform(215, 255), 0, wide=.7)
    return s.done()


def beech_spray(rand, px):
    """A flat fan: a zigzag twig, side twigs to left and right, and oval leaves in two ranks that hardly overlap."""
    s = Sheet(px); jobs = []; twigs = [(np.array([.5, 1.]), np.array([.5 + rand.uniform(-.05, .05), .20]))]
    for k in range(8):
        t = .10 + .78 * k / 7; sd = -1 if k % 2 else 1; p = twigs[0][0] + (twigs[0][1] - twigs[0][0]) * t; a = -np.pi / 2 + sd * rand.uniform(.70, 1.05); twigs.append((p, p + np.array([np.cos(a), np.sin(a)]) * (.42 - .20 * t) * rand.uniform(.85, 1.1)))
    for i, (p, q) in enumerate(twigs):
        s.line([p, q], .008 if i == 0 else .005, 120); ax = np.arctan2(*(q - p)[::-1]); n = max(4, int(np.linalg.norm(q - p) / .052))
        for j in range(n + 1): t = .12 + .88 * j / n; jobs.append((p + (q - p) * t, ax + (0 if j == n else (-1 if j % 2 else 1) * rand.uniform(.55, .95)), rand.uniform(.115, .150)))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): s.leaf('oval', p, a, L, 152 + 103 * (k / len(jobs)) ** .8, rand.uniform(-.35, .35), wide=1.02)
    return s.done()


def birch_spray(rand, px):
    """Drawn hanging from its stalk: long threads that fall side by side, small leaves on short stalks all the way down."""
    s = Sheet(px); jobs = []; s.line([(.5, 1.), (.5, .86)], .009, 90)
    for k in range(9):
        x = .5 + (k - 4) * .098 + rand.normal() * .02; end = rand.uniform(.04, .34); P = [np.array([.5 + (x - .5) * .30, .985]), np.array([.5 + (x - .5) * .85, .86 + rand.uniform(-.03, .05)]), np.array([x, (end + .8) / 2]), np.array([x + rand.normal() * .02, end])]; s.line(P, .0040, 125); n = int((.93 - end) / .030)
        for j in range(n):
            t = .35 + 2.65 * j / max(1, n - 1); q = np.array([np.interp(t, range(4), [p[i] for p in P]) for i in (0, 1)]); sd = -1 if j % 2 else 1; a = -np.pi / 2 + sd * rand.uniform(.35, 1.15); m = q + np.array([np.cos(a), np.sin(a)]) * .022; s.line([q, m], .0028, 110); jobs.append((m, a * .6 - np.pi / 2 * .4 + rand.normal() * .25, rand.uniform(.066, .092)))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): s.leaf('triangle', p, a, L, 158 + 97 * (k / len(jobs)) ** .8, rand.uniform(-.4, .4))
    return s.done()


def baobab_spray(rand, px):
    """A stubby twig and, at its end and sides, whole hands of five to seven fingers."""
    s = Sheet(px); s.line([(.5, 1.), (.5, .55)], .022, 130); hands = []
    for x, y in ((.5, .30), (.28, .42), (.73, .40), (.36, .64), (.66, .66), (.50, .52), (.20, .66), (.82, .64)): p = np.array([x, y]) + rand.normal(size=2) * .025; s.line([(.5, max(.6, y + .18)), p], .007, 150); hands.append((p, np.arctan2(p[1] - .85, p[0] - .5)))
    rand.shuffle(hands); m = len(hands)
    for k, (p, ax) in enumerate(hands):
        n = int(rand.integers(5, 8))
        for j in sorted(range(n), key=lambda j: -abs(j - (n - 1) / 2)): s.leaf('finger', p, ax + (j - (n - 1) / 2) * .62 + rand.normal() * .08, rand.uniform(.17, .215) * (1.08 - .10 * abs(j - (n - 1) / 2)), (165 + 90 * k / m) * rand.uniform(.9, 1.), rand.uniform(-.3, .3))
    return s.done()


def palm_frond(rand, px):
    """One feather frond, foot at the bottom, drawn as wide as it is long: the game narrows it, and folds it along its rib."""
    s = Sheet(px); jobs = []; n = 40
    for j in range(n):
        t = .10 + .88 * j / (n - 1); y = 1 - t * .97; L = .47 * np.sin(np.pi * np.clip(t * .86 + .14, 0, 1)) ** .75 * rand.uniform(.82, 1.06) + .02
        for sd in (-1, 1): a = -np.pi / 2 + sd * (1.02 - .55 * t + rand.normal() * .07); jobs.append((np.array([.5, y]), a, min(L / max(.5, abs(np.cos(a))), (y - .01) / max(.05, -np.sin(a)))))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): s.leaf('needle', p, a, L, 140 + 112 * (k / len(jobs)), rand.uniform(-.12, .12), wide=.40)
    s.line([(.5, 1.), (.5, .90)], .16, 150); s.line([(.5, .92), (.5, .80)], .085, 175)  # the broad foot of the stalk closes the heart of the head
    s.line([(.5, 1.), (.5, .5)], .030, 205); s.line([(.5, .5), (.5, .03)], .016, 215); return s.done()


def thistle_card(rand, px, k):
    """A whole plant from the side: stems that fork near the top, spiny leaves, and a brush of a flower on every scaly cup. Gives (leaf, blossom)."""
    s, b = Sheet(px), Sheet(px); jobs, heads = [], []
    for x1, y1 in ((.5 + rand.normal() * .03, .13), (.33 + rand.normal() * .03, .27), (.69 + rand.normal() * .03, .24))[:3 if k % 2 == 0 else 2]:
        P = [np.array([.5 + (x1 - .5) * .25, 1.]), np.array([.5 + (x1 - .5) * .7, .58]), np.array([x1, y1])]; s.line(P, .013, 150); at = lambda t: np.array([np.interp(t, (0, .5, 1), [p[i] for p in P]) for i in (0, 1)]); heads.append(P[2])
        for j in range(3): t = .74 + .09 * j; sd = -1 if j % 2 else 1; p = at(t); q = p + np.array([sd * rand.uniform(.07, .13), -rand.uniform(.09, .15)]); s.line([p, q], .007, 150); heads.append(q)
        for j in range(10): t = .03 + .80 * j / 9; sd = -1 if j % 2 else 1; jobs.append((at(t), -np.pi / 2 + sd * rand.uniform(.55, 1.2), rand.uniform(.17, .25) * (1.15 - .75 * t)))
    rand.shuffle(jobs)
    for i, (p, a, L) in enumerate(jobs): s.leaf('spiny', p, a, L, (150 + 100 * (i / len(jobs))) * (.86 + .14 * min(1, 1.6 * (1 - p[1]))), rand.uniform(-.7, .7) + .35 * np.sign(np.cos(a)), wide=1.1)
    for h in heads:
        w = rand.uniform(.019, .026); h = np.clip(h, .09, .93)
        for i in range(26): a = -np.pi / 2 + rand.uniform(-.95, .95); b.line([h + np.array([0, -w * .5]), h + np.array([np.cos(a) * w * 1.5, np.sin(a) * w * 2.5 - w * .3])], .0070, int(rand.uniform(165, 255)))
        s.d.ellipse([tuple((h + [-w, -w * .9]) * s.S), tuple((h + [w, w * 1.25]) * s.S)], fill=(120, 120, 120, 255))
        for i in range(12): a = rand.uniform(0, 3.14); s.leaf('leaflet', h + np.array([np.cos(a) * w * .7, np.sin(a) * w * .8]), -np.pi / 2 + np.cos(a) * .5, w * 1.1, rand.uniform(105, 165), 0, wide=.8)
    return s.done(), b.done()


def flower(s, at, r, v, rand, n=5):
    """One open flower, on the blossom's own sheet: pale petals and a dark throat."""
    a0 = rand.uniform(0, 6.28); q = rand.uniform(.62, 1)
    for k in range(n): s.leaf('petal', at, a0 + k * 6.28 / n + rand.normal() * .1, r * (q if k % 2 else 1), v * rand.uniform(.9, 1.), 0, ink=.80, wide=1.15)
    w = r * .22; s.d.ellipse([tuple((np.asarray(at) - w) * s.S), tuple((np.asarray(at) + w) * s.S)], fill=(int(v * .72),) * 3 + (255,))


def spruce_spray(rand, px):
    """A bough's end from above: a stem, side shoots combed forward, all close-set short needles."""
    s = Sheet(px); jobs = []; bend = rand.uniform(-.06, .06); stem = [np.array([.5, 1.]), np.array([.5 + bend * .4, .55]), np.array([.5 + bend, .10])]; at = lambda t: np.array([np.interp(t, (0, .5, 1), [q[i] for q in stem]) for i in (0, 1)])
    shoots = [(stem[0], stem[2], 150)]
    for k in range(15):
        t = .04 + .86 * k / 14; sd = -1 if k % 2 else 1; L = (.40 - .30 * t) * rand.uniform(.75, 1.15); a = -np.pi / 2 + sd * rand.uniform(.75, 1.1); p = at(t); e = p + np.array([np.cos(a), np.sin(a)]) * L; shoots.append((p, e, 62))
        if L > .24:
            for u in (.4, .68): b = a - sd * rand.choice([-1, 1]) * rand.uniform(.5, .8); q = p + (e - p) * u; shoots.append((q, q + np.array([np.cos(b), np.sin(b)]) * L * .42, 30))
    for a, b, n in shoots:
        s.line([a, b], .008, 100); ax = np.arctan2(*(b - a)[::-1])
        for _ in range(int(n * 1.15)): t = rand.random() ** .9; jobs.append((a + (b - a) * t, ax + rand.choice([-1, 1]) * rand.uniform(.35, 1.05) * (1.1 - .6 * t), rand.uniform(.042, .062)))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): s.line([p, p + np.array([np.cos(a), np.sin(a)]) * L], .0075, int(125 + 130 * (k / len(jobs)) * rand.uniform(.8, 1)))
    return s.done()


def spruce_bough(rand, px):
    """A whole bough from the side, trunk at the left: it sags, turns up at the tip, and its shoots hang below it."""
    s = Sheet(px); jobs = []; X = np.linspace(0, 1, 24); sag = rand.uniform(.16, .22); y = lambda x: .20 + sag * np.sin(np.pi * min(1, x * 1.04) ** 1.15) - .05 * x ** 5
    s.line([(x * .97, y(x)) for x in X], .012, 95); shoots = [((x0 * .97, y(x0)), (x1 * .97, y(x1)), 34) for x0, x1 in zip(X[4:-1:3], X[7::3])]
    for k in range(26):
        x = .08 + .88 * k / 25; L = (.34 * np.sin(np.pi * min(1, x * .86 + .10)) ** .8 + .10) * rand.uniform(.62, 1.2); p = np.array([x * .97, y(x)]); q = p + np.array([L * rand.uniform(.05, .42), L]); shoots.append((p, q, int(46 + 90 * L)))
    for k in range(9): x = .3 + .68 * k / 8; p = np.array([x * .97, y(x)]); shoots.append((p, p + np.array([.06, -.05]) * rand.uniform(.6, 1.2), 20))
    for a, b, n in shoots:
        a, b = np.array(a), np.array(b); s.line([a, b], .007, 95); ax = np.arctan2(*(b - a)[::-1])
        for _ in range(n): t = rand.random(); jobs.append((a + (b - a) * t, ax + rand.choice([-1, 1]) * rand.uniform(.3, 1.0), rand.uniform(.035, .052)))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): s.line([p, p + np.array([np.cos(a), np.sin(a)]) * L], .0075, int((125 + 130 * (k / len(jobs)) * rand.uniform(.8, 1)) * (1.05 - .30 * max(0, p[1] - .3))))
    return s.done()


def tuft_spray(rand, px):
    """An umbrella pine's shoots: a few upright twigs, each with a round brush of long needles at its end."""
    s = Sheet(px); jobs = []; ends = []
    for x, y in ((.5, .34), (.27, .47), (.74, .45), (.38, .62), (.63, .64)):
        p = np.array([x, y]) + rand.normal(size=2) * .025; m = np.array([.5 + (p[0] - .5) * .45, .80]); s.line([(.5, 1.), m, p], .010, 120); ends.append((p, np.arctan2(p[1] - .92, p[0] - .5)))
    for p, ax in ends:
        for _ in range(120): b = np.clip(rand.normal() * .95, -2.3, 2.3); jobs.append((p + rand.normal(size=2) * .012, ax + b, rand.uniform(.17, .25) * (1 - .10 * abs(b))))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): s.line([p, p + np.array([np.cos(a), np.sin(a)]) * L], .0056, int(118 + 137 * (k / len(jobs))))
    return s.done()


def cypress_spray(rand, px):
    """Upright flame: cords of tiny scale leaves, forking close and all pointing up."""
    s = Sheet(px); cords = []
    def go(p, a, L, k):
        q = p + np.array([np.cos(a), np.sin(a)]) * L; cords.append((p, q, k))
        if k:
            for u in (.25, .5, .75, 1.): sd = rand.choice([-1, 1]); go(p + (q - p) * u, a + sd * rand.uniform(.28, .62), L * rand.uniform(.40, .58) * (1.1 - .3 * u), k - 1)
    for x, a, L in ((.5, 0, .62), (.44, -.24, .50), (.56, .24, .50), (.5, -.10, .74), (.5, .13, .68)): go(np.array([x, .97]), -np.pi / 2 + a + rand.normal() * .04, L, 2)
    cords.sort(key=lambda c: -c[2]); m = len(cords)
    for k, (p, q, d) in enumerate(cords):
        n = max(2, int(np.linalg.norm(q - p) / .013)); ax = np.arctan2(*(q - p)[::-1]); v = 128 + 122 * (k / m) ** .8
        for j in range(n + 1):
            c = p + (q - p) * j / n; w = .0125
            for sd in (-1, 1): s.leaf('petal', c, ax + sd * .5, .027, v * (1 - .12 * (j % 2)) * rand.uniform(.92, 1.02), 0, ink=.7)
    return s.done()


def rosemary_spray(rand, px):
    """A few straight wands set all round with narrow leaves, and flowers in the upper joints. Gives (leaf, blossom)."""
    s, b = Sheet(px), Sheet(px); jobs, open_ = [], []
    for x0, x1, y1 in ((.5, .5, .04), (.47, .30, .14), (.53, .71, .12), (.46, .15, .33), (.54, .86, .30)):
        p, q = np.array([x0, 1.]), np.array([x1 + rand.normal() * .02, y1 + rand.uniform(0, .05)]); L = np.linalg.norm(q - p); ax = np.arctan2(*(q - p)[::-1]); s.line([p, q], .009, 115); n = int(L / .021)
        for j in range(n):
            t = .10 + .90 * j / n; c = p + (q - p) * t; ll = rand.uniform(.070, .095) * (1.05 - .45 * t ** 4)
            for sd in (-1, 1): jobs.append((c, ax + sd * rand.uniform(.45, .95) * (1.1 - .45 * t), ll))
            if j % 3 == 0: jobs.append((c, ax + rand.normal() * .35, ll * .8))
            if .38 < t < .95 and rand.random() < .34: open_.append(c + rand.normal(size=2) * .016)
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): s.leaf('needle', p, a, L, 140 + 112 * (k / len(jobs)), rand.uniform(-.3, .3))
    for c in open_: flower(b, c, rand.uniform(.022, .032), rand.uniform(205, 255), rand)
    return s.done(), b.done()


def oleander_spray(rand, px):
    """Stalks with long narrow leaves in threes, and a loose head of flowers at the tips. Gives (leaf, blossom)."""
    s, b = Sheet(px), Sheet(px); jobs = []; heads = []
    for x1, y1 in ((.5, .20), (.27, .36), (.73, .34)):
        p, q = np.array([.5, 1.]), np.array([x1, y1]) + rand.normal(size=2) * .02; m = np.array([.5 + (x1 - .5) * .45, .70]); s.line([p, m, q], .011, 130); heads.append(q)
        for j in range(7):
            t = .12 + .88 * j / 6; c = p + (m - p) * t * 2 if t < .5 else m + (q - m) * (t - .5) * 2; ax = np.arctan2(*(q - m)[::-1])
            for sd in (-1, 0, 1): jobs.append((c, ax + sd * rand.uniform(.55, 1.15) * (1.15 - .4 * t) + rand.normal() * .18, rand.uniform(.24, .35) * (1.05 - .3 * t ** 3)))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): L = min(L, .98 * min([abs(((0 if d < 0 else 1) - c) / d) if abs(d) > .05 else 9 for c, d in zip(p, (np.cos(a), np.sin(a)))])); s.leaf('lance', p, a, L, 150 + 104 * (k / len(jobs)) ** .8, rand.uniform(-.55, .55), wide=1.12)
    for h in heads:
        for _ in range(9): flower(b, np.clip(h + rand.normal(size=2) * np.array([.055, .042]), .05, .95), rand.uniform(.050, .066), rand.uniform(215, 255), rand)
    return s.done(), b.done()


def acacia_spray(rand, px):
    """A thorny twig with many small ferny leaves: each a stalk set with pairs of tiny blunt leaflets."""
    s = Sheet(px); jobs = []; ends = []
    s.line([(.5, 1.), (.5, .55), (.5 + rand.uniform(-.06, .06), .22)], .010, 105)
    for k in range(9):
        y = .90 - .075 * k; sd = -1 if k % 2 else 1; a = -np.pi / 2 + sd * rand.uniform(.75, 1.25); p = np.array([.5, y]); q = p + np.array([np.cos(a), np.sin(a)]) * rand.uniform(.24, .42); s.line([p, q], .006, 110); ends += [(p + (q - p) * u, a) for u in (.35, .62, .85, 1.)]
        for z in (-.5, .5): s.line([p, p + np.array([np.cos(a + z), np.sin(a + z)]) * .07], .0030, 225)
    ends += [(np.array([.5, y]), -np.pi / 2) for y in (.22, .34, .46)]
    for q, a in ends:
        for _ in range(3): jobs.append((q + rand.normal(size=2) * .018, a + rand.uniform(-1.5, 1.5), rand.uniform(.085, .135)))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs):
        v = 135 + 118 * (k / len(jobs)) ** .8; u = np.array([np.cos(a), np.sin(a)]); s.line([p, p + u * L], .0034, int(v * .7))
        for j in range(11):
            t = .14 + .86 * j / 10; w = L * .22 * np.sin(np.pi * (.12 + .80 * t)) ** .7
            for sd in (-1, 1): s.leaf('needle', p + u * L * t, a + sd * 1.12, w, v * rand.uniform(.92, 1.03), 0, ink=.75, wide=2.1)
    return s.done()


def willow_spray(rand, px):
    """Drawn hanging from its stalk: whippy shoots that fall side by side, with slim leaves that point down along them."""
    s = Sheet(px); jobs = []; s.line([(.5, 1.), (.5, .88)], .010, 110)
    for k in range(8):
        x = .5 + (k - 3.5) * .108 + rand.normal() * .02; end = rand.uniform(.05, .30); P = [np.array([.5 + (x - .5) * .25, .985]), np.array([.5 + (x - .5) * .80, .80 + rand.uniform(-.03, .05)]), np.array([x, (end + .8) / 2]), np.array([x + rand.normal() * .02, end])]; s.line(P, .0045, 135); n = int((.95 - end) / .038)
        for j in range(n): t = .30 + 2.70 * j / max(1, n - 1); q = np.array([np.interp(t, range(4), [p[i] for p in P]) for i in (0, 1)]); sd = -1 if j % 2 else 1; jobs.append((q, -np.pi / 2 + sd * rand.uniform(.22, .62), rand.uniform(.125, .180)))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): s.leaf('lance', p, a, min(L, max(.05, (p[1] - .01) / max(.05, -np.sin(a)))), 156 + 98 * (k / len(jobs)) ** .8, rand.uniform(-.35, .35), wide=1.25)
    return s.done()


def wisp_spray(rand, px):
    """Thread-fine green shoots, forking and nodding over, and slim plumes of tiny flowers at their ends. Gives (leaf, blossom)."""
    s, b = Sheet(px), Sheet(px); jobs = []
    for k in range(11):
        x = .5 + (k - 5) * .082 + rand.normal() * .02; end = rand.uniform(.05, .26) + abs(x - .5) * .45; P = np.array([[.5, 1.], [.5 + (x - .5) * .45, .66], [x, (end + .55) / 2], [x + np.sign(x - .5) * rand.uniform(.01, .06), end]]); s.line(P, .0055, 125); at = lambda t: np.array([np.interp(t, (0, .34, .7, 1), P[:, i]) for i in (0, 1)])
        for j in range(16):
            t = .16 + .84 * j / 15; p = at(t); a = -np.pi / 2 + (x - .5) * 1.4 + (-1 if j % 2 else 1) * rand.uniform(.30, .75); L = rand.uniform(.07, .15) * (1.15 - .5 * t); e = p + np.array([np.cos(a), np.sin(a)]) * L; jobs.append((p, e))
            if t > .52:
                for i in range(20): u = rand.random(); c = p + (e - p) * u * 1.1 + rand.normal(size=2) * .0055; w = rand.uniform(.0040, .0075); v = int(rand.uniform(165, 255)); b.d.ellipse([tuple((c - w) * b.S), tuple((c + w) * b.S)], fill=(v, v, v, 255))
    rand.shuffle(jobs)
    for k, (p, e) in enumerate(jobs):
        v = int(130 + 122 * k / len(jobs)); s.line([p, e], .0062, v); a = np.arctan2(*(e - p)[::-1])
        for u in (.35, .55, .75): q = p + (e - p) * u; z = a + rand.choice([-1, 1]) * .5; s.line([q, q + np.array([np.cos(z), np.sin(z)]) * .045], .0046, v)
    return s.done(), b.done()


def hand_spray(rand, px):
    """A thick twig that forks, and at each end whole hands of seven leaflets, spread like a parasol."""
    s = Sheet(px); s.line([(.5, 1.), (.5, .60)], .018, 125); hands = []
    for x, y in ((.5, .17), (.32, .25), (.69, .24), (.19, .40), (.82, .39), (.42, .40), (.60, .41), (.27, .56), (.74, .56), (.50, .57), (.17, .70), (.84, .70), (.37, .74), (.64, .74)): p = np.array([x, y]) + rand.normal(size=2) * .022; s.line([(.5, max(.62, min(.95, y + .20))), p], .007, 135); hands.append(p)
    rand.shuffle(hands); m = len(hands)
    for k, p in enumerate(hands):
        n = 7; a0 = rand.uniform(0, 6.28); sq = rand.uniform(.70, 1.)
        for j in range(n): a = a0 + j * 6.28 / n + rand.normal() * .07; s.leaf('finger', p, a, rand.uniform(.105, .132) * (sq + (1 - sq) * abs(np.cos(a))), (150 + 103 * k / m) * (1 - .10 * np.sin(a)) * rand.uniform(.92, 1.), rand.uniform(-.25, .25), wide=1.05)
    return s.done()


def oval_spray(rand, px):
    """A stout twig with side shoots, each ending in a rosette of broad blunt leaves with a pale middle rib."""
    s = Sheet(px); jobs = []; s.line([(.5, 1.), (.5, .30)], .013, 115); ends = [(np.array([.5, .28]), -np.pi / 2)]
    for y, sd in ((.88, -1), (.80, 1), (.70, -1), (.62, 1), (.52, -1), (.44, 1)): a = -np.pi / 2 + sd * rand.uniform(.70, 1.15); p = np.array([.5, y]); q = p + np.array([np.cos(a), np.sin(a)]) * rand.uniform(.19, .30); s.line([p, q], .008, 120); ends.append((q, a)); jobs.append((p + (q - p) * .45, a + rand.choice([-1, 1]) * .9, rand.uniform(.13, .17)))
    for q, a in ends:
        for j in range(8): z = (j - 3.5) * .62; jobs.append((q, a + z + rand.normal() * .12, rand.uniform(.145, .195) * (1.05 - .11 * abs(z))))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): L = min(L, .98 * min([abs(((0 if d < 0 else 1) - c) / d) if abs(d) > .05 else 9 for c, d in zip(p, (np.cos(a), np.sin(a)))])); s.leaf('oval', p, a, L, 138 + 114 * (k / len(jobs)) ** .8, rand.uniform(-.3, .3), wide=1.12)
    return s.done()


def wattle_spray(rand, px):
    """Drawn hanging: long curved leaves, thin as a sickle, and strings of round fluffy flowers among them. Gives (leaf, blossom)."""
    s, b = Sheet(px), Sheet(px); jobs, balls = [], []; main = np.array([[.5, 1.], [.5 + rand.uniform(-.06, .06), .72], [.5 + rand.uniform(-.10, .10), .34]]); s.line(main, .009, 120); at = lambda t: np.array([np.interp(t, (0, .45, 1), main[:, i]) for i in (0, 1)])
    for k in range(9):
        t = .05 + .90 * k / 8; p = at(t); sd = -1 if k % 2 else 1; q = p + np.array([sd * rand.uniform(.16, .36), -rand.uniform(.05, .20)]); s.line([p, q], .006, 125)
        for _ in range(7): u = rand.uniform(.10, 1.05); jobs.append((p + (q - p) * u, -np.pi / 2 + sd * .25 + rand.normal() * .50, rand.uniform(.21, .32)))
        for j in range(2):
            c = p + (q - p) * rand.uniform(.2, 1.); z = -np.pi / 2 + rand.normal() * .8; n = int(rand.integers(5, 9)); e = c + np.array([np.cos(z), np.sin(z)]) * n * .026; b.line([c, e], .0035, 150)
            for i in range(n): balls.append(np.clip(c + (e - c) * (i + 1) / n + np.array([-np.sin(z), np.cos(z)]) * (.017 if i % 2 else -.017), .03, .97))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): L = min(L, .98 * min([abs(((0 if d < 0 else 1) - c) / d) if abs(d) > .05 else 9 for c, d in zip(p, (np.cos(a), np.sin(a)))])); s.leaf('sickle', p, a, L, 146 + 108 * (k / len(jobs)) ** .8, rand.uniform(-1., 1.), wide=1.45)
    for c in balls:
        r = rand.uniform(.017, .023); b.d.ellipse([tuple((c - r * .8) * b.S), tuple((c + r * .8) * b.S)], fill=(196, 196, 196, 255))
        for _ in range(34): z = rand.uniform(0, 6.28); q = r * rand.uniform(.55, 1.12); b.line([c, c + np.array([np.cos(z), np.sin(z)]) * q], .0030, int(np.clip(212 - 40 * np.sin(z) + rand.normal() * 16, 150, 255)))
    return s.done(), b.done()


def bamboo_spray(rand, px):
    """Drawn hanging: wiry side shoots, each with a fan of pointed blades at its end."""
    s = Sheet(px); jobs = []; s.line([(.5, 1.), (.5 + rand.uniform(-.05, .05), .45)], .008, 160); fans = [(np.array([.5, .45]), -np.pi / 2)]
    for k in range(9): y = .93 - .058 * k; sd = -1 if k % 2 else 1; a = -np.pi / 2 + sd * rand.uniform(.55, 1.15); p = np.array([.5, y]); q = p + np.array([np.cos(a), np.sin(a)]) * rand.uniform(.14, .34); s.line([p, q], .005, 160); fans.append((q, a * .6 - np.pi / 2 * .4)); fans.append((p + (q - p) * .5, a))
    for q, a in fans:
        for j in range(5): jobs.append((q, a + (j - 2) * .42 + rand.normal() * .12, rand.uniform(.17, .26) * (1.05 - .10 * abs(j - 2))))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs): L = min(L, .98 * min([abs(((0 if d < 0 else 1) - c) / d) if abs(d) > .05 else 9 for c, d in zip(p, (np.cos(a), np.sin(a)))])); s.leaf('lance', p, a, L, 150 + 104 * (k / len(jobs)) ** .8, rand.uniform(-.4, .4), wide=.62)
    return s.done()


def fern_frond(rand, px):
    """One great lacy frond, foot at the bottom: side fronds in pairs, each cut again into small toothed leaflets."""
    s = Sheet(px); jobs = []; n = 25
    for j in range(n):
        t = .12 + .86 * j / (n - 1); y = 1 - t * .97; L = .46 * np.sin(np.pi * np.clip(t * .83 + .16, 0, 1)) ** .9 * rand.uniform(.92, 1.04) + .012
        for sd in (-1, 1): jobs.append((np.array([.5, y]), -np.pi / 2 + sd * (1.32 - .42 * t), L))
    rand.shuffle(jobs)
    for k, (p, a, L) in enumerate(jobs):
        v = 142 + 108 * (k / len(jobs)); m = max(5, int(L / .020)); u = np.array([np.cos(a), np.sin(a)]); s.line([p, p + u * L], .0045, int(v * .72))
        for i in range(m):
            q = i / m
            for sd in (-1, 1): s.leaf('leaflet', p + u * L * (.05 + .95 * q), a + sd * (1.15 - .35 * q), (.046 - .030 * q) * min(1, L / .16 + .35), v * rand.uniform(.9, 1.04), 0, ink=.55, wide=1.15)
    s.line([(.5, 1.), (.5, .5)], .020, 175); s.line([(.5, .5), (.5, .03)], .010, 195); return s.done()


def cactus_flower(rand, px):
    """Looking down on one waxy flower: rings of blunt petals round a full middle."""
    s = Sheet(px); c = np.array([.5, .5]); a0 = rand.uniform(0, 6.28)
    for ring, n, r, v in ((0, 11, .47, 205), (1, 10, .40, 232), (2, 7, .28, 250)):
        for k in range(n): s.leaf('petal', c, a0 + ring * .3 + k * 6.28 / n, r * rand.uniform(.92, 1.), v, 0, ink=.8, wide=1.2)
    for _ in range(60): p = c + rand.normal(size=2) * .055; w = rand.uniform(.008, .014); v = int(rand.uniform(190, 236)); s.d.ellipse([tuple((p - w) * s.S), tuple((p + w) * s.S)], fill=(v, v, v, 255))
    return s.done()


def cactus_skin(rand, px):
    """One rib and one furrow, side by side, and a star of spines at every step up the rib: it repeats both ways."""
    y, x = np.mgrid[0:px, 0:px] / px; rib = .5 + .5 * np.cos(2 * np.pi * x * 4); g = 112 + 108 * rib ** .8 + _noise(rand, px, 8, 8) * 4; im = Image.fromarray(np.clip(g, 0, 255).astype('u1')).convert('RGB').resize((px * OVER, px * OVER), Image.BICUBIC); d = ImageDraw.Draw(im); S = px * OVER
    for k in range(5):
        for j in range(12):
            c = np.array([k / 4, (j + .5) / 12]) * S; w = .011 * S; d.ellipse([tuple(c - w), tuple(c + w)], fill=(176,) * 3)
            for _ in range(9): a = rand.uniform(0, 6.28); L = rand.uniform(.022, .046) * S; d.line([tuple(c), tuple(c + np.array([np.cos(a), np.sin(a)]) * L)], fill=(255,) * 3, width=int(S * .0042))
    return im.resize((px, px), Image.LANCZOS)


def _noise(rand, n, fx, fy):
    """Smooth noise that repeats: a few waves of whole-number turns."""
    y, x = np.mgrid[0:n, 0:n] / n; out = np.zeros((n, n))
    for _ in range(26):
        kx, ky = rand.integers(-fx, fx + 1), rand.integers(-fy, fy + 1); out += np.cos(2 * np.pi * (kx * x + ky * y) + rand.uniform(0, 6.28)) / (1 + .25 * (abs(kx) + abs(ky)))
    return out / out.std()


def bark(rand, kind, n=256):
    y, x = np.mgrid[0:n, 0:n] / n
    if kind == 'ridged':      # oak: upright ridges, dark cracks that wander and join
        w = _noise(rand, n, 2, 6) * .022 + _noise(rand, n, 7, 14) * .010; r = np.abs(np.sin(np.pi * 9 * (x + w))) ; cut = np.abs(np.sin(np.pi * 5 * (y + .5 * x * 0 + _noise(rand, n, 4, 3) * .06)))
        g = 142 + 84 * np.clip(r * 1.25, 0, 1) ** .9; g *= np.where(cut < .16, .84 + 1.0 * cut, 1); g += _noise(rand, n, 24, 7) * 11 + _noise(rand, n, 4, 4) * 7
    elif kind == 'plates':    # pine: long flat plates with dark seams
        P = np.c_[rand.random((46, 1)), rand.random((46, 1))]; d = []
        for px, py in P:
            dx = np.abs(x - px + _noise(rand, n, 3, 3) * 0); dx = np.minimum(dx, 1 - dx); dy = np.abs(y - py); dy = np.minimum(dy, 1 - dy); d.append(np.hypot(dx * 1.9, dy))
        d = np.sort(np.array(d), 0); e = d[1] - d[0] + _noise(rand, n, 14, 14) * .004; ton = _noise(rand, n, 5, 5)
        g = 140 + 85 * np.clip(e / .035, 0, 1) ** .7 + ton * 9 + _noise(rand, n, 22, 8) * 7
    elif kind == 'smooth':    # gum: large soft patches, a few hanging threads
        a = _noise(rand, n, 3, 3); g = 226 + 12 * np.tanh(a * 2.2) + 12 * np.tanh(_noise(rand, n, 5, 4) * 3) + _noise(rand, n, 20, 4) * 3
        e = np.abs(a); g -= 34 * np.exp(-(e / .07) ** 2)
    elif kind == 'scales':    # spruce: small round thin flakes
        P = rand.random((170, 2)); d = []
        for px, py in P: dx = np.abs(x - px); dx = np.minimum(dx, 1 - dx); dy = np.abs(y - py); dy = np.minimum(dy, 1 - dy); d.append(np.hypot(dx, dy * .85))
        i = np.argmin(d, 0); d = np.sort(np.array(d), 0); ton = rand.uniform(-1, 1, 170)[i]; g = 158 + 56 * np.clip((d[1] - d[0]) / .022, 0, 1) ** .6 + ton * 13 + _noise(rand, n, 18, 18) * 6
    elif kind == 'strips':    # cypress, rosemary: long thin strips, peeling
        r = np.abs(np.sin(np.pi * 11 * (x + _noise(rand, n, 3, 2) * .012 + _noise(rand, n, 9, 5) * .006))); g = 128 + 92 * np.clip(r * 1.3, 0, 1) ** .8 + _noise(rand, n, 26, 3) * 12 + _noise(rand, n, 5, 7) * 6
    elif kind == 'birch':     # white paper, thin dark lines across it, and black diamonds
        g = 232 + _noise(rand, n, 3, 3) * 5 + _noise(rand, n, 5, 26) * 4
        for _ in range(46): px, py, w = rand.random(), rand.random(), rand.uniform(.03, .11); dx = np.abs(x - px); dx = np.minimum(dx, 1 - dx); dy = np.abs(y - py); dy = np.minimum(dy, 1 - dy); g -= rand.uniform(45, 100) * np.exp(-(dx / w) ** 4 - (dy / .005) ** 2)
        for _ in range(5): px, py, w = rand.random(), rand.random(), rand.uniform(.07, .13); dx = np.abs(x - px); dx = np.minimum(dx, 1 - dx); dy = np.abs(y - py); dy = np.minimum(dy, 1 - dy); g -= 195 * np.clip((1.15 - dx / w - dy / (w * .8) + _noise(rand, n, 12, 12) * .06) * 3, 0, 1)
    elif kind == 'rings':     # beech: smooth, clouded, with fine rings across it
        g = 208 + _noise(rand, n, 3, 3) * 9 + _noise(rand, n, 7, 5) * 5; g -= 26 * np.clip(np.abs(np.sin(np.pi * 9 * (y + _noise(rand, n, 3, 2) * .006))) ** 14 * (.5 + .5 * _noise(rand, n, 4, 3)), 0, 1.2)
        for _ in range(2): px, py = rand.random(), rand.random(); dx = np.abs(x - px); dx = np.minimum(dx, 1 - dx); dy = np.abs(y - py); dy = np.minimum(dy, 1 - dy); d = np.hypot(dx / 1.7, dy); g -= 55 * np.exp(-((d - .035) / .008) ** 2) + 30 * np.exp(-(d / .02) ** 2)
    elif kind == 'stubs':     # palm: the cut feet of old fronds, in a spiral of diamonds
        u, v = x * 7 + y * 9, x * 7 - y * 9; a, b = u % 1 - .5, v % 1 - .5; e = np.maximum(np.abs(a), np.abs(b)); g = 172 + 46 * np.clip((.5 - e) / .20, 0, 1) - 34 * np.clip((a - b) * 1.3 + .1, 0, 1) + _noise(rand, n, 22, 5) * 9 + _noise(rand, n, 4, 4) * 5
    elif kind == 'folds':     # baobab: a smooth hide, creased and dimpled
        w = _noise(rand, n, 3, 4) * .02; r = np.abs(np.sin(np.pi * 2 * (x + w * 2))); q = np.abs(np.sin(np.pi * 6 * (y + _noise(rand, n, 4, 3) * .025))); g = 200 + 16 * r ** .7 + _noise(rand, n, 3, 5) * 7 - 24 * np.exp(-(q / .10) ** 2) * np.clip(_noise(rand, n, 3, 5), 0, 1.5) + _noise(rand, n, 9, 9) * 5 + _noise(rand, n, 26, 26) * 3
    elif kind == 'hoops':     # coconut: a pale grey stem, ringed by the scars of fallen fronds, and split here and there
        w = _noise(rand, n, 2, 2) * .010; q = (y * 6 + w * 6) % 1; g = 205 + _noise(rand, n, 5, 6) * 6 + _noise(rand, n, 26, 5) * 5 - 62 * np.exp(-(np.minimum(q, 1 - q) / .055) ** 2) + 18 * np.exp(-((q - .16) / .07) ** 2)
        for _ in range(9): px, py, h = rand.random(), rand.random(), rand.uniform(.03, .08); dx = np.abs(x - px); dx = np.minimum(dx, 1 - dx); dy = np.abs(y - py); dy = np.minimum(dy, 1 - dy); g -= 85 * np.exp(-(dx / .007) ** 2 - (dy / h) ** 4)
    elif kind == 'thorns':    # kapok: smooth and pale, with fine upright lines and stout cones
        g = 218 + _noise(rand, n, 3, 3) * 7 + _noise(rand, n, 16, 3) * 5
        for _ in range(16):
            px, py, w = rand.random(), rand.random(), rand.uniform(.014, .024); dx = (x - px + .5) % 1 - .5; dy = (y - py + .5) % 1 - .5; d = np.hypot(dx, dy) / w; g = np.where(d < 1, 236 - 95 * np.clip(d * .4 + (dx + dy) / w * .45, 0, 1), g - 55 * np.exp(-((np.hypot(dx - w * .5, dy - w * .6) / w) / .9) ** 4) * (d >= 1))
    elif kind == 'shag':      # tree fern: a coat of coarse hair and the black stumps of old stalks
        g = 128 + _noise(rand, n, 34, 5) * 26 + _noise(rand, n, 6, 6) * 10 + _noise(rand, n, 14, 12) * 14
        for _ in range(26): px, py = rand.random(), rand.random(); dx = (x - px + .5) % 1 - .5; dy = (y - py + .5) % 1 - .5; g -= 70 * np.exp(-(dx / .016) ** 2 - (dy / .035) ** 2)
    elif kind == 'cane':      # bamboo: smooth, with a raised ring and a pale bloom under it at every joint
        d = np.minimum(y, 1 - y); g = 212 + _noise(rand, n, 14, 1) * 7 + 30 * np.exp(-((d - .055) / .030) ** 2) - 105 * np.exp(-(d / .016) ** 2)
    else:                     # cracked: small scales
        g = 165 + 40 * np.tanh(_noise(rand, n, 12, 14) * 1.4) + _noise(rand, n, 24, 20) * 10
    return Image.fromarray(np.clip(g, 30, 255).astype('u1')).convert('RGB')


def twig_spray(rand, px):
    """Bare twigs for a tree in winter: a branching spray, no leaves."""
    s = Sheet(px)
    def go(p, a, L, w, k):
        q = p + np.array([np.cos(a), np.sin(a)]) * L; m = (p + q) / 2 + rand.normal(size=2) * L * .08; s.line([p, m, q], w, int(rand.uniform(170, 235)))
        if k: 
            for sd in (-1, 1): go(q, a + sd * rand.uniform(.2, .55), L * rand.uniform(.62, .85), w * .72, k - 1)
            if k > 1: go(m, a + rand.choice([-1, 1]) * rand.uniform(.5, .9), L * .6, w * .6, k - 1)
    go(np.array([.5, 1.0]), -np.pi / 2, .27, .017, 5)
    return s.done()
