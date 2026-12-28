/*
 * THE BOARDS, ON SCREEN (docs/world/index.html, the bar's "Boards" button, I).
 *
 * The board game's own pieces, shown in the web game with the game's numbers
 * standing on them, so a player who has played one can read the other:
 *
 *   - the PLAYER BOARD (docs/boards/player-board.svg), the hero card in its
 *     recess and a marker in the notch of every track at the number it stands
 *     on, the score walked up its six digit columns;
 *   - the ITEMS BOARD (docs/boards/items-board.svg), the kit cards in their
 *     pockets and a pip on each card's WEAR and CAPACITY ladders;
 *   - the PRICE LEDGER (docs/ledger/price-ledger.svg), every price this seat has
 *     seen filled in pencil in the sheet's own hollow seven-segment figures, the
 *     old ones struck through, the move box written, the gaps where a market
 *     held - and under it, for the screen only, a chart and a sparkline per good
 *     (the printed game has neither);
 *   - the MINI-MAP, the town's own hex of the world opened out as a 3D table:
 *     the sheet's 61 hexes in the town's ground colour with every building
 *     standing on it as its printable model (docs/models/buildings/*.stl), to
 *     turn, zoom and pan round.
 *
 * Nothing here is typed twice. Where a rung or a figure is on the sheet comes
 * from docs/boards/geometry.js and docs/ledger/geometry.js, written by the same
 * tools that draw the sheets; how big a building is comes from
 * docs/models/buildings/index.js, written with the models. And nothing here is
 * a move: it reads the table and draws it, so an old saved game opens the same.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const E = global.Engine;
  const H = () => global.Heroes;
  const P = () => global.Prices;
  const BG = () => global.BoardGeometry;
  const LG = () => global.LedgerGeometry;
  const BM = () => global.BuildingModels;
  const ON_LEDGER = () => ((((D.raw.components || {}).marks || {}).commodity || {}).onLedger) || { size: 0.64, lift: 0.1, nameAt: 0.37, nameSize: 0.15 };

  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const money = (n) => `${n}${D.rules.currency.symbol}`;
  const inkHex = (name) => ((D.raw.palette.inks || {})[name] || {}).hex || '#6b5a45';
  const SOOT = (D.raw.palette.ink && D.raw.palette.ink.soot && D.raw.palette.ink.soot.hex) || '#2a2420';
  const GRAPHITE = '#4b4a48';
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const trackOf = (letter) => (D.raw.playerboard.tracks || []).find((x) => x.letter === letter) || null;

  /* ------------------------------------------------------------ the boards */

  /** The rung a value stands on: the nearest the track has, clamped to its ends. */
  function rungFor(rungs, value) {
    if (!rungs || !rungs.length) return null;
    const v = Number.isFinite(value) ? value : 0;
    let best = rungs[0];
    for (const r of rungs) if (Math.abs(r.value - v) < Math.abs(best.value - v)) best = r;
    return best;
  }

  /**
   * Every marker on seat `i`'s player board: [{ key, x, y, value, shown, ink, kind, title }].
   * A track's marker stands at its number, clamped to the board's 0-20; the
   * score stands one marker a digit column, ones on the right (Law: the V columns).
   */
  function playerMarkers(t, i) {
    const g = BG() && BG().player;
    if (!g) return [];
    const out = [];
    const s = t.seats[i];
    const h = s && s.hero;
    if (h && H()) {
      for (const x of H().strip(h)) {
        const tr = g.tracks.find((k) => k.letter === x.key);
        if (!tr) continue;
        const now = Math.round(Number(x.now) || 0);
        const r = rungFor(tr.rungs, now);
        const def = trackOf(x.key);
        out.push({ key: x.key, x: tr.x, y: r.y, value: x.now, shown: r.value, kind: 'bar', ink: inkHex(def ? def.ink : 'slate'),
          title: `${def ? def.name : x.label}: ${x.now}${r.value !== now ? ` (the board stops at ${r.value})` : ''}` });
      }
    }
    if (s && s.town && g.score && g.score.length) {
      const total = Math.max(0, Math.floor(E.score(s.town).total || 0));
      const def = trackOf('V');
      for (const col of g.score) {
        const d = Math.floor(total / 10 ** col.power) % 10;
        const r = rungFor(col.rungs, d);
        out.push({ key: `V${col.power}`, x: col.x, y: r.y, value: d, shown: d, kind: 'bar', ink: inkHex(def ? def.ink : 'ochre'),
          title: `Score, the ${10 ** col.power >= 1000 ? `${10 ** (col.power - 3)}k` : 10 ** col.power}s column: ${d} (score ${total})` });
      }
    }
    return out;
  }

  /** The kit as the items board holds it: [{ slot, item, card, markers }] for every pocket, empty ones included. */
  function itemSlots(t, i) {
    const g = BG() && BG().items;
    if (!g) return [];
    const s = t.seats[i], h = s && s.hero, kit = (h && h.kit) || [];
    return g.slots.map((slot, j) => {
      const k = kit[j];
      const it = k && H() ? H().itemOf(k.id) : null;
      const markers = [];
      if (k && it && slot.ladders) {
        for (const [letter, field, full] of [['W', 'wear', it.wear], ['K', 'uses', it.uses]]) {
          const lad = slot.ladders[letter];
          if (!lad || k[field] === null || k[field] === undefined) continue;
          const r = rungFor(lad.rungs, k[field]);
          const def = trackOf(letter);
          markers.push({ key: `${letter}${j}`, x: lad.x, y: r.y, value: k[field], shown: r.value, kind: 'pip', ink: inkHex(def ? def.ink : 'slate'),
            title: `${it.name}, ${def ? def.name.toLowerCase() : field}: ${k[field]}${full !== undefined && full !== null ? ` of ${full}` : ''}` });
        }
      }
      return { slot, kit: k || null, item: it, markers };
    });
  }

  /** The built card file for an item or a character, or null. */
  function cardFile(id, deckHint) {
    const C = global.Catalogue;
    if (!C) return null;
    const decks = deckHint ? [deckHint] : null;
    const deck = C.deckFor(D, id, decks || undefined);
    const r = deck && C.cardsOf(D, deck).find((x) => x.id === id);
    return r && r.cardCode ? `../cards/web/${r.cardCode}.svg` : null;
  }

  /* ------------------------------------------------------------- the ledger */

  const SEGS = { 0: 'abcdef', 1: 'bc', 2: 'abged', 3: 'abgcd', 4: 'fgbc', 5: 'afgcd', 6: 'afgedc', 7: 'abc', 8: 'abcdefg', 9: 'abcdfg' };
  /** The segments to fill for a price, right-aligned, no leading noughts: ['', 'bc', 'abged'] for 12. */
  function litSegments(n, digits) {
    const s = String(Math.max(0, Math.round(n)));
    const out = Array(digits).fill('');
    for (let k = 0; k < Math.min(digits, s.length); k++) out[digits - 1 - k] = SEGS[s[s.length - 1 - k]];
    return out;
  }

  /**
   * The ledger at `place` as seat `i` has seen it, laid out the way the sheet is
   * filled in: { name, live, round, markets: n, sheets: [{ cols: [{ id, name,
   * cells: [{ row, price, move, struck }] }] }], game }. A row is a round; a
   * figure is written only when the price changed, and every written figure but
   * the last in a column is struck (data/ledger.json column.reads).
   */
  function ledgerSheet(t, i, place) {
    const g = LG();
    if (!g) return null;
    const seen = new Set(((t.seats[i].sighted || {})[place]) || []);
    const rows = ((t.ledgers || {})[place] || []).filter((r) => seen.has(r.round));
    const live = P() ? P().live(t, i, place) : false;
    if (!rows.length && !live) return null;
    const ids = [];
    for (const r of rows) for (const id of Object.keys(r.bands)) if (!ids.includes(id)) ids.push(id);
    const cols = ids.map((id) => {
      const cells = [];
      let last = null;
      for (const r of rows) {
        if (!(id in r.bands) || r.round < 1 || r.round > g.rows) continue;
        const price = E.priceOf({ market: { bands: r.bands } }, id).base;
        const move = (r.moves && r.moves[id]) || 0;
        const write = last === null || price !== last;
        cells.push({ row: r.round, price: write ? price : null, move, struck: false });
        if (write) last = price;
      }
      const written = cells.filter((c) => c.price !== null);
      written.slice(0, -1).forEach((c) => { c.struck = true; });
      return { id, name: D.name('commodity', id), cells, now: written.length ? written[written.length - 1].price : null };
    });
    const per = g.game >= 0 ? g.cols - 1 : g.cols;
    const sheets = [];
    for (let k = 0; k < Math.max(1, cols.length); k += per) sheets.push({ cols: cols.slice(k, k + per) });
    const w = t.wild && t.wild[place];
    const game = live && w && Number.isFinite(w.n) ? { row: clamp(t.round, 1, g.rows), n: w.n } : null;
    return { place, name: P() ? P().placeName(place) : place, live, round: t.round, rows: rows.length, markets: cols.length, sheets, game };
  }

  /** A seeded wobble, so a pencil stroke is the same stroke every time it is drawn. */
  function wobble(seed) {
    let a = 2166136261;
    for (const c of String(seed)) a = Math.imul(a ^ c.charCodeAt(0), 16777619);
    return () => { a = Math.imul(a ^ (a >>> 15), 2246822507); a = Math.imul(a ^ (a >>> 13), 3266489909); return ((a ^= a >>> 16) >>> 0) / 4294967296; };
  }

  /** The pencil on the sheet, as SVG in the sheet's own units. */
  function ledgerInk(sheet, game) {
    const g = LG();
    const out = [];
    const segAt = (x, y, k) => `<path d="${g.segments[k]}" transform="translate(${x.toFixed(2)} ${y.toFixed(2)})"/>`;
    const groupW = g.digits * g.digitW + (g.digits - 1) * g.digitGap;
    sheet.cols.forEach((col, ci) => {
      const cx = g.colX[ci];
      /* the good's picture in the seat, where its token would stand, and its name
         pencilled small under it (components.json marks.commodity.onLedger) */
      const seatX = cx + g.colW / 2, f = g.seat.flats, on = ON_LEDGER();
      const side = f * on.size, top = g.seat.y - f * on.lift - side / 2;
      out.push(`<image class="tb-seaticon" href="../art/icons/commodity-${esc(col.id)}.svg" x="${(seatX - side / 2).toFixed(1)}" y="${top.toFixed(1)}" width="${side.toFixed(1)}" height="${side.toFixed(1)}"><title>${esc(col.name)}</title></image>`);
      const nameW = Math.min(f * 0.74, col.name.length * f * 0.085);
      out.push(`<text class="tb-seatname" x="${seatX.toFixed(1)}" y="${(g.seat.y + f * on.nameAt).toFixed(1)}" font-size="${(f * on.nameSize).toFixed(1)}" text-anchor="middle" textLength="${nameW.toFixed(1)}" lengthAdjust="spacingAndGlyphs">${esc(col.name)}</text>`);
      for (const c of col.cells) {
        const y = g.top + (c.row - 1) * g.rowH + g.rowPad;
        const gx = cx + g.pad;
        if (c.price !== null) {
          const lit = litSegments(c.price, g.digits);
          lit.forEach((segs, d) => { for (const k of segs) out.push(segAt(gx + d * (g.digitW + g.digitGap), y, k).replace('<path', '<path class="tb-fill"')); });
          if (c.struck) {
            const r = wobble(`${col.id}:${c.row}`);
            const x0 = gx - g.pad * 0.35, x1 = gx + groupW + g.pad * 0.35;
            const y0 = y + g.digitH * (0.44 + r() * 0.12), y1 = y + g.digitH * (0.4 + r() * 0.12), ym = (y0 + y1) / 2 + (r() - 0.5) * g.digitH * 0.08;
            out.push(`<path class="tb-strike" d="M ${x0.toFixed(1)},${y0.toFixed(1)} Q ${((x0 + x1) / 2).toFixed(1)},${ym.toFixed(1)} ${x1.toFixed(1)},${y1.toFixed(1)}" stroke-width="${(g.digitH * 0.085).toFixed(1)}"/>`);
          }
        }
        /* the move box: a number of places, or a dash if it held */
        const bx = cx + g.colW - g.pad - g.move.w;
        const word = c.move > 0 ? `+${c.move}` : c.move < 0 ? `−${-c.move}` : '–';
        out.push(`<text class="tb-move" x="${(bx + g.move.w / 2).toFixed(1)}" y="${(y + g.move.dy + g.move.h * 0.8).toFixed(1)}" font-size="${(g.move.h * 0.85).toFixed(1)}" text-anchor="middle">${word}</text>`);
      }
    });
    if (game && g.game >= 0) {
      const cx = g.colX[g.game], y = g.top + (game.row - 1) * g.rowH + g.rowPad, gx = cx + g.pad;
      litSegments(game.n, g.digits).forEach((segs, d) => { for (const k of segs) out.push(segAt(gx + d * (g.digitW + g.digitGap), y, k).replace('<path', '<path class="tb-fill"')); });
    }
    return out.join('');
  }

  /* -------------------------------------------- charts (the screen's alone) */

  function spark(history, w = 110, h = 28) {
    if (!history || history.length < 1) return '<span class="tb-spark none">no history</span>';
    const r0 = history[0].round, r1 = history[history.length - 1].round, span = Math.max(1, r1 - r0);
    const lo = Math.min(...history.map((p) => p.price)), hi = Math.max(...history.map((p) => p.price)), rng = Math.max(1, hi - lo);
    const x = (r) => 2 + ((r - r0) / span) * (w - 6), y = (p) => h - 3 - ((p - lo) / rng) * (h - 6);
    const parts = [[]];
    history.forEach((p, k) => { if (k && p.round - history[k - 1].round > 1) parts.push([]); parts[parts.length - 1].push(p); });
    const lines = parts.map((seg) => (seg.length > 1 ? `<polyline points="${seg.map((p) => `${x(p.round).toFixed(1)},${y(p.price).toFixed(1)}`).join(' ')}"/>` : `<circle class="dot" cx="${x(seg[0].round).toFixed(1)}" cy="${y(seg[0].price).toFixed(1)}" r="1.4"/>`)).join('');
    const last = history[history.length - 1];
    const title = `Rounds ${r0} to ${r1}: lowest ${money(lo)}, highest ${money(hi)}`;
    return `<svg class="tb-spark" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${esc(title)}"><title>${esc(title)}</title>${lines}<circle class="now" cx="${x(last.round).toFixed(1)}" cy="${y(last.price).toFixed(1)}" r="2.4"/></svg>`;
  }

  /** One good's price over the game: a step line (a price holds until it moves), a dot on every morning seen. */
  function chart(line, rounds, now) {
    const W = 640, Hh = 230, L = 44, Rr = 14, T = 16, B = 30;
    const hist = line.history || [];
    if (!hist.length) return '<p class="key">No price seen for this good yet.</p>';
    const lo0 = Math.min(...hist.map((p) => p.price)), hi0 = Math.max(...hist.map((p) => p.price));
    const pad = Math.max(2, Math.ceil((hi0 - lo0) * 0.15));
    const lo = Math.max(0, lo0 - pad), hi = hi0 + pad;
    const maxR = Math.max(now, hist[hist.length - 1].round, 2);
    const x = (r) => L + ((r - 1) / Math.max(1, Math.min(rounds, maxR) - 1)) * (W - L - Rr);
    const y = (p) => T + (1 - (p - lo) / Math.max(1, hi - lo)) * (Hh - T - B);
    const ticks = [];
    /* a round step for the price lines (1, 2, 5, 10, 20 ...), so prices that move in fives read 15, 20, 25 and not 15, 18, 21 */
    const rawY = Math.max(1, (hi - lo) / 5), magY = 10 ** Math.floor(Math.log10(rawY));
    const stepY = [1, 2, 5, 10].map((m) => m * magY).find((v) => v >= rawY);
    for (let v = Math.ceil(lo / stepY) * stepY; v <= hi; v += stepY) ticks.push(v);
    const grid = ticks.map((v) => `<line class="grid" x1="${L}" x2="${W - Rr}" y1="${y(v).toFixed(1)}" y2="${y(v).toFixed(1)}"/><text class="ax" x="${L - 6}" y="${(y(v) + 4).toFixed(1)}" text-anchor="end">${v}</text>`).join('');
    const xt = [];
    const stepX = Math.max(1, Math.ceil(Math.min(rounds, maxR) / 8));
    for (let r = 1; r <= Math.min(rounds, maxR); r += stepX) xt.push(r);
    const xticks = xt.map((r) => `<text class="ax" x="${x(r).toFixed(1)}" y="${Hh - 10}" text-anchor="middle">${r}</text>`).join('');
    /* the step line, broken where nobody of yours was there to see */
    let d = '';
    hist.forEach((p, k) => {
      const prev = hist[k - 1];
      if (!prev || p.round - prev.round > 1) d += ` M ${x(p.round).toFixed(1)},${y(p.price).toFixed(1)}`;
      else d += ` H ${x(p.round).toFixed(1)} V ${y(p.price).toFixed(1)}`;
    });
    const gaps = [];
    hist.forEach((p, k) => { const prev = hist[k - 1]; if (prev && p.round - prev.round > 1) gaps.push(`<rect class="unseen" x="${x(prev.round).toFixed(1)}" y="${T}" width="${(x(p.round) - x(prev.round)).toFixed(1)}" height="${Hh - T - B}"><title>Rounds ${prev.round + 1} to ${p.round - 1}: nobody of yours was there to see</title></rect>`); });
    const dots = hist.map((p) => `<circle class="pt" cx="${x(p.round).toFixed(1)}" cy="${y(p.price).toFixed(1)}" r="3"><title>Round ${p.round}: ${money(p.price)}</title></circle>`).join('');
    const label = `${line.name}: the price on every morning you saw, rounds ${hist[0].round} to ${hist[hist.length - 1].round}`;
    return `<svg class="tb-chart" viewBox="0 0 ${W} ${Hh}" role="img" aria-label="${esc(label)}"><title>${esc(label)}</title>${gaps.join('')}${grid}` +
      `<line class="axis" x1="${L}" x2="${W - Rr}" y1="${Hh - B}" y2="${Hh - B}"/>${xticks}<text class="ax" x="${W - Rr}" y="${Hh - 10 + 0}" text-anchor="end" dy="-14">round</text>` +
      `<path class="line" d="${d.trim()}"/>${dots}</svg>`;
  }

  /* ----------------------------------------------------------- the mini-map */

  const SQ3 = Math.sqrt(3);
  /** The mini-map's hexes, pointy-top, in model millimetres: [{ q, r, x, y }] inside `radius` rings. */
  function hexField(radius, flats) {
    const out = [];
    for (let q = -radius; q <= radius; q++) for (let r = -radius; r <= radius; r++) {
      if (Math.abs(q + r) > radius) continue;
      out.push({ q, r, x: flats * (q + r / 2), y: flats * (SQ3 / 2) * r });
    }
    return out.sort((a, b) => (Math.hypot(a.x, a.y) - Math.hypot(b.x, b.y)) || (Math.atan2(a.y, a.x) - Math.atan2(b.y, b.x)));
  }
  const axial = (x, y, flats) => { const r = y / (flats * SQ3 / 2); return { q: Math.round(x / flats - r / 2), r: Math.round(r) }; };

  /**
   * Stand every building and site of a town on its mini-map, nearest the middle
   * first, the biggest first, each on whole hexes and never two on one: [{ id,
   * uid, site, x, y, cells }], and the ones that did not fit. A building's cells
   * are read off its model (docs/models/buildings/index.js), so a triad takes
   * three hexes here exactly as its printed piece does.
   */
  function packTown(town, radius) {
    const M = BM();
    if (!M) return { placed: [], unplaced: [], field: [] };
    const flats = M.hexMm;
    const field = hexField(radius, flats);
    const taken = new Set();
    const key = (q, r) => `${q},${r}`;
    const inField = new Set(field.map((h) => key(h.q, h.r)));
    const items = []
      .concat((town.buildings || []).map((b) => ({ id: b.id, uid: b.uid, site: false })))
      .concat((town.sites || []).map((s) => ({ id: s.id, uid: s.uid, site: true })));
    items.sort((a, b) => ((M.buildings[b.id] || { cells: [] }).cells.length - (M.buildings[a.id] || { cells: [] }).cells.length) || a.site - b.site || (a.uid || 0) - (b.uid || 0));
    const placed = [], unplaced = [];
    for (const it of items) {
      const m = M.buildings[it.id];
      if (!m) { unplaced.push({ ...it, why: 'no model' }); continue; }
      const cells = m.cells.map(([cx, cz]) => [cx * M.mmPerM, -cz * M.mmPerM]);
      let done = false;
      for (const h of field) {
        const ox = h.x - cells[0][0], oy = h.y - cells[0][1];
        const at = cells.map(([cx, cy]) => axial(cx + ox, cy + oy, flats));
        if (at.every((a) => inField.has(key(a.q, a.r)) && !taken.has(key(a.q, a.r)))) {
          at.forEach((a) => taken.add(key(a.q, a.r)));
          placed.push({ ...it, x: ox, y: oy, cells: at, heightMm: m.heightMm });
          done = true;
          break;
        }
      }
      if (!done) unplaced.push({ ...it, why: 'no room' });
    }
    return { placed, unplaced, field };
  }

  /** A binary STL as a three.js BufferGeometry, in the file's own millimetres, z up. */
  function parseStl(THREE, buf) {
    const dv = new DataView(buf);
    const n = dv.getUint32(80, true);
    const pos = new Float32Array(n * 9), nor = new Float32Array(n * 9);
    for (let i = 0; i < n; i++) {
      const o = 84 + i * 50;
      const nx = dv.getFloat32(o, true), ny = dv.getFloat32(o + 4, true), nz = dv.getFloat32(o + 8, true);
      for (let v = 0; v < 3; v++) {
        const p = o + 12 + v * 12, k = i * 9 + v * 3;
        pos[k] = dv.getFloat32(p, true); pos[k + 1] = dv.getFloat32(p + 4, true); pos[k + 2] = dv.getFloat32(p + 8, true);
        nor[k] = nx; nor[k + 1] = ny; nor[k + 2] = nz;
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    return g;
  }

  /* ------------------------------------------------------------- the panel */

  const TABS = [['player', 'Player board'], ['items', 'Items board'], ['ledger', 'Price ledger'], ['minimap', 'Mini-map (3D)']];

  function mount(o) {
    const doc = global.document;
    const host = doc.createElement('div');
    host.className = 'panel tboards';
    host.setAttribute('role', 'dialog');
    host.setAttribute('aria-label', 'The boards');
    doc.body.appendChild(host);
    const icon = (k) => (global.Looks ? global.Looks.icon(k) : '');
    let state = null; // { tab, place, sheet, good }
    let three = null; // the mini-map's renderer while it is open
    const stl = new Map(); // id -> Promise<BufferGeometry>
    const t = () => o.table(), me = () => o.me();

    function open(tab) {
      state = { tab: tab || (state && state.tab) || 'player', sheet: 0, ...(state || {}), ...(tab ? { tab } : {}) };
      if (o.onOpen) o.onOpen();
      draw();
    }
    function close() { state = null; stopThree(); host.style.display = 'none'; }
    const isOpen = () => !!state;

    /* ---- a board with markers: built once per tab, the markers moved in place after */
    function markerSvg(m) {
      const g = BG().player;
      const mk = g.mark;
      const shape = m.kind === 'pip'
        ? `<circle r="${(mk * 0.42).toFixed(1)}" fill="${m.ink}" stroke="${SOOT}" stroke-width="3"/><circle r="${(mk * 0.16).toFixed(1)}" cx="${(-mk * 0.12).toFixed(1)}" cy="${(-mk * 0.12).toFixed(1)}" fill="#fff" opacity=".35"/>`
        : `<rect x="${(-mk * 0.48).toFixed(1)}" y="${(-mk * 0.3).toFixed(1)}" width="${(mk * 0.96).toFixed(1)}" height="${(mk * 0.6).toFixed(1)}" rx="${(mk * 0.12).toFixed(1)}" fill="${m.ink}" stroke="${SOOT}" stroke-width="3"/><rect x="${(-mk * 0.4).toFixed(1)}" y="${(-mk * 0.24).toFixed(1)}" width="${(mk * 0.8).toFixed(1)}" height="${(mk * 0.14).toFixed(1)}" rx="3" fill="#fff" opacity=".3"/>`;
      return `<g class="tb-marker" data-mk="${esc(m.key)}" style="transform: translate(${m.x}px, ${m.y}px)"><title>${esc(m.title)}</title>${shape}</g>`;
    }
    function placeMarkers(svg, markers) {
      const layer = svg.querySelector('.tb-markers');
      const seen = new Set();
      for (const m of markers) {
        seen.add(m.key);
        let el = layer.querySelector(`[data-mk="${m.key}"]`);
        if (!el) { layer.insertAdjacentHTML('beforeend', markerSvg(m)); continue; }
        const tf = `translate(${m.x}px, ${m.y}px)`;
        if (el.style.transform !== tf) el.style.transform = tf;
        const ti = el.querySelector('title');
        if (ti && ti.textContent !== m.title) ti.textContent = m.title;
      }
      layer.querySelectorAll('[data-mk]').forEach((el) => { if (!seen.has(el.dataset.mk)) el.remove(); });
    }
    /* A card in its recess: laid over the sheet as a page element, placed in
       per cent of the sheet, rather than drawn inside its SVG - a built card
       loads its own plate, which an SVG <image> will not do, and an SVG
       foreignObject is not placed alike in every browser. */
    function cardIn(slot, vb, file, fallbackStyle, label) {
      const inset = Math.min(slot.w, slot.h) * 0.035;
      const pc = (v, of) => `${((v / of) * 100).toFixed(3)}%`;
      const style = `left:${pc(slot.x + inset, vb[0])};top:${pc(slot.y + inset, vb[1])};width:${pc(slot.w - 2 * inset, vb[0])};height:${pc(slot.h - 2 * inset, vb[1])}`;
      const inner = file
        ? `<object type="image/svg+xml" data="${esc(file)}" aria-label="${esc(label)}" tabindex="-1"></object>`
        : `<div class="tb-face" style="${fallbackStyle !== null ? fallbackStyle || '' : 'display:grid;place-content:center;text-align:center;padding:6%;font:600 1em/1.3 Georgia,serif;color:#E7DDC8;background:#2a2622'}">${fallbackStyle !== null ? '' : `${esc(label)}<br><small>card not drawn yet</small>`}</div>`;
      return `<div class="tb-card" style="${style}" title="${esc(label)}">${inner}</div>`;
    }

    function playerTab() {
      const g = BG() && BG().player;
      if (!g) return '<p>The player board has not been built into this copy of the game.</p>';
      const s = t().seats[me()], h = s.hero;
      const C = H() && h ? H().charOf(h.id) : null;
      const drawn = !!(h && H().drawn(h)), file = C && C.cardCode && drawn ? `../cards/web/${C.cardCode}.svg` : null;
      const card = h && g.figure ? cardIn(g.figure, g.viewBox, file, drawn ? `background-image:url(../book/art/${h.plate}-s.jpg)` : null, `${h.name}, ${h.calling}`) : '';
      const note = h
        ? `<p class="key">Your hero's card stands in the recess and every marker is in the notch of the number it stands on, as on the printed board. When a number changes in play, its marker slides to the new notch. The score climbs the six digit columns, ones on the right.</p>`
        : `<p class="key">This table plays without heroes, so only the score columns are walked.</p>`;
      return `${note}<div class="tb-sheet tb-board"><svg class="tb-svg" viewBox="0 0 ${g.viewBox[0]} ${g.viewBox[1]}" data-board="player"><image href="../boards/${esc(g.file)}" width="${g.viewBox[0]}" height="${g.viewBox[1]}"/><g class="tb-markers"></g></svg>${card}</div>`;
    }

    function itemsTab() {
      const g = BG() && BG().items;
      if (!g) return '<p>The items board has not been built into this copy of the game.</p>';
      const s = t().seats[me()], h = s.hero;
      if (!h) return '<p>This table plays without heroes, so nobody carries a kit.</p>';
      const slots = itemSlots(t(), me());
      const cards = slots.map((x) => (x.item ? cardIn(x.slot, g.viewBox, cardFile(x.kit.id), '', x.item.name) : '')).join('');
      const list = slots.filter((x) => x.item).map((x) => `<li><b>${esc(x.item.name)}</b>${x.kit.wear !== null ? ` · wear ${x.kit.wear}${x.item.wear ? ` of ${x.item.wear}` : ''}` : ''}${x.kit.uses !== null ? ` · ${x.kit.uses} of ${x.item.uses} left` : ''}</li>`).join('');
      return `<p class="key">Your kit, one card a pocket. The pip on a card's W ladder is its wear, knocked down a rung each time it is used; the pip on its K ladder is what a container still holds.</p>` +
        `<div class="tb-sheet tb-board"><svg class="tb-svg" viewBox="0 0 ${g.viewBox[0]} ${g.viewBox[1]}" data-board="items"><image href="../boards/${esc(g.file)}" width="${g.viewBox[0]}" height="${g.viewBox[1]}"/><g class="tb-markers"></g></svg>${cards}</div>` +
        (list ? `<ul class="tb-kitlist">${list}</ul>` : '<p class="key">Nothing in the kit pockets.</p>');
    }

    function ledgerTab() {
      const g = LG();
      if (!g || !P()) return '<p>The price ledger has not been built into this copy of the game.</p>';
      const known = P().known(t(), me());
      if (!known.length) return '<p>No market seen yet. Your own town\'s market, or one your trader stands in, fills a ledger here.</p>';
      if (!known.find((k) => k.place === state.place)) { state.place = known[0].place; state.sheet = 0; }
      const L = ledgerSheet(t(), me(), state.place);
      let html = `<p class="tb-places">${known.map((k) => `<button class="chip" aria-pressed="${k.place === state.place}" data-place="${esc(k.place)}">${esc(k.name)}</button>`).join(' ')}</p>`;
      if (!L) return html + '<p>Nothing written on this ledger yet.</p>';
      state.sheet = clamp(state.sheet || 0, 0, L.sheets.length - 1);
      const sh = L.sheets[state.sheet];
      html += `<p class="key">The ledger at ${esc(L.name)} as you have seen it: one row a round, a figure pencilled in only when the price changed, the old figure struck through, and the move box written every morning you were there (a dash when it held). ${L.live ? 'You are there today.' : 'You are not there today, so it stops at the last morning somebody of yours saw.'}</p>`;
      if (L.sheets.length > 1) html += `<p class="tb-places">${L.sheets.map((x, k) => `<button class="chip" aria-pressed="${k === state.sheet}" data-sheet="${k}">Sheet ${k + 1}</button>`).join(' ')} <span class="key">${L.markets} goods, ${g.game >= 0 ? g.cols - 1 : g.cols} to a sheet, as the printed ledger has it</span></p>`;
      html += `<div class="tb-sheet tb-ledger"><svg class="tb-svg" viewBox="0 0 ${g.viewBox[0]} ${g.viewBox[1]}"><defs><pattern id="tb-pencil" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><rect width="5" height="5" fill="${GRAPHITE}" opacity=".55"/><line x1="0" y1="1" x2="5" y2="1" stroke="${GRAPHITE}" stroke-width="2.2"/></pattern></defs>` +
        `<image href="../ledger/${esc(g.file)}" width="${g.viewBox[0]}" height="${g.viewBox[1]}"/><g class="tb-pencilled">${ledgerInk(sh, state.sheet === 0 ? L.game : null)}</g></svg></div>`;
      /* the screen's own: a chart and a sparkline a good */
      const b = P().board(t(), me(), state.place);
      const lines = (b ? b.lines : []).filter((l) => l.seated);
      if (lines.length) {
        if (!lines.find((l) => l.id === state.good)) state.good = lines[0].id;
        const pick = lines.find((l) => l.id === state.good);
        html += `<h3>Price charts <span class="key">on screen only: the printed ledger has none</span></h3>` +
          `<div class="tb-sparks">${lines.map((l) => `<button class="tb-sparkrow" aria-pressed="${l.id === state.good}" data-good="${esc(l.id)}"><span class="tb-sname">${esc(l.name)}</span><b>${money(l.price)}</b>${spark(l.history)}</button>`).join('')}</div>` +
          `<figure class="tb-chartfig">${chart(pick, D.rules.victory.gameLengthRounds, t().round)}<figcaption class="key">${esc(pick.name)} at ${esc(L.name)}: a flat stretch is a price that held, a shaded one is rounds nobody of yours was there.</figcaption></figure>`;
      }
      return html;
    }

    function minimapTab() {
      const s = t().seats[me()], tw = s.town;
      const terr = (tw.terrain && tw.terrain[0]) || 'grassland';
      const tdef = (D.raw.terrain.terrains || []).find((x) => x.id === terr);
      const radius = ((D.raw.components.minimap && D.raw.components.minimap.cellsPerSide) || 5) - 1;
      const pk = packTown(tw, radius);
      state.pack = pk;
      const n = pk.placed.filter((x) => !x.site).length, sites = pk.placed.filter((x) => x.site).length;
      const missing = pk.unplaced.length ? `<p class="key">Not on the map: ${pk.unplaced.map((x) => `${esc(D.name('building', x.id))} (${x.why === 'no room' ? 'no room left' : 'no model yet'})`).join(', ')}.</p>` : '';
      return `<p class="key">${esc(s.name)}'s hex of the world, opened out: ${tdef ? esc(tdef.name.toLowerCase()) : esc(terr)}, ${pk.field.length} hexes, with ${n} building${n === 1 ? '' : 's'}${sites ? ` and ${sites} going up (shown faint)` : ''} standing on it as the printable models. Drag to turn it, scroll or pinch to zoom, right-drag or two fingers to pan.</p>` +
        `<div class="tb-3d"><canvas class="tb-canvas" aria-label="The town's mini-map in 3D"></canvas><div class="tb-3dname" aria-live="polite"></div><button class="tb-3dreset" title="Put the view back">Reset view</button></div>${missing}`;
    }

    /* ---- the 3D table */
    function stopThree() {
      if (!three) return;
      cancelAnimationFrame(three.raf);
      three.off();
      three.renderer.dispose();
      three.scene.traverse((x) => { if (x.material) x.material.dispose(); if (x.geometry && !x.userData.shared) x.geometry.dispose(); });
      three = null;
    }
    function loadStl(THREE, id) {
      if (!stl.has(id)) {
        stl.set(id, fetch(`../models/buildings/${id}.stl`).then((r) => { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); }).then((b) => parseStl(THREE, b)).catch(() => null));
      }
      return stl.get(id);
    }
    function startThree() {
      const THREE = global.THREE, M = BM();
      const canvas = host.querySelector('.tb-canvas');
      if (!THREE || !M || !canvas) return;
      stopThree();
      const s = t().seats[me()], tw = s.town;
      const terr = (tw.terrain && tw.terrain[0]) || 'grassland';
      const tdef = (D.raw.terrain.terrains || []).find((x) => x.id === terr);
      const pk = state.pack || packTown(tw, 4);
      /* a browser with 3D drawing switched off (some work machines, some test browsers) gets a sentence, not a blank box */
      const no3d = () => { const box = canvas.parentNode; if (box) box.innerHTML = '<p class="tb-no3d">This browser has 3D drawing switched off, so the mini-map cannot be shown here. The other three boards work without it.</p>'; };
      let gl = null;
      try { const c = global.document.createElement('canvas'); gl = c.getContext('webgl2') || c.getContext('webgl'); } catch (e) { gl = null; }
      if (!gl) { no3d(); return; }
      let renderer;
      try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true }); }
      catch (e) { no3d(); return; }
      renderer.setPixelRatio(Math.min(2, global.devicePixelRatio || 1));
      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(38, 1, 1, 4000);
      scene.add(new THREE.HemisphereLight(0xfff6e4, 0x5a4a38, 0.95));
      const sun = new THREE.DirectionalLight(0xffffff, 1.1);
      sun.position.set(-120, 220, 140);
      scene.add(sun);
      const flats = M.hexMm, rad = flats / SQ3;
      /* the field: one hexagonal slab a cell, the ground's flat colour, a hair apart so the grid shows */
      const ground = new THREE.Color(tdef ? tdef.colour : '#8fae5d');
      const hexGeo = new THREE.CylinderGeometry(rad * 0.985, rad * 0.985, 2, 6);
      hexGeo.userData = {};
      const field = new THREE.Group();
      pk.field.forEach((hx, k) => {
        const c = ground.clone().offsetHSL(0, 0, ((k * 7919) % 13) / 13 * 0.05 - 0.025);
        const m = new THREE.Mesh(hexGeo, new THREE.MeshStandardMaterial({ color: c, roughness: 0.95 }));
        m.userData.shared = true;
        m.position.set(hx.x, -1, -hx.y);
        field.add(m);
      });
      scene.add(field);
      const edge = new THREE.LineSegments(new THREE.EdgesGeometry(hexGeo), new THREE.LineBasicMaterial({ color: SOOT, transparent: true, opacity: 0.35 }));
      pk.field.forEach((hx) => { const e = edge.clone(); e.userData.shared = true; e.position.set(hx.x, -1, -hx.y); scene.add(e); });
      /* the buildings: their printed models, as grey as a fresh print, a site as a ghost of itself */
      const resin = new THREE.Color('#d9cdb4');
      const pickable = [];
      for (const b of pk.placed) {
        loadStl(THREE, b.id).then((geo) => {
          if (!geo || !three || three.scene !== scene) return;
          const mat = new THREE.MeshStandardMaterial({ color: b.site ? new THREE.Color('#bfb6a3') : resin, roughness: 0.75, metalness: 0.02, transparent: b.site, opacity: b.site ? 0.38 : 1, depthWrite: !b.site });
          const mesh = new THREE.Mesh(geo, mat);
          mesh.userData.shared = true;
          mesh.rotation.x = -Math.PI / 2;
          mesh.position.set(b.x, 0, -b.y);
          mesh.userData.name = `${D.name('building', b.id)}${b.site ? ' (going up)' : ''}`;
          scene.add(mesh);
          pickable.push(mesh);
          three.dirty = true;
        });
      }
      /* the view: turned round the middle of the field */
      const view = { theta: 0.6, phi: 0.95, dist: rad * 22, tx: 0, tz: 0 };
      const home = { ...view };
      const fit = () => {
        const w = canvas.clientWidth || 600, h = canvas.clientHeight || 400;
        renderer.setSize(w, h, false);
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
      };
      const place = () => {
        view.phi = clamp(view.phi, 0.12, 1.45);
        view.dist = clamp(view.dist, rad * 4, rad * 60);
        const sp = Math.sin(view.phi);
        camera.position.set(view.tx + view.dist * sp * Math.sin(view.theta), view.dist * Math.cos(view.phi), view.tz + view.dist * sp * Math.cos(view.theta));
        camera.lookAt(view.tx, 0, view.tz);
      };
      const ptrs = new Map();
      let drag = null;
      const onDown = (e) => { canvas.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY }); drag = { pan: e.button === 2 || e.shiftKey || ptrs.size > 1 }; };
      const onUp = (e) => { ptrs.delete(e.pointerId); if (!ptrs.size) drag = null; else drag = { pan: true }; };
      const onMove = (e) => {
        const before = ptrs.get(e.pointerId);
        if (!before) { hover(e); return; }
        const dx = e.clientX - before.x, dy = e.clientY - before.y;
        if (ptrs.size === 2) {
          const [a, b] = [...ptrs.values()];
          const d0 = Math.hypot(a.x - b.x, a.y - b.y);
          ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
          const [c, d] = [...ptrs.values()];
          const d1 = Math.hypot(c.x - d.x, c.y - d.y);
          if (d0 > 0 && d1 > 0) view.dist *= d0 / d1;
        } else ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
        if (drag && drag.pan) {
          const k = view.dist / (canvas.clientHeight || 400) * 0.9;
          const c = Math.cos(view.theta), s2 = Math.sin(view.theta);
          view.tx += (-dx * c - dy * s2) * k * (ptrs.size === 2 ? 0.5 : 1);
          view.tz += (dx * s2 - dy * c) * k * (ptrs.size === 2 ? 0.5 : 1);
          const lim = rad * 14;
          view.tx = clamp(view.tx, -lim, lim); view.tz = clamp(view.tz, -lim, lim);
        } else if (drag) { view.theta -= dx * 0.008; view.phi -= dy * 0.008; }
        three.dirty = true;
      };
      const onWheel = (e) => { e.preventDefault(); view.dist *= Math.exp(e.deltaY * 0.0015); three.dirty = true; };
      const onCtx = (e) => e.preventDefault();
      const ray = new THREE.Raycaster(), v2 = new THREE.Vector2();
      const label = host.querySelector('.tb-3dname');
      function hover(e) {
        const r = canvas.getBoundingClientRect();
        v2.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
        ray.setFromCamera(v2, camera);
        const hit = ray.intersectObjects(pickable, false)[0];
        const name = hit ? hit.object.userData.name : '';
        if (label.textContent !== name) label.textContent = name;
      }
      canvas.addEventListener('pointerdown', onDown);
      canvas.addEventListener('pointermove', onMove);
      canvas.addEventListener('pointerup', onUp);
      canvas.addEventListener('pointercancel', onUp);
      canvas.addEventListener('wheel', onWheel, { passive: false });
      canvas.addEventListener('contextmenu', onCtx);
      const reset = host.querySelector('.tb-3dreset');
      if (reset) reset.onclick = () => { Object.assign(view, home); three.dirty = true; };
      const ro = global.ResizeObserver ? new global.ResizeObserver(() => { fit(); if (three) three.dirty = true; }) : null;
      if (ro) ro.observe(canvas);
      three = {
        renderer, scene, dirty: true, raf: 0,
        off: () => {
          hexGeo.dispose(); edge.geometry.dispose();
          canvas.removeEventListener('pointerdown', onDown); canvas.removeEventListener('pointermove', onMove);
          canvas.removeEventListener('pointerup', onUp); canvas.removeEventListener('pointercancel', onUp);
          canvas.removeEventListener('wheel', onWheel); canvas.removeEventListener('contextmenu', onCtx);
          if (ro) ro.disconnect();
        },
      };
      fit();
      const loop = () => {
        if (!three) return;
        if (three.dirty) { three.dirty = false; place(); renderer.render(scene, camera); }
        three.raf = requestAnimationFrame(loop);
      };
      loop();
    }

    /* ---- drawing the panel */
    let built = ''; // the tab and place the body was built for, so a refresh moves markers rather than rebuilding
    function draw() {
      if (!state) return;
      const tb = t();
      if (!tb) return;
      const sig = `${state.tab}|${state.place || ''}|${state.sheet || 0}|${state.good || ''}`;
      const boardTab = state.tab === 'player' || state.tab === 'items';
      const kitSig = state.tab === 'items' ? JSON.stringify(((tb.seats[me()].hero || {}).kit || []).map((k) => k.id)) : '';
      const heroSig = state.tab === 'player' ? String(!!tb.seats[me()].hero) : '';
      if (!boardTab || built !== sig + kitSig + heroSig || host.style.display !== 'block') {
        stopThree();
        const body = state.tab === 'items' ? itemsTab() : state.tab === 'ledger' ? ledgerTab() : state.tab === 'minimap' ? minimapTab() : playerTab();
        const was = host.querySelector('.pbody'), scrolled = was && host.dataset.tab === state.tab ? was.scrollTop : 0;
        host.dataset.tab = state.tab;
        host.innerHTML = `<button class="close" data-close title="Close (Esc)" aria-label="Close">${icon('close')}</button>` +
          `<div class="pbody"><h2>The boards</h2><div class="tb-tabs" role="tablist">${TABS.map(([id, l]) => `<button role="tab" aria-selected="${state.tab === id}" data-tab="${id}">${l}</button>`).join('')}</div>${body}</div>`;
        host.style.display = 'block';
        host.querySelector('.pbody').scrollTop = scrolled;
        host.querySelector('[data-close]').onclick = close;
        host.querySelectorAll('[data-tab]').forEach((b) => { b.onclick = () => { state.tab = b.dataset.tab; draw(); }; });
        host.querySelectorAll('[data-place]').forEach((b) => { b.onclick = () => { state.place = b.dataset.place; state.sheet = 0; draw(); }; });
        host.querySelectorAll('[data-sheet]').forEach((b) => { b.onclick = () => { state.sheet = Number(b.dataset.sheet); draw(); }; });
        host.querySelectorAll('[data-good]').forEach((b) => { b.onclick = () => { state.good = b.dataset.good; draw(); }; });
        built = sig + kitSig + heroSig;
        if (state.tab === 'minimap') startThree();
      }
      if (state.tab === 'player') { const svg = host.querySelector('svg[data-board="player"]'); if (svg) placeMarkers(svg, playerMarkers(tb, me())); }
      if (state.tab === 'items') { const svg = host.querySelector('svg[data-board="items"]'); if (svg) placeMarkers(svg, itemSlots(tb, me()).flatMap((x) => x.markers)); }
    }

    /** After every move: the boards follow the table, the markers slide, the ledger and map rebuild. */
    function refresh() {
      if (!state) return;
      if (state.tab === 'player' || state.tab === 'items') draw();
      else if (state.tab === 'ledger') {
        const tb = t(), sig = `${tb.round}|${state.place}|${((tb.ledgers || {})[state.place] || []).length}|${P() ? P().known(tb, me()).map((k) => `${k.place}${k.live ? '*' : ''}`).join() : ''}`;
        if (sig !== state.ledgerSig) { state.ledgerSig = sig; built = ''; draw(); }
      }
      else if (state.tab === 'minimap') {
        const tw = t().seats[me()].town;
        const sig = JSON.stringify([(tw.buildings || []).map((b) => b.id), (tw.sites || []).map((x) => x.id)]);
        if (sig !== state.mapSig) { state.mapSig = sig; built = ''; draw(); }
      }
    }

    return { open, close, isOpen, refresh, toggle: (tab) => (state ? close() : open(tab)), key: 'i' };
  }

  global.TableBoards = { mount, playerMarkers, itemSlots, ledgerSheet, litSegments, packTown, hexField, parseStl };
})(typeof window !== 'undefined' ? window : globalThis);
