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
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js']) {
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
  check('a toll is charged on each token', TE.tollFor(t, 'vale', { grain: 2 }) === 2 * card('new-tolls').effects[0].value);
  check('and is not charged at the other end', TE.tollFor(t, 'harbour', { grain: 2 }) === 0);
  for (let k = 0; k < 3; k++) TE.ageHolds(t);
  check('and ends after its rounds', TE.tollFor(t, 'vale', { grain: 2 }) === 0);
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
  TE.offer(t, card('migrants'), 0, ctxFor(t));
  const u0 = town.unrest;
  TE.lapseChoices(t);
  check('a lapsed offer is a pass, cost and all (Migrants turned away)', town.unrest === u0 + 1);
  TE.offer(t, card('smuggling-ring'), 0, ctxFor(t));
  const first = t.choices[0].id;
  TE.choose(t, 0, first, 2, bad);
  check('an offer passed goes round the table (Law 10.2.6)', t.choices.length === 1 && t.choices[0].seat === 1);
  TE.choose(t, 1, t.choices[0].id, 2, bad);
  check('and stops when everyone has passed', t.choices.length === 0);
}
{ // targeted cards on one town
  const t = fresh(); const town = t.seats[0].town;
  town.stock = { 'arcane-herb': 3 }; const w = town.workers;
  TE.resolve(t, card('curdled-brew'), ctxFor(t));
  check('curdled brew empties the herbs', !town.stock['arcane-herb']);
  TE.resolve(t, card('press-gang'), ctxFor(t));
  check('press gang takes workers and adds unrest', town.workers === Math.max(1, w - 2) && town.unrest >= 1, `${w}->${town.workers}`);
  /* P-34 (amends Law 7.1.1): the bed the gang emptied fills again, one a round, in a fed town. */
  const after = town.workers;
  town.stock = { grain: 30 }; E.feedingPhase(town); E.closeRound(town);
  check('a fed town fills one empty bed at the end of the round (P-34)', town.workers === Math.min(after + D.rules.population.refillPerRound, E.bedsOf(town)), `${after}->${town.workers} of ${E.bedsOf(town)} beds`);
  town.stock = {}; const w2 = town.workers; E.feedingPhase(town); E.closeRound(town);
  check('a hungry town fills none', town.workers === w2);
}

