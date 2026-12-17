#!/usr/bin/env node
/**
 * Draws the tree token (a grown tree on one face, a sapling on the other), the
 * weed token and the face of every commodity token into docs/art/tokens/.
 *
 * A commodity token's face is its good's picture (tools/lib/goods.mjs, the same
 * drawing docs/art/icons/ carries) on a pale ground of its category's ink, with
 * its pricing model's mark in the lower-right flat. Where things sit is
 * data/components.json tokens.commodity.face and marks.pricing.onToken.
 *
 * What a token IS is data/components.json `tokens.tree` and `tokens.weed`: the
 * shape, the size across the flats, the wash's ink name. The pictures are drawn
 * here from those and nothing else, in the two-plate contract every generated
 * piece keeps (docs/art/01-two-plate-system.md): #wash is a flat tint, #ink is
 * the line in soot alone, #grime is empty - a 21 mm chit has no room to be dirty.
 * Delete the wash and the picture still reads. No number and no word on any face.
 *
 * Usage: node tools/build-tokens.mjs [--check]
 */
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { readPalette, inkHex } from './lib/palette.mjs';
import { goodPlates, goodInk } from './lib/goods.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const OUT = join(ROOT, 'docs', 'art', 'tokens');
const check = process.argv.includes('--check');
const C = JSON.parse(readFileSync(join(ROOT, 'data/components.json'), 'utf8'));
const P = readPalette(ROOT);
const ink = (n) => inkHex(n, P);
const SOOT = P.ink.soot.hex, TALLOW = P.paper.tallow.hex;
const f = (n) => Math.round(n * 100) / 100;

/** A flat-top hexagon's corners, centred on (cx, cy), `across` mm flat to flat. */
function hex(cx, cy, across) {
  const r = across / Math.sqrt(3);
  return Array.from({ length: 6 }, (_, i) => { const a = (Math.PI / 3) * i; return `${f(cx + r * Math.cos(a))},${f(cy + r * Math.sin(a))}`; }).join(' ');
}
const W = (n) => (n < 0 ? 0 : n);
const mixHex = (a, b, t) => '#' + [1, 3, 5].map((i) => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - t) + parseInt(b.slice(i, i + 2), 16) * t).toString(16).padStart(2, '0')).join('');

