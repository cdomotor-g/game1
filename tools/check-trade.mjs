#!/usr/bin/env node
/**
 * Trade between players (Good to great 5.4; Law 9.1.2), checked without a
 * browser: the table's offer, accept, decline and withdraw moves; how a
 * computer player answers an offer (one fixed rule, docs/js/bots.js
 * answerOffer); two people striking a deal through tools/server.mjs, every
 * move refereed, and each page's copy agreeing with the server's; and the
 * Deals tab's drawing (docs/js/dealviews.js) on a table with offers on it.
 *
 * With --games N it also plays N games in which one computer player is given a
 * trade bias - each morning it offers its spare food to a neighbour at the
 * ledger price - and prints what that did to the scores. That part is a
 * playtest, not a check.
 *
 *   node tools/check-trade.mjs [--games 20]
 */
import { mkdtempSync, rmSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { makeServer } from './server.mjs';
import { loadTwin, fingerprint, ROOT } from './lib/twin.mjs';

const { T, B, G, D, E } = loadTwin();
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const vale = 'vale', far = D.raw.places.places.find((p) => p.id !== vale).id;
const table = (seats, o = {}) => T.newTable({ seed: o.seed || 5, mode: o.mode, seats });

{ // the moves, at one place
  const t = table([{ peopleId: 'human', name: 'Ada', place: vale }, { peopleId: 'dwarf', name: 'Bo', place: vale }, { peopleId: 'elf', name: 'Cy', place: far }]);
  const [a, b] = t.seats.map((s) => s.town);
  const coinA = a.coin, grainA = a.stock.grain || 0, grainB = b.stock.grain || 0, coinB = b.coin;
  const seated = JSON.stringify(t.markets[vale].seated), board = JSON.stringify(t.markets[vale].stock);
  let r = T.act(t, 0, { kind: 'offer', to: 1, give: { grain: 5 }, get: { coin: 12 } });
  check('an offer to a town at your place is made', r.ok && t.offers.length === 1, r.lines.join(' '));
  check('making an offer moves nothing yet', a.coin === coinA && a.stock.grain === grainA);
  r = T.act(t, 1, { kind: 'accept', offer: t.offers[0].id });
  check('accepting moves both sides at the agreed price, no spread', r.ok && a.coin === coinA + 12 && b.coin === coinB - 12 && a.stock.grain === grainA - 5 && b.stock.grain === grainB + 5, r.lines.join(' '));
  check('a deal touches no market: no ledger line is seated, no board stock moves', JSON.stringify(t.markets[vale].seated) === seated && JSON.stringify(t.markets[vale].stock) === board);
  check('an accepted offer is closed', t.offers.length === 0);

  check('an offer to a town at another place is refused (Law 9.1.2: you must reach them)', !T.act(t, 0, { kind: 'offer', to: 2, give: { grain: 1 }, get: {} }).ok);
  check('an offer to yourself is refused', !T.act(t, 0, { kind: 'offer', to: 0, give: { grain: 1 }, get: {} }).ok);
  check('nothing for nothing is refused', !T.act(t, 0, { kind: 'offer', to: 1, give: {}, get: {} }).ok);
  check('a good that does not exist is refused', !T.act(t, 0, { kind: 'offer', to: 1, give: { unobtanium: 1 }, get: {} }).ok);
  check('a part or a negative number is refused', !T.act(t, 0, { kind: 'offer', to: 1, give: { grain: 1.5 }, get: {} }).ok && !T.act(t, 0, { kind: 'offer', to: 1, give: { grain: 1 }, get: { coin: -5 } }).ok);
  check('an offer of what you do not hold is refused', !T.act(t, 0, { kind: 'offer', to: 1, give: { coin: a.coin + 1 }, get: {} }).ok);
  check('a gift is a price (R-120): something for nothing may be offered', T.act(t, 0, { kind: 'offer', to: 1, give: { coin: 1 }, get: {} }).ok);
  const gift = t.offers[0].id;

  T.act(t, 0, { kind: 'offer', to: 1, give: { grain: 2 }, get: { coin: 6 } });
  const two = t.offers[1].id;
  check('only the seat it was made to can answer it', !T.act(t, 0, { kind: 'accept', offer: two }).ok);
  check('only the seat that made it can take it back', !T.act(t, 1, { kind: 'withdraw', offer: two }).ok);
  r = T.act(t, 0, { kind: 'withdraw', offer: two });
  check('the maker takes an unanswered offer back, and nothing changes hands', r.ok && !t.offers.some((o) => o.id === two));
  check('a declined offer moves nothing', T.act(t, 1, { kind: 'decline', offer: gift }).ok && t.offers.length === 0);

  T.act(t, 0, { kind: 'offer', to: 1, give: { grain: 1 }, get: { coin: 1 } });
  a.stock.grain = 0; delete a.stock.grain;
  check('an offer whose maker no longer holds the goods cannot be accepted', !T.act(t, 1, { kind: 'accept', offer: t.offers[0].id }).ok && t.offers.length === 1);
  a.stock.grain = 10;
  T.act(t, 0, { kind: 'pass' }); T.act(t, 1, { kind: 'pass' }); T.act(t, 2, { kind: 'pass' });
  check('at nightfall an unanswered offer lapses, and both sides are told', t.round === 2 && t.offers.length === 0 && a.log.some((l) => /lapsed at nightfall/.test(l.text)) && b.log.some((l) => /lapsed at nightfall/.test(l.text)));
}

{ // whose turn: in turn play an offer is made on your turn and may be answered out of it
  const t = table([{ peopleId: 'human', name: 'Ada', place: vale }, { peopleId: 'human', name: 'Bo', place: vale }], { mode: 'turns' });
  const on = t.turn, off = 1 - on;
  check('in turn play an offer out of your turn is refused', !T.act(t, off, { kind: 'offer', to: on, give: { grain: 1 }, get: {} }).ok);
  T.act(t, on, { kind: 'offer', to: off, give: { grain: 1 }, get: { coin: 2 } });
  check('and it is answered out of the answerer\'s turn', T.act(t, off, { kind: 'accept', offer: t.offers[0].id }).ok);
}

{ // a computer player's answer: one fixed rule
  const t = table([{ peopleId: 'human', name: 'Ada', place: vale }, { peopleId: 'dwarf', name: 'Bo', place: vale }]);
  const bo = t.seats[1].town;
  bo.coin = 500; bo.stock.grain = 30;
  const p = (id) => E.priceOf({ market: t.markets[vale] }, id).base;
  const fair = p('grain') * 4;
  const ask = (give, get) => B.answerOffer(t, 1, { give, get });
  check('it takes a deal worth at least what it gives, at its own market\'s prices', ask({ grain: 4 }, { coin: fair }) === true, `4 grain for ${fair}`);
  check('it refuses one worth less', ask({ grain: 4 }, { coin: fair + 1 }) === false);
  check('it refuses what it cannot pay', ask({ grain: 4 }, { coin: bo.coin + 1 }) === false);
  check('it will not sell the food it needs', (() => { bo.stock = { grain: B.foodNeeded(bo) * 2 }; return ask({ coin: 9999 }, { grain: 1 }) === false; })());
  bo.stock = { grain: 30 };
  check('it will not drop below its tool money', (() => { bo.coin = 45; return ask({ grain: 100 }, { coin: 10 }) === false; })());
  bo.coin = 500;
  /* answered through Table.act, so it is a move the table referees and a replay plays */
  T.act(t, 0, { kind: 'offer', to: 1, give: { coin: fair }, get: { grain: 4 } });
  const moves = []; B.answerOffers(T, t, 1, (x) => moves.push(x));
  check('it answers every offer put to it as a move', moves.length === 1 && moves[0].kind === 'accept' && t.offers.length === 0, JSON.stringify(moves));
  T.act(t, 0, { kind: 'offer', to: 1, give: { coin: 1 }, get: { grain: 4 } });
  const before = t.offers.length; B.playDay(T, t, 1, () => {});
  check('its day starts by answering what is waiting', before === 1 && t.offers.length === 0);
}

/* two people strike a deal through the server; a third seat is a computer player */
const dir = mkdtempSync(join(tmpdir(), 'game1-trade-'));
const s = makeServer({ data: dir, tick: 0 });
await new Promise((ok) => s.server.listen(0, ok));
const base = `http://127.0.0.1:${s.server.address().port}`;
const call = async (method, path, body) => {
  const r = await fetch(base + path, { method, headers: { 'content-type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
  return { status: r.status, ...(await r.json()) };
};
try {
  const made = await call('POST', '/api/games', { seed: 21, seats: [
    { name: 'Ada', people: 'human', place: vale, who: 'person' },
    { name: 'Bo', people: 'dwarf', place: vale, who: 'person' },
    { name: 'Berga', people: 'dwarf', place: vale, who: 'computer' },
  ] });
  const id = made.id, code = (seat) => made.codes.find((c) => c.seat === seat).code;
  const ada = (await call('POST', `/api/games/${id}/join`, { seat: 0, code: code(0) })).token;
  const bo = (await call('POST', `/api/games/${id}/join`, { seat: 1, code: code(1) })).token;
  const srv = () => s.games.get(id).table;
  const coinA = srv().seats[0].town.coin;

  let r = await call('POST', `/api/games/${id}/move`, { token: ada, a: { kind: 'offer', to: 1, give: { grain: 3 }, get: { coin: 9 } } });
  check('server: Ada\'s offer to Bo is refereed and kept', r.ok, r.lines.join(' '));
  const offer = srv().offers[0].id;
  r = await call('POST', `/api/games/${id}/move`, { token: ada, a: { kind: 'accept', offer } });
  check('server: Ada cannot accept her own offer with her token', r.ok === false);
  r = await call('POST', `/api/games/${id}/move`, { token: bo, a: { kind: 'accept', offer } });
  check('server: Bo accepts with his own token and the coin moves', r.ok && srv().seats[0].town.coin === coinA + 9, r.lines.join(' '));
  r = await call('POST', `/api/games/${id}/move`, { token: bo, a: { kind: 'offer', to: 0, give: { grain: 1 }, get: { coin: 'lots' } } });
  check('server: a malformed deal is refused and not kept', r.ok === false);

  const before = (await call('GET', `/api/games/${id}`)).length;
  r = await call('POST', `/api/games/${id}/move`, { token: ada, a: { kind: 'offer', to: 2, give: { coin: 1 }, get: { grain: 1 } } });
  const after = await call('GET', `/api/games/${id}`);
  check('server: an offer to a computer player is answered at once, and the answer is a kept move', r.ok && after.length === before + 2 && after.moves.slice(-1)[0].s === 2 && srv().offers.length === 0, r.lines.join(' / '));

  const copy = G.replay({ ...after.setup, moves: after.moves });
  check('server: a page\'s copy, replayed from the moves, holds what the server holds after the deals', fingerprint(copy) === fingerprint(srv()));
} finally {
  s.close();
  rmSync(dir, { recursive: true, force: true });
}

{ // the Deals tab draws off a table with offers on it, and holds no rule
  const shim = { localStorage: { getItem: () => null, setItem: () => {} }, Engine: E, GameData: D, Table: T };
  shim.window = shim;
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, 'docs/js/dealviews.js'), 'utf8')} }`).call(shim, shim, undefined);
  const t = table([{ peopleId: 'human', name: 'Ada', place: vale }, { peopleId: 'dwarf', name: 'Bo', place: vale }, { peopleId: 'elf', name: 'Cy', place: far }]);
  T.act(t, 1, { kind: 'offer', to: 0, give: { grain: 2 }, get: { coin: 7 } });
  T.act(t, 0, { kind: 'offer', to: 1, give: { coin: 3 }, get: { logs: 1 } });
  const html = shim.DealViews.render({ t, me: 0, state: {}, computer: () => false });
  check('Deals: an offer made to you is shown with Accept and Decline', /Bo<\/b> offers 2 Grain/.test(html) && /data-deal="accept:/.test(html) && /data-deal="decline:/.test(html));
  check('Deals: your own offer is shown with Take it back', /data-deal="withdraw:/.test(html));
  check('Deals: the town out of reach is named, and not offered', /Out of reach today: Cy/.test(html) && !/<option value="2"/.test(html));
  check('Deals: an offer is weighed at your own market\'s prices', /at your market's prices/.test(html));
  check('Deals: nothing in the file states a price or a rule of its own', !/\b(buySpread|sellSpread|priceBands)\b/.test(readFileSync(join(ROOT, 'docs/js/dealviews.js'), 'utf8')));
}

/* ---- the playtest: one computer player with a trade bias */
const gi = process.argv.indexOf('--games');
const games = gi > 0 ? Number(process.argv[gi + 1]) || 10 : 0;
if (games) {
  const run = (seed, bias) => {
    const t = T.newTable({ seed, seats: [{ peopleId: 'human', name: 'Trader', place: vale }, { peopleId: 'dwarf', name: 'Berga', place: vale }, { peopleId: 'elf', name: 'Sylvae', place: vale }] });
    let offered = 0, struck = 0, coinIn = 0;
    for (let day = 0; day < 40 && t.phase === 'actions'; day++) {
      const round = t.round;
      if (bias) {
        /* each morning: spare food, beyond three rounds of need, offered to each neighbour in turn at the ledger price */
        const me = t.seats[0].town;
        for (const j of [1, 2]) {
          const spare = Object.keys(me.stock).find((id) => { const c = D.byId.commodity.get(id); return c && c.category === 'food' && B.foodHeld(me) - me.stock[id] >= 0 && me.stock[id] > B.foodNeeded(me) * 3; });
          if (!spare) break;
          const qty = Math.min(4, me.stock[spare] - B.foodNeeded(me) * 3);
          if (qty < 1) break;
          const price = qty * E.priceOf({ market: t.markets[vale] }, spare).base;
          if (T.act(t, 0, { kind: 'offer', to: j, give: { [spare]: qty }, get: { coin: price } }).ok) {
            offered++;
            const id = t.offers[t.offers.length - 1].id;
            B.answerOffers(T, t, j, () => {});
            if (!t.offers.some((o) => o.id === id) && me.log.some((l) => l.text.startsWith(`Deal #${id} `))) { struck++; coinIn += price; }
          }
        }
      }
      for (let i = 0; i < t.seats.length && t.round === round; i++) B.playDay(T, t, i, () => {});
    }
    const sc = T.scores(t);
    return { trader: sc[0].total, others: (sc[1].total + sc[2].total) / 2, offered, struck, coinIn, rounds: t.round };
  };
  const sum = { base: 0, bias: 0, others0: 0, others1: 0, offered: 0, struck: 0, coinIn: 0 };
  for (let k = 0; k < games; k++) {
    const a = run(100 + k, false), b = run(100 + k, true);
    sum.base += a.trader; sum.bias += b.trader; sum.others0 += a.others; sum.others1 += b.others;
    sum.offered += b.offered; sum.struck += b.struck; sum.coinIn += b.coinIn;
  }
  const avg = (x) => Math.round(x / games);
  console.log(`\nplaytest, ${games} games at the Vale, one seat with a trade bias against the same seeds without it:`);
  console.log(`  that seat's score: ${avg(sum.base)} without, ${avg(sum.bias)} with`);
  console.log(`  its two neighbours, on average: ${avg(sum.others0)} without, ${avg(sum.others1)} with`);
  console.log(`  offers made ${sum.offered}, taken ${sum.struck} (${Math.round((100 * sum.struck) / Math.max(1, sum.offered))}%), coin taken in ${sum.coinIn} - ${Math.round(sum.coinIn / games)} a game`);
}

