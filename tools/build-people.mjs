#!/usr/bin/env node
/**
 * The sculpted people the 3D world wears (components.json personModel.heroes),
 * made from the CC0 Quaternius models kept in assets/models/quaternius-universal-people/
 * (outfit, head, hair and clips put together once by tools/prep/prep-people.mjs).
 *
 * Each model the data names is read from its source file there. What the world
 * never shows is dropped: a weapon in the hand if the data names a holder (a worker holds
 * the town's own tools, townlife.js), every animation the world never plays
 * (heroes.clips, and a model's own `clips`), and then the meshes, materials,
 * textures and data nothing points at any more. What is left is written as one
 * binary glTF (.glb) to docs/world/models/people/<model id>.glb. The mesh, the
 * skeleton, the painted texture and every kept clip are the maker's, unchanged.
 * An extra (a model with a `dir`: assets/models/extras/, tools/blender/extras/)
 * is made with only what the world plays, so it is passed on byte for byte.
 *
 *   node tools/build-people.mjs          write them
 *   node tools/build-people.mjs --check  fail if a written one is stale or missing
 */
import { readFileSync, writeFileSync, existsSync, readdirSync, unlinkSync, mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const H = JSON.parse(readFileSync(join(ROOT, 'data', 'components.json'), 'utf8')).personModel.heroes;
const SRC = join(ROOT, 'assets', 'models', H.sourceDir);
const OUT = join(ROOT, 'docs', 'world', 'models', 'people');
const check = process.argv.includes('--check');

function trim(src, keepClips, weaponHolder) {
  let j, bin;
  if (src.endsWith('.glb')) {
    const d = readFileSync(src), jl = d.readUInt32LE(12);
    j = JSON.parse(d.subarray(20, 20 + jl).toString('utf8'));
    const bl = d.readUInt32LE(20 + jl); bin = d.subarray(28 + jl, 28 + jl + bl);
  } else {
    j = JSON.parse(readFileSync(src, 'utf8'));
    bin = Buffer.from(j.buffers[0].uri.split(',')[1], 'base64');
  }
  /* the weapon: a meshed node hung from the right-hand holder */
  const holder = weaponHolder ? j.nodes.findIndex((n) => n.name === weaponHolder) : -1;
  const dropped = [];
  if (holder >= 0) {
    const kids = j.nodes[holder].children || [];
    j.nodes[holder].children = kids.filter((c) => { const w = j.nodes[c].mesh !== undefined; if (w) dropped.push(j.nodes[c].name); return !w; });
    if (!j.nodes[holder].children.length) delete j.nodes[holder].children;
    for (const c of kids) if (dropped.includes(j.nodes[c].name)) { delete j.nodes[c].mesh; delete j.nodes[c].skin; }
  }
  j.animations = (j.animations || []).filter((a) => keepClips.has(a.name));
  /* meshes, materials, textures and images still pointed at, in the order first met */
  const order = (arr) => { const m = new Map(); for (const i of arr) if (i !== undefined && !m.has(i)) m.set(i, m.size); return m; };
  const meshMap = order(j.nodes.map((n) => n.mesh));
  const meshes = [...meshMap.keys()].map((i) => j.meshes[i]);
  const matMap = order(meshes.flatMap((m) => m.primitives.map((p) => p.material)));
  const mats = [...matMap.keys()].map((i) => j.materials[i]);
  const texIdx = (m) => [m.pbrMetallicRoughness && m.pbrMetallicRoughness.baseColorTexture, m.pbrMetallicRoughness && m.pbrMetallicRoughness.metallicRoughnessTexture, m.normalTexture, m.occlusionTexture, m.emissiveTexture].filter(Boolean);
  const texMap = order(mats.flatMap((m) => texIdx(m).map((t) => t.index)));
  const texs = [...texMap.keys()].map((i) => j.textures[i]);
  const imgMap = order(texs.map((t) => t.source));
  const imgs = [...imgMap.keys()].map((i) => j.images[i]);
  for (const n of j.nodes) if (n.mesh !== undefined) n.mesh = meshMap.get(n.mesh);
  for (const m of meshes) for (const p of m.primitives) p.material = matMap.get(p.material);
  for (const m of mats) for (const t of texIdx(m)) t.index = texMap.get(t.index);
  for (const t of texs) t.source = imgMap.get(t.source);
  j.meshes = meshes; j.materials = mats; j.textures = texs; j.images = imgs;
  /* every accessor still pointed at, then every buffer view an accessor or an image still needs */
  const used = [];
  const use = (i) => { if (i !== undefined && !used.includes(i)) used.push(i); };
  for (const m of j.meshes) for (const p of m.primitives) { for (const v of Object.values(p.attributes)) use(v); use(p.indices); for (const t of p.targets || []) for (const v of Object.values(t)) use(v); }
  for (const s of j.skins || []) use(s.inverseBindMatrices);
  for (const a of j.animations) for (const s of a.samplers) { use(s.input); use(s.output); }
  const accMap = new Map(), viewMap = new Map(), accessors = [], views = [], chunks = [];
  let off = 0;
  const takeView = (vi) => {
    if (viewMap.has(vi)) return;
    const v = j.bufferViews[vi], start = v.byteOffset || 0, bytes = bin.subarray(start, start + v.byteLength);
    const pad = (4 - (off % 4)) % 4; if (pad) { chunks.push(Buffer.alloc(pad)); off += pad; }
    const nv = { ...v, buffer: 0, byteOffset: off }; delete nv.name;
    viewMap.set(vi, views.length); views.push(nv); chunks.push(bytes); off += bytes.length;
  };
  for (const i of used) {
    const A = j.accessors[i];
    takeView(A.bufferView);
    accMap.set(i, accessors.length); accessors.push({ ...A, bufferView: viewMap.get(A.bufferView) });
  }
  for (const im of j.images) { takeView(im.bufferView); im.bufferView = viewMap.get(im.bufferView); }
  const re = (i) => (i === undefined ? undefined : accMap.get(i));
  for (const m of j.meshes) for (const p of m.primitives) { for (const k of Object.keys(p.attributes)) p.attributes[k] = re(p.attributes[k]); if (p.indices !== undefined) p.indices = re(p.indices); for (const t of p.targets || []) for (const k of Object.keys(t)) t[k] = re(t[k]); }
  for (const s of j.skins || []) if (s.inverseBindMatrices !== undefined) s.inverseBindMatrices = re(s.inverseBindMatrices);
  for (const a of j.animations) for (const s of a.samplers) { s.input = re(s.input); s.output = re(s.output); }
  j.accessors = accessors; j.bufferViews = views;
  const body = Buffer.concat(chunks);
  const binChunk = Buffer.concat([body, Buffer.alloc((4 - (body.length % 4)) % 4)]);
  j.buffers = [{ byteLength: binChunk.length }];
  j.asset = { ...j.asset, extras: { source: 'Quaternius, Universal Base Characters, Modular Character Outfits and Universal Animation Library (CC0 1.0), put together by tools/prep/prep-people.mjs; unused clips removed by tools/build-people.mjs' } };
  let json = Buffer.from(JSON.stringify(j), 'utf8');
  json = Buffer.concat([json, Buffer.alloc((4 - (json.length % 4)) % 4, 0x20)]);
  const head = Buffer.alloc(12); head.writeUInt32LE(0x46546c67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(12 + 8 + json.length + 8 + binChunk.length, 8);
  const ch = (len, type) => { const b = Buffer.alloc(8); b.writeUInt32LE(len, 0); b.writeUInt32LE(type, 4); return b; };
  return { glb: Buffer.concat([head, ch(json.length, 0x4e4f534a), json, ch(binChunk.length, 0x004e4942), binChunk]), clips: j.animations.map((a) => a.name), dropped };
}

/** A file that already holds only what the world shows: passed on as it is. */
function whole(src) { const glb = readFileSync(src), j = JSON.parse(glb.subarray(20, 20 + glb.readUInt32LE(12)).toString('utf8')); return { glb, clips: j.animations.map((a) => a.name), dropped: [] }; }

if (!check) mkdirSync(OUT, { recursive: true });
let bad = 0;
const wanted = new Set();
for (const [id, m] of Object.entries(H.models)) {
  const src = m.dir ? join(ROOT, 'assets', 'models', m.dir, m.source) : join(SRC, m.source);
  if (!existsSync(src)) { console.log(`FAIL ${id}: no source ${m.source} in assets/models/${m.dir || H.sourceDir}/`); bad++; continue; }
  const clips = new Set(Object.values({ ...H.clips, ...(m.clips || {}) }));
  const { glb, clips: kept, dropped } = m.dir ? whole(src) : trim(src, clips, H.weaponHolder);
  const missing = [...clips].filter((c) => !kept.includes(c));
  if (missing.length) { console.log(`FAIL ${id}: ${m.source} has no clip ${missing.join(', ')}`); bad++; }
  const out = join(OUT, `${id}.glb`); wanted.add(`${id}.glb`);
  if (check) {
    if (!existsSync(out) || !readFileSync(out).equals(glb)) { console.log(`FAIL ${id}.glb is stale or missing: run node tools/build-people.mjs`); bad++; }
  } else {
    writeFileSync(out, glb);
    console.log(`wrote ${id}.glb  ${(glb.length / 1e6).toFixed(2)} MB from ${m.source} ${(readFileSync(src).length / 1e6).toFixed(2)} MB  (${kept.join(', ')}; weapon dropped: ${dropped.join(', ') || 'none'})`);
  }
}
for (const f of existsSync(OUT) ? readdirSync(OUT) : []) {
  if (!/\.(glb|gltf)$/.test(f) || wanted.has(f)) continue;
  if (check) { console.log(`FAIL ${f} is in docs/world/models/people/ but no model names it`); bad++; } else { unlinkSync(join(OUT, f)); console.log(`removed ${f}: no model names it`); }
}
if (bad) process.exit(1);
if (check) console.log(`build-people: all ${wanted.size} sculpted people current`);
