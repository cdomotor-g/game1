"""The Cathedral's inside (model id "cathedral-interior"), built to the look sheet's Inside row and tools/organ/README.md.

    blender --background --python tools/blender/build_cathedral_interior.py -- [--out PATH]

A separate model from build_cathedral.py (the exterior, which is not changed): same frame, same plan numbers (imported from it,
not retyped), so the inside fits the outside wall for wall. The door faces glTF +z (Blender -Y); X across, Y along (west front at
y = -14, apse tip at +17). Blender -X is NORTH and +X is SOUTH (facing east, +Y, north is on the left): the bellows room is in the
north-west tower (x -7.0 to -2.6), the transept organ in the south arm (+X).

The exterior's walls are single faces with no thickness, so the inside has its own inner wall faces 0.8 m inside the outer ones
(T = 0.8): nave clear half width 2.7, aisle clear x 3.5 to 6.2, transept y 0.8 to 6.2 and x out to 11.2, west wall face y = -13.2.
The one exception is the north-west tower base, whose walls are 0.5 m (TT) so the bellows room is 3.4 m square (x -6.5 to -3.1,
y -13.5 to -10.1) instead of 2.8 m: the nave side of it is the nave's own face at x = -2.7.

What is in it:
  * a pointed ribbed vault over the nave (springing 6.0, crown 12.5, the roof is 15.5 above it), a ribbed vault over each aisle bay,
    over each transept arm, over the crossing (a cross vault with a round opening up into the lantern) and over the apse; a nave
    arcade of piers and pointed arches; a plain stone floor; the plain stone table at the east end with nothing on it;
  * the great organ in a stone gallery over the west door (floor 6.4 m): dark oak case, two tall pipe towers and flats, front pipes
    laid out by pitch (pipe_great_000 is the longest, bass, at the left edge; 001 the right edge; they rise to the middle), each its
    own named object with a child empty pipe_great_NNN_mouth at its mouth; a console (two manuals, pedalboard) and bench; walkway
    behind the pipes with back ranks;
  * the transept organ in the south arm: a smaller gallery and case of the same make on the arm's east wall, facing west, a stair
    up from the floor, pipe_transept_000 ...;
  * the bellows room: low oak door from the north aisle, three wedge bellows (lid, weights as bellows_lid_0..2), a long pumping lever
    and a spot for the pumper, a board wind trunk up the wall into the gallery, a stair up to the gallery behind the pipes, a lamp;
  * empties seat_great, seat_transept, pumper_bellows; glass seen from inside, colours and places as the exterior (its apse draws come
    from re-running the exterior's own build, so they are the same); no cross, figure or religious sign anywhere.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import build_house as bh  # noqa: E402
import build_cathedral as ex  # noqa: E402
from build_cathedral import (Y_W, Y_E, BW, AW, AISLE_Z, AISLE_TOP, EAVE, RIDGE, TY0, TY1, TX, TRIDGE,  # noqa: E402
                             TOWER_X0, TOWER_X1, TOWER_Y1, Fr, lancet, pair, rose, GLASS, PAL, STONE_BASE, DRESSED_BASE)

rng = bh.rng

# ------------------------------------------------------------------ the fit (all from the exterior's numbers)
T, TT = 0.8, 0.5                                  # wall thickness inside the outer faces; the NW tower base's
NHW = BW - T                                      # nave clear half width 2.7
AX0, AX1 = BW, AW - T                             # aisle clear x 3.5 to 6.2
WY = Y_W + T                                      # west wall face -13.2
TXI, TYI0, TYI1, TCY = TX - T, TY0 + T, TY1 - T, (TY0 + TY1) / 2     # transept: x to 11.2, y 0.8 to 6.2, centre 3.5
RX0, RX1 = -(TOWER_X1 - TT), -(TOWER_X0 + TT)     # bellows room x -6.5 to -3.1
RY0, RY1 = Y_W + TT, TOWER_Y1 - TT                # y -13.5 to -10.1
SP, H = 6.0, 6.2                                  # nave vault springing and rise of its transverse arch
CEIL = 5.7                                        # the bellows room's ceiling
GAL_G, GAL_T = 6.4, 2.6                           # great and transept gallery floors
Z = Vector((0, 0, 1))
UP = Vector((0, 0, 1))

TILES = {"stone": (0, 256, 256, 512), "dressed": (256, 256, 512, 512), "wood": (0, 128, 256, 256),
         "floor": (256, 128, 512, 256), "iron": (0, 0, 256, 128)}
SWATCHES = list(ex.SWATCHES) + [(0.30, 0.19, 0.11),      # 6 leather and rope
                                (1.00, 0.78, 0.40)]      # 7 lamp light
TIN = (0.50, 0.52, 0.56)


# ------------------------------------------------------------------ small builders
def bx(B, tile, c, s, rot=None, **kw):
    return B.box(tile, c, s, rotm=rot, **kw)


def cell(B, ps, want, tile, ref=3.0):
    """A quad (or triangle) with its own random piece of the tile at true scale, facing `want`."""
    ps = [Vector(p) for p in ps]
    keep = []
    for p in ps:
        if not keep or (p - keep[-1]).length > 1e-5:
            keep.append(p)
    if len(keep) > 1 and (keep[0] - keep[-1]).length < 1e-5:
        keep.pop()
    if len(keep) < 3:
        return None
    ps = keep
    if (ps[1] - ps[0]).cross(ps[2] - ps[0]).length < 1e-7:
        return None
    vs = [B.bm.verts.new(p) for p in ps]
    f = B.quad(vs, Vector(want))
    if tile.startswith("sw"):
        B.assign([f], tile)
        return f
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    fw, fh = min(1.0, (ps[1] - ps[0]).length / ref), min(1.0, (ps[-1] - ps[0]).length / ref)
    ou, ov = rng.random() * (1 - fw), rng.random() * (1 - fh)
    nv_ = len(vs)
    corners = ([(0, 0), (1, 0), (1, 1), (0, 1)] if nv_ == 4 else [(0, 0), (1, 0), (0.5, 1)] if nv_ == 3
               else [(0.5 + 0.5 * math.cos(2 * math.pi * i / nv_), 0.5 + 0.5 * math.sin(2 * math.pi * i / nv_)) for i in range(nv_)])
    cm = {v: c for v, c in zip(vs, corners)}
    for l in f.loops:
        cu, cv = cm[l.vert]
        l[B.uv].uv = (u0 + (ou + cu * fw) * (u1 - u0), v0 + (ov + cv * fh) * (v1 - v0))
    f[B.kind] = bh.KIND[tile]
    return f


def surf(B, fn, nu, nv, tile, want, ref=2.4):
    """A grid of cells over fn(s, t) (s, t in 0..1), facing `want` (a vector or a function of the cell centre)."""
    P = [[Vector(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            ps = [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]]
            c = sum(ps, Vector()) / 4
            cell(B, ps, want(c) if callable(want) else want, tile, ref)


class Plane:
    """A wall face: point(u, z) = origin + U*u + Z*z; N points into the room."""
    def __init__(self, origin, u_dir, normal):
        self.O, self.U, self.N = Vector(origin), Vector(u_dir).normalized(), Vector(normal).normalized()

    def pt(self, u, z):
        return self.O + self.U * u + Z * z


def strips(B, tile, P, us, lower, upper, holes=(), ref=3.0, rowh=3.0):
    """The face of a wall between two curves, in columns; `holes` = (u0, u1, z0, z1) rectangles left open."""
    us = sorted(set([round(u, 5) for u in us] + [round(h[k], 5) for h in holes for k in (0, 1)]))
    e = 1e-5
    for a, b in zip(us, us[1:]):
        if b - a < 1e-4:
            continue
        la, lb, ha, hb = lower(a + e), lower(b - e), upper(a + e), upper(b - e)
        spans = [(la, ha, lb, hb)]
        for (h0, h1, z0, z1) in holes:
            if a >= h0 - 1e-6 and b <= h1 + 1e-6:
                spans = []
                if z0 > min(la, lb) + 1e-3:
                    spans.append((la, z0, lb, z0))
                if max(ha, hb) > z1 + 1e-3:
                    spans.append((z1, ha, z1, hb))
        for (l_a, h_a, l_b, h_b) in spans:
            n = max(1, int(math.ceil(max(h_a - l_a, h_b - l_b) / rowh - 1e-6)))
            for r in range(n):
                f0, f1 = r / n, (r + 1) / n
                cell(B, [P.pt(a, l_a + (h_a - l_a) * f0), P.pt(b, l_b + (h_b - l_b) * f0),
                         P.pt(b, l_b + (h_b - l_b) * f1), P.pt(a, l_a + (h_a - l_a) * f1)], P.N, tile, ref)


def ruled(B, tile, A, Bp, want, ref=2.0):
    for i in range(len(A) - 1):
        cell(B, [A[i], A[i + 1], Bp[i + 1], Bp[i]], want, tile, ref)


def rib(B, pts, w=0.26, d=0.28, tile="dressed", closed=False):
    """A moulded stone rib swept along a polyline hung under the vault surface: two sloped sides and a soffit."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    st = []
    for i in range(n):
        a, b = pts[(i + 1) % n if closed else min(i + 1, n - 1)], pts[(i - 1) % n if closed else max(i - 1, 0)]
        tg = (a - b).normalized()
        dn = -(Z - tg * Z.dot(tg))
        if dn.length < 1e-4:
            dn = Vector((0, 0, -1))
        dn.normalize()
        sd = dn.cross(tg).normalized()
        st.append((pts[i] - sd * w / 2, pts[i] - sd * w * 0.3 + dn * d, pts[i] + sd * w * 0.3 + dn * d, pts[i] + sd * w / 2, sd, dn))
    faces = []
    for i in range(n - (0 if closed else 1)):
        a, b = st[i], st[(i + 1) % n]
        for (k0, k1, want) in ((0, 1, -a[4] + a[5] * 0.4), (1, 2, a[5]), (2, 3, a[4] + a[5] * 0.4)):
            f = cell(B, [a[k0], b[k0], b[k1], a[k1]], want, tile, 1.4)
            if f:
                faces.append(f)
    return faces


