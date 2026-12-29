"""The other twenty-one medals. Millimetres, middle at 0,0, the field reaches 19 out."""
import math, numpy as np
from relief import *
from relief import FIELD as F
pi, cos, sin, rad = math.pi, math.cos, math.sin, math.radians

class Pen:
    """Drawing on one medal: shapes stand at a height z over the field, details sit on what is there."""
    def __init__(p, S, level, name): p.s = blank(S, level, name); p.keep = p.s.h.copy(); p.S = S; p.X, p.Y, p.r = p.s.X, p.s.Y, p.s.r; p.rng = np.random.default_rng(len(name) * 7 + 3)
    def shape(p, poly, z, h=1.0, bev=1.0, holes=(), over=True):
        m = p.s.mask(poly, holes=holes); d = edt(m) / p.S; t = np.clip(d / bev, 0, 1); q = F + z + h * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)); p.s.h = np.where(m, q if over else np.maximum(p.s.h, q), p.s.h); return m, d
    def line(p, pts, r, h=.6, z=None, mod=None, flat=False):
        r = np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, len(r)), r) if np.ndim(r) else r
        p.s.stroke(pts, r, h, None if z is None else F + z, mod=mod, prof='flat' if flat else 'round')
    def cut(p, pts, r=.12, d=.25): p.s.engrave(pts, r, d)
    def egg(p, x, y, a, b=None, ang=0, h=.6, z=None, crease=0): p.s.blob(x, y, a, b or a, rad(ang), h, None if z is None else F + z, crease=crease)
    def rope(p, pts, r, h, z, step=.9): p.line(pts, r, h, z, mod=lambda a, e: .62 + .38 * np.abs(np.sin((a / step + e * .5) * pi)))
    def star(p, x, y, R_, n=5, z=.2, h=.55, rot=90, k=.42):
        q = []
        for i in range(2 * n): a = rad(rot + 180 / n * i); l = R_ if i % 2 == 0 else R_ * k; q.append((x + l * cos(a), y + l * sin(a)))
        m, d = p.shape(q, z, h, R_ * .4, over=False)
    def waves(p, y, step, size, z, off, fill=True):
        X, Y, s = p.X, p.Y, p.s
        for i in range(int(42 / step) + 2):
            x = -20 + off + i * step
            c = bez((x - step * .72, y - size * .5), (x - step * .2, y + size * .28), (x + step * .22, y + size * .62), (x + step * .52, y + size * .30), (x + step * .40, y - size * .06), (x + step * .20, y + size * .10), n=9)
            p.line(c, [.55 * size, .36 * size, .13 * size], .85, z)
        if fill:
            W = (Y < y - size * .15 + .25 * np.sin((X - off) / step * 2 * pi)) & (p.r < 19.4); t = F + z + .35 + .1 * np.sin((Y - y) * 5 + 1.2 * np.sin(X / step * 2 * pi))
            s.h = np.where(W, np.maximum(t, np.where(Y > y - size * .8, s.h, 0)), s.h)
    def hill(p, pts, z, h=.5, bev=1.5, low=-20): return p.shape(bez(*pts, n=16) + [(pts[-1][0], low), (pts[0][0], low)], z, h, bev)
    def flame(p, x, y, w, h, z):
        for k, (dw, dh, dz) in enumerate(((1, 1, 0), (.62, .66, .45), (.3, .36, .8))):
            a, b = w * dw, h * dh; q = bez((x, y), (x + a * .9, y + b * .16), (x + a * .82, y + b * .46), (x + a * .30, y + b * .70), (x + a * .10, y + b), n=12) + bez((x + a * .10, y + b), (x - a * .22, y + b * .74), (x - a * .34, y + b * .60), (x - a * .86, y + b * .42), (x - a * .86, y + b * .14), (x, y), n=12)
            p.shape(q, z + dz, .7, w * .4 * dw)
    def done(p, rad_=19.3):
        c = np.clip((rad_ - p.r) / .3, 0, 1); p.s.h = np.where(p.r < rad_ + .05, np.maximum(p.s.h, F - .9) * c + p.keep * (1 - c), p.keep); return p.s

def rs(pts, N):
    """The same line as N + 1 evenly spaced points."""
    a = np.array(pts, float); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a, axis=0).T))]); t = np.linspace(0, d[-1], N + 1); return [(float(np.interp(q, d, a[:, 0])), float(np.interp(q, d, a[:, 1]))) for q in t]
