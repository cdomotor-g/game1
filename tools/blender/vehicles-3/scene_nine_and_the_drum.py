"""Nine and the Drum: ten huskies at a gallop, the sled behind them, over the snow. One loop = one bound of the dogs = 2.4 m; the film is fourteen bounds, 33.6 m of country."""
import math
import os
import random

import bpy
import numpy as np
from mathutils.kdtree import KDTree

import stage as G
from sea import Drops, lattice, noise, ss
from stage import V

DOG = os.path.join(G.ROOT, "docs", "world", "models", "animals", "husky.glb")
LOOP, BOUND, SCALE = 14, 2.4, .27
FRAMES = LOOP * 14
LAND = BOUND * 14
VIEWS = {
    "hero": ((0, -4.5, .5), 16.0, -58, 14, 45, (1200, 700), .25),
    "side": ((0, -4.2, 1.0), 23, -90, 4, 60, (1200, 600), .25),
    "stern": ((0, -.6, .75), 7.6, 146, 17, 42, (1200, 800), .25),
    "sled": ((0, -.1, .72), 5.6, -52, 16, 42, (1200, 800), .25),
    "team": ((0, -7.4, .45), 6.6, -33, 15, 40, (1200, 800), .6),
}
TRACE = V(0, -1.375, .40)
TEAM = [(0, -9.75, 0, 0)] + [(sg * .42, y, 0, ph) for y, a, b in ((-8.05, 3, 9), (-6.45, 7, 1), (-4.85, 11, 5), (-3.25, 2, 8)) for sg, ph in ((1, a), (-1, b))] + [(-1.75, -5.9, -5, 6)]
COATS = [((.40, .37, .33), (.86, .84, .78)), ((.085, .085, .09), (.80, .78, .72)), ((.26, .17, .10), (.82, .74, .62)), ((.20, .205, .22), (.82, .81, .78)), ((.33, .23, .14), (.85, .79, .68)),
         ((.13, .13, .14), (.72, .70, .66)), ((.46, .43, .39), (.88, .87, .84)), ((.16, .11, .08), (.80, .72, .60)), ((.23, .235, .25), (.84, .83, .80)), ((.60, .56, .49), (.90, .88, .83))]


class Dog:
    """One husky in its harness: the gallop is read out of the file once and played from any frame of the bound."""

    def __init__(self, coat):
        _, new = G.load(DOG)
        self.arm = next(o for o in new if o.type == "ARMATURE")
        self.body = next(o for o in new if o.type == "MESH" and o.find_armature())
        for o in new:
            if o not in (self.arm, self.body):
                bpy.data.objects.remove(o, do_unlink=True)
        for s in self.body.material_slots:
            n = s.material.name.split(".")
            key = {"Material": 0, "Material.003": 1}.get(".".join(n[:2]) if len(n) > 1 else n[0])
            col = list(s.material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)[:3]
            kind = 0 if .04 < col[0] < .1 and abs(col[0] - .06) < .02 else 1 if .3 < col[0] < .4 else None
            if kind is not None:
                s.material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*coat[kind], 1)
        h, _ = G.load(os.path.join(G.HERE, "staged", "dog-harness.glb"))
        self.har = h["dog-harness"]
        me = self.har.data
        kd = KDTree(len(self.body.data.vertices))
        for v in self.body.data.vertices:
            kd.insert(v.co, v.index)
        kd.balance()
        names = [g.name for g in self.body.vertex_groups]
        for n in names:
            self.har.vertex_groups.new(name=n)
        for v in me.vertices:                                       # each strap point goes with the skin beneath it
            acc = {}
            for _, i, d in kd.find_n(v.co, 6):
                for g in self.body.data.vertices[i].groups:
                    acc[g.group] = acc.get(g.group, 0) + g.weight / (d + .02)
            tot = sum(acc.values())
            for g, w in acc.items():
                self.har.vertex_groups[g].add([v.index], w / tot, "REPLACE")
        self.har.parent = self.arm
        self.har.modifiers.new("arm", "ARMATURE").object = self.arm
        self.tug = h["tug"].location.copy()
        bpy.data.objects.remove(h["tug"], do_unlink=True)
        act = next(a for a in bpy.data.actions if a.name.startswith("Gallop"))
        ad = self.arm.animation_data
        for t in ad.nla_tracks:
            t.mute = True
        ad.action = act
        ad.action_slot = act.slots[0]
        sc, L = bpy.context.scene, act.frame_range[1]
        self.poses = []
        for i in range(LOOP):
            f = L * i / LOOP
            sc.frame_set(int(f), subframe=f % 1)
            self.poses.append([(b.name, b.matrix_basis.copy()) for b in self.arm.pose.bones])
        ad.action = None
        self.arm.animation_data_clear()
        self.arm.scale = (SCALE,) * 3
        self.arm.rotation_mode = "XYZ"
        self.rest = self.arm.data.bones["Back"].matrix_local.copy()

    def play(self, k):
        for n, m in self.poses[k % LOOP]:
            self.arm.pose.bones[n].matrix_basis = m

    def ring(self):
        bpy.context.view_layer.update()
        return self.arm.matrix_world @ (self.arm.pose.bones["Back"].matrix @ (self.rest.inverted() @ self.tug))


