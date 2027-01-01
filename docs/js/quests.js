/*
 * game1 quests - the quest deck dealt in free play, played by the table
 * (Law 15.1, docs/rules/15-quests-and-campaigns.md).
 *
 *   Law 15.1  a quest reaches you by an omen on a discovery roll, a rumour at an
 *             inn, or a notice on your town hall at dawn (rules.json quests);
 *             read it, accept or decline it; an accepted quest sits beside your
 *             board until done, given up or lapsed; do the task; take the
 *             reward and the deeds (complexity, Law 16.2)
 *   Law 15.1  a story quest: a campaign (docs/js/campaign.js) played beside
 *             your town, you its one voice, a deed for every chapter finished
 *
 * What a quest asks is in words on its card and, beside the words, as data: its
 * `goal` (data/quests.json says what each kind is). This file reads the goal and
 * nothing else; it holds no quest of its own and no number of its own.
 *
 * It is switched on per table (`newTable({ quests: true })`), so a game kept
 * before it replays exactly as it was played. Its dice are its own - a hash of
 * the seed and a count, the way a hero's are (hero.js unit) - so dealing the
 * deck moves no other die in the game.
 *
 * Two things the twin does that Book I does not print, each written down as a
 * gap: a card whose place is not in play at this table, or whose stages carry no
 * goal yet, is left out of the deck the twin deals; and computer players (which
 * Book I does not have) draw from a deck of their own, so a computer player
 * never takes a card a person could have had.
 *
 * Every move is a seat's move through Table.act, kind `quest`:
 *   quest                     what you hold and what is offered (changes nothing)
 *   quest accept {id}         take an offered card
 *   quest decline {id}        put it on the bottom of the deck
 *   quest rumour              pay rumourCoin at an inn where your hero stands, and draw
 *   quest give {id}           hand a delivery over where it is due (it also happens by itself)
 *   quest abandon {id}        give it up: the card leaves the game
 *   quest way {id, way}       a card with more than one way through (goal kind `shepherd`, P-123): fight, wine or sheep
 * A story quest's own moves are `story` moves (campaign.js), routed here.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const R = D.rules;
  const E = global.Engine;

  const QR = () => R.quests;
  /* the castle's five cards (data/castle.json quests, P-121, proposed) are in the deck only at a table set with the castle */
  const castleCards = () => (D.raw.castle ? D.raw.castle.quests : []);
  /* a card that shuts a monster in a cave (Law 15.1, P-122) is in the deck only at a table set with `caveQuests`: a game kept from before deals the deck it had */
  const printed = (t) => (t && !t.caveQuests ? D.raw.quests.quests.filter((q) => !(q.goal && q.goal.cave)) : D.raw.quests.quests);
  /* and the library's one (data/library.json quests, P-123, proposed) at a table set with the books */
  const libraryCards = () => (D.raw.library ? D.raw.library.quests : []);
  /* and the ruined castle's one (data/ruin.json quests, P-128, proposed) at a table set with the castle and the ruin */
  const ruinCards = () => (D.raw.ruin ? D.raw.ruin.quests : []);
  const all = (t) => [...printed(t), ...(t && t.castle ? castleCards() : []), ...(t && t.books ? libraryCards() : []), ...(t && t.castle && t.ruin ? ruinCards() : [])];
  const qOf = (id) => [...all(), ...castleCards(), ...libraryCards(), ...ruinCards()].find((q) => q.id === id) || null;
  const placeOf = (id) => D.raw.places.places.find((p) => p.id === id) || null;
  const placeName = (id) => (placeOf(id) || { name: id }).name;
  const routeOf = (id) => D.raw.places.routes.find((r) => r.id === id) || null;
  const itemOf = (id) => (D.raw.items.items || []).find((x) => x.id === id) || null;
  const sym = () => R.currency.symbol;
  const VERBS = ['', 'look', 'accept', 'decline', 'rumour', 'give', 'abandon'];

  /* ------------------------------------------------------------ the deck */

  /** The quest deck's own dice: the seed and a count, hashed (hero.js unit does the same). */
  function unit(t) {
    t.quests.rolls += 1;
    let a = 2166136261 >>> 0;
    for (const ch of `${t.seed}|quests|${t.quests.rolls}`) { a ^= ch.charCodeAt(0); a = Math.imul(a, 16777619) >>> 0; }
    a = (a + 0x6d2b79f5) >>> 0;
    let x = Math.imul(a ^ (a >>> 15), 1 | a);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  }
  function shuffle(t, list) {
    const a = list.slice();
    for (let k = a.length - 1; k > 0; k--) { const j = Math.floor(unit(t) * (k + 1)); [a[k], a[j]] = [a[j], a[k]]; }
    return a;
  }

  /** "the nearest settlement that is not yours": in the twin, the place at the other end of the seat's road. */
  function nearestOf(t, i) {
    const s = t.seats[i];
    const r = D.raw.places.routes.find((x) => x.between.includes(s.place) && x.between.some((p) => p !== s.place && t.markets[p]));
    return r ? r.between.find((x) => x !== s.place) : null;
  }
  /** The place a goal is due at, for seat i. */
  const target = (t, i, g) => (g.at === 'nearest' ? nearestOf(t, i) : g.at || null);
  /* the Minotaur's card in a game where he is at home in the Labyrinth (P-125): no cave, words of its own (data/labyrinth.json minotaur.quest) */
  const atHome = (t, q) => !!(t && q.goal && q.goal.cave && t.minotaur && q.goal.monster === D.raw.labyrinth.minotaur.monster && global.Heroes.mazeHome(t));
  const homeCard = () => D.raw.labyrinth.minotaur.quest;
  const hookOf = (t, q) => (atHome(t, q) ? homeCard().hook : q.hook);
  const inPlay = (t, id) => !!(id && t.markets[id]);

  /**
   * Where a quest that shuts a monster in a cave puts its tile for seat i (P-122):
   * the hills or mountain hex furthest from the seat's town, of the roads out of
   * it. { route, hex, out } - `hex` is the route's own index, `out` how many hexes
   * from the town - or null where no road out of the town has such a hex.
   */
  function caveSite(t, i) {
    const place = t.seats[i].place;
    let best = null;
    for (const r of D.raw.places.routes) {
      if (!r.between.includes(place)) continue;
      r.ground.forEach((code, hex) => {
        const out = r.between[0] === place ? hex + 1 : r.ground.length - hex;
        if (CAVE_GROUND.includes((D.raw.terrain.terrains.find((x) => x.code === code) || {}).id) && (!best || out > best.out)) best = { route: r.id, hex, out };
      });
    }
    return best;
  }
  const CAVE_GROUND = ['hills', 'mountain'];
  const monsterCard = (id) => D.raw.monsters.monsters.find((m) => m.id === id) || null;
  /** "the Minotaur", whether or not the card's name brings its own article. */
  const beast = (id) => `the ${(monsterCard(id) || { name: id }).name.replace(/^The /, '')}`;
  /** The cave tile held for quest `id`, while somebody holds the card. */
  const caveOf = (t, id) => (t.finds || []).find((f) => f.kind === 'cave' && f.quest === id) || null;
  /** The card is taken: its tile goes on the map, or the tile already there is used, and it is the holder's alone. */
  function digCave(t, i, q) {
    const at = caveSite(t, i), h = t.seats[i].hero, r = routeOf(at.route);
    let c = (t.finds || []).find((f) => f.kind === 'cave' && f.route === at.route && f.hex === at.hex);
    if (!c) { c = { kind: 'cave', route: at.route, hex: at.hex, round: t.round, seat: i, by: h.name, spent: false }; (t.finds = t.finds || []).push(c); }
    Object.assign(c, { quest: q.id, holder: i, monster: q.goal.monster });
    say(t, i, `A cave tile goes on hex ${at.hex + 1} of the road to ${placeName(r.between.find((x) => x !== t.seats[i].place))}, ${at.out} hex${at.out === 1 ? '' : 'es'} out: ${beast(q.goal.monster)} is inside. End a leg there and go in with a lit torch or lantern.`, 'good');
  }
  /** The card is done or given up: the tile stays, an ordinary cave. */
  function freeCave(t, id) { const c = caveOf(t, id); if (c) { delete c.quest; delete c.holder; delete c.monster; } }

  /** Whether the twin can play a card at this table at all (Law 15.1 deals every card; see the gap). */
  function playable(t, q) {
    const g = q.goal;
    if (!g) return false;
    if (g.kind === 'story') return !!(global.Campaigns && D.raw.campaigns.campaigns.some((c) => c.id === g.campaign));
    if (g.kind === 'castle') return !!(t.castle && global.Keep);
    if (g.kind === 'ruin') return !!(global.Raven && global.Raven.on(t));
    if (atHome(t, q)) return !!t.caveQuests;
    if (g.cave) return !!t.caveQuests && t.seats.some((s, i) => !s.computer && caveSite(t, i));
    if (g.kind === 'shepherd') return !!(t.books && t.heroes && global.Battles && t.seats.some((_, i) => nearestOf(t, i)));
    if (g.at === 'nearest') return t.seats.some((_, i) => nearestOf(t, i));
    if (g.kind === 'carry') return inPlay(t, g.from) && inPlay(t, g.at);
    if (g.at) return inPlay(t, g.at);
    return true;
  }
  /** Whether seat i could ever do it: a delivery due at its own place is no errand. */
  const forSeat = (t, i, q) => { if (q.goal.kind === 'castle') return global.Keep.open(t, i, q); if (q.goal.kind === 'ruin') return global.Raven.open(t, i); if (q.goal.kind === 'shepherd') return !!(t.seats[i].hero && nearestOf(t, i)); if (atHome(t, q)) return !!t.seats[i].hero && !t.seats[i].computer && global.Heroes.gateAt(t, i) && (!t.minotaurSlain || t.minotaurSlain.seat === i); if (q.goal.cave) return !!t.seats[i].hero && !t.seats[i].computer && !!caveSite(t, i); const at = target(t, i, q.goal); return !(q.goal.at && (!at || at === t.seats[i].place)); };

  function setUp(t, o, gap) {
    t.quests = { rolls: 0, people: [], computer: [], story: null, gap };
    const deal = all(t).filter((q) => playable(t, q));
    const left = all(t).filter((q) => !deal.includes(q));
    if (left.length) gap(null, 'quest-deck', `The twin leaves ${left.map((q) => q.cardCode).join(', ')} out of the deck: ${left.some((q) => q.stages) ? 'a campaign quest\'s stages carry no goal yet, and ' : ''}a card naming a place not in play at this table could never be done here.`);
    t.quests.people = shuffle(t, deal.map((q) => q.id));
    t.quests.computer = shuffle(t, deal.filter((q) => !['story', 'castle', 'shepherd', 'ruin'].includes(q.goal.kind) && !q.goal.cave).map((q) => q.id));
    if (t.seats.some((s) => s.computer)) gap(null, 'quest-computer-deck', 'Computer players draw from a quest deck of their own, so none of them ever takes a card a person could have had (the designer\'s ask, 2026-12-14). Book I has no computer players.');
    /* a game may begin with one card on top: the start sheet's "free play with the Odyssey" */
    if (o.questFirst && t.quests.people.includes(o.questFirst)) t.quests.people = [o.questFirst, ...t.quests.people.filter((x) => x !== o.questFirst)];
    for (const s of t.seats) s.quests = { held: [], offers: [], done: [], gone: [] };
  }
  const deckOf = (t, i) => (t.seats[i].computer ? t.quests.computer : t.quests.people);

  /* ------------------------------------------------------------ saying it */

  function say(t, i, text, kind = '') { t.seats[i].town.log.push({ round: t.round, kind, text }); return true; }
  function bad(t, i, text) { say(t, i, text, 'bad'); return false; }

  /** What a card pays, in words: its figures, then its note. */
  function paysText(q) {
    const r = q.reward || {}, bits = [];
    if (r.coin) bits.push(`${r.coin}${sym()}`);
    if (r.vp) bits.push(`${r.vp.toLocaleString('en-GB')} victory points`);
    if (r.mana) bits.push(`${r.mana.qty} mana`);
    for (const id of r.items || []) bits.push((itemOf(id) || { name: id }).name);
    const deeds = E.questDeeds(q);
    return [bits.length ? bits.join(', ') : null, `${deeds} deed${deeds === 1 ? '' : 's'}`, r.note || null].filter(Boolean).join('; ');
  }

  /** The task in words for seat i, its place named where the card says "the nearest". */
  function taskText(t, i, q) {
    if (atHome(t, q)) return homeCard().task;
    const at = q.goal && q.goal.at === 'nearest' ? nearestOf(t, i) : null;
    return at ? q.task.replace(/the nearest settlement that is not yours/, `${placeName(at)} (the nearest settlement that is not yours)`) : q.task;
  }

  /* ------------------------------------------------------------ how one reaches you */

  /** Draw the top card for seat i (an omen, a rumour or a notice): it is offered. */
  function draw(t, i, how, only) {
    const deck = deckOf(t, i), s = t.seats[i];
    for (let tries = deck.length; tries > 0; tries--) {
      const id = deck.shift();
      const q = qOf(id);
      if (!q || (only && !only(q)) || !forSeat(t, i, q) || (q.goal.kind === 'story' && t.quests.story)) { deck.push(id); continue; }
      s.quests.offers.push({ id, how, round: t.round });
      const where = { omen: 'An omen on the road', rumour: 'A rumour at the inn', notice: 'A notice on the town hall', castle: 'The lord of the castle has a task' }[how];
      return say(t, i, `${where}: ${q.name} (${q.cardCode}). ${hookOf(t, q)} ${taskText(t, i, q)} Pays ${paysText(q)}. Accept or decline it (Law 15.1).`, 'good');
    }
    return say(t, i, 'The quest deck has nothing for you just now.');
  }

  /** The omen result of a discovery roll (Law 11.2.8). */
  function omen(t, i) { if (!t.quests) return false; return draw(t, i, 'omen'); }

  /** Why seat i may not accept offered card `id`, or null. */
  function refusal(t, i, id) {
    const s = t.seats[i], q = qOf(id), h = s.hero;
    if (!s.quests.offers.some((o) => o.id === id)) return 'That card is not offered to you.';
    if (h && !E.canAccept(h.level, q)) return `${q.name} prints level ${q.minLevel}, and ${h.name} is level ${h.level}: decline it (Law 15.1, ${R.level.track} gate).`;
    if (atHome(t, q)) {
      if (!h) return `${q.name} is a fight in the Labyrinth, and you have no hero to go in: decline it.`;
      if (s.computer) return 'A computer player never goes in to the Minotaur.';
    } else if (q.goal.cave) {
      if (!h) return `${q.name} is a fight in a cave, and you have no hero to go in: decline it.`;
      if (s.computer) return 'A computer player never takes a card that shuts a monster in a cave.';
      if (!caveSite(t, i)) return `No road out of ${placeName(s.place)} has a hills or mountain hex to put the cave on: decline it.`;
    }
    if (q.goal.kind === 'story') {
      if (s.computer) return 'A computer player never takes a story quest.';
      if (t.quests.story) return `${t.seats[t.quests.story.seat].name} is already playing a story; one at a time at a table.`;
    }
    return null;
  }

  function accept(t, i, id, gap) {
    const no = refusal(t, i, id);
    if (no) return bad(t, i, no);
    const s = t.seats[i], q = qOf(id);
    s.quests.offers = s.quests.offers.filter((o) => o.id !== id);
    const hq = { id, since: t.round, count: 0, picked: false };
    s.quests.held.push(hq);
    say(t, i, `Accepted: ${q.name}. ${taskText(t, i, q)}${q.goal.within ? ` Inside ${q.goal.within} rounds: by the end of round ${t.round + q.goal.within - 1}.` : ''}`, 'good');
    if (atHome(t, q)) { if (t.minotaurSlain && t.minotaurSlain.seat === i) complete(t, i, hq); }   // his slayer is paid the moment the card is taken
    else if (q.goal.cave) digCave(t, i, q);
    if (q.goal.kind === 'story') return startStory(t, i, q, gap);
    check(t);
    return true;
  }

  function decline(t, i, id) {
    const s = t.seats[i], o = s.quests.offers.find((x) => x.id === id);
    if (!o) return bad(t, i, 'That card is not offered to you.');
    s.quests.offers = s.quests.offers.filter((x) => x !== o);
    deckOf(t, i).push(id);
    return say(t, i, `Declined: ${qOf(id).name} goes to the bottom of the deck for somebody else.`);
  }

  /** A rumour at an inn where the hero stands (Law 8.7.2, 15.1). */
  function rumourWhy(t, i) {
    const s = t.seats[i], h = s.hero;
    if (!h) return 'This game has no heroes.';
    if (h.road || h.sea || h.port || !h.at) return `${h.name} is not at a settlement.`;
    if (!global.Heroes.innAt(t, h.at)) return `There is no inn at ${placeName(h.at)}.`;
    const coin = QR().rumourCoin, purse = h.at === s.place ? s.town.coin : h.purse;
    if (purse < coin) return `A rumour costs ${coin}${sym()}, and ${h.at === s.place ? 'the town holds' : `${h.name} carries`} ${purse}${sym()}.`;
    if (h.rumour === t.round) return `${h.name} has bought a rumour today.`;
    return null;
  }
  function rumour(t, i) {
    const no = rumourWhy(t, i);
    if (no) return bad(t, i, no);
    const s = t.seats[i], h = s.hero, coin = QR().rumourCoin;
    if (h.at === s.place) s.town.coin -= coin; else h.purse -= coin;
    h.rumour = t.round;
    say(t, i, `${h.name} buys a round at the inn for ${coin}${sym()} and listens.`);
    return draw(t, i, 'rumour');
  }

  function abandon(t, i, id) {
    const s = t.seats[i], hq = s.quests.held.find((x) => x.id === id);
    if (!hq) return bad(t, i, 'You hold no such quest.');
    if (qOf(id).goal.cave && !atHome(t, qOf(id))) {
      if (s.hero && s.hero.battle && s.hero.battle.shut) return bad(t, i, `${s.hero.name} is in the cave with ${beast(s.hero.battle.monster)}: ${qOf(id).name} cannot be given up in the middle of the fight.`);
      freeCave(t, id);
    }
    s.quests.held = s.quests.held.filter((x) => x !== hq);
    s.quests.gone.push(id);
    if (t.quests.story && t.quests.story.seat === i && qOf(id).goal.kind === 'story') t.quests.story.given = true;
    return say(t, i, `Given up: ${qOf(id).name} leaves the game, and its deeds with it (Law 15.1).`, 'bad');
  }

  /* ------------------------------------------------------------ doing it */

  /** Who could hand goods over at `place` for seat i: the hero standing there, the trader standing there. */
  function carriers(t, i, place) {
    const s = t.seats[i], h = s.hero, tr = s.town.trader, out = [];
    if (h && !h.road && !h.sea && !h.fallen && h.at === place) out.push({ who: h.name, stock: h.pack, kit: h.kit });
    if (tr && tr.at === place && tr.pack) out.push({ who: 'your trader', stock: tr.pack.stock, kit: [] });
    return out;
  }

  /** Hand a delivery over if it can be: true when done. */
  function deliver(t, i, hq, q) {
    const g = q.goal, at = target(t, i, g);
    if (!at) return false;
    const cs = carriers(t, i, at);
    if (!cs.length) return false;
    if (g.good) {
      const have = cs.reduce((n, c) => n + (c.stock[g.good] || 0), 0);
      if (have < g.qty) return false;
      let left = g.qty;
      for (const c of cs) { const n = Math.min(left, c.stock[g.good] || 0); c.stock[g.good] -= n; if (!c.stock[g.good]) delete c.stock[g.good]; left -= n; }
      say(t, i, `${cs[0].who === 'your trader' ? 'Your trader' : cs[0].who} hands ${g.qty} ${D.name('commodity', g.good)} over at ${placeName(at)}.`, 'good');
      return true;
    }
    if (g.item) {
      for (const c of cs) {
        const k = c.kit.findIndex((x) => g.item.includes(x.id));
        if (k < 0) continue;
        const it = itemOf(c.kit[k].id);
        c.kit.splice(k, 1);
        say(t, i, `${c.who} hands the ${(it ? it.name : 'item').toLowerCase()} over at ${placeName(at)}.`, 'good');
        return true;
      }
    }
    return false;
  }

  /** A letter carried from one place to another. */
  function carry(t, i, hq, q) {
    const g = q.goal, h = t.seats[i].hero;
    if (!h || h.road || h.sea) return false;
    if (!hq.picked && h.at === g.from) { hq.picked = true; say(t, i, `${h.name} takes up what is to be carried at ${placeName(g.from)}.`); }
    return hq.picked && h.at === g.at;
  }

  /** Look at every held quest that is done by standing somewhere with something: deliveries and carrying. */
  function check(t) {
    if (!t.quests) return;
    t.seats.forEach((s, i) => {
      for (const hq of s.quests.held.slice()) {
        const q = qOf(hq.id), k = q.goal.kind;
        if ((k === 'deliver' && deliver(t, i, hq, q)) || (k === 'carry' && carry(t, i, hq, q))) complete(t, i, hq);
      }
    });
  }

  /** A monster slain by seat i's hero, on `route` (or nowhere on a road). */
  function slain(t, i, monster, route) {
    if (!t.quests) return;
    const s = t.seats[i], r = route && routeOf(route);
    for (const hq of s.quests.held.slice()) {
      const q = qOf(hq.id), g = q.goal;
      if (g.kind === 'shepherd' && g.monster === monster) { say(t, i, D.raw.library.words.fightDone, 'good'); complete(t, i, hq); continue; }
      if (g.kind !== 'slay') continue;
      if (g.monster && g.monster !== monster) continue;
      if (g.on === 'home-road' && !atHome(t, q) && !(r && r.between.includes(s.place))) continue;
      if (g.at && !(r && r.between.includes(g.at))) continue;
      complete(t, i, hq);
    }
    if (t.minotaurSlain && monster === D.raw.labyrinth.minotaur.monster) gone(t, i);
  }
  /** The Minotaur is slain by seat i: his card, if anybody else holds it or is offered it, leaves the game, and they draw another (P-125). */
  function gone(t, i) {
    t.seats.forEach((s, k) => {
      if (k === i) return;
      for (const x of [...s.quests.held, ...s.quests.offers]) {
        const q = qOf(x.id);
        if (!atHome(t, q)) continue;
        s.quests.held = s.quests.held.filter((y) => y !== x); s.quests.offers = s.quests.offers.filter((y) => y !== x);
        s.quests.gone.push(q.id);
        say(t, k, `${t.minotaurSlain.by} has slain ${beast(q.goal.monster)}: ${q.name} leaves the game, and you draw another.`);
        draw(t, k, 'notice');
      }
    });
  }
  /**
   * A card with more than one way through it (goal kind `shepherd`, P-123): a monster
   * sits on the road out of the seat's town, and the hero, standing at home, may fight
   * it, give it what it likes, or - having read the book about it - go the book's way.
   * Each way with why it may not be taken now, or null. The book is never needed.
   */
  function waysOf(t, i, q) {
    const s = t.seats[i], h = s.hero, g = q.goal, W = D.raw.library.words, name = D.name('commodity', g.gift.good).toLowerCase();
    const m = D.raw.monsters.monsters.find((x) => x.id === g.monster);
    const not = !h ? 'This game has no heroes.' : h.fallen ? `${h.name} is down, and in no state for it.` : h.battle ? (h.battle.monster === m.id ? 'You are in the fight already: see it out, or run.' : `${h.name} is in a fight.`)
      : h.road || h.sea || h.port || h.at !== s.place ? `The cart waits at your own gate: ${h.name} must be at ${placeName(s.place)}.` : null;
    const held = (s.town.stock[g.gift.good] || 0) + (h ? h.pack[g.gift.good] || 0 : 0);
    return [
      { way: 'fight', name: `${W.fight} (strength ${m.strength}, health ${m.health})`, why: not },
      { way: 'wine', name: W.wine, why: not || (held < g.gift.qty ? `That takes ${g.gift.qty} ${(D.byId.commodity.get(g.gift.good) || {}).unit || ''} of ${name}, from your store or ${h.name}'s pack: you have ${held}.` : null) },
      ...(global.Keep.hasRead(t, i, g.book) ? [{ way: 'sheep', name: W.sheep, why: not }] : []),
    ];
  }
  function takeWay(t, i, a, gap) {
    const s = t.seats[i], h = s.hero, hq = s.quests.held.find((x) => x.id === a.id), q = hq && qOf(hq.id);
    if (!hq || q.goal.kind !== 'shepherd') return bad(t, i, 'You hold no such quest.');
    const g = q.goal, W = D.raw.library.words, w = waysOf(t, i, q).find((x) => x.way === a.way);
    if (!w) return bad(t, i, a.way === 'sheep' ? W.unread : 'He may be fought, or given wine.');
    if (w.why) return bad(t, i, w.why);
    const to = nearestOf(t, i), r = D.raw.places.routes.find((x) => x.between.includes(s.place) && x.between.includes(to)), lairs = (t.lairs || []).filter((x) => x.route === r.id);
    const mine = (x) => x.monster === g.monster && x.route === r.id;
    /* the hex he sits on: the nearest one to your gate that no other monster lairs on */
    const order = r.ground.map((_, k) => k); if (r.between[0] !== s.place) order.reverse();
    const his = lairs.find(mine), free = order.find((k) => !lairs.some((x) => x.hex === k)), hex = his ? his.hex : free === undefined ? order[0] : free;
    if (a.way === 'fight') {
      const m = D.raw.monsters.monsters.find((x) => x.id === g.monster);
      return global.Battles.begin(t, i, { card: m, name: m.name, strength: m.strength, armour: m.armour, pace: m.pace, health: m.health, ...(his ? { lair: his } : {}) }, { kind: 'road', route: r.id, hex, cave: true }, gap);   // `cave`: whoever runs, runs home, not along the road
    }
    if (a.way === 'wine') {
      let left = g.gift.qty;
      const pack = Math.min(left, h.pack[g.gift.good] || 0);
      if (pack) { h.pack[g.gift.good] -= pack; if (!h.pack[g.gift.good]) delete h.pack[g.gift.good]; left -= pack; }
      if (left) E.take(s.town, g.gift.good, left);
    }
    if (t.lairs) t.lairs = t.lairs.filter((x) => !mine(x));   // a fight lost earlier had left him sitting there
    say(t, i, a.way === 'wine' ? W.wineDone : W.sheepDone, 'good');
    return complete(t, i, hq);
  }
  /** A cave entered by seat i's hero. */
  function caved(t, i) {
    if (!t.quests) return;
    for (const hq of t.seats[i].quests.held.slice()) if (qOf(hq.id).goal.kind === 'cave') complete(t, i, hq);
  }
  /** Something done in the castle by seat i (docs/js/keep.js): the card that asks for it is finished. */
  function castle(t, i, what) {
    if (!t.quests) return;
    for (const hq of t.seats[i].quests.held.slice()) { const g = qOf(hq.id).goal; if (g.kind === 'castle' && g.what === what) complete(t, i, hq); }
  }
  /** Something done for the ruined castle by seat i (docs/js/raven.js): the card that asks for it is finished. */
  function ruin(t, i, what) {
    if (!t.quests) return;
    for (const hq of t.seats[i].quests.held.slice()) { const g = qOf(hq.id).goal; if (g.kind === 'ruin' && g.what === what) complete(t, i, hq); }
  }
  /** The lord of the castle gives the next of the castle's own cards in the deck, the ruined castle's among them. */
  const fromCastle = (t, i) => draw(t, i, 'castle', (q) => q.goal.kind === 'castle' || q.goal.kind === 'ruin');
  /** A hex of road laid by seat i on `route`. */
  function laid(t, i, route) {
    if (!t.quests) return;
    const s = t.seats[i], r = routeOf(route);
    if (!r || !r.between.includes(s.place)) return;
    for (const hq of s.quests.held.slice()) {
      const q = qOf(hq.id);
      if (q.goal.kind !== 'lay') continue;
      hq.count += 1;
      if (hq.count >= q.goal.qty) complete(t, i, hq);
      else say(t, i, `${q.name}: ${hq.count} of ${q.goal.qty} hexes laid.`);
    }
  }

  /** Deeds for the hero (Law 16.2), and a point for every one (score.json deed). */
  function deeds(t, i, n, why) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (!h || !(n > 0)) return;
    const before = h.level;
    const { record, milestones } = E.addDeeds({ level: h.level, deeds: h.deeds }, n);
    h.level = record.level; h.deeds = record.deeds;
    h.owed.push(...milestones);
    const row = D.raw.score.points.find((p) => p.id === 'deed');
    E.addPoints(town, n * row.scores, row.condition, `${n} deed${n === 1 ? '' : 's'}: ${why}`);
    say(t, i, `${h.name} earns ${n} deed${n === 1 ? '' : 's'}${h.level > before ? ` and rises to level ${h.level}` : ''} (${h.deeds} toward the next).`, 'good');
  }

  /** Law 15.1: take the reward printed on the card, then the deeds. */
  function complete(t, i, hq) {
    const s = t.seats[i], q = qOf(hq.id), r = q.reward || {}, h = s.hero, town = s.town;
    s.quests.held = s.quests.held.filter((x) => x !== hq);
    s.quests.done.push(q.id);
    if (q.goal.cave && !atHome(t, q)) freeCave(t, q.id);
    say(t, i, `Done: ${q.name} (${q.cardCode}).`, 'good');
    if (r.coin) { town.coin += r.coin; say(t, i, `${r.coin}${sym()} into the town's purse.`, 'good'); }
    if (r.vp) { const row = D.raw.score.points.find((p) => p.id === 'quest'); E.addPoints(town, r.vp, row.condition, q.name); }
    if (r.mana && h) { if (global.Arcana) global.Arcana.gain(t, h, r.mana.qty); else h.mana += r.mana.qty; say(t, i, `${h.name} takes ${r.mana.qty} mana.`, 'good'); }
    for (const id of r.items || []) {
      const it = itemOf(id);
      if (h && it && h.kit.length < global.Heroes.kitSlots()) { h.kit.push({ id, wear: it.wear === undefined ? null : it.wear, uses: it.uses === undefined ? null : it.uses }); say(t, i, `${h.name} takes up the ${it.name.toLowerCase()}.`, 'good'); }
      else (town.items = town.items || []).push(id);
    }
    if (r.note && q.goal.kind !== 'story' && t.quests.gap) t.quests.gap(i, `quest-favour-${q.id}`, `${q.name}'s standing reward is in words ("${r.note}"), which the twin does not play yet.`);
    if (q.goal.kind === 'story') return true;
    deeds(t, i, E.questDeeds(q), q.name);
    return true;
  }

  /* ------------------------------------------------------------ a story quest */

  /**
   * The campaign as one player's table (Law 15.1, story quest): one seat - the
   * player's own, with the story's hero on it - the real table's round, phase,
   * log and hero dice. campaign.js plays it exactly as it plays a campaign table
   * of one, and never touches the real seats, towns or event deck.
   */
  function storyTable(t) {
    const st = t.quests && t.quests.story;
    if (!st) return null;
    if (st.view) return st.view;
    const v = {
      campaign: null, heroes: true,
      get seats() { return [st.vseat]; },
      get round() { return t.round; },
      get phase() { return st.over ? 'over' : t.phase; },
      set phase(x) { if (x === 'over') st.over = true; },
      get log() { return t.log; },
      get seed() { return t.seed; },
      get heroRolls() { return t.heroRolls; },
      set heroRolls(x) { t.heroRolls = x; },
    };
    st.view = v;
    return v;
  }

  function startStory(t, i, q, gap) {
    const C = global.Campaigns, s = t.seats[i];
    const c = D.raw.campaigns.campaigns.find((x) => x.id === q.goal.campaign);
    const lead = D.raw.characters.characters.find((x) => x.id === (c.cast.hero || c.cast.odysseus));
    t.quests.story = { seat: i, id: q.id, campaign: c.id, vseat: { name: s.name, place: s.place, town: s.town, hero: null, done: false }, view: null, over: false, chapters: 0 };
    const v = storyTable(t);
    t.quests.story.vseat.hero = global.Heroes.newHero(v, t.quests.story.vseat, lead, null, { quiet: true });
    /* the campaign's own setup notes about the towns are a campaign TABLE's; here the towns play on */
    C.setUp(v, c.id, (seat, kind, text) => { if (kind !== 'campaign-towns') gap(i, kind, text); });
    say(t, i, `${c.name} is set out beside your town (Law 15.1, story quest): you are its one voice, and your own hero and town play on. The story button opens it.`, 'good');
    return true;
  }

  /** A story move by seat i, while it holds a story quest. */
  function storyAct(t, i, a, gap) {
    const st = t.quests && t.quests.story;
    if (!st || st.seat !== i || st.given) return bad(t, i, 'You are not playing a story.');
    const ok = global.Campaigns.act(storyTable(t), 0, a, (seat, kind, text) => gap(i, kind, text));
    storyTally(t);
    return ok;
  }

  /** Chapters finished since last time: a deed each (rules.json quests.story); the story home: the card's reward. */
  function storyTally(t) {
    const st = t.quests && t.quests.story;
    if (!st || st.given) return;
    const ca = storyTable(t).campaign;
    if (!ca) return;
    const n = ca.told.length - st.chapters;
    if (n > 0) { st.chapters = ca.told.length; deeds(t, st.seat, n * QR().story.deedsPerChapter, `${n} chapter${n === 1 ? '' : 's'} of ${D.raw.campaigns.campaigns.find((c) => c.id === st.campaign).name}`); }
    if (ca.won && !st.paid) {
      st.paid = true;
      const hq = t.seats[st.seat].quests.held.find((x) => x.id === st.id);
      if (hq) complete(t, st.seat, hq);
    }
  }

  /* ------------------------------------------------------------ dawn and night */

  /** Dawn: a notice on every town hall whose hero holds no quest and has none up (rules.json quests.notice). */
  function dawn(t) {
    if (!t.quests) return;
    t.seats.forEach((s, i) => {
      if (s.quiet || s.town.over) return;
      if (s.quests.held.some((hq) => qOf(hq.id).goal.kind !== 'story')) return;
      if (s.quests.offers.some((o) => o.how === 'notice')) return;
      draw(t, i, 'notice');
    });
  }

  /** Night: the story's night, deliveries a trader brought in, offers left unanswered declined, limits run out. */
  function night(t, gap) {
    if (!t.quests) return;
    const st = t.quests.story;
    if (st && !st.given && !st.over) { global.Campaigns.night(storyTable(t), (seat, kind, text) => gap(st.seat, kind, text)); storyTally(t); }
    check(t);
    t.seats.forEach((s, i) => {
      for (const o of s.quests.offers.slice()) { s.quests.offers = s.quests.offers.filter((x) => x !== o); deckOf(t, i).push(o.id); say(t, i, `${qOf(o.id).name} was not answered by nightfall: declined, to the bottom of the deck.`); }
      for (const hq of s.quests.held.slice()) {
        const q = qOf(hq.id);
        if (q.goal.within && t.round >= hq.since + q.goal.within - 1) {
          s.quests.held = s.quests.held.filter((x) => x !== hq);
          s.quests.gone.push(q.id);
          say(t, i, `${q.name} ran out of rounds: it leaves the game (${QR().lapse.split('.')[0].toLowerCase()}).`, 'bad');
        }
      }
    });
  }

  /* ------------------------------------------------------------ moves */

  function act(t, i, a, gap) {
    if (!t.quests) return bad(t, i, 'This game was set without the quest deck.');
    t.quests.gap = gap;
    const what = a.do || '';
    if (what === 'way' && t.books) return takeWay(t, i, a, gap);
    if (!VERBS.includes(what)) return bad(t, i, `A quest move is one of: quest, accept, decline, rumour, give, abandon.`);
    switch (what) {
      case '': case 'look': return show(t, i);
      case 'accept': return accept(t, i, a.id, gap);
      case 'decline': return decline(t, i, a.id);
      case 'rumour': return rumour(t, i);
      case 'abandon': return abandon(t, i, a.id);
      case 'give': {
        const hq = t.seats[i].quests.held.find((x) => x.id === a.id);
        if (!hq) return bad(t, i, 'You hold no such quest.');
        const q = qOf(hq.id);
        if (q.goal.kind !== 'deliver' || !deliver(t, i, hq, q)) return bad(t, i, `Nothing to hand over: ${taskText(t, i, q)}`);
        return complete(t, i, hq);
      }
      default: return false;
    }
  }

  function show(t, i) {
    const v = view(t, i);
    say(t, i, `Quests held: ${v.held.length ? v.held.map((x) => `${x.name} (${x.progress})`).join('; ') : 'none'}. Offered: ${v.offers.length ? v.offers.map((x) => x.name).join(', ') : 'nothing'}. ${v.deck} card${v.deck === 1 ? '' : 's'} in the deck.`);
    return true;
  }

  /* ------------------------------------------------------------ reading it (for a screen) */

  /** How far a held quest has got, in words. */
  function progressText(t, i, hq, q) {
    const g = q.goal, at = target(t, i, g);
    const left = g.within ? ` · ${Math.max(0, hq.since + g.within - t.round)} round${hq.since + g.within - t.round === 1 ? '' : 's'} left` : '';
    switch (g.kind) {
      case 'deliver': return `due at ${placeName(at)}${left}`;
      case 'carry': return `${hq.picked ? `carried, due at ${placeName(g.at)}` : `to be taken up at ${placeName(g.from)}`}${left}`;
      case 'lay': return `${hq.count} of ${g.qty} hexes laid`;
      case 'slay': if (atHome(t, q)) return homeCard().where.replace(/\.$/, ''); if (g.cave) { const c = caveOf(t, q.id), r = c && routeOf(c.route); return r ? `${beast(g.monster)}, in the cave on hex ${c.hex + 1} of the road to ${placeName(r.between.find((x) => x !== t.seats[i].place))}` : `${beast(g.monster)}, in his cave`; } return g.monster ? `the ${(D.raw.monsters.monsters.find((m) => m.id === g.monster) || { name: g.monster }).name}, near ${placeName(g.at)}` : 'any monster on a road out of your town';
      case 'cave': return 'any cave, with a light';
      case 'castle': return g.what === 'ring' ? (global.Keep.view(t, i).carry.includes('ring') ? 'found: hand it to the lord' : `at the castle: ${global.Keep.clue(t, i, 'ring').split(': ').pop()}`) : 'at the castle beside your village';
      case 'ruin': return global.Raven.progress(t, i);
      case 'shepherd': return `the giant sits on the road out of ${placeName(t.seats[i].place)}`;
      case 'story': { const st = t.quests.story; const ca = st && storyTable(t).campaign; return ca ? `${ca.told.length} of ${D.raw.campaigns.cards.filter((k) => k.campaign === g.campaign).length} chapters finished${ca.lost ? ' - the rounds ran out' : ''}` : 'not begun'; }
      default: return '';
    }
  }

  /**
   * Everything a screen needs about seat i's quests, changing nothing: what it
   * holds and how far each has got, what is offered and whether it may be taken
   * (refusal, the same words act gives), whether a rumour may be bought here.
   */
  function view(t, i) {
    if (!t.quests) return null;
    const s = t.seats[i];
    const card = (q) => ({ id: q.id, code: q.cardCode, name: q.name, hook: hookOf(t, q), task: taskText(t, i, q), pays: paysText(q), kind: q.goal.kind, minLevel: q.minLevel || 0, complexity: q.complexity, story: q.goal.kind === 'story', ...(atHome(t, q) ? { maze: true } : q.goal.cave ? { cave: true } : {}) });
    return {
      held: s.quests.held.map((hq) => { const q = qOf(hq.id); return { ...card(q), since: hq.since, progress: progressText(t, i, hq, q), at: target(t, i, q.goal), ...(q.goal.kind === 'shepherd' ? { ways: waysOf(t, i, q), tip: global.Keep.hasRead(t, i, q.goal.book) ? null : D.raw.library.words.unread } : {}) }; }),
      offers: s.quests.offers.map((o) => ({ ...card(qOf(o.id)), how: o.how, why: refusal(t, i, o.id) })),
      done: s.quests.done.map((id) => card(qOf(id))),
      gone: s.quests.gone.map((id) => card(qOf(id))),
      rumour: { coin: QR().rumourCoin, why: rumourWhy(t, i) },
      deck: deckOf(t, i).length,
      story: t.quests.story && t.quests.story.seat === i && !t.quests.story.given ? { campaign: t.quests.story.campaign, chapters: t.quests.story.chapters } : null,
    };
  }

  /* ------------------------------------------------------------ a computer player */

  /**
   * A computer player answers its offers by one rule: take a delivery to the
   * nearest settlement when the town holds twice the goods now, and a road to
   * lay; decline everything else, and give up what it has held six rounds.
   */
  function botMoves(T, t, i, record) {
    if (!t.quests) return 0;
    const s = t.seats[i];
    let n = 0;
    /* one it has sat on for a while without doing is given up, so the notices keep coming */
    for (const hq of s.quests.held.slice()) if (t.round - hq.since >= 6) { const a = { kind: 'quest', do: 'abandon', id: hq.id }; T.act(t, i, a); if (record) record(a); n++; }
    for (const o of s.quests.offers.slice()) {
      const q = qOf(o.id), g = q.goal;
      const take = !refusal(t, i, o.id) && ((g.kind === 'deliver' && g.at === 'nearest' && g.good && (s.town.stock[g.good] || 0) >= g.qty * 2) || g.kind === 'lay');
      const a = { kind: 'quest', do: take ? 'accept' : 'decline', id: o.id };
      T.act(t, i, a); if (record) record(a); n++;
    }
    return n;
  }
  /** The goods a computer player's trader should carry to `to` for a quest it holds: { good: qty } or null. */
  function wanted(t, i, to) {
    if (!t.quests) return null;
    const s = t.seats[i];
    for (const hq of s.quests.held) {
      const q = qOf(hq.id), g = q.goal;
      if (g.kind === 'deliver' && g.good && target(t, i, g) === to && (s.town.stock[g.good] || 0) >= g.qty) return { [g.good]: g.qty };
    }
    return null;
  }

  global.Quests = { setUp, dawn, night, act, view, check, omen, slain, caved, laid, castle, ruin, fromCastle, storyAct, storyTable, storyTally, botMoves, wanted, nearestOf, caveSite, caveOf, playable, refusal, rumourWhy, VERBS };
})(typeof window !== 'undefined' ? window : globalThis);
