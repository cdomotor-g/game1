"""The villager's head, round 4 (25 Dec 2026): a real adult man's head grafted on the Colab body, a new loose wavy head of hair, a plain knotted neckerchief.

Imported by build_villager_colab.py. Everything here is in the villager's own frame (metres, +Z up, the face toward -Y, the head's axis at x = CX).

  * the head is the CC0 Quaternius "Universal Base Characters" head (assets/models/quaternius-universal-people/peasant-man.glb, the mesh `SuperHero_Male`
    and its `Eyes`), welded, moved to this neck and not scaled (it is 0.216 m chin to crown, a normal adult's, 1/8 of 1.82 m with its hair); the high copy is
    subdivided twice and the face worked on it: a slight closed-mouth smile that lifts the cheeks, smile lines, crow's feet, forehead lines, eye bags,
    painted from the sheet's face panel (brows, lips, eyes, weathered warm tan);
  * the hair is a new shell of its own (shoulder length, loose, wavy, dark brown, parted a little off centre, swept back, behind the ears, over the hood at
    the back, a scalloped hem of locks of different lengths), painted with strand direction and darker roots;
  * the neckwear is one clean shell: the rust neckerchief, plain, knotted at the throat, and the cloak's collar flaring out to the cut edge of the Colab hood.
Each part has a high copy (colour on its vertices, for the bake) and a low copy (for the game).
"""
import os

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PEASANT = os.path.join(ROOT, "assets", "models", "quaternius-universal-people", "peasant-man.glb")

CX = 0.012                                   # the head's axis
SHIFT = np.array([CX, -0.045, -0.020], np.float32)     # Quaternius frame -> the villager's (hair top 1.82 m)
CY_H = -0.041                                # the skull's centre (y) in the villager's frame
ZE, EX = 1.6785, 0.0338                      # the eyes' height and their distance from the middle
ZM = 1.6045                                  # the mouth line
ZN = 1.637                                   # the nose tip
ZB = 1.703                                   # the brows
CUT_Z = 1.575
CN = (CX, 0.0)                               # the neck's centre at the cut (for the collar)
HOLE = (CX, -0.088, 0.130)                   # the hole where the Colab chin and neck were cut away (x, y, radius), a little more
TOP = 1.815                                  # the crown of the hair

SKIN = np.array([0.80, 0.60, 0.47], np.float32)
SKIN6 = np.array([0.76, 0.56, 0.43], np.float32)      # round 6: weathered, ruddier and duller (the game tints it by the people's colour)
SCARF = np.array([0.60, 0.27, 0.18], np.float32)
HOOD = np.array([0.36, 0.40, 0.37], np.float32)
HAIR_DARK = np.array([0.125, 0.078, 0.050], np.float32)
HAIR_LITE = np.array([0.52, 0.350, 0.205], np.float32)


def G(a):
    return np.exp(-np.asarray(a, np.float32) ** 2)


def S(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def noise3(p, seed=0):
    """a cheap smooth value noise from a few sines (deterministic), -1..1"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    return (np.sin(x * 83 + 1.3 * seed + np.sin(y * 47 + 2.1)) * np.sin(y * 71 + 0.7 + np.sin(z * 59 + seed)) * 0.6
            + np.sin(z * 97 + x * 31 + seed) * 0.4)


# ------------------------------------------------------------------ the source head
def load_source():
    """Welded head (co, tri) and the two eyeballs, moved to the villager's frame."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=PEASANT)
    out = {}
    for key, name in (("head", "SuperHero_Male"), ("eyes", "Eyes")):
        ob = bpy.data.objects[name]
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001 if key == "head" else 1e-5)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.verts.ensure_lookup_table()
        co = np.array([v.co[:] for v in bm.verts], np.float32) + SHIFT
        tri = np.array([[v.index for v in f.verts] for f in bm.faces], np.int32)
        bm.free()
        out[key] = (co, tri)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return out


def subdivide(co, tri, levels=2):
    """Catmull-Clark through Blender's own modifier; returns (co, tri)."""
    import sys
    TC = sys.modules["build_barrow_troll_colab"]
    ob = TC.mesh_from_arrays("sub", co, tri)
    for p in ob.data.polygons:
        p.use_smooth = True
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    md = ob.modifiers.new("s", "SUBSURF")
    md.levels = levels
    md.render_levels = levels
    md.boundary_smooth = "PRESERVE_CORNERS"
    bpy.ops.object.modifier_apply(modifier=md.name)
    me = ob.data
    me.calc_loop_triangles()
    n = len(me.vertices)
    c = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", c)
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    nrm = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("normal", nrm)
    bpy.data.objects.remove(ob, do_unlink=True)
    return c.reshape(-1, 3), t.reshape(-1, 3), nrm.reshape(-1, 3)


