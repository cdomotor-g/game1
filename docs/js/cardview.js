/**
 * game1 card viewer - the printed board-game card, shown in the digital game.
 *
 * The rule this file keeps (CLAUDE.md, "Every thing with a card shows its
 * card"): wherever the player DISCOVERS, USES or BROWSES a thing that has a
 * card in the box - a spell, a building, a hero, a potion, an item, a monster,
 * a ship, a port, an event, a quest - the screen shows that thing's own built
 * card (docs/cards/web/<CODE>.svg), and a tap on it opens it here: big, zoomed,
 * and turned over to its back.
 *
 * Nothing here lists a card. Which deck a kind of thing is dealt from is KINDS
 * below, and every deck in components.json must be in it (tools/check-cards.mjs
 * fails the build otherwise); which records a deck deals is docs/js/decks.js,
 * through Catalogue.cardsOf; whether a card is built is whether its plate is
 * drawn (art.renders), the same test build-cards.mjs uses. A card not built yet
 * shows its deck's back with its name on it, so the screen is never blank.
 *
 *   CardView.ref(D, kind, id)            -> { code, deck, record, name, built } or null
 *   CardView.thumb(D, kind, id, opts)    -> HTML: a small card that opens the viewer
 *   CardView.open(D, code, { list })     -> the viewer, on that card, stepping through list
 *   CardView.meet(D, kind, id, { how })  -> records it in the collection and, when it is
 *                                           new or used, shows it for a moment ('discover',
 *                                           'use', or 'quiet' to only record it)
 *   CardView.collection(D)               -> every deck, the cards found face up
 *   CardView.found()                     -> { CODE: { at, how } } in this browser
 *
 * A built card draws its plate with <image href>, which a browser will not load
 * through <img>. So the card is fetched, its plate inlined as a data address,
 * and the result shown in an <img> from a blob - and where fetching is refused
 * (a page opened from disk) it falls back to <object>, which loads it as is.
 */
