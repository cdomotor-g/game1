"""Do the models carry the colours of the approved look sheets? Paint against drawing, material by material.

    python tools/blender/airships/colour_check.py          # needs bpy and Pillow; writes nothing but the table

Each patch is a box on the look sheet (its side or front view) and the same stretch of the model, drawn twice: its paint alone (preview.py --flat) and as the game lights it.
`off` is the distance between the drawing's average and the paint's (0-441, under 30 is a match by eye); `hue` and `sat` are how far the paint's hue (degrees) and saturation (points) are from the drawing's.
"""
import colorsys
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
K = 1.552                                                                       # sheet boxes are on a copy 1000 px wide
VIEWS = {"pp": ("pilgrims-patience", "0,0,4.1:26:90:3:45"), "sw": ("sweep-of-vossgard", "0,0,3.9:23:90:3:45"), "mm": ("mooring-mast", "0,0,4.8:23:0:3:45"), "hg": ("airship-hangar", "0,-1.5,5:44:-90:5:45")}
# prefix: {patch: (box on the sheet, box on the model's 960 x 640 view)}
BOX = {
    "pp": {"bag": ((445, 65, 520, 100), (420, 140, 540, 220)), "bag below": ((420, 115, 520, 150), (420, 245, 540, 310)), "wicker": ((330, 308, 345, 318), (605, 455, 645, 475)),
           "timber": ((500, 238, 640, 246), (230, 378, 720, 390)), "strap": ((523, 82, 530, 115), (405, 190, 413, 255)), "sandbags": ((350, 306, 440, 318), (363, 457, 390, 472)), "screw": ((742, 296, 748, 325), (875, 388, 880, 412))},
    "sw": {"bag": ((445, 55, 540, 90), (425, 100, 455, 180)), "planks": ((360, 262, 600, 280), (280, 385, 640, 400)), "planks below": ((340, 315, 600, 335), (290, 462, 700, 490)),
           "sail": ((400, 140, 560, 190), (300, 215, 700, 250)), "oar blade": ((400, 345, 418, 375), (440, 520, 455, 540)), "blue band": ((427, 45, 436, 90), (375, 100, 395, 190)), "sprit": ((340, 102, 700, 107), (260, 185, 800, 192))},
    "mm": {"legs": ((184, 258, 192, 330), (398, 440, 408, 500)), "brick": ((152, 373, 190, 390), (375, 562, 418, 592)), "cup": ((214, 118, 232, 128), (460, 195, 500, 230)), "rope": ((212, 330, 238, 352), (467, 540, 487, 558))},
    "hg": {"boards": ((450, 228, 640, 278), (440, 340, 550, 450)), "slate": ((360, 133, 700, 163), (200, 170, 700, 270)), "brick": ((400, 306, 640, 316), (260, 465, 700, 480)), "posts": ((398, 198, 403, 298), (342, 340, 350, 450))},
}


def mean(im, box, k=1.0):
    x0, y0, x1, y1 = (int(round(v * k)) for v in box)
    return np.sqrt((np.asarray(im.convert("RGB"), float)[y0:y1, x0:x1] ** 2).mean((0, 1)))


def main(names):
    rows = []
    for k in names or VIEWS:
        mid, shot = VIEWS[k]
        for mode in ("flat", "game"):
            subprocess.run([sys.executable, os.path.join(HERE, "preview.py"), "--", "--put", mid, "--prefix", "chk-" + k, "--samples", "8", "--shot", "%s:%s:960,640" % (mode, shot)] + (["--flat"] if mode == "flat" else []),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        sheet = Image.open(os.path.join(ROOT, "docs", "art", "sheets", mid + ".png"))
        flat, game = (Image.open(os.path.join(HERE, "previews", "chk-%s-%s.png" % (k, m))) for m in ("flat", "game"))
        for p, (sb, mb) in BOX[k].items():
            if not any(mb):
                continue
            s, f, g = mean(sheet, sb, K), mean(flat, mb), mean(game, mb)
            hs, hf = colorsys.rgb_to_hsv(*(s / 255)), colorsys.rgb_to_hsv(*(f / 255))
            hx = lambda c: "#%02x%02x%02x" % tuple(int(round(v)) for v in c)
            rows.append("%-20s %-13s sheet %s  paint %s  in the game's light %s   off %3d   hue %+4d  sat %+4d" % (mid, p, hx(s), hx(f), hx(g), np.linalg.norm(s - f), ((hf[0] - hs[0]) * 360 + 180) % 360 - 180, (hf[1] - hs[1]) * 100))
    print("\n".join(rows))


if __name__ == "__main__":
    main(sys.argv[1:])
