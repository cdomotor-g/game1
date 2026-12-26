"""One contact sheet per building: every preview of a model in one labelled PNG, under 1.5 MB.

    python tools/blender/contact_sheet.py [prefix ...]      (default: every model that has previews)
    python tools/blender/contact_sheet.py --staged lighthouse     (tools/blender/staged/previews/: models waiting for approval)
    python tools/blender/contact_sheet.py --monster cinder-wolf   (tools/blender/monsters/previews/ -> <id>-contact-sheet.png)

Reads docs/world/models/buildings/previews/<prefix>-<view>.png and writes <prefix>-contact-sheet.png beside them.
Needs Pillow (pip install pillow). The sheet is two views across, each labelled with its name, quantised to 256
colours and made smaller until the file is under the limit.
"""
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

PREV = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "world", "models", "buildings", "previews"))
if "--staged" in sys.argv:
    sys.argv.remove("--staged")
    PREV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "staged", "previews")
LIMIT = 1_500_000
ORDER = ["front-corner", "back-corner", "front", "right-side", "long-side", "left-side", "gable", "back",
         "nave-to-organ", "gallery-to-transept", "transept-organ", "bellows-room", "behind-pipes", "cutaway"]
MODELS = ["hut", "house", "well", "market", "farm", "town-hall", "bakery", "granary", "inn", "smithy", "trading-house",
          "brick-house", "warehouse", "guildhall"]


def views(prefix):
    out = []
    for f in sorted(glob.glob(os.path.join(PREV, prefix + "-*.png"))):
        name = os.path.basename(f)[len(prefix) + 1:-4]
        if name != "contact-sheet" and "-" not in name or name.replace("-", "") .isalpha():
            if name != "contact-sheet":
                out.append((name, f))
    # models whose name starts with another's (house / house-...) are told apart by the exact prefix
    return [(n, f) for n, f in out if not any(n.startswith(m + "-") for m in MODELS if m != prefix and m.startswith(prefix + "-"))]


def sheet(prefix, width):
    vs = views(prefix)
    vs.sort(key=lambda v: (ORDER.index(v[0]) if v[0] in ORDER else 99, v[0]))
    if not vs:
        return None
    cols = 2
    tw = width
    th = tw * 2 // 3
    lab = 26
    rows = (len(vs) + cols - 1) // cols
    img = Image.new("RGB", (cols * tw, rows * (th + lab)), (24, 24, 24))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    for i, (name, f) in enumerate(vs):
        im = Image.open(f).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * (th + lab)
        img.paste(im, (x, y + lab))
        d.text((x + 8, y + 4), prefix + " - " + name.replace("-", " "), fill=(235, 235, 235), font=font)
    return img


MONSTER_PREV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "monsters", "previews")
MONSTER_ORDER = ["front", "right-side", "back", "front-corner", "face", "ribs", "plates", "seams", "roots", "scales", "walk-1", "walk-2", "walk-3", "walk-4", "attack-1", "attack-2", "vs-pack"]
PROOFS = os.path.normpath(os.path.join(PREV, "..", "..", "..", "proofs", "sculpt"))
IN_GAME = [("front", "front"), ("front-corner", "front corner"), ("back-corner", "back corner"), ("roof-edge", "roof edge"),
           ("built-front-corner", "the built model (?sculpt=off)"), ("phone", "on a phone")]


