/*
 * game1 arcana - mana held, spells cast and potions brewed and drunk,
 * played (Law 13, Mana, talismans, spells and potions).
 *
 * docs/js/magic.js is what a spell LOOKS and SOUNDS like; this file is what it
 * DOES. A hero holds one kind of mana, as many as the card's own M and every
 * talisman in its kit slots hold together (Law 13.1); any mana casts any spell,
 * a spell of the hero's own element or cast on its element's home ground costs
 * less (arcana.json mana.affinity), one spell a character a round; a
 * potion is brewed at an alchemist (Engine.brew), waits in the town's items
 * until it is drunk, and is drunk once.
 *
 * What a spell or a potion does is its `play` block (data/arcana.json spells,
 * data/items.json potions): a verb this file knows and the numbers the card
 * prints. Nothing here names one spell or one potion, and no number in it is a
 * rule - every one is read off the play block, the card or rules.json.
 *
 * Where the twin plays the thing the card falls on (a battle, a leg, a labour
 * roll, a sickness card, a sale) the spell or potion changes it. Where the card
 * names something the twin does not have yet (an airship's wind roll, a survey,
 * a barrel count) the move is refused with the reason, nothing is spent, and the
 * table writes the gap down for the review. Where Book I's timing cannot be met
 * because the twin plays a whole leg or a whole morning as one move, the spell
 * is READIED: Mist Veil, and the combat spells, are paid for at the moment the
 * roll or the battle comes, which is the moment the card asks for.
 *
 * Moves (docs/js/hero.js hands them here):
 *   hero cast {spell, on}    on: a seat (another hero), or what the spell falls on - furnace, tool, building, ship, illness, or a family of goods
 *   hero quaff {id, on}      drink a potion from a kit slot, or from the town's items when the hero is home
 *   hero take {id}           at home: a potion from the town's items into a kit slot
 * and the table's own (docs/js/table.js):
 *   brew {id}                brew a potion (Engine.brew)
 *   potion {id, on}          the town drinks a potion from its items - a worker's potion needs no hero
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const R = D.rules;
  const E = global.Engine;
  const H = () => global.Heroes;
  const TE = () => global.TableEvents;

  const arcana = () => D.raw.arcana;
  const spellOf = (id) => (arcana().spells || []).find((s) => s.id === id) || null;
  const itemOf = (id) => (D.raw.items.items || []).find((x) => x.id === id) || null;
  const potionOf = (id) => { const it = itemOf(id); return it && it.class === 'potion' ? it : null; };
  const elements = () => (arcana().elements || []).map((e) => e.id);
  const elName = (id) => ((arcana().elements || []).find((e) => e.id === id) || { name: id }).name.toLowerCase();
  const ceiling = () => D.raw.components.board.track.to;
  const brewBonus = () => ((arcana().brewing || {}).specialistRounds) || 0;

  const say = (town, t, text, kind = '') => { town.log.push({ round: t.round, kind, text }); return true; };
  const bad = (town, t, text) => { town.log.push({ round: t.round, kind: 'bad', text }); return false; };

  /* ------------------------------------------------------------ mana: one kind */

  /** The hero's mana, made sure of. One kind (19 Dec 2026): a game saved when mana had four kinds is summed into one the first time it is read. */
  function pool(h) {
    if (h.manaBy) { h.mana = Object.values(h.manaBy).reduce((n, v) => n + v, 0); delete h.manaBy; }
    if (!Number.isFinite(h.mana)) h.mana = 0;
    return h.mana;
  }
  const held = (h) => pool(h);

  /** What the M track can climb to: the card's own M and every talisman in a kit slot (Law 13.1.1.2), and a Ley Tincture while it lasts. */
  function room(t, h, withTincture = true) {
    const talismans = (h.kit || []).reduce((n, k) => n + ((itemOf(k.id) || {}).manaCapacity || 0), 0);
    const tinct = withTincture && h.tincture && h.tincture.until >= t.round ? h.tincture.n : 0;
    return Math.min(ceiling(), (h.box.mana || 0) + talismans + tinct);
  }

  /** Mana gained (a monster slain, a hoard). It is all held for the round; what will not fit blows away tonight (Law 13.1.1.2). `gain(t, h, n)`; an old caller's `gain(t, h, element, n)` still works, the element ignored. */
  function gain(t, h, a, b) {
    const n = typeof a === 'number' ? a : b;
    if (!n) return 0;
    h.mana = pool(h) + n;
    return n;
  }

  /** The element a hero is born to (characters.json manaElement): a trait, never a kind of mana. A spell of it costs them less (mana.affinity.own). */
  function elementOf(h) {
    if (h.element) return h.element;
    const c = (D.raw.characters.characters || []).find((x) => x.id === h.id);
    return (c && c.manaElement) || null;
  }

  /** Dawn: every hero who has not fallen gains mana (arcana.json mana.dawn, P-84). It is held for the round like any mana gained. */
  function dawn(t) {
    const n = ((arcana().mana || {}).dawn || {}).n || 0;
    if (!n) return;
    t.seats.forEach((s) => {
      const h = s.hero;
      if (!h || h.fallen || s.quiet) return;
      gain(t, h, n);
      const top = room(t, h);
      say(s.town, t, `Dawn: ${h.name} gains ${n} mana (M ${h.mana} of ${top})${h.mana > top ? ' - spend it today, or it blows away tonight' : ''}.`);
    });
  }

  /** Tonight: mana past the top of the track blows away; a Ley Tincture spent with mana still in it bites. */
  function night(t, i) {
    const s = t.seats[i], h = s.hero, town = s.town;
    if (!h) return;
    pool(h);
    const tin = h.tincture && h.tincture.until === t.round ? h.tincture : null;
    const top = room(t, h, !!(h.tincture && h.tincture.until > t.round));
    let over = held(h) - top;
    if (over > 0) {
      h.mana -= over;
      say(town, t, `Mana with nowhere to hold it blows away: ${over} (M ${h.mana} of ${top}).`, 'bad');
      if (tin && tin.damage) { h.health -= tin.damage; say(town, t, `The Ley Tincture wears off with mana still in it: ${h.name} takes ${tin.damage}, health ${h.health}.`, 'bad'); }
    }
    if (h.tincture && h.tincture.until <= t.round) h.tincture = null;
  }

  /* ------------------------------------------------------------ where things are */

  /** Two heroes within `ring` hexes of each other: the same place, or the same road hexes apart, or one at a place and the other that close on a road out of it. */
  function near(t, i, j, ring) {
    const a = t.seats[i].hero, b = t.seats[j] && t.seats[j].hero;
    if (!a || !b) return false;
    if (a.sea || b.sea) return !!(a.sea && b.sea && Math.abs(a.sea.at[0] - b.sea.at[0]) <= ring && Math.abs(a.sea.at[1] - b.sea.at[1]) <= ring);
    if (!a.road && !b.road) return a.at === b.at;
    const off = (h, place) => { const r = h.road, rt = D.raw.places.routes.find((x) => x.id === r.route); const n = rt.ground.length; return rt.between[0] === place ? r.hex + 1 : n - r.hex; };
    if (a.road && b.road) return a.road.route === b.road.route && Math.abs(a.road.hex - b.road.hex) <= ring;
    const [onRoad, atPlace] = a.road ? [a, b] : [b, a];
    const rt = D.raw.places.routes.find((x) => x.id === onRoad.road.route);
    return rt.between.includes(atPlace.at) && off(onRoad, atPlace.at) <= ring;
  }

  /** The Atlas hex a hero stands in (docs/js/voyage.js reads places off their true latitude and longitude): at sea, in a port, on a road (the place they set out from), riding with the trader, or at a place. */
  function atlasHexOfHero(t, h) {
    const V = global.Voyages;
    if (!V || !h) return null;
    if (h.sea && h.sea.at) return { col: h.sea.at[0], row: h.sea.at[1] };
    if (h.port) { const p = V.portOf(h.port); if (p) return { col: p.col, row: p.row }; }
    const place = h.with ? h.with.from : h.road ? h.road.from : h.at;
    return place ? V.hexOfPlace(place) : null;
  }
  /** Where Farspeak goes: seat j's hero, or seat j's town if it has none; your own town when j is you. */
  function atlasHexOfSeat(t, i, j) {
    const V = global.Voyages, s = t.seats[j];
    if (!V || !s) return null;
    if (j !== i && s.hero) return atlasHexOfHero(t, s.hero);
    return s.place ? V.hexOfPlace(s.place) : null;
  }
  /** Atlas hexes between two hexes: the shortest way over the board, wrapping east to west (docs/js/atlas.js neighbours). */
  function atlasHexes(a, b) {
    const at = global.Voyages && global.Voyages.atlas();
    if (!at || !a || !b) return 0;
    if (a.col === b.col && a.row === b.row) return 0;
    const seen = new Set([a.col + ',' + a.row]);
    let front = [a], d = 0;
    while (front.length) {
      d++;
      const next = [];
      for (const p of front) for (const q of at.A.neighbours(p.col, p.row)) {
        const k = q.col + ',' + q.row;
        if (seen.has(k)) continue;
        if (q.col === b.col && q.row === b.row) return d;
        seen.add(k); next.push(q);
      }
      front = next;
    }
    return 0;
  }
  /** The terrain under a hero right now (docs/js/hero.js groundHere): a road's hex, the sea, the party's ground. At a settlement the twin knows no terrain, so no home-ground discount there yet. */
  function terrainUnder(t, h) {
    const Hs = H();
    if (!h || !Hs || !Hs.groundHere) return null;
    const g = Hs.groundHere(h, t);
    return (g && g.terrain) || null;
  }
  /** Is the hero on its element's home ground (arcana.json elements[].home)? */
  function onHome(t, h, element) {
    const el = (arcana().elements || []).find((e) => e.id === element);
    const ter = terrainUnder(t, h);
    return !!(el && ter && (el.home || []).includes(ter));
  }
  /**
   * What a spell costs (Law 13.3): its own cost; more for every so many Atlas hexes to seat j (P-114, a part counting as whole);
   * then `own` less if it is of the caster's own element and `home` less on its element's home ground, never below `floor` (mana.affinity, 19 Dec 2026).
   */
  function costTo(t, i, card, j) {
    const h = t.seats[i] && t.seats[i].hero;
    const far = card && card.play && card.play.distance;
    let hexes = 0, extra = 0;
    if (far && Number.isInteger(j) && t.seats[j]) {
      hexes = atlasHexes(atlasHexOfHero(t, h), atlasHexOfSeat(t, i, j));
      extra = Math.ceil(hexes / far.hexes) * far.mana;
    }
    const aff = (arcana().mana || {}).affinity || {};
    const own = !!(h && card.element && elementOf(h) === card.element);
    const home = !!(h && card.element && onHome(t, h, card.element));
    const off = (own ? aff.own || 0 : 0) + (home ? aff.home || 0 : 0);
    const whole = card.cost + extra;
    const cost = off ? Math.max(Math.min(aff.floor || 1, whole), whole - off) : whole;
    return { cost, hexes, extra, own, home, off: whole - cost };
  }

  /** Can i see j? The same road, or j on a road out of the place i stands at, or a ship within a hex at sea (Law 13.3, Stormcall: "you can see" - R-147). */
  function sees(t, i, j) {
    const a = t.seats[i].hero, b = t.seats[j] && t.seats[j].hero;
    if (!a || !b) return false;
    if (a.sea || b.sea) return near(t, i, j, 1);
    if (a.road && b.road) return a.road.route === b.road.route;
    if (!a.road && b.road) return D.raw.places.routes.find((x) => x.id === b.road.route).between.includes(a.at);
    if (a.road && !b.road) return D.raw.places.routes.find((x) => x.id === a.road.route).between.includes(b.at);
    return a.at === b.at;
  }

  /** The hero a spell of reach `one` falls on: `on` a seat in reach, or the caster. */
  function heroOn(t, i, on, ring = 0) {
    if (on === undefined || on === null || on === '' || on === 'self' || Number(on) === i) return i;
    const j = Number(on);
    if (!Number.isInteger(j) || !t.seats[j] || !t.seats[j].hero) return null;
    return near(t, i, j, ring) ? j : null;
  }

  const atHome = (t, i) => H().home(t, i);
  /** The town a hero stands in: their own at home, or a player's town at the place they stand. */
  function townHere(t, i) {
    const h = t.seats[i].hero;
    if (!h || atHome(t, i)) return t.seats[i].town;
    if (h.road || h.sea) return null;
    const s = t.seats.find((x) => x.place === h.at);
    return s ? s.town : null;
  }

  /* ------------------------------------------------------------ what a spell or a potion does */

  /*
   * One verb a play block may name, each given { t, i, s, h, town, a, play, card, kind, rounds, gap }
   * and returning true (done), a string (why not - nothing is spent), or
   * 'ready' (a spell that waits for the roll or the battle it is for).
   * `rounds` is how many rounds the thing lasts: the card's, and for a potion a
   * specialist brewed, one more (arcana.json brewing).
   */
  const DO = {
    light(c) {
      const { t, h, town, a, play } = c;
      if (play.or && (a.on === play.or || a.on === 'furnace')) {
        if (!atHome(t, c.i)) return `the fire is lit in your own town; ${h.name} is not home`;
        town.kindled = t.round;
        return say(town, t, `${c.card.name}: the next fuelled batch in the town runs without its fuel today.`, 'good');
      }
      h.light = { until: play.until === 'dawn' ? t.round : t.round + c.rounds - 1, by: c.card.name };
      return say(town, t, `${c.card.name}: ${h.name} goes lit ${play.until === 'dawn' ? 'until dawn' : c.rounds > 1 ? `for ${c.rounds} rounds` : 'this round'}, as if carrying a lantern - a cave can be entered without a torch.`, 'good');
    },
    'battle-dice'(c) { return boon(c, { dice: c.play.n }, `${c.play.n} more battle dice`); },
    'battle-ignore'(c) { return boon(c, c.play.all ? { all: true } : { ignore: c.play.n }, c.play.all ? 'every hit ignored' : `${c.play.n} of the hits ignored`); },
    'battle-ward'(c) { return boon(c, { element: c.play.element }, `every hit from a ${elName(c.play.element)} monster ignored`); },
    'battle-halve'(c) { return boon(c, { halveFrom: c.play.from }, `the hits of a monster of strength ${c.play.from} or more halved`); },
    mend(c) {
      const { t, i, h, a, play } = c;
      const home = atHome(t, i), town = c.s.town;
      const want = a.on;
      if ((want === 'ship' || (!want && h.sea)) && h.ship) {
        if (h.ship.hull >= h.ship.hullBox) return `${h.ship.name}'s hull is whole`;
        h.ship.hull = Math.min(h.ship.hullBox, h.ship.hull + play.vehicle);
        return say(town, t, `${c.card.name}: ${h.ship.name}'s hull ${h.ship.hull} of ${h.ship.hullBox}.`, 'good');
      }
      const site = home && (town.sites || []).find((x) => x.repair && x.points < x.need);
      if ((want === 'building' || !want) && site) {
        site.points = Math.min(site.need, site.points + play.building);
        return say(town, t, `${c.card.name}: the damaged ${D.name('building', site.id)} mends ${play.building} - ${site.points}/${site.need}.`, 'good');
      }
      if (want === 'building') return home ? 'no building in the town is damaged' : `${h.name} must be home to mend a building of the town`;
      const tool = home && (town.tools || []).filter((x) => x.wear > 0).sort((x, y) => y.wear - x.wear)[0];
      if ((want === 'tool' || !want) && tool) {
        tool.wear = Math.max(0, tool.wear - play.tool);
        return say(town, t, `${c.card.name}: the ${D.name('tool', tool.id)} has ${tool.max - tool.wear} of ${tool.max} wear left in it.`, 'good');
      }
      const kit = (h.kit || []).filter((k) => k.wear !== null && k.wear !== undefined && k.wear < (itemOf(k.id).wear || 0)).sort((x, y) => x.wear - y.wear)[0];
      if ((want === 'tool' || want === 'kit' || !want) && kit) {
        kit.wear = Math.min(itemOf(kit.id).wear, kit.wear + play.tool);
        return say(town, t, `${c.card.name}: ${itemOf(kit.id).name} is back to W${kit.wear}.`, 'good');
      }
      return 'nothing within reach is damaged or worn';
    },
    cure(c) {
      const { t, i, h, a, play } = c;
      const town = c.s.town;
      const sick = (town.modifiers || []).find((m) => m.dieStep < 0 && m.from && D.byId.card && D.byId.card.get(m.from));
      const healHero = (j) => {
        const g = t.seats[j].hero;
        if (g.health >= g.box.health) return null;
        g.health = Math.min(g.box.health, g.health + play.health);
        return say(town, t, `${c.card.name}: ${g.name} mends ${play.health} - health ${g.health} of ${g.box.health}.`, 'good');
      };
      if (play.health && a.on !== 'illness') {
        const j = heroOn(t, i, a.on, 0);
        if (j === null) return 'that character is not within reach';
        const done = healHero(j);
        if (done) return done;
        if (a.on !== undefined && a.on !== null && a.on !== 'self') return `${t.seats[j].hero.name} is not hurt`;
      }
      if (!sick) return play.health ? `${h ? h.name : 'nobody'} is not hurt, and nobody in the town is sick` : 'nobody in the town is sick';
      town.modifiers.splice(town.modifiers.indexOf(sick), 1);
      return say(town, t, `${c.card.name}: the sickness ${D.byId.card.get(sick.from).name} left in the town is cured; its workers roll their own die again.`, 'good');
    },
    heal(c) {
      const { t, i, a, play } = c;
      if (!c.h) return 'only a character drinks this; the town keeps it against a sickness card';
      const j = heroOn(t, i, a.on, 0);
      if (j === null) return 'that character is not within reach';
      const g = t.seats[j].hero;
      if (g.health >= g.box.health) return `${g.name} is not hurt`;
      g.health = Math.min(g.box.health, g.health + play.health);
      if (g.fallen && g.health * 2 >= g.box.health) g.fallen = false;
      return say(c.s.town, t, `${c.card.name}: ${g.name} mends ${play.health} - health ${g.health} of ${g.box.health}.`, 'good');
    },
    veil(c) { return 'ready'; },
    pace(c) {
      const { t, h, play } = c;
      if (!h) return 'only a figure or a party drinks this';
      if (h.sea) {
        if (!play.ship && !play.times) return 'not at sea';
        h.sea.boost = { until: t.round + c.rounds - 1, add: play.ship || 0, times: play.times || 1 };
        return say(c.s.town, t, `${c.card.name}: ${h.ship.name} sails ${play.ship ? `at ${play.ship} more pace` : `at ${play.times} times her pace`} tonight.`, 'good');
      }
      if (h.walked === t.round) return `${h.name} has walked today's leg already; cast it before the leg`;
      h.boost = { until: t.round + c.rounds - 1, add: play.add || 0, times: play.times || 1 };
      return say(c.s.town, t, `${c.card.name}: ${h.name} walks at P${paceOf(t, h)} ${c.rounds > 1 ? `for ${c.rounds} rounds` : 'today'}.`, 'good');
    },
    'lose-leg'(c) {
      const { t, i, a } = c;
      const j = Number(a.on);
      if (!Number.isInteger(j) || j === i || !t.seats[j] || !t.seats[j].hero) return 'name the party it falls on (a seat)';
      const g = t.seats[j].hero;
      if (!g.road && !g.sea) return `${g.name} is not travelling`;
      if (!sees(t, i, j)) return `${g.name} is out of sight`;
      g.stalled = true;
      t.seats[j].town.log.push({ round: t.round, kind: 'bad', text: `${c.card.name} from ${c.h.name}: ${g.name} loses the next leg.` });
      return say(c.s.town, t, `${c.card.name}: ${g.name} loses the next leg.`, 'good');
    },
    clear(c) {
      const { t, h, play } = c;
      if (!h || !h.road) return 'cast it on the road, on a leg already begun';
      const route = D.raw.places.routes.find((x) => x.id === h.road.route);
      const stop = TE().stoppedBy(t, 'porter', route);
      if (stop) {
        (t.reopened = t.reopened || []).push({ route: route.id, hold: stop.from, round: t.round });
        return say(c.s.town, t, `${c.card.name}: the road ${route.id} burns open through ${stop.from}.`, 'good');
      }
      const next = h.road.order[h.road.next];
      if (next === undefined) return 'nothing ahead to burn';
      const ter = (D.raw.terrain.terrains || []).find((x) => x.code === route.ground[next]);
      if (!ter || !play.terrains.includes(ter.id)) return `the next hex is ${ter ? ter.name.toLowerCase() : 'open'}: nothing there to burn`;
      h.wayfire = { round: t.round, route: route.id, hex: next };
      (t.scorched = t.scorched || []).push({ route: route.id, hex: next, round: t.round });
      return say(c.s.town, t, `${c.card.name}: hex ${next + 1}, ${ter.name.toLowerCase()}, burns - it costs nothing to cross today, and nothing may be foraged there again.`, 'good');
    },
    sense(c) {
      const { t, i, h, play, gap } = c;
      if (!h) return 'only a character can look';
      const lines = [];
      if (h.road) {
        const r = h.road, near1 = (x) => x.route === r.route && Math.abs(x.hex - r.hex) <= play.ring;
        for (const f of (t.finds || []).filter(near1)) lines.push(`a ${f.kind} on hex ${f.hex + 1}`);
        for (const l of (t.lairs || []).filter(near1)) lines.push(`a lair, ${l.name}, on hex ${l.hex + 1}`);
      } else if (!h.sea) {
        for (const s of t.seats.filter((x) => x.place === h.at)) for (const d of s.town.deposits || []) lines.push(`${D.name('deposit', d)} under ${s.name}`);
      }
      gap(i, `${c.kind}-${c.card.id}`, `${c.card.name} looks at deposit tokens under a hex${play.survey ? ' and wins a survey' : ''}; the twin lays no deposit tokens on the road and sends no prospector (Law 5), so it reads what the table does hold - the marks a roll left, the lairs, the deposits a town already works.`);
      return say(c.s.town, t, `${c.card.name}: ${lines.length ? lines.join('; ') : 'nothing under the ground here or beside it'}.`, 'good');
    },
    snare(c) {
      const { t, i, a, play } = c;
      const j = Number(a.on);
      if (!Number.isInteger(j) || j === i || !t.seats[j] || !t.seats[j].hero) return 'name the party it falls on (a seat)';
      const g = t.seats[j].hero;
      if (!near(t, i, j, play.ring)) return `${g.name} is not in or beside your hex`;
      if (g.sea && g.ship) {
        g.ship.hull = Math.max(1, g.ship.hull - play.vehicle);
        t.seats[j].town.log.push({ round: t.round, kind: 'bad', text: `${c.card.name}: ${g.ship.name} tears herself free - hull ${g.ship.hull}.` });
        return say(c.s.town, t, `${c.card.name}: ${g.ship.name} tears herself free, ${play.vehicle} damage.`, 'good');
      }
      g.snared = t.round + play.rounds;
      t.seats[j].town.log.push({ round: t.round, kind: 'bad', text: `${c.card.name} from ${c.h.name}: ${g.name} may not move next round.` });
      return say(c.s.town, t, `${c.card.name}: ${g.name} may not move next round.`, 'good');
    },
    water(c) {
      const { t, i, play, gap } = c;
      const town = townHere(t, i);
      if (!town) return 'cast it in a town';
      town.watered = { from: t.round, to: t.round + play.rounds };
      gap(i, 'spell-barrels', `${c.card.name} fills "every empty barrel in one town"; the twin counts no barrels, so it plays only the Drought half, and a Drought card is turned before anybody can cast, so the ward holds into next morning's cards (R-148).`);
      return say(c.s.town, t, `${c.card.name}: ${town === c.s.town ? 'the town' : 'that town'} ignores Drought until the end of next round.`, 'good');
    },
    speak(c) {
      const { t, i, a, play } = c;
      const j = Number(a.on);
      if (!Number.isInteger(j) || !t.seats[j]) return 'name who you speak to (a seat, or your own for your town)';
      if (j === i) {
        /* P-114: word home. The town is yours to play by hand today, wherever the hero stands. */
        if (!play.home) return 'it does not reach your own town';
        if (H() && H().home(t, i)) return `${c.h.name} is at home already`;
        (t.farspeak = t.farspeak || []).push({ a: i, b: i, home: true, round: t.round });
        return say(c.s.town, t, `${c.card.name}: ${c.h.name}'s voice reaches home${c.price.hexes ? ` across ${c.price.hexes} Atlas hexes` : ''}. You may play the town by hand today.`, 'good');
      }
      (t.farspeak = t.farspeak || []).push({ a: i, b: j, round: t.round });
      t.seats[j].town.log.push({ round: t.round, kind: '', text: `${c.h.name}'s voice carries to you by ${c.card.name}: you may trade with ${t.seats[i].name} today, wherever you stand.` });
      return say(c.s.town, t, `${c.card.name}: ${t.seats[i].name} and ${t.seats[j].name} may strike a bargain today at any distance.`, 'good');
    },
    lift(c) {
      c.gap(c.i, `${c.kind}-${c.card.id}`, `${c.card.name} lifts a vehicle over an impassable hex, or steadies an airship's wind roll; the twin's only vehicle is a ship on the Atlas, whose course already keeps to the water, and it plays no airship (R-149).`);
      return 'the twin has no wagon, sled or airship for it to lift';
    },
    'wind-reroll'(c) {
      c.gap(c.i, `${c.kind}-${c.card.id}`, `${c.card.name} re-rolls an airship's wind roll; the twin plays no airship yet (R-149).`);
      return 'there is no airship in the game to steady';
    },
    'worker-die'(c) { return labour(c, { oneStep: c.play.steps }, `one worker's die steps up ${c.play.steps} sizes`); },
    'worker-reroll'(c) { return labour(c, { oneReroll: true }, "one worker rolls twice and keeps the better"); },
    effort(c) { return labour(c, { flat: c.play.flat }, `+${c.play.flat} an hour for every worker`); },
    fortune(c) {
      const { t, a, play } = c;
      const town = c.s.town;
      const fams = [...new Set(D.commodities.map((x) => x.category))];
      let family = a.on;
      if (!family) {
        const most = Object.entries(town.stock).map(([id, q]) => ({ c: D.byId.commodity.get(id), q })).filter((x) => x.c).sort((x, y) => y.q * y.c.baseValue - x.q * x.c.baseValue)[0];
        family = most && most.c.category;
      }
      if (!fams.includes(family)) return `name a family of goods: ${fams.join(', ')}`;
      town.fortune = { family, steps: play.steps };
      return say(town, t, `${c.card.name}: the next sale of ${family} goods is at a band ${play.steps} higher.`, 'good');
    },
    calm(c) {
      const { t, i, play } = c;
      const town = c.s.town;
      if (!(town.unrest > 0)) return 'there is no unrest in the town to clear';
      const inn = c.h ? (atHome(t, i) ? E.ownedBuilding(town, 'inn') : H().innAt(t, c.h.at) && !c.h.road && !c.h.sea) : E.ownedBuilding(town, 'inn');
      const n = Math.min(town.unrest, inn ? play.inn : play.elsewhere);
      town.unrest -= n;
      return say(town, t, `${c.card.name}${inn ? ', broached at an inn' : ''}: ${n} unrest clears${inn ? ' and everyone forgives everyone' : ', and an argument starts'}.`, 'good');
    },
    'no-food'(c) {
      const { t, h } = c;
      if (!h) return 'only a travelling party eats this';
      h.fed = t.round + c.rounds - 1;
      return say(c.s.town, t, `${c.card.name}: ${h.name} eats nothing and goes no hungrier for ${c.rounds} rounds.`, 'good');
    },
    mana(c) {
      const { t, h, play } = c;
      if (!h) return 'only a character drinks this';
      gain(t, h, play.n);
      const top = room(t, h);
      return say(c.s.town, t, `${c.card.name}: ${h.name} gains ${play.n} mana (M ${h.mana} of ${top})${h.mana > top ? ' - what will not fit blows away tonight' : ''}.`, 'good');
    },
    'hold-mana'(c) {
      const { t, h, play } = c;
      if (!h) return 'only a character drinks this';
      h.tincture = { until: t.round + c.rounds - 1, n: play.n, damage: play.damage };
      return say(c.s.town, t, `${c.card.name}: ${h.name} holds ${play.n} more mana ${c.rounds > 1 ? `for ${c.rounds} rounds` : 'this round'} (M up to ${room(t, h)}).`, 'good');
    },
  };

  /** A battle boon, on the caster or a character in reach: a potion is drunk now and waits for the battle; a spell is readied and paid when the battle comes. */
  function boon(c, what, words) {
    const { t, i, a } = c;
    if (!c.h) return 'only a character fights';
    const j = heroOn(t, i, a.on, 0);
    if (j === null) return 'that character is not within reach';
    if (c.kind === 'spell') return 'ready';
    const g = t.seats[j].hero;
    (g.boons = g.boons || []).push({ ...what, from: c.card.name });
    return say(c.s.town, t, `${c.card.name}: ${g.name}'s next battle - ${words}.`, 'good');
  }

  /** A worker's potion goes into the town's next labour roll (Law 13, Potions: "spent during the Labour Roll" - R-148). */
  function labour(c, mod, words) {
    const { t } = c;
    const town = c.s.town;
    if (c.h && !atHome(t, c.i) && c.from === 'kit') return `${c.h.name} is away; a worker's potion is drunk in the town`;
    town.modifiers.push({ ...mod, roundsLeft: c.rounds, from: c.card.id });
    return say(town, t, `${c.card.name}: at the next labour roll${c.rounds > 1 ? ` and the ${c.rounds - 1} after` : ''}, ${words}.`, 'good');
  }

  /** The hero's pace today: the card's P, and what a spell or a potion adds. */
  function paceOf(t, h) {
    const b = h.boost && h.boost.until >= t.round ? h.boost : null;
    return b ? h.box.pace * (b.times || 1) + (b.add || 0) : h.box.pace;
  }

  /* ------------------------------------------------------------ the moves */

  function cast(t, i, a, gap) {
    const s = t.seats[i], h = s.hero, town = s.town;
    const card = spellOf(a.spell);
    if (!card) return bad(town, t, `There is no spell "${a.spell}".`);
    if (h.castRound === t.round) return bad(town, t, `${h.name} has cast a spell this round already (Law 13.3: one spell per character per round).`);
    const have = pool(h);
    const price = costTo(t, i, card, a.on !== undefined && a.on !== null && a.on !== '' ? Number(a.on) : null);
    const far = price.extra ? `, ${price.hexes} Atlas hexes away` : '';
    if (have < price.cost) return bad(town, t, `${card.name} costs ${price.cost} mana${far}${offText(price, card)} and ${h.name} holds ${have}.`);
    const c = { t, i, s, h, town, a, play: card.play || {}, card, kind: 'spell', rounds: (card.play || {}).rounds || 1, gap, from: 'mana', price };
    const verb = DO[c.play.does];
    if (!verb) return bad(town, t, `${card.name} has no play the table knows.`);
    const did = verb(c);
    if (typeof did === 'string' && did !== 'ready') return bad(town, t, `${card.name}: ${did}.`);
    if (did === 'ready') {
      h.ready = { spell: card.id, on: a.on, round: t.round };
      return say(town, t, `${card.name} is readied: ${h.name} casts it ${card.play.does === 'veil' ? 'when a discovery roll turns up trouble' : 'when the next battle comes'}, and pays for it then (${price.cost} mana${offText(price, card)}).`);
    }
    pay(t, i, card, price.cost, price);
    return true;
  }

  /** The discount, said: " (1 less for a fire-born hero, 1 less on its home ground)". */
  function offText(price, card) {
    if (!price || !price.off) return '';
    const aff = (arcana().mana || {}).affinity || {};
    const why = [];
    if (price.own) why.push(`${aff.own} less, ${elName(card.element)} being the caster's own element`);
    if (price.home) why.push(`${aff.home} less on ${elName(card.element)}'s home ground`);
    return ` (${why.join(', ')})`;
  }

  function pay(t, i, card, cost, price) {
    const h = t.seats[i].hero;
    if (cost === undefined) { price = costTo(t, i, card, null); cost = price.cost; }
    h.mana = pool(h) - cost;
    h.castRound = t.round;
    if (h.ready && h.ready.spell === card.id) h.ready = null;
    (t.casts = t.casts || []).push({ round: t.round, seat: i, kind: 'spell', id: card.id });
    say(t.seats[i].town, t, `${h.name} casts ${card.name}: ${cost} mana spent${offText(price, card)} (M ${h.mana}).`);
  }

  /** A readied spell, cast now if it can be: the hero has not cast today and still holds the mana. */
  function readied(t, i, does) {
    const h = t.seats[i].hero;
    if (!h || !h.ready) return null;
    const card = spellOf(h.ready.spell);
    if (!card || card.play.does !== does && !(does === 'battle' && /^battle-/.test(card.play.does))) return null;
    if (h.castRound === t.round || pool(h) < costTo(t, i, card, null).cost) return null;
    return card;
  }

  /** Law 13.3: Mist Veil, cast after the discovery roll. The result it turns to Nothing, or the result as it was. */
  function veil(t, i, result) {
    const card = readied(t, i, 'veil');
    if (!card || !card.play.results.includes(result)) return result;
    pay(t, i, card);
    say(t.seats[i].town, t, `${card.name}: the mist comes down, and the ${result} is Nothing.`, 'good');
    return 'nothing';
  }

  /** Before a battle's dice: every boon the hero has, a readied combat spell paid for now. `{ extraDice, after(res, foe) }`. */
  function battle(t, i) {
    const h = t.seats[i].hero;
    const card = readied(t, i, 'battle');
    if (card) {
      pay(t, i, card);
      const p = card.play, j = heroOn(t, i, h.ready && h.ready.on, 0);
      const g = j === null ? h : t.seats[j].hero;
      (g.boons = g.boons || []).push({ ...(p.does === 'battle-dice' ? { dice: p.n } : p.does === 'battle-ignore' ? (p.all ? { all: true } : { ignore: p.n }) : p.does === 'battle-ward' ? { element: p.element } : { halveFrom: p.from }), from: card.name });
      h.ready = null;
    }
    const boons = h.boons || [];
    const extraDice = boons.reduce((n, b) => n + (b.dice || 0), 0);
    return {
      extraDice,
      after(res, foe) {
        const town = t.seats[i].town;
        if (res.wounded === 'you' && res.damage > 0) {
          const was = res.damage;
          for (const b of boons) {
            if (b.all) res.damage = 0;
            else if (b.element && foe.card && foe.card.element === b.element) res.damage = 0;
            else if (b.halveFrom && (foe.strength || 0) >= b.halveFrom) res.damage = Math.ceil(res.damage / 2);
            else if (b.ignore) res.damage = Math.max(0, res.damage - b.ignore);
          }
          if (res.damage !== was) say(town, t, `${boons.map((b) => b.from).join(', ')}: ${h.name} takes ${res.damage} of the ${was}.`, 'good');
          if (!res.damage) res.wounded = null;
        }
        if (boons.length) h.boons = [];
      },
    };
  }

  /** Where a potion is drunk from: a kit slot, or the town's items - by a hero at home, or by the town itself. */
  function source(t, i, id, from) {
    const s = t.seats[i], h = s.hero;
    const k = h && from !== 'town' ? h.kit.find((x) => x.id === id) : null;
    if (k) return { from: 'kit', brewed: !!k.brewed, take: () => h.kit.splice(h.kit.indexOf(k), 1) };
    const n = (s.town.items || []).indexOf(id);
    if (n < 0 || from === 'kit') return null;
    if (h && !atHome(t, i) && from !== 'town') return null;
    const b = (s.town.brewed || []).indexOf(id);
    return { from: 'town', brewed: b >= 0, take: () => { s.town.items.splice(s.town.items.indexOf(id), 1); if (b >= 0) s.town.brewed.splice(b, 1); } };
  }

  function quaff(t, i, a, gap, from) {
    const s = t.seats[i], h = s.hero || null, town = s.town;
    const card = potionOf(a.id);
    if (!card) return bad(town, t, `There is no potion "${a.id}".`);
    const src = source(t, i, card.id, from);
    if (!src) return bad(town, t, `${h && from !== 'town' ? `${h.name} holds no ${card.name}${atHome(t, i) ? ' and the town has none' : ''}` : `The town holds no ${card.name}`}.`);
    const play = card.play || {};
    const c = { t, i, s, h: from === 'town' && !(h && atHome(t, i)) ? null : h, town, a, play, card, kind: 'potion', rounds: (play.rounds || 1) + (src.brewed && play.rounds ? brewBonus() : 0), gap, from: src.from };
    const verb = DO[play.does];
    if (!verb) return bad(town, t, `${card.name} has no play the table knows.`);
    const did = verb(c);
    if (typeof did === 'string') return bad(town, t, `${card.name}: ${did}.`);
    src.take();
    (t.casts = t.casts || []).push({ round: t.round, seat: i, kind: 'potion', id: card.id });
    say(town, t, `${c.h ? c.h.name : 'The town'} drinks the ${card.name}${src.brewed && play.rounds ? ', brewed by a specialist: a round longer' : ''}.`);
    return true;
  }

  /** At home: a potion from the town's items into a kit slot. */
  function take(t, i, a) {
    const s = t.seats[i], h = s.hero, town = s.town;
    const card = potionOf(a.id);
    if (!card) return bad(town, t, `There is no potion "${a.id}".`);
    if (!atHome(t, i)) return bad(town, t, `${h.name} takes from the town's store at home.`);
    if (h.kit.length >= H().kitSlots()) return bad(town, t, `Every kit slot is full (${H().kitSlots()}).`);
    const src = source(t, i, card.id, 'town');
    if (!src) return bad(town, t, `The town holds no ${card.name}.`);
    src.take();
    h.kit.push({ id: card.id, wear: null, uses: null, brewed: src.brewed });
    return say(town, t, `${h.name} takes the ${card.name} into a kit slot.`);
  }

  /** "hero cast | quaff | take": handed here by docs/js/hero.js. */
  function act(t, i, a, gap) {
    if (a.do === 'cast') return cast(t, i, a, gap);
    if (a.do === 'quaff') return quaff(t, i, a, gap, a.from);
    if (a.do === 'take') return take(t, i, a);
    return undefined;
  }

  /* ------------------------------------------------------------ what the rest of the table asks */

  /** A light by spell or potion this round (Kindle, Owl's Eye): a cave is entered as if by lantern. */
  const lit = (t, h) => !!(h && h.light && h.light.until >= t.round);
  /** Wayfire on this hex of this road today: it costs nothing to cross. */
  const burnt = (t, h, route, hex) => !!(h && h.wayfire && h.wayfire.round === t.round && h.wayfire.route === route && h.wayfire.hex === hex);
  /** A road a Wayfire burnt open through the card that blocked it. */
  const opened = (t, route, stop) => (t.reopened || []).some((x) => x.route === route && x.hold === stop.from);
  /** Long Ration: the hero eats nothing and goes no hungrier tonight. */
  const fed = (t, h) => !!(h && h.fed !== undefined && h.fed >= t.round);
  /** Root-Snare or Stormcall: why the hero may not move today, or null; a lost leg is spent by asking. */
  function stuck(t, h, spend) {
    if (!h) return null;
    if (h.snared === t.round) return 'held by Root-Snare and may not move this round';
    if (h.stalled) { if (spend) h.stalled = false; return 'loses this leg to Stormcall'; }
    return null;
  }
  /** Fair Wind or Swiftfoot on a ship tonight: the fraction of a night's sailing on top. */
  function seaBoost(t, h) {
    const b = h && h.sea && h.sea.boost && h.sea.boost.until >= t.round ? h.sea.boost : null;
    if (!b || !h.ship) return 0;
    return (b.times - 1) + (b.add || 0) / Math.max(1, h.ship.pace);
  }
  /** Two seats a Farspeak joins today. */
  const speaking = (t, i, j) => i !== j && (t.farspeak || []).some((x) => x.round === t.round && ((x.a === i && x.b === j) || (x.a === j && x.b === i)));
  /** A hero who has spoken home by Farspeak today (P-114): the town is theirs to play by hand. */
  const speakingHome = (t, i) => (t.farspeak || []).some((x) => x.round === t.round && x.home && x.a === i);
  /** Deep Draught: the town ignores Drought. */
  const watered = (town) => !!(town.watered && town.round >= town.watered.from && town.round <= town.watered.to);

  /** What a hero can cast and drink right now, for a screen: [{ kind, id, name, element, cost, can, why }]. */
  function offer(t, i) {
    const s = t.seats[i], h = s.hero;
    const out = [];
    for (const sp of arcana().spells || []) {
      const have = h ? pool(h) : 0;
      const cost = h ? costTo(t, i, sp, null).cost : sp.cost;
      const why = !h ? 'no hero' : h.castRound === t.round ? 'one spell a round' : have < cost ? `${have} of ${cost} mana` : '';
      out.push({ kind: 'spell', id: sp.id, name: sp.name, element: sp.element, cost, printed: sp.cost, can: !why, why, ready: !!(h && h.ready && h.ready.spell === sp.id) });
    }
    const kit = h ? h.kit.map((k) => k.id) : [];
    const store = (s.town.items || []);
    for (const p of (D.raw.items.items || []).filter((x) => x.class === 'potion')) {
      const n = kit.filter((x) => x === p.id).length + store.filter((x) => x === p.id).length;
      out.push({ kind: 'potion', id: p.id, name: p.name, held: n, can: n > 0, why: n ? '' : 'none held' });
    }
    return out;
  }

  /** The note beside the M track: none now mana is one kind, so the strip shows the number alone. Kept so old callers still work. */
  const manaText = (h) => { const n = pool(h); return n ? `${n} mana` : ''; };

  global.Arcana = { act, dawn, elementOf, cast, quaff, take, gain, room, night, veil, battle, lit, burnt, opened, fed, stuck, paceOf, seaBoost, speaking, speakingHome, costTo, onHome, atlasHexes, watered, offer, manaText, pool, near, sees, DOES: Object.keys(DO) };
})(typeof window !== 'undefined' ? window : globalThis);
