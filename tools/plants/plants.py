"""
The recipes: one entry a plant. A recipe says the plant's SHAPE and nothing about its colour or its size -
the game has both already, one per species. Its look sheet is docs/art/sheets/plant-<id>.
"""
import numpy as np
from grow import unit
V = lambda *a: np.array(a, float)


def line(rand, pts, wob=0., n=14):
    """A smooth line through a few points, with a wander."""
    P = np.array(pts, float); t = np.linspace(0, 1, len(P)); T = np.linspace(0, 1, n)
    k = np.stack([np.interp(T, t, P[:, i]) for i in range(3)], 1)
    for _ in range(3): k[1:-1] = (k[:-2] + 2 * k[1:-1] + k[2:]) / 4
    a, b = rand.uniform(0, 6.28, 2), rand.uniform(1.0, 2.2, 2)
    w = np.stack([np.sin(T * 6.28 * b[0] + a[0]) - np.sin(a[0]), 0 * T, np.sin(T * 6.28 * b[1] + a[1]) - np.sin(a[1])], 1)
    return k + w * wob * T[:, None]


def oak(rand):
    """Wide and round-headed, divided low, heavy boughs, foliage in billows with gaps you see through."""
    L = []; a0 = rand.uniform(0, 6.28)
    for k in range(7): a = a0 + k * 6.28 / 7 + rand.normal() * .16; r = rand.uniform(.34, .42); L.append((V(np.cos(a) * r, rand.uniform(.52, .62), np.sin(a) * r), V(.21, .125, .21) * rand.uniform(.88, 1.12)))
    for k in range(6): a = a0 + .5 + k * 6.28 / 6 + rand.normal() * .2; r = rand.uniform(.23, .31); L.append((V(np.cos(a) * r, rand.uniform(.67, .77), np.sin(a) * r), V(.20, .135, .20) * rand.uniform(.88, 1.12)))
    for k in range(3): a = a0 + 1 + k * 2.09; r = rand.uniform(.07, .14); L.append((V(np.cos(a) * r, rand.uniform(.82, .885), np.sin(a) * r), V(.19, .12, .19) * rand.uniform(.9, 1.1)))
    top = V(rand.normal() * .02, .20, rand.normal() * .02)
    trunks = [line(rand, [(0, 0, 0), top], .012)]
    for k in range(3): a = a0 + .4 + k * 2.09; trunks.append(np.r_[[top * V(1, .95, 1)], line(rand, [top, top + V(np.cos(a) * .10, .11, np.sin(a) * .10), top + V(np.cos(a) * .20, .19, np.sin(a) * .20)], .03)[2:]])
    return L, trunks


def pine(rand):
    """A bare stem to halfway and dead stubs on it; above, separate flat cushions of needles on crooked arms."""
    L = []; a = rand.uniform(0, 6.28); lean = V(rand.normal() * .03, 0, rand.normal() * .03)
    n = 11
    for k in range(n):
        t = k / (n - 1); a += 2.4 + rand.normal() * .3; y = .55 + .40 * t; r = (.30 - .20 * t) * rand.uniform(.75, 1.15); w = (.165 - .06 * t) * rand.uniform(.9, 1.15)
        L.append((V(np.cos(a) * r, y, np.sin(a) * r) + lean * y, V(w, w * .42, w)))
    L.append((V(0, .955, 0) + lean, V(.10, .05, .10)))
    stem = line(rand, [(0, 0, 0), lean * .5 + V(0, .5, 0), lean + V(0, .95, 0)], .022, 26)
    T = [stem]
    for y in (rand.uniform(.36, .41), rand.uniform(.44, .5)):
        a = rand.uniform(0, 6.28); p = np.array([np.interp(y, stem[:, 1], stem[:, i]) for i in range(3)]); T.append(line(rand, [p, p + V(np.cos(a) * .05, .004, np.sin(a) * .05), p + V(np.cos(a) * .10, -.012, np.sin(a) * .10)], .01, 5))
    return L, T


def gum(rand):
    """A slight lean, divided at a third into long pale winding limbs; an open crown of hanging leaf in separate clumps."""
    a0 = rand.uniform(0, 6.28); lean = V(np.cos(a0), 0, np.sin(a0)) * .045
    fork = lean + V(0, .30, 0); T = [line(rand, [(0, 0, 0), lean * .35 + V(0, .15, 0), fork], .012)]; L = []
    n = 4
    for k in range(n):
        a = a0 + .3 + k * 6.28 / n + rand.normal() * .2; out = rand.uniform(.27, .37) if k else .12; up = rand.uniform(.70, .84) if k else .90
        d = V(np.cos(a), 0, np.sin(a)); end = fork + d * out + V(0, up - .30, 0)
        T.append(line(rand, [fork * V(1, .97, 1), fork + d * out * .45 + V(0, (up - .3) * .35, 0), fork + d * out * .62 + V(0, (up - .3) * .7, 0), end], .045, 18))
        L.append((end + V(0, .01, 0), V(.13, .075, .13) * rand.uniform(.9, 1.1)))
        for j in range(3): b = a + (j - 1) * 1.15 + rand.normal() * .2; m = fork + (end - fork) * (.62 + .13 * j); L.append((m + V(np.cos(b), 0, np.sin(b)) * rand.uniform(.15, .23) + V(0, rand.uniform(-.03, .06), 0), V(.10, .065, .10) * rand.uniform(.85, 1.15)))
    return L, T


