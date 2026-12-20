"""The Cinder Wolf (MON-01), built to its look sheet and spec: docs/art/sheets/monster-cinder-wolf.png and .md.

    blender --background --python tools/blender/monsters/build_cinder_wolf.py -- [--out PATH]

Method: tools/blender/monsters/README.md. It starts from the pack wolf (assets/models/quaternius-animals/glTF/Wolf.gltf) and keeps its
skeleton exactly (51 bones, names, rest pose) and the clips the world plays (Idle, Walk, Gallop, Eating, Death, Attack,
Idle_HitReact_Left). Its body mesh is replaced by the monster's own: the pack's body reshaped leaner (a tucked belly, a narrower
chest), keeping the skin weights, then
  * ragged grey fur (#8A8178 on the legs and face, #7A6A5C underneath) charred to soot (#3A3532) along the back and the top of the
    tail, the tail tip singed dark: vertex colours over a fur texture in the one 1024 px atlas;
  * on both flanks behind the shoulder an open burnt patch: a charred rim round a recessed bed of coals, seven pale bone ribs over
    it. The coals are EMISSIVE: the material's emissive map is a 256 px mask laid out like the atlas (same UVs, since the game's
    three.js has no second UV set), black everywhere but the coals' tile and the eyes' cell, so only the coals glow, and the eyes a little;
  * amber eyes, a little emissive; a black nose;
  * ragged fur as cutout cards (a small RGBA PNG, `alphaMode: MASK`, double sided, never blended) at the neck ruff, the belly line,
    the backs of the legs, the tail, the cheeks and along the charred spine, and round the edges of the burnt patches;
  * an empty node `smoke_point` on the spine above the ribs, riding the `Torso` bone. The game draws the smoke and the embers.
Every added vertex is skinned by copying the skin weights of the nearest vertices of the pack body, so it moves with the skeleton.

The file is written at the pack's own scale (nose to tail tip 5.3 m): the game sizes a hero off its loaded box and `bodyShare`
(0.72, the wolf's), so the 1.6 m nose to rump and 0.95 m height of the spec come out when it is worn. Facing Blender -Y (glTF +Z).
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))
import common as C  # noqa: E402
import build_house as bh  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(ROOT, "assets", "models", "quaternius-animals", "glTF", "Wolf.gltf")
OUT = os.path.join(ROOT, "docs", "world", "models", "animals", "cinder-wolf.glb")
KEEP = ["Idle", "Walk", "Gallop", "Eating", "Death", "Attack", "Idle_HitReact_Left"]

rng = random.Random(1001)
bh.rng.seed(1002)

# ------------------------------------------------------------------ colours (sRGB), from the spec
# The spec's colours (#8A8178 legs and face, #7A6A5C underneath, #3A3532 soot), taken down to a sooty charcoal like the look sheet:
# at the spec values the painted fur reads pale grey in a lit render (designer, 21 Dec 2026), so the whole coat sits at 0.66 of them.
COAT_K = 0.6
FUR = tuple(x * COAT_K for x in (0.541, 0.506, 0.471))
BELLY = tuple(x * COAT_K for x in (0.478, 0.416, 0.361))
SOOT = tuple(x * COAT_K for x in (0.227, 0.208, 0.196))
TEX_AVG = 0.80                          # the fur tile's average, which the vertex colours are scaled against

TILES = {
    "fur": (0, 256, 256, 512),
    "rim": (256, 256, 384, 384),
    "coal": (256, 384, 384, 512),
    "bone": (384, 384, 512, 512),
}
SWATCHES = [
    (0.02, 0.02, 0.02),       # 0 black: the nose, and the off cell of the emissive map
    (0.85, 0.64, 0.25),       # 1 amber eye, #D9A441
    (0.91, 0.86, 0.77),       # 2 ivory (teeth, claws)
]
CAT_BODY, CAT_RIM, CAT_COAL, CAT_BONE, CAT_EYE, CAT_NOSE, CAT_TUFT = range(7)


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def vcol(srgb, avg=TEX_AVG):
    """The vertex colour that takes a texel of average value `avg` to the sRGB colour `srgb` once glTF multiplies them."""
    return tuple(min(1.0, lin(c) / lin(avg)) for c in srgb)


def mix(a, b, t):
    return tuple(x * (1 - t) + y * t for x, y in zip(a, b))


def sm(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ textures
def fur_cell(h, w):
    """Neutral fur: long strands in light and dark, so the vertex colours can take it to grey or to soot."""
    t = bh.fbm(h, w, 90, 7, 3, 1011)
    t2 = bh.fbm(h, w, 40, 14, 2, 1012)
    col = 0.72 + 0.28 * np.clip(0.5 + 1.0 * (t - 0.5), 0, 1)
    col *= 0.9 + 0.2 * t2
    r = np.random.default_rng(1013)
    for _ in range(int(h * w / 110)):                         # a few pale and dark guard hairs
        x, y = r.integers(0, w), r.integers(0, h)
        ln = int(r.integers(8, 26))
        tone = 1.0 if r.random() < 0.5 else 0.72
        for k in range(ln):
            yy = y + k
            if yy < h:
                col[yy, x] = tone * (0.9 + 0.1 * r.random())
    col = col * (TEX_AVG / col.mean())
    return np.clip(np.repeat(col[..., None], 3, axis=2) * np.array((1.0, 0.985, 0.96)), 0, 1)


def coal_cell(h, w):
    """Coals: a bed of glowing orange-red lumps with dark cracks, brightest in the middle of each lump (emissive in the file)."""
    r = np.random.default_rng(1014)
    cells = C._cells(h, w, 70, 1015, tone=(0.45, 0.55), edge=2.2)
    t = np.clip(C.structure(cells, 0.3, 1.8) - 0.3, 0, 1.4)
    deep, hot, white = np.array((0.46, 0.09, 0.03)), np.array((1.0, 0.36, 0.08)), np.array((1.0, 0.72, 0.30))
    col = deep + (hot - deep) * np.clip(t * 1.2, 0, 1)[..., None]
    col = col + (white - hot) * np.clip(t - 0.9, 0, 1)[..., None] * 0.9
    gap = np.clip(1.0 - cells * 0.0, 0, 1)
    ridge = C.structure(cells, 0.0, 3.0)
    col *= (0.35 + 0.65 * np.clip(ridge, 0, 1))[..., None]
    n = r.random((h, w))
    col += 0.05 * n[..., None]
    return np.clip(col, 0, 1)


def rim_cell(h, w):
    """Charred, cracked flesh and fur round the patch: near black, red embers glinting in the cracks."""
    t = bh.fbm(h, w, 12, 12, 4, 1016)
    cells = C._cells(h, w, 50, 1017, tone=(0.5, 0.5), edge=2.5)
    ch = 0.07 + 0.12 * t
    col = np.repeat(ch[..., None], 3, axis=2) * (0.7 + 0.5 * C.structure(cells, 0.4, 1.4))[..., None]
    col[..., 0] *= 1.15
    r = np.random.default_rng(1018)
    ember = (r.random((h, w)) > 0.985) * (t > 0.45)
    col[ember] = (0.85, 0.30, 0.08)
    return np.clip(col, 0, 1)


def bone_cell(h, w):
    """Pale bone, long grain, a touch of yellow, soot in the pores."""
    t = bh.fbm(h, w, 40, 4, 3, 1019)
    base = np.array((0.97, 0.92, 0.82))
    col = base[None, None, :] * (0.97 + 0.08 * t)[..., None]
    col *= (0.95 + 0.05 * bh.fbm(h, w, 8, 8, 2, 1020))[..., None]
    col[..., 2] *= 0.94
    return np.clip(col, 0, 1)


TUFT_W, TUFT_H, TUFT_COLS, TUFT_ROWS = 256, 256, 4, 2
CELL_W, CELL_H = TUFT_W // TUFT_COLS, TUFT_H // TUFT_ROWS


def tuft_image():
    """RGBA fur tufts in a 4 x 2 sheet of cells: strands fanning up from a solid root band at the bottom of each cell, each ending in
    its own point. The colour is light neutral grey; the vertex colours take it to fur or soot. Alpha is a hard cutout."""
    r = random.Random(1021)
    img = np.zeros((TUFT_H, TUFT_W, 4))
    for ci in range(TUFT_COLS * TUFT_ROWS):
        cx0, cy0 = (ci % TUFT_COLS) * CELL_W, (ci // TUFT_COLS) * CELL_H
        nstr = r.randint(5, 9)
        for s in range(nstr):
            x = r.uniform(8, CELL_W - 8)
            ang = (x / CELL_W - 0.5) * r.uniform(0.3, 0.8) + r.uniform(-0.25, 0.25)
            ln = r.uniform(0.55, 1.0) * (CELL_H - 8)
            w0 = r.uniform(5.0, 9.0)
            tone = r.uniform(0.62, 1.0)
            steps = int(ln)
            for k in range(steps):
                f = k / ln
                px = x + math.sin(ang) * k + 3.0 * math.sin(f * 5 + s) * f
                py = k + 2
                half = w0 / 2 * (1 - f ** 1.4) + 0.4
                for dx in range(int(-half - 1), int(half + 2)):
                    xx, yy = int(px + dx), int(py)
                    if abs(dx) <= half and 0 <= xx < CELL_W and 0 <= yy < CELL_H:
                        img[cy0 + yy, cx0 + xx, :3] = tone
                        img[cy0 + yy, cx0 + xx, 3] = 1.0
        img[cy0:cy0 + 10, cx0 + 6:cx0 + CELL_W - 6, :3] = 0.72
        img[cy0:cy0 + 10, cx0 + 6:cx0 + CELL_W - 6, 3] = 1.0           # the solid root band
    return np.clip(img, 0, 1)


def make_tuft_image():
    img = bpy.data.images.new("tufts", TUFT_W, TUFT_H, alpha=True)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(tuft_image().astype(np.float32).ravel())
    img.file_format = "PNG"
    img.update()
    img.pack()
    return img


# ------------------------------------------------------------------ geometry helpers
def group_index(obj):
    return {g.name: g.index for g in obj.vertex_groups}


class Weights:
    """The pack body's skin weights, copied to anything added: the nearest source vertices, by inverse distance, the strongest four."""

    def __init__(self, bm, dl):
        self.kd = KDTree(len(bm.verts))
        self.w = []
        for v in bm.verts:
            self.kd.insert(v.co.copy(), v.index)
            self.w.append({g: x for g, x in v[dl].items()})
        self.kd.balance()

    def apply(self, v, dl, at=None):
        acc = {}
        for co, i, d in self.kd.find_n(v.co if at is None else at, 4):
            wt = 1.0 / (d + 0.02)
            for g, x in self.w[i].items():
                acc[g] = acc.get(g, 0.0) + x * wt
        top = sorted(acc.items(), key=lambda kv: -kv[1])[:4]
        tot = sum(x for _, x in top) or 1.0
        v[dl].clear()
        for g, x in top:
            v[dl][g] = x / tot