/** One face as a standalone SVG: size mm square, wash, ink. */
function face(token, wash, drawing) {
  const s = token.acrossFlatsMm, pad = 1, size = (s * 2) / Math.sqrt(3) + pad * 2, c = size / 2;
  const line = f(s * 0.034);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${f(size)} ${f(size)}" width="${f(size)}mm" height="${f(size)}mm">
  <g id="wash"><polygon points="${hex(c, c, s)}" fill="${wash}"/>${drawing.wash(c, s)}</g>
  <g id="ink" fill="none" stroke="${SOOT}" stroke-width="${line}" stroke-linecap="round" stroke-linejoin="round"><polygon points="${hex(c, c, s)}"/>${drawing.ink(c, s)}</g>
  <g id="grime"/>
</svg>
`;
}

const tierPath = (cx, top, bot, w) => `M${f(cx)},${f(top)} L${f(cx + w)},${f(bot)} L${f(cx - w)},${f(bot)} Z`;
const grown = {
  wash: (c, s) => [0, 1, 2].map((k) => `<path d="${tierPath(c, c - s * (0.36 - k * 0.02) + k * s * 0.17, c - s * 0.02 + k * s * 0.17, s * (0.2 + k * 0.055))}" fill="${mixHex(ink('verdigris'), SOOT, 0.25 + k * 0.1)}"/>`).join('') +
    `<rect x="${f(c - s * 0.035)}" y="${f(c + s * 0.26)}" width="${f(s * 0.07)}" height="${f(s * 0.16)}" fill="${mixHex(ink('oxide'), SOOT, 0.5)}"/>`,
  ink: (c, s) => [0, 1, 2].map((k) => `<path d="${tierPath(c, c - s * (0.36 - k * 0.02) + k * s * 0.17, c - s * 0.02 + k * s * 0.17, s * (0.2 + k * 0.055))}"/>`).join('') +
    `<rect x="${f(c - s * 0.035)}" y="${f(c + s * 0.26)}" width="${f(s * 0.07)}" height="${f(s * 0.16)}"/>` +
    [0, 1, 2].map((k) => { const y = c - s * 0.02 + k * s * 0.17; return `<path d="M${f(c - s * 0.08)},${f(y - s * 0.08)} l${f(-s * 0.04)},${f(s * 0.07)} M${f(c + s * 0.04)},${f(y - s * 0.1)} l${f(-s * 0.05)},${f(s * 0.08)}" stroke-width="${f(s * 0.02)}"/>`; }).join(''),
};
const sapling = {
  wash: (c, s) => `<ellipse cx="${f(c - s * 0.12)}" cy="${f(c - s * 0.06)}" rx="${f(s * 0.12)}" ry="${f(s * 0.06)}" transform="rotate(-30 ${f(c - s * 0.12)} ${f(c - s * 0.06)})" fill="${mixHex(ink('verdigris'), TALLOW, 0.2)}"/>` +
    `<ellipse cx="${f(c + s * 0.12)}" cy="${f(c - s * 0.14)}" rx="${f(s * 0.12)}" ry="${f(s * 0.06)}" transform="rotate(30 ${f(c + s * 0.12)} ${f(c - s * 0.14)})" fill="${mixHex(ink('verdigris'), TALLOW, 0.2)}"/>`,
  ink: (c, s) => `<path d="M${f(c)},${f(c + s * 0.3)} Q${f(c + s * 0.02)},${f(c + s * 0.1)} ${f(c)},${f(c - s * 0.2)}"/>` +
    `<ellipse cx="${f(c - s * 0.12)}" cy="${f(c - s * 0.06)}" rx="${f(s * 0.12)}" ry="${f(s * 0.06)}" transform="rotate(-30 ${f(c - s * 0.12)} ${f(c - s * 0.06)})"/>` +
    `<ellipse cx="${f(c + s * 0.12)}" cy="${f(c - s * 0.14)}" rx="${f(s * 0.12)}" ry="${f(s * 0.06)}" transform="rotate(30 ${f(c + s * 0.12)} ${f(c - s * 0.14)})"/>` +
    `<path d="M${f(c - s * 0.2)},${f(c + s * 0.3)} L${f(c + s * 0.2)},${f(c + s * 0.3)}"/>`,
};
const blades = (c, s, tag) => [-0.26, -0.14, -0.04, 0.07, 0.18, 0.27].map((dx, k) => {
  const h = s * (0.34 + 0.1 * ((k * 7) % 3) / 2), lean = s * (dx * 0.5);
  return `<path d="M${f(c + dx * s * 0.8)},${f(c + s * 0.28)} Q${f(c + dx * s * 0.8 + lean * 0.4)},${f(c + s * 0.28 - h * 0.6)} ${f(c + dx * s * 0.8 + lean)},${f(c + s * 0.28 - h)}"${tag}/>`;
}).join('');
const weed = {
  wash: (c, s) => '',
  ink: (c, s) => blades(c, s, '') + `<path d="M${f(c - s * 0.3)},${f(c + s * 0.3)} L${f(c + s * 0.3)},${f(c + s * 0.3)}"/>`,
};
const plain = { wash: () => '', ink: () => '' };

const T = C.tokens, tw = (t) => mixHex(ink(t.wash), TALLOW, 0.55);
const faces = {
  'tree-grown': face(T.tree, mixHex(ink(T.tree.wash), TALLOW, 0.6), grown),
  'tree-sapling': face(T.tree, mixHex(ink(T.tree.wash), TALLOW, 0.82), sapling),
  'weed': face(T.weed, mixHex(ink(T.weed.wash), TALLOW, 0.6), weed),
  'weed-back': face(T.weed, mixHex(ink(T.weed.wash), TALLOW, 0.85), plain),
};
/* ------------------------------------------------------------ commodity tokens */

const GOODS = JSON.parse(readFileSync(join(ROOT, 'data/commodities.json'), 'utf8'));
const MODELS = new Map(JSON.parse(readFileSync(join(ROOT, 'data/pricing.json'), 'utf8')).models.map((m) => [m.id, m]));
const CT = T.commodity, FACE = CT.face, GOOD = C.marks.commodity, PM = C.marks.pricing, ON = PM.onToken;
const catName = (id) => (GOODS.categories.find((c) => c.id === id) || {}).name || id;

/** The pricing mark's box, bottom-right: as low and as far right as the flat and the slanted edge allow, `inset` in from both. */
function cornerBox(c, s) {
  const size = ON.sizeMm, yb = c + s / 2 - ON.insetMm;
  const xb = c + (s / 2 - ON.insetMm - (yb - c) / 2) * (2 / Math.sqrt(3));
  return { x: xb - size, y: yb - size, size };
}

function commodityFace(g) {
  const s = CT.acrossFlatsMm, pad = 1, size = (s * 2) / Math.sqrt(3) + pad * 2, c = size / 2;
  const ground = mixHex(goodInk(g.category, P, GOOD), TALLOW, FACE.groundMix);
  const p = goodPlates(g.icon, { category: g.category, palette: P, spec: GOOD, prefix: `t-${g.id}`, ground: false });
  const k = FACE.pictureMm / 100, px = c + FACE.pictureCentreMm[0] - FACE.pictureMm / 2, py = c + FACE.pictureCentreMm[1] - FACE.pictureMm / 2;
  const at = `translate(${f(px)} ${f(py)}) scale(${f(k * 1000) / 1000})`;
  const m = MODELS.get(g.pricing);
  if (!m) throw new Error(`data/commodities.json: ${g.id} names a pricing model data/pricing.json does not have: ${g.pricing}`);
  const box = cornerBox(c, s), mk = box.size / 24;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${f(size)} ${f(size)}" width="${f(size)}mm" height="${f(size)}mm">
<title>${g.name} token</title>
<desc>The face of the ${g.name} token: its picture on a ground of the ${catName(g.category).toLowerCase()} ink, and the ${m.name.toLowerCase()} mark in the corner. Generated by tools/build-tokens.mjs from data/commodities.json, data/pricing.json and data/components.json - do not edit.</desc>
  <g id="wash"><polygon points="${hex(c, c, s)}" fill="${ground}"/><g transform="${at}">${p.wash}</g></g>
${p.slip ? `  <g id="slip" data-category="arcane"><g transform="${at}">${p.slip}</g></g>
` : ''}  <g id="ink"><polygon points="${hex(c, c, s)}" fill="none" stroke="${SOOT}" stroke-width="${FACE.edgeWidthMm}" stroke-linejoin="round"/><g transform="${at}">${p.ink}</g><g transform="translate(${f(box.x)} ${f(box.y)}) scale(${f(mk * 1000) / 1000})" fill="${PM.fill}" stroke="${SOOT}" stroke-width="${PM.strokeWidth}" stroke-linecap="${PM.strokeLinecap}" stroke-linejoin="${PM.strokeLinejoin}"><path d="${m.mark.path}"/></g></g>
  <g id="grime"/>
</svg>
`;
}

