#!/usr/bin/env node
/**
 * The review, for the explorer: docs/review/*.md -> docs/data/review.js.
 *
 * Addendum I (docs/review/) is where every finding against the rules lives, one
 * `### R-nn` per finding and one `### P-nn` per proposal. Agents reviewing the
 * rules cite them by number ("see P-27"), and a reader needs to get from that
 * number to the text in one step. The book prints the addendum last, three
 * hundred pages in; this writes the same text, split one entry per number, for
 * the explorer's Review section and its search.
 *
 * Nothing here is authored. Each entry is its own heading and body, the
 * `{{data.path}}` tokens resolved exactly as the book resolves them, the
 * `{{fig:}}` tokens dropped (pictures are the book's business), and three facts
 * read off the text it already prints: the **Severity**, **Where** and **Status**
 * line of a finding, the "Adopted." that opens an adopted proposal, and every
 * R-nn / P-nn / Law n.n.n it mentions, turned into a link.
 *
 *   node tools/build-review.mjs          write docs/data/review.js
 *   node tools/build-review.mjs --check  fail if the committed copy is stale
 */
import { readFileSync, writeFileSync, readdirSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { renderMarkdown } from './lib/docpage.mjs';
import { loadData, interpolate } from './lib/book.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DIR = join(ROOT, 'docs', 'review');
const OUT = join(ROOT, 'docs', 'data', 'review.js');
const check = process.argv.includes('--check');

const { data } = loadData(ROOT);
const files = existsSync(DIR) ? readdirSync(DIR).filter((f) => /^\d\d-.*\.md$/.test(f)).sort() : [];

const stripFigs = (s) => s.replace(/^\s*\{\{fig:[^}]*\}\}\s*$/gm, '').replace(/\{\{fig:[^}]*\}\}/g, '');
const md = (s, where) => renderMarkdown(interpolate(stripFigs(s), data, where), { fallbackTitle: where }).html;

/* R-07, P-27 and Law 4.2.3 become links. Only text between tags is touched, so
   an attribute can never be rewritten; a reference already inside a link is left. */
function linkify(html) {
  let inLink = 0;
  return html.split(/(<[^>]+>)/).map((part) => {
    if (part.startsWith('<')) {
      if (/^<a\b/i.test(part)) inLink++;
      else if (/^<\/a>/i.test(part)) inLink = Math.max(0, inLink - 1);
      return part;
    }
    if (inLink) return part;
    return part
      .replace(/\b([RP])-(\d{2,3})\b/g, (m, k, n) => `<a href="#review/${k}-${n}" data-ref="${k}-${n}">${m}</a>`)
      .replace(/\bLaw (\d+(?:\.\d+)*[A-Z]?)/g, (m, n) => `<a href="book/law.html#s${n}" target="_blank" rel="noopener" class="lawref">${m}</a>`);
  }).join('');
}

const plain = (s) => s.replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'");

const chapters = [];
const entries = [];

