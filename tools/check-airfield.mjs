#!/usr/bin/env node
/**
 * The airfield beside a town that owns an airship (components.json world.airfield,
 * docs/js/airfield.js), checked with no browser: the mast's cup is as high as the
 * file's and every ship's nose, the ships go through the hangar's doors and stand
 * in it, the pieces that move are in the files, the prints are the ones the
 * models page offers, and - the long part - a field is looked for beside every
 * town on real ground, facing six ways, with none to five other towns round it,
 * and must never stand on a building, a wood, the road, the railway, the water or
 * another field, and must stay on ground you can walk to.
 *
 *   node tools/check-airfield.mjs
 */
import { readFileSync, existsSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const read = (f) => readFileSync(join(ROOT, f), 'utf8');
const C = JSON.parse(read('data/components.json')), W = C.world, P = W.airfield, M = C.vehicleModel.heroes.models, looks = C.townLife.traffic.looks;
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const glb = (f) => { const b = readFileSync(join(ROOT, f)); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString('utf8')); };
const box = (j) => { /* every mesh's own box, carried up its parents */
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
  const go = (i, at) => { const n = j.nodes[i], t = n.translation || [0, 0, 0], p = at.map((v, k) => v + t[k]);
    if (n.mesh !== undefined) for (const q of j.meshes[n.mesh].primitives) { const a = j.accessors[q.attributes.POSITION]; for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], p[k] + a.min[k]); hi[k] = Math.max(hi[k], p[k] + a.max[k]); } }
    for (const c of n.children || []) go(c, p); };
  for (const i of j.scenes[0].nodes) go(i, [0, 0, 0]);
  return { lo, hi };
};

/* ---- the models */
const ships = JSON.parse(read('data/vehicles.json')).vehicles.filter((v) => v.mode === 'airship');
for (const v of ships) {
  const m = M[v.id]; check(`airship card ${v.id} has its model`, !!m); if (!m) continue;
  const f = `docs/world/models/vehicles/${v.id}.glb`; check(`${v.id}: file`, existsSync(join(ROOT, f)));
  const j = glb(f), names = new Set(j.nodes.map((n) => n.name)), b = box(j), nose = (j.nodes.find((n) => n.name === m.nose) || {}).translation || [0, 0, 0];
  check(`${v.id}: every named piece is in it`, [...(m.pieces || []), ...(m.props || []), ...((m.oars || {}).pieces || [])].every((p) => names.has(p)));
  check(`${v.id}: its nose is its foremost point, as long as lengthM says`, Math.abs(b.hi[2] - nose[2]) < 0.35 && Math.abs(b.hi[2] - b.lo[2] - m.lengthM) < 0.4, `${(b.hi[2] - b.lo[2]).toFixed(2)} m`);
  check(`${v.id}: it stands on its own keel`, Math.abs(b.lo[1]) < 0.05);
  check(`${v.id}: it fits the hangar's floor`, (b.hi[2] - b.lo[2]) < P.hangar.halfM[1] * 2 && b.hi[0] - b.lo[0] < P.hangar.halfM[0] * 2 + 2 * 3 && b.hi[1] < 11);
  check(`${v.id}: moored, its keel clears the ground`, P.mast.cupM[1] - nose[1] >= 0.3, `${(P.mast.cupM[1] - nose[1]).toFixed(2)} m`);
}
for (const part of ['mast', 'hangar']) {
  const f = `docs/world/${P.base}${P[part].model}.glb`; check(`${part}: file`, existsSync(join(ROOT, f)));
  const names = new Set(glb(f).nodes.map((n) => n.name)); check(`${part}: every named piece is in it`, P[part].pieces.every((p) => names.has(p)), P[part].pieces.filter((p) => !names.has(p)).join());
}
const page = read('docs/models/index.html');
for (const id of [...ships.map((v) => v.id), P.mast.model, P.hangar.model]) {
  const a = join(ROOT, `docs/models/airfield/${id}.stl`), b = join(ROOT, `tools/blender/airships/print/${id}.stl`);
  check(`${id}: its print is on the models page`, existsSync(a) && page.includes(id) && (!existsSync(b) || readFileSync(a).equals(readFileSync(b))));
}
for (const f of ['docs/world/index.html']) check(`${f} loads airfield.js before world.js`, read(f).indexOf('airfield.js') > 0 && read(f).indexOf('airfield.js') < read(f).indexOf('js/world.js'));

