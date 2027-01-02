/*
 * game1 engine — the rules, with no DOM in sight.
 *
 * This is a single-town, single-player slice of the board game: roll effort,
 * allocate it to jobs, put up buildings, feed everyone at the end of the round.
 * It exists so that the numbers in data/ can be felt rather than argued about.
 *
 * What it implements faithfully: effort dice, tool durability, recipe inputs and
 * outputs, fuel choice, maturation, construction tracks with a minimum-rounds
 * floor, storage caps, feeding and unrest, and the whole of data/pricing.json —
 * the blue, red, green and ochre dice, the swing ruler, and the four kinds of good that
 * every market line remembers between rounds.
 *
 * What it fakes, and where the tabletop rule differs, is marked SIMPLIFIED.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const R = D.rules;

  /* ---------------------------------------------------------------- random */

  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const dieSize = (die) => parseInt(String(die).slice(1), 10);
  const stepDie = (die, steps) => {
    const ladder = R.effort.dieLadder;
    const i = ladder.indexOf(die);
    if (i < 0) return die;
    return ladder[Math.max(0, Math.min(ladder.length - 1, i + steps))];
  };

  /* ----------------------------------------------------------------- setup */

  /* The ground the opening town stands on, and separately the water beside it.
     Coast used to be the fourth entry in this list and did both jobs at once,
     which is exactly why it stopped being a terrain: the edge of the water is a
     relationship, not a kind of ground (data/terrain.json siting.waterside). So
     the town has ground, and it has a list of the water its tile touches, and a
     dock asks the second question rather than the first. */
  const STARTING_TERRAIN = ['grassland', 'forest', 'hills'];
  const STARTING_WATERS = ['shallow-water'];
  const STARTING_DEPOSITS = ['clay-bed', 'coal-seam', 'iron-deposit'];

  /** Does the water beside this town answer for the kind a site asks for? */
  function waterside(state, need) {
    if (!need) return true;
    const want = ((D.siting || {}).waterside || {}).kinds || {};
    const list = want[need] || [];
    return (state.waters || []).some((w) => list.indexOf(w) !== -1);
  }

  function newGame(options) {
    const opts = options || {};
    const peopleId = opts.peopleId || 'human';
    const people = D.byId.people.get(peopleId);
    const seed = opts.seed || Math.floor(Math.random() * 1e9);

    const state = {
      seed,
      rng: mulberry32(seed),
      round: 0,
      peopleId,
      coin: R.currency.startingAmount,
      workers: people.startingWorkers,
      /* Beds: every worker the town has room for. The starting workers' own, then
         whatever each finished housing adds. A bed a card, sickness or hunger
         emptied stays a bed, and fills again one a round in a fed town (P-34,
         rules.json population.refillPerRound). */
      beds: people.startingWorkers,
      specialists: [],
      /* The hero is one more mouth whenever they are in their own town
         (rules.json upkeep.food.atHome). The town engine does not move the hero
         about, so it counts them at home every round, which is the dearer case. */
      heroAtHome: true,
      unrest: 0,
      /* The score, kept as it is earned (data/score.json): the V columns of the
         player board, split by the condition each point was scored under. A
         point once scored is never taken off. */
      points: { prosperity: 0, industry: 0, network: 0, renown: 0 },
      /* Deeds the town's score has given its hero as fame (score.json fame):
         one each time the tens column moves. The town engine has no hero record,
         so it counts them here for whoever plays the hero. */
      fameDeeds: 0,
      /* A place may say what ground its town stands on (data/places.json
         `ground`); a town on its own, or at a place that says nothing, gets the
         common start. */
      terrain: (opts.ground && opts.ground.terrain || STARTING_TERRAIN).slice(),
      waters: (opts.ground && opts.ground.waters || STARTING_WATERS).slice(),
      deposits: (opts.ground && opts.ground.deposits || STARTING_DEPOSITS).slice(),
      // Deliberately under the starting storage cap — a town that begins in
      // overflow just bleeds goods before the player has made a single choice.
      // The grain is sized to bridge the gap to a first harvest: build a farm,
      // sow, wait three rounds. Start with less and the opening is unwinnable.
      /* A people may bring something of its own on top of the common stock:
         a dwarf town brings the makings of its first mine (P-28). */
      stock: Object.entries(people?.startingStock || {}).reduce(
        (st, [k, n]) => ((st[k] = (st[k] || 0) + n), st), Object.assign({}, R.population.startingStock)),
      buildings: [{ uid: 1, id: 'town-hall' }, { uid: 2, id: 'hut' }],
      sites: [],
      tools: [
        { uid: 1, id: 'axe', size: 'small', wear: 0 },
        { uid: 2, id: 'shovel', size: 'small', wear: 0 },
      ],
      pending: [],
      /* new stock (data/husbandry.json): animals caught alive, penned and not yet tame; and the ones on the rope, caught by hand and not yet penned */
      taming: [],
      led: [],
      dice: [],
      effort: 0,
      effortSpent: 0,
      modifiers: [],
      event: null,
      /* The market this town trades at. It is NOT part of the town: a market is
         a place, and every town standing at that place trades at the same one -
         the same prices, the same board stock, the same depletion grids. A game
         at one table passes the same market to every seat (docs/js/table.js);
         a sandbox on its own gets a market of its own. Keeping it outside the
         town is what lets a second market be added later for arbitrage without
         taking the town apart again. */
      market: opts.market || null,
      log: [],
      uid: 100,
      over: false,
    };

    /* Seats at one table share one stream of dice, so a seed replays the whole
       table - not each town on a private stream that happens to start alike. */
    if (opts.rng) state.rng = opts.rng;
    if (!state.market) state.market = newMarket('home', state.rng);
    for (const t of state.tools) t.max = toolMax(t);
    /* The town's woods and weeds (data/flora.json): one wood for every forest
       hex in its ground, full grown, in the zone its place's latitude gives. */
    state.zone = opts.zone || zoneAt(opts.earth ? opts.earth.lat : null);
    state.woods = state.terrain.filter((x) => x === woodsRule().fromTerrain).map(() => newWood(state, false)).filter(Boolean);
    state.weeds = 0;

    log(state, 'head', `${people.name} settle a new valley. Seed ${seed}.`);
    log(state, '', 'Press "Start round" to roll for labour.');
    return state;
  }

  const nextUid = (s) => ++s.uid;

  /* ---------------------------------------------------------------- woods and weeds */

  /*
   * THE WOODS (data/flora.json woods; Book I, What the ground offers). A wood
   * is a forest hex's tree tokens. Each slot is a number: 0 a grown tree, n > 0
   * a sapling with n rounds still to grow, -1 a felled tree's empty room. Every
   * night a wood puts up one sapling for every `seedTrees` grown trees, into its
   * empty room, and its saplings grow a round. Felling takes a grown tree, never
   * a sapling. When the last token goes the wood is gone and its hex is
   * grassland, for good: nothing seeds bare ground. No dice are read, so the
   * woods never move a game's stream of dice.
   *
   * SIMPLIFIED: the twin has no board, so it cannot see the forest hexes round a
   * lumber camp. It gives a town whose camp is finished `campWoods` more woods,
   * each a full wood of its own, and felling at the camp draws on them.
   */
  const flora = () => D.raw.flora || {};
  const woodsRule = () => flora().woods || { seedTrees: 2, fromTerrain: 'forest', becomes: 'grassland', campWoods: 0 };
  const weedsRule = () => flora().weeds || null;
  const GROWN = 0, FELLED = -1;

  /** A place's zone: the first whose maxLat is not less than its distance from the equator; with no latitude, temperate. */
  function zoneAt(lat) {
    const zones = flora().zones || [];
    if (lat === null || lat === undefined || !zones.length) return (zones.find((z) => z.id === 'temperate') || zones[0] || { id: 'temperate' }).id;
    return (zones.find((z) => Math.abs(lat) <= z.maxLat) || zones[zones.length - 1]).id;
  }
  const zoneOf = (id) => (flora().zones || []).find((z) => z.id === id) || null;
  /** Rounds a sapling takes to grow, in this town's zone; null where no tree grows. */
  function saplingRounds(state) { const z = zoneOf(state.zone); return z ? z.saplingRounds : 3; }
  function treeTokens() {
    const t = D.byId.terrain && D.byId.terrain.get(woodsRule().fromTerrain);
    return (t && t.treeTokens) || 6;
  }
  function newWood(state, camp) {
    if (saplingRounds(state) === null) return null;
    return { uid: nextUid(state), camp: !!camp, slots: new Array(treeTokens()).fill(GROWN) };
  }
  /** A wood a player plants (docs/js/botany.js, P-119): one sapling on the town's grassland, or beside the last one planted. One tree alone seeds nothing (woods.seedTrees); two do. It grows, seeds and is felled like any other. The twin keeps kinds of ground and not hexes, so the grassland is not used up. */
  function plantWood(state, species) {
    const old = (state.woods || []).find((x) => x.planted && x.slots.includes(FELLED)), w = old || newWood(state), from = woodsRule().fromTerrain;
    if (!w || !state.terrain.includes(woodsRule().becomes)) return null;
    if (!state.terrain.includes(from)) state.terrain.push(from);
    if (!old) { w.slots.fill(FELLED); w.planted = []; (state.woods = state.woods || []).push(w); }
    const k = w.slots.indexOf(FELLED);
    w.slots[k] = saplingRounds(state); w.planted[k] = species;
    return { wood: w, first: !old };
  }
  const grownIn = (w) => w.slots.filter((x) => x === GROWN).length;
  const saplingsIn = (w) => w.slots.filter((x) => x > 0).length;
  const tokensIn = (w) => w.slots.filter((x) => x !== FELLED).length;
  /** Grown trees a forester would fell: those beyond each wood's seed trees. */
  const spareTrees = (state) => (state.woods || []).reduce((n, w) => n + Math.max(0, grownIn(w) - woodsRule().seedTrees), 0);

  /**
   * Why a standing order or a computer player would not run this job, or null.
   * They fell like a forester: only beyond the seed trees, and they never clear
   * a wood. A player at the table may do either.
   */
  function forester(state, recipe) {
    if (recipe.wood === 'fell' && !spareTrees(state)) return `every wood is down to its ${woodsRule().seedTrees} seed trees`;
    if (recipe.wood === 'clear') return 'a forester never clears a wood';
    return null;
  }

  /** The wood a felling takes from: the one asked for if it has a grown tree, else the one with the most. */
  function woodFor(state, uid) {
    const ws = (state.woods || []).filter((w) => grownIn(w) > 0);
    return ws.find((w) => w.uid === uid) || ws.sort((a, b) => grownIn(b) - grownIn(a) || a.uid - b.uid)[0] || null;
  }

  /** A wood with no token left is gone; a wood on the town's own ground leaves grassland behind it. */
  function loseWood(state, w) {
    state.woods = state.woods.filter((x) => x !== w);
    const rule = woodsRule();
    if (w.planted && state.woods.some((x) => !x.camp)) { log(state, 'bad', 'The last tree of a wood you planted is gone, and its ground is grassland again.'); return; }
    if (!w.camp) {
      const k = state.terrain.indexOf(rule.fromTerrain);
      if (k >= 0) state.terrain[k] = rule.becomes;
    }
    log(state, 'bad', `The last tree is gone: ${w.camp ? 'a wood by the lumber camp' : "the town's wood"} is ${D.name('terrain', rule.becomes).toLowerCase()} now, and it will never grow back.`);
  }

  /** Fell one grown tree (opts.wood, opts.slot pick which; otherwise the fullest wood's first). */
  function fell(state, opts) {
    const w = woodFor(state, opts && opts.wood);
    if (!w) return null;
    let k = opts && opts.slot !== undefined && w.slots[opts.slot] === GROWN && (!opts.wood || opts.wood === w.uid) ? opts.slot : w.slots.indexOf(GROWN);
    w.slots[k] = FELLED;
    if (!tokensIn(w)) loseWood(state, w);
    return { wood: w, slot: k, grown: grownIn(w), saplings: saplingsIn(w) };
  }

  /** Clear one wood on the town's own ground: every token off, saplings and all. */
  function clearWood(state, opts) {
    const ws = (state.woods || []).filter((w) => !w.camp);
    const w = ws.find((x) => opts && x.uid === opts.wood) || ws.sort((a, b) => tokensIn(a) - tokensIn(b) || a.uid - b.uid)[0];
    if (!w) return null;
    const n = tokensIn(w);
    w.slots.fill(FELLED);
    loseWood(state, w);
    return n;
  }

  /** The Production phase's part for the woods: saplings grow a round, then the grown trees seed the empty room. */
  function woodsNight(state) {
    const rounds = saplingRounds(state);
    if (!state.woods || !state.woods.length || rounds === null) return;
    let sprouted = 0, grew = 0;
    for (const w of state.woods) {
      for (let k = 0; k < w.slots.length; k++) if (w.slots[k] > 0) { w.slots[k] -= 1; if (w.slots[k] === GROWN) grew++; }
      let seeds = Math.floor(grownIn(w) / woodsRule().seedTrees);
      for (let k = 0; k < w.slots.length && seeds > 0; k++) if (w.slots[k] === FELLED) { w.slots[k] = rounds; seeds--; sprouted++; }
    }
    if (sprouted || grew) {
      const g = state.woods.reduce((n, w) => n + grownIn(w), 0), sp = state.woods.reduce((n, w) => n + saplingsIn(w), 0);
      log(state, 'good', `The woods: ${[sprouted ? `${UI.plural(sprouted, 'new sapling')}` : '', grew ? `${UI.plural(grew, 'sapling')} grown into ${grew === 1 ? 'a tree' : 'trees'}` : ''].filter(Boolean).join(', ')} (${UI.plural(g, 'tree')} and ${UI.plural(sp, 'sapling')} standing).`);
    }
  }

  /**
   * THE WEEDS (data/flora.json weeds; Book I, What the ground offers). At the
   * end of the round one comes up if the town was left untended today (the
   * table sets `untended`: its player away and made no move, or quiet); one more
   * once there are `spreadFrom` of them, whoever is at the table; every pasture
   * grazes some away.
   */
  function weedsNight(state) {
    const W = weedsRule();
    if (!W) return;
    const was = state.weeds || 0;
    let n = was;
    if (state.untended) n += W.perUntendedDay;
    if (was >= W.spreadFrom) n += 1;
    n -= countBuilding(state, 'pasture') * W.grazedPerPasture;
    /* what the town planted (docs/js/botany.js, P-119): a hedge keeps weeds off, a plant run wild brings them */
    if ((state.hedges || state.runWild) && global.Botany) n += global.Botany.weedsBy(state);
    n = Math.max(0, Math.min(W.max, n));
    state.untended = false;
    if (n === was) return;
    state.weeds = n;
    if (n > was) log(state, 'bad', `Weeds: ${n > was + 1 ? `${n - was} more come up` : 'one more comes up'} on the town's ground (${n}${n >= W.max ? ', as many as there can be' : ''})${was >= W.spreadFrom ? ' - they are seeding themselves now' : ''}.`);
    else log(state, 'good', `The pasture's animals graze the weeds down to ${n}.`);
  }

  /**
   * How much wear a tool has in it, and it no longer depends on its size.
   *
   * A size used to multiply durability as well as output. It does not: a bigger
   * loom is a FASTER loom, not a longer-lived one - and a multiplied wear number
   * is a number the board's ceiling sweep cannot see, because it never appears in
   * the data at the size it is actually walked at (rules.json tools.$sizesNote).
   */
  function toolMax(tool) {
    const def = D.byId.tool.get(tool.id);
    return def ? def.baseWear : 0;
  }

  function toolOutputMultiplier(tool) {
    const size = R.tools.sizes.find((x) => x.id === tool.size) || R.tools.sizes[0];
    return size.outputMultiplier;
  }

  function log(state, kind, text) {
    state.log.push({ round: state.round, kind, text });
    if (state.log.length > 400) state.log.shift();
  }

  /* ------------------------------------------------------------- inventory */

  const has = (state, id, qty) => (state.stock[id] || 0) >= qty;

  function take(state, id, qty) {
    state.stock[id] = (state.stock[id] || 0) - qty;
    if (state.stock[id] <= 0) delete state.stock[id];
  }

  function give(state, id, qty) {
    state.stock[id] = (state.stock[id] || 0) + qty;
  }

  /* ---------------------------------------------------------------- score */

  const SC = D.raw.score;
  const pointRow = (id) => SC.points.find((p) => p.id === id);

  /**
   * Score n points under a condition, the moment they are earned, as a player
   * walks them onto the V columns. Every time the tens column moves the hero has
   * a deed of fame (score.json fame) - counted as deeds the score has given, so
   * a table or a career can hand them on.
   */
  function addPoints(state, n, condition, why) {
    if (!(n > 0)) return 0;
    if (!state.points) state.points = { prosperity: 0, industry: 0, network: 0, renown: 0 };
    const before = totalPoints(state);
    state.points[condition] = (state.points[condition] || 0) + n;
    const after = totalPoints(state);
    const fame = Math.floor(after / SC.fame.every) - Math.floor(before / SC.fame.every);
    if (fame > 0) state.fameDeeds = (state.fameDeeds || 0) + fame * SC.fame.deeds;
    if (why) log(state, 'good', `+${n} point${n === 1 ? '' : 's'}: ${why}.${fame > 0 ? ` The tens column moves: ${fame * SC.fame.deeds} deed of fame.` : ''}`);
    return n;
  }

  const totalPoints = (state) => Object.values(state.points || {}).reduce((a, b) => a + b, 0);

  /** A good MADE in the town scores, by its kind: luxury, or else tier three (score.json). */
  function make(state, id, qty) {
    give(state, id, qty);
    const c = D.byId.commodity.get(id);
    if (!c || !(qty > 0)) return;
    if (c.category === 'luxury') addPoints(state, qty * pointRow('luxury').scores, 'prosperity', `${qty} ${c.name} made`);
    else if ((c.tags || []).includes('tier3')) addPoints(state, qty * pointRow('tier3').scores, 'industry', `${qty} ${c.name} made`);
  }

  /** Kilograms in the stockpile: every unit at its own massKg. Coin in a town takes no room. */
  function usedKg(state) {
    let kg = 0;
    for (const id in state.stock) {
      const c = D.byId.commodity.get(id);
      kg += (c ? c.massKg : 0) * state.stock[id];
    }
    return kg;
  }

  /** Kilograms the town can store: its free allowance plus every building's storage. */
  /** Every worker the town has a bed for (P-34). A town from before beds were counted has one for every worker it holds. */
  function bedsOf(state) {
    if (state.beds == null) state.beds = state.workers + (state.arriving || 0);
    return state.beds;
  }

  /** How many times over a tool wears this round: Impure Smelt doubles it for one round (state.wearMult). */
  function wearFactor(state) {
    return state.wearMult && state.wearMult.round === state.round ? state.wearMult.value : 1;
  }

  function capacity(state) {
    let cap = R.storage.stockpileFreeKgPerTown;
    for (const b of state.buildings) {
      const def = D.byId.building.get(b.id);
      if (def && def.storage) cap += def.storage;
    }
    return cap;
  }

  const ownedBuilding = (state, id) => state.buildings.some((b) => b.id === id);
  const countBuilding = (state, id) => state.buildings.filter((b) => b.id === id).length;

  /** Usable tool of a given type: the most worn one that still works, so kit wears evenly. */
  function findTool(state, toolId) {
    return state.tools
      .filter((t) => t.id === toolId && t.wear < t.max)
      .sort((a, b) => b.wear - a.wear)[0] || null;
  }

  const hasSpecialist = (state, profId) => state.specialists.includes(profId);

  /**
   * Output multiplier from the player's people.
   *
   * SIMPLIFIED: several traits in peoples.json are written as die-size changes for
   * workers at a particular site ("dwarves roll d8 in a mine"). The prototype rolls
   * one pool of hours for the whole town, so there is no per-site die to step — those
   * traits are approximated as output multipliers here. That mismatch is a real design
   * question, not just an implementation gap: see docs/design/10-open-questions.md.
   */
  function peopleBonus(state, recipe) {
    const isMining = (recipe.site?.building === 'mine' || recipe.site?.building === 'quarry');
    switch (state.peopleId) {
      case 'dwarf':
        if (isMining) return 1.5;
        /* Sun-shy is played as printed (-1 effort), in jobHours, not as a half
           harvest: the twin used to halve every dwarf crop, which is harsher
           than the book (R-68). */
        return 1;
      case 'elf':
        if (recipe.id === 'forage' || recipe.id === 'harvest-herbs') return 2;
        if (recipe.id === 'weave-fine-cloth') return 2;
        if (isMining) return 0.5;
        return 1;
      case 'halfling':
        // Second Breakfast doubles their food bill, so their farming has to more
        // than double to pay for it. 1.5x left them starving in every simulated
        // game; 2.5x is the number the simulator settled on, not a felt guess.
        return recipe.category === 'agriculture' ? 2.5 : 1;
      default:
        return 1;
    }
  }

  /* ------------------------------------------------------------------ jobs */

  /** Pick the first input/output variant the town can actually pay for. */
  /** A plant card's help waiting for this job today (docs/js/botany.js, P-119), or null: a town with none never has one. */
  const plantHelp = (state, q) => (state.boon && global.Botany ? global.Botany.boon(state, q) : null);
  /** What a batch takes, one less of the good a plant card spares it. */
  function eased(state, recipe, list, fuel) {
    const b = plantHelp(state, { job: recipe.id });
    if (!b || !b.less || (b.good === 'fuel') !== !!fuel) return list;
    return list.map((v) => ({ ...v, inputs: v.inputs.map((i) => (fuel || i.commodity === b.good ? { ...i, qty: i.qty - b.less } : i)).filter((i) => i.qty > 0) }));
  }
  function affordableVariant(state, recipe) {
    const list = eased(state, recipe, D.variants(recipe));
    const ok = list.find((v) => v.inputs.every((i) => has(state, i.commodity, i.qty)));
    return { variant: ok || list[0], affordable: Boolean(ok) };
  }

  /** Cheapest fuel option the town holds, or null if it holds none. */
  function affordableFuel(state, recipe) {
    const options = eased(state, recipe, D.fuelOptions(recipe), true);
    if (!options.length) return { needed: false, option: null };
    /* Kindle (docs/js/arcana.js): a fire lit by a spell runs one batch without paying its fuel. */
    if (state.kindled === state.round) return { needed: false, option: null, kindled: true };
    const option = options.find((o) => o.inputs.every((i) => has(state, i.commodity, i.qty)));
    return { needed: true, option: option || null };
  }

  /**
   * Every recipe, with the reasons it cannot be run right now.
   * An empty `blockers` array means "allocate away".
   */
  function jobs(state) {
    return D.recipes.map((recipe) => {
      const blockers = [];
      const site = recipe.site || {};

      if (site.building || site.orBuilding) {
        const okA = site.building ? ownedBuilding(state, site.building) : false;
        const okB = site.orBuilding ? ownedBuilding(state, site.orBuilding) : false;
        const terrainFallback = (site.terrain || []).some((t) => state.terrain.includes(t));
        if (!okA && !okB && !terrainFallback) {
          blockers.push(`needs a ${D.name('building', site.building || site.orBuilding)}`);
        }
      } else if (site.terrain) {
        if (!site.terrain.some((t) => state.terrain.includes(t))) {
          blockers.push(`needs ${site.terrain.map((t) => D.name('terrain', t)).join(' or ')}`);
        }
      }

      /* `orWaterside` is the other half of an `orTerrain`: drawing water needs a
         well, or a marsh, or a river or a lake beside you. */
      if (site.orWaterside && !waterside(state, site.orWaterside) &&
          !(site.building && ownedBuilding(state, site.building)) &&
          !(site.orTerrain || []).some((t) => state.terrain.includes(t))) {
        blockers.push(`needs ${site.orWaterside} water beside the town`);
      }
      if (site.waterside && !waterside(state, site.waterside)) {
        blockers.push(`needs ${site.waterside} water beside the town`);
      }
      /* A hunt takes from the place's game (data/wildlife.json fairTake, P-40): a
         town at a table is handed `state.wild` by docs/js/table.js, which says
         when there is nothing above the breeding stock to take. A town on its
         own has no count, and hunts as it always has. */
      if (state.wild && state.wild.recipes.includes(recipe.id)) {
        const why = state.wild.why(state.huntTarget || null);
        if (why) blockers.push(why);
      }

      if (site.deposit && !state.deposits.includes(site.deposit)) {
        blockers.push(`no ${D.name('deposit', site.deposit)} here`);
      }
      if (site.constructionSite && !state.sites.length) blockers.push('nothing under construction');
      /* A building an event has stopped (Mine Collapse): every copy the town owns halted, no job. */
      const stopped = site.building ? (state.halted || []).filter((h) => h.building === site.building).length : 0;
      if (stopped && stopped >= state.buildings.filter((b) => b.id === site.building).length) {
        blockers.push(`the ${D.name('building', site.building)} is stopped`);
      }
      /* A card has quieted a good at its source (Ley Drought: mana veins yield nothing). */
      const barren = (state.barren || []).find((b) => D.variants(recipe).some((v) => (v.outputs || []).some((o) => o.commodity === b.commodity)));
      if (barren) blockers.push(`${D.name('commodity', barren.commodity)} yields nothing while ${barren.from} stands`);
      /* The twin plays no night legs yet, and a night-leg job needs one (R-78). */
      if (site.nightLeg) blockers.push('only on a night leg, and the twin plays none yet');
      if (site.figure) blockers.push(`needs a ${D.name('figure', site.figure)} on the board`);
      if (site.fieldSlot && !fieldSpace(state)) blockers.push('no free field slot');
      if (site.ripeCrop && !ripeCrop(state, site.ripeCrop)) blockers.push(`no ripe ${D.name('commodity', site.ripeCrop)}`);
      if (site.livestock && !has(state, site.livestock, 1)) blockers.push(`no ${D.name('commodity', site.livestock)}`);
      /* catching alive and taming (data/husbandry.json): from the place's count, into the pasture's room */
      if (recipe.catch) {
        if (!state.wild || !state.wild.catchWhy) blockers.push('only where the wild is counted, at a table');
        else {
          const why = state.wild.catchWhy(state.catchTarget || null, recipe.catch);
          if (why) blockers.push(why);
        }
        if (ownedBuilding(state, 'pasture') && pastureRoom(state) < 1) blockers.push('the pasture is full');
      }
      if (recipe.taming === 'gentle') {
        if (!(state.taming || []).length) blockers.push('no new stock in the pasture to gentle');
        else if (state.gentled === state.round) blockers.push('the new stock has been gentled today');
      }
      /* the woods and the weeds (data/flora.json): a felling needs a grown tree, a clearing a wood on the town's own ground, a weeding weeds */
      if (recipe.wood === 'fell' && !woodFor(state)) blockers.push((state.woods || []).length ? 'only saplings are standing: wait for them to grow' : 'no wood is left standing');
      if (recipe.wood === 'clear' && !(state.woods || []).some((w) => !w.camp)) blockers.push('no wood on the town\'s own ground');
      if (recipe.weeds === 'pull' && !(state.weeds > 0)) blockers.push('no weeds to pull');
      if (recipe.does) { const why = civicWhy(state, recipe); if (why) blockers.push(why); }

      if (recipe.tool && !findTool(state, recipe.tool)) {
        blockers.push(state.tools.some((t) => t.id === recipe.tool) ? `${D.name('tool', recipe.tool)} is worn out` : `needs a ${D.name('tool', recipe.tool)}`);
      }
      if (recipe.specialist && !hasSpecialist(state, recipe.specialist)) {
        blockers.push(`needs a ${D.name('profession', recipe.specialist)}`);
      }

      const { variant, affordable } = affordableVariant(state, recipe);
      /* breeding stops at the pasture's room: Graze Livestock's own "up to the pasture's livestock slots" (husbandry.json room) */
      const growth = livestockIn(variant.outputs) - livestockIn(variant.inputs);
      if (growth > 0 && HB() && pastureRoom(state) < growth) blockers.push(`the pasture is full: room for ${Math.max(0, pastureRoom(state))} more`);
      if (!affordable) {
        const missing = variant.inputs
          .filter((i) => !has(state, i.commodity, i.qty))
          .map((i) => `${i.qty} ${D.name('commodity', i.commodity)}`);
        if (missing.length) blockers.push('short of ' + missing.join(', '));
      }

      const fuel = affordableFuel(state, recipe);
      if (fuel.needed && !fuel.option) blockers.push('no fuel');

      const bonus = optionalTool(state, recipe);
      const hours = jobHours(recipe, bonus) + sunShy(state, recipe);
      if (hours > remainingEffort(state)) blockers.push(`needs ${hours}h of effort`);

      // Jobs whose whole result is prose (brokering a trade, planning a route) cannot
      // be resolved automatically. Sowing looks like one — no immediate output — but
      // it is not: it puts a crop marker on a field, which the engine does track.
      const producesSomething = recipe.outputs?.length || recipe.buildPointsPerHour ||
        recipe.rollTable || recipe.cropStage || recipe.maturationRounds || recipe.wood || recipe.weeds || recipe.catch || recipe.taming || recipe.does;
      if (recipe.brews) blockers.push(`say which ${recipe.brews} to make ("brew <id>")`);
      else if (!producesSomething && recipe.effect) {
        blockers.push('no automatic effect — resolve this one at the table');
      }

      return { recipe, variant, fuel: fuel.option, hours, bonus, blockers, runnable: blockers.length === 0 };
    });
  }

  /** An optional tool speeds a job up or fattens it, but never gates it. */
  function optionalTool(state, recipe) {
    if (!recipe.toolBonus) return null;
    const tool = findTool(state, recipe.toolBonus.tool);
    return tool ? { tool, spec: recipe.toolBonus } : null;
  }

  function jobHours(recipe, bonus) {
    let hours = recipe.effortHours || 1;
    if (bonus && bonus.spec.effortDivisor) hours = hours / bonus.spec.effortDivisor;
    return Math.max(1, Math.round(hours));
  }
  /* Sun-shy (dwarf trait): "-1 effort for any dwarf allocated to a farm, orchard
     or vineyard." The twin pools a town's hours, so the dwarf put on the field
     shows up as the job costing one hour more. One dwarf a job; the crop itself
     is never cut. */
  const SUN_SHY_SITES = new Set(['farm', 'orchard', 'vineyard']);
  const sunShy = (state, recipe) =>
    state.peopleId === 'dwarf' && SUN_SHY_SITES.has(recipe.site?.building) ? 1 : 0;
  const remainingEffort = (state) => state.effort - state.effortSpent;

  function fieldSpace(state) {
    const slots = state.buildings.reduce((n, b) => n + (D.byId.building.get(b.id)?.fieldSlots || 0), 0);
    const sown = state.pending.filter((p) => p.kind === 'crop').length;
    return sown < slots;
  }

  const ripeCrop = (state, cropId) => state.pending.some((p) => p.kind === 'crop' && p.crop === cropId && p.roundsLeft <= 0);

  /* ------------------------------------------------- four civic jobs (recipes.json `does`) */

  /*
   * The lighthouse, the observatory, the stables and the theatre each have one
   * job, done once a round, and `state.civic[does]` is the round it was last
   * done in. What the light and the fresh team do afterwards is read off that by
   * the table (docs/js/table.js, docs/js/tableevents.js, docs/js/voyage.js).
   */
  const civicOf = (state, does) => (state.civic || {})[does];
  /** What of the town's unrest a play cannot clear: an enslaved monster's own (Law 12.1.3, R-160). */
  const heldUnrest = (state) => (state.thralls || []).reduce((n, th) => n + th.unrest, 0);
  /** The stalled kinds (buildings.json `stallsFor`) a town with stables holds, head by head. */
  const stallKinds = () => [...new Set(D.raw.buildings.buildings.flatMap((b) => b.stallsFor || []))];
  function civicWhy(state, recipe) {
    if (civicOf(state, recipe.does) === state.round) return { light: 'the lamp is lit already', watch: 'the watch has been kept this round', relay: 'the fresh team has been readied this round', play: 'there has been a play this round' }[recipe.does];
    if (recipe.does === 'watch' && !(state.nextCard && state.nextCard())) return 'no event deck to read the sky by';
    if (recipe.does === 'relay' && !stallKinds().some((k) => has(state, k, 1))) return 'no horse or donkey in the town';
    if (recipe.does === 'play' && state.unrest <= heldUnrest(state)) return 'no unrest a play would clear';
    return null;
  }
  function civicJob(state, recipe, hours) {
    (state.civic = state.civic || {})[recipe.does] = state.round;
    const head = `${recipe.name} (${hours}h)`;
    if (recipe.does === 'light') return log(state, 'good', `${head}: the lamp is lit, tonight and through the next Events phase.`);
    if (recipe.does === 'relay') return log(state, 'good', `${head}: a fresh team stands ready for one trip today.`);
    if (recipe.does === 'watch') { const c = state.nextCard(); return log(state, 'good', `${head}: the next event card is ${c.name}. ${c.text || ''} It goes back on top.`.replace(/ {2,}/g, ' ')); }
    const held = heldUnrest(state), eased = state.unrest - held;
    state.unrest = held;
    log(state, 'good', `${head}: a full house, and ${eased} unrest gone${held ? `; ${held} stays while the monster is kept` : ''}.`);
  }
  /** Is the town's lamp burning? Through the night it was lit, and (`dawn`) the Events phase after it. */
  const lampLit = (state, dawn) => { const r = civicOf(state, 'light'); return r !== undefined && !!ownedBuilding(state, 'lighthouse') && r >= state.round - (dawn ? 1 : 0); };

  /* --------------------------------------------------------------- actions */

  /** `opts` = { wood, slot } names the tree a felling takes (the 3D world's click); without it the fullest wood's first grown tree. */
  function runJob(state, recipeId, opts) {
    const help = plantHelp(state, { job: recipeId });
    if (!runBatch(state, recipeId, opts)) return false;
    if (help) {
      const name = global.Botany.spend(help);
      if (help.more) make(state, help.good, help.more);
      log(state, 'good', `${name}: ${help.more ? `${help.more} more` : `${help.less} less`} ${help.good === 'fuel' ? 'fuel' : D.name('commodity', help.good).toLowerCase()}.`);
    }
    return true;
  }
  function runBatch(state, recipeId, opts) {
    const job = jobs(state).find((j) => j.recipe.id === recipeId);
    if (!job) return fail(state, 'No such job.');
    if (!job.runnable) return fail(state, `${job.recipe.name}: ${job.blockers[0]}.`);

    const { recipe, variant, fuel, hours, bonus } = job;
    if (state.kindled === state.round && D.fuelOptions(recipe).length) { state.kindled = null; log(state, 'good', `${recipe.name}: the kindled fire runs this batch with no fuel.`); }

    /* THE ONE PLACE A PIP GOES ON A DEPLETION GRID. A recipe's inputs and its
       fuel are CONSUMED - they are gone out of the game, not moved across a
       table - and consumption is the only thing a finite seam notices. spend()
       is a no-op for the three kinds of good that are not finite, so this does
       not have to know which is which. */
    for (const i of variant.inputs) { take(state, i.commodity, i.qty); spend(state, i.commodity, i.qty); }
    if (fuel) for (const i of fuel.inputs) { take(state, i.commodity, i.qty); spend(state, i.commodity, i.qty); }
    state.effortSpent += hours;
    /* One head of game comes off the place's count, above its breeding stock (P-40). */
    if (state.wild && state.wild.recipes.includes(recipe.id)) {
      const kind = state.wild.take(state.huntTarget || null);
      if (kind) log(state, '', `${D.name('recipe', recipe.id)}: a ${kind.name.toLowerCase()} is taken above the breeding stock, and thanked; its meat and its hide come home.`);
    }

    /* Stored Seed (dwarf trait, R-68): a dwarf town's first sowing is free of seed and hours,
       so the half yield of its first field is not also paid for by an empty larder. */
    if (state.peopleId === 'dwarf' && recipe.cropStage === 'grain' && !state.storedSeedUsed) {
      state.storedSeedUsed = true;
      state.effortSpent -= hours;
      for (const i of variant.inputs) give(state, i.commodity, i.qty);
      log(state, 'good', 'Stored Seed: the first sowing costs the town nothing.');
    }

    let multiplier = peopleBonus(state, recipe);
    let tool = null;
    if (recipe.tool) {
      tool = findTool(state, recipe.tool);
      multiplier = toolOutputMultiplier(tool);
      /* ONE WEAR POINT A JOB, not one an hour. A worker who spends nine hours
         felling timber has run one job and blunted one axe by one - which is why
         the numbers came down to the board's 0-14 scale without anything getting
         shorter-lived (rules.json wear). Orcs are still hard on their tools. */
      const wearRate = (state.peopleId === 'orc' ? 2 : R.tools.wearPerJob) * wearFactor(state);
      tool.wear = Math.min(tool.max, tool.wear + wearRate);
      if (tool.wear >= tool.max) {
        log(state, 'bad', `The ${D.name('tool', tool.id)} breaks after ${D.name('recipe', recipe.id)}.`);
        state.tools = state.tools.filter((t) => t.uid !== tool.uid);
      }
    }
    if (fuel && fuel.outputPenalty) multiplier += fuel.outputPenalty / 2;
    if (fuel && fuel.outputBonus) multiplier += fuel.outputBonus / 2;

    // Optional tools: not required, but they wear down like any other when used.
    if (bonus) {
      multiplier *= (bonus.spec.outputMultiplier || 1) * toolOutputMultiplier(bonus.tool);
      bonus.tool.wear = Math.min(bonus.tool.max, bonus.tool.wear + R.tools.wearPerJob * wearFactor(state));
      if (bonus.tool.wear >= bonus.tool.max) {
        state.tools = state.tools.filter((t) => t.uid !== bonus.tool.uid);
        log(state, 'bad', `The ${D.name('tool', bonus.tool.id)} wears out.`);
      }
    }

    if (recipe.catch) { catchAlive(state, recipe); return true; }
    if (recipe.taming === 'gentle') { gentle(state, recipe, hours); return true; }
    if (recipe.does) { civicJob(state, recipe, hours); return true; }

    // Consume the ripe crop marker this harvest is drawing on.
    if (recipe.site?.ripeCrop) {
      const idx = state.pending.findIndex((p) => p.kind === 'crop' && p.crop === recipe.site.ripeCrop && p.roundsLeft <= 0);
      /* A card may have cut this crop's yield while it grew (Drought: half). */
      if (idx >= 0 && state.pending[idx].yieldMult !== undefined) {
        multiplier *= state.pending[idx].yieldMult;
        log(state, 'bad', `The ${D.name('commodity', recipe.site.ripeCrop)} grew poorly: ${Math.round(state.pending[idx].yieldMult * 100)}% of a harvest.`);
      }
      if (idx >= 0) state.pending.splice(idx, 1);
    }

    if (recipe.cropStage) {
      const rounds = cropRounds(state, recipe);
      state.pending.push({ kind: 'crop', crop: recipe.cropStage, roundsLeft: rounds, rounds, label: `${D.name('commodity', recipe.cropStage)} growing` });
      log(state, '', `Sowed ${D.name('commodity', recipe.cropStage)} — ${cropRounds(state, recipe)} rounds to ripen.`);
      return true;
    }

    if (recipe.rollTable) {
      const table = D.raw.recipes.rollTables[recipe.rollTable];
      let roll = 1 + Math.floor(state.rng() * dieSize(table.die));
      /* A household table (P-111) plays the forage table's own modifiers for the
         ground (Book I, The economy): a forest or a marsh by the town adds 1, and
         tundra or desert takes 2 off. An elf's +1 stays played as the doubled find
         (peopleBonus). */
      if (state.household && recipe.rollTable === 'forage') {
        const ground = state.terrain || [];
        if (['forest', 'marsh'].some((x) => ground.includes(x))) roll += 1;
        else if (['tundra', 'desert'].some((x) => ground.includes(x))) roll -= 2;
        roll = Math.max(1, Math.min(dieSize(table.die), roll));
      }
      const result = table.results[String(roll)] || {};
      const gained = (result.outputs || []).map((o) => {
        const qty = Math.max(1, Math.floor(o.qty * multiplier));
        make(state, o.commodity, qty);
        return `${qty} ${D.name('commodity', o.commodity)}`;
      });
      const outcome = gained.length ? gained.join(', ') + '.' : result.text || 'nothing.';
      log(state, gained.length ? 'good' : '', `${recipe.name} (rolled ${roll}): ${outcome}`);
      return true;
    }

    if (recipe.weeds === 'pull') {
      const cleared = Math.min(state.weeds, Math.max(1, Math.floor(weedsRule().pullPerJob * multiplier)));
      state.weeds -= cleared;
      log(state, 'good', `${recipe.name} (${hours}h): ${UI.plural(cleared, 'weed')} pulled${state.weeds ? `, ${state.weeds} left` : ', the ground is clean'}.`);
      if (!state.weeds && state.runWild && state.runWild.length) { log(state, 'good', 'With the ground clean, the plant that had run wild is rooted out.'); state.runWild = []; }
      return true;
    }
    let felled = '';
    if (recipe.wood === 'fell') {
      const f = fell(state, opts);
      felled = f && (state.woods || []).includes(f.wood) ? ` - ${UI.plural(f.grown, 'tree')} and ${UI.plural(f.saplings, 'sapling')} left in that wood${f.grown < woodsRule().seedTrees ? `; under ${woodsRule().seedTrees} grown trees it puts up no saplings` : ''}` : '';
    }
    if (recipe.wood === 'clear') clearWood(state, opts);

    /* Weeds take their share of every harvest (flora.json weeds), never all of it. */
    const weedy = recipe.site && recipe.site.ripeCrop && state.weeds && weedsRule() ? state.weeds * weedsRule().harvestLossPerWeed : 0;
    const produced = [];
    const deliver = (o) => {
      let qty = Math.max(1, Math.floor(o.qty * multiplier));
      if (weedy) { const lost = Math.min(qty - 1, weedy); if (lost > 0) { qty -= lost; log(state, 'bad', `Weeds in the field: ${lost} ${D.name('commodity', o.commodity)} lost to them.`); } }
      /* The set of small gears from behind the clockwork door (docs/js/clockwork.js, P-131): a mill fitted with them grinds a little more each time. */
      if (state.geared && recipe.site && recipe.site.building === 'mill') qty += state.geared;
      produced.push(`${qty} ${D.name('commodity', o.commodity)}`);
      return qty;
    };

    if (recipe.maturationRounds) {
      const payload = variant.outputs.map((o) => ({ commodity: o.commodity, qty: deliver(o) }));
      state.pending.push({
        kind: 'output', roundsLeft: recipe.maturationRounds, outputs: payload,
        label: `${recipe.name}: ${produced.join(', ')}`,
      });
      log(state, '', `${recipe.name} started — ${produced.join(', ')} in ${recipe.maturationRounds} round(s).`);
      return true;
    }

    for (const o of variant.outputs) make(state, o.commodity, deliver(o));

    if (produced.length) log(state, 'good', `${recipe.name} (${hours}h) → ${produced.join(', ')}${felled}.`);
    else log(state, '', `${recipe.name} (${hours}h). ${recipe.effect || ''}`.trim());
    return true;
  }

  function cropRounds(state, recipe) {
    let rounds = recipe.maturationRounds || 1;
    if (state.peopleId === 'halfling') rounds = Math.max(1, rounds - 1);
    return rounds;
  }

  /* ------------------------------------------------------- the pasture and its new stock */

  /*
   * Catching wild animals alive and taming them (data/husbandry.json, Addendum I
   * P-56). A catch is the market's roll: two blue dice against two red and the
   * animal's wildness, nought or better holds it. What is caught comes off the
   * place's count through the hooks a table hands a town (state.wild, from
   * docs/js/table.js) - a town on its own has no count and catches nothing. A
   * worker's catch is penned at once; one made by hand in the 3D world is led on
   * the rope (state.led) until the Table move `pen`. Penned, it is NEW STOCK
   * (state.taming): fed its fodder every night after the town eats, or it breaks
   * out and goes home; gentled, a night tamer at once; tame after its kind's
   * nights, when it is its livestock good like any other head.
   */
  const HB = () => D.raw.husbandry;
  const isLivestock = (id) => (D.byId.commodity.get(id) || {}).category === 'livestock';
  const livestockIn = (list) => (list || []).filter((x) => isLivestock(x.commodity)).reduce((n, x) => n + x.qty, 0);
  /** Head of livestock in the stockpile: a coop of chickens is one. */
  const livestockHeld = (state) => Object.entries(state.stock).filter(([id, n]) => n > 0 && isLivestock(id)).reduce((n, [, q]) => n + q, 0);
  /** Head standing in stalls (buildings.json `stalls`, the stables): never more than there are of the kinds they take, and off the pasture's room. */
  function stalled(state) {
    const stalls = state.buildings.reduce((n, x) => n + ((D.byId.building.get(x.id) || {}).stalls || 0), 0);
    return Math.min(stalls, stalls ? stallKinds().reduce((n, k) => n + (state.stock[k] || 0), 0) : 0);
  }
  /** The pasture's room left: its slots, less every head held outside a stall, being tamed, on the rope or being raised (husbandry.json room). */
  function pastureRoom(state) {
    const b = HB() && HB().room ? HB().room.building : 'pasture';
    const slots = state.buildings.filter((x) => x.id === b).reduce((n, x) => n + ((D.byId.building.get(x.id) || {}).livestockSlots || 0), 0);
    const raising = state.pending.filter((p) => p.kind === 'output').reduce((n, p) => n + livestockIn(p.outputs), 0);
    return slots - (livestockHeld(state) - stalled(state)) - (state.taming || []).length - (state.led || []).length - raising;
  }
  const tameOf = (id) => (HB() ? HB().kinds.find((k) => k.id === id) : null);
  const d6 = (state, n, faces) => Array.from({ length: n }, () => 1 + Math.floor(state.rng() * faces));

  /** A catch: one roll, and the animal - or a herd - held, or away. Returns { ok, kind, n, net } and keeps it as state.lastCatch. */
  function catchAlive(state, recipe) {
    const H = HB().catch, kind = state.wild.catchPick(state.catchTarget || null, recipe.catch), t = tameOf(kind.id);
    const blue = d6(state, H.dice.blue, H.dice.faces), red = d6(state, H.dice.red, H.dice.faces);
    /* the herder's dog (husbandry.json catch.dog): a town that keeps one adds to the blue */
    const kept = H.dog && (state.stock[H.dog.commodity] || 0) > 0 ? H.dog.adds : 0;
    /* and so does a hero's own at home (docs/js/pet.js, P-124): one dog works the rope, so the two are never added together */
    const dog = Math.max(kept, state.heroDog ? state.heroDog() : 0);
    const sb = blue.reduce((a, b) => a + b, 0) + dog, sr = red.reduce((a, b) => a + b, 0), net = sb - sr - t.wildness;
    const nm = kind.name.toLowerCase(), roll = `blue ${blue.join('+')}${dog ? ` and ${dog} for the dog` : ''} against red ${red.join('+')} and ${t.wildness} for its wildness`;
    if (net < 0) {
      state.lastCatch = { ok: false, kind: kind.id, n: 0, net };
      state.catches = (state.catches || 0) + 1;
      log(state, 'bad', `${recipe.name}: ${roll} - the ${nm} is away, and the hours are spent.`);
      return state.lastCatch;
    }
    const n = recipe.catch === 'herd'
      ? Math.max(1, Math.min(1 + net * H.headPerNet, kind.herd[1], state.wild.spare(kind.id), pastureRoom(state)))
      : 1;
    state.wild.catch(kind.id, n);
    const heads = Array.from({ length: n }, () => ({ kind: kind.id, nights: 0, need: t.tameNights }));
    const lead = !!state.catchLead;
    (lead ? state.led : state.taming).push(...heads);
    state.lastCatch = { ok: true, kind: kind.id, n, net };
    state.catches = (state.catches || 0) + 1;
    const what = n === 1 ? `a ${nm.replace(/^feral cattle$/, 'head of feral cattle')}` : `${n} head of ${nm}`;
    log(state, 'good', `${recipe.name}: ${roll} - ${what} ${lead ? `on the rope: lead ${n === 1 ? 'it' : 'them'} home to the pasture before nightfall` : `caught and penned as new stock: ${t.tameNights} nights to tame, fed ${feedWords()} a night`}.`);
    return state.lastCatch;
  }
  const feedWords = () => HB().tame.fodder.map((f) => `${f.qty} ${D.name('commodity', f.commodity)}`).join(' and ');

  /** Gentle the New Stock: every head being tamed is gentle.adds nights tamer at once. Once a day. */
  function gentle(state, recipe, hours) {
    const adds = HB().tame.gentle.adds;
    for (const h of state.taming) h.nights += adds;
    state.gentled = state.round;
    log(state, 'good', `${recipe.name} (${hours}h): ${state.taming.length} head of new stock handled, each ${adds} night tamer.`);
  }

  /** The animals on the rope go into the pasture as new stock (the Table move `pen`). */
  function pen(state) {
    if (!(state.led || []).length) return fail(state, 'Nothing is on the rope to pen.');
    if (!ownedBuilding(state, HB().room.building)) return fail(state, `New stock is penned in a ${D.name('building', HB().room.building)}, and the town has none.`);
    const n = state.led.length;
    state.taming.push(...state.led);
    state.led = [];
    log(state, 'good', `Penned: ${n} head of new stock in the pasture. Feed ${n === 1 ? 'it' : 'them'} ${feedWords()} a night until tame.`);
    return true;
  }
  /** Let the animals on the rope go: back to the wild, and the count has them again. */
  function letGo(state, why) {
    const led = state.led || [];
    if (!led.length) return fail(state, 'Nothing is on the rope.');
    for (const h of led) if (state.wild && state.wild.loose) state.wild.loose(h.kind);
    state.led = [];
    log(state, why ? 'bad' : '', why || `Let go: ${UI.plural(led.length, 'animal')} slip${led.length === 1 ? 's' : ''} the rope and go${led.length === 1 ? 'es' : ''} back to the wild.`);
    return true;
  }

  /**
   * The pasture at night, after the town has eaten: whatever is still on the rope
   * slips it; every head of new stock eats its fodder and is a night tamer, or
   * breaks out hungry; and a head tamed for its nights is livestock.
   */
  function stockNight(state) {
    if (!HB()) return;
    if ((state.led || []).length) letGo(state, `Nightfall: ${UI.plural(state.led.length, 'animal')} still on the rope slip${state.led.length === 1 ? 's' : ''} it and go${state.led.length === 1 ? 'es' : ''} back to the wild.`);
    if (!(state.taming || []).length) return;
    const fodder = HB().tame.fodder, kept = [];
    let hungry = 0;
    for (const h of state.taming) {
      if (fodder.every((f) => has(state, f.commodity, f.qty))) {
        for (const f of fodder) { take(state, f.commodity, f.qty); spend(state, f.commodity, f.qty); }
        h.nights += 1;
        kept.push(h);
      } else {
        hungry += 1;
        if (state.wild && state.wild.loose) state.wild.loose(h.kind);
      }
    }
    if (hungry) log(state, 'bad', `${hungry} head of new stock went hungry, broke out of the pasture and went back to the wild.`);
    state.taming = [];
    const tamed = {};
    for (const h of kept) {
      if (h.nights >= h.need) { const t = tameOf(h.kind); make(state, t.becomes, 1); tamed[t.becomes] = (tamed[t.becomes] || 0) + 1; }
      else state.taming.push(h);
    }
    for (const [id, n] of Object.entries(tamed)) log(state, 'good', `Tame: ${n} head of ${D.name('commodity', id).toLowerCase()} in the pasture, the town's to breed, use or sell.`);
  }

  /** Which construction skill a building rewards, from what it is mostly made of. */
  function materialTag(def) {
    const weigh = (ids) => (def.cost || []).filter((c) => ids.includes(c.commodity)).reduce((n, c) => n + c.qty, 0);
    const timber = weigh(['logs', 'lumber']);
    const masonry = weigh(['stone', 'brick']);
    if (masonry > timber) return 'masonry';
    if (timber > 0) return 'timber';
    return null;
  }

  /** Humans: "Builders" — housing costs 1 less of its heaviest material. */
  function housingDiscount(state, def) {
    const cost = (def.cost || []).map((c) => ({ ...c }));
    if (state.peopleId !== 'human' || def.category !== 'housing' || !cost.length) return cost;
    const bulkiest = cost.slice().sort((a, b) =>
      (D.byId.commodity.get(b.commodity)?.massKg || 1) * b.qty - (D.byId.commodity.get(a.commodity)?.massKg || 1) * a.qty
    )[0];
    bulkiest.qty = Math.max(1, bulkiest.qty - 1);
    return cost;
  }

  /** What a building may need first: another building in the town, or, for one laid by the hex (a rail depot needs rail), a hex the town has laid, or a line that has reached it (docs/js/tableevents.js). */
  const standsFor = (state, id) => ((D.byId.building.get(id) || {}).perTile ? !!((state.laid || {})[id] || (state.reached || {})[id]) : !!ownedBuilding(state, id));

  function foundSite(state, buildingId) {
    const def = D.byId.building.get(buildingId);
    if (!def) return fail(state, 'No such building.');
    if (def.requiresBuilding && !standsFor(state, def.requiresBuilding)) {
      return fail(state, `${def.name} needs a ${D.name('building', def.requiresBuilding)} first.`);
    }
    if (def.requiresDeposit && !state.deposits.includes(def.requiresDeposit)) {
      return fail(state, `${def.name} needs a ${D.name('deposit', def.requiresDeposit)} on the tile.`);
    }
    if (def.requiresDepositAny && !def.requiresDepositAny.some((d) => state.deposits.includes(d))) {
      return fail(state, `${def.name} must be built on a revealed deposit.`);
    }
    if (def.terrain && !def.terrain.some((t) => state.terrain.includes(t)) &&
        !(def.orWaterside && waterside(state, def.orWaterside))) {
      return fail(state, `${def.name} cannot be built on this town's terrain.`);
    }
    if (def.waterside && !waterside(state, def.waterside)) {
      return fail(state, `${def.name} has to stand waterside on ${def.waterside === 'sea' ? 'the sea' : def.waterside + ' water'}.`);
    }
    if (def.unique === 'per-town' && ownedBuilding(state, buildingId)) {
      return fail(state, `Only one ${def.name} per town.`);
    }
    const cost = housingDiscount(state, def);
    const missing = cost.filter((c) => !has(state, c.commodity, c.qty));
    if (missing.length) {
      return fail(state, `${def.name} needs ${missing.map((c) => `${c.qty} ${D.name('commodity', c.commodity)}`).join(', ')}.`);
    }

    for (const c of cost) take(state, c.commodity, c.qty);
    state.sites.push({
      uid: nextUid(state), id: buildingId, points: 0,
      need: def.buildPoints, minRounds: def.minRounds || 1, rounds: 0,
      tag: materialTag(def),
    });
    log(state, '', `Founded ${def.name}: materials paid, ${def.buildPoints} build-points to go.`);
    return true;
  }

  /** Which construction recipe a worker would use on this site, given the tools to hand. */
  function buildRateFor(state, site) {
    const specific = { timber: 'build-timber-frame', masonry: 'build-masonry' }[site.tag];
    if (site.id === 'mine') {
      if (findTool(state, 'shovel')) return { rate: 2, via: 'sink-mineshaft', tool: 'shovel' };
    }
    if (specific) {
      const recipe = D.byId.recipe.get(specific);
      if (recipe && findTool(state, recipe.tool)) return { rate: recipe.buildPointsPerHour, via: specific, tool: recipe.tool };
    }
    if (findTool(state, 'hammer')) return { rate: 1, via: 'build-generic', tool: 'hammer' };
    return { rate: 1, via: 'build-generic', tool: null, bare: true };
  }

  function workSite(state, siteUid, hours) {
    const site = state.sites.find((s) => s.uid === siteUid);
    if (!site) return fail(state, 'No such construction site.');
    hours = Math.max(1, Math.min(hours || 1, remainingEffort(state)));
    if (hours > remainingEffort(state)) return fail(state, 'Not enough effort left.');

    const { rate, tool, bare } = buildRateFor(state, site);
    state.effortSpent += hours;
    site.points = Math.min(site.need, site.points + hours * rate);

    if (tool) {
      const t = findTool(state, tool);
      t.wear = Math.min(t.max, t.wear + R.tools.wearPerJob * wearFactor(state));
      if (t.wear >= t.max) {
        state.tools = state.tools.filter((x) => x.uid !== t.uid);
        log(state, 'bad', `The ${D.name('tool', tool)} breaks on the ${D.name('building', site.id)} site.`);
      }
    }
    log(state, '', `${hours}h on the ${D.name('building', site.id)}${bare ? ' by hand' : ''} — ${site.points}/${site.need}.`);
    return true;
  }

  /* -------------------------------------------------------------- trading */

  /* ------------------------------------------------------------- the market */

  /*
   * data/pricing.json, played. The tabletop rule is one line of ADDITION: roll
   * two blue dice for demand and two red for supply, add the green die's
   * volatility, add whatever the good's own nature adds, read the net on the
   * swing ruler and step the price that many places along its own printed row of
   * six. Everything below is that, with the dice rolled by the engine's own RNG
   * so a seed replays a market exactly.
   *
   * Nothing multiplies. There used to be a green die that doubled or halved the
   * swing and rounded it toward zero, and a memory strip that had to be folded in
   * BEFORE that multiplication - three chances to slip in one line, and the only
   * arithmetic in the game a table could get wrong. The die adds now.
   *
   * NOTHING here is a number this file invented. The bands are rules.json; the
   * dice, the ruler, the volatility strip, the spoil strip, the depletion ladder
   * and the four kinds of good are pricing.json; and which kind a commodity is
   * lives on the commodity.
   */
  const P = D.pricing;
  const modelOf = (commodityId) => {
    const c = D.byId.commodity.get(commodityId);
    return P.models.find((m) => m.id === c.pricing) || P.models[0];
  };
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  /* `faces`, when given, is handed each die's face as it is thrown - for a screen that shows the dice; the sum is the same either way. */
  const rollDice = (state, set, faces) => {
    let total = 0;
    for (let i = 0; i < set.count; i++) { const f = 1 + Math.floor(state.rng() * set.faces); total += f; if (faces) faces.push(f); }
    return total;
  };
  const diceSet = (id) => P.dice.sets.find((d) => d.id === id);
  const rulerMove = (net) => {
    const bin = P.ruler.bins.find((b) => net >= b.from && net <= b.to);
    return bin ? bin.move : 0;
  };

  /**
   * What a finite commodity's depletion grid currently reads: the lowest number
   * still visible on it.
   *
   * The grid is `per` cells to a row and each row is worth `step`, so covering a
   * whole row is what puts the number up. A player at the table does not compute
   * this - they look at the grid and read the smallest figure they can still see -
   * and this is that reading, done in arithmetic because a program has no eyes.
   */
  function depletionModifier(state, commodityId) {
    const pips = state.market.depletion[commodityId] ?? 0;
    return clamp(Math.floor(pips / P.depletion.per) * P.depletion.step, 0, P.depletion.top);
  }

  /**
   * A PIP GOES ON THE GRID WHEN A UNIT IS BURNT, NEVER WHEN ONE IS TRADED.
   *
   * That distinction is the whole of the finite model. Selling coal to a town
   * moves coal; feeding it to a furnace destroys coal, and only the furnace is
   * something a seam notices. A merchant who never lights a fire can trade the
   * same hundred tons all game and the price will not move an inch for it.
   *
   * So this is called from wherever a commodity is CONSUMED - a recipe eating its
   * inputs, an engine burning its fuel - and from nowhere in trade().
   */
  function spend(state, commodityId, qty) {
    const c = D.byId.commodity.get(commodityId);
    if (!c) return;
    const model = P.models.find((m) => m.id === c.pricing);
    if (!model || !model.tokensOnUse) return;
    state.market.depletion[commodityId] = (state.market.depletion[commodityId] ?? 0) + qty;
  }

  /**
   * A market, dealt: one line per commodity, exactly as the market board has
   * one - which band the price stands on, how many places it moved LAST round
   * (which is the whole of a sought good's memory), how many pips are on its
   * depletion grid, and how many the board will still sell this round.
   *
   * Setup puts every price on the starting band, touches no grid, moves
   * nothing, and rolls supply once for each line so the board has something to
   * sell in round one. `place` names where the market stands; today every game
   * has one, called 'home', and nothing here assumes there is only one.
   */
  function newMarket(place, rng, options) {
    const o = options || {};
    /* The depletion sheet is ONE sheet for the whole table (Setting up: "a fresh
       depletion sheet"), because a seam is in the ground and not in a town: coal
       burnt in one town is coal gone from every market's price. So a table hands
       every market the same grids; a market on its own gets its own. */
    const market = {
      place, bands: {}, lastMove: {}, depletion: o.depletion || {}, stock: {},
      /* Which goods stand in this ledger's seats. null means every good is
         seated, which is what the sandbox has always done; a table's market
         starts with none, and a good is seated the first time it is traded
         there (seatLine). */
      /* ...except the goods every ledger seats from the start (rules.json
         market.alwaysSeated: arcane herbs, P-84), which every market sells. */
      seated: o.seated ? (R.market.alwaysSeated || []).filter((id) => D.byId.commodity.get(id)) : null,
    };
    const dealer = { rng, market };
    for (const c of D.commodities) {
      market.bands[c.id] = R.market.startingBandIndex;
      market.lastMove[c.id] = 0;
      if (market.depletion[c.id] === undefined) market.depletion[c.id] = 0;
      /* Seated before the first Market phase: two red dice of stock (Law 3, Setting up). A market opened with no dice of its own (a far port) rolls at its first Market. */
      if (!market.seated || market.seated.includes(c.id)) market.stock[c.id] = rng ? rollDice(dealer, diceSet('supply')) : 0;
    }
    return market;
  }

  const isSeated = (market, commodityId) => !market.seated || market.seated.includes(commodityId);

  /**
   * Stand a commodity's token in an empty seat on this market's ledger.
   *
   * Book I says a column is nobody's until a token stands in it, that a good is
   * not rolled for until then, and that a token seated BEFORE the first Market
   * phase gets two red dice of stock. It does not say who seats a token, when,
   * or what stock a good seated LATER has - so this is the playtest's interim
   * ruling, and the harness reports it every time it is used: the first trade
   * of a good at a market seats it, at the price its band stands on, and rolls
   * its stock then, whatever the round.
   */
  function seatLine(state, commodityId) {
    const m = state.market;
    if (isSeated(m, commodityId)) return false;
    m.seated.push(commodityId);
    m.stock[commodityId] = rollDice(state, diceSet('supply'));
    log(state, '', `Seated ${D.name('commodity', commodityId)} on the ${m.place} ledger; the board rolls ${m.stock[commodityId]} for its stock.`);
    if (state.onGap) state.onGap('seat', `${D.name('commodity', commodityId)} seated on the ${m.place} ledger in round ${state.round}: who seats a token, and what stock a good seated after round 1 has, is not in Book I (interim: first trade seats it and rolls its stock).`);
    return true;
  }

  /**
   * What a good's own nature adds to the swing. Three of the four add nothing,
   * and the two that do read it off something that is already on the table for
   * another reason - the grid the pips were going on anyway, or the move box that
   * was written down anyway. Nothing is remembered and nothing extra is tracked.
   */
  function modifierOf(state, commodityId) {
    const model = modelOf(commodityId);
    if (typeof model.modifier === 'number') return model.modifier;
    if (model.id === 'deplete') return depletionModifier(state, commodityId);
    if (model.id === 'hype') {
      return clamp(state.market.lastMove[commodityId] ?? 0, P.sought.from, P.sought.to);
    }
    return 0;
  }

  /** One line's market, rolled and read. Returns what happened, for the log. */
  function rollLine(state, commodityId) {
    const faces = { demand: [], supply: [], volatility: [] };
    const demand = rollDice(state, diceSet('demand'), faces.demand);
    const supply = rollDice(state, diceSet('supply'), faces.supply);
    const green = rollDice(state, diceSet('volatility'), faces.volatility);
    const step = P.volatility.steps.find((s2) => s2.faces.includes(green)) || P.volatility.steps[0];
    const modifier = modifierOf(state, commodityId);
    const net = (demand - supply) + step.add + modifier;

    const was = state.market.bands[commodityId] ?? R.market.startingBandIndex;
    const top = R.market.priceBands.length - 1;
    const now = clamp(was + rulerMove(net), 0, top);
    state.market.bands[commodityId] = now;
    /* The move box on the ledger row, which is next round's modifier for a sought
       good and a record of the season for everybody else. */
    state.market.lastMove[commodityId] = now - was;
    /* The board sells no more than it has: this round's supply roll is the cap,
       and buying draws it down (pricing.json stockCap). */
    state.market.stock[commodityId] = supply;
    /* and what the dock, the harbour or the depot put by is made up again (transport.json freight) */
    for (const used of Object.values(state.market.shipped || {})) delete used[commodityId];
    return { id: commodityId, demand, supply, green, step, modifier, net, moved: now - was, was, now, faces };
  }

  /**
   * The Market phase: every line rolled, and nothing updated afterwards.
   *
   * There used to be a second pass here - updateMemory, one rule per model,
   * walking a bar along a printed strip. There is no strip and there is no second
   * pass: a sought good's memory is the move this roll just made, which is
   * written down as part of making it, and every other kind of good remembers
   * nothing at all.
   *
   * The printed ledger holds six columns and a town trades six commodities; a
   * sandbox has no such limit, so it rolls all of them and reports only what the
   * player is holding or what moved furthest. Every line is rolled either way - a
   * market you are not watching still moves, which is the whole point of it being
   * a market rather than a price list.
   */
  function rollMarket(state) {
    const moved = [];
    const lines = D.commodities.filter((c) => isSeated(state.market, c.id));
    /* every line's roll is kept on the roller, so a screen can show the dice of one (docs/js/townlife.js) */
    state.rolls = [];
    for (const c of lines) {
      const roll = rollLine(state, c.id);
      state.rolls.push(roll);
      if (roll.moved) moved.push({ c, roll });
    }
    const mine = moved.filter((m) => (state.stock[m.c.id] ?? 0) > 0);
    const shown = (mine.length ? mine : moved)
      .sort((a, b) => Math.abs(b.roll.moved) - Math.abs(a.roll.moved))
      .slice(0, 3);
    for (const { c, roll } of shown) {
      const bandNow = R.market.priceBands[state.market.bands[c.id]];
      log(state, roll.moved > 0 ? 'good' : '',
        `Market: ${c.name} ${roll.moved > 0 ? 'up' : 'down'} ${Math.abs(roll.moved)} ` +
        `band${Math.abs(roll.moved) === 1 ? '' : 's'} to ×${bandNow} ` +
        `(D${roll.demand} S${roll.supply} ${roll.step.label}` +
        `${roll.modifier ? `, ${modelOf(c.id).name.toLowerCase()} ${roll.modifier > 0 ? '+' : ''}${roll.modifier}` : ''}).`);
    }
    log(state, '', `Market${state.market.seated ? ` at ${state.market.place}` : ''}: ${moved.length} of ${lines.length} lines moved.`);
    return moved;
  }

  /**
   * THE SPOIL CHECK, at the end of the round, on everything a player is still
   * holding that will not keep.
   *
   * It replaced a countdown - every perishable used to carry a number of rounds
   * it kept for, which meant a token per stack with an age on it and somebody
   * having to remember when the fish arrived. A die at the end of the round asks
   * the same question and needs nothing written down.
   *
   * A stack reads the right-hand column of the strip if the commodity keeps badly
   * (perishRounds under the threshold) and the left if it keeps well, and it
   * cannot lose more than it holds.
   */
  function rollSpoil(state) {
    const lost = [];
    for (const c of D.commodities) {
      const model = P.models.find((m) => m.id === c.pricing);
      if (!model || !model.spoils) continue;
      const held = state.stock[c.id] ?? 0;
      if (held <= 0) continue;
      const face = rollDice(state, diceSet('spoil'));
      const step = P.spoil.steps.find((s2) => s2.faces.includes(face)) || P.spoil.steps[0];
      const poorly = (c.perishRounds ?? 99) < P.spoil.keepsThreshold;
      const n = Math.min(held, poorly ? step.keepsPoorly : step.keepsWell);
      if (!n) continue;
      state.stock[c.id] = held - n;
      lost.push({ c, n, face });
    }
    for (const { c, n, face } of lost) {
      log(state, 'bad', `Spoiled: ${n} ${c.name.toLowerCase()} (ochre ${face}).`);
    }
    return lost;
  }

  /** Everything a market line is holding right now, for the sandbox to show. */
  function marketOf(state, commodityId) {
    const model = modelOf(commodityId);
    return {
      band: state.market.bands[commodityId] ?? R.market.startingBandIndex,
      lastMove: state.market.lastMove[commodityId] ?? 0,
      modifier: modifierOf(state, commodityId),
      depletion: state.market.depletion[commodityId] ?? 0,
      stock: state.market.stock[commodityId] ?? 0,
      model,
    };
  }

  /**
   * The price on the ledger: one of the six figures printed in the commodity's
   * row in Annex I, never the bare product of base and band. Grain at the
   * bottom band is 3, not 2.5 - the engine used to trade at 2.5, a figure no
   * table could ever write. The row is rounded exactly the way
   * tools/build-annex.mjs priceRow() prints it.
   */
  function priceOf(state, commodityId) {
    const c = D.byId.commodity.get(commodityId);
    const band = R.market.priceBands[state.market.bands[c.id] ?? R.market.startingBandIndex];
    return { base: Math.max(1, Math.round(c.baseValue * band)), band };
  }

  const hasFreeMarket = (state) => ownedBuilding(state, 'trading-house') || hasSpecialist(state, 'merchant');

  /* ------------------------------------------------------------- the battle */

  /**
   * data/rules.json conflict.battle, played. ONE SUBTRACTION, and it is the same
   * subtraction the market makes: you roll BLUE and add your strength and your
   * gear, the thing you are fighting rolls RED and adds its own, and whoever is
   * lower loses health equal to the gap.
   *
   * A tie wounds nobody, which is the honest answer: two figures who are the same
   * and roll the same have had a fight and neither has anything to show for it.
   *
   * `extraDie` is the one place in the game where more dice are rolled than are
   * counted - roll one more of your own colour and keep the best two. It is worth
   * about a point and a half, and it belongs to the premium tier of weapon and to
   * the hired blade.
   */
  function battleRoll(state, dice) { return battleDice(state, dice).sum; }

  /** The dice themselves, best first, and how many count: what a screen shows of a roll (the sum is battleRoll's). */
  function battleDice(state, dice) {
    const faces = R.conflict.battleDice.faces;
    const count = R.conflict.battleDice.count;
    const rolls = [];
    for (let i = 0; i < dice; i++) rolls.push(1 + Math.floor(state.rng() * faces));
    rolls.sort((a, b) => b - a);
    return { rolls, kept: Math.min(count, rolls.length), sum: rolls.slice(0, count).reduce((n, r) => n + r, 0) };
  }

  /** What a side brings besides its dice: strength, plus a weapon, plus armour. */
  function battleGear(side) {
    const kit = side.items || [];
    let gear = side.armour ?? 0;
    let extra = side.extraDie ? 1 : 0;
    const more = side.extraDice || 0;   /* a spell's dice (Ember Lash) on top of whatever the kit brings */
    for (const id of kit) {
      const it = D.byId.item ? D.byId.item.get(id) : null;
      if (!it) continue;
      gear += (it.battle ?? 0) + (it.armour ?? 0);
      if (it.extraDie) extra = 1;
    }
    return { gear, extra: extra + more };
  }

  /**
   * One exchange. `you` and `them` are anything with a strength - a character, a
   * monster, a hireling - plus optionally `items` (ids), `armour` and `extraDie`.
   * Returns who lost and by how much; the loser takes that much health.
   */
  function battle(state, you, them) {
    const base = R.conflict.battleDice.count;
    const mine = battleGear(you);
    const theirs = battleGear(them);
    const blue = battleDice(state, base + mine.extra);
    const red = battleDice(state, base + theirs.extra);
    const yours = (you.strength ?? 0) + mine.gear + blue.sum;
    const its = (them.strength ?? 0) + theirs.gear + red.sum;
    const diff = Math.abs(yours - its);
    return {
      yours, theirs: its,
      /* the parts of each total, for a screen to show (nothing reads them as a rule) */
      blue: { strength: you.strength ?? 0, gear: mine.gear, dice: blue.rolls, kept: blue.kept },
      red: { strength: them.strength ?? 0, gear: theirs.gear, dice: red.rolls, kept: red.kept },
      wounded: yours === its ? null : (yours > its ? 'them' : 'you'),
      damage: yours === its ? 0 : diff,
    };
  }

  /**
   * Whether a party may run at all. It is a footrace and the monster's card
   * prints its half of it: equal is not greater, because a thing that matches you
   * stays with you.
   */
  const canFlee = (partyPace, monster) => partyPace > (monster.pace ?? 0);

  /**
   * A party's RUNNING pace (travel.json pace.running): the P on its card, not
   * what is left on the track, less 1 for every point the hex it stands on
   * costs above 1. A walker in the mountains runs at 1; a horse on grass at its P.
   */
  const runningPace = (pace, hexCost) => pace - Math.max(0, (hexCost ?? 1) - 1);

  /**
   * What a slain monster is worth: the LESSER of the number in its Y box and a
   * roll of the purple mana die. The yield is a ceiling, never a payment - which
   * is what stopped the biggest fight in the game being an errand with a known
   * price on it.
   */
  function manaFrom(state, monster) {
    const die = D.arcana && D.arcana.manaDie ? D.arcana.manaDie : { faces: 6 };
    const roll = 1 + Math.floor(state.rng() * die.faces);
    return Math.min(monster.manaYield ?? 0, roll);
  }

  /** Spend hours of effort on something the engine does not know the name of (loading cargo). */
  function spendHours(state, hours) {
    if (hours > remainingEffort(state)) return fail(state, `Needs ${hours}h of effort and ${Math.max(0, remainingEffort(state))}h are left.`);
    state.effortSpent += hours;
    return true;
  }

  /** What `qty` of a good costs to buy, or fetches sold, at this state's market: the price on the ledger, the spread on top or off. Said once, for trade() and for anything that shows it. */
  function quote(state, commodityId, qty, side) {
    const { base } = priceOf(state, commodityId);
    const spread = hasFreeMarket(state) ? 0 : (side === 'buy' ? R.market.buySpread : R.market.sellSpread);
    return Math.round(base * (1 + spread) * qty);
  }

  /**
   * What a dock, a harbour or a depot still holds of a good for the vehicle this
   * trader came by (Law 9.7, transport.json freight), on top of the board's stock.
   * `state.freight` is that building's id, set by docs/js/table.js; without it, nothing.
   */
  function freightLeft(state, commodityId) {
    const most = state.freight && D.raw.transport.freight.extra[state.freight];
    if (!most) return 0;
    return Math.max(0, most - (((state.market.shipped || {})[state.freight] || {})[commodityId] || 0));
  }

  function trade(state, commodityId, qty, side) {
    if (!ownedBuilding(state, 'market')) return fail(state, 'You need a Market to trade with the board.');
    seatLine(state, commodityId);
    /* The board sells what it rolled and no more. It will buy any quantity — a
       market always has room for more of what nobody wants (pricing.stockCap). */
    if (side === 'buy') {
      const stock = state.market.stock[commodityId] ?? 0, freight = freightLeft(state, commodityId);
      if (qty > stock + freight) {
        return fail(state, `The board has ${stock} ${D.name('commodity', commodityId)} left this round — that was the supply roll.${freight ? ` The ${D.name('building', state.freight)} holds ${freight} more for you.` : ''}`);
      }
    }
    /* Merchant's Fortune (docs/js/arcana.js): the family's band stands its steps higher for this one sale, then the potion is spent. */
    const c0 = D.byId.commodity.get(commodityId), luck = side === 'sell' && state.fortune && c0 && c0.category === state.fortune.family ? state.fortune : null;
    const was = luck ? state.market.bands[commodityId] : null;
    if (luck) state.market.bands[commodityId] = Math.min(R.market.priceBands.length - 1, (was ?? R.market.startingBandIndex) + luck.steps);
    const help = side === 'sell' ? plantHelp(state, { sell: commodityId }) : null;
    const total = quote(state, commodityId, qty, side) + (help ? help.coin : 0);
    if (luck) { if (was === undefined) delete state.market.bands[commodityId]; else state.market.bands[commodityId] = was; }
    if (luck && has(state, commodityId, qty)) { state.fortune = null; log(state, 'good', `Merchant's Fortune: the ${luck.family} band stands ${luck.steps} higher for this sale.`); }

    if (side === 'buy') {
      if (state.coin < total) return fail(state, `Not enough coin: ${total} needed.`);
      state.coin -= total;
      give(state, commodityId, qty);
      /* the freight goes first: nobody else can buy it, and what is on the board anybody can */
      const shipped = Math.min(qty, freightLeft(state, commodityId));
      if (shipped) {
        const used = ((state.market.shipped = state.market.shipped || {})[state.freight] = state.market.shipped[state.freight] || {});
        used[commodityId] = (used[commodityId] || 0) + shipped;
      }
      state.market.stock[commodityId] -= qty - shipped;
      /* No pip goes on any grid here. Trading moves a commodity; it does not
         spend one, and a seam only ever notices the spending - see spend(). */
      log(state, '', `Bought ${qty} ${D.name('commodity', commodityId)} for ${total}${R.currency.symbol}.`);
    } else {
      if (!has(state, commodityId, qty)) return fail(state, 'Not enough in the stockpile.');
      take(state, commodityId, qty);
      state.coin += total;
      log(state, 'good', `Sold ${qty} ${D.name('commodity', commodityId)} for ${total}${R.currency.symbol}${help ? `, ${global.Botany.spend(help).toLowerCase()} helping` : ''}.`);
    }
    return true;
  }

  /**
   * Buy a ready-made tool at the market. This is the game's safety net: without
   * it, a player whose last axe breaks has no route back to logs, lumber, a
   * blacksmith, or another axe.
   */
  /** What a tool of a size costs this town at its market, the spread on top: said once, for buyTool and for anything that shows it. */
  function toolPrice(state, toolId, size) {
    const def = D.byId.tool.get(toolId);
    const sizeDef = R.tools.sizes.find((s) => s.id === (size || 'small'));
    const spread = hasFreeMarket(state) ? 0 : R.market.buySpread;
    return Math.round(def.baseValue * sizeDef.costMultiplier * (1 + spread));
  }

  function buyTool(state, toolId, size) {
    if (!ownedBuilding(state, 'market')) return fail(state, 'Tools are bought at a Market.');
    const def = D.byId.tool.get(toolId);
    const sizeDef = R.tools.sizes.find((s) => s.id === (size || 'small'));
    const price = toolPrice(state, toolId, size);
    if (state.coin < price) return fail(state, `A ${def.name} costs ${price}${R.currency.symbol}.`);
    state.coin -= price;
    const tool = { uid: nextUid(state), id: toolId, size: sizeDef.id, wear: 0 };
    tool.max = toolMax(tool);
    state.tools.push(tool);
    log(state, 'good', `Bought a ${sizeDef.id} ${def.name} for ${price}${R.currency.symbol}.`);
    return true;
  }

  function craftTool(state, toolId, size) {
    const def = D.byId.tool.get(toolId);
    if (!ownedBuilding(state, def.madeAt)) return fail(state, `${def.name} must be made at a ${D.name('building', def.madeAt)}.`);
    const sizeDef = R.tools.sizes.find((s) => s.id === (size || 'small'));
    const cost = def.craft.inputs.map((i) => ({ commodity: i.commodity, qty: Math.ceil(i.qty * sizeDef.costMultiplier) }));
    const missing = cost.filter((c) => !has(state, c.commodity, c.qty));
    if (missing.length) return fail(state, `Needs ${missing.map((c) => `${c.qty} ${D.name('commodity', c.commodity)}`).join(', ')}.`);
    const hours = def.craft.effortHours;
    if (hours > remainingEffort(state)) return fail(state, `Needs ${hours}h of effort.`);

    for (const c of cost) take(state, c.commodity, c.qty);
    state.effortSpent += hours;
    const tool = { uid: nextUid(state), id: toolId, size: sizeDef.id, wear: 0 };
    tool.max = toolMax(tool);
    /* Impure Smelt: a tool forged this round is brittle - it breaks at half -
       unless the forge burnt coal, which runs hot enough (the card's mitigation). */
    if (state.brittle && state.brittle.round === state.round) {
      if (has(state, 'coal', 1)) { take(state, 'coal', 1); spend(state, 'coal', 1); log(state, 'good', 'The forge burnt coal, hot enough to clear the bad flux: the tool is sound.'); }
      else { tool.max = Math.ceil(tool.max / 2); tool.brittle = true; log(state, 'bad', 'Bad flux: the tool is brittle and breaks at half its wear.'); }
    }
    state.tools.push(tool);
    log(state, 'good', `Forged a ${sizeDef.id} ${def.name} (${tool.max} wear points).`);
    return true;
  }

  /**
   * Brew one potion (Law 13, Potions): the job that `brews` it (recipes.json
   * brew-potion) for its building, tool, specialist and the water it costs, plus
   * the ingredients the potion lists, for the potion's own hours. The potion goes
   * into the town's items, and so does the fact that a specialist brewed it,
   * which is what makes it last a round longer (arcana.json brewing).
   */
  function brew(state, itemId) {
    const it = (D.raw.items.items || []).find((x) => x.id === itemId);
    const job = it && D.recipes.find((r) => r.brews === it.class);
    if (!job) return fail(state, `Nothing brews ${itemId}.`);
    const site = job.site || {};
    if (site.building && !ownedBuilding(state, site.building)) return fail(state, `There is no ${D.name('building', site.building)} standing in the town to brew ${it.name} at.`);
    const who = it.specialist || job.specialist;
    if (who && !hasSpecialist(state, who)) return fail(state, `${it.name} needs a ${D.name('profession', who)}.`);
    const tool = job.tool ? findTool(state, job.tool) : null;
    if (job.tool && !tool) return fail(state, `Brewing needs a ${D.name('tool', job.tool)}.`);
    const cost = [...(job.inputs || []), ...(it.inputs || [])];
    const missing = cost.filter((c) => !has(state, c.commodity, c.qty));
    if (missing.length) return fail(state, `Short of ${missing.map((c) => `${c.qty} ${D.name('commodity', c.commodity)}`).join(', ')}.`);
    const hours = it.effortHours || job.effortHours || 1;
    if (hours > remainingEffort(state)) return fail(state, `Needs ${hours}h of effort.`);
    for (const c of cost) { take(state, c.commodity, c.qty); spend(state, c.commodity, c.qty); }
    state.effortSpent += hours;
    if (tool) {
      tool.wear = Math.min(tool.max, tool.wear + R.tools.wearPerJob * wearFactor(state));
      if (tool.wear >= tool.max) { state.tools = state.tools.filter((x) => x.uid !== tool.uid); log(state, 'bad', `The ${D.name('tool', tool.id)} breaks.`); }
    }
    state.items = (state.items || []).concat(itemId);
    /* The town's alchemist brews it when the town has one, and a specialist's potion lasts longer (P-85, arcana.json brewing). */
    const brewer = (D.raw.arcana.brewing || {}).specialist;
    if (brewer && hasSpecialist(state, brewer)) state.brewed = (state.brewed || []).concat(itemId);
    log(state, 'good', `Brewed ${it.name} (${hours}h): it waits in the town until it is drunk.`);
    return true;
  }

  function trainSpecialist(state, profId) {
    const prof = D.byId.profession.get(profId);
    if (!ownedBuilding(state, 'guildhall')) return fail(state, 'Training needs a Guildhall.');
    if (state.workers < 2) return fail(state, 'You cannot spare the worker.');
    if (state.coin < prof.trainCost.coin) return fail(state, `Needs ${prof.trainCost.coin}${R.currency.symbol}.`);
    if (prof.trainCost.effortHours > remainingEffort(state)) return fail(state, 'Not enough effort left.');
    state.coin -= prof.trainCost.coin;
    state.effortSpent += prof.trainCost.effortHours;
    state.specialists.push(profId);
    log(state, 'good', `A worker becomes a ${prof.name}.`);
    return true;
  }

  /* ---------------------------------------------------------------- rounds */

  /**
   * A round opens: the counter moves on and last round's hours are gone. The
   * round itself is then three things in the order Book I prints them - the
   * event card, the Labour Roll, and the Actions phase - and startRound() does
   * the first two for a town on its own. A table of several seats does them
   * itself (docs/js/table.js), because a global card is turned once and hits
   * every town, and the market it shoves must be shoved once, not once a seat.
   */
  function openRound(state) {
    if (state.over) return false;
    state.round += 1;
    state.effortSpent = 0;
    return true;
  }

  function startRound(state) {
    if (!openRound(state)) return false;
    drawEvent(state);
    labourRoll(state);
    return true;
  }

  /**
   * Phase 2. Every worker rolls, with whatever is stepping or adding to the die
   * this round - and then the modifiers that were for this roll are spent.
   *
   * They used to be spent at the END of the round, after the Feeding phase had
   * just pushed its own: the variety bonus ("+1 an hour next round") and a riot
   * ("d4 until it settles") were each added with one round to run and struck
   * off a moment later, so neither ever reached a die. Spending them here, after
   * the roll they were for, is what lets a modifier earned at night be felt in
   * the morning.
   */
  function labourRoll(state) {
    const people = D.byId.people.get(state.peopleId);
    let die = people.effortDie;
    let flat = 0;
    let mult = 1;
    for (const m of state.modifiers) {
      if (m.roundsLeft <= 0) continue;
      if (m.dieStep) die = stepDie(die, m.dieStep);
      if (m.flat) flat += m.flat;
      if (m.mult) mult *= m.mult;
    }

    const size = dieSize(die);
    state.dice = [];
    /* A worker on the road (state.trader, docs/js/table.js) is not at the town to
       roll: a porter is "gone for the whole journey" and rolls no effort until
       home (Trade and the market, Loading and routes). */
    const home = state.workers - (state.trader ? 1 : 0);
    /* A potion for ONE worker (data/items.json play: worker-die, worker-reroll, docs/js/arcana.js)
       is that worker's die and nobody else's: the first worker drank it. */
    let oneStep = 0, reroll = false;
    for (const m of state.modifiers) { if (m.roundsLeft > 0 && m.oneStep) oneStep += m.oneStep; if (m.roundsLeft > 0 && m.oneReroll) reroll = true; }
    for (let i = 0; i < home; i++) {
      const own = i === 0 && oneStep ? stepDie(die, oneStep) : die, faces = i === 0 && oneStep ? dieSize(own) : size;
      let roll = 1 + Math.floor(state.rng() * faces);
      if (i === 0 && reroll) roll = Math.max(roll, 1 + Math.floor(state.rng() * faces));
      state.dice.push({ value: Math.max(0, roll + flat), die: own, spent: false });
    }
    /* An enslaved monster (Law 12.1.3, docs/js/battle.js) works on a die of its own, whatever the town's people roll. */
    for (const th of state.thralls || []) {
      const roll = 1 + Math.floor(state.rng() * dieSize(th.die));
      state.dice.push({ value: Math.max(0, roll + flat), die: th.die, spent: false, thrall: th.monster });
    }
    state.effort = state.dice.reduce((n, d) => n + d.value, 0);
    /* A card that halves the town's effort (Strike) halves the total, the odd hour lost. */
    if (mult !== 1) state.effort = Math.floor(state.effort * mult);

    for (const m of state.modifiers) m.roundsLeft -= 1;
    state.modifiers = state.modifiers.filter((m) => m.roundsLeft > 0);

    const note = flat ? ` (${flat > 0 ? '+' : ''}${flat} each)` : '';
    log(state, 'head', `— Round ${state.round} — ${state.workers} workers roll ${die}${note}: ${state.effort} hours.`);
    return true;
  }

  /**
   * The top card of the event deck (Law 10.1.1, 10.1.2): a deck of every card's
   * copies, shuffled off the shared dice, turned from the top; when it runs out
   * the discard pile is shuffled and play carries on. `holder` keeps the deck -
   * a town in the sandbox, the table when several seats share one deck. A card
   * turned goes to the discard pile; a card set aside (`setAside`, The Aerial
   * Post) waits there until its round and then joins the discards.
   */
  function shuffle(rng, list) {
    for (let i = list.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [list[i], list[j]] = [list[j], list[i]]; }
    return list;
  }
  function drawCard(holder) {
    const ev = holder.events || (holder.events = { deck: null, discard: [], aside: [] });
    if (!ev.deck) ev.deck = shuffle(holder.rng, D.cards.flatMap((c) => Array.from({ length: c.copies || 1 }, () => c.id)));
    if (holder.round !== undefined && ev.aside.length) {
      for (const a of ev.aside.filter((x) => x.round <= holder.round)) ev.discard.push(a.id);
      ev.aside = ev.aside.filter((x) => x.round > holder.round);
    }
    if (!ev.deck.length) { ev.deck = shuffle(holder.rng, ev.discard); ev.discard = []; }
    if (!ev.deck.length) return D.cards[0];
    const id = ev.deck.pop();
    ev.discard.push(id);
    return D.byId.card.get(id);
  }
  /** Take a card just turned off the discard pile and set it aside until `round` (The Aerial Post, Law 10.2.6). */
  function setAside(holder, id, round) {
    const ev = holder.events; if (!ev) return;
    const k = ev.discard.lastIndexOf(id);
    if (k >= 0) ev.discard.splice(k, 1);
    ev.aside.push({ id, round });
  }

  function drawEvent(state) {
    const card = drawCard(state);
    state.event = card;
    log(state, 'head', `Event: ${card.name} — ${card.text}`);
    applyEvent(state, card, { town: true, market: true });
    if (card.scope === 'offer' || card.scope === 'targeted') {
      log(state, '', 'This card needs a table decision — the sandbox leaves it to you.');
    }
  }

  /**
   * Only the mechanical effects a town engine can honestly apply. `parts` says
   * which half to apply: what the card does to a TOWN (its workers, its crops)
   * and what it does to the MARKET (a family of prices shoved). A table applies
   * the town half to every town the card's scope reaches and the market half
   * once, to the market itself.
   */
  function applyEvent(state, card, parts) {
    const p = parts || { town: true, market: true };
    for (const fx of card.effects || []) {
      if (p.town && fx.type === 'effort' && (fx.target === 'all-workers' || fx.target === 'workers-on-terrain')) {
        if (fx.op === 'flat') state.modifiers.push({ flat: fx.value, roundsLeft: fx.rounds || 1, from: card.id });
        if (fx.op === 'die-step') state.modifiers.push({ dieStep: fx.value, roundsLeft: fx.rounds || 1, from: card.id });
      }
      if (p.town && fx.type === 'crop' && fx.op === 'advance') {
        state.pending.filter((x) => x.kind === 'crop').forEach((x) => { x.roundsLeft = Math.max(0, x.roundsLeft - fx.value); });
      }
      if (p.town && fx.type === 'crop' && fx.op === 'pause') {
        state.pending.filter((x) => x.kind === 'crop').forEach((x) => { x.roundsLeft += fx.rounds || 1; });
      }
      if (p.town && fx.type === 'commodity-loss' && fx.op === 'coin-per-building') {
        const owed = state.buildings.length;
        const paid = Math.min(owed, Math.floor(state.coin / fx.value));
        state.coin -= paid * fx.value;
        if (paid < owed) raiseUnrest(state, owed - paid);
        log(state, 'bad', `${card.name}: paid ${paid * fx.value}${R.currency.symbol} for ${paid} of ${owed} buildings${paid < owed ? `; ${owed - paid} unrest for the rest` : ''}.`);
      }
      if (p.market && fx.type === 'price' && fx.op === 'shift' && fx.family) {
        shiftBand(state, fx.family, fx.value, fx.rounds);
      }
    }
  }

  /**
   * An event card shoves a whole family of prices. A line is per commodity now,
   * the way the market board's lines are, so a family shove is every line in
   * that family shoved — which is what "metals move two bands" always meant.
   */
  function shiftBand(state, family, steps, rounds) {
    /* A card's family is a category (food, drink, luxury) or a tag (metal: pig iron,
       steel, copper and gold are materials that carry it). */
    const hit = D.commodities.filter((c) => c.category === family || (c.tags || []).includes(family));
    if (!hit.length) return;
    const top = R.market.priceBands.length - 1;
    const moved = {};
    for (const c of hit) {
      const was = state.market.bands[c.id] ?? R.market.startingBandIndex;
      const now = clamp(was + steps, 0, top);
      state.market.bands[c.id] = now;
      if (now !== was) moved[c.id] = now - was;
    }
    /* "For N rounds" is a shove that comes back: what it actually moved (after
       the ends of the ruler cut it short) is written down and undone, and
       nothing else is. No rounds given means the shove stays. */
    if (rounds) (state.market.timed = state.market.timed || []).push({ moved, left: rounds });
    return moved;
  }

  /** Night: age every timed shove on a market, and undo the ones that have run their rounds. */
  function ageMarket(market) {
    const top = R.market.priceBands.length - 1;
    const ended = [];
    for (const sh of market.timed || []) {
      sh.left -= 1;
      if (sh.left > 0) continue;
      for (const [id, d] of Object.entries(sh.moved)) market.bands[id] = clamp((market.bands[id] ?? R.market.startingBandIndex) - d, 0, top);
      ended.push(sh);
    }
    market.timed = (market.timed || []).filter((sh) => !ended.includes(sh));
    return ended;
  }

  /**
   * Phases 4 to 6, for a town on its own. A table runs the same three pieces
   * itself - every town's tick, every town's feeding, then each MARKET rolled
   * once - because the market is a place, not a town (docs/js/table.js).
   */
  function endRound(state) {
    productionTick(state);
    feedingPhase(state);
    rollMarket(state);
    closeRound(state);
    return true;
  }

  /** Phase 4. Nothing is chosen: every progress track advances one step. */
  function productionTick(state) {
    // maturation and crops
    for (const p of state.pending) p.roundsLeft -= 1;
    const arrived = state.pending.filter((p) => p.kind === 'output' && p.roundsLeft <= 0);
    for (const p of arrived) {
      for (const o of p.outputs) make(state, o.commodity, o.qty);
      log(state, 'good', `Ready: ${p.outputs.map((o) => `${o.qty} ${D.name('commodity', o.commodity)}`).join(', ')}.`);
    }
    state.pending = state.pending.filter((p) => !(p.kind === 'output' && p.roundsLeft <= 0));
    for (const p of state.pending) {
      if (p.kind === 'crop' && p.roundsLeft === 0) log(state, 'good', `${D.name('commodity', p.crop)} is ripe.`);
    }

    woodsNight(state);

    // construction
    for (const site of state.sites) site.rounds += 1;
    const done = state.sites.filter((s) => s.points >= s.need && s.rounds >= s.minRounds);
    for (const s of done) {
      state.buildings.push({ uid: nextUid(state), id: s.id });
      const def = D.byId.building.get(s.id);
      if (s.repair) {
        /* A ruin's beds stand again empty, and fill one a round in a fed town (Law 7.1.1A). */
        if (s.ruin && def.housing) state.beds = bedsOf(state) + def.housing;
        log(state, 'good', `${def.name} ${s.ruin ? 'rebuilt from its ruin' : 'repaired'} - no points a second time.`);
        continue;
      }
      /* score.json building: its V box, or its tier where it prints none - once,
         the round it is finished; a repair scores nothing a second time. */
      addPoints(state, def.victoryPoints || (def.tier || 1) * pointRow('building').perTier, 'prosperity', `${def.name} finished`);
      /* A lumber camp reaches the forest round it (flora.json woods campWoods): once, however many camps. */
      if (s.id === 'lumber-camp' && state.woods && !state.woods.some((w) => w.camp)) {
        const more = Array.from({ length: woodsRule().campWoods || 0 }, () => newWood(state, true)).filter(Boolean);
        state.woods.push(...more);
        if (more.length) log(state, 'good', `The lumber camp reaches ${UI.plural(more.length, 'more wood')} beside the town.`);
      }
      if (def.housing) {
        /* P-22: a bed fills at the END of the round, after the Market phase, so a
           new mouth is not fed the night its hut is finished. */
        state.beds = bedsOf(state) + def.housing;
        state.arriving = (state.arriving || 0) + def.housing;
        log(state, 'good', `${def.name} finished — ${UI.plural(def.housing, 'worker')} will move in at the end of the round.`);
      } else {
        log(state, 'good', `${def.name} finished.`);
      }
    }
    state.sites = state.sites.filter((s) => !done.includes(s));
  }

  /**
   * Phase 5, in the order Book I prints it: the town eats, THEN what is left
   * over its storage is lost, THEN the spoil die is rolled.
   *
   * The overflow used to come first, which shed food to the weather before the
   * town had eaten it - a town holding exactly enough to eat, and a few slots
   * over its cap, lost dinner to a storage rule the chapter applies afterwards.
   */
  function feedingPhase(state) {
    feed(state);
    stockNight(state);

    const over = usedKg(state) - capacity(state);
    if (over > 0) {
      const sorted = Object.keys(state.stock).sort(
        (a, b) => D.valueDensity(D.byId.commodity.get(a)) - D.valueDensity(D.byId.commodity.get(b))
      );
      let toShed = Math.ceil(over / 2);
      for (const id of sorted) {
        if (toShed <= 0) break;
        const c = D.byId.commodity.get(id);
        const units = Math.min(state.stock[id], Math.ceil(toShed / c.massKg));
        take(state, id, units);
        toShed -= units * c.massKg;
        log(state, 'bad', `No room: ${units} ${c.name} lost to the weather.`);
      }
    }

    // The spoil check: the ochre die, once per perishable stack still held
    // (pricing.json spoil) - a die roll at the table, and the same die here.
    rollSpoil(state);
  }

  /** The end of the round, after the Market phase: is that the last one? */
  function closeRound(state) {
    weedsNight(state);
    /* A halt an event put on a building runs its rounds. */
    if (state.halted && state.halted.length) {
      for (const h of state.halted) h.rounds -= 1;
      state.halted = state.halted.filter((h) => h.rounds > 0);
    }
    if (state.barren && state.barren.length) {
      for (const b of state.barren) b.rounds -= 1;
      state.barren = state.barren.filter((b) => b.rounds > 0);
    }
    if (state.arriving) {
      state.workers += state.arriving;
      log(state, 'good', `${UI.plural(state.arriving, 'worker')} move in.`);
      state.arriving = 0;
    }
    /* P-34: in a town that ate in full this round, an empty bed fills. */
    const refill = Math.min(R.population.refillPerRound || 0, bedsOf(state) - state.workers);
    if (state.fedInFull && refill > 0) {
      state.workers += refill;
      log(state, 'good', `The town ate well: ${UI.plural(refill, 'worker')} move${refill === 1 ? 's' : ''} into an empty bed.`);
    }
    state.fedLast = !!state.fedInFull;
    state.fedInFull = false;
    if (state.round >= R.victory.gameLengthRounds) {
      state.over = true;
      log(state, 'head', `Game over after ${state.round} rounds. Score: ${score(state).total} points.`);
    }
  }

  /** How much food the town eats at its next Feeding: said once, read by feed() and by anything that shows it. */
  function foodNeed(state) {
    return (state.workers - (state.trader ? 1 : 0)) * R.population.foodPerWorkerPerRound +
      state.specialists.length * R.population.specialistUpkeep +
      (state.heroAtHome && R.upkeep && R.upkeep.food ? R.upkeep.food.perRound : 0) +
      (state.thralls || []).reduce((n, th) => n + th.food, 0) +
      (state.peopleId === 'halfling' ? 2 : 0); // Second Breakfast: a flat town surcharge
  }

  /** How many mouths the town's larder could feed tonight: bread feeds two, anything else one. */
  function larderFeeds(state) {
    return Object.entries(state.stock).reduce((n, [id, q]) => {
      const c = D.byId.commodity.get(id);
      return c && (c.category === 'food' || c.category === 'drink') && q > 0 ? n + q * (id === 'bread' ? 2 : 1) : n;
    }, 0);
  }

  /**
   * A feast (Law 7.2, *A feast*; P-111): the player says so during the day, and
   * that night the town eats feastFoodPerWorker for every mouth where it would
   * eat foodPerWorkerPerRound, and a feast eaten in full clears clearedByFeast.
   * A larder that cannot hold a feast feeds the town as on any other night.
   */
  function feastTonight(state) {
    const S = R.population.starvation, per = R.population.foodPerWorkerPerRound;
    const need = Math.ceil(foodNeed(state) * S.feastFoodPerWorker / per);
    return { need, can: larderFeeds(state) >= need };
  }

  function feed(state) {
    let need = foodNeed(state);
    const eaten = [];
    let feast = false;
    if (state.feast === state.round) {
      const f = feastTonight(state);
      if (f.can) { need = f.need; feast = true; }
      else log(state, 'bad', `Not enough in the larder for a feast (${f.need} wanted): the town eats as on any night.`);
      state.feast = null;
    }

    // Eat what will spoil first, then whatever is cheapest per unit fed.
    const larder = Object.keys(state.stock)
      .map((id) => D.byId.commodity.get(id))
      .filter((c) => c && (c.category === 'food' || c.category === 'drink'))
      .sort((a, b) => (a.perishRounds ? 0 : 1) - (b.perishRounds ? 0 : 1) || a.baseValue - b.baseValue);

    /* A household table (P-111) sets the table from as many kinds as the larder
       holds, one of each first, so the variety bonus (Law 7.2) comes whenever
       the stores allow it; the rest is eaten in the usual order. */
    const kinds = {};
    if (state.household) for (const c of larder) {
      if (need <= 0) break;
      if (!(state.stock[c.id] > 0)) continue;
      take(state, c.id, 1);
      need -= c.id === 'bread' ? 2 : 1;
      kinds[c.id] = 1;
    }
    for (const c of larder) {
      if (need <= 0) break;
      const feeds = c.id === 'bread' ? 2 : 1;
      const wanted = Math.min(state.stock[c.id] || 0, Math.ceil(need / feeds));
      if (wanted > 0) { take(state, c.id, wanted); need -= wanted * feeds; }
      const ate = wanted + (kinds[c.id] || 0);
      if (ate > 0) eaten.push(`${ate} ${c.name}`);
    }
    for (const c of larder) if (kinds[c.id] && !eaten.some((e) => e.endsWith(` ${c.name}`))) eaten.push(`1 ${c.name}`);

    const unrestBefore = state.unrest;
    state.fedInFull = need <= 0;
    if (need > 0) {
      raiseUnrest(state, need * R.population.starvation.unrestPerUnfedWorker);
      log(state, 'bad', `${need} mouth(s) went unfed. Unrest is now ${state.unrest}.`);
      /* score.json lastNight (R-102): the game's last Feeding costs points for every
         mouth it leaves unfed - the one time points come off the V columns. */
      if (SC.lastNight && state.round >= R.victory.gameLengthRounds) {
        const off = need * SC.lastNight.perMouth;
        if (!state.points) state.points = { prosperity: 0, industry: 0, network: 0, renown: 0 };
        state.points.lastNight = (state.points.lastNight || 0) - off;
        log(state, 'bad', `-${off} points: ${need} mouth(s) unfed on the last night.`);
      }
      const leaves = R.population.starvation.workerLeavesAt;
      if (unrestBefore < leaves && state.unrest >= leaves && state.workers > 1) {
        state.workers -= 1;
        log(state, 'bad', 'Unrest has risen to the leaving line: a worker leaves the town for good.');
      }
    } else {
      const variety = new Set(eaten.map((e) => e.split(' ').slice(1).join(' '))).size;
      let line = `${feast ? 'A feast' : 'Fed the town'}: ${eaten.join(', ') || 'nothing needed'}.`;
      if (variety >= R.population.foodVarietyBonus.threshold) {
        state.modifiers.push({ flat: 1, roundsLeft: 1, from: 'variety' });
        line += ' A varied table — +1 effort each next round.';
      }
      /* An enslaved monster adds its unrest "while it lives there" (Law 12.1.3): it does not ease below what they hold up (R-160). */
      const held = (state.thralls || []).reduce((n, th) => n + th.unrest, 0);
      /* A building with `calm` (the cathedral) eases unrest by that much more every night the town is fed (Law: People, food and unrest). */
      const calm = state.buildings.reduce((n, b) => n + ((D.byId.building.get(b.id) || {}).calm || 0), 0);
      const S = R.population.starvation, eases = (feast ? S.clearedByFeast : 1) + calm;
      if (state.unrest > held) {
        state.unrest = Math.max(held, state.unrest - eases);
        line += ` Unrest eases to ${state.unrest}.`;
      }
      log(state, 'good', line);
    }
    // P-22: a riot lasts exactly as long as unrest stands at the riot line or above.
    if (state.unrest >= R.population.starvation.unrestToRiot) {
      log(state, 'bad', 'The town is rioting — workers roll d4 while unrest stands at the line.');
      state.modifiers.push({ dieStep: -2, roundsLeft: 1, from: 'riot' });
    }
  }

  /**
   * Unrest never rises past the top of the town's unrest track
   * (rules.json population.starvation.unrestCeiling, atTheTop): a rise that
   * would take it higher is lost. The mini-map's ladder stops there for the
   * same reason. Who leaves, and when, is the Feeding phase's business.
   */
  function raiseUnrest(state, n) {
    state.unrest = Math.min(R.population.starvation.unrestCeiling, state.unrest + n);
    return state.unrest;
  }

  /** An enslaved monster comes to live in the town (Law 12.1.3): its unrest goes on now, and holds while it stays. */
  function takeThrall(state, thrall) {
    (state.thralls = state.thralls || []).push(thrall);
    raiseUnrest(state, thrall.unrest);
    log(state, 'bad', `The ${thrall.name} is chained in the town: unrest ${state.unrest}.`);
    return true;
  }

  /** The score as the V columns read it, by condition, and the total. It is
      kept as it is earned (addPoints); nothing is counted at the end. */
  function score(state) {
    const parts = Object.assign({ prosperity: 0, industry: 0, network: 0, renown: 0, lastNight: 0 }, state.points || {});
    parts.total = totalPoints(state);
    return parts;
  }

  function fail(state, message) {
    log(state, 'bad', message);
    return false;
  }

  /** Buildings the town could start right now, with the reason if it cannot. */
  function buildOptions(state) {
    return D.buildings
      .filter((def) => !def.perTile)
      .map((def) => {
        const blockers = [];
        if (def.requiresBuilding && !standsFor(state, def.requiresBuilding)) blockers.push(`needs a ${D.name('building', def.requiresBuilding)}`);
        if (def.requiresDeposit && !state.deposits.includes(def.requiresDeposit)) blockers.push(`needs a ${D.name('deposit', def.requiresDeposit)}`);
        if (def.requiresDepositAny && !def.requiresDepositAny.some((d) => state.deposits.includes(d))) blockers.push('needs a revealed deposit');
        if (def.terrain && !def.terrain.some((t) => state.terrain.includes(t)) &&
            !(def.orWaterside && waterside(state, def.orWaterside))) blockers.push('wrong terrain');
        if (def.waterside && !waterside(state, def.waterside)) blockers.push(`not waterside on ${def.waterside === 'sea' ? 'the sea' : def.waterside + ' water'}`);
        if (def.unique === 'per-town' && ownedBuilding(state, def.id)) blockers.push('already built');
        const short = (def.cost || []).filter((c) => !has(state, c.commodity, c.qty));
        if (short.length) blockers.push('short of ' + short.map((c) => `${c.qty} ${D.name('commodity', c.commodity)}`).join(', '));
        return { def, blockers, runnable: blockers.length === 0 };
      });
  }


  /* ------------------------------------------------------------- a career
   * A hero's lasting numbers, played off rules.json level, drink and
   * test - the same blocks the record sheet, the board's kit panel and the
   * rulebook print, so nothing here is a second copy of a rule. A `record` is
   * what the character record sheet holds: { level, deeds, rises: [stat...] }.
   */
  const deedsToReach = (level) => level * R.level.perLevel;

  /** Add deeds to a record and take every level they pay for. Returns the new
      record and the milestone levels reached on the way, each owed a rise. */
  function addDeeds(record, n) {
    let { level, deeds } = record;
    deeds += n;
    const milestones = [];
    while (level < R.level.to && deeds >= deedsToReach(level + 1)) {
      deeds -= deedsToReach(level + 1);
      level += 1;
      if (level % R.level.milestones.every === 0) milestones.push(level);
    }
    if (level >= R.level.to) deeds = 0;
    return { record: { ...record, level, deeds }, milestones };
  }

  /** What a quest is worth in deeds: its complexity, once per stage for a campaign. */
  function questDeeds(quest) {
    const stages = (quest.stages || []).length;
    return quest.complexity * (stages || 1);
  }

  /** May a hero at this level accept this quest? (rules.json level.questGate) */
  function canAccept(level, quest) { return level >= (quest.minLevel || 0); }

  /** One draught of drink: Charisma up, Wisdom down, Thirst eased. `fig` holds
      the live markers { charisma, wisdom, thirst, drunkDraughts }. */
  function drink(fig) {
    const pd = R.drink.perDraught;
    const next = { ...fig };
    next.charisma = Math.min(D.raw.components.board.track.to, fig.charisma + pd.charisma);
    const fell = Math.min(fig.wisdom, -pd.wisdom);
    next.wisdom = fig.wisdom - fell;
    next.wisdomLost = (fig.wisdomLost || 0) + fell;
    next.thirst = Math.max(0, (fig.thirst || 0) - R.upkeep.thirst.eased.perDraught);
    next.drunk = next.wisdom === 0;
    return next;
  }

  /** A night's sleep puts drink back: Charisma to the card, Wisdom up by what drink took. */
  function sober(fig, cardCharisma) {
    return { ...fig, charisma: cardCharisma, wisdom: fig.wisdom + (fig.wisdomLost || 0), wisdomLost: 0, drunk: false };
  }

  /** A test: d6 + the characteristic, against the card's number. */
  function test(rng, value, at) {
    const roll = 1 + Math.floor(rng() * 6);
    return { roll, total: roll + value, passed: roll + value >= at };
  }

  /** Thirst at the end of a round on a hex of this terrain, with no water to hand. */
  function thirstAfterRound(thirst, terrainId) {
    const t = D.byId.terrain ? D.byId.terrain.get(terrainId) : null;
    const extra = (t && t.upkeep && t.upkeep.thirst) || 0;
    return Math.min(R.upkeep.thirst.limit, thirst + R.upkeep.thirst.risePerRound + extra);
  }

  /** Hunger at the end of a round on a hex of this terrain, after `meals` meals
      (one is owed every round). The rise comes first and each meal takes
      eased.perMeal back off, so one meal a round holds it where it is. */
  function hungerAfterRound(hunger, terrainId, meals = 0) {
    const t = D.byId.terrain ? D.byId.terrain.get(terrainId) : null;
    const extra = (t && t.upkeep && t.upkeep.hunger) || 0;
    const up = Math.min(R.upkeep.hunger.limit, hunger + R.upkeep.hunger.risePerRound + extra);
    return Math.max(0, up - meals * R.upkeep.hunger.eased.perMeal);
  }

  /** One meal eaten: a rung off a provision card is Hunger eased. */
  const eat = (hunger) => Math.max(0, hunger - R.upkeep.hunger.eased.perMeal);

  global.Engine = {
    startingGround: { terrain: STARTING_TERRAIN, waters: STARTING_WATERS },
    newGame, newMarket, seatLine, isSeated, startRound, endRound,
    openRound, labourRoll, drawCard, setAside, applyEvent, shiftBand, ageMarket, productionTick, feedingPhase, closeRound,
    jobs, runJob, foundSite, workSite, buildOptions, buildRateFor, foodNeed, feastTonight, larderFeeds,
    pen, letGo, plantWood, give, take, pastureRoom, livestockHeld, lampLit,
    trade, quote, freightLeft, spendHours, priceOf, marketOf, rollMarket, rollSpoil, spend, craftTool, buyTool, toolPrice, trainSpecialist, brew, stepDie,
    battle, canFlee, runningPace, manaFrom, depletionModifier,
    score, addPoints, raiseUnrest, takeThrall, usedKg, capacity, bedsOf, wearFactor, remainingEffort, findTool, ownedBuilding,
    toolMax,
    zoneAt, spareTrees, forester, woodsOf: (state) => state.woods || [], grownIn, saplingsIn, tokensIn,
    deedsToReach, addDeeds, questDeeds, canAccept,
    drink, sober, test, thirstAfterRound, hungerAfterRound, eat,
  };
})(window);
