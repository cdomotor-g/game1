#!/usr/bin/env node
/**
 * Where a town can be founded in the online game (GOOD-TO-GREAT 8.1, Play where you live): every
 * real place the 3D world has ground for, whether the table can start a game there, and what each
 * one still needs. It reads the same Learn.starts (docs/js/learn.js) the start sheet reads, so the
 * two cannot disagree.
 *
 *   node tools/start-places.mjs
 *
 * To add a place: give it `earth` (and `rank`) in data/places.json, a road to another place in
 * the same file, run `python3 tools/earth/ground.py <id>` on a computer with the network, then
 * `node tools/build-ground.mjs` and `node tools/build-data.mjs`. A place the rules cannot handle
 * is a finding and a proposal in docs/review/, never a quiet default (R-116, P-51).
 */
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/world/ground/index.js', 'docs/js/atlas.js', 'docs/js/learn.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { GameData: D, Learn: L, GroundIndex: G } = shim;

const all = L.starts(D, G);
const can = all.filter((p) => p.start), cannot = all.filter((p) => !p.start);
console.log(`${all.length} real places with ground or on the table; ${can.length} can be a start:`);
for (const p of can) console.log(`  ${p.name} (${p.id})`);
console.log(`\n${cannot.length} not yet:`);
for (const p of cannot) console.log(`  ${p.name} (${p.id}) - ${p.why}`);
/* a place on the table whose samples are missing: the one command a person runs */
const fetch = (D.raw.places.places || []).filter((p) => p.earth && !existsSync(join(ROOT, 'data/earth/ground', `${p.id}.samples.json`))).map((p) => p.id);
if (fetch.length) console.log(`\nOn a computer with the network: python3 tools/earth/ground.py ${fetch.join(' ')}`);