def shrub(rand):
    """A low wild mound, half as wide again as tall, stems fanned from one root, leafy to the ground."""
    L = []; a0 = rand.uniform(0, 6.28); w = 1.5 / 2
    for k in range(7): a = a0 + k * 6.28 / 7 + rand.normal() * .25; r = w * rand.uniform(.55, .72); L.append((V(np.cos(a) * r, rand.uniform(.24, .34), np.sin(a) * r), V(.30, .25, .30) * rand.uniform(.8, 1.2)))
    for k in range(5): a = a0 + .5 + k * 6.28 / 5 + rand.normal() * .3; r = w * rand.uniform(.22, .42); L.append((V(np.cos(a) * r, rand.uniform(.52, .70), np.sin(a) * r), V(.29, .22, .29) * rand.uniform(.8, 1.2)))
    T = []
    for k in range(7): a = a0 + k * .9 + rand.normal() * .1; r = rand.uniform(.16, .34); T.append(line(rand, [(np.cos(a) * .03, 0, np.sin(a) * .03), (np.cos(a) * r * .5, .16, np.sin(a) * r * .5), (np.cos(a) * r, .36, np.sin(a) * r)], .05, 9))
    return L, T


def spruce(rand):
    """A narrow spire to the ground: tier on tier of boughs, drooping, turned up at the tip, longest at the foot."""
    L, T = [], []; lean = V(rand.normal() * .008, 0, rand.normal() * .008); T.append(line(rand, [(0, 0, 0), lean * .5 + V(0, .5, 0), lean + V(0, .985, 0)], .004, 40)); a = rand.uniform(0, 6.28); n = 17
    for k in range(n):
        t = k / (n - 1); y = .075 + .87 * t ** .93; R = (.196 * (1 - t) ** .86 + .012) * (.88 if k == 0 else 1); m = 7 if t < .35 else 6 if t < .65 else 5 if t < .85 else 4; a += 2.4
        for j in range(m):
            b = a + j * 6.28 / m + rand.normal() * .16; r = R * rand.uniform(.72, 1.14); yy = y + rand.normal() * .010; d = V(np.cos(b), 0, np.sin(b)); dip = r * (.42 - .75 * t ** 1.5) * rand.uniform(.7, 1.25); s = V(0, yy, 0) + lean * yy
            q = lambda f, up: s + d * r * f + V(0, up, 0); T.append(line(rand, [s, q(.35, -dip * .30), q(.7, -dip * .95), q(1., -dip * .85)], .004, 9))
            for f, up in ((.52, -.62), (.84, -.95)): w = max(.016, r * .24); L.append((q(f, dip * up - .006), V(w, max(.010, r * .085), w)))
    return L, T


def umbrella(rand):
    """A bare trunk for half its height, six or seven ribs, and one wide shallow dome of needles, level underneath."""
    a0 = rand.uniform(0, 6.28); lean = V(np.cos(a0), 0, np.sin(a0)) * rand.uniform(.01, .035); fork = lean + V(0, .53, 0); T = [line(rand, [(0, 0, 0), lean * .4 + V(0, .28, 0), fork], .010, 18)]; L = []; R = .43
    dome = lambda x, z: .775 + .165 * (1 - min(1, (x * x + z * z) / (R * R))) ** .8
    n = 7
    for k in range(n):
        a = a0 + k * 6.28 / n + rand.normal() * .14; d = V(np.cos(a), 0, np.sin(a)); r = R * rand.uniform(.60, .76) if k else .05; e = lean + d * r; e[1] = dome(e[0] - lean[0], e[2] - lean[2]) - .06
        T.append(line(rand, [fork * V(1, .985, 1), fork + (e - fork) * V(.42, .36, .42), fork + (e - fork) * V(.78, .74, .78), e], .018, 12))
    for ring, m in ((.0, 1), (.36, 6), (.68, 11), (.93, 15)):
        for j in range(m):
            a = a0 + ring * 5 + j * 6.28 / m + rand.normal() * .12; x, z = np.cos(a) * R * ring * rand.uniform(.92, 1.06), np.sin(a) * R * ring * rand.uniform(.92, 1.06); w = rand.uniform(.078, .108); L.append((V(x, dome(x, z) - .012 + rand.normal() * .010, z) + lean, V(w, .046, w)))
    return L, T


def spindle(rand):
    """A flame of upright sprays, seven times as tall as wide, fullest a third of the way up; a short bare foot."""
    L = []; bend = V(rand.normal(), 0, rand.normal()) * .010; T = [line(rand, [(0, 0, 0), (0, .5, 0), bend + V(0, .97, 0)], .003, 30)]; a = rand.uniform(0, 6.28); wide = lambda y: .076 * min(1, ((y - .03) / .16)) ** .6 * (1 - max(0, (y - .34) / .68) ** 1.7)
    for k in range(76):
        t = k / 75; y = .085 + .87 * t; a += 2.4; w = max(.012, wide(y)); r = w * .40; L.append((V(np.cos(a) * r, y, np.sin(a) * r) + bend * y ** 3, V(w * .70, .050, w * .70) * rand.uniform(.92, 1.10)))
    return L, T


def wands(rand):
    """Upright wands fanned from one twisted root, as wide as it is tall and a little over."""
    L, T = [], []; a = rand.uniform(0, 6.28)
    for k in range(40):
        a += 2.4 + rand.normal() * .2; lean = (k / 39) ** .62; d = V(np.cos(a), 0, np.sin(a)); r = .58 * lean * rand.uniform(.86, 1.1); top = (1.0 - .62 * lean ** 2.4) * rand.uniform(.80, 1.0)
        T.append(line(rand, [d * .02, d * r * .42 + V(0, top * .26, 0), d * r * .80 + V(0, top * .64, 0), d * r + V(0, top, 0)], .02, 12))
        for f in (.42, .66, .90): L.append((V(*(d * r * (.30 + .72 * f))) + V(0, top * f, 0), V(.085, .10, .085)))
    return L, T


