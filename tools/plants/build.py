"""
Make the plants: python3 tools/plants/build.py [id ...] [--look folder]

Writes docs/world/models/plants/<id>.glb, <id>-s.glb and .../index.json. Needs numpy and pillow, no Blender and no network.
Nodes in a file are named <variant>.<level>.<part>: level near, mid or far; part wood, leaf, bloom (flowering plants), twig (bare trees only).
A far plant is two flat pictures, its leaf and its wood, that the game turns to face you.
<id>-s.glb is the SMALL file, for a phone and for a plant there is little of: the first variant alone, its pictures half the size.
README.md beside this is how a new plant is made.
"""
import sys, os, io, json, struct
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grow as G, leaves as LV
from raster import raster, shrink
from plants import PLANTS
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); OUT = os.path.join(ROOT, 'docs/world/models/plants')
VARIANTS, CELL, BARK, SEED = 3, 256, 256, 1210
FAR = [(.75, 128, 256), (1.5, 192, 192), (9, 256, 160)]  # a flat picture's width and height in dots, by how wide the plant is for its height: a spire's is a tall one


def sheets(name, R, rand):
    if R['form'] == 'tuft':
        cells = [getattr(LV, R['sheet'])(rand, CELL, h) for h in ((0, 3, 5, 2) if R['sheet'] == 'grass_card' else range(4))]; both = isinstance(cells[0], tuple)
        return dict(leaf=LV.sheet([c[0] for c in cells], CELL), bloom=LV.sheet([c[1] for c in cells], CELL)) if both else dict(leaf=LV.sheet(cells, CELL))
    draw = getattr(LV, R['sheet']); cells = [getattr(LV, R['above'])(rand, CELL) if 'above' in R and k > 1 else draw(rand, CELL) for k in range(4)]; both = isinstance(cells[0], tuple); S = dict(leaf=LV.sheet([c[0] for c in cells] if both else cells, CELL), wood=LV.bark(rand, R['bark'], BARK))
    if both: S['bloom'] = LV.sheet([c[1] for c in cells], CELL)
    if 'twig' in R: S['twig'] = LV.sheet([LV.twig_spray(rand, CELL) for _ in range(4)], CELL)
    return S


