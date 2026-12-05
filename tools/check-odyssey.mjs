#!/usr/bin/env node
/**
 * The Odyssey in text, checked against what docs/js/campaign.js says it plays and
 * the rules it cites (ADVENTURE.md step 9, Law 15.2): a campaign chosen at setup
 * names its board and deals its cast; its cards are turned in order and read
 * aloud, then played; a card never offers a fork the story did not take; the dice
 * decide the price and never the outcome; a chapter that goes wrong is replayed
 * from its first line; and the campaign is won by the table together, the last
 * card finished inside the game's rounds.
 *
 * Every move here is a Table.act move ("story" moves, then "pass"), at every
 * table size the campaign allows. Nothing here is a balanced game: where a check
 * needs the story to reach its end, it lengthens the game on the table it plays,
 * and says so - the Odyssey as printed is not finished in 24 rounds (R-174, P-95).
 *
 *   node tools/check-odyssey.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/hero.js', 'docs/js/battle.js', 'docs/js/arcana.js', 'docs/js/atlas.js', 'docs/js/voyage.js', 'docs/js/campaign.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { GameData: D, Table: T, Campaigns: C } = shim;
const R = D.rules;
const PRINTED = R.victory.gameLengthRounds;
const odyssey = D.raw.campaigns.campaigns.find((c) => c.id === 'homers-odyssey');
const cards = D.raw.campaigns.cards.filter((k) => k.campaign === odyssey.id).sort((a, b) => a.chapter - b.chapter);

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const NAMES = ['Ada', 'Bo', 'Cy', 'Di', 'Ed'];
const seats = (n) => Array.from({ length: n }, (_, i) => ({ peopleId: 'human', name: NAMES[i] }));
const fresh = (n, seed = 19, from) => T.newTable({ seed, campaign: odyssey.id, seats: seats(n), ...(from ? { from } : {}) });
const story = (t, i, d, more = {}) => T.act(t, i, { kind: 'story', do: d, ...more });
const said = (t, re, since = 0) => t.log.slice(since).some((l) => re.test(l.text));

/**
 * One policy for the whole table, every move through Table.act: the first seat
 * turns a card when one is ready, every seat makes the story's move it can (and
 * the one voice moves for the figures nobody holds), then everyone passes.
 */
function play(t, rounds) {
  let moves = 0, guard = 0;
  while (t.phase === 'actions' && t.round <= rounds && guard++ < 4000) {
    const ca = t.campaign;
    for (let k = 0; k < 6; k++) {
      let any = false;
      if (ca.ready && story(t, 0, 'turn').ok) { any = true; moves++; }
      for (const [i] of t.seats.entries()) {
        for (const d of ['roll', 'fight', 'choose', 'say']) if (!t.seats[i].done && t.phase === 'actions' && story(t, i, d).ok) { any = true; moves++; }
        if (i === 0) for (const f of Object.values(ca.figures)) if (f.seat == null && !f.out) for (const d of ['roll', 'fight', 'say']) if (t.phase === 'actions' && story(t, 0, d, { as: f.id }).ok) { any = true; moves++; }
      }
      if (!any) break;
    }
    if (t.phase !== 'actions') break;
    for (const [i, s] of t.seats.entries()) if (!s.done && t.phase === 'actions') { T.act(t, i, { kind: 'pass' }); moves++; }
  }
  return moves;
}
const turned = (t) => t.log.filter((l) => /^Chapter \d+, /.test(l.text)).map((l) => Number(l.text.match(/^Chapter (\d+)/)[1]));

/* ------------------------------------------------------------ setting one up (Law 15.2.2) */
{
  check('the Odyssey is for 1 to 5 players, as its card prints', odyssey.players.min === 1 && odyssey.players.max === 5);
  let refused = 0;
  for (const n of [0, 6]) try { if (n) fresh(n); else C.seatList(odyssey.id, []); } catch { refused++; }
  check('...a table of 6 is refused', refused >= 1);
  for (let n = 1; n <= 5; n++) {
    const t = fresh(n);
    const ca = t.campaign;
    const heroes = t.seats.map((s) => s.hero && s.hero.id);
    check(`${n} player${n === 1 ? '' : 's'}: Odysseus to the first seat, a companion to each of the others in the cast's order (Law 15.2.2.2)`,
      heroes[0] === odyssey.cast.odysseus && heroes.slice(1).every((h, k) => h === odyssey.cast.heroes.wanderings.filter((x) => x !== odyssey.cast.odysseus)[k]));
    check(`${n}: the campaign names its own board, ${odyssey.map} (Law 15.2.2.1)`, ca.map === odyssey.map);
    check(`${n}: its cards are stacked by chapter, chapter 1 on top (Law 15.2.2.3)`, ca.deck.join() === cards.map((k) => k.chapter).join() && ca.ready === 1);
    check(`${n}: the event deck is not drawn unless a card says so (Law 15.2.2.4)`, !t.log.some((l) => /^Event/.test(l.text)));
    T.act(t, 0, { kind: 'story', do: 'turn' });
    const unheld = Object.values(ca.figures).filter((f) => f.seat == null && !f.out).length;
    check(`${n}: the companions nobody holds are run by the one voice: ${unheld}`, unheld === odyssey.cast.heroes.wanderings.length - n);
  }
}

