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
  const C = global.Clock;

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
   * What a free town has standing: data/ports.json start.buildingsByRank, the
   * ranks up to and including `rank` added together, and `waterside` likewise
   * by the water. No rule reads more of it than whether there is a market.
   */
  function freeTown(rank, waterside) {
    const st = (D.raw.ports && D.raw.ports.start) || {}, ladder = st.buildingsByRank || {}, ranks = Object.keys(ladder);
    const upTo = ranks.slice(0, Math.max(0, ranks.indexOf(rank)) + 1);
    const ids = [];
    for (const r of upTo) { ids.push(...(ladder[r] || [])); if (waterside) ids.push(...((st.waterside || {})[r] || [])); }
    return { rank, waterside, buildings: ids.map((id, n) => ({ id, uid: `free-${n}` })) };
  }

  /** Whether `place` has a market board to trade with: a seat there built one, or it is a free town that keeps one. */
  function marketAt(t, place) {
    return t.seats.some((x) => x.place === place && E.ownedBuilding(x.town, 'market')) || !!(t.free && t.free[place] && t.free[place].buildings.some((b) => b.id === 'market'));
  }

  /**
   * A new table. `seats` is [{ name, peopleId, place }]; `place` is one of
   * data/places.json and defaults to the first. Every place has a market of its
   * own - its own prices and its own board stock - while the depletion sheet
   * stays one for the whole table. `mode` is 'simultaneous' (the default) or
   * 'turns'. `dayMinutes` overrides the hourglass setting in data/clock.json:
   * how long a day lasts is a setting and no rule reads it.
   */
  /**
   * The places a table holds: every place its seats start at, and every place a
   * road joins to one of those, however many roads away. data/places.json lists
   * real places all round the Mediterranean (P-51); a game at Thermo has no
   * business rolling a market in Seville, and a card's dragon no business on a
   * road in Lebanon. The order is the file's, so a table without far places
   * plays exactly as it did.
   */
  function inPlay(starts) {
    const all = D.raw.places.places, roads = D.raw.places.routes || [], seen = new Set(starts.filter((id) => all.some((p) => p.id === id)));
    for (let grew = true; grew;) {
      grew = false;
      for (const r of roads) if (r.between.some((x) => seen.has(x)) && !r.between.every((x) => seen.has(x))) { r.between.forEach((x) => seen.add(x)); grew = true; }
    }
    return all.filter((p) => seen.has(p.id));
  }
  function newTable(options) {
    const o = options || {};
    const seed = o.seed || Math.floor(Math.random() * 1e9);
    const mode = o.mode || 'simultaneous';
    if (!MODES.includes(mode)) throw new Error(`mode must be one of ${MODES.join(', ')}`);
    const rng = mulberry32(seed);
    const depletion = {};
    /* A campaign (Law 15.2.2, docs/js/campaign.js) deals its own cast, and plays with heroes. */
    const list = o.campaign ? global.Campaigns.seatList(o.campaign, o.seats) : o.seats && o.seats.length ? o.seats : [{ peopleId: 'human' }, { peopleId: 'human' }];
    const places = inPlay(list.map((s) => s.place || D.raw.places.places[0].id));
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
      deals: [],   // how each answered offer ended, for a seat to learn from: {id, from, to, give, get, round, taken}
      holds: [],   // movement blocks and slowings an event card put on the roads
      tolls: [],   // tolls an event card put on a place
      roads: {},   // a route's laid road, one slot a hex, the seat that owns it

      log: [],
      gaps: [],
    };
    for (const pl of places) t.markets[pl.id] = E.newMarket(pl.id, rng, { depletion, seated: true });

    list.forEach((s, i) => {
      const place = s.place || places[0].id;
      if (!t.markets[place]) throw new Error(`no such place: ${place}`);
      const pdef = places.find((x) => x.id === place);
      const town = E.newGame({ peopleId: s.peopleId || 'human', seed, rng, market: t.markets[place], ground: pdef && pdef.ground, earth: pdef && pdef.earth });
      town.place = place;
      town.trader = null;
      town.vehicles = [];
      town.vehicleCards = {};
      town.log.length = 0;
      town.onGap = (kind, text) => gap(t, i, kind, text);
      /* orders: what the town does while its player is away (docs/js/clock.js);
         away: the player has said they are gone; quiet: the safety net has
         stopped the town; idle: days running with no move by its player. */
      t.seats.push({ name: s.name || `Seat ${i + 1}`, peopleId: town.peopleId, place, town, done: false, orders: null, away: false, quiet: false, idle: 0, live: false, ...(s.difficulty ? { difficulty: String(s.difficulty) } : {}), ...(s.computer ? { computer: true } : {}) });
    });

    /* A household table (Addendum I, P-111 and P-112, and R-90): the morning assembly, idle
       hands, a larder set for variety, the forage table's ground modifier and a trader who
       leaves two workers at home. A game kept before it replays as it was. */
    t.household = !!o.household;
    if (t.household) for (const s of t.seats) s.town.household = true;
    /* Every way of carrying (Law 9.7, Addendum I, P-116): roads and rails laid, docks, harbours and depots
       at both ends, fuel, upkeep and the fishing boat. A game kept before it replays as it was. */
    t.transport = !!o.transport;
    if (t.transport) t.rails = {};
    /* Freight at the docks, harbours and depots (Law 9.7, Addendum I, P-117). A game kept before it replays as it was. */
    t.freight = !!o.freight;
    /* Fishing with your own hands (Addendum I, P-118; the `cast` move, and what a river and a lake give). A game kept before it replays as it was, on sea.json catch.before. */
    t.hands = !!o.hands;
    /* The plant cards (docs/js/botany.js, Addendum I, P-119). A game kept before them replays as it was. */
    t.botany = !!o.botany;
    /* The middle castle (docs/js/keep.js, P-121, proposed): only a table set with it has its finds and its five quest cards. */
    if (o.castle) t.castle = true;
    /* A quest card that shuts a monster in a cave (Law 15.1, P-122, docs/js/quests.js) is dealt only at a table set with it: a game kept before it replays as it was. */
    if (o.caveQuests) t.caveQuests = true;
    /* The library's picture books and the quest reading helps with (data/library.json, P-123, proposed; live on the 3D page): they are read in the castle. */
    if (o.books && o.castle) t.books = true;
    /* The ruined castle by the road (docs/js/raven.js, P-128, proposed): its quest is the castle lord's, so it comes only with the castle. */
    if (o.ruin && o.castle) t.ruin = true;
    /* The Labyrinth (docs/js/labyrinth.js, P-120, proposed): its gate beside your own place, its maze dealt from the table's seed. */
    if (o.labyrinth) t.labyrinth = true;
    /* The Minotaur at home in its round chamber (P-125; Law 15.1.7C; docs/js/hero.js mazeView): only a table set with him, so a game kept before him replays as it was. */
    if (o.labyrinth && o.minotaur) t.minotaur = true;
    /* Pirates who hail a ship at sea (docs/js/pirates.js, Law 11.2.10): a table set without them passes them by, so a game kept before them replays as it was. */
    if (o.pirates) t.pirates = true;
    /* People in town with jobs to give (docs/js/townsfolk.js, P-129) and raiders who warn before they come (docs/js/raids.js, P-130), both Law 15.1: a table set without them plays as it did. */
    if (o.townsfolk && (o.heroes || o.campaign) && !o.campaign) t.townsfolk = true;
    if (o.raids && !o.campaign) t.raids = true;
    /* The abandoned castle in the deep woods and its door of gears (docs/js/clockwork.js, P-131, proposed): Barnaby knows of it, so it comes only with the townsfolk. */
    if (o.clockwork && t.townsfolk) t.clockwork = true;
    /* Heroes (docs/js/hero.js), when the table is set with them: a game kept before them replays as it was. */
    t.heroes = !!(o.heroes || o.campaign);
    /* How many character cards there were to deal from (characters.json $heroDeckNote): a game kept before it says nothing, and is dealt off the older deck. */
    if (o.heroDeck) t.heroDeck = o.heroDeck;
    if (t.heroes) global.Heroes.deal(t, list, (seat, kind, text) => gap(t, seat, kind, text));
    /* A dog of your own (docs/js/pet.js, P-124). Setting it changes nothing until somebody takes a pup, so a kept game may be carried on with it. */
    if (o.dogs && t.heroes && global.Pet) { t.dogs = true; t.seats.forEach((s, i) => { s.town.heroDog = () => global.Pet.helps(t, i); }); }
    if (o.campaign) global.Campaigns.setUp(t, o.campaign, (seat, kind, text) => gap(t, seat, kind, text), o.from);
    newWild(t);
    /* A resident's start (P-109, docs/js/residency.js): the seat's town is established and run by its council. A game kept before it sets no resident. */
    list.forEach((s, i) => { if (s.resident && global.Residency) global.Residency.setUp(t, i); });
    /* Easy mode (docs/js/easy.js): a grown town with every vehicle in it. A game set up without it has none of this. */
    if (o.easy && global.Easy) { t.easy = true; global.Easy.setUp(t, 0); }
    /* A place nobody claims is a free town (data/ports.json start.buildingsByRank). */
    t.free = {};
    for (const pl of places) if (!t.seats.some((x) => x.place === pl.id)) t.free[pl.id] = freeTown(pl.rank || 'village', !!(pl.ground && pl.ground.waters && pl.ground.waters.length));
    if (t.easy) global.Easy.far(t, 0);
    /* The quest deck in free play (docs/js/quests.js, Law 15.1), when the table is set with it: a game kept before it replays as it was. Its dice are its own. */
    if (o.quests && t.heroes && !o.campaign && global.Quests) global.Quests.setUp(t, o, (seat, kind, text) => gap(t, seat, kind, text));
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
  /**
   * Law 14.5.3 (Open): which card a bought vehicle is. Where a mode has cards with a
   * sculpted model (the three engines), the interim is the one a ship has - draw
   * from the vehicle deck until a card of the mode turns up that no town holds - and
   * it is dealt from the seed and the seat alone, so no die is thrown and a game
   * still replays move for move. Looks only: the card's printed numbers are not
   * played yet, and the town's rules stay the mode's. Returns the card or null.
   */
  function dealCard(t, i, mode) {
    const models = (D.raw.components.vehicleModel.heroes || {}).models || {};
    const taken = new Set(t.seats.flatMap((x) => Object.values((x.town && x.town.vehicleCards) || {})));
    const deck = (D.raw.vehicles.vehicles || []).filter((v) => v.mode === mode.id && !v.campaign && models[v.id] && !taken.has(v.id));
    if (!deck.length) return null;
    let a = 2166136261 >>> 0;
    for (const ch of `${t.seed}|card|${mode.id}|${i}`) { a ^= ch.charCodeAt(0); a = Math.imul(a, 16777619) >>> 0; }
    return deck[(a >>> 8) % deck.length];
  }

  function gap(t, seat, kind, text) {
    if (t.gaps.some((g) => g.kind === kind && g.round === t.round && g.text === text)) return;
    t.gaps.push({ round: t.round, seat, kind, text });
  }


  /* ------------------------------------------------------------ the wild */

  /*
   * Game (the wild animals), counted: Law 6.3.3.1.2A, data/wildlife.json. Every
   * place keeps ONE count of its game, the three kinds of quarry its region
   * holds taken together, because that is the one number a table keeps on its
   * ledger. It starts at the place's CARRYING: each quarry kind's real density
   * over the ground a town ranges over, by the share of that ground it lives
   * on, added up and rounded - so the printed Game table (Annex I) and this
   * count are the same sum. Half the carrying, rounded up, is the BREEDING
   * STOCK, and a hunt takes one head only from what stands above it. At every
   * dawn the count grows back by regrowPerRound, never past the carrying.
   *
   * Under the one count, each kind keeps its own share (largest remainder of
   * the total), so the 3D world knows WHICH animals stand on the ground; a head
   * taken comes off its own kind, and a head grown back goes to the kind
   * furthest below its share. The kind kept wild is counted apart, for the 3D
   * world only: it is never hunted and never on the ledger, and its fraction of
   * a head is settled by a hash of the seed, the place and the kind - nothing
   * here draws on the table's dice, so adding the wild changed no card and no roll.
   */
  const WL = () => D.raw.wildlife;
  function hash01(...parts) {
    let h = 2166136261 >>> 0;
    for (const ch of parts.join('|')) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0; }
    return mulberry32(h)();
  }
  const kmBetween = (a, b) => {
    const r = Math.PI / 180, x = Math.sin(((b.lat - a.lat) * r) / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(((b.lon - a.lon) * r) / 2) ** 2;
    return 2 * 6371 * Math.asin(Math.sqrt(x));
  };
  /** The land regions of the wildlife's board, with their centres (data/maps/<regionsFrom>.json). */
  function wildRegions() {
    const wl = WL(), map = (D.raw.maps || []).find((m) => m.id === wl.regionsFrom);
    const centres = new Map(((map && map.commission && map.commission.earth && map.commission.earth.regions) || []).map((r) => [r.id, r]));
    return wl.regions.filter((r) => centres.has(r.id)).map((r) => { const c = centres.get(r.id); return { ...r, lat: c.lat, lon: c.lon, name: c.name, reachKm: c.reachKm }; });
  }
  /** The region a real point belongs to, by the board's own rule (tools/draw-map.mjs): the nearest centre whose reach it is inside, else the nearest anywhere. */
  function wildRegionOf(earth) {
    if (!earth || !WL()) return null;
    let best = null, any = null;
    for (const r of wildRegions()) {
      const d = kmBetween(earth, r);
      if (!any || d < any.d) any = { d, r };
      if (d <= (r.reachKm == null ? Infinity : r.reachKm) && (!best || d < best.d)) best = { d, r };
    }
    return (best || any || {}).r || null;
  }
  /** The real ground a town ranges over, km²: the walkable disc of the 3D world read as real ground. */
  function wildRangeKm2() {
    const w = D.raw.components.world, k = D.raw.ground.stage.realMetresPerStageMetre;
    const rKm = (w.walkRadii * w.hexRadius * k) / 1000;
    return Math.PI * rKm * rKm;
  }
  /** The share of `terrains` (ids, repeats counting) a kind lives on. */
  function wildShare(kind, terrains) {
    if (!terrains || !terrains.length) return 0;
    return terrains.filter((x) => kind.terrain.includes(x)).length / terrains.length;
  }
  /** A kind's carrying, unrounded: density x range x share x boost / the stage's shrink. */
  function wildHeads(kind, share) {
    return (kind.density * wildRangeKm2() * share * WL().count.boost) / D.raw.ground.stage.realMetresPerStageMetre;
  }
  /** A kind kept wild: its heads, a fraction settled by the seed (the 3D world's own; never on the ledger). */
  function wildCarrying(kind, share, seed, place) {
    const x = wildHeads(kind, share);
    return Math.floor(x) + (hash01(seed, place, kind.id) < x - Math.floor(x) ? 1 : 0);
  }
  const breedingStock = (carry) => Math.ceil(carry * WL().fairTake.breedingShare);
  /** The kinds of a region, quarry first. */
  function wildKinds(region) {
    if (!region) return [];
    const by = (id) => WL().species.find((x) => x.id === id);
    return [...region.quarry.map(by), by(region.keptWild), ...(region.feral || []).map(by)].filter(Boolean);
  }
  /** A region's game on some ground: the rounded sum of its quarry, and each kind's share of it (largest remainder). */
  function wildGame(region, terrains) {
    const quarry = wildKinds(region).filter((k) => k.quarry);
    const xs = quarry.map((k) => ({ id: k.id, x: wildHeads(k, wildShare(k, terrains)) }));
    const carry = Math.round(xs.reduce((n, q) => n + q.x, 0));
    for (const q of xs) q.carry = Math.floor(q.x);
    let left = carry - xs.reduce((n, q) => n + q.carry, 0);
    for (const q of [...xs].sort((p, r) => (r.x - Math.floor(r.x)) - (p.x - Math.floor(p.x)))) { if (left <= 0) break; if (left > 0) { q.carry += 1; left -= 1; } }
    while (left < 0) { const q = xs.filter((y) => y.carry > 0).sort((p, r) => (p.x - p.carry) - (r.x - r.carry))[0]; if (!q) break; q.carry -= 1; left += 1; }
    return { carry, kinds: xs };
  }
  /**
   * The count at one point of the real world: { region, carry, n, kinds: { id: { carry, n, quarry } } }.
   * `terrains` is what the ground there is made of (a place's terrain and waters).
   */
  function wildCount(earth, terrains, seed, place) {
    const region = wildRegionOf(earth);
    const game = wildGame(region, terrains), kinds = {};
    for (const q of game.kinds) kinds[q.id] = { carry: q.carry, n: q.carry, quarry: true };
    for (const k of wildKinds(region).filter((x) => !x.quarry)) {
      const c = wildCarrying(k, wildShare(k, terrains), seed, place);
      kinds[k.id] = { carry: c, n: c, quarry: false };
    }
    return { region: region ? region.id : null, carry: game.carry, n: game.carry, kinds };
  }
  /** The game a town on the starting ground holds in a region - the figure Annex I prints. */
  const wildStarting = (region) => wildGame(region, [...E.startingGround.terrain, ...E.startingGround.waters]).carry;
  /** Why a hunt at `place` cannot take `target` (or anything, if none is named), or null. */
  function wildWhy(t, place, target) {
    const w = t.wild && t.wild[place];
    if (!w) return null;
    const name = (id) => D.name('wildlife', id).toLowerCase();
    if (target) {
      const c = w.kinds[target], kind = WL().species.find((x) => x.id === target);
      if (!c || !kind) return `no ${name(target)} lives here`;
      if (!kind.quarry) return kind.feral ? `the ${name(target)} is a feral herd: caught alive and tamed, never hunted` : `the ${name(target)} is kept wild, and never hunted`;
      if (c.n < 1) return `no ${name(target)} is left here`;
    }
    if (w.n <= breedingStock(w.carry)) return `the game (wild animals) here is down to its breeding stock of ${breedingStock(w.carry)}: let it be`;
    return null;
  }
  /** The quarry a worker's hunt takes: the kind with most head, the first named on a tie. */
  function wildPick(t, place) {
    const w = t.wild && t.wild[place];
    if (!w || wildWhy(t, place, null)) return null;
    let best = null;
    for (const [id, c] of Object.entries(w.kinds)) if (c.quarry && c.n > 0 && (!best || c.n > best.n)) best = { id, n: c.n };
    return best ? best.id : null;
  }
  /** Take one head at `place`: the named kind, or the pick. Returns the kind taken, or null. */
  function wildTake(t, place, target) {
    if (wildWhy(t, place, target)) return null;
    const id = target || wildPick(t, place);
    if (!id) return null;
    t.wild[place].kinds[id].n -= 1;
    t.wild[place].n -= 1;
    return WL().species.find((x) => x.id === id);
  }
  /** Dawn: the game grows back by regrowPerRound, never past its carrying, to the kind furthest below its share. */
  function wildDawn(t) {
    for (const w of Object.values(t.wild || {})) {
      for (let i = 0; i < WL().fairTake.regrowPerRound && w.n < w.carry; i++) {
        let best = null;
        for (const c of Object.values(w.kinds)) if (c.quarry && c.n < c.carry && (!best || c.carry - c.n > best.carry - best.n)) best = c;
        if (!best) break;
        best.n += 1; w.n += 1;
      }
      /* a feral herd is counted apart, like a kind kept wild, and grows back the same way (data/husbandry.json) */
      for (const [id, c] of Object.entries(w.kinds)) if (!c.quarry && c.n < c.carry && (WL().species.find((x) => x.id === id) || {}).feral) c.n = Math.min(c.carry, c.n + WL().fairTake.regrowPerRound);
    }
  }
  /** The count at every place, and each town handed the hooks the engine's job list reads. */
  function newWild(t) {
    t.wild = {};
    for (const s of t.seats) skyHook(t, s);
    if (!WL()) return;
    for (const pl of D.raw.places.places) {
      if (!pl.earth || !t.markets[pl.id]) continue;
      const g = pl.ground || {};
      t.wild[pl.id] = wildCount(pl.earth, [...(g.terrain || E.startingGround.terrain), ...(g.waters || E.startingGround.waters)], t.seed, pl.id);
    }
    for (const s of t.seats) wildHooks(t, s);
  }
  /* The sky read from the observatory: the top of the event deck, looked at and put back (data/recipes.json night-watch; the traveller on the road does the same, Law 11.2.3). */
  function skyHook(t, s) {
    s.town.nextCard = () => { const deck = t.events && t.events.deck; return deck && deck.length ? D.byId.card.get(deck[deck.length - 1]) : null; };
  }
  function wildHooks(t, s) {
    s.town.wild = {
      recipes: WL().fairTake.recipes,
      why: (target) => wildWhy(t, s.place, target),
      take: (target) => wildTake(t, s.place, target),
      catchWhy: (target, mode) => catchWhy(t, s.place, target, mode),
      catchPick: (target, mode) => catchPick(t, s.place, target, mode),
      spare: (id) => catchSpare(t, s.place, id),
      catch: (id, n) => catchTake(t, s.place, id, n),
      loose: (id) => catchLoose(t, s.place, id),
    };
  }

  /* ------------------------------------------------------------ caught alive (data/husbandry.json, P-56) */

  /*
   * A catch takes from the same count a hunt does, under the same respect: a
   * quarry kind (a mouflon, a wild boar) from the place's GAME above its
   * breeding stock, and never the last of its kind; a feral herd from its own
   * count, above its own breeding stock. An animal that slips the rope or breaks
   * out of the pasture goes home, and the count has it back.
   */
  const HB = () => D.raw.husbandry;
  const tameable = (id) => !!(HB() && HB().kinds.some((k) => k.id === id));
  /** How many head of a kind may be caught at a place now. */
  function catchSpare(t, place, id) {
    const w = t.wild && t.wild[place], c = w && w.kinds[id];
    if (!c) return 0;
    return c.quarry ? Math.min(w.n - breedingStock(w.carry), c.n - 1) : c.n - breedingStock(c.carry);
  }
  function catchPick(t, place, target, mode) {
    if (target) return catchSpare(t, place, target) > 0 ? WL().species.find((x) => x.id === target) : null;
    const w = t.wild && t.wild[place];
    let best = null;
    for (const id of Object.keys((w && w.kinds) || {})) { const n = catchSpare(t, place, id); if (tameable(id) && n > 0 && (!best || n > best.n)) best = { id, n }; }
    return best ? WL().species.find((x) => x.id === best.id) : null;
  }
  /** Why nothing - or not `target` - may be caught at `place` now, or null. */
  function catchWhy(t, place, target, mode) {
    const w = t.wild && t.wild[place];
    if (!w) return 'nothing is counted here to catch';
    const name = (id) => D.name('wildlife', id).toLowerCase();
    if (target) {
      if (!w.kinds[target]) return `no ${name(target)} lives here`;
      if (!tameable(target)) return `the ${name(target)} cannot be tamed: let it be`;
      if (catchSpare(t, place, target) < 1) return w.kinds[target].quarry ? `the game here is down to its breeding stock, or this is the last ${name(target)}: let it be` : `no more ${name(target)} may be taken here: the herd is down to its breeding stock`;
      return null;
    }
    return catchPick(t, place, null, mode) ? null : 'nothing here that can be tamed stands above its breeding stock';
  }
  function catchTake(t, place, id, n) {
    const w = t.wild[place], c = w.kinds[id];
    c.n -= n;
    if (c.quarry) w.n -= n;
  }
  function catchLoose(t, place, id) {
    const w = t.wild && t.wild[place], c = w && w.kinds[id];
    if (!c) return;
    if (c.n < c.carry) { c.n += 1; if (c.quarry) w.n = Math.min(w.carry, w.n + 1); }
  }
  /** A catch by hand (the 3D world): the named animal roped, or a herd mustered, and led home on the rope. */
  function catchByHand(t, i, a, mode) {
    const s = t.seats[i], town = s.town, rid = HB() && HB().catch[mode === 'herd' ? 'muster' : 'lasso'];
    const kind = WL().species.find((x) => x.id === a.animal);
    if (!rid) return bad(town, t.round, 'Nothing here is caught alive.');
    if (!kind) return bad(town, t.round, `No such animal "${a.animal}".`);
    town.catchTarget = kind.id; town.catchLead = true; town.lastCatch = null;
    try { return E.runJob(town, rid); } finally { town.catchTarget = null; town.catchLead = false; }
  }
  /** A hunt by hand (the 3D world): the named animal, taken whole, or lost after a wounding shot. */
  function hunt(t, i, a) {
    const s = t.seats[i], town = s.town, rid = WL().fairTake.recipes[0];
    const kind = WL().species.find((x) => x.id === a.animal);
    if (!kind) return bad(town, t.round, `No such animal "${a.animal}".`);
    const why = wildWhy(t, s.place, kind.id);
    if (why) return bad(town, t.round, `Hunt: ${why}.`);
    town.huntTarget = kind.id;
    try {
      if (!a.lost) return E.runJob(town, rid);
      const job = E.jobs(town).find((j) => j.recipe.id === rid);
      if (!job || !job.runnable) return bad(town, t.round, `${D.name('recipe', rid)}: ${job ? job.blockers[0] : 'no such job'}.`);
      town.effortSpent += job.hours;
      wildTake(t, s.place, kind.id);
      town.log.push({ round: t.round, kind: 'bad', text: `A ${kind.name.toLowerCase()} was wounded and lost: ${job.hours}h spent, the head is gone from the count, and nothing comes home.` });
      return true;
    } finally { town.huntTarget = null; }
  }

  /* ------------------------------------------------------------ the morning */

  /** Phases 1 and 2: the event cards in turn order, then every town's labour roll. */
  function beginRound(t) {
    t.round += 1;
    for (const s of t.seats) { E.openRound(s.town); s.done = false; s.live = false; s.seen = false; }
    wildDawn(t);
    if (t.heroes) global.Heroes.dawn(t);
    if (t.quests) global.Quests.dawn(t);
    if (t.townsfolk) global.Townsfolk.check(t);
    if (t.raids) global.Raids.dawn(t);
    t.phase = 'events';
    /* Before any card: a monster a refusal sent comes, and soldiers go out to a lair by their place. */
    TE.dawn(t);

    /* P-21: weather comes once a round. The first player's card resolves as
       printed; any later player's global card is laid on the discard pile
       unresolved and another is turned. The late-game second card is the first
       player's own, and it resolves whatever it is. */
    /* A quiet town (the safety net, data/clock.json) turns no card and rolls no labour. */
    /* In a campaign the event deck is drawn only when a card says so (Law 15.2.2.4), and none of the Odyssey's does. */
    const order = t.campaign ? [] : turnOrder(t).filter((i) => !t.seats[i].quiet);
    order.forEach((i, k) => turnCard(t, i, { keepGlobal: k === 0 }));
    const late = D.raw.events && D.raw.events.deck && D.raw.events.deck.lateGame;
    if (late && t.round >= late.round && order.length) turnCard(t, order[0], { keepGlobal: true });

    for (const s of t.seats) {
      if (s.quiet) { s.done = true; s.town.dice = []; s.town.effort = 0; continue; }
      /* A campaign table holds its towns still (docs/js/campaign.js, R-165). */
      if (t.campaign) { s.town.dice = []; s.town.effort = 0; continue; }
      E.labourRoll(s.town);
    }
    writeLedger(t);
    t.phase = 'actions';
    /* P-33: a seat whose player is away keeps its hours until DUSK. If its
       player comes back during the day the hours are theirs; if not, the town
       plays its standing orders when everybody else has finished (dusk). */
    for (const s of t.seats) if (s.away && !s.quiet) s.town.log.push({ round: t.round, kind: '', text: 'Away: the standing orders wait for dusk, in case you come back today.' });
    t.turn = t.first;
    if (t.mode === 'turns' && !moving(t.seats[t.turn])) { const next = turnOrder(t).find((k) => moving(t.seats[k])); if (next !== undefined) t.turn = next; }
  }

  /**
   * The ledger (data/ledger.json): one row a round for every market, written each
   * morning once the cards have moved the board - the band each seated good's
   * price stands on, the move box beside it, and the stock the board rolled.
   * Nothing plays off it; it is what a player looks back on (docs/js/prices.js).
   * Beside it, what each seat has SEEN (Good to great 6.2): the rounds it stood at
   * a place, by its own town or by its trader standing there. No dice, so adding
   * it changed no game.
   */
  function writeLedger(t) {
    t.ledgers = t.ledgers || {};
    for (const [place, m] of Object.entries(t.markets)) {
      const row = { round: t.round, bands: {}, moves: {}, stock: {} };
      for (const id of m.seated || Object.keys(m.bands)) { row.bands[id] = m.bands[id]; row.moves[id] = m.lastMove[id] || 0; row.stock[id] = m.stock[id] || 0; }
      (t.ledgers[place] = t.ledgers[place] || []).push(row);
    }
    for (const s of t.seats) {
      s.sighted = s.sighted || {};
      const tr = s.town.trader, at = [s.place].concat(tr && tr.at && tr.at !== s.place ? [tr.at] : []);
      for (const p of at) (s.sighted[p] = s.sighted[p] || []).push(t.round);
    }
  }

  /* A seat still to move today: not passed, and not away with no move made. */
  const moving = (s) => !s.done && !(s.away && !s.live);

  /**
   * Dusk (P-33, adopted): every seat whose player is away and made no move
   * today plays its standing orders and is done. Comes when everybody present
   * has passed, or when time is called - a calendar game's server calls it at
   * the day's end, and a table waits out the hourglass.
   */
  function dusk(t) {
    for (const [i, s] of t.seats.entries()) {
      if (s.done || s.quiet) continue;
      C.runOrders(t, i);
      s.done = true;
      s.town.log.push({ round: t.round, kind: '', text: `Dusk, nobody here: ${s.orders ? 'standing orders played' : 'no standing orders'}, ${E.remainingEffort(s.town)}h unspent.` });
    }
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
    /* One deck for the table, of every card's copies, turned from the top (Law 10.1.1, 10.1.2, R-100). */
    let card = E.drawCard(t);
    for (let guard = 0; !opts.keepGlobal && card.scope === 'global' && guard < 30; guard++) {
      note(t, `${drawer.name} turns ${card.name} (global): the round's weather is already set, so it is laid on the discard pile unresolved and another is turned.`);
      card = E.drawCard(t);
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
    }
    if (card.scope === 'local') {
      /* One region, rolled: with several places that is a real roll, one die
         over the places where somebody has a town. Book I does not say what a
         region is, so a place is taken for one (R-22, P-12). */
      const pick = seated.length === 1 ? seated[0] : seated[Math.floor(t.rng() * seated.length)];
      hit = t.seats.map((x, k) => (x.place === pick ? k : -1)).filter((k) => k >= 0);
      reach = [pick];
      /* Law 10.2.4 (R-99): a place that holds several towns takes a local card in one
         of them - the drawer's, if it is there, or else one rolled among them - so
         sharing a place shares a market and not each other's weather. */
      if (hit.length > 1) hit = hit.includes(i) ? [i] : [hit[Math.floor(t.rng() * hit.length)]];
      gap(t, i, 'region', `${card.name} is local. Book I does not say what a region is; a place was taken for one and ${seated.length === 1 ? 'there was only one to roll' : `rolled: ${pick}`}.`);
    }
    hit = hit.filter((k) => !t.seats[k].quiet);
    if (card.scope === 'offer') {
      TE.offer(t, card, i, { reach, note: (x) => note(t, x), gap: (seat, kind, text) => gap(t, seat, kind, text) });
      return;
    }
    const applied = (fx) => (fx.type === 'effort' && (fx.target === 'all-workers' || fx.target === 'workers-on-terrain')) ||
      (fx.type === 'crop' && (fx.op === 'advance' || fx.op === 'pause')) || (fx.type === 'price' && fx.op === 'shift' && fx.family) ||
      (fx.type === 'commodity-loss' && fx.op === 'coin-per-building');
    const handled = TE.resolve(t, card, {
      drawerIndex: i, hit, reach, note: (x) => note(t, x), gap: (seat, kind, text) => gap(t, seat, kind, text), leader: () => leader(t),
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
      /* what the 3D world shows today: the scene of every card that reached this town this round (look only) */
      if (card.scene) { const tw = t.seats[k].town; if (!tw.skies || tw.skies.round !== t.round) tw.skies = { round: t.round, cards: [] }; tw.skies.cards.push(card.id); }
      if (k !== i) t.seats[k].town.log.push({ round: t.round, kind: 'head', text: `Event (turned by ${drawer.name}): ${card.name} — ${card.text}` });
      else t.seats[k].town.log.push({ round: t.round, kind: 'head', text: `Event: ${card.name} — ${card.text}` });
    }
    /* The market half once to each market it reaches - never once per town it hit. */
    for (const place of reach) E.applyEvent({ market: t.markets[place] }, card, { town: false, market: true });
  }

  /** The leader: the seat whose V columns read highest now (score.json, Book I
      The game); a tie goes to a town with no debt left unpaid (Law 9.6A), then the fuller purse, deposit and all, then the earlier seat in turn order. */
  function leader(t) {
    let best = null;
    for (const i of turnOrder(t)) {
      if (t.seats[i].quiet) continue;
      const town = t.seats[i].town, sc = E.score(town).total, coin = town.coin + ((town.bank && town.bank.deposit) || 0);
      /* Law 9.6A: a debt the bank called in and could not collect bars a tie. */
      const clear = !(town.bank && town.bank.unpaid);
      if (best === null || sc > best.sc || (sc === best.sc && (clear && !best.clear || clear === best.clear && coin > best.coin))) best = { i, sc, coin, clear };
    }
    return best ? best.i : t.first;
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
   *   job {id, wood, slot}  run a recipe; a felling may name the wood and the tree (data/flora.json woods)
   *   found {id}          found a building site, paying its materials
   *   work {site, hours}  put hours into a site (site is its uid)
   *   buy / sell {id, qty} trade with the board at this town's market; with
   *                       `at` set, the trader's pack trades at that place's
   *   trip {to, mode, load, escort}  send a trader with cargo to another place; `escort` is a hireling's id from the inn (Law 11.3.2A)
   *   return              the trader sets off for home
   *   fish {days}         send the fishing boat onto the town's own water (Law 17)
   *   cast {mark, gear}   one cast of your own from the fishing boat today: mark is lost, fair or clean, gear net or rod (P-118)
   *   build-vehicle {mode}  build a vehicle at the building that makes it, instead of buying it (Law 9.7)
   *   lay {route, hex, what}  lay one hex of road (Lay Roadbed), or with what: 'rail' of rail (Lay Rail), on a route, hex 1 being the end the route is written from

   *   buy-tool {id, size} / craft-tool {id, size}
   *   train {id}          train a specialist
   *   brew {id}           brew a potion at an alchemist (Law 13, Potions; Engine.brew)
   *   potion {id, on}     the town drinks a potion it holds (docs/js/arcana.js); a hero's are "hero quaff"
   *   offer {to, give, get}  propose a deal to another seat (give/get: {commodity: qty, coin: n})
   *   accept {offer} / decline {offer}
   *   withdraw {offer}    take back an offer you made that nobody has answered
   *   hunt {animal, lost}  hunt one named animal by hand (the 3D world): Hunt Game
   *                       aimed at it, or, `lost`, its hours spent and nothing home (P-40)
   *   hero {do, ...}      the seat's hero (docs/js/hero.js): go, walk, back, carry, leave, shop,
   *                       buy-item, drop, buy, sell, fill, drink, rest, rise, dog {name, coat} (P-124)
   *   catch {animal}      rope one named animal by hand (Lasso an Animal), led home on the rope (P-56)
   *   muster {animal}     muster the herd of that kind (Muster a Herd), led home on the rope
   *   pen                 put what is on the rope into the pasture as new stock
   *   let-go              let what is on the rope go back to the wild
   *   deposit / draw-out  {coin}: coin onto or off deposit at your own bank (Law 9.6A)
   *   borrow / repay      a loan of rules.bank.loan; repay {debt} pays the figure its chit stands on
   *   dig {spot}          dig the next layer of a dig spot at your place (P-105, docs/js/digs.js)
   *   hand-in             hand your finds to the antiquary at home (P-105)
   *   castle {do, ...}  the middle castle (P-121, docs/js/keep.js): search it, hand the lord what you find, take a task, light the beacon
   *   ruin {do}         the ruined castle by the road (P-128, docs/js/raven.js): read the banner, take down the stones, open the chest, hand the lord the letter
   *   folk {do, ...}    the people in your town (P-129, docs/js/townsfolk.js): take a job, do its next step, spend free points
   *   raid {do, ...}    raiders (P-130, docs/js/raids.js): get the town ready, pay them off, answer a wave
   *   clock {do, ...}   the abandoned castle (P-131, docs/js/clockwork.js): lift the beam, find and fit the gears, wake the bird
   *   plant {do, id, ...}  the plant cards (P-119, docs/js/botany.js): find a plant, look round for one, use its card, plant it
   *   mayor               a resident stands for mayor (P-109, docs/js/residency.js)
   *   assembly {jobs, same}  the morning assembly (P-112, docs/js/clock.js): the day's jobs in one move
   *   feast               tonight's Feeding is a feast (Law 7.2, *A feast*; P-111)
   *   forage              forage by hand (P-111): Forage, which a resident may do too
   *   form {id}           your hero stands in another of their forms (characters.json figure.forms): looks only
   *   pass                done for this round
   */
  function act(t, i, action) {
    /* A hero's other form (docs/js/formchange.js) is looks only: it is kept with the game like any move, and
       touches nothing else - not the hours, not a passed day, not a town left to its orders. */
    if (action.kind === 'form') return global.Heroes && t.heroes ? global.Heroes.setForm(t, i, action.id) : { ok: false, lines: ['This game was set without heroes.'] };
    /* Any move is the player at the table: it wakes a quiet town (which then rolls
       this morning's labour), brings an away player back unless the move is to
       leave again, and resets the days the safety net is counting. */
    const seat = t.seats[i];
    if (seat && t.phase === 'actions' && seat.quiet) {
      seat.quiet = false; seat.done = false;
      E.labourRoll(seat.town);
      seat.town.log.push({ round: t.round, kind: 'good', text: 'Back: the town wakes and goes to work.' });
    }
    /* A hero's own move out on the road leaves the town on its orders (P-113.2a): the player is walking, not at the table. */
    const heroOut = !!(seat && action.kind === 'hero' && seat.hero && global.Heroes && !global.Heroes.home(t, i));
    if (seat && t.phase === 'actions' && seat.away && action.kind !== 'away' && action.kind !== 'orders' && !heroOut) {
      seat.away = false;
      if (seat.done && !seat.town.log.some((l) => l.round === t.round && /^Passed/.test(l.text))) seat.done = false;
    }
    const why = (action.kind === 'accept' || action.kind === 'decline' || action.kind === 'withdraw' || action.kind === 'orders') ? acceptBlocker(t, i) : cannotAct(t, i);
    if (why) return { ok: false, lines: [why] };
    /* Writing orders while away is a word left at the door, not a day at the
       table: it resets the safety net but leaves the orders to dusk. */
    seat.seen = true; seat.idle = 0;
    if (!((action.kind === 'orders' || heroOut) && seat.away)) seat.live = true;
    const town = seat.town;
    const before = town.log.length;
    let ok = false;
    switch (action.kind) {
      case 'job': ok = E.runJob(town, action.id, action.wood !== undefined ? { wood: action.wood, slot: action.slot } : undefined); break;
      case 'hunt': ok = hunt(t, i, action); break;
      case 'story': ok = t.campaign ? global.Campaigns.act(t, i, action, (seat, kind, text) => gap(t, seat, kind, text)) : t.quests && t.quests.story ? global.Quests.storyAct(t, i, action, (seat, kind, text) => gap(t, seat, kind, text)) : bad(town, t.round, 'This table is not playing a campaign.'); break;
      case 'quest': ok = t.quests && global.Quests ? global.Quests.act(t, i, action, (seat, kind, text) => gap(t, seat, kind, text)) : bad(town, t.round, 'This game was set without the quest deck.'); break;
      case 'hero': ok = t.heroes ? global.Heroes.act(t, i, action, (seat, kind, text) => gap(t, seat, kind, text)) : bad(town, t.round, 'This game was set without heroes.'); break;
      case 'catch': ok = catchByHand(t, i, action, 'one'); break;
      case 'muster': ok = catchByHand(t, i, action, 'herd'); break;
      case 'pen': ok = E.pen(town); break;
      case 'let-go': ok = E.letGo(town); break;
      case 'found': ok = E.foundSite(town, action.id); break;
      case 'work': ok = E.workSite(town, Number(action.site), Number(action.hours) || 1); break;
      case 'buy': case 'sell':
        ok = action.at && action.at !== t.seats[i].place
          ? tradeAway(t, i, action)
          : E.trade(town, action.id, Number(action.qty) || 1, action.kind);
        break;
      case 'trip': ok = setOut(t, i, action); break;
      case 'deposit': case 'draw-out': case 'borrow': case 'repay': ok = banking(t, i, action); break;
      case 'return': ok = setHome(t, i); break;
      case 'fish': ok = fish(t, i, action); break;
      case 'cast': ok = cast(t, i, action); break;
      case 'build-vehicle': ok = buildVehicle(t, i, action); break;
      case 'lay': if (action.what === 'rail') { ok = t.transport ? TE.layRail(t, i, action, bad, (seat, kind, text) => gap(t, seat, kind, text)) : bad(town, t.round, 'This game was set before rail was laid.'); break; }
        ok = TE.lay(t, i, action, bad, (seat, kind, text) => gap(t, seat, kind, text)); if (ok && t.quests) global.Quests.laid(t, i, action.route); break;
      case 'buy-tool': ok = E.buyTool(town, action.id, action.size); break;
      case 'craft-tool': ok = E.craftTool(town, action.id, action.size); break;
      case 'brew': ok = E.brew(town, action.id); break;
      case 'potion': ok = global.Arcana ? global.Arcana.quaff(t, i, action, (seat, kind, text) => gap(t, seat, kind, text), 'town') : bad(town, t.round, 'No potions at this table.'); break;
      case 'train': ok = E.trainSpecialist(town, action.id); break;
      case 'offer': ok = makeOffer(t, i, action); break;
      case 'accept': ok = settleOffer(t, i, Number(action.offer), true); break;
      case 'decline': ok = settleOffer(t, i, Number(action.offer), false); break;
      case 'withdraw': ok = withdrawOffer(t, i, Number(action.offer)); break;
      case 'choose': ok = TE.choose(t, i, Number(action.id), action.pick, bad, action.what); break;
      case 'orders': ok = C.setOrders(t, i, action); break;
      case 'away': ok = goAway(t, i); break;
      case 'pass': ok = pass(t, i); break;
      /* dig and discover (P-105, docs/js/digs.js) and a resident's mayoralty (P-109, docs/js/residency.js): proposed, played by the online game first */
      case 'dig': ok = global.Digs ? global.Digs.dig(t, i, action) : bad(town, t.round, 'No digging at this table.'); break;
      case 'hand-in': ok = global.Digs ? global.Digs.handIn(t, i) : bad(town, t.round, 'No digging at this table.'); break;
      case 'castle': ok = global.Keep ? global.Keep.act(t, i, action) : bad(town, t.round, 'No castle at this table.'); break;
      case 'ruin': ok = global.Raven ? global.Raven.act(t, i, action) : bad(town, t.round, 'No ruined castle at this table.'); break;
      case 'folk': ok = global.Townsfolk ? global.Townsfolk.act(t, i, action, (seat, kind, text) => gap(t, seat, kind, text)) : bad(town, t.round, 'No townsfolk at this table.'); break;
      case 'raid': ok = global.Raids ? global.Raids.act(t, i, action) : bad(town, t.round, 'No raiders at this table.'); break;
      case 'clock': ok = global.Clockwork ? global.Clockwork.act(t, i, action) : bad(town, t.round, 'No abandoned castle at this table.'); break;
      case 'plant': ok = global.Botany ? global.Botany.act(t, i, action) : bad(town, t.round, 'No plant cards at this table.'); break;
      case 'easy': ok = global.Easy ? global.Easy.act(t, i, action) : bad(town, t.round, 'No easy mode at this table.'); break;
      case 'mayor': ok = global.Residency ? global.Residency.mayor(t, i) : bad(town, t.round, 'No residents at this table.'); break;
      case 'assembly': ok = C.assemble(t, i, action); break;
      case 'feast': ok = feastCall(t, i); break;
      case 'forage': ok = E.runJob(town, 'forage'); break;
      default: town.log.push({ round: t.round, kind: 'bad', text: `Unknown action "${action.kind}".` });
    }
    /* a delivery is done when the goods change hands where it is due (Law 15.1): any move may have brought them there */
    if (ok && t.quests) global.Quests.check(t);
    if (ok && t.townsfolk) global.Townsfolk.check(t);
    if (ok) TE.freeBerths(t, (seat2, kind, text) => gap(t, seat2, kind, text));
    return { ok, lines: town.log.slice(before).map((l) => l.text) };
  }

  /** Tonight's Feeding is a feast (Law 7.2): said in the day, eaten at night if the larder holds it. */
  function feastCall(t, i) {
    const town = t.seats[i].town, f = E.feastTonight(town);
    if (!f.can) return bad(town, t.round, `A feast for this town wants ${f.need} food, and the larder holds ${E.larderFeeds(town)}.`);
    town.feast = town.round;
    town.log.push({ round: t.round, kind: 'good', text: `Tonight is a feast: ${f.need} food on the tables, and unrest clears by ${R.population.starvation.clearedByFeast} if the town eats it all.` });
    return true;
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
    /* Farspeak (docs/js/arcana.js): two seats it joins reach each other today, wherever they stand. */
    return t.seats[i].place === t.seats[j].place || !!(global.Arcana && global.Arcana.speaking(t, i, j));
  }

  /**
   * What is wrong with a deal as written, or null (Law 9.1.2: any goods, any
   * coin, any price). A side is coin and commodities, each a whole number above
   * nothing; one side may be empty - a gift is a price (R-120) - but not both.
   */
  function dealProblem(a) {
    for (const side of [a.give, a.get]) {
      if (side !== undefined && (typeof side !== 'object' || side === null || Array.isArray(side))) return 'A deal names coin and goods, each with how many.';
      for (const [k, n] of Object.entries(side || {})) {
        if (k !== 'coin' && !D.byId.commodity.get(k)) return `There is no good called "${k}".`;
        const v = Number(n);
        if (!Number.isInteger(v) || v < 0) return `${k === 'coin' ? 'Coin' : D.name('commodity', k)} must be a whole number.`;
      }
    }
    if (!bundle(a.give).length && !bundle(a.get).length) return 'That deal is nothing for nothing.';
    return null;
  }

  function makeOffer(t, i, a) {
    const town = t.seats[i].town;
    const j = Number(a.to);
    if (!t.seats[j] || j === i) { town.log.push({ round: t.round, kind: 'bad', text: 'Offer to whom?' }); return false; }
    if (!canReach(t, i, j)) { town.log.push({ round: t.round, kind: 'bad', text: `${t.seats[j].name} is not where you can reach them.` }); return false; }
    const problem = dealProblem(a);
    if (problem) { town.log.push({ round: t.round, kind: 'bad', text: problem }); return false; }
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
      (t.deals = t.deals || []).push({ id, from: o.from, to: j, give: o.give, get: o.get, round: t.round, taken: false });
      town.log.push({ round: t.round, kind: '', text: `Declined offer #${id}.` });
      from.log.push({ round: t.round, kind: '', text: `${t.seats[j].name} declines offer #${id}.` });
      return true;
    }
    if (!canReach(t, o.from, j)) { town.log.push({ round: t.round, kind: 'bad', text: `${t.seats[o.from].name} is no longer where you can reach them.` }); return false; }
    if (!canPay(from, o.give)) { town.log.push({ round: t.round, kind: 'bad', text: `${t.seats[o.from].name} no longer holds ${describe(o.give)}.` }); return false; }
    if (!canPay(town, o.get)) { town.log.push({ round: t.round, kind: 'bad', text: `You do not hold ${describe(o.get)}.` }); return false; }
    move(from, town, o.give);
    move(town, from, o.get);
    t.offers.splice(k, 1);
    (t.deals = t.deals || []).push({ id, from: o.from, to: j, give: o.give, get: o.get, round: t.round, taken: true });
    town.log.push({ round: t.round, kind: 'good', text: `Deal #${id}: took ${describe(o.give)}, gave ${describe(o.get)}.` });
    from.log.push({ round: t.round, kind: 'good', text: `Deal #${id} struck with ${t.seats[j].name}: gave ${describe(o.give)}, took ${describe(o.get)}.` });
    return true;
  }

  /** The seat that made an offer takes it back before it is answered: nothing changes hands. */
  function withdrawOffer(t, i, id) {
    const town = t.seats[i].town;
    const k = t.offers.findIndex((o) => o.id === id && o.from === i);
    if (k < 0) { town.log.push({ round: t.round, kind: 'bad', text: `You have no open offer #${id}.` }); return false; }
    const o = t.offers.splice(k, 1)[0];
    town.log.push({ round: t.round, kind: '', text: `Took back offer #${id}.` });
    t.seats[o.to].town.log.push({ round: t.round, kind: '', text: `${t.seats[i].name} takes back offer #${id}.` });
    return true;
  }

  /** At nightfall every offer nobody answered lapses, and both sides are told (R-119). */
  function lapseOffers(t) {
    for (const o of t.offers) {
      const text = `Offer #${o.id} (${describe(o.give)} for ${describe(o.get)}) was not answered and lapsed at nightfall.`;
      t.seats[o.from].town.log.push({ round: t.round, kind: '', text });
      t.seats[o.to].town.log.push({ round: t.round, kind: '', text });
    }
    t.offers = [];
  }

  /** The offers a seat is part of: made to it, and made by it. */
  const offersOf = (t, i) => ({ toMe: t.offers.filter((o) => o.to === i), fromMe: t.offers.filter((o) => o.from === i) });

  /** A seat is done for the round. When every seat is, night falls. */
  function pass(t, i) {
    const s = t.seats[i];
    s.done = true;
    s.town.log.push({ round: t.round, kind: '', text: `Passed with ${E.remainingEffort(s.town)}h unspent.` });
    if (t.mode === 'turns') {
      const order = turnOrder(t);
      const next = order.find((k) => moving(t.seats[k]));
      if (next !== undefined) t.turn = next;
    }
    if (t.seats.every((x) => !moving(x))) { dusk(t); night(t); }
    return true;
  }

  /**
   * The player says they are going: the town plays its standing orders from
   * tomorrow, and they are done for today. Any later move brings them back.
   */
  function goAway(t, i) {
    const s = t.seats[i];
    s.away = true;
    s.town.log.push({ round: t.round, kind: '', text: s.orders ? 'Away from tomorrow: at dusk on any day you make no move, the town plays its standing orders.' : 'Away from tomorrow, with no standing orders: the town will do nothing but eat.' });
    if (!s.done) pass(t, i);
    return true;
  }

  /**
   * Days go by with nobody at the table - the catch-up a server makes when a
   * game is opened after a gap, one day at a time, every town together. Each
   * day every seat still to move plays its standing orders and passes, and night
   * falls. Stops early if every town has gone quiet: then no day turns at all.
   * Returns the number of days that turned.
   */
  function wait(t, days) {
    let n = 0;
    for (; n < days; n++) {
      if (t.phase !== 'actions') break;
      if (t.seats.every((s) => s.quiet)) { note(t, 'Every town is quiet: no day turns until somebody comes back.'); break; }
      dusk(t);
      night(t);
    }
    return n;
  }

  /**
   * Soldiers hired for a spell (Mercenaries for Hire) eat like anyone else and
   * leave when their rounds are up, or the night the town cannot feed them.
   */
  function soldiersNight(t, s) {
    const town = s.town;
    if (!(town.soldiers || []).length) return;
    const food = R.population.foodPerWorkerPerRound, meal = 'grain';
    for (const band of town.soldiers) {
      const need = band.n * food;
      if ((town.stock[meal] || 0) >= need) { town.stock[meal] -= need; if (!town.stock[meal]) delete town.stock[meal]; }
      else { band.rounds = 0; town.log.push({ round: t.round, kind: 'bad', text: `${band.n} soldiers go unfed and leave.` }); continue; }
      band.rounds -= 1;
      if (band.rounds <= 0) town.log.push({ round: t.round, kind: '', text: `${band.n} hired soldiers have served their rounds and leave.` });
    }
    town.soldiers = town.soldiers.filter((b) => b.rounds > 0);
    gap(t, s === t.seats[0] ? 0 : t.seats.indexOf(s), 'soldier-food', 'A soldier "eats 1 food per round"; the table fed hired soldiers grain, before the town ate.');
  }

  /** The hourglass has run out: every seat that has not passed, passes now. */
  function callTime(t) {
    if (t.phase !== 'actions') return false;
    const round = t.round;
    for (let i = 0; i < t.seats.length && t.round === round; i++) if (moving(t.seats[i])) pass(t, i);
    if (t.round === round && t.phase === 'actions') { dusk(t); night(t); }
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
  function planLegs(routeId, modeId, fromPlace, roads, o = {}) {
    const route = D.raw.places.routes.find((r) => r.id === routeId);
    const tm = transportMode(modeId);
    const move = D.raw.travel.modes.list.find((m) => m.id === ((tm && tm.travels) || modeId));
    if (!route || !move) return null;
    /* a boat goes by the water beside the road (data/places.json `water`), hex for hex */
    const ground = TE.groundFor(route, modeId);
    const order = route.ground.map((_, k) => k);
    if (fromPlace && route.between[0] !== fromPlace) order.reverse();
    const pace = move.pace + (o.pace || 0);
    const legs = [[]];
    let left = pace + (o.firstPace || 0);          // a fresh team from the stables, for the first day only
    for (const h of order) {
      /* A hex with a road on it costs the mode's road cost whatever lies under
         it - for a mode that has one (travel.json: "road"). */
      const laid = roads && roads[h] !== null && roads[h] !== undefined && move.road !== undefined;
      const railed = move.rail !== undefined && o.rails && o.rails[h] !== null && o.rails[h] !== undefined;
      const cost = laid ? move.road : railed ? move.rail : move.hexCost[ground[h]];
      if (cost === null || cost === undefined) return null;
      if (left < cost && (legs.length === 1 ? legs[0].length : left < pace)) { legs.push([]); left = pace; }
      legs[legs.length - 1].push(h);
      left = Math.max(0, left - cost);
    }
    return legs;
  }

  /** What the town's own animals add to a mode's pace while they are hitched (transport.json upgrade.addsPace: a cart's horse, a caravan's pair). */
  const hitched = (town, mode) => (mode.upgrade && mode.upgrade.addsPace && (town.stock[mode.upgrade.commodity] || 0) >= mode.upgrade.qty ? mode.upgrade.addsPace : 0);

  /** What the stables' fresh team adds to the first day of a trip setting out today (buildings.json stables `relay`; the job Swap the Team). */
  function freshTeam(town, modeId) {
    const b = D.raw.buildings.buildings.find((x) => x.relay);
    return b && town.civic && town.civic.relay === town.round && !town.civic.relayUsed && b.relay.modes.includes(modeId) && E.ownedBuilding(town, b.id) ? b.relay.addsPace : 0;
  }

  /** The day legs of a trip as seat `i` would make it today: the roads and rails that are laid, and the team its town hitches. Null where the mode cannot go. */
  function tripLegs(t, i, routeId, modeId, fromPlace) {
    const o = t.transport ? { rails: TE.railsOf(t, routeId), pace: hitched(t.seats[i].town, transportMode(modeId)) } : {};
    if (fromPlace === t.seats[i].place) o.firstPace = freshTeam(t.seats[i].town, modeId);
    return planLegs(routeId, modeId, fromPlace, TE.roadsOf(t, routeId), o);
  }

  /** The hexes of a route a mode burns fuel for: all of them on a table that plays fuel, none on one kept before it. */
  const fuelHexes = (t, route) => (t.transport ? route.ground.length : 0);

  /**
   * What a trip weighs, said once for setOut and for anything that plans one
   * (docs/js/prices.js): the cargo and coin, the food packed for `legs` days
   * there and as many back (transport.json trader), the fuel for `hexes` hexes
   * there and back, and the mode's packaging.
   */
  function tripLoad(modeId, legs, load, coin = 0, hexes = 0) {
    const mode = transportMode(modeId), T = D.raw.transport.trader, meal = D.byId.commodity.get(T.meal);
    const meals = Math.ceil((2 * legs) / T.daysPerMeal), foodKg = meals * meal.massKg;
    const wrap = kgOf(Object.fromEntries((mode.packaging || []).map((p) => [p.commodity, p.qty])));
    const cargo = kgOf(load, coin);
    /* Fuel is packed like the food: a hex's worth for every hex there and back (transport.json fuelPerTile). */
    const fuel = hexes ? Object.fromEntries((mode.fuelPerTile || []).map((f) => [f.commodity, 2 * hexes * f.qty])) : {};
    const fuelKg = kgOf(fuel);
    return { meals, meal: T.meal, foodKg, wrap, cargo, fuel, fuelKg, weight: cargo + foodKg + wrap + fuelKg, capacity: mode.capacity };
  }

  function legsFor(routeId, modeId, fromPlace, roads) {
    const plan = planLegs(routeId, modeId, fromPlace, roads);
    return plan === null ? null : plan.length;
  }

  function routeBetween(a, b) {
    return D.raw.places.routes.find((r) => r.between.includes(a) && r.between.includes(b));
  }

  const bad = (town, round, text) => { town.log.push({ round, kind: 'bad', text }); return false; };

  /** Why a worker cannot leave the town as its trader today, or null. */
  function keptHome(t, town) {
    if (town.trader) return 'Your trader is already out.';
    if (town.workers < 2) return 'You cannot spare the worker.';
    /* R-90 (the designer agreed, 2026-12-14): a trader leaves only a town that keeps two workers at home. */
    if (t.household && town.workers - 1 < D.raw.transport.trader.keepHome) return `A trader leaves only a town that keeps ${D.raw.transport.trader.keepHome} workers at home, and yours would keep ${town.workers - 1}.`;
    return null;
  }

  /** A vehicle becomes the town's, and is dealt its card where the mode has cards with a model (dealCard). */
  function takeVehicle(t, i, mode) {
    const town = t.seats[i].town;
    town.vehicles.push(mode.id);
    const card = dealCard(t, i, mode);
    if (!card) return;
    town.vehicleCards[mode.id] = card.id;
    town.log.push({ round: t.round, kind: '', text: `The ${mode.name} is ${card.name} (${card.cardCode}).` });
    gap(t, i, 'vehicle-card', `Which vehicle card a bought ${mode.name.toLowerCase()} is is Open (Law 14.5.3); the twin dealt one from the seed and the seat so the 3D world can show it, and plays the mode's rules, not the card's numbers.`);
  }

  /** Buy a vehicle for the town, once (transport.json buyCost). The coin has been checked. */
  function buyVehicle(t, i, mode) {
    const town = t.seats[i].town, price = mode.buyCost;
    town.coin -= price;
    takeVehicle(t, i, mode);
    town.log.push({ round: t.round, kind: 'bad', text: `Bought a ${mode.name} for ${price}${R.currency.symbol}; it is the town's from now on.` });
    gap(t, i, 'vehicle', `A ${mode.name} was bought on first use for ${price}${R.currency.symbol}; Book I gives its price and does not say where it is bought (interim: the town hall, once).`);
  }

  /** Build a vehicle instead of buying it (Law 9.7, transport.json craft): its goods and its hours, at the building that makes it. */
  function buildVehicle(t, i, a) {
    const town = t.seats[i].town, r = t.round, mode = transportMode(a.mode);
    if (!t.transport) return bad(town, r, 'This game was set before vehicles were built in town.');
    if (!mode || !mode.craft) return bad(town, r, mode ? `Nobody builds a ${mode.name}; it is bought for ${mode.buyCost}${R.currency.symbol}.` : `No such mode: ${a.mode}.`);
    if (town.vehicles.includes(mode.id)) return bad(town, r, `The town has a ${mode.name} already.`);
    const c = mode.craft;
    if (!E.ownedBuilding(town, c.building)) return bad(town, r, `A ${mode.name} is built at a ${D.name('building', c.building)}, and your town has none.`);
    const short = c.inputs.filter((x) => (town.stock[x.commodity] || 0) < x.qty);
    if (short.length) return bad(town, r, `A ${mode.name} takes ${c.inputs.map((x) => `${x.qty} ${D.name('commodity', x.commodity)}`).join(', ')}.`);
    if (!E.spendHours(town, c.effortHours)) return false;
    for (const x of c.inputs) { town.stock[x.commodity] -= x.qty; if (!town.stock[x.commodity]) delete town.stock[x.commodity]; }
    takeVehicle(t, i, mode);
    town.log.push({ round: r, kind: 'good', text: `Built a ${mode.name} at the ${D.name('building', c.building)} in ${c.effortHours}h.` });
    return true;
  }

  /**
   * The water a town's fishing boat works (data/sea.json catch): the richest of
   * the waters it stands on that the boat can enter, as a terrain code, or null.
   */
  function fishingWater(town) {
    const by = D.raw.sea.catch.byGround, move = D.raw.travel.modes.list.find((m) => m.id === D.raw.sea.catch.modes[0]);
    const codes = (town.waters || []).map((w) => ((D.raw.terrain.terrains || []).find((x) => x.id === w) || {}).code).filter((c) => by[c] && move.hexCost[c]);
    const sum = (c) => by[c].reduce((n, x) => n + x, 0);
    return codes.sort((a, b) => sum(b) - sum(a))[0] || null;
  }

  /** The six faces of the day's fishing on a ground: a table set before you could fish for yourself reads its rivers and lakes off the lines it was played on (P-118). */
  const groundLine = (t, code) => { const C = D.raw.sea.catch; return (!(t && t.hands) && C.before && C.before[code]) || C.byGround[code]; };

  /** The most days a boat may fish before the best luck there is would fill its hold; with hands on the table, a perfect day of it. */
  function fishingDays(code, t) {
    const mode = transportMode(D.raw.sea.catch.modes[0]), best = Math.max(...groundLine(t, code));
    return Math.floor(mode.capacity / ((t && t.hands ? handCatch(best, Array(D.raw.sea.catch.byHand.casts).fill('clean')) : best) * D.byId.commodity.get(D.raw.sea.catch.fish).massKg));
  }

  /**
   * What a day's die is worth once you have thrown for it yourself (P-118): each cast is a share of it by how it came up, a cast you
   * did not throw is the crew's fair haul, and the sum goes to the nearest crate, with at least one when anything came up at all.
   */
  function handCatch(n, marks) {
    const H = D.raw.sea.catch.byHand;
    return shareOf(n, marks.concat(Array(Math.max(0, H.casts - marks.length)).fill('fair')));
  }
  function shareOf(n, marks) {
    const H = D.raw.sea.catch.byHand, parts = marks.reduce((k, m) => k + H.marks[m], 0);
    return parts ? Math.max(1, Math.floor((n * parts) / H.parts + 0.5)) : 0;
  }

  /** Why you could not throw a cast from your town's boat now, or '' (P-118). `ahead` asks it of a boat still at the dock, before you put out. */
  function castWhy(t, i, ahead) {
    const town = t.seats[i].town, tr = town.trader, H = D.raw.sea.catch.byHand;
    if (!t.hands || !H) return 'This game was set before you could fish for yourself';
    if (tr ? !tr.fishing : !ahead) return tr ? 'Your trader is away, and the boat needs the same worker' : 'Your fishing boat is not out';
    const mode = D.raw.sea.catch.modes[0], way = tr ? TE.wayOf(tr) : TE.homeWater(t.seats[i].place, fishingWater(town)), stop = TE.stoppedBy(t, mode, way);
    if (stop) return `${stop.from} keeps the boat in`;
    if (((tr && tr.progress) || 0) + TE.paceTonight(t, mode, way, i) < 1) return 'The weather keeps the nets aboard today';
    if (!tr) return '';
    if ((tr.hand || []).length >= H.casts) return `You have thrown all ${H.casts} casts today`;
    return '';
  }

  /**
   * One cast of your own from the boat that is out (the 3D world, docs/js/fishing.js). The table rolls the day's die with the first
   * of them and keeps the count; how each came up is the thrower's word, held to the marks there are, so the most a day can ever be
   * worth is three clean casts.
   */
  function cast(t, i, a) {
    const town = t.seats[i].town, tr = town.trader, H = D.raw.sea.catch.byHand, why = castWhy(t, i);
    if (why) return bad(town, t.round, `${why}.`);
    if (!Object.prototype.hasOwnProperty.call(H.marks, a.mark)) return bad(town, t.round, `No such cast as "${a.mark}".`);
    if (a.gear !== 'net' && a.gear !== 'rod') return bad(town, t.round, `Nothing aboard is called "${a.gear}".`);
    if (!tr.hand || !tr.hand.length) { tr.hand = []; tr.face = Math.floor(t.rng() * 6) + 1; }
    tr.hand.push(a.mark);
    const left = H.casts - tr.hand.length;
    town.log.push({ round: t.round, kind: a.mark === 'lost' ? '' : 'good', text: `Your own ${a.gear === 'net' ? 'net' : 'line'}: ${a.mark === 'clean' ? 'a clean haul' : a.mark === 'fair' ? 'a fair haul' : 'nothing'}. ${left ? `${left} cast${left === 1 ? '' : 's'} left today.` : 'That was the last cast today.'}` });
    return true;
  }

  /** Your own casts today: how many are left, how each came up, the day's die once it is rolled, the crates in the baskets so far, and what comes home tonight with the crew throwing the rest. */
  function castsToday(t, i) {
    const tr = t.seats[i].town.trader, H = D.raw.sea.catch.byHand, marks = ((tr && tr.hand) || []).slice(), n = marks.length ? groundLine(t, tr.fishing)[tr.face - 1] : 0;
    return { left: H.casts - marks.length, marks, face: marks.length ? tr.face : 0, crates: shareOf(n, marks), tonight: marks.length ? handCatch(n, marks) : 0 };
  }

  /** The fish you see come up with a cast today: { fish, big }. A big one is the good day's (byHand.big). */
  function castFish(t, i, gear, mark) {
    const tr = t.seats[i].town.trader, H = D.raw.sea.catch.byHand, G = H.big;
    const big = gear === G.gear && mark === G.mark && tr.face >= G.face && G.grounds.includes(tr.fishing);
    return { fish: big ? G.fish : H.fish[tr.fishing][gear], big };
  }

  /**
   * The fishing boat (Law 17, data/sea.json catch): one worker takes it out onto
   * the town's own water for some days, rolls a die for the catch each night it
   * lies there, and is home with the hold on the last. It is a trader's trip in
   * every other way: the food, the packaging, the upkeep, the hour and the
   * loading, the worker gone, and one at a time.
   */
  function fish(t, i, a) {
    const s = t.seats[i], town = s.town, r = t.round, mode = transportMode(D.raw.sea.catch.modes[0]), T = D.raw.transport.trader;
    if (!t.transport) return bad(town, r, 'This game was set before fishing boats.');
    const kept = keptHome(t, town);
    if (kept) return bad(town, r, kept);
    const code = fishingWater(town);
    if (!code) return bad(town, r, `A ${mode.name} works the water beside the town, and there is none here.`);
    if (!E.ownedBuilding(town, mode.requires)) return bad(town, r, `A ${mode.name} puts out from a ${D.name('building', mode.requires)}, and your town has none.`);
    const days = Number(a.days) || 1, most = fishingDays(code, t);
    if (!(Number.isInteger(days) && days >= 1 && days <= most)) return bad(town, r, `A ${mode.name} stays out from 1 to ${most} days.`);
    const water = TE.homeWater(s.place, code), stop = TE.stoppedBy(t, mode.id, water);
    if (stop) return bad(town, r, `A ${mode.name} cannot put out: ${stop.from} holds it for ${stop.rounds} more round${stop.rounds === 1 ? '' : 's'}.`);
    const meals = Math.ceil(days / T.daysPerMeal), need = { [T.meal]: meals };
    for (const p of mode.packaging || []) need[p.commodity] = (need[p.commodity] || 0) + p.qty;
    const short = Object.entries(need).filter(([k, n]) => (town.stock[k] || 0) < n);
    if (short.length) return bad(town, r, `Short of ${short.map(([k, n]) => `${n} ${D.name('commodity', k)}`).join(', ')}.`);
    const price = town.vehicles.includes(mode.id) ? 0 : mode.buyCost;
    if (price > town.coin) return bad(town, r, `A ${mode.name} costs ${price}${R.currency.symbol} to buy.`);
    if (!E.spendHours(town, 1 + (mode.effortToLoad || 0))) return false;
    for (const [k, n] of Object.entries(need)) { town.stock[k] -= n; if (town.stock[k] <= 0) delete town.stock[k]; }
    if (price) buyVehicle(t, i, mode);
    town.trader = { mode: mode.id, route: null, fishing: code, seat: i, from: s.place, to: s.place, at: null, legsLeft: days, plan: Array.from({ length: days }, () => []), progress: 0, pack: { stock: {}, coin: 0 }, escort: null, packaging: (mode.packaging || []).map((p) => ({ ...p })) };
    town.log.push({ round: r, kind: 'good', text: `The ${mode.name} puts out to fish for ${days} day${days === 1 ? '' : 's'}, with ${meals} ${D.name('commodity', T.meal)} for the hand aboard.` });
    return true;
  }

  /** A night on the fishing ground: the die, and the catch into the hold as far as there is room. */
  function catchNight(t, town, tr) {
    const S = D.raw.sea.catch, hand = tr.hand && tr.hand.length ? tr.hand : null, die = groundLine(t, tr.fishing)[hand ? tr.face - 1 : Math.floor(t.rng() * 6)];
    const n = hand ? handCatch(die, hand) : die, kg = D.byId.commodity.get(S.fish).massKg;
    delete tr.hand; delete tr.face;
    const got = Math.min(n, Math.floor((transportMode(tr.mode).capacity - kgOf(tr.pack.stock)) / kg));
    if (got > 0) tr.pack.stock[S.fish] = (tr.pack.stock[S.fish] || 0) + got;
    town.log.push({ round: t.round, kind: got ? 'good' : '', text: got ? `The nets come up with ${got} ${D.name('commodity', S.fish)}.` : 'The nets come up empty.' });
  }

  /**
   * Upkeep (Law 9.7.3): coin for each round a vehicle is on its way, out of the
   * town's purse. What the purse cannot pay is owed and settled at Feeding, as a
   * toll is under P-27.
   */
  function upkeepNight(t, town, tr) {
    const mode = transportMode(tr.mode), owed = t.transport ? mode.upkeep || 0 : 0;
    if (!owed) return;
    const paid = Math.min(owed, Math.max(0, town.coin));
    town.coin -= paid;
    town.log.push({ round: t.round, kind: 'bad', text: `Upkeep of the ${mode.name}: ${paid}${R.currency.symbol}${paid < owed ? ` of ${owed}${R.currency.symbol}; the rest is owed` : ''}.` });
    if (paid < owed) (town.tollDebts = town.tollDebts || []).push({ owner: null, coin: owed - paid, what: `Upkeep owed on the ${mode.name}` });
  }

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
    if (mode.requires !== 'none') {
      if (!t.transport) return bad(town, r, `A ${mode.name} needs a ${mode.requires}, and a town cannot build one yet.`);
      const lacks = TE.missing(t, i, mode.id, route);
      if (lacks.length) return bad(town, r, lacks.map((x) => x.text).join(' '));
    }
    const stop = TE.stoppedBy(t, mode.id, route);
    if (stop) return bad(town, r, `A ${mode.name} cannot set out: ${stop.from} holds it for ${stop.rounds} more round${stop.rounds === 1 ? '' : 's'}.`);
    const plan = tripLegs(t, i, route.id, mode.id, s.place);
    if (plan === null) return bad(town, r, `A ${mode.name} cannot cross that ground.`);
    const legs = plan.length;
    const kept = keptHome(t, town);
    if (kept) return bad(town, r, kept);

    const load = Object.fromEntries(bundle(a.load).filter(([k]) => k !== 'coin'));
    const coin = Number((a.load || {}).coin) || 0;
    const T = D.raw.transport.trader;
    const { meals, foodKg, wrap, fuel, fuelKg, weight } = tripLoad(mode.id, legs, load, coin, fuelHexes(t, route));
    if (weight > mode.capacity) return bad(town, r, `That is ${kgText(kgOf(load, coin))} of cargo and coin, ${kgText(foodKg)} of food for ${2 * legs} days on the road there and back${fuelKg ? `, ${kgText(fuelKg)} of fuel` : ''} and ${kgText(wrap)} of packaging, ${kgText(weight)} in all, and a ${mode.name} carries ${kgText(mode.capacity)}.`);
    if (coin > town.coin) return bad(town, r, 'You do not hold that much coin.');
    const need = {};
    for (const [k, n] of Object.entries(load)) need[k] = (need[k] || 0) + n;
    need[T.meal] = (need[T.meal] || 0) + meals;
    for (const [k, n] of Object.entries(fuel)) need[k] = (need[k] || 0) + n;
    for (const p of mode.packaging || []) need[p.commodity] = (need[p.commodity] || 0) + p.qty;
    const short = Object.entries(need).filter(([k, n]) => (town.stock[k] || 0) < n);
    if (short.length) return bad(town, r, `Short of ${short.map(([k, n]) => `${n} ${D.name('commodity', k)}`).join(', ')} (${fuelKg ? 'fuel there and back and ' : ''}packaging goes with the cargo).`);
    /* Law 11.3.2A: an escort is a hireling from the town's inn, for a flat fee, eating nothing; a soldier of the town is not played yet. */
    let escort = null;
    if (a.escort) {
      escort = (R.hirelings.options || []).find((h) => h.id === a.escort);
      if (!escort) return bad(town, r, `No such hireling: ${a.escort}. The inn hires ${R.hirelings.options.map((h) => h.id).join(', ')}.`);
      if (!E.ownedBuilding(town, 'inn')) return bad(town, r, 'A hireling is hired at an inn, and this town has none.');
      if (town.coin < escort.coinPerJourney + coin) return bad(town, r, `A ${escort.name} costs ${escort.coinPerJourney}${R.currency.symbol} for the journey.`);
    }
    const owns = town.vehicles.includes(mode.id);
    const price = mode.buyCost && !owns ? mode.buyCost : 0;
    if (price && town.coin < price + coin) return bad(town, r, `A ${mode.name} costs ${price}${R.currency.symbol} to buy.`);
    const hours = 1 + (mode.effortToLoad || 0);
    /* A toll an event card put on a place is paid at the gate, on the cargo,
       out of the town's own purse - here the toll for LEAVING this place. The
       one for entering the far place is paid there, out of the pack (R-76). */
    const gate = TE.tollFor(t, s.place, load);
    if (gate && coin + price + gate > town.coin) return bad(town, r, `There is a toll of ${gate}${R.currency.symbol} on this cargo and you cannot pay it.`);
    if (!E.spendHours(town, hours)) return false;
    town.coin -= gate;
    if (gate) town.log.push({ round: r, kind: 'bad', text: `Toll at the gate: ${gate}${R.currency.symbol}.` });

    for (const [k, n] of Object.entries(need)) { town.stock[k] -= n; if (town.stock[k] <= 0) delete town.stock[k]; }
    town.coin -= coin + (escort ? escort.coinPerJourney : 0);
    if (price) buyVehicle(t, i, mode);
    town.trader = { mode: mode.id, route: route.id, seat: i, from: s.place, to, at: null, legsLeft: legs, plan, progress: 0, pack: { stock: load, coin }, escort: escort ? { id: escort.id, name: escort.name, strength: escort.strength } : null, packaging: (mode.packaging || []).map((p) => ({ ...p })) };
    town.log.push({ round: r, kind: 'good', text: `Loaded a ${mode.name} for ${to}: ${describe({ ...load, coin })}; ${hours}h; ${legs} day${legs === 1 ? '' : 's'} on the road.` });
    if (freshTeam(town, mode.id)) { town.civic.relayUsed = true; town.log.push({ round: r, kind: 'good', text: `The ${mode.name.toLowerCase()} goes out behind the fresh team from the stables: 1 more pace today.` }); }
    if (escort) town.log.push({ round: r, kind: '', text: `A ${escort.name} hired at the inn goes with the trader for ${escort.coinPerJourney}${R.currency.symbol} and eats nothing.` });
    town.log.push({ round: r, kind: '', text: `The trader packed ${meals} ${D.name('commodity', T.meal)} for the road there and back (${kgText(foodKg)}) and eats nothing at home while away.` });
    if (fuelKg) town.log.push({ round: r, kind: '', text: `Fuel for ${2 * route.ground.length} hexes there and back: ${describe(fuel)} (${kgText(fuelKg)}).` });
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
    const plan = tripLegs(t, i, tr.route, tr.mode, from), legs = plan ? plan.length : 0;
    if (!legs) return bad(town, t.round, `A ${transportMode(tr.mode).name} cannot go home along ${tr.route}.`);
    /* Leaving the far place by road pays any card's toll there, out of the pack (R-76). */
    cardToll(t, i, tr, from, 'leaving');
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
    if (!marketAt(t, a.at)) {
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
      buildings: [{ id: 'market' }], specialists: town.specialists, log: [], onGap: town.onGap, freight: freightAt(t, tr),
    };
    const ok = E.trade(proxy, a.id, qty, a.kind);
    tr.pack.coin = proxy.coin;
    for (const l of proxy.log) town.log.push({ ...l, text: `${a.at}: ${l.text}` });
    return ok;
  }

  /** The building whose freight a trader may buy where they stand (transport.json freight): the one their vehicle needs, or null. */
  function freightAt(t, tr) {
    if (!t.freight || !tr || tr.at === null || tr.at === undefined) return null;
    return freightOf(t, tr.mode, tr.at);
  }

  /** The same for a mode at a place nobody has reached yet, for a plan. */
  function freightOf(t, mode, place) {
    const m = t.freight && transportMode(mode), extra = D.raw.transport.freight.extra;
    return m && extra[m.requires] && marketAt(t, place) && !(m.landsAnywhere && !TE.standsAt(t, place, m.requires)) ? m.requires : null;
  }

  const mode_capacity = (tr) => transportMode(tr.mode).capacity;

  /**
   * A card's toll on a trader at a gate (New Tolls: "to enter or leave"), paid
   * out of the pack. What the pack cannot pay is owed under P-27 and settled by
   * the town at Feeding - owed to nobody, since a card's toll has no owner.
   */
  function cardToll(t, i, tr, place, way) {
    const owed = TE.tollFor(t, place, tr.pack.stock);
    if (!owed) return;
    const town = t.seats[i].town, paid = Math.min(owed, tr.pack.coin);
    tr.pack.coin -= paid;
    town.log.push({ round: t.round, kind: 'bad', text: `Toll ${way} ${place}: ${paid}${R.currency.symbol}${paid < owed ? ` of ${owed}${R.currency.symbol} (the pack ran out of coin; the rest is owed)` : ''}.` });
    if (paid < owed) (town.tollDebts = town.tollDebts || []).push({ owner: null, coin: owed - paid });
  }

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
      if (s.quiet || !tr || tr.at !== null) continue;
      const route = TE.wayOf(tr);
      upkeepNight(t, town, tr);
      const stop = TE.stoppedBy(t, tr.mode, route);
      if (stop) { town.log.push({ round: t.round, kind: 'bad', text: `Trader held on the road to ${tr.to} by ${stop.from}: no leg tonight.` }); continue; }
      tr.progress = (tr.progress || 0) + TE.paceTonight(t, tr.mode, route, i);
      if (tr.progress < 1) { town.log.push({ round: t.round, kind: 'bad', text: `Trader slowed on the road to ${tr.to}: half a leg tonight.` }); continue; }
      tr.progress = 0;
      if (tr.fishing) {
        catchNight(t, town, tr);
        tr.legsLeft -= 1;
        TE.discover(t, i, tr, 0);
        if (tr.legsLeft > 0) { town.log.push({ round: t.round, kind: '', text: `The ${transportMode(tr.mode).name} is out fishing: ${tr.legsLeft} day${tr.legsLeft === 1 ? '' : 's'} to go.` }); continue; }
        unload(t, town, tr);
        continue;
      }
      /* One day leg - and, where it ends within reach of the town's own lit lighthouse, a second on through the night with no lantern (Law 8, Night legs). */
      for (let night = false; ; night = true) {
        const hexes = (tr.plan || [])[tr.plan.length - tr.legsLeft] || [];
        const line = TE.onRail(tr.mode) ? 'rail' : 'road';
        for (const p of TE.legToll(t, tr, hexes)) {
          town.log.push({ round: t.round, kind: 'bad', text: `Toll to ${t.seats[p.owner].name} for their ${line}: ${p.paid}${R.currency.symbol}${p.paid < p.owed ? ` of ${p.owed}${R.currency.symbol} owed (the pack ran out of coin)` : ''}.` });
          t.seats[p.owner].town.log.push({ round: t.round, kind: 'good', text: `${p.paid}${R.currency.symbol} ${line} toll from ${s.name}'s trader.` });
          /* P-27: what the pack could not pay is owed, and the town settles it at Feeding. */
          if (p.paid < p.owed) (town.tollDebts = town.tollDebts || []).push({ owner: p.owner, coin: p.owed - p.paid });
        }
        tr.legsLeft -= 1;
        /* Where a leg ends on the road, the discovery roll (Law 11.1), or the lair on the hex. */
        if (tr.legsLeft > 0) TE.discover(t, i, tr, hexes[hexes.length - 1]);
        if (night || !(tr.legsLeft > 0) || town.trader !== tr || !TE.inLight(t, i, tr)) break;
        town.log.push({ round: t.round, kind: 'good', text: `The lighthouse is lit: the ${transportMode(tr.mode).name.toLowerCase()} sails on through the night.` });
      }
      if (town.trader !== tr) continue;
      if (tr.legsLeft > 0) { town.log.push({ round: t.round, kind: '', text: `Trader on the road to ${tr.to}: ${tr.legsLeft} day${tr.legsLeft === 1 ? '' : 's'} to go.` }); continue; }
      /* The last leg enters the place: a card's toll there is paid on the way in (R-76). */
      cardToll(t, i, tr, tr.to, 'entering');
      if (tr.to !== s.place) { tr.at = tr.to; town.log.push({ round: t.round, kind: 'good', text: `Trader reaches ${tr.to}.` }); continue; }
      unload(t, town, tr);
    }
  }

  /** Home: the pack and the packaging go into the stockpile, and the worker is a worker again. */
  function unload(t, town, tr) {
    for (const [k, n] of Object.entries(tr.pack.stock)) town.stock[k] = (town.stock[k] || 0) + n;
    for (const p of tr.packaging) town.stock[p.commodity] = (town.stock[p.commodity] || 0) + p.qty;
    town.coin += tr.pack.coin;
    town.log.push({ round: t.round, kind: 'good', text: `${tr.fishing ? `${transportMode(tr.mode).name} in` : 'Trader home'} with ${describe({ ...tr.pack.stock, coin: tr.pack.coin })}; packaging back in the stockpile.` });
    town.trader = null;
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
      const to = d.owner === null ? null : t.seats[d.owner];
      if (to) to.town.coin += paid;
      const unrest = Math.floor((d.coin - paid) / per);
      town.unrest += unrest;
      town.log.push({ round: t.round, kind: 'bad', text: `${d.what || `Toll owed${to ? ` to ${to.name}` : ' at a gate'}`}: paid ${paid}${R.currency.symbol} of ${d.coin}${R.currency.symbol}${unrest ? `; ${unrest} unrest for the rest` : ''}.` });
      if (paid && to) to.town.log.push({ round: t.round, kind: 'good', text: `${paid}${R.currency.symbol} road toll owed by ${s.name}'s town, paid.` });
    }
    town.tollDebts = [];
  }

  /* ------------------------------------------------------------ the bank */

  /*
   * P-44, with R-127's answer (Law 9.6A). A town's account is `town.bank`:
   * `deposit`, coin no card can take because it is not in the purse, and
   * `debts`, one { step, round } per debt chit on the ladder. Depositing,
   * drawing out, borrowing and repaying are done at your own bank in the
   * Actions phase and cost no hours. The ladder is read, never worked out:
   * rules.json bank.ladder[step] is what a chit owes.
   */
  const BK = R.bank;
  const account = (town) => (town.bank = town.bank || { deposit: 0, debts: [] });
  const owes = (d) => BK.ladder[Math.min(d.step, BK.ladder.length - 1)];
  function lendsBefore() {
    const [file, ...path] = String(BK.lendsBefore).split('.');
    return path.reduce((o, k) => (o == null ? o : o[k]), D.raw[file]);
  }
  function banking(t, i, a) {
    const town = t.seats[i].town, sym = R.currency.symbol;
    if (!BK) return bad(town, t.round, 'This game has no bank.');
    if (!E.ownedBuilding(town, 'bank')) return bad(town, t.round, 'You need a finished Bank.');
    const acc = account(town), n = Math.floor(Number(a.coin));
    switch (a.kind) {
      case 'deposit':
        if (!(n > 0)) return bad(town, t.round, 'Say how much coin to put on deposit.');
        if (town.coin < n) return bad(town, t.round, `You have ${town.coin}${sym} in the purse.`);
        town.coin -= n; acc.deposit += n;
        town.log.push({ round: t.round, kind: '', text: `${n}${sym} put on deposit at the bank (${acc.deposit}${sym} there now). No card can take it.` });
        return true;
      case 'draw-out':
        if (!(n > 0)) return bad(town, t.round, 'Say how much coin to draw out.');
        if (acc.deposit < n) return bad(town, t.round, `You have ${acc.deposit}${sym} on deposit.`);
        acc.deposit -= n; town.coin += n;
        town.log.push({ round: t.round, kind: '', text: `${n}${sym} drawn out of the bank (${acc.deposit}${sym} left on deposit).` });
        return true;
      case 'borrow': {
        const stop = lendsBefore();
        if (t.round >= stop) return bad(town, t.round, `The bank lends only before round ${stop}: every loan needs time to be repaid.`);
        if (acc.debts.length >= BK.chitsEach) return bad(town, t.round, `All ${BK.chitsEach} of your debt chits are on the ladder.`);
        acc.debts.push({ step: 0, round: t.round });
        town.coin += BK.loan;
        town.log.push({ round: t.round, kind: '', text: `Borrowed ${BK.loan}${sym}: a debt chit goes on the foot of the ladder, at ${BK.ladder[0]}${sym}. It climbs one figure every Market phase.` });
        return true;
      }
      case 'repay': {
        if (!acc.debts.length) return bad(town, t.round, 'You owe the bank nothing.');
        const k = a.debt === undefined ? 0 : Number(a.debt);
        const d = acc.debts[k];
        if (!d) return bad(town, t.round, 'No such debt chit.');
        const fig = owes(d);
        if (town.coin < fig) return bad(town, t.round, `The chit stands on ${fig}${sym} and you have ${town.coin}${sym}.`);
        town.coin -= fig; acc.debts.splice(k, 1);
        town.log.push({ round: t.round, kind: 'good', text: `Repaid ${fig}${sym} for a loan of ${BK.loan}${sym} taken in round ${d.round}; the chit comes off the ladder.` });
        return true;
      }
    }
    return false;
  }

  /**
   * The Market phase: every chit steps up one figure. In the last one, after
   * the step, every debt is called in - off the deposit, then the purse, then
   * goods sold to the board at its buy price, the dearest unit first. Nothing
   * is scored for those sales; a debt still unpaid bars a tie (leader()).
   */
  function bankNight(t) {
    if (!BK) return;
    const last = t.round >= R.victory.gameLengthRounds, sym = R.currency.symbol;
    for (const s of t.seats) {
      const town = s.town, acc = town.bank;
      if (!acc || !acc.debts.length) continue;
      for (const d of acc.debts) d.step = Math.min(d.step + 1, BK.ladder.length - 1);
      if (!last) continue;
      let due = acc.debts.reduce((n, d) => n + owes(d), 0);
      const fromDeposit = Math.min(due, acc.deposit); acc.deposit -= fromDeposit; due -= fromDeposit;
      const fromPurse = Math.min(due, Math.max(0, town.coin)); town.coin -= fromPurse; due -= fromPurse;
      let sold = 0;
      while (due > 0) {
        const goods = Object.keys(town.stock).filter((k) => town.stock[k] > 0 && D.byId.commodity.get(k));
        if (!goods.length) break;
        const best = goods.map((k) => ({ k, p: E.quote(town, k, 1, 'sell') })).sort((x, y) => y.p - x.p)[0];
        if (!(best.p > 0)) break;
        town.stock[best.k] -= 1; if (!town.stock[best.k]) delete town.stock[best.k];
        sold += best.p; due -= best.p;
      }
      if (due < 0) { town.coin += -due; due = 0; }
      town.log.push({ round: t.round, kind: due ? 'bad' : '', text: `The bank calls its loans in: ${fromDeposit}${sym} off the deposit, ${fromPurse}${sym} from the purse${sold ? `, ${sold}${sym} of goods sold to the board` : ''}${due ? `. ${due}${sym} is still unpaid: this town cannot win a tie` : '. Every debt is paid'}.` });
      acc.debts = [];
      acc.unpaid = due;
    }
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
    if (t.campaign) return storyNight(t);
    travelNight(t);
    /* Idle hands (P-112): at a household table, hours nobody set to work find a job, or are lost, by unrest. */
    if (t.household) t.seats.forEach((s, i) => C.idleHands(t, i));
    /* A quiet town ticks nothing, eats nothing, spoils nothing and pays nothing (the safety net). */
    const awake = t.seats.filter((s) => !s.quiet);
    for (const s of awake) E.productionTick(s.town);
    /* a harbour finished overnight opens its other end in the morning (Law 9.5A.1.1A) */
    TE.freeBerths(t, (seat, kind, text) => gap(t, seat, kind, text));
    for (const s of awake) settleTollDebts(t, s);
    for (const s of awake) soldiersNight(t, s);
    if (t.heroes) global.Heroes.beforeFeeding(t);
    for (const s of awake) E.feedingPhase(s.town);
    if (t.heroes) global.Heroes.night(t, (seat, kind, text) => gap(t, seat, kind, text));
    if (t.quests) global.Quests.night(t, (seat, kind, text) => gap(t, seat, kind, text));
    /* every line's dice are kept for the night just rolled, so the 3D world can show them landing (docs/js/townlife.js) */
    t.marketRolls = {};
    for (const place of Object.keys(t.markets)) {
      const roller = { market: t.markets[place], rng: t.rng, stock: {}, log: [], round: t.round };
      E.rollMarket(roller);
      t.marketRolls[place] = { round: t.round, lines: roller.rolls || [] };
      for (const l of roller.log) note(t, l.text);
    }
    bankNight(t);
    /* Weeds come up on a town nobody tended today (data/flora.json weeds): away with no move made, or quiet. */
    for (const s of t.seats) { s.town.untended = !!(s.quiet || (s.away && !s.live)); E.closeRound(s.town); }
    for (const place of Object.keys(t.markets)) {
      for (const sh of E.ageMarket(t.markets[place])) note(t, `A shove on the market at ${place} has run its rounds and comes back.`);
    }
    TE.ageHolds(t);
    C.nightfall(t);
    for (const c of TE.lapseChoices(t)) note(t, `Choice #${c.id} (${c.card}) was not answered and lapsed.`);
    lapseOffers(t);
    t.first = (t.first + 1) % t.seats.length;
    if (t.seats.some((s) => s.town.over)) {
      t.phase = 'over';
      note(t, `Game over after ${t.round} rounds.`);
      return;
    }
    beginRound(t);
  }

  /**
   * The night at a campaign table: the towns are held still (R-165), so it is the
   * heroes' night, then the story's (docs/js/campaign.js), and the round's end.
   */
  function storyNight(t) {
    const g = (seat, kind, text) => gap(t, seat, kind, text);
    global.Heroes.night(t, g);
    global.Campaigns.night(t, g);
    for (const s of t.seats) { s.town.untended = false; if (!t.campaign.won) E.closeRound(s.town); }
    lapseOffers(t);
    t.first = (t.first + 1) % t.seats.length;
    if (t.campaign.won || t.campaign.lost || t.seats.some((s) => s.town.over)) {
      t.phase = 'over';
      note(t, t.campaign.won ? `The campaign is won in round ${t.round}.` : `Game over after ${t.round} rounds.`);
      return;
    }
    beginRound(t);
  }

  /* ------------------------------------------------------------ reading it */

  function scores(t) {
    return t.seats.map((s) => ({ name: s.name, ...E.score(s.town), ...(s.town.bank && s.town.bank.unpaid ? { unpaid: s.town.bank.unpaid } : {}) }));
  }

  global.Table = { dealCard, bank: { owes: (d) => owes(d), lendsBefore, account }, wild: { catchWhy, catchSpare, tameable, regionOf: wildRegionOf, regions: wildRegions, kinds: wildKinds, count: wildCount, game: wildGame, starting: wildStarting, heads: wildHeads, carrying: wildCarrying, share: wildShare, breedingStock, why: wildWhy, rangeKm2: wildRangeKm2 }, newTable, freeTown, marketAt, act, offersOf, dealProblem, describeDeal: describe, pass, callTime, wait, goAway, cannotAct, turnOrder, scores, leader, canReach, legsFor, planLegs, tripLegs, fuelHexes, freightAt, freightOf, fishingWater, fishingDays, handCatch, castWhy, castsToday, castFish, missing: (t, i, m, r) => TE.missing(t, i, m, r), railsOf: (t, id) => TE.railsOf(t, id), tripLoad, routeBetween, roadsOf: (t, id) => TE.roadsOf(t, id), roadCost: (c) => TE.roadCost(c), MODES };
})(typeof window !== 'undefined' ? window : globalThis);
