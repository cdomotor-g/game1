#!/usr/bin/env node
/**
 * What grows, checked against what data/flora.json says it does: the woods
 * grow back from the trees left standing and never from bare ground, the weeds
 * come up on a town left alone and go when pulled or grazed, and every part of
 * the real Earth a town can stand on has plants to show. Nothing here is a game.
 *
 *   node tools/check-flora.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/bots.js', 'docs/js/flora.js', 'docs/js/floraform.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { Engine: E, GameData: D, Table: T, Flora: FL, FloraForm: FF } = shim;
const F = D.raw.flora, WOODS = F.woods, WEEDS = F.weeds;
const TOKENS = D.byId.terrain.get(WOODS.fromTerrain).treeTokens;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
/** A town with all the hours it could want, so a test is never short of effort. */
const town = (seed = 5, opts = {}) => { const s = E.newGame({ seed, ...opts }); s.effort = 1e9; for (const x of s.tools) x.max = 1e9; return s; };
const night = (s) => { E.productionTick(s); E.closeRound(s); };
const wood = (s) => s.woods.find((w) => !w.camp);
const fellN = (s, n) => { for (let k = 0; k < n; k++) E.runJob(s, 'fell-timber'); };

/* ---------------------------------------------------------------- zones */
{
  check('a place at the equator is tropical', E.zoneAt(0) === 'tropical');
  check('the Vale, in Greece, is warm', E.zoneAt(D.raw.places.places.find((p) => p.id === 'vale').earth.lat) === 'warm');
  check('the south counts like the north', E.zoneAt(-50) === E.zoneAt(50));
  check('no latitude is temperate', E.zoneAt(null) === 'temperate');
  const polar = F.zones.find((z) => z.saplingRounds === null);
  check('a zone with no trees starts its town with no wood', !town(5, { zone: polar.id }).woods.length);
}

/* ---------------------------------------------------------------- the woods */
{
  const s = town();
  check(`a forest hex starts as one full wood of ${TOKENS} grown trees`, s.woods.length === 1 && E.grownIn(wood(s)) === TOKENS);
  fellN(s, 2);
  check('felling takes a grown tree each time', E.grownIn(wood(s)) === TOKENS - 2 && s.stock.logs >= 4);
  night(s);
  check(`that night the ${TOKENS - 2} left put up one sapling for every ${WOODS.seedTrees}, into the room felled`, E.saplingsIn(wood(s)) === Math.min(2, Math.floor((TOKENS - 2) / WOODS.seedTrees)));
  const rounds = F.zones.find((z) => z.id === s.zone).saplingRounds;
  for (let r = 0; r < rounds; r++) night(s);
  check(`a sapling grows into a tree after it has stood ${rounds} rounds in its zone`, E.grownIn(wood(s)) === TOKENS && E.saplingsIn(wood(s)) === 0);
}
{
  const s = town();
  fellN(s, TOKENS - 1);
  for (let r = 0; r < 20; r++) night(s);
  check('a wood felled down to one tree stands still', E.grownIn(wood(s)) === 1 && E.saplingsIn(wood(s)) === 0);
  fellN(s, 1);
  check('felling the last token leaves no wood', !s.woods.length);
  check('and its hex is grassland', !s.terrain.includes('forest') && s.terrain.includes(WOODS.becomes));
  for (let r = 0; r < 20; r++) night(s);
  check('and nothing ever seeds it again', !s.woods.length && !E.jobs(s).find((j) => j.recipe.id === 'fell-timber').runnable);
}
{
  const s = town();
  fellN(s, TOKENS - WOODS.seedTrees);
  night(s);
  fellN(s, WOODS.seedTrees);
  const job = E.jobs(s).find((j) => j.recipe.id === 'fell-timber');
  check('with only saplings standing, the wood lives and felling waits for them', s.woods.length === 1 && !job.runnable && /sapling/.test(job.blockers[0]), job.blockers[0]);
}
{
  /* Felling every grown tree a forester may, every round for 24 rounds, against clear-felling on the first. */
  const careful = town(), greedy = town();
  let a = 0, b = 0;
  for (let r = 0; r < 24; r++) {
    while (E.spareTrees(careful) > 0 && E.runJob(careful, 'fell-timber')) a++;
    while (E.jobs(greedy).find((j) => j.recipe.id === 'fell-timber').runnable && E.runJob(greedy, 'fell-timber')) b++;
    night(careful); night(greedy);
  }
  check('leaving the seed trees gives more timber over a game than clear-felling', a > b, `${a} trees against ${b}`);
  check('and leaves a wood standing at the end', careful.woods.length === 1 && E.tokensIn(wood(careful)) === TOKENS);
}
{
  const s = town();
  const n = E.tokensIn(wood(s));
  E.runJob(s, 'clear-forest');
  check('clearing a wood takes every token at once and leaves grassland', !s.woods.length && n === TOKENS && !s.terrain.includes('forest'));
}
{
  const s = town();
  s.buildings.push({ uid: 900, id: 'lumber-camp' });
  s.sites.push({ uid: 901, id: 'lumber-camp', points: 99, need: 1, rounds: 9, minRounds: 0 });
  E.productionTick(s);
  check(`a lumber camp reaches ${WOODS.campWoods} more woods`, s.woods.filter((w) => w.camp).length === WOODS.campWoods);
  check('a forester never clears, and fells only beyond the seed trees', E.forester(s, D.byId.recipe.get('clear-forest')) && !E.forester(s, D.byId.recipe.get('fell-timber')));
  const t = town();
  const target = wood(t);
  E.runJob(t, 'fell-timber', { wood: target.uid, slot: 3 });
  check('a felling can name the tree', target.slots[3] === -1 && target.slots[0] === 0);
}

