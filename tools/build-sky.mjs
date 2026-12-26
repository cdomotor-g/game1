#!/usr/bin/env node
/*
 * build-sky.mjs - packs the real sky into docs/world/sky/stars.js, the one star file the observatory reads (docs/js/nightsky.js).
 *
 *   node tools/build-sky.mjs <folder of d3-celestial's data>
 *
 * The folder is the `data/` of the npm package d3-celestial (BSD-3-Clause, Olaf Frohn): stars.6.json, starnames.json,
 * constellations.json, constellations.lines.json and mw.json. They are read, never kept: what the game ships is the pack, with
 * the licence beside it (docs/world/sky/README.md says where every figure comes from).
 *
 * With stars.8.json in the folder too it also writes docs/world/sky/faint.js: the 36,000 fainter stars, magnitude 6 to 8, that only a
 * telescope shows, six bytes each (place to 20 arcseconds, brightness, colour). The page fetches it when somebody looks through one.
 *
 * What is in the pack: every star to magnitude 6 (J2000 place, brightness, colour), the names of the ones that have one, the
 * constellations' stick figures and where their names go, and the Milky Way as a grid of soft dots, each as bright as the number
 * of the source's outlines it lies in. Nothing is added by hand.
 */
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const src = process.argv[2];
if (!src) { console.error('usage: node tools/build-sky.mjs <folder of d3-celestial data>'); process.exit(2); }
const OUT = join(dirname(fileURLToPath(import.meta.url)), '..', 'docs', 'world', 'sky', 'stars.js');
const read = (f) => JSON.parse(readFileSync(join(src, f), 'utf8'));
const deg = Math.PI / 180, r2 = (x) => Math.round(x * 100) / 100, r3 = (x) => Math.round(x * 1000) / 1000;
const ra = (x) => ((x % 360) + 360) % 360;
const vec = ([l, b]) => [Math.cos(b * deg) * Math.cos(l * deg), Math.cos(b * deg) * Math.sin(l * deg), Math.sin(b * deg)];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

const stars = read('stars.6.json').features.map((f) => ({ id: f.id, ra: ra(f.geometry.coordinates[0]), dec: f.geometry.coordinates[1], mag: f.properties.mag, bv: Number(f.properties.bv) || 0 }))
  .sort((a, b) => a.mag - b.mag);
const nm = read('starnames.json');
const names = [];
stars.forEach((s, i) => { const n = nm[s.id]; if (!n) return; if (n.name || (n.bayer && s.mag < 4.6)) names.push([i, n.name || '', n.bayer || '', n.c || '']); });

const cons = read('constellations.json').features, lines = read('constellations.lines.json').features;
const place = {};
for (const c of cons) (place[c.id] = place[c.id] || []).push(c.geometry.coordinates);
const constellations = {};
for (const l of lines) {
  const k = l.id, have = constellations[k];
  const L = l.geometry.coordinates.map((s) => s.flatMap(([a, b]) => [r2(ra(a)), r2(b)]));
  if (have) { have.lines.push(...L); continue; }
  const c = cons.find((x) => x.id === k), v = place[k].map(vec).reduce((a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]]);
  constellations[k] = { name: c.properties.la || c.properties.name, rank: Number(c.properties.rank) || 3, at: [r2(ra(Math.atan2(v[1], v[0]) / deg)), r2(Math.asin(v[2] / Math.hypot(...v)) / deg)], lines: L };
}

/* the Milky Way: a point is inside an outline when the arc from it to the north pole of the galaxy (inside none) crosses it an odd number of times */
const NGP = vec([192.85948, 27.12825]), L0 = 122.93192 * deg, dn = 27.12825 * deg, an = 192.85948 * deg;
const fromGal = (l, b) => { const s = Math.sin(b) * Math.sin(dn) + Math.cos(b) * Math.cos(dn) * Math.cos(L0 - l), y = Math.cos(b) * Math.sin(L0 - l), x = Math.sin(b) * Math.cos(dn) - Math.cos(b) * Math.sin(dn) * Math.cos(L0 - l); return [ra((an + Math.atan2(y, x)) / deg), Math.asin(s) / deg]; };
const edges = read('mw.json').features.map((f) => { const E = []; for (const poly of f.geometry.coordinates) for (const ring of poly) for (let i = 0; i < ring.length; i++) { const a = vec(ring[i]), b = vec(ring[(i + 1) % ring.length]); if (dot(a, b) < 0.9999999999) E.push([a, b, cross(a, b)]); } return E; });
const inside = (p, E) => {
  const n = cross(p, NGP); let odd = false;
  for (const [a, b, m] of E) {
    const s1 = dot(n, a), s2 = dot(n, b); if ((s1 > 0) === (s2 > 0)) continue;
    const t1 = dot(m, p), t2 = dot(m, NGP); if ((t1 > 0) === (t2 > 0)) continue;
    const x = cross(n, m), k = Math.sign(dot(x, a) + dot(x, b)); if (k * (dot(x, p) + dot(x, NGP)) > 0) odd = !odd;
  }
  return odd;
};
const STEP = 1.5, milky = [];
for (let b = -36; b <= 36; b += STEP) for (let l = 0, dl = STEP / Math.cos(b * deg); l < 360 - dl / 2; l += dl) {
  const at = fromGal(l * deg, b * deg), p = vec(at); let k = 0;
  for (const E of edges) if (inside(p, E)) k++;
  if (k) milky.push([r2(at[0]), r2(at[1]), k]);
}

const pack = {
  epoch: 'J2000', milkyStep: STEP,
  stars: stars.flatMap((s) => [r3(s.ra), r3(s.dec), s.mag, r2(s.bv)]), names, constellations, milky: milky.flat(),
};
writeFileSync(OUT, `/* The real sky, packed by tools/build-sky.mjs from d3-celestial's data (Olaf Frohn, BSD-3-Clause: docs/world/sky/README.md). Do not edit. */\n(typeof window !== 'undefined' ? window : globalThis).SkyStars = ${JSON.stringify(pack)};\n`);
console.log(`${stars.length} stars, ${names.length} named, ${Object.keys(constellations).length} constellations, ${milky.length} dots of Milky Way`);

if (existsSync(join(src, 'stars.8.json'))) {
  const have = new Set(stars.map((s) => s.id)), far = read('stars.8.json').features.filter((f) => !have.has(f.id) && f.properties.mag > 5.9).sort((a, b) => a.properties.mag - b.properties.mag), b = Buffer.alloc(far.length * 6);
  far.forEach((f, i) => { const [x, y] = f.geometry.coordinates; b.writeUInt16LE(Math.round((ra(x) / 360) * 65536) % 65536, i * 6); b.writeInt16LE(Math.round((y / 90) * 32767), i * 6 + 2); b.writeUInt8(Math.round(f.properties.mag * 20), i * 6 + 4); b.writeInt8(Math.max(-127, Math.min(127, Math.round((Number(f.properties.bv) || 0) * 50))), i * 6 + 5); });
  writeFileSync(join(dirname(OUT), 'faint.js'), `/* The stars too faint for the eye, packed by tools/build-sky.mjs from d3-celestial's data (docs/world/sky/README.md). Do not edit. */\n(typeof window !== 'undefined' ? window : globalThis).SkyFaint = '${b.toString('base64')}';\n`);
  console.log(`${far.length} fainter stars`);
}
