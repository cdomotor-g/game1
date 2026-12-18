"""The Hut (building id "hut"): a log hut with a patched, smoke-stained thatch roof.

Run headless (see README.md and GUIDE.md):

    blender --background --python tools/blender/build_hut.py -- [--out PATH]

Built to the hut's own built model (data/buildings.json): one hall, 5 x 4 m, one
storey, door in the middle of the front (x = 0), one window, no chimney (a smoke hole
in the gable). So the game scales it by exactly 1.0 and the doors line up.

It reuses the house's texture atlas, straw cards and thatch roof (build_house.py), and
is a poorer, older building: horizontal logs with notched corner ends, a door that
does not quite fit, an unglazed window with a shutter, a smoke hole in the gable end
and a roof that has been patched.

Units are metres. The hut stands on Z=0 centred on its footprint. The door faces
Blender -Y (glTF +Z). The wall footprint is exactly 5 x 4 m (the groove line of the
logs); log crowns, corner ends and the thatch overhang stand proud of it.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_house as bh  # noqa: E402  (importable: its main() only runs as a script)

bh.rng.seed(23)
rng = bh.rng


def hut_wood(h=256, w=512):
    """Old split logs, weathered grey-brown: four independent 64 px strips (a log takes one of them), each with its own
    wave size, phase and drift, its own ring spacing and its own knots, so no two logs repeat each other's waves.
    Crisp: thin dark grain lines, fine fibres along the grain, small checks."""
    import numpy as np
    n_strips = 4
    sh = h // n_strips
    strips = []
    for si in range(n_strips):
        r = np.random.default_rng(1000 + si * 77)
        yy, xx = np.mgrid[0:sh, 0:w]
        yn, xn = yy / sh, xx / w
        wander = (r.uniform(0.04, 0.17) * np.sin(xn * np.pi * 2 * r.uniform(0.6, 2.8) + r.uniform(0, 6.28))     # a swell of its own
                  + r.uniform(-0.28, 0.28) * (xn - 0.5)                                                           # the grain drifts up or down
                  + 0.10 * (bh.fbm(sh, w, 2, 5, 3, 200 + si * 13) - 0.5))
        bend = np.zeros((sh, w))
        cores, rings_ = [], []
        for _ in range(int(r.integers(0, 3))):          # knots, where the grain swings round
            kx, ky = r.uniform(0.08, 0.92), r.uniform(0.3, 0.7)
            rx, ry = r.uniform(14, 28) / w, r.uniform(6, 10) / sh
            ka = r.uniform(0.18, 0.34) * r.choice((-1, 1))
            dx, dy = xn - kx, yn - ky
            bend += ka * dy * np.exp(-(dx * dx / (2.6 * rx) ** 2 + dy * dy / (1.6 * ry) ** 2)) / (ry * 2.5)
            core = np.exp(-((dx / rx) ** 2 + (dy / ry) ** 2) ** 2)
            ring = np.exp(-((np.sqrt((dx / rx) ** 2 + (dy / ry) ** 2) - 1.5) * 2.4) ** 2) * 0.30
            cores.append(core)
            rings_.append(ring)
        warp = yn + wander + bend
        fq1, fq2 = r.uniform(2.0, 3.6), r.uniform(6.5, 10.0)
        ph1, ph2 = r.uniform(0, 1), r.uniform(0, 1)

        def lines(freq, width, ph0, seed):
            ph = warp * freq + ph0 + 0.9 * (bh.fbm(sh, w, 3, 4, 3, seed) - 0.5)
            f = ph - np.floor(ph)
            dist = np.minimum(f, 1 - f)
            return np.exp(-(dist / width) ** 2)

        coarse = lines(fq1, r.uniform(0.06, 0.11), ph1, 210 + si * 7)
        fine = lines(fq2, 0.12, ph2, 230 + si * 7)
        box = 28
        n = r.random((sh, w))
        cs = np.cumsum(np.pad(n, ((0, 0), (box, 0)), mode="edge"), axis=1)
        fib = (cs[:, box:] - cs[:, :-box]) / box
        fib = (fib - fib.mean()) * 5.0
        large = bh.fbm(sh, w, 2, 4, 3, 250 + si * 5)
        v = np.clip(0.60 + 0.30 * (large - 0.5) + 0.22 * fib - 0.36 * coarse - 0.16 * fine, 0, 1)
        dark, light = np.array((0.26, 0.22, 0.18)), np.array((0.66, 0.59, 0.50))     # weathered grey-brown
        col = dark + (light - dark) * v[..., None]
        silver = np.clip((bh.fbm(sh, w, 3, 4, 3, 270 + si * 3) - 0.42) * 2.5, 0, 1)    # grey, sun-dried patches
        col = col + (np.array((0.66, 0.62, 0.56)) - col) * (0.38 * silver)[..., None]
        for core, ring in zip(cores, rings_):
            col = col * (1 - 0.62 * core)[..., None] * (1 - 0.22 * ring)[..., None]
        for _ in range(int(r.integers(1, 4))):          # a few small checks (cracks) along the grain
            y0, x0 = int(r.integers(6, sh - 6)), int(r.integers(0, w - 60))
            ln, slope = int(r.integers(40, 150)), r.uniform(-0.04, 0.04)
            for i in range(ln):
                x, y = (x0 + i) % w, int(y0 + slope * i)
                if 0 <= y < sh:
                    col[y, x] *= 0.55
                    if y + 1 < sh:
                        col[y + 1, x] *= 0.85
        strips.append(col)
    return np.concatenate(strips, axis=0)


END_TILE = (256, 128, 384, 256)       # 128 x 128 px: the cut end of a log, in the hut's own atlas


def tex_endgrain(h=128, w=128):
    """The end of a split log: growth rings round an off-centre pith, a few radial checks,
    darker rings towards the bark."""
    import numpy as np
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w * 0.5 + w * 0.05, h * 0.5 - h * 0.04                       # the pith is never quite central
    dx, dy = (xx - cx) / w, (yy - cy) / h
    r = np.sqrt(dx * dx + (dy * 1.05) ** 2)
    ang = np.arctan2(dy, dx)
    r = r * (1 + 0.06 * np.sin(ang * 3 + 1.0) + 0.04 * (bh.fbm(h, w, 4, 4, 2, 140) - 0.5) * 4)   # rings are not circles
    rings = 0.5 + 0.5 * np.sin(r * 2 * np.pi * 15 + 4.0 * (bh.fbm(h, w, 5, 5, 2, 142) - 0.5))
    v = np.clip(0.25 + 0.6 * rings, 0, 1)
    heart, sap = np.array((0.44, 0.34, 0.22)), np.array((0.68, 0.58, 0.42))     # weathered ends
    base = heart + (sap - heart) * np.clip(r * 2.0, 0, 1)[..., None]       # paler sapwood outside
    col = base * (0.55 + 0.6 * v)[..., None]
    # radial checks: thin dark cracks running out from the pith
    for a0, ln in ((0.7, 0.38), (2.6, 0.30), (4.3, 0.42)):
        d_ang = np.abs(((ang - a0 + np.pi) % (2 * np.pi)) - np.pi)
        crack = np.exp(-(d_ang * r * w / 3.5) ** 2) * (r < ln) * (r > 0.03) * (0.5 + 0.5 * bh.fbm(h, w, 8, 8, 2, 150))
        col = col * (1 - 0.42 * crack)[..., None]
    bark = np.clip((r - 0.43) * 14, 0, 1)                                  # a rough dark rim
    col = col * (1 - 0.65 * bark)[..., None] + np.array((0.16, 0.11, 0.07)) * (0.65 * bark)[..., None]
    col *= (0.93 + 0.14 * bh.fbm(h, w, 12, 12, 2, 144))[..., None]
    return col


def hut_atlas():
    """The house's atlas, with the stone tile moved to make room for an end-grain tile."""
    bh.TILES["stone"] = (384, 128, 512, 256)         # the hut's few stones are small: a 128 px tile will do
    bh.TILES.pop("plaster")                          # no plaster on a log hut: the whole top half of the atlas is wood,
    bh.TILES["wood"] = (0, 256, 512, 512)            # 512 px long so a log gets ~100 px a metre along its length
    atlas = bh.build_atlas()
    x0, y0, x1, y1 = END_TILE
    atlas[y0:y1, x0:x1] = tex_endgrain(y1 - y0, x1 - x0)
    return atlas


