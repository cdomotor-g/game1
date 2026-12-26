"""The pictures the designer gets, put together from previews/: for each vehicle the approved drawing over the built model, and all four prints on one page.

    python tools/blender/vehicles-3/contact.py [sheets] [prints]        (after show.py <id> still ... and railway/preview_stl.py)
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

H = os.path.dirname(os.path.abspath(__file__))
P, G = os.path.join(H, "previews"), os.path.join(H, "..", "..", "..")
F = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", n)
INK, PAPER = (52, 44, 36), (246, 241, 230)


def fit(path, w, h):
    im = Image.open(path).convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def tag(d, xy, t, n=26):
    b = d.textbbox((xy[0] + 14, xy[1] + 12), t, font=F(n))
    d.rectangle((b[0] - 10, b[1] - 8, b[2] + 10, b[3] + 8), fill=PAPER)
    d.text((xy[0] + 14, xy[1] + 12), t, font=F(n), fill=INK)


def built(k, title, line, views):
    S = Image.open(os.path.join(G, "docs/art/sheets", k + ".png")).convert("RGB")
    S = S.resize((1600, round(S.height * 1600 / S.width)), Image.LANCZOS)
    B = Image.open(os.path.join(P, "%s-hero.png" % k)).convert("RGB")
    B = B.resize((1600, round(B.height * 1600 / B.width)), Image.LANCZOS)
    im = Image.new("RGB", (1600, 96 + S.height + B.height + 1070), PAPER)
    d = ImageDraw.Draw(im)
    d.text((24, 10), title, font=F(38), fill=INK)
    d.text((24, 60), line, font=F(20), fill=INK)
    im.paste(S, (0, 96))
    tag(d, (0, 96), "The drawing you approved")
    y = 96 + S.height
    im.paste(B, (0, y))
    tag(d, (0, y), "Built")
    for i, (n, t) in enumerate(views):
        x, yy = (i % 2) * 802, y + B.height + 2 + (i // 2) * 534
        pic = os.path.join(P, "%s-%s.png" % (k, n))
        wide = Image.open(pic).convert("RGB")
        if wide.width > 1.8 * wide.height:                  # the whole team, uncut
            wide = wide.resize((798, round(wide.height * 798 / wide.width)), Image.LANCZOS)
            im.paste(wide, (x, yy + 532 - wide.height))
        else:
            im.paste(fit(pic, 798, 532), (x, yy))
        tag(d, (x, yy), t)
    im.save(os.path.join(P, k + "-contact-sheet.jpg"), quality=88)


NAMES = {"hob-and-nob": "Hob and Nob, the pump cart", "reed-duchess": "The Reed Duchess", "nine-and-the-drum": "Nine and the Drum", "concordia": "The Concordia"}


def prints():
    im = Image.new("RGB", (1600, 4 * 640), PAPER)
    d = ImageDraw.Draw(im)
    for i, (k, t) in enumerate(NAMES.items()):
        r = json.load(open(os.path.join(H, "print", k + ".report.json")))
        y = i * 640
        d.text((24, y + 14), "%s: %d mm long, %d mm wide, %d mm tall, one piece, no supports" % (t, round(r["sizeMm"][1]), round(r["sizeMm"][0]), round(r["sizeMm"][2])), font=F(26), fill=INK)
        for j, n in enumerate(("front", "behind")):
            im.paste(fit(os.path.join(P, "%s-stl-%s.png" % (k, n)), 798, 578), (j * 802, y + 58))
    im.save(os.path.join(P, "vehicles-3-prints.jpg"), quality=88)


if __name__ == "__main__":
    what = sys.argv[1:] or ["sheets", "prints"]
    if "sheets" in what:
        built("hob-and-nob", "Hob and Nob, the pump cart", "2.4 m long. Two people pump, the wheels turn twice a stroke.", (("side", "Side"), ("works", "The works under the deck"), ("front", "Front"), ("deck", "Close up")))
        built("reed-duchess", "The Reed Duchess, the paddle steamer", "14 m long. Fourteen boards on each wheel, and either wheel can turn by itself.", (("side", "Side"), ("wheel", "The wheel at work"), ("stern", "Stern"), ("bow", "Bow and cargo")))
        built("nine-and-the-drum", "Nine and the Drum, the dog sled", "3.2 m sled, 14 m with the team. Nine dogs pull and a spare runs loose beside them.", (("side", "Side"), ("sled", "The sled and driver"), ("team", "The team"), ("stern", "From behind")))
        built("concordia", "The Concordia, the great galley", "20 m long. 84 oars in three banks a side, and either side can back water.", (("side", "Side"), ("oars", "The oars"), ("fan", "The stern"), ("ram", "The bow")))
    if "prints" in what:
        prints()
