#!/usr/bin/env node
/**
 * Every sculpted vehicle the game wears (components.json vehicleModel.heroes)
 * against its file: the file is there, every named piece in `pieces` is in it,
 * each wheel carries its radius `r` and is centred on its hub, the front axle
 * holds the front wheels and the pole, and the model's own length and footboard
 * match `lengthM` and `frontM` - the figures the rig is spaced by before the file
 * comes, so a model redrawn longer would otherwise run into the wagon behind it.
 * Every look that names a `hero` must name one that is here, and every engine's
 * `cars` too; a car's loads, lamps and last-only pieces must be in its file, its
 * hitches at its two ends and as high as its engine's, and the longest train at
 * the platform must stand short of the signal. A ship or a barge must have its
 * piles and its light copy, and show the pile that suits its load.
 *
 * Pure node: it reads the glTF's JSON chunk, and puts each train together from
 * those names and places through the page's own code, with no picture drawn.
 *
 *   node tools/check-vehicles.mjs
 */
import { readFileSync, existsSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createContext, runInContext } from 'node:vm';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const C = JSON.parse(readFileSync(join(ROOT, 'data/components.json'), 'utf8'));
const H = C.vehicleModel.heroes || { models: {} };
const looks = C.townLife.traffic.looks;
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const near = (a, b, t) => Math.abs(a - b) <= t;

for (const [look, spec] of Object.entries(looks)) {
  if (spec.hero) check(`look ${look} wears ${spec.hero}`, !!H.models[spec.hero], H.models[spec.hero] ? '' : 'no such model in vehicleModel.heroes');
}

function glb(file) {
  const b = readFileSync(file);
  const len = b.readUInt32LE(12);
  return JSON.parse(b.subarray(20, 20 + len).toString('utf8'));
}

/* every card of the train mode has its engine, named for the card (docs/js/table.js draws one when a town buys a train) */
const V = JSON.parse(readFileSync(join(ROOT, 'data/vehicles.json'), 'utf8')).vehicles;
for (const v of V.filter((x) => x.mode === 'train')) check(`train card ${v.id} has its model`, !!H.models[v.id]);

for (const [id, m] of Object.entries(H.models)) {
  const file = join(ROOT, 'docs/world', H.base || 'models/vehicles/', `${id}.glb`);
  if (!existsSync(file)) { check(`${id}: file`, false, `${file} missing`); continue; }
  const j = glb(file), byName = new Map(j.nodes.map((n, i) => [n.name, Object.assign({ i }, n)]));
  for (const p of m.pieces || []) check(`${id}: piece ${p}`, byName.has(p));
  const box = (n) => {
    if (n.mesh === undefined) return null;
    let lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
    for (const p of j.meshes[n.mesh].primitives) {
      const a = j.accessors[p.attributes.POSITION];
      lo = lo.map((v, k) => Math.min(v, a.min[k])); hi = hi.map((v, k) => Math.max(v, a.max[k]));
    }
    return { lo, hi };
  };
  for (const w of [...byName.keys()].filter((k) => /^wheel_/.test(k))) {
    const n = byName.get(w);
    if (!n) continue;
    const r = n.extras && n.extras.r, b = box(n);
    check(`${id}: ${w} radius`, typeof r === 'number' && r > 0, `r = ${r}`);
    if (b && r) {
      const cy = (b.lo[1] + b.hi[1]) / 2, cz = (b.lo[2] + b.hi[2]) / 2, half = (b.hi[1] - b.lo[1]) / 2;
      check(`${id}: ${w} on its hub`, near(cy, 0, 0.02) && near(cz, 0, 0.02) && near(half, r, 0.03), `centre ${cy.toFixed(3)}, ${cz.toFixed(3)}; half height ${half.toFixed(3)} against r ${r}`);
    }
  }
  const ax = byName.get('front_axle');
  if (ax) {
    const kids = (ax.children || []).map((i) => j.nodes[i].name);
    check(`${id}: front axle holds the front wheels and the pole`, ['wheel_FL', 'wheel_FR', 'pole'].every((k) => kids.includes(k)), kids.join(', '));
  }
  const body = byName.get('body'), bb = body && box(body);
  if (bb) {
    const t = body.translation || [0, 0, 0], front = bb.hi[2] + t[2], back = bb.lo[2] + t[2];
    check(`${id}: footboard frontM`, near(front, m.frontM, 0.03), `file ${front.toFixed(2)}, data ${m.frontM}`);
    check(`${id}: lengthM`, near(front - back, m.lengthM, 0.05), `file ${(front - back).toFixed(2)}, data ${m.lengthM}`);
  }
}

