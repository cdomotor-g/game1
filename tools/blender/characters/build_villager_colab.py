"""The villager (Corin Vale look sheet) from the Colab (Hunyuan3D-2 mini) shape, 25 Dec 2026: fix the face, colour from the sheet, cut down, rig, stage.

    blender --background --python tools/blender/characters/build_villager_colab.py -- [--out PATH] [--from-cache]

Input : tools/blender/living-test/colab-out/villager-hunyuan-mini.glb (git-ignored; 593,902 faces).
Output: tools/blender/characters/staged/living-test-villager-colab.glb (STAGED ONLY: Corin's live model, corin-vale.glb, is not touched).
The same finish as the Barrow Troll (tools/blender/monsters/build_barrow_troll_colab.py, whose functions this calls):
  * the thin Colab staff is cut out and replaced by a clean cylinder, its own node `staff` (grip at the origin, along glTF +Y, not skinned, as Corin's);
  * the face (soft, lopsided, the eyes one band) is made symmetrical and given eye sockets, lids and brows, a nose and lips, in the mesh, and its
    eyes, brows and mouth are painted on from the sheet's face panel;
  * 1.82 m (Corin's own height), under 8,000 triangles, one 1024 px JPEG atlas coloured from the sheet, pulled to its colours;
  * the people skeleton, scaled to this person, rest pose kept except the arms (the peasant's are out in a T; the arm clips are re-based so they
    still play the same poses), every clip the game plays on a person.
Licence: the shape is Hunyuan3D-2 mini output (Tencent Hunyuan 3D 2.0 Community License).
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender", "monsters"))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender", "living-test"))
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import build_barrow_troll_colab as TC  # noqa: E402

GLB = os.path.join(ROOT, "tools", "blender", "living-test", "colab-out", "villager-hunyuan-mini.glb")
OUT = os.path.join(HERE, "staged", "living-test-villager-colab.glb")
SHEET = os.path.join(ROOT, "docs", "art", "sheets", "character-corin-vale.png")
SCR = os.path.join(os.environ.get("TEMP", "."), "living-test", "villager-colab")
os.makedirs(SCR, exist_ok=True)
HEIGHT = 1.82                       # Corin Vale's own: the top of the hair (his live model's hair reaches 1.822 m)
STAFF_LEN = 1.90                    # a little taller than Corin
STAFF_R = 0.024
FRONT, SIDE, BACK = (80, 30, 470, 745), (540, 35, 800, 745), (900, 35, 1290, 745)
PEOPLE_CLIPS = ["Idle_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Fixing_Kneeling", "Sword_Attack", "Interact", "PickUp_Table"]   # components.json personModel.heroes.clips
STAFF_RAW = lambda z: (-0.33 - 0.1 * (z + 0.95), -0.185)          # the Colab staff's axis (x, y) at height z, measured on the raw shape


def argv():
    return TC.argv()


def arg(n, d=None):
    return TC.arg(n, d)


# ------------------------------------------------------------------ the face
def gauss(a, s):
    return np.exp(-(a / s) ** 2)


def face_features(x, z, hh):
    """Displacement in Y (negative = toward the viewer) of the face's features at (x, z) metres. hh = head height; eyes at the head's middle.
    Everything is a function of |x|, so it is symmetrical."""
    ax = np.abs(x)
    ze = 1.683                                    # eyes
    d = np.zeros_like(x)
    for_eye = gauss((ax - 0.034) / 0.021, 1) * gauss((z - ze) / 0.011, 1)
    d += 0.012 * for_eye                                                        # the socket
    d += -0.0045 * gauss((ax - 0.034) / 0.016, 1) * gauss((z - (ze + 0.012)) / 0.0045, 1)    # the upper lid
    d += -0.003 * gauss((ax - 0.034) / 0.014, 1) * gauss((z - (ze - 0.011)) / 0.004, 1)      # the lower lid
    d += -0.008 * gauss((z - (ze + 0.026)) / 0.009, 1) * np.clip(1 - ax / 0.075, 0, 1)       # the brow
    d += -0.011 * gauss(x / 0.011, 1) * np.clip((z - 1.615) / 0.07, 0, 1) * np.clip((1.73 - z) / 0.04, 0, 1)   # the nose's bridge
    d += -0.020 * gauss(x / 0.014, 1) * gauss((z - 1.626) / 0.013, 1)                                           # its tip
    d += -0.009 * gauss((ax - 0.020) / 0.008, 1) * gauss((z - 1.630) / 0.009, 1)                                # its wings
    zm = 1.588 + 0.011 * np.clip(ax / 0.032, 0, 1.4) ** 2                       # the mouth line, turned up at its corners (a smile)
    d += -0.0065 * gauss((z - (zm + 0.011)) / 0.0065, 1) * np.clip(1 - ax / 0.036, 0, 1)                        # the upper lip
    d += -0.0075 * gauss((z - (zm - 0.011)) / 0.0075, 1) * np.clip(1 - ax / 0.032, 0, 1)                        # the lower lip
    d += 0.006 * gauss((z - zm) / 0.0028, 1) * np.clip(1 - ax / 0.040, 0, 1)                                    # the line between them
    d += -0.006 * gauss(x / 0.022, 1) * gauss((z - 1.553) / 0.012, 1)                                           # the chin
    return d


def fix_face(co):
    """Make the head symmetrical (the surface's front, averaged with its mirror) and rebuild the eyes, lids, nose and mouth in it."""
    out = co.copy()
    reg = (co[:, 2] > 1.50) & (np.abs(co[:, 0]) < 0.16) & (co[:, 1] < 0.02)
    CELL = 0.004
    ix = np.round((co[:, 0] + 0.2) / CELL).astype(int)
    iz = np.round((co[:, 2] - 1.4) / CELL).astype(int)
    nx, nz = int(0.4 / CELL) + 1, int(0.5 / CELL) + 1
    grid = np.full((nz, nx), np.nan, np.float32)
    sel = np.where(reg)[0]
    key = iz[sel] * nx + ix[sel]
    order = np.lexsort((co[sel, 1], key))
    ks, ys = key[order], co[sel, 1][order]
    starts = np.r_[0, np.where(np.diff(ks) != 0)[0] + 1]
    for s, e in zip(starts, np.r_[starts[1:], len(ks)]):
        grid[ks[s] // nx, ks[s] % nx] = ys[s + int((e - s) * 0.25)]                # the front skin (the quarter-point: not a stray strand of hair)
    for _ in range(2):                                                               # fill cell gaps
        pad = np.pad(grid, 1, constant_values=np.nan)
        nb = np.stack([pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]])
        fill = np.isnan(grid) & (~np.isnan(nb)).any(0)
        grid = np.where(fill, np.nanmean(nb, axis=0), grid)
    sym = np.where(np.isnan(grid), np.nan, 0.5 * (grid + grid[:, ::-1]))           # the mirror of column i is nx-1-i (the grid is centred on x = 0)
    r = np.clip(iz, 0, nz - 1)
    c = np.clip(ix, 0, nx - 1)
    h0, h1 = grid[r, c], sym[r, c]
    near = reg & np.isfinite(h0) & (np.abs(co[:, 1] - h0) < 0.025)               # only the face's own surface moves
    w = np.clip((0.16 - np.abs(co[:, 0])) / 0.03, 0, 1) * np.clip((co[:, 2] - 1.50) / 0.03, 0, 1) * np.clip((1.80 - co[:, 2]) / 0.03, 0, 1)
    dy = np.where(near, np.where(np.isfinite(h1), h1 - h0, 0.0) + face_features(co[:, 0], co[:, 2], 0.27), 0.0)
    out[:, 1] = co[:, 1] + dy * w
    print("FACE_FIXED", int(near.sum()), "vertices moved; mean asymmetry before", float(np.nanmean(np.abs(grid - grid[:, ::-1]))))
    return out


# ------------------------------------------------------------------ prep
def prep_high():
    cache = os.path.join(SCR, "villager-hi.npz")
    if "--from-cache" in argv() and os.path.exists(cache):
        d = np.load(cache)
        return d["co"], d["tri"], d["staff"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB)
    src = bpy.data.objects["geometry_0"]
    co, tri = TC.mesh_arrays(src)
    bpy.data.objects.remove(src, do_unlink=True)
    lab = TC.components(len(co), tri)
    ids, counts = np.unique(lab, return_counts=True)
    keep_v = lab == ids[np.argmax(counts)]
    remap = -np.ones(len(co), np.int64)
    remap[keep_v] = np.arange(keep_v.sum())
    tri = remap[tri[keep_v[tri].all(axis=1)]].astype(np.int32)
    co = co[keep_v]
    # the staff: everything within 5 cm of its axis, bar the hand's own grip (z 0.05 .. 0.33 raw)
    ax = np.stack([STAFF_RAW(co[:, 2])[0], np.full(len(co), STAFF_RAW(0)[1])], 1)
    rad = np.hypot(co[:, 0] - ax[:, 0], co[:, 1] - ax[:, 1])
    st = (rad < 0.05) & (co[:, 2] > -1.01) & (co[:, 2] < 0.9) & ~((co[:, 2] > 0.04) & (co[:, 2] < 0.34))
    keep_t = ~st[tri].any(axis=1)
    tri = tri[keep_t]
    used = np.zeros(len(co), bool)
    used[tri.ravel()] = True
    remap = -np.ones(len(co), np.int64)
    remap[used] = np.arange(used.sum())
    tri = remap[tri].astype(np.int32)
    co = co[used]
    print("VILLAGER_STAFF_CUT", int(st.sum()), "verts;", len(co), "verts left")
    z0, z1 = co[:, 2].min(), co[:, 2].max()
    k = HEIGHT / (z1 - z0)
    mid = np.median(co[(co[:, 2] > z0 + 0.2 * (z1 - z0)) & (co[:, 2] < z0 + 0.7 * (z1 - z0))], axis=0)
    off = np.array([mid[0], mid[1], z0], np.float32)
    co = ((co - off) * k).astype(np.float32)
    # the staff's axis in the new frame: bottom and grip points
    pa = (np.array([STAFF_RAW(-1.0)[0], STAFF_RAW(-1.0)[1], -1.0]) - off) * k
    pb = (np.array([STAFF_RAW(0.2)[0], STAFF_RAW(0.2)[1], 0.2]) - off) * k
    staff = np.concatenate([pa, pb, [k]]).astype(np.float32)
    co = fix_face(co)
    np.savez(cache, co=co, tri=tri, staff=staff)
    return co, tri, staff


# ------------------------------------------------------------------ colour and the low mesh
STRIP = TC.STRIP
PATCH_ORDER = ["staff", "grip", "x", "y"]
STAFF_C = (0x8A / 255, 0x6A / 255, 0x44 / 255)


def colour_high(npz):
    import subprocess
    outp = os.path.join(SCR, "villager-vcol.npy")
    if not ("--from-cache" in argv() and os.path.exists(outp)):
        r = subprocess.run(["python", "-I", os.path.join(ROOT, "tools", "blender", "monsters", "colour_project.py"), npz, SHEET, outp,
                            "--front", ",".join(map(str, FRONT)), "--side", ",".join(map(str, SIDE)), "--back", ",".join(map(str, BACK)),
                            "--height", str(HEIGHT), "--align", "--sharp", "1.50,1.80,0.12,1.0", "--detail", "canvas,hide",
                            "--detail-mode", "cloth", "--tile", "0.5", "--detail-k", "0.45", "--blur", "2.5", "--power", "6", "--erode", "3", "--fallback", "0.45,0.40,0.32"],
                           capture_output=True, text=True)
        print(r.stdout.strip(), r.stderr.strip()[-500:])
    col = np.load(outp)
    return col


def paint_face(co, col):
    """Eyes, brows, nostrils and mouth painted at the very coordinates face_features() shapes them at, so colour and geometry cannot disagree
    (the sheet's face, projected, lands a few millimetres off and turns to mud). Symmetrical by construction."""
    x, z, y = co[:, 0], co[:, 2], co[:, 1]
    ax = np.abs(x)
    front = (y < -0.02) & (z > 1.50) & (z < 1.82) & (ax < 0.12)
    cheek = front & (z > 1.58) & (z < 1.66) & (ax > 0.03) & (ax < 0.07)
    skin = np.median(col[cheek], axis=0) if cheek.any() else np.array([0.75, 0.58, 0.46])
    skin = np.clip(skin * 1.12, 0, 1)
    out = col.copy()
    def lerp(mask, c, a=1.0):
        w = np.clip(mask, 0, 1)[:, None] * a
        out[:] = out * (1 - w) + np.array(c, np.float32) * w
    skinzone = front & (z < 1.75) & (z > 1.54) & (ax < 0.095)
    lerp(skinzone.astype(np.float32) * np.clip((0.095 - ax) / 0.02, 0, 1), skin, 0.85)       # the face's skin, its own colour (the hood and hair stay as they are)
    ze = 1.683
    e = ((ax - 0.034) / 0.0145) ** 2 + ((z - ze) / 0.0078) ** 2
    lerp(front * np.clip((1.0 - e) * 6, 0, 1), (0.86, 0.82, 0.74))                          # the whites
    iris = ((ax - 0.034) / 0.0068) ** 2 + ((z - ze) / 0.0068) ** 2
    lerp(front * np.clip((1.0 - iris) * 6, 0, 1), (0.22, 0.14, 0.08))                       # the iris
    lerp(front * np.clip((1.0 - iris * 5) * 6, 0, 1), (0.03, 0.02, 0.02))                   # the pupil
    lid = np.exp(-((z - (ze + 0.0085 - 0.004 * ((ax - 0.034) / 0.014) ** 2)) / 0.0017) ** 2) * (np.abs(ax - 0.034) < 0.016)
    lerp(front * lid, (0.20, 0.11, 0.08), 0.9)                                              # the upper lid's line
    brow = np.exp(-((z - (ze + 0.027 + 0.006 * np.clip(1 - np.abs(ax - 0.036) / 0.025, 0, 1))) / 0.0038) ** 2) * ((ax > 0.012) & (ax < 0.060))
    lerp(front * brow, (0.17, 0.10, 0.07))                                                  # the brows, arched
    zm = 1.588 + 0.011 * np.clip(ax / 0.032, 0, 1.4) ** 2
    lips = np.exp(-((z - zm) / 0.0105) ** 2) * np.clip(1 - ax / 0.034, 0, 1)
    lerp(front * lips, (0.62, 0.34, 0.30), 0.75)
    lerp(front * np.exp(-((z - zm) / 0.0017) ** 2) * np.clip(1 - ax / 0.038, 0, 1), (0.30, 0.12, 0.11))   # the line between the lips
    for sx in (-1, 1):
        d = ((x - sx * 0.011) / 0.0042) ** 2 + ((z - 1.617) / 0.0036) ** 2
        lerp(front * np.clip((1 - d) * 4, 0, 1), (0.24, 0.13, 0.10))                         # the nostrils
    return out


def region_of(v):
    x, y, z = v.co
    if z > 1.50:
        return "head"
    if z < 0.30:
        return "ext"                                          # the boots
    return "body"


def make_low(co, tri, col):
    import lib_finish as F
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hi = TC.hi_object(co, tri, col, (np.zeros(len(co), np.float32), np.zeros(len(co), np.float32)))
    hi.data.materials.append(TC.emit_material("hi_col", "c"))
    lo = hi.copy()
    lo.data = hi.data.copy()
    lo.name = "villager"
    bpy.context.scene.collection.objects.link(lo)
    lo.data.materials.clear()
    for ca in list(lo.data.color_attributes):
        lo.data.color_attributes.remove(ca)
    F.decimate_to(lo, 120000)
    TC.decimate_regions(lo, {"body": 4000, "head": 2200, "ext": 700}, region_of)
    for p in lo.data.polygons:
        p.use_smooth = True
    print("LOW_TRIS", F.tri_count(lo))
    F.uv_smart(lo, 0.004)
    uvl = lo.data.uv_layers.active.data
    uv = np.empty(len(uvl) * 2, np.float32)
    uvl.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    uv[:, 1] *= STRIP
    uvl.foreach_set("uv", uv.ravel())
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 1
    img = bpy.data.images.new("atlas_colour", 1024, 1024, alpha=False)
    lm = bpy.data.materials.new("lo_colour")
    lm.use_nodes = True
    tex = lm.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    lm.node_tree.nodes.active = tex
    lo.data.materials.append(lm)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    hi.select_set(True)
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.bake(type="EMIT", use_selected_to_active=True, cage_extrusion=0.03, max_ray_distance=0.15, margin=10, use_clear=True)
    p = os.path.join(SCR, "atlas-colour.png")
    img.filepath_raw = p
    img.file_format = "PNG"
    img.save()
    bpy.data.objects.remove(hi, do_unlink=True)
    lo.data.materials.clear()
    return lo, p


def finish_atlas(path_png):
    import shutil
    import lib_finish as F
    atl = os.path.join(SCR, "atlas.png")
    shutil.copy(path_png, atl)
    F.palette_pull(atl, SHEET, FRONT)
    im = bpy.data.images.load(atl)
    im.colorspace_settings.name = "Non-Color"
    a = np.array(im.pixels[:], np.float32).reshape(1024, 1024, 4)
    y0 = int(STRIP * 1024) + 8
    rel = TC.swatch_rel("hide")
    wood = np.array(STAFF_C, np.float32)
    g = 0.85 + 0.3 * (0.5 * np.sin(np.arange(1024) * 0.35) + 0.5) * 0.5            # long grain
    a[y0:, 0:256, :3] = np.clip(wood * g[None, :256, None] * (0.9 + 0.1 * rel[: 1024 - y0, :256, None]), 0, 1)
    a[y0:, 256:512, :3] = (0.18, 0.13, 0.10)
    a[..., 3] = 1.0
    im.pixels.foreach_set(a.ravel())
    im.update()
    jpg = os.path.join(SCR, "atlas.jpg")
    im.file_format = "JPEG"
    im.save(filepath=jpg, quality=74)
    print("ATLAS_JPG", os.path.getsize(jpg), "bytes")
    return jpg


# ------------------------------------------------------------------ the staff, its own node
def make_staff(staff):
    """A clean 6-sided staff along the Colab staff's axis, grip at the node's origin, along +Z (glTF +Y), not skinned."""
    pa, pb = Vector(staff[0:3]), Vector(staff[3:6])
    d = (pb - pa).normalized()
    if d.z < 0:
        d = -d
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    n = 6
    t0, t1 = -(pb - pa).dot(d) - 0.0, STAFF_LEN - (pb - pa).dot(d)         # bottom at the ground, the grip at t = 0
    # bottom end on the ground: solve for the parameter where z = 0
    t0 = (0 - pb.z) / d.z
    t1 = t0 + STAFF_LEN
    u = d.cross(Vector((0, 1, 0))).normalized()
    v = d.cross(u)
    rings = []
    for t in (t0, t1):
        rings.append([bm.verts.new(d * t + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * STAFF_R) for k in range(n)])
    for k in range(n):
        j = (k + 1) % n
        f = bm.faces.new([rings[0][k], rings[0][j], rings[1][j], rings[1][k]])
        f.smooth = True
        for l in f.loops:
            l[uvl].uv = (0.125, 0.5 + STRIP / 2 + 0.04)
    for r, rev in ((rings[0], True), (rings[1], False)):
        f = bm.faces.new(r[::-1] if rev else r)
        for l in f.loops:
            l[uvl].uv = (0.125, 0.5 + STRIP / 2 + 0.04)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("staff")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("staff", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = pb                                       # the origin is the grip (the hand, where the Colab shape held it)
    for p in me.polygons:
        p.use_smooth = True
    return ob


def main():
    co, tri, staff = prep_high()
    print("HIGH", co.shape, tri.shape, co.min(0), co.max(0))
    if arg("--until") == "prep":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        TC.mesh_from_arrays("villager_hi", co, tri)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCR, "villager-hi.blend"))
        return
    col = paint_face(co, colour_high(os.path.join(SCR, "villager-hi.npz")))
    lo, png = make_low(co, tri, col)
    jpg = finish_atlas(png)
    import lib_finish as F
    F.atlas_material(lo, jpg, 0.95)
    sob = make_staff(staff)
    sob.data.materials.append(lo.data.materials[0])
    if arg("--until") == "low":
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCR, "villager-lo.blend"))
        return
    arm = TC.import_skeleton(PEOPLE_CLIPS)
    TC.rebase_arms(arm)
    TC.scale_skeleton(arm, float(arg("--skel-scale", "1.06")))
    TC.attach_mesh(arm, lo)
    tris = sum(len(p.vertices) - 2 for p in lo.data.polygons)
    print("VILLAGER_TRIANGLES", tris, "+ staff", sum(len(p.vertices) - 2 for p in sob.data.polygons))
    assert tris < 8000, tris
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCR, "villager-rigged.blend"))
    out = os.path.abspath(arg("--out", OUT))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    TC.export(arm, lo, out, jpg, prefix="villager", extra=(sob,))
    print("VILLAGER_OUT", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
