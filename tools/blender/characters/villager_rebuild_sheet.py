"""The contact sheet of the rebuilt villager, whole-figure rows first: each view beside the look sheet's matching view at the same height, the head from four
sides, a frame of each clip, round 4's villager beside this one. Under 1.5 MB.

    python tools/blender/characters/villager_rebuild_sheet.py        (after preview_villager_rebuild.py)
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PREV = os.path.join(HERE, "previews")
SHEET = os.path.join(ROOT, "docs", "art", "sheets", "character-corin-vale.png")
DEST = os.path.join(PREV, "living-test-villager-colab-contact-sheet.png")
FRONT, SIDE, BACK = (80, 30, 470, 745), (540, 35, 800, 745), (900, 35, 1290, 745)
PAPER = (0xE9, 0xDF, 0xC4)
LIMIT = 1_500_000
CLIPS = ["Idle_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Fixing_Kneeling", "Sword_Attack", "Interact", "PickUp_Table"]


def font(n):
    try:
        return ImageFont.truetype("arial.ttf", n)
    except OSError:
        return ImageFont.load_default()


def p(n):
    return os.path.join(PREV, f"living-test-villager-colab-{n}.png")


def figure(path):
    """the render on the sheet's paper, cut to the figure"""
    im = Image.open(path).convert("RGBA")
    box = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    im = im.crop(box)
    bg = Image.new("RGB", im.size, PAPER)
    bg.paste(im, mask=im.getchannel("A"))
    return bg


def labelled(img, text, h):
    w = int(img.width * h / img.height)
    im = img.resize((w, h), Image.LANCZOS)
    out = Image.new("RGB", (w, h + 22), (24, 24, 24))
    out.paste(im, (0, 22))
    ImageDraw.Draw(out).text((6, 3), text, fill=(235, 235, 235), font=font(15))
    return out


def row(tiles, gap=6):
    H = max(t.height for t in tiles)
    out = Image.new("RGB", (sum(t.width for t in tiles) + gap * (len(tiles) - 1), H), (24, 24, 24))
    x = 0
    for t in tiles:
        out.paste(t, (x, 0))
        x += t.width + gap
    return out


def main():
    sheet = Image.open(SHEET).convert("RGB")
    for H in (560, 480, 420, 360):
        s = lambda box, label, view: [labelled(sheet.crop(box), "look sheet, " + label, H), labelled(figure(p(view)), "model, " + label, H)]
        rows = [row(s(FRONT, "front", "front") + s(SIDE, "right side", "right") + s(BACK, "back", "back"))]
        h2 = H * 4 // 10
        rows.append(row([labelled(Image.open(p("face-" + v)).convert("RGB"), "head, " + v.replace("-", " "), h2 * 7 // 4) for v in ("front", "side", "three-quarter", "back")]))
        h3 = H * 5 // 12
        rows.append(row([labelled(Image.open(p("clip-" + c)).convert("RGB"), c, h3) for c in CLIPS]))
        if os.path.exists(p("vs-round4")):
            rows.append(row([labelled(Image.open(p("vs-round4")).convert("RGB"), "round 4 (left) beside this one (right), same scale", H * 6 // 10),
                             labelled(Image.open(p("vs-round4-faces")).convert("RGB"), "the faces: round 4 (left), this (right)", H * 6 // 10)]))
        W = max(r.width for r in rows)
        out = Image.new("RGB", (W, sum(r.height for r in rows) + 6 * len(rows)), (24, 24, 24))
        y = 0
        for r in rows:
            out.paste(r, (0, y))
            y += r.height + 6
        out.save(DEST, optimize=True)
        if os.path.getsize(DEST) >= LIMIT:
            out.quantize(colors=256, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG).save(DEST, optimize=True)
        if os.path.getsize(DEST) < LIMIT:
            break
    print(DEST, os.path.getsize(DEST), "bytes", out.size)


if __name__ == "__main__":
    main()
