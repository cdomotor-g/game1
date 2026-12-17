#!/usr/bin/env node
/**
 * The commodity tokens, ready for a laser cutter: docs/laser/.
 *
 * Every commodity token is packed into one honeycomb (data/components.json
 * tokens.commodity.nesting), so two neighbours share one cut line and the sheet
 * wastes almost nothing. What is written:
 *
 *   commodity-tokens.svg          the sheet: a CUT layer of red hairlines and an
 *                                 ENGRAVE layer of the token faces' own ink, in black
 *   commodity-tokens-cut.dxf      the same cut lines, for software that wants CAD
 *   commodity-tokens-engrave.png  the engraving as a picture at rasterDpi, laid on
 *                                 the same sheet, for software that loses SVG masks
 *   index.json                    which engraving the picture was made from
 *   README.md                     the guide
 *
 * The engraving is the face of the printed token (tools/lib/tokenface.mjs): its
 * picture and its pricing mark, never its ground colour. How it is cut is
 * data/components.json tokens.commodity.laser.
 *
 * The picture needs @resvg/resvg-js, found in tools/prep/node_modules or under
 * RESVG_FROM; without it the picture is left as it was and a stale one is named.
 * --check needs nothing: it compares the picture's recorded source digest.
 *
 * Usage: node tools/build-laser.mjs [--check]
 */
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { readPalette } from './lib/palette.mjs';
import { commodityFace, hexCorners } from './lib/tokenface.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const OUT = join(ROOT, 'docs', 'laser');
const check = process.argv.includes('--check');
const C = JSON.parse(readFileSync(join(ROOT, 'data/components.json'), 'utf8'));
const P = readPalette(ROOT);
const GOODS = JSON.parse(readFileSync(join(ROOT, 'data/commodities.json'), 'utf8'));
const MODELS = new Map(JSON.parse(readFileSync(join(ROOT, 'data/pricing.json'), 'utf8')).models.map((m) => [m.id, m]));
const CT = C.tokens.commodity, L = CT.laser;
if (!L) throw new Error('data/components.json tokens.commodity.laser is missing');
if (!CT.nesting || !CT.nesting.sharedEdges) throw new Error('build-laser packs a honeycomb: tokens.commodity.nesting.sharedEdges must be true');
const f = (n) => Math.round(n * 1000) / 1000;
const sha = (s) => createHash('sha256').update(s).digest('hex');

// --- the honeycomb -----------------------------------------------------------
const s = CT.acrossFlatsMm, cutAcross = s + L.kerfMm;         // drawn wider by the kerf, so the burnt line leaves s
const R = cutAcross / Math.sqrt(3), colPitch = 1.5 * R, rowPitch = cutAcross;
const goods = GOODS.commodities;
const cols = L.sheet.columns, rows = Math.ceil(goods.length / cols), m = L.sheet.marginMm;
const width = 2 * m + 2 * R + (cols - 1) * colPitch;
const height = 2 * m + rows * rowPitch + (cols > 1 ? rowPitch / 2 : 0);
const centre = (i) => {
  const c = i % cols, r = Math.floor(i / cols);
  return [m + R + c * colPitch, m + rowPitch / 2 + r * rowPitch + (c % 2 ? rowPitch / 2 : 0)];
};

// every token's six edges, each shared edge once
const key = ([x, y]) => `${f(x).toFixed(3)},${f(y).toFixed(3)}`;
const edges = new Map();
goods.forEach((g, i) => {
  const [cx, cy] = centre(i), k = hexCorners(cx, cy, cutAcross);
  for (let j = 0; j < 6; j++) {
    const a = k[j], b = k[(j + 1) % 6], ka = key(a), kb = key(b);
    const id = ka < kb ? `${ka}|${kb}` : `${kb}|${ka}`;
    if (!edges.has(id)) edges.set(id, ka < kb ? [a, b] : [b, a]);
  }
});
// cut in reading order, so the head sweeps the sheet once rather than criss-crossing it
const lines = [...edges.values()].sort((p, q) => (Math.min(p[0][1], p[1][1]) - Math.min(q[0][1], q[1][1])) || (Math.min(p[0][0], p[1][0]) - Math.min(q[0][0], q[1][0])));
const cutLengthMm = lines.reduce((t, [a, b]) => t + Math.hypot(b[0] - a[0], b[1] - a[1]), 0);

