#!/usr/bin/env node
/**
 * The library's picture books (P-123, PROPOSED; in every new 3D game with the castle), checked against
 * data/library.json, docs/js/library.js, docs/js/keep.js and docs/js/quests.js:
 *
 *   - every page has its picture, every line of words lies on the page, and every
 *     balloon's words lie in their scroll
 *   - its printed copies are there, have the right number of sides, and are no older than
 *     its words and pictures
 *   - the reading stand can be walked to from the drawbridge, and everything that
 *     could be reached without it still can
 *   - a book read to its last page is noted once, costs nothing, and opens the third
 *     way in the quest; the quest is done every way there is, and never needs the book
 *   - new games are set with it, ?books=off is not, and a table set without the books
 *     plays exactly as it does with the library's data taken away
 *   - a game kept as seed and moves replays the same
 *
 *   node tools/check-library.mjs
 */
import { readFileSync, existsSync, statSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { printable } from './printbook-words.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} }, location: { search: '' } };
shim.window = shim;
for (const file of ['bundle:docs/data/bundle.js', ...['ui', 'framing', 'data', 'engine', 'tableevents', 'clock', 'table', 'digs', 'keep', 'hero', 'battle', 'arcana', 'atlas', 'voyage', 'campaign', 'quests', 'bots', 'worldgame', 'castle', 'library'].map((f) => `x:docs/js/${f}.js`)]) {
  new Function('window', 'document', 'module', `with (this) { ${readFileSync(join(ROOT, file.split(':')[1]), 'utf8')} }`).call(shim, shim, undefined, undefined);
}
const { GameData: D, Table: T, Keep: K, Castle: CS, Library: LB } = shim;
const L = D.raw.library, C = D.raw.castle, S = D.raw.components.world, Q21 = L.quests[0], BOOK = Q21.goal.book;

/** How wide each letter of the hand (Fondamento) is, against its size: measured once from the font file. */
const WIDE = {" ": 0.24, "!": 0.27, ",": 0.24, "-": 0.58, ".": 0.23, "1": 0.37, "4": 0.66, "9": 0.63, ":": 0.27, "?": 0.51, "A": 0.69, "B": 0.6, "C": 0.68, "D": 0.76, "F": 0.53, "H": 0.81, "I": 0.36, "M": 1.08, "N": 0.89, "O": 0.86, "P": 0.6, "S": 0.56, "T": 0.61, "W": 1.06, "Y": 0.61, "Z": 0.61, "a": 0.45, "b": 0.55, "c": 0.46, "d": 0.57, "e": 0.43, "f": 0.36, "g": 0.47, "h": 0.54, "i": 0.28, "k": 0.52, "l": 0.27, "m": 0.76, "n": 0.56, "o": 0.54, "p": 0.55, "q": 0.58, "r": 0.43, "s": 0.41, "t": 0.33, "u": 0.57, "v": 0.52, "w": 0.75, "y": 0.56, "z": 0.44, "’": 0.22, "“": 0.4, "”": 0.4};

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

/* ------------------------------------------------------------ the pages */
for (const b of L.books) {
  const files = b.pages.map((p) => join(ROOT, 'docs/world/books', b.art, `${String(p.n).padStart(2, '0')}.webp`)), gone = files.filter((f) => !existsSync(f));
  check(`${b.name}: every page has its picture`, !gone.length, gone.join(' ') || `${files.length} pages, ${(files.reduce((n, f) => n + statSync(f).size, 0) / 1048576).toFixed(1)} MB`);
  check(`${b.name}: the pages are in order and each says what its picture shows`, b.pages.every((p, k) => p.n === k + 1 && p.alt && p.alt.length > 20));
  /* the hand's letters measured from the font (WIDE), the page's worn edge at 30 */
  const wide = (w, size) => [...w].reduce((n, c) => n + (WIDE[c] === undefined ? 0.6 : WIDE[c]), 0) * size, off = [];
  for (const p of b.pages) for (const it of p.items) it.lines.forEach((w, k) => {
    const n = it.lines.length, x = it.k === 'say' ? it.box[0] : it.mid ? b.w / 2 - wide(w, it.size) / 2 : it.cap && k < 2 ? it.x : 66;
    if (it.k === 'say' ? wide(w, it.size) > it.box[2] - it.box[0] || n * it.size * 1.16 > it.box[3] - it.box[1] + 6 : x < 30 || x + wide(w, it.size) > b.w - 24 || it.y + k * it.size * 1.16 > 1400) off.push(`${p.n}: ${w}`);
  });
  check(`${b.name}: every line of words lies on its page or in its scroll`, !off.length, off.join(' | '));
  const svgs = b.pages.map((_, n) => LB.pageSvg(b, n)), lines = b.pages.map((p) => p.items.reduce((n, it) => n + it.lines.length, 0));
  check(`${b.name}: the reader sets every line of every page`, svgs.every((s, n) => (s.match(/<text /g) || []).length >= lines[n] && !/undefined|NaN/.test(s)), `${lines.reduce((a, x) => a + x, 0)} lines`);
  check(`${b.name}: a screen reader is told every word, the red capital's too`, b.pages.every((p) => { const said = LB.pageText(b, p).join(' '); return p.items.every((it) => said.includes(`${it.cap || ''}${it.lines.join(' ')}`)); }), LB.pageText(b, b.pages[1])[0].slice(0, 40));
  check(`${b.name}: its card is a card there is`, D.raw.monsters.monsters.some((m) => m.cardCode === b.code), b.code);
}
for (const b of L.books) {
  const f = LB.prints(b), stamp = `words-${printable(b, LB).stamp}`, n = b.pages.length, leaves = { booklet: Math.ceil(n / 4) * 2 + 1, pages: n + 1 };
  const wrong = Object.entries(f).map(([k, p]) => {
    const at = join(ROOT, 'docs/world/books', p); if (!existsSync(at)) return `${p} is not there`;
    const pdf = readFileSync(at, 'latin1'), sides = (pdf.match(/\/Type \/Page\b/g) || []).length;
    return !pdf.includes(stamp) ? `${p} is older than the book` : sides !== leaves[k.replace('Old', '')] ? `${p} has ${sides} sides` : '';
  }).filter(Boolean);
  check(`${b.name}: its four printed copies are there and say what the book says (tools/build-printbook.py)`, !wrong.length, wrong.join(' | ') || Object.values(f).map((p) => `${(statSync(join(ROOT, 'docs/world/books', p)).size / 1048576).toFixed(1)} MB`).join(', '));
}
check('the lettering is kept here with its licence', ['fondamento-400.woff2', 'uncial-antiqua-400.woff2', 'OFL.txt'].every((f) => existsSync(join(ROOT, 'docs/world/books/fonts', f))));

/* ------------------------------------------------------------ on foot */
{
  const F = LB.furnish(C), key = (p) => `${Math.round(p.x / 0.15)},${Math.round(p.z / 0.15)},${Math.round(p.y / 0.5)},${p.out ? 1 : 0}`;
  function reached(data) {
    const W = CS.walker(data), from = { x: 0, z: 31.3, y: -0.7, out: true, room: 'bridge' }, seen = new Map([[key(from), from]]), todo = [from], open = { bookcase: true, tun: true };
    while (todo.length) {
      const p = todo.pop(), put = (n) => { const k = key(n); if (!seen.has(k)) { seen.set(k, n); todo.push(n); } };
      for (let a = 0; a < 4; a++) put(W.step(p, p.x + 0.15 * Math.round(Math.cos(a * Math.PI / 2)), p.z + 0.15 * Math.round(Math.sin(a * Math.PI / 2)), open));
      for (const j of data.ladders) if (p.room === j.room && Math.hypot(p.x - j.at[0], p.z - j.at[2]) < S.castle.reach.m) { const s = W.stand(j.to[0], j.to[2], j.to[1], !!j.out, open); if (s) put({ x: j.to[0], z: j.to[2], y: s.y, out: !!j.out, room: s.room }); }
    }
    const pts = [...seen.values()];
    return data.spots.filter((s) => pts.some((p) => p.room === s.room && Math.hypot(p.x - s.at[0], p.z - s.at[2]) < (s.m || S.castle.reach.m) - 0.2)).map((s) => s.id);
  }
  const all = reached(F);
  check('the book can be walked to from the drawbridge, and so can everything else', all.length === F.spots.length, `${all.length} of ${F.spots.length} things`);
  check('the castle\'s own data is not touched by it', !C.spots.some((s) => s.do === 'shelf') && F.spots.length === C.spots.length + L.spots.length);
  check('each spot has a room and a book', L.spots.every((s) => C.rooms.some((r) => r.id === s.room) && LB.bookOf(s.book)) && L.quests.every((q) => LB.bookOf(q.goal.book)));
  check('no id or card code is used twice', new Set([...D.raw.quests.quests, ...C.quests, ...L.quests].map((q) => q.cardCode)).size === D.raw.quests.quests.length + C.quests.length + L.quests.length && !L.spots.some((s) => C.spots.some((x) => x.id === s.id)));
}

/* ------------------------------------------------------------ at the table */
const table = (o = {}) => T.newTable({ seed: 41, heroes: true, quests: true, castle: true, books: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }], ...o });
const act = (t, a) => { T.act(t, 0, a); return !t.seats[0].town.log.slice(-1).some((l) => l.kind === 'bad'); };
const read = (t, book = BOOK) => act(t, { kind: 'castle', do: 'read', book });
const way = (t, w) => act(t, { kind: 'quest', do: 'way', id: Q21.id, way: w });
const last = (t) => t.seats[0].town.log[t.seats[0].town.log.length - 1].text;
const tomorrow = (t) => { const r = t.round; for (let n = 0; n < 60 && !(t.round > r && t.phase === 'actions'); n++) { if (t.phase === 'actions') T.pass(t, 0); } return t.round > r; };
/** The card put on offer and taken, whatever the deck's order. */
const take = (t) => { const s = t.seats[0]; s.quests.offers = [{ id: Q21.id, how: 'notice', round: t.round }]; act(t, { kind: 'quest', do: 'accept', id: Q21.id }); return s.quests.held.some((h) => h.id === Q21.id); };
const holds = (t) => t.seats[0].quests.held.some((h) => h.id === Q21.id), ways = (t) => { const c = shim.Quests.view(t, 0).held.find((x) => x.id === Q21.id); return c ? c.ways : []; };
{
  const t = table(), s = t.seats[0], coin = s.town.coin, spent = s.town.effortSpent;
  check('reading a book to the end is noted, and costs nothing', !K.hasRead(t, 0, BOOK) && read(t) && K.hasRead(t, 0, BOOK) && s.town.coin === coin && s.town.effortSpent === spent, last(t));
  check('reading it again is welcome and changes nothing', read(t) && s.castle.read[BOOK] === 1, last(t));
  check('a book there is not is refused', !read(t, 'no such book'), last(t));
  let at = 0; for (let seed = 1; seed <= 30 && !at; seed++) { const d = table({ seed }); if (d.quests.people.includes(Q21.id) && !d.quests.computer.includes(Q21.id)) at++; }
  check('the card is in the people\'s deck and never in a computer player\'s', at === 1);
}
{
  const t = table(), s = t.seats[0]; s.town.stock.wine = 0;
  check('the card is taken without having read anything', take(t) && ways(t).map((w) => w.way).join() === 'fight,wine', last(t));
  check('an unread hero is told there is a book, and is refused only the book\'s way', !way(t, 'sheep') && last(t) === L.words.unread && holds(t));
  check('no wine, no gift', !way(t, 'wine') && holds(t), last(t));
  s.town.stock.wine = 3; const c = s.town.coin;
  check(`${Q21.cardCode} by wine, unread: paid, and the wine is gone`, way(t, 'wine') && !holds(t) && s.town.coin === c + Q21.reward.coin && s.town.stock.wine === 3 - Q21.goal.gift.qty, `${Q21.reward.coin} coin`);
  check('and once only', !way(t, 'wine'), last(t));
}
{
  const t = table(), s = t.seats[0]; take(t); read(t); const c = s.town.coin, w = s.town.stock.wine || 0;
  check('the book read, a third way opens at once', ways(t).map((x) => x.way).join() === 'fight,wine,sheep');
  check(`${Q21.cardCode} under the sheep: paid, no fight, no wine`, way(t, 'sheep') && !holds(t) && s.town.coin === c + Q21.reward.coin && (s.town.stock.wine || 0) === w && !s.hero.battle);
}
{
  let won = 0, lost = 0, after = true;
  for (let seed = 1; seed <= 60; seed++) {
    const t = table({ seed }), s = t.seats[0]; if (!take(t)) continue;
    const strong = () => { if (seed % 2) { s.hero.strength = 30; s.hero.health = 60; } }; strong();
    if (!way(t, 'fight') && !s.hero.battle && holds(t) && !s.hero.fought) { after = false; continue; }
    if (s.hero.battle && way(t, 'wine')) after = false;   // not in the middle of a fight
    for (let n = 0; n < 40 && s.hero.battle; n++) { strong(); act(t, { kind: 'hero', do: 'fight' }); if (s.hero.battle) tomorrow(t); }
    if (!holds(t)) { won++; if ((t.lairs || []).some((x) => x.monster === Q21.goal.monster)) after = false; continue; }
    lost++; if (s.hero.at !== s.place) after = false;
    for (let n = 0; n < 40 && s.hero.fallen; n++) tomorrow(t);
    if (s.hero.fallen || !holds(t)) continue;
    read(t); if (!way(t, 'sheep') || holds(t) || (t.lairs || []).some((x) => x.monster === Q21.goal.monster)) after = false;
  }
  check(`${Q21.cardCode} by fighting: won, it pays; lost, he is still there and the other ways still are`, won > 5 && lost > 2 && after, `${won} won, ${lost} lost`);
}
{
  const t = table(), s = t.seats[0]; take(t); s.hero.at = shim.Quests.nearestOf(t, 0);
  check('from home only: the cart waits at your own gate', !way(t, 'fight') && holds(t), last(t));
}

