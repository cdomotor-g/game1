/*
 * game1 deal views - the Deals tab of the Markets sheet on the 3D world's page
 * (Good to great 5.4, trade between players; Law 9.1.2).
 *
 * Offers made to you, offers you made, and a form to make one. Every figure is
 * read off the table or the engine (Table.canReach, Table.dealProblem,
 * Engine.priceOf, Engine.quote); every button is a Table.act move handed to the
 * page's own act(). This file draws and holds no rule. docs/js/priceviews.js
 * owns the sheet and calls render() and wire() when its fourth tab is open.
 *
 *   DealViews.render({ t, me, state })            -> html
 *   DealViews.wire(host, { t, me, state, act, redraw })
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const E = global.Engine;
  const T = global.Table;
  const R = D.rules;
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const money = (n) => `${n}${R.currency.symbol}`;
  const name = (id) => (id === 'coin' ? 'coin' : D.name('commodity', id));
  const lines = (side) => Object.entries(side || {}).filter(([, n]) => Number(n) > 0);
  const said = (side) => lines(side).map(([k, n]) => (k === 'coin' ? money(n) : `${n} ${esc(name(k))}`)).join(' + ') || 'nothing';

  /** A side's worth at seat i's own board: the ledger price, no spread, as Law 9.1.2 deals. */
  function worth(t, i, side) {
    const market = t.markets[t.seats[i].place];
    return lines(side).reduce((n, [k, q]) => n + Number(q) * (k === 'coin' ? 1 : E.priceOf({ market }, k).base), 0);
  }
  /** What the same goods would fetch from seat i's own board, after the spread: what a deal saves. */
  function boardWouldPay(t, i, side) {
    const town = t.seats[i].town;
    return lines(side).reduce((n, [k, q]) => n + (k === 'coin' ? Number(q) : E.quote(town, k, Number(q), 'sell')), 0);
  }
  const canPay = (town, side) => lines(side).every(([k, n]) => (k === 'coin' ? town.coin : (town.stock[k] || 0)) >= Number(n));

  /** The sum a person reads before saying yes: what each side is worth at your market, and the difference. */
  function weigh(t, me, gets, gives) {
    const a = worth(t, me, gets), b = worth(t, me, gives), d = a - b;
    const sell = boardWouldPay(t, me, gives);
    const goods = lines(gives).some(([k]) => k !== 'coin');
    return `<div class="dv-weigh"><span title="At the prices on your own market's ledger, with no spread: a deal between players has none">You get <b>${money(a)}</b> · you give <b>${money(b)}</b> at your market's prices</span>` +
      `<b class="dv-net ${d > 0 ? 'good' : d < 0 ? 'bad' : ''}">${d >= 0 ? '+' : '−'}${money(Math.abs(d))}</b></div>` +
      (goods ? `<p class="key">Sold to the board instead, what you give would fetch ${money(sell)} after its cut.</p>` : '');
  }

  function render(c) {
    const t = c.t, me = c.me, st = c.state, mine = t.seats[me];
    const { toMe, fromMe } = T.offersOf(t, me);
    let html = `<p class="key">A deal with another player has no spread and no limit: any goods, any coin, at any price you both agree (Law 9.1.2). You can deal with a town you can reach. An offer stands until it is answered, you take it back, or night falls.</p>`;

    html += `<h3>Offers to you</h3>`;
    html += toMe.length ? toMe.map((o) => {
      const ok = canPay(mine.town, o.get);
      return `<div class="dv-offer"><p><b>${esc(t.seats[o.from].name)}</b> offers ${said(o.give)} <span class="key">for</span> ${said(o.get)} <span class="key">#${o.id}</span></p>` +
        weigh(t, me, o.give, o.get) +
        (ok ? '' : `<p class="pv-why">You do not hold ${said(o.get)}.</p>`) +
        `<p><button class="go" data-deal="accept:${o.id}" ${ok ? '' : 'disabled'}>Accept</button> <button data-deal="decline:${o.id}">Decline</button></p></div>`;
    }).join('') : '<p class="key">Nobody has made you an offer today.</p>';

    if (fromMe.length) {
      html += `<h3>Your offers, waiting</h3>` + fromMe.map((o) => `<div class="dv-offer"><p>To <b>${esc(t.seats[o.to].name)}</b>: ${said(o.give)} <span class="key">for</span> ${said(o.get)} <span class="key">#${o.id}</span></p>` +
        `<p><button data-deal="withdraw:${o.id}">Take it back</button></p></div>`).join('');
    }

    html += `<h3>Make an offer</h3>`;
    const others = t.seats.map((s, j) => ({ s, j })).filter((x) => x.j !== me);
    const reach = others.filter((x) => T.canReach(t, me, x.j));
    if (!reach.length) {
      return html + `<p class="key">Nobody is where you can reach them. ${others.map((x) => `${esc(x.s.name)} is at ${esc(global.Prices ? global.Prices.placeName(x.s.place) : x.s.place)}.`).join(' ')} Players reach each other when their towns share a place.</p>`;
    }
    if (!st.deal || !reach.some((x) => x.j === st.deal.to)) st.deal = { to: reach[0].j, give: {}, get: {} };
    const d = st.deal;
    const held = Object.keys(mine.town.stock).filter((k) => mine.town.stock[k] > 0).sort((a, b) => name(a).localeCompare(name(b)));
    const goods = D.raw.commodities.commodities.map((x) => x.id).sort((a, b) => name(a).localeCompare(name(b)));
    const qty = (side, k, max) => `<input type="number" min="0" step="1" ${max !== undefined ? `max="${max}"` : ''} data-q="${side}:${esc(k)}" value="${Number(d[side][k]) || ''}" placeholder="0" aria-label="${esc(name(k))}">`;
    const unreach = others.filter((x) => !reach.includes(x));
    html += `<div class="pv-form"><label>To <select id="dv-to">${reach.map((x) => `<option value="${x.j}" ${x.j === d.to ? 'selected' : ''}>${esc(x.s.name)}</option>`).join('')}</select></label></div>`;
    if (unreach.length) html += `<p class="key">Out of reach today: ${unreach.map((x) => esc(x.s.name)).join(', ')}.</p>`;

    html += `<div class="dv-sides"><div><h4>You give</h4>` +
      `<div class="dv-row"><span>coin <small class="key">you have ${money(mine.town.coin)}</small></span>${qty('give', 'coin', mine.town.coin)}</div>` +
      held.map((k) => `<div class="dv-row"><span>${esc(name(k))} <small class="key">you have ${mine.town.stock[k]}</small></span>${qty('give', k, mine.town.stock[k])}</div>`).join('') +
      `</div><div><h4>You ask for</h4>` +
      `<div class="dv-row"><span>coin</span>${qty('get', 'coin')}</div>` +
      lines(d.get).filter(([k]) => k !== 'coin').map(([k]) => `<div class="dv-row"><span>${esc(name(k))}</span>${qty('get', k)}</div>`).join('') +
      `<div class="dv-row"><select id="dv-add"><option value="">add a good…</option>${goods.filter((k) => !(k in d.get)).map((k) => `<option value="${esc(k)}">${esc(name(k))}</option>`).join('')}</select></div>` +
      `</div></div>`;

    const problem = T.dealProblem(d) || (canPay(mine.town, d.give) ? null : `You do not hold ${said(d.give)}.`);
    if (!problem) html += weigh(t, me, d.get, d.give);
    const bot = c.computer && c.computer(d.to);
    if (bot) html += `<p class="key">${esc(t.seats[d.to].name)} is a computer player and answers at once, by one rule: it takes a deal when, at its own market's prices, what it gets is worth at least what it gives, and it keeps its food, its tool money and what its next building needs.</p>`;
    html += `<p><button class="go" id="dv-send" ${problem ? 'disabled' : ''}>Offer ${said(d.give)} for ${said(d.get)}</button></p>`;
    if (problem && (lines(d.give).length || lines(d.get).length)) html += `<p class="pv-why">${esc(problem)}</p>`;
    return html;
  }

  function wire(host, c) {
    const st = c.state;
    host.querySelectorAll('[data-deal]').forEach((b) => {
      b.onclick = () => { const [kind, id] = b.dataset.deal.split(':'); c.act({ kind, offer: Number(id) }); c.redraw(); };
    });
    const q = (s) => host.querySelector(s);
    if (q('#dv-to')) q('#dv-to').onchange = (e) => { st.deal = { to: Number(e.target.value), give: st.deal.give, get: st.deal.get }; c.redraw(); };
    host.querySelectorAll('[data-q]').forEach((inp) => {
      inp.onchange = () => {
        const [side, k] = inp.dataset.q.split(':');
        const n = Math.max(0, Math.floor(Number(inp.value) || 0));
        if (n) st.deal[side][k] = n; else if (side === 'give' || k === 'coin') delete st.deal[side][k]; else st.deal[side][k] = 0;
        c.redraw();
      };
    });
    if (q('#dv-add')) q('#dv-add').onchange = (e) => { if (e.target.value) { st.deal.get[e.target.value] = 1; c.redraw(); } };
    if (q('#dv-send')) q('#dv-send').onclick = () => {
      const clean = (side) => Object.fromEntries(lines(side).map(([k, n]) => [k, Number(n)]));
      const a = { kind: 'offer', to: st.deal.to, give: clean(st.deal.give), get: clean(st.deal.get) };
      if (c.act(a)) st.deal = { to: st.deal.to, give: {}, get: {} };
      c.redraw();
    };
  }

  global.DealViews = { render, wire, worth };
})(typeof window !== 'undefined' ? window : globalThis);
