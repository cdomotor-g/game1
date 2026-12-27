#!/usr/bin/env python3
"""The library's picture books on paper: four PDFs a book, in docs/world/books/<art>/print/.

    <name>-booklet.pdf             A5 booklet: A4 sheets on both sides, folded once, in folding order
    <name>-pages.pdf               one A4 sheet a page, in reading order, for a printer that does one side
    ...-old-paper.pdf              the same two on the drawn parchment, which takes a lot more ink

Every word and its place comes from the reader itself (tools/printbook-words.mjs), and is real
text in the book's own lettering. The pictures are docs/world/books/<art>/ink/NN.webp: the drawing
and its faint colour with no paper under it, at twice the reader's size. A new book needs only
its data and its ink pictures. The last sheet of each PDF is for the grown-up: how to fold it,
and the book's "Go deeper" notes.

    python3 tools/build-printbook.py [book id ...]

Needs node, and Python with reportlab, Pillow, numpy, fonttools and brotli.
"""
import io, json, math, os, random, re, subprocess, sys, tempfile
from html import unescape
import numpy as np
from PIL import Image
from fontTools.ttLib import TTFont as Woff
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BOOKS = os.path.join(ROOT, 'docs/world/books')
INK, RED = (0x3a / 255, 0x24 / 255, 0x14 / 255), (0x86 / 255, 0x34 / 255, 0x22 / 255)
HAND, CAPS = 'Fondamento', 'UncialAntiqua'
EDGE = 7 * mm          # nothing nearer the edge of the sheet: home printers cannot reach the last 4 to 6 mm
W4, H4 = A4            # upright


def fonts():
    for name, f in ((HAND, 'fondamento-400'), (CAPS, 'uncial-antiqua-400')):
        w = Woff(os.path.join(BOOKS, 'fonts', f + '.woff2')); w.flavor = None
        t = tempfile.NamedTemporaryFile(suffix='.ttf', delete=False); w.save(t.name); t.close()
        pdfmetrics.registerFont(TTFont(name, t.name)); os.unlink(t.name)


# ------------------------------------------------------------ the paper

def noise(w, h, cell, rng):
    g = rng.random((h // cell + 3, w // cell + 3)).astype('f4')
    im = Image.fromarray((g * 255).astype('u1')).resize((w + 2 * cell, h + 2 * cell), Image.BICUBIC).crop((cell, cell, cell + w, cell + h))
    return np.asarray(im, 'f4') / 255 - .5


def parchment(w, h, seed):
    """Old parchment with a worn edge: its colour, and how much of it there is at each point."""
    rng = np.random.default_rng(seed)
    n = noise(w, h, 420, rng) + noise(w, h, 170, rng) * .7 + noise(w, h, 60, rng) * .35 + noise(w, h, 18, rng) * .16 + noise(w, h, 3, rng) * .08
    y, x = np.mgrid[0:h, 0:w].astype('f4')
    e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) + noise(w, h, 90, rng) * 26 + noise(w, h, 28, rng) * 14 + noise(w, h, 8, rng) * 7
    t = np.clip(.16 + n * .3, 0, 1) + np.exp(-np.clip(e, 0, None) / 46) * .62 + np.exp(-np.clip(e, 0, None) / 9) * .5
    base, dark = np.array([232, 214, 174], 'f4'), np.array([176, 134, 80], 'f4')
    return base + (dark - base) * np.clip(t, 0, 1.35)[..., None], np.clip((e - 5) * .35, 0, 1)[..., None]


def picture(book, n, old):
    """One page's picture as a JPEG in memory: on white, or on its own sheet of parchment."""
    im = Image.open(os.path.join(BOOKS, book['art'], 'ink', f'{n + 1:02d}.webp')).convert('RGB')
    if old:
        w, h = book['w'], book['h']; paper, there = parchment(w, h, 21 + n); size = (w * 3 // 2, h * 3 // 2)
        big = lambda a, k: np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype('u1').squeeze()).resize(size, Image.BICUBIC), 'f4').reshape(size[1], size[0], k) / 255
        ink = np.asarray(im.resize(size, Image.LANCZOS), 'f4') / 255; al = big(there, 1)
        im = Image.fromarray((np.clip(big(paper / 255, 3) * ink * al + 1 - al, 0, 1) * 255).astype('u1'))
    out = io.BytesIO(); im.save(out, 'JPEG', quality=76, optimize=True); out.seek(0)
    return ImageReader(out)


# ------------------------------------------------------------ one page of the book

