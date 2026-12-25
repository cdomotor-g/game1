"""Contact sheets, print sheets and train sheets of the five carriages and wagons (Pillow; run with the system Python).

    python tools/blender/railway/compose_cars.py contact goods-truck|goods-van|mail-van|guards-van|carriage
    python tools/blender/railway/compose_cars.py print   goods-truck|...
    python tools/blender/railway/compose_cars.py all

contact: previews/<id>-contact-sheet.png: the approved look sheet across the top, then front, both sides, back, two corners, the 1.75 m person beside it
         (the truck: also empty and with each of its four loads; the guard's van and the carriage: also with windows and lamps lit), labelled, under 1.5 MB.
print:   previews/<id>-print-sheet.jpg: the game model, the STL from the front, behind and below, a close-up of the thinnest part, and the size in millimetres
         with the check's numbers (read from print/<id>.report.json). The truck's sheet adds its four loads dropped in.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PREV = os.path.join(HERE, "previews")
LIMIT = 1_500_000
W = 1920
KINDS = ["goods-truck", "goods-van", "mail-van", "guards-van", "carriage"]
TITLE = {"goods-truck": "Goods truck", "goods-van": "Goods van", "mail-van": "Mail van", "guards-van": "Guard's van", "carriage": "Passenger carriage"}
BASE = ["front", "right-side", "left-side", "back", "front-corner", "back-corner", "with-person"]
EXTRA = {
    "goods-truck": ["empty", "load-stone", "load-logs", "load-coal", "load-crates"],
    "guards-van": ["lit-right-side", "lit-back-corner"],
    "carriage": ["lit-right-side", "lit-back-corner"],
}
LABEL = {"right-side": "right side (the platform side)", "left-side": "left side", "lit-right-side": "lit at dusk: right side", "lit-back-corner": "lit at dusk: back corner",
         "empty": "empty: the board floor", "load-stone": "load: stone and ore", "load-logs": "load: logs, roped", "load-coal": "load: coal", "load-crates": "load: crates, barrels, sacks",
         "with-person": "with a 1.75 m person"}


def font(n):
    for f in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()


def find(base):
    for ext in (".jpg", ".png"):
        p = os.path.join(PREV, base + ext)
        if os.path.exists(p):
            return p
    return None


def contact(i):
    sheet = Image.open(os.path.join(ROOT, "docs", "art", "sheets", i + ".png")).convert("RGB")
    sheet = sheet.resize((W, int(sheet.height * W / sheet.width)), Image.LANCZOS)
    names = [n for n in BASE + EXTRA.get(i, []) if find(f"{i}-{n}")]
    cols, lab = 3, 26
    tw = W // cols
    th = tw * 2 // 3
    rows = (len(names) + cols - 1) // cols
    head = 36
    img = Image.new("RGB", (W, head + sheet.height + 28 + rows * (th + lab)), (24, 24, 24))
    d = ImageDraw.Draw(img)
    d.text((10, 6), TITLE[i] + ": the approved look sheet, then the model (previews)", fill=(240, 240, 240), font=font(22))
    img.paste(sheet, (0, head))
    d.text((10, head + sheet.height + 4), "model, as the game will load it; the front is the end towards the engine; a 1.75 m person stands beside it", fill=(200, 200, 200), font=font(17))
    y0 = head + sheet.height + 28
    for k, n in enumerate(names):
        im = Image.open(find(f"{i}-{n}")).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = (k % cols) * tw, y0 + (k // cols) * (th + lab)
        img.paste(im, (x, y + lab))
        d.text((x + 8, y + 4), LABEL.get(n, n.replace("-", " ")), fill=(235, 235, 235), font=font(16))
    out = os.path.join(PREV, i + "-contact-sheet.png")
    scale = 1.0
    while True:
        q = img if scale == 1.0 else img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
        q.convert("P", palette=Image.ADAPTIVE, colors=256).save(out, optimize=True)
        if os.path.getsize(out) <= LIMIT:
            break
        scale *= 0.9
    print("CONTACT", out, os.path.getsize(out), "bytes", img.size, "scale", round(scale, 2))


def loads_montage():
    """goods-truck-stl-loads.jpg: the truck with each of its four loads seated, two by two."""
    names = ["stone", "logs", "coal", "crates"]
    ims = [Image.open(find(f"goods-truck-with-{n}-stl-loaded")).convert("RGB") for n in names]
    w, h = ims[0].size
    img = Image.new("RGB", (w * 2, h * 2))
    d = ImageDraw.Draw(img)
    for k, (n, im) in enumerate(zip(names, ims)):
        img.paste(im, ((k % 2) * w, (k // 2) * h))
        d.text(((k % 2) * w + 10, (k // 2) * h + 8), "load: " + n, fill=(30, 30, 30), font=font(26))
    img.save(os.path.join(PREV, "goods-truck-stl-loads.jpg"), quality=86)


def printsheet(i):
    if i == "goods-truck":
        loads_montage()
    pw, ph = 720, 540
    panels = [("game model (Blender, as loaded)", find(f"{i}-front-corner"))]
    labels = {"front": "STL from the front", "behind": "STL from behind", "closeup": "close-up: the thinnest parts", "underside": "underneath: the name cut into the base"}
    for v in ("front", "behind", "underside", "closeup"):
        panels.append((labels[v], find(f"{i}-stl-{v}")))
    if i == "goods-truck":
        panels.append(("the four loads, dropped into the truck", find("goods-truck-stl-loads")))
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
    files = [i] + (["goods-truck-load-stone", "goods-truck-load-logs", "goods-truck-load-coal", "goods-truck-load-crates"] if i == "goods-truck" else [])
    lines = []
    for fid in files:
        rp = os.path.join(HERE, "print", fid + ".report.json")
        if not os.path.exists(rp):
            continue
        r = json.load(open(rp))
        lines += [fid + ".stl  (%s)" % ("OK" if r["ok"] else "FAILED"),
                  "size %s mm, %.3f mm/m, %d triangles" % (" x ".join("%.1f" % s for s in r["sizeMm"]), r["scaleMmPerM"], r["triangles"]),
                  "watertight %s, pieces %d, worst overhang %s deg, share %.4f" % (r["watertight"], r["pieces"], r["worstLeanDeg"], r["overhangShare"]),
                  "off the base %s mm, thin residue %s" % (r["maxOverTopMm"], r.get("thinResidueShare", "n/a"))]
        if fid == i:
            lines.append(r.get("label", ""))
        lines.append("")
    d.rectangle((x, y, x + pw, y + ph + 30), fill=(40, 40, 40))
    d.text((x + 12, y + 8), "size and the checks (print_solid's check_solid)", fill=(255, 230, 150), font=font(19))
    for n, t in enumerate(lines):
        d.text((x + 12, y + 44 + n * 22), t[:92], fill=(225, 225, 225), font=font(15))
    out = os.path.join(PREV, i + "-print-sheet.jpg")
    img.save(out, quality=84)
    print("PRINT_SHEET", out, os.path.getsize(out), "bytes", img.size)


if __name__ == "__main__":
    what = sys.argv[1]
    ids = KINDS if sys.argv[2:] == [] or sys.argv[2] == "all" else sys.argv[2:]
    for i in ids:
        (contact if what == "contact" else printsheet)(i)
