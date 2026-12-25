"""The contact sheet of the rebuilt villager (round 8), whole-figure rows first: each view beside the look sheet's matching view at the same height, the same
beside the sheet under the GAME'S light, the head from four sides, close-ups (cloak, hood, hem, front edge, leather, satchel, boots), a frame of each clip, the
round before beside this one, him beside two people already in the game, and the colour table (sheet colour, albedo, colour as lit in the game). Under 1.5 MB.

    python tools/blender/characters/villager_rebuild_sheet.py        (after preview_villager_rebuild.py)

Also writes living-test-villager-colab-colour-table.png and the table as colour-table.json beside it.
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PREV = os.environ.get("VILLAGER_PREV") or os.path.join(HERE, "previews")
SHEET = os.path.join(ROOT, "docs", "art", "sheets", "character-corin-vale.png")
DEST = os.path.join(PREV, "living-test-villager-colab-contact-sheet.png")
TABLE = os.path.join(PREV, "living-test-villager-colab-colour-table.png")
FRONT, SIDE, BACK = (80, 30, 470, 745), (540, 35, 800, 745), (900, 35, 1290, 745)
PAPER = (0xE9, 0xDF, 0xC4)
LIMIT = 1_500_000
CLIPS = ["Idle_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Fixing_Kneeling", "Sword_Attack", "Interact", "PickUp_Table"]

# where each part's main colour is read off the look sheet (x0, y0, x1, y1 on the 1360 x 768 picture): the darkest third of the pixels (ink) is thrown away, the median
# of the rest taken. `view` is the model view it is compared in. The spec's own hex is given where the spec has one.
BOXES = [
    ("cloak (back)", "cloak", (990, 300, 1180, 520), "back", "#5F7773"),
    ("cloak (front panel)", "cloak", (165, 330, 205, 520), "front", "#5F7773"),
    ("leg wraps", "wrap", (222, 575, 268, 612), "front", "#5F7773"),
    ("shirt", "linen", (368, 275, 415, 330), "back", None),
    ("waistcoat", "vest", (232, 250, 262, 350), "front", None),
    ("breeches", "breeches", (245, 420, 365, 520), "front", None),
    ("neckerchief", "scarf", (272, 150, 318, 205), "front", None),
    ("belt", "belt", (258, 372, 330, 388), "front", None),
    ("boots", "boot", (205, 655, 265, 710), "front", None),
    ("satchel", "satchel", (590, 400, 665, 455), "right", None),
    ("staff", "staff", (126, 300, 142, 480), "front", None),
    ("skin (face)", "skinface", (270, 92, 310, 120), "front", None),
    ("hair", "hair", (245, 62, 330, 95), "front", None),
]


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


def hexof(v):
    return "#%02X%02X%02X" % tuple(int(round(c)) for c in v)


def sheet_colour(sheet, box):
    a = np.array(sheet.crop(box).convert("RGB"), np.float32).reshape(-1, 3)
    lum = a.mean(1)
    a = a[lum >= np.percentile(lum, 33)]
    return np.median(a, 0)


def model_colours(part, view):
    """median colour of a part's pixels in the lit (game light) and flat (albedo) renders, found by its ID colour. None where it is hidden in that view."""
    ids = json.load(open(os.path.join(PREV, "part-ids.json")))
    idm = np.array(Image.open(p("id-" + view)).convert("RGBA"))
    lit = np.array(Image.open(p("game-" + view)).convert("RGBA"))
    flat = np.array(Image.open(p("flat-" + view)).convert("RGBA"))
    m = (np.abs(idm[..., :3].astype(int) - np.array(ids[part])).max(2) <= 3) & (lit[..., 3] > 250)
    if m.sum() < 60:
        return None
    return np.median(flat[m][:, :3], 0), np.median(lit[m][:, :3], 0), int(m.sum())


