"""The villager's face, round 7 (25 Dec 2026): the game's own painted head, made friendly, weathered and older.

Rounds 4 to 6 painted a face from nothing over the CC0 head, and its hard drawn lines read as a mask. This round starts from the painting that came WITH the head
(the Quaternius skin texture and eye texture the game's other people wear), so he belongs with them, and only works on top of it:
  * the shape: a broad closed-mouth smile with the cheeks lifted, the lids a little closed, the jaw and chin broadened, the brows raised off their frown;
  * the paint, soft: weathered warm skin, smile lines, crow's feet and brow lines as broad soft shadows, stubble, and the hair's roots painted into the
    scalp down to the hairline and the sideburns, so hair and skin have no edge between them.
There is no bake: the head keeps its own mesh and its own UVs, laid out larger on a square of its own (1024 px), and every pixel is worked out from the point of
the head it lies on. Frame: the ranger's (metres, +Z up, the face toward -Y, x 0 the middle).
"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import villager_hair as VR

N = 1024
ZE, EX = 1.6985, 0.034                       # the eyes
ZM, ZN, ZB = 1.6235, 1.657, 1.721            # the mouth line, the nose's tip, the brows
YF = -0.02                                   # in front of this is the face


def G(a):
    return np.exp(-np.asarray(a, np.float64) ** 2)


def S(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def image_array(img):
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[:, :, :3].astype(np.float64)


def material_image(mat):
    """The image that feeds the base colour."""
    b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    st = [l.from_node for l in b.inputs["Base Color"].links]
    while st:
        n = st.pop()
        if n.type == "TEX_IMAGE":
            return n.image
        st += [l.from_node for i in n.inputs for l in i.links]
    raise RuntimeError("no base colour image on " + mat.name)


def sample(a, u, v):
    """bilinear, sRGB values as stored"""
    h, w = a.shape[:2]
    x, y = np.clip(u * w - 0.5, 0, w - 1.001), np.clip(v * h - 0.5, 0, h - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    return (a[y0, x0] * (1 - fx) + a[y0, x0 + 1] * fx) * (1 - fy) + (a[y0 + 1, x0] * (1 - fx) + a[y0 + 1, x0 + 1] * fx) * fy


# ------------------------------------------------------------------ the shape
def warp(co):
    """Rest positions -> his face."""
    out = np.array(co, np.float64)
    x, y, z = out[:, 0].copy(), out[:, 1].copy(), out[:, 2].copy()
    ax, sg = np.abs(x), np.sign(x)
    f = S((YF - y) / 0.04 + 0.2)
    # the smile: the corners out, up and back, the lips a little wider and flatter
    m = G((z - ZM) / 0.013) * f
    corner = S((ax - 0.006) / 0.020) * (1 - S((ax - 0.034) / 0.022))
    out[:, 2] += 0.0078 * corner * m
    out[:, 0] += sg * 0.0052 * S(ax / 0.024) * (1 - S((ax - 0.030) / 0.025)) * m
    out[:, 1] += 0.0030 * corner * m
    # the cheeks, lifted and rounded over it
    ck = G((ax - 0.045) / 0.016) * G((z - 1.652) / 0.015) * f
    out[:, 1] -= 0.0050 * ck
    out[:, 0] += sg * 0.0030 * ck
    out[:, 2] += 0.0025 * ck
    # the lids: the lower pushed up by the cheeks, the upper relaxed
    e = G((ax - EX) / 0.018) * f
    out[:, 2] += 0.0034 * e * G((z - (ZE - 0.0085)) / 0.0042)
    out[:, 2] -= 0.0014 * e * G((z - (ZE + 0.0075)) / 0.0040)
    # the brows' ridge raised at the inner end (they came frowning)
    out[:, 2] += 0.0022 * G((ax - 0.016) / 0.012) * G((z - ZB) / 0.009) * f
    # an older man's bones: a broader nose, jaw and chin
    ns = G((z - 1.652) / 0.013) * f * S((0.032 - ax) / 0.014)
    out[:, 0] += x * 0.17 * ns
    out[:, 1] += 0.0025 * G((z - ZN) / 0.010) * G(ax / 0.014) * f
    jw = G((z - 1.607) / 0.022) * S((ax - 0.020) / 0.03) * S((0.05 - y) / 0.06)
    out[:, 0] += sg * 0.0042 * jw
    ch = G((z - 1.597) / 0.013) * G(ax / 0.026) * f
    out[:, 1] -= 0.0030 * ch
    return out


def make_brows(head, brows):
    """Two brows of our own in place of the pack's flat strips: a soft ridge of hair laid on the skin, full at the inner end, arched, thinning to a point."""
    hv = [v.co.copy() for v in head.data.vertices]
    bvh = BVHTree.FromPolygons(hv, [tuple(p.vertices) for p in head.data.polygons])
    N1, sec = 14, ((-1.0, -0.6), (-0.62, 0.55), (0.0, 1.0), (0.62, 0.55), (1.0, -0.6))
    P, UV, F = [], [], []
    for sg in (-1, 1):
        b0 = len(P)
        for i in range(N1 + 1):
            t = i / N1
            x = 0.0125 + 0.0475 * t
            z = ZB - 0.0035 + 0.0046 * math.sin(math.pi * min(1.0, t * 0.92) ** 1.15) - 0.0050 * max(0.0, t - 0.62) / 0.38
            wide = 0.0046 * (0.62 + 0.38 * min(1.0, t / 0.22)) * (1 - 0.82 * max(0.0, (t - 0.45) / 0.55) ** 1.2)
            for a, h in sec:
                zz = z + a * wide
                d = Vector((-sg * x * 0.75, 1.0, 0.0)).normalized()
                hit = bvh.ray_cast(Vector((sg * x, 0.0, zz)) - d * 0.30, d, 0.40)
                hit = hit if hit[0] is not None else (Vector((sg * x, -0.09, zz)),)
                P.append(hit[0] - d * (0.0006 + 0.0024 * h * (1 - 0.55 * t)))
                UV.append((0.125 + 0.05 * a, 0.985 - 0.30 * t))
        for i in range(N1):
            for k in range(len(sec) - 1):
                q = [b0 + i * 5 + k, b0 + i * 5 + k + 1, b0 + (i + 1) * 5 + k + 1, b0 + (i + 1) * 5 + k]
                F.append(q if sg < 0 else q[::-1])
    old = brows.data
    me = bpy.data.meshes.new("Corin_Eyebrows")
    me.from_pydata(P, [], F)
    lay = me.uv_layers.new(name="UVMap")
    for l in me.loops:
        lay.data[l.index].uv = UV[l.vertex_index]
    # facing out
    if sum((p.normal.y for p in me.polygons)) > 0:
        me.flip_normals()
    for m in old.materials:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    brows.vertex_groups.clear()
    brows.data = me
    g = brows.vertex_groups.new(name="Head")
    g.add(list(range(len(P))), 1.0, "REPLACE")


