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
  TE.ageHolds(t); check('a two-round block lasts through the next round', t.holds.filter((h) => h.from === 'dragon-sighting').length === 1);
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
  TE.choose(t, 0, 2, 1, bad, 'grain:6');
  check('the smuggling deal sells what you name at 150% and adds one unrest (R-107)', town.coin > before && town.unrest === u + 1 && town.stock.grain === 2, `coin ${before}->${town.coin}`);
  town.stock = { grain: 8, 'arcane-herb': 3 };
  TE.offer(t, card('smuggling-ring'), 0, ctxFor(t));
  TE.choose(t, 0, t.choices[t.choices.length - 1].id, 1, bad);
  check('told nothing, the smugglers take goods the town does not eat', town.stock.grain === 8 && !town.stock['arcane-herb']);
  town.stock = { grain: 8 };
  TE.offer(t, card('master-craftsman'), 0, ctxFor(t));
  town.coin = 10;
  check('an offer you cannot pay for is refused', TE.choose(t, 0, 3, 1, bad) === false && t.choices.length === 1);
  check('an unanswered choice lapses', TE.lapseChoices(t).length === 1 && t.choices.length === 0);
  TE.offer(t, card('migrants'), 0, ctxFor(t));
  const u0 = town.unrest, w0 = town.workers;
  town.workers = Math.max(0, E.bedsOf(town) - 2); /* two empty beds: they could have come in */
  TE.lapseChoices(t);
  check('a lapsed offer is a pass, cost and all (Migrants turned away)', town.unrest === u0 + 1);
  /* R-93 (Q1.2): a town with no empty bed turns them away at no cost */
  TE.offer(t, card('migrants'), 0, ctxFor(t));
  town.workers = E.bedsOf(town);
  const u1 = town.unrest;
  TE.lapseChoices(t);
  check('a full town turns Migrants away at no cost', town.unrest === u1);
  town.workers = w0;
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
  check('aerial post is discarded unasked when nobody has an airship (R-107)', t.choices.length === 0 && town.log.some((l) => /nobody has an airship/.test(l.text)));
  t.seats[1].town.vehicles = ['airship'];
  TE.offer(t, card('aerial-post'), 0, ctxFor(t));
  check('with an airship at the table it is asked, and refused to a town without one', t.choices.length === 1 && TE.choose(t, 0, t.choices[0].id, 1, bad) === false);
  TE.choose(t, 0, t.choices[0].id, 2, bad);
  t.choices = [];
  TE.offer(t, card('green-man'), 0, ctxFor(t));
  const c1 = town.coin;
  check('green man buys an inn for 70 coin', TE.choose(t, 0, t.choices[0].id, 1, bad) && E.ownedBuilding(town, 'inn') && town.coin === c1 - 70);
  town.stock = { 'mana-crystal': 1 };
  TE.offer(t, card('wandering-wizard'), 0, ctxFor(t));
  check('the wizard trades a crystal for two potions', TE.choose(t, 0, t.choices[0].id, 1, bad) && town.items.length === 2 && !town.stock['mana-crystal']);
}

