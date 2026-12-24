"""Colour for a grey generated shape, from its look sheet (system python: numpy + Pillow; run by build_barrow_troll_colab.py and the villager's).

    python -I colour_project.py HI.npz SHEET.png OUT.npy --front x0,y0,x1,y1 --side x0,y0,x1,y1 --back x0,y0,x1,y1 --height 2.6
        --detail troll-skin,moss,bone --fallback r,g,b [--tile 0.45] [--detail-k 0.9] [--out-extra EXTRA.npz]

HI.npz holds `co` (n,3 metres, Z up, facing -Y, feet on Z=0, centred) and `tri`. Every vertex takes the colour of the sheet where the sheet's
front, right-side and back panels (fitted to the figure's silhouette: top of head and soles to Z 2.6 and 0) see it, weighted by how squarely the
vertex's normal faces each panel; a vertex no panel sees takes --fallback. The sheet's ink is blurred away first (a colour wash, not hatching).
The painted swatches then give the detail: tri-planar, their brightness variation multiplied on (moss where the sheet is green, bone where it is
pale, troll-skin elsewhere). The caller pulls the baked atlas to the spec's colours afterwards (pal_pull.py).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SW = os.path.normpath(os.path.join(HERE, "..", "..", "..", "docs", "art", "swatches"))


def box(s):
    return tuple(int(x) for x in s.split(","))


def vnormals(co, tri):
    n = np.zeros_like(co)
    a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
    fn = np.cross(b - a, c - a)
    for k in range(3):
        np.add.at(n, tri[:, k], fn)
    l = np.linalg.norm(n, axis=1, keepdims=True)
    return n / np.maximum(l, 1e-12)


def panel(sheet, bx, blur, erode=0):
    """The figure's colours in a sheet box: a blurred RGB array, a mask of where the figure is, and the figure's pixel bbox."""
    im = sheet.crop(bx).convert("RGB")
    a0 = np.asarray(im, np.float32) / 255
    paper = np.array([a0[3, 3], a0[3, -3], a0[-3, 3], a0[-3, -3]]).mean(0)
    mask = np.abs(a0 - paper).sum(2) > 0.22
    # paper-coloured pixels inside the body (highlights) count as body: close the mask
    from PIL import ImageChops
    m_im = Image.fromarray((mask * 255).astype(np.uint8))
    m_im = m_im.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))
    mask = np.asarray(m_im) > 127
    if erode:
        mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * erode + 1))) > 127
    rows = np.where(mask.sum(1) >= 10)[0]
    cols = np.where(mask.sum(0) >= 10)[0]
    bb = (cols[0], rows[0], cols[-1], rows[-1])
    # blur only over the figure: fill the paper with the nearest figure colour first would be best; a masked blur does it
    w = mask.astype(np.float32)
    num = np.zeros_like(a0)
    for k in range(3):
        ch = Image.fromarray((a0[..., k] * w * 255).astype(np.uint8))
        num[..., k] = np.asarray(ch.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255
    den = np.asarray(Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255
    rgb = num / np.maximum(den[..., None], 1e-3)
    return rgb, mask & (den > 0.35), bb


def head_centre(mask, bb, frac):
    """The figure's x centre taken from the rows between two fractions of its height (a staff or a satchel off to one side moves the bbox, not the head)."""
    x0, y0, x1, y1 = bb
    r0, r1 = int(y0 + (y1 - y0) * frac[0]), int(y0 + (y1 - y0) * frac[1])
    cols = np.where(mask[r0:r1].any(0))[0]
    return (cols[0] + cols[-1]) / 2


def sample(rgb, mask, u, v):
    """Nearest sample of rgb at pixel coordinates (u, v); returns (colours, inside-the-figure flags)."""
    h, w = mask.shape
    iu = np.clip(np.round(u).astype(int), 0, w - 1)
    iv = np.clip(np.round(v).astype(int), 0, h - 1)
    ok = (u >= 0) & (u < w) & (v >= 0) & (v < h) & mask[iv, iu]
    return rgb[iv, iu], ok


def swatch_rel(name):
    im = np.asarray(Image.open(os.path.join(SW, name + ".png")).convert("RGB"), np.float32) / 255
    lum = im @ np.array([0.3, 0.55, 0.15], np.float32)
    return lum / lum.mean()


def triplanar(rel, p, n, tile):
    h, w = rel.shape
    out = np.zeros(len(p), np.float32)
    wt = np.abs(n) ** 4
    wt /= wt.sum(1, keepdims=True) + 1e-9
    for ax, (a, b) in enumerate(((1, 2), (0, 2), (0, 1))):          # the plane across axis `ax`
        iu = ((p[:, a] / tile) % 1.0 * w).astype(int) % w
        iv = ((p[:, b] / tile) % 1.0 * h).astype(int) % h
        out += wt[:, ax] * rel[iv, iu]
    return out


