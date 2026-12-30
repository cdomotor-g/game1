"""Medals as height maps in millimetres. One map makes the picture (render, web.py) and the print file (prints.py)."""
import ctypes, os, math, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
SO = os.environ.get('RENDER_SO', '/tmp/medals/render.so')
lib = ctypes.CDLL(SO)
FONT = '/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf'
P = lambda a: a.ctypes.data_as(ctypes.c_void_p)

def edt(mask):
    m = np.ascontiguousarray(mask.astype(np.uint8)); o = np.empty(m.shape, np.float32)
    lib.edt(P(m), P(o), m.shape[1], m.shape[0]); return o

def blur(a, s):
    if s <= 0: return a
    r = max(1, int(3 * s)); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
    if s > 6:                      # three box passes
        w = int(math.sqrt(4 * s * s + 1)) | 1; out = a.astype(np.float32)
        for _ in range(3):
            for ax in (0, 1):
                p = [(0, 0), (0, 0)]; p[ax] = (w // 2 + 1, w // 2)
                c = np.cumsum(np.pad(out, p, mode='edge'), axis=ax, dtype=np.float64)
                out = ((c[w:] - c[:-w]) if ax == 0 else (c[:, w:] - c[:, :-w])).astype(np.float32) / w
        return out
    k = (k / k.sum()).astype(np.float32); out = np.pad(a.astype(np.float32), r, mode='edge')
    t = np.zeros((a.shape[0], out.shape[1]), np.float32)
    for i, w in enumerate(k): t += w * out[i:i + a.shape[0]]
    o = np.zeros(a.shape, np.float32)
    for i, w in enumerate(k): o += w * t[:, i:i + a.shape[1]]
    return o

def noise(shape, cell, rng, oct=1):
    """Smooth noise about 0, one unit wide; `cell` in pixels."""
    out = np.zeros(shape, np.float32); amp = 1.
    for _ in range(oct):
        g = rng.standard_normal((int(shape[0] / cell) + 4, int(shape[1] / cell) + 4)).astype(np.float32)
        im = Image.fromarray(g).resize((int(g.shape[1] * cell), int(g.shape[0] * cell)), Image.BICUBIC)
        out += amp * np.asarray(im)[:shape[0], :shape[1]]; amp *= .5; cell = max(1.01, cell / 2)
    return out

smooth = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))

