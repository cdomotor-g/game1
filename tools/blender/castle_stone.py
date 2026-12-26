"""Old stone for the castles (docs/art/sheets/castle.md, "Weathering"): worn, uneven limestone painted as atlas tiles, and the pass that lays them
where weather would: dark runs under the battlements, moss and damp at the foot, lichen on the dressed stones and the wall tops.

Every tile is 3 m square with the same courses, and every one meets every other at its sides with the same stones, so any may stand beside any. Up the
wall they are laid in rows: a mossy one at the foot, plain ones, and a streaked one under the battlements.
"""
import math

import bmesh
import numpy as np
from mathutils import Vector

import build_house as bh
import common as C

M = 3.0                                  # metres a tile covers
ROWS = 10
WALLS, RUNS, MOSS = ("stone", "stone_b", "stone_c"), ("runs", "runs_b"), ("moss", "moss_b")


# ------------------------------------------------------------------ painting
def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(h, w, cy, cx, seed, octaves=1):
    """Smooth noise, 0 to 1, that repeats at the tile's edges."""
    out, amp, tot = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        g = np.random.default_rng(seed + 97 * o).random((cy, cx))
        y, x = np.arange(h) * cy / h, np.arange(w) * cx / w
        iy, ix = y.astype(int), x.astype(int)
        fy, fx = y - iy, x - ix
        fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None, :]
        a, b = g[iy % cy][:, ix % cx], g[iy % cy][:, (ix + 1) % cx]
        c, d = g[(iy + 1) % cy][:, ix % cx], g[(iy + 1) % cy][:, (ix + 1) % cx]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        tot += amp
        amp, cy, cx = amp * .5, cy * 2, cx * 2
    return out / tot


def _own(h, w, cy, cx, seed, own, octaves=1, up=True):
    """Noise that is this tile's own in its middle and everyone's at its sides (and at its top and foot, with `up`)."""
    a, b = noise(h, w, cy, cx, seed, octaves), noise(h, w, cy, cx, seed + 1000 * own, octaves)
    dx = np.minimum(np.arange(w), np.arange(w)[::-1])[None, :] / w
    dy = np.minimum(np.arange(h), np.arange(h)[::-1])[:, None] / h if up else 1.0
    k = sm(.0, .16, np.minimum(dx, dy) * np.ones((h, w)))
    return a * (1 - k) + b * k


def course_lines(rows=ROWS):
    """Where the courses meet, as fractions of the tile's height. Every tile has the same."""
    hs = np.random.default_rng(1601).uniform(.78, 1.26, rows)
    return np.concatenate([[0], np.cumsum(hs) / hs.sum()])


def _blocks(h, w, own, rows, per):
    """How deep in its own stone each pixel lies (px), and each stone's own three random numbers. The stone across the tile's side is everyone's."""
    r0, r = np.random.default_rng(1601), np.random.default_rng(1601 + 77 * own)
    r0.random(rows)
    ys = course_lines(rows) * h
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    k = w / 500
    X += (noise(h, w, 24, 24, 41) - .5) * 7 * k + (noise(h, w, 70, 70, 42) - .5) * 4 * k
    Yw = Y + (noise(h, w, 20, 20, 43) - .5) * 6 * k * sm(0, 14 * k, np.minimum(Y, h - 1 - Y)) + (noise(h, w, 64, 64, 44) - .5) * 3 * k * sm(0, 8 * k, np.minimum(Y, h - 1 - Y))
    row = np.clip(np.searchsorted(ys, Yw.ravel(), side="right").reshape(h, w) - 1, 0, rows - 1)
    depth, ids = np.zeros((h, w)), np.zeros((h, w, 3))
    for j in range(rows):
        n = max(3, round(w / ((ys[j + 1] - ys[j]) * per)))
        edge = r0.uniform(.25, .75)                                       # the stone that lies across the side starts this far before it
        cuts = np.concatenate([[(1 - edge) * w / n], (np.arange(1, n) + 1 - edge + r.uniform(-.24, .24, n - 1)) * w / n])
        cuts[-1] = w - edge * w / n
        shared, mine = r0.random(3), r.random((n, 3))
        m = row == j
        x = X[m] % w
        i = np.searchsorted(cuts, x, side="right") - 1                    # -1 and n-1 are both the stone across the side
        lo = np.where(i < 0, cuts[-1] - w, cuts[np.maximum(i, 0)])
        hi = np.where(i >= n - 1, cuts[0] + w, cuts[np.minimum(i + 1, n - 1)])
        y = Yw[m]
        rad = 9 * k
        qx, qy = np.minimum(x - lo, hi - x), np.minimum(y - ys[j], ys[j + 1] - y)
        a, b = np.maximum(rad - qx, 0), np.maximum(rad - qy, 0)
        depth[m] = np.where((a > 0) & (b > 0), rad - np.hypot(a, b), np.minimum(qx, qy))
        who = np.vstack([mine[:n - 1], shared[None]])
        ids[m] = who[np.where(i < 0, n - 1, np.minimum(i, n - 1))]
    return depth / k, ids