# ------------------------------------------------------------------ the face: carved and painted (one set of numbers)
FACE6 = False                                # round 6 (build_villager_rebuild.py sets it): an older, weathered man's face, see shape6


def shape6(co):
    """Round 6: the nose shorter, broader and soft at the tip; a definite chin and a firm jaw; cheekbones; a heavier brow. Moves vertices only
    (the same function reshapes the low head and the twice-subdivided one, so the bake follows it)."""
    ax = np.abs(co[:, 0] - CX)
    z = co[:, 2]
    sg = np.sign(co[:, 0] - CX)
    front = S((CY_H - co[:, 1]) / 0.03 + 0.5)
    out = co.copy()
    # the nose: its tip brought back and rounded, the wings spread, so it is wider and shorter and not a point
    tip = G((z - 1.634) / 0.011) * G(ax / 0.020) * front
    out[:, 1] += 0.0085 * tip
    bz = G((z - 1.630) / 0.016) * front * S((0.050 - ax) / 0.022)
    out[:, 0] = CX + (co[:, 0] - CX) * (1 + 0.34 * bz)
    out[:, 2] += 0.0025 * G((z - 1.640) / 0.008) * G(ax / 0.016) * front                # the tip a touch lower: blunt, not hooked
    # the chin: forward and a little lower, squared; the jaw wider and firmer
    ch = G((z - 1.583) / 0.016) * G(ax / 0.027) * front
    out[:, 1] -= 0.0125 * ch
    out[:, 2] -= 0.0045 * G((z - 1.560) / 0.009) * G(ax / 0.032) * front
    jw = G((z - 1.585) / 0.015) * S((ax - 0.028) / 0.02) * (1 - S((ax - 0.080) / 0.02)) * front
    out[:, 0] += sg * 0.0040 * jw
    out[:, 1] -= 0.0040 * jw * S((ax - 0.04) / 0.02)
    # cheekbones, and the brow ridge
    out[:, 1] -= 0.0040 * G((ax - 0.056) / 0.014) * G((z - 1.640) / 0.014) * front
    out[:, 1] -= 0.0032 * G((z - 1.708) / 0.009) * (1 - S((ax - 0.062) / 0.02)) * front
    return out


def smile_warp(co):
    """The mouth's corners lifted a few millimetres, the cheeks pushed out: moves vertices (z, and out along y) before the colour is laid."""
    if FACE6:
        co = shape6(co)
    ax = np.abs(co[:, 0] - CX)
    z = co[:, 2]
    front = S((CY_H - co[:, 1]) / 0.03 + 0.5)
    lift = 0.0065 * S((ax - 0.008) / 0.022) * (1 - S((ax - 0.032) / 0.022)) * G((z - ZM) / 0.016) * front
    out = co.copy()
    out[:, 2] += lift
    return out


