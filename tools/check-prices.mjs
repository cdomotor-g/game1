#!/usr/bin/env node
/**
 * The Trader's Eye views, checked without a browser (Good to great 6.1-6.3):
 * docs/js/prices.js reads the table's own ledger and nothing else, shows a seat
 * only the markets it has seen, and plans a trade with the very sums the table
 * plays - so a plan's price is what the trade then costs. Nothing here is a game.
 *
 *   node tools/check-prices.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = {};
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/bots.js', 'docs/js/worldgame.js', 'docs/js/prices.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { Engine: E, GameData: D, Table: T, Bots: B, WorldGame: G, Prices: P } = shim;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

{ // the ledger: one row a morning for every market, and the board's history is read off it
  const bots = G.botsFor('vale', 2, true);
  const t = T.newTable({ seed: 1, seats: bots.map((b) => ({ peopleId: b.people, name: b.name, place: b.place })) });
  for (let day = 0; day < 25 && t.phase === 'actions'; day++) for (let i = 0; i < t.seats.length; i++) B.playDay(T, t, i, () => {});
  const places = Object.keys(t.markets);
  check('every market has one ledger row a round', places.every((p) => t.ledgers[p].length === t.round && t.ledgers[p].every((r, k) => r.round === k + 1)), places.map((p) => `${p} ${t.ledgers[p].length}`).join(', '));
  /* the seat whose market has the longest-standing line */
  const seat = t.seats.findIndex((s) => t.markets[s.place].seated.length && E.ownedBuilding(s.town, 'market'));
  const home = t.seats[Math.max(0, seat)].place, b = P.board(t, Math.max(0, seat), home);
  const seatedLine = b.lines.find((l) => l.seated && l.history.length > 2);
  check('the home board is live and shows every good on its ledger', seat >= 0 && b.live && t.markets[home].seated.every((id) => b.lines.some((l) => l.id === id && l.seated)), `${t.seats[seat] && t.seats[seat].name}: ${t.markets[home].seated.length} lines`);
  if (seatedLine) {
    const rows = t.ledgers[home].filter((r) => seatedLine.id in r.bands);
    const same = rows.every((r) => seatedLine.history.find((h) => h.round === r.round).price === E.priceOf({ market: { bands: r.bands } }, seatedLine.id).base);
    check('a good\'s history is the ledger\'s prices, round by round', same, `${seatedLine.name}: ${seatedLine.history.map((h) => h.price).join(' ')}`);
    check('a good\'s move is the ledger\'s move box', seatedLine.move === t.markets[home].lastMove[seatedLine.id]);
    check('a good\'s price is the one Engine.trade charges', seatedLine.buy === E.quote(t.seats[seat].town, seatedLine.id, 1, 'buy') && seatedLine.price === E.priceOf(t.seats[seat].town, seatedLine.id).base);
  } else check('a good has been traded long enough to have a history', false);
}

{ // knowledge: a far market is unknown until a trader stands there, then frozen as last seen
  const t = T.newTable({ seed: 2, seats: [{ peopleId: 'human', name: 'A', place: 'vale' }, { peopleId: 'human', name: 'B', place: 'harbour' }] });
  for (const s of t.seats) { s.town.buildings.push({ id: 'market', uid: 'm' + s.place }); s.town.workers = 4; s.town.stock = { grain: 30, sack: 4, 'arcane-herb': 5 }; s.town.coin = 300; }
  /* seat B trades a good at its board so the harbour ledger has a line */
  check('B can trade at its own board', T.act(t, 1, { kind: 'buy', id: 'grain', qty: 1 }).ok);
  check('A knows only its own market before any trip', P.known(t, 0).map((k) => k.place).join() === 'vale');
  check('A cannot plan a sale at a market it has never seen', P.plan(t, 0, { good: 'arcane-herb', buyAt: 'vale', sellAt: 'harbour', mode: 'porter' }).why.length > 0);
  const pl = P.plan(t, 0, { good: 'grain', buyAt: 'vale', sellAt: 'harbour', mode: 'porter' });
  check('the plan says where it cannot be sold, not a guess', pl.why.some((w) => /never seen/.test(w)), pl.why.join(' '));
  const r = T.act(t, 0, { kind: 'trip', to: 'harbour', mode: 'porter', load: { 'arcane-herb': 2 } });
  check('A sends a trader', r.ok, r.lines.join(' '));
  let guard = 0;
  while (!(t.seats[0].town.trader && t.seats[0].town.trader.at === 'harbour') && guard++ < 10) { T.pass(t, 0); T.pass(t, 1); }
  const k = P.known(t, 0).find((x) => x.place === 'harbour');
  check('the trader standing there shows the far market live', k && k.live, JSON.stringify(k));
  const seenRound = t.round, seenBand = t.markets.harbour.bands.grain;
  check('A sends the trader home', T.act(t, 0, { kind: 'return' }).ok);
  T.pass(t, 0); T.pass(t, 1); T.pass(t, 0); T.pass(t, 1);
  const k2 = P.known(t, 0).find((x) => x.place === 'harbour');
  check('once the trader leaves, the far market is as last seen, with its round', k2 && !k2.live && k2.round === seenRound, JSON.stringify(k2));
  const snap = P.snapshot(t, 0, 'harbour');
  check('no hidden information: the far price is the band of the morning it was seen', snap.bands.grain === seenBand, `${snap.bands.grain} vs ${seenBand} (now ${t.markets.harbour.bands.grain})`);
  const sp = P.spread(t, 0, 'grain');
  check('the price map has both markets, with cheapest and dearest marked where they differ', sp.length === 2 && (sp[0].price === sp[1].price ? !sp.some((x) => x.cheapest || x.dearest) : sp.filter((x) => x.cheapest).length === 1 && sp.filter((x) => x.dearest).length === 1), sp.map((x) => `${x.place} ${x.price}${x.cheapest ? ' cheapest' : ''}${x.dearest ? ' dearest' : ''}`).join(', '));
  const board = P.regionBoard(sp.map((x) => x.earth));
  check('the price map finds the region board the places stand on, read off plate.geo', board && board.inside(38.585, 21.37), board ? board.id : 'none');
}