def old_stone(H, W, pal, own=0, kind="wall", wear=1.0, rows=ROWS, per=1.85, inset=None):
    """One tile. `kind`: wall, runs (dark below its top edge), moss (green above its foot), dress (lichen all over). `wear`: how old it looks."""
    e = bh.INSET if inset is None else inset
    h, w = H - 2 * e, W - 2 * e
    dark, base, light = (np.array(pal[k]) for k in ("dark", "base", "light"))
    d, ids = _blocks(h, w, own, rows, per)
    fine, mid, big = _own(h, w, 125, 125, 51, own), _own(h, w, 34, 34, 52, own, 2), _own(h, w, 5, 5, 53, own, 3)
    d = d - wear * (5.5 * sm(.52, .80, mid) + 2.0 * (fine - .5))          # chipped corners, worn joints
    # each stone its own colour: most near the base, some pale, some grey, a few ochre
    t = (ids[..., 0] * 2 - 1)[..., None]
    col = base + (light - base) * np.maximum(0, t) * .60 + (dark - base) * np.maximum(0, -t) * (.26 + .12 * wear)
    grey = np.array([.56, .55, .52]) * base.mean() / .54
    col = col + (grey - col) * (wear * .50 * sm(.66, .74, ids[..., 1]))[..., None]
    col = col + (np.array([.66, .50, .30]) * base.mean() / .52 - col) * (wear * .35 * sm(.90, .94, ids[..., 2]))[..., None]
    # its face: proud at the middle, worn away at the edges, pitted; lit from above and the left
    hgt = sm(0, 7.5, d) + .30 * mid + .22 * fine
    gy, gx = np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0), np.roll(hgt, 1, 1) - np.roll(hgt, -1, 1)
    gy[0] = gy[1]
    gy[-1] = gy[-2]
    relief = np.clip(-gy * .30 - gx * .14, -.24, .20)
    col = col * (1 + relief * (.55 + .45 * wear))[..., None]
    joint = base * .34 + dark * .30
    col = col + (joint - col) * ((1 - sm(-.4, 3.4, d)) * (.62 + .28 * wear))[..., None]
    speck = lambda a, b, n: (_own(h, w, a, a + 6, n, own) + _own(h, w, b, b - 7, n + 1, own)) / 2              # noqa: E731   two grids, so it never looks like one
    pits = sm(.64, .76, speck(82, 63, 54)) * sm(.35, .7, big)
    col = col * (1 - .24 * wear * pits)[..., None]
    # a hundred years of weather: broad stains, grey rather than yellow
    s = wear * (.34 * sm(.42, .74, big) + .12 * sm(.5, .8, mid))
    col = col + (np.array([.40, .37, .31]) * base.mean() / .54 - col) * s[..., None]
    y = (np.arange(h) + .5)[:, None] / h * M * np.ones((1, w))
    if kind == "runs":
        down = M - y
        wob = (noise(h, w, 6, 5, 61 + own) - .5) * 16
        cols = np.clip(np.arange(w)[None, :] + wob, 0, w - 1).astype(int)
        c1 = _own(h, w, 2, 30, 62, own, 2, up=False)[np.arange(h)[:, None], cols]
        c2 = _own(h, w, 1, 9, 63, own, 2, up=False)[np.arange(h)[:, None], cols]
        reach = .35 + 2.3 * sm(.30, .78, c2)
        a = sm(.36, .66, c1 * .55 + c2 * .45) * (1 - sm(reach * .25, reach, down))
        a = np.clip(a * .78 + .46 * (1 - sm(.0, .55, down + .5 * (mid - .5))), 0, .80) * (.80 + .30 * mid)
        col = col + (np.array([.205, .185, .150]) - col) * a[..., None]
    if kind == "moss":
        damp = (1 - sm(.7, 2.5, y + 1.3 * (big - .5))) * .42
        col = col * (1 - damp[..., None] * np.array([.80, .66, 1.0]))
        thick = _own(h, w, 8, 8, 71, own, 3) * .62 + speck(44, 31, 72) * .38
        near = 1 - sm(0, 7, d)                                           # it starts in the joints
        a = sm(.50, .60, thick + .13 * near - .125 * np.maximum(0, y - .55) + .04)
        a = a * (1 - sm(2.2, 2.9, y))
        g = speck(96, 67, 74) * .65 + mid * .35
        moss = np.array([.215, .255, .095]) + np.array([.17, .165, .085]) * sm(.30, .75, g)[..., None]
        col = col + (moss - col) * (a * .86)[..., None]
    if kind in ("dress", "runs", "wall"):                                 # lichen: small pale rosettes, and here and there a yellow one
        L = _own(h, w, 26, 26, 81, own, 2) * .75 + big * .25
        a = sm(.655, .70, L + (.050 if kind == "dress" else -.012)) * wear
        pale = np.array([.70, .69, .60]) + (np.array([.68, .55, .24]) - np.array([.70, .69, .60])) * sm(.60, .66, noise(h, w, 7, 7, 83 + own))[..., None]
        col = col + (pale - col) * (a * .52 * (.7 + .5 * fine))[..., None]
    if kind == "dress":
        a = .30 * sm(.40, .70, _own(h, w, 7, 7, 84, own, 3))
        col = col + (np.array([.27, .25, .21]) - col) * a[..., None]
    col = np.clip(col * (.95 + .10 * noise(h, w, 200, 200, 91)[..., None]), 0, 1)
    col = np.pad(col, ((0, 0), (e, e), (0, 0)), mode="wrap")
    return np.pad(col, ((e, e), (0, 0), (0, 0)), mode="edge" if kind in ("runs", "moss") else "wrap")


