#!/usr/bin/env node
/**
 * Draws the marks — fire, earth, water, air, and the three market-memory models
 * — as standalone SVG icons.
 *
 * The marks themselves are data: one path per element in data/arcana.json, one
 * per pricing model in data/pricing.json, and how to draw either is in
 * data/components.json under marks.element and marks.pricing. Neither of those
 * is a picture, so this tool makes the pictures: one icon per mark for the book
 * and the art docs to point at, plus a reference sheet per set.
 *
 * That is the whole reason the path lives in the data rather than in a drawing.
 * A card, a chit, a chapter of the rulebook and the explorer all say "fire" the
 * same way, because there is one fire mark and everything traces it.
 *
 * Each icon carries the two-plate contract like everything else the repository
 * generates (docs/art/01-two-plate-system.md): #wash is the element's ink as a
 * flat disc, #ink is the mark in soot alone, #grime is empty — an 18mm chit has
 * no room to be dirty. Delete the wash and the icon still reads, which is the
 * test docs/art/04-iconography.md sets for every mark in the set.
 *
 * Usage: node tools/build-icons.mjs [--check]
 */
import { readFileSync, writeFileSync, mkdirSync, existsSync, readdirSync, unlinkSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { readPalette, inkHex } from './lib/palette.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const OUT_DIR = join(ROOT, 'docs', 'art', 'icons');
const checkOnly = process.argv.includes('--check');

const arcana = JSON.parse(readFileSync(join(ROOT, 'data/arcana.json'), 'utf8'));
const pricing = JSON.parse(readFileSync(join(ROOT, 'data/pricing.json'), 'utf8'));
const campaigns = JSON.parse(readFileSync(join(ROOT, 'data/campaigns.json'), 'utf8'));
const components = JSON.parse(readFileSync(join(ROOT, 'data/components.json'), 'utf8'));
const diplomacy = JSON.parse(readFileSync(join(ROOT, 'data/diplomacy.json'), 'utf8'));
const stances = diplomacy.stances.filter((s) => s.mark && s.markPath);
const palette = readPalette(ROOT);

const SOOT = palette.ink.soot.hex;
const TALLOW = palette.paper.tallow.hex;

/** "oxide" -> the named ink; "soot-tint-40" -> that tint. One resolver, in
    tools/lib/palette.mjs, because tools/draw-item.mjs needs the same one. */
const ink = (name) => inkHex(name, palette);

const spec = components.marks.element;
const num = (n) => Number(n.toFixed(2));

/**
 * One element mark, drawn into a box of `size` at `x`,`y`, as {wash, ink}.
 *
 * The mark is authored on a 24-grid, so it is scaled rather than redrawn — and
 * the stroke is scaled with it, because a mark whose weight drifts with its size
 * is two marks.
 */
function markGroup(element, x, y, size, { disc = true } = {}) {
  /* Inside a disc the mark is pulled in about its own centre, or the ends of
     its ground line cross the ring - see components.json marks.element.onCard. */
  const inset = disc ? spec.onCard.insetInDisc : 1;
  const k = (size / 24) * inset;
  const cx = x + size / 2;
  const cy = y + size / 2;
  const at = `translate(${num(cx - 12 * k)} ${num(cy - 12 * k)}) scale(${num(k)})`;
  const r = 11.4 * (size / 24);
  return {
    wash: disc
      ? `<circle cx="${num(cx)}" cy="${num(cy)}" r="${num(r)}" fill="${ink(element.ink)}" opacity="${spec.onCard.washOpacity}"/>`
      : '',
    ink:
      (disc ? `<circle cx="${num(cx)}" cy="${num(cy)}" r="${num(r)}" fill="none" stroke="${SOOT}" stroke-width="${num(1.5 * (size / 24))}"/>` : '') +
      `<g transform="${at}" fill="${spec.fill}" stroke="${SOOT}" stroke-width="${spec.strokeWidth}" ` +
      `stroke-linecap="${spec.strokeLinecap}" stroke-linejoin="${spec.strokeLinejoin}">` +
      `<path d="${element.mark}"/></g>`,
  };
}

/**
 * One market-memory mark. No disc behind it and no ink of its own: a pricing
 * mark is engraved on a wooden token and printed in soot on a board, so it is
 * line and nothing else, and the black-and-white edition is the only edition it
 * has ever had.
 */
function pricingMark(model, x, y, size) {
  const spec = components.marks.pricing;
  const k = size / 24;
  return {
    wash: '',
    ink:
      `<g transform="translate(${num(x)} ${num(y)}) scale(${num(k)})" fill="${spec.fill}" stroke="${SOOT}" ` +
      `stroke-width="${spec.strokeWidth}" stroke-linecap="${spec.strokeLinecap}" ` +
      `stroke-linejoin="${spec.strokeLinejoin}"><path d="${model.mark.path}"/></g>`,
  };
}

/**
 * One campaign mark. Line and nothing else, like a pricing mark: it is printed
 * beside a card code in soot, and the corner of a card has no wash to give it.
 */
function campaignMark(camp, x, y, size) {
  const spec = components.marks.campaign;
  const k = size / 24;
  return {
    wash: '',
    ink:
      `<g transform="translate(${num(x)} ${num(y)}) scale(${num(k)})" fill="${spec.fill}" stroke="${SOOT}" ` +
      `stroke-width="${spec.strokeWidth}" stroke-linecap="${spec.strokeLinecap}" ` +
      `stroke-linejoin="${spec.strokeLinejoin}"><path d="${camp.mark.path}"/></g>`,
  };
}

/**
 * One face of a stance chit (Expansion I, Embassies). Line and nothing else, in
 * soot: the mark is the whole face, and a chit has no wash to give it.
 */
function stanceMark(st, x, y, size) {
  const spec = components.marks.stance;
  const k = size / 24;
  return {
    wash: '',
    ink:
      `<g transform="translate(${num(x)} ${num(y)}) scale(${num(k)})" fill="${spec.fill}" stroke="${SOOT}" ` +
      `stroke-width="${spec.strokeWidth}" stroke-linecap="${spec.strokeLinecap}" ` +
      `stroke-linejoin="${spec.strokeLinejoin}"><path d="${st.markPath}"/></g>`,
  };
}

/** The layer skeleton every generated SVG in this repository shares. */
function plates({ w, h, title, desc, wash, ink, from = 'data/arcana.json', grime = '' }) {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}">
<title>${title}</title>
<desc>${desc} Generated by tools/build-icons.mjs from ${from} and data/components.json - do not edit. The ink plate alone is the black-and-white edition.</desc>
<g id="wash">
  <rect x="0" y="0" width="${w}" height="${h}" fill="${TALLOW}"/>
  ${wash}
</g>
<g id="ink">
  ${ink}
</g>
<g id="grime"></g>
</svg>
`;
}

/* ------------------------------------------------------------ one per element */

const SIZE = 64;            // drawn square; the SVG scales to whatever uses it
const PAD = 6;

const wanted = new Map();

for (const e of arcana.elements) {
  const g = markGroup(e, PAD, PAD, SIZE - 2 * PAD);
  wanted.set(
    `element-${e.id}.svg`,
    plates({
      w: SIZE, h: SIZE,
      title: `${e.name} — the element mark`,
      desc: `${e.markNote} ${e.summary}`,
      wash: g.wash, ink: g.ink,
    })
  );
}

/* --------------------------------------------------------- the reference sheet */

const CELL = 84, LABEL = 22;
const sheetW = CELL * arcana.elements.length;
const sheetH = CELL + LABEL;
const cells = arcana.elements.map((e, i) => {
  const g = markGroup(e, i * CELL + 12, 12, CELL - 24);
  return {
    wash: g.wash,
    ink:
      g.ink +
      `<text x="${i * CELL + CELL / 2}" y="${CELL + 12}" font-size="11" text-anchor="middle" letter-spacing="1.6" ` +
      `font-family="Helvetica, Arial, sans-serif" fill="${SOOT}">${e.name.toUpperCase()}</text>`,
  };
});

wanted.set(
  'elements.svg',
  plates({
    w: sheetW, h: sheetH,
    title: 'The four element marks',
    desc: 'Fire, earth, water and air, drawn on one construction: a ground line and what the element does to it.',
    wash: cells.map((c) => c.wash).join('\n  '),
    ink: cells.map((c) => c.ink).join('\n  '),
  })
);

/* ------------------------------------------------------ one per pricing model */

for (const m of pricing.models) {
  const g = pricingMark(m, PAD, PAD, SIZE - 2 * PAD);
  wanted.set(
    `pricing-${m.id}.svg`,
    plates({
      w: SIZE, h: SIZE,
      title: `${m.name} — the market-memory mark`,
      desc: `${m.line} ${m.mark.$note}`,
      from: 'data/pricing.json',
      wash: g.wash, ink: g.ink,
    })
  );
}

const priceCells = pricing.models.map((m, i) => {
  const g = pricingMark(m, i * CELL + 12, 12, CELL - 24);
  return {
    wash: g.wash,
    ink:
      g.ink +
      `<text x="${i * CELL + CELL / 2}" y="${CELL + 12}" font-size="11" text-anchor="middle" letter-spacing="1.6" ` +
      `font-family="Helvetica, Arial, sans-serif" fill="${SOOT}">${m.name.toUpperCase()}</text>`,
  };
});

wanted.set(
  'pricing.svg',
  plates({
    w: CELL * pricing.models.length, h: CELL + LABEL,
    title: 'The three market-memory marks',
    desc: 'Glut, hype and depletion: a heaped measure, a rising run, a running glass. One is engraved in the corner of every commodity token.',
    from: 'data/pricing.json',
    wash: priceCells.map((c) => c.wash).join('\n  '),
    ink: priceCells.map((c) => c.ink).join('\n  '),
  })
);

/* ---------------------------------------------------- one per campaign */

for (const c of campaigns.campaigns) {
  const g = campaignMark(c, PAD, PAD, SIZE - 2 * PAD);
  wanted.set(
    `campaign-${c.id}.svg`,
    plates({
      w: SIZE, h: SIZE,
      title: `${c.name} — the campaign mark`,
      desc: `${c.mark.note} Printed beside the card code of every card that belongs to the campaign.`,
      from: 'data/campaigns.json',
      wash: g.wash, ink: g.ink,
    })
  );
}

/* ------------------------------------------- one per face of a stance chit */

for (const st of stances) {
  const g = stanceMark(st, PAD, PAD, SIZE - 2 * PAD);
  wanted.set(
    `stance-${st.mark}.svg`,
    plates({
      w: SIZE, h: SIZE,
      title: `${st.name} — a face of the stance chit`,
      desc: `${st.markNote} Expansion I, Embassies (${diplomacy.proposal}, ${diplomacy.status}).`,
      from: 'data/diplomacy.json',
      wash: g.wash, ink: g.ink,
    })
  );
}
{
  const stanceCells = stances.map((st, i) => {
    const g = stanceMark(st, i * CELL + 12, 12, CELL - 24);
    return {
      wash: g.wash,
      ink:
        g.ink +
        `<text x="${i * CELL + CELL / 2}" y="${CELL + 12}" font-size="11" text-anchor="middle" letter-spacing="1.6" ` +
        `font-family="Helvetica, Arial, sans-serif" fill="${SOOT}">${st.name.toUpperCase()}</text>`,
    };
  });
  wanted.set(
    'stances.svg',
    plates({
      w: CELL * stances.length, h: CELL + LABEL,
      title: 'The two faces of a stance chit',
      desc: 'One chit between two neighbours: the olive face friendly, the spear face hostile, and no chit at all neutral. Expansion I, Embassies.',
      from: 'data/diplomacy.json',
      wash: stanceCells.map((c) => c.wash).join('\n  '),
      ink: stanceCells.map((c) => c.ink).join('\n  '),
    })
  );
}

wanted.set(
  'README.md',
  `# Generated icons

Do not edit anything in this folder. Every file here is written by
\`tools/build-icons.mjs\` from \`data/arcana.json\`, \`data/pricing.json\` and
\`data/campaigns.json\` (the mark paths) and \`data/components.json\` (how to draw one). Change a mark there
and re-run:

\`\`\`bash
node tools/build-icons.mjs
\`\`\`

| File | What it is |
| --- | --- |
${arcana.elements.map((e) => `| [\`element-${e.id}.svg\`](element-${e.id}.svg) | ${e.name} — ${e.markNote.toLowerCase().replace(/\.$/, '')} |`).join('\n')}
| [\`elements.svg\`](elements.svg) | All four together, for the art docs and the rulebook |
${pricing.models.map((m) => `| [\`pricing-${m.id}.svg\`](pricing-${m.id}.svg) | ${m.name} — ${m.line.toLowerCase().replace(/\.$/, '')} |`).join('\n')}
| [\`pricing.svg\`](pricing.svg) | All three together — the key to the corner of every commodity token |
${stances.map((st) => `| [\`stance-${st.mark}.svg\`](stance-${st.mark}.svg) | ${st.name} — ${st.markNote.split('.')[0].toLowerCase()}; a face of the stance chit (Expansion I, Embassies) |`).join('\n')}
| [\`stances.svg\`](stances.svg) | Both faces together — the key to the chit |
${campaigns.campaigns.map((c) => `| [\`campaign-${c.id}.svg\`](campaign-${c.id}.svg) | ${c.name} — ${c.mark.note.split('.')[0].toLowerCase()}; printed beside the code of every card the campaign brings |`).join('\n')}

