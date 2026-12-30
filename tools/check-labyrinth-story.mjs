#!/usr/bin/env node
/**
 * The Labyrinth played as a story: twelve cards, one to five players, start to finish.
 *
 * Plays docs/js/campaign.js the way the page does - only by the moves
 * `Campaigns.view` offers a seat - and checks that the story comes out as the
 * cards print it. The Odyssey's own check is tools/check-odyssey.mjs; the maze
 * you can walk (P-120) is tools/check-labyrinth.mjs, and this story never opens it:
 * card 8 tells the maze in words.
 *
 *   node tools/check-labyrinth-story.mjs [games per table size]
 */
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const f of ['data/bundle', 'js/ui', 'js/framing', 'js/data', 'js/engine', 'js/tableevents', 'js/clock', 'js/table', 'js/hero', 'js/battle', 'js/arcana', 'js/atlas', 'js/voyage', 'js/campaign']) {
  new Function('window', 'document', `with (this) { ${readFileSync(path.join(ROOT, 'docs', `${f}.js`), 'utf8')} }`).call(shim, shim, undefined);
}
const { GameData: D, Table: T, Campaigns: C } = shim;
const GAMES = Number(process.argv[2]) || 40;
const ID = 'the-labyrinth';
const camp = D.raw.campaigns.campaigns.find((c) => c.id === ID);
const cards = D.raw.campaigns.cards.filter((k) => k.campaign === ID).sort((a, b) => a.chapter - b.chapter);
const heroOf = (id) => D.raw.characters.characters.find((c) => c.id === id);

let failed = 0;
const check = (what, ok, more = '') => { if (!ok) failed++; console.log(`  ${ok ? 'ok  ' : 'FAIL'}  ${what}${ok || !more ? '' : ` - ${more}`}`); };

const NAMES = ['Ana', 'Ben', 'Cy', 'Dee', 'Eli'];
const deal = (n, seed, more = {}) => T.newTable({ seed, campaign: ID, seats: NAMES.slice(0, n).map((name, i) => ({ peopleId: 'human', name, ...((more.seats || [])[i] || {}) })), ...(more.from ? { from: more.from } : {}) });
const over = (t) => t.campaign.won || t.campaign.lost;

/** One round: every move the screen offers and `take` accepts, then everybody ends the day. */
function round(t, take = () => true, each = () => {}) {
  for (let guard = 0; guard < 60 && !over(t); guard++) {
    let moved = false;
    for (let i = 0; i < t.seats.length && !moved; i++) {
      const m = C.view(t, i).moves.find((x) => x.can && take(x));
      if (m) moved = T.act(t, i, m.act);
    }
    if (!moved) break;
    each(t);
  }
  const r = t.round;
  for (let k = 0; k < 20 && t.round === r && !over(t); k++) for (let i = 0; i < t.seats.length; i++) T.act(t, i, { kind: 'pass' });
  each(t);
}
function play(t, take, each) { for (let r = 0; r < 40 && !over(t); r++) round(t, take, each); return t; }
const lines = (t) => t.log.map((l) => l.text);
const chapters = (t) => lines(t).map((x) => /^Chapter (\d+), /.exec(x)).filter(Boolean).map((m) => Number(m[1]));

console.log(`\nThe Labyrinth, played by the moves the screen offers (${GAMES} games at each table)\n`);

/* ---- who sits down */
{
  const t = deal(4, 3, { seats: [{ character: 'tilly-goodbarrel' }, { character: 'elspeth-marrow' }, { character: 'ariadne' }, { character: 'elspeth-marrow' }] });
  const held = t.seats.map((s, i) => Object.values(t.campaign.figures).find((f) => f.seat === i).id);
  check('the first player is Theseus, whatever they asked for', held[0] === 'theseus', held[0]);
  check('a player who chose a hero keeps it', held[1] === 'elspeth-marrow', held[1]);
  check('Ariadne is a host in this story, and nobody is dealt her', !held.includes('ariadne'), held.join(', '));
  check('no two players bring one hero, and each brings a free-play one', new Set(held).size === 4 && held.slice(1).every((id) => !heroOf(id).campaign), held.join(', '));
  const site = D.raw.maps.find((m) => m.id === camp.map).settlements.find((s) => s.id === cards[0].site.place || s.name === 'Troezen');
  check('the party starts at Troezen', String(t.campaign.at) === String(site.at || site.hex || [site.col, site.row]), `${t.campaign.at}`);
}

