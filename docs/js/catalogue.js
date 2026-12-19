/**
 * The catalogue: every card a player may look through before a game, with its
 * picture and its particulars - the characters, and the four decks a starting
 * kit is chosen from (rules.json heroes.startingKit, Law 3.2), the talismans to
 * browse beside them. Opened from the start sheet of the 3D world to choose a
 * hero or a kit card, or just to look.
 *
 * Nothing here lists a card or a deck. Which decks are offered is the kit
 * rule's own `decks`; which records a deck deals is docs/js/decks.js; a card's
 * picture is its deck's own `plateId` pattern (components.json decks), read as
 * the small JPEG copy every screen view of a plate uses (docs/book/art/), never
 * the PNG. A card whose plate is not drawn yet shows its deck's name instead.
 *
 *   Catalogue.open(D, { tab, choose, chosen, onChoose, nones, taken })
 *   Catalogue.thumb(D, deckId, record)       -> <img> or a blank tile, as HTML
 *   Catalogue.cardsOf(D, deckId)             -> the records the deck deals as cards
 */
(function (global) {
  'use strict';

  const esc = (s) => String(s === undefined || s === null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  const deckOf = (D, id) => (D.raw.components.decks || []).find((d) => d.id === id) || null;
  /** The records a deck deals as cards: its source file's rows, through its own filter, that carry a card code. */
  function cardsOf(D, id) {
    const deck = deckOf(D, id);
    if (!deck || !global.Decks) return [];
    const ds = (D.raw.manifest.datasets || []).find((x) => x.file === deck.source);
    const rows = ds && ds.collection && D.raw[ds.key] ? D.raw[ds.key][ds.collection] : [];
    return global.Decks.cardsOfDeck(deck, rows).filter((r) => r.cardCode);
  }
  /** The plate id a record is drawn on, by its deck's own pattern ("item-{id}", "character-{cardCode|lower}"). */
  function plateId(D, id, r) {
    const deck = deckOf(D, id);
    if (!deck || !deck.plateId) return null;
    return deck.plateId.replace(/\{(\w+)(\|lower)?\}/g, (m, k, low) => { const v = String(r[k] === undefined ? '' : r[k]); return low ? v.toLowerCase() : v; });
  }
  /** The small JPEG copy of a record's plate, or null while it is not drawn. */
  function src(D, id, r, base) {
    const p = plateId(D, id, r);
    return p && D.raw.art && D.raw.art.renders && D.raw.art.renders[p] ? `${base || '../book/art/'}${p}-s.jpg` : null;
  }
  /** Which of the given decks deals this item or tool id: used to put a picture beside a card in a hero's kit. */
  function deckFor(D, id, decks) {
    for (const d of decks || ['items', 'weapons', 'armour', 'potions', 'talismans', 'tools']) if (cardsOf(D, d).some((r) => r.id === id)) return d;
    return null;
  }
  function thumb(D, id, r, cls) {
    const s = r && src(D, id, r);
    const deck = deckOf(D, id);
    return s ? `<img class="${cls || 'cat-thumb'}" src="${esc(s)}" alt="" loading="lazy">`
      : `<span class="${cls || 'cat-thumb'} cat-blank">${esc(deck ? deck.back.word : '')}</span>`;
  }

  /* ------------------------------------------------------------ particulars */

  const people = (D, id) => ((D.peoples || []).find((p) => p.id === id) || {}).name || id;
  const itemName = (D, id) => { const it = (D.raw.items.items || []).find((x) => x.id === id); return it ? it.name : id; };
  const temperament = (D, id) => ((D.raw.temperaments.temperaments || []).find((x) => x.id === id) || {}).name || '';
  const sym = (D) => D.raw.rules.currency.symbol;
  const SLOT = { hand: 'held in one hand', 'two-hand': 'needs both hands', 'off-hand': 'held in the off hand', carried: 'carried' };
  const chip = (letter, v, title) => `<span class="cat-chip" title="${esc(title)}"><b>${esc(letter)}</b>${esc(v)}</span>`;

  /** One line under a tile's name: what a card is in a few words. */
  function line(D, id, r) {
    if (id === 'characters') return `${r.calling} · ${people(D, r.people)}`;
    const worth = ` · ${r.baseValue}${sym(D)}`;
    if (id === 'weapons') return `+${r.battle || 0} in battle · ${r.massKg} kg${worth}`;
    if (id === 'armour') return `+${r.armour || 0} armour · ${r.massKg} kg${worth}`;
    if (id === 'tools') return `${r.summary || ''}${worth}`;
    if (id === 'talismans') return `holds ${r.manaCapacity || 0} mana${worth}`;
    return `${((D.raw.items.classes || []).find((c) => c.id === r.class) || {}).name || r.class} · ${r.massKg} kg${worth}`;
  }

  /** The particulars of one card, as HTML: what the card prints, read off the data. */
  /** The card itself, as it is printed in the box (docs/js/cardview.js): tap it to look closer or turn it over. */
  function cardOf(D, id, r) {
    const CV = global.CardView;
    if (!CV || !r.cardCode) return '';
    CV.use(D);
    return `<div class="cat-card">${CV.thumb(D, 'card', r.cardCode, { size: 120, list: cardsOf(D, id).map((x) => x.cardCode).filter(Boolean) })}</div>`;
  }
  function detail(D, id, r) {
    const pic = src(D, id, r);
    let h = `<div class="cat-dpic">${pic ? `<img src="${esc(pic)}" alt="">` : `<span class="cat-blank">${esc((deckOf(D, id) || { back: {} }).back.word || '')}<br><small>not drawn yet</small></span>`}</div>` +
      `<h3>${esc(r.name)} <span class="key">${esc(r.cardCode || '')}</span></h3>` +
      cardOf(D, id, r);
    if (id === 'characters') {
      h += `<p class="cat-sub">${esc(r.calling)}, ${esc(people(D, r.people))}${r.temperament ? ` · plays like a ${esc(temperament(D, r.temperament).toLowerCase())}` : ''}</p>` +
        `<div class="cat-strip">${chip('H', r.health, 'Health')}${chip('S', r.strength, 'Strength, in battle')}${chip('B', r.start.burden, 'Burden: the kilograms the hero can take on')}${chip('C', r.start.charisma, 'Charisma')}${chip('P', r.start.pace, 'Pace: hexes of a day leg')}${chip('M', r.manaCapacity || 0, 'Mana held in the body')}${chip('I', r.start.wisdom, 'Wisdom')}${chip(sym(D), r.startingGold, 'Coin: the purse you start with')}</div>` +
        `<ul class="cat-list">${(r.traits || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` +
        ((r.startsWith || []).length ? `<p><b>Comes with:</b> ${r.startsWith.map((x) => esc(itemName(D, x))).join(', ')}</p>` : '') +
        (r.story ? `<p class="cat-story">${esc(r.story)}</p>` : '');
      return h;
    }
    if (id === 'tools') {
      h += `<p class="cat-sub">${esc(r.summary || '')}</p>` +
        `<div class="cat-strip">${chip('W', r.baseWear, 'Wear: how many uses it has in it')}${chip(sym(D), r.baseValue, 'What it is worth')}</div>` +
        `<p><b>Made at:</b> ${esc(D.name ? D.name('building', r.madeAt) : r.madeAt)}${(r.enables || []).length ? ` · <b>for:</b> ${r.enables.map((x) => esc(D.name ? D.name('recipe', x) : x)).join(', ')}` : ''}</p>` +
        (r.story ? `<p class="cat-story">${esc(r.story)}</p>` : '');
      return h;
    }
    const cls = ((D.raw.items.classes || []).find((c) => c.id === r.class) || {});
    const strip = [r.battle ? chip('+', r.battle, 'Battle: added to your battle total') : '', r.armour ? chip('A', r.armour, 'Armour: added to your battle total') : '',
      chip('kg', r.massKg, 'Weight: comes off the burden track when carried'), r.wear !== undefined ? chip('W', r.wear, 'Wear: knocked down as it is used; at 0 it is gone') : '',
      r.uses !== undefined ? chip('K', r.uses, 'Capacity: what it holds') : '', r.manaCapacity ? chip('M', r.manaCapacity, 'Mana it stores') : '', chip(sym(D), r.baseValue, 'What it is worth')].join('');
    h += `<p class="cat-sub">${esc(cls.name || r.class)}${r.slot ? ` · ${esc(SLOT[r.slot] || `worn on the ${r.slot}`)}` : ''}</p><div class="cat-strip">${strip}</div>` +
      `<ul class="cat-list">${(r.effects || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` +
      (cls.summary ? `<p class="key">${esc(cls.summary)}</p>` : '');
    return h;
  }

  /* ------------------------------------------------------------ the browser */

  const TITLES = { characters: 'Characters', items: 'Items', weapons: 'Weapons', armour: 'Armour', tools: 'Tools', talismans: 'Talismans', potions: 'Potions' };
  /** The tabs: characters, then the decks a kit is chosen from, then the talismans to look at. */
  function tabs(D) {
    const kit = (D.raw.rules.heroes && D.raw.rules.heroes.startingKit && D.raw.rules.heroes.startingKit.decks) || [];
    return ['characters', ...kit, 'potions', 'talismans'].filter((x, i, a) => a.indexOf(x) === i && deckOf(D, x));
  }

  let el = null;
  /**
   * Open the catalogue. opts: tab (a deck id); choose (true: a Choose button, and only that tab);
   * chosen (the id chosen now); onChoose(id); nones (choices that are no card, each { id, label, short, says },
   * e.g. 'Dealt from the deck'); taken (ids nobody may choose, with why).
   */
  function open(D, opts) {
    const o = opts || {};
    const doc = global.document;
    if (!el) { el = doc.createElement('div'); el.className = 'catalogue'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'The catalogue'); doc.body.append(el); }
    let tab = o.tab || 'characters';
    const all = tabs(D);
    let shown = null;
    const show = (id) => {
      const r = cardsOf(D, tab).find((x) => x.id === id);
      const n = !r && (o.nones || []).find((x) => x.id === id);
      const pane = el.querySelector('.cat-detail');
      if (!r && !n) return;
      if (n) { pane.innerHTML = `<div class="cat-dpic"><span class="cat-blank">${esc(n.short || '')}</span></div><h3>${esc(n.label)}</h3><p>${esc(n.says || '')}</p>${o.choose ? `<p><button class="go" data-cchoose="${esc(n.id)}">${n.id === o.chosen ? 'Chosen' : 'Choose this'}</button></p>` : ''}`; shown = n.id; }
      else {
        const why = (o.taken || {})[id];
        pane.innerHTML = detail(D, tab, r) + (o.choose ? `<p>${why ? `<span class="key">${esc(why)}</span>` : `<button class="go" data-cchoose="${esc(id)}">${id === o.chosen ? 'Chosen' : 'Choose this'}</button>`}</p>` : '');
        shown = id;
      }
      for (const b of pane.querySelectorAll('[data-cchoose]')) b.onclick = () => { close(); if (o.onChoose) o.onChoose(b.dataset.cchoose); };
      for (const x of el.querySelectorAll('.cat-tile')) x.classList.toggle('on', x.dataset.cid === String(shown));
    };
    const draw = () => {
      const list = cardsOf(D, tab);
      el.innerHTML = `<div class="cat-sheet"><button class="close" data-cclose title="Close (Esc)" aria-label="Close">×</button>` +
        `<h2>${o.choose ? `Choose ${tab === 'characters' ? 'your hero' : `your ${esc(TITLES[tab] ? TITLES[tab].toLowerCase().replace(/s$/, '') : tab)}`}` : 'The catalogue'}</h2>` +
        (o.choose ? '' : `<div class="cat-tabs" role="tablist">${all.map((x) => `<button role="tab" data-ctab="${x}" class="${x === tab ? 'on' : ''}">${esc(TITLES[x] || x)} <span class="key">${cardsOf(D, x).length}</span></button>`).join('')}</div>`) +
        `<p class="key cat-hint">${o.choose ? 'Point at a card, or tap it, to read it; then choose.' : 'Point at a card, or tap it, to read what it prints.'} <a href="../index.html#${tab === 'weapons' || tab === 'armour' || tab === 'talismans' ? 'items' : tab}" target="_blank" rel="noopener">The whole of it in the explorer</a> · <a href="../kit/index.html" target="_blank" rel="noopener">Print the starting-kit sheet</a></p>` +
        `<div class="cat-body"><div class="cat-grid">` +
        (o.choose ? (o.nones || []).map((n) => `<button class="cat-tile cat-none" data-cid="${esc(n.id)}"><span class="cat-thumb cat-blank">${esc(n.short || '')}</span><b>${esc(n.label)}</b></button>`).join('') : '') +
        list.map((r) => `<button class="cat-tile${(o.taken || {})[r.id] ? ' taken' : ''}" data-cid="${esc(r.id)}" title="${esc(r.name)}">${thumb(D, tab, r)}<b>${esc(r.name)}</b><span class="key">${esc(line(D, tab, r))}</span></button>`).join('') +
        `</div><div class="cat-detail" aria-live="polite"></div></div></div>`;
      for (const b of el.querySelectorAll('[data-ctab]')) b.onclick = () => { tab = b.dataset.ctab; draw(); };
      for (const b of el.querySelectorAll('.cat-tile')) {
        b.onmouseenter = () => show(b.dataset.cid); b.onfocus = () => show(b.dataset.cid);
        b.onclick = () => { if (o.choose && shown === b.dataset.cid && !(o.taken || {})[b.dataset.cid]) { close(); if (o.onChoose) o.onChoose(b.dataset.cid); } else show(b.dataset.cid); };
      }
      el.querySelector('[data-cclose]').onclick = close;
      show(o.chosen !== undefined && o.chosen !== null ? o.chosen : (list[0] || {}).id);
    };
    el.onclick = (e) => { if (e.target === el) close(); };
    if (!el.dataset.keys) { el.dataset.keys = '1'; doc.addEventListener('keydown', (e) => { if (e.key === 'Escape' && el.style.display === 'flex') { e.stopPropagation(); close(); } }, true); }
    draw();
    el.style.display = 'flex';
    const first = el.querySelector('.cat-tile.on') || el.querySelector('.cat-tile');
    if (first) first.focus({ preventScroll: true });
  }
  function close() { if (el) el.style.display = 'none'; }

  global.Catalogue = { open, close, cardsOf, plateId, src, thumb, detail, line, deckFor, tabs };
})(typeof window !== 'undefined' ? window : globalThis);
