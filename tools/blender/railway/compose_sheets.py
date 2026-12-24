"""Contact sheets and print sheets of the railway models (Pillow; run with the system Python).

    python tools/blender/railway/compose_sheets.py contact buffer-stop|railway-signal|station
    python tools/blender/railway/compose_sheets.py print   buffer-stop|railway-signal|station
    python tools/blender/railway/compose_sheets.py jpg     (afterwards: every preview PNG becomes a JPEG)

contact: previews/<id>-contact-sheet.png: the approved look sheet across the top, then front, both sides, back, two corners, the 1.75 m person,
         and this model's own close-ups (the signal's arm dropped, the buffer stop on the game's track), labelled, under 1.5 MB.
print:   previews/<id>-print-sheet.jpg: the game model, the STL from the front and from behind, a close-up of the thinnest part, and the size in
         millimetres with the check's numbers (read from print/<id>.report.json).
"""
import glob
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PREV = os.path.join(HERE, "previews")
LIMIT = 1_500_000
W = 1920
VIEWS = {
    "buffer-stop": ["front", "left-side", "right-side", "back", "front-corner", "back-corner", "with-person", "track", "closeup-beam", "closeup-braces"],
    "railway-signal": ["front", "left-side", "right-side", "back", "front-corner", "back-corner", "arm-dropped", "arm-dropped-corner", "arm-dropped-back",
                       "with-person", "closeup-head", "closeup-head-dropped", "closeup-base", "closeup-ladder"],
    "station": ["front", "left-side", "right-side", "back", "front-corner", "back-corner", "with-person", "closeup-gable", "closeup-platform", "closeup-back"],
}
TITLE = {"buffer-stop": "Buffer stop", "railway-signal": "Railway signal", "station": "Passenger station"}


def find(base):
    """previews/<base>.png, or the .jpg it was shrunk to (`jpg` below) once the sheets were made."""
    for ext in (".png", ".jpg"):
        p = os.path.join(PREV, base + ext)
        if os.path.exists(p):
            return p
    return None


def shrink():
    """Every preview picture as a quality-86 JPEG (a tenth of the size), the PNG removed; the contact sheets stay PNG."""
    for f in sorted(glob.glob(os.path.join(PREV, "*.png"))):
        if f.endswith("-contact-sheet.png"):
            continue
        Image.open(f).convert("RGB").save(f[:-4] + ".jpg", quality=86)
        os.remove(f)
        print("SHRUNK", os.path.basename(f))


def font(n):
    for f in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()