for (const g of GOODS.commodities) {
  if (!g.icon || !(g.icon.parts || []).length) throw new Error(`data/commodities.json: ${g.id} has no picture for its token`);
  faces[`commodity-${g.id}`] = commodityFace(g);
}
{
  /* every commodity token on one sheet, ten to a row, in the order the data lists them */
  const CS = (CT.acrossFlatsMm * 2) / Math.sqrt(3) + 2, PER = 10, rows = Math.ceil(GOODS.commodities.length / PER);
  const inner = (svg) => svg.replace(/^<svg[^>]*>\n?/, '').replace(/<\/svg>\n?$/, '').replace(/<title>[^<]*<\/title>\n?|<desc>[^<]*<\/desc>\n?/g, '');
  faces['commodities'] = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${f(CS * PER + PER + 1)} ${f(rows * (CS + 1) + 1)}" width="${f(CS * PER + PER + 1)}mm" height="${f(rows * (CS + 1) + 1)}mm">
<title>Commodity tokens</title>
${GOODS.commodities.map((g, i) => `<g transform="translate(${f(1 + (i % PER) * (CS + 1))} ${f(1 + Math.floor(i / PER) * (CS + 1))})">${inner(faces[`commodity-${g.id}`])}</g>`).join('\n')}
</svg>
`;
}

const SIZE = (T.tree.acrossFlatsMm * 2) / Math.sqrt(3) + 2;
const sheet = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${SIZE * 4 + 5} ${SIZE + 2}" width="${SIZE * 4 + 5}mm" height="${SIZE + 2}mm">
${['tree-grown', 'tree-sapling', 'weed', 'weed-back'].map((n) => faces[n]).map((svg, i) => `<g transform="translate(${1 + i * (SIZE + 1)} 1)">${svg.replace(/^<svg[^>]*>\n?/, '').replace(/<\/svg>\n?$/, '')}</g>`).join('\n')}
</svg>
`;
faces['tokens'] = sheet;

let stale = 0;
if (!check) mkdirSync(OUT, { recursive: true });
for (const [name, svg] of Object.entries(faces)) {
  const p = join(OUT, `${name}.svg`);
  if (check) { if (!existsSync(p) || readFileSync(p, 'utf8') !== svg) { console.log(`stale: ${p}`); stale++; } }
  else writeFileSync(p, svg);
}
if (check) { if (stale) { console.error('token drawings are stale: run node tools/build-tokens.mjs'); process.exit(1); } console.log('token drawings are current'); }
else console.log(`wrote ${Object.keys(faces).length} token drawings to docs/art/tokens/`);