def main():
    a = sys.argv[1:]
    hi, sheet_p, out = a[0], a[1], a[2]

    def opt(n, d=None):
        return a[a.index(n) + 1] if n in a else d
    H = float(opt("--height", "2.6"))
    d = np.load(hi)
    co, tri = d["co"], d["tri"]
    n = vnormals(co, tri)
    sheet = Image.open(sheet_p)
    fb, sb, bb_ = box(opt("--front")), box(opt("--side")), box(opt("--back"))
    blur = float(opt("--blur", "3.0"))
    fallback = np.array([float(x) for x in opt("--fallback", "0.6,0.5,0.33").split(",")], np.float32)
    col = np.zeros((len(co), 3), np.float32)
    wsum = np.zeros(len(co), np.float32)
    P = {}
    for nm, bx in (("front", fb), ("side", sb), ("back", bb_)):
        P[nm] = panel(sheet, bx, blur, int(opt("--erode", "0")))
    align_on = "--align" in a
    aligned = {}

    def align(nm):
        """Fit the panel to the figure by its silhouette: the (scale, x centre, sole row) whose projection of the mesh best overlaps the sheet's figure."""
        rgb, mask, (x0, y0, x1, y1) = P[nm]
        s0 = (y1 - y0) / H
        sub = co[:: max(1, len(co) // 60000)]
        u_ax = {"front": (0, 1.0), "back": (0, -1.0), "side": (1, -1.0)}[nm]
        h, w = mask.shape
        mk = mask.astype(np.float32)
        best = (-1, s0, (x0 + x1) / 2, y1)
        def score(sc_, xc_, yb_):
            u = np.round(xc_ + u_ax[1] * sub[:, u_ax[0]] * sc_).astype(int)
            v = np.round(yb_ - sub[:, 2] * sc_).astype(int)
            ok = (u >= 0) & (u < w) & (v >= 0) & (v < h)
            g = np.zeros((h, w), np.float32)
            g[v[ok], u[ok]] = 1
            g = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7)), np.float32) / 255
            inter = (g * mk).sum()
            return inter / max(g.sum() + mk.sum() - inter, 1.0)
        for sc_ in s0 * np.array([0.94, 0.97, 1.0, 1.03, 1.06]):
            for dx in range(-40, 41, 4):
                for dy in range(-20, 21, 4):
                    r = score(sc_, (x0 + x1) / 2 + dx, y1 + dy)
                    if r > best[0]:
                        best = (r, sc_, (x0 + x1) / 2 + dx, y1 + dy)
        r0, sc0, xc0, yb0 = best
        for sc_ in sc0 * np.array([0.99, 0.995, 1.0, 1.005, 1.01]):
            for dx in range(-4, 5, 1):
                for dy in range(-4, 5, 1):
                    r = score(sc_, xc0 + dx, yb0 + dy)
                    if r > best[0]:
                        best = (r, sc_, xc0 + dx, yb0 + dy)
        print("ALIGN", nm, "IoU %.3f" % best[0], "scale x%.3f" % (best[1] / s0))
        return best[1], best[2], best[3]

    xr = opt("--xrows")                            # e.g. 0.02,0.12: centre the front and back panels on the head
    xrows = tuple(float(x) for x in xr.split(",")) if xr else None
    def fit(nm):
        if align_on:
            if nm not in aligned:
                aligned[nm] = align(nm)
            return aligned[nm]
        rgb, mask, (x0, y0, x1, y1) = P[nm]
        s = (y1 - y0) / H                          # pixels per metre, the figure's height
        xc = head_centre(mask, (x0, y0, x1, y1), xrows) if (xrows and nm != "side") else (x0 + x1) / 2
        return s, xc, y1                           # centre column and the soles' row
    # facing weights: front looks at -Y, back at +Y, the side panel at the figure's right side (-X; the left side is its mirror)
    pw = float(opt("--power", "2"))
    wf = np.clip(-n[:, 1], 0, 1) ** pw
    wb = np.clip(n[:, 1], 0, 1) ** pw
    ws = np.clip(np.abs(n[:, 0]), 0, 1) ** pw
    for nm, wgt in (("front", wf), ("back", wb), ("side", ws)):
        rgb, mask, _ = P[nm]
        s, xc, yb = fit(nm)
        if nm == "front":
            u = xc + co[:, 0] * s                  # viewer's right = +X
        elif nm == "back":
            u = xc - co[:, 0] * s                  # viewer's right = -X
        else:
            u = xc - co[:, 1] * s                  # viewer's right = -Y (forward)
        v = yb - co[:, 2] * s
        c, ok = sample(rgb, mask, u, v)
        wt = np.where(ok, wgt, 0.0).astype(np.float32)
        col += c * wt[:, None]
        wsum += wt
    seen = wsum > 1e-3
    col[seen] /= wsum[seen, None]
    col[~seen] = fallback
    # holes: a vertex no panel saw takes the mean of its neighbours' colours (a few passes through the triangle edges)
    for _ in range(6):
        if seen.all():
            break
        acc = np.zeros_like(col)
        cnt = np.zeros(len(co), np.float32)
        for i, j in ((0, 1), (1, 2), (2, 0)):
            for x, y in ((tri[:, i], tri[:, j]), (tri[:, j], tri[:, i])):
                m = seen[y]
                np.add.at(acc, x[m], col[y[m]])
                np.add.at(cnt, x[m], 1.0)
        fill = (~seen) & (cnt > 0)
        col[fill] = acc[fill] / cnt[fill, None]
        seen = seen | fill
    sharp = opt("--sharp")                         # z0,z1,halfwidth,blur: the face, from a lightly blurred front panel (its eyes, brows and mouth stay)
    fw = np.zeros(len(co), np.float32)
    if sharp:
        z0_, z1_, hw_, bl_ = (float(x) for x in sharp.split(","))
        rgb2, mask2, _ = panel(sheet, fb, bl_)
        s_, xc_, yb_ = fit("front")
        c2, ok2 = sample(rgb2, mask2, xc_ + co[:, 0] * s_, yb_ - co[:, 2] * s_)
        fw = (np.clip(np.minimum(co[:, 2] - z0_, z1_ - co[:, 2]) / 0.02, 0, 1) * np.clip((hw_ - np.abs(co[:, 0])) / 0.02, 0, 1)
              * np.clip(-n[:, 1] * 1.5, 0, 1) * ok2).astype(np.float32)
        col = col * (1 - fw[:, None]) + c2 * fw[:, None]
        np.save(out.replace(".npy", "-face.npy"), fw)
    # the swatches' detail
    names = opt("--detail", "troll-skin,moss,bone").split(",")
    if opt("--detail-mode") == "cloth":            # a person: cloth everywhere (names[0]), leather (names[1]) where it is dark and brown, none on skin/face
        tile = float(opt("--tile", "0.45")); kk = float(opt("--detail-k", "0.5"))
        rel = [swatch_rel(x) for x in names]
        d0, d1 = triplanar(rel[0], co, n, tile), triplanar(rel[1], co, n, tile)
        lum = col @ np.array([0.3, 0.55, 0.15], np.float32)
        leather = np.clip((0.42 - lum) * 5, 0, 1) * np.clip((col[:, 0] - col[:, 2]) * 6, 0, 1)
        dsel = d0 * (1 - leather) + d1 * leather
        nof = 1.0 - fw
        col = np.clip(col * (1 + kk * (dsel - 1) * nof)[:, None], 0, 1)
        np.save(out, col.astype(np.float32)); print("COLOUR_PROJECT cloth", len(co), col.mean(0).round(3)); return
    tile = float(opt("--tile", "0.45"))
    k = float(opt("--detail-k", "0.9"))
    rel = [swatch_rel(x) for x in names]
    det = [triplanar(r, co, n, tile) for r in rel]
    green = np.clip((col[:, 1] - col[:, 0]) * 8 + 0.2, 0, 1)         # greener than red: moss
    lum = col @ np.array([0.3, 0.55, 0.15], np.float32)
    pale = np.clip((lum - 0.62) * 6, 0, 1)                            # pale: roots / bone
    dsel = det[0] * (1 - green) + det[1] * green if len(det) > 1 else det[0]
    if len(det) > 2:
        dsel = dsel * (1 - pale) + det[2] * pale
    col = np.clip(col * (1 + k * (dsel - 1))[:, None], 0, 1)
    np.save(out, col.astype(np.float32))
    if "--moss" in a:                                   # a moss weight per vertex: shoulders, upper back, tops of the arms, crown (Troll spec)
        z, x = co[:, 2], co[:, 0]
        sh = np.clip((z - 1.15) / 0.7, 0, 1)
        top = np.clip(n[:, 2] * 1.3 + 0.1, 0, 1)
        back = np.clip(n[:, 1] * 1.5 + 0.2, 0, 1)
        arm = (np.abs(x) > 0.45).astype(np.float32)
        amt = sh * np.maximum(top, back) * (0.7 + 0.3 * arm)
        hamt = np.where((n[:, 1] > 0.0) & (n[:, 2] > 0.2), np.clip(n[:, 2] * 1.1 + n[:, 1] * 0.8 - 0.2, 0, 1) * 0.9, 0.0)    # the head: crown and back of the skull only
        th = np.clip((z - 2.0) / 0.2, 0, 1)
        amt = amt * (1 - th) + hamt * th
        nz = 0.5 + 0.17 * (np.sin(9.0 * co[:, 0] + 4.0 * co[:, 2]) + np.sin(13.0 * co[:, 1] - 6.0 * co[:, 0]) + np.sin(7.0 * co[:, 2] + 3.0 * co[:, 1]))
        moss = np.clip((amt - 0.20) * 1.9 + (nz - 0.5) * 1.6, 0, 1)
        moss = np.where((z > 1.9) & (n[:, 1] < -0.15) & (n[:, 2] < 0.6), 0.0, moss)       # none on the face, neck or the front of the chest's top
        np.save(out.replace(".npy", "-moss.npy"), moss.astype(np.float32))
    print("COLOUR_PROJECT", len(co), "verts, seen by a panel:", int((wsum > 1e-3).sum()), "mean", col.mean(0).round(3))


if __name__ == "__main__":
    main()