def face_dn(co):
    """Displacement along the surface normal (outward positive), in metres: the lines and the lifted cheeks."""
    ax = np.abs(co[:, 0] - CX)
    z = co[:, 2]
    front = S((CY_H - co[:, 1]) / 0.03 + 0.5)
    d = np.zeros(len(co), np.float32)
    k6 = 1.0 + 0.9 * FACE6                                                              # round 6: the lines cut deeper
    d += 0.0040 * G((ax - 0.050) / 0.017) * G((z - 1.628) / 0.015)                       # the cheeks, lifted by the smile
    # the smile lines, nose wing to mouth corner, bowed outward
    t = np.clip((1.642 - z) / 0.040, 0, 1)
    xc = 0.025 + 0.020 * np.sin(t * np.pi * 0.62)
    d += -0.0024 * k6 * G((ax - xc) / 0.0032) * (z < 1.644) * (z > 1.600)
    # the crease at the mouth's corner
    d += -0.0014 * G((np.hypot(ax - 0.039, z - (ZM + 0.003)) - 0.008) / 0.0030) * (ax > 0.034)
    # the forehead lines (two, a little arched)
    for zf, a in ((1.724, 0.0010), (1.7365, 0.0009)):
        zz = zf + 0.003 * (1 - np.clip(ax / 0.05, 0, 1) ** 2)
        d += -a * k6 * G((z - zz) / 0.0022) * (ax < 0.052)
    d += -0.0016 * k6 * G((z - (ZB + 0.0045)) / 0.0022) * G(ax / 0.006)                       # the frown's line, a hint
    # crow's feet: three lines from the outer corner of each eye
    for ang in (0.45, 0.0, -0.45):
        for r0 in (0.0,):
            ox, oz = EX + 0.0235, ZE - 0.001
            dx, dz = ax - ox, z - oz
            along = dx * np.cos(ang) + dz * np.sin(ang)
            perp = -dx * np.sin(ang) + dz * np.cos(ang)
            d += -0.0011 * k6 * G(perp / 0.0016) * ((along > 0.002) & (along < 0.020))
    # eye bags: a soft ridge under each eye
    d += -0.0014 * k6 * G((z - (ZE - 0.0165 - 0.003 * np.clip((ax - EX) / 0.02, -1, 1))) / 0.0030) * G((ax - EX) / 0.022)
    d += -0.0016 * G((z - (1.5905)) / 0.0035) * G(ax / 0.014)                              # the line above the chin
    if FACE6:                                                                           # a third forehead line, the mouth's bracket, the cheek's hollow under the bone
        d += -0.0008 * G((z - (1.748 + 0.002 * (1 - np.clip(ax / 0.05, 0, 1) ** 2))) / 0.0022) * (ax < 0.050)
        d += -0.0020 * G((ax - 0.052) / 0.010) * G((z - 1.606) / 0.011)
    return d * front


def paint_skin(co):
    """The head's colour: weathered warm tan, from the sheet's face panel."""
    ax = np.abs(co[:, 0] - CX)
    z = co[:, 2]
    front = S((CY_H - co[:, 1]) / 0.03 + 0.5) * (z > 1.55)
    n = noise3(co * 1.0, 3)
    col = np.broadcast_to(SKIN6 if FACE6 else SKIN, (len(co), 3)).copy()
    col *= (1 + (0.07 if FACE6 else 0.035) * n)[:, None]
    if FACE6:                                                                           # sun and wind: blotchy ruddy patches, warmer cheeks, nose and ears
        col += (0.5 + 0.5 * noise3(co * 3.0, 11))[:, None] * np.array([0.03, -0.008, -0.014], np.float32)
        col += (G((ax - 0.046) / 0.020) * G((z - 1.622) / 0.020) * front)[:, None] * np.array([0.045, -0.018, -0.022], np.float32)
        col += (G(ax / 0.020) * G((z - 1.634) / 0.016) * front)[:, None] * np.array([0.04, -0.015, -0.02], np.float32)
        col += (S((ax - 0.070) / 0.010) * (z > 1.60) * (z < 1.70))[:, None] * np.array([0.04, -0.015, -0.018], np.float32)
    col += (G((ax - 0.050) / 0.022) * G((z - 1.625) / 0.022))[:, None] * np.array([0.09, -0.02, -0.025], np.float32) * (0.30 if FACE6 else 1.0)       # the cheeks' flush
    col += (G(ax / 0.016) * G((z - 1.636) / 0.014) * front)[:, None] * np.array([0.05, -0.015, -0.015], np.float32)        # the nose
    col *= (1 - 0.10 * G((z - 1.568) / 0.012))[:, None]                                                                    # the underside of the jaw

    def lerp(m, c, a=1.0):
        w = (np.clip(m, 0, 1) * a)[:, None]
        return col * (1 - w) + np.asarray(c, np.float32) * w

    # the ears
    col = lerp(S((ax - 0.072) / 0.010) * (z > 1.55) * (z < 1.70), (0.74, 0.50, 0.40), 0.55)
    # the forehead lines, smile lines and crow's feet were carved; their shadow is painted
    col = col * (1 - (0.24 if FACE6 else 0.10) * np.clip(-face_dn(co) / 0.002, 0, 1))[:, None]
    # the brows: thick, dark brown, arched, the outer end thinner (the sheet), with some hairs in them
    zb = ZB + 0.0045 * np.clip(1 - np.abs(ax - 0.040) / 0.030, 0, 1) - 0.0030 * np.clip((ax - 0.052) / 0.012, 0, 1)
    brow = G((z - zb) / (0.0042 - 0.0018 * np.clip((ax - 0.040) / 0.025, 0, 1))) * ((ax > 0.012) & (ax < 0.066)) * front
    brow *= 0.85 + 0.15 * noise3(co * 2.0, 5)
    col = lerp(brow * 1.2, (0.15, 0.09, 0.06), 0.92)
    # the upper lid's line and the lashes, the lower lid's edge
    e = np.hypot((ax - EX) / 0.0190, (z - ZE) / 0.0125)
    col = lerp(front * G((e - 1.0) / 0.075) * (z > ZE - 0.004), (0.20, 0.12, 0.09), 0.80)
    col = lerp(front * G((e - 1.02) / 0.06) * (z <= ZE - 0.004), (0.55, 0.38, 0.31), 0.45)
    # the mouth: lips, the closed line, the corners turned up
    zm = ZM + 0.0065 * S((ax - 0.008) / 0.022) * (1 - S((ax - 0.032) / 0.022))
    lip = np.clip(1 - np.abs(z - zm - 0.0005) / 0.0105, 0, 1) ** 0.9 * np.clip(1 - ax / 0.028, 0, 1) ** 0.6 * front
    col = lerp(lip * 1.1, (0.68, 0.42, 0.36), 0.62)
    col = lerp(front * G((z - zm) / 0.0014) * np.clip(1 - ax / 0.034, 0, 1) ** 0.3, (0.25, 0.10, 0.09), 0.95)
    col = lerp(front * G((np.hypot(ax - 0.039, z - (ZM + 0.003)) - 0.008) / 0.0022) * (ax > 0.034) * 0.22, (0.60, 0.42, 0.33))
    # the nostrils
    col = lerp(front * G((ax - 0.0105) / 0.0042) * G((z - 1.6375 + 0.0005) / 0.0030) * 0.9, (0.27, 0.14, 0.11))
    # a hint of beard shadow, none of a beard
    col = lerp(front * S((ax - 0.0) / 0.01) * S((1.598 - z) / 0.01) * (z > 1.555) * 0.10, (0.45, 0.33, 0.27))
    if FACE6:                                                                           # stubble: a grey-brown shadow on the jaw and upper lip, speckled
        jaw = front * S((1.600 - z) / 0.012) * S((z - 1.552) / 0.010) * S((0.078 - ax) / 0.012)
        lip6 = front * G((z - 1.6165) / 0.0060) * S((0.030 - ax) / 0.008) * S((ax - 0.0) / 0.004 + 0.4) * 0.9
        speck = np.clip(noise3(co * 85.0, 17) * 0.9 + 0.55, 0, 1) ** 1.5
        col = lerp((jaw + lip6) * (0.07 + 0.30 * speck), (0.36, 0.27, 0.22), 0.85)
    # the neck: lit, then in the scarf's shadow
    col *= (1 - 0.35 * S((1.55 - z) / 0.02))[:, None]
    return np.clip(col, 0, 1).astype(np.float32)