bh.tex_wood = hut_wood

# ------------------------------------------------------------------ dimensions
bh.W, bh.D = 5.0, 4.0                # the hut's built hall: 5 x 4 m (4 wide at the gable)
bh.HW, bh.HD = 2.5, 2.0
bh.WALL_Z0 = 0.12
bh.WALL_H = 2.52                    # eight logs of 0.30 m
bh.PITCH = 1.19                     # about 50 degrees
bh.EAVE = 0.50
bh.GABLE = 0.30
bh.ROOF_HW = bh.HD + bh.EAVE
bh.ZE = bh.WALL_H - bh.EAVE * bh.PITCH
bh.ZA = bh.ZE + bh.ROOF_HW * bh.PITCH
bh.XL = bh.HW + bh.GABLE
HW, HD, W, D = bh.HW, bh.HD, bh.W, bh.D
Z0, ZH, PITCH = bh.WALL_Z0, bh.WALL_H, bh.PITCH
LOGS = 8
LOG = (ZH - Z0) / LOGS              # 0.30 m a log
CROWN = 0.05                        # how far a log's crown stands out of the groove line
RISE = HD * PITCH                   # gable height above the wall top
HOLE_X, HOLE_T, HOLE_R = 1.0, 0.70, 0.22   # smoke hole in the right slope (-Y before the turn), back half, near the ridge