/* ------------------------------------------------------------ playing one (Law 15.2.3) */
{
  const t = fresh(3);
  check('a move other than "turn" waits for the card (Law 15.2.3.1)', !story(t, 0, 'roll').ok && !story(t, 1, 'fight').ok);
  check('only the card the story reached is turned', story(t, 0, 'turn').ok && !story(t, 0, 'turn').ok);
  const ca = t.campaign;
  check('the card is read aloud first, then played (Law 15.2.3.2)', said(t, /Read aloud:/) && said(t, /^Play:/) && t.log.findIndex((l) => /Read aloud:/.test(l.text)) < t.log.findIndex((l) => /^Play:/.test(l.text)));
  check('chapter 1 sets the fleet: H 12 ships, P 6 rowers, the party at Troy', ca.fleet.ships === 12 && ca.fleet.rowers === 6 && said(t, /stands at Troy/));
  check('...and the party sails for Ismarus at the rowers\' pace', ca.open[0] && ca.open[0].wait && ca.open[0].wait.kind === 'sail' && said(t, /sails for Ismarus/));
  const at = ca.at.join();
  for (const [i] of t.seats.entries()) T.act(t, i, { kind: 'pass' });
  check('the fleet sails a leg at night, the towns holding still', t.round === 2 && ca.at.join() !== at);
  check('a story move on a table with no campaign is refused', !T.act(T.newTable({ seed: 1, seats: seats(1) }), 0, { kind: 'story', do: 'turn' }).ok);
}

/* A card never offers a fork the story did not take (Law 15.2.3.3). */
{
  const t = fresh(2, 19, 11);
  story(t, 0, 'turn');
  const ca = t.campaign;
  for (let k = 0; k < 20 && !(ca.open[0] && ca.open[0].wait && ca.open[0].wait.kind === 'choose'); k++) { for (const [i] of t.seats.entries()) T.act(t, i, { kind: 'pass' }); }
  const w = ca.open[0] && ca.open[0].wait;
  check('Scylla or Charybdis is put to Odysseus as a choice', !!w && w.kind === 'choose');
  check('...it prints both sides, against Law 15.2.3.3, and the twin writes that down (R-172)', t.gaps.some((g) => g.kind === 'campaign-fork'));
  check('...a side the card does not print is refused', !story(t, 0, 'choose', { pick: 'neither' }).ok);
  check('...a companion\'s seat may not choose for Odysseus', !story(t, 1, 'choose', { pick: 'scylla' }).ok);
  const rowers = ca.fleet.rowers;
  check('...and with no side named, the side the poem took is taken', story(t, 0, 'choose').ok && said(t, /chooses scylla, as the poem did/));
  check('Scylla takes six men with no roll: the fleet\'s P falls by one', ca.fleet.rowers === rowers - 1 && said(t, /Scylla takes 6 men/), `P ${rowers} to ${ca.fleet.rowers}`);
}

/* The dice decide the price, never the outcome: lotus and Cyclops. */
{
  const t = fresh(1, 19, 4);
  play(t, 60);
  check('the lotus is rolled for, one blue die each, and the eaters are carried aboard', said(t, /has eaten the lotus/) && turned(t).includes(5));
  check('the Cyclops sleeps on wine and is blinded on 2 blue dice of 8 or more, not slain', said(t, /puts the Polyphemus the Cyclops to sleep|wine puts/) && said(t, /is blinded, and not slain/));
  check('...however the dice fall, the party leaves under the rams', said(t, /leaves under the rams/));
}

/* The Sirens: the wax deafens the crew, Odysseus is bound; no fight. */
{
  const t = fresh(2, 19, 10);
  play(t, 40);
  check('the Sirens are passed with the wax and the mast, no battle', said(t, /The wax/) && !said(t, /A battle: The Sirens/));
}

