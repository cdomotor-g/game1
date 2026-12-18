#!/usr/bin/env node
/**
 * The build a landing plate actually needs.
 *
 * `CLAUDE.md` lists nineteen tools to run before pushing, in an order that
 * matters in five places, and that list is right: it is what a change to the
 * DATA needs. A plate landing is not a change to the data. It cannot move a
 * price band, redraw an element mark, regrow a map or alter a word of the
 * rulebook, and running the tools that do those things costs a minute and
 * proves nothing.
 *
 * What a plate does touch is twelve things, and they still have an order:
 * build-cards and build-tiles before validate-framing, because the windows that
 * check measures against are read off the built artefacts; mint-queue before
 * build-mint, because the queue is the mint page's third section; and
 * build-book-art first of the builds, because the web cards, the kit sheet and
 * the book all show a plate through its JPEG copy, and build-law after
 * build-book, because the Law shows it as its piece.
 *
 * The copies, the book and the Law were left out of this chain once, and CI checks all three:
 * on 18 Dec 2026 eight plates landed this way and the site check on main went
 * red on every push for an afternoon. build-book-art needs a headless
 * Chromium; on a machine without one it stops the chain, which stops ship-art
 * before it commits anything. Land the plate through the inbox instead (push
 * the PNG to plate/<plate-id>), whose runner has a browser, or run the
 * "Rebuild the book" workflow after landing.
 *
 *   node tools/mint-build.mjs              # the chain
 *   node tools/mint-build.mjs MON-05       # and proof the cards named
 *   node tools/mint-build.mjs hut pasture  # or the tiles named
 *
 * A subject is proofed by whichever tool knows how to photograph it, and which
 * one that is comes from the mint rather than from the shape of the argument -
 * a card code and a tile id are both just ids, and guessing from a hyphen would
 * be wrong the first time somebody names a tile MON-something.
 *
 * Anything that stops with a non-zero exit stops the chain: a build that carried
 * on past a failed validate would be a build whose output nobody can trust.
 *
 * If you have edited anything under data/, this is NOT the list you want. Run
 * the one at the foot of CLAUDE.md.
 */
import { spawnSync } from 'node:child_process';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

const CHAIN = [
  ['validate-data.mjs', [], 'referential integrity'],
  ['build-data.mjs', [], 'the web bundle the explorer reads'],
  ['build-book-art.mjs', [], 'docs/book/art/ — the JPEG copies of the new plate; needs a browser, and the web cards read them'],
  ['build-cards.mjs', [], 'docs/cards/ — after the copies (its web cards show them), before validate-framing'],
  ['build-tiles.mjs', [], 'docs/tiles/ — must precede validate-framing, same reason'],
  ['build-kit.mjs', [], 'docs/kit/ — the starting-kit sheet, which shows the copies too'],
  ['validate-framing.mjs', [], 'every crop against its deck\'s current window'],
  ['mint-queue.mjs', [], 'docs/art/mint/QUEUE.md — must precede build-mint'],
  ['build-mint.mjs', [], 'the mint page, whose third section is the queue'],
  ['build-book.mjs', [], 'docs/book/index.html — reads the copies'],
  ['build-law.mjs', [], 'docs/book/law.html — shows the plate as its piece, so after the book'],
  ['validate-art.mjs', [], 'palette and layer contract'],
];

const codes = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const quiet = process.argv.includes('--quiet');

let failed = null;
for (const [tool, args, why] of CHAIN) {
  if (!quiet) console.log(`\n\x1b[1m· ${tool}\x1b[0m  ${why}`);
  const run = spawnSync(process.execPath, [join(ROOT, 'tools', tool), ...args], {
    stdio: quiet ? ['ignore', 'pipe', 'inherit'] : 'inherit',
    cwd: ROOT,
  });
  if (run.status !== 0) { failed = tool; break; }
}

if (failed) {
  console.error(`\nmint-build: ${failed} failed. The chain stopped there — nothing after it has run.`);
  process.exit(1);
}

/* The proof is not part of the build and nothing depends on it, which is why it
   comes after the chain has passed rather than inside it: a photograph of a card
   that did not build is not worth taking. */
if (codes.length) {
  /* Which prover an id belongs to is asked of the mint, not inferred: it already
     enumerates every subject on every line, so it is the only thing that knows. */
  const { survey } = await import('./lib/mint.mjs');
  const found = survey(ROOT);
  const lineOf = (code) => found.lines.find((e) => e.rows.some((r) => r.code === code))?.line.id;
  const PROVER = { buildingtiles: 'tools/tile-proof.mjs' };

  const byTool = new Map();
  for (const code of codes) {
    const tool = PROVER[lineOf(code)] ?? 'tools/card-proof.mjs';
    if (!byTool.has(tool)) byTool.set(tool, []);
    byTool.get(tool).push(code);
  }

  for (const [tool, list] of byTool) {
    console.log(`\n\x1b[1m· ${tool.replace('tools/', '')}\x1b[0m  ${list.join(', ')}`);
    const run = spawnSync(process.execPath, [join(ROOT, tool), ...list], { stdio: 'inherit', cwd: ROOT });
    /* No browser on this machine is not a failure of anything: the chain
       passed and the card is built. The proof tools exit 3 for exactly that
       case, so a runner without Chromium reports a clean build with the proof
       skipped rather than a red run somebody has to read the log to trust. */
    if (run.status === 3) {
      console.log(`\nmint-build: chain clean; the proof was SKIPPED - no browser here to render it. ` +
        `The artefact is built and checked; look at it on a machine with Chromium, or on the site.`);
      process.exit(0);
    }
    if (run.status !== 0) {
      console.error('\nmint-build: the chain passed; only the proof failed. That is a browser, not a build.');
      process.exit(1);
    }
  }
}

console.log('\nmint-build: chain clean.' + (codes.length
  ? ' Look at the proof before you commit it.'
  : ' Add a card code or a tile id to proof one.'));
