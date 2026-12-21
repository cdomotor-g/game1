"""Line a note file (MIDI) up with a recording of the same piece.

    python tools/organ/align.py NOTES.mid RECORDING.(ogg|flac|mp3|wav) OUT.json [--check CHECK.wav]

Method (tested in align-test.py): render the note file with a plain organ voice, give it the
same cathedral echo a stone room has, turn both into pitch-colour (chroma) and attack (onset)
features, and let dynamic time warping (DTW) find the path between them. A coarse pass over the
whole piece finds roughly where each part is; a fine pass, 40 s windows overlapping by 10 s at
each end and pinned to the coarse path, finds each note (only each window's middle is kept).

OUT.json holds every note in the RECORDING's own seconds:
    {"notes": [{"t": start, "end": end, "pitch": midi, "track": n}, ...], "check": {...}}
and a check: how far the fine pass moved each note from the coarse one (two passes that
disagree by seconds mean the match failed somewhere). There is no right answer to compare a
real recording against, so the real check is the ear: --check writes a stereo file, the
recording on the left and a click on every aligned note start on the right.
Needs: numpy, scipy, librosa, mido, soundfile.
"""
import argparse, json, sys
import numpy as np, librosa, mido, soundfile as sf
from scipy.signal import fftconvolve

SR = 22050
H_FINE, H_COARSE = 256, 2048
WINDOW, OVERLAP = 40.0, 10.0  # fine windows, pinned at both ends to the coarse path


def read_notes(path):
    mid = mido.MidiFile(path)
    notes, on = [], {}
    # mido's own iteration gives seconds but loses which track (manual) a note is on, so walk
    # each track against the tempo map gathered from all of them.
    tempo_map = []  # (tick, tempo)
    for tr in mid.tracks:
        tick = 0
        for m in tr:
            tick += m.time
            if m.type == 'set_tempo':
                tempo_map.append((tick, m.tempo))
    tempo_map.sort()
    if not tempo_map or tempo_map[0][0] > 0:
        tempo_map.insert(0, (0, 500000))
    tpb = mid.ticks_per_beat
    ticks = np.array([k for k, _ in tempo_map], float)
    secs = [0.0]
    for i in range(1, len(tempo_map)):
        secs.append(secs[-1] + (tempo_map[i][0] - tempo_map[i - 1][0]) * tempo_map[i - 1][1] / 1e6 / tpb)
    secs = np.array(secs)
    tempos = np.array([v for _, v in tempo_map], float)

    def to_s(tick):
        i = np.searchsorted(ticks, tick, side='right') - 1
        return float(secs[i] + (tick - ticks[i]) * tempos[i] / 1e6 / tpb)

    for ti, tr in enumerate(mid.tracks):
        tick = 0
        for m in tr:
            tick += m.time
            if m.type == 'note_on' and m.velocity > 0:
                on.setdefault((ti, m.channel, m.note), []).append(tick)
            elif m.type in ('note_off', 'note_on'):
                k = (ti, m.channel, m.note)
                if on.get(k):
                    t0 = on[k].pop(0)
                    notes.append((to_s(t0), to_s(tick), m.note, ti))
    notes.sort()
    return notes


def render(notes):
    end = max(e for _, e, _, _ in notes) + 1
    out = np.zeros(int(end * SR) + SR)
    for t0, t1, p, _ in notes:
        n = max(int((t1 - t0) * SR), 64)
        f = 440 * 2 ** ((p - 69) / 12)
        tt = np.arange(n) / SR
        env = np.minimum(1, tt / 0.02) * np.clip((n / SR - tt) / 0.03, 0, 1)
        w = sum(a * np.sin(2 * np.pi * f * k * tt) for k, a in ((1, 1), (2, .5), (3, .3), (4, .15)) if f * k < SR / 2)
        i0 = int(t0 * SR)
        out[i0:i0 + n] += env * w
    rng = np.random.default_rng(1)
    L = int(4.5 * SR)
    ir = rng.standard_normal(L) * np.exp(-6.9 * np.arange(L) / SR / 4.5)
    ir[0] = 4
    out = fftconvolve(out, ir)
    return out / (np.abs(out).max() + 1e-9)


