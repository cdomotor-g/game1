"""Stylised low-poly medieval house: timber frame, plaster, thatch, stone.

Run headless (see README.md):

    blender --background --python tools/blender/build_house.py -- [--out PATH] [--dump-atlas PNG]

One mesh, one material, one 512x512 texture atlas (generated here with numpy,
so nothing is downloaded and nothing needs baking). Bevelled beams and stones,
layered thatch with an uneven drip edge and a rounded ridge, window frames and
shutters, plank door with hinge straps, door steps, stone chimney with a cap.

Units are metres, the house stands on Z=0 centred on its footprint, the door
faces Blender -Y (glTF +Z) and the chimney stands on the +X gable end.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

SEED = 11
rng = random.Random(SEED)

# ------------------------------------------------------------------ dimensions
W, D = 5.0, 4.0
HW, HD = W / 2, D / 2
WALL_Z0 = 0.30
WALL_H = 2.45
PITCH = 1.0                      # rise per run of the roof (45 degrees)
EAVE = 0.55                      # thatch overhang past the long walls
GABLE = 0.35                     # thatch overhang past the gable ends
ROOF_HW = HD + EAVE
ZE = WALL_H - EAVE * PITCH       # height of the eave line, so thatch meets wall top
ZA = ZE + ROOF_HW * PITCH        # inner apex height
THATCH_T = 0.17
XL = HW + GABLE

DEFAULT_OUT = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..",
    "docs", "world", "models", "buildings", "house-timber-thatch.glb"))

# ------------------------------------------------------------------ texture atlas
ATLAS = 512
TILES = {  # name -> (x0, y0, x1, y1) in pixels, y up from the bottom
    "wood": (0, 256, 256, 512),
    "plaster": (256, 256, 512, 512),
    "thatch": (0, 0, 256, 256),
    "stone": (256, 128, 512, 256),
    "ashlar": (256, 40, 512, 128),
}
SWATCHES = [  # 32 x 40 px cells along the bottom right, solid colours
    (0.035, 0.028, 0.025),   # 0 dark: door recess, flue
    (0.15, 0.15, 0.17),      # 1 iron
    (0.12, 0.19, 0.24),      # 2 glass
]
INSET = 3


def vnoise(h, w, cy, cx, seed):
    r = np.random.default_rng(seed)
    g = r.random((cy + 2, cx + 2))
    ys = np.linspace(0, cy, h, endpoint=False)
    xs = np.linspace(0, cx, w, endpoint=False)
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = ys - y0, xs - x0
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a, b = g[y0][:, x0], g[y0][:, x0 + 1]
    c, d = g[y0 + 1][:, x0], g[y0 + 1][:, x0 + 1]
    top = a + (b - a) * fx[None, :]
    bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]


def fbm(h, w, cy, cx, octaves, seed):
    out, amp, tot = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        out += amp * vnoise(h, w, cy * 2 ** o, cx * 2 ** o, seed + o * 17)
        tot += amp
        amp *= 0.5
    return out / tot


def tex_wood(h=256, w=256):
    yy = np.arange(h)[:, None] / h
    warp = fbm(h, w, 20, 2, 4, 1)
    rings = 0.5 + 0.5 * np.sin(yy * np.pi * 2 * 11 + warp * 10)
    streak = fbm(h, w, 160, 6, 2, 5)
    v = np.clip(0.28 + 0.42 * rings + 0.5 * (streak - 0.5), 0, 1)
    dark, light = np.array((0.19, 0.115, 0.06)), np.array((0.47, 0.31, 0.17))
    col = dark + (light - dark) * v[..., None]
    xx = np.arange(w)[None, :] / w
    for cx, cy, rx, ry in ((0.3, 0.35, 0.06, 0.05), (0.72, 0.75, 0.05, 0.06)):
        blob = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))
        col *= (1 - 0.5 * blob)[..., None]
    return col


def tex_plaster(h=256, w=256):
    blotch = fbm(h, w, 4, 4, 4, 21) - 0.5
    fine = np.random.default_rng(3).random((h, w)) - 0.5
    base = np.array((0.84, 0.78, 0.64))
    col = base[None, None, :] * (1 + 0.30 * blotch[..., None] + 0.05 * fine[..., None])
    col[..., 2] *= 1 - 0.10 * np.clip(blotch, 0, 1)   # warm, dirtier patches
    damp = fbm(h, w, 3, 3, 2, 40)
    col *= (1 - 0.18 * np.clip(damp - 0.55, 0, 1) * 3)[..., None]
    return col


def tex_thatch(h=256, w=256):
    n = fbm(h, w, 3, 90, 3, 61)
    fine = vnoise(h, w, 6, 200, 62)
    v = np.clip(0.55 * n + 0.45 * fine, 0, 1) ** 1.3
    dark, light = np.array((0.40, 0.29, 0.12)), np.array((0.84, 0.68, 0.34))
    col = dark + (light - dark) * v[..., None]
    band = fbm(h, w, 9, 1, 2, 70)
    col *= (0.82 + 0.3 * band)[..., None]
    return col


def tex_stone(h=256, w=128):
    r = np.random.default_rng(81)
    k = 30
    pts = r.random((k, 2)) * (w, h)
    xx, yy = np.meshgrid(np.arange(w), np.arange(h))
    d = np.stack([(xx - px) ** 2 + (yy - py) ** 2 for px, py in pts]).astype(float)
    order = np.sort(d, axis=0)
    cell = np.argmin(d, axis=0)
    edge = np.clip((np.sqrt(order[1]) - np.sqrt(order[0])) / 5.0, 0, 1)
    tones = 0.40 + 0.22 * r.random(k)
    tint = (r.random((k, 3)) - 0.5) * 0.025
    col = tones[cell][..., None] + tint[cell] + np.array((0.035, 0.025, 0.0))
    col *= (0.70 + 0.30 * edge)[..., None]
    col *= (0.9 + 0.2 * fbm(h, w, 12, 24, 3, 82))[..., None]
    lichen = np.clip(fbm(h, w, 5, 9, 2, 83) - 0.62, 0, 1) * 3
    col[..., 1] += 0.025 * lichen
    return col


def tex_ashlar(h=88, w=256):
    r = random.Random(91)
    col = np.zeros((h, w, 3))
    x = 0
    joints = []
    while x < w:
        bw = r.randint(66, 110)
        tone = np.array((0.50, 0.48, 0.44)) * (0.82 + 0.3 * r.random())
        tone += np.array((r.uniform(-0.02, 0.02), 0, r.uniform(-0.02, 0.02)))
        col[:, x:x + bw] = tone
        joints.append(x)
        x += bw
    for j in joints:
        col[:, max(0, j - 1):j + 2] = (0.60, 0.57, 0.50)
    col[:3] = col[-3:] = (0.60, 0.57, 0.50)
    col *= (0.88 + 0.24 * fbm(h, w, 8, 32, 3, 92))[..., None]
    return col


def build_atlas():
    atlas = np.full((ATLAS, ATLAS, 3), 0.5)
    makers = {"wood": tex_wood, "plaster": tex_plaster, "thatch": tex_thatch,
              "stone": tex_stone, "ashlar": tex_ashlar}
    for name, (x0, y0, x1, y1) in TILES.items():
        atlas[y0:y1, x0:x1] = makers[name](y1 - y0, x1 - x0)
    for i, c in enumerate(SWATCHES):
        atlas[0:40, 256 + i * 32:256 + (i + 1) * 32] = c
    return np.clip(atlas, 0, 1)


def make_image(atlas):
    img = bpy.data.images.new("house_atlas", ATLAS, ATLAS, alpha=False)
    img.colorspace_settings.name = "sRGB"   # set before the pixels: changing it later wipes them
    rgba = np.concatenate([atlas, np.ones((ATLAS, ATLAS, 1))], axis=2).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    img.pack()
    return img


def tile_uv_rect(name):
    x0, y0, x1, y1 = TILES[name]
    return ((x0 + INSET) / ATLAS, (y0 + INSET) / ATLAS,
            (x1 - INSET) / ATLAS, (y1 - INSET) / ATLAS)


# ------------------------------------------------------------------ geometry
class Builder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        # BMesh reuses freed face slots, so "faces after index n" is not reliable.
        # Every primitive marks all existing faces done first; whatever is unmarked
        # afterwards is that primitive's.
        self.done = self.bm.faces.layers.int.new("done")

    # ---- UVs
    def assign(self, faces, tile, ref=1.0, orient=None):
        """Per-face box mapping into a tile of the atlas. `ref` is how many
        metres one tile covers; a face larger than that is squeezed to fit."""
        if tile.startswith("sw"):
            i = int(tile[2:])
            u, v = (256 + i * 32 + 16) / ATLAS, 20 / ATLAS
            for f in faces:
                for l in f.loops:
                    l[self.uv].uv = (u, v)
            return
        u0, v0, u1, v1 = tile_uv_rect(tile)
        tw, th = u1 - u0, v1 - v0
        ru, rv = ref if isinstance(ref, tuple) else (ref, ref)
        for f in faces:
            f.normal_update()
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            a, b = [i for i in range(3) if i != ax]
            pts = [(l.vert.co[a], l.vert.co[b]) for l in f.loops]
            ea = max(p[0] for p in pts) - min(p[0] for p in pts)
            eb = max(p[1] for p in pts) - min(p[1] for p in pts)
            if orient == "long" and eb > ea:
                pts = [(p[1], p[0]) for p in pts]
                ea, eb = eb, ea
            ea, eb = max(ea, 1e-6), max(eb, 1e-6)
            amin = min(p[0] for p in pts)
            bmin = min(p[1] for p in pts)
            fu, fv = ea / ru, eb / rv
            k = max(1.0, fu, fv)
            fu, fv = fu / k, fv / k
            ou, ov = rng.random() * (1 - fu), rng.random() * (1 - fv)
            for l, (pa, pb) in zip(f.loops, pts):
                l[self.uv].uv = (u0 + (ou + (pa - amin) / ea * fu) * tw,
                                 v0 + (ov + (pb - bmin) / eb * fv) * th)

    def quad(self, vs, want):
        a, b, c = vs[0].co, vs[1].co, vs[2].co
        if (b - a).cross(c - a).dot(want) < 0:
            vs = vs[::-1]
        return self.bm.faces.new(vs)

    # ---- primitives
    def box(self, tile, centre, size, rotm=None, bevel=0.0, edges="long", seg=1,
            ref=1.0, orient=None, jitter=0.0, smooth=False):
        bm = self.bm
        for f in bm.faces:
            f[self.done] = 1
        R = rotm.to_4x4() if rotm is not None else Matrix.Identity(4)
        m = (Matrix.Translation(Vector(centre)) @ R
             @ Matrix.Diagonal(Vector((size[0], size[1], size[2], 1.0))))
        verts = bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"]
        if jitter:
            for v in verts:
                v.co += Vector([rng.uniform(-jitter, jitter) for _ in range(3)])
        if bevel > 0:
            axis = max(range(3), key=lambda i: size[i])
            unit = Vector([1.0 if i == axis else 0.0 for i in range(3)])
            lv = R.to_3x3() @ unit
            sel = []
            for e in {e for v in verts for e in v.link_edges}:
                d = e.verts[1].co - e.verts[0].co
                if d.length < 1e-9:
                    continue
                d.normalize()
                if edges == "all":
                    sel.append(e)
                elif edges == "long" and abs(d.dot(lv)) > 0.97:
                    sel.append(e)
                elif edges == "vtop":
                    top = (e.verts[0].co.z > centre[2] and e.verts[1].co.z > centre[2])
                    if abs(d.z) > 0.97 or top:
                        sel.append(e)
            bmesh.ops.bevel(bm, geom=sel, offset=bevel, offset_type="OFFSET",
                            segments=seg, profile=0.5, affect="EDGES")
        faces = [f for f in bm.faces if not f[self.done]]
        self.assign(faces, tile, ref, orient)
        if smooth:
            for f in faces:
                f.smooth = True
        return faces

    def beam(self, p0, p1, depth, width, tile="wood", bevel=0.014):
        """A bevelled timber between two points (in a plane that is not horizontal-only)."""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        rotm = d.to_track_quat("X", "Z").to_matrix()
        return self.box(tile, (p0 + p1) / 2, (d.length, depth, width), rotm=rotm,
                        bevel=bevel, orient="long", ref=1.0)

    def wall_grid(self, origin, du, dv, nu, nv, want, jit, tile="plaster"):
        origin, du, dv = Vector(origin), Vector(du), Vector(dv)
        want = Vector(want)
        verts = []
        for j in range(nv + 1):
            row = []
            for i in range(nu + 1):
                p = origin + du * (i / nu) + dv * (j / nv)
                if 0 < i < nu and 0 < j < nv:
                    p += want * rng.uniform(-jit, jit)
                row.append(self.bm.verts.new(p))
            verts.append(row)
        u0, v0, u1, v1 = tile_uv_rect(tile)
        f = 0.8
        ou, ov = rng.random() * (1 - f), rng.random() * (1 - f)
        faces = []
        for j in range(nv):
            for i in range(nu):
                q = self.quad([verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]], want)
                for l in q.loops:
                    # recover grid position of each vertex for continuous UVs
                    for jj in (j, j + 1):
                        for ii in (i, i + 1):
                            if l.vert is verts[jj][ii]:
                                l[self.uv].uv = (u0 + (ou + ii / nu * f) * (u1 - u0),
                                                 v0 + (ov + jj / nv * f) * (v1 - v0))
                faces.append(q)
        return faces


# ------------------------------------------------------------------ the parts
def footing(B):
    B.box("stone", (0, 0, 0.14), (W - 0.2, D - 0.2, 0.28), ref=1.0)
    depth = 0.38

    def block(cx, cy, lx, ly):
        h = rng.uniform(0.29, 0.34)
        B.box("stone", (cx, cy, h / 2), (lx, ly, h), bevel=0.04, edges="vtop",
              jitter=0.012, ref=0.6)

    for sy in (-1, 1):
        x, end = -HW - 0.14, HW + 0.14
        while x < end - 0.05:
            L = min(rng.uniform(0.42, 0.68), end - x)
            if end - x - L < 0.3:
                L = end - x
            block(x + L / 2, sy * (HD + 0.16 - depth / 2), L - 0.03, depth)
            x += L
    for sx in (-1, 1):
        y, end = -(HD - 0.22), HD - 0.22
        while y < end - 0.05:
            L = min(rng.uniform(0.42, 0.68), end - y)
            if end - y - L < 0.3:
                L = end - y
            block(sx * (HW + 0.16 - depth / 2), y + L / 2, depth, L - 0.03)
            y += L


def walls(B):
    z0, h = WALL_Z0, WALL_H - WALL_Z0
    B.wall_grid((-HW, -HD, z0), (W, 0, 0), (0, 0, h), 8, 4, (0, -1, 0), 0.012)
    B.wall_grid((HW, HD, z0), (-W, 0, 0), (0, 0, h), 8, 4, (0, 1, 0), 0.012)
    B.wall_grid((HW, -HD, z0), (0, D, 0), (0, 0, h), 6, 4, (1, 0, 0), 0.012)
    B.wall_grid((-HW, HD, z0), (0, -D, 0), (0, 0, h), 6, 4, (-1, 0, 0), 0.012)
    # gable triangles
    apex = WALL_H + HD * PITCH
    for sx in (-1, 1):
        vs = [B.bm.verts.new((sx * HW, -HD, WALL_H - 0.02)),
              B.bm.verts.new((sx * HW, HD, WALL_H - 0.02)),
              B.bm.verts.new((sx * HW, 0, apex))]
        f = B.quad(vs, (sx, 0, 0))
        u0, v0, u1, v1 = tile_uv_rect("plaster")
        for l in f.loops:
            y, z = l.vert.co.y, l.vert.co.z
            l[B.uv].uv = (u0 + (y + HD) / D * 0.8 * (u1 - u0),
                          v0 + (z - WALL_H) / (apex - WALL_H) * 0.5 * (v1 - v0) + 0.2 * (v1 - v0))


def timbers(B):
    t = 0.13            # beam depth
    off = HD + 0.035
    offx = HW + 0.035
    zs, zm, zp = WALL_Z0 + 0.07, 0.95, WALL_H - 0.07
    zh = WALL_H - WALL_Z0 - 0.0

    # corner posts, rounded
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * HW, sy * HD, (WALL_Z0 + WALL_H + 0.06) / 2),
                  (0.2, 0.2, WALL_H - WALL_Z0 + 0.06), bevel=0.05, seg=2,
                  orient="long", ref=1.0)

    def hx(cx, y, z, L, w=0.14, d=t):
        B.box("wood", (cx, y, z), (L, d, w), bevel=0.014, orient="long")

    def hy(x, cy, z, L, w=0.14, d=t):
        B.box("wood", (x, cy, z), (d, L, w), bevel=0.014, orient="long")

    def vt(x, y, z0, z1, w=0.12, d=t - 0.012, axis="x"):
        size = (w, d, z1 - z0) if axis == "x" else (d, w, z1 - z0)
        B.box("wood", (x, y, (z0 + z1) / 2), size, bevel=0.014, orient="long")

    # front (-Y): door in the middle, windows left and right
    y = -off
    hx(-1.475, y, zs, 1.85); hx(1.475, y, zs, 1.85)
    hx(-1.475, y, zm, 1.85); hx(1.475, y, zm, 1.85)
    hx(0, y, zp, 4.8)
    for sx in (-1, 1):
        vt(sx * 0.85, y, WALL_Z0, zp)
    # back (+Y): window in the middle, braces
    y = off
    hx(0, y, zs, 4.8); hx(0, y, zm, 4.8); hx(0, y, zp, 4.8)
    for x in (-0.75, 0.75):
        vt(x, y, WALL_Z0, zp)
    for sx in (-1, 1):
        B.beam((sx * 2.4, y, zs + 0.07), (sx * 1.6, y, zp - 0.07), t, 0.11)
    # gable walls (+-X)
    for sx in (-1, 1):
        x = sx * offx
        hy(x, 0, zs, 3.6); hy(x, 0, zm, 3.6); hy(x, 0, zp, 3.6)
        vt(x, 0, WALL_Z0, zp, axis="y")
        for sy in (-1, 1):
            B.beam((x, sy * 1.8, zs + 0.07), (x, sy * 0.45, zp - 0.07), t, 0.11)
        # in the gable triangle
        hgt = HD * PITCH
        if sx == -1:
            vt(x, 0, WALL_H, WALL_H + hgt - 0.12, axis="y", w=0.12)   # king post
        zc = WALL_H + 0.95
        hy(x, 0, zc, 2.0 * (HD - 0.95 / PITCH) - 0.05, w=0.12)        # collar
        for sy in (-1, 1):
            B.beam((x, sy * (HD - 0.1), WALL_H + 0.1), (x, sy * 0.25, zc - 0.05), t, 0.1)


def window(B, cx, sgn):
    zc = 1.45
    yf = sgn * (HD + 0.045)
    B.box("sw2", (cx, sgn * (HD + 0.012), zc), (0.6, 0.03, 0.7))
    for sx in (-1, 1):
        B.box("wood", (cx + sx * 0.335, yf, zc), (0.07, 0.10, 0.84), bevel=0.012, orient="long")
    for sz in (-1, 1):
        B.box("wood", (cx, yf, zc + sz * 0.385), (0.74, 0.10, 0.07), bevel=0.012, orient="long")
    B.box("wood", (cx, yf, zc), (0.04, 0.08, 0.7), orient="long")
    B.box("wood", (cx, yf, zc), (0.6, 0.08, 0.04), orient="long")
    B.box("wood", (cx, sgn * (HD + 0.085), 1.02), (0.92, 0.17, 0.075), bevel=0.015, edges="all")
    # shutters, swung open
    ang = math.radians(40)
    for sx in (-1, 1):
        d = Vector((sx * math.cos(ang), sgn * math.sin(ang), 0))
        hinge = Vector((cx + sx * 0.39, sgn * (HD + 0.09), zc))
        c = hinge + d * 0.18
        rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
        B.box("wood", tuple(c), (0.36, 0.035, 0.80), rotm=rot, bevel=0.008, orient="long")
        for sz in (-0.25, 0.25):
            B.box("wood", (c.x, c.y, zc + sz), (0.34, 0.06, 0.07), rotm=rot, orient="long")


def door(B):
    yc = -(HD + 0.02)
    B.box("sw0", (0, -HD - 0.005, 1.2), (0.9, 0.04, 1.8))
    for i in range(4):
        x = -0.3225 + i * 0.215
        B.box("wood", (x, yc, 1.2), (0.205, 0.07, 1.78), bevel=0.012, orient="long")
    face = yc - 0.035
    for z in (0.75, 1.65):
        B.box("sw1", (-0.13, face - 0.008, z), (0.6, 0.016, 0.07))
        B.box("sw1", (-0.44, face - 0.012, z), (0.06, 0.04, 0.1))
    B.box("sw1", (0.3, face - 0.012, 1.1), (0.05, 0.03, 0.16))
    for sx in (-1, 1):
        B.box("wood", (sx * 0.52, -(HD + 0.04), 1.24), (0.14, 0.12, 1.88), bevel=0.014, orient="long")
    B.box("wood", (0, -(HD + 0.04), 2.2), (1.22, 0.12, 0.15), bevel=0.014, orient="long")
    # steps
    B.box("stone", (0, -(HD + 0.33), 0.15), (1.2, 0.34, 0.30), bevel=0.03, edges="vtop", ref=0.6, jitter=0.006)
    B.box("stone", (0, -(HD + 0.72), 0.075), (1.5, 0.44, 0.15), bevel=0.03, edges="vtop", ref=0.6, jitter=0.006)


def thatch(B):
    K, N = 6, 8
    for s in (-1, 1):
        n_out = Vector((0, s * PITCH, 1)).normalized()
        d_up = Vector((0, -s, PITCH)).normalized()

        def P(t, x):
            return Vector((x, s * ROOF_HW * (1 - t), ZE + ROOF_HW * PITCH * t))

        xs = [-XL + 2 * XL * i / N for i in range(N + 1)]
        for k in range(K):
            t_low = k / K * 0.98
            t_high = min(1.0, t_low + 1.55 / K)
            out = THATCH_T + 0.04 * k          # upper courses stand proud of lower ones
            Ao, Ai, Bo, Bi = [], [], [], []
            for x in xs:
                dt = rng.uniform(-0.03, 0.03)
                thick = out * rng.uniform(0.8, 1.3)
                xj = x + (rng.uniform(-0.03, 0.03) if abs(x) < XL - 0.01 else 0)
                Pl = P(max(0.0, t_low + dt), xj)
                Ai.append(B.bm.verts.new(Pl))
                Ao.append(B.bm.verts.new(Pl + n_out * thick))
                Ph = P(t_high, x)
                Bi.append(B.bm.verts.new(Ph))
                Bo.append(B.bm.verts.new(Ph + n_out * out))
            faces = []
            for i in range(N):
                faces.append(B.quad([Ao[i], Ao[i + 1], Bo[i + 1], Bo[i]], n_out))
                faces.append(B.quad([Ai[i], Ai[i + 1], Ao[i + 1], Ao[i]], -d_up))
            B.assign(faces, "thatch", ref=1.0)
        # underside of the whole slope, seen from below at the eave and gable overhang
        for sx in (-1, 1):
            e = [B.bm.verts.new(P(0, sx * (XL - 0.02))),
                 B.bm.verts.new(P(1, sx * (XL - 0.02))),
                 B.bm.verts.new(P(1, sx * (XL - 0.02)) + n_out * 0.36),
                 B.bm.verts.new(P(0, sx * (XL - 0.02)) + n_out * 0.22)]
            B.assign([B.quad(e, (sx, 0, 0))], "thatch", ref=1.0)
        us = [B.bm.verts.new(P(0, -XL)), B.bm.verts.new(P(0, XL)),
              B.bm.verts.new(P(1, XL)), B.bm.verts.new(P(1, -XL))]
        B.assign([B.quad(us, -n_out)], "wood", ref=2.0)

    # solid deck under the thatch so nothing shows through
    pr = [(-HD, WALL_H - 0.3), (HD, WALL_H - 0.3), (HD, WALL_H - 0.02), (0, WALL_H - 0.02 + HD * PITCH),
          (-HD, WALL_H - 0.02)]
    x0, x1 = -HW + 0.06, HW - 0.06
    a = [B.bm.verts.new((x0, y, z)) for y, z in pr]
    b = [B.bm.verts.new((x1, y, z)) for y, z in pr]
    fs = [B.quad(a, (-1, 0, 0)), B.quad(b, (1, 0, 0))]
    for i in range(5):
        j = (i + 1) % 5
        mid = Vector((0, (pr[i][0] + pr[j][0]) / 2, (pr[i][1] + pr[j][1]) / 2))
        out = Vector((0, mid.y, mid.z - (WALL_H - 0.1)))
        fs.append(B.quad([a[i], a[j], b[j], b[i]], out))
    B.assign(fs, "wood", ref=1.5)

    # rounded ridge roll, a little lumpy
    zc = ZA + THATCH_T + 0.07
    M, S = 9, 8
    rings = []
    for m in range(M):
        x = -XL - 0.04 + (2 * XL + 0.08) * m / (M - 1)
        r = 0.31 * (1 + rng.uniform(-0.07, 0.07))
        if m in (0, M - 1):
            r *= 0.85
        ring = []
        for sidx in range(S):
            a_ = 2 * math.pi * sidx / S + math.pi / S
            rr = r * (1 + rng.uniform(-0.04, 0.04))
            ring.append(B.bm.verts.new((x, math.cos(a_) * rr * 1.1, zc + math.sin(a_) * rr)))
        rings.append(ring)
    faces = []
    for m in range(M - 1):
        for sidx in range(S):
            j = (sidx + 1) % S
            ctr = Vector((0, 0, zc))
            mid = (rings[m][sidx].co + rings[m][j].co) / 2 - ctr
            mid.x = 0
            faces.append(B.quad([rings[m][sidx], rings[m][j], rings[m + 1][j], rings[m + 1][sidx]], mid))
    faces.append(B.quad(rings[0][::-1], (-1, 0, 0)))
    faces.append(B.quad(rings[-1], (1, 0, 0)))
    B.assign(faces, "thatch", ref=1.0)
    for f in faces[:-2]:
        f.smooth = True


def chimney(B):
    cx = HW + 0.02 + 0.4
    z = 0.0
    for i in range(12):
        h = 0.43 + rng.uniform(-0.02, 0.02)
        wx = 0.8 if i < 10 else 0.74
        wy = 1.0 if i < 10 else 0.94
        B.box("ashlar", (cx + rng.uniform(-0.012, 0.012), rng.uniform(-0.012, 0.012), z + h / 2),
              (wx + rng.uniform(-0.02, 0.02), wy + rng.uniform(-0.02, 0.02), h - 0.015),
              bevel=0.025, edges="vtop", ref=(1.3, 0.45), jitter=0.006)
        z += h
    # cap: overhanging slab with a dark flue
    B.box("stone", (cx, 0, z + 0.07), (1.0, 1.2, 0.14), bevel=0.03, edges="all", ref=0.8)
    B.box("sw0", (cx, 0, z + 0.145), (0.52, 0.72, 0.01))


def build():
    B = Builder()
    footing(B)
    walls(B)
    timbers(B)
    window(B, -1.475, -1)
    window(B, 1.475, -1)
    window(B, 0.0, 1)
    door(B)
    thatch(B)
    chimney(B)
    return B


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else DEFAULT_OUT

    bpy.ops.wm.read_factory_settings(use_empty=True)
    atlas = build_atlas()
    img = make_image(atlas)
    if "--dump-atlas" in argv:
        img.filepath_raw = os.path.abspath(argv[argv.index("--dump-atlas") + 1])
        img.file_format = "PNG"
        img.save()

    B = build()
    bmesh.ops.triangulate(B.bm, faces=B.bm.faces[:])
    tris = len(B.bm.faces)
    mesh = bpy.data.meshes.new("house")
    B.bm.to_mesh(mesh)
    B.bm.free()

    mat = bpy.data.materials.new("house")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Metallic"].default_value = 0.0
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("house", mesh)
    bpy.context.scene.collection.objects.link(obj)

    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_jpeg_quality=82,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
    )
    print("HOUSE_TRIANGLES", tris)
    print("HOUSE_BYTES", os.path.getsize(out))
    print("HOUSE_OUT", out)


main()
