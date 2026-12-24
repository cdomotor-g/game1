"""One contact sheet per subject: the approved sheet's front / right side / back / face on the top row, one row per method under it, same angles.
    python tools/blender/living-test/contact_sheet.py troll|villager OUT.png [--note "text" ...]
Rows read tools/blender/monsters/previews/living-test/<subject>-m1|m3|m4-<view>.png; method 2 (Colab) shows 'not run yet' until its files are in
tools/blender/living-test/colab-out/ and have been rendered to <subject>-m2-<view>.png."""
import os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "blender", "monsters"))
from troll_compare import trim
PREV = os.path.join(REPO, "tools", "blender", "monsters", "previews", "living-test")
CFG = {"troll": (os.path.join(REPO, "docs", "art", "sheets", "monster-barrow-troll.png"),
                 {"front": (20, 25, 520, 745), "right-side": (530, 25, 850, 745), "back": (860, 25, 1345, 745), "face": (150, 25, 400, 235)}, "Barrow Troll"),
       "villager": (os.path.join(REPO, "docs", "art", "sheets", "character-corin-vale.png"),
                    {"front": (80, 30, 470, 745), "right-side": (540, 35, 800, 745), "back": (900, 35, 1290, 745), "face": (225, 40, 355, 175)}, "Corin Vale (villager)")}
ROWS = [("1 MPFB base body", "m1"), ("2 Colab Hunyuan3D-2", "m2"), ("3 TripoSR (CPU)", "m3"), ("4 Blender sculpt", "m4")]
subject, out = sys.argv[1], sys.argv[2]; args = sys.argv[3:]; notes = []
while "--note" in args: i = args.index("--note"); notes.append(args[i + 1]); del args[i:i + 2]
sheet_p, panels, title = CFG[subject]; sheet = Image.open(sheet_p).convert("RGB")
tw, th, lab = 330, 440, 26; views = ["front", "right-side", "back", "face"]
try: font = ImageFont.truetype("arial.ttf", 16); big = ImageFont.truetype("arial.ttf", 20)
except OSError: font = big = ImageFont.load_default()
note_h = 24 * sum(len(n) // 105 + 1 for n in notes) + 16 if notes else 0
img = Image.new("RGB", (tw * 4, 34 + (th + lab) * (1 + len(ROWS)) + note_h), (24, 24, 24)); dr = ImageDraw.Draw(img)
dr.text((8, 6), f"{title}: four free ways to model it, next to the approved sheet (same angles)", fill=(255, 255, 255), font=big)
def tile_from(im, v):
    im = im.convert("RGB")
    if v == "face": im = im.resize((tw, th)) if im.size != (tw, th) else im; return im
    return trim(im, size=(tw, th))
y = 34
dr.rectangle((0, y, tw * 4, y + lab), fill=(24, 24, 24))
for c, v in enumerate(views):
    dr.text((c * tw + 8, y + 4), f"the approved sheet - {v.replace('-', ' ')}", fill=(235, 235, 235), font=font)
    im = sheet.crop(panels[v]); t = Image.new("RGB", (tw, th), (226, 214, 190)); im.thumbnail((tw, th)); t.paste(im, ((tw - im.width) // 2, (th - im.height) // 2)); img.paste(t, (c * tw, y + lab))
y += th + lab
for label, key in ROWS:
    for c, v in enumerate(views):
        dr.text((c * tw + 8, y + 4), f"{label} - {v.replace('-', ' ')}", fill=(235, 235, 235), font=font)
        p = os.path.join(PREV, f"{subject}-{key}-{v}.png")
        if os.path.exists(p): img.paste(tile_from(Image.open(p), v), (c * tw, y + lab))
        else:
            ph = Image.new("RGB", (tw, th), (52, 52, 52)); d2 = ImageDraw.Draw(ph)
            if c == 0: d2.multiline_text((16, th // 2 - 40), "Not run yet.\nNotebook and input pictures are ready:\ntools/blender/living-test/\ncolab_image_to_3d.ipynb", fill=(230, 200, 120), font=font)
            img.paste(ph, (c * tw, y + lab))
    y += th + lab
for n in notes:
    words, line = n.split(), ""
    for w in words:
        if len(line) + len(w) > 105: dr.text((8, y + 6), line, fill=(215, 215, 215), font=font); y += 24; line = ""
        line += w + " "
    dr.text((8, y + 6), line, fill=(215, 215, 215), font=font); y += 24
img.save(out); print(out, img.size, os.path.getsize(out) // 1024, "KB")