/* ---- the last twenty: disasters, sickness and monsters (ROADMAP step 3) */
const hitAll = (t) => ctxFor(t, { hit: [0, 1], reach: ['vale', 'harbour'] });
const sow = (town, n = 1) => { for (let k = 0; k < n; k++) town.pending.push({ kind: 'crop', crop: 'grain', roundsLeft: 2, label: 'Grain growing' }); };
const crops = (town) => town.pending.filter((p) => p.kind === 'crop');
{ // drought: crops at half, water gone; a town with fresh water or a well is spared what the card says
  const t = fresh(); const [a, b] = t.seats.map((s) => s.town);
  a.terrain = ['grassland']; a.waters = []; b.terrain = ['grassland', 'marsh'];
  sow(a); sow(b); a.stock.water = 3; b.stock.water = 3;
  TE.resolve(t, card('drought'), hitAll(t));
  check('drought halves a dry town\'s crop', crops(a)[0].yieldMult === 0.5);
  check('and takes its water', a.stock.water === 1);
  check('a town on a marsh is unaffected', crops(b)[0].yieldMult === undefined && b.stock.water === 3);
  a.buildings.push({ uid: 91, id: 'well' }); a.stock.water = 3;
  TE.resolve(t, card('drought'), hitAll(t));
  check('a town with a well keeps its water', a.stock.water === 3);
}
{ // a halved crop harvests half of what the same harvest gives without it
  const reap = (mult) => {
    const t = fresh(); const town = t.seats[0].town;
    town.buildings.push({ uid: 92, id: 'farm' }); town.tools.push({ uid: 93, id: 'scythe', size: 'small', wear: 0, max: 14 });
    town.pending = [{ kind: 'crop', crop: 'grain', roundsLeft: 0, label: 'Grain growing', ...(mult ? { yieldMult: mult } : {}) }];
    town.effort = 40; town.effortSpent = 0;
    const before = town.stock.grain || 0;
    E.runJob(town, D.recipes.find((r) => r.site && r.site.ripeCrop === 'grain').id);
    return (town.stock.grain || 0) - before;
  };
  const half = reap(0.5), full = reap();
  check('a drought crop harvests at half', half === Math.max(1, Math.floor(full / 2)), `${half} of ${full}`);
}
{ // flood and boar
  const t = fresh(); const [a, b] = t.seats.map((s) => s.town);
  a.pending = []; b.pending = []; sow(a, 2); sow(b, 1);
  const clay = a.stock.clay || 0;
  TE.resolve(t, card('flood'), ctxFor(t));
  check('flood takes every crop in the region, and only there', crops(a).length === 0 && crops(b).length === 1);
  check('and leaves silt', a.stock.clay === clay + 3);
  sow(a, 2);
  TE.resolve(t, card('boar-in-the-fields'), hitAll(t));
  check('the boar tramples one crop in the region', crops(a).length + crops(b).length === 2);
  const c = t.choices.find((x) => x.card === 'boar-in-the-fields');
  const bad = (tw, r, text) => { tw.log.push({ round: r, kind: 'bad', text }); return false; };
  a.effort = 10; a.effortSpent = 0; const meat = a.stock.meat || 0;
  check('hunting it gives meat for 3 hours', TE.choose(t, c.seat, c.id, 1, bad) && a.stock.meat === meat + 3 && E.remainingEffort(a) === 7);
}
{ // earthquake and gale: a damaged building is a site until it is repaired
  const t = fresh(); const town = t.seats[0].town;
  town.buildings.push({ uid: 94, id: 'mine' }, { uid: 95, id: 'smelter' });
  TE.resolve(t, card('earthquake'), ctxFor(t));
  check('earthquake stops the mine and the masonry', !E.ownedBuilding(town, 'mine') && !E.ownedBuilding(town, 'smelter') && town.sites.filter((x) => x.repair).length >= 2);
  const site = town.sites.find((x) => x.id === 'mine');
  check('with half the track still to build', site.points === site.need - Math.ceil(site.need * 0.5));
  check('timber buildings stand', E.ownedBuilding(town, 'hut'));
  site.points = site.need; const beds = E.bedsOf(town);
  E.productionTick(town);
  check('worked back up, it is repaired and adds no beds', E.ownedBuilding(town, 'mine') && E.bedsOf(town) === beds);
  check('timber is timber and masonry masonry', TE.fabricOf('hut') === 'timber' && TE.fabricOf('smelter') === 'masonry');
}
{ // wildfire: timber buildings burn on the card's die
  const t = fresh(); const town = t.seats[0].town;
  town.waters = []; town.stock.logs = 6;
  for (let k = 0; k < 12; k++) town.buildings.push({ uid: 200 + k, id: 'farm' });
  TE.resolve(t, card('wildfire'), ctxFor(t));
  const left = town.buildings.filter((b) => b.id === 'farm').length;
  check('wildfire burns some timber buildings and not others', left > 0 && left < 12, `${left} of 12 farms stand`);
  check('and takes 4 logs', town.stock.logs === 2);
  check('every farm that burnt stands as a ruin to repair (R-102)', town.sites.filter((x) => x.ruin && x.id === 'farm').length === 12 - left);
}
{ // the town hall never burns, a crop burns with its farm, a ruin rebuilt scores nothing (R-101, R-102)
  const t = fresh(); const town = t.seats[0].town;
  town.waters = []; town.terrain = town.terrain.filter((x) => x !== 'marsh');
  town.buildings = [{ uid: 1, id: 'town-hall' }, { uid: 2, id: 'farm' }];
  town.pending.push({ kind: 'crop', crop: 'grain', roundsLeft: 0, label: 'grain growing' });
  let burnt = false;
  for (let n = 0; n < 40 && !burnt; n++) { TE.resolve(t, card('wildfire'), ctxFor(t)); burnt = !E.ownedBuilding(town, 'farm'); }
  check('the town hall is spared', E.ownedBuilding(town, 'town-hall'));
  check('the crop burns with the farm', burnt && !town.pending.some((p) => p.kind === 'crop'));
  const ruin = town.sites.find((x) => x.ruin);
  const pts = E.score(town).total;
  ruin.points = ruin.need;
  E.productionTick(town);
  check('a ruin worked full stands again and scores nothing', E.ownedBuilding(town, 'farm') && E.score(town).total === pts);
}
{ // the tithe takes a stack the town does not eat (R-98)
  const t = fresh(); const town = t.seats[0].town;
  const bad = () => false;
  town.stock = { grain: 9, logs: 2 };
  TE.resolve(t, card('dragons-tithe'), ctxFor(t));
  TE.choose(t, 0, t.choices.find((c) => c.card === 'dragons-tithe').id, 1, bad);
  check('the tithe takes the logs and leaves the grain', town.stock.grain === 9 && !town.stock.logs);
}
{ // one deck of copies, turned from the top and reshuffled (Law 10.1.1, 10.1.2, R-100)
  const t = fresh();
  const seen = {};
  const total = D.raw.events.deck.totalCards;
  t.events = null;
  for (let n = 0; n < total; n++) { const c = E.drawCard(t); seen[c.id] = (seen[c.id] || 0) + 1; }
  check('a pass through the deck turns every card as many times as it has copies', D.raw.events.cards.every((c) => seen[c.id] === (c.copies || 1)));
  check('and the deck runs out into the discards, which are shuffled back', t.events.deck.length === 0 && E.drawCard(t) && t.events.deck.length === total - 1);
}
{ // three towns at one place: a local card hits only the drawer's town (Law 10.2.4, R-99)
  const t = T.newTable({ seed: 9, seats: [0, 1, 2].map((k) => ({ peopleId: 'human', name: `S${k}`, place: 'vale' })) });
  t.events.deck.push('flood', 'flood', 'flood');
  for (let k = 0; k < 3; k++) T.pass(t, k);
  const hits = t.seats.map((s) => s.town.log.filter((l) => l.round === t.round && /^Event.*Flood/.test(l.text)).length);
  check('each town at a shared place takes its own flood, once', hits.every((n) => n === 1), hits.join(','));
}
{ // wolf pack: sheep from pastures, a lair by the road; soldiers kill it
  const t = fresh(); const town = t.seats[0].town;
  town.buildings.push({ uid: 96, id: 'pasture' }); town.stock.sheep = 5;
  TE.resolve(t, card('wolf-pack'), ctxFor(t));
  check('wolves take 2 sheep a pasture', town.stock.sheep === 3);
  check('and lair on the road beside the place', (t.lairs || []).some((l) => l.name === 'wolves' && l.hex === 0 && l.place === 'vale'));
  town.soldiers = [{ n: 6, rounds: 3 }];
  for (let k = 0; k < 6 && t.lairs.length; k++) TE.dawn(t);
  check('soldiers at the place go out and kill the lair', !t.lairs.some((l) => l.name === 'wolves'));
}
{ // a lair attacks a trader who ends a leg on its hex
  const t = fresh();
  trader(t, 0, 'porter', { grain: 8 }, 0);
  t.lairs = [{ name: 'wolves', strength: 6, route: route.id, hex: 2, place: null }];
  TE.discover(t, 0, t.seats[0].town.trader, 2);
  const tr = t.seats[0].town.trader;
  check('a lair falls on a trader on its hex and scatters cargo, or is cleared', (tr.pack.stock.grain || 0) === 6 || !t.lairs.length, JSON.stringify(tr.pack.stock));
}
{ // blood moon widens the monster band; the quiet season shrinks it
  const count = (id) => {
    const t = fresh(); t.holds = [];
    TE.resolve(t, card(id), ctxFor(t));
    let met = 0;
    for (let k = 0; k < 300; k++) { trader(t, 0, 'porter', { grain: 4 }); TE.discover(t, 0, t.seats[0].town.trader, 2); if ((t.seats[0].town.log.slice(-1)[0] || { text: '' }).text.startsWith('On the road: a')) met++; t.seats[0].town.log = []; }
    return met;
  };
  const moon = count('blood-moon'), quiet = count('quiet-season');
  check('a blood moon brings more monsters onto the road than a quiet season', moon > quiet, `${moon} against ${quiet} in 300 legs`);
}
{ // plague, marsh ague, grey pox; the potion and the infirmary
  const t = fresh(); const [a, b] = t.seats.map((s) => s.town);
  a.workers = 8; a.beds = 8; b.workers = 8; b.beds = 8; b.items = ['potion-healing'];
  TE.resolve(t, card('plague'), hitAll(t));
  check('plague takes a quarter of the workers', a.workers === 6);
  check('and steps the dice down', a.modifiers.some((m) => m.from === 'plague' && m.dieStep === -1));
  check('a Healing Draught spent ignores the card', b.workers === 8 && !b.items.length && !b.modifiers.some((m) => m.from === 'plague'));
  a.terrain = ['marsh']; b.terrain = ['marsh']; b.buildings.push({ uid: 97, id: 'infirmary' }); b.specialists.push('healer');
  TE.resolve(t, card('marsh-ague'), hitAll(t));
  check('marsh ague takes a worker from a marsh town', a.workers === 5);
  check('but not from one with an infirmary and a healer', b.workers === 8);
  TE.resolve(t, card('grey-pox'), hitAll(t));
  check('grey pox takes one from a town of 4 or more', a.workers === 4 && b.workers === 8);
}
{ // impure smelt: double wear today, brittle forging without coal
  const t = fresh(); const town = t.seats[0].town;
  TE.resolve(t, card('impure-smelt'), ctxFor(t));
  check('every tool wears double this round', E.wearFactor(town) === 2);
  town.round += 1;
  check('and only this round', E.wearFactor(town) === 1);
  town.round -= 1;
  town.buildings.push({ uid: 98, id: 'blacksmith' }); town.effort = 30; town.effortSpent = 0;
  const axe = D.byId.tool.get('axe'); for (const i of axe.craft.inputs) town.stock[i.commodity] = 20;
  delete town.stock.coal;
  E.craftTool(town, 'axe', 'small');
  const forged = town.tools[town.tools.length - 1];
  check('a tool forged without coal is brittle', forged.brittle === true);
  town.stock.coal = 1; E.craftTool(town, 'axe', 'small');
  check('a forge burning coal makes a sound one', !town.tools[town.tools.length - 1].brittle && !town.stock.coal);
}
{ // ley surge and ley drought
  const t = fresh(); const [a, b] = t.seats.map((s) => s.town);
  a.specialists.push('alchemist'); a.stock['mana-crystal'] = 0; b.stock['mana-crystal'] = 2;
  TE.resolve(t, card('ley-surge'), hitAll(t));
  check('ley surge gives a crystal to a town with an alchemist only', a.stock['mana-crystal'] === 1 && b.stock['mana-crystal'] === 2);
  TE.resolve(t, card('ley-drought'), hitAll(t));
  check('ley drought takes a crystal from every town', !a.stock['mana-crystal'] && b.stock['mana-crystal'] === 1);
  check('and no crystal is cut while it stands', E.jobs(a).find((j) => j.recipe.id === 'mine-mana-crystal').blockers.some((x) => /yields nothing/.test(x)));
}
{ // boom town: the largest town in the region, into its empty beds
  const t = fresh(); const town = t.seats[0].town;
  town.workers = 2; town.beds = 5;
  TE.resolve(t, card('boom-town'), ctxFor(t));
  check('boom town brings 2 into empty beds at the end of the round', town.arriving === 2);
}
{ // the forced choices: border dispute, frame-breakers, the dragon's tithe
  const bad = (tw, r, text) => { tw.log.push({ round: r, kind: 'bad', text }); return false; };
  const t = fresh(); const [a, b] = t.seats.map((s) => s.town);
  t.choices = [];
  a.stock = { grain: 30, logs: 10 };
  TE.resolve(t, card('border-dispute'), hitAll(t));
  const bd = t.choices.find((c) => c.card === 'border-dispute');
  check('border dispute asks the drawer', bd && bd.seat === 0 && bd.forced);
  TE.choose(t, 0, bd.id, 1, bad);
  check('conceding loses a tenth of each stack', a.stock.grain === 27 && a.stock.logs === 9);
  a.unrest = 2; a.coin = 100; b.unrest = 0;
  TE.resolve(t, card('frame-breakers'), hitAll(t));
  const fb = t.choices.filter((c) => c.card === 'frame-breakers');
  check('the frame-breakers visit only a town with unrest', fb.length === 1 && fb[0].seat === 0);
  const tools = a.tools.length;
  TE.choose(t, 0, fb[0].id, 1, bad);
  check('settling the rate pays 10 an unrest, clears it and spares the tool', a.coin === 80 && a.unrest === 0 && a.tools.length === tools);
  a.stock = { gold: 2, gems: 1 }; b.stock = { grain: 9, wine: 3 };
  TE.resolve(t, card('dragons-tithe'), hitAll(t));
  const dt = t.choices.filter((c) => c.card === 'dragons-tithe');
  check('the tithe asks every player', dt.length === 2);
  TE.choose(t, 0, dt[0].id, 1, bad);
  check('paying hands over the cheapest of gold, gems or jewellery', a.stock.gold + (a.stock.gems || 0) === 2);
  TE.choose(t, 1, dt[1].id, 2, bad);
  check('refusing sends Vhalrik next round', (t.threats || []).some((x) => x.seat === 1 && x.round === t.round + 1));
  t.round += 1; const coin = b.coin; TE.dawn(t);
  check('and he comes at dawn', b.log.some((l) => /Vhalrik|Cinder/.test(l.text)) && !(t.threats || []).length);
  /* a forced choice left at nightfall takes the first branch the town can pay for */
  a.unrest = 3; a.coin = 5;
  TE.resolve(t, card('frame-breakers'), hitAll(t));
  TE.lapseChoices(t);
  check('a frame-breakers lapse with no coin breaks the tool', a.tools.length === tools - 1);
}
{ // the twenty are played: nothing is left to the players but what a gap names
  const t = fresh();
  const applied = (fx) => (fx.type === 'effort' && (fx.target === 'all-workers' || fx.target === 'workers-on-terrain')) ||
    (fx.type === 'crop' && (fx.op === 'advance' || fx.op === 'pause')) || (fx.type === 'price' && fx.op === 'shift' && fx.family) ||
    (fx.type === 'commodity-loss' && fx.op === 'coin-per-building');
  const left = D.raw.events.cards.filter((c) => c.scope !== 'offer').filter((c) => {
    const done = TE.resolve(t, c, hitAll(t));
    return (c.effects || []).some((fx) => !applied(fx) && !done.includes(fx));
  }).map((c) => c.id);
  check('every region, global and targeted card is played by the table', !left.length, left.join(', '));
}

console.log(failed ? `\n${failed} failed` : '\nall passed');
process.exit(failed ? 1 : 0);
