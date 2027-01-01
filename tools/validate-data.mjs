#!/usr/bin/env node
/**
 * Referential-integrity check across data/*.json, driven by data/manifest.json.
 *
 * There is no dependency on a JSON Schema library on purpose: the useful errors
 * in a game dataset are almost never "wrong type", they are "you renamed a
 * commodity and forgot the six recipes that used it".
 *
 * Usage: node tools/validate-data.mjs [--quiet]
 */
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runInNewContext } from 'node:vm';

import { cardsOfDeck } from './lib/decks.mjs';
import { readTiles, tileSubjects, cellsOf, connected, bandOf, groundOf, bandFor, worldHexMm, plateIdOf, platesOf } from './lib/tiles.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DATA = join(ROOT, 'data');
const quiet = process.argv.includes('--quiet');

const errors = [];
const warnings = [];

function readJson(file) {
  const raw = readFileSync(join(DATA, file), 'utf8');
  try {
    return JSON.parse(raw);
  } catch (err) {
    errors.push(`${file}: not valid JSON - ${err.message}`);
    return null;
  }
}

const manifest = readJson('manifest.json');

/* manifest.maps.main names THE map and maps.shelved the boards kept out of sight.
   Both are names, so both must be boards that exist - a main map that has been
   renamed would quietly hand every screen back to whichever board sorts first. */
if (manifest.maps && (manifest.maps.main || manifest.maps.shelved)) {
  const mapIds = new Set(readdirSync(join(DATA, manifest.maps.dir)).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5)));
  if (manifest.maps.main && !mapIds.has(manifest.maps.main)) errors.push(`manifest: maps.main "${manifest.maps.main}" is not a file in data/${manifest.maps.dir}/`);
  for (const id of manifest.maps.shelved || []) {
    if (!mapIds.has(id)) errors.push(`manifest: maps.shelved "${id}" is not a file in data/${manifest.maps.dir}/`);
    if (id === manifest.maps.main) errors.push(`manifest: "${id}" is both the main map and shelved`);
  }
}
if (!manifest) {
  console.error('manifest.json is unreadable; nothing else can be checked.');
  process.exit(1);
}

/** dataset key -> parsed file */
const datasets = {};
for (const ds of manifest.datasets) {
  const parsed = readJson(ds.file);
  if (parsed) datasets[ds.key] = parsed;
}

/** Every file in data/ should be in the manifest, or it will silently rot. */
const known = new Set(['manifest.json', ...manifest.datasets.map((d) => d.file)]);
for (const file of readdirSync(DATA)) {
  if (file.endsWith('.json') && !known.has(file)) {
    warnings.push(`data/${file} exists but is not listed in manifest.json`);
  }
}

/** "terrain.features" -> the array of features inside terrain.json */
function resolveCollection(spec) {
  const [key, sub] = spec.split('.');
  const ds = datasets[key];
  const meta = manifest.datasets.find((d) => d.key === key);
  if (!ds || !meta) return null;
  const arr = sub ? ds[sub] : ds[meta.collection];
  return Array.isArray(arr) ? arr : null;
}

const idSets = new Map();
function idsOf(spec) {
  if (!idSets.has(spec)) {
    const arr = resolveCollection(spec);
    idSets.set(spec, arr ? new Set(arr.map((x) => x.id)) : null);
  }
  return idSets.get(spec);
}

/** Walk a dotted path with `[]` fan-out, collecting {value, where} pairs. */
function collect(root, path, label) {
  const parts = path.split('.');
  let cursor = [{ value: root, where: label }];
  for (const part of parts) {
    /* `[]` fans out over a list; `[][]` over a list of lists (a gift given one of several ways). */
    const depth = (part.match(/(\[\])+$/) || [''])[0].length / 2;
    const key = depth ? part.slice(0, -2 * depth) : part;
    let next = [];
    for (const node of cursor) {
      if (node.value == null || typeof node.value !== 'object') continue;
      const child = node.value[key];
      if (child == null) continue;
      next.push({ value: child, where: `${node.where}.${key}` });
    }
    for (let d = 0; d < depth; d++) {
      const fanned = [];
      for (const node of next) {
        if (!Array.isArray(node.value)) continue;
        node.value.forEach((v, i) => {
          const name = v && typeof v === 'object' && v.id ? v.id : i;
          fanned.push({ value: v, where: `${node.where}[${name}]` });
        });
      }
      next = fanned;
    }
    cursor = next;
  }
  return cursor;
}

/* --- 1. duplicate ids within each collection ------------------------------ */
for (const ds of manifest.datasets) {
  if (!ds.collection || !datasets[ds.key]) continue;
  const arr = datasets[ds.key][ds.collection];
  if (!Array.isArray(arr)) {
    errors.push(`${ds.file}: expected an array at "${ds.collection}"`);
    continue;
  }
  const seen = new Set();
  for (const entry of arr) {
    if (!entry.id) errors.push(`${ds.file}: an entry in "${ds.collection}" has no id`);
    else if (seen.has(entry.id)) errors.push(`${ds.file}: duplicate id "${entry.id}"`);
    else seen.add(entry.id);
    if (!entry.name) warnings.push(`${ds.file}: "${entry.id}" has no name`);
  }
}

/* --- 2. cross-file references --------------------------------------------- */
for (const check of manifest.references.checks) {
  const root = datasets[check.from];
  if (!root) continue;
  const valid = idsOf(check.to);
  if (!valid) {
    errors.push(`manifest: reference target "${check.to}" does not resolve to a collection`);
    continue;
  }
  const allow = new Set(check.allow || []);
  for (const hit of collect(root, check.path, check.from)) {
    const v = hit.value;
    if (v == null || typeof v === 'object') continue;
    if (allow.has(v)) continue;
    if (!valid.has(v)) {
      errors.push(`${check.from}: ${hit.where} = "${v}" is not a known ${check.to}`);
    }
  }
}

/* --- 3. game-specific sanity ---------------------------------------------- */
const recipes = datasets.recipes?.recipes ?? [];
const commodities = datasets.commodities?.commodities ?? [];
const buildings = datasets.buildings?.buildings ?? [];

// A building's sign (docs/js/shingles.js): every building with a face to put one on has one, off a picture and a wash that exist
{
  const SH = datasets.components?.world?.shingle, icons = new Set((datasets.commodities?.commodities ?? []).filter((c) => c.icon).map((c) => c.id));
  for (const b of SH ? datasets.buildings?.buildings ?? [] : []) {
    const s = b.sign;
    if (!s) { if (!(SH.noSign ?? []).includes(b.id)) errors.push(`buildings: "${b.id}" has no sign - nothing in the 3D world says what it is until it is pointed at (components.json world.shingle)`); continue; }
    if (s.commodity ? !icons.has(s.commodity) : !SH.marks?.[s.mark]) errors.push(`buildings: "${b.id}" sign shows "${s.commodity ?? s.mark}", which is neither a commodity with a picture nor one of world.shingle.marks`);
    if (s.wash && !SH.paint?.washes?.[s.wash] && !SH.washes?.[s.wash]) errors.push(`buildings: "${b.id}" sign has the wash "${s.wash}", which world.shingle.washes does not have`);
  }
}
// A building's sculpted model (its `hero`) is one components.json buildingModel.heroes fits, and its file is on the site.
{
  const BH = datasets.components?.buildingModel?.heroes;
  for (const b of buildings) {
    if (!b.hero) continue;
    const spec = BH?.models?.[b.hero];
    if (!spec) { errors.push(`buildings: "${b.id}" wears the sculpted model "${b.hero}", which components.json buildingModel.heroes.models does not have`); continue; }
    if (!existsSync(join(ROOT, 'docs/world', BH.base || 'models/buildings/', `${b.hero}.glb`))) errors.push(`buildings: "${b.id}" wears "${b.hero}", and docs/world/${BH.base || 'models/buildings/'}${b.hero}.glb is not there`);
    if (BH.aged && !BH.aged.not.includes(b.hero) && !existsSync(join(ROOT, 'docs/world', BH.aged.base, `${b.hero}.glb`))) errors.push(`buildings: "${b.id}" has no aged model docs/world/${BH.aged.base}${b.hero}.glb (tools/blender/age.py)`);
    if (spec.walls && !(Array.isArray(spec.walls) && spec.walls.length === 2 && spec.walls.every((v) => v > 0))) errors.push(`components: buildingModel.heroes.models.${b.hero}.walls must be [width, depth] in metres`);
    if (spec.ownLook && !(spec.script && existsSync(join(ROOT, spec.script)))) errors.push(`components: buildingModel.heroes.models.${b.hero} keeps its own look, so it names the Blender script that makes it (script), and that file must exist`);
  }
}

// Every commodity should be obtainable somehow, or it is a dead entry.
const produced = new Set();
for (const r of recipes) for (const o of r.outputs ?? []) produced.add(o.commodity);
for (const r of recipes) for (const alt of r.alternatives ?? []) for (const o of alt.outputs ?? []) produced.add(o.commodity);
for (const table of Object.values(datasets.recipes?.rollTables ?? {})) {
  for (const res of Object.values(table.results ?? {})) for (const o of res.outputs ?? []) produced.add(o.commodity);
}
for (const c of commodities) {
  if (produced.has(c.id)) continue;
  if ((c.tags ?? []).includes('import-only')) continue; // deliberately unobtainable except by trade
  warnings.push(`commodities: "${c.id}" is not the output of any recipe or roll table`);
}

// Every commodity should be wanted by something, or it is a dead end.
const consumed = new Set();
const eat = (list) => { for (const i of list ?? []) consumed.add(i.commodity); };
for (const r of recipes) { eat(r.inputs); for (const alt of r.alternatives ?? []) eat(alt.inputs); }
for (const b of buildings) eat(b.cost);
for (const t of datasets.tools?.tools ?? []) eat(t.craft?.inputs);
for (const i of datasets.items?.items ?? []) eat(i.inputs);
for (const m of datasets.transport?.modes ?? []) {
  eat(m.craft?.inputs);
  eat(m.fuelPerTile);
  eat(m.packaging);
  if (m.upgrade) consumed.add(m.upgrade.commodity);
}
for (const bundle of Object.values(datasets.recipes?.fuelOptions ?? {})) {
  if (Array.isArray(bundle)) for (const opt of bundle) eat(opt.inputs);
}
for (const c of commodities) {
  const isFood = c.category === 'food' || c.category === 'drink';
  const isLuxury = c.category === 'luxury';
  if (!consumed.has(c.id) && !isFood && !isLuxury) {
    warnings.push(`commodities: "${c.id}" is never consumed by anything`);
  }
}

// A recipe and its tool must agree, in both directions. `toolBonus` is the
// optional form: the tool improves the job rather than gating it.
const toolEnables = new Map((datasets.tools?.tools ?? []).map((t) => [t.id, new Set(t.enables ?? [])]));
const toolOf = (r) => r.tool || r.toolBonus?.tool || null;
for (const r of recipes) {
  const toolId = toolOf(r);
  if (!toolId) continue;
  const set = toolEnables.get(toolId);
  if (set && !set.has(r.id)) {
    errors.push(`tools: "${toolId}" is used by recipe "${r.id}" but does not list it in enables`);
  }
  if (r.tool && r.toolBonus) {
    errors.push(`recipes: "${r.id}" has both a required tool and a toolBonus — pick one`);
  }
}
for (const [toolId, set] of toolEnables) {
  for (const recipeId of set) {
    const r = recipes.find((x) => x.id === recipeId);
    if (r && toolOf(r) && toolOf(r) !== toolId) {
      warnings.push(`tools: "${toolId}" claims to enable "${recipeId}", but that recipe uses "${toolOf(r)}"`);
    }
    if (!r) warnings.push(`tools: "${toolId}" lists unknown recipe "${recipeId}" in enables`);
  }
}

// A tool marked optional must not be the hard requirement of anything.
for (const t of datasets.tools?.tools ?? []) {
  if (!t.optional) continue;
  const gated = recipes.filter((r) => r.tool === t.id);
  if (gated.length) {
    errors.push(`tools: "${t.id}" is marked optional but gates ${gated.map((r) => r.id).join(', ')}`);
  }
}

// Recipe fuel bundles must exist.
const fuelBundles = new Set(Object.keys(datasets.recipes?.fuelOptions ?? {}).filter((k) => !k.startsWith('$')));
for (const r of recipes) {
  if (r.fuel && !fuelBundles.has(r.fuel)) errors.push(`recipes: "${r.id}" uses unknown fuel bundle "${r.fuel}"`);
  if (r.rollTable && !datasets.recipes.rollTables?.[r.rollTable]) {
    errors.push(`recipes: "${r.id}" uses unknown roll table "${r.rollTable}"`);
  }
}

// Mass and strength are one system: an item weighs, a figure lifts, and what a
// figure lifts is its strength times a factor - there is no second number for it
// any more and no bar to print it on, so the checks are about whether the factor
// leaves the deck playable rather than about whether a ladder fits.
const carrying = datasets.rules?.carrying;
const peoples = datasets.peoples?.peoples ?? [];
const characters = datasets.characters?.characters ?? [];
const itemList = datasets.items?.items ?? [];

