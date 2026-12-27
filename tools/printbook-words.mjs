#!/usr/bin/env node
/**
 * What a library book says and where, for its printed copies: every line of words as
 * docs/js/library.js sets it in the reader, so the paper and the screen cannot differ.
 * tools/build-printbook.py reads this, and tools/check-library.mjs compares `stamp`
 * with the one written in each PDF, which is how a PDF older than its book is found.
 *
 *   node tools/printbook-words.mjs            every book, as JSON
 */
import { readFileSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

export function printable(b, Library) {
  const pages = b.pages.map((p, n) => ({ svg: Library.pageSvg(b, n), more: p.more || null }));
  const book = { id: b.id, name: b.name, sub: b.sub, source: b.source, retold: b.retold, art: b.art, w: b.w, h: b.h, pages };
  const mark = createHash('sha1').update(JSON.stringify(book));
  for (const p of b.pages) { const f = join(ROOT, 'docs/world/books', b.art, 'ink', `${String(p.n).padStart(2, '0')}.webp`); mark.update(existsSync(f) ? readFileSync(f) : 'none'); }
  return { ...book, stamp: mark.digest('hex').slice(0, 16), files: Library.prints(b) };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const books = JSON.parse(readFileSync(join(ROOT, 'data/library.json'), 'utf8')), shim = { GameData: { raw: { library: books } } };
  new Function('window', readFileSync(join(ROOT, 'docs/js/library.js'), 'utf8')).call(shim, shim);
  process.stdout.write(JSON.stringify(books.books.map((b) => printable(b, shim.Library))));
}
