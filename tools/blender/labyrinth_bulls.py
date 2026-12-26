"""The faded bulls on the Labyrinth's walls (docs/art/sheets/labyrinth-maze.md): eight leaping bulls in the flying gallop, as one picture with holes in it
(1024 x 1024, two across and four down). The picture is pale; the game lays it on a wall in rust red or slate blue, either way round, at any size,
so the same eight make rooms that are never alike. The paint is flaked: where it is gone the wall shows through.

    python3 tools/blender/labyrinth_bulls.py [out.png]
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "world", "models", "labyrinth", "bulls.png"))
W, H, K = 512, 256, 3


def noise(h, w, cy, cx, seed, octaves=1):
    out, amp, tot = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        g = np.random.default_rng(seed + 97 * o).random((cy + 2, cx + 2))
        y, x = np.arange(h) * cy / h, np.arange(w) * cx / w
        iy, ix = y.astype(int), x.astype(int)
        fy, fx = y - iy, x - ix
        fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None, :]
        a, b, c, d = g[iy][:, ix], g[iy][:, ix + 1], g[iy + 1][:, ix], g[iy + 1][:, ix + 1]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        tot += amp
        amp, cy, cx = amp * .5, cy * 2, cx * 2
    return out / tot


def curve(ps, n=14):
    """A smooth line through (x, y, radius) points."""
    ps = [np.array(p, float) for p in ps]
    ps = [2 * ps[0] - ps[1]] + ps + [2 * ps[-1] - ps[-2]]
    out = []
    for a, b, c, d in zip(ps, ps[1:], ps[2:], ps[3:]):
        for i in range(n):
            t = i / n
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [ps[-2]]


def limb(d, at, ps, fill=255, n=14):
    pts = curve(ps, n)
    for a, b in zip(pts, pts[1:]):
        for t in (0, .5):
            x, y, r = a + (b - a) * t
            r = max(r, .004)
            (px, py), q = at(x, y), at.s * r
            d.ellipse([px - q, py - q, px + q, py + q], fill=fill)


class At:
    """Bull metres (x forward, y up) to the picture's own dots."""
    def __init__(self, cx, cy, s, tilt):
        self.cx, self.cy, self.s, self.c, self.n = cx, cy, s, math.cos(tilt), math.sin(tilt)

    def __call__(self, x, y):
        return self.cx + self.s * (x * self.c - y * self.n), self.cy - self.s * (x * self.n + y * self.c)


# how high it rears, how far each leg reaches, how the head and the tail are carried, what its hide is, and how much of it is left
BULLS = [
    dict(tilt=.05, fore=(.00, -.10), hind=(.00, -.12), head=.00, tail=0, hide=1, lost=0),
    dict(tilt=.16, fore=(.14, .02), hind=(-.06, -.16), head=.10, tail=1, hide=2, lost=0),
    dict(tilt=-.10, fore=(-.10, -.20), hind=(.12, .02), head=-.16, tail=2, hide=0, lost=0),
    dict(tilt=.02, fore=(.06, -.14), hind=(.06, -.08), head=-.06, tail=1, hide=3, lost=0),
    dict(tilt=.22, fore=(.20, .08), hind=(-.10, -.20), head=.16, tail=0, hide=1, lost=0),
    dict(tilt=-.04, fore=(-.04, -.16), hind=(.08, -.04), head=-.24, tail=2, hide=2, lost=0),
    dict(tilt=.08, fore=(.04, -.10), hind=(.00, -.10), head=.06, tail=0, hide=3, lost=1),
    dict(tilt=.00, fore=(.00, -.12), hind=(.02, -.12), head=-.10, tail=1, hide=0, lost=-1),
]