def gsum(v, dl, ids):
    d = v[dl]
    return sum(d.get(i, 0.0) for i in ids)


def face_pt(f):
    """A random point on a face (a triangle or quad), and its normal."""
    vs = f.verts
    if len(vs) == 4 and rng.random() < 0.5:
        a, b, c = vs[0], vs[2], vs[3]
    else:
        a, b, c = vs[0], vs[1], vs[2]
    u, w = rng.random(), rng.random()
    if u + w > 1:
        u, w = 1 - u, 1 - w
    p = a.co + (b.co - a.co) * u + (c.co - a.co) * w
    n = (a.normal + (b.normal - a.normal) * u + (c.normal - a.normal) * w).normalized()
    return p, n


def assign_uv(f, uvl, tile, ref):
    """Per-face planar mapping into a tile of the atlas at `ref` metres a tile, a random offset (as Builder.assign does)."""
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    tw, th = u1 - u0, v1 - v0
    n = f.normal
    ax = max(range(3), key=lambda i: abs(n[i]))
    a, b = [i for i in range(3) if i != ax]
    pts = [(l.vert.co[a], l.vert.co[b]) for l in f.loops]
    ea = max(1e-6, max(p[0] for p in pts) - min(p[0] for p in pts))
    eb = max(1e-6, max(p[1] for p in pts) - min(p[1] for p in pts))
    amin, bmin = min(p[0] for p in pts), min(p[1] for p in pts)
    fu, fv = ea / ref, eb / ref
    k = max(1.0, fu, fv)
    fu, fv = fu / k, fv / k
    ou, ov = rng.random() * (1 - fu), rng.random() * (1 - fv)
    for l, (pa, pb) in zip(f.loops, pts):
        l[uvl].uv = (u0 + (ou + (pa - amin) / ea * fu) * tw, v0 + (ov + (pb - bmin) / eb * fv) * th)