def vase(rand):
    """Many slender stems rising from one root and arching out, leafy from a third of the way up."""
    L, T = [], []; a = rand.uniform(0, 6.28)
    for k in range(12):
        a += 2.4 + rand.normal() * .15; lean = ((k + .4) / 12) ** .6; d = V(np.cos(a), 0, np.sin(a)); r = .47 * lean * rand.uniform(.9, 1.08); top = (.93 - .24 * lean ** 2.5) * rand.uniform(.9, 1.03)
        P = [d * .03, d * r * .34 + V(0, top * .36, 0), d * r * .70 + V(0, top * .74, 0), d * r + V(0, top, 0)]; T.append(line(rand, P, .018, 14))
        for f, w in ((.52, .11), (.72, .135), (.90, .13)):
            c = V(*[np.interp(f, (0, .36, .74, 1), [q[i] for q in P]) for i in range(3)]); b = a + rand.uniform(-1.2, 1.2); L.append((c + V(np.cos(b), 0, np.sin(b)) * .045, V(w, w * .8, w) * rand.uniform(.88, 1.12)))
    return L, T


def thorn(rand):
    """A hawthorn: a short crooked trunk or two, boughs that fork low and spread, and one close round head of leaf, wider than it is tall, down to knee height."""
    a0 = rand.uniform(0, 6.28); fork = V(rand.normal() * .02, .12, rand.normal() * .02); T = [line(rand, [(0, -.03, 0), fork * V(.3, .5, .3), fork], .008)]; L = []; n = 7
    for k in range(n): a = a0 + k * 6.28 / (n - 1) + rand.normal() * .2; d = V(np.cos(a), 0, np.sin(a)); out = rand.uniform(.26, .36) if k < n - 1 else .04; up = rand.uniform(.50, .68) if k < n - 1 else .84; s = fork * V(1, rand.uniform(.75, 1), 1); e = V(0, up, 0) + d * out; q = lambda f, g: s + (e - s) * V(f, g, f); T.append(line(rand, [s, q(.40, .30), q(.72, .62), e], .05, 14))
    a = a0; wide = lambda t: .47 * np.sin(np.pi * np.clip(.24 + .72 * t, 0, 1)) ** .62
    for k in range(48): t = (k + .5) / 48; a += 2.4 + rand.normal() * .2; y = .22 + .67 * t; r = wide(t) * (rand.uniform(.80, 1.04) if k % 4 else rand.uniform(.25, .5)); w = rand.uniform(.095, .135); L.append((V(np.cos(a) * r, y, np.sin(a) * r), V(w, w * .80, w)))
    return L, T


def beech(rand):
    """An egg on a bare trunk, widest a third of the way up it: steep leaders inside, and level shelves of leaf outside with shade between."""
    a0 = rand.uniform(0, 6.28); fork = V(rand.normal() * .012, .33, rand.normal() * .012); T = [line(rand, [(0, 0, 0), fork * V(.5, .5, .5), fork], .006), np.r_[[fork * V(1, .97, 1)], line(rand, [fork, fork * V(1, 0, 1) + V(0, .64, 0), V(0, .93, 0)], .02, 12)[1:]]]; L = []
    for k in range(5): a = a0 + k * 6.28 / 5 + rand.normal() * .15; d = V(np.cos(a), 0, np.sin(a)); y0 = .27 + .05 * (k % 3); up = rand.uniform(.70, .84); p = V(0, y0, 0) + fork * V(y0 / .33, 0, y0 / .33); T.append(line(rand, [p, p + d * .055 + V(0, .13, 0), p + d * .11 + V(0, .27, 0), p + d * .16 + V(0, up - y0, 0)], .018, 14))
    egg = lambda t: .295 * np.sin(np.pi * min(1, .20 + t * .80) ** 1.25) ** .85 + .012; a = a0
    for k in range(46): t = (k + .5) / 46; a += 2.4 + rand.normal() * .2; y = .30 + .665 * t; R = egg(t); r = R * (.80 if k % 4 else .42) * rand.uniform(.86, 1.10); w = (.105 - .035 * t) * rand.uniform(.85, 1.15); L.append((V(np.cos(a) * r, y, np.sin(a) * r), V(w, w * .42, w)))
    return L, T


def birch(rand):
    """One slender stem to the very top; boughs that climb, arch over, and let their ends fall in long curtains."""
    lean = V(rand.normal() * .02, 0, rand.normal() * .02); stem = line(rand, [(0, 0, 0), lean * .4 + V(0, .5, 0), lean + V(0, .975, 0)], .012, 36); T = [stem]; L = []; a = rand.uniform(0, 6.28); n = 24
    for k in range(n):
        t = k / (n - 1); a += 2.4 + rand.normal() * .25; y0 = .24 + .64 * t; p = np.array([np.interp(y0, stem[:, 1], stem[:, i]) for i in range(3)]); d = V(np.cos(a), 0, np.sin(a)); R = (.220 * np.sin(np.pi * (.30 + .66 * t)) ** .8 + .015) * rand.uniform(.78, 1.12); rise = R * (.75 + .55 * t); fall = min(R * rand.uniform(.75, 1.15), y0 + rise - .16)
        q = [p, p + d * R * .45 + V(0, rise * .72, 0), p + d * R * .82 + V(0, rise, 0), p + d * R * 1.02 + V(0, rise - fall * .35, 0)]; T.append(line(rand, q, .010, 12))
        for f, dy, h in ((.52, rise * .62, .050), (.80, rise * .72, .062), (1.02, rise - fall * .62, .075)): L.append((p + d * R * f + V(0, dy, 0), V(.036, h, .036) * rand.uniform(.85, 1.2)))
    L.append((stem[-1] - V(0, .03, 0), V(.035, .05, .035))); return L, T


