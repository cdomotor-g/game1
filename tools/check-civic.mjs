#!/usr/bin/env node
/**
 * The lighthouse, the observatory, the stables and the theatre (Law 6.6),
 * checked without a browser: each job is done once a round and refused when it
 * would do nothing; the lamp sends a boat on through the night and keeps its
 * cargo in Storms at Sea, for a trader's boat and for a hero's ship, and only
 * within its reach; the night watch reads the top event card and leaves it
 * there; a fresh team shortens one trip and is then used; stalls take no
 * pasture room; and a play clears the unrest a monster does not hold up.
 *
 *   node tools/check-civic.mjs
 */
import { loadTwin } from './lib/twin.mjs';

const { T, D, E, TE, V } = loadTwin();
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${!ok && extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const B = (id) => D.byId.building.get(id);
const table = (place, other = place, more = {}) => T.newTable({ seed: 7, transport: true, seats: [{ peopleId: 'human', name: 'Ada', place, ...more.seat }, { peopleId: 'human', name: 'Bo', place: other, ...more.seat2 }], ...more.table });
const give = (town, ...ids) => ids.forEach((id, k) => town.buildings.push({ id, uid: `test-${id}-${k}`, progress: 1e9, done: true, complete: true }));
const job = (t, id) => { const town = t.seats[0].town, n = town.log.length; const r = T.act(t, 0, { kind: 'job', id }); return { ok: r.ok, text: town.log.slice(n).map((l) => l.text).join(' ') }; };
const night = (t) => { for (let k = 0; k < t.seats.length; k++) if (t.phase === 'actions' && !t.seats[k].done) T.pass(t, k); };
const why = (t, id) => { const j = E.jobs(t.seats[0].town).find((x) => x.recipe.id === id); return j ? j.blockers.join('; ') : 'no such job'; };

{ // each is a building like any other, with one job of its own
  for (const [id, r] of [['lighthouse', 'tend-light'], ['observatory', 'night-watch'], ['stables', 'swap-team'], ['theatre', 'put-on-play']]) {
    const at = D.raw.recipes.recipes.filter((x) => x.site && x.site.building === id);
    check(`the ${id} has one job, ${r}`, B(id) && at.length === 1 && at[0].id === r && !!at[0].does);
  }
}

{ // the built room's door is on the side its sculpted model's door is, so the town turns both to the path
  for (const id of ['lighthouse', 'observatory', 'stables', 'theatre']) {
    const room = B(id).model.parts.find((p) => (p.part === 'hall' || p.part === 'tower') && p.doors !== 0), hero = D.raw.components.buildingModel.heroes.models[B(id).hero];
    check(`the ${id}'s room and its model have their door on the same side`, !!room && !!hero && (room.turn || 0) === (hero.turn || 0));
  }
}

{ // the observatory
  const t = table('athens'), a = t.seats[0].town;
  give(a, 'observatory');
  const deck = t.events.deck, top = deck[deck.length - 1], size = deck.length;
  const r = job(t, 'night-watch');
  check('a night watch names the top event card', r.ok && r.text.includes(D.byId.card.get(top).name), r.text || why(t, 'night-watch'));
  check('...and puts it back on top', deck.length === size && deck[deck.length - 1] === top);
  check('...once a round', !job(t, 'night-watch').ok);
}

{ // the theatre
  const t = table('athens'), a = t.seats[0].town;
  give(a, 'theatre'); a.stock.cloth = 3;
  check('no play in a town with no unrest', !job(t, 'put-on-play').ok && a.stock.cloth === 3);
  a.unrest = 4;
  const r = job(t, 'put-on-play');
  check('a play clears all the unrest for 1 cloth', r.ok && a.unrest === 0 && a.stock.cloth === 2, r.text || why(t, 'put-on-play'));
  a.unrest = 2;
  check('...once a round', !job(t, 'put-on-play').ok && a.unrest === 2);
  const u = table('athens'), b = u.seats[0].town;
  give(b, 'theatre'); b.stock.cloth = 2; b.unrest = 5; b.thralls = [{ name: 'a troll', unrest: 2 }];
  job(u, 'put-on-play');
  check("...but not what an enslaved monster holds up", b.unrest === 2, `${b.unrest}`);
}

{ // the stables: a fresh team, and stalls
  const t = table('vale', 'harbour'), a = t.seats[0].town;
  give(a, 'stables', 'pasture');
  check('no fresh team with no horse or donkey', !job(t, 'swap-team').ok);
  const room = E.pastureRoom(a), stalls = B('stables').stalls;
  a.stock.horse = 2; a.stock.donkey = stalls - 2;
  check(`${stalls} horses and donkeys in stalls take no pasture room`, E.pastureRoom(a) === room, `${E.pastureRoom(a)} of ${room}`);
  a.stock.horse += 1;
  check('...and the next one does', E.pastureRoom(a) === room - 1);
  a.stock.sheep = 2;
  check('...as a sheep always does', E.pastureRoom(a) === room - 3);
  const plan = (o) => T.planLegs('vale-harbour', 'cart', 'vale', undefined, o).map((l) => l.length);
  const plain = plan({}), fresh = plan({ firstPace: B('stables').relay.addsPace });
  check('a fresh team lengthens the first day, and no other', fresh[0] >= plain[0] && fresh.reduce((n, x) => n + x, 0) === plain.reduce((n, x) => n + x, 0) && fresh.length <= plain.length, `${plain} / ${fresh}`);
  let shorter = false;
  for (const r of D.raw.places.routes) for (const m of B('stables').relay.modes) {
    const n = T.planLegs(r.id, m, r.between[0]), f = n && T.planLegs(r.id, m, r.between[0], undefined, { firstPace: 1 });
    if (n && f && f[0].length > n[0].length) shorter = true;
    if (n && f && f.length > n.length) check(`a fresh team never makes ${r.id} longer`, false);
  }
  check('...and on some road that is a hex further', shorter);
  a.stock.grain = 2;
  const r = job(t, 'swap-team');
  check('the team is swapped', r.ok, r.text || why(t, 'swap-team'));
  check('...once a round', !job(t, 'swap-team').ok);
}

{ // the lighthouse, and a trader's boat
  const route = D.raw.places.routes.find((r) => r.id === 'naples-pompeii');
  const sail = (lit, hexes) => {
    const t = table('naples', 'rome'), a = t.seats[0].town;
    give(a, 'lighthouse', 'dock', 'harbour');
    if (lit) { const r = job(t, 'tend-light'); if (!r.ok) check('the lamp can be lit', false, why(t, 'tend-light')); }
    /* one hex a day, so that where each night ends is plain */
    a.trader = { mode: 'ship', route: route.id, seat: 0, from: 'naples', to: 'pompeii', at: null, legsLeft: route.ground.length, plan: route.ground.map((_, h) => [route.between[0] === 'naples' ? h : route.ground.length - 1 - h]), progress: 0, pack: { stock: { grain: 6 }, coin: 0 }, escort: null, packaging: [] };
    a.trader.legsLeft -= hexes;
    return { t, a };
  };
  const reach = B('lighthouse').light.hexes;
  const made = (x) => { const tr = x.a.trader, before = tr.legsLeft; x.t.lairs = []; night(x.t); return before - (x.a.trader === tr ? tr.legsLeft : before); };
  check('the lighthouse must stand by the sea', B('lighthouse').waterside === 'sea');
  const dark = sail(false, 0), lit = sail(true, 0), far = sail(true, reach);
  check('a lit lamp is once a round', !job(lit.t, 'tend-light').ok);
  check('the lamp lit this round reaches its own boat in port, and out to its reach', TE.inLight(lit.t, 0, lit.a.trader) && TE.inLight(far.t, 0, far.a.trader));
  const past = sail(true, reach + 1);
  check('...and not a hex further', !TE.inLight(past.t, 0, past.a.trader));
  check('a dark lamp reaches nothing', !TE.inLight(dark.t, 0, dark.a.trader));
  check('no light: one leg a night', made(dark) === 1);
  check('the light: a second leg the same night', made(lit) === 2, lit.a.log.slice(-4).map((l) => l.text).join(' '));

  const storm = D.byId.card.get('storms'), fx = storm.effects.find((x) => x.type === 'cargo');
  check('Storms at Sea is the card the lamp spares cargo from', B('lighthouse').light.spares.includes('storms') && !!fx);
  const after = (x, rounds) => { x.t.round += rounds; x.t.seats.forEach((s) => { s.town.round = x.t.round; }); TE.resolve(x.t, storm, { drawer: 0, drawerIndex: 0, hit: [0, 1], reach: ['naples', 'rome'], region: null, gap: () => {}, note: () => {} }); return x.a.trader.pack.stock.grain; };
  check('a storm takes half the cargo of a boat with no light', after(sail(false, 1), 1) === 3);
  check('...and none from one within reach of a lamp lit the night before', after(sail(true, 1), 1) === 6);
  check('...but the lamp is out by the round after', after(sail(true, 1), 2) === 3);
}

{ // the lighthouse, and a hero's ship on the Atlas
  const go = (lit) => {
    const t = table('harbour', 'vale', { table: { heroes: true, seed: 16 }, seat: { character: 'berga-understone' }, seat2: { character: 'corin-vale' } }), a = t.seats[0].town, h = t.seats[0].hero;
    give(a, 'dock', 'harbour', 'lighthouse'); a.coin += 600; a.stock.grain = 10;
    const act = (x) => T.act(t, 0, { kind: 'hero', ...x }).ok;
    act({ do: 'buy-ship' }); act({ do: 'load', id: 'grain', qty: 6 }); act({ do: 'sail', to: 'london' });
    if (lit) (a.civic = a.civic || {}).light = t.round;
    const storm = D.byId.card.get('storms'), fx = storm.effects.find((x) => x.type === 'cargo');
    V.cargo(t, storm, fx);
    const left = h.ship.hold.grain;
    h.sea.made = 0; V.night(t, () => {});
    return { left, made: h.sea ? h.sea.made : Infinity, log: a.log.map((l) => l.text).join(' ') };
  };
  const dark = go(false), lit = go(true);
  check("a hero's ship by the light keeps her cargo in the storm, and not without it", lit.left === 6 && dark.left === 3, `${lit.left} / ${dark.left}`);
  check('...and sails on through the night', lit.log.includes('sails on through the night') && !dark.log.includes('sails on through the night'));
}

console.log(failed ? `\n${failed} check${failed === 1 ? '' : 's'} failed.` : '\nAll four civic buildings do their one job.');
process.exit(failed ? 1 : 0);
