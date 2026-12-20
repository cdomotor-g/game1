"""Stylised low-poly medieval house: timber frame, plaster, thatch, stone.

Run headless (see README.md):

    blender --background --python tools/blender/build_house.py -- [--out PATH] [--dump-atlas PNG]

One mesh, one material, one texture atlas (512 x 512 here; newer buildings use 1024; generated here with numpy,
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
# the timber house's built hall (data/buildings.json): 9.34 m long (the ridge runs along it), 4.25 m wide at the
# gable ends, two storeys. The door is on a gable end; gable_front() turns the model so that end is the front.
W, D = 9.34, 4.25
HW, HD = W / 2, D / 2
WALL_Z0 = 0.30
WALL_H = 5.7                     # two storeys of 2.7 m above the footing
PITCH = 1.28                     # rise per run of the roof: about 52 degrees, steep thatch
EAVE = 0.55                      # thatch overhang past the long walls
GABLE = 0.35                     # thatch overhang past the gable ends
ROOF_HW = HD + EAVE
ZE = WALL_H - EAVE * PITCH       # height of the eave line, so thatch meets wall top
ZA = ZE + ROOF_HW * PITCH        # inner apex height
THATCH_T = 0.22                  # a thick, rounded edge
STEP = 0.025                     # each course stands this much proud of the one below: shallow, even steps
SPIKES = 4                       # straw ends per thatch segment on each lip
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
    (0.13, 0.16, 0.16),      # 2 leaded glass, slate
    (0.60, 0.21, 0.14),      # 3 door red
    (0.52, 0.17, 0.11),      # 4 door red, a shade darker
]
INSET = 3
SW_X0, SW_CELL, SW_H = 256, 32, 40          # the swatch strip, bottom right of the atlas (px); common.layout scales it with the atlas
ATLAS_JPG = []
JPEG_Q = 90                      # atlas JPEG quality; common.layout lowers it for a 1024 atlas
PADBYTE = bytes(1)
KIND = {"wood": 1, "plaster": 2, "thatch": 3, "stone": 4, "ashlar": 5}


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
    """Silvered grey-brown oak: weathered, fine grain."""
    yy = np.arange(h)[:, None] / h
    warp = fbm(h, w, 20, 2, 4, 1)
    rings = 0.5 + 0.5 * np.sin(yy * np.pi * 2 * 11 + warp * 10)
    streak = fbm(h, w, 160, 6, 2, 5)
    v = np.clip(0.30 + 0.42 * rings + 0.5 * (streak - 0.5), 0, 1)
    dark, light = np.array((0.30, 0.26, 0.21)), np.array((0.63, 0.57, 0.49))
    col = dark + (light - dark) * v[..., None]
    xx = np.arange(w)[None, :] / w
    for cx, cy, rx, ry in ((0.3, 0.35, 0.06, 0.05), (0.72, 0.75, 0.05, 0.06)):
        blob = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))
        col *= (1 - 0.5 * blob)[..., None]
    return col


def tex_plaster(h=256, w=256):
    blotch = fbm(h, w, 4, 4, 4, 21) - 0.5
    fine = np.random.default_rng(3).random((h, w)) - 0.5
    base = np.array((0.88, 0.83, 0.70))
    col = base[None, None, :] * (1 + 0.30 * blotch[..., None] + 0.05 * fine[..., None])
    col[..., 2] *= 1 - 0.10 * np.clip(blotch, 0, 1)   # warm, dirtier patches
    damp = fbm(h, w, 3, 3, 2, 40)
    col *= (1 - 0.18 * np.clip(damp - 0.55, 0, 1) * 3)[..., None]
    return col


THATCH_DARK = np.array((0.56, 0.39, 0.14))      # old, weathered straw
THATCH_LIGHT = np.array((0.93, 0.74, 0.30))     # fresh, golden straw
THATCH_BLEACH = np.array((0.96, 0.83, 0.48))    # sun-bleached strands


def tex_thatch(h=256, w=256):
    n = fbm(h, w, 3, 90, 3, 61)
    fine = vnoise(h, w, 6, 200, 62)
    v = np.clip(0.55 * n + 0.45 * fine, 0, 1) ** 1.1
    col = THATCH_DARK + (THATCH_LIGHT - THATCH_DARK) * v[..., None]
    # sun-bleached strands worked through the whole thatch
    bl = np.clip((fbm(h, w, 4, 70, 2, 66) - 0.46) * 4.0, 0, 1)
    col = col + (THATCH_BLEACH - col) * (0.75 * bl)[..., None]
    band = fbm(h, w, 9, 1, 2, 70)
    col *= (0.92 + 0.16 * band)[..., None]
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
    img.file_format = "JPEG"
    img.colorspace_settings.name = "sRGB"   # set before the pixels: changing it later wipes them
    rgba = np.concatenate([atlas, np.ones((ATLAS, ATLAS, 1))], axis=2).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    # Round-trip through a real .jpg on disk: the exporter's AUTO mode then embeds the
    # JPEG as is (a generated image would be written as a 250 KB PNG).
    import tempfile
    path = os.path.join(tempfile.mkdtemp(prefix="house_atlas_"), "house_atlas.jpg")
    bpy.context.scene.render.image_settings.quality = JPEG_Q
    ATLAS_JPG[:] = [path]
    img.filepath_raw = path
    img.file_format = "JPEG"
    if JPEG_Q != 90:
        # a chosen quality: save through the scene's render settings, with a neutral colour view so the pixels are unchanged
        sc = bpy.context.scene
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.color_mode = "RGB"
        sc.render.image_settings.quality = JPEG_Q
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        img.save_render(path, scene=sc)
    else:
        img.save()
    img.source = "FILE"
    img.reload()
    img.pack()
    return img


STRAW_W, STRAW_H = 512, 128


def tex_straw():
    """Straw strands hanging from a solid top band, each ending at its own ragged length.
    RGBA; alpha is a hard cutout (the game uses alphaTest, never blending)."""
    r = random.Random(123)
    h, w = STRAW_H, STRAW_W
    img = np.zeros((h, w, 4))
    dark, light = THATCH_DARK, THATCH_LIGHT
    band = 22                                   # dense straw along the attached edge
    x = 0.0
    while x < w:
        sw = r.uniform(2.5, 6.0)
        length = (h - band) * (0.30 + 0.70 * r.random() ** 0.75) + band
        lean = r.uniform(-0.12, 0.12)
        # a mix of old dark, mid, fresh and bleached strands (few distinct tones keep the PNG small)
        shade = r.choice((0.0, 0.0, 0.2, 0.2, 0.4, 0.4, 0.6, 0.8, 1.0, 2.0))
        base = THATCH_BLEACH if shade > 1.5 else dark + (light - dark) * shade
        for row in range(h):
            y_from_top = h - 1 - row
            if y_from_top > length:
                continue
            f = y_from_top / length
            half = sw / 2 * (1 - 0.75 * f ** 3)      # tapers to a point
            cx = x + sw / 2 + lean * y_from_top
            for px in range(int(cx - half - 1), int(cx + half + 2)):
                if 0 <= px < w and abs(px + 0.5 - cx) <= half:
                    tone = base
                    img[row, px, :3] = tone
                    img[row, px, 3] = 1.0
        x += sw * r.uniform(0.55, 0.9)              # strands overlap
    img[h - band:, :, :3] = np.where(img[h - band:, :, 3:4] > 0, img[h - band:, :, :3],
                                     (dark + light) / 2 * 0.9)
    img[h - band:, :, 3] = 1.0
    return np.clip(img, 0, 1)


def make_straw_image():
    img = bpy.data.images.new("house_straw", STRAW_W, STRAW_H, alpha=True)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(tex_straw().astype(np.float32).ravel())
    img.file_format = "PNG"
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
        self.kind = self.bm.faces.layers.int.new("kind")    # which material a face is
        self.ends = self.bm.faces.layers.int.new("ends")    # beam end grain, weathered later
        self.col = self.bm.loops.layers.float_color.new("Color")

    # ---- UVs
    def assign(self, faces, tile, ref=1.0, orient=None):
        """Per-face box mapping into a tile of the atlas. `ref` is how many
        metres one tile covers; a face larger than that is squeezed to fit."""
        for f in faces:
            f[self.kind] = KIND.get(tile, 6)
        if tile.startswith("sw"):
            i = int(tile[2:])
            u, v = (SW_X0 + i * SW_CELL + SW_CELL // 2) / ATLAS, (SW_H // 2) / ATLAS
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
            elif orient == "long_v" and ea > eb:      # long side along the texture's v (strands run along it)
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
            ref=1.0, orient=None, jitter=0.0, smooth=False, ends=False):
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
        axis = max(range(3), key=lambda i: size[i])
        unit = Vector([1.0 if i == axis else 0.0 for i in range(3)])
        lv = R.to_3x3() @ unit
        if bevel > 0:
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
        if ends:
            for f in faces:
                f.normal_update()
                if abs(f.normal.dot(lv)) > 0.9:
                    f[self.ends] = 1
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
                q[self.kind] = 2
                faces.append(q)
        return faces


# ------------------------------------------------------------------ the parts
def footing(B):
    """A low course of dressed stone under the sill beam, all round."""
    B.box("stone", (0, 0, 0.14), (W - 0.2, D - 0.2, 0.28), ref=1.0)
    h = 0.30
    for sy in (-1, 1):
        B.box("ashlar", (0, sy * (HD + 0.06), h / 2), (W + 0.3, 0.3, h), bevel=0.03, edges="vtop", ref=(2.6, 0.5))
    for sx in (-1, 1):
        B.box("ashlar", (sx * (HW + 0.06), 0, h / 2), (0.3, D - 0.2, h), bevel=0.03, edges="vtop", ref=(2.6, 0.5))


def walls(B):
    z0, h = WALL_Z0, WALL_H - WALL_Z0
    nl, ng, nv = (8, 6, 4) if W < 6 else (12, 6, 6)
    B.wall_grid((-HW, -HD, z0), (W, 0, 0), (0, 0, h), nl, nv, (0, -1, 0), 0.012)
    B.wall_grid((HW, HD, z0), (-W, 0, 0), (0, 0, h), nl, nv, (0, 1, 0), 0.012)
    B.wall_grid((HW, -HD, z0), (0, D, 0), (0, 0, h), ng, nv, (1, 0, 0), 0.012)
    B.wall_grid((-HW, HD, z0), (0, -D, 0), (0, 0, h), ng, nv, (-1, 0, 0), 0.012)
    # gable triangles
    apex = WALL_H + HD * PITCH
    for sx in (-1, 1):
        vs = [B.bm.verts.new((sx * HW, -HD, WALL_H - 0.02)),
              B.bm.verts.new((sx * HW, HD, WALL_H - 0.02)),
              B.bm.verts.new((sx * HW, 0, apex))]
        f = B.quad(vs, (sx, 0, 0))
        f[B.kind] = 2
        u0, v0, u1, v1 = tile_uv_rect("plaster")
        for l in f.loops:
            y, z = l.vert.co.y, l.vert.co.z
            l[B.uv].uv = (u0 + (y + HD) / D * 0.8 * (u1 - u0),
                          v0 + (z - WALL_H) / (apex - WALL_H) * 0.5 * (v1 - v0) + 0.2 * (v1 - v0))


def curved_brace(B, p0, p1, plane, bow, depth=0.12, width=0.1, segs=3):
    """A brace that curves: from p0 (on the post) to p1 (on the beam), bowed `bow` m sideways in the wall's plane."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    perp = Vector((-d.z, 0, d.x)) if plane == "y" else Vector((0, -d.z, d.y))      # in the wall's own plane
    perp.normalize()
    c = (p0 + p1) / 2 + perp * bow
    pts = [(1 - t) ** 2 * p0 + 2 * t * (1 - t) * c + t * t * p1 for t in (i / segs for i in range(segs + 1))]
    for a, b in zip(pts, pts[1:]):
        B.beam(a, b, depth, width, bevel=0.0)