def hole_frame():
    """The smoke hole's centre, the slope's up-slope direction and its outward normal (all before the model is turned)."""
    s = -1
    n_out = Vector((0, s * PITCH, 1)).normalized()
    d_up = Vector((0, -s, PITCH)).normalized()
    t = HOLE_T
    top = bh.THATCH_T + bh.STEP * 4                       # the course the hole sits in
    c = Vector((HOLE_X, s * bh.ROOF_HW * (1 - t), bh.ZE + bh.ROOF_HW * PITCH * t - bh.sag(HOLE_X) * t)) + n_out * (top + 0.05)
    return c, d_up, n_out


KIND_LOG = 8

DEFAULT_OUT = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..",
    "docs", "world", "models", "buildings", "hut-log-thatch.glb"))


# ------------------------------------------------------------------ parts
def foot(B):
    """Flat ground stones under the log sill, and a dark shadow block so nothing shows under it."""
    B.box("sw0", (0, 0, Z0 / 2), (W - 0.3, D - 0.3, Z0))
    spots = [(-2.3, -1.8), (-0.8, -1.9), (0.8, -1.9), (2.3, -1.8), (2.4, 0.0), (2.3, 1.8),
             (0.8, 1.9), (-0.8, 1.9), (-2.3, 1.8), (-2.4, 0.0)]
    for x, y in spots:
        h = rng.uniform(0.12, 0.18)
        B.box("stone", (x, y, h / 2), (rng.uniform(0.5, 0.7), rng.uniform(0.45, 0.6), h),
              bevel=0.04, edges="vtop", jitter=0.012, ref=0.6)


