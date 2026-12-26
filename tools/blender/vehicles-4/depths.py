"""What the submarines' films need on top of ../vehicles-3/sea.py: water you can see a little way into, a hull that goes down through it with the foam following its true outline,
and the view from below: green distance, sunlight on the sand, stones, weed, small fish and bubbles."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "vehicles-3"))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import stage as G  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402,F401
from sea import Drops, Water, ss  # noqa: E402,F401
from stage import V  # noqa: E402

DEEP = (.020, .105, .120)


def outs(m):
    nt = m.node_tree
    o = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    return nt, o, o.inputs["Surface"].links[0].from_socket


def math_node(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, q in enumerate((a, b)):
        if q is None:
            continue
        if isinstance(q, (int, float)):
            n.inputs[i].default_value = q
        else:
            nt.links.new(q, n.inputs[i])
    return n.outputs[0]


def mix_to(m, fac, colour):
    """Fade a material toward a colour of light by `fac`, a socket."""
    nt, o, was = outs(m)
    e, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    if isinstance(colour, tuple):
        e.inputs["Color"].default_value = (*colour, 1)
    else:
        nt.links.new(colour, e.inputs["Color"])
    nt.links.new(fac, mx.inputs[0])
    nt.links.new(was, mx.inputs[1])
    nt.links.new(e.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs["Surface"])


def seen_from_above(water, skip=()):
    """The water lets you see a metre or so down; whatever is under it fades into the deep."""
    wm = water.me.materials[0]
    for m in list(bpy.data.materials):
        if m is wm or not m.use_nodes or m.name in skip:
            continue
        nt = m.node_tree
        g, s = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(g.outputs["Position"], s.inputs[0])
        d = math_node(nt, "MINIMUM", s.outputs["Z"], 0.0)
        mix_to(m, math_node(nt, "SUBTRACT", 1.0, math_node(nt, "EXPONENT", math_node(nt, "MULTIPLY", d, 1.15))), DEEP)
    nt, o, was = outs(wm)
    tr, mx, at, lw = (nt.nodes.new(n) for n in ("ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeAttribute", "ShaderNodeLayerWeight"))
    at.attribute_name = "foam"
    lw.inputs["Blend"].default_value = .35
    clear = math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", 1.0, at.outputs["Fac"]), math_node(nt, "MULTIPLY", math_node(nt, "SUBTRACT", 1.0, lw.outputs["Facing"]), .78))
    g, ln = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")      # only round her: further off it closes over
    ln.operation = "LENGTH"
    nt.links.new(g.outputs["Position"], ln.inputs[0])
    near = nt.nodes.new("ShaderNodeMapRange")
    near.interpolation_type = "SMOOTHSTEP"
    near.inputs["From Min"].default_value, near.inputs["From Max"].default_value, near.inputs["To Min"].default_value, near.inputs["To Max"].default_value = 7, 30, 1, 0
    nt.links.new(ln.outputs["Value"], near.inputs["Value"])
    clear = math_node(nt, "MULTIPLY", clear, near.outputs["Result"])
    nt.links.new(clear, mx.inputs[0])
    nt.links.new(was, mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs["Surface"])
    e = bpy.data.materials.new("deep")
    e.use_nodes = True
    mix_to(e, math_node(e.node_tree, "ADD", 1.0, 0.0), DEEP)
    G.mesh("deep", [(-900, -900, -7), (900, -900, -7), (900, 900, -7), (-900, 900, -7)], [(0, 1, 2, 3)], e).visible_shadow = False
    a, b = 38, 900                                                      # open sea out to the horizon
    q = [(sx * k, sy * k * 1.4, -.12) for k in (a, b) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    G.mesh("offing", q, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], G.matt("offing", (.040, .150, .165), .3))


def hold(P, body):
    """Fasten every piece that isn't already on something to the hull."""
    for o in P.values():
        if o is not body and o.parent is None:
            o.parent = body


