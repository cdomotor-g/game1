"""The Concordia at the oar on the open sea. One loop = one stroke = 9 m of water; every bank of a side swings together."""
import math
import os
import random

import numpy as np

import stage as G
from sea import Drops, Water, ss
from stage import V
from mathutils import Matrix

LOOP, SPAN = 60, 9.0
FRAMES = LOOP * 3
VIEWS = {
    "hero": ((0, -.4, 2.5), 31, -52, 13, 45, (1200, 800), .30),
    "side": ((0, 0, 3.6), 41, -90, 4, 60, (1200, 700), .30),
    "stern": ((0, 1.5, 2.6), 29, 145, 15, 45, (1200, 800), .30),
    "oars": ((-2.6, -.6, .9), 9.5, -58, 14, 42, (1200, 800), .12),
    "ram": ((0, -7.4, 1.2), 9.5, -38, 10, 42, (1200, 800), .30),
    "fan": ((0, 7.2, 3.1), 11, -122, 14, 42, (1200, 800), .30),
}
YS = np.array([-8.3, -7.5, -6.7, -5.7, -4.4, -2.4, 2.4, 4.4, 5.6, 6.6, 7.0])
WS = np.array([.06, .45, .85, 1.35, 1.75, 1.95, 1.95, 1.7, 1.2, .45, .10])
DRIVE = .42                                                          # share of the stroke with the blades in the water
OUT = (3.5, 4.0, 4.45)


def stroke(t):
    """(sweep, lift): sweep +1 with the blades forward, -1 aft; lift 0 in the water, 1 high."""
    t %= 1
    if t < DRIVE:
        u = t / DRIVE
        return math.cos(math.pi * u), -.10 * math.sin(math.pi * u)
    u = (t - DRIVE) / (1 - DRIVE)
    return -math.cos(math.pi * u), math.sin(math.pi * u) ** .6


def foam(x, y, t):
    ax = np.abs(x)
    out = ax - np.interp(y, YS, WS, left=0, right=0)
    k = np.where((y > -8.4) & (y < 7.1), .60 * np.exp(-np.clip(out, 0, None) / .15) * (out > -.3), 0)
    arm = np.abs(ax - .10 - (y + 8.6) * .30)
    k = np.maximum(k, np.where(y > -8.7, .9 * np.exp(-(arm / (.14 + .03 * (y + 8.6).clip(0))) ** 2) * np.exp(-(y + 8.6).clip(0) / 5.5), 0))
    k = np.maximum(k, np.where(y > 6.5, .55 * np.exp(-(ax / (.4 + (y - 6.5).clip(0) * .09)) ** 2) * np.exp(-(y - 6.5).clip(0) / 8), 0))
    age = (t % 1)                                                    # each blade leaves a swirl that drifts astern
    for old in (0, 1):
        a = age + old
        if a < .10:
            continue
        s = ss(.10, .42, np.float64(a)) * math.exp(-max(0, a - .42) * 2.3)
        yy = (y - (a - .30) * SPAN - .1) / .69
        d = (yy - np.round(yy)) * .69
        inside = ss(-5.6, -5.2, y - (a - .30) * SPAN) * (1 - ss(5.2, 5.6, y - (a - .30) * SPAN))
        w = .13 + .10 * a
        k = np.maximum(k, .85 * s * inside * np.exp(-(d / w) ** 2) * np.exp(-((ax - 4.05) / (.52 + .15 * a)) ** 4))
    return k


def lift(x, y, t):
    ax = np.abs(x)
    z = .20 * np.exp(-((ax - .14 - (y + 8.4) * .28) / .34) ** 2) * np.where(y > -8.8, np.exp(-(y + 8.4).clip(0) / 3.6), 0) * ss(-9.2, -8.4, y)
    q = (y - 7).clip(0)
    return z + .07 * np.exp(-q / 6) * np.sin(q * 2 * math.pi / 2.2 + 1) * np.exp(-(ax / 1.6) ** 2) * (q > 0)


