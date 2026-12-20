#!/usr/bin/env node
/**
 * The monsters of the 3D world as they stand on their lair's hex (docs/js/monsterform.js,
 * components.json monsterFigure, `figure` on data/monsters.json), photographed WITHOUT a
 * browser: the real figure is made by the page's own code, posed by its own mixer, and
 * drawn by a small software rasteriser here - flat-shaded, the file's colours painted
 * the monster's own, the extras as the page lays them. No fur, no shadow, no fog: it is
 * a proof of the shape, the colours and the poses, not of the page's look. Look at it
 * in a browser too when you have one.
 *
 *   node tools/monster-proof.mjs [monster id...]
 *
 * Writes docs/world/proofs/monsters/<id>.png (three poses: waiting, striking, fallen)
 * and sheet.png, all of them. Git-ignored.
 */
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { deflateSync } from 'node:zlib';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const OUT = join(ROOT, 'docs/world/proofs/monsters');

/* ---------------------------------------------------------------- the page's code, in node */
const ctx2d = { createRadialGradient: () => ({ addColorStop() {} }), fillRect() {}, fillStyle: '' };
const shim = {
  document: { createElement: () => ({ width: 0, height: 0, getContext: () => ctx2d, style: {} }), createElementNS: () => ({ style: {} }) },
  localStorage: { getItem: () => null, setItem: () => {} },
  location: { search: '' }, setTimeout, console, TextDecoder, URL, Blob: globalThis.Blob, self: undefined,
};
shim.window = shim; shim.self = shim; shim.globalThis = shim;
for (const f of ['docs/world/vendor/three.min.js', 'docs/world/vendor/gltf-loader.js', 'docs/data/bundle.js', 'docs/js/data.js', 'docs/js/surfaces.js', 'docs/js/bodyform.js', 'docs/js/wildlife.js', 'docs/js/monsterform.js']) {
  new Function('window', 'self', 'document', `with (this) { ${readFileSync(join(ROOT, f), 'utf8')} }`).call(shim, shim, shim, shim.document);
}
const THREE = shim.THREE, D = shim.GameData.raw, MF = shim.MonsterForm;
/* the loader reads off the disk instead of fetching */
THREE.GLTFLoader.prototype.load = function (url, onLoad, _p, onError) {
  try { const b = readFileSync(join(ROOT, 'docs/world', url)); this.parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), '', onLoad, onError); } catch (e) { onError && onError(e); }
};

const want = process.argv.slice(2);
const list = D.monsters.monsters.filter((m) => m.figure && (!want.length || want.includes(m.id)));
if (!list.length) { console.log('no monster with a figure to proof'); process.exit(0); }