def log_wall(B, origin, du, nu, want):
    """A wall of stacked logs: rows of vertices alternate groove / crown, so every log is
    a real bulge. Each log samples its own patch of the wood texture."""
    origin, du, want = Vector(origin), Vector(du), Vector(want)
    rows = LOGS * 2
    dz = LOG / 2
    vs, idx = [], {}
    for j in range(rows + 1):
        row = []
        for i in range(nu + 1):
            p = origin + du * (i / nu) + Vector((0, 0, j * dz))
            if 0 < i < nu and 0 < j < rows:               # grooves and crowns meander a little along the wall
                p.z += rng.uniform(-0.012, 0.012)
            off = CROWN if j % 2 else 0.0
            if 0 < i < nu:
                off += rng.uniform(-0.012, 0.012)
            v = B.bm.verts.new(p + want * off)
            idx[v] = (i, j)
            row.append(v)
        vs.append(row)
    u0, v0, u1, v1 = bh.tile_uv_rect("wood")
    win = {}                                  # each log is ONE strip of the grain, end to end: no breaks along it
    for k in range(LOGS):
        win[k] = (rng.random() < 0.5, rng.randrange(4) * 0.25 + 0.01)
    faces = []
    for j in range(rows):
        k = j // 2
        for i in range(nu):
            q = B.quad([vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]], want)
            flip, ov = win[k]
            for l in q.loops:
                ii, jj = idx[l.vert]
                fu = ii / nu
                u = u0 + ((1.0 - fu) if flip else fu) * 0.98 * (u1 - u0)
                v = v0 + (ov + ((jj - 2 * k) / 2.0) * 0.23) * (v1 - v0)
                l[B.uv].uv = (u, v)
            q[B.kind] = KIND_LOG
            faces.append(q)
    return faces


def walls(B):
    log_wall(B, (-HW, -HD, Z0), (W, 0, 0), 4, (0, -1, 0))
    log_wall(B, (HW, HD, Z0), (-W, 0, 0), 4, (0, 1, 0))
    log_wall(B, (HW, -HD, Z0), (0, D, 0), 3, (1, 0, 0))
    log_wall(B, (-HW, HD, Z0), (0, -D, 0), 3, (-1, 0, 0))


def corners(B):
    """Notched log ends: the front and back logs run out past the corner on even courses,
    the side logs on odd ones. Weathered (silvered) ends."""
    for c in range(LOGS):
        z = Z0 + LOG * (c + 0.5)
        for sx in (-1, 1):
            for sy in (-1, 1):
                ext = 0.26 + rng.uniform(-0.04, 0.05)
                if c % 2 == 0:       # front/back log
                    B.box("wood", (sx * (HW - 0.08 + ext / 2 + 0.02), sy * (HD - 0.12), z),
                          (ext + 0.16, 0.28, 0.27), bevel=0.07, orient="long", ends=True, jitter=0.008)
                else:                # side log
                    B.box("wood", (sx * (HW - 0.12), sy * (HD - 0.08 + ext / 2 + 0.02), z),
                          (0.28, ext + 0.16, 0.27), bevel=0.07, orient="long", ends=True, jitter=0.008)


