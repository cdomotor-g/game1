#!/usr/bin/env node
/**
 * Checks generated and hand-built art against docs/art/palette.json.
 *
 * The style guide makes three claims that are cheap to verify mechanically and
 * expensive to notice by eye, so they are checked here rather than at review:
 *
 *   1. Every colour used is one the palette declares.
 *   2. The ink plate is a single colour plus soot tints, so the black-and-white
 *      edition is a real separation rather than a desaturation.
 *   3. The layer contract holds: #wash, #ink and #grime exist and are named
 *      exactly, so `remove(#wash, #slip)` produces the mono edition.
 *   4. Nothing draws a ring stain. See NO RING STAINS below - this one is here
 *      because a note in a style guide did not hold, and a check does.
 *
 * Only attribute values are inspected. A hex code printed as a label is content,
 * not colour, and the palette reference sheet is full of them.
 *
 * Usage: node tools/validate-art.mjs [file.svg ...]     (default: docs/art/examples)
 */
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { join, dirname, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const EXAMPLES = join(ROOT, 'docs', 'art', 'examples');
const CARDS = join(ROOT, 'docs', 'cards');
const BOARDS = join(ROOT, 'docs', 'boards');
const MARKETS = join(ROOT, 'docs/markets');
const MINIMAPS = join(ROOT, 'docs/minimaps/sheets');
const TILES = join(ROOT, 'docs/tiles');
const PLATES = join(ROOT, 'docs/art/renders');

const palette = JSON.parse(readFileSync(join(ROOT, 'docs/art/palette.json'), 'utf8'));

/** every hex the palette declares, at any depth */
const declared = new Set();
(function walk(node) {
  for (const value of Object.values(node)) {
    if (typeof value === 'string' && /^#[0-9A-Fa-f]{6}$/.test(value)) declared.add(value.toUpperCase());
    else if (value && typeof value === 'object') walk(value);
  }
})(palette);

/** the ink plate may use soot and its tints, and paper for knock-outs */
const INK_PLATE = new Set([
  palette.ink.soot.hex.toUpperCase(),
  ...Object.values(palette.ink.tints).filter(t => t.hex).map(t => t.hex.toUpperCase()),
  palette.paper.tallow.hex.toUpperCase(),
  palette.paper.white.hex.toUpperCase(),
]);

/* Hand-built examples and every generated component - card fronts, card backs,
   player boards, market boards, mini-map sheets - are held to the same contract.
   A generator is not a licence to invent a colour.

   The building tiles are swept for the same reason as everything else and for
   one of their own: a tile is the only component in the game printed at 17 mm,
   so it is the one where a colour that is nearly right and a plate separation
   that is nearly clean both stop being nearly anything.

   The mini-map sheets are the one place a terrain colour reaches a printed
   component directly, which is exactly why they are swept: terrain.json's
   colours are in the palette under `terrain`, and a sheet that painted itself
   any other green would be a sheet nobody could match a tile to.

   docs/art/renders/ is the one directory here that holds both kinds of thing. A
   drawn plate is a PNG, arrives as an artist supplied it and is not this tool's
   business - nothing here has ever looked inside one, and the two-plate contract
   on a painted page is a matter for the acceptance checklist and a pair of eyes.
   A GENERATED plate is an SVG written by tools/draw-item.mjs, which makes it a
   generated component like any other, and a generator is not a licence to invent
   a colour. Sweeping the .svg and ignoring the .png draws exactly that line. */
const files = process.argv.slice(2).length
  ? process.argv.slice(2)
  : [EXAMPLES, CARDS, BOARDS, MARKETS, MINIMAPS, TILES, PLATES].filter(existsSync).flatMap(dir =>
      readdirSync(dir).filter(f => f.endsWith('.svg')).map(f => join(dir, f)));

/** hex codes appearing as paint attribute values, not as text content */
const paints = (svg) =>
  [...svg.matchAll(/(?:fill|stroke|stop-color|flood-color|color)\s*=\s*"(#[0-9A-Fa-f]{6})"/g)]
    .map(m => m[1].toUpperCase());

/**
 * NO RING STAINS.
 *
 * A cup ring on a page is a good trick exactly once. It appeared on a card, and
 * then on the player board, and then on the market board, and then on the
 * mini-map sheets, and then on the building tiles - five generators each drawing
 * a circle in `paper.foxing` in a slightly different place, because every one of
 * them was written by somebody who had just seen the last one and thought it was
 * part of the house style. It is not. Five identical coffee rings across a set of
 * components is not wear, it is a signature, and it lands on top of the artwork
 * every time.
 *
 * So it is banned rather than discouraged, and banned HERE rather than in a
 * style guide, because a note is something you have to have read and a check is
 * not. `paper.foxing` itself stays - it is a real colour and a flat aged-paper
 * wash or a board recess is a fine use of it. What is banned is the outline: a
 * circle or an ellipse painted in it, and anything stroked in it, which between
 * them is every way a ring has ever been drawn here.
 *
 * Wear that is welcome: soot specks, a darkened corner, a crease, a thumbed
 * edge, die marks. Anything that looks like the page was used rather than like
 * something was put down on it.
 */
const STAIN = palette.paper.foxing.hex.toUpperCase();
const ringStains = (svg) => new Set([
  /* Deduplicated by where the match starts: a stroked circle answers both
     patterns and is still one ring, and an error that says "2" about one circle
     is an error nobody trusts the second time. */
  ...[...svg.matchAll(new RegExp(`<(circle|ellipse)\\b[^>]*?(?:fill|stroke)\\s*=\\s*"${STAIN}"`, 'gi'))].map((m) => m.index),
  ...[...svg.matchAll(new RegExp(`<[a-z]+\\b[^>]*?stroke\\s*=\\s*"${STAIN}"`, 'gi'))].map((m) => m.index),
]).size;

const errors = [];
const warnings = [];

/* A laser frame (docs/boards/*-frame.svg, and its glued-parts twin *-frame-parts.svg) is a machine file, not artwork: red
   hairline is cut and black is engraved, by the laser's convention rather than
   the palette's, and it has no wash, ink or grime because nothing prints it.
   It is held to its own contract in tools/build-board.mjs and skipped here. */
for (const file of files.filter((f) => !/-frame(-parts)?\.svg$/.test(f))) {
  const name = relative(ROOT, file);
  const svg = readFileSync(file, 'utf8');

  const used = new Set(paints(svg));
  const offPalette = [...used].filter(hex => !declared.has(hex));
  if (offPalette.length) errors.push(`${name}: not in palette.json - ${offPalette.join(' ')}`);

  const stains = ringStains(svg);
  if (stains) {
    errors.push(
      `${name}: ${stains} ring stain(s) - a circle, an ellipse or a stroke in ${STAIN} (paper.foxing). ` +
      'A cup ring is a good trick exactly once and this repository has spent it five times. ' +
      'Wear it with soot specks, a darkened corner or a crease instead.'
    );
  }

  for (const layer of ['wash', 'ink', 'grime']) {
    if (!new RegExp(`id="${layer}"`).test(svg)) errors.push(`${name}: missing <g id="${layer}">`);
  }
  if (/id="slip"/.test(svg) && !/arcane/i.test(svg)) {
    warnings.push(`${name}: has a slip layer but mentions nothing arcane - the slip is arcane-only`);
  }

  // The ink plate is everything from <g id="ink"> to the grime layer or the end.
  const start = svg.indexOf('<g id="ink"');
  if (start !== -1) {
    const end = svg.indexOf('<g id="grime"', start);
    const inkPlate = svg.slice(start, end === -1 ? undefined : end);
    const stray = [...new Set(paints(inkPlate))].filter(hex => !INK_PLATE.has(hex));
    if (stray.length) errors.push(`${name}: ink plate is not monochrome - ${stray.join(' ')}`);
  }

  const wash = svg.slice(svg.indexOf('<g id="wash"'), svg.indexOf('<g id="ink"'));
  if (/stroke-width/.test(wash)) {
    warnings.push(`${name}: the wash plate has strokes - flat shapes only, line belongs to the ink plate`);
  }

  console.log(`${name}: ${used.size} colours, all declared${offPalette.length ? ' (SEE ERRORS)' : ''}`);
}

/* ------------------------------------------------- the printable-ink floors
 *
 * THE FAINTEST THING THE GAME PRINTS, checked against the two floors that say
 * how faint is too faint. palette.json rules.printSafety names both - a
 * 0.15 mm line and a 12% tint - and until now they were prose in a style guide
 * that nothing read.
 *
 * The ledger's seven-segment figures are what pushes on them. They are GUIDES:
 * a hollow figure a player fills in with a pencil, deliberately drawn as light
 * as a press can hold so that the graphite is the loudest thing in the cell.
 * "As light as a press can hold" is a real edge, and the whole way to find it
 * is to walk towards it - so the next person who wants the guides fainter still
 * gets told where the wall is instead of shipping a sheet that prints in
 * patches. A guide that drops out is worse than a guide that is too dark: a
 * player can write over a heavy figure, and cannot write inside a missing one.
 *
 * Both floors, because the two are independent and either one alone lets a line
 * disappear: a 0.15 mm rule at 4% tint is as absent as a 0.02 mm rule at full
 * strength.
 */
const floorMm = Number((palette.rules?.printSafety?.minLineWeight ?? '').match(/([\d.]+)\s*mm/)?.[1]);
const floorTint = Number((palette.rules?.printSafety?.minTint ?? '').match(/([\d.]+)\s*%/)?.[1]);
const ledgerDigit = JSON.parse(readFileSync(join(ROOT, 'data/components.json'), 'utf8')).ledger?.digit;

if (!Number.isFinite(floorMm) || !Number.isFinite(floorTint)) {
  errors.push(
    'palette.json rules.printSafety: could not read a millimetre out of minLineWeight or a ' +
    'percentage out of minTint - the print floors are what the ledger guides are checked against, ' +
    'so a floor nothing can parse is a check that silently passes'
  );
} else if (ledgerDigit) {
  const stroke = ledgerDigit.outlineStrokeMm;
  const tint = ledgerDigit.outlineOpacity * 100;
  if (stroke < floorMm) {
    errors.push(
      `components.json ledger.digit.outlineStrokeMm is ${stroke}mm against the ${floorMm}mm floor in ` +
      'palette.json rules.printSafety - the guide would break up on an uncoated press, and a figure ' +
      'with a hole in it is not a figure anybody can fill in. Take the rest out of outlineOpacity instead'
    );
  }
  if (tint < floorTint) {
    errors.push(
      `components.json ledger.digit.outlineOpacity is ${tint}% against the ${floorTint}% floor in ` +
      'palette.json rules.printSafety - anything lighter drops out on uncoated stock, and the players ' +
      'would be filling in figures that are not there'
    );
  }
  console.log(
    `ledger guides: ${stroke}mm at ${tint}% - floors are ${floorMm}mm and ${floorTint}%` +
    `${stroke < floorMm || tint < floorTint ? ' (SEE ERRORS)' : ''}`
  );
}

for (const w of warnings) console.warn(`warning  ${w}`);
for (const e of errors) console.error(`error    ${e}`);
console.log(`\n${errors.length} error(s), ${warnings.length} warning(s)`);
process.exit(errors.length ? 1 : 0);
