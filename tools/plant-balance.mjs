#!/usr/bin/env node
/**
 * What the plant cards do to a whole game (Addendum I, P-119; docs/js/botany.js): full games between two computer
 * players, one of whom also holds plants. The same seeds are played with and without, so what moves is the plants. First
 * each USE alone, held from the first morning and used every day it can be; then a player who finds a plant a day, uses
 * the best of what they hold and plants what will grow. A measurement, not a check: nothing fails.
 *
 *   node tools/plant-balance.mjs [games=60]
 *   node tools/plant-balance.mjs players [games=60] [gentle|fair|sharp] [first seed=1]
 *     the computer players' own way with plants (docs/js/bots.js plantMoves; components.json world.botany.bots): the same
 *     seeds with the first seat's switch on and off, a different temperament each game, and what it did to its neighbour
 */
import { loadTwin } from './lib/twin.mjs';

const { T, D, E, B, Botany: X } = loadTwin();
if (process.argv[2] === 'players') { players(Number(process.argv[3]) || 60, process.argv[4] || 'fair', Number(process.argv[5]) || 1); process.exit(0); }
const GAMES = Number(process.argv[2]) || 60, CARDS = X.deck().cards, mean = (a) => a.reduce((n, x) => n + x, 0) / (a.length || 1);
const PLACES = ['vale', 'harbour'];

/** One game. `way(t, d)` is what the first seat does with its plants each morning, before its computer plays the day. */
function game(seed, way, botany = true) {
  const t = T.newTable({ seed, botany, heroes: true, household: true, transport: true, seats: [{ name: 'A', peopleId: 'human', place: PLACES[seed % 2] }, { name: 'B', peopleId: 'dwarf', place: PLACES[(seed + 1) % 2] }] });
  let used = 0;
  for (let d = 0; d < 40 && t.phase === 'actions'; d++) { if (way) used += way(t, d) || 0; for (let i = 0; i < 2; i++) B.playDay(T, t, i); }
  const tw = t.seats[0].town, log = tw.log.filter((l) => /^(?!.*makes).*: \d+ (more|less) |helping|helps .* on the way/.test(l.text)).length;
  return { points: T.scores(t)[0].total, coin: tw.coin, used, log, days: t.round, found: X.bag(t.seats[0]).found.length, sets: X.bag(t.seats[0]).sets.length };
}
const go = (t, a) => T.act(t, 0, { kind: 'plant', ...a }).ok;
const base = Array.from({ length: GAMES }, (_, k) => game(k + 1, null));
const against = (r) => mean(r.map((x, k) => x.points - base[k].points));
const err = (r) => { const d = r.map((x, k) => x.points - base[k].points), m = mean(d); return Math.sqrt(mean(d.map((x) => (x - m) ** 2)) / d.length); };
console.log(`no plants: ${Math.round(mean(base.map((x) => x.points)))} points, ${Math.round(mean(base.map((x) => x.coin)))} coin, ${GAMES} games of ${Math.round(mean(base.map((x) => x.days)))} days\n`);

console.log(`${'USE, held all game'.padEnd(46)}cards  used  worked  coin   points  (give or take)`);
const kinds = [...new Set(CARDS.map((c) => c.effect))], rows = [];
for (const e of kinds) {
  const own = CARDS.filter((c) => c.effect === e), id = own[0].id;
  const r = Array.from({ length: GAMES }, (_, k) => game(k + 1, (t, d) => { if (!d) X.bag(t.seats[0]).found.push(id); return go(t, { do: 'use', id }) ? 1 : 0; }));
  rows.push([e, own.length, mean(r.map((x) => x.used)), mean(r.map((x) => x.log)), mean(r.map((x, k) => x.coin - base[k].coin)), against(r), err(r)]);
}
for (const x of rows.sort((a, b) => b[5] - a[5])) console.log(`${x[0].padEnd(46)}${String(x[1]).padStart(5)}${x[2].toFixed(1).padStart(6)}${x[3].toFixed(1).padStart(8)}${Math.round(x[4]).toString().padStart(6)}${Math.round(x[5]).toString().padStart(9)}  ${Math.round(x[6])}`);

