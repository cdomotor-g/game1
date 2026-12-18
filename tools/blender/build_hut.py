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


def hut_wood(h=256, w=256):
    """Old split logs: warm, silvered by weather, grain that meanders and bends round knots."""
    import numpy as np
    yy, xx = np.mgrid[0:h, 0:w]
    yn, xn = yy / h, xx / w
    # the grain lines wander along the log (a slow wave plus a little noise) instead of running ruler-straight
    wander = 0.045 * np.sin(xn * np.pi * 2 * 1.3 + 0.8) + 0.05 * (bh.fbm(h, w, 2, 3, 3, 120) - 0.5)
    bend = np.zeros((h, w))
    knots = ((0.30, 0.38, 0.055, 0.30), (0.74, 0.80, 0.045, 0.26), (0.58, 0.14, 0.04, 0.22))
    for kx, ky, kr, ka in knots:                       # grain swings round a knot
        dx, dy = xn - kx, yn - ky
        r2 = (dx * dx / (1.8 * kr) ** 2 + dy * dy / (kr * 1.0) ** 2)
        bend += ka * dy * np.exp(-r2 * 0.6) / (kr * 3.0)
    ph = (yn + wander + bend) * np.pi * 2 * 9 + 5.0 * (bh.fbm(h, w, 6, 3, 3, 122) - 0.5)
    rings = 0.5 + 0.5 * np.sin(ph)
    streak = bh.fbm(h, w, 100, 5, 2, 125)
    v = np.clip(0.30 + 0.45 * rings + 0.5 * (streak - 0.5), 0, 1)
    dark, light = np.array((0.30, 0.20, 0.11)), np.array((0.60, 0.43, 0.25))
    col = dark + (light - dark) * v[..., None]
    silver = np.clip((bh.fbm(h, w, 5, 3, 3, 110) - 0.45) * 2.5, 0, 1)      # grey, sun-dried patches
    col = col + (np.array((0.55, 0.50, 0.44)) - col) * (0.45 * silver)[..., None]
    for kx, ky, kr, ka in knots:                       # the knots themselves: dark core, lighter ring
        r = np.sqrt(((xn - kx) / (1.8 * kr * 0.55)) ** 2 + ((yn - ky) / (kr * 0.55)) ** 2)
        core = np.exp(-(r * 1.1) ** 4)
        ring = np.exp(-((r - 1.45) * 2.2) ** 2) * 0.35
        col = col * (1 - 0.72 * core)[..., None]
        col = col * (1 - 0.25 * ring)[..., None]
    return col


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
    heart, sap = np.array((0.50, 0.33, 0.17)), np.array((0.74, 0.58, 0.36))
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
bh.PITCH = 1.1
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
HOLE_Z = ZH + 0.8                   # smoke hole height, in the +X gable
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
                p.z += rng.uniform(-0.02, 0.02)
            off = CROWN if j % 2 else 0.0
            if 0 < i < nu:
                off += rng.uniform(-0.012, 0.012)
            v = B.bm.verts.new(p + want * off)
            idx[v] = (i, j)
            row.append(v)
        vs.append(row)
    u0, v0, u1, v1 = bh.tile_uv_rect("wood")
    win = {}                                  # each log segment samples its own patch: grain in proportion
    for k in range(LOGS):
        for i in range(nu):
            win[(k, i)] = (rng.random() * 0.66, rng.random() * 0.84)
    faces = []
    for j in range(rows):
        k = j // 2
        for i in range(nu):
            q = B.quad([vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]], want)
            ou, ov = win[(k, i)]
            for l in q.loops:
                ii, jj = idx[l.vert]
                u = u0 + (ou + (ii - i) * 0.32) * (u1 - u0)
                v = v0 + (ov + ((jj - 2 * k) / 2.0) * 0.14) * (v1 - v0)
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
    """Plank gable ends, a few vertical battens and, in the +X end, the smoke hole."""
    u0, v0, u1, v1 = bh.tile_uv_rect("wood")
    R, C = 8, 12          # fine enough to carry the soot plume in vertex colours
    z0 = ZH - 0.02
    rise = RISE + 0.02
    for sx in (-1, 1):
        x = sx * HW
        rows = []
        for k in range(R):
            h = rise * k / R
            half = HD * (1 - h / rise)
            rows.append([B.bm.verts.new((x, -half + 2 * half * i / C, z0 + h)) for i in range(C + 1)])
        apex = B.bm.verts.new((x, 0, z0 + rise))
        faces = []
        for k in range(R - 1):
            for i in range(C):
                faces.append(B.quad([rows[k][i], rows[k][i + 1], rows[k + 1][i + 1], rows[k + 1][i]], (sx, 0, 0)))
        for i in range(C):
            faces.append(B.quad([rows[R - 1][i], rows[R - 1][i + 1], apex], (sx, 0, 0)))
        for f in faces:
            f[B.kind] = 1
            for l in f.loops:   # boards run up the gable: grain along z
                z, y = l.vert.co.z, l.vert.co.y
                l[B.uv].uv = (u0 + ((z - z0) / rise * 0.6 + 0.1) * (u1 - u0), v0 + (y / D + 0.5) * 0.8 * (v1 - v0) + 0.05 * (v1 - v0))
        for y in (-1.25, -0.65, 0.65, 1.25):
            h = rise * (1 - abs(y) / HD) - 0.06
            B.box("wood", (sx * (HW + 0.04), y, z0 + h / 2), (0.05, 0.09, h), bevel=0.012, orient="long")
    # the smoke hole in the +X gable: a dark opening with a rough frame
    x = HW + 0.012
    B.box("sw0", (x, 0, HOLE_Z), (0.04, 0.62, 0.42))
    B.box("wood", (HW + 0.05, 0, HOLE_Z + 0.25), (0.1, 0.8, 0.09), bevel=0.012, orient="long", ends=True)
    for sy in (-1, 1):
        B.box("wood", (HW + 0.05, sy * 0.36, HOLE_Z), (0.1, 0.09, 0.5), bevel=0.012, orient="long", ends=True)
    B.box("wood", (HW + 0.05, 0, HOLE_Z - 0.25), (0.1, 0.8, 0.09), bevel=0.012, orient="long", ends=True)