def old_slate(tile, seed=5):
    """Lichen, a few odd slates and dark runs, on a slate tile already painted."""
    h, w = tile.shape[:2]
    a = sm(.60, .68, noise(h, w, 22, 22, seed, 3))[..., None] * .40
    b = sm(.45, .75, noise(h, w, 3, 26, seed + 1, 2) * .6 + noise(h, w, 5, 5, seed + 2, 2) * .4)[..., None] * .28
    out = tile + (np.array([.22, .23, .22]) - tile) * b
    warm = np.array([.50, .50, .37]) + (np.array([.56, .47, .25]) - np.array([.50, .50, .37])) * sm(.62, .7, noise(h, w, 6, 6, seed + 3))[..., None]
    return np.clip(out + (warm - out) * a, 0, 1)


# ------------------------------------------------------------------ laying
class Builder(C.Builder):
    """Boxes of stone are dressed stones (sills, corbels, battlements): they take the `dress` tile."""

    def box(self, tile, *a, **k):
        return super().box("dress" if tile == "stone" else tile, *a, **k)


def lay(B, zones):
    """Give every stone wall its rows. `zones`, first match wins: dict(hit=fn(plan x, y, z) -> bool, top=height the battlements stand on or None,
    foot=height its lowest row starts, round=(plan x, z, faces round it) or None, moss=True)."""
    KD, bm = bh.KIND, B.bm
    stone = KD["stone"]
    rect = bh.tile_uv_rect("stone")

    def of(f):
        c = f.calc_center_median()
        for i, z in enumerate(zones):
            if z["hit"](c.x, c.z, -c.y):
                return i
        return -1
    side = [f for f in bm.faces if f[B.kind] == stone and abs(f.normal.z) < .8]
    for f in side:
        f.normal_update()
    groups = {}
    for f in side:
        groups.setdefault(of(f), []).append(f)
    # straight rows first: a round wall's own are only near enough, so its courses are laid again from the height
    for i, fs in groups.items():
        z = zones[i] if i >= 0 else dict(foot=0.0, top=None, round=None, moss=False)
        lo, hi = min(v.co.z for f in fs for v in f.verts), max(v.co.z for f in fs for v in f.verts)
        cuts = [z["foot"] + M * k for k in range(math.floor((lo - z["foot"]) / M) + 1, math.ceil((hi - z["foot"]) / M))]
        live = set(fs)
        for h in cuts:
            geom = list(live) + list({e for f in live for e in f.edges}) + list({v for f in live for v in f.verts})
            cut = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-4, plane_co=(0, 0, h), plane_no=(0, 0, 1))
            live = {g for g in cut["geom"] if isinstance(g, bmesh.types.BMFace)}
        for f in live:
            f.normal_update()
            c = f.calc_center_median()
            row = math.floor((c.z - z["foot"]) / M)
            us = [(l[B.uv].uv.x - rect[0]) / (rect[2] - rect[0]) for l in f.loops]
            if z["round"]:
                x0, z0, n = z["round"]
                cell = int((math.atan2(c.y + z0, c.x - x0) % (2 * math.pi)) / (2 * math.pi / n)) // 4
            else:                                                         # where this tile's left side falls along the wall
                ax = 1 if abs(f.normal.x) > abs(f.normal.y) else 0
                ps = [l.vert.co[ax] for l in f.loops]
                a, b = us.index(min(us)), us.index(max(us))
                way = 1 if ps[b] >= ps[a] else -1
                cell = round((ps[a] - way * us[a] * M) * 2) + 31 * ax + 7 * round(c[1 - ax])
            pick = (cell * 7 + row * 5 + i * 3) % 11
            if row == 0 and z.get("moss", True):
                tile = MOSS[pick % 2]
            elif z["top"] is not None and abs(z["foot"] + M * (row + 1) - z["top"]) < .05:
                tile = RUNS[pick % 2]
            else:
                tile = WALLS[pick % 3]
            u0, v0, u1, v1 = bh.tile_uv_rect(tile)
            for l, u in zip(f.loops, us):
                l[B.uv].uv = (u0 + u * (u1 - u0), v0 + min(1, max(0, (l.vert.co.z - z["foot"]) / M - row)) * (v1 - v0))
    # what is flat (the wall walks, the towers' tops) is dressed stone; so is the foot of the walls, with moss on it
    d0, s0, lines = bh.tile_uv_rect("dress"), rect, course_lines()
    for f in bm.faces:
        f.normal_update()
        c = f.calc_center_median()
        if f[B.kind] == stone and abs(f.normal.z) >= .8:
            for l in f.loops:
                u, v = l[B.uv].uv
                l[B.uv].uv = (d0[0] + u - s0[0], d0[1] + v - s0[1])
            f[B.kind] = KD["dress"]
        elif f[B.kind] == KD["dress"] and f.normal.z >= .5 and c.z < .8:        # the ledge along the foot: long stones, one course deep
            ps = [l.vert.co for l in f.loops]
            ext = [max(p[i] for p in ps) - min(p[i] for p in ps) for i in (0, 1)]
            ax = 0 if ext[0] >= ext[1] else 1
            lo, hi = lines[3 + int(abs(c[ax]) * 2) % 5], lines[4 + int(abs(c[ax]) * 2) % 5]
            a0, b0 = min(p[ax] for p in ps), min(p[1 - ax] for p in ps)
            for l, p in zip(f.loops, ps):
                l[B.uv].uv = (d0[0] + (.1 + (int(abs(a0) * 3) % 5) * .1 + (p[ax] - a0) / ext[ax] * .2) * (d0[2] - d0[0]),
                              d0[1] + (lo + (hi - lo) * (.2 + .6 * (p[1 - ax] - b0) / max(ext[1 - ax], 1e-6))) * (d0[3] - d0[1]))
        elif f[B.kind] == KD["dress"] and abs(f.normal.z) < .5 and max(v.co.z for v in f.verts) < .8:
            m0 = bh.tile_uv_rect(MOSS[int(abs(c.x * 3 + c.y * 5)) % 2])
            for l in f.loops:
                u = l[B.uv].uv.x
                l[B.uv].uv = (m0[0] + u - d0[0], m0[1] + min(1, max(0, (l.vert.co.z + .45) / M)) * (m0[3] - m0[1]))