def boss(B, c, r=0.22):
    C.sphere(B, "dressed", c, (r, r, r * 0.8), seg=6, rings=4, ref=0.8, smooth=False)


def ztp(a, hw, h):
    """Height above springing of a pointed arch of half span hw and rise h, at offset a from its middle."""
    a = min(abs(a), hw)
    d = (h * h - hw * hw) / (2 * hw)
    r = hw + d
    return math.sqrt(max(r * r - (a + d) ** 2, 0.0))


def nave_z(a, t, hw=NHW):
    """The nave-style vault: a pointed transverse arch (a across, t along -1..1) with lunettes up the walls for the windows."""
    lift = 0.3 + 4.0 * (min(abs(a), hw) / hw) ** 3
    return SP + ztp(a, hw, H) + lift * (1 - abs(t) ** 3)


def aisle_z(s, t, hl=1.6, ch=1.15, ar=1.6):
    """Aisle bay vault: s 0 (arcade side) to 1 (outer wall), t -1..1 along the bay."""
    base = 4.4 - 1.2 * s
    bump = math.sin(math.pi * s) ** 0.8 * (0.8 + 0.5 * (1 - t * t))
    l0 = ztp(t * hl, ch, ar) * (1 - s) ** 4
    l1 = (1 - abs(t) ** 3) * s ** 4
    return base + bump + l0 + l1


# ------------------------------------------------------------------ roof limits (nothing may reach the roof)
def roof_at(x, y):
    """Height of the exterior roof sheet over a plan point (the highest of the roofs over it), or None."""
    h = None
    ax, ay = abs(x), y

    def up(v):
        nonlocal h
        h = v if h is None else max(h, v)
    if Y_W - 0.2 <= ay <= Y_E + 0.2 and ax <= BW + 0.35:
        up(RIDGE - ax * (RIDGE - (EAVE - 0.35)) / (BW + 0.35))
    if TY0 - 0.3 <= ay <= TY1 + 0.3 and ax <= TX + 0.2:
        up(TRIDGE - abs(ay - TCY) * (TRIDGE - (EAVE - 0.3)) / (TCY - TY0 + 0.3))
    if BW <= ax <= AW + 0.3 and ((TOWER_Y1 <= ay <= TY0) or (TY1 <= ay <= Y_E)):
        up(AISLE_TOP - (ax - BW) * (AISLE_TOP - (AISLE_Z - 0.05)) / (AW + 0.3 - BW))
    if ay > Y_E:
        rho = math.hypot(x, ay - Y_E)
        if rho <= BW * 1.1:
            up(RIDGE - rho * (RIDGE - (EAVE - 0.3)) / (BW * 1.1))
        elif rho <= AW * 1.04:
            up(AISLE_TOP - (rho - BW) * (AISLE_TOP - (AISLE_Z - 0.05)) / (AW * 1.04 - BW))
    return h


# ------------------------------------------------------------------ the floor and the vault
def floor_rect(B, x0, x1, y0, y1, z=0.0):
    nx, ny = max(1, round((x1 - x0) / 3.0)), max(1, round((y1 - y0) / 3.0))
    for i in range(nx):
        for j in range(ny):
            xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            ya, yb = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            cell(B, [(xa, ya, z), (xb, ya, z), (xb, yb, z), (xa, yb, z)], (0, 0, 1), "floor", 3.0)


def bay_pt(cx, cy, hw, hl, along):
    def P(a, t, z):
        return Vector((cx + a, cy + t * hl, z)) if along == "y" else Vector((cx + t * hl, cy + a, z))
    return P


def nave_bay(B, cx, cy, hw, hl, along="y", ribs=True):
    """One bay of the nave-style vault (the nave, a transept arm): webbing, diagonal, wall and ridge ribs, a boss."""
    P = bay_pt(cx, cy, hw, hl, along)
    f = lambda a, t: P(a, t, nave_z(a, t, hw))
    surf(B, lambda s, t: f(-hw + 2 * hw * s, -1 + 2 * t), 12, 6, "stone", Vector((0, 0, -1)), ref=2.6)
    if ribs:
        n = 12
        rib(B, [f(hw * u, u) for u in np.linspace(-1, 1, n)])
        rib(B, [f(hw * u, -u) for u in np.linspace(-1, 1, n)])
        for sg in (-1, 1):
            rib(B, [f(sg * hw, t) for t in np.linspace(-1, 1, 8)], w=0.2, d=0.2)
        rib(B, [f(0, t) for t in np.linspace(-1, 1, 6)], w=0.2, d=0.2)
        boss(B, P(0, 0, nave_z(0, 0, hw) - 0.1))


def trans_rib(B, c, hw, along):
    """The pointed transverse arch rib at a bay boundary: `c` is the boundary's coordinate (y when along is 'y')."""
    pts = []
    for a in np.linspace(-hw, hw, 14):
        z = SP + ztp(a, hw, H)
        pts.append(Vector((a, c, z)) if along == "y" else Vector((c, TCY + a, z)))
    rib(B, pts, w=0.32, d=0.34)


def aisle_bay(B, sx, ya, yb):
    hl = (yb - ya) / 2
    yc = (ya + yb) / 2
    f = lambda s, t: Vector((sx * (AX0 + (AX1 - AX0) * s), yc + t * hl, aisle_z(s, t, hl)))
    surf(B, lambda s, t: f(s, -1 + 2 * t), 6, 6, "stone", Vector((0, 0, -1)), ref=2.4)
    rib(B, [f(s, -1) for s in np.linspace(0, 1, 7)], w=0.24, d=0.24)
    rib(B, [f(s, 1) for s in np.linspace(0, 1, 7)], w=0.24, d=0.24)
    rib(B, [f(s, -1 + 2 * s) for s in np.linspace(0, 1, 7)], w=0.2, d=0.2)
    rib(B, [f(s, 1 - 2 * s) for s in np.linspace(0, 1, 7)], w=0.2, d=0.2)
    boss(B, f(0.5, 0) + Vector((0, 0, -0.08)), 0.17)


CROSS_R = 1.25


def cross_z(x, y):
    yy = y - TCY
    z = SP + min(ztp(x, NHW, H), ztp(yy, NHW, H))
    return z + 0.9 * max(0.0, 1 - (math.hypot(x, yy) / 3.82) ** 2)