def baobab(rand):
    """A bottle for more than half its height, then a few thick crooked limbs held up like roots, with leaf only at their ends."""
    top = V(rand.normal() * .015, .52, rand.normal() * .015); T = [line(rand, [(0, 0, 0), top * V(.5, .5, .5), top], .004, 20)]; L = []; a0 = rand.uniform(0, 6.28)
    for k in range(7):
        a = a0 + k * 6.28 / 7 + rand.normal() * .18; d = V(np.cos(a), 0, np.sin(a)); out = rand.uniform(.24, .37) if k % 3 else rand.uniform(.10, .17); up = rand.uniform(.70, .84) if k % 3 else rand.uniform(.88, .955); s = top * V(1, .94, 1) + d * .02; e = V(0, up, 0) + d * out + top * V(1, 0, 1)
        T.append(line(rand, [s, s + (e - s) * V(.45, .22, .45), s + (e - s) * V(.72, .58, .72), e], .05, 14)); L.append((e, V(.065, .040, .065)))
        for j in range(4): b = a + (j - 1.5) * .9 + rand.normal() * .2; m = s + (e - s) * (.70 + .09 * j); L.append((m + V(np.cos(b), 0, np.sin(b)) * rand.uniform(.08, .16) + V(0, rand.uniform(-.01, .07), 0), V(.062, .036, .062) * rand.uniform(.85, 1.25)))
    return L, T


def flat_top(rand):
    """An umbrella thorn: a short trunk, a V of slender limbs, and two or three thin level plates of leaf with sky between."""
    a0 = rand.uniform(0, 6.28); lean = V(np.cos(a0), 0, np.sin(a0)) * .015; fork = lean + V(0, .17, 0); T = [line(rand, [(0, 0, 0), lean * .4 + V(0, .09, 0), fork], .006)]; L = []; b = rand.uniform(0, 6.28); off = V(np.cos(b), 0, np.sin(b))
    pads = [(off * .03, .945, .49), (-off * .10, .800, .40)] + ([(V(off[2], 0, -off[0]) * .30, .86, .22)] if rand.random() < .7 else [])
    for c, y, R in pads:
        for ring, m in ((0, 1), (.36, 5), (.68, 10), (.95, 15)):
            for j in range(m): a = ring * 5 + j * 6.28 / m + rand.normal() * .15; q = R * ring * rand.uniform(.88, 1.08); w = rand.uniform(.075, .105); L.append((c + V(np.cos(a) * q, y - .040 * ring ** 2 + rand.normal() * .006, np.sin(a) * q), V(w, .021, w)))
    n = 6
    for k in range(n):
        a = a0 + k * 6.28 / n + rand.normal() * .30; d = V(np.cos(a), 0, np.sin(a)); c, y, R = pads[k % len(pads)]; e = c + d * R * (rand.uniform(.40, .62) if k % 3 else .16) + V(0, y - .03, 0); s = fork * V(1, .52 + .48 * (k + .5) / n, 1); T.append(line(rand, [s, s + (e - s) * V(.40, .42, .40), s + (e - s) * V(.72, .78, .72), e], .020, 14))
    return L, T, {0: (.027, .021)}


def willow(rand):
    """A short thick leaning trunk, a fan of long steep limbs, and plume over plume of leaf under one round, broken outline."""
    a0 = rand.uniform(0, 6.28); fork = V(np.cos(a0), 0, np.sin(a0)) * .055 + V(0, .215, 0); T = [line(rand, [(0, 0, 0), fork * V(.35, .5, .35), fork], .008)]; L = []; n = 7
    for k in range(n):
        a = a0 + k * 6.28 / (n - 1) + rand.normal() * .18; d = V(np.cos(a), 0, np.sin(a)); out = rand.uniform(.17, .27) if k < n - 1 else .03; up = rand.uniform(.66, .80) if k < n - 1 else .86; s = fork * V(1, rand.uniform(.88, 1.), 1); e = V(0, up, 0) + d * out + fork * V(.6, 0, .6); q = lambda f, g: s + (e - s) * V(f, g, f); T.append(line(rand, [s, q(.42, .30), q(.76, .66), e], .030, 18))
    a = a0; wide = lambda t: .44 * np.sin(np.pi * np.clip(.20 + .75 * t, 0, 1)) ** .75
    for k in range(66): t = ((k + .5) / 66); a += 2.4 + rand.normal() * .2; y = .27 + .68 * t; r = wide(t) * (rand.uniform(.86, 1.06) if k % 4 else rand.uniform(.35, .6)); w = rand.uniform(.052, .076) * (1.15 - .3 * t); L.append((V(np.cos(a) * r, y, np.sin(a) * r) + fork * V(.6, 0, .6), V(w, w * 1.05, w)))
    return L, T


def tiers(rand):
    """A kapok: a pale column for two thirds of its height, then storeys of level limbs, wide as a roof below and closing to a dome."""
    top = V(rand.normal() * .008, .955, rand.normal() * .008); T = [line(rand, [(0, 0, 0), top * V(.5, .33, .5), top * V(.8, .66, .8), top], .004, 40)]; L = []; a = rand.uniform(0, 6.28)
    for y, R, m in ((.655, .345, 6), (.745, .285, 5), (.83, .215, 5), (.90, .13, 4)):
        a += .5
        for j in range(m):
            b = a + j * 6.28 / m + rand.normal() * .16; d = V(np.cos(b), 0, np.sin(b)); r = R * rand.uniform(.84, 1.10); s = V(0, y + rand.normal() * .010, 0) + top * V(.8, 0, .8); e = s + d * r + V(0, .055 + rand.normal() * .012, 0); T.append(line(rand, [s, s + d * r * .35 + V(0, .012, 0), s + d * r * .7 + V(0, .036, 0), e], .012, 12))
            for f, u, w in ((1., 0, .070), (.76, 1, .066), (.76, -1, .066), (.50, .8, .055), (.98, .75, .058), (.98, -.75, .058)): z = b + u * .42 / max(f, .4); L.append((s + V(np.cos(z), 0, np.sin(z)) * r * f + V(0, .030 + .040 * f + rand.normal() * .008, 0), V(w, w * .50, w) * rand.uniform(.85, 1.15)))
    for j in range(3): z = a + j * 2.1; L.append((V(np.cos(z) * .05, .955, np.sin(z) * .05), V(.062, .035, .062)))
    return L, T


