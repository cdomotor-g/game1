/*
 * game1 battle - a monster met and fought over as many rounds as both sides
 * stay (ADVENTURE.md step 7, GOOD-TO-GREAT 3.4).
 *
 * Step 3 fought one exchange where a leg ended and left whatever stood as a
 * lair. This file is the rest of Book I's battle, played in text:
 *
 *   Law 11.3.1.2  the monster on the encounter board: H, S, P and M set from
 *                 its strip, A printed; its V columns its bounty
 *   Law 11.3.1.3  run by the player to the left of whoever met it
 *   Law 11.3.1.4  every wound it deals puts its bounty up
 *   Law 12.1.3    slay, enslave, befriend - and domesticate, written down
 *   Law 12.1.5    run, only on a running pace greater than its P
 *   Law 12.2.1    one exchange in each round of the game while both sides stay:
 *                 blue against red (Engine.battle, rules.json conflict.battle)
 *   Law 12.2.4    wear on every weapon swung and piece worn
 *   Law 12.2.6    you may withdraw after an exchange; a monster stays (P-87)
 *   P-127         a pirate crew's grapnels, cut: one free swing for them, then away (Law 11.2.10)
 *   Law 12.2.7    what is left waits on its hex, healed when its board is cleared (P-88)
 *   Law 12.3.1    a hero at 0 falls (hero.js fall, at night)
 *   Law 12.4      bounty and mana for whoever slays it
 *   Law 12.1.4    a card's own rule, from the data beside its words (P-92):
 *                 a monster that flees on its die, the first exchange at range
 *
 * A battle is held on the hero (`h.battle`), as plain data, so a table kept
 * and replayed, or sent to the server, carries it. Every move is a hero move
 * through Table.act: `fight` (with `enslave` declared before the dice),
 * `flee`, `befriend`, and `battle` to read where it stands. A round in which
 * the hero makes none of them is a round both sides stayed, so the exchange is
 * fought at nightfall.
 *
 * The monster is the lair record (`t.lairs`), the one list the event cards,
 * the trader and the screen already read: its health and the wounds it has
 * dealt are kept there, so a hero who leaves it leaves it as it stands.
 *
 * What Book I leaves to the player running the monster, or leaves unsaid, the
 * twin does the least it can and writes the gap down (R-157 to R-164).
 *
 * A screen reads a battle through `view` and the plain data each exchange keeps
 * (`h.battle.roll`, the dice and the sum; `h.fought`, how the last one ended):
 * readers and records only, so the screen holds no rule (ADVENTURE.md step 8).
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const R = D.rules;
  const E = global.Engine;
  const H = () => global.Heroes;
  const V = () => global.Voyages;

  const monsterOf = (id) => (id ? D.raw.monsters.monsters.find((m) => m.id === id) || null : null);
  const options = () => D.raw.monsters.encounterOptions;
  const sym = () => R.currency.symbol;
  const VERBS = ['fight', 'flee', 'befriend', 'battle', 'cut'];
  /* The kinds of card rule (monsters.json encounterOptions.cardRules, P-92) a battle plays itself. */
  const PLAYED = ['flees', 'range'];

  const bad = (town, t, text) => { town.log.push({ round: t.round, kind: 'bad', text }); return false; };
  /* The Minotaur, The Hoarwyrm: a name with its own article takes no second one */
  const say = (town, t, text, kind = '') => { town.log.push({ round: t.round, kind, text: text.replace(/\b([Tt]he) The /g, '$1 ').replace(/\b[Aa] The /g, 'The ') }); return true; };

  /** The seat that runs the monster: the player to the left of whoever met it (Law 11.3.1.3). */
  const runner = (t, i) => (i + 1) % t.seats.length;

  /** The lair a battle stands on, if it has one (an event card may have moved it away). */
  const lairOf = (t, b) => (b.lair ? (t.lairs || []).find((l) => l.id === b.lair) || null : null);

  /**
   * The encounter board (Law 11.3.1.2): the monster's tracks set from its strip,
   * as a player sets their own - H, S, P and M; A is printed and does not move.
   * Its V columns are its bounty, its S plus its H times score.monster.per.
   */
  function boardOf(foe) {
    const m = foe.card;
    const sc = D.raw.score.monster;
    return {
      health: foe.health, healthBox: m ? m.health : foe.healthBox ?? null,
      strength: foe.strength, pace: foe.pace ?? null,
      mana: m && m.start ? m.start.mana || 0 : 0,
      armour: foe.armour || 0,
      bounty: m || foe.healthBox ? ((m || foe).strength + (m ? m.health : foe.healthBox)) * sc.per : sc.eventBeastPerStrength * (foe.strength || 0),
      wounds: 0,
    };
  }

  /**
   * A monster the hero stands against (Heroes.meet, after the footrace). The
   * board is dealt, the player to the left takes it, and today's exchange is
   * fought: the meeting is the first round of the battle.
   * `site` is { kind: 'road', route, hex, cave }, { kind: 'sea', atlas: [c, r] }, or
   * { kind: 'maze' }: the Minotaur at home (P-125), who is no lair on any road, or
   * { kind: 'job', job, where }: a beast somebody in town asked your hero to shift (P-129), who is none either.
   */
  function begin(t, i, foe, site, gap) {
    const s = t.seats[i], h = s.hero, town = s.town;
    const board = boardOf(foe);
    /* The monster stands on its hex as a lair from the moment it is met: the one record every reader of the wild already reads. */
    let lair = foe.lair || null;
    if (!lair && foe.card && site.kind !== 'maze' && site.kind !== 'job') {
      lair = site.kind === 'sea' ? V().seaSite(t, i, gap).lair(foe) : H().leaveLair(t, i, foe, { id: site.route }, site.hex);
    }
    if (lair) { lair.health = board.health; lair.battle = i; }
    h.battle = {
      monster: foe.card ? foe.card.id : null, name: foe.name, ...board,
      lair: lair ? lair.id : null, runBy: runner(t, i), site,
      began: t.round, last: null, exchanges: 0, tried: null, ...(foe.shut ? { shut: true } : {}), ...(foe.crew ? { crew: foe.crew, vessel: foe.vessel, boat: h.ship ? h.ship.id : null } : {}),
    };
    const m = foe.card;
    say(town, t, `${h.name} and the ${foe.name} face each other: its board reads H${board.health ?? '-'} S${board.strength} A${board.armour} P${board.pace ?? '-'}, bounty ${board.bounty}, run by ${t.seats[h.battle.runBy].name || `seat ${h.battle.runBy + 1}`} (Law 11.3.1.3).`, 'bad');
    /* Law 12.1.4: "the card is the rule" - read from the data beside its words (P-92, adopted). Its ink and its stones are played here; a rule made for a story (sleep, toll, whirl, song) is played by docs/js/campaign.js. */
    const rule = m && m.specialDoes;
    if (rule && !PLAYED.includes(rule.kind)) gap(i, 'battle-special', `The ${m.name}'s card rule (${rule.kind}) is a story's, played by the campaign; met in free play it is fought as a plain monster.`);
    return exchange(t, i, gap, {});
  }

  /** Which of slay, enslave, befriend and domesticate the card allows (Law 12.1.2). */
  function allows(b, what) {
    const m = monsterOf(b.monster);
    return !!(m && m.options && m.options[what]) && b.site.kind !== 'job';   // a beast shifted for somebody in town (P-129) is driven off or beaten, never taken home
  }

  /**
   * One round of battle (Law 12.2.1): blue against red, the lower loses the
   * difference; weapon and armour take their wear (12.2.4). `enslave`, declared
   * before the dice (12.1.3), turns a win by 2 or more that leaves the monster
   * standing into a thrall.
   */
  function exchange(t, i, gap, opts) {
    const s = t.seats[i], h = s.hero, town = s.town, b = h.battle;
    const m = monsterOf(b.monster), lair = lairOf(t, b);
    if (b.lair && !lair) {
      h.battle = null;
      return say(town, t, `The ${b.name} is gone from the hex; the battle is over.`);
    }
    /* Wrecked by a storm, or carried off, between exchanges: the fight is over and the monster keeps its water. */
    if (b.site.kind === 'sea' && !h.sea) return leave(t, i, `${h.name} is no longer at sea, and the ${b.name} keeps the water`, gap);
    const foe = { card: m, name: b.name, strength: b.strength, armour: b.armour, pace: b.pace, health: b.health };
    /* Law 13.3: a combat spell readied, and a battle potion drunk, come in before the dice (docs/js/arcana.js). */
    const magic = global.Arcana ? global.Arcana.battle(t, i) : null;
    /* A card rule of range (the Laestrygonian's stones, P-92): the first exchanges are thrown, and no item counts. A monster's A is its hide, not gear, and stays (R-165). */
    const rule = m && m.specialDoes, thrown = !!(rule && rule.kind === 'range' && b.exchanges < rule.exchanges);
    const res = E.battle({ rng: () => H().unit(t) }, { strength: h.strength, items: thrown ? [] : h.kit.map((k) => k.id), extraDice: magic ? magic.extraDice : 0 }, { strength: b.strength, armour: b.armour });
    if (thrown) say(town, t, `The ${b.name} throws from the cliff: this exchange is at range, and ${h.name}'s gear does not count (its card).`, 'bad');
    if (thrown) gap(i, 'battle-range-armour', `The ${b.name}'s card says "nobody's gear counts on either side"; a monster's armour is its hide, not gear (Law 11.3.1.2), so the twin keeps its A and drops only the hero's items (R-165).`);
    /* Your back is to them while you hew at their ropes (P-127): your blow lands on nobody. */
    if (opts.cut && res.wounded === 'them') { res.wounded = null; res.damage = 0; }
    const was = res.damage;
    if (magic) magic.after(res, foe);
    /* The roll as plain data, for a screen to show the dice and the sum (docs/js/battlescene.js); no rule reads it. */
    b.roll = { round: t.round, by: opts.night ? 'night' : 'day', enslave: !!opts.enslave, blue: res.blue, red: res.red, yours: res.yours, theirs: res.theirs, wounded: res.wounded, damage: res.damage, turned: was - res.damage, atSea: b.site.kind === 'sea', passenger: !!(h.ship && h.ship.passage), ...(opts.cut ? { cut: true } : {}) };
    for (const card of h.kit.slice()) if (['weapon', 'armour'].includes((H().itemOf(card.id) || {}).class)) H().wearDown(t, i, card);
    b.last = t.round; b.exchanges += 1;
    const sea = b.site.kind === 'sea' ? V().seaSite(t, i, gap) : null;
    const declared = !!opts.enslave;
    const said = `${declared ? `${h.name} means to enslave it. ` : ''}${h.name} ${res.yours} on the blue against the ${b.name}'s ${res.theirs} on the red`;
    if (res.wounded === 'you') {
      /* Law 11.3.1.4: every wound it deals puts its V columns up. */
      b.wounds += 1; b.bounty += D.raw.score.monster.perWound;
      if (sea) { say(town, t, `${said}: the ship takes ${res.damage}.`, 'bad'); sea.wound(res.damage); }
      else { h.health -= res.damage; say(town, t, `${said}: ${h.name} takes ${res.damage}, health ${h.health}.`, 'bad'); }
    } else if (res.wounded === 'them') {
      const standing = b.health === null ? 0 : b.health - res.damage;
      if (declared && res.damage >= options().thrall.beatBy && standing > 0) {
        say(town, t, `${said}: beaten by ${res.damage}, and still standing at ${standing}.`, 'good');
        return enslave(t, i, gap);
      }
      if (declared && res.damage >= options().thrall.beatBy) gap(i, 'battle-enslave-kill', `${h.name} declared an enslaving and won by ${res.damage}, which takes the ${b.name} to 0. Law 12.1.3 enslaves "without taking it to 0" and does not say whether the blow can be held back; the twin lets it land (R-159).`);
      b.health = b.health === null ? null : standing;
      say(town, t, `${said}: the ${b.name} takes ${res.damage}${b.health === null || b.health <= 0 ? ' and falls' : `, ${b.health} left`}.`, 'good');
    } else say(town, t, `${said}: nobody is hurt (Law 12.2.1.3).`);
    if (lair) { lair.health = b.health; lair.wounds = b.wounds; }
    if (res.wounded === 'them' && (b.health === null || b.health <= 0)) return slay(t, i);
    /* A card rule of fleeing (the Great Squid's ink, P-92): after an exchange it loses, its die; on the mark it is gone and the battle ends with no spoils. */
    if (res.wounded === 'them' && rule && rule.kind === 'flees') {
      const die = H().roll(t, Number(String(rule.die).replace(/\D/g, '')) || 6);
      if (die >= rule.atLeast) return inked(t, i, die, rule);
      say(town, t, `The ${b.name} rolls ${die} on its ${rule.die}, short of ${rule.atLeast}, and stays.`);
    }
    /* Wrecked under the hero (the hull walked to 0), or the hero at nothing: the battle is over, and the monster waits where it stands (Law 12.2.7). */
    if (b.site.kind === 'sea' && !h.sea) return leave(t, i, `${h.name} is carried off the sea, and the ${b.name} keeps the water`, gap, 'wrecked');
    if (h.health <= 0) return leave(t, i, `${h.name} is down, and the ${b.name} is left standing ${stands(b)}`, gap, 'down');
    /* Law 12.2.6 (P-87, adopted): a monster stays until it is slain, enslaved or befriended, or the party leaves it; its runner only rolls its dice. */
    return true;
  }

  /**
   * How the last battle ended, kept on the hero as plain data for a screen to show
   * once the board is cleared (docs/js/battlescene.js). No rule reads it.
   */
  function ended(t, i, how) {
    const h = t.seats[i].hero, b = h.battle;
    h.fought = { monster: b.monster, name: b.name, how, round: t.round, exchanges: b.exchanges, bounty: b.bounty, wounds: b.wounds, health: b.health, healthBox: b.healthBox, roll: b.roll || null, site: b.site.kind, ...(b.crew ? { crew: b.crew, vessel: b.vessel, began: b.began, boat: b.boat } : {}) };
  }

  const inMaze = (b) => b.site.kind === 'maze';
  const onJob = (b) => b.site.kind === 'job';
  /** A line of the round chamber's (data/labyrinth.json minotaur.words). */
  const mazeWord = (key, h) => D.raw.labyrinth.minotaur.words[key].replace('{hero}', h.name);
  const stands = (b) => (inMaze(b) ? 'in the round chamber' : onJob(b) ? b.site.where : b.shut ? 'in its cave' : 'on its hex');
  /** The battle ends with the monster on its hex: a lair, back at its full H once its board is cleared (Law 12.2.7, P-88 adopted). */
  function leave(t, i, text, gap, how = 'left') {
    const s = t.seats[i], h = s.hero, b = h.battle, lair = lairOf(t, b);
    if (lair) { lair.health = fullHealth(b); lair.wounds = 0; delete lair.battle; }
    /* one a quest shuts in a cave (P-122) goes back into the dark, whole again, and is no lair on the road */
    if (lair && lair.shut) t.lairs = t.lairs.filter((x) => x !== lair);
    /* and a hero it brought down is tended where they are carried, or no card that sends one in there could be tried twice (R-112) */
    if ((b.shut || inMaze(b) || onJob(b)) && h.health <= 0) h.tended = true;
    ended(t, i, how);
    h.battle = null;
    if (inMaze(b) && how === 'fled') say(s.town, t, mazeWord('run', h), 'bad');
    /* pirates (P-07, docs/js/pirates.js) are a crew and not a beast: they lie on no hex, and are gone when the fight is */
    say(s.town, t, `${text}${b.crew ? '' : b.health !== null ? `; its board is cleared and it heals to ${fullHealth(b)}` : ''}.`, 'bad');
    return true;
  }

  /** Gone in a cloud of ink (a card rule of fleeing, P-92): off its hex, the battle over, no bounty and no mana. */
  function inked(t, i, die, rule) {
    const s = t.seats[i], h = s.hero, b = h.battle;
    if (b.lair) t.lairs = (t.lairs || []).filter((x) => x.id !== b.lair);
    ended(t, i, 'gone');
    h.battle = null;
    return say(s.town, t, `The ${b.name} rolls ${die} on its ${rule.die}: it is gone${rule.spoils === false ? ', and the battle ends with no spoils' : ''} (its card).`, 'bad');
  }

  /** A monster's full H, off its card: what a lair goes back to when its board is cleared (Law 12.2.7). */
  function fullHealth(b) {
    const m = b.monster ? D.raw.monsters.monsters.find((x) => x.id === b.monster) : null;
    return m ? m.health : b.health;
  }

  /** Law 12.4: bounty onto the slayer's V columns, then mana: the lesser of its Y and the purple die. */
  function slay(t, i) {
    const s = t.seats[i], h = s.hero, town = s.town, b = h.battle, m = monsterOf(b.monster);
    /* where it fell, for a quest that names a road or a place (docs/js/quests.js) */
    const fell = (b.lair && ((t.lairs || []).find((x) => x.id === b.lair) || {}).route) || (h.road && h.road.route) || null;
    if (b.lair) t.lairs = (t.lairs || []).filter((x) => x.id !== b.lair);
    ended(t, i, 'slain');
    /* There is one Minotaur (P-125): slain, he is gone for the rest of the game, and the table remembers by whom. */
    if (t.minotaur && m && m.id === D.raw.labyrinth.minotaur.monster) t.minotaurSlain = { seat: i, by: h.name, round: t.round };
    if (inMaze(b)) say(town, t, mazeWord('win', h), 'good');
    if (global.Quests) global.Quests.slain(t, i, b.monster, fell);
    h.battle = null;
    if (onJob(b) && global.Townsfolk) global.Townsfolk.slain(t, i, b);
    E.addPoints(town, b.bounty, 'renown', `the ${b.name.replace(/^The /, '')} ${b.crew ? 'beaten' : 'slain'} by ${h.name}`);
    let mana = '';
    if (m) {
      /* One kind of mana, whatever the monster's element (Law 13.1.1.3); what will not fit on the M track blows away tonight (13.1.1.2). */
      const got = E.manaFrom({ rng: () => H().unit(t) }, m), Ar = global.Arcana;
      if (Ar) Ar.gain(t, h, got); else h.mana = Math.min(h.box.mana, h.mana + got);
      const top = Ar ? Ar.room(t, h) : h.box.mana;
      mana = got ? `; ${got} mana${h.mana > top ? `, and only ${top} can be held: the rest blows away tonight` : ''}` : '';
    }
    return say(town, t, `${h.name} ${b.crew ? 'beats' : 'slays'} the ${b.name}: ${b.bounty} renown${mana}.`, 'good');
  }

  /**
   * Law 12.1.3, Enslave: beaten by 2 or more without being taken to 0. It goes
   * home with the hero to work as a d4 worker, eats 1 food a round and adds 1
   * unrest while it lives there (monsters.json encounterOptions.thrall).
   */
  function enslave(t, i, gap) {
    const s = t.seats[i], h = s.hero, town = s.town, b = h.battle, m = monsterOf(b.monster), th = options().thrall;
    if (b.lair) t.lairs = (t.lairs || []).filter((x) => x.id !== b.lair);
    ended(t, i, 'enslaved');
    h.battle = null;
    /* The card's enslaved rule as data (P-92): a worker on its own die and its own food. */
    const own = m.enslavedDoes && m.enslavedDoes.kind === 'worker' ? m.enslavedDoes : null;
    const die = own ? own.die : th.die, food = own ? own.foodPerRound : th.foodPerRound;
    E.takeThrall(town, { monster: m.id, name: m.name, die, food, unrest: th.unrest, ...(own ? { at: own.at.slice() } : {}) });
    say(town, t, `The ${m.name} is enslaved and goes to ${(D.raw.places.places.find((p) => p.id === s.place) || { name: s.place }).name}: a ${die} worker that eats ${food} food a round, and ${th.unrest} unrest while it lives there. No mana.`, 'good');
    if (own) gap(i, 'battle-thrall-sites', `The ${m.name} works "at any ${own.at.join(', ')} site" (its card); the town's thralls roll into one pool of hours, so the twin cannot keep its hours to those sites (R-166).`);
    else if (m.enslavedDoes) gap(i, 'battle-thrall-card', `The ${m.name}'s enslaved rule (${m.enslavedDoes.kind}) is data now (P-92), and the town has no furnace to hand it: it works as the plain ${th.die} worker (R-166).`);
    gap(i, 'battle-thrall-walk', `Book I sends an enslaved monster to "one of your towns" (Law 12.1.3) and does not say how it gets there; the twin has it there at once, the way a befriended one guards at once (R-160).`);
    return true;
  }

  /** The hero's running pace where the battle stands (Law 12.1.5.1). */
  function runningPace(t, i, gap) {
    const h = t.seats[i].hero, b = h.battle;
    if (b.site.kind === 'sea') { const sea = V().seaSite(t, i, gap); return E.runningPace(sea.pace, sea.cost); }
    if (inMaze(b) || onJob(b)) return E.runningPace(h.box.pace, 1);   // a level floor
    /* `warned` is what a dog of their own added when it barked (docs/js/pet.js, P-124) */
    return H().runningAt(t, i, b.site.route, b.site.hex) + (b.site.warned || 0);
  }

  /**
   * "hero cut" (P-127, Law 11.2.10): the way out of a fight with a crew whose
   * grapnels hold the ship. They get a free swing at a hero who is busy with the
   * ropes, day's exchange or no; whoever is still afloat after it is away. A ship
   * that outruns theirs is away at once.
   */
  function cut(t, i, gap) {
    const h = t.seats[i].hero, Pi = global.Pirates, free = Pi.outruns(runningPace(t, i, gap));
    for (let n = free ? 0 : D.raw.pirates.cut.freeExchanges; n > 0 && h.battle; n--) {
      say(t.seats[i].town, t, Pi.word('swing', { hero: h.name }), 'bad');
      exchange(t, i, gap, { cut: true });
    }
    if (!h.battle) return true;
    return leave(t, i, Pi.loosed(t, i, free).replace(/\.$/, ''), gap, 'cut');
  }

  /** "hero flee": withdraw the way you came, if your running pace beats its P (Law 12.1.5, 12.2.6). */
  function flee(t, i, gap) {
    const s = t.seats[i], h = s.hero, town = s.town, b = h.battle;
    const running = runningPace(t, i, gap);
    if (!E.canFlee(running, { pace: b.pace ?? 0 })) return bad(town, t, `${h.name} runs at ${running}, no faster than the ${b.name}'s ${b.pace ?? 0}, and may not run (Law 12.1.5.1).`);
    const site = b.site;
    leave(t, i, `${h.name} runs at ${running} against its ${b.pace ?? 0} and gets away${b.crew ? '' : `; the ${b.name} stays ${b.shut || inMaze(b) || onJob(b) ? stands(b) : 'on its hex, a lair'}`}`, gap, 'fled');
    if (site.kind === 'sea') V().seaSite(t, i, gap).flee();
    else if (!site.cave && site.kind !== 'maze' && site.kind !== 'job') H().flee(t, i);
    return true;
  }

  /** The gift a card names, as data (monsters.json giftTakes): the first way of giving it the hero can pay from what they carry. */
  function giftFrom(t, i, m) {
    const h = t.seats[i].hero;
    const held = { ...h.pack };
    if (h.ship && h.battle && h.battle.site.kind === 'sea') for (const [k, q] of Object.entries(h.ship.hold)) held[k] = (held[k] || 0) + q;
    for (const way of m.giftTakes || []) {
      const take = [];
      let ok = true;
      for (const g of way) {
        const ids = g.commodity ? [g.commodity] : D.commodities.filter((c) => c.category === g.category).map((c) => c.id);
        const id = ids.find((x) => (held[x] || 0) >= g.qty);
        if (!id) { ok = false; break; }
        take.push({ id, qty: g.qty });
        held[id] -= g.qty;
      }
      if (ok) return take;
    }
    return null;
  }

  /** Take the gift out of the pack, and from the hold at sea. */
  function spend(t, i, take) {
    const h = t.seats[i].hero;
    for (const { id, qty } of take) {
      let left = qty;
      const fromPack = Math.min(left, h.pack[id] || 0);
      h.pack[id] = (h.pack[id] || 0) - fromPack; if (!h.pack[id]) delete h.pack[id];
      left -= fromPack;
      if (left && h.ship) { h.ship.hold[id] -= left; if (!h.ship.hold[id]) delete h.ship.hold[id]; }
    }
  }

  /**
   * "hero befriend" (Law 12.1.3): give the gift its card names, then a d6 and the
   * hero's Charisma against rules.json charisma.befriend.threshold. Befriended,
   * it guards its hex for the hero's seat. Once a round.
   */
  function befriend(t, i, gap) {
    const s = t.seats[i], h = s.hero, town = s.town, b = h.battle, m = monsterOf(b.monster);
    if (!allows(b, 'befriend')) return bad(town, t, `The ${b.name}'s card does not allow befriending (Law 12.1.2).`);
    if (b.tried === t.round) return bad(town, t, `${h.name} has made the ${b.name} an offer today already.`);
    if (!m.giftTakes) return bad(town, t, `The ${b.name}'s gift is not written as data, and the twin cannot read the card's words.`);
    const take = giftFrom(t, i, m);
    if (!take) return bad(town, t, `${h.name} has nothing to give the ${b.name}: its card asks ${m.gift} (Law 12.1.3).`);
    b.tried = t.round;
    spend(t, i, take);
    const die = H().roll(t, 6), total = die + h.charisma, need = R.charisma.befriend.threshold;
    const gift = take.map((x) => `${x.qty} ${D.name('commodity', x.id)}`).join(' and ');
    if (total < need) {
      say(town, t, `${h.name} gives the ${b.name} ${gift} and rolls ${die} + Charisma ${h.charisma} = ${total}, short of ${need}: the gift is taken and the fight goes on.`, 'bad');
      gap(i, 'battle-befriend-fails', `Book I does not say what an offer that fails costs (Law 12.1.3): the twin has the gift taken, and the round's exchange still fought at nightfall if no blow is struck by day (R-161).`);
      return true;
    }
    const lair = lairOf(t, b);
    if (lair) { lair.friend = i; lair.by = h.name; lair.health = fullHealth(b); lair.wounds = 0; delete lair.battle; }
    ended(t, i, 'befriended');
    h.battle = null;
    say(town, t, `${h.name} gives the ${b.name} ${gift} and rolls ${die} + Charisma ${h.charisma} = ${total}: befriended. It guards its hex for ${s.name || h.name}. No mana.`, 'good');
    if (m.befriendedDoes) gap(i, 'battle-friend-card', `The ${m.name}'s befriended rule (${m.befriendedDoes.kind}) is data now (P-92); the twin keeps the friend on its hex and does not play the ${m.befriendedDoes.kind} yet (R-166).`);
    gap(i, 'battle-friend-food', `A befriended monster "leaves the first round you cannot feed it" (Law 12.1.3), and Book I does not say how much it eats or from where; the twin does not feed it, and it stays (R-160).`);
    if (allows(b, 'domesticate')) gap(i, 'battle-domesticate', `The ${b.name} may now be domesticated: "two rounds in a row with it at a pasture" (Law 12.1.3), and Book I does not say how a guard on a hex of the road is brought to one; the twin leaves it guarding (R-160).`);
    return true;
  }

  /** "hero battle": where the battle stands. */
  function show(t, i) {
    const s = t.seats[i], h = s.hero, b = h.battle;
    const can = ['fight', allows(b, 'enslave') ? 'fight enslave' : '', allows(b, 'befriend') ? 'befriend' : '', b.crew ? 'cut' : 'flee (if faster)'].filter(Boolean);
    return say(s.town, t, `${h.name} against the ${b.name}: H${b.health ?? '-'} S${b.strength} A${b.armour} P${b.pace ?? '-'}, bounty ${b.bounty}, ${b.exchanges} exchange${b.exchanges === 1 ? '' : 's'} since round ${b.began}. Moves: ${can.join(', ')}.`);
  }

  /**
   * Offered every hero move first (Heroes.act). A hero in a battle may fight,
   * flee, befriend, read the battle, and do what can be done in the middle of
   * one (cast and drink are offered before this, take a rise, drop a card,
   * change the standing answer); nothing else. Returns undefined for a move it
   * does not play.
   */
  function act(t, i, a, gap) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (!h.battle) return VERBS.includes(a.do) ? bad(town, t, `${h.name} is not in a battle.`) : undefined;
    switch (a.do) {
      case 'fight':
        if (h.battle.last === t.round) return bad(town, t, `${h.name} and the ${h.battle.name} have had this round's exchange (Law 12.2.1).`);
        if (a.enslave && !allows(h.battle, 'enslave')) return bad(town, t, `The ${h.battle.name}'s card does not allow enslaving (Law 12.1.2).`);
        return exchange(t, i, gap, { enslave: !!a.enslave });
      case 'cut': if (!h.battle.crew) return bad(town, t, `The ${h.battle.name} holds nobody by a rope.`); return cut(t, i, gap);
      case 'flee': return h.battle.crew ? cut(t, i, gap) : flee(t, i, gap);
      case 'befriend': return befriend(t, i, gap);
      case 'battle': return show(t, i);
      case 'answer': case 'rise': case 'drop': return undefined;
      default: return bad(town, t, `${h.name} is in a battle with the ${h.battle.name}. Moves: ${h.battle.crew ? 'fight, cut' : 'fight (enslave), flee, befriend'}, battle; cast and quaff too.`);
    }
  }

  /** Nightfall: a battle in which neither side withdrew and no blow was struck by day has its exchange now (Law 12.2.1). */
  function night(t, gap) {
    t.seats.forEach((s, i) => {
      const h = s.hero;
      if (!h || !h.battle || h.fallen || h.battle.last === t.round) return;
      say(s.town, t, `Neither ${h.name} nor the ${h.battle.name} withdraws, and they fight as the light goes.`, 'bad');
      exchange(t, i, gap, { night: true });
    });
  }

  /** A battle broken off from outside it - the hero falls, or is carried away: the monster waits where it stands. */
  function end(t, i, gap, why) {
    const h = t.seats[i].hero;
    if (!h || !h.battle) return false;
    return leave(t, i, `${why}, and the ${h.battle.name} is left ${stands(h.battle)}`, gap);
  }

  /**
   * Where a battle stands, as a screen shows it (docs/js/battlescene.js): the
   * board, the card, the last roll, and which moves the rules allow now, with the
   * reason for any that they do not. A reader only: it changes nothing, and the
   * moves themselves are still Table.act's to allow or refuse.
   */
  function view(t, i) {
    const s = t.seats[i], h = s && s.hero;
    if (!h || !h.battle) return null;
    const b = h.battle, m = monsterOf(b.monster), quiet = () => {};
    const running = b.site.kind === 'sea' && !h.sea ? 0 : runningPace(t, i, quiet), pace = b.pace ?? 0;
    const fought = b.last === t.round, offered = b.tried === t.round;
    const gift = m && m.giftTakes ? giftFrom(t, i, m) : null;
    const runBy = t.seats[b.runBy];
    const why = {
      fight: h.fallen ? 'Your hero is down.' : fought ? 'This round\'s exchange has been fought (Law 12.2.1).' : '',
      enslave: !allows(b, 'enslave') ? 'The card does not allow enslaving (Law 12.1.2).' : fought ? 'This round\'s exchange has been fought (Law 12.2.1).' : '',
      flee: b.crew || E.canFlee(running, { pace }) ? '' : `You run at ${running}, no faster than its ${pace}: equal is not greater (Law 12.1.5.1).`,
      befriend: !allows(b, 'befriend') ? 'The card does not allow befriending (Law 12.1.2).' : !m.giftTakes ? 'Its gift is not written as data yet (R-162).' : offered ? 'One offer a round.' : !gift ? `You do not carry its gift: ${m.gift}.` : '',
    };
    return {
      board: { health: b.health, healthBox: b.healthBox, strength: b.strength, armour: b.armour, pace: b.pace, mana: b.mana, bounty: b.bounty, wounds: b.wounds },
      monster: m ? { id: m.id, name: m.name, cardCode: m.cardCode, element: m.element, plate: `monster-${m.id}`, gift: m.gift || '', special: m.special || '', unique: !!m.unique } : { id: null, name: b.name, plate: b.crew ? 'event-piracy' : null },
      name: b.name, runBy: runBy ? (runBy.name || `seat ${b.runBy + 1}`) : '', began: b.began, exchanges: b.exchanges, roll: b.roll || null, site: b.site.kind, ...(b.crew ? { crew: b.crew, vessel: b.vessel, ropes: { free: global.Pirates.outruns(running) } } : {}),
      running, fought, offered,
      gift: gift ? gift.map((x) => ({ id: x.id, qty: x.qty, name: D.name('commodity', x.id) })) : null,
      befriendNeed: R.charisma.befriend.threshold, beatBy: options().thrall.beatBy,
      can: { fight: !why.fight, enslave: !why.fight && !why.enslave, flee: !why.flee, befriend: !why.befriend },
      why,
    };
  }

  global.Battles = { begin, act, night, end, boardOf, runner, view };
})(typeof window !== 'undefined' ? window : globalThis);