def build(sc):
    P, _ = G.load(os.path.join(G.HERE, "staged", "concordia.glb"))
    r = random.Random(18)
    water = Water(SPAN, foam, lift, near=(14, 22), centre=(0, 2.0))
    each = []
    for sg in (1, -1):
        for k in range(3):
            for i in range(14):
                y = (i - 6.5) * .69 + (k - 1) * .23
                for _ in range(9):                                   # the catch
                    each.append(((r.uniform(0, .05)) % 1, (sg * (OUT[k] + r.uniform(-.25, .25)), y - 1.15, .02), (sg * r.uniform(-.2, .3), r.uniform(-.7, .4), r.uniform(.6, 1.5)), r.uniform(.008, .022)))
                for _ in range(7):                                   # water off the blades as they come out
                    a = r.uniform(0, .30)
                    s, l = stroke(DRIVE + a)
                    each.append((DRIVE + a, (sg * (OUT[k] + r.uniform(-.25, .25)), y - s * 1.15, max(.04, l * .75)), (0, r.uniform(-.8, .2), r.uniform(0, .3)), r.uniform(.007, .016)))
    for _ in range(160):
        sg = r.choice((1, -1))
        each.append((r.random(), (sg * r.uniform(.05, .3), r.uniform(-9.3, -8.1), .06), (sg * r.uniform(.4, 1.3), r.uniform(-.2, .6), r.uniform(.6, 1.8)), r.uniform(.010, .026)))
    drops = Drops(each, LOOP / 24)
    who = []
    for kind, loc, turn in (("ranger-man", (.0, 5.75, 1.13), 0), ("peasant-man", (0, 4.28, .93), 0), ("ranger-woman", (-.75, -4.3, .92), 20)):
        p = G.Person(kind)
        p.start()
        p.leg_to("l", V(.13, .02, .09))
        p.leg_to("r", V(-.13, .04, .09))
        who.append((p, loc, turn))

    def pose(t):
        s, l = stroke(t)
        for sg, side in ((1, "left"), (-1, "right")):
            for k in range(3):
                o = P["oars-%s-%d" % (side, k + 1)]
                a = -(.27 if l > 0 else .10) * l * sg
                m = Matrix.Rotation(a, 4, "Y") @ Matrix(((1, 0, 0, 0), (-sg * s * .50, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
                o.matrix_parent_inverse = Matrix.Translation(o["at"]) @ m @ Matrix.Translation(-V(*o["at"]))      # the one place Blender keeps a lean as it is
        for n in ("steer-left", "steer-right"):
            P[n].rotation_euler.z = math.radians(3) * math.sin(t * math.pi / 2)
        for i, (p, loc, turn) in enumerate(who):
            p.start()
            p.leg_to("l", V(.13, .02, .09))
            p.leg_to("r", V(-.13, .04, .09))
            if i == 0:                                               # the captain, one arm out ahead
                p.arm_to("l", V(.20, -.50, 1.42), V(.6, .4, -.5), V(0, -1, .1), V(-.3, 0, -1), 10)
                p.arm_to("r", V(-.24, .02, .92), V(-.6, .5, -.4), V(-.2, -.2, -1), V(1, 0, 0), 40)
            elif i == 1:                                             # the drummer: down with the catch, and once more at the finish
                for sd, q, at in (("l", 1, 0), ("r", -1, DRIVE)):
                    u = ((t - at + .5) % 1) - .5
                    h = min(1, abs(u) / .16)
                    p.arm_to(sd, V(q * .16, -.42, .80 + .34 * h), V(q * .7, .5, -.4), V(-q * .1, -1, -.15), V(0, .1, -1), 60)
            else:
                p.arm_to("l", V(.26, -.06, .90), V(.6, .5, -.4), V(.1, -.3, -1), V(-1, 0, 0), 30)
                p.arm_to("r", V(-.30, -.30, 1.20), V(-.6, .4, -.5), V(0, -.4, .9), V(1, 0, 0), 70)
            p.apply()
            p.stand(loc, turn)
        water.pose(t)
        drops.pose(t, SPAN / LOOP * 24 * .25)
    for n in list(P):
        if n.startswith("oars"):
            P[n]["at"] = tuple(P[n].location)
            P[n].parent = P["concordia"]
    return pose


def camera(cam, u):
    G.aim(cam, (0, -.4, 2.3), 30 - 5 * math.sin(math.pi * u), -76 + 48 * u, 9 + 7 * math.sin(math.pi * u), 45)