/* the fishing boat (docs/js/fishing.js): the marks people stand and climb at, and her own length, stem to stern, in the hull's own mesh */
for (const [id, m] of Object.entries(H.models)) {
  const file = join(ROOT, 'docs/world', H.base, `${id}.glb`);
  if (!m.marks || !existsSync(file)) continue;
  const j = glb(file), names = new Set(j.nodes.map((n) => n.name));
  for (const p of m.marks) check(`${id}: mark ${p}`, names.has(p));
  const hull = j.nodes.find((n) => n.name === id && n.mesh !== undefined);
  if (hull) {
    let lo = Infinity, hi = -Infinity;
    for (const p of j.meshes[hull.mesh].primitives) { const a = j.accessors[p.attributes.POSITION]; lo = Math.min(lo, a.min[2]); hi = Math.max(hi, a.max[2]); }
    check(`${id}: lengthM`, near(hi - lo, m.lengthM, 0.25), `file ${(hi - lo).toFixed(2)}, data ${m.lengthM}`);
  }
}
const FISH = C.world.fish, sea = JSON.parse(readFileSync(join(ROOT, 'data/sea.json'), 'utf8')).catch.byHand;
if (FISH) {
  const tray = new Set((H.models[FISH.gear.model] || {}).pieces || []);
  for (const f of new Set([...Object.values(sea.fish).flatMap((g) => Object.values(g)), sea.big.fish])) check(`fishing: ${f} is on the gear tray`, tray.has(`fish-${f}`));
}

/* what each engine pulls (`cars`), and what a carriage or wagon names of itself */
const goods = new Set(JSON.parse(readFileSync(join(ROOT, 'data/commodities.json'), 'utf8')).commodities.map((x) => x.id));
const nodeOf = (id, name) => { const f = join(ROOT, 'docs/world', H.base, `${id}.glb`); return existsSync(f) ? glb(f).nodes.find((n) => n.name === name) : null; };
let longest = 0;
for (const v of V.filter((x) => x.mode === 'train' && H.models[x.id])) {
  const m = H.models[v.id], cars = m.cars || [];
  check(`${v.id}: pulls its own train`, cars.length > 0 && cars.every((c) => H.models[c]), cars.join(', '));
  longest = Math.max(longest, m.lengthM + cars.reduce((a, c) => a + ((H.models[c] || {}).lengthM || 0), 0));
}
for (const id of new Set(Object.values(H.models).flatMap((m) => m.cars || []))) {
  const m = H.models[id];
  if (!m) continue;
  for (const p of [...(m.lastOnly || []), ...Object.keys(m.loads || {}), ...Object.keys(m.glows || {})]) check(`${id}: ${p}`, !!nodeOf(id, p));
  const f = nodeOf(id, 'hitch_front'), b = nodeOf(id, 'hitch_back');
  check(`${id}: a hitch at each end, the same height`, f && b && near((f.translation || [])[2] || 0, 0, 0.05) && near((b.translation || [])[2] || 0, -m.lengthM, 0.05) && near(f.translation[1], b.translation[1], 0.02));
  if (m.loads) check(`${id}: its loads name real goods, and one takes the rest`, Object.values(m.loads).flat().every((g) => g === '*' || goods.has(g)) && Object.values(m.loads).filter((l) => l.includes('*')).length === 1);
}
for (const [id, m] of Object.entries(H.models)) for (const l of Object.keys(m.lamps || {})) check(`${id}: lamp ${l}`, !!nodeOf(id, l));
{
  const S = C.world.station, nose = S.endZ - S.bufferGapM - longest, G = S.props.models['railway-signal'];
  check('the longest train at the platform stands short of the signal', nose - G.z >= 1, `${longest.toFixed(1)} m of train, nose at ${nose.toFixed(1)}, signal at ${G.z}`);
}

/* what floats: its piles and its light copy are in the file, the pile it shows follows the load, and with ?sculpt=off it is the built hull */
const BOATS = [...new Set([...Object.values(looks).filter((l) => l.shape === 'hull').map((l) => l.hero), ...V.filter((x) => ['ship', 'barge'].includes(x.mode)).map((x) => x.id)])].filter((id) => H.models[id]);
for (const id of BOATS) {
  const m = H.models[id], j = glb(join(ROOT, 'docs/world', H.base, `${id}.glb`)), at = (n) => j.nodes.find((x) => x.name === n);
  const tris = (n) => (n.mesh === undefined ? 0 : j.meshes[n.mesh].primitives.reduce((k, p) => k + j.accessors[p.indices].count / 3, 0)) + (n.children || []).reduce((k, i) => k + tris(j.nodes[i]), 0);
  for (const p of new Set(Object.values(m.loads || {}))) check(`${id}: ${p}`, !!at(p));
  check(`${id}: a light copy for far off`, !!at(`${id}-far`) && tris(at(`${id}-far`)) < 1500, at(`${id}-far`) ? `${tris(at(`${id}-far`))} triangles` : '');
  check(`${id}: how long, high and wide it is`, m.lengthM > 0 && m.heightM > 0 && m.beamM > 0);
}