def swatch_uv(i):
    return ((bh.SW_X0 + i * bh.SW_CELL + bh.SW_CELL // 2) / bh.ATLAS, (bh.SW_H // 2) / bh.ATLAS)


# ------------------------------------------------------------------ the body, the patches, the tufts
def lean_body(bm, dl, gid):
    """Leaner than the pack's wolf: a narrower chest and a tucked belly, by the skin weights so the legs and head are not touched."""
    torso = [gid[n] for n in ("Back", "Torso", "Torso2", "Torso3", "Body")]
    for v in bm.verts:
        wt = min(1.0, gsum(v, dl, torso))
        if wt < 0.05:
            continue
        v.co.x *= 1 - 0.1 * wt
        tuck = sm(1.75, 1.35, v.co.z) * sm(-0.9, 0.35, v.co.y) * wt                 # the belly behind the ribs rises
        v.co.z += 0.16 * tuck


def surface(bvh, side, y, z):
    hit = bvh.ray_cast(Vector((side * 3.0, y, z)), Vector((-side, 0.0, 0.0)))
    return hit if hit and hit[0] is not None else None


def patch(bm, bvh, dl, cl, uvl, side, cy, cz, ry, rz, phase, created):
    """An open burnt patch on one flank: a recessed bed of coals inside a charred, crested rim that falls back to the fur."""
    rings = [0.0, 0.34, 0.62, 0.86, 1.0, 1.15]
    heights = [0.014, 0.018, 0.024, 0.05, 0.085, 0.012]
    nsp = 24
    vs = []
    for k, r in enumerate(rings):
        row = []
        for i in range(1 if k == 0 else nsp):
            th = 2 * math.pi * i / nsp
            rad = 1 + 0.17 * math.sin(3 * th + phase) + 0.09 * math.sin(5 * th + phase * 1.7)
            if k >= 4:
                rad *= 1 + 0.1 * math.sin(11 * th + phase * 2.3) + rng.uniform(-0.04, 0.04)
            y = cy + ry * r * rad * math.cos(th)
            z = cz + rz * r * rad * math.sin(th)
            hit = surface(bvh, side, y, z)
            if hit is None:
                hit = (Vector((side * 0.4, y, z)), Vector((side, 0, 0)), 0, 0)
            v = bm.verts.new(hit[0] + hit[1] * heights[k])
            created.append(v)
            row.append(v)
        vs.append(row)
    faces = []
    for k in range(len(rings) - 1):
        cat = CAT_COAL if k <= 2 else CAT_RIM
        for i in range(nsp):
            j = (i + 1) % nsp
            if k == 0:
                f = bm.faces.new([vs[0][0], vs[1][i], vs[1][j]])
            else:
                f = bm.faces.new([vs[k][i], vs[k][j], vs[k + 1][j], vs[k + 1][i]])
            f[cl] = cat
            faces.append(f)
    for f in faces:
        f.normal_update()
        if f.normal.x * side < 0:
            f.normal_flip()
    return faces


def ribs(bm, bvh, dl, cl, side, cy, cz, ry, rz, phase, created):
    """Seven pale bone ribs standing over the coals, curving down and back, converging at top and bottom like a cage."""
    nr, M = 8, 13
    faces = []
    for j in range(nr):
        xj = (j - (nr - 1) / 2) / ((nr - 1) / 2)
        pts = []
        for m in range(M):
            s = -1 + 2 * m / (M - 1)
            z = cz - rz * 0.86 * s
            y = cy + ry * 0.78 * xj * math.cos(0.5 * math.pi * s * 0.94) + 0.2 * ry * s + 0.02 * math.sin(phase + j)
            if ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2 > 0.74 ** 2:
                continue
            hit = surface(bvh, side, y, z)
            if hit is None:
                continue
            pts.append((hit[0], hit[1], s))
        if len(pts) < 4:
            continue
        rows = []
        for i, (p, n, s) in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)][0] - pts[max(i - 1, 0)][0]).normalized()
            t = n.cross(d).normalized()
            wd = 0.035 * (1 - 0.4 * abs(s) ** 3)
            row = []
            for off, h in ((-wd, 0.06), (0.0, 0.095), (wd, 0.06)):
                v = bm.verts.new(p + n * h + t * off)
                created.append(v)
                row.append(v)
            rows.append(row)
        for a, b in zip(rows, rows[1:]):
            for q in ([a[0], a[1], b[1], b[0]], [a[1], a[2], b[2], b[1]]):
                f = bm.faces.new(q)
                f[cl] = CAT_BONE
                faces.append(f)
    for f in faces:
        f.normal_update()
        if f.normal.x * side < 0:
            f.normal_flip()
    return faces


