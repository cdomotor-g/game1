"""The bare parts of a man on the ranger-man's bones: shins and feet, and the chest that shows in an open shirt. The pack has none of them.

Each is built from plain closed shapes, melted into one skin by a voxel remesh and smoothed (legs), or laid as one grid under the shirt (chest). The skin's picture is painted by
position: every texel is worked out from the point of the body it lands on, so no seam shows and any layout of the UVs will do.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import athena_goddess_body as B
import villager_face as VF
from villager_face import G, S, noise

LX = 0.091                                                                       # the leg bones' x
TOP = 0.560                                                                      # the shin goes up inside the trousers to here


def centre(z):
    return LX + 0.004 * math.exp(-((z - 0.33) / 0.12) ** 2), float(np.interp(z, [0.0, 0.086, 0.16, 0.26, 0.36, 0.45, 0.542, 0.60], [0.090, 0.086, 0.080, 0.070, 0.060, 0.047, 0.036, 0.036]))


LEG = [  # height, half width, front, back
    (0.030, 0.030, 0.030, 0.046), (0.060, 0.036, 0.038, 0.049), (0.088, 0.0385, 0.041, 0.047), (0.112, 0.0350, 0.038, 0.042), (0.145, 0.0335, 0.037, 0.041), (0.190, 0.0375, 0.040, 0.046), (0.240, 0.0465, 0.045, 0.056),
    (0.290, 0.0545, 0.049, 0.066), (0.340, 0.0585, 0.051, 0.070), (0.385, 0.0575, 0.051, 0.066), (0.430, 0.0540, 0.051, 0.058), (0.470, 0.0520, 0.054, 0.052), (0.510, 0.0540, 0.060, 0.050), (0.560, 0.0580, 0.062, 0.056)]
FOOT = [  # y, half width inner, outer, top, bottom, x shift
    (0.148, 0.012, 0.012, 0.040, 0.014, 0.0), (0.142, 0.026, 0.026, 0.058, 0.004, 0.0), (0.126, 0.034, 0.034, 0.080, 0.000, 0.0), (0.100, 0.0365, 0.0365, 0.098, 0.000, 0.0), (0.070, 0.036, 0.037, 0.104, 0.001, 0.0), (0.040, 0.035, 0.038, 0.098, 0.003, 0.002),
    (0.010, 0.036, 0.041, 0.083, 0.004, 0.003), (-0.022, 0.039, 0.046, 0.066, 0.002, 0.004), (-0.054, 0.045, 0.052, 0.052, 0.000, 0.005), (-0.080, 0.048, 0.053, 0.042, 0.000, 0.005), (-0.098, 0.046, 0.049, 0.034, 0.001, 0.005), (-0.108, 0.042, 0.044, 0.025, 0.004, 0.005)]
TOES = [(-0.030, 0.0150, -0.153, -0.094), (-0.0045, 0.0108, -0.155, -0.098), (0.0150, 0.0102, -0.147, -0.096), (0.0330, 0.0098, -0.136, -0.090), (0.0490, 0.0096, -0.121, -0.080)]


def leg_solid():
    parts = []
    A = np.linspace(0, 2 * math.pi, 20, endpoint=False)
    c, s = np.cos(A), np.sin(A)
    rr = []
    for z, hw, fr, bk in LEG:
        cx, cy = centre(z)
        x, y = hw * s, -np.where(c > 0, fr, bk) * c
        y = y - 0.004 * math.exp(-((z - 0.27) / 0.12) ** 2) * np.maximum(0, c) ** 8         # the shin's edge
        x = x + 0.004 * math.exp(-((z - 0.345) / 0.07) ** 2) * np.sign(s) * (c < 0) * np.abs(s) * np.where(s > 0, 1.0, 1.7)
        rr.append(np.stack([cx + x, cy + y, np.full_like(x, z)], 1))
    parts.append(B.new_mesh("leg", *B.ring_loft(np.stack(rr))))
    rr = []
    for y, wi, wo, top, bot, dx in FOOT:
        h, m = (top - bot) / 2, (top + bot) / 2
        px = np.sign(s) * np.abs(s) ** 0.88 * np.where(s > 0, wo, wi) - 0.007 * np.maximum(c, 0) * (y < 0.05)
        pz = np.where(c > 0, np.abs(c) ** 1.12, -np.abs(c) ** 0.70)
        rr.append(np.stack([LX + dx + px, np.full_like(px, y), np.maximum(m + h * pz, 0.0005)], 1))
    parts.append(B.new_mesh("foot", *B.ring_loft(np.stack(rr))))
    T = np.linspace(0, 2 * math.pi, 10, endpoint=False)
    for dx, r, tip, root in TOES:
        L = root - tip
        rr = []
        for t, k, dz in ((0.0, 1.0, 0.008), (0.30, 0.94, 0.0065), (0.55, 0.96, 0.0035), (0.80, 1.0, 0.0008), (0.94, 0.78, 0.0), (1.0, 0.40, 0.0)):
            rr.append(np.stack([LX + 0.004 + dx * (1 + 0.05 * t) + r * k * np.sin(T), np.full_like(T, root - L * t), np.maximum(0.0005, r + dz + r * k * np.cos(T))], 1))
        parts.append(B.new_mesh("toe", *B.ring_loft(np.stack(rr))))
    for (cx, cy, cz), (a, b, c_) in (((-0.036, 0.074, 0.088), (0.010, 0.016, 0.017)), ((0.0335, 0.088, 0.078), (0.010, 0.016, 0.017)), ((0.0, 0.128, 0.120), (0.013, 0.012, 0.050))):       # ankle bones, the heel's cord
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, location=(0, 0, 0))
        e = bpy.context.view_layer.objects.active
        e.data.transform(__import__("mathutils").Matrix.LocRotScale(Vector((LX + cx, cy, cz)), None, Vector((a, b, c_))))
        parts.append(e)
    for o in parts:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(o.data)
        bm.free()
    o = B.join(parts, "leg_l")
    B.apply(o, "REMESH", mode="VOXEL", voxel_size=0.0030)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for _ in range(5):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if v.co.y > -0.085], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    for _ in range(2):
        bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > TOP - 0.004], context="FACES")
    for v in bm.verts:
        v.co += v.normal * 0.0008
        v.co.z = max(v.co.z, 0.0)
    bm.to_mesh(o.data)
    bm.free()
    return o


def leg_w(p, s):
    z, y = p.z, p.y
    b = min(1.0, max(0.0, (-0.040 - y) / 0.034)) * min(1.0, max(0.0, (0.10 - z) / 0.03))
    k = min(1.0, max(0.0, (z - 0.475) / 0.125))
    k = k * k * (3 - 2 * k)
    a = min(1.0, max(0.0, (0.135 - z) / 0.075))
    a = a * a * (3 - 2 * a)
    return {"thigh_" + s: k, "calf_" + s: (1 - k) * (1 - a), "foot_" + s: (1 - k) * a * (1 - b), "ball_" + s: (1 - k) * a * b}


def legs(arm, C, decimate, target=950):
    o = leg_solid()
    decimate(o, target)
    out = [o]
    r = o.copy()
    r.data = o.data.copy()
    bpy.context.scene.collection.objects.link(r)
    for v in r.data.vertices:
        v.co.x *= -1
    r.data.flip_normals()
    out.append(r)
    for q, s in zip(out, "lr"):
        C.set_weights(q, lambda i, p: leg_w(p, s))
    return B.join(out, "Corin_Shins")


# ------------------------------------------------------------------ the chest, neck and throat, seen in the open shirt
def chest(shirt_r, neck_pts):
    """A grid from below the breastbone up over the collarbones into the neck. shirt_r(z, angle): how far out the shirt lies there; the skin keeps 9 mm inside it."""
    zs = [1.150, 1.185, 1.22, 1.25, 1.28, 1.305, 1.33, 1.355, 1.38, 1.405, 1.428, 1.445]
    TH = np.radians(np.concatenate([[-172, -150, -128, -108], np.linspace(-90, 90, 27), [108, 128, 150, 172]]))
    cen = np.array([0.0, 0.035])
    rows = []
    for z in zs:
        row = []
        for a in TH:
            r = shirt_r(min(z, 1.41), a) - 0.010
            x, y = cen[0] + r * math.sin(a), cen[1] - r * math.cos(a)
            ax = abs(x)
            pec = (abs(a) < 1.6) * 0.010 * math.exp(-((ax - 0.070) / 0.040) ** 2) * math.exp(-((z - 1.335) / 0.040) ** 2) * (1.0 if z > 1.30 else 0.8)
            mid = -0.008 * math.exp(-(ax / 0.013) ** 2) * float(S((z - 1.24) / 0.05)) * float(S((1.44 - z) / 0.03))
            fold = -0.006 * math.exp(-((z - 1.288) / 0.010) ** 2) * math.exp(-((ax - 0.065) / 0.035) ** 2)
            r += pec + mid + fold - 0.006
            row.append(Vector((cen[0] + r * math.sin(a), cen[1] - r * math.cos(a), z)))
        rows.append(row)
    # the neck: the bottom rim of the head's own mesh, by angle about its middle
    nc = np.array([0.0, 0.028])

    k = np.argsort(np.arctan2(neck_pts[:, 0], -(neck_pts[:, 1] - nc[1])))
    q = neck_pts[k]
    qa = np.arctan2(q[:, 0], -(q[:, 1] - nc[1]))
    qr = np.hypot(q[:, 0], q[:, 1] - nc[1])
    rn, zn = np.interp(TH, qa, qr, period=2 * math.pi), np.interp(TH, qa, q[:, 2], period=2 * math.pi)
    last = rows[-1]
    # up to the rim, and then a lip inside it, so no seam shows: (share of the way in, share of the way up, how far inside the rim)
    for t, h, ins in ((0.34, 0.19, 0), (0.62, 0.38, 0), (0.84, 0.60, 0), (0.96, 0.82, 0.0002), (1.0, 0.985, 0.0006), (1.0, 1.16, 0.0060)):
        row = []
        for a, l, r, zr in zip(TH, last, rn, zn):
            e = Vector((nc[0] + (r - ins) * math.sin(a), nc[1] - (r - ins) * math.cos(a), 0))
            x, y = l.x * (1 - t) + e.x * t, l.y * (1 - t) + e.y * t
            z = 1.445 + (zr - 1.445) * h
            ax = abs(x)
            if t < 0.9:
                y -= 0.007 * math.exp(-((z - 1.462 - 0.10 * ax) / 0.009) ** 2) * float(S((ax - 0.014) / 0.012)) * (abs(a) < 1.6)          # the collarbones
                y += 0.010 * math.exp(-(ax / 0.014) ** 2) * math.exp(-((z - 1.478) / 0.014) ** 2) * (abs(a) < 1.6)                         # the notch between them
            row.append(Vector((x, y, z)))
        rows.append(row)
    P = [[rows[j][i] for j in range(len(rows))] for i in range(len(TH))]
    V = [p for col in P for p in col]
    n = len(rows)
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(TH) - 1) for j in range(n - 1)]
    o = B.new_mesh("Corin_Chest", V, F)
    if sum(p.normal.y for p in o.data.polygons) > 0:
        o.data.flip_normals()
    return o


# ------------------------------------------------------------------ the skin's own picture
def unwrap(objs, size, margin=0.012):
    """one layout for all of them"""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")


def paint_skin(objs, base, size=512):
    """base: the face's plain skin colour. Hair on the shins and chest, nails, knuckles, sun on the collarbones, dust on the feet."""
    img = np.zeros((size, size, 3))
    hit = np.zeros((size, size), bool)
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        loops = np.array([t.loops[:] for t in me.loop_triangles])
        lv = np.array([l.vertex_index for l in me.loops])
        co = np.array([v.co[:] for v in me.vertices])
        nr = np.array([v.normal[:] for v in me.vertices])
        uv = np.array([d.uv[:] for d in me.uv_layers.active.data])
        t, h = VF.raster(uv[loops], np.concatenate([co[lv[loops]], nr[lv[loops]]], 2), size)
        img[h] = skin_colour(t[..., :3], t[..., 3:6], np.asarray(base))[h]
        hit |= h
    return np.clip(VF.bleed(img, hit), 0, 1)