LINE = re.compile(r'<text x="([-\d.]+)" y="([-\d.]+)" font-size="([\d.]+)"( text-anchor="middle")? class="([^"]*)">(.*?)</text>')


def frame(c, w, h, seed):
    """A line drawn round the page by hand, so that the drawing has somewhere to stop on white paper."""
    rng = random.Random(seed); m = 7; path = c.beginPath(); corners = [(m, m), (w - m, m), (w - m, h - m), (m, h - m), (m, m)]; pts = []
    for (x0, y0), (x1, y1) in zip(corners, corners[1:]):
        k = max(4, round(math.hypot(x1 - x0, y1 - y0) / 70))
        pts += [(x0 + (x1 - x0) * i / k + rng.uniform(-1.6, 1.6), y0 + (y1 - y0) * i / k + rng.uniform(-1.6, 1.6)) for i in range(k)]
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    at = mid(pts[-1], pts[0]); path.moveTo(*at)
    for i, p in enumerate(pts):
        to = mid(p, pts[(i + 1) % len(pts)])
        path.curveTo(at[0] + (p[0] - at[0]) * 2 / 3, at[1] + (p[1] - at[1]) * 2 / 3, to[0] + (p[0] - to[0]) * 2 / 3, to[1] + (p[1] - to[1]) * 2 / 3, *to); at = to
    path.close(); return path


def page(c, book, n, x, y, high, pics, old):
    """Page n of the book (from 0) with its foot at x, y, `high` tall. Its width comes back."""
    w, h = book['w'], book['h']; s = high / h
    c.saveState(); c.translate(x, y); c.scale(s, s)
    edge = None if old else frame(c, w, h, n)
    c.saveState()
    if edge: c.clipPath(edge, stroke=0, fill=0)
    c.drawImage(pics[n], 0, 0, w, h); c.restoreState()
    if edge: c.setStrokeColorRGB(*INK); c.setLineWidth(2.4); c.drawPath(edge, stroke=1, fill=0)
    for tx, ty, size, mid, how, words in LINE.findall(book['pages'][n]['svg']):
        say(c, unescape(words), float(tx), h - float(ty), float(size), 'lb-u' in how, 'lb-red' in how, bool(mid))
    c.restoreState()
    return w * s


def say(c, words, x, y, size, caps=False, red=False, mid=False, bold=.7):
    font, ink = CAPS if caps else HAND, RED if red else INK
    if mid: x -= pdfmetrics.stringWidth(words, font, size) / 2
    c.setFillColorRGB(*ink); c.setStrokeColorRGB(*ink); t = c.beginText(x, y); t.setFont(font, size)
    if not caps and bold: c.setLineWidth(bold); t.setTextRenderMode(2)
    t.textOut(words); t.setTextRenderMode(0); c.drawText(t)


def para(c, words, x, y, wide, size, lead=1.3):
    line = ''
    for w in words.split() + [None]:
        if w is not None and pdfmetrics.stringWidth(f'{line} {w}'.strip(), HAND, size) <= wide: line = f'{line} {w}'.strip(); continue
        say(c, line, x, y, size, bold=.12); y -= size * lead; line = w
    return y


# ------------------------------------------------------------ the sheet for the grown-up

def folding(c, x, y):
    """Three small drawings: the pile, the fold, the booklet."""
    c.saveState(); c.translate(x, y); c.setStrokeColorRGB(*INK); c.setFillColorRGB(1, 1, 1); c.setLineWidth(.9); c.setLineJoin(1); c.setLineCap(1)
    def shape(*pts):
        p = c.beginPath(); p.moveTo(*pts[0]); [p.lineTo(*q) for q in pts[1:]]; p.close(); c.drawPath(p, stroke=1, fill=1)
    for k in range(4): c.rect(6 - k * 2, 6 - k * 2, 84, 59, fill=1)
    c.setDash(3, 2.4); c.line(42, 0, 42, 59); c.setDash()
    for k in range(3): shape((126 - k * 2, 4 + k * 2), (164, -4 + k * 2), (164, 55 + k * 2), (126 - k * 2, 63 + k * 2))
    shape((164, -4), (206, 8), (206, 66), (164, 55))
    for k in range(3): c.rect(248 + k * 2, 0 - k * 1.5, 42, 59, fill=1)
    c.rect(248, 0, 42, 59, fill=1)
    for q in (16, 43): c.setLineWidth(1.8); c.line(248.6, q, 248.6, q + 8)
    for a in (103, 223): c.setLineWidth(.9); c.line(a, 30, a + 14, 30); c.line(a + 14, 30, a + 10, 33); c.line(a + 14, 30, a + 10, 27)
    c.restoreState()


