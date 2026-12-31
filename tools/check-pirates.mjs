#!/usr/bin/env node
/**
 * Pirates at sea (Law 11.2.10; P-07, P-57, P-72, P-127; live), checked against
 * data/pirates.json and docs/js/pirates.js, and against a table without them:
 * the hail, each of the three answers, the answer nobody gave, the fight on the
 * deck to each of its endings, the ropes cut, a kept game replayed, and that a table set
 * without pirates plays exactly as it did before there were any.
 *
 *   node tools/check-pirates.mjs
 */
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
globalThis.window = globalThis;
for (const file of ['bundle', 'ui', 'framing', 'data', 'decks', 'engine', 'tableevents', 'clock', 'table', 'hero', 'battle', 'pirates', 'arcana', 'atlas', 'voyage', 'bots', 'worldgame']) (0, eval)(readFileSync(join(ROOT, 'docs', file === 'bundle' ? 'data' : 'js', `${file}.js`), 'utf8'));
const { Table: T, GameData: D, Pirates: Pi, Battles: B, Engine: E, WorldGame: W } = globalThis;
const P = D.raw.pirates;
let failed = 0;
const check = (name, ok, more = '') => { if (!ok) failed++; console.log(`${ok ? '  ok ' : 'FAIL '} ${name}${more && !ok ? ` - ${more}` : ''}`); };
const quiet = () => {};
const clone = (o) => JSON.parse(JSON.stringify(o));

/** A table with seat 0's hero at sea in `ship`, two hexes out on a real course. */
function atSea({ pirates = true, ship = 'saltreach-pride', hold = {}, pack = {}, purse = 100, answer = 'flee', seed = 7, seats = 1 } = {}) {
  const places = ['vale', 'vale', 'vale'];
  const t = T.newTable({ seed, heroes: true, ...(pirates ? { pirates: true } : {}), seats: Array.from({ length: seats }, (_, k) => ({ peopleId: 'human', name: `Seat ${k}`, place: places[k] })) });
  const h = t.seats[0].hero, card = (D.raw.vehicles.vehicles || D.raw.vehicles.list).find((v) => v.id === ship);
  h.ship = card ? { id: card.id, name: card.name, cardCode: card.cardCode, hull: card.hull, hullBox: card.hull, pace: card.start.pace, cargoKg: card.cargoCapacity, quirk: '', hold: { ...hold }, lies: null }
    : { passage: true, id: null, name: 'a merchantman', cardCode: null, hull: null, hullBox: null, pace: 6, cargoKg: 0, quirk: '', hold: {}, lies: null };
  const V = globalThis.Voyages, from = V.destOf('vale'), far = V.destinations(from).find((d) => d.rounds >= 6), p = V.plan(from, far);
  h.sea = { from: { kind: from.kind, id: from.id, name: from.name }, to: { kind: far.kind, id: far.id, name: far.name }, hexes: p.hexes, steps: p.steps, next: 2, made: p.steps[0] + p.steps[1], spent: p.steps[0] + p.steps[1], at: p.hexes[2], rounds: p.rounds, cost: p.cost, set: t.round };
  h.at = null; h.pack = { ...pack }; h.purse = purse; h.answer = answer;
  return t;
}
const act = (t, a, i = 0) => T.act(t, i, { kind: 'hero', ...a });
const hero = (t) => t.seats[0].hero;
const night = (t) => { t.seats.forEach((_, i) => { if (!t.seats[i].done) T.pass(t, i); }); };
const said = (t) => t.seats[0].town.log.map((l) => l.text).join('\n');
const base = (id) => D.byId.commodity.get(id).baseValue;