The **element** marks are stroked, never filled, on a 24-unit grid, and each one
is built on the same construction: a ground line, and what the element does to
it. The **pricing** marks share the grid and the weight and nothing else: there
are only three of them and they are held apart by silhouette, because at 5 mm in
the corner of a token the silhouette is all that survives. They are
deliberately **not** the alchemical triangles —
[\`../04-iconography.md\`](../04-iconography.md) bans borrowed real-world symbols
along with letterforms, and the triangles are the most borrowed symbols there are.

Both plates are present in every file, so \`remove(#wash)\` gives the
black-and-white edition and \`tools/validate-art.mjs\` can check them like any
other generated art.
`
);

/* ------------------------------------------------------------------ output */

if (checkOnly) {
  let stale = false;
  for (const [name, content] of wanted) {
    let current = '';
    try { current = readFileSync(join(OUT_DIR, name), 'utf8'); } catch { /* absent is stale */ }
    if (current !== content) { console.error(`docs/art/icons/${name} is stale.`); stale = true; }
  }
  if (existsSync(OUT_DIR)) {
    for (const f of readdirSync(OUT_DIR)) {
      if (!wanted.has(f)) { console.error(`docs/art/icons/${f} is no longer generated.`); stale = true; }
    }
  }
  if (stale) { console.error('Run: node tools/build-icons.mjs'); process.exit(1); }
  console.log(`docs/art/icons/ is up to date (${arcana.elements.length} element marks, ${pricing.models.length} pricing marks, ${campaigns.campaigns.length} campaign marks, ${stances.length} stance marks)`);
} else {
  mkdirSync(OUT_DIR, { recursive: true });
  for (const f of readdirSync(OUT_DIR)) if (!wanted.has(f)) unlinkSync(join(OUT_DIR, f));
  for (const [name, content] of wanted) writeFileSync(join(OUT_DIR, name), content, 'utf8');
  console.log(
    `wrote ${wanted.size} files to docs/art/icons/ — ${arcana.elements.map((e) => e.id).join(', ')}` +
    ` and ${pricing.models.map((m) => m.id).join(', ')}, and ${campaigns.campaigns.map((c) => c.id).join(', ')}, and ${stances.map((st) => st.mark).join(', ')}`
  );
}
