/*
 * game1 transport sheet - the signpost's sheet for sending your trader, and
 * the dock's for sending your fishing boat (Law 9.7, Addendum I P-116).
 *
 * Every way of carrying the game has is offered here, and one the town cannot
 * use yet says what it is short of: the road or the rails still to lay, the
 * dock, harbour or depot at either end, the fuel. Below it, the way itself, a
 * hex at a time, with the button that lays the next one.
 *
 * Read only: every rule is asked of docs/js/table.js and tableevents.js, and a
 * button makes a move the page's act() plays (data-send, data-layhex,
 * data-buildveh, data-fish). No DOM; tools/check-transport.mjs reads it.
 */
(function (global) {
  'use strict';
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const T = () => global.Table, TE = () => global.TableEvents;
  const days = (n) => `${n} day${n === 1 ? '' : 's'}`;
  const ways = (o) => (o.t.transport ? o.D.raw.transport.modes : o.D.raw.transport.modes.filter((m) => m.requires === 'none'));
  const goods = (D, list) => list.map((x) => `${x.qty} ${esc(D.name('commodity', x.commodity))}`).join(', ');
  const short = (tw, list) => list.filter((x) => (tw.stock[x.commodity] || 0) < x.qty);
  const card = (o, id) => {
    const CV = global.CardView, tw = o.tw, held = tw.vehicleCards && tw.vehicleCards[id];
    /* the card the town was dealt with the vehicle; before that, the ones it may be dealt */
    const all = (o.D.raw.vehicles.vehicles || []).filter((x) => x.mode === id && !x.campaign), v = held ? { id: held } : all[0];
    const h = CV && v ? CV.thumb(o.D, 'vehicle', v.id, { size: 104, list: held ? [] : CV.codes(o.D, all.map((x) => ['vehicle', x.id])) }) : '';
    return h ? `<div class="cv-side">${h}</div>` : '';
  };

  /**
   * Can this mode be sent now, and on what terms?
   * { mode, owned, days (null when the ground stops it), missing: [text], fuel: { name, qty, held }|null, hours }
   */
  function terms(o, modeId) {
    const { D, E, t, me, tw, route } = o, mode = D.raw.transport.modes.find((m) => m.id === modeId);
    const missing = t.transport ? T().missing(t, me, modeId, route).map((m) => m.text) : [];
    const plan = T().tripLegs(t, me, route.id, modeId, t.seats[me].place);
    const hexes = t.transport ? T().fuelHexes(t, route) : 0;
    const need = mode.fuelPerTile && mode.fuelPerTile.length && t.transport ? T().tripLoad(modeId, plan ? plan.length : 1, {}, 0, hexes).fuel : null;
    const fuel = need && Object.keys(need).length ? Object.entries(need).map(([id, qty]) => ({ id, name: D.name('commodity', id), qty, held: tw.stock[id] || 0 }))[0] : null;
    return { mode, owned: (tw.vehicles || []).includes(modeId) || !mode.buyCost, days: plan ? plan.length : null, missing, fuel, hours: 1 + (mode.effortToLoad || 0), left: E.remainingEffort(tw) };
  }

  /** Build the vehicle in town, where its card has a recipe (data/transport.json craft); nothing when it is owned or only bought. */
  function buildRow(o, mode) {
    const { D, E, t, tw } = o, c = mode.craft;
    if (!t.transport || !c || (tw.vehicles || []).includes(mode.id)) return '';
    const place = D.name('building', c.building), lack = short(tw, c.inputs);
    const why = !E.ownedBuilding(tw, c.building) ? `Your town has no ${place}` : lack.length ? `Short of ${lack.map((x) => D.name('commodity', x.commodity)).join(', ')}` : E.remainingEffort(tw) < c.effortHours ? 'Not enough hours left today' : '';
    return `<div class="row"><span>Or build one at your ${esc(place)} <span class="key">${goods(D, c.inputs)}; ${c.effortHours}h</span>${why ? `<br><span class="why">${esc(why)}</span>` : ''}</span><button data-buildveh="${esc(mode.id)}" ${why ? 'disabled' : ''}>Build</button></div>`;
  }

  /** The freight waiting at the far end for this way of carrying (Law 9.7, transport.json freight): { name, qty } a good, or null. */
  function kept(o, modeId) {
    const at = T().freightOf(o.t, modeId, o.far);
    return at ? { name: o.D.name('building', at), qty: o.D.raw.transport.freight.extra[at] } : null;
  }

  /** The trip: how it is carried, what stops it, the load, and the button that sends it. `load` is the page's { mode, goods, coin }. */
  function trip(o) {
    const { D, tw, far, load, money } = o, list = ways(o);
    const id = list.some((m) => m.id === load.mode) ? load.mode : 'porter', x = terms(o, id), m = x.mode;
    const ready = list.filter((k) => { const y = terms(o, k.id); return !y.missing.length && y.days !== null; }).map((k) => k.id);
    const opt = (k) => `<option value="${k.id}" ${k.id === id ? 'selected' : ''}>${esc(k.name)} (${k.capacity.toLocaleString('en-AU')} kg${(tw.vehicles || []).includes(k.id) ? ', yours' : ''})</option>`;
    const later = list.filter((k) => !ready.includes(k.id));
    const why = x.missing.length ? 'Not yet' : x.days === null ? 'It cannot cross this ground' : x.fuel && x.fuel.held < x.fuel.qty ? `It needs ${x.fuel.qty} ${x.fuel.name}` : x.left < x.hours ? 'Not enough hours left today' : !x.owned && m.buyCost > tw.coin ? `It costs ${money(m.buyCost)}` : '';
    const facts = [
      x.missing.length ? 'not yet' : x.days === null ? 'cannot cross this ground' : `${days(x.days)} each way`,
      !x.owned && m.buyCost ? `${money(m.buyCost)} to buy, once` : '',
      x.fuel ? `burns ${x.fuel.qty} ${esc(x.fuel.name)} there and back (you hold ${x.fuel.held})` : '',
      kept(o, id) ? `the ${esc(kept(o, id).name)} at ${esc(o.placeName(far))} keeps ${kept(o, id).qty} more of every good for it` : '',
      m.upkeep && o.t.transport ? `${money(m.upkeep)} upkeep a day out` : '',
    ].filter(Boolean).join(' · ');
    return card(o, id) +
      `<p class="key">A trader is one of your workers, gone for the whole journey with what you load. The way takes as many days as its ground and the way of carrying say; the trader eats food packed for there and back. At ${esc(o.placeName(far))} the trader trades with the board there - if somebody there has built a market.</p>` +
      `<p>Carry it by <select id="r-mode" data-tip="mode"><optgroup label="Ready now">${ready.map((k) => opt(list.find((y) => y.id === k))).join('')}</optgroup>${later.length ? `<optgroup label="Not yet: pick one to see why">${later.map(opt).join('')}</optgroup>` : ''}</select><br><b>${facts}</b></p>` +
      (x.missing.length ? `<h3>What it still needs</h3><ul class="ts-needs">${x.missing.map((w) => `<li>${esc(w)}</li>`).join('')}</ul>` : '') +
      buildRow(o, m) +
      (x.missing.length || x.days === null ? '' : `<h3>Load</h3>` + Object.entries(tw.stock).filter(([, n]) => n > 0).map(([g, n]) => `<div class="row"><span>${esc(D.name('commodity', g))} <span class="key">you hold ${n}, ${D.byId.commodity.get(g).massKg} kg each</span></span><span><button data-lminus="${esc(g)}">−</button> <b>${load.goods[g] || 0}</b> <button data-lplus="${esc(g)}" ${(load.goods[g] || 0) >= n ? 'disabled' : ''}>+</button>${n >= 10 ? ` <button data-lall="${esc(g)}" title="Load all of it">All</button>` : ''}</span></div>`).join('') +
        `<div class="row"><span>Coin to take <span class="key">you hold ${money(tw.coin)}</span></span><input type="number" min="0" step="1" id="r-coin" value="${load.coin}"></div>` +
        /* setting out is a move with hours of its own (docs/js/table.js setOut): loading, and the worker leaving */
        `<p class="key">Loading and setting out take <b>${x.hours}h</b>; you have ${x.left}h left today.</p>` +
        `<p><button class="go" data-send="1" ${why ? `disabled title="${esc(why)}"` : ''}>Send the trader</button>${why ? ` <span class="why">${esc(why)}</span>` : ''}</p>`);
  }

  /** The way to the far place, hex by hex from home, with the button that lays the next hex of road and of rail. */
  function way(o) {
    const { D, E, t, me, tw, route } = o;
    if (!t.transport) return '';
    const n = route.ground.length, home = route.between[0] === t.seats[me].place;
    const order = route.ground.map((_, k) => (home ? k : n - 1 - k)), roads = TE().roadsOf(t, route.id), rails = TE().railsOf(t, route.id);
    const name = (c) => ((D.raw.terrain.terrains || []).find((x) => x.code === c) || { name: c }).name;
    const whose = (k) => (k === null ? '' : k === me ? 'yours' : `${t.seats[k].name}'s`);
    const cells = order.map((k, step) => `<span class="ts-hex" title="${esc(`Hex ${step + 1} from home: ${name(route.ground[k])}${roads[k] !== null ? `, ${whose(roads[k])} road` : ''}${rails[k] !== null ? `, ${whose(rails[k])} rail` : ''}`)}"><b>${esc(name(route.ground[k]))}</b><i class="${roads[k] !== null ? 'on' : ''}">road</i><i class="rail ${rails[k] !== null ? 'on' : ''}">rail</i></span>`).join('');
    const next = (slots) => order.find((k) => slots[k] === null);
    const row = (what, label, slots, cost, bill, tool, needs) => {
      const k = next(slots), done = slots.filter((x) => x !== null).length;
      if (k === undefined) return `<div class="row"><span>${label}: <b>all ${n} hexes laid</b></span></div>`;
      const c = cost(route.ground[k]), list = bill(c), lack = short(tw, list);
      const why = needs && !E.ownedBuilding(tw, needs) ? `Needs a ${D.name('building', needs)} in your town` : !E.findTool(tw, tool) ? `Needs a ${D.name('tool', tool)}` : lack.length ? `Short of ${lack.map((x) => `${x.qty} ${D.name('commodity', x.commodity)}`).join(', ')}` : E.remainingEffort(tw) < c.hours ? 'Not enough hours left today' : '';
      return `<div class="row"><span>${label}: ${done} of ${n} laid <span class="key">next ${esc(name(route.ground[k]))}: ${goods(D, list)}; ${c.hours}h</span>${why ? `<br><span class="why">${esc(why)}</span>` : ''}</span><button data-layhex="${k + 1}" data-what="${what}" ${why ? 'disabled' : ''}>Lay a hex</button></div>`;
    };
    const layTool = D.byId.recipe.get('lay-roadbed') ? D.byId.recipe.get('lay-roadbed').tool : 'hammer';
    const rc = (c) => TE().railCost(c);
    return `<h3>The way there</h3><div class="ts-way" role="img" aria-label="${n} hexes from home">${cells}</div>` +
      row('road', 'Road', roads, (c) => TE().roadCost(c), (c) => c.stone, layTool, null) +
      row('rail', 'Rail', rails, rc, (c) => c.goods, rc(route.ground[0]).tool, rc(route.ground[0]).needs) +
      `<p class="key">${route.water ? `Water joins you too: ${[...new Set(route.water)].map((c) => esc(name(c).toLowerCase())).join(', then ')}.` : 'No water joins you, so no boat goes there.'}</p>`;
  }

  /** The dock's own sheet: the fishing boat (Law 9.7). '' on a table set before it. */
  function dock(o) {
    const { D, E, t, me, tw } = o, C = D.raw.sea.catch, id = C.modes[0], mode = D.raw.transport.modes.find((m) => m.id === id);
    if (!t.transport) return '';
    const code = T().fishingWater(tw), own = (tw.vehicles || []).includes(id), tr = tw.trader;
    if (!code) return `<h3>${esc(mode.name)}</h3><p class="key">There is no water beside your town with fish in it.</p>`;
    const out = tr ? (tr.fishing ? `Your boat is out: back in ${days(tr.legsLeft)}, with ${tr.pack.stock[C.fish] || 0} ${esc(D.name('commodity', C.fish))} so far.` : 'Your trader is away, and the boat needs the same worker.') : '';
    const most = T().fishingDays(code, t), line = t.hands && C.byHand && C.byHand.byGround[code] || C.byGround[code], go = o.outing, pick = [1, 3, 5].filter((n) => n <= most), cant = !own && mode.buyCost > tw.coin ? `It costs ${o.money(mode.buyCost)}` : E.remainingEffort(tw) < 1 + (mode.effortToLoad || 0) ? 'Not enough hours left today' : '';
    return `<div class="ts-dock">` + card(o, id) + `<h3>${esc(mode.name)}</h3><p class="key">One worker takes it out for as many days as you say, and each night draws its catch from the water: ${Math.min(...line)} to ${Math.max(...line)} ${esc(D.name('commodity', C.fish))}. ${own ? 'You own one.' : `${o.money(mode.buyCost)} to buy the first time it puts out.`}</p>` +
      (go && (tr ? tr.fishing : !cant) ? `<p><button class="go" data-gofish="1" title="${esc(go.hint)}" ${go.why ? 'disabled' : ''}>${esc(go.button)}</button>${go.why ? ` <span class="why">${esc(go.why)}</span>` : ''}</p><p class="key">${esc(go.hint)}</p>` : '') +
      (out ? `<p>${out}</p>` : `<p>${go ? 'Or send the crew' : 'Put out'} for ${pick.map((n) => `<button data-fish="${n}" ${cant ? 'disabled' : ''}>${days(n)}</button>`).join(' ')}${cant ? ` <span class="why">${esc(cant)}</span>` : ''}</p>`) + buildRow(o, mode) + '</div>';
  }

  global.TransportSheet = { ways, terms, kept, trip, way, dock };
})(typeof window !== 'undefined' ? window : globalThis);