def timbers(B):
    t = 0.13            # beam depth
    off = HD + 0.035
    offx = HW + 0.035
    zs, zp = WALL_Z0 + 0.07, WALL_H - 0.07
    zf = 3.0            # the floor beam

    # corner posts, rounded, both storeys
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("wood", (sx * HW, sy * HD, (WALL_Z0 + WALL_H + 0.06) / 2),
                  (0.2, 0.2, WALL_H - WALL_Z0 + 0.06), bevel=0.05, seg=2,
                  orient="long", ref=1.0, ends=True)

    def hx(cx, y, z, L, w=0.17, d=t):
        B.box("wood", (cx, y, z), (L, d, w), bevel=0.014, orient="long", ends=True)

    def hy(x, cy, z, L, w=0.17, d=t):
        B.box("wood", (x, cy, z), (d, L, w), bevel=0.014, orient="long", ends=True)

    def vt(x, y, z0, z1, w=0.15, d=t - 0.012, axis="x"):
        size = (w, d, z1 - z0) if axis == "x" else (d, w, z1 - z0)
        B.box("wood", (x, y, (z0 + z1) / 2), size, bevel=0.014, orient="long")

    # the two long walls (+-Y): three bays, sill, floor beam, plate, posts between the bays, curved braces at the corners
    for sy in (-1, 1):
        y = sy * off
        for z in (zs, zp):
            hx(0, y, z, W + 0.4)
        hx(0, y, zf, W + 0.4, w=0.24)
        for x in (-W / 6, W / 6):
            vt(x, y, WALL_Z0, zp)
        for sx in (-1, 1):
            xc = sx * (HW - 0.1)
            for z0, z1 in ((zs + 0.1, zf - 0.07), (zf + 0.1, zp - 0.0)):
                curved_brace(B, (xc, y, z0 + 0.95), (sx * (HW - 1.15), y, z1 - 0.07), "y", -sx * 0.22)
    # the gable walls (+-X): the door end (-X) and the back (+X), two bays across
    for sx in (-1, 1):
        x = sx * offx
        hy(x, 0, zp, D + 0.4); hy(x, 0, zf, D + 0.4, w=0.24)
        if sx == -1:
            for sy in (-1, 1):                  # the sill stops at the door posts
                hy(x, sy * 1.47, zs, 1.7)
        else:
            hy(x, 0, zs, D + 0.4)
            vt(x, 0, WALL_Z0, zf - 0.07, axis="y")      # a post up the middle of the lower floor
        for sy in (-1, 1):                      # curved braces beside the door / at the corners, both floors
            for z0, z1 in ((zs + 0.1, zf - 0.07), (zf + 0.1, zp)):
                curved_brace(B, (x, sy * (HD - 0.1), z0 + 0.95), (x, sy * (HD - 0.95), z1 - 0.07), "x", -sy * 0.2)
        # in the gable triangle
        hgt = HD * PITCH
        if sx == -1:
            vt(x, 0, WALL_H, WALL_H + hgt - 0.12, axis="y", w=0.12)   # king post
        zc = WALL_H + 0.95
        hy(x, 0, zc, 2.0 * (HD - 0.95 / PITCH) - 0.05, w=0.12)        # collar
        for sy in (-1, 1):
            B.beam((x, sy * (HD - 0.1), WALL_H + 0.1), (x, sy * 0.25, zc - 0.05), t, 0.1)


