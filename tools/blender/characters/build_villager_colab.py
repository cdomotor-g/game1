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


# ------------------------------------------------------------------ the head (round 3: rebuilt clean, the hair its own shape, apart from the hood)
CX, CY = 0.012, -0.065              # the head's axis (x, y) on the 1.82 m shape
CUT_Z = 1.575                       # the Colab head and hood top are cut off here; the collar below stays
NECK_Z = 1.470                      # the new neck runs down into the collar
ZE, EX = 1.683, 0.034               # the eyes' height and their distance from the middle


def G(a):
    return np.exp(-np.asarray(a, np.float32) ** 2)


def S(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def face_masks(x, z):
    """The face as one set of numbers: (dy, P). dy = displacement in Y (negative = toward the viewer), P = the masks the colour is laid with, both from
    the same coordinates. x is measured from the head's axis, everything is a function of |x| so it is symmetrical."""
    ax = np.abs(x)
    P = {}
    sock = G((ax - EX) / 0.022) * G((z - ZE) / 0.0125)
    ball = G((ax - EX) / 0.0135) * G((z - ZE) / 0.0085)
    uplid = G((ax - EX) / 0.017) * G((z - (ZE + 0.0105)) / 0.0045)
    lolid = G((ax - EX) / 0.015) * G((z - (ZE - 0.0105)) / 0.0042)
    zb = ZE + 0.027 + 0.006 * np.clip(1 - np.abs(ax - 0.036) / 0.026, 0, 1)
    brow = G((z - zb) / 0.0058) * np.clip(1 - ax / 0.072, 0, 1) ** 0.6 * (ax > 0.010)
    d = 0.011 * sock - 0.004 * ball - 0.006 * uplid - 0.004 * lolid - 0.007 * brow
    d += -0.008 * G(ax / 0.016) * np.clip((z - 1.615) / 0.07, 0, 1) * np.clip((1.735 - z) / 0.04, 0, 1)      # the nose's bridge
    d += -0.026 * G(ax / 0.0145) * G((z - 1.627) / 0.0135)                                                  # its tip
    d += -0.013 * G((ax - 0.021) / 0.009) * G((z - 1.630) / 0.010)                                          # its wings
    nostril = G((ax - 0.0125) / 0.0055) * G((z - 1.6165) / 0.0038)
    d += 0.006 * nostril
    philt = G(ax / 0.006) * np.clip((z - 1.598) / 0.012, 0, 1) * np.clip((1.614 - z) / 0.010, 0, 1)
    d += 0.003 * philt
    zm = 1.588 + 0.011 * np.clip(ax / 0.032, 0, 1.4) ** 2                                                   # the mouth line, corners turned up
    mline = G((z - zm) / 0.0030) * np.clip(1 - ax / 0.040, 0, 1) ** 0.4
    upp = G((z - (zm + 0.0105)) / 0.0068) * np.clip(1 - ax / 0.036, 0, 1)
    low = G((z - (zm - 0.0115)) / 0.0078) * np.clip(1 - ax / 0.031, 0, 1)
    d += 0.007 * mline - 0.008 * upp - 0.009 * low
    d += -0.008 * G((ax - 0.052) / 0.020) * G((z - 1.622) / 0.020)                                          # the cheeks, lifted by the smile
    crease = G(((np.hypot(ax - 0.048, z - 1.600) - 0.030)) / 0.0040) * (z < 1.608) * (ax > 0.040)             # a smile line round each mouth corner
    d += 0.004 * crease
    d += -0.009 * G(ax / 0.020) * G((z - 1.5555) / 0.011)                                                   # the chin
    d += 0.003 * G((z - 1.568) / 0.003) * np.clip(1 - ax / 0.03, 0, 1)                                      # the line above it
    forehead = G((ax) / 0.055) * G((z - 1.742) / 0.022) * -0.003
    d += forehead
    P.update(sock=sock, ball=ball, uplid=uplid, lolid=lolid, brow=brow, zb=zb, nostril=nostril, mline=mline, upp=upp, low=low, crease=crease, zm=zm)
    return d.astype(np.float32), P


RY = ([1.470, 1.500, 1.525, 1.545, 1.553, 1.590, 1.630, 1.670, 1.730, 1.780, 1.806, 1.818], [0.100, 0.098, 0.090, 0.074, 0.088, 0.099, 0.104, 0.106, 0.098, 0.076, 0.040, 0.006])
WS = 1.24                           # the head's width over the first build's (round 3 asked for a broader head)
RX = ([1.470, 1.500, 1.525, 1.545, 1.553, 1.590, 1.630, 1.670, 1.730, 1.780, 1.806, 1.818], [0.100, 0.098, 0.090, 0.066, 0.054, 0.068, 0.076, 0.079, 0.074, 0.056, 0.030, 0.005])
RX = (RX[0], [v * (WS if z >= 1.553 else 1.0) for z, v in zip(*RX)])


def build_head(co_rest):
    """A new head, neck to crown, as a grid of rings (a clean surface, 192 points round): the skull and jaw, the face carved in by face_masks, the hair
    a shell over the skull with its own locks, its own hairline and a ragged hem, and a hood collar flaring out to meet the cut edge of the Colab hood.
    Returns (co, tri, colour, hair_mask)."""
    NA = 192
    zs = np.arange(NECK_Z, 1.8185, 0.0035)
    th = np.arange(NA) * 2 * np.pi / NA
    Z, T = np.meshgrid(zs, th, indexing="ij")
    ry = np.interp(Z, *RY)
    rx = np.interp(Z, *RX)
    sn, cs = np.sin(T), np.cos(T)
    xl = rx * sn                                   # x from the axis, y from the axis (negative = front)
    yl = -ry * cs
    xs = xl / WS                                   # the face's own x: features and paint keep their proportions on the wider head
    ax = np.abs(xs)
    ang = np.abs(np.arctan2(sn, cs))               # the angle off the face, 0 front, pi back
    # the hair
    lock = 0.5 + 0.5 * (0.65 * np.sin(22 * T + 2.2 * np.sin(Z * 38 + 3 * T)) + 0.35 * np.sin(13 * T + 1.7 + 3.0 * np.sin(Z * 23)))
    hem = 1.646 + 0.010 * np.sin(23 * T) + 0.006 * np.sin(47 * T + 1)
    hl_face = 1.755 - 0.022 * (np.minimum(ax, 0.056) / 0.056) ** 2 - 0.145 * S((ax - 0.056) / 0.012)
    hl = np.where(ang < 1.9, np.maximum(hl_face, hem - 0.03 * 0 - 0.0) * 0 + hl_face, hem)
    hl = np.where(ang >= 1.9, hem, np.where(ang > 1.35, hl_face * (1 - S((ang - 1.35) / 0.55)) + hem * S((ang - 1.35) / 0.55), hl_face))
    hair = S((Z - hl) / 0.005)
    t = hair * (0.011 + 0.0075 * lock)
    # the flare of the hood collar, back and sides only
    zr = co_rest[(co_rest[:, 2] > CUT_Z - 0.030) & (co_rest[:, 2] < CUT_Z + 0.001)]
    angr = np.arctan2(zr[:, 0] - CX, -(zr[:, 1] - CY))
    rr = np.hypot(zr[:, 0] - CX, zr[:, 1] - CY)
    bins = np.linspace(-np.pi, np.pi, 33)
    Rb = np.array([rr[(angr >= bins[i]) & (angr < bins[i + 1])].max() if ((angr >= bins[i]) & (angr < bins[i + 1])).any() else 0.0 for i in range(32)])
    mid = (bins[:-1] + bins[1:]) / 2
    Rb = np.where(Rb == 0, np.median(Rb[Rb > 0]), Rb)
    Rb = np.convolve(np.r_[Rb[-3:], Rb, Rb[:3]], np.ones(5) / 5, "same")[3:-3]
    sgn = np.where(sn >= 0, 1, -1) * ang
    Rring = np.interp(sgn.ravel(), mid, Rb, period=2 * np.pi).reshape(sgn.shape)
    rh = np.hypot(xl, yl)
    flare_w = S((ang - 1.15) / 0.8)
    fl = 1 - S((Z - 1.585) / 0.055)
    dR = np.clip(Rring - rh, 0, 0.14) * flare_w * fl
    # the face
    wf = S((cs - 0.1) / 0.25)
    dy, P = face_masks(xs, Z)
    # positions: radial offsets (hair, flare) along the outward direction, the face along y
    rad = rh + t + dR
    scale = np.where(rh > 1e-6, rad / np.maximum(rh, 1e-6), 1.0)
    X = CX + xl * scale
    Y = CY + yl * scale + dy * wf
    Zp = Z + 0.012 * hair * np.clip((Z - 1.74) / 0.07, 0, 1)
    # the rings: quads to triangles; the pole closes the top
    nz = len(zs)
    idx = np.arange(nz * NA).reshape(nz, NA)
    a, b = idx[:-1], idx[1:]
    a2, b2 = np.roll(a, -1, axis=1), np.roll(b, -1, axis=1)
    tri = np.concatenate([np.stack([a, a2, b2], -1).reshape(-1, 3), np.stack([a, b2, b], -1).reshape(-1, 3)])
    co = np.stack([X.ravel(), Y.ravel(), Zp.ravel()], 1).astype(np.float32)
    pole = len(co)
    co = np.vstack([co, [[CX, CY + 0.004, 1.8225]]]).astype(np.float32)
    last = idx[-1]
    tri = np.concatenate([tri, np.stack([last, np.roll(last, -1), np.full(NA, pole)], -1)])
    # the colour
    skin = np.array([0.80, 0.60, 0.47], np.float32)
    hair_dark = np.array([0.105, 0.068, 0.050], np.float32)
    hair_lite = np.array([0.30, 0.205, 0.130], np.float32)
    scarf = np.array([0.60, 0.27, 0.18], np.float32)
    hood = np.array([0.36, 0.40, 0.37], np.float32)
    strand = 0.5 + 0.5 * np.sin(57 * T + 9 * np.sin(Z * 61 + T * 4))
    hl_mix = np.clip(0.18 + 0.62 * lock * (0.75 + 0.25 * strand), 0, 1)[..., None]
    hair_c = hair_dark * (1 - hl_mix) + hair_lite * hl_mix
    hair_c = hair_c * (0.62 + 0.38 * S((Z - 1.60) / 0.12))[..., None]                       # darker deep down in the locks
    cheek = (G((ax - 0.050) / 0.022) * G((Z - 1.625) / 0.022))[..., None] * np.array([0.10, -0.02, -0.02], np.float32)
    col = np.broadcast_to(skin, Z.shape + (3,)).copy() + cheek
    wrap = (0.82 + 0.18 * np.sin(26 * T + 6 * np.sin(Z * 70)))[..., None]
    col = np.where((Z < 1.549)[..., None], skin * (1 - S((1.549 - Z) / 0.005))[..., None] + scarf * wrap * S((1.549 - Z) / 0.005)[..., None], col)   # the scarf at the throat
    col = col * (1 - 0.30 * S((1.56 - Z) / 0.05))[..., None] if False else col
    def lerp(m, c, a_=1.0):
        w = np.clip(m, 0, 1)[..., None] * a_
        return col * (1 - w) + np.asarray(c, np.float32) * w
    front = wf * (Z > 1.50) * (Z < 1.83)
    col = lerp(front * np.clip(P["ball"] * 0.0, 0, 1), skin)
    e = ((ax - EX) / 0.0150) ** 2 + ((Z - ZE) / 0.0078) ** 2
    col = lerp(front * np.clip((1 - e) * 6, 0, 1), (0.88, 0.85, 0.78))
    iris = ((ax - EX) / 0.0072) ** 2 + ((Z - ZE) / 0.0072) ** 2
    col = lerp(front * np.clip((1 - iris) * 6, 0, 1), (0.30, 0.18, 0.09))
    col = lerp(front * np.clip((1 - iris * 4.5) * 6, 0, 1), (0.03, 0.02, 0.02))
    col = lerp(front * np.clip(G((Z - (ZE + 0.0085 - 0.004 * ((ax - EX) / 0.014) ** 2)) / 0.0017) * (np.abs(ax - EX) < 0.017), 0, 1), (0.16, 0.09, 0.06), 0.95)
    col = lerp(front * G((Z - (ZE - 0.0085)) / 0.0013) * (np.abs(ax - EX) < 0.014), (0.55, 0.38, 0.30), 0.6)
    col = lerp(front * P["brow"] * 1.2, (0.15, 0.09, 0.06), 0.9)
    col = lerp(front * np.clip(P["low"] * 1.0 + P["upp"] * 0.85, 0, 1), (0.64, 0.34, 0.31), 0.85)
    col = lerp(front * P["mline"] * 1.3, (0.28, 0.11, 0.10))
    col = lerp(front * P["crease"] * 0.6, (0.62, 0.43, 0.34))
    col = lerp(front * np.clip(P["nostril"] * 1.5, 0, 1), (0.25, 0.13, 0.10))
    col = lerp(front * G((ax - 0.030) / 0.016) * G((Z - 1.6295) / 0.010) * 0.25, (0.66, 0.47, 0.37))
    # the hood collar and the hair over it
    hood_w = np.clip(dR / 0.012, 0, 1) * (1 - hair)
    hood_c = hood * (0.78 + 0.22 * (0.5 + 0.5 * np.sin(31 * T + 5 * np.sin(Z * 29))))[..., None]
    fold = G((Z - (hl - 0.006)) / 0.0045) * (ang > 1.2)                                      # a dark fold under the hair's hem
    part = G(xs / 0.0035) * (Z > 1.73) * (cs > 0)
    hair_c = hair_c * (1 - 0.55 * part)[..., None]                                          # the parting
    col = col * (1 - hair[..., None]) + hair_c * hair[..., None]
    col = lerp(hood_w * 0.95 * (ang > 1.1), hood_c, 1.0) if False else col * (1 - (hood_w * (ang > 1.0))[..., None]) + hood_c * (hood_w * (ang > 1.0))[..., None]
    col = col * (1 - 0.45 * fold[..., None])
    col = np.vstack([col.reshape(-1, 3), hair_dark[None]]).astype(np.float32)
    return co, tri.astype(np.int32), np.clip(col, 0, 1), np.r_[hair.ravel(), 1.0].astype(np.float32)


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
    TC.decimate_regions(lo, {"body": 3500, "head": 3300, "ext": 700}, region_of)
    for p in lo.data.polygons:
        p.use_smooth = True
    print("LOW_TRIS", F.tri_count(lo))
    F.uv_smart(lo, 0.004)
    TC.boost_uv(lo, lambda c: c[2] > 1.545 and abs(c[0] - CX) < 0.11, 1.8)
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
    col = colour_high(os.path.join(SCR, "villager-hi.npz"))
    hco, htri, hcol, _ = build_head(co)                                  # the new head, neck to crown, joined to what is left of the Colab collar
    tri = np.concatenate([tri, htri + len(co)]).astype(np.int32)
    co = np.vstack([co, hco]).astype(np.float32)
    col = np.vstack([col, hcol]).astype(np.float32)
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
