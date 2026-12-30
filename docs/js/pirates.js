/*
 * game1 pirates - a black flag at sea, played (Law 11.2.10; draft rules P-07,
 * P-57, P-72 and P-127, PROPOSED and switched off: components.json world.pirates).
 *
 * A discovery roll at sea has always been able to turn up pirates, and the twin
 * has always passed them by, because the law printed their numbers only in words
 * (R-123). At a table set with them (`t.pirates`), the ship is hailed instead:
 *
 *   fight   they are dealt onto the encounter board like a monster (P-07) and
 *           fought from the deck by docs/js/battle.js, the hull taking the
 *           wounds first (P-72)
 *   pay     a share of the goods aboard at base value, and of the coin (P-57)
 *   run     clear away, at half pace on the next leg
 *
 * Fought, they hold the ship with grapnels, and `cut` is the way out of the fight
 * (P-127, played by battle.js): one free swing for them, then away at half pace
 * on the next leg; a ship that outruns theirs pays neither.
 *
 * The hail is met in the night, where a leg ends, and answered by day. One left
 * unanswered is answered at nightfall by the hero's standing answer ("hero
 * answer flee|fight"): a hero who runs from monsters runs from pirates.
 *
 * The hail is plain data on the hero (`h.hail`), so a kept game replays it. Every
 * number is data/pirates.json's. A reader, `view`, is all a screen needs
 * (docs/js/boarding.js): what is asked, what each answer costs, and nothing done.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const P = () => D.raw.pirates;
  const VERBS = ['pay', 'run'];

  const bad = (town, t, text) => { town.log.push({ round: t.round, kind: 'bad', text }); return false; };
  const say = (town, t, text, kind = '') => { town.log.push({ round: t.round, kind, text }); return true; };
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  /** A line of data/pirates.json's words, its {tokens} filled, starting with a capital. */
  const word = (key, o = {}) => cap(P().words[key].replace(/\{(\w+)\}/g, (all, k) => (o[k] === undefined ? all : o[k])));

  /** The switch (components.json world.pirates): live, or tried in the address with ?pirates=on. */
  function on(spec) {
    const q = global.location && global.URLSearchParams ? new global.URLSearchParams(global.location.search).get('pirates') : null;
    return q === 'on' ? true : q === 'off' ? false : !!(spec && spec.live);
  }

  /** Whose ship it is: the first of the data's vessels whose card no player owns. */
  function vesselFor(t) {
    const held = new Set(t.seats.map((s) => s.hero && s.hero.ship && s.hero.ship.id).filter(Boolean));
    return P().vessels.find((v) => !v.card || !held.has(v.card)) || P().vessels[P().vessels.length - 1];
  }
  const vesselOf = (id) => P().vessels.find((v) => v.id === id) || P().vessels[0];

  /** Met where a leg ends (docs/js/voyage.js discoverAtSea): they hail the ship, and the answer is the next day's. */
  function sight(t, i) {
    const s = t.seats[i], h = s.hero, v = vesselFor(t);
    h.hail = { round: t.round, vessel: v.id, atlas: h.sea.at.slice() };
    return say(s.town, t, word('sight', { vessel: v.name, ship: h.ship.name }), 'bad');
  }

  /**
   * What they would take now (P-57): the share of the goods at base value and of
   * the coin. Goods are whole tokens, the dearest first of those that fit in the
   * share; what the goods fall short by is made up in coin, as far as the purse
   * goes. When neither can meet any of it they take the cheapest token there is.
   */
  function toll(h) {
    const share = P().toll, of = P().tollOf;
    const val = (id) => (D.byId.commodity.get(id) || {}).baseValue || 0;
    const tokens = [];
    for (const [from, box] of [['hold', (h.ship && h.ship.hold) || {}], ['pack', h.pack || {}]]) for (const [id, n] of Object.entries(box)) for (let k = 0; k < n; k++) tokens.push({ id, from, v: val(id) });
    tokens.sort((a, b) => b.v - a.v || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0) || (a.from < b.from ? -1 : a.from > b.from ? 1 : 0));
    const worth = tokens.reduce((n, x) => n + x.v, 0);
    const goodsShare = of.includes('goods') ? Math.floor(worth * share) : 0;
    let coin = of.includes('coin') ? Math.floor(h.purse * share) : 0, left = goodsShare;
    const take = [];
    for (const x of tokens) if (x.v > 0 && x.v <= left) { take.push(x); left -= x.v; }
    const more = Math.min(left, h.purse - coin);
    coin += more; left -= more;
    if (!take.length && !coin && goodsShare > 0) { const x = tokens.filter((y) => y.v > 0).pop(); if (x) take.push(x); }
    const goods = [];
    for (const x of take) { const g = goods.find((y) => y.id === x.id && y.from === x.from); if (g) g.qty += 1; else goods.push({ id: x.id, from: x.from, qty: 1 }); }
    return { coin, goods, worth, value: take.reduce((n, x) => n + x.v, 0) + coin };
  }

  /** A toll in words: "40c, 2 grain and 1 cloth". */
  function tollText(d) {
    const by = new Map();
    for (const g of d.goods) by.set(g.id, (by.get(g.id) || 0) + g.qty);
    const parts = [...by].map(([id, n]) => `${n} ${D.name('commodity', id)}`);
    if (d.coin) parts.unshift(`${d.coin}${D.rules.currency.symbol}`);
    return parts.length < 2 ? parts.join('') : `${parts.slice(0, -1).join(', ')} and ${parts[parts.length - 1]}`;
  }

  const crewFoe = () => { const f = P().foe; return { card: null, crew: 'pirates', name: f.name, strength: f.strength, armour: f.armour, pace: f.pace, health: f.health, healthBox: f.health, wounds: 0, lair: null }; };

  function stand(t, i, gap) {
    const s = t.seats[i], h = s.hero, v = vesselOf(h.hail.vessel);
    h.hail = null;
    say(s.town, t, word('fought', { hero: h.name, vessel: v.name }), 'bad');
    return global.Battles.begin(t, i, { ...crewFoe(), vessel: v.id }, { kind: 'sea', atlas: h.sea.at.slice() }, gap);
  }

  function pay(t, i) {
    const s = t.seats[i], h = s.hero, v = vesselOf(h.hail.vessel), d = toll(h);
    for (const g of d.goods) { const box = g.from === 'hold' ? h.ship.hold : h.pack; box[g.id] -= g.qty; if (!box[g.id]) delete box[g.id]; }
    h.purse -= d.coin;
    h.hail = null;
    h.hailed = { round: t.round, how: 'paid', vessel: v.id, toll: { coin: d.coin, goods: d.goods } };
    return say(s.town, t, d.goods.length || d.coin ? word('paid', { vessel: v.name, ship: h.ship.name, toll: tollText(d) }) : word('paidNothing', { ship: h.ship.name }), 'bad');
  }

  function run(t, i) {
    const s = t.seats[i], h = s.hero, v = vesselOf(h.hail.vessel);
    h.hail = null;
    h.sea.slowed = P().run.paceNextRound;
    h.hailed = { round: t.round, how: 'ran', vessel: v.id };
    return say(s.town, t, word('ran', { ship: h.ship.name, vessel: v.name }), 'good');
  }

  /** Offered every hero move while the ship is hailed (Heroes.act). Undefined for a move it does not play. */
  function act(t, i, a, gap) {
    const s = t.seats[i], h = s.hero;
    if (!h.hail) return VERBS.includes(a.do) ? bad(s.town, t, word('notNow')) : undefined;
    if (!h.sea) { h.hail = null; return undefined; }
    if (a.do === 'fight') return stand(t, i, gap);
    if (a.do === 'pay') return pay(t, i);
    if (a.do === 'run' || a.do === 'flee') return run(t, i);
    return undefined;
  }

  /** Nightfall, before she sails (docs/js/voyage.js sail): a hail nobody answered gets the standing answer. True while a fight holds her. */
  function night(t, i, gap) {
    const h = t.seats[i].hero;
    if (!h.hail) return;
    if (!h.sea || h.fallen) { h.hail = null; return; }
    if (h.answer === 'fight') stand(t, i, gap); else run(t, i);
  }

  /** Whether cutting the ropes costs nothing (P-127): a ship with a running pace above theirs. */
  const outruns = (running) => P().cut.freeIfFaster && global.Engine.canFlee(running, { pace: P().foe.pace });

  /** The ropes are cut and she is clear (P-127, docs/js/battle.js cut): what it does to the next leg, and the line that says so. */
  function loosed(t, i, free) {
    const h = t.seats[i].hero;
    if (!free && h.sea) h.sea.slowed = P().cut.paceNextRound;
    return word(free ? 'loosedFree' : 'loosed', { hero: h.name, ship: h.ship.name, vessel: vesselOf(h.battle.vessel).name });
  }

  /** The way a leg makes after a run, once: 1 when nobody chased her. */
  function pace(t, i) {
    const s = t.seats[i], v = s.hero.sea;
    if (!v || !v.slowed) return 1;
    const k = v.slowed;
    delete v.slowed;
    say(s.town, t, word('slow', { ship: s.hero.ship.name }), 'bad');
    return k;
  }

  /** The hail as a screen shows it: who, what they ask, and what each answer costs. A reader: nothing moves. */
  function view(t, i) {
    const s = t.seats[i], h = s && s.hero;
    if (!h || !h.hail || !h.sea) return null;
    const v = vesselOf(h.hail.vessel), d = toll(h), f = P().foe, text = tollText(d);
    return {
      round: h.hail.round, vessel: v, ship: h.ship.name, hero: h.name, toll: d, tollText: text,
      ask: word('ask', { vessel: v.name }),
      costs: { fight: word(h.ship && h.ship.hullBox ? 'fightCost' : 'fightCostYou', { strength: f.strength, armour: f.armour }), pay: text ? word('payCost', { toll: text }) : word('payNothing'), run: word('runCost') },
      unanswered: word('unanswered', { hero: h.name, answer: h.answer === 'fight' ? 'fight' : 'run' }),
    };
  }

  global.Pirates = { on, sight, act, night, pace, outruns, loosed, toll, tollText, view, word, vesselOf, vesselFor, VERBS };
})(typeof window !== 'undefined' ? window : globalThis);
