/*
 * game1 table events and roads - what an event card does to the ROAD and to the
 * MARKETS, and what a laid road does to a journey. No DOM, and no number of its
 * own: every figure here is read off the card that carries it (data/events.json),
 * the route (data/places.json), the mode (data/transport.json, data/travel.json),
 * the building (data/buildings.json) or the rules (rules.json infrastructure).
 *
 * docs/js/table.js owns the table; this file is handed the table and the little
 * helpers it needs (gap, note), so the two cannot disagree about which round it
 * is, and a game replays the same way with or without it loaded in a different
 * order. engine.js keeps the TOWN half of an event (effort, crops, coin) and the
 * plain price shove; this file does the rest the table can honestly do and
 * writes down, as a gap, the rest it cannot.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const R = D.rules;
  const E = global.Engine;

  const families = () => [...new Set(D.commodities.map((c) => c.category))];
  const terrainCode = (name) => { const t = (D.raw.terrain.terrains || []).find((x) => x.id === name); return t ? t.code : null; };
  const routeOf = (id) => D.raw.places.routes.find((r) => r.id === id);
  const valueOf = (id) => (D.byId.commodity.get(id) || { baseValue: 0 }).baseValue;

  function state(t) {
    if (!t.holds) { t.holds = []; t.tolls = []; t.roads = {}; }
    if (!t.choices) { t.choices = []; t.nextChoice = 1; }
    return t;
  }

  /* ------------------------------------------------------------ the card */

  /**
   * The effects of one card that engine.js does not apply: movement, cargo, the
   * rest of price, and the one town effect (unrest) the road cards carry.
   * `ctx` = { drawer, hit, reach, region, gap, note } where `hit` is the seats the
   * card's scope reaches and `reach` the places whose MARKET it reaches.
   * Returns the list of effects it handled, so the table can say what is left.
   */
  function resolve(t, card, ctx) {
    state(t);
    const done = [];
    for (const fx of card.effects || []) {
      let did = false;
      if (fx.type === 'movement' && fx.op === 'block') did = block(t, card, fx, ctx);
      else if (fx.type === 'movement' && fx.op === 'slow') did = slow(t, card, fx, ctx);
      else if (fx.type === 'movement' && fx.op === 'toll') did = toll(t, card, fx, ctx);
      else if (fx.type === 'cargo' && (fx.op === 'steal' || fx.op === 'loss-fraction')) did = cargo(t, card, fx, ctx);
      else if (fx.type === 'price' && fx.op === 'band') did = band(t, card, fx, ctx);
      else if (fx.type === 'price' && fx.op === 'shift-random-family') did = randomFamily(t, card, fx, ctx);
      else if (fx.type === 'unrest' && (fx.op === 'add' || fx.op === 'remove')) did = unrest(t, card, fx, ctx);
      else if (fx.type === 'commodity-loss' && fx.op === 'all-of') did = loseAll(t, card, fx, ctx);
      else if (fx.type === 'tool' && fx.op === 'break') did = breakTool(t, card, fx, ctx);
      else if (fx.type === 'population' && fx.op === 'remove' && fx.target === 'one-coastal-town') did = pressGang(t, card, fx, ctx);
      if (did) done.push(fx);
    }
    if (done.length && (card.mitigations || []).length) {
      ctx.gap(ctx.drawerIndex, 'mitigation', `${card.name} has ${card.mitigations.length} mitigation${card.mitigations.length === 1 ? '' : 's'} ("${card.mitigations[0]}"${card.mitigations.length > 1 ? ', ...' : ''}) the table did not apply; the full effect was taken.`);
    }
    return done;
  }

  function block(t, card, fx, ctx) {
    const places = card.scope === 'local' ? ctx.reach : null;
    t.holds.push({ kind: 'block', modes: fx.modes || null, terrain: fx.terrain || null, rounds: fx.rounds || 1, places, from: card.id });
    ctx.note(`${card.name}: ${describeHold(fx)} for ${fx.rounds || 1} round${(fx.rounds || 1) === 1 ? '' : 's'}${places ? ` around ${places.join(', ')}` : ''}.`);
    return true;
  }

  function slow(t, card, fx, ctx) {
    t.holds.push({ kind: 'slow', value: fx.value, modes: fx.modes || null, terrain: null, rounds: fx.rounds || 1, places: null, from: card.id });
    ctx.note(`${card.name}: ${(fx.modes || []).join(' and ')} go ${fx.value} as far for ${fx.rounds || 1} round${(fx.rounds || 1) === 1 ? '' : 's'}.`);
    return true;
  }

  const describeHold = (fx) => `no ${[...(fx.modes || []), ...(fx.terrain || []).map((x) => `crossing of ${x}`)].join(' or ') || 'movement'}`;

  function toll(t, card, fx, ctx) {
    const place = (ctx.reach || [])[0];
    t.tolls.push({ place, value: fx.value, rounds: fx.rounds || 1, from: card.id });
    ctx.note(`${card.name}: ${fx.value}${R.currency.symbol} a cargo token to enter or leave ${place} by road.`);
    if (!fx.rounds) ctx.gap(ctx.drawerIndex, 'duration', `${card.name}: the text names a number of rounds its effect does not carry; the table took one.`);
    return true;
  }

  /**
   * Cargo on the road. `unit` says whether `value` is a `fraction` of the tokens carried or a
   * number of `tokens` (P-26), so nothing is read off the size of the figure. A
   * fraction rounds up (a thief takes the odd token). Highest value first.
   */
  function cargo(t, card, fx, ctx) {
    const targets = card.scope === 'global' || fx.target === 'all-players' ? t.seats.map((_, k) => k) : ctx.hit;
    for (const k of targets) {
      const town = t.seats[k].town, tr = town.trader;
      if (!tr || tr.at !== null) continue;
      if (fx.modes && !fx.modes.includes(tr.mode)) continue;
      const tokens = Object.entries(tr.pack.stock).flatMap(([id, n]) => Array(n).fill(id)).sort((a, b) => valueOf(b) - valueOf(a));
      if (!tokens.length) continue;
      const take = fx.unit === 'tokens' ? Math.min(tokens.length, fx.value) : Math.ceil(tokens.length * fx.value);
      const gone = {};
      for (const id of tokens.slice(0, take)) { gone[id] = (gone[id] || 0) + 1; tr.pack.stock[id] -= 1; if (!tr.pack.stock[id]) delete tr.pack.stock[id]; }
      town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: ${Object.entries(gone).map(([id, n]) => `${n} ${D.name('commodity', id)}`).join(', ')} ${fx.op === 'steal' ? 'taken from' : 'lost off'} the ${tr.mode} on the road.` });
    }
    if (!fx.unit) ctx.gap(ctx.drawerIndex, 'unit', `${card.name}: the effect does not say whether its value is a fraction or a number of tokens (P-26); the table took a fraction.`);
    return true;
  }

  /* A band shove that is not a plain family shove: all families, one family, the
     family the drawer holds most of, or "the region" - always on the markets the
     card reaches. A shove with no rounds stays, as the plain one does. */
  function band(t, card, fx, ctx) {
    let fams = fx.family === 'all' ? families() : [fx.family];
    if (fx.family === 'one-of-yours') {
      const town = t.seats[ctx.drawerIndex].town;
      const held = {};
      for (const [id, n] of Object.entries(town.stock)) { const c = D.byId.commodity.get(id); if (c) held[c.category] = (held[c.category] || 0) + n; }
      const best = Object.entries(held).sort((a, b) => b[1] - a[1])[0];
      if (!best) { ctx.note(`${card.name}: ${t.seats[ctx.drawerIndex].name} holds nothing to be undercut on.`); return true; }
      fams = [best[0]];
      ctx.gap(ctx.drawerIndex, 'family', `${card.name} asks for the family a player "sells most of"; nobody counts sales, so the table took the family held in greatest number (${best[0]}).`);
      if (card.scope === 'targeted') ctx.gap(ctx.drawerIndex, 'market-is-place', `${card.name} puts one player's sales at two bands worse and everyone else's one better; a market is one board for every seller, so the whole place took the shove.`);
    }
    if (fx.target === 'region' && fx.family === 'food') fams = ['food', 'drink'];
    for (const place of ctx.reach) for (const f of fams) E.shiftBand({ market: t.markets[place] }, f, fx.value, fx.rounds);
    ctx.note(`${card.name}: ${fams.join(' and ')} ${fx.value > 0 ? 'up' : 'down'} ${Math.abs(fx.value)} at ${ctx.reach.join(', ')}${fx.rounds ? ` for ${fx.rounds} rounds` : ''}.`);
    if (!fx.rounds && card.text && /rounds?\b/.test((fx.text || '') + card.text)) ctx.gap(ctx.drawerIndex, 'duration', `${card.name}: the text names a number of rounds the effect does not carry; the shove was left in place.`);
    return true;
  }

  function randomFamily(t, card, fx, ctx) {
    const fams = families();
    const pick = fams[Math.floor(t.rng() * fams.length)];
    for (const place of ctx.reach) E.shiftBand({ market: t.markets[place] }, pick, fx.value, fx.rounds);
    ctx.note(`${card.name}: rolled ${pick} - up ${fx.value} for ${fx.rounds || 'all'} rounds.`);
    return true;
  }

  function unrest(t, card, fx, ctx) {
    const sign = fx.op === 'add' ? 1 : -1;
    for (const k of ctx.hit) {
      const town = t.seats[k].town;
      if (fx.target === 'all-towns-with-a-market' && !E.ownedBuilding(town, 'market')) continue;
      if (sign > 0) E.raiseUnrest(town, fx.value);
      else town.unrest = Math.max(0, town.unrest - fx.value);
      town.log.push({ round: t.round, kind: sign > 0 ? 'bad' : 'good', text: `${card.name}: ${sign > 0 ? '+' : '-'}${fx.value} unrest.` });
    }
    if (fx.condition) ctx.gap(ctx.drawerIndex, 'condition', `${card.name}: "${fx.condition}" was not checked.`);
    return true;
  }


  /* ------------------------------------------------------------ targeted cards on a town */

  /** Every unit of one commodity in the drawer's town is gone (Curdled Brew). */
  function loseAll(t, card, fx, ctx) {
    for (const k of ctx.hit) {
      const town = t.seats[k].town, n = town.stock[fx.commodity] || 0;
      delete town.stock[fx.commodity];
      town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: ${n} ${D.name('commodity', fx.commodity)} lost.` });
    }
    ctx.gap(ctx.drawerIndex, 'one-town', `${card.name} says "one of your towns"; a seat has one town, so it took that one.`);
    return true;
  }

  /** One tool of the named kind comes off the board (the alembic). */
  function breakTool(t, card, fx, ctx) {
    for (const k of ctx.hit) {
      const town = t.seats[k].town, tool = E.findTool(town, fx.tool);
      if (!tool) { town.log.push({ round: t.round, kind: '', text: `${card.name}: no ${D.name('tool', fx.tool)} to break.` }); continue; }
      town.tools = town.tools.filter((x) => x.uid !== tool.uid);
      town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: the ${D.name('tool', fx.tool)} is broken and comes off the board.` });
    }
    return true;
  }

  /** Workers taken, and one unrest in that town. A town always keeps one worker. */
  function pressGang(t, card, fx, ctx) {
    for (const k of ctx.hit) {
      const town = t.seats[k].town, n = Math.min(fx.value, Math.max(0, town.workers - 1));
      town.workers -= n;
      E.raiseUnrest(town, 1);
      town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: ${n} worker${n === 1 ? '' : 's'} taken, +1 unrest.` });
    }
    ctx.gap(ctx.drawerIndex, 'coastal', `${card.name} names a coastal town; the table has no coast to test, so the drawer's town took it, and the workers do not come back (the card's mitigation is not played).`);
    return true;
  }

  /* ------------------------------------------------------------ offers */

  const coinIn = (label) => { const m = /\((\d+) coin\)/.exec(label || ''); return m ? Number(m[1]) : 0; };

  /**
   * An offer card is laid in front of the drawer as a pending choice. It is
   * answered with `choose <id> <n>` (n counts the branches from 1) before the
   * round ends; one left unanswered lapses and nothing happens. Cards that
   * are only "accept or pass" text, with no branches, are listed and not played.
   */
  function offer(t, card, i, ctx) {
    state(t);
    const ch = (card.effects || []).find((fx) => fx.type === 'choice' && fx.branches);
    if (!ch) {
      ctx.gap(i, 'offer', `${card.name} is an offer whose terms are only prose; the table lists it and does not play it.`);
      return false;
    }
    const id = t.nextChoice++;
    t.choices.push({ id, seat: i, card: card.id, round: t.round });
    ctx.note(`${t.seats[i].name} may choose on ${card.name} (#${id}): ${ch.branches.map((b, k) => `${k + 1} ${b.label}`).join(' or ')}. Answer: ${t.seats[i].name} choose ${id} <n>.`);
    return true;
  }

  /** Answer a pending choice. Returns true if it was settled (even by a refusal that costs something). */
  function choose(t, i, id, pick, bad) {
    state(t);
    const town = t.seats[i].town, r = t.round;
    const k = t.choices.findIndex((c) => c.id === id && c.seat === i);
    if (k < 0) return bad(town, r, `No choice #${id} is waiting for ${t.seats[i].name}.`);
    const card = D.raw.events.cards.find((c) => c.id === t.choices[k].card);
    const ch = card.effects.find((fx) => fx.type === 'choice');
    const b = ch.branches[Number(pick) - 1];
    if (!b) return bad(town, r, `${card.name} has ${ch.branches.length} branches; pick 1 to ${ch.branches.length}.`);
    const cost = coinIn(b.label);
    if (cost && town.coin < cost) return bad(town, r, `${b.label} needs ${cost}${R.currency.symbol}.`);
    const out = [];
    for (const fx of b.effects) {
      if (fx.op === 'sell-at-premium') {
        const units = [];
        for (const [c, n] of Object.entries(town.stock)) for (let q = 0; q < n; q++) units.push(c);
        units.sort((a, c) => valueOf(c) - valueOf(a));
        const sold = units.slice(0, fx.qty);
        let gain = 0;
        for (const c of sold) { town.stock[c] -= 1; if (!town.stock[c]) delete town.stock[c]; gain += Math.round(valueOf(c) * fx.value); }
        town.coin += gain;
        out.push(`sold ${sold.length} unit${sold.length === 1 ? '' : 's'} for ${gain}${R.currency.symbol}, dearest first`);
      } else if (fx.type === 'unrest' && fx.op === 'add') { E.raiseUnrest(town, fx.value); out.push(`+${fx.value} unrest`); }
      else if (fx.op === 'add-soldier') {
        town.soldiers = (town.soldiers || []).concat([{ n: fx.value, rounds: fx.rounds }]);
        out.push(`${fx.value} soldiers for ${fx.rounds} rounds`);
      } else if (fx.op === 'add' && fx.type === 'population') {
        const beds = town.buildings.reduce((n, x) => n + ((D.byId.building.get(x.id) || {}).housing || 0), 0);
        const food = town.stock.grain || 0;
        if (beds - town.workers - (town.arriving || 0) >= fx.value && food >= 4) { town.arriving = (town.arriving || 0) + fx.value; out.push(`${fx.value} workers will move in at the end of the round`); }
        else out.push('no room or under 4 food, so they move on; nothing happens');
      } else if (fx.op === 'train-specialist') {
        const prof = (D.professions || [])[0];
        if (town.workers < 2 || !prof) { out.push('no worker to spare; nothing happens'); }
        else { town.specialists.push(prof.id); out.push(`a worker becomes a ${prof.name}`); }
      } else { out.push(`"${fx.text}" is not played by the table`); }
    }
    town.coin -= cost;
    t.choices.splice(k, 1);
    town.log.push({ round: r, kind: 'good', text: `${card.name}: ${b.label}${cost ? ` (paid ${cost}${R.currency.symbol})` : ''}${out.length ? ' - ' + out.join('; ') : ''}.` });
    return true;
  }

  /** End of round: a choice not answered lapses. */
  function lapseChoices(t) {
    state(t);
    const gone = t.choices.splice(0);
    return gone;
  }

  /* ------------------------------------------------------------ holds on the road */

  /** The hold that stops this mode on this route today, or null. */
  function stoppedBy(t, modeId, route) {
    state(t);
    const codes = new Set(route.ground);
    return t.holds.find((h) => h.kind === 'block' &&
      (!h.places || route.between.some((p) => h.places.includes(p))) &&
      (h.modes ? h.modes.includes(modeId) : true) &&
      (h.terrain ? h.terrain.some((n) => codes.has(terrainCode(n))) : true)) || null;
  }

  /** The fraction of a day leg a trader makes tonight, 1 unless a hold slows them. */
  function paceTonight(t, modeId, route) {
    state(t);
    const h = t.holds.find((x) => x.kind === 'slow' && (!x.modes || x.modes.includes(modeId)));
    return h ? h.value : 1;
  }

  /** Tolls in force on entering or leaving a place by a road mode. */
  function tollFor(t, route, load) {
    state(t);
    const units = Object.values(load).reduce((n, q) => n + q, 0);
    return t.tolls.filter((x) => route.between.includes(x.place)).reduce((n, x) => n + x.value * units, 0);
  }

  /** End of night: every hold and toll has one round fewer. */
  function ageHolds(t) {
    state(t);
    for (const h of t.holds) h.rounds -= 1;
    for (const x of t.tolls) x.rounds -= 1;
    const was = t.holds.length + t.tolls.length;
    t.holds = t.holds.filter((h) => h.rounds > 0);
    t.tolls = t.tolls.filter((x) => x.rounds > 0);
    return was - (t.holds.length + t.tolls.length);
  }

  /* ------------------------------------------------------------ a road */

  const roadDef = () => D.byId.building.get('road');
  const layRecipe = () => D.byId.recipe.get('lay-roadbed');

  /** A route's roads: one slot per hex of its ground, null or the seat that owns the hex. */
  function roadsOf(t, routeId) {
    state(t);
    const route = routeOf(routeId);
    return (t.roads[routeId] = t.roads[routeId] || route.ground.map(() => null));
  }

  /** What laying one hex of road costs on that ground: stone, build points, hours. */
  function roadCost(code) {
    const def = roadDef(), ter = (D.raw.terrain.terrains || []).find((x) => x.code === code);
    const points = def.buildPoints * (def.terrainCostMultiplier ? ter.roadCostMultiplier : 1);
    return { stone: def.cost, points, hours: Math.ceil(points / layRecipe().buildPointsPerHour) };
  }

  /**
   * Lay one hex of road: the job Lay Roadbed. Book I (Roads, rail and bridges)
   * says a road is built onto a hex and belongs to the player who paid for it,
   * and that the ground multiplies the build points; it does not say where the
   * worker has to stand, or whether the first hex has to be at a town, so any
   * seat at either end of the route may lay any hex (see the gap written down).
   */
  function lay(t, i, a, bad, gap) {
    const s = t.seats[i], town = s.town, r = t.round;
    const route = routeOf(a.route);
    if (!route) return bad(town, r, `No such route: ${a.route}.`);
    if (!route.between.includes(s.place)) return bad(town, r, `${s.name} is not at either end of ${route.id}.`);
    const hex = Number(a.hex) - 1;
    if (!(hex >= 0 && hex < route.ground.length)) return bad(town, r, `Hex ${a.hex} of ${route.ground.length}.`);
    const roads = roadsOf(t, route.id);
    if (roads[hex] !== null) return bad(town, r, `Hex ${a.hex} already carries ${t.seats[roads[hex]].name}'s road.`);
    const rec = layRecipe();
    const tool = E.findTool(town, rec.tool);
    if (!tool) return bad(town, r, `Lay Roadbed needs a ${D.name('tool', rec.tool)}.`);
    const c = roadCost(route.ground[hex]);
    const short = c.stone.filter((x) => (town.stock[x.commodity] || 0) < x.qty);
    if (short.length) return bad(town, r, `A road hex needs ${c.stone.map((x) => `${x.qty} ${D.name('commodity', x.commodity)}`).join(', ')}.`);
    if (!E.spendHours(town, c.hours)) return false;
    for (const x of c.stone) { town.stock[x.commodity] -= x.qty; if (!town.stock[x.commodity]) delete town.stock[x.commodity]; }
    tool.wear = Math.min(tool.max, tool.wear + R.tools.wearPerJob);
    if (tool.wear >= tool.max) { town.tools = town.tools.filter((x) => x.uid !== tool.uid); town.log.push({ round: r, kind: 'bad', text: `The ${D.name('tool', rec.tool)} breaks on the road.` }); }
    roads[hex] = i;
    town.log.push({ round: r, kind: 'good', text: `Laid road on hex ${a.hex} of ${route.id} (${route.ground[hex]}): ${c.points} build points in ${c.hours}h, ${c.stone.map((x) => `${x.qty} ${x.commodity}`).join(', ')}.` });
    gap(i, 'road', 'Book I does not say where the worker stands to lay a road hex, how it is joined to the last, or whether the minimum rounds of a construction site apply to one hex. The table let either end of the route lay any hex, in one job, at once.');
    return true;
  }

  /**
   * The toll for one day leg: every road hex entered that another seat owns pays
   * its owner roadPerHex, up to capPerLeg for the leg, out of the pack's coin as
   * far as it goes. Returns [{ owner, paid }].
   */
  function legToll(t, tr, hexes) {
    const roads = (t.roads || {})[tr.route];
    if (!roads) return [];
    const T = R.infrastructure.toll;
    const owed = {};
    let total = 0;
    for (const h of hexes) {
      const o = roads[h];
      if (o === null || o === undefined || o === tr.seat) continue;
      if (total >= T.capPerLeg) break;
      owed[o] = (owed[o] || 0) + T.roadPerHex; total += T.roadPerHex;
    }
    const out = [];
    for (const [o, n] of Object.entries(owed)) {
      const paid = Math.min(n, tr.pack.coin);
      tr.pack.coin -= paid;
      if (paid) { t.seats[o].town.coin += paid; out.push({ owner: Number(o), paid, owed: n }); }
      else out.push({ owner: Number(o), paid: 0, owed: n });
    }
    return out;
  }

  global.TableEvents = { resolve, offer, choose, lapseChoices, stoppedBy, paceTonight, tollFor, ageHolds, roadsOf, roadCost, lay, legToll, state };
})(typeof window !== 'undefined' ? window : globalThis);