def tree(R, rand):
    """One variant: {level: {part: mesh}}."""
    lumps, trunks = R['shape'](rand); stubs = trunks[1:] if 'stub' in R else []; goals, _ = G.points_in(rand, lumps, R['goals'])
    pos, par = G.skeleton(rand, trunks, goals, R.get('step', .028), R['kill'], R['wander'], R['droop']); r, kids = G.radii(pos, par, R['trunk']); r = G.stub(pos, par, r, stubs, R.get('stub', 0)); pos = G.settle(pos, par, r)
    # stand 1 tall, foot on the ground
    top = max((c[1] + q[1] for c, q in lumps)); k = 1 / (max(top, pos[:, 1].max()) + R.get('over', 0)); pos = pos * k; lumps = [(c * k, q * k) for c, q in lumps]; r = r * k
    tint = None
    if 'warm' in R: y, w = R['warm']; tint = lambda p, _r: 1 + (np.array(w) - 1) * np.clip((p[1] - y + .08) / .16, 0, 1)
    if 'dark' in R: d_, w_ = R['dark']; tint = lambda p, _r: np.ones(3) * (w_ + (1 - w_) * np.clip((_r - d_ * .6) / (d_ * .4), 0, 1))  # a birch's thin wood is dark
    if 'swell' in R: q = np.array(R['swell']); n_ = len(np.arange(0, np.linalg.norm(np.diff(trunks[0], axis=0), axis=1).sum() + R.get('step', .028) * .5, R.get('step', .028))); r[:n_] = np.maximum(r[:n_], np.interp(pos[:n_, 1], q[:, 0], q[:, 1]))  # a bottle is as fat as it is told
    dome = R['trunk'] * 1.2 * k if 'swell' in R else None
    side = lambda big, few: (lambda a: max(3 if few else 4, min(R.get('sides', 0) if a > R['trunk'] * 1.05 and 'sides' in R else big, int(round(a / R['trunk'] * big + 2.2)))))
    ph = rand.uniform(0, 6)
    out = dict(near=dict(wood=G.wood(pos, par, r, R.get('fine', .006), side(9, 0), .006, R['flare'], R.get('bark_v', 4.6), tint, roots=R.get('roots', 5), phase=ph, dome=dome)), mid=dict(wood=G.wood(pos, par, r, R.get('mid_fine', min(.012, R['trunk'] * .62)), side(5, 1), .014, R['flare'] * .6, R.get('bark_v', 4.6), tint, roots=R.get('roots', 5), phase=ph, dome=dome)))
    i, along = G.tips(pos, par, r, kids, R.get('thin', .0075)); P = pos[i]; C = np.array([c for c, _ in lumps]); Q = np.array([q for _, q in lumps])
    own = (np.linalg.norm((P[:, None] - C) / Q, axis=2)).argmin(1); rel = np.linalg.norm((P - C[own]) / Q[own], axis=1); ok = (rel > .35) & (rel < 1.7) & (P[:, 1] > R.get('clear', 0)); P, along, own, thick = P[ok], along[ok], own[ok], r[i][ok]
    F = R['leaf']; crown = (R['crown'][0] * 1., R['crown'][1])
    def dress(part, n, size, cells, f, m=None, on=0, **kw):
        some = np.where(thick >= on)[0]; j = some[G.spread_pick(rand, P[some], n)]; o = G.unit((P[j] - C[own[j]]) / Q[own[j]]); rnd = G.unit(rand.normal(size=(len(j), 3)))
        v = G.unit(along[j] * f.get('along', .5) + o * f['out'] + rnd * .7 * abs(f['up'] - 0 if f['up'] > 0 else .35) ** 0 * .55 + np.array([0, 1., 0]) * f['up'] * (1.6 if f['up'] < 0 else 1)); face = G.unit(o + np.array([0, .35 if f['up'] >= 0 else 0, 0]) + rnd * .3 + np.array([0, 1., 0]) * f.get('lay', 0) * 4)
        low = R.get('clear', 0); v = np.where((P[j][:, 1:2] + v[:, 1:2] * size[1] < low + .02), G.unit(v * [1, 0, 1] + [0, .35, 0]), v)  # nothing hangs into the way of a head
        big = rand.uniform(*size, len(j)) * (1 - f.get('by_height', 0) * np.clip(P[j][:, 1], 0, 1) ** 1.5)  # a spire's sprays are smaller toward the top
        return G.cards(rand, P[j], v, face, big, cells, crown, lumps, own[j], grid=1, m=m, spin=f['spin'], **kw)
    if 'above' not in R: out['near']['leaf'] = dress('leaf', F['near'], F['size'], LV.CELLS, F)
    if 'above' in R:  # a tiered conifer: the pictures are whole boughs, laid along the boughs themselves
        L = [np.asarray(l) * k for l in trunks]; out['near']['leaf'] = G.boughs(rand, L, LV.CELLS); out['mid']['leaf'] = G.boughs(rand, L, LV.CELLS, wide=1.3, every=2)
    b = R['mid']; out['mid']['leaf'] = out['mid'].get('leaf') or dress('leaf', b['cards'], (F['size'][0] * b['size'], F['size'][1] * b['size']), LV.CELLS, F)
    if 'bloom' in R:  # blossom is the same cards over again with the flowers' picture on: only the ones at the top and outside
        for lv in ('near', 'mid'): out[lv]['bloom'] = G.some_cards(out[lv]['leaf'], R['bloom'], crown)
    if 'twig' in R:
        t = dict(F, out=.45, up=-1. if R['twig'].get('hang') else .3, spin=1.); fine = R.get('fine', .006)  # a twig grows only from wood that is drawn, or it hangs in the air
        out['near']['twig'] = dress('twig', R['twig']['near'], R['twig']['size'], LV.CELLS, t, dark=.8, on=fine); out['mid']['twig'] = dress('twig', 55, tuple(1.5 * s for s in R['twig']['size']), LV.CELLS, t, dark=.8, on=fine)
    return out