def colour_table():
    sheet = Image.open(SHEET).convert("RGB")
    rows = []
    for label, part, box, view, spec in BOXES:
        sc = sheet_colour(sheet, box)
        best = None
        for v in (view, "front", "back", "right"):
            r = model_colours(part, v)
            if r is not None and (best is None or r[2] > best[2] * 1.5 or v == view):
                best = r if (best is None or v == view or r[2] > best[2]) else best
            if v == view and r is not None:
                break
        rows.append((label, sc, best, spec))
    W, RH = 920, 46
    img = Image.new("RGB", (W, 74 + RH * len(rows)), (24, 24, 24))
    d = ImageDraw.Draw(img)
    f, fb = font(15), font(13)
    d.text((8, 6), "colour by part: the look sheet, the model's own colour (flat, ambient occlusion in it), and as lit in the game (hemisphere 0.55 + sun 0.5, world.js)", fill=(235, 235, 235), font=f)
    heads = [("part", 8), ("sheet", 205), ("spec", 330), ("albedo (flat)", 455), ("in game light", 600), ("albedo vs sheet", 745)]
    for t, x in heads:
        d.text((x, 44), t, fill=(190, 190, 190), font=fb)
    table = []
    for i, (label, sc, best, spec) in enumerate(rows):
        y = 70 + i * RH
        d.text((8, y + 14), label, fill=(235, 235, 235), font=f)
        d.rectangle((205, y + 4, 300, y + 40), fill=tuple(int(c) for c in sc))
        d.text((210, y + 14), hexof(sc), fill=(0, 0, 0) if sc.mean() > 110 else (255, 255, 255), font=fb)
        if spec:
            sp = tuple(int(spec[i:i + 2], 16) for i in (1, 3, 5))
            d.rectangle((330, y + 4, 425, y + 40), fill=sp)
            d.text((335, y + 14), spec, fill=(0, 0, 0) if sum(sp) / 3 > 110 else (255, 255, 255), font=fb)
        rec = {"part": label, "sheet": hexof(sc), "spec": spec}
        if best is not None:
            fl, lt, n = best
            d.rectangle((455, y + 4, 560, y + 40), fill=tuple(int(c) for c in fl))
            d.text((460, y + 14), hexof(fl), fill=(0, 0, 0) if fl.mean() > 110 else (255, 255, 255), font=fb)
            d.rectangle((600, y + 4, 705, y + 40), fill=tuple(int(c) for c in lt))
            d.text((605, y + 14), hexof(lt), fill=(0, 0, 0) if lt.mean() > 110 else (255, 255, 255), font=fb)
            step = float(np.abs(fl - sc).max())
            d.text((745, y + 14), "%+d  %+d  %+d  (step %d)" % (*[int(round(x)) for x in (fl - sc)], round(step)), fill=(235, 235, 235) if step < 38 else (255, 170, 120), font=fb)
            rec.update({"albedo": hexof(fl), "lit": hexof(lt), "step": round(step)})
        else:
            d.text((460, y + 14), "(hidden in these views)", fill=(160, 160, 160), font=fb)
        table.append(rec)
    img.save(TABLE, optimize=True)
    json.dump(table, open(os.path.join(PREV, "living-test-villager-colab-colour-table.json"), "w"), indent=1)
    return img


def main():
    sheet = Image.open(SHEET).convert("RGB")
    tab = colour_table()
    for H in (520, 440, 380, 330):
        s = lambda box, label, view, pre="": [labelled(sheet.crop(box), "look sheet, " + label, H), labelled(figure(p(pre + view)), "model, " + label, H)]
        rows = [row(s(FRONT, "front", "front") + s(SIDE, "right side", "right") + s(BACK, "back", "back"))]
        rows.append(row(s(FRONT, "front", "front", "game-")[:1] + [labelled(figure(p("game-front")), "model in the game's light, front", H)] +
                        [labelled(sheet.crop(SIDE), "look sheet, right side", H), labelled(figure(p("game-right")), "in the game's light, right", H)] +
                        [labelled(sheet.crop(BACK), "look sheet, back", H), labelled(figure(p("game-back")), "in the game's light, back", H)]))
        h2 = H * 4 // 10
        rows.append(row([labelled(Image.open(p("face-" + v)).convert("RGB"), "head, " + v.replace("-", " "), h2 * 7 // 4) for v in ("front", "side", "left", "three-quarter", "back")]))
        h2c = H * 3 // 10
        rows.append(row([labelled(Image.open(p("closeup-" + v)).convert("RGB"), v.replace("-", " "), h2c * 7 // 4) for v in ("cloak-back", "hood", "hem", "front-edge")]))
        rows.append(row([labelled(Image.open(p("closeup-" + v)).convert("RGB"), v.replace("-", " "), h2c * 7 // 4) for v in ("leather", "satchel", "boots", "boots-back")]))
        h3 = H * 5 // 12
        rows.append(row([labelled(Image.open(p("clip-" + c)).convert("RGB"), c, h3) for c in CLIPS]))
        if os.path.exists(p("vs-older")):
            rows.append(row([labelled(Image.open(p("vs-older")).convert("RGB"), "round 7 (left) beside round 8 (right), same scale", H * 6 // 10),
                             labelled(Image.open(p("vs-older-back")).convert("RGB"), "the same from behind", H * 6 // 10),
                             labelled(Image.open(p("vs-older-faces")).convert("RGB"), "the faces: round 7, round 8", H * 6 // 10)]))
        rows.append(row([labelled(Image.open(p(n)).convert("RGB"), t, H * 6 // 10) for n, t in
                         (("company", "in the game's light, between the game's peasant and ranger"), ("company-back", "from behind"), ("company-far", "at a player's distance"))]))
        rows.append(labelled(tab, "colour table", tab.height * 7 // 10))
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
