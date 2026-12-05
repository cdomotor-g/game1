#!/usr/bin/env node
/**
 * Prepares the sculpted people from Quaternius's CC0 Universal Base Characters,
 * Modular Character Outfits - Fantasy and Universal Animation Library (the free
 * "Standard" downloads from quaternius.itch.io). A PERSON RUNS THIS, like
 * tools/fetch-earth.mjs: it needs the three unzipped packs and `npm install` in
 * this folder. CI never runs it; it commits what it writes.
 *
 *   cd tools/prep && npm install
 *   node prep-people.mjs <folder holding the three unzipped packs>
 *
 * What it makes, into assets/models/quaternius-universal-people/<outfit>.glb, one
 * per outfit (male and female peasant, male and female ranger):
 *   - the outfit's own meshes (arms and hands, body, legs, feet, hood, belts);
 *   - the HEAD of the matching base character (the outfits are made to be worn
 *     with that head and nothing else), cut from its single body mesh by
 *     skin weight: a triangle is kept when its three corners are held by the
 *     head and neck bones; plus the eyes and the eyebrows;
 *   - one skeleton: the base character's meshes are rebound to the outfit's own
 *     65 bones by name (the packs share one rig);
 *   - every one of the Animation Library's clips, moved onto the same bones by name;
 *   - the colour textures only, cut to 1024 pixels (the packs ship 2K and 4K
 *     colour, normal and roughness maps of 5 to 14 MB each, far past what a
 *     figure a few metres from the camera shows).
 * The source meshes, bones, weights and clips are the maker's, unchanged.
 */
import { readdirSync, mkdirSync, writeFileSync, existsSync, readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Document, NodeIO } from '@gltf-transform/core';
import { mergeDocuments, prune } from '@gltf-transform/functions';
import sharp from 'sharp';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const OUT = join(ROOT, 'assets', 'models', 'quaternius-universal-people');
const src = process.argv[2];
if (!src || !existsSync(src)) { console.log('usage: node prep-people.mjs <folder holding the unzipped packs>'); process.exit(1); }
const walk = (dir, out = []) => { for (const e of readdirSync(dir, { withFileTypes: true })) { const p = join(dir, e.name); if (e.isDirectory()) walk(p, out); else out.push(p); } return out; };
const ALL = walk(src);
/* `prefer` picks between copies of a file (the hair comes both centred on the origin and rigged to the head bone) */
const need = (name, prefer) => {
  const hits = ALL.filter((f) => f.endsWith('/' + name));
  const p = (prefer && hits.find((f) => f.includes(prefer))) || hits[0];
  if (!p) { console.log(`prep-people: no ${name} under ${src}`); process.exit(1); }
  return p;
};

/* which outfit, whose head, and which hair stands on it; a hood or a helm needs none. Hair files are rigged to the head bone. */
const PEOPLE = {
  'peasant-man':          { outfit: 'Male_Peasant.gltf',   base: 'Superhero_Male_FullBody.gltf',   hair: ['Hair_SimpleParted.gltf'] },
  'peasant-man-bearded':  { outfit: 'Male_Peasant.gltf',   base: 'Superhero_Male_FullBody.gltf',   hair: ['Hair_SimpleParted.gltf', 'Hair_Beard.gltf'] },
  'peasant-woman':        { outfit: 'Female_Peasant.gltf', base: 'Superhero_Female_FullBody.gltf', hair: ['Hair_Buns.gltf'] },
  'ranger-man':           { outfit: 'Male_Ranger.gltf',    base: 'Superhero_Male_FullBody.gltf',   hair: ['Hair_Beard.gltf'] },
  'ranger-woman':         { outfit: 'Female_Ranger.gltf',  base: 'Superhero_Female_FullBody.gltf', hair: [] },
};
/* only the clips the world plays (components.json personModel.heroes.clips) are kept, so a committed file is not 40 clips heavier than it needs to be */
const H = JSON.parse(readFileSync(join(ROOT, 'data', 'components.json'), 'utf8')).personModel.heroes;
const KEEP = new Set(Object.values(H.clips));
for (const m of Object.values(H.models)) for (const c of Object.values(m.clips || {})) KEEP.add(c);
const HEAD_BONES = ['Head', 'neck_01'];
const io = new NodeIO();
/* a glTF names every texture it was exported with; the packs leave a couple of normal maps out of the download, and normals are dropped here anyway, so a missing file is written as a blank one beside its glTF */
async function readGltf(path) {
  const dir = dirname(path);
  for (const m of readFileSync(path, 'utf8').matchAll(/"uri"\s*:\s*"([^"]+\.png)"/g)) {
    const f = join(dir, decodeURIComponent(m[1]));
    if (!existsSync(f)) writeFileSync(f, await sharp({ create: { width: 4, height: 4, channels: 3, background: '#8080ff' } }).png().toBuffer());
  }
  return io.read(path);
}
mkdirSync(OUT, { recursive: true });

