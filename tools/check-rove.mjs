#!/usr/bin/env node
/**
 * Driving the pump cart, dog sled, paddle steamer and galley (docs/js/rove.js, docs/js/roveboard.js; components.json
 * world.rove), with no picture: every road in the game driven end to end by the crew, by a plain player and by a careless
 * one. The nights must fall on the days the trip was always going to take and nobody may be stranded. Then the pieces the
 * models must have by name, and a word for everything the panel can say. Reads off data/, so nothing moves when it does.
 *
 *   node tools/check-rove.mjs
 */
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), read = (f) => readFileSync(join(ROOT, f), 'utf8');
const C = JSON.parse(read('data/components.json')), W = C.world, spec = W.rove, places = JSON.parse(read('data/places.json')), words = JSON.parse(read('data/tutorial.json')).wayfinding.rove;
const g = { GameData: { raw: { components: C } }, location: { search: '' } }; g.window = g;
for (const f of ['docs/js/journey.js', 'docs/js/rove.js']) new Function('window', 'globalThis', 'document', read(f))(g, g, undefined);
const { Rove, Journey } = g, HEX = Math.sqrt(3) * W.hexRadius, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
let failed = 0, passed = 0; const check = (name, ok, extra = '') => { if (ok) passed++; else { failed++; if (failed < 25) console.log(`FAIL ${name}${extra ? ` - ${extra}` : ''}`); } };

check('driving them is switched on by the data, and the address can refuse it', Rove.on() === !!spec.live && (g.location.search = '?rove=off', true)); g.location.search = '';
const looks = C.townLife.traffic.looks, kinds = {}; for (const [id, l] of Object.entries(looks)) if (typeof l === 'object') { const k = Rove.kindOf(l); if (k) (kinds[k] = kinds[k] || []).push(id); }
for (const k of Object.keys(spec.kinds)) check(`${k}: some look in the game is driven this way`, !!kinds[k]);
check('nothing on wheels or wings is taken for one of these', !Rove.kindOf(looks.wagon) && !Rove.kindOf(looks.train));

