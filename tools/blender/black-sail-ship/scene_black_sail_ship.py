"""The black-sailed ship under oars and sail. One loop = one stroke = 5.6 m of water. Thirty rowers and a helmsman come aboard for the pictures; they are not in the model."""
import math
import os
import random

import bpy
import numpy as np
import stage as G
from mathutils import Matrix, Vector
from sea import Drops, Water, ss
from stage import V

HERE = os.path.dirname(os.path.abspath(__file__))
LOOP, SPAN = 60, 5.6
N, GAP, C0, PX, PZ = 15, .74, .20, 1.47, .80
TIP, DIP = 4.60, -.36
SWEEP, DRIVE = .42, .42                                              # how far an oar leans at the ends of a stroke (metres a metre), and the share of it with the blade in the water
SHOTS = {"bow": 120, "oars": 96, "stern": 120}
VIEWS = {
    "hero": ((0, -.4, 4.2), 32, 38, 9, 45, (1200, 900), .22),
    "bow": ((0, -4, 4.6), 27, -14, 5, 45, (1000, 1000), .22),
    "side": ((0, 0, 4.9), 41, 90, 4, 60, (1200, 800), .22),
    "stern": ((0, 4, 4.6), 27, 158, 14, 45, (1000, 1000), .22),
    "white": ((-.05, 6.8, 1.6), 5.6, 38, 40, 40, (1200, 800), .22),
    "oars": ((1.6, -.6, .9), 9.5, 58, 14, 42, (1200, 800), .16),
    "eye": ((.2, -7.4, 1.7), 9.5, 42, 9, 42, (1200, 800), .22),
    "above": ((0, -.2, 0), 26, 90, 62, 45, (1200, 800), .22),
    "aft": ((0, 6.9, 1.9), 11, 128, 14, 42, (1200, 800), .22),
    "game": ((0, 0, 3), 70, 50, 24, 45, (1200, 800), .22),
}
for n, (az, el, d) in {"side": (90, 3, 37), "bow": (0, 4, 36), "stern": (180, 4, 36), "quarter": (52, 12, 30)}.items():      # out of the water with nobody aboard, as she is drawn
    VIEWS["dry-" + n] = ((0, 0, 5.4), d, az, el, 60 if n != "quarter" else 45, (1500, 1100) if n in ("side", "quarter") else (900, 1100), 0)
VIEWS["beside"] = ((5, -1, 3.0), 38, 22, 17, 45, (1400, 800), .22)                      # next to the Concordia, in the same light
YS = np.array([-8.6, -8.0, -7.5, -6.8, -5.9, -4.8, -3.2, 2.8, 4.4, 5.5, 6.3, 7.0])
WS = np.array([.05, .16, .42, .78, 1.12, 1.33, 1.42, 1.42, 1.33, 1.05, .60, .10])
OUT = 4.15


def stroke(t):
    """(sweep, lift): sweep +1 with the blades forward, -1 aft; lift 0 in the water, 1 high."""
    t %= 1
    if t < DRIVE:
        u = t / DRIVE
        return math.cos(math.pi * u), -.10 * math.sin(math.pi * u)
    u = (t - DRIVE) / (1 - DRIVE)
    return -math.cos(math.pi * u), math.sin(math.pi * u) ** .6