def crossing(B):
    n = 14
    for i in range(n):
        for j in range(n):
            xs = [-NHW + 2 * NHW * k / n for k in (i, i + 1)]
            ys = [TCY - NHW + 2 * NHW * k / n for k in (j, j + 1)]
            pts = [(xs[0], ys[0]), (xs[1], ys[0]), (xs[1], ys[1]), (xs[0], ys[1])]
            if all(math.hypot(px, py - TCY) < CROSS_R + 0.05 for px, py in pts):
                continue
            cell(B, [(px, py, cross_z(px, py)) for px, py in pts], (0, 0, -1), "stone", 2.6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            rib(B, [Vector((sx * u, TCY + sy * u, cross_z(sx * u, TCY + sy * u))) for u in np.linspace(NHW, CROSS_R / math.sqrt(2), 10)])
    ring = [Vector((CROSS_R * math.cos(a), TCY + CROSS_R * math.sin(a), cross_z(CROSS_R * math.cos(a), TCY + CROSS_R * math.sin(a)))) for a in np.linspace(0, 2 * math.pi, 17)[:-1]]
    rib(B, ring, w=0.3, d=0.3, closed=True)
    for a in np.linspace(-NHW, NHW, 12):
        pass
    # the lantern's shaft: four plain faces up to a flat lid
    z0, z1, hw = cross_z(CROSS_R, TCY) - 0.2, 19.0, 1.35
    cs = [(-hw, TCY - hw), (hw, TCY - hw), (hw, TCY + hw), (-hw, TCY + hw)]
    for i in range(4):
        a, b = cs[i], cs[(i + 1) % 4]
        mid = Vector(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0)) - Vector((0, TCY, 0))
        P = Plane((a[0], a[1], 0), (b[0] - a[0], b[1] - a[1], 0), -mid)
        strips(B, "stone", P, [0, 2 * hw], lambda u: z0, lambda u: z1, rowh=3.2)
    cell(B, [(-hw, TCY - hw, z1), (hw, TCY - hw, z1), (hw, TCY + hw, z1), (-hw, TCY + hw, z1)], (0, 0, -1), "dressed", 3.0)
    for i in range(4):                                  # the lantern's open arches seen from within: lamp-light
        a, b = Vector(cs[i]), Vector(cs[(i + 1) % 4])
        mid = (a + b) / 2
        n = (Vector((0, TCY)) - mid)
        fr = Fr((mid.x, mid.y, 0), (n.x, n.y, 0))
        for u in (-0.6, 0.6):
            for (poly) in ([(u - 0.25, 15.2), (u + 0.25, 15.2), (u + 0.25, 17.2), (u - 0.25, 17.2)], [(u - 0.25, 17.2), (u + 0.25, 17.2), (u, 18.3)]):
                fr.poly(B, "sw7", poly, 0.05)


