"""Shared builders for batch 15 (lighthouse, observatory, stables, theatre): round walls laid in courses, windows and doors
built once and set anywhere on a wall, small yard props, and an export that keeps the moving pieces as nodes of their own.

Everything here sits on common.py's Builder. A window or a door is modelled standing on the origin and facing -Y, then moved
into place with `placed(B, facing(...))`, so its texture is laid on before it is turned.
"""
import contextlib
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C          # noqa: E402
import build_house as bh    # noqa: E402

STAGED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "staged")


def facing(at, deg):
    """A frame at `at` whose -Y looks towards the compass angle `deg` (0 is +X, 90 is +Y, -90 is -Y)."""
    return Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(deg + 90), 4, "Z")


@contextlib.contextmanager
def placed(B, M):
    """Whatever is built inside the `with` is moved by `M` afterwards."""
    old = set(B.bm.verts)
    yield
    bmesh.ops.transform(B.bm, matrix=M, verts=[v for v in B.bm.verts if v not in old])


def swatch(name, h, w, base, rot=0, mask=None):
    """common.swatch_cell for a cell of any shape: cropped so that it fits both ways, never stretched."""
    s = max(h, w)
    s = next(k for k in (64, 128, 256, 512, 1024) if k >= s)
    a = C.swatch_cell(name, s, s, base, rot=rot)[:h, :w]
    if mask is not None:
        a = a * mask[..., None]
    return C.tint(a, base)


def mix(a, b, t):
    return tuple(p * (1 - t) + q * t for p, q in zip(a, b))


def mix_pal(a, b, t, k=1.0):
    """Two palette materials mixed, then made darker or lighter by `k`."""
    return {n: tuple(min(1.0, v * k) for v in mix(a[n], b[n], t)) for n in ("dark", "base", "light")}


