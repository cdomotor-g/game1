/*
 * game1 table - several seats playing one game, with no DOM in sight.
 *
 * engine.js is the rules for ONE town. This file is what sits around it when
 * more than one player is at the table: the shared dice, the shared depletion
 * sheet, the markets (each a PLACE, so a second one is an entry in a map and
 * not a rewrite), the event cards and whom they hit, whose turn it is, the
 * night between one day and the next, and deals struck between two players.
 *
 * It plays the Actions phase two ways, and which one is a setting:
 *
 *   simultaneous - every seat acts at once, in whatever order its actions
 *                  arrive, until it passes or the hourglass runs out
 *                  (callTime). The board's stock goes to whoever gets there
 *                  first. This is the proposed main rule (Addendum I, P-19).
 *   turns        - Book I as printed: one turn each, in turn order.
 *
 * Nothing here holds a number of its own. Every count comes off the data the
 * engine already reads. Where Book I does not say what happens, the table does
 * the least it can, says so, and writes it down in `gaps` - which is what a
 * playtest is for.
 *
 * A table is replayable: the same seed and the same list of moves give the
 * same game, move for move, on the same version of the rules. tools/play.mjs
 * keeps a game that way - as a list of moves, never as a saved state.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const R = D.rules;
  const E = global.Engine;
  const TE = global.TableEvents;

  /* The engine's own dice, reached through a town it deals for us. One stream
     for the whole table, so the seed replays everything at once. */
  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const MODES = ['simultaneous', 'turns'];

  /**
   * A new table. `seats` is [{ name, peopleId, place }]; `place` is one of
   * data/places.json and defaults to the first. Every place has a market of its
   * own - its own prices and its own board stock - while the depletion sheet
   * stays one for the whole table. `mode` is 'simultaneous' (the default) or
   * 'turns'. `dayMinutes` overrides the hourglass setting in data/clock.json:
   * how long a day lasts is a setting and no rule reads it.
   */
  function newTable(options) {
    const o = options || {};
    const seed = o.seed || Math.floor(Math.random() * 1e9);
    const mode = o.mode || 'simultaneous';
    if (!MODES.includes(mode)) throw new Error(`mode must be one of ${MODES.join(', ')}`);
    const rng = mulberry32(seed);
    const depletion = {};
    const places = D.raw.places.places;
    const clock = D.raw.clock;
    const t = {
      seed, rng, mode,
      clock: { dayMinutes: o.dayMinutes || clock.dayMinutes, endEarly: clock.endEarly },
      round: 0,
      phase: 'setup',
      first: 0,
      turn: 0,
      depletion,
      markets: {},
      seats: [],
      offers: [],
      nextOffer: 1,
      holds: [],   // movement blocks and slowings an event card put on the roads
      tolls: [],   // tolls an event card put on a place
      roads: {},   // a route's laid road, one slot a hex, the seat that owns it

      log: [],
      gaps: [],
    };
    for (const pl of places) t.markets[pl.id] = E.newMarket(pl.id, rng, { depletion, seated: true });

    const list = o.seats && o.seats.length ? o.seats : [{ peopleId: 'human' }, { peopleId: 'human' }];
    list.forEach((s, i) => {
      const place = s.place || places[0].id;
      if (!t.markets[place]) throw new Error(`no such place: ${place}`);
      const town = E.newGame({ peopleId: s.peopleId || 'human', seed, rng, market: t.markets[place] });
      town.place = place;
      town.trader = null;
      town.vehicles = [];
      town.log.length = 0;
      town.onGap = (kind, text) => gap(t, i, kind, text);
      t.seats.push({ name: s.name || `Seat ${i + 1}`, peopleId: town.peopleId, place, town, done: false });
    });

    const where = [...new Set(t.seats.map((x) => x.place))];
    note(t, `${t.seats.length} seats at ${where.length} market${where.length === 1 ? '' : 's'} (${where.join(', ')}), ${mode} play, a ${t.clock.dayMinutes}-minute day, seed ${seed}.`);
    /* Book I does not say who is first player in round 1 (its own Open note;
       Addendum I, R-21 and P-12). Until it does, seat 1 is. */
    gap(t, null, 'first-player', 'Who is first player in round 1 is Open in Book I; seat 1 was taken (P-12 would settle it).');
    beginRound(t);
    return t;
  }

  function note(t, text) { t.log.push({ round: t.round, text }); }

  /** A place where Book I could not be played as printed. Recorded once per kind per round. */
  function gap(t, seat, kind, text) {
    if (t.gaps.some((g) => g.kind === kind && g.round === t.round && g.text === text)) return;
    t.gaps.push({ round: t.round, seat, kind, text });
  }

  /* ------------------------------------------------------------ the morning */

  /** Phases 1 and 2: the event cards in turn order, then every town's labour roll. */
  function beginRound(t) {
    t.round += 1;
    for (const s of t.seats) { E.openRound(s.town); s.done = false; }
    t.phase = 'events';

    /* P-21: weather comes once a round. The first player's card resolves as
       printed; any later player's global card is laid on the discard pile
       unresolved and another is turned. The late-game second card is the first
       player's own, and it resolves whatever it is. */
    const order = turnOrder(t);
    order.forEach((i, k) => turnCard(t, i, { keepGlobal: k === 0 }));
    const late = D.raw.events && D.raw.events.deck && D.raw.events.deck.lateGame;
    if (late && t.round >= late.round) turnCard(t, t.first, { keepGlobal: true });

    for (const s of t.seats) E.labourRoll(s.town);
    t.phase = 'actions';
    t.turn = t.first;
  }

  /** Seat indices from the first player, going left. */
  function turnOrder(t) {
    const n = t.seats.length;
    return Array.from({ length: n }, (_, k) => (t.first + k) % n);
  }

  /**
   * One event card, turned by seat `i` and resolved by its scope.
   *
   *   global   - every town takes the town half; the market takes the market half once.
   *   targeted - the drawer takes it, except a crime card, which hits the leader.
   *   local    - one region, rolled. A game at one market has no regions to roll
   *              between, so the drawer's town takes it and the gap is written down.
   *   offer    - the drawer decides, then round the table. A decision, so it is
   *              written down for the players and not applied.
   */
  function turnCard(t, i, opts = {}) {
    const drawer = t.seats[i];
    let card = E.drawCard(drawer.town);
    for (let guard = 0; !opts.keepGlobal && card.scope === 'global' && guard < 30; guard++) {
      note(t, `${drawer.name} turns ${card.name} (global): the round's weather is already set, so it is laid on the discard pile unresolved and another is turned.`);
      card = E.drawCard(drawer.town);
    }
    drawer.town.event = card;
    note(t, `${drawer.name} turns ${card.name} (${card.scope}): ${card.text}`);

    let hit = [i];
    let reach = [drawer.place];
    const seated = [...new Set(t.seats.map((x) => x.place))];
    if (card.scope === 'global') { hit = t.seats.map((_, k) => k); reach = Object.keys(t.markets); }
    if (card.scope === 'targeted' && card.category === 'crime') {
      hit = [leader(t)];
      reach = [t.seats[hit[0]].place];
      gap(t, i, 'leader', 'A crime card hits "the leader", and Book I does not say how the leader is counted (R-22, P-12). The table used the highest score so far, ties to the drawer.');
    }
    if (card.scope === 'local') {
      /* One region, rolled: with several places that is a real roll, one die
         over the places where somebody has a town. Book I does not say what a
         region is, so a place is taken for one (R-22, P-12). */
      const pick = seated.length === 1 ? seated[0] : seated[Math.floor(t.rng() * seated.length)];
      hit = t.seats.map((x, k) => (x.place === pick ? k : -1)).filter((k) => k >= 0);
      reach = [pick];
      gap(t, i, 'region', `${card.name} is local. Book I does not say what a region is; a place was taken for one and ${seated.length === 1 ? 'there was only one to roll' : `rolled: ${pick}`}.`);
    }
    if (card.scope === 'offer') {
      TE.offer(t, card, i, { note: (x) => note(t, x), gap: (seat, kind, text) => gap(t, seat, kind, text) });
      return;
    }
    const applied = (fx) => (fx.type === 'effort' && (fx.target === 'all-workers' || fx.target === 'workers-on-terrain')) ||
      (fx.type === 'crop' && (fx.op === 'advance' || fx.op === 'pause')) || (fx.type === 'price' && fx.op === 'shift' && fx.family) ||
      (fx.type === 'commodity-loss' && fx.op === 'coin-per-building');
    const handled = TE.resolve(t, card, {
      drawerIndex: i, hit, reach, note: (x) => note(t, x), gap: (seat, kind, text) => gap(t, seat, kind, text),
    });
    const skipped = (card.effects || []).filter((fx) => !applied(fx) && !handled.includes(fx));
    if (skipped.length) {
      gap(t, i, 'engine', `${card.name}: the engine does not yet apply ${skipped.map((fx) => `${fx.type}/${fx.op || fx.target || '?'}`).join(', ')}, so the table must ("${card.text}").`);
    }
    if (!(card.effects || []).length) {
      gap(t, i, 'event-text', `${card.name} has no mechanical effect the engine can apply ("${card.text}").`);
    }
    for (const k of hit) {
      E.applyEvent(t.seats[k].town, card, { town: true, market: false });
      if (k !== i) t.seats[k].town.log.push({ round: t.round, kind: 'head', text: `Event (turned by ${drawer.name}): ${card.name} — ${card.text}` });
      else t.seats[k].town.log.push({ round: t.round, kind: 'head', text: `Event: ${card.name} — ${card.text}` });
    }
    /* The market half once to each market it reaches - never once per town it hit. */
    for (const place of reach) E.applyEvent({ market: t.markets[place] }, card, { town: false, market: true });
  }

  /** The seat with the most points now; a tie goes to the earlier seat in turn order. */
  function leader(t) {
    let best = null;
    for (const i of turnOrder(t)) {
      const sc = E.score(t.seats[i].town).total;
      if (best === null || sc > best.sc) best = { i, sc };
    }
    return best.i;
  }

  /* ------------------------------------------------------------ the day */

  /** May this seat act right now? Returns null, or the reason it may not. */
  function cannotAct(t, i) {
    if (t.phase !== 'actions') return `it is not the Actions phase (${t.phase})`;
    const s = t.seats[i];
    if (!s) return 'no such seat';
    if (s.done) return `${s.name} has already passed this round`;
    if (t.mode === 'turns' && t.turn !== i) return `it is ${t.seats[t.turn].name}'s turn`;
    return null;
  }

  /**
   * One action by one seat. Returns { ok, lines } - `lines` is what the town's
   * log gained, which is the whole of what happened.
   *
   * action.kind is one of:
   *   job {id}            run a recipe
   *   found {id}          found a building site, paying its materials
   *   work {site, hours}  put hours into a site (site is its uid)
   *   buy / sell {id, qty} trade with the board at this town's market; with
   *                       `at` set, the trader's pack trades at that place's
   *   trip {to, mode, load}  send a trader with cargo to another place
   *   return              the trader sets off for home
   *   lay {route, hex}    lay one hex of road (Lay Roadbed) on a route, hex 1 being the end the route is written from

   *   buy-tool {id, size} / craft-tool {id, size}
   *   train {id}          train a specialist
   *   offer {to, give, get}  propose a deal to another seat (give/get: {commodity: qty, coin: n})
   *   accept {offer} / decline {offer}
   *   pass                done for this round
   */
  function act(t, i, action) {
    const why = (action.kind === 'accept' || action.kind === 'decline') ? acceptBlocker(t, i) : cannotAct(t, i);
    if (why) return { ok: false, lines: [why] };
    const town = t.seats[i].town;
    const before = town.log.length;
    let ok = false;
    switch (action.kind) {
      case 'job': ok = E.runJob(town, action.id); break;
      case 'found': ok = E.foundSite(town, action.id); break;
      case 'work': ok = E.workSite(town, Number(action.site), Number(action.hours) || 1); break;
      case 'buy': case 'sell':
        ok = action.at && action.at !== t.seats[i].place
          ? tradeAway(t, i, action)
          : E.trade(town, action.id, Number(action.qty) || 1, action.kind);
        break;
      case 'trip': ok = setOut(t, i, action); break;
      case 'return': ok = setHome(t, i); break;
      case 'lay': ok = TE.lay(t, i, action, bad, (seat, kind, text) => gap(t, seat, kind, text)); break;
      case 'buy-tool': ok = E.buyTool(town, action.id, action.size); break;
      case 'craft-tool': ok = E.craftTool(town, action.id, action.size); break;
      case 'train': ok = E.trainSpecialist(town, action.id); break;
      case 'offer': ok = makeOffer(t, i, action); break;
      case 'accept': ok = settleOffer(t, i, Number(action.offer), true); break;
      case 'decline': ok = settleOffer(t, i, Number(action.offer), false); break;
      case 'choose': ok = TE.choose(t, i, Number(action.id), action.pick, bad); break;
      case 'pass': ok = pass(t, i); break;
      default: town.log.push({ round: t.round, kind: 'bad', text: `Unknown action "${action.kind}".` });
    }
    return { ok, lines: town.log.slice(before).map((l) => l.text) };
  }

  /* A deal is answered by the seat it was offered to. In turn play that may be
     out of its turn - Book I says players trade "whenever they can reach each
     other" and nothing about whose turn it has to be. */
  function acceptBlocker(t, i) {
    if (t.phase !== 'actions') return `it is not the Actions phase (${t.phase})`;
    if (!t.seats[i]) return 'no such seat';
    return null;
  }

  const bundle = (b) => Object.entries(b || {}).filter(([, n]) => Number(n) > 0).map(([k, n]) => [k, Number(n)]);
  const describe = (b) => bundle(b).map(([k, n]) => (k === 'coin' ? `${n}${R.currency.symbol}` : `${n} ${D.name('commodity', k)}`)).join(' + ') || 'nothing';
  const canPay = (town, b) => bundle(b).every(([k, n]) => (k === 'coin' ? town.coin >= n : (town.stock[k] || 0) >= n));
  function move(from, to, b) {
    for (const [k, n] of bundle(b)) {
      if (k === 'coin') { from.coin -= n; to.coin += n; continue; }
      from.stock[k] -= n; if (from.stock[k] <= 0) delete from.stock[k];
      to.stock[k] = (to.stock[k] || 0) + n;
    }
  }

  /**
   * Two players at one market can always reach each other: their towns stand
   * at the same place. Across two markets this is where a route, a merchant or
   * a trading house will be asked for (Trade and the market, Who may trade with
   * whom), and it is the one line that will have to learn it.
   */
  function canReach(t, i, j) {
    return t.seats[i].place === t.seats[j].place;
  }

  function makeOffer(t, i, a) {
    const town = t.seats[i].town;
    const j = Number(a.to);
    if (!t.seats[j] || j === i) { town.log.push({ round: t.round, kind: 'bad', text: 'Offer to whom?' }); return false; }
    if (!canReach(t, i, j)) { town.log.push({ round: t.round, kind: 'bad', text: `${t.seats[j].name} is not where you can reach them.` }); return false; }
    if (!canPay(town, a.give)) { town.log.push({ round: t.round, kind: 'bad', text: `You do not hold ${describe(a.give)}.` }); return false; }
    const id = t.nextOffer++;
    t.offers.push({ id, from: i, to: j, give: a.give, get: a.get, round: t.round });
    town.log.push({ round: t.round, kind: '', text: `Offer #${id} to ${t.seats[j].name}: ${describe(a.give)} for ${describe(a.get)}.` });
    t.seats[j].town.log.push({ round: t.round, kind: '', text: `${t.seats[i].name} offers #${id}: ${describe(a.give)} for ${describe(a.get)}.` });
    return true;
  }

  function settleOffer(t, j, id, yes) {
    const town = t.seats[j].town;
    const k = t.offers.findIndex((o) => o.id === id && o.to === j);
    if (k < 0) { town.log.push({ round: t.round, kind: 'bad', text: `No offer #${id} is open to you.` }); return false; }
    const o = t.offers[k];
    const from = t.seats[o.from].town;
    if (!yes) {
      t.offers.splice(k, 1);
      town.log.push({ round: t.round, kind: '', text: `Declined offer #${id}.` });
      from.log.push({ round: t.round, kind: '', text: `${t.seats[j].name} declines offer #${id}.` });
      return true;
    }
    if (!canPay(from, o.give)) { town.log.push({ round: t.round, kind: 'bad', text: `${t.seats[o.from].name} no longer holds ${describe(o.give)}.` }); return false; }
    if (!canPay(town, o.get)) { town.log.push({ round: t.round, kind: 'bad', text: `You do not hold ${describe(o.get)}.` }); return false; }
    move(from, town, o.give);
    move(town, from, o.get);
    t.offers.splice(k, 1);
    town.log.push({ round: t.round, kind: 'good', text: `Deal #${id}: took ${describe(o.give)}, gave ${describe(o.get)}.` });
    from.log.push({ round: t.round, kind: 'good', text: `Deal #${id} struck with ${t.seats[j].name}: gave ${describe(o.give)}, took ${describe(o.get)}.` });
    return true;
  }

  /** A seat is done for the round. When every seat is, night falls. */
  function pass(t, i) {
    const s = t.seats[i];
    s.done = true;
    s.town.log.push({ round: t.round, kind: '', text: `Passed with ${E.remainingEffort(s.town)}h unspent.` });
    if (t.mode === 'turns') {
      const order = turnOrder(t);
      const next = order.find((k) => !t.seats[k].done);
      if (next !== undefined) t.turn = next;
    }
    if (t.seats.every((x) => x.done)) night(t);
    return true;
  }

  /** The hourglass has run out: every seat that has not passed, passes now. */
  function callTime(t) {
    if (t.phase !== 'actions') return false;
    for (let i = 0; i < t.seats.length; i++) if (!t.seats[i].done) pass(t, i);
    return true;
  }


  /* ------------------------------------------------------------ the road */

  const transportMode = (id) => D.raw.transport.modes.find((m) => m.id === id);
  /* What a load weighs, in kilograms: every unit at its massKg, and coin at its own weight. */
  const coinKg = () => R.currency.massKgEach;
  const kgOf = (b, coin = 0) => Object.entries(b || {}).reduce((n, [k, q]) => n + (k === 'coin' ? q * coinKg() : (D.byId.commodity.get(k) || { massKg: 0 }).massKg * q), 0) + coin * coinKg();
  const kgText = (n) => `${Math.round(n * 10) / 10} kg`;

  /**
   * How many day legs a journey takes, worked out and never written down: the
   * route's ground, hex by hex, against the mode's pace and what each hex costs
   * it (data/travel.json, Pace). A hex that costs more than what is left of
   * today's pace waits for tomorrow; one that costs more than a whole day's
   * pace may be entered as the whole of a leg begun with a full track. Returns
   * null where the mode cannot cross a hex of the ground at all.
   */
  function planLegs(routeId, modeId, fromPlace, roads) {
    const route = D.raw.places.routes.find((r) => r.id === routeId);
    const tm = transportMode(modeId);
    const move = D.raw.travel.modes.list.find((m) => m.id === ((tm && tm.travels) || modeId));
    if (!route || !move) return null;
    const order = route.ground.map((_, k) => k);
    if (fromPlace && route.between[0] !== fromPlace) order.reverse();
    const pace = move.pace;
    const legs = [[]];
    let left = pace;
    for (const h of order) {
      /* A hex with a road on it costs the mode's road cost whatever lies under
         it - for a mode that has one (travel.json: "road"). */
      const laid = roads && roads[h] !== null && roads[h] !== undefined && move.road !== undefined;
      const cost = laid ? move.road : move.hexCost[route.ground[h]];
      if (cost === null || cost === undefined) return null;
      if (left < cost && left < pace) { legs.push([]); left = pace; }
      legs[legs.length - 1].push(h);
      left = Math.max(0, left - cost);
    }
    return legs;
  }

  function legsFor(routeId, modeId, fromPlace, roads) {
    const plan = planLegs(routeId, modeId, fromPlace, roads);
    return plan === null ? null : plan.length;
  }

  function routeBetween(a, b) {
    return D.raw.places.routes.find((r) => r.between.includes(a) && r.between.includes(b));
  }

  const bad = (town, round, text) => { town.log.push({ round, kind: 'bad', text }); return false; };

  /**
   * Phase "Load Cargo" and the first leg: one trader (a worker) leaves with
   * cargo for another place. Book I (Loading and routes) says the goods leave
   * the stockpile for the vehicle's board, packaging goes with them, the job is
   * an hour plus the mode's loading effort, and a porter is a worker gone the
   * whole journey. It does NOT say who a trader is, whether they eat on the
   * road, or whether a vehicle must be bought first; the table did the least.
   */
  function setOut(t, i, a) {
    const s = t.seats[i], town = s.town;
    const r = t.round;
    if (town.trader) return bad(town, r, 'Your trader is already out.');
    const to = a.to;
    if (!t.markets[to] || to === s.place) return bad(town, r, `Trip to where? Places: ${Object.keys(t.markets).join(', ')}.`);
    const route = routeBetween(s.place, to);
    if (!route) return bad(town, r, `No route joins ${s.place} and ${to}.`);
    const mode = transportMode(a.mode || 'porter');
    if (!mode) return bad(town, r, `No such mode: ${a.mode}.`);
    if (mode.requires !== 'none') return bad(town, r, `A ${mode.name} needs a ${mode.requires}, and a town cannot build one yet.`);
    const stop = TE.stoppedBy(t, mode.id, route);
    if (stop) return bad(town, r, `A ${mode.name} cannot set out: ${stop.from} holds it for ${stop.rounds} more round${stop.rounds === 1 ? '' : 's'}.`);
    const plan = planLegs(route.id, mode.id, s.place, TE.roadsOf(t, route.id));
    if (plan === null) return bad(town, r, `A ${mode.name} cannot cross that ground.`);
    const legs = plan.length;
    if (town.workers < 2) return bad(town, r, 'You cannot spare the worker.');

    const load = Object.fromEntries(bundle(a.load).filter(([k]) => k !== 'coin'));
    const coin = Number((a.load || {}).coin) || 0;
    const T = D.raw.transport.trader, meal = D.byId.commodity.get(T.meal);
    const meals = Math.ceil((2 * legs) / T.daysPerMeal);
    /* Everything that goes weighs: the cargo, the coin, the food for the whole trip and the sacks and crates it travels in. */
    const wrap = kgOf(Object.fromEntries((mode.packaging || []).map((p) => [p.commodity, p.qty])));
    const weight = kgOf(load, coin) + meals * meal.massKg + wrap;
    if (weight > mode.capacity) return bad(town, r, `That is ${kgText(kgOf(load, coin))} of cargo and coin, ${kgText(meals * meal.massKg)} of food for ${2 * legs} days on the road there and back and ${kgText(wrap)} of packaging, ${kgText(weight)} in all, and a ${mode.name} carries ${kgText(mode.capacity)}.`);
    if (coin > town.coin) return bad(town, r, 'You do not hold that much coin.');
    const need = {};
    for (const [k, n] of Object.entries(load)) need[k] = (need[k] || 0) + n;
    need[T.meal] = (need[T.meal] || 0) + meals;
    for (const p of mode.packaging || []) need[p.commodity] = (need[p.commodity] || 0) + p.qty;
    const short = Object.entries(need).filter(([k, n]) => (town.stock[k] || 0) < n);
    if (short.length) return bad(town, r, `Short of ${short.map(([k, n]) => `${n} ${D.name('commodity', k)}`).join(', ')} (packaging goes with the cargo).`);
    const owns = town.vehicles.includes(mode.id);
    const price = mode.buyCost && !owns ? mode.buyCost : 0;
    if (price && town.coin < price + coin) return bad(town, r, `A ${mode.name} costs ${price}${R.currency.symbol} to buy.`);
    const hours = 1 + (mode.effortToLoad || 0);
    /* A toll an event card put on a place is paid at the gate, on the cargo, out of the town's own purse. */
    const gate = TE.tollFor(t, route, load);
    if (gate && coin + price + gate > town.coin) return bad(town, r, `There is a toll of ${gate}${R.currency.symbol} on this cargo and you cannot pay it.`);
    if (!E.spendHours(town, hours)) return false;
    town.coin -= gate;
    if (gate) town.log.push({ round: r, kind: 'bad', text: `Toll at the gate: ${gate}${R.currency.symbol}.` });

    for (const [k, n] of Object.entries(need)) { town.stock[k] -= n; if (town.stock[k] <= 0) delete town.stock[k]; }
    town.coin -= coin + price;
    if (price) { town.vehicles.push(mode.id); town.log.push({ round: r, kind: 'bad', text: `Bought a ${mode.name} for ${price}${R.currency.symbol}; it is the town's from now on.` }); gap(t, i, 'vehicle', `A ${mode.name} was bought on first use for ${price}${R.currency.symbol}; Book I gives its price and does not say where it is bought (interim: the town hall, once).`); }
    town.trader = { mode: mode.id, route: route.id, seat: i, from: s.place, to, at: null, legsLeft: legs, plan, progress: 0, pack: { stock: load, coin }, packaging: (mode.packaging || []).map((p) => ({ ...p })) };
    town.log.push({ round: r, kind: 'good', text: `Loaded a ${mode.name} for ${to}: ${describe({ ...load, coin })}; ${hours}h; ${legs} day${legs === 1 ? '' : 's'} on the road.` });
    town.log.push({ round: r, kind: '', text: `The trader packed ${meals} ${D.name('commodity', T.meal)} for the road there and back (${kgText(meals * meal.massKg)}) and eats nothing at home while away.` });
    return true;
  }

  /** The trader, already at the far place, sets off home. */
  function setHome(t, i) {
    const s = t.seats[i], town = s.town, tr = town.trader;
    if (!tr || tr.at === null) return bad(town, t.round, 'Your trader is not at a market.');
    const from = tr.at;
    const route = D.raw.places.routes.find((x) => x.id === tr.route);
    const stop = TE.stoppedBy(t, tr.mode, route);
    if (stop) return bad(town, t.round, `Your trader cannot set off: ${stop.from} holds the road for ${stop.rounds} more round${stop.rounds === 1 ? '' : 's'}.`);
    const plan = planLegs(tr.route, tr.mode, from, TE.roadsOf(t, tr.route));
    const legs = plan.length;
    /* The food for the way home was packed with the way out, so the trader needs nothing more to start. */
    tr.legsLeft = legs; tr.plan = plan; tr.progress = 0; tr.to = s.place; tr.from = from; tr.at = null;
    town.log.push({ round: t.round, kind: '', text: `Trader sets off home: ${legs} day${legs === 1 ? '' : 's'}.` });
    return true;
  }

  /**
   * The trader's pack trades at the place it stands in, through the engine's
   * own trade(): a stand-in town that holds the pack, the market of that place
   * and the owner's merchant specialist, if there is one. Nothing is priced
   * here. Book I says "every printed settlement keeps a market"; these places
   * are towns, so the table asks that somebody at the place has built one.
   */
  function tradeAway(t, i, a) {
    const s = t.seats[i], town = s.town, tr = town.trader;
    if (!tr || tr.at !== a.at) return bad(town, t.round, `Your trader is not at ${a.at}.`);
    if (!t.seats.some((x) => x.place === a.at && E.ownedBuilding(x.town, 'market'))) {
      return bad(town, t.round, `Nobody at ${a.at} has built a market, so there is no board to trade with.`);
    }
    const qty = Number(a.qty) || 1;
    if (a.kind === 'buy') {
      const room = mode_capacity(tr) - kgOf(tr.pack.stock, tr.pack.coin);
      const c = D.byId.commodity.get(a.id);
      if (c.massKg * qty > room) return bad(town, t.round, `The pack has ${kgText(room)} of room and that is ${kgText(c.massKg * qty)}.`);
    }
    const proxy = {
      coin: tr.pack.coin, stock: tr.pack.stock, market: t.markets[a.at], rng: t.rng, round: t.round,
      buildings: [{ id: 'market' }], specialists: town.specialists, log: [], onGap: town.onGap,
    };
    const ok = E.trade(proxy, a.id, qty, a.kind);
    tr.pack.coin = proxy.coin;
    for (const l of proxy.log) town.log.push({ ...l, text: `${a.at}: ${l.text}` });
    return ok;
  }

  const mode_capacity = (tr) => transportMode(tr.mode).capacity;

  /**
   * Night, before the Production Tick: every trader on the road goes a day leg
   * and may arrive. Arriving at the far place leaves them standing there for
   * the morning; arriving home unloads into the stockpile - which is where
   * Book I says arriving cargo goes, at the Production Tick - and the worker
   * is home to roll.
   */
  function travelNight(t) {
    for (const [i, s] of t.seats.entries()) {
      const town = s.town, tr = town.trader;
      if (!tr || tr.at !== null) continue;
      const route = D.raw.places.routes.find((x) => x.id === tr.route);
      const stop = TE.stoppedBy(t, tr.mode, route);
      if (stop) { town.log.push({ round: t.round, kind: 'bad', text: `Trader held on the road to ${tr.to} by ${stop.from}: no leg tonight.` }); continue; }
      tr.progress = (tr.progress || 0) + TE.paceTonight(t, tr.mode, route);
      if (tr.progress < 1) { town.log.push({ round: t.round, kind: 'bad', text: `Trader slowed on the road to ${tr.to}: half a leg tonight.` }); continue; }
      tr.progress = 0;
      const hexes = (tr.plan || [])[tr.plan.length - tr.legsLeft] || [];
      for (const p of TE.legToll(t, tr, hexes)) {
        town.log.push({ round: t.round, kind: 'bad', text: `Toll to ${t.seats[p.owner].name} for their road: ${p.paid}${R.currency.symbol}${p.paid < p.owed ? ` of ${p.owed}${R.currency.symbol} owed (the pack ran out of coin)` : ''}.` });
        t.seats[p.owner].town.log.push({ round: t.round, kind: 'good', text: `${p.paid}${R.currency.symbol} road toll from ${s.name}'s trader.` });
        /* P-27: what the pack could not pay is owed, and the town settles it at Feeding. */
        if (p.paid < p.owed) (town.tollDebts = town.tollDebts || []).push({ owner: p.owner, coin: p.owed - p.paid });
      }
      tr.legsLeft -= 1;
      if (tr.legsLeft > 0) { town.log.push({ round: t.round, kind: '', text: `Trader on the road to ${tr.to}: ${tr.legsLeft} day${tr.legsLeft === 1 ? '' : 's'} to go.` }); continue; }
      if (tr.to !== s.place) { tr.at = tr.to; town.log.push({ round: t.round, kind: 'good', text: `Trader reaches ${tr.to}.` }); continue; }
      for (const [k, n] of Object.entries(tr.pack.stock)) town.stock[k] = (town.stock[k] || 0) + n;
      for (const p of tr.packaging) town.stock[p.commodity] = (town.stock[p.commodity] || 0) + p.qty;
      town.coin += tr.pack.coin;
      town.log.push({ round: t.round, kind: 'good', text: `Trader home with ${describe({ ...tr.pack.stock, coin: tr.pack.coin })}; packaging back in the stockpile.` });
      town.trader = null;
    }
  }

  /**
   * A road toll the pack could not pay (P-27, rules.json infrastructure.toll.debt):
   * the town pays its owner in the Feeding phase, before anybody eats, and every
   * full unrestPerCoin coin it cannot pay is 1 unrest. Then the debt is cleared.
   */
  function settleTollDebts(t, s) {
    const town = s.town, debts = town.tollDebts || [];
    if (!debts.length) return;
    const per = R.infrastructure.toll.debt.unrestPerCoin;
    for (const d of debts) {
      const paid = Math.min(d.coin, Math.max(0, town.coin));
      town.coin -= paid;
      t.seats[d.owner].town.coin += paid;
      const unrest = Math.floor((d.coin - paid) / per);
      town.unrest += unrest;
      town.log.push({ round: t.round, kind: 'bad', text: `Road toll owed to ${t.seats[d.owner].name}: paid ${paid}${R.currency.symbol} of ${d.coin}${R.currency.symbol}${unrest ? `; ${unrest} unrest for the rest` : ''}.` });
      if (paid) t.seats[d.owner].town.log.push({ round: t.round, kind: 'good', text: `${paid}${R.currency.symbol} road toll owed by ${s.name}'s town, paid.` });
    }
    town.tollDebts = [];
  }

  /* ------------------------------------------------------------ the night */

  /**
   * Phases 4, 5 and 6, which nobody plays: every town's tick, every town's
   * feeding, then every MARKET rolled once by one hand for the whole table,
   * and turn order passes to the left.
   *
   * Offers still open at nightfall lapse: a deal is struck in the Actions phase
   * or not at all.
   */
  function night(t) {
    t.phase = 'night';
    travelNight(t);
    for (const s of t.seats) E.productionTick(s.town);
    for (const s of t.seats) settleTollDebts(t, s);
    for (const s of t.seats) E.feedingPhase(s.town);
    for (const place of Object.keys(t.markets)) {
      const roller = { market: t.markets[place], rng: t.rng, stock: {}, log: [], round: t.round };
      E.rollMarket(roller);
      for (const l of roller.log) note(t, l.text);
    }
    for (const s of t.seats) E.closeRound(s.town);
    for (const place of Object.keys(t.markets)) {
      for (const sh of E.ageMarket(t.markets[place])) note(t, `A shove on the market at ${place} has run its rounds and comes back.`);
    }
    TE.ageHolds(t);
    for (const c of TE.lapseChoices(t)) note(t, `Choice #${c.id} (${c.card}) was not answered and lapsed.`);
    t.offers = [];
    t.first = (t.first + 1) % t.seats.length;
    if (t.seats.some((s) => s.town.over)) {
      t.phase = 'over';
      note(t, `Game over after ${t.round} rounds.`);
      return;
    }
    beginRound(t);
  }

  /* ------------------------------------------------------------ reading it */

  function scores(t) {
    return t.seats.map((s) => ({ name: s.name, ...E.score(s.town) }));
  }

  global.Table = { newTable, act, pass, callTime, cannotAct, turnOrder, scores, leader, canReach, legsFor, planLegs, roadsOf: (t, id) => TE.roadsOf(t, id), roadCost: (c) => TE.roadCost(c), MODES };
})(typeof window !== 'undefined' ? window : globalThis);
