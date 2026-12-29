import math, numpy as np
from relief import *

def maze(S, level):
    """The seven-ring Labyrinth of the coins of Knossos, drawn from its seed, with Ariadne's thread lying along the way in."""
    s = blank(S, level, 'heart-of-the-maze'); k = 1.14; ox, oy = -1.0 * k, -4.65 * k; T = lambda q: [(x * k + ox, y * k + oy) for x, y in q]
    c = lambda cx, cy, r, a, b: circle(cx, cy, r, max(6, int(abs(b - a) / 3)), a, b)
    walls = [[(0, -4), (0, 4)], [(-4, 0), (4, 0)]]
    for i in (1, -1):
        for j in (1, -1): walls.append([(2 * i, 4 * j), (2 * i, 2 * j), (4 * i, 2 * j)])
    arcs = [c(1, 4, 1, 180, 0), c(1, 4, 3, 180, 0)]
    arcs.append(c(1, 4, 5, 180, 0) + c(4, 4, 2, 0, -90))
    for n, (r1, r2, r3) in enumerate([(2, 7, 4), (4, 9, 6), (6, 11, 8)]): arcs.append(c(-4, 4, r1, -90, -180) + c(1, 4, r2, 180, 0) + c(4, 4, r3, 0, -90))
    arcs.append(c(-4, 4, 8, -90, -180) + c(1, 4, 13, 180, 0) + c(4, 4, 10, 0, -90) + c(4, -4, 2, -90, -180))
    arcs.append(c(-4, -4, 2, 0, -90) + c(-4, 4, 10, -90, -180) + c(1, 4, 15, 180, 0) + c(4, 4, 12, 0, -90) + c(4, -4, 4, -90, -180))
    m = np.zeros(s.h.shape, bool)
    for w in walls + arcs:
        W, e, _, _ = s.segdist(T(w), .50, .8); m[W] |= e < 1
    # the way in: from the mouth, always midway between the walls
    d = edt(~m) / S; st = max(1, int(S / 5)); dd = d[::st, ::st]; import heapq
    to = lambda x, y: (int((s.y1 - (y * k + oy)) * S / st), int((x * k + ox - s.x0) * S / st))
    A, Bq = to(-1.0, -8.2), to(1, 3.0)
    blocked = (s.r[::st, ::st] > 18.6); dist = {A: 0}; prev = {}; hq = [(0, A)]
    while hq:
        g, u = heapq.heappop(hq)
        if u == Bq: break
        if g > dist[u]: continue
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                v = (u[0] + a, u[1] + b)
                if (a or b) and 0 <= v[0] < dd.shape[0] and 0 <= v[1] < dd.shape[1] and dd[v] > .18 and not blocked[v]:
                    ng = g + math.hypot(a, b) * (1 + 6 * max(0, .52 - dd[v]) ** 1)
                    if ng < dist.get(v, 1e9): dist[v] = ng; prev[v] = u; heapq.heappush(hq, (ng, v))
    way = [Bq]; assert Bq in prev, 'no way through'
    while way[-1] != A: way.append(prev[way[-1]])
    pts = np.array([(s.x0 + (b + .5) * st / S, s.y1 - (a + .5) * st / S) for a, b in way[::-1]], float); s.way = len(pts)
    for _ in range(40): pts[1:-1] = .25 * pts[:-2] + .5 * pts[1:-1] + .25 * pts[2:]
    inner = np.clip((18.95 - s.r) / .5, 0, 1); s.h = s.h - .25 * smooth(inner)
    s.raised(m, 1.15, .42)
    al = [0]; base = float(FIELD) + .05
    s.stroke(pts, .30, .62, base, mod=lambda a, e: .80 + .20 * np.abs(np.sin((a / .42 + e * .55) * math.pi)))
    # the ball of thread at the mouth, and a star at the heart
    bx, by = -1.0 * k + ox + .1, -9.75 * k + oy
    s.blob(bx, by, 1.75, 1.75, 0, 1.75, FIELD); W = s.win([bx], [by], 2.4); was = s.h[W].copy()
    for a in range(-4, 5): s.engrave(bez((bx - 1.6, by + a * .42 - .5), (bx, by + a * .42 + .25), (bx + 1.6, by + a * .42 - .3), n=8), .13, .20)
    for a in (-2, -1, 0, 1, 2): s.engrave(bez((bx - .9 + a * .4, by + 1.5), (bx + a * .45 + .3, by), (bx - .5 + a * .4, by - 1.5), n=8), .11, .14)
    s.h[W] = np.where(np.hypot(s.X[W] - bx, s.Y[W] - by) < 1.6, s.h[W], was)
    s.pts = pts; hx, hy = pts[-1]
    s.blob(hx, hy, .62, .62, 0, .9, FIELD + .1)
    return s

