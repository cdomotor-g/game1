"""Render a note file (MIDI) as organ audio with our own synthesiser: the result is ours (CC0) and lines up with its note file exactly.

    python tools/organ/render.py NOTES.mid[@MAP] [MORE.mid[@MAP] ...] OUT.(wav|ogg) [--start S] [--seconds N] [--rt60 4.5] [--sr 32000]
        [--json NOTES.json] [--duet] [--gap 3] [--about TEXT]

Several note files (movements) are joined in order with --gap seconds of silence. MAP says what each MIDI track is:
"1=m1;2=m2;3=ped" (m1 = right hand / upper manual, m2 = left hand / second manual, ped = pedal). A track left out of the MAP is dropped
(Mutopia's big Bach files carry extra octave-coupled copies of the lines; they are dropped so the notes are the written ones). One
track can be split by pitch: "2=m2,ped<48" sends notes under MIDI 48 to the pedal and the rest to m2. No MAP = the original rule
(tracks 1 and 2 manuals, track 3 and up or anything under MIDI 40 pedal), which is how the Toccata was made.
--json writes every note in the recording's own seconds: t, end, pitch, track (1 = m1, 2 = m2, 3 = pedal) and organ ("great" or
"transept"; with --duet the m1 line is great and m2 and pedal are transept, otherwise everything is great).

Nothing is sampled and nothing is downloaded: the notes are a public-domain Mutopia file, the sound is additive synthesis written
here. Per note: manuals (tracks 1 and 2) speak a principal chorus (8', 4', 2', quint 1 1/3', a soft 16' under low notes); the
pedal (track 3 and later) speaks a rounder 16' + 8'. Each pipe has its own attack (lower pipes slower), a breath of noise at the
start (chiff), a slow wind waver, and an 80 ms release. The room is a stereo impulse response (early reflections, then diffuse
noise fading exponentially with the highs dying first) of --rt60 seconds, mixed back with the dry organ.
"""
import argparse
import numpy as np
import mido
import soundfile as sf
import json
from scipy.signal import oaconvolve, butter, sosfilt


def read_notes(path):
    mid = mido.MidiFile(path)
    tempo_map = []
    for tr in mid.tracks:
        tick = 0
        for m in tr:
            tick += m.time
            if m.type == 'set_tempo':
                tempo_map.append((tick, m.tempo))
    tempo_map.sort()
    if not tempo_map or tempo_map[0][0] != 0:
        tempo_map.insert(0, (0, 500000))
    tpb = mid.ticks_per_beat
    segs, sec, prev_t, prev_tempo = [], 0.0, 0, tempo_map[0][1]
    for tick, tempo in tempo_map:
        sec += (tick - prev_t) * prev_tempo / 1e6 / tpb
        segs.append((tick, sec, tempo))
        prev_t, prev_tempo = tick, tempo

    def to_s(tick):
        s = segs[0]
        for g in segs:
            if g[0] <= tick:
                s = g
        return s[1] + (tick - s[0]) * s[2] / 1e6 / tpb

    notes = []
    for ti, tr in enumerate(mid.tracks):
        tick, on = 0, {}
        for m in tr:
            tick += m.time
            if m.type == 'note_on' and m.velocity > 0:
                on.setdefault(m.note, []).append(tick)
            elif m.type in ('note_off', 'note_on') and m.note in on and on[m.note]:
                a = on[m.note].pop(0)
                notes.append((to_s(a), to_s(tick), m.note, ti))
    return sorted(notes)


def pipe(freq, n, sr, rank, rng):
    """One sounding pipe of n samples. rank: list of (octave multiple, level)."""
    t = np.arange(n) / sr
    wav = np.zeros(n)
    waver = 1 + 0.0015 * np.sin(2 * np.pi * (4.7 + rng.random()) * t + rng.random() * 6.28)
    for mult, lvl in rank:
        f = freq * mult
        if f > sr / 2.2:
            continue
        for k, a in enumerate((1.0, .42, .26, .13, .08, .05), 1):
            if f * k < sr / 2.2:
                wav += lvl * a * np.sin(2 * np.pi * f * k * t * waver + rng.random() * 6.28)
    return wav


def synth(notes, total, sr, start, seed=1):
    rng = np.random.default_rng(seed)
    out = np.zeros(int(total * sr) + sr)
    sos = butter(2, [1500 / (sr / 2), 5000 / (sr / 2)], 'band', output='sos')
    for (a, b, p, trk) in notes:
        a -= start
        b -= start
        if b <= 0 or a >= total:
            continue
        a0 = max(a, 0)
        dur = max(b - a0, 0.08) + 0.08
        n = int(dur * sr)
        f = 440 * 2 ** ((p - 69) / 12)
        if trk == 'ped':   # pedal: round 16' + 8'
            rank = [(1.0, 1.0), (0.5, .55), (2.0, .25)]
            gain = 0.55
        else:
            rank = [(1.0, 1.0), (2.0, .6), (4.0, .3), (3.0, .22)]
            if p < 55:
                rank.append((0.5, .35))
            gain = 0.30
        w = pipe(f, n, sr, rank, rng)
        speak = 0.025 + 0.035 * np.clip((72 - p) / 48, 0, 1)
        tt = np.arange(n) / sr
        env = np.minimum(1, tt / speak) * np.minimum(1, np.clip((dur - tt) / 0.08, 0, 1))
        chiff = sosfilt(sos, rng.standard_normal(n)) * np.exp(-tt / 0.03) * 0.08
        seg = (w * 0.12 + chiff) * env * gain
        i = int(a0 * sr)
        j = min(i + n, len(out))
        out[i:j] += seg[:j - i]
    return out


