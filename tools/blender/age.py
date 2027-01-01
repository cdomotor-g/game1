"""Ages a finished building model: paint only (WEATHERING.md). It rewrites the picture sheet and the vertex colours inside
a .glb and nothing else, so every point, face and picture position stays byte for byte what Blender made.

Fine wear (grain, joints, specks, old straw) is painted into the sheet's tiles by material. Broad wear (damp at the foot,
moss on the shaded slope, soot by the chimney, rain marks) goes in the vertex colours, by where it stands on the building,
so a stain never repeats with the tile. What each building is and how old: ages.json beside this file.

Needs only Python with numpy and pillow, no Blender:

    python3 tools/blender/age.py --from <folder of models as Blender made them> --to <folder> [model ...]
"""
import ast
import io
import json
import os
import struct
import sys
import zlib

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
LIMIT = 995_000                                          # bytes a model may come to
TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}

# what each tile of a sheet is made of, by its name in the build scripts; a tile that isn't here is left as it is
CLASS = {
    "stone": "stone ashlar rubble dress dressed step standing slab column quoin trim chimney worn rock",
    "flags": "flags paving path yard",
    "slate": "slate lead",
    "clay": "tile clay ridge",
    "brick": "brick cbrick",
    "thatch": "thatch straw",
    "timber": "wood planks shingle timber deck crate logs logends ends cupola oak barrel boards wicker rope scene",
    "plaster": "plaster",
    "paint": "door shutter band red",
    "copper": "copper",
    "iron": "iron",
    "grass": "grass",
    "cloth": "burlap cloth leather",
}
CLASS = {t: c for c, ts in CLASS.items() for t in ts.split()}
ROOF = {"slate", "clay", "thatch", "timber", "copper"}


