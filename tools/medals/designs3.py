"""The last thirteen medals."""
from designs2 import *
from designs2 import F

def fish(S, lv):
    p = Pen(S, lv, 'clean-catch')
    p.waves(-9.4, 6.4, 3.6, .5, 1.2); p.waves(-13.4, 5.4, 3.2, 1.0, 3.5)
    # net hanging from a boathook on the right
    p.line([(5.0, 16.6), (17.4, 5.4)], .5, 1.1, .4)
    top = bez((6.8, 15.0), (10, 9.6), (16.4, 6.2), n=20); top = rs(top, 19); low = rs(bez((3.0, -7.4), (9, -10.6), (17.2, -6.4), n=20), 19)
    net = lambda u, t: (np.interp(u, np.arange(20), [q[0] for q in top]) * (1 - t) + np.interp(u, np.arange(20), [q[0] for q in low]) * t + .5 * sin(t * 5), np.interp(u, np.arange(20), [q[1] for q in top]) * (1 - t) + np.interp(u, np.arange(20), [q[1] for q in low]) * t - .9 * sin(pi * u / 19) * t)
    for k in range(-9, 20, 2):
        for sg in (1, -1):
            q = [net(u, t) for t in np.linspace(0, 1, 30) for u in [(k + 10 * t) if sg == 1 else 19 - (k + 10 * t)] if 0 <= u <= 19]
            if len(q) > 2: p.line(q, .2, .5, .2)
    p.line(low, .34, .7, .3)
    # the leaping fish: a bent body, scaled
    B = rs(bez((-11.4, 6.0), (-8.0, 11.0), (-1.4, 11.4), (4.2, 4.4), (4.8, -4.6), n=60), 60); W = np.interp(np.linspace(0, 1, len(B)), [0, .05, .14, .3, .5, .75, .92, 1], [.5, 1.5, 2.6, 3.5, 3.4, 2.0, 1.0, .9])
    T = np.gradient(np.array(B), axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1); C = np.array(B)
    at = lambda i, v: tuple(C[i] + N[i] * v * W[i])
    # tail and fins first
    q = C[-1]; p.shape([tuple(q + (-.7, 1)), tuple(q + (-4.4, -4.6)), tuple(q + (-1.0, -3.0)), tuple(q + (.6, -2.6)), tuple(q + (4.8, -4.2)), tuple(q + (.9, 1.2))], .9, .9, .8)
    for k in (-3.6, -2.2, -.6, 1.0, 2.6, 4.0): p.cut([tuple(q + (k * .15, .2)), tuple(q + (k * .9, -3.6 + .25 * abs(k - .3)))], .1, .25)
    fin = [at(16, .7), tuple(C[18] + N[18] * (W[18] + 2.8)), tuple(C[27] + N[27] * (W[27] + 2.2)), tuple(C[36] + N[36] * (W[36] + .7)), at(34, .6)]; p.shape(fin, .8, .8, .7)
    for i in range(18, 35, 3): p.cut([at(i, .9), tuple(C[i + 1] + N[i + 1] * (W[i + 1] + 2.4 - .1 * (i - 18)))], .1, .25)
    p.shape([at(31, -.6), tuple(C[36] - N[36] * (W[36] + 2.4)), tuple(C[39] - N[39] * (W[39] + 1.7)), at(41, -.6)], .8, .8, .6)
    p.shape([at(i, 1) for i in range(len(C))] + [at(i, -1) for i in range(len(C))[::-1]], .9, 2.5, 3.0)
    for i in range(14, len(C) - 4, 2):
        for k in range(-3, 4):
            v = (k + (.5 if (i // 2) % 2 else 0)) / 3.6
            if abs(v) < .9: x, y = at(i, v); a = math.degrees(math.atan2(-T[i][1], -T[i][0])); p.cut([(x + .62 * W[i] / 3 * cos(rad(a + b)) , y + .62 * W[i] / 3 * sin(rad(a + b))) for b in (-85, -45, 0, 45, 85)], .09, .24)
    p.cut(bez(at(10, .92), at(12, 0), at(9, -.95), n=10), .16, .5); x, y = at(5, .3); p.egg(x, y, .75, h=.5); p.cut(circle(x, y, .42, 20), .1, .25); p.cut([at(0, -.5), at(4, -.45)], .14, .45)
    x, y = at(14, -.25); p.shape(turn([(0, -.7), (3.6, -1.6), (3.2, .3), (0, .7)], x, y, math.degrees(math.atan2(T[14][1], T[14][0])) - 18), 2.7, .8, .5)
    for x, y, r in ((-2.4, -4.8, .7), (.4, -3.4, .5), (9.6, -2.9, .55), (-4.4, -2.4, .45), (11.0, -5.0, .7), (2.2, -6.2, .6), (-6.6, -5.0, .5)): p.egg(x, y, r * .8, r * 1.15, 0, .8, .2)
    return p.done()

def airsea(S, lv):
    p = Pen(S, lv, 'above-and-below')
    # cloud wisps, the airship
    for x, y, k in ((-12.6, 4.6, 1), (12.4, 14.0, .8), (13.4, 4.4, .7)):
        for a, b, r in ((-2.4, 0, 1.1), (-.8, .7, 1.6), (1.0, .4, 1.4), (2.5, -.1, 1.0)): p.egg(x + a * k, y + b * k, r * k * 1.2, r * k * .8, 0, .5, .1)
    p.shape([(-10.4, 9.4), (-15.2, 13.0), (-14.0, 9.4), (-15.2, 5.8)], .5, .8, .6); p.line([(-15.2, 9.4), (-9, 9.4)], .3, .8, .8)
    q = [(-12.2 + 24.4 * t, 9.4 + 4.5 * sin(pi * t ** .8) ** .72) for t in np.linspace(0, 1, 60)]; p.shape(q + [(x, 18.8 - y) for x, y in q[::-1]], .7, 2.6, 4.4)
    for k in (-.62, -.22, .22, .62): p.cut([(x, 9.4 + (y - 9.4) * k) for x, y in q[2:-2]], .11, .28)
    for x in (-7.2, -2.6, 2.2, 6.8): h = 4.5 * sin(pi * ((x + 12.2) / 24.4) ** .8) ** .72; p.line(bez((x, 9.4 + h), (x + .8, 9.4), (x, 9.4 - h), n=14), .16, .28)
    for x in (-3.4, 3.4): p.line([(x, 5.4), (x * .8, 3.0)], .16, .6, .5); p.line([(x * .35, 5.0), (x * .7, 3.0)], .16, .6, .5)
    p.shape([(-4.0, 3.2), (4.4, 3.2), (3.6, 1.0), (-3.2, 1.0)], .6, 1.3, .7)
    for x in (-2.4, -.6, 1.2, 2.8): p.cut(circle(x, 2.2, .34, 16), .14, .4)
    p.line([(-4.4, 2.2), (-5.6, 2.2)], .22, .8, .7); p.egg(-6.0, 3.3, .28, 1.2, 0, .7, .6); p.egg(-6.0, 1.1, .28, 1.2, 0, .7, .6)
    # sea line, then the deep
    p.waves(-1.4, 5.2, 2.2, .3, 1.0, fill=False); X, Y = p.X, p.Y; W = (Y < -2.0 + .25 * np.sin(X * 1.2)) & (p.r < 19.4); p.s.h = np.where(W, np.maximum(p.s.h, F + .35), p.s.h)
    for y in (-4.6, -6.6, -14.2): p.line([(x, y + .3 * sin(x * 1.1 + y)) for x in np.linspace(-17.4, 17.4, 60)], .13, .3)
    # the submarine
    p.shape([(-1.8, -6.4), (-1.3, -3.6), (2.2, -3.6), (2.7, -6.4)], .9, 1.6, .8); p.line([(.9, -3.6), (.9, -.2), (2.3, -.2)], .32, 1.0, .9)
    p.shape([(-9.4, -8.6), (-13.4, -5.4), (-12.4, -8.6), (-13.4, -11.8)], .8, .9, .6)
    q = [(-11.4 + 22 * t, -8.6 + 3.1 * sin(pi * t ** .85) ** .6) for t in np.linspace(0, 1, 60)]; p.shape(q + [(x, -17.2 - y) for x, y in q[::-1]], .9, 2.3, 3.0)
    for x in (-5.4, -1.8, 1.8, 5.4): p.line(circle(x, -8.4, .98, 30), .3, .5); p.cut(circle(x, -8.4, .3, 12), .34, .45)
    for x in (-7.6, -3.6, 0, 3.6, 7.6):
        for t in np.linspace(-.8, .8, 6): p.egg(x + .2 * (1 - t * t), -8.6 + 3.0 * t * sin(pi * ((x + 11.4) / 22) ** .85) ** .6, .15, h=.25)
    p.egg(9.6, -8.7, 1.0, .9, 0, .5); 
    for a in (12, 0, -12): p.line([(11.2, -8.7 + a * .02), (15.6, -8.7 + a * .16)], [.16, .4], .35, .5)
    for x, y, r in ((-14.4, -3.6, .5), (-13.0, -2.8, .4), (-15.4, -5.2, .6)): p.line(circle(x, y, r, 20), .14, .4)
    for x in (-8.6, -6.9, 7.8, 9.4): p.line([(x + .5 * sin(y * 1.6 + x), y) for y in np.linspace(-17.4, -12.9 + .5 * sin(x), 24)], [.42, .12], .6, .5)
    p.hill([(-20, -16.4), (-6, -15.9), (0, -16.8), (8, -15.8), (20, -16.6)], .5, .5, 1.0)
    return p.done()

def wheel(S, lv):
    p = Pen(S, lv, 'every-deck'); X, Y = p.X, p.Y
    # planks behind
    for x in np.arange(-16.5, 17, 3.3): p.cut([(x, -sqrt_(19.2 ** 2 - x * x)), (x, sqrt_(19.2 ** 2 - x * x))], .14, .3)
    n = 8
    for i in range(n):
        a = rad(22.5 + i * 360 / n); f = lambda l: (l * cos(a), l * sin(a))
        L = np.linspace(3, 17.6, 60); w = np.interp(L, [3, 4, 5, 6.4, 7.4, 8.4, 12.8, 13.3, 13.9, 15.8, 17.1, 17.6], [.7, .55, .85, .5, .95, .55, .6, .95, .5, .98, .85, .4]); p.line([f(l) for l in L], w, 1.5, .8)
    p.line(circle(0, 0, 10.9, 160), 1.75, 1.7, 1.0); 
    for r in (9.7, 12.1): p.line(circle(0, 0, r, 160), .24, .4)
    for i in range(n):
        a = rad(i * 360 / n); p.cut([(9.3 * cos(a), 9.3 * sin(a)), (12.6 * cos(a), 12.6 * sin(a))], .13, .4)
        for r in (10.2, 11.6): p.egg(r * cos(a + .1), r * sin(a + .1), .28, h=.3); p.egg(r * cos(a - .1), r * sin(a - .1), .28, h=.3)
    p.line(circle(0, 0, 2.7, 80), 1.0, 1.6, 1.2); p.egg(0, 0, 2.5, h=2.6, z=1.0); p.star(0, 0, 2.2, 8, 3.0, .7)
    p.rope(bez((-17.4, -5.6), (-13, -9.4), (-9, -14.6), (-3.8, -17.8), n=40), .85, 1.4, 2.0)
    p.rope(bez((-15.6, -7.0), (-17.6, -10.2), (-13.0, -12.6), (-12.2, -9.4), (-15.4, -8.4), n=40), .7, 1.4, 2.3)
    return p.done()

def loco(S, lv):
    p = Pen(S, lv, 'on-the-rails'); X, Y = p.X, p.Y
    for sg, k in ((1, 1), (-1, .8)):
        for i in range(9): t = i / 8; p.egg(3.6 + 11.8 * t ** 1.2 if sg == 1 else -4 - 10.6 * t, 14.4 + 1.6 * sin(t * 3) - (3.4 * t if sg == -1 else 1.4 * t), 1.5 + 1.7 * t * k, 1.3 + 1.2 * t * k, 0, .7, .15)
    # track
    for i in range(6): y = -12.6 - i * 1.25 - i * i * .05; w = 8.6 + i * 1.5; p.shape(box(-w, y - .42 - i * .05, w, y + .42), .3, .6, .3)
    for sg in (1, -1): p.line([(sg * 5.2, -11.6), (sg * 9.0, -19)], [.42, .7], .9, .8)
    # wheels, bed, cowcatcher
    for sg in (1, -1): p.shape(box(min(sg * 5.6, sg * 8.0), -12.4, max(sg * 5.6, sg * 8.0), -5.2), .5, 1.3, .8); p.shape(box(min(sg * 7.6, sg * 11.0), -8.8, max(sg * 7.6, sg * 11.0), -4.4), .7, 1.5, .8); p.egg(sg * 9.3, -6.6, 1.3, h=.5)
    p.shape([(-6.6, -7.2), (6.6, -7.2), (4.0, -13.4), (-4.0, -13.4)], 1.0, .7, .6)
    for x in np.linspace(-6.0, 6.0, 9): p.line([(x, -7.4), (x * .62, -13.6)], [.42, .36], .9, 1.4)
    p.line([(-4.4, -13.5), (4.4, -13.5)], .5, 1.1, 1.4)
    # cab behind, boiler face in front
    p.shape([(-9.4, -4.8), (9.4, -4.8), (9.0, 8.2), (0, 10.2), (-9.0, 8.2)], .4, .9, .8); p.line([(-10.4, 7.7), (-5, 9.5), (0, 10.4), (5, 9.5), (10.4, 7.7)], .55, 1.0, .6)
    for sg in (1, -1): p.shape(box(min(sg * 6.9, sg * 8.6), 1.6, max(sg * 6.9, sg * 8.6), 6.2), .4, .2, .3)
    p.shape(box(-11.4, -6.6, 11.4, -4.2), 1.3, 1.4, .6); 
    for x in (-9.8, -6.6, 6.6, 9.8): p.egg(x, -5.4, .42, h=.4)
    p.shape([(-1.7, 7.4), (1.7, 7.4), (2.2, 13.4), (-2.2, 13.4)], 1.0, 1.6, 1.4); p.shape(box(-3.0, 13.0, 3.0, 14.9), 1.1, 1.8, .9)
    p.egg(0, 1.6, 7.1, h=1.6, z=.9); p.shape(circle(0, 1.6, 7.0, 90), 1.4, 1.2, 1.0); p.line(circle(0, 1.6, 6.4, 120), .42, .7); p.shape(circle(0, 1.6, 5.2, 80), 2.6, .8, 1.6)
    for i in range(16): a = rad(i * 22.5 + 11); p.egg(5.8 * cos(a), 1.6 + 5.8 * sin(a), .3, h=.35)
    p.line([(-4.8, 1.6), (-1.4, 1.6)], .34, .6); p.egg(-4.8, 1.6, .7, h=.7); p.line(circle(0, 1.6, 1.0, 40), .28, .8); p.line([(0, .6), (0, 2.6)], .2, .7); p.line([(-1, 1.6), (1, 1.6)], .2, .7)
    p.shape(box(-1.8, 6.4, 1.8, 9.6), 2.4, 1.5, .9); p.line(circle(0, 8.0, 1.15, 40), .3, .6); p.egg(0, 8.0, .8, h=.6)
    for i in range(7): a = rad(180 + i * 30); 
    for sg in (1, -1): p.egg(sg * 7.6, -2.6, 1.15, h=1.4, z=1.0); p.line(circle(sg * 7.6, -2.6, 1.15, 40), .25, .6)
    return p.done()

def scope(S, lv):
    p = Pen(S, lv, 'stargazer')
    # a ring of stars, a moon
    for i in range(13):
        a = 195 - i * 17.5
        if i not in (3,): p.star(16.4 * cos(rad(a)), .6 + 16.0 * sin(rad(a)), [1.5, .9, 1.15][i % 3], [5, 4, 8][i % 3], .15, .7, 90, [.42, .28, .5][i % 3])
    p.s.h = np.maximum(p.s.h, 0); m = p.s.mask(circle(-7.4, 9.0, 3.6, 60)) & ~p.s.mask(circle(-5.8, 9.9, 3.1, 60)); d = edt(m) / S; p.s.h = np.where(m, F + .3 + 1.0 * np.sqrt(np.clip(1 - (1 - np.clip(d / 1.1, 0, 1)) ** 2, 0, 1)), p.s.h)
    st = [(-1.6, 12.4), (1.4, 10.4), (4.4, 11.8), (6.6, 9.4)]
    p.line(st, .11, .3); [p.egg(x, y, .5, h=.6) for x, y in st]
    p.hill([(-20, -12.4), (-10, -10.8), (0, -11.8), (10, -10.6), (20, -12.4)], .2, .6)
    # the tripod
    for x0, x1 in ((.2, .9), (-.6, -7.6), (1.0, 8.6)): p.line([(x0, -1.4), (x1, -16.0)], [.62, .5], 1.3, .7); p.egg(x1, -16.0, .8, .5, 0, 1.2, .8)
    p.line([(-3.9, -8.6), (4.8, -8.6)], .26, .7, .7); p.egg(0, -1.2, 1.7, h=2.2, z=.9)
    # the tube, three draws
    T = lambda q: turn(q, 0, -.2, 30)
    for a, b, w, z in ((-13.4, -8.8, 1.15, 1.0), (-9.4, -3.0, 1.65, 1.2), (-3.8, 11.0, 2.35, 1.4)):
        p.shape(T([(a, -w), (b, -w * 1.06), (b, w * 1.06), (a, w)]), z, 1.9, w)
        for u in (a + .35, b - .4): p.line(T([(u, -w * 1.08), (u, w * 1.08)]), .36, .55)
    p.shape(T([(10.4, -2.9), (12.6, -3.1), (12.6, 3.1), (10.4, 2.9)]), 1.6, 2.2, 2.6); p.shape(T(ell(-13.8, 0, .7, 1.6, 40)), 1.0, 1.7, .8)
    p.line(T([(-1.0, 3.6), (6.6, 3.8)]), .5, 1.1, 1.6); p.line(T([(0, 2), (0, 3.6)]), .24, .9, 1.5); p.line(T([(5.4, 2), (5.4, 3.7)]), .24, .9, 1.5)
    for u in np.arange(-1.4, 9.6, 1.5): p.star(*T([(u + .6, 0)])[0], .5, 4, 3.0, .45)
    # a small dog-eared book and a lantern at the foot
    p.shape(turn(box(-2.6, -1.1, 2.6, 1.1), 11.6, -12.4, 6), .8, .9, .5); p.shape(turn(box(-2.2, -.9, 2.2, .9), 11.2, -10.6, -5), .8, .9, .5); p.cut(turn([(-2, -.3), (2, -.3)], 11.2, -10.6, -5), .1, .3)
    return p.done()

def book(S, lv):
    p = Pen(S, lv, 'last-page'); X, Y = p.X, p.Y
    for i in range(22): a = rad(-24 + i * 228 / 21); p.line([(5.6 * cos(a), 6.6 + 5.8 * sin(a)), ((12.2 if i % 2 else 9.4) * cos(a), 6.6 + (11.6 if i % 2 else 9.2) * sin(a))], [.3, .06], .4, .1)
    p.shape(box(-17.6, -14.6, 17.6, -12.4), .5, 1.1, .5)
    for x in np.arange(-15, 16, 3.7): p.cut(bez((x, -13.1), (x + 1.6, -13.6), (x + 3, -13.3), n=6), .1, .25)
    # the open book
    p.shape([(-15.0, -11.6), (0, -12.4), (15.0, -11.6), (14.4, .6), (0, -.6), (-14.4, .6)], .8, .9, .6)
    for sg in (1, -1):
        for k in range(3): o = k * .38; p.shape([(sg * u, v) for u, v in bez((.1, -11.4 + o), (4, -9.8 + o), (9, -9.8 + o), (14.4 - o, -10.8 + o), n=16) + bez((13.7 - o, 1.1), (9, 2.4), (4, 2.3), (.1, .2), n=16)], 1.5 + k * .32, .5, .4)
        m = p.s.mask([(sg * .1, -12), (sg * 14, -12), (sg * 14, 3), (sg * .1, 3)]); u = np.abs(X); p.s.h += np.where((Y < 2.6) & (Y > -11.2) & (u < 13.4) & (u > .1), .75 * np.exp(-((u - 4.6) / 3.6) ** 2) * np.clip((13.4 - u) / 3, 0, 1) * (np.sign(X) == sg), 0)
        for j in range(8):
            y = -.7 - j * 1.12
            if sg == -1 and j < 4: a = 6.7
            else: a = 1.9
            b = 12.2 if not (sg == 1 and j == 7) else 6.0
            if sg == 1 and j >= 5: continue
            p.cut([(sg * u, y + 1.5 * sin(pi * min(1, u / 13.5)) ** .8 - .2) for u in np.linspace(a, b, 14)], .15, .3)
    p.shape([(-6.0, -2.5), (-2.0, -3.0), (-2.0, 1.0), (-6.0, 1.7)], 2.6, .4, .2); p.star(-4.0, -.6, 1.4, 5, 3.0, .5)
    p.star(6.6, -7.6, 1.2, 8, 2.6, .5); p.line(bez((2.2, -7.9), (3.6, -7.0), (5.0, -7.9), n=8), .18, .4); p.line(bez((8.2, -7.9), (9.6, -7.0), (11.0, -7.9), n=8), .18, .4)
    p.shape([(-.6, -.6), (.6, -.6), (.7, -15.6), (0, -14.8), (-.7, -15.6)], 2.4, .5, .3)
    # the lamp above, on a little shelf of its own light
    p.shape(bez((-5.4, 5.6), (-5.0, 3.4), (-1.8, 2.6), (1.8, 2.7), (4.0, 4.4), (7.6, 6.6), n=10) + bez((7.6, 6.6), (6.4, 7.2), (3.6, 6.3), (0, 6.2), (-3.6, 6.4), (-5.4, 5.6), n=10), 1.0, 1.7, 1.7)
    p.line(bez((-4.8, 5.8), (-8.4, 7.6), (-8.6, 3.6), (-4.6, 4.0), n=14), .42, 1.0, .9); p.egg(-.4, 6.5, 1.7, .55, 0, .9, 1.4); p.egg(-.4, 7.3, .45, h=.9, z=1.4); p.shape([(-2.4, 2.9), (2.2, 2.9), (3.0, 1.9), (-3.2, 1.9)], 2.3, 1.0, .5)
    p.flame(7.3, 6.6, 1.5, 5.0, .9)
    return p.done()

def scroll(S, lv):
    p = Pen(S, lv, 'promise-keeper')
    # the sword stands behind
    p.shape([(-1.35, 6.4), (1.35, 6.4), (1.2, -14.6), (0, -17.6), (-1.2, -14.6)], .5, 1.1, 1.2); p.cut([(0, 5.4), (0, -13.6)], .22, .4)
    p.line(bez((-6.2, 7.6), (-3, 6.6), (3, 6.6), (6.2, 7.6), n=14), [.95, .65, .65, .95], 1.7, .9); p.egg(-6.4, 7.7, 1.05, h=1.6, z=1.0); p.egg(6.4, 7.7, 1.05, h=1.6, z=1.0)
    p.rope([(0, 7.0), (0, 13.2)], .85, 1.7, .9, .7); p.egg(0, 14.6, 1.7, h=2.1, z=.9); p.star(0, 14.6, 1.0, 5, 2.8, .5)
    # laurel
    for sg in (1, -1):
        c = rs(bez((sg * 1.6, -16.2), (sg * 9.6, -15.4), (sg * 16.2, -8.4), (sg * 16.4, 1.6), (sg * 12.6, 10.6), n=40), 56); p.line(c, [.3, .14], .6, .2)
        for i in range(4, 56, 4):
            x, y = c[i]; q = math.degrees(math.atan2(c[i + 1][1] - y, c[i + 1][0] - x))
            for k in (1, -1): p.egg(x + 1.3 * cos(rad(q + 40 * k)), y + 1.3 * sin(rad(q + 40 * k)), 1.75, .66, q + 32 * k, .9, .2, .3)
    # the scroll across
    y0 = lambda x: -3.0 + .7 * sin(x * .28)
    xs = np.linspace(-10.6, 10.6, 50); p.shape([(x, y0(x) + 4.6) for x in xs] + [(x, y0(x) - 4.6) for x in xs[::-1]], 1.6, .8, .5); p.s.h += np.where(p.s.mask([(x, y0(x) + 4.4) for x in xs] + [(x, y0(x) - 4.4) for x in xs[::-1]]), .3 * np.sin(p.X * .5), 0)
    for sg in (1, -1):
        x = sg * 11.2; y = y0(x); p.shape(box(x - 1.35, y - 5.2, x + 1.35, y + 5.2), 1.6, 1.8, 1.35)
        for k in (1, -1): p.line(circle(x, y + k * 5.3, .75, 24), .3, .6, 2.4); p.line([(x, y + k * 5.4), (x, y + k * 6.9)], .5, 1.3, 1.6); p.egg(x, y + k * 7.1, .8, h=1.5, z=1.6)
    for j in range(5):
        for a, b in (((-8.8, 8.8),) if j < 3 else ((-8.8, -3.6), (3.8, 8.8 - 2.4 * (j == 4)))): p.cut([(x, y0(x) + 3.2 - j * 1.5) for x in np.linspace(a, b, 24)], .15, .3)
    # seal with ribbons
    for sg in (1, -1): p.shape([(sg * .2, -7), (sg * 2.6, -6.4), (sg * 4.4, -12.6), (sg * 3.0, -12.2), (sg * 2.0, -13.4)], 2.4, .7, .4)
    q = [((2.75 + .22 * sin(5 * a) + .14 * sin(8 * a + 1)) * cos(a), -6.8 + (2.75 + .22 * sin(5 * a) + .14 * sin(8 * a + 1)) * sin(a)) for a in np.linspace(0, 2 * pi, 80)]; p.shape(q, 2.8, 1.3, .8); p.line(circle(0, -6.8, 1.9, 50), .2, .3); p.star(0, -6.8, 1.5, 5, 4.0, .5)
    return p.done()

def wyvern(S, lv):
    p = Pen(S, lv, 'monster-slayer')
    p.hill([(-20, -12.2), (-10, -11.2), (-2, -12.6), (8, -11.4), (20, -12.6)], .1, .7)
    # wings, each three panels held by fingers
    def wing(root, wrist, tips, z):
        q = [root, wrist]; 
        pts = [wrist] + tips
        poly = [root] + bez(root, ((root[0] + wrist[0]) / 2 - (1 if wrist[0] < 0 else -1), (root[1] + wrist[1]) / 2 + 1.4), wrist, n=10)
        for a, b in zip(tips, tips[1:]): c = ((a[0] + b[0]) / 2 * .82 + root[0] * .18, (a[1] + b[1]) / 2 * .82 + root[1] * .18); poly += bez(a, c, b, n=10)
        p.shape(poly, z, .5, .5); m = p.s.mask(poly)
        for t in tips: p.line([wrist, ((wrist[0] + t[0]) / 2 * 1.02, (wrist[1] + t[1]) / 2 * 1.02), t], [.48, .32, .12], .8, z + .4)
        p.line(bez(root, ((root[0] + wrist[0]) / 2 - (1 if wrist[0] < 0 else -1), (root[1] + wrist[1]) / 2 + 1.4), wrist, n=10), [1.0, .6], 1.3, z + .4); p.line([wrist, (wrist[0] * 1.02, wrist[1] + 1.5)], [.4, .08], .8, z + .5)
    wing((-2.4, 1.6), (-8.6, 12.6), [(-15.9, 9.4), (-17.8, 2.6), (-15.2, -4.0), (-8.6, -3.6)], .4)
    wing((2.8, 1.8), (9.6, 12.2), [(15.6, 9.6), (17.6, 3.0), (15.2, -3.6), (8.4, -3.6)], .4)
    # tail round the ground
    c = bez((1.2, -7.6), (6.6, -13.2), (14.6, -13.6), (15.6, -8.4), (11.0, -7.4), n=40); p.line(c, [1.9, 1.5, 1.0, .6, .3], 1.7, .9); x, y = c[-1]; p.shape([(x + .8, y - .2), (x - .6, y + 1.7), (x - 3.0, y + .8), (x - .9, y - 1.2)], 1.0, .9, .6)
    # legs
    for sg in (1, -1):
        p.line(bez((sg * 1.8, -5.6), (sg * 5.4, -6.8), (sg * 3.7, -11.0), n=12), [1.9, 1.2, .7], 1.8, .9)
        for a in (-1.4, 0, 1.4): p.line(bez((sg * 3.7, -10.9), (sg * 3.7 + a * .7, -11.6), (sg * 3.7 + a * 1.3, -12.9), n=8), [.5, .12], 1.1, 1.0)
    # body and neck
    c = bez((.6, -8.0), (-1.2, -3.4), (1.4, 1.8), (3.4, 5.6), (1.6, 9.8), (-2.4, 10.4), n=50); c = rs(c, 50); w = [2.3, 3.4, 3.3, 2.5, 1.7, 1.35, 1.25]; p.line(c, w, 2.6, 1.0)
    for i in range(3, 46, 3): x, y = c[i]; a = math.atan2(c[i + 1][1] - y, c[i + 1][0] - x); k = float(np.interp(i / 49, np.linspace(0, 1, 7), w)); p.cut(bez((x + k * .75 * cos(a + pi / 2), y + k * .75 * sin(a + pi / 2)), (x - .5 * cos(a), y - .5 * sin(a)), (x + .1 * k * cos(a - pi / 2), y + .1 * k * sin(a - pi / 2)), n=8), .13, .35); p.line([(x + k * .95 * cos(a - pi / 2), y + k * .95 * sin(a - pi / 2)), (x + (k + 1.0) * cos(a - pi / 2) - .3 * cos(a), y + (k + 1.0) * sin(a - pi / 2) - .3 * sin(a))], [.45, .08], .8, 1.0)
    # head, jaws open to the left
    p.shape(bez((-.6, 12.0), (-3.4, 12.6), (-6.0, 11.4), (-8.4, 10.7), (-8.3, 9.7), (-5.0, 9.6), (-2.6, 9.0), n=10) + [(-1.0, 8.8)], 1.8, 1.7, 1.2); p.shape(bez((-1.4, 9.4), (-4.4, 8.2), (-7.4, 6.6), (-6.4, 6.4), (-2.6, 7.0), (-.6, 8.2), n=10), 1.6, 1.2, .6)
    p.egg(-4.0, 11.2, .5, h=.5); p.egg(-7.9, 10.6, .3, h=.4)
    for x, y in ((-7.6, 9.6), (-6.4, 9.5), (-5.2, 9.4)): p.line([(x, y), (x + .1, y - .9)], [.22, .05], .7, 1.8)
    for k in ((-.6, 11.8, 2.6, 14.6), (-1.6, 12.2, .8, 15.4)): p.line(bez(k[:2], (k[0] + 1.6, k[1] + .8), k[2:], n=8), [.5, .08], 1.0, 1.7)
    # the spear pinning it, from top right to bottom left
    p.line([(13.6, 15.4 - 2.2), (-8.2, -13.0)], .52, 1.3, 3.2); p.rope([(7.4, 5.9), (9.2, 8.05)], .75, .6, 4.0, .7)
    p.shape(turn([(-1.4, 0), (0, 1.3), (4.4, 0), (0, -1.3)], -8.4, -13.2, 230), 2.0, 1.1, .8)
    p.line(bez((8.0, 6.8), (11.0, 5.6), (12.0, 7.6), (14.4, 6.4), n=16), [.5, .3, .15], .7, 2.2)
    return p.done()

def helmet(S, lv):
    p = Pen(S, lv, 'grown-hero')
    # crossed spears behind
    for sg in (1, -1):
        p.line([(sg * 12.6, -13.2), (-sg * 11.6, 11.0)], .45, 1.0, .3); p.shape(turn([(-.2, .9), (4.6, 0), (-.2, -.9), (-.9, 0)], -sg * 11.4, 10.8, 133.7 if sg == 1 else 46.3), .4, 1.0, .7)
    # crest: a broad brush of hair
    A = rs(bez((9.6, -2.0), (10.6, 7.6), (4.6, 14.0), (-3.6, 13.6), (-6.2, 12.0), n=40), 40); Bb = rs(bez((14.6, -7.6), (17.0, 4.0), (12.6, 13.4), (3.4, 17.8), (-7.6, 15.6), n=40), 40)
    p.shape(list(A) + list(Bb)[::-1], .6, 1.5, 1.6)
    for i in range(1, 40): p.cut([A[i], ((A[i][0] + Bb[i][0]) / 2 + .2 * sin(i), (A[i][1] + Bb[i][1]) / 2), Bb[i]], .13, .55)
    p.line(A, .5, .9, 1.4)
    # the skull, cheek piece and nose guard, facing left
    p.shape(bez((-7.4, 3.0), (-7.8, 9.6), (-2.2, 13.8), (4.0, 12.6), (8.4, 8.4), (8.8, 1.6), (9.4, -3.2), (11.6, -7.0), n=14) + bez((11.6, -7.0), (8.0, -6.6), (5.8, -4.8), (4.2, -3.0), n=8) + bez((4.2, -3.0), (4.4, -7.4), (1.2, -11.6), (-3.8, -13.8), n=10) + bez((-3.8, -13.8), (-5.6, -9.0), (-3.6, -4.2), (-3.2, -1.2), n=10) + bez((-3.2, -1.2), (-1.4, -.2), (-.6, 1.4), (-2.2, 2.4), (-5.0, 1.8), n=10) + bez((-5.0, 1.8), (-5.8, -1.4), (-7.6, -4.6), (-9.0, -5.2), (-9.0, -1.0), (-7.4, 3.0), n=10), 1.1, 2.9, 4.6)
    p.line(bez((-7.6, 3.4), (-3.4, 4.6), (1.6, 4.0), (5.0, .4), (8.8, -.2), n=24), .42, .6); p.line(bez((-3.4, -1.2), (-3.8, -4.2), (-5.4, -9.0), (-3.9, -13.2), n=16), .3, .5)
    p.line(bez((-3.4, -13.4), (1.4, -11.2), (4.0, -7.2), (4.0, -3.2), n=16), .3, .5); p.line(bez((4.4, -3.4), (6.4, -5.2), (8.6, -6.2), (11.2, -6.6), n=10), .28, .5)
    # a running scroll and a star on the metal
    t = np.linspace(0, 2.4 * pi, 50); 
    for cx, cy, k in ((-2.6, 8.0, 1), (3.0, 8.0, -1)): p.line([(cx + k * (.28 * a) * cos(a), cy + (.28 * a) * sin(a)) for a in t], .2, .45)
    p.star(.2, -6.2, 1.5, 8, 2.7, .7); 
    for x, y in ((-5.2, 5.0), (-2.4, 5.5), (.4, 5.3), (3.0, 4.2), (5.4, 1.8), (7.6, 1.1)): p.egg(x, y, .32, h=.35)
    # olive below
    for sg in (1, -1):
        c = rs(ell(0, 0, 17.0, 17.0, 60, -90 + sg * 8, -90 + sg * 66), 24); p.line(c, [.32, .16], .6, .2)
        for i in range(3, 24, 4):
            x, y = c[i]; q = math.degrees(math.atan2(c[i + 1][1] - y, c[i + 1][0] - x))
            for k in (1, -1): p.egg(x + 1.2 * cos(rad(q + 34 * k)), y + 1.2 * sin(rad(q + 34 * k)), 1.7, .58, q + 26 * k, .85, .2, .25)
    return p.done()

def bull(S, lv):
    p = Pen(S, lv, 'bull-in-the-dark')
    # the maze shows behind him, shallow
    for r in (18.0, 15.2, 12.4):
        for i in range(4): a0 = i * 90 + 14 + r * 7; p.line(ell(0, 0, r, r, 30, a0, a0 + 66), .42, .5, .05, flat=True)
        for i in range(3): a = rad(40 + i * 120 + r * 20); p.line([(r * cos(a), r * sin(a)), ((r - 2.6) * cos(a), (r - 2.6) * sin(a))], .42, .5, .05, flat=True)
    # neck and mane
    p.shape(bez((-7.4, -2), (-10.4, -8), (-9.4, -14.6), (-4, -17.6), n=10) + bez((4, -17.6), (9.4, -14.6), (10.4, -8), (7.4, -2), n=10), .5, 1.6, 2.6)
    for row in range(5):
        for i in range(17):
            t = (i + .5 * (row % 2)) / 16; x = (-9.6 + 19.2 * t) * (1 - .10 * abs(row - 1.5)); y = -4.2 - row * 2.5 - 1.2 * sin(pi * t)
            if math.hypot(x, y) < 17.4: p.line(bez((x, y), (x + .5 * sin(i * 2 + row), y - 1.7), (x * 1.03 + .3 * sin(i * 3), y - 3.3 - .7 * (i % 2)), n=8), [.78, .62, .12], .9, 1.7 + .1 * (4 - row))
    # horns
    for sg in (1, -1): p.line(bez((sg * 3.6, 6.4), (sg * 10.4, 5.6), (sg * 13.8, 9.6), (sg * 11.6, 15.0), n=24), [1.9, 1.7, 1.2, .25], 2.0, 1.0); c = rs(bez((sg * 3.6, 6.4), (sg * 10.4, 5.6), (sg * 13.8, 9.6), (sg * 11.6, 15.0), n=24), 24); [p.cut([(c[i][0] - .9 * sg * .2, c[i][1] - 1.3), (c[i][0] + .2 * sg, c[i][1] + 1.2)], .11, .3) for i in range(6, 14, 2)]
    for sg in (1, -1): p.shape([(sg * u, v) for u, v in bez((4.8, 3.6), (9.4, 4.6), (12.0, 1.6), (12.4, -.2), n=10) + bez((12.4, -.2), (9.4, -.6), (6.4, .2), (4.8, 1.2), n=10)], 1.2, 1.2, 1.0); p.cut([(sg * 6.2, 2.2), (sg * 11.0, .9)], .35, .5)
    # the face
    q = bez((0, 8.8), (4.6, 8.4), (6.2, 4.4), (5.0, -.4), (3.4, -4.4), (3.8, -8.0), (2.6, -10.6), (0, -11.2), n=10); p.shape(q + [(-x, y) for x, y in q[::-1]], 1.3, 2.7, 3.6)
    for sg in (1, -1):
        p.line(bez((sg * 1.2, 1.8), (sg * 3.0, 3.6), (sg * 5.4, 3.4), n=10), [.6, .95, .6], .9); p.egg(sg * 3.3, 1.5, 1.05, .72, -sg * 18, .5); p.cut(ell(sg * 3.3, 1.5, 1.2, .85, 30), .12, .35); p.cut([(sg * 3.3, 1.5), (sg * 3.35, 1.45)], .28, .4)
        p.line(bez((sg * 4.4, -.2), (sg * 3.0, -3.0), (sg * 2.9, -5.4), n=8), [.7, .3], .5); p.egg(sg * 1.75, -7.2, 1.35, 1.05, sg * 20, .7); p.cut([(sg * 1.5, -7.4), (sg * 2.2, -7.0)], .4, .7)
    p.cut(bez((-2.4, -9.6), (-1, -9.0), (0, -9.4), (1, -9.0), (2.4, -9.6), n=12), .17, .5); p.line(ell(0, -8.2, 1.35, 2.2, 30, 200, 340), .34, 1.0, 3.6)
    # curls on the brow
    for x, y, k in ((0, 7.2, 1), (-1.9, 6.4, -1), (1.9, 6.4, 1), (-.95, 5.0, 1), (.95, 5.0, -1), (-3.4, 7.4, 1), (3.4, 7.4, -1), (0, 9.0, -1), (-1.9, 8.6, 1), (1.9, 8.6, -1)): p.egg(x, y, 1.15, h=.6); p.cut([(x + k * .13 * a * cos(a), y + .13 * a * sin(a)) for a in np.linspace(.6, 2.1 * pi, 24)], .12, .4)
    return p.done()

def animal_wool(p, x0, y0, a, b, ang, n=60, r=1.0, dep=.55, seed=1):
    g = np.random.default_rng(seed); pts = []
    for _ in range(6000):
        t, k = g.uniform(0, 2 * pi), math.sqrt(g.uniform(0, 1)); u, v = a * k * cos(t), b * k * sin(t)
        if all((u - q) ** 2 + (v - w) ** 2 > (r * 1.35) ** 2 for q, w in pts): pts.append((u, v))
        if len(pts) >= n: break
    for i, (u, v) in enumerate(pts):
        x, y = x0 + u * cos(rad(ang)) - v * sin(rad(ang)), y0 + u * sin(rad(ang)) + v * cos(rad(ang)); p.egg(x, y, r, h=dep); k = 1 if i % 2 else -1; o = g.uniform(0, 6); p.cut([(x + r * .13 * q * cos(k * q + o), y + r * .13 * q * sin(k * q + o)) for q in np.linspace(.6, 1.9 * pi, 20)], .10, .3)

def ram(S, lv):
    p = Pen(S, lv, 'nobody')
    # cave mouth
    c = ell(0, -4.4, 16.6, 21.0, 60, 0, 180); g = p.rng; rock = [(x + g.uniform(-.5, .5), min(y, 17.4) + g.uniform(-.5, .5)) for x, y in c]
    m = (p.r < 19.4) & ~p.s.mask(rock + [(-16.6, -20), (16.6, -20)]); d = edt(m) / S; p.s.h = np.where(m, F + .3 + 1.0 * np.clip(d / 1.2, 0, 1), p.s.h)
    p.hill([(-20, -11.4), (-10, -11.0), (0, -11.8), (10, -11.0), (20, -11.6)], .3, .7)
    for x in np.linspace(-15, 15, 14): h = 1.1 + .7 * ((x * 7) % 1); [p.line([(x, -11.6), (x + k, -11.6 + h)], [.24, .05], .5, .8) for k in (-.5, 0, .5)]
    for x, y in ((-3.4, 13.2), (4.4, 12.6), (.6, 14.6)): p.star(x, y, .9, 4, .1, .5, 90, .3)
    # far legs, then the man under, then the ram
    for x in (-5.0, 7.0): p.line([(x, -4), (x + .4, -7.6), (x, -11.2)], [1.2, .6, .6], .9, .5)
    # the man: lies along the belly, face up, arms up round the ram's sides
    p.line(bez((-6.4, -5.8), (-2, -7.6), (3.4, -7.4), n=14), [1.2, 1.55, 1.3], 1.6, 1.0)  # trunk
    p.line(bez((3.2, -7.2), (6.0, -8.8), (8.6, -4.6), n=12), [1.15, .9, .65], 1.5, 1.2); p.line([(8.6, -4.6), (9.6, -4.0)], [.65, .4], 1.3, 1.6)
    p.egg(-8.6, -6.6, 1.9, 1.6, 10, 2.1, 1.0); p.line(bez((-9.4, -5.3), (-9.6, -4.3), (-9.0, -5.0), n=6), .32, .8, 1.8); p.egg(-10.0, -5.6, .3, h=.4); p.line(bez((-10.4, -6.0), (-11.4, -6.6), (-10.6, -7.6), n=8), [.7, .5, .2], .8, 1.4)
    for a in range(5): p.cut(bez((-7.6 + a * .35, -5.0 - a * .1), (-7.2 + a * .3, -6.4), (-7.0 + a * .1, -7.6), n=6), .1, .3)
    for i in range(6): x = -4.2 + i * 1.3; p.cut(bez((x, -5.4), (x + .5, -6.8), (x - .1, -8.6), n=6), .12, .3)
    # ram
    p.egg(.6, .6, 9.6, 5.9, 4, 3.0, .9); animal_wool(p, 1.0, .9, 8.4, 5.0, 4, 60, 1.12, .6, 3)
    for x0, x in ((-5.6, -6.4), (6.6, 8.0)): p.line([(x0, -2.8), (x, -6.6), (x - .5, -11.0)], [1.7, .72, .62], 1.8, 1.9); p.egg(x - .6, -11.3, .95, .55, 0, 1.4, 1.6)
    p.line(bez((9.6, 2.6), (11.6, 1.4), (11.2, -1.6), n=8), [1.0, .4], 1.2, 1.0)
    p.line(bez((-6.8, 3.2), (-9.4, 5.4), (-10.4, 6.6), n=8), [3.2, 2.4], 2.6, 1.0); animal_wool(p, -8.0, 3.6, 2.2, 2.6, 30, 9, 1.0, .5, 5)
    p.shape(bez((-9.0, 8.8), (-11.4, 8.6), (-13.6, 5.4), (-14.8, 3.6), (-13.6, 2.4), (-11.0, 3.4), (-8.4, 5.4), n=10), 1.8, 2.0, 1.8); p.egg(-11.3, 6.6, .42, h=.45); p.cut([(-14.5, 3.4), (-13.0, 3.4)], .13, .4); p.egg(-14.1, 4.0, .28, h=.3)
    c = [(-8.6 + (.45 + .40 * a) * cos(-a + 2.2), 6.2 + (.45 + .40 * a) * sin(-a + 2.2)) for a in np.linspace(.2, 2.7 * pi, 70)]; p.line(c, [.3, .8, 1.3][::1], 1.8, 2.6)
    for i in range(18, 70, 3): x, y = c[i]; a = math.atan2(y - 6.2, x + 8.6); l = .35 + .9 * i / 70; p.cut([(x - l * cos(a), y - l * sin(a)), (x + l * cos(a), y + l * sin(a))], .1, .35)
    # his arm comes up over the wool, holding on
    p.line(bez((-5.0, -5.2), (-3.6, -2.6), (-1.6, -.4), n=12), [1.0, .8, .55], 1.3, 3.6)
    for k in (-.5, 0, .5): p.line([(-1.7 + k * .7, -.5 - k * .3), (-1.0 + k, .7 - k * .3)], [.34, .2], .7, 4.2)
    return p.done()

def goat(S, lv):
    p = Pen(S, lv, 'sleeping-goat')
    # moon and planks: she sleeps on deck
    m = p.s.mask(circle(9.8, 10.4, 3.9, 60)) & ~p.s.mask(circle(11.6, 11.3, 3.4, 60)); d = edt(m) / S; p.s.h = np.where(m, F + .25 + .9 * np.sqrt(np.clip(1 - (1 - np.clip(d / 1.1, 0, 1)) ** 2, 0, 1)), p.s.h)
    for x, y, r in ((-12.6, 9.4, 1.2), (3.2, 14.6, 1.0), (14.6, 4.6, .8), (-4.2, 15.4, .8)): p.star(x, y, r, 4, .1, .5, 90, .3)
    p.shape([(-19.2, -9.8), (19.2, -9.8), (19, -20), (-19, -20)], .3, .5, .5)
    for y in (-12.2, -14.6, -17.0): p.cut([(-17, y), (17, y)], .13, .35)
    for x, y in ((-9, -11), (6, -13.4), (-3, -15.8), (12, -11)): p.cut([(x, y + 1.1), (x, y - 1.1)], .12, .35)
    # coil of rope: three rounds, seen from a little above
    for k, (y, a, b) in enumerate(((-9.6, 13.4, 3.9), (-7.4, 12.9, 3.8), (-5.2, 12.3, 3.7))): p.rope(ell(0, y, a, b, 120), 1.35, 1.7, .9 + .35 * k, 1.25)
    p.shape(ell(0, -5.0, 11.2, 3.0, 60), .9, .3, 1); p.rope(bez((12.4, -9.8), (15.4, -12.4), (13.0, -14.6), (8.4, -14.0), (4.6, -15.4), n=40), .95, 1.4, .8, 1.1)
    # the goat curled: rump right, chest left, head laid on the near side
    p.egg(1.6, -.6, 10.0, 5.8, 3, 3.2, 1.3); p.egg(7.6, -.8, 4.6, 4.9, 0, .9)
    for i in range(46):
        x, y = p.rng.uniform(-6, 10.4), p.rng.uniform(-3.4, 3.9)
        if ((x - 1.6) / 9) ** 2 + ((y + .4) / 4.9) ** 2 < 1: p.cut(bez((x, y), (x + .9, y - .5), (x + 1.6, y - 1.5), n=6), .12, .3)
    p.line(bez((10.8, 1.2), (12.8, 2.6), (12.6, 4.6), n=8), [.9, .2], 1.2, 1.4)
    p.line(bez((9.4, -4.2), (4.6, -5.8), (.6, -5.0), n=12), [1.3, .95, .75], 1.5, 2.6); p.egg(.2, -5.0, .95, .75, 0, 1.4, 2.6)
    p.line(bez((-6.2, 1.8), (-8.2, 1.2), (-8.0, -1.4), n=8), [3.6, 3.0, 2.2], 2.7, 1.3)
    p.shape(bez((-10.6, 1.2), (-8.0, 2.2), (-5.0, .8), (-2.4, -2.4), (-1.0, -4.0), (-2.0, -5.4), (-4.6, -5.2), (-8.4, -3.8), (-10.8, -1.4), (-10.6, 1.2), n=10), 2.8, 2.0, 2.0)
    p.line(bez((-7.9, -.2), (-6.9, -.9), (-5.7, -.7), n=10), .24, .45); p.line([(-7.6, -.5), (-7.9, -1.0)], .13, .4); p.line([(-6.9, -.8), (-7.0, -1.4)], .13, .4); p.cut([(-1.8, -3.8), (-1.5, -4.3)], .2, .4); p.cut(bez((-1.6, -4.8), (-2.8, -4.6), (-3.8, -4.7), n=8), .13, .35)
    p.shape(bez((-9.4, .8), (-11.6, 1.4), (-14.0, -.4), (-14.4, -1.8), (-11.8, -1.6), (-9.6, -.6), n=8), 2.6, 1.1, .8); p.line([(-4.0, -5.2), (-5.0, -6.8), (-5.2, -8.2)], [.85, .5, .1], 1.1, 2.6)
    for a, b in (((-9.0, 1.6), 0), ((-7.6, 1.9), 1.3)): c = bez(a, (-10.4 + b, 6.4), (-6.4 + b, 9.4), (-1.6 + b, 8.6), n=30); c = rs(c, 30); p.line(c, [1.05, .85, .55, .15], 1.8, 2.2); [p.cut([(c[i][0] - .6, c[i][1] + .3), (c[i][0] + .6, c[i][1] - .3)], .1, .3) for i in range(4, 20, 3)]
    for x, y, k in ((-1.8, 11.6, .8), (.6, 13.0, 1.0)): pass
    return p.done()

def beacon(S, lv):
    p = Pen(S, lv, 'beacon'); X, Y = p.X, p.Y
    for i in range(20): a = rad(-18 + i * 216 / 19); p.line([(8.6 * cos(a), 6.6 + 8.2 * sin(a)), ((16.6 if i % 2 else 12.6) * cos(a), 6.6 + (11.4 if i % 2 else 10.2) * sin(a))], [.42, .06], .4, .05)
    p.hill([(-20, -9.8), (-13, -7.2), (-7, -10.4), (0, -11), (7, -9.6), (14, -11.4), (20, -9.0)], .1, .6)
    # far beacons answering
    for x, y in ((-13.4, -7.6), (13.4, -11.0)): p.shape(box(x - .7, y - .2, x + .7, y + 2.4), .4, .8, .4); p.flame(x, y + 2.5, .8, 2.2, .3)
    # tower
    p.shape([(-6.4, -19), (6.4, -19), (5.0, -2.2), (-5.0, -2.2)], .8, 2.2, 4.6); w = lambda y: 5.0 + (-2.2 - y) / 16.8 * 1.4
    y = -17.4; row = 0
    while y < -2.6:
        k = w(y); p.cut([(-k, y), (k, y)], .13, .32)
        for i in range(-4, 5):
            t = (i + (.5 if row % 2 else 0)) / 3.6
            if abs(t) < .95: p.cut([(k * sin(t * 1.5), y), (w(y + 1.7) * sin(t * 1.5), y + 1.7)], .11, .3)
        y += 1.7; row += 1
    p.shape(ell(0, -8.4, .95, 1.1, 30, 0, 180) + [(-.95, -11.4), (.95, -11.4)], 1.0, .2, .3); p.line(ell(0, -8.4, 1.35, 1.5, 30, 0, 180), .34, .5)
    p.shape(box(-6.8, -2.6, 6.8, -.6), 1.2, 2.2, 2.0)
    for x in (-5.8, -2.9, 0, 2.9, 5.8): p.shape(box(x - .95, -.9, x + .95, 1.5), 1.3, 1.9, .5)
    # fire basket and the fire
    p.shape([(-3.0, 1.6), (3.0, 1.6), (4.6, 5.0), (-4.6, 5.0)], 1.2, .9, .9)
    for x in np.linspace(-3.4, 3.4, 6): p.line([(x * .8, 1.3), (x * 1.3, 5.0)], .3, .8, 2.0)
    for y, k in ((1.6, 3.2), (3.4, 4.0), (5.0, 4.8)): p.line([(-k, y), (k, y)], .36, .9, 2.1)
    p.flame(-2.6, 5.0, 2.0, 7.0, .7); p.flame(2.8, 5.0, 2.0, 6.2, .7); p.flame(0, 4.8, 3.2, 11.2, 1.0)
    for x, y, r in ((-5.6, 11.4, .3), (4.8, 12.6, .35), (6.4, 9.4, .25), (-3.4, 14.4, .25), (2.6, 15.6, .25)): p.egg(x, y, r, h=.5, z=.1)
    return p.done()

def sqrt_(v): return math.sqrt(max(0, v))
MORE2 = {'clean-catch': fish, 'above-and-below': airsea, 'every-deck': wheel, 'on-the-rails': loco, 'stargazer': scope, 'last-page': book, 'promise-keeper': scroll, 'monster-slayer': wyvern, 'grown-hero': helmet, 'bull-in-the-dark': bull, 'nobody': ram, 'sleeping-goat': goat, 'beacon': beacon}