{ // character reaches deals (Good to great 5.6, Q2.1): still one rule, each temperament weighs an offer a little differently
  const names = { steady: 'Sylvae of the Duskmere', hoarder: 'Tilly Goodbarrel', merchant: 'Ruk of the Red Road', builder: 'Berga Understone' };
  const t = table([{ peopleId: 'human', name: 'You', place: vale }].concat(Object.values(names).map((name) => ({ peopleId: 'human', name, place: vale }))));
  for (const s of t.seats) { s.town.coin = 300; }
  const seatOf = (tm) => t.seats.findIndex((s) => s.name === names[tm]);
  const takes = (tm, pays, gets) => B.answerOffer(t, seatOf(tm), { from: 0, to: seatOf(tm), give: { coin: gets }, get: { coin: pays } });
  const margin = (tm) => B.mindOf(t, seatOf(tm)).w.dealMargin;
  check('each computer player weighs an offer by its own character\'s temperament', Object.keys(names).every((tm) => B.mindOf(t, seatOf(tm)).temperament === tm), Object.keys(names).map((tm) => `${names[tm]} ${B.mindOf(t, seatOf(tm)).temperament}`).join(', '));
  check('every temperament takes a deal that gives it more than it asks', Object.keys(names).every((tm) => takes(tm, 100, Math.ceil(100 * margin(tm)) + 1)));
  check('a hoarder turns down a deal a steady player takes', takes('steady', 100, 110) && !takes('hoarder', 100, 110), `hoarder wants ${margin('hoarder')} of what it gives`);
  check('a merchant takes a deal a little under even that a steady player turns down', takes('merchant', 100, 97) && !takes('steady', 100, 97), `merchant takes ${margin('merchant')}`);
  check('nobody takes a deal under its margin', Object.keys(names).every((tm) => !takes(tm, 100, Math.floor(100 * margin(tm)) - 1)));
}

console.log(failed ? `\n${failed} check(s) failed` : '\nall trade checks pass');
process.exit(failed ? 1 : 0);