/* ---------------------------------------------------------------- the rasteriser */
const W = 640, Hpx = 520, SS = 2;
function canvas(w, h) { return { w, h, rgb: new Float32Array(w * h * 3), z: new Float32Array(w * h).fill(Infinity) }; }
function sky(c) {
  for (let y = 0; y < c.h; y++) for (let x = 0; x < c.w; x++) {
    const q = y / c.h, i = (y * c.w + x) * 3;
    c.rgb[i] = 0.78 - 0.1 * q; c.rgb[i + 1] = 0.84 - 0.08 * q; c.rgb[i + 2] = 0.9 - 0.06 * q;
  }
}
const lin = (hex) => { const c = new THREE.Color(hex); return [c.r, c.g, c.b]; };
function camera(target, dist, yawDeg, pitchDeg, fov) {
  const cam = new THREE.PerspectiveCamera(fov, W / Hpx, 0.05, 200);
  const y = yawDeg * Math.PI / 180, p = pitchDeg * Math.PI / 180;
  cam.position.set(target.x + dist * Math.sin(y) * Math.cos(p), target.y + dist * Math.sin(p), target.z + dist * Math.cos(y) * Math.cos(p));
  cam.lookAt(target); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
  return cam;
}
function project(cam, v, c) {
  const p = v.clone().applyMatrix4(cam.matrixWorldInverse), d = -p.z;
  p.applyMatrix4(cam.projectionMatrix);
  return { x: (p.x * 0.5 + 0.5) * c.w, y: (1 - (p.y * 0.5 + 0.5)) * c.h, d };
}
function tri(c, a, b, d, col, uv, tex) {
  if (a.d <= 0 || b.d <= 0 || d.d <= 0) return;
  const minX = Math.max(0, Math.floor(Math.min(a.x, b.x, d.x))), maxX = Math.min(c.w - 1, Math.ceil(Math.max(a.x, b.x, d.x)));
  const minY = Math.max(0, Math.floor(Math.min(a.y, b.y, d.y))), maxY = Math.min(c.h - 1, Math.ceil(Math.max(a.y, b.y, d.y)));
  const area = (b.x - a.x) * (d.y - a.y) - (b.y - a.y) * (d.x - a.x);
  if (Math.abs(area) < 1e-9) return;
  for (let y = minY; y <= maxY; y++) for (let x = minX; x <= maxX; x++) {
    const px = x + 0.5, py = y + 0.5;
    const w0 = ((b.x - px) * (d.y - py) - (b.y - py) * (d.x - px)) / area;
    const w1 = ((d.x - px) * (a.y - py) - (d.y - py) * (a.x - px)) / area;
    const w2 = 1 - w0 - w1;
    if (w0 < 0 || w1 < 0 || w2 < 0) continue;
    const z = w0 * a.d + w1 * b.d + w2 * d.d, i = y * c.w + x;
    if (z >= c.z[i]) continue;
    c.z[i] = z;
    let k = [1, 1, 1];
    if (tex) {
      /* the surface the page lays on, sampled where this pixel falls on it (perspective-correct) */
      const q0 = w0 / a.d, q1 = w1 / b.d, q2 = w2 / d.d, qs = q0 + q1 + q2;
      const u = (q0 * uv[0][0] + q1 * uv[1][0] + q2 * uv[2][0]) / qs, v = (q0 * uv[0][1] + q1 * uv[1][1] + q2 * uv[2][1]) / qs;
      k = sample(tex, u, v);
    }
    c.rgb[i * 3] = col[0] * k[0]; c.rgb[i * 3 + 1] = col[1] * k[1]; c.rgb[i * 3 + 2] = col[2] * k[2];
  }
}
const toLin = (b) => { const x = b / 255; return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); };
function sample(t, u, v) {
  const img = t.image, n = img.width, r = t.repeat;
  const fx = (((u * r.x) % 1) + 1) % 1, fy = (((v * r.y) % 1) + 1) % 1;
  const i = (Math.min(n - 1, Math.floor(fy * n)) * n + Math.min(n - 1, Math.floor(fx * n))) * 4;
  return [toLin(img.data[i]), toLin(img.data[i + 1]), toLin(img.data[i + 2])];
}
function disc(c, p, r, col, alpha, add) {
  if (p.d <= 0) return;
  for (let y = Math.max(0, Math.floor(p.y - r)); y <= Math.min(c.h - 1, Math.ceil(p.y + r)); y++) for (let x = Math.max(0, Math.floor(p.x - r)); x <= Math.min(c.w - 1, Math.ceil(p.x + r)); x++) {
    const q = Math.hypot(x + 0.5 - p.x, y + 0.5 - p.y) / r, i = y * c.w + x;
    if (q > 1 || p.d > c.z[i] + 0.05) continue;
    const k = alpha * (1 - q * q);
    for (let j = 0; j < 3; j++) c.rgb[i * 3 + j] = add ? c.rgb[i * 3 + j] + col[j] * k : c.rgb[i * 3 + j] * (1 - k) + col[j] * k;
  }
}
const sun = new THREE.Vector3(-0.5, 0.85, 0.45).normalize();
function shade(col, n) { const l = 0.42 + 0.68 * Math.max(0, n.dot(sun)); return col.map((x) => Math.min(1, x * l)); }

