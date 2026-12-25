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


PLANTS = {
    'english-oak': dict(form='spreading', shape=oak, sheet='oak_spray', bark='ridged', trunk=.046, flare=.55, goals=900, kill=.045, wander=.55, droop=-.05,
                        clear=.42, fine=.0032, leaf=dict(near=520, size=(.135, .185), out=.55, up=.25, spin=1.2), mid=dict(cards=130, size=1.75), twig=dict(near=170, size=(.13, .20)), crown=(V(0, .5, 0), V(.62, .5, .62))),
    'scots-pine': dict(form='pine', shape=pine, sheet='needle_spray', bark='plates', trunk=.024, flare=.3, goals=620, kill=.035, wander=.35, droop=.0, stub=.0075, warm=(.5, (1.38, .98, .66)),
                       leaf=dict(near=430, size=(.095, .135), out=.8, up=.75, spin=.7), mid=dict(cards=120, size=1.7), crown=(V(0, .66, 0), V(.40, .36, .40))),
    'river-red-gum': dict(form='gum', shape=gum, sheet='gum_spray', bark='smooth', trunk=.034, flare=.3, goals=560, kill=.045, wander=.5, droop=.06,
                          clear=.40, leaf=dict(near=360, size=(.10, .155), out=.55, up=-.62, spin=1.8), mid=dict(cards=105, size=1.6), crown=(V(0, .58, 0), V(.5, .44, .5))),
    'lentisk': dict(form='shrub', shape=shrub, sheet='lentisk_spray', bark='cracked', trunk=.026, flare=0, goals=520, kill=.10, wander=.6, droop=0., step=.05,
                    leaf=dict(near=440, size=(.19, .29), out=.9, up=.4, spin=1.2), mid=dict(cards=110, size=1.75), crown=(V(0, .28, 0), V(.92, .72, .92))),
    'wild-oat': dict(form='tuft', sheet='grass_card', grass=dict(near=7, mid=3)),
}