class Line:
    def __init__(self, r, mat, n):
        c = self.c = bpy.data.curves.new("line", "CURVE")
        c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", r, 1
        c.splines.new("POLY").points.add(n - 1)
        c.materials.append(mat)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("line", c))

    def set(self, pts):
        for p, q in zip(self.c.splines[0].points, pts):
            p.co = (*q, 1)


class Snow:
    """Snow that runs aft under the team, trodden where the dogs go and pressed into two grooves behind the sled."""

    def __init__(self, n=(260, 460)):
        s = lambda m, a, b: (lambda q: np.sign(q) * (np.abs(q) * a + np.abs(q) ** 6 * b))(np.linspace(-1, 1, m))
        gx, gy = np.meshgrid(s(n[0], 5.5, 110), s(n[1], 13, 160) - 3.5, indexing="ij")
        self.x, self.y = gx.ravel().astype(np.float32), gy.ravel().astype(np.float32)
        idx = np.arange(n[0] * n[1]).reshape(n)
        f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        self.ob = G.mesh("snow", np.stack([self.x, self.y, self.y * 0], -1), f.tolist(), G.matt("snow", (.80, .84, .90), .55), True)
        k = lambda c: round(LAND / c)
        self.La, self.Lb, self.Lc = lattice(1, 64, k(4.2)), lattice(2, 96, k(.9)), lattice(3, 128, k(.17))

    def far(self, x, y):
        m = lambda L, c: noise(L, x / c + 300, y / LAND * L.shape[1] + 700)
        return (m(self.La, 4.2) - .5) * .9 * ss(1.6, 9, np.abs(x)) + (np.abs(x) - 6).clip(0) * .045 + (m(self.Lb, .9) - .5) * .07 * ss(.9, 2.2, np.abs(x))

    def pose(self, d):
        x, y, m = self.x, self.y, lambda L, c, yy: noise(L, self.x / c + 300, yy / LAND * L.shape[1] + 700)
        yy = y - d
        z = self.far(x, yy)
        ax = np.abs(x)
        trod = ss(.95, .55, ax) * ss(-10.6, -9.6, y)
        z = z + trod * (-.055 + (m(self.Lc, .17, yy) - .35) * .085)
        lone = np.exp(-((x + 1.75) / .22) ** 2) * ss(-6.6, -5.8, y)
        z = z + lone * (-.03 + (m(self.Lc, .17, yy) - .4) * .07)
        run = ss(-1.15, -.8, y)
        g = np.exp(-((ax - .36) / .062) ** 4)
        z = z * (1 - run * ss(.62, .5, ax) * .75) + run * (-.050 * g + .030 * np.exp(-((ax - .36) / .13) ** 2) * (1 - g))
        co = np.stack([x, y, z], -1).astype(np.float32)
        self.ob.data.vertices.foreach_set("co", co.ravel())
        self.ob.data.update()