function draw(c, cam, root, paintOf) {
  root.updateMatrixWorld(true);
  const va = new THREE.Vector3(), vb = new THREE.Vector3(), vd = new THREE.Vector3(), n = new THREE.Vector3(), e1 = new THREE.Vector3(), e2 = new THREE.Vector3();
  root.traverse((o) => {
    if (!o.isMesh || !o.visible) return;
    let vis = true; o.traverseAncestors((p) => { if (!p.visible) vis = false; }); if (!vis) return;
    const g = o.geometry, P = g.attributes.position, idx = g.index;
    const pts = new Array(P.count);
    for (let i = 0; i < P.count; i++) {
      const v = new THREE.Vector3().fromBufferAttribute(P, i);
      if (o.isSkinnedMesh) o.boneTransform(i, v);
      v.applyMatrix4(o.matrixWorld); pts[i] = v;
    }
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    const groups = g.groups.length ? g.groups : [{ start: 0, count: idx ? idx.count : P.count, materialIndex: 0 }];
    for (const gr of groups) {
      const mat = mats[gr.materialIndex] || mats[0], tex = mat.map && g.attributes.uv ? mat.map : null, base = tex ? [mat.color.r, mat.color.g, mat.color.b] : paintOf(mat), UV = g.attributes.uv;
      for (let k = gr.start; k < gr.start + gr.count; k += 3) {
        const i0 = idx ? idx.getX(k) : k, i1 = idx ? idx.getX(k + 1) : k + 1, i2 = idx ? idx.getX(k + 2) : k + 2;
        va.copy(pts[i0]); vb.copy(pts[i1]); vd.copy(pts[i2]);
        n.crossVectors(e1.subVectors(vb, va), e2.subVectors(vd, va)).normalize();
        if (n.dot(e1.subVectors(cam.position, va)) < 0) n.negate();
        tri(c, project(cam, va, c), project(cam, vb, c), project(cam, vd, c), shade(base, n), tex && [[UV.getX(i0), UV.getY(i0)], [UV.getX(i1), UV.getY(i1)], [UV.getX(i2), UV.getY(i2)]], tex);
      }
    }
  });
  /* the extras' sparks and smoke, after the solid, tested against it */
  root.traverse((o) => {
    if (!o.isSprite) return;
    let vis = true; o.traverseAncestors((p) => { if (!p.visible) vis = false; }); if (!vis) return;
    const p = new THREE.Vector3(); o.getWorldPosition(p);
    const s = new THREE.Vector3(); o.getWorldScale(s);
    const pp = project(cam, p, c), r = (s.x * 0.5 / pp.d) * (c.h / 2) / Math.tan(cam.fov * Math.PI / 360);
    const add = o.material.blending === THREE.AdditiveBlending;
    disc(c, pp, Math.max(1, r), lin('#' + o.material.color.getHexString()), add ? 1.1 * o.material.opacity : o.material.opacity, add);
  });
}
function ground(c, cam, colour) {
  const g = new THREE.Mesh(new THREE.CircleGeometry(4, 24), new THREE.MeshBasicMaterial({ color: colour }));
  g.rotation.x = -Math.PI / 2; g.position.y = -0.01;
  draw(c, cam, g, () => lin(colour));
}
function down(c) {
  const w = c.w / SS, h = c.h / SS, out = Buffer.alloc((w * 3 + 1) * h);
  for (let y = 0; y < h; y++) {
    out[y * (w * 3 + 1)] = 0;
    for (let x = 0; x < w; x++) for (let j = 0; j < 3; j++) {
      let s = 0; for (let a = 0; a < SS; a++) for (let b = 0; b < SS; b++) s += c.rgb[((y * SS + a) * c.w + x * SS + b) * 3 + j];
      const lin1 = Math.min(1, Math.max(0, s / (SS * SS)));
      out[y * (w * 3 + 1) + 1 + x * 3 + j] = Math.round(255 * lin1);
    }
  }
  return { w, h, raw: out };
}
function png(img) {
  const crcT = []; for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; crcT[n] = c >>> 0; }
  const crc = (b) => { let c = 0xffffffff; for (const x of b) c = crcT[(c ^ x) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
  const chunk = (t, d) => { const l = Buffer.alloc(4); l.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]); const cr = Buffer.alloc(4); cr.writeUInt32BE(crc(td)); return Buffer.concat([l, td, cr]); };
  const ih = Buffer.alloc(13); ih.writeUInt32BE(img.w, 0); ih.writeUInt32BE(img.h, 4); ih[8] = 8; ih[9] = 2;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ih), chunk('IDAT', deflateSync(img.raw)), chunk('IEND', Buffer.alloc(0))]);
}
function join3(imgs) {
  const w = imgs.reduce((s, i) => s + i.w, 0), h = imgs[0].h, raw = Buffer.alloc((w * 3 + 1) * h);
  for (let y = 0; y < h; y++) { let x0 = 0; for (const i of imgs) { i.raw.copy(raw, y * (w * 3 + 1) + 1 + x0 * 3, y * (i.w * 3 + 1) + 1, (y + 1) * (i.w * 3 + 1)); x0 += i.w; } }
  return { w, h, raw };
}
function stack(imgs) {
  const w = Math.max(...imgs.map((i) => i.w)), h = imgs.reduce((s, i) => s + i.h, 0), raw = Buffer.alloc((w * 3 + 1) * h, 255);
  let y0 = 0; for (const i of imgs) { for (let y = 0; y < i.h; y++) { raw[(y0 + y) * (w * 3 + 1)] = 0; i.raw.copy(raw, (y0 + y) * (w * 3 + 1) + 1, y * (i.w * 3 + 1) + 1, (y + 1) * (i.w * 3 + 1)); } y0 += i.h; }
  return { w, h, raw };
}