def box(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def turn(q, x, y, a, k=1.): c, d = cos(rad(a)) * k, sin(rad(a)) * k; return [(x + u * c - v * d, y + u * d + v * c) for u, v in q]
def ell(x, y, a, b, n=60, a0=0, a1=360): return [(x + a * cos(rad(a0 + (a1 - a0) * i / n)), y + b * sin(rad(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def builder(S, lv):
    p = Pen(S, lv, 'master-builder')
    p.hill([(-20, -12.8), (-10, -12.0), (0, -12.4), (10, -11.8), (20, -12.8)], .1, .6)
    for i in range(12): x = 8.4; a = rad(30 * i); p.line([(11.6 + 3.0 * cos(a), 11 + 3.0 * sin(a)), (11.6 + (4.6 if i % 2 else 3.9) * cos(a), 11 + (4.6 if i % 2 else 3.9) * sin(a))], [.3, .08], .35, .2)
    p.egg(11.6, 11, 2.3, h=.7, z=.2)
    # the tower, one side higher than the other
    top = [(-11, 6.2), (-8.6, 6.2), (-8.6, 4.2), (-6.2, 4.2), (-6.2, 2.2), (-3.4, 2.2), (-3.4, .2), (.2, .2)]
    p.shape([(-11.9, -13.6), (1.1, -13.6), (.2, .2)] + top[::-1], .5, 1.7, 2.6); m = p.s.mask([(-11.9, -13.6), (1.1, -13.6)] + top[::-1])
    y = -13.4; row = 0
    while y < 6:
        p.cut([(-11.8, y), (1.1, y)], .14, .3 if row else 0) if y < .2 else p.cut([(-10.9, y), ({0: -3.4, 1: -6.2, 2: -8.6}[min(2, int((y - .2) // 2))], y)], .14, .3)
        for i in range(-6, 3):
            x = i * 2.4 + (1.2 if row % 2 else 0); lim = 1 if y < .1 else -3.4 if y < 2.1 else -6.2 if y < 4.1 else -8.6
            if -11.2 < x < lim - .3: p.cut([(x, y), (x, y + 2)], .13, .3)
        y += 2.0; row += 1
    p.shape(ell(-5.4, -9.4, 1.9, 2.4, 40, 0, 180) + [(-7.3, -13.4), (-3.5, -13.4)], .2, .3, .5); p.line(ell(-5.4, -9.4, 2.3, 2.8, 40, 0, 180), .42, .5)
    p.shape(box(-6.0, -4.2, -4.9, -1.2), .4, .2, .3); p.line(box(-6.0, -4.2, -4.9, -1.2) + [(-6.0, -4.2)], .22, .35)
    # scaffold
    for x in (-13.8, -12.7): p.line([(x, -12.6), (x, 5.4)], .27, .8, .5)
    for y in (-7.6, -1.6, 4.4): p.line([(-14.8, y), (-10.6, y + .1)], .3, 1.0, 1.2)
    p.line([(-13.8, -7.4), (-12.7, -1.8)], .17, .7, .9); p.line([(-12.7, -1.4), (-13.8, 4.2)], .17, .7, .9)
    # the crane: mast, arm, great wheel, a block on the hook
    p.line([(4.4, -12.4), (4.4, 12.8)], .62, 1.4, .9); p.line([(4.4, -2), (.9, -12.2)], .36, 1.0, .7); p.line([(4.4, -2), (7.9, -12.2)], .36, 1.0, .7)
    p.line([(-6.4, 9.6), (11.2, 14.6)], [.42, .55, .42], 1.4, 1.4); p.line([(4.4, 6.6), (-1.6, 11.0)], .3, .9, 1.2)
    p.line([(4.4, 13.8), (-6.2, 9.8)], .14, .5, 1.6)
    p.line([(-5.6, 9.8), (-5.6, 8.9)], .2, .9, 1.4)
    for a in range(0, 360, 45): p.line([(8.8, -5.0), (8.8 + 3.3 * cos(rad(a)), -5.0 + 3.3 * sin(rad(a)))], .22, .9, 1.2)
    p.line(circle(8.8, -5, 3.5, 80), .48, 1.3, 1.2); p.egg(8.8, -5, .8, h=1.6, z=1.3); p.line([(8.8, -5), (4.4, -4)], .3, 1.0, 1.2)
    p.line([(10.4, 14.2), (10.4, 4.6)], .16, .7, 1.0); p.line([(11.6, 1.6), (10.4, 5.0), (9.2, 1.6)], .15, .6, 1.0); p.shape(box(8.6, -.6, 12.2, 2.0), .7, 1.2, .5)
    for x, y in ((12.6, -11.0), (15, -11.2), (13.8, -9.2)): p.shape(box(x - 1.1, y - .9, x + 1.1, y + .9), .7, 1.0, .5)
    return p.done()

def feast(S, lv):
    p = Pen(S, lv, 'great-feast')
    # garland over the table
    for sg in (1, -1):
        c = rs(bez((sg * 17.3, 8.0), (sg * 12.5, 7.0), (sg * 7, 8.6), (0, 14.6), n=18), 36); p.line(c, .22, .5, .2)
        for i in range(3, len(c) - 1, 3):
            x, y = c[i]; q = math.degrees(math.atan2(c[i + 1][1] - y, c[i + 1][0] - x))
            for k in (1, -1): p.egg(x + .8 * cos(rad(q + 55 * k)), y + .8 * sin(rad(q + 55 * k)), 1.15, .5, q + 50 * k, .7, .3, .2)
    p.egg(0, 14.5, 1.1, h=1.1, z=.4)
    # table and its cloth
    p.shape(box(-17.6, -7.6, 17.6, -5.2), .9, 1.0, .6); q = [(-16.6, -7.4)] + [(-16.6 + 33.2 * i / 60, -12.6 - .8 * abs(sin(i / 60 * 5 * pi))) for i in range(61)] + [(16.6, -7.4)]
    m, d = p.shape(q, .5, .7, .6); p.s.h += np.where(m, .26 * np.sin(p.X * 1.9 + .3 * np.sin(p.Y)) * np.clip((-7.6 - p.Y) / 3, 0, 1), 0)
    p.line(q[1:-1], .28, .4)
    for i in range(9): x = -14.8 + i * 3.7; p.star(x, -10.6, .8, 4, 1.2, .5)
    for x in (-12, 12): p.line([(x - 1.8, -17), (x, -12.8), (x + 1.8, -17)], .45, .8, .2)
    # boar on a platter
    p.egg(0, -4.6, 10.2, 1.25, 0, 1.0, 1.2)
    p.shape(bez((-7.4, -3.8), (-8.4, -.4), (-6.2, 3.4), (-1.6, 4.9), (3, 4.2), (5.6, 3.0), (8.0, 1.6), (10.2, -1.2), (10.6, -2.9), (8.6, -3.6), (5, -4.2), (-2, -4.3), (-7.4, -3.8), n=14), .8, 2.1, 3.4)
    p.egg(-4.6, -1.6, 3.0, 2.5, 25, .75); p.egg(3.2, -1.9, 2.3, 1.9, -20, .6)
    for a, b in (((-6.6, -3.4), (-2.4, -4.0)), ((1.4, -3.6), (5.2, -4.0))): p.line([a, b], [.9, .55], 1.0, 2.0)
    for i in range(15): t = i / 14; x = -6.4 + 10.6 * t; y = 3.3 + 1.9 * sin(pi * min(1, .12 + t * .8)) ** 1.1 - .8 * (1 - t) * (t < .2); p.line([(x, y - .9), (x - .5, y + .55)], [.36, .07], .8, 1.4)
    p.shape([(4.6, 3.0), (5.0, 5.8), (6.9, 3.2)], 1.6, 1.0, .7); p.egg(7.0, .9, .42, h=.5); p.line(bez((8.6, -2.4), (9.6, -1.4), (9.4, .2), n=8), [.36, .1], .9, 2.0); p.egg(10.7, -1.9, .85, .95, 0, 1.3, 1.5); p.egg(11.6, -3.4, 1.15, h=1.5, z=1.2)
    p.line(bez((-7.6, .2), (-9.2, 1.0), (-9.0, 2.6), (-7.9, 2.2), n=8), [.34, .16], .7, 1.0); p.cut(bez((8.7, -2.6), (7.4, -2.2), (6.5, -1.4), n=8), .13, .4)
    # cups and bread
    for sg in (1, -1):
        x = sg * 14.2; w = lambda y: np.interp(y, [-5.2, -4.8, -4.2, -2.6, -2.0, -.6, 1.6], [1.6, 1.5, .4, .42, 1.2, 1.9, 1.75]); ys = np.linspace(-5.2, 1.6, 40)
        p.shape([(x + w(y), y) for y in ys] + [(x - w(y), y) for y in ys[::-1]], .9, 1.6, 1.5); p.line([(x - 1.75, 1.5), (x + 1.75, 1.5)], .28, .45); p.line([(x - 1.8, -.3), (x + 1.8, -.3)], .16, .3)
    for i, (x, y) in enumerate(((-10.6, 6.0), (10.0, 6.0))): p.star(x, y, 0.01)
    return p.done()

def road(S, lv):
    p = Pen(S, lv, 'road-maker'); X, Y = p.X, p.Y
    for i in range(16): a = rad(i * 180 / 15); p.line([(2 + 3.4 * cos(a), 6.2 + 3.4 * sin(a)), (2 + (7.4 if i % 2 else 5.4) * cos(a), 6.2 + (7.4 if i % 2 else 5.4) * sin(a))], [.34, .07], .4, .15)
    p.egg(2, 6.2, 2.8, h=.9, z=.15)
    p.hill([(-20, 5), (-14, 8.4), (-8, 5.0), (-2, 6.6), (4, 5.0), (10, 9.2), (15, 6.8), (20, 7.4)], .2, .5, 1.2)
    p.hill([(-20, 1), (-12, 3.8), (-5, 2.6), (3, 4.4), (10, 2.2), (20, 4.8)], .55, .6, 1.4)
    p.hill([(-20, -4), (-12, -1.6), (-3, -3.0), (6, -.6), (13, -2.4), (20, 0)], .9, .5, 1.6)
    # the road, wide near and narrow far; its stones laid in rows
    mid = lambda y: np.interp(y, [-19, -14, -9, -5, -2, 1, 3.2, 5.2], [-1.5, -.5, 2.8, 4.6, 3.4, .2, -1.2, -.2]); wd = lambda y: np.interp(y, [-19, -12, -6, -2, 1, 5.2], [7.8, 5.6, 3.5, 2.1, 1.3, .55])
    ys = np.linspace(-19.4, 5.2, 90); k = np.ones(9) / 9; mm = np.convolve(np.pad([mid(y) for y in ys], 4, mode='edge'), k, 'valid'); M = lambda y: float(np.interp(y, ys, mm))
    p.shape([(M(y) - wd(y), y) for y in ys] + [(M(y) + wd(y), y) for y in ys[::-1]], .8, .55, .4)
    y = -18.8; j = 0
    while y < 4.6:
        w = wd(y); st = max(.42, w * .22); n = 5
        for i in range(-3, 4):
            x = (i + (.5 if j % 2 else 0)) * 2 * w / 6
            if abs(x) < w * .93: p.egg(M(y) + x, y, w / 6 * .94, st * .52, p.rng.uniform(-6, 6), .55 * (.4 + .6 * w / 7), None)
        y += st * .98; j += 1
    for sg in (1, -1): p.line([(M(y) + sg * wd(y), y) for y in ys], [.42, .2, .12], .65, 1.05)
    # milestone, cypresses
    q = ell(-9.6, -5.6, 2.7, 2.5, 30, 0, 180) + [(-12.3, -13.2), (-6.9, -13.2)]; p.shape(q, 1.5, 1.4, .9); p.shape(box(-13, -14.2, -6.2, -12.6), 1.5, 1.4, .5)
    for x in (-9.2, -8.1): p.cut([(x, -10.6), (x, -6.2)], .24, .5)
    p.cut([(-11.6, -6.2), (-10.0, -10.6)], .24, .5); p.cut([(-10.0, -6.2), (-11.6, -10.6)], .24, .5); p.cut([(-11.4, -11.4), (-7.8, -11.4)], .13, .35); p.cut([(-11.2, -5.3), (-8.0, -5.3)], .13, .35)
    for x, y, h in ((12.6, -7.6, 11.4), (15.3, -6.6, 8.6), (-15.6, -4.4, 7.4)):
        p.line([(x, y - .9), (x, y + 1)], .3, .8, 1.2); p.shape(bez((x, y), (x + h * .13, y + h * .2), (x + h * .09, y + h * .6), (x, y + h), n=12) + bez((x, y + h), (x - h * .09, y + h * .6), (x - h * .13, y + h * .2), (x, y), n=12), 1.2, 1.3, h * .12)
        for i in range(9): t = .12 + i * .085; p.cut([(x - h * .10 * (1 - t), y + h * t), (x + h * .03, y + h * (t + .09))], .10, .25)
    return p.done()

def hands(S, lv):
    p = Pen(S, lv, 'good-neighbour')
    for i in range(24): a = rad(15 * i); p.line([(8.6 * cos(a), 1 + 8.6 * sin(a)), ((17.8 if i % 2 else 14.6) * cos(a), 1 + (16.8 if i % 2 else 14.2) * sin(a))], [.5, .06], .4, .1)
    # sleeves: one plain with a braid, one gathered
    L = turn(box(-14, -3.3, -3.6, 3.3), -4.9, -2.0, 16); Rr = turn(box(3.6, -3.3, 14, 3.3), 4.9, -2.0, -16)
    p.shape(turn([(-15, -4.2), (-3.2, -3.4), (-3.2, 3.4), (-15, 4.4)], -4.6, -1.9, 14), .7, 1.7, 2.6); p.shape(turn([(15, -4.2), (3.2, -3.4), (3.2, 3.4), (15, 4.4)], 4.6, -1.9, -14), .7, 1.7, 2.6)
    for k in (-3.6, -4.8): p.rope(turn([(k, -3.6), (k - .25, 0), (k, 3.6)], -4.6, -1.9, 14), .42, .7, 2.0, .8)
    for k in (3.6, 4.4, 5.2): p.line(turn(bez((k, -3.5), (k + .35, 0), (k, 3.5), n=8), 4.6, -1.9, -14), .3, .6)
    for i in range(4):
        q = -12.6 + i * 2.1; p.cut(turn(bez((q, -3.9), (q + .7, -1), (q + .2, 3.6), n=8), -4.6, -1.9, 14), .16, .35)
    for i in range(4): x, y = turn([(7.6 + i * 2.1, 0)], 4.6, -1.9, -14)[0]; p.star(x, y, 1.0, 4, 2.0, .7)
    # the far hand: palm from the right, its fingers wrapping below
    p.shape(bez((7.8, .6), (5.0, 3.0), (1.6, 3.6), (-1.6, 2.4), (-3.6, -.4), (-2.6, -3.6), (1.6, -4.7), (5.6, -4.6), (8.4, -4.4), (7.8, .6), n=12), .9, 1.7, 2.2)
    # the near hand from the left over it
    p.shape(bez((-7.8, .7), (-5.4, 2.4), (-2.0, 2.9), (1.2, 2.2), (2.6, .2), (1.6, -2.6), (-1.6, -4.0), (-5.4, -4.6), (-8.2, -4.4), (-7.8, .7), n=12), 1.5, 1.7, 2.4)
    for i, (a, b, c, d) in enumerate((((.6, 1.7), (3.6, 1.7), (5.6, .7), (6.0, -.3)), ((1.2, .4), (4.2, .2), (6.0, -.9), (6.1, -1.9)), ((1.0, -1.0), (3.9, -1.4), (5.5, -2.4), (5.4, -3.2)), ((.2, -2.4), (2.8, -2.9), (4.2, -3.7), (4.0, -4.3)))):
        q = bez(a, b, c, d, n=12); p.line(q, [.95, .92, .84, .66], 1.5, 2.0 - .06 * i); x, y = q[-3]; p.egg(x + .1, y + .1, .42, .34, -60, .22)
        for u in (12, 23): x, y = q[u]; p.egg(x, y, .5, .62, 0, .16)
    # thumbs
    p.line(bez((-5.4, 1.6), (-3.0, 3.8), (-.2, 4.5), (1.6, 3.9), n=12), [1.25, 1.1, .95, .72], 1.7, 1.9); p.egg(1.25, 4.05, .55, .42, -18, .25)
    p.line(bez((6.4, 1.2), (4.6, 3.9), (2.9, 4.9), n=12), [1.15, .95, .7], 1.3, 1.3)
    # olive sprig beneath
    for sg in (1, -1):
        c = bez((0, -12.2), (sg * 4.5, -12.9), (sg * 9, -10.6), (sg * 11.6, -7.6), n=14); p.line(c, [.32, .16], .6, .4)
        for i in range(5, len(c) - 1, 5):
            x, y = c[i]; q = math.degrees(math.atan2(c[i + 1][1] - y, c[i + 1][0] - x))
            for k in (1, -1): p.egg(x + 1.2 * cos(rad(q + 48 * k)), y + 1.2 * sin(rad(q + 48 * k)), 1.55, .55, q + 40 * k, .85, .4, .25)
            if i % 10 == 0: p.egg(x + .3, y - 1.1, .55, .7, 0, 1.1, .5)
    p.egg(0, -12.3, .9, h=1.1, z=.4)
    return p.done()

def boot(S, lv):
    p = Pen(S, lv, 'far-walker')
    for pts, z in ((((-20, -2), (-13, 5.4), (-8.5, 1.6), (-3, 9.4), (2.4, 3.4), (8, 7.8), (13, 2.6), (20, 5)), .1),):
        for a, b in zip(pts, pts[1:]): pass
        p.shape(list(pts) + [(20, -20), (-20, -20)], z, .6, 2.2)
        for x, y, w in ((-3, 9.4, 2.1), (8, 7.8, 1.8), (-13, 5.4, 1.7)): p.shape([(x, y), (x + w, y - 2.2 * w * .75), (x + w * .5, y - w * .95), (x + .1, y - 2.0 * w * .8), (x - w * .45, y - w * .9), (x - w * .95, y - 1.7 * w * .8)], .5, .5, .5)
    p.hill([(-20, -9.6), (-10, -8.8), (0, -9.8), (10, -9.0), (20, -9.6)], .5, .5, 1.4)
    p.star(12.2, 13.0, 1.7, 8, .15, .6); p.star(-11.4, 12.0, 1.1, 4, .15, .5); p.star(4.4, 15.6, .9, 4, .15, .5)
    # staff with a crook and a bundle
    p.line([(12.6, -14.0), (8.6, 10.2)], [.62, .55], 1.3, .9); p.line(bez((8.6, 10.2), (8.2, 13.0), (5.9, 13.4), (5.2, 11.4), (6.4, 10.4), n=12), [.55, .3], 1.3, .9)
    for t in (.25, .5, .8): x, y = 12.6 - 4 * t, -14 + 24.2 * t; p.egg(x, y, .75, .4, 0, .5)
    # the boot
    q = bez((-7.6, 7.6), (-7.0, 2.4), (-7.6, -2.8), (-8.2, -7.6), n=12) + bez((-8.2, -7.6), (-8.0, -9.6), (-3.0, -9.9), (3, -9.9), (8.4, -9.8), (9.4, -7.6), (7.6, -5.4), (3.6, -4.6), (1.2, -2.6), (.9, 2.0), (1.6, 7.4), n=12)
    p.shape(q, 1.1, 2.2, 3.2); p.shape(bez((-8.6, -9.0), (-8.6, -11.0), (-3.2, -11.0), (-2.6, -10.2), (0, -10.2), (5, -11.0), (10, -10.6), (10.0, -8.8), n=8) + bez((10.0, -8.8), (4, -9.5), (-3, -9.6), (-8.6, -9.0), n=8), 1.3, 1.6, .6)
    p.shape([(-8.1, 4.6), (-8.4, 8.6), (-3, 8.0), (2.4, 8.4), (1.9, 4.4), (-3, 3.9)], 1.7, 2.0, .9); p.cut([(-7.8, 5.3), (-3, 4.7), (1.6, 5.1)], .13, .3)
    for i in range(5): y = 2.6 - i * 1.7; w = .2 + i * .15; p.line([(-1.6 + w, y), (1.0 + w * 1.4, y - .7)], .22, .6); p.line([(-1.6 + w, y - .7), (1.0 + w * 1.4, y)], .22, .55); p.egg(-1.7 + w, y - .3, .3, h=.4)
    p.cut(bez((-7.9, -5.6), (-4.4, -4.2), (-3.4, -9.4), n=10), .14, .35); p.cut(bez((3.4, -4.9), (4.2, -7.2), (3.8, -9.6), n=8), .14, .35)
    # the wing at the heel
    for k, (l, a, z) in enumerate(((9.6, 150, 1.6), (9.4, 139, 1.8), (8.4, 128, 2.0), (7.0, 117, 2.2), (5.2, 106, 2.4))):
        x0, y0 = -5.6, -1.6 + k * .55; c = bez((x0, y0), (x0 + l * .5 * cos(rad(a + 12)), y0 + l * .5 * sin(rad(a + 12))), (x0 + l * cos(rad(a - 6)), y0 + l * sin(rad(a - 6))), n=12); p.line(c, [.7, 1.05, .85, .3], 1.3, z); p.cut(c[4:-2], .1, .3)
    for i in range(6): p.egg(-5.4 - .55 * (i % 3), -.9 + .9 * (i // 2), 1.0, .7, 130, .5)
    return p.done()

def castle(S, lv):
    p = Pen(S, lv, 'castle-secrets')
    p.hill([(-20, -8.6), (-10, -6.4), (0, -5.8), (10, -6.4), (20, -8.6)], .1, .6)
    def tower(x, w, y0, y1, z, n):
        p.shape(box(x - w, y0, x + w, y1), z, 1.5, w * .9); p.shape(box(x - w - .7, y1 - .4, x + w + .7, y1 + 1.4), z + .3, 1.6, w * .8); k = (2 * w + 1.4) / (2 * n - 1)
        for i in range(n): q = x - w - .7 + 2 * i * k; p.shape(box(q, y1 + 1.2, q + k, y1 + 3.0), z + .3, 1.4, .5)
        row = 0; y = y0 + .6
        while y < y1 - .8:
            p.cut([(x - w, y), (x + w, y)], .10, .22)
            for i in range(-3, 4):
                u = x + i * 1.9 + (.95 if row % 2 else 0)
                if abs(u - x) < w - .3: p.cut([(u, y), (u, y + 1.5)], .09, .22)
            y += 1.5; row += 1
    tower(-9.6, 2.4, -7, 4.4, .4, 3); tower(9.6, 2.4, -7, 4.4, .4, 3); tower(0, 5.2, -7, 9.2, .8, 5)
    p.line([(0, 12), (0, 16.8)], .22, .8, .9); p.shape(bez((0, 16.8), (2, 17.0), (4.6, 16.2), n=8) + [(3.4, 15.4), (4.4, 14.4)] + bez((4.4, 14.4), (2, 14.4), (0, 14.4), n=8), .8, .6, .5)
    for x, y in ((-9.6, .4), (9.6, .4), (-2.6, 5.2), (2.6, 5.2)): p.shape(ell(x, y, .6, .7, 20, 0, 180) + [(x - .6, y - 2), (x + .6, y - 2)], .7, .15, .3); p.line(ell(x, y, .85, .95, 20, 0, 180), .2, .3)
    p.shape(ell(0, -1.6, 2.7, 3.0, 40, 0, 180) + [(-2.7, -7), (2.7, -7)], .7, .3, .4); p.line([(-3.1, -6.4), (-3.1, -1.6)] + ell(0, -1.6, 3.1, 3.4, 40, 180, 0) + [(3.1, -6.4)], .42, .5)
    for i in (-1.6, -.5, .6, 1.7): p.line([(i, -6.6), (i, .9)], .17, .6, .9)
    for y in (-.6, -2.2, -3.8): p.line([(-2.6, y), (2.6, y)], .15, .55, .9)
    # the key across the front
    y = -10.6; p.line([(-8.2, y), (13.4, y)], .85, 1.9, 1.7)
    for x in (-7.6, -6.4, 11.6): p.line([(x, y - 1.35), (x, y + 1.35)], .42, 1.0, 2.8)
    p.shape(box(9.0, y - 4.9, 13.2, y), 1.7, 1.6, .5); p.shape(box(10.5, y - 3.4, 11.4, y - 1.3), 1.2, .3, .2); p.shape(box(10.3, y - 5.2, 11.0, y - 3.6), .7, .2, .2); p.shape(box(12.2, y - 2.8, 13.4, y - 1.9), .7, .2, .2)
    for a in (90, 180, 270): p.line(circle(-11.6 + 2.3 * cos(rad(a)), y + 2.3 * sin(rad(a)), 1.75, 50), .62, 1.7, 1.7)
    p.egg(-11.4, y, 1.2, h=2.2, z=1.8); p.line([(-10.6, y), (-8, y)], .9, 1.9, 1.7)
    return p.done()

def amphora(S, lv):
    p = Pen(S, lv, 'old-earth'); X, Y = p.X, p.Y
    # layers of the ground
    for y, z, a in ((-3.6, .15, .6), (-8.2, .5, .5), (-12.4, .85, .4)):
        p.hill([(-20, y + a), (-13, y - a), (-6, y + a * .6), (0, y), (7, y - a), (13, y + a), (20, y)], z, .45, .9)
    for i in range(46):
        x, y = p.rng.uniform(-17, 17), p.rng.uniform(-17, -4.6)
        if abs(x) > 6.5: p.egg(x, y, p.rng.uniform(.3, .75), p.rng.uniform(.25, .5), p.rng.uniform(0, 180), .4)
    c = [( -12.6 + .33 * t * cos(t), -9.4 + .33 * t * sin(t)) for t in np.linspace(1.2, 9.2, 90)]; p.line(c, [.2, .75], .95, 1.0)
    for i in range(12, 90, 6): x, y = c[i]; t = math.atan2(y + 9.4, x + 12.6); l = .2 + .5 * i / 90; p.cut([(x - l * cos(t), y - l * sin(t)), (x + l * cos(t), y + l * sin(t))], .09, .3)
    # the jar
    ys = np.linspace(-15.6, 13.4, 160); w = lambda y: np.interp(y, [-15.6, -14.6, -13.8, -11, -7, -3, 1.0, 4, 6.0, 7.2, 10.6, 11.8, 12.6, 13.4], [2.6, 2.7, 1.5, 3.2, 5.5, 7.0, 7.3, 6.2, 4.2, 2.5, 2.3, 2.9, 3.4, 3.2]); ww = np.convolve(np.pad([w(y) for y in ys], 4, mode='edge'), np.ones(9) / 9, 'valid')
    for sg in (1, -1): p.line(bez((sg * 2.2, 11.2), (sg * 5.4, 12.0), (sg * 7.6, 9.4), (sg * 6.6, 4.6), n=14), .72, 1.6, 1.0)
    W = np.interp(Y, ys, ww); on = (np.abs(X) < W) & (Y > -15.6) & (Y < 13.4); u = np.clip(X / W, -1, 1); jar = F + .9 + 2.5 * np.sqrt(np.clip(1 - u * u, 0, 1)) * np.clip(W / 6, .55, 1); p.s.h = np.where(on, jar, p.s.h)
    band = lambda y, r=.2, h=.35: p.line([(-float(np.interp(y, ys, ww)) * .985, y), (float(np.interp(y, ys, ww)) * .985, y)], r, h)
    for y in (12.6, 7.2, 5.4, 2.4, -4.4, -7.4, -13.9): band(y)
    # painted key pattern on the shoulder, running dogs below, and a horse between
    m = np.zeros_like(X); a = np.arcsin(u) / (pi / 2); k = 7
    v = (Y - 2.7) / 2.4; t = (a * k) % 1; ink = on & (v > 0) & (v < 1) & (((v > .78)) | ((t < .16)) | ((t > .34) & (v < .2)) | ((t > .34) & (t < .5) & (v < .58)) | ((t > .34) & (t < .84) & (v > .42) & (v < .6)))
    p.s.h += .22 * blur((ink).astype(np.float32), .05 * S)
    t = (a * 14) % 1; v = (Y + 7.1) / 2.4; ink = on & (v > 0) & (v < 1) & (np.abs(t - .5) < .5 * (1 - v)); p.s.h += .22 * blur(ink.astype(np.float32), .05 * S)
    for i in range(12): b = (i - 5.5) / 6; 
    q = [(-3.6, -3.6), (-3.2, -1.2), (-3.4, .4), (-2.6, .8), (1.0, .6), (2.0, 2.0), (2.5, 2.2), (2.8, 1.9), (4.4, .7), (4.1, .3), (3.0, .7), (2.7, -.6), (3.1, -2.2), (2.6, -3.8), (2.0, -3.8), (2.3, -2.3), (1.4, -1.2), (-1.7, -1.0), (-2.2, -2.2), (-2.6, -3.8), (-3.2, -3.8)]
    m_ = p.s.mask(q); p.s.h += .32 * blur(m_.astype(np.float32), .06 * S); p.line(bez((-3.3, .8), (-4.4, .2), (-4.6, -1.6), n=8), [.3, .12], .3)
    # trowel
    T = lambda q: turn(q, 12.3, -5.6, 205); p.shape(T([(-2.1, 0), (2.1, 0), (0, -7.0)]), 1.2, 1.0, .8); p.cut(T([(0, -.4), (0, -5.4)]), .13, .3); p.line(T([(0, 0), (0, 1.8)]), .42, 1.2, 1.3); p.line(T([(0, 1.6), (0, 5.8)]), [.7, .95, .7], 1.6, 1.2)
    return p.done()

def sprig(S, lv):
    p = Pen(S, lv, 'green-fingers')
    def leaf(x, y, a, l, w, z):
        n = 24; mid = [(l * t, .10 * l * sin(pi * t)) for t in np.linspace(0, 1, n)]; q = [(u, v + w * sin(pi * min(1, (i / (n - 1)) ** .8)) * (1 - .25 * i / n)) for i, (u, v) in enumerate(mid)] + [(u, v - w * sin(pi * min(1, (i / (n - 1)) ** .8)) * (1 - .25 * i / n)) for i, (u, v) in list(enumerate(mid))[::-1]]
        p.shape(turn(q, x, y, a), z, 1.1, w * .9); p.cut(turn(mid, x, y, a), .15, .55)
        for t in (.2, .34, .48, .62, .76):
            for sg in (1, -1): u, v = l * t, .1 * l * sin(pi * t); p.cut(turn([(u, v), (u + l * .13, v + sg * w * .72 * sin(pi * t ** .8))], x, y, a), .10, .28)
    stem = bez((-3.4, -17.4), (-1.6, -10), (.6, -4), (.2, 3), (1.6, 8), n=16); p.line(stem, [.75, .55, .42], 1.2, .8)
    for b, w in ((bez((-.6, -8), (-4.5, -4.2), (-7.8, 1.6), (-8.0, 5.6), n=14), .42), (bez((.4, -4.6), (4.6, -2.4), (8.2, .6), (9.4, 4.0), n=14), .42)): p.line(b, [w, w * .7], 1.0, .7)
    for x, y, a, l, w, z in ((-2.0, -11.6, 152, 11.5, 2.5, .4), (-1.4, -10.4, 14, 12.4, 2.6, .4), (-4.6, -4.0, 176, 10.4, 2.3, .4), (4.8, -2.4, -22, 10.6, 2.3, .4), (.4, 1.2, 128, 6.8, 1.6, .3), (.4, .8, 48, 7.2, 1.6, .3), (-2.8, -14.4, -170, 7.5, 1.7, .3), (-2.4, -14.0, -14, 9.4, 1.8, .3), (-7.4, .6, 142, 6.4, 1.6, .3), (8.6, 1.8, 22, 6.2, 1.5, .3)): leaf(x, y, a, l, w, z)
    def flower(x, y, R_, z, rot):
        for i in range(5):
            a = rot + 72 * i; q = [(R_ * t, R_ * .50 * sin(pi * t ** 1.35) * (1 if t < .93 else .75)) for t in np.linspace(0, 1, 18)]; q = q + [(u, -v) for u, v in q[::-1]]
            m, d = p.shape(turn(q, x, y, a), z + (.12 if i % 2 else 0), 1.0, R_ * .3)
            for k in (-14, 0, 14): p.cut([(x + R_ * .25 * cos(rad(a)), y + R_ * .25 * sin(rad(a))), (x + R_ * .78 * cos(rad(a + k)), y + R_ * .78 * sin(rad(a + k)))], .1, .22)
        p.egg(x, y, R_ * .26, h=1.4, z=z + .4)
        for i in range(11): a = rad(i * 360 / 11); p.line([(x + R_ * .2 * cos(a), y + R_ * .2 * sin(a)), (x + R_ * .42 * cos(a), y + R_ * .42 * sin(a))], .09, .5, z + .9); p.egg(x + R_ * .44 * cos(a), y + R_ * .44 * sin(a), .24, h=.5)
    flower(1.8, 10.6, 6.0, 1.2, 90); flower(-8.4, 7.6, 4.2, 1.0, 70); flower(10.2, 6.6, 3.7, 1.0, 110)
    p.line(bez((-6.4, -1.8), (-10, -1.6), (-12.4, .6), n=10), .25, .7, .5); p.egg(-13.0, 1.4, 1.4, .95, 50, 1.3, .6, .3)
    return p.done()

MORE1 = {'master-builder': builder, 'great-feast': feast, 'road-maker': road, 'good-neighbour': hands, 'far-walker': boot, 'castle-secrets': castle, 'old-earth': amphora, 'green-fingers': sprig}
