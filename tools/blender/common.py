"""Shared pieces for the building scripts that are not the thatched timber house: an atlas layout per model,
the extra textures (planks, shingles, clay tiles, paving, earth, rope, wicker, burlap), a few builders
(a ring of stone, a frustum, a curved brace) and the export. It reuses build_house.py's Builder, thatch roof and
texture generators, so every building shares one look and one set of fixes (finish_glb and so on).
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_house as bh  # noqa: E402

BUILDINGS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                                          "docs", "world", "models", "buildings"))


SWATCH_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "art", "swatches"))
PALETTE_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "art", "palettes"))


# ------------------------------------------------------------------ palettes and painted swatches
def palette(building):
    """docs/art/palettes/<building>.json as {material: {dark, base, light}} of sRGB triples (0 to 1)."""
    d = json.load(open(os.path.join(PALETTE_DIR, building + ".json"), encoding="utf8"))["materials"]
    def rgb(c):
        return tuple(x / 255.0 if max(c) > 1.0 else float(x) for x in c)      # the file gives 0 to 255
    return {m: {k: rgb(v[k]["srgb"]) for k in ("dark", "base", "light")} for m, v in d.items()}


def ratio(pal_entry):
    """dark / base per channel: what to multiply a material by to take it to its dark colour (for damp, shade, soot)."""
    return tuple(min(1.0, d / max(b, 1e-6)) for d, b in zip(pal_entry["dark"], pal_entry["base"]))


def load_swatch(name):
    """A painted swatch (docs/art/swatches/<name>.png, 1024 x 1024) as a float sRGB array, rows from the bottom."""
    img = bpy.data.images.load(os.path.join(SWATCH_DIR, name + ".png"), check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[..., :3].astype(np.float64)


def swatch_cell(name, h, w, base, rot=0, mask=None):
    """The swatch as an h x w atlas cell: cropped and area-averaged down (never stretched), tinted so its average
    colour becomes the palette's `base`, optionally multiplied by a structure mask (values near 1)."""
    a = load_swatch(name)
    if rot:
        a = np.rot90(a, rot)
    k = max(1, a.shape[1] // w)
    a = a[:h * k, :w * k]
    a = a.reshape(h, k, w, k, 3).mean(axis=(1, 3))
    a = a * (np.array(base) / a.reshape(-1, 3).mean(axis=0))
    if mask is not None:
        a = a * mask[..., None]
    return np.clip(a, 0, 1)


def tint(arr, base):
    """Tint a generated texture so its average colour becomes `base`."""
    return np.clip(arr * (np.array(base) / arr.reshape(-1, 3).mean(axis=0)), 0, 1)


def structure(arr, lo=0.65, hi=1.2):
    """A texture's brightness as a mask around 1, to lay its structure (blocks, slabs) over a painted swatch."""
    lum = arr.mean(axis=2)
    return np.clip(lum / lum.mean(), lo, hi)


# ------------------------------------------------------------------ atlas layout
JPEG_Q_1024 = 74                 # a 1024 atlas at this quality: crisp painted lines, a file a phone can load
ATLAS_SCALE = 2                  # the atlas is 512 * ATLAS_SCALE px square: 1024 for these buildings (the designer's choice)


def layout(tiles, swatches, scale=None):
    """Set this model's atlas: `tiles` {name: (x0, y0, x1, y1)} in px of a 512 px atlas (y up from the bottom), `swatches`
    solid colours. Everything is scaled by `scale` (default ATLAS_SCALE), so the cells keep their places on a 1024 atlas.
    The bottom-right 256 x 40 px strip (of 512) is the swatches: keep tiles out of it."""
    k = ATLAS_SCALE if scale is None else scale
    bh.ATLAS = 512 * k
    bh.INSET = 3 * k
    bh.JPEG_Q = 90 if k == 1 else JPEG_Q_1024
    bh.SW_X0, bh.SW_CELL, bh.SW_H = 256 * k, 32 * k, 40 * k
    bh.TILES.clear()
    bh.TILES.update({n: tuple(v * k for v in r) for n, r in tiles.items()})
    bh.SWATCHES[:] = swatches
    for i, name in enumerate(tiles):
        bh.KIND[name] = 10 + i


def atlas(makers):
    a = np.full((bh.ATLAS, bh.ATLAS, 3), 0.5)
    for name, (x0, y0, x1, y1) in bh.TILES.items():
        a[y0:y1, x0:x1] = makers[name](y1 - y0, x1 - x0)
    for i, c in enumerate(bh.SWATCHES):
        a[0:bh.SW_H, bh.SW_X0 + i * bh.SW_CELL:bh.SW_X0 + (i + 1) * bh.SW_CELL] = c
    return np.clip(a, 0, 1)


# ------------------------------------------------------------------ textures
def _cells(h, w, k, seed, tone=(0.40, 0.22), edge=5.0, tint=0.03):
    r = np.random.default_rng(seed)
    pts = r.random((k, 2)) * (w, h)
    xx, yy = np.meshgrid(np.arange(w), np.arange(h))
    d = np.stack([(xx - px) ** 2 + (yy - py) ** 2 for px, py in pts]).astype(float)
    order = np.sort(d, axis=0)
    cell = np.argmin(d, axis=0)
    e = np.clip((np.sqrt(order[1]) - np.sqrt(order[0])) / edge, 0, 1)
    tones = tone[0] + tone[1] * r.random(k)
    tints = (r.random((k, 3)) - 0.5) * tint
    col = tones[cell][..., None] + tints[cell] + np.array((0.03, 0.025, 0.0))
    return col * (0.62 + 0.38 * e)[..., None]


def tex_paving(h, w):
    col = _cells(h, w, 16, 301, tone=(0.40, 0.20), edge=5.0)
    col *= (0.9 + 0.2 * bh.fbm(h, w, 10, 10, 3, 302))[..., None]
    return col


def tex_planks(h, w):
    """Vertical weathered oak boards, silver-grey, with dark joints."""
    base = np.transpose(bh.tex_wood(w, h), (1, 0, 2))          # the grain turned to run up and down
    r = np.random.default_rng(311)
    col = base.copy()
    x = 0
    while x < w:
        bw = int(r.integers(22, 36))
        col[:, x:x + bw] *= (0.82 + 0.30 * r.random())
        col[:, x:x + 2] *= 0.35                                   # the joint
        x += bw
    return col


def tex_shingle(h, w):
    """Grey-brown wooden shingles in staggered rows."""
    r = np.random.default_rng(321)
    col = np.zeros((h, w, 3))
    row_h = 32
    for ry in range(0, h, row_h):
        x = -int(r.integers(0, 24))
        while x < w:
            sw = int(r.integers(20, 34))
            tone = 0.62 + 0.45 * r.random()
            base = np.array((0.38, 0.32, 0.26)) * tone
            x0, x1 = max(0, x), min(w, x + sw)
            if x1 > x0:
                col[ry:ry + row_h, x0:x1] = base
                streak = 0.9 + 0.2 * r.random((1, x1 - x0, 1))
                col[ry:ry + row_h, x0:x1] *= streak
                col[ry:ry + row_h, x0:x0 + 1] *= 0.45                      # the gap between shingles
                fade = np.linspace(1.0, 0.7, row_h)[:, None, None]           # the lower end is in shadow of the next row
                col[ry:ry + row_h, x0:x1] *= fade
            x += sw
        col[ry:ry + 2] *= 0.5
    col *= (0.9 + 0.2 * bh.fbm(h, w, 8, 8, 2, 322))[..., None]
    return col


def tex_clay(h, w):
    """Red-brown clay pan tiles: columns of rounded tiles in rows."""
    r = np.random.default_rng(331)
    yy, xx = np.mgrid[0:h, 0:w]
    col = np.zeros((h, w, 3))
    row_h, col_w = 32, 32
    for ry in range(0, h, row_h):
        for cx in range(0, w, col_w):
            tone = np.array((0.52, 0.23, 0.14)) * (0.75 + 0.45 * r.random())
            tone = tone + np.array((0.0, 0.0, 0.0)) + (r.random(3) - 0.5) * 0.04
            sub = np.arange(col_w)
            round_ = 0.72 + 0.28 * np.sin(np.pi * (sub + 0.5) / col_w)          # each tile is a half-round
            block = np.ones((row_h, col_w, 1)) * round_[None, :, None]
            low = np.linspace(1.0, 0.62, row_h)[:, None, None]                   # the lap of the next row throws a shadow
            col[ry:ry + row_h, cx:cx + col_w] = tone * block * low
        col[ry:ry + 2] *= 0.55
    moss = np.clip(bh.fbm(h, w, 5, 5, 2, 332) - 0.62, 0, 1) * 3
    col[..., 1] += 0.05 * moss
    col *= (0.92 + 0.16 * bh.fbm(h, w, 12, 12, 2, 333))[..., None]
    return col


def tex_earth(h, w):
    r = np.random.default_rng(341)
    col = np.array((0.50, 0.40, 0.28)) * (0.8 + 0.4 * bh.fbm(h, w, 6, 6, 4, 342))[..., None]
    col *= (0.92 + 0.16 * r.random((h, w)))[..., None]
    for _ in range(90):                                 # pebbles
        cx, cy, rr = r.integers(0, w), r.integers(0, h), r.integers(2, 5)
        yy, xx = np.ogrid[:h, :w]
        m = (xx - cx) ** 2 + (yy - cy) ** 2 < rr * rr
        col[m] = np.array((0.52, 0.48, 0.42)) * (0.8 + 0.3 * r.random())
    return col


def tex_rope(h, w):
    yy, xx = np.mgrid[0:h, 0:w]
    twist = 0.5 + 0.5 * np.sin((xx * 0.55 + yy * 0.30) * 1.0)
    col = np.array((0.52, 0.42, 0.28)) * (0.65 + 0.5 * twist)[..., None]
    col *= (0.92 + 0.16 * bh.fbm(h, w, 6, 12, 2, 351))[..., None]
    return col


def tex_wicker(h, w):
    yy, xx = np.mgrid[0:h, 0:w]
    cell = 10
    a = ((xx // cell) + (yy // cell)) % 2
    wv = 0.5 + 0.5 * np.sin(np.where(a == 0, xx, yy) * 0.9)
    col = np.array((0.62, 0.45, 0.24)) * (0.6 + 0.5 * wv)[..., None]
    col *= (0.9 + 0.2 * bh.fbm(h, w, 8, 8, 2, 361))[..., None]
    return col


def tex_burlap(h, w):
    yy, xx = np.mgrid[0:h, 0:w]
    weave = 0.55 + 0.45 * np.abs(np.sin(xx * 0.8)) * np.abs(np.sin(yy * 0.8))
    col = np.array((0.66, 0.58, 0.42)) * weave[..., None]
    col *= (0.88 + 0.24 * bh.fbm(h, w, 5, 5, 3, 371))[..., None]
    return col


def thatch_tex(h, w):
    return bh.tex_thatch(h, w)


# ------------------------------------------------------------------ builders
def frustum(B, tile, p0, p1, r0, r1, n=8, caps=(True, True), ref=1.0, smooth=False, rot=0.0):
    """An n-sided frustum from p0 to p1 (radius r0 at p0, r1 at p1)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    M = d.to_track_quat("Z", "Y").to_matrix()
    ring0, ring1, dirs = [], [], []
    for i in range(n):
        a = rot + 2 * math.pi * i / n
        v = Vector((math.cos(a), math.sin(a), 0))
        dirs.append(M @ v)
        ring0.append(B.bm.verts.new(p0 + M @ (v * r0)))
        ring1.append(B.bm.verts.new(p1 + M @ (v * r1)))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        out = dirs[i] + dirs[j]
        f = B.quad([ring0[i], ring0[j], ring1[j], ring1[i]], out)
        f.smooth = smooth
        faces.append(f)
    if caps[0] and r0 > 1e-4:
        faces.append(B.quad(ring0[::-1], -d))
    if caps[1] and r1 > 1e-4:
        faces.append(B.quad(ring1, d))
    B.assign(faces, tile, ref=ref)
    return faces


def ring_course(B, tile, z0, z1, r_out, r_in, n=18, rot=0.0, jitter=0.0, ref=(2.4, 0.5)):
    """One course of a round wall: outer face, inner face, top ring. n quads each, all outward-facing."""
    ao, ai, bo, bi = [], [], [], []
    for i in range(n):
        a = rot + 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        ro = r_out + bh.rng.uniform(-jitter, jitter)
        ao.append(B.bm.verts.new((c * ro, s * ro, z0)))
        bo.append(B.bm.verts.new((c * ro, s * ro, z1)))
        ai.append(B.bm.verts.new((c * r_in, s * r_in, z0)))
        bi.append(B.bm.verts.new((c * r_in, s * r_in, z1)))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        mid = (ao[i].co + ao[j].co) / 2
        faces.append(B.quad([ao[i], ao[j], bo[j], bo[i]], Vector((mid.x, mid.y, 0))))
        faces.append(B.quad([ai[i], ai[j], bi[j], bi[i]], Vector((-mid.x, -mid.y, 0))))
        faces.append(B.quad([bo[i], bo[j], bi[j], bi[i]], Vector((0, 0, 1))))
    B.assign(faces, tile, ref=ref)
    return faces


def curved_brace(B, p0, p1, perp, bow, depth=0.1, width=0.1, segs=3, tile="wood"):
    """A brace that curves: from p0 to p1, bowed `bow` m along the unit vector `perp`."""
    p0, p1 = Vector(p0), Vector(p1)
    c = (p0 + p1) / 2 + Vector(perp).normalized() * bow
    pts = [(1 - t) ** 2 * p0 + 2 * t * (1 - t) * c + t * t * p1 for t in (i / segs for i in range(segs + 1))]
    for a, b in zip(pts, pts[1:]):
        d = b - a
        rotm = d.to_track_quat("X", "Z").to_matrix()
        B.box(tile, (a + b) / 2, (d.length, depth, width), rotm=rotm, orient="long", ref=1.0)


def sphere(B, tile, centre, radii, seg=8, rings=5, ref=0.6, smooth=True, rot=None):
    """A lumpy ellipsoid (a sack, a bell's body...)."""
    bm = B.bm
    for f in bm.faces:
        f[B.done] = 1
    m = Matrix.Translation(Vector(centre)) @ (rot.to_4x4() if rot is not None else Matrix.Identity(4)) \
        @ Matrix.Diagonal(Vector((radii[0], radii[1], radii[2], 1.0)))
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0, matrix=m)
    faces = [f for f in bm.faces if not f[B.done]]
    B.assign(faces, tile, ref=ref)
    for f in faces:
        f.smooth = smooth
    return faces


def ground_patch(B, tile, centre, rx, ry, n=24, z=0.02, ref=3.0, jitter=0.18):
    """A trodden-earth patch with a ragged edge."""
    c = Vector(centre)
    ring = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 + bh.rng.uniform(-jitter, jitter)
        ring.append(B.bm.verts.new((c.x + math.cos(a) * rx * k, c.y + math.sin(a) * ry * k, z)))
    f = B.quad(ring, (0, 0, 1))
    B.assign([f], tile, ref=ref)
    return f


# ------------------------------------------------------------------ weathering and export
def weather(B, extra=None, ground=0.25):
    """Base vertex-colour grime: dark where it meets the ground, silvered timber ends; `extra(p, kind, normal, rgb)`
    may return a changed (r, g, b)."""
    for f in B.bm.faces:
        f.normal_update()
        kd, n = f[B.kind], f.normal
        for l in f.loops:
            p = l.vert.co
            r = g = b = 1.0
            if f[B.ends]:
                r, g, b = 0.84, 0.80, 0.74
            if p.z < ground:
                ao = 0.70 + 0.30 * bh._sm(0.0, ground, p.z)
                r, g, b = r * ao, g * ao, b * ao
            if extra:
                r, g, b = extra(p, kd, n, (r, g, b))
            l[B.col] = (r, g, b, 1.0)


def _atlas_material(name, img):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    vc = nt.nodes.new("ShaderNodeVertexColor")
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
    return mat, nt, bsdf, tex, vc, mix


def export(B, out, atlas_arr, weather_fn, markers=(), straw=False):
    """Weather, triangulate, make the materials (the atlas one, and the straw cutout if cards were used), add the
    marker empties, write the GLB and let finish_glb fix what the exporter gets wrong. Returns the triangle count."""
    img = bh.make_image(atlas_arr)
    weather_fn(B)
    bmesh.ops.triangulate(B.bm, faces=B.bm.faces[:])
    tris = len(B.bm.faces)
    mesh = bpy.data.meshes.new("model")
    B.bm.to_mesh(mesh)
    B.bm.free()
    mat = _atlas_material("house", img)[0]
    mesh.materials.append(mat)
    if straw:
        simg = bh.make_straw_image()
        mat2, nt2, bsdf2, tex2, vc2, mix2 = _atlas_material("straw", simg)
        tex2.extension = "EXTEND"
        nt2.links.new(tex2.outputs["Alpha"], bsdf2.inputs["Alpha"])
        mat2.use_backface_culling = False
        mesh.materials.append(mat2)
    obj = bpy.data.objects.new("model", mesh)
    bpy.context.scene.collection.objects.link(obj)
    for name, loc in markers:
        m = bpy.data.objects.new(name, None)
        m.empty_display_type = "PLAIN_AXES"
        m.empty_display_size = 0.2
        m.location = loc
        bpy.context.scene.collection.objects.link(m)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True, export_apply=True,
        export_texcoords=True, export_vertex_color="MATERIAL", export_normals=True,
        export_materials="EXPORT", export_image_format="AUTO", export_jpeg_quality=82,
        export_cameras=False, export_lights=False, export_animations=False,
    )
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    return tris


def out_path(argv, default_name):
    if "--out" in argv:
        return os.path.abspath(argv[argv.index("--out") + 1])
    return os.path.join(BUILDINGS, default_name)


def argv():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


# ------------------------------------------------------------------ batch 2 helpers (town hall, bakery, granary)
def prism(B, tile, pts, y0, y1, ref=1.0, orient=None, ends=False):
    """A convex polygon in the XZ plane (x, z pairs) extruded along Y from y0 to y1: a gable end, a stair side, a wedge."""
    bm = B.bm
    for f in bm.faces:
        f[B.done] = 1
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts = pts[::-1]
    front = [bm.verts.new((x, y0, z)) for x, z in pts]
    back = [bm.verts.new((x, y1, z)) for x, z in pts]
    B.quad(front, (0, -1, 0))
    B.quad(back, (0, 1, 0))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        dx, dz = pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]
        B.quad([front[i], front[j], back[j], back[i]], (dz, 0, -dx))
    faces = [f for f in bm.faces if not f[B.done]]
    B.assign(faces, tile, ref, orient)
    if ends:
        for f in faces:
            if abs(f.normal.y) > 0.9:
                f[B.ends] = 1
    return faces


def panel_wall(B, tile, p0, p1, z0, z1, want, ref=2.2, du=1.2, dv=1.2, top_fn=None, row=None):
    """A wall in small panels, each mapped to its own piece of the tile at a true scale (`ref` metres per tile), so a
    long wall keeps its texture density. `top_fn(u)` (u 0..1 along the wall) gives a gable's top height: the wall is then
    one row of strips from z0 up. `row`: the tile's row height as a fraction of the tile, so a panel's v offset is a whole
    number of rows (roof slates, brick courses line up from panel to panel)."""
    p0, p1, want = Vector(p0), Vector(p1), Vector(want)
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    L = (p1 - p0).length
    along = (p1 - p0).normalized()
    n = max(1, round(L / du))
    nrows = 1 if top_fn else max(1, round((z1 - z0) / dv))
    faces = []
    for i in range(n):
        ua, ub = i / n, (i + 1) / n
        a, b = p0.lerp(p1, ua), p0.lerp(p1, ub)
        for j in range(nrows):
            za = z0 + (z1 - z0) * j / nrows
            zb = z0 + (z1 - z0) * (j + 1) / nrows
            ta, tb = (top_fn(ua), top_fn(ub)) if top_fn else (zb, zb)
            if top_fn and ta <= za + 1e-4 and tb <= za + 1e-4:
                continue
            f = B.quad([B.bm.verts.new((a.x, a.y, za)), B.bm.verts.new((b.x, b.y, za)),
                        B.bm.verts.new((b.x, b.y, tb)), B.bm.verts.new((a.x, a.y, ta))], want)
            fw = min(1.0, (b - a).length / ref)
            fh = min(1.0, (max(ta, tb, zb) - za) / ref)
            ou = bh.rng.random() * (1.0 - fw)
            ov = bh.rng.random() * (1.0 - fh)
            if row:
                ov = int(ov / row) * row
            for l in f.loops:
                lu = min(fw, max(0.0, (l.vert.co - a).dot(along) / ref))
                lv = min(fh, max(0.0, (l.vert.co.z - za) / ref))
                l[B.uv].uv = (u0 + (ou + lu) * (u1 - u0), v0 + (ov + lv) * (v1 - v0))
            f[B.kind] = bh.KIND[tile]
            faces.append(f)
    return faces


def tex_slate(h, w, pal, rows=11, seed=401):
    """Grey slate in staggered courses with dark joints, coloured from the palette (dark, base, light)."""
    r = np.random.default_rng(seed)
    dark, base, light = (np.array(pal[k]) for k in ("dark", "base", "light"))
    col = np.zeros((h, w, 3))
    rh = h // rows
    for ry in range(rows):
        y0, y1 = ry * rh, (ry + 1) * rh if ry < rows - 1 else h
        x = -int(r.integers(0, w // 6))
        while x < w:
            sw = int(r.integers(w // 9, w // 5))
            t = r.random()
            tone = dark + (base - dark) * (0.35 + 0.9 * t) if t < 0.8 else base + (light - base) * (t - 0.8) * 4
            x0, x1 = max(0, x), min(w, x + sw)
            if x1 > x0:
                blk = np.ones((y1 - y0, x1 - x0, 1)) * tone
                blk *= np.linspace(1.12, 0.78, y1 - y0)[:, None, None]
                blk *= (0.94 + 0.12 * r.random((1, x1 - x0, 1)))
                col[y0:y1, x0:x1] = blk
                col[y0:y1, x0:x0 + 2] *= 0.35
            x += sw
        col[y0:y0 + 2] *= 0.40
        col[y1 - 3:y1] *= 0.7
    col *= (0.93 + 0.14 * bh.fbm(h, w, 7, 7, 3, seed + 1))[..., None]
    return tint(np.clip(col, 0, 1), base)


def tex_brick(h, w, pal, course=24, brick=70, seed=411):
    """Stretcher-bond brick with lime joints, every brick its own tone between the palette's dark and light."""
    r = np.random.default_rng(seed)
    dark, base, light = (np.array(pal[k]) for k in ("dark", "base", "light"))
    lime = np.clip(light * 0.55 + np.array((0.62, 0.58, 0.48)) * 0.45, 0, 1)
    col = np.tile(lime, (h, w, 1)) * (0.92 + 0.1 * bh.fbm(h, w, 8, 8, 2, seed))[..., None]
    rows = h // course
    for ry in range(rows):
        y0 = ry * course
        x = -(brick // 2) if ry % 2 else 0
        while x < w:
            x0, x1 = max(0, x), min(w, x + brick)
            if x1 > x0:
                t = r.random()
                tone = dark + (base - dark) * (0.4 + 0.9 * t) if t < 0.75 else base + (light - base) * (t - 0.75) * 4
                tone = tone * (0.95 + 0.1 * r.random())
                yy = slice(y0 + 2, y0 + course - 1)
                xx = slice(x0 + (2 if x > 0 else 0), x1 - 1 if x1 < w else x1)
                blk = np.ones((course - 3, xx.stop - xx.start, 1)) * tone
                blk *= np.linspace(1.06, 0.92, course - 3)[:, None, None]
                col[yy, xx] = blk
            x += brick
    col *= (0.93 + 0.14 * bh.fbm(h, w, 6, 6, 3, seed + 2))[..., None]
    return np.clip(col, 0, 1)


def tex_logends(h, w, pal, seed=421):
    """The cut ends of split and round firewood, in the palette's firewood colours: close-packed discs with growth rings
    and a dark gap between them."""
    r = np.random.default_rng(seed)
    dark, base, light = (np.array(pal[k]) for k in ("dark", "base", "light"))
    col = np.tile(dark * 0.8, (h, w, 1))
    yy, xx = np.mgrid[0:h, 0:w]
    for _ in range(int(h * w / 330)):
        cx, cy, rr = r.integers(0, w), r.integers(0, h), r.integers(9, 17)
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        m = d < rr
        rings = 0.5 + 0.5 * np.cos(d * 1.5)
        tone = (base + (light - base) * r.random() * 1.1) * (0.85 + 0.3 * r.random())
        col[m] = tone[None, :] * (0.8 + 0.2 * rings[m])[:, None]
        col[m & (d > rr - 1.5)] *= 0.7
        col[m & (d < 1.8)] = dark
    return np.clip(col, 0, 1)


def tex_grass(h, w, pal, seed=431):
    """Short dry grass, in blades of the palette's ground colours."""
    r = np.random.default_rng(seed)
    dark, base, light = (np.array(pal[k]) for k in ("dark", "base", "light"))
    t = bh.fbm(h, w, 6, 6, 4, seed)
    col = dark[None, None, :] + (base - dark)[None, None, :] * (0.4 + 1.0 * t)[..., None]
    for _ in range(h * w // 40):
        x, y = r.integers(0, w), r.integers(0, h)
        L = r.integers(4, 10)
        c = (base + (light - base) * r.random()) if r.random() < 0.6 else dark
        for k in range(L):
            yy, xx = y - k, int(x + k * 0.25 * (r.random() - 0.5))
            if 0 <= yy < h and 0 <= xx < w:
                col[yy, xx] = c
    return np.clip(col, 0, 1)


def plank_wall(B, tile, p0, p1, nplanks, top_fn, want, z0=0.0, crown=0.025):
    """A wall of vertical boards from p0 to p1 (a horizontal line): each board is a groove column and a crown column,
    each samples one board of the tile (grain up and down). `top_fn(u)` is the top edge, u 0..1 along the wall."""
    p0, p1, want = Vector(p0), Vector(p1), Vector(want)
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    rng = bh.rng
    cols = []
    for i in range(2 * nplanks + 1):
        u = i / (2 * nplanks)
        base = p0.lerp(p1, u)
        inner = 0 < i < 2 * nplanks
        off = (crown if i % 2 else 0.0) + (rng.uniform(-0.006, 0.006) if inner else 0.0)
        pos = Vector((base.x, base.y, 0)) + want * off
        bot = B.bm.verts.new((pos.x, pos.y, z0))
        top = B.bm.verts.new((pos.x, pos.y, top_fn(u) + (rng.uniform(-0.01, 0.01) if inner else 0.0)))
        cols.append((bot, top))
    faces, board = [], {}
    for i in range(2 * nplanks):
        k = i // 2
        if k not in board:
            board[k] = (rng.randrange(15) / 16.0, rng.random() < 0.5, rng.random() * 0.4)
        bu, flip, bv = board[k]
        q = B.quad([cols[i][0], cols[i + 1][0], cols[i + 1][1], cols[i][1]], want)
        for l in q.loops:
            idx = i if (l.vert is cols[i][0] or l.vert is cols[i][1]) else i + 1
            fu = (idx - 2 * k) / 2.0
            uu = bu + 0.0625 * ((1 - fu) if flip else fu)
            vv = bv + min(0.6, (l.vert.co.z - z0) / 5.0)
            l[B.uv].uv = (u0 + uu * (u1 - u0), v0 + min(1.0, vv) * (v1 - v0))
        q[B.kind] = bh.KIND[tile]
        faces.append(q)
    return faces


class Builder(bh.Builder):
    """bh.Builder whose boxes are each a hair off true (a few millimetres in size and place), so two boxes of the same
    section that meet never share a face plane exactly: coplanar faces z-fight in a game and show as black squares."""

    def box(self, tile, centre, size, rotm=None, bevel=0.0, **kw):
        r = bh.rng
        size = tuple(s + (r.uniform(-0.012, 0.012) if s > 0.05 else 0.0) for s in size)
        centre = tuple(c + r.uniform(-0.004, 0.004) for c in centre)
        return super().box(tile, centre, size, rotm=rotm, bevel=bevel, **kw)


def prism_yz(B, tile, pts, x0, x1, ref=1.0):
    """A convex polygon in the YZ plane (y, z pairs) extruded along X from x0 to x1: a chimney breast's side, a wedge."""
    faces = prism(B, tile, pts, -x1, -x0, ref=ref)
    vs = {v for f in faces for v in f.verts}
    bmesh.ops.transform(B.bm, matrix=Matrix.Rotation(math.pi / 2, 4, "Z"), verts=list(vs))
    return faces


def slab_slope(B, tile, s, x0, x1, roof_hw, ze, pitch, thick, ref, row=None, edge=True, ends=True, under="wood", du=1.2, dv=1.6):
    """One roof slope (slate, tile, shingle) from x0 to x1: panels laid at true scale from a tile, the soffit, the drip edge
    and the closing faces at the gable ends. `s` is the side (-1 or 1); the eave line is at y = s * roof_hw and height ze."""
    tv = thick * math.sqrt(1 + pitch ** 2)

    def P(t, x):
        return Vector((x, s * roof_hw * (1 - t), ze + roof_hw * pitch * t))

    def Q(t, x):
        return P(t, x) + Vector((0, 0, tv))
    n_out = Vector((0, s * pitch, 1)).normalized()
    up = Vector((0, -s, pitch)).normalized()
    slope = (Q(1, 0) - Q(0, 0)).length
    nu = max(1, round((x1 - x0) / du))
    nt = max(1, round(slope / dv))
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    for i in range(nu):
        xa, xb = x0 + (x1 - x0) * i / nu, x0 + (x1 - x0) * (i + 1) / nu
        for j in range(nt):
            ta, tb = j / nt, (j + 1) / nt
            f = B.quad([B.bm.verts.new(Q(ta, xa)), B.bm.verts.new(Q(ta, xb)), B.bm.verts.new(Q(tb, xb)), B.bm.verts.new(Q(tb, xa))], n_out)
            fw, fh = min(1.0, (xb - xa) / ref), min(1.0, slope * (tb - ta) / ref)
            ou, ov = bh.rng.random() * (1 - fw), bh.rng.random() * (1 - fh)
            if row:
                ov = int(ov / row) * row
            for l in f.loops:
                a = (l.vert.co.x - xa) / ref
                b = (l.vert.co - Q(ta, xa)).dot(up) / ref
                l[B.uv].uv = (u0 + (ou + min(fw, max(0, a))) * (u1 - u0), v0 + (ov + min(fh, max(0, b))) * (v1 - v0))
            f[B.kind] = bh.KIND[tile]
    B.assign([B.quad([B.bm.verts.new(P(0, x0)), B.bm.verts.new(P(0, x1)), B.bm.verts.new(P(1, x1)), B.bm.verts.new(P(1, x0))], -n_out)], under, ref=2.0)
    if edge:
        B.assign([B.quad([B.bm.verts.new(P(0, x0)), B.bm.verts.new(P(0, x1)), B.bm.verts.new(Q(0, x1)), B.bm.verts.new(Q(0, x0))], (0, s, -0.3))], tile, ref=2.0)
    if ends:
        for sx, xx in ((-1, x0), (1, x1)):
            B.assign([B.quad([B.bm.verts.new(P(0, xx)), B.bm.verts.new(P(1, xx)), B.bm.verts.new(Q(1, xx)), B.bm.verts.new(Q(0, xx))], (sx, 0, 0))], tile, ref=2.0)
    return tv


def thatch_slab(B, P, n_out, d_up, K, N, T=0.2, step=0.02, cards=True):
    """A thatched slope for a small roof: P(t, u) with t up the slope (0 eave to 1 ridge) and u along it (0..1). Courses with
    shallow steps and straw cards hanging from the lips, like the main roof."""
    rng = bh.rng
    for k in range(K):
        t_low = k / K * 0.98
        t_high = min(1.0, t_low + 1.6 / K)
        out, out_prev = T + step * k, T + step * (k - 1)
        Ao, Ai, Bo, Bi = [], [], [], []
        for i in range(N + 1):
            u = i / N
            dt = rng.uniform(-0.012, 0.012)
            thick = out * rng.uniform(0.94, 1.06)
            Pl = P(max(0.0, t_low + dt), u)
            Ai.append(B.bm.verts.new(Pl))
            Ao.append(B.bm.verts.new(Pl + n_out * thick))
            Ph = P(t_high, u)
            Bi.append(B.bm.verts.new(Ph))
            Bo.append(B.bm.verts.new(Ph + n_out * out))
        faces = []
        for i in range(N):
            faces.append(B.quad([Ao[i], Ao[i + 1], Bo[i + 1], Bo[i]], n_out))
            faces.append(B.quad([Ai[i], Ai[i + 1], Ao[i + 1], Ao[i]], -d_up))
        B.assign(faces, "thatch", ref=1.0)
        if cards:
            u = rng.uniform(0.0, 0.06)
            side = (Ao[-1].co - Ao[0].co).normalized()
            while u < 0.97:
                wdt = rng.uniform(0.10, 0.2)
                ub = min(1.0, u + wdt)
                pa, pb = Ao[0].co.lerp(Ao[-1].co, u), Ao[0].co.lerp(Ao[-1].co, ub)
                hl = rng.uniform(0.14, 0.28) * (1.5 if k == 0 else 1.0)
                hr = hl * rng.uniform(0.7, 1.3)
                dn = (out_prev + 0.010 - out) if k > 0 else -0.07
                bl = pa - d_up * hl + n_out * dn + side * rng.uniform(-0.04, 0.04)
                br = pb - d_up * hr + n_out * dn
                bh.straw_card(B, pa, pb, bl, br, n_out)
                u += wdt * rng.uniform(0.65, 0.9)


def subdivide_faces(B, pred, max_len=0.45):
    """Cut the long edges of the faces `pred(face)` picks into pieces of about `max_len`, so a weathering gradient laid in
    vertex colours (soot running down a stack) has vertices to sit on. Texture coordinates are interpolated."""
    faces = [f for f in B.bm.faces if pred(f)]
    edges = list({e for f in faces for e in f.edges})
    for cuts_len in (max_len,):
        todo = [e for e in edges if e.calc_length() > cuts_len * 1.3]
        for e in todo:
            pass
        longest = max((e.calc_length() for e in edges), default=0)
        n = max(1, int(longest / cuts_len))
        bmesh.ops.subdivide_edges(B.bm, edges=edges, cuts=n, use_grid_fill=True)


def tex_slabs(h, w, pal, rows=4, seed=441):
    """Dressed stone slabs laid in rows with dark joints, every slab its own tone between the palette's dark and light, finely
    pitted: for a shrine's roof and steps."""
    r = np.random.default_rng(seed)
    dark, base, light = (np.array(pal[k]) for k in ("dark", "base", "light"))
    col = np.tile(dark * 0.7, (h, w, 1))
    rh = h // rows
    for ry in range(rows):
        y0, y1 = ry * rh, (ry + 1) * rh if ry < rows - 1 else h
        x = -int(r.integers(0, w // 3))
        while x < w:
            sw = int(r.integers(w // 4, w // 2))
            t = r.random()
            tone = dark + (base - dark) * (0.5 + 0.9 * t) if t < 0.7 else base + (light - base) * (t - 0.7) * 3
            x0, x1 = max(0, x), min(w, x + sw)
            if x1 > x0 + 4:
                col[y0 + 3:y1 - 2, x0 + 3:x1 - 2] = tone * (0.95 + 0.1 * r.random())
            x += sw
    col *= (0.88 + 0.24 * bh.fbm(h, w, 30, 30, 3, seed + 1))[..., None]
    col *= (0.93 + 0.14 * r.random((h, w)))[..., None]
    return np.clip(col, 0, 1)