class Relief:
    def __init__(s, S, x0, x1, y0, y1):
        s.S, s.x0, s.y1 = S, x0, y1; s.w, s.H = int((x1 - x0) * S), int((y1 - y0) * S)
        s.X, s.Y = np.meshgrid(x0 + (np.arange(s.w, dtype=np.float32) + .5) / S, y1 - (np.arange(s.H, dtype=np.float32) + .5) / S)
        s.h = np.zeros((s.H, s.w), np.float32)
    def px(s, p): return ((p[0] - s.x0) * s.S, (s.y1 - p[1]) * s.S)
    def win(s, xs, ys, m):
        a, b = max(0, int((min(xs) - m - s.x0) * s.S)), min(s.w, int((max(xs) + m - s.x0) * s.S) + 2)
        c, d = max(0, int((s.y1 - max(ys) - m) * s.S)), min(s.H, int((s.y1 - min(ys) + m) * s.S) + 2)
        return (slice(c, d), slice(a, b))
    # masks
    def mask(s, *polys, holes=()):
        im = Image.new('L', (s.w, s.H)); d = ImageDraw.Draw(im)
        for p in polys: d.polygon([s.px(q) for q in p], fill=255)
        for p in holes: d.polygon([s.px(q) for q in p], fill=0)
        return np.asarray(im) > 127
    def raised(s, m, height, bevel, mode='add', base=None, flat=True):
        """Raise a mask with a rounded edge `bevel` mm wide. mode add: on what is there; max: from `base`."""
        d = edt(m) / s.S; t = np.clip(d / bevel, 0, 1); prof = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * height
        if mode == 'add': s.h += np.where(m, prof, 0)
        elif mode == 'over': s.h = np.where(m, np.maximum(s.h, 0) * 0 + base + prof, s.h)
        else: s.h = np.where(m, np.maximum(s.h, base + prof), s.h)
        return d
    def segdist(s, pts, widths, m):
        """Distance to a tapering line over its own radius, the way along (0..1) and signed side, in a window."""
        pts = np.asarray(pts, float); widths = np.broadcast_to(np.asarray(widths, float), (len(pts),))
        W = s.win(pts[:, 0], pts[:, 1], m); X, Y = s.X[W], s.Y[W]
        best = np.full(X.shape, 9., np.float32); along = np.zeros(X.shape, np.float32); L = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
        side = np.zeros(X.shape, np.float32)
        for i in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]; dx, dy = bx - ax, by - ay; l2 = dx * dx + dy * dy
            if l2 < 1e-12: continue
            w = s.win([ax, bx], [ay, by], max(widths[i], widths[i + 1]) * 1.05 + .05)
            a0, a1 = max(w[0].start, W[0].start), min(w[0].stop, W[0].stop); b0, b1 = max(w[1].start, W[1].start), min(w[1].stop, W[1].stop)
            if a1 <= a0 or b1 <= b0: continue
            q = (slice(a0 - W[0].start, a1 - W[0].start), slice(b0 - W[1].start, b1 - W[1].start)); x, y = X[q] - ax, Y[q] - ay
            t = np.clip((x * dx + y * dy) / l2, 0, 1); r = widths[i] + (widths[i + 1] - widths[i]) * t
            e = np.hypot(x - t * dx, y - t * dy) / np.maximum(r, 1e-4); c = e < best[q]
            best[q] = np.where(c, e, best[q]); along[q] = np.where(c, L[i] + t * math.sqrt(l2), along[q]); side[q] = np.where(c, np.sign(dx * y - dy * x) * e, side[q])
        return W, best, along, side
    def stroke(s, pts, r, height, base=None, sink=0., prof='round', mod=None):
        """A rounded cord along pts of radius r (or radii). base None: on what is there."""
        W, e, al, sd = s.segdist(pts, r, float(np.max(r)) + .3); t = np.clip(1 - e * e, 0, 1); p = np.sqrt(t) if prof == 'round' else np.clip((1 - e) * 2.2, 0, 1)
        f = height * p
        if mod is not None: f = f * mod(al, sd)
        on = e < 1
        if base is None: s.h[W] += np.where(on, f, 0)
        else: s.h[W] = np.where(on, np.maximum(s.h[W], base + f - sink), s.h[W])
    def blob(s, cx, cy, a, b, ang, height, base=None, crease=0., power=.5, cut=False):
        """An egg shape, long axis a turned by ang; crease: a groove along it."""
        r = max(a, b) + .1; W = s.win([cx], [cy], r); x, y = s.X[W] - cx, s.Y[W] - cy; c, d = math.cos(ang), math.sin(ang)
        u, v = (x * c + y * d) / a, (-x * d + y * c) / b; v = v / np.clip(1 - .28 * u, .3, 2); e = u * u + v * v; f = height * np.clip(1 - e, 0, 1) ** power
        if crease: f = f - crease * np.exp(-(v / .16) ** 2) * (e < 1) * np.clip(1 - e, 0, 1) ** .3
        on = e < 1
        if base is None: s.h[W] += np.where(on, f, 0)
        elif cut: s.h[W] = np.where(on, base + f, s.h[W])
        else: s.h[W] = np.where(on, np.maximum(s.h[W], base + f), s.h[W])
    def engrave(s, pts, r, depth):
        W, e, _, _ = s.segdist(pts, r, float(np.max(r)) + .2); s.h[W] -= depth * np.clip(1 - e * e, 0, 1)
    def arc_text(s, text, radius, mid, size, height, bevel=.3, track=.35, top=True, base=None):
        """Raised letters on a circle, `mid` the angle of the middle (degrees), size the cap height in mm."""
        up = 6; fpx = int(size / .66 * s.S * 1.0); f = ImageFont.truetype(FONT, fpx); adv = [f.getlength(c) / s.S + track for c in text]; tot = sum(adv)
        im = Image.new('L', (s.w, s.H)); a = -tot / 2
        for c, w in zip(text, adv):
            th = math.radians(mid) + (-1 if top else 1) * (a + (w - track) / 2) / radius; a += w
            if c == ' ': continue
            g = Image.new('L', (int(fpx * 2.2), int(fpx * 2.2))); ImageDraw.Draw(g).text((g.width / 2, g.height / 2 + size * s.S / 2), c, font=f, fill=255, anchor='ms')
            deg = math.degrees(th) - 90 if top else math.degrees(th) + 90
            g = g.rotate(deg, Image.BICUBIC); x, y = s.px((radius * math.cos(th), radius * math.sin(th)))
            box = (int(round(x - g.width / 2)), int(round(y - g.height / 2))); im.paste(255, box, g)
        m = np.asarray(im) > 127; s.raised(m, height, bevel, 'add' if base is None else 'max', base); return m