def column(rand):
    """A giant of the rainforest roof: a smooth column for more than half its height, then great limbs rising to one broad crown."""
    a0 = rand.uniform(0, 6.28); fork = V(rand.normal() * .008, .56, rand.normal() * .008); T = [line(rand, [(0, 0, 0), fork * .5, fork], .004, 24)]; L = []; n = 6
    for k in range(n):
        a = a0 + k * 6.28 / n + rand.normal() * .18; d = V(np.cos(a), 0, np.sin(a)); out = rand.uniform(.19, .27) if k else .03; up = rand.uniform(.80, .89) if k else .93; s = fork * V(1, rand.uniform(.95, 1.), 1); e = V(0, up, 0) + d * out; T.append(line(rand, [s, s + (e - s) * V(.45, .34, .45), s + (e - s) * V(.8, .72, .8), e], .022, 12))
        for f, h in ((.62, .42), (.95, .72), (1.0, 1.0)):
            for j in range(2): b = a + (j - .5) * 1.4 + rand.normal() * .3; L.append((s + (e - s) * V(f, h, f) + V(np.cos(b), 0, np.sin(b)) * rand.uniform(.04, .08) + V(0, .01, 0), V(.082, .050, .082) * rand.uniform(.85, 1.15)))
    return L, T


def grove(rand):
    """A banyan: a trunk of many stems grown together, a wide dome on spreading boughs, and pillars let down from the boughs to the ground."""
    a0 = rand.uniform(0, 6.28); T = [line(rand, [(0, 0, 0), (0, .20, 0), (0, .38, 0)], .006)]; thick = {}; L = []; m = 11
    for k in range(m):
        a = a0 + k * 6.28 / m + rand.normal() * .16; r = rand.uniform(.070, .105); tw = rand.uniform(-.5, .5); p = lambda f, g: V(np.cos(a + tw * g) * r * f, .40 * g, np.sin(a + tw * g) * r * f); thick[len(T)] = (rand.uniform(.016, .026), .012); T.append(line(rand, [p(1.05, 0), p(.78, .3), p(.62, .65), p(.45, 1)], .006, 12))
    n = 9; reach = []
    for k in range(n):
        a = a0 + k * 6.28 / n + rand.normal() * .14; d = V(np.cos(a), 0, np.sin(a)); out = rand.uniform(.30, .39) if k % 3 else rand.uniform(.12, .20); up = rand.uniform(.52, .64) if k % 3 else rand.uniform(.78, .86); s = V(0, rand.uniform(.31, .37), 0) + d * .01; e = V(0, up, 0) + d * out
        P = [s, s + (e - s) * V(.40, .42, .40), s + (e - s) * V(.75, .80, .75), e]; T.append(line(rand, P, .018, 14)); reach += [(P, a)] * (k % 3 > 0)
    dome = lambda q: .50 + .47 * (1 - q * q) ** .5; a = a0
    for k in range(50): q = ((k + .5) / 50) ** .55 * .97; a += 2.4 + rand.normal() * .15; w = rand.uniform(.080, .110); L.append((V(np.cos(a) * q * .47, dome(q) - w * .6 - .05 * (k % 3 == 0), np.sin(a) * q * .47), V(w, w * .72, w)))
    for k in range(15): a += 2.4; q = rand.uniform(.80, 1.0); w = rand.uniform(.075, .10); L.append((V(np.cos(a) * q * .46, rand.uniform(.46, .54), np.sin(a) * q * .46), V(w, w * .62, w)))
    for P, a in reach:
        for f in (.62, .97)[:1 + (rand.random() < .75)]:
            c = P[1] + (P[3] - P[1]) * (f - .4) / .6; b = a + rand.normal() * .05; g = V(c[0], 0, c[2]) + V(np.cos(b), 0, np.sin(b)) * rand.uniform(-.02, .03); h = rand.uniform(.0062, .0098) if rand.random() < .7 else .0125; thick[len(T)] = (h * 1.25, h * .7); T.append(line(rand, [g, g * .6 + c * V(.4, .33, .4) + V(rand.normal(), 0, rand.normal()) * .009, g * .3 + c * V(.7, .7, .7), c + V(0, .08, 0)], .006, 14))
    return L, T, thick


def thicket(rand):
    """A wattle: three or four slender stems from one root, a loose egg of hanging leaf from a third of the way up."""
    a0 = rand.uniform(0, 6.28); T = []; L = []; n = 4
    for k in range(n):
        a = a0 + k * 6.28 / n + rand.normal() * .25; d = V(np.cos(a), 0, np.sin(a)); out = rand.uniform(.13, .22) if k else .04; up = rand.uniform(.76, .88) if k else .95; e = V(0, up, 0) + d * out; T.append(line(rand, [d * .014, d * (.014 + out * .20) + V(0, .20, 0), d * out * .62 + V(0, up * .60, 0), e], .022, 18))
    egg = lambda t: .30 * np.sin(np.pi * min(1, .24 + t * .76) ** 1.1) ** .8 + .02; a = a0
    for k in range(44): t = (k + .5) / 44; a += 2.4 + rand.normal() * .25; y = .33 + .62 * t; r = egg(t) * (.84 if k % 4 else .40) * rand.uniform(.82, 1.12); w = (.085 - .025 * t) * rand.uniform(.85, 1.2); L.append((V(np.cos(a) * r, y, np.sin(a) * r), V(w, w * .80, w)))
    return L, T


