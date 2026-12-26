/*
 * game1 prices - what a player can read about the markets, and nothing they could not.
 *
 * Good to great 6.1, 6.2 and 6.3 (the Trader's Eye stream): a price board, a
 * price map and a route planner. This file is their model and draws nothing;
 * docs/js/priceviews.js puts it on the screen. It holds no rule and no number of
 * its own:
 *
 *   - a price is Engine.priceOf on the band the ledger wrote, and what it costs
 *     or fetches is Engine.quote, the same sum Engine.trade charges;
 *   - the history is the table's own ledger (Table writeLedger, one row a
 *     morning for every market), never a second record;
 *   - what a seat KNOWS is what it has seen: its own market, live, and every
 *     other market as it stood on the last morning the seat's trader stood
 *     there (the player's answer Q2.1). No hidden information;
 *   - a journey is Table.planLegs, a load Table.tripLoad, a toll
 *     TableEvents.tollFor and legTollOwed, a monster TableEvents.monsterBand.
 *
 * No DOM, so tools/check-prices.mjs runs it headless.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const R = D.rules;
  const E = global.Engine;
  const T = () => global.Table;
  const TE = () => global.TableEvents;

  const placeDef = (id) => D.raw.places.places.find((p) => p.id === id) || { id, name: id };
  const nameOf = (id) => placeDef(id).name || id;

  /** Whether seat `i` sees `place` live today: it stands there, or its trader does. */
  function live(t, i, place) {
    const s = t.seats[i], tr = s.town.trader;
    return place === s.place || !!(tr && tr.at === place);
  }

  /** The markets seat `i` knows, home first: { place, name, live, round, ago }. */
  function known(t, i) {
    const s = t.seats[i], seen = s.sighted || {};
    return Object.keys(t.markets)
      .filter((p) => live(t, i, p) || (seen[p] && seen[p].length))
      .map((p) => {
        const round = live(t, i, p) ? t.round : seen[p][seen[p].length - 1];
        return { place: p, name: nameOf(p), live: live(t, i, p), home: p === s.place, round, ago: t.round - round };
      })
      .sort((a, b) => b.home - a.home || a.name.localeCompare(b.name));
  }

  /** The ledger rows seat `i` saw at `place`, oldest first. */
  function rowsSeen(t, i, place) {
    const rounds = new Set(((t.seats[i].sighted || {})[place]) || []);
    return ((t.ledgers || {})[place] || []).filter((r) => rounds.has(r.round));
  }

  /** The market at `place` as seat `i` knows it: live, or the last row it saw. Null if it has seen nothing there. */
  function snapshot(t, i, place) {
    if (live(t, i, place)) {
      const m = t.markets[place], ids = m.seated || Object.keys(m.bands), pick = (o) => Object.fromEntries(ids.map((id) => [id, o[id] || 0]));
      return { place, round: t.round, live: true, bands: pick(m.bands), moves: pick(m.lastMove), stock: pick(m.stock) };
    }
    const rows = rowsSeen(t, i, place);
    return rows.length ? { place, live: false, ...rows[rows.length - 1] } : null;
  }

  /**
   * Who trades at `place` for seat `i`, for the spread: its own town at home, and
   * at a far market the trader's pack with the town's specialists - the stand-in
   * Table's tradeAway trades through. Prices read the `bands` handed in.
   */
  function trader(t, i, place, bands) {
    const town = t.seats[i].town;
    if (place === t.seats[i].place) return { market: { bands }, buildings: town.buildings, specialists: town.specialists };
    return { market: { bands }, buildings: [{ id: 'market' }], specialists: town.specialists };
  }

  const startBand = () => R.market.startingBandIndex;

  /** One good at one market, as seat `i` knows it. */
  function line(t, i, place, snap, id, freight) {
    const seated = Object.prototype.hasOwnProperty.call(snap.bands, id);
    const bands = { [id]: seated ? snap.bands[id] : startBand() };
    const who = trader(t, i, place, bands);
    return {
      id, name: D.name('commodity', id), seated,
      price: E.priceOf(who, id).base,
      buy: E.quote(who, id, 1, 'buy'), sell: E.quote(who, id, 1, 'sell'),
      move: seated ? snap.moves[id] || 0 : 0,
      stock: seated ? snap.stock[id] || 0 : 0,
      /* what the dock, harbour or depot holds besides, for the vehicle that comes there (Law 9.7, transport.json freight) */
      freight: freight ? E.freightLeft({ freight, market: snap.live ? t.markets[place] : {} }, id) : 0,
    };
  }

  /**
   * The price board at `place` for seat `i` (6.1): every good on that ledger, plus
   * any the seat holds that is not on it yet, each with its price, this round's
   * move and its history as seen - [{ round, price }].
   */
  function board(t, i, place) {
    const snap = snapshot(t, i, place);
    if (!snap) return null;
    const town = t.seats[i].town, tr = town.trader;
    const holding = { ...town.stock, ...(tr && tr.at === place ? tr.pack.stock : {}) };
    const ids = Object.keys(snap.bands).concat(Object.keys(holding).filter((id) => holding[id] > 0 && !(id in snap.bands) && D.byId.commodity.get(id)));
    const rows = rowsSeen(t, i, place);
    const lines = ids.map((id) => {
      const l = line(t, i, place, snap, id, tr && tr.at === place ? T().freightAt(t, tr) : null);
      l.held = holding[id] || 0;
      l.history = rows.filter((r) => id in r.bands).map((r) => ({ round: r.round, price: E.priceOf({ market: { bands: r.bands } }, id).base }));
      /* live today, the last point is today's price as the board stands (a card may have moved it since the morning) */
      if (snap.live && l.seated && t.phase === 'actions') {
        const last = l.history[l.history.length - 1];
        if (last && last.round === t.round) last.price = l.price; else l.history.push({ round: t.round, price: l.price });
      }
      return l;
    }).sort((a, b) => b.seated - a.seated || b.held - a.held || a.name.localeCompare(b.name));
    return { place, name: nameOf(place), live: snap.live, round: snap.round, ago: t.round - snap.round, lines };
  }

  /** Every good seat `i` has a price for anywhere, for the price map's picker: on a ledger it saw, or in its stockpile. */
  function goodsKnown(t, i) {
    const ids = new Set(Object.keys(t.seats[i].town.stock).filter((id) => t.seats[i].town.stock[id] > 0));
    for (const k of known(t, i)) { const s = snapshot(t, i, k.place); for (const id of Object.keys(s.bands)) ids.add(id); }
    return [...ids].filter((id) => D.byId.commodity.get(id)).sort((a, b) => D.name('commodity', a).localeCompare(D.name('commodity', b)));
  }

  /**
   * One good at every market seat `i` knows (6.2): [{ place, name, earth, price,
   * buy, sell, seated, live, round, ago, cheapest, dearest }]. Cheapest and dearest
   * are by the price on the ledger, and marked only where there are two to compare.
   */
  function spread(t, i, id) {
    const out = known(t, i).map((k) => {
      const snap = snapshot(t, i, k.place), l = line(t, i, k.place, snap, id);
      return { ...k, earth: placeDef(k.place).earth || null, price: l.price, buy: l.buy, sell: l.sell, seated: l.seated, move: l.move, stock: l.stock, market: T().marketAt(t, k.place) };
    });
    if (out.length > 1) {
      const lo = Math.min(...out.map((x) => x.price)), hi = Math.max(...out.map((x) => x.price));
      for (const x of out) { x.cheapest = lo < hi && x.price === lo; x.dearest = lo < hi && x.price === hi; }
    }
    return out;
  }

  /* ------------------------------------------------------------ the region board */

  /**
   * The region board the known places stand on: the Earth board with a relief
   * picture whose grid holds every one of them, the finest such board first (the
   * smallest hex). Read off the boards' own plate.geo; nothing names a board here.
   */
  function regionBoard(points) {
    const pts = points.filter(Boolean);
    if (!pts.length) return null;
    const boards = (D.raw.maps || []).filter((m) => m.plate && m.plate.geo && m.plate.geo.kind === 'rows-on-parallels' && m.plate.relief && m.plate.field && m.grid);
    const fits = boards.map((m) => ({ m, g: geometry(m) })).filter(({ g }) => pts.every((p) => g.inside(p.lat, p.lon)));
    fits.sort((a, b) => a.m.plate.geo.hexLon - b.m.plate.geo.hexLon);
    return fits.length ? { id: fits[0].m.id, name: fits[0].m.name, relief: fits[0].m.plate.relief.file, ...fits[0].g } : null;
  }

  /**
   * A board's pixels: a hex centre and a real place, on the plate's own field
   * (the field is exactly `cols` hexes wide, odd rows shifted half a hex, rows
   * centred - docs/js/worldmap.js geometry), with degrees turned into hexes by
   * plate.geo (docs/js/atlas.js latLonOf, run backwards).
   */
  function geometry(m) {
    const f = m.plate.field, geo = m.plate.geo, cols = m.grid.cols, rows = m.grid.rows;
    const w = f.width / cols, r = w / Math.sqrt(3), pitch = 1.5 * r;
    const ox = f.x - w / 4, oy = f.y + (f.height - ((rows - 1) * pitch + 2 * r)) / 2;
    const toPx = (lat, lon) => {
      const x = (lon - geo.lon0) / geo.hexLon, y = (geo.lat0 - lat) / geo.rowLat;
      return [ox + w * x + w / 2, oy + pitch * y + r];
    };
    const inside = (lat, lon) => {
      const x = (lon - geo.lon0) / geo.hexLon, y = (geo.lat0 - lat) / geo.rowLat;
      return x >= -0.5 && x <= cols - 0.5 && y >= -0.5 && y <= rows - 0.5;
    };
    return { W: m.plate.width, H: m.plate.height, hexPx: w, hexKm: (m.commission && m.commission.earth && m.commission.earth.hexKm) || null, toPx, inside };
  }

  /* ------------------------------------------------------------ the route planner */

  const transportMode = (id) => D.raw.transport.modes.find((m) => m.id === id);

  /**
   * The ways a trader can carry: every mode on a table that plays them all
   * (docs/js/table.js transport; what is missing for one is said in the plan),
   * and those that need no building on a table kept before it. A boat that only
   * fishes or dives is not a way to carry a trade between two towns.
   */
  function modes(t) { return D.raw.transport.modes.filter((m) => m.requires === 'none' || (t && t.transport)); }

  /**
   * A trade, planned for seat `i` (6.3): buy `good` at `buyAt`, carry it, sell it at
   * `sellAt`, by `mode`, `qty` of it (left out: as much as one load carries). One of
   * the two places is the seat's own; the trader leaves from home either way. Every
   * figure is the engine's or the table's own sum; the prices are what the seat knows.
   */
  function plan(t, i, o) {
    const s = t.seats[i], town = s.town, home = s.place;
    const good = D.byId.commodity.get(o.good);
    const mode = transportMode(o.mode || 'porter');
    const out = { good: o.good, goodName: good ? good.name : o.good, buyAt: o.buyAt, sellAt: o.sellAt, mode: mode && mode.id, why: [], risks: [] };
    if (!good) { out.why.push('Pick a good.'); return out; }
    if (!mode) { out.why.push('Pick a way of carrying.'); return out; }
    if (o.buyAt === o.sellAt) { out.why.push('Buy in one place and sell in another.'); return out; }
    if (o.buyAt !== home && o.sellAt !== home) { out.why.push('A trader leaves from home, so one end of the trade is your own market.'); return out; }
    const far = o.buyAt === home ? o.sellAt : o.buyAt, outbound = o.buyAt === home;
    out.far = far; out.outbound = outbound;
    const route = T().routeBetween(home, far);
    if (!route) { out.why.push(`No road joins ${nameOf(home)} and ${nameOf(far)}.`); return out; }
    const there = T().tripLegs(t, i, route.id, mode.id, home), back = T().tripLegs(t, i, route.id, mode.id, far);
    const fuelled = T().fuelHexes(t, route);
    const lacks = t.transport ? T().missing(t, i, mode.id, route) : [];
    if (!there || !back) { out.why.push(lacks.length ? lacks.map((x) => x.text).join(' ') : `A ${mode.name} cannot cross the ground between ${nameOf(home)} and ${nameOf(far)}.`); return out; }
    out.route = route.id; out.daysThere = there.length; out.daysBack = back.length;

    const buySnap = snapshot(t, i, o.buyAt), sellSnap = snapshot(t, i, o.sellAt);
    if (!buySnap || !sellSnap) { out.why.push(`You have never seen the market at ${nameOf(buySnap ? o.sellAt : o.buyAt)}: send a trader there first.`); return out; }
    const b = line(t, i, o.buyAt, buySnap, o.good, outbound ? null : T().freightOf(t, mode.id, far)), sl = line(t, i, o.sellAt, sellSnap, o.good);
    out.buyPrice = b.buy; out.sellPrice = sl.sell; out.buyRound = buySnap.round; out.sellRound = sellSnap.round;
    out.boardStock = b.stock; out.freight = b.freight;
    if (b.freight) out.freightAt = D.name('building', mode.requires);

    /* How much one load carries. Bought at home it goes out as cargo, with the
       food and packaging (setOut's own weighing); bought far away it goes out as
       coin and comes back as goods in the pack (tradeAway's room). */
    const fits = (q) => {
      if (outbound) return T().tripLoad(mode.id, there.length, { [good.id]: q }, 0, fuelled).weight <= mode.capacity;
      const coin = E.quote(trader(t, i, o.buyAt, { [good.id]: buySnap.bands[good.id] ?? startBand() }), good.id, q, 'buy');
      return T().tripLoad(mode.id, there.length, {}, coin, fuelled).weight <= mode.capacity && good.massKg * q + coin * R.currency.massKgEach <= mode.capacity;
    };
    let perLoad = 0;
    while (perLoad < 10000 && fits(perLoad + 1)) perLoad += 1;
    out.perLoad = perLoad;
    if (!perLoad) {
      const kit = T().tripLoad(mode.id, there.length, {}, 0, fuelled);
      out.why.push(`A ${mode.name} carries ${mode.capacity} kg. The food for the road${kit.fuelKg ? ', the fuel' : ''} and the packaging take ${Math.round((kit.foodKg + kit.wrap + kit.fuelKg) * 10) / 10} kg of it, which leaves no room for one ${good.name} at ${good.massKg} kg. Choose a bigger way of carrying.`);
      return out;
    }
    const want = o.qty === undefined || o.qty === null || o.qty === '' ? perLoad : Math.max(0, Math.floor(Number(o.qty) || 0));
    out.qty = want; out.loads = perLoad ? Math.ceil(want / perLoad) : Infinity;
    const q = Math.min(want, perLoad);
    out.qtyThisLoad = q;

    const buyWho = trader(t, i, o.buyAt, { [good.id]: buySnap.bands[good.id] ?? startBand() });
    const sellWho = trader(t, i, o.sellAt, { [good.id]: sellSnap.bands[good.id] ?? startBand() });
    out.buyTotal = E.quote(buyWho, good.id, q, 'buy');
    out.sellTotal = E.quote(sellWho, good.id, q, 'sell');
    const load = { [good.id]: q };
    /* a card's toll at a gate, on the cargo, leaving the place it is bought and entering the one it is sold (R-76) */
    out.gateTolls = TE().tollFor(t, o.buyAt, load) + TE().tollFor(t, o.sellAt, load);
    /* another seat's road, every leg there and back (Law: roadPerHex, capPerLeg a leg) */
    const roadToll = (legs) => legs.reduce((n, hexes) => n + Object.values(TE().legTollOwed(t, route.id, i, hexes, mode.id)).reduce((a, x) => a + x, 0), 0);
    out.roadTolls = roadToll(there) + roadToll(back);
    const trip = T().tripLoad(mode.id, there.length, outbound ? load : {}, outbound ? 0 : out.buyTotal, fuelled);
    out.meals = trip.meals; out.meal = trip.meal;
    out.mealValue = E.quote(trader(t, i, home, { [trip.meal]: (t.markets[home].bands[trip.meal] ?? startBand()) }), trip.meal, trip.meals, 'sell');
    /* Fuel at what it would sell for at home, like the food; upkeep for each night out and one at the market. */
    out.fuel = Object.entries(trip.fuel).map(([id, qty]) => ({ id, qty, name: D.name('commodity', id) }));
    out.fuelValue = out.fuel.reduce((n, f) => n + E.quote(trader(t, i, home, { [f.id]: (t.markets[home].bands[f.id] ?? startBand()) }), f.id, f.qty, 'sell'), 0);
    out.upkeep = t.transport ? (mode.upkeep || 0) * (there.length + back.length + 1) : 0;
    out.missing = lacks.map((x) => x.text);
    out.vehicle = mode.buyCost && !town.vehicles.includes(mode.id) ? mode.buyCost : 0;
    out.packaging = (mode.packaging || []).map((p) => ({ ...p, name: D.name('commodity', p.commodity) }));
    out.profit = out.sellTotal - out.buyTotal - out.gateTolls - out.roadTolls - out.mealValue - out.fuelValue - out.upkeep;
    out.profitAfterVehicle = out.profit - out.vehicle;
    out.hours = 1 + (mode.effortToLoad || 0);

    /* ---- what could go wrong */
    const seenAgo = (snap) => t.round - snap.round;
    const priceNights = (snap) => seenAgo(snap) + (snap.place === far && outbound ? there.length : 0);
    for (const [snap, verb] of [[buySnap, 'buy'], [sellSnap, 'sell']]) {
      if (snap.live && !(snap.place === far && outbound)) continue;
      const n = priceNights(snap);
      out.risks.push({ kind: 'price', text: `The ${verb} price at ${nameOf(snap.place)} is ${snap.live ? 'today\'s' : `from round ${snap.round}`}; every night the market rolls again, and it will have rolled ${n} time${n === 1 ? '' : 's'} by the time your trader can ${verb} there.` });
    }
    /* what the far board has, and the freight its dock, harbour or depot keeps for this vehicle (Law 9.7) */
    if (!outbound && q > b.stock + b.freight) out.risks.push({ kind: 'stock', text: `The board at ${nameOf(far)} ${buySnap.live ? 'has' : 'had'} ${b.stock} ${good.name}${b.freight ? `, and its ${out.freightAt} keeps ${b.freight} more for a ${mode.name}` : ''}: your trader can buy no more than there is.` });
    if (!T().marketAt(t, far)) out.risks.push({ kind: 'market', bad: true, text: `Nobody at ${nameOf(far)} has a market, so your trader has no board to trade with there.` });
    const ends = (legs) => legs.slice(0, -1).map((hexes) => hexes[hexes.length - 1]);
    const stops = ends(there).concat(ends(back));
    let safe = 1;
    for (const h of stops) { const band = TE().monsterBand(t, route, h, undefined, mode.id); if (band) safe *= 1 - band.chance; }
    if (stops.length) out.risks.push({ kind: 'monster', text: `${stops.length} night${stops.length === 1 ? '' : 's'} on the road: about ${Math.round((1 - safe) * 100)}% chance of meeting a monster at least once (Law 11.1). If it wins, it scatters ${Math.round(R.conflict.lootFraction * 100)}% of the pack. An escort from the inn turns most away.` });
    const lairs = (t.lairs || []).filter((x) => !x.shut && x.route === route.id && stops.includes(x.hex));
    for (const l of lairs) out.risks.push({ kind: 'lair', bad: true, text: `A ${l.name}'s lair is where a day's walk ends, on hex ${l.hex + 1} of the road: it attacks.` });
    const held = TE().stoppedBy(t, mode.id, route);
    if (held) out.risks.push({ kind: 'held', bad: true, text: `${held.from} holds the road for ${held.rounds} more round${held.rounds === 1 ? '' : 's'}: a ${mode.name} cannot set out.` });
    else if (TE().paceTonight(t, mode.id, route, i) < 1) out.risks.push({ kind: 'slow', text: 'A card slows the road: half a day\'s walk a night while it lasts.' });
    for (const x of (t.tolls || []).filter((y) => y.place === o.buyAt || y.place === o.sellAt)) out.risks.push({ kind: 'toll', text: `A toll of ${x.value}${R.currency.symbol} a unit stands at ${nameOf(x.place)} for ${x.rounds} more round${x.rounds === 1 ? '' : 's'}.` });

    /* ---- whether the signpost can send it now */
    const can = [];
    if (town.trader) can.push('Your trader is already out.');
    can.push(...out.missing);
    if (town.workers < 2) can.push('You cannot spare the worker.');
    else if (t.household && town.workers - 1 < D.raw.transport.trader.keepHome) can.push(`A trader leaves only a town that keeps ${D.raw.transport.trader.keepHome} workers at home.`);
    if (E.remainingEffort(town) < out.hours) can.push(`Loading takes ${out.hours}h and you have ${E.remainingEffort(town)}h left today.`);
    if (outbound && !E.ownedBuilding(town, 'market')) can.push('You need a market of your own to buy here.');
    if (outbound && q > b.stock) can.push(`The board here has ${b.stock} ${good.name} today.`);
    const coinNeed = out.buyTotal + out.vehicle + (outbound ? TE().tollFor(t, home, load) : 0);
    if (town.coin < coinNeed) can.push(`That needs ${coinNeed}${R.currency.symbol} and you hold ${town.coin}${R.currency.symbol}.`);
    if ((town.stock[trip.meal] || 0) < trip.meals) can.push(`The trader packs ${trip.meals} ${D.name('commodity', trip.meal)} and you hold ${town.stock[trip.meal] || 0}.`);
    for (const f of out.fuel) if ((town.stock[f.id] || 0) < f.qty) can.push(`The fuel there and back is ${f.qty} ${f.name} and you hold ${town.stock[f.id] || 0}.`);
    for (const p of mode.packaging || []) if ((town.stock[p.commodity] || 0) < p.qty) can.push(`A ${mode.name} goes in ${p.qty} ${D.name('commodity', p.commodity)} and you hold ${town.stock[p.commodity] || 0}.`);
    if (held) can.push('The road is held.');
    if (!q) can.push('Nothing to carry.');
    out.blockers = can;
    out.moves = outbound
      ? [{ kind: 'buy', id: good.id, qty: q }, { kind: 'trip', to: far, mode: mode.id, load: { [good.id]: q } }]
      : [{ kind: 'trip', to: far, mode: mode.id, load: { coin: out.buyTotal } }];
    return out;
  }

  global.Prices = { known, snapshot, board, goodsKnown, spread, regionBoard, geometry, plan, modes, live, placeName: nameOf };
})(typeof window !== 'undefined' ? window : globalThis);
