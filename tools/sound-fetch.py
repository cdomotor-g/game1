#!/usr/bin/env python3
"""
Real recordings for the 3D world: find them, cut them, keep the credits.

data/recordings.json `wanted` says, per voice (data/sound.json) or weather bed,
what to search for, what kind of sound it is and how long a clip should be.
This searches Freesound for CC0 sounds only (no rights reserved: nothing has to be
credited and nothing restricts the game - the credits are kept anyway), downloads
the good-quality preview of the likeliest few, finds the best piece of each - the
cleanest single event for a one-off sound, the steadiest stretch for a place
sound or the weather - checks it stands well clear of its own background, evens
out its loudness, fades its ends (a weather loop is crossfaded onto itself so it
has no seam) and writes it to docs/world/sounds/<id>.mp3. Then it writes what it
kept into `recordings`, with where on the source each clip starts and ends.

Downloads are cached in docs/world/proofs/sound/src/ (git-ignored). A person runs
this, like tools/earth/ground.py: it needs the network, and CI never runs it.

  python3 tools/sound-fetch.py                 # every wanted sound not yet recorded
  python3 tools/sound-fetch.py --drop moo-2 axe-1   # the designer dropped these by ear: refill their slots
  python3 tools/sound-fetch.py moo rain        # fill these voices' empty slots, keeping the clips they have
  python3 tools/sound-fetch.py --fresh moo     # throw this voice's clips away and pick again
  python3 tools/sound-fetch.py --cut           # re-cut and re-encode from the cache, no network

A dropped clip goes in `dropped` (its source and the stretch of it), so that
stretch is never cut again while the rest of the same source still may be - a
footstep recording gives three clips and one bad step is not three. A whole
source no clip should come from goes in `rejected`. Clips nobody dropped are
kept as they are: approval is never undone by a search.
"""
import html, json, os, re, subprocess, sys, time, urllib.parse, urllib.request, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data', 'recordings.json')
OUT = os.path.join(ROOT, 'docs', 'world', 'sounds')
SRC = os.path.join(ROOT, 'docs', 'world', 'proofs', 'sound', 'src')
SR = 44100
UA = {'User-Agent': 'game-sound-study/1.0 (CC0 sounds for a board game, credited)'}
HOP = 0.01


def footfall(w):
    """A footstep or a hoof: one recording of someone walking gives several clips, each a single fall."""
    return (w.get('voice') or '').startswith(('step-', 'hoof-'))


def key_of(w):
    return w.get('voice') or w.get('weather')


def load():
    return json.load(open(DATA))


def save(d):
    with open(DATA, 'w') as f:
        json.dump(d, f, indent=2, ensure_ascii=False)
        f.write('\n')


def get(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    for i in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read()
            return b if binary else b.decode('utf-8', 'replace')
        except Exception as e:
            if i == 4:
                raise
            time.sleep(4 + 4 * i)


# ------------------------------------------------------------------ search

def search(w):
    """Freesound's own search, filtered to CC0 and a length range: (id, title, author, seconds, preview, downloads)."""
    a, b = w['searchS']
    f = f'license:"Creative Commons 0" duration:[{a} TO {b}]'
    url = 'https://freesound.org/search/?' + urllib.parse.urlencode({'q': w['query'], 'f': f})
    page = get(url)
    time.sleep(1.5)
    out = []
    for block in page.split('class="bw-search__result"')[1:]:
        m = lambda p: (re.search(p, block) or [None, None])[1]
        sid, user, mp3 = m(r'data-sound-id="(\d+)"'), m(r'data-username="([^"]+)"'), m(r'data-mp3="([^"]+)"')
        lic = m(r'title="License: ([^"]+)"')
        if not (sid and mp3) or lic != 'Creative Commons 0':
            continue
        dl = m(r'title="(\d+) downloads"')
        out.append({
            'soundId': int(sid), 'author': user, 'title': html.unescape(m(r'data-title="([^"]*)"') or ''),
            'seconds': float(m(r'data-duration="([\d.]+)"') or 0), 'licence': 'CC0',
            'page': f'https://freesound.org/people/{user}/sounds/{sid}/',
            'preview': mp3.replace('-lq.mp3', '-hq.mp3'), 'downloads': int(dl or 0),
        })
    return out


def fetch_src(c):
    os.makedirs(SRC, exist_ok=True)
    mp3 = os.path.join(SRC, f'{c["soundId"]}.mp3')
    wav = os.path.join(SRC, f'{c["soundId"]}.wav')
    if not os.path.exists(wav):
        if not os.path.exists(mp3):
            open(mp3, 'wb').write(get(c['preview'], binary=True))
            time.sleep(1)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mp3, '-ac', '1', '-ar', str(SR), wav], check=True)
    return wav


def read_wav(path):
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    return x


# ------------------------------------------------------------------ the cut

