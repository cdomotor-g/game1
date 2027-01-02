/*
 * game1 clockwork - the abandoned castle in the deep woods: a beam to lift, a door to open with gears, and what is
 * behind it, played by the table (P-131, PROPOSED: only at a table set with `townsfolk: true` and `clockwork: true`).
 * Everything it knows is in data/clockwork.json; docs/js/clockplay.js draws the puzzles, docs/js/clockscene.js the castle.
 *
 * The lever and the gears are worked out, never looked up: a push times its steps against a weight times its steps,
 * and a train of gears followed tooth by tooth from the handle. A wrong try costs nothing and says what happened;
 * after three the castle itself shows how. Nothing here is rolled and nothing is ever shut to a player for good.
 *
 * Anybody who finds the castle may play it, with or without Barnaby's job (docs/js/townsfolk.js, the `clock` steps).
 * A seat keeps `seat.clockwork`: { gate, beam, door, bird: the day each was done, got: [gears], level, tries: { beam, gears },
 * last: { beam, gears }, set: { handle, pins: { post: gear } }, woke }, all plain data, and only once it has been there.
 *
 * Moves (through Table.act, kind `clock`):
 *   gate                      you have come in under the gate
 *   level {level}             how hard: easy, middle or hard, changed whenever you like
 *   lever {k}                 put the stone k steps from the beam's end of the pole, and push
 *   gear {id}                 pick up a gear you found
 *   turn {pins, handle}       fit gears on the pins (and, when it is hard, on the handle) and turn it
 *   bird                      wind up the brass bird, and take it home
 *
 * No DOM. Read by docs/js/table.js, docs/js/townsfolk.js, docs/js/engine.js (the mill), the 3D page and tools/check-clockwork.mjs.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const C = () => D.raw.clockwork;
  const on = (t) => !!(t && t.clockwork && t.townsfolk && C());
  const say = (town, round, kind, text) => { town.log.push({ round, kind, text }); return kind !== 'bad'; };
  const fill = (text, by) => String(text).replace(/\{(\w+)\}/g, (x, k) => (by[k] === undefined ? x : by[k]));
  const fresh = () => ({ got: [], level: 'easy', tries: { beam: 0, gears: 0 }, last: { beam: null, gears: null } });
  const bag = (seat) => (seat.clockwork = seat.clockwork || fresh());
  const held = (seat) => seat.clockwork || fresh();
  const gearOf = (id) => C().gears.list.find((g) => g.id === id);
  const HELP = 3;

  /* ------------------------------------------------------------ the lever */

  /**
   * The stone stands k steps from the beam's end of a pole `level.steps` long. Your push and the beam's weight each turn the
   * pole about it: { state: 'heavy' | 'level' | 'low' | 'lift', push, weigh, up } with `up` the hands the beam's end rises.
   */
  function lever(level, k) {
    const L = C().lever, S = L.levels[level], mine = S.steps - k, push = L.push * mine, weigh = L.load * k, up = (L.downHands * k) / mine;
    const state = push < weigh ? 'heavy' : push === weigh ? 'level' : up < S.timberHands && S.timberHands > 1 ? 'low' : 'lift';
    return { state, push, weigh, up, k, mine };
  }

  /* ------------------------------------------------------------ the gears */

  const NEAR = 0.3;   // teeth: how far off a fit may be and still mesh
  /** What stands on the plate for a set { handle, pins }: [{ id: 'handle' | post | 'wheel', at, teeth }]. */
  function plate(set) {
    const G = C().gears;
    return [{ id: 'handle', at: G.handle.at, teeth: (set && set.handle) || G.handle.teeth },
      ...Object.entries((set && set.pins) || {}).filter(([, g]) => g).map(([p, g]) => ({ id: p, at: G.posts[p], teeth: typeof g === 'number' ? g : gearOf(g).teeth, gear: g })),
      { id: 'wheel', at: G.wheel.at, teeth: G.wheel.teeth }];
  }
  const apart = (a, b) => Math.hypot(a.at[0] - b.at[0], a.at[1] - b.at[1]);
  const fit = (a, b) => { const d = apart(a, b) - (a.teeth + b.teeth) / 2; return Math.abs(d) <= NEAR ? 'mesh' : d < 0 ? 'clash' : 'gap'; };

  /**
   * Follow the turn from the handle from tooth to tooth. { gears: [{ id, at, teeth, speed, phase }], clash: [a, b] | null, locked, wheel }.
   * `speed` is turns for one turn of the handle, its sign which way round; `phase` turns a gear so that its teeth fall between its neighbour's.
   */
  function train(set) {
    const gears = plate(set), by = gears[0]; let clash = null, locked = false;
    for (let a = 0; a < gears.length; a++) for (let b = a + 1; b < gears.length; b++) if (!clash && fit(gears[a], gears[b]) === 'clash') clash = [gears[a], gears[b]];
    by.speed = 1; by.phase = 0;
    const next = [by];
    while (next.length) {
      const a = next.shift();
      for (const b of gears) {
        if (b === a || fit(a, b) !== 'mesh') continue;
        const speed = (-a.speed * a.teeth) / b.teeth;
        if (b.speed !== undefined) { if (Math.abs(b.speed - speed) > 1e-9) locked = true; continue; }
        b.speed = speed; b.by = a.id;
        /* a tooth of a at the line between them, where b has a gap: both measured anticlockwise from the right */
        const line = Math.atan2(b.at[1] - a.at[1], b.at[0] - a.at[0]), pitch = (Math.PI * 2) / a.teeth, off = ((((line - a.phase) % pitch) + pitch) % pitch) / pitch;
        b.phase = line + Math.PI + ((off - 0.5) * (Math.PI * 2)) / b.teeth;
        next.push(b);
      }
    }
    const wheel = gears[gears.length - 1];
    return { gears, clash, locked, wheel: wheel.speed === undefined ? null : wheel.speed };
  }

  /** What becomes of turning the handle: { state: 'empty' | 'gap' | 'clash' | 'locked' | 'way' | 'turns' | 'open', a, b, n, train }. */
  function turn(level, set) {
    const S = C().gears.levels[level], T = train(set), pins = T.gears.length - 2;
    const out = (state, more = {}) => ({ state, train: T, ...more });
    if (T.clash) return out('clash', { a: T.clash[0], b: T.clash[1] });
    if (!pins) return out('empty');
    if (T.wheel === null) {
      const end = T.gears.filter((g) => g.speed !== undefined).pop();
      const near = T.gears.filter((g) => g.speed === undefined).sort((x, y) => (apart(end, x) - x.teeth / 2) - (apart(end, y) - y.teeth / 2))[0];
      return out('gap', { a: end, b: near });
    }
    if (T.locked) return out('locked');
    if (S.way && Math.sign(T.wheel) !== S.way) return out('way');
    if (S.turns) { const n = Math.abs(T.wheel) * S.turns[0]; if (Math.abs(n - S.turns[1]) > 1e-9) return out('turns', { n }); }
    return out('open');
  }

  const nameOf = (g) => (g.id === 'handle' ? 'the handle\'s gear' : g.id === 'wheel' ? 'the big wheel' : `the gear with ${g.teeth} teeth`);
  const times = (n) => (n === 2 ? 'twice' : n === 1.5 ? 'one and a half times' : `${Math.round(n * 100) / 100} times`);
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

  /** What is said of a push or a turn, for the table and for a try made only for fun once it is done. */
  const leverWords = (r) => fill(C().lever.words[r.state], { up: `${Math.round(r.up * 10) / 10}` });
  const turnWords = (r) => fill(C().gears.words[r.state], { a: r.a && cap(nameOf(r.a)), b: r.b && nameOf(r.b), n: r.n && times(r.n) });

  /** The set that opens the door at a level: worked out by trying them all, and there is one. */
  const answers = {};
  function answer(level) {
    if (answers[level]) return answers[level];
    const S = C().gears.levels[level], ids = C().gears.list.map((g) => g.id), found = [];
    for (const handle of S.crank || [C().gears.handle.teeth]) {
      const walk = (n, pins, left) => {
        if (n === S.posts.length) { if (turn(level, { handle, pins }).state === 'open') found.push({ handle, pins: { ...pins } }); return; }
        walk(n + 1, pins, left);
        for (const id of left) walk(n + 1, { ...pins, [S.posts[n]]: id }, left.filter((x) => x !== id));
      };
      walk(0, {}, have(S, ids, handle));
    }
    return (answers[level] = found);
  }
  /** When the handle's gear may be changed, the one it came with goes in the tray and the one put on comes out of it. */
  function have(S, got, handle) {
    if (!S.crank) return got.slice();
    const own = C().gears.handle.teeth, out = got.slice();
    if (handle !== own) { const i = out.findIndex((id) => gearOf(id) && gearOf(id).teeth === handle); if (i >= 0) out.splice(i, 1); out.push(own); }
    return out;
  }

  /* ------------------------------------------------------------ what a seat has */

  const DID = { gate: 'gate', beam: 'beam', door: 'door', bird: 'bird' };
  const did = (seat, part) => !!held(seat)[DID[part]];
  const millBase = () => { const r = (D.raw.recipes.recipes || []).find((x) => x.site && x.site.building === 'mill'); return r ? r.outputs[0].qty : 0; };

  /** What seat i has done there, changing nothing; null at a table without it. */
  function view(t, i) {
    if (!on(t) || !t.seats[i].hero) return null;
    const seat = t.seats[i], b = held(seat), G = C().gears, S = G.levels[b.level], L = C().lever;
    const missing = G.list.filter((g) => !b.got.includes(g.id));
    return { gate: !!b.gate, beam: !!b.beam, door: !!b.door, bird: !!b.bird, got: b.got.slice(), level: b.level, geared: !!seat.town.geared,
      tries: { ...b.tries }, last: { ...b.last }, set: b.set || null, missing: missing.map((g) => ({ ...g })),
      find: missing.length ? fill(G.words.find, { have: b.got.length, all: G.list.length, where: missing.map((g) => g.where).join('; ') }) : '',
      beamHelp: !b.beam && b.tries.beam >= HELP ? answerK(b.level) : null, gearHelp: !b.door && b.tries.gears >= HELP ? answer(b.level)[0] : null,
      lever: { ...L.levels[b.level], load: L.load, push: L.push }, gears: { posts: S.posts, crank: S.crank || null, rings: !!S.rings, turns: S.turns || null, way: S.way || 0, ask: S.ask } };
  }
  const answerK = (level) => C().lever.levels[level].places.map((p) => p.k).find((k) => lever(level, k).state === 'lift');

  /** A gear into the bag without looking for it: Barnaby hands his over. */
  function give(t, i, id) { if (!on(t)) return; const b = bag(t.seats[i]); if (!b.got.includes(id)) b.got.push(id); }

  /* ------------------------------------------------------------ the moves */

  const MOVES = {
    gate(t, i, a, b, bad, good) { if (b.gate) return bad(C().words.welcome); b.gate = t.round; return good(C().words.welcome); },
    level(t, i, a, b, bad) {
      if (!C().levels.some((l) => l.id === a.level)) return bad('Easy, middle or hard.');
      if (b.level !== a.level) { b.level = a.level; if (!b.beam) { b.tries.beam = 0; b.last.beam = null; } if (!b.door) { b.tries.gears = 0; b.last.gears = null; } }
      return true;
    },
    lever(t, i, a, b, bad, good) {
      const L = C().lever, W = L.words, k = Number(a.k), P = L.pay, seat = t.seats[i];
      if (b.beam) return bad(W.already);
      if (!L.levels[b.level].places.some((p) => p.k === k)) return bad('Put the stone under one of the marks on the pole.');
      const r = lever(b.level, k); b.gate = b.gate || t.round; b.last.beam = { k, state: r.state };
      if (r.state !== 'lift') { b.tries.beam += 1; return bad(leverWords(r)); }
      b.beam = t.round; b.how = { ...(b.how || {}), beam: b.level, k };
      good(W.lift);
      const TF = global.Townsfolk, coin = TF.purse(seat); coin.add(P.coin);
      good(fill(P.words, { coin: `${P.coin}${D.raw.rules.currency.symbol}` }));
      TF.raise(seat.hero, 'wisdom', P.wisdom, 'clockwork', t.round);
      return true;
    },
    gear(t, i, a, b, bad, good) {
      const g = gearOf(a.id);
      if (!g) return bad('That is not a gear.');
      if (b.got.includes(g.id)) return bad('You have that one.');
      b.gate = b.gate || t.round; b.got.push(g.id);
      return good(g.got);
    },
    turn(t, i, a, b, bad, good) {
      const G = C().gears, W = G.words, S = G.levels[b.level], seat = t.seats[i];
      if (b.door) return bad(W.already);
      if (!b.beam) return bad(C().words.notYet);
      const handle = S.crank ? Number(a.handle) || G.handle.teeth : G.handle.teeth, pins = {}, tray = have(S, b.got, handle);
      if (S.crank && (!S.crank.includes(handle) || (handle !== G.handle.teeth && !b.got.some((id) => gearOf(id).teeth === handle)))) return bad(W.need);
      for (const [p, g] of Object.entries(a.pins || {})) {
        if (!g) continue;
        const n = tray.indexOf(g);
        if (!S.posts.includes(p) || n < 0) return bad(W.need);
        tray.splice(n, 1); pins[p] = g;
      }
      const r = turn(b.level, { handle, pins });
      b.last.gears = { state: r.state, handle, pins };
      if (r.state !== 'open') {
        b.tries.gears += 1;
        return bad(turnWords(r));
      }
      b.door = t.round; b.set = { handle, pins }; b.how = { ...(b.how || {}), door: b.level };
      good(W.open);
      const was = millBase(), P = G.pay, mill = seat.town.buildings.some((x) => x.id === 'mill'); seat.town.geared = P.flour;
      good(fill(mill ? P.words : P.wait, { n: was + P.flour, was }));
      return true;
    },
    bird(t, i, a, b, bad, good) {
      if (b.bird) return bad(C().bird.already);
      if (!b.door) return bad(C().words.notYet);
      b.bird = t.round;
      return good(C().bird.take);
    },
  };

  function act(t, i, a) {
    const seat = t.seats[i], bad = (text) => say(seat.town, t.round, 'bad', text), good = (text) => say(seat.town, t.round, 'good', text);
    if (!on(t)) return bad(C() ? C().words.table : 'No abandoned castle at this table.');
    if (seat.computer || !seat.hero) return bad('Only a player with a hero goes there.');
    if (!Object.keys(MOVES).includes(a.do)) return bad(`A move in the abandoned castle is one of: ${Object.keys(MOVES).join(', ')}.`);
    return MOVES[a.do](t, i, a, bag(seat), bad, good);
  }

  /** What to say after a try that did not work, by how it failed. */
  const hint = (what, state) => { const W = what === 'beam' ? C().lever.words.hints : C().gears.words.hints; return W[state] || ''; };

  /** Whether the page sets a table with it: the switch in data/components.json, or the address. */
  function live(spec) { let q = null; try { q = new URLSearchParams(global.location.search).get('clockwork'); } catch (e) { /* no page */ } return q ? q === 'on' : !!(spec && spec.live); }

  /** What the prompt calls a thing, as it is now. */
  function nameOfSpot(s, v) {
    if (s.do === 'gear' && v && v.got.includes(s.gear)) return null;
    if (s.do === 'lever' && v && v.beam) return 'The beam you lifted';
    if (s.do === 'gears' && v && v.door) return s.id === 'board' ? 'The gears, turning' : null;
    if (s.do === 'bird' && v && v.bird) return null;
    return s.name;
  }

  global.Clockwork = { on, live, act, view, lever, train, turn, plate, fit, have, answer, answerK, hint, leverWords, turnWords, give, did, nameOf: nameOfSpot, gearOf, HELP, MOVES: Object.keys(MOVES) };
})(typeof window !== 'undefined' ? window : globalThis);