def skin_hi(base):
    co, tri = base
    sub_co, sub_tri, nrm = subdivide(co, tri, 3 if FACE6 else 2)                          # round 6: a third level, so the 2 mm lines are not sampled into dashes
    sub_co = smile_warp(sub_co)
    sub_co = (sub_co + nrm * face_dn(sub_co)[:, None]).astype(np.float32)
    col = paint_skin(sub_co)
    return sub_co, sub_tri, col


def eyes_hi(base):
    co, tri = base
    sub_co, sub_tri, _ = subdivide(co, tri, 2)
    col = np.zeros((len(sub_co), 3), np.float32)
    for sgn in (-1, 1):
        sel = (sub_co[:, 0] - CX) * sgn > 0
        c = sub_co[sel].mean(0)
        d = sub_co[sel] - c
        rr = np.linalg.norm(d, axis=1, keepdims=True)
        d = d / np.maximum(rr, 1e-6)
        ca = np.clip(-d[:, 1], -1, 1)                    # cos of the angle off the gaze (toward -y)
        al = np.arccos(ca)
        th = np.arctan2(d[:, 2], d[:, 0])
        sclera = np.array([0.91, 0.87, 0.79], np.float32)
        c_ = np.broadcast_to(sclera, d.shape).copy()
        c_ *= (1 - 0.22 * S((d[:, 2] - 0.0) / 0.9) * 1.0)[:, None]                     # the lid's shadow from above
        c_ += (S((al - 0.55) / 0.5) * 0.0)[:, None]
        iris = np.array([0.34, 0.21, 0.10], np.float32)
        rad = 0.55 + 0.45 * (0.5 + 0.5 * np.sin(th * 23 + 2 * np.sin(th * 5)))
        irisc = iris * (0.65 + 0.55 * rad)[:, None] + np.array([0.10, 0.06, 0.02], np.float32) * (S((al - 0.18) / 0.25) * (1 - S((al - 0.32) / 0.10)))[:, None]
        w = S((0.43 - al) / 0.03)
        c_ = c_ * (1 - w[:, None]) + irisc * w[:, None]
        limb = G((al - 0.43) / 0.035)
        c_ = c_ * (1 - 0.7 * limb[:, None]) + np.array([0.08, 0.05, 0.03], np.float32) * 0.7 * limb[:, None]
        pup = S((0.17 - al) / 0.02)
        c_ = c_ * (1 - pup[:, None]) + np.array([0.02, 0.015, 0.012], np.float32) * pup[:, None]
        col[sel] = c_
    return sub_co, sub_tri, np.clip(col, 0, 1).astype(np.float32)


