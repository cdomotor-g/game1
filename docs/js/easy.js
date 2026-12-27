/*
 * game1 easy mode - a grown town nobody at the table has to run, with every
 * vehicle that can be driven waiting in it (data/easy.json; switched off until
 * the designer says yes: components.json world.easy.live, ?easy=on).
 *
 * A game set up with `easy` stands the free town's buildings of data/easy.json
 * `town.rank` for seat 0, the dock, harbour and depot the vehicles are loaded at,
 * a road and a railway the whole way to the town at the other end, and one of
 * every kind of vehicle on the town's sheet. No night is ever turned, so nothing
 * is eaten, paid, broken or drawn from a deck.
 *
 * One move (through Table.act), kind `easy`:
 *   { do: 'take', vehicle, way: 'out' | 'home' }  the vehicle sets off along the whole road, in one go
 *   { do: 'take', vehicle, way: 'fish' }          the fishing boat puts out
 *   { do: 'arrive' }                              it has come in: it stands at the other town, or is home again
 *   { do: 'done' }                                it is back where it stood, free to take again
 *   { do: 'grow', building }                      a building the town puts up as jobs are done (`grows`)
 *
 * It costs nothing and asks for nothing: no fuel, food, hours, coin or cargo. A
 * game kept without `easy` has none of it, and replays as it was.
 *
 * No DOM. Read by docs/js/table.js, the 3D page and tools/check-easy.mjs.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const S = () => D.raw.easy;
  const cardOf = (id) => D.raw.vehicles.vehicles.find((v) => v.id === id) || null;
  const route = () => D.raw.places.routes.find((r) => r.id === S().town.route);
  const farOf = (place) => route().between.find((x) => x !== place);
  const entry = (id) => S().vehicles.find((v) => v.id === id) || null;
  const jobs = () => S().vehicles.flatMap((v) => v.jobs.map((j) => ({ ...j, vehicle: v.id })));

  /** Is it switched on: the `live` in `spec` (components.json world.easy), or ?easy=on / ?easy=off for one screen. */
  function on(spec) {
    const q = typeof location !== 'undefined' ? new URLSearchParams(location.search).get('easy') : null;
    return q === 'on' ? true : q === 'off' ? false : !!(spec && spec.live);
  }

  /** The set-up of an easy game (docs/js/worldgame.js): always the same town. */
  const game = () => ({ seed: S().town.seed, name: 'You', people: 'human', place: S().town.place, dayMinutes: 0, bots: [], easy: true, transport: true, hands: true, moves: [] });

  const stand = (town, id) => { if (!town.buildings.some((b) => b.id === id)) town.buildings.push({ uid: ++town.uid, id }); };

  /** Seat i's town as easy mode finds it, and the road to the other end. */
  function setUp(t, i) {
    const town = t.seats[i].town, T = S().town, r = route();
    for (const b of global.Table.freeTown(T.rank, true).buildings) {
      const def = D.byId.building.get(b.id);
      if (!def || (def.unique === 'per-town' && town.buildings.some((x) => x.id === b.id))) continue;
      town.buildings.push({ uid: ++town.uid, id: b.id });
      if (def.housing) { town.beds = (town.beds == null ? town.workers : town.beds) + def.housing; town.workers += def.housing; }
    }
    for (const id of T.also) stand(town, id);
    for (const [id, n] of Object.entries(T.stock || {})) town.stock[id] = (town.stock[id] || 0) + n;
    for (const v of S().vehicles) {
      const c = cardOf(v.id);
      if (!town.vehicles.includes(c.mode)) { town.vehicles.push(c.mode); town.vehicleCards[c.mode] = c.id; }
    }
    t.roads[r.id] = r.ground.map(() => i);
    t.rails[r.id] = r.ground.map(() => i);
  }

  /** What stands at the other end, once the free towns are set out: somewhere for each vehicle to come in. */
  function far(t, i) {
    const f = t.free[farOf(t.seats[i].place)];
    if (f) for (const id of S().town.far) if (!f.buildings.some((b) => b.id === id)) f.buildings.push({ id, uid: `free-easy-${id}` });
  }

  function take(t, i, a, bad) {
    const seat = t.seats[i], town = seat.town, v = entry(a.vehicle), c = v && cardOf(v.id), r = route();
    if (!c) return bad('That vehicle is not one of these.');
    if (!['out', 'home', 'fish'].includes(a.way) || (a.way === 'fish') !== v.jobs.every((j) => j.way === 'fish')) return bad('It does not go that way.');
    town.vehicleCards[c.mode] = c.id;
    const home = seat.place, there = farOf(home), back = a.way === 'home';
    const base = { mode: c.mode, seat: i, at: null, legsLeft: 1, progress: 0, pack: { stock: {}, coin: 0 }, escort: null, packaging: [], easy: true };
    if (a.way === 'fish') town.trader = { ...base, route: null, fishing: global.Table.fishingWater(town), from: home, to: home, plan: [[]] };
    else town.trader = { ...base, route: r.id, from: back ? there : home, to: back ? home : there, plan: [r.ground.map((_, k) => k)] };
    town.log.push({ round: t.round, kind: 'good', text: a.way === 'fish' ? `${c.name} puts out.` : `${c.name} sets off for ${D.raw.places.places.find((p) => p.id === town.trader.to).name}.` });
    return true;
  }

  function act(t, i, a) {
    const town = t.seats[i].town, bad = (text) => { town.log.push({ round: t.round, kind: 'bad', text }); return false; };
    if (!t.easy) return bad('This game was not set up as easy mode.');
    if (a.do === 'take') return take(t, i, a, bad);
    if (a.do === 'done') { town.trader = null; return true; }
    if (a.do === 'arrive') {
      /* at the other end she stands where she came in until you take something else; at home she is back in her own place */
      const tr = town.trader; if (!tr || tr.fishing) return bad('Nothing is on the road.');
      if (tr.to === t.seats[i].place) town.trader = null; else Object.assign(tr, { at: tr.to, legsLeft: 0, progress: 0 });
      return true;
    }
    if (a.do === 'grow') {
      if (!S().grows.steps.some((x) => x.building === a.building)) return bad('The town is not putting that up.');
      stand(town, a.building); return true;
    }
    return bad(`Easy mode has no "${a.do}".`);
  }

  /**
   * Is a job done, from how the trip went: `run` is { arrived, stars, dived } of a
   * drive, or { marks } of an outing with the nets. Said once for the page and the check.
   */
  function met(job, run) {
    const g = job.goal, stars = run.stars || 0;
    if (g.kind === 'catch') return (run.marks || []).filter((m) => m !== 'lost').length >= g.n;
    if (g.kind === 'clean') return (run.marks || []).filter((m) => m === 'clean').length >= g.n;
    if (!run.arrived) return false;
    if (g.kind === 'stars') return stars >= g.n;
    if (g.kind === 'dived') return !!run.dived && stars >= (g.stars || 0);
    return g.kind === 'arrive';
  }

  global.Easy = { on, game, setUp, far, act, met, jobs, entry, cardOf, farOf, route };
})(typeof window !== 'undefined' ? window : globalThis);