def palm(R, rand):
    """One bare stem and a round head of feathers: each frond a long card folded along its rib, arching from upright at the top to hanging below."""
    top = R['tall']; lean = rand.normal(size=2) * .02; Y = np.linspace(0, top + .015, 26); pos = np.c_[lean[0] * Y ** 2, Y, lean[1] * Y ** 2]; t = Y / top; r = R['trunk'] * (1 - .16 * np.minimum(1, t * 2) + .62 * np.clip((t - .82) / .12, 0, 1)); par = np.arange(-1, 25); out = {}; head = pos[-1] - [0, .012, 0]; ph = rand.uniform(0, 6)
    pos = np.r_[pos, [pos[-1] + [0, .045, 0]]]; r = np.r_[r, R['trunk'] * .8]; par = np.r_[par, 25]; n = R['fronds']['near']; spin = rand.uniform(0, 6.28)
    fr = [((k + .5) / n, spin + k * 2.39996 + rand.normal() * .12, rand.uniform(.88, 1.08), rand.integers(4), rand.normal() * .25) for k in range(n)]  # 0 the newest, upright; 1 the oldest, hanging
    for level in ('near', 'mid'):
        every = n / R['fronds'][level]; seg = 6 if level == 'near' else 3; m = G.Mesh()
        for k in range(R['fronds'][level]):
            age, a, big, c, roll = fr[int(k * every)]; d = np.array([np.cos(a), 0, np.sin(a)]); s = np.array([-d[2], 0, d[0]]); L = R['reach'] * big * (.80 + .20 * min(1, age * 4)); up = 1.42 - 2.05 * age ** .85; w = R['wide'] * L * (1.0 if level == 'near' else 1.25); P, U = [], []; p = head + d * .010; cell = LV.CELLS[c]; an = up; T = np.linspace(0, 1, seg + 1); fold = .42 if level == 'near' else 0
            for i, q in enumerate(T):
                an_ = up - (1.0 + .12 * (1 - age)) * q ** 1.35; 
                if i: p = p + (d * np.cos((an + an_) / 2) + np.array([0, 1., 0]) * np.sin((an + an_) / 2)) * L / seg
                an = an_; nrm = -d * np.sin(an) + np.array([0, 1., 0]) * np.cos(an); S = s * np.cos(roll) + nrm * np.sin(roll); N = nrm * np.cos(roll) - s * np.sin(roll)
                for e in (-.5, 0, .5) if level == 'near' else (-.5, .5): P.append(p + S * w * e + N * abs(e) * w * fold); U.append([cell[0] + cell[2] * (e + .5), cell[1] + cell[3] * (1 - q)])
            P = np.array(P); q = 3 if level == 'near' else 2; f = [t_ for i in range(seg) for j in range(q - 1) for t_ in ([i * q + j, i * q + j + 1, i * q + j + q], [i * q + j + 1, i * q + j + q + 1, i * q + j + q])]
            o = (P - head) / R['reach']; N = G.unit(o * [.8, .6, .8] + [0, .55, 0]); g = (.60 + .45 * np.clip(np.linalg.norm(o, axis=1), 0, 1)) * (1.06 - .34 * age) * rand.uniform(.92, 1.06); m.add(P, N, U, np.repeat(g[:, None], 3, 1), f)
        near = level == 'near'; out[level] = dict(wood=G.wood(pos, par, r, .001, lambda a: 10 if near else 5, .004 if near else .012, .35, R.get('bark_v', 9.), phase=ph), leaf=m)
    k = 1 / (max(m_.arrays()[0][:, 1].max() for m_ in out['near'].values()) + R.get('over', 0))
    for lv in out.values():
        for m_ in lv.values(): m_.p = [p * k for p in m_.p]
    return out


def tuft(R, rand):
    """Bent cards of blades standing round a middle, each leaning a little out."""
    out = {}
    for level in ('near', 'mid'):
        n = R['grass'][level]; m = G.Mesh(); a0 = rand.uniform(0, 6.28)
        for k in range(n):
            a = a0 + k * np.pi / n * (1 if level == 'mid' else 2) + rand.normal() * .15; d = np.array([np.cos(a), 0, np.sin(a)]); s = np.array([-d[2], 0, d[0]]); w = rand.uniform(.95, 1.15); h = rand.uniform(.82, 1.0) if k else 1.0; w *= R.get('wide', 1); off = .07 if level == 'near' else 0; lean = rand.uniform(.10, .24) * R.get('lean', 1) if level == 'near' else 0
            c = LV.CELLS[(k + 1) % 4]; rows = np.linspace(0, 1, 4 if level == 'near' else 2); P, U = [], []
            for t in rows:
                for e in (-.5, 0, .5) if level == 'near' else (-.5, .5): P.append(d * (off + lean * t ** 1.7 - .10 * abs(e) * 2) + s * w * e + np.array([0, h * t, 0])); U.append([c[0] + c[2] * (e + .5), c[1] + c[3] * (1 - t)])
            P = np.array(P); q = 3 if level == 'near' else 2; f = [[i * q + j, i * q + j + 1, i * q + j + q] for i in range(len(rows) - 1) for j in range(q - 1)] + [[i * q + j + 1, i * q + j + q + 1, i * q + j + q] for i in range(len(rows) - 1) for j in range(q - 1)]
            N = G.unit(np.array([0, 1., 0]) + P * np.array([.7, .1, .7])); g0 = R.get('foot', .42); g = g0 + (1 - g0) * np.clip(P[:, 1:2] / .55, 0, 1); straw = np.clip((P[:, 1:2] - .35) / .6, 0, 1) * R.get('straw', 1); m.add(P, N, U, g * (1 + straw * np.array([[.16, .06, -.10]])), f)
        out[level] = dict(leaf=m, **({'bloom': m} if R['sheet'] != 'grass_card' else {}))
    return out


