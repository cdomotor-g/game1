#!/usr/bin/env node
/*
 * Make the ground's surfaces: grass, straw, scrub, leaf litter, sand, bare rock, snow, marsh and trodden
 * earth, each a square of ground seen from straight above that repeats without a seam. Nothing is a
 * photograph and nothing is bought: every blade, leaf, stone, twig and grain is laid here at its true size,
 * so there is no licence to keep and any of it can be made again. For each surface this writes, into
 * docs/world/ground/surfaces/, its colour and its height (what the page works its bumps out from) at two sizes,
 * and surfaces.js, which says how high each stands and what its colours average to.
 *
 *   node tools/ground/make-surfaces.mjs [--only=meadow,sand] [--look=<folder>]     # --look also draws each one lit
 *
 * Needs @napi-rs/canvas to write the pictures (tools/nobrowser/README.md says how it is set up).
 */
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url'; import { Worker, isMainThread, workerData, parentPort } from 'node:worker_threads';
import { Tile, ink, mix, scale, lerp, clamp, smooth, srgb } from './paint-kit.mjs';
const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.join(HERE, '../..'), OUT = path.join(ROOT, 'docs/world/ground/surfaces');
const PX = 2048, I = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, Array.isArray(v) ? v.map(ink) : ink(v)]));
const C = I({
  soil: '#4a3a2a', soilDark: '#2f251b', soilPale: '#7a6448', dust: '#a08a66', mud: '#2d271d', mudPale: '#4d4531',
  green: ['#6b7d36', '#7a8a40', '#5f7431', '#8a964a', '#566a2e', '#96a057'], greenRoot: ['#3f4a22', '#485226', '#565a2e'], moss: ['#5b6b2a', '#4c5e26', '#6e7a33'],
  straw: ['#b9a56c', '#a8935a', '#cbb980', '#96824e', '#c2ab6e'], strawRoot: ['#7d6a40', '#6b5a37', '#8a7648'],
  leaf: ['#6b5138', '#7d6244', '#5b4330', '#8b7350', '#4b382a', '#978160', '#6d5f45', '#755038', '#7f6f55', '#58503c'], needle: ['#7d5a34', '#6a4b2c', '#8f6b3e'], bark: ['#54432f', '#6b573f', '#43362a', '#7a6850'],
  stone: ['#8f887b', '#a29a8a', '#77716a', '#b0a694', '#86796a', '#9c8f7c'], stonePale: ['#b9ae9a', '#c7bda9', '#a79c89'], lichen: ['#a3a36a', '#c0bca0', '#7f8a5c'],
  sand: '#cdb488', sandDark: '#a88e64', sandPale: '#e0cda6', shell: ['#efe6d4', '#d9c3a8', '#c9a88c', '#f4eee2'], snow: '#eef3f8', snowBlue: '#cfdcea',
});
const T = (m, seed) => new Tile(m, PX, seed), J = (t, c, k = 0.2) => scale(c, 1 - k + t.r() * k * 2);
/** Earth with its own crumbs: what every other surface lies on. */
function earth(t, dark, pale, rough = 1, crumb = 9000) {
  t.base((u, v) => { const a = t.noise.fbm(u, v, 5, 6, 0.55), b = t.noise.fbm(u + 0.3, v + 0.7, 40, 4), g = t.noise.one(u, v, 700); return [(a - 0.5) * 0.03 * rough + (b - 0.5) * 0.012 * rough + g * 0.0015, scale(mix(dark, pale, clamp(a * 0.9 + (b - 0.5) * 0.8)), 0.82 + g * 0.36)]; });
  t.scatter(crumb * t.m * t.m / 9, (x, y) => { const s = 0.0025 + t.r() ** 4 * 0.012; t.stone({ x, y, r: s, flat: 0.7, turn: t.r() * 6, stretch: 1 + t.r() * 0.5, colour: J(t, mix(dark, pale, 0.25 + t.r() * 0.7), 0.15), sink: 0.25, angular: true }); });
  return t;
}
/** Grass: clumps of blades leaning their own way. o: { n, len:[a,b], wide:[a,b], tip, root, dry, rise } */
function grass(t, o) {
  const per = Math.round(t.m * 4.5);
  const dens = (u, v) => clamp((t.noise.fbm(u + 0.11, v + 0.23, Math.round(t.m * 2), 3) - (o.gap || 0)) * 2.6 + (o.floor || 0));
  t.scatter(Math.round(o.n * t.m * t.m), (x, y, u, v) => {
    const c = t.noise.cells(u, v, per), lean = c[2] * 6.283 + (t.r() - 0.5) * 2.7, dry = t.r() < (o.dry || 0) * (0.4 + 1.2 * t.noise.fbm(u, v, 4, 3)), len = lerp(o.len[0], o.len[1], t.r() ** 1.5) * (0.75 + 0.5 * dens(u, v)), tone = 0.78 + 0.44 * t.noise.fbm(u + 0.5, v, Math.round(t.m * 3), 3);
    t.blade({ x, y, dir: lean, len, wide: lerp(o.wide[0], o.wide[1], t.r()), bend: (t.r() - 0.5) * 2.4, rise: len * (o.rise || 0.4) * (0.4 + t.r() * 0.8), root: scale(J(t, t.pick(dry ? C.strawRoot : C.greenRoot), 0.15), tone), tip: scale(J(t, t.pick(dry ? C.straw : C.green), 0.14), tone) });
  }, (u, v) => dens(u, v));
}
const leaves = (t, n, keep, list = C.leaf, size = [0.03, 0.075]) => t.scatter(Math.round(n * t.m * t.m), (x, y) => { const len = lerp(size[0], size[1], t.r()); t.leaf({ x, y, dir: t.r() * 6.283, len, wide: len * (0.38 + t.r() * 0.3), colour: J(t, t.pick(list), 0.18), curl: t.r() * 1.2, lift: 0.002 + t.r() * 0.01, lobes: t.r() < 0.3 ? 3 : 0, belly: 0.6 + t.r() * 0.5 }); }, keep);
const twigs = (t, n, len = [0.05, 0.25]) => t.scatter(Math.round(n * t.m * t.m), (x, y) => t.twig({ x, y, dir: t.r() * 6.283, len: lerp(len[0], len[1], t.r() ** 2), wide: 0.0025 + t.r() ** 3 * 0.008, colour: J(t, t.pick(C.bark)), forks: t.r() < 0.5 ? 1.5 : 0 }));
const stones = (t, n, r, list, keep, o = {}) => t.scatter(Math.round(n * t.m * t.m), (x, y) => { const s = lerp(r[0], r[1], t.r() ** 3.2); t.stone({ x, y, r: s, flat: 0.4 + t.r() * 0.3, turn: t.r() * 6.283, stretch: 1 + t.r() * 0.6, colour: J(t, t.pick(list), 0.14), sink: 0.15 + t.r() * 0.3, angular: t.r() < (o.angular ?? 0.5), rough: 1 }); }, keep);
const patch = (t, per, lo, hi, off = 0) => (u, v) => smooth(lo, hi, t.noise.fbm(u + off, v + off * 1.7, per, 4));