{ // the planner: its figures are the table's, and its moves are played through Table.act
  const t = T.newTable({ seed: 3, seats: [{ peopleId: 'human', name: 'A', place: 'vale' }, { peopleId: 'human', name: 'B', place: 'harbour' }] });
  for (const s of t.seats) { s.town.buildings.push({ id: 'market', uid: 'm' + s.place }); s.town.workers = 4; s.town.stock = { grain: 30, sack: 4 }; s.town.coin = 400; }
  t.seats[0].sighted.harbour = [t.round];  /* as if a trader had stood there this morning */
  t.ledgers.harbour[t.ledgers.harbour.length - 1].bands['arcane-herb'] = t.markets.harbour.bands['arcane-herb'];
  T.act(t, 0, { kind: 'buy', id: 'arcane-herb', qty: 1 });   /* seats the herb on the home ledger */
  const pl = P.plan(t, 0, { good: 'arcane-herb', buyAt: 'vale', sellAt: 'harbour', mode: 'porter', qty: 3 });
  check('a plan has days each way off the table\'s own legs', pl.daysThere === T.legsFor('vale-harbour', 'porter', 'vale', T.roadsOf(t, 'vale-harbour')) && pl.daysBack === T.legsFor('vale-harbour', 'porter', 'harbour', T.roadsOf(t, 'vale-harbour')), `${pl.daysThere} there, ${pl.daysBack} back`);
  const load = T.tripLoad('porter', pl.daysThere, { 'arcane-herb': pl.perLoad }, 0), over = T.tripLoad('porter', pl.daysThere, { 'arcane-herb': pl.perLoad + 1 }, 0);
  check('one load is as much as setOut lets a porter carry', load.weight <= load.capacity && over.weight > over.capacity, `${pl.perLoad} herb, ${load.weight} of ${load.capacity} kg`);
  check('a plan says what stops it, or nothing', Array.isArray(pl.blockers), pl.blockers.join(' '));
  const coin = t.seats[0].town.coin, gate = shim.TableEvents.tollFor(t, 'vale', { 'arcane-herb': 3 });
  const ok = pl.blockers.length === 0 && pl.moves.every((a) => T.act(t, 0, a).ok);
  check('the plan\'s one button plays its moves through Table.act', ok && t.seats[0].town.trader && t.seats[0].town.trader.pack.stock['arcane-herb'] === 3, pl.blockers.join(' '));
  check('what the plan said buying costs is what buying cost', coin - t.seats[0].town.coin === pl.buyTotal + pl.vehicle + gate, `${coin - t.seats[0].town.coin} paid, plan ${pl.buyTotal} + ${pl.vehicle}`);
  check('every risk is written in words', pl.risks.every((r) => typeof r.text === 'string' && r.text.length > 10), pl.risks.map((r) => r.kind).join(', '));
  const back = P.plan(t, 0, { good: 'arcane-herb', buyAt: 'harbour', sellAt: 'vale', mode: 'porter' });
  check('a plan the other way carries coin out and goods back', back.moves.length === 1 && back.moves[0].load.coin === back.buyTotal, JSON.stringify(back.moves));
}

console.log(failed ? `\n${failed} price check${failed === 1 ? '' : 's'} failed` : '\nall price checks pass');
process.exit(failed ? 1 : 0);
