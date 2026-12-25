"""Every preview of the four models, and the contact sheets made from them.

    python tools/blender/airships/shots.py render [NAME ...]        # NAME: a sheet's prefix (pp, sw, mm, hg, fit); needs bpy
    python tools/blender/airships/shots.py sheet                    # previews/<id>-contact-sheet.jpg and previews/airfield-fit.jpg; needs Pillow

Each contact sheet: the approved look sheet across the top, then the model from the front, both sides, the back, a corner, its close-ups and its moving pieces moved.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PREV = os.path.join(HERE, "previews")
OARS = [a for k in range(1, 5) for a in ("--pose", "oar-l%d:z:75" % k, "--pose", "oar-r%d:z:-75" % k)]
LAMPS = ["--lamp", "0,-8,5,1400", "--lamp", "0,4,7,1400"]
S = "960,640"
# prefix: [(extra arguments, [(shot, view, label)])]
JOBS = {
    "pp": [
        (["--put", "pilgrims-patience", "--person", "3.4,-3.0,0,20"], [
            ("front", "0,0,4.0:23:0:4:45", "front, with a 1.75 m person"), ("right", "0,0,4.1:26:-90:3:45", "right side"), ("left", "0,0,4.1:26:90:3:45", "left side, the door"),
            ("corner", "0,0,4.1:24:40:14:45", "front corner")]),
        (["--put", "pilgrims-patience"], [
            ("back", "0,0,3.9:24:180:5:45", "back"), ("under", "0,4.2,2.6:12:128:4:45", "gondola and propeller"),
            ("bow", "0,-4,1.8:7:55:8:40", "gondola from the bow"), ("helm", "0,-4.8,1.75:2.5:172:16:21", "the helm, as its player sees it")]),
        (["--put", "pilgrims-patience", "--pose", "outrigger:z:35", "--pose", "propeller:y:25", "--hide", "sandbag-1", "--hide", "sandbag-2", "--hide", "rope-ladder"], [
            ("moved", "0,3.6,2.2:13.5:120:12:42", "moving parts: propeller swung, bags dropped")])],
    "sw": [
        (["--put", "sweep-of-vossgard", "--person", "4.4,-6.6,0,20"], [
            ("front", "0,0,3.8:23:0:4:45", "front, with a 1.75 m person"), ("right", "0,0,3.9:23:-90:3:45", "right side"), ("left", "0,0,3.9:23:90:3:45", "left side, the sail"),
            ("corner", "0,0,3.8:23:40:16:45", "front corner")]),
        (["--put", "sweep-of-vossgard"], [
            ("back", "0,0,3.8:22:180:8:45", "back"), ("under", "0,2.4,1.9:13:142:8:45", "hull, rudder and skids"),
            ("hinge", ".8,-4.9,2.7:6.4:70:8:40", "bow and the sail's hinge"), ("helm", "0,3.2,2.3:3.4:172:26:22", "the helm, as its player sees it")]),
        (["--put", "sweep-of-vossgard", "--pose", "rudder:z:-30", "--pose", "tiller:z:-30", "--hide", "rope-ladder", *OARS], [
            ("moved", "0,1,2.8:15:140:14:42", "moving parts: oars stowed, rudder over")])],
    "mm": [
        (["--put", "mooring-mast", "--person", "3.1,-1.9,0,20"], [
            ("front", "0,0,4.8:23:0:3:45", "front, with a 1.75 m person"), ("right", "0,0,4.8:23:-90:3:45", "right side"), ("left", "0,0,4.8:23:90:3:45", "left side"),
            ("corner", "0,0,4.7:23:35:10:45", "front corner")]),
        (["--put", "mooring-mast"], [
            ("back", "0,0,4.8:23:180:5:45", "back"), ("head", "0,-.4,7.2:8:55:8:40", "head: cup, lantern, vane and sock"),
            ("mid", "0,0,4.6:9:135:12:40", "lookout platform"), ("legs", "0,-.6,1.3:7.5:35:12:40", "feet and winch")]),
        (["--put", "mooring-mast", "--pose", "swivel:z:120", "--pose", "vane:z:70", "--pose", "sock:z:70", "--hide", "haul-rope"], [
            ("moved", "0,0,5.6:16:35:8:42", "moving parts: arm, vane and sock turned")])],
    "hg": [
        (["--put", "airship-hangar", "--person", "1.2,-14,0,30"], [
            ("front", "0,0,5.2:41:0:4:45", "front, with a 1.75 m person"), ("right", "0,-1.5,5:44:-90:5:45", "right side, the small door"), ("left", "0,-1.5,5:44:90:5:45", "left side"),
            ("corner", "0,-1.5,4.8:44:42:14:45", "front corner")]),
        (["--put", "airship-hangar"], [
            ("back", "0,0,5.4:40:180:5:45", "back"), ("bcorner", "0,0,5:39:218:14:45", "back corner"), ("door", "-3.3,-13,3.4:13:-40:8:45", "great door with its everyday door")]),
        (["--put", "airship-hangar", *LAMPS], [("inside", "0,3,3.4:14:6:2:26", "inside, lamps added for the picture")]),
        (["--put", "airship-hangar", "--pose", "door-l:z:-90", "--pose", "door-r:z:90", "--slide", "hoist-hook:0,0,2"], [("moved", "0,-3,5:32:24:8:45", "moving parts: great doors shut")])],
    "fit": [
        (["--put", "mooring-mast:0,0,0", "--put", "pilgrims-patience:0,-10.8,0.8:180", "--put", "airship-hangar:21,4,0", "--put", "sweep-of-vossgard:21,-3.5,0.3", "--person", "2.6,-3.2,0,30",
          "--person", "17.4,-12.5,0,30", *OARS], [
            ("wide", "9.5,-5,4.6:44:-22:12:45", "The Pilgrim's Patience at the mast, the Sweep of Vossgard coming out of the hangar, all at true size"),
            ("arch", "21,-7,4.4:19:0:2:42", "The Sweep through the great doors, oars stowed")]),
        (["--put", "airship-hangar:0,0,0", "--put", "pilgrims-patience:0,-8.5,0.35", "--person", "3.9,-15.5,0,30"], [("pilgrim", "0,-8,4.4:21:0:2:42", "The Pilgrim's Patience through the same doors")]),
        (["--put", "mooring-mast:0,0,0", "--put", "sweep-of-vossgard:0,-8.85,0.4:180", "--person", "2.6,-3.2,0,30"], [("sweep", "0,-6,4.6:26:70:6:45", "The Sweep at the mast")])],
}
SHEETS = {"pp": ("pilgrims-patience", "The Pilgrim's Patience"), "sw": ("sweep-of-vossgard", "The Sweep of Vossgard"), "mm": ("mooring-mast", "Mooring mast"), "hg": ("airship-hangar", "Airship hangar")}


def render(names):
    cmds = []
    for k in names or JOBS:
        for args, shots in JOBS[k]:
            c = [sys.executable, os.path.join(HERE, "preview.py"), "--", *args, "--prefix", k, "--samples", "20", "--threads", "2"]
            for n, v, _ in shots:
                c += ["--shot", "%s:%s:%s" % (n, v, "1920,1000" if n == "wide" else S)]
            cmds.append(c)
    run, bad = [], 0
    while cmds or run:
        while cmds and len(run) < 2:
            run.append(subprocess.Popen(cmds.pop(0), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        run[0].wait()
        bad += run.pop(0).returncode != 0
    print("RENDERED", "with %d failed" % bad if bad else "all")
    return bad


def lit(p):
    """The previews' sun is low; the sheet shows them one stop and a bit brighter, whites eased so nothing burns out. Colours keep their hue."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0
    a = a ** 2.2 * 2.1; k = a.max(2, keepdims=True); a = a / np.maximum(1.0, k)
    return Image.fromarray((np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    font = lambda n: ImageFont.truetype("DejaVuSans.ttf", n)
    W, C, G = 1920, 640, 4

    def grid(im, cells, y):
        d = ImageDraw.Draw(im)
        for i, (p, label) in enumerate(cells):
            a = lit(p).resize((C - G, 424), Image.LANCZOS)
            x, yy = i % 3 * C + G // 2, y + i // 3 * 456
            im.paste(a, (x, yy))
            d.rectangle((x, yy + 424, x + C - G, yy + 452), fill=(38, 36, 34))
            d.text((x + 10, yy + 428), label, font=font(17), fill=(236, 230, 218))
    for k, (i, title) in SHEETS.items():
        look = Image.open(os.path.join(ROOT, "docs", "art", "sheets", i + ".png")).convert("RGB")
        look = look.resize((W, round(look.height * W / look.width)), Image.LANCZOS)
        cells = [(os.path.join(PREV, "%s-%s.png" % (k, n)), lab) for _, shots in JOBS[k] for n, _, lab in shots]
        rows = -(-len(cells) // 3)
        im = Image.new("RGB", (W, 46 + look.height + 46 + rows * 456), (38, 36, 34))
        d = ImageDraw.Draw(im)
        d.text((14, 9), title + ": the approved look sheet", font=font(23), fill=(236, 230, 218))
        im.paste(look, (0, 46))
        d.text((14, 46 + look.height + 9), "The Blender model", font=font(23), fill=(236, 230, 218))
        grid(im, cells, 92 + look.height)
        im.save(os.path.join(PREV, i + "-contact-sheet.jpg"), quality=86)
    im = Image.new("RGB", (W, 1002 + 456), (38, 36, 34))
    im.paste(lit(os.path.join(PREV, "fit-wide.png")), (0, 0))
    lab = {n: l for _, shots in JOBS["fit"] for n, _, l in shots}
    grid(im, [(os.path.join(PREV, "fit-%s.png" % n), lab[n]) for n in ("arch", "pilgrim", "sweep")], 1002)
    im.save(os.path.join(PREV, "airfield-fit.jpg"), quality=86)
    print("SHEETS written")


if sys.argv[1:2] == ["render"]:
    sys.exit(1 if render(sys.argv[2:]) else 0)
sheet()
