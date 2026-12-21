"""Side-by-side of a Barrow Troll build and the approved sheet: the sheet's front, right side and back on the top row, the render of the same
view under each. Used between rounds of the bake-off and for its final contact sheet.

    python tools/blender/monsters/troll_compare.py OUT.png LABEL=PREFIX [LABEL=PREFIX ...] [--dir DIR]

PREFIX names renders `<DIR>/<PREFIX>-front.png`, `-right-side.png`, `-back.png` and `-face.png` (preview_monster.py with --cam troll).
The sheet's panels are cropped by eye from docs/art/sheets/monster-barrow-troll.png; each render is trimmed to its figure first so both are
compared at about the same size.
"""
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.normpath(os.path.join(HERE, "..", "..", "..", "docs", "art", "sheets", "monster-barrow-troll.png"))
PANELS = {"front": (20, 25, 520, 745), "right-side": (530, 25, 850, 745), "back": (860, 25, 1345, 745)}
FACE = (150, 25, 400, 235)                            # the front panel's head, for the close-up


def trim(im, bg=None, pad=14, size=(330, 440)):
    """Crop a render to its figure (everything unlike its corner pixel) and fit it to `size`."""
    im = im.convert("RGB")
    bgc = im.getpixel((4, 4))
    diff = ImageChops.difference(im, Image.new("RGB", im.size, bgc))
    # the ground is a different colour from the sky: look for what differs from both the sky and the ground
    gnd = im.getpixel((4, im.height - 6))
    d2 = ImageChops.difference(im, Image.new("RGB", im.size, gnd))
    mask = ImageChops.darker(diff, d2).convert("L").point(lambda v: 255 if v > 28 else 0)
    box = mask.getbbox() or (0, 0, im.width, im.height)
    box = (max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad))
    c = im.crop(box)
    c.thumbnail(size, Image.LANCZOS)
    out = Image.new("RGB", size, (60, 60, 58))
    out.paste(c, ((size[0] - c.width) // 2, size[1] - c.height - 4 if False else (size[1] - c.height) // 2))
    return out


def main():
    args = sys.argv[1:]
    d = HERE + os.sep + "previews"
    notes = []
    while "--note" in args:                                  # a text panel under the rows: --note "text"
        i = args.index("--note")
        notes.append(args[i + 1])
        del args[i:i + 2]
    if "--dir" in args:
        i = args.index("--dir")
        d = args[i + 1]
        del args[i:i + 2]
    out, builds = args[0], [a.rsplit("=", 1) for a in args[1:]]
    sheet = Image.open(SHEET).convert("RGB")
    tw, th, lab = 330, 440, 26
    views = ["front", "right-side", "back", "face"]
    rows = [("the approved sheet", None)] + builds
    note_h = 90 * len(notes)
    img = Image.new("RGB", (tw * len(views), (th + lab) * len(rows) + note_h), (24, 24, 24))
    dr = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    for r, (label, prefix) in enumerate(rows):
        y = r * (th + lab)
        for c, v in enumerate(views):
            if prefix is None:
                crop = sheet.crop(FACE if v == "face" else PANELS[v])
                crop.thumbnail((tw, th), Image.LANCZOS)
                tile = Image.new("RGB", (tw, th), (226, 214, 190))
                tile.paste(crop, ((tw - crop.width) // 2, (th - crop.height) // 2))
            else:
                f = os.path.join(d, f"{prefix}-{v}.png")
                if not os.path.exists(f):
                    tile = Image.new("RGB", (tw, th), (40, 40, 40))
                elif v == "face":
                    t0 = Image.open(f).convert("RGB")
                    t0.thumbnail((tw, th), Image.LANCZOS)
                    tile = Image.new("RGB", (tw, th), (60, 60, 58))
                    tile.paste(t0, ((tw - t0.width) // 2, (th - t0.height) // 2))
                else:
                    tile = trim(Image.open(f))
            img.paste(tile, (c * tw, y + lab))
            dr.text((c * tw + 8, y + 4), f"{label} - {v.replace('-', ' ')}", fill=(235, 235, 235), font=font)
    import textwrap
    for i, n in enumerate(notes):
        y = (th + lab) * len(rows) + i * 90 + 8
        for k, line in enumerate(textwrap.wrap(n, 150)[:4]):
            dr.text((10, y + k * 20), line, fill=(235, 235, 235), font=font)
    img.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
    print(out, img.size)


if __name__ == "__main__":
    main()
