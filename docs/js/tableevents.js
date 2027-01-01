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
    ctx.scratch = ctx.scratch || {};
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
      else if (fx.type === 'tool' && fx.op === 'break' && fx.target === 'unrest-towns') did = frameBreakers(t, card, fx, ctx);
      else if (fx.type === 'tool' && fx.op === 'break') did = breakTool(t, card, fx, ctx);
      else if (fx.type === 'population' && fx.op === 'remove' && fx.target === 'one-coastal-town') did = pressGang(t, card, fx, ctx);
      else if (fx.type === 'population' && fx.op === 'remove' && fx.target === 'mine-town') did = mineWorker(t, card, fx, ctx);
      else if (fx.type === 'building' && fx.op === 'halt') did = halt(t, card, fx, ctx);
      else if (fx.type === 'effort' && fx.op === 'multiplier' && fx.target === 'unrest-town') did = strike(t, card, fx, ctx);
      else if (fx.type === 'commodity-loss' && fx.op === 'fraction-of-building') did = heist(t, card, fx, ctx);
      else if (fx.type === 'combat' && fx.op === 'attack' && fx.target === 'leader-town') did = raid(t, card, fx, ctx);
      /* the loss a raid inflicts if the defence fails is played inside raid() */
      else if (fx.type === 'commodity-loss' && fx.op === 'fraction' && fx.condition && (card.effects || []).some((x) => x.type === 'combat')) did = true;
      else if (fx.type === 'health' && fx.op === 'damage' && fx.target === 'one-party') did = fever(t, card, fx, ctx);
      else if (fx.type === 'movement' && fx.op === 'multiplier' && fx.target === 'same-party') did = partySlow(t, card, fx, ctx);
      /* the disasters, sickness and monsters */
      else if (fx.type === 'crop' && fx.op === 'yield-multiplier') did = cropYield(t, card, fx, ctx);
      else if (fx.type === 'crop' && (fx.op === 'destroy' || fx.op === 'destroy-one')) did = cropsLost(t, card, fx, ctx);
      else if (fx.type === 'commodity-loss' && fx.commodity && fx.target === 'region-pastures') did = wolves(t, card, fx, ctx);
      else if (fx.type === 'commodity-loss' && fx.commodity && fx.qty) did = lose(t, card, fx, ctx);
      else if (fx.type === 'commodity-loss' && fx.op === 'choice') did = tithe(t, card, fx, ctx);
      else if (fx.type === 'commodity-gain' && fx.commodity) did = gain(t, card, fx, ctx);
      else if (fx.type === 'building' && fx.op === 'damage') did = damageBuildings(t, card, fx, ctx);
      else if (fx.type === 'building' && fx.op === 'destroy') did = burn(t, card, fx, ctx);
      else if (fx.type === 'combat' && fx.op === 'spawn') did = spawn(t, card, fx, ctx);
      else if (fx.type === 'choice') did = choice(t, card, fx, ctx);
      else if (fx.type === 'population' && (fx.op === 'remove-fraction' || (fx.op === 'remove' && /towns$/.test(fx.target || '')))) did = sickness(t, card, fx, ctx);
      else if (fx.type === 'effort' && fx.op === 'die-step' && fx.target === 'region-workers') did = sickness(t, card, fx, ctx);
      else if (fx.type === 'population' && fx.op === 'add' && fx.target === 'region-largest-town') did = boom(t, card, fx, ctx);
      else if (fx.type === 'tool' && (fx.op === 'wear-multiplier' || fx.op === 'brittle-forge')) did = smelt(t, card, fx, ctx);
      else if (fx.type === 'effort' && fx.op === 'flat' && fx.target === 'workers-at-arcane-buildings') did = leyQuiet(t, card, fx, ctx);
      else if (fx.type === 'discovery' && fx.op === 'band') did = bandMove(t, card, fx, ctx);
      if (did) done.push(fx);
    }
    if (done.length && (card.mitigations || []).length && !ctx.scratch.mitigated) {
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
    const spared = lightOf() && lightOf().spares.includes(card.id);
    /* a hero's ship at sea is afloat too (docs/js/voyage.js) */
    if (global.Voyages) global.Voyages.cargo(t, card, fx);
    const targets = card.scope === 'global' || fx.target === 'all-players' ? t.seats.map((_, k) => k) : ctx.hit;
    for (const k of targets) {
      const town = t.seats[k].town, tr = town.trader;
      if (t.seats[k].quiet || !tr || tr.at !== null) continue;
      if (fx.modes && !fx.modes.includes(tr.mode)) continue;
      const tokens = Object.entries(tr.pack.stock).flatMap(([id, n]) => Array(n).fill(id)).sort((a, b) => valueOf(b) - valueOf(a));
      if (!tokens.length) continue;
      if (spared && inLight(t, k, tr, true)) { town.log.push({ round: t.round, kind: 'good', text: `${card.name}: the ${tr.mode} rides it out by the light of your lighthouse, and loses nothing.` }); continue; }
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

  /* A watchtower cancels one theft or raid a game against its town (Law, Monsters
     and battle: defences). Spent the first time it is used. */
  function watchtower(t, k, card) {
    const town = t.seats[k].town;
    if (!E.ownedBuilding(town, 'watchtower') || town.watchtowerSpent) return false;
    town.watchtowerSpent = true;
    town.log.push({ round: t.round, kind: 'good', text: `${card.name}: the watchtower saw them coming. Cancelled; the tower's one use this game is spent.` });
    return true;
  }

  /** One of the town's mines stops for the card's rounds (Mine Collapse). No mine, nothing. */
  function halt(t, card, fx, ctx) {
    for (const k of ctx.hit) {
      const town = t.seats[k].town, b = fx.target === 'one-mine' ? 'mine' : fx.building;
      if (!E.ownedBuilding(town, b)) { town.log.push({ round: t.round, kind: '', text: `${card.name}: no ${D.name('building', b)} to stop.` }); continue; }
      (town.halted = town.halted || []).push({ building: b, rounds: fx.rounds || 1, from: card.id });
      town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: one ${D.name('building', b)} stops for ${fx.rounds || 1} round${(fx.rounds || 1) === 1 ? '' : 's'}.` });
    }
    return true;
  }

  /** A worker lost in the mine - only where there is a mine to lose one in. */
  function mineWorker(t, card, fx, ctx) {
    for (const k of ctx.hit) {
      const town = t.seats[k].town;
      if (!E.ownedBuilding(town, 'mine')) continue;
      const n = Math.min(fx.value, Math.max(0, town.workers - 1));
      town.workers -= n;
      town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: ${n} worker${n === 1 ? '' : 's'} lost in the mine.` });
    }
    return true;
  }

  /** Half the town's effort this round, if it has any unrest (Strike). The labour roll comes after the cards. */
  function strike(t, card, fx, ctx) {
    for (const k of ctx.hit) {
      const town = t.seats[k].town;
      if (town.unrest < 1) { town.log.push({ round: t.round, kind: '', text: `${card.name}: no unrest in the town, so nobody walks out.` }); continue; }
      town.modifiers.push({ mult: fx.value, roundsLeft: fx.rounds || 1, from: card.id });
      town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: the town works at ${Math.round(fx.value * 100)}% this round.` });
    }
    return true;
  }

  /**
   * Half of what one warehouse holds. A town's stock is one pile, so what is "in"
   * the warehouse is what would not fit without it: the pile above the rest of
   * the town's room, up to the warehouse's own. The owner chooses what goes, so
   * the table gives up the least valuable kilograms first.
   */
  function heist(t, card, fx, ctx) {
    for (const k of ctx.hit) {
      const town = t.seats[k].town, def = D.byId.building.get(fx.building);
      if (!E.ownedBuilding(town, fx.building)) { town.log.push({ round: t.round, kind: '', text: `${card.name}: no ${def.name}, nothing to empty.` }); continue; }
      if (watchtower(t, k, card)) continue;
      const inside = Math.max(0, Math.min(def.storage, E.usedKg(town) - (E.capacity(town) - def.storage)));
      let kg = inside * fx.value;
      const order = Object.keys(town.stock).sort((a, b) => D.valueDensity(D.byId.commodity.get(a)) - D.valueDensity(D.byId.commodity.get(b)));
      const gone = {};
      for (const id of order) {
        if (kg <= 0) break;
        const c = D.byId.commodity.get(id);
        const n = Math.min(town.stock[id], Math.ceil(kg / c.massKg));
        town.stock[id] -= n; if (!town.stock[id]) delete town.stock[id];
        gone[id] = n; kg -= n * c.massKg;
      }
      town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: ${Object.entries(gone).map(([id, n]) => `${n} ${D.name('commodity', id)}`).join(', ') || 'nothing (the warehouse was empty)'} taken.` });
    }
    ctx.gap(ctx.drawerIndex, 'owner-choice', `${card.name} lets the owner choose what goes; the table took the least valuable kilograms first, and counted the warehouse as holding whatever would not fit without it.`);
    return true;
  }

  /**
   * Raiders at the leader's town (Law, Monsters and battle). One exchange: the
   * defenders - the soldiers the town has - total their strength, gear and two
   * blue dice (a palisade a third, best two kept); the raiders their strength and
   * two red. Lower loses. If the town loses, it loses the card's fraction of
   * everything in it, rounded down a stack at a time.
   */
  function raid(t, card, fx, ctx) {
    const k = ctx.leader ? ctx.leader() : ctx.drawerIndex;
    const town = t.seats[k].town;
    /* At a table set with raiders who give warning (docs/js/raids.js, P-130) the card is the warning. */
    if (t.raids && global.Raids) return global.Raids.early(t, k, card);
    const loss = (card.effects || []).find((x) => x.type === 'commodity-loss' && x.op === 'fraction');
    if (watchtower(t, k, card)) return true;
    const people = D.byId.people.get(town.peopleId);
    const soldiers = (town.soldiers || []).reduce((n, x) => n + x.n, 0);
    const res = E.battle(town, { strength: soldiers * ((people.strength && people.strength.base) || 0), extraDie: E.ownedBuilding(town, 'palisade') }, { strength: fx.strength });
    if (res.wounded !== 'you') {
      town.log.push({ round: t.round, kind: 'good', text: `${card.name}: ${soldiers} soldier${soldiers === 1 ? '' : 's'} hold the gate, ${res.yours} to ${res.theirs}.` });
    } else {
      const gone = {};
      for (const [id, n] of Object.entries(town.stock)) { const q = Math.floor(n * loss.value); if (q) { town.stock[id] -= q; if (!town.stock[id]) delete town.stock[id]; gone[id] = q; } }
      const coin = Math.floor(town.coin * loss.value); town.coin -= coin;
      town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: the defence fails, ${res.yours} to ${res.theirs}. Lost ${Object.entries(gone).map(([id, n]) => `${n} ${D.name('commodity', id)}`).concat(coin ? [`${coin}${R.currency.symbol}`] : []).join(', ') || 'nothing'}.` });
    }
    ctx.gap(ctx.drawerIndex, 'defence', `${card.name}: Book I says each side "totals its figures"; the table counted the town's soldiers at their people's strength, and a town with none defended on its two dice alone. The leader was the highest score, ties to the drawer.`);
    return true;
  }

  /** Camp fever: the drawer's trader on the road is the travelling party. */
  function fever(t, card, fx, ctx) {
    const town = t.seats[ctx.drawerIndex].town;
    if (!town.trader || town.trader.at !== null) { ctx.note(`${card.name}: ${t.seats[ctx.drawerIndex].name} has nobody on the road.`); return true; }
    town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: the trader wakes shivering.` });
    ctx.gap(ctx.drawerIndex, 'health', `${card.name} does ${fx.value} damage; a trader is a worker and carries no health track, so the damage is not counted.`);
    return true;
  }

  function partySlow(t, card, fx, ctx) {
    const k = ctx.drawerIndex, town = t.seats[k].town;
    if (!town.trader || town.trader.at !== null) return true;
    t.holds.push({ kind: 'slow', value: fx.value, modes: null, terrain: null, rounds: fx.rounds || 1, places: null, seat: k, from: card.id });
    town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: the trader goes ${fx.value} as far for ${fx.rounds || 1} round.` });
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

  /** Workers taken (the card's own unrest line adds the unrest). A town always keeps one worker. */
  function pressGang(t, card, fx, ctx) {
    for (const k of ctx.hit) {
      const town = t.seats[k].town;
      /* The card's own mitigations: a palisade or a soldier, nobody; an inn, one fewer. */
      const guarded = E.ownedBuilding(town, 'palisade') || (town.soldiers || []).some((x) => x.n > 0);
      const want = guarded ? 0 : E.ownedBuilding(town, 'inn') ? fx.value - 1 : fx.value;
      const n = Math.min(want, Math.max(0, town.workers - 1));
      town.workers -= n;
      town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: ${n} worker${n === 1 ? '' : 's'} taken${guarded ? ' - the town was guarded' : ''}.` });
    }
    ctx.gap(ctx.drawerIndex, 'coastal', `${card.name} names a coastal town; every town here has shallow water, so the drawer's took it. Its palisade, soldier and inn mitigations are played; the d6 for the pressed workers walking home is not.`);
    return true;
  }

  /* ------------------------------------------------------------ offers */

  const coinIn = (text) => { const m = /(\d+) coin/.exec(text || ''); return m ? Number(m[1]) : 0; };

  /**
   * The branches of an offer. Most cards print them; an "accept or pass" card
   * prints its terms as one sentence, and is given the two branches it means,
   * Take it and Pass, with the terms on the first.
   */
  function branchesOf(card) {
    const ch = (card.effects || []).find((fx) => fx.type === 'choice');
    if (!ch) return null;
    if (ch.branches) return ch.branches;
    return [{ label: 'Take it', effects: [{ op: 'terms', text: ch.text }] }, { label: 'Pass', effects: [] }];
  }

  /**
   * An offer card is laid in front of the drawer as a pending choice. It is
   * answered with `choose <id> <n> [what]` (n counts the branches from 1) before
   * the round ends; one left unanswered lapses and nothing happens.
   */
  function offer(t, card, i, ctx) {
    state(t);
    const br = branchesOf(card);
    if (!br) { ctx.gap(i, 'offer', `${card.name} is an offer with no choice on it; the table lists it and does not play it.`); return false; }
    /* R-107: a card only a town with a ship or an airship may take is discarded when no
       town has one (the card's own `requires`), and one that says so is set aside for
       its rounds before it goes back into the discards. */
    const need = needsOf(card);
    if (need && !t.seats.some((s) => !s.quiet && canTake(s.town, need))) {
      if (need.asideRounds) E.setAside(t, card.id, t.round + need.asideRounds);
      ctx.note(`${card.name}: nobody has ${an(need.requires)}, so nobody can take it; it is discarded${need.asideRounds ? ` and comes back into the deck in round ${t.round + need.asideRounds}` : ''}.`);
      for (const s of t.seats) if (!s.quiet) s.town.log.push({ round: t.round, kind: '', text: `${card.name} was turned, and nobody has ${an(need.requires)} to take it: discarded.` });
      return true;
    }
    const id = t.nextChoice++;
    t.choices.push({ id, seat: i, card: card.id, round: t.round, reach: ctx.reach || [t.seats[i].place], asked: [i] });
    ctx.note(`${t.seats[i].name} may choose on ${card.name} (#${id}): ${br.map((b, k) => `${k + 1} ${b.label}`).join(' or ')}.`);
    return true;
  }

  const potions = () => (D.raw.items.items || []).filter((x) => x.class === 'potion');
  /** What an offer asks a town to own before it may be taken: the choice's `requires` (a vehicle mode). */
  const needsOf = (card) => { const ch = (card.effects || []).find((fx) => fx.type === 'choice'); return ch && ch.requires ? ch : null; };
  const canTake = (town, need) => (town.vehicles || []).includes(need.requires);
  const an = (mode) => (/^[aeiou]/.test(mode) ? `an ${mode}` : `a ${mode}`);
  /* What a town eats (engine feed): a stack of these is its larder, not its wealth. */
  const eaten = (id) => { const c = D.byId.commodity.get(id); return !!c && (c.category === 'food' || c.category === 'drink'); };

  /**
   * Answer a pending choice. `what` is the branch's own detail where it has one:
   * the potions a wizard's trade takes (ids, comma-separated) or the mead and
   * ale a mead run sells (a number of each, default all). Returns true if the
   * choice was settled.
   */
  function choose(t, i, id, pick, bad, what, lapsing) {
    state(t);
    const town = t.seats[i].town, r = t.round;
    const k = t.choices.findIndex((c) => c.id === id && c.seat === i);
    if (k < 0) return bad(town, r, `No choice #${id} is waiting for ${t.seats[i].name}.`);
    const pending = t.choices[k];
    if (pending.forced) return decide(t, i, pending, pick, bad, lapsing);
    const card = D.raw.events.cards.find((c) => c.id === pending.card);
    const br = branchesOf(card);
    const b = br[Number(pick) - 1];
    if (!b) return bad(town, r, `${card.name} has ${br.length} choices; pick 1 to ${br.length}.`);
    const terms = b.effects.find((fx) => fx.op === 'terms');
    const cost = coinIn(terms ? terms.text.split(':')[0] : b.label);
    if (cost && town.coin < cost) return bad(town, r, `${terms ? card.name : b.label} needs ${cost}${R.currency.symbol}.`);
    /* What a branch needs before anything is paid. */
    if (card.id === 'wandering-wizard' && Number(pick) === 1 && !(town.stock['mana-crystal'] > 0)) return bad(town, r, 'The wizard wants a mana crystal, and the town holds none.');
    const need = needsOf(card);
    if (terms && need && !canTake(town, need)) return bad(town, r, `${card.name} is for a town with ${an(need.requires)}, and this one has none.`);
    const hours = b.effects.filter((fx) => fx.type === 'effort' && fx.op === 'spend').reduce((n, fx) => n + fx.value, 0);
    if (hours && E.remainingEffort(town) < hours) return bad(town, r, `${b.label} needs ${hours}h, and the town has ${E.remainingEffort(town)}h left.`);

    const out = [];
    for (const fx of b.effects) {
      if (fx.op === 'sell-at-premium') {
        /* R-107: the player says which goods and how many (`what`: "id:n,id:n"), up to
           the card's number; told nothing, the dearest units that are not food go. */
        const units = [];
        if (what) {
          for (const part of String(what).split(',')) {
            const [c, n] = part.split(':');
            for (let q = 0; q < Math.min(Number(n) || 0, town.stock[c] || 0); q++) units.push(c);
          }
        } else {
          for (const [c, n] of Object.entries(town.stock)) if (!eaten(c)) for (let q = 0; q < n; q++) units.push(c);
          units.sort((a, c) => valueOf(c) - valueOf(a));
        }
        const sold = units.slice(0, fx.qty);
        let gain = 0;
        for (const c of sold) { town.stock[c] -= 1; if (!town.stock[c]) delete town.stock[c]; gain += Math.round(valueOf(c) * fx.value); }
        town.coin += gain;
        out.push(`sold ${sold.length} unit${sold.length === 1 ? '' : 's'} for ${gain}${R.currency.symbol}, dearest first`);
      } else if (fx.type === 'unrest' && fx.op === 'add' && card.id === 'migrants' && E.bedsOf(town) - town.workers - (town.arriving || 0) < 2) out.push('no empty bed for them, so they pass on at no cost');
      else if (fx.type === 'unrest' && fx.op === 'add') { E.raiseUnrest(town, fx.value); out.push(`+${fx.value} unrest`); }
      else if (fx.op === 'add-soldier') {
        town.soldiers = (town.soldiers || []).concat([{ n: fx.value, rounds: fx.rounds, from: card.id }]);
        out.push(`${fx.value} soldiers for ${fx.rounds} rounds`);
      } else if (fx.op === 'add' && fx.type === 'population') {
        const beds = E.bedsOf(town);
        const food = town.stock.grain || 0;
        if (beds - town.workers - (town.arriving || 0) >= fx.value && food >= 4) { town.arriving = (town.arriving || 0) + fx.value; out.push(`${fx.value} workers will move in at the end of the round`); }
        else out.push('no room or under 4 food, so they move on; nothing happens');
      } else if (fx.op === 'train-specialist') {
        const prof = (D.professions || [])[0];
        if (town.workers < 2 || !prof) out.push('no worker to spare; nothing happens');
        else { town.specialists.push(prof.id); out.push(`a worker becomes a ${prof.name}`); }
      } else if (fx.op === 'grant-potion') {
        const list = potions();
        const want = (what || '').split(',').filter(Boolean);
        const got = (want.length ? want : list.slice(0, fx.value).map((x) => x.id)).slice(0, fx.value).filter((id) => list.some((x) => x.id === id));
        town.stock['mana-crystal'] -= 1; if (!town.stock['mana-crystal']) delete town.stock['mana-crystal'];
        town.items = (town.items || []).concat(got);
        out.push(`gave a mana crystal for ${got.map((id) => D.name('item', id)).join(' and ')}`);
      } else if (fx.type === 'commodity-gain' && fx.commodity) { give(town, fx.commodity, fx.qty); out.push(`+${fx.qty} ${D.name('commodity', fx.commodity)}`); }
      else if (fx.type === 'effort' && fx.op === 'spend') { town.effortSpent += fx.value; out.push(`${fx.value}h spent`); }
      else if (fx.op === 'terms') {
        out.push(takeTerms(t, i, card, pending, what));
      } else out.push(`"${fx.text}" is not played by the table`);
    }
    town.coin -= cost;
    t.choices.splice(k, 1);
    town.log.push({ round: r, kind: lapsing ? '' : 'good', text: `${card.name}: ${b.label}${lapsing ? ' (not answered by nightfall, so taken as a pass)' : ''}${cost ? ` (paid ${cost}${R.currency.symbol})` : ''}${out.length ? ' - ' + out.join('; ') : ''}.` });
    /* Law 10.2.6: an offer passed goes round the table in turn order until somebody
       takes it or everyone has passed. The last choice on a card is its pass. */
    if (!lapsing && Number(pick) === br.length) {
      const n = t.seats.length;
      for (let step = 1; step < n; step++) {
        const j = (i + step) % n;
        if (pending.asked.includes(j) || t.seats[j].quiet || (pending.among && !pending.among.includes(j))) continue;
        const nid = t.nextChoice++;
        t.choices.push({ ...pending, id: nid, seat: j, asked: pending.asked.concat([j]) });
        t.seats[j].town.log.push({ round: r, kind: '', text: `${t.seats[i].name} passed ${card.name}; it comes to you (#${nid}): ${br.map((x, q) => `${q + 1} ${x.label}`).join(' or ')}.` });
        break;
      }
    }
    return true;
  }

  /** The terms of an "accept or pass" card, taken. */
  function takeTerms(t, i, card, pending, what) {
    const town = t.seats[i].town;
    if (card.id === 'mead-run') {
      const market = t.markets[t.seats[i].place];
      let gain = 0;
      const sold = [];
      for (const id of ['mead', 'ale']) {
        const n = Math.min(town.stock[id] || 0, what ? Number(what) : Infinity);
        if (!n) continue;
        const each = 2 * Math.max(1, Math.round(valueOf(id) * R.market.priceBands[market.bands[id] ?? R.market.startingBandIndex]));
        town.stock[id] -= n; if (!town.stock[id]) delete town.stock[id];
        market.stock[id] = (market.stock[id] || 0) + n;
        gain += n * each; sold.push(`${n} ${D.name('commodity', id)} at ${each}${R.currency.symbol}`);
      }
      town.coin += gain;
      const after = (card.effects || []).find((fx) => fx.type === 'price' && fx.op === 'band');
      if (after) E.shiftBand({ market }, after.family, after.value, after.rounds);
      return `${sold.join(', ') || 'nothing to sell'}${gain ? `, ${gain}${R.currency.symbol}` : ''}; then drink falls a band at ${t.seats[i].place}`;
    }
    if (card.id === 'green-man') {
      const uid = town.buildings.reduce((n, b) => Math.max(n, b.uid || 0), 0) + 1;
      town.buildings.push({ uid, id: 'inn' });
      t.gaps.push({ round: t.round, seat: i, kind: 'route-tile', text: 'Green Man places the inn on a road or route tile; the table has no tiles on a route, so the inn stands in the town.' });
      return 'an inn, free of build cost and time';
    }
    return `"${card.name}" is taken, and its terms are not yet played by the table`;
  }

  /**
   * End of round: a choice not answered by nightfall is taken as a pass - its
   * last choice, with whatever that costs (Migrants turned away still costs the
   * unrest) - and the offer goes no further round the table tonight.
   */
  function lapseChoices(t) {
    state(t);
    const gone = t.choices.slice();
    for (const c of gone) {
      if (!t.choices.includes(c)) continue;
      if (c.forced) { decide(t, c.seat, c, null, () => false, true); continue; }
      const card = D.raw.events.cards.find((x) => x.id === c.card);
      choose(t, c.seat, c.id, branchesOf(card).length, () => false, undefined, true);
    }
    t.choices = [];
    return gone;
  }

  /* ------------------------------------------------------------ disasters, sickness and monsters */

  /*
   * The last twenty region and global cards. Every figure is the card's own
   * (value, qty, rounds, chance, strength) or the rules'; a card's mitigation is
   * played where the twin has the thing it names (a well, an infirmary and a fed
   * healer, a potion, soldiers, coal), and written down as a gap where it does not.
   */
  const say = (t, k, kind, text) => t.seats[k].town.log.push({ round: t.round, kind, text });
  const d = (t, faces) => 1 + Math.floor(t.rng() * faces);
  const chanceOf = (s) => { const m = /d(\d+)\s*(\d+)(\+)?/.exec(s || ''); return m ? { die: +m[1], at: +m[2], up: !!m[3] } : null; };
  /* Deep Draught (docs/js/arcana.js) stands in for fresh water while it holds. */
  const freshWater = (town) => town.terrain.includes('marsh') || town.waters.some((w) => w === 'river' || w === 'lake') || !!(global.Arcana && global.Arcana.watered(town));
  const soldiersOf = (town) => (town.soldiers || []).reduce((n, x) => n + x.n, 0);
  const strengthOf = (town) => soldiersOf(town) * (((D.byId.people.get(town.peopleId) || {}).strength || {}).base || 0);
  const mentions = (card, word) => (card.mitigations || []).some((m) => m.toLowerCase().includes(word));
  const take = (town, id, n) => { const q = Math.min(n, town.stock[id] || 0); if (q) { town.stock[id] -= q; if (!town.stock[id]) delete town.stock[id]; } return q; };
  const give = (town, id, n) => { town.stock[id] = (town.stock[id] || 0) + n; };

  /** TIMBER or MASONRY: whichever list in events.json `fabric` makes up more of the cost by weight. */
  function fabricOf(id) {
    const def = D.byId.building.get(id), f = D.raw.events.fabric || {};
    let best = null, most = 0;
    for (const [name, list] of Object.entries(f)) {
      if (name.startsWith('$')) continue;
      const kg = (def.cost || []).filter((c) => list.includes(c.commodity)).reduce((n, c) => n + c.qty * (D.byId.commodity.get(c.commodity) || { massKg: 0 }).massKg, 0);
      if (kg > most) { most = kg; best = name; }
    }
    return best;
  }
  /* A mine is a building that works a deposit (the Mine, the Oil Derrick). */
  const mineIds = () => new Set(D.recipes.filter((r) => r.site && r.site.building && r.site.deposit).map((r) => r.site.building));

  /**
   * A potion the card's own mitigation names, spent to cancel the card for one
   * town (a Healing Draught against Plague or the Grey Pox, a Physic Tonic against
   * Marsh Ague). Decided once per town per card, on its first effect.
   */
  function spared(t, card, ctx, k) {
    ctx.scratch.spared = ctx.scratch.spared || {};
    if (k in ctx.scratch.spared) return ctx.scratch.spared[k];
    const town = t.seats[k].town;
    const cure = potions().find((p) => (card.mitigations || []).some((m) => m.includes(p.name)) && (town.items || []).includes(p.id));
    if (cure) {
      town.items.splice(town.items.indexOf(cure.id), 1);
      say(t, k, 'good', `${card.name}: the town spends its ${cure.name}, and the card passes it by.`);
    }
    return (ctx.scratch.spared[k] = !!cure);
  }
  /* An infirmary with a fed healer in it (the sickness cards' mitigation). */
  const nursed = (town) => E.ownedBuilding(town, 'infirmary') && town.specialists.includes('healer') && town.fedLast !== false;

  /** Drought: every crop growing in the region yields this fraction. A town with fresh water is unaffected. */
  function cropYield(t, card, fx, ctx) {
    ctx.scratch.mitigated = true;
    for (const k of ctx.hit) {
      const town = t.seats[k].town;
      if (freshWater(town)) { say(t, k, 'good', `${card.name}: fresh water beside the town; the crops do not notice.`); continue; }
      const crops = town.pending.filter((p) => p.kind === 'crop');
      for (const c of crops) c.yieldMult = (c.yieldMult ?? 1) * fx.value;
      say(t, k, crops.length ? 'bad' : '', `${card.name}: ${crops.length ? `${crops.length} crop${crops.length === 1 ? '' : 's'} will yield ${Math.round(fx.value * 100)}%` : 'nothing growing'}.`);
    }
    return true;
  }

  /** Flood: every crop growing in the region is lost. Boar: one crop in the region, rolled. */
  function cropsLost(t, card, fx, ctx) {
    if (fx.op === 'destroy-one') {
      const all = ctx.hit.flatMap((k) => t.seats[k].town.pending.map((p, n) => ({ k, p, n })).filter((x) => x.p.kind === 'crop'));
      if (!all.length) { ctx.note(`${card.name}: nothing growing in the region.`); return true; }
      const pick = all[Math.floor(t.rng() * all.length)], town = t.seats[pick.k].town;
      town.pending.splice(town.pending.indexOf(pick.p), 1);
      say(t, pick.k, 'bad', `${card.name}: ${pick.p.label} is trampled.`);
      return true;
    }
    for (const k of ctx.hit) {
      const town = t.seats[k].town, n = town.pending.filter((p) => p.kind === 'crop').length;
      town.pending = town.pending.filter((p) => p.kind !== 'crop');
      say(t, k, n ? 'bad' : '', `${card.name}: ${n ? `${n} crop${n === 1 ? '' : 's'} lost` : 'no crop in the ground to lose'}.`);
    }
    return true;
  }

  /** A fixed loss of one commodity from every town the card reaches (Drought's water, Wildfire's logs, Ley Drought's crystal). */
  function lose(t, card, fx, ctx) {
    ctx.scratch.mitigated = true;
    const ks = fx.target === 'all-towns' ? t.seats.map((_, k) => k).filter((k) => !t.seats[k].quiet) : ctx.hit;
    for (const k of ks) {
      const town = t.seats[k].town;
      if (card.id === 'drought' && freshWater(town)) continue;
      if (fx.commodity === 'water' && mentions(card, 'well') && E.ownedBuilding(town, 'well')) { say(t, k, 'good', `${card.name}: the well holds; no water lost.`); continue; }
      const q = take(town, fx.commodity, fx.qty);
      say(t, k, q ? 'bad' : '', `${card.name}: ${q ? `lost ${q} ${D.name('commodity', fx.commodity)}` : `no ${D.name('commodity', fx.commodity)} to lose`}.`);
    }
    return true;
  }

  /** Silt after a flood; a crystal for every town with an alchemist (Ley Surge). */
  function gain(t, card, fx, ctx) {
    for (const k of ctx.hit) {
      const town = t.seats[k].town;
      if (fx.target === 'towns-with-alchemist' && !(E.ownedBuilding(town, 'alchemist') || town.specialists.includes('alchemist'))) continue;
      give(town, fx.commodity, fx.qty);
      say(t, k, 'good', `${card.name}: gained ${fx.qty} ${D.name('commodity', fx.commodity)}.`);
    }
    return true;
  }

  /**
   * Damage takes points off a building's build track, and it stops until the
   * track is full again: the building goes back to being a site with that much
   * still to do, worked like any other. Earthquake halves the track of every mine
   * and masonry building in the region; Gale takes 1 off a timber building on a 6.
   */
  function damageBuildings(t, card, fx, ctx) {
    const mines = mineIds(), want = fx.target.includes('timber') ? 'timber' : 'masonry';
    const ch = chanceOf(fx.chance);
    for (const k of ctx.hit) {
      const town = t.seats[k].town, hurt = [];
      for (const b of town.buildings.slice()) {
        const def = D.byId.building.get(b.id);
        if (!def || !def.buildPoints) continue;
        const kind = want === 'masonry' ? (mines.has(b.id) || fabricOf(b.id) === 'masonry') : fabricOf(b.id) === 'timber';
        if (!kind) continue;
        if (ch) { const r = d(t, ch.die); if (ch.up ? r < ch.at : r !== ch.at) continue; }
        const lost = fx.value < 1 ? Math.ceil(def.buildPoints * fx.value) : fx.value;
        town.buildings = town.buildings.filter((x) => x.uid !== b.uid);
        town.sites.push({ uid: b.uid, id: b.id, points: Math.max(0, def.buildPoints - lost), need: def.buildPoints, rounds: 0, minRounds: 0, repair: true });
        hurt.push(`${def.name} (${lost} point${lost === 1 ? '' : 's'})`);
      }
      say(t, k, hurt.length ? 'bad' : '', `${card.name}: ${hurt.length ? `damaged and stopped until repaired - ${hurt.join(', ')}` : 'nothing damaged'}.`);
    }
    return true;
  }

  /**
   * Wildfire: a d6 for every timber building in the region; on the card's number it
   * burns down. A well or water beside the town raises it by one. What the card
   * `spares` never burns (the town hall, R-101). A building that burns leaves a RUIN
   * (R-102): a site with all its build points still to do, repaired like a damaged
   * building, for no materials and no points; a crop in the ground burns with the
   * last building that grows it (R-101).
   */
  function burn(t, card, fx, ctx) {
    ctx.scratch.mitigated = true;
    const ch = chanceOf(fx.chance);
    for (const k of ctx.hit) {
      const town = t.seats[k].town, lost = [];
      const at = ch.at + (mentions(card, 'well') && (E.ownedBuilding(town, 'well') || town.waters.length) ? 1 : 0);
      for (const b of town.buildings.slice()) {
        if ((fx.spares || []).includes(b.id)) continue;
        if (fabricOf(b.id) !== 'timber' || d(t, ch.die) < at) continue;
        town.buildings = town.buildings.filter((x) => x.uid !== b.uid);
        const def = D.byId.building.get(b.id);
        if (def.housing) town.beds = E.bedsOf(town) - def.housing;
        if (fx.leaves === 'ruin') town.sites.push({ uid: b.uid, id: b.id, points: 0, need: def.buildPoints || 1, rounds: 0, minRounds: 0, repair: true, ruin: true });
        lost.push(def.name);
        if (fx.crops === 'burn' && !E.ownedBuilding(town, b.id)) {
          const grown = new Set(D.recipes.filter((r) => r.cropStage && r.site && r.site.building === b.id).map((r) => r.cropStage));
          const n = town.pending.filter((p) => p.kind === 'crop' && grown.has(p.crop)).length;
          if (n) { town.pending = town.pending.filter((p) => !(p.kind === 'crop' && grown.has(p.crop))); lost.push(`${n} crop${n === 1 ? '' : 's'} in its field${n === 1 ? '' : 's'}`); }
        }
      }
      /* A town can never hold more workers than its beds (Law 7.1.1): the homeless leave, one always stays. */
      const over = Math.min(town.workers - 1, town.workers - E.bedsOf(town));
      if (over > 0) { town.workers -= over; lost.push(`${over} worker${over === 1 ? '' : 's'} with nowhere to sleep`); }
      say(t, k, lost.length ? 'bad' : 'good', `${card.name}: ${lost.length ? `burnt - ${lost.join(', ')}${fx.leaves === 'ruin' ? '; what burnt stands as a ruin, to repair for no points' : ''}` : `nothing caught (${at}+ to burn)`}.`);
    }
    return true;
  }

  /** Sickness: a quarter of the workers, or one from each town that qualifies. A town always keeps one worker. */
  function sickness(t, card, fx, ctx) {
    ctx.scratch.mitigated = true;
    const ks = fx.target === 'all-towns' ? t.seats.map((_, k) => k).filter((k) => !t.seats[k].quiet) : ctx.hit;
    for (const k of ks) {
      const town = t.seats[k].town;
      if (spared(t, card, ctx, k)) continue;
      if (fx.type === 'effort') { town.modifiers.push({ dieStep: fx.value, roundsLeft: fx.rounds || 1, from: card.id }); say(t, k, 'bad', `${card.name}: workers roll one die step lower for ${fx.rounds || 1} rounds.`); continue; }
      const min = /(\d+) or more workers/.exec(fx.condition || '');
      if (min && town.workers < Number(min[1])) continue;
      if (/marsh/.test(fx.condition || '') && !town.terrain.includes('marsh')) continue;
      if (mentions(card, 'infirmary') && nursed(town)) { say(t, k, 'good', `${card.name}: the infirmary and its healer lose nobody.`); continue; }
      const want = fx.op === 'remove-fraction' ? Math.floor(town.workers * fx.value) : fx.value;
      const n = Math.min(want, Math.max(0, town.workers - 1));
      town.workers -= n;
      say(t, k, n ? 'bad' : '', `${card.name}: ${n ? `${n} worker${n === 1 ? '' : 's'} lost` : 'nobody lost'}.`);
    }
    if (fx.op === 'remove-fraction') ctx.gap(ctx.drawerIndex, 'fraction', `${card.name} takes "a quarter" of a town's workers and does not say which way the odd worker goes; the table rounded down.`);
    return true;
  }

  /** Boom Town: the largest town in the region (most workers, ties in turn order) takes the hopefuls it has beds for. */
  function boom(t, card, fx, ctx) {
    const k = ctx.hit.slice().sort((a, b) => t.seats[b].town.workers - t.seats[a].town.workers)[0];
    if (k === undefined) return true;
    const town = t.seats[k].town;
    const room = E.bedsOf(town) - town.workers - (town.arriving || 0);
    const n = Math.max(0, Math.min(fx.value, room));
    town.arriving = (town.arriving || 0) + n;
    say(t, k, n ? 'good' : '', `${card.name}: ${n ? `${n} worker${n === 1 ? '' : 's'} will move in at the end of the round` : 'no empty bed, so the hopefuls move on'}.`);
    if (n < fx.value) ctx.gap(ctx.drawerIndex, 'beds', `${card.name} says the town gains ${fx.value} workers; Law 7.1.1 says no town holds more than its beds, and the table kept to the beds.`);
    return true;
  }

  /** Impure Smelt: every tool wears double this round, and a tool forged this round is brittle unless the forge burns coal (docs/js/engine.js). */
  function smelt(t, card, fx, ctx) {
    ctx.scratch.mitigated = true;
    for (const k of ctx.hit) {
      const town = t.seats[k].town;
      if (fx.op === 'wear-multiplier') town.wearMult = { value: fx.value, round: t.round };
      else town.brittle = { round: t.round };
    }
    if (fx.op === 'brittle-forge') ctx.gap(ctx.drawerIndex, 'mitigation', `${card.name}: a smith re-tempering a brittle tool for 2 hours is not played; a forge that burns coal makes a sound tool.`);
    return true;
  }

  /** Ley Drought: no mana crystal is cut for the card's rounds. The twin casts no spells, so the extra spell cost has nothing to fall on. */
  function leyQuiet(t, card, fx, ctx) {
    ctx.scratch.mitigated = true;
    for (const k of ctx.hit) {
      const town = t.seats[k].town;
      (town.barren = town.barren || []).push({ commodity: 'mana-crystal', rounds: fx.rounds || 1, from: card.name });
    }
    ctx.note(`${card.name}: mana veins yield nothing for ${fx.rounds || 1} rounds.`);
    ctx.gap(ctx.drawerIndex, 'spells', `${card.name}: spells cost 1 more mana for ${fx.rounds || 1} rounds; the twin casts no spells, so only the veins are played.`);
    return true;
  }

  /** Blood Moon and the Quiet Season: every discovery table's monster band moves while the card stands. */
  function bandMove(t, card, fx, ctx) {
    t.holds.push({ kind: 'band', value: fx.value, rounds: fx.rounds || 1, from: card.id, places: null, modes: null, terrain: null });
    ctx.note(`${card.name}: monster bands ${fx.value > 0 ? 'widen' : 'shrink'} by ${Math.abs(fx.value)} for ${fx.rounds || 1} rounds.`);
    return true;
  }

  /* ---- monsters a card puts on the board: a lair, until it is killed */

  /** Every route hex next to a place, and every hex of a ground code. */
  /* only the roads the table holds: both ends have a market on it (Table.newTable, inPlay) */
  const held = (t) => D.raw.places.routes.filter((r) => r.between.every((x) => t.markets[x]));
  const hexNear = (place) => { for (const r of D.raw.places.routes) { const k = r.between.indexOf(place); if (k >= 0) return { route: r.id, hex: k === 0 ? 0 : r.ground.length - 1 }; } return null; };
  const hexesOf = (t, code) => held(t).flatMap((r) => r.ground.map((g, h) => (g === code ? { route: r.id, hex: h } : null)).filter(Boolean));

  /**
   * Wolf Pack: every pasture in the region loses its sheep unless soldiers there
   * fight the pack off (the card's mitigation); a pack not killed becomes a lair
   * on the road next to the place. Dragon Sighting: a lair on a mountain hex of a
   * road, rolled, or beyond the roads if no road crosses a mountain.
   */
  function wolves(t, card, fx, ctx) {
    ctx.scratch.mitigated = true;
    for (const k of ctx.hit) {
      const town = t.seats[k].town, pastures = town.buildings.filter((b) => b.id === 'pasture').length;
      if (!pastures) continue;
      const spawn = (card.effects || []).find((x) => x.op === 'spawn') || {};
      if (soldiersOf(town)) {
        const res = E.battle(town, { strength: strengthOf(town), extraDie: E.ownedBuilding(town, 'palisade') }, { strength: spawn.strength || 0 });
        if (res.wounded === 'them') {
          ctx.scratch.killed = true;
          say(t, k, 'good', `${card.name}: the soldiers kill the pack, ${res.yours} to ${res.theirs}.`);
          /* score.json monster: a beast with no card of its own is worth twice its strength */
          E.addPoints(town, D.raw.score.monster.eventBeastPerStrength * (spawn.strength || 0), 'renown', `the ${card.name} pack slain`);
          continue;
        }
        say(t, k, 'bad', `${card.name}: the soldiers are beaten off, ${res.yours} to ${res.theirs}.`);
      }
      const q = take(town, fx.commodity, fx.qty * pastures);
      say(t, k, q ? 'bad' : '', `${card.name}: ${q ? `${q} ${D.name('commodity', fx.commodity)} taken` : `no ${D.name('commodity', fx.commodity)} to take`}.`);
    }
    return true;
  }

  function spawn(t, card, fx, ctx) {
    t.lairs = t.lairs || [];
    if (fx.monster) return true; /* Vhalrik comes with the tithe, below */
    if (ctx.scratch.killed) { ctx.note(`${card.name}: the pack is dead.`); return true; }
    let at = null;
    if (fx.target === 'random-mountain') { const all = hexesOf(t, terrainCode('mountain')); at = all.length ? all[Math.floor(t.rng() * all.length)] : null; }
    else at = hexNear((ctx.reach || [])[0]);
    t.lairs.push({ id: `${card.id}-${t.round}`, name: fx.enemy, strength: fx.strength, route: at && at.route, hex: at ? at.hex : null, place: fx.target === 'region' ? (ctx.reach || [])[0] : null, from: card.name });
    ctx.note(`${card.name}: a ${fx.enemy}, strength ${fx.strength}, ${at ? `lairs on hex ${at.hex + 1} of the road ${at.route}` : 'settles beyond the roads, where no trader goes'}. It stays until it is killed.`);
    return true;
  }

  /**
   * A choice a card puts to a player that is not an offer: it is not passed round
   * the table, and one left unanswered at nightfall takes the branch the card
   * prints first (R-83). Border Dispute asks the drawer; the Frame-Breakers ask
   * every town holding unrest; the Dragon's Tithe asks everybody.
   */
  function ask(t, card, k, ctx, extra = {}) {
    const id = t.nextChoice++;
    const br = card.id === 'dragons-tithe' ? titheBranches : branchesOf(card);
    t.choices.push({ id, seat: k, card: card.id, round: t.round, reach: ctx.reach, asked: [k], forced: true, ...extra });
    say(t, k, '', `${card.name} asks you (#${id}): ${br.map((b, n) => `${n + 1} ${b.label}`).join(' or ')}.`);
  }

  function choice(t, card, fx, ctx) {
    if (card.id === 'frame-breakers') return true; /* asked by frameBreakers() */
    if (card.scope === 'local') {
      /* Boar in the Fields: one boar, offered to the region's towns in turn order, a pass going round them. */
      const among = ctx.hit;
      if (!among.length) return true;
      const id = t.nextChoice++;
      t.choices.push({ id, seat: among[0], card: card.id, round: t.round, reach: ctx.reach, asked: [among[0]], among });
      say(t, among[0], '', `${card.name} (#${id}): ${fx.branches.map((b, n) => `${n + 1} ${b.label}`).join(' or ')}.`);
      return true;
    }
    /* Border Dispute: the drawer and the next town round the table claim the same ground. */
    const n = t.seats.length, j = (ctx.drawerIndex + 1) % n;
    if (n < 2 || t.seats[ctx.drawerIndex].quiet) return true;
    ask(t, card, ctx.drawerIndex, ctx, { rival: j });
    ctx.gap(ctx.drawerIndex, 'which-towns', `${card.name} says two towns claim the same ground and not which; the table took the drawer's and the next seat's.`);
    return true;
  }

  /** The Frame-Breakers: every town holding unrest is visited. An inn with ale, or a granary with 4+ food, settles 1 unrest first. */
  function frameBreakers(t, card, fx, ctx) {
    ctx.scratch.mitigated = true;
    for (const k of ctx.hit) {
      const town = t.seats[k].town;
      if (town.unrest > 0 && ((E.ownedBuilding(town, 'inn') && take(town, 'ale', 1)) || (E.ownedBuilding(town, 'granary') && foodHeld(town) >= 4))) {
        town.unrest -= 1;
        say(t, k, 'good', `${card.name}: a grievance settled at a table - 1 unrest clears before they come.`);
      }
      if (town.unrest < 1) continue;
      ask(t, card, k, ctx);
    }
    ctx.gap(ctx.drawerIndex, 'mitigation', `${card.name}: making an example of the ringleaders (40 coin and 1 unrest in every town, the card out of the deck) is not offered by the table.`);
    return true;
  }
  const foodHeld = (town) => Object.entries(town.stock).filter(([id]) => (D.byId.commodity.get(id) || {}).category === 'food').reduce((n, [, q]) => n + q, 0);
  /* The tool the frame-breakers break: the dearest the town owns. */
  const bestTool = (town) => town.tools.slice().sort((a, b) => (D.byId.tool.get(b.id).baseValue || 0) - (D.byId.tool.get(a.id).baseValue || 0))[0];

  /** The Dragon's Tithe: every awake player is asked to pay or refuse. */
  function tithe(t, card, fx, ctx) {
    ctx.scratch.mitigated = true;
    for (const k of ctx.hit) ask(t, card, k, ctx);
    ctx.gap(ctx.drawerIndex, 'mitigation', `${card.name}: befriending Vhalrik is not played; nobody has.`);
    return true;
  }
  /* The tithe offers two choices; the card prints them as one sentence. */
  const titheBranches = [{ label: 'Pay', effects: [] }, { label: 'Refuse', effects: [] }];

  /** What the tithe takes: the cheapest of 1 gold, 1 gems or 2 jewellery held; with none, the dearest stack
      the town does not eat, and the larder only when there is nothing else (R-98). */
  function payTithe(town) {
    const ways = [['gold', 1], ['gems', 1], ['jewellery', 2]].filter(([id, n]) => (town.stock[id] || 0) >= n)
      .sort((a, b) => valueOf(a[0]) * a[1] - valueOf(b[0]) * b[1]);
    if (ways.length) { take(town, ways[0][0], ways[0][1]); return `${ways[0][1]} ${D.name('commodity', ways[0][0])}`; }
    const all = Object.entries(town.stock).sort((a, b) => valueOf(b[0]) * b[1] - valueOf(a[0]) * a[1]);
    const stacks = all.some(([id]) => !eaten(id)) ? all.filter(([id]) => !eaten(id)) : all;
    if (!stacks.length) return 'nothing, having nothing';
    const [id, q] = stacks[0]; delete town.stock[id];
    return `the town's dearest stack, ${q} ${D.name('commodity', id)}`;
  }

  /** A forced choice, answered (or lapsed: then the first branch the player can pay for, else what refusing costs). */
  function decide(t, i, pending, pick, bad, lapsing) {
    const town = t.seats[i].town, r = t.round;
    const card = D.raw.events.cards.find((c) => c.id === pending.card);
    const br = card.id === 'dragons-tithe' ? titheBranches : branchesOf(card);
    /* Law 10.2.7: an unanswered choice takes the first branch the town can pay for that is no worse than doing nothing; the Frame-Breakers' soldiers are worse (R-94). */
    const order = lapsing ? br.map((_, n) => n + 1).filter((n) => !(card.id === 'frame-breakers' && n === 2)) : [Number(pick)];
    let text = null;
    for (const p of order) {
      const b = br[p - 1];
      if (!b) return bad(town, r, `${card.name} has ${br.length} choices; pick 1 to ${br.length}.`);
      text = settle(t, i, card, pending, p, b);
      if (text !== null) { text = `${b.label} - ${text}`; break; }
      if (!lapsing) return bad(town, r, `${card.name}: ${b.label} costs more coin than the town holds.`);
    }
    if (text === null && card.id === 'frame-breakers') { const tool = bestTool(town); if (tool) town.tools = town.tools.filter((x) => x.uid !== tool.uid); text = `nobody could pay: the ${tool ? D.name('tool', tool.id) : 'frames'} broken`; }
    t.choices = t.choices.filter((c) => c !== pending);
    town.log.push({ round: r, kind: lapsing ? '' : 'good', text: `${card.name}: ${text}${lapsing ? ' (not answered by nightfall, so the first choice the town could take)' : ''}.` });
    return true;
  }

  /** One branch of a forced choice played. Returns what happened, or null if the town cannot pay for it. */
  function settle(t, i, card, pending, p, b) {
    const town = t.seats[i].town;
    if (card.id === 'border-dispute') {
      if (p === 1) {
        const gone = [];
        for (const [id, n] of Object.entries(town.stock)) { const q = Math.floor(n * b.effects[0].value); if (q) { take(town, id, q); gone.push(`${q} ${D.name('commodity', id)}`); } }
        return `lost ${gone.join(', ') || 'nothing (no stack of ten or more)'}`;
      }
      const j = pending.rival, other = t.seats[j].town;
      const res = E.battle(town, { strength: 0 }, { strength: 0 });
      if (!res.wounded) return `${res.yours} to ${res.theirs}, a draw: the ground stays disputed`;
      const [win, lose] = res.wounded === 'them' ? [i, j] : [j, i];
      return `${res.yours} to ${res.theirs}; ${t.seats[lose].name} gives ${t.seats[win].name} ${handOver(t, lose, win)}`;
    }
    if (card.id === 'frame-breakers') {
      const fee = coinIn(b.effects[0].text) * (p === 1 ? town.unrest : 1);
      if (town.coin < fee) return null;
      town.coin -= fee;
      if (p === 1) { const u = town.unrest; town.unrest = 0; return `paid ${fee}${R.currency.symbol}; ${u} unrest clears and the tool is spared`; }
      const tool = bestTool(town);
      if (tool) town.tools = town.tools.filter((x) => x.uid !== tool.uid);
      E.raiseUnrest(town, b.effects[0].value);
      return `paid ${fee}${R.currency.symbol} to quarter soldiers; the ${tool ? D.name('tool', tool.id) : 'frames'} broken anyway, +${b.effects[0].value} unrest`;
    }
    if (card.id === 'dragons-tithe') {
      if (p === 1) return `handed over ${payTithe(town)}`;
      (t.threats = t.threats || []).push({ seat: i, monster: 'vhalrik-the-cinder-crowned', round: t.round + 1, from: card.name });
      return 'Vhalrik will come to the town at the start of the next round';
    }
    return null;
  }

  /**
   * "One tile's worth of infrastructure": a hex of the loser's road changes hands;
   * a loser with no road pays one road hex's materials out of the stockpile, as
   * far as it can.
   */
  function handOver(t, lose, win) {
    for (const r of held(t)) {
      const roads = roadsOf(t, r.id), h = roads.indexOf(lose);
      if (h >= 0) { roads[h] = win; return `hex ${h + 1} of the road ${r.id}`; }
    }
    const paid = [];
    for (const c of roadDef().cost || []) { const q = take(t.seats[lose].town, c.commodity, c.qty); if (q) { give(t.seats[win].town, c.commodity, q); paid.push(`${q} ${D.name('commodity', c.commodity)}`); } }
    return paid.length ? `a road hex's ${paid.join(', ')}` : 'nothing, having no road and no stone';
  }

  /**
   * The start of a round, before any card: a monster a refusal sent comes to the
   * town (Vhalrik), and soldiers at a place go out to the lair beside it.
   */
  function dawn(t) {
    state(t);
    for (const th of (t.threats || []).filter((x) => x.round === t.round)) {
      const s = t.seats[th.seat], town = s.town, m = D.raw.monsters.monsters.find((x) => x.id === th.monster);
      if (s.quiet) continue;
      const res = E.battle(town, { strength: strengthOf(town), extraDie: E.ownedBuilding(town, 'palisade') }, { strength: m.strength, armour: m.armour });
      if (res.wounded === 'them') { say(t, th.seat, 'good', `${m.name} comes for the tithe and is driven off, ${res.yours} to ${res.theirs}.`); continue; }
      const frac = R.conflict.lootFraction, gone = [];
      for (const [id, n] of Object.entries(town.stock)) { const q = Math.floor(n * frac); if (q) { take(town, id, q); gone.push(`${q} ${D.name('commodity', id)}`); } }
      const coin = Math.floor(town.coin * frac); town.coin -= coin; if (coin) gone.push(`${coin}${R.currency.symbol}`);
      say(t, th.seat, 'bad', `${m.name} takes his tithe himself, ${res.yours} to ${res.theirs}: ${gone.join(', ') || 'nothing to take'}.`);
    }
    t.threats = (t.threats || []).filter((x) => x.round > t.round);
    for (const lair of (t.lairs || []).slice()) {
      if (!lair.place) continue;
      for (const [k, s] of t.seats.entries()) {
        if (s.place !== lair.place || s.quiet || !soldiersOf(s.town)) continue;
        const res = E.battle(s.town, { strength: strengthOf(s.town) }, { strength: lair.strength });
        if (res.wounded === 'them') {
          t.lairs = t.lairs.filter((x) => x !== lair);
          say(t, k, 'good', `The soldiers go out to the ${lair.name} by the road and kill it, ${res.yours} to ${res.theirs}.`);
          E.addPoints(s.town, D.raw.score.monster.eventBeastPerStrength * (lair.strength || 0), 'renown', `the ${lair.name} slain`);
          break;
        }
        say(t, k, 'bad', `The soldiers go out to the ${lair.name} by the road and are beaten back, ${res.yours} to ${res.theirs}.`);
      }
    }
  }

  /**
   * The d20 faces that bring a monster where a leg ends on `hex` of `route`
   * today: the discovery table's monster band, widened by any card that moves the
   * band and narrowed by 2 at either end of the road. Said once, for the roll
   * below and for anything that tells a player the odds (docs/js/prices.js).
   * Returns { bottom, top, chance } or null when the ground has no monster band.
   */
  function monsterBand(t, route, hex, table, modeId) {
    state(t);
    if (!table) table = tableAt(t, route, modeId, hex);
    const band = table && table.entries.find((e) => e.result === 'monster');
    if (!band) return null;
    let shift = t.holds.filter((h) => h.kind === 'band').reduce((n, h) => n + h.value, 0);
    if (hex === 0 || hex === route.ground.length - 1) shift -= 2;
    const [a, b] = String(band.roll).split('-').map(Number), top = b || a, bottom = Math.max(2, a - shift);
    const faces = bottom <= top ? Math.max(0, Math.min(top, 19) - bottom + 1) : 0;
    return { bottom, top, chance: faces / 20 };
  }

  /**
   * The discovery roll a trader makes where a leg ends on the road (Law 11.1).
   * A lair on the hex attacks instead. The twin plays the monster band, which is
   * what Blood Moon and the Quiet Season move; a monster fights the trader one
   * exchange (the trader a worker of strength 0) and, if it wins, scatters the
   * conflict loot fraction of the pack. Every other result is passed by.
   */
  function discover(t, i, tr, hex) {
    state(t);
    const town = t.seats[i].town, route = wayOf(tr), where = byWater(tr.mode) ? 'On the water' : 'On the road';
    if (hex === undefined || hex === null || !route) return;
    const lair = (t.lairs || []).find((x) => x.route === route.id && x.hex === hex && !x.shut);
    /* A monster this seat's hero befriended guards its hex for them (Law 12.1.3, docs/js/battle.js): their trader goes by. */
    if (lair && lair.friend === i) return;
    let foe = null;
    if (lair) foe = { name: lair.name, strength: lair.strength, lair };
    else {
      const table = tableAt(t, route, tr.mode, hex);
      if (!table) return;
      const r = d(t, 20);
      const band = monsterBand(t, route, hex, table, tr.mode);
      let result = (table.entries.find((e) => { const [a, b] = String(e.roll).split('-').map(Number); return r >= a && r <= (b || a); }) || {}).result;
      if (band) {
        if (r >= band.bottom && r <= band.top && band.bottom <= band.top && r < 20) result = 'monster';
        else if (result === 'monster') result = 'nothing';
      }
      if (result !== 'monster') {
        if (result && result !== 'nothing') town.log.push({ round: t.round, kind: '', text: `${where} (rolled ${r}): ${((D.raw.discovery.results || []).find((x) => x.id === result) || { name: result }).name}; the trader passes it by.` });
        return;
      }
      const ground = (D.raw.terrain.terrains || []).find((x) => x.code === groundFor(route, tr.mode)[hex]);
      /* one a quest shuts in a cave never leaves it (Law 15.1, P-122) */
      const deck = D.raw.monsters.monsters.filter((m) => !m.campaign && !D.raw.quests.quests.some((q) => q.goal && q.goal.cave && q.goal.monster === m.id) && (m.terrains || []).includes(ground && ground.id));
      if (!deck.length) return;
      const m = deck[Math.floor(t.rng() * deck.length)];
      foe = { name: m.name, strength: m.strength, armour: m.armour };
      if (t.holds.some((h) => h.kind === 'band' && h.value > 0) && (town.items || []).includes('lantern')) {
        town.log.push({ round: t.round, kind: '', text: `${where} under the blood moon: a ${m.name}, and the trader's lantern shows it in time to withdraw.` });
        return;
      }
    }
    /* Law 11.3.2A: an escort turns the monster away before the fight begins; a thug refuses one of strength 4 or more, and then the trader fights alone. */
    if (tr.escort && !(tr.escort.id === 'thug' && foe.strength >= 4)) {
      town.log.push({ round: t.round, kind: 'good', text: `${where}: a ${foe.name}${foe.lair ? ' in its lair' : ''} turns away from the ${tr.escort.name} the trader hired${foe.lair ? '; the lair stays' : ''}.` });
      return;
    }
    const res = E.battle(town, { strength: 0 }, { strength: foe.strength, armour: foe.armour || 0 });
    if (res.wounded !== 'you') {
      if (foe.lair) t.lairs = t.lairs.filter((x) => x !== foe.lair);
      town.log.push({ round: t.round, kind: 'good', text: `${where}: a ${foe.name}${foe.lair ? ' in its lair' : ''}, and the trader gets the better of it, ${res.yours} to ${res.theirs}${foe.lair ? '. The lair is cleared' : ''}.` });
      return;
    }
    const tokens = Object.entries(tr.pack.stock).flatMap(([id, n]) => Array(n).fill(id)).sort((a, b) => valueOf(b) - valueOf(a));
    const lost = Math.ceil(tokens.length * R.conflict.lootFraction), gone = {};
    for (const id of tokens.slice(0, lost)) { gone[id] = (gone[id] || 0) + 1; tr.pack.stock[id] -= 1; if (!tr.pack.stock[id]) delete tr.pack.stock[id]; }
    const coin = Math.floor((tr.pack.coin || 0) * R.conflict.lootFraction); tr.pack.coin -= coin;
    const what = Object.entries(gone).map(([id, n]) => `${n} ${D.name('commodity', id)}`).concat(coin ? [`${coin}${R.currency.symbol}`] : []);
    town.log.push({ round: t.round, kind: 'bad', text: `${where}: a ${foe.name}${foe.lair ? ' in its lair' : ''} falls on the trader, ${res.yours} to ${res.theirs}. ${what.length ? `Scattered: ${what.join(', ')}` : 'The pack was empty'}.` });
  }


  /* ------------------------------------------------------------ holds on the road */

  /** The hold that stops this mode on this route today, or null. */
  function stoppedBy(t, modeId, route) {
    state(t);
    const codes = new Set(groundFor(route, modeId));
    return t.holds.find((h) => h.kind === 'block' &&
      (!h.places || route.between.some((p) => h.places.includes(p))) &&
      (h.modes ? h.modes.includes(modeId) : true) &&
      (h.terrain ? h.terrain.some((n) => codes.has(terrainCode(n))) : true)) || null;
  }

  /** The fraction of a day leg a trader makes tonight, 1 unless a hold slows them. */
  function paceTonight(t, modeId, route, seat) {
    state(t);
    const h = t.holds.find((x) => x.kind === 'slow' && (x.seat === undefined || x.seat === seat) && (!x.modes || x.modes.includes(modeId)));
    return h ? h.value : 1;
  }

  /**
   * A card's toll in force at one place, on a load: every cargo token pays it,
   * once leaving the place and once entering it (R-76). The gate a trader
   * passes is the place itself, so this asks about one place, never a route.
   */
  function tollFor(t, place, load) {
    state(t);
    const units = Object.values(load).reduce((n, q) => n + q, 0);
    return t.tolls.filter((x) => x.place === place).reduce((n, x) => n + x.value * units, 0);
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

  /* ------------------------------------------------------------ the way a mode goes */

  const travelsAs = (modeId) => { const m = D.raw.transport.modes.find((x) => x.id === modeId); return D.raw.travel.modes.list.find((x) => x.id === ((m && m.travels) || modeId)); };

  /** Whether a mode goes by water: it can enter no land hex, and it is not a train (data/travel.json). */
  function byWater(modeId) {
    const move = travelsAs(modeId);
    return !!move && move.rail === undefined && !(D.raw.terrain.terrains || []).some((x) => x.roadCostMultiplier && move.hexCost[x.code]);
  }

  /** Whether a mode runs on rails and nothing else: a train, a pump cart. */
  const onRail = (modeId) => { const m = travelsAs(modeId); return !!m && m.rail !== undefined; };

  /** The ground a mode crosses on a route, hex by hex: the water beside the road for a boat (data/places.json `water`), the road's own for everything else. */
  const groundFor = (route, modeId) => (route.water && byWater(modeId) ? route.water : route.ground);

  /** The water beside a town as a route of one hex, for what asks about a trader's way (the holds, the discovery roll) when it is out fishing. */
  const homeWater = (place, code) => ({ id: `water-${place}`, between: [place], ground: [code], water: [code] });

  /** The way a trader is on: its route, or the water it is fishing. */
  /** What a lit lamp does: buildings.json lighthouse `light` { hexes, spares }. */
  const lightOf = () => (D.byId.building.get('lighthouse') || {}).light || null;
  /** How many hexes of water a seat's boat is from its own town: the last hex it entered, counted along its route from the town's end. */
  function hexesFromHome(t, i, tr) {
    const route = routeOf(tr.route), done = tr.plan.length - tr.legsLeft, home = t.seats[i].place;
    const from = done ? tr.plan[done - 1][tr.plan[done - 1].length - 1] : null, n = route.ground.length;
    if (from === null || from === undefined) return tr.from === home ? 0 : n + 1;
    return route.between[0] === home ? from + 1 : n - from;
  }
  /** Is this boat on the water within reach of its own town's lit lamp? `dawn` counts the Events phase after the night it was lit. */
  function inLight(t, i, tr, dawn) {
    return !!(lightOf() && tr && !tr.fishing && tr.at === null && tr.plan && byWater(tr.mode) && E.lampLit(t.seats[i].town, dawn) && hexesFromHome(t, i, tr) <= lightOf().hexes);
  }
  const wayOf = (tr) => (tr.fishing ? homeWater(tr.from, tr.fishing) : routeOf(tr.route));

  /** The discovery table read where a leg ends (Law 11.1): the rail's for a train, the water's for a boat, the road's or the rail's where one is laid, the ground's elsewhere. */
  function tableAt(t, route, modeId, hex) {
    const move = travelsAs(modeId), tables = D.raw.discovery.tables || [];
    const line = move && move.rail !== undefined ? 'rail' : byWater(modeId) ? null
      : roadsOf(t, route.id)[hex] !== null ? 'road' : ((t.rails || {})[route.id] || [])[hex] !== undefined && t.rails[route.id][hex] !== null ? 'rail' : null;
    return line ? tables.find((x) => x.id === line) : tables.find((x) => x.code === groundFor(route, modeId)[hex]);
  }

  /** Whether a building stands at a place, whoever's it is: a seat's there, or a free town's. */
  function standsAt(t, place, building) {
    return t.seats.some((x) => x.place === place && E.ownedBuilding(x.town, building)) || !!(t.free && t.free[place] && t.free[place].buildings.some((b) => b.id === building));
  }

  const placeName = (id) => (D.raw.places.places.find((p) => p.id === id) || { name: id }).name;
  const lower = (id) => D.name('building', id).toLowerCase();

  /**
   * What stands between seat `i` and sending a mode from its town to the other
   * end of a route (Law 9.7, transport.json `requires`), said once for the
   * move, the trade planner and the screens: a list of { need, text }, empty
   * when it can go. A road or a rail line runs the whole way, whoever laid it;
   * a boat wants water beside the route; and what a mode is loaded at (a dock,
   * a harbour, a rail depot) stands at both ends, whoever's it is, unless it
   * can be put ashore on any bank (transport.json `landsAnywhere`).
   */
  function missing(t, i, modeId, route) {
    const mode = D.raw.transport.modes.find((x) => x.id === modeId), s = t.seats[i], out = [];
    if (!mode || !mode.requires || mode.requires === 'none') return out;
    const far = route.between.find((x) => x !== s.place), A = `A ${mode.name.toLowerCase()}`, n = route.ground.length;
    const line = (what, slots) => {
      const open = slots.map((o, k) => (o === null ? k + 1 : 0)).filter(Boolean);
      if (open.length) out.push({ need: what, laid: n - open.length, of: n, text: `${A} needs ${an(what === 'rail' ? 'rail line' : what)} the whole way to ${placeName(far)}, and ${open.length} of the ${n} hexes ${open.length === 1 ? 'has' : 'have'} none yet.` });
    };
    if (mode.requires === 'road') { line('road', roadsOf(t, route.id)); return out; }
    if (mode.requires === 'rail') { line('rail', railsOf(t, route.id)); return out; }      // a pump cart: the line and nothing at either end
    if (byWater(modeId) && !route.water) return [{ need: 'water', text: `${A} goes by water, and no water runs from ${placeName(s.place)} to ${placeName(far)}.` }];
    const shut = byWater(modeId) ? [...new Set(route.water.filter((c) => travelsAs(modeId).hexCost[c] === null))] : [];
    if (shut.length) return [{ need: 'water', text: `${A} cannot enter ${shut.map((c) => `a ${((D.raw.terrain.terrains || []).find((x) => x.code === c) || { name: c }).name.toLowerCase()}`).join(' or ')}, and the water from ${placeName(s.place)} to ${placeName(far)} runs through one.` }];
    if (travelsAs(modeId).rail !== undefined) line('rail', railsOf(t, route.id));
    if (!E.ownedBuilding(s.town, mode.requires)) out.push({ need: mode.requires, text: `${A} is loaded at ${an(lower(mode.requires))}, and your town has none.` });
    if (!mode.landsAnywhere && !standsAt(t, far, mode.requires)) out.push({ need: mode.requires, far: true, text: `${A} is unloaded at ${an(lower(mode.requires))}, and ${placeName(far)} has none${t.free && t.free[far] ? ` and opens one when ${travelsAs(modeId).rail !== undefined ? 'your rails reach it' : `your ${lower(mode.requires)} is finished`}` : ''}.` });
    return out;
  }

  /* ------------------------------------------------------------ a road, and a rail line */

  const roadDef = () => D.byId.building.get('road');
  const layRecipe = () => D.byId.recipe.get('lay-roadbed');

  /** A route's roads: one slot per hex of its ground, null or the seat that owns the hex. */
  function roadsOf(t, routeId) {
    state(t);
    const route = routeOf(routeId);
    return (t.roads[routeId] = t.roads[routeId] || route.ground.map(() => null));
  }

  /** A route's rails, kept the same way: one slot per hex, null or the seat that owns the line there. */
  function railsOf(t, routeId) {
    t.rails = t.rails || {};
    return (t.rails[routeId] = t.rails[routeId] || routeOf(routeId).ground.map(() => null));
  }

  /** What laying one hex of road costs on that ground: stone, build points, hours. */
  function roadCost(code) {
    const def = roadDef(), ter = (D.raw.terrain.terrains || []).find((x) => x.code === code);
    const points = def.buildPoints * (def.terrainCostMultiplier ? ter.roadCostMultiplier : 1);
    return { stone: def.cost, points, hours: Math.ceil(points / layRecipe().buildPointsPerHour) };
  }

  /** The same for one hex of rail: { goods, points, hours, tool, needs }, off the building and the job Lay Rail. */
  function railCost(code) {
    const def = D.byId.building.get('rail'), rec = D.byId.recipe.get('lay-rail'), ter = (D.raw.terrain.terrains || []).find((x) => x.code === code);
    const points = def.buildPoints * (def.terrainCostMultiplier ? ter.railCostMultiplier : 1);
    return { goods: def.cost, points, hours: Math.ceil(points / rec.buildPointsPerHour), tool: rec.tool, needs: def.requiresBuilding };
  }

  /**
   * Lay one hex of rail (Law 8.7): a road's own terms - either end of the
   * route, any hex, one job, at once - with a steelworks of your own, steel and
   * lumber for stone, and a score for every hex as it is laid. When the line
   * runs the whole way, a free town at an end of it opens a rail depot of its
   * own: nobody can build in a free town, and a line to it would be no use
   * without one.
   */
  function layRail(t, i, a, bad, gap) {
    const s = t.seats[i], town = s.town, r = t.round;
    const route = routeOf(a.route);
    if (!route) return bad(town, r, `No such route: ${a.route}.`);
    if (!route.between.includes(s.place)) return bad(town, r, `${s.name} is not at either end of ${route.id}.`);
    const hex = Number(a.hex) - 1;
    if (!(hex >= 0 && hex < route.ground.length)) return bad(town, r, `Hex ${a.hex} of ${route.ground.length}.`);
    const rails = railsOf(t, route.id);
    if (rails[hex] !== null) return bad(town, r, `Hex ${a.hex} already carries ${t.seats[rails[hex]].name}'s rail.`);
    const c = railCost(route.ground[hex]);
    if (!E.ownedBuilding(town, c.needs)) return bad(town, r, `Rail is made at ${an(lower(c.needs))}, and your town has none.`);
    const tool = E.findTool(town, c.tool);
    if (!tool) return bad(town, r, `Lay Rail needs a ${D.name('tool', c.tool)}.`);
    if (c.goods.some((x) => (town.stock[x.commodity] || 0) < x.qty)) return bad(town, r, `A rail hex needs ${c.goods.map((x) => `${x.qty} ${D.name('commodity', x.commodity)}`).join(', ')}.`);
    if (!E.spendHours(town, c.hours)) return false;
    for (const x of c.goods) { town.stock[x.commodity] -= x.qty; if (!town.stock[x.commodity]) delete town.stock[x.commodity]; }
    tool.wear = Math.min(tool.max, tool.wear + R.tools.wearPerJob);
    if (tool.wear >= tool.max) { town.tools = town.tools.filter((x) => x.uid !== tool.uid); town.log.push({ round: r, kind: 'bad', text: `The ${D.name('tool', c.tool)} breaks on the line.` }); }
    rails[hex] = i;
    /* a line anybody laid that stands at a town's edge is rail that town can build a depot on */
    for (const x of t.seats) if (route.between.includes(x.place) && rails[x.place === route.between[0] ? 0 : rails.length - 1] !== null) (x.town.reached = x.town.reached || {}).rail = true;
    town.laid = town.laid || {}; town.laid.rail = (town.laid.rail || 0) + 1;
    town.log.push({ round: r, kind: 'good', text: `Laid rail on hex ${a.hex} of ${route.id} (${route.ground[hex]}): ${c.points} build points in ${c.hours}h, ${c.goods.map((x) => `${x.qty} ${x.commodity}`).join(', ')}.` });
    E.addPoints(town, D.byId.building.get('rail').victoryPointsPerTile, 'network', 'a hex of rail');
    joinedBy(s, i, route, rails, 'rail');
    freeBerths(t, gap);
    return true;
  }

  /**
   * The far end of a line or a sea way at a free town, which never builds
   * (Law 9.5A): it opens a rail depot when an unbroken line of rail reaches it,
   * and a harbour when a town the sea joins it to has finished one (Addendum I,
   * P-116). Each is opened once and belongs to nobody.
   */
  function freeBerths(t, gap) {
    if (!t.transport || !t.free) return;
    const open = (place, id, i, why) => {
      const free = t.free[place];
      if (!free || free.buildings.some((b) => b.id === id)) return;
      free.buildings.push({ id, uid: `free-${id}` });
      t.seats[i].town.log.push({ round: t.round, kind: 'good', text: `${why}, and ${placeName(place)} opens ${an(lower(id))}.` });
      gap(i, 'free-berth', 'A train and a ship are boarded and left at a building at both ends (Law 9.7), and a free town never builds (Law 9.5A): the table lets it open a rail depot when a line reaches it the whole way, and a harbour when yours is finished and the sea joins you (Addendum I, P-116).');
    };
    t.seats.forEach((s, i) => {
      for (const r of D.raw.places.routes) {
        if (!r.between.includes(s.place)) continue;
        const far = r.between.find((x) => x !== s.place), rails = (t.rails || {})[r.id];
        if (rails && rails.length && rails.every((o) => o !== null)) open(far, 'rail-depot', i, 'The line runs through');
        if (r.water && E.ownedBuilding(s.town, 'harbour')) open(far, 'harbour', i, 'Your harbour is finished');
      }
    });
  }


  /** score.json joined: the first time an unbroken line of this seat's own road, or of its own rail, runs from its town to another settlement, once for each settlement. */
  function joinedBy(s, i, route, slots, what) {
    const far = route.between.find((x) => x !== s.place);
    s.joined = s.joined || [];
    if (far && slots.every((o) => o === i) && !s.joined.includes(far)) {
      s.joined.push(far);
      E.addPoints(s.town, D.raw.score.points.find((p) => p.id === 'joined').scores, 'network', `your ${what} joins ${far}`);
    }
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
    town.laid = town.laid || {}; town.laid.road = (town.laid.road || 0) + 1;
    joinedBy(s, i, route, roads, 'road');
    gap(i, 'road', 'Book I does not say where the worker stands to lay a road hex, how it is joined to the last, or whether the minimum rounds of a construction site apply to one hex. The table let either end of the route lay any hex, in one job, at once.');
    return true;
  }

  /**
   * The toll for one day leg: every road hex entered that another seat owns pays
   * its owner roadPerHex, up to capPerLeg for the leg, out of the pack's coin as
   * far as it goes. Returns [{ owner, paid }].
   */
  /** What one day leg owes in road tolls, { owner seat: coin }, paying nothing: said once for legToll and for a plan. */
  function legTollOwed(t, routeId, seat, hexes, modeId) {
    /* a train pays for the rail it runs on, a boat for neither, everything else for the road */
    const rail = modeId && (travelsAs(modeId) || {}).rail !== undefined;
    const roads = modeId && byWater(modeId) ? null : ((rail ? t.rails : t.roads) || {})[routeId];
    const owed = {};
    if (!roads) return owed;
    const T = R.infrastructure.toll, per = rail ? T.railPerHex : T.roadPerHex;
    let total = 0;
    for (const h of hexes) {
      const o = roads[h];
      if (o === null || o === undefined || o === seat) continue;
      if (total >= T.capPerLeg) break;
      const n = Math.min(per, T.capPerLeg - total);
      owed[o] = (owed[o] || 0) + n; total += n;
    }
    return owed;
  }

  function legToll(t, tr, hexes) {
    const owed = legTollOwed(t, tr.route, tr.seat, hexes, tr.mode);
    const out = [];
    for (const [o, n] of Object.entries(owed)) {
      const paid = Math.min(n, tr.pack.coin);
      tr.pack.coin -= paid;
      if (paid) { t.seats[o].town.coin += paid; out.push({ owner: Number(o), paid, owed: n }); }
      else out.push({ owner: Number(o), paid: 0, owed: n });
    }
    return out;
  }

  global.TableEvents = { resolve, offer, choose, lapseChoices, stoppedBy, paceTonight, tollFor, ageHolds, roadsOf, railsOf, roadCost, railCost, lay, layRail, missing, onRail, freeBerths, wayOf, homeWater, byWater, groundFor, standsAt, placeName, legToll, legTollOwed, monsterBand, state, dawn, discover, fabricOf, inLight, lightOf };
})(typeof window !== 'undefined' ? window : globalThis);
