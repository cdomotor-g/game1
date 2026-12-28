#!/usr/bin/env node
/**
 * Where the game's own code puts the Ash Drake's smoke, for preview_ash_drake.py to lay on
 * his pictures. He is switched off, so he is given his figure here, in memory only: the
 * page's monsterform.js then makes him from the staged file, and stirs his smoke.
 *
 *   node tools/blender/monsters/smoke_ash_drake.mjs frames.json out.json
 *
 * frames.json: [[clip, second], ...], one for each frame at 24 a second. out.json: for each
 * frame its puffs [x, y, z, size, opacity, which of the colours] in the game's metres (y up, +z ahead).
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url)), ROOT = join(HERE, '../../..');
const ctx2d = { createRadialGradient: () => ({ addColorStop() {} }), fillRect() {}, fillStyle: '' };
const shim = {
  document: { createElement: () => ({ width: 0, height: 0, getContext: () => ctx2d, style: {} }), createElementNS: () => ({ style: {}, addEventListener() {}, removeEventListener() {} }) },
  localStorage: { getItem: () => null, setItem: () => {} }, location: { search: '' }, setTimeout, console: { ...console, error() {}, warn() {} }, TextDecoder, URL, Blob: globalThis.Blob,
};
shim.window = shim; shim.self = shim; shim.globalThis = shim;
for (const f of ['docs/world/vendor/three.min.js', 'docs/world/vendor/gltf-loader.js', 'docs/data/bundle.js', 'docs/js/data.js', 'docs/js/surfaces.js', 'docs/js/bodyform.js', 'docs/js/wildlife.js', 'docs/js/monsterform.js']) {
  new Function('window', 'self', 'document', `with (this) { ${readFileSync(join(ROOT, f), 'utf8')} }`).call(shim, shim, shim, shim.document);
}
const { THREE, MonsterForm: MF } = shim, D = shim.GameData.raw, R = (f) => JSON.parse(readFileSync(join(ROOT, f), 'utf8'));
D.components = R('data/components.json');                                      // as it is now, not as last bundled
D.components.animalModel.heroes.models['ash-drake'] = { ownLook: true, bodyShare: 1, clips: { walk: 'Slither', run: 'Slither', graze: 'Idle', attack: 'Attack', hit: 'Hit' } };
THREE.GLTFLoader.prototype.load = function (_url, onLoad, _p, onError) {
  const b = readFileSync(join(HERE, 'staged/ash-drake.glb'));
  /* the bones, the moves and the smoke points are all that is wanted: no pictures to decode here */
  const n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n).toString());
  delete j.materials; delete j.textures; delete j.images; delete j.samplers;
  for (const m of j.meshes) for (const p of m.primitives) delete p.material;
  const t = Buffer.from(JSON.stringify(j).padEnd(n)), c = Buffer.concat([b.subarray(0, 20), t, b.subarray(20 + n)]);
  this.parse(c.buffer.slice(c.byteOffset, c.byteOffset + c.length), '', onLoad, onError);
};
const LENGTH = 2.6;                                                             // metres of form.length, set below to stand him at the file's own size
const m = { id: 'ash-drake', figure: { hero: 'ash-drake', form: { plan: 'canid', length: LENGTH, height: 0.5, coat: '#5A5650', belly: '#3A3532' }, extras: ['nostrilSmoke'] } };
let here = 0;
const make = () => new Promise((r) => { const fig = MF.make(THREE, m, { roll: 0, onArrive: r }); if (fig.A && fig.A.hero) r(fig); setTimeout(() => r(null), 5000); });
let fig = await make();
if (!fig || !fig.A.hero) throw new Error('the staged body did not load');
const scale = fig.body.children[0].scale.x;
m.figure.form.length = LENGTH / scale;
fig = await make();
here = fig.body.children[0].scale.x;
console.log(`form.length ${m.figure.form.length.toFixed(3)} stands him at the file's own size (${here.toFixed(4)}); ${fig.points.get('smoke_point')?.length || 0} smoke points; ${fig.fx.list.length} puffs`);

/* the page's own step(), but holding him in the pose each frame of the film shows */
const [inp, out] = process.argv.slice(2), frames = JSON.parse(readFileSync(inp, 'utf8')), root = fig.body.children[0];
const real = fig.A.hero.mixer, gl = await new Promise((r) => new THREE.GLTFLoader().load('', r));
let clip = null, at = 0;
const hold = () => { real.stopAllAction(); const a = real.clipAction(THREE.AnimationClip.findByName(gl.animations, clip), root); a.reset().setLoop(THREE.LoopOnce); a.clampWhenFinished = true; a.play(); real.setTime(at); };
fig.A.hero.mixer = { update: hold }; fig.A.hero.act = {};
const step = (now, is) => MF.step(fig, 1 / 24, { now }, { is });
[clip, at] = frames[0];
let now = 0;
for (let i = 0; i < 24 * 8; i++) step(now += 1 / 24, 'wait');                   // he has been breathing for a while when the film starts
const p = new THREE.Vector3(), rec = [], ink = [].concat(D.components.monsterFigure.extras.nostrilSmoke.colour);
for (const [c, t] of frames) {
  [clip, at] = [c, t];
  step(now += 1 / 24, c === 'Death' ? 'fallen' : 'wait');
  fig.group.updateMatrixWorld(true);
  rec.push(fig.fx.list.map((e, i) => { e.o.getWorldPosition(p); return [p.x, p.y, p.z, e.o.scale.x, e.o.material.opacity].map((v) => +v.toFixed(4)).concat(i % ink.length); }));
}
writeFileSync(out, JSON.stringify({ colours: ink, frames: rec }));