def env_db(x):
    h = int(HOP * SR)
    n = len(x) // h
    if n == 0:
        return np.array([-120.0])
    e = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(axis=1)) + 1e-9
    return 20 * np.log10(e)


def highpass(x, fc=70):
    k = max(3, int(SR / fc))
    return x - np.convolve(x, np.ones(k) / k, mode='same')


def best_shot(x, w):
    """The cleanest events: loud over the clip's own floor, whole, of a usable length. [(from, to, score)]"""
    lo, hi = w['lenS']
    e = env_db(highpass(x))
    floor, top = max(-70.0, np.percentile(e, 15)), e.max()
    thr = max(floor + 12, top - 32)
    on = e > thr
    gap = 0.08 if footfall(w) else 0.3
    segs, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and (on[j] or (j + int(gap / HOP) < len(on) and on[j:j + int(gap / HOP)].any())):
                j += 1
            segs.append((i, j))
            i = j
        else:
            i += 1
    out = []
    for a, b in segs:
        pk = e[a:b].max()
        # the tail: on until it has fallen 36 dB from its own peak, or 0.4 s
        t = b
        while t < len(e) and e[t] > pk - 36 and (t - b) * HOP < 0.4:
            t += 1
        s0, s1 = max(0, a * HOP - 0.02), t * HOP
        if s1 - s0 > hi:
            s1 = s0 + hi
        if s1 - s0 < lo:
            continue
        snr = pk - floor
        # whole means quiet on both sides: not cut out of the middle of something else
        before = e[max(0, a - 10):a]
        clean = (before.max() if len(before) else floor) < pk - 15
        out.append((s0, s1, snr + (6 if clean else -6)))
    return out


def best_bed(x, w):
    """The steadiest stretch of the wanted length: loud enough, and not swinging about. [(from, to, score)]"""
    L = w['lenS'][1]
    e = env_db(highpass(x, 40))
    n = int(L / HOP)
    if len(e) < n:
        n = len(e)
        if n * HOP < w['lenS'][0]:
            return []
    best = []
    step = max(1, int(1.0 / HOP))
    for a in range(0, len(e) - n + 1, step):
        win = e[a:a + n]
        # level does not matter (every clip is evened out); steadiness does, and a drop-out in the middle
        # is a hole: scored on the shots' scale, a stretch that swings 4 dB scores 33
        hole = win.min() < np.median(win) - 25
        best.append((a * HOP, (a + n) * HOP, float(45 - 3 * np.std(win) - (30 if hole else 0) - (30 if np.median(win) < -65 else 0))))
    best.sort(key=lambda r: -r[2])
    return best[:1]


def level(y, peak_db):
    pk = np.abs(y).max()
    return y if pk == 0 else y * (10 ** (peak_db / 20) / pk)


