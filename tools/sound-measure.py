#!/usr/bin/env python3
"""
Measure a real animal, so the page can make it. Not a recording: a set of numbers.

The world's sound is made in the page from tones and noise (data/sound.json
`samples` is empty on purpose). Made by ear alone a hen came out as a buzzer,
twice. So this listens to open-licence recordings of the real animal - CC0,
public domain or CC BY, listed with their author and licence in
data/soundprints.json `sources` - finds every syllable in them (each cluck,
each moo, each bleat), measures it, and writes what it found into that file's
`prints`: how long a syllable is and how far apart they come, the pitch it
starts at and the curve it follows, how fast and how far the pitch and the
loudness tremble, how much of it is breath rather than voice, and the
resonances of the throat it comes through. docs/js/worldsound.js makes any
voice with a print from the print (`said`), and nothing else.

The recordings are read, never shipped: they are fetched into
docs/world/proofs/sound/clips/, which is git-ignored, the way
tools/earth/ground.py reads the satellite and keeps only what it classified.

  python3 tools/sound-measure.py fetch             # download every source (needs the network; CI never runs it)
  python3 tools/sound-measure.py measure [voice..] # measure, and write data/soundprints.json prints
  python3 tools/sound-measure.py ab [voice..]      # A/B sheets: the real thing, a pause, the page's own
                                                   # (run `node tools/sound-proof.mjs <voice>` first)

Then `node tools/build-data.mjs`, and listen.
"""
import json, os, subprocess, sys, urllib.request, urllib.parse, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data', 'soundprints.json')
CLIPS = os.path.join(ROOT, 'docs', 'world', 'proofs', 'sound', 'clips')
PROOFS = os.path.join(ROOT, 'docs', 'world', 'proofs', 'sound')
SR = 22050
UA = {'User-Agent': 'game-sound-study/1.0 (open-licence animal recordings, measured not shipped)'}


def load():
    return json.load(open(DATA))


def save(d):
    with open(DATA, 'w') as f:
        json.dump(d, f, indent=2, ensure_ascii=False)
        f.write('\n')


def clip_path(src):
    return os.path.join(CLIPS, src['id'] + '.wav')


# ------------------------------------------------------------------ fetch

def fetch():
    d = load()
    os.makedirs(CLIPS, exist_ok=True)
    for src in d['sources']:
        out = clip_path(src)
        if os.path.exists(out):
            print(f'have  {src["id"]}')
            continue
        raw = out + '.src'
        req = urllib.request.Request(src['url'], headers=UA)
        for i in range(6):
            try:
                with urllib.request.urlopen(req, timeout=60) as r, open(raw, 'wb') as f:
                    f.write(r.read())
                break
            except Exception as e:
                if i == 5:
                    print(f'FAIL  {src["id"]}: {e}')
                    raw = None
                    break
                import time; time.sleep(5 + 5 * i)
        if not raw:
            continue
        cmd = ['ffmpeg', '-v', 'error', '-y', '-i', raw]
        if src.get('from') is not None:
            cmd += ['-ss', str(src['from'])]
        if src.get('to') is not None:
            cmd += ['-to', str(src['to'])]
        cmd += ['-ac', '1', '-ar', str(SR), out]
        subprocess.run(cmd, check=True)
        os.remove(raw)
        print(f'got   {src["id"]}')


# ------------------------------------------------------------------ the ear

def read_wav(path):
    with wave.open(path) as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        b = w.readframes(n)
    x = np.frombuffer(b, dtype={2: np.int16, 4: np.int32}[sw]).astype(np.float64)
    x = x.reshape(-1, ch).mean(axis=1) / (2 ** (8 * sw - 1))
    if sr != SR:
        t = np.arange(0, len(x) / sr, 1 / SR)
        x = np.interp(t, np.arange(len(x)) / sr, x)
    return x


def highpass(x, fc):
    """A gentle high-pass by subtracting a moving average: takes the wind and the tractor out."""
    k = max(3, int(SR / fc))
    return x - np.convolve(x, np.ones(k) / k, mode='same')


HOP = 0.005  # seconds between frames


def frames(x, win):
    n = int(win * SR); h = int(HOP * SR)
    idx = np.arange(0, max(1, len(x) - n), h)
    return np.stack([x[i:i + n] for i in idx]) if len(idx) else np.zeros((0, n)), idx


