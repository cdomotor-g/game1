"""The game's pictures, see-through round the medal: python3 web.py <outdir> [id ...] -> <outdir>/<id>-<level>.webp"""
import sys, json, os, hashlib; import sheet; from designs import *; from PIL import ImageFilter
out = sys.argv[1]; os.makedirs(out, exist_ok=True); D = json.load(open(os.path.join(HERE, '..', '..', 'data', 'medals.json'))); pick = sys.argv[2:]; S = 15.; PX = 10.4
for m in D['medals']:
    if pick and m['id'] not in pick: continue
    for lv in (['bronze', 'silver', 'gold'] if 'levels' in m else [m['one']]):
        f = f"{out}/{m['id']}-{lv}.webp"
        if os.path.exists(f) and not pick: continue
        s = sheet.A[m['id']](S, lv); h, b, mt = finish(s, int(hashlib.md5((m['id'] + lv).encode()).hexdigest()[:6], 16)); mt[~s.body] = (.10, .09, .08, .9, 0)
        im = Image.fromarray(tone(render(h, b, mt, S, s.w, s.H, spp=48, tilt=.10)), 'RGB'); im.putalpha(Image.fromarray((s.body * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8)))
        k = PX / S; im = im.resize((round(s.w * k), round(s.H * k)), Image.LANCZOS); im.save(f, quality=84, method=6); print(f, im.size, os.path.getsize(f), flush=True)
