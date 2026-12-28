#!/usr/bin/env node
/**
 * Fishing for yourself (docs/js/fishing.js, docs/js/tackle.js; data/sea.json catch.byHand; components.json world.fish;
 * Addendum I, P-118), with no picture: whole outings played by steady, plain and clumsy hands in every weather, the table's
 * side of a cast (what it refuses, what a day can be worth, that a shared game replays it the same, that a game without it is
 * exactly as it was), and water to sail on beside the towns that can fish. Reads off data/, so nothing here moves when the data does.
 *
 *   node tools/check-fish.mjs
 */
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const g = { localStorage: { getItem: () => null, setItem: () => {} }, location: { search: '' } }; g.window = g;
const run = (file) => new Function('window', 'document', 'UI', 'Engine', 'GameData', 'Table', 'TableEvents', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(g, g, undefined, g.UI, g.Engine, g.GameData, g.Table, g.TableEvents);
for (const f of ['data/bundle', 'js/ui', 'js/framing', 'js/data', 'js/engine', 'js/tableevents', 'js/clock', 'js/table', 'js/ground', 'js/fishing', 'js/tackle']) run(`docs/${f}.js`);
const { GameData: D, Table: T, Engine: E, Fishing, Tackle, Ground } = g, W = D.raw.components.world, spec = W.fish, C = D.raw.sea.catch, H = C.byHand, words = D.raw.tutorial.wayfinding.fish;
let failed = 0, passed = 0;
const check = (name, ok, extra = '') => { if (ok) passed++; else { failed++; if (failed < 25) console.log(`FAIL ${name}${extra ? ` - ${extra}` : ''}`); } };

check('fishing is switched on by the data, and the address can say otherwise', Fishing.on(W) === !!spec.live && (g.location.search = '?fish=off', !Fishing.on(W)) && (g.location.search = '?fish=on', Fishing.on(W)));
g.location.search = '';

/* ---- the outing: every hand, both ways of fishing, every weather, a shore on one side */
const hands = { steady: 0.08, plain: 0.2, clumsy: 0.45 }, weathers = { clear: {}, windy: { windy: 1 }, rain: { rain: 1 }, mist: { mist: 1 } }, MARKS = Object.keys(H.marks), tally = {};
const seen = { say: new Set(), does: new Set(), why: new Set() };
const wet = (x) => x > -40, outing = (o) => Fishing.run(spec, { wet, half: 300, start: { x: 0, z: 0, yaw: o.k }, wind: { x: 0.7, z: 0.7 }, weather: o.weather || {}, casts: H.casts, seed: `c${o.k}`, onMark: o.onMark });
for (const gear of ['net', 'rod']) for (const [wn, weather] of Object.entries(weathers)) for (const [who, slipS] of Object.entries(hands)) for (let k = 0; k < 12; k++) {
  const got = [], r = outing({ k, weather, onMark: (m, gr, why) => { got.push(m); seen.why.add(why); check('a mark the table knows', MARKS.includes(m) && gr === gear, `${m} ${gr}`); } });
  let s = 0, sane = true, done = false;
  while (s < 600 && !(done = Fishing.mate(r, { spec, gear, slipS, seed: k }))) {
    r.step(1 / 30); s += 1 / 30;
    if (![r.x, r.z, r.yaw, r.v].every(Number.isFinite) || !wet(r.x, r.z)) sane = false;
  }
  const name = `${gear}, ${wn}, ${who}, day ${k}`;
  check(`${name}: three casts and done`, done && got.length === H.casts && r.casts === 0, `${got.length} casts in ${s.toFixed(0)} s`);
  check(`${name}: stays afloat, sums hold`, sane);
  const q = (tally[`${gear} ${who}`] = tally[`${gear} ${who}`] || { s: 0, n: 0 }); q.s += s; q.n++; for (const m of got) q[m] = (q[m] || 0) + 1;
}
/* an idle hand: nothing thrown, nothing lost, and the boat stays where it was put */
{ let n = 0; const r = outing({ k: 1, onMark: () => n++ }); for (let s = 0; s < 120; s += 1 / 30) r.step(1 / 30); check('left alone, no cast is spent', n === 0 && r.casts === H.casts && wet(r.x, r.z)); }
/* a steadier hand never does worse, and a clumsy one still eats */
const worth = (q) => MARKS.reduce((n, m) => n + (q[m] || 0) * H.marks[m], 0) / (q.n * H.parts);
for (const gear of ['net', 'rod']) check(`${gear}: a steady hand beats a clumsy one`, worth(tally[`${gear} steady`]) > worth(tally[`${gear} clumsy`]));

/* ---- a word for every line of advice, every deed, and every way a cast can end */
{ const base = { phase: 'sail', gear: 'net', casts: 3, near: { d: 5 }, band: null, power: 0.5, pull: 0.2, full: false };
  for (const gear of ['net', 'rod']) for (const phase of ['sail', 'swing', 'fly', 'sink', 'haul', 'lob', 'wait', 'bite', 'reel', 'show']) for (const casts of [0, 2]) for (const near of [null, { d: 1 }, { d: 14 }, { d: 200 }]) for (const pull of [0.1, spec.rod.red - 0.1, 1]) for (const full of [false, true]) for (const band of [null, { on: [0.3, 0.7], clean: [0.45, 0.55] }]) {
    const s = { ...base, gear, phase, casts, near, pull, full, band }; seen.say.add(Tackle.advice(s, spec)); seen.does.add(Tackle.deed(s, spec)[0]);
  }
  seen.say.delete('landed');
  for (const id of seen.say) check(`a word for ${id}`, !!words.say[id]); for (const id of seen.does) check(`the button says ${id}`, !!words.does[id]); for (const id of seen.why) if (id) check(`a word for a cast that ended ${id}`, !!words.why[id]); }

/* ---- the table's side */
const starts = D.raw.places.places.filter((p) => { try { const t = T.newTable({ seed: 5, transport: true, seats: [{ name: 'You', people: 'human', place: p.id }] }); return !!T.fishingWater(t.seats[0].town); } catch { return false; } }).map((p) => p.id);
check('some town can fish', starts.length > 0);
const game = (o = {}) => {
  const t = T.newTable({ seed: 5, transport: true, seats: [{ name: 'You', people: 'human', place: starts[0] }], ...o }), town = t.seats[0].town;
  town.coin = 20000; town.workers = 12; for (const c of D.raw.commodities.commodities) town.stock[c.id] = 60; t.holds = [];
  town.buildings.push({ id: 'dock', uid: 'test-dock', wear: 0 }); town.effort = 1000; town.stock[C.fish] = 0;
  check('the boat is built and puts out', T.act(t, 0, { kind: 'build-vehicle', mode: C.modes[0] }).ok && T.act(t, 0, { kind: 'fish', days: 1 }).ok, town.log[town.log.length - 1].text);
  return { t, town };
};
const throwIt = (t, mark, gear = 'net') => T.act(t, 0, { kind: 'cast', gear, mark }).ok;
const night = (t) => { t.holds = []; t.lairs = []; T.pass(t, 0); };
{ const { t } = game(); check('a game set without hands refuses a cast', !throwIt(t, 'clean')); }
const best = { n: 0 };
for (const code of Object.keys(C.byGround)) for (let face = 1; face <= 6; face++) {
  const line = C.byGround[code], three = (m) => { const { t, town } = game({ hands: true }); town.trader.fishing = code; throwIt(t, m[0]); town.trader.face = face; for (const x of m.slice(1)) throwIt(t, x); return T.castsToday(t, 0); };
  const fair = three(['fair', 'fair', 'fair']), clean = three(['clean', 'clean', 'clean']), lost = three(['lost', 'lost', 'lost']), one = three(['clean']);
  check(`${code} ${face}: three fair casts are the die alone`, fair.tonight === Math.max(1, line[face - 1]), `${fair.tonight}`);
  check(`${code} ${face}: three clean are half as much again and no more`, clean.tonight === Math.max(1, Math.floor(line[face - 1] * 1.5 + 0.5)), `${clean.tonight}`);
  check(`${code} ${face}: three lost bring nothing`, lost.tonight === 0);
  check(`${code} ${face}: one clean, and the crew throw the rest`, one.tonight >= fair.tonight && one.tonight <= clean.tonight && one.left === H.casts - 1);
  best.n = Math.max(best.n, clean.tonight);
}
{ const { t, town } = game({ hands: true });
  check('a mark nobody knows is refused', !throwIt(t, 'perfect') && !throwIt(t, 'constructor') && !throwIt(t, undefined));
  check('gear nobody carries is refused', !throwIt(t, 'clean', 'dynamite'));
  check('three casts', throwIt(t, 'clean') && throwIt(t, 'fair', 'rod') && throwIt(t, 'lost')); check('and not a fourth', !throwIt(t, 'clean'));
  const due = T.castsToday(t, 0).tonight, before = town.log.length; night(t);
  const said = town.log.slice(before).map((l) => l.text).join(' | ');
  check('the catch in the baskets is the catch that comes home', new RegExp(`come up with ${due} |come up empty`).test(said) && !town.trader, `${due}: ${said.slice(0, 200)}`);
  check('no cast with the boat home', !throwIt(t, 'clean')); }
/* the same moves on the same seed are the same game: what a shared game's referee relies on */
{ const play = () => { const { t, town } = game({ hands: true }); throwIt(t, 'clean'); throwIt(t, 'lost', 'rod'); night(t); return JSON.stringify([town.stock, town.log, town.coin]); }; check('a game replays the same', play() === play()); }
/* a boat sent with no cast of your own fishes as it always did, on every water whose line has not moved */
{ const sent = (o) => { const { t, town } = game(o), code = town.trader.fishing; night(t); return { code, s: JSON.stringify([town.stock, town.coin]) }; }, a = sent({}), b = sent({ hands: true }); check('a boat you leave to its crew fishes as before', C.before[a.code] || a.s === b.s); }
/* a game kept from before P-118 replays on the river and lake it was played on */
{ const { t } = game(), by = game({ hands: true }).t, cap = D.raw.transport.modes.find((m) => m.id === C.modes[0]).capacity, kg = D.byId.commodity.get(C.fish).massKg; for (const w of Object.keys(C.before)) check(`${w}: a game kept from before fishes the old line, a new one the new`, T.fishingDays(w, t) === Math.floor(cap / (Math.max(...C.before[w]) * kg)) && T.fishingDays(w, by) !== T.fishingDays(w, t)); }

/* ---- water beside the towns that fish */
{ const wi = D.raw.ground.covers.findIndex((c) => c.id === 'water'), dry = [], dir = join(ROOT, 'docs/world/ground'); let n = 0;
  for (const id of starts) {
    if (!existsSync(join(dir, `${id}.js`))) continue; run(`docs/world/ground/${id}.js`); const site = Ground.unpack(g.GroundSites[id]); if (!site) continue; n++;
    const st = Ground.stage(site, D.raw.ground, { bearing: 0, hexRadius: W.hexRadius, plots: [{ x: 0, z: 0 }] });
    if (!Fishing.berth((x, z) => st.coverAt(x, z) === wi, st.half, { x: 0, z: 0 }, spec)) dry.push(id);
  }
  check('most towns that fish have water to sail on', dry.length < n / 2, `${dry.length} of ${n}: ${dry.join(', ')}`);
  console.log(`water beside ${n - dry.length} of ${n} fishing towns${dry.length ? `; none wide enough at ${dry.join(', ')} (the crew fish there as now)` : ''}`); }

for (const [k, q] of Object.entries(tally)) console.log(`${k.padEnd(12)} ${MARKS.map((m) => `${m} ${Math.round((100 * (q[m] || 0)) / (q.n * H.casts))}%`).join(', ')}; ${(q.s / q.n).toFixed(0)} s a day, ${worth(q).toFixed(2)} of the die`);
console.log(`${passed} ok, ${failed} failed; the most a day by hand can bring is ${best.n} crates`);
process.exit(failed ? 1 : 0);
