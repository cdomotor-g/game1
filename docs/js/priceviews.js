/*
 * game1 price views - the Trader's Eye sheets on the 3D world's page (Good to
 * great 6.1, 6.2, 6.3): the price board, where it is dearer, and a trade planned.
 * The fourth tab, Deals (5.4), is drawn by docs/js/dealviews.js.
 *
 * Everything shown is docs/js/prices.js; everything done is a Table.act move,
 * handed to the page's own act(). This file draws and holds no rule. It keeps a
 * sheet of its own (div.panel.prices) so the page's panel is left alone, and
 * takes each look's panel styling from the shared .panel class.
 *
 *   const pv = PriceViews.mount({ table, me, act, base, onOpen, computer });
 *   pv.open('board' | 'map' | 'plan' | 'deals', { place, good, buyAt, sellAt });
 * computer(seat) says whether a seat is a computer player (the Deals tab says how it answers).
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const R = D.rules;
  const P = global.Prices;
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const money = (n) => `${n}${R.currency.symbol}`;
  const icon = (k) => (global.Looks ? global.Looks.icon(k) : '');
  const TABS = [['board', 'Price board'], ['map', 'Where is it dearer'], ['plan', 'Plan a trade'], ['deals', 'Deals']];

  /* ---- small drawings */

  /** This round's move on the ledger, as an arrow a glance can read. */
  function arrow(move) {
    const n = Math.abs(move);
    const say = move ? `This round's move: ${move > 0 ? 'up' : 'down'} ${n} place${n === 1 ? '' : 's'} on the price ladder` : 'This round\'s move: none, the price stood still';
    return `<span class="pv-move ${move > 0 ? 'up' : move < 0 ? 'down' : 'flat'}" title="${say}" aria-label="${say}">${move > 0 ? '▲' : move < 0 ? '▼' : '▬'}${n ? `<small>${n}</small>` : ''}</span>`;
  }

  /** A small line chart of the rounds seen; a gap where nobody was there to see. */
  function spark(history, w = 96, h = 26) {
    if (!history || !history.length) return `<span class="pv-spark none" title="Not on this ledger yet: nobody has traded it here">no history</span>`;
    const r0 = history[0].round, r1 = history[history.length - 1].round, span = Math.max(1, r1 - r0);
    const lo = Math.min(...history.map((p) => p.price)), hi = Math.max(...history.map((p) => p.price)), rng = Math.max(1, hi - lo);
    const x = (r) => 2 + ((r - r0) / span) * (w - 6), y = (p) => h - 3 - ((p - lo) / rng) * (h - 6);
    const parts = [[]];
    history.forEach((p, k) => { if (k && p.round - history[k - 1].round > 1) parts.push([]); parts[parts.length - 1].push(p); });
    const lines = parts.map((seg) => seg.length > 1 ? `<polyline points="${seg.map((p) => `${x(p.round).toFixed(1)},${y(p.price).toFixed(1)}`).join(' ')}"/>` : `<circle class="dot" cx="${x(seg[0].round).toFixed(1)}" cy="${y(seg[0].price).toFixed(1)}" r="1.4"/>`).join('');
    const last = history[history.length - 1];
    const title = `Rounds ${r0} to ${r1}: lowest ${money(lo)}, highest ${money(hi)}${parts.length > 1 ? '. Gaps are rounds nobody of yours was there to see' : ''}`;
    return `<svg class="pv-spark" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${esc(title)}"><title>${esc(title)}</title>${lines}<circle class="now" cx="${x(last.round).toFixed(1)}" cy="${y(last.price).toFixed(1)}" r="2.4"/></svg>`;
  }

  const seenText = (k) => (k.live ? (k.home ? 'yours, today' : 'your trader is there, today') : `seen round ${k.round}, ${k.ago} round${k.ago === 1 ? '' : 's'} ago`);

  function mount(o) {
    const host = document.createElement('div');
    host.className = 'panel prices';
    host.setAttribute('role', 'dialog');
    host.setAttribute('aria-label', 'Markets');
    document.body.appendChild(host);
    let state = null; // { tab, place, good, buyAt, sellAt, mode, qty }

    const t = () => o.table(), me = () => o.me();

    function open(tab, opts) {
      const k = P.known(t(), me());
      state = { tab: tab || 'board', place: k[0] && k[0].place, mode: 'porter', ...(state || {}), ...(opts || {}), tab: tab || (state && state.tab) || 'board' };
      if (o.onOpen) o.onOpen();
      draw();
    }
    function close() { state = null; host.style.display = 'none'; }

    function tabs() {
      const waiting = (t().offers || []).filter((x) => x.to === me()).length;
      return `<div class="pv-tabs" role="tablist">${TABS.map(([id, label]) => `<button role="tab" aria-selected="${state.tab === id}" data-tab="${id}">${label}${id === 'deals' && waiting ? ` <i class="badge" title="Offers waiting for your answer">${waiting}</i>` : ''}</button>`).join('')}</div>`;
    }

    /* ---- 6.1 the price board */
    function board() {
      const k = P.known(t(), me());
      if (!k.find((x) => x.place === state.place)) state.place = k[0] && k[0].place;
      const b = state.place && P.board(t(), me(), state.place);
      let html = `<p class="pv-places">${k.map((x) => `<button class="chip" aria-pressed="${x.place === state.place}" data-place="${esc(x.place)}">${esc(x.name)} <small>${esc(seenText(x))}</small></button>`).join(' ')}</p>`;
      if (!b) return html + '<p>No market seen yet.</p>';
      html += `<p class="key">${b.live ? `The board at ${esc(b.name)} as it stands today.` : `The board at ${esc(b.name)} as your trader last saw it, on the morning of round ${b.round}. It has rolled ${b.ago} time${b.ago === 1 ? '' : 's'} since, and you will not know how until somebody of yours stands there again.`} The arrow is this round's move on the ledger; the line is the price on every morning you saw.</p>`;
      const seated = b.lines.filter((l) => l.seated), other = b.lines.filter((l) => !l.seated);
      html += `<div class="pv-board">` + seated.map((l) => row(l)).join('') + `</div>`;
      if (!seated.length) html += '<p>Nothing is on this ledger yet: a good gets a column the first time somebody trades it here.</p>';
      if (other.length) html += `<h3>You hold these; they are not on this ledger yet</h3><p class="key">Nobody has traded them here, so the board has rolled nothing for them: their price stands on the starting step until the first trade.</p><div class="pv-board">${other.map((l) => row(l)).join('')}</div>`;
      return html;
    }
    function row(l) {
      return `<div class="pv-line"><button class="pv-name" data-good="${esc(l.id)}" title="Where is ${esc(l.name)} dearer?">${esc(l.name)}</button>` +
        `<b class="pv-price" title="The price on the ledger">${money(l.price)}</b>${arrow(l.move)}${spark(l.history)}` +
        `<span class="pv-meta key">buy ${money(l.buy)} · sell ${money(l.sell)}${l.seated ? ` · board ${l.stock}` : ''}${l.freight ? ` · for your vehicle ${l.freight}` : ''}${l.held ? ` · yours ${l.held}` : ''}</span></div>`;
    }

    /* ---- 6.2 where is it dearer */
    function map() {
      const goods = P.goodsKnown(t(), me());
      if (!goods.includes(state.good)) state.good = goods[0];
      if (!state.good) return '<p>No good has a price you know yet.</p>';
      const sp = P.spread(t(), me(), state.good), name = D.name('commodity', state.good);
      let html = `<p><label>Good <select id="pv-good">${goods.map((id) => `<option value="${esc(id)}" ${id === state.good ? 'selected' : ''}>${esc(D.name('commodity', id))}</option>`).join('')}</select></label></p>`;
      html += drawMap(sp);
      html += `<div class="pv-spread">` + sp.map((x) => `<div class="row"><span><b>${esc(x.name)}</b> ${x.cheapest ? '<span class="pv-tag cheap">cheapest</span>' : ''}${x.dearest ? '<span class="pv-tag dear">dearest</span>' : ''}<br><span class="key">${esc(seenText(x))}${x.seated ? '' : ' · not on this ledger yet'}${x.market ? '' : ' · nobody there has a market'}</span></span>` +
        `<span><b class="pv-price">${money(x.price)}</b> ${arrow(x.move)}<br><span class="key">buy ${money(x.buy)} · sell ${money(x.sell)}</span></span></div>`).join('') + `</div>`;
      if (sp.length < 2) html += `<p class="key">You know one market. Send your trader down the road from the signpost, and the market they reach joins this map - as it stood the last morning they were there.</p>`;
      else {
        const lo = sp.find((x) => x.cheapest), hi = sp.find((x) => x.dearest);
        if (lo && hi) html += `<p>${esc(name)} is cheapest at ${esc(lo.name)} and dearest at ${esc(hi.name)}: bought at ${money(lo.buy)} and sold at ${money(hi.sell)}, that is ${money(hi.sell - lo.buy)} a unit before the road takes its share.</p><p><button class="go" data-plan="${esc(lo.place)}:${esc(hi.place)}">Plan this trade</button></p>`;
        else html += `<p>${esc(name)} is the same price everywhere you know.</p>`;
      }
      return html;
    }

    /** The region board, cut to the places on it: its own relief picture and hex grid, with a price at each place. */
    function drawMap(sp) {
      const pts = sp.filter((x) => x.earth);
      const g = P.regionBoard(pts.map((x) => x.earth));
      if (!g) return '';
      const xy = pts.map((x) => ({ x, p: g.toPx(x.earth.lat, x.earth.lon) }));
      const minX = Math.min(...xy.map((q) => q.p[0])), maxX = Math.max(...xy.map((q) => q.p[0]));
      const minY = Math.min(...xy.map((q) => q.p[1])), maxY = Math.max(...xy.map((q) => q.p[1]));
      /* at least two and a half hexes across, so a hex of the board can be seen round the places */
      const w = Math.max(2.5 * g.hexPx, (maxX - minX) * 2.2), h = w * 0.62;
      const vx = Math.max(0, Math.min(g.W - w, (minX + maxX) / 2 - w * 0.42)), vy = Math.max(0, Math.min(g.H - h, (minY + maxY) / 2 - h / 2));
      const u = w / 100; // one hundredth of the view, for type and strokes
      const tags = xy.slice().sort((a, b) => a.p[1] - b.p[1]);
      const tagW = 30 * u, tagH = 9 * u, colX = vx + w - tagW - 2 * u;
      const gap = Math.min(h / Math.max(1, tags.length), tagH + 3 * u), top = vy + h / 2 - (gap * tags.length) / 2;
      const base = o.base || '../';
      const labels = tags.map((q, k) => {
        const ty = top + k * gap, cls = q.x.dearest ? 'dear' : q.x.cheapest ? 'cheap' : '';
        return `<line class="lead" x1="${q.p[0]}" y1="${q.p[1]}" x2="${colX}" y2="${ty + tagH / 2}" stroke-width="${0.35 * u}"/>` +
          `<g class="tag ${cls}"><rect x="${colX}" y="${ty}" width="${tagW}" height="${tagH}" rx="${1.2 * u}" stroke-width="${0.35 * u}"/>` +
          `<text x="${colX + 1.6 * u}" y="${ty + 3.6 * u}" font-size="${3 * u}">${esc(q.x.name)}</text>` +
          `<text x="${colX + 1.6 * u}" y="${ty + 7.6 * u}" font-size="${3.6 * u}" font-weight="700">${money(q.x.price)}${q.x.dearest ? ' ▲ dearest' : q.x.cheapest ? ' ▼ cheapest' : ''}</text></g>`;
      }).join('');
      const pins = xy.map((q) => `<circle class="pin ${q.x.dearest ? 'dear' : q.x.cheapest ? 'cheap' : ''}" cx="${q.p[0]}" cy="${q.p[1]}" r="${1.4 * u}" stroke-width="${0.4 * u}"/>`).join('');
      const km = g.hexKm ? `One hex of this board is about ${g.hexKm} km across` : '';
      return `<figure class="pv-map"><svg viewBox="${vx.toFixed(1)} ${vy.toFixed(1)} ${w.toFixed(1)} ${h.toFixed(1)}" role="img" aria-label="${esc(`${g.name}, with the price at each market you know`)}">` +
        `<image href="${base}map/${esc(g.relief)}" x="0" y="0" width="${g.W}" height="${g.H}"/>` +
        `<image href="${base}map/layers/${esc(g.id)}/hexes.svg" x="0" y="0" width="${g.W}" height="${g.H}" opacity=".55"/>` +
        `${labels}${pins}</svg><figcaption class="key">${esc(g.name)}, the region board your places stand on. ${km}.</figcaption></figure>`;
    }

    /* ---- 6.3 plan a trade */
    function plan() {
      const k = P.known(t(), me()), home = t().seats[me()].place;
      const places = Object.keys(t().markets);
      const goods = P.goodsKnown(t(), me());
      if (!state.good || !goods.includes(state.good)) state.good = goods[0];
      if (!state.buyAt) state.buyAt = home;
      if (!state.sellAt || state.sellAt === state.buyAt) state.sellAt = places.find((p) => p !== state.buyAt);
      const sel = (id, v, opts) => `<select id="${id}">${opts.map(([val, label]) => `<option value="${esc(val)}" ${val === v ? 'selected' : ''}>${esc(label)}</option>`).join('')}</select>`;
      const placeOpts = places.map((p) => [p, `${P.placeName(p)}${p === home ? ' (yours)' : k.some((x) => x.place === p) ? '' : ' (never seen)'}`]);
      let html = `<div class="pv-form"><label>Good ${sel('pv-pgood', state.good, goods.map((id) => [id, D.name('commodity', id)]))}</label>` +
        `<label>Buy at ${sel('pv-buy', state.buyAt, placeOpts)}</label><label>Sell at ${sel('pv-sell', state.sellAt, placeOpts)}</label>` +
        `<label>Carry by ${sel('pv-mode', state.mode, P.modes(t()).map((m) => [m.id, `${m.name} (${m.capacity} kg${m.buyCost ? `, ${money(m.buyCost)} to buy` : ''})`]))}</label>` +
        `<label>How many <input type="number" min="0" step="1" id="pv-qty" placeholder="one load" value="${state.qty === undefined || state.qty === null ? '' : esc(state.qty)}"></label></div>`;
      const pl = P.plan(t(), me(), { good: state.good, buyAt: state.buyAt, sellAt: state.sellAt, mode: state.mode, qty: state.qty });
      if (pl.why.length) return html + `<p class="pv-why">${pl.why.map(esc).join(' ')}</p>`;
      const name = esc(pl.goodName), g = D.byId.commodity.get(pl.good);
      html += `<div class="pv-days"><span><b>${pl.daysThere}</b> day${pl.daysThere === 1 ? '' : 's'} there</span><span><b>${pl.daysBack}</b> day${pl.daysBack === 1 ? '' : 's'} back</span><span><b>${pl.perLoad}</b> ${name} a load</span></div>`;
      html += `<p class="key">A load is what one ${esc(D.raw.transport.modes.find((m) => m.id === pl.mode).name.toLowerCase())} carries: ${g.massKg} kg a unit, with ${pl.meals} ${esc(D.name('commodity', pl.meal))} packed for the road and the ${pl.packaging.map((p) => `${p.qty} ${esc(p.name)}`).join(' and ')} it travels in.${pl.qty > pl.perLoad ? ` <b>${pl.qty} is ${pl.loads} loads.</b> A town has one trader, so this sends the first load of ${pl.qtyThisLoad}; the rest goes on later trips.` : ''}</p>`;
      const line = (label, v, cls = '', note = '') => `<div class="row ${cls}"><span>${label}${note ? `<br><span class="key">${note}</span>` : ''}</span><b>${v}</b></div>`;
      html += `<div class="pv-sum">` +
        line(`Buy ${pl.qtyThisLoad} ${name} at ${esc(P.placeName(pl.buyAt))}`, `−${money(pl.buyTotal)}`, '', `${money(pl.buyPrice)} each, ${pl.buyRound === t().round && P.live(t(), me(), pl.buyAt) ? 'today' : `as seen in round ${pl.buyRound}`}`) +
        line(`Sell them at ${esc(P.placeName(pl.sellAt))}`, `+${money(pl.sellTotal)}`, '', `${money(pl.sellPrice)} each, ${P.live(t(), me(), pl.sellAt) && !(pl.sellAt === pl.far && pl.outbound) ? 'today' : `as seen in round ${pl.sellRound}`}`) +
        (pl.gateTolls ? line('Tolls at the gates', `−${money(pl.gateTolls)}`, '', 'a card\'s toll on every unit of cargo') : '') +
        (pl.roadTolls ? line('Tolls on other players\' road', `−${money(pl.roadTolls)}`, '', 'there and back') : '') +
        line(`Food for the road: ${pl.meals} ${esc(D.name('commodity', pl.meal))}`, `−${money(pl.mealValue)}`, '', 'from your stockpile, at what it would sell for at home') +
        (pl.fuelValue ? line(`Fuel there and back: ${pl.fuel.map((f) => `${f.qty} ${esc(f.name)}`).join(', ')}`, `−${money(pl.fuelValue)}`, '', 'from your stockpile, at what it would sell for at home') : '') +
        (pl.upkeep ? line('Upkeep on the way', `−${money(pl.upkeep)}`, '', 'coin for every round it is out') : '') +
        line('Profit at the prices you know', `${pl.profit >= 0 ? '+' : '−'}${money(Math.abs(pl.profit))}`, `pv-profit ${pl.profit >= 0 ? 'good' : 'bad'}`) +
        (pl.vehicle ? line(`And a ${esc(pl.mode)} to buy, once`, `−${money(pl.vehicle)}`, '', `it is the town's from then on: ${pl.profitAfterVehicle >= 0 ? '+' : '−'}${money(Math.abs(pl.profitAfterVehicle))} on this first trip`) : '') +
        `</div>`;
      html += `<h3>What could go wrong</h3><ul class="pv-risks">${pl.risks.map((r) => `<li class="${r.bad ? 'bad' : ''}">${esc(r.text)}</li>`).join('') || '<li>Nothing the table can see.</li>'}</ul>`;
      html += `<p class="key">${pl.outbound ? `Sending buys the ${name} here and loads the ${esc(pl.mode)}; at ${esc(P.placeName(pl.far))} you sell from the signpost or the stall.` : `Sending loads the coin; at ${esc(P.placeName(pl.far))} you buy from the signpost or the stall, then send the trader home to sell.`} Loading takes ${pl.hours}h.</p>`;
      html += `<p><button class="go" id="pv-send" ${pl.blockers.length ? 'disabled' : ''}>Send the trader on this plan</button></p>`;
      if (pl.blockers.length) html += `<p class="pv-why">${pl.blockers.map(esc).join(' ')}</p>`;
      state.moves = pl.blockers.length ? null : pl.moves;
      return html;
    }

    function draw() {
      if (!state) return;
      const deal = { t: t(), me: me(), state, act: o.act, computer: o.computer, redraw: draw };
      const body = state.tab === 'map' ? map() : state.tab === 'plan' ? plan() : state.tab === 'deals' ? global.DealViews.render(deal) : board();
      const was = host.querySelector('.pbody'), scrolled = was && host.dataset.tab === state.tab ? was.scrollTop : 0;
      host.dataset.tab = state.tab;
      host.innerHTML = `<button class="close" data-close title="Close (Esc)" aria-label="Close">${icon('close')}</button><div class="pbody"><h2>Markets</h2>${tabs()}${body}</div>`;
      host.style.display = 'block';
      host.querySelector('.pbody').scrollTop = scrolled;
      const q = (s) => host.querySelector(s);
      q('[data-close]').onclick = close;
      host.querySelectorAll('[data-tab]').forEach((b) => { b.onclick = () => { state.tab = b.dataset.tab; draw(); }; });
      host.querySelectorAll('[data-place]').forEach((b) => { b.onclick = () => { state.place = b.dataset.place; draw(); }; });
      host.querySelectorAll('[data-good]').forEach((b) => { b.onclick = () => { state.good = b.dataset.good; state.tab = 'map'; draw(); }; });
      host.querySelectorAll('[data-plan]').forEach((b) => { b.onclick = () => { const [a, z] = b.dataset.plan.split(':'); Object.assign(state, { tab: 'plan', buyAt: a, sellAt: z, qty: null }); draw(); }; });
      if (q('#pv-good')) q('#pv-good').onchange = (e) => { state.good = e.target.value; draw(); };
      const pick = (id, key) => { if (q(id)) q(id).onchange = (e) => { state[key] = e.target.value; if (key === 'buyAt' && state.sellAt === state.buyAt) state.sellAt = null; draw(); }; };
      pick('#pv-pgood', 'good'); pick('#pv-buy', 'buyAt'); pick('#pv-sell', 'sellAt'); pick('#pv-mode', 'mode');
      if (q('#pv-qty')) q('#pv-qty').onchange = (e) => { state.qty = e.target.value === '' ? null : Math.max(0, Math.floor(Number(e.target.value) || 0)); draw(); };
      if (state.tab === 'deals') global.DealViews.wire(host, deal);
      if (q('#pv-send')) q('#pv-send').onclick = () => {
        const moves = state.moves || [];
        for (const a of moves) if (!o.act(a)) break;
        if (state) draw();
      };
    }

    return { open, close, refresh: () => { if (state) draw(); }, isOpen: () => !!state };
  }

  global.PriceViews = { mount, spark, arrow };
})(typeof window !== 'undefined' ? window : globalThis);