class Outline:
    """Half her width where the water cuts her, by depth sunk and by place along her: taken off the model itself."""

    def __init__(self, ob, y0, y1, zmax, dz=.10, dy=.12):
        me = ob.data
        me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        t = np.empty(len(me.loop_triangles) * 3, int)
        me.loop_triangles.foreach_get("vertices", t)
        a, b, c = (co[t.reshape(-1, 3)[:, k]] for k in range(3))
        r = np.random.default_rng(3)
        p = [co]
        for _ in range(70):
            u, v = r.random(len(a)), r.random(len(a))
            f = u + v > 1
            u[f], v[f] = 1 - u[f], 1 - v[f]
            p.append(a + (b - a) * u[:, None] + (c - a) * v[:, None])
        p = np.concatenate(p)
        self.ys = np.arange(y0, y1 + dy, dy)
        self.zs = np.arange(-.2, zmax + dz, dz)
        self.w = np.zeros((len(self.zs), len(self.ys)))
        i, j = np.round((p[:, 2] + .2) / dz).astype(int), np.round((p[:, 1] - y0) / dy).astype(int)
        ok = (i >= 0) & (i < len(self.zs)) & (j >= 0) & (j < len(self.ys))
        np.maximum.at(self.w, (i[ok], j[ok]), np.abs(p[ok, 0]))

    def at(self, depth):
        k = np.clip((depth + .2) / (self.zs[1] - self.zs[0]), 0, len(self.zs) - 1.001)
        i = int(k)
        w = self.w[i] * (1 - k + i) + self.w[i + 1] * (k - i)
        return np.convolve(np.pad(w, 1, "edge"), (.25, .5, .25), "valid")

    def foam(self, x, y, depth, width=.15, strong=.62):
        w = self.at(depth)
        h = np.interp(y, self.ys, w, left=0, right=0)
        out = np.abs(x) - h
        return np.where(h > .06, strong * np.exp(-np.clip(out, 0, None) / width) * (out > -.35), 0)


def lit_cells(ob, seeds, n, reach=99.0):
    """Give the faces that share a texture cell with the faces nearest to `seeds`, and lie within `reach` of one, a material of their own, and return it, so it can shine."""
    me = ob.data
    uv = me.uv_layers[0].data
    cell = [tuple(int(q * n) for q in (sum((uv[i].uv for i in f.loop_indices), Vector((0, 0))) / f.loop_total)) for f in me.polygons]
    want = {cell[min(range(len(me.polygons)), key=lambda k: (me.polygons[k].center - Vector(s)).length)] for s in seeds}
    m = me.materials[0].copy()
    m.name = ob.name + "-light"
    me.materials.append(m)
    for f, c in zip(me.polygons, cell):
        if c in want and min((f.center - Vector(q)).length for q in seeds) < reach:
            f.material_index = len(me.materials) - 1
    return m


def shine(m, strength):
    """Add light of the material's own colour. Returns the socket to turn it up and down."""
    nt, o, was = outs(m)
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    e, ad = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(p.inputs["Base Color"].links[0].from_socket, e.inputs["Color"])
    e.inputs["Strength"].default_value = strength
    nt.links.new(was, ad.inputs[0])
    nt.links.new(e.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], o.inputs["Surface"])
    return e.inputs["Strength"]


def lamp(sc, at, colour, watts, size=.1, parent=None):
    o = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
    o.data.energy, o.data.color, o.data.shadow_soft_size = watts, colour, size
    o.location = at
    o.parent = parent
    sc.collection.objects.link(o)
    return o


# ------------------------------------------------------------------ under the water
UP, LEVEL, DOWN = (.200, .560, .560), (.040, .230, .265), (.010, .070, .090)