def feats(y, hop):
    """Pitch colour (chroma, from log loudness), the attack strength, and the chroma of what has
    just got louder: the last is what finds a note's start through a long echo."""
    C = np.log1p(100 * np.abs(librosa.cqt(y, sr=SR, hop_length=hop, n_bins=252, bins_per_octave=36)))
    c = librosa.feature.chroma_cqt(C=C, sr=SR, hop_length=hop, bins_per_octave=36)
    o = librosa.onset.onset_strength(y=y, sr=SR, hop_length=hop)[:c.shape[1]]
    o = o / (o.max() + 1e-9)
    d = np.maximum(0, np.diff(C, axis=1, prepend=C[:, :1]))
    dc = librosa.feature.chroma_cqt(C=d, sr=SR, hop_length=hop, bins_per_octave=36)
    return np.vstack([librosa.util.normalize(c, axis=0), 0.6 * o[None, :], librosa.util.normalize(dc, axis=0)])


def path(X, Y, hop, subseq=False):
    _, wp = librosa.sequence.dtw(X=X, Y=Y, metric='cosine', subseq=subseq)
    wp = wp[::-1] * hop / SR
    return wp[:, 0], wp[:, 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('notes'); ap.add_argument('recording'); ap.add_argument('out')
    ap.add_argument('--check')
    a = ap.parse_args()
    notes = read_notes(a.notes)
    rec, _ = librosa.load(a.recording, sr=SR, mono=True)
    score = render(notes)
    print(f'{len(notes)} notes; note file {len(score)/SR:.0f} s, recording {len(rec)/SR:.0f} s', file=sys.stderr)

    cs, cp = path(feats(score, H_COARSE), feats(rec, H_COARSE), H_COARSE)
    Ys = feats(rec, H_FINE)
    Xs = feats(score, H_FINE)
    onsets = np.array(sorted(set(round(n[0], 4) for n in notes)))
    est = np.full(len(onsets), np.nan)
    f = lambda sec: int(sec * SR / H_FINE)
    total = len(score) / SR
    for c0 in np.arange(-OVERLAP, total, WINDOW - 2 * OVERLAP):
        a0, a1 = max(0.0, c0), min(total, c0 + WINDOW)
        sel = (onsets >= c0 + OVERLAP) & (onsets < c0 + WINDOW - OVERLAP)  # keep only the middle
        if not sel.any():
            continue
        r0, r1 = np.interp(a0, cs, cp), np.interp(a1, cs, cp)
        st, pt = path(Xs[:, f(a0):f(a1) + 1], Ys[:, f(r0):f(r1) + 1], H_FINE)
        est[sel] = np.interp(onsets[sel] - a0, st, pt) + r0
    keep = np.maximum.accumulate(np.nan_to_num(est))  # never let time run backwards
    m = lambda t: float(np.interp(t, onsets, keep))
    out_notes = [{'t': round(m(t0), 3), 'end': round(max(m(t1), m(t0) + 0.03), 3), 'pitch': p, 'track': tr}
                 for t0, t1, p, tr in notes]

    coarse = np.interp(onsets, cs, cp)
    gap = np.abs(coarse - keep) * 1000
    check = {'notes': len(notes), 'starts': len(onsets), 'recording_s': round(len(rec) / SR, 1),
             'coarse_vs_fine_median_ms': round(float(np.median(gap)), 1),
             'coarse_vs_fine_p90_ms': round(float(np.percentile(gap, 90)), 1)}
    json.dump({'notes': out_notes, 'check': check}, open(a.out, 'w'))
    print(json.dumps(check, indent=1))
    if a.check:
        clicks = np.zeros_like(rec)
        for t in keep:
            i = int(t * SR)
            clicks[i:i + 200] += np.hanning(200) * 0.5
        sf.write(a.check, np.stack([rec / (np.abs(rec).max() + 1e-9), clicks[:len(rec)]], 1), SR)


if __name__ == '__main__':
    main()
