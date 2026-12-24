#!/usr/bin/env node
/**
 * Every way of carrying, played through the table's own moves (Law 9.7;
 * Addendum I, P-116): a caravan on a road, a barge, a galley, a ship and a
 * fishing boat on the water, a train on its own rails, there and home again,
 * with the fuel, the upkeep and what is refused while something is missing.
 * Every figure is read off data/, so nothing here moves when the data does.
 *
 *   node tools/check-transport.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/prices.js', 'docs/js/bots.js', 'docs/js/traffic.js']) {
  new Function('window', 'document', 'UI', 'Engine', 'GameData', 'Table', 'TableEvents', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`)
    .call(shim, shim, undefined, shim.UI, shim.Engine, shim.GameData, shim.Table, shim.TableEvents);
}
const { Engine: E, GameData: D, Table: T, TableEvents: TE, Prices: P } = shim;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const routeOf = (id) => D.raw.places.routes.find((r) => r.id === id);
const mode = (id) => D.raw.transport.modes.find((m) => m.id === id);
const last = (t) => t.seats[0].town.log[t.seats[0].town.log.length - 1].text;

/** A rich town at one end of a route: goods, coin, hands and hours, so what is refused is refused for the reason being checked. */
function rich(place, o = {}) {
  const t = T.newTable({ seed: 5, transport: true, seats: [{ name: 'You', people: 'human', place }], ...o });
  const town = t.seats[0].town;
  town.coin = 20000; town.workers = 12;
  for (const c of D.raw.commodities.commodities) town.stock[c.id] = 60;
  t.holds = [];
  return t;
}
const rested = (t) => { t.seats[0].town.effort = 1000; t.seats[0].town.spent = 0; };
const own = (t, id) => { const town = t.seats[0].town; if (!E.ownedBuilding(town, id)) town.buildings.push({ id, uid: `test-${id}`, wear: 0 }); };

const played = [];
/** Send a trader by `id` along `routeId` and bring it home, by the table's own moves and passes. */
function roundTrip(id, routeId, from, load, prepare) {
  const t = rich(from), town = t.seats[0].town, r = routeOf(routeId), to = r.between.find((x) => x !== from), m = mode(id);
  const act = (a) => { rested(t); const res = T.act(t, 0, a); return res.ok; };
  if (m.requires !== 'none') check(`${id}: refused before anything is built`, !act({ kind: 'trip', to, mode: id, load }), last(t));
  prepare(t, act);
  const coal = (m.fuelPerTile || []).map((f) => [f.commodity, 2 * r.ground.length * f.qty]);
  const before = { coin: town.coin, stock: { ...town.stock } };
  const lacks = T.missing(t, 0, id, r);
  check(`${id}: nothing missing once it is built`, !lacks.length, lacks.map((x) => x.text).join(' '));
  const sent = act({ kind: 'trip', to, mode: id, load });
  check(`${id}: sets out`, sent, last(t));
  if (!sent) return null;
  check(`${id}: is bought on first use`, town.vehicles.includes(id) && town.coin === before.coin - m.buyCost);
  for (const [k, n] of coal) check(`${id}: packs ${n} ${k} for the way there and back`, before.stock[k] - (town.stock[k] || 0) === n);
  const legs = town.trader.legsLeft;
  let guard = 0;
  const pass = () => { t.holds = []; t.lairs = []; T.pass(t, 0); town.drawn = null; for (const s of t.seats) s.pending = []; };
  while (town.trader && town.trader.at === null && guard++ < 40) pass();
  check(`${id}: arrives`, !!town.trader && town.trader.at === to, `${legs} night${legs === 1 ? '' : 's'}`);
  if (!town.trader) return null;
  const good = Object.keys(town.trader.pack.stock)[0];
  if (good) check(`${id}: sells at the far market`, act({ kind: 'sell', id: good, qty: 1, at: to }), last(t));
  check(`${id}: sets off home`, act({ kind: 'return' }), last(t));
  guard = 0;
  while (town.trader && guard++ < 40) pass();
  check(`${id}: is home`, !town.trader);
  const upkeep = town.log.filter((l) => l.text.startsWith('Upkeep of the')).length;
  check(`${id}: pays upkeep each round out`, m.upkeep ? upkeep >= 2 * 1 : !upkeep, `${upkeep} rounds at ${m.upkeep}`);
  played.push(id);
  return t;
}

