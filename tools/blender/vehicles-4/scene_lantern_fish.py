"""The Lantern Fish at sea, in three shots: running on the surface, shutting her lids and going down, and lamp-lit under the water."""
import math
import os
import random

import numpy as np

import depths as D
from depths import G, V, ease, ss

FPS, SPEED, SPAN = 24, 3.2, 8.0                                        # metres a second; the water repeats after SPAN
SHOTS = {"run": 144, "dive": 144, "under": 192}
REVS = 2.0                                                               # turns of the propeller a second (four blades: a quarter turn looks the same)
VIEWS = {
    "hero": ("run", 1.0, ((0, -.5, 1.0), 17.5, 40, 12, 45, (1200, 800))),
    "side": ("run", 1.0, ((0, -.1, 1.2), 25, 90, 4, 60, (1200, 800))),
    "nose": ("run", 1.0, ((.2, -4.2, 1.2), 8.6, 22, 9, 45, (1200, 800))),
    "stern": ("run", 1.0, ((0, 2.4, .9), 12, 142, 17, 45, (1200, 800))),
    "dive": ("dive", 4.15, ((0, -1.0, .7), 13.5, 40, 13, 45, (1200, 800))),
    "under": ("under", 3.0, ((0, -.4, -4.2), 13.5, 42, -5, 40, (1200, 800))),
}


class Sub:
    def __init__(self, glow):
        self.P, _ = G.load(os.path.join(D.HERE, "staged", "lantern-fish.glb"))
        P = self.P
        self.b = P["lantern-fish"]
        D.hold(P, self.b)
        for o in P.values():
            if o.type == "EMPTY":
                o.hide_render = True
        ports = [P["port-%d" % i].location for i in range(1, 13)]
        ports = [V(q.x + math.copysign(.06, q.x), q.y, q.z) for q in ports]
        for a in (-100, -50, 0, 50, 100):                                  # and the five round the tower
            n = V(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)
            ports.append(V(0, -1.16, 2.0) + n * .80)
        self.w = D.shine(D.lit_cells(self.b, ports, 8, .30), glow[0])
        nose = D.lit_cells(self.b, [V(.2, -5.54, .55), V(-.2, -5.54, .20)], 8, .60)
        D.shine(nose, glow[2])
        self.g = D.shine(D.lit_cells(P["lantern"], [V(.205, .04, -.49), V(.205, .04, -.61), V(.17, .04, -.41), V(.17, .04, -.70)], 8, .60), glow[1])

    def pose(self, sec, depth, pitch=0.0, roll=0.0, turn=0.0, lids=1.0, tilt=0.0, swing=(0, 0)):
        """lids: 1 open, 0 shut. tilt: diving planes, + nose down. swing: the lantern's own, fore and aft and sideways."""
        P, b = self.P, self.b
        b.location.z = -depth
        b.rotation_euler = (pitch, roll, 0)
        P["propeller"].rotation_euler.y = sec * REVS * math.tau
        P["rudder"].rotation_euler.z = turn
        P["planes-bow"].rotation_euler.x = tilt
        P["planes-stern"].rotation_euler.x = -tilt
        P["lantern"].rotation_euler = (swing[0] - pitch, swing[1] - roll, 0)      # it hangs straight whatever she does, and swings a little late
        P["funnel-lid"].rotation_euler.x = -math.radians(112) * lids
        P["hatch"].rotation_euler.x = -math.radians(105) * lids


def smoke(sc, n=26):
    import bpy
    m = bpy.data.materials.new("smoke")
    m.use_nodes = True
    nt = m.node_tree
    tr, mx, df, lw = (nt.nodes.new(k) for k in ("ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeBsdfDiffuse", "ShaderNodeLayerWeight"))
    df.inputs["Color"].default_value = (.30, .29, .28, 1)
    ob = nt.nodes.new("ShaderNodeObjectInfo")
    lw.inputs["Blend"].default_value = .5
    f = D.math_node(nt, "MULTIPLY", D.math_node(nt, "POWER", D.math_node(nt, "SUBTRACT", 1.0, lw.outputs["Facing"]), 1.6), ob.outputs["Alpha"])
    nt.links.new(f, mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(df.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], next(k for k in nt.nodes if k.type == "OUTPUT_MATERIAL").inputs["Surface"])
    out = []
    for i in range(n):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=9)
        o = bpy.context.active_object
        o.data.materials.append(m)
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        o.visible_shadow = False
        out.append(o)
    return out


