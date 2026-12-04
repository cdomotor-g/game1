#!/usr/bin/env node
/**
 * Every building as a solid: the STL a 3D printer prints to stand on its tile,
 * from the same parts the 3D world stands up (docs/js/buildingform.js).
 *
 *   node tools/build-models.mjs           write docs/models/buildings/<id>.stl and index.js
 *   node tools/build-models.mjs --check   fail if a model is stale, or breaks a printing rule (CI)
 *   node tools/build-models.mjs --proof   photograph every model to docs/models/proofs/ (git-ignored, needs Chromium)
 *
 * The parts are on each building (data/buildings.json `model`); how a part is
 * made and what a printer can do is data/components.json buildingModel. The
 * footprint is the building's tile - its cells from tools/lib/tiles.mjs and a
 * cell the world hex in millimetres - so a printed building stands on its own
 * tile exactly, and nothing about its size is typed here or on the building.
 *
 * It FAILS, naming the building and the part, when
 *   - a part leaves the tile,
 *   - a face leans out past buildingModel.overhang over nothing, or a part
 *     starts in mid-air (the print would need supports),
 *   - a part is thinner than the printer's smallest feature,
 *   - its room (the inside you walk into on screen) cannot hold what the
 *     building holds - a bed a housed worker, a bench a worker slot, crates
 *     for its storage (components.json buildingModel.interior).
 *
 * THE PRINT STAYS SOLID. The interior is on screen only: it is checked here
 * and summed into index.js, and never written into an STL.
 */
