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
sys.path.insert(0, HERE)
import build_barrow_troll_colab as TC  # noqa: E402
import villager_head as VH  # noqa: E402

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


CX, CY = 0.012, -0.065              # the head's axis (x, y) on the 1.82 m shape
CUT_Z = 1.575                       # the Colab head and hood top are cut off here; the collar below stays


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
    cut = (co[:, 2] > CUT_Z) | ((co[:, 2] > 1.522) & (np.hypot(co[:, 0] - CX, co[:, 1] - CY) < 0.088)) | ((co[:, 2] > 1.525) & (co[:, 1] < -0.105) & (np.abs(co[:, 0] - CX) < 0.115))                                                         # the Colab head and the hood above the collar: replaced by build_head
    tri = tri[~cut[tri].any(axis=1)]
    used = np.zeros(len(co), bool)
    used[tri.ravel()] = True
    remap = -np.ones(len(co), np.int64)
    remap[used] = np.arange(used.sum())
    tri = remap[tri].astype(np.int32)
    co = co[used]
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


BODY_TRIS, SKIN_TRIS, EYE_TRIS = 2700, 2000, 200            # the rest: hair about 1,100, neckerchief and collar about 450, hands and feet 600


def region_of(v):
    x, y, z = v.co
    if z > 1.50:
        return "head"
    if z < 0.30:
        return "ext"                                          # the boots
    return "body"


