"""Pictures and a film of the Ash Drake from his finished file.

    <python with bpy> preview_ash_drake.py -- stills OUTDIR PART PARTS [--glb FILE] [--only a,b]     every still in STILLS (run PARTS of these at once)
    <python with bpy> preview_ash_drake.py -- film OUTDIR PART PARTS [--glb FILE]                     the film's frames, two views each
    <python with bpy and pillow> preview_ash_drake.py -- smoke-stills|smoke-film INDIR OUTDIR PART PARTS  the same pictures with his smoke, moved by the game's own code (needs node)
    <python with pillow> preview_ash_drake.py -- sheet OUTDIR                                         beside.jpg, head.jpg, moves.jpg, smoke.jpg (with smoke) and the contact sheet
    <python with pillow> preview_ash_drake.py -- join OUTDIR                                          captions on the film's frames: cap/f0000.png on, for ffmpeg at 24 a second
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SHEET = os.path.normpath(os.path.join(HERE, "..", "..", "..", "docs", "art", "sheets", "monster-ash-drake.png"))
COW = os.path.normpath(os.path.join(HERE, "..", "..", "..", "docs", "world", "models", "animals", "farm-cow.glb"))
FPS = 24
SAMPLES = int(os.environ.get("SAMPLES", 28))
# name: (clip, frame, way to the camera, looks at, how far, lens, size)
STILLS = {
    "side": ("Idle", 0, (-1, 0, .20), (.1, -.22, .20), 8.1, 95, (900, 420)),
    "front": ("Idle", 0, (-.10, -1, .62), (.20, -.35, .10), 5.6, 95, (700, 640)),
    "above": ("Idle", 0, (1, -.10, .55), (.1, -.22, .16), 8.1, 95, (900, 520)),
    "back": ("Idle", 0, (.1, 1, .45), (.20, .1, .15), 6.2, 95, (700, 640)),
    "corner": ("Idle", 0, (-.8, -1, .42), (.12, -.2, .16), 6.0, 85, (900, 600)),
    "head-side": ("Idle", 0, (-1, -.10, .10), (0, -1.32, .14), 3.2, 160, (900, 640)),
    "head-front": ("Idle", 0, (-.06, -1, .62), (0, -1.36, .13), 3.2, 160, (900, 640)),
    "head-corner": ("Idle", 0, (-.85, -.85, .38), (0, -1.32, .14), 3.2, 160, (900, 640)),
    "smoke": ("Idle", 0, (-1, -.30, .16), (0, -1.08, .40), 4.4, 130, (1200, 900)),
    "scales": ("Idle", 0, (-1, -.15, .55), (-.12, -.45, .26), 3.2, 160, (900, 640)),
    "scales-left": ("Idle", 0, (1, -.15, .55), (.12, -.45, .26), 3.2, 160, (900, 640)),
    "slither-1": ("Slither", 0, (-1, -.35, .75), (0, -.12, .12), 9.2, 95, (900, 520)),
    "slither-2": ("Slither", 9, (-1, -.35, .75), (0, -.12, .12), 9.2, 95, (900, 520)),
    "slither-3": ("Slither", 18, (-1, -.35, .75), (0, -.12, .12), 9.2, 95, (900, 520)),
    "slither-4": ("Slither", 27, (-1, -.35, .75), (0, -.12, .12), 9.2, 95, (900, 520)),
    "attack-1": ("Attack", 10, (-1, -.45, .22), (0, -.45, .34), 8.0, 95, (900, 520)),
    "attack-2": ("Attack", 13, (-1, -.45, .22), (0, -.45, .34), 8.0, 95, (900, 520)),
    "mouth": ("Attack", 13, (-.9, -.9, .10), None, 3.4, 130, (900, 640)),
    "hit": ("Hit", 3, (-1, -.45, .22), (0, -.45, .30), 8.0, 95, (900, 520)),
    "death": ("Death", 36, (-1, -.45, .45), (0, 0, .15), 9.0, 95, (900, 520)),
}
VIEWS = (("a", (-1, -.30, .24), (0, -.12, .26), 8.6), ("b", (-.45, -1, .55), (.10, -.10, .16), 8.2))
FILM = [("Resting", "Idle", 1), ("Slithering", "Slither", 3), ("Rearing to strike", "Attack", 2), ("Taking a hit", "Hit", 2), ("Dying", "Death", 1)]


def scene(w, h, samples, threads):
    import bpy
    from preview_animals import stage
    sc, cam = stage(w, h, samples, threads)
    sc.render.fps = FPS
    for m in bpy.data.materials:
        if m.name == "ground":
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.36, .33, .27, 1)
    return sc, cam


def looks_at(arm):
    """Where the picture of his mouth looks: just ahead of his head bone."""
    p = arm.matrix_world @ arm.pose.bones["Head"].head
    return p.x, p.y - .2, p.z


def stills(out, part, parts, glb, only=None):
    import bpy
    from preview_animals import aim, shoot, bring
    from preview_minotaur import pose
    sc, cam = scene(900, 600, SAMPLES, max(1, 4 // parts))
    arm, acts = bring(glb, 1.0)
    names = [k for k in STILLS if not only or k in only]
    for i, k in enumerate(names):
        if i % parts != part:
            continue
        clip, f, d, at, far, lens, (w, h) = STILLS[k]
        pose(arm, acts, clip, f)
        if at is None:
            at = looks_at(arm)
        bpy.data.objects["s"].rotation_euler[2] = math.radians(35) + math.atan2(d[0], -d[1])       # the sun over the shoulder in every picture
        sc.render.resolution_x, sc.render.resolution_y = w, h
        cam.data.lens = lens
        aim(cam, d, at, far)
        shoot(sc, os.path.join(out, "%s.png" % k))
    if (not only or "size" in only) and part == parts - 1:
        pose(arm, acts, "Idle", 0)
        bring(COW, 2.1 / 8.07, (1.35, .1, 0))
        sc.render.resolution_x, sc.render.resolution_y = 900, 600
        cam.data.lens = 80
        bpy.data.objects["s"].rotation_euler[2] = math.radians(35) + math.atan2(-.8, 1)
        aim(cam, (-.8, -1, .35), (.55, 0, .45), 9.0)
        shoot(sc, os.path.join(out, "size.png"))


def frames():
    import ash_drake_moves as V
    K = V.clips()
    f = []
    for cap, n, k in FILM:
        for _ in range(k):
            f += [(cap, n, i) for i in range(K[n].n - (1 if K[n].loop else 0))]
            if n in ("Attack", "Hit"):
                f += [("Resting", "Idle", 0)] * 8
    return f + [("Dying", "Death", K["Death"].n - 1)] * 18


def first(f):
    """For every frame of the film, the first frame that shows the same pose; the slow breathing is drawn on every second one."""
    seen, back = {}, []
    for j, (_, n, i) in enumerate(f):
        back.append(seen.setdefault((n, i // 2 if n == "Idle" else i), j))
    return back


def film(out, part, parts, glb):
    from preview_animals import aim, shoot, bring
    from preview_minotaur import pose
    sc, cam = scene(640, 480, 6, 1)
    sc.render.use_persistent_data = True
    cam.data.lens = 85
    arm, acts = bring(glb, 1.0)
    f = frames()
    for q, j in enumerate(sorted(set(first(f)))):
        _, n, i = f[j]
        if q % parts != part or os.path.exists(os.path.join(out, "b%04d.png" % j)):
            continue
        pose(arm, acts, n, i)
        for v, d, at, far in VIEWS:
            aim(cam, d, at, far)
            shoot(sc, os.path.join(out, "%s%04d.png" % (v, j)))


def smoke(kind, src, out, part, parts, glb):
    """Lay his smoke on the pictures already drawn. The game's own code says where each puff is (smoke_ash_drake.mjs) and how it is drawn (monsterform.js
    `puff`: a soft round spot facing you); here each is laid on flat, and left out where he stands in front of it. The light and the ground stay Blender's."""
    import json
    import subprocess
    import bpy
    import numpy as np
    from mathutils import Vector
    from PIL import Image
    from preview_animals import aim, bring
    from preview_minotaur import pose
    import ash_drake_moves as V
    K, back, jobs, steps = V.clips(), first(frames()), [], []
    if kind == "film":
        for j, (_, n, i) in enumerate(frames()):
            jobs += [("%s%04d" % (v, j), "%s%04d" % (v, back[j]), n, i, j, d, at, far, 85, (640, 480)) for v, d, at, far in VIEWS]
            steps.append((n, i))
    else:
        for k, (n, i, d, at, far, lens, size) in sorted(STILLS.items(), key=lambda q: q[1][0] == "Death"):
            loop = K[n].n - 1
            steps += [(n, (i - q) % loop) for q in range(96, 0, -1)] if K[n].loop else [("Idle", 0)] * 96 + [(n, q) for q in range(i)]
            steps.append((n, i))
            jobs.append((k, k, n, i, len(steps) - 1, d, at, far, lens, size))
    a, b = os.path.join(out, "steps%d.json" % part), os.path.join(out, "puffs%d.json" % part)
    json.dump([(n, i / FPS) for n, i in steps], open(a, "w"))
    subprocess.run(["node", os.path.join(HERE, "smoke_ash_drake.mjs"), a, b], check=True)
    puffs = json.load(open(b))
    inks = np.array([[int(c[q:q + 2], 16) for q in (1, 3, 5)] for c in puffs["colours"]], float)
    sc, cam = scene(64, 64, 1, 1)
    arm, acts = bring(glb, 1.0)
    G = 7
    for name, plain, n, i, j, d, at, far, lens, (w, h) in jobs[part::parts]:
        pose(arm, acts, n, i)
        aim(cam, d, at or looks_at(arm), far)
        cam.data.lens = lens
        bpy.context.view_layer.update()
        deps, eye, M = bpy.context.evaluated_depsgraph_get(), cam.matrix_world.translation.copy(), cam.matrix_world.inverted()
        right, up = cam.matrix_world.col[0].xyz, cam.matrix_world.col[1].xyz
        px = lens / cam.data.sensor_width * w                                   # pixels for one metre at one metre away
        im = np.asarray(Image.open(os.path.join(src, plain + ".png")).convert("RGB"), float).copy()
        spots = []
        for x, y, z, size, op, hue in puffs["frames"][j]:
            p = Vector((x, -z, y))
            q = M @ p
            spots.append((-q.z, w / 2 + px * q.x / -q.z, h / 2 - px * q.y / -q.z, size / 2, p, op, inks[hue]))
        for deep, cx, cy, rad, p, op, ink in sorted(spots, key=lambda q: -q[0]):
            if op < .004:
                continue
            seen = np.ones((G, G))
            for v in range(G):
                for u in range(G):
                    t = p + right * (rad * (2 * u / (G - 1) - 1)) + up * (rad * (1 - 2 * v / (G - 1)))
                    way = t - eye
                    seen[v, u] = not sc.ray_cast(deps, eye, way.normalized(), distance=way.length - .004)[0]
            r = px * rad / deep
            x0, x1, y0, y1 = max(0, int(cx - r)), min(w, int(cx + r) + 2), max(0, int(cy - r)), min(h, int(cy + r) + 2)
            if x0 >= x1 or y0 >= y1:
                continue
            X, Y = np.meshgrid((np.arange(x0, x1) + .5 - cx) / r, (np.arange(y0, y1) + .5 - cy) / r)
            q = np.hypot(X, Y)
            al = np.interp(q, (0, .5, 1), (1, .5, 0)) * op
            fu, fv = np.clip((X + 1) / 2 * (G - 1), 0, G - 1.001), np.clip((Y + 1) / 2 * (G - 1), 0, G - 1.001)
            iu, iv = fu.astype(int), fv.astype(int)
            fu, fv = fu - iu, fv - iv
            al *= (seen[iv, iu] * (1 - fu) + seen[iv, iu + 1] * fu) * (1 - fv) + (seen[iv + 1, iu] * (1 - fu) + seen[iv + 1, iu + 1] * fu) * fv
            im[y0:y1, x0:x1] += (ink - im[y0:y1, x0:x1]) * al[..., None]
        Image.fromarray(np.clip(im + .5, 0, 255).astype(np.uint8)).save(os.path.join(out, name + ".png"))


