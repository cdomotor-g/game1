/*
 * game1 clock - what a town does while its player is not at the table, and the
 * safety net that stops a long absence from ruining it (ROADMAP step 4, design
 * note 17). No DOM, and no number of its own: how many days before a town goes
 * quiet is data/clock.json safetyNet, and every figure in a standing order is
 * written by the player who left it.
 *
 * STANDING ORDERS are three lists, played at DUSK on every day the player is
 * away and has made no move (P-33, adopted - the hours wait for them until
 * then), in this order, through the same engine calls a player's own moves go through:
 *
 *   buy   [{ id, upto, max }]  buy at the town's market until `upto` are held,
 *                              while the board's price is at most `max`
 *   jobs  [recipeId, ...]      run each in turn, round and round, while any of
 *                              them can still run on the hours left
 *   sell  [{ id, keep, min }]  sell down to `keep` held, while the board's
 *                              price is at least `min`
 *
 * Nothing is chosen for the player and nothing is protected: the night's dice,
 * spoil, unrest and event cards hit a town on orders exactly as they hit one
 * that is played by hand. That is what "things can go wrong" means.
 *
 * THE SAFETY NET: docs/js/table.js counts the days running on which a seat made
 * no move of its own. At safetyNet.quietAfterDays the town goes QUIET - it turns
 * no card, rolls no labour, ticks nothing, eats nothing, spoils nothing, pays
 * nothing - and the first move its player makes wakes it.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const E = global.Engine;

  const net = () => (D.raw.clock && D.raw.clock.safetyNet) || {};

  /**
   * The player writes the town's orders. `a` = { jobs, buy, sell }, any left out
   * meaning none; `a.clear` empties them. Every commodity and recipe must exist,
   * and every quantity and price be a whole number of at least 0.
   */
  function setOrders(t, i, a) {
    const s = t.seats[i], town = s.town, r = t.round;
    const bad = (text) => { town.log.push({ round: r, kind: 'bad', text }); return false; };
    if (a.clear) { s.orders = null; town.log.push({ round: r, kind: '', text: 'Standing orders cleared.' }); return true; }
    const jobs = a.jobs || [], buy = a.buy || [], sell = a.sell || [];
    for (const id of jobs) if (!D.byId.recipe.get(id)) return bad(`Standing orders: no job called ${id}.`);
    for (const o of [...buy, ...sell]) {
      if (!D.byId.commodity.get(o.id)) return bad(`Standing orders: no commodity called ${o.id}.`);
      for (const k of ['upto', 'max', 'keep', 'min']) if (k in o && !(Number.isInteger(o[k]) && o[k] >= 0)) return bad(`Standing orders: ${o.id} ${k} must be a whole number.`);
    }
    s.orders = { jobs: jobs.slice(), buy: buy.map((o) => ({ ...o })), sell: sell.map((o) => ({ ...o })) };
    town.log.push({ round: r, kind: 'good', text: `Standing orders: ${describe(s.orders)}.` });
    return true;
  }

  function describe(o) {
    if (!o) return 'none';
    const parts = [];
    if (o.buy.length) parts.push(`buy ${o.buy.map((x) => `${x.id} up to ${x.upto} at ${x.max} or less`).join(', ')}`);
    if (o.jobs.length) parts.push(`work ${o.jobs.join(', ')}`);
    if (o.sell.length) parts.push(`sell ${o.sell.map((x) => `${x.id} down to ${x.keep} at ${x.min} or more`).join(', ')}`);
    return parts.join('; ') || 'nothing';
  }

  const held = (town, id) => town.stock[id] || 0;
  const boardPrice = (town, id) => E.priceOf(town, id).base;

  /** One day's standing orders for seat i, played at dusk. Returns how many moves it made. */
  function runOrders(t, i) {
    const s = t.seats[i], town = s.town, o = s.orders;
    if (!o || s.quiet) return 0;
    let moves = 0;
    const canTrade = E.ownedBuilding(town, 'market');

    if (canTrade) for (const b of o.buy) {
      const want = b.upto - held(town, b.id);
      if (want <= 0 || boardPrice(town, b.id) > b.max) continue;
      const each = boardPrice(town, b.id) * (1 + D.rules.market.buySpread);
      let qty = Math.min(want, Math.floor(town.coin / each));
      if (qty <= 0) continue;
      if (!E.trade(town, b.id, qty, 'buy')) {
        /* The board had fewer than that: buy what it has, once. */
        qty = Math.min(qty, town.market.stock[b.id] || 0);
        if (qty > 0 && E.trade(town, b.id, qty, 'buy')) moves++;
      } else moves++;
    }

    for (let pass = 0; pass < 50; pass++) {
      let ran = 0;
      for (const id of o.jobs) {
        const job = E.jobs(town).find((j) => j.recipe.id === id);
        /* an order fells like a forester: beyond the seed trees, and never a clearing (data/flora.json woods) */
        if (job && job.runnable && !E.forester(town, job.recipe) && E.runJob(town, id)) { ran++; moves++; }
      }
      if (!ran) break;
    }

    if (canTrade) for (const x of o.sell) {
      const qty = held(town, x.id) - x.keep;
      if (qty <= 0 || boardPrice(town, x.id) < x.min) continue;
      if (E.trade(town, x.id, qty, 'sell')) moves++;
    }
    return moves;
  }

  /**
   * Night, after everything else: a seat that made no move today has one more
   * idle day, and at the safety net's count its town goes quiet.
   */
  function nightfall(t) {
    const days = net().quietAfterDays;
    for (const s of t.seats) {
      if (s.live || s.seen) { s.idle = 0; continue; }
      if (s.quiet) continue;
      s.idle += 1;
      if (days && s.idle >= days) {
        s.quiet = true;
        s.town.log.push({ round: t.round, kind: 'bad', text: `Nobody has been here for ${s.idle} days: the town goes quiet and stops changing until its player comes back.` });
        t.log.push({ round: t.round, text: `${s.name}'s town goes quiet (${s.idle} days with no move).` });
      }
    }
  }

  global.Clock = { setOrders, runOrders, nightfall, describe };
})(typeof window !== 'undefined' ? window : globalThis);
