"""Corin Vale sheet panels (front, right side, back) over the renders of a build: python villager_compare.py OUT.png LABEL=PREFIX [...] [--dir DIR]"""
import os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SHEET = os.path.join(REPO, "docs", "art", "sheets", "character-corin-vale.png")
PANELS = {"front": (80, 30, 470, 745), "right-side": (540, 35, 800, 745), "back": (900, 35, 1290, 745)}
sys.path.insert(0, os.path.join(REPO, "tools", "blender", "monsters"))
from troll_compare import trim
args = sys.argv[1:]; d = "."
if "--dir" in args: i = args.index("--dir"); d = args[i + 1]; del args[i:i + 2]
out, builds = args[0], [a.rsplit("=", 1) for a in args[1:]]
sheet = Image.open(SHEET).convert("RGB"); tw, th, lab = 330, 440, 26
views = ["front", "right-side", "back", "face"]; rows = [("the approved sheet", None)] + builds
img = Image.new("RGB", (tw * 4, (th + lab) * len(rows)), (24, 24, 24)); dr = ImageDraw.Draw(img)
try: font = ImageFont.truetype("arial.ttf", 16)
except OSError: font = ImageFont.load_default()
for r, (label, prefix) in enumerate(rows):
    y0 = r * (th + lab)
    for c, v in enumerate(views):
        dr.text((c * tw + 8, y0 + 4), f"{label} - {v.replace('-', ' ')}", fill=(235, 235, 235), font=font)
        if prefix is None:
            if v == "face": im = sheet.crop((235, 40, 345, 170)); im.thumbnail((tw, th)); tile = Image.new("RGB", (tw, th), (226, 214, 190)); tile.paste(im, ((tw - im.width) // 2, (th - im.height) // 2))
            else: im = sheet.crop(PANELS[v]); tile = trim(im.convert("RGB"), size=(tw, th)) if False else (lambda i: (i.thumbnail((tw, th)), i)[1])(im)
        else:
            p = os.path.join(d, f"{prefix}-{v}.png"); tile = trim(Image.open(p), size=(tw, th)) if v != "face" else Image.open(p).resize((tw, th))
        if tile.size != (tw, th):
            t2 = Image.new("RGB", (tw, th), (226, 214, 190)); t2.paste(tile, ((tw - tile.width) // 2, (th - tile.height) // 2)); tile = t2
        img.paste(tile, (c * tw, y0 + lab))
img.save(out); print(out, img.size)
