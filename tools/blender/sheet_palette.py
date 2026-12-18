"""Sample each building's material colours off its approved look sheet.

    python3 tools/blender/sheet_palette.py            # every building
    python3 tools/blender/sheet_palette.py farm well  # some

Reads docs/art/palettes/regions.json (where each material is on the sheet) and
docs/art/sheets/<building>.png, writes docs/art/palettes/<building>.json and a
swatch strip <building>.png to look at. Plain numpy + Pillow; runs anywhere, no
Blender needed. The Blender scripts read the JSON (tools/blender/GUIDE.md).
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
PAL = ROOT / 'docs/art/palettes'
SHEETS = ROOT / 'docs/art/sheets'


def lin(c):  # sRGB 0-255 -> linear 0-1, which Blender colour sockets want
    c = np.asarray(c, float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hexs(c):
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in c)


def paper_of(img):
    a = np.asarray(img, float)
    corners = np.concatenate([a[:40, :40].reshape(-1, 3), a[:40, -40:].reshape(-1, 3),
                              a[-40:, :40].reshape(-1, 3), a[-40:, -40:].reshape(-1, 3)])
    return np.median(corners, axis=0)


THIN = {'iron', 'scale'}  # a line or two of ink: keep only what is well clear of the paper


def sample(img, boxes, paper, keep_paperlike, clear=22):
    a = np.asarray(img, float)
    px = np.concatenate([a[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in boxes])
    if not keep_paperlike:  # drop bare paper that strays into a box
        px = px[np.linalg.norm(px - paper, axis=1) > clear]
    lum = px @ [0.2126, 0.7152, 0.0722]
    order = np.argsort(lum)
    n = len(order)
    band = lambda lo, hi: px[order[int(n * lo):max(int(n * hi), int(n * lo) + 1)]].mean(axis=0)
    shades = {'dark': band(0.05, 0.25), 'base': band(0.35, 0.65), 'light': band(0.75, 0.95)}
    return {k: {'hex': hexs(v), 'srgb': [int(round(x)) for x in v],
                'linear': [round(float(x), 4) for x in lin(v)]} for k, v in shades.items()}, n


def strip(pal, path):
    names = list(pal)
    w, h = 150, 150
    im = Image.new('RGB', (w * len(names), h + 22), (245, 238, 222))
    d = ImageDraw.Draw(im)
    for i, m in enumerate(names):
        for j, k in enumerate(('dark', 'base', 'light')):
            d.rectangle([i * w, j * 50, i * w + w - 4, j * 50 + 49], fill=tuple(pal[m][k]['srgb']))
        d.text((i * w + 4, h + 5), m, fill=(40, 30, 20))
    im.save(path)


def main(want):
    regions = json.loads((PAL / 'regions.json').read_text())
    for b, mats in regions.items():
        if b == 'about' or (want and b not in want):
            continue
        img = Image.open(SHEETS / f'{b}.png').convert('RGB')
        paper = paper_of(img)
        pal, counts = {}, {}
        for m, boxes in mats.items():
            pal[m], counts[m] = sample(img, boxes, paper, keep_paperlike=(m == 'plaster'),
                                      clear=90 if m in THIN else 22)
        out = {'building': b, 'sheet': f'docs/art/sheets/{b}.png',
               'about': 'Measured by tools/blender/sheet_palette.py from the boxes in regions.json. '
                        'base is the middle tone, dark and light the shadowed and sunlit ends of the '
                        'same material. linear is for Blender colour sockets, srgb/hex for images.',
               'paper': hexs(paper), 'materials': pal}
        (PAL / f'{b}.json').write_text(json.dumps(out, indent=2) + '\n')
        strip(pal, PAL / f'{b}.png')
        print(b, {m: pal[m]['base']['hex'] + f' ({counts[m]} px)' for m in pal})


if __name__ == '__main__':
    main(set(sys.argv[1:]))