(function (global) {
  'use strict';

  const doc = global.document;
  const esc = (s) => String(s === undefined || s === null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const ROOT = (() => { const s = doc && doc.currentScript && doc.currentScript.src; return s ? s.replace(/js\/cardview\.js(\?.*)?$/, '') : '../'; })();
  const KEY = 'game1.cards.found';

  /* Which decks a kind of thing is dealt from, best first. A deck in components.json missing from every
     list fails tools/check-cards.mjs: a new deck is a new line here, and then it shows everywhere. */
  const KINDS = {
    character: ['characters'], hero: ['characters'],
    vehicle: ['vehicles'], ship: ['vehicles'],
    monster: ['monsters'],
    talisman: ['talismans'],
    modification: ['modifications'],
    spell: ['spells'],
    event: ['events'],
    quest: ['quests'],
    task: ['tasks'],
    port: ['ports'],
    campaign: ['campaign'],
    building: ['buildings'],
    tool: ['tools'],
    potion: ['potions'],
    item: ['items', 'weapons', 'armour', 'potions', 'talismans', 'tools'],
    weapon: ['weapons'], armour: ['armour'],
    card: null
  };
  /* what a deck is called on screen, in the order the collection lists them */
  const ORDER = ['characters', 'spells', 'potions', 'items', 'weapons', 'armour', 'tools', 'talismans', 'buildings', 'vehicles', 'modifications', 'monsters', 'ports', 'events', 'quests', 'tasks', 'campaign'];

  /* ------------------------------------------------------------------ index */

  const indexes = new WeakMap();
  function index(D) {
    let ix = indexes.get(D);
    if (ix) return ix;
    ix = { byCode: new Map(), decks: [] };
    const decks = (D.raw.components.decks || []).slice().sort((a, b) => (ORDER.indexOf(a.id) + 99) % 99 - (ORDER.indexOf(b.id) + 99) % 99);
    for (const deck of decks) {
      const rows = global.Catalogue ? global.Catalogue.cardsOf(D, deck.id) : [];
      const codes = [];
      for (const r of rows) {
        const plate = global.Catalogue ? global.Catalogue.plateId(D, deck.id, r) : null;
        const built = !!(plate && D.raw.art && D.raw.art.renders && D.raw.art.renders[plate]);
        const e = { code: r.cardCode, deck, record: r, name: r.name || r.title || r.cardCode, built };
        if (!ix.byCode.has(r.cardCode)) ix.byCode.set(r.cardCode, e);
        codes.push(r.cardCode);
      }
      ix.decks.push({ deck, codes });
    }
    indexes.set(D, ix);
    return ix;
  }
  /** A deck still waiting for the designer's yes, told to the viewer by the one screen that plays it (docs/js/herbarium.js). */
  function addDeck(D, kind, deck, entries, backUrl) {
    const ix = index(D);
    if (ix.decks.some((x) => x.deck.id === deck.id)) return;
    KINDS[kind] = [deck.id];
    for (const e of entries) ix.byCode.set(e.code, { ...e, deck, backUrl });
    ix.decks.push({ deck, codes: entries.map((e) => e.code) });
  }
  /** The card a thing is printed on: kind is one of KINDS ('card' takes a card code), id its record id or card code. */
  function ref(D, kind, id) {
    if (id === undefined || id === null || id === '') return null;
    const ix = index(D);
    if (ix.byCode.has(id)) return ix.byCode.get(id);
    const decks = KINDS[kind] === undefined ? null : KINDS[kind];
    if (!decks) return null;
    for (const d of decks) {
      const slot = ix.decks.find((x) => x.deck.id === d);
      if (!slot) continue;
      for (const c of slot.codes) { const e = ix.byCode.get(c); if (e.record.id === id) return e; }
    }
    return null;
  }

  /* ------------------------------------------------------------- the picture */

  const front = (e) => e.url || `${ROOT}cards/web/${e.code}.svg`;
  const backOf = (e) => e.backUrl || `${ROOT}cards/web/back-${e.deck.prefix}.svg`;
  const pictures = new Map();
  const asData = (blob) => new Promise((ok, no) => { const r = new global.FileReader(); r.onload = () => ok(r.result); r.onerror = no; r.readAsDataURL(blob); });
  /** A card as an address an <img> can show: its plate inlined, cached by address. */
  function picture(url) {
    if (pictures.has(url)) return pictures.get(url);
    const p = (async () => {
      const res = await global.fetch(url);
      if (!res.ok) throw new Error(`${url}: ${res.status}`);
      let svg = await res.text();
      const hrefs = [...new Set([...svg.matchAll(/<image\b[^>]*?\bhref="([^"#][^"]*)"/g)].map((m) => m[1]))].filter((h) => !/^data:/.test(h));
      for (const h of hrefs) {
        try {
          const r = await global.fetch(new URL(h, new URL(url, global.location.href)).href);
          if (r.ok) svg = svg.split(`href="${h}"`).join(`href="${await asData(await r.blob())}"`);
        } catch (e) { /* the frame still shows */ }
      }
      return global.URL.createObjectURL(new global.Blob([svg], { type: 'image/svg+xml' }));
    })();
    pictures.set(url, p);
    p.catch(() => pictures.delete(url));
    return p;
  }
  /** Fill one <img data-cv-src>: its card, or <object> where the page may not fetch. */
  function paint(img) {
    if (img.dataset.cvDone) return;
    img.dataset.cvDone = '1';
    const url = img.dataset.cvSrc;
    picture(url).then((u) => { img.src = u; img.classList.add('cv-in'); }).catch(() => {
      const o = doc.createElement('object'); o.type = 'image/svg+xml'; o.data = url; o.className = img.className; o.setAttribute('aria-label', img.alt || '');
      o.tabIndex = -1; img.replaceWith(o);
    });
  }
  let lazy = null;
  function paintSoon(root) {
    const imgs = (root || doc).querySelectorAll('img[data-cv-src]:not([data-cv-done])');
    if (!imgs.length) return;
    if (!lazy && 'IntersectionObserver' in global) lazy = new global.IntersectionObserver((es) => { for (const x of es) if (x.isIntersecting) { lazy.unobserve(x.target); paint(x.target); } }, { rootMargin: '200px' });
    for (const i of imgs) { if (lazy && i.dataset.cvLazy) lazy.observe(i); else paint(i); }
  }
  /** The <img> of one side of a card, painted when it lands in the page. */
  function face(e, side, cls, lazyOk) {
    const url = side === 'back' || !e.built ? backOf(e) : front(e);
    return `<img class="${cls || ''}" data-cv-src="${esc(url)}"${lazyOk ? ' data-cv-lazy="1"' : ''} alt="${esc(side === 'back' ? `The back of the ${e.deck.back.word.toLowerCase()} deck` : `${e.name}, card ${e.code}`)}" draggable="false">`;
  }

  /** A small card for a sheet or a list: tap it to open the viewer. opts.list: card codes to step through; opts.size: px wide. */
  function thumb(D, kind, id, opts) {
    const e = ref(D, kind, id);
    if (!e) return '';
    const o = opts || {};
    const list = (o.list || []).filter(Boolean);
    return `<button type="button" class="cv-thumb${o.cls ? ` ${o.cls}` : ''}${e.built ? '' : ' cv-undrawn'}" data-cv="${esc(e.code)}"${list.length ? ` data-cv-list="${esc(list.join(','))}"` : ''}` +
      ` title="${esc(`${e.name}: open the card (${e.code})`)}"${o.size ? ` style="--cv-w:${o.size}px"` : ''}>` +
      face(e, 'front', 'cv-face', o.lazy) + (e.built ? '' : `<span class="cv-name">${esc(e.name)}</span>`) + `</button>`;
  }
  /** Card codes for a list of [kind, id] pairs, the ones with a card, in order: for opts.list. */
  function codes(D, pairs) { return pairs.map(([k, id]) => { const e = ref(D, k, id); return e && e.code; }).filter(Boolean); }

  /* ------------------------------------------------------------- collection */

  let found = {};
  try { found = JSON.parse(global.localStorage.getItem(KEY) || '{}') || {}; } catch (e) { found = {}; }
  const keep = () => { try { global.localStorage.setItem(KEY, JSON.stringify(found)); } catch (e) { /* a private window keeps it for the tab */ } };

  /* ------------------------------------------------------------------- CSS */

  const CSS = `
  .cv-thumb { --cv-w: 92px; position: relative; display: inline-block; width: var(--cv-w); aspect-ratio: 552 / 752; padding: 0; margin: 0; border: 0; background: none; cursor: zoom-in; vertical-align: top; flex: none;
    border-radius: 5px; box-shadow: 0 2px 6px rgba(26,23,20,.35); transition: transform .12s ease, box-shadow .12s ease; }
  /* a sheet's own button styles (every look restyles .panel button) must not reach a card */
  button.cv-thumb { background: none !important; border: 0 !important; padding: 0 !important; min-height: 0 !important; min-width: 0 !important; height: auto !important; border-radius: 5px !important; color: inherit !important; font: inherit; }
  .row.cv-row > span { flex: 1 1 auto; }
  .cv-thumb:hover { transform: translateY(-2px) rotate(-1deg); box-shadow: 0 5px 12px rgba(26,23,20,.4); }
  .cv-thumb:focus-visible { outline: 2px solid var(--ochre, #c4882b); outline-offset: 3px; }
  .cv-thumb .cv-face, .cv-thumb object { width: 100%; height: 100%; display: block; border-radius: 5px; pointer-events: none; background: var(--fox, #d9cbaf); }
  .cv-name { position: absolute; left: 6%; right: 6%; bottom: 8%; font: 700 10px/1.15 Georgia, serif; color: #1a1714; background: rgba(237,228,209,.92); border-radius: 3px; padding: 2px 3px; text-align: center; }
  .cv-strip { display: flex; flex-wrap: wrap; gap: 8px; margin: 6px 0 10px; }
  .cv-side { float: right; margin: 0 0 8px 10px; }
  .cv-view { position: fixed; inset: 0; z-index: 120; display: none; flex-direction: column; align-items: center; justify-content: center; gap: 10px; background: rgba(26,23,20,.78); color: #ede4d1; font: 15px/1.35 Georgia, serif; touch-action: manipulation; }
  .cv-view.on { display: flex; }
  .cv-stage { perspective: 1600px; max-width: 94vw; overflow: auto; display: flex; align-items: center; justify-content: center; }
  .cv-card { position: relative; height: min(74vh, 128vw); aspect-ratio: 552 / 752; transform-style: preserve-3d; transition: transform .5s cubic-bezier(.3,.7,.3,1), height .25s ease; cursor: zoom-in; }
  .cv-view.zoom .cv-card { height: min(150vh, 230vw); cursor: zoom-out; }
  .cv-view.zoom .cv-stage { max-height: 82vh; align-items: flex-start; }
  .cv-card.flip { transform: rotateY(180deg); }
  .cv-card > * { position: absolute; inset: 0; width: 100%; height: 100%; backface-visibility: hidden; -webkit-backface-visibility: hidden; border-radius: 10px; box-shadow: 0 10px 32px rgba(0,0,0,.55); background: #d9cbaf; }
  .cv-card > .cv-back { transform: rotateY(180deg); }
  .cv-card .cv-name { font-size: 22px; bottom: 9%; transform: none; }
  .cv-cap { text-align: center; max-width: 92vw; }
  .cv-cap b { font-size: 18px; } .cv-cap small { display: block; opacity: .8; }
  .cv-tools { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; }
  .cv-tools button, .cv-coll-head button, .cv-pop button { font: 700 14px/1 Georgia, serif; padding: 9px 14px; min-height: 40px; border-radius: 6px; border: 1.5px solid #1a1714; background: #ede4d1; color: #1a1714; cursor: pointer; box-shadow: 0 2px 0 rgba(0,0,0,.35); }
  .cv-tools button:hover { filter: brightness(1.06); }
  .cv-tools button:disabled { opacity: .4; cursor: default; }
  .cv-tools kbd { font: 11px/1 sans-serif; opacity: .65; margin-left: 4px; }
  .cv-x { position: absolute; top: 12px; right: 14px; }
  .cv-pop { display: none; align-items: center; gap: 10px; padding: 8px 12px 8px 8px; border-radius: 8px; background: var(--paper, #ede4d1); color: var(--ink, #1a1714); border: 1.5px solid var(--ink, #1a1714); box-shadow: 0 4px 14px rgba(26,23,20,.4); font: 14px/1.3 Georgia, serif; cursor: pointer; max-width: 300px; }
  .cv-pop.on { display: flex; animation: cv-pop .35s cubic-bezier(.2,1.4,.4,1); }
  .cv-pop .cv-thumb { --cv-w: 70px; }
  .cv-pop em { display: block; font-style: normal; font-size: 11px; letter-spacing: .08em; text-transform: uppercase; color: var(--oxide, #a33b26); }
  .cv-pop b { display: block; font-size: 16px; }
  .cv-pop small { opacity: .75; }
  @keyframes cv-pop { from { transform: translateY(14px) scale(.9); opacity: 0; } to { transform: none; opacity: 1; } }
  .cv-coll { position: fixed; inset: 0; z-index: 110; display: none; background: rgba(26,23,20,.7); align-items: center; justify-content: center; }
  .cv-coll.on { display: flex; }
  .cv-coll-box { width: min(1100px, 96vw); max-height: 92vh; overflow: auto; background: #ede4d1; color: #1a1714; border-radius: 10px; padding: 16px 18px 22px; font: 15px/1.4 Georgia, serif; box-shadow: 0 10px 40px rgba(0,0,0,.5); }
  .cv-coll-head { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; position: sticky; top: -16px; background: #ede4d1; padding: 6px 0 8px; z-index: 1; border-bottom: 1px solid #d9cbaf; }
  .cv-coll-head h2 { margin: 0; font-size: 22px; flex: 1; }
  .cv-coll-head label { font-size: 14px; display: flex; gap: 6px; align-items: center; }
  .cv-coll h3 { margin: 16px 0 6px; font-size: 16px; } .cv-coll h3 small { font-weight: 400; opacity: .7; }
  .cv-coll .cv-strip { gap: 10px; }
  .cv-coll .cv-thumb { --cv-w: 104px; }
  .cv-coll .cv-thumb.cv-unfound { filter: grayscale(1) brightness(.85); opacity: .5; cursor: default; }
  .cv-coll .cv-thumb.cv-unfound:hover { transform: none; }
  .cv-coll .cv-none { opacity: .7; font-style: italic; }
  .cv-meter { display: inline-block; width: 90px; height: 7px; border-radius: 4px; background: #d9cbaf; vertical-align: middle; margin-left: 6px; overflow: hidden; }
  .cv-meter i { display: block; height: 100%; background: #4c7a61; }
  @media (max-width: 700px) { .cv-coll .cv-thumb { --cv-w: 78px; } .cv-pop { max-width: 250px; } .cv-pop .cv-thumb { --cv-w: 56px; } }
  `;

  /* ------------------------------------------------------------------ setup */

  let ready = false, view = null, coll = null, pop = null, lastD = null;
  function setup() {
    if (ready || !doc) return;
    ready = true;
    const st = doc.createElement('style'); st.textContent = CSS; doc.head.appendChild(st);
    view = doc.createElement('div'); view.className = 'cv-view'; view.setAttribute('role', 'dialog'); view.setAttribute('aria-modal', 'true'); view.setAttribute('aria-label', 'Card');
    view.setAttribute('data-hud-furniture', '');
    view.innerHTML = `<button type="button" class="cv-x" data-cv-act="close" title="Close the card (Esc)" style="font:700 14px Georgia,serif;padding:9px 14px;border-radius:6px;border:1.5px solid #1a1714;background:#ede4d1;color:#1a1714;cursor:pointer">Close</button>` +
      `<div class="cv-stage"><div class="cv-card" data-cv-act="zoom" title="Tap to zoom in or out (Z)"></div></div><div class="cv-cap"></div>` +
      `<div class="cv-tools"><button type="button" data-cv-act="prev" title="The card before (left arrow)">◀ Before</button>` +
      `<button type="button" data-cv-act="flip" title="Turn the card over to see its back (F)">Turn over<kbd>F</kbd></button>` +
      `<button type="button" data-cv-act="zoom" title="Zoom in or out (Z)">Zoom<kbd>Z</kbd></button>` +
      `<button type="button" data-cv-act="next" title="The next card (right arrow)">Next ▶</button></div>`;
    doc.body.appendChild(view);
    view.addEventListener('click', (ev) => {
      const b = ev.target.closest('[data-cv-act]');
      if (!b) { if (ev.target === view) close(); return; }
      const a = b.dataset.cvAct;
      if (a === 'close') close(); else if (a === 'flip') flip(); else if (a === 'zoom') zoom(); else if (a === 'prev') step(-1); else if (a === 'next') step(1);
    });
    doc.addEventListener('keydown', (ev) => {
      if (!view.classList.contains('on')) { if (coll && coll.classList.contains('on') && ev.key === 'Escape') { ev.stopPropagation(); closeCollection(); } return; }
      const k = ev.key.toLowerCase();
      if (k === 'escape') close(); else if (k === 'f') flip(); else if (k === 'z') zoom(); else if (k === 'arrowleft') step(-1); else if (k === 'arrowright') step(1); else return;
      ev.preventDefault(); ev.stopPropagation();
    }, true);
    /* one click handler for every thumb in the page, whoever drew it */
    doc.addEventListener('click', (ev) => {
      const t = ev.target.closest && ev.target.closest('.cv-thumb[data-cv]');
      if (!t || t.classList.contains('cv-unfound') || !lastD) return;
      ev.preventDefault(); ev.stopPropagation();
      open(lastD, t.dataset.cv, { list: t.dataset.cvList ? t.dataset.cvList.split(',') : null });
    }, true);
    /* paint every card a sheet writes into the page, whenever it does */
    if ('MutationObserver' in global) new global.MutationObserver(() => paintSoon()).observe(doc.body, { childList: true, subtree: true });
    paintSoon();
  }
  const use = (D) => { lastD = D || lastD; setup(); };

  /* ------------------------------------------------------------------ viewer */

  let showing = null;
  function draw() {
    const e = ref(lastD, 'card', showing.list[showing.i]);
    if (!e) return;
    const card = view.querySelector('.cv-card');
    card.classList.toggle('flip', !!showing.back);
    card.innerHTML = face(e, 'front', 'cv-front') + face(e, 'back', 'cv-back') + (e.built ? '' : `<span class="cv-name" style="backface-visibility:hidden">${esc(e.name)}</span>`);
    const f = found[e.code];
    view.querySelector('.cv-cap').innerHTML = `<b>${esc(e.name)}</b><small>${esc(e.deck.back.word.charAt(0) + e.deck.back.word.slice(1).toLowerCase())} · card ${esc(e.code)}` +
      `${e.built ? '' : ' · its picture is not drawn yet, so this is the back with its name'}${f ? '' : ' · not found in a game yet'}${showing.list.length > 1 ? ` · ${showing.i + 1} of ${showing.list.length}` : ''}</small>`;
    view.querySelector('[data-cv-act=prev]').disabled = showing.i <= 0;
    view.querySelector('[data-cv-act=next]').disabled = showing.i >= showing.list.length - 1;
    paintSoon(view);
  }
  /** Open the viewer on a card code (or a record id with a kind: open(D, code) or open(D, [kind, id])). */
  function open(D, code, opts) {
    use(D);
    if (Array.isArray(code)) { const e = ref(D, code[0], code[1]); code = e && e.code; }
    if (!code || !ref(D, 'card', code)) return false;
    const list = (opts && opts.list && opts.list.length ? opts.list : [code]).filter((c) => ref(D, 'card', c));
    showing = { list: list.includes(code) ? list : [code, ...list], i: 0, back: false };
    showing.i = showing.list.indexOf(code);
    view.classList.remove('zoom');
    view.classList.add('on');
    draw();
    view.querySelector('[data-cv-act=flip]').focus({ preventScroll: true });
    return true;
  }
  function close() { if (view) view.classList.remove('on', 'zoom'); showing = null; }
  function flip() { if (!showing) return; showing.back = !showing.back; view.querySelector('.cv-card').classList.toggle('flip', showing.back); }
  function zoom() { if (showing) view.classList.toggle('zoom'); }
  function step(d) { if (!showing) return; const i = showing.i + d; if (i < 0 || i >= showing.list.length) return; showing.i = i; showing.back = false; view.classList.remove('zoom'); draw(); }

  /* ------------------------------------------------------------- meeting one */

  const queue = [];
  let popTimer = null;
  const WORDS = { discover: 'New card', use: 'Played', again: 'Found' };
  function ensurePop() {
    if (pop) return pop;
    pop = doc.createElement('div'); pop.className = 'cv-pop'; pop.id = 'cardpop'; pop.setAttribute('role', 'status');
    pop.title = 'Tap to open the card';
    doc.body.appendChild(pop);
    pop.addEventListener('click', (ev) => { if (ev.target.closest('.cv-thumb')) return; const c = pop.dataset.code; if (c) open(lastD, c); });
    if (global.Hud) global.Hud.place(pop, { id: 'cardpop', docks: ['bottom-right', 'bottom-left'], order: 1, priority: 6, insist: true });
    return pop;
  }
  function nextPop() {
    clearTimeout(popTimer);
    const m = queue.shift();
    if (!m) { if (pop) pop.classList.remove('on'); return; }
    ensurePop();
    pop.dataset.code = m.e.code;
    pop.innerHTML = thumb(lastD, 'card', m.e.code, {}) + `<span><em>${esc(m.label || WORDS[m.how] || '')}</em><b>${esc(m.e.name)}</b><small>${esc(m.note || (m.how === 'discover' ? 'Added to your cards. Tap to look at it.' : 'Tap to look at the card.'))}</small></span>`;
    pop.classList.remove('on'); void pop.offsetWidth; pop.classList.add('on');
    paintSoon(pop);
    popTimer = setTimeout(nextPop, m.how === 'discover' ? 5000 : 3800);
  }
  /**
   * The player met a thing: record its card, and show it for a moment when it is new (how 'discover') or
   * played (how 'use'). 'quiet' only records. opts.label / opts.note say it in other words ("Cast", "Drunk").
   * Returns the card, or null for a thing with no card.
   */
  function meet(D, kind, id, opts) {
    use(D);
    const e = ref(D, kind, id);
    if (!e) return null;
    const o = opts || {}, how = o.how || 'discover';
    const isNew = !found[e.code];
    if (isNew) { found[e.code] = { at: new Date().toISOString().slice(0, 10), how }; keep(); }
    if (!doc || how === 'quiet' || (how === 'discover' && !isNew)) return e;
    if (queue.some((m) => m.e.code === e.code)) return e;
    queue.push({ e, how, label: o.label || (how === 'use' && isNew ? 'New card · played' : null), note: o.note });
    if (!pop || !pop.classList.contains('on')) nextPop();
    return e;
  }
  /** Record many at once, showing only the first few that are new: [kind, id] pairs. */
  function meetAll(D, pairs, opts) {
    let shown = 0;
    for (const [k, id] of pairs) {
      const e = ref(D, k, id);
      if (!e) continue;
      const fresh = !found[e.code];
      meet(D, k, id, { how: fresh && shown < ((opts && opts.show) || 3) ? 'discover' : 'quiet' });
      if (fresh) shown++;
    }
  }

  /* -------------------------------------------------------------- collection */

  let everything = false;
  function drawCollection() {
    const ix = index(lastD);
    const total = ix.decks.reduce((n, x) => n + x.codes.length, 0), have = ix.decks.reduce((n, x) => n + x.codes.filter((c) => found[c]).length, 0);
    const body = ix.decks.filter((x) => x.codes.length).map(({ deck, codes: cs }) => {
      const mine = cs.filter((c) => found[c]);
      const shown = everything ? cs : mine;
      const word = deck.back.word.charAt(0) + deck.back.word.slice(1).toLowerCase();
      return `<h3>${esc(word)} <small>${mine.length} of ${cs.length} found<span class="cv-meter" title="${mine.length} of ${cs.length}"><i style="width:${Math.round(100 * mine.length / cs.length)}%"></i></span></small></h3>` +
        (shown.length ? `<div class="cv-strip">${shown.map((c) => found[c] || !everything ? thumb(lastD, 'card', c, { list: everything ? cs : mine, lazy: true })
          : thumb(lastD, 'card', c, { cls: 'cv-unfound', lazy: true }).replace(/data-cv-src="[^"]*"/, `data-cv-src="${esc(backOf(ix.byCode.get(c)))}"`).replace(/title="[^"]*"/, 'title="Not found yet"').replace(/<span class="cv-name">.*?<\/span>/, '')).join('')}</div>`
          : `<p class="cv-none">None found yet. ${esc(word)} turn up as you play.</p>`);
    }).join('');
    coll.querySelector('.cv-coll-box').innerHTML = `<div class="cv-coll-head"><h2>Your cards <small style="font-size:14px;font-weight:400">${have} of ${total} found</small></h2>` +
      `<label title="Show the cards you have not found yet as face-down backs"><input type="checkbox" data-cv-all${everything ? ' checked' : ''}> Show the ones still to find</label>` +
      `<button type="button" data-cv-shut title="Close (Esc)">Close</button></div>` +
      `<p style="margin:8px 0 0">Every card you have met in a game, from the printed box: discovered, used or looked through. Tap a card to see it big and turn it over.</p>` + body;
    paintSoon(coll);
  }
  function collection(D) {
    use(D);
    if (!coll) {
      coll = doc.createElement('div'); coll.className = 'cv-coll'; coll.setAttribute('role', 'dialog'); coll.setAttribute('aria-label', 'Your cards');
      coll.setAttribute('data-hud-furniture', '');
      coll.innerHTML = '<div class="cv-coll-box"></div>';
      doc.body.appendChild(coll);
      coll.addEventListener('click', (ev) => { if (ev.target === coll || ev.target.closest('[data-cv-shut]')) closeCollection(); });
      coll.addEventListener('change', (ev) => { if (ev.target.matches('[data-cv-all]')) { everything = ev.target.checked; drawCollection(); } });
    }
    coll.classList.add('on');
    drawCollection();
  }
  function closeCollection() { if (coll) coll.classList.remove('on'); }

  global.CardView = { KINDS, ORDER, addDeck, ref, thumb, codes, open, close, meet, meetAll, collection, closeCollection,
    found: () => Object.assign({}, found), use, isOpen: () => !!(view && view.classList.contains('on')) || !!(coll && coll.classList.contains('on')) };
})(typeof window !== 'undefined' ? window : globalThis);