/* A chapter that goes wrong is replayed from its first line (Law 15.2.3.4). */
{
  const t = fresh(1, 19, 2);
  story(t, 0, 'turn');
  const ca = t.campaign, ody = Object.values(ca.figures).find((f) => f.id === odyssey.cast.odysseus);
  for (let k = 0; k < 10 && !ca.foe; k++) { for (const [i] of t.seats.entries()) T.act(t, i, { kind: 'pass' }); }
  check('the Cicones fight the party', !!ca.foe);
  ody.hero.health = 1; ody.hero.strength = 0;
  let replayed = false;
  for (let k = 0; k < 10 && !replayed; k++) { if (ca.foe) story(t, 0, 'fight'); replayed = ca.replays > 0; if (!replayed) for (const [i] of t.seats.entries()) if (!t.seats[i].done) T.act(t, i, { kind: 'pass' }); }
  check('Odysseus at 0 with the story unfinished: the chapter is replayed from its first line', replayed && said(t, /is replayed from its first line \(Law 15\.2\.3\.4\)/));
  check('...he stands again, at half his health', ody.hero.health === Math.ceil(ody.hero.box.health / 2));
  check('...and the chapter is the same chapter', ca.open.some((o) => o.chapter === 2));
}

/* The whole story, every move a Table.act move, at every table size. */
{
  const saved = R.victory.gameLengthRounds;
  for (let n = 1; n <= 5; n++) {
    R.victory.gameLengthRounds = PRINTED;
    const t = fresh(n);
    const moves = play(t, PRINTED + 1);
    check(`${n} player${n === 1 ? '' : 's'}, the printed ${PRINTED} rounds: the story is not brought home with cards unturned (Law 15.2.4.1)`, t.campaign.lost === PRINTED && !t.campaign.won && t.phase === 'over', `${moves} moves, ${turned(t).length} of ${cards.length} cards turned`);
    R.victory.gameLengthRounds = 120;   // the check only: a table long enough for the story to finish
    const u = fresh(n);
    play(u, 120);
    const order = turned(u);
    check(`${n}: given 120 rounds, every card is turned in order and the table wins together (Law 15.2.4.1)`, !!u.campaign.won && order.join() === cards.map((k) => k.chapter).join(), `won in round ${u.campaign.won}`);
    check(`${n}: nobody scores against anybody (Law 15.2.4.1)`, u.phase === 'over' && !u.log.some((l) => /wins with|victory points/i.test(l.text)));
  }
  R.victory.gameLengthRounds = saved;
}

/* Act II: the household is dealt to the seats whose hero the story put away. */
{
  const t = fresh(5, 19, 13);
  story(t, 0, 'turn');
  const held = t.seats.map((s) => s.hero && s.hero.id);
  check('at 5 players, Telemachus, Penelope and Athena go to seats, Odysseus kept', held[0] === odyssey.cast.odysseus && ['telemachus', 'penelope', 'athena'].every((h) => held.includes(h)), held.join(', '));
}

/* What the screen will read (step 10): the campaign's own board, never another map. */
{
  const t = fresh(2);
  story(t, 0, 'turn');
  const v = C.view(t, 0);
  check('the story view names the campaign, its board and the card open', v.campaign === odyssey.name && v.map === odyssey.map && v.open.length === 1 && v.open[0].chapter === 1);
  check('...the fleet and the figures, with their health', v.fleet.ships === 12 && v.figures.length === odyssey.cast.heroes.wanderings.length && v.figures.every((f) => f.healthBox > 0));
  check('...and nothing in it comes from Korvane Reach', !/korvane/i.test(JSON.stringify(v)));
  check('...reading it changes nothing', JSON.stringify(C.view(t, 0)) === JSON.stringify(v));
  check('a table with no campaign has no story view', C.view(T.newTable({ seed: 1, seats: seats(1) }), 0) === null);
}

