"""Drebbel's Folly at sea, in three shots: rowing on the surface, going down on her tubes, and rowed along under the water. One stroke = 2.5 s = 4 m."""
import math
import os
import random

import numpy as np

import depths as D
from depths import G, Matrix, V, ease, ss

FPS, LOOP, SPAN = 24, 60, 4.0
DRIVE = .45
SHOTS = {"row": 144, "sink": 132, "under": 168}                       # frames
SUNK = 3.35                                                            # metres she goes down by
TUBE, CORK = .7245, 2.56                                               # the tubes, drawn down; where a cork floats
VIEWS = {
    "hero": ("row", .2, ((0, -.2, .75), 15.5, 40, 13, 45, (1200, 800))),
    "side": ("row", .2, ((0, 0, .9), 21, 90, 4, 60, (1200, 800))),
    "stern": ("row", .2, ((0, .6, .8), 13.5, 138, 17, 45, (1200, 800))),
    "sleeves": ("row", .55, ((1.5, -.6, .55), 5.6, 62, 16, 45, (1200, 800))),
    "sunk": ("sink", 4.9, ((0, -1.2, .2), 9.5, 38, 14, 45, (1200, 800))),
    "under": ("under", 3.1, ((0, -.3, -2.6), 12.5, 46, -7, 40, (1200, 800))),
}


def stroke(t):
    """(sweep, lift): sweep +1 with the blades forward, -1 aft; lift 0 in the water, 1 high."""
    t %= 1
    if t < DRIVE:
        u = t / DRIVE
        return math.cos(math.pi * u), -.08 * math.sin(math.pi * u)
    u = (t - DRIVE) / (1 - DRIVE)
    return -math.cos(math.pi * u), math.sin(math.pi * u) ** .65


