#!/usr/bin/env node
/**
 * Every sculpted vehicle the game wears (components.json vehicleModel.heroes)
 * against its file: the file is there, every named piece in `pieces` is in it,
 * each wheel carries its radius `r` and is centred on its hub, the front axle
 * holds the front wheels and the pole, and the model's own length and footboard
 * match `lengthM` and `frontM` - the figures the rig is spaced by before the file
 * comes, so a model redrawn longer would otherwise run into the wagon behind it.
 * Every look that names a `hero` must name one that is here.
 *
 * Pure node: it reads the glTF's JSON chunk and nothing else.
 *
 *   node tools/check-vehicles.mjs
 */
import { readFileSync, existsSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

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

/* what stands beside the railway (docs/js/trackside.js): every file, every piece and point the data names, and its print */
const props = C.world.station.props;
for (const [id, m] of Object.entries(props.models)) {
  const file = join(ROOT, 'docs/world', props.base, `${id}.glb`);
  if (!existsSync(file)) { check(`${id}: file`, false, `${file} missing`); continue; }
  const names = new Set(glb(file).nodes.map((n) => n.name));
  const wants = new Set([...(m.pieces || []), ...Object.keys(m.lamps || {}), ...(m.arm ? [m.arm.piece] : []), ...(m.board ? [m.board.at] : [])]);
  for (const p of wants) check(`${id}: ${p}`, names.has(p));
}
const PRINTS = join(ROOT, 'tools/blender/railway/print');
for (const f of readdirSync(PRINTS).filter((x) => x.endsWith('.stl'))) {
  const copy = join(ROOT, 'docs/models/railway', f);
  check(`${f}: the models page has this print`, existsSync(copy) && readFileSync(copy).equals(readFileSync(join(PRINTS, f))));
}

console.log(failed ? `\n${failed} failed.` : '\nAll sculpted vehicles and the pieces beside the railway check out.');
process.exit(failed ? 1 : 0);