/* The story screen (docs/js/storyscreen.js, ADVENTURE.md step 10): what the view offers is what Table.act does. */
{
  const t = fresh(1, 19, 20);
  let v = C.view(t, 0);
  check('the story view offers a seat its moves: Turn, while the story has reached a card', v.moves.length === 1 && v.moves[0].do === 'turn' && v.moves[0].can && v.moves[0].act.kind === 'story');
  T.act(t, 0, v.moves[0].act);
  v = C.view(t, 0);
  const card = v.open[0], k20 = cards.find((k) => k.chapter === 20);
  check('...an open card carries its plate, its words read aloud and played, and its site', card.plate === `campaign-${k20.id}` && card.told === k20.told && card.play === k20.play && !!card.site);
  check('...what it asks, and of whom: a battle fought in turn (the slaughter, chapter 20)', card.asks.move === 'fight' && card.asks.who[0] === 'Odysseus' && /in turn/.test(card.asks.text));
  const greyed = v.moves.filter((m) => !m.can);
  check('...a move the rules refuse is offered greyed, with the reason in words', greyed.some((m) => /it is Odysseus's/.test(m.why)) && v.moves.some((m) => m.can && m.do === 'fight' && m.as === odyssey.cast.odysseus));
  for (const m of greyed.slice(0, 3)) {
    const before = t.seats[0].town.log.length, r = T.act(t, 0, m.act);
    check(`...and Table.act refuses "${m.label}" in the same words`, !r.ok && t.seats[0].town.log.slice(before).some((l) => l.text === m.why), m.why);
  }
  check('...every figure says who runs it; at one player the one voice runs them all', v.figures.every((f) => f.mine && !!f.heldBy));
}
{
  /* the whole story played through the view alone: every offered move is accepted, every greyed one refused, and it is won.
     Seed 29 is one whose hall falls: on some seeds the slaughter is replayed until the rounds run out (R-186, P-101), screen or no screen. */
  const saved = R.victory.gameLengthRounds; R.victory.gameLengthRounds = 120;
  for (const n of [2, 4]) {
    const t = fresh(n, 29);
    let offered = 0, guard = 0;
    const wrong = [];
    while (t.phase === 'actions' && guard++ < 20000) {
      let moved = false;
      for (let i = 0; i < n && !moved; i++) {
        for (const m of C.view(t, i).moves) {
          const before = t.seats[i].town.log.length;
          if (!m.can) { if (T.act(t, i, m.act).ok || !t.seats[i].town.log.slice(before).some((l) => l.text === m.why)) wrong.push(`greyed ${m.label}`); continue; }
          offered++;
          if (!T.act(t, i, m.act).ok) wrong.push(`refused ${m.label}`);
          moved = true; break;
        }
      }
      if (!moved) for (const [i, s] of t.seats.entries()) if (!s.done && t.phase === 'actions') T.act(t, i, { kind: 'pass' });
    }
    check(`${n} players, the story played through the screen's moves alone: ${offered} moves, each one Table.act took, each greyed one it refused in the same words`, !wrong.length && offered > 0, wrong.slice(0, 3).join('; '));
    check(`${n}: ...and the story is brought home (given 120 rounds; R-177)`, !!t.campaign.won, t.campaign.won ? `round ${t.campaign.won}` : `lost in round ${t.campaign.lost}`);
  }
  R.victory.gameLengthRounds = saved;
}
{
  /* the board the screen draws: the campaign's own, and every hex the view names is on it */
  const t = fresh(1);
  story(t, 0, 'turn');
  const v = C.view(t, 0), m = D.raw.maps.find((x) => x.id === v.map);
  const on = ([c, r]) => r >= 0 && r < m.grid.rows && c >= 0 && c < m.grid.cols;
  check('the screen\'s board is the campaign\'s own (Law 15.2.2.1), with a plate to draw', v.map === odyssey.map && !!m.plate && !!m.plate.file && m.grid.offset === 'odd-r');
  check('...the party and its course are on it', on(v.at) && !!v.open[0].course && v.open[0].course.every(on) && on(v.open[0].goal));
}
{
  /* the screen holds no rule: it reads Campaigns.view and sends its moves, and names no other board */
  const raw = readFileSync(join(ROOT, 'docs/js/storyscreen.js'), 'utf8');
  const src = raw.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
  const rules = ['Engine', 'Table.', 'Heroes.', 'Battles.', 'refusal', '.campaign.', 'Math.random', 'gameLengthRounds'].filter((x) => src.includes(x));
  check('docs/js/storyscreen.js decides nothing: no engine, no table, no campaign state read but the view', !rules.length && /C\.view\(/.test(src), rules.join(', '));
  check('...every move it makes is one the view offered, through the page\'s act()', (src.match(/ctx\.act\(/g) || []).length === 1 && /ctx\.act\(m\.act\)/.test(src));
  check('...and it names no Korvane Reach and no main map', !/korvane|maps\.main|manifest/i.test(raw));
  const page = readFileSync(join(ROOT, 'docs/world/index.html'), 'utf8');
  const order = ['../js/voyage.js', '../js/campaign.js', '../js/storyscreen.js'].map((f) => page.indexOf(`<script src="${f}">`));
  check('the 3D page loads campaign.js after voyage.js, as the twin does, and the story screen', order.every((x) => x > 0) && order[0] < order[1] && order[1] < order[2]);
}

/* Every gap the twin writes names its finding. */
{
  const t = fresh(3, 19);
  const saved = R.victory.gameLengthRounds; R.victory.gameLengthRounds = 120;
  play(t, 120);
  R.victory.gameLengthRounds = saved;
  const bare = t.gaps.filter((g) => /^campaign-/.test(g.kind) && !/\(R-\d+\)/.test(g.text));
  check('every campaign gap names the finding it belongs to (docs/review/06-playtest.md)', bare.length === 0, bare.map((g) => g.kind).join(', '));
}

console.log(failed ? `\n${failed} check(s) failed.` : '\nAll Odyssey checks pass.');
process.exit(failed ? 1 : 0);