def far_size(hw): return next((w, h) for most, w, h in FAR if 2 * hw / 1.04 <= most)


def far(parts, S):
    """The flat pictures: leaf and wood apart, so each keeps the species' own colour and a bare tree drops its leaf."""
    tex = {k: np.asarray(im.convert('RGBA')).astype('f4') / 255 for k, im in S.items()}; all_p = np.concatenate([m.arrays()[0] for k, m in parts.items() if k != 'twig']); hw = float(np.quantile(np.hypot(all_p[:, 0], all_p[:, 2]), .995)) * 1.02; box = (hw, 0., 1.04); pics = {}; px, k = far_size(hw)[1], 3
    pick = lambda names: [(i, parts[n].arrays(), tex[n]) for i, n in enumerate(names)]
    names = [n for n in ('wood', 'leaf') if n in parts]; col, who, _, nor = raster(pick(names), .6, px * k, box)
    for i, n in enumerate(names):
        if n == 'leaf': c, a = shrink(col, who == i, k); pics['leaf'] = (c, a)
    if 'bloom' in parts: col, who, _, _ = raster(pick(names) + [(9, parts['bloom'].arrays(), tex['bloom'], .004)], .6, px * k, box); pics['bloom'] = shrink(col, who == 9, k)
    if 'wood' in parts:
        w, who, _, _ = raster(pick(['wood']), .6, px * k, box); pics['wood'] = shrink(w, who >= 0, k)
        if 'twig' in parts: w, who, _, _ = raster(pick(['wood', 'twig']), .6, px * k, box); c, a = shrink(w, who >= 0, k); pics['twig'] = (c, np.clip(a * 1.5, 0, 1))
    return hw, pics


def far_card(hw, cell, crown_y):
    """A flat card, its normals bulged like the crown it is a picture of."""
    m = G.Mesh(); P, N, U = [], [], []; X, Y = np.linspace(-1, 1, 3), np.linspace(0, 1.04, 3)
    for y in Y:
        for x in X: P.append([x * hw, y, 0]); N.append(G.unit(np.array([x * .75, (y - crown_y) * .9 + .25, .75]))); U.append([cell[0] + cell[2] * (x + 1) / 2, cell[1] + cell[3] * (1 - y / 1.04)])
    f = [[a, a + 1, a + 3] for a in (0, 1, 3, 4)] + [[a + 1, a + 4, a + 3] for a in (0, 1, 3, 4)]; m.add(P, N, U, np.ones((9, 3)), f); return m


