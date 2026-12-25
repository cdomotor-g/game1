"""Contact sheet for a Colab-made model beside its approved look sheet.

Round 3 adds a FACES section under the title: two rows of large tiles (440 px), the sheet's face beside the model's face from the front, the left
three-quarter, the side, the right three-quarter and the back (<prefix>-face-{front,3q,side,3q-r,back}.png, from preview_colab.py --detail).

    python tools/blender/living-test/colab_contact_sheet.py troll|villager PREVIEW_PREFIX OUT.png --title "..." [--note "text" ...]

PREVIEW_PREFIX is what preview_colab.py wrote: <prefix>-{front,front-3q,right-side,back,back-3q,face}.png, <prefix>-clip-N-<clip>-<frame>.png, and any
<prefix>-<detail>.png named by --detail NAME (shown beside the sheet's own crop given by the subject's DETAIL box).
Rows: the sheet; the model at rest, same four angles; two three-quarter views and the close-up of the detail the spec cares about, beside the sheet's;
a strip of clip frames (walk, attack, hit, death).
"""
import glob, os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "blender", "monsters"))
from troll_compare import trim
CFG = {"troll": (os.path.join(REPO, "docs", "art", "sheets", "monster-barrow-troll.png"),
                 {"front": (20, 25, 520, 745), "right-side": (530, 25, 850, 745), "back": (860, 25, 1345, 745), "face": (150, 25, 400, 235)},
                 (120, 210, 430, 520), "roots"),
       "villager": (os.path.join(REPO, "docs", "art", "sheets", "character-corin-vale.png"),
                    {"front": (80, 30, 470, 745), "right-side": (540, 35, 800, 745), "back": (900, 35, 1290, 745), "face": (225, 40, 355, 175)},
                    (150, 230, 400, 520), "gear")}