def build(sc, shot):
    r = random.Random(23)
    if shot == "under":
        S = Sub((1.7, 2.6, 1.1))
        sea = D.Below(sc, 8.6, far=19, sun=.5, dim=.55)
        D.lamp(sc, (0, 0, -.55), (1.0, .72, .36), 260, .2, S.P["lantern"])
        for i in range(1, 13):
            q = S.P["port-%d" % i].location
            D.lamp(sc, V(q.x * 1.16, q.y, q.z), (1.0, .74, .38), 16, .12, S.b)
        D.lamp(sc, V(0, -5.75, .4), (.55, 1.0, .72), 18, .2, S.b)
        each = [(r.uniform(-3, 8.5), (r.uniform(-.12, .12), .10 + r.uniform(-.1, .1), 3.15), r.uniform(.02, .06)) for _ in range(170)]
        each += [(r.uniform(-3, 8.5), (r.uniform(-.5, .5), 5.75, .42 + r.uniform(-.5, .5)), r.uniform(.008, .020)) for _ in range(260)]
        bub = D.Bubbles(each)

        def pose(sec):
            S.pose(sec, 4.9 + .10 * math.sin(sec * .7), .022 * math.sin(sec * .8 + 1), .022 * math.sin(sec * .6), .10 * math.sin(sec * .9), 0, .12 * math.sin(sec * .8 + 1.6), (.07 * math.sin(sec * 1.9) + .05, .08 * math.sin(sec * 1.4)))
            sea.pose(sec * SPEED, sec, (3.4 - .10 * sec, -7.4 + .55 * sec, -4.6 + .1 * sec))
            bub.pose(sec, SPEED * .9, -4.9)
        return pose
    S = Sub((.40, .6, .15))
    out = D.Outline(S.b, -5.7, 5.7, 3.4)
    st = {"d": 0.0}

    def foam(x, y, t):
        d = st["d"]
        ax = np.abs(x)
        k = out.foam(x, y, d, .17, .66)
        on = 1 - ease(.5, 1.7, d)
        a0 = -5.25 + .7 * min(d, 1.4)
        arm = np.abs(ax - .30 - (y - a0) * .33)
        k = np.maximum(k, on * np.where(y > a0 - .15, .95 * np.exp(-(arm / (.15 + .03 * (y - a0).clip(0))) ** 2) * np.exp(-(y - a0).clip(0) / 3.6), 0))
        k = np.maximum(k, on * .9 * np.exp(-((ax / .8) ** 4)) * np.exp(-((y - a0 + .15) / .28) ** 2))
        k = np.maximum(k, on * np.where(y > 4.6, .92 * np.exp(-(ax / (.45 + (y - 4.6).clip(0) * .10)) ** 2) * np.exp(-(y - 4.6).clip(0) / 7), 0))
        boil = ease(1.0, 2.0, d) * (1 - ease(3.4, 5.4, d))
        if boil > .01:
            k = np.maximum(k, boil * .72 * np.exp(-(ax / 1.0) ** 2 - ((y - 1.2) / 3.6) ** 4))
        if 1.5 < d < 3.3:                                                  # the funnel and tower cut the water last
            for yy, ww in ((-1.9, .7), (-.1, .2)):
                dy = y - yy
                k = np.maximum(k, np.where(dy > 0, .8 * np.exp(-((ax - ww * .7 - dy * .26) / .13) ** 2) * np.exp(-dy / 1.8), 0))
        return k

    def lift(x, y, t):
        ax, on = np.abs(x), 1 - ease(.5, 1.7, st["d"])
        z = .26 * np.exp(-((ax - .30 - (y + 5.2) * .31) / .36) ** 2) * np.where(y > -5.9, np.exp(-(y + 5.2).clip(0) / 2.4), 0) * ss(-6.1, -5.2, y)
        return on * z

    water = D.Water(SPAN, foam, lift, wave=.055, near=(11, 16), centre=(0, 1.0))
    each = []
    for _ in range(170):
        sg = r.choice((1, -1))
        each.append((r.random(), (sg * r.uniform(.2, .75), r.uniform(-5.6, -4.9), .08), (sg * r.uniform(.4, 1.3), r.uniform(-.2, .8), r.uniform(.6, 1.7)), r.uniform(.008, .022)))
    for _ in range(170):                                                    # the propeller's tips throw some up
        a = r.uniform(-1.2, 1.2)
        each.append((r.random(), (.5 * math.sin(a), r.uniform(5.3, 5.7), .10), (1.2 * math.sin(a), r.uniform(.4, 1.6), r.uniform(.7, 1.9)), r.uniform(.008, .020)))
    drops = D.Drops(each, 1.0)
    who = G.Person("ranger-man")
    who.arm.parent = S.b
    D.seen_from_above(water)
    puffs = smoke(sc)
    ph = [r.uniform(0, 6.28) for _ in puffs]

    def pose(sec):
        if shot == "run":
            d, down, lids, tilt, shut = 0.0, 0.0, 1.0, 0.0, 99
        else:
            down, shut = ease(.0, .9, sec), 1.0
            lids = 1 - ease(.7, 1.5, sec)
            d = 4.6 * ease(1.5, 6.4, sec) ** 1.15
            tilt = .42 * ease(1.1, 1.7, sec)
        st["d"] = d
        nose = .13 * ease(1.6, 2.8, sec) * (shot == "dive")
        S.pose(sec, d + .03 * math.sin(sec * 1.9), nose + .013 * math.sin(sec * 1.6), .020 * math.sin(sec * 1.25), .06 * math.sin(sec * 1.1), lids, tilt, (.10 * math.sin(sec * 2.6 + .6), .13 * math.sin(sec * 2.2)))
        D.arm_wave(who, sec)
        who.stand(V(0, -1.16, 1.36 - 1.0 * down), 0)
        for o in who.arm.children:
            o.hide_render = down > .98
        water.pose(sec * SPEED / SPAN)
        drops.ob.hide_render = d > .5
        drops.pose(sec, SPEED * .35)
        for i, (o, p) in enumerate(zip(puffs, ph)):
            T = 3.4
            a = (sec / T + i / len(puffs)) % 1
            born = sec - a * T
            k = .15 + .62 * a ** .8
            o.scale = (k, k * 1.1, k * .9)
            o.location = (.16 * a * math.sin(p + a * 4), .10 + SPEED * .72 * a * T * (.35 + .65 * a), 3.22 - (0 if born < 1 else d) + 1.5 * a ** .75 + .1 * math.sin(p))
            o.color = (1, 1, 1, .62 * (1 - a) ** 1.3)
            o.hide_render = born > shut
    return pose


def camera(cam, shot, sec):
    u = sec * FPS / SHOTS[shot]
    if shot == "run":
        G.aim(cam, (0, .1, 1.1), 18.8 - 2.6 * math.sin(math.pi * u), 128 - 92 * u, 9 + 6 * math.sin(math.pi * u), 45)
    elif shot == "dive":
        G.aim(cam, (0, -1.0, 1.1 - .7 * u), 14.5 - 1.5 * u, 36 + 10 * u, 13, 45)
    else:
        G.aim(cam, (0, .1 - .9 * u, -3.95), 17.4 - 4.6 * math.sin(math.pi * u * .8), 118 - 92 * u, -7 + 13 * u, 40)