def glb(path, nodes, images):
    """nodes: (name, mesh, image name). Written by hand: small, exact and the same every time."""
    J = dict(asset=dict(version='2.0', generator='tools/plants/build.py'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], accessors=[], bufferViews=[]); B = bytearray()
    def view(b, target=None):
        while len(B) % 4: B.append(0)
        J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=len(b), **({'target': target} if target else {}))); B.extend(b); return len(J['bufferViews']) - 1
    def acc(a, comp, typ, target, norm=False, mm=False):
        d = dict(bufferView=view(a.tobytes(), target), componentType=comp, count=len(a), type=typ)
        if norm: d['normalized'] = True
        if mm: d['min'], d['max'] = a.min(0).tolist(), a.max(0).tolist()
        J['accessors'].append(d); return len(J['accessors']) - 1
    ids = {}
    for name, im in images.items():
        b = io.BytesIO(); im.save(b, 'PNG', optimize=True); J['images'].append(dict(bufferView=view(b.getvalue()), mimeType='image/png', name=name)); J['textures'].append(dict(source=len(J['images']) - 1, sampler=0)); clear = im.mode in ('RGBA', 'LA')
        J['materials'].append(dict(name=name, doubleSided=clear, pbrMetallicRoughness=dict(baseColorTexture=dict(index=len(J['textures']) - 1), metallicFactor=0, roughnessFactor=1), **(dict(alphaMode='MASK', alphaCutoff=.4) if clear else {}))); ids[name] = len(J['materials']) - 1
    for name, m, im in nodes:
        p, n, uv, c, f = m.arrays(); at = dict(POSITION=acc(p.astype('<f4'), 5126, 'VEC3', 34962, mm=True), NORMAL=acc(np.c_[np.round(n * 127), np.zeros(len(n))].astype('i1'), 5120, 'VEC3', 34962, True), TEXCOORD_0=acc(uv.astype('<f4'), 5126, 'VEC2', 34962), COLOR_0=acc(np.c_[np.round(np.clip(c / 1.4, 0, 1) * 255), np.full(len(c), 255)].astype('u1'), 5121, 'VEC4', 34962, True))
        J['bufferViews'][J['accessors'][at['NORMAL']]['bufferView']]['byteStride'] = 4
        J['meshes'].append(dict(name=name, primitives=[dict(attributes=at, indices=acc(f.reshape(-1).astype('<u2'), 5123, 'SCALAR', 34963), material=ids[im])])); J['nodes'].append(dict(name=name, mesh=len(J['meshes']) - 1)); J['scenes'][0]['nodes'].append(len(J['nodes']) - 1)
    while len(B) % 4: B.append(0)
    J['buffers'] = [dict(byteLength=len(B))]; j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    with open(path, 'wb') as h: h.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(B)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(B), b'BIN\0') + bytes(B))