import { readFileSync, writeFileSync, mkdirSync, existsSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { tileSubjects, worldHexMm, centreOf } from './lib/tiles.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const read = (p) => JSON.parse(readFileSync(join(ROOT, p), 'utf8'));
const sandbox = {};
new Function('window', readFileSync(join(ROOT, 'docs/js/buildingform.js'), 'utf8'))(sandbox);
const BF = sandbox.BuildingForm;

const kit = read('data/components.json').buildingModel;
const buildings = read('data/buildings.json').buildings;
const subjects = new Map(tileSubjects(ROOT).map((s) => [s.id, s]));
const hexMm = worldHexMm(ROOT).mm;
const mmPerM = hexMm / kit.cellM;
const OUT = join(ROOT, 'docs/models/buildings');
const args = process.argv.slice(2);
const check = args.includes('--check');

/** Cell centres in stage metres, centroid at the origin: the tile's cells, a cell kit.cellM across flats. */
function footprint(cells) {
  const c = cells.map((x) => centreOf(x, kit.cellM)), mx = c.reduce((s, p) => s + p.x, 0) / c.length, my = c.reduce((s, p) => s + p.y, 0) / c.length;
  return c.map((p) => [round(p.x - mx), round(p.y - my)]);
}
const round = (n) => Math.round(n * 1000) / 1000;
/** In a pointy-top hex of inradius a about c? */
const inHex = (x, z, c, a) => { const dx = Math.abs(x - c[0]), dz = Math.abs(z - c[1]); return dx <= a + 1e-6 && dx * 0.5 + dz * (Math.sqrt(3) / 2) <= a + 1e-6; };

/** The STL: the base (one hexagonal prism a cell) and every solid, millimetres, z up. */
function stl(solids, cells) {
  const tris = [];
  const k = kit.print.footprintInset, a = (kit.cellM / 2) * k, base = kit.print.baseMm;
  const toMm = ([x, y, z]) => [x * mmPerM, -z * mmPerM, y * mmPerM + base];
  for (const c0 of cells) {
    const c = [c0[0] * k, c0[1] * k];
    const ring = Array.from({ length: 6 }, (_, i) => { const t = (Math.PI / 180) * (90 + 60 * i), R = a / Math.cos(Math.PI / 6); return [c[0] + Math.cos(t) * R, c[1] + Math.sin(t) * R]; });
    const h = BF.hull([...ring.map(([x, z]) => [x, -base / mmPerM, z]), ...ring.map(([x, z]) => [x, 0, z])]);
    for (const t of h.tris) tris.push(t.map((i) => toMm(h.verts[i])));
  }
  for (const s of solids) for (const t of s.hull.tris) tris.push(t.map((i) => toMm(s.hull.verts[i])));
  const buf = Buffer.alloc(84 + tris.length * 50);
  buf.write('game1 building - tools/build-models.mjs', 0, 'ascii');
  buf.writeUInt32LE(tris.length, 80);
  let o = 84;
  for (const [p, q, r] of tris) {
    const u = [q[0] - p[0], q[1] - p[1], q[2] - p[2]], v = [r[0] - p[0], r[1] - p[1], r[2] - p[2]];
    const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1;
    for (const x of [...n.map((k) => k / l), ...p, ...q, ...r]) { buf.writeFloatLE(Math.fround(x), o); o += 4; }
    buf.writeUInt16LE(0, o); o += 2;
  }
  return { buf, tris: tris.length };
}

const problems = [];
const index = {};
let stale = 0, written = 0;
mkdirSync(OUT, { recursive: true });
for (const b of buildings) {
  if (!b.model) continue;
  const sub = subjects.get(b.id);
  if (!sub) { problems.push(`${b.id}: has a model but no tile, so no footprint`); continue; }
  const cells = footprint(sub.cells);
  const solids = BF.form(b, kit);
  /* on its tile */
  /* the tile drawn a little smaller about its middle, so the cells still meet */
  const k = kit.print.footprintInset, a = (kit.cellM / 2) * k, inset = cells.map(([x, z]) => [x * k, z * k]);
  for (const s of solids) {
    const out = s.hull.verts.find(([x, , z]) => !inset.some((c) => inHex(x, z, c, a)));
    if (out) { problems.push(`${b.id}: a ${s.part} (${s.mat}) leaves the tile at x ${out[0].toFixed(2)}, z ${out[2].toFixed(2)} m (${sub.shape})`); break; }
  }
  /* prints with no supports */
  for (const p of BF.supportProblems(solids, kit, 0).slice(0, 3)) problems.push(`${b.id}: a ${p.part} (${p.mat}) ${p.island ? 'starts in mid-air' : 'overhangs past the printer'} at ${p.y} m - change the part, never add support`);
  /* nothing too fine to print */
  for (const s of solids) {
    const th = BF.thinness(s);
    if (th * mmPerM < kit.print.minFeatureMm - 1e-6) { problems.push(`${b.id}: a ${s.part} (${s.mat}) is ${(th * mmPerM).toFixed(2)} mm thin, under the ${kit.print.minFeatureMm} mm a printer makes`); break; }
  }
  /* the inside: the room holds what the building holds, and stands within the building */
  const inside = BF.interior(b, kit);
  if (inside) {
    for (const p of inside.problems) problems.push(`${b.id}: its room (${inside.room.w} x ${inside.room.d} m) has ${p} - make the room bigger in its parts, or hold less`);
    /* the room is the body made hollow, so everything in it stands inside that body: the roof is the body's own */
    const body = BF.hull(BF.solids(BF.roomPart(b), kit)[0].pts);
    for (const s of inside.solids.filter((x) => x.role !== 'roof')) {
      if (s.hull.verts.some((v) => !BF.inside(body, v, 1e-4))) { problems.push(`${b.id}: its room's ${s.role} (${s.mat}) stands outside the building's own walls`); break; }
    }
  }
  const { buf, tris } = stl(solids, cells);
  const top = Math.max(...solids.flatMap((s) => s.hull.verts.map((v) => v[1])));
  const room = inside ? { size: [inside.room.w, inside.room.d], high: round(inside.room.h), holds: Object.fromEntries(inside.wants.map((w) => [w.piece, w.n])), ...(inside.outside.length ? { inTheOpen: Object.fromEntries(inside.outside.map((w) => [w.piece, w.n])) } : {}) } : null;
  index[b.id] = { shape: sub.shape, cells, heightM: round(top), heightMm: Math.round((top * mmPerM + kit.print.baseMm) * 10) / 10, triangles: tris, room };
  const path = join(OUT, `${b.id}.stl`);
  if (check) { if (!existsSync(path) || !readFileSync(path).equals(buf)) { console.error(`stale: docs/models/buildings/${b.id}.stl`); stale++; } }
  else { writeFileSync(path, buf); written++; }
}
const idxText = `/* generated by tools/build-models.mjs - do not edit. Each building's footprint (its tile's cells, stage metres), its printed size, and its room on screen (null: no inside). */\nwindow.BuildingModels = ${JSON.stringify({ cellM: kit.cellM, mmPerM: round(mmPerM), hexMm, buildings: index })};\n`;
const idxPath = join(OUT, 'index.js');
if (check) { if (!existsSync(idxPath) || readFileSync(idxPath, 'utf8') !== idxText) { console.error('stale: docs/models/buildings/index.js'); stale++; } }
else writeFileSync(idxPath, idxText);

const missing = buildings.filter((b) => !b.model && subjects.has(b.id)).map((b) => b.id);
if (missing.length) problems.push(`no model yet: ${missing.join(', ')} - every building with a tile gets one`);
for (const p of problems) console.error(`  x ${p}`);
if (problems.length || stale) { console.error(`${problems.length} problem(s), ${stale} stale file(s)${stale ? ': run node tools/build-models.mjs' : ''}`); process.exit(1); }
const rooms = Object.values(index).filter((x) => x.room).length;
console.log(`models: ${Object.keys(index).length} buildings, ${mmPerM.toFixed(2)} mm to the stage metre, a cell ${hexMm} mm; ${rooms} with a room inside (on screen only)${check ? ', current' : `, ${written} STL written to docs/models/buildings/`}`);

if (args.includes('--proof')) await proof();

/** Every model, lit and lined, on one sheet: the page renders them with the world's own code. */
async function proof() {
  let chromium;
  try { ({ chromium } = await import('playwright')); } catch (e) {
    try {
      const { createRequire } = await import('node:module'), { execSync } = await import('node:child_process');
      ({ chromium } = createRequire(join(execSync('npm root -g').toString().trim(), 'x'))('playwright'));
    } catch (e2) { console.error('proof: playwright is not installed here; the models are built, only the photograph is skipped'); return; }
  }
  const dir = join(ROOT, 'docs/models/proofs');
  mkdirSync(dir, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1600, height: 1400 } });
  await p.goto(`file://${join(ROOT, 'docs/models/proof.html')}`);
  await p.waitForFunction(() => window.proofDone === true, null, { timeout: 120000 });
  await p.screenshot({ path: join(dir, 'all.png'), fullPage: true });
  await b.close();
  console.log('proof: docs/models/proofs/all.png');
}