for (const file of files) {
  const where = `docs/review/${file}`;
  const text = readFileSync(join(DIR, file), 'utf8');
  const title = (text.match(/^#\s+(.+)$/m) || [, file])[1].trim();
  const parts = text.split(/^### /m);
  const intro = parts[0].replace(/^#\s+.+$/m, '');
  const chapter = { id: file.replace(/^\d\d-|\.md$/g, ''), n: Number(file.slice(0, 2)), title, intro: linkify(md(intro, where)), entries: [] };

  for (const block of parts.slice(1)) {
    const nl = block.indexOf('\n');
    const head = block.slice(0, nl).trim();
    /* A finding runs to the next heading of any level: a `## ` between two findings opens a new part of the chapter, not more of this one. */
    const body = block.slice(nl + 1).split(/^#{1,2}\s/m)[0];
    const m = head.match(/^([RP])-(\d+)\s*·\s*(.+)$/);
    if (!m) continue;
    const id = `${m[1]}-${m[2]}`;
    let name = m[3].trim();
    const kind = m[1] === 'R' ? 'finding' : 'proposal';

    /* A proposal's heading carries what it answers and what it amends:
       "A scoring schedule (R-01, R-22) — amends Law 1.6.1.5". */
    /* A decision taken after the proposal was written is appended to its heading:
       "... — amends Law 7.3.2 · adopted". */
    let decided = '';
    const dm = name.match(/\s+·\s+(adopted|not adopted|declined)\s*$/i);
    if (dm) { decided = dm[1].toLowerCase(); name = name.slice(0, dm.index).trim(); }
    let amends = '';
    const am = name.match(/\s+[—-]\s+(.+)$/);
    if (am) { amends = am[1].trim(); name = name.slice(0, am.index).trim(); }
    const answers = [];
    const an = name.match(/\s*\(([^)]*)\)\s*$/);
    if (an && /[RP]-\d/.test(an[1])) { answers.push(...an[1].match(/[RP]-\d+/g)); name = name.slice(0, an.index).trim(); }

    const resolved = interpolate(stripFigs(body), data, `${where} ${id}`);
    const meta = {};
    const ml = resolved.match(/^\*\*Severity\*\*.*$/m);
    if (ml) {
      for (const seg of ml[0].split(/\s+·\s+(?=\*\*)/)) {
        const k = seg.match(/^\*\*(\w+)\*\*\s*(.*)$/);
        if (k) meta[k[1].toLowerCase()] = plain(renderMarkdown(k[2].trim()).html).trim();
      }
    }
    let status = meta.status || '';
    if (kind === 'proposal') {
      status = decided === 'adopted' || /^\s*\*\*Adopted\.?\*\*/m.test(resolved) ? 'Adopted'
        : decided || /^\s*\*\*Not adopted\b/m.test(resolved) ? 'Not adopted' : 'Proposed';
    }
    const statusKey = /^corrected/i.test(status) ? 'corrected' : /^adopted/i.test(status) ? 'adopted' : /^not adopted/i.test(status) ? 'declined'
      : /^proposed/i.test(status) || /proposal/i.test(status) ? 'proposed' : /^open/i.test(status) ? 'open' : 'other';

    const bodyMd = ml ? resolved.replace(ml[0], '') : resolved;
    const html = linkify(renderMarkdown(bodyMd, { fallbackTitle: id }).html);
    const mentions = [...new Set((resolved + ' ' + head).match(/\b[RP]-\d{2,3}\b/g) || [])].filter((r) => r !== id);

    const entry = {
      id, kind, title: name, chapter: chapter.id,
      severity: meta.severity || '', where: meta.where || '', status, statusKey,
      amends, answers, mentions, html,
      text: plain(html).replace(/\s+/g, ' ').trim().slice(0, 400),
    };
    chapter.entries.push(id);
    entries.push(entry);
  }
  chapters.push(chapter);
}

/* Who points at whom, both ways: a finding lists the proposals that answer it. */
const byId = new Map(entries.map((e) => [e.id, e]));
for (const e of entries) e.citedBy = entries.filter((o) => o.id !== e.id && (o.mentions.includes(e.id) || o.answers.includes(e.id))).map((o) => o.id);
const dup = entries.map((e) => e.id).filter((id, i, a) => a.indexOf(id) !== i);
if (dup.length) { console.error(`build-review: the same number is used twice: ${[...new Set(dup)].join(', ')}`); process.exit(1); }
const dangling = entries.flatMap((e) => e.mentions.filter((r) => !byId.has(r)).map((r) => `${e.id} -> ${r}`));

const payload = { chapters, entries };
const out = `/* GENERATED by tools/build-review.mjs from docs/review/*.md - do not edit.\n   The review (Addendum I), one entry per R-nn finding and P-nn proposal, for the explorer. */\nwindow.GAME_REVIEW = ${JSON.stringify(payload)};\n`;

if (check) {
  const committed = existsSync(OUT) ? readFileSync(OUT, 'utf8') : '';
  if (committed !== out) { console.error('docs/data/review.js is stale. Run node tools/build-review.mjs and commit it.'); process.exit(1); }
  console.log(`docs/data/review.js is current (${entries.length} entries).`);
} else {
  writeFileSync(OUT, out);
  const f = entries.filter((e) => e.kind === 'finding').length;
  console.log(`docs/data/review.js: ${f} findings, ${entries.length - f} proposals across ${chapters.length} chapters.`);
}
if (dangling.length) console.warn(`  note: ${dangling.length} reference(s) to a number that is not in the review: ${dangling.slice(0, 8).join(', ')}${dangling.length > 8 ? ' ...' : ''}`);
