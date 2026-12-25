"""The Reed Duchess steaming up a river between reed beds. One loop = one turn of the wheels = 8 m of river."""
import math
import os
import random

import numpy as np

import stage as G
from sea import Drops, Water, ss
from stage import V

LOOP, SPAN = 72, 8.0
FRAMES = LOOP * 3
VIEWS = {
    "hero": ((.1, .1, 1.95), 22.5, -47, 15, 45, (1200, 800), .3),
    "side": ((0, .2, 2.1), 30, -90, 4, 60, (1200, 700), .3),
    "stern": ((0, .6, 1.8), 21, 142, 17, 45, (1200, 800), .3),
    "wheel": ((-2.4, .9, 1.0), 7.6, -72, 12, 42, (1200, 800), .3),
    "bow": ((0, -3.6, 1.7), 10.5, -32, 22, 42, (1200, 800), .3),
}
PY, X0, X1 = .40, 1.86, 2.86
YS = np.array([-7.0, -6.4, -5.5, -4.2, -2.6, -.8, 2.4, 4.4, 5.8, 6.6, 7.0])
WS = np.array([.05, .33, .72, 1.12, 1.46, 1.60, 1.60, 1.42, .92, .40, .10])


def foam(x, y, t):
    ax = np.abs(x)
    hull = np.interp(y, YS, WS, left=0, right=0)
    out = ax - hull
    k = np.where((y > -7.1) & (y < 7.0), .62 * np.exp(-np.clip(out, 0, None) / .16) * (out > -.3), 0)                     # along her side
    arm = np.abs(ax - .10 - (y + 6.9) * .34)                                                                             # the bow wave, a V
    k = np.maximum(k, np.where(y > -7.0, .78 * np.exp(-(arm / (.12 + .03 * (y + 7).clip(0))) ** 2) * np.exp(-(y + 7).clip(0) / 5.5), 0))
    mid = (X0 + X1) / 2 + (y - PY).clip(0) * .035
    wide = .55 + (y - PY).clip(0) * .055
    k = np.maximum(k, np.where(y > PY + .2, 1.0 * np.exp(-(np.abs(ax - mid) / wide) ** 4) * np.exp(-((y - PY - 1.0).clip(0)) / 11), 0))   # what the wheels churn up
    k = np.maximum(k, .75 * np.exp(-((ax - (X0 + X1) / 2) / .6) ** 4) * np.exp(-((y - PY + 1.2) / .35) ** 2))
    k = np.maximum(k, np.where(y > 6.2, .55 * np.exp(-(ax / (.5 + (y - 6.5).clip(0) * .1)) ** 2) * np.exp(-(y - 6.5).clip(0) / 7), 0))
    return k


def lift(x, y, t):
    ax = np.abs(x)
    z = .16 * np.exp(-((ax - .12 - (y + 6.9) * .30) / .30) ** 2) * np.where(y > -7.2, np.exp(-(y + 7).clip(0) / 3.5), 0) * ss(-7.3, -6.6, y)
    ch = np.exp(-((ax - 2.36) / .62) ** 4)
    z = z + ch * (.13 * np.exp(-((y - PY - 2.0) / .55) ** 2) - .10 * np.exp(-((y - PY) / .8) ** 2))
    q = (y - PY - 2.4).clip(0)
    z = z + ch * .07 * np.exp(-q / 5) * np.sin(q * 2 * math.pi / 1.6 + 1.2) * (q > 0)
    return z


def reeds(r, n, x0, x1, step, shore=-.05):
    """Reed blades and bulrush heads, in clumps."""
    vs, fs, hs, hf = [], [], [], []
    for _ in range(n):
        cx, cy, cn = r.uniform(x0, x1), r.uniform(0, step), r.randint(14, 26)
        for _ in range(cn):
            x, y, h = cx + r.gauss(0, .45), cy + r.gauss(0, .55), r.uniform(1.2, 2.5)
            a, w, l = r.random() * 6.28, .035, r.uniform(.05, .35)
            dx, dy = math.cos(a), math.sin(a)
            for k in range(-2, 3):
                o = len(vs)
                yy = y + k * step
                vs += [(x - dy * w, yy + dx * w, shore), (x + dy * w, yy - dx * w, shore), (x + dy * w * .7 + dx * l * .3, yy - dx * w * .7 + dy * l * .3, shore + h * .6), (x - dy * w * .7 + dx * l * .3, yy + dx * w * .7 + dy * l * .3, shore + h * .6), (x + dx * l, yy + dy * l, shore + h)]
                fs += [(o, o + 1, o + 2, o + 3), (o + 3, o + 2, o + 4)]
                if h > 2.2:
                    hs.append(((x + dx * l * .85, yy + dy * l * .85, shore + h * .97), (.10, .10, .34), a))
    return vs, fs, hs


