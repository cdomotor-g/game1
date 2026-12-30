"""The medals laid side by side on dark linen, on their ribbons: python3 tools/medals/scene.py out.jpg [px_per_mm] [spp]"""
import sys, json; import sheet; from designs import *
RIB = {'town': [(.040, .085, .040), (.40, .33, .19)], 'explorer': [(.26, .125, .025), (.055, .030, .018)], 'sailor': [(.022, .052, .105), (.40, .37, .29)],
       'scholar': [(.075, .024, .070), (.36, .30, .19)], 'legends': [(.165, .018, .016), (.30, .19, .04)], 'secret': [(.018, .018, .019), (.36, .32, .25)]}
CW, Y0, Y1 = 58., -29., 65.

def hang(S, name, level, group, seed):
    """One medal with its jump ring, ribbon and pin bar. Returns height, bump, material over a cell of the cloth."""
    s = sheet.A[name](S, level); h, b, m = finish(s, seed); c = Relief(S, -CW / 2, CW / 2, Y0, Y1); rng = np.random.default_rng(seed + 50); X, Y = c.X, c.Y
    H = np.zeros_like(X); Bm = noise(X.shape, .35 * S, rng, 2) * .01; M = np.zeros(X.shape + (5,), np.float32)
    # linen: threads over and under
    p = .42; jx, jy = noise(X.shape, 2.5 * S, rng, 2) * .06, noise(X.shape, 2.5 * S, rng, 2) * .06; U, Vv = (X + jx) / p, (Y + jy) / p; ck = (np.floor(U) + np.floor(Vv)) % 2
    wv = np.where(ck > 0, np.abs(np.sin(U * math.pi)) ** .6, np.abs(np.sin(Vv * math.pi)) ** .6); H += .16 * wv
    tone_ = .85 + .15 * wv + .08 * noise(X.shape, .3 * S, rng, 2) + .06 * noise(X.shape, 9 * S, rng, 2)
    M[..., 0], M[..., 1], M[..., 2] = .060 * tone_, .049 * tone_, .040 * tone_; M[..., 3] = .85
    # ribbon: a flat length gathered to the ring
    top, sh, bot = 60., 43., 32.6; hw = np.where(Y > sh, 11.5, np.interp(Y, [bot - 3, bot, sh], [2.4, 3.1, 11.5])); hw = hw + noise(X.shape, 3 * S, rng, 2) * .05
    u = X / hw; on = (np.abs(u) < 1) & (Y > bot + .8 * (u * u) - .3) & (Y < top); g = np.clip((sh + 3 - Y) / (sh - bot), 0, 1)
    z = 1.0 + 2.6 * np.clip((40 - Y) / 6, 0, 1) + .22 * np.sin(Y * .42 + X * .1) + g * .85 * np.cos(u * math.pi * 3.0) * np.clip(1 - .3 * u * u, 0, 1) + .9 * np.exp(-((Y - 33.7) / 1.3) ** 2)
    rz = np.where(on, z, 0); ed = np.clip((1 - np.abs(u)) * hw / .35, 0, 1); rz *= .55 + .45 * np.sqrt(ed); a, bb = [np.array(q, np.float32) for q in RIB[group]]
    st = (np.abs(u) < .17) | ((np.abs(u) > .62) & (np.abs(u) < .74)); fade = .85 + .22 * smooth((X * .02 + noise(X.shape, 7 * S, rng, 3)) * .5 + .5); rib = np.abs(np.sin(Y / .36 * math.pi))
    col = np.where(st[..., None], bb, a) * (fade * (.72 + .28 * rib))[..., None]; col = col + .035 * np.clip(.4 - ed, 0, 1)[..., None]
    H = np.where(on, np.maximum(H, rz), H); M[on, :3] = col[on]; M[on, 3] = .62; Bm = np.where(on, rib * .035 + np.abs(np.sin(X / .2 * math.pi)) * .010 + Bm * .5, Bm)
    # the ring, over the loop on one side and under it on the other
    def metal(f, mask, k):
        nonlocal H, M, Bm
        t = M_[level]; q = mask & (f > H); wear = smooth(k)[..., None]; col = t['mid'] * (1 - wear) + t['hi'] * wear; dk = smooth((.35 - k) / .5)[..., None] * .85; col = col * (1 - dk) + t['lo'] * dk
        H = np.where(q, f, H); M[q, :3] = col[q]; M[q, 3] = (t['ro'][1] + (t['ro'][0] - t['ro'][1]) * smooth(k))[q]; M[q, 4] = 1; Bm = np.where(q, noise(X.shape, .15 * S, rng, 2) * .004, Bm)
    oy, ox = int((Y1 - s.y1) * S), int((s.x0 + CW / 2) * S); W = (slice(oy, oy + s.H), slice(ox, ox + s.w)); q = s.body & (h > 0)
    H[W] = np.where(q, h + .25, H[W]); M[W] = np.where(q[..., None], m, M[W]); Bm[W] = np.where(q, b, Bm[W])
    e = np.abs(np.hypot(X, Y - 30.2) - 4.1) / .8; t = np.sqrt(np.clip(1 - e * e, 0, 1)); under = np.zeros(X.shape, bool); under[W] = s.body; under &= X > 0
    metal(2.9 + 1.5 * t, (e < 1) & ~under & ~on, t * 1.3 - .4)
    # the pin bar
    d = edt(c.mask([(-13, 57.6), (13, 57.6), (13, 62.4), (-13, 62.4)])) / S; t = np.sqrt(np.clip(1 - (1 - np.clip(d / 1.0, 0, 1)) ** 2, 0, 1)); inn = np.clip((d - 1.25) / .25, 0, 1); f = 1.4 + 1.9 * t - .55 * inn
    metal(f, d > 0, np.where(inn > 0, .55 - inn * .5 + .2 * noise(X.shape, 2 * S, rng, 3), t * 1.2 - .2))
    for x in (-10.8, 10.8): metal(3.0 + .9 * np.sqrt(np.clip(1 - ((X - x) ** 2 + (Y - 60) ** 2) / .8, 0, 1)), (X - x) ** 2 + (Y - 60) ** 2 < .8, np.full(X.shape, .8, np.float32))
    return H, Bm.astype(np.float32), M
