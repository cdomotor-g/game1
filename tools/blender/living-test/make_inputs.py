"""Cut the front view out of the approved sheets (troll, Corin Vale) onto a plain grey background for the image-to-3D methods.
Run with the TripoSR venv python (rembg):  C:/Users/camer/tripo-env/Scripts/python.exe tools/blender/living-test/make_inputs.py"""
import os
from PIL import Image
from rembg import remove, new_session
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
jobs = {"troll": ("docs/art/sheets/monster-barrow-troll.png", (15, 20, 525, 750)),
        "villager": ("docs/art/sheets/character-corin-vale.png", (80, 30, 470, 745))}
sess = new_session("isnet-general-use") if False else new_session("u2net")
for name, (rel, box) in jobs.items():
    im = Image.open(os.path.join(REPO, rel)).convert("RGB").crop(box)
    im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
    cut = remove(im, session=sess, alpha_matting=False)
    bbox = cut.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    cut = cut.crop(bbox)
    S = 1024; k = min(S * 0.86 / cut.width, S * 0.9 / cut.height)
    cut = cut.resize((int(cut.width * k), int(cut.height * k)), Image.LANCZOS)
    for tag, bg in (("rgba", None), ("grey", (128, 128, 128))):
        canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0) if bg is None else bg + (255,))
        canvas.alpha_composite(cut, ((S - cut.width) // 2, S - cut.height - int(S * 0.04)))
        canvas.save(os.path.join(HERE, "inputs", f"{name}-front-{tag}.png") if bg is None else os.path.join(HERE, "inputs", f"{name}-front-{tag}.png"))
    print(name, cut.size)