if (!carrying) errors.push('rules: no "carrying" block - items have mass and nothing says what it is for');
for (const c of characters) {
  if (typeof c.start?.burden !== 'number') errors.push(`characters: "${c.id}" has no start.burden - the B box prints the kilograms a hero can take on`);
  if (typeof c.start?.charisma !== 'number') errors.push(`characters: "${c.id}" has no start.charisma`);
  for (const k of ['hunger', 'thirst', 'level']) if (c.start?.[k] !== 0) errors.push(`characters: "${c.id}" start.${k} is not 0 - a card starts a hero fed and watered, and on their first road (the record sheet carries a returning hero's level)`);
  if (!(Number.isInteger(c.start?.pace) && c.start.pace >= 1)) errors.push(`characters: "${c.id}" has no start.pace of at least 1 - the P box is how far a hero walks in a round, and the track is set from it every round (travel.json pace)`);
  if (!(c.start?.wisdom >= 1)) errors.push(`characters: "${c.id}" has no start.wisdom of at least 1 - the I box is what a task card tests`);
}
// A hero stands in the 3D world as a sculpted person dressed as their card draws them (characters.json figure)
{
  const PH = datasets.components?.personModel?.heroes ?? {}, dress = PH.dress ?? {};
  for (const c of characters) {
    const fg = c.figure;
    if (!fg) { errors.push(`characters: "${c.id}" has no figure - how the hero stands in the 3D world (personModel.heroes.dress)`); continue; }
    if (!PH.models?.[fg.model]) errors.push(`characters: "${c.id}" figure.model "${fg.model}" is not one of personModel.heroes.models`);
    if (fg.cloak !== undefined && !/^#[0-9A-Fa-f]{6}$/.test(fg.cloak)) errors.push(`characters: "${c.id}" figure.cloak "${fg.cloak}" is not a #RRGGBB colour`);
    if (fg.held !== undefined && !(dress.held ?? []).includes(fg.held)) errors.push(`characters: "${c.id}" figure.held "${fg.held}" is not one of personModel.heroes.dress.held (${(dress.held ?? []).join(', ')})`);
    // the other looks a hero can change to (docs/js/formchange.js)
    if (fg.forms === undefined) continue;
    if (fg.forms.length < 2) errors.push(`characters: "${c.id}" figure.forms has ${fg.forms.length} - a hero who changes has two or more`);
    if (new Set(fg.forms.map((f) => f.id)).size !== fg.forms.length) errors.push(`characters: "${c.id}" figure.forms names a form twice`);
    if (!PH.forms?.effects?.[fg.change]) errors.push(`characters: "${c.id}" figure.change "${fg.change}" is not one of personModel.heroes.forms.effects`);
    for (const f of fg.forms) {
      for (const k of ['id', 'name', 'as']) if (!f[k]) errors.push(`characters: "${c.id}" has a form with no ${k}`);
      if (!PH.models?.[f.model]) errors.push(`characters: "${c.id}" form "${f.id}" model "${f.model}" is not one of personModel.heroes.models`);
      if (f.held !== undefined && !(dress.held ?? []).includes(f.held)) errors.push(`characters: "${c.id}" form "${f.id}" held "${f.held}" is not one of personModel.heroes.dress.held`);
    }
  }
}
for (const [set, list] of [['monsters', datasets.monsters?.monsters ?? []], ['vehicles', datasets.vehicles?.vehicles ?? []]]) {
  for (const m of list) {
    for (const k of ['burden', 'charisma', 'hunger', 'thirst']) if (typeof m.start?.[k] !== 'number') errors.push(`${set}: "${m.id}" has no start.${k} - every card prints a starting value for every track it walks`);
    for (const k of ['wisdom', 'level', 'renown']) if (k in (m.start ?? {})) errors.push(`${set}: "${m.id}" has start.${k} - wisdom and level are a character's career, and a ${set.slice(0, -1)} has none (and there is no renown)`);
  }
}
/* PACE IS ON THE CARD AND THE GROUND IS WHAT IT COSTS (travel.json pace). One
   home for movement: every vehicle and every transport mode must name a travel
   mode, every vehicle prints a pace to set its board from, and the on-foot row
   of the cost table is terrain.json moveCost - the two are one fact, so they
   may not disagree about what a hex of ground costs a walker. */
{
  const travelModes = datasets.travel?.modes?.list ?? [];
  const tById = new Map(travelModes.map((t) => [t.id, t]));
  const codes = datasets.travel?.terrainCodes ?? [];
  if (!travelModes.length) errors.push('travel: no modes.list - nothing says what a hex costs');
  for (const t of travelModes) {
    if (!(Number.isInteger(t.pace) && t.pace >= 1)) errors.push(`travel: mode "${t.id}" has no pace of at least 1 - a vehicle or figure with no card of its own moves on it`);
    for (const c of codes) {
      const v = t.hexCost?.[c];
      if (!(v === null || (Number.isInteger(v) && v >= 1))) errors.push(`travel: mode "${t.id}" hexCost.${c} is ${v} - a cost is a whole number of at least 1, or null for ground it cannot enter`);
    }
  }
  const foot = tById.get('on-foot');
  for (const ter of datasets.terrain?.terrains ?? []) {
    if (!foot || ter.moveCost >= 99) continue;
    if (foot.hexCost?.[ter.code] !== ter.moveCost) errors.push(`travel: on-foot hexCost.${ter.code} is ${foot.hexCost?.[ter.code]} but terrain "${ter.id}" moveCost is ${ter.moveCost} - a walker pays what the ground says it costs`);
  }
  for (const v of datasets.vehicles?.vehicles ?? []) {
    if (!tById.has(v.mode)) errors.push(`vehicles: "${v.id}" mode "${v.mode}" is not a travel.json mode - nothing says what a hex costs it`);
    if (!(Number.isInteger(v.start?.pace) && v.start.pace >= 1)) errors.push(`vehicles: "${v.id}" has no start.pace of at least 1 - its board's P track is set from it every round`);
  }
  for (const m of datasets.transport?.modes ?? []) {
    const id = m.travels ?? m.id;
    if (!tById.has(id)) errors.push(`transport: mode "${m.id}" travels as "${id}", which is not a travel.json mode`);
    if ('speed' in m || 'speedOnRoad' in m) errors.push(`transport: mode "${m.id}" carries a speed - pace and costs live in travel.json, once`);
  }
  /* what a dock, a harbour or a depot puts by (Law 9.7): a building some vehicle loads at, and a whole number of tokens */
  const freight = datasets.transport?.freight?.extra, loadsAt = new Set((datasets.transport?.modes ?? []).map((m) => m.requires).filter((x) => (datasets.buildings?.buildings ?? []).some((b) => b.id === x)));
  if (!freight) errors.push('transport: no freight.extra - the table reads what each loading building puts by from it');
  for (const [id, n] of Object.entries(freight ?? {})) {
    if (!loadsAt.has(id)) errors.push(`transport: freight.extra names "${id}", which no way of carrying requires - nobody could ever buy it`);
    if (!Number.isInteger(n) || n < 1) errors.push(`transport: freight.extra "${id}" is ${n} - a whole number of tokens, 1 or more`);
  }
  for (const f of datasets.transport?.figures ?? []) {
    if (f.id !== 'hero' && !(Number.isInteger(f.pace) && f.pace >= 1)) errors.push(`transport: figure "${f.id}" has no pace - a hired figure with no card moves on it`);
  }
}
/* A CAREER is a closed set of rules that point at each other - level,
   drink, upkeep and the terrain that drives it - and every pointer is checked
   here, because each of them is a number a chapter prints. */
{
  const R = datasets.rules ?? {};
  const L = R.level;
  if (!L) errors.push('rules: no "level" block - the L track has nothing to say what moves it');
  else {
    let sum = 0;
    for (let n = L.from + 1; n <= L.to; n++) sum += n * L.perLevel;
    if (L.toTop !== sum) errors.push(`rules: level.toTop is ${L.toTop} and the steps from ${L.from} to ${L.to} at ${L.perLevel} a step sum to ${sum}`);
    const tracks = new Set((datasets.playerboard?.tracks ?? []).map((t) => t.id));
    for (const c of L.milestones?.choose ?? []) if (!tracks.has(c.stat)) errors.push(`rules: level.milestones.choose raises "${c.stat}", which is not a track on the player board`);
    if (L.to > (datasets.components?.board?.track?.to ?? 20)) errors.push(`rules: level.to ${L.to} is past the board's ceiling`);
  }
  if (R.renown) errors.push('rules: renown is back - there is no Renown track; tolls and fees are paid in full');
  if (!R.drink?.perDraught) errors.push('rules: no drink.perDraught - the wineskin and the inn cup have nothing to do');
  const drinks = (datasets.commodities?.commodities ?? []).filter((c) => c.category === 'drink');
  if (!drinks.length) errors.push('rules: drink is "anything in the drink category" and commodities.json has nothing in it');
  if (!R.upkeep?.food?.perRound) errors.push('rules: no upkeep.food.perRound - a figure on the road has nothing to eat');
  const H = R.upkeep?.hunger;
  if (!H) errors.push('rules: no upkeep.hunger - the F track has nothing to say what moves it');
  else {
    if (!(H.risePerRound > 0 && H.eased?.perMeal > 0 && H.limit > 0)) errors.push('rules: upkeep.hunger needs risePerRound, eased.perMeal and limit');
    if (H.eased?.perMeal < H.risePerRound) errors.push('rules: upkeep.hunger.eased.perMeal is less than risePerRound - a meal a round must at least hold Hunger where it is');
    if (H.limit !== R.upkeep?.thirst?.limit) errors.push(`rules: hunger and thirst are twin clocks and must share a limit (${H.limit} against ${R.upkeep?.thirst?.limit})`);
    const top = datasets.components?.board?.track?.to ?? 20;
    if (H.limit > top) errors.push(`rules: upkeep.hunger.limit ${H.limit} is past the board's ceiling ${top}`);
  }
  for (const t of datasets.terrain?.terrains ?? []) {
    for (const k of Object.keys(t.upkeep ?? {})) if (!['thirst', 'hunger'].includes(k)) errors.push(`terrain: "${t.id}" upkeep.${k} - a terrain may only cost more thirst or more hunger`);
  }
  const provisions = itemList.filter((i) => i.class === 'provision');
  for (const pr of provisions) if (!(pr.uses > 0)) errors.push(`items: provision "${pr.id}" has no uses - its K ladder is the meals in it`);
}

for (const p of peoples) if (typeof p.burden?.base !== 'number') errors.push(`peoples: "${p.id}" has no burden.base - a figure with no card of its own needs a Burden to start from`);
for (const i of itemList) if (i.uses !== undefined && !(i.uses > 0)) errors.push(`items: "${i.id}" has uses ${i.uses} - capacity is what a container holds when full`);
for (const i of itemList) {
  if (typeof i.massKg !== 'number') errors.push(`items: "${i.id}" has no massKg`);
  else if (i.massKg <= 0) errors.push(`items: "${i.id}" has massKg ${i.massKg} - an item weighs something`);
}

const massOf = new Map(itemList.map((i) => [i.id, i.massKg]));
const carryOf = (burden) => burden ?? 0;
const biggestCarry = Math.max(
  0,
  ...characters.map((c) => carryOf(c.start?.burden)),
  ...peoples.map((p) => carryOf(p.burden?.base)),
);

for (const c of characters) {
  /* A character who cannot pick up the kit they are printed as starting with is
     a character whose first turn is a rules argument. */
  const kit = (c.startsWith ?? []).reduce((sum, id) => sum + (massOf.get(id) ?? 0), 0);
  const limit = carryOf(c.start?.burden);
  if (kit > limit) {
    errors.push(`characters: "${c.id}" starts with ${kit}kg of gear and Burden ${limit}kg`);
  }
}

for (const i of itemList) {
  if (typeof i.massKg === 'number' && i.massKg > biggestCarry) {
    warnings.push(`items: "${i.id}" weighs ${i.massKg}kg - more than any figure in the game can carry`);
  }
}

// Every terrain carries a MAP MARK, and no two carry the same one.
//
// The mark is the drawn symbol for that ground - a grass tuft, a conifer, a peak
// - and it is data on the terrain exactly as an element's mark is data on the
// element (components.json marks.terrain says how to draw one). A mini-map field
// is patterned with it, so a terrain with no mark is a sheet with no ground; two
// terrains sharing one is a sheet that lies about which ground it is.
{
  const seen = new Map();
  for (const t of datasets.terrain?.terrains ?? []) {
    const mark = t.mark;
    if (!mark?.path) {
      errors.push(`terrain: "${t.id}" has no mark - components.json marks.terrain has nothing to draw for it`);
      continue;
    }
    if (!mark.id) errors.push(`terrain: "${t.id}" has a mark with no id`);
    else if (seen.has(mark.id)) {
      errors.push(`terrain: "${t.id}" and "${seen.get(mark.id)}" both draw the "${mark.id}" mark - one ground, one symbol`);
    } else seen.set(mark.id, t.id);
  }
}

// Waterside: the relationship that replaced the coast terrain.
//
// A shore is not a kind of ground, so nothing declares it as a terrain any more
// (terrain.json siting.waterside). What a building or a recipe declares instead
// is WHICH WATER it wants beside it - "any", "fresh" or "sea" - and those three
// words are a vocabulary, which means they can be misspelt. This is the check
// that catches a dock asking for "coastal" water and getting nothing.
const waterside = datasets.terrain?.siting?.waterside;
if (!waterside) {
  errors.push('terrain: no siting.waterside - the coast terrain is gone and nothing says what took its job');
} else {
  const kinds = new Set(Object.keys(waterside.kinds ?? {}).filter((k) => !k.startsWith('$')));
  const terrainIds = idsOf('terrain') ?? new Set();
  for (const [kind, list] of Object.entries(waterside.kinds ?? {})) {
    if (kind.startsWith('$')) continue;
    for (const id of list) {
      if (!terrainIds.has(id)) errors.push(`terrain: siting.waterside.kinds.${kind} names "${id}", which is not a terrain`);
      else if (datasets.terrain.terrains.find((t) => t.id === id)?.family !== 'water') {
        errors.push(`terrain: siting.waterside.kinds.${kind} names "${id}", which is not water - a waterside tile is beside WATER`);
      }
    }
  }
  const sited = [
    ...(datasets.buildings?.buildings ?? []).flatMap((b) => [
      [`buildings: "${b.id}" waterside`, b.waterside],
      [`buildings: "${b.id}" orWaterside`, b.orWaterside],
    ]),
    ...(datasets.recipes?.recipes ?? []).flatMap((r) => [
      [`recipes: "${r.id}" site.waterside`, r.site?.waterside],
      [`recipes: "${r.id}" site.orWaterside`, r.site?.orWaterside],
    ]),
  ];
  for (const [label, want] of sited) {
    if (want === undefined) continue;
    if (!kinds.has(want)) {
      errors.push(`${label} wants "${want}" water beside it; terrain.json siting.waterside.kinds declares ${[...kinds].join(', ')}`);
    }
  }
}

// The summary strip on a card and the tracks on the board have to call a number
// by the same name, or a player setting up reads H off a card and looks for a
// letter that is not on the board.
const stripLetters = datasets.components?.statStrip?.letters ?? {};
const trackLetters = new Map((datasets.playerboard?.tracks ?? []).map((t) => [t.letter, t.id]));
for (const t of datasets.playerboard?.tracks ?? []) {
  const onStrip = stripLetters[t.id];
  if (onStrip === undefined) {
    errors.push(`components: the board has a ${t.label} track and statStrip.letters says nothing about "${t.id}" - a card that prints that number would have no letter to print it under`);
    continue;
  }
  if (onStrip !== t.letter) {
    errors.push(`components: the strip letters "${t.id}" ${onStrip} and the board letters it ${t.letter} - a card and a board may not call one number two things`);
  }
}
/* And the converse, which is the half that was missing: a CARD-ONLY letter may
   not borrow a letter a track already has. A monster's armour prints an A and
   nothing walks an A; the day something does, this says so rather than letting
   two different numbers answer to one letter across a table. */
for (const [stat, letter] of Object.entries(stripLetters)) {
  if (stat.startsWith('$')) continue;
  const owner = trackLetters.get(letter);
  if (owner && owner !== stat) {
    errors.push(`components: statStrip.letters calls "${stat}" ${letter}, and the board's ${owner} track is already ${letter} - one letter, one number`);
  }
}

// The player board, and the ceiling it puts on the whole game.
//
// Every track runs the same range, 0 to a printed maximum, and that maximum is
// not the board's business alone: a character with 15 health or a hull of 15
// would walk its token off the top and nobody would notice until
// it was printed. So the board declares what has to fit, and it is all checked
// here rather than trusted.
const boardSpec = datasets.playerboard;
const boardShape = datasets.components?.board;

/** "characters.characters[].health" -> every number at that path. */
function valuesAt(qualified) {
  const dot = qualified.indexOf('.');
  const key = qualified.slice(0, dot);
  const path = qualified.slice(dot + 1);
  const root = datasets[key];
  if (!root) return null;
  return collect(root, path, key).map((hit) => hit.value).filter((v) => typeof v === 'number');
}

if (boardSpec && boardShape) {
  const { from, to } = boardShape.track;
  const letters = new Set();

  for (const t of boardSpec.tracks ?? []) {
    if (t.letter?.length !== 1) errors.push(`playerboard: track "${t.id}" needs a single-letter head, not "${t.letter}"`);
    else if (letters.has(t.letter)) errors.push(`playerboard: two tracks are called "${t.letter}" - a player has to be able to say which one`);
    else letters.add(t.letter);

    let step = t.step;
    if (step === undefined && t.stepFrom) {
      const [key, ...rest] = t.stepFrom.split('.');
      let node = datasets[key];
      for (const part of rest) node = node?.[part];
      step = node;
      if (typeof step !== 'number') {
        errors.push(`playerboard: track "${t.id}" reads its step from "${t.stepFrom}", which does not resolve to a number`);
        continue;
      }
    }
    if (typeof step !== 'number' || step <= 0) {
      errors.push(`playerboard: track "${t.id}" has no step - a rung has to be worth something`);
      continue;
    }
    if (t.kind === 'harm' && step !== 1) {
      errors.push(`playerboard: track "${t.id}" is a harm track stepping ${step} - a harm track never skip-counts (components.json bars.harm)`);
    }

    /* A score column is a digit, not a ladder with a ceiling: it is checked with
       the board's geometry below, against score.json. */
    if (t.place === 'score') continue;
    const covers = t.covers;
    if (typeof covers?.value !== 'number') {
      errors.push(`playerboard: track "${t.id}" does not say what it has to cover`);
      continue;
    }
    /* The number is restated on the track so the board can be checked without
       the whole ruleset in context; the paths are what stop it going stale. */
    for (const qualified of covers.paths ?? []) {
      const found = valuesAt(qualified);
      if (!found) {
        errors.push(`playerboard: track "${t.id}" points at "${qualified}", whose dataset is not in the manifest`);
        continue;
      }
      const max = found.length ? Math.max(...found) : null;
      if (max !== null && max > covers.value) {
        errors.push(`playerboard: track "${t.id}" says it covers ${covers.value}, but ${qualified} now tops out at ${max}`);
      }
    }
    if (to * step < covers.value) {
      errors.push(`playerboard: the ${t.label} track runs to ${to * step}, and has to cover ${covers.value} - the token would walk off the top`);
    }
  }

  /* The board's ceiling is the game's ceiling. This is the sweep that keeps it
     true: every number a token walks, checked against the top rung. */
  for (const qualified of boardSpec.ceiling?.paths ?? []) {
    const found = valuesAt(qualified);
    if (!found) {
      errors.push(`playerboard: ceiling path "${qualified}" does not resolve to a dataset`);
      continue;
    }
    const over = found.filter((v) => v > to || v < from);
    if (over.length) {
      errors.push(`playerboard: ${qualified} has ${over.length} value(s) outside the board's ${from}-${to} - ${[...new Set(over)].sort((a, b) => b - a).join(', ')}`);
    }
  }

  /* The slots take cards from somewhere, and "somewhere" has to be a dataset. */
  const datasetKeys = new Set(manifest.datasets.map((d) => d.key));
  for (const slot of boardSpec.slots ?? []) {
    for (const takes of slot.takes ?? []) {
      if (!datasetKeys.has(takes)) errors.push(`playerboard: slot "${slot.id}" takes "${takes}", which is not a dataset`);
    }
  }

  /* The board's geometry is what is left over once the cards have had theirs,
     so adding a track or growing a card silently narrows the columns. Below the
     width of the token that walks them, the board has run out of room.

     Two kinds of track now, and only one of them is in the middle. A COLUMN
     track counts something about the figure in the recess and there is one of
     those; a KIT track counts something about a card in a slot and there are
     four of those, drawn as narrow ladders against the recesses. So the kit
     block is wider than the two cards by four ladders, and the columns get
     what is left after that - which is the arithmetic that has to be recomputed
     here rather than trusted, because it is exactly the sum tools/build-board.mjs
     is also doing and the two must not be able to agree by sharing a bug. */
  const card = datasets.components.stock.card;
  const slotW = card.widthMm + 2 * boardShape.slot.clearanceMm;
  const contentW = boardShape.sheet.widthMm - 2 * boardShape.marginMm;
  const contentH = boardShape.sheet.heightMm - 2 * boardShape.marginMm;
  /* The kit cards and their ladders are drawn on the items board now; the
     player board's right-hand side is the score. */
  const kitCount = (datasets.itemboard?.slots ?? []).find((s) => s.id === 'kit')?.count ?? 0;
  const scoreTracks = (boardSpec.tracks ?? []).filter((t) => t.place === 'score');
  const tracks = boardSpec.tracks ?? [];
  const columnTracks = tracks.filter((t) => (t.place ?? 'column') === 'column');
  const kitTracks = tracks.filter((t) => t.place === 'kit');
  const pipMm = datasets.components.tokens?.pip?.diameterMm ?? 0;
  const KT = boardShape.kitTrack;
  const FR = boardShape.frame;
  /* Every track is a slot in the laser-cut frame: a lane and a notch, each a pip
     plus the frame's clearance wide, with at least the frame's thinnest wall
     between any two cuts. Recomputed here from the data rather than trusted from
     tools/build-board.mjs, so the two cannot agree by sharing a bug. */
  const mark = pipMm + FR.clearanceMm;
  const wall = FR.minWallMm;
  const aim = FR.wallMm ?? wall;
  if (aim < wall) errors.push(`components: board.frame.wallMm (${aim}) is under minWallMm (${wall}) - the wall the layout aims for cannot be thinner than the one it refuses`);
  if (kitTracks.length > 2) errors.push(`playerboard: ${kitTracks.length} kit tracks - a kit ladder shares one lane between at most two`);
  /* Every column on the sheet - the ten up the middle and the score digits on
     the right - is cut at one width: the frame's aim between any two. The digits
     are as many as that leaves room for once the card pocket and one gutter
     have had theirs (tools/build-board.mjs does the same sum; recomputed here). */
  if (scoreTracks.length > 1) errors.push(`playerboard: ${scoreTracks.length} score tracks - there is one score, kept in one row of digit columns`);
  const scoreGap = scoreTracks.length ? boardShape.gutterMm : 0;
  const spanW = contentW - slotW;
  const fits = Math.floor((spanW - scoreGap - aim) / (2 * mark + aim));
  const digits = scoreTracks.length ? fits - columnTracks.length : 0;
  const scoreSpec = datasets.score;
  if (scoreTracks.length) {
    const t = scoreTracks[0];
    if (!scoreSpec) errors.push('playerboard: the board has a score track and data/score.json is not in the manifest');
    else {
      if (scoreSpec.track !== t.id) errors.push(`score: score.json keeps its points on "${scoreSpec.track}", and the board's score track is "${t.id}"`);
      if (digits < scoreSpec.digits.min) errors.push(`playerboard: ${columnTracks.length} column tracks leave room for ${digits} score digit(s), under score.json digits.min (${scoreSpec.digits.min}) - the board has run out of width`);
    }
    if (t.digits?.from !== 0 || t.digits?.to !== 9) errors.push('playerboard: a score column is a digit, 0 to 9 - one that is not cannot be read as a place in a number');
  }
  const n = (columnTracks.length + digits) || 1;
  const columnWall = (spanW - scoreGap - n * 2 * mark) / (n + 1);
  if (columnWall < wall) {
    errors.push(`playerboard: ${columnTracks.length} column tracks and ${digits} score digits leave ${columnWall.toFixed(2)}mm of ply between two columns, under the frame's ${wall}mm floor - the board has run out of middle`);
  }
  const colRung = (contentH - boardShape.track.headMm) / (boardShape.track.to - boardShape.track.from + 1);
  const kitRung = (contentH - KT.headMm) / (KT.to - KT.from + 1);
  for (const [what, rung] of [['column', colRung], ['kit ladder', kitRung]]) {
    if (rung < mark + wall) {
      errors.push(`playerboard: a ${what} rung is ${rung.toFixed(2)}mm, and a ${mark.toFixed(1)}mm notch with a ${wall}mm tooth between notches needs more - the teeth would snap`);
    }
  }
  for (const t of kitTracks) {
    if ((t.count ?? 1) !== kitCount) {
      errors.push(`playerboard: the ${t.label} track says there are ${t.count ?? 1} of it and the items board has ${kitCount} kit slots - one ladder per slot or a player has a card whose ${t.name.toLowerCase()} nobody is counting`);
    }
  }
  /* the ceiling a kit track reaches is its own ladder's, not the columns' */
  for (const t of kitTracks) {
    const top = KT.to * (t.step ?? 1);
    if ((t.covers?.value ?? 0) > top) errors.push(`playerboard: the ${t.label} ladder runs to ${top} and has to cover ${t.covers.value}`);
  }
}

// The score: every way to score names one of the victory conditions, says when,
// and either prints its figure or says where the figure is printed - never both,
// never neither (the same bargain the pricing models make).
{
  const sc = datasets.score;
  const conds = new Set((datasets.rules?.victory?.conditions ?? []).map((c) => c.id));
  for (const p of sc?.points ?? []) {
    if (!conds.has(p.condition)) errors.push(`score: "${p.id}" scores under "${p.condition}", which is not a condition in rules.json victory`);
    if (!p.when?.trim()) errors.push(`score: "${p.id}" does not say when it scores - every point is scored the moment something happens`);
    const typed = typeof p.scores === 'number';
    if (typed === !!p.printed) errors.push(`score: "${p.id}" must either state its points (scores) or say where they are printed (printed), not ${typed ? 'both' : 'neither'}`);
  }
  for (const c of conds) if (sc && !(sc.points ?? []).some((p) => p.condition === c)) errors.push(`score: nothing scores under the "${c}" condition - a heading with no points under it is a promise`);
  if (sc && !(sc.fame?.every > 0)) errors.push('score: fame.every has to be a number of points - how many make a deed');
  if (sc && sc.fame?.every && Math.log10(sc.fame.every) % 1 !== 0) errors.push(`score: fame.every is ${sc.fame.every}, and a deed of fame is read off a column moving, so it has to be a place in the number - 10, 100`);
  /* A V box is a bonus for the building that prints one: it may not score less
     than the tier it would have scored on a building that prints none. Two of
     the four did, before the scale went up, and nothing said so. */
  const perTier = sc?.points?.find((p) => p.id === 'building')?.perTier;
  if (sc && !(perTier > 0)) errors.push('score: the building row has to say perTier - what a tier scores on a building with no V box');
  for (const b of buildings) {
    if (b.victoryPoints && perTier && b.victoryPoints <= (b.tier || 1) * perTier) errors.push(`buildings: "${b.id}" prints ${b.victoryPoints} in its V box, no more than its tier ${b.tier} would score without one (${(b.tier || 1) * perTier})`);
  }
  /* A card that scores says so twice - the field the rulebook prints and the
     line on the card - so the two have to say the same figure. */
  for (const it of datasets.items?.items ?? []) {
    if (!it.victoryPoints) continue;
    const line = `Scores ${it.victoryPoints.toLocaleString('en-GB')} victory point${it.victoryPoints === 1 ? '' : 's'}`;
    if (!(it.effects ?? []).some((e) => e.startsWith(line))) errors.push(`items: "${it.id}" scores ${it.victoryPoints} and no line on its card says "${line}"`);
  }
}

// Strength is on both sides of every fight, so both sides have to have one, and
// a character should not wander far from what their people are built like.
const strengthOf = new Map(peoples.map((p) => [p.id, p.strength?.base]));
for (const p of peoples) {
  if (typeof p.strength?.base !== 'number') errors.push(`peoples: "${p.id}" has no strength.base - strength is a difference, and a difference needs both sides`);
}
for (const c of characters) {
  if (typeof c.strength !== 'number' || c.strength <= 0) {
    errors.push(`characters: "${c.id}" has no strength - every fight reads one off the card`);
    continue;
  }
  const base = strengthOf.get(c.people);
  if (typeof base === 'number' && Math.abs(c.strength - base) > 2) {
    warnings.push(`characters: "${c.id}" is strength ${c.strength} against a ${c.people} base of ${base} - a long way off their people`);
  }
}
for (const m of datasets.monsters?.monsters ?? []) {
  if (typeof m.strength !== 'number' || m.strength <= 0) {
    errors.push(`monsters: "${m.id}" has no strength - it is half of every attack roll it makes`);
  }
}
// A monster's figure in the 3D world (docs/js/monsterform.js): a body the kit has, a plan it can size, extras it can draw.
{
  const AM = datasets.components?.animalModel ?? {}, MF = datasets.components?.monsterFigure ?? {};
  for (const m of datasets.monsters?.monsters ?? []) {
    const f = m.figure;
    if (!f) continue;
    { const hm = (AM.heroes?.models ?? {})[f.hero]; if (hm?.ownLook && !(hm.script && existsSync(join(ROOT, hm.script)))) errors.push(`components: animalModel.heroes.models.${f.hero} keeps its own look, so it names the Blender script that makes it (script), and that file must exist`); }
    if (f.hero && !(AM.heroes?.models ?? {})[f.hero]) errors.push(`monsters: "${m.id}" figure wears "${f.hero}", which components.json animalModel.heroes.models does not have`);
    if (!f.form || !(AM.plans ?? {})[f.form.plan]) errors.push(`monsters: "${m.id}" figure has no form, or a plan components.json animalModel.plans does not have`);
    else for (const k of ['length', 'height']) if (!(f.form[k] > 0)) errors.push(`monsters: "${m.id}" figure form has no ${k}`);
    for (const e of f.extras ?? []) if (!(MF.extras ?? {})[e] || e.startsWith('$')) errors.push(`monsters: "${m.id}" figure names extra "${e}", which components.json monsterFigure.extras does not have`);
  }
}

// Armour is the other half of a battle total, and DEFENCE is not - there is no
// defence any more anywhere in the game. It was a rating that shifted a to-hit
// roll, and there is no to-hit roll: a battle is one opposed total, in which a
// number that makes you harder to hit and a number that soaks the hit are the
// same number. So the check that used to demand a defence now forbids one, and
// it forbids it on every record in the game rather than on the three that used
// to carry it - a field left lying around in one file is how two halves of a
// repository end up playing different games.
const RETIRED_FIELDS = [
  { field: 'defence', became: 'armour, and only on a monster - a character\'s armour is whatever is in their kit slots' },
  { field: 'combatDice', became: 'battle, a flat number added to your side of the roll' },
  { field: 'armourValue', became: 'armour' },
  { field: 'baseDurability', became: 'baseWear, on the board\'s own 0-14 scale' },
];
for (const [key, ds] of Object.entries(datasets)) {
  const walk = (node, path) => {
    if (Array.isArray(node)) { node.forEach((v, i) => walk(v, `${path}[${i}]`)); return; }
    if (!node || typeof node !== 'object') return;
    for (const r of RETIRED_FIELDS) {
      if (Object.prototype.hasOwnProperty.call(node, r.field)) {
        errors.push(`${key}: ${path}.${r.field} is a retired field - it is ${r.became} now`);
      }
    }
    for (const [k, v] of Object.entries(node)) if (!k.startsWith('$')) walk(v, `${path}.${k}`);
  };
  walk(ds, key);
}

// A monster brings two numbers to a meeting that a character does not: what its
// hide is worth in a battle, and how fast it is - because whether you may run
// away at all is a comparison against that second one.
for (const m of datasets.monsters?.monsters ?? []) {
  if (typeof m.armour !== 'number' || m.armour < 0) {
    errors.push(`monsters: "${m.id}" has no armour - it is added to its side of every battle roll, and a monster with none has to say so with a 0`);
  }
  if (typeof m.pace !== 'number' || m.pace < 1) {
    errors.push(`monsters: "${m.id}" has no pace - a party may only flee something it can outpace (rules.json conflict.flee), and a monster with no pace cannot be fled from or stood against`);
  }
}

// A hireling is a figure in a battle like any other, and conflict.battle totals
// a strength, a weapon and what they are wearing off whoever is fighting.
for (const h of datasets.rules?.hirelings?.options ?? []) {
  if (typeof h.strength !== 'number' || typeof h.armour !== 'number' || typeof h.battle !== 'number') {
    errors.push(`rules: hireling "${h.id}" needs a strength, an armour and a battle - the inn's board prints all three, and a battle total needs all three`);
  }
}

// The one line of arithmetic the player board prints, and it cannot print a
// missing one.
const battle = datasets.rules?.conflict?.battle;
if (!battle?.rule || !battle?.formula) {
  errors.push('rules: no conflict.battle with a rule and a formula - the player board prints this and data/playerboard.json panel.aside points at it');
}
if (!datasets.rules?.conflict?.flee?.rule) {
  errors.push('rules: no conflict.flee.rule - running away is an option on every monster card and the rule for it has to exist somewhere');
}

// Coin has mass now, and the two halves of that statement have to agree: a
// weight on the currency, and coin off the list of things that are not carried.
const currency = datasets.rules?.currency ?? {};
if (typeof currency.massKgEach !== 'number' || currency.massKgEach <= 0) {
  errors.push('rules: currency.massKgEach is not a positive number - a coin weighs something now (rules.json carrying.coin) and the number is what a figure is loaded against');
}
if ((datasets.rules?.carrying?.notCarried ?? []).some((x) => /^coin\b/i.test(String(x).trim()))) {
  errors.push('rules: carrying.notCarried still lists coin, and carrying.coin says it counts - one of the two is wrong and a player would find whichever suited them');
}

// Everything a figure carries wears out, and the two files that say so have to
// agree about which things do not: a potion is drunk and a talisman holds mana,
// and friction is not what either of them is about.
for (const i of datasets.items?.items ?? []) {
  const exempt = i.class === 'potion' || i.class === 'talisman';
  if (exempt && i.wear !== undefined) {
    errors.push(`items: "${i.id}" is a ${i.class} and carries a wear - a ${i.class} is spent rather than worn out (rules.json wear.neverWears)`);
  }
  if (!exempt && (typeof i.wear !== 'number' || i.wear < 1)) {
    errors.push(`items: "${i.id}" has no wear - every item a figure carries walks a W track beside its own kit slot, and a card with no W box is a card the board cannot be set from`);
  }
  if (i.class === 'weapon' && (typeof i.battle !== 'number' || i.battle < 1)) {
    errors.push(`items: weapon "${i.id}" has no battle - it is what the weapon adds to your side of the roll`);
  }
  if (i.class === 'armour' && (typeof i.armour !== 'number' || i.armour < 1)) {
    errors.push(`items: armour "${i.id}" has no armour - it is what the piece adds to your side of the roll`);
  }
}
for (const t of datasets.tools?.tools ?? []) {
  if (typeof t.baseWear !== 'number' || t.baseWear < 1) {
    errors.push(`tools: "${t.id}" has no baseWear - a tool is the first thing in this game that wore out and it is still one of them`);
  }
}

// Every character card prints what the character starts with in coin, and a
// character who starts with nothing is a character who cannot buy a torch.
for (const c of characters) {
  if (typeof c.startingGold !== 'number' || c.startingGold <= 0) {
    errors.push(`characters: "${c.id}" has no startingGold - it is a box on the summary strip and it has to have something in it`);
  }
}

// The battle roll is two dice a side, and the two sides have to be rolling the
// same number of the same kind of die. There is no clamp to check any more,
// because there is no target number to clamp: the check that replaced it is that
// the colours are the market's own, which is the whole reason this rule reads the
// way it does.
{
  const bd = datasets.rules?.conflict?.battleDice ?? {};
  const colours = new Set((datasets.pricing?.dice?.sets ?? []).map((d) => d.colour));
  if (typeof bd.count !== 'number' || bd.count < 1 || typeof bd.faces !== 'number' || bd.faces < 2) {
    errors.push(`rules: conflict.battleDice is ${JSON.stringify(bd)} - a battle is an opposed roll and both sides need a count and a face count`);
  }
  for (const side of ['yours', 'theirs']) {
    if (!colours.has(bd[side])) {
      errors.push(`rules: conflict.battleDice.${side} is "${bd[side]}", which is not a colour the market rolls (${[...colours].join(', ')}) - the whole point of the battle roll is that it is the market's own two colours subtracted the same way`);
    }
  }
  if (bd.yours === bd.theirs) {
    errors.push('rules: conflict.battleDice rolls the same colour on both sides - blue is what you want and red is what stands in your way, and a fight where both are the same is a fight nobody can read across a table');
  }
}

// The market, and the ruler that has to be able to read every roll it can make.
//
// A price is Demand - Supply + Volatility + Modifier, all addition, read on a
// seven-cell strip printed on the market board. Every part of that sentence is a
// number somebody can change, and three of the ways of changing it produce a
// board that is quietly broken rather than loudly wrong: a ruler with a hole in
// it (a roll nobody can read), a die face nothing on a strip accounts for, and a
// model that neither adds a number nor points at something that does. None of
// the three shows up in a diff. All three show up here.
//
// What is NOT checked any more, because it no longer exists: the memory strip's
// range, a model's bar walking off it, and the tally length. Nothing on any board
// remembers anything, so there is no strip to walk off.
{
  const pricing = datasets.pricing;
  const market = datasets.rules?.market;
  if (!pricing) errors.push('pricing: no pricing.json - nothing says how a price is arrived at');
  else {
    const models = pricing.models ?? [];
    const bins = pricing.ruler?.bins ?? [];
    const dice = pricing.dice?.sets ?? [];
    const dieById = new Map(dice.map((d) => [d.id, d]));

    /* Every commodity is one of the four kinds of good. The manifest reference
       check catches a model that does not exist; this catches the one that was
       never named, and the model nothing is. */
    for (const c of commodities) {
      if (!c.pricing) errors.push(`commodities: "${c.id}" has no pricing model - every commodity is one of ${models.map((m) => m.id).join('/')}`);
    }
    for (const m of models) {
      if (!commodities.some((c) => c.pricing === m.id)) {
        warnings.push(`pricing: nothing prices by "${m.id}" - a kind of good nothing is is a rule nobody will ever read`);
      }
    }

    /* A strip that reads a die has to account for every face of it, once each.
       A face nobody claimed is a roll with no ruling, and the two strips that
       read a die are checked the same way because they are the same mistake. */
    const coverFaces = (label, dieId, steps) => {
      const die = dieById.get(dieId);
      if (!die) { errors.push(`pricing: ${label} reads the "${dieId}" die, which is not one of the dice`); return; }
      const seen = new Map();
      for (const step of steps ?? []) for (const f of step.faces ?? []) {
        if (seen.has(f)) errors.push(`pricing: the ${die.colour} die's ${f} is claimed twice on the ${label} strip`);
        else seen.set(f, true);
      }
      for (let f = 1; f <= die.faces; f++) {
        if (!seen.has(f)) errors.push(`pricing: nothing on the ${label} strip covers a ${die.colour} ${f}`);
      }
    };
    coverFaces('volatility', pricing.volatility?.die, pricing.volatility?.steps);
    coverFaces('spoil', pricing.spoil?.die, pricing.spoil?.steps);

    /* The volatility strip ADDS. A step that multiplies is the old rule left
       lying in the new file, and it would be read straight past. */
    for (const st of pricing.volatility?.steps ?? []) {
      if (typeof st.add !== 'number') errors.push(`pricing: volatility step "${st.id}" has no add - the green die adds now, it does not multiply`);
      if (st.multiply !== undefined) errors.push(`pricing: volatility step "${st.id}" still carries a multiply - nothing in the round multiplies any more`);
    }

    /* What the dice and the modifiers can actually produce, and whether the
       ruler can read all of it. The reach is derived rather than read off
       pricing.ruler.reach - that field is a restatement of the DICE half, and it
       is checked against the derivation rather than trusted, exactly as a player
       board track's `covers` is. */
    const demand = dieById.get('demand');
    const supply = dieById.get('supply');
    const adds = (pricing.volatility?.steps ?? []).map((st) => st.add ?? 0);
    const modifier = pricing.modifier ?? {};
    if (demand && supply && adds.length) {
      const swing = [demand.range[0] - supply.range[1], demand.range[1] - supply.range[0]];
      const stated = pricing.ruler?.reach?.swing;
      if (stated && (stated[0] !== swing[0] || stated[1] !== swing[1])) {
        errors.push(`pricing: ruler.reach.swing says ${JSON.stringify(stated)}, and ${demand.count} ${demand.colour} against ${supply.count} ${supply.colour} reaches ${JSON.stringify(swing)}`);
      }
      const lo = swing[0] + Math.min(...adds) + (modifier.from ?? 0);
      const hi = swing[1] + Math.max(...adds) + (modifier.to ?? 0);

      /* No hole and no overlap, cell by cell, across everything reachable. */
      const sorted = [...bins].sort((a, b) => a.from - b.from);
      for (let i = 1; i < sorted.length; i++) {
        if (sorted[i].from !== sorted[i - 1].to + 1) {
          errors.push(`pricing: the swing ruler ${sorted[i].from > sorted[i - 1].to + 1 ? 'has a hole' : 'overlaps'} between "${sorted[i - 1].id}" and "${sorted[i].id}" - ${sorted[i - 1].to} then ${sorted[i].from}`);
        }
      }
      if (sorted.length) {
        if (sorted[0].from > lo) errors.push(`pricing: a net of ${lo} is reachable and the swing ruler starts at ${sorted[0].from}`);
        if (sorted[sorted.length - 1].to < hi) errors.push(`pricing: a net of ${hi} is reachable and the swing ruler stops at ${sorted[sorted.length - 1].to}`);
      }

      /* A cell that moves a price further than the printed row of prices is long
         is a cell nobody can obey - the clamp would swallow it whole, every time. */
      const rungs = (market?.priceBands?.length ?? 1) - 1;
      for (const bin of bins) {
        if (Math.abs(bin.move) > rungs) {
          errors.push(`pricing: the "${bin.id}" cell moves ${bin.move} bands and the row of prices is ${rungs} steps long`);
        }
      }
    }

    /* WHAT A MODEL IS, now that none of them remembers anything: a mark, and
       exactly one answer to `what do you add to the swing`. A model that gives
       both a flat number and a path is a model with two answers, and a model
       that gives neither is a kind of good the round cannot resolve. */
    const resolves = (path) => {
      if (typeof path !== 'string') return false;
      let node = datasets;
      for (const part of path.split('.')) {
        if (node == null || typeof node !== 'object') return false;
        node = node[part];
      }
      return node !== undefined;
    };
    for (const m of models) {
      if (!m.mark?.path) errors.push(`pricing: model "${m.id}" has no mark - every commodity token carries one in its corner and the market board prints all four`);
      const flat = typeof m.modifier === 'number';
      const points = m.reads !== null && m.reads !== undefined;
      if (flat === points) {
        errors.push(`pricing: model "${m.id}" ${flat ? 'both states a modifier and points at one' : 'neither states a modifier nor points at one'} - a kind of good adds a number to the swing, and it says where that number comes from exactly once`);
      }
      if (points && !resolves(m.reads)) {
        errors.push(`pricing: model "${m.id}" reads its modifier from "${m.reads}", which does not resolve`);
      }
      if (typeof m.spoils !== 'boolean') errors.push(`pricing: model "${m.id}" does not say whether it spoils - the end of every round asks that question of every stack on the table`);
      if (typeof m.tokensOnUse !== 'boolean') errors.push(`pricing: model "${m.id}" does not say whether burning it puts a token on a depletion grid`);
      if (m.memory !== undefined || m.tally !== undefined) {
        errors.push(`pricing: model "${m.id}" still carries a memory or a tally - nothing on any board remembers anything now`);
      }
    }
    {
      const seen = new Map();
      for (const m of models) {
        const id = m.mark?.id;
        if (!id) continue;
        if (seen.has(id)) errors.push(`pricing: "${m.id}" and "${seen.get(id)}" both draw the "${id}" mark - one kind of good, one symbol`);
        else seen.set(id, m.id);
      }
    }

    /* Exactly one model spoils and exactly one takes tokens. Two of either is
       two rules doing one job, and none is a die or a sheet nobody uses. */
    for (const [flag, what] of [['spoils', 'rolls the spoil die'], ['tokensOnUse', 'fills a depletion grid']]) {
      const n = models.filter((m) => m[flag]).length;
      if (n !== 1) errors.push(`pricing: ${n} models say they ${what} - exactly one should, or the ${flag === 'spoils' ? 'ochre die' : 'depletion sheet'} belongs to nobody or to everybody`);
    }

    /* The depletion ladder, which is the one thing in the game that only ever
       goes one way. Its top has to be reachable inside the modifier range the
       ruler was cut for, or the sheet prints a row nothing can ever read. */
    const dep = pricing.depletion ?? {};
    if (typeof dep.step !== 'number' || dep.step < 1) errors.push('pricing: depletion.step is what one row of the grid is worth and it has to be a whole number of bands');
    if (typeof dep.per !== 'number' || dep.per < 1) errors.push('pricing: depletion.per is how many cells a row holds and it has to be at least one');
    if (typeof dep.top !== 'number' || dep.top < 1) errors.push('pricing: depletion.top is the last row of the grid');
    if (dep.recycle !== false) errors.push('pricing: depletion.recycle is not false - a pip on that grid is out of the game, and it is the only permanent mark in this one');
    if (typeof dep.top === 'number' && typeof modifier.to === 'number' && dep.top > modifier.to) {
      errors.push(`pricing: a worked-out seam adds ${dep.top} and pricing.modifier stops at ${modifier.to} - the swing ruler was cut for a reach the grid can exceed`);
    }

    /* The sought good's memory is one round long and lives in a box on the
       ledger. It cannot ask for more than the ruler can produce. */
    const sought = pricing.sought ?? {};
    const moves = bins.map((b) => b.move);
    if (moves.length && (sought.from < Math.min(...moves) || sought.to > Math.max(...moves))) {
      errors.push(`pricing: sought runs ${sought.from}..${sought.to} and the ruler only ever produces ${Math.min(...moves)}..${Math.max(...moves)} - the move box could never hold the numbers it is asked for`);
    }

    /* The spoil strip has two columns because a commodity keeps well or it does
       not, and the threshold that sorts them has to sort something. */
    const spoil = pricing.spoil ?? {};
    if (typeof spoil.keepsThreshold !== 'number') {
      errors.push('pricing: spoil.keepsThreshold is missing - it is the whole of what perishRounds does now, and without it the strip has two identical columns');
    } else {
      const perishable = commodities.filter((c) => c.pricing === 'perish');
      for (const c of perishable) {
        if (typeof c.perishRounds !== 'number') {
          errors.push(`commodities: "${c.id}" is perishable and has no perishRounds - it is which column of the spoil strip the stack reads`);
        }
      }
      for (const c of commodities) {
        if (c.perishRounds !== undefined && c.pricing !== 'perish') {
          errors.push(`commodities: "${c.id}" has a perishRounds and is priced "${c.pricing}" - only a perishable rolls the spoil die, and a rot clock on anything else is a rule nobody applies`);
        }
      }
      if (perishable.length && !perishable.some((c) => c.perishRounds < spoil.keepsThreshold)) {
        warnings.push(`pricing: nothing perishes faster than spoil.keepsThreshold (${spoil.keepsThreshold}) - the right-hand column of the spoil strip is printed for nobody`);
      }
    }

    /* The rule of thumb, made checkable. Anything a deposit yields comes out of
       a hole that does not refill, and a hole that does not refill is the whole
       of the depletion model - so a deposit yield priced any other way is a seam
       the game will let you mine forever at a steady price. */
    const finite = new Set((datasets.deposits?.deposits ?? []).flatMap((d) => d.yields ?? []));
    const byId = new Map(commodities.map((c) => [c.id, c]));
    for (const id of finite) {
      const c = byId.get(id);
      if (c && c.pricing !== 'deplete') {
        warnings.push(`commodities: "${id}" is yielded by a deposit and prices by "${c.pricing}" - a finite source usually wants the depletion model`);
      }
    }

    /* The market board's own geometry, checked the way the player board's is and
       recomputed here in plain millimetres so the sheet and the sweep cannot
       agree by sharing a bug. What is checked has changed with what the sheet
       is: there are no strips to squeeze a ladder any more, so the questions are
       whether the head's three blocks add up to the paper, and whether a
       depletion grid's figure actually disappears under the piece that covers it. */
    const MB = datasets.components?.marketBoard;
    const flats = datasets.components?.tokens?.commodity?.acrossFlatsMm;
    const pip = datasets.components?.tokens?.pip?.diameterMm;
    if (MB && flats && pip) {
      const cols = Object.values(MB.head?.columns ?? {});
      const sum = cols.reduce((a, b) => a + b, 0);
      if (cols.length && Math.abs(sum - 1) > 0.001) {
        errors.push(`marketboard: the head's columns are fractions of the working width and they sum to ${sum.toFixed(3)} - at anything but 1 the roll either overruns the paper or leaves a gap nobody meant`);
      }
      const panels = (datasets.pricing?.models ?? []).length || 1;
      const panelW = (MB.sheet.widthMm - 2 * MB.marginMm - (panels - 1) * MB.gutterMm) / panels;
      if (panelW < MB.panels.markMm + 2 * MB.panels.padMm) {
        errors.push(`marketboard: ${panels} kinds of good leave ${panelW.toFixed(1)}mm a panel and the mark alone is ${MB.panels.markMm}mm - the sheet has run out of width`);
      }

      /* The depletion sheet: a covered cell has to be a cell whose number has
         actually gone, or `the lowest one you can still see` is a matter of
         opinion. This is a class of check nothing else in the build makes -
         everywhere else a piece stands BESIDE what it means, and here it stands
         ON it. */
      const D = MB.depletion ?? {};
      if (D.cell) {
        if (D.cell.digitMm > pip) {
          errors.push(`marketboard: a depletion cell prints its figure at ${D.cell.digitMm}mm and the pip that covers it is ${pip}mm across - the number would peep out from behind the piece that is supposed to have taken it`);
        }
        const dep = datasets.pricing?.depletion ?? {};
        const cell = pip + 2 * D.cell.clearanceMm;
        const seatW = flats * 2 / Math.sqrt(3) + 2 * D.grid.seatClearanceMm;
        const gridW = Math.max((dep.per ?? 1) * cell, seatW);
        const gridH = flats + 2 * D.grid.seatClearanceMm + D.grid.gapMm + ((dep.top ?? 0) + 1) * cell + D.grid.labelMm;
        const cw = D.sheet.widthMm - 2 * D.marginMm;
        const chH = D.sheet.heightMm - 2 * D.marginMm - D.headMm - D.footMm;
        const across = Math.floor((cw + D.gutterMm) / (gridW + D.gutterMm));
        const down = Math.floor((chH + D.gutterMm) / (gridH + D.gutterMm));
        const fits = Math.max(0, across) * Math.max(0, down);
        const finiteCount = commodities.filter((c) => c.pricing === 'deplete').length;
        if (fits < 1) errors.push(`marketboard: a depletion grid is ${gridW.toFixed(1)}x${gridH.toFixed(1)}mm and not one of them fits the sheet`);
        else if (fits < finiteCount) {
          warnings.push(`marketboard: ${fits} depletion grids fit a sheet and ${finiteCount} commodities are finite - the table needs a second sheet`);
        }
      }
    }

    /* The price ledger, recomputed the same way and for the same reason. Two of
       these bind, and the second is the one with teeth: a longer game means
       shorter rows means smaller figures, and below a floor the sheet stops
       being something anybody can colour in with a pencil. */
    const LG = datasets.components?.ledger;
    if (LG && flats) {
      const corners = flats * 2 / Math.sqrt(3);
      const contentW = LG.sheet.widthMm - 2 * LG.marginMm;
      const contentH = LG.sheet.heightMm - 2 * LG.marginMm;
      const usableW = contentW - LG.roundGutterMm;
      const colMin = corners + 2 * LG.column.padMm + LG.column.moveBoxMm + LG.column.gapMm;
      const cols = Math.floor(usableW / colMin);
      if (cols < 1) {
        errors.push(`ledger: a column needs ${colMin.toFixed(1)}mm and the sheet has ${usableW.toFixed(1)}mm - not one commodity fits`);
      } else {
        const colW = usableW / cols;
        const rounds = datasets.rules?.victory?.gameLengthRounds ?? 0;
        const rowH = (contentH - LG.head.heightMm - LG.foot.heightMm) / (rounds || 1);
        const h = rowH - 2 * LG.row.padMm;
        if (h < LG.digit.minHeightMm) {
          errors.push(`ledger: ${rounds} rounds is ${rounds} rows, which leaves a ${h.toFixed(2)}mm digit against a ${LG.digit.minHeightMm}mm floor - a longer game (rules.json victory.gameLengthRounds) wants a second sheet, not smaller figures`);
        }
        const t = LG.digit.thicknessPerHeight * h;
        const w = h / 2 + t / 2;
        const group = LG.digit.count * w + (LG.digit.count - 1) * LG.digit.digitGapPerHeight * h;
        const room = colW - 2 * LG.column.padMm - LG.column.moveBoxMm - LG.column.gapMm;
        if (group > room) {
          errors.push(`ledger: ${LG.digit.count} figures come to ${group.toFixed(1)}mm and a column leaves ${room.toFixed(1)}mm beside the move box`);
        }
        if (colW < corners) {
          errors.push(`ledger: a column is ${colW.toFixed(1)}mm and the token that heads it is ${corners.toFixed(1)}mm across the corners`);
        }
        if (cols < 6) warnings.push(`ledger: ${cols} columns fit the sheet and a town trades six - a table would be printing two sheets for one market`);
      }
    }
  }
}

// A building nobody can reach is a design bug worth hearing about.
const buildingUsed = new Set();
for (const r of recipes) {
  if (r.site?.building) buildingUsed.add(r.site.building);
  if (r.site?.orBuilding) buildingUsed.add(r.site.orBuilding);
}
for (const b of buildings) {
  const passive = ['housing', 'storage', 'military', 'infrastructure'].includes(b.category);
  if (!passive && !buildingUsed.has(b.id) && (b.workerSlots ?? 0) > 0) {
    warnings.push(`buildings: "${b.id}" has worker slots but no recipe names it as a site`);
  }
}

// The Commonplace Book (P-41). A lesson is attached to exactly one thing (the
// references.checks lines resolve which), is written three ways, has a source
// for its Go deeper, says honestly whether it tells a legend, and ties itself
// to curriculum outcomes only in a framework's own code shape. Whether a code
// is REAL is checked against the framework's published list when it is written
// and again by any learning record that receives it; here we refuse a typo.
const lessonData = datasets.lessons;
if (lessonData) {
  const AT_KINDS = ['building', 'event', 'tool', 'commodity', 'recipe', 'monster', 'chapter'];
  const shapes = new Map((lessonData.frameworks ?? []).map((f) => [f.id, new RegExp(f.codeFormat)]));
  for (const l of lessonData.lessons ?? []) {
    const where = `lessons: "${l.id}"`;
    const at = Object.keys(l.at ?? {});
    if (at.length !== 1) errors.push(`${where} must be attached to exactly one thing (at: one of ${AT_KINDS.join(', ')}), has ${at.length}`);
    for (const k of at) if (!AT_KINDS.includes(k)) errors.push(`${where}: at.${k} is not a kind a lesson can attach to`);
    for (const f of ['see', 'term', 'deeper', 'source', 'credit']) {
      if (!String(l[f] ?? '').trim()) errors.push(`${where} has no ${f}`);
    }
    if (typeof l.legend !== 'boolean') errors.push(`${where}: legend must be true or false`);
    if (l.legend && !String(l.legendNote ?? '').trim()) errors.push(`${where} tells a legend and has no legendNote saying which part`);
    if (!l.legend && l.legendNote) errors.push(`${where} has a legendNote but legend is false`);
    const seen = new Set();
    for (const o of l.outcomes ?? []) {
      const shape = shapes.get(o.framework);
      if (shape && !shape.test(o.code ?? '')) errors.push(`${where}: "${o.code}" is not a ${o.framework} code`);
      const key = `${o.framework}:${o.code}`;
      if (seen.has(key)) errors.push(`${where} lists ${key} twice`);
      seen.add(key);
    }
  }
}

// Diplomacy (P-65, proposed: Expansion I, Embassies). Three stances on one
// ladder, neutral the absence of a chit, and a Parley that is two dice against
// two plus additions read off the table. Each rule is stated twice - prose for
// the book, numbers for docs/js/diplomacy.js - so the Parley job's own words
// must carry the same numbers the data does, or one was changed and not the other.
const dip = datasets.diplomacy;
if (dip) {
  const where = 'diplomacy';
  const ids = (dip.stances ?? []).map((s) => s.id);
  const ladder = dip.ladder ?? [];
  if (ladder.length !== ids.length || ids.some((id) => ladder.filter((l) => l === id).length !== 1)) {
    errors.push(`${where}: the ladder must hold every stance exactly once (stances ${ids.join(', ')}; ladder ${ladder.join(', ')})`);
  }
  for (const s of dip.stances ?? []) {
    if (!String(s.rule ?? '').trim()) errors.push(`${where}: stance "${s.id}" has no rule`);
    for (const k of ['trade', 'spread', 'toll', 'deals', 'seize']) if (!(k in (s.effects ?? {}))) errors.push(`${where}: stance "${s.id}" says nothing about ${k}`);
  }
  const start = (dip.stances ?? []).find((s) => s.id === dip.start);
  if (start && start.mark !== null) errors.push(`${where}: the starting stance "${start.id}" must be the absence of a chit (mark null) - a table starts with nothing between the towns`);
  const marks = (dip.stances ?? []).map((s) => s.mark).filter(Boolean).sort();
  const faces = [...(dip.chit?.faces ?? [])].sort();
  if (marks.join() !== faces.join()) errors.push(`${where}: the chit's faces (${faces.join(', ')}) must be exactly the stances' marks (${marks.join(', ')})`);
  const p = dip.parley ?? {};
  if (!(p.margin > 0) || !(p.blue > 0) || p.blue !== p.red) errors.push(`${where}: a Parley is as many blue dice as red, and a margin above nothing`);
  const recipe = datasets.recipes?.recipes?.find((r) => r.id === p.recipe);
  const said = String(recipe?.effect ?? '');
  const sign = (n) => (n > 0 ? `+${n}` : `-${Math.abs(n)}`);
  if (recipe && !said.includes(`by ${p.margin} or more`)) errors.push(`${where}: the ${p.recipe} job's effect does not say "by ${p.margin} or more" - the margin moved in one place and not the other`);
  for (const a of p.additions ?? []) {
    if (!Number.isInteger(a.add) || a.add === 0) errors.push(`${where}: the addition "${a.id}" must add a whole number other than nothing`);
    if (!String(a.reads ?? '').trim()) errors.push(`${where}: the addition "${a.id}" does not say what on the table it is read from`);
    if (recipe && !said.includes(sign(a.add))) errors.push(`${where}: the ${p.recipe} job's effect never says ${sign(a.add)} (the "${a.id}" addition)`);
    if (a.per && !said.includes(`${a.per} coin`)) errors.push(`${where}: the ${p.recipe} job's effect does not say "${a.per} coin" for "${a.id}"`);
    if (a.max && !said.includes(`at most ${sign(a.max)}`)) errors.push(`${where}: the ${p.recipe} job's effect does not say "at most ${sign(a.max)}" for "${a.id}"`);
  }
  // Seizing a pack (P-65.2): a fixed count, never a share, and only from an enemy.
  const sz = dip.seizure;
  if (sz) {
    if (!(Number.isInteger(sz.units) && sz.units > 0)) errors.push(`${where}: seizure.units must be a whole number of units above nothing - nothing in this game halves`);
    if (!String(sz.rule ?? '').includes(`${sz.units} units`)) errors.push(`${where}: the seizure rule does not say "${sz.units} units" - the count moved in one place and not the other`);
    const may = (dip.stances ?? []).filter((s) => s.effects?.seize).map((s) => s.id);
    if (may.join() !== ladder[0]) errors.push(`${where}: only the coldest stance (${ladder[0]}) may seize; ${may.join(', ') || 'none'} does`);
  }
  // An expansion's things carry its tag, so the book files them in its annex.
  const tag = dip.expansion;
  const site = datasets.buildings?.buildings?.find((b) => b.id === p.building);
  if (site && site.expansion !== tag) errors.push(`${where}: the ${site.id} is part of the "${tag}" expansion and is not tagged with it`);
  if (recipe && recipe.expansion !== tag) errors.push(`${where}: the ${recipe.id} job is part of the "${tag}" expansion and is not tagged with it`);
  if (recipe && recipe.site?.building !== p.building) errors.push(`${where}: the ${recipe.id} job is not run at the ${p.building}`);
}
for (const x of datasets.expansions?.expansions ?? []) {
  if (x.rules && !datasets[x.rules]) errors.push(`expansions: "${x.id}" takes its rules from "${x.rules}", which is no dataset`);
}

// Foreign exchange (P-61, proposed). A rate is a printed row stepped like a
// price, so the row must climb, hold par at its start, and leave room for the
// ruler's biggest move either way. Every pull is read off something already on
// the table and adds a whole number: its bins must cover every count with no
// hole and add nothing at the tray's starting stack. The debasement strip is
// read like a depletion grid, so it may only fall. A currency area is regions
// on its period's own board, and no region pays in two coins in one period.
const fx = datasets.currencies;
if (fx) {
  const where = 'currencies';
  const row = fx.rate?.row ?? [];
  for (let i = 1; i < row.length; i++) if (!(row[i] > row[i - 1])) errors.push(`${where}: rate.row must climb, and ${row[i - 1]} is followed by ${row[i]}`);
  if (row[fx.rate?.start] !== fx.rate?.par) errors.push(`${where}: rate.row[${fx.rate?.start}] is ${row[fx.rate?.start]}, not par (${fx.rate?.par})`);
  const maxMove = Math.max(...(datasets.pricing?.ruler?.bins ?? []).map((b) => Math.abs(b.move)));
  if (fx.rate?.start < maxMove || row.length - 1 - fx.rate?.start < maxMove) {
    errors.push(`${where}: rate.row leaves less than the ruler's biggest move (${maxMove}) either side of its start`);
  }
  if (fx.rate?.par !== fx.lot) errors.push(`${where}: par (${fx.rate?.par}) must equal the lot (${fx.lot}), so one silver is one coin at par`);
  if (!(fx.changer?.spread >= 1) || fx.changer.spread >= row[0]) errors.push(`${where}: changer.spread must be at least 1 and less than the lowest rate`);
  const strip = fx.debasement?.strip ?? [];
  if (strip[0] !== 0) errors.push(`${where}: debasement.strip must start at 0, so an untouched coin adds nothing`);
  for (let i = 1; i < strip.length; i++) if (strip[i] > strip[i - 1]) errors.push(`${where}: debasement.strip may only fall, and ${strip[i - 1]} is followed by ${strip[i]}`);
  const READS = ['tray', 'debasement', 'debt', 'unrest'];
  for (const pull of fx.pulls ?? []) {
    const w = `${where}: pull "${pull.id}"`;
    if (!READS.includes(pull.reads)) errors.push(`${w} reads "${pull.reads}", which is not on the table (${READS.join(', ')})`);
    if (!String(pull.on ?? '').trim() || !String(pull.line ?? '').trim()) errors.push(`${w} must say what it is read off (on) and why (line)`);
    if (pull.reads === 'debasement') {
      if (pull.bins) errors.push(`${w} is read off the strip and must not also carry bins`);
      continue;
    }
    const bins = pull.bins ?? [];
    if (!bins.length) { errors.push(`${w} has no bins`); continue; }
    if (bins[0].from !== 0) errors.push(`${w}: bins must start at a count of 0`);
    for (let i = 0; i < bins.length; i++) {
      const b = bins[i];
      if (!Number.isInteger(b.add)) errors.push(`${w}: a bin must add a whole number`);
      if (b.to < b.from) errors.push(`${w}: bin ${b.from}-${b.to} runs backwards`);
      if (i && b.from !== bins[i - 1].to + 1) errors.push(`${w}: a hole or an overlap between ${bins[i - 1].to} and ${b.from}`);
    }
    if (pull.reads === 'tray') {
      const start = fx.tray?.startLots;
      const at = bins.find((b) => b.from <= start && start <= b.to);
      if (!at || at.add !== 0) errors.push(`${w}: a tray at its starting ${start} lots must add 0`);
    }
  }
  const eras = new Map((fx.eras ?? []).map((e) => [e.id, e]));
  const boardRegions = new Map();
  for (const e of eras.values()) {
    try {
      const m = JSON.parse(readFileSync(join(DATA, manifest.maps?.dir ?? 'maps', `${e.board}.json`), 'utf8'));
      boardRegions.set(e.id, new Set((m.regions ?? []).map((r) => r.id)));
    } catch { errors.push(`${where}: era "${e.id}" is on board "${e.board}", which is not in data/maps/`); }
  }
  const paidIn = new Map();
  const claim = (era, region, who) => {
    const regions = boardRegions.get(era);
    if (regions && !regions.has(region)) errors.push(`${where}: ${who} names region "${region}", which is not on ${eras.get(era)?.board}`);
    const key = `${era}:${region}`;
    if (paidIn.has(key)) errors.push(`${where}: region "${region}" pays in both ${paidIn.get(key)} and ${who} in ${era}`);
    paidIn.set(key, who);
  };
  for (const c of fx.currencies ?? []) {
    for (const f of ['name', 'metal', 'note', 'source']) if (!String(c[f] ?? '').trim()) errors.push(`${where}: "${c.id}" has no ${f}`);
    if (!(c.regions ?? []).length) errors.push(`${where}: "${c.id}" is paid in no region`);
    for (const r of c.regions ?? []) claim(c.era, r, `"${c.id}"`);
  }
  for (const n of fx.noCoin ?? []) {
    if (n.uses && (fx.currencies ?? []).find((c) => c.id === n.uses)?.era !== n.era) errors.push(`${where}: a noCoin entry in ${n.era} uses "${n.uses}", which is not a coin of that period`);
    if (!String(n.note ?? '').trim()) errors.push(`${where}: every noCoin entry needs a note`);
    for (const r of n.regions ?? []) claim(n.era, r, `noCoin (${n.uses ?? 'barter'})`);
  }
}

/* --- 4. the building tiles ------------------------------------------------- */

/**
 * The tile system, checked the way the price system is: the ladder may not have a
 * hole in it, a shape may not fall into two pieces, and no tile may be asked to
 * print something it has no room for.
 *
 * None of this is about any one building. How big a building's tile is is worked
 * out from its own numbers, so every failure here is a failure of the MODEL -
 * which is exactly the kind that goes unnoticed until fifty-four pieces are at
 * the printer.
 */
{
  const tiles = readTiles(ROOT);
  const components = datasets.components;
  const terrainIds = new Set((datasets.terrain?.terrains ?? []).map((t) => t.id));

  /* The ladder: contiguous, exclusive-top, and open at the end. The same shape
     the market's swing ruler has, and the same check - a hole in it is a ground
     demand that no rung answers. */
  let floor = 0;
  tiles.ladder.bands.forEach((band, i) => {
    const last = i === tiles.ladder.bands.length - 1;
    if (band.under != null && band.under <= floor) {
      errors.push(`buildingtiles: ladder rung ${band.cells} tops out at ${band.under}, at or below the ${floor} the rung under it reached - the ladder overlaps`);
    }
    if (last && band.under != null) {
      errors.push('buildingtiles: the top rung of the ladder has a ceiling, so a big enough building falls off it - the last rung takes `under: null`');
    }
    if (!last && band.under == null) {
      errors.push(`buildingtiles: ladder rung ${band.cells} has no ceiling but is not the last rung - everything above it is unreachable`);
    }
    if (!tiles.shapes[band.shape]) {
      errors.push(`buildingtiles: ladder rung ${band.cells} asks for shape "${band.shape}", which data/buildingtiles.json does not declare`);
    } else if (tiles.shapes[band.shape].cells.length !== band.cells) {
      errors.push(`buildingtiles: ladder rung ${band.cells} asks for "${band.shape}", which is ${tiles.shapes[band.shape].cells.length} cells`);
    }
    floor = band.under ?? floor;
  });

  /* A shape is one piece, or it is two tiles. */
  for (const id of Object.keys(tiles.shapes).filter((k) => !k.startsWith('$'))) {
    const cells = cellsOf(id, tiles);
    const seen = new Set(cells.map((c) => `${c.q},${c.r}`));
    if (seen.size !== cells.length) errors.push(`buildingtiles: shape "${id}" names the same cell twice`);
    if (!connected(cells)) errors.push(`buildingtiles: shape "${id}" is not edge-connected - a tile that falls into two pieces is two tiles`);
    if (!cells.some((c) => c.q === 0 && c.r === 0)) {
      errors.push(`buildingtiles: shape "${id}" has no [0, 0] cell - the anchor is the cell a player is told to place, and every shape has one`);
    }
  }

  /* Every term of the ground model has to be a field some building actually
     carries, or it is a weight on nothing. */
  for (const term of tiles.ground.terms) {
    if (!buildings.some((b) => typeof b[term.field] === 'number')) {
      errors.push(`buildingtiles: the ground model weights \`${term.field}\`, which no building in data/buildings.json carries`);
    }
  }
  for (const term of tiles.ground.excluded) {
    if (tiles.ground.terms.some((t) => t.field === term.field)) {
      errors.push(`buildingtiles: \`${term.field}\` is both weighted and excluded by the ground model`);
    }
  }

  /* The yard is the one part of the ground model a building NAMES rather than
     counts, so it is checked the way a commodity's pricing model is: the
     vocabulary is closed, it is ordered, and nothing may stand outside it.
     A building with no yard would quietly be charged for none, which is a
     footprint arrived at by omission - the exact failure this whole file is
     here to catch. */
  const yards = tiles.ground.yards.models;
  const yardIds = new Set(yards.map((m) => m.id));
  yards.reduce((below, model) => {
    if (model.weight < below) {
      errors.push(`buildingtiles: yard "${model.id}" costs ${model.weight} cells, less than the yard declared before it - the vocabulary runs from least open ground to most`);
    }
    return model.weight;
  }, -Infinity);
  if (yards[0]?.weight !== 0) {
    errors.push('buildingtiles: the first yard model has to cost nothing - a building whose walls are the whole of it is the floor the other two are measured from');
  }
  for (const b of buildings) {
    if (b.perTile) continue;            // laid along a route, never cut as a hex
    if (b.yard == null) {
      errors.push(`buildings: "${b.id}" names no \`yard\`, so the ground model cannot say what its trade needs in the open - pick one of ${[...yardIds].join(', ')}`);
    } else if (!yardIds.has(b.yard)) {
      errors.push(`buildings: "${b.id}" names the yard "${b.yard}", which data/buildingtiles.json does not declare`);
    }
  }

  /* The inside of a building is furnished from what it HOLDS - the same holdings
     the ground model counts - so a holding the ground model weighs and no piece of
     furniture stands for is a room that silently forgets something (components.json
     buildingModel.interior). Every furnished field is a real holding, every piece
     it names is drawn, and the yards that let a bench stand in the open are real. */
  const inner = components.buildingModel?.interior;
  if (inner) {
    const furnished = new Set(inner.furnish.map((f) => f.field));
    for (const term of tiles.ground.terms) {
      if (!furnished.has(term.field) && !(inner.notFurnished || {})[term.field]) {
        errors.push(`components: buildingModel.interior furnishes nothing for \`${term.field}\`, which the ground model counts as something a building holds - add a piece to interior.furnish, or say why not in interior.notFurnished`);
      }
    }
    for (const f of inner.furnish) {
      if (!tiles.ground.terms.some((t) => t.field === f.field)) errors.push(`components: buildingModel.interior furnishes \`${f.field}\`, which the ground model does not count as a holding`);
      if (!inner.pieces[f.piece]) errors.push(`components: buildingModel.interior furnishes \`${f.field}\` with "${f.piece}", which interior.pieces does not draw`);
      else if (!components.buildingModel.materials[inner.pieces[f.piece].mat]) errors.push(`components: interior piece "${f.piece}" is made of "${inner.pieces[f.piece].mat}", which buildingModel.materials has no wash for`);
      if (!(f.per > 0)) errors.push(`components: buildingModel.interior furnishes \`${f.field}\` with no \`per\``);
    }
    for (const y of inner.inTheOpen?.yards ?? []) if (!yardIds.has(y)) errors.push(`components: buildingModel.interior.inTheOpen names the yard "${y}", which data/buildingtiles.json does not declare`);
    for (const f of inner.inTheOpen?.fields ?? []) if (!furnished.has(f)) errors.push(`components: buildingModel.interior.inTheOpen lets \`${f}\` stand outside, and nothing furnishes it inside`);
  }

  /* The pieces themselves: they have to fit a mini-map, they have to be able to
     say what ground they stand on, and a name has to set above the press floor. */
  const rows = tileSubjects(ROOT);
  const T = components.buildingTile;
  const commodityNames = new Set(
    (datasets.commodities?.commodities ?? []).flatMap((c) => [c.name, c.shortName]).filter(Boolean).map((n) => n.toLowerCase())
  );
  const across = 2 * components.minimap.cellsPerSide - 1;

  /* The population tracks count mouths as digits, and how many tracks there are it
     has is a claim about how big a town can get. The biggest town a sheet can
     hold is every cell under the housing that lodges the most per cell, plus
     every cell under barracks for the soldiers, who eat without a bed. If that
     could pass what the digits read, the sheet is a track short. */
  {
    const nSide = components.minimap.cellsPerSide;
    const fieldCells = 3 * nSide * (nSide - 1) + 1;
    const cellsOf = new Map(rows.map((r) => [r.id, r.cells.length]));
    const perCell = (datasets.buildings?.buildings ?? [])
      .filter((b) => cellsOf.has(b.id) && (b.housing || b.specialistHousing || b.garrison))
      .map((b) => ((b.housing || 0) + (b.specialistHousing || 0) + (b.garrison || 0)) / cellsOf.get(b.id));
    const densest = Math.max(0, ...perCell);
    const biggest = Math.floor(densest * fieldCells);
    const digitTracks = (datasets.minimap?.tracks ?? []).filter((t) => t.group === 'population');
    if (digitTracks.some((t) => t.from !== 0 || t.to !== 9)) {
      errors.push('minimap: every population track is a digit, 0 to 9 - a track that is not one cannot be read as a place in a number');
    }
    const digits = digitTracks.length;
    if (biggest > 10 ** digits - 1) {
      errors.push(`minimap: a ${fieldCells}-cell sheet could lodge ${biggest} mouths and ${digits} population tracks read only to ${10 ** digits - 1} - add a track in front`);
    }
    if (digits > 1 && biggest < 10 ** (digits - 1)) {
      errors.push(`minimap: a ${fieldCells}-cell sheet lodges ${biggest} mouths at most, so the first of its ${digits} population tracks could never move - take it off`);
    }
  }

  for (const row of rows) {
    /* Where a building may stand is no longer printed on the piece - the back is
       a drawn plate now - but it is still what the brief is written from, so a
       terrain nothing declares is still a broken commission. */
    for (const id of row.terrain) {
      if (!terrainIds.has(id)) errors.push(`buildingtiles: tile "${row.id}" may stand on "${id}", which terrain.json does not declare`);
    }
    if (row.cells.length > across) {
      errors.push(`buildingtiles: tile "${row.id}" is ${row.cells.length} cells and a mini-map field is only ${across} across`);
    }

    /* A label solved to fit is fine; a label that cannot be solved is a name too
       long for the piece it is printed on, and the answer is a `shortName` on the
       building. Worked out here as well as in tools/build-tiles.mjs so it fails
       at the data rather than at the draw - and measured against the BAND, which
       since it moved to hug one edge is about 73% of what it was. Once, not
       twice: both sides carry the same name now. */
    const band = bandOf(row.cells, worldHexMm(ROOT).mm, T.nameBand.heightPerCell);
    const perLetter = 0.7 + T.nameBand.trackingPerCell / T.nameBand.fontPerCell;
    const room = band.midline.length - 2 * T.nameBand.insetPerCell * worldHexMm(ROOT).mm;
    const fitted = Math.min(T.nameBand.fontPerCell * worldHexMm(ROOT).mm, room / (row.label.length * perLetter));
    if (fitted < T.nameBand.minFontMm) {
      errors.push(
        `buildingtiles: "${row.label}" sets at ${fitted.toFixed(2)} mm on tile "${row.id}" (${row.shape}), ` +
        `under the ${T.nameBand.minFontMm} mm floor on a ${band.midline.length.toFixed(2)} mm band - ` +
        `give that building a \`shortName\` in data/buildings.json`
      );
    }

    /* A tile's name has to name the THING, and a bare commodity noun does not.
       `shortName` exists so a long name fits a 17 mm band, not so it becomes a
       different word: LUMBER on a two-hex piece was read as a lumber token, and
       fairly - every commodity token in the box is a hexagon with a commodity's
       name behind it. Commodity tokens are all one hex and all the same hex
       (components.json tokens.commodity); a tile is one to four and never one of
       them, so no tile may borrow their vocabulary. */
    if (row.kind === 'building' && commodityNames.has(row.label.toLowerCase())) {
      errors.push(
        `buildingtiles: tile "${row.id}" is printed "${row.label}", which is the name of a commodity - ` +
        `a multi-hex piece labelled like a one-hex commodity token reads as one. Give that building a ` +
        `\`shortName\` in data/buildings.json that still names a building`
      );
    }

    /* And the ground demand a tile was cut from has to be the one its numbers
       still ask for, which is the whole point of never writing it down. */
    if (row.kind === 'building') {
      const want = bandFor(groundOf(row.subject, tiles), tiles);
      if (want.cells !== row.cells.length) {
        errors.push(`buildingtiles: tile "${row.id}" is cut at ${row.cells.length} cells but its numbers ask for ${want.cells}`);
      }
    }
  }

  /* Two tiles printing the same word is two pieces a player cannot tell apart,
     and it is what a `shortName` chosen in isolation does: a charcoal kiln and a
     brickworks are both, shortened by the obvious route, a KILN. */
  const labels = new Map();
  for (const row of rows) {
    const key = row.label.toLowerCase();
    if (labels.has(key)) {
      errors.push(`buildingtiles: tiles "${labels.get(key)}" and "${row.id}" are both printed "${row.label}" - one of them needs a different \`shortName\``);
    } else labels.set(key, row.id);
  }

  /* One plate per tile now - the back is the face printed short - and no two the
     same. Swept through platesOf rather than a literal list of sides, so this
     check cannot disagree with the mint queue about how many plates exist. */
  const plates = rows.flatMap((r) => platesOf(r));
  for (const [id, n] of plates.reduce((m, id) => m.set(id, (m.get(id) ?? 0) + 1), new Map())) {
    if (n > 1) errors.push(`buildingtiles: ${n} tiles want the plate id "${id}"`);
  }

  /* Fields are laid beside a farm, so there had better be one, and it had better
     say how many. */
  const host = buildings.find((b) => b.id === tiles.fields.placedBeside);
  if (!host) {
    errors.push(`buildingtiles: field tiles are laid beside "${tiles.fields.placedBeside}", which is not a building`);
  } else if (!(host.fieldSlots > 0)) {
    errors.push(`buildingtiles: field tiles are capped by ${host.id}.fieldSlots, which is not set - every farm could then hold none`);
  }

  if (!rows.some((r) => r.kind === 'field')) {
    warnings.push('buildingtiles: no recipe carries a `cropStage`, so there are no field tiles at all');
  }
}

/* --- a card that is dealt must say what it does ----------------------------- */
/* Every event effect carries `text`, and it is the RULES LINE - the sentence
   printed on the card and shown in the explorer, not a comment. It has always
   been the designated slot: docs/js/views.js describeEffect returns fx.text when
   there is one and falls back to dumping the fields when there is not, which is
   how `effort · flat · -1 · → workers-on-terrain` came to be shown to a reader as
   though it were a rule. Two thirds of the deck was in that state.

   The pricing models already say a rule twice on purpose - prose for the people,
   structured fields for the tools - so that neither can be changed and the other
   left saying the old thing. This is the same bargain one storey down, and this
   is the check that keeps it: an effect with no text is a card that cannot be
   printed, so it fails the build rather than reaching a table half-written.

   A `choice` is the one exemption, and for the reason the rule exists: a choice
   node is structure, not content. What a player is actually choosing between is
   the branches, and each branch's own effects carry their own text. */
const sayEffect = (code, fx, path) => {
  if (fx.type !== 'choice' && !(typeof fx.text === 'string' && fx.text.trim())) {
    errors.push(`events: ${code} effect ${path} (${fx.type}${fx.op ? `/${fx.op}` : ''}) has no "text" - `
      + 'that is the line the card prints and the explorer shows, and without it both fall back to dumping the fields');
  }
  if (fx.type === 'choice' && !(fx.branches?.length || (typeof fx.text === 'string' && fx.text.trim()))) {
    errors.push(`events: ${code} effect ${path} is a choice with neither branches nor "text" - nothing to choose between`);
  }
  // P-26: a cargo effect says whether its value is a fraction or a number of tokens, and a
  // text that names a number of rounds says so in the data too, so no table has to guess.
  if (fx.type === 'cargo' && !['fraction', 'tokens'].includes(fx.unit)) {
    errors.push(`events: ${code} effect ${path} (cargo/${fx.op}) needs "unit": "fraction" or "tokens" - the size of a figure is not a unit`);
  }
  if (typeof fx.text === 'string' && /\bfor (two|three|four|five|\d+) rounds\b/i.test(fx.text) && !fx.rounds) {
    errors.push(`events: ${code} effect ${path} says "${fx.text.match(/for \w+ rounds/i)[0]}" in its text and carries no "rounds"`);
  }
  (fx.branches ?? []).forEach((b, i) => (b.effects ?? []).forEach((f, j) => sayEffect(code, f, `${path}.${i}.${j}`)));
};
for (const c of datasets.events?.cards ?? []) {
  if (!c.effects?.length) errors.push(`events: ${c.cardCode} has no effects - a card that is dealt has to do something`);
  (c.effects ?? []).forEach((fx, i) => sayEffect(c.cardCode, fx, String(i)));
  if (!c.text?.trim()) errors.push(`events: ${c.cardCode} has no "text" - that is the card's story, and it prints a blank panel without one`);
}

/* A card's `scene` is what the 3D world shows while it is in force; the scenes are
   drawn from components.json world.weather.scenes, and a card naming one that is
   not there would show nothing and say nothing. */
{
  const scenes = datasets.components?.world?.weather?.scenes ?? {};
  const named = new Set();
  for (const c of datasets.events?.cards ?? []) {
    if (c.scene === undefined) continue;
    named.add(c.scene);
    if (c.scene.startsWith('$') || !scenes[c.scene]) errors.push(`events: ${c.cardCode} names scene "${c.scene}", which components.json world.weather.scenes does not draw`);
  }
  for (const k of Object.keys(scenes)) if (!k.startsWith('$') && !named.has(k)) warnings.push(`components: world.weather.scenes.${k} is a scene no event card names`);
}

/* The same rule for the two decks that carry their own prose in their own
   fields, so a deck cannot be turned on for the mint and then print a card with
   a hole in it: a spell's rule is its `effect` and its flavour is its `story`, a
   quest's task is its `task` and its flavour is its `hook`. */
for (const s of datasets.arcana?.spells ?? []) {
  if (!s.effect?.trim()) errors.push(`arcana: ${s.cardCode} has no "effect" - the card would print no rule`);
  if (!s.story?.trim()) errors.push(`arcana: ${s.cardCode} has no "story" - the card would print a blank rail`);
}
for (const q of datasets.quests?.quests ?? []) {
  if (!q.hook?.trim()) errors.push(`quests: ${q.cardCode} has no "hook" - the card would print a blank panel`);
  const stages = q.stages ?? [];
  if (q.minLevel !== undefined && !(Number.isInteger(q.minLevel) && q.minLevel >= 0 && q.minLevel <= (datasets.rules?.level?.to ?? 20)))
    errors.push(`quests: ${q.cardCode} minLevel ${q.minLevel} is not a whole level from 0 to rules.level.to`);
  if (!q.task?.trim() && !stages.length) errors.push(`quests: ${q.cardCode} has neither a "task" nor "stages" - nothing to do`);
  stages.forEach((st, i) => {
    if (!st.name?.trim()) errors.push(`quests: ${q.cardCode} stage ${i + 1} has no name`);
    if (!st.task?.trim()) errors.push(`quests: ${q.cardCode} stage ${i + 1} has no task`);
  });
}


const counts = manifest.datasets
  .filter((d) => d.collection && datasets[d.key])
  .map((d) => `${(datasets[d.key][d.collection] || []).length} ${d.key}`)
  .join(', ');

console.log(`\n${counts}`);
/* --- campaigns ------------------------------------------------------------ */
// A campaign is a storyline read in order, and the order is the one thing only
// this file holds. So the chapters have to be a run - 1, 2, 3 - with no hole and
// no repeat, every card has to carry the story it teaches and the rule it plays,
// and every place a card points at has to be on the board the campaign names.
{
  const camps = datasets.campaigns?.campaigns ?? [];
  const cards = datasets.campaigns?.cards ?? [];
  const mapsDir = join(DATA, manifest.maps?.dir ?? 'maps');
  const mapOf = new Map();
  for (const camp of camps) {
    if (!camp.map) { errors.push(`campaigns: "${camp.id}" names no map - a campaign is played somewhere`); continue; }
    const file = join(mapsDir, `${camp.map}.json`);
    let map = null;
    try { map = JSON.parse(readFileSync(file, 'utf8')); } catch { errors.push(`campaigns: "${camp.id}" is played on map "${camp.map}", and there is no data/maps/${camp.map}.json`); }
    if (map) mapOf.set(camp.id, map);
    if (!camp.victory?.trim()) errors.push(`campaigns: "${camp.id}" has no victory - a campaign that cannot be won is a book`);
    if (!camp.summary?.trim()) errors.push(`campaigns: "${camp.id}" has no summary`);
    const ids = new Set(camps.map((c) => c.id));
    for (const act of camp.acts ?? []) {
      const [from, to] = act.chapters ?? [];
      if (!(from >= 1 && to >= from)) errors.push(`campaigns: "${camp.id}" act "${act.id}" has no chapter range`);
    }
    const chapters = cards.filter((c) => c.campaign === camp.id).map((c) => c.chapter).sort((a, b) => a - b);
    if (!chapters.length) errors.push(`campaigns: "${camp.id}" has no cards - nothing to read`);
    chapters.forEach((ch, i) => {
      if (ch !== i + 1) errors.push(`campaigns: "${camp.id}" chapters run ${chapters.join(', ')} - they have to be 1, 2, 3 with no hole and no repeat, because the deck is read in order`);
    });
    const actOf = new Map((camp.acts ?? []).map((a) => [a.id, a]));
    for (const c of cards.filter((x) => x.campaign === camp.id)) {
      const act = actOf.get(c.act);
      if (!act) errors.push(`campaigns: ${c.cardCode} is in act "${c.act}", which "${camp.id}" does not have`);
      else if (c.chapter < act.chapters[0] || c.chapter > act.chapters[1]) {
        errors.push(`campaigns: ${c.cardCode} is chapter ${c.chapter} but act "${act.id}" runs ${act.chapters[0]}-${act.chapters[1]}`);
      }
    }
    /* The cast is dealt from the character deck, and a character the campaign
       deals had better say it belongs to the campaign - that tag is what the
       explorer and the annex read to say where a card came from. */
    const tagged = new Set((datasets.characters?.characters ?? []).filter((x) => x.campaign === camp.id).map((x) => x.id));
    const cast = new Set([camp.cast?.odysseus, camp.cast?.hero, ...Object.values(camp.cast?.heroes ?? {}).flat(), ...(camp.cast?.hosts ?? []), ...(camp.cast?.adversaries ?? [])].filter(Boolean));
    for (const id of cast) if (!tagged.has(id)) errors.push(`campaigns: "${camp.id}" deals "${id}", who is not tagged campaign "${camp.id}" in characters.json`);
    for (const id of tagged) if (!cast.has(id)) warnings.push(`campaigns: "${id}" is tagged campaign "${camp.id}" but the campaign never deals them`);
    const mtagged = new Set((datasets.monsters?.monsters ?? []).filter((x) => x.campaign === camp.id).map((x) => x.id));
    for (const id of camp.monsters ?? []) if (!mtagged.has(id)) errors.push(`campaigns: "${camp.id}" lists monster "${id}", which is not tagged campaign "${camp.id}" in monsters.json`);
    for (const id of mtagged) if (!(camp.monsters ?? []).includes(id)) warnings.push(`campaigns: monster "${id}" is tagged campaign "${camp.id}" but the campaign never lists it`);
  }
  /* Every card a campaign brings is found by its mark, in the corner beside the
     code (components.json marks.campaign). No mark, no way to pull the cast out
     of the free-play decks; two campaigns on one mark, no way to tell whose. */
  const seenMarks = new Map();
  for (const camp of camps) {
    if (!camp.mark?.path) { errors.push(`campaigns: "${camp.id}" has no mark - components.json marks.campaign has nothing to print beside its cards' codes`); continue; }
    if (!camp.mark.id) errors.push(`campaigns: "${camp.id}" has a mark with no id`);
    else if (seenMarks.has(camp.mark.id)) errors.push(`campaigns: "${camp.id}" and "${seenMarks.get(camp.mark.id)}" both draw the "${camp.mark.id}" mark - one story, one symbol`);
    else seenMarks.set(camp.mark.id, camp.id);
  }
  const seenCodes = new Set();
  for (const c of cards) {
    if (!c.cardCode) { errors.push(`campaigns: card "${c.id}" has no cardCode`); continue; }
    if (seenCodes.has(c.cardCode)) errors.push(`campaigns: duplicate card code ${c.cardCode}`);
    seenCodes.add(c.cardCode);
    if (!c.told?.trim()) errors.push(`campaigns: ${c.cardCode} has no "told" - the story is the reason the card exists, and it prints a blank panel without one`);
    if (!c.play?.trim()) errors.push(`campaigns: ${c.cardCode} has no "play" - the card would print no rule`);
    if (!c.books) errors.push(`campaigns: ${c.cardCode} names no "books" - where in the source this chapter is`);
    if (!c.lesson?.trim()) warnings.push(`campaigns: ${c.cardCode} has no "lesson"`);
    const map = mapOf.get(c.campaign);
    if (!map) continue;
    if (!c.site?.region) { errors.push(`campaigns: ${c.cardCode} names no site.region - a chapter happens somewhere on ${map.id}`); continue; }
    const regions = new Set((map.regions ?? []).map((r) => r.id));
    const places = new Set((map.settlements ?? []).map((p) => p.id));
    if (regions.size && !regions.has(c.site.region)) errors.push(`campaigns: ${c.cardCode} is set in region "${c.site.region}", which is not on ${map.id}`);
    if (c.site.place && places.size && !places.has(c.site.place)) errors.push(`campaigns: ${c.cardCode} is set at "${c.site.place}", which is not a settlement on ${map.id}`);
    for (const id of c.meets?.characters ?? []) {
      const ch = (datasets.characters?.characters ?? []).find((x) => x.id === id);
      if (ch && ch.campaign !== c.campaign) warnings.push(`campaigns: ${c.cardCode} meets "${id}", who belongs to no campaign or another one`);
    }
  }
}


/* ---------------------------------------------------------------- the bank
   P-44. The ladder is the loan at ratePerRound a round, compounded and rounded
   to the coin, worked out once so the table never multiplies: recompute it and
   fail on a figure that has drifted. The bank stops lending in the round a path
   names (the late-game cards), so the longest a chit can climb is every Market
   phase of the game, and the ladder must have a figure for every step of it. */
{
  const B = datasets.rules.bank;
  if (B) {
    const want = B.ladder.map((_, n) => Math.round(B.loan * Math.pow(1 + B.ratePerRound, n)));
    B.ladder.forEach((f, n) => { if (f !== want[n]) errors.push(`rules.bank.ladder[${n}] is ${f}; ${B.loan} at ${B.ratePerRound * 100} in 100 a round for ${n} rounds is ${want[n]}`); });
    if (B.ladder[0] !== B.loan) errors.push(`rules.bank.ladder starts at ${B.ladder[0]}, and a loan is ${B.loan}`);
    const [file, ...path] = String(B.lendsBefore).split('.');
    const stop = path.reduce((o, k) => (o == null ? o : o[k]), datasets[file]);
    const rounds = datasets.rules.victory.gameLengthRounds;
    if (!Number.isInteger(stop)) errors.push(`rules.bank.lendsBefore "${B.lendsBefore}" names no round`);
    else if (stop < 2 || stop > rounds) errors.push(`rules.bank.lendsBefore is round ${stop}, outside a ${rounds}-round game`);
    /* A loan taken in round 1 steps in every Market phase, round 1 to the last. */
    if (B.ladder.length < rounds + 1) errors.push(`rules.bank.ladder has ${B.ladder.length} figures and a loan taken in round 1 climbs ${rounds} steps: a chit would step off the top`);
    if (!datasets.buildings.buildings.some((b) => b.id === 'bank')) errors.push('rules.bank is declared and there is no bank in buildings.json');
    if (!datasets.peoples.professions.some((p) => p.id === 'banker' && p.building === 'bank')) errors.push('rules.bank: no banker profession trained for the bank');
  }
}

/* ---------------------------------------------------------------- plant cards
   One card for every plant that grows in the world, in flora.json's own order,
   under its own name; three clues, a use and a story each. */
{
  const deck = datasets.plantcards, flora = datasets.flora;
  if (deck && flora) {
    const byId = new Map(deck.cards.map((c) => [c.id, c]));
    if (byId.size !== deck.cards.length) errors.push('plantcards: two cards for one plant');
    flora.species.forEach((s, i) => {
      const c = byId.get(s.id);
      if (!c) { errors.push(`plantcards: ${s.id} grows in the world and has no card`); return; }
      if (c.name !== s.name) errors.push(`plantcards.${s.id}: the card says "${c.name}" and flora.json says "${s.name}"`);
      const code = `PLT-${String(i + 1).padStart(2, '0')}`;
      if (c.cardCode !== code && c.cardCode !== `PLT-${String(i + 1).padStart(3, '0')}`) errors.push(`plantcards.${s.id}: ${c.cardCode} should be ${code}, its place in flora.json`);
      if (!Array.isArray(c.clues) || c.clues.length !== 3) errors.push(`plantcards.${s.id}: a card has three clues`);
      if (!c.effect || !c.use || !c.story) errors.push(`plantcards.${s.id}: a card needs an effect, its use in words and a story`);
      for (const cl of c.clues ?? []) if (cl.toLowerCase().includes(s.name.toLowerCase())) errors.push(`plantcards.${s.id}: a clue gives the name away`);
    });
  }
}

/* ---------------------------------------------------------------- ports
   A port card is a reference card for a real harbour, and every figure on it is
   a STEP along a row somebody else owns. So the checks are the ones that stop a
   card going stale or lying: the settlement must be on the board and a harbour,
   a step must be a place on the six-figure row, a cheap good must start low and
   a dear one high, and no good may be both. */
{
  const P = datasets.ports;
  if (P) {
    const top = datasets.rules.market.priceBands.length - 1;
    /* A card names its own map, or is on the deck's. */
    const mapCache = new Map();
    const mapOf = (id) => {
      if (!mapCache.has(id)) {
        let m = null;
        try { m = JSON.parse(readFileSync(join(DATA, 'maps', `${id}.json`), 'utf8')); } catch { errors.push(`ports: map "${id}" is not in data/maps/`); }
        mapCache.set(id, m);
      }
      return mapCache.get(id);
    };
    const traits = new Map(P.traits.map((t) => [t.id, t]));
    const codes = new Set();
    const ranksAt = new Set();
    for (const t of P.traits) if (!Number.isInteger(t.step) || t.step < 0 || t.step > top) errors.push(`ports: trait "${t.id}" starts on step ${t.step}, and a row has steps 0 to ${top}`);
    for (const rank of Object.keys(P.berth.baseByRank)) if (!(P.berth.baseByRank[rank] > 0)) errors.push(`ports: berth base for "${rank}" must be a positive number of coin`);
    /* What a settlement starts with has to stand on its own mini-map's tracks. */
    const unrestTop = datasets.rules?.population?.starvation?.unrestCeiling;
    const digitTracks = (datasets.minimap?.tracks ?? []).filter((t) => t.group === 'population').length;
    if (!(P.start?.unrest >= 0) || (unrestTop != null && P.start.unrest > unrestTop)) errors.push(`ports: start.unrest must be 0 to the unrest ceiling (${unrestTop})`);
    for (const [rank, n] of Object.entries(P.start?.populationByRank ?? {})) {
      if (!Number.isInteger(n) || n < 0 || n > 10 ** digitTracks - 1) errors.push(`ports: a ${rank} starts at ${n} mouths, and a mini-map's ${digitTracks} population tracks read 0 to ${10 ** digitTracks - 1}`);
    }
    /* The blank YOUR TOWN card: a player's own town starts at its people's
       startingWorkers, which two population tracks must be able to read. */
    if (!P.homeTown?.cardCode || !P.homeTown?.id || !P.homeTown?.name) errors.push('ports: homeTown (the blank YOUR TOWN card) needs an id, a cardCode and a name');
    else if (P.ports.some((q) => q.cardCode === P.homeTown.cardCode)) errors.push(`ports: ${P.homeTown.cardCode} is on two cards`);
    else codes.add(P.homeTown.cardCode);
    for (const pe of peoples) {
      const n = pe.startingWorkers;
      if (!Number.isInteger(n) || n < 0 || n > 10 ** digitTracks - 1) errors.push(`ports: ${pe.id} starts with ${n} workers, and a mini-map's ${digitTracks} population tracks read 0 to ${10 ** digitTracks - 1}`);
    }
    for (const p of P.ports) {
      if (codes.has(p.cardCode)) errors.push(`ports: ${p.cardCode} is on two cards`);
      codes.add(p.cardCode);
      const mapId = p.map ?? P.map;
      const map = mapOf(mapId);
      const place = map?.settlements?.find((x) => x.id === p.settlement);
      if (map && !place) errors.push(`ports: ${p.cardCode} names settlement "${p.settlement}", which is not on ${mapId}`);
      else if (place) {
        ranksAt.add(place.rank);
        if (!(place.rank in (P.start?.populationByRank ?? {}))) errors.push(`ports: ${p.cardCode} is a ${place.rank}, and start.populationByRank has no figure for that rank`);
        /* A berth is a harbour's: a harbour card must have a quay's character,
           and a town with no harbour must not pretend to one. */
        if (place.harbour && !p.trait) errors.push(`ports: ${p.cardCode} is "${p.settlement}", a harbour, and names no trait - its berth has nowhere to start`);
        if (!place.harbour && p.trait) errors.push(`ports: ${p.cardCode} is "${p.settlement}", which the board does not mark as a harbour, and names a berth trait`);
        if (p.trait && !(place.rank in P.berth.baseByRank)) errors.push(`ports: ${p.cardCode} is a ${place.rank}, and berth.baseByRank has no figure for that rank`);
        if (mapId !== P.map && map) {
          /* A board that has town cards has one for every printed settlement,
             because any of them may be opened onto a mini-map. */
          const missing = map.settlements.filter((x) => !P.ports.some((q) => (q.map ?? P.map) === mapId && q.settlement === x.id));
          if (missing.length && !mapCache.get(`${mapId}#warned`)) {
            errors.push(`ports: ${mapId} has town cards but none for ${missing.map((x) => x.id).join(', ')}`);
            mapCache.set(`${mapId}#warned`, true);
          }
        }
      }
      if (p.trait && !traits.has(p.trait)) errors.push(`ports: ${p.cardCode} has trait "${p.trait}", which is not in ports.traits`);
      const seen = new Set();
      for (const [kind, rule] of [['cheap', P.goodsRule.cheap], ['dear', P.goodsRule.dear]]) {
        if (!p[kind]?.length) errors.push(`ports: ${p.cardCode} lists no ${kind} goods`);
        for (const g of p[kind] ?? []) {
          if (seen.has(g.commodity)) errors.push(`ports: ${p.cardCode} lists ${g.commodity} twice - a good is cheap here or dear here, not both`);
          seen.add(g.commodity);
          if (!Number.isInteger(g.step) || g.step < 0 || g.step > top) errors.push(`ports: ${p.cardCode} ${g.commodity} is on step ${g.step}, and a row has steps 0 to ${top}`);
          if (rule.maxStep !== undefined && g.step > rule.maxStep) errors.push(`ports: ${p.cardCode} calls ${g.commodity} cheap but starts it on step ${g.step} (cheap is step ${rule.maxStep} or lower)`);
          if (rule.minStep !== undefined && g.step < rule.minStep) errors.push(`ports: ${p.cardCode} calls ${g.commodity} dear but starts it on step ${g.step} (dear is step ${rule.minStep} or higher)`);
        }
      }
    }
  }
}


/* ---- places: a route is ground a mode can cross, between two places that exist */
{
  const pl = readJson('places.json');
  const tv = readJson('travel.json');
  const ck = readJson('clock.json');
  if (pl && tv) {
    const ids = new Set(pl.places.map((p) => p.id));
    for (const r of pl.routes) {
      if (r.between.length !== 2 || !r.between.every((x) => ids.has(x))) errors.push(`places: route ${r.id} must join two places that exist`);
      for (const g of r.ground) if (!tv.terrainCodes.includes(g)) errors.push(`places: route ${r.id} has ground "${g}", which is not a terrain code in travel.json`);
      /* a water way beside the land way: a hex for each hex, waters only, between two places that both stand by water */
      if (r.water) {
        const wet = new Set((readJson('terrain.json')?.terrains ?? []).filter((x) => x.family === 'water').map((x) => x.code));
        if (r.ground.length && r.water.length !== r.ground.length) errors.push(`places: route ${r.id} is ${r.ground.length} hexes by land and ${r.water.length} by water; a way is one length`);
        for (const g of r.water) if (!wet.has(g)) errors.push(`places: route ${r.id} has water "${g}", which is not a water in terrain.json`);
        for (const x of r.between) { const g = pl.places.find((p) => p.id === x)?.ground; if (g && !(g.waters ?? []).length) errors.push(`places: route ${r.id} goes by water to ${x}, which stands beside none`); }
      }
      if (!r.ground.length && r.read && existsSync(join(ROOT, 'data/earth/roads', `${r.id}.samples.json`))) warnings.push(`places: road ${r.id} was read off the real ground and refused: a stretch of it is more than half water (data/ground.json roads.waterMax), so neither end is a start - it waits for the sea (P-63)`);
      else if (!r.ground.length && r.read) warnings.push(`places: road ${r.id} is read off the real ground and has not been read yet - python3 tools/earth/ground.py ${r.between.join(' ')}, then node tools/build-ground.mjs (P-51); neither end is offered as a start until it is`);
      else if (!r.ground.length) errors.push(`places: route ${r.id} has no ground to cross, so no journey would take any time`);
    }
    for (const p of pl.places) if (!pl.routes.some((r) => r.between.includes(p.id)) && pl.places.length > 1) errors.push(`places: ${p.id} is joined to nothing`);
    /* A place's ground is terrain.json's terrains and waters and deposits.json's deposits, by id. */
    const ter = readJson('terrain.json'), dep = readJson('deposits.json');
    const terIds = new Set((ter?.terrains ?? []).map((x) => x.id));
    const depIds = new Set((dep?.deposits ?? []).map((x) => x.id));
    for (const p of pl.places) {
      if (!p.ground) continue;
      for (const x of p.ground.terrain ?? []) if (!terIds.has(x)) errors.push(`places: ${p.id} stands on terrain "${x}", which terrain.json does not have`);
      for (const x of p.ground.waters ?? []) if (!terIds.has(x)) errors.push(`places: ${p.id} has water "${x}", which terrain.json does not have`);
      for (const x of p.ground.deposits ?? []) if (!depIds.has(x)) errors.push(`places: ${p.id} has deposit "${x}", which deposits.json does not have`);
      if (!(p.ground.terrain ?? []).length && p.read) warnings.push(`places: ${p.id}'s ground is read off the real ground and has not been read yet (P-51)`);
      else if (!(p.ground.terrain ?? []).length) errors.push(`places: ${p.id} gives a ground with no terrain, so its town could do nothing`);
    }
  }
  if (ck && !(Number.isFinite(ck.dayMinutes) && ck.dayMinutes > 0)) errors.push('clock: dayMinutes must be a positive number');
  if (ck && ck.safetyNet && !(Number.isInteger(ck.safetyNet.quietAfterDays) && ck.safetyNet.quietAfterDays >= 1)) errors.push('clock: safetyNet.quietAfterDays must be a whole number of days, at least 1');
}

/* ---- a dog of your own (P-124): every coat is a body there is, with its picture, and its bark is a voice */
{
  const pet = readJson('pet.json'), models = readJson('components.json')?.animalModel?.heroes?.models ?? {}, snd = readJson('sound.json');
  if (pet) {
    if (!pet.coats?.length) errors.push('pet: a dog needs a coat to choose');
    for (const c of pet.coats ?? []) {
      if (!models[c.hero]) errors.push(`pet: coat "${c.id}" wears "${c.hero}", which components.json animalModel.heroes.models does not have`);
      if (c.pic && !existsSync(join(ROOT, 'docs/world', c.pic))) errors.push(`pet: coat "${c.id}" shows docs/world/${c.pic}, which does not exist`);
    }
    if (!(pet.warns?.adds > 0) || !(pet.catch?.adds > 0)) errors.push('pet: warns.adds and catch.adds must be above nought');
    if (!snd?.voices?.some((v) => v.id === snd.pet?.voice)) errors.push(`pet: its bark is voice "${snd?.pet?.voice}", which sound.json does not have`);
  }
}

/* ---- sound: everything that can make a noise has decided which (data/sound.json), and every voice it names is one the page can make */
{
  const snd = readJson('sound.json');
  if (snd) {
    const voices = new Set(snd.voices.map((v) => v.id));
    /* the voices docs/js/worldsound.js makes, read off the file itself, so the data and the page cannot drift */
    const made = new Set();
    try {
      const sandbox = {};
      sandbox.globalThis = sandbox;
      runInNewContext(readFileSync(join(ROOT, 'docs/js/worldsound.js'), 'utf8'), sandbox);
      for (const id of Object.keys(sandbox.WorldSound.VOICES)) made.add(id);
    } catch (e) { errors.push(`sound: docs/js/worldsound.js would not load to list its voices (${e.message})`); }
    if (made.size) {
      for (const v of voices) if (!made.has(v)) errors.push(`sound: voice "${v}" is in sound.json but docs/js/worldsound.js does not make it`);
      for (const v of made) if (!voices.has(v)) errors.push(`sound: docs/js/worldsound.js makes "${v}", which sound.json never names - give it a name, a channel and a summary`);
    }
    const ranged = (where, r) => { if (r === null) return; if (!(Array.isArray(r) && r.length === 2 && r[0] > 0 && r[1] >= r[0])) errors.push(`sound: ${where} everyS must be [shortest, longest] seconds, both above 0`); };
    for (const x of snd.wildPlans) ranged(`wildPlans ${x.plan}`, x.everyS);
    for (const x of [...snd.wild, ...snd.livestock, ...snd.work]) ranged(x.species || x.commodity || x.building, x.everyS);
    /* every wild animal is heard in its own voice or its plan's - a hare's plan says silent, and that is a decision too */
    const wl = readJson('wildlife.json');
    for (const sp of wl?.species ?? []) {
      if (!snd.wild.some((x) => x.species === sp.id) && !snd.wildPlans.some((x) => x.plan === sp.form.plan)) errors.push(`sound: wild animal "${sp.id}" (plan ${sp.form.plan}) has no voice of its own and its plan none either`);
    }
    for (const x of snd.wildPlans) if (x.voice !== null && !voices.has(x.voice)) errors.push(`sound: wildPlans ${x.plan} names voice "${x.voice}", which is not a voice`);
    for (const k of Object.values(snd.alarms).filter((x) => typeof x === 'string' && !x.startsWith('$') && x.length < 20)) if (!voices.has(k)) errors.push(`sound: an alarm names voice "${k}", which is not a voice`);
    /* every kind of livestock a town can keep is heard at its pasture */
    const com = readJson('commodities.json');
    for (const c of (com?.commodities ?? []).filter((x) => x.category === 'livestock')) if (!snd.livestock.some((x) => x.commodity === c.id)) errors.push(`sound: livestock "${c.id}" has no voice in sound.json livestock`);
    /* every ground cover has a footstep */
    const gr = readJson('ground.json');
    for (const c of gr?.covers ?? []) if (!snd.steps.covers.some((x) => x.cover === c.id)) errors.push(`sound: ground cover "${c.id}" has no footstep in sound.json steps.covers`);
    /* a named site leans on a place or a port that exists */
    const pl = readJson('places.json'), po = readJson('ports.json');
    const sites = new Set([...(pl?.places ?? []).map((x) => x.id), ...(po?.ports ?? []).map((x) => x.id)]);
    for (const x of snd.places) if (!sites.has(x.site)) errors.push(`sound: places names site "${x.site}", which is neither a place nor a port`);
    for (const [k, v] of Object.entries(snd.deeds)) if (Array.isArray(v)) for (const id of v) if (!voices.has(id)) errors.push(`sound: deed ${k} names voice "${id}", which is not a voice`);
    for (const id of [snd.dawn, snd.alarm.bell, snd.alarm.debris]) if (!voices.has(id)) errors.push(`sound: "${id}" is not a voice`);
    for (const id of Object.keys(snd.samples).filter((k) => !k.startsWith('$'))) if (!voices.has(id)) errors.push(`sound: a recording is given for "${id}", which is not a voice`);
    /* every boat the scene draws on the water is decided, voiced or silent (docs/js/traffic.js) */
    const looks = readJson('components.json')?.townLife?.traffic?.looks ?? {};
    for (const [k, l] of Object.entries(looks)) if ((l.shape === 'hull' || l.shape === 'submarine') && !(snd.vessels || []).some((x) => x.look === k)) errors.push(`sound: the ${k} look sits on the water and has no entry in sound.json vessels (a voice, or null for silence)`);
    for (const x of snd.vessels || []) { if (!looks[x.look]) errors.push(`sound: vessels names look "${x.look}", which components.json townLife.traffic.looks does not draw`); if (x.voice !== null && !voices.has(x.voice)) errors.push(`sound: vessels ${x.look} names voice "${x.voice}", which is not a voice`); if (x.voice !== null) ranged(`vessels ${x.look}`, x.everyS); }
    /* what a discovery roll leaves on the road (docs/js/hero.js): every kind decided, voiced or silent */
    for (const kind of ['lair', 'trace', 'cave', 'cave-spent']) if (!(snd.finds || []).some((x) => x.kind === kind)) errors.push(`sound: a ${kind} left on the road has no entry in sound.json finds (a voice, or null for silence)`);
    for (const x of snd.finds || []) { if (x.voice !== null && !voices.has(x.voice)) errors.push(`sound: finds ${x.kind} names voice "${x.voice}", which is not a voice`); ranged(`finds ${x.kind}`, x.everyS); }
    /* every channel a voice plays on is a channel the mixer has a slider for */
    const chans = new Set(snd.channels.map((c) => c.id));
    for (const v of snd.voices) if (!chans.has(v.channel)) errors.push(`sound: voice "${v.id}" plays on channel "${v.channel}", which is not in sound.json channels`);
    /* magic (docs/js/magic.js): every element is heard in a voice, and every voice it names is one */
    const ar = readJson('arcana.json');
    if (snd.magic && ar) {
      const M = snd.magic;
      for (const e of ar.elements) if (!M.elements.some((x) => x.element === e.id)) errors.push(`sound: element "${e.id}" has no voice in sound.json magic.elements, so a spell of it would be silent`);
      for (const x of M.elements) { if (!ar.elements.some((e) => e.id === x.element)) errors.push(`sound: magic.elements names "${x.element}", which is not an element in arcana.json`); if (!voices.has(x.voice)) errors.push(`sound: magic.elements ${x.element} names voice "${x.voice}", which is not a voice`); }
      for (const k of ['mana', 'drink', 'rumble', 'chime']) if (!voices.has(M[k])) errors.push(`sound: magic.${k} names voice "${M[k]}", which is not a voice`);
      if (M.scale.layers !== undefined && !(Array.isArray(M.scale.layers) && M.scale.layers.length === 2 && M.scale.layers.every((v) => Number.isInteger(v) && v >= 1) && M.scale.layers[1] >= M.scale.layers[0])) errors.push('sound: magic.scale.layers must be [small, big], whole takes, at least 1, small no more than big');
      for (const k of ['gain', 'pitch']) if (!(Array.isArray(M.scale[k]) && M.scale[k].length === 2 && M.scale[k].every((v) => v > 0))) errors.push(`sound: magic.scale.${k} must be [small, big], both above 0`);
    }
    /* your horse under you, and every way of carrying on land or in the air: each look decided, voiced or silent (a boat is heard through vessels, above) */
    if (snd.ride) for (const k of ['hard', 'soft', 'wet', 'mount', 'dismount']) if (!voices.has(snd.ride[k])) errors.push(`sound: ride.${k} names voice "${snd.ride[k]}", which is not a voice`);
    const landLooks = Object.keys(looks).filter((k) => !['hull', 'submarine'].includes(looks[k].shape));
    for (const l of landLooks) if (!(snd.vehicles || []).some((x) => x.look === l)) errors.push(`sound: the ${l} look (components.json townLife.traffic.looks) has no entry in sound.json vehicles (a voice, or null for silence)`);
    for (const x of snd.vehicles || []) {
      if (!landLooks.includes(x.look)) errors.push(`sound: vehicles names look "${x.look}", which is not a land or air look in components.json townLife.traffic.looks (a boat belongs in vessels)`);
      if (x.voice !== null && !voices.has(x.voice)) errors.push(`sound: vehicles ${x.look} names voice "${x.voice}", which is not a voice`);
      ranged(`vehicles ${x.look}`, x.everyS);
    }
  }
}

/* ---- every good on the price ledger has a picture (components.json marks.commodity, drawn by tools/build-icons.mjs) */
{
  const comp = readJson('components.json'), com = readJson('commodities.json'), led = readJson('ledger.json');
  const roles = new Set(Object.keys(comp?.marks?.commodity?.roles ?? {}));
  const check = (where, icon) => {
    if (!icon || !Array.isArray(icon.parts) || !icon.parts.length) { errors.push(`${where} has no icon: every good on the price ledger heads its column with a picture`); return; }
    if (!icon.parts.some((p) => p.role === 'body' || p.role === 'dark')) errors.push(`${where}: its icon has no "body" or "dark" part, so nothing in it is solid`);
    icon.parts.forEach((p, k) => {
      if (!roles.has(p.role)) errors.push(`${where}: icon part ${k} has role "${p.role}", which components.json marks.commodity.roles does not declare`);
      if (typeof p.d !== 'string' || !/^M/.test(p.d.trim())) errors.push(`${where}: icon part ${k} has no path`);
    });
    if (icon.shade !== undefined && !(icon.shade >= 0 && icon.shade <= 100)) errors.push(`${where}: icon.shade ${icon.shade} is off the 100-grid`);
  };
  if (roles.size && com) for (const c of com.commodities) check(`commodities: "${c.id}"`, c.icon);
  if (roles.size && led?.gameColumn) {
    check('ledger: gameColumn', led.gameColumn.icon);
    if (led.gameColumn.icon && !(com?.categories ?? []).some((c) => c.id === led.gameColumn.icon.category)) errors.push(`ledger: gameColumn.icon.category "${led.gameColumn.icon.category}" is not a commodity category, so it has no ink to wash in`);
  }
}

/* ---- magic in the 3D world (docs/js/magic.js): every spell says where it falls, and every element and reach is drawn */
{
  const ar = readJson('arcana.json'), comp = readJson('components.json'), com = readJson('commodities.json');
  const MG = comp?.world?.magic;
  if (ar && MG) {
    const reaches = new Set((ar.casting.reaches || []).map((r) => r.id));
    if (!reaches.size) errors.push('arcana: casting.reaches is empty, so no spell can say where it falls');
    for (const s of ar.spells) {
      if (!s.reach) errors.push(`arcana: spell "${s.id}" names no reach (one of ${[...reaches].join(', ')}): the 3D world cannot tell where it falls`);
      else if (!reaches.has(s.reach)) errors.push(`arcana: spell "${s.id}" names reach "${s.reach}", which is not in casting.reaches`);
    }
    for (const r of reaches) if (!MG.reach[r]) errors.push(`components: world.magic.reach has no entry for reach "${r}"`);
    for (const e of ar.elements) if (!MG.elements[e.id]) errors.push(`components: world.magic.elements has no movement for element "${e.id}"`);
    if (!MG.elements.mana) errors.push('components: world.magic.elements has no movement for raw mana ("mana"), which a potion with no element is drawn in');
    for (const c of com?.commodities ?? []) if (c.element && !ar.elements.some((e) => e.id === c.element)) errors.push(`commodities: "${c.id}" is of element "${c.element}", which is not an element in arcana.json`);
    for (const [k, v] of Object.entries(MG.scale)) if (Array.isArray(v) && !(v.length === 2 && v[1] >= v[0] && v[0] >= 0)) errors.push(`components: world.magic.scale.${k} must be [small, big] with small no bigger than big - magic grows with its size`);
    for (const [lv, v] of Object.entries(MG.scale.motes.byDetail)) if (!(v.length === 2 && v[1] >= v[0])) errors.push(`components: world.magic.scale.motes.byDetail.${lv} must be [small, big]`);
  }
}

/* ---- magic played (docs/js/arcana.js): every spell and potion names a verb the table plays, and the job that brews says what it brews */
{
  const ar = readJson('arcana.json'), it = readJson('items.json'), rc = readJson('recipes.json');
  if (ar && it) {
    const src = readFileSync(join(ROOT, 'docs/js/arcana.js'), 'utf8');
    const block = (src.match(/const DO = \{([\s\S]*?)\n  \};/) || [])[1] || '';
    const verbs = new Set([...block.matchAll(/^ {4}'?([a-z-]+)'?\(c\)/gm)].map((m) => m[1]));
    if (!verbs.size) errors.push('arcana: docs/js/arcana.js has no verbs this check can read (its DO table)');
    const els = new Set(ar.elements.map((e) => e.id));
    for (const s of ar.spells) {
      if (!s.play || !s.play.does) errors.push(`arcana: spell "${s.id}" has no play block, so the table cannot cast it`);
      else if (!verbs.has(s.play.does)) errors.push(`arcana: spell "${s.id}" plays "${s.play.does}", a verb docs/js/arcana.js does not know`);
      if (s.play && s.play.element && !els.has(s.play.element)) errors.push(`arcana: spell "${s.id}" play names element "${s.play.element}", which is not an element`);
    }
    for (const p of it.items.filter((x) => x.class === 'potion')) {
      if (!p.play || !p.play.does) errors.push(`items: potion "${p.id}" has no play block, so nobody can drink it`);
      else if (!verbs.has(p.play.does)) errors.push(`items: potion "${p.id}" plays "${p.play.does}", a verb docs/js/arcana.js does not know`);
      if (p.play && p.play.element && !els.has(p.play.element)) errors.push(`items: potion "${p.id}" play names element "${p.play.element}", which is not an element`);
    }
    if (!(Number.isInteger(ar.brewing?.specialistRounds) && ar.brewing.specialistRounds >= 0)) errors.push('arcana: brewing.specialistRounds must be a whole number of rounds (Law 13, Potions)');
    const brews = (rc?.recipes || []).filter((r) => r.brews);
    for (const r of brews) if (!it.classes.some((c) => c.id === r.brews)) errors.push(`recipes: "${r.id}" brews "${r.brews}", which is not a class of item`);
    if (!brews.some((r) => r.brews === 'potion')) errors.push('recipes: no job brews a potion, so no potion can be made');
  }
}

/* ---- music: every recording is public domain, is on disk, is used, and every mood asks only questions docs/js/music.js can answer */
{
  const mu = readJson('music.json'), snd = readJson('sound.json');
  if (mu) {
    if (snd && !snd.channels.some((c) => c.id === 'music')) errors.push('music: sound.json has no "music" channel for the music to play through');
    const signals = new Set();
    try {
      const sandbox = {}; sandbox.globalThis = sandbox;
      runInNewContext(readFileSync(join(ROOT, 'docs/js/music.js'), 'utf8'), sandbox);
      for (const id of Object.keys(sandbox.Music.SIGNALS)) signals.add(id);
    } catch (e) { errors.push(`music: docs/js/music.js would not load to list its signals (${e.message})`); }
    const tracks = new Set(mu.tracks.map((x) => x.id)), used = new Set();
    for (const tr of mu.tracks) {
      if (!mu.licences[tr.licence]) errors.push(`music: track "${tr.id}" carries licence "${tr.licence}", which is not one of the public-domain licences in music.json licences - a recording that is not public domain does not go in`);
      if (!existsSync(join(ROOT, mu.dir, `${tr.id}.webm`))) errors.push(`music: track "${tr.id}" has no file ${mu.dir}/${tr.id}.webm`);
      if (!/^https:\/\//.test(tr.source || '')) errors.push(`music: track "${tr.id}" must say where it came from (source, an https link)`);
      if (!Number.isFinite(tr.lufs)) errors.push(`music: track "${tr.id}" has no measured loudness (lufs) - measure it with ffmpeg's ebur128`);
    }
    for (const l of Object.keys(mu.licences).filter((k) => !k.startsWith('$'))) if (!/creativecommons\.org\/publicdomain\//.test(mu.licences[l].url)) errors.push(`music: licence "${l}" is not a Creative Commons public-domain tool`);
    for (const m of mu.moods) {
      for (const id of m.tracks) { used.add(id); if (!tracks.has(id)) errors.push(`music: mood "${m.id}" names track "${id}", which is not a track`); }
      if (!m.tracks.length) errors.push(`music: mood "${m.id}" has no tracks`);
      if (signals.size) for (const w of m.when) if (!signals.has(w)) errors.push(`music: mood "${m.id}" asks "${w}", which docs/js/music.js SIGNALS cannot answer`);
      if (!(Array.isArray(m.restS) && m.restS.length === 2 && m.restS[0] >= 0 && m.restS[1] >= m.restS[0])) errors.push(`music: mood "${m.id}" restS must be [shortest, longest] seconds`);
    }
    if (!mu.moods.length || !mu.moods[mu.moods.length - 1].when.includes('always')) errors.push('music: the last mood must hold "always", so the game is always in one');
    for (const id of tracks) if (!used.has(id)) errors.push(`music: track "${id}" belongs to no mood, so it would never play`);
    const files = existsSync(join(ROOT, mu.dir)) ? readdirSync(join(ROOT, mu.dir)).filter((f) => f.endsWith('.webm')) : [];
    for (const f of files) if (!tracks.has(f.replace(/\.webm$/, ''))) errors.push(`music: ${mu.dir}/${f} is not a track in music.json - every recording on the site must say where it came from and why it is free`);
  }
}

/* ---- vehicles: every way of carrying has a look, a built look has what it is built from, and a team is an animal the game has (docs/js/vehicleform.js) */
{
  const cmp = readJson('components.json'), tr = readJson('transport.json'), hb = readJson('husbandry.json'), com = readJson('commodities.json');
  const looks = cmp?.townLife?.traffic?.looks ?? {}, kit = cmp?.vehicleModel;
  for (const m of tr?.modes ?? []) if (!looks[m.look]) errors.push(`vehicles: transport mode "${m.id}" has look "${m.look}", which components.json townLife.traffic.looks does not draw`);
  const built = ['wagon', 'sled', 'train', 'airship', 'pump-cart'];
  if (!kit) errors.push('vehicles: components.json has no vehicleModel, so no way of carrying can be built');
  for (const [id, L] of Object.entries(looks)) {
    if (!['pack', 'hull', 'submarine', ...built].includes(L.shape)) errors.push(`vehicles: look "${id}" has shape "${L.shape}", which docs/js/vehicleform.js and docs/js/traffic.js do not draw`);
    if (built.includes(L.shape) && !(L.lengthM > 0)) errors.push(`vehicles: look "${id}" is built, so it needs a lengthM in metres`);
    if (L.team) {
      const T = kit?.teams?.[L.team];
      if (!T) { errors.push(`vehicles: look "${id}" is pulled by "${L.team}", which vehicleModel.teams does not have`); continue; }
      if (T.form) { if (!cmp.animalModel?.plans?.[T.form.plan]) errors.push(`vehicles: team ${L.team}'s form has plan "${T.form.plan}", which animalModel.plans does not have`); }
      else if (!(hb?.stock ?? []).some((x) => x.id === T.stock && x.form)) errors.push(`vehicles: team ${L.team} is the town's own "${T.stock}", which data/husbandry.json stock draws no form for`);
      /* a team the town supplies is hitched by the mode's upgrade: the number drawn is read off it, never typed */
      if (!T.count) for (const m of (tr?.modes ?? []).filter((x) => x.look === id)) if (!m.upgrade || m.upgrade.commodity !== T.stock) errors.push(`vehicles: mode "${m.id}" is drawn pulled by ${L.team}, but its upgrade does not hitch "${T.stock}" - say how many in data/transport.json upgrade, or give the team a count`);
    }
  }
  const R = cmp?.world?.ride;
  if (R) {
    if (!(com?.commodities ?? []).some((c) => c.id === R.needs && c.category === 'livestock')) errors.push(`vehicles: world.ride needs "${R.needs}", which is not a livestock good in data/commodities.json`);
    if (!(hb?.stock ?? []).some((x) => x.id === R.needs && x.form)) errors.push(`vehicles: world.ride needs "${R.needs}", which data/husbandry.json stock draws no form for`);
    if (!(R.gaits ?? []).length || R.gaits.some((g, i) => !(g.speed > 0) || !(g.beats >= 1) || (i && g.speed <= R.gaits[i - 1].speed))) errors.push('vehicles: world.ride.gaits must each have a speed and beats, slowest first');
    for (const id of ['walk', 'trot', 'canter']) if (!(R.gaits ?? []).some((g) => g.id === id)) errors.push(`vehicles: world.ride.gaits has no ${id}, which docs/js/world.js asks for`);
    /* real recordings (data/recordings.json): every clip there on disk, every one CC0, every weather bed one the weather plays */
    const rec = existsSync(join(ROOT, 'data/recordings.json')) ? readJson('recordings.json') : null;
    if (rec) {
      const BEDS = new Set(['rain', 'wind', 'fire', 'flood', 'thunder']);
      for (const r of rec.recordings) {
        if (!existsSync(join(ROOT, 'docs/world/sounds', `${r.id}.mp3`))) errors.push(`sound: recording ${r.id} has no file docs/world/sounds/${r.id}.mp3 - run python3 tools/sound-fetch.py --cut`);
        if (r.source?.licence !== 'CC0') errors.push(`sound: recording ${r.id} is ${r.source?.licence ?? 'of no stated licence'}, and only CC0 is taken`);
        if (r.weather && !BEDS.has(r.weather)) errors.push(`sound: recording ${r.id} is for weather "${r.weather}", which docs/js/weathersound.js does not play`);
        if (r.kind === 'loop' && !(Array.isArray(r.loopS) && r.loopS[1] > r.loopS[0])) errors.push(`sound: loop ${r.id} has no loopS`);
      }
      const got = new Set(rec.recordings.map((r) => r.voice || r.weather));
      const none = rec.wanted.map((w) => w.voice || w.weather).filter((k) => !got.has(k));
      if (none.length) warnings.push(`sound: no recording yet for ${none.join(', ')} - made in the page instead`);
    }
  }
}

/* ---- wildlife: every land region of its board has three quarry and one kind kept wild, and every kind lives somewhere */
{
  const wl = readJson('wildlife.json');
  if (wl) {
    let map = null;
    try { map = JSON.parse(readFileSync(join(DATA, 'maps', `${wl.regionsFrom}.json`), 'utf8')); } catch (e) { errors.push(`wildlife: regionsFrom "${wl.regionsFrom}" is not a board in data/maps/`); }
    const land = new Set(((map?.commission?.earth?.regions) ?? []).map((r) => r.id));
    const kinds = new Map(wl.species.map((s) => [s.id, s]));
    const used = new Set();
    for (const r of wl.regions) {
      if (map && !land.has(r.id)) errors.push(`wildlife: region "${r.id}" is not a land region of ${wl.regionsFrom}`);
      if (r.quarry.length !== 3) errors.push(`wildlife: region ${r.id} names ${r.quarry.length} quarry; every region names three`);
      for (const q of r.quarry) { used.add(q); if (kinds.get(q) && !kinds.get(q).quarry) errors.push(`wildlife: region ${r.id} names ${q} as quarry, but it is kept wild`); }
      used.add(r.keptWild);
      if (kinds.get(r.keptWild)?.quarry) errors.push(`wildlife: region ${r.id} keeps ${r.keptWild} wild, but it is quarry`);
      if (kinds.get(r.keptWild)?.feral) errors.push(`wildlife: region ${r.id} keeps ${r.keptWild} wild, but it is a feral herd: name it under feral`);
      for (const f of r.feral || []) { used.add(f); if (kinds.get(f) && !kinds.get(f).feral) errors.push(`wildlife: region ${r.id} names ${f} as a feral herd, but the kind is not feral`); }
    }
    for (const id of land) if (!wl.regions.some((r) => r.id === id)) errors.push(`wildlife: land region "${id}" of ${wl.regionsFrom} has no animals`);
    for (const s of wl.species) {
      if (!used.has(s.id)) warnings.push(`wildlife: ${s.id} lives in no region`);
      if (!(s.density > 0)) errors.push(`wildlife: ${s.id} needs a density above nothing`);
      if (!(Array.isArray(s.herd) && s.herd[0] >= 1 && s.herd[1] >= s.herd[0])) errors.push(`wildlife: ${s.id} herd must be [least, most], at least one`);
      if (!s.form || !s.form.plan) errors.push(`wildlife: ${s.id} has no form to draw it from`);
    }
    const plans = Object.keys(readJson('components.json')?.animalModel?.plans ?? {});
    for (const s of wl.species) if (s.form && plans.length && !plans.includes(s.form.plan)) errors.push(`wildlife: ${s.id} is drawn on plan "${s.form.plan}", which components.json animalModel does not have`);
    for (const s of wl.species) if (s.feral && s.quarry) errors.push(`wildlife: ${s.id} is a feral herd and quarry; a feral herd is caught alive, never hunted`);

    /* ---- husbandry: every kind caught alive lives somewhere, becomes livestock, and its jobs are real; every livestock good has a look in a pen */
    const hb = readJson('husbandry.json');
    if (hb) {
      const goods = new Map((readJson('commodities.json')?.commodities ?? []).map((c) => [c.id, c]));
      const recipes = new Map((readJson('recipes.json')?.recipes ?? []).map((r) => [r.id, r]));
      for (const k of hb.kinds) {
        const sp = kinds.get(k.id);
        if (!sp) continue;
        if (!used.has(k.id)) errors.push(`husbandry: ${k.id} can be caught alive, but it lives in no region`);
        if (!sp.quarry && !sp.feral) errors.push(`husbandry: ${k.id} is kept wild, and a kind kept wild is never caught`);
        if (goods.get(k.becomes) && goods.get(k.becomes).category !== 'livestock') errors.push(`husbandry: ${k.id} becomes ${k.becomes}, which is not livestock`);
        if (!(k.wildness >= 0)) errors.push(`husbandry: ${k.id} needs a wildness of nought or more`);
        if (!(k.tameNights >= 1)) errors.push(`husbandry: ${k.id} needs at least one night to tame`);
      }
      for (const s of wl.species) if (s.feral && !hb.kinds.some((k) => k.id === s.id)) errors.push(`wildlife: ${s.id} is a feral herd nobody may hunt, so it must be caught alive - name it in husbandry.json kinds`);
      for (const [mode, key] of [['one', 'lasso'], ['herd', 'muster']]) {
        const r = recipes.get(hb.catch[key]);
        if (r && r.catch !== mode) errors.push(`husbandry: catch.${key} is ${r.id}, which does not say "catch": "${mode}"`);
      }
      const g = recipes.get(hb.tame.gentle.recipe);
      if (g && g.taming !== 'gentle') errors.push(`husbandry: tame.gentle.recipe is ${g.id}, which does not say "taming": "gentle"`);
      for (const r of recipes.values()) if ((r.catch && ![hb.catch.lasso, hb.catch.muster].includes(r.id)) || (r.taming && r.id !== hb.tame.gentle.recipe)) errors.push(`recipes: ${r.id} catches or tames, but husbandry.json does not name it`);
      const drawn = new Set((hb.stock || []).map((x) => x.id));
      for (const c of goods.values()) if (c.category === 'livestock' && !drawn.has(c.id)) errors.push(`husbandry: ${c.id} is livestock with no look in a pen (stock[])`);
      for (const x of hb.stock || []) if (x.form && plans.length && !plans.includes(x.form.plan)) errors.push(`husbandry: ${x.id} is drawn on plan "${x.form.plan}", which components.json animalModel does not have`);
    }
  }
}

/* --- a card's rules in words have their data beside them (P-92, adopted) ---
   A monster card's special, enslaved and befriended rule, and a campaign card's
   play, are each written twice: words for the book, and data for the twin. A
   card with the words and no data is a rule the online game cannot play. */
{
  const mo = datasets.monsters, kinds = (mo && mo.encounterOptions && mo.encounterOptions.cardRules) || {};
  const buildingIds = new Set(buildings.map((b) => b.id));
  for (const m of (mo && mo.monsters) || []) {
    for (const key of ['special', 'enslaved', 'befriended']) {
      const does = m[`${key}Does`];
      if (m[key] && !does) errors.push(`monsters: ${m.id} prints its ${key} rule in words and has no ${key}Does beside it (P-92)`);
      if (does && !m[key]) errors.push(`monsters: ${m.id} has ${key}Does and no ${key} words for the card to print`);
      if (does && (!does.kind || !kinds[does.kind] || does.kind.startsWith('$'))) errors.push(`monsters: ${m.id} ${key}Does names kind "${does && does.kind}", which encounterOptions.cardRules does not have`);
      for (const b of (does && does.buildings) || []) if (!buildingIds.has(b)) errors.push(`monsters: ${m.id} ${key}Does names building "${b}", which buildings.json does not have`);
      for (const p of (does && does.proof) || []) if (p.commodity && !commodities.some((c) => c.id === p.commodity)) errors.push(`monsters: ${m.id} ${key}Does names "${p.commodity}", which is not a commodity`);
    }
  }
  const ca = datasets.campaigns, steps = (ca && ca.steps) || {};
  const monsterIds = new Set(((mo && mo.monsters) || []).map((m) => m.id));
  const charIds = new Set(((datasets.characters && datasets.characters.characters) || []).map((c) => c.id));
  const walk = (card, list, where) => {
    for (const [n, s] of (list || []).entries()) {
      const at = `campaigns: ${card.id} does[${where}${n}]`;
      if (!s.kind || !steps[s.kind] || s.kind.startsWith('$')) { errors.push(`${at} is kind "${s.kind}", which campaigns.json steps does not have`); continue; }
      if (s.monster && !monsterIds.has(s.monster)) errors.push(`${at} names monster "${s.monster}", which monsters.json does not have`);
      if (s.foe && s.foe.monster && !monsterIds.has(s.foe.monster)) errors.push(`${at} fights monster "${s.foe.monster}", which monsters.json does not have`);
      if (s.character && !charIds.has(s.character)) errors.push(`${at} names character "${s.character}", which characters.json does not have`);
      for (const w of [].concat(s.who || [], s.inTurn || [])) if (typeof w === 'string' && !['choice', 'companions', 'ithaca'].includes(w) && !charIds.has(w)) errors.push(`${at} names "${w}", which is not a character`);
      if (s.kind === 'hold') for (const g of Object.keys({ ...(s.add || {}), ...(s.spend || {}) })) if (!commodities.some((c) => c.id === g)) errors.push(`${at} names "${g}", which is not a commodity`);
      if (['sleep', 'blind', 'song', 'toll', 'whirl', 'cling'].includes(s.kind)) {
        const m = ((mo && mo.monsters) || []).find((x) => x.id === s.monster);
        if (!(m && m.specialDoes)) errors.push(`${at} plays ${s.monster}'s special, which has no specialDoes`);
      }
      if (s.kind === 'choose') for (const [k, sub] of Object.entries(s.options || {})) walk(card, sub, `${where}${n}.${k}.`);
    }
  };
  for (const card of (ca && ca.cards) || []) {
    if (!card.does || !card.does.length) { errors.push(`campaigns: ${card.id} prints its play in words and has no does beside it`); continue; }
    walk(card, card.does, '');
    for (const id of (card.meets && card.meets.monsters) || []) if (!JSON.stringify(card.does).includes(`"${id}"`)) errors.push(`campaigns: ${card.id} meets ${id}, and no step of its does names it`);
  }
}

/* --- the starting kit (rules.json heroes.startingKit, Law 3.2): every deck it offers is a real deck, and every card a computer player prefers is a card in that deck --- */
{
  const kit = datasets.rules?.heroes?.startingKit;
  if (kit) {
    const decks = datasets.components?.decks || [];
    const rowsOf = (deck) => { const ds = manifest.datasets.find((d) => d.file === deck.source); return (ds && ds.collection && datasets[ds.key]?.[ds.collection]) || []; };
    for (const id of kit.decks || []) {
      const deck = decks.find((d) => d.id === id);
      if (!deck) { errors.push(`rules: heroes.startingKit.decks names "${id}", which is not a deck in components.json`); continue; }
      const cards = new Set(cardsOfDeck(deck, rowsOf(deck)).filter((r) => r.cardCode).map((r) => r.id));
      if (!cards.size) errors.push(`rules: heroes.startingKit offers the ${id} deck, which deals no card`);
      for (const pick of (kit.botPrefers || {})[id] || []) if (!cards.has(pick)) errors.push(`rules: heroes.startingKit.botPrefers.${id} names "${pick}", which is not a card in the ${id} deck`);
    }
    for (const id of Object.keys(kit.botPrefers || {})) if (!(kit.decks || []).includes(id)) errors.push(`rules: heroes.startingKit.botPrefers.${id} is for a deck the kit does not offer`);
    if (kit.valueCap !== undefined && !(Number.isFinite(kit.valueCap) && kit.valueCap > 0)) errors.push(`rules: heroes.startingKit.valueCap must be a positive number of coin`);
    if (kit.toolSize && !(datasets.rules?.tools?.sizes || []).some((x) => x.id === kit.toolSize)) errors.push(`rules: heroes.startingKit.toolSize "${kit.toolSize}" is not a tool size`);
  }
}

/* --- report: last, so a check written below the counts is printed too, not just counted --- */
if (!quiet) {
  for (const w of warnings) console.log(`  warn  ${w}`);
}
for (const e of errors) console.error(`  ERROR ${e}`);

console.log(`${errors.length} error(s), ${warnings.length} warning(s)`);
process.exit(errors.length ? 1 : 0);
