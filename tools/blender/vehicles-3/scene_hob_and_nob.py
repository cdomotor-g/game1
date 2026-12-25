"""Hob and Nob rolling along the town's railway, two townsfolk pumping. One loop = one pump = two turns of the wheels = 3.14 m."""
import math
import os
import random

import stage as G
from stage import V

LOOP = 32                                       # frames a pump, at 24 a second
FRAMES = 32 * 6
VIEWS = {
    "hero": ((0, 0, 1.02), 6.6, -48, 17, 45, (1200, 800), .12),
    "side": ((0, 0, 1.0), 9.5, 90, 3, 60, (1200, 700), .12),
    "front": ((0, 0, 1.0), 8.0, 0, 5, 60, (800, 800), .12),
    "rear": ((0, 0, .95), 6.4, 138, 16, 45, (1200, 800), .45),
    "works": ((.1, .42, .36), 2.3, 62, -4, 40, (1200, 800), .3),
    "deck": ((0, 0, .85), 3.4, -52, 38, 42, (1200, 800), .12),
}
PIN, ARM, CR, THROW, R = (0, 1.65), .345, (.32, .33), .118, .25
LEN = math.hypot(PIN[1] - CR[1], PIN[0] + ARM - CR[0] - THROW)


def linkage(t):
    """Crank angle -> the beam's angle and the rod's, all about X (radians)."""
    q = (CR[0] + THROW * math.cos(t), CR[1] + THROW * math.sin(t))
    lo, hi = -.6, .6
    f = lambda a: math.hypot(PIN[0] + ARM * math.cos(a) - q[0], PIN[1] + ARM * math.sin(a) - q[1]) - LEN
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(m) < 0 else (lo, m)
    p = (PIN[0] + ARM * math.cos(lo), PIN[1] + ARM * math.sin(lo))
    ang = lambda a, b: math.atan2(b[1] - a[1], b[0] - a[0])
    return lo, ang(p, q) - ang((PIN[0] + ARM, PIN[1]), (CR[0] + THROW, CR[1]))


def pump(p, h, foot):
    """One person at a bar h metres above the deck: arms, a bow from the hips and a bend of the knees."""
    u = max(0, min(1, (h - .68) / .64))
    k = 1 - u
    p.start()
    p.put("pelvis", G.Matrix.Rotation(math.radians(6 + 30 * k), 3, "X"), V(0, .13 + .17 * k, .93 - .20 * k))
    for b, d in (("spine_01", 5), ("spine_02", 6), ("spine_03", 4)):
        p.turn(b, "X", d * k + 1)
    p.turn("neck_01", "X", -10 - 16 * k)
    p.turn("Head", "X", -4 - 12 * k)
    p.leg_to("l", V(.13, .06 + foot, .09))
    p.leg_to("r", V(-.13, .06 - foot, .09))
    for sd, x in (("l", 1), ("r", -1)):
        p.turn("clavicle_" + sd, "Z", -10 * x)
        p.arm_to(sd, V(x * .20, -.07 + .035, h + .075), V(x * .9, .35, -.5), V(0, -.80, -.38), V(0, .38, -.80), 58)
    p.apply()


def build(sc):
    P, _ = G.load(os.path.join(G.HERE, "staged", "hob-and-nob.glb"))
    # the line: ballast, sleepers and rails, and a meadow that repeats with every pump
    step = 2 * 2 * math.pi * R
    G.ground(-.42, (.30, .33, .17))
    iron, wood, stone = G.matt("rail", (.30, .27, .25)), G.matt("sleeper", (.20, .145, .10)), G.matt("ballast", (.36, .33, .29))
    G.boxes("rails", [((s * .7475, 0, -.055), (.06, 160, .11), 0) for s in (1, -1)] + [((s * .7475, 0, -.115), (.13, 160, .02), 0) for s in (1, -1)], iron)
    move = [G.boxes("sleepers", [((0, k * step / 5, -.17), (2.5, .22, .11), 0) for k in range(-60, 61)], wood)]
    bed = G.mesh("bed", [(-2.1, -80, -.42), (-1.45, -80, -.17), (1.45, -80, -.17), (2.1, -80, -.42), (-2.1, 80, -.42), (-1.45, 80, -.17), (1.45, 80, -.17), (2.1, 80, -.42)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], stone)
    r = random.Random(3)
    one = [((r.uniform(-1.9, 1.9), r.uniform(0, step), 0), r.uniform(.03, .075), r.random() * 3) for _ in range(420)]
    z = lambda x: -.17 if abs(x) < 1.45 else -.17 - (abs(x) - 1.45) * .385
    move.append(G.boxes("stones", [((x, y + k * step, z(x)), (s, s * .8, s * .7), a) for (x, y, _), s, a in one for k in range(-6, 7)], stone))
    grass = [((s * r.uniform(2.1, 14), r.uniform(0, step), 0), r.uniform(.10, .30), r.random() * 3) for _ in range(150) for s in (1, -1)]
    vs, fs = [], []
    for (x, y, _), h, a0 in grass:
        for k in range(-7, 8):
            for b in range(4):
                n, a = len(vs), a0 + b * 1.7
                dx, dy = math.cos(a) * .02, math.sin(a) * .02
                vs += [(x - dx + b * .03, y + k * step - dy, -.42), (x + dx + b * .03, y + k * step + dy, -.42), (x + b * .03 + dy * 4, y + k * step + dx * 4, -.42 + h)]
                fs.append((n, n + 1, n + 2))
    move.append(G.mesh("grass", vs, fs, G.matt("grass", (.24, .32, .11))))
    crew = [(G.Person("peasant-man"), -1, .13), (G.Person("peasant-woman"), 1, -.13)]

    def pose(t):
        w = t * 4 * math.pi
        c = -t * 2 * math.pi + math.pi / 2
        beam, rod = linkage(c)
        P["wheels-front"].rotation_euler.x = P["wheels-rear"].rotation_euler.x = w
        P["crank"].rotation_euler.x = P["gear"].rotation_euler.x = c
        P["beam"].rotation_euler.x = beam
        P["rod"].rotation_euler.x = rod
        P["bell"].rotation_euler.x = math.radians(9) * math.sin(4 * math.pi * t)
        for o in move:
            o.location.y = (t % 1.0) * step
        for p, s, f in crew:
            y, zz = s * .95 * math.cos(beam), PIN[1] + s * .95 * math.sin(beam)
            p.stand((0, s * 1.02 + (y - s * .95), .65), 0 if s > 0 else 180)
            pump(p, zz - .65, f)
    return pose


def camera(cam, u):
    G.aim(cam, (0, 0, 1.0), 7.4 - .8 * math.sin(math.pi * u), -62 + 70 * u if False else -70 + 45 * u, 13 + 4 * math.sin(math.pi * u), 45)
