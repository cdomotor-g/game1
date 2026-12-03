#!/usr/bin/env node
/**
 * The clock, checked against what docs/js/clock.js and data/clock.json say it
 * does (ROADMAP step 4): standing orders, days going by with nobody at the
 * table, and the safety net. Nothing here is a game.
 *
 *   node tools/check-clock.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { Engine: E, GameData: D, Table: T } = shim;
const QUIET = D.raw.clock.safetyNet.quietAfterDays;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const fresh = (seed = 11) => T.newTable({ seed, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }, { peopleId: 'human', name: 'Bo', place: 'harbour' }] });
const act = (t, i, a) => T.act(t, i, a).ok;

{ // orders are checked when they are written
  const t = fresh();
  check('an order naming no such job is refused', !act(t, 0, { kind: 'orders', jobs: ['dig-to-the-moon'] }));
  check('an order with a fractional price is refused', !act(t, 0, { kind: 'orders', sell: [{ id: 'grain', keep: 1, min: 2.5 }] }));
  check('a good order is kept', act(t, 0, { kind: 'orders', jobs: ['forage'], sell: [{ id: 'grain', keep: 10, min: 3 }] }) && t.seats[0].orders.jobs[0] === 'forage');
  check('orders may be written out of turn, as a deal is answered', T.newTable({ seed: 3, mode: 'turns' }) && act(T.newTable({ seed: 3, mode: 'turns' }), 1, { kind: 'orders', jobs: ['forage'] }));
}
{ // P-33: an away seat keeps its hours until dusk, then plays its orders
  const t = fresh();
  act(t, 0, { kind: 'orders', jobs: ['forage'] });
  act(t, 0, { kind: 'away' });
  check('going away passes for today', t.seats[0].done && t.seats[0].away);
  act(t, 1, { kind: 'pass' });
  const s = t.seats[0];
  check('night fell and a new day began', t.round === 2);
  check('at dawn the away seat still has every hour', !s.done && E.remainingEffort(s.town) === s.town.effort, `${E.remainingEffort(s.town)}h of ${s.town.effort}`);
  check('and nobody waits on it: the day is the others\'', t.mode !== 'turns' || t.turn !== 0);
  act(t, 1, { kind: 'pass' });
  check('when the others pass, dusk plays its orders', t.round === 3 && s.town.log.some((l) => l.round === 2 && /Forage/i.test(l.text)) && s.town.log.some((l) => l.round === 2 && /^Dusk/.test(l.text)));
  const full = E.remainingEffort(s.town) === s.town.effort;
  act(t, 0, { kind: 'job', id: 'forage' });
  check('a player back before dusk finds the day\'s hours unspent', full && !s.away && s.town.log.some((l) => l.round === 3 && /Forage/i.test(l.text)));
  act(t, 1, { kind: 'pass' });
  check('and once back, dusk does not play the orders over them', t.round === 3 && !s.town.log.some((l) => l.round === 3 && /^Dusk/.test(l.text)));
}
{ // calling time is dusk too
  const t = fresh();
  act(t, 0, { kind: 'orders', jobs: ['forage'] });
  act(t, 0, { kind: 'away' });
  act(t, 1, { kind: 'pass' });
  T.callTime(t);
  check('time called with an away seat still to play: its orders run and night falls', t.round === 3 && t.seats[0].town.log.some((l) => l.round === 2 && /Forage/i.test(l.text)));
}
{ // days go by with nobody at the table: the catch-up
  const t = fresh();
  act(t, 0, { kind: 'orders', jobs: ['forage'] });
  const n = T.wait(t, 3);
  check('three days turn', n === 3 && t.round === 4, `round ${t.round}`);
  check('a seat with orders worked every one of them', [1, 2, 3].every((r) => t.seats[0].town.log.some((l) => l.round === r && /Forage/i.test(l.text))));
  check('a seat without orders did nothing but eat', ![1, 2, 3].some((r) => t.seats[1].town.log.some((l) => l.round === r && /Forage/i.test(l.text))));
}
{ // the same moves and waits replay to the same game
  const run = () => { const t = fresh(21); act(t, 0, { kind: 'orders', jobs: ['forage'] }); T.wait(t, 5); return JSON.stringify(t.seats.map((s) => [s.town.stock, s.town.coin, s.town.unrest])); };
  check('a catch-up replays exactly', run() === run());
}
{ // the safety net
  const t = fresh();
  act(t, 0, { kind: 'orders', jobs: ['forage'] });
  T.wait(t, QUIET - 1);
  check(`no town is quiet after ${QUIET - 1} idle days`, !t.seats.some((s) => s.quiet));
  T.wait(t, 1);
  check(`Bo, who never moved, goes quiet after ${QUIET} days`, t.seats[1].quiet && !t.seats[0].quiet);
  T.wait(t, 1);
  check('Ada, who wrote her orders on day 1, a day later', t.seats.every((s) => s.quiet));
  const before = JSON.stringify(t.seats.map((s) => [s.town.stock, s.town.coin, s.town.workers, s.town.unrest, s.town.pending]));
  const round = t.round;
  const n = T.wait(t, 5);
  check('when every town is quiet no day turns', n === 0 && t.round === round);
  /* Bo comes back; Ada stays quiet while the days turn. */
  const ada = t.seats[0];
  act(t, 1, { kind: 'pass' });
  check('a move wakes a quiet town', !t.seats[1].quiet);
  T.wait(t, 4);
  const after = JSON.stringify([ada.town.stock, ada.town.coin, ada.town.workers, ada.town.unrest, ada.town.pending]);
  check('a quiet town does not change while the others play', after === JSON.stringify(JSON.parse(before)[0]), after);
  check('and the game goes on around it', t.round > round);
  act(t, 0, { kind: 'job', id: 'forage' });
  check('its player wakes it with a move, and it rolls that morning', !ada.quiet && ada.town.effort > 0 && ada.town.log.some((l) => /wakes/.test(l.text)));
}
{ // sell orders keep their floor
  const t = fresh();
  const town = t.seats[0].town;
  town.buildings.push({ uid: 90, id: 'market' });
  town.stock.grain = 60;
  const price = E.priceOf(town, 'grain').base;
  act(t, 0, { kind: 'orders', sell: [{ id: 'grain', keep: 25, min: price + 1 }] });
  act(t, 0, { kind: 'away' });
  act(t, 1, { kind: 'pass' });
  act(t, 1, { kind: 'pass' });
  check('a sell order under its floor sells nothing', t.round === 3 && !town.log.some((l) => /^Sold/.test(l.text)));
  act(t, 0, { kind: 'orders', sell: [{ id: 'grain', keep: 25, min: 0 }] });
  act(t, 1, { kind: 'pass' });
  check('one at or over it sells down to what it keeps', town.log.some((l) => /^Sold \d+ Grain/.test(l.text)));
}

console.log(failed ? `\n${failed} failed` : '\nall passed');
process.exit(failed ? 1 : 0);