def skin_colour(p, n, base):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    ax = np.abs(x)
    col = base * (1 + 0.055 * noise(p, 70, 3) + 0.035 * noise(p, 230, 8))[..., None]
    leg = z < 0.8
    arm = ax > 0.40

    def shade(col, m, k):
        w = np.clip(m, 0, 1)[..., None]
        return col * (1 - w * (1 - np.asarray(k)))
    # the legs: paler above, brown and dusty at the feet; dark hair running down the shin
    q = p * np.array([1, 1, 0.16])
    hair = np.clip(noise(q, 640, 21) * 1.7 - 0.35, 0, 1) * S((z - 0.13) / 0.05)
    col = np.where(leg[..., None], shade(col, 0.36 * hair, (0.50, 0.42, 0.36)), col)
    dust = S((0.13 - z) / 0.12) * (0.55 + 0.45 * np.clip(noise(p, 60, 33), 0, 1))
    col = np.where(leg[..., None], col * (1 - 0.30 * dust[..., None]) + np.array([0.46, 0.38, 0.29]) * 0.30 * dust[..., None], col)
    sole = leg & (n[..., 2] < -0.6)
    col = np.where(sole[..., None], col * 0.80, col)
    for dx, r, tip, root in TOES:                                                            # nails, and the creases over the toes' joints
        cx = LX + 0.004 + dx * 1.045
        nail = S((r * 0.62 - np.abs(ax - cx)) / 0.0015) * S((y - tip - 0.002) / 0.0015) * S((tip + 0.0165 - y) / 0.0015) * S((n[..., 2] - 0.25) / 0.2)
        rim = S((r * 0.78 - np.abs(ax - cx)) / 0.0015) * S((tip + 0.0195 - y) / 0.0015) * S((n[..., 2] - 0.25) / 0.2)
        col = np.where(leg[..., None], shade(col, 0.45 * np.clip(rim - nail, 0, 1), (0.60, 0.46, 0.40)), col)
        nl = (nail * leg)[..., None] * 0.75
        col = col * (1 - nl) + np.array([0.74, 0.60, 0.49]) * nl
    for sx in (0.0215 - 0.004, 0.005, 0.024, 0.041):                                         # dark between the toes
        col = np.where(leg[..., None], shade(col, 0.50 * G((ax - LX - 0.004 - (sx - 0.0215 if sx < 0.02 and sx > 0.01 else sx)) / 0.0018) * S((-0.108 - y) / 0.01), (0.50, 0.38, 0.32)), col)
    # the chest: sunburnt in the open V and at the throat, dark hair with grey in it down the breastbone
    q = p * np.array([0.16, 1, 1])                                                            # the forearms: hair on the back of them, the hands a little darker
    hair = np.clip(noise(q, 640, 23) * 1.7 - 0.35, 0, 1) * S((0.665 - ax) / 0.05) * S((n[..., 2] + 0.35) / 0.5)
    col = np.where(arm[..., None], shade(col, 0.34 * hair, (0.50, 0.42, 0.36)), col)
    ch = ~leg & ~arm
    red = (S((z - 1.36) / 0.08) * 0.9)[..., None]
    col = np.where(ch[..., None], col * (1 - red * (1 - np.array([1.00, 0.965, 0.94]))), col)
    q = np.stack([x + 0.10 * (z - 1.3) * np.sign(x), y, z * 0.35], -1)
    dens = np.exp(-(ax / (0.030 + 0.26 * np.clip(z - 1.24, 0, 0.12))) ** 2) * S((1.425 - z) / 0.04)
    hair = np.clip(noise(q, 560, 41) * 1.8 - 0.10, 0, 1) * dens
    col = np.where(ch[..., None], shade(col, 0.62 * hair, (0.42, 0.33, 0.27)), col)
    col = np.where(ch[..., None], shade(col, 0.30 * G(ax / 0.006) * S((1.43 - z) / 0.02) * S((z - 1.20) / 0.03), (0.66, 0.50, 0.42)), col)
    return np.clip(col, 0, 1)
