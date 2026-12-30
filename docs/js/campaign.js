/*
 * game1 campaign - a story read in order, played in text (ADVENTURE.md step 9,
 * GOOD-TO-GREAT 3.5). The first is Homer's Odyssey.
 *
 *   Law 15.2.1    two ways to play, chosen at setup: a table set with a campaign
 *   Law 15.2.2    its board, its cast dealt, its cards stacked by chapter; the
 *                 event deck drawn only when a card says so
 *   Law 15.2.3.1  a card is turned when the story reaches it
 *   Law 15.2.3.2  read aloud first (`told`), then what the card says under play
 *   Law 15.2.3.3  the dice decide the price, never the outcome
 *   Law 15.2.3.4  a chapter that goes wrong is replayed from its first line, and passed the second time
 *   Law 15.2.4.1  won by the table together, inside the game's rounds
 *
 * A card's play is in words for the table and, beside the words, as data: its
 * `does`, a list of steps in the order the card prints them (data/campaigns.json
 * `steps` says what each kind is). This file walks those steps and nothing
 * else; it holds no chapter of its own. A monster's own rule is read off the data
 * beside its words too (monsters.json `specialDoes`, P-92).
 *
 * Every move is a seat's move through Table.act, kind `story`:
 *   story                 where the story stands (changes nothing)
 *   story turn            turn the next card, when the story has reached it
 *   story roll [as F]     make the roll the card asks of your figure (or of F, a figure nobody holds)
 *   story fight [as F]    an exchange in the chapter's battle
 *   story choose <x>      where a card offers a fork
 *   story say [as F]      say aloud what the card asks (no roll)
 * A battle with no blow struck by day is fought at nightfall (Law 12.2.1), and the
 * party sails, rests and waits at night, as a ship does.
 *
 * The party moves as one figure on the campaign's own board (the board a
 * campaign names, Law 15.2.2.1), never the Atlas. A figure nobody holds - a
 * companion with one player at the table, a household with fewer players than
 * cards - is run by the player who holds Odysseus, "the one voice at the table".
 *
 * A campaign whose cast names one `hero` (The Labyrinth: Theseus) deals only that
 * one. Every other player brings a hero of their own from free play, a companion
 * out of health goes home and its player brings another on the next card, and the
 * cards say what the Odyssey's leave open. `ownHeroes` is that difference, and
 * nothing here names one campaign's figures but the poem's own rules.
 *
 * Where the cards leave something unsaid, the twin does the least it can and
 * writes it down in `gaps` (R-167 to R-184 in docs/review/06-playtest.md).
 * `view` is a reader for a screen (ADVENTURE.md step 10): it changes nothing.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const R = D.rules;
  const E = global.Engine;
  const H = () => global.Heroes;

  const CD = () => D.raw.campaigns;
  const campaignOf = (id) => CD().campaigns.find((c) => c.id === id) || null;
  const cardsOf = (id) => CD().cards.filter((k) => k.campaign === id).sort((a, b) => a.chapter - b.chapter);
  const charOf = (id) => D.raw.characters.characters.find((c) => c.id === id) || null;
  const monsterOf = (id) => D.raw.monsters.monsters.find((m) => m.id === id) || null;
  const boardOf = (c) => (D.raw.maps || []).find((m) => m.id === c.map) || null;
  const faces = () => R.conflict.battleDice.faces;
  const VERBS = ['', 'look', 'turn', 'roll', 'fight', 'choose', 'say'];
  /** "the Cicones'", "Circe's". */
  const of = (name) => (/s$/.test(name) ? `${name}'` : `${name}'s`);

  /* ------------------------------------------------------------ the board */

  /** The six hexes round one, on an odd-r pointy board (the campaign's own grid). */
  function around(col, row) {
    const odd = row & 1;
    const d = odd ? [[1, 0], [-1, 0], [0, -1], [1, -1], [0, 1], [1, 1]] : [[1, 0], [-1, 0], [-1, -1], [0, -1], [-1, 1], [0, 1]];
    return d.map(([dc, dr]) => [col + dc, row + dr]);
  }
  const SOUTH_WEST = (col, row) => (row & 1 ? [col, row + 1] : [col - 1, row + 1]);
  const legend = (map) => map.legend || {};
  const terrainAt = (map, col, row) => (map.rows[row] && map.rows[row][col] !== undefined ? legend(map)[map.rows[row][col]] : null);
  const codeOf = (id) => ((D.raw.terrain.terrains || []).find((x) => x.id === id) || {}).code || null;
  const onBoard = (map, col, row) => row >= 0 && row < map.rows.length && col >= 0 && col < map.rows[row].length;
  /** What a ship pays for a hex (travel.json ship hexCost), or null where it may not go. */
  function shipCost(map, col, row) {
    const mode = D.raw.travel.modes.list.find((m) => m.id === 'ship');
    const code = codeOf(terrainAt(map, col, row));
    return code && mode.hexCost[code] != null ? mode.hexCost[code] : null;
  }
  /** A place or a region of the board, as the hex it stands on: a settlement's own hex, a region's label. */
  function siteHex(map, site) {
    if (!site) return null;
    if (site.place) { const s = (map.settlements || []).find((x) => x.id === site.place); if (s) return [s.col, s.row]; }
    if (site.region) { const r = (map.regions || []).find((x) => x.id === site.region); if (r) return r.labelAt.slice(); }
    return null;
  }
  const siteName = (map, site) => {
    if (!site) return 'nowhere';
    const s = site.place && (map.settlements || []).find((x) => x.id === site.place);
    if (s) return s.name;
    const r = site.region && (map.regions || []).find((x) => x.id === site.region);
    return r ? r.name : (site.place || site.region);
  };
  /** The region a hex of land belongs to: the region whose label is nearest (a board's regions print their label, not their hexes). */
  function regionAt(map, col, row) {
    let best = null, d = Infinity;
    for (const r of map.regions || []) { const x = dist(r.labelAt, [col, row]); if (x < d) { d = x; best = r.id; } }
    return best;
  }
  /** Hex distance on an odd-r grid. */
  function dist(a, b) {
    const cube = ([c, r]) => { const x = c - (r - (r & 1)) / 2; return [x, r, -x - r]; };
    const [p, q] = [cube(a), cube(b)];
    return Math.max(Math.abs(p[0] - q[0]), Math.abs(p[1] - q[1]), Math.abs(p[2] - q[2]));
  }
  /**
   * The cheapest way over water from `from` to beside `to` (Dijkstra on the
   * ship's hex costs): a list of [col, row, cost] from the first hex sailed into
   * to the last. A start ashore puts out from it; the goal is any water hex next
   * to the site, or the site itself where it is water.
   */
  function course(map, from, to) {
    const key = (c, r) => `${c},${r}`;
    const goal = new Set([key(...to), ...around(...to).map((x) => key(...x))]);
    const best = new Map([[key(...from), 0]]), prev = new Map();
    const open = [[0, from[0], from[1]]];
    while (open.length) {
      open.sort((a, b) => a[0] - b[0]);
      const [d, c, r] = open.shift();
      if (d > (best.get(key(c, r)) ?? Infinity)) continue;
      if (goal.has(key(c, r)) && (shipCost(map, c, r) != null || key(c, r) === key(...to))) {
        const path = [];
        for (let k = key(c, r); k !== key(...from); k = prev.get(k)) { const [pc, pr] = k.split(',').map(Number); path.unshift([pc, pr, shipCost(map, pc, pr) ?? 1]); }
        return path;
      }
      for (const [nc, nr] of around(c, r)) {
        if (!onBoard(map, nc, nr)) continue;
        const cost = shipCost(map, nc, nr);
        if (cost == null) continue;
        const nd = d + cost;
        if (nd < (best.get(key(nc, nr)) ?? Infinity)) { best.set(key(nc, nr), nd); prev.set(key(nc, nr), key(c, r)); open.push([nd, nc, nr]); }
      }
    }
    return null;
  }

  /** The hex of a region nearest its mark that has water beside it, for a mark that stands inland. */
  function shoreOf(map, region, mark) {
    let best = null;
    for (let r = 0; r < map.rows.length; r++) for (let c = 0; c < map.rows[r].length; c++) {
      if (shipCost(map, c, r) != null || regionAt(map, c, r) !== region) continue;
      if (!around(c, r).some(([nc, nr]) => onBoard(map, nc, nr) && shipCost(map, nc, nr) != null)) continue;
      const d = dist([c, r], mark);
      if (!best || d < best.d) best = { d, at: [c, r] };
    }
    return best ? best.at : null;
  }

  /* ------------------------------------------------------------ telling it */

  /** The story is the whole table's: every line goes to every seat's log. */
  function tell(t, text, kind = '') {
    for (const s of t.seats) s.town.log.push({ round: t.round, kind, text });
    t.log.push({ round: t.round, text, ...(t.phase === 'actions' ? {} : { night: true }) });
    return true;
  }
  /** A figure's name, or the card's for one not yet dealt (Eumaeus before chapter 17). */
  const who = (t, id) => (t.campaign.figures[id] || charOf(id) || { name: id }).name;
  const bad = (t, i, text) => { t.seats[i].town.log.push({ round: t.round, kind: 'bad', text }); return false; };

  /* ------------------------------------------------------------ setup */

  /**
   * Who sits where before the heroes are dealt (Law 15.2.2.2): Odysseus to the
   * first seat, one companion to each of the others in deck order (cast.companions).
   * A seat's own pick is overruled: the campaign deals its cast.
   */
  /** The hero the story is about, always a player's: the Odyssey's cast says `odysseus`, a campaign written since says `hero`. */
  const heroId = (c) => c.cast.hero || c.cast.odysseus;
  /**
   * Whether the other players bring heroes of their own (cast.companions): a
   * campaign whose cast names a `hero` deals only that one, and each other seat
   * keeps the hero it chose from free play. The Odyssey deals the whole crew.
   */
  const ownHeroes = (c) => !!c.cast.hero;
  /** The heroes a seat brings when it named none: the free-play deck, less every campaign's own cast. */
  const brought = () => D.raw.characters.characters.filter((x) => !x.campaign).map((x) => x.id);
  function seatList(id, list) {
    const c = campaignOf(id);
    if (!c) throw new Error(`no such campaign: ${id}`);
    const seats = list && list.length ? list : [{}];
    if (seats.length < c.players.min || seats.length > c.players.max) throw new Error(`${c.name} is for ${c.players.min} to ${c.players.max} players`);
    if (ownHeroes(c)) {
      const taken = new Set([heroId(c), ...(c.cast.hosts || [])]);
      const theirs = seats.map((s, i) => { const x = i && s.character && charOf(s.character) && !taken.has(s.character) ? s.character : null; if (x) taken.add(x); return x; });
      return seats.map((s, i) => { const x = i === 0 ? heroId(c) : theirs[i] || brought().find((y) => !taken.has(y)); taken.add(x); return { ...s, character: x }; });
    }
    const deck = c.cast.heroes.wanderings.filter((x) => x !== c.cast.odysseus);
    return seats.map((s, i) => ({ ...s, character: i === 0 ? c.cast.odysseus : deck[i - 1] }));
  }

  /** A figure's hero, shaped as hero.js shapes a seat's, for a figure nobody holds or one taken up mid-act. */
  function heroFor(t, i, card) {
    return H().newHero(t, t.seats[i == null ? 0 : i], card, null, { quiet: true });
  }

  /**
   * The table is set: the campaign's own state beside the seats. `from` is a
   * playtest scenario (a chapter to begin at, everything before it taken as the
   * poem took it); no rule prints it.
   */
  function setUp(t, id, gap, from) {
    const c = campaignOf(id), map = boardOf(c);
    const st = {};
    for (const line of c.setup) {
      const m = line.match(/stores at setup: (.*?) - /);
      if (m) for (const part of m[1].split(',')) { const [n, g] = part.trim().split(/\s+/); st[g] = Number(n); }
    }
    t.campaign = {
      id, map: c.map, act: ownHeroes(c) ? c.acts[0].id : 'wanderings', deck: cardsOf(id).map((k) => k.chapter), open: [], ready: null,
      at: siteHex(map, ownHeroes(c) ? cardsOf(id)[0].site : { place: 'troy' }), fleet: { ships: 0, rowers: 0 }, hold: {}, raft: null,
      figures: {}, marks: {}, stores: st, board: [], foe: null, told: [], won: null, lost: null, replays: 0,
    };
    const ca = t.campaign;
    t.seats.forEach((s, i) => { figure(t, s.hero.id, i); s.hero.party = true; });
    gap(null, 'campaign-towns', `Law 15.2.2.4 sets "everything else" up as in free play, so every player has a town; ${ownHeroes(c) ? c.name : 'the Odyssey'} never goes to one. The twin holds every town still for the whole campaign: no labour, no feeding, no events (R-167).`);
    gap(null, 'campaign-food', ownHeroes(c) ? `${c.name} prints no food for the party, and a hero away from home goes hungry every night (Law 8.6.1.1); the twin feeds the party (R-168).`
      : 'The Odyssey prints no food for the party except on the Cattle of the Sun, and a hero away from home goes hungry every night (Law 8.6.1.1); the twin feeds the party, and asks for food only where a card does (R-168).');
    tell(t, `${c.name}: ${c.subtitle}. The cards are stacked by chapter, chapter 1 on top (Law 15.2.2.3).`, 'head');
    if (from && from > 1) skipTo(t, from, gap);
    ca.ready = ca.deck[0];
  }

  /** A figure of the cast, held by seat `i` (or nobody). */
  function figure(t, id, i) {
    const ca = t.campaign;
    if (ca.figures[id]) return ca.figures[id];
    const seat = i == null ? null : i;
    const hero = seat != null && t.seats[seat].hero && t.seats[seat].hero.id === id ? t.seats[seat].hero : heroFor(t, seat, charOf(id));
    hero.party = true;
    return (ca.figures[id] = { id, name: hero.name, seat, hero, out: false, held: 0, pig: false, with: 'party' });
  }
  const live = (ca) => Object.values(ca.figures).filter((f) => !f.out);
  const companions = (t) => { const c = campaignOf(t.campaign.id); return ownHeroes(c) ? [] : c.cast.heroes.wanderings.filter((x) => x !== c.cast.odysseus); };
  /** The seat that runs a figure: its own, or the one voice (whoever holds Odysseus). */
  const voice = (t) => { const f = t.campaign.figures[heroId(campaignOf(t.campaign.id))]; return f && f.seat != null ? f.seat : 0; };
  const runs = (t, i, f) => f.seat === i || (f.seat == null && i === voice(t));
  /** The lead: Odysseus, or whoever the campaign is about (heroId). */
  const odysseus = (t) => t.campaign.figures[heroId(campaignOf(t.campaign.id))];

  const own = (t) => ownHeroes(campaignOf(t.campaign.id));
  /** The act a chapter is in, where the campaign's acts say which chapters are theirs. */
  function actFor(t, n) { const a = campaignOf(t.campaign.id).acts.find((x) => x.chapters && n >= x.chapters[0] && n <= x.chapters[1]); if (own(t) && a) t.campaign.act = a.id; }

  /** A playtest scenario: begin at chapter `from`, the cards before it taken as the poem took them, with nothing rolled. */
  function skipTo(t, from, gap) {
    const ca = t.campaign, cards = cardsOf(ca.id);
    for (const k of cards) {
      if (k.chapter >= from) break;
      ca.deck = ca.deck.filter((n) => n !== k.chapter);
      ca.told.push(k.chapter);
      for (const s of k.does) quick(t, s, gap);
    }
    /* the party stands where the chapter begins: every card before it ended there */
    const first = cards.find((k) => k.chapter === from);
    if (first && first.site) ca.at = siteHex(boardOf(campaignOf(ca.id)), first.site);
    actFor(t, from);
    tell(t, `A playtest scenario: the story begins at chapter ${from}, everything before it as the ${own(t) ? 'story' : 'poem'} had it.`, 'bad');
  }
  /** What a step leaves behind when it is taken as the poem took it, with nothing rolled (skipTo). */
  function quick(t, s, gap) {
    const ca = t.campaign, map = boardOf(campaignOf(ca.id));
    switch (s.kind) {
      case 'deal-cast': return dealCast(t, s, gap);
      case 'fleet': return fleet(t, s);
      case 'hold': return hold(t, s);
      case 'put-away': return putAway(t, s.who, gap, true);
      case 'mark': if (s.clear) delete ca.marks[s.flag]; else ca.marks[s.flag] = true; return null;
      case 'carried': case 'stand': ca.at = siteHex(map, s.to || s.at); return null;
      case 'sail': if (own(t)) hostsAshore(ca); if (s.to && s.to !== 'next') ca.at = siteHex(map, s.to); return null;
      case 'deal': return own(t) ? deal(t, s) : null;
      case 'end-act': ca.act = 'household'; return null;
      case 'join': for (const f of live(ca)) f.with = 'party'; return null;
      case 'item': return item(t, s);
      case 'heal': return null;
      default: return null;
    }
  }

  /* ------------------------------------------------------------ the cards */

  const cardAt = (t, n) => cardsOf(t.campaign.id).find((k) => k.chapter === n);
  /** The next card in the stack that is not open or done. */
  const nextCard = (t) => t.campaign.deck.find((n) => !t.campaign.open.some((o) => o.chapter === n));

  /** Law 15.2.3.1 and 15.2.3.2: turn a card, read it aloud, then play it. */
  function turn(t, n, gap) {
    const ca = t.campaign, k = cardAt(t, n);
    ca.deck = ca.deck.filter((x) => x !== n);
    ca.open.push({ chapter: n, at: 0, steps: k.does.slice(), wait: null, began: t.round });
    if (ca.ready === n) ca.ready = null;
    if (own(t)) { actFor(t, n); bringAnother(t); }
    tell(t, `Chapter ${n}, ${k.name} (${k.cardCode}, ${bookWords(t, k)}). Read aloud: ${k.told}`, 'head');
    tell(t, `Play: ${(k.onScreen || {}).play || k.play}`);
    return run(t, gap);
  }

  /** Who may take a battle no one is named for: one try between them, or everybody's until one is won. */
  const anyHero = (s) => (s.mustWin ? 'Every hero may try, until an exchange is won.' : 'Any one hero fights.');
  /** Where a card's story is told: the Odyssey's cards number its books, a later campaign's name theirs. */
  const bookWords = (t, k) => (own(t) ? k.books : `Book${/-|,| /.test(k.books) ? 's' : ''} ${k.books}`);
  /**
   * A companion whose health ran out went home to rest, and its player brings
   * another hero on the next card (cast.companions): the next free-play hero not
   * yet in the story, or, with none left, one who has had the rest.
   */
  function bringAnother(t) {
    const ca = t.campaign;
    t.seats.forEach((s, i) => {
      if (Object.values(ca.figures).some((f) => f.seat === i && !f.out)) return;
      const id = brought().find((x) => !ca.figures[x]) || Object.values(ca.figures).find((f) => f.out && f.id !== odysseus(t).id)?.id;
      if (!id) return;
      const f = figure(t, id, null);
      if (f.out) { f.out = false; f.hero.out = false; f.hero.health = f.hero.box.health; }
      f.seat = i; s.hero = f.hero; f.hero.party = true;
      tell(t, `${s.name} brings another hero: ${f.name}.`, 'good');
    });
  }

  /**
   * Walk every open card's steps until each waits for a move or a night. A
   * step returns true when it is done, or sets `o.wait` and returns false.
   */
  function run(t, gap) {
    const ca = t.campaign;
    for (let guard = 0; guard < 200; guard++) {
      let moved = false;
      for (const o of ca.open.slice()) {
        if (o.wait || ca.won || ca.lost) continue;
        const s = o.steps[o.at];
        if (!s) { done(t, o); moved = true; continue; }
        if (step(t, o, s, gap)) { o.at += 1; moved = true; }
      }
      if (!moved) break;
    }
    return true;
  }

  /** A card whose steps are all played (Law 15.2.3.5). */
  function done(t, o) {
    const ca = t.campaign;
    ca.open = ca.open.filter((x) => x !== o);
    ca.told.push(o.chapter);
    tell(t, `Chapter ${o.chapter} is done.`, 'good');
    /* "When the chapter is done, turn the next" (Law 15.2.3.5). */
    if (!ca.open.length && !ca.ready && !ca.won) { ca.ready = nextCard(t); if (ca.ready) tell(t, `Chapter ${ca.ready} is ready to turn.`); }
  }

  /* ------------------------------------------------------------ the steps */

  function step(t, o, s, gap) {
    const ca = t.campaign, c = campaignOf(ca.id), map = boardOf(c);
    switch (s.kind) {
      case 'deal-cast': return dealCast(t, s, gap);
      case 'stand': ca.at = siteHex(map, s.at); return tell(t, `The party stands at ${siteName(map, s.at)}.`);
      case 'fleet': { fleet(t, s); tell(t, `The fleet board: H ${ca.fleet.ships} ship${own(t) && ca.fleet.ships === 1 ? '' : 's'}, P ${ca.fleet.rowers} rowers.`, s.set && s.set.ships === 0 ? 'bad' : ''); if (s.aboard === 'lost') gap(null, 'campaign-aboard', 'The Laestrygonians sink eleven ships "with every companion aboard them" and the card does not say who sailed in which; the twin has every named companion aboard Odysseus\'s ship, because the later cards name them (R-169).'); return true; }
      case 'hold': return hold(t, s, gap);
      case 'note': return (s.words || [s.text]).map((x) => tell(t, x)).length > 0;
      case 'mark':
        if (s.clear) delete ca.marks[s.flag]; else ca.marks[s.flag] = t.round;
        return tell(t, s.text || `${s.flag}.`);
      case 'read': { const k = cardAt(t, s.chapter); return tell(t, `Read aloud now, before its turn: chapter ${s.chapter}, ${k.name}. ${k.told}`); }
      case 'deal': return deal(t, s);
      case 'put-away': putAway(t, s.who, gap); return true;
      case 'end-act': return endAct(t, s, gap);
      case 'join': for (const f of live(ca)) f.with = 'party'; return tell(t, 'The household joins Odysseus: one party again.');
      case 'item': return item(t, s, gap);
      case 'coin': { const f = ca.figures[s.who]; f.hero.purse += s.add; return tell(t, `${f.name} takes ${s.add}${R.currency.symbol} in gifts.`, 'good'); }
      case 'heal': return heal(t, s);
      case 'wound': { const f = ca.figures[s.who]; f.hero.health += s.health; tell(t, `${f.name} takes ${-s.health} from ${s.text || 'a blow'} and may not strike back: health ${f.hero.health}.`, 'bad'); return falls(t, f, gap, o) || true; }
      case 'strip': { const f = ca.figures[s.who], h = f.hero; h.kit = []; h.purse = 0; h.pack = {}; return tell(t, `${f.name} comes ashore with nothing: kit, purse and pack are gone.`, 'bad'); }
      case 'stores': o.stores = s; return true;
      case 'loom': ca.marks.loom = true; gap(null, 'campaign-loom', 'Penelope\'s loom "undoes one thing a round", and the card does not say one thing of what; the twin undoes nothing (R-170).'); return tell(t, 'Penelope sets up her loom.');
      case 'until':
        if (ca.marks[s.event]) return true;
        o.wait = { kind: 'event', event: s.event };
        return false;
      case 'turn':
        if (s.chapter) { if (!ca.open.some((x) => x.chapter === s.chapter)) turn(t, s.chapter, gap); return true; }
        ca.ready = nextCard(t);
        if (ca.ready) tell(t, `The story has reached chapter ${ca.ready}: turn it (Law 15.2.3.1).`);
        return true;
      case 'win': return win(t);
      case 'sail': return sail(t, o, s, gap);
      case 'blown': return blown(t, s, gap);
      case 'carried': ca.at = siteHex(map, s.to); return tell(t, `${s.text || ''} The party is at ${siteName(map, s.to)}.`.trim());
      case 'wait': case 'rest': case 'swim': case 'raft': case 'host': case 'eat':
        o.wait = { kind: 'nights', left: s.rounds || 1, step: s };
        if (s.kind === 'host') o.wait.left = 1;
        tell(t, waitText(t, s), s.kind === 'swim' ? 'bad' : '');
        if (s.kind === 'raft') { ca.raft = { hull: s.hull, as: s.as }; }
        if (s.kind === 'rest' && s.health === null) gap(null, 'campaign-rest-health', 'A host\'s rest gives "all strength back" or nothing at all, and the card does not say health; a night\'s sleep already puts strength back (Law 8.6.1.3), so the twin mends nothing (R-171).');
        return false;
      case 'ashore': return ashore(t, o, s);
      case 'battle': case 'contest': return battle(t, o, s, gap);
      case 'sleep': return sleep(t, s, gap);
      case 'blind': case 'cling': case 'roll':
        o.wait = { kind: 'roll', who: s.who, step: s };
        tell(t, `${ca.figures[s.who] ? ca.figures[s.who].name : s.who} must roll: ${rollText(s)}.`);
        return false;
      case 'leave': ca.board = ca.board.filter((x) => x.kind !== 'monster'); return tell(t, 'The party leaves under the rams, at any pace (the Cyclops\'s card).');
      case 'pigs': return pigs(t, s, gap);
      case 'song': return song(t, s, gap);
      case 'choose':
        o.wait = { kind: 'choose', options: Object.keys(s.options), step: s };
        if (!o.forked) gap(null, 'campaign-fork', `Chapter ${o.chapter} offers a choice (${Object.keys(s.options).join(' or ')}), and Law 15.2.3.3 says "a card never offers a fork the story did not take" (R-172).`);
        return tell(t, `A choice: ${Object.keys(s.options).join(' or ')}. The poem took ${s.story}.`) && false;
      case 'toll': return toll(t, s);
      case 'whirl': return whirl(t, o, s, gap);
      case 'wreck': ca.raft = null; return tell(t, 'Poseidon\'s storm: the raft is wrecked.', 'bad');
      case 'tell': {
        /* "each of the other players": everybody but whoever holds the lead, and a table of one says nothing */
        const left = t.seats.map((_, i) => i).filter((i) => s.each !== 'others' || odysseus(t).seat !== i);
        if (!left.length) return true;
        o.wait = { kind: 'say', who: 'each', left, step: s };
        return tell(t, own(t) ? `Each ${s.each === 'others' ? 'other player' : 'player'} in turn says ${s.what}.` : `Each player names ${s.what}, in order.`) && false;
      }
      case 'say': o.wait = { kind: 'say', who: s.who, step: s }; return tell(t, `${who(t, s.who)} says ${s.what}.`) && false;
      case 'voyage': return voyage(t, o, s, gap);
      default: gap(null, 'campaign-step', `A step of kind "${s.kind}" has no player yet.`); return true;
    }
  }

  function waitText(t, s) {
    switch (s.kind) {
      case 'wait': return s.text || `The party spends ${s.rounds} round${s.rounds === 1 ? '' : 's'} here.`;
      case 'rest': return `The party rests ${s.rounds} round${s.rounds === 1 ? '' : 's'}${own(t) ? '' : ' at its host\'s table'}${s.free ? ', free' : ''}${s.health === 'full' ? ', all health back' : ''}${s.leave === false ? ', and may not leave' : ''}.`;
      case 'swim': return `${odysseus(t).name} swims ${s.rounds} rounds, losing ${-s.health} health each${s.drowns === false ? '; Ino\'s veil keeps him from drowning' : ''}.`;
      case 'raft': return `${odysseus(t).name} builds a raft in ${s.rounds} round, run as a ${s.as} with hull ${s.hull}.`;
      case 'host': return `${who(t, s.by)} keeps the party: ${s.mend} health a round, free.`;
      case 'eat': return `A month's storm: the party eats ${s.food} food a round for ${s.rounds} rounds, or ${s.else}.`;
      default: return '';
    }
  }
  const rollText = (s) => {
    const m = s.monster ? monsterOf(s.monster) : null;
    const r = s.kind === 'blind' && m ? m.specialDoes.blind : s.kind === 'cling' && m ? { ...m.specialDoes.cling, ...s } : s;
    return `${r.dice} ${r.colour} di${r.dice === 1 ? 'e' : 'ce'}, ${r.atLeast} or more`;
  };

  function fleet(t, s) {
    const f = t.campaign.fleet;
    if (s.set) Object.assign(f, s.set);
    if (s.add) for (const [k, v] of Object.entries(s.add)) f[k] = Math.max(0, f[k] + v);
    return true;
  }
  function hold(t, s, gap) {
    const ca = t.campaign, h = ca.hold, name = (id) => D.name('commodity', id);
    for (const [id, n] of Object.entries(s.add || {})) h[id] = (h[id] || 0) + n;
    for (const [id, n] of Object.entries(s.spend || {})) {
      if ((h[id] || 0) < n && gap) gap(null, 'campaign-hold-short', `A card spends ${n} ${name(id)} the hold does not have (${h[id] || 0}).`);
      h[id] = Math.max(0, (h[id] || 0) - n); if (!h[id]) delete h[id];
    }
    if (!gap) return true;
    const what = [...Object.entries(s.add || {}).map(([id, n]) => `${n} ${name(id)} aboard`), ...Object.entries(s.spend || {}).map(([id, n]) => `${n} ${name(id)} spent`)].join(', ');
    return tell(t, `The hold: ${what}.`);
  }

  /** Deal a monster or a character onto the encounter board (Law 11.3.1.2), run by the player to the left of Odysseus's (11.3.1.3). */
  function deal(t, s) {
    const ca = t.campaign, card = s.monster ? monsterOf(s.monster) : charOf(s.character);
    const runBy = (voice(t) + 1) % t.seats.length;
    ca.board.push({ kind: s.monster ? 'monster' : s.as, id: card.id, name: card.name, strength: card.strength, armour: card.armour || 0, health: card.health, pace: card.pace ?? (card.start && card.start.pace), extraDie: !!s.extraDie, runBy, asleep: false, blind: false });
    const b = ca.board[ca.board.length - 1];
    return tell(t, `${card.name} is dealt onto the encounter board${s.as ? ` as ${s.as === 'host' ? 'a host' : 'an adversary'}` : ''}: H${b.health ?? '-'} S${b.strength} A${b.armour} P${b.pace ?? '-'}${b.extraDie ? ', a third red die' : ''}, run by ${t.seats[runBy].name} (Law 11.3.1.3).`);
  }
  const onBoardCard = (t, id) => t.campaign.board.find((b) => b.id === id) || null;

  /** Put figures away (cast.companions): a seat whose figure goes takes up the next companion not yet dealt, then "a man of the crew". */
  function putAway(t, who, gap, quietly) {
    const ca = t.campaign;
    for (const w of who) {
      if (w === 'companions') { for (const f of live(ca)) if (f.id !== odysseus(t).id) away(t, f, gap, quietly, false); continue; }
      if (w === 'choice') {
        /* "one other companion of the Cyclops's choosing": the player running him makes no choice for him (Law 12.2.6, P-87); the twin takes the companion no later card names. */
        const named = new Set(cardsOf(ca.id).filter((k) => !ca.told.includes(k.chapter) && !ca.open.some((o) => o.chapter === k.chapter)).flatMap((k) => k.meets.characters));
        const pool = live(ca).filter((f) => companions(t).includes(f.id) || f.crew);
        const pick = pool.filter((f) => !named.has(f.id)).pop() || pool.filter((f) => f.id !== odysseus(t).id).pop();
        if (gap && !quietly) gap(null, 'campaign-choice', 'The Cyclops eats "one other companion of the Cyclops\'s choosing", and the player running a monster makes no choice for it (Law 12.2.6, P-87); the twin takes the companion no later card names (R-173).');
        if (pick) away(t, pick, gap, quietly, true);
        continue;
      }
      const f = ca.figures[w] || (companions(t).includes(w) ? figure(t, w, null) : null);
      if (f && !f.out) away(t, f, gap, quietly, true);
      else if (!f) { ca.board = ca.board.filter((b) => b.id !== w); if (!quietly) tell(t, `${charOf(w) ? charOf(w).name : w} is put away.`, 'bad'); }
    }
    return true;
  }
  function away(t, f, gap, quietly, takeUp) {
    const ca = t.campaign;
    f.out = true;
    ca.board = ca.board.filter((b) => b.id !== f.id);
    if (!quietly) tell(t, `${f.name} is put away.`, 'bad');
    if (f.seat == null) return;
    const i = f.seat; f.seat = null;
    if (!takeUp || ca.act !== 'wanderings') { t.seats[i].hero.out = true; return; }
    /* the next companion not yet dealt, in deck order; then a man of the crew */
    const nextId = companions(t).find((id) => !ca.figures[id]);
    if (nextId) {
      const nf = figure(t, nextId, null); nf.seat = i; t.seats[i].hero = nf.hero; nf.hero.party = true;
      if (!quietly) tell(t, `${t.seats[i].name} takes up ${nf.name}.`);
      return;
    }
    const k = Object.values(ca.figures).filter((x) => x.crew).length + 1;
    const base = D.raw.peoples.peoples.find((p) => p.id === 'human');
    const card = { ...charOf(f.id), id: `crew-${k}`, name: 'a man of the crew', strength: base.strength.base, startsWith: [], traits: [], start: { ...charOf(f.id).start, burden: base.burden.base }, cardCode: null };
    const nf = { id: card.id, name: card.name, seat: i, hero: heroFor(t, i, card), out: false, held: 0, pig: false, with: 'party', crew: true };
    nf.hero.party = true; ca.figures[card.id] = nf; t.seats[i].hero = nf.hero;
    if (gap) gap(i, 'campaign-crew', '"A man of the crew" plays at "the human base numbers (peoples.json human)", which print a strength and a burden and no health or pace; the twin gives him the health and pace of the companion he replaces (R-174).');
    if (!quietly) tell(t, `${t.seats[i].name} plays on as a man of the crew: S${base.strength.base}, the human base.`);
  }

  function dealCast(t, s, gap) {
    const ca = t.campaign, c = campaignOf(ca.id);
    if (s.act) {
      /* Act I: the seats were dealt at setup (seatList); companions nobody holds are the one voice's. */
      const held = t.seats.length - 1;
      if (t.seats.length === 1) tell(t, 'One player: the companions are run as the poem runs them, by the one voice at the table.');
      for (const id of companions(t)) if (!ca.figures[id] && companions(t).indexOf(id) >= held) figure(t, id, null);
      return true;
    }
    const target = s.to, given = new Set();
    for (const id of s.who) {
      /* a seat whose figure is put away: the household goes to the players with no card, in seat order */
      let seat = null;
      for (let i = 0; i < t.seats.length; i++) if (t.seats[i].hero.out && !given.has(i)) { seat = i; break; }
      const f = figure(t, id, null);
      f.out = false;
      f.with = target === 'no-card' ? 'party' : 'household';
      if (seat != null) { given.add(seat); f.seat = seat; t.seats[seat].hero = f.hero; f.hero.party = true; f.hero.out = false; tell(t, `${t.seats[seat].name} is dealt ${f.name}.`); }
      else tell(t, `${f.name} is dealt to nobody: the one voice runs ${f.name}.`);
    }
    if (s.who.length > t.seats.length - 1 && target === 'not-with-odysseus') gap(null, 'campaign-household-seats', `The Telemachy deals ${s.who.length} cards "to the players not at Ogygia", and ${t.seats.length - 1} player${t.seats.length === 2 ? ' is' : 's are'} there; the twin gives the rest to the one voice, as Act I does its companions (R-175).`);
    return true;
  }

  function endAct(t, s, gap) {
    const ca = t.campaign;
    ca.act = 'household';
    for (const se of t.seats) if (se.hero.id !== odysseus(t).id) se.hero.out = true;
    for (const f of Object.values(ca.figures)) if (f.id !== odysseus(t).id) { f.out = true; f.seat = null; }
    ca.board = [];
    return tell(t, 'End of Act I. Odysseus\'s player keeps Odysseus; the other players wait for the household.', 'head');
  }

  function item(t, s, gap) {
    const f = t.campaign.figures[s.who], it = H().itemOf(s.give);
    if (!it) return true;
    /* a hero who started with one (Theseus and the sword) has the one, not two */
    const has = own(t) && f.hero.kit.some((k) => k.id === it.id);
    if (!has && f.hero.kit.length >= H().kitSlots()) f.hero.kit.shift();
    if (!has) f.hero.kit.push({ id: it.id, wear: it.wear === undefined ? null : it.wear, uses: it.uses === undefined ? null : it.uses });
    return gap ? tell(t, `${f.name} takes up the ${it.name.toLowerCase()} (${it.class}, battle ${it.battle ?? 0}).`, 'good') : true;
  }

  function heal(t, s) {
    const ca = t.campaign;
    const who = s.who === 'ithaca' ? live(ca) : [ca.figures[s.who]].filter(Boolean);
    for (const f of who) f.hero.health = f.hero.box.health;
    return tell(t, `${who.map((f) => f.name).join(', ')} ${who.length === 1 ? 'is' : 'are'} at full health.`, 'good');
  }

  /* ------------------------------------------------------------ sailing */

  /** The party's pace at sea: the fleet's rowers (campaigns.json fleet), or the raft's own vehicle. */
  const pace = (t) => (t.campaign.raft ? (D.raw.travel.modes.list.find((m) => m.id === t.campaign.raft.as) || { pace: 0 }).pace : t.campaign.fleet.rowers);

  /** A host stays behind when the party leaves, unless a card has marked them aboard (Ariadne, "ariadne-aboard"). */
  function hostsAshore(ca) { ca.board = ca.board.filter((b) => b.kind !== 'host' || ca.marks[`${b.id}-aboard`]); }
  function sail(t, o, s, gap) {
    const ca = t.campaign, map = boardOf(campaignOf(ca.id));
    const next = cardAt(t, nextCard(t) || -1);
    const site = s.to === 'next' ? (next ? next.site : null) : (s.to || s.toward);
    if (!site) return true;
    /* the party leaves its host's table behind it */
    hostsAshore(ca);
    let goal = siteHex(map, site);
    if (s.legs) {
      o.wait = { kind: 'nights', left: s.legs, step: s, goal, site };
      return tell(t, `The party sets out for ${siteName(map, site)}: ${s.legs} leg${s.legs === 1 ? '' : 's'}${s.discovery === false ? ', no discovery roll' : ''}${s.text ? `, ${s.text}` : ''}.`) && false;
    }
    /* on foot, inside one region: the next leg */
    const here = regionAt(map, ...ca.at);
    if (site.place && regionAt(map, ...goal) === here && shipCost(map, ...ca.at) == null) {
      o.wait = { kind: 'nights', left: 1, step: s, goal, site, foot: true };
      return tell(t, `The party walks to ${siteName(map, site)}: one leg.`) && false;
    }
    let path = course(map, ca.at, goal);
    if (!path && site.region) {
      /* The region's mark stands inland, out of the ship's reach: land at its nearest shore. */
      const shore = shoreOf(map, site.region, goal);
      if (shore) { path = course(map, ca.at, shore); goal = shore; gap(null, 'campaign-inland', `${siteName(map, site)}'s mark on the board stands inland, with no water beside it, and the card sails there; the twin lands at the shore of ${siteName(map, site)} nearest its mark (R-185).`); }
    }
    if (!path) { gap(null, 'campaign-no-course', `No water joins the party to ${siteName(map, site)}, and the twin puts it there (R-185).`); ca.at = goal; return true; }
    o.wait = { kind: 'sail', path, goal, site, step: s };
    if (s.to === 'next') gap(null, 'campaign-next-leg', 'Most cards end without saying how the party reaches the next card ("the card before it says when", Law 15.2.3.1); the twin sails on for the next card\'s site at the fleet\'s pace and turns it there (R-176).');
    if (s.discovery !== false) gap(null, 'campaign-discovery', 'Some cards say "no discovery roll", so a leg on the campaign board rolls one; the board prints no discovery table, and the twin rolls none (R-178).');
    return tell(t, `The party sails for ${siteName(map, site)}: ${path.length} hexes, ${path.reduce((n, x) => n + x[2], 0)} of pace at ${pace(t)} a leg.`) && false;
  }

  /** One leg at nightfall along the course. */
  function leg(t, o) {
    const ca = t.campaign, w = o.wait, map = boardOf(campaignOf(ca.id));
    let budget = pace(t);
    if (budget <= 0) { tell(t, 'The fleet has no rowers, and does not move.', 'bad'); return false; }
    while (w.path.length && budget >= w.path[0][2]) { const [c, r, cost] = w.path.shift(); ca.at = [c, r]; budget -= cost; }
    if (w.path.length && budget === pace(t)) { const [c, r] = w.path.shift(); ca.at = [c, r]; }   // a hex dearer than a whole leg: one a leg
    if (!w.path.length) { ca.at = w.goal; tell(t, `The party makes ${siteName(map, w.site)}.`, 'good'); return true; }
    tell(t, `The party sails a leg: ${w.path.length} hexes to ${siteName(map, w.site)}.`);
    return false;
  }

  function blown(t, s, gap) {
    const ca = t.campaign, map = boardOf(campaignOf(ca.id));
    const face = H().roll(t, 6), strip = D.raw.pricing.volatility.steps.find((x) => x.faces.includes(face));
    const n = strip.add + s.add;
    gap(null, 'campaign-green', '"Roll the green die and add 4": the green die is read on its strip as -2, 0 or +2 (data/pricing.json volatility), and the card does not say whether the face or the strip is meant; the twin reads the strip (R-179).');
    let [c, r] = ca.at;
    for (let k = 0; k < n; k++) {
      const [nc, nr] = SOUTH_WEST(c, r);
      if (!onBoard(map, nc, nr)) break;
      c = nc; r = nr;
      if (shipCost(map, c, r) == null) break;   // ends where it lands
    }
    ca.at = [c, r];
    return tell(t, `The green die shows ${face} (${strip.label}): the fleet is blown ${n} hexes south-west in one leg, no discovery roll, and ends at ${c},${r}.`, 'bad');
  }

  /* ------------------------------------------------------------ the people in it */

  /** Figures that can act now: in the party, not put away, not held, not pigs. */
  const able = (t, f) => f && !f.out && f.held <= 0 && !f.pig && f.hero.health > 0 && (f.with === 'party' || f.with === 'household');

  function ashore(t, o, s) {
    const ca = t.campaign;
    const who = live(ca).filter((f) => f.id !== odysseus(t).id).slice(0, s.count);
    o.wait = { kind: 'roll', who: who.map((f) => f.id), left: who.map((f) => f.id), step: s };
    return tell(t, `${who.map((f) => f.name).join(', ')} go ashore, Odysseus last. Each rolls ${s.roll.dice} ${s.roll.colour} die: on ${s.roll.failOn.join('-').replace(/-.*-/, '-')} he has eaten.`) && false;
  }

  function pigs(t, s, gap) {
    const ca = t.campaign;
    const pool = live(ca).filter((f) => companions(t).includes(f.id) || f.crew);
    const n = Math.ceil(pool.length / 2);
    const turned = pool.filter((f) => f.id !== s.of).slice(-n);
    for (const f of turned) f.pig = true;
    gap(null, 'campaign-pigs', '"Eurylochus\'s half of the party is turned to pigs" does not say which figures are his half; the twin turns the later half of the companions in deck order, and not Eurylochus, who in the poem comes back to tell it (R-180).');
    return tell(t, `${turned.length ? turned.map((f) => f.name).join(', ') : 'Nobody'} ${turned.length === 1 ? 'is' : 'are'} turned to pigs and cannot act.`, 'bad');
  }

  function sleep(t, s, gap) {
    const ca = t.campaign, b = onBoardCard(t, s.monster), m = monsterOf(s.monster);
    const wine = s.on.commodity, have = ca.hold[wine] || 0;
    if (!have) gap(null, 'campaign-no-wine', `The ${m.name} is put to sleep on wine and the hold has none.`);
    else { ca.hold[wine] -= 1; if (!ca.hold[wine]) delete ca.hold[wine]; }
    gap(null, 'campaign-wine', 'The Cyclops card and its monster say "the wine puts him to sleep" and neither says how much; the twin pours 1 (R-181).');
    if (b) b.asleep = true;
    return tell(t, `The wine puts ${m.name} to sleep.`, 'good');
  }

  function song(t, s, gap) {
    const ca = t.campaign, m = monsterOf(s.monster), wax = s.wax;
    const have = ca.hold[wax.commodity] || 0;
    if (have >= wax.qty) { ca.hold[wax.commodity] -= wax.qty; if (!ca.hold[wax.commodity]) delete ca.hold[wax.commodity]; }
    else gap(null, 'campaign-no-honey', `The Sirens' card asks 1 honey for the wax, and nothing in the Odyssey puts honey aboard; with none, every companion "goes over the side" and the poem loses none of them there. The twin has the wax aboard, as Homer does, and spends nothing (R-182).`);
    const bound = ca.figures[s.bound];
    if (bound) bound.held = Math.max(bound.held, 1);
    ca.board = ca.board.filter((b) => b.id !== m.id);
    return tell(t, `${have >= wax.qty ? `1 ${D.name('commodity', wax.commodity)} for the wax` : 'The wax'}: every companion is deaf and rows on, the fleet's pace unchanged. ${bound ? bound.name : 'Odysseus'} is bound to the mast, hears everything, and does nothing this round. The party passes ${m.name}: that is the win.`, 'good');
  }

  function toll(t, s) {
    const ca = t.campaign, m = monsterOf(s.monster), r = m.specialDoes;
    ca.fleet.rowers = Math.max(0, ca.fleet.rowers - r.fleetPace);
    ca.board = ca.board.filter((b) => b.id !== m.id);
    return tell(t, `${m.name} takes ${r.crew} men with no roll offered: fleet P -${r.fleetPace}, now ${ca.fleet.rowers}. The ship passes.`, 'bad');
  }

  function whirl(t, o, s, gap) {
    const ca = t.campaign, m = monsterOf(s.monster), r = m.specialDoes.hull;
    const dice = Array.from({ length: r.dice }, () => H().roll(t, faces())), sum = dice.reduce((a, b) => a + b, 0);
    if (sum < r.atLeast) { ca.board = ca.board.filter((b) => b.id !== m.id); return tell(t, `${m.name}: ${dice.join(' + ')} = ${sum} on the red, short of ${r.atLeast}; the ship passes.`, 'good'); }
    tell(t, `${m.name}: ${dice.join(' + ')} = ${sum} on the red. The ship is lost with all hands, and the chapter is replayed from Scylla's side.`, 'bad');
    gap(null, 'campaign-whirl', 'Lost to Charybdis, the ship goes "with all hands" and the chapter is replayed; Law 15.2.3.4 keeps "whatever the party has already lost", which would be the last ship and every companion, and the next card lands that ship with Eurylochus aboard. The twin replays with the ship and its crew as they stood (R-183).');
    ca.replays += 1;
    o.steps.splice(o.at + 1, 0, ...cardAt(t, o.chapter).does.find((x) => x.kind === 'choose').options[s.then]);
    return true;
  }

  function voyage(t, o, s, gap) {
    const ca = t.campaign;
    o.wait = { kind: 'nights', left: s.legs, step: s, voyage: true };
    return tell(t, `${s.who.map((w) => who(t, w)).join(' and ')} sail to ${s.via.join(', then ')}: ${s.legs} legs. ${charOf(s.ambush.by).name}'s ambush waits in the strait home; a ${s.ambush.avoid} leg avoids it.`) && false;
  }

  /* ------------------------------------------------------------ battle */

  /** A battle the card sets (Law 12.2.1): the foe's board, fought by the party, one exchange a round for each figure that fights. */
  function battle(t, o, s, gap) {
    const ca = t.campaign;
    let foe;
    if (s.kind === 'contest') {
      const c = charOf(s.against.character);
      if (s.needs && !ca.marks[s.needs]) gap(null, 'campaign-needs', `${ca.figures[s.who].name} must hold ${s.needs} and does not.`);
      foe = { name: c.name, id: c.id, strength: c.strength, armour: 0, health: null, extraDie: false };
    } else if (s.foe.monster) {
      const b = onBoardCard(t, s.foe.monster), m = monsterOf(s.foe.monster);
      foe = { name: m.name, id: m.id, monster: m.id, strength: m.strength, armour: m.armour || 0, health: b ? b.health : m.health, extraDie: false };
    } else foe = { name: s.foe.name, id: null, strength: s.foe.strength, armour: s.foe.armour, health: s.foe.health, extraDie: !!s.foe.extraDie };
    const m = foe.monster ? monsterOf(foe.monster) : null;
    ca.foe = {
      ...foe, healthBox: foe.health, runBy: (voice(t) + 1) % t.seats.length, exchanges: 0, fought: {}, roll: null,
      limit: s.exchanges || (foe.health === null && !s.mustWin && s.kind !== 'contest' ? 1 : null),
      who: s.who || null, inTurn: s.inTurn || null, mustWin: !!s.mustWin || s.kind === 'contest', won: false,
      range: m && m.specialDoes && m.specialDoes.kind === 'range' ? m.specialDoes.exchanges : 0,
      contest: s.kind === 'contest', loseDie: s.loseDie || null, once: s.once ? { ...s.once, used: false } : null, then: s.then || null, chapter: o.chapter,
    };
    /* a campaign whose heroes are the players' own says both of these on its cards: how long, and who may try */
    if (own(t)) gap = () => {};
    if (foe.health === null && !s.exchanges && s.kind !== 'contest') gap(null, 'campaign-no-health', `${foe.name} has no health on the card; the twin fights ${s.mustWin ? 'until the party wins an exchange' : 'one exchange'} (R-184).`);
    if (!s.inTurn && !s.who) gap(null, 'campaign-party-battle', 'Book I fights a monster hero by hero (Law 12.2.1) and never says how a party of several fights one board together; the twin lets each figure in the party make one exchange a round against it (R-184).');
    o.wait = { kind: 'fight' };
    return tell(t, `A battle: ${foe.name}, S${foe.strength} A${foe.armour}${foe.health != null ? ` H${foe.health}` : ''}${foe.extraDie ? ', a third red die' : ''}, run by ${t.seats[ca.foe.runBy].name}. ${s.inTurn ? `${s.inTurn.filter((w) => !(ca.figures[w] || {}).out).map((w) => who(t, w)).join(', ')} fight in turn.` : s.who ? `${ca.figures[s.who].name} fights.` : own(t) ? anyHero(s) : 'The party fights.'}`, 'bad') && false;
  }

  /** Whose exchange is next, where the card fights in turn. */
  function turnOf(t) {
    const ca = t.campaign, b = ca.foe;
    if (!b.inTurn) return null;
    const order = b.inTurn.filter((w) => able(t, ca.figures[w]));
    return order.find((w) => b.fought[w] !== t.round) || null;
  }

  /** One exchange: a figure against the foe (Engine.battle, rules.json conflict.battle). */
  function exchange(t, i, f, gap, night) {
    const ca = t.campaign, b = ca.foe, h = f.hero;
    const thrown = b.exchanges < b.range;
    const res = E.battle({ rng: () => H().unit(t) }, { strength: h.strength, items: thrown ? [] : h.kit.map((k) => k.id) }, { strength: b.strength, armour: b.armour, extraDie: b.extraDie });
    let turned = 0;
    if (b.once && !b.once.used && res.wounded === 'you' && ca.figures[b.once.who] && !ca.figures[b.once.who].out) {
      /* Mentor "may once turn one red die to a 1": the twin turns the highest the first time the hall would wound a figure (R-184). */
      const dice = res.red.dice.slice(), top = dice[0]; dice[0] = 1; dice.sort((x, y) => y - x);
      const kept = dice.slice(0, R.conflict.battleDice.count).reduce((n, x) => n + x, 0);
      const theirs = res.red.strength + res.red.gear + kept; turned = res.theirs - theirs;
      res.theirs = theirs; res.red.dice = dice;
      res.wounded = res.yours === theirs ? null : (res.yours > theirs ? 'them' : 'you'); res.damage = Math.abs(res.yours - theirs);
      b.once.used = true;
      tell(t, `${ca.figures[b.once.who].name} turns a red ${top} to a 1.`, 'good');
    }
    b.roll = { round: t.round, by: night ? 'night' : 'day', figure: f.id, blue: res.blue, red: res.red, yours: res.yours, theirs: res.theirs, wounded: res.wounded, damage: res.damage, thrown, turned };
    b.exchanges += 1; b.fought[f.id] = t.round;
    for (const card of h.kit.slice()) if (['weapon', 'armour'].includes((H().itemOf(card.id) || {}).class)) H().wearDown(t, f.seat ?? voice(t), card);
    const said = `${thrown ? 'At range, no gear: ' : ''}${f.name} ${res.yours} on the blue against ${of(b.name)} ${res.theirs} on the red`;
    if (res.wounded === 'you') { h.health -= res.damage; tell(t, `${said}: ${f.name} takes ${res.damage}, health ${h.health}.`, 'bad'); }
    else if (res.wounded === 'them') {
      if (b.health !== null) b.health -= res.damage;
      b.won = true;
      tell(t, `${said}: ${b.name} ${b.health !== null ? `takes ${res.damage}, ${Math.max(0, b.health)} left` : own(t) ? 'gives ground' : 'is beaten'}.`, 'good');
    } else tell(t, `${said}: nobody is hurt (Law 12.2.1.3).`);
    const o = ca.open.find((x) => x.chapter === b.chapter);
    if (falls(t, f, gap, o)) return true;
    const over = (b.health !== null && b.health <= 0) || (b.limit && b.exchanges >= b.limit) || (b.mustWin && b.won);
    if (over) {
      tell(t, b.health !== null && b.health <= 0 ? `${b.name} is beaten.` : b.then ? `${b.then}.` : `The battle with ${b.name} is over.`, 'good');
      ca.board = ca.board.filter((x) => x.id !== b.id || x.kind === 'host' || x.kind === 'adversary');
      if (b.contest) { const freed = live(ca).filter((x) => x.pig); for (const x of freed) x.pig = false; if (freed.length) tell(t, `${freed.map((x) => x.name).join(', ')} ${freed.length === 1 ? 'is' : 'are'} men again.`, 'good'); }
      ca.foe = null;
      if (o) { o.wait = null; o.at += 1; }
      run(t, gap);
    }
    return true;
  }

  /**
   * A figure at 0 (Law 12.3.1). Odysseus: the chapter goes wrong and is replayed
   * from its first line, keeping the figures the party has lost, the hero at half
   * health and the foes whole; the second time it goes wrong it is passed at the
   * price it has cost, the hero at 1 health (Law 15.2.3.4, P-101). Anybody else is put away.
   */
  function falls(t, f, gap, o) {
    if (f.hero.health > 0) return false;
    const ca = t.campaign;
    if (f.id !== odysseus(t).id && own(t)) {
      f.out = true; f.hero.out = true;
      const i = f.seat; f.seat = null;
      tell(t, `${f.name} is out of health and goes home to rest.${i == null ? '' : ` ${t.seats[i].name} brings another hero on the next card.`}`, 'bad');
      return false;
    }
    if (f.id !== odysseus(t).id) { tell(t, `${f.name} falls.`, 'bad'); putAway(t, [f.id], gap); gap(null, 'campaign-fall', 'A companion at 0 health is not "the hero" whose fall replays a chapter (Law 15.2.3.4), and Book I carries a fallen hero to a settlement (14.3.1); the twin puts him away, as the poem does its dead (R-174).'); return false; }
    if (!o) return false;
    o.replayed = (o.replayed || 0) + 1;
    if (o.replayed >= 2) return pass(t, o, f, gap);
    ca.replays += 1;
    f.hero.health = Math.ceil(f.hero.box.health / 2);
    ca.foe = null; o.wait = null; o.at = 0; o.steps = cardAt(t, o.chapter).does.slice();
    tell(t, `${f.name} is at 0 health with the story unfinished: chapter ${o.chapter} is ${own(t) ? 'played again from its first line' : 'replayed from its first line, keeping the figures the party has lost'} (Law 15.2.3.4). He stands again at half his health, ${f.hero.health}, and the foes stand again whole.`, 'bad');
    return true;
  }

  /**
   * A chapter gone wrong a second time is passed at the price it has cost (Law
   * 15.2.3.4): the hero stands at 1 health, the foe leaves the board, and the
   * card's remaining steps are played from the one after the battle he lost -
   * the story goes on, as the poem's one ending needs it to.
   */
  function pass(t, o, f, gap) {
    const ca = t.campaign;
    f.hero.health = 1;
    const foe = ca.foe, fighting = !!(o.wait && o.wait.kind === 'fight');
    ca.foe = null; o.wait = null;
    if (foe) ca.board = ca.board.filter((b) => b.id !== foe.id || b.kind === 'host' || b.kind === 'adversary');
    tell(t, `Chapter ${o.chapter} has gone wrong twice: it is passed at the price it has cost (Law 15.2.3.4). ${f.name} stands at 1 health${foe ? `, ${foe.name} is behind him` : ''}, and the story goes on.`, 'bad');
    /* a battle step is passed here, as a battle won is; any other step is passed by the walk that played it */
    if (fighting) { o.at += 1; run(t, gap); }
    return true;
  }

  /* ------------------------------------------------------------ moves */

  /** The figure a seat moves for: its own, or `as` one nobody holds (the one voice). */
  function mover(t, i, a) {
    const ca = t.campaign;
    if (a.as) { const f = ca.figures[a.as]; return f && runs(t, i, f) ? f : null; }
    return Object.values(ca.figures).find((f) => f.seat === i && !f.out) || null;
  }

  /**
   * Why seat `i` may not make story move `a` now, in the words the table is told,
   * or null when it may. The one statement of every story move's conditions:
   * act refuses with it, and view offers a screen's buttons with it, so a button
   * and the move behind it cannot disagree.
   */
  function refusal(t, i, a) {
    const ca = t.campaign;
    if (!ca) return 'This table is not playing a campaign.';
    if (ca.won || ca.lost) return ca.won ? 'The campaign is won.' : 'The story was not brought home.';
    const what = a.do || '';
    if (!VERBS.includes(what)) return 'A story move is one of: story, turn, roll, fight, choose, say.';
    if (what === '' || what === 'look') return null;
    if (what === 'turn') return ca.ready ? null : ca.open.length ? `The story is still in chapter ${ca.open.map((o) => o.chapter).join(' and ')}.` : 'The story has not reached the next card yet.';
    const each = ca.open.find((x) => x.wait && x.wait.kind === 'say' && x.wait.who === 'each');
    if (what === 'say' && each) {
      const o = ca.open.find((x) => x.wait && x.wait.kind === 'say');
      return o.wait.who !== 'each' || o.wait.left.includes(i) ? null : `${t.seats[i].name} has spoken.`;
    }
    const f = mover(t, i, a);
    if (!f) return a.as ? `${a.as} is not a figure this seat runs.` : `${t.seats[i].name} holds no figure in the story now.`;
    if (what === 'fight') {
      const b = ca.foe;
      if (!b) return 'There is no battle in the story now.';
      if (!able(t, f)) return `${f.name} cannot fight now${f.pig ? ': a pig' : f.held > 0 ? ': held' : ''}.`;
      if (b.who && b.who !== f.id) return `This battle is ${ca.figures[b.who].name}'s.`;
      if (b.fought[f.id] === t.round) return `${f.name} has had this round's exchange (Law 12.2.1).`;
      const next = turnOf(t);
      if (b.inTurn && next !== f.id) return next ? `They fight in turn: it is ${ca.figures[next].name}'s.` : `${f.name} is not in the turn.`;
      if (b.inTurn && !b.inTurn.includes(f.id)) return `${f.name} is not one who fights here.`;
      return null;
    }
    if (what === 'roll') {
      if (ca.foe && ca.foe.loseDie && ca.foe.extraDie) {
        if (!able(t, f)) return `${f.name} cannot act now.`;
        if (ca.foe.fought[f.id] === t.round) return `${f.name} has acted in this round's battle.`;
        return null;
      }
      const o = rollFor(ca, f);
      if (!o) return `The story asks no roll of ${f.name} now.`;
      if (f.held > 0 && o.wait.step.kind !== 'cling') return `${f.name} is held, and cannot roll.`;
      if (o.wait.step.kind !== 'ashore' && o.wait.tried === t.round) return `${f.name} has made this roll today; again tomorrow.`;
      return null;
    }
    if (what === 'choose') {
      const o = ca.open.find((x) => x.wait && x.wait.kind === 'choose');
      if (!o) return 'The story offers no choice now.';
      if (f.id !== odysseus(t).id && !(f.seat == null)) return `The choice is ${odysseus(t).name}'s.`;
      const s = o.wait.step;
      if (!s.options[a.pick || s.story]) return `The choice is ${Object.keys(s.options).join(' or ')}.`;
      return null;
    }
    if (what === 'say') {
      const o = ca.open.find((x) => x.wait && x.wait.kind === 'say');
      if (!o) return 'The story asks nobody to speak now.';
      if (o.wait.who === 'each') return o.wait.left.includes(i) ? null : `${t.seats[i].name} has spoken.`;
      if (f.id !== o.wait.who) return `${who(t, o.wait.who)} is to speak.`;
      return null;
    }
    return null;
  }
  /** The open card whose roll waits on figure f. */
  const rollFor = (ca, f) => ca.open.find((x) => x.wait && x.wait.kind === 'roll' && (Array.isArray(x.wait.who) ? x.wait.left.includes(f.id) : x.wait.who === f.id));

  function act(t, i, a, gap) {
    const no = refusal(t, i, a);
    if (no) return bad(t, i, no);
    const ca = t.campaign, what = a.do || '';
    if (what === '' || what === 'look') return show(t, i);
    if (what === 'turn') return turn(t, ca.ready, gap);
    const each = ca.open.find((x) => x.wait && x.wait.kind === 'say' && x.wait.who === 'each');
    if (what === 'say' && each) return sayIt(t, i, null, a.text, gap);
    const f = mover(t, i, a);
    if (what === 'fight') return exchange(t, i, f, gap, false);
    if (what === 'roll') return roll(t, i, f, gap);
    if (what === 'choose') return choose(t, i, f, a.pick, gap);
    if (what === 'say') return sayIt(t, i, f, a.text, gap);
    return false;
  }

  function dice(t, n) { return Array.from({ length: n }, () => H().roll(t, faces())); }

  /** A roll the story asks of figure f, the move already allowed (refusal). */
  function roll(t, i, f, gap) {
    const ca = t.campaign;
    /* Melanthius, in a battle that names a roll to take a die away */
    if (ca.foe && ca.foe.loseDie && ca.foe.extraDie) {
      const r = ca.foe.loseDie;
      ca.foe.fought[f.id] = t.round;
      const d = dice(t, r.dice), sum = d.reduce((x, y) => x + y, 0);
      if (sum >= r.atLeast) { ca.foe.extraDie = false; return tell(t, `${f.name} rolls ${d.join(' + ')} = ${sum} on the blue: ${r.text}, and ${ca.foe.name} roll two red dice from now.`, 'good'); }
      gap(null, 'campaign-melanthius', 'The hall keeps its third die "until Melanthius is caught by a blue roll of 7 or more from any character", and the card does not say when the roll is made; the twin lets a figure make it in place of its exchange, once a round (R-184).');
      return tell(t, `${f.name} rolls ${d.join(' + ')} = ${sum} on the blue, short of ${r.atLeast}: Melanthius is not caught.`, 'bad');
    }
    const o = rollFor(ca, f);
    const s = o.wait.step;
    if (s.kind === 'ashore') {
      const v = H().roll(t, faces());
      o.wait.left = o.wait.left.filter((x) => x !== f.id);
      if (s.roll.failOn.includes(v)) { f.held = s.held; tell(t, `${f.name} rolls ${v}: he has eaten the lotus, and does nothing this round or next until bound and carried aboard.`, 'bad'); }
      else tell(t, `${f.name} rolls ${v}: he does not eat.`, 'good');
      if (!o.wait.left.length) { o.wait = null; o.at += 1; run(t, gap); }
      return true;
    }
    const m = s.monster ? monsterOf(s.monster) : null;
    const r = s.kind === 'blind' ? m.specialDoes.blind : s.kind === 'cling' ? { ...m.specialDoes.cling, ...s } : s;
    const d = dice(t, r.dice), sum = d.reduce((x, y) => x + y, 0), hit = sum >= r.atLeast;
    o.wait.tried = t.round;
    if (s.kind === 'blind') {
      if (!hit) { gap(null, 'campaign-retry', '"One blue roll of 8 or more" blinds the Cyclops, and the card does not say what a miss costs; the dice decide the price and never the outcome (Law 15.2.3.3), so the twin rolls again the next round, the round spent (R-179).'); return tell(t, `${f.name} rolls ${d.join(' + ')} = ${sum} on the blue, short of ${r.atLeast}; the Cyclops sleeps on, and he tries again tomorrow.`, 'bad'); }
      const b = onBoardCard(t, s.monster); if (b) { b.blind = true; b.asleep = false; }
      tell(t, `${f.name} rolls ${d.join(' + ')} = ${sum} on the blue: ${m.name} is blinded, and not slain (his card).`, 'good');
    } else if (s.kind === 'cling') {
      if (!hit) { f.hero.health = Math.min(f.hero.health, s.fail.health); return tell(t, `${f.name} rolls ${d.join(' + ')} = ${sum}, short of ${r.atLeast}: he is in the water at ${f.hero.health} health, and rolls again tomorrow.`, 'bad'); }
      tell(t, `${f.name} rolls ${d.join(' + ')} = ${sum}: he clings to the fig tree over ${m.name} and drops onto the wreckage when it comes up.`, 'good');
    } else tell(t, `${f.name} rolls ${d.join(' + ')} = ${sum}${hit ? `: ${r.atLeast} or more` : `, short of ${r.atLeast}`}.${s.then ? ` ${s.then[0].toUpperCase()}${s.then.slice(1)}.` : ''}`, hit ? 'good' : '');
    o.wait = null; o.at += 1;
    return run(t, gap);
  }

  function choose(t, i, f, pick, gap) {
    const ca = t.campaign, o = ca.open.find((x) => x.wait && x.wait.kind === 'choose');
    const s = o.wait.step, opt = pick || s.story;
    o.forked = true;
    tell(t, `${f.name} chooses ${opt}${opt === s.story ? ', as the poem did' : `; the poem took ${s.story}`}.`);
    o.steps.splice(o.at + 1, 0, ...s.options[opt]);
    o.wait = null; o.at += 1;
    return run(t, gap);
  }

  function sayIt(t, i, f, text, gap) {
    const ca = t.campaign, o = ca.open.find((x) => x.wait && x.wait.kind === 'say');
    const s = o.wait.step;
    if (o.wait.who === 'each') {
      o.wait.left = o.wait.left.filter((x) => x !== i);
      tell(t, own(t) ? `${t.seats[i].name}${text ? `: ${text}` : ` says ${o.wait.step.what}`}.` : `${t.seats[i].name} names ${text || 'a card of Act I'}.`);
      if (o.wait.left.length) return true;
    } else {
      tell(t, `${f.name} says ${text || s.what}.`);
    }
    o.wait = null; o.at += 1;
    return run(t, gap);
  }

  function win(t) {
    const ca = t.campaign;
    ca.won = t.round;
    for (const o of ca.open.slice()) done(t, o);
    t.phase = 'over';
    tell(t, `The last card is turned and finished in round ${t.round} of ${R.victory.gameLengthRounds}: the table brings the story home together (Law 15.2.4.1).`, 'head');
    return true;
  }

  /* ------------------------------------------------------------ dawn and night */

  function dawn(t) {
    const ca = t.campaign;
    if (!ca) return;
    for (const f of Object.values(ca.figures)) if (f.held > 0 && f.heldSince !== t.round) { /* held counts down at night */ }
  }

  /** The night, after the heroes': a battle with no blow by day, then legs, rests and waits. */
  function night(t, gap) {
    const ca = t.campaign;
    if (!ca || ca.won) return;
    if (ca.foe) {
      const b = ca.foe;
      const by = b.inTurn ? turnOf(t) : b.who || (Object.keys(b.fought).some((w) => b.fought[w] === t.round) ? null : odysseus(t).id);
      const f = by && ca.figures[by];
      if (f && able(t, f) && b.fought[f.id] !== t.round) { tell(t, `Nobody strikes by day, and ${f.name} fights ${b.name} as the light goes (Law 12.2.1).`, 'bad'); exchange(t, f.seat ?? voice(t), f, gap, true); }
    }
    for (const o of ca.open.slice()) {
      const w = o.wait;
      if (!w) continue;
      if (w.kind === 'sail') { if (leg(t, o)) { o.wait = null; o.at += 1; } continue; }
      if (w.kind === 'event' && ca.marks[w.event]) { o.wait = null; o.at += 1; continue; }
      if (w.kind === 'roll' && w.step.kind === 'ashore') {
        /* nobody rolled by day: each who is left rolls at night, the one voice's way */
        continue;
      }
      if (w.kind !== 'nights') continue;
      const s = w.step;
      if (s.kind === 'swim') { const f = odysseus(t); f.hero.health = Math.max(1, f.hero.health + s.health); tell(t, `${f.name} swims: health ${f.hero.health}.`, 'bad'); }
      if (s.kind === 'host') { for (const f of live(ca)) if (f.with === 'party') f.hero.health = Math.min(f.hero.box.health, f.hero.health + s.mend); tell(t, `${who(t, s.by)}'s hut mends the party.`, 'good'); }
      if (s.kind === 'eat') {
        const food = Object.entries(ca.hold).filter(([id]) => (D.byId.commodity.get(id) || {}).category === 'food').reduce((n, [, q]) => n + q, 0);
        if (food < s.food) { tell(t, `The hold has ${food} food, not ${s.food}: ${s.else}.`, 'bad'); o.wait = null; o.at += 1; continue; }
      }
      w.left -= 1;
      if (w.left > 0) continue;
      if (s.kind === 'rest' && s.health === 'full') for (const f of live(ca)) if (f.with === 'party') f.hero.health = f.hero.box.health;
      if (s.kind === 'raft') { ca.marks.raft = t.round; tell(t, 'The raft is built, and Odysseus sails.', 'good'); }
      if (s.kind === 'sail' || s.kind === 'voyage') {
        if (w.goal) { ca.at = s.hexes ? (course(boardOf(campaignOf(ca.id)), ca.at, w.goal) || []).slice(0, s.hexes).pop()?.slice(0, 2) || ca.at : w.goal; }
        tell(t, s.kind === 'voyage' ? `${s.who.map((x) => who(t, x)).join(' and ')} are home from ${s.via.slice(0, -1).join(' and ')}, by a night leg past the ambush.` : `The party is at ${s.hexes ? `${ca.at.join(',')}, ${s.hexes} hexes on` : siteName(boardOf(campaignOf(ca.id)), w.site)}.`, 'good');
        if (s.kind === 'voyage') gap(null, 'campaign-ambush', 'The Telemachy offers a day leg into Antinous\'s ambush or a night leg past it, and does not say what the ambush does; the twin takes the night leg, as the poem does (R-172).');
        if (s.kind === 'sail' && s.to === 'next') { ca.ready = nextCard(t); }
      }
      o.wait = null; o.at += 1;
    }
    /* the stores at Ithaca, while the suitors sit */
    for (const o of ca.open) if (o.stores && !ca.marks[o.stores.until]) {
      for (const [g, n] of Object.entries(o.stores.perRound)) ca.stores[g] = Math.max(0, (ca.stores[g] || 0) + n);
      tell(t, `The suitors sit: Ithaca's stores are ${Object.entries(ca.stores).map(([g, n]) => `${n} ${D.name('commodity', g)}`).join(', ')}.`, 'bad');
      if (Object.keys(o.stores.perRound).some((g) => !ca.stores[g])) gap(null, 'campaign-stores', 'The suitors eat Ithaca\'s herds every round of the Telemachy, and the card does not say what happens when a herd is gone; the twin lets them eat it to nothing (R-170).');
    }
    for (const f of Object.values(ca.figures)) if (f.held > 0) f.held -= 1;
    for (const o of ca.open) if (o.wait && o.wait.kind === 'sail' && o.wait.step.to === 'next' && !o.wait.path.length) o.wait = null;
    /* arriving for the next card: it is ready to turn */
    run(t, gap);
    if (!ca.won && t.round >= R.victory.gameLengthRounds && (ca.deck.length || ca.open.length)) {
      ca.lost = t.round;
      tell(t, `The rounds run out with ${ca.deck.length + ca.open.length} card${ca.deck.length + ca.open.length === 1 ? '' : 's'} unturned or unfinished: the story has not been brought home (Law 15.2.4.1).`, 'bad');
    }
  }

  /* ------------------------------------------------------------ a hero in the story */

  /** Offered every hero move of a hero in the party: the story moves the party, so the road, the shop and the ship are not theirs. */
  function heroAct(t, i, a) {
    const h = t.seats[i].hero;
    if (h.out) return bad(t, i, `${h.name} is put away; ${t.seats[i].name} plays no figure until the story deals another.`);
    if (['rise', 'drop', 'cast', 'quaff', 'take'].includes(a.do)) return undefined;
    return bad(t, i, `${h.name} is with the party, and the story moves it: story moves only (story, turn, roll, fight, choose, say).`);
  }

  /** The night for a hero in the party: fed by the story (R-168), and a figure at 0 dealt with as the story says. */
  function heroNight(t, i, gap) {
    const h = t.seats[i].hero;
    h.hunger = 0; h.thirst = 0;
  }

  /** The ground under the party, as hero.js reads it. */
  function groundOf(t) {
    const ca = t.campaign, map = boardOf(campaignOf(ca.id));
    const ter = terrainAt(map, ...ca.at), code = codeOf(ter);
    const settled = (map.settlements || []).some((s) => s.col === ca.at[0] && s.row === ca.at[1]);
    return { settlement: settled, terrain: ter, code };
  }

  /** Between two places, in words: on the road where the hex is land, at sea where a ship could be. */
  const onTheWay = (map, at) => { const r = map.regions.find((x) => x.id === regionAt(map, ...at)), sea = shipCost(map, ...at) != null; return `${sea ? 'at sea' : 'on the road'}${r ? `${sea ? ', off' : ' in'} ${r.name}` : ''}`; };
  function whereText(t, i) {
    const ca = t.campaign, map = boardOf(campaignOf(ca.id));
    const h = t.seats[i].hero;
    if (h.out) return 'put away';
    const s = (map.settlements || []).find((x) => x.col === ca.at[0] && x.row === ca.at[1]);
    return `with the party ${s ? `at ${s.name}` : own(t) ? onTheWay(map, ca.at) : `at sea, ${ca.at.join(',')}, off ${(map.regions.find((r) => r.id === regionAt(map, ...ca.at)) || { name: '' }).name}`}`;
  }

  /* ------------------------------------------------------------ reading it */

  /** "story": where it stands, to the seat that asked. */
  function show(t, i) {
    const v = view(t, i);
    const lines = [
      `${v.campaign}, ${v.act}: round ${t.round} of ${v.rounds}. The party is ${v.where}. ${own(t) && !v.fleet.ships ? 'No ship yet.' : `Fleet H ${v.fleet.ships} P ${v.fleet.rowers}; hold ${v.hold.map((x) => `${x.qty} ${x.name}`).join(', ') || 'empty'}.`}`,
      ...v.open.map((o) => `Chapter ${o.chapter}, ${o.name}: ${o.waiting}`),
      v.ready ? `Chapter ${v.ready.chapter}, ${v.ready.name}, is ready to turn.` : '',
      v.foe ? `Battle: ${v.foe.name} H${v.foe.health ?? '-'} S${v.foe.strength} A${v.foe.armour}${v.foe.extraDie ? ' +red die' : ''}.` : '',
      `Figures: ${v.figures.map((f) => `${f.name} (${f.seat == null ? 'the one voice' : t.seats[f.seat].name}) H${f.health}/${f.healthBox}${f.pig ? ' pig' : ''}${f.held ? ' held' : ''}`).join(', ')}.`,
    ].filter(Boolean);
    for (const l of lines) t.seats[i].town.log.push({ round: t.round, kind: '', text: l });
    return true;
  }

  /**
   * Where the story stands, as a screen would show it (ADVENTURE.md step 10): a
   * reader only. Each open card with its plate id and what it waits for, the
   * party's hex on the campaign's own board, the fleet, the hold, the encounter
   * board and the battle with its last roll, every figure and who runs it.
   */
  function view(t, i) {
    const ca = t.campaign;
    if (!ca) return null;
    const c = campaignOf(ca.id), map = boardOf(c);
    const waiting = (o) => {
      const w = o.wait;
      if (!w) return 'playing';
      if (w.kind === 'sail') return `sailing for ${siteName(map, w.site)}, ${w.path.length} hexes to go`;
      if (w.kind === 'nights') return `${w.left} round${w.left === 1 ? '' : 's'} to go (${w.step.kind})`;
      if (w.kind === 'roll') return `waiting for ${Array.isArray(w.who) ? w.left.map((x) => ca.figures[x].name).join(', ') : who(t, w.who)} to roll`;
      if (w.kind === 'fight') return 'a battle';
      if (w.kind === 'choose') return `a choice: ${w.options.join(' or ')}`;
      if (w.kind === 'say') return 'waiting for someone to speak';
      if (w.kind === 'event') return `until the ${w.event}`;
      return w.kind;
    };
    const k = (n) => cardAt(t, n);
    const seatName = (f) => (f.seat != null ? t.seats[f.seat].name : `the one voice, ${t.seats[voice(t)].name}`);
    return {
      campaign: c.name, map: c.map, act: (c.acts.find((a) => a.id === ca.act) || {}).name, rounds: R.victory.gameLengthRounds,
      at: ca.at.slice(), where: whereText(t, i ?? voice(t)),
      fleet: { ...ca.fleet }, raft: ca.raft ? { ...ca.raft } : null,
      hold: Object.entries(ca.hold).map(([id, qty]) => ({ id, qty, name: D.name('commodity', id) })),
      stores: { ...ca.stores }, marks: Object.keys(ca.marks),
      lead: odysseus(t).name, ownHeroes: ownHeroes(c),
      open: ca.open.map((o) => ({ chapter: o.chapter, name: k(o.chapter).name, cardCode: k(o.chapter).cardCode, plate: `campaign-${k(o.chapter).id}`, books: k(o.chapter).books, from: bookWords(t, k(o.chapter)), told: k(o.chapter).told, play: (k(o.chapter).onScreen || {}).play || k(o.chapter).play, words: k(o.chapter).does.flatMap((s) => s.words || []), site: siteName(map, k(o.chapter).site), step: o.at, of: o.steps.length, waiting: waiting(o), wait: o.wait ? o.wait.kind : null, asks: asks(t, o), replayed: o.replayed || 0,
        course: o.wait && o.wait.kind === 'sail' ? o.wait.path.map(([c, r]) => [c, r]) : null, goal: o.wait && o.wait.goal ? o.wait.goal.slice() : null })),
      ready: ca.ready ? { chapter: ca.ready, name: k(ca.ready).name, cardCode: k(ca.ready).cardCode, site: siteName(map, k(ca.ready).site) } : null,
      told: ca.told.slice(), left: ca.deck.length,
      board: ca.board.map((b) => ({ ...b, plate: b.kind === 'monster' ? `monster-${b.id}` : charOf(b.id) ? `character-${charOf(b.id).cardCode.toLowerCase()}` : null })),
      foe: ca.foe ? { name: ca.foe.name, id: ca.foe.id, plate: ca.foe.monster ? `monster-${ca.foe.monster}` : charOf(ca.foe.id) ? `character-${charOf(ca.foe.id).cardCode.toLowerCase()}` : null, health: ca.foe.health, healthBox: ca.foe.healthBox, strength: ca.foe.strength, armour: ca.foe.armour, extraDie: ca.foe.extraDie, exchanges: ca.foe.exchanges, roll: ca.foe.roll, rollBy: ca.foe.roll ? who(t, ca.foe.roll.figure) : null, runBy: t.seats[ca.foe.runBy].name, next: turnOf(t), who: ca.foe.who ? who(t, ca.foe.who) : null, inTurn: ca.foe.inTurn ? ca.foe.inTurn.map((w) => who(t, w)) : null, limit: ca.foe.limit, mustWin: ca.foe.mustWin } : null,
      figures: Object.values(ca.figures).filter((f) => !f.out).map((f) => ({ id: f.id, name: f.name, seat: f.seat, heldBy: seatName(f), mine: i != null && runs(t, i, f), health: f.hero.health, healthBox: f.hero.box.health, strength: f.hero.strength, pig: f.pig, held: f.held > 0, with: f.with, plate: f.hero.plate || null })),
      moves: i == null ? [] : movesFor(t, i),
      won: ca.won, lost: ca.lost, replays: ca.replays,
    };
  }

  /** What an open card waits for, in words a screen prints: the kind of move, who is asked, and what. */
  function asks(t, o) {
    const ca = t.campaign, w = o.wait;
    if (!w) return null;
    const names = (ids) => ids.map((x) => who(t, x));
    if (w.kind === 'roll') {
      const s = w.step, ids = Array.isArray(w.who) ? w.left : [w.who];
      const text = s.kind === 'ashore' ? `${s.roll.dice} ${s.roll.colour} die each: on ${s.roll.failOn.join(' or ')} he has eaten the lotus` : `${rollText(s)}${s.then ? `: ${s.then}` : ''}`;
      return { move: 'roll', who: names(ids), text };
    }
    if (w.kind === 'fight') {
      const b = ca.foe;
      if (!b) return { move: 'fight', who: [], text: 'a battle' };
      const base = b.who ? `${who(t, b.who)} fights ${b.name}` : b.inTurn ? `they fight ${b.name} in turn` : `the party fights ${b.name}, one exchange a round for each who fights`;
      return { move: 'fight', who: b.who ? [who(t, b.who)] : b.inTurn ? names(b.inTurn.filter((x) => !(ca.figures[x] || {}).out)) : [],
        text: b.loseDie && b.extraDie ? `${base}; or, in place of an exchange, ${b.loseDie.dice} blue dice for ${b.loseDie.atLeast} or more: ${b.loseDie.text}` : base };
    }
    if (w.kind === 'choose') return { move: 'choose', who: [odysseus(t).name], options: w.options.slice(), story: w.step.story, text: `a choice: ${w.options.join(' or ')}; the poem took ${w.step.story}` };
    if (w.kind === 'say') return w.who === 'each'
      ? { move: 'say', who: w.left.map((s) => t.seats[s].name), text: own(t) ? `each ${w.step.each === 'others' ? 'other player' : 'player'} says ${w.step.what}` : `each player names ${w.step.what}, in order` }
      : { move: 'say', who: [who(t, w.who)], text: `${who(t, w.who)} says ${w.step.what}` };
    return { move: null, who: [], text: waitWords(t, o) };
  }
  /** A card waiting on the night, in words. */
  function waitWords(t, o) {
    const ca = t.campaign, map = boardOf(campaignOf(ca.id)), w = o.wait;
    if (w.kind === 'sail') return `the party sails for ${siteName(map, w.site)} at nightfall, a leg a night`;
    if (w.kind === 'nights' && w.step.kind === 'sail' && w.site) return `the party ${own(t) && !ca.fleet.ships ? 'walks to' : 'sails for'} ${siteName(map, w.site)}: ${w.left} leg${w.left === 1 ? '' : 's'} to go, as the card counts them (Law 15.2.3.1)`;
    if (w.kind === 'nights') return `${waitText(t, w.step) || 'The party waits.'} ${w.left} round${w.left === 1 ? '' : 's'} to go, at nightfall`;
    if (w.kind === 'event') return `the story waits until the ${w.event}`;
    return w.kind;
  }

  /**
   * The story moves seat i could make now, each with its move (a Table.act
   * action) and, where the rules refuse it, the reason in the table's words
   * (refusal: the same words act answers with).
   */
  function movesFor(t, i) {
    const ca = t.campaign, out = [], seen = new Set();
    if (ca.won || ca.lost) return out;
    const add = (a, label, figure) => {
      const key = JSON.stringify(a);
      if (seen.has(key)) return;
      seen.add(key);
      const why = refusal(t, i, a);
      out.push({ act: { kind: 'story', ...a }, do: a.do, as: a.as || null, pick: a.pick || null, figure: figure ? figure.name : null, label, can: !why, why: why || '' });
    };
    add({ do: 'turn' }, ca.ready ? `Turn chapter ${ca.ready}` : 'Turn the next card');
    const mine = (f) => f && !f.out && runs(t, i, f);
    const name = (f) => (f.seat === i ? f.name : `${f.name} (${f.seat == null ? 'held by nobody' : t.seats[f.seat].name})`);
    for (const o of ca.open) {
      const w = o.wait;
      if (!w) continue;
      if (w.kind === 'roll') for (const id of Array.isArray(w.who) ? w.left : [w.who]) { const f = ca.figures[id]; if (mine(f)) add({ do: 'roll', as: f.id }, `Roll for ${name(f)}`, f); }
      if (w.kind === 'fight' && ca.foe) {
        const b = ca.foe, ids = b.who ? [b.who] : b.inTurn ? b.inTurn : live(ca).filter((f) => f.with === 'party' || f.with === 'household').map((f) => f.id);
        for (const id of ids) { const f = ca.figures[id]; if (mine(f)) add({ do: 'fight', as: f.id }, `${name(f)} fights`, f); }
        if (b.loseDie && b.extraDie) for (const f of live(ca)) if (mine(f) && (f.with === 'party' || f.with === 'household')) add({ do: 'roll', as: f.id }, `${name(f)} rolls for Melanthius`, f);
      }
      if (w.kind === 'choose') { const f = odysseus(t); for (const pick of w.options) add({ do: 'choose', pick, ...(mine(f) ? { as: f.id } : {}) }, `Choose ${pick}${pick === w.step.story ? ', as the poem did' : ''}`, mine(f) ? f : null); }
      if (w.kind === 'say') {
        if (w.who === 'each') add({ do: 'say' }, own(t) ? `Say it aloud: ${w.step.what}` : `Name ${w.step.what}`);
        else { const f = ca.figures[w.who]; if (mine(f)) add({ do: 'say', as: f.id }, `${f.name} says ${w.step.what}`, f); }
      }
    }
    return out;
  }

  global.Campaigns = { seatList, setUp, act, dawn, night, heroAct, heroNight, groundOf, whereText, view, course, siteHex, around, dist };
})(typeof window !== 'undefined' ? window : globalThis);
