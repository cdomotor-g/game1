/*
 * game1 library - picture books you can read (P-123, PROPOSED; in
 * every new 3D game that has the castle, unless ?books=off: `books: true` on the table).
 * Every word is in data/library.json; the pages are docs/world/books/<art>/NN.webp,
 * drawn without their words, which are set over them here so that they stay
 * sharp, can be put right, and can be read aloud by a screen reader.
 *
 * Reading is free: never a quiz and never a gate. This file makes no move itself.
 * It tells the page when a book has been read to its last page, and the page makes
 * the move (`castle {do:'read', book}`, docs/js/keep.js).
 *
 *   Library.on(spec)            whether a new game is set with the books
 *   Library.furnish(C)          the castle's data with the books' spots in it (C itself is not touched)
 *   Library.pageSvg(book, n)    the words of page n, as an SVG the size of the picture
 *   Library.lectern(THREE, at)  the stand and the open book, for docs/js/castle.js
 *   Library.prints(b)           the files of a book's printed copies
 *   const reader = Library.mount(D, { base, finished(id), sound });
 *   reader.open('cyclops'); reader.close(); reader.isOpen();
 *
 * While a book is open its keys are its own (arrows, Esc) and reach nothing under it.
 */
(function (global) {
  'use strict';

  const L = () => global.GameData.raw.library;
  const INK = '#3a2414', RED = '#863422', LINE = 1.16;
  const KEEP = 'game1.world.books';
  const esc = (s) => String(s === undefined || s === null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const bookOf = (id) => ((L() && L().books) || []).find((b) => b.id === id) || null;

  /** Whether a new game on this page is set with the books: the switch, or the address (?books=on, ?books=off). */
  function on(spec) {
    const q = new URLSearchParams(global.location.search).get('books');
    return q ? q === 'on' : !!(spec && spec.live);
  }

  /** The castle's data with the books' spots, and the stand's feet in the way, added. */
  const furnish = (C) => (L() ? { ...C, spots: [...C.spots, ...L().spots], blocks: [...C.blocks, ...L().blocks] } : C);

  /* ------------------------------------------------------------ a page's words */

  const capital = (it) => (it.cap || '');
  /** What a page says, as plain sentences in reading order. */
  function pageText(b, p) {
    return p.items.map((it) => {
      const words = `${it.quote ? '“' : ''}${capital(it)}${it.lines.join(' ')}`;
      return it.k === 'say' ? `${it.who}: “${words}”` : words;
    });
  }
  /** The words of one page, in the picture's own pixels. */
  function pageSvg(b, n) {
    const p = b.pages[n], out = [];
    const put = (x, y, size, words, how) => out.push(`<text x="${x}" y="${Math.round(y * 10) / 10}" font-size="${size}"${how.mid ? ' text-anchor="middle"' : ''} class="${how.uncial ? 'lb-u' : 'lb-f'}${how.red ? ' lb-red' : ''}">${esc(words)}</text>`);
    for (const it of p.items) {
      const step = it.size * LINE;
      if (it.k === 'say') {
        const [x0, y0, x1, y1] = it.box, m = it.lines.length, first = (y0 + y1) / 2 - 9 + it.size * 0.32 - (m - 1) * it.size * 0.58;
        it.lines.forEach((w, k) => put((x0 + x1) / 2, first + k * step, it.size, w, { mid: true }));
        continue;
      }
      if (it.cap) {
        if (it.quote) put(34, it.y, it.size, '“', {});
        put(54, it.y + 59, 118, it.cap, { uncial: true, red: true });
      }
      it.lines.forEach((w, k) => put(it.mid ? b.w / 2 : it.cap && k < 2 ? it.x : 66, it.y + k * step, it.size, w, it));
    }
    if (n > 0) put(b.w / 2, 1393, 30, `${n + 1} of ${b.pages.length}`, { mid: true });
    return `<svg viewBox="0 0 ${b.w} ${b.h}" aria-hidden="true" focusable="false">${out.join('')}</svg>`;
  }

  /** A book's printed copies, under docs/world/books/ (tools/build-printbook.py makes them): to fold or a page a sheet, on white or on old paper. */
  function prints(b) {
    const at = `${b.art}/print/${b.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}`;
    return { booklet: `${at}-booklet.pdf`, pages: `${at}-pages.pdf`, bookletOld: `${at}-booklet-old-paper.pdf`, pagesOld: `${at}-pages-old-paper.pdf` };
  }

  /* ------------------------------------------------------------ the reader */

  const css = (base) => [
    `@font-face { font-family: 'Fondamento'; font-weight: 400; font-display: swap; src: url('${base}fonts/fondamento-400.woff2') format('woff2'); }`,
    `@font-face { font-family: 'Uncial Antiqua'; font-weight: 400; font-display: swap; src: url('${base}fonts/uncial-antiqua-400.woff2') format('woff2'); }`,
    '.lb-dim { position: fixed; inset: 0; z-index: 46; display: none; flex-direction: column; align-items: center; background: rgba(28,19,11,.86); padding: 6px max(6px, env(safe-area-inset-right)) max(6px, env(safe-area-inset-bottom)) max(6px, env(safe-area-inset-left)); touch-action: pan-y; }',
    '.lb-dim.on { display: flex; } .lb-stage { flex: 1 1 auto; min-height: 0; width: 100%; display: flex; flex-direction: column; align-items: center; }',
    '.lb-view { flex: 1 1 auto; min-height: 0; width: 100%; overflow: auto; display: flex; }',
    /* the page fills the height there is; on a phone held sideways it keeps a width you can read (--lb-least), and scrolls */
    '.lb-page { --lb-least: 0px; position: relative; margin: auto; flex: none; width: min(100%, max(var(--lb-least), calc((100vh - 76px) * var(--lb-shape)))); width: min(100%, max(var(--lb-least), calc((100dvh - 76px) * var(--lb-shape)))); aspect-ratio: var(--lb-shape); user-select: none; -webkit-user-select: none; cursor: pointer; }',
    '@media (max-height: 560px) { .lb-page { --lb-least: 460px; } }',
    '.lb-page img, .lb-page svg { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }',
    '.lb-page img { -webkit-user-drag: none; }',
    `.lb-page svg text { fill: ${INK}; } .lb-page .lb-f { font-family: 'Fondamento', 'IM Fell English', Georgia, serif; stroke: ${INK}; stroke-width: .7px; } .lb-page .lb-u { font-family: 'Uncial Antiqua', 'Fondamento', Georgia, serif; } .lb-page .lb-red { fill: ${RED}; }`,
    '.lb-page.turn { animation: lb-turn .22s ease-out; } @keyframes lb-turn { from { opacity: .25; transform: translateX(var(--lb-from)); } to { opacity: 1; transform: none; } }',
    '@media (prefers-reduced-motion: reduce) { .lb-page.turn { animation: none; } }',
    '.lb-bar { flex: none; display: flex; gap: 8px; align-items: center; justify-content: center; width: 100%; max-width: 560px; padding-top: 6px; }',
    `.lb-bar button { font: 400 19px/1 'Fondamento', Georgia, serif; min-height: 44px; min-width: 44px; padding: 6px 14px; white-space: nowrap; color: ${INK}; background: #e6d3a8; border: 1px solid #7a5a34; border-radius: 3px; cursor: pointer; }`,
    '.lb-bar button:disabled { opacity: .35; cursor: default; } .lb-bar button:focus-visible { outline: 3px solid #f4c95d; outline-offset: 2px; }',
    '.lb-bar .lb-grow { flex: 1; }',
    `.lb-more { position: absolute; left: 6%; right: 6%; bottom: 7%; padding: 12px 16px; background: #f0e2bd; color: ${INK}; border: 1px solid #7a5a34; box-shadow: 0 3px 10px rgba(28,19,11,.45); font: 400 18px/1.4 'Fondamento', Georgia, serif; cursor: auto; } .lb-more b { font-family: 'Uncial Antiqua', Georgia, serif; font-weight: 400; color: ${RED}; display: block; font-size: 21px; margin-bottom: 4px; }`,
    `.lb-print a { display: block; margin: 8px 0; padding: 9px 12px; color: ${INK}; background: #e6d3a8; border: 1px solid #7a5a34; border-radius: 3px; text-decoration: none; } .lb-print a span { display: block; font-size: 16px; } .lb-print a:focus-visible, .lb-print input:focus-visible { outline: 3px solid #863422; outline-offset: 2px; } .lb-print label { display: flex; gap: 8px; align-items: center; min-height: 44px; cursor: pointer; } .lb-print input { width: 20px; height: 20px; accent-color: ${RED}; }`,
    '.lb-said { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: normal; }',
  ].join('\n');

  function mount(D, page) {
    const doc = global.document, base = page.base || 'books/';
    const style = doc.createElement('style'); style.textContent = css(new URL(base, doc.baseURI).href); doc.head.appendChild(style);
    const dim = doc.createElement('div'); dim.className = 'lb-dim'; doc.body.appendChild(dim);
    const stage = doc.createElement('div'), said = doc.createElement('div'); stage.className = 'lb-stage'; said.className = 'lb-said'; said.setAttribute('aria-live', 'polite'); dim.append(stage, said);
    let book = null, at = 0, more = false, print = false, ended = false, back = null, touch = null;

    const marks = () => { try { return JSON.parse(global.localStorage.getItem(KEEP) || '{}') || {}; } catch (e) { return {}; } };
    function mark(n) { try { const m = marks(); m[book.id] = n; global.localStorage.setItem(KEEP, JSON.stringify(m)); } catch (e) { /* the place is lost with the tab */ } }
    const src = (n) => `${base}${book.art}/${String(n + 1).padStart(2, '0')}.webp`;

    /** The printed copies: which to open. They open in a tab of their own, where every phone and computer can print or save them. */
    function printing(b) {
      const f = prints(b), n = Math.ceil(b.pages.length / 4), to = (k, name, about) => `<a data-print="${k}" href="${esc(base + f[k])}" target="_blank" rel="noopener">${name}<span>${about}</span></a>`;
      return `<div class="lb-more lb-print"><b>Print this story</b>${to('booklet', 'A booklet to fold', `${n} sheets of A4, printed on both sides`)}${to('pages', 'Big pages', 'One page on each sheet, for any printer')}` +
        '<label><input type="checkbox"> On old paper (uses a lot more ink)</label>It opens in a new tab. Print it or save it from there: on a phone, tap Share, then Print.</div>';
    }

    function draw(from) {
      const p = book.pages[at], last = at === book.pages.length - 1;
      stage.innerHTML = '<div class="lb-view"><div class="lb-page"></div></div><div class="lb-bar">' +
        (at ? '<button data-lb="back" title="The page before (left arrow)">Back</button>' : '') +
        (p.more ? `<button data-lb="more" aria-expanded="${more}" title="A little more about this page, for whoever wants it">${more ? 'Less' : 'Go deeper'}</button>` : '') +
        (at === 0 || last ? `<button data-lb="print" aria-expanded="${print}" title="Print this story, to read away from the screen">Print this story</button>` : '') +
        `<span class="lb-grow"></span>` +
        `<button data-lb="close" title="Close the book (Esc). It keeps your place">Close</button>` +
        (last ? '' : `<button data-lb="next" title="The next page (right arrow)">Next</button>`) + '</div>';
      const el = dim.querySelector('.lb-page');
      el.style.setProperty('--lb-shape', String(book.w / book.h));
      el.innerHTML = `<img src="${esc(src(at))}" alt="${esc(p.alt)}" width="${book.w}" height="${book.h}" draggable="false">${pageSvg(book, at)}` +
        (more && p.more ? `<div class="lb-more"><b>${esc(p.more.title)}</b>${esc(p.more.text)}</div>` : '') + (print ? printing(book) : '');
      said.innerHTML = [...pageText(book, p), ...(more && p.more ? [p.more.title, p.more.text] : [])].map((w) => `<p>${esc(w)}</p>`).join('');
      if (from) { el.style.setProperty('--lb-from', from > 0 ? '24px' : '-24px'); el.classList.add('turn'); }
      el.onclick = (e) => { if (e.target.closest('.lb-more') || (touch && touch.moved)) return; const r = el.getBoundingClientRect(); turn(e.clientX - r.left < r.width * 0.3 ? -1 : 1); };
      dim.querySelectorAll('[data-lb]').forEach((b) => { b.onclick = () => press(b.dataset.lb); });
      const old = dim.querySelector('.lb-print input'), f = prints(book);
      if (old) old.onchange = () => dim.querySelectorAll('[data-print]').forEach((a) => { a.href = `${base}${f[a.dataset.print + (old.checked ? 'Old' : '')]}`; });
      if (!last) { const ahead = new Image(); ahead.src = src(at + 1); }
      if (last) ended = true;
    }
    const hold = (what) => { const b = dim.querySelector(`[data-lb="${what}"]:not(:disabled)`) || dim.querySelector('[data-lb="close"]'); if (b) b.focus({ preventScroll: true }); };
    function press(what) {
      if (what === 'close') { close(); return; }
      if (what === 'more') { more = !more; draw(0); hold(what); } else if (what === 'print') { print = !print; draw(0); hold(what); } else turn(what === 'back' ? -1 : 1);
    }
    function turn(by) {
      const n = at + by; if (n < 0 || n >= book.pages.length) return;
      at = n; more = print = false; mark(at); draw(by); hold(by > 0 ? 'next' : 'back');
      if (page.sound) page.sound('click');
    }

    dim.addEventListener('touchstart', (e) => { const f = e.touches[0]; touch = e.touches.length === 1 ? { x: f.clientX, y: f.clientY, moved: false } : null; }, { passive: true });
    dim.addEventListener('touchmove', (e) => { if (touch && Math.hypot(e.touches[0].clientX - touch.x, e.touches[0].clientY - touch.y) > 10) touch.moved = true; }, { passive: true });
    dim.addEventListener('touchend', (e) => {
      if (!touch || !touch.moved) return;
      const f = e.changedTouches[0], dx = f.clientX - touch.x, dy = f.clientY - touch.y;
      if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy) * 1.5) turn(dx < 0 ? 1 : -1);
    });

    /** Open a book at the page you left it on (or at page `n`, counted from 1). */
    function open(id, n) {
      book = bookOf(id); if (!book) return false;
      const kept = n ? n - 1 : marks()[id] || 0;
      at = Math.max(0, Math.min(book.pages.length - 1, kept)); more = print = false; ended = false; back = doc.activeElement;
      dim.setAttribute('role', 'dialog'); dim.setAttribute('aria-modal', 'true'); dim.setAttribute('aria-label', `${book.name}: ${book.sub}`);
      dim.classList.add('on'); draw(0);
      hold('next');
      if (page.sound) page.sound('open');
      return true;
    }
    function close() {
      if (!isOpen()) return;
      const id = book.id, whole = ended;
      if (whole) mark(0);   // read to the end: it opens at the beginning next time
      dim.classList.remove('on'); stage.innerHTML = said.innerHTML = '';
      if (back && back.focus) back.focus({ preventScroll: true });
      if (whole && page.finished) page.finished(id);
    }
    const isOpen = () => dim.classList.contains('on');
    global.addEventListener('keydown', (e) => {
      if (!isOpen()) return;
      e.stopImmediatePropagation();
      if (e.ctrlKey || e.metaKey || e.altKey || e.key === 'Enter' || e.key === ' ') return;   // Enter and Space press the button they are on
      if (e.key === 'Escape') close();
      else if (e.key === 'ArrowRight' || e.key === 'PageDown') turn(1);
      else if (e.key === 'ArrowLeft' || e.key === 'PageUp') turn(-1);
      else if (e.key === 'Tab') { const l = [...dim.querySelectorAll('button:not(:disabled), a, input')], i = l.indexOf(doc.activeElement); l[(i + (e.shiftKey ? l.length - 1 : 1) + l.length) % l.length].focus(); }
      else return;
      e.preventDefault();
    }, true);
    return { open, close, isOpen };
  }

  /* ------------------------------------------------------------ in the castle */

  /** A reading stand with the book open on it, at a spot's place, facing into the room. */
  function lectern(THREE, spot, floorY) {
    const g = new THREE.Group(), mat = (c, rough) => new THREE.MeshStandardMaterial({ color: new THREE.Color(c).convertSRGBToLinear(), roughness: rough, metalness: 0 });
    const wood = mat('#4a2f1b', 0.75), page = mat('#d9c391', 0.95), cover = mat('#5d2418', 0.8), ink = mat('#5b4026', 1);
    const box = (m, x, y, z, w, h, d, into) => { const q = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); q.position.set(x, y, z); (into || g).add(q); return q; };
    box(wood, 0, 0.04, 0, 0.5, 0.08, 0.42); box(wood, 0, 0.5, 0, 0.1, 0.9, 0.1); box(wood, 0, 0.12, 0, 0.2, 0.1, 0.2);
    const top = new THREE.Group(); top.position.set(0, 1.02, 0); top.rotation.x = 0.5; g.add(top);
    box(wood, 0, 0, 0, 0.66, 0.035, 0.48, top); box(wood, 0, 0.035, 0.235, 0.66, 0.05, 0.025, top); box(cover, 0, 0.028, 0, 0.56, 0.018, 0.4, top);
    for (const s of [-1, 1]) {
      const leaf = box(page, s * 0.133, 0.054, 0, 0.262, 0.03, 0.375, top); leaf.rotation.z = s * 0.07;
      for (let k = 0; k < 6; k++) { const line = box(ink, s * 0.133, 0.0715, -0.13 + k * 0.05, 0.19 - (k % 3) * 0.02, 0.0015, 0.008, top); line.rotation.z = s * 0.07; }
    }
    g.position.set(spot.at[0], floorY, spot.at[2]);
    g.rotation.y = Math.PI;   // its foot to the wall, its page to the room
    return g;
  }

  global.Library = { on, furnish, bookOf, pageSvg, pageText, prints, mount, lectern };
})(typeof window !== 'undefined' ? window : globalThis);