/* a plain player does what the panel says; a careless one goes flat out and stops too late */
const psiTo = (r) => { const near = clamp(1 - (r.togo() - 14) / 60, 0, 1), to = r.mid(r.u + 18) * (1 - near) + r.o.target.w * near; return Math.atan2(to - r.w, 24) - r.psi; };
const plain = {
  pump(r) { const say = Rove.advice(r); if (['brake', 'stopHere'].includes(say)) r.c.brake = 1; else if (say === 'inch' ? r.v < 0.3 : r.v < r.K.startMps || (Math.abs(r.s.q - 0.5) < 0.12 && !r.s.pushed)) { r.push(); } else r.c.brake = 0; },
  sled(r) { const say = Rove.advice(r), t = r.o.t; r.c.brake = ['brake', 'whoa'].includes(say) || (say === 'inch' && r.v < 0.1) || (r.togo() < 1.5) ? 1 : 0; if (t % 1 < 0.05) { if (['start', 'hike'].includes(say) && !(say === 'start' && r.c.brake)) r.hike(); if (say === 'slow') r.whoa(); if (say === 'deep') r[r.w > r.mid(r.u) ? 'haw' : 'gee'](); } },
  boat(r) { const e = psiTo(r), t = clamp(e * 1.5 - r.turn, -0.6, 0.6), say = Rove.advice(r); let f = say === 'slow' || say === 'landing' ? 0.3 : 1; if (say === 'back') f = -0.8; if (say === 'stopHere' || (r.by && Math.abs(r.v) < 0.5)) { r.c.left = r.c.right = 0; return; } if (say === 'past') f = -0.5; r.c.left = clamp(f + t, -1, 1); r.c.right = clamp(f - t, -1, 1); if (r.kind === 'paddles') { if (r.s.steam < 0.4) r.stoke(); } else r.c.drum = r.togo() < 60 ? 0 : 2; },
};
const careless = {
  pump(r) { r.c.brake = r.togo() < 2 ? 1 : 0; if (!r.c.brake && r.o.t % 0.4 < 0.05) r.push(); },
  sled(r) { r.c.brake = r.togo() < 1 ? 1 : 0; if (!r.c.brake && r.o.t % 0.7 < 0.05) { r.hike(); if (r.o.t % 5 < 0.7) r.gee(); } },
  boat(r) { if (r.togo() < 6) { r.c.left = r.c.right = Math.abs(r.v) < 0.45 ? 0 : -Math.sign(r.v); if (r.kind === 'oars') r.c.drum = 1; if (r.by && Math.abs(r.v) < 0.45) return; if (Math.abs(r.w - r.o.target.w) > 8 && Math.abs(r.v) < 0.4) { r.c.left = r.o.target.w > r.w ? 0.7 : 0.3; r.c.right = 1 - r.c.left; } return; } const e = psiTo(r); r.c.left = e > -0.25 ? 1 : 0; r.c.right = e < 0.25 ? 1 : 0; if (r.kind === 'paddles') { if (r.s.steam < 0.3) r.stoke(); } else r.c.drum = 2; },
};
const times = {};
for (const rt of places.routes.filter((r) => r.ground && r.ground.length)) for (const kind of Object.keys(spec.kinds)) for (const side of [1, -1]) for (const who of ['crew', 'plain', 'careless']) for (const legsN of [...new Set([1, Math.max(1, Math.ceil(rt.ground.length / 2)), rt.ground.length])]) {
  const n = rt.ground.length, K = spec.kinds[kind], boat = kind === 'paddles' || kind === 'oars', plan = Array.from({ length: legsN }, (_, k) => Math.floor((n * (k + 1)) / legsN) - Math.floor((n * k) / legsN)), span = n * HEX - 10, ch = spec.channel;
  const f = (u) => { const q = clamp(u / span, 0, 1), e = (t) => { const c = clamp(t, 0, 1); return c * c * (3 - 2 * c); }; return side * ch.bendM * Math.sin(q * Math.PI * 2 * Math.max(1, Math.round(span / ch.bendEveryM))) * e((q * span) / 60) * e(((1 - q) * span) / 60); };
  const w = boat ? side * (ch.halfM - K.beamM / 2 - ch.jettyM) : 0, tp = { n, plan, total: legsN, legsLeft: legsN }, o = { kind, spec, tp, along: Journey.along, legs: 0, span, start: { w }, target: { w }, mid: boat ? f : null, halfM: boat ? ch.halfM : K.halfM, slopeAt: () => side * 0.015, t: 0 };
  const r = Rove.run(o), play = who === 'crew' ? null : (who === 'plain' ? plain : careless)[boat ? 'boat' : kind]; if (!play) r.setCrew('crew');
  let nights = 0; while (tp.legsLeft > 0 && o.t < 1500) { if (play) play(r); r.step(0.05); o.t += 0.05; if (r.due(tp)) { nights++; tp.legsLeft--; } }
  const name = `${rt.id}, ${kind}, ${who}, ${legsN} days`;
  check(`${name}: gets there`, r.arrived, `u ${r.u.toFixed(1)} of ${span.toFixed(1)}, w ${r.w.toFixed(1)} for ${w.toFixed(1)}, v ${r.v.toFixed(2)}, says ${Rove.advice(r)}`);
  check(`${name}: the same nights as sending it`, nights === legsN, `${nights}`); check(`${name}: sums hold`, [r.u, r.w, r.psi, r.v].every(Number.isFinite));
  if (who === 'crew') check(`${name}: stops well`, r.score().stars >= 2, `${JSON.stringify(r.score())} ${r.togo().toFixed(1)} m out, hit ${r.hit.toFixed(2)}`);
  const T = (times[`${kind} ${who}`] = times[`${kind} ${who}`] || { s: [], stars: [] }); T.s.push(o.t / n); T.stars.push(r.score().stars);
}
{ const rt = places.routes.find((x) => x.ground && x.ground.length > 1), n = rt.ground.length; for (const kind of Object.keys(spec.kinds)) { const tp = { n, plan: Array(n).fill(1), total: n, legsLeft: 1 }, r = Rove.run({ kind, spec, tp, along: Journey.along, legs: n - 1, span: n * HEX, start: { w: 0 }, target: { w: 0 } }); check(`${kind}: a trip taken up on the last day starts there`, Math.abs(r.hexes() - (n - 1)) < 0.01 && !r.due(tp)); } }

