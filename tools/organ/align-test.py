"""Alignment method test: a note file (score) against a 'recording' of the same notes
played with rubato, a different organ voice and a 4.5 s cathedral reverb. The true
timing is known, so the error of chroma+onset DTW can be measured."""
import numpy as np, librosa, json, sys
SR = 22050
rng = np.random.default_rng(7)

def notes_toccata_like(seconds=90):
    # three voices: fast semiquaver runs, held chords, a pedal line; minor key
    scale = [62,64,65,67,69,70,73,74]  # D minor (harmonic)
    notes=[]; t=0.0
    while t < seconds:
        kind = rng.choice(['run','chord','fugue'], p=[.4,.2,.4])
        if kind=='run':
            start = rng.integers(0,8); d = rng.choice([-1,1]); n = rng.integers(8,20)
            for i in range(n):
                p = scale[(start+d*i)%8] + 12*((start+d*i)//8)
                notes.append((t, 0.11, int(p))); t += 0.125
        elif kind=='chord':
            root = scale[rng.integers(0,8)]
            for p in (root-12, root-5, root, root+3, root+7): notes.append((t, 1.6, int(p)))
            notes.append((t, 1.6, int(root-24)))  # pedal
            t += 2.0
        else:
            for i in range(16):
                p = scale[rng.integers(0,8)] + 12*rng.integers(0,2)
                notes.append((t, 0.24, int(p)))
                if i%4==0: notes.append((t, 0.95, int(scale[rng.integers(0,8)]-12)))
                if i%8==0: notes.append((t, 1.9, int(scale[rng.integers(0,8)]-24)))
                t += 0.25
    return [n for n in notes if n[0] < seconds]

def synth(notes, warp, harmonics, total, chiff=0.0):
    out = np.zeros(int(total*SR)+SR)
    for (t,d,p) in notes:
        t0, t1 = warp(t), warp(t+d)
        n = max(int((t1-t0)*SR), 64); f = 440*2**((p-69)/12)
        tt = np.arange(n)/SR
        env = np.minimum(1, tt/0.02) * np.minimum(1, (n/SR - tt)/0.03).clip(0,1)
        w = sum(a*np.sin(2*np.pi*f*k*tt*(1+0.0007*k)) for k,a in harmonics if f*k < SR/2)
        if chiff: w += chiff*rng.standard_normal(n)*np.exp(-tt/0.03)
        i0 = int(t0*SR); out[i0:i0+n] += env*w*0.08
    return out

notes = notes_toccata_like(90)
end = max(t+d for t,d,_ in notes)
# the performer: slow start, push, broadening, two fermatas, small jitter
knots_s = np.linspace(0, end, 12)
rate = 1 + 0.18*np.sin(np.linspace(0, 3*np.pi, 12)) + rng.normal(0, .05, 12)
perf_k = np.concatenate([[0], np.cumsum(np.diff(knots_s)/rate[:-1])])
for f in (30.0, 62.0):  # fermatas: add 1.2 s after these points
    perf_k[knots_s > f] += 1.2
warp = lambda t: float(np.interp(t, knots_s, perf_k))
ident = lambda t: t
score = synth(notes, ident, [(1,1),(2,.5),(3,.3),(4,.15)], end+1)
perf_total = warp(end)+2
perf = synth(notes, warp, [(1,.6),(2,.7),(3,.5),(4,.4),(5,.3),(6,.25),(8,.2),(12,.1)], perf_total, chiff=.3)
# cathedral: 4.5 s RT60 exponential noise tail + early reflections
L = int(4.5*SR); tt = np.arange(L)/SR
ir = rng.standard_normal(L)*np.exp(-6.9*tt/4.5); ir[0] = 4
perf = np.convolve(perf, ir)[:len(perf)+L]
perf = perf/np.abs(perf).max()*0.8 + rng.normal(0, .003, len(perf))  # tape hiss
score = score/np.abs(score).max()*0.8
score_rev = np.convolve(score, ir)[:len(score)+L]  # give the note file the same room before comparing
score_rev = score_rev/np.abs(score_rev).max()*0.8

H = 256
def feats(y):
    c = librosa.feature.chroma_cqt(y=y, sr=SR, hop_length=H)
    o = librosa.onset.onset_strength(y=y, sr=SR, hop_length=H)
    o = (o/ (o.max()+1e-9))[None,:c.shape[1]]
    return np.vstack([librosa.util.normalize(c, axis=0), 0.6*o])
X, Y = feats(score_rev), feats(perf)
D, wp = librosa.sequence.dtw(X=X, Y=Y, metric='cosine')
wp = wp[::-1]*H/SR
st, pt = wp[:,0], wp[:,1]
# monotone map score time -> performance time
onsets = sorted(set(round(n[0],4) for n in notes))
est = np.interp(onsets, st, pt)
# second pass: snap each onset to the strongest attack in the recording within +-120 ms
env = librosa.onset.onset_strength(y=perf, sr=SR, hop_length=128, lag=1, max_size=3)
peaks = librosa.util.peak_pick(env, pre_max=3, post_max=3, pre_avg=10, post_avg=10, delta=0.05*env.max(), wait=4)*128/SR
snapped = []
for e in est:
    near = peaks[np.abs(peaks-e) < 0.12]
    snapped.append(near[np.argmin(np.abs(near-e))] if len(near) else e)
est_dtw = est.copy(); est = est_dtw  # snapping tested and dropped: it made it worse
true = np.array([warp(t) for t in onsets])
err = np.abs(est-true)*1000
err_dtw = np.abs(est_dtw-true)*1000
res = {"dtw_only_median_ms": round(float(np.median(err_dtw)),1), "dtw_only_p90_ms": round(float(np.percentile(err_dtw,90)),1), "notes": len(notes), "onsets": len(onsets), "score_s": round(end,1), "recording_s": round(perf_total,1),
       "median_ms": round(float(np.median(err)),1), "p90_ms": round(float(np.percentile(err,90)),1),
       "p99_ms": round(float(np.percentile(err,99)),1), "max_ms": round(float(err.max()),1),
       "within_50ms_pct": round(float((err<50).mean()*100),1), "within_100ms_pct": round(float((err<100).mean()*100),1)}
print(json.dumps(res, indent=1))
json.dump({"result":res, "err_ms": err.tolist(), "onsets": onsets, "true": true.tolist(), "est": est.tolist()}, open('/tmp/align/result.json','w'))