def ship(S, level):
    """An oared ship of Homer's sea: painted eye, curled stern, bellied sail, on waves cut in curls."""
    s = blank(S, level, 'far-harbours'); r = s.r; X, Y = s.X, s.Y; F = FIELD
    clip = np.clip((19.3 - r) / .3, 0, 1); keep = s.h.copy()
    # sun rays behind, very low
    cx, cy = 8.6, 9.6
    for i in range(20):
        a = 2 * math.pi * i / 20; s.stroke([(cx + 3.3 * math.cos(a), cy + 3.3 * math.sin(a)), (cx + (5.6 if i % 2 else 4.6) * math.cos(a), cy + (5.6 if i % 2 else 4.6) * math.sin(a))], [.34, .06], .38, F + .25)
    s.blob(cx, cy, 2.75, 2.75, 0, .8, F + .3, power=.45)
    # hull
    top = bez((-13.6, -1.2), (-9.5, -3.3), (-3, -4.3), (4, -4.3), (9.6, -3.2), (12.6, -.8)); bot = bez((12.9, -2.2), (11.6, -6.9), (5, -8.9), (-3, -8.9), (-10, -7.4), (-14.4, -3.6))
    hull = s.mask(top + bot); d = edt(hull) / S
    prof = np.sqrt(np.clip(1 - (1 - np.clip(d / 2.6, 0, 1)) ** 2, 0, 1)); s.h = np.where(hull, F + .35 + 1.55 * prof, s.h)
    line = lambda dy, a=-13, b=12.4: bez((a, -1.9 + dy), (-9, -3.9 + dy), (-3, -4.95 + dy), (4, -4.95 + dy), (9, -3.9 + dy), (b, -1.7 + dy))
    s.stroke(line(.25), .42, .42); s.stroke(line(-1.25, -13.4, 12.8), .24, .28)
    for dy in (-2.2, -3.0): s.engrave(line(dy, -13.2, 12), .12, .22)
    # shields along the rail
    for i in range(9):
        x = -8.4 + i * 2.05; y = float(np.interp(x, [p[0] for p in line(.0)], [p[1] for p in line(.0)])) + .55
        s.blob(x, y, .98, .98, 0, .95, F + 1.65, cut=False); s.blob(x, y, .32, .32, 0, .35)
    # stern post curls over the deck like a scorpion's tail; bow stands up
    s.stroke(bez((-12.6, -4.4), (-14.6, -1.2), (-14.9, 2.6), (-13.2, 5.6), (-10.9, 5.7), (-10.3, 3.9), (-11.5, 3.3)), np.interp(np.arange(241), [0, 120, 240], [1.1, .72, .38]), 1.7, F + .3)
    for a in (.0, .5, 1.): s.stroke(bez((-14.2, 4.0 + a * 1.2), (-15.6 + a * .6, 5.4 + a * 1.4), (-15.6 + a * 1.4, 6.7 + a * 1.2), n=12), [.3] * 24 + [.1], .8, F + .3)
    s.stroke(bez((11.3, -5.6), (13.1, -1.8), (13.6, 1.6), (12.8, 3.9), n=20), np.interp(np.arange(61), [0, 60], [1.1, .5]), 1.7, F + .3)
    s.stroke(bez((12.9, 3.4), (12.3, 5.0), (11.0, 4.9), (11.3, 3.9), n=12), np.interp(np.arange(37), [0, 36], [.5, .28]), 1.3, F + .4)
    # the eye
    s.blob(10.0, -4.9, 1.55, .95, .45, .75, F + 1.75); s.engrave(circle(10.0, -4.85, .55, 24), .13, .4)
    # mast, yard, sail
    s.stroke([(-.6, -4.4), (-.6, 14.6)], [.5, .34], 1.3, F + .3)
    yl, yr = (-9.2, 11.1), (8.2, 11.9)
    L = bez((-8.8, 11.0), (-9.9, 6.6), (-8.4, 1.2), n=30); Rr = bez((6.9, 1.6), (8.9, 6.8), (7.8, 11.7), n=30); btm = bez((-8.4, 1.2), (-1, -.4), (6.9, 1.6), n=30)
    sail = s.mask(L + btm + Rr); ds = edt(sail) / S; u = (X + .7) / 8.8; v = (Y - 6.2) / 5.6
    belly = .55 + 1.5 * np.clip(1 - .55 * u * u - .75 * (v + .25) ** 2, 0, 1); belly += .16 * np.sin((u * 5.2 + .25 * v * u) * math.pi) * np.clip(1 - ((v - .3)) ** 2, 0, 1)
    s.h = np.where(sail, F + .3 + belly * np.sqrt(np.clip(1 - (1 - np.clip(ds / .55, 0, 1)) ** 2, 0, 1)), s.h)
    seam = np.zeros_like(X)
    for q in (-6.2, -3.4, 2.2, 5.0): s.engrave(bez((q * .98, 11.3), (q * 1.14 - .3, 6.4), (q * .95 - .1, .6), n=16), .10, .22)
    # on the sail, a running hound's-tooth star of eight points
    for i in range(8):
        a = math.pi / 4 * i + math.pi / 8 * 0; l = 3.1 if i % 2 == 0 else 2.1; s.stroke([(-.7, 6.0), (-.7 + l * math.cos(a), 6.0 + l * math.sin(a))], [.75, .08], .55, None, prof='flat')
    s.blob(-.7, 6.0, .8, .8, 0, .55)
    s.stroke([yl, yr], [.42, .42], 1.6, F + .75)
    for x in (-7, -4.6, -2.4, 1.2, 3.4, 5.8): yy = yl[1] + (x - yl[0]) * (yr[1] - yl[1]) / (yr[0] - yl[0]); s.stroke([(x - .12, yy + .5), (x + .12, yy - .5)], .16, .22)
    s.blob(-.6, 14.7, .62, .62, 0, 1.2, F + .3)
    s.stroke(bez((-.6, 14.3), (-3.4, 14.9), (-5.6, 14.0), (-7.4, 14.6), n=16), np.interp(np.arange(49), [0, 48], [.75, .12]), .7, F + .3)
    for a, b in (((-.6, 14.2), (12.5, 2.8)), ((-.6, 14.2), (-12.4, 5.2))): s.stroke([a, b], .13, .4, F + .25)
    # oars
    for i in range(9):
        x = -8.6 + i * 2.05; s.stroke([(x, -6.1), (x - 2.0, -11.2)], [.22, .2], .75, F + 1.15); s.blob(x - 2.15, -11.6, 1.15, .42, math.radians(68), .8, F + .95)
    # the sea: three rows of curls, the nearest highest
    def row(y, step, size, z, off):
        n = int(40 / step) + 2
        for i in range(n):
            x = -20 + off + i * step
            crest = bez((x - step * .72, y - size * .5), (x - step * .2, y + size * .28), (x + step * .22, y + size * .62), (x + step * .52, y + size * .30), (x + step * .40, y - size * .06), (x + step * .20, y + size * .10), n=9)
            s.stroke(crest, np.interp(np.arange(46), [0, 20, 45], [.55 * size, .36 * size, .13 * size]), .85, z)
        W = (Y < y - size * .15 + .25 * np.sin((X - off) / step * 2 * math.pi)) & (r < 19.4); s.h = np.where(W, np.maximum(s.h * 0 + z + .35 + .1 * np.sin((Y - y) * 5 + 1.2 * np.sin(X / step * 2 * math.pi)), np.where(s.h > z + .5, s.h, 0) * (Y > y - size * .8)), s.h)
    row(-9.6, 3.0, 1.5, F + .45, .2); row(-12.2, 3.6, 1.9, F + .8, 1.6); row(-15.3, 4.2, 2.3, F + 1.05, .4)
    for x, y, q in ((-12.6, 10.2, 1.0), (-10.0, 12.6, .75), (12.4, 5.2, .7)):
        for sg in (1, -1): s.stroke(bez((x, y), (x + sg * 1.0 * q, y + .75 * q), (x + sg * 2.2 * q, y + .2 * q), n=10), np.interp(np.arange(21), [0, 20], [.3 * q, .08]), .6, F + .3)
    s.h = np.where(r < 19.35, s.h * clip + keep * (1 - clip), keep); return s

