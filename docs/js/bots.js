/*
 * game1 bots - a computer player's fixed strategy (ROADMAP step 6, design note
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
  function* wants(s) {
    const jobs = E.jobs(s).filter((j) => j.runnable);
    /* Aim for a round of slack, not break-even: spoilage and a bad forage roll eat any thinner margin. */
    const hungry = foodHeld(s) < foodNeeded(s) * 2;

    /* 1. sow before eating the seed: one grain in the ground returns six. */
    const sow = jobs.find((j) => j.recipe.id === 'sow-grain');
    if (sow && (s.stock.grain || 0) >= 1) { yield { a: { kind: 'job', id: sow.recipe.id }, always: true }; return; }

    /* 2. nobody starves if it can be helped */
    if (hungry) {
      const food = FOOD_JOBS.map((id) => jobs.find((j) => j.recipe.id === id)).find(Boolean);
      if (food) { yield { a: { kind: 'job', id: food.recipe.id }, always: true }; return; }
    }

    /* 3. sell the surplus: without an income the whole mid-game cannot be bought. */
    if (E.ownedBuilding(s, 'market') && foodHeld(s) > foodNeeded(s) * 3) {
      const spare = Object.keys(s.stock).find((id) => {
        const c = D.byId.commodity.get(id);
        return c && c.category === 'food' && s.stock[id] > foodNeeded(s) * 2;
      });
      if (spare) yield { a: { kind: 'sell', id: spare, qty: 2 } };
    }

    /* 4. replace the tools that actually gate the early game */
    const wantsTool = ['axe', 'shovel'].find((id) => !E.findTool(s, id));
    if (wantsTool && E.ownedBuilding(s, 'market') && s.coin >= 40) yield { a: { kind: 'buy-tool', id: wantsTool, size: 'small' } };

    /* 5. finish what has been started */
    const site = s.sites.find((x) => x.points < x.need);
    if (site) yield { a: { kind: 'work', site: site.uid, hours: Math.min(3, E.remainingEffort(s)) } };

    /* 6. start the next thing on the wish list */
    if (s.sites.length < 2) {
      const wanted = nextWanted(s);
      if (wanted) yield { a: { kind: 'found', id: wanted } };
    }

    /* 7. make what the next building is short of - a greedy value rule never
          makes an intermediate good, so the mid-game would never open. */
    const goal = nextWanted(s);
    if (goal) {
      const short = (D.byId.building.get(goal).cost || []).find((c) => (s.stock[c.commodity] || 0) < c.qty);
      if (short) {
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
  function intent(s) {
    if (E.remainingEffort(s) <= 0) return null;
    const first = wants(s).next();
    return first.done ? null : first.value.a;
  }

  /**
   * One move: try what the town wants, best first, through `tryMove(action)`
   * (which returns whether the move was made). Returns true if the bot did
   * something (or stood by a refused move), false when it has nothing left to do.
   */
  function step(s, tryMove) {
    if (E.remainingEffort(s) <= 0) return false;
    for (const w of wants(s)) {
      const ok = tryMove(w.a);
      if (ok || w.always) return true;
    }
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

  /**
   * A whole day for seat i at a table, made at once: every move through
   * Table.act, then a pass. `record(action)` is told about each move the table
   * accepted or refused, so a game kept as its moves can play it again.
   * Returns the number of moves made.
   */
  function playDay(T, t, i, record) {
    const s = t.seats[i];
    let n = 0;
    for (let guard = 0; guard < 60 && t.phase === 'actions' && !s.done; guard++) {
      const made = step(s.town, (a) => { const r = T.act(t, i, a); if (record) record(a); n++; return r.ok; });
      if (!made) break;
    }
    if (t.phase === 'actions' && !s.done) { T.act(t, i, { kind: 'pass' }); if (record) record({ kind: 'pass' }); }
    return n;
  }

  global.Bots = { BUILD_ORDER, FOOD_JOBS, foodHeld, foodNeeded, wants, intent, step, applyToEngine, playDay };
})(typeof window !== 'undefined' ? window : globalThis);