def unwrap_parts(lo, angles, kfun, margin):
    """Unwrap each part on its own (its own angle limit), give every island the texel density its part wants (kfun(part, centre) times the body's), then
    pack the lot. The face's islands get several times the body's density; what is hidden (the back of the head under the hair) gets less."""
    import lib_finish as F
    me = lo.data
    part = np.zeros(len(me.polygons), np.int32)
    me.attributes["part"].data.foreach_get("value", part)
    F.select_only(lo)
    for pi, ang in angles.items():
        bpy.ops.object.mode_set(mode="EDIT")
        bm = bmesh.from_edit_mesh(me)
        lay = bm.faces.layers.int.get("part")
        for f in bm.faces:
            f.select_set(f[lay] == pi)
        bm.select_flush(True)
        bmesh.update_edit_mesh(me)
        bpy.ops.uv.smart_project(angle_limit=math.radians(ang), island_margin=0.003)
        bpy.ops.object.mode_set(mode="OBJECT")
    uvl = me.uv_layers.active.data
    parent = list(range(len(me.polygons)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    seen = {}
    for p in me.polygons:
        for li in p.loop_indices:
            u = uvl[li].uv
            key = (me.loops[li].vertex_index, round(u[0], 5), round(u[1], 5))
            if key in seen:
                parent[find(p.index)] = find(seen[key])
            else:
                seen[key] = p.index
    isl = {}
    for p in me.polygons:
        isl.setdefault(find(p.index), []).append(p.index)
    for polys in isl.values():
        loops = [li for i in polys for li in me.polygons[i].loop_indices]
        uvs = np.array([uvl[li].uv[:] for li in loops], np.float32)
        a3 = sum(me.polygons[i].area for i in polys)
        au = 0.0
        for i in polys:
            lp = [uvl[li].uv for li in me.polygons[i].loop_indices]
            au += abs((lp[1][0] - lp[0][0]) * (lp[2][1] - lp[0][1]) - (lp[2][0] - lp[0][0]) * (lp[1][1] - lp[0][1])) / 2
        cen = np.mean([me.polygons[i].center for i in polys], axis=0)
        k = kfun(int(part[polys[0]]), cen)
        sc = k / max(np.sqrt(au / max(a3, 1e-12)), 1e-9)
        c = (uvs.min(0) + uvs.max(0)) / 2
        for li, u in zip(loops, uvs):
            uvl[li].uv = tuple(c + (u - c) * sc)
    F.select_only(lo)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=False, margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")
    print("UV islands", len(isl))


PARTS = {"body": 0, "skin": 1, "eyes": 2, "hair": 3, "neck": 4}


def tag_part(ob, idx):
    me = ob.data
    at = me.attributes.new("part", "INT", "FACE")
    at.data.foreach_set("value", np.full(len(me.polygons), idx, np.int32))
    for p in me.polygons:
        p.use_smooth = True


def make_low(co, tri, col, H):
    import lib_finish as F
    VH = sys.modules["villager_head"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    zero = np.zeros(len(co), np.float32)
    hi_body = TC.hi_object(co, tri, col, (zero, zero))
    hi_body.data.materials.append(TC.emit_material("hi_col", "c"))
    his = {"body": hi_body}
    for nm in ("skin", "eyes", "hair", "neck"):
        c, t, cl = H[nm + "_hi"]
        z = np.zeros(len(c), np.float32)
        ob = TC.hi_object(c, t, cl, (z, z))
        ob.name = "hi_" + nm
        ob.data.materials.append(TC.emit_material("hi_" + nm, "c"))
        his[nm] = ob
    # the low body: the Colab shape cut down (its head and hood top are already gone)
    lo_body = hi_body.copy()
    lo_body.data = hi_body.data.copy()
    lo_body.name = "lo_body"
    bpy.context.scene.collection.objects.link(lo_body)
    lo_body.data.materials.clear()
    for ca in list(lo_body.data.color_attributes):
        lo_body.data.color_attributes.remove(ca)
    F.decimate_to(lo_body, 120000)
    TC.decimate_regions(lo_body, {"body": BODY_TRIS, "head": 150, "ext": 600}, region_of)
    los = {"body": lo_body}
    sc, st = H["skin_base"]
    lo_skin = TC.mesh_from_arrays("lo_skin", VH.smile_warp(sc), st)
    F.decimate_to(lo_skin, SKIN_TRIS)
    los["skin"] = lo_skin
    ec, et = H["eyes_base"]
    lo_eyes = TC.mesh_from_arrays("lo_eyes", ec, et)
    F.decimate_to(lo_eyes, EYE_TRIS)
    los["eyes"] = lo_eyes
    for nm in ("hair", "neck"):
        c, t = H[nm + "_lo"]
        a_ = c[t[:, 0]]
        b_ = c[t[:, 1]]
        c_ = c[t[:, 2]]
        ok = np.linalg.norm(np.cross(b_ - a_, c_ - a_), axis=1) > 1e-9              # the dome's pole closes up: its slivers go
        los[nm] = TC.mesh_from_arrays("lo_" + nm, c, t[ok])
    for nm, ob in los.items():
        tag_part(ob, PARTS[nm])
    F.select_only(lo_body)
    for ob in los.values():
        ob.select_set(True)
    bpy.context.view_layer.objects.active = lo_body
    bpy.ops.object.join()
    lo = lo_body
    lo.name = "villager"
    print("LOW_TRIS", F.tri_count(lo), {nm: ob for nm, ob in []})
    def want(p, c):
        if p == 1:                                           # the head: the face (in front, above the neckerchief) most, the hidden back little
            return 3.2 if (c[1] < VH.CY_H - 0.02 and c[2] > 1.56) else 1.0
        return {0: 1.0, 2: 3.2, 3: 1.1, 4: 1.0}[p]
    unwrap_parts(lo, {0: 89, 1: 88, 2: 88, 3: 88, 4: 88}, want, 0.008)
    uvl = lo.data.uv_layers.active.data
    uv = np.empty(len(uvl) * 2, np.float32)
    uvl.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    uv[:, 1] *= STRIP
    uvl.foreach_set("uv", uv.ravel())
    sc_ = bpy.context.scene
    sc_.render.engine = "CYCLES"
    sc_.cycles.device = "CPU"
    sc_.cycles.samples = 1
    img = bpy.data.images.new("atlas_colour", 1024, 1024, alpha=False)
    lm = bpy.data.materials.new("lo_colour")
    lm.use_nodes = True
    tex = lm.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    lm.node_tree.nodes.active = tex
    lo.data.materials.append(lm)
    bake = [("body", 0.03, 0.15), ("skin", 0.012, 0.04), ("eyes", 0.008, 0.03), ("hair", 0.020, 0.07), ("neck", 0.012, 0.05)]
    for i, (nm, ext, dist) in enumerate(bake):
        dup = lo.copy()
        dup.data = lo.data.copy()
        sc_.collection.objects.link(dup)
        bm = bmesh.new()
        bm.from_mesh(dup.data)
        lay = bm.faces.layers.int.get("part")
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[lay] != PARTS[nm]], context="FACES")
        bm.to_mesh(dup.data)
        bm.free()
        for o in sc_.objects:
            o.select_set(False)
        his[nm].select_set(True)
        dup.select_set(True)
        bpy.context.view_layer.objects.active = dup
        bpy.ops.object.bake(type="EMIT", use_selected_to_active=True, cage_extrusion=ext, max_ray_distance=dist, margin=8, use_clear=(i == 0))
        bpy.data.objects.remove(dup, do_unlink=True)
        print("BAKED", nm)
        if nm == "body":                                   # the Colab body is pulled toward the sheet's palette; the head, hair and neckerchief are painted from the sheet already
            pb = os.path.join(SCR, "atlas-body.png")
            img.filepath_raw = pb
            img.file_format = "PNG"
            img.save()
            F.palette_pull(pb, SHEET, FRONT)
            img.filepath = pb
            img.reload()
            img.colorspace_settings.name = "sRGB"
    p = os.path.join(SCR, "atlas-colour.png")
    img.filepath_raw = p
    img.file_format = "PNG"
    img.save()
    for ob in his.values():
        bpy.data.objects.remove(ob, do_unlink=True)
    lo.data.materials.clear()
    return lo, p


def finish_atlas(path_png):
    import shutil
    import lib_finish as F
    atl = os.path.join(SCR, "atlas.png")
    shutil.copy(path_png, atl)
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


def head_weights(lo):
    """The head, its eyes and its hair follow the Head bone (the skin and the hair's fall share it with neck_01), the neckerchief and collar follow the neck:
    set by hand, so nothing the bone-heat map made between the shells (hair on skin on collar) decides how the head turns."""
    me = lo.data
    part = np.zeros(len(me.polygons), np.int32)
    me.attributes["part"].data.foreach_get("value", part)
    vpart = np.zeros(len(me.vertices), np.int32)
    for p in me.polygons:
        for v in p.vertices:
            vpart[v] = part[p.index]
    vg = {g.name: g for g in lo.vertex_groups}
    for nm in ("Head", "neck_01", "spine_03"):
        assert nm in vg, nm
    S = VH.S
    n = 0
    for v in me.vertices:
        pt = vpart[v.index]
        if pt in (0,):
            continue
        z = v.co[2]
        if pt == 1:
            w = {"Head": float(S((z - 1.540) / 0.040))}
            w["neck_01"] = 1 - w["Head"]
        elif pt == 2:
            w = {"Head": 1.0}
        elif pt == 3:
            h = float(S((z - 1.52) / 0.10))
            w = {"Head": h, "neck_01": (1 - h) * 0.6, "spine_03": (1 - h) * 0.4}
        else:
            nk = float(S((z - 1.47) / 0.05))
            w = {"neck_01": nk, "spine_03": 1 - nk}
        for g in lo.vertex_groups:
            try:
                g.remove([v.index])
            except RuntimeError:
                pass
        for k, x in w.items():
            if x > 1e-4:
                vg[k].add([v.index], x, "REPLACE")
        n += 1
    print("HEAD_WEIGHTS", n, "vertices set by hand")


def main():
    co, tri, staff = prep_high()
    print("HIGH", co.shape, tri.shape, co.min(0), co.max(0))
    if arg("--until") == "prep":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        TC.mesh_from_arrays("villager_hi", co, tri)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SCR, "villager-hi.blend"))
        return
    col = colour_high(os.path.join(SCR, "villager-hi.npz"))
    H = VH.prepare(co)                                                   # the grafted head, the new hair, the neckerchief and collar
    lo, png = make_low(co, tri, col, H)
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
    head_weights(lo)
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