def trees(r, n):
    """Firs with snow on them."""
    items = [((6.5 + 45 * r.random() ** 1.5) if r.random() < .75 else -(19 + 35 * r.random()), r.uniform(0, LAND), r.uniform(2.6, 7.5)) for _ in range(n)]
    out = ([], [], (.050, .095, .062)), ([], [], (.80, .85, .90)), ([], [], (.16, .10, .065))
    for x, y0, h in items:
        z0, a0, sides = (abs(x) - 6) * .045 - .2, r.random() * 6, 9
        jag = [r.uniform(.78, 1.12) for _ in range(40)]
        for k in range(-3, 3):
            y = y0 + k * LAND
            if abs(y) > 95:
                continue
            for t in range(4):
                zb, zt, R = z0 + h * (.12 + .20 * t), z0 + h * (.46 + .18 * t), h * .20 * (1 - .20 * t)
                for (vs, fs, _), q0, q1, lift in ((out[0], 0, 1, 0), (out[1], .30, 1, .03 * h)):
                    o = len(vs)
                    for i in range(sides):
                        a, j = a0 + t + 2 * math.pi * i / sides, jag[(t * 9 + i) % 40]
                        w = R * j * (1 - q0) * (1.05 if q0 else 1)
                        vs.append((x + math.cos(a) * w, y + math.sin(a) * w, zb + (zt - zb) * q0 * (.8 + .4 * (jag[(i * 5 + t) % 40] - .78)) + lift))
                    vs.append((x, y, zt + lift * .6))
                    fs += [(o + i, o + (i + 1) % sides, o + sides) for i in range(sides)]
            vs, fs, _ = out[2]
            o = len(vs)
            w = h * .022
            vs += [(x + a * w, y + b * w, z) for z in (z0 - .3, z0 + h * .3) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            fs += [(o, o + 1, o + 5, o + 4), (o + 1, o + 2, o + 6, o + 5), (o + 2, o + 3, o + 7, o + 6), (o + 3, o, o + 4, o + 7)]
    return [G.mesh("fir", vs, fs, G.matt("fir", c)) for vs, fs, c in out]


def build(sc):
    P, _ = G.load(os.path.join(G.HERE, "staged", "nine-and-the-drum.glb"))
    P["cargo-half"].hide_render = True
    r = random.Random(4)
    snow, move = Snow(), trees(r, 120)
    peak, cap = G.matt("peak", (.42, .47, .55)), G.matt("cap", (.80, .85, .91))
    vs, fs = [], []
    for k in range(26):                                             # hills a long way off
        a, d, h, w = k / 26 * 2 * math.pi + r.uniform(-.1, .1), r.uniform(230, 330), r.uniform(18, 46), r.uniform(45, 80)
        o = len(vs)
        c = V(math.cos(a) * d, math.sin(a) * d, -3)
        vs += [tuple(c + V(math.cos(b * 1.047) * w * r.uniform(.8, 1.2), math.sin(b * 1.047) * w * r.uniform(.8, 1.2), 0)) for b in range(6)] + [tuple(c + V(r.uniform(-8, 8), r.uniform(-8, 8), h))]
        fs += [(o + i, o + (i + 1) % 6, o + 6) for i in range(6)]
    G.mesh("hills", vs, fs, peak)
    dogs = [Dog(COATS[i]) for i in range(len(TEAM))]
    rope, tug = G.matt("trace", (.36, .26, .15)), G.matt("tug", (.42, .12, .07))
    main, tugs = Line(.013, rope, 14), [Line(.008, tug, 2) for _ in range(9)]
    neck = [Line(.006, tug, 2) for _ in range(8)]
    man = G.Person("ranger-man")
    each = []
    for i, (x, y, _, ph) in enumerate(TEAM):                        # snow kicked back by every paw
        for _ in range(26):
            b = r.random()
            each.append((b, (x + r.uniform(-.13, .13), y + r.uniform(-.35, .45), .0), (r.uniform(-.5, .5), r.uniform(.3, 2.0), r.uniform(.5, 1.75)), r.uniform(.006, .019)))
    for _ in range(150):                                            # and thrown aside by the runners
        sg = r.choice((1, -1))
        each.append((r.random(), (sg * r.uniform(.33, .42), r.uniform(-1.0, 1.5), .0), (sg * r.uniform(.1, 1.0), r.uniform(.4, 1.6), r.uniform(.3, 1.1)), r.uniform(.005, .015)))
    drops = Drops(each, LOOP / 24, "powder")
    drops.ob.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.88, .91, .95, 1)

    def pose(t):
        f = round(t * LOOP)
        d = (t * BOUND) % LAND
        snow.pose(d)
        for o in move:
            o.location.y = d
        w = 2 * math.pi * t
        bob = .010 * math.sin(w) + .008 * math.sin(w / 2 + 1)
        tip = math.radians(.35) * math.sin(w + .6)
        for n in ("nine-and-the-drum", "cargo-full", "cargo-half", "brake", "lantern"):
            o = P[n]
            if not hasattr(pose, n):
                setattr(pose, n, o.location.copy())
            home = getattr(pose, n)
            o.location = home + V(0, 0, abs(bob) + home.y * 0)
        P["lantern"].rotation_euler.x = math.radians(9) * math.sin(w / 2) + math.radians(5)
        rings = []
        for i, (dog, (x, y, turn, ph)) in enumerate(zip(dogs, TEAM)):
            dog.play(f + ph)
            dog.arm.location = (x + .02 * math.sin(w / 7 + i), y + .05 * math.sin(w / 14 * (1 + i % 2) + i * 1.7), -.035)
            dog.arm.rotation_euler.z = math.radians(turn + 1.5 * math.sin(w / 7 + i * 2))
            rings.append(dog.ring())
        ys = [TRACE.y - .01, -2.0, -2.45, -3.2, -3.7, -4.05, -4.9, -5.3, -5.65, -6.4, -6.9, -7.25, -8.3]
        z = lambda y: .40 + .10 * (TRACE.y - y) / 8 - .10 * math.sin(math.pi * (TRACE.y - y) / 8.0) + .012 * math.sin(w + y)
        line = [V(0, y, TRACE.z + abs(bob) if i == 0 else z(y)) for i, y in enumerate(ys)]
        main.set(line + [rings[0]])
        for i in range(1, 9):
            y = TEAM[i][1] + .23 + .62
            tugs[i].set([rings[i], V(0, y, z(y))])
            yy = TEAM[i][1] - .45
            neck[i - 1].set([V(TEAM[i][0] * .80, yy, .50), V(0, yy - .12, z(yy - .12))])
        tugs[0].set([rings[0], rings[0] + V(0, 0, .001)])
        k = .5 + .5 * math.sin(w - .8)                              # the driver rides on both runners, giving at the knees
        up = abs(bob)
        man.start()
        man.put("pelvis", G.Matrix.Rotation(math.radians(20 + 5 * k), 3, "X"), V(.03 * math.sin(w / 7), .20, .85 - .035 * k))
        for b, a in (("spine_01", 3), ("spine_02", 4), ("spine_03", 3)):
            man.turn(b, "X", a)
        man.turn("neck_01", "X", -12)
        man.turn("Head", "X", -8)
        man.leg_to("l", V(.36, .05, .09), V(.35, -1, 0))
        man.leg_to("r", V(-.36, .12, .09), V(-.35, -1, 0))
        for sd, x in (("l", 1), ("r", -1)):
            man.arm_to(sd, V(x * .22, -.25 + .065, 1.300 + .055), V(x * .9, .4, -.5), V(0, -.85, -.30), V(0, .30, -.85), 58)
        man.apply()
        man.stand((0, 1.55, .115 + up), 0)
    return pose


def camera(cam, u):
    G.aim(cam, (0, -5.5 - u - 3 * u * u, .55), 20.4 - 3.2 * u - 4.4 * u * u, -78 + 44 * u, 9 + 7 * math.sin(math.pi * u), 45)      # near enough to see faces, far enough for the driver and the lead dog both