def window(B, cx, sgn, zc=1.5, shutters=True):
    """A small leaded window: three lights (two mullions), slate glass, oak frame, board shutters if asked."""
    yf = sgn * (HD + 0.045)
    B.box("sw2", (cx, sgn * (HD + 0.012), zc), (0.52, 0.03, 0.66))
    for sx in (-1, 1):
        B.box("wood", (cx + sx * 0.29, yf, zc), (0.07, 0.10, 0.80), bevel=0.012, orient="long")
    for sz in (-1, 1):
        B.box("wood", (cx, yf, zc + sz * 0.37), (0.66, 0.10, 0.07), bevel=0.012, orient="long")
    for mx in (-0.085, 0.085):
        B.box("wood", (cx + mx, yf, zc), (0.03, 0.07, 0.66))
    B.box("wood", (cx, sgn * (HD + 0.08), zc - 0.43), (0.84, 0.15, 0.07))
    if shutters:                                   # board shutters, swung open
        ang = math.radians(40)
        for sx in (-1, 1):
            d = Vector((sx * math.cos(ang), sgn * math.sin(ang), 0))
            hinge = Vector((cx + sx * 0.36, sgn * (HD + 0.09), zc))
            c = hinge + d * 0.17
            rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
            B.box("wood", tuple(c), (0.32, 0.035, 0.76), rotm=rot)
            B.box("wood", (c.x, c.y, zc + 0.18), (0.3, 0.06, 0.07), rotm=rot, orient="long")