export const SURFACES = {
  meadow(t = T(3, 11)) { earth(t, C.greenRoot[0], C.greenRoot[1]); t.scatter(30000, (x, y) => t.blade({ x, y, dir: t.r() * 6.283, len: 0.012 + t.r() * 0.03, wide: 0.003, bend: 1, rise: 0.012, root: C.greenRoot[1], tip: J(t, t.pick(C.green), 0.15) })); leaves(t, 6, null, C.straw, [0.02, 0.05]); grass(t, { n: 3800, len: [0.03, 0.08], wide: [0.0025, 0.005], dry: 0.22, floor: 0.95, rise: 0.25 }); grass(t, { n: 3300, len: [0.05, 0.13], wide: [0.003, 0.006], dry: 0.05, floor: 0.6, rise: 0.4 });
    t.scatter(900, (x, y) => { for (let k = 0, a = t.r() * 6.28; k < 3; k++) t.leaf({ x: x + Math.cos(a + k * 2.09) * 0.008, y: y + Math.sin(a + k * 2.09) * 0.008, dir: a + k * 2.09, len: 0.015, wide: 0.013, colour: J(t, C.green[k + 1], 0.1), curl: 0.2, lift: 0.045, belly: 1.3 }); }, patch(t, 3, 0.5, 0.62)); return t.hollow(0.02, 0.8); },
  'dry-grass'(t = T(3, 23)) { earth(t, C.soil, C.dust); stones(t, 60, [0.004, 0.03], C.stonePale); grass(t, { n: 2300, len: [0.03, 0.1], wide: [0.002, 0.004], dry: 1.4, floor: 0.35, gap: 0.12, rise: 0.18 }); grass(t, { n: 2600, len: [0.05, 0.16], wide: [0.0022, 0.0045], dry: 0.85, floor: 0.2, gap: 0.2, rise: 0.42 }); twigs(t, 2, [0.03, 0.1]); return t.hollow(0.016, 0.9); },
  scrub(t = T(3, 37)) { earth(t, C.soil, C.soilPale, 1.3); stones(t, 75, [0.003, 0.042], C.stone.map((c, i) => mix(c, C.soilPale, 0.25 + 0.08 * i)), patch(t, 4, 0.4, 0.62, 0.3)); leaves(t, 230, patch(t, 3, 0.42, 0.62), C.leaf, [0.012, 0.035]); grass(t, { n: 1900, len: [0.04, 0.13], wide: [0.0022, 0.0045], dry: 0.8, floor: 0, gap: 0.26, rise: 0.4 }); twigs(t, 14, [0.04, 0.3]); t.scatter(700, (x, y) => t.leaf({ x, y, dir: t.r() * 6.28, len: 0.014, wide: 0.007, colour: J(t, t.pick(C.moss)), curl: 0.3, lift: 0.02 }), patch(t, 4, 0.55, 0.66, 0.4)); return t.hollow(0.014, 0.85); },
  forest(t = T(3, 41)) { earth(t, C.soilDark, C.soil, 1.2); twigs(t, 16, [0.05, 0.25]); leaves(t, 900, null, C.leaf.map((c) => scale(c, 0.6)), [0.02, 0.06]); t.scatter(Math.round(700 * t.m * t.m), (x, y) => t.blade({ x, y, dir: t.r() * 6.283, len: 0.04 + t.r() * 0.05, wide: 0.0016, bend: (t.r() - 0.5) * 0.5, rise: 0.004, root: J(t, t.pick(C.needle)), tip: J(t, t.pick(C.needle)) })); leaves(t, 560, (u, v) => 0.25 + 0.75 * patch(t, 5, 0.38, 0.6)(u, v)); leaves(t, 45, null, C.leaf.map((c) => scale(c, 1.35)), [0.04, 0.085]); twigs(t, 9, [0.08, 0.4]);
    t.scatter(26000, (x, y) => t.blade({ x, y, dir: t.r() * 6.283, len: 0.008 + t.r() * 0.012, wide: 0.0028, bend: 1, rise: 0.012, root: C.greenRoot[1], tip: J(t, t.pick(C.moss)) }), patch(t, 4, 0.56, 0.66, 0.2)); grass(t, { n: 260, len: [0.05, 0.13], wide: [0.003, 0.005], dry: 0.1, floor: -0.35, gap: 0.3, rise: 0.4 }); return t.hollow(0.011, 0.95); },
  sand(t = T(3, 53)) { const N = t.noise; t.base((u, v) => { const wx = N.fbm(u, v, 3, 3) * 0.1, wy = N.fbm(u + 0.4, v + 0.2, 3, 3) * 0.09, ph = (v + wy) * 34 + (N.fbm(u + wx, v, 9, 2) - 0.5) * 2.2 + u * 2, s = ph - Math.floor(ph), rip = s < 0.68 ? s / 0.68 : (1 - s) / 0.32, soft = smooth(0.32, 0.62, N.fbm(u + 0.7, v + 0.1, 3, 3)), big = N.fbm(u, v, 4, 4), g = N.one(u, v, 1000), g2 = N.one(u + 0.3, v, 800); return [rip * rip * (3 - 2 * rip) * 0.006 * soft + (big - 0.5) * 0.02 + g * 0.0009, scale(mix(C.sandDark, C.sandPale, clamp(0.42 + (big - 0.5) * 0.9 + (rip - 0.5) * 0.24 * soft + (g2 - 0.5) * 0.35)), 0.86 + g * 0.28)]; });
    stones(t, 42, [0.0025, 0.012], [...C.stonePale, ...C.stone], patch(t, 5, 0.45, 0.6), { angular: 0.1 }); t.scatter(180, (x, y) => t.leaf({ x, y, dir: t.r() * 6.28, len: 0.008 + t.r() * 0.018, wide: 0.007 + t.r() * 0.012, colour: J(t, t.pick(C.shell), 0.08), curl: 0.9, lift: 0.004, belly: 1.2 }), patch(t, 5, 0.45, 0.6)); twigs(t, 0.7, [0.03, 0.12]); return t.hollow(0.012, 0.5); },
  rock(t = T(4, 61)) { const N = t.noise; earth(t, C.soilPale, C.dust, 0.8); const st = C.stone; t.base((u, v) => { const wx = (N.fbm(u, v, 5, 5) - 0.5) * 0.3, wy = (N.fbm(u + 0.5, v + 0.5, 5, 5) - 0.5) * 0.3, [a, b, id] = N.cells(u + wx, v + wy, 3), [a2, b2, i2] = N.cells(u + wx * 0.7 + 0.2, v + wy * 0.7, 9), [a3, b3, i3] = N.cells(u + wx * 0.5, v + wy * 0.5 + 0.3, 26), big = N.fbm(u, v, 4, 6, 0.55), fine = N.fbm(u + 0.2, v + 0.4, 60, 4);
      const crack = (e, w) => smooth(0, w, e + (fine - 0.5) * 0.06), k1 = crack(b - a, 0.05), k2 = lerp(1, crack(b2 - a2, 0.07), smooth(0.35, 0.6, N.fbm(u + 0.8, v, 4, 3))), k3 = lerp(1, crack(b3 - a3, 0.12), smooth(0.5, 0.7, N.fbm(u, v + 0.6, 5, 3))), lie = (id - 0.5) * 0.09 + (i2 - 0.5) * 0.035 * k2 + (i3 - 0.5) * 0.012, bare = smooth(0.36, 0.5, big + (id - 0.5) * 0.3);
      const h = bare * (0.05 + lie + k1 * 0.03 + k2 * 0.012 + k3 * 0.005 + (big - 0.5) * 0.09) + (fine - 0.5) * 0.008, up = bare * (0.35 + 0.65 * k1) * (0.6 + 0.4 * k2), col = mix(mix(st[Math.floor(i2 * 5.99)], st[2], 0.45), st[1], clamp((big - 0.45) * 1.6 + (id - 0.4) * 0.5)); return [h, scale(mix(mix(C.soilPale, C.stone[4], 0.5), col, up), (0.72 + fine * 0.52) * (0.72 + 0.28 * k3))]; });
    stones(t, 260, [0.004, 0.075], C.stone, (u, v) => 1 - 0.75 * smooth(0.0, 0.16, N.fbm(u, v, 4, 6, 0.55) - 0.36), { angular: 0.9 }); t.scatter(1500, (x, y) => { const c = t.pick(C.lichen), R = 0.006 + t.r() ** 3 * 0.05, n = Math.ceil(R * t.k), sp = t.r(); for (let j = -n; j <= n; j++) for (let i = -n; i <= n; i++) { const d = Math.hypot(i, j) / n; if (N.one(i / t.k * 1.5 + sp, j / t.k * 1.5, 190) < 0.35 + d * d * 0.7) continue; const X = (((Math.round(x * t.k) + i) % PX) + PX) % PX, Y = (((Math.round(y * t.k) + j) % PX) + PX) % PX, o = (Y * PX + X) * 3; for (let q = 0; q < 3; q++) t.c[o + q] = lerp(t.c[o + q], c[q] * 0.9, 0.55); } }, patch(t, 4, 0.48, 0.62)); grass(t, { n: 330, len: [0.03, 0.09], wide: [0.002, 0.004], dry: 0.9, floor: -0.25, gap: 0.33, rise: 0.35 }); return t.hollow(0.02, 0.95); },
  snow(t = T(4, 71)) { const N = t.noise; return t.base((u, v) => { const a = N.fbm(u, v, 3, 5, 0.45), b = N.fbm(u * 1 + 0.3, v * 1, 16, 3), g = N.one(u, v, 1000), g2 = N.one(u + 0.5, v, 500); return [(a - 0.5) * 0.09 + (b - 0.5) * 0.008 + g * 0.0012, scale(mix(C.snowBlue, C.snow, clamp(0.55 + (a - 0.5) * 1.5 + (g2 - 0.5) * 0.3)), 0.95 + g * 0.07)]; }).hollow(0.03, 0.35); },
  marsh(t = T(3, 83)) { earth(t, C.mud, C.mudPale, 1.6, 2500); leaves(t, 60, null, C.leaf.map((c) => scale(c, 0.5)), [0.02, 0.06]); t.scatter(30000, (x, y) => t.blade({ x, y, dir: t.r() * 6.283, len: 0.01 + t.r() * 0.016, wide: 0.003, bend: 1, rise: 0.012, root: C.greenRoot[0], tip: J(t, t.pick(C.moss)) }), patch(t, 4, 0.45, 0.56)); grass(t, { n: 1500, len: [0.08, 0.24], wide: [0.004, 0.008], dry: 0.35, floor: -0.1, gap: 0.3, rise: 0.35 }); return t.hollow(0.018, 0.95); },
  /* earth trodden hard: the roads, the lanes and anywhere worn bare */
  track(t = T(3, 97)) { const N = t.noise; t.base((u, v) => { const a = N.fbm(u, v, 4, 5, 0.5), b = N.fbm(u + 0.6, v + 0.2, 34, 4), g = N.one(u, v, 800), [d, e] = N.cells(u + (b - 0.5) * 0.03, v + (a - 0.5) * 0.05, 22), crack = 1 - smooth(0, 0.05, e - d), dry = smooth(0.52, 0.64, a); return [(a - 0.5) * 0.024 + (b - 0.5) * 0.008 + g * 0.001 - crack * dry * 0.005, scale(mix(C.soil, C.dust, clamp(0.46 + (a - 0.5) * 0.6 + (b - 0.5) * 0.5)), (0.84 + g * 0.32) * (1 - crack * dry * 0.35))]; });
    t.scatter(26000, (x, y) => { const s = 0.002 + t.r() ** 4 * 0.007; t.stone({ x, y, r: s, flat: 0.5, turn: t.r() * 6, colour: J(t, mix(C.soilPale, C.dust, t.r()), 0.2), sink: 0.35, angular: true }); }, patch(t, 6, 0.4, 0.65)); stones(t, 75, [0.004, 0.032], [...C.stone, ...C.stonePale], null, { angular: 0.4 }); t.scatter(500, (x, y) => t.blade({ x, y, dir: t.r() * 6.28, len: 0.02 + t.r() * 0.05, wide: 0.0025, bend: 0.4, rise: 0.003, root: t.pick(C.strawRoot), tip: t.pick(C.straw) })); return t.hollow(0.009, 0.7); },
};

