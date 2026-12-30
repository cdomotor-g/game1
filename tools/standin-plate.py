#!/usr/bin/env python3
"""
A stand-in plate cut from a look sheet.

A hero with an approved look sheet (docs/art/sheets/) and no painted plate shows
the sheet's own front view on their card and on every screen, until the painted
plate is drawn. This cuts that view out, sets it on the page a character plate is
drawn on, and lays the paper's tone over the whole page so it sits beside the
painted ones. The figure is the sheet's, pixel for pixel of drawing: enlarged and
toned with its paper, never redrawn.

A record wearing one says `"plateStandIn": "<the sheet>"` in its data file, which
keeps the mint queue asking for the painted plate (tools/lib/mint.mjs). When that
arrives: delete the field, then ship it with tools/ship-art.mjs as usual.

  python3 tools/standin-plate.py            write every stand-in below
"""
import os
import random
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PAGE = (1054, 1492)            # the page a character plate is drawn on
PAPER = (216, 194, 158)        # the painted plates' aged paper, at its lighter end
# plate: (sheet, the figure's middle across the sheet, the top of the window, its height), in the sheet's own pixels
STAND_INS = {
    'character-chr-23': ('character-theseus', 264, 6, 612),
    'character-chr-24': ('character-ariadne', 254, 8, 612),
}


def paper(seed, base):
    """The aged paper as a multiplier: `base` with soft mottling, thumbed edges and a few soot specks."""
    rnd = random.Random(seed)
    w, h = PAGE
    tone = Image.new('L', PAGE, 0)
    for cells, weight in ((7, 0.5), (26, 0.3), (120, 0.2)):
        small = Image.new('L', (cells, cells * h // w))
        small.putdata([rnd.randrange(256) for _ in range(small.width * small.height)])
        layer = small.resize(PAGE, Image.BICUBIC).point(lambda v, k=weight: int(v * k))
        tone = ImageChops.add(tone, layer)
    tone = tone.point(lambda v: 236 + v * 19 // 255)
    edge = Image.new('L', PAGE, 196)
    ImageDraw.Draw(edge).rectangle((46, 46, w - 46, h - 46), fill=255)
    tone = ImageChops.multiply(tone, edge.filter(ImageFilter.GaussianBlur(42)))
    draw = ImageDraw.Draw(tone)
    for _ in range(90):
        x, y = rnd.randrange(w), rnd.randrange(h)
        if 0.16 * w < x < 0.84 * w: continue      # none on the figure
        draw.point((x, y), fill=150)
    return Image.merge('RGB', [tone.point(lambda v, b=b: v * b // 255) for b in base])


def cut(plate, sheet, middle, top, height):
    src = Image.open(os.path.join(ROOT, 'docs/art/sheets', f'{sheet}.png')).convert('RGB')
    width = height * PAGE[0] / PAGE[1]
    page = src.resize(PAGE, Image.LANCZOS, box=(middle - width / 2, top, middle + width / 2, top + height))
    page = page.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    ground = src.getpixel((round(middle + width / 2) - 8, top + height // 3))   # the sheet's own clean paper
    page = ImageChops.multiply(page, paper(plate, [min(255, 255 * p // g) for p, g in zip(PAPER, ground)]))
    out = os.path.join(ROOT, 'docs/art/renders', f'{plate}.png')
    page.save(out, optimize=True)
    print(f'{plate}: {sheet} {width:.0f} x {height} px of the sheet at {PAGE[0]} x {PAGE[1]}')


if __name__ == '__main__':
    for plate, args in STAND_INS.items():
        cut(plate, *args)