def wisps(rand):
    """A tamarisk: a few crooked stems from low down, leaning out, under a soft loose dome of thread-fine sprays."""
    a0 = rand.uniform(0, 6.28); fork = V(rand.normal() * .02, .09, rand.normal() * .02); T = [line(rand, [(0, 0, 0), fork * .5, fork], .004)]; L = []; n = 7
    for k in range(n): a = a0 + k * 6.28 / (n - 1) + rand.normal() * .25; d = V(np.cos(a), 0, np.sin(a)); out = rand.uniform(.24, .36) if k < n - 1 else .05; up = rand.uniform(.55, .74) if k < n - 1 else .80; s = fork * V(1, rand.uniform(.8, 1), 1); e = V(0, up, 0) + d * out; q = lambda f, g: s + (e - s) * V(f, g, f); T.append(line(rand, [s, q(.42, .26), q(.68, .62), e], .045, 16))
    a = a0; wide = lambda t: .46 * np.sin(np.pi * np.clip(.34 + .64 * t, 0, 1)) ** .7
    for k in range(58): t = (k + .5) / 58; a += 2.4 + rand.normal() * .25; y = .30 + .62 * t; r = wide(t) * (rand.uniform(.80, 1.08) if k % 4 else rand.uniform(.3, .6)); w = rand.uniform(.050, .074); L.append((V(np.cos(a) * r, y, np.sin(a) * r), V(w, w, w)))
    return L, T


def canes(rand):
    """A clump of bamboo: canes packed at the foot, straight for half their height, arching out to nodding tips, leafy above the middle."""
    T, L, thick = [], [], {}; a = rand.uniform(0, 6.28); n = 30
    for k in range(n):
        a += 2.4 + rand.normal() * .2; f = ((k + .3) / n) ** .55; d = V(np.cos(a), 0, np.sin(a)); top = (.98 - .20 * f ** 2) * rand.uniform(.90, 1.0); out = .47 * f * rand.uniform(.72, 1.10); r0 = .10 * f; nod = .10 * f
        P = [d * r0, d * (r0 + out * .10) + V(0, top * .40, 0), d * (r0 + out * .34) + V(0, top * .74, 0), d * (r0 + out * .70) + V(0, top * .97, 0), d * (r0 + out) + V(0, top - nod, 0)]; q = line(rand, P, .006, 20); w = rand.uniform(.0062, .0082); thick[k] = (w, .0018); T.append(q)
        for t in (.36, .47, .58, .69, .79, .89, 1.0): c = np.array([np.interp(t, np.linspace(0, 1, 20), q[:, i]) for i in range(3)]); b = a + rand.normal() * 1.3; g = .022 + .040 * (1 - abs(t - .7) * 1.6); L.append((c + V(np.cos(b) * g, -.012, np.sin(b) * g), V(.034, .034, .034) * rand.uniform(.8, 1.25)))
    return L, T, thick


def airy(shape, k):
    """The same plant with smaller lumps, so the sky shows between them."""
    def f(rand): L, *T = shape(rand); return ([(c, q * k) for c, q in L], *T)
    return f