# ------------------------------------------------------------------ rings: the shells (neckwear and hair)
def grid_tris(nz, na):
    idx = np.arange(nz * na).reshape(nz, na)
    a, b = idx[:-1], idx[1:]
    a2, b2 = np.roll(a, -1, axis=1), np.roll(b, -1, axis=1)
    return np.concatenate([np.stack([a, a2, b2], -1).reshape(-1, 3), np.stack([a, b2, b], -1).reshape(-1, 3)])


def neck_ellipse(z):
    """The neck's centre (y) and radii at height z, from the grafted head's own neck."""
    z = np.asarray(z, np.float32)
    cy = np.interp(z, [1.515, 1.560], [0.005, -0.017])
    rx = np.interp(z, [1.515, 1.560], [0.064, 0.065])
    ry = np.interp(z, [1.515, 1.560], [0.072, 0.062])
    return cy, rx, ry


def collar_radii(co_rest):
    """The cut edge of the Colab hood: its radius from the neck's centre, per angle (32 bins, smoothed, gaps filled)."""
    zr = co_rest[(co_rest[:, 2] > CUT_Z - 0.030) & (co_rest[:, 2] < CUT_Z + 0.001)]
    ang = np.arctan2(zr[:, 0] - CN[0], -(zr[:, 1] - CN[1]))
    rr = np.hypot(zr[:, 0] - CN[0], zr[:, 1] - CN[1])
    bins = np.linspace(-np.pi, np.pi, 33)
    Rb = np.array([rr[(ang >= bins[i]) & (ang < bins[i + 1])].max() if ((ang >= bins[i]) & (ang < bins[i + 1])).any() else 0.0 for i in range(32)])
    mid = (bins[:-1] + bins[1:]) / 2
    Rb = np.where(Rb == 0, np.median(Rb[Rb > 0]), Rb)
    Rb = np.convolve(np.r_[Rb[-3:], Rb, Rb[:3]], np.ones(5) / 5, "same")[3:-3]
    return mid, Rb