def turned(sg, s, l):
    """What one side's oars do, about the line of its ports."""
    return Matrix.Rotation(-(.17 if l > 0 else .06) * l * sg, 4, "Y") @ Matrix(((1, 0, 0, 0), (-sg * s * SWEEP, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))


def foam(x, y, t):
    ax = np.abs(x)
    out = ax - np.interp(y, YS, WS, left=0, right=0)
    k = np.where((y > -8.7) & (y < 7.1), .55 * np.exp(-np.clip(out, 0, None) / .13) * (out > -.3), 0)
    arm = np.abs(ax - .08 - (y + 8.8) * .26)
    k = np.maximum(k, np.where(y > -8.9, .85 * np.exp(-(arm / (.12 + .03 * (y + 8.8).clip(0))) ** 2) * np.exp(-(y + 8.8).clip(0) / 4.8), 0))
    k = np.maximum(k, np.where(y > 6.4, .38 * np.exp(-(ax / (.35 + (y - 6.4).clip(0) * .08)) ** 2) * np.exp(-(y - 6.4).clip(0) / 7), 0))
    k = np.maximum(k, np.where((x > .6) & (y > 7.9), .5 * np.exp(-((x - 1.4) / (.18 + (y - 7.9).clip(0) * .05)) ** 2) * np.exp(-(y - 7.9).clip(0) / 3), 0))     # behind the steering oar
    for old in (0, 1):                                               # each blade leaves a swirl that drifts astern
        a = (t % 1) + old
        if a < .10:
            continue
        s = ss(.10, .42, np.float64(a)) * math.exp(-max(0, a - .42) * 2.0)
        yy = (y - C0 - (a - .21) * SPAN) / GAP
        d = (yy - np.round(yy)) * GAP
        inside = (np.abs(np.round(yy)) <= 7)
        w = .15 + .12 * a
        k = np.maximum(k, .88 * s * inside * np.exp(-(d / w) ** 2) * np.exp(-((ax - OUT) / (.40 + .15 * a)) ** 4))
    return k


def lift(x, y, t):
    ax = np.abs(x)
    z = .15 * np.exp(-((ax - .10 - (y + 8.7) * .25) / .30) ** 2) * np.where(y > -9.0, np.exp(-(y + 8.7).clip(0) / 3.2), 0) * ss(-9.4, -8.6, y)
    q = (y - 7).clip(0)
    return z + .05 * np.exp(-q / 5) * np.sin(q * 2 * math.pi / 2.0 + 1) * np.exp(-(ax / 1.3) ** 2) * (q > 0)


class Rower:
    """One of the game's townsfolk, posed once a frame and copied to every bench he sits on."""

    def __init__(self, kind, k, spots):
        before = set(bpy.data.objects)
        self.p, self.k = G.Person(kind), k
        self.src = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        self.arm = self.p.arm
        self.copies = []
        for o in self.src:
            o.hide_render = True
            for loc, sg in spots:
                c = bpy.data.objects.new("rower", o.data)
                bpy.context.scene.collection.objects.link(c)
                c.matrix_world = Matrix.Translation(loc) @ Matrix.Diagonal((sg, 1, 1, 1))
                self.copies.append((c, o))
        self.old = []

    def pose(self, s, l):
        """Port side, his own bench at y = 0 of the ship; he faces the stern."""
        p = self.p
        p.start()
        lean = 7 + 21 * s                                            # reaches aft for the catch, lies back at the finish
        p.put("pelvis", Matrix.Rotation(math.radians(lean * .55), 3, "X"), V(0, .02, .815))
        for b, w in (("spine_01", .25), ("spine_02", .25), ("spine_03", .15)):
            p.turn(b, "X", lean * w)
        p.turn("neck_01", "X", -lean * .45)
        p.turn("Head", "X", -lean * .35)
        for sd, x in (("l", 1), ("r", -1)):
            p.leg_to(sd, V(x * .13, -.62, .40), V(x * .25, -.4, 1), -28)
        m = turned(1, s, l)
        d = V(TIP - PX, 0, DIP - PZ).normalized()
        a = V(-1.06, 0, 1.06 * (PZ - DIP) / (TIP - PX))
        for sd, q, x in (("l", .06, 1), ("r", .25, -1)):             # his left hand is the one by the gangway
            g = V(PX, .53, PZ) + (m @ (a + d * q))                   # the grip, from his bench
            h = V(X0 - g.x, -g.y, g.z)
            p.arm_to(sd, h + V(0, .085, .035), V(x * .9, .4, -.55), V(0, -1, .05), V(0, 0, -1), 62)
        p.apply()
        p.stand((0, 0, 0), 180)

    def spread(self):
        dg = bpy.context.evaluated_depsgraph_get()
        new = {}
        for o in self.src:
            e = o.evaluated_get(dg)
            me = bpy.data.meshes.new_from_object(e)
            me.transform(e.matrix_world)
            new[o] = me
        for c, o in self.copies:
            c.data = new[o]
        for me in self.old:
            bpy.data.meshes.remove(me)
        self.old = list(new.values())


X0 = .60                                                             # how far out from the middle a rower sits


def build(sc, shot=None):
    P, _ = G.load(os.path.join(HERE, "staged", "black-sail-ship.glb"))
    P["lid"].hide_render = True  # the game's own: it only keeps the sea out of the picture inside her
    if shot == "dry":
        return lambda sec: None
    if shot == "beside":
        _, new = G.load(os.path.join(HERE, "..", "vehicles-3", "staged", "concordia.glb"))
        for o in new:
            if o.parent is None:
                o.location.x += 12.5
                o.location.y += 2
    r = random.Random(30)
    water = Water(SPAN, foam, lift, near=(14, 22), centre=(0, 2.0))
    each = []
    for sg in (1, -1):
        for i in range(N):
            y = C0 + (i - 7) * GAP
            for _ in range(12):                                      # the catch
                each.append((r.uniform(0, .05), (sg * (OUT + r.uniform(-.3, .4)), y - 1.05, .02), (sg * r.uniform(-.2, .3), r.uniform(-.6, .4), r.uniform(.5, 1.4)), r.uniform(.008, .020)))
            for _ in range(9):                                       # water off the blades as they come out
                a = r.uniform(0, .30)
                s, l = stroke(DRIVE + a)
                each.append((DRIVE + a, (sg * (OUT + r.uniform(-.3, .4)), y - s * 1.1, max(.04, l * .5)), (0, r.uniform(-.6, .2), r.uniform(0, .3)), r.uniform(.007, .015)))
    for _ in range(90):
        sg = r.choice((1, -1))
        each.append((r.random(), (sg * r.uniform(.05, .25), r.uniform(-9.1, -8.2), .05), (sg * r.uniform(.3, 1.0), r.uniform(-.2, .5), r.uniform(.4, 1.3)), r.uniform(.008, .020)))
    drops = Drops(each, LOOP / 24)
    spots = [(V(sg * X0, C0 + (i - 7) * GAP - .53, 0), sg) for i in range(N) for sg in (1, -1)]
    kinds = ("peasant-man", "ranger-woman", "peasant-man-bearded", "ranger-man", "peasant-woman")
    r.shuffle(spots)
    crew = [Rower(k, i, spots[i::len(kinds)]) for i, k in enumerate(kinds)]
    helm = G.Person("ranger-man")
    for n in ("oars-left", "oars-right", "steer"):
        P[n]["at"] = tuple(P[n].location)
    at, axis = V(*P["steer"]["at"]), (P["steer-axis"].matrix_world.translation - V(*P["steer"]["at"])).normalized()
    tiller = V(.909, 6.227, 2.44) - axis * .16 - V(.40, 0, .035)     # where he holds it, at rest
    hx, hy, hz = P["helm"].matrix_world.translation

    def pose(sec):
        t = sec * 24 / LOOP
        s, l = stroke(t)
        for sg, side in ((1, "left"), (-1, "right")):
            o = P["oars-" + side]
            o.matrix_parent_inverse = Matrix.Translation(o["at"]) @ turned(sg, s, l) @ Matrix.Translation(-V(*o["at"]))
        for c in crew:
            c.pose(s, l)
        turn = math.radians(24) * math.sin(sec * 2 * math.pi / 5) if shot == "stern" else math.radians(6) * math.sin(sec * 2 * math.pi / 5)
        m = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, axis) @ Matrix.Translation(-at)
        P["steer"].matrix_parent_inverse = m
        P["sail-black"].rotation_euler.x = math.radians(1.3) * math.sin(sec * 2 * math.pi / 2.5)
        h = m @ tiller - V(hx, hy, hz)
        helm.start()
        helm.leg_to("l", V(.15, -.06, .09))
        helm.leg_to("r", V(-.13, .12, .09))
        helm.turn("Head", "Z", -6 * math.sin(sec * 1.1))
        helm.arm_to("l", h + V(.02, .09, .04), V(.8, .6, -.4), V(-.1, -1, 0), V(0, 0, -1), 60)
        helm.arm_to("r", V(-.27, .04, .90), V(-.6, .5, -.4), V(-.1, -.2, -1), V(1, 0, 0), 25)
        helm.apply()
        helm.stand((hx, hy, hz), 0)
        water.pose(t)
        drops.pose(t, SPAN / LOOP * 24 * .25)
        bpy.context.view_layer.update()
        for c in crew:
            c.spread()
    for n in ("oars-left", "oars-right", "steer"):
        P[n].parent = P["black-sail-ship"]
    pose.helm = [o for o in helm.arm.children_recursive if o.type == "MESH"]
    return pose


def camera(cam, shot, sec):
    u = sec * 24 / SHOTS[shot]
    if shot == "bow":
        G.aim(cam, (0, -.6, 4.0), 33 - 4 * u, 30 + 22 * u, 7 + 3 * u, 45)
    elif shot == "oars":
        G.aim(cam, (2.0, 1.4 - 2.8 * u, .9), 9.2, 62 + 10 * u, 17 - 4 * u, 42)
    else:
        G.aim(cam, (.55, 6.9, 1.2), 9.0 - .8 * u, 78 - 22 * u, 27 + 7 * u, 42)
