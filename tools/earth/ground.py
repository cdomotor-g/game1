#!/usr/bin/env python3
"""Sample the real ground under every place the 3D world can stand on.

    python3 tools/earth/ground.py            # every site that has no samples yet
    python3 tools/earth/ground.py --all      # every site, again
    python3 tools/earth/ground.py vale rome  # just these
    python3 tools/earth/ground.py --roads    # also every road marked as read, again

A road (a route in data/places.json that carries `read`) is sampled as
well: its line between its two places is cut into stretches of
data/ground.json roads.stretchKm, and each stretch is sampled like a small site,
centred on its middle, into data/earth/roads/<route>.samples.json. A road is
fetched with its places, or alone with --roads; tools/build-ground.mjs reads it.

A person runs this, like fetch-earth.mjs and relief.py: it is the one step that
needs the network, and CI never runs it. It writes
data/earth/ground/<site>.samples.json - a grid of real heights and a grid of
satellite colour, nothing classified - and everything after that is a rule in
data/ground.json, run by docs/js/ground.js.

The sites are never listed here. They are every place in data/places.json with
an `earth` anchor, and every harbour on every real-Earth region board (a map in
data/maps/ with commission.earth and settlements, other than the Atlas), read
off the board's own commission so its latitude and longitude are the real ones.

Needs: numpy, pillow.
"""

import base64, io, json, math, os, sys, time, urllib.request
import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
DATA = os.path.join(ROOT, 'data')
OUT = os.path.join(DATA, 'earth', 'ground')
ROADS = os.path.join(DATA, 'earth', 'roads')


def read(p):
    with open(p, encoding='utf8') as f:
        return json.load(f)


def sites():
    out = []
    for pl in read(os.path.join(DATA, 'places.json'))['places']:
        if pl.get('earth'):
            out.append({'id': pl['id'], 'name': pl['name'], 'lat': pl['earth']['lat'], 'lon': pl['earth']['lon'], 'from': 'places'})
    mdir = os.path.join(DATA, 'maps')
    for f in sorted(os.listdir(mdir)):
        m = read(os.path.join(mdir, f))
        e = (m.get('commission') or {}).get('earth')
        if not e or m['id'] == 'earth-atlas' or not m.get('settlements'):
            continue
        real = {p['id']: p for p in e.get('places', [])}
        for s in m['settlements']:
            if s.get('harbour') and s['id'] in real:
                p = real[s['id']]
                # a harbour also given a near neighbour in places.json is one site: the board's record wins (it knows the hex)
                out = [x for x in out if x['id'] != s['id']]
                out.append({'id': s['id'], 'name': s['name'], 'lat': p['lat'], 'lon': p['lon'], 'from': m['id'], 'col': s.get('col'), 'row': s.get('row')})
    return out


CACHE = {}


def fetch(url, tries=4):
    if url in CACHE:
        return CACHE[url]
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'game1-ground-sampler'})
            b = urllib.request.urlopen(req, timeout=40).read()
            CACHE[url] = b
            return b
        except Exception as e:  # noqa: BLE001
            if k == tries - 1:
                raise
            time.sleep(1.5 * (k + 1))


def merc(lat, lon, z):
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * n
    return x * 256, y * 256


def sampler(src, lats, lons, decode):
    """Bilinear sample of a slippy-map source at every (lat, lon), as float arrays."""
    z = src['zoom']
    px, py = merc(lats, lons, z)
    tx0, tx1 = int(np.floor(px.min() / 256)), int(np.floor(px.max() / 256)) + 1
    ty0, ty1 = int(np.floor(py.min() / 256)), int(np.floor(py.max() / 256)) + 1
    tiles = []
    for ty in range(ty0, ty1 + 1):
        row = []
        for tx in range(tx0, tx1 + 1):
            url = src['url'].replace('{z}', str(z)).replace('{x}', str(tx)).replace('{y}', str(ty))
            row.append(decode(Image.open(io.BytesIO(fetch(url)))))
        tiles.append(np.concatenate(row, axis=1))
    mosaic = np.concatenate(tiles, axis=0)
    fx, fy = px - tx0 * 256 - 0.5, py - ty0 * 256 - 0.5
    x0, y0 = np.clip(np.floor(fx).astype(int), 0, mosaic.shape[1] - 2), np.clip(np.floor(fy).astype(int), 0, mosaic.shape[0] - 2)
    ax, ay = np.clip(fx - x0, 0, 1)[..., None], np.clip(fy - y0, 0, 1)[..., None]
    m = mosaic
    return (m[y0, x0] * (1 - ax) * (1 - ay) + m[y0, x0 + 1] * ax * (1 - ay) + m[y0 + 1, x0] * (1 - ax) * ay + m[y0 + 1, x0 + 1] * ax * ay)


def terrarium(im):
    a = np.asarray(im.convert('RGB'), dtype=np.float64)
    return (a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768)[..., None]


def rgb(im):
    return np.asarray(im.convert('RGB'), dtype=np.float64)


def km_between(a, b):
    r = math.radians
    x = math.sin(r(b['lat'] - a['lat']) / 2) ** 2 + math.cos(r(a['lat'])) * math.cos(r(b['lat'])) * math.sin(r(b['lon'] - a['lon']) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(x))


def roads():
    """Every route whose ground is read, with its two ends' latitude and longitude."""
    pl = read(os.path.join(DATA, 'places.json'))
    at = {p['id']: p.get('earth') for p in pl['places']}
    out = []
    for r in pl.get('routes', []):
        if r.get('read') and all(at.get(x) for x in r['between']):
            out.append({'id': r['id'], 'between': r['between'], 'a': at[r['between'][0]], 'b': at[r['between'][1]]})
    return out