circle = lambda cx, cy, r, n=360, a0=0, a1=360: [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def bez(*p, n=40):
    """A smooth line through the points (Catmull-Rom)."""
    p = [np.array(q, float) for q in p]; q = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
    for i in range(1, len(q) - 2):
        for k in range(n):
            t = k / n; out.append(.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t * t + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3))
    return [tuple(x) for x in out] + [tuple(p[-1])]

R, FIELD, RIM = 23., 2.0, 3.5          # mm: radius, field, rim
LOOP = (0, R + 2.4, 4.3, 2.3)           # x, y, outer, hole

def blank(S, level, name):
    """The disc, its loop and the border that tells the level: beads, rope, or a wreath of leaves."""
    s = Relief(S, -25.5, 25.5, -25.5, 32); r = np.hypot(s.X, s.Y); lx, ly, lo, li = LOOP; q = np.hypot(s.X - lx, s.Y - ly)
    neck = s.mask([(-5.2, R - 1.6), (5.2, R - 1.6), (3.2, R + 2.2), (-3.2, R + 2.2)])
    body = (r < R) | (q < lo) | neck; body &= ~(q < li); s.body = body
    s.h = np.where(body, FIELD + .45 * np.clip(1 - (r / 19.) ** 2, 0, 1), 0).astype(np.float32)
    lp = body & (r > R - .4); d = edt(lp | (r <= R - .4)) / S
    torus = np.sqrt(np.clip(1 - ((q - (lo + li) / 2) / ((lo - li) / 2)) ** 2, 0, 1)); s.h = np.where(lp, np.maximum(2.0, 2.0 + 1.5 * torus), s.h)
    e = (r - (R - .95)) / .95; s.h = np.where(np.abs(e) < 1, np.maximum(s.h, 2.6 + (RIM - 2.6) * np.sqrt(np.clip(1 - e * e, 0, 1))), s.h)
    edge = np.clip((edt(body) / S) / .5, 0, 1); s.h = np.where(body, s.h - .55 * (1 - np.sqrt(np.clip(1 - (1 - edge) ** 2, 0, 1))), 0)
    rb = R - 2.75
    if level == 'bronze':
        n = 96
        for i in range(n): a = 2 * math.pi * i / n; s.blob(rb * math.cos(a), rb * math.sin(a), .56, .56, 0, .95, FIELD)
    elif level == 'silver':
        n = 84; al = np.arctan2(s.Y, s.X); e = (r - rb) / .85; ph = (al * n / (2 * math.pi) + e * .42) % 1 - .5
        s.h = np.where(np.abs(e) < 1, np.maximum(s.h, FIELD + 1.15 * np.sqrt(np.clip(1 - e * e, 0, 1)) * np.sqrt(np.clip(1 - (1.75 * ph) ** 2, 0.05, 1))), s.h)
    else:
        n = 46
        s.stroke(circle(0, 0, rb, 500), .22, .5, FIELD)
        for i in range(n):
            t = (i + .5) / n; a = math.radians(-90 + 180 * t)
            for sg in (1, -1):
                ang = a if sg > 0 else math.pi - a; tan = ang + sg * math.pi / 2
                for sd in (1, -1):
                    rr = rb + sd * .52; s.blob(rr * math.cos(ang), rr * math.sin(ang), 1.05, .47, tan - sg * sd * .5, .98, FIELD, crease=.22)
        for a in (-90,): s.blob(0, -rb, 1.3, .7, 0, 1.2, FIELD, cut=True)
    s.r = r; s.inner = R - 4.0; s.level = level; s.name = name; return s

