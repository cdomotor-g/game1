/*
 * game1 raven - what can be done in the ruined castle by the road, played by the table
 * (P-128, PROPOSED: only at a table set with `castle: true` and `ruin: true`).
 * Everything it knows is in data/ruin.json; docs/js/ruin.js draws it.
 *
 * Every seat has the ruin to itself, as with the castle: what one player finds is still there for the next.
 * Nothing here is rolled. A seat keeps `seat.ruin`: { banner, stones, chest, map, given }, each the day it was done.
 *
 * Moves (through Table.act, kind `ruin`):
 *   banner     read what is sewn on the banner in the high chamber
 *   stones     take down the loose stones under the raven in the cellar (the banner says which)
 *   chest      open the chest behind them: coin, a letter and the second piece of the map (P-107)
 *   give       hand the lord of the castle the letter, in the castle's great hall
 *
 * No DOM. Read by docs/js/table.js, docs/js/quests.js, the 3D page and tools/check-ruin.mjs.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const C = () => D.raw.ruin;
  const say = (town, round, kind, text) => { town.log.push({ round, kind, text }); return kind !== 'bad'; };
  const on = (t) => !!(t.ruin && t.castle && C());
  const bag = (seat) => (seat.ruin = seat.ruin || {});
  const held = (seat) => seat.ruin || {};

  /** What seat i has found there, changing nothing; null at a table without it. */
  function view(t, i) {
    if (!on(t)) return null;
    const b = held(t.seats[i]);
    return { banner: !!b.banner, stones: !!b.stones, chest: !!b.chest, map: b.map || 0, given: !!b.given, carry: !!b.chest && !b.given };
  }
  /** Whether the ruin's quest could still be done by seat i: a letter handed over is not lost any more. */
  const open = (t, i) => on(t) && !held(t.seats[i]).given;

  const MOVES = {
    banner(t, i, b, bad, good) { if (!b.banner) b.banner = t.round; return good(C().words.banner); },
    stones(t, i, b, bad, good) {
      if (b.stones) return bad(C().words.stonesDown);
      if (!b.banner) return bad(C().words.ravenNoClue);
      b.stones = t.round; return good(C().words.stones);
    },
    chest(t, i, b, bad, good) {
      const f = C().find;
      if (!b.stones) return bad(C().words.ravenNoClue);
      if (b.chest) return bad(C().words.empty);
      b.chest = t.round; b.map = 2;
      return good(`${f.words} ${global.Keep.pay(t, i, f.coin, 'to')} (${f.code}). ${f.map}`);
    },
    give(t, i, b, bad, good) {
      const f = C().find;
      if (!b.chest || b.given) return bad('You carry no letter for the lord.');
      b.given = t.round;
      good(`${f.given} ${global.Keep.pay(t, i, f.givenCoin, 'to')}.`);
      if (global.Quests && global.Quests.ruin) global.Quests.ruin(t, i, 'letter');
      return true;
    },
  };

  function act(t, i, a) {
    const seat = t.seats[i], bad = (text) => say(seat.town, t.round, 'bad', text), good = (text) => say(seat.town, t.round, 'good', text);
    if (!on(t)) return bad(C() ? C().words.table : 'No ruined castle at this table.');
    if (!Object.keys(MOVES).includes(a.do)) return bad(`A move in the ruined castle is one of: ${Object.keys(MOVES).join(', ')}.`);
    return MOVES[a.do](t, i, bag(seat), bad, good);
  }

  /** How far the quest has got, in words. */
  function progress(t, i) {
    const v = view(t, i) || {};
    return v.carry ? 'found: bring the letter to the lord at the castle' : v.stones ? 'the stones are down: look behind them' : v.banner ? 'the banner says: where the raven is cut in stone, the wall is only pretending' : 'at the ruined castle on its hill by the road';
  }

  /** What the prompt calls a thing, as it is now. */
  function nameOf(s, v) {
    if (s.do === 'chest' && v && v.chest) return 'The hidden chest, open';
    if (s.do === 'stones' && v && v.stones) return 'The stone raven';
    if (s.do === 'stones' && v && v.banner) return 'Pull out the loose stones';
    return s.name;
  }

  global.Raven = { act, view, open, on, progress, nameOf, MOVES: Object.keys(MOVES) };
})(typeof window !== 'undefined' ? window : globalThis);