M_ = {k: dict(hi=np.array(v['hi'], np.float32), mid=np.array(v['mid'], np.float32), lo=np.array(v['lo'], np.float32), ro=v['rough']) for k, v in METAL.items()}

if __name__ == '__main__':
    out, S, spp = sys.argv[1], float((sys.argv + ['', '7'])[2] or 7) if len(sys.argv) > 2 else 7., int(sys.argv[3]) if len(sys.argv) > 3 else 48
    D = json.load(open(os.path.join(HERE, '..', '..', 'data', 'medals.json'))); by = {g['id']: [m for m in D['medals'] if m['group'] == g['id']] for g in D['groups']}; nm = {g['id']: g['name'] for g in D['groups']}
    rows = [('town',), ('explorer',), ('sailor',), ('scholar', 'secret'), ('legends',)]; W = int(5 * CW * S); F_ = lambda n, z: ImageFont.truetype('/usr/share/fonts/truetype/crosextra/' + n, int(z * S)); parts = []; k = 0
    for r in rows:
        ms = [(g, m) for g in r for m in by[g]]; cells = []
        for g, m in ms:
            lv = m.get('one') or ('gold', 'bronze', 'silver')[k % 3]; k += 1; cells.append(hang(S, m['id'], lv, g, 7 + k * 5))
        h, b, m_ = [np.concatenate([c[i] for c in cells], 1) for i in range(3)]; im = Image.fromarray(tone(render(h, b, m_, S, h.shape[1], h.shape[0], spp=spp, tilt=.10))); H = im.size[1]; bar = int(13 * S)
        card = Image.new('RGB', (W, H + bar), (33, 28, 24)); x0 = (W - im.size[0]) // 2; card.paste(im, (x0, 0)); d = ImageDraw.Draw(card)
        for i, (g, m) in enumerate(ms):
            x = x0 + (i + .5) * im.size[0] / len(ms); d.text((x, H + 4.4 * S), m['name'], font=F_('Caladea-Bold.ttf', 4.1), fill=(236, 222, 192), anchor='mm'); d.text((x, H + 9.0 * S), nm[g], font=F_('Caladea-Regular.ttf', 3.1), fill=(176, 158, 128), anchor='mm')
        parts.append(np.asarray(card)); print(r, flush=True)
    im = Image.fromarray(np.concatenate(parts, 0)); im.save(out, quality=90); print(im.size)
