/*
 * game1 morning paper - the night told as a short paper you read over
 * breakfast (GOOD-TO-GREAT 2.7): what your town did, which prices moved, what
 * the cards did, and how the others got on, most important first, every place,
 * good and card by its name (docs/js/words.js). It reads the table and its logs
 * and writes HTML; it moves nothing.
 *
 *   const snap = Paper.snap(E, t, me);      // at dusk, before the night is played
 *   const { html } = Paper.build({ ...,  snap, from, fromT });
 *
 * Shared by the page (docs/world/) and tools/check-world.mjs, which builds a
 * paper for several nights and fails if a place id, a "#n" or a numbered menu
 * is printed on it. No DOM.
 */
(function (global) {
  'use strict';

  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  /** A drawn plate's small JPEG copy (docs/book/art/<id>-s.jpg), or null if that plate is not drawn yet. Never the PNG. */
  function plate(D, id, base) {
    const r = D.raw.art && D.raw.art.renders && D.raw.art.renders[id];
    return r ? `${base || '../book/art/'}${id}-s.jpg` : null;
  }

  /** The goods a town's market has a price for, and what each costs now. */
  function prices(E, tw) {
    const out = {};
    for (const id of Object.keys((tw.market && tw.market.stock) || {})) { try { out[id] = E.priceOf(tw, id).base; } catch (e) { /* a good the board cannot price */ } }
    return out;
  }

  /** What the night is measured against: every seat's score and log, and your market's prices, at dusk. */
  function snap(E, t, me) {
    return {
      round: t.round,
      prices: prices(E, t.seats[me].town),
      seats: t.seats.map((s) => ({ total: E.score(s.town).total, log: s.town.log.length })),
    };
  }

  /* how much a line of your town's night matters: hunger and loss first, then what got built, then the rest */
  const weight = (l) => (l.kind === 'bad' ? 0 : /finished|move in|moves in|joins|slain/i.test(l.text) ? 1 : l.kind === 'good' ? 2 : 3);

  /**
   * The paper. o: { D, E, t, me, snap, from, fromT, title, watch, money }.
   * Returns { html, plate, asks } - asks is true when a card is waiting for you.
   */
  function build(o) {
    const { D, E, t, me, snap: s0 } = o, W = global.Words, SN = global.ScoreNotes;
    const tw = t.seats[me].town, cur = o.money || ((n) => `${n}${D.rules.currency.symbol}`);
    const tidy = (x) => W.tidy(x);
    const li = (x) => `<li>${esc(x)}</li>`;
    /* the same line three times is one line, counted: "Grain is ripe. (3 times)" */
    const counted = (xs) => { const n = new Map(); for (const x of xs) n.set(x, (n.get(x) || 0) + 1); return [...n].map(([x, k]) => (k > 1 ? `${x} (${k} times)` : x)); };
    const sections = [];

    /* ---- Your town */
    const mine = tw.log.slice(o.from);
    const scored = SN.reasons(tw, o.from);
    const gained = E.score(tw).total - (s0 ? s0.seats[me].total : 0);
    const cardLine = (l) => /^Event\b/.test(l.text);
    const townLines = mine.filter((l) => !SN.parse(l.text) && !cardLine(l) && l.kind !== 'head').slice().sort((a, b) => weight(a) - weight(b)).map((l) => tidy(l.text)).filter(Boolean);
    const morning = mine.filter((l) => l.kind === 'head' && /^— Round/.test(l.text)).map((l) => tidy(l.text));
    const head = gained ? `<p class="pp-score"><b>${W.signed(gained)} points</b>${scored.length ? `: ${esc(scored.map((r) => r.why).join(', '))}` : ''}. You stand at ${W.points(E.score(tw).total)}.</p>` : '';
    sections.push(['Your town', head + (townLines.length ? `<ul>${counted(townLines).map(li).join('')}</ul>` : '<p>A quiet night at home.</p>') + (morning.length ? `<p class="key">${esc(morning[morning.length - 1])}</p>` : '')]);

    /* ---- The market */
    if (s0) {
      const now = prices(E, tw), place = W.tidy(`at ${t.seats[me].place}`).replace(/^at /, '');
      const moved = Object.keys(now).filter((id) => s0.prices[id] !== undefined && now[id] !== s0.prices[id])
        .sort((a, b) => Math.abs(now[b] - s0.prices[b]) - Math.abs(now[a] - s0.prices[a]));
      const fresh = Object.keys(now).filter((id) => s0.prices[id] === undefined);
      const row = (id) => { const up = now[id] > s0.prices[id]; return `<li class="pp-${up ? 'up' : 'down'}"><span class="pp-arrow" aria-label="${up ? 'up' : 'down'}">${up ? '▲' : '▼'}</span> ${esc(D.name('commodity', id))} <s>${cur(s0.prices[id])}</s> <b>${cur(now[id])}</b></li>`; };
      const body = moved.length
        ? `<ul class="pp-prices">${moved.map(row).join('')}</ul><p class="key">Prices at ${esc(place)}. Everything else held.</p>`
        : `<p>No price moved at ${esc(place)}${Object.keys(now).length ? '' : ': nothing is traded there yet'}.</p>`;
      const added = fresh.length ? `<p class="key">New on the board: ${fresh.map((id) => `${esc(D.name('commodity', id))} ${cur(now[id])}`).join(', ')}.</p>` : '';
      sections.push(['The market', body + added]);
    }

    /* ---- The cards */
    const cards = t.log.slice(o.fromT).map((l) => tidy(l.text)).filter(Boolean)
      .concat(mine.filter(cardLine).map((l) => tidy(l.text)).filter(Boolean));
    const waiting = (t.choices || []).filter((c) => c.seat === me).map((c) => D.raw.events.cards.find((x) => x.id === c.card)).filter(Boolean);
    const drawn = D.raw.events.cards.filter((c) => cards.some((x) => x.includes(c.name)));
    sections.push(['The cards', (cards.length ? `<ul>${counted(cards).map(li).join('')}</ul>` : '<p>No card was turned.</p>') +
      (waiting.length ? `<p>${waiting.map((c) => `<button class="go" data-paper-card="${esc(c.id)}">Answer ${esc(c.name)}</button>`).join(' ')}</p>` : '')]);

    /* ---- The others */
    const others = t.seats.map((x, i) => [x, i]).filter(([, i]) => i !== me).map(([x, i]) => {
      const d = E.score(x.town).total - (s0 ? s0.seats[i].total : 0);
      const why = SN.reasons(x.town, s0 ? s0.seats[i].log : x.town.log.length).map((r) => r.why);
      const where = W.tidy(`at ${x.place}`);
      /* the news a neighbour makes: a trader on the road, a sale far away, a card answered */
      const news = x.town.log.slice(s0 ? s0.seats[i].log : x.town.log.length).filter((l) => /Loaded a|Trader home|: Sold|Trader reaches|^[^:]+: (Take|Turn|Deal|Decline|Pay|Refuse|Pass)/.test(l.text)).map((l) => tidy(l.text)).filter(Boolean).slice(-3);
      return `<li><b>${esc(x.name)}</b> ${esc(where)}: ${d ? `<b>${W.signed(d)}</b>${why.length ? ` (${esc(why.join(', '))})` : ''}, now ${W.points(E.score(x.town).total)}` : `no points tonight, still ${W.points(E.score(x.town).total)}`}.${news.length ? `<br><span class="key">${news.map(esc).join(' ')}</span>` : ''}</li>`;
    });
    if (others.length) sections.push(['The others', `<ul>${others.join('')}</ul>`]);

    const over = t.phase === 'over';
    const art = drawn.map((c) => plate(D, `event-${c.id}`)).find(Boolean) || plate(D, 'character-chr-01');
    const html = `<header class="pp-mast"><span class="pp-kicker">While you slept</span><h2>${esc(o.title || 'The night')}</h2><span class="pp-date">${over ? 'The last morning' : `Morning of day ${t.round} of ${D.rules.victory.gameLengthRounds}`}</span></header>` +
      (art ? `<figure class="pp-plate"><img src="${esc(art)}" alt=""></figure>` : '') +
      sections.map(([h, body]) => `<section class="pp-sec"><h3>${esc(h)}</h3>${body}</section>`).join('');
    return { html, plate: art, asks: waiting.length > 0 };
  }

  global.Paper = { snap, build, plate, prices };
})(typeof window !== 'undefined' ? window : globalThis);