/** The best of what is held, by a plain order: mend what is badly worn, build, feed, then whatever has a job to help. */
const ORDER = [/^build/, /^unrest/, /^mend/, /^take/, /^sell/, /^job/, /^hunger/, /^thirst/, /./];
const player = (parts) => (t) => {
  const b = X.bag(t.seats[0]); let n = 0;
  if (parts.find) go(t, { do: 'look' });
  if (parts.plant) for (const id of b.found) if (!X.plantWhy(t, 0, id) && X.fate(t, 0, id).grows && !X.fate(t, 0, id).wild && b.planted.length < 4) { go(t, { do: 'plant', id }); break; }
  if (parts.use) for (const id of b.found.slice().sort((p, q) => ORDER.findIndex((o) => o.test(X.cardOf(p).effect)) - ORDER.findIndex((o) => o.test(X.cardOf(q).effect)))) if (go(t, { do: 'use', id })) { n++; break; }
  return n;
};
console.log('');
for (const [name, parts] of Object.entries({ 'finds one a day': { find: 1 }, '... and uses them': { find: 1, use: 1 }, '... and plants them': { find: 1, use: 1, plant: 1 } })) {
  const r = Array.from({ length: GAMES }, (_, k) => game(k + 1, player(parts)));
  console.log(`${name.padEnd(24)} ${Math.round(against(r)).toString().padStart(6)} points (give or take ${Math.round(err(r))}), ${mean(r.map((x) => x.found)).toFixed(1)} plants, ${mean(r.map((x) => x.sets)).toFixed(1)} sets`);
}

/* What a day of each USE is worth in coin, at the prices a game starts with: a card far from the rest is too strong or too weak. */
console.log('\nworth in coin, one use at the starting prices');
const t0 = T.newTable({ seed: 5, seats: [{ place: 'vale' }] }).seats[0].town, price = (g) => { E.seatLine(t0, g); return E.priceOf(t0, g).base; };
const worth = (e) => (e.sell ? e.coin : e.good && e.good !== 'fuel' ? price(e.good) * (e.more || e.less || e.n) : e.good === 'fuel' ? price('coal') * e.less : null);
const list = kinds.map((k) => [k, worth(X.read(k))]).filter((x) => x[1] !== null).sort((a, b) => b[1] - a[1]);
console.log(list.map(([k, w]) => `${String(w).padStart(4)}  ${k}`).join('\n'));

/** Computer players with their plants and without, on the same seeds. The switch is turned for the first seat only. */
function players(games, difficulty, from) {
  const W = D.raw.components.world.botany, kinds = D.raw.temperaments.temperaments, at = ['vale', 'harbour'], avg = (a) => a.reduce((n, x) => n + x, 0) / a.length;
  const play = (seed, on) => {
    const seat = (name, peopleId, k) => ({ name, peopleId, place: at[(seed + k) % 2], difficulty });
    const t = T.newTable({ seed, botany: true, heroes: true, household: true, transport: true, seats: [seat('A', 'human', 0), seat('B', 'dwarf', 1)] }), did = { find: 0, use: 0, plant: 0 };
    t.seats[0].temperament = kinds[seed % kinds.length].id;
    for (let d = 0; d < 40 && t.phase === 'actions'; d++) { W.bots = on; B.playDay(T, t, 0, (a) => { if (a.kind === 'plant') did[a.do]++; }); W.bots = false; B.playDay(T, t, 1); }
    const b = X.bag(t.seats[0]), s = T.scores(t);
    return { points: s[0].total, other: s[1].total, coin: t.seats[0].town.coin, ...did, leaf: b.leaf.length, sets: b.sets.length };
  };
  const r = Array.from({ length: games }, (_, k) => [play(from + k, false), play(from + k, true)]);
  const by = (k) => { const d = r.map(([a, b]) => b[k] - a[k]), m = avg(d); return `${m >= 0 ? '+' : ''}${Math.round(m)} (give or take ${Math.round(Math.sqrt(avg(d.map((x) => (x - m) ** 2)) / d.length))})`; };
  const has = (k) => avg(r.map(([, b]) => b[k])).toFixed(1);
  console.log(`${difficulty}, ${games} games: ${Math.round(avg(r.map(([a]) => a.points)))} points without plants, ${by('points')} with them; its neighbour ${by('other')}; coin ${by('coin')}`);
  console.log(`  a game: ${has('find')} found, ${has('leaf')} named right, ${has('use')} used, ${has('plant')} planted; a set of five in ${Math.round(avg(r.map(([, b]) => b.sets)) * 100)} games of 100; ahead of its neighbour in ${Math.round(100 * r.filter(([a]) => a.points > a.other).length / games)} without, ${Math.round(100 * r.filter(([, b]) => b.points > b.other).length / games)} with`);
}
