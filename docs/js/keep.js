/*
 * game1 keep - what can be done in the middle castle, played by the table
 * (P-121, PROPOSED and in the 3D game: only at a table set with `castle: true`).
 * Everything it knows is in data/castle.json; docs/js/castle.js draws it.
 *
 * Every seat has the castle to itself: what one player finds is still there for
 * the next. Where the lord's ring and the silver cup lie is fixed by the game's
 * seed and the seat (digs.js hash01), so a game replays to the same finds and no
 * other die in the game moves for it.
 *
 * A seat keeps `seat.castle`: { round, today, searched, found, given, bookcase,
 * tun, torch, dark, beacon, guess, riddles, asked, noise, read }.
 *
 * Moves (through Table.act, kind `castle`):
 *   search {spot}      look in a suit of armour or under a floor stone (three a day)
 *   give               hand the lord what you have found of theirs
 *   ask                ask the lord for a task (once a day): a quest card
 *   torch              light a torch at a fire; it burns until the day is out
 *   noise              look at what is in the last cell (needs the torch)
 *   feast              set the feast's food on the cook's table
 *   riddle {answer}    answer the steward's riddle (one guess a day)
 *   tun                push the false barrel open, from behind
 *   box                open the strongbox in the vault
 *   wait               wait on the tower top for the dark (an hour)
 *   beacon             light the beacon, after dark
 *   read {book}        a library book read to its last page (P-123, only at a table set with `books: true`)
 *
 * No DOM. Read by docs/js/table.js, the 3D page and tools/check-castle.mjs.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const C = () => D.raw.castle;
  const hash01 = (...parts) => global.Digs.hash01('castle', ...parts);
  const say = (town, round, kind, text) => { town.log.push({ round, kind, text }); return kind !== 'bad'; };
  const spotsOf = (what) => C().spots.filter((s) => s.hides === what);
  const roomName = (id) => C().rooms.find((r) => r.id === id).name.toLowerCase();

  function bag(seat, round) {
    const b = seat.castle = seat.castle || { round: 0, today: 0, searched: [], found: {}, given: {}, riddles: 0 };
    if (b.round !== round) { b.round = round; b.today = 0; }
    return b;
  }

  /** The spot that hides the ring or the cup from seat i in this game. */
  function hiding(t, i, what) { const l = spotsOf(what); return l[Math.floor(hash01(t.seed, i, what) * l.length)].id; }
  const riddleOf = (t, i, n) => { const l = C().riddles; return l[(Math.floor(hash01(t.seed, i, 'riddle') * l.length) + n) % l.length]; };
  /** The three answers, in an order of the game's own. */
  function choices(t, i, r) { return [r.answer, ...r.others].map((text) => ({ text, at: hash01(t.seed, i, r.id, text) })).sort((a, b) => a.at - b.at).map((x) => x.text); }

  /** What a note in the castle says of where a thing is hidden. */
  function clue(t, i, what) {
    const id = hiding(t, i, what), s = C().spots.find((x) => x.id === id);
    return C().finds.clue[what].replace('{room}', roomName(s.room)).replace('{where}', C().finds.where[id] || '');
  }

  /** What a seat sees of its castle: everything the page and docs/js/castle.js need, changing nothing. */
  function view(t, i) {
    if (!t.castle) return null;
    const seat = t.seats[i], b = seat.castle || { round: 0, today: 0, searched: [], found: {}, given: {}, riddles: 0 }, on = (k) => b[k] === t.round;
    return {
      searched: b.searched.slice(), left: C().finds.perDay - (b.round === t.round ? b.today : 0), find: { ...b.found }, given: { ...b.given },
      carry: ['ring', 'cup'].filter((k) => b.found[k] && !b.given[k]), bookcase: !!b.bookcase, tun: !!b.tun, noise: !!b.noise,
      torch: on('torch'), dark: on('dark'), beacon: on('beacon'), guessed: on('guess'), asked: on('asked'), riddle: riddle(t, i),
      quest: t.quests && seat.quests ? { held: heldOf(t, i).map((q) => q.goal.what) } : null,
      ...(t.books ? { read: { ...b.read } } : {}),
    };
  }
  const questOf = (id) => C().quests.find((q) => q.id === id);
  const heldOf = (t, i) => (t.quests && t.seats[i].quests ? t.seats[i].quests.held.map((h) => questOf(h.id)).filter(Boolean) : []);
  const holding = (t, i, what) => heldOf(t, i).some((q) => q.goal.what === what);
  function riddle(t, i) { const b = t.seats[i].castle || { riddles: 0 }, r = riddleOf(t, i, b.riddles || 0); return { ask: r.ask, choices: choices(t, i, r) }; }

  /** Whether a castle quest could still be done by seat i: a ring already handed over is not lost any more. */
  const open = (t, i, q) => !(q.goal.what === 'ring' && t.seats[i].castle && t.seats[i].castle.given.ring);
  const done = (t, i, what) => { if (global.Quests && global.Quests.castle) global.Quests.castle(t, i, what); };

  function pay(t, i, coin, why) {
    const seat = t.seats[i], resident = seat.resident && !seat.mayor;
    if (resident) seat.resident.purse += coin; else seat.town.coin += coin;
    return `${coin} coin ${why} your ${resident ? 'purse' : 'chest'}`;
  }

  const MOVES = {
    search(t, i, a, b, bad, good) {
      const s = C().spots.find((x) => x.id === a.spot && x.hides);
      if (!s) return bad(`There is nothing to search called ${a.spot}.`);
      if (b.searched.includes(s.id)) return bad('You have looked there already.');
      if (b.today >= C().finds.perDay) return bad(`You have searched ${C().finds.perDay} places today, and the guard is starting to look. Come back tomorrow.`);
      b.today++; b.searched.push(s.id);
      const f = C().finds[s.hides];
      if (hiding(t, i, s.hides) === s.id) { b.found[s.hides] = s.id; return good(`${f.words} You have found ${f.name.replace(/^The/, 'the')} (${f.code}).`); }
      const e = C().finds.empty[f.of];
      return say(t.seats[i].town, t.round, '', e[Math.floor(hash01(t.seed, i, s.id) * e.length)]);
    },
    give(t, i, a, b, bad, good) {
      const l = ['ring', 'cup'].filter((k) => b.found[k] && !b.given[k]);
      if (!l.length) return bad('You carry nothing that belongs to the lord.');
      for (const k of l) { const f = C().finds[k]; b.given[k] = t.round; good(`You hand over ${f.name.replace(/^The/, 'the')}. ${f.given} ${pay(t, i, f.coin, 'to')}.`); done(t, i, k); }
      return true;
    },
    ask(t, i, a, b, bad) {
      if (!t.quests) return bad('This game was set without the quest deck.');
      if (b.asked === t.round) return bad('The lord has said all there is to say today. Ask again tomorrow.');
      const n = t.seats[i].quests.offers.length;
      if (t.seats[i].quests.offers.some((o) => o.how === 'castle')) return bad('The lord has a task on offer already: take it or leave it first.');
      global.Quests.fromCastle(t, i);
      if (t.seats[i].quests.offers.length === n) return bad('The lord has no task for you: every one is taken or done.');
      b.asked = t.round; return true;
    },
    torch(t, i, a, b, bad, good) { if (b.torch === t.round) return bad('Your torch is lit already.'); b.torch = t.round; return good(C().words.torch); },
    noise(t, i, a, b, bad, good) {
      if (b.torch !== t.round) return bad(C().words.noTorch);
      b.noise = true; good(C().words.noise); done(t, i, 'noise'); return true;
    },
    feast(t, i, a, b, bad, good) {
      const q = heldOf(t, i).find((x) => x.goal.what === 'feast'), town = t.seats[i].town;
      if (!q) return bad('The cook is not expecting anything from you.');
      const want = Object.entries(q.goal.goods), short = want.filter(([g, n]) => (town.stock[g] || 0) < n);
      if (short.length) return bad(`The cook wants ${want.map(([g, n]) => `${n} ${D.name('commodity', g).toLowerCase()}`).join(' and ')}. Your town is short of ${short.map(([g]) => D.name('commodity', g).toLowerCase()).join(' and ')}.`);
      for (const [g, n] of want) global.Engine.take(town, g, n);
      good(C().words.feast); done(t, i, 'feast'); return true;
    },
    riddle(t, i, a, b, bad, good) {
      if (b.guess === t.round) return bad('One guess a day, it says on the cover. Come back tomorrow.');
      const r = riddleOf(t, i, b.riddles || 0);
      if (![r.answer, ...r.others].includes(a.answer)) return bad('That is not one of the answers in the book.');
      b.guess = t.round;
      if (a.answer !== r.answer) return say(t.seats[i].town, t.round, '', `${a.answer}? Nothing moves. Somewhere behind the books, something has a quiet laugh. One more guess tomorrow.`);
      const first = !b.bookcase; b.bookcase = true; b.riddles = (b.riddles || 0) + 1;
      good(`${r.answer}! ${first ? C().words.bookcase : 'The book turns its own page, and is satisfied.'}`); done(t, i, 'riddle'); return true;
    },
    tun(t, i, a, b, bad, good) {
      if (b.tun) return bad(C().words.tunIn);
      if (!b.bookcase) return bad(C().words.tunFront);
      b.tun = true; return good(C().words.tunOpen);
    },
    box(t, i, a, b, bad, good) {
      if (!b.bookcase) return bad('There is no way down to it that you know of.');
      if (b.found.box) return bad('It is open, and empty now but for the dust.');
      const f = C().finds.box; b.found.box = true; b.map = 1;
      return good(`${f.words} ${pay(t, i, f.coin, 'to')} (${f.code}). ${f.map}`);
    },
    wait(t, i, a, b, bad) {
      const town = t.seats[i].town, h = C().waitHours;
      if (b.dark === t.round) return bad('It is dark already.');
      if (global.Engine.remainingEffort(town) < h) return bad(`Waiting for the dark takes ${h} hour, and today's hours are spent.`);
      town.effortSpent += h; b.dark = t.round; return say(town, t.round, '', C().words.dark);
    },
    beacon(t, i, a, b, bad, good) {
      if (b.dark !== t.round) return bad('Nobody would see it by day. Wait for the dark.');
      if (b.beacon === t.round) return bad('It is burning well already.');
      b.beacon = t.round; good(C().words.beacon); done(t, i, 'beacon'); return true;
    },
    /* reading is free, any number of times: it costs no hours and asks nothing back (P-123) */
    read(t, i, a, b, bad, good) {
      const L = D.raw.library, book = L.books.find((x) => x.id === a.book);
      if (!book) return bad(`The library has no book called ${a.book}.`);
      if (b.read && b.read[book.id]) return say(t.seats[i].town, t.round, '', L.words.again);
      (b.read = b.read || {})[book.id] = t.round;
      return good(L.words.first.replace('{lesson}', book.lesson.title));
    },
  };

  /** Whether seat i has read a library book to its last page. */
  const hasRead = (t, i, book) => !!(t.seats[i].castle && t.seats[i].castle.read && t.seats[i].castle.read[book]);

  function act(t, i, a) {
    const seat = t.seats[i], town = seat.town, bad = (text) => say(town, t.round, 'bad', text), good = (text) => say(town, t.round, 'good', text);
    if (!t.castle) return bad('This table is set without the castle.');
    const can = Object.keys(MOVES).filter((k) => k !== 'read' || t.books);
    if (!can.includes(a.do)) return bad(`A castle move is one of: ${can.join(', ')}.`);
    return MOVES[a.do](t, i, a, bag(seat, t.round), bad, good);
  }

  /** What the prompt calls a thing, as it is now. */
  function nameOf(s, v) {
    const f = (v && v.find) || {};
    if (s.hides && v && v.searched && v.searched.includes(s.id)) return s.hides === 'ring' ? 'A suit of armour, searched' : 'A floor stone, lifted';
    if (s.do === 'box' && f.box) return 'The strongbox, open';
    if (s.do === 'torch' && v && v.torch) return 'The fire is warm';
    if (s.do === 'lord' && v && v.carry && v.carry.length) return `Hand the lord ${v.carry.map((k) => C().finds[k].name.replace(/^The/, 'the')).join(' and ')}`;
    if (s.do === 'beacon' && v) return v.beacon ? 'The beacon is burning' : v.dark ? 'Light the beacon' : 'Wait here for the dark';
    if (s.do === 'noise' && v && v.noise) return 'Look in on the kittens';
    if (s.do === 'bookcase' && v && v.bookcase) return 'The way down behind the books';
    return s.name;
  }

  global.Keep = { act, view, bag, hasRead, hiding, clue, choices, open, holding, nameOf, roomName, pay, MOVES: Object.keys(MOVES) };
})(typeof window !== 'undefined' ? window : globalThis);