for (const [id, p] of Object.entries(PEOPLE)) {
  const doc = await readGltf(need(p.outfit));
  const root = doc.getRoot();
  const skin = root.listSkins()[0];
  /* every added mesh hangs from the node the outfit's own meshes hang from: the page's loader reads one root, and a mesh left at the top of the scene is lost */
  const holder = root.listNodes().find((n) => n.getMesh() && n.getSkin());
  const holderParent = root.listNodes().find((n) => n.listChildren().includes(holder));
  const joints = skin.listJoints(), byName = new Map(joints.map((j, i) => [j.getName(), { node: j, i }]));

  /* ---- the base character: head, eyes, eyebrows, rebound onto the outfit's bones ---- */
  const baseDoc = await readGltf(need(p.base));
  const before = new Set(root.listNodes());
  mergeDocuments(doc, baseDoc);
  const baseSkin = root.listSkins().find((s) => s !== skin);
  const baseJoints = baseSkin.listJoints().map((j) => j.getName());
  const headIdx = new Set(baseJoints.map((n, i) => (HEAD_BONES.includes(n) ? i : -1)).filter((i) => i >= 0));
  const baseMeshNodes = root.listNodes().filter((n) => !before.has(n) && n.getMesh());
  for (const n of baseMeshNodes) {
    const mesh = n.getMesh(), isBody = mesh.listPrimitives().some((pr) => pr.getIndices() && pr.getIndices().getCount() > 20000);
    for (const pr of mesh.listPrimitives()) {
      const J = pr.getAttribute('JOINTS_0'), W = pr.getAttribute('WEIGHTS_0');
      /* rebind: this skin's joint k is the outfit skin's joint of the same name */
      const ja = J.getArray(), remap = baseJoints.map((nm) => (byName.get(nm) || { i: 0 }).i);
      const wa = W.getArray();
      if (isBody) {
        const idx = pr.getIndices().getArray(), keep = [];
        const tmp = [0, 0, 0, 0]; /* getElement de-normalises: the weights are stored as whole numbers */
        const headW = (v) => { W.getElement(v, tmp); let s = 0; for (let k = 0; k < 4; k++) if (headIdx.has(ja[v * 4 + k])) s += tmp[k]; return s; };
        for (let t = 0; t < idx.length; t += 3) if (headW(idx[t]) > 0.5 && headW(idx[t + 1]) > 0.5 && headW(idx[t + 2]) > 0.5) keep.push(idx[t], idx[t + 1], idx[t + 2]);
        pr.getIndices().setArray(new Uint32Array(keep));
      }
      for (let i = 0; i < ja.length; i++) ja[i] = remap[ja[i]];
      J.setArray(ja);
    }
    n.setSkin(skin);
  }
  /* the base's armature nodes are not needed now */
  for (const n of root.listNodes()) if (!before.has(n) && !n.getMesh() && !baseMeshNodes.some((m) => m.listChildren().includes(n))) { /* keep structure simple: disposed below with the skin */ }
  baseSkin.dispose();
  for (const n of [...root.listNodes()]) { if (!before.has(n) && !n.getMesh() && n.listChildren().length === 0 && !baseMeshNodes.includes(n)) n.dispose(); }
  for (const n of baseMeshNodes) { for (const par of root.listNodes()) if (par.listChildren().includes(n)) par.removeChild(n); for (const sc of root.listScenes()) sc.removeChild(n); holderParent.addChild(n); }

  /* ---- hair, rigged to the head bone: rebound onto the outfit's bones the same way ---- */
  for (const hf of p.hair) {
    const hd = await readGltf(need(hf, 'Rigged to Head Bone'));
    const hb = new Set(root.listNodes());
    mergeDocuments(doc, hd);
    const hs = root.listSkins().find((x) => x !== skin);
    const hj = hs.listJoints().map((j) => j.getName()), remap = hj.map((nm) => (byName.get(nm) || { i: 0 }).i);
    const meshNodes = root.listNodes().filter((n) => !hb.has(n) && n.getMesh());
    for (const n of meshNodes) {
      for (const pr of n.getMesh().listPrimitives()) { const J = pr.getAttribute('JOINTS_0'), ja = J.getArray(); for (let i = 0; i < ja.length; i++) ja[i] = remap[ja[i]]; J.setArray(ja); }
      n.setSkin(skin);
      for (const par of root.listNodes()) if (par.listChildren().includes(n)) par.removeChild(n);
      for (const sc of root.listScenes()) sc.removeChild(n);
      holderParent.addChild(n);
    }
    hs.dispose();
    for (const n of [...root.listNodes()]) if (!hb.has(n) && !n.getMesh() && !meshNodes.includes(n)) n.dispose();
  }

  /* ---- the animations, moved onto the outfit's bones by name ---- */
  const ualDoc = await io.read(need('UAL1_Standard.glb'));
  const nb = new Set(root.listNodes());
  mergeDocuments(doc, ualDoc);
  const newNodes = new Map(root.listNodes().filter((n) => !nb.has(n)).map((n) => [n.getName(), n]));
  let moved = 0;
  for (const anim of root.listAnimations()) {
    for (const ch of anim.listChannels()) {
      const t = ch.getTargetNode();
      if (t && newNodes.has(t.getName()) && newNodes.get(t.getName()) === t) { const m = byName.get(t.getName()); if (m) { ch.setTargetNode(m.node); moved++; } else { anim.removeChannel(ch); ch.dispose(); } }
    }
  }
  for (const a of [...root.listAnimations()]) if (!KEEP.has(a.getName())) { for (const ch of a.listChannels()) ch.dispose(); for (const sm of a.listSamplers()) sm.dispose(); a.dispose(); }
  for (const n of newNodes.values()) n.dispose();
  for (const s of root.listSkins()) if (s !== skin) s.dispose();
  for (const sc of root.listScenes()) if (root.listScenes().length > 1 && !sc.listChildren().length) sc.dispose();

  /* ---- vertex colours are masks for the packs' own shaders; a viewer that multiplies by them paints the figure black ---- */
  for (const m of root.listMeshes()) for (const pr of m.listPrimitives()) for (const sem of pr.listSemantics()) if (/^COLOR_/.test(sem)) pr.setAttribute(sem, null);

  /* ---- textures: colour only, 1024 ---- */
  for (const m of root.listMaterials()) {
    m.setNormalTexture(null); m.setOcclusionTexture(null); m.setMetallicRoughnessTexture(null); m.setEmissiveTexture(null);
    m.setMetallicFactor(0).setRoughnessFactor(0.85);
  }
  await doc.transform(prune({ keepLeaves: false }));
  for (const tex of root.listTextures()) {
    const hasAlpha = root.listMaterials().some((m) => m.getBaseColorTexture() === tex && m.getAlphaMode() !== 'OPAQUE');
    const img = sharp(Buffer.from(tex.getImage())).resize(1024, 1024, { fit: 'inside' });
    if (hasAlpha) tex.setImage(new Uint8Array(await img.png({ compressionLevel: 9 }).toBuffer())).setMimeType('image/png');
    else tex.setImage(new Uint8Array(await img.jpeg({ quality: 86 }).toBuffer())).setMimeType('image/jpeg');
  }
  const tris = root.listMeshes().reduce((n, m) => n + m.listPrimitives().reduce((k, pr) => k + (pr.getIndices() ? pr.getIndices().getCount() / 3 : 0), 0), 0);
  /* merging three files left three buffers; a GLB has one */
  const [b0, ...rest] = root.listBuffers();
  for (const a of root.listAccessors()) a.setBuffer(b0);
  for (const b of rest) b.dispose();
  const glb = await io.writeBinary(doc);
  writeFileSync(join(OUT, `${id}.glb`), glb);
  console.log(`${id}.glb  ${(glb.length / 1e6).toFixed(2)} MB  ${Math.round(tris)} tris  ${root.listAnimations().length} clips (${moved} channels moved)  meshes: ${root.listMeshes().map((m) => m.getName()).join(', ')}`);
}