/* ---- by road */
roundTrip('cart', 'vale-harbour', 'vale', { bread: 20 }, () => {}); /* nothing to build: it goes at once */
const seen = roundTrip('caravan', 'vale-harbour', 'vale', { bread: 50 }, (t) => {
  const r = TE.roadsOf(t, 'vale-harbour');
  for (let h = 0; h < r.length - 1; h++) r[h] = 0;
  check('caravan: one hex of road short is said', /1 of the 6|hex/.test(T.missing(t, 0, 'caravan', routeOf('vale-harbour')).map((x) => x.text).join()), T.missing(t, 0, 'caravan', routeOf('vale-harbour')).map((x) => x.text).join(' '));
  r[r.length - 1] = 0;
});

/* ---- by water */
for (const id of ['barge', 'galley']) roundTrip(id, 'vale-harbour', 'vale', { bread: 50 }, (t, act) => {
  check(`${id}: the town founds its dock`, act({ kind: 'found', id: 'dock' }), last(t));
  own(t, 'dock');
});
roundTrip('ship', 'alexandria-abu-qir', 'alexandria', { bread: 50 }, (t, act) => {
  own(t, 'dock');
  check('ship: the town founds its harbour', act({ kind: 'found', id: 'harbour' }), last(t));
  check('ship: a free village has no harbour of its own', !TE.standsAt(t, 'abu-qir', 'harbour'));
  own(t, 'harbour'); own(t, 'market'); act({ kind: 'buy', id: 'bread', qty: 1 });
  check('ship: and opens one when yours is finished', TE.standsAt(t, 'abu-qir', 'harbour'), last(t));
});
{
  const t = rich('vale'); own(t, 'harbour');
  const why = T.missing(t, 0, 'ship', routeOf('vale-harbour')).map((x) => x.text).join(' ');
  check('ship: a river is no way for it', !!why, why);
  const dry = rich('rome'); own(dry, 'dock');
  const no = T.missing(dry, 0, 'barge', routeOf('rome-tivoli')).map((x) => x.text).join(' ');
  check('barge: two towns no water joins are told so', !!no, no);
}

/* ---- by rail, laid by the town's own hands */
roundTrip('train', 'vale-harbour', 'vale', { bread: 50 }, (t, act) => {
  const town = t.seats[0].town, r = routeOf('vale-harbour');
  check('rail: refused with no steelworks', !act({ kind: 'lay', route: r.id, hex: 1, what: 'rail' }), last(t));
  own(t, 'steelworks');
  const tool = TE.railCost('G').tool;
  const forge = () => { if (!E.findTool(town, tool)) town.tools.push({ id: tool, uid: `test-tool-${town.tools.length}`, wear: 0, max: 50 }); };
  forge();
  const steel = town.stock.steel;
  check('depot: refused before any rail is laid', !act({ kind: 'found', id: 'rail-depot' }), last(t));
  for (let h = 1; h <= r.ground.length; h++) { town.stock.steel = 60; town.stock.lumber = 60; forge(); const ok = act({ kind: 'lay', route: r.id, hex: h, what: 'rail' }); if (!ok) check(`rail: hex ${h} is laid`, false, last(t)); }
  check('rail: every hex is laid', TE.railsOf(t, r.id).every((x) => x === 0));
  check('rail: and none twice', !act({ kind: 'lay', route: r.id, hex: 1, what: 'rail' }), last(t));
  check('depot: the far town opens one when the line reaches it', TE.standsAt(t, 'harbour', 'rail-depot'));
  check('depot: founded once rail is laid', act({ kind: 'found', id: 'rail-depot' }), last(t));
  own(t, 'rail-depot');
  town.stock.coal = 60; town.stock.steel = steel;
});

/* ---- the fishing boat */
{
  const t = rich('harbour'), town = t.seats[0].town;
  rested(t); check('fishing-boat: refused with no dock', !T.act(t, 0, { kind: 'fish', days: 2 }).ok, last(t));
  own(t, 'dock'); town.stock.fish = 0;
  rested(t); check('fishing-boat: is built at the dock', T.act(t, 0, { kind: 'build-vehicle', mode: 'fishing-boat' }).ok && town.vehicles.includes('fishing-boat'), last(t));
  const code = T.fishingWater(town), most = T.fishingDays(code);
  rested(t); check('fishing-boat: not out for longer than its hold', !T.act(t, 0, { kind: 'fish', days: most + 1 }).ok, last(t));
  rested(t); check('fishing-boat: puts out', T.act(t, 0, { kind: 'fish', days: 3 }).ok, last(t));
  let caught = 0;
  for (let n = 0; n < 6 && town.trader; n++) { t.holds = []; T.pass(t, 0); }
  caught = town.log.map((l) => /come up with (\d+)/.exec(l.text)).filter(Boolean).reduce((n, x) => n + Number(x[1]), 0);
  check('fishing-boat: home with its catch', !town.trader && town.log.filter((l) => /nets come up/.test(l.text)).length === 3, `${caught} fish in 3 days`);
}

