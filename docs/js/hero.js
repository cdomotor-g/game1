/*
 * game1 heroes - every seat's hero, played by the table (GOOD-TO-GREAT 3.1,
 * ADVENTURE.md step 1).
 *
 * The town engine (engine.js) plays a town and table.js plays the seats round
 * it. Neither had a hero: the town counted one more mouth every night and that
 * was all. This file is the hero the rules describe - a character card with its
 * strip set on the tracks, a kit, a purse, and a figure that is at home or out
 * on the road - and it plays only what Book I prints:
 *
 *   Law 3.2.3.1  Take a character: dealt, or picked; what it brings with it
 *   Law 3.2.4.1  Take your coin: the card's coin box is the town's purse
 *   Law 3.2.5.1  Set your player board: every marker from the card's strip
 *   Law 8.4.1, 8.4.3  Legs: one day leg a round on the card's pace, hex by hex
 *   Law 8.6    Food and sleep on the road: hunger, thirst, a meal, a camp
 *   Law 8.7.2  Settlements and inns: a bed, a cup, meals for the ration card
 *   Law 9.6    Shopping: a merchant's cards dealt face up, base value + a tenth
 *   Law 11     Discovery: a roll where every leg ends on the road, and what it leaves on the hex
 *   Law 12     A monster met: run if the hero can outpace it, else a battle (docs/js/battle.js, ADVENTURE.md step 7)
 *   Law 14     Heroes, vehicles and gear: burden, kit, health at nothing
 *   (A ship and a voyage on the Atlas are docs/js/voyage.js, ADVENTURE.md step 5:
 *   every hero move is offered to it first, and the night sails before it eats.)
 *   Law 16     A hero's career: deeds, levels, milestone rises (16.4), drink (16.6)
 *
 * Where Book I is silent, or says a thing only in words the data does not
 * carry, the hero does the least it can and the table writes the gap down
 * (table.js gap), which is how the review learns of it. Nothing here holds a
 * number of its own: every figure is read off the card, the item, or
 * rules.json / travel.json, and the career's sums are the engine's own
 * (Engine.addDeeds, drink, sober, hungerAfterRound, thirstAfterRound).
 *
 * It is switched on per table (`newTable({ heroes: true })`), so a game kept
 * before heroes existed replays exactly as it was played.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const R = D.rules;
  const E = global.Engine;

  const chars = () => D.raw.characters.characters;
  const charOf = (id) => chars().find((c) => c.id === id) || null;
  const itemOf = (id) => (D.raw.items.items || []).find((x) => x.id === id) || null;
  const kitSlots = () => ((D.raw.itemboard.slots || []).find((s) => s.id === 'kit') || { count: 4 }).count;
  const ceiling = () => D.raw.components.board.track.to;
  const sym = () => R.currency.symbol;
  const kgText = (kg) => `${Math.round(kg * 10) / 10} kg`;
  const plate = (c) => (c && c.cardCode ? `character-${c.cardCode.toLowerCase()}` : null);
  /** Whether a hero's portrait is drawn yet: one that is not shows the first letter of their name where the face would be. */
  const drawn = (h) => { const a = D.raw.art && D.raw.art.renders; return !!(h && h.plate && (!a || a[h.plate])); };
  const onFoot = () => D.raw.travel.modes.list.find((m) => m.id === 'on-foot');
  const terrainByCode = (code) => (D.raw.terrain.terrains || []).find((x) => x.code === code) || null;
  const placeOf = (id) => D.raw.places.places.find((p) => p.id === id) || null;
  const routeOf = (id) => D.raw.places.routes.find((r) => r.id === id) || null;
  const routeBetween = (a, b) => D.raw.places.routes.find((r) => r.between.includes(a) && r.between.includes(b)) || null;

  /* ------------------------------------------------------------ setup */

  /**
   * Deal every seat its hero (Law 3.2.3.1). A seat may name its `character`
   * (picking); the rest are dealt from what is left of the deck with the
   * table's own dice, so a seed deals the same heroes every time: off as many
   * cards as the deck had when the game was set (`heroDeck`, characters.json
   * $heroDeckNote), so a card added since changes no game already kept. A seat may
   * bring its `record` (Law 3.2.5A.1, a hero who has played before).
   */
  function deal(t, list, gap) {
    const named = new Set(list.map((s) => s.character).filter(Boolean));
    for (const id of named) if (!charOf(id)) throw new Error(`no such character: ${id}`);
    const deck = chars().slice(0, t.heroDeck || D.raw.characters.heroDeckBefore).map((c) => c.id).filter((id) => !named.has(id));
    t.seats.forEach((s, i) => {
      let id = list[i] && list[i].character;
      if (!id) id = deck.splice(Math.floor(t.rng() * deck.length), 1)[0];
      s.hero = newHero(t, s, charOf(id), list[i] && list[i].record);
    });
    /* Law 3.2 Choose your starting kit: in turn order, after every hero is dealt, so a card one seat took is gone for the next. */
    const taken = new Set();
    t.seats.forEach((s, i) => {
      const x = list[i] || {};
      if (x.kit) giveKit(t, s, x.kit, taken);
      else if (x.autoKit) giveKit(t, s, botKit(taken), taken);
    });
    gap(null, 'hero-feet', 'A hero walks on the bare pace of its card: a people\'s feet (Law 8.4.4B), its kit and its traits are printed as words and nowhere in the data, so the table cannot apply them (R-110).');
  }

  /**
   * Stand in another of the hero's forms (characters.json figure.forms). Looks only: the card and every
   * number on it are the same whichever form they wear, so this is allowed at any time and costs nothing.
   */
  function setForm(t, i, id) {
    const h = t.seats[i] && t.seats[i].hero, c = h && charOf(h.id);
    const forms = (c && c.figure && c.figure.forms) || [], f = forms.find((x) => x.id === id);
    if (!h) return { ok: false, lines: ['You have no hero.'] };
    if (!f) return { ok: false, lines: [`${h.name} has only the one form.`] };
    if ((h.form || forms[0].id) === f.id) return { ok: false, lines: [`${h.name} already stands ${f.as}.`] };
    h.form = f.id;
    return { ok: true, lines: [`${h.name} stands ${f.as}.`] };
  }

  function newHero(t, s, c, record, opts = {}) {
    const rec = record || { level: 0, deeds: 0, rises: [] };
    const box = {
      health: c.health, strength: c.strength, burden: c.start.burden, charisma: c.start.charisma,
      wisdom: c.start.wisdom, pace: c.start.pace, mana: c.manaCapacity || 0,
    };
    /* Law 3.2.5A.1.2: every rise the record sheet shows is added to its box. */
    for (const stat of rec.rises || []) {
      const r = R.level.milestones.choose.find((x) => x.stat === stat);
      if (r) box[stat] = Math.min(ceiling(), box[stat] + r.by);
    }
    const h = {
      id: c.id, name: c.name, calling: c.calling, people: c.people, element: c.manaElement || null, cardCode: c.cardCode, plate: plate(c),
      traits: (c.traits || []).slice(), box,
      health: box.health, strength: box.strength, charisma: box.charisma, wisdom: box.wisdom, wisdomLost: 0, drunk: false,
      hunger: c.start.hunger || 0, thirst: c.start.thirst || 0, pace: box.pace, mana: 0,
      level: rec.level || 0, deeds: rec.deeds || 0, rises: (rec.rises || []).slice(), owed: [], fameSeen: 0,
      kit: [], purse: 0, pack: {},
      at: s.place, road: null, walked: 0, resting: 0, fallen: false,
    };
    /* Law 3.2.5.1.7: what came with the card goes in a kit slot, its pip at its W and its K full. */
    for (const id of c.startsWith || []) {
      const it = itemOf(id);
      if (it && h.kit.length < kitSlots()) h.kit.push(kitCard(it));
    }
    /* Law 3.2.5.1.8: every hero is dealt the starting talisman too, unless the card already holds as much mana or names one. */
    const st = R.heroes && R.heroes.startTalisman ? itemOf(R.heroes.startTalisman) : null;
    if (st && (c.manaCapacity || 0) < (st.manaCapacity || 0) && !h.kit.some((k) => k.id === st.id) && h.kit.length < kitSlots()) h.kit.push(kitCard(st));
    /* A figure a campaign deals mid-game (docs/js/campaign.js) leaves the town's purse and log alone. */
    if (opts.quiet) return h;
    /* Law 3.2.4.1: the card's coin box is the purse, standing in for what a town begins with when no hero is in play. */
    s.town.coin = c.startingGold;
    s.town.heroAtHome = true;
    s.town.log.push({ round: t.round, kind: 'good', text: `Your hero is ${c.name}, ${c.calling}: H${box.health} S${box.strength} B${box.burden} C${box.charisma} P${box.pace}, ${c.startingGold}${sym()} the town's purse${h.kit.length ? `, with ${h.kit.map((k) => itemOf(k.id).name).join(', ')}` : ''}.` });
    return h;
  }

  const kitCard = (it) => ({ id: it.id, wear: it.wear === undefined ? null : it.wear, uses: it.uses === undefined ? null : it.uses });

  /* ------------------------------------------------------------ the starting kit (rules.json heroes.startingKit) */

  const kitRule = () => (R.heroes && R.heroes.startingKit) || null;
  const toolOf = (id) => (D.raw.tools.tools || []).find((x) => x.id === id) || null;
  /**
   * The cards a player may choose from, deck by deck: { items: [...], weapons: [...], armour: [...], tools: [...] },
   * each a list of the records that deck deals as a card (docs/js/decks.js reads which). Nothing lists a card.
   */
  function kitOffer() {
    const rule = kitRule(), out = {};
    if (!rule || !global.Decks) return out;
    for (const id of rule.decks) {
      const deck = (D.raw.components.decks || []).find((d) => d.id === id);
      const ds = deck && (D.raw.manifest.datasets || []).find((x) => x.file === deck.source);
      const rows = ds && ds.collection && D.raw[ds.key] ? D.raw[ds.key][ds.collection] : [];
      out[id] = deck ? global.Decks.cardsOfDeck(deck, rows).filter((r) => r.cardCode) : [];
    }
    return out;
  }
  /** A kit card's worth, the figure the value cap counts (rules.json heroes.startingKit.valueCap). */
  const kitWorth = (deck, id) => { const r = deck === 'tools' ? toolOf(id) : itemOf(id); return (r && r.baseValue) || 0; };
  const kitCap = () => { const r = kitRule(); return r && r.valueCap ? r.valueCap : Infinity; };
  /**
   * What a computer player takes: deck by deck, the first card it prefers that nobody has taken and that still fits
   * under the cap (rules.json heroes.startingKit.botPrefers). `keep` is cards already chosen, { deck: id }, whose worth
   * counts against the cap and whose decks are left alone - "choose for me" round what a person picked.
   */
  function botKit(taken, keep) {
    const rule = kitRule(), out = {};
    if (!rule) return out;
    let left = kitCap() - Object.entries(keep || {}).reduce((n, [d, id]) => n + kitWorth(d, id), 0);
    for (const deck of rule.decks) {
      if (keep && keep[deck]) continue;
      const id = ((rule.botPrefers || {})[deck] || []).find((x) => !taken.has(`${deck}:${x}`) && kitWorth(deck, x) <= left);
      if (id) { out[deck] = id; left -= kitWorth(deck, id); }
    }
    return out;
  }
  /**
   * Lay a seat's chosen kit (Law 3.2): one card from each deck it names. An item goes in a kit slot while one is free
   * and the hero can take it on, else into the town's stockpile (`town.kept`), to be taken up at home; a tool is the
   * town's, at the rule's size. A card somebody has already taken is gone, and one that would take the kit past the
   * value cap is not taken; either way the seat is told.
   */
  function giveKit(t, s, pick, taken) {
    const rule = kitRule(), offer = kitOffer(), h = s.hero, town = s.town;
    if (!rule || !h) return;
    const got = [];
    let left = kitCap();
    for (const deck of rule.decks) {
      const id = pick && pick[deck];
      if (!id) continue;
      if (!(offer[deck] || []).some((r) => r.id === id)) { town.log.push({ round: t.round, kind: 'bad', text: `There is no ${id} in the ${deck} deck to choose.` }); continue; }
      if (taken.has(`${deck}:${id}`)) { town.log.push({ round: t.round, kind: 'bad', text: `Somebody chose the ${deck === 'tools' ? D.name('tool', id) : itemOf(id).name} before you; the card is gone.` }); continue; }
      if (kitWorth(deck, id) > left) { town.log.push({ round: t.round, kind: 'bad', text: `${deck === 'tools' ? D.name('tool', id) : itemOf(id).name} would take the kit past ${kitCap()}${sym()}; it is not taken.` }); continue; }
      left -= kitWorth(deck, id);
      taken.add(`${deck}:${id}`);
      if (deck === 'tools') {
        const tool = { uid: (town.uid = (town.uid || 100) + 1), id, size: rule.toolSize || 'small', wear: 0 };
        tool.max = E.toolMax(tool);
        town.tools.push(tool);
        got.push(`${toolOf(id).name} (in the town's tools)`);
        continue;
      }
      const it = itemOf(id);
      if (h.kit.length < kitSlots() && it.massKg <= burdenLeft(h)) { h.kit.push(kitCard(it)); got.push(it.name); }
      else { (town.kept = town.kept || []).push(kitCard(it)); got.push(`${it.name} (left at home: ${h.kit.length >= kitSlots() ? 'every kit slot is full' : 'too heavy to take on now'})`); }
    }
    if (got.length) town.log.push({ round: t.round, kind: 'good', text: `${h.name} chose a starting kit: ${got.join(', ')}.` });
  }

  /** Take up a card left in the town's stockpile (Law 14.4.1): at home, into a free kit slot, if the hero can take it on. */
  function takeUp(t, i, a) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (!home(t, i)) return bad(town, t, `${h.name} can take up what was left at home only at home.`);
    const kept = town.kept || [];
    const k = kept.findIndex((x) => x.id === a.id);
    if (k < 0) return bad(town, t, `There is no ${a.id} left at home.`);
    const it = itemOf(a.id);
    if (h.kit.length >= kitSlots()) return bad(town, t, `${h.name} has ${kitSlots()} kit slots and every one is full; put something down first (Law 14.4.1).`);
    if (it.massKg > burdenLeft(h)) return bad(town, t, `${it.name} weighs ${kgText(it.massKg)} and ${h.name} can take on ${kgText(Math.max(0, burdenLeft(h)))} more.`);
    h.kit.push(kept.splice(k, 1)[0]);
    return say(town, t, `${h.name} takes up ${it.name}.`, 'good');
  }

  /* ------------------------------------------------------------ what a hero carries */

  /** Kilograms of kit, purse and pack on the hero's back (Law 14.2). */
  function carried(h) {
    const kit = h.kit.reduce((n, k) => n + ((itemOf(k.id) || {}).massKg || 0), 0);
    const pack = Object.entries(h.pack).reduce((n, [id, q]) => n + ((D.byId.commodity.get(id) || {}).massKg || 0) * q, 0);
    return kit + pack + h.purse / R.carrying.coin.perKg;
  }
  /** The B track: what the hero can still take on. */
  const burdenLeft = (h) => h.box.burden - carried(h);

  /* ------------------------------------------------------------ where a hero is */

  const home = (t, i) => { const h = t.seats[i].hero; return !!h && !h.party && !h.road && h.at === t.seats[i].place; };

  /** Every town standing at a place, and the free town if nobody claims it. */
  const townsAt = (t, place) => t.seats.filter((x) => x.place === place).map((x) => x.town);
  const freeHas = (t, place, id) => !!(t.free && t.free[place] && t.free[place].buildings.some((b) => b.id === id));
  /** Is there an inn where the hero stands? A player-built town needs the inn building; a printed settlement has one (Law 8.7.1). */
  const innAt = (t, place) => freeHas(t, place, 'inn') || townsAt(t, place).some((tw) => E.ownedBuilding(tw, 'inn'));
  const infirmaryAt = (t, place) => freeHas(t, place, 'infirmary') || townsAt(t, place).some((tw) => E.ownedBuilding(tw, 'infirmary'));

  /** The ground the hero ends the round on: a hex of the road, or the place it stands in. */
  function groundHere(h, t) {
    if (h.party && t && global.Campaigns) return global.Campaigns.groundOf(t);
    if (h.sea && global.Voyages) return global.Voyages.groundOf(h);
    /* Riding with the trader (P-113.3a): the trader's camp, with the water the trader carries. */
    if (h.with) return { settlement: false, terrain: null, code: null, camp: true };
    if (!h.road) return { settlement: true, terrain: null };
    const route = routeOf(h.road.route), code = route.ground[h.road.hex];
    const ter = terrainByCode(code);
    return { settlement: false, terrain: ter ? ter.id : null, code };
  }

  /* ------------------------------------------------------------ the day */

  const bad = (town, t, text) => { town.log.push({ round: t.round, kind: 'bad', text }); return false; };
  /* The Minotaur, The Hoarwyrm: a name with its own article takes no second one */
  const say = (town, t, text, kind = '') => { town.log.push({ round: t.round, kind, text: text.replace(/\b([Tt]he) The /g, '$1 ').replace(/\b[Aa] The /g, 'The ') }); return true; };

  /**
   * One hero move. `a.do` is one of:
   *   go {to, coin, hexes}   set out for another place along its route, carrying `coin` from the town, and walk today's leg
   *   walk {hexes}     walk today's leg on the journey already begun; `hexes` stops short (Law 8.4.3)
   *   back             turn round on the road, and walk today's leg the other way
 *   ride             go with the town's trader, who has just set out from where the hero stands (P-113.3a)
   *   carry {coin} / leave {coin}   at home: take coin from the town into the purse, or put it back
   *   shop             see what the merchant at this place deals today (Law 9.6)
   *   buy-item {id}    buy one of those cards, at its base value and a tenth, into a kit slot
   *   drop {id}        put a kit card down (at home, into nothing: it is given up)
   *   buy / sell {id, qty}   trade the pack at the market where the hero stands (P-37: with the spread)
   *   fill {meals}     put meals back on a provision card: coin at an inn or a market, food from stock at home
   *   drink            a cup at an inn (Law 16.6)
   *   rest             a day under medical aid, where there is any (Law 8.6.1.4)
   *   rise {stat}      take a milestone rise that is owed (Law 16.4.5)
   *   answer {how}     flee or fight: how the hero meets a monster it could outrun (Law 12)
   *   fight {enslave} / flee / befriend / battle   in a battle (docs/js/battle.js, Law 12)
   *   cave             go into a cave tile where the hero stands, with a torch or a lantern (Law 11.2.7)
   *   maze             fight the Minotaur at home in the round chamber of the Labyrinth (P-125)
   *   cast {spell, on} / quaff {id, on} / take {id}   magic (Law 13): docs/js/arcana.js
   */
  function act(t, i, a, gap) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (!h) return bad(town, t, 'This game has no heroes.');
    if (h.fallen && a.do !== 'rise') return bad(town, t, `${h.name} is down, and lies where they were carried until healed to half their health.`);
    /* Casting, drinking and taking a potion (docs/js/arcana.js, Law 13) go wherever the hero is, at sea too. */
    /* A hero in a campaign's party (docs/js/campaign.js): the story moves it, and only rises, cards and magic are the hero's own. */
    if (h.party && global.Campaigns) { const c = global.Campaigns.heroAct(t, i, a); if (c !== undefined) return c; }
    const m = global.Arcana ? global.Arcana.act(t, i, a, gap) : undefined;
    if (m !== undefined) return m;
    /* Hailed by pirates (docs/js/pirates.js, P-57): fight, pay or run, before a battle is looked for. */
    if (t.pirates && global.Pirates) { const p = global.Pirates.act(t, i, a, gap); if (p !== undefined) return p; }
    /* A battle (docs/js/battle.js, Law 12): while one stands the hero fights, flees or befriends, and nothing else. */
    const b = global.Battles ? global.Battles.act(t, i, a, gap) : undefined;
    if (b !== undefined) return b;
    /* A ship, a voyage, or a hero at a far port: docs/js/voyage.js plays it, or hands it back. */
    const v = global.Voyages ? global.Voyages.act(t, i, a, gap) : undefined;
    if (v !== undefined) return v;
    /* Riding with the trader (P-113.3a): the cart sets the day, and the hero only minds their own cards. */
    if (h.with && !['rise', 'drop', 'take-up'].includes(a.do)) return bad(town, t, `${h.name} rides with the trader to ${placeOf(h.with.to).name} and gets down there.`);
    switch (a.do) {
      case 'go': return go(t, i, a, gap);
      case 'ride': return ride(t, i);
      case 'walk': return walk(t, i, gap, a.hexes);
      case 'back': return turnBack(t, i, gap, a.hexes);
      case 'carry': case 'leave': return purse(t, i, a);
      case 'shop': return shop(t, i, gap);
      case 'buy-item': return buyItem(t, i, a, gap);
      case 'drop': return drop(t, i, a);
      case 'take-up': return takeUp(t, i, a);
      case 'buy': case 'sell': return trade(t, i, a);
      case 'fill': return fill(t, i, a, gap);
      case 'drink': return drinkCup(t, i);
      case 'rest': return rest(t, i);
      case 'rise': return rise(t, i, a);
      case 'answer': return answer(t, i, a);
      case 'cave': return enterCave(t, i, gap);
      /* a pup of your own (docs/js/pet.js, P-124): only at a table set with dogs */
      case 'dog': if (t.dogs && global.Pet) return global.Pet.take(t, i, a);
      /* falls through: at a table without dogs the move is not one */
      case 'maze': if (t.minotaur) return enterMaze(t, i, gap);   // falls through at a table without him
      default: return bad(town, t, `A hero cannot "${a.do}". Moves: go, walk, back, ride, carry, leave, shop, buy-item, drop, buy, sell, fill, drink, rest, rise, answer, cave; in a battle, fight, flee, befriend.`);
    }
  }

  function go(t, i, a, gap) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (h.road) return bad(town, t, `${h.name} is already on the road; walk on, or turn back.`);
    if (h.with) return bad(town, t, `${h.name} rides with the trader.`);
    const held = global.Arcana && global.Arcana.stuck(t, h, false);
    if (held) return bad(town, t, `${h.name} ${held}.`);
    const to = a.to;
    if (!placeOf(to) || to === h.at) return bad(town, t, `Go where? Places: ${D.raw.places.places.map((p) => p.id).filter((p) => p !== h.at).join(', ')}.`);
    const route = routeBetween(h.at, to);
    if (!route) return bad(town, t, `No road joins ${h.at} and ${to}.`);
    const coin = Math.max(0, Math.floor(Number(a.coin) || 0));
    if (coin) {
      if (!home(t, i)) return bad(town, t, 'Coin is carried out of your own town; away from it, the purse is what the hero has.');
      if (coin > town.coin) return bad(town, t, `The town holds ${town.coin}${sym()}.`);
      if (coin / R.carrying.coin.perKg > burdenLeft(h)) return bad(town, t, `${coin}${sym()} weighs ${kgText(coin / R.carrying.coin.perKg)} and ${h.name} can take on ${kgText(Math.max(0, burdenLeft(h)))} more (Law 14.2.1.3).`);
      town.coin -= coin; h.purse += coin;
    }
    const order = route.ground.map((_, k) => k);
    if (route.between[0] !== h.at) order.reverse();
    h.road = { route: route.id, from: h.at, to, order, next: 0, hex: null };
    h.at = null;
    say(town, t, `${h.name} sets out for ${placeOf(to).name}${coin ? `, carrying ${coin}${sym()}` : ''}.`, 'good');
    return walk(t, i, gap, a.hexes);
  }

  /**
   * Ride with the trader (P-113.3a, Law 8.4.2): a hero standing where the town's
   * trader has just set out from, on its first day, goes with it. The trader keeps
   * the road's pace and the hero rolls nothing of their own; at nightfall, when the
   * trader has come in, the hero gets down where it stands (night()).
   */
  function ride(t, i) {
    const s = t.seats[i], h = s.hero, town = s.town, tr = town.trader;
    if (h.road) return bad(town, t, `${h.name} is already on the road on foot.`);
    if (!tr || tr.at !== null || tr.fishing) return bad(town, t, 'Your trader is not setting out today.');
    if (h.at !== tr.from) return bad(town, t, `Your trader set out from ${placeOf(tr.from).name}, and ${h.name} is not there.`);
    if (tr.legsLeft !== (tr.plan || []).length || tr.progress) return bad(town, t, `Your trader has already gone on ahead of ${h.name}.`);
    h.with = { route: tr.route, from: tr.from, to: tr.to };
    h.at = null;
    return say(town, t, `${h.name} rides with the trader for ${placeOf(tr.to).name}.`, 'good');
  }

  function turnBack(t, i, gap, hexes) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (!h.road) return bad(town, t, `${h.name} is not on the road.`);
    if (h.walked === t.round) return bad(town, t, `${h.name} has walked today's leg already (Law 8.4.1).`);
    const r = h.road, done = r.order.slice(0, r.next);
    /* Back the way they came: the hexes already walked, nearest first, then the place they left. */
    h.road = { route: r.route, from: r.to, to: r.from, order: done.slice(0, -1).reverse(), next: 0, hex: r.hex };
    say(town, t, `${h.name} turns back for ${placeOf(h.road.to).name}.`);
    if (!h.road.order.length) return arrive(t, i, gap);
    return walk(t, i, gap, hexes);
  }

  /**
   * Today's leg as it would go, changing nothing (Law 8.4.1, 8.4.3): the hexes the
   * pace track pays for, from where the hero stands on the road, each with its cost
   * and the pace left after it, and why the leg would stop. `o.to` plans the first
   * leg of a journey not yet begun from where the hero stands; `o.hexes` stops it
   * short. walk() moves the hero by exactly this plan, so the 3D page's walk along
   * the road (docs/world, P-113) and the table read one rule.
   * Returns null when there is no road to plan.
   */
  function legPlan(t, i, o = {}) {
    const s0 = t.seats[i], h = s0.hero;
    if (!h) return null;
    let r = h.road;
    if (!r && o.to && h.at && o.to !== h.at) {
      const route = routeBetween(h.at, o.to);
      if (!route) return null;
      const order = route.ground.map((_, k) => k);
      if (route.between[0] !== h.at) order.reverse();
      r = { route: route.id, from: h.at, to: o.to, order, next: 0, hex: null };
    }
    if (!r) return null;
    const route = routeOf(r.route), TE = global.TableEvents, Ar = global.Arcana;
    const roads = TE ? TE.roadsOf(t, route.id) : {}, foot = onFoot();
    const full = Ar ? Ar.paceOf(t, h) : h.box.pace;
    const most = Number(o.hexes) > 0 ? Math.floor(Number(o.hexes)) : Infinity;
    /* a plant card's help on foot today (docs/js/botany.js, P-119): the first hex of its ground is cheaper, or a river, or one more hex */
    let help = s0.town.boon && global.Botany ? global.Botany.boon(s0.town, { walk: true }) : null;
    let pace = full, next = r.next, stop = null, helped = false;
    const steps = [];
    while (next < r.order.length && steps.length < most) {
      const hex = r.order[next], code = route.ground[hex];
      const laid = roads[hex] !== null && roads[hex] !== undefined;
      let cost = Ar && Ar.burnt(t, h, route.id, hex) ? 0 : laid ? foot.road : foot.hexCost[code];
      if (help && !laid && help.ground && (terrainByCode(code) || {}).id === help.ground && cost > 0) { cost = Math.max(0, cost - help.less); help = null; helped = true; }
      else if (help && help.cross && (['R', 'L'].includes(code) || cost > pace)) { cost = 0; help = null; helped = true; }
      if (cost === null || cost === undefined) { stop = { why: 'ground', hex, code }; break; }
      const wholeLeg = cost > full && pace === full;
      if (cost > pace && !wholeLeg) { stop = { why: 'pace', hex, code, cost }; break; }
      pace = Math.max(0, pace - cost);
      steps.push({ hex, code, cost, laid, left: pace });
      next += 1;
      if (wholeLeg || pace === 0) { if (next < r.order.length) stop = { why: 'pace', hex: r.order[next], code: route.ground[r.order[next]] }; break; }
    }
    if (!stop && next < r.order.length && steps.length >= most) stop = { why: 'chosen' };
    return { route: route.id, from: r.from, to: r.to, order: r.order.slice(), done: r.next, full, pace, steps, stop, arrives: next >= r.order.length, ...(helped ? { helped } : {}) };
  }

  /**
   * One day leg (Law 8.4.1, 8.4.3): set the pace track to the card's P, and every hex
   * entered takes its cost off; a hex that costs more than what is left waits,
   * unless it costs more than the whole pace, which may be the whole of a leg
   * begun with a full track. A laid road costs the road cost whatever is under it.
   * `hexes`, when given, is where the walker chooses to stop (Law 8.4.3): at most that many.
   */
  function walk(t, i, gap, hexes) {
    const s = t.seats[i], h = s.hero, town = s.town, r = h.road;
    if (h.with) return bad(town, t, `${h.name} rides with the trader, who keeps the road's pace.`);
    if (!r) return bad(town, t, `${h.name} is not on the road; set out with "go".`);
    if (h.walked === t.round) return bad(town, t, `${h.name} has walked today's leg already (Law 8.4.1).`);
    if (h.drunk) return bad(town, t, `${h.name} is drunk and goes nowhere today (Law 16.6.1.3).`);
    const route = routeOf(r.route);
    const TE = global.TableEvents, Ar = global.Arcana;
    const held = Ar && Ar.stuck(t, h, true);
    if (held) { h.walked = t.round; return bad(town, t, `${h.name} ${held}.`); }
    const stop = TE.stoppedBy(t, 'porter', route);
    if (stop && !(Ar && Ar.opened(t, route.id, stop))) return bad(town, t, `${stop.from} holds the road for ${stop.rounds} more round${stop.rounds === 1 ? '' : 's'}.`);
    const plan = legPlan(t, i, { hexes });
    h.pace = plan.pace;
    const entered = plan.steps.map((p) => p.hex);
    for (const hex of entered) { r.next += 1; r.hex = hex; trod(h, route.id, hex); }
    if (plan.stop && plan.stop.why === 'ground') gap(i, 'hero-ground', `${plan.stop.code} ground cannot be walked on foot; ${h.name} stops short of it.`);
    h.walked = t.round;
    if (plan.helped) say(town, t, `${global.Botany.spend(town.boon)} helps ${h.name} on the way.`, 'good');
    if (!entered.length) return say(town, t, `${h.name} could make no ground today.`, 'bad');
    /* Every hex of another player's road pays its owner a toll (Law 8.4.5); the leg pays it out of the purse. */
    const tr = { route: route.id, seat: i, pack: { coin: h.purse } };
    for (const p of TE.legToll(t, tr, entered)) {
      town.log.push({ round: t.round, kind: 'bad', text: `Toll to ${t.seats[p.owner].name} for their road: ${p.paid}${sym()}${p.paid < p.owed ? ` of ${p.owed}${sym()} owed` : ''}.` });
      t.seats[p.owner].town.log.push({ round: t.round, kind: 'good', text: `${p.paid}${sym()} road toll from ${h.name}.` });
      if (p.paid < p.owed) (town.tollDebts = town.tollDebts || []).push({ owner: p.owner, coin: p.owed - p.paid });
    }
    h.purse = tr.pack.coin;
    if (r.next >= r.order.length) return arrive(t, i, gap);
    say(town, t, `${h.name} walks ${entered.length} hex${entered.length === 1 ? '' : 'es'} towards ${placeOf(r.to).name}: ${r.order.length - r.next} to go.`);
    discover(t, i, gap);
    return true;
  }

  /**
   * Where this hero has set foot, by road and hex: what the screen draws as known
   * ground for this seat and leaves as blank parchment for every other (ADVENTURE.md
   * step 4). A record, not a rule: nothing the table decides reads it.
   */
  function trod(h, route, hex) {
    const m = (h.trod = h.trod || {}), list = (m[route] = m[route] || []);
    if (!list.includes(hex)) list.push(hex);
  }
  /** The hexes of `route` this seat's hero has walked, or none. */
  const trodden = (t, i, route) => (((t.seats[i] || {}).hero || {}).trod || {})[route] || [];

  function arrive(t, i, gap) {
    const h = t.seats[i].hero;
    h.at = h.road.to; h.road = null;
    if (gap) gap(i, 'hero-discovery-settlement', `${h.name}'s leg ends in ${placeOf(h.at).name}. Law 11.1.1 rolls where every leg ends, and no discovery table is read by a settlement, so the twin rolls nothing there (R-124).`);
    return landed(t, i);
  }

  /** The hero has reached `h.at`, by road or by sea. */
  function landed(t, i) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (h.at === s.place) {
      /* Home: the purse goes back into the one pool, the pack into the stockpile (Law 3.2.4.1). */
      town.coin += h.purse;
      for (const [k, n] of Object.entries(h.pack)) town.stock[k] = (town.stock[k] || 0) + n;
      const brought = [h.purse ? `${h.purse}${sym()}` : '', ...Object.entries(h.pack).map(([k, n]) => `${n} ${D.name('commodity', k)}`)].filter(Boolean);
      h.purse = 0; h.pack = {};
      return say(town, t, `${h.name} is home${brought.length ? `, with ${brought.join(', ')}` : ''}.`, 'good');
    }
    return say(town, t, `${h.name} reaches ${placeOf(h.at).name}.`, 'good');
  }

  function purse(t, i, a) {
    const s = t.seats[i], h = s.hero, town = s.town, n = Math.max(0, Math.floor(Number(a.coin) || 0));
    if (!home(t, i)) return bad(town, t, 'Coin goes in and out of the purse in your own town.');
    if (!n) return bad(town, t, 'How much coin?');
    if (a.do === 'carry') {
      if (n > town.coin) return bad(town, t, `The town holds ${town.coin}${sym()}.`);
      if (n / R.carrying.coin.perKg > burdenLeft(h)) return bad(town, t, `That is ${kgText(n / R.carrying.coin.perKg)} and ${h.name} can take on ${kgText(Math.max(0, burdenLeft(h)))} more.`);
      town.coin -= n; h.purse += n;
    } else {
      if (n > h.purse) return bad(town, t, `The purse holds ${h.purse}${sym()}.`);
      h.purse -= n; town.coin += n;
    }
    return say(town, t, `${h.name}'s purse: ${h.purse}${sym()}.`);
  }

  /* ---- coin to spend: the purse away from home, the one pool at home */
  const coinOf = (t, i) => (home(t, i) ? t.seats[i].town.coin : t.seats[i].hero.purse);
  function pay(t, i, n) {
    if (home(t, i)) t.seats[i].town.coin -= n; else t.seats[i].hero.purse -= n;
  }

  /**
   * Shopping (Law 9.6): the items deck shuffled and dealt face up, as many cards
   * as the settlement's rank deals, at base value and a tenth. One deal a place a
   * round, the same for everybody who looks.
   */
  /** What a merchant deals from: the items deck and the potions deck, shuffled together (Law 9.6.3). */
  function merchantDeck() {
    const decks = (D.raw.components.decks || []).filter((x) => x.id === 'items' || x.id === 'potions');
    const keep = (x) => decks.some((d) => { const f = d.sourceFilter || {}; return (!f.class || x.class === f.class) && !(f.classNot || []).includes(x.class); });
    return (D.raw.items.items || []).filter(keep).map((x) => x.id);
  }
  function stockAt(t, place, gap, i) {
    t.shops = t.shops || {};
    const have = t.shops[place];
    if (have && have.round === t.round) return have.cards;
    const pl = placeOf(place), n = R.market.merchantStock[pl.rank || 'village'] || R.market.merchantStock.village;
    if (t.seats.some((x) => x.place === place)) gap(i, 'hero-shop', `A merchant is visited "in any settlement" (Law 9.6.1); ${pl.name} is a player's town, which has no printed rank, so the place's own rank (${pl.rank}) deals the stock.`);
    /* The items deck and the potions deck shuffled together, each what components.json says it is: weapons, armour and talismans are dealt from their own decks (Law 9.6.3). */
    const deck = merchantDeck();
    const cards = [];
    for (let k = 0; k < n && deck.length; k++) cards.push(deck.splice(Math.floor(t.rng() * deck.length), 1)[0]);
    t.shops[place] = { round: t.round, cards };
    return cards;
  }
  /** A travelling merchant met today where the hero stands (Law 11.2.2): he is gone by the next leg. */
  const metHere = (t, i) => { const m = t.roadside && t.roadside[i], r = t.seats[i].hero.road; return !!(m && r && m.round === t.round && m.route === r.route && m.hex === r.hex); };
  const priceOfItem = (it) => Math.round(it.baseValue * (1 + R.market.merchantMarkup));

  function shop(t, i, gap) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (h.road && !metHere(t, i)) return bad(town, t, 'There is no merchant on the open road unless the road turns one up (Law 11.2.2).');
    const cards = h.road ? t.roadside[i].cards : stockAt(t, h.at, gap, i);
    return say(town, t, `The merchant ${h.road ? 'on the road' : `at ${placeOf(h.at).name}`} deals: ${cards.map((id) => { const it = itemOf(id); return `${it.name} (${id}) ${priceOfItem(it)}${sym()}`; }).join('; ')}.`);
  }

  function buyItem(t, i, a, gap) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (h.road && !metHere(t, i)) return bad(town, t, 'There is no merchant on the open road unless the road turns one up (Law 11.2.2).');
    const cards = h.road ? t.roadside[i].cards : stockAt(t, h.at, gap, i);
    const k = cards.indexOf(a.id);
    if (k < 0) return bad(town, t, `The merchant ${h.road ? 'on the road' : `at ${placeOf(h.at).name}`} has no ${a.id} today; "shop" shows what he deals.`);
    const it = itemOf(a.id), price = priceOfItem(it);
    if (h.kit.length >= kitSlots()) return bad(town, t, `${h.name} has ${kitSlots()} kit slots and every one is full; drop something first (Law 14.4.1).`);
    if (it.massKg > burdenLeft(h)) return bad(town, t, `${it.name} weighs ${kgText(it.massKg)} and ${h.name} can take on ${kgText(Math.max(0, burdenLeft(h)))} more.`);
    if (coinOf(t, i) < price) return bad(town, t, `${it.name} costs ${price}${sym()}.`);
    pay(t, i, price);
    cards.splice(k, 1);
    h.kit.push(kitCard(it));
    return say(town, t, `${h.name} buys ${it.name} for ${price}${sym()}.`, 'good');
  }

  function drop(t, i, a) {
    const s = t.seats[i], h = s.hero, town = s.town;
    const k = h.kit.findIndex((x) => x.id === a.id);
    if (k < 0) return bad(town, t, `${h.name} carries no ${a.id}.`);
    const card = h.kit.splice(k, 1)[0];
    /* Law 14.4.1: anything the hero owns and is not carrying is left in a town's stockpile; put down at home, it is kept there. */
    if (home(t, i)) (town.kept = town.kept || []).push(card);
    return say(town, t, `${h.name} puts down ${itemOf(a.id).name}${home(t, i) ? ', and it is kept at home' : ' and leaves it where it lies'}.`);
  }

  /** The pack trades at the market where the hero stands (P-37, adopted: a hero away from home trades with the spread). */
  function trade(t, i, a) {
    const s = t.seats[i], h = s.hero, town = s.town, qty = Math.max(1, Number(a.qty) || 1);
    if (home(t, i)) return bad(town, t, 'At home the town trades with its own market; the hero\'s pack is for away.');
    if (h.road) return bad(town, t, 'There is no market on the open road.');
    if (!global.Table.marketAt(t, h.at)) return bad(town, t, `There is no market at ${placeOf(h.at).name}.`);
    const c = D.byId.commodity.get(a.id);
    if (!c) return bad(town, t, `No such good: ${a.id}.`);
    if (a.do === 'buy' && c.massKg * qty > burdenLeft(h)) return bad(town, t, `That is ${kgText(c.massKg * qty)} and ${h.name} can take on ${kgText(Math.max(0, burdenLeft(h)))} more.`);
    const proxy = { coin: h.purse, stock: h.pack, market: t.markets[h.at], rng: t.rng, round: t.round, buildings: [{ id: 'market' }], specialists: [], log: [], onGap: town.onGap };
    const ok = E.trade(proxy, a.id, qty, a.do);
    h.purse = proxy.coin;
    for (const l of proxy.log) town.log.push({ ...l, text: `${h.name} at ${placeOf(h.at).name}: ${l.text}` });
    return ok;
  }

  /**
   * A provision card filled (Law 8.6.1.6): coin a meal at any inn or market, up to
   * its K box; in your own town a unit of food from stock fills one meal.
   */
  function fill(t, i, a, gap) {
    const s = t.seats[i], h = s.hero, town = s.town;
    const card = h.kit.find((k) => (itemOf(k.id) || {}).class === 'provision');
    if (!card) return bad(town, t, `${h.name} carries no provision card to fill; one is bought from a merchant ("shop").`);
    const it = itemOf(card.id), room = it.uses - card.uses;
    const want = Math.min(room, Math.max(1, Number(a.meals) || room));
    if (!want) return bad(town, t, `${it.name} is full.`);
    if (h.road) return bad(town, t, 'Meals are bought at an inn or a market, not on the open road.');
    if (home(t, i)) {
      const food = Object.keys(town.stock).map((id) => D.byId.commodity.get(id)).filter((c) => c && c.category === 'food' && town.stock[c.id] > 0).sort((x, y) => x.baseValue - y.baseValue);
      let got = 0;
      for (const c of food) while (got < want && town.stock[c.id] > 0) { town.stock[c.id] -= 1; if (!town.stock[c.id]) delete town.stock[c.id]; got += 1; }
      if (!got) return bad(town, t, 'The town has no food to spare for the road.');
      card.uses += got;
      return say(town, t, `${h.name} fills ${it.name} from the stockpile: ${got} meal${got === 1 ? '' : 's'} (${card.uses} of ${it.uses}).`);
    }
    if (!innAt(t, h.at) && !global.Table.marketAt(t, h.at)) return bad(town, t, `There is no inn and no market at ${placeOf(h.at).name}.`);
    const per = R.upkeep.food.refill.coinPerMeal, n = Math.min(want, Math.floor(h.purse / per));
    if (!n) return bad(town, t, `A meal is ${per}${sym()} and the purse holds ${h.purse}${sym()}.`);
    h.purse -= n * per; card.uses += n;
    return say(town, t, `${h.name} buys ${n} meal${n === 1 ? '' : 's'} for ${it.name}, ${n * per}${sym()} (${card.uses} of ${it.uses}).`);
  }

  function drinkCup(t, i) {
    const s = t.seats[i], h = s.hero, town = s.town;
    const where = h.road ? null : h.at;
    if (!where || !innAt(t, where)) return bad(town, t, 'A cup is bought at an inn (Law 8.7.2).');
    const cup = R.drink.coinPerCup;
    if (coinOf(t, i) < cup) return bad(town, t, `A cup is ${cup}${sym()}.`);
    pay(t, i, cup);
    const next = E.drink({ charisma: h.charisma, wisdom: h.wisdom, wisdomLost: h.wisdomLost, thirst: h.thirst });
    Object.assign(h, { charisma: next.charisma, wisdom: next.wisdom, wisdomLost: next.wisdomLost, thirst: next.thirst, drunk: next.drunk });
    return say(town, t, `${h.name} drinks a cup (${cup}${sym()}): charisma ${h.charisma}, wisdom ${h.wisdom}${h.drunk ? ' - drunk, and does nothing else today' : ''}.`);
  }

  /** Medical aid where the hero stands: an infirmary, or a healer in your own town (Law 8.6.1.4). */
  function aidHere(t, i) {
    const s = t.seats[i], h = s.hero;
    if (h.road || h.with) return null;
    const own = home(t, i);
    if (own && s.town.specialists.includes('healer')) return { per: R.rest.medicalAid.healerPerRound, coin: 0, by: 'the town\'s healer' };
    if (infirmaryAt(t, h.at)) return { per: R.rest.medicalAid.infirmaryPerRound, coin: own ? 0 : R.rest.medicalAid.cost.coin, by: 'the infirmary' };
    return null;
  }

  function rest(t, i) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (h.health >= h.box.health) return bad(town, t, `${h.name} is not hurt.`);
    const aid = aidHere(t, i);
    if (!aid) return bad(town, t, 'Health comes back only under medical aid - a healer, an infirmary or a physician - and there is none here (Law 8.6.1.4).');
    h.resting = t.round;
    return say(town, t, `${h.name} rests under ${aid.by} today${aid.coin ? `, ${aid.coin}${sym()} at nightfall` : ''}.`);
  }

  function rise(t, i, a) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (!h.owed.length) return bad(town, t, `${h.name} has no rise owed; one comes every ${R.level.milestones.every}th level (Law 16.4.5).`);
    const r = R.level.milestones.choose.find((x) => x.stat === a.stat);
    if (!r) return bad(town, t, `A rise is one of: ${R.level.milestones.choose.map((x) => x.stat).join(', ')}.`);
    if (h.box[r.stat] + r.by > ceiling()) return bad(town, t, `That would take ${r.stat} past ${ceiling()}; choose again.`);
    h.owed.shift();
    h.box[r.stat] += r.by;
    if (r.stat !== 'burden') h[r.stat] += r.by;
    h.rises.push(r.stat);
    return say(town, t, `${h.name} rises: ${r.stat} +${r.by}, now ${h.box[r.stat]}, this game and every game after.`, 'good');
  }

  /* ------------------------------------------------------------ discovery (Law 11) */

  /*
   * Where a hero's leg ends on the road the land answers (Law 11.1.1): one roll of
   * the discovery die on the table for that hex, read by its terrain letter, or by
   * the road table where a road is laid on it (11.1.2), with the monster band moved
   * the way the trader's roll moves it (11.1.5: TableEvents.monsterBand, the one
   * place that sum lives). What persists stays on the hex (11.1.3): a monster left
   * standing is a lair in `t.lairs`, the same list the event cards and the trader's
   * roll read, so a trader meets a lair a hero left and a hero meets one a card
   * laid; a trace or a cave mouth is a find in `t.finds`.
   *
   * The roll is the hero's own, and only the hero's (the trader's is left as it
   * is). Its dice are a stream of their own, numbered off the table's seed, the
   * way the wild animals' are (table.js hash01): adding it moved no card, no
   * labour roll and no market die in any game already kept.
   *
   * Played: nothing, a travelling merchant (11.2.2), a traveller's news (11.2.3),
   * a monster (11.2.5, with one exchange of battle or a run, Law 12) and its lair
   * (11.3.2), a trace (11.2.6), a cave mouth and going in (11.2.7), binoculars and
   * a lantern under a Blood Moon (11.1.5.3). Bandits, a hazard, pirates, flotsam
   * and a hoard print their numbers only in words (R-123), and an omen draws from
   * a quest deck the table does not deal yet (step 9): the twin writes each of
   * those down and passes it by.
   */
  function unit(t) {
    t.heroRolls = (t.heroRolls || 0) + 1;
    let a = 2166136261 >>> 0;
    for (const ch of `${t.seed}|hero|${t.heroRolls}`) { a ^= ch.charCodeAt(0); a = Math.imul(a, 16777619) >>> 0; }
    a = (a + 0x6d2b79f5) >>> 0;
    let x = Math.imul(a ^ (a >>> 15), 1 | a);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  }
  const roll = (t, faces) => 1 + Math.floor(unit(t) * faces);
  const pick = (t, list) => list[Math.floor(unit(t) * list.length)];
  const dieFaces = () => Number(String(D.raw.discovery.die).replace(/\D/g, '')) || 20;
  const resultOf = (id) => (D.raw.discovery.results || []).find((x) => x.id === id) || { id, name: id };
  const discoveryTable = (id) => (D.raw.discovery.tables || []).find((x) => x.id === id) || null;

  /** The table a leg's end reads (Law 11.1.2): the road's where one is laid, else the ground's. */
  function tableFor(t, route, hex) {
    const roads = global.TableEvents.roadsOf(t, route.id);
    const laid = roads[hex] !== null && roads[hex] !== undefined;
    return laid ? discoveryTable('road') : (D.raw.discovery.tables || []).find((x) => x.code === route.ground[hex]) || null;
  }

  /** What a face reads on `table` today, the monster band moved (Law 11.1.5); the same reading as the trader's roll. */
  function readFace(t, route, hex, table, r) {
    let result = (table.entries.find((e) => { const [a, b] = String(e.roll).split('-').map(Number); return r >= a && r <= (b || a); }) || {}).result || 'nothing';
    const band = global.TableEvents.monsterBand(t, route, hex, table);
    if (band) {
      if (r >= band.bottom && r <= band.top && band.bottom <= band.top && r < dieFaces()) result = 'monster';
      else if (result === 'monster') result = 'nothing';
    }
    return result;
  }

  /** A worn card loses a rung; at 0 it is finished and leaves the kit (rules.json wear.atZero). */
  function wearDown(t, i, card, by = R.wear.perUse) {
    const h = t.seats[i].hero;
    if (card.wear === null || card.wear === undefined) return;
    card.wear = Math.max(0, card.wear - by);
    if (card.wear === 0) { h.kit.splice(h.kit.indexOf(card), 1); say(t.seats[i].town, t, `${itemOf(card.id).name} is worn out and discarded.`, 'bad'); }
  }

  const findAt = (t, kind, route, hex) => (t.finds || []).find((f) => f.kind === kind && f.route === route && f.hex === hex) || null;
  /* a monster a quest shuts in a cave (P-122) is on this list only while it is being fought, and never attacks anybody on the hex */
  const lairAt = (t, route, hex) => (t.lairs || []).find((x) => x.route === route && x.hex === hex && !x.shut) || null;
  /** Every find a roll has left, and every lair, for the screen (ADVENTURE.md step 4). */
  const finds = (t) => ({ finds: (t.finds || []).slice(), lairs: (t.lairs || []).filter((l) => l.route) });

  /** A trace or a cave mouth marked on the hex, once (Law 11.1.3). */
  function mark(t, i, kind, route, hex) {
    if (findAt(t, kind, route, hex)) return false;
    (t.finds = t.finds || []).push({ kind, route, hex, round: t.round, seat: i, by: t.seats[i].hero.name, spent: false });
    return true;
  }

  /** The roll where a hero's leg ends on the road. */
  function discover(t, i, gap) {
    const s = t.seats[i], h = s.hero, town = s.town, r = h.road;
    const route = routeOf(r.route), hex = r.hex;
    /* Law 11.3.2: a lair attacks any party that ends a leg there, and no roll is made. */
    const lair = lairAt(t, route.id, hex);
    /* Law 12.1.3: a befriended monster guards its hex for its friend, and lets them by. */
    if (lair && lair.friend === i) return say(town, t, `${h.name}'s leg ends on hex ${hex + 1}, where the ${lair.name} ${h.name} befriended keeps guard and lets them by.`, 'good');
    if (lair && lair.battle !== undefined) return say(town, t, `${h.name}'s leg ends on hex ${hex + 1}, where the ${lair.name} is already in a fight with ${t.seats[lair.battle].hero.name}; no roll is made.`, 'bad');
    if (lair) { say(town, t, `${h.name}'s leg ends on hex ${hex + 1}, on a lair: ${lair.name}${lair.friend !== undefined ? `, which guards the hex for ${t.seats[lair.friend].hero.name}` : ''}.`, 'bad'); return meet(t, i, foeOfLair(lair), gap); }
    const table = tableFor(t, route, hex);
    if (!table) return gap(i, 'hero-discovery-table', `No discovery table is read by ${route.ground[hex]} ground.`);
    const n = roll(t, dieFaces());
    let result = readFace(t, route, hex, table, n);
    let said = `rolled ${n}`;
    /* Law 11.1.5.3: binoculars re-roll one discovery roll a round, and the second stands. The twin looks again at trouble it would rather not meet. */
    const glass = h.kit.find((k) => k.id === 'binoculars');
    if (glass && h.glassed !== t.round && ['monster', 'bandits', 'hazard', 'pirates'].includes(result) && !(result === 'monster' && h.answer === 'fight')) {
      const again = roll(t, dieFaces());
      said += `, ${resultOf(result).name.toLowerCase()} - looked again through the binoculars, ${again}`;
      result = readFace(t, route, hex, table, again);
      h.glassed = t.round;
      wearDown(t, i, glass);
    }
    say(town, t, `${h.name}'s leg ends on hex ${hex + 1}, ${table.name} (${said}): ${resultOf(result).name}.`);
    /* Law 13.3: Mist Veil, readied, is cast after the roll. */
    if (global.Arcana) result = global.Arcana.veil(t, i, result);
    return outcome(t, i, result, { route, hex, gap, cave: false });
  }

  /** Do what a result says (Law 11.2), on the road or in a cave. */
  function outcome(t, i, result, at) {
    const s = t.seats[i], h = s.hero, town = s.town, { route, hex, gap } = at;
    switch (result) {
      case 'nothing': return true;
      case 'merchant': return roadside(t, i, route, hex, gap);
      case 'traveller': return traveller(t, i);
      case 'monster': {
        const ground = terrainByCode(route.ground[hex]);
        const held = new Set((t.lairs || []).map((l) => l.monster).filter(Boolean));
        /* Law 11.2.5: drawn until its ground includes this hex's terrain, the rest shuffled back - one card off those that match. A card standing in a lair is not in the deck (11.3.1.5), nor is a unique one (11.2.5, P-94 adopted). */
        const deck = D.raw.monsters.monsters.filter((m) => !m.campaign && !m.unique && !held.has(m.id) && (m.terrains || []).includes(ground && ground.id));
        if (!deck.length) return say(town, t, `No monster in the deck walks ${ground ? ground.name : 'this ground'}; the country is quiet.`);
        const m = pick(t, deck);
        return meet(t, i, { card: m, name: m.name, strength: m.strength, armour: m.armour || 0, pace: m.pace, health: m.health, wounds: 0, lair: null }, gap, at.cave);
      }
      case 'commodity-trace':
        if (mark(t, i, 'trace', route.id, hex)) say(town, t, `A trace tile goes on hex ${hex + 1}: a survey here is at +2 until the deposit is found or ruled out (Law 11.2.6).`, 'good');
        gap(i, 'hero-trace', 'A trace is marked on a hex of the road; a prospector surveys where it stands (Law 5), and the twin sends no prospector onto the map yet, so the trace waits.');
        return true;
      case 'cave-mouth':
        if (mark(t, i, 'cave', route.id, hex)) say(town, t, `A cave tile goes on hex ${hex + 1}: with a lit torch or lantern, "hero cave" goes in, now or on any later visit (Law 11.2.7).`, 'good');
        return true;
      case 'quest-omen':
        if (t.quests && global.Quests) return global.Quests.omen(t, i);
        gap(i, 'hero-omen', 'An omen draws the top of the quest deck (Law 11.2.8), and the table deals no quest deck yet (ADVENTURE.md step 9): the card goes to the bottom unseen.');
        return true;
      default:
        gap(i, `hero-${result}`, `${resultOf(result).name}: Law ${({ bandits: '11.2.4', hazard: '11.2.9', pirates: '11.2.10', flotsam: '11.2.11', hoard: '11.2.12' })[result] || '11.2'} prints its numbers only in words, which the twin cannot read, so ${h.name} passes it by (R-123).`);
        return true;
    }
  }

  /** Law 11.2.2: a travelling merchant deals the roadside stock, at base value and a tenth, and has heard one family's prices. */
  function roadside(t, i, route, hex, gap) {
    const s = t.seats[i], h = s.hero, town = s.town, r = h.road;
    const deck = merchantDeck();
    const cards = [];
    for (let k = 0; k < R.market.merchantStock.roadside && deck.length; k++) cards.push(deck.splice(Math.floor(unit(t) * deck.length), 1)[0]);
    (t.roadside = t.roadside || {})[i] = { round: t.round, route: route.id, hex, cards };
    say(town, t, `A travelling merchant deals: ${cards.map((id) => { const it = itemOf(id); return `${it.name} (${id}) ${priceOfItem(it)}${sym()}`; }).join('; ')}. "hero buy-item" buys today, here.`, 'good');
    /* He has heard prices: one family's, at the nearest settlement. */
    const near = (r.order.length - r.next) <= r.next ? r.to : r.from, m = t.markets && t.markets[near];
    if (!m) return true;
    const seated = (m.seated || D.commodities.map((c) => c.id)).map((id) => D.byId.commodity.get(id)).filter(Boolean);
    const family = pick(t, [...new Set(seated.map((c) => c.category))]);
    if (family) say(town, t, `He has heard ${placeOf(near).name}'s ${family} prices: ${seated.filter((c) => c.category === family).map((c) => `${c.name} ${E.priceOf({ market: m }, c.id).base}${sym()}`).join(', ')}.`);
    return true;
  }

  /** Law 11.2.3: news on the road - the top of the event deck, looked at and put back. */
  function traveller(t, i) {
    const town = t.seats[i].town, deck = t.events && t.events.deck;
    const top = deck && deck.length ? D.byId.card.get(deck[deck.length - 1]) : null;
    return say(town, t, top ? `A traveller has news: the next card off the event deck is ${top.name}.` : 'A traveller passes with nothing worth hearing.');
  }

  /** The foe a lair holds: its card at its full S and H again (Law 11.3.1.5), or an event's beast, which has only a strength. */
  function foeOfLair(lair) {
    const m = lair.monster ? D.raw.monsters.monsters.find((x) => x.id === lair.monster) : null;
    /* Law 12.2.7 (P-88, adopted): a lair heals when its board is cleared, so it is met again at its card's full H. */
    return { card: m, name: lair.name, strength: lair.strength, armour: m ? m.armour || 0 : lair.armour || 0, pace: m ? m.pace : lair.pace, health: m ? m.health : null, wounds: 0, lair };
  }

  /**
   * A monster met where a leg ends (Law 11.3, 12). The hero's standing answer
   * ("hero answer flee|fight") says whether to run when it can: a party runs only
   * if its running pace beats the monster's P (Law 12, Running away). One who
   * cannot, or will not, stands, and the battle begins with today's exchange
   * (docs/js/battle.js): one more each round while both sides stay. What is left
   * standing when the hero goes is a lair (11.3.1.5, 11.3.2).
   */
  function meet(t, i, foe, gap, inCave = false, sea = null) {
    if (sea) return meetAtSea(t, i, foe, gap, sea);
    const s = t.seats[i], h = s.hero, town = s.town, r = h.road, route = routeOf(r.route), hex = r.hex;
    const who = `${foe.card && !foe.shut ? 'A' : 'The'} ${foe.name}`;
    const stats = `S${foe.strength} A${foe.armour}${foe.pace !== undefined ? ` P${foe.pace}` : ''}${foe.health !== null ? ` H${foe.health}` : ''}`;
    /* Law 11.1.5.3: a lit lantern under a Blood Moon may always withdraw before the encounter begins. */
    if (!foe.shut && t.holds && t.holds.some((x) => x.kind === 'band' && x.value > 0) && h.kit.some((k) => k.id === 'lantern')) {
      say(town, t, `${who} (${stats}), and under the blood moon ${h.name}'s lantern shows it in time to withdraw.`);
      return true;
    }
    /* a dog of their own barks before it is on them (docs/js/pet.js, P-124): faster away for this meeting, and for as long as it lasts */
    const warned = t.dogs && global.Pet ? global.Pet.warns(t, i, foe, inCave) : 0;
    const running = runningAt(t, i, route.id, hex) + warned;
    /* whoever goes into a quest's cave has gone in to fight (P-122): the standing answer is for what the road turns up */
    const stands = h.answer === 'fight' || !!foe.shut, can = E.canFlee(running, foe);
    if (!stands && can) {
      say(town, t, `${who} (${stats})! ${h.name} runs at ${running} against its ${foe.pace ?? 0} and gets away, ${inCave ? 'out of the cave' : 'back the way they came'}; it stays on hex ${hex + 1}, a lair.`, 'bad');
      if (foe.pace === undefined) gap(i, 'hero-beast-pace', `${foe.name} came off an event card, which prints a strength and no pace, so anybody outruns it (R-123).`);
      leaveLair(t, i, foe, route, hex);
      /* Out of a cave is out onto its own hex: the hero ran from the cave, not along the road. */
      if (!inCave) flee(t, i);
      return true;
    }
    say(town, t, `${who} (${stats})! ${!stands ? `${h.name} runs at ${running}, no faster than its ${foe.pace ?? 0}, and must stand.` : `${h.name} stands and fights.`}`, 'bad');
    return global.Battles.begin(t, i, foe, { kind: 'road', route: route.id, hex, cave: inCave, ...(warned ? { warned } : {}) }, gap);
  }

  /** A walker's running pace on a hex of the road (Law 12.1.5.1): the card's P, less what the hex costs above 1. */
  function runningAt(t, i, routeId, hex) {
    const h = t.seats[i].hero, route = routeOf(routeId), foot = onFoot();
    const roads = global.TableEvents.roadsOf(t, route.id);
    const laid = roads[hex] !== null && roads[hex] !== undefined;
    return E.runningPace(h.box.pace, laid ? foot.road : foot.hexCost[route.ground[hex]]);
  }

  /**
   * A monster met where a ship's leg ends (ADVENTURE.md step 5). The same meeting
   * as on the road, with the ship in place of the walker: the party runs on the
   * ship's pace (Law 12.1.5.1, 8.4.4), and what the voyage says is its own -
   * `sea` = { where, pace, cost, flee(), lair(foe), wound(n) } from docs/js/voyage.js.
   */
  function meetAtSea(t, i, foe, gap, sea) {
    const s = t.seats[i], h = s.hero, town = s.town;
    const who = `${foe.card ? 'A' : 'The'} ${foe.name}`;
    const stats = `S${foe.strength} A${foe.armour}${foe.pace !== undefined ? ` P${foe.pace}` : ''}${foe.health !== null ? ` H${foe.health}` : ''}`;
    const running = E.runningPace(sea.pace, sea.cost), can = E.canFlee(running, foe);
    if (h.answer !== 'fight' && can) {
      say(town, t, `${who} (${stats})! The ship runs at ${running} against its ${foe.pace ?? 0} and gets away, back the way she came; it stays ${sea.where}, a lair.`, 'bad');
      sea.lair(foe);
      sea.flee();
      return true;
    }
    say(town, t, `${who} (${stats})! ${h.answer !== 'fight' ? `The ship runs at ${running}, no faster than its ${foe.pace ?? 0}, and must stand.` : `${h.name} stands and fights from the deck.`}`, 'bad');
    return global.Battles.begin(t, i, foe, { kind: 'sea', atlas: h.sea.at.slice() }, gap);
  }

  /**
   * Law 12.1.5.2, Running away: withdraw the way you came and end your movement -
   * one hex back, or into the place behind. Worked out from the route itself, not
   * from the journey's own list of hexes, because a road turned back mid-way lists
   * only the hexes it has left to walk: `from` is always the place behind the
   * walker and `to` the place ahead.
   */
  function flee(t, i) {
    const h = t.seats[i].hero, r = h.road, route = routeOf(r.route);
    const full = route.ground.map((_, k) => k);
    if (route.between[0] === r.to) full.reverse();
    const at = full.indexOf(r.hex);
    if (at <= 0) { h.road = { route: r.route, from: r.to, to: r.from, order: [], next: 0, hex: null }; arrive(t, i); return; }
    r.order = full; r.next = at; r.hex = full[at - 1];
  }

  function leaveLair(t, i, foe, route, hex) {
    if (foe.lair) return foe.lair;
    /* One lair to a hex: a second monster left standing where one already lairs (met in a cave under it) goes back into the deck. */
    if (!foe.shut && lairAt(t, route.id, hex)) { say(t.seats[i].town, t, `A ${foe.name} already has its lair here; this one will go back into the dark when the fight is done.`); return null; }
    const lair = { id: `${foe.card.id}-${t.round}-${i}`, name: foe.name, strength: foe.strength, armour: foe.armour, pace: foe.pace, monster: foe.card.id, route: route.id, hex, place: null, from: t.seats[i].hero.name, health: foe.health, ...(foe.shut ? { shut: true } : {}) };
    (t.lairs = t.lairs || []).push(lair);
    return lair;
  }

  /* ------------------------------------------------------------ the Minotaur at home (P-125; Law 15.1.7C) */

  const mazeData = () => (D.raw.labyrinth || {}).minotaur;
  /** Whether seat i's town has the Labyrinth's gate beside it: some have no room for it (data/labyrinth.json minotaur.noGate). */
  function gateAt(t, i) {
    const M = mazeData();
    if (!t.labyrinth || !M) return false;
    const place = t.seats[i].place, list = M.noGate[t.castle ? 'castle' : 'plain'];
    const beside = Math.min(5, t.seats.filter((s, k) => k !== i && s.place === place).length);
    return !(list[place] || list['*']).includes(beside);
  }
  /** Whether the Minotaur is at home at this table: set with him, and a person's town has the gate. Then his quest card sends nobody to a cave. */
  const mazeHome = (t) => !!(t.minotaur && t.heroes && t.seats.some((s, i) => !s.computer && gateAt(t, i)));

  /**
   * What seat i finds in the round chamber, changing nothing: null at a table he is
   * not at home at; else { state, line, choice } - `state` is after (slain), ready,
   * ongoing, other, or why your hero may only look (nobody, away, busy, down, done),
   * `line` its words, `choice` the numbers on both sides when you may fight.
   */
  function mazeView(t, i) {
    if (!mazeHome(t)) return null;
    const M = mazeData(), W = M.words, h = t.seats[i].hero, m = D.raw.monsters.monsters.find((x) => x.id === M.monster);
    const said = (state, more = {}) => ({ state, line: W[state].replace('{hero}', h ? h.name : '').replace('{name}', more.name || ''), monster: m, slain: t.minotaurSlain || null });
    if (t.minotaurSlain) return said('after');
    const his = (x) => !!(x && x.battle && x.battle.monster === M.monster);
    if (his(h)) return said('ongoing');
    const k = t.seats.findIndex((s) => his(s.hero));
    if (k >= 0) return said('other', { name: t.seats[k].hero.name });
    if (!h) return said('nobody');
    if (h.fallen || h.health <= 0) return said('down');
    if (t.campaign) return said('story');
    if (h.party || h.sea || h.port || h.with || !home(t, i)) return said('away');
    if (h.battle) return said('busy');
    if (h.mazed === t.round) return said('done');
    const g = h.kit.reduce((n, c) => { const it = itemOf(c.id) || {}; return n + (it.battle || 0) + (it.armour || 0); }, 0);
    const fill = { strength: m.strength, armour: m.armour || 0, health: m.health, his: m.strength + (m.armour || 0), hero: h.name, yours: h.strength + g };
    return { state: 'ready', line: null, monster: m, slain: null, choice: W.choice.replace(/\{(\w+)\}/g, (x, key) => (fill[key] === undefined ? x : fill[key])) };
  }

  /** "hero maze": into the round chamber to fight him. An ordinary battle, its first exchange today (docs/js/battle.js). */
  function enterMaze(t, i, gap) {
    const s = t.seats[i], h = s.hero, town = s.town, v = s.computer ? null : gateAt(t, i) ? mazeView(t, i) : null;
    if (s.computer) return bad(town, t, 'A computer player never goes in to the Minotaur (P-125).');
    if (!v) return bad(town, t, `There is no Labyrinth beside ${placeOf(s.place).name}.`);
    if (v.state !== 'ready') return bad(town, t, v.line);
    const m = v.monster;
    h.mazed = t.round;
    say(town, t, `${h.name} walks into the round chamber, and the Minotaur comes to meet them.`, 'bad');
    return global.Battles.begin(t, i, { card: m, name: m.name, strength: m.strength, armour: m.armour || 0, pace: m.pace, health: m.health, wounds: 0, lair: null }, { kind: 'maze' }, gap);
  }

  /** "hero answer flee|fight": how the hero meets a monster it could outrun. */
  function answer(t, i, a) {
    const s = t.seats[i], h = s.hero;
    if (!['flee', 'fight'].includes(a.how)) return bad(s.town, t, 'Answer flee or fight.');
    h.answer = a.how;
    return say(s.town, t, `${h.name} will ${a.how === 'fight' ? 'stand and fight what the road turns up' : 'run from a monster when they can outpace it'}.`);
  }

  /**
   * "hero cave": into a cave tile on the hex where the hero stands (Law 11.2.7),
   * with a lit torch, which spends a use, or a lantern, which spends none. One
   * draw on the cave table, its monster band moved like any other (11.1.5).
   */
  function enterCave(t, i, gap) {
    const s = t.seats[i], h = s.hero, town = s.town, r = h.road;
    if (!r || r.hex === null) return bad(town, t, `${h.name} is not on the road.`);
    const route = routeOf(r.route), c = findAt(t, 'cave', route.id, r.hex);
    if (!c) return bad(town, t, `There is no cave on hex ${r.hex + 1}.`);
    if (c.spent) return bad(town, t, 'This cave is spent: a known camp now, and nothing in it.');
    /* Law 15.1 (P-122): while a card that shuts a monster in this cave is held, only its holder's hero goes in */
    const den = c.quest && t.quests ? D.raw.monsters.monsters.find((m) => m.id === c.monster) : null;
    if (den && c.holder !== i) return bad(town, t, `This cave is ${t.seats[c.holder].name}'s while they hold ${D.raw.quests.quests.find((q) => q.id === c.quest).name}: nobody else may go in.`);
    if (h.caved === t.round) return bad(town, t, `${h.name} has been in once today.`);
    const lantern = h.kit.find((k) => k.id === 'lantern') || (global.Arcana && global.Arcana.lit(t, h) ? { id: 'spell' } : null), torch = h.kit.find((k) => k.id === 'torch' && k.uses > 0);
    if (!lantern && !torch) return bad(town, t, 'A cave is entered with a lit torch or lantern (Law 11.2.7).');
    h.caved = t.round;
    if (!lantern) { torch.uses -= 1; if (!torch.uses) h.kit.splice(h.kit.indexOf(torch), 1); }
    if (den) {
      say(town, t, `${h.name} goes into the cave by ${lantern ? 'lantern' : 'torchlight'}${lantern ? '' : torch.uses ? ` (${torch.uses} left)` : ' (the last of it)'}. No card is drawn: the ${den.name} is here.`);
      global.Quests.caved(t, i);
      return meet(t, i, { card: den, name: den.name, strength: den.strength, armour: den.armour || 0, pace: den.pace, health: den.health, wounds: 0, lair: null, shut: true }, gap, true);
    }
    const table = discoveryTable('cave'), n = roll(t, dieFaces()), result = readFace(t, route, r.hex, table, n);
    say(town, t, `${h.name} goes into the cave by ${lantern ? 'lantern' : 'torchlight'}${lantern ? '' : torch.uses ? ` (${torch.uses} left)` : ' (the last of it)'} and draws ${n}: ${resultOf(result).name}.`);
    if (global.Quests) global.Quests.caved(t, i);
    gap(i, 'hero-cave-spent', 'A cave "once emptied is marked spent" (Law 11.2.7) and nothing says what empties one, so the twin never marks one spent (R-126).');
    return outcome(t, i, result, { route, hex: r.hex, gap, cave: true });
  }

  /* ------------------------------------------------------------ dawn and night */

  /** Morning: the pace track goes back to the card (Law 3.2.5.1.4C). */
  function dawn(t) {
    for (const s of t.seats) if (s.hero) s.hero.pace = s.hero.box.pace;
    /* and every hero gains mana (Law 13.1.1.1, P-84) */
    if (global.Arcana) global.Arcana.dawn(t);
  }

  /** Before the Feeding phase: a hero in their own town is one more mouth there (rules.json upkeep.food.atHome). */
  function beforeFeeding(t) {
    t.seats.forEach((s, i) => { if (s.hero) s.town.heroAtHome = home(t, i) && !s.hero.fallen; });
  }

  /**
   * The night, after the towns have eaten (Law 8.6.1): a hero at home has eaten
   * with the workers and drunk at the well; one away eats a meal off a provision
   * card or goes without, and drinks only where there is water. Then the limits
   * bleed health, a sleep puts strength and drink back, aid mends, and fame
   * the town's score earned becomes deeds.
   */
  function night(t, gap) {
    /* A battle with no blow struck by day is fought at nightfall (docs/js/battle.js); then ships sail (docs/js/voyage.js), and the hero eats where the ship has brought them. */
    if (global.Battles) global.Battles.night(t, gap);
    if (global.Voyages) global.Voyages.night(t, gap);
    t.seats.forEach((s, i) => {
      const h = s.hero;
      if (!h || s.quiet) return;
      /* In a campaign the party is fed by the story (docs/js/campaign.js, R-166): a night's sleep, and fame, and nothing else here. */
      if (h.party && global.Campaigns) { global.Campaigns.heroNight(t, i, gap); h.strength = h.box.strength; fame(t, i); return; }
      /* Riding with the trader (P-113.3a): the traders moved tonight before this, so a trader come in sets the hero down where it stands. */
      if (h.with) {
        const tr = s.town.trader;
        if (!tr || tr.at !== null) { h.at = tr ? tr.at : h.with.to; h.with = null; landed(t, i); }
      }
      const town = s.town, ground = groundHere(h, t);
      if (home(t, i)) {
        /* Fed with the workers if the town fed everybody (Engine feed: fedInFull); a town that went short counts its hero among the unfed. */
        if (town.fedInFull !== false) h.hunger = 0; else h.hunger = E.hungerAfterRound(h.hunger, null, 0);
        h.thirst = 0;
      } else {
        const card = !(global.Arcana && global.Arcana.fed(t, h)) && h.kit.find((k) => (itemOf(k.id) || {}).class === 'provision' && k.uses > 0);
        const meals = card ? 1 : 0;
        if (card) card.uses -= 1;
        /* Long Ration (docs/js/arcana.js): no hungrier tonight. */
        if (!(global.Arcana && global.Arcana.fed(t, h))) h.hunger = E.hungerAfterRound(h.hunger, ground.terrain, meals);
        const water = ground.settlement || ground.camp || ['B', 'R', 'L'].includes(ground.code);   // and at sea: "Sea water is not drink" (Law 8.6.1.2)
        h.thirst = water ? 0 : E.thirstAfterRound(h.thirst, ground.terrain);
        if (global.Arcana && global.Arcana.fed(t, h)) say(town, t, `${h.name} lives on the Long Ration tonight.`);
        else if (card) say(town, t, `${h.name} eats a meal off ${itemOf(card.id).name} (${card.uses} left).`);
        else say(town, t, `${h.name} has nothing to eat tonight: hunger ${h.hunger} of ${R.upkeep.hunger.limit}.`, 'bad');
        if (card && card.uses === 0) gap(i, 'hero-ration-wear', `${itemOf(card.id).name} is empty. Law 14.4.3 says a provision's wear is the days left; Law 8.6.1.6 says it is filled again. The table walks only its K ladder and never discards it (R-111).`);
      }
      if (global.Arcana) global.Arcana.night(t, i);
      if (h.hunger >= R.upkeep.hunger.limit) { h.health += R.upkeep.hunger.atLimit.health; say(town, t, `${h.name} is starving: health ${h.health}.`, 'bad'); }
      if (h.thirst >= R.upkeep.thirst.limit) { h.health += R.upkeep.thirst.atLimit.health; say(town, t, `${h.name} is parched: health ${h.health}.`, 'bad'); }
      /* Medical aid: a rest asked for, or a hero who is down and lies where there is care. */
      if (!h.fallen && h.health > 0) delete h.tended;
      const aid = h.fallen && h.tended ? { per: R.rest.medicalAid.physicianPerRound, coin: 0, by: 'somebody who sits up with them' } : aidHere(t, i);
      if (aid && (h.resting === t.round || h.fallen) && h.health < h.box.health) {
        const can = aid.coin ? coinOf(t, i) >= aid.coin : true;
        if (can) {
          if (aid.coin) pay(t, i, aid.coin);
          h.health = Math.min(h.box.health, h.health + aid.per);
          say(town, t, `${aid.by[0].toUpperCase()}${aid.by.slice(1)} mends ${h.name}: health ${h.health} of ${h.box.health}.`, 'good');
        } else say(town, t, `${h.name} cannot pay for care tonight (${aid.coin}${sym()}).`, 'bad');
      }
      if (h.fallen && h.health * 2 >= h.box.health) { h.fallen = false; delete h.tended; say(town, t, `${h.name} is on their feet again.`, 'good'); }
      if (!h.fallen && h.health <= 0) fall(t, i, gap);
      else if (h.fallen && !aid) gap(i, 'hero-no-aid', `${h.name} is down where there is no medical aid, and Book I has them stay "until healed to half" (Law 14.3.1, 8.6.2), which here is never (R-112).`);
      /* A night's sleep, a camp or a bed: strength back in full, and drink worn off (Law 8.6.1.3, 16.6.1.2). */
      h.strength = h.box.strength;
      if (h.wisdomLost || h.drunk) {
        const back = E.sober({ charisma: h.charisma, wisdom: h.wisdom, wisdomLost: h.wisdomLost }, h.box.charisma);
        Object.assign(h, { charisma: back.charisma, wisdom: back.wisdom, wisdomLost: 0, drunk: false });
      }
      fame(t, i);
    });
  }

  /** At 0 health a hero falls (Law 14.3.1): carried to the nearest settlement, losing everything carried but a dirk. */
  function fall(t, i, gap) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (h.battle && global.Battles) global.Battles.end(t, i, gap, `${h.name} falls in the fight`);
    if ((h.sea || h.port) && global.Voyages) return global.Voyages.fallAboard(t, i, gap);
    if (h.with) { h.at = h.with.from; h.with = null; }
    if (h.road) {
      const r = h.road, back = r.next, ahead = r.order.length - r.next;
      h.at = ahead < back ? r.to : r.from; h.road = null;
    }
    const kept = h.kit.filter((k) => k.id === 'dagger');
    const lost = [...h.kit.filter((k) => k.id !== 'dagger').map((k) => itemOf(k.id).name), h.purse ? `${h.purse}${sym()}` : '', ...Object.entries(h.pack).map(([k, n]) => `${n} ${D.name('commodity', k)}`)].filter(Boolean);
    h.kit = kept; h.purse = 0; h.pack = {}; h.health = 0; h.fallen = true;
    say(town, t, `${h.name} falls, and is carried to ${placeOf(h.at).name}${lost.length ? `, losing ${lost.join(', ')} on the way` : ''}.`, 'bad');
    gap(i, 'hero-satchel', 'A satchel keeps "one named item" when its hero falls (Law 14.3.1); the table names none yet.');
  }

  /** Fame the town's score has earned (score.json fame) is a deed for the hero; levels follow (Law 16.4). */
  function fame(t, i) {
    const s = t.seats[i], h = s.hero, town = s.town;
    const fresh = (town.fameDeeds || 0) - h.fameSeen;
    if (fresh <= 0) return;
    h.fameSeen = town.fameDeeds;
    const before = h.level;
    const { record, milestones } = E.addDeeds({ level: h.level, deeds: h.deeds }, fresh);
    h.level = record.level; h.deeds = record.deeds;
    h.owed.push(...milestones);
    say(town, t, `${h.name} earns ${fresh} deed${fresh === 1 ? '' : 's'} of fame${h.level > before ? ` and rises to level ${h.level}` : ''} (${h.deeds} toward the next).`, 'good');
    for (const m of milestones) say(town, t, `Level ${m} is a milestone: ${h.name} is owed a rise (hero rise <${R.level.milestones.choose.map((x) => x.stat).join('|')}>).`, 'good');
  }

  /* ------------------------------------------------------------ reading it */

  /** The strip, as the card prints it and as the tracks stand: [{ key, label, now, box }]. */
  function strip(h) {
    return [
      { key: 'H', label: 'health', now: h.health, box: h.box.health },
      { key: 'S', label: 'strength', now: h.strength, box: h.box.strength },
      { key: 'B', label: 'burden (kg left)', now: Math.round(burdenLeft(h) * 10) / 10, box: h.box.burden },
      { key: 'C', label: 'charisma', now: h.charisma, box: h.box.charisma },
      { key: 'F', label: 'hunger', now: h.hunger, box: R.upkeep.hunger.limit },
      { key: 'T', label: 'thirst', now: h.thirst, box: R.upkeep.thirst.limit },
      { key: 'P', label: 'pace', now: h.pace, box: h.box.pace },
      { key: 'M', label: 'mana', now: h.mana, box: global.Arcana ? global.Arcana.room({ round: Infinity }, h) : h.box.mana, note: '' },
      { key: 'I', label: 'wisdom', now: h.wisdom, box: h.box.wisdom },
      { key: 'L', label: 'level', now: h.level, box: R.level.to },
    ];
  }

  /** Where the hero is, in words. */
  function whereText(t, i) {
    const s = t.seats[i], h = s.hero;
    if (!h) return '';
    if (h.party && global.Campaigns) return global.Campaigns.whereText(t, i);
    if (h.with) return `riding with the trader to ${placeOf(h.with.to).name}`;
    if (h.road) return `on the road to ${placeOf(h.road.to).name}, ${h.road.order.length - h.road.next} hex${h.road.order.length - h.road.next === 1 ? '' : 'es'} to go`;
    if ((h.sea || h.port) && global.Voyages) return global.Voyages.whereText(t, i);
    return h.at === s.place ? 'at home' : `at ${placeOf(h.at).name}`;
  }

  /** What the character record sheet would hold if the game ended now (Law 16.7.4). */
  const record = (h) => ({ id: h.id, level: h.level, deeds: h.deeds, rises: h.rises.slice() });

  global.Heroes = { gateAt, mazeHome, mazeView, deal, newHero, setForm, drawn, act, legPlan, finds, trodden, tableFor, outcome, dawn, beforeFeeding, night, strip, whereText, record, home, burdenLeft, carried, itemOf, charOf, kitSlots, kitOffer, botKit, kitWorth, kitCap, innAt, priceOfItem, groundHere,
    /* what docs/js/voyage.js plays a ship with: the hero's own dice, the reading of a face, the meeting and the arrival */
    unit, roll, pick, dieFaces, resultOf, discoveryTable, meet, landed, coinOf, pay, kgText,
    /* what docs/js/battle.js fights with: wear, a lair left on the road, running away */
    wearDown, leaveLair, flee, runningAt };
})(typeof window !== 'undefined' ? window : globalThis);
