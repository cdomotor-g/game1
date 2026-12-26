/*
 * game1 botany - the plant cards played (P-119, PROPOSED: switched off until the
 * designer says yes). Four things to do with a plant, and no number of its own:
 * every figure is `play` in the plant cards' data, every plant data/flora.json's.
 *
 *   find   walk up to a plant and pick its card (the 3D page), or look round for one
 *          off the region's pile (a table with no screen). An hour, once a round.
 *   use    once a round turn one card sideways and do its USE. You keep the card.
 *   plant  a tree or a shrub you have found, on grassland by your town: hours and water.
 *          In its own climate it grows; in the wrong one it dies; a WILD one away from
 *          its home brings a weed a night until your ground is pulled clean.
 *   name   three clues, hardest first: a gold leaf on the card and nothing else.
 *
 * A seat's plants are `seat.botany`: { found, leaf, looked, at, used, sets, planted }.
 * Moves (Table.act, kind 'plant'):
 *   { do: 'find', id, leaf }   { do: 'look' }   { do: 'use', id, on }   { do: 'plant', id }
 *
 * What a USE does is read off the card's `effect`, a closed list of words (DO, below, and
 * `boon` for the ones that wait for a job, a sale or a walk later in the same day). The engine
 * and the hero ask `Botany.boon`; a table set without plants never has one.
 *
 * No die is thrown: a pile's order is fixed by the game's seed, so nothing else in a game
 * moves and it replays the same. No DOM. Read by table.js, engine.js, hero.js, the 3D page
 * (docs/js/herbarium.js) and tools/check-botany.mjs.
 */