def tuft(bm, uvl, dl, cl, p, n, hang, length, width, tip_dark=0.85, cell=None, bend=0.5, lift=0.04, created=None):
    """One cutout fur card: its root on the surface at p, hanging/pointing along `hang` projected onto the surface, bent out a little."""
    d = hang - n * hang.dot(n)
    if d.length < 1e-4:
        d = Vector((0, 0.3, -1)) - n * Vector((0, 0.3, -1)).dot(n)
    d.normalize()
    t = n.cross(d).normalized()
    root = p - n * 0.02
    tip_c = p + d * length + n * length * bend * 0.3 + n * lift
    ws = width * 0.5
    vs = [bm.verts.new(root - t * ws), bm.verts.new(root + t * ws), bm.verts.new(tip_c + t * ws * 0.9), bm.verts.new(tip_c - t * ws * 0.9)]
    f = bm.faces.new(vs)
    f[cl] = CAT_TUFT
    cell = rng.randrange(TUFT_COLS * TUFT_ROWS) if cell is None else cell
    cx, cy = cell % TUFT_COLS, cell // TUFT_COLS
    u0, u1 = (cx * CELL_W + 1) / TUFT_W, ((cx + 1) * CELL_W - 1) / TUFT_W
    v0, v1 = (cy * CELL_H + 1) / TUFT_H, ((cy + 1) * CELL_H - 1) / TUFT_H
    if rng.random() < 0.5:
        u0, u1 = u1, u0
    uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for l, q in zip(f.loops, uv):
        l[uvl].uv = q
    created.append((root.copy(), vs))
    return f