def door(B):
    """A red-painted plank door in an oak frame with one low stone threshold, centred."""
    yc = -(HD + 0.02)
    B.box("sw0", (0, -HD - 0.005, 1.2), (0.92, 0.04, 1.8))
    for i in range(4):
        x = -0.3375 + i * 0.225
        B.box("sw3" if i % 2 == 0 else "sw4", (x, yc, 1.2), (0.215, 0.07, 1.78))
    B.box("sw1", (0.33, yc - 0.045, 1.1), (0.05, 0.03, 0.16))          # the latch
    for sx in (-1, 1):
        B.box("wood", (sx * 0.52, -(HD + 0.04), 1.24), (0.14, 0.12, 1.88), bevel=0.014, orient="long", ends=True)
    B.box("wood", (0, -(HD + 0.04), 2.2), (1.22, 0.12, 0.15), bevel=0.014, orient="long", ends=True)
    B.box("stone", (0, -(HD + 0.3), 0.06), (1.3, 0.55, 0.12), bevel=0.03, edges="vtop", ref=0.6, jitter=0.006)


def sag(x):
    """The ridge dips a little in the middle: an old roof is never dead straight."""
    return 0.05 * (1 - (x / XL) ** 2)


def straw_card(B, tl, tr, bl, br, want):
    """One cutout card: top edge on the thatch, ragged straw hanging from it."""
    vs = [B.bm.verts.new(bl), B.bm.verts.new(br), B.bm.verts.new(tr), B.bm.verts.new(tl)]
    f = B.quad(vs, want)
    u0 = rng.random() * 0.55
    u1 = u0 + rng.uniform(0.25, 0.45)
    if rng.random() < 0.5:
        u0, u1 = u1, u0
    v0 = rng.uniform(0.0, 0.08)
    B.bm.verts.index_update()
    uv = {vs[0].index: (u0, v0), vs[1].index: (u1, v0), vs[2].index: (u1, 1.0), vs[3].index: (u0, 1.0)}
    for l in f.loops:
        l[B.uv].uv = uv[l.vert.index]
    f.material_index = 1
    f[B.kind] = 7
    return f


GAP = None                       # {'s': slope side, 'x0': .., 'x1': .., 'kcut': courses below this are left out} or None


