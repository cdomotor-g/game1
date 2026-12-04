#!/usr/bin/env node
/**
 * What the maps teach at every place the online game can stand at (GOOD-TO-GREAT 8.2), and
 * which places have no note of their own yet - only their region's - so one can be written.
 *
 * It reads the same docs/js/learn.js the 3D world's journal reads, over the same bundle and the
 * same list of grounds, so this list and the journal cannot disagree. A note is written in the
 * map's commission (`commission.earth.places[].note`, or a lesson in `commission.earth.lessons`)
 * and the board regrown with tools/draw-map.mjs; never typed into a page.
 *
 *   node tools/learn-list.mjs            every place and its notes, then the places wanting one
 *   node tools/learn-list.mjs --wanting  only the places wanting one
 *   node tools/learn-list.mjs --check    fail if a place no Earth board reaches, or a note with no words (CI)
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/world/ground/index.js', 'docs/js/atlas.js', 'docs/js/learn.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { GameData: D, Learn: L, GroundIndex: G } = shim;
const onlyWanting = process.argv.includes('--wanting');
const check = process.argv.includes('--check');

const all = L.places(D, G);
if (check) {
  let bad = 0;
  for (const p of L.places(D, G)) {
    const notes = L.notesAt(D, p.earth, p.id);
    if (!notes.length) { console.error(`learn: ${p.name} (${p.id}) is on no Earth board, so it teaches nothing`); bad++; }
    for (const n of notes) if (!String(n.title || '').trim() || !String(n.text || '').trim()) { console.error(`learn: ${n.key} has no words`); bad++; }
  }
  const want = L.wanting(D, G).length;
  console.log(`learn: ${L.places(D, G).length} places, every one with a note; ${want} with only their region's (node tools/learn-list.mjs --wanting)`);
  process.exit(bad ? 1 : 0);
}
if (!onlyWanting) {
  for (const p of all) {
    const notes = L.notesAt(D, p.earth, p.id);
    console.log(`${p.name} (${p.id}, ${p.earth.lat}, ${p.earth.lon})`);
    for (const n of notes) console.log(`    ${n.kind.padEnd(6)} ${n.mapName}: ${n.title}`);
    if (!notes.length) console.log('    nothing: no Earth board reaches it');
  }
  console.log('');
}
const want = L.wanting(D, G);
console.log(`${all.length} places; ${all.length - want.length} with a note of their own, ${want.length} with only their region's:`);
for (const p of want) console.log(`  ${p.name} (${p.id}) - ${L.notesAt(D, p.earth, p.id).map((n) => n.title).join(', ') || 'no note at all'}`);