{ // R-76: a toll card turned while the trader is on the road is paid on the way in, out of the pack
  const t = fresh();
  trader(t, 0, 'porter', { grain: 2 }, 3);
  t.seats[0].town.trader.legsLeft = 1;
  TE.resolve(t, card('new-tolls'), ctxFor(t, { hit: [1], reach: ['harbour'] }));
  T.callTime(t);
  const tr = t.seats[0].town.trader, owed = 2 * card('new-tolls').effects[0].value;
  check('entering a tolled place pays the toll out of the pack', tr && tr.at === 'harbour' && tr.pack.coin === 0, JSON.stringify(tr && tr.pack));
  check('and what the pack could not pay was owed and settled at Feeding', t.seats[0].town.log.some((l) => /Toll owed at a gate: paid/.test(l.text) && l.text.includes(`of ${owed - 3}`)));
}
{ // R-78: moon blossom is a night-leg job, and the twin plays none
  const t = fresh();
  const job = E.jobs(t.seats[0].town).find((j) => j.recipe.id === 'pick-moon-blossom');
  check('moon blossom is refused in the day', !job.runnable && job.blockers.some((b) => /night leg/.test(b)));
}
{ // a place's ground: the harbour fells no timber and quarries no stone
  const t = fresh();
  const jobs = E.jobs(t.seats[1].town), vale = E.jobs(t.seats[0].town);
  const blocked = (js, id) => js.find((j) => j.recipe.id === id).blockers.some((b) => /needs/.test(b));
  check('the harbour has no forest to fell', blocked(jobs, 'fell-timber') && !blocked(vale, 'fell-timber'));
  check('and no hill to quarry', blocked(jobs, 'gather-stone'));
}
{ // strike halves the labour roll of a town with unrest, and only that
  const t = fresh(); const town = t.seats[0].town;
  town.unrest = 0; TE.resolve(t, card('strike'), ctxFor(t));
  check('no unrest, no strike', !town.modifiers.some((m) => m.mult));
  town.unrest = 1; TE.resolve(t, card('strike'), ctxFor(t));
  const roll = () => { E.labourRoll(town); return town.effort; };
  const dice = town.dice;
  const got = roll();
  check('a strike halves the hours, the odd one lost', got === Math.floor(town.dice.reduce((n, d) => n + d.value, 0) / 2), `${got}`);
  check('for one round', !town.modifiers.some((m) => m.mult));
}
{ // mine collapse stops the mine's jobs and is gone after its rounds
  const t = fresh(); const town = t.seats[0].town;
  TE.resolve(t, card('mine-collapse'), ctxFor(t));
  check('no mine, no collapse', !(town.halted || []).length);
  town.buildings.push({ uid: 99, id: 'mine' }); const w = town.workers;
  TE.resolve(t, card('mine-collapse'), ctxFor(t));
  const mining = E.jobs(town).filter((j) => (j.recipe.site || {}).building === 'mine');
  check('a collapsed mine runs no job', mining.length && mining.every((j) => j.blockers.some((b) => /stopped/.test(b))));
  check('and a worker is lost', town.workers === Math.max(1, w - 1));
  E.closeRound(town); E.closeRound(town);
  check('and it runs again after two rounds', !(town.halted || []).length);
}
{ // warehouse heist: half of what the warehouse holds, cheapest first, and a watchtower stops it once
  const t = fresh(); const town = t.seats[0].town;
  town.buildings.push({ uid: 98, id: 'warehouse' });
  town.stock = { stone: 200, grain: 30 };
  const kg0 = E.usedKg(town);
  TE.resolve(t, card('warehouse-heist'), ctxFor(t));
  check('a heist takes from a full warehouse', E.usedKg(town) < kg0, `${kg0} -> ${E.usedKg(town)} kg`);
  town.buildings.push({ uid: 97, id: 'watchtower' });
  const kg1 = E.usedKg(town);
  TE.resolve(t, card('warehouse-heist'), ctxFor(t));
  check('a watchtower cancels the next one', E.usedKg(town) === kg1 && town.watchtowerSpent);
}
{ // raiders: the leader's town defends on its soldiers; a lost defence costs a quarter
  let lost = 0, held = 0;
  for (let seed = 1; seed <= 40; seed++) {
    const t = T.newTable({ seed, seats: [{ peopleId: 'human', place: 'vale' }, { peopleId: 'human', place: 'harbour' }] });
    const town = t.seats[0].town; town.stock = { grain: 20 }; town.coin = 40;
    TE.resolve(t, card('raiders'), ctxFor(t, { leader: () => 0 }));
    if (town.stock.grain === 15 && town.coin === 30) lost++; else if (town.stock.grain === 20) held++;
  }
  check('raiders against no soldiers sometimes win and take a quarter', lost > 0 && lost + held === 40, `${lost} lost, ${held} held`);
}
{ // camp fever slows the drawer's own trader, and nobody else's
  const t = fresh();
  trader(t, 0, 'porter', { grain: 1 });
  TE.resolve(t, card('camp-fever'), ctxFor(t));
  check('camp fever slows that trader', TE.paceTonight(t, 'porter', route, 0) === 0.5 && TE.paceTonight(t, 'porter', route, 1) === 1);
}
{ // the prose offers: mead run sells at double; aerial post needs an airship; green man is an inn
  const t = fresh(); const town = t.seats[0].town;
  const bad = (tw, r, text) => { tw.log.push({ round: r, kind: 'bad', text }); return false; };
  town.stock = { mead: 2 }; town.coin = 100;
  TE.offer(t, card('mead-run'), 0, ctxFor(t));
  const id = t.choices[0].id;
  const c0 = town.coin, each = 2 * E.priceOf(town, 'mead').base;
  check('mead run sells mead at twice the board', TE.choose(t, 0, id, 1, bad) && !town.stock.mead && town.coin - c0 === 2 * each, `${town.coin - c0} for 2 at ${each}`);
  TE.offer(t, card('aerial-post'), 0, ctxFor(t));
  check('aerial post is refused without an airship', TE.choose(t, 0, t.choices[0].id, 1, bad) === false);
  TE.choose(t, 0, t.choices[0].id, 2, bad);
  t.choices = [];
  TE.offer(t, card('green-man'), 0, ctxFor(t));
  const c1 = town.coin;
  check('green man buys an inn for 70 coin', TE.choose(t, 0, t.choices[0].id, 1, bad) && E.ownedBuilding(town, 'inn') && town.coin === c1 - 70);
  town.stock = { 'mana-crystal': 1 };
  TE.offer(t, card('wandering-wizard'), 0, ctxFor(t));
  check('the wizard trades a crystal for two potions', TE.choose(t, 0, t.choices[0].id, 1, bad) && town.items.length === 2 && !town.stock['mana-crystal']);
}

console.log(failed ? `\n${failed} failed` : '\nall passed');
process.exit(failed ? 1 : 0);