def aloud(c, book, x, y, wide, size):
    say(c, 'For whoever is reading aloud', x, y, size * 1.45, caps=True, red=True); y -= size * 2.1
    y = para(c, 'A little more about some of the pages, if anybody asks.', x, y, wide, size) - size * .8
    for n, p in enumerate(book['pages']):
        if not p['more']: continue
        say(c, f"{p['more']['title']} (page {n + 1})", x, y, size * 1.12, caps=True); y -= size * 1.5
        y = para(c, p['more']['text'], x, y, wide, size) - size * .9
    return para(c, book['retold'], x, y - size * .3, wide, size * .85)


def how(c, n, x, y, wide, size):
    say(c, 'How to make the booklet', x, y, size * 1.45, caps=True, red=True); y -= size * 2.1
    for k, words in enumerate((
            f'Print pages 1 to {n // 2} on both sides of {n // 4} sheets of A4, and choose “flip on short edge”.',
            'Choose “actual size” or “100%”. “Fit to page” works too, a little smaller.',
            f'Stack them with pages {n // 2} and {n // 2 + 1} on top and the cover underneath, facing down.',
            'Fold the pile in half down the middle, all together.',
            'Staple it twice along the fold, or tie it with thread or wool.'), 1):
        say(c, f'{k}.', x, y, size, red=True); y = para(c, words, x + size * 1.5, y, wide - size * 1.5, size) - size * .45
    y -= 74; folding(c, x + 4, y); y -= size * 2.2
    return para(c, 'If the backs come out upside down, choose “flip on long edge” and print again. This sheet is not part of the booklet.', x, y, wide, size)


# ------------------------------------------------------------ the two books

def begin(path, book, what, size, short):
    c = Canvas(path, pagesize=size, invariant=1, pageCompression=1)
    c.setTitle(f"{book['name']}: {book['sub']}{what}"); c.setSubject(book['retold']); c.setAuthor('The castle library'); c.setKeywords(f"words-{book['stamp']}"); c.setCreator('tools/build-printbook.py')
    c.setViewerPreference('PrintScaling', 'None')
    if short: c.setViewerPreference('Duplex', 'DuplexFlipShortEdge')
    return c


def order(pages):
    """Which two pages go side by side on each side of each sheet, left then right, counted from 1."""
    out = []
    for k in range(0, pages // 2, 2): out += [(pages - k, k + 1), (k + 2, pages - k - 1)]
    return out


def booklet(path, book, pics, old):
    n = len(book['pages']); full = (n + 3) // 4 * 4; high = W4 - 2 * EDGE; c = begin(path, book, ' (booklet to fold)', (H4, W4), True); half = H4 / 2
    for left, right in order(full):
        for side, p in ((0, left), (1, right)):
            if p > n: continue                          # a blank at the back, when the book is not a multiple of four
            w = high * book['w'] / book['h']; spare = half - w
            page(c, book, p - 1, spare * .44 if side == 0 else half + spare * .56, EDGE, high, pics, old)   # a little nearer the outside: the fold takes some
        c.showPage()
    how(c, full, 14 * mm, W4 - 22 * mm, half - 28 * mm, 12.5); aloud(c, book, half + 14 * mm, W4 - 22 * mm, half - 28 * mm, 12.5); c.showPage(); c.save()


def upright(path, book, pics, old):
    c = begin(path, book, ' (one page a sheet)', A4, False); high = H4 - 2 * EDGE
    for n in range(len(book['pages'])):
        page(c, book, n, (W4 - high * book['w'] / book['h']) / 2, EDGE, high, pics, old); c.showPage()
    aloud(c, book, 24 * mm, H4 - 34 * mm, W4 - 48 * mm, 16); c.showPage(); c.save()


def main():
    books = json.loads(subprocess.run(['node', os.path.join(ROOT, 'tools/printbook-words.mjs')], check=True, capture_output=True).stdout); fonts()
    for b in books:
        if sys.argv[1:] and b['id'] not in sys.argv[1:]: continue
        os.makedirs(os.path.join(BOOKS, b['art'], 'print'), exist_ok=True)
        for old in (False, True):
            pics = [picture(b, n, old) for n in range(len(b['pages']))]
            for make, kind in ((booklet, 'booklet'), (upright, 'pages')):
                f = os.path.join(BOOKS, b['files'][kind + ('Old' if old else '')]); make(f, b, pics, old); print(f"{os.path.relpath(f, ROOT)}  {os.path.getsize(f) / 1048576:.1f} MB")


if __name__ == '__main__': main()