def bull(b, seed):
    w, h = W * K, H * K
    im, cut = Image.new("L", (w, h), 0), Image.new("L", (w, h), 0)
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cut)
    at = At(w * .49, h * .575, w * .300, b["tilt"])
    f1, f2 = b["fore"]
    h1, h2 = b["hind"]
    hd = b["head"]
    far = Image.new("L", (w, h), 0)
    fd = ImageDraw.Draw(far)
    # the two legs on the far side, a gap between them and the near ones
    limb(fd, at, [(.40, -.04, .13), (.64, -.22 + f2 * .5, .07), (.88, -.27 + f2, .036), (1.03, -.24 + f2, .030), (1.10, -.27 + f2, .036)])
    limb(fd, at, [(-.46, -.02, .16), (-.70, -.25 + h2 * .4, .078), (-.94, -.27 + h2, .038), (-1.08, -.25 + h2, .030), (-1.16, -.30 + h2, .036)])
    im.paste(far)
    gap = Image.new("L", (w, h), 0)
    gd = ImageDraw.Draw(gap)
    near = [[(.46, .00, .17), (.72, -.12 + f1 * .5, .082), (.99, -.12 + f1, .040), (1.17, -.10 + f1, .032), (1.25, -.13 + f1, .038)],
            [(-.52, .02, .20), (-.80, -.13 + h1 * .4, .088), (-1.06, -.10 + h1, .042), (-1.22, -.09 + h1, .032), (-1.31, -.13 + h1, .038)]]
    body = [(-.62, .06, .185), (-.42, .10, .225), (-.12, .08, .200), (.16, .11, .235), (.42, .17, .285), (.58, .22, .235)]
    neck = [(.50, .22, .245), (.68, .30 + hd * .3, .200), (.82, .31 + hd * .7, .140), (.92, .22 + hd, .112), (1.01, .11 + hd, .082), (1.03, .07 + hd, .072)]
    for ps in near + [body, neck]:
        limb(gd, at, [(x, y, r + .022) for x, y, r in ps])
    im.paste(0, mask=gap)
    for ps in near + [body, neck]:
        limb(d, at, ps)
    # horns, ear, tail
    limb(d, at, [(.80, .38 + hd * .7, .032), (.90, .54 + hd * .7, .030), (1.06, .60 + hd * .7, .021), (1.20, .53 + hd * .7, .006)])
    limb(d, at, [(.76, .39 + hd * .7, .030), (.72, .55 + hd * .7, .027), (.80, .68 + hd * .7, .019), (.94, .71 + hd * .7, .005)])
    limb(d, at, [(.76, .33 + hd * .6, .03), (.66, .40 + hd * .6, .028), (.60, .42 + hd * .6, .006)])
    tail = {0: [(-.76, .16, .030), (-.95, .34, .019), (-1.02, .54, .015), (-.88, .66, .015), (-.76, .62, .034), (-.70, .56, .008)],
            1: [(-.76, .16, .030), (-.98, .26, .019), (-1.16, .22, .015), (-1.32, .28, .015), (-1.40, .38, .034), (-1.41, .46, .008)],
            2: [(-.76, .16, .030), (-.84, .38, .019), (-.68, .54, .015), (-.46, .56, .015), (-.32, .50, .034), (-.26, .43, .008)]}[b["tail"]]
    limb(d, at, tail)
    # what is left bare: an eye, the muzzle's line, the shoulder and the haunch, and the hide's patches
    r = np.random.default_rng(seed)
    x, y = at(.875, .27 + hd * .85)
    q = at.s * .022
    c.ellipse([x - q, y - q, x + q, y + q], fill=255)
    limb(c, at, [(.34, .40, .006), (.30, .20, .009), (.36, .00, .010), (.48, -.10, .005)])
    limb(c, at, [(-.34, .26, .005), (-.30, .08, .009), (-.36, -.08, .010), (-.50, -.16, .005)])
    limb(c, at, [(.96, .12 + hd, .005), (1.02, .14 + hd, .008), (1.07, .13 + hd, .005)])
    if b["hide"] == 1:                                             # dappled
        for _ in range(9):
            px, py, pr = r.uniform(-.62, .44), r.uniform(-.02, .26), r.uniform(.028, .062)
            for _ in range(3):
                x, y = at(px + r.uniform(-.04, .04), py + r.uniform(-.03, .03))
                q = at.s * pr * r.uniform(.6, 1)
                c.ellipse([x - q * 1.25, y - q, x + q * 1.25, y + q], fill=255)
    elif b["hide"] == 2:                                           # belted
        limb(c, at, [(-.14, .30, .03), (-.10, .14, .072), (-.14, -.02, .060), (-.10, -.12, .03)])
        limb(c, at, [(.10, .33, .012), (.13, .16, .024), (.10, -.06, .014)])
    elif b["hide"] == 3:                                           # rosettes, as the palace painters did it
        for px, py in ((-.48, .12), (-.22, .16), (.04, .06), (.24, .24), (.48, .14), (-.36, -.02)):
            x, y = at(px, py)
            for k in range(5):
                t = 2 * math.pi * k / 5 + px * 9
                q = at.s * .021
                c.ellipse([x + math.cos(t) * q * 1.9 - q, y + math.sin(t) * q * 1.9 - q, x + math.cos(t) * q * 1.9 + q, y + math.sin(t) * q * 1.9 + q], fill=255)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(K * .5)).resize((W, H), Image.LANCZOS), float) / 255
    e = np.asarray(cut.filter(ImageFilter.GaussianBlur(K * .5)).resize((W, H), Image.LANCZOS), float) / 255
    a = a * (1 - .86 * e)
    # wear: broad patches gone, small flakes gone, and thin all over
    sm = lambda p, q, x: np.clip((x - p) / (q - p), 0, 1) ** 2 * (3 - 2 * np.clip((x - p) / (q - p), 0, 1))              # noqa: E731
    big, mid, fine = noise(H, W, 3, 6, seed + 3, 3), noise(H, W, 22, 44, seed + 5, 2), noise(H, W, 90, 180, seed + 7)
    left = sm(.27, .40, big) * sm(.24, .36, mid * .75 + big * .25) * (.62 + .38 * sm(.2, .7, mid)) * (.78 + .22 * fine)
    if b["lost"]:                                                  # the half that has fallen from the wall
        u = np.linspace(0, 1, W)[None, :] + .30 * (big - .5) + .10 * (mid - .5)
        left = left * (sm(.36, .44, u) if b["lost"] > 0 else 1 - sm(.56, .64, u))
    tone = .74 + .26 * sm(.25, .75, mid * .6 + fine * .4) - .16 * sm(.5, .75, big)
    return np.clip(a * left, 0, 1), np.clip(tone, 0, 1)


def main(out):
    sheet = np.zeros((H * 4, W * 2, 4), np.uint8)
    for i, b in enumerate(BULLS):
        a, t = bull(b, 700 + 31 * i)
        y, x = (i // 2) * H, (i % 2) * W
        sheet[y:y + H, x:x + W, :3] = (t[..., None] * 255).astype(np.uint8)
        a[:3], a[-3:], a[:, :3], a[:, -3:] = 0, 0, 0, 0
        sheet[y:y + H, x:x + W, 3] = (np.round(a * 31) / 31 * 255).astype(np.uint8)
    sheet[..., :3] = (np.round(sheet[..., :3] / 12.0) * 12).clip(0, 255).astype(np.uint8)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.fromarray(sheet, "RGBA").save(out, optimize=True)
    print("BULLS", out, os.path.getsize(out))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else OUT)
