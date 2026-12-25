#!/usr/bin/env node
/**
 * What a day's fishing by hand does to a whole game (Addendum I, P-118): full games between computer players, one of whom
 * has a dock and the gear and fishes a set way every day it can. The same seeds are played each way, so what moves is the
 * fishing. It prints crates a day, food, coin, the price of fish and points. A measurement, not a check: nothing fails.
 *
 *   node tools/fish-balance.mjs [games=100]
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), GAMES = Number(process.argv[2]) || 100;
const g = { localStorage: { getItem: () => null, setItem: () => {} }, location: { search: '' } }; g.window = g;
const run = (f) => new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, `docs/${f}.js`), 'utf8')} }`).call(g, g, undefined);
for (const f of ['data/bundle', 'js/ui', 'js/framing', 'js/data', 'js/decks', 'js/engine', 'js/tableevents', 'js/clock', 'js/table', 'js/bots', 'js/worldgame', 'js/botcharacter']) run(f);
const { GameData: D, Table: T, Engine: E, Bots: B } = g, C = D.raw.sea.catch, H = C.byHand, DAYS = D.raw.rules.victory.gameLengthRounds, boat = C.modes[0];

/* How the casts of three kinds of player come up: lost, fair, clean (P-118). */
const HANDS = { 'poor hand': [0.5, 0.4, 0.1], 'middling hand': [0.2, 0.5, 0.3], 'good hand': [0.1, 0.3, 0.6] };
const WAYS = ['no fishing', 'net at the dock', 'boat, crew', ...Object.keys(HANDS)];
const random = (seed) => () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };

/* Every town that can fish today stands on shallow water, so the other three are the same town given that water. */
const place = D.raw.places.places.find((p) => p.id === 'vale').id, other = D.raw.places.places.find((p) => p.id === 'harbour').id;
const waters = Object.fromEntries(Object.keys(C.byGround).map((w) => [w, D.raw.terrain.terrains.find((x) => x.code === w)]));

function game(water, way, seed) {
  const seats = [{ name: 'A', people: 'human', place }, { name: 'B', people: 'dwarf', place: other }];
  const t = T.newTable({ seed, transport: true, hands: true, seats }), town = t.seats[0].town, rnd = random(seed * 7919 + 13);
  town.waters = [water];
  town.buildings.push({ id: 'dock', uid: 'given-dock', wear: 0 }); town.stock.barrel = (town.stock.barrel || 0) + 2; town.vehicles.push(boat);
  town.tools.push({ id: 'fishing-net', uid: 'given-net', wear: 0, max: 50 });
  const out = { crates: 0, days: 0, price: [], hungry: 0 };
  for (let d = 0; d < DAYS + 2 && t.phase === 'actions'; d++) {
    const from = town.log.length;
    if (way === 'net at the dock') { for (let k = 0, n = Math.floor(Math.round(3.5 * (d % 2 ? 1.15 : 0.85)) / 2); k < n; k++) if (T.act(t, 0, { kind: 'job', id: 'net-fish' }).ok) out.crates += 2; out.days++; }
    else if (way !== 'no fishing' && town.workers > 1 && T.act(t, 0, { kind: 'fish', days: 1 }).ok) {
      out.days++;
      const h = HANDS[way]; if (h) for (let k = 0; k < H.casts; k++) { const r = rnd(); T.act(t, 0, { kind: 'cast', gear: 'net', mark: r < h[0] ? 'lost' : r < h[0] + h[1] ? 'fair' : 'clean' }); }
    }
    for (let i = 0; i < t.seats.length; i++) B.playDay(T, t, i);
    for (const l of town.log.slice(from)) { const m = /come up with (\d+) /.exec(l.text); if (m) out.crates += Number(m[1]); if (/hungry|went short|unfed|starv/i.test(l.text)) out.hungry++; }
    out.price.push(E.priceOf(town, 'fish').base);
  }
  const s = T.scores(t)[0];
  return { ...out, coin: town.coin, workers: town.workers, points: s.total, days: out.days, over: t.phase === 'over' };
}

const mean = (a) => a.reduce((n, x) => n + x, 0) / (a.length || 1);
for (const [w, ground] of Object.entries(waters)) {
  console.log(`\n${ground.name}, ${GAMES} games each way, ${DAYS} days\n${'way'.padEnd(18)}days out  a day  hungry  people  coin  fish price  points`);
  for (const way of WAYS) {
    const r = Array.from({ length: GAMES }, (_, k) => game(ground.id, way, k + 1)), days = r.reduce((n, x) => n + x.days, 0);
    const a = (f) => mean(r.map(f));
    console.log(`${way.padEnd(18)}${a((x) => x.days).toFixed(1).padStart(7)}${(r.reduce((n, x) => n + x.crates, 0) / (days || 1)).toFixed(2).padStart(8)}${a((x) => x.hungry).toFixed(1).padStart(8)}${a((x) => x.workers).toFixed(1).padStart(8)}${a((x) => x.coin).toFixed(0).padStart(6)}${mean(r.flatMap((x) => x.price)).toFixed(1).padStart(10)}${a((x) => x.points).toFixed(1).padStart(10)}${r.every((x) => x.over) ? '' : '  (some games unfinished)'}`);
  }
}
