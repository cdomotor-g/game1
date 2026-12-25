"""The preview sheets of the ships and the barge, put together from previews/ pictures: the approved look sheet over the built model, and the prints.
    python tools/blender/ships/ship_shots.py [--first]        (after airships/preview.py --prefix <id> --water and railway/preview_stl.py)"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__))
P, A, G = os.path.join(H, "previews"), os.path.join(H, "..", "airships", "previews"), os.path.join(H, "..", "..", "..")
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


def built(k, title, line):
    S = Image.open(os.path.join(G, "docs/art/sheets", k + ".png")).convert("RGB")
    S = S.resize((1600, round(S.height * 1600 / S.width)), Image.LANCZOS)
    im = Image.new("RGB", (1600, 90 + S.height + 1200), PAPER)
    d = ImageDraw.Draw(im)
    d.text((24, 10), title, font=F(38), fill=INK)
    d.text((24, 56), line, font=F(20), fill=INK)
    im.paste(S, (0, 90))
    tag(d, (0, 90), "The drawing you approved")
    y = 90 + S.height
    for i, (n, t) in enumerate((("hero", "Built: in the game's light"), ("side", "Side"), ("stern", "Stern"), ("deck", "Close up"))):
        x, yy = (i % 2) * 800, y + (i // 2) * 600
        im.paste(fit(os.path.join(A, "%s-%s.png" % (k, n)), 798, 598), (x, yy))
        tag(d, (x, yy), t)
    im.save(os.path.join(P, k + "-contact-sheet.jpg"), quality=88)


def beside(k, title, line):
    """The second lot: the look sheet over three studio views and three from the running game (ships-proof.cjs, kept as <id>-game-*.jpg)."""
    S = Image.open(os.path.join(G, "docs/art/sheets", k + ".png")).convert("RGB")
    S = S.resize((1800, round(S.height * 1800 / S.width)), Image.LANCZOS)
    im = Image.new("RGB", (1800, 90 + S.height + 540 + 400), PAPER)
    d = ImageDraw.Draw(im)
    d.text((24, 10), title, font=F(38), fill=INK)
    d.text((24, 56), line, font=F(20), fill=INK)
    im.paste(S, (0, 90))
    tag(d, (0, 90), "The drawing")
    y = 90 + S.height
    for i, (n, t) in enumerate((("hero", "Built"), ("stern", "Stern"), ("deck", "Close up"))):
        im.paste(fit(os.path.join(A, "%s-%s.png" % (k, n)), 598, 538), (i * 600, y))
        tag(d, (i * 600, y), t, 22)
    for i, (n, t) in enumerate((("moored-side", "In the game: moored"), ("ship-out", "Sailing, laden"), ("dusk", "At dusk"))):
        im.paste(fit(os.path.join(P, "%s-game-%s.jpg" % (k, n)), 598, 398), (i * 600, y + 540))
        tag(d, (i * 600, y + 540), t, 22)
    im.save(os.path.join(P, k + "-contact-sheet.jpg"), quality=86)


def today():
    im = Image.new("RGB", (1600, 1600), PAPER)
    d = ImageDraw.Draw(im)
    for i, (n, a, b) in enumerate((("ship", "New: Gullwing", "In the game today: ship"), ("barge", "New: river barge", "In the game today: barge"))):
        im.paste(fit(os.path.join(A, "cmp-%s-pair.png" % n), 1600, 798), (0, i * 800))
        tag(d, (20, i * 800 + 690), a, 32)
        tag(d, (1010, i * 800 + 690), b, 32)
    im.save(os.path.join(P, "ships-beside-today.jpg"), quality=88)


def prints(ids=(("gullwing", "Gullwing"), ("river-barge", "River barge")), out="ships-prints"):
    """Two by two for each print, every picture showing the whole of it."""
    im = Image.new("RGB", (1600, len(ids) * 1090), PAPER)
    d = ImageDraw.Draw(im)
    for i, (k, t) in enumerate(ids):
        r = json.load(open(os.path.join(H, "print", k + ".report.json")))
        y = i * 1090
        d.text((24, y + 18), "%s: %d mm long, %d mm wide, %d mm tall, one piece, no supports" % (t, round(r["sizeMm"][1]), round(r["sizeMm"][0]), round(r["sizeMm"][2])), font=F(28), fill=INK)
        for j, (n, name) in enumerate((("front", "Front"), ("behind", "Behind"), ("side", "Side"), ("under", "Underneath, flat on the plate"))):
            x, yy = (j % 2) * 800, y + 66 + (j // 2) * 512
            im.paste(fit(os.path.join(P, "%s-stl-%s.png" % (k, n)), 798, 510), (x, yy))
            tag(d, (x, yy), name, 22)
    im.save(os.path.join(P, out + ".jpg"), quality=88)


LOT2 = (("saltreach-pride", "Saltreach Pride", "21 m long with the bowsprit, three masts. Sails rolled when moored, set when sailing. 12,700 triangles close up."),
        ("ember-coast-trader", "Ember Coast Trader", "13 m long, one big slanting sail, washing and a goat. 8,600 triangles close up."),
        ("red-lantern", "The Red Lantern", "20 m long, five red battened sails and a funnel. Her lantern lights after dark. 12,800 triangles close up."),
        ("carrion-queen", "The Carrion Queen", "22 m long with the bowsprit, three masts of torn black sails, a bow gun and a funnel. 13,800 triangles close up."))
if "--first" in sys.argv:
    built("gullwing", "Gullwing", "16 m long with the bowsprit, two masts, five sails. 8,300 triangles close up, 460 far away.")
    built("river-barge", "River barge", "11 m long, with a full or half load. 7,900 triangles close up, 370 far away.")
    today()
    prints()
else:
    for x in LOT2:
        beside(*x)
    prints([x[:2] for x in LOT2], "ships-prints-2")