# ------------------------------------------------------------------ the build
def emissive_image(atlas):
    """The glow: a small emissive map laid out exactly like the atlas (so it takes the same UVs) and black everywhere except the
    coals' tile and the eyes' cell, where the eyes only get a little. The game's three.js has no second UV set, so the mask has to
    share the first one; at 256 px it costs a few KB because nearly all of it is black."""
    n = 256
    k = bh.ATLAS // n
    em = np.zeros((bh.ATLAS, bh.ATLAS, 3))
    x0, y0, x1, y1 = bh.TILES["coal"]
    t = atlas[y0:y1, x0:x1]
    em[y0:y1, x0:x1] = np.clip(np.array((0.52, 0.12, 0.015)) + t * np.array((0.75, 0.45, 0.16)), 0, 1)      # a solid ember glow, the painted coals' detail riding on it
    sx = bh.SW_X0 + bh.SW_CELL                                        # swatch 1, the amber eye: a dim amber
    em[0:bh.SW_H, sx:sx + bh.SW_CELL] = (0.34, 0.26, 0.09)
    small = em.reshape(n, k, n, k, 3).mean(axis=(1, 3))
    img = bpy.data.images.new("cinder_emit", n, n, alpha=False)
    img.colorspace_settings.name = "sRGB"
    rgba = np.concatenate([small, np.ones((n, n, 1))], axis=2).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    img.file_format = "PNG"
    img.update()
    img.pack()
    return img