METAL = {  # bright metal, its dark skin, how much of it, and the dust or green that sits lowest
  'bronze': dict(hi=(.90, .60, .36), mid=(.52, .29, .15), lo=(.085, .055, .035), crud=(.20, .36, .30), crudn=.55, dark=1.0, rough=(.20, .46)),
  'silver': dict(hi=(.96, .94, .90), mid=(.60, .58, .56), lo=(.07, .065, .07), crud=(.10, .09, .085), crudn=.45, dark=1.0, rough=(.17, .42)),
  'gold':   dict(hi=(1.0, .76, .33), mid=(.86, .55, .19), lo=(.20, .095, .035), crud=(.16, .09, .045), crudn=.50, dark=.8, rough=(.15, .38)),
}
def finish(s, seed):
    """Wear where a medal gets it: high places rubbed bright, hollows dark, a few knocks on the rim, fine scratches. An old medal, looked after."""
    S = s.S; rng = np.random.default_rng(seed); h = blur(s.h, .03 * S); body = s.body; m = METAL[s.level]
    # knocks, on the rim and the outer border
    for _ in range(9):
        a = rng.uniform(0, 2 * math.pi); rr = R - rng.uniform(.05, .9); x, y = rr * math.cos(a), rr * math.sin(a); k = rng.uniform(.25, .6)
        W = s.win([x], [y], k); d2 = ((s.X[W] - x) ** 2 + (s.Y[W] - y) ** 2) / k ** 2; h[W] -= .22 * k * np.clip(1 - d2, 0, 1)
    h = np.where(body, np.maximum(h, 1.2), 0)
    hb = np.where(body, h, FIELD)
    cav = np.clip((blur(hb, .28 * S) - hb) / .16, -1.5, 2) * .6 + np.clip((blur(hb, .95 * S) - hb) / .42, -1.5, 2) * .6
    pat = noise(h.shape, 3.1 * S, rng, 4) * .30
    dark = smooth((cav + .42 + pat * .7) / 1.0) * m['dark']; rub = smooth((-cav - .05 + pat * .35) / .75)
    crud = smooth((cav + pat * 1.3 - .62) / .45) * m['crudn'] * smooth((noise(h.shape, 1.1 * S, rng, 3) + .55) / 1.0)
    c = lambda k: np.array(m[k], np.float32)
    col = c('mid')[None, None] * (1 - rub[..., None]) + c('hi')[None, None] * rub[..., None]; col = col * (1 - dark[..., None]) + c('lo')[None, None] * dark[..., None]
    col = col * (1 - crud[..., None]) + c('crud')[None, None] * crud[..., None]
    ro = m['rough'][1] + (m['rough'][0] - m['rough'][1]) * rub + .15 * dark + .03 * pat; ro = np.clip(ro + .3 * crud, .1, .9)
    met = np.clip(1 - crud * 1.0, 0, 1)
    # fine scratches and the grain of a casting, felt only by the light
    bump = noise(h.shape, .10 * S, rng, 2) * .0035 + noise(h.shape, .8 * S, rng, 2) * .006
    im = Image.new('L', (s.w, s.H)); d = ImageDraw.Draw(im)
    for _ in range(150):
        x, y = rng.uniform(-R, R, 2); a = rng.uniform(0, math.pi); l = rng.exponential(2.2) + .4; q = bez((x, y), (x + l * .5 * math.cos(a) + rng.uniform(-.15, .15), y + l * .5 * math.sin(a)), (x + l * math.cos(a), y + l * math.sin(a)), n=6)
        d.line([s.px(k) for k in q], fill=int(rng.uniform(60, 220)), width=max(1, int(.035 * S)))
    scr = blur(np.asarray(im, np.float32) / 255, .02 * S); bump -= scr * .012 * (1 - .6 * dark); ro = np.clip(ro - .05 * scr, .1, .9)
    mat = np.dstack([col, ro, met]).astype(np.float32)
    return h.astype(np.float32), bump.astype(np.float32), mat

def render(h, bump, mat, S, out_w, out_h, ox=0, oy=0, sc=1., tilt=.0, spp=64, depth=4, seed=1):
    h = np.ascontiguousarray(h * S, np.float32); bump = np.ascontiguousarray(bump * S, np.float32); mat = np.ascontiguousarray(mat, np.float32); o = np.empty((out_h, out_w, 3), np.float32); f = ctypes.c_float
    lib.render(P(h), P(bump), P(mat), h.shape[1], h.shape[0], P(o), out_w, out_h, f(ox), f(oy), f(sc), f(tilt), spp, depth, seed); return o

def tone(x, ex=1.):
    x = np.maximum(x * ex, 0); a, b, c, d, e = 2.51, .03, 2.43, .59, .14; y = np.clip(x * .62 * (a * x * .62 + b) / (x * .62 * (c * x * .62 + d) + e), 0, 1)
    return (np.where(y < .0031308, 12.92 * y, 1.055 * y ** (1 / 2.4) - .055) * 255 + .5).astype(np.uint8)