def thatch(B):
    K, N = (6 if XL < 4 else 5), max(8, round(2 * XL / 0.72))
    overlap = (0.55, 0.85) if XL < 4 else (0.72, 0.95)      # long roofs: fewer, wider tufts
    for s in (-1, 1):
        n_out = Vector((0, s * PITCH, 1)).normalized()
        d_up = Vector((0, -s, PITCH)).normalized()

        def P(t, x):
            return Vector((x, s * ROOF_HW * (1 - t), ZE + ROOF_HW * PITCH * t - sag(x) * t))

        xs = [-XL + 2 * XL * i / N for i in range(N + 1)]

        def in_gap(k, xa, xb):
            return bool(GAP) and s == GAP['s'] and k < GAP['kcut'] and xa >= GAP['x0'] - 1e-6 and xb <= GAP['x1'] + 1e-6
        for k in range(K):
            t_low = k / K * 0.98
            t_high = min(1.0, t_low + 1.55 / K)
            out = THATCH_T + STEP * k           # upper courses stand proud of lower ones
            out_prev = THATCH_T + STEP * (k - 1)
            Ao, Ai, Bo, Bi, TH = [], [], [], [], []
            for x in xs:
                dt = rng.uniform(-0.015, 0.015) + 0.012 * math.sin(x * 2.3 + k * 1.7 + s)
                thick = out * rng.uniform(0.93, 1.07)       # an even, shallow step under the straw cards
                xj = x + (rng.uniform(-0.03, 0.03) if abs(x) < XL - 0.01 else 0)
                Pl = P(max(0.0, t_low + dt), xj)
                Ai.append(B.bm.verts.new(Pl))
                Ao.append(B.bm.verts.new(Pl + n_out * thick))
                TH.append(thick)
                Ph = P(t_high, x)
                Bi.append(B.bm.verts.new(Ph))
                Bo.append(B.bm.verts.new(Ph + n_out * out))
            faces = []
            for i in range(N):
                if in_gap(k, xs[i], xs[i + 1]):
                    continue
                faces.append(B.quad([Ao[i], Ao[i + 1], Bo[i + 1], Bo[i]], n_out))
                faces.append(B.quad([Ai[i], Ai[i + 1], Ao[i + 1], Ao[i]], -d_up))
            B.assign(faces, "thatch", ref=1.0)

            # feathered drip edge: ragged cutout straw cards (second material, alpha-tested)
            def at(pts, x):
                i = min(N - 1, max(0, int((x + XL) / (2 * XL) * N)))
                t = (x - xs[i]) / (xs[i + 1] - xs[i])
                return pts[i].co.lerp(pts[i + 1].co, min(1.0, max(0.0, t))), TH[i] + (TH[i + 1] - TH[i]) * t

            for layer in range(2 if k == 0 else 1):
                x = -XL + rng.uniform(0.0, 0.3)
                while x < XL - 0.15:
                    wdt = min(rng.uniform(0.40, 0.80), XL - x)
                    xa, xb = x, x + wdt
                    if bool(GAP) and s == GAP['s'] and k < GAP['kcut'] and xb > GAP['x0'] and xa < GAP['x1']:
                        x += wdt * rng.uniform(*overlap)
                        continue
                    pa, ta = at(Ao, xa)
                    pb, tb = at(Ao, xb)
                    skew = rng.uniform(-0.08, 0.08)
                    hl = rng.uniform(0.14, 0.30) * (1.5 if k == 0 else 1.0) * (1.15 if layer else 1.0)
                    hr = hl * rng.uniform(0.7, 1.3)
                    if k > 0:
                        dl = (out_prev + 0.010) - ta
                        dr = (out_prev + 0.010) - tb
                    else:
                        dl = dr = -0.07 - 0.03 * layer
                    bl = pa - d_up * hl + n_out * dl + Vector((skew, 0, 0))
                    br = pb - d_up * hr + n_out * dr + Vector((skew * rng.uniform(0.3, 1.5), 0, 0))
                    # (top edge sits on the lip corner, a hair proud, and drapes over the step)
                    tuck = d_up * 0.03 + n_out * 0.004
                    straw_card(B, pa + tuck, pb + tuck, bl, br, n_out)
                    x += wdt * rng.uniform(*overlap)            # overlap the next tuft

            # a few short, irregular spikes underneath for depth (opaque, main atlas)
            spikes = []
            for i in range(N):
                if in_gap(k, xs[i], xs[i + 1]):
                    continue
                for j in range(3):
                    if rng.random() > 0.3:
                        continue
                    f0 = (j + rng.random() * 0.6) / 3
                    w_ = rng.uniform(0.04, 0.12) / (xs[i + 1] - xs[i])
                    a_ = Ao[i].co.lerp(Ao[i + 1].co, min(1.0, f0))
                    b_ = Ao[i].co.lerp(Ao[i + 1].co, min(1.0, f0 + w_))
                    tip = (a_ + b_) / 2 - d_up * rng.uniform(0.05, 0.15)
                    tip += n_out * (((out_prev + 0.012) - (TH[i] + TH[i + 1]) / 2) if k > 0 else -0.05)
                    tip.x += rng.uniform(-0.06, 0.06)
                    spikes.append(B.quad([B.bm.verts.new(a_), B.bm.verts.new(b_), B.bm.verts.new(tip)], n_out))
            B.assign(spikes, "thatch", ref=0.5)

        # trimmed straw ends along the gable (verge) edges, and the closing plate behind them
        for sx in (-1, 1):
            xe = sx * (XL - 0.02)
            e = [B.bm.verts.new(P(0, xe)), B.bm.verts.new(P(1, xe)),
                 B.bm.verts.new(P(1, xe) + n_out * 0.36), B.bm.verts.new(P(0, xe) + n_out * 0.22)]
            B.assign([B.quad(e, (sx, 0, 0))], "thatch", ref=1.0)
            t = 0.0
            while t < 0.97:
                t1 = min(1.0, t + rng.uniform(0.10, 0.17))
                a_ = P(t, xe) + n_out * (0.22 + 0.14 * t)
                b_ = P(t1, xe) + n_out * (0.22 + 0.14 * t1)
                hl, hr = rng.uniform(0.12, 0.26), rng.uniform(0.12, 0.26)
                out_v = Vector((sx, 0, 0))
                bl = a_ + out_v * hl - d_up * rng.uniform(-0.03, 0.06) - n_out * 0.05
                br = b_ + out_v * hr - d_up * rng.uniform(-0.03, 0.06) - n_out * 0.05
                tuck = -out_v * 0.03 + n_out * 0.004
                straw_card(B, a_ + tuck, b_ + tuck, bl, br, n_out)
                t += (t1 - t) * rng.uniform(0.6, 0.9)
        pieces = [(-XL, XL)]
        if GAP and s == GAP['s']:
            pieces = [(-XL, GAP['x0']), (GAP['x1'], XL)]
        for xa, xb in pieces:
            us = [B.bm.verts.new(P(0, xa)), B.bm.verts.new(P(0, xb)),
                  B.bm.verts.new(P(1, xb)), B.bm.verts.new(P(1, xa))]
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

    # rounded ridge roll, a little lumpy, sagging with the roof
    zc = ZA + THATCH_T + 0.07
    M, S = max(9, round(2 * XL / 0.72) + 1), 8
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
            ring.append(B.bm.verts.new((x, math.cos(a_) * rr * 1.1, zc - sag(x) + math.sin(a_) * rr)))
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
    B.assign(faces, "thatch", ref=0.6, orient="long_v")
    for f in faces[:-2]:
        f.smooth = True