(function (global) {
  'use strict';

  const D = global.GameData, R = D.rules, sym = () => R.currency.symbol;
  const deck = () => D.raw.plantcards || global.PlantCards || null;
  const P = () => deck().play;
  const species = (id) => D.raw.flora.species.find((x) => x.id === id) || null;
  let ofDeck = null, cards = null;
  const cardOf = (id) => { if (ofDeck !== deck()) { ofDeck = deck(); cards = new Map(((ofDeck || {}).cards || []).map((c) => [c.id, c])); } return cards.get(id) || null; };

  /** Whether a new game is set with the plant cards: components.json world.botany.live, or ?botany=on|off for one screen. */
  function on(world) {
    const q = /[?&]botany=(on|off)\b/.exec((global.location && global.location.search) || '');
    return !!deck() && !!(world && world.botany) && (q ? q[1] === 'on' : !!world.botany.live);
  }

  function hash01(...parts) {
    let h = 2166136261 >>> 0; const s = parts.join('|');
    for (let k = 0; k < s.length; k++) { h ^= s.charCodeAt(k); h = Math.imul(h, 16777619) >>> 0; }
    h ^= h >>> 15; h = Math.imul(h, 0x2c1b3c6d) >>> 0; h ^= h >>> 12; h = Math.imul(h, 0x297a2d39) >>> 0; h ^= h >>> 15;
    return (h >>> 0) / 4294967296;
  }

  const bag = (seat) => (seat.botany = seat.botany || { found: [], leaf: [], looked: {}, at: 0, used: null, sets: [], planted: [] });
  const say = (town, t, text, kind = 'good') => { town.log.push({ round: t.round, kind, text }); return kind !== 'bad'; };
  /** Where a plant is at home: the parts of the world it grows in that nobody carried it to. */
  const homes = (sp) => sp.realms.filter((r) => !(sp.introduced || []).includes(r));
  const realmName = (id) => (D.raw.flora.realms.find((r) => r.id === id) || { name: id }).name;
  const zoneName = (id) => (D.raw.flora.zones.find((z) => z.id === id) || { name: id }).name;

  /** The place a seat's hero can look round: where they stand, the near end of the road they walk, or the town. */
  const placeOf = (t, i) => { const s = t.seats[i], h = s.hero; return (h && (h.at || (h.road && h.road.from))) || s.place; };
  function whereIs(place) {
    const p = D.raw.places.places.find((x) => x.id === place) || {}, e = p.earth || {};
    const lat = e.lat === undefined ? null : e.lat, lon = e.lon === undefined ? null : e.lon;
    return { lat, lon, realm: global.Flora ? global.Flora.realmAt(lat, lon) : 'palearctic', zone: global.Engine.zoneAt(lat) };
  }
  /** Whether a plant can be met at a place: it grows in that part of the world, in that climate or a mountain's colder one. */
  function growsAt(sp, place) {
    const w = whereIs(place), zones = D.raw.flora.zones, k = zones.findIndex((z) => z.id === w.zone);
    return sp.realms.includes(w.realm) && sp.zones.some((z) => zones.findIndex((x) => x.id === z) >= k);
  }

  /** The same, at the level a town stands: its own climate and no mountain's. */
  const growsLow = (sp, place) => { const w = whereIs(place); return sp.realms.includes(w.realm) && sp.zones.includes(w.zone); };

  /* -------------------------------------------------------------- find */

  const lookedToday = (t, i) => bag(t.seats[i]).at === t.round;
  function findWhy(t, i, id) {
    const s = t.seats[i], b = bag(s), sp = species(id);
    if (!sp || !cardOf(id)) return 'There is no card for that plant.';
    if (b.found.includes(id)) return `You have the ${sp.name.toLowerCase()} already.`;
    if (!growsAt(sp, placeOf(t, i))) return `${sp.name} does not grow here.`;
    if (lookedToday(t, i)) return 'You have picked a plant card today. Pick another tomorrow.';
    if (global.Engine.remainingEffort(s.town) < P().findHours) return `It takes ${P().findHours} hour, and today's hours are spent.`;
    return null;
  }
  /** The card comes into the hand, and a set of one region scores, once for each region. */
  function take(t, i, id, leaf) {
    const s = t.seats[i], b = bag(s), sp = species(id), town = s.town;
    town.effortSpent += P().findHours;
    b.at = t.round; b.found.push(id); if (leaf) b.leaf.push(id);
    say(town, t, `Found the ${sp.name.toLowerCase()}${leaf ? ', and named it: a gold leaf on its card' : ''}.`);
    for (const r of homes(sp)) {
      if (b.sets.includes(r)) continue;
      const n = b.found.filter((x) => homes(species(x)).includes(r)).length;
      if (n >= P().setOf) { b.sets.push(r); global.Engine.addPoints(town, P().setPoints, 'renown', `${P().setOf} plants of ${realmName(r)} found`); say(town, t, `${P().setOf} plants of ${realmName(r)}: ${P().setPoints} points.`); }
    }
    return true;
  }
  /** The part of the world a card is sorted under in the box: the first it is at home in. */
  const pileOf = (sp) => homes(sp)[0];
  /** Look round with no screen: turn over the region's pile until a plant suits this climate and nobody has its card. */
  function look(t, i) {
    const s = t.seats[i], b = bag(s), place = placeOf(t, i), at = s.hero && s.hero.road ? `${s.hero.road.route}:${s.hero.road.hex}` : place;
    const hexes = at === place ? Math.max(1, ((D.raw.places.places.find((p) => p.id === place) || {}).ground || s.town).terrain.length) : 1;
    if (lookedToday(t, i)) return say(s.town, t, 'You have looked round today. Look again tomorrow.', 'bad');
    if ((b.looked[at] || 0) >= hexes) return say(s.town, t, 'You have looked round every hex here. Walk on, and look somewhere new.', 'bad');
    if (global.Engine.remainingEffort(s.town) < P().findHours) return say(s.town, t, `Looking round takes ${P().findHours} hour, and today's hours are spent.`, 'bad');
    const w = whereIs(place), held = new Set(t.seats.flatMap((x) => bag(x).found));
    const pile = D.raw.flora.species.filter((sp) => cardOf(sp.id) && pileOf(sp) === w.realm && !held.has(sp.id)).sort((a, z) => hash01(t.seed, 'plants', a.id) - hash01(t.seed, 'plants', z.id));
    const sp = pile.find((x) => growsLow(x, place));
    b.looked[at] = (b.looked[at] || 0) + 1;
    if (!sp) { b.at = t.round; s.town.effortSpent += P().findHours; return say(s.town, t, `Looked round, and met no plant that is new here.`, ''); }
    return take(t, i, sp.id, false);
  }

  /* --------------------------------------------------------------- use */

  /** An effect's words, taken apart. The list is closed: tools/check-botany.mjs fails a card that says anything else. */
  function read(effect) {
    let m;
    if ((m = /^(build|hunger|thirst|unrest) (\d+)$/.exec(effect))) return { do: m[1], n: +m[2] };
    if ((m = /^mend (hull|cart|tool) (\d+)$/.exec(effect))) return { do: 'mend', what: m[1], n: +m[2] };
    if ((m = /^take (\d+) (\S+)$/.exec(effect))) return { do: 'take', n: +m[1], good: m[2] };
    if ((m = /^cross (\d+) water hex$/.exec(effect))) return { do: 'boon', cross: +m[1] };
    if ((m = /^pace: first (\S+) hex a round costs (\d+) less$/.exec(effect))) return { do: 'boon', ground: m[1], less: +m[2] };
    if ((m = /^sell (\S+) \+(\d+)$/.exec(effect))) return { do: 'boon', sell: m[1], coin: +m[2] };
    if ((m = /^job (\S+) \+(\d+) (.+)$/.exec(effect))) return { do: 'boon', job: m[1], more: +m[2], good: goodId(m[3]) };
    if ((m = /^job (\S+) needs (\d+) less (.+)$/.exec(effect))) return { do: 'boon', job: m[1], less: +m[2], good: m[3] === 'fuel' ? 'fuel' : goodId(m[3]) };
    return null;
  }
  /** A good as a card names it (a log, copper ore), as the data does. */
  function goodId(word) {
    const w = word.replace(/ /g, '-'), has = (id) => D.byId.commodity.has(id);
    return [w, `${w}s`, w.replace(/s$/, '')].find(has) || null;
  }
  const usedToday = (t, i) => { const u = bag(t.seats[i]).used; return !!u && u.round === t.round; };

  const DO = {
    unrest({ town, n }) { const held = (town.thralls || []).reduce((a, x) => a + x.unrest, 0); if (town.unrest <= held) return 'Your town has no unrest to ease.'; town.unrest = Math.max(held, town.unrest - n); return [`unrest is ${town.unrest}`]; },
    hunger({ h, n }) { if (!h) return 'There is no hero to feed.'; if (!(h.hunger > 0)) return `${h.name} is not hungry.`; h.hunger = Math.max(0, h.hunger - n); return [`${h.name}'s hunger is ${h.hunger}`]; },
    thirst({ h, n }) { if (!h) return 'There is no hero to give a drink.'; if (!(h.thirst > 0)) return `${h.name} is not thirsty.`; h.thirst = Math.max(0, h.thirst - n); return [`${h.name}'s thirst is ${h.thirst}`]; },
    take({ town, n, good }) { global.Engine.give(town, good, n); return [`${n} ${D.name('commodity', good).toLowerCase()} in the stockpile`]; },
    build({ town, n, on }) {
      const x = town.sites.find((s) => s.uid === Number(on)) || town.sites.filter((s) => s.points < s.need).sort((a, b) => (a.need - a.points) - (b.need - b.points))[0];
      if (!x || x.points >= x.need) return 'Nothing is being built.';
      x.points = Math.min(x.need, x.points + n); return [`the ${D.name('building', x.id).toLowerCase()} site stands at ${x.points} of ${x.need}`];
    },
    mend({ town, h, n, what, on }) {
      const ship = what === 'hull' && h && h.ship && h.ship.hull < h.ship.hullBox ? h.ship : null;
      if (ship && on !== 'tool') { ship.hull = Math.min(ship.hullBox, ship.hull + n); return [`${ship.name}'s hull is ${ship.hull} of ${ship.hullBox}`]; }
      const tool = town.tools.find((x) => x.uid === Number(on) && x.wear > 0) || town.tools.filter((x) => x.wear > 0).sort((a, b) => b.wear / b.max - a.wear / a.max)[0];
      if (!tool) return 'Nothing you have is worn.';
      tool.wear = Math.max(0, tool.wear - n); return [`the ${D.name('tool', tool.id).toLowerCase()} is worn ${tool.wear} of ${tool.max}`];
    },
    boon({ t, town, e, card }) { town.boon = { ...e, round: t.round, card: card.id }; return [e.job ? 'ready for the next batch today' : e.sell ? 'ready for your next sale today' : "ready for today's walk"]; },
  };

  function useWhy(t, i, id) {
    const b = bag(t.seats[i]), sp = species(id);
    if (!sp || !b.found.includes(id)) return 'You have not found that plant yet.';
    if (usedToday(t, i)) return `You have used ${species(b.used.id).name.toLowerCase()} today. One plant a round.`;
    return null;
  }
  function use(t, i, id, on2) {
    const s = t.seats[i], town = s.town, why = useWhy(t, i, id);
    if (why) return say(town, t, why, 'bad');
    const card = cardOf(id), e = read(card.effect), got = DO[e.do]({ ...e, e, t, town, h: s.hero, on: on2, card });
    if (typeof got === 'string') return say(town, t, got, 'bad');
    bag(s).used = { id, round: t.round };
    return say(town, t, `${species(id).name}: ${card.use.replace(/\.$/, '')} (${got[0]}).`);
  }

  /** Today's waiting help in this town that fits `q` ({ job } | { sell } | { walk: true }), or null. */
  function boon(town, q) {
    const b = town.boon;
    if (!b || b.round !== town.round || b.spent) return null;
    if (q.job) return b.job === q.job ? b : null;
    if (q.sell) return b.sell && (b.sell === 'any' || b.sell === q.sell || goodId(b.sell) === q.sell) ? b : null;
    return q.walk && (b.ground || b.cross) ? b : null;
  }
  const spend = (b) => { b.spent = true; return species(b.card).name; };

  /* ------------------------------------------------------------- plant */

  function plantWhy(t, i, id) {
    const s = t.seats[i], b = bag(s), sp = species(id), town = s.town, p = P();
    if (!sp || !b.found.includes(id)) return 'You have not found that plant yet.';
    if (sp.kind === 'weed') return 'Nobody plants a weed.';
    if (b.planted.some((x) => x.id === id && x.alive)) return `Your ${sp.name.toLowerCase()} is growing already.`;
    if (s.hero && global.Heroes && !global.Heroes.home(t, i)) return 'Plant it when you are home.';
    if (!town.terrain.includes('grassland')) return 'There is no grassland by your town to plant on.';
    if (global.Engine.remainingEffort(town) < p.plantHours) return `Planting takes ${p.plantHours} hours.`;
    if ((town.stock.water || 0) < p.plantWater) return `Planting takes ${p.plantWater} water.`;
    return null;
  }
  /** What will come of planting it here: 'grows', or 'dies' in the wrong climate, and whether it will run wild. */
  function fate(t, i, id) {
    const s = t.seats[i], sp = species(id), w = whereIs(s.place);
    const grows = sp.zones.includes(s.town.zone);
    return { grows, zone: s.town.zone, wild: grows && !!(cardOf(id) || {}).wild && !homes(sp).includes(w.realm), realm: w.realm };
  }
  function plant(t, i, id) {
    const s = t.seats[i], town = s.town, why = plantWhy(t, i, id), E = global.Engine;
    if (why) return say(town, t, why, 'bad');
    const sp = species(id), f = fate(t, i, id), b = bag(s);
    town.effortSpent += P().plantHours; E.take(town, 'water', P().plantWater);
    b.planted.push({ id, round: t.round, alive: f.grows, wild: f.wild });
    if (!f.grows) return say(town, t, `The ${sp.name.toLowerCase()} died: it grows in ${sp.zones.map(zoneName).join(' or ')} country, and this is ${zoneName(f.zone)}.`, '');
    if (sp.kind === 'tree') {
      const w = E.plantWood(town, id), two = D.raw.flora.woods.seedTrees;
      say(town, t, w.first ? `${sp.name} planted: a new wood starts, one sapling on your grassland. Plant ${two - 1} more beside it, and the wood will seed itself.` : `${sp.name} planted beside the others in your new wood.`);
    } else if (f.wild) say(town, t, `Planted ${sp.name.toLowerCase()}, and it takes.`);
    else { town.hedges = (town.hedges || 0) + 1; say(town, t, `Planted ${sp.name.toLowerCase()}: a hedge that keeps ${P().shrubKeepsWeeds} weed a round off your ground.`); }
    if (f.wild) { town.runWild = (town.runWild || []).concat(id); say(town, t, `${sp.name} is a long way from home, and it spreads: ${P().wildWeeds} weed a night until you pull your ground clean.`, ''); }
    return true;
  }
  /** What the plants a town put in do to tonight's weeds: fewer for its hedges, more for what has run wild. A ground pulled clean is rid of it. */
  function weedsBy(town) {
    if (!deck()) return 0;
    return (town.runWild || []).length * P().wildWeeds - (town.hedges || 0) * P().shrubKeepsWeeds;
  }

  function act(t, i, a) {
    const town = t.seats[i].town;
    if (!t.botany || !deck()) return say(town, t, 'This game was set without the plant cards.', 'bad');
    if (a.do === 'find') { const why = findWhy(t, i, a.id); return why ? say(town, t, why, 'bad') : take(t, i, a.id, !!a.leaf); }
    if (a.do === 'look') return look(t, i);
    if (a.do === 'use') return use(t, i, a.id, a.on);
    if (a.do === 'plant') return plant(t, i, a.id);
    return say(town, t, `Unknown plant move "${a.do}".`, 'bad');
  }

  /** The three to choose from when a plant is to be named: itself and two others that grow here, in an order the plant fixes. */
  function choices(id, place, n = 3) {
    const me = species(id), near = D.raw.flora.species.filter((x) => x.id !== id && cardOf(x.id));
    const rank = (x) => (x.kind === me.kind ? 0 : 4) + (growsLow(x, place) ? 0 : 2) + hash01(id, x.id);
    return near.sort((a, b) => rank(a) - rank(b)).slice(0, n - 1).concat(me).sort((a, b) => hash01('order', id, a.id) - hash01('order', id, b.id)).map((x) => x.id);
  }

  global.Botany = { on, deck, cardOf, species, bag, homes, realmName, growsAt, whereIs, placeOf, findWhy, look, read, goodId, useWhy, usedToday, boon, spend, plantWhy, fate, weedsBy, act, choices };
})(typeof window !== 'undefined' ? window : globalThis);