# ------------------------------------------------------------------ small tools
def sm(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(h, w, cy, cx, seed, octaves=1):
    """Smooth noise over a tile, 0 to 1, repeating at its sides."""
    out, amp, tot = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        g = np.random.default_rng(seed + 97 * o).random((cy, cx))
        y, x = np.arange(h) * cy / h, np.arange(w) * cx / w
        iy, ix = y.astype(int), x.astype(int)
        fy, fx = sm(0, 1, y - iy)[:, None], sm(0, 1, x - ix)[None, :]
        a, b = g[iy % cy][:, ix % cx], g[iy % cy][:, (ix + 1) % cx]
        c, d = g[(iy + 1) % cy][:, ix % cx], g[(iy + 1) % cy][:, (ix + 1) % cx]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        tot += amp
        amp, cy, cx = amp * .5, cy * 2, cx * 2
    return out / tot


def noise3(p, size, seed):
    """Smooth noise in the building's own space, 0 to 1; `size` metres across (one number, or one each way)."""
    q = p / np.asarray(size, float) + 100
    i = np.floor(q).astype(np.int64)
    f = sm(0, 1, q - i)

    def at(d):
        k = (i + d).astype(np.uint64)
        h = (k[:, 0] * 73856093 ^ k[:, 1] * 19349663 ^ k[:, 2] * 83492791 ^ np.uint64(seed * 2654435761 % 2**32)) & np.uint64(0xFFFFFFFF)
        h = (h ^ (h >> np.uint64(13))) * np.uint64(1274126177) & np.uint64(0xFFFFFFFF)
        return ((h ^ (h >> np.uint64(16))) & np.uint64(0xFFFF)).astype(float) / 65535
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                out = out + at(np.array([a, b, c])) * np.abs(1 - a - f[:, 0]) * np.abs(1 - b - f[:, 1]) * np.abs(1 - c - f[:, 2])
    return out


def blur(a, r):
    """A box blur, twice, that wraps at the tile's sides."""
    for _ in range(2):
        for ax in (0, 1):
            k = min(r, a.shape[ax] // 2 - 1)
            c = np.cumsum(np.concatenate([np.take(a, range(-k - 1, 0), ax), a, np.take(a, range(k), ax)], ax), ax)
            n = a.shape[ax]
            a = (np.take(c, range(2 * k + 1, 2 * k + 1 + n), ax) - np.take(c, range(0, n), ax)) / (2 * k + 1)
    return a


def mix(a, b, t):
    return a + (np.asarray(b, float) - a) * (t[..., None] if isinstance(t, np.ndarray) else t)


def lum(c):
    return c @ np.array([.30, .59, .11])


# ------------------------------------------------------------------ the sheet: fine wear, by material
def grain(L):
    """True when a tile's grain runs up and down."""
    return np.abs(np.diff(L, axis=1)).mean() > np.abs(np.diff(L, axis=0)).mean()


def old_stone(c, w, s, pale=.60, lichen=1.0):
    """Darker and greyer, dirt in the joints and round the edges of each block, pits, small lichens."""
    h, v = c.shape[:2]
    k = h / 512
    L = lum(c)
    c = c * (1 - w * max(0, 1 - pale / L.mean()))                          # clean pale stone comes down to the castle's
    L, m = lum(c), lum(c).mean()
    c = mix(c, L[..., None] * np.array([1.04, 1.0, .90]), .36 * w)
    low = sm(.015, .11, blur(L, max(2, int(9 * k))) - L)                   # joints and hollows
    c = c * (1 - .34 * w * low)[..., None]
    c = mix(c, np.array([.33, .30, .25]) * m / .5, .26 * w * sm(.25, .6, blur(low, max(2, int(7 * k)))))
    a = noise(h, v, 15, 15, s, 3)
    c = mix(c, np.array([.37, .35, .30]) * m / .5, .30 * w * sm(.48, .78, a))
    c = mix(c, np.array([.86, .83, .74]) * m / .5, .16 * w * sm(.54, .76, noise(h, v, 18, 18, s + 1, 2)))
    pit = sm(.70, .80, noise(h, v, 110, 110, s + 2)) * sm(.4, .6, noise(h, v, 9, 9, s + 3, 2))
    c = c * (1 - .22 * w * pit)[..., None]
    b = sm(.70, .75, noise(h, v, 28, 28, s + 4, 2) * .72 + noise(h, v, 7, 7, s + 5) * .28) * lichen
    tone = mix(np.ones((h, v, 3)) * [.69, .69, .59], [.66, .54, .25], sm(.58, .64, noise(h, v, 8, 8, s + 6)))
    return mix(c, tone * min(1, m / .48), .45 * w * b)


def old_slate(c, w, s):
    h, v = c.shape[:2]
    L = lum(c)
    c = mix(c, L[..., None] * np.array([1.0, 1.0, .965]), min(.8, .5 * w)) * (1 - w * np.clip(1 - .35 / L.mean(), .10, .34))
    m = lum(c).mean()
    c = mix(c, np.array([.25, .25, .23]) * m / .42, .46 * w * sm(.46, .72, noise(h, v, 5, 34, s, 2) * .55 + noise(h, v, 9, 9, s + 1, 2) * .45))
    b = sm(.60, .67, noise(h, v, 26, 26, s + 2, 3))
    tone = mix(np.ones((h, v, 3)) * [.56, .57, .46], [.60, .50, .25], sm(.60, .66, noise(h, v, 7, 7, s + 3)))
    return mix(c, tone * min(1, m / .36), .55 * w * b)


def old_clay(c, w, s):
    """Roof tiles and ridge: some burnt dark, some bleached, grey lichens."""
    h, v = c.shape[:2]
    L = lum(c)
    c = mix(c, L[..., None] * np.array([1.22, .96, .76]), .40 * w) * (1 - .12 * w)
    m = lum(c).mean()
    c = mix(c, np.array([.30, .21, .165]) * m / .33, .62 * w * sm(.47, .70, noise(h, v, 20, 30, s, 2)))
    c = mix(c, np.array([.62, .44, .32]) * m / .36, .40 * w * sm(.56, .74, noise(h, v, 24, 36, s + 1, 2)) * (L / L.mean()).clip(.4, 1.3))
    b = sm(.62, .68, noise(h, v, 34, 34, s + 2, 2) * .75 + noise(h, v, 8, 8, s + 3) * .25)
    tone = mix(np.ones((h, v, 3)) * [.58, .56, .45], [.60, .48, .22], sm(.60, .66, noise(h, v, 7, 7, s + 4)))
    return mix(c, tone * min(1, m / .34) * (L / L.mean()).clip(.35, 1.2)[..., None], .60 * w * b)


def old_brick(c, w, s):
    h, v = c.shape[:2]
    L = lum(c)
    c = mix(c, L[..., None] * np.array([1.20, .95, .80]), .36 * w) * (1 - .12 * w)
    m = lum(c).mean()
    c = mix(c, np.array([.30, .22, .18]) * m / .36, .52 * w * sm(.50, .70, noise(h, v, 22, 12, s, 3)))
    c = mix(c, np.array([.70, .58, .47]) * m / .40, .30 * w * sm(.58, .74, noise(h, v, 26, 14, s + 1, 2)))
    hi = sm(.03, .12, L - blur(L, 8))                                       # lime in the joints takes the dirt
    c = mix(c, np.array([.42, .36, .30]) * m / .36, .55 * w * hi)
    return c * (1 - .30 * w * sm(.70, .80, noise(h, v, 100, 100, s + 2)))[..., None]


def old_thatch(c, w, s, keep=.0):
    """Grey-brown straw with bleached and rotted strands; a little gold stays in it."""
    h, v = c.shape[:2]
    L = lum(c)
    d = (L / max(.05, L.mean()))[..., None] ** .72
    up = grain(L)
    strand = noise(h, v, 7, 170, s, 2) if up else noise(h, v, 170, 7, s, 2)
    wide = noise(h, v, 5, 40, s + 1, 2) if up else noise(h, v, 40, 5, s + 1, 2)
    old = np.array([.50, .43, .305]) * d
    out = mix(c * .90, old, np.clip(w * (.80 - keep) + .35 * (wide - .5), 0, .92))
    out = mix(out, np.array([.66, .60, .47]) * d, .50 * w * sm(.60, .72, strand))
    out = mix(out, np.array([.20, .165, .115]), .60 * w * sm(.60, .72, 1 - strand))
    return out


def old_timber(c, w, s, silver=.55, turn=False):
    """Silvered, the grain opened up, splits along it. turn: the model lays this tile across its boards, so the wear runs the other way."""
    h, v = c.shape[:2]
    L = lum(c)
    m = L.mean()
    up = grain(L) != turn
    d = (L - blur(L, max(2, h // 40))) * (0 if turn else 1)
    n = (lambda a, b, q, o=1: noise(h, v, a, b, q, o)) if up else (lambda a, b, q, o=1: noise(h, v, b, a, q, o))
    c = mix(c, (L * (.96 + .1 * (1 - m)))[..., None] * np.array([1.05, 1.0, .925]), w * np.clip(silver + .9 * (n(4, 26, s, 2) - .5), 0, .95))
    c = c * (1 + .55 * w * d / max(m, .1))[..., None]
    c = c * (1 - .22 * w * sm(.52, .78, n(5, 18, s + 1, 2)))[..., None]
    c = mix(c, np.array([.66, .635, .58]) * min(1, m / .42), .34 * w * sm(.60, .76, n(5, 60, s + 2, 2)))
    split = sm(.735, .775, n(6, 90, s + 3))
    return c * (1 - .50 * w * split)[..., None]


def old_plaster(c, w, s):
    """Limewash gone dull, with fine stains and a few hairline cracks."""
    h, v = c.shape[:2]
    c = mix(c, lum(c)[..., None] * np.array([1.06, 1.0, .875]), .35 * w) * (1 - .11 * w)
    c = mix(c, np.array([.56, .49, .375]), .46 * w * sm(.46, .76, noise(h, v, 12, 15, s, 3)))
    c = mix(c, np.array([.80, .76, .67]), .22 * w * sm(.55, .75, noise(h, v, 17, 17, s + 1, 2)))
    n = noise(h, v, 9, 7, s + 2, 4)
    crack = (1 - sm(.0, .0045, np.abs(n - .5))) * sm(.50, .62, noise(h, v, 4, 4, s + 3, 2))
    return c * (1 - .42 * w * crack)[..., None]


def old_paint(c, w, s):
    """Faded, and worn to the wood along the grain."""
    h, v = c.shape[:2]
    L = lum(c)
    up = grain(L)
    c = mix(c, L[..., None] * np.array([1.25, .95, .85]) + .05, .34 * w)
    c = c * (1 - .28 * w * sm(.5, .75, noise(h, v, 8, 10, s, 3)))[..., None]
    chip = sm(.63, .68, noise(h, v, *((7, 46) if up else (46, 7)), s + 1, 3))
    return mix(c, np.array([.45, .39, .315]) * (L / L.mean())[..., None].clip(.6, 1.3), .78 * w * chip)


def old_copper(c, w, s):
    h, v = c.shape[:2]
    c = mix(c, np.array([.30, .30, .235]), .48 * w * sm(.48, .74, noise(h, v, 4, 24, s, 3)))
    return mix(c, np.array([.62, .71, .62]), .40 * w * sm(.56, .74, noise(h, v, 4, 34, s + 1, 2)))


def old_iron(c, w, s):
    h, v = c.shape[:2]
    return mix(c, np.array([.36, .215, .135]) * (.6 + .9 * lum(c))[..., None], .52 * w * sm(.50, .68, noise(h, v, 14, 14, s, 3)))


def old_grass(c, w, s):
    """Rough hill grass: browner and greener by patches, where it was one bright yellow."""
    h, v = c.shape[:2]
    d = (lum(c) / lum(c).mean())[..., None]
    c = mix(c, np.array([.36, .365, .17]) * d, .75 * w)
    return mix(c, np.array([.44, .385, .22]) * d, .5 * w * sm(.45, .7, noise(h, v, 9, 9, s, 3)))


def old_cloth(c, w, s):
    h, v = c.shape[:2]
    c = mix(c, lum(c)[..., None] * np.array([1.05, 1.0, .9]), .28 * w)
    return c * (1 - .28 * w * sm(.48, .74, noise(h, v, 9, 9, s, 3)))[..., None]


PAINT = {"stone": old_stone, "flags": lambda c, w, s: old_stone(c, w * .7, s, lichen=.5), "slate": old_slate, "clay": old_clay, "brick": old_brick,
         "thatch": old_thatch, "timber": old_timber, "plaster": old_plaster, "paint": old_paint, "copper": old_copper, "iron": old_iron, "grass": old_grass, "cloth": old_cloth}


def tiles_of(script):
    """The sheet's layout, read from the build script: {name: (x0, y0, x1, y1)} as fractions, y up."""
    if script == "build_hut.py":                                            # it moves the house's tiles as it runs (hut_atlas)
        T = {"wood": (0, 256, 512, 512), "thatch": (0, 0, 256, 256), "stone": (384, 128, 512, 256), "ends": (256, 128, 384, 256)}
    else:
        for n in ast.parse(open(os.path.join(HERE, script), encoding="utf-8-sig").read()).body:
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "TILES":
                T = ast.literal_eval(n.value)
    return {k: tuple(x / 512 for x in v) for k, v in T.items()}


def sheet(a, tiles, r, seed):
    size = a.shape[0]
    out = a.copy()
    for i, (name, (x0, y0, x1, y1)) in enumerate(tiles.items()):
        cls = r.get("tiles", {}).get(name, CLASS.get(name))
        if not cls or cls == "leave":
            continue
        ys, xs = slice(round((1 - y1) * size), round((1 - y0) * size)), slice(round(x0 * size), round(x1 * size))
        w = r["wear"] * r.get("by", {}).get(name, r.get("by", {}).get(cls, 1.0))
        turn = {"turn": True} if name in r.get("turn", []) else {}
        out[ys, xs] = PAINT[cls](a[ys, xs], w, seed + 31 * i, **turn)
    y0 = round((1 - 40 / 512) * size)                                       # the strip of plain colours: bright ones fade, dark ones stay
    for k in range(8):
        x = slice(round((256 + 32 * k) / 512 * size), round((288 + 32 * k) / 512 * size))
        if k in r.get("keep", []):
            continue
        c = a[y0:, x]
        q = c.reshape(-1, 3).mean(0)
        if q.max() > .28 and np.ptp(q) > .12:
            out[y0:, x] = mix(c, lum(c)[..., None] * np.array([1.12, 1.0, .88]), .34 * r["wear"]) * (1 - .10 * r["wear"])
    return np.clip(out, 0, 1)


# ------------------------------------------------------------------ the vertex colours: broad wear, by where it is
def broad(p, n, cls, r, seed, smoke):
    """What to multiply each vertex's colour by. p: metres, y up, door towards +z. n: which way its face looks."""
    w, N = r["wear"], len(p)
    f = np.ones((N, 3))
    is_ = {c: cls == c for c in set(CLASS.values()) | {"plain"}}
    roof = np.zeros(N, bool)
    for c in ROOF:
        roof |= is_[c]
    roof &= (n[:, 1] > .25) & (p[:, 1] > 1.6)
    wall = np.abs(n[:, 1]) < .45
    masonry = is_["stone"] | is_["brick"] | is_["flags"]
    any_ = cls != "leave"

    def lay(tint, a):
        nonlocal f
        f = f * (1 - np.clip(a, 0, 1)[:, None] * (1 - np.asarray(tint)))
    big, mid, small = noise3(p, 2.6, seed), noise3(p, 1.1, seed + 1), noise3(p, .45, seed + 2)
    # broad stains on everything, never the same twice
    lay([.66, .64, .605], w * .60 * sm(.42, .80, big * .6 + mid * .4) * any_ * ~roof)
    lay([.78, .77, .74], w * .36 * sm(.45, .75, small) * any_ * ~roof)
    # damp and moss at the foot of the walls
    top = r.get("damp", 1.3)
    y = p[:, 1] + .9 * (mid - .5) + .4 * (small - .5)
    foot = (1 - sm(.1, top, y)) * (wall | (n[:, 1] >= .45) & (p[:, 1] < 1.2))
    lay([.46, .49, .36], w * r.get("moss", 1) * .85 * foot * masonry)
    lay([.60, .565, .50], w * .85 * foot * (is_["plaster"] | is_["timber"] | is_["paint"] | is_["plain"]) * (p[:, 1] < 2.5))
    # rain: long marks down the walls
    run = noise3(p, (.55, 5.0, .55), seed + 3)
    lay([.56, .54, .50], w * .60 * sm(.52, .74, run) * wall * (masonry | is_["plaster"] | is_["timber"]) * sm(.8, 2.0, p[:, 1]))
    # tops of walls, sills and steps: dark and a little green
    lay([.70, .71, .58], w * .55 * sm(.35, .7, mid) * masonry * (n[:, 1] > .7) * (p[:, 1] > .15))
    # roofs: patches, dark low edge, moss where the sun gets least (the back and the left)
    if roof.any():
        h0, h1 = np.percentile(p[roof, 1], [1, 99])
        t = np.clip((p[:, 1] - h0) / max(.5, h1 - h0), 0, 1)
        lay([.56, .545, .51], w * .70 * sm(.40, .74, big * .45 + mid * .55) * roof)
        lay([.60, .58, .53], w * .50 * (1 - sm(0, .35, t + .25 * (mid - .5))) * roof)
        shade = .5 + .5 * np.clip((-n[:, 2] - n[:, 0]) / .8, -1, 1)
        m = sm(.55, .76, mid * .55 + small * .25 + .20 * shade + .16 * (1 - t) - .04) * r.get("moss", 1)
        lay([.52, .63, .33], w * .92 * m * roof * ~is_["copper"] * ~is_["slate"])
        lay([.79, .78, .43], w * .95 * m * roof * is_["slate"])              # slate is blue: on it moss has to be browner to read as moss
    # soot: on the stack below its mouth, and on the roof beside it
    for s in smoke:
        d = np.maximum(0, np.hypot(p[:, 0] - s[0], p[:, 2] - s[2]) - r.get("stack", 0))
        down = s[1] - p[:, 1]
        a = (1 - sm(.5, 1.0, d)) * (1 - sm(.3, r.get("stack", 0) * 2 + 2.0, down + .8 * (small - .5))) * (down > -1.2)
        lay([.36, .34, .33], w * r.get("soot", 1) * .85 * a * any_)
        lay([.55, .535, .52], w * r.get("soot", 1) * .6 * roof * (1 - sm(.6, 2.6, d + 1.2 * (mid - .5))))
    for x0, x1, y0, y1, z0, z1 in r.get("sooty", []):                       # a forge mouth, a kiln door: dark there
        c, e = np.array([x0 + x1, y0 + y1, z0 + z1]) / 2, np.array([x1 - x0, y1 - y0, z1 - z0]) / 2
        d = np.linalg.norm(np.maximum(0, np.abs(p - c) - e), axis=1)
        lay([.34, .32, .31], w * .85 * (1 - sm(0, .7, d + .4 * (small - .5))) * any_)
    return f


def hip(h, p, n, uv, tiles):
    """Lays a hip roof's tiles again where they ran out and smeared into stripes (the manor): each slope goes out from its
    middle, both ways. Where the picture sits changes, never a point of the roof."""
    x0, y0, x1, y1 = tiles[h["tile"]]
    tiled = (n[:, 1] > .5) & (n[:, 1] < .95) & (uv[:, 0] >= x0) & (uv[:, 0] <= x1) & (1 - uv[:, 1] >= y0) & (1 - uv[:, 1] <= y1)
    on = tiled & (p[:, 1] > h["from"]) & (np.abs(p[:, 0]) < h["half"] + .05) & (np.abs(p[:, 2]) < h["half"])
    along = np.abs(np.where(np.abs(n[:, 2]) > np.abs(n[:, 0]), p[:, 0], p[:, 2])) / h["half"]
    out = uv.copy()
    out[on, 0] = x0 + (.01 + .97 * along[on]) * (x1 - x0)
    y, v = h["wing"]                                                        # the back wing's roof: every row of it had got the same strip
    on = tiled & (p[:, 1] <= h["from"])
    out[on, 1] = np.interp(p[on, 1], y, np.array(v) / 512)
    return out


# ------------------------------------------------------------------ the file
def _rot(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def age(data, r, name):
    """The model's bytes, aged as `r` (its entry in ages.json) says."""
    seed = zlib.crc32(name.encode()) % 100_000
    jl = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + jl])
    if j["asset"].get("extras", {}).get("aged"):
        raise ValueError(f"{name} is aged already: start from the model as Blender made it")
    blob = data[28 + jl:]
    views = j["bufferViews"]
    parts = [bytearray(blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]) for v in views]

    def read(i):
        a = j["accessors"][i]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        v = np.frombuffer(bytes(parts[a["bufferView"]]), TYPES[a["componentType"]], a["count"] * k, a.get("byteOffset", 0)).reshape(-1, k)
        return v / np.iinfo(v.dtype).max if a.get("normalized") else v.astype(float)
    tiles = tiles_of(r["script"])
    # the sheet, and the straw's own little picture (its outline untouched)
    jpg = None
    for im in j["images"]:
        a = Image.open(io.BytesIO(bytes(parts[im["bufferView"]])))
        if im["mimeType"] == "image/jpeg":
            jpg, art, was = im["bufferView"], sheet(np.asarray(a.convert("RGB")) / 255, tiles, r, seed), len(parts[im["bufferView"]])
        elif im["name"] == "house_straw":
            a = np.asarray(a.convert("RGBA")) / 255
            a[..., :3] = np.clip(old_thatch(a[..., :3], r["wear"] * r.get("by", {}).get("thatch", 1), seed + 7), 0, 1)
            o = io.BytesIO()
            Image.fromarray((a * 255).round().astype(np.uint8)).quantize(256, method=Image.Quantize.FASTOCTREE).save(o, "PNG", optimize=True)
            parts[im["bufferView"]] = bytearray(o.getvalue())
    # every mesh where it stands
    places = []

    def go(i, M, S):
        nd = j["nodes"][i]
        R = _rot(nd.get("rotation", [0, 0, 0, 1])) * np.array(nd.get("scale", [1, 1, 1]))
        M2, t = M @ R, M @ np.array(nd.get("translation", [0, 0, 0]), float) + S
        places.append((nd, M2, t))
        for c in nd.get("children", []):
            go(c, M2, t)
    for i in j["scenes"][j.get("scene", 0)]["nodes"]:
        go(i, np.eye(3), np.zeros(3))
    smoke = [t for nd, _, t in places if nd.get("name", "").startswith("smoke_point")] + r.get("smoke", [])
    names, done = list(tiles), set()
    for nd, M, t in places:
        for pr in j["meshes"][nd["mesh"]]["primitives"] if "mesh" in nd else []:
            at = pr["attributes"]
            if at["COLOR_0"] in done:
                continue
            done.add(at["COLOR_0"])
            p, n = read(at["POSITION"]) @ M.T + t, read(at["NORMAL"]) @ M.T
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
            uv = read(at["TEXCOORD_0"])
            if r.get("hip"):
                uv = hip(r["hip"], p, n, uv, tiles)
                parts[j["accessors"][at["TEXCOORD_0"]]["bufferView"]] = bytearray(uv.astype(np.float32).tobytes())
            cls = np.full(len(p), "plain", object)
            if j["materials"][pr["material"]]["name"] == "straw":
                cls[:] = "thatch"
            else:
                for k in names:
                    x0, y0, x1, y1 = tiles[k]
                    c = r.get("tiles", {}).get(k, CLASS.get(k, "leave"))
                    cls[(uv[:, 0] >= x0) & (uv[:, 0] <= x1) & (1 - uv[:, 1] >= y0) & (1 - uv[:, 1] <= y1)] = c
                cls[(p[:, 1] < .06) & (n[:, 1] > .9)] = "leave"             # the ground it stands on
            f = broad(p, n, cls, r, seed, smoke)
            a = j["accessors"][at["COLOR_0"]]
            buf = np.frombuffer(bytes(parts[a["bufferView"]]), np.uint8).reshape(-1, 4).copy()
            buf[:, :3] = np.clip(buf[:, :3] * f, 0, 255).round()
            parts[a["bufferView"]] = bytearray(buf.tobytes())
    j["asset"].setdefault("extras", {})["aged"] = r["age"]
    room = LIMIT - 400 - sum(len(x) + 3 for i, x in enumerate(parts) if i != jpg) - jl
    for q in (90, 86, 82, 78, 74, 70, 66, 62, 58):
        o = io.BytesIO()
        Image.fromarray((art * 255).round().astype(np.uint8)).save(o, "JPEG", quality=q, optimize=True)
        if len(o.getvalue()) <= min(room, max(1.45 * was, 150_000 if art.shape[0] > 512 else 90_000)):
            break
    parts[jpg] = bytearray(o.getvalue())
    new = bytearray()
    for v, x in zip(views, parts):
        v["byteOffset"], v["byteLength"] = len(new), len(x)
        new += x + b"\0" * (-len(x) % 4)
    j["buffers"][0]["byteLength"] = len(new)
    js = json.dumps(j, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    return (struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(new)) + struct.pack("<II", len(js), 0x4E4F534A) + js
            + struct.pack("<II", len(new), 0x004E4942) + bytes(new)), q


def main(argv):
    src, dst = argv[argv.index("--from") + 1], argv[argv.index("--to") + 1]
    want = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in ("--from", "--to"))]
    ages = json.load(open(os.path.join(HERE, "ages.json"), encoding="utf8"))["models"]
    made = json.load(open(os.path.join(HERE, "..", "..", "data", "components.json"), encoding="utf8"))["buildingModel"]["heroes"]["models"]
    os.makedirs(dst, exist_ok=True)
    for m in want or ages:
        if "wear" not in ages[m]:
            continue
        ages[m]["script"] = os.path.basename(made[m]["script"])
        out, q = age(open(os.path.join(src, m + ".glb"), "rb").read(), ages[m], m)
        open(os.path.join(dst, m + ".glb"), "wb").write(out)
        print(m, len(out), "jpeg", q)


if __name__ == "__main__":
    main(sys.argv[1:])
