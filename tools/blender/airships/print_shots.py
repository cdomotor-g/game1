"""The print sheets: each STL in clay grey beside its size and its checks, and the ships in and beside the hangar.
    python tools/blender/airships/print_shots.py render | sheet"""
import glob, json, os, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
P, R = os.path.join(HERE, "previews"), os.path.join(HERE, "print")
VIEWS = {
    "pilgrims-patience": [("front", "0,0,17:150:-38:14", "front corner"), ("side", "0,0,18:152:90:3", "left side"), ("behind", "0,0,17:150:142:16", "back corner"), ("under", "0,0,0:135:90:-80", "underneath, the name cut in")],
    "sweep-of-vossgard": [("front", "0,0,17:135:38:14", "front corner"), ("side", "0,0,18:132:90:3", "left side, the sail"), ("behind", "0,0,17:135:218:16", "back corner"), ("under", "0,0,0:110:90:-80", "underneath, the name cut in")],
    "mooring-mast": [("front", "0,0,22:112:-35:12", "front corner"), ("side", "0,0,22:112:90:3", "side, the arm and cup"), ("behind", "0,0,22:112:145:14", "back corner"), ("under", "0,0,0:48:180:-80", "underneath, the name cut in")],
    "airship-hangar": [("front", "0,-6,22:225:-36:14", "front corner, doors open"), ("in", "0,-6,22:175:0:3", "straight in at the doors"), ("behind", "0,-4,22:215:145:18", "back corner"), ("under", "0,-6,0:225:35:-55", "underneath: hollow, no floor")],
}
def shot(prefix, stls, views):
    a = [sys.executable, os.path.join(HERE, "..", "railway", "preview_stl.py"), "--"]
    for f in stls: a += ["--stl", f]
    a += ["--prefix", prefix]
    for n, v in views: a += ["--view", "%s:%s" % (n, v)]
    return subprocess.Popen(a, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
def render():
    s = lambda k, at="0,0,0": os.path.join(R, k + ".stl") + "@" + at
    jobs = [(k, [s(k)], [(n, v) for n, v, _ in vs]) for k, vs in VIEWS.items()]
    jobs.append(("airfield", [s("airship-hangar"), s("sweep-of-vossgard", "0,-46,0"), s("mooring-mast", "78,-62,0"), s("pilgrims-patience", "78,-17,0")], [("all", "36,-20,18:300:-32:20")]))
    while jobs:
        run = [shot(*j) for j in jobs[:2]]; jobs = jobs[2:]
        for p in run:
            e = p.communicate()[1]
            if p.returncode: print(e.decode()[-800:]); raise SystemExit("SHOT_FAILED")
    for k in list(VIEWS) + ["airfield"]:                     # preview_stl.py writes beside itself
        for f in glob.glob(os.path.join(HERE, "..", "railway", "previews", k + "-stl-*.png")): shutil.move(f, os.path.join(P, os.path.basename(f)))
    print("PRINT SHOTS done")
def font(n, bold=False): return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""), n)
def sheet():
    W, names = 1800, {"pilgrims-patience": "The Pilgrim's Patience", "sweep-of-vossgard": "The Sweep of Vossgard", "mooring-mast": "The mooring mast", "airship-hangar": "The airship hangar"}
    cw = W // 4; ch = int(cw * .8); big = Image.open(os.path.join(P, "airfield-stl-all.png")).convert("RGB"); bh = int(W * big.height / big.width)
    im = Image.new("RGB", (W, 60 + bh + 4 * (ch + 74)), (36, 35, 33)); d = ImageDraw.Draw(im)
    d.text((16, 16), "The airfield's print files, one scale: the ships slide into the hangar", font=font(26), fill=(240, 232, 214)); im.paste(big.resize((W, bh)), (0, 60)); y = 60 + bh
    for k, vs in VIEWS.items():
        r = json.load(open(os.path.join(R, k + ".report.json"))); a, b, c = sorted(r["sizeMm"][:2], reverse=True) + [r["sizeMm"][2]]
        d.text((16, y + 9), "%s: %.0f x %.0f mm, %.0f mm tall. One solid piece, no supports, checks passed" % (names[k], a, b, c), font=font(20), fill=(240, 232, 214))
        assert r["ok"], k
        for i, (n, _, cap) in enumerate(vs):
            q = Image.open(os.path.join(P, "%s-stl-%s.png" % (k, n))).convert("RGB"); w = int(q.height * cw / ch); w = min(w, q.width); x0 = (q.width - w) // 2
            im.paste(q.crop((x0, 0, x0 + w, q.height)).resize((cw - 4, ch)), (i * cw + 2, y + 40)); d.text((i * cw + 10, y + 44 + ch), cap, font=font(16), fill=(220, 212, 196))
        y += ch + 74
    im.save(os.path.join(P, "airfield-prints.jpg"), quality=88); print("PRINT SHEET written", im.size)
{"render": render, "sheet": sheet}[sys.argv[1]]()