/* ---- a place beside every town */
const shim = {};
for (const f of ['docs/js/ground.js', 'docs/js/airfield.js']) new Function('window', 'document', `with (this) { ${read(f)} }`).call(shim, shim, undefined);
for (const f of readdirSync(join(ROOT, 'docs/world/ground')).filter((x) => x.endsWith('.js'))) new Function('window', read(`docs/world/ground/${f}`))(shim);
const G = shim.Ground, A = shim.Airfield, spec = JSON.parse(read('data/ground.json')), R = W.hexRadius || 42;
const windA = ((W.weather || {}).wind || { directionDeg: 0 }).directionDeg * Math.PI / 180, wind = { x: Math.sin(windA), z: Math.cos(windA) }, road = -Math.PI / 2;
const centre = (k) => ({ x: Math.cos(road + k * Math.PI / 3) * R * Math.sqrt(3), z: Math.sin(road + k * Math.PI / 3) * R * Math.sqrt(3) });
const gv = W.flora.grove, wood = (c, out) => Array.from({ length: 5 }, (_, n) => { const a = out + (gv.arcDeg * Math.PI / 180) * ((n + 0.5) / 5 - 0.5); return { x: c.x + Math.cos(a) * gv.radius * R, z: c.z + Math.sin(a) * gv.radius * R, r: gv.spread + 1 }; });
const tally = { looked: 0, both: 0, mast: 0, none: 0, guests: 0, guestBoth: 0, guestMast: 0, guestNone: 0 }, bare = []; let onto = 0, off = 0, wet = 0, steep = 0;
const every = process.argv.includes('--all') ? 1 : 5; let nth = 0, t0 = 0, worst = 0;
for (const [id, raw] of Object.entries(shim.GroundSites)) for (let turn = 0; turn < 6; turn++) for (let others = 0; others <= 5; others++) {
  if (nth++ % every) continue;
  const plots = [0, 1, 2, 3, 4, 5].slice(0, others + 1).map((k) => (k ? centre(k) : { x: 0, z: 0 }));
  const g = G.unpack(raw), o = { bearing: turn * 60, hexRadius: R, plots }, gr = G.stage(g, spec, o), H = (x, z) => gr.heightAt(x, z), sea = gr.seaY + 0.3;
  const towns = plots.map((c, k) => ({ c, away: k ? Math.atan2(c.z, c.x) : road + Math.PI }));
  const circles = [...towns.map((t) => ({ ...t.c, r: P.townM })), ...towns.flatMap((t) => wood(t.c, t.away))], boxes = [A.box(0, -150, P.roadM, 150, 0), A.box(-9, -20, 9, 50, 0)], pads = [];
  towns.forEach((t, k) => {
    const edge = k ? R * P.besideRadii : R * W.walkRadii - P.edgeM, isWet = (x, z) => H(x, z) < sea || spec.covers[gr.coverAt(x, z)] && spec.covers[gr.coverAt(x, z)].id === 'water';
    t0 = performance.now(); const f = A.site({ c: t.c, away: t.away, edge, wind, circles, boxes, H, wet: isWet, props: P }); worst = Math.max(worst, performance.now() - t0); const rooms = f ? [f.mast.room, ...(f.hangar ? [f.hangar.room] : [])] : [];
    const kind = !f ? 'none' : f.hangar ? 'both' : 'mast';
    if (k) { tally.guests++; tally[`guest${kind[0].toUpperCase()}${kind.slice(1)}`]++; } else { tally.looked++; tally[kind]++; if (kind === 'none') bare.push(`${id} ${turn * 60}/${others}`); }
    for (const b of rooms) {
      if (circles.some((c) => A.outside(b, c.x, c.z) < c.r - 1e-6) || boxes.some((q) => A.touch(b, q)) ) onto++;
      for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const x = b.x + b.c * b.hw * sx + b.s * b.hl * sz, z = b.z - b.s * b.hw * sx + b.c * b.hl * sz; if (Math.hypot(x, z) > edge + 1e-6) off++; if (isWet(b.x + (x - b.x) * 0.8, b.z + (z - b.z) * 0.8)) wet++; }
    }
    if (f) boxes.push(...f.pads);
    if (rooms.length === 2 && A.touch(rooms[0], rooms[1])) onto++;
    if (f) pads.push(...f.pads);
  });
  if (pads.length && turn % 3 === 0 && others % 5 === 0) { const lev = G.stage(g, spec, { ...o, pads }); for (const p of pads) { const hs = [[0, 0], [1, 1], [1, -1], [-1, 1], [-1, -1]].map(([a, b]) => lev.heightAt(p.x + p.c * (p.hw - P.pad.spareM) * a + p.s * (p.hl - P.pad.spareM) * b, p.z - p.s * (p.hw - P.pad.spareM) * a + p.c * (p.hl - P.pad.spareM) * b)); if (Math.max(...hs) - Math.min(...hs) > 0.05) steep++; } }
}
console.log(`     the slowest look took ${worst.toFixed(0)} ms`);
const pc = (a, b) => `${Math.round(100 * a / b)}%`;
check('no field stands on a town, a wood, the road, the railway or another field', onto === 0, `${onto} do`);
check('none reaches past the ground you can walk, or the towns beside you', off === 0, `${off} do`);
check('none stands in water', wet === 0, `${wet} do`);
check('the ground under a mast and a hangar is level', steep === 0, `${steep} are not`);
check('your own town nearly always has room for both', tally.both / tally.looked > 0.8, `both ${pc(tally.both, tally.looked)}, the mast alone ${pc(tally.mast, tally.looked)}, no room ${pc(tally.none, tally.looked)} of ${tally.looked}`);
console.log(`     beside you: both ${pc(tally.guestBoth, tally.guests)}, the mast alone ${pc(tally.guestMast, tally.guests)}, no room ${pc(tally.guestNone, tally.guests)} of ${tally.guests}`);
if (bare.length) console.log(`     no room: ${bare.slice(0, 12).join(', ')}${bare.length > 12 ? ' ...' : ''}`);
if (failed) { console.log(`\n${failed} failed`); process.exit(1); }
console.log('\nall good');