def neckwear(co_rest, na, dz, with_colour=True):
    """The rust neckerchief (plain, knotted at the throat) and the cloak's collar, as one shell of rings, z 1.46 .. 1.62."""
    mid, Rb = collar_radii(co_rest)
    zs = np.arange(1.46, 1.6201, dz)
    th = np.arange(na) * 2 * np.pi / na
    Z, T = np.meshgrid(zs, th, indexing="ij")
    sn, cs = np.sin(T), np.cos(T)
    cy, rx, ry = neck_ellipse(Z)
    rn = rx * ry / np.sqrt((ry * sn) ** 2 + (rx * cs) ** 2)                                           # the neck's radius along the direction
    f = 1 + 0.20 * S((Z - 1.46) / 0.025) * (1 - S((Z - 1.535) / 0.040)) - 0.03 * S((Z - 1.55) / 0.03)  # the scarf: thick, rolled in at its top to meet the neck
    ang = np.abs(np.arctan2(sn, cs))
    sg = np.where(sn >= 0, 1, -1) * ang
    Rring = np.interp(sg.ravel(), mid, Rb, period=2 * np.pi).reshape(sg.shape)
    flare_w = S((ang - 1.10) / 0.80)
    fl = 1 - S((Z - 1.578) / 0.014)
    dR = np.clip(Rring - rn * f, 0, 0.14) * flare_w * fl
    # in front and at the sides the Colab chin and neck were cut away in a round hole (HOLE): the neckerchief hangs from the chin over it, a plain funnel
    px, py = CN[0], CN[1] + cy
    wx, wy = px - HOLE[0], py - HOLE[1]
    dxx, dyy = sn, -cs
    b = wx * dxx + wy * dyy
    tt = -b + np.sqrt(np.maximum(b * b - (wx * wx + wy * wy - HOLE[2] ** 2), 0))
    rhole = tt * S((1.538 - Z) / 0.016) * (0.52 + 0.48 * S((Z - 1.46) / 0.062))      # a cone below the rim: the ends of the neckerchief hang down the chest
    base_r = np.maximum(rn * f + dR, rhole)
    knot = 0.021 * G(T / 0.30) * G((Z - 1.530) / 0.014) + 0.006 * G(T / 0.55) * G((Z - 1.515) / 0.025)     # the knot at the throat
    rad = base_r + knot
    excess = np.clip((base_r - (rn * f + dR)) / 0.010, 0, 1)                                        # the part of the funnel beyond the scarf's own band
    X = CN[0] + sn * rad
    Y = CN[1] + cy + (-cs) * rad
    co = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(np.float32)
    tri = grid_tris(len(zs), na)
    if not with_colour:
        return co, tri.astype(np.int32), None
    nse = noise3(np.stack([sn * rad * 9, Z * 9, cs * rad * 9], -1), 7)
    col = np.broadcast_to(SCARF, Z.shape + (3,)).copy() * (1 + 0.045 * nse)[..., None]
    # a few soft folds in the knot, and the rolled hem a little darker
    fold = G(((T * 1.0) - 0.9 * (Z - 1.53) * 14) / 0.11) * G((Z - 1.530) / 0.020) * G(T / 0.4)
    fold += G(((-T) - 0.9 * (Z - 1.53) * 14) / 0.11) * G((Z - 1.530) / 0.020) * G(T / 0.4)
    col = col * (1 - 0.22 * fold)[..., None]
    col = col * (1 - 0.22 * G((Z - 1.556) / 0.006))[..., None]
    col = col * (1 - 0.18 * G((Z - 1.470) / 0.010))[..., None]
    shirt = np.array([0.78, 0.70, 0.55], np.float32) * (1 + 0.04 * nse)[..., None]
    tails = 0 * Z
    sw = S((1.526 - Z) / 0.005) * S((1.6 - ang) / 0.4) * S((ang - 0.7) / 0.4)                                    # below the neckerchief, in front: the shirt
    col = col * (1 - sw[..., None]) + shirt * sw[..., None]
    col = col * (1 - tails[..., None]) + SCARF * (0.88 + 0.12 * nse)[..., None] * tails[..., None]
    hood_w = np.clip(dR / 0.012, 0, 1) * (ang > 1.0)
    hood_c = HOOD * (0.80 + 0.20 * (0.5 + 0.5 * np.sin(31 * T + 5 * np.sin(Z * 29))))[..., None]
    col = col * (1 - hood_w[..., None]) + hood_c * hood_w[..., None]
    skin_w = S((Z - 1.560) / 0.012) * (1 - hood_w)
    col = col * (1 - skin_w[..., None]) + (SKIN * 0.78) * skin_w[..., None]
    return co, tri.astype(np.int32), np.clip(col.reshape(-1, 3), 0, 1).astype(np.float32)


# ------------------------------------------------------------------ the hair
def envelope(parts, na=64, zlo=1.40, zhi=1.84, dz=0.010):
    """The outer radius about the skull's axis (x CX, y CY_H) by angle (0 = the face, signed by x) and height, over the given point sets: smoothed."""
    pts = np.vstack(parts)
    ang = np.arctan2(pts[:, 0] - CX, -(pts[:, 1] - CY_H))
    rr = np.hypot(pts[:, 0] - CX, pts[:, 1] - CY_H)
    zb = np.arange(zlo, zhi + dz, dz)
    ab = np.linspace(-np.pi, np.pi, na + 1)
    E = np.zeros((len(zb), na), np.float32)
    zi = np.clip(((pts[:, 2] - zlo) / dz).round().astype(int), 0, len(zb) - 1)
    ai = np.clip(np.searchsorted(ab, ang) - 1, 0, na - 1)
    np.maximum.at(E, (zi, ai), rr.astype(np.float32))
    for i in range(len(zb)):                                                    # fill an empty cell from the nearest height that has one
        if (E[i] == 0).all():
            j = i - 1
            while j >= 0 and (E[j] == 0).all():
                j -= 1
            E[i] = E[j] if j >= 0 else 0.09
    for _ in range(2):                                                          # a max over a window, then smoothed, so it is a clean sleeve
        P = np.pad(E, ((1, 1), (0, 0)), mode="edge")
        E = np.maximum(E, np.maximum(P[:-2], P[2:]) * 0.985)
    k = np.ones(5) / 5
    E = np.stack([np.convolve(np.r_[E[i, -3:], E[i], E[i, :3]], k, "same")[3:-3] for i in range(len(zb))])
    E = np.stack([np.convolve(np.pad(E[:, j], 2, mode="edge"), np.ones(5) / 5, "valid") for j in range(na)], 1)
    mid = (ab[:-1] + ab[1:]) / 2
    return zb, mid, E