def syllables(x, band):
    """Where the animal is saying something: loud enough over the floor, in its own band, long enough."""
    lo, hi = band
    X = np.fft.rfft(np.stack(frames(x, 0.02)[0]) * np.hanning(int(0.02 * SR)), axis=1)
    fr = np.fft.rfftfreq(int(0.02 * SR), 1 / SR)
    e = (np.abs(X[:, (fr >= lo) & (fr <= hi)]) ** 2).sum(axis=1) + 1e-12
    db = 10 * np.log10(e)
    floor, top = np.percentile(db, 20), np.percentile(db, 99.5)
    thr = max(floor + 10, top - 26)
    on = db > thr
    # close short gaps, drop short blips
    segs, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            segs.append([i, j]); i = j
        else:
            i += 1
    merged = []
    for s in segs:
        if merged and (s[0] - merged[-1][1]) * HOP < 0.025:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    out = []
    for a, b in merged:
        if (b - a) * HOP < 0.035:
            continue
        out.append((a * HOP, (b + 4) * HOP, float(db[a:b].max() - top)))
    return out


def pitch_track(seg, lo, hi):
    """f0 every HOP by normalised autocorrelation (the YIN difference, cumulative-mean normalised)."""
    win = max(0.03, 2.5 / lo)
    F, _ = frames(seg, win)
    n = F.shape[1] if len(F) else 0
    tmin, tmax = int(SR / hi), min(n - 2, int(SR / lo))
    f0, conf = [], []
    for fr in F:
        fr = fr - fr.mean()
        if tmax <= tmin + 2 or not fr.any():
            f0.append(np.nan); conf.append(0); continue
        d = np.array([np.sum((fr[:n - tau] - fr[tau:]) ** 2) for tau in range(tmax + 1)])
        cm = d[1:] * np.arange(1, len(d)) / np.maximum(np.cumsum(d[1:]), 1e-12)
        cm = np.concatenate([[1], cm])
        band = cm[tmin:tmax]
        below = np.where(band < 0.25)[0]
        if len(below):
            k = below[0]
            while k + 1 < len(band) and band[k + 1] < band[k]:
                k += 1
        else:
            k = int(np.argmin(band))
        tau = tmin + k
        # parabolic refinement
        if 0 < tau < len(cm) - 1:
            a, b, c = cm[tau - 1], cm[tau], cm[tau + 1]
            den = a - 2 * b + c
            tau = tau + (0.5 * (a - c) / den if den else 0)
        f0.append(SR / tau); conf.append(1 - float(band[k]))
    return np.array(f0), np.array(conf)


def envelope(seg):
    F, _ = frames(seg, 0.01)
    return np.sqrt((F ** 2).mean(axis=1)) if len(F) else np.zeros(1)


def steady(track):
    """A pitch track with the reader's slips taken out: octave jumps folded back to the syllable's own
    median, then a running median of five frames, so one wild frame is not heard as a trill."""
    t = track.copy()
    med = np.nanmedian(t) if np.isfinite(t).any() else np.nan
    if not np.isfinite(med):
        return t
    for i in range(len(t)):
        if np.isfinite(t[i]):
            while t[i] > med * 1.5:
                t[i] /= 2
            while t[i] < med / 1.5:
                t[i] *= 2
    out = t.copy()
    for i in range(len(t)):
        w = t[max(0, i - 2):i + 3]
        w = w[np.isfinite(w)]
        out[i] = np.median(w) if len(w) and np.isfinite(t[i]) else np.nan
    return out