def halved(im):
    """Half the size, each channel on its own: Pillow would darken the colour kept under the clear parts, and the edges with it."""
    return Image.merge(im.mode, [c.resize((im.width // 2, im.height // 2), Image.BOX) for c in im.split()])


def mb(images):
    """What a file's pictures take on the graphics card: four bytes a dot, and a third more for the smaller copies."""
    return round(sum(im.width * im.height * 4 * 4 / 3 for im in images.values()) / 1048576, 2)


def grey(im): return im.convert('LA') if im.mode == 'RGBA' else im.convert('L')


def look(name, all_v, S, folder):
    """A quick sheet: each variant near from two sides, then mid, then bare."""
    LEAF = {'english-oak': '#74947B', 'scots-pine': '#688575', 'river-red-gum': '#769388', 'lentisk': '#637F70', 'wild-oat': '#A0A47B', 'stone-pine': '#6B8A70', 'rosemary': '#7F958F', 'beech': '#6E8A66', 'silver-birch': '#93A370', 'date-palm': '#74877A', 'creeping-thistle': '#6B8570', 'baobab': '#7E956F'}.get(name, '#5F7C6C'); WOOD = {'scots-pine': '#876A5A', 'river-red-gum': '#C0BCB5', 'stone-pine': '#8A705C', 'oleander': '#9A9284', 'beech': '#A3A29B', 'silver-birch': '#E2DED4', 'date-palm': '#8A7A66', 'baobab': '#A8958B'}; BLOOM = {'rosemary': '#8C86B8', 'creeping-thistle': '#A077A0'}.get(name, '#C98079'); WOOD = WOOD.get(name, '#625745'); rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    tex = {k: np.asarray(im.convert('RGBA')).astype('f4') / 255 for k, im in S.items()}; row = []; hw = 1.0 if name == 'lentisk' else .72 if name == 'rosemary' else .68; leafy = ('wood', 'leaf', 'bloom')
    shots = [(v, 'near', 0., leafy) for v in all_v] + [(all_v[0], 'near', 1.6, leafy), (all_v[0], 'mid', 0., leafy)] + ([(all_v[0], 'near', 0., ('wood', 'twig'))] if 'twig' in S else [(all_v[0], 'near', 0., ('wood',))] if 'wood' in S else [])
    for v, lv, yaw, names in shots:
        names = [n for n in names if n in v[lv]]; c, who, _, n = raster([(i, v[lv][q].arrays(), tex[q], .004 * (q == 'bloom')) for i, q in enumerate(names)], yaw, 900, (hw, -.02, 1.12)); tint = np.array([rgb(LEAF if q == 'leaf' else BLOOM if q == 'bloom' else WOOD) for q in names] + [[1, 1, 1]]) ** 2.2; n = G.unit(n); lit = .62 + .75 * np.clip(n @ G.unit(np.array([.5, .75, .45])), 0, 1); rgbv = np.clip(np.clip(c, 0, 2) ** 2.2 * tint[who] * lit[..., None] * 1.35, 0, 1) ** (1 / 2.2); rgbv, a = shrink(rgbv, who >= 0, 2); row.append(rgbv * a[..., None] + np.array([.90, .89, .84]) * (1 - a[..., None]))
    n = 3; row += [row[0] * 0 + .9] * (-len(row) % n); im = np.concatenate([np.concatenate(row[i:i + n], 1) for i in range(0, len(row), n)], 0); Image.fromarray((im * 255).astype('u1')).save(os.path.join(folder, name + '.jpg'), quality=88)


def main(argv):
    folder = argv[argv.index('--look') + 1] if '--look' in argv else None; ids = [a for a in argv if a in PLANTS] or list(PLANTS); os.makedirs(OUT, exist_ok=True); ix = os.path.join(OUT, 'index.json'); index = json.load(open(ix)) if os.path.exists(ix) else {}
    for name in ids:
        R = PLANTS[name]; seed = SEED + sum(map(ord, R.get('seed', name))); S = sheets(name, R, np.random.default_rng(seed)); nodes, V, pics = [], [], []
        for v in range(VARIANTS):
            rand = np.random.default_rng(seed * 10 + v); T = dict(tuft=tuft, palm=palm).get(R['form'], tree)(R, rand); V.append(T); hw, pic = far(T['near'], S); pics.append((hw, pic))
            for lv, parts in T.items():
                for part, m in parts.items(): nodes.append((f'{v}.{lv}.{part}', m, part))
        images = {k: grey(im) for k, im in S.items()}; kinds = list(pics[0][1]); w, H = far_size(max(hw for hw, _ in pics)); atlas = Image.new('RGBA', (w * VARIANTS, H * len(kinds)))
        for v, (hw, pic) in enumerate(pics):
            for j, kind in enumerate(kinds):
                c, a = pic[kind]; im = Image.fromarray((np.clip(np.concatenate([c, np.minimum(a * 1.25, 1)[..., None]], -1), 0, 1) * 255).astype('u1'), 'RGBA'); im = LV.bleed(im.resize((w - 4, H - 4), Image.LANCZOS)); atlas.paste(im, (v * w + 2, j * H + 2))
                m = far_card(hw, ((v * w + 2) / atlas.width, (j * H + 2) / atlas.height, (w - 4) / atlas.width, (H - 4) / atlas.height), .5); nodes.append((f'{v}.far.{kind}', m, 'far'))
        few = [n for n in nodes if n[0].startswith('0.') and '.far.' not in n[0]] + [(f'0.far.{kind}', far_card(pics[0][0], (2 / w, (j * H + 2) / atlas.height, (w - 4) / w, (H - 4) / atlas.height), .5), 'far') for j, kind in enumerate(kinds)]
        less = {k: halved(im) for k, im in images.items()}; less['far'] = atlas.crop((0, 0, w, atlas.height)); glb(os.path.join(OUT, name + '-s.glb'), few, less)
        images['far'] = atlas; path = os.path.join(OUT, name + '.glb'); glb(path, nodes, images)
        tri = {lv: {p: int(np.mean([T[lv][p].tris for T in V])) for p in V[0][lv]} for lv in V[0]}; index[name] = dict(form=R['form'], variants=VARIANTS, triangles=tri, kB=os.path.getsize(path) // 1024, pictureMB=[mb(images), mb(less)]); print(name, tri, index[name]['kB'], 'kB', *index[name]['pictureMB'], 'MB of pictures', flush=True)
        if folder: look(name, V, S, folder)
    json.dump(dict(sorted(index.items())), open(ix, 'w'), indent=1); open(ix, 'a').write('\n')


if __name__ == '__main__': main(sys.argv[1:])
