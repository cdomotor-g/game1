#!/usr/bin/env node
/**
 * Flying an airship (docs/js/fly.js, docs/js/helm.js; components.json world.fly), with no picture: every route in the
 * game flown end to end in every wind by the crew, by a mate minding the height while a plain player steers, and by a
 * careless player who only opens the engine and points at the mast. The nights must fall on the days the trip was always
 * going to take and nobody may be stranded; the crew must always moor softly. Then the pieces the ships must have by
 * name, and a word for everything the panel can say. Reads off data/, so nothing here moves when the data does.
 *
 *   node tools/check-fly.mjs
 */
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), read = (f) => readFileSync(join(ROOT, f), 'utf8');
const C = JSON.parse(read('data/components.json')), W = C.world, spec = W.fly, places = JSON.parse(read('data/places.json'));
const words = JSON.parse(read('data/tutorial.json')).wayfinding.fly || null;
const g = { GameData: { raw: { components: C } }, location: { search: '' } }; g.window = g;
for (const f of ['docs/data/bundle.js', 'docs/js/journey.js', 'docs/js/fly.js', ...(existsSync(join(ROOT, 'docs/js/helm.js')) ? ['docs/js/helm.js'] : [])]) new Function('window', 'globalThis', 'document', read(f))(g, g, undefined);
const { Fly, Journey, Helm } = g;
let failed = 0, passed = 0;
const check = (name, ok, extra = '') => { if (ok) passed++; else { failed++; if (failed < 25) console.log(`FAIL ${name}${extra ? ` - ${extra}` : ''}`); } };

check('flying is switched on by the data, and the address can refuse it', Fly.on() === !!spec.live && (g.location.search = '?fly=off', !Fly.on()) && (g.location.search = '?fly=on', Fly.on()));
g.location.search = '';
if (Helm) check('a hand on the lever leaves the mate minding the height', /r\.crew === 'crew'\) d\.setCrew\('mate'\)/.test(read('docs/js/helm.js')));