def in_game(building_id, width=560):
    """One sheet of what tools/sculpt-proof.mjs photographed in the 3D world for a building (docs/world/proofs/sculpt/, which is
    git-ignored): three views across, the built model and a phone shot at the end."""
    cols, tw = 3, width
    th = tw * 5 // 8
    lab = 26
    imgs = [(label, os.path.join(PROOFS, building_id + "-" + name + ".png")) for name, label in IN_GAME]
    imgs = [(l, f) for l, f in imgs if os.path.exists(f)]
    if not imgs:
        return None
    rows = (len(imgs) + cols - 1) // cols
    img = Image.new("RGB", (cols * tw, rows * (th + lab)), (24, 24, 24))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    for i, (label, f) in enumerate(imgs):
        im = Image.open(f).convert("RGB")
        im.thumbnail((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * (th + lab)
        img.paste(im, (x + (tw - im.width) // 2, y + lab))
        d.text((x + 8, y + 4), building_id + " in the world - " + label, fill=(235, 235, 235), font=font)
    return img


def monster_sheet(prefix, width=420):
    """tools/blender/monsters/previews/<prefix>-<view>.png as one labelled contact sheet, three views across."""
    names = [n for n in MONSTER_ORDER if os.path.exists(os.path.join(MONSTER_PREV, prefix + "-" + n + ".png"))]
    if not names:
        return None
    cols, tw = 3, width
    th = tw * 2 // 3
    lab = 26
    rows = (len(names) + cols - 1) // cols
    img = Image.new("RGB", (cols * tw, rows * (th + lab)), (24, 24, 24))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    for i, n in enumerate(names):
        im = Image.open(os.path.join(MONSTER_PREV, prefix + "-" + n + ".png")).convert("RGB")
        im = im.resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * (th + lab)
        img.paste(im, (x, y + lab))
        d.text((x + 8, y + 4), prefix + " - " + n.replace("-", " "), fill=(235, 235, 235), font=font)
    return img


VEHICLE_PREV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vehicles", "previews")
VEHICLE_ORDER = ["front-corner", "right-side", "back-corner", "front", "back", "moved", "moved-top", "empties", "closeup-wheel", "closeup-cab", "closeup-front", "closeup-tilt", "closeup-back", "with-person", "front-corner-left"]
SHEETS = os.path.normpath(os.path.join(PREV, "..", "..", "..", "..", "art", "sheets"))


def vehicle_sheet(prefix, width=420):
    """tools/blender/vehicles/previews/<prefix>-<view>.png as one labelled contact sheet, three views across, under the look sheet."""
    names = [n for n in VEHICLE_ORDER if os.path.exists(os.path.join(VEHICLE_PREV, prefix + "-" + n + ".png"))]
    if not names:
        return None
    cols, tw = 3, width
    th = tw * 2 // 3
    lab = 26
    look = os.path.join(SHEETS, prefix + ".png")
    lw = cols * tw
    lh = 0
    look_im = None
    if os.path.exists(look):
        look_im = Image.open(look).convert("RGB")
        lh = lw * look_im.height // look_im.width
        look_im = look_im.resize((lw, lh), Image.LANCZOS)
    rows = (len(names) + cols - 1) // cols
    img = Image.new("RGB", (cols * tw, (lh + lab if look_im else 0) + rows * (th + lab)), (24, 24, 24))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    top = 0
    if look_im:
        d.text((8, 4), prefix + " - the approved look sheet (front, right side, back)", fill=(235, 235, 235), font=font)
        img.paste(look_im, (0, lab))
        top = lab + lh
    for i, n in enumerate(names):
        im = Image.open(os.path.join(VEHICLE_PREV, prefix + "-" + n + ".png")).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, top + (i // cols) * (th + lab)
        img.paste(im, (x, y + lab))
        moved = "moved (wheels 15 deg, steer 25 left, pole level)" if "moved-top" in names else "moved (every wheel turned 15 deg)"
        label = {"moved": moved, "empties": "empties (hitch, seat, cargo, light" + (", smoke)" if "closeup-cab" in names else ")"),
                 "with-person": "with a person (1.75 m)"}.get(n, n.replace("-", " "))
        d.text((x + 8, y + 4), prefix + " - " + label, fill=(235, 235, 235), font=font)
    return img


def main():
    if sys.argv[1:2] == ["--vehicle"]:
        for p in sys.argv[2:]:
            out = os.path.join(VEHICLE_PREV, p + "-contact-sheet.png")
            img = None
            for width in (460, 420, 380, 340, 300):
                img = vehicle_sheet(p, width)
                if img is None:
                    break
                img.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
                if os.path.getsize(out) < LIMIT:
                    break
            if img is not None:
                print(p, os.path.getsize(out), "bytes", width, "px a view")
        return
    if sys.argv[1:2] == ["--monster"]:
        for p in sys.argv[2:]:
            out = os.path.join(MONSTER_PREV, p + "-contact-sheet.png")
            img = None
            for width in (460, 420, 380, 340):
                img = monster_sheet(p, width)
                if img is None:
                    break
                img.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
                if os.path.getsize(out) < LIMIT:
                    break
            if img is not None:
                print(p, os.path.getsize(out), "bytes", width, "px a view")
        return
    if sys.argv[1:2] == ["--in-game"]:
        for b in sys.argv[2:]:
            out = os.path.join(PREV, b + "-in-game-contact-sheet.png")
            for width in (560, 480, 420, 360):
                img = in_game(b, width)
                if img is None:
                    break
                img.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
                if os.path.getsize(out) < LIMIT:
                    break
            if img is not None:
                print(b, os.path.getsize(out), "bytes")
        return
    prefixes = sys.argv[1:] or MODELS
    for p in prefixes:
        out = os.path.join(PREV, p + "-contact-sheet.png")
        for width in (640, 560, 480, 420, 360):
            img = sheet(p, width)
            if img is None:
                break
            img.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
            if os.path.getsize(out) < LIMIT:
                break
        if img is not None:
            print(p, os.path.getsize(out), "bytes", width, "px a view")


if __name__ == "__main__":
    main()
