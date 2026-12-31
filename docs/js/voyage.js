/*
 * game1 voyages - a hero's ship on the Atlas (GOOD-TO-GREAT 3.2, ADVENTURE.md step 5).
 *
 * docs/js/hero.js plays a hero on foot. This file is the hero's ship: bought
 * where a harbour stands, a course set by day to any port on the Atlas, and
 * sailed each night on the Atlas's winds (design note 17: "travel is an order,
 * not a walk"). It plays what Book I prints and says so where it leans on
 * something Book I does not print:
 *
 *   Law 14.5.1   A vehicle card is a named machine: its H hull, P pace and CG hold win over its mode
 *   Law 14.5.2   Built or bought at a settlement that could build it - a ship where a harbour stands
 *   Law 14.5.3   Open: until it is settled, draw from the vehicle deck until a card of the mode turns up
 *   Law 14.5.4.3 It moves as its mode, one leg a round, rolling for discovery where it stops (Law 11.1.1)
 *   Law 14.5.4.4 Damage walks the hull down; Law 14.5.4.5 at 0 hull it is wrecked and spills its cargo
 *   Law 9.7.3    Upkeep is coin, paid each round the vehicle is in use
 *   Law 10       Storms at Sea, a Gale, Piracy and Black Sails reach a ship at sea (docs/js/tableevents.js)
 *
 * What it leans on that Book I does NOT print, each written down as a gap and a
 * finding in docs/review/ (R-130 to R-137):
 *
 *   - How far a ship goes on the Atlas, and what the wind costs it. The Atlas's own
 *     board says a ship moves `atlas.moves.ship` hexes a round and its wind rule is
 *     `exampleRule`, AN EXAMPLE, NOT A RULE (data/earth/winds.json). Every leg sailed
 *     here says it sailed on the example (R-130, P-66).
 *   - Where a voyage from the table's own towns starts. All four places stand in one
 *     Atlas hex; the Atlas's rule is that a port stands in its true hex, so that hex
 *     is the harbour a voyage leaves from (and, the Atlas having no Mediterranean at
 *     its scale, it leaves northward - R-132).
 *
 * Nothing here holds a number of its own: the price and upkeep are
 * data/transport.json's ship mode, the hull, pace and hold the card's
 * (data/vehicles.json), the move and the wind the Atlas board's own
 * (data/maps/earth-atlas.json, through docs/js/atlas.js - the one copy of the
 * rules of moving on the Atlas). Its dice are the hero's own (Heroes.unit), so a
 * game that never sails rolls exactly as it did.
 *
 * Where the hero is, now that there is a sea: `h.at` a place, `h.road` a road,
 * `h.sea` aboard on a course, or `h.port` ashore at a port of the Atlas.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const R = D.rules;
  const E = global.Engine;
  const H = () => global.Heroes;
  const sym = () => R.currency.symbol;

  const VERBS = ['buy-ship', 'sail', 'load', 'unload', 'ports', 'passage'];

  /* ------------------------------------------------------------ the board */

  let cache = null;
  /** The Atlas: the map the manifest names as the main one, and the rules of moving on it (docs/js/atlas.js). */
  function atlas() {
    if (cache) return cache;
    const id = (D.raw.manifest.maps && D.raw.manifest.maps.main) || 'earth-atlas';
    const map = (D.raw.maps || []).find((m) => m.id === id);
    if (!map || !map.atlas || !global.Atlas) return null;
    const A = global.Atlas.create(map);
    cache = { map, A, rule: map.atlas.winds.rule, moves: (map.atlas.moves && map.atlas.moves.ship) || 1 };
    return cache;
  }
  const shipMode = () => D.raw.transport.modes.find((m) => m.id === 'ship');
  const placeOf = (id) => D.raw.places.places.find((p) => p.id === id) || null;
  const terrainOf = (id) => (D.raw.terrain.terrains || []).find((x) => x.id === id) || null;

  /** A port of the Atlas, by id, with its hex as { col, row }. */
  function portOf(id) {
    const at = atlas(); if (!at) return null;
    const p = at.A.port(id);
    if (!p || p.col === undefined) return null;
    return { id, name: p.name, rank: p.rank || 'town', col: p.col, row: p.row, harbour: !!p.harbour };
  }
  /** The Atlas hex a place on the table stands in: its true latitude and longitude, never typed. */
  function hexOfPlace(id) {
    const at = atlas(), pl = placeOf(id);
    return at && pl && pl.earth ? at.A.hexOf(pl.earth.lat, pl.earth.lon) : null;
  }
  /** A destination: an Atlas port, or a place on the table. */
  function destOf(id) {
    const p = portOf(id);
    if (p) return { kind: 'port', id, name: p.name, col: p.col, row: p.row };
    const pl = placeOf(id), hx = hexOfPlace(id);
    return pl && hx ? { kind: 'place', id, name: pl.name, col: hx.col, row: hx.row } : null;
  }
  /** Where the hero (and so the ship lying beside them) is, as a destination record. */
  function hereOf(h) {
    if (h.port) return destOf(h.port);
    if (h.at && !h.road) return destOf(h.at);
    return null;
  }
  const sameSpot = (a, b) => !!a && !!b && a.kind === b.kind && a.id === b.id;

  /** The ground under a ship at sea: the Atlas hex's terrain, read off its legend. */
  function groundOf(h) {
    const at = atlas(), [c, r] = h.sea.at;
    const ter = terrainOf(at.map.legend[at.map.rows[r][c]]);
    return { settlement: false, terrain: ter ? ter.id : null, code: ter ? ter.code : null, sea: true };
  }

  /* ------------------------------------------------------------ a far port */

  /**
   * A port of the Atlas is a free town of its rank, with the harbour its board
   * gives it (Table.freeTown, data/ports.json start): a market, and an inn from
   * town rank. Its market is opened the first time somebody lands, and rolled on
   * the hero's dice each night after (so no other die in the game moves).
   */
  function portTown(t, id) {
    t.ports = t.ports || {};
    if (t.ports[id]) return t.ports[id];
    const p = portOf(id);
    const town = global.Table.freeTown(p.rank, p.harbour);
    t.ports[id] = { id, name: p.name, rank: p.rank, buildings: town.buildings.map((b) => b.id), market: E.newMarket(id, null, { depletion: t.depletion, seated: true }), opened: t.round };
    return t.ports[id];
  }
  const portHas = (t, id, b) => portTown(t, id).buildings.includes(b);

  /* ------------------------------------------------------------ a hero's move */

  const bad = (town, t, text) => { town.log.push({ round: t.round, kind: 'bad', text }); return false; };
  const say = (town, t, text, kind = '') => { town.log.push({ round: t.round, kind, text }); return true; };

  /**
   * Offered every hero move first (Heroes.act). Plays the ship's verbs, and any
   * move made aboard or at a far port; returns undefined for everything else,
   * which hero.js then plays as it always has.
   *
   *   buy-ship                  a ship, where a harbour stands (Law 14.5.2)
   *   sail {to}                 set a course to an Atlas port or a place; she sails tonight
   *   load / unload {id, qty}   at home: goods between the town's stockpile and the hold
   *   ports                     where she could sail from here, and how long each takes
   *   (at a far port) buy, sell, fill, drink - the port's own market and inn
   */
  function act(t, i, a, gap) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (!VERBS.includes(a.do) && !h.sea && !h.port) return undefined;
    if (!atlas()) return bad(town, t, 'There is no Atlas to sail on.');
    if (h.sea) {
      if (['answer', 'rise', 'drop'].includes(a.do)) return undefined;
      if (a.do === 'ports') return ports(t, i);
      return bad(town, t, `${h.name} is aboard ${h.ship.name}, at sea; she sails on tonight. Aboard: answer, rise, drop.`);
    }
    switch (a.do) {
      case 'buy-ship': return buyShip(t, i, gap);
      case 'passage': return passage(t, i, a, gap);
      case 'sail': return setCourse(t, i, a, gap);
      case 'load': case 'unload': return stow(t, i, a);
      case 'ports': return ports(t, i);
    }
    /* h.port: ashore at a far port */
    switch (a.do) {
      case 'buy': case 'sell': return tradeAtPort(t, i, a);
      case 'fill': return fillAtPort(t, i, a);
      case 'drink': return drinkAtPort(t, i);
      case 'answer': case 'rise': case 'drop': return undefined;
      case 'shop':
        gap(i, 'voyage-port-shop', `A merchant deals "in any settlement" (Law 9.6.1); a port of the Atlas has no place on the table's list of places, so the twin deals no merchant there yet.`);
        return bad(town, t, `No merchant deals at ${portTown(t, h.port).name} yet.`);
      default:
        return bad(town, t, `${h.name} is ashore at ${portTown(t, h.port).name}. Here: buy, sell, fill, drink, sail, buy-ship, passage, ports.`);
    }
  }

  /** The vehicle cards already on the table: one card is one machine. */
  const inPlay = (t) => new Set(t.seats.map((x) => x.hero && x.hero.ship && x.hero.ship.id).filter(Boolean));

  /**
   * Law 14.5.2: a ship is bought for its mode's price at a settlement that could
   * build one - where a harbour stands. Law 14.5.3 is Open on which card; its own
   * interim is to draw from the vehicle deck until a ship turns up, which is the
   * same as one ship card at random from those not already in play.
   */
  function buyShip(t, i, gap) {
    const s = t.seats[i], h = s.hero, town = s.town, mode = shipMode();
    if (h.ship) return bad(town, t, `${h.name} already has ${h.ship.name}.`);
    if (h.road) return bad(town, t, 'A ship is bought at a harbour, not on the road.');
    const atHome = H().home(t, i);
    const harbour = h.port ? portHas(t, h.port, mode.requires)
      : atHome ? E.ownedBuilding(town, mode.requires)
        : (t.seats.some((x) => x.place === h.at && E.ownedBuilding(x.town, mode.requires)) || !!(t.free && t.free[h.at] && t.free[h.at].buildings.some((b) => b.id === mode.requires)));
    const where = h.port ? portTown(t, h.port).name : placeOf(h.at).name;
    if (!harbour) {
      gap(i, 'voyage-no-harbour', `A ship is bought "at a settlement that could build it" (Law 14.5.2), which is one with a harbour. ${where} has none; a free town of town rank by the water has one standing, and passage needs only a dock (Law 14.5.2A, P-69).`);
      return bad(town, t, `There is no ${mode.requires} at ${where}; a ship is bought where one stands (Law 14.5.2), or passage taken from a dock ("hero passage").`);
    }
    const price = mode.buyCost;
    if (H().coinOf(t, i) < price) return bad(town, t, `A ship costs ${price}${sym()} and ${atHome ? 'the town holds' : 'the purse holds'} ${H().coinOf(t, i)}${sym()}.`);
    const taken = inPlay(t);
    const deck = (D.raw.vehicles.vehicles || []).filter((v) => v.mode === 'ship' && !v.campaign && !taken.has(v.id));
    if (!deck.length) return bad(town, t, 'Every ship card is already in play.');
    const card = H().pick(t, deck);
    H().pay(t, i, price);
    h.ship = {
      id: card.id, name: card.name, cardCode: card.cardCode,
      hull: card.hull, hullBox: card.hull, pace: card.start.pace, cargoKg: card.cargoCapacity, quirk: card.quirk || '',
      hold: {}, lies: h.port ? { kind: 'port', id: h.port } : { kind: 'place', id: h.at },
    };
    say(town, t, `${h.name} buys a ship at ${where} for ${price}${sym()}: ${card.name} (${card.cardCode}), H${card.hull} P${card.start.pace}, a hold of ${Math.round(card.cargoCapacity / 1000)} t. ${card.quirk || ''}`.trim(), 'good');
    gap(i, 'voyage-card', `Which vehicle card a bought ship is is Open (Law 14.5.3); the twin followed its interim and drew until a ship turned up.`);
    return true;
  }

  /** A building standing where the hero is: their own town, another seat's at the same place, the free town there, or a far port. */
  function standsHere(t, i, id) {
    const s = t.seats[i], h = s.hero;
    if (h.port) return portHas(t, h.port, id);
    if (!h.at || h.road) return false;
    return t.seats.some((x) => x.place === h.at && E.ownedBuilding(x.town, id)) || !!(t.free && t.free[h.at] && t.free[h.at].buildings.some((b) => b.id === id));
  }

  /**
   * Law 14.5.2A, Passage (P-69): at a settlement with a harbour, or a dock on the
   * sea, a hero buys passage on a merchantman to any harbour a ship could sail
   * to, at the mode's passage fare a round of the voyage, paid before she sails.
   * She sails as a ship with no card, at the mode's pace, carries the hero and
   * their pack, and is gone when she arrives. "On the sea" is read off the Atlas:
   * a dock that no course by sea leaves from is on a river or a lake.
   */
  function passage(t, i, a, gap) {
    const s = t.seats[i], h = s.hero, town = s.town, mode = shipMode();
    if (h.ship) return bad(town, t, `${h.name} has ${h.ship.name}; sail her ("hero sail").`);
    if (h.road) return bad(town, t, 'Passage is bought at a harbour or a dock, not on the road.');
    const here = hereOf(h);
    if (!here) return bad(town, t, `${h.name} is not at a settlement.`);
    if (!standsHere(t, i, mode.requires) && !standsHere(t, i, 'dock')) return bad(town, t, `There is no ${mode.requires} and no dock at ${here.name}; passage is bought where one stands (Law 14.5.2A).`);
    if (h.walked === t.round) return bad(town, t, `${h.name} has made today's leg already (Law 8.4.1).`);
    const to = destOf(a.to);
    if (!to) return bad(town, t, `Passage where? An Atlas port (${atlas().map.settlements.map((p) => p.id).join(', ')}) or a place (${D.raw.places.places.map((p) => p.id).join(', ')}).`);
    const p = (to.col === here.col && to.row === here.row) ? null : plan(here, to);
    if (!p) return bad(town, t, `No merchantman sails from ${here.name} to ${to.name}: no course by sea joins them on the Atlas.`);
    const fare = mode.passagePerRound * p.rounds;
    if (H().coinOf(t, i) < fare) return bad(town, t, `Passage to ${to.name} is ${mode.passagePerRound}${sym()} a round for ${p.rounds} rounds, ${fare}${sym()}, and ${H().home(t, i) ? 'the town holds' : 'the purse holds'} ${H().coinOf(t, i)}${sym()}.`);
    H().pay(t, i, fare);
    const sea = D.raw.travel.modes.list.find((m) => m.id === 'ship');
    h.ship = { passage: true, id: null, name: 'a merchantman', cardCode: null, hull: null, hullBox: null, pace: sea.pace, cargoKg: 0, quirk: '', hold: {}, lies: { kind: here.kind, id: here.id } };
    say(town, t, `${h.name} buys passage at ${here.name} on a merchantman for ${to.name}: ${fare}${sym()}, paid before she sails (Law 14.5.2A).`, 'good');
    return setCourse(t, i, a, gap);
  }

  /** Kilograms in the hold. */
  const holdKg = (ship) => Object.entries(ship.hold).reduce((n, [id, q]) => n + ((D.byId.commodity.get(id) || {}).massKg || 0) * q, 0);

  /** At home, with the ship lying there: goods between the stockpile and the hold (Law 14.5.4.2). */
  function stow(t, i, a) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (!h.ship) return bad(town, t, `${h.name} has no ship.`);
    if (!H().home(t, i) || !sameSpot(h.ship.lies, { kind: 'place', id: s.place })) return bad(town, t, 'Goods go aboard and ashore in your own town, with the ship lying there; at a far port the hold trades with the market.');
    const c = D.byId.commodity.get(a.id), qty = Math.max(1, Math.floor(Number(a.qty) || 1));
    if (!c) return bad(town, t, `No such good: ${a.id}.`);
    if (a.do === 'load') {
      if ((town.stock[c.id] || 0) < qty) return bad(town, t, `The stockpile holds ${town.stock[c.id] || 0} ${c.name}.`);
      if (holdKg(h.ship) + c.massKg * qty > h.ship.cargoKg) return bad(town, t, `${h.ship.name}'s hold takes ${Math.round(h.ship.cargoKg)} kg (CG, Law 14.5.1).`);
      town.stock[c.id] -= qty; if (!town.stock[c.id]) delete town.stock[c.id];
      h.ship.hold[c.id] = (h.ship.hold[c.id] || 0) + qty;
    } else {
      if ((h.ship.hold[c.id] || 0) < qty) return bad(town, t, `The hold carries ${h.ship.hold[c.id] || 0} ${c.name}.`);
      h.ship.hold[c.id] -= qty; if (!h.ship.hold[c.id]) delete h.ship.hold[c.id];
      town.stock[c.id] = (town.stock[c.id] || 0) + qty;
    }
    return say(town, t, `${qty} ${c.name} ${a.do === 'load' ? 'aboard' : 'ashore'}; the hold carries ${list(h.ship.hold)}.`);
  }
  const list = (o) => Object.entries(o).map(([k, n]) => `${n} ${D.name('commodity', k)}`).join(', ') || 'nothing';

  /* ------------------------------------------------------------ the course */

  /** The cheapest course between two spots, on the Atlas's own rule (docs/js/atlas.js). */
  function plan(from, to) {
    const at = atlas();
    const v = at.A.voyage({ col: from.col, row: from.row }, { col: to.col, row: to.row });
    if (!v) return null;
    /* the cost of each step, so a night can sail as far as its rounds pay for */
    const steps = [];
    for (let k = 1; k < v.hexes.length; k++) {
      const a = v.hexes[k - 1], b = v.hexes[k];
      const dir = at.A.neighbours(a[0], a[1]).find((n) => n.col === b[0] && n.row === b[1]).dir;
      steps.push(at.A.stepCost(a[0], a[1], dir));
    }
    return { hexes: v.hexes, steps, cost: v.cost, rounds: v.rounds };
  }

  /**
   * Where a ship could sail from a spot, nearest first: every port of the Atlas,
   * and the table's own places, each with its course (plan()). The spot's own hex
   * is left out - a ship goes there by road. `from` is a destination record or a
   * bare { col, row }.
   */
  function destinations(from) {
    const at = atlas();
    if (!at || !from) return [];
    const out = [], seen = new Set();
    const spots = [...(at.map.settlements || []).map((p) => destOf(p.id)), ...D.raw.places.places.map((p) => destOf(p.id))].filter(Boolean);
    for (const d of spots) {
      if (seen.has(`${d.kind}:${d.id}`) || (d.col === from.col && d.row === from.row)) continue;
      seen.add(`${d.kind}:${d.id}`);
      const p = plan(from, d);
      if (p && p.hexes.length > 1) out.push({ ...d, rounds: p.rounds, cost: p.cost, hexes: p.hexes });
    }
    return out.sort((a, b) => a.rounds - b.rounds || a.cost - b.cost);
  }

  /** "hero ports": where the ship could sail from here, nearest first. */
  function ports(t, i) {
    const s = t.seats[i], h = s.hero, town = s.town;
    const from = h.sea ? { col: h.sea.at[0], row: h.sea.at[1] } : hereOf(h);
    if (!from) return bad(town, t, `${h.name} is on the road.`);
    const out = destinations(from).filter((d) => d.kind === 'port').map((d) => `${d.id} ${d.rounds}`);
    return say(town, t, `From here, in rounds on the example wind (P-66): ${out.join(', ')}.`);
  }

  /**
   * "hero sail <to>": set the course by day (design note 17). The hero goes
   * aboard where the ship lies; she sails tonight and every night after until she
   * makes her port. A course to the hex she is in goes nowhere.
   */
  function setCourse(t, i, a, gap) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (!h.ship) return bad(town, t, `${h.name} has no ship; "hero buy-ship" where a harbour stands.`);
    const here = hereOf(h);
    if (!here || !sameSpot(here, h.ship.lies)) return bad(town, t, `${h.ship.name} lies at ${spotName(t, h.ship.lies)}; go aboard there.`);
    if (h.walked === t.round) return bad(town, t, `${h.name} has made today's leg already (Law 8.4.1).`);
    if (h.drunk) return bad(town, t, `${h.name} is drunk and goes nowhere today (Law 16.6.1.3).`);
    const to = destOf(a.to);
    if (!to) return bad(town, t, `Sail where? An Atlas port (${atlas().map.settlements.map((p) => p.id).join(', ')}) or a place (${D.raw.places.places.map((p) => p.id).join(', ')}).`);
    if (to.col === here.col && to.row === here.row) return bad(town, t, `${to.name} is in the same hex of the Atlas as ${here.name}: a ship goes there by road, not across the Atlas.`);
    const p = plan(here, to);
    if (!p) return bad(town, t, `No course by sea joins ${here.name} and ${to.name} on the Atlas.`);
    /* A hero setting out from home takes nothing but the purse: what the town keeps stays (Law 3.2.4.1). */
    h.sea = { from: { kind: here.kind, id: here.id, name: here.name }, to: { kind: to.kind, id: to.id, name: to.name }, hexes: p.hexes, steps: p.steps, next: 0, made: 0, spent: 0, at: p.hexes[0], rounds: p.rounds, cost: p.cost, set: t.round };
    h.at = null; h.port = null; h.ship.lies = null; h.walked = t.round;
    say(town, t, `${h.name} sets a course in ${h.ship.name} for ${to.name}: ${p.hexes.length - 1} hexes of the Atlas, about ${p.rounds} round${p.rounds === 1 ? '' : 's'} on the example wind rule (not yet a rule: P-66). She sails tonight.`, 'good');
    gap(i, 'voyage-wind', 'A ship\'s step on the Atlas costs what the example wind rule says (data/earth/winds.json exampleRule, "an example, not a rule"); Law 8.4.4 prints a ship\'s cost by ground and no chapter prints a wind for one (R-130, P-66).');
    if (here.kind === 'place') gap(i, 'voyage-north', `${here.name} stands in Atlas hex ${here.col},${here.row}, which is land at the Atlas's scale; the nearest sea is to the north, so a ship leaves the Mediterranean that way (R-132).`);
    return true;
  }

  function spotName(t, spot) {
    if (!spot) return 'sea';
    return spot.kind === 'port' ? (portOf(spot.id) || {}).name || spot.id : (placeOf(spot.id) || {}).name || spot.id;
  }

  /* ------------------------------------------------------------ the night */

  /** Every ship at sea makes her leg, and every far port's market is rolled. */
  function night(t, gap) {
    if (!atlas()) return;
    t.seats.forEach((s, i) => { if (s.hero && s.hero.sea && !s.quiet) sail(t, i, gap); });
    for (const p of Object.values(t.ports || {})) {
      const roller = { market: p.market, rng: () => H().unit(t), stock: {}, log: [], round: t.round };
      E.rollMarket(roller);
      E.ageMarket(p.market);
    }
  }

  /** A pseudo-route for the event cards' holds, which ask about a route's ground. */
  const seaRoute = (code) => ({ id: 'atlas', between: [], ground: [code, code, code] });

  /** Is an Atlas hex [col, row] within reach of seat i's own lit lamp (buildings.json lighthouse `light`)? `dawn` counts the Events phase after the night it was lit. */
  function nearLight(t, i, [c, r], dawn) {
    const L = global.TableEvents.lightOf(), s = t.seats[i], home = hexOfPlace(s.place);
    if (!L || !home || !E.lampLit(s.town, dawn)) return false;
    const key = (a, b) => `${a},${b}`, seen = new Set([key(home.col, home.row)]);
    let ring = [[home.col, home.row]];
    for (let k = 0; k < L.hexes && !seen.has(key(c, r)); k++) {
      const next = [];
      for (const [x, y] of ring) for (const n of atlas().A.neighbours(x, y)) if (!seen.has(key(n.col, n.row))) { seen.add(key(n.col, n.row)); next.push([n.col, n.row]); }
      ring = next;
    }
    return seen.has(key(c, r));
  }

  function sail(t, i, gap) {
    const s = t.seats[i], h = s.hero, town = s.town, v = h.sea, at = atlas(), TE = global.TableEvents;
    const code = groundOf(h).code;
    /* Law 9.7.3: upkeep, each round the vehicle is in use. */
    const up = h.ship.passage ? 0 : shipMode().upkeep || 0;   // a passage was paid before she sailed (Law 14.5.2A)
    if (up) {
      const paid = Math.min(up, h.purse);
      h.purse -= paid;
      if (paid < up) gap(i, 'voyage-upkeep', `${h.ship.name}'s upkeep is ${up}${sym()} a round (Law 9.7.3) and the purse held ${paid}${sym()}; Book I does not say what an unpaid crew does, so she sails on (R-137).`);
    }
    /* Pirates who hailed her and were not answered by day get the hero's standing answer (docs/js/pirates.js). */
    if (h.hail && global.Pirates) global.Pirates.night(t, i, gap);
    if (!h.sea) return;
    /* A ship whose hero is in a battle lies where it is fought (docs/js/battle.js): she makes no way until it is over. */
    if (h.battle) return say(town, t, `${h.ship.name} lies to while ${h.name} fights the ${h.battle.name}, and makes no way tonight.`, 'bad');
    const stop = TE.stoppedBy(t, 'ship', seaRoute(code));
    if (stop) { say(town, t, `${D.byId.card ? ((D.byId.card.get(stop.from) || {}).name || stop.from) : stop.from}: ${h.ship.name} makes no way tonight (${stop.rounds} more round${stop.rounds === 1 ? '' : 's'}).`, 'bad'); return; }
    /* Root-Snare or Stormcall (docs/js/arcana.js): no way made tonight. */
    const held = global.Arcana && global.Arcana.stuck(t, h, true);
    if (held) return say(town, t, `${h.ship.name} ${held.replace('may not move', 'makes no way')}.`, 'bad');
    /* Fair Wind or Swiftfoot: more of a night's sailing. */
    const pace = TE.paceTonight(t, 'ship', seaRoute(code), i) + (global.Arcana ? global.Arcana.seaBoost(t, h) : 0);
    /* Within reach of the town's own lit lighthouse she sails on through the night: twice the way (Law 8, Night legs). */
    const lit = nearLight(t, i, v.at);
    v.made += at.moves * pace * (lit ? 2 : 1) * (v.slowed && global.Pirates ? global.Pirates.pace(t, i) : 1);
    if (lit) say(town, t, `The lighthouse is lit: ${h.ship.name} sails on through the night.`, 'good');
    const start = v.next;
    while (v.next < v.steps.length && v.spent + v.steps[v.next] <= v.made + 1e-9) { v.spent += v.steps[v.next]; v.next += 1; }
    v.at = v.hexes[v.next];
    const went = v.next - start;
    const w = at.A.windAt(v.at[0], v.at[1]);
    const wind = w ? `the wind ${compass(w.bearing)}-going at ${Math.round(w.speed)} m/s${w.belt ? `, ${w.belt}` : ''}` : 'a calm';
    if (v.next >= v.steps.length) return arrive(t, i, gap, went);
    const left = roundsLeft(v);
    say(town, t, `${h.ship.name} ${went ? `sails ${went} hex${went === 1 ? '' : 'es'} of the Atlas` : 'beats against the wind and makes no new hex'}${pace < 1 ? ', slowed' : ''} - ${wind} - ${v.steps.length - v.next} to go to ${v.to.name}, about ${left} round${left === 1 ? '' : 's'} (example wind rule, P-66).`, 'good');
    /* Law 14.5.4.3, 11.1.1: a roll where the leg ends. A ship that made no new hex made no leg's end. */
    if (went) discoverAtSea(t, i, gap);
  }
  /** Rounds still to sail on a course: what is left of its cost, at the Atlas's move a round (example wind rule, P-66). */
  function roundsLeft(v) {
    return Math.max(1, Math.ceil((v.cost - v.made) / atlas().moves - 1e-9));
  }
  const compass = (b) => ['north', 'north-east', 'east', 'south-east', 'south', 'south-west', 'west', 'north-west'][Math.round((((b % 360) + 360) % 360) / 45) % 8];

  function arrive(t, i, gap, went) {
    const s = t.seats[i], h = s.hero, town = s.town, v = h.sea;
    h.sea = null;
    /* Law 14.5.2A: the merchantman carries the hero there and is gone. */
    if (h.ship.passage) {
      say(town, t, `The merchantman makes ${v.to.name}${went ? ` after ${went} more hex${went === 1 ? '' : 'es'}` : ''}, sets ${h.name} ashore, and is gone.`, 'good');
      h.ship = null;
      if (v.to.kind === 'port') { portTown(t, v.to.id); h.port = v.to.id; return true; }
      h.at = v.to.id;
      return H().landed(t, i);
    }
    if (v.to.kind === 'port') {
      const p = portTown(t, v.to.id);
      h.port = v.to.id; h.ship.lies = { kind: 'port', id: v.to.id };
      say(town, t, `${h.ship.name} makes ${p.name}${went ? ` after ${went} more hex${went === 1 ? '' : 'es'}` : ''}. The quay's market is open to ${h.name} ("hero sell", "hero buy": the hold, and the pack).`, 'good');
      gap(i, 'voyage-berth', `The berth is paid once, when a ship arrives (Law 9.5A.2), and is printed on a harbour's port card; ${p.name} is a port of the Atlas and has no card (data/ports.json is the Mediterranean board's), so no berth is charged (R-134).`);
      return true;
    }
    h.at = v.to.id; h.ship.lies = { kind: 'place', id: v.to.id };
    say(town, t, `${h.ship.name} makes ${v.to.name}.`, 'good');
    return H().landed(t, i);
  }

  /* ------------------------------------------------------------ the sea answers */

  const lairAtSea = (t, c, r) => (t.lairs || []).find((x) => x.atlas && x.atlas[0] === c && x.atlas[1] === r) || null;

  /** The roll where a ship's leg ends (Law 14.5.4.3, 11.1.1): the table for the hex's water, on the hero's dice. */
  function discoverAtSea(t, i, gap) {
    const s = t.seats[i], h = s.hero, town = s.town, v = h.sea, [c, r] = v.at, g = groundOf(h), Hr = H();
    const where = `at sea in Atlas hex ${c},${r}`;
    const lair = lairAtSea(t, c, r);
    /* Law 12.1.3: a befriended monster guards its water for its friend; one already in a fight is busy. */
    if (lair && lair.friend === i) return say(town, t, `${h.ship.name}'s leg ends ${where}, where the ${lair.name} ${h.name} befriended keeps guard and lets her by.`, 'good');
    if (lair && lair.battle !== undefined) return say(town, t, `${h.ship.name}'s leg ends ${where}, where the ${lair.name} is already in a fight.`, 'bad');
    if (lair) {
      say(town, t, `${h.ship.name}'s leg ends ${where}, on a lair: ${lair.name}.`, 'bad');
      const m = lair.monster ? D.raw.monsters.monsters.find((x) => x.id === lair.monster) : null;
      /* Law 12.2.7: it waits at the health it has (R-158). */
      return Hr.meet(t, i, { card: m, name: lair.name, strength: lair.strength, armour: m ? m.armour || 0 : 0, pace: m ? m.pace : lair.pace, health: m ? m.health : null, wounds: 0, lair }, gap, false, seaSite(t, i, gap));
    }
    const table = (D.raw.discovery.tables || []).find((x) => x.code === g.code);
    if (!table) return gap(i, 'voyage-discovery-table', `No discovery table is read by ${g.terrain} on the Atlas.`);
    const n = Hr.roll(t, Hr.dieFaces());
    let result = (table.entries.find((e) => { const [a, b] = String(e.roll).split('-').map(Number); return n >= a && n <= (b || a); }) || {}).result || 'nothing';
    /* Law 11.1.5: the monster band, moved by what is in force; out at sea there is no settlement near to shrink it. */
    const band = global.TableEvents.monsterBand(t, seaRoute(g.code), 1, table);
    if (band) {
      if (n >= band.bottom && n <= band.top && band.bottom <= band.top && n < Hr.dieFaces()) result = 'monster';
      else if (result === 'monster') result = 'nothing';
    }
    say(town, t, `${h.ship.name}'s leg ends ${where}, ${table.name} (rolled ${n}): ${Hr.resultOf(result).name}.`, result === 'nothing' ? 'good' : 'bad');
    /* Law 13.3: Mist Veil, readied, is cast after the roll. */
    if (global.Arcana) result = global.Arcana.veil(t, i, result);
    switch (result) {
      case 'nothing': return true;
      case 'traveller': {
        const deck = t.events && t.events.deck, top = deck && deck.length ? D.byId.card.get(deck[deck.length - 1]) : null;
        return say(town, t, top ? `A passing sail has news: the next card off the event deck is ${top.name}.` : 'A passing sail has nothing worth hearing.');
      }
      case 'monster': {
        const held = new Set((t.lairs || []).map((l) => l.monster).filter(Boolean));
        const deck = D.raw.monsters.monsters.filter((m) => !m.campaign && !m.unique && !held.has(m.id) && (m.terrains || []).includes(g.terrain));   // Law 11.2.5: no unique monster (P-94)
        if (!deck.length) return say(town, t, 'No monster in the deck swims these waters; the sea is quiet.');
        const m = Hr.pick(t, deck);
        return Hr.meet(t, i, { card: m, name: m.name, strength: m.strength, armour: m.armour || 0, pace: m.pace, health: m.health, wounds: 0, lair: null }, gap, false, seaSite(t, i, gap));
      }
      case 'quest-omen':
        if (t.quests && global.Quests) return global.Quests.omen(t, i);
        gap(i, 'hero-omen', 'An omen draws the top of the quest deck (Law 11.2.8), and the table deals no quest deck yet (ADVENTURE.md step 9): the card goes to the bottom unseen.');
        return true;
      /* A black flag (Law 11.2.10, docs/js/pirates.js): only at a table set with pirates. */
      case 'pirates': if (t.pirates && global.Pirates) return global.Pirates.sight(t, i);
      /* falls through: at a table without them they are passed by */
      default:
        gap(i, `hero-${result}`, `${Hr.resultOf(result).name}: Law ${({ hazard: '11.2.9', pirates: '11.2.10', flotsam: '11.2.11' })[result] || '11.2'} prints its numbers only in words, which the twin cannot read, so ${h.ship.name} passes it by (R-123).`);
        return true;
    }
  }

  /** What a meeting at sea needs from the voyage (Heroes.meet's `sea`). */
  function seaSite(t, i, gap) {
    const h = t.seats[i].hero, v = h.sea, at = atlas(), [c, r] = v.at, g = groundOf(h);
    const mode = D.raw.travel.modes.list.find((m) => m.id === 'ship');
    return {
      where: `in Atlas hex ${c},${r}`,
      pace: h.ship.pace,
      cost: mode.hexCost[g.code],
      /* Law 12.1.5.2: withdraw the way you came - one hex back along the course. */
      flee() { if (v.next > 0) { v.next -= 1; v.spent -= v.steps[v.next]; v.made = Math.min(v.made, v.spent); v.at = v.hexes[v.next]; } },
      lair(foe) {
        if (foe.lair) return foe.lair;
        if (!foe.card || lairAtSea(t, c, r)) return null;
        const lair = { id: `${foe.card.id}-${t.round}-${i}`, name: foe.name, strength: foe.strength, armour: foe.armour, pace: foe.pace, monster: foe.card.id, route: null, hex: null, atlas: [c, r], place: null, from: h.name, health: foe.health };
        (t.lairs = t.lairs || []).push(lair);
        return lair;
      },
      wound(n) {
        /* A merchantman has no card and so no hull track (Law 14.5.2A): the wound is the hero's (R-163). */
        if (h.ship.passage) {
          gap(i, 'voyage-passage-fight', 'A merchantman "sails as a ship with no card" (Law 14.5.2A), so she has no H track for a wound to walk down; the twin gives the wound to the hero aboard (R-163).');
          h.health -= n;
          say(t.seats[i].town, t, `${h.name} takes ${n} on the merchantman's deck, health ${h.health}.`, 'bad');
          return;
        }
        gap(i, 'voyage-fight', `A wound in a fight at sea walks the hull down (Law 14.5.4.4); Book I does not say whether the hero aboard is hurt too, or what strength a ship fights at, so the hero fights and the hull takes the wound (R-136).`);
        h.ship.hull = Math.max(0, h.ship.hull - n);
        say(t.seats[i].town, t, `${h.ship.name}'s hull: ${h.ship.hull} of ${h.ship.hullBox}.`, 'bad');
        if (!h.ship.hull) wreck(t, i);
      },
    };
  }

  /**
   * Law 14.5.4.5: at 0 hull she is wrecked, and spills her cargo on the hex. What
   * becomes of whoever was aboard Book I does not say (R-135); the twin carries
   * the hero ashore the way a fallen figure is carried (Law 14.3.1): to the nearest
   * settlement, everything carried lost on the way but a dirk.
   */
  function wreck(t, i) {
    const s = t.seats[i], h = s.hero, town = s.town, v = h.sea;
    if (!v) return;
    const [c, r] = v.at;
    (t.wrecks = t.wrecks || []).push({ atlas: [c, r], hold: { ...h.ship.hold }, ship: h.ship.name, round: t.round });
    say(town, t, `${h.ship.name} is wrecked in Atlas hex ${c},${r}; ${list(h.ship.hold)} spills on the hex, salvage to whoever reaches it first (Law 14.5.4.5).`, 'bad');
    const near = nearest(c, r);
    h.ship = null; h.sea = null;
    const kept = h.kit.filter((k) => k.id === 'dagger');
    const lost = [...h.kit.filter((k) => k.id !== 'dagger').map((k) => H().itemOf(k.id).name), h.purse ? `${h.purse}${sym()}` : '', ...Object.entries(h.pack).map(([k, n]) => `${n} ${D.name('commodity', k)}`)].filter(Boolean);
    h.kit = kept; h.purse = 0; h.pack = {};
    if (near.kind === 'port') { h.port = near.id; portTown(t, near.id); } else h.at = near.id;
    say(town, t, `${h.name} is carried ashore at ${near.name}${lost.length ? `, losing ${lost.join(', ')}` : ''}.`, 'bad');
    town.onGap && town.onGap('voyage-wreck', `Book I wrecks a ship at 0 hull and spills her cargo (Law 14.5.4.5) and says nothing of who was aboard; the twin carried ${h.name} to the nearest settlement as a fallen figure is carried (Law 14.3.1) - R-135.`);
    if (near.kind === 'place' && near.id === s.place) H().landed(t, i);
  }

  /** The settlement nearest an Atlas hex, by hexes: a port, or the hex the table's places stand in. */
  function nearest(c0, r0) {
    const at = atlas(), A = at.A;
    const spots = [];
    for (const p of at.map.settlements || []) spots.push({ kind: 'port', id: p.id, name: p.name, col: p.col, row: p.row });
    for (const p of D.raw.places.places) { const hx = hexOfPlace(p.id); if (hx) spots.push({ kind: 'place', id: p.id, name: p.name, col: hx.col, row: hx.row }); }
    const seen = new Set([`${c0},${r0}`]);
    let ring = [[c0, r0]];
    while (ring.length) {
      const hit = spots.find((sp) => ring.some(([c, r]) => sp.col === c && sp.row === r));
      if (hit) return hit;
      const next = [];
      for (const [c, r] of ring) for (const n of A.neighbours(c, r)) { const k = `${n.col},${n.row}`; if (!seen.has(k)) { seen.add(k); next.push([n.col, n.row]); } }
      ring = next;
    }
    return spots[0];
  }

  /** A hero who falls aboard or at a far port stays there: the ship carries them on, or they lie where they landed (R-112). */
  function fallAboard(t, i, gap) {
    const s = t.seats[i], h = s.hero;
    h.health = 0; h.fallen = true;
    say(s.town, t, `${h.name} falls, ${h.sea ? `and lies below in ${h.ship.name} as she sails on` : `and lies at ${portTown(t, h.port).name}`}.`, 'bad');
    gap(i, 'hero-no-aid', `${h.name} is down ${h.sea ? 'at sea' : 'at a far port'}, where there is no medical aid, and Book I has them stay "until healed to half" (Law 14.3.1, 8.6.2) - R-112.`);
  }

  /* ------------------------------------------------------------ the events */

  /**
   * A card that takes cargo "afloat" or "at sea" (Storms at Sea, Piracy, Black
   * Sails) reaches a hero's ship at sea the way it reaches a trader's pack
   * (docs/js/tableevents.js cargo): a fraction rounds up, highest value first.
   */
  function cargo(t, card, fx) {
    if (fx.modes && !fx.modes.includes('ship')) return;
    const L = global.TableEvents.lightOf();
    t.seats.forEach((s, i) => {
      const h = s.hero;
      if (s.quiet || !h || !h.sea || !h.ship) return;
      if (L && L.spares.includes(card.id) && Object.keys(h.ship.hold).length && nearLight(t, i, h.sea.at, true)) { s.town.log.push({ round: t.round, kind: 'good', text: `${card.name}: ${h.ship.name} rides it out by the light of your lighthouse, and loses nothing.` }); return; }
      const tokens = Object.entries(h.ship.hold).flatMap(([id, n]) => Array(n).fill(id)).sort((a, b) => ((D.byId.commodity.get(b) || {}).baseValue || 0) - ((D.byId.commodity.get(a) || {}).baseValue || 0));
      if (!tokens.length) return;
      const take = fx.unit === 'tokens' ? Math.min(tokens.length, fx.value) : Math.ceil(tokens.length * fx.value);
      const gone = {};
      for (const id of tokens.slice(0, take)) { gone[id] = (gone[id] || 0) + 1; h.ship.hold[id] -= 1; if (!h.ship.hold[id]) delete h.ship.hold[id]; }
      s.town.log.push({ round: t.round, kind: 'bad', text: `${card.name}: ${list(gone)} ${fx.op === 'steal' ? 'taken from' : 'lost over the side of'} ${h.ship.name}.` });
    });
  }

  /* ------------------------------------------------------------ ashore at a far port */

  function tradeAtPort(t, i, a) {
    const s = t.seats[i], h = s.hero, town = s.town, p = portTown(t, h.port), qty = Math.max(1, Number(a.qty) || 1);
    const c = D.byId.commodity.get(a.id);
    if (!c) return bad(town, t, `No such good: ${a.id}.`);
    /* The hold trades when she lies here; else the pack, on the hero's back. */
    const aboard = h.ship && sameSpot(h.ship.lies, { kind: 'port', id: h.port });
    const stock = aboard ? h.ship.hold : h.pack;
    if (a.do === 'buy') {
      if (aboard && holdKg(h.ship) + c.massKg * qty > h.ship.cargoKg) return bad(town, t, `${h.ship.name}'s hold takes ${Math.round(h.ship.cargoKg)} kg.`);
      if (!aboard && c.massKg * qty > H().burdenLeft(h)) return bad(town, t, `That is ${H().kgText(c.massKg * qty)} and ${h.name} can take on ${H().kgText(Math.max(0, H().burdenLeft(h)))} more.`);
    }
    const proxy = { coin: h.purse, stock, market: p.market, rng: () => H().unit(t), round: t.round, buildings: [{ id: 'market' }], specialists: [], log: [], onGap: town.onGap };
    const ok = E.trade(proxy, a.id, qty, a.do);
    h.purse = proxy.coin;
    for (const l of proxy.log) town.log.push({ ...l, text: `${h.name} at ${p.name}${aboard ? ', from the hold' : ''}: ${l.text}` });
    return ok;
  }

  function fillAtPort(t, i, a) {
    const s = t.seats[i], h = s.hero, town = s.town, p = portTown(t, h.port);
    const card = h.kit.find((k) => (H().itemOf(k.id) || {}).class === 'provision');
    if (!card) return bad(town, t, `${h.name} carries no provision card to fill.`);
    if (!p.buildings.includes('inn') && !p.buildings.includes('market')) return bad(town, t, `There is no inn and no market at ${p.name}.`);
    const it = H().itemOf(card.id), room = it.uses - card.uses, want = Math.min(room, Math.max(1, Number(a.meals) || room));
    if (!want) return bad(town, t, `${it.name} is full.`);
    const per = R.upkeep.food.refill.coinPerMeal, n = Math.min(want, Math.floor(h.purse / per));
    if (!n) return bad(town, t, `A meal is ${per}${sym()} and the purse holds ${h.purse}${sym()}.`);
    h.purse -= n * per; card.uses += n;
    return say(town, t, `${h.name} buys ${n} meal${n === 1 ? '' : 's'} at ${p.name} for ${it.name}, ${n * per}${sym()} (${card.uses} of ${it.uses}).`);
  }

  function drinkAtPort(t, i) {
    const s = t.seats[i], h = s.hero, town = s.town, p = portTown(t, h.port);
    if (!p.buildings.includes('inn')) return bad(town, t, `There is no inn at ${p.name} (Law 8.7.2).`);
    const cup = R.drink.coinPerCup;
    if (h.purse < cup) return bad(town, t, `A cup is ${cup}${sym()}.`);
    h.purse -= cup;
    const next = E.drink({ charisma: h.charisma, wisdom: h.wisdom, wisdomLost: h.wisdomLost, thirst: h.thirst });
    Object.assign(h, { charisma: next.charisma, wisdom: next.wisdom, wisdomLost: next.wisdomLost, thirst: next.thirst, drunk: next.drunk });
    return say(town, t, `${h.name} drinks a cup at ${p.name} (${cup}${sym()}): charisma ${h.charisma}, wisdom ${h.wisdom}${h.drunk ? ' - drunk' : ''}.`);
  }

  /* ------------------------------------------------------------ reading it */

  function whereText(t, i) {
    const h = t.seats[i].hero;
    if (h.sea) return `at sea in ${h.ship.name} for ${h.sea.to.name}, ${h.sea.steps.length - h.sea.next} hex${h.sea.steps.length - h.sea.next === 1 ? '' : 'es'} of the Atlas to go`;
    if (h.port) return `ashore at ${portTown(t, h.port).name}`;
    return '';
  }

  /** The ship as the player board would show it, for a screen or the text harness. */
  function shipText(t, i) {
    const h = t.seats[i].hero, sh = h && h.ship;
    if (!sh) return '';
    if (sh.passage) return `a passenger aboard a merchantman (Law 14.5.2A), ${sh.lies ? `lying at ${spotName(t, sh.lies)}` : 'at sea'}`;
    return `${sh.name} (${sh.cardCode}) H${sh.hull}/${sh.hullBox} P${sh.pace} hold ${list(sh.hold)} (${Math.round(holdKg(sh))}/${sh.cargoKg} kg), ${sh.lies ? `lying at ${spotName(t, sh.lies)}` : 'at sea'}`;
  }

  /**
   * The voyage as a screen shows it, for seat `i`: nothing here decides anything,
   * it reads what the moves above left on the hero. Returns null with no ship.
   *   ship     the ship record (h.ship), and `kg` in her hold
   *   lies     where she lies, as a destination record (null at sea)
   *   aboard   the hero stands where she lies, so a course can be set
   *   stow     goods can go between the town's stockpile and her hold here
   *   sea      at sea: { from, to, hexes, next, at, rounds, left, made, set }
   *   port     ashore at a far port: { id, name, rank, buildings }
   *   wind     the Atlas's wind in her hex { bearing, speed, belt, compass }
   */
  function voyageOf(t, i) {
    const s = t.seats[i], h = s && s.hero;
    if (!h || !h.ship || !atlas()) return null;
    const sh = h.ship, here = hereOf(h);
    const lies = sh.lies ? destOf(sh.lies.id) : null;
    const aboard = !h.sea && !h.road && !!here && sameSpot(here, sh.lies);
    const v = h.sea;
    const hex = v ? v.at : lies ? [lies.col, lies.row] : null;
    const w = hex ? atlas().A.windAt(hex[0], hex[1]) : null;
    return {
      ship: sh, kg: Math.round(holdKg(sh)), lies, aboard,
      stow: aboard && H().home(t, i) && sameSpot(sh.lies, { kind: 'place', id: s.place }),
      sea: v ? { from: v.from, to: v.to, hexes: v.hexes, next: v.next, at: v.at, rounds: v.rounds, left: roundsLeft(v), made: v.next, set: v.set } : null,
      port: h.port ? (({ id, name, rank, buildings }) => ({ id, name, rank, buildings }))(portTown(t, h.port)) : null,
      wind: w ? { ...w, compass: compass(w.bearing) } : null,
    };
  }

  /**
   * The quay's market at the far port a hero is ashore at, as a screen lists it:
   * one row a good, with the engine's own quote (Engine.quote - the price on the
   * ledger and the spread), whether it is seated on the ledger yet, the board's
   * stock and what the hold (or the pack) carries.
   */
  function portMarket(t, i) {
    const h = t.seats[i].hero;
    if (!h || !h.port) return null;
    const p = portTown(t, h.port);
    const aboard = !!h.ship && sameSpot(h.ship.lies, { kind: 'port', id: h.port });
    const carry = aboard ? h.ship.hold : h.pack;
    const state = { market: p.market, buildings: [{ id: 'market' }], specialists: [] };
    /* every good: a good not yet on this ledger is seated by its first trade, which rolls its stock (Engine.trade) */
    const seated = (id) => !p.market.seated || p.market.seated.includes(id);
    const rows = D.commodities.map((c) => c.id).map((id) => ({
      id, name: D.name('commodity', id), stock: p.market.stock[id] || 0, carried: carry[id] || 0, seated: seated(id),
      buy: E.quote(state, id, 1, 'buy'), sell: E.quote(state, id, 1, 'sell'), kg: D.byId.commodity.get(id).massKg,
    })).sort((a, b) => a.name.localeCompare(b.name));
    return { id: p.id, name: p.name, from: aboard ? 'hold' : 'pack', rows, purse: h.purse };
  }

  /**
   * Passage as a screen offers it (docs/js/atlassheet.js): where the hero stands,
   * whether a harbour or a dock stands there, and every port a merchantman could
   * carry them to with its fare - the mode's passage fare a round of the voyage
   * (Law 14.5.2A). A reader only: "hero passage" is still Table.act's to allow.
   */
  function passageFrom(t, i) {
    const h = t.seats[i] && t.seats[i].hero;
    if (!h || h.ship || h.road || h.sea || !atlas()) return null;
    const here = hereOf(h);
    if (!here) return null;
    const mode = shipMode();
    const where = standsHere(t, i, mode.requires) ? mode.requires : standsHere(t, i, 'dock') ? 'dock' : null;
    const dests = where ? destinations(here).map((d) => ({ ...d, fare: mode.passagePerRound * d.rounds })) : [];
    return { here, where, perRound: mode.passagePerRound, coin: H().coinOf(t, i), dests, walked: h.walked === t.round };
  }

  global.Voyages = { passageFrom, act, night, seaSite, groundOf, cargo, whereText, shipText, fallAboard, plan, destOf, hexOfPlace, portOf, atlas, destinations, voyageOf, portMarket, roundsLeft, VERBS };
})(typeof window !== 'undefined' ? window : globalThis);