# ------------------------------------------------------------------ the texture
def raster(tris_uv, attrs, size):
    """Each texel of the size x size square -> the attributes (interpolated) of the triangle over it. tris_uv: (n,3,2) in 0..1; attrs: (n,3,k). Returns (size,size,k), mask."""
    k = attrs.shape[2]
    out = np.zeros((size, size, k), np.float64)
    hit = np.zeros((size, size), bool)
    P = tris_uv * size
    for t in range(len(P)):
        p = P[t]
        area = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
        if abs(area) < 1e-6:
            continue
        x0, y0 = np.floor(p.min(0) - 1).astype(int).clip(0, size - 1)
        x1, y1 = np.ceil(p.max(0) + 1).astype(int).clip(0, size - 1)
        gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        X, Y = gx + 0.5, gy + 0.5
        w0 = ((p[1, 0] - X) * (p[2, 1] - Y) - (p[2, 0] - X) * (p[1, 1] - Y)) / area
        w1 = ((p[2, 0] - X) * (p[0, 1] - Y) - (p[0, 0] - X) * (p[2, 1] - Y)) / area
        w2 = 1 - w0 - w1
        m = np.minimum(np.minimum(w0, w1), w2) >= -0.001
        val = w0[..., None] * attrs[t, 0] + w1[..., None] * attrs[t, 1] + w2[..., None] * attrs[t, 2]
        sl = (slice(y0, y1 + 1), slice(x0, x1 + 1))
        out[sl][m] = val[m]
        hit[sl] |= m
    return out, hit


def bleed(img, hit, n=10):
    img, hit = img.copy(), hit.copy()
    for _ in range(n):
        acc, c = np.zeros_like(img), np.zeros(hit.shape)
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            h = np.roll(hit, d, (0, 1))
            acc += np.roll(img, d, (0, 1)) * h[..., None]
            c += h
        new = ~hit & (c > 0)
        img[new] = acc[new] / c[new][:, None]
        hit |= new
    return img


def noise(p, f, seed):
    q = p * f
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    return (np.sin(x + 1.3 * seed + 1.7 * np.sin(y * 0.8 + 2.1)) * np.sin(y * 1.1 + 0.7 + 1.5 * np.sin(z * 0.9 + seed)) * 0.6 + np.sin(z * 1.3 + 0.8 * x + seed) * 0.4)


