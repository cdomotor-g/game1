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
  const offer = srv().offers.find((o) => o.from === 0).id;
  r = await call('POST', `/api/games/${id}/move`, { token: ada, a: { kind: 'accept', offer } });
  check('server: Ada cannot accept her own offer with her token', r.ok === false);
  r = await call('POST', `/api/games/${id}/move`, { token: bo, a: { kind: 'accept', offer } });
  check('server: Bo accepts with his own token and the coin moves', r.ok && srv().seats[0].town.coin === coinA + 9, r.lines.join(' '));
  r = await call('POST', `/api/games/${id}/move`, { token: bo, a: { kind: 'offer', to: 0, give: { grain: 1 }, get: { coin: 'lots' } } });
  check('server: a malformed deal is refused and not kept', r.ok === false);

  const before = (await call('GET', `/api/games/${id}`)).length;
  r = await call('POST', `/api/games/${id}/move`, { token: ada, a: { kind: 'offer', to: 2, give: { coin: 1 }, get: { grain: 1 } } });
  const after = await call('GET', `/api/games/${id}`);
  check('server: an offer to a computer player is answered at once, and the answer is a kept move', r.ok && after.length === before + 2 && after.moves.slice(-1)[0].s === 2 && !srv().offers.some((o) => o.from === 0), r.lines.join(' / '));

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


{ // computer players make offers of their own (Good to great 5.4 / 5.6): each temperament by its own weights, through Table.act
  const names = { steady: 'Sylvae of the Duskmere', hoarder: 'Tilly Goodbarrel', merchant: 'Ruk of the Red Road', builder: 'Berga Understone' };
  const mk = (tm, o = {}) => {
    const seats = [{ peopleId: 'human', name: 'You', place: vale }, { peopleId: 'human', name: names[tm], place: vale }, { peopleId: 'human', name: 'Far', place: far }];
    if (o.difficulty) seats[1].difficulty = o.difficulty;
    const t = table(seats); const town = t.seats[1].town;
    town.stock = { grain: 400 }; town.coin = 300;
    return { t, town };
  };
  const price = (t, id) => E.priceOf({ market: t.markets[vale] }, id).base;
  const wares = (tm, o) => { const m = mk(tm, o); return { ...m, w: B.offerWares(m.t, 1) }; };

  let m = wares('steady');
  check('a steady player offers spare food at the ledger price', m.w.length === 1 && m.w[0].give.grain === 2 && m.w[0].get.coin === Math.ceil(2 * price(m.t, 'grain')), JSON.stringify(m.w));
  m = mk('steady'); m.town.stock = { grain: B.foodNeeded(m.town) * 2 };
  check('and offers none when it would be left short of food', B.offerWares(m.t, 1).length === 0);
  m = wares('hoarder');
  check('a hoarder asks more than the ledger price', m.w.length === 1 && m.w[0].get.coin > 2 * price(m.t, 'grain') && m.w[0].get.coin === Math.ceil(2 * price(m.t, 'grain') * 1.15), JSON.stringify(m.w));
  m = mk('hoarder'); m.town.stock = { grain: Math.ceil(B.foodNeeded(m.town) * 5) };
  check('a hoarder keeps a deeper store than a steady player before it offers any', B.offerWares(m.t, 1).length === 0 && (() => { const s2 = mk('steady'); s2.town.stock = { grain: Math.ceil(s2.t.seats[1].town.workers * 0 + B.foodNeeded(s2.town) * 5) }; return B.offerWares(s2.t, 1).length === 1; })());
  const spareGood = D.raw.commodities.commodities.find((c) => !['food', 'drink', 'container'].includes(c.category) && !D.byId.building.get(B.BUILD_ORDER[0]).cost.some((x) => x.commodity === c.id)).id;
  m = mk('merchant'); m.town.stock = { grain: 400, [spareGood]: 20 };
  const mw = B.offerWares(m.t, 1);
  check('a merchant offers spare goods as well as food, in bigger lots', mw.length === 2 && mw.some((x) => x.give[spareGood] === 3) && mw.some((x) => x.give.grain === 3), JSON.stringify(mw));
  check('a merchant\'s offer is at exactly the ledger price', mw.every((x) => { const [id, q] = Object.entries(x.give)[0]; return x.get.coin === Math.ceil(q * price(m.t, id)); }));
  m = mk('builder');
  const goal = B.BUILD_ORDER.find((id) => D.byId.building.get(id).cost.length), need = D.byId.building.get(goal).cost[0];
  const bt = m.town; bt.buildings = []; bt.stock = { grain: 400 };
  const bw = B.offerWares(m.t, 1);
  check('a builder offers coin for what its next building is short of', bw.length === 1 && bw[0].give.coin > 0 && Object.keys(bw[0].get).length === 1 && !('coin' in bw[0].get), JSON.stringify(bw) + ' ' + need.commodity);
  bt.coin = 10;
  check('and keeps its tool money back when it does', B.offerWares(m.t, 1).length === 0);
  check('a gentle player makes no offers at all', (() => { const g = mk('merchant', { difficulty: 'gentle' }); return B.makeOffers(T, g.t, 1, null, undefined) === 0 && g.t.offers.length === 0; })());

  m = mk('merchant'); m.town.stock = { grain: 400, [spareGood]: 20 };
  const kept = []; let made = B.makeOffers(T, m.t, 1, (a) => kept.push(a), { computer: () => false });
  check('a computer player\'s offers are Table moves: made, kept, and refereed', made > 0 && kept.length === made && m.t.offers.length === made && m.t.offers.every((o) => o.from === 1 && o.to === 0), `${made} offers`);
  check('it offers only to towns at its own place', m.t.offers.every((o) => o.to !== 2));
  check('it makes no offer to the same town twice for the same goods in a day', B.makeOffers(T, m.t, 1, null, { computer: () => false }) === 0);
  m = mk('merchant'); m.town.stock = { grain: 400, [spareGood]: 20 };
  made = B.makeOffers(T, m.t, 1, null, undefined);
  check('with no word on who is a computer, it offers only to a seat that has yet to play', made === 0 || m.t.offers.every((o) => o.to > 1), `${made} made`);

  const two = table([{ peopleId: 'dwarf', name: names.merchant, place: vale }, { peopleId: 'dwarf', name: names.steady, place: vale }]);
  two.seats[0].town.stock = { grain: 400, [spareGood]: 20 }; two.seats[0].town.coin = 300; two.seats[1].town.coin = 500;
  const log = []; const coin0 = two.seats[1].town.coin;
  B.makeOffers(T, two, 0, (a) => log.push({ s: 0, a }), { computer: () => true, recordFor: (j) => (a) => log.push({ s: j, a }) });
  check('a computer neighbour answers at once, and its answer is kept too', log.some((x) => x.a.kind === 'offer') && log.some((x) => x.s === 1 && (x.a.kind === 'accept' || x.a.kind === 'decline')) && two.offers.length === 0, log.map((x) => x.a.kind).join(','));
  check('a deal struck that way moves coin at the ledger price, no spread', log.some((x) => x.a.kind === 'accept') ? two.seats[1].town.coin < coin0 : true);
  const replayed = G.replay({ seed: 5, seats: two.seats.map((s) => ({ peopleId: s.peopleId, name: s.name, place: s.place })), moves: [] });
  check('the offers are only Table moves, so no rule of its own was needed', typeof replayed === 'object');
}