def env_at(env, th, z):
    zb, mid, E = env
    zi = np.clip((np.asarray(z) - zb[0]) / (zb[1] - zb[0]), 0, len(zb) - 1.001)
    z0 = zi.astype(int)
    fz = zi - z0
    ai = (np.asarray(th) - mid[0]) / (mid[1] - mid[0])
    a0 = np.floor(ai).astype(int)
    fa = ai - a0
    n = E.shape[1]
    a0m, a1m = a0 % n, (a0 + 1) % n
    r00, r01 = E[z0, a0m], E[z0, a1m]
    r10, r11 = E[z0 + 1, a0m], E[z0 + 1, a1m]
    return (r00 * (1 - fa) + r01 * fa) * (1 - fz) + (r10 * (1 - fa) + r11 * fa) * fz


NLOCK = 9                                    # big locks round the head


def lock_ridge(T, Z):
    """0..1 across each big lock: the locks run down the head in S-curves (the phase swings with the height)."""
    return 0.5 + 0.5 * np.sin(NLOCK * T + 2.4 * np.sin(Z * 15.0 + 1.3 * T) + 0.8 * np.sin(Z * 37 + 3 * T))


def hair(env, na, ns, hi=False):
    """The hair shell: columns by angle (0 the face), rows from the lower edge (the hairline in front, behind the ear, the hem) to the crown."""
    u = (np.arange(na) + 0.5) * 2.0 / na - 1.0                                   # -1 .. 1; the face at 0, the nape at the ends (so the seam is at the nape)
    th = np.pi * np.sign(u) * np.abs(u) ** 1.30                                  # denser in front, where the hairline and the temples are
    T = th[None, :] * np.ones((ns + 1, 1))
    sn, cs = np.sin(T), np.cos(T)
    ang = np.abs(np.arctan2(sn, cs))
    # the lower edge by angle: the hairline in front (a little receded at the temples), above the ear, then the hem of the locks behind it
    hl_front = 1.757 - 0.008 * (np.minimum(ang, 1.0) / 1.0) ** 2 + 0.003 * np.sin(11 * T + 1.0) + 0.003 * np.sin(5 * T) * np.sign(sn)
    hl_temple = hl_front * (1 - S((ang - 1.0) / 0.45)) + 1.714 * S((ang - 1.0) / 0.45)
    ridge_h = lock_ridge(T, 1.52)
    tipl = 0.55 + 0.45 * np.sin(2.3 * T + 0.6) * np.cos(4.1 * T + 1.0)
    hem = 1.605 - (0.010 + 0.095 * tipl) * (0.15 + 0.85 * ridge_h ** 0.8)
    edge = np.where(ang < 1.95, hl_temple, 1.714 * (1 - S((ang - 1.95) / 0.32)) + hem * S((ang - 1.95) / 0.32))[0]
    s = np.linspace(0, 1, ns + 1)[:, None]
    Z = edge[None, :] + (TOP - edge[None, :]) * s
    ridge = lock_ridge(T, Z)
    base = env_at(env, T, np.minimum(Z, 1.80))
    base = np.where((Z < 1.62) & (ang > 1.6), np.minimum(base, 0.150), base)                      # the hair hangs no wider than the hood's pile
    side = S((ang - 0.9) / 0.5)
    fall = np.clip((1.66 - Z) / 0.15, 0, 1) * S((ang - 1.8) / 0.5)
    crown = S((Z - 1.74) / 0.04) * S((1.80 - Z) / 0.04)
    thick = 0.012 + 0.010 * side + 0.008 * crown + 0.016 * fall + 0.020 * ridge * (0.45 + 0.55 * np.maximum(side, crown + fall))
    thick = thick * (1 - 0.45 * S((ang - 1.0) / 0.3) * (1 - S((ang - 2.3) / 0.4)) * S((1.74 - Z) / 0.04))
    rad = base + thick
    dome = np.clip((TOP - Z) / (TOP - 1.78), 0, 1)
    rad = np.where(Z > 1.78, rad * np.sqrt(dome), rad)
    # waves: the hair swings from side to side as it falls
    sway = (0.055 * np.sin(Z * 21 + 2.0 * T) + 0.03 * np.sin(Z * 47 + 5 * T)) * S((1.735 - Z) / 0.10) * S((ang - 1.0) / 0.6)
    Tw = T + sway
    X = CX + np.sin(Tw) * rad
    Y = CY_H - np.cos(Tw) * rad
    co = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(np.float32)
    idx = np.arange((ns + 1) * na).reshape(ns + 1, na)
    a, b = idx[:-1], idx[1:]
    a2, b2 = np.roll(a, -1, axis=1), np.roll(b, -1, axis=1)
    tri = np.concatenate([np.stack([a, a2, b2], -1).reshape(-1, 3), np.stack([a, b2, b], -1).reshape(-1, 3)])
    if not hi:
        return co, tri.astype(np.int32), None
    # colour: strands that follow the fall, each lock lighter on its crest and darker in the gaps, darker roots, a parting a little off centre
    xs = X - CX
    strand = 0.5 + 0.5 * np.sin(95 * Tw + 9 * np.sin(Z * 23 + 4 * Tw) + 30 * np.sin(Z * 7))
    strand2 = 0.5 + 0.5 * np.sin(190 * Tw + 18 * np.sin(Z * 41))
    mix = np.clip(0.06 + 0.78 * ridge * (0.35 + 0.45 * strand + 0.20 * strand2), 0, 1)
    sheen = 0.5 + 0.5 * np.sin(Z * 55 + 6 * Tw)
    mix = np.clip(mix + 0.10 * sheen * ridge, 0, 1)
    col = HAIR_DARK * (1 - mix[..., None]) + HAIR_LITE * mix[..., None]
    col = col * (0.72 + 0.36 * S((1.76 - Z) / 0.22))[..., None]                     # darker at the roots (the crown), lighter toward the ends
    part = G((xs + 0.011) / 0.0017) * (Z > 1.72) * (np.cos(Tw) > 0.15)
    col = col * (1 - 0.70 * part)[..., None] + np.array([0.46, 0.31, 0.23], np.float32) * (0.70 * part)[..., None]
    col = col * (1 - 0.40 * G((Z - (edge[None, :] + 0.004)) / 0.004) * (ang < 1.9))[..., None]    # a darker line where the hair meets the skin
    deep = S((1.62 - Z) / 0.10) * (ang > 1.8)
    col = col * (1 - 0.18 * deep)[..., None]
    gap = (1 - ridge) ** 3
    col = col * (1 - 0.35 * gap * np.clip((1.74 - Z) / 0.05, 0, 1))[..., None]      # the gaps between locks
    return co, tri.astype(np.int32), np.clip(col.reshape(-1, 3), 0, 1).astype(np.float32)


