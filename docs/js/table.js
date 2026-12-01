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
   * A new table. `seats` is [{ name, peopleId }]; every town stands at the one
   * market place, 'home', for now. `mode` is 'simultaneous' (the default) or
   * 'turns'.
   */
  function newTable(options) {
    const o = options || {};
    const seed = o.seed || Math.floor(Math.random() * 1e9);
    const mode = o.mode || 'simultaneous';
    if (!MODES.includes(mode)) throw new Error(`mode must be one of ${MODES.join(', ')}`);
    const rng = mulberry32(seed);
    const depletion = {};
    const t = {
      seed, rng, mode,
      round: 0,
      phase: 'setup',
      first: 0,
      turn: 0,
      depletion,
      markets: {},
      seats: [],
      offers: [],
      nextOffer: 1,
      log: [],
      gaps: [],
    };
    t.markets.home = E.newMarket('home', rng, { depletion, seated: true });

    const list = o.seats && o.seats.length ? o.seats : [{ peopleId: 'human' }, { peopleId: 'human' }];
    list.forEach((s, i) => {
      const town = E.newGame({ peopleId: s.peopleId || 'human', seed, rng, market: t.markets.home });
      town.log.length = 0;
      town.onGap = (kind, text) => gap(t, i, kind, text);
      t.seats.push({ name: s.name || `Seat ${i + 1}`, peopleId: town.peopleId, town, done: false });
    });

    note(t, `${t.seats.length} seats at one market, ${mode} play, seed ${seed}.`);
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

    const order = turnOrder(t);
    for (const i of order) turnCard(t, i);
    const late = D.raw.events && D.raw.events.deck && D.raw.events.deck.lateGame;
    if (late && t.round >= late.round) turnCard(t, t.first);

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
  function turnCard(t, i) {
    const drawer = t.seats[i];
    const card = E.drawCard(drawer.town);
    drawer.town.event = card;
    note(t, `${drawer.name} turns ${card.name} (${card.scope}): ${card.text}`);

    let hit = [i];
    if (card.scope === 'global') hit = t.seats.map((_, k) => k);
    if (card.scope === 'targeted' && card.category === 'crime') {
      hit = [leader(t)];
      gap(t, i, 'leader', 'A crime card hits "the leader", and Book I does not say how the leader is counted (R-22, P-12). The table used the highest score so far, ties to the drawer.');
    }
    if (card.scope === 'local') {
      gap(t, i, 'region', `${card.name} is local, and a game at one market place has no regions to roll between; the drawer took it.`);
    }
    if (card.scope === 'offer') {
      gap(t, i, 'offer', `${card.name} is an offer; the harness does not resolve offers, so it is listed for the players and not applied.`);
      return;
    }
    const applied = (fx) => (fx.type === 'effort' && (fx.target === 'all-workers' || fx.target === 'workers-on-terrain')) ||
      (fx.type === 'crop' && (fx.op === 'advance' || fx.op === 'pause')) || (fx.type === 'price' && fx.op === 'shift' && fx.family) ||
      (fx.type === 'commodity-loss' && fx.op === 'coin-per-building');
    const skipped = (card.effects || []).filter((fx) => !applied(fx));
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
    /* The market half once, at the market - never once per town it hit. */
    E.applyEvent(drawer.town, card, { town: false, market: true });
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
   *   buy / sell {id, qty} trade with the board at this town's market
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
      case 'buy': case 'sell': ok = E.trade(town, action.id, Number(action.qty) || 1, action.kind); break;
      case 'buy-tool': ok = E.buyTool(town, action.id, action.size); break;
      case 'craft-tool': ok = E.craftTool(town, action.id, action.size); break;
      case 'train': ok = E.trainSpecialist(town, action.id); break;
      case 'offer': ok = makeOffer(t, i, action); break;
      case 'accept': ok = settleOffer(t, i, Number(action.offer), true); break;
      case 'decline': ok = settleOffer(t, i, Number(action.offer), false); break;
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
    return t.seats[i].town.market.place === t.seats[j].town.market.place;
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
    for (const s of t.seats) E.productionTick(s.town);
    for (const s of t.seats) E.feedingPhase(s.town);
    for (const place of Object.keys(t.markets)) {
      const roller = { market: t.markets[place], rng: t.rng, stock: {}, log: [], round: t.round };
      E.rollMarket(roller);
      for (const l of roller.log) note(t, l.text);
    }
    for (const s of t.seats) E.closeRound(s.town);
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

  global.Table = { newTable, act, pass, callTime, cannotAct, turnOrder, scores, leader, canReach, MODES };
})(typeof window !== 'undefined' ? window : globalThis);