def paint(col, p):
    """col: the head's own painting (sRGB); p: where on the resting head each texel lies."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    ax = np.abs(x)
    f = S((YF - y) / 0.03 + 0.3)

    def lerp(m, c, a=1.0):
        w = (np.clip(m, 0, 1) * a)[..., None]
        return col * (1 - w) + np.asarray(c, np.float64) * w

    def shade(m, k):                                                     # a warm shadow
        w = np.clip(m, 0, 1)[..., None]
        return col * (1 - w * (1 - np.asarray(k)))
    # weathered: a little ruddier and more tanned, uneven
    col = col * np.array([1.055, 1.035, 1.030])
    col = col * (1 + 0.035 * noise(p, 95, 3) + 0.020 * noise(p, 260, 8))[..., None]
    red = G((ax - 0.046) / 0.018) * G((z - 1.650) / 0.016) + 0.7 * G(ax / 0.016) * G((z - 1.655) / 0.012)
    col = col + (red * f)[..., None] * np.array([0.016, -0.014, -0.012])
    warm = np.array([0.74, 0.58, 0.50])
    # the smile lines, from the nose's wing out round the mouth's corner: broad and soft with a finer core
    t = np.clip((1.660 - z) / 0.040, 0, 1)
    xc = 0.0225 + 0.0185 * np.sin(t * math.pi * 0.60)
    on = S((1.664 - z) / 0.006) * S((z - 1.612) / 0.012) * f
    col = shade((0.38 * G((ax - xc) / 0.0042) + 0.42 * G((ax - xc) / 0.0015)) * on, warm)
    col = np.clip(col * (1 + 0.07 * G((ax - xc - 0.008) / 0.006) * on)[..., None], 0, 1)
    # crow's feet
    for ang, L in ((0.50, 0.013), (0.08, 0.016), (-0.36, 0.014)):
        dx, dz = ax - 0.0555, z - (ZE - 0.002)
        al, pe = dx * math.cos(ang) + dz * math.sin(ang), -dx * math.sin(ang) + dz * math.cos(ang)
        col = shade(0.42 * G(pe / 0.0012) * S(al / 0.003) * S((L - al) / 0.008) * S((0.02 - y) / 0.03), warm)
    # under the eyes, the brow's lines
    zz = ZE - 0.0165 - 0.0035 * (1 - np.clip(np.abs(ax - EX) / 0.018, 0, 1) ** 2)
    col = shade(0.26 * G((z - zz) / 0.0018) * G((ax - EX) / 0.016) * f, warm)
    for z0, a in ((1.742, 0.24), (1.7535, 0.20), (1.7645, 0.10)):
        zz = z0 + 0.0028 * np.cos(ax / 0.045 * math.pi / 2) + 0.0004 * np.sin(x * 90 + z0 * 900)
        col = shade(a * G((z - zz) / 0.0018) * S((0.046 - ax) / 0.016) * f, warm)
    # the lips: fuller colour, the closed line carried a little past the corners and up
    zl = ZM + 0.0010 * np.clip(ax / 0.02, 0, 1) ** 2
    col = lerp(0.35 * G((z - zl) / 0.0060) * S((0.026 - ax) / 0.008) * f, (0.70, 0.40, 0.33))
    col = shade(0.80 * G((z - zl) / 0.00105) * S((0.0305 - ax) / 0.006) * f, (0.42, 0.25, 0.22))
    col = shade(0.45 * G(np.hypot(ax - 0.0300, z - zl - 0.0012) / 0.0036) * f, warm)
    # stubble: grey-brown, speckled
    jaw = S((1.622 - z) / 0.014) * S((z - 1.566) / 0.014) * S((0.045 - y) / 0.03) + 0.75 * G((z - 1.6365) / 0.0055) * S((0.032 - ax) / 0.008) * f
    jaw = np.maximum(jaw, S((ax - 0.050) / 0.012) * S((1.640 - z) / 0.02) * S((z - 1.566) / 0.014) * S((0.045 - y) / 0.03))
    sp = np.clip(0.5 + 0.7 * noise(p, 1500, 17) + 0.3 * noise(p, 2600, 4), 0, 1)
    col = lerp(np.clip(jaw, 0, 1) * (0.16 + 0.26 * sp), (0.36, 0.28, 0.23))
    # the scalp: the hair's own colour down to the hairline, thinning out over the last 6 mm in strands, and the sideburn before the ear
    cy = 0.004
    az = np.degrees(np.arctan2(x, -(y - cy)))
    el = np.degrees(np.arctan2(z - 1.69, np.hypot(x, y - cy)))
    h0 = np.interp(np.abs(az), np.arange(0, 181, 2), [VR.hairline_el(a) for a in range(0, 181, 2)])
    strand = noise(p, 900, 5) * 1.6 + noise(p, 380, 9) * 1.6
    scalp = S((el - h0 + 2.5 + strand) / 5.0)
    burn = S((ax - 0.0655) / 0.006) * S((z - 1.668) / 0.010) * S((0.020 - y) / 0.008) * S((y + 0.030) / 0.012)       # the sideburn
    rs = np.clip(0.5 + 0.5 * noise(p, 1100, 21), 0, 1)[..., None]
    hair = np.array([0.20, 0.135, 0.095]) * (1 - rs) + np.array([0.31, 0.215, 0.150]) * rs
    col = lerp(np.maximum(scalp, 0.75 * burn), hair, 0.96)
    # the neck in the scarf's shadow
    col = shade(0.5 * S((1.572 - z) / 0.02), (0.72, 0.60, 0.55))
    return np.clip(col, 0, 1)


BOXES = [                                    # the head's own islands (u0, v0, u1, v1 in the source) -> where they lie on the new square (origin in px, px per source unit)
    ((0.000, 0.645, 0.369, 1.000), (4, 412), 1700.0),                    # the face
    ((0.356, 0.530, 0.485, 0.722), (640, 690), 1650.0),                  # his left side and ear
    ((0.234, 0.480, 0.356, 0.687), (640, 340), 1650.0),                  # his right
    ((0.700, 0.720, 0.995, 0.993), (4, 40), 1250.0),                     # the neck
    ((0.110, 0.295, 0.140, 0.326), (900, 330), 1700.0),                  # inside the mouth
]
EYES = {1: (880, 860), -1: (880, 700)}       # two eyeballs, 130 px each
EYE_PX = 130


def make(head, eyes, brows, tmp):
    """Reshapes the three meshes, lays their UVs on the face's own square and paints it. Returns the image array (row 0 at the bottom)."""
    src = image_array(material_image(head.data.materials[0]))
    esrc = image_array(material_image(eyes.data.materials[0]))
    me = head.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3).astype(np.float64)
    uvl = me.uv_layers.active.data
    me.calc_loop_triangles()
    loops = np.array([t.loops[:] for t in me.loop_triangles])
    lv = np.array([l.vertex_index for l in me.loops])
    uv0 = np.array([d.uv[:] for d in uvl], np.float64)
    uv1 = np.zeros_like(uv0)
    # which island: by the box a polygon's middle falls in
    for p in me.polygons:
        li = list(p.loop_indices)
        c = uv0[li].mean(0)
        for (a, b, c1, d), (ox, oy), k in BOXES:
            if a <= c[0] <= c1 and b <= c[1] <= d:
                uv1[li] = (np.array([ox, oy]) + (uv0[li] - [a, b]) * k) / N
                break
        else:
            raise RuntimeError("a head face outside every island %s" % c)
    att = np.concatenate([co[lv[loops]], uv0[loops]], 2)
    tex, hit = raster(uv1[loops], att, N)
    img = np.zeros((N, N, 3))
    col = sample(src, tex[..., 3], tex[..., 4])
    img[hit] = paint(col, tex[..., :3])[hit]
    # the eyes: straight on, each on a square of its own
    ec = np.array([v.co[:] for v in eyes.data.vertices], np.float64)
    eu = eyes.data.uv_layers.active.data
    ev = np.array([l.vertex_index for l in eyes.data.loops])
    euv0 = np.array([d.uv[:] for d in eu], np.float64)
    euv1 = np.zeros_like(euv0)
    for sg, (ox, oy) in EYES.items():
        sel = ec[ev][:, 0] * sg > 0
        c = ec[ec[:, 0] * sg > 0].mean(0)
        r = np.abs(ec[ec[:, 0] * sg > 0] - c).max()
        q = np.clip((ec[ev][sel][:, [0, 2]] - c[[0, 2]]) / r, -1, 1)
        euv1[sel] = (np.array([ox, oy]) + (0.5 + 0.48 * q) * EYE_PX) / N
    eyes.data.calc_loop_triangles()
    el = np.array([t.loops[:] for t in eyes.data.loop_triangles])
    front = ec[ev[el]].mean(1)[:, 1] < np.array([ec[ec[:, 0] * s > 0].mean(0)[1] for s in np.sign(ec[ev[el]].mean(1)[:, 0])])
    et, eh = raster(euv1[el[front]], np.concatenate([ec[ev[el[front]]], euv0[el[front]]], 2), N)
    e = sample(esrc, et[..., 3] % 1.0, et[..., 4] % 1.0)
    e = e * np.array([1.0, 0.97, 0.92]) * (1 - 0.20 * S((et[..., 2] - ZE - 0.001) / 0.008))[..., None]     # the upper lid's shadow
    img[eh] = np.clip(e, 0, 1)[eh]
    hit |= eh
    img = bleed(img, hit)
    for d, u in zip(uvl, uv1):
        d.uv = u
    for d, u in zip(eu, euv1):
        d.uv = u
    # the shape, after the paint has been laid by the resting head
    me.vertices.foreach_set("co", warp(co).astype(np.float32).ravel())
    me.update()
    make_brows(head, brows)
    return img