// --- the engraving -----------------------------------------------------------
// A laser has two shades: burnt and not. Every dark colour in the ink is burnt (the
// engrave colour); every light one - the paper-coloured seams drawn over a dark part,
// like the glint on a drop of oil - is left unburnt. The picture keeps those as white;
// the vector layer leaves them out, because a white line drawn over a filled shape does
// not un-burn it, and a laser program would read it as a layer of its own.
const lum = (hex) => { const n = parseInt(hex.slice(1), 16); return (0.2126 * (n >> 16) + 0.7152 * ((n >> 8) & 255) + 0.0722 * (n & 255)) / 255; };
const isMask = (hex) => hex.toUpperCase() === '#FFFFFF';
function twoShades(ink, vector) {
  let out = ink;
  if (vector) out = out.replace(/<[a-z]+\b[^<>]*="(#[0-9A-Fa-f]{6})"[^<>]*\/>/g, (el, hex) => (!isMask(hex) && lum(hex) >= 0.5 ? '' : el));
  return out.replace(/="(#[0-9A-Fa-f]{6})"/g, (a, hex) => (isMask(hex) ? a : `="${lum(hex) < 0.5 ? L.engrave.colour : '#FFFFFF'}"`));
}
const faces = goods.map((g, i) => {
  const F = commodityFace(g, { components: C, palette: P, models: MODELS, prefix: `l-${g.id}` });
  const [cx, cy] = centre(i);
  return { open: `<g transform="translate(${f(cx)} ${f(cy)})"><title>${g.name}</title>`, ink: F.ink };
});
const engraveFaces = (vector) => faces.map((x) => `${x.open}${twoShades(x.ink, vector)}</g>`).join('\n');

const svgHead = (title) => `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" viewBox="0 0 ${f(width)} ${f(height)}" width="${f(width)}mm" height="${f(height)}mm">
<title>${title}</title>
<desc>Generated by tools/build-laser.mjs from data/commodities.json, data/pricing.json and data/components.json - do not edit. ${goods.length} commodity tokens, ${s} mm across the flats, in ${L.material}.</desc>
`;
const engraveLayer = (vector) => `<g id="${L.engrave.layer}" inkscape:groupmode="layer" inkscape:label="${L.engrave.layer}">\n${engraveFaces(vector)}\n</g>`;
const cutLayer = `<g id="${L.cut.layer}" inkscape:groupmode="layer" inkscape:label="${L.cut.layer}" fill="none" stroke="${L.cut.colour}" stroke-width="${L.cut.lineMm}" stroke-linecap="round"><path d="${lines.map(([a, b]) => `M${f(a[0])},${f(a[1])}L${f(b[0])},${f(b[1])}`).join('')}"/></g>`;
const sheet = `${svgHead('Commodity tokens - laser sheet')}${engraveLayer(true)}\n${cutLayer}\n</svg>\n`;
const engraveOnly = `${svgHead('Commodity tokens - engraving')}<rect width="${f(width)}" height="${f(height)}" fill="#FFFFFF"/>\n${engraveLayer(false)}\n</svg>\n`;

// --- the DXF (R12: LINE entities, millimetres, y up) -----------------------------
const dxf = ['0', 'SECTION', '2', 'HEADER', '9', '$INSUNITS', '70', '4', '9', '$EXTMIN', '10', '0', '20', '0', '9', '$EXTMAX', '10', f(width), '20', f(height), '0', 'ENDSEC',
  '0', 'SECTION', '2', 'TABLES', '0', 'TABLE', '2', 'LAYER', '70', '1', '0', 'LAYER', '2', L.cut.layer, '70', '0', '62', '1', '6', 'CONTINUOUS', '0', 'ENDTAB', '0', 'ENDSEC',
  '0', 'SECTION', '2', 'ENTITIES',
  ...lines.flatMap(([a, b]) => ['0', 'LINE', '8', L.cut.layer, '10', f(a[0]), '20', f(height - a[1]), '30', '0', '11', f(b[0]), '21', f(height - b[1]), '31', '0']),
  '0', 'ENDSEC', '0', 'EOF'].join('\r\n') + '\r\n';

