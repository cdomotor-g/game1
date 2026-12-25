#!/usr/bin/env node
/**
 * Driving a train (docs/js/drive.js, docs/js/steam.js, docs/js/cab.js; components.json world.drive), with no picture:
 * every railway in the game driven end to end by the crew, by a careful player and by a careless one who never feeds the
 * fire, both ways. The nights must fall on the days the trip was always going to take, nobody may be stranded, and the
 * crew must stop on the mark. Then the pieces the cab and the engines must have by name, and a word for everything the
 * cab can say. Reads off data/, so nothing here moves when the data does.
 *
 *   node tools/check-drive.mjs
 */
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), read = (f) => readFileSync(join(ROOT, f), 'utf8');
const C = JSON.parse(read('data/components.json')), W = C.world, spec = W.drive, places = JSON.parse(read('data/places.json'));
const words = JSON.parse(read('data/tutorial.json')).wayfinding.drive;
const g = { D: { raw: { components: C } }, location: { search: '' } }; g.window = g;
for (const f of ['docs/data/bundle.js', 'docs/js/steam.js', 'docs/js/journey.js', 'docs/js/drive.js', 'docs/js/cab.js']) new Function('window', 'globalThis', 'document', read(f))(g, g, undefined);
const { Drive, Journey, Cab } = g;
let failed = 0, passed = 0;
const check = (name, ok, extra = '') => { if (ok) passed++; else { failed++; console.log(`FAIL ${name}${extra ? ` - ${extra}` : ''}`); } };

/* ---- every railway, driven */
const rails = places.routes.filter((r) => r.ground && r.ground.length);      // a railway can be laid along any road
check('there is a railway to drive', rails.length > 0);
const HEX = Math.sqrt(3) * W.hexRadius, LONG = 34;      // metres to a hex; about the longest train
const players = {
  crew: (r) => { if (r.crew !== 'crew') r.crew = 'crew'; },
  careful: (r) => {
    const e = r.e, c = r.c, stop = (e.v * e.v) / (2 * spec.move.brake * 0.5);
    if (e.fire + e.fed < 0.5) r.shovel();
    if (e.water < 0.5 && !e.filling) r.water();
    const near = r.togo() < stop + 1;
    c.regulator = near || e.v > spec.move.topMps * 0.7 ? 0 : 0.35; c.brake = near ? 0.5 : 0;
    if (near && e.v < 0.3 && r.togo() > 1) { c.brake = 0; c.regulator = 0.25; }
    if (r.togo() < 1) { c.regulator = 0; c.brake = 1; }
  },
  careless: (r) => { const near = r.togo() < 60; r.c.regulator = near && r.e.v > 1.5 ? 0 : r.togo() < 1.5 ? 0 : 1; r.c.brake = near && r.e.v > 1.5 || r.togo() < 1.5 ? 1 : 0; },
};
let longest = { s: 0 };
for (const rt of rails) for (const [who, drive] of Object.entries(players)) for (const slope of [0, 0.05, -0.05]) for (const legsN of [1, Math.min(2, rt.ground.length), rt.ground.length]) {
  const n = rt.ground.length, plan = Array.from({ length: legsN }, (_, k) => Math.floor((n * (k + 1)) / legsN) - Math.floor((n * k) / legsN));
  const tp = { n, plan, total: legsN, legsLeft: legsN }, r = Drive.run({ tp, along: Journey.along, legs: 0, room: (n + 1) * HEX, length: LONG, spec, slopeAt: () => slope });
  let s = 0, nights = 0;
  while (tp.legsLeft > 0 && s < 1800) { drive(r); r.step(0.05); s += 0.05; if (r.due(tp)) { nights++; tp.legsLeft--; } }
  const name = `${rt.id}, ${who}, slope ${slope}, ${legsN} days`;
  check(`${name}: gets there`, r.arrived, `${r.x.toFixed(0)} of ${r.mark.toFixed(0)} m after ${s.toFixed(0)} s`);
  check(`${name}: the same nights as sending it`, nights === legsN, `${nights}`);
  check(`${name}: sums hold`, [r.x, r.e.v, r.e.steam, r.e.water, r.e.fire].every((v) => Number.isFinite(v)) && r.e.steam <= 1.06 && r.e.water <= 1.001 && r.e.fire <= 1.001);
  if (who === 'crew') { check(`${name}: stops on the mark`, Math.abs(r.togo()) <= spec.platform.starsWithinM[0] && r.hit === 0, `${r.togo().toFixed(2)} m, hit ${r.hit.toFixed(2)}`); if (s > longest.s) longest = { s, name }; }
}
/* a trip taken up half way starts where the trader stands */
for (const rt of rails.filter((x) => x.ground.length > 1).slice(0, 3)) {
  const n = rt.ground.length, tp = { n, plan: Array(n).fill(1), total: n, legsLeft: 1 };
  const r = Drive.run({ tp, along: Journey.along, legs: n - 1, room: (n + 1) * HEX, length: LONG, spec });
  check(`${rt.id}: taken up on the last day`, Math.abs(r.hexes() - (n - 1)) < 1e-6);
}

/* ---- the pieces each model must have */
const glb = (file) => { const b = readFileSync(file); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString('utf8')); };
const names = (file) => new Set(glb(file).nodes.map((x) => x.name));
const cab = join(ROOT, 'docs/world', spec.fittings.base, `${spec.fittings.model}.glb`);
check('the cab fittings are there', existsSync(cab));
if (existsSync(cab)) { const has = names(cab); for (const p of ['body', 'regulator', 'brake', 'reverser', 'whistle', 'needle_steam', 'needle_speed', 'door_L', 'door_R', 'fire', 'water', 'glass']) check(`cab fittings: ${p}`, has.has(p)); }
const H = C.vehicleModel.heroes, V = JSON.parse(read('data/vehicles.json')).vehicles.filter((x) => x.mode === 'train');
for (const v of V) {
  const m = H.models[v.id], f = m && join(ROOT, 'docs/world', H.base || 'models/vehicles/', m.next ? 'next/' : '', `${v.id}.glb`);
  if (!f || !existsSync(f)) { check(`${v.id}: model`, false, String(f)); continue; }
  const has = names(f); for (const p of ['eye', 'lean', 'backhead']) check(`${v.id}: ${p}`, has.has(p));
}

/* ---- a word for everything */
const src = read('docs/js/cab.js'), said = [...src.slice(src.indexOf('function advice'), src.indexOf('/** `o`')).matchAll(/'([a-zA-Z]+)'/g)].map((m) => m[1]).concat('stopFirst');
for (const k of said) check(`the cab has words for "${k}"`, !!(words.say && words.say[k]));
for (const k of Drive.CREWS) check(`crew "${k}" has a name`, !!words.crews[k]);
for (const k of Drive.VIEWS) check(`view "${k}" has a name and a place`, !!words.views[k] && !!spec.views[k]);
check('advice reads', Cab.advice({ v: 0, togo: 500, regulator: 0, brake: 1, steam: 0.8, water: 0.7, fire: 0.6, fed: 0 }, spec) === 'start');
for (const s of ['chuff', 'valve', 'whistle', 'brake', 'buffers', 'coal', 'water']) check(`sound ${s}`, !!(spec.sounds[s] && spec.sounds[s].voice));

console.log(`${passed} ok, ${failed} failed. ${rails.length} railways; the crew's longest trip is ${longest.s.toFixed(0)} s (${longest.name}).`);
process.exit(failed ? 1 : 0);