def gables(B):
    """Both gable ends are horizontal logs all the way up to the ridge: the log courses go on shrinking."""
    u0, v0, u1, v1 = bh.tile_uv_rect("wood")
    rise = RISE
    dz = LOG / 2
    for sx in (-1, 1):
        x = sx * HW
        nu = 4
        rows = []
        j = 0
        while True:
            h = j * dz
            half = HD * (1 - h / rise)
            if half < 0.12 or h > rise - 0.01:
                break
            off = CROWN if j % 2 else 0.0
            row = []
            for i in range(nu + 1):
                y = -half + 2 * half * i / nu
                row.append(B.bm.verts.new((x + sx * (off + (rng.uniform(-0.012, 0.012) if 0 < i < nu else 0)), y,
                                           ZH + h + (rng.uniform(-0.015, 0.015) if 0 < i < nu and j > 0 else 0))))
            rows.append(row)
            j += 1
        top = j - 1
        apex = B.bm.verts.new((x, 0, ZH + rise))
        win = {k: (rng.random() < 0.5, rng.randrange(4) * 0.25 + 0.01) for k in range(top // 2 + 2)}
        faces = []
        for j in range(top):
            k = j // 2
            for i in range(nu):
                q = B.quad([rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]], (sx, 0, 0))
                flip, ov = win[k]
                for l in q.loops:
                    for jj in (j, j + 1):
                        for ii in (i, i + 1):
                            if l.vert is rows[jj][ii]:
                                fu = (rows[jj][ii].co.y + HD) / D
                                l[B.uv].uv = (u0 + ((1.0 - fu) if flip else fu) * 0.98 * (u1 - u0), v0 + (ov + ((jj - 2 * k) / 2.0) * 0.23) * (v1 - v0))
                q[B.kind] = KIND_LOG
                faces.append(q)
        for i in range(nu):
            q = B.quad([rows[top][i], rows[top][i + 1], apex], (sx, 0, 0))
            for l in q.loops:
                l[B.uv].uv = (u0 + 0.4 * (u1 - u0), v0 + 0.5 * (v1 - v0))
            q[B.kind] = KIND_LOG
    return


def door(B):
    """A plank door in a squared timber frame, centred, one flat stone step."""
    y = -(HD + CROWN + 0.04)
    B.box("sw0", (0, y + 0.03, Z0 + 0.95), (0.98, 0.04, 1.9))              # the dark behind the planks
    for i in range(4):
        x = -0.3375 + i * 0.225
        B.box("wood", (x, y, Z0 + 0.9), (0.215, 0.07, 1.8), bevel=0.012, orient="long")
    B.box("sw1", (0.33, y - 0.045, Z0 + 0.95), (0.05, 0.03, 0.16))           # the latch
    for sx in (-1, 1):
        B.box("wood", (sx * 0.58, -(HD + CROWN + 0.05), Z0 + 0.97), (0.15, 0.14, 1.95), bevel=0.02, orient="long", ends=True)
    B.box("wood", (0, -(HD + CROWN + 0.05), Z0 + 1.99), (1.3, 0.14, 0.16), bevel=0.02, orient="long", ends=True)
    B.box("stone", (0, -(HD + 0.5), 0.05), (1.2, 0.6, 0.1), bevel=0.03, edges="vtop", ref=0.6, jitter=0.006)


def window(B):
    """The one window: an unglazed opening with a plank shutter hanging open."""
    cx, z = 0.0, 1.3
    yw = -(HD + CROWN + 0.02)
    B.box("sw0", (cx, yw + 0.01, z), (0.5, 0.04, 0.42))
    for sx in (-1, 1):
        B.box("wood", (cx + sx * 0.3, yw - 0.02, z), (0.07, 0.1, 0.56), bevel=0.012, orient="long", ends=True)
    for sz in (-1, 1):
        B.box("wood", (cx, yw - 0.02, z + sz * 0.25), (0.68, 0.1, 0.07), bevel=0.012, orient="long", ends=True)
    ang = math.radians(55)
    d = Vector((math.cos(ang), -math.sin(ang), 0))
    hinge = Vector((cx + 0.34, yw - 0.03, z))
    c = hinge + d * 0.19
    rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, "Z")
    B.box("wood", tuple(c), (0.38, 0.035, 0.5), rotm=rot, bevel=0.008, orient="long")
    for sz in (-0.14, 0.14):
        B.box("wood", (c.x, c.y, z + sz), (0.34, 0.06, 0.07), rotm=rot, orient="long")