def contact(i):
    sheet = Image.open(os.path.join(ROOT, "docs", "art", "sheets", i + ".png")).convert("RGB")
    sw = W
    sheet = sheet.resize((sw, int(sheet.height * sw / sheet.width)), Image.LANCZOS)
    names = [n for n in VIEWS[i] if find(f"{i}-{n}")]
    cols, lab = 3, 26
    tw = W // cols
    th = tw * 2 // 3
    rows = (len(names) + cols - 1) // cols
    head = 36
    img = Image.new("RGB", (W, head + sheet.height + 28 + rows * (th + lab)), (24, 24, 24))
    d = ImageDraw.Draw(img)
    d.text((10, 6), TITLE[i] + ": the approved look sheet, then the model (previews)", fill=(240, 240, 240), font=font(22))
    img.paste(sheet, (0, head))
    d.text((10, head + sheet.height + 4), "model, as the game will load it; a 1.75 m person stands beside it", fill=(200, 200, 200), font=font(17))
    y0 = head + sheet.height + 28
    for k, n in enumerate(names):
        im = Image.open(find(f"{i}-{n}")).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = (k % cols) * tw, y0 + (k // cols) * (th + lab)
        img.paste(im, (x, y + lab))
        d.text((x + 8, y + 4), n.replace("-", " "), fill=(235, 235, 235), font=font(16))
    out = os.path.join(PREV, i + "-contact-sheet.png")
    scale = 1.0
    while True:
        q = img if scale == 1.0 else img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
        q.convert("P", palette=Image.ADAPTIVE, colors=256).save(out, optimize=True)
        if os.path.getsize(out) <= LIMIT:
            break
        scale *= 0.9
    print("CONTACT", out, os.path.getsize(out), "bytes", img.size, "scale", round(scale, 2))


PRINT_PANELS = {
    "buffer-stop": {"files": ["buffer-stop"], "model": "front-corner", "views": ["front", "behind", "closeup", "underside"]},
    "railway-signal": {"files": ["railway-signal", "railway-signal-base"], "model": "front-corner", "views": ["post-front", "post-back", "post-closeup", "base", "base-closeup"]},
    "station": {"files": ["station"], "model": "front-corner", "views": ["front", "behind", "closeup", "underside"]},
}


def printsheet(i):
    cfg = PRINT_PANELS[i]
    pw, ph = 720, 540
    panels = [("game model (Blender, as loaded)", find(f"{i}-{cfg['model']}"))]
    labels = {"front": "STL from the front", "behind": "STL from behind", "closeup": "close-up: the thinnest part", "underside": "underneath: the name cut into the base",
              "post-front": "post, lying: the front (up)", "post-back": "post: the flat back, on the bed", "post-closeup": "close-up: finial and fishtail",
              "base": "base: plate, brick block, square hole", "base-closeup": "close-up: the hole for the 1.2 mm peg"}
    for v in cfg["views"]:
        panels.append((labels[v], find(f"{i}-stl-{v}")))
    cols = 3
    rows = (len(panels) + 1 + cols - 1) // cols
    img = Image.new("RGB", (cols * pw, rows * (ph + 30)), (28, 28, 28))
    d = ImageDraw.Draw(img)
    for k, (lab, f) in enumerate(panels):
        x, y = (k % cols) * pw, (k // cols) * (ph + 30)
        if f and os.path.exists(f):
            im = Image.open(f).convert("RGB")
            im.thumbnail((pw, ph), Image.LANCZOS)
            img.paste(im, (x + (pw - im.width) // 2, y + 30 + (ph - im.height) // 2))
        d.text((x + 8, y + 5), lab, fill=(235, 235, 235), font=font(18))
    k = len(panels)
    x, y = (k % cols) * pw, (k // cols) * (ph + 30)
    lines = []
    for fid in cfg["files"]:
        rp = os.path.join(HERE, "print", fid + ".report.json")
        if not os.path.exists(rp):
            continue
        r = json.load(open(rp))
        lines += [fid + ".stl  (%s)" % ("OK" if r["ok"] else "FAILED"),
                  "size %s mm, %.2f mm/m, %d triangles" % (" x ".join("%.1f" % s for s in r["sizeMm"]), r["scaleMmPerM"], r["triangles"]),
                  "watertight %s, pieces %d, worst overhang %s deg" % (r["watertight"], r["pieces"], r["worstLeanDeg"]),
                  "overhang share %.4f, over the plot %s mm, mid-air layers %s" % (r["overhangShare"], r["maxOverTopMm"], r.get("midAirLayers", 0)),
                  "thin residue share %s (parts under 0.6 mm)" % r.get("thinResidueShare", "n/a"), ""]
    d.rectangle((x, y, x + pw, y + ph + 30), fill=(40, 40, 40))
    d.text((x + 12, y + 8), "size and the checks (print_solid's check_solid)", fill=(255, 230, 150), font=font(19))
    for n, t in enumerate(lines):
        d.text((x + 12, y + 44 + n * 24), t, fill=(225, 225, 225), font=font(16))
    out = os.path.join(PREV, i + "-print-sheet.jpg")
    img.save(out, quality=84)
    print("PRINT_SHEET", out, os.path.getsize(out), "bytes", img.size)


if __name__ == "__main__":
    kind = sys.argv[1]
    if kind == "jpg":
        shrink()
    else:
        (contact if kind == "contact" else printsheet)(sys.argv[2])