/* what stands beside the railway (docs/js/trackside.js): every file, every piece and point the data names, and its print */
const props = C.world.station.props;
for (const [id, m] of Object.entries(props.models)) {
  const file = join(ROOT, 'docs/world', props.base, `${id}.glb`);
  if (!existsSync(file)) { check(`${id}: file`, false, `${file} missing`); continue; }
  const names = new Set(glb(file).nodes.map((n) => n.name));
  const wants = new Set([...(m.pieces || []), ...Object.keys(m.lamps || {}), ...(m.arm ? [m.arm.piece] : []), ...(m.board ? [m.board.at] : [])]);
  for (const p of wants) check(`${id}: ${p}`, names.has(p));
}
for (const kind of ['railway', 'ships', 'boats']) for (const f of readdirSync(join(ROOT, `tools/blender/${kind}/print`)).filter((x) => x.endsWith('.stl'))) {
  const PRINTS = join(ROOT, `tools/blender/${kind}/print`), copy = join(ROOT, 'docs/models', kind, f);
  check(`${f}: the models page has this print`, existsSync(copy) && readFileSync(copy).equals(readFileSync(join(PRINTS, f))));
}

/* the trains themselves, put together by the page's own code (docs/js/vehicleform.js) with each file's pieces but no meshes:
   the right cars wear their models wherever the files arrive in the order, end to end, on wheels that roll, with the tail lamps on
   the last alone and the pile that suits the load; with ?sculpt=off the built train stays as long */