/* ---- whole games */
let games = 0, won = 0, latest = 0, inOrder = 0, homes = 0, replays = 0, brought = 0, owed = 0;
const wrong = [], finish = [];
for (let n = 1; n <= 5; n++) for (let seed = 1; seed <= GAMES; seed++) {
  const t = deal(n, seed);
  games++;
  play(t, undefined, (x) => {
    const ca = x.campaign;
    for (const o of ca.open) { const a = camp.acts.find((q) => o.chapter >= q.chapters[0] && o.chapter <= q.chapters[1]); if (ca.open.length === 1 && ca.act !== a.id) wrong.push(`${n}/${seed}: chapter ${o.chapter} in act ${ca.act}`); }
    const v = C.view(x, 0), said = JSON.stringify([v.open.map((o) => [o.from, o.play, o.asks]), v.moves.map((m) => [m.label, m.why]), v.where, v.lead]);
    if (/Odysse|Homer|Ithaca|undefined|\bNaN\b/.test(said)) wrong.push(`${n}/${seed}: the screen says ${said.slice(0, 200)}`);
  });
  const L = lines(t), ch = chapters(t);
  if (t.campaign.won) { won++; finish.push(t.campaign.won); latest = Math.max(latest, t.campaign.won); }
  if (ch.join() === cards.map((k) => k.chapter).join()) inOrder++;
  if (L.some((x) => /Odysse|Homer|Ithaca|undefined|\bNaN\b/.test(x))) wrong.push(`${n}/${seed}: ${L.find((x) => /Odysse|Homer|Ithaca|undefined|\bNaN\b/.test(x)).slice(0, 160)}`);
  replays += L.filter((x) => /played again from its first line/.test(x)).length;
  homes += L.filter((x) => /goes home to rest/.test(x)).length;
  /* whoever goes home, their player has another hero by the next card */
  L.forEach((x, i) => { const m = / (\w+) brings another hero on the next card\.$/.exec(x); if (!m) return; const next = L.slice(i).findIndex((y) => /^Chapter \d+, /.test(y)); if (next < 0) return; owed++; if (L.slice(i + 1, i + next + 1).some((y) => y.startsWith(`${m[1]} brings another hero: `))) brought++; });
  const bull = L.filter((x) => /the Bull of Marathon|The Bull of Marathon/.test(x) && / on the blue against /.test(x));
  if (!/gives ground/.test(bull.at(-1) || '') && !L.some((x) => /^Chapter 4 has gone wrong twice/.test(x))) wrong.push(`${n}/${seed}: the bull was led home before an exchange was won`);
  const mino = L.filter((x) => / on the blue against The Minotaur/.test(x));
  if (!mino.length || mino.some((x) => !x.startsWith('Theseus ')) || mino.length < 2) wrong.push(`${n}/${seed}: the Minotaur: ${mino.length} exchanges`);
  const on = (re) => L.findIndex((x) => re.test(x));
  if (!(on(/^Ariadne is dealt/) < on(/^Ariadne sails with the party/) && on(/^Ariadne sails with the party/) < on(/^Ariadne is gone/))) wrong.push(`${n}/${seed}: Ariadne comes and goes out of order`);
  if (t.campaign.board.length || t.campaign.marks['black-sail'] || t.campaign.marks['ariadne-aboard']) wrong.push(`${n}/${seed}: something is left on the board at the end`);
}
finish.sort((a, b) => a - b);
const limit = D.rules.victory.gameLengthRounds;
check(`all ${games} games finish the story`, won === games, `${won}`);
check(`...every one inside the game's ${limit} rounds (half by round ${finish[finish.length >> 1]}, nine in ten by ${finish[Math.floor(finish.length * 0.9)]}, the slowest ${latest})`, latest <= limit);
check('the twelve cards are turned once each, in order', inOrder === games, `${inOrder} of ${games}`);
check('the acts change where the campaign says, Ariadne comes and goes on her cards, the bull and the Minotaur are fought as printed, and nobody says the Odyssey\'s words', !wrong.length, wrong.slice(0, 4).join(' | '));
check(`Theseus out of health plays the chapter again (${replays} times)`, replays > 0);
check(`a companion out of health goes home (${homes} times), and their player brings another on the next card`, homes > 0 && brought === owed, `${brought} of ${owed}`);

/* ---- one card at a time */
{
  const t = deal(3, 7, { from: 8 });
  const maze = cards[7].does.find((s) => s.words);
  check('a story can begin at the maze, with Theseus there', t.campaign.open.length + (t.campaign.ready ? 1 : 0) > 0 && !!t.campaign.figures.theseus);
  if (!t.campaign.open.length) { const m = C.view(t, 0).moves.find((x) => x.can && x.do === 'turn'); T.act(t, 0, m.act); }
  const o = C.view(t, 0).open[0];
  check('card 8 tells the maze in words, and asks nobody to lay a tile', !!maze && o.words.length === maze.words.length && o.play === cards[7].onScreen.play && !/fifteen tiles/.test(o.play) && maze.words.every((w) => lines(t).includes(w)));
  check('...and is waited out for one night', o.wait === 'nights' || o.asks && !o.asks.move, JSON.stringify(o.asks));
}
{
  const t = deal(2, 5, { from: 10 });
  let aboard = false, gone = null;
  play(t, undefined, (x) => { const has = x.campaign.board.some((b) => b.id === 'ariadne'), ch = (x.campaign.open[0] || {}).chapter; if (has && ch === 11) aboard = true; if (ch === 12 || x.campaign.won) gone = gone ?? !has; });
  check('Ariadne sails from Crete with the party, and is gone when it leaves Naxos', aboard && gone, `${aboard} ${gone}`);
}
{
  const t = play(deal(2, 9), (m) => m.do !== 'fight');
  check('with no blow struck by day the fights come at nightfall, and the story still ends', !!t.campaign.won, `round ${t.round}`);
}
{
  const t = deal(1, 1);
  round(t);
  check('Theseus has one sword, not two', t.seats[0].hero.kit.filter((k) => k.id === 'sword').length === 1);
  const again = play(deal(3, 21)), same = play(deal(3, 21));
  check('the same seed tells the same story', JSON.stringify(lines(again)) === JSON.stringify(lines(same)));
}

console.log(failed ? `\n${failed} check(s) failed.\n` : '\nThe Labyrinth plays as its cards say.\n');
process.exit(failed ? 1 : 0);