def ear_cut(co, tri, col):
    return co, tri, col


# ------------------------------------------------------------------ the lot
def prepare(co_rest):
    """Everything numpy-side: the high parts (with colour) and the low shells. The low skin and eyes are the welded source meshes, decimated by make_low."""
    src = load_source()
    skin_c, skin_t, skin_col = skin_hi(src["head"])
    eyes_c, eyes_t, eyes_col = eyes_hi(src["eyes"])
    nw_hi = neckwear(co_rest, 256, 0.0025)
    nw_lo = neckwear(co_rest, 36, 0.016, with_colour=False)
    body_band = co_rest[(co_rest[:, 2] > 1.40) & (co_rest[:, 2] < CUT_Z)]
    body_band = body_band[np.hypot(body_band[:, 0] - CX, body_band[:, 1] - CY_H) < 0.17]
    env = envelope([skin_c, nw_hi[0], body_band])
    hair_hi = hair(env, 360, 130, hi=True)
    hair_lo = hair(env, 52, 14, hi=False)
    return {
        "skin_hi": (skin_c, skin_t, skin_col), "skin_base": src["head"],
        "eyes_hi": (eyes_c, eyes_t, eyes_col), "eyes_base": src["eyes"],
        "neck_hi": nw_hi, "neck_lo": nw_lo[:2], "hair_hi": hair_hi, "hair_lo": hair_lo[:2],
    }
