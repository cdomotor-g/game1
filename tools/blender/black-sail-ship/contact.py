"""The picture the designer gets, put together from previews/: the approved drawing over the built model.

    python tools/blender/black-sail-ship/contact.py        (after show.py still ... )
"""
import os
import sys

from PIL import Image, ImageDraw

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "vehicles-3"))
from contact import F, G, INK, PAPER, fit, tag  # noqa: E402

pic = lambda n: os.path.join(H, "previews", "black-sail-ship-%s.png" % n)
VIEWS = (("bow", "Bow"), ("stern", "Stern"), ("side", "Side"), ("white", "The white sail, folded"), ("oars", "The oars"), ("beside", "Beside the Concordia"))
S = Image.open(os.path.join(G, "docs/art/sheets/black-sail-ship.png")).convert("RGB")
S = S.resize((1600, round(S.height * 1600 / S.width)), Image.LANCZOS)
B = fit(pic("hero"), 1600, 1200)
im = Image.new("RGB", (1600, 96 + S.height + 1200 + 3 * 534), PAPER)
d = ImageDraw.Draw(im)
d.text((24, 10), "The ship with the black sail", font=F(38), fill=INK)
d.text((24, 60), "18 m long. Fifteen oars a side, one steering oar, and the white sail forgotten on the stern deck.", font=F(20), fill=INK)
im.paste(S, (0, 96))
tag(d, (0, 96), "The drawing you approved")
y = 96 + S.height
im.paste(B, (0, y))
tag(d, (0, y), "Built")
for i, (n, t) in enumerate(VIEWS):
    x, yy = (i % 2) * 802, y + 1202 + (i // 2) * 534
    im.paste(fit(pic(n), 798, 532), (x, yy))
    tag(d, (x, yy), t)
im.save(os.path.join(H, "previews", "black-sail-ship-contact-sheet.jpg"), quality=88)