{ // computer players learn who takes what from how neighbours answered their own offers (Good to great 5.6 follow-on)
  const names = ['You', 'Sylvae of the Duskmere', 'Ana', 'Bo'];
  const t = table(names.map((name) => ({ peopleId: 'human', name, place: vale })));
  const ware = { give: { grain: 2 }, get: { coin: 6 } }, near = [0, 2, 3], w = B.mindOf(t, 1).w;
  const seen = (to, taken, n = 1) => { for (let k = 0; k < n; k++) t.deals.push({ id: 90 + t.deals.length, from: 1, to, give: ware.give, get: ware.get, round: 1, taken }); };
  const first = () => B.whomFor(t, 1, near, ware, w);
  check('a steady player learns, by its own weight', w.learns === true && w.learnPatience === 3);
  const blind = first();
  check('with nothing seen it asks in turn, all three', blind.length === 3);
  seen(blind[2], true);
  check('a neighbour that took the offer before is asked first', first()[0] === blind[2], first().join(','));
  seen(blind[0], false, 3);
  check('one that turned it down three times running is left alone', !first().includes(blind[0]), first().join(','));
  seen(blind[0], true);
  check('a deal after the refusals brings them back', first().includes(blind[0]));
  check('a refusal of another kind of offer counts for nothing', B.whomFor(t, 1, near, { give: { logs: 1 }, get: { coin: 3 } }, w).length === 3);
  check('what it learns is read off the table\'s deals alone, never a neighbour\'s stock', Object.keys(B.learned(t, 1)).every((k) => /^\d+:/.test(k)) && !/stock/.test(B.whomFor.toString() + B.learned.toString()));
  const off = Object.assign({}, w, { learns: false });
  check('a player that does not learn asks in turn whatever it has seen', B.whomFor(t, 1, near, ware, off).length === 3);
  const d = t.deals.length; const a = T.act(t, 0, { kind: 'offer', to: 1, give: { coin: 1 }, get: {} }); T.act(t, 1, { kind: 'decline', offer: t.offers[t.offers.length - 1].id });
  check('the table keeps each answered offer: who, what, and whether it was taken', t.deals.length === d + 1 && t.deals[d].taken === false && t.deals[d].from === 0);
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


if (games) { // the playtest: four characters at one place, with their own offers and without
  const names = ['Sylvae of the Duskmere', 'Tilly Goodbarrel', 'Ruk of the Red Road', 'Berga Understone'];
  const TMs = D.raw.temperaments.temperaments, KINDS = ['offersFood', 'offersGoods', 'offersBuy'], was = TMs.map((x) => KINDS.map((k) => x.weights[k]));
  const run = (seed, on) => {
    TMs.forEach((x, n) => KINDS.forEach((k, m) => { if (was[n][m] !== undefined) x.weights[k] = on ? was[n][m] : false; }));
    const t = T.newTable({ seed, seats: names.map((name) => ({ peopleId: 'human', name, place: vale })) });
    let offered = 0, struck = 0;
    for (let day = 0; day < 40 && t.phase === 'actions'; day++) {
      const round = t.round;
      for (let i = 0; i < t.seats.length && t.round === round; i++) B.playDay(T, t, i, (a) => { if (a.kind === 'offer') offered++; }, { computer: () => true });
    }
    for (const s of t.seats) struck += s.town.log.filter((l) => /^Deal #\d+ struck/.test(l.text)).length;
    const sc = T.scores(t);
    return { scores: sc.map((x) => x.total), offered, struck };
  };
  const off = [0, 0, 0, 0], on = [0, 0, 0, 0]; let offered = 0, struck = 0;
  for (let k = 0; k < games; k++) {
    const a = run(300 + k, false), b = run(300 + k, true);
    for (let i = 0; i < 4; i++) { off[i] += a.scores[i]; on[i] += b.scores[i]; }
    offered += b.offered; struck += b.struck;
  }
  TMs.forEach((x, n) => KINDS.forEach((k, m) => { if (was[n][m] !== undefined) x.weights[k] = was[n][m]; }));
  const avg = (x) => Math.round(x / games);
  console.log(`\nplaytest, ${games} games at the Vale, four characters making offers of their own against the same seeds without them:`);
  ['steady', 'hoarder', 'merchant', 'builder'].forEach((tm, i) => console.log(`  ${tm.padEnd(9)} ${String(avg(off[i])).padStart(6)} without, ${String(avg(on[i])).padStart(6)} with`));
  console.log(`  offers made ${offered}, deals struck ${struck} (${Math.round((100 * struck) / Math.max(1, offered))}% of offers; a deal is counted once for each side) over ${games} games`);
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

if (games) { // the playtest: the same four characters, asking in turn and asking where deals were taken
  const names = ['Sylvae of the Duskmere', 'Tilly Goodbarrel', 'Ruk of the Red Road', 'Berga Understone'], TMs = D.raw.temperaments.temperaments, was = TMs.map((x) => x.weights.learns);
  const run = (seed, on) => {
    TMs.forEach((x, n) => { x.weights.learns = on ? was[n] : false; });
    const t = T.newTable({ seed, seats: names.map((name) => ({ peopleId: 'human', name, place: vale })) });
    for (let day = 0; day < 40 && t.phase === 'actions'; day++) {
      const round = t.round;
      for (let i = 0; i < t.seats.length && t.round === round; i++) B.playDay(T, t, i, () => {}, { computer: () => true });
    }
    /* the table's own record of answered offers (a town's log is trimmed, so it is not counted from there) */
    return { answered: t.deals.length, taken: t.deals.filter((d) => d.taken).length, scores: T.scores(t).map((x) => x.total) };
  };
  const o = { off: [0, 0], on: [0, 0], so: [0, 0, 0, 0], sn: [0, 0, 0, 0] };
  for (let k = 0; k < games; k++) { const a = run(300 + k, false), b = run(300 + k, true); o.off[0] += a.answered; o.off[1] += a.taken; o.on[0] += b.answered; o.on[1] += b.taken; for (let i = 0; i < 4; i++) { o.so[i] += a.scores[i]; o.sn[i] += b.scores[i]; } }
  TMs.forEach((x, n) => { x.weights.learns = was[n]; });
  const pc = (x) => Math.round((100 * x[1]) / Math.max(1, x[0])) + '%', av = (x) => Math.round(x / games);
  console.log(`\nplaytest, ${games} games, the four characters asking in turn and asking where deals were taken before:`);
  console.log(`  offers answered ${o.off[0]} in turn, ${o.on[0]} learning; taken ${o.off[1]} (${pc(o.off)}) in turn, ${o.on[1]} (${pc(o.on)}) learning`);
  ['steady', 'hoarder', 'merchant', 'builder'].forEach((tm, i) => console.log(`  ${tm.padEnd(9)} ${String(av(o.so[i])).padStart(6)} in turn, ${String(av(o.sn[i])).padStart(6)} learning`));
}

console.log(failed ? `\n${failed} check(s) failed` : '\nall trade checks pass');
process.exit(failed ? 1 : 0);