class Sub:
    def __init__(self):
        self.P, _ = G.load(os.path.join(D.HERE, "staged", "drebbels-folly.glb"))
        self.b = self.P["drebbels-folly"]
        D.hold(self.P, self.b)
        self.at = {n: V(*self.P[n].location) for n in ("oars-left", "oars-right", "floats")}

    def pose(self, t, depth, pitch=0.0, roll=0.0, high=.66, hatch=0.0):
        """t in strokes. high: how far the oars lift, in radians."""
        P, b = self.P, self.b
        b.location.z = -depth
        b.rotation_euler = (pitch, roll, 0)
        s, l = stroke(t)
        for sg, n in ((1, "oars-left"), (-1, "oars-right")):
            lean = Matrix(((1, 0, 0, 0), (-s * .30 * .55 * sg, 1, s * .30 * .835, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
            m = Matrix.Rotation(-high * l * sg, 4, "Y") @ lean
            P[n].matrix_parent_inverse = Matrix.Translation(self.at[n]) @ m @ Matrix.Translation(-self.at[n])
        up = max(0.0, depth - CORK + .02)                               # the corks stay on the water while she goes on down
        P["floats"].location.z = self.at["floats"].z + up
        P["tubes"].scale.z = 1 + up / TUBE
        P["rudder"].rotation_euler.z = math.radians(5) * math.sin(t * 1.3)
        P["hatch"].rotation_euler.x = -math.radians(hatch)
        self.s, self.l = s, l


def build(sc, shot):
    S = Sub()
    r = random.Random(22)
    if shot == "under":
        sea = D.Below(sc, 6.6, far=21, dim=.9)
        each = []
        for k in range(8):                                               # a puff off every blade as it comes round
            for sg in (1, -1):
                for i in range(6):
                    for _ in range(4):
                        each.append((k * LOOP / FPS - 1.6 + DRIVE * LOOP / FPS * r.uniform(.6, 1.1), (sg * r.uniform(1.9, 2.4), (i - 2.5) * .87 + .5 + r.uniform(-.15, .15), r.uniform(-.8, -.3)), r.uniform(.012, .034)))
        for i in range(110):
            each.append((r.uniform(-4, 7), (r.uniform(-.8, .8), r.uniform(-3, 3), r.uniform(1.0, 1.9)), r.uniform(.008, .022)))
        bub = D.Bubbles(each)

        def pose(sec):
            t = sec * FPS / LOOP
            S.pose(t, SUNK, .010 * math.sin(sec * 1.1), .02 * math.sin(sec * .8), .42)
            sea.pose(sec * SPAN * FPS / LOOP, sec, (3.6 - .25 * sec, -3.4 + .35 * sec, -3.4))
            bub.pose(sec, SPAN * FPS / LOOP * .85, -SUNK)
        return pose
    out = D.Outline(S.b, -5, 5, 2.6)
    st = {"d": 0.0}

    def foam(x, y, t):
        d = st["d"]
        ax = np.abs(x)
        k = out.foam(x, y, d)
        on = 1 - ease(.8, 2.2, d)
        a0 = -4.3 + .5 * min(d, 1.6)
        arm = np.abs(ax - .08 - (y - a0) * .32)
        k = np.maximum(k, on * np.where(y > a0 - .1, .82 * np.exp(-(arm / (.09 + .03 * (y - a0).clip(0))) ** 2) * np.exp(-(y - a0).clip(0) / 2.6), 0))
        k = np.maximum(k, on * np.where(y > 4.1, .55 * np.exp(-(ax / (.22 + (y - 4.1).clip(0) * .08)) ** 2) * np.exp(-(y - 4.1).clip(0) / 5), 0))
        boil = ease(1.2, 2.3, d) * (1 - ease(3.0, 3.35, d) * .92)
        if boil > .01:
            k = np.maximum(k, boil * .62 * np.exp(-(ax / 1.1) ** 2 - ((y - 1.0) / 3.2) ** 4))
        for sg, yy in ((1, -2.27), (-1, -2.27)):                         # the two tubes cut the water too
            c = d > 2.2
            if c:
                dx, dy = x - sg * .20, y - yy
                k = np.maximum(k, .75 * np.exp(-(np.hypot(dx, dy) - .12).clip(0) / .09))
                k = np.maximum(k, np.where(dy > 0, .62 * np.exp(-((np.abs(dx) - dy * .22) / .07) ** 2) * np.exp(-dy / 1.0), 0))
        age = t % 1                                                      # each blade leaves a swirl that drifts astern
        wet = 1 - ease(.5, 1.3, d)
        for old in (0, 1):
            a = age + old
            if a < .10 or wet < .02:
                continue
            s = float(ss(.10, .42, np.float64(a))) * math.exp(-max(0, a - .42) * 2.4)
            yy = y - (a - .30) * SPAN - .05
            q = (yy / .87 + .5)
            dd = (q - np.round(q)) * .87
            inside = ss(-2.8, -2.5, yy) * (1 - ss(2.5, 2.8, yy))
            k = np.maximum(k, wet * .88 * s * inside * np.exp(-(dd / (.12 + .09 * a)) ** 2) * np.exp(-((ax - 2.22) / (.26 + .14 * a)) ** 4))
        return k

    def lift(x, y, t):
        ax, on = np.abs(x), 1 - ease(.8, 2.2, st["d"])
        z = .11 * np.exp(-((ax - .10 - (y + 4.3) * .30) / .24) ** 2) * np.where(y > -4.7, np.exp(-(y + 4.3).clip(0) / 1.9), 0) * ss(-4.8, -4.3, y)
        return on * z

    water = D.Water(SPAN, foam, lift, wave=.045, near=(9, 13), centre=(0, 1.0))
    each = []
    for sg in (1, -1):
        for i in range(6):
            y = (i - 2.5) * .87
            for _ in range(11):                                          # the catch
                each.append((r.uniform(0, .05), (sg * (2.22 + r.uniform(-.15, .15)), y - .46, .02), (sg * r.uniform(-.2, .3), r.uniform(-.5, .3), r.uniform(.5, 1.3)), r.uniform(.006, .017)))
            for _ in range(16):                                          # water off the blades as they come over
                a = r.uniform(.02, .42)
                s, l = stroke(DRIVE + a)
                each.append((DRIVE + a, (sg * (2.55 + r.uniform(-.18, .15)), y - s * .48 + r.uniform(-.1, .1), max(.03, l * .28)), (0, r.uniform(-.5, .2), r.uniform(0, .2)), r.uniform(.005, .012)))
    drops = D.Drops(each, LOOP / FPS)
    who = G.Person("peasant-man")
    who.arm.parent = S.b
    D.seen_from_above(water)

    def pose(sec):
        t = sec * FPS / LOOP
        if shot == "row":
            d, down, lid = 0.0, 0.0, 108
        else:
            down = ease(.0, 1.0, sec)
            lid = 108 * (1 - ease(.7, 1.5, sec))
            d = SUNK * ease(1.3, 4.9, sec)
        st["d"] = d
        S.pose(t, d + .012 * math.sin(sec * 2.1), .010 * math.sin(sec * 1.7) + .03 * math.sin(math.pi * ease(1.3, 4.9, sec)) * (shot == "sink"), .014 * math.sin(sec * 1.3), .66 if d < 1 else .42, lid)
        D.arm_wave(who, sec)
        who.stand(V(0, -1.40, .98 - 1.35 * down), 0)
        who.arm.hide_render = False
        for o in who.arm.children:
            o.hide_render = down > .98
        water.pose(t)
        drops.ob.hide_render = d > .35
        drops.pose(t, SPAN / LOOP * FPS * .25)
    return pose


def camera(cam, shot, sec):
    u = sec * FPS / SHOTS[shot]
    if shot == "row":
        G.aim(cam, (0, -.2, .8), 14.5 - 1.5 * math.sin(math.pi * u), 88 - 62 * u, 7 + 9 * math.sin(math.pi * u * .8), 45)
    elif shot == "sink":
        G.aim(cam, (.4 * u, -.6 - 1.4 * u, .75 - .75 * u), 13.0 - 3.6 * ease(.2, 1, u), 30 + 16 * u, 14 - 2 * u, 45)
    else:
        G.aim(cam, (0, .1 - .4 * u, -2.35), 14.6 - 3.2 * math.sin(math.pi * u * .9), 112 - 82 * u, -9 + 14 * u, 40)