EARS_BOX = {"troll": (190, 60, 360, 150), "villager": (225, 40, 355, 175)}
BACKHEAD_BOX = {"troll": (1010, 30, 1210, 190), "villager": (900, 35, 1290, 300)}
subject, prefix, out = sys.argv[1], sys.argv[2], sys.argv[3]; args = sys.argv[4:]
def opt(n, d=None): return args[args.index(n) + 1] if n in args else d
title = opt("--title", subject); notes = [args[i + 1] for i, a in enumerate(args) if a == "--note"]
sheet_p, panels, detail_box, detail = CFG[subject]; sheet = Image.open(sheet_p).convert("RGB")
tw, th, lab = 330, 440, 26
try: font = ImageFont.truetype("arial.ttf", 16); big = ImageFont.truetype("arial.ttf", 20)
except OSError: font = big = ImageFont.load_default()
def sheet_tile(box):
    im = sheet.crop(box); t = Image.new("RGB", (tw, th), (226, 214, 190)); im.thumbnail((tw, th)); t.paste(im, ((tw - im.width) // 2, (th - im.height) // 2)); return t
def model_tile(name, fit=True):
    p = f"{prefix}-{name}.png"
    if not os.path.exists(p): return Image.new("RGB", (tw, th), (52, 52, 52))
    im = Image.open(p).convert("RGB")
    return trim(im, size=(tw, th)) if fit else im.resize((tw, th))
clips = sorted(glob.glob(f"{prefix}-clip-*.png"), key=lambda f: int(os.path.basename(f).split("-clip-")[1].split("-")[0]))
ctw = tw * 4 // max(len(clips), 4) if clips else tw; cth = int(ctw * 440 / 330)
note_lines = []
for n in notes:
    line = ""
    for w in n.split():
        if len(line) + len(w) > 105: note_lines.append(line); line = ""
        line += w + " "
    note_lines.append(line)
FT = 440
faces = os.path.exists(f"{prefix}-face-front.png")
ears = os.path.exists(f"{prefix}-face-ear-r.png")          # round 4: a third and fourth row of large tiles, the ears and the back of the head
ear5 = os.path.exists(f"{prefix}-face-ear-3q.png")
H = 34 + (FT + lab) * (2 + 2 * ears + ear5 + (subject == "villager" and os.path.exists(f"{prefix}-face-side.png"))) * faces + (th + lab) * 3 + (cth + lab if clips else 0) + 24 * len(note_lines) + 14
img = Image.new("RGB", (tw * 4, H), (24, 24, 24)); dr = ImageDraw.Draw(img)
dr.text((8, 6), title, fill=(255, 255, 255), font=big)
y = 34
def face_tile(name):
    p = f"{prefix}-face-{name}.png"
    if not os.path.exists(p): return Image.new("RGB", (FT, FT), (52, 52, 52))
    return Image.open(p).convert("RGB").resize((FT, FT))
def face_sheet_tile():
    im = sheet.crop(panels["face"]); t = Image.new("RGB", (FT, FT), (226, 214, 190)); im = im.resize((FT, int(im.height * FT / im.width)))
    t.paste(im, (0, (FT - im.height) // 2)); return t
def row3(labels, tiles):
    global y
    for c, (l, t) in enumerate(zip(labels, tiles)):
        dr.text((c * FT + 8, y + 4), l, fill=(235, 235, 235), font=font); img.paste(t, (c * FT, y + lab))
    y += FT + lab
def sheet_box(box):
    im = sheet.crop(box); t = Image.new("RGB", (FT, FT), (226, 214, 190)); k = min(FT / im.width, FT / im.height); im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS); t.paste(im, ((FT - im.width) // 2, (FT - im.height) // 2)); return t
if faces:
    row3(["the approved sheet - face", "model face - front", "model face - three-quarter (left)"], [face_sheet_tile(), face_tile("front"), face_tile("3q")])
    if subject == "villager" and os.path.exists(f"{prefix}-face-side.png"):   # round 4: each close-up beside the sheet's matching view
        row3(["the approved sheet - side", "model face - side", "model face - three-quarter (right)"], [sheet_box((600, 35, 800, 235)), face_tile("side"), face_tile("3q-r")])
        row3(["the approved sheet - back of the head", "model - back of the head", "model - back of the head, three-quarter"],
             [sheet_box((980, 30, 1180, 230)), face_tile("back"), face_tile("back-3q") if os.path.exists(f"{prefix}-face-back-3q.png") else face_tile("back")])
    else:
        row3(["model face - side", "model face - three-quarter (right)", "model - back of the head"], [face_tile("side"), face_tile("3q-r"), face_tile("back")])
if faces and ears:
    row3(["the approved sheet - ears (front)", "model - ears from the front", "model - right ear, side"], [sheet_box(EARS_BOX[subject]), face_tile("ear-front") if os.path.exists(f"{prefix}-face-ear-front.png") else face_tile("ear-l"), face_tile("ear-r")])
    if os.path.exists(f"{prefix}-face-ear-3q.png"):       # round 5: the ear from the three-quarter, from behind, and the left one
        row3(["model - right ear, three-quarter", "model - right ear, from behind", "model - left ear, side"], [face_tile("ear-3q"), face_tile("ear-back"), face_tile("ear-l")])
    row3(["the approved sheet - back of the head", "model - back of the head, three-quarter", "model - crown and back, from behind"], [sheet_box(BACKHEAD_BOX[subject]), face_tile("back-3q"), face_tile("back")])
def row(labels, tiles):
    global y
    for c, (l, t) in enumerate(zip(labels, tiles)):
        dr.text((c * tw + 8, y + 4), l, fill=(235, 235, 235), font=font); img.paste(t, (c * tw, y + lab))
    y += th + lab
row(["the approved sheet - front", "the approved sheet - right side", "the approved sheet - back", "the approved sheet - face"], [sheet_tile(panels[k]) for k in ("front", "right-side", "back", "face")])
row(["model (rest) - front", "model - right side", "model - back", "model - face"], [model_tile("front"), model_tile("right-side"), model_tile("back"), model_tile("face", False)])
row(["model - front three-quarter", "model - back three-quarter", f"model - {detail} close-up", f"the sheet - {detail}"],
    [model_tile("front-3q"), model_tile("back-3q"), model_tile(detail, False), sheet_tile(detail_box)])
if clips:
    for i, f in enumerate(clips):
        nm = os.path.basename(f)[:-4].split("-clip-")[1].split("-", 1)[1]
        t = trim(Image.open(f).convert("RGB"), size=(ctw, cth)); img.paste(t, (i * ctw, y + lab)); dr.text((i * ctw + 6, y + 4), nm.replace("_Loop", "").replace("-", " f"), fill=(235, 235, 235), font=font)
    y += cth + lab
for l in note_lines: dr.text((8, y + 6), l, fill=(215, 215, 215), font=font); y += 24
img.save(out); print(out, img.size, os.path.getsize(out) // 1024, "KB")
