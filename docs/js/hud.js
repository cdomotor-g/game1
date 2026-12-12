/*
 * game1 HUD - where every card that floats over the 3D page stands, so that no
 * two sit on each other and none sits on the bar, the pad or an open sheet.
 *
 * The page has FURNITURE, which each look places in its own CSS
 * (docs/world/looks.css): the bar, the walking pad, and whatever sheet is open.
 * Everything else that floats is a CARD, and a card does not place itself. It
 * asks for a DOCK - top-left, top-right, bottom-left, bottom-right, top-centre
 * or bottom-centre - and this file stands each dock in the room the furniture
 * leaves, then stacks its cards in it:
 *
 *   Hud.place(el, { id: 'goal', docks: ['top-right', 'top-left'], order: 0, priority: 3, fold: true })
 *
 * - docks: where it would like to stand, best first. A card with no room in
 *   one tries the next.
 * - order: its place in the dock's stack, 0 nearest the corner.
 * - priority: who gives way when a dock is short of room. The lowest folds
 *   first, then the lowest is put away until the rest fit. A card the reader
 *   opened with its fold button counts 3 more. 9 and up is a card that must
 *   stay (your hero), which nothing outranks.
 * - fold: the card can be folded small. It gets a fold button; the reader's
 *   choice is kept in this browser; and a card is folded for them when there is
 *   no room for it open. What "folded" shows is the card's own business: it is
 *   the class `hud-folded` on the element, and the card's CSS says what hides.
 * - touch: false for a card that is only read, so a press goes through it.
 * - startFolded: true, or a function that answers it, for a card that starts
 *   folded until the reader opens it (the stockpile on a phone). The reader's
 *   own choice, once made, wins.
 * - insist: a card that says something now (a toast, a call-out) is never put
 *   away for room. It dodges the furniture and is laid over the other cards.
 *
 * A card is only moved in the page when its place really changed: moving a
 * node starts its animations again, so laying out the same cards the same way
 * (which happens several times a second) must touch nothing.
 *
 * The docks are laid out in a fixed order - the corners top-left, top-right,
 * bottom-left, bottom-right, then the two centres - and each one dodges the
 * docks laid before it, so the order is the precedence. Nothing here names a
 * look or a card; a new card is one Hud.place call, and a new piece of
 * furniture is either inside #bar, the pad, a .panel or .menu, or carries
 * data-hud-furniture.
 */