def sample_road(road, spec):
    """The road's line cut into stretches; each sampled square, a stretch on a side, round its middle."""
    rd = spec['roads']
    km = km_between(road['a'], road['b'])
    n = max(1, round(km / rd['stretchKm']))
    ext = spec['extent']
    cell_km = ext['realRadiusKm'] * 2 / ext['coverCells']
    hcell_km = ext['realRadiusKm'] * 2 / ext['heightCells']
    half = km / n / 2
    stretches = []
    for k in range(n):
        f = (k + 0.5) / n
        mid = {'lat': road['a']['lat'] + (road['b']['lat'] - road['a']['lat']) * f, 'lon': road['a']['lon'] + (road['b']['lon'] - road['a']['lon']) * f}
        cn, hn = max(8, round(half * 2 / cell_km)), max(6, round(half * 2 / hcell_km))
        hl, hg = grid(mid, hn, half)
        h = sampler(spec['sources']['elevation'], hl, hg, terrarium)[..., 0]
        cl, cg = grid(mid, cn, half)
        c = sampler(spec['sources']['imagery'], cl, cg, rgb)
        halves = np.clip(np.round(h * 2), -32768, 32767).astype('<i2')
        colour = np.clip(np.round(c), 0, 255).astype(np.uint8)
        stretches.append({
            'lat': round(mid['lat'], 5), 'lon': round(mid['lon'], 5), 'realRadiusKm': round(half, 4),
            'height': {'cells': hn, 'unit': 'half-metre', 'type': 'int16le', 'order': 'rows north to south', 'data': base64.b64encode(halves.tobytes()).decode()},
            'imagery': {'cells': cn, 'type': 'rgb8', 'order': 'rows north to south', 'data': base64.b64encode(colour.tobytes()).decode()},
        })
    return {
        '$generated': 'by tools/earth/ground.py - real samples along a road, never edited; read them with data/ground.json roads',
        'route': road['id'], 'between': road['between'], 'from': road['a'], 'to': road['b'], 'km': round(km, 2),
        'stretches': stretches,
        'credits': [spec['sources']['elevation']['credit'], spec['sources']['imagery']['credit']],
        'fetched': time.strftime('%Y-%m-%d'),
    }


def grid(site, n, radius_km):
    """Rows north to south, columns west to east, cell centres, in degrees."""
    k = (np.arange(n) + 0.5) / n * 2 - 1
    north = -k * radius_km * 1000
    east = k * radius_km * 1000
    lat = site['lat'] + north / 111320.0
    lats = np.repeat(lat[:, None], n, axis=1)
    lons = site['lon'] + east[None, :] / (111320.0 * np.cos(np.radians(lats)))
    return lats, lons


def sample(site, spec):
    ext = spec['extent']
    hl, hn = grid(site, ext['heightCells'], ext['realRadiusKm'])
    h = sampler(spec['sources']['elevation'], hl, hn, terrarium)[..., 0]
    cl, cn = grid(site, ext['coverCells'], ext['realRadiusKm'])
    c = sampler(spec['sources']['imagery'], cl, cn, rgb)
    halves = np.clip(np.round(h * 2), -32768, 32767).astype('<i2')
    colour = np.clip(np.round(c), 0, 255).astype(np.uint8)
    return {
        '$generated': 'by tools/earth/ground.py - real samples, never edited; classify them with data/ground.json',
        'site': site['id'], 'name': site['name'], 'lat': site['lat'], 'lon': site['lon'], 'from': site['from'],
        **({'col': site['col'], 'row': site['row']} if site.get('col') is not None else {}),
        'realRadiusKm': ext['realRadiusKm'],
        'height': {'cells': ext['heightCells'], 'unit': 'half-metre', 'type': 'int16le', 'order': 'rows north to south', 'data': base64.b64encode(halves.tobytes()).decode()},
        'imagery': {'cells': ext['coverCells'], 'type': 'rgb8', 'order': 'rows north to south', 'data': base64.b64encode(colour.tobytes()).decode()},
        'credits': [spec['sources']['elevation']['credit'], spec['sources']['imagery']['credit']],
        'fetched': time.strftime('%Y-%m-%d'),
    }


def main(argv):
    spec = read(os.path.join(DATA, 'ground.json'))
    os.makedirs(OUT, exist_ok=True)
    every = sites()
    names = [a for a in argv if not a.startswith('--')]
    todo = [s for s in every if (not names or s['id'] in names)]
    for s in todo:
        path = os.path.join(OUT, f"{s['id']}.samples.json")
        if os.path.exists(path) and '--all' not in argv and not names:
            continue
        out = sample(s, spec)
        with open(path, 'w', encoding='utf8') as f:
            json.dump(out, f, separators=(',', ':'))
            f.write('\n')
        print(f"{s['id']:14s} {s['lat']:8.3f} {s['lon']:8.3f}  {os.path.getsize(path) // 1024} KB")
    print(f"{len(every)} sites; samples in {os.path.relpath(OUT, ROOT)}")
    os.makedirs(ROADS, exist_ok=True)
    for r in roads():
        path = os.path.join(ROADS, f"{r['id']}.samples.json")
        wanted = '--roads' in argv or (names and any(x in names for x in r['between'])) or (not names and not os.path.exists(path))
        if not wanted:
            continue
        out = sample_road(r, spec)
        with open(path, 'w', encoding='utf8') as f:
            json.dump(out, f, separators=(',', ':'))
            f.write('\n')
        print(f"road {r['id']:20s} {out['km']:6.1f} km in {len(out['stretches'])} stretches  {os.path.getsize(path) // 1024} KB")


if __name__ == '__main__':
    main(sys.argv[1:])