def view_colour(nt):
    """The colour of the distance, by which way you look."""
    g = nt.nodes.new("ShaderNodeNewGeometry")
    s, r = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(g.outputs["Incoming"], s.inputs[0])
    f = math_node(nt, "ADD", math_node(nt, "MULTIPLY", s.outputs["Z"], -.5), .5)
    nt.links.new(f, r.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[0].color = .22, (*DOWN, 1)
    e[1].position, e[1].color = .86, (*UP, 1)
    m = e.new(.50)
    m.color = (*LEVEL, 1)
    return r.outputs[0]


class Below:
    """The sea from inside: call after everything is loaded. floor: how deep the sand is under the surface. far: metres for the distance to swallow a thing."""

    def __init__(self, sc, floor, far=17.0, seed=4, sun=.9, dim=1.0):
        """dim: under 1 for deeper, darker water."""
        global UP, LEVEL, DOWN
        UP, LEVEL, DOWN = (tuple(q * dim ** k for q in c) for c, k in ((UP, .8), (LEVEL, 1.0), (DOWN, 1.2)))
        self.floor, r = floor, random.Random(seed)
        nt = sc.world.node_tree
        for l in list(nt.links):
            nt.links.remove(l)
        bg, out = nt.nodes["Background"], next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
        nt.links.new(bg.outputs[0], out.inputs["Surface"])
        tc, sp, rp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
        nt.links.new(tc.outputs["Generated"], sp.inputs[0])
        nt.links.new(math_node(nt, "ADD", math_node(nt, "MULTIPLY", sp.outputs["Z"], .5), .5), rp.inputs[0])
        e = rp.color_ramp.elements
        e[0].position, e[0].color, e[1].position, e[1].color = .22, (*DOWN, 1), .86, (*UP, 1)
        e.new(.50).color = (*LEVEL, 1)
        nt.links.new(rp.outputs[0], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.0
        s = bpy.data.objects["sun"]
        s.data.energy, s.data.color, s.data.angle = sun * math.pi, (.72, 1.0, .92), math.radians(8)
        s.rotation_euler = V(10, -12, 60).to_track_quat("Z", "Y").to_euler()
        # the sand, in soft ridges
        n = 150
        g = np.linspace(-70, 70, n)
        X, Y = np.meshgrid(g, g * 1.3, indexing="ij")
        q = np.random.default_rng(seed)
        Z = -floor + sum(a * np.sin(X * k * math.cos(t) + Y * k * math.sin(t) + p) for a, k, t, p in [(q.uniform(.05, .28) , q.uniform(.12, .9), q.uniform(0, 3.1), q.uniform(0, 6)) for _ in range(14)]) * .55
        self.z = lambda x, y: float(Z[int(np.argmin(np.abs(g - x))), int(np.argmin(np.abs(g * 1.3 - y)))])
        idx = np.arange(n * n).reshape(n, n)
        f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        self.bed = bpy.data.objects.new("bed", None)
        sc.collection.objects.link(self.bed)
        put = lambda o: setattr(o, "parent", self.bed)
        put(G.mesh("sand", np.stack([X, Y, Z], -1).reshape(-1, 3), f.tolist(), G.matt("sand", (.62, .56, .40)), True))
        stone, weeds, ribbon = [G.matt("stone%d" % i, c) for i, c in enumerate(((.20, .20, .18), (.27, .25, .21), (.16, .19, .17)))], [], [G.matt("weed%d" % i, c) for i, c in enumerate(((.10, .20, .06), (.20, .21, .05), (.23, .10, .07)))]
        for _ in range(95):
            x, y, k = r.uniform(-26, 26), r.uniform(-80, 70), r.choice((.25, .4, .4, .7, 1.1))
            vs, m = [], 7
            for i in range(5):
                for j in range(m):
                    a, b = math.pi * i / 4, math.tau * j / m
                    w = k * r.uniform(.75, 1.15)
                    vs.append((x + w * 1.2 * math.sin(a) * math.cos(b), y + w * math.sin(a) * math.sin(b), self.z(x, y) + w * .62 * math.cos(a)))
            put(G.mesh("rock", vs, [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(4) for j in range(m)], r.choice(stone)))
        self.weeds = []
        for _ in range(85):
            x, y = r.uniform(-20, 20), r.uniform(-80, 70)
            if abs(x) < 1.5:
                x += 3 * (1 if x > 0 else -1)
            vs, fs = [], []
            for b in range(r.randint(3, 6)):
                h, w, a, ox, oy, bend = r.uniform(.8, 2.4), r.uniform(.05, .11), r.uniform(0, 3.1), r.uniform(-.35, .35), r.uniform(-.35, .35), r.uniform(-.35, .35)
                n0 = len(vs)
                for i in range(8):
                    u = i / 7
                    c = V(ox + bend * u * u + .07 * math.sin(u * 7 + b), oy + .10 * math.sin(u * 5 + b * 2), h * u)
                    d = V(math.cos(a + u * 2), math.sin(a + u * 2), 0) * w * (1 - u) ** .6
                    vs += [tuple(c + d), tuple(c - d)]
                fs += [(n0 + 2 * i, n0 + 2 * i + 1, n0 + 2 * i + 3, n0 + 2 * i + 2) for i in range(7)]
            o = G.mesh("weed", vs, fs, r.choice(ribbon))
            o.location = (x, y, self.z(x, y) - .05)
            put(o)
            self.weeds.append((o, r.uniform(0, 6.28), r.uniform(.6, 1.1)))
        silver = G.matt("silver", (.62, .70, .66), .35)
        self.shoal = []
        for _ in range(26):
            k = r.uniform(.10, .17)
            vs = [(0, -k, 0), (k * .16, -k * .2, 0), (0, -k * .2, k * .34), (-k * .16, -k * .2, 0), (0, -k * .2, -k * .34), (0, k * .75, 0), (0, k * 1.15, k * .34), (0, k * 1.15, -k * .34)]
            fs = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4), (5, 6, 7), (5, 7, 6)]
            self.shoal.append((G.mesh("sprat", vs, fs, silver), V(r.gauss(0, .9), r.gauss(0, 1.3), r.gauss(0, .5)), r.uniform(0, 6.28), r.uniform(.8, 1.3)))
        # the distance, and the sun's net of light on whatever faces up
        for m in list(bpy.data.materials):
            if not m.use_nodes or not any(k.type == "OUTPUT_MATERIAL" for k in m.node_tree.nodes) or m.name == "ceiling":
                continue
            nt = m.node_tree
            N, L = nt.nodes.new, nt.links.new
            geo, sep, vo, tm = N("ShaderNodeNewGeometry"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeTexVoronoi"), N("ShaderNodeVectorMath")
            drift = N("ShaderNodeCombineXYZ")
            L(geo.outputs["Normal"], sep.inputs[0])
            vo.inputs["Scale"].default_value = .85
            tm.operation = "MULTIPLY_ADD"
            tm.inputs[1].default_value = (1, 1, .2)
            L(geo.outputs["Position"], tm.inputs[0])
            L(tm.outputs[0], vo.inputs["Vector"])
            drift.inputs["Z"].driver_add("default_value").driver.expression = "frame*.04"
            L(drift.outputs[0], tm.inputs[2])
            net = math_node(nt, "MULTIPLY", math_node(nt, "POWER", vo.outputs["Distance"], 3.2), math_node(nt, "MAXIMUM", sep.outputs["Z"], 0.0))
            nt_, o, was = outs(m)
            p = next((k for k in nt.nodes if k.type == "BSDF_PRINCIPLED"), None)
            e, ad = N("ShaderNodeEmission"), N("ShaderNodeAddShader")
            if p and p.inputs["Base Color"].links:
                L(p.inputs["Base Color"].links[0].from_socket, e.inputs["Color"])
            elif p:
                e.inputs["Color"].default_value = p.inputs["Base Color"].default_value
            L(math_node(nt, "MULTIPLY", net, 1.5), e.inputs["Strength"])
            L(was, ad.inputs[0])
            L(e.outputs[0], ad.inputs[1])
            L(ad.outputs[0], o.inputs["Surface"])
            cd = N("ShaderNodeCameraData")
            mix_to(m, math_node(nt, "SUBTRACT", 1.0, math_node(nt, "EXPONENT", math_node(nt, "MULTIPLY", cd.outputs["View Distance"], -1 / (far * (1.6 if m.name.endswith("-light") else 1))))), view_colour(nt))
        # the surface from below: a bright, broken ceiling
        c = bpy.data.materials.new("ceiling")
        c.use_nodes = True
        nt = c.node_tree
        N, L = nt.nodes.new, nt.links.new
        geo, no, rp, cd, tm, drift = N("ShaderNodeNewGeometry"), N("ShaderNodeTexVoronoi"), N("ShaderNodeValToRGB"), N("ShaderNodeCameraData"), N("ShaderNodeVectorMath"), N("ShaderNodeCombineXYZ")
        no.feature = "SMOOTH_F1"
        no.inputs["Scale"].default_value = .55
        drift.inputs["Z"].driver_add("default_value").driver.expression = "frame*.05"
        L(geo.outputs["Position"], tm.inputs[0])
        L(drift.outputs[0], tm.inputs[1])
        L(tm.outputs[0], no.inputs["Vector"])
        L(no.outputs["Distance"], rp.inputs[0])
        e = rp.color_ramp.elements
        e[0].position, e[0].color, e[1].position, e[1].color = .10, (.10 * dim, .42 * dim, .44 * dim, 1), .85, (.80 * dim, 1.0 * dim, .95 * dim, 1)
        em = N("ShaderNodeEmission")
        L(rp.outputs[0], em.inputs["Color"])
        L(em.outputs[0], next(k for k in nt.nodes if k.type == "OUTPUT_MATERIAL").inputs["Surface"])
        mix_to(c, math_node(nt, "SUBTRACT", 1.0, math_node(nt, "EXPONENT", math_node(nt, "MULTIPLY", cd.outputs["View Distance"], -1 / 20))), view_colour(nt))
        k = G.mesh("ceiling", [(-150, -150, 0), (150, -150, 0), (150, 150, 0), (-150, 150, 0)], [(0, 1, 2, 3)], c)
        k.visible_shadow = k.visible_diffuse = k.visible_glossy = False

    def pose(self, gone, sec, shoal=(3.2, -2.5, -4.0)):
        """gone: metres she has come. sec: seconds."""
        self.bed.location.y = gone
        for o, p, w in self.weeds:
            o.rotation_euler = (.16 * math.sin(sec * w + p) - .06, .10 * math.sin(sec * w * .7 + p * 2), p)
        for o, q, p, w in self.shoal:
            a = sec * .33 * w
            o.location = V(*shoal) + q + V(.25 * math.sin(a * 2 + p), .5 * math.sin(a + p), .12 * math.sin(a * 3 + p))
            o.rotation_euler = (.1 * math.sin(a * 3 + p), 0, .20 * math.sin(a * 2 + p) + .13 * math.sin(sec * 14 * w + p))


class Bubbles:
    """each: (birth in seconds, start, size). They rise, wander and grow, and break at the surface."""

    def __init__(self, each, rise=.9):
        self.e, self.rise = each, rise
        self.b, self.p, self.s = np.array([q[0] for q in each]), np.array([q[1] for q in each], float), np.array([q[2] for q in each])
        r = np.random.default_rng(8)
        self.ph = r.uniform(0, 6.28, (len(each), 2))
        o, f = [], []
        for i in range(4):
            for j in range(6):
                a, b = math.pi * i / 3, math.tau * j / 6
                o.append((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a) * .8))
        for i in range(3):
            for j in range(6):
                f.append((i * 6 + j, (i + 1) * 6 + j, (i + 1) * 6 + (j + 1) % 6, i * 6 + (j + 1) % 6))
        self.o, n = np.array(o), len(each)
        self.ob = G.mesh("bubbles", [(0, 0, 0)] * (24 * n), [tuple(i + 24 * k for i in q) for k in range(n) for q in f], G.matt("bubbles", (.72, .92, .90), .1), True)

    def pose(self, sec, flow, base=0.0):
        a = sec - self.b
        q = self.p.copy()
        q[:, 2] += base + self.rise * a * (1 + .5 * np.clip(a, 0, 2))
        q[:, 1] += flow * a
        q[:, 0] += .07 * np.sin(a * 5 + self.ph[:, 0]) * np.clip(a, 0, 1)
        q[:, 1] += .07 * np.sin(a * 4.3 + self.ph[:, 1]) * np.clip(a, 0, 1)
        s = np.where((a > 0) & (q[:, 2] < -.03), self.s, 0) * np.clip(a / .12, 0, 1) * (1 + .12 * np.clip(a, 0, 4))
        co = q[:, None] + self.o[None] * s[:, None, None]
        self.ob.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
        self.ob.data.update()


def ease(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def arm_wave(p, sec, lean=0):
    """The one in the hatch: one hand on the rim, the other shading the eyes, then a wave."""
    p.start()
    p.leg_to("l", V(.10, .0, .09))
    p.leg_to("r", V(-.10, .0, .09))
    p.arm_to("r", V(-.27, -.12, 1.16), V(-.7, .5, -.4), V(.1, -1, -.1), V(0, 0, -1), 15)
    w = .5 + .5 * math.sin(sec * 5.0)
    p.arm_to("l", V(.36 + .12 * w, -.10, 1.72 + .05 * (1 - abs(2 * w - 1))), V(.8, .2, -.5), V(.25 * (w - .5), 0, 1), V(0, -1, 0), 8)
    p.apply()