PLANTS = {
    'norway-spruce': dict(form='cone', shape=spruce, sheet='spruce_bough', above='spruce_spray', bark='scales', trunk=.0165, flare=.35, goals=1150, kill=.018, wander=.35, droop=.05, step=.021, thin=.0060, warm=(-9, (1.10, .98, .92)), fine=.0027, mid_fine=.0042, bark_v=6,
                          leaf=dict(near=600, size=(.085, .125), out=.30, up=-.20, spin=1.1, along=1.3, lay=.12, by_height=.38), mid=dict(cards=170, size=1.6), twig=dict(near=240, size=(.06, .10)), crown=(V(0, .36, 0), V(.17, .62, .17))),
    'stone-pine': dict(form='umbrella', shape=umbrella, sheet='tuft_spray', bark='plates', trunk=.031, flare=.4, goals=640, kill=.034, wander=.35, droop=0., fine=.0042, mid_fine=.0075, clear=.60, warm=(.02, (1.22, .99, .80)),
                       leaf=dict(near=420, size=(.085, .120), out=.45, up=.95, spin=1.), mid=dict(cards=125, size=1.65), crown=(V(0, .80, 0), V(.46, .17, .46))),
    'italian-cypress': dict(form='column', shape=spindle, sheet='cypress_spray', bark='strips', trunk=.0145, flare=.5, goals=620, kill=.022, wander=.3, droop=-.35, step=.022, thin=.0075, fine=.0050, bark_v=7, clear=.075,
                            leaf=dict(near=340, size=(.075, .115), out=.14, up=1.25, spin=.8, along=.3, by_height=.35), mid=dict(cards=95, size=1.6), crown=(V(0, .45, 0), V(.082, .56, .082))),
    'rosemary': dict(form='shrub', shape=wands, sheet='rosemary_spray', bark='strips', trunk=.0095, flare=0, goals=420, kill=.07, wander=.3, droop=-.2, step=.05, fine=.0052, bloom=.26, over=.20,
                     leaf=dict(near=330, size=(.27, .39), out=.12, up=.22, spin=1.4, along=1.3), mid=dict(cards=95, size=1.45), crown=(V(0, .30, 0), V(.62, .74, .62))),
    'oleander': dict(form='shrub', shape=vase, sheet='oleander_spray', bark='smooth', trunk=.0115, flare=0, goals=480, kill=.06, wander=.35, droop=-.1, step=.045, fine=.0034, bloom=.24, over=.11,
                     leaf=dict(near=330, size=(.19, .27), out=.60, up=.62, spin=1.1), mid=dict(cards=95, size=1.6), twig=dict(near=130, size=(.15, .24)), crown=(V(0, .56, 0), V(.56, .48, .56))),
    'hawthorn': dict(form='shrub', shape=thorn, sheet='hawthorn_spray', bark='cracked', trunk=.030, flare=.35, goals=900, kill=.050, wander=.55, droop=-.02, step=.030, clear=.10, fine=.0033, mid_fine=.0070, bloom=.30, over=.09,
                     leaf=dict(near=520, size=(.155, .220), out=.75, up=.35, spin=1.2), mid=dict(cards=130, size=1.7), twig=dict(near=230, size=(.17, .26)), crown=(V(0, .52, 0), V(.56, .48, .56))),
    'english-oak': dict(form='spreading', shape=oak, sheet='oak_spray', bark='ridged', trunk=.046, flare=.55, goals=900, kill=.045, wander=.55, droop=-.05,
                        clear=.42, fine=.0032, leaf=dict(near=520, size=(.135, .185), out=.55, up=.25, spin=1.2), mid=dict(cards=130, size=1.75), twig=dict(near=170, size=(.13, .20)), crown=(V(0, .5, 0), V(.62, .5, .62))),
    'scots-pine': dict(form='pine', seed='scots-pine-next', shape=airy(pine, .84), sheet='needle_spray', bark='plates', trunk=.024, flare=.3, goals=620, kill=.035, wander=.35, droop=.0, stub=.0075, warm=(.5, (1.38, .98, .66)),
                       leaf=dict(near=380, size=(.082, .118), out=.8, up=.75, spin=.7), mid=dict(cards=110, size=1.65), crown=(V(0, .66, 0), V(.40, .36, .40))),
    'river-red-gum': dict(form='gum', seed='river-red-gum-next', mid_fine=.0095, shape=airy(gum, .84), sheet='gum_spray', bark='smooth', trunk=.034, flare=.3, goals=560, kill=.045, wander=.5, droop=.06,
                          clear=.40, leaf=dict(near=330, size=(.090, .138), out=.55, up=-.62, spin=1.8), mid=dict(cards=98, size=1.6), crown=(V(0, .58, 0), V(.5, .44, .5))),
    'lentisk': dict(form='shrub', shape=shrub, sheet='lentisk_spray', bark='cracked', trunk=.026, flare=0, goals=520, kill=.10, wander=.6, droop=0., step=.05,
                    leaf=dict(near=440, size=(.19, .29), out=.9, up=.4, spin=1.2), mid=dict(cards=110, size=1.75), crown=(V(0, .28, 0), V(.92, .72, .92))),
    'beech': dict(form='ovoid', shape=beech, sheet='beech_spray', bark='rings', trunk=.024, flare=.6, goals=900, kill=.034, wander=.35, droop=-.05, fine=.0030, mid_fine=.0065, clear=.27, bark_v=3.2,
                  leaf=dict(near=560, size=(.100, .145), out=.75, up=.10, spin=.7, lay=.30), mid=dict(cards=150, size=1.7), twig=dict(near=300, size=(.09, .15)), crown=(V(0, .56, 0), V(.33, .46, .33))),
    'silver-birch': dict(form='weeping', shape=birch, sheet='birch_spray', bark='birch', trunk=.0175, flare=.35, goals=620, kill=.030, wander=.3, droop=.30, step=.024, fine=.0030, mid_fine=.0042, clear=.13, bark_v=5, dark=(.0060, .40),
                         leaf=dict(near=370, size=(.090, .150), out=.16, up=-1.0, spin=1.5, along=.2), mid=dict(cards=125, size=1.6), twig=dict(near=200, size=(.09, .14), hang=1), crown=(V(0, .55, 0), V(.30, .50, .30))),
    'baobab': dict(form='bottle', shape=baobab, sheet='baobab_spray', bark='folds', trunk=.052, swell=((0, .118), (.10, .118), (.24, .128), (.38, .112), (.47, .094), (.53, .074)), sides=15, flare=.34, roots=7, goals=980, kill=.022, wander=.45, droop=-.1, fine=.0028, mid_fine=.0075, bark_v=2.2, clear=.45,
                   leaf=dict(near=260, size=(.070, .105), out=.7, up=.45, spin=1.), mid=dict(cards=95, size=1.55), twig=dict(near=230, size=(.05, .085)), crown=(V(0, .70, 0), V(.42, .30, .42))),
    'date-palm': dict(form='palm', sheet='palm_frond', bark='stubs', trunk=.0205, tall=.64, reach=.36, wide=.30, fronds=dict(near=50, mid=28), over=.02),
    'creeping-thistle': dict(form='tuft', sheet='thistle_card', grass=dict(near=4, mid=3), straw=0, lean=.5, wide=.80, foot=.72),
    'pampas-grass': dict(form='tuft', sheet='plume_card', grass=dict(near=5, mid=3), straw=.5, lean=.7, wide=1.02, foot=.60),
    'stinging-nettle': dict(form='tuft', sheet='nettle_card', grass=dict(near=5, mid=3), straw=0, lean=.7, wide=.80, foot=.62),
    'corn-poppy': dict(form='tuft', sheet='poppy_card', grass=dict(near=4, mid=3), straw=0, lean=.7, wide=.92, foot=.70),
    'paper-daisy': dict(form='tuft', sheet='daisy_card', grass=dict(near=4, mid=3), straw=0, lean=.6, wide=.90, foot=.66),
    'dandelion': dict(form='tuft', sheet='dandelion_card', grass=dict(near=4, mid=3), straw=0, lean=.8, wide=1.15, foot=.75),
    'fireweed': dict(form='tuft', sheet='spire_card', grass=dict(near=4, mid=3), straw=0, lean=.6, wide=.88, foot=.62),
    'dock': dict(form='tuft', sheet='dock_card', grass=dict(near=4, mid=3), straw=0, lean=.6, wide=.95, foot=.70),
    'camelthorn': dict(form='tuft', sheet='wiry_card', grass=dict(near=5, mid=3), straw=0, lean=.9, wide=1.25, foot=.80),
    'saw-palmetto': dict(form='palm', sheet='fan_frond', bark='stubs', trunk=.045, tall=.05, foot=(.2, .3), head=.2, reach=.86, wide=.80, fold=.12, arch=(1.50, 1.18, .40), fronds=dict(near=22, mid=14), bark_v=4, over=.02),
    'heliconia': dict(form='palm', sheet='paddle_frond', bark='hoops', trunk=.030, tall=.05, reach=.92, wide=.95, fold=.12, arch=(1.50, .52, .62), fronds=dict(near=15, mid=10), bark_v=6, over=.02, bloom=True),
    'giant-groundsel': dict(form='palm', sheet='strap_leaf', bark='shag', trunk=.050, tall=.62, bend=.03, foot=(.35, .16), head=.45, reach=.21, wide=.42, fold=.18, arch=(1.40, 1.75, .45), fronds=dict(near=26, mid=14), skirt=16, arms=4, bark_v=3, over=.02),
    'wild-oat': dict(form='tuft', sheet='grass_card', grass=dict(near=7, mid=3)),
    'umbrella-thorn': dict(form='flat top', shape=flat_top, sheet='acacia_spray', bark='cracked', trunk=.026, flare=.3, goals=1100, kill=.028, wander=.25, droop=0., step=.024, thin=.0060, fine=.0030, mid_fine=.0048, clear=.55, bark_v=5, dark=(.0060, .62),
                           leaf=dict(near=1050, size=(.105, .155), out=.62, up=.05, level=.55, spin=.9, lay=.7), mid=dict(cards=230, size=1.65), twig=dict(near=230, size=(.07, .12)), crown=(V(0, .72, 0), V(.62, .30, .62))),
    'white-willow': dict(form='weeping', shape=willow, sheet='willow_spray', bark='ridged', trunk=.041, flare=.45, goals=980, kill=.034, wander=.35, droop=.10, step=.026, fine=.0032, mid_fine=.0060, clear=.13, bark_v=4,
                         leaf=dict(near=430, size=(.105, .165), out=.46, up=-.46, spin=1.0, along=.25, drape=.1), mid=dict(cards=130, size=1.6), twig=dict(near=230, size=(.10, .16), hang=1), crown=(V(0, .55, 0), V(.42, .48, .42))),
    'tamarisk': dict(form='weeping', shape=wisps, sheet='wisp_spray', bark='cracked', trunk=.026, flare=.2, goals=820, kill=.036, wander=.45, droop=.05, step=.028, fine=.0036, mid_fine=.0062, clear=.16, bark_v=4, bloom=.34,
                     leaf=dict(near=380, size=(.125, .190), out=.50, up=-.24, spin=1.1, along=.5, drape=.3), mid=dict(cards=115, size=1.55), twig=dict(near=170, size=(.11, .17)), crown=(V(0, .52, 0), V(.46, .48, .46))),
    'kapok': dict(form='emergent', shape=tiers, sheet='hand_spray', bark='thorns', trunk=.036, sides=14, sides_at=.9, flare=.3, fins=(7, .35, .29), hold=.3, goals=820, kill=.030, wander=.40, droop=-.02, step=.024, fine=.0034, mid_fine=.0060, clear=.58, bark_v=6,
                  leaf=dict(near=440, size=(.075, .110), out=.70, up=.25, spin=1., lay=.12), mid=dict(cards=120, size=1.7), twig=dict(near=200, size=(.06, .10)), crown=(V(0, .76, 0), V(.38, .24, .38))),
    'kauri': dict(form='emergent', shape=column, sheet='oval_spray', bark='scales', trunk=.036, flare=.25, goals=700, kill=.032, wander=.42, droop=-.05, step=.024, fine=.0034, mid_fine=.0060, clear=.55, bark_v=5,
                  leaf=dict(near=400, size=(.070, .105), out=.65, up=.35, spin=1.1), mid=dict(cards=110, size=1.7), crown=(V(0, .76, 0), V(.32, .23, .32))),
    'banyan': dict(form='grove', shape=grove, sheet='oval_spray', bark='strips', trunk=.050, flare=.35, hold=.3, goals=880, kill=.044, wander=.45, droop=0., fine=.0042, mid_fine=.0060, clear=.37, bark_v=3,
                   leaf=dict(near=560, size=(.100, .145), out=.70, up=.30, spin=1.1), mid=dict(cards=140, size=1.75), crown=(V(0, .48, 0), V(.54, .52, .54))),
    'golden-wattle': dict(form='ovoid', shape=thicket, sheet='wattle_spray', bark='cracked', trunk=.0165, flare=.2, goals=680, kill=.038, wander=.42, droop=.05, step=.026, fine=.0036, mid_fine=.0055, clear=.24, bark_v=4, bloom=.52,
                          leaf=dict(near=430, size=(.115, .170), out=.62, up=-.28, spin=1.4), mid=dict(cards=125, size=1.6), crown=(V(0, .58, 0), V(.38, .42, .38))),
    'bamboo': dict(form='clump', shape=canes, sheet='bamboo_spray', bark='cane', trunk=.0075, sides=4, sides_at=.2, flare=0, goals=560, kill=.022, wander=.30, droop=.12, step=.030, thin=.0050, fine=.0030, mid_fine=.0046, clear=.24, bark_v=18,
                   leaf=dict(near=640, size=(.100, .145), out=.45, up=-.50, spin=1.0, along=.3, drape=.1), mid=dict(cards=130, size=1.7), crown=(V(0, .62, 0), V(.52, .44, .52))),
    'coconut-palm': dict(form='palm', sheet='palm_frond', bark='hoops', trunk=.0175, tall=.72, bend=.17, foot=(.95, .060), head=.25, reach=.42, wide=.33, fold=-.36, arch=(1.35, 1.70, 1.25), fronds=dict(near=28, mid=18), nuts=9, bark_v=7, over=.02),
    'tree-fern': dict(form='palm', sheet='fern_frond', bark='shag', trunk=.036, tall=.66, bend=.03, foot=(.30, .08), head=.10, reach=.58, wide=.36, fold=-.12, arch=(1.05, 1.02, 1.25), fronds=dict(near=22, mid=16), skirt=11, curls=0, bark_v=3, over=.02),
    'saguaro': dict(form='cactus', trunk=.062, arms=((4, 5), (2, 3), (0, 1))),
}
# a live plant's next version is a recipe of its own, `<id>-next`, until it is right; then it takes the live one's place