/* ---------------------------------------------------------------- the figures, posed by the page's own code */
const tick = () => new Promise((r) => setTimeout(r, 0));
mkdirSync(OUT, { recursive: true });
const rows = [];
for (const m of list) {
  let arrived = false;
  const fig = MF.make(THREE, m, { roll: 0, onArrive: () => { arrived = true; } });
  for (let i = 0; i < 50 && !arrived; i++) await tick();
  if (!arrived) console.log(`${m.id}: the sculpted body did not load - proofing the built one`);
  fig.group.updateMatrixWorld(true);
  const A = fig.A, model = D.components.animalModel.heroes.models[m.figure.hero] || {};
  const paintOf = (mat) => {
    const key = model.paint && model.paint[mat.name], hex = key && m.figure.form[key];
    return lin(hex || '#' + (mat.color ? mat.color.getHexString() : '888888'));
  };
  const you = { x: 1.2, z: 4 }, poses = [];
  /* waiting: you come near, it turns to you */
  const run = (st, secs) => { for (let s = 0; s < secs; s += 1 / 30) MF.step(fig, 1 / 30, { you, now: s }, st); };
  run({ is: 'wait' }, 2.5); poses.push('waiting');
  const shots = [];
  const shoot = (label, turn = 70) => {
    const target = new THREE.Vector3(0, A.Hh * 0.55, 0), cam = camera(target, A.L * 2.4, fig.yaw * 180 / Math.PI + turn, 16, 40);
    const c = canvas(W * SS, Hpx * SS); sky(c); ground(c, cam, '#8E9A6A'); draw(c, cam, fig.group, paintOf);
    shots.push(down(c)); console.log(`  ${m.id}: ${label}`);
  };
  shoot('waiting, turned to you (seen from the front quarter)', 40);
  run({ is: 'fight', seat: 0, exchanges: 0 }, 0.4);
  run({ is: 'fight', seat: 0, exchanges: 1, wounded: 'you' }, 0.55);
  shoot('striking (it won the exchange)');
  fig.fallen = 1; run({ is: 'fallen' }, 2.4);
  shoot('fallen, its extras dying down');
  const row = join3(shots);
  writeFileSync(join(OUT, `${m.id}.png`), png(row));
  rows.push(row);
}
writeFileSync(join(OUT, 'sheet.png'), png(stack(rows)));
console.log(`wrote ${rows.length} proof(s) and sheet.png to docs/world/proofs/monsters/`);