function yard(search, lateFirst) {
  const ctx = { console, Math, setTimeout, URLSearchParams, location: { search }, document: {} };
  ctx.window = ctx.self = ctx.globalThis = ctx; createContext(ctx);
  for (const f of ['docs/world/vendor/three.min.js', 'docs/data/bundle.js', 'docs/js/data.js', 'docs/js/traffic.js', 'docs/js/vehicleform.js']) runInContext(readFileSync(join(ROOT, f), 'utf8'), ctx, { filename: f });
  const T = ctx.THREE, waiting = [];
  ctx.Trackside = { glow: () => { const o = new T.Object3D(); o.material = { opacity: 0 }; o.visible = false; return o; } };
  T.GLTFLoader = class { load(url, ok) {
    const j = glb(join(ROOT, 'docs/world', url)), mat = new T.MeshStandardMaterial();
    const nodes = j.nodes.map((n) => { const o = n.mesh === undefined ? new T.Object3D() : new T.Mesh(new T.BufferGeometry(), mat); o.name = n.name; o.position.set(...(n.translation || [0, 0, 0])); o.userData = { ...(n.extras || {}) }; return o; });
    const scene = new T.Group(), kids = new Set();
    j.nodes.forEach((n, i) => (n.children || []).forEach((k) => { nodes[i].add(nodes[k]); kids.add(k); }));
    nodes.forEach((o, i) => { if (!kids.has(i)) scene.add(o); });
    waiting.push(() => ok({ scene }));
  } };
  return { ctx, T, arrive: () => { const w = lateFirst ? waiting.reverse() : waiting; while (w.length) w.shift()(); } };
}
const trains = V.filter((x) => x.mode === 'train' && H.models[x.id]);
for (const lateFirst of [false, true]) {
  const y = yard('', lateFirst);
  for (const { id } of trains) {
    const m = H.models[id], want = m.lengthM + m.cars.reduce((a, c) => a + H.models[c].lengthM, 0), say = `${id}${lateFirst ? ', files in the other order' : ''}`;
    const g = y.ctx.Traffic.vehicle(y.T, { ...looks.train, hero: id }, { load: { coal: 2, logs: 5 } }), v = g.userData.vehicle, before = v.length;
    y.arrive();
    check(`${say}: as long as its models, before the files and after`, near(before, want, 0.001) && near(v.length, want, 0.001), `${v.length.toFixed(2)} m`);
    check(`${say}: every one wears its model`, (v.worn || []).slice().sort().join() === [id, ...m.cars].sort().join());
    const seen = (o) => { for (let q = o; q; q = q.parent) if (!q.visible) return false; return true; };
    const n = [id, ...m.cars].reduce((a, c) => a + glb(join(ROOT, 'docs/world', H.base, `${c}.glb`)).nodes.filter((x) => /^wheel_/.test(x.name)).length, 0);
    const was = v.wheels.map((w) => w.rotation.x); y.ctx.VehicleForm.animate(g, 0.1, 3);
    check(`${say}: every wheel you see rolls, and no other`, v.wheels.length === n && v.wheels.every((w, i) => seen(w) && w.rotation.x > was[i]), `${v.wheels.length} of ${n}`);
    /* hitches meet: the back of one is the front of the next, at one height */
    g.updateMatrixWorld(true);
    const at = (name) => { const l = []; g.traverse((o) => { if (o.name === name && seen(o)) l.push(o.getWorldPosition(new y.T.Vector3())); }); return l.sort((a, b) => b.z - a.z); };
    const fronts = at('hitch_front').slice(1), backs = at('hitch_back').slice(0, -1);
    check(`${say}: coupled end to end`, fronts.length === m.cars.length && fronts.every((f, i) => near(f.z, backs[i].z, 0.1)), fronts.map((f, i) => (backs[i].z - f.z).toFixed(2)).join(', '));
    const tails = at('tail_lamps').length, last = H.models[m.cars[m.cars.length - 1]];
    check(`${say}: tail lamps on the last alone`, tails === ((last.lastOnly || []).includes('tail_lamps') ? 1 : 0));
    const piles = []; g.traverse((o) => { if (/^load_/.test(o.name) && seen(o)) piles.push(o.name); });
    check(`${say}: the truck shows its load`, piles.join() === (m.cars.some((c) => H.models[c].loads) ? 'load_logs' : ''), piles.join());
    y.ctx.VehicleForm.light(y.T, g, 1, new y.T.Vector3(5, 2, 5));
    check(`${say}: its lamps come up after dark`, v.lamps.length > 0 && v.lamps.every((l) => l.visible) && v.glows.every((x) => x.emissiveIntensity > 0), `${v.lamps.length} lamps`);
  }
  const g = y.ctx.Traffic.vehicle(y.T, { ...looks.train, hero: 'old-smoke' }, { load: {} }); y.arrive(); let pile = 0;
  g.traverse((o) => { if (/^load_/.test(o.name) && o.visible) pile++; });
  check('an empty truck shows its floor', pile === 0);
}
{
  const y = yard('', false), off = yard('?sculpt=off', false), trial = yard('?fish=on', false);
  const spec = (id) => ({ ...(Object.values(looks).find((l) => l.hero === id) || looks.ship), hero: id }), seen = (o) => { for (let q = o; q; q = q.parent) if (!q.visible) return false; return true; };
  for (const id of BOATS) {
    const w = H.models[id].with;                                       // a boat waiting for a yes sails only on the screen that asks for it
    if (w && !C.world[w].live) { const g = y.ctx.Traffic.vehicle(y.T, spec(id), {}); y.arrive(); check(`${id}: put away until ${w} is on`, !(g.userData.vehicle && g.userData.vehicle.worn)); }
    const yy = w ? trial : y, L = H.models[id].loads || {}, piles = [...new Set(Object.values(L))];
    for (const hold of [null, 'half', 'full']) {
      const g = yy.ctx.Traffic.vehicle(yy.T, spec(id), { hold }); yy.arrive(); const out = [];
      g.traverse((o) => { if (piles.includes(o.name) && seen(o)) out.push(o.name); });
      check(`${id}: ${hold || 'empty'}, it wears its model and shows the right pile`, (g.userData.vehicle.worn || []).join() === id && out.join() === (hold && L[hold] ? L[hold] : ''), out.join() || 'bare deck');
    }
    const g = off.ctx.Traffic.vehicle(off.T, spec(id), { hold: 'full' }); off.arrive();
    check(`${id}: ?sculpt=off keeps the built hull`, !(g.userData.vehicle && (g.userData.vehicle.worn || []).length));
  }
}
{
  const y = yard('?sculpt=off'), g = y.ctx.Traffic.vehicle(y.T, { ...looks.train, hero: 'reach-flyer' }, {}); y.arrive();
  check('?sculpt=off keeps the built train', !(g.userData.vehicle.worn || []).length && g.userData.vehicle.wheels.length > 0);
}

console.log(failed ? `\n${failed} failed.` : '\nAll sculpted vehicles and the pieces beside the railway check out.');
process.exit(failed ? 1 : 0);