def smoke_hole(B):
    """One round smoke hole in the thatch, in the right-hand slope near the ridge, in the back half of the roof.
    Built after the thatch so it lies on its top course."""
    c, d_up, n_out = hole_frame()
    ax = Vector((1, 0, 0))
    ring = []
    for k in range(14):
        a = 2 * math.pi * k / 14
        r = HOLE_R * (1 + rng.uniform(-0.08, 0.08))
        ring.append(B.bm.verts.new(c + ax * (math.cos(a) * r) + d_up * (math.sin(a) * r * 1.15)))
    f = B.quad(ring, n_out)
    f[B.kind] = 6
    for l in f.loops:
        l[B.uv].uv = ((256 + 16) / bh.ATLAS, 20 / bh.ATLAS)       # the dark swatch
    # a low collar of dark straw round it, so it reads as a hole and not a sticker
    for k in range(14):
        a0, a1 = 2 * math.pi * k / 14, 2 * math.pi * (k + 1) / 14
        p0 = c + ax * (math.cos(a0) * HOLE_R) + d_up * (math.sin(a0) * HOLE_R * 1.15)
        p1 = c + ax * (math.cos(a1) * HOLE_R) + d_up * (math.sin(a1) * HOLE_R * 1.15)
        q0 = c + ax * (math.cos(a0) * (HOLE_R + 0.07)) + d_up * (math.sin(a0) * (HOLE_R + 0.07) * 1.15) + n_out * 0.035
        q1 = c + ax * (math.cos(a1) * (HOLE_R + 0.07)) + d_up * (math.sin(a1) * (HOLE_R + 0.07) * 1.15) + n_out * 0.035
        cq = B.quad([B.bm.verts.new(p0 - n_out * 0.02), B.bm.verts.new(p1 - n_out * 0.02), B.bm.verts.new(q1), B.bm.verts.new(q0)], n_out)
        cq[B.kind] = 3
        for l in cq.loops:
            l[B.uv].uv = (0.08, 0.1)


def end_grain(B):
    """Map every cut log end (faces flagged `ends`) to the end-grain tile, centred on the face."""
    x0, y0, x1, y1 = END_TILE
    u0, v0, u1, v1 = (x0 + 3) / bh.ATLAS, (y0 + 3) / bh.ATLAS, (x1 - 3) / bh.ATLAS, (y1 - 3) / bh.ATLAS
    span = 0.30                         # metres of log end shown across the tile
    for f in B.bm.faces:
        if not f[B.ends]:
            continue
        f.normal_update()
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        a, b = [i for i in range(3) if i != ax]
        ca = sum(l.vert.co[a] for l in f.loops) / len(f.loops)
        cb = sum(l.vert.co[b] for l in f.loops) / len(f.loops)
        ox, oy = rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12)       # each end shows another part of the rings
        for l in f.loops:
            u = 0.5 + ox + (l.vert.co[a] - ca) / span
            v = 0.5 + oy + (l.vert.co[b] - cb) / span
            l[B.uv].uv = (u0 + max(0.0, min(1.0, u)) * (u1 - u0), v0 + max(0.0, min(1.0, v)) * (v1 - v0))


def smooth(a, b, x):
    return bh._sm(a, b, x)