def modulation(track, lo=3, hi=16):
    """The strongest regular wobble in a track sampled every HOP: (rate Hz, depth as a share of the mean).
    The slow curve (a 150 ms running mean) is taken off first, and the depth is the fitted sine's own
    amplitude at that rate - not everything left over, which is mostly the reader's own jitter."""
    t = track[np.isfinite(track)]
    if len(t) * HOP < 1.5 / lo or len(t) < 16:
        return 0.0, 0.0
    m = t.mean()
    k = int(0.15 / HOP) | 1
    pad = np.pad(t, k // 2, mode='edge')
    dt = t - np.convolve(pad, np.ones(k) / k, mode='valid')
    if m == 0:
        return 0.0, 0.0
    n = len(dt); tt = np.arange(n) * HOP
    best = (0.0, 0.0)
    for f in np.arange(lo, hi + 0.01, 0.25):
        c = np.abs(np.sum(dt * np.exp(-2j * np.pi * f * tt))) * 2 / n
        if c > best[1]:
            best = (float(f), float(c))
    return round(best[0], 2), best[1] / m


NFFT = 2048


def power(seg):
    """Mean power spectrum, NFFT bins, whatever the length."""
    n = NFFT
    F, _ = frames(seg, n / SR) if len(seg) > n else (np.array([np.pad(seg, (0, n - len(seg)))]), None)
    return np.mean(np.abs(np.fft.rfft(F * np.hanning(n), axis=1)) ** 2, axis=0)


def floor_of(x):
    """The clip's own background - its quietest fifth - so a hum or a tractor is not taken for the throat."""
    F, _ = frames(x, 0.05)
    if not len(F):
        return None
    e = (F ** 2).mean(axis=1)
    quiet = np.sort(np.argsort(e)[: max(1, len(e) // 5)])
    h = int(HOP * SR); n = int(0.05 * SR)
    return np.mean([power(x[i * h:i * h + n]) for i in quiet], axis=0)


def formants(seg, f0, band, noise=None):
    """The throat's resonances: peaks of the spectrum, background taken off, smoothed past the harmonics (cepstral lifter), with their width."""
    n = NFFT
    p = power(seg)
    if noise is not None:
        p = np.maximum(p - 2 * noise * (min(len(seg), n) / n), p * 0.01)
    spec = np.sqrt(p) + 1e-9
    fr = np.fft.rfftfreq(n, 1 / SR)
    logs = np.log(spec)
    cep = np.fft.irfft(logs)
    q = int(SR / max(f0 * 1.6, 200)) if f0 and not np.isnan(f0) else 40
    q = max(12, min(q, 110))
    cep[q:-q] = 0
    smooth = np.fft.rfft(cep).real
    sm = np.exp(smooth[:len(fr)])
    peaks = [i for i in range(2, len(sm) - 2) if sm[i] > sm[i - 1] and sm[i] >= sm[i + 1] and band[0] <= fr[i] <= band[1]]
    peaks.sort(key=lambda i: -sm[i])
    out = []
    for i in peaks[:4]:
        half = sm[i] / np.sqrt(2)
        a = i
        while a > 0 and sm[a] > half:
            a -= 1
        b = i
        while b < len(sm) - 1 and sm[b] > half:
            b += 1
        bw = max(fr[b] - fr[a], 40)
        out.append([round(float(fr[i])), round(float(fr[i] / bw), 1), float(sm[i])])
    if not out:
        return []
    top = max(g for _, _, g in out)
    out = sorted([[f, min(max(q, 1.0), 14.0), round(g / top, 2)] for f, q, g in out], key=lambda r: r[0])
    return out


def breathiness(conf):
    """How much of a syllable is breath: one minus how periodic its frames are, on average."""
    c = conf[~np.isnan(conf)]
    return float(np.clip(1 - np.median(c), 0, 1)) if len(c) else 1.0


def measure_syllable(x, a, b, spec, noise=None):
    seg = highpass(x[int(a * SR):int(b * SR)], spec['band'][0] * 0.6)
    lo, hi = spec['f0']
    f0, conf = pitch_track(seg, lo, hi)
    voiced = conf > 0.55
    ff = steady(np.where(voiced, f0, np.nan))
    env = envelope(seg)
    dur = b - a
    # rise: until it first reaches 70% of its loudest; fall: from the last time it is that loud, down to 10%
    pk = float(env.max()) if len(env) else 0
    up = np.where(env >= 0.7 * pk)[0]
    attack = max(0.003, (up[0] if len(up) else 0) * HOP)
    last = up[-1] if len(up) else 0
    below = np.where(env[last:] < 0.1 * pk)[0]
    decay = max(0.01, (below[0] if len(below) else len(env) - last) * HOP)
    # the pitch curve, five points from start to end, as a share of its median
    contour = None
    med = float(np.nanmedian(ff)) if np.isfinite(ff).sum() >= 3 else np.nan
    if np.isfinite(med):
        idx = np.where(np.isfinite(ff))[0]
        pts = np.linspace(idx[0], idx[-1], 5)
        contour = [round(float(np.interp(p, idx, ff[idx]) / med), 3) for p in pts]
    vib = modulation(ff) if np.isfinite(med) else (0, 0)
    half = len(ff) // 2
    vib_in = modulation(ff[:half])[1] if np.isfinite(med) else 0
    vib_out = modulation(ff[half:])[1] if np.isfinite(med) else 0
    trem = modulation(env * 1.0)
    return {
        'dur': dur, 'f0': med, 'contour': contour,
        'vibrato': vib, 'vibIn': vib_in, 'vibOut': vib_out, 'tremolo': trem,
        'breath': breathiness(np.where(np.isnan(f0), 0, conf)),
        'voiced': float(np.mean(voiced)) if len(voiced) else 0,
        'attack': attack, 'decay': decay,
        'formants': formants(seg, med, spec['band'], noise),
    }


def q(vals, p):
    v = [x for x in vals if x is not None and np.isfinite(x)]
    return float(np.percentile(v, p)) if v else None


def r3(v):
    return None if v is None else round(v, 3)


def fold(vals):
    """Pitch readings folded into one octave: a short rough syllable is often read at twice or three times
    its pitch, so anything above 1.7 times the low quartile is halved until it is not."""
    v = [x for x in vals if x and np.isfinite(x)]
    if not v:
        return v
    base = float(np.percentile(v, 25))
    out = []
    for x in v:
        while x > base * 1.7:
            x /= 2
        out.append(x)
    return out


def kind_of(sylls):
    """One kind of syllable: the middle half of everything measured about it."""
    f0s = fold([s['f0'] for s in sylls])
    cont = [s['contour'] for s in sylls if s['contour']]
    contour = [round(float(np.median([c[i] for c in cont])), 3) for i in range(5)] if cont else [1, 1, 1, 1, 1]
    # formants: pool every peak, weigh it by its gain on a sixth-of-an-octave scale, and keep the three
    # strongest places at least a third of an octave apart - never chaining one neighbour into the next
    pool = [f for s in sylls for f in s['formants']]
    forms = []
    if pool:
        oct_ = np.array([np.log2(f[0]) for f in pool]); w = np.array([f[2] for f in pool])
        grid = np.arange(oct_.min() - 0.2, oct_.max() + 0.2, 1 / 24)
        dens = np.array([np.sum(w * np.exp(-0.5 * ((oct_ - g) / (1 / 12)) ** 2)) for g in grid])
        for _ in range(4):
            k = int(np.argmax(dens))
            if dens[k] <= 0.15 * len(sylls) * 0.3:
                break
            near = [f for f, o in zip(pool, oct_) if abs(o - grid[k]) < 1 / 6]
            if near:
                forms.append([round(float(2 ** grid[k])), round(float(np.median([x[1] for x in near])), 1), float(dens[k])])
            dens[np.abs(grid - grid[k]) < 1 / 3] = 0
        forms.sort(key=lambda r: r[0])
        top = max(f[2] for f in forms) if forms else 1
        forms = [[f, qq, round(gn / top, 2)] for f, qq, gn in forms]
    return {
        'count': len(sylls),
        'durS': [r3(q([s['dur'] for s in sylls], 25)), r3(q([s['dur'] for s in sylls], 75))],
        'f0Hz': [round(q(f0s, 25) or 0), round(q(f0s, 75) or 0)],
        'contour': contour,
        'vibrato': {'hz': r3(q([s['vibrato'][0] for s in sylls if s['vibrato'][1] > 0.01], 50) or 0),
                    'depth': r3(q([s['vibrato'][1] for s in sylls], 50) or 0),
                    'from': r3(q([s['vibIn'] for s in sylls], 50) or 0),
                    'to': r3(q([s['vibOut'] for s in sylls], 50) or 0)},
        'tremolo': {'hz': r3(q([s['tremolo'][0] for s in sylls if s['tremolo'][1] > 0.05], 50) or 0),
                    'depth': r3(min(1, q([s['tremolo'][1] for s in sylls], 50) or 0))},
        'breath': r3(q([s['breath'] for s in sylls], 50)),
        'attackS': r3(q([s['attack'] for s in sylls], 50)),
        'decayS': r3(q([s['decay'] for s in sylls], 50)),
        'formants': forms,
    }


def measure(only):
    d = load()
    specs = {s['voice']: s for s in d['listen']}
    for voice, spec in specs.items():
        if only and voice not in only:
            continue
        srcs = [s for s in d['sources'] if s['voice'] == voice]
        sylls, calls = [], []
        for src in srcs:
            p = clip_path(src)
            if not os.path.exists(p):
                print(f'  {voice}: {src["id"]} not fetched - run fetch first')
                continue
            x = read_wav(p)
            found = syllables(highpass(x, spec['band'][0] * 0.6), spec['band'])
            found = [f for f in found if spec['durS'][0] <= f[1] - f[0] <= spec['durS'][1]]
            kept = []
            noise = floor_of(highpass(x, spec['band'][0] * 0.6))
            for a, b, _ in found:
                g = measure_syllable(x, a, b, spec, noise)
                if g['voiced'] >= spec.get('minVoiced', 0.2) and np.isfinite(g['f0']):
                    kept.append((a, b, g))
            got = [g for _, _, g in kept]
            # calls: syllables closer than callGapS belong to one call
            call = []
            for a, b, g in kept:
                if call and a - call[-1][1] > spec['callGapS']:
                    calls.append(call); call = []
                call.append((a, b, g))
            if call:
                calls.append(call)
            sylls += got
            print(f'  {voice}: {src["id"]}: {len(got)} syllables')
        if not sylls:
            continue
        # split into a short and a long kind when the durations say there are two (a hen's buk ... BAWK)
        durs = np.array([s['dur'] for s in sylls])
        kinds = {'main': sylls}
        if spec.get('kinds') == 2 and len(sylls) >= 6:
            cut = float(np.median(durs) * spec.get('longOver', 1.8))
            short = [s for s in sylls if s['dur'] < cut]
            long_ = [s for s in sylls if s['dur'] >= cut]
            if len(short) >= 3 and len(long_) >= 2:
                kinds = {'short': short, 'long': long_}
        gaps = [c[i + 1][0] - c[i][1] for c in calls for i in range(len(c) - 1)]
        per = [len(c) for c in calls]
        ends_long = None
        if 'long' in kinds:
            cut = min(s['dur'] for s in kinds['long'])
            multi = [c for c in calls if len(c) > 1]
            ends_long = round(sum(1 for c in multi if c[-1][2]['dur'] >= cut) / max(1, len(multi)), 2)
        names = {v['id']: v['name'] for v in json.load(open(os.path.join(ROOT, 'data', 'sound.json')))['voices']}
        pr = {
            'id': voice,
            'name': names.get(voice, voice) + ', measured',
            'voice': voice,
            'from': [s['id'] for s in srcs if os.path.exists(clip_path(s))],
            'syllablesPerCall': [int(q(per, 20) or 1), int(round(q(per, 85) or 1))],
            'gapS': [r3(q(gaps, 25) or 0.1), r3(q(gaps, 75) or 0.2)],
            'endsLong': ends_long,
            'kinds': {k: kind_of(v) for k, v in kinds.items()},
        }
        d['prints'] = [p for p in d.get('prints', []) if p['voice'] != voice] + [pr]
        d['prints'].sort(key=lambda p: p['voice'])
        print(json.dumps(pr, indent=1))
    save(d)


# ------------------------------------------------------------------ A/B

def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def ab(only):
    d = load()
    for voice in sorted({s['voice'] for s in d['sources']}):
        if only and voice not in only:
            continue
        import glob
        takes = sorted(glob.glob(os.path.join(PROOFS, voice + '-take*.wav'))) or [os.path.join(PROOFS, voice + '.wav')]
        if not os.path.exists(takes[0]):
            print(f'  {voice}: no {voice}.wav - run node tools/sound-proof.mjs {voice} first'); continue
        want = next((l.get('ab') for l in d['listen'] if l['voice'] == voice), None)
        real = [read_wav(clip_path(s)) for s in sorted(d['sources'], key=lambda s: s['id'] != want) if s['voice'] == voice and os.path.exists(clip_path(s))]
        if not real:
            continue
        r = real[0][: int(6 * SR)]
        r = r / (np.abs(r).max() + 1e-9) * 0.7
        pause = np.zeros(int(0.8 * SR))
        made = []
        for t in takes:
            m = read_wav(t)
            made += [pause, m / (np.abs(m).max() + 1e-9) * 0.7]
        out = os.path.join(PROOFS, voice + '-ab.wav')
        write_wav(out, np.concatenate([r, pause] + made))
        print(f'wrote {out}: real {len(r) / SR:.1f} s, then the page, {len(takes)} take(s)')


if __name__ == '__main__':
    cmd, rest = (sys.argv[1] if len(sys.argv) > 1 else ''), sys.argv[2:]
    if cmd == 'fetch':
        fetch()
    elif cmd == 'measure':
        measure(rest)
    elif cmd == 'ab':
        ab(rest)
    else:
        print(__doc__)
