"""Moving water for the films: small waves, foam that rides with the water, and drops thrown up by paddles or oars. The boat stays put and the water runs aft (+Y).
Everything repeats after `span` metres, so a film made of whole spans joins on to itself."""
import math

import bpy
import numpy as np

import stage as G


def lattice(seed, nx, ny):
    return np.random.default_rng(seed).random((nx, ny), dtype=np.float32)


def noise(L, x, y):
    """Smooth value noise on a lattice that wraps both ways; x, y in cells."""
    nx, ny = L.shape
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    a, b, c, d = L[i % nx, j % ny], L[(i + 1) % nx, j % ny], L[i % nx, (j + 1) % ny], L[(i + 1) % nx, (j + 1) % ny]
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


class Water:
    """span: metres of water that pass before it repeats. foam(x, y, t) -> 0..1, how likely foam is there; lift(x, y, t) -> metres the boat pushes the water up or down."""

    def __init__(self, span, foam, lift, col=(.035, .150, .165), wave=.05, near=(14, 22), centre=(0, 0), n=(300, 420)):
        self.span, self.foam, self.lift, self.wave = span, foam, lift, wave
        s = lambda m, reach: (lambda q: np.sign(q) * (np.abs(q) * reach * .55 + np.abs(q) ** 7 * reach * 5))(np.linspace(-1, 1, m))
        gx, gy = np.meshgrid(s(n[0], near[0]) + centre[0], s(n[1], near[1]) + centre[1], indexing="ij")
        self.x, self.y = gx.ravel().astype(np.float32), gy.ravel().astype(np.float32)
        idx = np.arange(n[0] * n[1]).reshape(n)
        f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        me = self.me = bpy.data.meshes.new("water")
        me.vertices.add(len(self.x))
        me.loops.add(f.size)
        me.polygons.add(len(f))
        me.loops.foreach_set("vertex_index", f.ravel().astype(np.int32))
        me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
        me.update(calc_edges=True)
        me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
        me.attributes.new("foam", "FLOAT", "POINT")
        m = bpy.data.materials.new("water")
        m.use_nodes = True
        N, L = m.node_tree.nodes.new, m.node_tree.links.new
        b = m.node_tree.nodes["Principled BSDF"]
        at, mix, mr = N("ShaderNodeAttribute"), N("ShaderNodeMix"), N("ShaderNodeMapRange")
        at.attribute_name = "foam"
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value, mix.inputs["B"].default_value = (*col, 1), (.80, .84, .80, 1)
        L(at.outputs["Fac"], mix.inputs["Factor"])
        L(mix.outputs["Result"], b.inputs["Base Color"])
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .22, .9
        L(at.outputs["Fac"], mr.inputs["Value"])
        L(mr.outputs["Result"], b.inputs["Roughness"])
        b.inputs["Specular IOR Level"].default_value = .35
        me.materials.append(m)
        o = bpy.data.objects.new("water", me)
        bpy.context.scene.collection.objects.link(o)
        r = np.random.default_rng(5)
        self.waves = []
        for k in range(16):                                        # each wave fits the span a whole number of times
            c = int(r.integers(1, max(3, int(span / 1.1))))
            a = r.uniform(-1.2, 1.2) * c / span
            lam = 1 / math.hypot(a, c / span)
            self.waves.append((2 * math.pi * a, 2 * math.pi * c / span, r.uniform(0, 6.28), min(lam / 5, 1), int(r.integers(-1, 2))))
        self.La, self.Lb = lattice(1, 64, max(2, round(span / .55))), lattice(2, 128, max(2, round(span / .20)))

    def pose(self, t):
        """t: how many spans have gone by."""
        x, y = self.x, self.y
        yy = y - t * self.span
        z = sum(h * np.sin(a * x + b * yy + p + 2 * math.pi * q * t) for a, b, p, h, q in self.waves) * self.wave / 2.2
        z = z * ss(400, 10, np.hypot(x, y)) + self.lift(x, y, t)
        n = noise(self.La, x / .55 + 300, yy / self.span * self.La.shape[1] + 300) * .55 + noise(self.Lb, x / .2 + 300, yy / self.span * self.Lb.shape[1] + 300) * .45
        k = np.clip(self.foam(x, y, t), 0, 1)
        fo = ss(1.02 - k, 1.22 - k, n + .12) * (k > .01)
        z = z + fo * .035
        co = np.stack([x, y, z], -1).astype(np.float32)
        self.me.vertices.foreach_set("co", co.ravel())
        self.me.attributes["foam"].data.foreach_set("value", fo.astype(np.float32))
        self.me.update()


class Drops:
    """Water thrown up. each: (birth 0..1 within a turn, (x, y, z), (vx, vy, vz), size); `every` seconds a turn."""

    def __init__(self, each, every, name="drops"):
        self.e, self.every = each, every
        self.b = np.array([q[0] for q in each])
        self.p, self.v = np.array([q[1] for q in each], float), np.array([q[2] for q in each], float)
        self.s = np.array([q[3] for q in each])
        o = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
        f = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
        self.o = o
        n = len(each)
        self.ob = G.mesh(name, [(0, 0, 0)] * (6 * n), [tuple(i + 6 * k for i in q) for k in range(n) for q in f], G.matt(name, (.80, .86, .84), .3))
        self.ob.data.polygons.foreach_set("use_smooth", np.ones(8 * n, bool))

    def pose(self, t, flow=0.0):
        """t in turns; flow: how fast the water carries a drop aft once it is thrown (m/s)."""
        a = ((t - self.b) % 1.0) * self.every
        q = self.p + self.v * a[:, None]
        q[:, 2] -= 4.9 * a ** 2
        q[:, 1] += flow * a
        s = np.where(q[:, 2] > -.02, self.s, 0) * np.clip(a / .05, 0, 1)
        d = self.v.copy()
        d[:, 2] -= 9.8 * a
        co = q[:, None, :] + self.o[None] * s[:, None, None]
        co[:, 4] += d * (s * .22)[:, None]                          # stretched along the way it flies
        co[:, 5] -= d * (s * .22)[:, None]
        self.ob.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
        self.ob.data.update()