def build(sc):
    P, _ = G.load(os.path.join(G.HERE, "staged", "reed-duchess.glb"))
    P["cargo-half"].hide_render = True
    r = random.Random(8)
    step, move = SPAN * 3, []
    for sg, x in ((1, 15.0), (-1, 34.0)):                           # the far bank close by, the near one well behind the camera
        vs, fs, hs = reeds(r, 46, x - .9, x + 1.9, step)
        flip = lambda q: (q[0] * sg, *q[1:])
        move.append(G.mesh("reeds", [flip(q) for q in vs], fs, G.matt("reed", (.27, .33, .12))))
        move.append(G.boxes("rushes", [(flip(c), s, a) for c, s, a in hs], G.matt("rush", (.20, .10, .05))))
        ys = np.linspace(-3 * step, 3 * step, 6 * 24 + 1)
        w = [.55 * math.sin(2 * math.pi * y / step + 1) + .35 * math.sin(2 * math.pi * y * 3 / step) for y in ys]
        prof = [(-.3, -.5), (.9, .12), (3.2, .75), (9, 1.3), (60, 2.4)]
        gv = [(sg * (x + dx + q * .8), y, z) for y, q in zip(ys, w) for dx, z in prof]
        n = len(prof)
        gf = [(i * n + j, i * n + j + 1, i * n + n + j + 1, i * n + n + j) for i in range(len(ys) - 1) for j in range(n - 1)]
        move.append(G.mesh("bank", gv, gf, G.matt("bank", (.21, .27, .10)), True))
        bush = []
        for _ in range(26):
            y, d, s = r.uniform(0, step), r.uniform(4, 16), r.uniform(.7, 1.7)
            for _ in range(7):
                bush += [((sg * (x + d + r.gauss(0, s * .4)), y + k * step + r.gauss(0, .0), 1.0 + d * .04 + r.uniform(0, s * .8)), s) for k in (0,)]
        ico = [(0, 0, 1), (.894, 0, .447), (.276, .851, .447), (-.724, .526, .447), (-.724, -.526, .447), (.276, -.851, .447), (.724, .526, -.447), (-.276, .851, -.447), (-.894, 0, -.447), (-.276, -.851, -.447), (.724, -.526, -.447), (0, 0, -1)]
        icf = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 1), (1, 6, 2), (2, 7, 3), (3, 8, 4), (4, 9, 5), (5, 10, 1), (1, 10, 6), (2, 6, 7), (3, 7, 8), (4, 8, 9), (5, 9, 10), (6, 11, 7), (7, 11, 8), (8, 11, 9), (9, 11, 10), (10, 11, 6)]
        bv, bf = [], []
        for (cx, cy, cz), s in bush:
            jx, jy, q = r.gauss(0, s * .3), r.gauss(0, s * .5), s * r.uniform(.45, .7)
            for k in range(-2, 3):
                o = len(bv)
                bv += [(cx + jx + a * q, cy + jy + k * step + b * q, cz + c * q * .9) for a, b, c in ico]
                bf += [tuple(o + i for i in f) for f in icf]
        move.append(G.mesh("bush", bv, bf, G.matt("bush", (.13, .20, .07))))
    water = Water(SPAN, foam, lift, near=(13, 20), centre=(0, 2.5))
    each = []
    for sg in (1, -1):
        for k in range(14):
            b = (k / 14 + (0 if sg > 0 else 1 / 28)) % 1
            for _ in range(48):                                     # thrown off each board as it leaves the water
                a = r.uniform(.05, .75)
                sp = r.uniform(1.0, 2.9)
                each.append(((b + a / 14 * 1.4) % 1, (sg * r.uniform(X0, X1), PY + 1.10 + a * .35, .02 + a * .55), (sg * r.uniform(-.2, .5), sp * r.uniform(.35, 1.0), sp * r.uniform(.6, 1.0)), r.uniform(.010, .030)))
            for _ in range(12):                                      # and a splash where it goes in
                each.append(((b + r.uniform(0, .05)) % 1, (sg * r.uniform(X0, X1 + .1), PY - 1.2, .02), (sg * r.uniform(0, .8), r.uniform(-1.4, .1), r.uniform(.7, 1.6)), r.uniform(.010, .026)))
    for _ in range(90):                                             # spray at her stem
        sg = r.choice((1, -1))
        each.append((r.random(), (sg * .08, r.uniform(-6.95, -6.5), .05), (sg * r.uniform(.4, 1.1), r.uniform(-.2, .5), r.uniform(.5, 1.4)), r.uniform(.010, .024)))
    drops = Drops(each, LOOP / 24)
    hand = G.Person("peasant-man")
    look = G.Person("peasant-woman")
    for p, loc, turn in ((hand, (-1.02, -2.62, .66), 30), (look, (-1.02, 5.62, .74), -110)):
        p.start()
        p.leg_to("l", V(.12, .02, .09))
        p.leg_to("r", V(-.12, .04, .09))
        if p is hand:                                               # one hand up on the cabin, looking ahead
            p.arm_to("l", V(.30, -.10, .98), V(.6, .6, -.4), V(.1, -.4, -1), V(-1, 0, 0), 30)
            p.arm_to("r", V(-.27, -.05, .92), V(-.6, .6, -.4), V(-.1, -.3, -1), V(1, 0, 0), 30)
        else:                                                       # hands on the rail
            p.arm_to("l", V(.22, -.42, 1.10), V(.6, .5, -.5), V(0, -1, -.2), V(0, .2, -1), 40)
            p.arm_to("r", V(-.22, -.42, 1.10), V(-.6, .5, -.5), V(0, -1, -.2), V(0, .2, -1), 40)
        p.apply()
        p.stand(loc, turn)

    def pose(t):
        w = t * 2 * math.pi
        P["paddle-left"].rotation_euler.x = P["paddle-right"].rotation_euler.x = w
        P["rudder"].rotation_euler.z = math.radians(5) * math.sin(w / 3)
        for o in move:
            o.location.y = (t * SPAN) % step
        water.pose(t)
        drops.pose(t, SPAN / LOOP * 24 * .25)
        look.turn("Head", "Z", 0)
    return pose


def camera(cam, u):
    G.aim(cam, (-.3, .3, 1.75), 21.5 - 2.5 * math.sin(math.pi * u), -72 + 42 * u, 11 + 4 * math.sin(math.pi * u), 45)