/* ------------------------------------------------------------ without it */
{
  const run = (o) => { const t = table(o); for (let d = 0; d < 6; d++) tomorrow(t); return JSON.stringify(t); };
  const off = table({ books: undefined }), ids = L.quests.map((q) => q.id);
  check('new games are set with it (world.library.live)', S.library.live === true && LB.on(S.library));
  shim.location.search = '?books=off'; check('and ?books=off is not', !LB.on(S.library)); shim.location.search = '';
  check('a table without the books refuses the moves and keeps no trace of them', !read(off) && !way(off, 'sheep') && !('books' in off) && !(off.seats[0].castle || {}).read && !('read' in K.view(off, 0)) && !/read/.test(off.seats[0].town.log.filter((l) => l.kind === 'bad')[0].text));
  check('and never holds the card', ![...off.quests.people, ...off.quests.computer].some((id) => ids.includes(id)));
  check('books need the castle', !('books' in table({ castle: undefined })));
  const was = run({ books: undefined }), kept = D.raw.library; delete D.raw.library; const bare = run({ books: undefined }); D.raw.library = kept;
  check('and plays exactly as it does with the library\'s data taken away', was === bare);
}
{
  const play = () => { const t = table({ seed: 9 }); take(t); read(t); tomorrow(t); way(t, 'fight'); tomorrow(t); return JSON.stringify(t); };
  check('the same seed and the same moves make the same game', play() === play());
}

console.log(failed ? `\n${failed} FAILED` : '\nthe library holds');
process.exit(failed ? 1 : 0);