def sheaf(S, level):
    """A bound sheaf: every grain its own, long beards, stalks fanned below a twisted straw band."""
    s = blank(S, level, 'full-table'); F = FIELD; rng = np.random.default_rng(4); keep = s.h.copy(); r = s.r; tie = (0, -5.2)
    # stalks below the band
    for z, n, sp in ((.15, 21, 9.4), (.5, 17, 7.6), (.85, 12, 5.2)):
        for i in range(n):
            t = (i / (n - 1) - .5) * 2; x0 = t * 2.35; x1 = t * sp + rng.uniform(-.2, .2); y1 = -16.4 + 2.6 * t * t + rng.uniform(-.5, .5)
            s.stroke(bez((x0, tie[1] + .6), (x0 * 1.3 + .1 * t, -8.8), (x1, y1), n=8), .37, .8, F + z + .35 * (1 - t * t)); s.blob(x1, y1, .38, .26, math.atan2(y1 + 8, x1 - x0), .3, F + z + .5)
    # heads, the far ones first; each a stalk, two rows of grain and a middle one, and beards
    heads = []
    for z, n, sp, ln, dr in ((.05, 9, 58, 20.6, .75), (.35, 10, 64, 17.4, .85), (.75, 7, 46, 14.4, .6), (1.15, 4, 25, 11.2, .4)):
        for i in range(n):
            t = (i / (n - 1) - .5) * 2; heads.append((z, math.radians(90 - t * sp * .72 + rng.uniform(-2, 2)), ln * (1 - .13 * t * t) + rng.uniform(-.7, .7), t, dr))
    for z, a, ln, t, dr in heads:
        n0 = 60; us = np.linspace(0, 1, n0 + 1); th = a - np.sign(t) * abs(t) ** .8 * dr * us ** 1.7; dx = np.cos(th) * ln / n0; dy = np.sin(th) * ln / n0
        px, py = tie[0] + 1.9 * math.cos(a) + np.r_[0, np.cumsum(dx)], tie[1] + .4 + np.r_[0, np.cumsum(dy)]; f = lambda u: (float(np.interp(u * (n0 + 1), np.arange(n0 + 2), px)), float(np.interp(u * (n0 + 1), np.arange(n0 + 2), py)))
        s.stroke([f(u) for u in np.linspace(0, .75, 24)], .29, .66, F + z + .1)
        H = 7.4; u0 = 1 - H / ln; n = 9; ang = lambda u: float(np.interp(u, us, th))
        for k in range(n):      # beards
            u = u0 + (k / n) * (1 - u0) * .95; x, y = f(u); q = ang(u)
            for sg in (-1, 1):
                l = 2.9 + .7 * rng.random(); b = q + sg * .46; s.stroke(bez((x, y), (x + l * .55 * math.cos(b), y + l * .55 * math.sin(b)), (x + l * math.cos(b - sg * .10), y + l * math.sin(b - sg * .10)), n=5), [.13] * 5 + [.12, .11, .10, .09, .08, .06], .40, F + z + .05)
        for k in range(n):
            u = u0 + (k / n) * (1 - u0); x, y = f(u); q = ang(u); g = 1.08 - .34 * abs(k / n - .35)
            for sg in (-1, 1):
                s.blob(x - sg * .60 * g * math.sin(q), y + sg * .60 * g * math.cos(q), .98 * g, .50 * g, q + sg * .38, .98, F + z + .18, crease=.18)
            s.blob(x + .4 * math.cos(q), y + .4 * math.sin(q), .88 * g, .44 * g, q, 1.22, F + z + .18, crease=.18)
        x, y = f(1.0); s.blob(x, y, 1.0, .5, ang(1.), 1.1, F + z + .18); s.stroke([(x, y), (x + 1.9 * math.cos(ang(1.)), y + 1.9 * math.sin(ang(1.)))], [.2, .06], .5, F + z + .1)
    # the band: three twisted cords and a knot
    for j, y in enumerate((-4.35, -5.2, -6.05)):
        pts = bez((-2.75, y + .25), (-1.4, y - .12), (0, y - .22), (1.4, y - .12), (2.75, y + .25), n=12); s.stroke(pts, .52, 1.0, F + 1.75, mod=lambda a, e: .62 + .38 * np.abs(np.sin((a / .95 + e * .5) * math.pi)))
    for sg in (1, -1):
        s.stroke(bez((.2 * sg, -5.4), (1.9 * sg, -7.4), (2.3 * sg, -9.6), (3.4 * sg, -10.8), n=12), np.interp(np.arange(37), [0, 36], [.5, .3]), .9, F + 1.75, mod=lambda a, e: .66 + .34 * np.abs(np.sin((a / .8 + e * .5) * math.pi)))
    s.blob(0, -5.3, 1.35, .95, .3, 1.35, F + 2.1); s.engrave(bez((-1.0, -5.0), (0, -5.5), (1.0, -5.2), n=8), .14, .3)
    c = np.clip((18.9 - r) / .25, 0, 1); s.h = np.where(r < 19, s.h * c + keep * (1 - c), keep); return s

ALL = {'heart-of-the-maze': maze, 'far-harbours': ship, 'full-table': sheaf}