const HEX = Math.sqrt(3) * W.hexRadius, wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const steer = (r, T) => {              // a plain player: points the ship at the mast, or down the road
  const du = T.u - r.u, dw = T.w - r.w, d = Math.hypot(du, dw), wd = r.wind(), aim = d < 90 ? Math.atan2(dw, du) : Math.atan2(-r.w * 0.8, 40), crab = Math.asin(Math.max(-0.9, Math.min(0.9, -wd.cross / 9)));
  const e = wrap(aim + crab - r.psi); r.c.wheel = e > 0.08 ? 0.7 : e < -0.08 ? -0.7 : 0; return d;
};
const players = {
  crew: (r) => { r.crew = 'crew'; },
  mate: (r, T) => { r.crew = 'mate'; if (r.moored) return r.rope(); const d = steer(r, T), v = Math.hypot(r.over.u, r.over.w); r.c.back = d < 25 && v > 3; r.c.engine = r.c.back ? 0.8 : d > 60 ? 1 : v < 2.2 ? 0.7 : 0.1; r.rope(); },
  careless: (r, T) => { r.crew = 'me'; if (r.moored) return r.rope(); steer(r, T); r.c.wheel = Math.sign(r.c.wheel); r.c.engine = 1; r.c.gas = r.togo() < 150; if (r.togo() < 14) { r.c.engine = 0; } r.rope(); },
};
const winds = Object.keys(spec.wind.kinds), times = { crew: [], mate: [], careless: [] };
let slow = { s: 0 };
for (const rt of places.routes.filter((r) => r.ground && r.ground.length)) for (const kind of winds) for (const side of [1, -1]) for (const [who, play] of Object.entries(players)) for (const sweeps of [false, true]) for (const far of [15, -60]) for (const legsN of [1, rt.ground.length]) {
  const n = rt.ground.length, K = spec.wind.kinds[kind], plan = Array.from({ length: legsN }, (_, k) => Math.floor((n * (k + 1)) / legsN) - Math.floor((n * k) / legsN));
  const T = { u: (n + 0.4) * HEX, w: far, h: 6.8 }, tp = { n, plan, total: legsN, legsLeft: legsN };
  const r = Fly.run({ tp, along: Journey.along, legs: 0, spec, sweeps, start: { u: 0, w: 15 * side, psi: 1.2 * side, h: 6.8, cup: side > 0 }, target: T, heading: 2, wind: () => ({ kind, along: K.along, cross: K.cross * side }) });
  let s = 0, nights = 0;
  while (tp.legsLeft > 0 && s < 1500) { play(r, T); r.step(0.05); s += 0.05; if (r.due(tp)) { nights++; tp.legsLeft--; } }
  const name = `${rt.id}, ${who}, ${kind} wind, ${side > 0 ? 'one' : 'other'} side, ${sweeps ? 'rowed' : 'engine'}, mast ${far}, ${legsN} days`;
  check(`${name}: gets there`, r.arrived, `u ${r.u.toFixed(0)} w ${r.w.toFixed(0)} h ${r.h.toFixed(0)} of ${T.u.toFixed(0)} after ${s.toFixed(0)} s`);
  check(`${name}: the same nights as sending it`, nights === legsN, `${nights}`);
  check(`${name}: sums hold`, [r.u, r.w, r.h, r.psi, r.v].every(Number.isFinite) && r.h > 5 && r.h <= spec.lift.ceilingM + 1);
  if (who === 'crew') { check(`${name}: moors well`, r.score().stars >= 2, `${JSON.stringify(r.score())} at ${(r.soft || 0).toFixed(2)} m/s, bumps ${r.bumps}`); if (s > slow.s) slow = { s, name }; }
  times[who].push(s / n);
}
/* the town at the far mast: every place a road ends at, in every wind, stands whole and clear of the ship, the hangar and the road */
{
  const f = {}; f.window = f; new Function('window', 'globalThis', 'document', read('docs/js/buildingform.js'))(f, f, undefined);
  const byId = new Map(JSON.parse(read('data/buildings.json')).buildings.map((b) => [b.id, b])), start = JSON.parse(read('data/ports.json')).start, sea = Object.values(start.waterside).flat(), S = spec.town, M = spec.mast, reach = new Map();
  const size = (id) => { if (!reach.has(id)) { let x = 0, z = 0; for (const q of f.BuildingForm.form(byId.get(id), C.buildingModel)) for (const v of q.hull.verts) { x = Math.max(x, Math.abs(v[0])); z = Math.max(z, Math.abs(v[2])); } reach.set(id, Math.hypot(x, z)); } return reach.get(id); };
  for (const rank of [...Object.keys(start.buildingsByRank), 'everything']) for (let k = 0; k < 24; k++) {
    const ranks = Object.keys(start.buildingsByRank), ids = rank === 'everything' ? [...byId.values()].filter((b) => b.model && !sea.includes(b.id)).map((b) => b.id) : ranks.slice(0, ranks.indexOf(rank) + 1).flatMap((x) => start.buildingsByRank[x]);
    const lee = (k / 24) * Math.PI * 2 - Math.PI, mast = { x: M.offRoadM, z: -300 }, side = [0, 1, 2, 3, 4].map((i) => (i * Math.PI) / 4).sort((a, b) => Math.cos(a - lee) - Math.cos(b - lee))[0];
    mast.hangar = { x: mast.x + Math.sin(side) * M.hangarM + M.hangarM * 0.35, z: mast.z + Math.cos(side) * M.hangarM };
    const p = Fly.farTown({ sizes: ids.map(size), mast, berthM: W.airfield.mast.berthM, road: W.road.width / 2, spec: S }), on = p.spots.filter(Boolean), name = `the far town, a ${rank}, wind ${k}`;
    check(`${name}: all of it stands`, on.length === ids.length, `${on.length} of ${ids.length}`);
    check(`${name}: clear of the moored ship`, on.every((q) => Math.hypot(q.x - mast.x, q.z - mast.z) >= W.airfield.mast.berthM + q.r));
    check(`${name}: clear of the hangar and the road`, on.every((q) => Math.hypot(q.x - mast.hangar.x, q.z - mast.hangar.z) >= S.hangarM + q.r - 1e-6 && (q.z <= p.c.z || Math.abs(q.x) >= W.road.width / 2 + q.r)));
    check(`${name}: no two in one place`, on.every((q, i) => on.every((o, j) => j <= i || Math.hypot(q.x - o.x, q.z - o.z) >= q.r + o.r)));
  }
}
/* a trip taken up half way starts where the trader stands */
for (const rt of places.routes.filter((x) => x.ground && x.ground.length > 1).slice(0, 3)) {
  const n = rt.ground.length, tp = { n, plan: Array(n).fill(1), total: n, legsLeft: 1 }, r = Fly.run({ tp, along: Journey.along, legs: n - 1, spec, start: { u: 0, w: 0, psi: 0, h: 6.8 }, target: { u: n * HEX, w: 15, h: 6.8 }, seed: 'x' });
  check(`${rt.id}: taken up on the last day`, Math.abs(r.hexes() - (n - 1)) < 0.01 && !r.due(tp));
}
/* the wind is the die in data/travel.json: every face has a kind, and the same trip always has the same wind */
{ const faces = winds.flatMap((k) => spec.wind.kinds[k].faces).sort(); check('every face of the die is a wind', faces.join() === '1,2,3,4,5,6', faces.join()); check('the same trip, the same wind', JSON.stringify(Fly.windOf(spec, 'a|b', 2)) === JSON.stringify(Fly.windOf(spec, 'a|b', 2)));
  const seen = {}; for (let i = 0; i < 3000; i++) { const w = Fly.windOf(spec, `t${i}`, i % 5); seen[w.face] = (seen[w.face] || 0) + 1; } check('a fair die', Object.values(seen).length === 6 && Math.min(...Object.values(seen)) > 400, JSON.stringify(seen)); }

