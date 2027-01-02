/*
 * game1 world game - how the 3D world keeps a game (ROADMAP steps 5 and 6).
 * A game is its setup and its moves, replayed from the seed, the way the
 * playtest tool keeps one. Seat 0 is the player; any more seats are computer
 * players (docs/js/bots.js), whose moves are kept beside the player's as
 * { s, a }. Shared by the page (docs/world/) and tools/check-world.mjs, so a
 * game saved in a browser replays the same in a check. No DOM, no rule.
 *
 * The server (tools/server.mjs) keeps a game for several people the same way,
 * with every seat in `seats` and every move as { s, a }.
 *
 * A move is one of:
 *   { a }        the player's Table.act move
 *   { s, a }     seat s's move (a computer player)
 *   { pass }     the player passed (games kept before step 6)
 *   { time }     the hourglass ran out (Table.callTime)
 *   { wait: n }  n days went by with nobody at the table (Table.wait)
 */
(function (global) {
  'use strict';

  const D = global.GameData;

  /* A game kept by the server (tools/server.mjs, ROADMAP step 7) names every seat in
     `seats`, people and computer players alike; one kept by the page names its
     player and its `bots`. Either way the moves are the same moves. */
  function seatsOf(g) {
    if (g.seats) return g.seats.map((x) => ({ peopleId: x.people, name: x.name, place: x.place, ...(x.resident ? { resident: true } : {}), ...heroOf(g, x), ...kitOf(g, x, x.who === 'computer'), ...(x.difficulty ? { difficulty: x.difficulty } : {}), ...(g.quests && x.who === 'computer' ? { computer: true } : {}) }));
    return [{ peopleId: g.people, name: g.name, place: g.place, ...(g.resident ? { resident: true } : {}), ...heroOf(g, { character: g.character }), ...kitOf(g, { kit: g.kit }, !!g.watch), ...(g.watch && g.difficulty ? { difficulty: g.difficulty } : {}), ...(g.quests && g.watch ? { computer: true } : {}) }].concat((g.bots || []).map((b) => ({ peopleId: b.people, name: b.name, place: b.place, ...heroOf(g, b), ...kitOf(g, b, true), ...(b.difficulty ? { difficulty: b.difficulty } : {}), ...(g.quests ? { computer: true } : {}) })));
  }

  /* The starting kit (Law 3.2, rules.json heroes.startingKit): a game kept with `kits` lets every seat choose one.
     A person's choice is kept on the seat as `kit`; a computer player chooses at the deal (docs/js/hero.js botKit).
     A game kept before it has no `kits` and deals as it always did. */
  function kitOf(g, x, computer) {
    if (!g.heroes || !g.kits) return {};
    if (x.kit && Object.keys(x.kit).length) return { kit: x.kit };
    return computer ? { autoKit: true } : {};
  }

  /* A game kept with `heroes` deals one to every seat (docs/js/hero.js): the
     character a seat names, else - for a computer player - the one it is named
     after, else one dealt from the deck. A game kept before heroes has none. */
  function heroOf(g, x) {
    if (!g.heroes) return {};
    const named = x.character || ((D.raw.characters.characters || []).find((c) => c.name === x.name) || {}).id;
    return { ...(named ? { character: named } : {}), ...(x.record ? { record: x.record } : {}) };
  }

  /** One kept move, played on `table`. A page joined to a server plays each move it is sent through this. */
  function apply(table, m) {
    const T = global.Table;
    if (m.pass) T.pass(table, 0);
    else if (m.time) T.callTime(table);
    else if (m.wait) T.wait(table, m.wait);
    else T.act(table, m.s || 0, m.a);
  }

  function replay(g) {
    /* A game kept with `quests` deals the quest deck in free play (docs/js/quests.js, Law 15.1), `questFirst` a card put on top of it. */
    /* A game kept with `campaign` is a story (docs/js/campaign.js, Law 15.2.1); `from` is a playtest scenario's first chapter. A game kept without one replays as it was. */
    const table = global.Table.newTable({ seed: g.seed, dayMinutes: g.dayMinutes || undefined, seats: seatsOf(g), heroes: !!g.heroes, ...(g.heroDeck ? { heroDeck: g.heroDeck } : {}), ...(g.household ? { household: true } : {}), ...(g.transport ? { transport: true } : {}), ...(g.freight ? { freight: true } : {}), ...(g.hands ? { hands: true } : {}), ...(g.botany ? { botany: true } : {}), ...(g.castle ? { castle: true } : {}), ...(g.books ? { books: true } : {}), ...(g.ruin ? { ruin: true } : {}), ...(g.labyrinth ? { labyrinth: true } : {}), ...(g.minotaur ? { minotaur: true } : {}), ...(g.pirates ? { pirates: true } : {}), ...(g.townsfolk ? { townsfolk: true } : {}), ...(g.raids ? { raids: true } : {}), ...(g.clockwork ? { clockwork: true } : {}), ...(g.caveQuests ? { caveQuests: true } : {}), ...(g.dogs ? { dogs: true } : {}), ...(g.easy ? { easy: true } : {}), ...(g.quests && !g.campaign ? { quests: true, ...(g.questFirst ? { questFirst: g.questFirst } : {}) } : {}), ...(g.campaign ? { campaign: g.campaign, ...(g.from ? { from: g.from } : {}) } : {}) });
    for (const m of g.moves) apply(table, m);
    return table;
  }

  /**
   * Computer players for a game at `place`: `beside` sharing the place (and so
   * its market), and one at the other end of its road if `far`. Each is one of
   * the characters after the first, in order - a name and a people a player
   * can look up on a card, and so a temperament (data/temperaments.json, 5.6).
   * `difficulty`, when given, is kept on each of them; a game kept without one
   * plays them as they always played.
   */
  function botsFor(place, beside, far, difficulty) {
    const chars = D.raw.characters.characters.filter((c) => D.peoples.some((p) => p.id === c.people)).slice(1);
    const other = (D.raw.places.routes.find((r) => r.between.includes(place)) || { between: [] }).between.find((x) => x !== place);
    const at = [];
    for (let k = 0; k < beside; k++) at.push(place);
    if (far && other) at.push(other);
    return at.map((pl, k) => ({ name: chars[k].name, people: chars[k].people, place: pl, ...(difficulty ? { difficulty } : {}) }));
  }

  global.WorldGame = { replay, apply, botsFor, seatsOf };
})(typeof window !== 'undefined' ? window : globalThis);