/* ------------------------------------------------------------------ writing */
function write(id, look) {
  const { createCanvas } = createRequire(path.join(ROOT, 'tools/nobrowser/page.cjs'))('@napi-rs/canvas');
  let t = SURFACES[id]().half(); const mean = t.mean(), info = {};
  const s = Float32Array.from(t.h).sort(), lo = s[Math.floor(s.length * 0.002)], hi = s[Math.floor(s.length * 0.998)];
  for (const px of [1024, 512]) {
    while (t.n > px) t = t.half();
    const n = t.n, cv = createCanvas(n, n), x = cv.getContext('2d'), d = x.createImageData(n, n), hv = createCanvas(n, n), hx = hv.getContext('2d'), e = hx.createImageData(n, n);
    for (let i = 0; i < n * n; i++) { for (let c = 0; c < 3; c++) d.data[i * 4 + c] = Math.round(clamp(srgb(t.c[i * 3 + c])) * 255); d.data[i * 4 + 3] = 255; e.data[i * 4] = e.data[i * 4 + 1] = e.data[i * 4 + 2] = Math.round(clamp((t.h[i] - lo) / (hi - lo)) * 255); e.data[i * 4 + 3] = 255; }
    x.putImageData(d, 0, 0); hx.putImageData(e, 0, 0); fs.mkdirSync(OUT, { recursive: true });
    const size = {}; for (const [k, q, c] of [['colour', 78, cv], ['height', 82, hv]]) { const b = c.toBuffer('image/webp', q); fs.writeFileSync(path.join(OUT, `${id}-${k}-${px}.webp`), b); size[k] = b.length; } info[px] = size;
    if (look && px === 1024) { // lit from the side, as an afternoon does
      const L = [-0.62, -0.42, 0.66], k = n / t.m, o = createCanvas(n, n), ox = o.getContext('2d'), od = ox.createImageData(n, n); for (let y = 0; y < n; y++) for (let X = 0; X < n; X++) { const at = (a, b) => t.h[((b + n) % n) * n + ((a + n) % n)], gx = (at(X + 1, y) - at(X - 1, y)) * k * 0.5 * 0.8, gy = (at(X, y + 1) - at(X, y - 1)) * k * 0.5 * 0.8, l = 1 / Math.hypot(gx, gy, 1), dd = Math.max(0, (-gx * L[0] - gy * L[1] + L[2]) * l), i = y * n + X; for (let c = 0; c < 3; c++) od.data[i * 4 + c] = clamp(srgb(clamp(t.c[i * 3 + c] * (0.45 + dd * 1.05)))) * 255; od.data[i * 4 + 3] = 255; } ox.putImageData(od, 0, 0); fs.mkdirSync(look, { recursive: true }); fs.writeFileSync(path.join(look, `${id}.png`), o.toBuffer('image/png')); }
  }
  return { id, metres: t.m, high: +(hi - lo).toFixed(4), mean: '#' + mean.map((v) => Math.round(clamp(srgb(v)) * 255).toString(16).padStart(2, '0')).join(''), bytes: info };
}
if (!isMainThread) parentPort.postMessage(write(workerData.id, workerData.look));
else if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const arg = (k) => (process.argv.find((a) => a.startsWith(`--${k}=`)) || '').split('=')[1], ids = (arg('only') || Object.keys(SURFACES).join()).split(',').filter((i) => SURFACES[i]), file = path.join(OUT, 'surfaces.js'), done = {};
  if (fs.existsSync(file)) Object.assign(done, JSON.parse(fs.readFileSync(file, 'utf8').replace(/^[^{]*/, '').replace(/;\s*$/, '')));
  const queue = [...ids], next = () => new Promise((ok, no) => { const id = queue.shift(); if (!id) return ok(); const w = new Worker(fileURLToPath(import.meta.url), { workerData: { id, look: arg('look') } }); w.on('error', no); w.on('message', (r) => { const { id: i, bytes, ...rest } = r; delete done[i]; done[i] = rest; console.log(i.padEnd(10), r.mean, `${r.metres} m, ${Math.round(r.high * 1000)} mm high, ${Object.entries(bytes).map(([p, b]) => `${p}: ${Math.round((b.colour + b.height) / 1024)} KB`).join(', ')}`); next().then(ok, no); }); });
  await Promise.all([1, 2, 3, 4].map(next));
  const sorted = Object.fromEntries(Object.keys(SURFACES).filter((i) => done[i]).map((i) => [i, done[i]]));
  fs.writeFileSync(file, `/* written by tools/ground/make-surfaces.mjs: how wide a repeat is, how high it stands, and what its colours average to */\nwindow.GroundSurfaces = ${JSON.stringify(sorted, null, 1)};\n`);
}