def build_materials(img_atlas, img_tuft, img_emit):
    mat, nt, bsdf, tex, vc, mix_ = C._atlas_material("house", img_atlas)
    tex2 = nt.nodes.new("ShaderNodeTexImage")
    tex2.image = img_emit
    tex2.interpolation = "Linear"
    nt.links.new(tex2.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.0
    mat2, nt2, bsdf2, tex_t, vc2, mix2 = C._atlas_material("straw", img_tuft)
    tex_t.extension = "EXTEND"
    nt2.links.new(tex_t.outputs["Alpha"], bsdf2.inputs["Alpha"])
    mat2.use_backface_culling = False
    return mat, mat2


def main():
    argv = C.argv()
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else OUT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    arm = bpy.data.objects["AnimalArmature"]
    src = bpy.data.objects["Wolf"]
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o is not src:                                        # the pack's bone-shape icosphere
            bpy.data.objects.remove(o, do_unlink=True)
    ad = arm.animation_data                                                          # keep only the clips the world plays
    for tr in list(ad.nla_tracks):
        if tr.name not in KEEP:
            ad.nla_tracks.remove(tr)
    for a in list(bpy.data.actions):
        if a.name not in KEEP:
            bpy.data.actions.remove(a)
    gid = group_index(src)

    C.layout(TILES, SWATCHES)
    # the painted swatches (docs/art/swatches/): fur taken to a neutral grey so the vertex colours still dye it, the embers as painted
    # (they are the emissive map too), the bone tinted to the ivory of the spec, the rim a near-black charred fur
    def soft(a, k):
        m = a.reshape(-1, 3).mean(axis=0)
        return np.clip(m + (a - m) * k, 0, 1)
    arr = C.atlas({
        "fur": lambda h, w: soft(C.swatch_cell("fur", h, w, (TEX_AVG,) * 3), 0.55),
        "rim": lambda h, w: soft(C.swatch_cell("fur", h, w, (0.13, 0.105, 0.095)), 0.8),
        "coal": lambda h, w: np.clip(C.swatch_cell("embers", h, w, (0.215, 0.14, 0.114)) * 2.4, 0, 1),
        "bone": lambda h, w: C.swatch_cell("bone", h, w, (0.91, 0.86, 0.77)),
    })
    img_atlas = bh.make_image(arr)
    img_tuft = make_tuft_image()
    img_emit = emissive_image(arr)

    bm = bmesh.new()
    bm.from_mesh(src.data)
    dl = bm.verts.layers.deform.verify()
    cl = bm.faces.layers.int.new("cat")
    uv0 = bm.loops.layers.uv.new("UVMap")
    col = bm.loops.layers.float_color.new("Color")
    bm.verts.ensure_lookup_table()
    mat_names = [m.name for m in src.data.materials]
    light_verts = set()
    for f in bm.faces:
        name = mat_names[f.material_index]
        f[cl] = {"Eyes_Black": CAT_EYE, "Nose": CAT_NOSE}.get(name, CAT_BODY)
        if name == "Main_Light":
            for v in f.verts:
                light_verts.add(v.index)
    weights = Weights(bm, dl)
    lean_body(bm, dl, gid)
    bm.normal_update()
    body_faces = [f for f in bm.faces]
    bvh = BVHTree.FromBMesh(bm)
    created = []
    # the burnt patches, both flanks: centre behind the shoulder, mid-height to the back
    cy, cz, ry, rz = -0.45, 1.6, 0.5, 0.38
    patch_faces = []
    for side, ph in ((1, 0.4), (-1, 2.3)):
        patch_faces += patch(bm, bvh, dl, cl, uv0, side, cy, cz, ry, rz, ph, created)
        patch_faces += ribs(bm, bvh, dl, cl, side, cy, cz, ry, rz, ph, created)
    for v in created:
        weights.apply(v, dl)
    created.clear()

    def region(f, names, mn=0.5):
        ids = [gid[n] for n in names]
        return sum(gsum(v, dl, ids) for v in f.verts) / len(f.verts) >= mn

    def pick(pred, n):
        fs = [f for f in body_faces if f.is_valid and f[cl] == CAT_BODY and pred(f)]
        return [rng.choice(fs) for _ in range(n)] if fs else []

    spine = ("Back", "Torso", "Torso2", "Torso3", "Neck1", "Neck2")
    plans = [
        # name, faces, hang direction, length range, width range, colour kind
        ("ruff", pick(lambda f: region(f, ("Neck1", "Neck2", "Neck3", "Torso3"), 0.55), 60), Vector((0, 0.45, -1)), (0.36, 0.55), (0.24, 0.36), "fur"),
        ("belly", pick(lambda f: f.normal.z < -0.3 and region(f, ("Torso", "Torso2", "Back"), 0.6), 30), Vector((0, 0.2, -1)), (0.24, 0.4), (0.2, 0.3), "belly"),
        ("foreleg", pick(lambda f: f.normal.y > 0.25 and region(f, ("FrontUpperLeg.L", "FrontUpperLeg.R", "FrontShoulder.L", "FrontShoulder.R"), 0.5), 18), Vector((0, 0.2, -1)), (0.22, 0.34), (0.14, 0.2), "fur"),
        ("hindleg", pick(lambda f: f.normal.y > 0.15 and region(f, ("BackLeg.L", "BackLeg.R", "BackUpperLeg.L", "BackUpperLeg.R"), 0.5), 30), Vector((0, 0.3, -1)), (0.26, 0.42), (0.16, 0.24), "fur"),
        ("tail", pick(lambda f: region(f, ("Tail1", "Tail2", "Tail3", "Tail4", "Tail5", "Tail6", "Tail7", "Tail8"), 0.7), 46), Vector((0, 1.0, -0.3)), (0.28, 0.5), (0.18, 0.3), "tail"),
        ("spine", pick(lambda f: f.normal.z > 0.55 and region(f, spine + ("Tail1",), 0.55), 56), Vector((0, 0.7, 0.8)), (0.16, 0.28), (0.12, 0.2), "soot"),
        ("flank", pick(lambda f: abs(f.normal.x) > 0.55 and region(f, ("Torso", "Torso2", "Torso3", "Back"), 0.6), 64), Vector((0, 0.3, -1)), (0.28, 0.46), (0.2, 0.3), "fur"),
        ("cheek", pick(lambda f: abs(f.normal.x) > 0.5 and region(f, ("Head",), 0.7) and f.calc_center_median().y > -2.35, 14), Vector((0, 0.6, -0.6)), (0.14, 0.24), (0.12, 0.18), "fur"),
    ]
    # the ragged edge of each burnt patch: singed dark tufts leaning out of the rim
    rim_faces = [f for f in patch_faces if f[cl] == CAT_RIM]
    plans.append(("rim", [rng.choice(rim_faces) for _ in range(34)] if rim_faces else [], Vector((0, 0.5, -0.6)), (0.14, 0.24), (0.1, 0.16), "soot"))

    def body_colour(v):
        n = v.normal
        wt = lambda names: min(1.0, gsum(v, dl, [gid[x] for x in names]))
        spine_w = wt(("Back", "Torso", "Torso2", "Torso3", "Neck1", "Neck2", "Body"))
        under = v.index in light_verts and wt(("Back", "Torso", "Torso2", "Torso3")) > 0.5 and n.z < 0.35        # only the underside is the paler brown: the face and legs stay warm grey
        base = BELLY if under else FUR
        tail_w = wt(("Tail1", "Tail2", "Tail3", "Tail4", "Tail5", "Tail6", "Tail7", "Tail8"))
        patchy = 0.45 + 0.55 * bh.vnoise3(v.co, 0.35)
        s = sm(0.2, 0.62, n.z) * (0.55 + 0.45 * patchy) * spine_w * sm(1.5, 1.9, v.co.z)
        s = max(s, sm(-0.15, 0.45, n.z) * tail_w * (0.7 + 0.3 * patchy))
        s = max(s, 0.85 * wt(("Tail6", "Tail7", "Tail8")))                           # the tip singed dark
        s = max(s, 0.55 * wt(("Ear4.L", "Ear4.R", "Ear3.L", "Ear3.R")))
        c = mix(base, SOOT, min(1.0, s))
        low = sm(0.9, 0.2, v.co.z) * (1 - spine_w)                                   # the paws a little paler
        c = mix(c, (0.62, 0.58, 0.52), 0.25 * low)
        return c

    tufts = []
    for name, fs, hang, lr, wr, kind in plans:
        for f in fs:
            p, n = face_pt(f)
            if kind == "soot":
                c = SOOT
            elif kind == "belly":
                c = BELLY
            else:
                c = body_colour(min(f.verts, key=lambda v: (v.co - p).length_squared))
            c = tuple(max(0.0, min(1.0, x * rng.uniform(0.86, 1.1))) for x in c)
            length, width = rng.uniform(*lr), rng.uniform(*wr)
            fc = tuft(bm, uv0, dl, cl, p, n, hang, length, width, bend=0.6 if name != "spine" else 0.2,
                      lift=0.03, created=created)
            tufts.append((fc, c))
    for root, vs in created:                              # a card moves rigidly with its root: every corner takes the root's skin weights
        for v in vs:
            weights.apply(v, dl, root)
    created.clear()
    bm.normal_update()

    # per-face UVs, vertex colours
    for f in bm.faces:
        cat = f[cl]
        if cat == CAT_BODY:
            assign_uv(f, uv0, "fur", 1.1)
        elif cat in (CAT_COAL, CAT_RIM):
            u0, v0, u1, v1 = bh.tile_uv_rect("coal" if cat == CAT_COAL else "rim")
            for l in f.loops:
                uu = 0.5 + (l.vert.co.y - cy) / (2.5 * ry)
                vv = 0.5 + (l.vert.co.z - cz) / (2.5 * rz)
                l[uv0].uv = (u0 + max(0.0, min(1.0, uu)) * (u1 - u0), v0 + max(0.0, min(1.0, vv)) * (v1 - v0))
        elif cat == CAT_BONE:
            u0, v0, u1, v1 = bh.tile_uv_rect("bone")
            for l in f.loops:
                l[uv0].uv = (u0 + (0.2 + 0.6 * ((l.vert.co.y * 2.7) % 1.0)) * (u1 - u0), v0 + (0.2 + 0.6 * ((l.vert.co.z * 2.3) % 1.0)) * (v1 - v0))
        elif cat == CAT_EYE:
            for l in f.loops:
                l[uv0].uv = swatch_uv(1)
        elif cat == CAT_NOSE:
            for l in f.loops:
                l[uv0].uv = swatch_uv(0)
    for f in bm.faces:
        cat = f[cl]
        for l in f.loops:
            if cat == CAT_BODY:
                l[col] = (*vcol(body_colour(l.vert)), 1.0)
            elif cat in (CAT_COAL, CAT_RIM, CAT_BONE, CAT_EYE, CAT_NOSE):
                l[col] = (1.0, 1.0, 1.0, 1.0)
            else:
                l[col] = (1.0, 1.0, 1.0, 1.0)
    for (fc, c) in tufts:
        for k, l in enumerate(fc.loops):
            tone = 1.0 if k < 2 else 0.8
            l[col] = (*vcol(tuple(x * tone for x in c), 0.80), 1.0)
        fc.material_index = 1
    for f in bm.faces:
        if f[cl] != CAT_TUFT:
            f.material_index = 0
            f.smooth = True
    mesh = src.data
    mesh.materials.clear()
    mat, mat2 = build_materials(img_atlas, img_tuft, img_emit)
    mesh.materials.append(mat)
    mesh.materials.append(mat2)
    bm.to_mesh(mesh)
    bm.free()
    if "custom_normal" in mesh.attributes:
        mesh.attributes.remove(mesh.attributes["custom_normal"])
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    print("CINDER_WOLF_TRIANGLES", tris)

    # the smoke point: an empty on the spine above the ribs, riding the Torso bone
    sp = bpy.data.objects.new("smoke_point", None)
    sp.empty_display_type = "PLAIN_AXES"
    sp.empty_display_size = 0.2
    bpy.context.scene.collection.objects.link(sp)
    sp.parent = arm
    sp.parent_type = "BONE"
    sp.parent_bone = "Torso"
    bpy.context.view_layer.update()
    sp.matrix_world = Matrix.Translation((0.0, cy, 2.12))

    src.name = "cinder_wolf"
    ad.action = None
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (arm, src, sp):
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_texcoords=True, export_normals=True, export_vertex_color="MATERIAL",
        export_materials="EXPORT", export_image_format="AUTO", export_jpeg_quality=82,
        export_cameras=False, export_lights=False, export_skins=True, export_def_bones=False,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        export_optimize_animation_size=True,
    )
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    print("CINDER_WOLF_BYTES", os.path.getsize(out))
    print("CINDER_WOLF_OUT", out)


if __name__ == "__main__":
    main()