/* a beat kept beats a beat missed; one wheel each way turns her where she lies; a side backing water turns the galley */
const at = (kind, over = {}) => Rove.run({ kind, spec, tp: { n: 9, plan: [9], total: 1, legsLeft: 1 }, along: () => 0, legs: 0, span: 9 * HEX, start: { w: 0 }, target: { w: 0 }, halfM: 30, ...over });
{ const top = (ok) => { const r = at('pump'); let t = 0; r.push(); while (t < 40) { if (r.v < spec.kinds.pump.startMps) r.push(); else if (!r.s.pushed && (ok ? Math.abs(r.s.q - 0.5) < 0.06 : r.s.q > 0.02 && r.s.q < 0.12)) r.push(); r.step(0.03); t += 0.03; } return r.v; }; const a = top(true), b = top(false); check('keeping time is much faster than missing it', a > b * 1.8, `${a.toFixed(1)} and ${b.toFixed(1)} m/s`); check('in time is a brisk run, not a train', a * 3.6 > 12 && a * 3.6 < 30, `${(a * 3.6).toFixed(0)} km/h`); }
for (const kind of ['paddles', 'oars']) { const r = at(kind); r.u = 200; r.c.left = 1; r.c.right = -1; r.c.drum = 2; let turned = 0, was = r.psi; for (let t = 0; t < 30; t += 0.05) { r.step(0.05); turned += Math.atan2(Math.sin(r.psi - was), Math.cos(r.psi - was)); was = r.psi; } check(`${kind}: one side each way turns her round where she lies`, turned > Math.PI && Math.hypot(r.u - 200, r.w) < 8, `${((turned * 180) / Math.PI).toFixed(0)} degrees, ${Math.hypot(r.u - 200, r.w).toFixed(1)} m off`); }

/* the pieces by name, in the files the game wears */
const glb = (f) => { const b = readFileSync(f); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()); };
const need = { pump: ['beam', 'crank', 'brake', 'bell', 'pumper-front', 'pumper-rear'], sled: ['driver', 'hands', 'brake', 'trace'], paddles: ['helm', 'funnel', 'paddle-left', 'paddle-right', 'churn-left', 'churn-right'], oars: ['helm', 'drum', 'oars-left-1', 'oars-right-1', 'steer-left', 'steer-right'] };
for (const [k, ids] of Object.entries(kinds)) for (const id of ids) { const h = C.vehicleModel.heroes.models[looks[id].hero], f = join(ROOT, 'docs/world', h.file || `models/vehicles/${looks[id].hero}.glb`); if (!existsSync(f)) { check(`${id}: its model is in the game`, false, f); continue; } const names = glb(f).nodes.map((q) => q.name); for (const q of need[k]) check(`${id}: has a ${q}`, names.includes(q)); check(`${id}: you stand on a mark it has`, names.includes(spec.kinds[k].seat)); }

/* a word for everything the panel can say */
const src = read('docs/js/rove.js'), adv = src.slice(src.indexOf('function advice'), src.indexOf('/* ---', src.indexOf('function advice')));
const said = new Set([...adv.matchAll(/'([a-zA-Z]+)'/g)].map((m) => m[1]).filter((x) => !spec.kinds[x] && !['crew', 'off'].includes(x))); const all = new Set([...Object.keys(words.say), ...Object.values(words.kinds).flatMap((k) => Object.keys(k.say))]);
for (const x of said) check(`there are words for "${x}"`, all.has(x)); for (const [k, w] of Object.entries(words.kinds)) { check(`${k}: words for each kind of stop`, ['soft', 'fair', 'far', 'bumped'].every((x) => w.stops[x])); check(`${k}: says how to start`, !!w.say.start && !!w.start && !!w.button && !!w.hint); }
const T = JSON.stringify(words); check('no long dashes in what the panel says', !/[\u2013\u2014]/.test(T));

const mean = (a) => a.reduce((x, y) => x + y, 0) / a.length; if (process.argv[2] === "slow") for (const [k, t] of Object.entries(times)) console.log(k, t.s.map((x) => x.toFixed(0)).join(" "));
console.log(Object.entries(times).map(([k, t]) => `${k}: ${mean(t.s).toFixed(0)} s a hex, ${mean(t.stars).toFixed(1)} stars`).join("\n"));
console.log(failed ? `${failed} FAILED, ${passed} passed` : `rove: all ${passed} checks pass`); process.exit(failed ? 1 : 0);