def apse(B):
    ups = [(NHW * math.sin(-math.pi / 2 + math.pi * k / 6), Y_E + NHW * math.cos(-math.pi / 2 + math.pi * k / 6)) for k in range(7)]
    for k in range(6):
        pa, pb = ups[k], ups[k + 1]
        L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        mid = Vector(((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, 0))
        P = Plane((pa[0], pa[1], 0), (pb[0] - pa[0], pb[1] - pa[1], 0), Vector((0, Y_E, 0)) - mid)
        strips(B, "stone", P, np.linspace(0, L, 9), lambda u: 0.0, lambda u: nave_z(NHW, 2 * u / L - 1))
        # the vault cells of this wedge: rho from the wall to the middle, angle across
        phi0, phi1 = -math.pi / 2 + math.pi * k / 6, -math.pi / 2 + math.pi * (k + 1) / 6

        def f(s, t, phi0=phi0, phi1=phi1):
            rho = NHW * (1 - s)
            phi = phi0 + (phi1 - phi0) * (t + 1) / 2
            return Vector((rho * math.sin(phi), Y_E + rho * math.cos(phi), nave_z(rho, t)))
        surf(B, lambda s, t: f(s, -1 + 2 * t), 6, 5, "stone", Vector((0, 0, -1)), ref=2.4)
    for k in range(7):
        rib(B, [Vector((NHW * (1 - s) * math.sin(-math.pi / 2 + math.pi * k / 6), Y_E + NHW * (1 - s) * math.cos(-math.pi / 2 + math.pi * k / 6),
                        nave_z(NHW * (1 - s), 1 if k in (0, 6) else 1))) for s in np.linspace(0, 0.97, 9)])
    boss(B, Vector((0, Y_E, nave_z(0, 0) - 0.1)), 0.26)
    # the plain stone table, nothing on it
    bx(B, "dressed", (0, Y_E + 0.4, 0.55), (1.7, 0.8, 0.14), bevel=0.02, ref=(1.7, 0.8))
    for sx in (-0.65, 0.65):
        bx(B, "dressed", (sx, Y_E + 0.4, 0.24), (0.3, 0.6, 0.48), bevel=0.02, ref=0.6)


# ------------------------------------------------------------------ walls, piers, arcades
def pier(B, x, y, sx=0.8, sy=0.9, z=4.4):
    bx(B, "dressed", (x, y, z / 2), (sx, sy, z), bevel=0.02, orient="long", ref=(1.4, 1.4))
    bx(B, "dressed", (x, y, 0.17), (sx + 0.1, sy + 0.1, 0.34), ref=0.8)
    bx(B, "dressed", (x, y, z - 0.11), (sx + 0.12, sy + 0.12, 0.22), ref=0.8)


def shaft(B, x, y, z1, w=0.32):
    bx(B, "dressed", (x, y, z1 / 2 - 0.1), (w, w, z1 - 0.2), bevel=0.015, orient="long", ref=(1.0, 1.0))
    bx(B, "dressed", (x, y, z1 - 0.12), (w + 0.12, w + 0.12, 0.24), ref=0.6)
    bx(B, "dressed", (x, y, 0.1), (w + 0.1, w + 0.1, 0.2), ref=0.6)


ARC_BAYS = [(-9.15, -6.85, 1.6), (-5.95, -3.65, 1.6), (-2.75, -0.45, 1.6), (7.45, 9.55, 1.5)]       # (clear y0, y1, half bay)
ARC_PIERS = [(-10.05, -9.15), (-6.85, -5.95), (-3.65, -2.75), (-0.45, 0.8), (6.2, 7.45), (9.55, 10.45)]
ARC_RISE = 1.6


def arc_lower(y):
    for (a, b, hl) in ARC_BAYS:
        if a < y < b:
            return 4.4 + ztp(y - (a + b) / 2, (b - a) / 2, ARC_RISE)
    return 4.4


NAVE_BAYS = [(-11.4, 1.8), (-8.0, 1.6), (-4.8, 1.6), (-1.6, 1.6), (8.5, 1.5)]
PIER_Y = (-9.6, -6.4, -3.2, 0.0, 7.0, 10.0)


def nave_up(y):
    for (cy, hl) in NAVE_BAYS:
        if cy - hl - 1e-6 <= y <= cy + hl + 1e-6:
            return nave_z(NHW, (y - cy) / hl)
    return SP


def arcade(B, sx):
    """The nave arcade on one side: piers, pointed arches, the clerestory wall above, faces to the nave and to the aisle."""
    for (a, b) in ARC_PIERS:
        pier(B, sx * 3.1, (a + b) / 2, 0.8, b - a, 4.4)
    for y in PIER_Y:
        shaft(B, sx * (NHW - 0.16), y, SP)
    for (y0, y1) in ((-9.6, 0.8), (6.2, 10.0)):
        us = list(np.linspace(y0, y1, 12))
        for (a, b, hl) in ARC_BAYS:
            us += [u for u in np.linspace(a, b, 8) if y0 <= u <= y1]
        low = lambda y: arc_lower(y) if (y < 0 or y > 7.0) else 4.4
        Pn = Plane((sx * NHW, 0, 0), (0, 1, 0), (-sx, 0, 0))
        strips(B, "stone", Pn, us, low, lambda y: max(nave_up(y), low(y) + 0.01))
        Pa = Plane((sx * AX0, 0, 0), (0, 1, 0), (sx, 0, 0))
        strips(B, "stone", Pa, us, low, lambda y: 6.3)
    for (a, b, hl) in ARC_BAYS:                         # soffit of each arch
        ys = np.linspace(a, b, 10)
        A = [Vector((sx * NHW, y, arc_lower(y))) for y in ys]
        Bp = [Vector((sx * AX0, y, arc_lower(y))) for y in ys]
        ruled(B, "dressed", A, Bp, Vector((0, 0, -1)))
        rib(B, [Vector((sx * (NHW + 0.01), y, arc_lower(y))) for y in ys], w=0.3, d=0.3)
        rib(B, [Vector((sx * (AX0 - 0.01), y, arc_lower(y))) for y in ys], w=0.3, d=0.3)


def aisle_walls(B, sx):
    for (ya, yb) in ((-9.6, 0.0), (7.0, 10.0)):
        hl = (yb - ya) / 2
        yc = (ya + yb) / 2
        P = Plane((sx * AX1, 0, 0), (0, 1, 0), (-sx, 0, 0))
        strips(B, "stone", P, np.linspace(ya, yb, 9), lambda y: 0.0, lambda y: aisle_z(1, (y - yc) / hl, hl), rowh=3.0)
    # the aisle's end walls (the towers' south walls, the transept's walls, the apse side) from floor to the vault's end profile
    for y, face, hole in ((-9.6, 1, None), (0.0, -1, None), (7.0, 1, None), (10.0, -1, None)):
        P = Plane((0, y, 0), (1, 0, 0), (0, face, 0))
        xs = [sx * v for v in np.linspace(AX0, AX1, 6)]
        us = sorted(xs)
        holes = []
        if y == -9.6 and sx < 0:
            holes = [(-4.6, -3.7, 0.0, 1.75)]
        strips(B, "stone", P, us, lambda x: 0.0, lambda x: aisle_z((abs(x) - AX0) / (AX1 - AX0), -1 if face == 1 else 1), holes=holes, rowh=3.0)


def transept_walls(B):
    for sx in (-1, 1):
        # the arm's end wall
        P = Plane((sx * TXI, 0, 0), (0, 1, 0), (-sx, 0, 0))
        strips(B, "stone", P, np.linspace(TYI0, TYI1, 14), lambda y: 0.0, lambda y: SP + ztp(y - TCY, NHW, H))
        # its two long walls
        for (y, face) in ((TYI0, 1), (TYI1, -1)):
            P = Plane((0, y, 0), (1, 0, 0), (0, face, 0))
            xs = [3.15, 3.5] + list(np.linspace(3.6, TXI, 20))
            bay = lambda x: (NHW + 2.125) if x < NHW + 4.25 else (NHW + 6.375)
            strips(B, "stone", P, [sx * v for v in xs], lambda x: 4.4 if abs(x) < 3.5 else 0.0,
                   lambda x: nave_z(NHW, (abs(x) - bay(abs(x))) / 2.125))
    # the crossing's four corner piers
    for sx in (-1, 1):
        for y in (TYI0, TYI1):
            pier(B, sx * NHW, y, 0.9, 0.9, SP)
            bx(B, "dressed", (sx * NHW, y, SP - 0.11), (1.02, 1.02, 0.22), ref=0.8)


def vault_all(B):
    # nave bays: (centre y, half span, half length)
    for (cy, hl) in ((-11.4, 1.8), (-8.0, 1.6), (-4.8, 1.6), (-1.6, 1.6), (8.5, 1.5)):
        nave_bay(B, 0, cy, NHW, hl)
    for c in (-9.6, -6.4, -3.2, 0.0, 7.0, 10.0):
        trans_rib(B, c, NHW, "y")
    for (y0, y1) in ((0.0, 0.8), (6.2, 7.0)):              # the thick walls the crossing's arches pass through: their soffits
        xs = np.linspace(-NHW, NHW, 14)
        ruled(B, "dressed", [Vector((x, y0, SP + ztp(x, NHW, H))) for x in xs], [Vector((x, y1, SP + ztp(x, NHW, H))) for x in xs], Vector((0, 0, -1)))
    trans_rib(B, 0.8, NHW, "y")
    trans_rib(B, 6.2, NHW, "y")
    for sx in (-1, 1):
        for cx in (sx * (NHW + 2.125), sx * (NHW + 6.375)):
            nave_bay(B, cx, TCY, NHW, 2.125, along="x")
        for c in (sx * NHW, sx * (NHW + 4.25)):
            trans_rib(B, c, NHW, "x")
        for (ya, yb) in ((-9.6, -6.4), (-6.4, -3.2), (-3.2, 0.0), (7.0, 10.0)):
            aisle_bay(B, sx, ya, yb)
    crossing(B)
    apse(B)
    # the west bay's end rib and the west door's wall are in west_end()


# ------------------------------------------------------------------ the west end: wall, door, gallery
def west_end(B):
    P = Plane((0, WY, 0), (1, 0, 0), (0, 1, 0))
    door = lambda x: (3.5 + ztp(x, 1.4, 1.9)) if abs(x) < 1.4 else 0.0
    xs = list(np.linspace(-NHW, NHW, 28)) + [-1.4, 1.4]
    strips(B, "stone", P, xs, door, lambda x: SP + ztp(x, NHW, H) if abs(x) <= NHW else SP)
    rib(B, [Vector((a, WY + 0.02, SP + ztp(a, NHW, H))) for a in np.linspace(-NHW, NHW, 14)], w=0.3, d=0.3)
    # the door: jambs and arch soffit through the wall, two oak leaves with iron straps
    xa = np.linspace(-1.4, 1.4, 14)
    A = [Vector((x, WY, 3.5 + ztp(x, 1.4, 1.9))) for x in xa]
    Bp = [Vector((x, WY - T, 3.5 + ztp(x, 1.4, 1.9))) for x in xa]
    ruled(B, "dressed", A, Bp, Vector((0, 0, -1)))
    for s in (-1, 1):
        cell(B, [(s * 1.4, WY, 0), (s * 1.4, WY - T, 0), (s * 1.4, WY - T, 3.5), (s * 1.4, WY, 3.5)], (-s, 0, 0), "dressed")
    for s in (-1, 1):
        bx(B, "wood", (s * 0.7, WY - 0.4, 1.75), (1.38, 0.12, 3.5), bevel=0.01, orient="long", ref=1.4)
        for zz in (0.8, 1.9, 3.0):
            bx(B, "iron", (s * 0.7 + s * 0.04, WY - 0.33, zz), (1.2, 0.03, 0.1), ref=0.8)
    cell(B, [(-1.4, WY - 0.4, 3.5), (1.4, WY - 0.4, 3.5), (0, WY - 0.4, 5.4)], (0, 1, 0), "wood", 3.0)
    bx(B, "iron", (0, WY - 0.3, 1.6), (0.05, 0.05, 0.3), ref=0.3)
    # the gallery: a stone slab over the door carried on a pointed arch from wall to wall
    bx(B, "dressed", (0, (WY + (-9.7)) / 2, (6.0 + 6.4) / 2), (2 * NHW, -9.7 - WY, 0.4), ref=(3.0, 3.0))
    Pf = Plane((0, -9.7, 0), (1, 0, 0), (0, 1, 0))
    arch = lambda x: 4.6 + ztp(x, NHW, 1.4)
    strips(B, "stone", Pf, np.linspace(-NHW, NHW, 14), arch, lambda x: 6.0)
    A = [Vector((x, -10.1, arch(x))) for x in np.linspace(-NHW, NHW, 14)]
    Bp = [Vector((x, -9.7, arch(x))) for x in np.linspace(-NHW, NHW, 14)]
    ruled(B, "dressed", A, Bp, Vector((0, 0, -1)))
    rib(B, [Vector((x, -9.69, arch(x))) for x in np.linspace(-NHW, NHW, 14)], w=0.3, d=0.3)
    cell(B, [(-NHW, WY, 6.0), (NHW, WY, 6.0), (NHW, -10.1, 6.0), (-NHW, -10.1, 6.0)], (0, 0, -1), "stone", 3.0)
    # the balustrade: a plain stone parapet with a flat capping
    bx(B, "dressed", (0, -9.8, 6.4 + 0.45), (2 * NHW, 0.22, 0.9), bevel=0.02, ref=(3.0, 1.0))
    bx(B, "dressed", (0, -9.8, 6.4 + 0.96), (2 * NHW + 0.1, 0.34, 0.1), ref=(3.0, 0.4))
    # the south tower's east wall is a plain face; the north one has the opening to the stair
    for sx in (-1, 1):
        P = Plane((sx * NHW, 0, 0), (0, 1, 0), (-sx, 0, 0))
        holes = [(-12.9, -12.1, 6.4, 8.2)] if sx < 0 else []
        strips(B, "stone", P, list(np.linspace(WY, -9.6, 12)), lambda y: 0.0, lambda y: nave_z(NHW, (y + 11.4) / 1.8), holes=holes)
        if sx < 0:
            for (a, b) in ((-12.9, -12.1),):
                bx(B, "dressed", (sx * (NHW + 0.2), (a + b) / 2, 8.3), (0.5, b - a + 0.3, 0.2), ref=0.8)
    # floor
    floor_rect(B, -NHW, NHW, WY, -9.6)


# ------------------------------------------------------------------ organs
def pipe_obj(name, pos, L, r, front, mouth_up=True):
    """One front pipe as its own mesh object: a tapering tin tube on a cone foot, a dark mouth on its front, a cap."""
    bm = bmesh.new()
    col = bm.loops.layers.float_color.new("Color")
    uv = bm.loops.layers.uv.new("UVMap")
    n = 8
    foot = 0.2 * L
    fd = Vector(front)
    sd = Vector((-fd.y, fd.x, 0))

    def ring(z, rad, ph=0.0):
        return [bm.verts.new(sd * math.cos(2 * math.pi * i / n + ph) * rad + fd * math.sin(2 * math.pi * i / n + ph) * rad + Vector((0, 0, z))) for i in range(n)]
    r0, r1, r2 = ring(0.0, r * 0.28), ring(foot, r), ring(L, r * 0.93)
    faces = []

    def band(a, b, want_out=True):
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new([a[i], a[j], b[j], b[i]])
            faces.append(f)
    band(r0, r1)
    band(r1, r2)
    cap = bm.faces.new(r2[::-1])
    faces.append(cap)
    # make every face point outward
    for f in faces:
        c = f.calc_center_median()
        if Vector((f.normal.x, f.normal.y, 0)).dot(Vector((c.x, c.y, 0))) < -1e-9 or (f is cap and f.normal.z < 0):
            f.normal_flip()
    mz = foot + 0.04 * L + r * 0.4
    mw, mh = r * 0.62, r * 0.7
    mq = [bm.verts.new(sd * (-mw) + fd * (r * 0.97) + Vector((0, 0, mz))), bm.verts.new(sd * mw + fd * (r * 0.97) + Vector((0, 0, mz))),
          bm.verts.new(sd * mw + fd * (r * 0.97) + Vector((0, 0, mz + mh))), bm.verts.new(sd * (-mw) + fd * (r * 0.97) + Vector((0, 0, mz + mh)))]
    mf = bm.faces.new(mq)
    if mf.normal.dot(fd) < 0:
        mf.normal_flip()
    for f in bm.faces:
        for l in f.loops:
            z = l.vert.co.z
            k = 0.88 + 0.12 * (z / L)
            l[col] = (TIN[0] * k, TIN[1] * k, TIN[2] * k, 1.0)
            l[uv].uv = (0.5, 0.5)
    for l in mf.loops:
        l[col] = (0.04, 0.035, 0.03, 1.0)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    mouth = Vector(pos) + Vector((0, 0, mz + mh / 2)) + fd * r
    return {"name": name, "bm": bm, "loc": Vector(pos), "mouth": mouth}


def back_pipes(pipes, name):
    """Plain six-sided tubes, one mesh for a whole rank group (they are only seen from behind and above)."""
    bm = bmesh.new()
    col = bm.loops.layers.float_color.new("Color")
    uv = bm.loops.layers.uv.new("UVMap")
    for (x, y, z0, L, r) in pipes:
        n = 6
        r0 = [bm.verts.new((x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z0)) for i in range(n)]
        r1 = [bm.verts.new((x + r * 0.95 * math.cos(2 * math.pi * i / n), y + r * 0.95 * math.sin(2 * math.pi * i / n), z0 + L)) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
            c = f.calc_center_median()
            if (Vector((f.normal.x, f.normal.y, 0))).dot(Vector((c.x - x, c.y - y, 0))) < 0:
                f.normal_flip()
    for f in bm.faces:
        for l in f.loops:
            k = 0.7 + 0.2 * ((l.vert.co.z - 6.0) % 1.0)
            l[col] = (TIN[0] * 0.75, TIN[1] * 0.75, TIN[2] * 0.75, 1.0)
            l[uv].uv = (0.5, 0.5)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    return {"name": name, "bm": bm, "loc": Vector((0, 0, 0)), "mouth": None}


def console(B, cx, y, z, face):
    """A console: two manuals (pale keys) and stop jambs, a music desk, a pedalboard, a bench. `face` is the way the organist looks along y."""
    f = face
    bx(B, "wood", (cx, y, z + 0.5), (1.3, 0.55, 1.0), bevel=0.02, ref=(1.3, 1.0))
    for k, dz in enumerate((0.0, 0.1)):
        bx(B, "dressed", (cx, y - f * (0.4 + 0.1 * k), z + 0.78 + dz), (0.95, 0.22, 0.05), ref=(1.0, 0.2))
        bx(B, "iron", (cx, y - f * (0.29 + 0.1 * k), z + 0.76 + dz), (0.95, 0.03, 0.04), ref=0.4)
    for s in (-1, 1):
        bx(B, "wood", (cx + s * 0.55, y - f * 0.2, z + 0.9), (0.22, 0.6, 0.26), ref=(0.6, 0.6))
        for r in range(3):
            bx(B, "dressed", (cx + s * 0.55, y - f * 0.52, z + 0.82 + r * 0.07), (0.07, 0.04, 0.04), ref=0.2)
    bx(B, "wood", (cx, y + f * 0.1, z + 1.2), (0.7, 0.06, 0.34), rot=Matrix.Rotation(-f * 0.25, 3, "X"), ref=(0.7, 0.3))
    bx(B, "wood", (cx, y - f * 0.62, z + 0.12), (0.9, 0.7, 0.08), rot=Matrix.Rotation(f * 0.12, 3, "X"), ref=(0.9, 0.7))
    for i in range(7):
        bx(B, "dressed", (cx - 0.36 + i * 0.12, y - f * 0.62, z + 0.18), (0.07, 0.6, 0.05), ref=0.3)
    by = y - f * 1.05
    bx(B, "wood", (cx, by, z + 0.46), (0.95, 0.4, 0.08), bevel=0.01, ref=(1.0, 0.4))
    for s in (-1, 1):
        bx(B, "wood", (cx + s * 0.4, by, z + 0.22), (0.08, 0.34, 0.44), ref=0.4)
    return Vector((cx, by, z + 0.5))


def great_organ(B, pipes, backs, markers):
    hw = 2.4
    y_back, y_front = -12.35, -11.15
    z_sill = GAL_G
    foot = z_sill + 0.5
    N = 32
    Lmax = 3.6
    towers_k = [(2.3 - 0.2 * k) for k in range(5)]
    flats_k = [(1.3 - 0.12 * m) for m in range(11)]
    offs = towers_k + flats_k
    for i in range(N):
        k = i // 2
        side = -1 if i % 2 == 0 else 1
        off = offs[k]
        L = Lmax * 2 ** (-i / 16.0)
        r = min(0.02 + 0.0165 * L, 0.085 if k < 5 else 0.052)
        y = -11.1 if k < 5 else -11.3
        nm = "pipe_great_%03d" % i
        p = pipe_obj(nm, (side * off, y, foot), L, r, (0, 1, 0))
        pipes.append(p)
    # back ranks (taller behind the towers, low behind the flats)
    bk = []
    for rank, y in enumerate((-11.6, -12.05)):
        for s in (-1, 1):
            for j in range(8):
                x = s * (2.3 - 0.115 * j)
                bk.append((x, y, foot, (3.7 - 0.09 * j) - 0.15 * rank, 0.06))
        for j in range(10):
            bk.append(((j - 4.5) * 0.24, y, foot, 1.9 - 0.02 * j + 0.1 * rank, 0.055))
    backs.append(back_pipes(bk, "back_pipes_great"))
    cx = 0
    # the case, built by hand to the numbers above
    bx(B, "wood", (cx, (y_back + y_front) / 2, z_sill + 0.25), (2 * hw, y_front - y_back, 0.5), bevel=0.02, ref=(2.4, 1.2))
    ym = (y_back + y_front) / 2
    for s in (-1, 1):                                    # a tower is a frame: two side boards, a floor, a hood; open behind, so the pipes show
        tx = s * (hw - 0.55)
        for sx in (-0.52, 0.52):
            bx(B, "wood", (tx + sx, ym, 8.7), (0.08, y_front - y_back, 4.0), bevel=0.01, ref=(1.2, 3.0))
        bx(B, "wood", (tx, y_front - 0.04, 10.62), (1.12, 0.1, 0.16), ref=(1.2, 0.2))
        bx(B, "wood", (tx, ym, 10.62), (1.12, y_front - y_back, 0.1), ref=(1.2, 1.2))
        C.frustum(B, "wood", (tx, ym, 10.67), (tx, ym, 11.12), 0.62, 0.03, n=4, caps=(False, False), ref=0.8, rot=math.pi / 4)
        C.sphere(B, "wood", (tx, ym, 11.15), (0.07, 0.07, 0.07), seg=6, rings=4, ref=0.3)
    bx(B, "wood", (cx, y_front - 0.12, 8.28), (2 * hw - 2.2, 0.16, 0.1), ref=(2.0, 0.3))
    bx(B, "wood", (cx, y_front - 0.04, z_sill + 0.52), (2 * hw, 0.08, 0.1), ref=(2.4, 0.2))
    # console and bench
    seat = console(B, 0.0, -10.55, GAL_G, -1)
    markers.append(("seat_great", (seat.x, seat.y + 0.25, GAL_G + 0.5)))
    # the wind trunk's last run along the walkway into the chest
    bx(B, "wood", (-2.0, -13.05, 7.1), (1.7, 0.35, 0.34), ref=(1.0, 0.35))
    bx(B, "wood", (-1.75, -12.75, 6.9), (0.35, 0.7, 0.35), ref=(0.35, 0.7))


def transept_organ(B, pipes, backs, markers):
    cxo, hw = 4.95, 1.78
    y_back, y_front = TYI1, TYI1 - 1.2
    sill = GAL_T
    foot = sill + 0.5
    # gallery floor, parapet, supports, stair
    gx0, gx1, gy0, gy1 = cxo - hw - 0.1, 6.8, 3.4, TYI1
    bx(B, "dressed", ((gx0 + gx1) / 2, (gy0 + gy1) / 2, GAL_T - 0.2), (gx1 - gx0, gy1 - gy0, 0.4), ref=(3.0, 3.0))
    for (px, py) in ((gx0 + 0.25, gy0 + 0.25), (gx1 - 0.25, gy0 + 0.25), ((gx0 + gx1) / 2, gy0 + 0.25)):
        bx(B, "dressed", (px, py, (GAL_T - 0.4) / 2), (0.4, 0.4, GAL_T - 0.4), bevel=0.015, orient="long", ref=(1.0, 1.0))
    bx(B, "dressed", ((gx0 + gx1) / 2, gy0 + 0.1, GAL_T + 0.45), (gx1 - gx0, 0.2, 0.9), bevel=0.02, ref=(3.0, 1.0))
    bx(B, "dressed", ((gx0 + gx1) / 2, gy0 + 0.1, GAL_T + 0.95), (gx1 - gx0 + 0.1, 0.32, 0.1), ref=(3.0, 0.4))
    nst = 13
    rise, run = GAL_T / nst, 3.4 / nst
    for k in range(nst):                                  # the stair runs west along the arm's east wall, up to the gallery
        xk = gx1 + 3.4 - run * (k + 0.5)
        bx(B, "dressed", (xk, TYI1 - 0.5, rise * (k + 1) / 2), (run, 0.9, rise * (k + 1)), ref=(1.0, 0.9), bevel=0.01)
    # pipes: 20 by pitch, longest at the sides, facing west (-y)
    towers_k = [1.65 - 0.16 * k for k in range(4)]
    flats_k = [0.95 - 0.16 * m for m in range(6)]
    offs = towers_k + flats_k
    for i in range(20):
        k = i // 2
        side = -1 if i % 2 == 0 else 1
        L = 2.6 * 2 ** (-i / 12.0)
        r = min(0.02 + 0.02 * L, 0.065 if k < 4 else 0.05)
        pipes.append(pipe_obj("pipe_transept_%03d" % i, (cxo + side * offs[k], y_front + 0.1, foot), L, r, (0, -1, 0)))
    bk = []
    for rank, y in enumerate((y_front + 0.45, y_front + 0.85)):
        for s in (-1, 1):
            for j in range(6):
                bk.append((cxo + s * (1.65 - 0.12 * j), y, foot, 2.7 - 0.12 * j, 0.05))
        for j in range(7):
            bk.append((cxo + (j - 3) * 0.2, y, foot, 1.3, 0.05))
    backs.append(back_pipes(bk, "back_pipes_transept"))
    cy = (y_back + y_front) / 2
    bx(B, "wood", (cxo, cy, sill + 0.25), (2 * hw, y_back - y_front, 0.5), bevel=0.02, ref=(2.0, 1.0))
    for s in (-1, 1):
        tx = cxo + s * (hw - 0.4)
        for sx in (-0.38, 0.38):
            bx(B, "wood", (tx + sx, cy, sill + 2.1), (0.07, y_back - y_front, 3.2), bevel=0.01, ref=(1.0, 3.0))
        bx(B, "wood", (tx, cy, sill + 3.7), (0.82, y_back - y_front, 0.09), ref=(0.8, 1.0))
        C.frustum(B, "wood", (tx, cy, sill + 3.74), (tx, cy, sill + 4.05), 0.45, 0.025, n=4, caps=(False, False), ref=0.6, rot=math.pi / 4)
        C.sphere(B, "wood", (tx, cy, sill + 4.07), (0.055, 0.055, 0.055), seg=6, rings=4, ref=0.3)
        bx(B, "wood", (tx, y_front + 0.03, sill + 3.62), (0.82, 0.08, 0.1), ref=(0.8, 0.2))
    bx(B, "wood", (cxo, y_front + 0.1, sill + 1.2), (2 * hw - 1.4, 0.14, 0.09), ref=(2.0, 0.3))
    bx(B, "wood", (cxo, y_front + 0.03, sill + 0.52), (2 * hw, 0.08, 0.1), ref=(2.0, 0.2))
    seat = console(B, cxo, y_front - 0.45, sill, -1)
    markers.append(("seat_transept", (seat.x, seat.y + 0.2, sill + 0.5)))


# ------------------------------------------------------------------ the bellows room
LAMP = Vector((-3.55, -12.2, 2.4))


def bellows_room(B, parts, markers):
    cx, cy = (RX0 + RX1) / 2, (RY0 + RY1) / 2
    # the room's faces (the walls look in); the nave side is the nave's own wall (done in west_end)
    PN = Plane((RX0, 0, 0), (0, 1, 0), (1, 0, 0))
    strips(B, "stone", PN, np.linspace(RY0, RY1, 8), lambda y: 0.0, lambda y: CEIL, rowh=3.0)
    PW = Plane((0, RY0, 0), (1, 0, 0), (0, 1, 0))
    strips(B, "stone", PW, np.linspace(RX0, RX1, 8), lambda x: 0.0, lambda x: CEIL, rowh=3.0)
    PE = Plane((RX1, 0, 0), (0, 1, 0), (-1, 0, 0))
    strips(B, "stone", PE, np.linspace(RY0, RY1, 8), lambda y: 0.0, lambda y: CEIL, rowh=3.0)
    PS = Plane((0, RY1, 0), (1, 0, 0), (0, -1, 0))
    strips(B, "stone", PS, np.linspace(RX0, RX1, 8), lambda x: 0.0, lambda x: CEIL, holes=[(-4.6, -3.7, 0.0, 1.75)], rowh=3.0)
    floor_rect(B, RX0, RX1, RY0, RY1, 0.0)
    # ceiling: an L, leaving the stair's round well in the north-east corner
    cell(B, [(RX0, RY0, CEIL), (-4.7, RY0, CEIL), (-4.7, RY1, CEIL), (RX0, RY1, CEIL)], (0, 0, -1), "stone", 3.0)
    cell(B, [(-4.7, -11.9, CEIL), (RX1, -11.9, CEIL), (RX1, RY1, CEIL), (-4.7, RY1, CEIL)], (0, 0, -1), "stone", 3.0)
    # the aisle side of the south wall, with its low oak door
    P = Plane((0, TOWER_Y1, 0), (1, 0, 0), (0, 1, 0))
    # (done in aisle_walls: the hole is there; fill the door and its frame here)
    dx = -4.15
    bx(B, "dressed", (dx, TOWER_Y1 - 0.25, 1.85), (1.3, 0.5, 0.2), ref=(1.3, 0.4))
    for s in (-1, 1):
        bx(B, "dressed", (dx + s * 0.55, TOWER_Y1 - 0.25, 0.9), (0.2, 0.5, 1.8), ref=(0.4, 1.0))
    bx(B, "wood", (dx, TOWER_Y1 - 0.18, 0.88), (0.9, 0.1, 1.75), bevel=0.01, orient="long", ref=(0.9, 1.75))
    for zz in (0.35, 1.4):
        bx(B, "iron", (dx, TOWER_Y1 - 0.11, zz), (0.9, 0.03, 0.1), ref=0.8)
    bx(B, "iron", (dx + 0.3, TOWER_Y1 - 0.1, 0.95), (0.05, 0.04, 0.2), ref=0.3)
    # the spiral stair in the north-east corner, round a newel, up to the gallery: 21 treads
    sc = Vector((-3.9, -12.7))
    nt = 21
    rise = GAL_G / nt
    bx(B, "dressed", (sc.x, sc.y, (GAL_G + 0.3) / 2), (0.34, 0.34, GAL_G + 0.3), bevel=0.02, orient="long", ref=(1.0, 1.0))
    for k in range(nt):
        ang = math.radians(90 + 31.5 * k)                   # starts toward the door, ends facing the gallery (+x)
        c = sc + Vector((math.cos(ang), math.sin(ang))) * 0.5
        bx(B, "wood", (c.x, c.y, rise * (k + 1) - 0.05), (0.7, 0.42, 0.1), rot=Matrix.Rotation(ang, 3, "Z"), ref=(0.7, 0.4))
    # the well the stair climbs in, above the ceiling: a drum with the doorway to the gallery left open on its east side
    nd, rd = 12, 0.95
    for i in range(nd):
        a0, a1 = math.radians(30 * i - 30), math.radians(30 * i)
        p0 = Vector((sc.x + rd * math.cos(a0), sc.y + rd * math.sin(a0), 0))
        p1 = Vector((sc.x + rd * math.cos(a1), sc.y + rd * math.sin(a1), 0))
        zs = [(CEIL - 0.1, 8.4)] if i not in (0, 1) else [(CEIL - 0.1, 6.4), (8.2, 8.4)]
        for (za, zb) in zs:
            cell(B, [(p0.x, p0.y, za), (p1.x, p1.y, za), (p1.x, p1.y, zb), (p0.x, p0.y, zb)], (sc.x - (p0.x + p1.x) / 2, sc.y - (p0.y + p1.y) / 2, 0), "stone", 3.0)
    cell(B, [(sc.x + rd * math.cos(math.radians(30 * i)), sc.y + rd * math.sin(math.radians(30 * i)), 8.4) for i in range(nd)], (0, 0, -1), "stone", 3.0)
    # the lamp
    bx(B, "iron", (LAMP.x + 0.1, LAMP.y, LAMP.z + 0.2), (0.04, 0.04, 0.4), ref=0.3)
    bx(B, "iron", (LAMP.x, LAMP.y, LAMP.z + 0.38), (0.26, 0.26, 0.04), ref=0.3)
    bx(B, "sw7", (LAMP.x, LAMP.y, LAMP.z), (0.2, 0.2, 0.3))
    bx(B, "iron", (LAMP.x, LAMP.y, LAMP.z - 0.18), (0.26, 0.26, 0.04), ref=0.3)
    # bellows: three wedge bellows side by side against the north wall, hinged at the wall, lid weighted with stone
    th = math.radians(16)
    for i, y in enumerate((-12.8, -11.8, -10.8)):
        bx(B, "wood", (-5.7, y, 0.28), (1.5, 0.95, 0.12), bevel=0.01, ref=(1.5, 0.95))          # base board
        for (lx, ly) in ((-6.35, y - 0.4), (-6.35, y + 0.4), (-5.1, y - 0.4), (-5.1, y + 0.4)):
            bx(B, "wood", (lx, ly, 0.11), (0.1, 0.1, 0.22), ref=0.3)                             # trestle legs
        # leather sides: a triangle each, and the front panel
        hinge = Vector((-6.4, y, 0.34))
        lx_ = 1.45
        pts = [(hinge.x, hinge.z), (hinge.x + lx_, hinge.z), (hinge.x + lx_ * math.cos(th), hinge.z + lx_ * math.sin(th))]
        for sy in (-0.43, 0.43):
            C.prism(B, "sw6", [(a, b) for a, b in pts], y + sy - 0.015, y + sy + 0.015)
        cell(B, [(pts[1][0], y - 0.43, pts[1][1]), (pts[1][0], y + 0.43, pts[1][1]), (pts[2][0], y + 0.43, pts[2][1]), (pts[2][0], y - 0.43, pts[2][1])], (1, 0, 0), "sw6", 1.0)
        # the lid and its weights, an object of their own, pivoting at the hinge
        L = C.Builder()
        rm = Matrix.Rotation(-th, 3, "Y")
        bx(L, "wood", (rm @ Vector((0.75, 0, 0.06))), (1.5, 0.95, 0.12), rot=rm, bevel=0.01, ref=(1.5, 0.95))
        for wx in (0.55, 1.05):
            bx(L, "dressed", rm @ Vector((wx, 0, 0.27)), (0.38, 0.42, 0.24), rot=rm, bevel=0.03, ref=(0.4, 0.4))
        bx(L, "iron", rm @ Vector((lx_ - 0.05, 0, 0.0)), (0.08, 0.9, 0.06), rot=rm, ref=0.3)
        parts.append({"name": "bellows_lid_%d" % i, "B": L, "loc": hinge})
    # the wind manifold behind the bellows and the board trunk up the corner to the gallery
    bx(B, "wood", (-6.3, -11.8, 0.7), (0.3, 3.0, 0.3), ref=(3.0, 0.3))
    bx(B, "wood", (-6.3, -13.3, 3.9), (0.4, 0.4, 7.2), orient="long", ref=(0.4, 3.0))
    bx(B, "wood", (-6.3, -13.3, 0.7), (0.4, 0.4, 0.4), ref=0.4)
    bx(B, "wood", (-4.55, -13.3, 7.1), (3.8, 0.4, 0.34), ref=(3.0, 0.4))
    for zz in (2.0, 4.0, 6.0):
        bx(B, "iron", (-6.3, -13.3, zz), (0.46, 0.46, 0.05), ref=0.3)
    # the long pumping lever: a post, a beam on a pivot, a crossbar over the three lids, rods, and the pumper's handle at the door end
    px = -5.0
    bx(B, "wood", (px, -11.3, 1.0), (0.16, 0.16, 2.0), ref=(0.2, 2.0))
    bx(B, "iron", (px, -11.3, 1.92), (0.06, 0.45, 0.06), ref=0.2)
    bx(B, "wood", ((-5.55 + -3.35) / 2, -11.3, 1.92), (2.4, 0.13, 0.16), bevel=0.01, orient="long", ref=(2.4, 0.15))
    bx(B, "wood", (-5.55, -11.8, 1.78), (0.1, 2.9, 0.1), ref=(2.9, 0.1))
    for y in (-12.8, -11.8, -10.8):
        bx(B, "iron", (-5.55, y, 1.38), (0.03, 0.03, 0.8), ref=0.2)
    bx(B, "wood", (-3.45, -11.3, 1.52), (0.06, 0.06, 0.8), ref=0.3)
    bx(B, "wood", (-3.45, -11.3, 1.12), (0.1, 0.32, 0.08), ref=0.3)
    # the pumper's spot: a worn board, with a marker
    bx(B, "wood", (-3.8, -11.1, 0.05), (0.9, 0.9, 0.1), ref=(0.9, 0.9))
    markers.append(("pumper_bellows", (-3.8, -11.1, 0.1)))


# ------------------------------------------------------------------ windows (seen from inside)
APSE_DRAWS = []


def windows(B):
    # west wall: two lancets, the rose
    fr = Fr((0, WY, 0), (0, 1, 0))
    rose(B, fr, 0, 9.1, 1.75)
    for u in (-1.95, 1.95):
        lancet(B, fr, u, 2.2, 0.62, 2.3, 1.0, gi=0)
    # bellows room: the tall window in the north wall
    fn = Fr((RX0, (Y_W + TOWER_Y1) / 2, 0), (1, 0, 0))
    lancet(B, fn, 0, 1.6, 0.7, 2.6, 1.1, gi=1)
    for sx in (-1, 1):
        for rngs in ((TOWER_Y1, TY0, (-9.6, -6.4, -3.2, 0.0)), (TY1, Y_E, (7.0, 10.0))):
            piers = rngs[2]
            for k in range(len(piers) - 1):
                ym = (piers[k] + piers[k + 1]) / 2
                fa = Fr((sx * AX1, ym, 0), (-sx, 0, 0))
                lancet(B, fa, 0, 1.3, 0.8, 1.8, 0.9, gi=(0, 1)[k % 2], draw=True)
                fc = Fr((sx * NHW, ym, 0), (-sx, 0, 0))
                pair(B, fc, 0, 7.4, 0.55, 1.7, 1.15, gap=0.66, cols=((3, 2), (2, 3))[k % 2])
        # transept end wall and the arm's long walls
        fe = Fr((sx * TXI, TCY, 0), (-sx, 0, 0))
        lancet(B, fe, -1.0, 2.4, 0.9, 3.6, 1.6, gi=1, draw=True)
        lancet(B, fe, 1.0, 2.4, 0.9, 3.6, 1.6, gi=1, draw=True)
        rose(B, fe, 0, 9.6, 1.05, spokes=6, petals=6)
        for (yy, nrm) in ((TYI0, 1), (TYI1, -1)):
            fl = Fr((sx * 9.5, yy, 0), (0, nrm, 0))
            lancet(B, fl, 0, 1.6, 0.9, 3.4, 1.4, gi=2, draw=True)
            lancet(B, fl, 0, 6.4, 0.8, 1.9, 1.0, gi=0, draw=True)
    # the apse: one lancet in each of its six walls, the colours the exterior drew
    for k in range(6):
        pa = (NHW * math.sin(-math.pi / 2 + math.pi * k / 6), Y_E + NHW * math.cos(-math.pi / 2 + math.pi * k / 6))
        pb = (NHW * math.sin(-math.pi / 2 + math.pi * (k + 1) / 6), Y_E + NHW * math.cos(-math.pi / 2 + math.pi * (k + 1) / 6))
        mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
        fr = Fr((mid[0], mid[1], 0), (-mid[0], Y_E - mid[1], 0))
        lancet(B, fr, 0, 7.0, 0.8, 2.0, 1.2, gi=APSE_DRAWS[k])


# ------------------------------------------------------------------ colour: a little shade, the bellows room lamp-lit
DK = {"stone": C.ratio(PAL["stone"]), "dressed": C.ratio(PAL["stone"]), "timber": C.ratio(PAL["timber"])}


def in_room(p):
    return RX0 - 0.1 <= p.x <= RX1 + 0.1 and RY0 - 0.1 <= p.y <= RY1 + 0.1 and p.z < CEIL + 0.1


def extra(p, kd, n, rgb):
    K = bh.KIND
    r, g, b = rgb
    if kd in (K["stone"], K["dressed"], K["floor"]):
        key = "dressed" if kd == K["dressed"] else "stone"
        damp = (1 - bh._sm(0.0, 1.6, p.z)) * (0.3 + 0.7 * bh.vnoise3(p, 0.5))
        sh = bh.vnoise3(Vector((p.x * 1.7, p.y * 1.7, p.z * 0.5)), 0.7)
        r, g, b = tuple(c * (1 - (0.55 * damp + 0.3 * sh) * (1 - d)) for c, d in zip((r, g, b), DK[key]))
        if kd == K["floor"]:
            r, g, b = r * 0.9, g * 0.9, b * 0.9
    elif kd == K["wood"]:
        t = 0.3 * bh.vnoise3(p, 0.4)
        r, g, b = r * (1 - t * 0.5), g * (1 - t * 0.5), b * (1 - t * 0.5)
    if in_room(p):
        d2 = (p - LAMP).length_squared
        f = math.exp(-d2 / 7.0)
        amb = 0.55
        r, g, b = r * (amb + (1 - amb) * f * 1.0), g * (amb + (1 - amb) * f * 0.88), b * (amb + (1 - amb) * f * 0.62)
    return (r, g, b)


# ------------------------------------------------------------------ build and export
def build(markers, parts, pipes, backs):
    B = C.Builder()

    def stage(name, fn, *a):
        n0 = len(B.bm.faces)
        fn(B, *a)
        print("STAGE", name, len(B.bm.faces) - n0)
    stage("floor", lambda B: [floor_rect(B, -NHW, NHW, -9.6, 0.8), floor_rect(B, -NHW, NHW, 6.2, 10.0), floor_rect(B, -TXI, TXI, TYI0, TYI1),
                              floor_rect(B, AX0, AX1, -9.6, 0.0), floor_rect(B, -AX1, -AX0, -9.6, 0.0), floor_rect(B, AX0, AX1, 7.0, 10.0),
                              floor_rect(B, -AX1, -AX0, 7.0, 10.0), floor_rect(B, AX0 - 0.8, AX0, -9.6, 0.0), floor_rect(B, -AX0, -AX0 + 0.8, -9.6, 0.0)])
    stage("apse floor", lambda B: [cell(B, [(0, Y_E, 0), (NHW * math.sin(-math.pi / 2 + math.pi * k / 6), Y_E + NHW * math.cos(-math.pi / 2 + math.pi * k / 6), 0),
                                           (NHW * math.sin(-math.pi / 2 + math.pi * (k + 1) / 6), Y_E + NHW * math.cos(-math.pi / 2 + math.pi * (k + 1) / 6), 0)], (0, 0, 1), "floor", 3.0) for k in range(6)])
    stage("west end", west_end)
    stage("arcade", lambda B: [arcade(B, s) for s in (-1, 1)])
    stage("aisle walls", lambda B: [aisle_walls(B, s) for s in (-1, 1)])
    stage("transept walls", transept_walls)
    stage("vault", vault_all)
    stage("bellows room", bellows_room, parts, markers)
    stage("great organ", great_organ, pipes, backs, markers)
    stage("transept organ", transept_organ, pipes, backs, markers)
    stage("windows", windows)
    return B


def report_fit(B):
    """Nothing in the vault may reach the roof; every point must lie inside the exterior's plan."""
    worst, wp = 9, None
    for v in B.bm.verts:
        p = v.co
        if p.z < 3.5 or (abs(p.x) < 2.0 and abs(p.y - TCY) < 2.0 and p.z > 12.0):
            continue
        rf = roof_at(p.x, p.y)
        if rf is None:
            continue
        gap = rf - p.z
        if gap < worst:
            worst, wp = gap, p.copy()
    print("FIT closest approach to the roof (m):", round(worst, 3), "at", tuple(round(c, 2) for c in wp) if wp else None)
    return worst


def to_object(name, bm, loc, mat):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    bpy.context.scene.collection.objects.link(ob)
    return ob


def house_first(path):
    """The exporter lists materials in first-use order; finish_glb reads the atlas from material 0, so put 'house' there."""
    import json
    import struct
    d = open(path, "rb").read()
    jl = struct.unpack("<I", d[12:16])[0]
    j = json.loads(d[20:20 + jl])
    names = [m.get("name") for m in j["materials"]]
    if names[0] == "house":
        return
    order = sorted(range(len(names)), key=lambda i: names[i] != "house")
    remap = {old: new for new, old in enumerate(order)}
    j["materials"] = [j["materials"][i] for i in order]
    for mesh in j["meshes"]:
        for pr in mesh["primitives"]:
            if "material" in pr:
                pr["material"] = remap[pr["material"]]
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    rest = d[20 + jl:]
    out = struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + len(rest)) + struct.pack("<II", len(js), 0x4E4F534A) + js + rest
    open(path, "wb").write(out)


def main():
    argv = C.argv()
    out = C.out_path(argv, "cathedral-interior.glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # the exterior's own build, only to read which colours its apse windows drew (they come from its random stream)
    C.layout(ex.TILES, ex.SWATCHES)
    orig = ex.lancet

    def rec(B, fr, u, z0, w, hs, hh, gi=None, draw=False):
        if gi is None:
            r = rng.randrange(4)
            APSE_DRAWS.append(r)
            return orig(B, fr, u, z0, w, hs, hh, gi=r, draw=False)
        return orig(B, fr, u, z0, w, hs, hh, gi=gi, draw=draw)
    ex.lancet = rec
    ex.build().bm.free()
    ex.lancet = orig
    assert len(APSE_DRAWS) == 12, len(APSE_DRAWS)
    APSE_DRAWS[:] = APSE_DRAWS[0::2]
    print("APSE glass", APSE_DRAWS)
    bh.rng.seed(77)
    C.layout(TILES, SWATCHES)
    wood = tuple(c * 0.62 for c in PAL["timber"]["base"])
    arr = C.atlas({
        "stone": lambda h, w: C.swatch_cell("stone", h, w, STONE_BASE),
        "dressed": lambda h, w: C.swatch_cell("stone", h, w, DRESSED_BASE, rot=1),
        "wood": lambda h, w: C.swatch_cell("timber", h, w, wood),
        "floor": lambda h, w: C.swatch_cell("stone", h, w, tuple(c * 0.86 for c in STONE_BASE), rot=2),
        "iron": lambda h, w: C.swatch_cell("iron", h, w, (0.30, 0.29, 0.28)),
    })
    markers, parts, pipes, backs = [], [], [], []
    B = build(markers, parts, pipes, backs)
    report_fit(B)
    img = bh.make_image(arr)
    C.weather(B, extra, ground=0.3)
    for pt in parts:
        C.weather(pt["B"], extra, ground=0.0)
    mat = C._atlas_material("house", img)[0]
    tin = bpy.data.materials.new("tin")
    tin.use_nodes = True
    nt = tin.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.35
    bsdf.inputs["Roughness"].default_value = 0.42
    tris = 0
    bmesh.ops.triangulate(B.bm, faces=B.bm.faces[:])
    tris += len(B.bm.faces)
    mesh = bpy.data.meshes.new("model")
    B.bm.to_mesh(mesh)
    B.bm.free()
    mesh.materials.append(mat)
    mesh.materials.append(tin)
    main_ob = bpy.data.objects.new("model", mesh)
    bpy.context.scene.collection.objects.link(main_ob)
    for pt in parts:
        b = pt["B"]
        bmesh.ops.triangulate(b.bm, faces=b.bm.faces[:])
        tris += len(b.bm.faces)
        to_object(pt["name"], b.bm, pt["loc"], mat)
    for p in pipes + backs:
        tris += len(p["bm"].faces)
        ob = to_object(p["name"], p["bm"], p["loc"], tin)
        if p["mouth"] is not None:
            m = bpy.data.objects.new(p["name"] + "_mouth", None)
            m.empty_display_type = "PLAIN_AXES"
            m.empty_display_size = 0.05
            bpy.context.scene.collection.objects.link(m)
            m.parent = ob
            m.matrix_parent_inverse = ob.matrix_world.inverted()
            m.location = p["mouth"]
    for name, loc in markers:
        m = bpy.data.objects.new(name, None)
        m.empty_display_type = "PLAIN_AXES"
        m.empty_display_size = 0.25
        m.location = loc
        bpy.context.scene.collection.objects.link(m)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_apply=True, export_texcoords=True,
                              export_vertex_color="MATERIAL", export_normals=True, export_materials="EXPORT",
                              export_image_format="AUTO", export_jpeg_quality=82, export_cameras=False, export_lights=False,
                              export_animations=False)
    house_first(out)
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    print("INTERIOR_TRIANGLES", tris)
    print("INTERIOR_BYTES", os.path.getsize(out))
    print("INTERIOR_OUT", out)


if __name__ == "__main__":
    main()