def ashlar(h, w, pal, rows=6, per=2.4, seed=1500, contrast=1.0, swatch_name="plaster"):
    """Smooth dressed limestone: courses of long blocks, near in tone, with faint joints. It repeats seamlessly both ways, so a
    wall laid with `flat_wall` or `round_wall` has no seams. `per`: block length in course heights."""
    r = np.random.default_rng(seed)
    dark, base, light = (np.array(pal[k]) for k in ("dark", "base", "light"))
    joint = base * 0.55 + dark * 0.45
    col = np.zeros((h, w, 3))
    ys = [round(h * i / rows) for i in range(rows + 1)]
    n = max(2, round(w / (h / rows * per)))
    for j in range(rows):
        cuts = (np.arange(n) + 0.5 * (j % 2) + r.uniform(-0.16, 0.16, n)) * w / n
        xs = np.arange(w)
        for i in range(n):
            a, b = cuts[i], cuts[(i + 1) % n] + (w if i == n - 1 else 0)
            m = ((xs - a) % w) < (b - a)
            t = r.uniform(-1, 1) * contrast
            tone = base + (light - base) * max(0, t) * 0.55 + (dark - base) * max(0, -t) * 0.22
            col[ys[j]:ys[j + 1], m] = tone
            for e in (-1, 0, 1):
                col[ys[j]:ys[j + 1], int(round(a) + e) % w] = joint if e == 0 else (joint + tone) / 2
        for e, k in ((0, 1.0), (1, 0.5), (-1, 0.5)):
            row = (ys[j] + e) % h
            col[row] = col[row] * (1 - k) + joint * k
    s = swatch(swatch_name, h, w, (1, 1, 1))
    # blend the painted grain across the edges so it repeats
    fy, fx = np.minimum(np.arange(h), np.arange(h)[::-1]) / (h * 0.12), np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * 0.12)
    m = np.clip(np.minimum(fy[:, None], fx[None, :]), 0, 1)[..., None]
    s = s * m + np.roll(np.roll(s, h // 2, 0), w // 2, 1) * (1 - m)
    s = np.clip(s / s.mean(), 0.6, 1.35)
    return np.clip(C.tint(col * (0.35 + 0.65 * s), tuple(base * 0.72 + light * 0.28)), 0, 1)


def flat_wall(B, tile, p0, p1, z0, z1, want, ref=2.4, roof=None, step=2, off=0.0, voff=0.0):
    """A flat wall whose tile lies true and unbroken over all of it (the tile must repeat: ashlar, brick). `roof`: (height at the
    ends, height in the middle) cuts it to a gable. Cut in `step` pieces a tile, so the weathering has corners to work on."""
    p0, p1 = Vector(p0), Vector(p1)
    u0, v0, u1, v1 = bh.tile_uv_rect(tile)
    L = (p1 - p0).length
    along = (p1 - p0) / L
    top = roof[1] if roof else z1
    d = ref / step
    faces = []

    def clip(poly, f):
        out = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            fa, fb = f(a), f(b)
            if fa >= 0:
                out.append(a)
            if fa * fb < 0:
                t = fa / (fa - fb)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        return out
    for i in range(math.floor(off / d), math.ceil((L + off) / d)):
        for j in range(math.floor((z0 + voff) / d), math.ceil((top + voff) / d)):
            x0, y0 = i * d - off, j * d - voff
            poly = [(max(0, x0), max(z0, y0)), (min(L, x0 + d), max(z0, y0)), (min(L, x0 + d), min(top, y0 + d)), (max(0, x0), min(top, y0 + d))]
            if poly[1][0] - poly[0][0] < 1e-4 or poly[2][1] - poly[1][1] < 1e-4:
                continue
            if roof:
                e, m = roof
                k = (m - e) / (L / 2)
                poly = clip(clip(poly, lambda p: e + k * p[0] - p[1]), lambda p: e + k * (L - p[0]) - p[1])
                poly = [p for p, q in zip(poly, poly[1:] + poly[:1]) if abs(p[0] - q[0]) + abs(p[1] - q[1]) > 1e-4]
                if len(poly) < 3:
                    continue
            vs = [B.bm.verts.new((p0.x + along.x * u, p0.y + along.y * u, z)) for u, z in poly]
            at = {v: q for v, q in zip(vs, poly)}
            f = B.quad(vs, want)
            cu, cv = math.floor(i / step), math.floor(j / step)
            for l in f.loops:
                u, z = at[l.vert]
                l[B.uv].uv = (u0 + ((u + off) / ref - cu) * (u1 - u0), v0 + ((z + voff) / ref - cv) * (v1 - v0))
            f[B.kind] = bh.KIND[tile]
            faces.append(f)
    return faces


# ------------------------------------------------------------------ round things
def round_wall(B, tile, centre, prof, n=28, ref=2.4, dv=0.8, smooth=True, rot=0.0, inward=False):
    """A round wall from a profile [(radius, z), ...] going up. Its texture runs on round the wall at true scale and
    joins only where the tile repeats. `inward` turns it to face the axis."""
    cx, cy = centre
    u0, v0, u1, v1 = bh.tile_uv_rect(tile) if not tile.startswith("sw") else (0, 0, 0, 0)
    faces, run = [], 0.0
    for (ra, za), (rb, zb) in zip(prof, prof[1:]):
        L = math.hypot(rb - ra, zb - za)
        if L < 1e-5:
            continue
        nz = max(1, round(L / dv))
        rings = []
        for j in range(nz + 1):
            t = j / nz
            r, z = ra + (rb - ra) * t, za + (zb - za) * t
            rings.append([B.bm.verts.new((cx + r * math.cos(rot + 2 * math.pi * i / n), cy + r * math.sin(rot + 2 * math.pi * i / n), z)) for i in range(n)])
        m = max(1, round(ref / (2 * math.pi * max(ra, rb, 0.2) / n)))
        slope = Vector((zb - za, 0, -(rb - ra))).normalized()
        for j in range(nz):
            h = min(1.0, (L / nz) / ref)
            v = (run / ref) % 1.0
            if v + h > 1.0:
                v = 0.0
            for i in range(n):
                k = (i + 1) % n
                a = rot + 2 * math.pi * (i + 0.5) / n
                want = Vector((slope.x * math.cos(a), slope.x * math.sin(a), slope.z))
                quad = [rings[j][i], rings[j][k], rings[j + 1][k], rings[j + 1][i]]
                if max(ra + (rb - ra) * (j + 1) / nz, 0) < 1e-4:
                    quad = quad[:3]
                f = B.quad(quad, -want if inward else want)
                f.smooth = smooth
                if not tile.startswith("sw"):
                    where = {rings[j][i]: (0, 0), rings[j][k]: (1, 0), rings[j + 1][k]: (1, 1), rings[j + 1][i]: (0, 1)}
                    for l in f.loops:
                        du, dw = where[l.vert]
                        l[B.uv].uv = (u0 + ((i % m) + du) / m * (u1 - u0), v0 + (v + dw * h) * (v1 - v0))
                    f[B.kind] = bh.KIND[tile]
                faces.append(f)
            run += L / nz
    if tile.startswith("sw"):
        B.assign(faces, tile)
    return faces


def disc(B, tile, centre, r, z, n=28, up=True, ref=2.4, rot=0.0):
    vs = [B.bm.verts.new((centre[0] + r * math.cos(rot + 2 * math.pi * i / n), centre[1] + r * math.sin(rot + 2 * math.pi * i / n), z)) for i in range(n)]
    f = B.quad(vs, (0, 0, 1 if up else -1))
    B.assign([f], tile, ref=ref)
    return f


def hoop(B, tile, centre, r, z, depth, height, n=24, rot=0.0):
    """A flat iron ring: a rail, a barrel's hoop."""
    pts = [Vector((centre[0] + r * math.cos(rot + 2 * math.pi * i / n), centre[1] + r * math.sin(rot + 2 * math.pi * i / n), z)) for i in range(n)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        B.beam(a, b, depth, height, tile=tile, bevel=0)


# ------------------------------------------------------------------ windows and doors (facing -Y, standing on the origin)
def arch_pts(w, h, n=8):
    """The outline of a round-headed opening, w wide and h to its crown."""
    s = h - w / 2
    return [(-w / 2, 0), (w / 2, 0)] + [(w / 2 * math.cos(math.pi * i / n), s + w / 2 * math.sin(math.pi * i / n)) for i in range(n + 1)]


def arched_window(B, w, h, stone="stone", pane="sw2", bars="wood", out=0.09, rim=0.17):
    C.prism(B, pane, arch_pts(w, h), -0.03, 0.10)
    s = h - w / 2
    for sx in (-1, 1):
        for k in range(3):
            wide = rim + (0.05 if k % 2 else 0.0)
            B.box(stone, (sx * (w / 2 + wide / 2), 0.02, s * (k + 0.5) / 3), (wide, 0.22, s / 3 - 0.012), bevel=0.015, ref=2.0)
    nv = 7
    for i in range(nv):
        a = math.pi * (i + 0.5) / nv
        r = w / 2 + rim / 2
        B.box(stone, (r * math.cos(a), 0.02, s + r * math.sin(a)), (rim, 0.22, math.pi * (r + rim / 2) / nv - 0.01), rotm=Matrix.Rotation(-a, 3, "Y"), bevel=0.012, ref=2.0)
    B.box(stone, (0, -0.02, -0.07), (w + 2 * rim + 0.16, 0.34, 0.14), bevel=0.02, ref=2.0)
    B.box(bars, (0, -0.045, h / 2), (0.05, 0.05, h - 0.02), orient="long")
    for z in (s * 0.5, s):
        B.box(bars, (0, -0.045, z), (w, 0.05, 0.045), orient="long")


def paned_window(B, w, h, stone="stone", pane="sw2", bars="wood", cols=2, rows=3, rim=0.16, sill=True):
    B.box(pane, (0, 0.03, h / 2), (w, 0.12, h))
    f = 0.06
    for sx in (-1, 1):
        B.box(bars, (sx * (w / 2 - f / 2), -0.045, h / 2), (f, 0.07, h), orient="long")
    for z in (f / 2, h - f / 2):
        B.box(bars, (0, -0.045, z), (w, 0.07, f), orient="long")
    for i in range(1, cols):
        B.box(bars, (-w / 2 + w * i / cols, -0.045, h / 2), (0.05, 0.05, h), orient="long")
    for j in range(1, rows):
        B.box(bars, (0, -0.045, h * j / rows), (w, 0.05, 0.035), orient="long")
    if stone:
        for sx in (-1, 1):
            B.box(stone, (sx * (w / 2 + rim / 2), 0.02, h / 2), (rim, 0.22, h), bevel=0.015, ref=2.0)
        B.box(stone, (0, 0.02, h + rim / 2), (w + 2 * rim, 0.24, rim), bevel=0.015, ref=2.0)
        if sill:
            B.box(stone, (0, -0.03, -0.07), (w + 2 * rim + 0.16, 0.34, 0.14), bevel=0.02, ref=2.0)


def leaf(B, w, h, tile, ledges=(0.18, 0.82), iron="sw1", t=0.06, straps=True, side=-1, knob=True, ref=1.4):
    """One plank leaf (a door, a shutter, half a stable door): boards, ledges, strap hinges on `side`, facing -Y, hinged at x = 0
    when side is -1 (the leaf runs to +x)."""
    n = max(2, round(w / 0.19))
    for i in range(n):
        x = w * (i + 0.5) / n * (-side)
        B.box(tile, (x, 0, h / 2), (w / n - 0.012, t, h), bevel=0.008, orient="long_v", ref=ref)
    B.box("sw0", (-side * w / 2, 0.008, h / 2), (w - 0.02, t * 0.7, h - 0.02))
    for zf in ledges:
        if straps:
            B.box(iron, (-side * w * 0.42, -t / 2 - 0.012, h * zf), (w * 0.80, 0.03, 0.055))
        else:
            B.box(tile, (-side * w / 2, -t / 2 - 0.02, h * zf), (w * 0.94, 0.05, 0.13), orient="long", ref=ref)
    if knob:
        C.frustum(B, iron, (-side * w * 0.88, -t / 2, h * 0.5), (-side * w * 0.88, -t / 2 - 0.07, h * 0.5), 0.045, 0.045, n=6)


def plate(B, tile, x0, x1, z0, z1, y=0.0, d=0.06, ref=1.0, orient="long", bottom=True):
    """A board on a wall, facing -Y: a box with no back (nobody sees it), its face `d` in front of `y`."""
    v = [B.bm.verts.new(p) for p in ((x0, y - d, z0), (x1, y - d, z0), (x1, y - d, z1), (x0, y - d, z1), (x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))]
    fs = [B.quad([v[0], v[1], v[2], v[3]], (0, -1, 0)), B.quad([v[3], v[2], v[6], v[7]], (0, 0, 1)), B.quad([v[0], v[4], v[7], v[3]], (-1, 0, 0)), B.quad([v[1], v[5], v[6], v[2]], (1, 0, 0))]
    if bottom:
        fs.append(B.quad([v[0], v[1], v[5], v[4]], (0, 0, -1)))
    B.assign(fs, tile, ref=ref, orient=orient)


def plain_shutters(B, w, h, tile="planks", frame="wood", rim=0.12, straps=2):
    """A closed pair of shutters for a building with many windows: board-textured leaves, a frame, straps right across."""
    for s in (-1, 1):
        plate(B, tile, *sorted((s * 0.012, s * w / 2)), 0, h, d=0.09, ref=1.2, orient="long_v")
    plate(B, "sw0", -0.014, 0.014, 0, h, d=0.075)
    for i in range(straps):
        z = h * (0.2 + 0.6 * i / max(1, straps - 1))
        for s in (-1, 1):
            plate(B, "sw1", *sorted((s * w * 0.12, s * w / 2)), z - 0.025, z + 0.025, y=-0.09, d=0.02, bottom=False)
    for s in (-1, 1):
        plate(B, frame, *sorted((s * w / 2, s * (w / 2 + rim))), -rim, h + rim, d=0.12)
    plate(B, frame, -w / 2, w / 2, h, h + rim, d=0.12)
    plate(B, frame, -w / 2 - rim - 0.03, w / 2 + rim + 0.03, -rim, 0, d=0.15)


def shutters(B, w, h, tile="wood", frame="wood", rim=0.12):
    """A closed pair of shutters in a timber frame."""
    for s in (-1, 1):
        with placed(B, Matrix.Translation((s * w / 2, -0.05, 0))):
            leaf(B, w / 2 - 0.012, h, tile, side=s, knob=False)
    for sx in (-1, 1):
        B.box(frame, (sx * (w / 2 + rim / 2), 0.0, h / 2), (rim, 0.2, h + 0.02), orient="long", bevel=0.012)
    for z, over in ((h + rim / 2, 0.06), (-rim / 2, 0.10)):
        B.box(frame, (0, -0.02, z), (w + 2 * rim + over, 0.24, rim), orient="long", bevel=0.012)


def thatch_ridge(B, a, b, r=0.27, n=8, lumps=6):
    """The rounded straw roll along a small roof's ridge, from a to b."""
    a, b = Vector(a), Vector(b)
    ps = [a.lerp(b, i / lumps) for i in range(lumps + 1)]
    rr = [r * bh.rng.uniform(0.93, 1.07) for _ in ps]
    for i in range(lumps):
        C.frustum(B, "thatch", ps[i], ps[i + 1], rr[i], rr[i + 1], n=n, caps=(i == 0, i == lumps - 1), ref=0.8, smooth=True)


def clip_out(B, faces, planes, gone):
    """Cut `faces` along `planes` [(point, normal), ...] and take away the pieces whose middle `gone(point)` picks."""
    faces = set(faces)
    for co, no in planes:
        fs = [f for f in faces if f.is_valid]
        g = bmesh.ops.bisect_plane(B.bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), plane_co=co, plane_no=no, dist=1e-4)
        faces = {f for f in g["geom"] if isinstance(f, bmesh.types.BMFace)} | {f for f in fs if f.is_valid}
    bmesh.ops.delete(B.bm, geom=[f for f in faces if gone(f.calc_center_median())], context="FACES")


# ------------------------------------------------------------------ yard props
def barrel(B, at, r=0.34, h=0.86, tile="barrel", n=12):
    x, y, z = at
    prof = [(r * 0.82, z), (r * 0.97, z + h * 0.28), (r, z + h * 0.5), (r * 0.97, z + h * 0.72), (r * 0.82, z + h)]
    round_wall(B, tile, (x, y), prof, n=n, ref=1.0, dv=0.5)
    disc(B, tile, (x, y), r * 0.76, z + h - 0.04, n=n, ref=1.0)
    round_wall(B, tile, (x, y), [(r * 0.76, z + h - 0.05), (r * 0.82, z + h)], n=n, ref=1.0, inward=True, smooth=False)
    for f in (0.12, 0.33, 0.67, 0.88):
        rr = r * (0.82 + 0.18 * math.sin(math.pi * f) ** 0.8) + 0.008
        round_wall(B, "sw1", (x, y), [(rr, z + h * f - 0.03), (rr, z + h * f + 0.03)], n=n)


def rope_coil(B, at, r=0.42, turns=3, tile="rope", thick=0.07):
    x, y, z = at
    for k in range(turns):
        rr = r - 0.05 * k
        n = 14
        zz = z + thick * (0.9 + 1.6 * k)
        off = (bh.rng.uniform(-0.04, 0.04), bh.rng.uniform(-0.04, 0.04))
        ring = [Vector((x + off[0] + rr * math.cos(2 * math.pi * i / n), y + off[1] + rr * math.sin(2 * math.pi * i / n), zz + bh.rng.uniform(-0.01, 0.01))) for i in range(n)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            C.frustum(B, tile, a, b, thick, thick, n=6, caps=(False, False), ref=0.5, smooth=True)


def stones(B, spots, tile="rock"):
    """Low field stones half sunk in the ground: [(x, y, radius), ...]."""
    for x, y, r in spots:
        k = bh.rng.uniform(0.75, 1.0)
        C.sphere(B, tile, (x, y, r * 0.22), (r, r * k, r * 0.62), seg=7, rings=5, ref=1.2, smooth=False, rot=Matrix.Rotation(bh.rng.uniform(0, 6), 3, "Z"))


def yard(B, tile, x0, x1, y0, y1, z=0.03, ref=2.4, n=40, jitter=0.04, power=6.0):
    """The trodden ground round a long building: a rounded oblong with a ragged edge, its texture at true scale."""
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    ring = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        k = (abs(c) ** power + abs(s) ** power) ** (-1 / power) * (1 + bh.rng.uniform(-jitter, 0))
        ring.append(B.bm.verts.new((cx + rx * c * k, cy + ry * s * k, z)))
    faces = [B.quad(ring, (0, 0, 1))]
    for axis, lo, hi in ((0, x0, x1), (1, y0, y1)):
        m = math.ceil((hi - lo) / ref)
        for i in range(1, m):
            co, no = [0, 0, 0], [0, 0, 0]
            co[axis], no[axis] = lo + (hi - lo) * i / m, 1
            fs = [f for f in faces if f.is_valid]
            g = bmesh.ops.bisect_plane(B.bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts}), plane_co=co, plane_no=no, dist=1e-5)
            faces = list({f for f in g["geom"] if isinstance(f, bmesh.types.BMFace)} | {f for f in fs if f.is_valid})
    B.assign(faces, tile, ref=ref * 1.02)


def star(B, tile, r, thick=0.09):
    """A carved five-pointed star with a raised middle, facing -Y, centred on the origin."""
    pts = [((r if i % 2 == 0 else r * 0.42) * math.sin(math.pi * i / 5), (r if i % 2 == 0 else r * 0.42) * math.cos(math.pi * i / 5)) for i in range(10)]
    vs = [B.bm.verts.new((x, -0.02, z)) for x, z in pts]
    top = B.bm.verts.new((0, -thick - 0.02, 0))
    fs = [B.quad([vs[i], vs[(i + 1) % 10], top], (0, -1, 0)) for i in range(10)]
    B.assign(fs, tile, ref=2.0)


# ------------------------------------------------------------------ export, with the moving pieces as nodes of their own
def export(B, parts, out, atlas_arr, weather_fn, markers=(), straw=False):
    """Like common.export, and `parts` {name: (Builder, pivot, frame or None)} become mesh nodes of their own, each with its
    origin on its pivot (where it turns), sharing the one atlas material. Returns the triangle count of everything."""
    img = bh.make_image(atlas_arr)
    mats = [C._atlas_material("house", img)[0]]
    if straw:
        mat2, nt2, bsdf2, tex2, vc2, mix2 = C._atlas_material("straw", bh.make_straw_image())
        tex2.extension = "EXTEND"
        nt2.links.new(tex2.outputs["Alpha"], bsdf2.inputs["Alpha"])
        mat2.use_backface_culling = False
        mats.append(mat2)
    tris = 0
    for name, (b, pivot) in [("model", (B, (0, 0, 0)))] + list(parts.items()):
        weather_fn(b)
        bmesh.ops.triangulate(b.bm, faces=b.bm.faces[:])
        tris += len(b.bm.faces)
        bmesh.ops.translate(b.bm, verts=b.bm.verts[:], vec=-Vector(pivot))
        me = bpy.data.meshes.new(name)
        b.bm.to_mesh(me)
        b.bm.free()
        for m in (mats if name == "model" else mats[:1]):
            me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        ob.location = pivot
        bpy.context.scene.collection.objects.link(ob)
    for name, loc in markers:
        m = bpy.data.objects.new(name, None)
        m.location = loc
        bpy.context.scene.collection.objects.link(m)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True, export_apply=True, export_texcoords=True,
        export_vertex_color="MATERIAL", export_normals=True, export_materials="EXPORT", export_image_format="AUTO",
        export_jpeg_quality=82, export_cameras=False, export_lights=False, export_animations=False)
    bh.finish_glb(out, bh.ATLAS_JPG[0])
    return tris


def turn_front(*builders):
    """Models are built with the front gable on -X; the game's front is -Y (GUIDE)."""
    for B in builders:
        bmesh.ops.transform(B.bm, matrix=bh.gable_front(), verts=B.bm.verts[:])


def turned(p):
    """Where a point goes when `turn_front` turns the model."""
    return tuple(bh.gable_front() @ Vector(p))
