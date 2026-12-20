#!/usr/bin/env node
/**
 * The sculpted animal bodies the 3D world wears (components.json animalModel.heroes),
 * made from the CC0 Quaternius sets kept unchanged in assets/models/<pack>/glTF/ - a model's
 * `pack` (heroes.packs), quaternius-animals unless it says otherwise.
 *
 * Each model the data names is read from its source file there, every animation the
 * world never plays is dropped (heroes.clips, and a model's own `clips`), the data
 * nothing then points at is dropped with it, and what is left is written as one
 * binary glTF (.glb) to docs/world/models/animals/<model id>.glb - about a third of
 * the source's size, because the source carries thirteen clips in base64 text and
 * the world plays five. Nothing about the mesh, the skeleton or a kept clip changes.
 *
 * A body we make ourselves in Blender (`ownLook`: a monster, tools/blender/monsters/)
 * is not built here: its own script writes docs/world/models/animals/<id>.glb with its
 * own baked atlas. This only checks it: the file is there, under heroes.ownLookMaxMB,
 * and carries every clip the world plays on it.
 *
 *   node tools/build-animals.mjs          write them
 *   node tools/build-animals.mjs --check  fail if a written one is stale or missing
 */
import { readFileSync, writeFileSync, existsSync, readdirSync, unlinkSync, mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const OUT = join(ROOT, 'docs', 'world', 'models', 'animals');
const check = process.argv.includes('--check');
const H = JSON.parse(readFileSync(join(ROOT, 'data', 'components.json'), 'utf8')).animalModel.heroes;

function trim(src, keepClips, credit) {
  const j = JSON.parse(readFileSync(src, 'utf8'));
  const bin = Buffer.from(j.buffers[0].uri.split(',')[1], 'base64');
  j.animations = (j.animations || []).filter((a) => keepClips.has(a.name));
  /* every accessor still pointed at, in the order first met, so the output is the same every run */
  const used = [];
  const use = (i) => { if (i !== undefined && !used.includes(i)) used.push(i); };
  for (const m of j.meshes) for (const p of m.primitives) { for (const v of Object.values(p.attributes)) use(v); use(p.indices); for (const t of p.targets || []) for (const v of Object.values(t)) use(v); }
  for (const s of j.skins || []) use(s.inverseBindMatrices);
  for (const a of j.animations) for (const s of a.samplers) { use(s.input); use(s.output); }
  const accMap = new Map(), viewMap = new Map(), accessors = [], views = [], chunks = [];
  let off = 0;
  for (const i of used) {
    const A = j.accessors[i];
    if (!viewMap.has(A.bufferView)) {
      const v = j.bufferViews[A.bufferView], start = v.byteOffset || 0, bytes = bin.subarray(start, start + v.byteLength);
      const pad = (4 - (off % 4)) % 4; if (pad) { chunks.push(Buffer.alloc(pad)); off += pad; }
      const nv = { ...v, buffer: 0, byteOffset: off }; delete nv.name;
      viewMap.set(A.bufferView, views.length); views.push(nv); chunks.push(bytes); off += bytes.length;
    }
    accMap.set(i, accessors.length); accessors.push({ ...A, bufferView: viewMap.get(A.bufferView) });
  }
  const re = (i) => (i === undefined ? undefined : accMap.get(i));
  for (const m of j.meshes) for (const p of m.primitives) { for (const k of Object.keys(p.attributes)) p.attributes[k] = re(p.attributes[k]); if (p.indices !== undefined) p.indices = re(p.indices); for (const t of p.targets || []) for (const k of Object.keys(t)) t[k] = re(t[k]); }
  for (const s of j.skins || []) if (s.inverseBindMatrices !== undefined) s.inverseBindMatrices = re(s.inverseBindMatrices);
  for (const a of j.animations) for (const s of a.samplers) { s.input = re(s.input); s.output = re(s.output); }
  j.accessors = accessors; j.bufferViews = views;
  const body = Buffer.concat(chunks);
  const binChunk = Buffer.concat([body, Buffer.alloc((4 - (body.length % 4)) % 4)]);
  j.buffers = [{ byteLength: binChunk.length }];
  j.asset = { ...j.asset, extras: { source: `${credit}; unused clips removed by tools/build-animals.mjs` } };
  let json = Buffer.from(JSON.stringify(j), 'utf8');
  json = Buffer.concat([json, Buffer.alloc((4 - (json.length % 4)) % 4, 0x20)]);
  const head = Buffer.alloc(12); head.writeUInt32LE(0x46546c67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(12 + 8 + json.length + 8 + binChunk.length, 8);
  const ch = (len, type) => { const b = Buffer.alloc(8); b.writeUInt32LE(len, 0); b.writeUInt32LE(type, 4); return b; };
  return { glb: Buffer.concat([head, ch(json.length, 0x4e4f534a), json, ch(binChunk.length, 0x004e4942), binChunk]), clips: j.animations.map((a) => a.name) };
}

if (!check) mkdirSync(OUT, { recursive: true });
let bad = 0;
const wanted = new Set();
function glbClips(buf) {
  const len = buf.readUInt32LE(12);
  const j = JSON.parse(buf.subarray(20, 20 + len).toString('utf8'));
  return (j.animations || []).map((a) => a.name);
}
for (const [id, m] of Object.entries(H.models)) {
  if (m.ownLook) {
    const out = join(OUT, `${id}.glb`); wanted.add(`${id}.glb`);
    if (!m.script || !existsSync(join(ROOT, m.script))) { console.log(`FAIL ${id}: keeps its own look, so it names the Blender script that makes it (script), and that file must exist`); bad++; continue; }
    if (!existsSync(out)) { console.log(`FAIL ${id}.glb is missing: run ${m.script} in Blender`); bad++; continue; }
    const buf = readFileSync(out), mb = buf.length / 1e6, max = H.ownLookMaxMB || 1.5;
    if (mb > max) { console.log(`FAIL ${id}.glb is ${mb.toFixed(2)} MB, over ${max} MB`); bad++; }
    const have = glbClips(buf), need = new Set(Object.values({ ...H.clips, ...(m.clips || {}) }));
    const missing = [...need].filter((c) => !have.includes(c));
    if (missing.length) { console.log(`FAIL ${id}.glb has no clip ${missing.join(', ')}`); bad++; }
    else if (!check) console.log(`kept ${id}.glb  ${mb.toFixed(2)} MB, made in Blender by ${m.script}  (${have.join(', ')})`);
    continue;
  }
  const pack = m.pack || H.defaultPack, credit = H.packs[pack];
  if (!credit) { console.log(`FAIL ${id}: pack ${pack} is not in heroes.packs`); bad++; continue; }
  const src = join(ROOT, 'assets', 'models', pack, 'glTF', m.source);
  if (!existsSync(src)) { console.log(`FAIL ${id}: no source ${m.source} in assets/models/${pack}/glTF/`); bad++; continue; }
  const clips = new Set(Object.values({ ...H.clips, ...(m.clips || {}) }));
  const { glb, clips: kept } = trim(src, clips, credit);
  const missing = [...clips].filter((c) => !kept.includes(c));
  if (missing.length) { console.log(`FAIL ${id}: ${m.source} has no clip ${missing.join(', ')}`); bad++; }
  const out = join(OUT, `${id}.glb`); wanted.add(`${id}.glb`);
  if (check) {
    if (!existsSync(out) || !readFileSync(out).equals(glb)) { console.log(`FAIL ${id}.glb is stale or missing: run node tools/build-animals.mjs`); bad++; }
  } else {
    writeFileSync(out, glb);
    const was = readFileSync(src).length;
    console.log(`wrote ${id}.glb  ${(glb.length / 1e6).toFixed(2)} MB from ${m.source} ${(was / 1e6).toFixed(2)} MB  (${kept.join(', ')})`);
  }
}
for (const f of existsSync(OUT) ? readdirSync(OUT) : []) {
  if (!/\.(glb|gltf)$/.test(f) || wanted.has(f)) continue;
  if (check) { console.log(`FAIL ${f} is in docs/world/models/animals/ but no model names it`); bad++; } else { unlinkSync(join(OUT, f)); console.log(`removed ${f}: no model names it`); }
}
if (bad) process.exit(1);
if (check) console.log(`build-animals: all ${wanted.size} sculpted bodies current`);