{ // the switch and the data
  const spec = D.raw.components.world.pirates;
  check('it is on for players, on the designer\'s word, and Pirates.on reads the switch', spec && spec.live === true && Pi.on(spec) && !Pi.on({ live: false }) && !Pi.on({}));
  check('one pirate for each health the crew loses, each with a model', P.crew.length === P.foe.health && new Set(P.crew).size === P.crew.length && P.crew.every((c) => existsSync(join(ROOT, `docs/world/models/people/extra-pirate-${c}.glb`))));
  check('each ship that comes has a model, and the last needs no card', P.vessels.every((v) => existsSync(join(ROOT, `docs/world/models/vehicles/${v.hero}.glb`))) && !P.vessels[P.vessels.length - 1].card);
}
{ // the hail
  const t = atSea(); Pi.sight(t, 0); const h = hero(t);
  check('sighted: the ship is hailed, and nothing is taken or fought yet', !!h.hail && !h.battle && h.purse === 100 && h.hail.vessel === 'carrion-queen');
  const before = JSON.stringify(h), v = Pi.view(t, 0);
  check('the screen is told who, what they ask and what each answer costs, and nothing moves', v && v.vessel.name === 'the Carrion Queen' && /30%/.test(v.ask) && v.costs.pay && v.costs.fight && v.costs.run && JSON.stringify(h) === before);
  const u = atSea({ ship: 'carrion-queen' }); Pi.sight(u, 0);
  check('a player who owns the Carrion Queen is chased by another ship', hero(u).hail.vessel !== 'carrion-queen');
  check('no answer but to a hail', !act(atSea(), { do: 'pay' }).ok);
}
{ // pay: 30% of goods at base value and of the coin
  const goods = D.commodities.filter((c) => c.baseValue > 0).sort((a, b) => a.baseValue - b.baseValue), cheap = goods[0].id, dear = goods[goods.length - 1].id;
  const t = atSea({ hold: { [cheap]: 20, [dear]: 1 }, pack: { [cheap]: 2 }, purse: 200 }), h = hero(t);
  Pi.sight(t, 0);
  const d = Pi.toll(h), share = Math.floor((22 * base(cheap) + base(dear)) * P.toll) + Math.floor(200 * P.toll);
  check('the toll is 30% of the goods at base value and of the coin, no more', d.value === Math.min(share, d.goods.reduce((n, g) => n + g.qty * base(g.id), 0) + 200) && d.value <= share, `${d.value} of ${share}`);
  const kept = { purse: h.purse, hold: clone(h.ship.hold), pack: clone(h.pack) };
  const r = act(t, { do: 'pay' });
  const lost = [...['hold', 'pack'].flatMap((w) => Object.entries(kept[w]).map(([id, n]) => (n - ((w === 'hold' ? h.ship.hold : h.pack)[id] || 0)) * base(id)))].reduce((a, b) => a + b, 0) + kept.purse - h.purse;
  check('paid: exactly that is gone from the hold, the pack and the purse, and they are gone too', r.ok && !h.hail && !h.battle && lost === d.value && h.hailed.how === 'paid');
  const poor = atSea({ purse: 0 }); Pi.sight(poor, 0);
  check('with nothing aboard they let her by', act(poor, { do: 'pay' }).ok && /nothing aboard worth taking/.test(said(poor)) && !hero(poor).hail);
  const one = atSea({ purse: 0, hold: { [dear]: 1 } }); Pi.sight(one, 0); act(one, { do: 'pay' });
  check('one dear thing and no coin: it is the one thing they take', !hero(one).ship.hold[dear]);
  const broke = Array.from({ length: 60 }, (_, k) => { const x = atSea({ purse: k * 7, hold: { [goods[k % goods.length].id]: k % 5, [goods[(k * 7) % goods.length].id]: k % 3 } }); return Pi.toll(hero(x)); });
  check('never more coin than the purse holds, and never a part of a token', broke.every((x, k) => x.coin <= k * 7 && x.coin >= 0 && Number.isInteger(x.coin) && x.goods.every((g) => Number.isInteger(g.qty) && g.qty > 0)));
}
{ // run: half the next leg, once
  const way = (run) => { const t = atSea({ seed: 11 }), h = hero(t); if (run) { Pi.sight(t, 0); act(t, { do: 'run' }); } const m = h.sea.made; night(t); return { first: h.sea ? h.sea.made - m : null, t }; };
  const plain = way(false), ran = way(true);
  check('run: away, with nothing taken, and the next leg at half pace', ran.first !== null && Math.abs(ran.first - plain.first * P.run.paceNextRound) < 1e-9, `${ran.first} against ${plain.first}`);
  const h = hero(ran.t); check('...and only the next one', !h.sea || !h.sea.slowed);
}
{ // nobody answers
  const t = atSea({ answer: 'flee' }); Pi.sight(t, 0); night(t);
  check('unanswered by nightfall, a hero who runs from monsters runs', hero(t).hailed && hero(t).hailed.how === 'ran');
  const u = atSea({ answer: 'fight' }); Pi.sight(u, 0); const b0 = u.seats[0].hero; night(u);
  check('...and one who stands, fights', !!(b0.battle || b0.fought) && !b0.hail);
}
{ // the fight on the deck
  const t = atSea(), h = hero(t); Pi.sight(t, 0); h.strength = 6;
  check('fight: they are dealt onto the encounter board at P-07\'s numbers', act(t, { do: 'fight' }).ok && !!h.battle && h.battle.healthBox === P.foe.health && h.battle.strength === P.foe.strength && h.battle.armour === P.foe.armour && h.battle.pace === P.foe.pace && h.battle.crew === 'pirates' && h.battle.exchanges === 1);
  check('...worth a monster\'s bounty for it, and no lair is left on the sea', h.battle.bounty === (P.foe.health + P.foe.strength) * D.raw.score.monster.per + h.battle.wounds * D.raw.score.monster.perWound && !(t.lairs || []).length);
  const v = B.view(t, 0); check('...nobody enslaves or befriends a crew', !v.can.enslave && !v.can.befriend && v.crew === 'pirates');
  const at = h.sea.at.join(); night(t); check('...she lies to while it is fought', h.sea && h.sea.at.join() === at);
  let hurt = null, hull = h.ship.hull; h.health = h.box.health; const health = h.health;
  for (let k = 0; k < 40 && h.battle && !hurt; k++) { h.battle.last = 0; h.battle.health = 8; h.strength = 1; act(t, { do: 'fight' }); if (h.ship && h.ship.hull < hull) hurt = hull - h.ship.hull; }
  check('a wound comes off the hull and not the hero (P-72)', hurt > 0 && h.health === health);
  h.strength = 60; h.battle.last = 0; h.battle.health = 1; const pts = JSON.stringify(t.seats[0].town.points || t.seats[0].town.score), mana = h.mana;
  check('beaten: renown for it, no mana, and it says they are beaten', act(t, { do: 'fight' }).ok && !h.battle && h.fought.how === 'slain' && h.fought.crew === 'pirates' && /beats the pirate crew: \d+ renown\./.test(said(t)) && h.mana === mana && pts !== undefined);
  const w = atSea(), g = hero(w); Pi.sight(w, 0); act(w, { do: 'fight' }); if (g.battle) { g.battle.health = 99; g.battle.last = 0; g.battle.strength = 60; g.ship.hull = 1; act(w, { do: 'fight' }); }
  check('the hull at 0: she is wrecked, as by any fight at sea', !g.ship && !g.battle && g.fought.how === 'wrecked');
  const again = atSea(); Pi.sight(again, 0); act(again, { do: 'fight' }); check('...one exchange a day, and the ropes may still be cut after it', !hero(again).battle || (!act(again, { do: 'fight' }).ok && B.view(again, 0).can.flee));
  const p = atSea({ ship: null }), z = hero(p); Pi.sight(p, 0); act(p, { do: 'fight' }); let k = 0; const full = z.health; while (z.battle && z.health === full && k++ < 40) { z.battle.last = 0; z.battle.health = 8; z.strength = 1; act(p, { do: 'fight' }); }
  check('on a merchantman, with no hull to take it, the hero takes the wound', z.health < full);
}
{ // cutting the ropes (P-127)
  const open = (o = {}) => { const t = atSea(o), h = hero(t), V = globalThis.Voyages; if (o.water) { const from = V.destOf('vale'), found = V.destinations(from).some((d) => { const p = V.plan(from, d); return p && p.hexes.some((x, n) => { Object.assign(h.sea, { hexes: p.hexes, steps: p.steps, at: x, next: n }); return n > 0 && n < p.hexes.length - 1 && V.seaSite(t, 0, quiet).cost === o.water; }); }); if (!found) throw new Error('no such water'); } Pi.sight(t, 0); act(t, { do: 'fight' }); if (h.battle) { h.battle.health = 50; h.battle.strength = o.foe ?? h.battle.strength; } return t; };
  let wrong = '', clean = 0, struck = 0;
  for (let seed = 1; seed <= 80; seed++) {
    const t = open({ seed }), h = hero(t); if (!h.battle) continue; const hull = h.ship.hull, health = h.health, left = h.battle.health, x = h.battle.exchanges, at = h.sea.at.join(), v = B.view(t, 0), lines = said(t).length, lairs = (t.lairs || []).length;
    if (!v.ropes || v.ropes.free || !v.can.flee) wrong = 'the screen is not told'; const ok = act(t, { do: seed % 2 ? 'cut' : 'flee' }).ok, f = h.fought;
    if (!h.ship) { if (f.how !== 'wrecked') wrong = 'wrecked, and not said so'; continue; }
    const r = f.roll, took = hull - h.ship.hull; if (!ok || h.battle || f.how !== 'cut' || f.exchanges !== x + 1 || !r.cut || f.health !== left || r.wounded === 'them') wrong = `seed ${seed}: ${f.how}, ${f.health} of ${left}`;
    if (took !== (r.wounded === 'you' ? r.damage : 0) || h.health !== health || h.sea.at.join() !== at || h.sea.slowed !== P.cut.paceNextRound || (t.lairs || []).length !== lairs || /renown/.test(said(t).slice(lines))) wrong = `seed ${seed}: hull ${took} by ${r.wounded} ${r.damage}, slowed ${h.sea.slowed}, health ${h.health} of ${health}: ${said(t).split('\n').slice(-4).join(' / ')}`;
    if (took) struck++; else clean++;
  }
  check('cut: one free swing for them, which nobody answers, and she is away where she lies, with no bounty and no lair', !wrong && clean > 5 && struck > 5, wrong || `${clean} clean, ${struck} struck`);
  const slow = open({ seed: 3 }), plain = atSea({ seed: 3 }); act(slow, { do: 'cut' }); const m0 = hero(slow).sea.made, m1 = hero(plain).sea.made; night(slow); night(plain);
  check('...and makes half her way on the next leg, once', hero(slow).sea && Math.abs((hero(slow).sea.made - m0) - (hero(plain).sea.made - m1) * P.cut.paceNextRound) < 1e-9 && !hero(slow).sea.slowed);
  const g = open({ ship: 'gullwing', water: 1 }), q = hero(g), was = q.ship.hull, xs = q.battle && q.battle.exchanges;
  check('a ship that outruns theirs is away at once: no swing, and no way lost', q.battle && B.view(g, 0).ropes.free && act(g, { do: 'cut' }).ok && !q.battle && q.fought.how === 'cut' && q.fought.exchanges === xs && !(q.fought.roll && q.fought.roll.cut) && q.ship.hull === was && !q.sea.slowed);
  const c = open({ ship: 'gullwing', water: 2 }); check('...but not where the water slows her to their pace (Law 12.1.5.1)', hero(c).battle && !B.view(c, 0).ropes.free);
  const w = open({ foe: 60 }), s = hero(w); if (s.battle) { s.ship.hull = 1; act(w, { do: 'cut' }); } check('the free swing can still sink her', !s.ship && !s.battle && s.fought.how === 'wrecked' && s.fought.roll.cut);
  const m = open({ ship: null, foe: 60 }), z = hero(m); if (z.battle) act(m, { do: 'cut' }); check('...and on a merchantman it is the hero it lands on', z.fought && z.fought.roll.cut && z.health < z.box.health);
  check('no ropes to cut but in a fight with pirates', !act(atSea(), { do: 'cut' }).ok);
}
{ // a table without them, and a kept game
  const cat = (t) => t.gaps.map((g) => g.kind);
  const water = D.raw.discovery.tables.filter((x) => x.entries.some((e) => e.result === 'pirates')).length;
  check('the sea\'s own tables turn them up', water >= 2);
  const V = globalThis.Voyages;
  const runTo = (pirates, seed) => { const t = atSea({ pirates, seed, ship: 'gullwing' }); let hail = 0; for (let k = 0; k < 6 && hero(t).sea; k++) { if (hero(t).hail) { hail++; act(t, { do: 'run' }); } if (hero(t).battle) break; night(t); } return { t, hail }; };
  let met = 0, passed = 0, clean = true;
  for (let seed = 1; seed <= 60; seed++) { const a = runTo(true, seed), b = runTo(false, seed); if (a.hail) met++; if (cat(b.t).includes('hero-pirates')) passed++; if (b.t.pirates || hero(b.t).hail || hero(b.t).hailed) clean = false; if (!cat(b.t).includes('hero-pirates') && JSON.stringify(b.t.seats[0].town.log) !== JSON.stringify(a.t.seats[0].town.log) && !a.hail && !hero(a.t).hail) clean = false; }
  check('met by the roll at a table set with them, and passed by (written down as before) at one without', met > 0 && passed > 0 && clean, `${met} hailed, ${passed} passed by`);
  const g = { seed: 5, name: 'You', people: 'human', place: 'vale', dayMinutes: 0, bots: [], heroes: true, moves: [] };
  check('a game kept without them has none, and one kept with them has', !W.replay(g).pirates && W.replay({ ...g, pirates: true }).pirates === true);
}
{ // the screen holds no rule
  const src = readFileSync(join(ROOT, 'docs/js/boarding.js'), 'utf8'), page = readFileSync(join(ROOT, 'docs/world/index.html'), 'utf8');
  const rules = ['Engine.', 'Table.', 'Heroes.', 'baseValue', 'Math.random', '.purse'].filter((x) => src.includes(x));
  const S = D.raw.components.world.pirates.scene, own = D.raw.vehicles.vehicles.filter((v) => v.mode === 'ship' && !v.campaign).map((v) => v.id);
  check('every ship a hero can buy, and every ship that comes, has its deck set for the fight', [...own, ...P.vessels.map((v) => v.hero), S.merchant].every((id) => S.decks[id]), own.join(', '));
  const glb = readFileSync(join(ROOT, 'docs/world/models/moves/boarding.glb')), names = JSON.parse(glb.subarray(20, 20 + glb.readUInt32LE(12)).toString()).animations.map((a) => a.name), moves = ['guard', 'cut', 'parry', 'lunge', 'hit', 'beaten', 'board', 'advance', 'retreat', 'swing', 'throw', 'haul', 'hew'], nodes = JSON.parse(glb.subarray(20, 20 + glb.readUInt32LE(12)).toString()).nodes;
  check('the moves are there for both builds of figure, and the hook and its coil of line beside them', ['mixed', 'given'].every((k) => names.filter((n) => n.startsWith(`${k}|`)).length === names.length / 2) && moves.filter((m) => names.some((n) => n.endsWith(`|${m}`))).length === moves.length && ['hook', 'coil', 'cutlass', 'sword'].every((n) => nodes.some((x) => x.name === n)), names.join(', '));
  const used = [...src.matchAll(/word\('([a-zA-Z]+)'/g)].map((x) => x[1]).concat(['cutFree', 'cutCost', 'cutHurtHull', 'cutHurtYou', 'cutUnhurt', 'loosed', 'loosedFree', 'swing', 'oneBeaten', 'manyBeaten', 'hurtHull', 'hurtYou', 'turned', 'even', 'hull', 'health']);
  check('every word it says is in data/pirates.json', used.every((w) => P.words[w]), used.filter((w) => !P.words[w]).join(', '));
  check('the 3D meeting reads the table and plays only hero moves', !rules.length && /kind: 'hero'/.test(src), rules.join(', '));
  check('the page sets new games with them only by the switch', /Pirates\.on\(D\.raw\.components\.world\.pirates\) \? \{ pirates: true \}/.test(page));
}
console.log(failed ? `\n${failed} failed.` : '\nPirates: every check passed.');
process.exit(failed ? 1 : 0);