/* ---- the pieces each ship must have */
const glb = (file) => { const b = readFileSync(file); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString('utf8')); };
const H = C.vehicleModel.heroes;
for (const v of JSON.parse(read('data/vehicles.json')).vehicles.filter((x) => x.mode === 'airship')) {
  const m = H.models[v.id], f = m && join(ROOT, 'docs/world', H.base || 'models/vehicles/', `${v.id}.glb`);
  if (!f || !existsSync(f)) { check(`${v.id}: model`, false, String(f)); continue; }
  const has = new Set(glb(f).nodes.map((x) => x.name)); for (const p of ['helm', 'nose', 'propeller', 'lever-engine', 'lever-ballast', 'lever-gas', 'sandbag-1']) check(`${v.id}: ${p}`, has.has(p));
  check(`${v.id}: something to steer with`, has.has('wheel') || has.has('tiller'));
}
/* ---- a word for everything */
if (words && Helm) {
  const src = read('docs/js/helm.js'), said = [...src.slice(src.indexOf('function advice'), src.indexOf('/* advice ends */')).matchAll(/return '([a-zA-Z]+)'/g)].map((m) => m[1]);
  check('the panel has advice', said.length > 6, String(said.length));
  for (const k of said) check(`words for "${k}"`, !!words.say[k]);
  for (const k of Fly.CREWS) check(`crew "${k}" has a name`, !!words.crews[k]);
  for (const k of Fly.VIEWS) check(`view "${k}" has a name and a place`, !!words.views[k] && !!spec.views[k]);
  for (const k of winds) check(`wind "${k}" has a name`, !!words.winds[k]);
  for (const k of ['soft', 'fair', 'hard', 'bumped']) check(`mooring "${k}" has words`, !!words.stops[k]);
} else check('the panel and its words are there', false);
for (const s of ['bag', 'gas', 'rope', 'fast', 'bump']) check(`sound ${s}`, !!(spec.sounds[s] && spec.sounds[s].voice));

const av = (a) => (a.reduce((x, y) => x + y, 0) / a.length).toFixed(0);
console.log(`${passed} ok, ${failed} failed. Seconds a hex: crew ${av(times.crew)}, mate ${av(times.mate)}, careless ${av(times.careless)}. The crew's longest trip is ${slow.s.toFixed(0)} s (${slow.name}).`);
process.exit(failed ? 1 : 0);