// --- the guide -----------------------------------------------------------------
const px = (mm) => Math.round((mm / 25.4) * L.engrave.rasterDpi);
const readme = `# Laser-cut commodity tokens

Generated by \`tools/build-laser.mjs\` from \`data/components.json\` (\`tokens.commodity.laser\`) - do not edit by hand. Change the data and run the tool.

All ${goods.length} commodity tokens on one sheet, packed in a honeycomb so that two neighbours share one cut line. Each token is the printed token's face engraved into wood: the good's picture and its pricing mark. The ground colour is left out, because a laser engraves one shade.

## The files

| File | What it is |
|---|---|
| \`commodity-tokens.svg\` | The sheet, ${f(width)} x ${f(height)} mm. Two layers: **${L.cut.layer}** (red ${L.cut.colour} hairlines, ${L.cut.lineMm} mm) and **${L.engrave.layer}** (black ${L.engrave.colour}). Open this one first. |
| \`commodity-tokens-cut.dxf\` | The cut lines only, in millimetres, on layer ${L.cut.layer}. For software that prefers CAD files. |
| \`commodity-tokens-engrave.png\` | The engraving as a picture, ${L.engrave.rasterDpi} dots per inch (${px(width)} x ${px(height)} pixels), the same size as the sheet. Use it if lines that should be hidden show through in the SVG's engraving. |

## The defaults

- **Material:** ${L.material}.
- **Token size:** ${s} mm across the flats, the same as the printed token.
- **Kerf** (the width of wood the beam burns away): ${L.kerfMm} mm. The honeycomb is drawn ${L.kerfMm} mm wider than the token, so the burnt line leaves each token ${s} mm across. If your laser burns a different width, change \`kerfMm\` and run the tool again; otherwise every token comes out larger or smaller by the difference.
- **Sheet:** ${cols} tokens across, ${rows} rows, a ${m} mm margin. Total cut length about ${Math.round(cutLengthMm / 10) / 100} m.

## Starting settings

These are a place to begin, not a promise: wood, lens and machine all differ. **Cut one token from a scrap of the same sheet first** and adjust until it drops out cleanly with no scorching on the face.

| Machine | Cut | Engrave |
|---|---|---|
${L.startingSettings.map((r) => `| ${r.machine} | ${r.cut} | ${r.engrave} |`).join('\n')}

## How to run it

1. Import \`commodity-tokens.svg\` into your laser software (LightBurn, xTool Creative Space, LaserGRBL and similar). Check the sheet measures ${f(width)} x ${f(height)} mm; if it does not, the software has guessed the wrong units.
2. Set the **${L.cut.layer}** layer (red) to cut and the **${L.engrave.layer}** layer (black) to engrave, or fill, with the settings above.
3. Run the engraving first and the cut last, so nothing moves while it is being engraved.
4. If the engraving shows lines that should be hidden behind other parts of a picture, your software has dropped the drawing's masks. Delete the ${L.engrave.layer} layer, import \`commodity-tokens-engrave.png\` instead, set it to picture (image) mode, and line its top-left corner up with the sheet's.
5. Pieces drop free only once all six sides are cut. Keep the sheet flat (pins or a honeycomb bed) so the last edges cut true.

A light sand and a coat of clear oil or wax keeps the soot from rubbing off on fingers.
`;

// --- the picture ------------------------------------------------------------------
const want = {
  'commodity-tokens.svg': sheet,
  'commodity-tokens-cut.dxf': dxf,
  'README.md': readme,
};
const engraveDigest = sha(engraveOnly);
const pngPath = join(OUT, 'commodity-tokens-engrave.png');
const indexPath = join(OUT, 'index.json');
const index = existsSync(indexPath) ? JSON.parse(readFileSync(indexPath, 'utf8')) : null;
const pictureCurrent = index && index.engraveSha256 === engraveDigest && existsSync(pngPath) && sha(readFileSync(pngPath)) === index.pngSha256;

if (check) {
  const stale = Object.entries(want).filter(([n, body]) => !existsSync(join(OUT, n)) || readFileSync(join(OUT, n), 'utf8') !== body).map(([n]) => n);
  if (!pictureCurrent) stale.push('commodity-tokens-engrave.png (made from an older engraving)');
  if (stale.length) { console.error(`docs/laser/ is out of date: ${stale.join(', ')}. Run node tools/build-laser.mjs (the picture needs @resvg/resvg-js: npm install @resvg/resvg-js in tools/prep, or set RESVG_FROM).`); process.exit(1); }
  console.log(`laser files are current (${goods.length} tokens, ${lines.length} cut lines)`);
  process.exit(0);
}

mkdirSync(OUT, { recursive: true });
for (const [n, body] of Object.entries(want)) writeFileSync(join(OUT, n), body);
if (pictureCurrent) {
  console.log('engraving picture is current');
} else {
  let Resvg = null;
  for (const from of [process.env.RESVG_FROM, join(ROOT, 'tools', 'prep')].filter(Boolean)) {
    try { ({ Resvg } = createRequire(join(from, 'package.json'))('@resvg/resvg-js')); break; } catch { /* try the next */ }
  }
  if (!Resvg) {
    console.warn('WARNING: the engraving picture is stale and @resvg/resvg-js was not found (npm install @resvg/resvg-js in tools/prep, or set RESVG_FROM to a folder that has it); --check will fail until it is redrawn.');
  } else {
    const png = new Resvg(engraveOnly, { fitTo: { mode: 'width', value: px(width) }, background: '#FFFFFF' }).render().asPng();
    writeFileSync(pngPath, png);
    writeFileSync(indexPath, JSON.stringify({ $comment: 'Written by tools/build-laser.mjs: the digest of the engraving the picture was drawn from, so --check needs no renderer.', engraveSha256: engraveDigest, pngSha256: sha(png), dpi: L.engrave.rasterDpi, px: [px(width), px(height)] }, null, 2) + '\n');
    console.log(`drew the engraving picture, ${px(width)} x ${px(height)} px`);
  }
}
console.log(`wrote docs/laser/: ${goods.length} tokens on a ${f(width)} x ${f(height)} mm sheet, ${lines.length} cut lines, ${Math.round(cutLengthMm)} mm of cut`);