def fade(y, s):
    n = min(len(y) // 3, int(s * SR))
    if n > 1:
        r = np.linspace(0, 1, n)
        y[:n] *= r
        y[-n:] *= r[::-1]
    return y


def make_loop(y, xs, pad):
    """A clip that loops with no seam: the tail crossfaded (equal power) onto the head, then padded on both sides
    with the loop's own sound, so a decoder that adds or trims a few milliseconds still lands on the loop."""
    n = int(xs * SR)
    body, tail = y[:-n], y[-n:]
    r = np.linspace(0, 1, n)
    body[:n] = body[:n] * np.sin(r * np.pi / 2) + tail * np.cos(r * np.pi / 2)
    p = int(pad * SR)
    return np.concatenate([body[-p:], body, body[:p]]), len(body) / SR


def encode(y, path, kbps):
    tmp = path + '.wav'
    with wave.open(tmp, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', '-ar', str(SR), path], check=True)
    os.remove(tmp)


def cut(rec, d):
    """Cut one recording from its cached source into docs/world/sounds/<id>.mp3."""
    F = d['format']
    x = read_wav(fetch_src(rec['source']))
    y = x[int(rec['fromS'] * SR):int(rec['toS'] * SR)].copy()
    y = y - y.mean()
    if rec['kind'] == 'loop':
        y = level(y, F['peakDb'] - 3)
        y, L = make_loop(y, F['loopCrossfadeS'], F['loopPadS'])
        rec['loopS'] = [F['loopPadS'], round(F['loopPadS'] + L, 4)]
    else:
        y = fade(level(y, F['peakDb']), F['fadeS'][rec['kind']])
    os.makedirs(OUT, exist_ok=True)
    encode(y, os.path.join(OUT, rec['id'] + '.mp3'), F['bitrateKbps'])
    rec['seconds'] = round(len(y) / SR, 3)


def overlaps(sid, s0, s1, spans):
    return any(x['soundId'] == sid and s0 < x['toS'] and x['fromS'] < s1 for x in spans)


def gather(w, d, have=()):
    """Fill this voice's empty slots; `have` are the clips it keeps."""
    k = key_of(w)
    rej = set(d.get('rejected', []))
    spans = [x for x in d.get('dropped', []) if x.get('key') == k] + [dict(soundId=r['source']['soundId'], fromS=r['fromS'], toS=r['toS']) for r in have]
    want = w['keep'] - len(have)
    if want <= 0:
        return []
    if not footfall(w):
        rej |= {x['soundId'] for x in d.get('dropped', []) if x.get('key') == k}  # one clip a source: a dropped one is the source dropped
    avoid = [a.lower() for a in d.get('avoidWords', [])]
    cands = [c for c in search(w) if c['soundId'] not in rej and not any(a in c['title'].lower() for a in avoid)]
    print(f'{k}: {len(cands)} CC0 results for "{w["query"]}"')
    pieces = []
    for rank, c in enumerate(cands[:max(4, w['keep'] * 2)]):
        try:
            x = read_wav(fetch_src(c))
        except Exception as e:
            print(f'   skip {c["soundId"]}: {e}')
            continue
        found = best_shot(x, w) if w['kind'] == 'shot' else best_bed(x, w)
        found.sort(key=lambda r: -r[2])
        for s0, s1, sc in found[:3 if footfall(w) else 1]:
            pieces.append((sc - rank * 1.5, c, s0, s1))
    pieces.sort(key=lambda p: -p[0])
    keep, per = [], {}
    for r in have:
        per[r['source']['soundId']] = per.get(r['source']['soundId'], 0) + 1
    for sc, c, s0, s1 in pieces:
        lim = 3 if footfall(w) else 1
        if per.get(c['soundId'], 0) >= lim or sc < 20 or overlaps(c['soundId'], s0, s1, spans):
            continue
        per[c['soundId']] = per.get(c['soundId'], 0) + 1
        keep.append((c, s0, s1, sc))
        if len(keep) >= want:
            break
    taken = {r['id'] for r in have}
    free = (f'{k}-{n}' for n in range(1, 99) if f'{k}-{n}' not in taken)
    recs = []
    for c, s0, s1, sc in keep:
        src = {x: c[x] for x in ('soundId', 'title', 'author', 'page', 'licence', 'preview')}
        num = next(free)
        rec = {'id': num, 'name': f'{num.replace("-", " ")}: {c["title"][:60]}', 'kind': w['kind'],
               ('voice' if w.get('voice') else 'weather'): k, 'source': src,
               'fromS': round(s0, 3), 'toS': round(s1, 3), 'gain': 1}
        cut(rec, d)
        print(f'   kept {rec["id"]}: #{c["soundId"]} by {c["author"]}, {s0:.2f}-{s1:.2f} s, clear by {sc:.0f} dB')
        recs.append(rec)
    if not recs and not have:
        print(f'   NOTHING usable for {k} - try another query')
    elif len(recs) < want:
        print(f'   only {len(have) + len(recs)} of {w["keep"]} for {k} - try another query for the rest')
    return recs


def main(args):
    d = load()
    only = [a for a in args if not a.startswith('--')]
    if '--cut' in args:
        for rec in d['recordings']:
            if not only or rec.get('voice', rec.get('weather')) in only:
                cut(rec, d)
        save(d)
        return
    if '--drop' in args:
        ids = set(only)
        gone = [r for r in d['recordings'] if r['id'] in ids]
        if len(gone) != len(ids):
            sys.exit(f'no such clip: {", ".join(sorted(ids - {r["id"] for r in gone}))}')
        for r in gone:
            d.setdefault('dropped', []).append({'key': key_of(r), 'clip': r['id'], 'soundId': r['source']['soundId'],
                                                'fromS': r['fromS'], 'toS': r['toS'], 'title': r['source']['title']})
            p = os.path.join(OUT, r['id'] + '.mp3')
            if os.path.exists(p):
                os.remove(p)
        d['recordings'] = [r for r in d['recordings'] if r['id'] not in ids]
        save(d)
        only = sorted({key_of(r) for r in gone})
    mine = lambda k: [r for r in d['recordings'] if key_of(r) == k]
    for w in d['wanted']:
        k = key_of(w)
        if only and k not in only:
            continue
        if not only and mine(k):
            continue
        if '--fresh' in args:
            for old in mine(k):
                p = os.path.join(OUT, old['id'] + '.mp3')
                if os.path.exists(p):
                    os.remove(p)
            d['recordings'] = [r for r in d['recordings'] if key_of(r) != k]
        have = mine(k)
        try:
            recs = gather(w, d, have)
        except Exception as e:
            print(f'{k}: FAILED {e}')
            continue
        d['recordings'] = [r for r in d['recordings'] if key_of(r) != k] + sorted(have + recs, key=lambda r: r['id'])
        save(d)


if __name__ == '__main__':
    main(sys.argv[1:])