def room(rt60, sr, seed=7):
    rng = np.random.default_rng(seed)
    n = int(rt60 * 1.3 * sr)
    t = np.arange(n) / sr
    ir = []
    for ch in range(2):
        noise = rng.standard_normal(n)
        # highs die first: low-pass the late tail progressively
        lo = sosfilt(butter(2, 1800 / (sr / 2), output='sos'), noise)
        mix = np.exp(-t / (rt60 / 6.9)) * (0.4 + 0.6 * np.exp(-t / (rt60 / 3)))
        h = (lo * (1 - np.exp(-t / 1.5)) + noise * np.exp(-t / 1.5) * 0.5) * mix
        for k in range(8):  # early reflections
            h[int((0.012 + 0.017 * k + 0.004 * ch + rng.random() * .006) * sr)] += (0.6 / (k + 1)) * rng.choice([-1, 1])
        ir.append(h / np.sqrt((h ** 2).sum()))
    return np.stack(ir, 1)


def parse_map(spec):
    m = {}
    for part in spec.split(';'):
        if not part.strip():
            continue
        k, v = part.split('=')
        role, _, cut = v.partition(',ped<')
        m[int(k)] = (role, int(cut) if cut else None)
    return m


def load(arg):
    path, _, spec = arg.partition('@')
    notes = read_notes(path)
    out = []
    mp = parse_map(spec) if spec else None
    for a, b, p, t in notes:
        if mp is None:   # the original rule
            role = 'ped' if (t >= 3 or p < 40) else ('m1' if t == 1 else 'm2')
        elif t in mp:
            role, cut = mp[t]
            if cut is not None and p < cut:
                role = 'ped'
        else:
            continue
        out.append((a, b, p, role))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+', help='NOTES.mid[@MAP] ... OUT.(wav|ogg)')
    ap.add_argument('--start', type=float, default=0.0)
    ap.add_argument('--seconds', type=float, default=None)
    ap.add_argument('--rt60', type=float, default=4.5)
    ap.add_argument('--sr', type=int, default=32000)
    ap.add_argument('--wet', type=float, default=0.55)
    ap.add_argument('--gap', type=float, default=3.0)
    ap.add_argument('--json', default=None)
    ap.add_argument('--duet', action='store_true')
    ap.add_argument('--about', default='')
    a = ap.parse_args()
    a.out = a.files[-1]
    notes, moves, off = [], [], 0.0
    for f in a.files[:-1]:
        ns = load(f)
        end = max(n[1] for n in ns)
        notes += [(x + off, y + off, p, r) for x, y, p, r in ns]
        moves.append((round(off, 3), round(off + end, 3)))
        off += end + a.gap
    notes.sort()
    end = max(n[1] for n in notes)
    if a.json:
        tr = {'m1': 1, 'm2': 2, 'ped': 3}
        org = (lambda r: 'great' if r == 'm1' else 'transept') if a.duet else (lambda r: 'great')
        doc = {'about': a.about, 'organs': ['great', 'transept'] if a.duet else ['great'],
               'movements': [{'start': s_, 'end': e_} for s_, e_ in moves],
               'notes': [{'t': round(x, 3), 'end': round(y, 3), 'pitch': p, 'track': tr[r], 'organ': org(r)} for x, y, p, r in notes]}
        with open(a.json, 'w', encoding='utf8') as fh:
            fh.write(json.dumps(doc, separators=(',', ':')))
    total = (a.seconds if a.seconds else end - a.start)
    dry = synth(notes, total, a.sr, a.start)
    ir = room(a.rt60, a.sr)
    wet = np.stack([oaconvolve(dry, ir[:, c]) for c in range(2)], 1)
    L = len(dry)
    y = a.wet * wet[:L] * 6 + (1 - a.wet) * 0.5 * dry[:, None]
    tail = int(a.rt60 * 0.6 * a.sr)
    y = np.concatenate([y, wet[L:L + tail] * a.wet * 6])
    fade = int(0.02 * a.sr)
    y[:fade] *= np.linspace(0, 1, fade)[:, None]
    y[-int(1.5 * a.sr):] *= np.linspace(1, 0, int(1.5 * a.sr))[:, None]
    y *= 0.89 / np.abs(y).max()
    y = y.astype(np.float32)
    if a.out.endswith('.ogg'):  # libsndfile's Vorbis writer dies silently on one huge write: feed it in chunks
        with sf.SoundFile(a.out, 'w', samplerate=a.sr, channels=2, format='OGG', subtype='VORBIS') as f:
            for i in range(0, len(y), 16000):
                f.write(y[i:i + 16000])
    else:
        sf.write(a.out, y, a.sr)
    print('notes', len(notes), 'seconds', round(len(y) / a.sr, 1), 'peak', round(float(np.abs(y).max()), 2))


if __name__ == '__main__':
    main()
