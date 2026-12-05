#!/usr/bin/env node
/**
 * A hero's ship on the Atlas, checked against what docs/js/voyage.js says it
 * plays and the rules it cites (ADVENTURE.md step 5, GOOD-TO-GREAT 3.2): bought
 * only where a harbour stands, a course set by day and sailed each night on the
 * Atlas's own rule (docs/js/atlas.js, the copy the printed lanes are sailed
 * with), upkeep paid, storms and pirates reaching a ship at sea, a far port's
 * market opened on arrival, a monster met at sea, a wreck - and a table where
 * nobody sails rolling exactly as it did. Nothing here is a game: where a check
 * needs a harbour it stands one in the town by hand, because no opening reaches
 * one (R-133).
 *
 *   node tools/check-voyages.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/hero.js', 'docs/js/battle.js', 'docs/js/arcana.js', 'docs/js/atlas.js', 'docs/js/voyage.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { GameData: D, Table: T, Heroes: H, Voyages: V, Atlas: A } = shim;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const seats = () => [{ peopleId: 'human', name: 'Ada', place: 'harbour', character: 'berga-understone' }, { peopleId: 'human', name: 'Bo', place: 'vale', character: 'corin-vale' }];
const fresh = (seed = 16) => T.newTable({ seed, heroes: true, seats: seats() });
const harbour = (t, i = 0, coin = 600) => { const tw = t.seats[i].town; tw.buildings.push({ id: 'dock', uid: 'c1' }, { id: 'harbour', uid: 'c2' }); tw.coin += coin; };
const hero = (t, i, a) => T.act(t, i, { kind: 'hero', ...a }).ok;
const day = (t) => { for (const [i, s] of t.seats.entries()) if (!s.done) T.act(t, i, { kind: 'pass' }); };
const mode = D.raw.transport.modes.find((m) => m.id === 'ship');
const atlasMap = D.raw.maps.find((m) => m.id === D.raw.manifest.maps.main);

{ // Law 14.5.2: a ship is bought where a harbour stands
  const t = fresh();
  check('the Atlas is the main map, and it carries its winds', atlasMap && atlasMap.id === 'earth-atlas' && atlasMap.atlas.winds.hexes.length > 0);
  check('no harbour at home: no ship (Law 14.5.2)', !hero(t, 0, { do: 'buy-ship' }) && !t.seats[0].hero.ship && t.gaps.some((g) => g.kind === 'voyage-no-harbour'));
  harbour(t);
  const before = t.seats[0].town.coin;
  check('with a harbour, a ship is bought for the mode\'s price out of the town\'s purse', hero(t, 0, { do: 'buy-ship' }) && t.seats[0].town.coin === before - mode.buyCost);
  const sh = t.seats[0].hero.ship, card = D.raw.vehicles.vehicles.find((v) => v.id === sh.id);
  check('the card is a ship, and its hull, pace and hold are the card\'s (Law 14.5.1)', card.mode === 'ship' && sh.hull === card.hull && sh.pace === card.start.pace && sh.cargoKg === card.cargoCapacity);
  check('...and a second is refused', !hero(t, 0, { do: 'buy-ship' }));
  harbour(t, 1);
  t.seats[1].hero.at = 'vale';
  check('two heroes never hold the same ship card', hero(t, 1, { do: 'buy-ship' }) && t.seats[1].hero.ship.id !== sh.id);
}
{ // a course set by day, sailed each night, on the Atlas's own rule
  const t = fresh();
  harbour(t);
  hero(t, 0, { do: 'buy-ship' });
  t.seats[0].town.stock.grain = 20;
  check('goods go aboard at home', hero(t, 0, { do: 'load', id: 'grain', qty: 6 }) && t.seats[0].hero.ship.hold.grain === 6 && t.seats[0].town.stock.grain === 14);
  hero(t, 0, { do: 'carry', coin: 60 });
  const from = V.hexOfPlace('harbour'), port = V.portOf('london');
  const atlas = A.create(atlasMap).voyage({ col: from.col, row: from.row }, { col: port.col, row: port.row });
  check('a voyage starts in the true Atlas hex of the place it leaves (never typed)', from && atlasMap.rows[from.row] !== undefined);
  check('a course is set by day and nothing moves until night', hero(t, 0, { do: 'sail', to: 'london' }) && t.seats[0].hero.sea.next === 0 && t.seats[0].hero.at === null);
  check('...and the plan is the Atlas\'s own voyage, the one the printed lanes are sailed with', t.seats[0].hero.sea.hexes.length === atlas.hexes.length && t.seats[0].hero.sea.rounds === atlas.rounds);
  check('the sailing is marked as the example wind rule (P-66)', t.gaps.some((g) => g.kind === 'voyage-wind'));
  check('a hero aboard cannot walk off the ship', !hero(t, 0, { do: 'go', to: 'vale' }));
  let nights = 0, purse = t.seats[0].hero.purse;
  while (t.seats[0].hero.sea && nights < 40) { day(t); nights += 1; }
  check('she makes port in the rounds the Atlas said', nights === atlas.rounds && t.seats[0].hero.port === 'london', `${nights} vs ${atlas.rounds}`);
  check('upkeep is paid each round at sea (Law 9.7.3)', t.seats[0].hero.purse === purse - mode.upkeep * nights);
  check('arriving opens the far port\'s market', t.ports && t.ports.london && t.ports.london.market);
  purse = t.seats[0].hero.purse;
  const aboard = t.seats[0].hero.ship.hold.grain || 0;   // an event card may have taken some at sea
  check('...and the hold sells there', aboard > 0 && hero(t, 0, { do: 'sell', id: 'grain', qty: aboard }) && !t.seats[0].hero.ship.hold.grain && t.seats[0].hero.purse > purse, `${aboard} aboard`);
  check('a hero ashore at a far port cannot set out by road', !hero(t, 0, { do: 'go', to: 'vale' }));
  check('the course home is set the same way', hero(t, 0, { do: 'sail', to: 'harbour' }));
  nights = 0;
  while (t.seats[0].hero.sea && nights < 40) { day(t); nights += 1; }
  check('...and home is home: the ship lies there', H.home(t, 0) && t.seats[0].hero.ship.lies.id === 'harbour');
}
{ // the event cards reach a ship at sea
  const t = fresh();
  harbour(t);
  hero(t, 0, { do: 'buy-ship' });
  t.seats[0].town.stock.grain = 20; t.seats[0].town.stock.salt = 3;
  hero(t, 0, { do: 'load', id: 'grain', qty: 5 }); hero(t, 0, { do: 'load', id: 'salt', qty: 2 });
  hero(t, 0, { do: 'sail', to: 'lisbon' });
  day(t);
  const storm = D.raw.events.cards.find((e) => e.id === 'storms');
  V.cargo(t, storm, storm.effects.find((x) => x.type === 'cargo'));
  const left = Object.values(t.seats[0].hero.ship.hold).reduce((a, b) => a + b, 0);
  check('Storms at Sea takes half the tokens aboard, the odd one rounding up', left === 3, `${left} left of 7`);
  const v = t.seats[0].hero.sea, at = v.next;
  t.holds.push({ kind: 'block', modes: ['ship'], terrain: null, rounds: 1, places: null, from: 'storms' });
  day(t);
  check('...and a ship makes no way while it holds', t.seats[0].hero.sea.next === at);
}
{ // a monster met at sea: the ship's pace to run, the hull for a wound, a lair on the Atlas
  let met = false, hurt = false, lairAtSea = false;
  for (let seed = 1; seed < 60 && !(met && hurt); seed++) {
    const t = fresh(seed);
    harbour(t);
    hero(t, 0, { do: 'buy-ship' });
    hero(t, 0, { do: 'answer', how: 'fight' });
    hero(t, 0, { do: 'sail', to: 'lisbon' });
    const v = t.seats[0].hero.sea;
    for (const [c, r] of v.hexes.slice(1, -1)) t.lairs = [...(t.lairs || []), { id: `x${c}${r}`, name: 'Deepwater Maw', strength: 5, armour: 0, pace: 4, monster: 'deepwater-maw', route: null, hex: null, atlas: [c, r], place: null, from: 'check' }];
    for (let n = 0; n < 10 && t.seats[0].hero.sea; n++) day(t);
    const log = t.seats[0].town.log.map((l) => l.text).join('\n');
    if (/on a lair: Deepwater Maw/.test(log)) met = true;
    if (/the ship takes \d/.test(log) && /hull: \d+ of/.test(log)) hurt = true;
    lairAtSea = lairAtSea || (t.lairs || []).some((l) => l.atlas) && !H.finds(t).lairs.some((l) => l.atlas);
  }
  check('a lair on an Atlas hex attacks a ship that ends a leg there (Law 11.3.2)', met);
  check('at sea a wound walks the hull down, not the hero (Law 14.5.4.4)', hurt);
  check('a lair at sea is on the Atlas, and not drawn on the road', lairAtSea);
}
{ // Law 14.5.4.5: at 0 hull she is wrecked
  let wrecked = null;
  for (let seed = 1; seed < 200 && !wrecked; seed++) {
    const t = fresh(seed);
    harbour(t);
    hero(t, 0, { do: 'buy-ship' });
    t.seats[0].town.stock.grain = 10;
    hero(t, 0, { do: 'load', id: 'grain', qty: 4 });
    hero(t, 0, { do: 'answer', how: 'fight' });
    hero(t, 0, { do: 'sail', to: 'lisbon' });
    t.seats[0].hero.ship.hull = 1;
    const v = t.seats[0].hero.sea;
    for (const [c, r] of v.hexes.slice(1, -1)) t.lairs = [...(t.lairs || []), { id: `x${c}${r}`, name: 'Deepwater Maw', strength: 5, armour: 0, pace: 4, monster: 'deepwater-maw', route: null, hex: null, atlas: [c, r], place: null, from: 'check' }];
    for (let n = 0; n < 10 && t.seats[0].hero.sea; n++) day(t);
    if ((t.wrecks || []).length) wrecked = t;
  }
  const h = wrecked && wrecked.seats[0].hero;
  check('a ship at 0 hull is wrecked and spills her hold on the hex', wrecked && wrecked.wrecks[0].hold.grain === 4 && !h.ship);
  check('...and her hero is carried ashore to the nearest settlement (R-135)', h && !h.sea && (h.port || h.at) && wrecked.gaps.some((g) => g.kind === 'voyage-wreck'));
}
{ // a table where somebody sails rolls the same dice for everybody else
  const a = fresh(9), b = fresh(9);
  for (const t of [a, b]) harbour(t);
  hero(a, 0, { do: 'buy-ship' }); hero(a, 0, { do: 'sail', to: 'london' });
  for (let n = 0; n < 4; n++) { day(a); day(b); }
  check('a voyage moves no die but the hero\'s own', JSON.stringify(a.seats[1].town.stock) === JSON.stringify(b.seats[1].town.stock) && a.seats[1].town.coin === b.seats[1].town.coin);
}
{ // the Atlas is the board the lanes were sailed on: a course costs what the printed lane costs
  const atlas = A.create(atlasMap);
  const lane = atlasMap.commission.atlas.lanes[0];
  const p = V.plan(V.destOf(lane.ports[0]), V.destOf(lane.ports[1]));
  const q = atlas.voyage({ col: V.portOf(lane.ports[0]).col, row: V.portOf(lane.ports[0]).row }, { col: V.portOf(lane.ports[1]).col, row: V.portOf(lane.ports[1]).row });
  check('a planned course costs, step by step, what docs/js/atlas.js says', p && Math.abs(p.steps.reduce((x, y) => x + y, 0) - q.cost) < 0.02);
}

{ // what a screen reads (docs/js/atlassheet.js, ADVENTURE.md step 6): readers only, nothing in them a rule
  const t = fresh();
  check('no ship: nothing for the Atlas sheet to show', V.voyageOf(t, 0) === null);
  harbour(t);
  hero(t, 0, { do: 'buy-ship' });
  const v0 = V.voyageOf(t, 0);
  check('a ship lying at home: aboard, and goods can be stowed', v0.aboard && v0.stow && !v0.sea && v0.lies.id === 'harbour');
  const d = V.destinations(v0.lies), london = d.find((x) => x.id === 'london');
  check('the courses offered are Voyages.plan\'s, nearest first, never the hex she is in', london && london.rounds === V.plan(v0.lies, V.destOf('london')).rounds && d.every((x, k) => !k || d[k - 1].rounds <= x.rounds) && d.every((x) => x.col !== v0.lies.col || x.row !== v0.lies.row));
  hero(t, 0, { do: 'sail', to: 'london' });
  const v1 = V.voyageOf(t, 0);
  check('at sea: the course, and the rounds left as the night\'s log counts them', v1.sea && v1.sea.left === v1.sea.rounds && v1.sea.to.id === 'london' && !v1.aboard);
  let nights = 0;
  while (t.seats[0].hero.sea && nights < 40) { day(t); nights += 1; if (t.seats[0].hero.sea) check(`...night ${nights}: the rounds left never rise`, V.voyageOf(t, 0).sea.left <= v1.sea.rounds); }
  const mk = V.portMarket(t, 0);
  check('ashore at London: the quay lists every good at the engine\'s quote', mk && mk.id === 'london' && mk.rows.length === D.commodities.length && mk.rows.every((r) => r.buy >= r.sell && r.sell > 0));
  check('...trading from the hold while she lies there', mk.from === 'hold');
}

console.log(failed ? `\n${failed} voyage check${failed === 1 ? '' : 's'} failed.` : '\nAll voyage checks pass.');
process.exit(failed ? 1 : 0);
