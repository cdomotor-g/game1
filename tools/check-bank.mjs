#!/usr/bin/env node
/**
 * The bank (P-44, Law 9.6A), checked without a browser: deposit and draw out,
 * borrow and repay off the printed ladder, the chit stepping one figure every
 * Market phase, no loan once the late-game cards start, no more loans than a
 * player has chits, and the last Market phase calling every debt in - off the
 * deposit, then the purse, then goods sold to the board - with a debt still
 * unpaid barring its owner from a tie. Points never move.
 *
 *   node tools/check-bank.mjs
 */
import { loadTwin } from './lib/twin.mjs';

const { T, D, E } = loadTwin();
const R = D.rules;
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const place = D.raw.places.places[0].id;
const newT = () => T.newTable({ seed: 7, seats: [{ peopleId: 'human', name: 'Ada', place }, { peopleId: 'human', name: 'Bo', place }] });
const giveBank = (town) => town.buildings.push({ id: 'bank', uid: 'test-bank', progress: 1e9, done: true, complete: true });
const night = (t) => { for (let k = 0; k < t.seats.length; k++) if (t.phase === 'actions') T.pass(t, k); };

{
  const t = newT(), a = t.seats[0].town;
  check('no bank, no banking', !T.act(t, 0, { kind: 'borrow' }).ok);
  giveBank(a);
  check('the test bank counts as a finished bank', E.ownedBuilding(a, 'bank'));
  const c0 = a.coin;
  let r = T.act(t, 0, { kind: 'deposit', coin: 10 });
  check('deposit moves coin off the purse', r.ok && a.coin === c0 - 10 && a.bank.deposit === 10, r.lines.join(' '));
  check('cannot deposit more than the purse', !T.act(t, 0, { kind: 'deposit', coin: a.coin + 1 }).ok);
  check('cannot draw out more than is on deposit', !T.act(t, 0, { kind: 'draw-out', coin: 11 }).ok);
  r = T.act(t, 0, { kind: 'draw-out', coin: 4 });
  check('draw out moves it back', r.ok && a.coin === c0 - 6 && a.bank.deposit === 6);
  const c1 = a.coin;
  r = T.act(t, 0, { kind: 'borrow' });
  check(`a loan pays ${R.bank.loan} and puts a chit on the foot`, r.ok && a.coin === c1 + R.bank.loan && a.bank.debts.length === 1 && T.bank.owes(a.bank.debts[0]) === R.bank.ladder[0], r.lines.join(' '));
  for (let n = 1; n < R.bank.chitsEach; n++) T.act(t, 0, { kind: 'borrow' });
  check(`no more loans than ${R.bank.chitsEach} chits`, a.bank.debts.length === R.bank.chitsEach && !T.act(t, 0, { kind: 'borrow' }).ok);
  const pts = E.score(a).total;
  night(t);
  check('a Market phase steps every chit up one figure', t.round === 2 && a.bank.debts.every((d) => T.bank.owes(d) === R.bank.ladder[1]), `round ${t.round}`);
  check('a loan scores nothing and costs no points', E.score(a).total >= pts);
  a.coin = 1000;
  const c2 = a.coin;
  r = T.act(t, 0, { kind: 'repay' });
  check('repaying pays the figure the chit stands on', r.ok && a.coin === c2 - R.bank.ladder[1] && a.bank.debts.length === R.bank.chitsEach - 1, r.lines.join(' '));
}

{
  const t = newT(), a = t.seats[0].town, stop = T.bank.lendsBefore();
  giveBank(a);
  check('the bank stops lending in the late-game round', Number.isInteger(stop) && stop === D.raw.events.deck.lateGame.round);
  t.round = stop;
  check(`no loan from round ${stop}`, !T.act(t, 0, { kind: 'borrow' }).ok);
}

{ // the call: a town that can pay, and one that cannot
  const t = newT(), [a, b] = t.seats.map((s) => s.town);
  giveBank(a); giveBank(b);
  T.act(t, 0, { kind: 'borrow' }); T.act(t, 1, { kind: 'borrow' });
  a.bank.debts[0].step = R.bank.ladder.length - 2; b.bank.debts[0].step = R.bank.ladder.length - 2;
  const top = R.bank.ladder[R.bank.ladder.length - 1];
  a.coin = 0; a.bank.deposit = top + 5;
  b.coin = 3; b.bank.deposit = 0; b.stock = {};
  const pa = E.score(a).total, pb = E.score(b).total;
  t.round = R.victory.gameLengthRounds;
  night(t);
  check('the last Market phase calls every debt in', !a.bank.debts.length && !b.bank.debts.length);
  check('paid off the deposit first', a.bank.deposit === 5 && !a.bank.unpaid, `deposit ${a.bank.deposit}`);
  check('what cannot be paid is written down as unpaid', b.bank.unpaid === top - 3 && b.coin === 0, `unpaid ${b.bank.unpaid}`);
  check('no point moves on the call', E.score(a).total >= pa && E.score(b).total >= pb);
  a.points = { prosperity: 0 }; b.points = { prosperity: 0 };
  check('an unpaid debt loses the tie', T.leader(t) === 0);
  check('scores say the debt is unpaid', T.scores(t)[1].unpaid === top - 3);
}

{ // goods sold to pay the call
  const t = newT(), a = t.seats[0].town;
  giveBank(a);
  T.act(t, 0, { kind: 'borrow' });
  a.coin = 0; a.stock = { grain: 50 };
  t.round = R.victory.gameLengthRounds;
  night(t);
  check('goods are sold to the board to pay the call', !a.bank.unpaid && (a.stock.grain || 0) < 50, `grain left ${a.stock.grain}`);
}

console.log(failed ? `${failed} check(s) failed` : 'the bank plays as Law 9.6A says');
process.exit(failed ? 1 : 0);
