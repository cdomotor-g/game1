"""Lights, water, track, people and dogs for the pictures and films of the third batch of vehicles (show.py). The light is the game's own, as in ../airships/preview.py."""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PEOPLE = os.path.join(ROOT, "assets", "models", "quaternius-universal-people")
V = lambda *p: Vector(p)


def reset(samples=12):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device, c.samples, c.use_denoising, c.diffuse_bounces, c.max_bounces = "CPU", samples, True, 0, 6
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    sc.world = bpy.data.worlds.new("sky")
    sc.world.use_nodes = True
    nt = sc.world.node_tree
    N, L = nt.nodes.new, nt.links.new
    bg = nt.nodes["Background"]
    tc, sep, mr, mix, lp, seen = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMapRange"), N("ShaderNodeMix"), N("ShaderNodeLightPath"), N("ShaderNodeMix")
    mix.data_type = seen.data_type = "RGBA"
    mix.inputs["A"].default_value, mix.inputs["B"].default_value = (0x44 / 255, 0x40 / 255, 0x33 / 255, 1), (1, 1, 1, 1)
    seen.inputs["B"].default_value = (1.05, 1.12, 1.16, 1)
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1.0, 1.0
    L(tc.outputs["Generated"], sep.inputs["Vector"])
    L(sep.outputs["Z"], mr.inputs["Value"])
    L(mr.outputs["Result"], mix.inputs["Factor"])
    L(lp.outputs["Is Camera Ray"], seen.inputs["Factor"])
    L(mix.outputs["Result"], seen.inputs["A"])
    L(seen.outputs["Result"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.55
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 0.5 * math.pi, math.radians(3)
    sun.rotation_euler = V(30, -20, 60).to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.clip_start = 0.05
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc


def matt(name, col, gloss=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = 1.0 if gloss is None else gloss
    b.inputs["Specular IOR Level"].default_value = 0.0 if gloss is None else 0.5
    return m


def load(path):
    """Import a .glb the way the game shows it: no shine, and its vertex colours read as linear."""
    before, mats, meshes = set(bpy.data.objects), set(bpy.data.materials), set(bpy.data.meshes)
    bpy.ops.import_scene.gltf(filepath=path)
    for m in set(bpy.data.materials) - mats:
        if m.use_nodes and "Principled BSDF" in m.node_tree.nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
    for me in set(bpy.data.meshes) - meshes:
        for ca in list(me.color_attributes):
            if ca.data_type != "BYTE_COLOR":
                continue
            name, n = ca.name, len(ca.data)
            buf = np.empty(n * 4, np.float32)
            ca.data.foreach_get("color", buf)
            c = buf.reshape(n, 4)
            rgb = np.clip(c[:, :3], 0, 1)
            c[:, :3] = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(rgb, 1 / 2.4) - 0.055)
            me.color_attributes.remove(ca)
            me.color_attributes.new(name, "FLOAT_COLOR", "CORNER").data.foreach_set("color", c.ravel())
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        o.rotation_mode = "XYZ"
        if "-far" in o.name:                                        # the copy for a long way off
            o.hide_render = True
    return {o.name.split(".")[0]: o for o in reversed(new)}, new


def aim(cam, tgt, dist, az, el, lens=45):
    az, el, tgt = math.radians(az), math.radians(el), Vector(tgt)
    cam.location = tgt + V(math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)) * dist
    cam.data.lens = lens
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()


def mesh(name, verts, faces, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(mat)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def boxes(name, items, mat):
    """Many boxes as one mesh: (centre, size, turn about Z)."""
    vs, fs = [], []
    for c, s, a in items:
        n = len(vs)
        for dz in (-1, 1):
            for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                x, y = dx * s[0] / 2, dy * s[1] / 2
                vs.append((c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a), c[2] + dz * s[2] / 2))
        fs += [[n + i for i in f] for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    return mesh(name, vs, fs, mat)


def ground(z, col, r=400):
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=r, fill_type="NGON", location=(0, 0, z))
    o = bpy.context.active_object
    o.data.materials.append(matt("ground", col))
    o.visible_diffuse = False
    return o


# ------------------------------------------------------------------ people: the game's own townsfolk, posed by hand (nothing is saved into their files)
class Person:
    """`put(bone, turn, at)` turns a bone (and all below it) from the rest pose, in the person's own space: facing -Y, feet at the origin, metres."""

    def __init__(self, name):
        _, new = load(os.path.join(PEOPLE, name + ".glb"))
        self.arm = next(o for o in new if o.type == "ARMATURE")
        for o in new:
            if o.type in ("LIGHT", "CAMERA") or (o.type == "MESH" and (o.name.startswith("Icosphere") or o.name.startswith("Cube"))):
                bpy.data.objects.remove(o, do_unlink=True)
        self.arm.animation_data_clear()
        self.bones = list(self.arm.data.bones)
        self.rest = {b.name: b.matrix_local.copy() for b in self.bones}
        self.h = {b.name: b.head_local.copy() for b in self.bones}
        self.par = {b.name: b.parent.name if b.parent else None for b in self.bones}
        self.order = []
        todo = [b for b in self.bones if b.parent is None]
        while todo:
            b = todo.pop(0)
            self.order.append(b.name)
            todo += list(b.children)
        self.D = {}

    def start(self):
        self.D = {}

    def d(self, b):
        while b is not None:
            if b in self.D:
                return self.D[b]
            b = self.par[b]
        return Matrix.Identity(4)

    def head(self, b):
        return self.d(self.par[b]) @ self.h[b] if self.par[b] else self.h[b].copy()

    def put(self, b, rot, at=None):
        """rot: 3x3, from rest, in the person's space. at: where the bone's head goes (where its parent leaves it, if not given)."""
        p = self.head(b) if at is None else Vector(at)
        self.D[b] = Matrix.Translation(p) @ rot.to_4x4() @ Matrix.Translation(-self.h[b])

    def turn(self, b, axis, deg):
        """Turn on top of what the parent does."""
        self.put(b, Matrix.Rotation(math.radians(deg), 3, axis) @ self.d(self.par[b]).to_3x3())

    @staticmethod
    def frame(d, pole):
        d = Vector(d).normalized()
        p = Vector(pole)
        p = (p - d * p.dot(d)).normalized()
        q = d.cross(p)
        return Matrix(((d.x, p.x, q.x), (d.y, p.y, q.y), (d.z, p.z, q.z)))

    def limb(self, upper, lower, end, target, pole, pole0):
        """Two-bone reach: `end`'s head goes to target, the joint bends toward pole. pole0: which way the joint bends at rest."""
        s, t = self.head(upper), Vector(target)
        a, b = (self.h[lower] - self.h[upper]).length, (self.h[end] - self.h[lower]).length
        L = min((t - s).length, (a + b) * .999)
        n = (t - s).normalized()
        p = Vector(pole)
        p = (p - n * p.dot(n)).normalized()
        c = (a * a + L * L - b * b) / (2 * a * L)
        k = s + n * a * c + p * a * math.sqrt(max(0, 1 - c * c))
        e = s + n * L
        self.put(upper, self.frame(k - s, p) @ self.frame(self.h[lower] - self.h[upper], pole0).transposed())
        self.put(lower, self.frame(e - k, p) @ self.frame(self.h[end] - self.h[lower], pole0).transposed())

    def arm_to(self, sd, target, elbow, fingers, palm, curl=62):
        """sd 'l' or 'r'. target: the wrist. fingers: the way the hand points. palm: the way the palm faces. curl: how far each finger joint closes."""
        x = 1 if sd == "l" else -1
        self.limb("upperarm_" + sd, "lowerarm_" + sd, "hand_" + sd, target, elbow, V(0, 1, 0))
        rot = self.frame(fingers, palm) @ self.frame(V(x, 0, 0), V(0, 0, -1)).transposed()
        self.put("hand_" + sd, rot)
        ax = Vector(fingers).cross(Vector(palm)).normalized()
        for f in ("index", "middle", "ring", "pinky"):
            for k in (1, 2, 3):
                self.turn("%s_0%d_%s" % (f, k, sd), ax, curl)
        for k in (2, 3):
            self.turn("thumb_0%d_%s" % (k, sd), ax, curl * .45)

    def leg_to(self, sd, ankle, knee=V(0, -1, 0), toe=0.0):
        self.limb("thigh_" + sd, "calf_" + sd, "foot_" + sd, ankle, knee, V(0, -1, 0))
        self.put("foot_" + sd, Matrix.Rotation(math.radians(toe), 3, "X"))

    def apply(self):
        for b in self.order:
            p = self.d(self.par[b]) if self.par[b] else Matrix.Identity(4)
            r = self.rest[b]
            self.arm.pose.bones[b].matrix_basis = (p @ r).inverted() @ self.d(b) @ r

    def stand(self, loc, turn):
        self.arm.location = loc
        self.arm.rotation_mode = "XYZ"
        self.arm.rotation_euler = (0, 0, math.radians(turn))