/* ---------------------------------------------------------------- standing orders */
{
  const t = T.newTable({ seed: 11, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }, { peopleId: 'human', name: 'Bo', place: 'vale' }] });
  const s = t.seats[0];
  T.act(t, 0, { kind: 'orders', jobs: ['fell-timber'] });
  T.act(t, 0, { kind: 'away' });
  for (let d = 0; d < 3; d++) T.callTime(t);
  const left = s.town.woods.filter((w) => !w.camp).map(E.grownIn);
  check(`standing orders fell down to the seed trees and no further`, left.every((g) => g >= WOODS.seedTrees), `grown left ${left.join(',')}`);
  check('the town is in the warm zone its place is in', s.town.zone === 'warm');
}

/* ---------------------------------------------------------------- weeds */
{
  const t = T.newTable({ seed: 12, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }, { peopleId: 'human', name: 'Bo', place: 'vale' }] });
  const away = t.seats[0].town, home = t.seats[1].town;
  T.act(t, 0, { kind: 'away' });
  T.act(t, 1, { kind: 'pass' });
  check('the day its player leaves counts as tended', away.weeds === 0);
  T.act(t, 1, { kind: 'pass' });
  check('a town left alone for a day grows a weed', away.weeds === WEEDS.perUntendedDay, `${away.weeds}`);
  check('a town its player tended grows none', home.weeds === 0);
  for (let d = 0; d < 10; d++) { T.act(t, 1, { kind: 'pass' }); if (t.phase === 'actions') T.callTime(t); }
  check(`weeds left alone stop at ${WEEDS.max}`, away.weeds === WEEDS.max, `${away.weeds}`);
}
{
  const s = town();
  s.weeds = WEEDS.spreadFrom;
  E.closeRound(s);
  check(`at ${WEEDS.spreadFrom} weeds they seed themselves even in a tended town`, s.weeds === WEEDS.spreadFrom + 1);
  s.weeds = WEEDS.spreadFrom - 1;
  E.closeRound(s);
  check(`under ${WEEDS.spreadFrom} they do not`, s.weeds === WEEDS.spreadFrom - 1);
  s.buildings.push({ uid: 902, id: 'pasture' });
  E.closeRound(s);
  check('a pasture grazes them down', s.weeds === WEEDS.spreadFrom - 1 - WEEDS.grazedPerPasture);
  s.weeds = 5;
  s.tools = s.tools.filter((x) => x.id !== 'scythe');
  E.runJob(s, 'pull-weeds');
  check(`pulling weeds by hand clears ${WEEDS.pullPerJob}`, s.weeds === 5 - WEEDS.pullPerJob);
  s.tools.push({ uid: 903, id: 'scythe', size: 'small', wear: 0, max: 14 });
  E.runJob(s, 'pull-weeds');
  check('a scythe clears twice as many', s.weeds === Math.max(0, 5 - WEEDS.pullPerJob * 3));
  s.weeds = 0;
  check('with no weeds there is nothing to pull', !E.jobs(s).find((j) => j.recipe.id === 'pull-weeds').runnable);
}
{
  const grow = (weeds) => {
    const s = town(9);
    s.buildings.push({ uid: 904, id: 'farm' });
    s.pending.push({ kind: 'crop', crop: 'grain', roundsLeft: 0 });
    s.tools = s.tools.filter((x) => x.id !== 'scythe');
    s.weeds = weeds; const before = s.stock.grain || 0;
    E.runJob(s, 'harvest-grain');
    return (s.stock.grain || 0) - before;
  };
  const clean = grow(0), weedy = grow(3), choked = grow(WEEDS.max * 10);
  check(`each weed costs a harvest ${WEEDS.harvestLossPerWeed}`, clean - weedy === 3 * WEEDS.harvestLossPerWeed, `${clean} clean, ${weedy} with 3 weeds`);
  check('weeds never take a whole harvest', choked >= 1);
}