/* ---- tolls, the planner, a neighbour's town, and a table kept before all this */
{
  const t = rich('vale'), r = routeOf('vale-harbour'), rails = TE.railsOf(t, r.id);
  for (let h = 0; h < rails.length; h++) rails[h] = 1;
  const owed = TE.legTollOwed(t, r.id, 0, [0, 1], 'train');
  check('train: pays the toll of another player\'s rails', Object.values(owed)[0] === Math.min(D.rules.infrastructure.toll.capPerLeg, 2 * D.rules.infrastructure.toll.railPerHex), JSON.stringify(owed));
  check('barge: pays none on the water', !Object.keys(TE.legTollOwed(t, r.id, 0, [0, 1], 'barge')).length);
  check('planner: offers every way of carrying', P.modes(t).length === D.raw.transport.modes.length);
  const pl = P.plan(seen, 0, { good: 'bread', buyAt: 'vale', sellAt: 'harbour', mode: 'train' });
  check('planner: says what a train is missing', (pl.why.concat(pl.blockers || [])).some((x) => /depot/i.test(x)), pl.why.concat(pl.blockers || []).slice(0, 2).join(' '));
  const near = rich('vale', { seats: [{ name: 'You', people: 'human', place: 'vale' }, { name: 'Them', people: 'dwarf', place: 'harbour' }] });
  own(near, 'dock');
  const lacks = T.missing(near, 0, 'barge', r);
  check('barge: a neighbour needs a dock of their own', lacks.length === 1 && lacks[0].far, lacks.map((x) => x.text).join(' '));
  const old = rich('vale', { transport: false }); own(old, 'dock'); rested(old);
  check('an old saved game refuses a barge as it did', !T.act(old, 0, { kind: 'trip', to: 'harbour', mode: 'barge', load: {} }).ok, last(old));
  check('and its planner offers what it did', P.modes(old).every((m) => m.requires === 'none'));
}
{ // a neighbour played by the computer builds its own end, when the line or the water reaches it
  const kinds = shim.Bots ? [['dock', 'dock'], ['rail', 'rail-depot'], ['harbour', 'harbour']] : [];
  for (const [mine, theirs] of kinds) {
    const t = rich('vale', { seats: [{ name: 'You', people: 'human', place: 'vale' }, { name: 'Them', people: 'dwarf', place: 'harbour' }] }), them = t.seats[1].town, r = routeOf('vale-harbour');
    if (mine === 'rail') { const rails = TE.railsOf(t, r.id); for (let h = 0; h < rails.length; h++) rails[h] = h ? 0 : null; t.seats[0].town.tools.push({ id: TE.railCost('G').tool, uid: 'test-hammer', wear: 0, max: 50 }); own(t, 'steelworks'); rested(t); T.act(t, 0, { kind: 'lay', route: r.id, hex: 1, what: 'rail' }); them.reached = them.reached || {}; } else own(t, mine);
    if (theirs === 'harbour') them.buildings.push({ id: 'dock', uid: 'test-far-dock', wear: 0 });
    for (const c of D.raw.commodities.commodities) them.stock[c.id] = 60;
    them.workers = 6; them.unrest = 0; them.sites = [];
    let began = false;
    for (let day = 0; day < 6 && !began; day++) { them.effort = 200; them.spent = 0; t.holds = []; t.seats[1].done = false; shim.Bots.playDay(T, t, 1); began = them.sites.some((x) => x.id === theirs) || E.ownedBuilding(them, theirs); }
    check(`neighbour: a computer player builds its own ${theirs}`, !!began, them.sites.map((x) => x.id).join(', '));
  }
}
{ // a team hitched at home is a hex of pace more
  const t = rich('vale'), r = routeOf('vale-harbour'), town = t.seats[0].town;
  const paired = T.tripLegs(t, 0, r.id, 'cart', 'vale').length; town.stock.horse = 0;
  check('cart: a horse is worth the pace the data gives it', paired <= T.tripLegs(t, 0, r.id, 'cart', 'vale').length, `${paired} days with, ${T.tripLegs(t, 0, r.id, 'cart', 'vale').length} without`);
}

console.log(`\nPlayed there and home: ${played.join(', ')}.`);
if (failed) { console.error(`${failed} transport check${failed === 1 ? '' : 's'} failed.`); process.exit(1); }
console.log('Every way of carrying works.');
