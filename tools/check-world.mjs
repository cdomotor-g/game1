#!/usr/bin/env node
/**
 * The 3D world's game, checked without a browser (ROADMAP steps 5 and 6):
 * a game kept by docs/world/ replays to the same end, computer players
 * (docs/js/bots.js) play a whole game through the table, and going away on
 * standing orders turns exactly the days asked for. Nothing here is a game.
 *
 *   node tools/check-world.mjs
 */
import { readFileSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/bots.js', 'docs/js/worldgame.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { Engine: E, GameData: D, Table: T, Bots: B, WorldGame: G } = shim;
const LENGTH = D.rules.victory.gameLengthRounds;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

{ // every game kept by the 3D page replays to the end it recorded
  const dir = join(ROOT, 'docs/playtests');
  for (const f of readdirSync(dir).filter((x) => x.endsWith('.json'))) {
    const rec = JSON.parse(readFileSync(join(dir, f), 'utf8'));
    if (rec.tool !== 'docs/world') continue;
    const t = G.replay(rec.game);
    const got = T.scores(t).map((s) => [s.name, s.total]);
    check(`${f} replays to the recorded end`, JSON.stringify(got) === JSON.stringify(rec.result.scores) && t.round === rec.result.round && t.phase === rec.result.phase, JSON.stringify(got));
  }
}
{ // computer players play a whole game through Table.act, three at two places
  const bots = G.botsFor('vale', 2, true);
  /* Seed 1: whether a computer player at the far place gets a market up is a
     matter of the dice - about six seeds in ten under either way of scoring - and
     this checks that it CAN happen through the table, not that it always does. */
  const t = T.newTable({ seed: 1, seats: bots.map((b) => ({ peopleId: b.people, name: b.name, place: b.place })) });
  let moves = 0, refused = 0;
  for (let day = 0; day < LENGTH + 2 && t.phase === 'actions'; day++) {
    for (let i = 0; i < t.seats.length; i++) moves += B.playDay(T, t, i, () => {});
  }
  for (const s of t.seats) refused += s.town.log.filter((l) => l.kind === 'bad' && /Unknown action/.test(l.text)).length;
  check(`three computer players play all ${LENGTH} rounds`, t.phase === 'over' && t.round === LENGTH, `round ${t.round}, ${t.phase}`);
  check('every computer player made moves and built something', t.seats.every((s) => s.town.buildings.length > 2), t.seats.map((s) => s.town.buildings.length).join(','));
  check('no computer player made a move the table does not know', refused === 0);
  check('a market was built at the far place, so a trader has a board there', t.seats.some((s) => s.place === 'harbour' && E.ownedBuilding(s.town, 'market')));
}
{ // the simulator and a computer player at a table play the same strategy
  const a = E.newGame({ peopleId: 'human', seed: 5 });
  E.startRound(a);
  const want = B.intent(a);
  check('a computer player says what it wants before it does it', want && typeof want.kind === 'string', JSON.stringify(want));
}
{ // going away for three days with a computer player beside you turns three days, and the next move brings you back
  const t = T.newTable({ seed: 12, seats: [{ peopleId: 'human', name: 'You', place: 'vale' }, { peopleId: 'dwarf', name: 'Bot', place: 'vale' }] });
  T.act(t, 0, { kind: 'orders', jobs: ['forage'] });
  const from = t.round;
  T.act(t, 0, { kind: 'away' });
  /* each day the page plays the others' day, and the last pass brings the night */
  for (let d = 0; d < 3 && t.phase === 'actions'; d++) B.playDay(T, t, 1);
  check('three days away is three nights', t.round === from + 3, `round ${from} to ${t.round}`);
  check('the orders were played at dusk', t.seats[0].town.log.some((l) => /standing orders played/.test(l.text)));
  T.act(t, 0, { kind: 'job', id: 'forage' });
  check('the first move back clears away', t.seats[0].away === false);
}

console.log(failed ? `\n${failed} check(s) failed` : '\nall world checks pass');
process.exit(failed ? 1 : 0);
