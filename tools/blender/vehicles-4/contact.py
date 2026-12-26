"""The pictures the designer gets, put together from previews/: for each submarine the approved drawing over the built model, and both prints on one page.

    python tools/blender/vehicles-4/contact.py [sheets] [prints]        (after show.py <id> still ... and railway/preview_stl.py)
"""
import json
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(H, "previews"), exist_ok=True)
sys.path.insert(0, os.path.join(os.path.dirname(H), "vehicles-3"))
import contact as C  # noqa: E402

C.P = os.path.join(H, "previews")


def prints():
    im = C.Image.new("RGB", (1600, 2 * 640), C.PAPER)
    d = C.ImageDraw.Draw(im)
    for i, (k, t) in enumerate((("drebbels-folly", "Drebbel's Folly"), ("lantern-fish", "The Lantern Fish"))):
        r = json.load(open(os.path.join(H, "print", k + ".report.json")))
        y = i * 640
        d.text((24, y + 14), "%s: %d mm long, %d mm wide, %d mm tall with its base, one piece, no supports" % (t, round(r["sizeMm"][1]), round(r["sizeMm"][0]), round(r["sizeMm"][2])), font=C.F(26), fill=C.INK)
        for j, n in enumerate(("front", "behind")):
            im.paste(C.fit(os.path.join(C.P, "%s-stl-%s.png" % (k, n)), 798, 578), (j * 802, y + 58))
    im.save(os.path.join(C.P, "vehicles-4-prints.jpg"), quality=88)


if __name__ == "__main__":
    what = sys.argv[1:] or ["sheets", "prints"]
    if "sheets" in what:
        C.built("drebbels-folly", "Drebbel's Folly", "9 m long, rowed by twelve. The sleeves lean with the oars, and the air tubes stretch as she goes down.",
                (("sleeves", "The oars and their sleeves"), ("stern", "Stern"), ("sunk", "Going down on her tubes"), ("under", "Rowed along under the water")))
        C.built("lantern-fish", "The Lantern Fish", "11 m long, riveted brass. The propeller, rudder, diving fins, lantern, hatch and funnel lid all move.",
                (("nose", "The nose window and lantern"), ("stern", "Stern"), ("dive", "Lids shut, going down"), ("under", "Lamps lit, under the water")))
    if "prints" in what:
        prints()