(function (global) {
  'use strict';

  const DOCKS = ['top-left', 'top-right', 'bottom-left', 'bottom-right', 'top-centre', 'bottom-centre'];
  const KEY = 'game1.world.hud';
  /* the furniture: what a dock may never stand on (the bar's own parts are added below) */
  const FURNITURE = '#pad, #use, .panel, .menu, [data-hud-furniture]';

  const CSS = `
  .hud-dock { position: fixed; z-index: 19; display: flex; flex-direction: column; gap: 8px; width: max-content; pointer-events: none; }
  .hud-dock[data-dock^=bottom] { flex-direction: column-reverse; }
  .hud-dock[data-dock$=left] { align-items: flex-start; }
  .hud-dock[data-dock$=right] { align-items: flex-end; }
  .hud-dock[data-dock$=centre] { align-items: center; }
  .hud-item { position: relative; max-width: 100%; pointer-events: auto; }
  .hud-item.hud-out { display: none; }
  .hud-item > :not(.hud-fold) { position: relative !important; inset: auto !important; transform: none !important; margin: 0 !important; max-width: 100% !important; z-index: auto !important; }
  .hud-fold { position: absolute; z-index: 2; top: -9px; right: -9px; width: 24px; height: 24px; padding: 0; border-radius: 50%; display: flex; align-items: center; justify-content: center;
    font: 700 15px/1 sans-serif; background: var(--paper, #f3ead6); color: var(--ink, #1a1714); border: 1.5px solid var(--ink, #1a1714); box-shadow: 0 2px 0 rgba(26,23,20,.3); cursor: pointer; }
  .hud-dock[data-dock$=left] .hud-fold { right: -9px; }
  .hud-fold:hover { filter: brightness(1.08); }
  .hud-fold:focus-visible { outline: 2px solid var(--ochre, #c4882b); outline-offset: 2px; }
  @media (hover: none) { .hud-fold { width: 30px; height: 30px; top: -12px; right: -12px; } }
  `;

  const items = [];
  let user = {};
  try { user = JSON.parse(global.localStorage.getItem(KEY) || '{}') || {}; } catch (e) { /* private window: folds last as long as the tab */ }
  const keep = () => { try { global.localStorage.setItem(KEY, JSON.stringify(user)); } catch (e) { /* */ } };

  let doc = null, docks = null, observer = null, busy = false, queued = false;

  function setup() {
    if (docks) return;
    doc = global.document;
    const st = doc.createElement('style'); st.textContent = CSS; doc.head.appendChild(st);
    docks = {};
    for (const name of DOCKS) {
      const d = doc.createElement('div'); d.className = 'hud-dock'; d.dataset.dock = name; doc.body.appendChild(d); docks[name] = d;
    }
    observer = new global.MutationObserver(() => { if (!busy) schedule(); });
    global.addEventListener('resize', schedule);
    /* a sheet slides in: it is measured where it ends up, not where it was half way */
    doc.addEventListener('animationend', schedule, true);
    doc.addEventListener('transitionend', schedule, true);
    global.addEventListener('orientationchange', schedule);
    /* the furniture moves without telling anybody (the bar is redrawn, a sheet opens): look again a few times a second */
    global.setInterval(schedule, 300);
  }

  function schedule() {
    if (queued) return;
    queued = true;
    global.requestAnimationFrame(() => { queued = false; layout(); });
  }

  /** Put a card under the HUD's care. Returns the card's handle. */
  function place(el, opts) {
    setup();
    const o = Object.assign({ docks: ['top-left'], order: 0, priority: 1, fold: false, insist: false }, opts || {});
    const id = o.id || el.id || `card${items.length}`;
    const wrap = doc.createElement('div'); wrap.className = 'hud-item'; wrap.dataset.hud = id;
    /* a card that is only read (a word said, a score note) lets a press go through to the world under it */
    if (o.touch === false) wrap.style.pointerEvents = 'none';
    wrap.appendChild(el);
    const it = { id, el, wrap, o, btn: null, auto: false };
    if (o.fold) {
      const b = doc.createElement('button'); b.type = 'button'; b.className = 'hud-fold';
      b.addEventListener('click', (e) => { e.stopPropagation(); toggle(id); });
      wrap.appendChild(b); it.btn = b;
    }
    items.push(it);
    observer.observe(el, { attributes: true, attributeFilter: ['style', 'class', 'hidden'], childList: true, subtree: true, characterData: true });
    docks[o.docks[0]].appendChild(wrap);
    layout();
    return it;
  }

  const find = (id) => items.find((x) => x.id === id || x.el === id);
  /** The reader's own fold for a card: folded or not, kept in this browser. */
  function setFolded(id, folded) {
    const it = find(id); if (!it || !it.o.fold) return;
    user[it.id] = !!folded; keep(); layout();
  }
  /** Fold a card that is open, open one that is folded (also when the HUD folded it for room: then it opens if it can). */
  function toggle(id) {
    const it = find(id); if (!it) return;
    setFolded(it.id, !it.el.classList.contains('hud-folded'));
  }
  const isFolded = (id) => { const it = find(id); return !!(it && it.el.classList.contains('hud-folded')); };

  /* ---------------------------------------------------------------- the room */

  const visible = (n) => {
    if (!n || !n.getBoundingClientRect) return false;
    const r = n.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return false;
    const cs = global.getComputedStyle(n);
    return cs.display !== 'none' && cs.visibility !== 'hidden' && Number(cs.opacity) > 0.05;
  };
  /** Every rectangle a dock may not stand on, read off the page as it is now. */
  function furniture() {
    const out = [];
    const add = (n) => { if (!n.closest('.hud-dock') && visible(n)) out.push(n.getBoundingClientRect()); };
    const bar = doc.getElementById('bar');
    if (bar) {
      /* the bar is a box only when its look draws one (a tray along the foot); otherwise it is the parts in it */
      const cs = global.getComputedStyle(bar);
      const drawn = cs.backgroundImage !== 'none' || !/^(transparent|rgba\(0, 0, 0, 0\))$/.test(cs.backgroundColor) || parseFloat(cs.borderTopWidth) > 0;
      if (drawn) add(bar);
      /* every part, not only the bar's rows: a look may stand a button proud of its row (a chit on the tray) or fix one elsewhere */
      for (const n of bar.querySelectorAll('.hud-stats, .hud-acts, .stat, .act, .glass, .badge')) add(n);
      for (const n of bar.children) add(n);
    }
    for (const n of doc.querySelectorAll(FURNITURE)) add(n);
    return out;
  }

  /** What a card's own module wants: shown or not, whatever the HUD has done with it. */
  function wanted(it) {
    if (it.el.hidden) return false;
    const was = it.wrap.classList.contains('hud-out');
    if (was) it.wrap.classList.remove('hud-out');
    const cs = global.getComputedStyle(it.el);
    const on = cs.display !== 'none' && cs.visibility !== 'hidden' && it.el.getBoundingClientRect().height > 1;
    if (was) it.wrap.classList.add('hud-out');
    return on;
  }

  function fold(it, on) {
    if (it.el.classList.contains('hud-folded') !== on) it.el.classList.toggle('hud-folded', on);
    if (it.btn && it.btn.textContent !== (on ? '+' : '−')) {
      it.btn.textContent = on ? '+' : '−';
      it.btn.title = on ? 'Open this card out' : 'Fold this card small';
      it.btn.setAttribute('aria-label', it.btn.title);
      it.btn.setAttribute('aria-expanded', on ? 'false' : 'true');
    }
  }

  /** Folded or open, before room is thought of: the reader's own choice where they made one, else the card's start (startFolded). */
  function choice(it) {
    if (user[it.id] !== undefined) return !!user[it.id];
    const s = it.o.startFolded;
    return !!(it.o.fold && (typeof s === 'function' ? s() : s));
  }

  const overlapsX = (r, a, b) => r.right > a + 1 && r.left < b - 1;

  /**
   * Stand one dock in the room left, and fit its cards into it. `blocks` is the
   * furniture and the docks already laid; `lay` is the cards this pass gives it.
   * Returns the cards it had no room for.
   */
  function standDock(name, lay, blocks, W, H, M, squeeze, canMove) {
    const d = docks[name];
    const [vert, horiz] = name.split('-');
    /* walls: furniture standing most of the screen's height along one side narrows every dock on that side */
    let x0 = M, x1 = W - M;
    for (const r of blocks.furniture) {
      if (r.height < H * 0.5) continue;
      if (r.right <= W / 2 + 1) x0 = Math.max(x0, r.right + 8);
      else if (r.left >= W / 2 - 1) x1 = Math.min(x1, r.left - 8);
    }
    if (x1 - x0 < 60) { x0 = M; x1 = W - M; }
    d.style.maxWidth = `${Math.round(x1 - x0)}px`;
    d.style.left = d.style.right = d.style.top = d.style.bottom = '';
    if (horiz === 'left') d.style.left = `${Math.round(x0)}px`;
    else if (horiz === 'right') d.style.right = `${Math.round(W - x1)}px`;
    else { d.style.left = `${Math.round(x0)}px`; d.style.right = `${Math.round(W - x1)}px`; d.style.width = 'auto'; }
    if (horiz !== 'centre') d.style.width = '';
    if (vert === 'top') d.style.top = '0px'; else d.style.bottom = '0px';

    const sorted = lay.slice().sort((a, b) => a.o.order - b.o.order);
    /* keep the stack in its order - but only touch it when it is out of order. Moving a node takes it out of the page
       and puts it back, which starts every animation in it again: a score note rose afresh three times a second,
       which on a phone was the top-right corner flickering as if it were stuck in a loop */
    const here = Array.prototype.filter.call(d.children, (n) => sorted.some((it) => it.wrap === n));
    if (here.length !== sorted.length || sorted.some((it, i) => here[i] !== it.wrap)) for (const it of sorted) d.appendChild(it.wrap);
    /* squeezed: a card that insists had no room, so every card that can fold and was not opened by the reader starts folded */
    for (const it of sorted) { it.wrap.classList.remove('hud-out'); fold(it, choice(it) || (squeeze && it.o.fold && !it.o.insist && user[it.id] !== false && it.o.priority < 5)); }
    if (!sorted.length) { d.style.display = 'none'; return { left: [] }; }
    d.style.display = '';

    /* the band the dock's cards stand in, across */
    const r0 = d.getBoundingClientRect();
    let a = r0.left, b = r0.right;
    /* and how high it may reach: under everything above it in that band, over everything below it */
    function reach(withDocks) {
      const obstacles = blocks.furniture.map((f) => ({ r: f, top: (f.top + f.bottom) / 2 < H / 2 }))
        .concat(withDocks ? blocks.docks : []);
      let top = M, bottom = H - M;
      for (const ob of obstacles) {
        if (!overlapsX(ob.r, a, b)) continue;
        if (ob.r.height >= H * 0.5 && ob.r.left < W / 2 && ob.r.right > W / 2) {
          /* a sheet as wide as the screen and most of its height: whatever part of the screen it leaves */
          if (ob.r.top - M > H - M - ob.r.bottom) bottom = Math.min(bottom, ob.r.top - 8); else top = Math.max(top, ob.r.bottom + 8);
          continue;
        }
        if (ob.top) top = Math.max(top, ob.r.bottom + 8); else bottom = Math.min(bottom, ob.r.top - 8);
      }
      return { top, bottom, room: Math.max(0, bottom - top) };
    }
    const tall = () => d.getBoundingClientRect().height;
    /* a middle dock slides along its row to where its stack fits, the nearest place to the middle first */
    if (horiz === 'centre') {
      const w = Math.max(...sorted.map((it) => it.wrap.getBoundingClientRect().width));
      const need = tall(), slack = Math.max(0, (x1 - x0 - w) / 2);
      let best = null;
      for (let off = 0; off <= slack + 0.5 && !(best && best.room >= need); off += 16) {
        for (const sign of off ? [-1, 1] : [1]) {
          const mid = (x0 + x1) / 2 + sign * Math.min(off, slack);
          a = mid - w / 2; b = mid + w / 2;
          const got = reach(true);
          if (!best || got.room > best.room) best = { a, b, room: got.room };
          if (got.room >= need) break;
        }
      }
      a = best.a; b = best.b;
      d.style.left = `${Math.round(a)}px`; d.style.right = `${Math.round(W - b)}px`;
    }
    /* a card the reader opened themselves climbs a few places: past the cards like it, never past a card that must stay (your hero) */
    const opened = (it) => user[it.id] === false;
    const rank = (it) => it.o.priority + (opened(it) ? 3 : 0);
    const byLeast = sorted.slice().sort((p, q) => rank(p) - rank(q));
    let at = reach(true);
    const fits = () => tall() <= at.room;
    const folded = (it) => it.el.classList.contains('hud-folded');
    const left = [];
    let crowded = false;
    /* putting a card away can narrow the dock (the goal leaves, the badge stays), so the band and the room are measured again */
    const away = (it) => {
      it.wrap.classList.add('hud-out'); left.push(it);
      if (horiz !== 'centre') { const r = d.getBoundingClientRect(); if (r.width > 1) { a = r.left; b = r.right; } }
      at = reach(!crowded);
    };
    /* fit: fold the least wanted the reader did not open themselves */
    for (const it of byLeast) { if (fits()) break; if (it.o.fold && !opened(it) && !folded(it)) fold(it, true); }
    /* a card that insists, with no room among the other cards, stands over them rather than going unsaid */
    if (!fits() && sorted.some((it) => it.o.insist)) { at = reach(false); crowded = true; }
    /* then put the least wanted away, in rank order. A card the reader opened is moved to its next dock rather than folded,
       and only at its last dock is it folded, then put away */
    for (const it of byLeast) {
      if (fits()) break;
      if (it.o.insist) continue;
      if (opened(it) && !canMove(it) && it.o.fold && !folded(it)) { fold(it, true); if (fits()) break; }
      away(it);
    }
    if (vert === 'top') d.style.top = `${Math.round(at.top)}px`; else { d.style.top = ''; d.style.bottom = `${Math.round(H - at.bottom)}px`; }
    for (const it of sorted) it.auto = folded(it) && !choice(it);
    if (left.length === sorted.length) d.style.display = 'none';
    return { left, crowded };
  }

  function layout() {
    if (!docks || busy) return;
    busy = true;
    try {
      const W = global.innerWidth, H = global.innerHeight, M = W <= 640 || H <= 480 ? 8 : 12;
      const furn = furniture();
      /* which dock each card tries this pass: its first, then the next for a card the last pass had no room for */
      const tries = new Map(items.map((it) => [it, 0]));
      let squeeze = false;
      /* a card the reader opened that found no room open anywhere goes back to its first dock, folded, rather than nowhere */
      const stay = new Set();
      for (let pass = 0; pass < 6; pass++) {
        /* every dock shown again before anything is measured: a card in a dock that went empty last pass is not a card nobody wants */
        for (const name of DOCKS) docks[name].style.display = '';
        const blocks = { furniture: furn, docks: [] };
        const pending = [];
        for (const it of items) {
          if (!wanted(it)) { it.wrap.classList.add('hud-out'); continue; }
          pending.push(it);
        }
        let again = false;
        for (const name of DOCKS) {
          const lay = pending.filter((it) => it.o.docks[Math.min(tries.get(it), it.o.docks.length - 1)] === name);
          const got = standDock(name, lay, blocks, W, H, M, squeeze, (it) => !stay.has(it) && tries.get(it) < it.o.docks.length - 1);
          for (const it of got.left) {
            if (stay.has(it)) continue;
            if (tries.get(it) < it.o.docks.length - 1) { tries.set(it, tries.get(it) + 1); again = true; }
            else if (user[it.id] === false && tries.get(it) > 0) { stay.add(it); tries.set(it, 0); again = true; }
          }
          if (got.crowded && !squeeze) { squeeze = true; again = true; }
          const d = docks[name];
          if (d.style.display !== 'none') {
            const r = d.getBoundingClientRect();
            if (r.height > 1) blocks.docks.push({ r, top: name.startsWith('top') });
          }
        }
        if (!again) break;
      }
      /* the last resort: a card that insists and still found no room puts away, while it is up, whatever lesser card it would sit on */
      const shown = items.filter((it) => !it.wrap.classList.contains('hud-out') && it.wrap.parentElement && it.wrap.parentElement.style.display !== 'none');
      const box = (it) => it.wrap.getBoundingClientRect();
      const hit = (p, q) => Math.min(p.right, q.right) - Math.max(p.left, q.left) > 1 && Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top) > 1;
      for (const loud of shown.filter((it) => it.o.insist)) {
        const r = box(loud);
        if (r.height < 2) continue;
        for (const it of shown) if (!it.o.insist && it.o.priority < loud.o.priority && hit(box(it), r)) it.wrap.classList.add('hud-out');
      }
    } finally {
      if (observer) observer.takeRecords();
      busy = false;
    }
  }

  /** Where every card stands now, for a proof: id, dock, shown, folded and its rectangle. */
  function report() {
    return items.map((it) => {
      const r = it.wrap.getBoundingClientRect();
      return { id: it.id, dock: it.wrap.parentElement ? it.wrap.parentElement.dataset.dock : null, shown: !it.wrap.classList.contains('hud-out') && r.height > 1, folded: it.el.classList.contains('hud-folded'), auto: it.auto, rect: { x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) } };
    });
  }

  global.Hud = { DOCKS, place, setFolded, toggle, isFolded, layout, report };
})(typeof window !== 'undefined' ? window : globalThis);