def weather(B):
    hole, h_up, _ = hole_frame()
    for f in B.bm.faces:
        f.normal_update()
        kd, nz = f[B.kind], f.normal.z
        for l in f.loops:
            p = l.vert.co
            r = g = b = 1.0
            if f[B.ends]:
                r, g, b = 0.84, 0.80, 0.74
            if kd == KIND_LOG:                                   # round logs: dark grooves, light crowns
                ph = ((p.z - Z0) / LOG) % 1.0
                gr = abs(ph - 0.5) * 2
                k_ = 1 - 0.42 * gr ** 1.5
                r, g, b = k_, k_, k_
                n = bh.vnoise3(p, 0.6)
                lg = int((p.z - Z0) / LOG + 1e-4)                   # each log a little lighter or darker than its neighbours
                tone = 0.86 + 0.18 * bh._h(lg, 7, 3)
                k2 = (0.88 + 0.12 * n) * tone
                r, g, b = r * k2, g * k2, b * k2
            if p.z < 0.3:                                        # ground contact
                ao = 0.68 + 0.32 * smooth(0.0, 0.3, p.z)
                r, g, b = r * ao, g * ao, b * ao
            if kd in (KIND_LOG, 1):                              # rising damp, green at the foot
                wd = (1 - smooth(0.2, 1.1, p.z)) * (0.4 + 0.6 * bh.vnoise3(p, 0.5))
                r, g, b = r * (1 - 0.30 * wd), g * (1 - 0.14 * wd), b * (1 - 0.46 * wd)
            if kd == 4:                                          # stones: moss
                m = max(0.0, bh.vnoise3(p, 0.3) * 1.4 - 0.3) * (0.5 + 0.5 * smooth(0.02, 0.15, p.z))
                r, g, b = r * (1 - 0.40 * m), g * (1 - 0.12 * m), b * (1 - 0.52 * m)
            if kd in (3, 7):                                     # thatch: patched, the patches fresher
                base = 0.86 + 0.06 * bh.vnoise3(p, 0.7)
                for cx, cy, cz in ((-1.2, -1.6, 3.0), (1.1, 1.2, 3.4), (0.4, -1.9, 2.5)):
                    d = (p - Vector((cx, cy, cz))).length
                    base = max(base, 1.0 - 0.14 * smooth(0.45, 0.85, d))
                r, g, b = r * base, g * base, b * base
                if nz < -0.2:
                    r, g, b = r * 0.6, g * 0.6, b * 0.6
            # soot: black round the hole in the roof, streaking up the slope and staining the thatch above it
            v = p - hole
            up = v.dot(h_up)
            side = (v - h_up * up).length
            dist = math.hypot(side / 0.9, up / 1.6) if up > 0 else math.hypot(side / 0.6, up / 0.5)
            so = 1 - smooth(0.2, 1.0, dist)
            so *= 0.8 + 0.2 * bh.vnoise3(Vector((p.x * 3, p.y * 3, p.z * 0.8)), 0.4)
            if kd in (3, 7):
                so *= 0.9
                k_ = 1 - 0.9 * so
                r, g, b = r * k_, g * k_, b * k_
            l[B.col] = (r, g, b, 1.0)


def build():
    B = bh.Builder()
    foot(B)
    walls(B)
    corners(B)
    gables(B)
    before = set(B.bm.faces)
    door(B)                                   # built on the long wall, then carried to the -X gable end
    moved = {v for f in B.bm.faces if f not in before for v in f.verts}
    bmesh.ops.transform(B.bm, matrix=bh.door_to_gable(), verts=list(moved))
    window(B)
    smoke_hole(B)
    bh.thatch(B)
    return B


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else DEFAULT_OUT

    bpy.ops.wm.read_factory_settings(use_empty=True)
    img = bh.make_image(hut_atlas())
    B = build()
    end_grain(B)
    weather(B)
    G = bh.gable_front()
    bmesh.ops.transform(B.bm, matrix=G, verts=list(B.bm.verts))
    bmesh.ops.triangulate(B.bm, faces=B.bm.faces[:])
    tris = len(B.bm.faces)
    mesh = bpy.data.meshes.new("hut")
    B.bm.to_mesh(mesh)
    B.bm.free()

    mat = bpy.data.materials.new("house")          # same material names as the house: atlas + weathering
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
    mesh.materials.append(mat)

    straw = bh.make_straw_image()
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
    mat2.use_backface_culling = False
    mesh.materials.append(mat2)

    obj = bpy.data.objects.new("hut", mesh)
    bpy.context.scene.collection.objects.link(obj)

    # where the smoke starts: just outside the smoke hole in the +X gable
    marker = bpy.data.objects.new("smoke_point", None)
    marker.empty_display_type = "PLAIN_AXES"
    marker.empty_display_size = 0.2
    hc, hu, hn = hole_frame()
    marker.location = G @ (hc + hn * 0.25)
    bpy.context.scene.collection.objects.link(marker)

    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True, export_apply=True,
        export_texcoords=True, export_vertex_color="MATERIAL", export_normals=True,
        export_materials="EXPORT", export_image_format="AUTO", export_jpeg_quality=82,
        export_cameras=False, export_lights=False, export_animations=False,
    )
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    print("HUT_TRIANGLES", tris)
    print("HUT_BYTES", os.path.getsize(out))
    print("HUT_OUT", out)


if __name__ == "__main__":
    main()
