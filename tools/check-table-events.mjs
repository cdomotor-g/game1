#!/usr/bin/env node
/**
 * The event cards that touch the road and the markets, played one at a time on a
 * table set up for the purpose, and checked against what their own text says.
 * Nothing here is a game: it is the engine's side of step 3 (ROADMAP.md), the
 * part a playtest on a three-hex-kinds route cannot reach.
 *
 *   node tools/check-table-events.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/table.js']) {
  new Function('window', 'document', 'UI', 'Engine', 'GameData', 'Table', 'TableEvents', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`)
    .call(shim, shim, undefined, shim.UI, shim.Engine, shim.GameData, shim.Table, shim.TableEvents);
}
const { Engine: E, GameData: D, Table: T, TableEvents: TE } = shim;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const card = (id) => D.raw.events.cards.find((c) => c.id === id);
const ctxFor = (t, over = {}) => ({ drawerIndex: 0, hit: [0], reach: ['vale'], note: () => {}, gap: () => {}, ...over });
const fresh = () => T.newTable({ seed: 5, seats: [{ peopleId: 'human', place: 'vale' }, { peopleId: 'dwarf', place: 'harbour' }] });
const route = D.raw.places.routes[0];
const trader = (t, i, mode, stock, coin = 0) => { t.seats[i].town.trader = { mode, route: route.id, seat: i, from: 'vale', to: 'harbour', at: null, legsLeft: 2, plan: [[0, 1, 2], [3, 4, 5]], progress: 0, pack: { stock, coin }, packaging: [] }; };

{ // a mountain block stops what crosses mountain, and only where it is local
  const t = fresh();
  TE.resolve(t, card('dragon-sighting'), ctxFor(t, { hit: [0, 1], reach: ['vale', 'harbour'] }));
  check('mountain block does not stop a route with no mountain', TE.stoppedBy(t, 'porter', route) === null);
  const fen = { between: ['vale', 'harbour'], ground: ['G', 'M', 'G'] };
  check('mountain block stops a route with a mountain', TE.stoppedBy(t, 'porter', fen) !== null);
  TE.ageHolds(t); check('a two-round block lasts through the next round', t.holds.length === 1);
  TE.ageHolds(t); check('and is gone after it', t.holds.length === 0);
}
{ // storms block ships, not porters; cargo on a ship loses half
  const t = fresh();
  TE.resolve(t, card('storms'), ctxFor(t, { hit: [0, 1], reach: ['vale', 'harbour'] }));
  check('storms stop a ship', TE.stoppedBy(t, 'ship', route) !== null);
  check('storms let a porter go', TE.stoppedBy(t, 'porter', route) === null);
  trader(t, 0, 'ship', { grain: 4 });
  TE.resolve(t, card('storms'), ctxFor(t, { hit: [0, 1], reach: ['vale'] }));
  check('a ship at sea loses half its tokens', t.seats[0].town.trader.pack.stock.grain === 2, JSON.stringify(t.seats[0].town.trader.pack.stock));
}
{ // a robbery takes the dearest token first
  const t = fresh();
  trader(t, 0, 'porter', { grain: 2, spices: 1 });
  TE.resolve(t, card('caravan-robbery'), ctxFor(t));
  const left = t.seats[0].town.trader.pack.stock;
  check('caravan robbery takes one token, the dearest', !left.spices && left.grain === 2, JSON.stringify(left));
}
{ // a held trader does not move; a slowed one takes two nights
  const t = fresh();
  trader(t, 0, 'ship', { grain: 1 });
  TE.resolve(t, card('gale'), ctxFor(t, { hit: [0, 1], reach: ['vale', 'harbour'] }));
  check('a gale slows a ship by its own value', TE.paceTonight(t, 'ship', route) === card('gale').effects.find((f) => f.op === 'slow').value);
  check('and does not slow a porter', TE.paceTonight(t, 'porter', route) === 1);
}
{ // timed price shoves come back exactly
  const t = fresh();
  const m = t.markets.vale;
  const before = { ...m.bands };
  TE.resolve(t, card('iron-shortage'), ctxFor(t));   // the engine half is the table's; apply it as the table does
  E.applyEvent({ market: m }, card('iron-shortage'), { town: false, market: true });
  const metal = D.commodities.filter((c) => (c.tags || []).includes('metal'));
  check('iron shortage moves metal up', metal.some((c) => m.bands[c.id] > before[c.id]));
  for (let k = 0; k < 3; k++) E.ageMarket(m);
  check('and puts it back after its rounds', D.commodities.every((c) => m.bands[c.id] === before[c.id]));
}
{ // a toll on a place is paid on the cargo
  const t = fresh();
  TE.resolve(t, card('new-tolls'), ctxFor(t, { hit: [0], reach: ['vale'] }));
  check('a toll is charged on each token', TE.tollFor(t, route, { grain: 2 }) === 2 * card('new-tolls').effects[0].value);
  for (let k = 0; k < 3; k++) TE.ageHolds(t);
  check('and ends after its rounds', TE.tollFor(t, route, { grain: 2 }) === 0);
}
{ // a laid road costs the ground's multiple and pays its owner
  const t = fresh();
  const town = t.seats[0].town; town.stock.stone = 6; town.effort = 30; town.effortSpent = 0;
  const log = [];
  const bad = (tn, r, text) => { log.push(text); return false; };
  for (let h = 1; h <= 6; h++) TE.lay(t, 0, { route: route.id, hex: h }, bad, () => {});
  check('six hexes laid', TE.roadsOf(t, route.id).every((x) => x === 0), log.join(' / '));
  check('the cart now crosses faster', T.legsFor(route.id, 'cart', 'vale', TE.roadsOf(t, route.id)) < T.legsFor(route.id, 'cart', 'vale'));
  trader(t, 1, 'cart', { grain: 1 }, 20);
  const before = town.coin;
  const out = TE.legToll(t, t.seats[1].town.trader, [0, 1, 2]);
  check('another seat pays the owner for a leg', town.coin - before === out[0].paid && out[0].paid > 0, JSON.stringify(out));
}

{ // an offer is a pending choice; answered once, and lapses if not
  const t = fresh();
  t.phase = 'actions'; t.seats.forEach((x) => { x.done = false; });
  const bad = (town, r, text) => { town.log.push({ round: r, kind: 'bad', text }); return false; };
  const town = t.seats[0].town; town.coin = 100; town.stock = { grain: 8 };
  TE.offer(t, card('mercenaries-for-hire'), 0, ctxFor(t));
  check('an offer card waits for a choice', t.choices.length === 1);
  check('a wrong choice number is refused', TE.choose(t, 0, 1, 9, bad) === false && t.choices.length === 1);
  check('hiring pays its coin and seats the soldiers', TE.choose(t, 0, 1, 1, bad) === true && town.coin === 50 && town.soldiers.length === 1 && t.choices.length === 0);
  TE.offer(t, card('smuggling-ring'), 0, ctxFor(t));
  const before = town.coin, u = town.unrest;
  TE.choose(t, 0, 2, 1, bad);
  check('the smuggling deal sells at 150% and adds one unrest', town.coin > before && town.unrest === u + 1 && !(town.stock.grain > 2), `coin ${before}->${town.coin}`);
  TE.offer(t, card('master-craftsman'), 0, ctxFor(t));
  town.coin = 10;
  check('an offer you cannot pay for is refused', TE.choose(t, 0, 3, 1, bad) === false && t.choices.length === 1);
  check('an unanswered choice lapses', TE.lapseChoices(t).length === 1 && t.choices.length === 0);
}
{ // targeted cards on one town
  const t = fresh(); const town = t.seats[0].town;
  town.stock = { 'arcane-herb': 3 }; const w = town.workers;
  TE.resolve(t, card('curdled-brew'), ctxFor(t));
  check('curdled brew empties the herbs', !town.stock['arcane-herb']);
  TE.resolve(t, card('press-gang'), ctxFor(t));
  check('press gang takes workers and adds unrest', town.workers === Math.max(1, w - 2) && town.unrest >= 1, `${w}->${town.workers}`);
}

console.log(failed ? `\n${failed} failed` : '\nall passed');
process.exit(failed ? 1 : 0);
