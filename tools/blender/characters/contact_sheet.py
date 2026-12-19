"""One contact sheet for a character: the look sheet, four stills at rest, a walk strip, a kneel, a jog and a swing, the face, and
the figure beside ranger-man. Under 1.5 MB.

    python tools/blender/characters/contact_sheet.py [corin-vale]
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PREV = os.path.join(HERE, "previews")
LIMIT = 1_500_000


def font(n):
    try:
        return ImageFont.truetype("arial.ttf", n)
    except OSError:
        return ImageFont.load_default()


def labelled(img, text, h):
    w = int(img.width * h / img.height)
    im = img.resize((w, h), Image.LANCZOS)
    out = Image.new("RGB", (w, h + 22), (24, 24, 24))
    out.paste(im, (0, 22))
    ImageDraw.Draw(out).text((6, 3), text, fill=(235, 235, 235), font=font(15))
    return out


def row(items, h):
    tiles = [labelled(Image.open(f).convert("RGB"), t, h) for t, f in items if os.path.exists(f)]
    W = sum(t.width for t in tiles)
    out = Image.new("RGB", (W, h + 22), (24, 24, 24))
    x = 0
    for t in tiles:
        out.paste(t, (x, 0))
        x += t.width
    return out


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "corin-vale"
    p = lambda n: os.path.join(PREV, f"{name}-{n}.png")
    sheet = os.path.join(ROOT, "docs", "art", "sheets", f"character-{name}.png")
    for H in (330, 300, 270, 240):
        rows = [
            row([("look sheet (approved)", sheet)], H * 7 // 10),
            row([("front, Idle_Loop", p("front")), ("right side", p("right")), ("back", p("back")), ("three-quarter", p("three-quarter")), ("face", p("face"))], H),
            row([(f"Walk_Loop {i}", p(f"walk-{i}")) for i in (1, 2, 3, 4)] + [("Fixing_Kneeling 1", p("kneel-1")), ("Fixing_Kneeling 2", p("kneel-2"))], H),
            row([("Fixing_Kneeling, from behind", p("kneel-3")), ("Jog_Fwd_Loop", p("jog-1")), ("Sword_Attack 1", p("swing-1")), ("Sword_Attack 2", p("swing-2")), ("beside ranger-man", p("compare"))], H),
        ]
        W = max(r.width for r in rows)
        out = Image.new("RGB", (W, sum(r.height for r in rows)), (24, 24, 24))
        y = 0
        for r in rows:
            out.paste(r, (0, y))
            y += r.height
        dest = os.path.join(PREV, f"{name}-contact-sheet.jpg")
        out.save(dest, quality=82, optimize=True)
        if os.path.getsize(dest) < LIMIT:
            break
    print(dest, os.path.getsize(dest), "bytes", out.size)


if __name__ == "__main__":
    main()