/* ---------------------------------------------------------------- the plants of the world */
{
  const covers = new Set(D.raw.ground.covers.filter((c) => !c.developed && c.id !== 'water').map((c) => c.id));
  const forms = new Set(Object.keys(D.raw.components.world.flora.forms));
  const inks = new Set([...Object.keys(D.raw.palette.inks).filter((k) => !k.startsWith('$')), 'paper']);
  const bad = F.species.filter((sp) => !forms.has(sp.form) || !(sp.heightM > 0) || (sp.leaf && sp.leaf.toward && !inks.has(sp.leaf.toward)) || (sp.bloom && !inks.has(sp.bloom)) || !(sp.learn || '').length);
  check('every plant has a form the 3D world draws, a height, inks it is washed in, and a sentence to teach', !bad.length, bad.map((x) => x.id).join(', '));
  /* Every realm and zone trees grow in has a tree for its forest, a shrub for its scrub and a weed for its meadow. */
  const gaps = [];
  for (const realm of F.realms) for (const zone of F.zones) {
    const here = (kind) => F.species.some((sp) => sp.kind === kind && sp.realms.includes(realm.id) && sp.zones.includes(zone.id) && !sp.range);
    if (zone.saplingRounds !== null && !here('tree')) gaps.push(`${realm.id}/${zone.id} tree`);
    if (!here('weed')) gaps.push(`${realm.id}/${zone.id} weed`);
  }
  check('every realm and zone trees grow in has a tree, and every one a weed, of its own', !gaps.length, gaps.join(', '));
  check('every cover a plant names is a ground cover', F.species.every((sp) => sp.covers.every((c) => covers.has(c))));
  const vale = FL.pick({ lat: 38.585, lon: 21.37 }, 'forest', 'tree', 0.3);
  const sydney = FL.pick({ lat: -33.9, lon: 151.2 }, 'forest', 'tree', 0.3);
  const oslo = FL.pick({ lat: 59.9, lon: 10.7 }, 'forest', 'tree', 0.3);
  check('a wood in Greece is a Mediterranean tree', vale && vale.realms.includes('palearctic') && vale.zones.includes('warm'), vale && vale.name);
  check('a wood in Australia is an Australian tree', sydney && sydney.realms.includes('australasia'), sydney && sydney.name);
  check('a wood in Norway is a northern tree', oslo && oslo.zones.includes('boreal'), oslo && oslo.name);
  check('the same spot always picks the same plant', FL.pick({ lat: 38.585, lon: 21.37 }, 'scrub', 'shrub', 0.71).id === FL.pick({ lat: 38.585, lon: 21.37 }, 'scrub', 'shrub', 0.71).id);
  const high = FL.zoneAt(38.585, 2000);
  check('high ground counts colder', high !== 'warm', high);
}
{ // a species may wear a grown model (tools/plants): it must be one we have, on disk, with every level in it
  const S = D.raw.components.world.flora.sculpted, ix = JSON.parse(readFileSync(join(ROOT, 'docs/world/models/plants/index.json'), 'utf8'));
  const worn = [...new Set(F.species.map((sp) => sp.model).filter(Boolean))], ids = Object.keys(S.models);
  check('every grown model a plant names is one we have', worn.every((id) => ids.includes(id)), worn.filter((id) => !ids.includes(id)).join(', '));
  const names = (id) => { try { const b = readFileSync(join(ROOT, `docs/world/models/plants/${id}.glb`)); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()).nodes.map((n) => n.name || ''); } catch { return []; } };
  const bad = ids.filter((id) => !ix[id] && !(ix.plants || {})[id] || !['near', 'mid', ...(S.models[id].crop ? [] : ['far'])].every((l) => names(id).some((n) => n.split('.')[1] === l)));
  check('every grown model is built, near, mid and far', !bad.length, bad.join(', '));
  /* the memory its pictures take, read off the files themselves, and added up for the plants of every part of the Earth */
  const weigh = (file) => { const b = readFileSync(join(ROOT, `docs/world/models/plants/${file}.glb`)), n = b.readUInt32LE(12), J = JSON.parse(b.subarray(20, 20 + n).toString()); return J.images.reduce((m, im) => { const at = 28 + n + (J.bufferViews[im.bufferView].byteOffset || 0); return m + (b.readUInt32BE(at + 16) * b.readUInt32BE(at + 20) * (b[at + 25] === 0 ? 1 : 2) * 4) / 3 / 1048576; /* the byte says grey (bark: one channel) or colour (a cut-out: two) */ }, 0); };
  const off = ids.filter((id) => !Array.isArray(S.models[id].mb) || ['', '-s'].some((f, k) => { try { return Math.abs(weigh(id + f) - S.models[id].mb[k]) > 0.011; } catch { return true; } }));
  check('every grown model says what its two files take in memory, and says it right', !off.length, off.join(', '));
  { // a crop's bed (components.json townLife.field.crops): its model has every stage the bed asks for, near and mid
    const crops = Object.entries(D.raw.components.townLife.field.crops).filter(([k]) => !k.startsWith('$')), sown = [...new Set(JSON.stringify(D.raw.recipes).match(/"cropStage": ?"[a-z]+"/g) || [])].map((m) => m.split('"')[3]);
    const lacks = crops.filter(([, c]) => !(S.models[c.model] || {}).crop || [0, 1, 2, ...(c.kinds || []).map((k) => k.stage)].some((st) => ['near', 'mid'].some((l) => !names(c.model).includes(`${st}.${l}.leaf`)))).map(([k]) => k);
    check('every crop grows from its own model, seedling to ripe', !lacks.length && sown.every((c) => crops.some(([k]) => k === c)), [...lacks, ...sown].join(', '));
  }
  const most = {};
  for (let lat = -55; lat <= 75; lat += 5) for (let lon = -180; lon < 180; lon += 10) {
    const many = {};
    for (const heightM of [0, 800, 1600, 2400]) for (const c of D.raw.ground.covers) for (const kind of ['tree', 'shrub', 'weed']) for (const wild of [false, true]) for (const sp of FL.candidates({ lat, lon, heightM }, c.id, kind, wild)) if (sp.model) many[sp.model] = (many[sp.model] || 0) + 1;
    for (const level of Object.keys(S.pictures).filter((k) => !k.startsWith('$'))) { FF.arrive(`${lat}|${lon}|${level}`); FF.breathe(null, level); const wild = FF.choose(many, level); for (const id of ids) if (S.models[id].crop) FF.till(id); const mb = wild + ids.filter((id) => S.models[id].crop).reduce((m, id) => m + S.models[id].mb[S.pictures[level].small || S.pictures[level].cropsMB < 6.6 ? 1 : 0], 0); if (!most[level] || mb > most[level].mb) most[level] = { mb, lat, lon, n: Object.keys(many).length }; }
  }
  check('the pictures of all the plants of any place, from the shore to the snow, stay inside the room for them', Object.entries(most).every(([l, m]) => m.mb <= S.pictures[l].limitMB), Object.entries(most).map(([l, m]) => `${l} ${m.mb.toFixed(1)} of ${S.pictures[l].limitMB} MB (${m.n} models)`).join(', '));
}