def door(B):
    """A plank door that has never fitted: narrower than its opening, leaning, a dark gap
    down one side and across the top, hung on leather straps."""
    y = -(HD + CROWN + 0.04)
    B.box("sw0", (0, y + 0.03, Z0 + 0.95), (1.1, 0.04, 1.9))            # the dark opening
    lean = Matrix.Rotation(math.radians(1.6), 3, "Y")
    for i in range(4):
        x = -0.36 + i * 0.235 - 0.07
        h = 1.78 + rng.uniform(-0.05, 0.03)
        B.box("wood", (x, y, Z0 + h / 2 + 0.02), (0.225, 0.07, h), rotm=lean, bevel=0.012, orient="long")
    face = y - 0.04
    for z in (Z0 + 0.45, Z0 + 1.45):
        B.box("sw1", (-0.2, face - 0.008, z), (0.7, 0.016, 0.08))
        B.box("sw1", (-0.57, face - 0.012, z), (0.07, 0.04, 0.12))
    B.box("sw1", (0.25, face - 0.014, Z0 + 0.95), (0.05, 0.035, 0.16))
    # a rough lintel and doorposts: split logs
    B.box("wood", (0, -(HD + CROWN + 0.05), Z0 + 1.98), (1.3, 0.14, 0.17), bevel=0.02, orient="long", ends=True)
    for sx in (-1, 1):
        B.box("wood", (sx * 0.6, -(HD + CROWN + 0.05), Z0 + 0.97), (0.14, 0.14, 1.95), bevel=0.02, orient="long", ends=True)
    # one flat stone to step on
    B.box("stone", (0, -(HD + 0.5), 0.07), (1.2, 0.62, 0.14), bevel=0.035, edges="vtop", ref=0.6, jitter=0.008)


def window(B):
    """The one window: an unglazed opening with a plank shutter hanging open."""
    cx, z = 1.45, 1.5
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


def woodpile(B):
    """Split logs stacked against the back wall, the first thing anyone in a hut does."""
    y = HD + 0.5
    for row in range(3):
        for k in range(5 - row):
            x = -1.5 + row * 0.15 + k * 0.28
            B.box("wood", (x, y, 0.13 + row * 0.24), (0.26, 0.5, 0.22), bevel=0.05, orient="long", ends=True,
                  jitter=0.012)


# ------------------------------------------------------------------ weathering (vertex colours)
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
    hole = Vector((HW, 0.0, HOLE_Z))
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
                k2 = 0.88 + 0.12 * n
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
            # soot: black round the smoke hole, a tall plume rising up the gable into the thatch
            if p.x > HW - 0.35:
                dy, dz = abs(p.y), p.z - hole.z
                if dz > 0:
                    dist = math.hypot(dy / 1.05, dz / 1.9)
                else:
                    dist = math.hypot(dy / 1.1, dz / 0.7)
                so = 1 - smooth(0.35, 1.0, dist)
                so = max(so, 1 - smooth(0.2, 0.6, math.hypot(dy / 0.55, dz / 0.5)))   # a black ring at the opening
                so *= 0.8 + 0.2 * bh.vnoise3(Vector((p.x * 3, p.y * 3, p.z * 0.8)), 0.4)
                k_ = 1 - (0.55 if kd in (3, 7) else 0.95) * so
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
    woodpile(B)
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
    marker.location = G @ Vector((HW + 0.12, 0.0, HOLE_Z + 0.2))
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