CH_TOP = 9.0
CH_CX = 4.0


def chimney(B):
    """One square stone stack built inside the back (+X) gable, centred, showing only above the ridge."""
    global CH_TOP, CH_CX
    CH_CX = HW - 0.62
    ridge_top = ZA + THATCH_T + 0.07 + 0.31
    z = ridge_top - 1.2                    # its foot is buried in the thatch
    for i in range(5):
        h = 0.46 + rng.uniform(-0.02, 0.02)
        B.box("ashlar", (CH_CX + rng.uniform(-0.01, 0.01), rng.uniform(-0.01, 0.01), z + h / 2),
              (0.78 + rng.uniform(-0.02, 0.02), 0.88 + rng.uniform(-0.02, 0.02), h - 0.015),
              bevel=0.025, edges="vtop", ref=(1.3, 0.45), jitter=0.006)
        z += h
    # cap: overhanging slab with a dark flue
    B.box("stone", (CH_CX, 0, z + 0.07), (1.0, 1.1, 0.14), bevel=0.03, edges="all", ref=0.8)
    B.box("sw0", (CH_CX, 0, z + 0.145), (0.5, 0.6, 0.01))
    CH_TOP = z + 0.16
    return Vector((CH_CX, 0.0, CH_TOP))   # top centre of the flue, where smoke starts


