/*
 * Indexes and graph queries over the generated bundle.
 *
 * Everything here is derived — no game rules live in this file. If you find
 * yourself writing "and then the player pays…" in here, it belongs in engine.js.
 */
(function (global) {
  'use strict';

  const D = global.GAME_DATA;
  if (!D) throw new Error('docs/data/bundle.js is missing. Run: node tools/build-data.mjs');

  const commodities = D.commodities.commodities;
  const tools = D.tools.tools;
  const buildings = D.buildings.buildings;
  const recipes = D.recipes.recipes;
  const terrains = D.terrain.terrains;
  /* Where the coast terrain went: the waterside relationship, which is not a
     terrain and so is not in the list above. See data/terrain.json siting. */
  const siting = D.terrain.siting || {};
  const deposits = D.deposits.deposits;
  const modes = D.transport.modes;
  const figures = D.transport.figures;
  const peoples = D.peoples.peoples;
  const professions = D.peoples.professions;
  const cards = D.events.cards;
  const items = D.items.items;
  const monsters = D.monsters.monsters;
  const vehicles = D.vehicles.vehicles;
  const characters = D.characters.characters;
  const quests = D.quests.quests;
  /* The task deck: small personal deeds toward a hero's next level. */
  const tasks = (D.tasks && D.tasks.tasks) || [];
  /* The plant deck: a card's own words, over what data/flora.json says of the plant itself. */
  const plants = ((D.plantcards && D.plantcards.cards) || []).map((c) => {
    const s = D.flora.species.find((x) => x.id === c.id) || {};
    const named = (list, ids) => (ids || []).map((id) => (D.flora[list].find((x) => x.id === id) || { name: id }).name);
    return Object.assign({}, c, { kind: s.kind, kindName: named('kinds', [s.kind])[0], heightM: s.heightM, learn: s.learn, zoneNames: named('zones', s.zones), homeNames: named('realms', (s.realms || []).filter((r) => !(s.introduced || []).includes(r))) });
  });
  const recordsheet = D.recordsheet || null;
  /* The port deck, worked out in the browser the way tools/lib/ports.mjs works it
     out in the build: every price is a step along a commodity's printed row, the
     berth is a rank's base stepped along the same six bands. */
  const ports = (() => {
    const P = D.ports; if (!P) return [];
    const bands = D.rules.market.priceBands;
    const row = (base) => bands.map((b) => Math.max(1, Math.round(base * b)));
    /* A card names its own map, or is on the deck's (data/ports.json). */
    const boardOf = (id) => (D.maps || []).find((m) => m.id === id) || { settlements: [], routes: {} };
    const byC = new Map(D.commodities.commodities.map((c) => [c.id, c]));
    const trait = new Map(P.traits.map((t) => [t.id, t]));
    const good = (g) => { const c = byC.get(g.commodity); return { id: c.id, name: c.name, step: g.step, price: row(c.baseValue)[g.step] }; };
    return P.ports.map((p) => {
      const board = boardOf(p.map || P.map);
      const place = board.settlements.find((x) => x.id === p.settlement) || {};
      /* A town with no harbour has no quay, so no trait and no berth. */
      const t = p.trait ? trait.get(p.trait) : null;
      const feeRow = t ? row(P.berth.baseByRank[place.rank] || 0) : null;
      const start = P.start ? { population: P.start.populationByRank[place.rank], unrest: P.start.unrest } : null;
      const sails = ((board.routes || {}).shipping || [])
        .filter((r) => r.id.startsWith(p.settlement + '-') || r.id.endsWith('-' + p.settlement))
        .map((r) => { const [a, b] = r.name.split(' to '); return { to: a.toLowerCase() === p.name.toLowerCase() ? b : a, hexes: r.hexes.length }; })
        .sort((x, y) => x.hexes - y.hexes || x.to.localeCompare(y.to));
      return { ...p, map: p.map || P.map, mapName: board.name, rank: place.rank, trait: t, feeRow, fee: t ? feeRow[t.step] : null, start, cheap: p.cheap.map(good), dear: p.dear.map(good), sails };
    });
  })();
  /* The campaign system: the two modes, the campaigns, and the CAMPAIGN deck -
     one card per chapter, read in order. `chapter` is the kind a card is
     indexed under, because "campaign" is the storyline it belongs to. */
  const playModes = (D.campaigns && D.campaigns.modes) || [];
  const campaigns = (D.campaigns && D.campaigns.campaigns) || [];
  const chapters = ((D.campaigns && D.campaigns.cards) || []).slice().sort((a, b) => a.chapter - b.chapter);
  const spells = D.arcana.spells;
  const elements = D.arcana.elements;
  const enchantments = (D.arcana.enchantments || {}).cards || [];
  const modifications = D.modifications.modifications;
  const playerboard = D.playerboard;
  /* The pricing system whole, not unpacked: engine.js reads the dice, the
     ruler and the models straight off it, and nothing here is derived from it
     that the engine could not derive itself. */
  const pricing = D.pricing;
  const talismans = items.filter((i) => i.class === 'talisman');

  const index = (arr) => new Map(arr.map((x) => [x.id, x]));

  const byId = {
    commodity: index(commodities),
    tool: index(tools),
    building: index(buildings),
    recipe: index(recipes),
    terrain: index(terrains),
    deposit: index(deposits),
    mode: index(modes),
    figure: index(figures),
    people: index(peoples),
    profession: index(professions),
    card: index(cards),
    element: index(elements),
    enchantment: index(enchantments),
    modification: index(modifications),
    item: index(items),
    monster: index(monsters),
    vehicle: index(vehicles),
    character: index(characters),
    quest: index(quests),
    task: index(tasks),
    port: index(ports),
    plant: index(plants),
    campaign: index(campaigns),
    chapter: index(chapters),
    /* Boards and their settlements, so a campaign card can name where it happens
       by id and the page can say the name. */
    map: index(D.maps || []),
    place: index((D.maps || []).flatMap((m) => m.settlements || [])),
    pricing: index(pricing.models),
    spell: index(spells),
    wildlife: index((D.wildlife && D.wildlife.species) || []),
  };

  /* ------------------------------------------------------------------- art */

  const artFiles = D.art || { renders: {}, minimaps: {} };

  /** An entity's plate — {file, width, height, subject} — or null if it is not
      drawn yet. The render ids are the prompt headings in docs/art/prompts/: the
      card-code decks use their card code, monsters and peoples use their data id. */
  function art(kind, entity) {
    if (!entity) return null;
    const renderId =
      kind === 'monster' ? `monster-${entity.id}` :
      kind === 'people' ? `people-${entity.id}` :
      kind === 'character' ? `character-${entity.cardCode.toLowerCase()}` :
      kind === 'vehicle' ? `vehicle-${entity.cardCode.toLowerCase()}` :
      kind === 'item' && entity.class === 'talisman' ? `talisman-${entity.cardCode.toLowerCase()}` :
      kind === 'chapter' ? `campaign-${entity.id}` :
      kind === 'port' ? `port-${entity.id}` :
      kind === 'plant' ? `plant-${entity.id}` :
      null;
    return renderId ? artFiles.renders[renderId] || null : null;
  }

  /** Where to put a plate inside a window of `aspect` so that the subject is what
      you see: the image's size and offset as percentages of the window, ready for
      a `position: absolute` inside something with `overflow: hidden`. The crop is
      the same one tools/build-cards.mjs takes for the printed card — one plate,
      one idea of where its subject is. See docs/js/framing.js. */
  function artPlacement(plate, aspect) {
    if (!plate) return null;
    const box = Framing.crop(plate, plate.subject, aspect, artFiles.pad || 0,
      plate.focal, plate.focalTarget || artFiles.focalTarget);
    return {
      width: 100 / box.w,
      height: 100 / box.h,
      left: (-box.x / box.w) * 100,
      top: (-box.y / box.h) * 100,
    };
  }

  /* The sheet codes are positional by design: SET-NN is the Nth settlement of the
     board, TBM-NN the Nth land terrain - the orders are fixed in
     docs/minimaps/prompts/korvane-settlements.md and terrain-sheets.md.

     The eighth entry is COAST, which is no longer a terrain (data/terrain.json
     siting.waterside). It stays in the list because these sheets are shelved art
     that is committed, not generated (issue #18): the position is what names the
     file, so taking the retired name out would silently hand TBM-08's drawing to
     shallow water. Nothing ever asks for it now, and that is the correct amount
     of happening. */
  const TBM_TERRAINS = ['grassland', 'forest', 'hills', 'mountain', 'marsh', 'tundra', 'desert', 'coast', 'shallow-water'];
  const nn = (n) => String(n).padStart(2, '0');

  function placeSheet(map, settlementId) {
    const i = (map.settlements || []).findIndex((s) => s.id === settlementId);
    return i === -1 ? null : artFiles.minimaps[`SET-${nn(i + 1)}`] || null;
  }
  const groundSheet = (terrainId) => {
    const i = TBM_TERRAINS.indexOf(terrainId);
    return i === -1 ? null : artFiles.minimaps[`TBM-${nn(i + 1)}`] || null;
  };
  const holdingSheets = () =>
    [1, 2, 3, 4].map((n) => artFiles.minimaps[`PSM-${nn(n)}`]).filter(Boolean);

  /** All input/output pairs a recipe supports, primary first. */
  function variants(recipe) {
    const base = { inputs: recipe.inputs || [], outputs: recipe.outputs || [], primary: true };
    const alts = (recipe.alternatives || []).map((a) => ({
      inputs: a.inputs || [],
      outputs: a.outputs || [],
      primary: false,
    }));
    return [base, ...alts];
  }

  /** Fuel bundle options for a recipe, or [] if it burns nothing. */
  function fuelOptions(recipe) {
    if (!recipe.fuel) return [];
    return (D.recipes.fuelOptions[recipe.fuel] || []).filter((o) => o && o.inputs);
  }

  const producerIndex = new Map();
  const consumerIndex = new Map();

  function push(map, key, value) {
    if (!key) return;
    if (!map.has(key)) map.set(key, []);
    const list = map.get(key);
    if (!list.includes(value)) list.push(value);
  }

  for (const r of recipes) {
    for (const v of variants(r)) {
      v.outputs.forEach((o) => push(producerIndex, o.commodity, r));
      v.inputs.forEach((i) => push(consumerIndex, i.commodity, r));
    }
    fuelOptions(r).forEach((opt) => opt.inputs.forEach((i) => push(consumerIndex, i.commodity, r)));
  }
  for (const table of Object.values(D.recipes.rollTables || {})) {
    for (const res of Object.values(table.results || {})) {
      (res.outputs || []).forEach((o) => {
        const owner = recipes.find((r) => r.rollTable && D.recipes.rollTables[r.rollTable] === table);
        if (owner) push(producerIndex, o.commodity, owner);
      });
    }
  }

  const producersOf = (id) => producerIndex.get(id) || [];
  const consumersOf = (id) => consumerIndex.get(id) || [];

  /** Buildings whose construction cost includes this commodity. */
  const buildingsUsing = (id) => buildings.filter((b) => (b.cost || []).some((c) => c.commodity === id));
  const toolsUsing = (id) => tools.filter((t) => (t.craft?.inputs || []).some((c) => c.commodity === id));
  const itemsUsing = (id) => items.filter((it) => (it.inputs || []).some((c) => c.commodity === id));

  /** Recipes that can be run at a given building. */
  const recipesAt = (buildingId) =>
    recipes.filter((r) => r.site?.building === buildingId || r.site?.orBuilding === buildingId);

  /** Recipes runnable on bare terrain (no building needed). */
  const recipesOnTerrain = (terrainId) =>
    recipes.filter((r) => (r.site?.terrain || []).includes(terrainId) || (r.site?.orTerrain || []).includes(terrainId));

  const recipesUsingTool = (toolId) => recipes.filter((r) => r.tool === toolId);

  /**
   * Depth-first production chain for a commodity.
   * Returns a tree of { commodity, qty, via (recipe), children }, cycle-safe.
   */
  function chain(commodityId, depth, seen) {
    depth = depth === undefined ? 4 : depth;
    seen = seen || new Set();
    const node = { commodity: commodityId, via: null, children: [], terminal: false };
    if (depth <= 0 || seen.has(commodityId)) {
      node.terminal = true;
      return node;
    }
    const recipe = producersOf(commodityId)[0];
    if (!recipe) {
      node.terminal = true;
      return node;
    }
    node.via = recipe;
    const next = new Set(seen);
    next.add(commodityId);
    const variant = variants(recipe).find((v) => v.outputs.some((o) => o.commodity === commodityId)) || variants(recipe)[0];
    for (const input of variant.inputs) {
      node.children.push(Object.assign(chain(input.commodity, depth - 1, next), { qty: input.qty }));
    }
    const fuel = fuelOptions(recipe)[0];
    if (fuel) {
      for (const f of fuel.inputs) {
        node.children.push(Object.assign(chain(f.commodity, depth - 1, next), { qty: f.qty, isFuel: true }));
      }
    }
    return node;
  }

  /** How deep the cheapest chain to this commodity goes. Raw materials are tier 0. */
  const tierCache = new Map();
  function tierOf(commodityId, guard) {
    if (tierCache.has(commodityId)) return tierCache.get(commodityId);
    guard = guard || new Set();
    if (guard.has(commodityId)) return 0;
    guard.add(commodityId);
    const recipe = producersOf(commodityId)[0];
    let tier = 0;
    if (recipe) {
      const variant = variants(recipe).find((v) => v.outputs.some((o) => o.commodity === commodityId));
      const inputs = (variant ? variant.inputs : []).concat(fuelOptions(recipe)[0]?.inputs || []);
      tier = inputs.length ? 1 + Math.max(...inputs.map((i) => tierOf(i.commodity, guard))) : 0;
    }
    guard.delete(commodityId);
    tierCache.set(commodityId, tier);
    return tier;
  }

  /** Total effort hours to make one unit from scratch, ignoring what you already hold. */
  function effortToProduce(commodityId, guard) {
    guard = guard || new Set();
    if (guard.has(commodityId)) return 0;
    const recipe = producersOf(commodityId)[0];
    if (!recipe) return 0;
    guard.add(commodityId);
    const variant = variants(recipe).find((v) => v.outputs.some((o) => o.commodity === commodityId)) || variants(recipe)[0];
    const yielded = variant.outputs.find((o) => o.commodity === commodityId)?.qty || 1;
    const inputs = variant.inputs.concat(fuelOptions(recipe)[0]?.inputs || []);
    let total = recipe.effortHours || 0;
    for (const i of inputs) total += effortToProduce(i.commodity, guard) * i.qty;
    guard.delete(commodityId);
    return total / yielded;
  }

  /** Coin value per kilogram — the number that decides what is worth shipping. */
  function valueDensity(commodity) {
    return commodity.massKg ? commodity.baseValue / commodity.massKg : commodity.baseValue;
  }

  function search(query) {
    const groups = [
      ['commodity', 'Commodities', commodities],
      ['recipe', 'Recipes', recipes],
      ['building', 'Buildings', buildings],
      ['tool', 'Tools', tools],
      ['item', 'Items', items],
      ['terrain', 'Terrain', terrains],
      ['deposit', 'Deposits', deposits],
      ['card', 'Events', cards],
      ['people', 'Peoples', peoples],
      ['mode', 'Transport', modes],
      ['monster', 'Monsters', monsters],
      ['vehicle', 'Vehicles', vehicles],
      ['character', 'Characters', characters],
      ['quest', 'Quests', quests],
      ['task', 'Tasks', tasks],
      ['port', 'Ports', ports],
      ['plant', 'Plants', plants],
      ['campaign', 'Campaigns', campaigns],
      ['chapter', 'Campaign cards', chapters],
      ['spell', 'Spells', spells],
      ['enchantment', 'Enchantments', enchantments],
      ['modification', 'Modifications', modifications],
    ];
    const out = [];
    for (const [kind, label, list] of groups) {
      const hits = list.filter((e) => UI.matches(e, query));
      if (hits.length) out.push({ kind, label, hits });
    }
    return out;
  }

  global.GameData = {
    raw: D,
    rules: D.rules,
    commodities, tools, buildings, recipes, terrains, deposits, siting,
    modes, figures, peoples, professions, cards, items,
    monsters, vehicles, characters, quests, tasks, ports, plants, recordsheet, spells, talismans,
    playModes, campaigns, chapters,
    elements, enchantments, modifications, playerboard, pricing,
    art, artPlacement, placeSheet, groundSheet, holdingSheets,
    categories: {
      commodity: D.commodities.categories,
      building: D.buildings.categories,
      recipe: D.recipes.categories,
      event: D.events.categories,
      item: D.items.classes,
    },
    byId,
    variants, fuelOptions,
    producersOf, consumersOf, buildingsUsing, toolsUsing, itemsUsing,
    recipesAt, recipesOnTerrain, recipesUsingTool,
    chain, tierOf, effortToProduce, valueDensity, search,
    name(kind, id) {
      const entry = byId[kind]?.get(id);
      return entry ? entry.name : UI.titleize(id || '?');
    },
  };
})(window);
