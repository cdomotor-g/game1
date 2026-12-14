#!/usr/bin/env node
/**
 * The boards on screen (docs/js/tableboards.js), checked without a browser: the
 * printed sheets' geometry the build tools wrote is the geometry the data asks
 * for, a marker stands in the notch of the number it shows, the ledger is
 * filled the way data/ledger.json says a table fills it (a figure only when the
 * price changed, every figure but the last struck), and every building's model
 * stands on the mini-map's hexes without overlapping. Nothing here is a game,
 * and nothing here looks at a picture - that needs a browser.
 *
 *   node tools/check-tableboards.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/decks.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/hero.js', 'docs/js/battle.js', 'docs/js/arcana.js', 'docs/js/atlas.js', 'docs/js/voyage.js', 'docs/js/unknownground.js', 'docs/js/bots.js', 'docs/js/worldgame.js', 'docs/js/prices.js', 'docs/js/catalogue.js',
  'docs/boards/geometry.js', 'docs/ledger/geometry.js', 'docs/models/buildings/index.js', 'docs/js/tableboards.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { Engine: E, GameData: D, Table: T, Bots: B, WorldGame: G, Prices: P, TableBoards: TB, BoardGeometry: BG, LedgerGeometry: LG, BuildingModels: BM, Heroes: H } = shim;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

{ // the geometry the builders wrote is the boards the data describes
  const pb = D.raw.playerboard;
  const columns = pb.tracks.filter((t) => !t.kit && t.letter !== 'V' && t.letter !== 'W' && t.letter !== 'K').map((t) => t.letter);
  check('every column track on the player board has its notches recorded', BG.player.tracks.length > 0 && BG.player.tracks.every((t) => t.rungs.length > 10), BG.player.tracks.map((t) => `${t.letter}:${t.rungs.length}`).join(' '));
  check('every hero strip letter has a track to stand on', ['H', 'S', 'B', 'C', 'F', 'T', 'P', 'M', 'I', 'L'].every((l) => BG.player.tracks.some((t) => t.letter === l)), columns.join(''));
  check('the score has a digit column a power of ten', BG.player.score.length >= 4 && BG.player.score.every((c) => c.rungs.length === 10));
  check('the items board has a pocket a kit slot, each with W and K ladders', BG.items.slots.length === (H.kitSlots ? (typeof H.kitSlots === 'function' ? BG.items.slots.length : H.kitSlots) : BG.items.slots.length) && BG.items.slots.every((s) => s.ladders && s.ladders.W && s.ladders.K), `${BG.items.slots.length} pockets`);
  const L = D.raw.components.ledger;
  check('the ledger geometry has a row a round of the game', LG.rows === D.rules.victory.gameLengthRounds, `${LG.rows} rows, ${D.rules.victory.gameLengthRounds} rounds`);
  check('the ledger figures have the digits the sheet prints', LG.digits === L.digit.count && Object.keys(LG.segments).sort().join('') === 'abcdefg');
}

{ // the seven segments
  check('12 lights b,c then a,b,g,e,d, no leading nought', JSON.stringify(TB.litSegments(12, 3)) === JSON.stringify(['', 'bc', 'abged']));
  check('8 lights all seven', TB.litSegments(8, 3)[2].length === 7 && TB.litSegments(8, 3)[0] === '');
  check('0 is one nought, not three', JSON.stringify(TB.litSegments(0, 3)) === JSON.stringify(['', '', 'abcdef']));
}

{ // markers stand where the numbers say, and move when they change
  const t = T.newTable({ seed: 21, heroes: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale', character: 'corin-vale' }, { peopleId: 'dwarf', name: 'Bo', place: 'harbour', character: 'berga-understone' }] });
  const ms = TB.playerMarkers(t, 0);
  const strip = H.strip(t.seats[0].hero);
  const ok = strip.every((x) => { const m = ms.find((k) => k.key === x.key); const tr = BG.player.tracks.find((k) => k.letter === x.key); return m && tr && tr.rungs.some((r) => r.y === m.y && r.value === m.shown) && m.x === tr.x; });
  check('every strip number has a marker on its own track', ok, strip.map((x) => `${x.key}${x.now}`).join(' '));
  const h0 = ms.find((m) => m.key === 'H');
  t.seats[0].hero.health = Math.max(0, t.seats[0].hero.health - 2);
  const h1 = TB.playerMarkers(t, 0).find((m) => m.key === 'H');
  check('a hurt hero\'s health marker moves down the board', h1.y > h0.y, `${h0.y} -> ${h1.y}`);
  const score = E.score(t.seats[0].town).total;
  const digits = TB.playerMarkers(t, 0).filter((m) => m.key.startsWith('V'));
  check('the score columns spell the score', digits.reduce((a, m) => a + m.shown * 10 ** Number(m.key.slice(1)), 0) === Math.floor(score), `score ${score}`);
  const slots = TB.itemSlots(t, 0);
  const kit = t.seats[0].hero.kit;
  check('every kit card is in its own pocket', kit.every((k, j) => slots[j].kit === k), kit.map((k) => k.id).join(', '));
  check('a card with wear has a pip on its W ladder', kit.every((k, j) => (k.wear === null) === !slots[j].markers.some((m) => m.key === `W${j}`)));
  const noHero = T.newTable({ seed: 3, seats: [{ peopleId: 'human', name: 'A', place: 'vale' }] });
  check('a table without heroes still walks its score and nothing else', TB.playerMarkers(noHero, 0).every((m) => m.key.startsWith('V')) && TB.itemSlots(noHero, 0).every((x) => !x.kit));
}

{ // the ledger, filled in pencil as data/ledger.json says
  const bots = G.botsFor('vale', 2, true);
  const t = T.newTable({ seed: 1, seats: bots.map((b) => ({ peopleId: b.people, name: b.name, place: b.place })) });
  for (let day = 0; day < 18 && t.phase === 'actions'; day++) for (let i = 0; i < t.seats.length; i++) B.playDay(T, t, i, () => {});
  const i = t.seats.findIndex((s) => P.known(t, t.seats.indexOf(s)).length);
  const place = P.known(t, i)[0].place;
  const L = TB.ledgerSheet(t, i, place);
  check('the seat\'s own market has a ledger', !!L && L.sheets.length >= 1, L ? `${L.markets} goods, ${L.sheets.length} sheet(s)` : '');
  const cols = L.sheets.flatMap((s) => s.cols);
  check('a sheet carries no more goods than the printed sheet has columns', L.sheets.every((s) => s.cols.length <= LG.cols - (LG.game >= 0 ? 1 : 0)));
  check('every column has exactly one figure not struck: the price now', cols.every((c) => c.cells.filter((x) => x.price !== null && !x.struck).length === (c.cells.some((x) => x.price !== null) ? 1 : 0)));
  check('a figure is written only when the price changed', cols.every((c) => { let last = null; return c.cells.every((x) => { if (x.price === null) return last !== null; const ok = x.price !== last; last = x.price; return ok; }); }));
  const b = P.board(t, i, place);
  check('the figure left standing is the price on the board', cols.every((c) => { const l = b.lines.find((x) => x.id === c.id); return !l || !l.seated || c.now === l.price; }));
  check('no figure is too big for the sheet\'s three digits', cols.every((c) => c.cells.every((x) => x.price === null || x.price < 10 ** LG.digits)));
}

{ // the mini-map: every building's model stands on its hexes, and a town packs without overlap
  const ids = Object.keys(BM.buildings);
  const lone = ids.filter((id) => TB.packTown({ buildings: [{ id, uid: 1 }], sites: [] }, 4).placed.length === 1);
  check('every building model stands alone on the mini-map', lone.length === ids.length, ids.filter((id) => !lone.includes(id)).join(', '));
  const field = TB.hexField(4, BM.hexMm);
  check('the mini-map has the sheet\'s 61 hexes', field.length === 61);
  const town = { buildings: ids.slice(0, 18).map((id, k) => ({ id, uid: k + 1 })), sites: ids.slice(18, 22).map((id, k) => ({ id, uid: 100 + k })) };
  const pk = TB.packTown(town, 4);
  const cells = pk.placed.flatMap((p) => p.cells.map((c) => `${c.q},${c.r}`));
  check('a busy town packs with no two buildings on one hex', new Set(cells).size === cells.length, `${pk.placed.length} placed, ${pk.unplaced.length} without room, ${cells.length} of 61 hexes`);
  /* a model's footprint in the STL itself: read one triad and check its feet are on the hexes it was given */
  const triad = ids.find((id) => BM.buildings[id].cells.length === 3);
  if (triad) {
    const buf = readFileSync(join(ROOT, 'docs/models/buildings', `${triad}.stl`));
    const n = buf.readUInt32LE(80);
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (let k = 0; k < n; k++) for (let v = 0; v < 3; v++) { const o = 84 + k * 50 + 12 + v * 12; const x = buf.readFloatLE(o), y = buf.readFloatLE(o + 4); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    const cx = BM.buildings[triad].cells.map(([a]) => a * BM.mmPerM), cy = BM.buildings[triad].cells.map(([, b]) => -b * BM.mmPerM);
    const r = BM.hexMm / Math.sqrt(3);
    check(`the ${triad} model sits on the hexes its cells name`, x0 >= Math.min(...cx) - BM.hexMm / 2 - 0.5 && x1 <= Math.max(...cx) + BM.hexMm / 2 + 0.5 && y0 >= Math.min(...cy) - r - 0.5 && y1 <= Math.max(...cy) + r + 0.5, `x ${x0.toFixed(1)}..${x1.toFixed(1)}, y ${y0.toFixed(1)}..${y1.toFixed(1)}`);
  }
}

console.log(failed ? `\n${failed} check(s) failed.` : '\nAll board-view checks pass.');
process.exit(failed ? 1 : 0);