# ------------------------------------------------------------------ weathering
def _sm(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _h(ix, iy, iz):
    v = math.sin(ix * 12.9898 + iy * 78.233 + iz * 37.719) * 43758.5453
    return v - math.floor(v)


def vnoise3(p, size):
    x, y, z = p.x / size, p.y / size, p.z / size
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    out = 0.0
    for dz in (0, 1):
        for dy in (0, 1):
            for dx in (0, 1):
                w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
                out += w * _h(ix + dx, iy + dy, iz + dz)
    return out


def weather(B):
    """Subtle vertex-colour grime. glTF multiplies it into the atlas, so it only darkens
    and tints: ground contact, damp and moss at the base, soot on the chimney, silvered
    timber ends, a touch of shade under the eaves."""
    for f in B.bm.faces:
        f.normal_update()
        kd, nz = f[B.kind], f.normal.z
        for l in f.loops:
            p = l.vert.co
            r = g = b = 1.0
            if f[B.ends]:
                r, g, b = 0.84, 0.80, 0.74
            if p.z < 0.25:                                   # where it meets the ground
                ao = 0.70 + 0.30 * _sm(0.0, 0.25, p.z)
                r, g, b = r * ao, g * ao, b * ao
            if kd == 2:                                      # plaster: rising damp, shade under the eaves
                wd = (1 - _sm(0.3, 1.1, p.z)) * (0.35 + 0.65 * vnoise3(p, 0.5))
                r, g, b = r * (1 - 0.26 * wd), g * (1 - 0.15 * wd), b * (1 - 0.40 * wd)
                sh = 1 - 0.12 * _sm(WALL_H - 0.45, WALL_H, p.z)
                r, g, b = r * sh, g * sh, b * sh
            if kd in (4, 5):                                 # stone: moss low down, soot on the chimney
                chim = abs(p.x - CH_CX) < 0.7 and p.z > ZA     # the stack above the roof
                if not chim:
                    m = max(0.0, vnoise3(p, 0.3) * 1.4 - 0.35) * (0.45 + 0.55 * _sm(0.05, 0.3, p.z))
                    if chim:
                        m *= 1 - _sm(0.4, 1.0, p.z)
                    r, g, b = r * (1 - 0.40 * m), g * (1 - 0.12 * m), b * (1 - 0.52 * m)
                if chim:
                    streak = vnoise3(Vector((p.x * 3.0, p.y * 3.0, p.z * 0.7)), 0.45)
                    so = min(1.0, _sm(CH_TOP - 2.1, CH_TOP - 0.4, p.z) * (0.65 + 0.7 * streak) + _sm(CH_TOP - 0.7, CH_TOP - 0.2, p.z))
                    k_ = 1 - 0.84 * so
                    r, g, b = r * k_, g * k_ * 0.97, b * k_ * 0.93
            if kd == 3 and nz < -0.2:                        # underside of the thatch
                r, g, b = r * 0.6, g * 0.6, b * 0.6
            l[B.col] = (r, g, b, 1.0)


def door_to_gable():
    """The door is modelled on the -Y long wall; this carries it to the -X gable wall, centred."""
    return Matrix.Translation((-(HW - HD), 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")


def gable_front():
    """Turns the whole model so the -X gable (the door end) is the front (glTF +z, Blender -Y). The model is
    centred on its footprint, like the built hall it matches, so `walls` is its [gable width, length]."""
    return Matrix.Rotation(math.pi / 2, 4, "Z")


def window_to_back_gable():
    """A window modelled on the +Y long wall, carried to the +X (back) gable wall."""
    return Matrix.Translation((HW - HD, 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z")


def build():
    B = Builder()
    footing(B)
    walls(B)
    timbers(B)
    for sy in (-1, 1):                         # three bays: a shuttered window in each outer bay below, one centred above
        for cx in (-W / 3, W / 3):
            window(B, cx, sy, 1.5)
        window(B, 0.0, sy, 4.2)
    before = set(B.bm.faces)
    door(B)                                   # built on the long wall, then carried to the -X (front) gable end
    window(B, 0.0, -1, 4.2, shutters=False)   # and the leaded window over it
    moved = {v for f in B.bm.faces if f not in before for v in f.verts}
    bmesh.ops.transform(B.bm, matrix=door_to_gable(), verts=list(moved))
    before = set(B.bm.faces)
    window(B, 0.0, 1, 4.2, shutters=False)    # the back gable: one upper window, no door
    moved = {v for f in B.bm.faces if f not in before for v in f.verts}
    bmesh.ops.transform(B.bm, matrix=window_to_back_gable(), verts=list(moved))
    thatch(B)
    B.smoke_point = chimney(B)
    return B


def finish_glb(path, atlas_jpg, cutoff=0.5):
    """Post-process the exported GLB: the straw material is alphaMode MASK (alpha test,
    no blending) and double sided, and the atlas is embedded as a JPEG (the exporter
    writes generated images as PNG, ten times the size)."""
    import json
    import struct
    data = open(path, "rb").read()
    jlen = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + jlen])
    blen = struct.unpack("<I", data[20 + jlen:24 + jlen])[0]
    blob = data[28 + jlen:28 + jlen + blen]
    for m in j["materials"]:
        if m.get("name") == "straw":
            m["alphaMode"] = "MASK"
            m["alphaCutoff"] = cutoff
            m["doubleSided"] = True
    jpg = open(atlas_jpg, "rb").read()
    views = j["bufferViews"]
    chunks = [blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in views]
    # vertex colours: float32 x4 -> normalised unsigned byte x4 (a third of the bytes)
    for prim in [p for mesh in j["meshes"] for p in mesh["primitives"]]:      # (a vehicle has several meshes)
        ai = prim["attributes"].get("COLOR_0")
        if ai is None:
            continue
        acc = j["accessors"][ai]
        if acc["componentType"] != 5126:
            continue
        ncomp = {"VEC3": 3, "VEC4": 4}[acc["type"]]
        vi = acc["bufferView"]
        arr = struct.unpack("<%df" % (acc["count"] * ncomp), chunks[vi][:acc["count"] * ncomp * 4])
        q = bytearray()
        for e in range(acc["count"]):
            rgb = arr[e * ncomp:e * ncomp + 3]
            q += bytes(max(0, min(255, int(round(v * 255)))) for v in rgb) + bytes([255])   # RGBA, 4-byte aligned
        chunks[vi] = bytes(q)
        acc["type"] = "VEC4"
        views[vi].pop("byteStride", None)
        acc["componentType"], acc["normalized"] = 5121, True
        acc.pop("min", None)
        acc.pop("max", None)
    atlas = j["textures"][j["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]
    chunks[j["images"][atlas]["bufferView"]] = jpg
    j["images"][atlas]["mimeType"] = "image/jpeg"
    emit = None                                 # a model with an emissive map (the monsters' glow) has a third, small image
    et = j["materials"][0].get("emissiveTexture")
    if et is not None:
        emit = j["textures"][et["index"]]["source"]
    for idx, im in enumerate(j["images"]):      # the exporter names both "house_atlas"; importers merge by name
        im["name"] = "house_atlas" if idx == atlas else ("house_emit" if idx == emit else "house_straw")
    new, off = b"", 0
    for v, c in zip(views, chunks):
        v["byteOffset"], v["byteLength"] = off, len(c)
        pad = -len(c) % 4
        new += c + PADBYTE * pad
        off += len(c) + pad
    j["buffers"][0]["byteLength"] = len(new)
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    out = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(new))
    out += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(new), 0x004E4942) + new
    open(path, "wb").write(out)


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
    weather(B)
    G = gable_front()
    bmesh.ops.transform(B.bm, matrix=G, verts=list(B.bm.verts))
    B.smoke_point = G @ B.smoke_point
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
    vc = nt.nodes.new("ShaderNodeVertexColor")      # weathering, multiplied into the atlas
    vc.layer_name = "Color"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], mix.inputs["A"])
    nt.links.new(vc.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Metallic"].default_value = 0.0
    mesh.materials.append(mat)

    straw = make_straw_image()
    mat2 = bpy.data.materials.new("straw")
    mat2.use_nodes = True
    nt2 = mat2.node_tree
    bsdf2 = nt2.nodes["Principled BSDF"]
    tex2 = nt2.nodes.new("ShaderNodeTexImage")
    tex2.image = straw
    tex2.interpolation = "Linear"
    tex2.extension = "EXTEND"
    vc2 = nt2.nodes.new("ShaderNodeVertexColor")
    vc2.layer_name = "Color"
    mix2 = nt2.nodes.new("ShaderNodeMix")
    mix2.data_type = "RGBA"
    mix2.blend_type = "MULTIPLY"
    mix2.inputs["Factor"].default_value = 1.0
    nt2.links.new(tex2.outputs["Color"], mix2.inputs["A"])
    nt2.links.new(vc2.outputs["Color"], mix2.inputs["B"])
    nt2.links.new(mix2.outputs["Result"], bsdf2.inputs["Base Color"])
    nt2.links.new(tex2.outputs["Alpha"], bsdf2.inputs["Alpha"])
    bsdf2.inputs["Roughness"].default_value = 0.95
    bsdf2.inputs["Metallic"].default_value = 0.0
    mat2.use_backface_culling = False       # double-sided
    mesh.materials.append(mat2)
    obj = bpy.data.objects.new("house", mesh)
    bpy.context.scene.collection.objects.link(obj)

    # invisible marker for the game: where chimney smoke starts (an empty node in the GLB)
    marker = bpy.data.objects.new("smoke_point", None)
    marker.empty_display_type = "PLAIN_AXES"
    marker.empty_display_size = 0.2
    marker.location = B.smoke_point
    bpy.context.scene.collection.objects.link(marker)

    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_vertex_color="MATERIAL",
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",      # atlas is JPEG, the straw cutout PNG (it needs alpha)
        export_jpeg_quality=82,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
    )
    finish_glb(out, ATLAS_JPG[0])
    print("HOUSE_TRIANGLES", tris)
    print("HOUSE_BYTES", os.path.getsize(out))
    print("HOUSE_OUT", out)


if __name__ == "__main__":      # importable by other building scripts (build_hut.py)
    main()
