/*
 * game1 bots - a computer player's one strategy (ROADMAP step 6, design note
 * 17, "Players you can meet"). It is the strategy tools/simulate.mjs has always
 * played - feed everyone, then build, then produce - kept once, here, so the
 * simulator and the 3D world's computer players cannot drift apart.
 *
 * A bot is a PLAYER, not a rule. It reads the town the way a person reads the
 * board, and it says what it wants to do as the same moves a person makes
 * ({kind: 'job', id}, {kind: 'sell', id, qty} ...). Whoever runs it decides how
 * a move is made: the simulator hands it straight to the engine, the table
 * hands it to Table.act. So a bot can never do what a player could not, and
 * every refusal it meets is the engine's own.
 *
 * Free to run and unable to cheat: no dice are read ahead, nothing is hidden
 * from it and nothing extra is shown to it.
 *
 * Character (Good to great 5.6): every number the strategy weighs is read off
 * a MIND - data/temperaments.json's strategy, moved by the temperament its
 * character names and the difficulty its seat was given. A temperament changes
 * how a computer player chooses, never what it may do; there is still one
 * strategy, and a computer player with no character plays it as it always has.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const E = global.Engine;

  /** What the town wants next, roughly in the order a sensible player wants it. */
  const BUILD_ORDER = [
    'hut', 'farm', 'market', 'hut', 'granary', 'lumber-camp', 'hut', 'sawmill',
    'blacksmith', 'well', 'hut', 'timber-house', 'mill', 'warehouse', 'bakery',
    'clay-pit', 'brickworks', 'pasture', 'carpenter', 'quarry', 'timber-house',
    'mine', 'smelter', 'guildhall', 'brewery', 'weaver',
  ];
  const FOOD_JOBS = ['harvest-grain', 'harvest-vegetables', 'net-fish', 'collect-eggs', 'tend-orchard', 'hunt-game', 'forage'];

  const foodValue = (id) => (id === 'bread' ? 2 : 1);

  function foodHeld(s) {
    return Object.keys(s.stock).reduce((n, id) => {
      const c = D.byId.commodity.get(id);
      if (!c || (c.category !== 'food' && c.category !== 'drink')) return n;
      return n + s.stock[id] * foodValue(id);
    }, 0);
  }

  const foodNeeded = (s) =>
    s.workers * D.rules.population.foodPerWorkerPerRound + s.specialists.length + (s.peopleId === 'halfling' ? 2 : 0);

  /* ------------------------------------------------------------ character (Good to great 5.6) */

  const TM = () => D.raw.temperaments || { strategy: {}, temperaments: [], difficulties: [], defaults: {} };

  /**
   * A mind: the strategy's own numbers, moved by a temperament and then by a
   * difficulty (data/temperaments.json). Unknown or missing ids fall back to the
   * defaults, so a game kept before there were temperaments plays as it did.
   */
  function mind(temperament, difficulty) {
    const M = TM(), d = M.defaults || {};
    const tm = (M.temperaments || []).find((x) => x.id === temperament) || (M.temperaments || []).find((x) => x.id === d.temperament) || { id: 'steady', weights: {} };
    const df = (M.difficulties || []).find((x) => x.id === difficulty) || (M.difficulties || []).find((x) => x.id === d.difficulty) || { id: 'sharp', weights: { hours: 1, trades: true } };
    const w = { hours: 1, trades: true };
    for (const [k, v] of Object.entries(M.strategy || {})) if (!k.startsWith('$')) w[k] = v;
    Object.assign(w, tm.weights || {}, df.weights || {});
    return { temperament: tm.id, difficulty: df.id, w };
  }

  /** The character card a seat plays: its hero's, else the one it is named after (WorldGame.botsFor names them so). */
  function characterOf(seat) {
    const cs = D.raw.characters.characters || [];
    const id = seat && seat.hero && seat.hero.id;
    return (id && cs.find((c) => c.id === id)) || cs.find((c) => seat && c.name === seat.name) || null;
  }

  /** Seat i's mind: its character's temperament and its seat's difficulty. */
  function mindOf(t, i) {
    const seat = t.seats[i], c = characterOf(seat);
    return mind(seat.temperament || (c && c.temperament), seat.difficulty);
  }

  const BASE = () => mind();

  /**
   * The hours a mind leaves unworked today: a gentle computer player rests the
   * rest of the day - but never while its town is short of food, because a
   * town that starves is a broken player, not a gentle one.
   */
  const rest = (s, m) => (foodHeld(s) < foodNeeded(s) * m.w.foodRounds ? 0 : Math.floor((s.effort || 0) * (1 - Math.max(0, Math.min(1, m.w.hours)))));

  const nextWanted = (s) => BUILD_ORDER.find((id) => {
    const built = s.buildings.filter((b) => b.id === id).length;
    const planned = s.sites.filter((x) => x.id === id).length;
    return built + planned < BUILD_ORDER.filter((x) => x === id).length;
  });

  /**
   * Everything the town would like to do now, best first, as moves. `always`
   * marks a move the strategy stands by even if it is refused (it does not try
   * the next idea instead) - the simulator has always played it that way.
   */
  function* wants(s, m) {
    const w = (m || BASE()).w;
    /* A computer player fells like a forester (data/flora.json woods): never into a wood's seed trees, never a clearing. */
    const jobs = E.jobs(s).filter((j) => j.runnable && !E.forester(s, j.recipe));
    /* Aim for a round of slack, not break-even: spoilage and a bad forage roll eat any thinner margin. */
    const hungry = foodHeld(s) < foodNeeded(s) * w.foodRounds;

    /* 1. sow before eating the seed: one grain in the ground returns six - but
          only seed the larder can spare. Grain is food too and a crop is rounds
          from harvest, so a sowing that would leave the town with less than its
          own foodRounds of eating waits: step 2 feeds the town first. */
    const sow = jobs.find((j) => j.recipe.id === 'sow-grain');
    const spareSeed = foodHeld(s) - 1 >= foodNeeded(s) * w.foodRounds;
    if (sow && (s.stock.grain || 0) >= 1 && spareSeed) { yield { a: { kind: 'job', id: sow.recipe.id }, always: true }; return; }

    /* 1b. weeds before they seed themselves (data/flora.json weeds spreadFrom) */
    const pull = jobs.find((j) => j.recipe.weeds === 'pull');
    if (pull && s.weeds >= Math.max(1, (D.raw.flora.weeds.spreadFrom || 3) - 1)) { yield { a: { kind: 'job', id: pull.recipe.id }, always: true }; return; }

    /* 2. nobody starves if it can be helped */
    if (hungry) {
      const food = FOOD_JOBS.map((id) => jobs.find((j) => j.recipe.id === id)).find(Boolean);
      if (food) { yield { a: { kind: 'job', id: food.recipe.id }, always: true }; return; }
    }

    /* 3. sell the surplus: without an income the whole mid-game cannot be bought. */
    if (E.ownedBuilding(s, 'market') && foodHeld(s) > foodNeeded(s) * w.sellAbove) {
      const spare = Object.keys(s.stock).find((id) => {
        const c = D.byId.commodity.get(id);
        return c && c.category === 'food' && s.stock[id] > foodNeeded(s) * w.foodRounds;
      });
      if (spare) yield { a: { kind: 'sell', id: spare, qty: w.sellQty } };
    }
    /* 3b. a merchant sells spare goods as well as food: whatever it holds more of than it keeps, that the next building does not need */
    if (w.sellsGoods && E.ownedBuilding(s, 'market')) {
      const goal = nextWanted(s), cost = goal ? (D.byId.building.get(goal).cost || []).map((c) => c.commodity) : [];
      const spare = Object.keys(s.stock).find((id) => {
        const c = D.byId.commodity.get(id);
        return c && c.category !== 'food' && c.category !== 'drink' && c.category !== 'container' && !cost.includes(id) && s.stock[id] > w.goodsKeep;
      });
      if (spare) yield { a: { kind: 'sell', id: spare, qty: Math.min(w.sellQty, s.stock[spare] - w.goodsKeep) } };
    }

    /* 4. replace the tools that actually gate the early game */
    const wantsTool = ['axe', 'shovel'].find((id) => !E.findTool(s, id));
    if (wantsTool && E.ownedBuilding(s, 'market') && s.coin >= w.reserve) yield { a: { kind: 'buy-tool', id: wantsTool, size: 'small' } };

    /* 5. finish what has been started */
    const site = s.sites.find((x) => x.points < x.need);
    if (site) yield { a: { kind: 'work', site: site.uid, hours: Math.max(1, Math.min(3, E.remainingEffort(s) - rest(s, m || BASE()))) } };

    /* 6. start the next thing on the wish list */
    if (s.sites.length < w.sitesAtOnce) {
      const wanted = nextWanted(s);
      if (wanted) yield { a: { kind: 'found', id: wanted } };
    }

    /* 7. make what the next building is short of - a greedy value rule never
          makes an intermediate good, so the mid-game would never open. */
    const goal = nextWanted(s);
    if (goal) {
      const short = (D.byId.building.get(goal).cost || []).find((c) => (s.stock[c.commodity] || 0) < c.qty);
      if (short) {
        /* a builder buys what it is short of at its own market, keeping its reserve, as a person would */
        if (w.buysShort && E.ownedBuilding(s, 'market') && s.market) {
          const want = short.qty - (s.stock[short.commodity] || 0);
          let price = Infinity; try { price = Math.ceil(E.priceOf(s, short.commodity).base * (1 + D.rules.market.buySpread)); } catch (e) { /* a good the board cannot price */ }
          if (want > 0 && s.coin >= w.reserve + want * price) yield { a: { kind: 'buy', id: short.commodity, qty: want } };
        }
        const maker = jobs.find((j) => j.variant.outputs.some((o) => o.commodity === short.commodity));
        if (maker) { yield { a: { kind: 'job', id: maker.recipe.id }, always: true }; return; }
      }
    }

    /* 8. otherwise, whatever produces the most value per hour */
    const best = jobs
      .filter((j) => j.variant.outputs.length)
      .map((j) => {
        const gain = j.variant.outputs.reduce((n, o) => n + o.qty * ((D.byId.commodity.get(o.commodity) || {}).baseValue || 0), 0);
        const spend = j.variant.inputs.reduce((n, i) => n + i.qty * ((D.byId.commodity.get(i.commodity) || {}).baseValue || 0), 0);
        return { j, rate: (gain - spend) / j.hours };
      })
      .sort((a, b) => b.rate - a.rate)[0];
    if (best && best.rate > 0) yield { a: { kind: 'job', id: best.j.recipe.id }, always: true };
  }

  /** The move the town would try first, without making it - where a walking bot heads. */
  function intent(s, m) {
    m = m || BASE();
    if (E.remainingEffort(s) <= rest(s, m)) return null;
    const first = wants(s, m).next();
    return first.done ? null : first.value.a;
  }

  /**
   * One move: try what the town wants, best first, through `tryMove(action)`
   * (which returns whether the move was made). Returns true if the bot did
   * something (or stood by a refused move), false when it has nothing left to do.
   * `hand(a)`, if given, is told each move before it is tried, and once with
   * nothing when the day's work is done (the plant cards, plantHand below).
   */
  function step(s, tryMove, m, hand) {
    m = m || BASE();
    if (E.remainingEffort(s) > rest(s, m)) {
      for (const w of wants(s, m)) {
        if (hand) hand(w.a);
        const ok = tryMove(w.a);
        if (ok || w.always) return true;
      }
    }
    if (hand) hand(null);
    return false;
  }

  /** The simulator's way of making a move: straight into the engine, no table. */
  function applyToEngine(s, a) {
    switch (a.kind) {
      case 'job': return E.runJob(s, a.id);
      case 'sell': case 'buy': return E.trade(s, a.id, a.qty, a.kind);
      case 'buy-tool': return E.buyTool(s, a.id, a.size);
      case 'work': return E.workSite(s, a.site, a.hours);
      case 'found': return E.foundSite(s, a.id);
      default: return false;
    }
  }

  /* ------------------------------------------------------------ cards (R-92) */

  const coinIn = (text) => { const m = /(\d+) coin/.exec(text || ''); return m ? Number(m[1]) : 0; };

  /**
   * How a bot answers a card put to it, as a branch number, or null to leave it
   * (a forced choice then lapses the R-83 way, an offer as a pass). One fixed
   * rule (R-92): take an offer the town can pay for when it is short of what the
   * card gives; pass otherwise. A forced choice takes the first branch the town
   * can pay for - Law 10.2.6 read as R-83 settled it - so a bot answers it out
   * loud rather than letting it lapse, and the answer is the same.
   */
  function answer(t, i, c) {
    const s = t.seats[i], town = s.town, w = mindOf(t, i).w, reserve = w.reserve;
    const card = D.raw.events.cards.find((x) => x.id === c.card);
    if (!card) return null;
    if (c.forced) {
      if (card.id === 'frame-breakers') {
        if (town.coin >= 10 * town.unrest) return 1;
        return null; /* the soldiers' branch is worse than paying nothing (R-94): leave it to lapse */
      }
      return 1; /* concede the border, pay the tithe: both always payable */
    }
    const pass = (card.effects.find((fx) => fx.type === 'choice').branches || [0, 0]).length;
    const hungry = foodHeld(town) < foodNeeded(town) * w.foodRounds;
    const spareBeds = E.bedsOf(town) - town.workers - (town.arriving || 0);
    const take = (() => {
      switch (card.id) {
        case 'boar-in-the-fields': return hungry && E.remainingEffort(town) >= 3;
        case 'migrants': return spareBeds >= 2 && (town.stock.grain || 0) >= 4;
        case 'mercenaries-for-hire': return town.coin >= 50 + reserve && (t.lairs || []).some((l) => l.place === s.place);
        case 'master-craftsman': return town.coin >= 30 + reserve && !town.specialists.length && town.workers >= 3;
        case 'smuggling-ring': return town.coin < reserve && town.unrest === 0 && Object.keys(town.stock).length > 0;
        case 'wandering-wizard': return (town.stock['mana-crystal'] || 0) > 0 && !(town.items || []).length;
        case 'mead-run': return (town.stock.mead || 0) + (town.stock.ale || 0) > 0;
        case 'green-man': return !E.ownedBuilding(town, 'inn') && town.coin >= coinIn(card.effects[0].text) + reserve;
        default: return false; /* a ship or an airship's contract: a bot has neither */
      }
    })();
    return take ? 1 : pass;
  }

  /** Every card waiting on seat i, answered through `act`. Returns the number answered. */
  function answerCards(T, t, i, record) {
    let n = 0;
    for (const c of (t.choices || []).filter((x) => x.seat === i)) {
      const pick = answer(t, i, c);
      if (pick === null) continue;
      const a = { kind: 'choose', id: c.id, pick };
      T.act(t, i, a); if (record) record(a); n++;
    }
    return n;
  }

  /* ------------------------------------------------------------ deals (Good to great 5.4) */

  /**
   * What a side of a deal is worth to seat i: every good at its own place's
   * ledger price, no spread (Law 9.1.2 - a deal between players has none), and
   * coin at face value.
   */
  function dealValue(t, i, side) {
    const market = t.markets[t.seats[i].place];
    return Object.entries(side || {}).reduce((n, [k, q]) => n + (Number(q) || 0) * (k === 'coin' ? 1 : E.priceOf({ market }, k).base), 0);
  }

  /**
   * How a computer player answers an offer put to it: one fixed rule. It takes
   * the deal when, at its own board's prices, what it gets is worth at least
   * its temperament's share (dealMargin) of what it gives, it can pay, and
   * paying leaves it its nights of food, its tool money, and whatever its next
   * building is still short of. Otherwise it declines. It never haggles and
   * It makes offers of its own in makeOffers, below.
   */
  function answerOffer(t, i, o) {
    const town = t.seats[i].town, w = mindOf(t, i).w, reserve = w.reserve;
    const pay = o.get || {}, gets = o.give || {};
    if (Object.entries(pay).some(([k, n]) => (k === 'coin' ? town.coin : (town.stock[k] || 0)) < (Number(n) || 0))) return false;
    if (dealValue(t, i, gets) < dealValue(t, i, pay) * w.dealMargin) return false;
    const after = { ...town, stock: { ...town.stock }, coin: town.coin - (Number(pay.coin) || 0) + (Number(gets.coin) || 0) };
    for (const [k, n] of Object.entries(pay)) if (k !== 'coin') after.stock[k] = (after.stock[k] || 0) - Number(n);
    for (const [k, n] of Object.entries(gets)) if (k !== 'coin') after.stock[k] = (after.stock[k] || 0) + Number(n);
    if (foodHeld(after) < Math.min(foodHeld(town), foodNeeded(town) * w.foodRounds)) return false;
    if ((Number(pay.coin) || 0) > 0 && after.coin < Math.min(town.coin, reserve)) return false;
    const goal = nextWanted(town);
    const short = goal ? (D.byId.building.get(goal).cost || []).filter((c) => (town.stock[c.commodity] || 0) <= c.qty).map((c) => c.commodity) : [];
    if (Object.keys(pay).some((k) => short.includes(k))) return false;
    return true;
  }

  /** Every offer waiting on seat i, answered through `act`. Returns the number answered. */
  function answerOffers(T, t, i, record) {
    let n = 0;
    for (const o of t.offers.filter((x) => x.to === i)) {
      const a = { kind: answerOffer(t, i, o) ? 'accept' : 'decline', offer: o.id };
      T.act(t, i, a); if (record) record(a); n++;
    }
    return n;
  }

  /* ------------------------------------------------------------ offers of its own (Good to great 5.4 / 5.6) */

  /**
   * What seat i would put to a neighbour today, as offers: each a deal at its
   * own place's ledger price (no spread, Law 9.1.2), asked for at offerMarkup.
   * The temperament says which kinds it makes - spare food, spare goods, or
   * coin for what its next building is short of - and in what lots. It never
   * looks at what a neighbour holds, and it offers nothing it would need.
   */
  function offerWares(t, i) {
    const s = t.seats[i], town = s.town, w = mindOf(t, i).w, out = [];
    const base = (id) => E.priceOf({ market: t.markets[s.place] }, id).base;
    const ask = (id, qty) => Math.max(1, Math.ceil(qty * base(id) * w.offerMarkup));
    const goal = nextWanted(town), cost = goal ? (D.byId.building.get(goal).cost || []) : [];
    if (w.offersFood) {
      const keep = foodNeeded(town) * w.offerFoodAbove;
      const id = Object.keys(town.stock).filter((k) => { const c = D.byId.commodity.get(k); return c && c.category === 'food' && town.stock[k] > 0; })
        .sort((a, b) => town.stock[b] - town.stock[a] || (a < b ? -1 : 1))[0];
      for (let q = id ? Math.min(w.offerQty, town.stock[id]) : 0; q >= 1; q--) {
        const after = { ...town, stock: { ...town.stock, [id]: town.stock[id] - q } };
        if (foodHeld(after) >= keep) { out.push({ give: { [id]: q }, get: { coin: ask(id, q) } }); break; }
      }
    }
    if (w.offersGoods) {
      const needs = cost.map((c) => c.commodity);
      const id = Object.keys(town.stock).sort().find((k) => {
        const c = D.byId.commodity.get(k);
        return c && c.category !== 'food' && c.category !== 'drink' && c.category !== 'container' && !needs.includes(k) && town.stock[k] > w.goodsKeep;
      });
      if (id) { const q = Math.min(w.offerQty, town.stock[id] - w.goodsKeep); out.push({ give: { [id]: q }, get: { coin: ask(id, q) } }); }
    }
    if (w.offersBuy) {
      const short = cost.find((c) => (town.stock[c.commodity] || 0) < c.qty);
      if (short) {
        const q = Math.min(short.qty - (town.stock[short.commodity] || 0), w.offerQty * 2), price = ask(short.commodity, q);
        if (q > 0 && town.coin - price >= w.reserve) out.push({ give: { coin: price }, get: { [short.commodity]: q } });
      }
    }
    return out;
  }

  /** The goods an offer is about, with the way it points: what it sold, or what it asked for. Coin is the price, never the subject. */
  const wareKey = (give, get) => JSON.stringify([Object.keys(give).filter((k) => k !== 'coin').sort(), Object.keys(get).filter((k) => k !== 'coin').sort()]);

  /**
   * What seat i has learned of each neighbour from how they answered ITS OWN
   * offers (the table's `deals`, which a person sees in their own Deals tab
   * too): for each neighbour and kind of offer, how many it took, and how many
   * it turned down since it last took one. It never looks at a neighbour's
   * stock; a neighbour's answers are all it has.
   */
  function learned(t, i) {
    const seen = {};
    /* only what is recent: what a neighbour holds changes, so an old refusal says little */
    for (const d of (t.deals || []).filter((x) => x.from === i && t.round - x.round <= mindOf(t, i).w.learnMemory)) {
      const r = seen[d.to + ':' + wareKey(d.give, d.get)] = seen[d.to + ':' + wareKey(d.give, d.get)] || { taken: 0, refused: 0 };
      if (d.taken) { r.taken++; r.refused = 0; } else r.refused++;
    }
    return seen;
  }

  /**
   * The neighbours to put a ware to, best first. Without learning, in turn from
   * a place that changes with the day. With it (the `learns` weight), those that
   * have taken this kind of offer before come first, the untried next, and a
   * neighbour that has turned it down `learnPatience` times running (in the last
   * `learnMemory` rounds) is left alone, so a day's offers go where one has been taken before.
   */
  function whomFor(t, i, near, ware, w) {
    const turn = near.map((_, k) => near[(t.round + i + k) % near.length]);
    if (!w.learns) return turn;
    const seen = learned(t, i), key = wareKey(ware.give, ware.get), at = (j) => seen[j + ':' + key] || { taken: 0, refused: 0 };
    return turn.filter((j) => at(j).refused < w.learnPatience).sort((a, b) => at(b).taken - at(a).taken);
  }

  /**
   * A computer player's offers for the day, made through `act`. Each ware goes
   * to up to offerReach neighbours at its own place, taking them in turn from a
   * place that changes with the day, one offer of a good to a neighbour a day.
   * With `opts.computer(j)` it may offer to any neighbour, and a computer
   * player's answer comes at once (`opts.recordFor(j)` keeps it); without, it
   * offers only to a seat that has yet to play its day. Returns the offers made.
   */
  function makeOffers(T, t, i, record, opts) {
    const w = mindOf(t, i).w;
    if (!w.trades || !(w.offersFood || w.offersGoods || w.offersBuy)) return 0;
    const near = t.seats.map((x, j) => j).filter((j) => j !== i && T.canReach(t, i, j) && (opts && opts.computer ? true : j > i));
    if (!near.length) return 0;
    let n = 0;
    for (const ware of offerWares(t, i)) {
      const key = JSON.stringify(Object.keys(ware.give).concat(Object.keys(ware.get)).sort());
      const order = whomFor(t, i, near, ware, w);
      for (let k = 0; k < Math.min(w.offerReach, order.length); k++) {
        const j = order[k];
        if (t.offers.some((o) => o.from === i && o.to === j && JSON.stringify(Object.keys(o.give).concat(Object.keys(o.get)).sort()) === key)) continue;
        const a = { kind: 'offer', to: j, give: ware.give, get: ware.get };
        const r = T.act(t, i, a);
        if (record) record(a);
        if (!r.ok) continue;
        n++;
        if (opts && opts.computer && opts.computer(j)) answerOffers(T, t, j, opts.recordFor ? opts.recordFor(j) : null);
      }
    }
    return n;
  }

  /* ------------------------------------------------------------ a trader */

  /**
   * Where a bot sends a trader, if anywhere: one fixed rule. A light, dear good
   * (the dearest per kilogram it holds) that the far board prices at half as
   * much again as the home board - or any price at all, when the town has no
   * market of its own to sell it in - carried by a porter as far as the porter's
   * back allows, or, on a table that plays every way of carrying, by the way that
   * leaves it best off after its fuel, its upkeep and the vehicle it would buy, from a town of three workers or more with no unrest (so the
   * trader is never the town's last spare hand, R-90), food for a round left
   * behind it, and a market at the far end. Everything it reads is on the
   * table: both boards, its own stockpile.
   */
  function tripPlan(T, t, i) {
    const s = t.seats[i], town = s.town, w = mindOf(t, i).w;
    if (!w.trades) return null;
    if (town.trader || town.workers < 3 || town.unrest > 0) return null;
    const meal = D.raw.transport.trader.meal, perMeal = D.raw.transport.trader.daysPerMeal;
    for (const r of D.raw.places.routes.filter((x) => x.between.includes(s.place))) {
      const to = r.between.find((x) => x !== s.place);
      if (!t.markets[to] || !global.Table.marketAt(t, to)) continue;
      const plans = D.raw.transport.modes.filter((m) => (t.transport ? !T.missing(t, i, m.id, r).length : m.id === 'porter')).map((m) => tripBy(T, t, i, r, to, m, w)).filter(Boolean);
      /* a delivery quest goes before a trade, and the first of two equals is the plainer way */
      plans.sort((a, b) => b.quest - a.quest || b.worth - a.worth);
      if (plans.length) return plans[0].move;
    }
    return null;
  }

  /** One trip of tripPlan's by one mode, with what it would leave the town better off by, or null where the town cannot make it. */
  function tripBy(T, t, i, r, to, mode, w) {
    const s = t.seats[i], town = s.town, meal = D.raw.transport.trader.meal, perMeal = D.raw.transport.trader.daysPerMeal;
    const price = town.vehicles.includes(mode.id) ? 0 : mode.buyCost || 0;
    if (price && town.coin < price + w.reserve) return null;
    const legs = (T.tripLegs(t, i, r.id, mode.id, s.place) || []).length;
    if (!legs) return null;
    const kit = T.tripLoad(mode.id, legs, {}, 0, T.fuelHexes(t, r));
    if (Object.entries(kit.fuel).some(([id, q]) => (town.stock[id] || 0) < q)) return null;
    if ((mode.packaging || []).some((p) => (town.stock[p.commodity] || 0) < p.qty + (kit.fuel[p.commodity] || 0))) return null;
    /* A lair on the road (R-84): a leg that ends on one is met, so the trader goes with an escort or not at all. */
    const lair = lairMet(T, t, i, r, mode.id, s.place);
    const hire = lair ? escortFor(town, lair, w.reserve) : null;
    if (lair && !hire) return null;
    const meals = Math.ceil((2 * legs) / perMeal);
    if ((town.stock[meal] || 0) < meals + foodNeeded(town)) return null;
    const wrap = (mode.packaging || []).reduce((n, p) => n + p.qty * D.byId.commodity.get(p.commodity).massKg, 0);
    const room = mode.capacity - wrap - kit.fuelKg - meals * D.byId.commodity.get(meal).massKg;
    const goods = Object.keys(town.stock).filter((id) => town.stock[id] > 0).map((id) => D.byId.commodity.get(id)).filter((c) => c && c.massKg > 0 && c.massKg <= room && c.category !== 'container')
      .map((c) => {
        /* a town with no market of its own cannot sell at home at all */
        const home = E.ownedBuilding(town, 'market') ? E.priceOf({ market: t.markets[s.place] }, c.id).base : 0;
        const far = E.priceOf({ market: t.markets[to] }, c.id).base;
        return { c, home, far };
      })
      .filter((g) => g.far >= g.home * w.tripMarkup && g.far / g.c.massKg >= 2)
      .sort((a, b) => b.far / b.c.massKg - a.far / a.c.massKg);
    /* a delivery quest it holds goes first (docs/js/quests.js) */
    const quest = global.Quests && global.Quests.wanted(t, i, to);
    if (quest && Object.entries(quest).every(([id, q]) => q * D.byId.commodity.get(id).massKg <= room)) return { quest: 1, worth: -price, move: { kind: 'trip', to, mode: mode.id, load: quest, ...(hire ? { escort: hire } : {}) } };
    const g = goods[0];
    if (!g) return null;
    const keep = g.c.category === 'food' ? foodNeeded(town) : 0;
    const qty = Math.min(Math.floor(room / g.c.massKg), (town.stock[g.c.id] || 0) - keep - (g.c.id === meal ? meals : 0) - (kit.fuel[g.c.id] || 0) - (t.transport ? ((mode.packaging || []).find((p) => p.commodity === g.c.id) || { qty: 0 }).qty : 0));
    if (qty < 2) return null;
    const fuel = Object.entries(kit.fuel).reduce((n, [id, q]) => n + q * E.priceOf({ market: t.markets[s.place] }, id).base, 0);
    return { quest: 0, worth: qty * (g.far - g.home) - price - fuel - (t.transport ? (mode.upkeep || 0) * (2 * legs + 1) : 0), move: { kind: 'trip', to, mode: mode.id, load: { [g.c.id]: qty }, ...(hire ? { escort: hire } : {}) } };
  }

  /** The lair a day leg of this route ends on, going out or coming home, if any: the strongest. */
  function lairMet(T, t, i, route, mode, from) {
    const to = route.between.find((x) => x !== from);
    const met = [];
    for (const [place, at] of [[from, from], [to, to]]) {
      const plan = T.tripLegs(t, i, route.id, mode, at) || [];
      for (const leg of plan.slice(0, -1)) {
        const hex = leg[leg.length - 1];
        for (const l of t.lairs || []) if (l.route === route.id && l.hex === hex && !l.shut) met.push(l);
      }
    }
    return met.sort((a, b) => b.strength - a.strength)[0] || null;
  }

  /** The hireling a bot takes for a lair: the thug if it will fight it, the militiaman if not, and none without an inn or the fee. */
  function escortFor(town, lair, reserve) {
    reserve = reserve === undefined ? BASE().w.reserve : reserve;
    if (!E.ownedBuilding(town, 'inn')) return null;
    const opts = D.rules.hirelings.options;
    const pick = opts.find((h) => h.id === (lair.strength >= 4 ? 'militia' : 'thug'));
    return pick && town.coin >= pick.coinPerJourney + reserve ? pick.id : null;
  }

  /**
   * Road work on the route a bot trades along (R-84): once a trader has been
   * sent that way, and while the town can spare the hours and stone, lay the
   * hex nearest home that nobody has laid, one a day, and found an inn when a
   * lair stands where a leg ends so the next trip can hire an escort. Every
   * move is a Table move; a refusal stops it for the day.
   */
  /**
   * The other end of a neighbour's line or landing (Addendum I, P-116): when
   * rail has reached this town the whole way it builds a rail depot, and when a
   * town the water joins it to has built a dock or a harbour it builds its own,
   * trader or not, buying what it is short of off its own market. Without it no
   * train or boat could ever be sent to a computer player.
   */
  function berthMoves(T, t, i, record) {
    if (!t.transport) return 0;
    const s = t.seats[i], town = s.town, w = mindOf(t, i).w;
    if (foodHeld(town) < foodNeeded(town) * w.foodRounds || town.unrest > 0 || town.sites.length) return 0;
    let n = 0;
    const go = (a) => { const r = T.act(t, i, a); if (record) record(a); n++; return r.ok; };
    const has = (x, id) => E.ownedBuilding(x, id);
    for (const r of D.raw.places.routes) {
      if (!r.between.includes(s.place)) continue;
      const far = r.between.find((x) => x !== s.place), there = t.seats.filter((x, k) => k !== i && x.place === far).map((x) => x.town);
      const rails = T.railsOf(t, r.id), want = [];
      if (rails.length && rails.every((x) => x !== null)) want.push('rail-depot');
      if (r.water && there.some((x) => has(x, 'dock'))) want.push('dock');
      if (r.water && there.some((x) => has(x, 'harbour'))) want.push('harbour');
      const id = want.find((x) => !has(town, x));
      if (!id) continue;
      for (const x of (D.byId.building.get(id).cost || [])) {
        const short = x.qty - (town.stock[x.commodity] || 0);
        if (short > 0 && (!has(town, 'market') || town.coin < w.reserve + 2 * (D.byId.commodity.get(x.commodity).baseValue || 0) * short || !go({ kind: 'buy', id: x.commodity, qty: short }))) return n;
      }
      go({ kind: 'found', id });
      return n;
    }
    return n;
  }

  function roadMoves(T, t, i, record) {
    const s = t.seats[i], town = s.town, w = mindOf(t, i).w, reserve = w.reserve;
    if (!w.trades) return 0;
    /* the route a trader of this town would take: the first that leads to a place with a market of somebody's */
    const route = D.raw.places.routes.find((r) => r.between.includes(s.place) && (() => { const to = r.between.find((x) => x !== s.place); return t.markets[to] && global.Table.marketAt(t, to); })());
    if (!route) return 0;
    let n = 0;
    const go = (a) => { const r = T.act(t, i, a); if (record) record(a); n++; return r.ok; };
    const mode = 'porter';
    if (lairMet(T, t, i, route, mode, s.place) && !E.ownedBuilding(town, 'inn') && !town.sites.some((x) => x.id === 'inn') && town.sites.length < w.sitesAtOnce) {
      go({ kind: 'found', id: 'inn' });
      return n;
    }
    if (town.trader || foodHeld(town) < foodNeeded(town) * w.foodRounds || town.unrest > 0) return n;
    /* a dock, where water joins the two towns and the town has a warehouse to fill a boat from */
    if (t.transport && route.water && E.ownedBuilding(town, 'warehouse') && !E.ownedBuilding(town, 'dock') && !town.sites.some((x) => x.id === 'dock') && town.sites.length < w.sitesAtOnce) {
      go({ kind: 'found', id: 'dock' });
      return n;
    }
    const roads = T.roadsOf(t, route.id);
    const order = route.between[0] === s.place ? roads.map((_, h) => h) : roads.map((_, h) => roads.length - 1 - h);
    const h = order.find((x) => roads[x] === null);
    if (h === undefined || !E.findTool(town, 'shovel')) return n;
    const c = T.roadCost(route.ground[h]);
    if (E.remainingEffort(town) < c.hours + 2) return n;
    /* the stone comes off the town's own market when it is short, as a person would buy it, keeping the reserve */
    for (const x of c.stone) {
      const short = x.qty - (town.stock[x.commodity] || 0);
      if (short > 0 && (!E.ownedBuilding(town, 'market') || town.coin < reserve + 2 * (D.byId.commodity.get(x.commodity).baseValue || 0) * short || !go({ kind: 'buy', id: x.commodity, qty: short }))) return n;
    }
    go({ kind: 'lay', route: route.id, hex: h + 1 });
    return n;
  }

  /**
   * What a trader who came by barge, ship or train takes home (Law 9.7, the
   * freight at a dock, a harbour or a depot): the good the home board pays most
   * over the far price for, a quarter more at least since both boards roll again
   * on the way, of the kinds this player sells, as much as there is, the pack's
   * coin buys, the hold carries and the stores at home have room for.
   */
  function freightHome(T, t, i) {
    const s = t.seats[i], town = s.town, tr = town.trader, w = mindOf(t, i).w, freight = global.Table.freightAt(t, tr);
    if (!freight || !E.ownedBuilding(town, 'market')) return null;
    const there = { market: t.markets[tr.at], buildings: [{ id: 'market' }], specialists: town.specialists, freight };
    const kg = (id) => D.byId.commodity.get(id).massKg;
    const inPack = Object.entries(tr.pack.stock).reduce((n, [id, q]) => n + q * kg(id), tr.pack.coin * D.rules.currency.massKgEach);
    const room = Math.min(D.raw.transport.modes.find((m) => m.id === tr.mode).capacity - inPack, E.capacity(town) - E.usedKg(town) - inPack);
    const best = D.commodities.filter((c) => E.isSeated(there.market, c.id) && E.isSeated(t.markets[s.place], c.id) && (c.category === 'food' || (w.sellsGoods && c.category !== 'container' && c.category !== 'drink')))
      .map((c) => ({ c, buy: E.quote(there, c.id, 1, 'buy'), sell: E.quote({ ...town, market: t.markets[s.place] }, c.id, 1, 'sell') }))
      .filter((g) => g.buy > 0 && g.sell >= g.buy * 1.25)
      .sort((a, b) => b.sell / b.buy - a.sell / a.buy)[0];
    if (!best) return null;
    const qty = Math.min((there.market.stock[best.c.id] || 0) + E.freightLeft(there, best.c.id), Math.floor(tr.pack.coin / (best.buy + 1)), Math.floor(room / best.c.massKg));
    return qty > 0 ? { kind: 'buy', id: best.c.id, qty, at: tr.at } : null;
  }

  /** A trader at the far place sells its whole pack there, takes home freight worth carrying, and sets off home. */
  function traderMoves(T, t, i, record) {
    const town = t.seats[i].town, tr = town.trader;
    let n = 0;
    const go = (a) => { const r = T.act(t, i, a); if (record) record(a); n++; return r.ok; };
    if (tr && tr.at !== null) {
      for (const [id, q] of Object.entries(tr.pack.stock)) if (q > 0) go({ kind: 'sell', id, qty: q, at: tr.at });
      /* nothing is bought while a storm keeps the trader in port: it would be sold back at a loss the next day */
      const held = global.TableEvents.stoppedBy(t, tr.mode, D.raw.places.routes.find((r) => r.id === tr.route));
      const wares = held ? null : freightHome(T, t, i);
      if (wares) go(wares);
      go({ kind: 'return' });
    } else if (!tr && E.remainingEffort(town) >= 2) {
      const plan = tripPlan(T, t, i);
      if (plan) go(plan);
    }
    return n;
  }

  /**
   * A whole day for seat i at a table, made at once: cards answered, a trader
   * sent or brought home, every move through Table.act, then a pass.
   * `record(action)` is told about each move the table accepted or refused, so
   * a game kept as its moves can play it again. Returns the number of moves made.
   */
  /**
   * Magic (Law 13, docs/js/arcana.js), the way a careful player uses it: a hero at
   * home mends what is hurt or worn with the mana it holds, the town drinks the
   * potion that answers a trouble it has now (unrest, a sickness, a worker's day),
   * and a town that can brew keeps one Healing Draught by it against the next
   * plague. Every move is a Table move, refused like anybody's.
   */
  function magicMoves(T, t, i, record) {
    const s = t.seats[i], town = s.town, h = s.hero, AR = global.Arcana;
    if (!AR) return 0;
    let n = 0;
    const go = (a) => { const r = T.act(t, i, a); if (record) record(a); n++; return r.ok; };
    const can = (kind, id) => (AR.offer(t, i).find((x) => x.kind === kind && x.id === id) || {}).can;
    if (h && !h.fallen && global.Heroes.home(t, i) && h.castRound !== t.round) {
      const sick = (town.modifiers || []).some((m) => m.dieStep < 0 && m.from && D.byId.card && D.byId.card.get(m.from));
      const worn = (town.sites || []).some((x) => x.repair && x.points < x.need) || (town.tools || []).some((x) => x.max && x.wear * 2 >= x.max);
      if (can('spell', 'cleanse') && (h.health < h.box.health || sick)) go({ kind: 'hero', do: 'cast', spell: 'cleanse' });
      else if (can('spell', 'mend-stone') && worn) go({ kind: 'hero', do: 'cast', spell: 'mend-stone' });
      /* Mana that will blow away tonight (the dawn's, with no talisman to keep it) is spent on the cheapest thing that helps: Kindle saves a batch's fuel. */
      else if (h.mana > AR.room(t, h) && can('spell', 'kindle') && (town.buildings || []).some((b) => D.recipes.some((r) => r.fuel && r.site && r.site.building === b.id))) go({ kind: 'hero', do: 'cast', spell: 'kindle', on: 'fuel' });
    }
    /* Mana in a bottle (P-84): a Wellspring Draught is brewed from arcane herbs when the hero has room to keep what it gives, and drunk at home. */
    if (h && !h.fallen && global.Heroes.home(t, i)) {
      const well = D.raw.items.items.find((x) => x.id === 'potion-wellspring');
      if (well && (town.items || []).includes(well.id) && AR.room(t, h) - h.mana >= well.play.n) go({ kind: 'hero', do: 'quaff', id: well.id });
      const job = E.jobs(town).find((j) => j.recipe.brews);
      if (well && job && !(town.items || []).includes(well.id) && AR.room(t, h) - h.mana >= well.play.n && job.blockers.every((b) => /brew <id>/.test(b)) &&
          [...job.recipe.inputs, ...well.inputs].every((c) => (town.stock[c.commodity] || 0) >= c.qty) && E.remainingEffort(town) >= well.effortHours + 4) go({ kind: 'brew', id: well.id });
    }
    const holds = (id) => (town.items || []).includes(id);
    const sick = (town.modifiers || []).some((m) => m.dieStep < 0 && m.from && D.byId.card && D.byId.card.get(m.from));
    if (holds('potion-forbearance') && town.unrest > 0) go({ kind: 'potion', id: 'potion-forbearance' });
    if (holds('potion-physic') && sick) go({ kind: 'potion', id: 'potion-physic' });
    for (const id of ['potion-crew', 'potion-vigour', 'potion-toil']) if (holds(id)) go({ kind: 'potion', id });
    /* one Healing Draught kept by, against the next plague (tableevents.js spends it for the town) */
    const brew = E.jobs(town).find((j) => j.recipe.brews);
    const heal = D.raw.items.items.find((x) => x.id === 'potion-healing');
    if (brew && heal && !holds('potion-healing') && brew.blockers.every((b) => /brew <id>/.test(b)) &&
        [...brew.recipe.inputs, ...heal.inputs].every((c) => (town.stock[c.commodity] || 0) >= c.qty) && E.remainingEffort(town) >= heal.effortHours + 2) {
      go({ kind: 'brew', id: heal.id });
    }
    return n;
  }

  /* ------------------------------------------------------------ plants (Law 18, P-119) */

  /**
   * Whether computer players use the plant cards at this table: only at a table
   * set with them, and only when components.json world.botany.bots says so
   * (?plantbots=on|off is one screen's own answer). Off, a computer player makes
   * the moves it always made, to the letter.
   */
  function plantsOn(t) {
    const X = global.Botany, w = (D.raw.components.world || {}).botany || {};
    const q = /[?&]plantbots=(on|off)\b/.exec((global.location && global.location.search) || '');
    return !!(t.botany && X && X.deck()) && (q ? q[1] === 'on' : !!w.bots);
  }

  /** A number from 0 to 1 fixed by the game's seed, the seat and what is asked: a computer player's own whim, and no die. */
  function whim(t, i, ...what) {
    let h = 2166136261 >>> 0; const s = [t.seed, 'bot-plants', i, ...what].join('|');
    for (let k = 0; k < s.length; k++) { h ^= s.charCodeAt(k); h = Math.imul(h, 16777619) >>> 0; }
    h ^= h >>> 15; h = Math.imul(h, 0x2c1b3c6d) >>> 0; h ^= h >>> 12; h = Math.imul(h, 0x297a2d39) >>> 0; h ^= h >>> 15;
    return (h >>> 0) / 4294967296;
  }

  /** The plant a computer player walks up to: any that grows where it stands and it has no card for. Not the best one: it takes what it meets. */
  function plantMet(t, i) {
    const X = global.Botany;
    return D.raw.flora.species.filter((sp) => !X.findWhy(t, i, sp.id)).map((sp) => sp.id).sort((a, b) => whim(t, i, a) - whim(t, i, b))[0] || null;
  }

  /** A held plant worth putting in the ground: it grows here, it will not run wild, and a tree waits until there are the two a wood needs. */
  function plantToGrow(t, i) {
    const X = global.Botany, seat = t.seats[i], b = X.bag(seat);
    const dry = (seat.town.stock.water || 0) < X.deck().play.plantWater; /* water is the last thing asked for, and it can be drawn */
    const good = b.found.filter((id) => { const f = X.fate(t, i, id), why = X.plantWhy(t, i, id); return (!why || (dry && /water\.$/.test(why))) && f.grows && !f.wild; });
    const trees = good.filter((id) => X.species(id).kind === 'tree');
    const begun = (seat.town.woods || []).some((w) => w.planted && w.slots.some((x) => x < 0)) && b.planted.some((x) => x.alive && X.species(x.id).kind === 'tree');
    const alone = begun && b.planted.filter((x) => x.alive && X.species(x.id).kind === 'tree').length < D.raw.flora.woods.seedTrees;
    if (trees.length && (alone || trees.length >= D.raw.flora.woods.seedTrees)) return trees[0];
    return good.find((id) => X.species(id).kind === 'shrub') || null;
  }

  /** The held card that helps the move `a` it is about to make, or null. One plant a round, so nothing once it is spent. */
  function plantFor(t, i, a) {
    const X = global.Botany;
    if (!a || X.usedToday(t, i)) return null;
    return X.bag(t.seats[i]).found.find((id) => {
      const e = X.read(X.cardOf(id).effect);
      if (a.kind === 'job') return e.job === a.id;
      if (a.kind === 'sell') return e.sell && (e.sell === 'any' || e.sell === a.id || X.goodId(e.sell) === a.id);
      return a.kind === 'work' && e.do === 'build';
    }) || null;
  }

  /** The end of a day with no plant used: a card that still does something now. */
  function plantLeft(t, i) {
    const X = global.Botany, s = t.seats[i], town = s.town, h = s.hero;
    if (X.usedToday(t, i)) return null;
    const does = {
      unrest: () => town.unrest > (town.thralls || []).reduce((n, x) => n + x.unrest, 0),
      build: () => town.sites.some((x) => x.points < x.need),
      mend: () => town.tools.some((x) => x.wear > 0),
      take: () => true,
      hunger: () => !!h && h.hunger > 0,
      thirst: () => !!h && h.thirst > 0,
    };
    for (const k of Object.keys(does)) {
      const id = does[k]() && X.bag(s).found.find((x) => X.read(X.cardOf(x).effect).do === k);
      if (id) return id;
    }
    return null;
  }

  /**
   * A computer player's morning with the plant cards, by the same moves a person
   * makes (docs/js/botany.js). A fed town with an hour to spare goes out for a
   * plant every plantEvery days (one that rests, less often) until it holds plantsKept; it names it by picking
   * one of three, right namesRight of the time, for the gold leaf and nothing
   * else; it puts in the ground only what will grow and will not run wild; and it
   * turns a card that calms the town as soon as there is unrest. The rest of the
   * day's use is `plantHand`, below.
   */
  function plantMoves(T, t, i, record) {
    if (!plantsOn(t)) return 0;
    const X = global.Botany, s = t.seats[i], town = s.town, m = mindOf(t, i), w = m.w, b = X.bag(s);
    let n = 0;
    const go = (a) => { const r = T.act(t, i, { kind: 'plant', ...a }); if (record) record({ kind: 'plant', ...a }); n++; return r.ok; };
    const calm = town.unrest > 0 && !X.usedToday(t, i) && b.found.find((id) => X.read(X.cardOf(id).effect).do === 'unrest');
    if (calm && town.unrest > (town.thralls || []).reduce((k, x) => k + x.unrest, 0)) go({ do: 'use', id: calm });
    if (foodHeld(town) < foodNeeded(town)) return n; /* tonight's supper first */
    const spare = () => E.remainingEffort(town) - rest(town, m);
    const p = X.deck().play;
    if (b.found.length < w.plantsKept && t.round - b.at >= Math.round(w.plantEvery / Math.max(0.1, w.hours)) && spare() > p.findHours) {
      const id = plantMet(t, i);
      if (id) go({ do: 'find', id, leaf: whim(t, i, 'name', id) < w.namesRight });
    }
    if (b.planted.length < w.plantsGrown && spare() > p.plantHours) {
      const id = plantToGrow(t, i);
      /* the water for it: drawn if it has a well, else a flask off its own market, keeping its reserve */
      const need = p.plantWater - (town.stock.water || 0);
      if (id && need > 0) {
        const well = E.jobs(town).find((j) => j.recipe.id === 'draw-water' && j.runnable && spare() > p.plantHours + j.hours);
        const a = well ? { kind: 'job', id: well.recipe.id } : E.ownedBuilding(town, 'market') && town.coin >= w.reserve + 4 * (D.byId.commodity.get('water').baseValue || 1) * need ? { kind: 'buy', id: 'water', qty: need } : null;
        if (a) { T.act(t, i, a); if (record) record(a); n++; }
      }
      if (id && !X.plantWhy(t, i, id)) go({ do: 'plant', id });
    }
    return n;
  }

  /**
   * The other half: a hand on the cards while the day's work goes on. Called with
   * the move it is about to make, it first turns the card that helps it; called
   * with none, at the end of the day, a card that does something on its own.
   */
  function plantHand(t, i, act) {
    if (!plantsOn(t)) return null;
    return (a) => { const id = a ? plantFor(t, i, a) : plantLeft(t, i); return id ? act({ kind: 'plant', do: 'use', id }) : false; };
  }

  /** A computer player's whole move at its table: `step`, with a plant card turned first where one helps. */
  function stepAt(t, i, act) {
    return step(t.seats[i].town, act, mindOf(t, i), plantHand(t, i, act));
  }

  function playDay(T, t, i, record, opts) {
    const s = t.seats[i];
    let n = 0;
    if (t.phase === 'actions' && !s.done) n += answerOffers(T, t, i, record) + answerCards(T, t, i, record) + (global.Quests ? global.Quests.botMoves(T, t, i, record) : 0) + traderMoves(T, t, i, record) + magicMoves(T, t, i, record) + makeOffers(T, t, i, record, opts) + berthMoves(T, t, i, record) + roadMoves(T, t, i, record) + plantMoves(T, t, i, record);
    for (let guard = 0; guard < 60 && t.phase === 'actions' && !s.done; guard++) {
      const made = stepAt(t, i, (a) => { const r = T.act(t, i, a); if (record) record(a); n++; return r.ok; });
      if (!made) break;
    }
    if (t.phase === 'actions' && !s.done) { n += answerCards(T, t, i, record); T.act(t, i, { kind: 'pass' }); if (record) record({ kind: 'pass' }); }
    return n;
  }

  global.Bots = { plantsOn, plantMoves, plantHand, stepAt, magicMoves, BUILD_ORDER, FOOD_JOBS, mind, mindOf, characterOf, foodHeld, foodNeeded, wants, intent, step, applyToEngine, answer, answerCards, dealValue, answerOffer, answerOffers, offerWares, learned, whomFor, makeOffers, tripPlan, traderMoves, roadMoves, lairMet, escortFor, playDay };
})(typeof window !== 'undefined' ? window : globalThis);