{ // every plant can be BUILT in the page, never downloaded: each form, full and far, inside its own height and a phone's budget
  const src = readFileSync(join(ROOT, 'docs/world/vendor/three.min.js'), 'utf8'), m = { exports: {} };
  new Function('exports', 'module', 'define', src)(m.exports, m, undefined);
  const THREE = m.exports, K = D.raw.components.world.flora, leafKinds = new Set(K.leafKinds);
  const forms = Object.keys(K.forms).filter((k) => !k.startsWith('$'));
  check('every form says how it grows and what its leaves are', forms.every((id) => ['limbs', 'whorls', 'fronds', 'blades', 'cactus'].includes(K.forms[id].build) && leafKinds.has(K.forms[id].leaf)), forms.filter((id) => !leafKinds.has(K.forms[id].leaf)).join(', '));
  check('a plant that names its own leaves names a kind of leaf', F.species.every((sp) => !(sp.leaf && sp.leaf.kind) || leafKinds.has(sp.leaf.kind)));
  check('every form is used by a plant', forms.every((id) => F.species.some((sp) => sp.form === id)), forms.filter((id) => !F.species.some((sp) => sp.form === id)).join(', '));
  const tris = (g) => (g ? g.attributes.position.count / 3 : 0), BUDGET = { full: 2600, lite: 450 };
  const report = [], wrong = [];
  for (const id of forms) for (const lite of [false, true]) {
    let most = 0;
    for (let v = 0; v < Math.max(...Object.values(K.lod).filter((x) => x && x.variants).map((x) => x.variants)); v++) {
      const f = FL.buildForm(THREE, id, v + 1, lite), n = ['wood', 'mass', 'cards', 'bloom'].reduce((a, k) => a + tris(f[k]), 0);
      most = Math.max(most, n);
      for (const k of ['wood', 'mass', 'cards', 'bloom']) if (f[k]) {
        const p = f[k].attributes.position.array;
        for (let i = 0; i < p.length; i += 3) if (!Number.isFinite(p[i] + p[i + 1] + p[i + 2]) || p[i + 1] < -0.05 || p[i + 1] > 1.3 || Math.hypot(p[i], p[i + 2]) > 0.9) { wrong.push(`${id}${lite ? ' far' : ''} ${k}`); break; }
      }
      if (!f.mass && !f.cards) wrong.push(`${id} has no leaves`);
      if (lite && f.cards) wrong.push(`${id} far has leaf cards`);
    }
    report.push(`${id}${lite ? ' far' : ''} ${most}`);
    if (most > BUDGET[lite ? 'lite' : 'full']) wrong.push(`${id}${lite ? ' far' : ''} ${most} triangles`);
  }
  check(`every form builds inside its height and width, near under ${BUDGET.full} triangles and far under ${BUDGET.lite}`, !wrong.length, wrong.join(', ') || report.join(', '));
  const sydney = { lat: -33.9, lon: 151.2 }, wildWeeds = new Set(Array.from({ length: 40 }, (_, k) => FL.pick(sydney, 'meadow', 'weed', k / 40, true)).filter(Boolean).map((sp) => sp.id));
  const townWeeds = new Set(Array.from({ length: 40 }, (_, k) => FL.pick(sydney, 'meadow', 'weed', k / 40)).filter(Boolean).map((sp) => sp.id));
  check('wild ground in Australia grows its own weeds, a town there farming\'s too', [...wildWeeds].every((id) => !(F.species.find((sp) => sp.id === id).introduced || []).includes('australasia')) && [...townWeeds].some((id) => (F.species.find((sp) => sp.id === id).introduced || []).includes('australasia')), `wild: ${[...wildWeeds].join(' ')}; town: ${[...townWeeds].join(' ')}`);
}
{ // real seasons by latitude (GOOD-TO-GREAT 8.3): looks only, read off the round and the place
  const S = D.raw.components.world.flora.seasons, ids = S.list.map((x) => x.id), ROUNDS = D.rules.victory.gameLengthRounds;
  const at = (round, lat) => (FL.seasonOf(round, lat) || {}).id;
  check('round 1 is spring in the north, autumn in the south', at(1, 38.6) === 'spring' && at(1, -33.9) === 'autumn', `${at(1, 38.6)} / ${at(1, -33.9)}`);
  check('the south is always the north\'s season two on', Array.from({ length: ROUNDS }, (_, r) => r + 1).every((r) => ids.indexOf(at(r, -40)) === (ids.indexOf(at(r, 40)) + 2) % ids.length));
  check('a place with no latitude reads as the north', at(1) === at(1, 40) && at(ROUNDS, null) === at(ROUNDS, 40));
  check('the tropics turn every one of the four into one of their own', ids.every((id) => S.tropics.list.some((x) => x.id === S.tropics.from[id])), JSON.stringify(S.tropics.from));
  check('the tropics have their own seasons, the temperate do not', S.tropics.list.some((x) => x.id === at(1, 10)) && ids.includes(at(1, 30)), `${at(1, 10)} / ${at(1, 30)}`);
  check('north and south of the equator the rains come half a year apart', at(ROUNDS / 2, 10) !== at(ROUNDS / 2, -10), `${at(ROUNDS / 2, 10)} / ${at(ROUNDS / 2, -10)}`);
  const kinds = new Set(D.raw.ground.covers.map((c) => c.grows).filter(Boolean)), all = [...S.list, ...S.tropics.list];
  check('every season says how it tints every kind of ground that grows', all.every((x) => x.ground && [...kinds].every((k) => x.ground[k])), [...kinds].join(', '));
  const inks = Object.keys(D.raw.palette.inks || {});
  check('every season ink is in the palette', all.every((x) => ['deciduous', 'evergreen', 'weed'].concat([...kinds].map((k) => 'g:' + k)).every((part) => { const r = part.startsWith('g:') ? x.ground[part.slice(2)] : x[part]; return !r || !r.toward || inks.includes(r.toward); })));
  const autumn = FL.groundTints(FL.seasonOf(1, -33.9), D.raw.ground.covers), meadow = D.raw.ground.covers.findIndex((c) => c.id === 'meadow'), water = D.raw.ground.covers.findIndex((c) => c.id === 'water');
  check('the season tints the meadow and leaves the water alone', !!autumn[meadow] && autumn[water] === null);
}

console.log(failed ? `\n${failed} flora check(s) failed` : '\nall flora checks pass');
process.exit(failed ? 1 : 0);