def _open(out, k, size=None):
    from PIL import Image
    im = Image.open(os.path.join(out, k + ".png")).convert("RGB")
    return im.resize(size, Image.LANCZOS) if size else im


def sheet(out):
    from PIL import Image
    from preview_minotaur import label
    s0 = Image.open(SHEET).convert("RGB")
    o = Image.new("RGB", (1500, 860), (238, 234, 226))
    for i, (box, k, cap) in enumerate((((10, 260, 350, 540), "front", "from the front"), ((355, 260, 945, 540), "side", "from the side"), ((945, 240, 1355, 520), "above", "from above"))):
        w = (420, 600, 480)[i]
        x = (0, 420, 1020)[i]
        a = s0.crop(box)
        a = a.resize((w, round(w * a.height / a.width)), Image.LANCZOS)
        o.paste(a, (x, 56 + (350 - a.height) // 2))
        b = _open(out, k).crop(((115, 140, 655, 630), (120, 20, 880, 420), (20, 90, 840, 440))[i])
        b = b.resize((w, round(w * b.height / b.width)), Image.LANCZOS)
        o.paste(b, (x, 456 + (400 - b.height) // 2))
        label(o, (x + 14, 420), "Model: " + cap, 24)
    label(o, (14, 14), "Approved drawing", 28)
    o.save(os.path.join(out, "beside.jpg"), quality=92)
    h = Image.new("RGB", (1800, 1920))
    for i, box in enumerate(((718, 312, 932, 464), (62, 380, 246, 511))):
        h.paste(s0.crop(box).resize((900, 640), Image.LANCZOS), (900 * i, 0))
        label(h, (900 * i + 16, 12), "Drawing", 30)
    for i, k in enumerate(("head-side", "head-front", "head-corner", "mouth")):
        at = (900 * (i % 2), 640 + 640 * (i // 2))
        h.paste(_open(out, k), at)
        label(h, (at[0] + 16, at[1] + 12), "Model" + (", mouth open" if k == "mouth" else ""), 30, fill="white", stroke_width=2, stroke_fill=(40, 34, 26))
    h.save(os.path.join(out, "head.jpg"), quality=92)
    if os.path.exists(os.path.join(out, "smoke.png")):
        k = Image.new("RGB", (1500, 1080))
        k.paste(_open(out, "smoke", (1440, 1080)).crop((440, 0, 1440, 1080)), (500, 0))
        a = s0.crop((770, 255, 945, 633))
        k.paste(a.resize((500, 1080), Image.LANCZOS), (0, 0))
        label(k, (14, 12), "Approved drawing", 30)
        label(k, (514, 12), "Model", 30, fill="white", stroke_width=2, stroke_fill=(40, 34, 26))
        k.save(os.path.join(out, "smoke.jpg"), quality=92)
    m = Image.new("RGB", (1800, 1560))
    for i, (k, cap) in enumerate((("slither-1", "Slithering"), ("slither-3", "Slithering"), ("attack-1", "Rearing"), ("attack-2", "Striking"), ("hit", "Taking a hit"), ("death", "Dead"))):
        at = (900 * (i % 2), 520 * (i // 2))
        m.paste(_open(out, k), at)
        label(m, (at[0] + 16, at[1] + 12), cap, 30, fill="white", stroke_width=2, stroke_fill=(40, 34, 26))
    m.save(os.path.join(out, "moves.jpg"), quality=92)
    c = Image.new("RGB", (2400, 6 * 400), (176, 172, 164))
    rows = [("front", "side", "back", "corner"), ("head-side", "head-front", "head-corner", "scales"), ("slither-1", "slither-2", "slither-3", "slither-4"), ("attack-1", "attack-2", "mouth", "hit"), ("death", "above", "size", None)]
    for y, r in enumerate(rows):
        for x, k in enumerate(r):
            if k:
                im = _open(out, k)
                im.thumbnail((600, 400), Image.LANCZOS)
                c.paste(im, (600 * x + (600 - im.width) // 2, 400 * y + (400 - im.height) // 2))
    c.crop((0, 0, 2400, 400 * len(rows))).save(os.path.join(out, "contact-sheet.png"))


def join(out):
    from PIL import Image
    from preview_minotaur import label
    os.makedirs(os.path.join(out, "cap"), exist_ok=True)
    f = frames()
    for j, at in enumerate(first(f)):
        cap = f[j][0]
        at = j if os.path.exists(os.path.join(out, "b%04d.png" % j)) else at    # with smoke, every frame is its own
        im = Image.new("RGB", (1280, 480))
        for k, v in enumerate("ab"):
            box = ((74, 60, 594, 450), (80, 75, 560, 435))[k]                                       # closer on him
            im.paste(Image.open(os.path.join(out, "%s%04d.png" % (v, at))).convert("RGB").crop(box).resize((640, 480), Image.LANCZOS), (640 * k, 0))
        label(im, (22, 432), cap, 28, fill="white", stroke_width=3, stroke_fill=(40, 34, 26))
        im.save(os.path.join(out, "cap", "f%04d.png" % j))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    glb, only = os.path.join(HERE, "staged", "ash-drake.glb"), None
    if "--glb" in a:
        i = a.index("--glb")
        glb = os.path.abspath(a[i + 1])
        del a[i:i + 2]
    if "--only" in a:
        i = a.index("--only")
        only = a[i + 1].split(",")
        del a[i:i + 2]
    os.makedirs(a[1], exist_ok=True)
    if a[0].startswith("smoke-"):
        os.makedirs(a[2], exist_ok=True)
        smoke(a[0][6:], a[1], a[2], int(a[3]), int(a[4]), glb)
        sys.exit(0)
    n = [int(x) for x in a[2:4]] or [0, 1]
    {"stills": lambda: stills(a[1], *n, glb, only), "film": lambda: film(a[1], *n, glb), "sheet": lambda: sheet(a[1]), "join": lambda: join(a[1])}[a[0]]()
