"""Lay pictures out in one grid, to look at or to send.

    python tools/blender/characters/picture_sheet.py OUT.jpg COLUMNS CELL_WIDTH picture.png [picture.png ...]

Every cell takes the first picture's shape; a picture of another shape is fitted inside it. JPEG, quality 88, on the look sheet's paper.
"""
import sys

from PIL import Image, ImageOps

out, cols, w, files = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
first = Image.open(files[0])
h = round(w * first.height / first.width)
sheet = Image.new("RGB", (cols * w, -(-len(files) // cols) * h), (0xE9, 0xDF, 0xC4))
for i, f in enumerate(files):
    im = ImageOps.contain(Image.open(f).convert("RGBA"), (w, h), Image.LANCZOS)
    sheet.paste(im, (i % cols * w + (w - im.width) // 2, i // cols * h + (h - im.height) // 2), im)
sheet.save(out, quality=88)
print(out, sheet.size)
