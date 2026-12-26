"""Pictures and a film of the Minotaur from his finished file.

    <python with bpy> preview_minotaur.py -- stills OUTDIR [PART PARTS] [--glb FILE]     beside his sheet's three views, a corner, and his head from three sides
    <python with bpy> preview_minotaur.py -- film OUTDIR PART PARTS [--glb FILE]          the film's frames, two views each (run PARTS of these at once)
    <python with pillow> preview_minotaur.py -- sheet OUTDIR                              the stills joined up: beside.jpg, head.jpg, and the contact sheet
    <python with pillow> preview_minotaur.py -- join OUTDIR                               captions on the film's frames: cap/f0000.png on, for ffmpeg at 30 a second
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SHEET = os.path.normpath(os.path.join(HERE, "..", "..", "..", "docs", "art", "sheets", "monster-minotaur.png"))
FPS = 30
FILM = [("Standing", "Idle_Loop", 1), ("Walking", "Walk_Loop", 2), ("Running", "Jog_Fwd_Loop", 3), ("Two-fisted smash", "Attack", 1), ("Taking a hit", "Hit", 1), ("Falling", "Death", 1)]
BODY = {"front": (0, -1, .03), "side": (-1, 0, .03), "back": (0, 1, .03), "corner": (-.75, -1, .22)}
HEAD = {"front": (0, -1, .06), "corner": (-.85, -.85, .10), "side": (-1, -.12, .05), "behind": (.62, .85, .40)}


def scene(w, h, samples, threads):
    import bpy
    from preview_animals import stage
    sc, cam = stage(w, h, samples, threads)
    sc.render.fps = FPS
    for m in bpy.data.materials:
        if m.name == "ground":
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.36, .33, .27, 1)
    return sc, cam


def bring(glb):
    from preview_animals import bring as b
    return b(glb, 1.0)


def pose(arm, acts, name, frame):
    import bpy
    ad = arm.animation_data
    if ad.action != acts[name]:
        ad.action = acts[name]
        if acts[name].slots:
            ad.action_slot = acts[name].slots[0]
    bpy.context.scene.frame_set(int(frame))
    bpy.context.view_layer.update()


def stills(out, part, parts, glb):
    import bpy
    from preview_animals import aim, shoot
    sc, cam = scene(600, 900, 32, max(1, 4 // parts))
    arm, acts = bring(glb)
    pose(arm, acts, "Idle_Loop", 0)
    jobs = [("body", k, d) for k, d in BODY.items()] + [("head", k, d) for k, d in HEAD.items()]
    for i, (kind, k, d) in enumerate(jobs):
        if i % parts != part:
            continue
        bpy.data.objects["s"].rotation_euler[2] = math.radians(35) + math.atan2(d[0], -d[1])       # the sun over the shoulder in every picture
        sc.render.resolution_x, sc.render.resolution_y = (600, 900) if kind == "body" else (700, 640)
        if kind == "body":
            cam.data.type = "ORTHO"                      # as flat as the sheet, and to its scale
            cam.data.ortho_scale = 2.866
            aim(cam, d, (0, 0, 1.325), 11.0)
        else:
            cam.data.type = "PERSP"
            p = arm.matrix_world @ arm.pose.bones["Head"].head
            aim(cam, d, (p.x, p.y - .16, p.z + .02), 3.4)
            cam.data.lens = 95
        shoot(sc, os.path.join(out, "%s-%s.png" % (kind, k)))


def frames():
    import minotaur_moves as V
    K = V.clips()
    f = [(cap, n, i) for cap, n, k in FILM for _ in range(k) for i in range(K[n].n - (1 if K[n].loop else 0))]
    return f + [("Falling", "Death", K["Death"].n - 1)] * 15


def film(out, part, parts, glb):
    from preview_animals import aim, shoot
    sc, cam = scene(480, 540, 5, 1)
    sc.render.use_persistent_data = True
    cam.data.lens = 70
    arm, acts = bring(glb)
    F = frames()
    for j, (cap, n, i) in enumerate(F):
        if j % parts != part:
            continue
        pose(arm, acts, n, i)
        a = math.radians(-40 + 400 * j / len(F))
        for v, d in (("a", (-1, -.12, .10)), ("b", (math.sin(a), -math.cos(a), .20))):
            aim(cam, d, (0, -.32 if n == "Death" else -.10, 1.18), 9.2 if n == "Death" else 7.4)
            shoot(sc, os.path.join(out, "%s%04d.png" % (v, j)))


def label(im, at, text, size=26, **k):
    from PIL import ImageDraw, ImageFont
    ImageDraw.Draw(im).text(at, text, font=ImageFont.load_default(size), **({"fill": (60, 50, 40)} | k))


def sheet(out):
    from PIL import Image
    sh = Image.open(SHEET).convert("RGB")
    sh = sh.resize((round(sh.width * 900 / sh.height), 900), Image.LANCZOS)
    o = Image.new("RGB", (sh.width + 1500, 956), (238, 234, 226))
    o.paste(sh, (0, 56))
    label(o, (20, 12), "Approved drawing")
    for i, k in enumerate(("front", "side", "back")):
        o.paste(Image.open(os.path.join(out, "body-%s.png" % k)).convert("RGB").crop((50, 0, 550, 900)), (sh.width + 500 * i, 56))
        label(o, (sh.width + 500 * i + 20, 12), "Model: " + k)
    o.save(os.path.join(out, "beside.jpg"), quality=92)
    h = Image.new("RGB", (1400, 1280 + 640))
    s0 = Image.open(SHEET).convert("RGB")
    for i, (k, box) in enumerate((("front", (180, 30, 372, 206)), ("side", (675, 25, 867, 201)))):
        h.paste(s0.crop(box).resize((700, 640), Image.LANCZOS), (700 * i, 0))
        label(h, (700 * i + 16, 12), "Drawing: " + k)
    for i, k in enumerate(HEAD):
        at = (700 * (i % 2), 640 + 640 * (i // 2))
        h.paste(Image.open(os.path.join(out, "head-%s.png" % k)).convert("RGB"), at)
        label(h, (at[0] + 16, at[1] + 12), "Model: " + {"corner": "from a corner", "behind": "behind the head"}.get(k, k), fill="white", stroke_width=2, stroke_fill=(40, 34, 26))
    h.save(os.path.join(out, "head.jpg"), quality=92)
    c = Image.new("RGB", (2400, 900 + 548))
    for i, k in enumerate(BODY):
        c.paste(Image.open(os.path.join(out, "body-%s.png" % k)).convert("RGB"), (600 * i, 0))
    for i, k in enumerate(HEAD):
        c.paste(Image.open(os.path.join(out, "head-%s.png" % k)).convert("RGB").resize((600, 548), Image.LANCZOS), (600 * i, 900))
    c.save(os.path.join(out, "contact-sheet.png"))


def join(out):
    from PIL import Image
    os.makedirs(os.path.join(out, "cap"), exist_ok=True)
    for j, (cap, *_) in enumerate(frames()):
        im = Image.new("RGB", (960, 540))
        for k, v in enumerate("ab"):
            im.paste(Image.open(os.path.join(out, "%s%04d.png" % (v, j))).convert("RGB"), (480 * k, 0))
        label(im, (22, 494), cap, 26, fill="white", stroke_width=3, stroke_fill=(40, 34, 26))
        im.save(os.path.join(out, "cap", "f%04d.png" % j))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    glb = os.path.join(HERE, "staged", "minotaur.glb")
    if "--glb" in a:
        i = a.index("--glb")
        glb = os.path.abspath(a[i + 1])
        del a[i:i + 2]
    os.makedirs(a[1], exist_ok=True)
    n = [int(x) for x in a[2:4]] or [0, 1]
    {"stills": lambda: stills(a[1], *n, glb), "film": lambda: film(a[1], *n, glb), "sheet": lambda: sheet(a[1]), "join": lambda: join(a[1])}[a[0]]()
