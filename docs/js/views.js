/*
 * Browsing views. Every view is a function that returns a DOM node; app.js
 * decides which one is on screen and owns the detail drawer.
 */
(function (global) {
  'use strict';

  const { el, pill, titleize } = global.UI;
  const D = global.GameData;
  const R = D.rules;

  /* Strength is the carrying limit as well as the swinging one, so kilograms are
     derived here rather than stored anywhere: rules.json owns the factor and
     every card, table and drawer in the game multiplies by the same one. */

  let open = () => {};           // set by app.js — opens the detail drawer
  const setOpener = (fn) => { open = fn; };
  /* A transport mode's pace and costs live in travel.json under the same id (or the id it `travels` as). */
  const travelOf = (m) => ((D.raw.travel && D.raw.travel.modes && D.raw.travel.modes.list) || []).find((t) => t.id === (m.travels || m.id));

  const state = { filters: {} };

  /* ------------------------------------------------------------ fragments */

  /* A good's picture: docs/art/icons/commodity-<id>.svg, which tools/build-icons.mjs draws from the good's own icon in
     data/commodities.json - the same picture its token, its ledger column and the 3D world's stockpile show. */
  function goodPic(c, size, cls) {
    return c && c.icon ? el('img.gic' + (cls ? '.' + cls : ''), { src: `art/icons/commodity-${c.id}.svg`, alt: '', width: size, height: size, loading: 'lazy' }) : null;
  }

  function token(commodityId, qty, kind) {
    const c = D.byId.commodity.get(commodityId);
    return el('button.token' + (kind ? '.' + kind : ''), { type: 'button', onclick: (e) => { e.stopPropagation(); open('commodity', commodityId); } }, [
      qty !== undefined && qty !== null ? el('span.qty', String(qty)) : null,
      goodPic(c, 18),
      c ? c.name : titleize(commodityId),
    ]);
  }

  function effortToken(hours) {
    return el('span.token.effort', `${hours}h`);
  }

  /** inputs → outputs, the way the rulebook will print it. */
  function flow(recipe, variant) {
    const v = variant || D.variants(recipe)[0];
    const left = [];
    left.push(effortToken(recipe.effortHours || 0));
    if (recipe.tool) {
      left.push(el('button.token.tool', { type: 'button', onclick: (e) => { e.stopPropagation(); open('tool', recipe.tool); } }, D.name('tool', recipe.tool)));
    }
    v.inputs.forEach((i) => left.push(token(i.commodity, i.qty)));
    const fuel = D.fuelOptions(recipe);
    if (fuel.length) left.push(el('span.token', `fuel: ${fuel.map((f) => f.label).join(' / ')}`));

    const right = v.outputs.map((o) => token(o.commodity, o.qty, 'out'));
    if (!right.length && recipe.buildPointsPerHour) right.push(el('span.token.out', `${recipe.buildPointsPerHour} build-pts/h`));
    if (!right.length && recipe.rollTable) right.push(el('span.token.out', 'roll table'));
    if (!right.length && recipe.cropStage) right.push(el('span.token.out', `${D.name('commodity', recipe.cropStage)} crop`));

    return el('div.flow', [
      left,
      right.length ? el('span.arrow', '→') : null,
      right,
      recipe.maturationRounds ? pill(`+${recipe.maturationRounds} rounds`, 'warn') : null,
    ]);
  }

  function cardNode(title, subtitle, pills, onclick) {
    return el('button.card', { type: 'button', onclick }, [
      el('div.card-head', [el('span.card-title', title)]),
      subtitle ? el('div.card-sub', subtitle) : null,
      pills && pills.length ? el('div.card-meta', pills) : null,
    ]);
  }

  /**
   * A rendered plate as a thumbnail, or nothing if the plate is not drawn yet.
   *
   * A plate is a whole drawn page and a thumbnail is a window on it, so this is
   * a crop, not a squeeze: docs/js/framing.js places the image so that what the
   * window holds is the subject — the same crop the printed card takes. The
   * window's shape is set here rather than in the stylesheet because the
   * placement is computed from it, and a rule in app.css that quietly disagreed
   * would slide the subject back out of frame.
   */
  function plateThumb(plate, alt, aspect) {
    if (!plate) return null;
    const shape = aspect || 5 / 4;
    const place = D.artPlacement(plate, shape);
    const pc = (n) => n.toFixed(3) + '%';
    return el('div.card-art', { style: `aspect-ratio:${shape}` }, [
      el('img', {
        src: plate.file, alt: alt || '', loading: 'lazy',
        style: `width:${pc(place.width)};height:${pc(place.height)};left:${pc(place.left)};top:${pc(place.top)}`,
      }),
    ]);
  }

  /** The plate at drawer size — whole, because there is room for the whole page. */
  function plateFull(plate, alt) {
    return plate ? el('img.plate', { src: plate.file, alt: alt || '', loading: 'lazy' }) : null;
  }

  /** A deck card: plate on top, then title, sub and pills. */
  function deckCard(kind, entity, subtitle, pills) {
    return el('button.card.deck-card', { type: 'button', onclick: () => open(kind, entity.id) }, [
      plateThumb(D.art(kind, entity), entity.name),
      el('div.card-head', [el('span.card-title', entity.name), el('span.card-code', entity.cardCode)]),
      subtitle ? el('div.card-sub', subtitle) : null,
      pills && pills.length ? el('div.card-meta', pills.filter(Boolean)) : null,
    ]);
  }

  function filterBar(key, options, onChange, current) {
    return el('div.toolbar', options.map((opt) =>
      el('button.chip', {
        type: 'button',
        'aria-pressed': (current || 'all') === opt.id,
        onclick: () => onChange(opt.id),
      }, opt.label)
    ));
  }

  function pageHead(title, blurb) {
    return el('div.page-head', [el('h2', title), blurb ? el('p', blurb) : null]);
  }

  /** Generic "filter chips + card grid" page used by most collections. */
  function collectionPage(config) {
    const { title, blurb, items, categories, categoryOf, render, key, query } = config;
    const current = state.filters[key] || 'all';
    const options = [{ id: 'all', label: `All (${items.length})` }].concat(
      categories.map((c) => ({ id: c.id, label: `${c.name} (${items.filter((i) => categoryOf(i) === c.id).length})` }))
    );
    const visible = items
      .filter((i) => current === 'all' || categoryOf(i) === current)
      .filter((i) => UI.matches(i, query));

    return el('div', [
      pageHead(title, blurb),
      categories.length ? filterBar(key, options, (id) => { state.filters[key] = id; global.App.render(); }, current) : null,
      visible.length
        ? el('div.grid', visible.map(render))
        : el('p.empty', 'Nothing matches that filter.'),
    ]);
  }

  /* --------------------------------------------------------------- views */

  const views = {};

  views.overview = function () {
    const counts = [
      ['Commodities', D.commodities.length, 'commodities'],
      ['Recipes', D.recipes.length, 'recipes'],
      ['Buildings', D.buildings.length, 'buildings'],
      ['Tools', D.tools.length, 'tools'],
      ['Events', D.cards.length, 'events'],
      ['Items', D.items.length, 'items'],
    ];

    const deepest = D.commodities
      .map((c) => ({ c, tier: D.tierOf(c.id), effort: D.effortToProduce(c.id) }))
      .sort((a, b) => b.tier - a.tier || b.effort - a.effort)
      .slice(0, 8);

    return el('div', [
      pageHead('game1', 'A settlement-and-economy game for the table, with a digital twin. Everything on these pages is generated from data/*.json — change a number there and this whole explorer changes with it.'),
      el('div.stat-row', counts.map(([label, n, tab]) =>
        el('button.stat', { type: 'button', style: 'cursor:pointer;text-align:left', onclick: () => global.App.go(tab) }, [
          el('div.stat-label', label), el('div.stat-value', String(n)),
        ])
      )),
      el('div.cols', [
        el('div.panel', [
          el('h3', 'The round'),
          el('ol', { style: 'margin:0;padding-left:20px' }, R.round.phases.map((p) =>
            el('li', { style: 'margin-bottom:6px' }, [el('strong', p.name), ' — ', el('span', { style: 'color:var(--ink-soft)' }, p.summary)])
          )),
        ]),
        el('div.panel', [
          el('h3', 'The core loop in one paragraph'),
          el('p.prose', 'Workers live in houses. Each round every worker rolls a die and the pips are hours of effort. You spend those hours on jobs: felling trees, digging clay, minding a furnace, putting up a building. Jobs need a site, usually a tool, and usually an input commodity. At the end of the round everyone has to eat, and anything you could not feed turns into unrest.'),
          el('p.prose', 'Everything else — trade, rail, war, magic — is a way of getting more hours, better hours, or more out of each hour.'),
        ]),
      ]),
      el('div.panel', [
        el('h3', 'Longest production chains', el('span.count', 'depth of the tree behind one unit')),
        el('div.table-wrap', el('table', [
          el('thead', el('tr', [el('th', 'Commodity'), el('th.num', 'Tier'), el('th.num', 'Effort/unit'), el('th.num', 'Value'), el('th.num', 'Value/slot')])),
          el('tbody', deepest.map(({ c, tier, effort }) =>
            el('tr', { style: 'cursor:pointer', onclick: () => open('commodity', c.id) }, [
              el('td', c.name), el('td.num', String(tier)), el('td.num', effort.toFixed(1)),
              el('td.num', String(c.baseValue)), el('td.num', D.valueDensity(c).toFixed(1)),
            ])
          )),
        ])),
      ]),
    ]);
  };

  views.commodities = function (query) {
    return collectionPage({
      key: 'commodities', query,
      title: 'Commodities',
      blurb: 'Storable, tradeable goods. Each unit has a weight in kilograms, which counts against a stockpile, a hold or a back; value is what one unit fetches at price band 1.0 before the market takes its cut. '
        + 'Every one of them is one of four kinds of good — staple, perishable, finite or sought — and that is what its price does between rounds, and what happens to it in your hands at the end of one.',
      items: D.commodities,
      categories: D.categories.commodity,
      categoryOf: (c) => c.category,
      render: (c) => cardNode(
        [goodPic(c, 30, 'big'), c.name],
        c.notes || c.summary || `${UI.plural(D.producersOf(c.id).length, 'way')} to make it, ${UI.plural(D.consumersOf(c.id).length, 'use')}.`,
        [
          pill(`${c.baseValue}${R.currency.symbol}`, 'accent'),
          pill(UI.kg(c.massKg)),
          pill(`tier ${D.tierOf(c.id)}`),
          c.pricing ? pill(D.byId.pricing.get(c.pricing)?.name || c.pricing) : null,
          c.perishRounds ? pill(`perishes ${c.perishRounds}r`, 'warn') : null,
        ].filter(Boolean),
        () => open('commodity', c.id)
      ),
    });
  };

  views.recipes = function (query) {
    const current = state.filters.recipes || 'all';
    const cats = D.categories.recipe;
    const options = [{ id: 'all', label: `All (${D.recipes.length})` }].concat(
      cats.map((c) => ({ id: c.id, label: `${c.name} (${D.recipes.filter((r) => r.category === c.id).length})` }))
    );
    const visible = D.recipes
      .filter((r) => current === 'all' || r.category === current)
      .filter((r) => UI.matches(r, query));

    return el('div', [
      pageHead('Recipes', 'Every job a worker can be allocated to. Hours are per batch; a bigger tool multiplies the output, not the hours.'),
      filterBar('recipes', options, (id) => { state.filters.recipes = id; global.App.render(); }, current),
      el('div.grid.wide', visible.map((r) =>
        el('button.card', { type: 'button', onclick: () => open('recipe', r.id) }, [
          el('div.card-head', [
            el('span.card-title', r.name),
            pill(D.categories.recipe.find((c) => c.id === r.category)?.name || r.category),
          ]),
          flow(r),
          el('div.card-sub', siteText(r)),
        ])
      )),
    ]);
  };

  function siteText(recipe) {
    const s = recipe.site || {};
    const bits = [];
    if (s.building) bits.push(D.name('building', s.building));
    if (s.orBuilding) bits.push('or ' + D.name('building', s.orBuilding));
    if (s.terrain) bits.push(s.terrain.map((t) => D.name('terrain', t)).join(' / '));
    if (s.deposit) bits.push('on a ' + D.name('deposit', s.deposit));
    if (s.constructionSite) bits.push('any construction site');
    if (s.figure) bits.push(D.name('figure', s.figure) + ' on the board');
    if (recipe.specialist) bits.push('needs a ' + D.name('profession', recipe.specialist));
    return bits.join(' · ') || 'anywhere';
  }

  views.buildings = function (query) {
    return collectionPage({
      key: 'buildings', query,
      title: 'Buildings',
      blurb: 'Cost is paid when the site is founded; build-points are hours of construction work. Worker slots cap how many people can work there in one round.',
      items: D.buildings,
      categories: D.categories.building,
      categoryOf: (b) => b.category,
      render: (b) => cardNode(
        b.name,
        b.summary,
        [
          pill(`${b.buildPoints} pts`, 'accent'),
          b.workerSlots ? pill(`${b.workerSlots} slots`) : null,
          b.housing ? pill(`+${b.housing} workers`, 'good') : null,
          b.storage ? pill(`${UI.kg(b.storage)} storage`) : null,
          b.tier ? pill(`T${b.tier}`) : null,
        ].filter(Boolean),
        () => open('building', b.id)
      ),
    });
  };

  views.tools = function (query) {
    const visible = D.tools.filter((t) => UI.matches(t, query));
    return el('div', [
      pageHead('Tools', 'Tools gate recipes and wear out. Every hour of effort spent with a tool costs it one wear point; when the track empties, the tool is gone.'),
      el('div.grid.wide', visible.map((t) =>
        el('button.card', { type: 'button', onclick: () => open('tool', t.id) }, [
          el('div.card-head', [el('span.card-title', t.name), pill(t.family)]),
          el('div.card-sub', t.summary),
          el('div.card-meta', [
            pill(`${t.baseWear} wear`, 'accent'),
            pill(`${t.craft.effortHours}h to make`),
            pill(`at the ${D.name('building', t.madeAt)}`),
          ]),
          el('div.card-meta', t.enables.map((r) => pill(D.name('recipe', r)))),
        ])
      )),
    ]);
  };

  views.terrain = function (query) {
    const visible = D.terrains.filter((t) => UI.matches(t, query));
    return el('div', [
      pageHead('Terrain & the board', 'Tiles decide what can be built, what it costs to cross, and what might be buried underneath.'),
      /* Ground is also a thing you print. A mini-map is one hex of this terrain
         opened out onto A4 for pieces to stand on, and the print page asks which
         ground before it puts anything on paper - so the sheets are one click
         from the ground they are of, rather than only from the nav tray. */
      el('div.flow', { style: 'margin-bottom:6px' }, [
        el('a.btn', { href: 'minimaps/print.html' }, 'Print a mini-map sheet'),
        el('a.btn.small', { href: 'minimaps/index.html' }, 'All the sheets'),
        el('a.btn.small', { href: 'map/index.html' }, 'The map'),
      ]),
      el('div.grid.wide', visible.map((t) =>
        el('button.card', { type: 'button', onclick: () => open('terrain', t.id) }, [
          el('div.card-head', [
            el('span.card-title', [
              el('span', { style: `display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:7px;background:${t.colour || '#888'}` }),
              t.name,
            ]),
            pill(t.family),
          ]),
          el('div.card-sub', t.summary || ''),
          el('div.card-meta', [
            pill(`move ${t.moveCost}`),
            pill(`road ×${t.roadCostMultiplier}`),
            pill(`rail ×${t.railCostMultiplier}`, t.railCostMultiplier >= 4 ? 'bad' : ''),
            t.effortPenalty ? pill(`effort ${t.effortPenalty}`, 'warn') : null,
          ].filter(Boolean)),
        ])
      )),
      el('div.panel', [
        el('h3', 'Setup'),
        el('div.deflist', Object.entries(D.raw.terrain.boardSetup.recommendedTiles).flatMap(([k, v]) =>
          [el('dt', k.replace('players', ' players')), el('dd', String(v) + ' tiles')]
        )),
        el('p.prose', D.raw.terrain.boardSetup.startingCluster),
      ]),
    ]);
  };

  views.events = function (query) {
    return collectionPage({
      key: 'events', query,
      title: 'Event deck',
      blurb: `${D.raw.events.deck.totalCards} cards, one drawn each round and two from round ${D.raw.events.deck.drawPerRoundFrom.round}. Every disaster is meant to have a mitigation you could have bought in advance.`,
      items: D.cards,
      categories: D.categories.event,
      categoryOf: (c) => c.category,
      render: (c) => cardNode(
        [goodPic(c, 30, 'big'), c.name],
        c.text,
        [pill(c.scope, c.scope === 'offer' ? 'good' : c.category === 'disaster' || c.category === 'crime' ? 'bad' : ''), pill(`×${c.copies || 1}`)],
        () => open('card', c.id)
      ),
    });
  };

  views.items = function (query) {
    return collectionPage({
      key: 'items', query,
      title: 'Equipment & potions',
      blurb: 'Carried by workers, figures and soldiers. Armour and weapons matter in battle; potions are spent for one round of advantage. Every item has a mass in kilograms, and it counts against what the carrier can shoulder.',
      items: D.items,
      categories: D.categories.item,
      categoryOf: (i) => i.class,
      render: (i) => cardNode(
        i.name,
        (i.effects || [])[0] || '',
        [
          pill(`${i.baseValue}${R.currency.symbol}`, 'accent'),
          pill(`${i.massKg} kg`),
          i.battle ? pill(`+${i.battle} in a battle`, 'bad') : null,
          i.armour ? pill(`armour ${i.armour}`, 'good') : null,
          i.wear ? pill(`${i.wear} wear`, 'accent') : null,
          i.madeAt ? pill(D.name('building', i.madeAt)) : null,
        ].filter(Boolean),
        () => open('item', i.id)
      ),
    });
  };

  views.peoples = function () {
    return el('div', [
      pageHead('Peoples & professions', 'A people sets your baseline. Professions are individual workers trained at a guildhall.'),
      el('div.grid.wide', D.peoples.map((p) =>
        el('div.card', { style: 'cursor:default' }, [
          plateThumb(D.art('people', p), p.name, 4 / 3),
          el('div.card-head', [el('span.card-title', p.name), pill(p.effortDie, 'accent')]),
          el('div.card-sub', p.summary),
          el('ul', { style: 'margin:6px 0 0;padding-left:18px;font-size:13px' }, p.traits.map((t) =>
            el('li', [el('strong', t.name), ' — ', el('span', { style: 'color:var(--ink-soft)' }, t.effect)])
          )),
        ])
      )),
      el('div.panel', [
        el('h3', 'Professions', el('span.count', `${D.professions.length} trainable`)),
        el('div.table-wrap', el('table', [
          el('thead', el('tr', [el('th', 'Profession'), el('th', 'Trained at'), el('th.num', 'Cost'), el('th', 'Bonus')])),
          el('tbody', D.professions.map((p) =>
            el('tr', [
              el('td', p.name),
              el('td', D.name('building', p.building)),
              el('td.num', `${p.trainCost.coin}${R.currency.symbol} + ${p.trainCost.effortHours}h`),
              el('td', p.bonus),
            ])
          )),
        ])),
      ]),
    ]);
  };

  /* Diplomacy (P-65, proposed: Expansion I, Embassies). The three stances, and a
     Parley a reader can try: tick what the envoy brings, see the exact odds from
     docs/js/diplomacy.js, roll, and watch the chit between two towns move. */
  views.diplomacy = function () {
    const raw = D.raw.diplomacy;
    if (!raw || !global.Diplomacy) return el('div', pageHead('Diplomacy', 'The Embassies expansion is not in this build.'));
    const M = global.Diplomacy.make(raw, D.raw.pricing);
    const rel = M.relations();
    const A = 'your-town', B = 'neighbour';
    let round = 1;
    const ctx = { giftCoin: 0, embassyThere: false, traderThere: false, oweThem: false };
    const pct = (f) => `${Math.round(f * 100)}%`;
    const tip = { friendly: 'Friends: no spread at each other’s market, no toll on each other’s roads.', neutral: 'Strangers: no chit, every rule as printed.', hostile: 'Enemies: markets shut to each other, no deals, a road charges its whole toll cap.' };
    const chit = el('div', { style: 'font-size:15px;margin:8px 0' });
    const oddsBox = el('div', { style: 'font-size:13.5px;color:var(--ink-soft)' });
    const out = el('div', { style: 'font-size:13.5px;margin-top:8px;min-height:3em' });
    const show = () => {
      const s = M.stanceOf(rel, A, B), name = M.stances.find((x) => x.id === s).name;
      chit.textContent = '';
      chit.append(el('span', 'Your town — '), el('strong', { title: tip[s] }, s === raw.start ? `${name} (no chit)` : `${name} (${M.stances.find((x) => x.id === s).chit})`), el('span', ' — the neighbour'));
      const extra = M.additions(ctx).reduce((t, a) => t + a.add, 0);
      const o = M.odds(extra);
      oddsBox.textContent = '';
      oddsBox.append(`Your envoy adds ${extra >= 0 ? '+' : ''}${extra}. Odds, worked out from the dice: ${pct(o.warmer)} one step warmer · ${pct(o.same)} no change · ${pct(o.colder)} one step colder.`);
    };
    const tick = (label, k, hint) => el('label', { title: hint, style: 'display:block;font-size:13.5px' }, [
      el('input', { type: 'checkbox', onchange: (e) => { ctx[k] = e.target.checked; show(); } }), ` ${label}`]);
    const gift = el('input', { type: 'range', min: 0, max: 40, step: 10, value: 0, oninput: (e) => { ctx.giftCoin = +e.target.value; giftLabel.textContent = `Gift: ${ctx.giftCoin} coin`; show(); } });
    const giftLabel = el('span', 'Gift: 0 coin');
    const roll = () => {
      const r = M.parley(rel, A, B, round++, ctx);
      out.textContent = '';
      const word = r.moved > 0 ? 'The envoy is welcomed: one step warmer.' : r.moved < 0 ? 'The envoy has given offence: one step colder.' : r.net >= M.margin ? 'They are already friends: nothing warmer to step to.' : r.net <= -M.margin ? 'Nothing colder than hostile.' : 'A polite hearing, and nothing changes.';
      out.append(el('div', `Blue ${r.blue.join(' + ')}${r.additions.map((a) => ` ${a.add > 0 ? '+' : '−'} ${Math.abs(a.add)} (${a.name.toLowerCase()})`).join('')} = ${r.yours}; red ${r.red.join(' + ')} = ${r.theirs}. ${word}`));
      show();
    };
    const hostile = () => { M.turnHostile(rel, A, B); out.textContent = ''; out.append(el('div', 'Turned hostile in one move, for nothing. Coming back is a Parley, a step at a time.')); show(); };
    const seize = () => { const r = M.seize(rel, A, B); out.textContent = ''; out.append(el('div', r.ok ? `You take ${r.units} units from the pack of their trader on your road. It goes home empty-handed - and yours is still on their road until your next turn.` : r.why)); show(); };
    show();
    const lessons = (D.raw.lessons?.lessons ?? []).filter((l) => l.at?.building === raw.parley.building || l.at?.recipe === raw.parley.recipe);
    return el('div', [
      pageHead('Diplomacy', 'Expansion I, Embassies (P-65, proposed). Every town stands to each neighbour as a friend, a stranger or an enemy, shown by a two-faced chit between them. An Embassy sends an envoy to Parley: two blue dice against two red, with what the envoy brings added. Nothing here is a rule of the base game yet.'),
      el('div.table-wrap', el('div.panel', el('table', [
        el('thead', el('tr', [el('th', 'Stance'), el('th', 'On the table'), el('th', 'What it does')])),
        el('tbody', M.stances.map((s) => el('tr', [el('td', el('strong', s.name)), el('td', s.chit), el('td', s.rule)]))),
      ]))),
      el('div.cols', [
        el('div.panel', [
          el('h3', 'Try a Parley'),
          chit,
          el('div', [giftLabel, ' ', gift]),
          tick('They have an embassy too', 'embassyThere', 'Embassies exchanged: +1'),
          tick('A trader of yours stands at their place', 'traderThere', 'A trader at their gate: +1'),
          tick('You owe them coin', 'oweThem', 'A wrong unmended: −2'),
          oddsBox,
          el('div', { style: 'margin-top:8px;display:flex;gap:8px' }, [
            el('button.btn', { type: 'button', onclick: roll }, 'Send the envoy'),
            el('button.btn', { type: 'button', onclick: hostile, title: 'Free, and no roll' }, 'Turn hostile'),
            el('button.btn', { type: 'button', onclick: seize, title: 'Only from an enemy: a fixed count of units from a trader on your road' }, 'Seize a pack'),
          ]),
          out,
        ]),
        el('div.panel', [
          el('h3', 'Why it works like this'),
          el('ul', { style: 'margin:0;padding-left:18px;color:var(--ink-soft);font-size:13.5px' }, [
            el('li', raw.turningHostile.rule),
            el('li', raw.freeTowns.rule),
            el('li', raw.computerPlayers.rule),
          ]),
          lessons.length ? el('h3', 'What it teaches') : null,
          lessons.length ? el('div.linklist', lessons.map((l) => el('div.linkrow', { style: 'cursor:default' }, [el('strong', l.name), el('div.lr-sub', l.see)]))) : null,
          el('div.linklist', [
            el('button.linkrow', { type: 'button', onclick: () => open('building', raw.parley.building) }, [el('strong', D.name('building', raw.parley.building) || 'Embassy'), el('div.lr-sub', 'the building')]),
          ]),
        ]),
      ]),
    ]);
  };

  views.transport = function () {
    return el('div', [
      pageHead('Transport & trade', 'Capacity is kilograms, speed in tiles per round. The packaging travels with the cargo and comes back with the empty vehicle.'),
      el('div.table-wrap', el('div.panel', el('table', [
        el('thead', el('tr', [
          el('th', 'Mode'), el('th.num', 'Capacity'), el('th.num', 'Pace'), el('th', 'Needs'),
          el('th.num', { title: 'How many more of each good its dock, harbour or rail depot keeps for a trader who comes by it, on top of what the market has.' }, 'Freight'), el('th.num', 'Buy'), el('th.num', 'Upkeep'), el('th.num', 'Theft'),
        ])),
        el('tbody', D.modes.map((m) =>
          el('tr', { style: 'cursor:pointer', onclick: () => open('mode', m.id) }, [
            el('td', [el('strong', m.name), el('div.card-sub', m.summary)]),
            el('td.num', UI.kg(m.capacity)),
            el('td.num', String(travelOf(m)?.pace ?? '—')),
            el('td', m.requires === 'none' ? '—' : D.name('building', m.requires) || m.requires),
            el('td.num', String(raw.transport.freight.extra[m.requires] ?? '—')),
            el('td.num', m.buyCost ? `${m.buyCost}${R.currency.symbol}` : '—'),
            el('td.num', String(m.upkeep)),
            el('td.num', '★'.repeat(m.theftRisk || 0)),
          ])
        )),
      ]))),
      el('div.cols', [
        el('div.panel', [el('h3', 'Route rules'), el('ul', { style: 'margin:0;padding-left:18px;color:var(--ink-soft);font-size:13.5px' }, D.raw.transport.routes.rules.map((r) => el('li', r)))]),
        el('div.panel', [
          el('h3', 'Figures'),
          el('div.linklist', D.figures.map((f) =>
            el('div.linkrow', { style: 'cursor:default' }, [el('strong', f.name), f.pace ? ` — pace ${f.pace}; carries its people's Burden, in kilograms` : ` — pace and Burden off the character card`, el('div.lr-sub', f.summary)])
          )),
        ]),
      ]),
    ]);
  };

  /* ------------------------------------------------------------- adventure */

  const ELEMENT_PILL = { fire: 'bad', earth: 'good', water: '', air: '' };

  /* The element's own mark, inline, from the same path data the cards and the
     printed book draw — data/arcana.json, bundled. Built as a node rather than
     loaded as a file so it inherits the pill's colour and needs no request. */
  const elementMark = (id) => {
    const e = (D.elements || []).find((x) => x.id === id);
    if (!e || !e.mark) return null;
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('class', 'elmark');
    svg.setAttribute('aria-hidden', 'true');
    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    path.setAttribute('d', e.mark);
    path.setAttribute('fill', 'none');
    path.setAttribute('stroke', 'currentColor');
    path.setAttribute('stroke-width', '2');
    path.setAttribute('stroke-linecap', 'round');
    path.setAttribute('stroke-linejoin', 'round');
    svg.appendChild(path);
    return svg;
  };

  /** A pill that leads with the element's mark. */
  const elementPill = (id) => {
    const p = pill(id, ELEMENT_PILL[id]);
    const mark = elementMark(id);
    if (mark) p.insertBefore(mark, p.firstChild);
    return p;
  };

  /**
   * The player board, at the head of the adventure page — because the board is
   * what the four decks are played ON, and its five tracks are the bars off
   * their edges brought together in one place.
   *
   * Read straight out of data/playerboard.json, so the tracks here, the printed
   * board and the rulebook cannot disagree about what a track counts.
   */
  function boardPanel() {
    const pb = D.playerboard;
    const shape = D.raw.components && D.raw.components.board;
    if (!pb || !shape) return null;
    const { from, to } = shape.track;

    /* `stepFrom` is a dotted path into the data rather than a number copied out
       of it, for any track that would rather read its step than restate it. */
    const stepOf = (t) => {
      if (typeof t.step === 'number') return t.step;
      let node = D.raw;
      for (const part of String(t.stepFrom || '').split('.')) node = node && node[part];
      return typeof node === 'number' ? node : 1;
    };

    const slots = pb.slots.reduce((n, s) => n + s.count, 0);
    /* el() reads a bare string as the child list, so a heading with a count
       beside it has to hand both over as an array or the count is dropped. */
    return el('div.panel', [
      el('h3', [pb.board.name, el('span.count', `${pb.tracks.length} tracks · ${slots} card slots`)]),
      el('p.prose', pb.board.summary),
      el('p.prose', 'A card in a recess is a card whose edges you cannot reach, so the board takes the bars over: one place to look, one place to knock the tokens off, and the cards stay flat.'),
      el('p.prose', pb.board.generic),
      el('div.grid.wide', pb.tracks.map((t) => {
        const step = stepOf(t);
        return el('div.card', [
          el('div.card-head', [el('span.card-title', t.label), el('span.card-code', t.letter)]),
          el('div.card-sub', t.walks),
          el('div.card-meta', [
            pill(`${from * step}–${to * step}${t.unit ? ' ' + t.unit : ''}`),
            pill(t.kind === 'leg' ? 'leg clock' : t.kind, t.kind === 'harm' ? 'bad' : t.arcane ? 'accent' : ''),
          ]),
        ]);
      })),
      el('div.flow', { style: 'margin-top:12px' }, [
        el('a.btn', { href: 'boards/index.html' }, 'Open the player board'),
      ]),
    ]);
  }

  views.adventure = function (query) {
    const q = (list) => list.filter((x) => UI.matches(x, query));

    const section = (title, blurb, nodes) => (nodes.length ? [
      el('div.page-head.section-head', [el('h3', title), blurb ? el('p', blurb) : null]),
      el('div.grid.deck-grid', nodes),
    ] : []);

    return el('div', [
      pageHead('The adventure decks', 'Named vehicles, monsters, characters and talismans — the moving pieces of the open world. No card carries a bar any more: every number a card has is printed once, as a maximum, in the lettered summary strip across its top, and the tracks that move are on the player board. The letters are the board’s own — H, S, D, P, M — so setting up is reading across the strip. Plates are the accepted renders from docs/art/prompts.'),
      el('div.flow', { style: 'margin-bottom:6px' }, [
        el('a.btn', { href: 'cards/index.html' }, 'Open the card fronts'),
        el('a.btn.small', { href: 'boards/index.html' }, 'The player board'),
        el('a.btn.small', { href: 'markets/index.html' }, 'The market board'),
        el('a.btn.small', { href: 'book/index.html' }, 'Read the rulebook'),
      ]),
      boardPanel(),
      ...section('Characters', 'Each player’s hero figure takes one at setup. Strength is for battle; what they can carry is their burden.', q(D.characters).map((c) =>
        deckCard('character', c, `${D.name('people', c.people)} · ${c.calling}`, [
          campaignPill(c),
          pill(`health ${c.health}`, 'bad'),
          pill(`strength ${c.strength}`),
          pill(`burden ${c.start.burden} kg`),
          pill(`pace ${c.start.pace}`),
          pill(`${c.startingGold}${R.currency.symbol} to start`),
          c.manaCapacity ? pill(`mana ${c.manaCapacity}`, 'accent') : null,
        ])
      )),
      ...section('Vehicles', 'Specific machines with a history; transport modes are the generic rules they run on.', q(D.vehicles).map((v) =>
        deckCard('vehicle', v, v.quirk, [
          pill(D.name('mode', v.mode) || UI.titleize(v.mode)),
          pill(`pace ${v.start.pace}`),
          pill(`cargo ${v.cargoCapacity}`),
          pill(`hull ${v.hull}`, 'bad'),
        ])
      )),
      ...section('Monsters', 'Drawn when a discovery roll says monster and the card’s terrain list includes the hex. Deal the card onto the spare player board and run it like a player who is not a person.', q(D.monsters).map((m) =>
        deckCard('monster', m, m.story, [
          campaignPill(m),
          elementPill(m.element),
          pill(`str ${m.strength}`),
          pill(`armour ${m.armour}`),
          pill(`pace ${m.pace}`),
          pill(`health ${m.health}`, 'bad'),
          pill(`mana ${m.manaYield}`, 'accent'),
        ])
      )),
      ...section('Talismans', 'The only vessel most peoples have for mana — made, bought, sold and stolen.', q(D.talismans).map((t) =>
        deckCard('item', t, (t.effects || [])[0], [
          pill(`mana ${t.manaCapacity}`, 'accent'),
          pill(`${t.baseValue}${R.currency.symbol}`),
        ])
      )),
      ...section('Modifications', 'Fittings and enchantments bolted onto a vehicle after it is built — the only one of the three a player makes during a game. They lie in the kit slots of the vehicle’s own player board alongside its cargo, so a shipwright and a hedge-witch compete for the same four spaces.', q(D.modifications).map((m) =>
        el('button.card', { type: 'button', onclick: () => open('modification', m.id) }, [
          el('div.card-head', [el('span.card-title', m.name), el('span.card-code', m.cardCode)]),
          el('div.card-sub', m.effect),
          el('div.card-meta', [
            pill(UI.titleize(m.class)),
            m.element ? elementPill(m.element) : null,
            m.manaCost ? pill(`${m.manaCost} mana`, 'accent') : pill(`${m.baseValue}${R.currency.symbol}`),
            pill(`fits ${m.fits.join(', ')}`),
          ].filter(Boolean)),
        ])
      )),
      ...section('Enchantments', 'Mana laid into a building, a tool or a person and left there. A spell is spent and gone; an enchantment holds until something breaks it.', q(D.enchantments).map((e) =>
        el('button.card', { type: 'button', onclick: () => open('enchantment', e.id) }, [
          el('div.card-head', [el('span.card-title', e.name), el('span.card-code', e.cardCode)]),
          el('div.card-sub', e.effect),
          el('div.card-meta', [elementPill(e.element), pill(`${e.cost} mana`, 'accent'), pill(e.boundTo)]),
        ])
      )),
      ...section('Ports and towns', 'A card for each real harbour: what it starts with, what a berth costs, what is cheap and dear. Cards for towns on a shelved board are kept in the data and not shown.', q(global.Gallery ? global.Gallery.livePorts() : (D.ports || [])).map((p) =>
        el('button.card', { type: 'button', onclick: () => open('port', p.id) }, [
          el('div.card-head', [el('span.card-title', p.name), el('span.card-code', p.cardCode)]),
          el('div.card-sub', p.teach),
          el('div.card-meta', [p.trait ? pill(`berth ${p.fee}`, 'accent') : pill('town', 'accent'), pill(p.rank), p.trait ? pill(p.trait.name) : pill(p.mapName || '')]),
        ])
      )),
      ...section('Tasks', 'Dealt one at a time and kept face down: small deeds toward a hero\'s next level.', q(D.tasks || []).map((t) =>
        el('button.card', { type: 'button', onclick: () => open('task', t.id) }, [
          el('div.card-head', [el('span.card-title', t.name), el('span.card-code', t.cardCode)]),
          el('div.card-sub', t.task),
          el('div.card-meta', [pill(`${t.deeds} deed${t.deeds === 1 ? '' : 's'}`, 'accent'), t.test ? pill(`test ${t.test.stat} ${t.test.at}`) : null].filter(Boolean)),
        ])
      )),
      ...section('Quests', 'Arrive through omens and inn rumours; accepted or declined on the spot.', q(D.quests).map((qc) =>
        el('button.card', { type: 'button', onclick: () => open('quest', qc.id) }, [
          el('div.card-head', [el('span.card-title', qc.name), el('span.card-code', qc.cardCode)]),
          el('div.card-sub', qc.task || (qc.stages ? `${qc.stages.length} stages: ${qc.stages.map((s) => s.name).join(' → ')}` : '')),
          el('div.card-meta', [pill(qc.type), pill(`complexity ${qc.complexity}`), qc.minLevel ? pill(`level ${qc.minLevel}`) : null]),
        ])
      )),
    ]);
  };

  /* -------------------------------------------------------------- campaign */

  /* The campaign's own mark, inline, from the path the cards print beside their
     code - so the explorer and the printed card say 'this one is the Odyssey's'
     the same way. Same construction as the element mark above. */
  const campaignMark = (id) => {
    const camp = D.byId.campaign && D.byId.campaign.get(id);
    if (!camp || !camp.mark || !camp.mark.path) return null;
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('class', 'elmark');
    svg.setAttribute('aria-hidden', 'true');
    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    path.setAttribute('d', camp.mark.path);
    path.setAttribute('fill', 'none');
    path.setAttribute('stroke', 'currentColor');
    path.setAttribute('stroke-width', '2');
    path.setAttribute('stroke-linecap', 'round');
    path.setAttribute('stroke-linejoin', 'round');
    svg.appendChild(path);
    return svg;
  };

  /** A pill that leads with the campaign's mark and says which storyline a card came from, or nothing. */
  const campaignPill = (entity) => {
    if (!entity.campaign) return null;
    const p = pill(D.name('campaign', entity.campaign), 'accent');
    const mark = campaignMark(entity.campaign);
    if (mark) p.insertBefore(mark, p.firstChild);
    return p;
  };

  const chapterCard = (c) =>
    el('button.card', { type: 'button', onclick: () => open('chapter', c.id) }, [
      el('div.card-head', [el('span.card-title', `${c.chapter}. ${c.name}`), el('span.card-code', [c.cardCode, ' ', campaignMark(c.campaign)])]),
      el('div.card-sub', c.play),
      el('div.card-meta', [
        pill(`book ${c.books}`),
        c.site ? pill([c.site.place ? D.name('place', c.site.place) : null, c.site.region].filter(Boolean).join(' · ') || c.site.region) : null,
        c.xenia && typeof c.xenia === 'object' ? pill(c.xenia.kept ? 'guest-friendship kept' : 'guest-friendship broken', c.xenia.kept ? 'good' : 'bad') : null,
      ].filter(Boolean)),
    ]);

  views.campaign = function (query) {
    const q = (list) => list.filter((x) => UI.matches(x, query));
    const section = (title, blurb, nodes) => (nodes.length ? [
      el('div.page-head.section-head', [el('h3', title), blurb ? el('p', blurb) : null]),
      el('div.grid.deck-grid', nodes),
    ] : []);

    const modePanel = (m) => el('div.panel', [
      el('h3', m.name),
      el('p.prose', m.summary),
      el('div.deflist', [
        el('dt', 'Setup'), el('dd', m.setup),
        el('dt', 'Victory'), el('dd', m.victory),
        ...(m.reading ? [el('dt', 'Reading a card'), el('dd', m.reading)] : []),
        ...(m.replay ? [el('dt', 'A chapter lost'), el('dd', m.replay)] : []),
      ]),
    ]);

    const campaignPanel = (camp) => {
      const cards = q(D.chapters.filter((c) => c.campaign === camp.id));
      const cast = D.characters.filter((c) => c.campaign === camp.id);
      const beasts = D.monsters.filter((m) => m.campaign === camp.id);
      const heroes = new Set(Object.values((camp.cast && camp.cast.heroes) || {}).flat());
      const roleOf = (id) => (heroes.has(id) ? 'hero' : (camp.cast.hosts || []).includes(id) ? 'host' : (camp.cast.adversaries || []).includes(id) ? 'adversary' : 'cast');
      return el('div', [
        el('div.panel', [
          el('h3', [campaignMark(camp.id), ' ', camp.name, el('span.count', `${cards.length} cards`)]),
          el('p.prose', [el('strong', 'The mark. '), `${camp.mark ? camp.mark.note : ''} Printed beside the card code of every card that belongs to this campaign - its own, and every character and monster it brings - so they can be pulled out of the free-play decks by the corner alone.`]),
          el('p.prose', el('em', camp.subtitle)),
          el('p.prose', camp.summary),
          el('div.deflist', [
            el('dt', 'Source'), el('dd', `${camp.source.work}, ${camp.source.author} - ${camp.source.composed}, ${camp.source.books} books. ${camp.source.note}`),
            el('dt', 'Board'), el('dd', el('a', { href: '#maps' }, D.name('map', camp.map))),
            el('dt', 'Players'), el('dd', `${camp.players.min}-${camp.players.max}. ${camp.players.note}`),
            el('dt', 'Length'), el('dd', `${camp.length.rounds} rounds. ${camp.length.note}`),
            el('dt', 'Victory'), el('dd', camp.victory),
            el('dt', 'Defeat'), el('dd', camp.defeat),
            el('dt', 'The fleet'), el('dd', camp.fleet ? `${camp.fleet.tracks.health.counts} on the health track from ${camp.fleet.tracks.health.from}; ${camp.fleet.tracks.pace.counts} on the pace track from ${camp.fleet.tracks.pace.from}. ${camp.fleet.loss}` : '—'),
            el('dt', "The poem's order"), el('dd', camp.order.homer),
            el('dt', "The deck's order"), el('dd', camp.order.deck),
            el('dt', 'In free play'), el('dd', camp.freePlay),
          ]),
          el('h4', 'What it teaches'),
          el('ul', { style: 'padding-left:18px;font-size:13.5px' }, (camp.teaches || []).map((t) => el('li', t))),
          el('h4', 'Setup'),
          el('ol', { style: 'padding-left:18px;font-size:13.5px' }, (camp.setup || []).map((t) => el('li', t))),
          el('div.flow', { style: 'margin-top:12px' }, [
            el('button.btn', { type: 'button', onclick: () => open('campaign', camp.id) }, 'The whole campaign, chapter by chapter'),
            el('a.btn.small', { href: 'cards/index.html' }, 'The card fronts'),
          ]),
        ]),
        ...(camp.acts || []).flatMap((act) => section(act.name, `Books ${act.books}, chapters ${act.chapters[0]}-${act.chapters[1]}. ${act.summary}`,
          cards.filter((c) => c.act === act.id).map(chapterCard))),
        ...section('The cast', `${camp.cast.companions} ${camp.cast.handover}`, q(cast).map((c) =>
          deckCard('character', c, `${roleOf(c.id)} · ${D.name('people', c.people)} · ${c.calling}`, [
            pill(`health ${c.health}`, 'bad'),
            pill(`strength ${c.strength}`),
            c.manaCapacity ? pill(`mana ${c.manaCapacity}`, 'accent') : null,
            c.fate ? pill('has a fate', 'bad') : null,
          ]))),
        ...section('The monsters', 'Each is a card in the monster deck and a discovery roll can turn it up in free play on any hex its home ground names.', q(beasts).map((m) =>
          deckCard('monster', m, m.special || m.story, [
            elementPill(m.element),
            pill(`str ${m.strength}`), pill(`armour ${m.armour}`), pill(`pace ${m.pace}`), pill(`health ${m.health}`, 'bad'),
          ]))),
      ]);
    };

    return el('div', [
      pageHead('Campaign', 'Two ways to sit down at the table. Free play is the game as the rules describe it; a campaign lays a storyline over the same game - its cards are read in order rather than shuffled, it names its board and deals its cast, and the table plays it together. Everything a campaign brings is a full card in its own deck and plays in free play exactly as printed.'),
      el('div.grid.wide', D.playModes.map(modePanel)),
      ...D.campaigns.map(campaignPanel),
    ]);
  };

  /* ------------------------------------------------------------------ maps */

  views.maps = function () {
    /* data/manifest.json maps.main is THE map and comes first; maps.shelved are
       kept, and listed last under a fold, so nothing presents them by accident. */
    const MM = (D.raw.manifest && D.raw.manifest.maps) || {};
    const shelved = MM.shelved || [];
    const rank = (m) => (m.id === MM.main ? 0 : shelved.includes(m.id) ? 2 : 1);
    const maps = (D.raw.maps || []).slice().sort((a, b) => rank(a) - rank(b));
    if (!maps.length) return el('div', [pageHead('Maps', 'No maps in data/maps/ yet.')]);

    const panel = (m) => {
        /* A commission is a map whose plate has not been drawn yet: the board is
           empty because there is nothing to read it off. It shows what was asked
           for rather than what is there. See docs/MINT.md. */
        if (!(m.rows || []).length) return commissionPanel(m);

        const tally = {};
        for (const line of m.rows) for (const ch of line) tally[m.legend[ch]] = (tally[m.legend[ch]] || 0) + 1;
        const water = (tally['deep-water'] || 0) + (tally['shallow-water'] || 0);
        const total = m.grid.cols * m.grid.rows;

        return el('div.panel', [
          el('h3', m.name, el('span.count', `${total} hexes`)),
          el('p.prose', m.summary || ''),
          el('div.card-meta', [
            pill(`${m.grid.cols} × ${m.grid.rows}`),
            pill(`${total - water} land`),
            pill(`${water} water`),
            pill(`${(m.settlements || []).length} settlements`),
            pill(`${m.grid.leaguesAcrossFlats} leagues a hex`),
          ]),
          el('div.flow', { style: 'margin-top:12px' }, [
            el('a.btn', { href: `map/index.html?map=${encodeURIComponent(m.id)}` }, 'Open the map'),
            el('a.btn.small', { href: `map/print.html?map=${encodeURIComponent(m.id)}` }, 'Print it'),
          ]),
          el('h4', { style: 'margin-top:16px' }, 'Terrain'),
          el('div.grid.wide', D.terrains.filter((t) => tally[t.id]).map((t) =>
            el('button.card', { type: 'button', onclick: () => open('terrain', t.id) }, [
              el('div.card-head', [
                el('span.card-title', [
                  el('span', { style: `display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:7px;background:${t.colour || '#888'}` }),
                  t.name,
                ]),
                pill(`${tally[t.id]}`),
              ]),
              el('div.card-sub', `${((100 * tally[t.id]) / total).toFixed(1)}% of the board`),
            ])
          )),
          el('h4', { style: 'margin-top:16px' }, 'Regions'),
          el('div.linklist', (m.regions || []).map((rg) =>
            el('div.linkrow', { style: 'cursor:default' }, [
              el('strong', rg.name),
              el('div.lr-sub', rg.summary || ''),
            ])
          )),
          el('h4', { style: 'margin-top:16px' }, 'Settlements'),
          el('div.flow', (m.settlements || []).map((st) =>
            el('span.token', `${st.name} · ${st.rank}${st.harbour ? ' · harbour' : ''}`)
          )),
          sheetGallery('Places — the settlement sheets', 'One mini-map per named settlement, for play inside its walls.',
            (m.settlements || []).map((st) => [D.placeSheet(m, st.id), `${st.name} — ${st.rank}${st.harbour ? ', harbour' : ''}`])),
        ]);
    };

    const live = maps.filter((m) => rank(m) < 2);
    const kept = maps.filter((m) => rank(m) === 2);
    return el('div', [
      pageHead('Maps', 'The real Earth is the main map: the Atlas of the whole planet, and the Region boards that open out of it. The grid is always an overlay drawn at read time, never baked into the picture.'),
      live.map(panel),
      kept.length ? el('details.panel.shelved', [
        el('summary', [el('strong', `Shelved: ${kept.map((m) => m.name).join(', ')}`), ' — kept for later, not in play now']),
        el('p.prose', 'A shelved board is still valid and still prints; it is listed here so it can be found, and nowhere else. data/manifest.json maps.shelved says which.'),
        kept.map(panel),
      ]) : null,
      sheetGallery('Grounds — the battle sheets', 'One sheet per land terrain, plus the shallows for boarding actions. Out for the fight, then away.',
        D.terrains.map((t) => [D.groundSheet(t.id), t.name])),
      sheetGallery('Holdings — the player sheets', 'A near-empty stretch of good ground a settlement could grow on. One per player, possibly out all game.',
        D.holdingSheets().map((p, i) => [p, `Sheet ${i + 1}`])),
    ]);
  };

  /** A commissioned map: what has been asked for, and what is waiting on what. */
  function commissionPanel(m) {
    const c = m.commission || {};
    const s = c.settlements || {};
    const ranks = ['seat', 'city', 'town', 'village']
      .filter((r) => s[r])
      .map((r) => `${s[r]} ${r}${s[r] === 1 ? '' : r === 'city' ? 'ies' : 's'}`);

    return el('div.panel', [
      el('h3', m.name, el('span.count', 'commissioned')),
      el('p.prose', m.summary || ''),
      el('div.card-meta', [
        pill('no plate yet'),
        pill(`${m.grid.cols} × ${m.grid.rows} reserved`),
        pill(`${s.count || 0} settlements`),
        pill(`${(c.plate || {}).minWidthPx || '?'} px minimum`),
      ]),
      el('h4', { style: 'margin-top:16px' }, 'What it is for'),
      el('p.prose', c.why || ''),
      el('h4', { style: 'margin-top:16px' }, 'The country'),
      el('p.prose', c.landmass || ''),
      el('h4', { style: 'margin-top:16px' }, 'Terrain budget'),
      el('div.grid.wide', (c.terrainBudget || []).map((b) => {
        const t = D.terrains.find((x) => x.id === b.terrain);
        return el('button.card', { type: 'button', onclick: () => open('terrain', b.terrain) }, [
          el('div.card-head', [
            el('span.card-title', [
              el('span', { style: `display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:7px;background:${(t && t.colour) || '#888'}` }),
              (t && t.name) || b.terrain,
            ]),
            pill(`${Math.round(b.share * 100)}%`),
          ]),
          el('div.card-sub', `${Math.round(b.share * m.grid.cols * m.grid.rows)} hexes of ${m.grid.cols * m.grid.rows}`),
        ]);
      })),
      ranks.length ? el('h4', { style: 'margin-top:16px' }, 'Settlements asked for') : null,
      ranks.length ? el('div.flow', ranks.map((r) => el('span.token', r))
        .concat(s.harbours ? [el('span.token', `${s.harbours} harbours`)] : [])) : null,
      el('h4', { style: 'margin-top:16px' }, 'Must have'),
      el('div.linklist', (c.mustHave || []).map((w) =>
        el('div.linkrow', { style: 'cursor:default' }, [el('strong', w)]))),
      el('h4', { style: 'margin-top:16px' }, 'Must not have'),
      el('div.linklist', (c.mustNotHave || []).map((w) =>
        el('div.linkrow', { style: 'cursor:default' }, [el('strong', w)]))),
      el('div.flow', { style: 'margin-top:16px' }, [
        el('a.btn', { href: 'mint/index.html' }, 'The mint — how this gets drawn'),
        el('a.btn.small', { href: 'art/mint/QUEUE.md' }, 'The queue'),
      ]),
    ]);
  }

  /** A panel of mini-map sheets: [path, caption] pairs, missing sheets skipped. */
  function sheetGallery(title, blurb, pairs) {
    const have = pairs.filter(([p]) => p);
    if (!have.length) return null;
    return el('div.panel', [
      el('h3', title, el('span.count', String(have.length))),
      el('p.prose', blurb),
      el('div.sheet-grid', have.map(([path, caption]) =>
        el('a.sheet', { href: path, target: '_blank', rel: 'noopener' }, [
          el('img', { src: path, alt: caption, loading: 'lazy' }),
          el('span.sheet-caption', caption),
        ])
      )),
    ]);
  }

  views.rules = function () {
    const section = (title, obj) => el('div.panel', [
      el('h3', title),
      el('div.deflist', Object.entries(obj)
        .filter(([k, v]) => !k.startsWith('$') && typeof v !== 'object')
        .flatMap(([k, v]) => [el('dt', titleize(k.replace(/([A-Z])/g, '-$1').toLowerCase())), el('dd', String(v))])),
      obj.notes ? el('p.prose', obj.notes) : null,
    ]);

    return el('div', [
      pageHead('Rules constants', 'Every dial in one place. These live in data/rules.json — none of them are balanced yet, and they are meant to be argued with.'),
      el('div.cols', [
        section('Effort', R.effort),
        section('Population & food', R.population),
        section('Construction', R.construction),
        section('Tools', R.tools),
        section('Storage', R.storage),
        section('Market', R.market),
        section('Exploration', R.exploration),
        section('Conflict', R.conflict),
      ]),
      el('div.panel', [
        el('h3', 'The market roll'),
        el('p.prose', `Every Market phase, per commodity line in play. ${D.pricing.formula.then}`),
        el('p.prose', el('code', D.pricing.formula.net)),
        el('div.cols', [
          el('div', [
            el('h4', 'The dice'),
            el('div.table-wrap', el('table', [
              el('thead', el('tr', [el('th', ''), el('th', 'Colour'), el('th.num', 'Range'), el('th', '')])),
              el('tbody', D.pricing.dice.sets.map((d) => el('tr', [
                el('td', `${d.count} d${d.faces}`), el('td', d.colour),
                el('td.num', `${d.range[0]}–${d.range[1]}`), el('td', el('strong', d.name)),
              ]))),
            ])),
            el('h4', { style: 'margin-top:12px' }, 'The green die'),
            el('div.table-wrap', el('table', [
              el('tbody', D.pricing.volatility.steps.map((e) => el('tr', [
                el('td', `${e.faces[0]}–${e.faces[e.faces.length - 1]}`),
                el('td', el('strong', e.label)), el('td', e.name),
              ]))),
            ])),
          ]),
          el('div', [
            el('h4', 'The swing ruler'),
            el('div.table-wrap', el('table', [
              el('thead', el('tr', [el('th', 'Net'), el('th.num', 'Bands'), el('th', '')])),
              el('tbody', D.pricing.ruler.bins.map((b) => el('tr', [
                el('td', b.label),
                el('td.num', el('strong', b.move === 0 ? '—' : (b.move > 0 ? `+${b.move}` : String(b.move)))),
                el('td', el('span.hint', b.name)),
              ]))),
            ])),
            el('p.hint', { style: 'margin-top:8px' }, D.pricing.stockCap.means),
            el('a.btn.small', { href: 'markets/index.html' }, 'The market board and its odds'),
            el('a.btn.small', { href: 'ledger/index.html', style: 'margin-left:8px' }, 'The price ledger'),
          ]),
        ]),
      ]),
      el('div.panel', [
        el('h3', 'Tool sizes'),
        el('div.table-wrap', el('table', [
          el('thead', el('tr', [el('th', 'Size'), el('th.num', 'Output ×'), el('th.num', 'Cost ×')])),
          el('tbody', R.tools.sizes.map((s) =>
            el('tr', [el('td', titleize(s.id)), el('td.num', String(s.outputMultiplier)), el('td.num', String(s.durabilityMultiplier)), el('td.num', String(s.costMultiplier))])
          )),
        ])),
      ]),
      el('div.panel', [
        el('h3', 'Victory'),
        el('p.prose', R.victory.notes),
        el('div.linklist', R.victory.conditions.map((c) => el('div.linkrow', { style: 'cursor:default' }, [el('strong', c.name), el('div.lr-sub', c.summary)]))),
      ]),
    ]);
  };

  views.chains = function () {
    const target = state.filters.chainTarget || 'steel';
    const interesting = D.commodities
      .filter((c) => D.tierOf(c.id) >= 2)
      .sort((a, b) => D.tierOf(b.id) - D.tierOf(a.id) || a.name.localeCompare(b.name));

    const tree = D.chain(target, 5);

    function renderNode(node, qty) {
      const c = D.byId.commodity.get(node.commodity);
      const head = el('span', [
        qty ? el('span.qty', `${qty}× `) : null,
        el('button.token', { type: 'button', onclick: () => open('commodity', node.commodity) }, c ? c.name : node.commodity),
        node.via ? el('span.hint', ` via ${node.via.name}${node.isFuel ? ' (fuel)' : ''}`) : el('span.hint.leaf', ' — raw'),
      ]);
      return el('li', [head, node.children.length ? el('ul', node.children.map((ch) => renderNode(ch, ch.qty))) : null]);
    }

    return el('div', [
      pageHead('Production chains', 'What it really takes to make one unit of something, all the way down to the ground it came out of.'),
      el('div.toolbar', [
        el('label', { for: 'chain-pick', style: 'font-size:13px;color:var(--ink-soft)' }, 'Make:'),
        el('select#chain-pick', {
          onchange: (e) => { state.filters.chainTarget = e.target.value; global.App.render(); },
        }, interesting.map((c) => el('option', { value: c.id, selected: c.id === target }, `${c.name} (tier ${D.tierOf(c.id)})`))),
        pill(`${D.effortToProduce(target).toFixed(1)}h of effort per unit`, 'accent'),
        pill(`${D.byId.commodity.get(target).baseValue}${R.currency.symbol} base value`),
      ]),
      el('div.panel', el('ul.tree', [renderNode(tree)])),
      el('div.cols', [
        el('div.panel', [
          el('h3', 'Made by'),
          el('div.linklist', D.producersOf(target).map((r) =>
            el('button.linkrow', { type: 'button', onclick: () => open('recipe', r.id) }, [el('strong', r.name), el('div.lr-sub', siteText(r))])
          )),
        ]),
        el('div.panel', [
          el('h3', 'Used for'),
          el('div.linklist', [
            ...D.consumersOf(target).map((r) => el('button.linkrow', { type: 'button', onclick: () => open('recipe', r.id) }, [el('strong', r.name), el('div.lr-sub', 'recipe input')])),
            ...D.buildingsUsing(target).map((b) => el('button.linkrow', { type: 'button', onclick: () => open('building', b.id) }, [el('strong', b.name), el('div.lr-sub', 'building material')])),
            ...D.itemsUsing(target).map((i) => el('button.linkrow', { type: 'button', onclick: () => open('item', i.id) }, [el('strong', i.name), el('div.lr-sub', 'equipment')])),
          ]),
        ]),
      ]),
    ]);
  };

  /* --------------------------------------------------------------- drawer */

  const detail = {};

  /**
   * How this commodity's market behaves between rounds — the mark engraved in
   * the corner of its token, and the rule that mark stands for.
   *
   * The mark comes from docs/art/icons/, which tools/build-icons.mjs draws from
   * the same data/pricing.json this is reading, so the explorer says "glut"
   * with the mark the token and the market board say it with.
   */
  function pricingSection(c) {
    const m = D.byId.pricing.get(c.pricing);
    if (!m) return null;
    const P = D.pricing;
    return el('section', [
      el('h4', 'Its market'),
      el('div', { style: 'display:flex;gap:10px;align-items:flex-start' }, [
        el('img', { src: `art/icons/pricing-${m.id}.svg`, alt: '', width: 34, height: 34,
                    style: 'flex:0 0 auto;margin-top:2px' }),
        el('div', [
          el('p.prose', { style: 'margin:0' }, [el('strong', m.name), ' — ', m.line]),
          el('p.prose', { style: 'margin:4px 0 0' }, m.history),
        ]),
      ]),
      el('div.deflist', { style: 'margin-top:8px' }, [
        el('dt', 'Adds'), el('dd', typeof m.modifier === 'number'
          ? (m.modifier === 0 ? 'Nothing. The dice are the whole story.' : String(m.modifier))
          : `Read off ${m.reads}.`),
        el('dt', 'Spoils'), el('dd', m.spoils ? 'Yes — the ochre die, on every stack still held at the end of a round.' : 'No.'),
        el('dt', 'Burning it'), el('dd', m.tokensOnUse ? 'Puts a pip on its depletion grid, for good.' : 'Does nothing to its price.'),
        el('dt', 'Assigns'), el('dd', m.assigns),
      ]),
      el('p.hint', { style: 'margin-top:8px' },
        `Price is rolled every Market phase: ${P.formula.net}, read on the swing ruler on the market board and written on the price ledger.`),
    ]);
  }

  detail.commodity = function (c) {
    return [
      el('span.kicker', D.categories.commodity.find((x) => x.id === c.category)?.name || c.category),
      el('h2', c.name),
      c.icon ? el('div.good-faces', [
        el('figure', [goodPic(c, 84), el('figcaption', 'Its picture')]),
        el('figure', [el('img.gic', { src: `art/tokens/commodity-${c.id}.svg`, alt: '', width: 84, height: 84, loading: 'lazy' }), el('figcaption', 'Its token')]),
      ]) : null,
      c.notes ? el('p.prose', c.notes) : null,
      el('section', [
        el('h4', 'Numbers'),
        el('div.deflist', [
          el('dt', 'Unit'), el('dd', c.unit),
          el('dt', 'Weight'), el('dd', `${UI.kg(c.massKg)} a ${c.unit}`),
          el('dt', 'Base value'), el('dd', `${c.baseValue}${R.currency.symbol}`),
          el('dt', 'Value / slot'), el('dd', D.valueDensity(c).toFixed(1)),
          el('dt', 'Chain tier'), el('dd', String(D.tierOf(c.id))),
          el('dt', 'Effort / unit'), el('dd', D.effortToProduce(c.id).toFixed(1) + 'h'),
          c.perishRounds ? el('dt', 'Perishes') : null,
          c.perishRounds ? el('dd', `${c.perishRounds} rounds`) : null,
        ].filter(Boolean)),
      ]),
      pricingSection(c),
      c.tags && c.tags.length ? el('section', [el('h4', 'Tags'), el('div.card-meta', c.tags.map((t) => pill(t)))]) : null,
      linkSection('Produced by', D.producersOf(c.id).map((r) => ['recipe', r.id, r.name, siteText(r)])),
      linkSection('Consumed by', D.consumersOf(c.id).map((r) => ['recipe', r.id, r.name, siteText(r)])),
      linkSection('Builds', D.buildingsUsing(c.id).map((b) => ['building', b.id, b.name, `${b.cost.find((x) => x.commodity === c.id).qty} needed`])),
      linkSection('Makes tools', D.toolsUsing(c.id).map((t) => ['tool', t.id, t.name, ''])),
      linkSection('Makes equipment', D.itemsUsing(c.id).map((i) => ['item', i.id, i.name, ''])),
    ];
  };

  detail.recipe = function (r) {
    return [
      el('span.kicker', D.categories.recipe.find((x) => x.id === r.category)?.name || r.category),
      el('h2', r.name),
      el('section', [el('h4', 'Batch'), flow(r)]),
      D.variants(r).length > 1
        ? el('section', [el('h4', 'Alternatives'), el('div', D.variants(r).slice(1).map((v) => flow(r, v)))])
        : null,
      el('section', [
        el('h4', 'Where'),
        el('p.prose', siteText(r)),
        el('div.deflist', [
          el('dt', 'Effort'), el('dd', `${r.effortHours}h per batch`),
          r.tool ? el('dt', 'Tool') : null, r.tool ? el('dd', D.name('tool', r.tool)) : null,
          r.maturationRounds ? el('dt', 'Waiting') : null, r.maturationRounds ? el('dd', `${r.maturationRounds} rounds`) : null,
          r.depletesDeposit ? el('dt', 'Depletes') : null, r.depletesDeposit ? el('dd', `${r.depletesDeposit} from the deposit`) : null,
        ].filter(Boolean)),
      ]),
      r.effect ? el('section', [el('h4', 'Effect'), el('p.prose', r.effect)]) : null,
      r.notes ? el('section', [el('h4', 'Notes'), el('p.prose', r.notes)]) : null,
      r.rollTable ? rollTableSection(r.rollTable) : null,
    ];
  };

  function rollTableSection(tableId) {
    const t = D.raw.recipes.rollTables[tableId];
    return el('section', [
      el('h4', `Roll table (${t.die})`),
      el('table', el('tbody', Object.entries(t.results).map(([roll, res]) =>
        el('tr', [
          el('td.num', roll),
          el('td', (res.outputs || []).map((o) => `${o.qty} ${D.name('commodity', o.commodity)}`).join(', ') || res.text || '—'),
        ])
      ))),
      t.modifiers ? el('ul', { style: 'padding-left:18px;color:var(--ink-soft);font-size:13px' }, t.modifiers.map((m) => el('li', `${m.when}: ${m.effect}`))) : null,
    ]);
  }

  detail.building = function (b) {
    const recipes = D.recipesAt(b.id);
    return [
      el('span.kicker', D.categories.building.find((x) => x.id === b.category)?.name || b.category),
      el('h2', b.name),
      b.summary ? el('p.prose', b.summary) : null,
      el('section', [
        el('h4', 'Cost'),
        el('div.flow', [
          ...(b.cost || []).map((c) => token(c.commodity, c.qty)),
          el('span.arrow', '+'),
          el('span.token.effort', `${b.buildPoints} build-pts`),
          pill(`min ${b.minRounds || 1} rounds`),
        ]),
      ]),
      el('section', [
        el('h4', 'Capabilities'),
        el('div.deflist', [
          b.workerSlots !== undefined ? el('dt', 'Worker slots') : null, b.workerSlots !== undefined ? el('dd', String(b.workerSlots)) : null,
          b.housing ? el('dt', 'Houses') : null, b.housing ? el('dd', `${b.housing} workers`) : null,
          b.storage ? el('dt', 'Storage') : null, b.storage ? el('dd', `${b.storage} slots`) : null,
          b.fieldSlots ? el('dt', 'Fields') : null, b.fieldSlots ? el('dd', String(b.fieldSlots)) : null,
          b.livestockSlots ? el('dt', 'Livestock') : null, b.livestockSlots ? el('dd', String(b.livestockSlots)) : null,
          b.stalls ? el('dt', 'Stalls') : null, b.stalls ? el('dd', `${b.stalls}, for ${b.stallsFor.map((k) => `${D.name('commodity', k).toLowerCase()}s`).join(' or ')}`) : null,
          b.victoryPoints ? el('dt', 'Victory points') : null, b.victoryPoints ? el('dd', b.victoryPoints.toLocaleString('en-GB')) : null,
          b.specialist ? el('dt', 'Specialist') : null, b.specialist ? el('dd', D.name('profession', b.specialist)) : null,
          b.requiresBuilding ? el('dt', 'Requires') : null, b.requiresBuilding ? el('dd', D.name('building', b.requiresBuilding)) : null,
          b.waterside ? el('dt', 'Waterside') : null, b.waterside ? el('dd', watersideText(b.waterside)) : null,
          b.orWaterside ? el('dt', 'Or waterside') : null, b.orWaterside ? el('dd', watersideText(b.orWaterside).replace('must stand', 'may stand instead')) : null,
        ].filter(Boolean)),
      ]),
      b.terrain ? el('section', [el('h4', 'Terrain'), el('div.card-meta', b.terrain.map((t) => pill(D.name('terrain', t))))]) : null,
      linkSection('Recipes here', recipes.map((r) => ['recipe', r.id, r.name, `${r.effortHours}h`])),
      b.notes ? el('section', [el('h4', 'Notes'), el('p.prose', b.notes)]) : null,
    ];
  };

  detail.tool = function (t) {
    return [
      el('span.kicker', `${t.family} tool`),
      el('h2', t.name),
      el('p.prose', t.summary),
      el('section', [
        el('h4', 'Making one'),
        el('div.flow', [...t.craft.inputs.map((i) => token(i.commodity, i.qty)), el('span.token.effort', `${t.craft.effortHours}h`), el('span.arrow', '→'), el('span.token.out', t.name)]),
        el('p.prose', `Made at the ${D.name('building', t.madeAt)}.`),
      ]),
      el('section', [
        el('h4', 'Durability'),
        el('div.deflist', R.tools.sizes.filter((s) => t.sizes.includes(s.id)).flatMap((s) => [
          el('dt', titleize(s.id)),
          el('dd', `${t.baseWear} wear · ×${s.outputMultiplier} output · ×${s.costMultiplier} cost`),
        ])),
        el('p.prose', `One wear point per hour of effort. ${R.tools.brokenToolEffect}`),
      ]),
      linkSection('Enables', t.enables.map((id) => ['recipe', id, D.name('recipe', id), ''])),
    ];
  };

  /* "sea" -> the sentence a player reads. The three kinds are declared in
     data/terrain.json siting.waterside.kinds; this only names them. */
  function watersideText(kind) {
    if (kind === 'sea') return 'must stand on land the sea reaches';
    if (kind === 'fresh') return 'must stand on land a river or a lake reaches';
    return 'must stand on land any water reaches';
  }

  detail.terrain = function (t) {
    const water = t.family === 'water';
    /* Buildings that need a bank rather than a kind of ground. They are not in
       any terrain's list, because waterside is a relationship and not a terrain
       (data/terrain.json siting.waterside) - so a land tile shows them with the
       condition attached, and a water tile shows them as what it makes possible
       on the land around it. */
    const wsBuildings = D.buildings.filter((b) => b.waterside || b.orWaterside);
    const reaches = (b) => (D.siting.waterside.kinds[b.waterside || b.orWaterside] || []).includes(t.id);
    return [
      el('span.kicker', t.family),
      el('h2', t.name),
      t.summary ? el('p.prose', t.summary) : null,
      el('section', [
        el('h4', 'Costs'),
        el('div.deflist', [
          el('dt', 'Move'), el('dd', String(t.moveCost)),
          el('dt', 'Road ×'), el('dd', String(t.roadCostMultiplier)),
          el('dt', 'Rail ×'), el('dd', String(t.railCostMultiplier)),
          el('dt', 'Buildable'), el('dd', t.buildable ? 'yes' : 'no'),
          water ? el('dt', 'Bridgeable') : null, water ? el('dd', t.bridgeable ? 'yes' : 'no') : null,
          t.navigableBy ? el('dt', 'Navigable by') : null,
          t.navigableBy ? el('dd', t.navigableBy.map((m) => D.name('mode', m) || m).join(', ')) : null,
        ].filter(Boolean)),
      ]),
      t.deposits ? linkSection('Possible deposits', t.deposits.map((d) => ['deposit', d, D.name('deposit', d), ''])) : null,
      linkSection('Worked here', D.recipesOnTerrain(t.id).map((r) => ['recipe', r.id, r.name, `${r.effortHours}h`])),
      linkSection('Buildable here', D.buildings.filter((b) => (b.terrain || []).includes(t.id)).map((b) => ['building', b.id, b.name, ''])),
      water
        ? linkSection('Waterside on it', wsBuildings.filter(reaches).map((b) => ['building', b.id, b.name, 'on the land beside']))
        : linkSection('Waterside here', wsBuildings.map((b) => ['building', b.id, b.name, watersideText(b.waterside || b.orWaterside).replace('must stand on land ', '')])),
      /* The sheet for THIS ground, from the one screen that is already about it.
         The print page takes the terrain in its query string, so this is a link
         and not an instruction to go and find the right one of eleven. */
      el('section', [
        el('h4', 'Mini-map'),
        el('p.prose', `One world hex of ${t.name.toLowerCase()}, opened out: a hexagon of cells on A4 landscape, each cell the size of a world-map hex, with the town's unrest track on one side and its population on the other.`),
        el('div.flow', [
          el('a.btn.small', { href: `minimaps/print.html?terrain=${t.id}` }, 'Print this sheet'),
          el('a.btn.small', { href: 'minimaps/index.html' }, 'All the sheets'),
        ]),
      ]),
    ];
  };

  detail.deposit = function (d) {
    return [
      el('span.kicker', 'deposit'),
      el('h2', d.name),
      d.summary ? el('p.prose', d.summary) : null,
      el('section', [
        el('h4', 'Numbers'),
        el('div.deflist', [
          el('dt', 'Yields'), el('dd', d.yields.map((y) => D.name('commodity', y)).join(', ')),
          /* One token is one prospect and they differ - see data/deposits.json.
             The spread is the interesting number, so it is shown before the sum. */
          el('dt', 'Tokens'), el('dd', `${d.tokenYields.length} — ${d.tokenYields.join(' · ')}`),
          el('dt', 'Richest'), el('dd', `${Math.max.apply(null, d.tokenYields)}, and the poorest ${Math.min.apply(null, d.tokenYields)}`),
          el('dt', 'Total yield'), el('dd', String(d.tokenYields.reduce((a, b) => a + b, 0))),
          el('dt', 'Survey'), el('dd', `${d.surveyDifficulty}+ on a d6`),
          el('dt', 'Needs'), el('dd', d.requiresBuilding ? D.name('building', d.requiresBuilding) : 'no building'),
        ]),
      ]),
    ];
  };

  detail.modification = function (m) {
    return [
      el('span.kicker', `modification · ${m.class}${m.element ? ' · ' + m.element : ''}`),
      el('h2', m.name),
      el('p.prose', m.story),
      el('section', [el('h4', 'Effect'), el('p.prose', m.effect)]),
      el('section', [
        el('h4', 'Numbers'),
        el('div.deflist', [
          el('dt', 'Fits'), el('dd', m.fits.map((f) => (f === 'any' ? 'any vehicle' : D.name('mode', f))).join(', ')),
          el('dt', 'Fitted at'), el('dd', D.name('building', m.madeAt)),
          m.manaCost ? el('dt', 'Mana') : null, m.manaCost ? el('dd', `${m.manaCost} ${m.element}`) : null,
          m.inputs ? el('dt', 'Made from') : null,
          m.inputs ? el('dd', m.inputs.map((i) => `${i.qty} × ${D.name('commodity', i.commodity)}`).join(', ')) : null,
          m.baseValue ? el('dt', 'Value') : null, m.baseValue ? el('dd', `${m.baseValue}${R.currency.symbol}`) : null,
          m.massKg ? el('dt', 'Mass') : null, m.massKg ? el('dd', `${m.massKg} kg`) : null,
        ].filter(Boolean)),
      ]),
    ];
  };

  detail.enchantment = function (e) {
    return [
      el('span.kicker', `enchantment · ${e.element}`),
      el('h2', e.name),
      el('p.prose', e.story),
      el('section', [el('h4', 'Effect'), el('p.prose', e.effect)]),
      el('section', [
        el('h4', 'Binding'),
        el('div.deflist', [
          el('dt', 'Costs'), el('dd', `${e.cost} ${e.element} mana`),
          el('dt', 'Bound to'), el('dd', e.boundTo),
          el('dt', 'Where'), el('dd', D.raw.arcana.enchantments.binding.where),
          el('dt', 'Slots'), el('dd', D.raw.arcana.enchantments.binding.slots),
        ]),
      ]),
    ];
  };

  detail.card = function (c) {
    return [
      el('span.kicker', `${c.category} · ${c.scope}`),
      el('h2', c.name),
      el('p.prose', c.text),
      el('section', [
        el('h4', 'Effects'),
        el('ul', { style: 'padding-left:18px;font-size:13.5px' }, (c.effects || []).map((fx) => el('li', describeEffect(fx)))),
      ]),
      c.mitigations ? el('section', [el('h4', 'Mitigations'), el('ul', { style: 'padding-left:18px;font-size:13.5px;color:var(--ink-soft)' }, c.mitigations.map((m) => el('li', m)))]) : null,
      /* Optional, and read the way a pricing model's `history` is read one storey
         up: prose, split on the blank line. It is here rather than on the card
         because it is not a rule - it is why the rule is that shape. */
      c.history ? el('section', [el('h4', 'Where it comes from'),
        ...c.history.split('\n\n').map((para) => el('p.prose', { style: 'font-size:13.5px' }, para))]) : null,
      el('section', [el('h4', 'Deck'), el('p.prose', `${c.copies || 1} cop${(c.copies || 1) === 1 ? 'y' : 'ies'} in the deck.`)]),
    ];
  };

  function describeEffect(fx) {
    if (fx.text) return fx.text;
    if (fx.type === 'choice') return 'Choice: ' + fx.branches.map((b) => b.label).join(' / ');
    const bits = [fx.type];
    if (fx.op) bits.push(fx.op);
    if (fx.commodity) bits.push(D.name('commodity', fx.commodity));
    if (fx.family) bits.push(fx.family);
    if (fx.value !== undefined) bits.push(String(fx.value));
    if (fx.qty !== undefined) bits.push(`×${fx.qty}`);
    if (fx.target) bits.push(`→ ${fx.target}`);
    if (fx.rounds) bits.push(`for ${fx.rounds} round(s)`);
    return bits.join(' · ');
  }

  detail.item = function (i) {
    return [
      el('span.kicker', i.class),
      el('h2', [i.name, i.cardCode ? ' ' : null, i.cardCode ? el('span.card-code', i.cardCode) : null]),
      plateFull(D.art('item', i), i.name),
      i.story ? el('p.prose', i.story) : null,
      el('section', [
        el('h4', 'Making one'),
        el('div.flow', [...i.inputs.map((x) => token(x.commodity, x.qty)), el('span.token.effort', `${i.effortHours}h`), el('span.arrow', '→'), el('span.token.out', i.name)]),
        i.madeAt ? el('p.prose', `Made at the ${D.name('building', i.madeAt)}${i.specialist ? `, by a ${D.name('profession', i.specialist)}` : ''}.`) : null,
      ]),
      el('section', [el('h4', 'Effects'), el('ul', { style: 'padding-left:18px;font-size:13.5px' }, (i.effects || []).map((e) => el('li', e)))]),
      el('section', [el('h4', 'Value and mass'), el('div.deflist', [
        el('dt', 'Base'), el('dd', `${i.baseValue}${R.currency.symbol}`),
        el('dt', 'Mass'), el('dd', `${i.massKg} kg — counts against what the carrier's strength lets them lift`),
      ])]),
    ];
  };

  detail.monster = function (m) {
    const opts = [['Slay', true], ['Enslave', m.options.enslave], ['Befriend', m.options.befriend], ['Domesticate', m.options.domesticate]];
    return [
      el('span.kicker', `monster · ${m.element}${m.unique ? ' · unique' : ''}`),
      el('h2', [m.name, ' ', el('span.card-code', m.cardCode)]),
      plateFull(D.art('monster', m), m.name),
      el('p.prose', m.story),
      el('section', [
        el('h4', 'Numbers'),
        el('div.deflist', [
          el('dt', 'S — strength'), el('dd', `${m.strength}. What it swings with.`),
          el('dt', 'A — armour'), el('dd', `${m.armour}. Added to its side of the battle roll.`),
          el('dt', 'P — pace'), el('dd', `${m.pace}. Beat it or you may not run.`),
          el('dt', 'H — health'), el('dd', String(m.health)),
          el('dt', 'Y — mana yield'), el('dd', `${m.manaYield} ${m.element} mana, split among the slayers`),
          el('dt', 'Home ground'), el('dd', m.terrains.map((t) => D.name('terrain', t)).join(', ')),
        ]),
      ]),
      el('section', [
        el('h4', 'Options'),
        el('div.card-meta', opts.map(([label, ok]) => pill(label, ok ? 'good' : 'bad'))),
        m.special ? el('p.prose', m.special) : null,
        m.gift ? el('p.prose', `Gift to befriend: ${m.gift}.`) : null,
        m.befriended ? el('p.prose', `Befriended: ${m.befriended}`) : null,
        m.enslaved ? el('p.prose', `Enslaved: ${m.enslaved}`) : null,
        m.domesticated ? el('p.prose', `Domesticated: ${m.domesticated}`) : null,
      ]),
    ];
  };

  detail.vehicle = function (v) {
    return [
      el('span.kicker', `vehicle · ${D.name('mode', v.mode) || v.mode}`),
      el('h2', [v.name, ' ', el('span.card-code', v.cardCode)]),
      plateFull(D.art('vehicle', v), v.name),
      el('p.prose', v.story),
      el('section', [
        el('h4', 'The card'),
        el('div.deflist', [
          el('dt', 'Hull'), el('dd', `${v.hull} — the H of its summary strip, walked on the health track of its own player board`),
          el('dt', 'Pace'), el('dd', `${v.start.pace} — the P its board's pace track is set to every round; each hex takes what its ground costs a ${(D.name('mode', v.mode) || v.mode).toLowerCase()}`),
          el('dt', 'Cargo'), el('dd', `${UI.kg(v.cargoCapacity)} — the CG box on the card`),
        ]),
        el('p.prose', `A vehicle whose damage bar fills is wrecked: cargo spills onto the hex, and salvage is whoever reaches it first.`),
      ]),
      el('section', [el('h4', 'Quirk'), el('p.prose', v.quirk)]),
    ];
  };

  detail.character = function (c) {
    return [
      el('span.kicker', `character · ${D.name('people', c.people)} ${c.calling}`),
      el('h2', [c.name, ' ', el('span.card-code', c.cardCode)]),
      plateFull(D.art('character', c), c.name),
      el('p.prose', c.story),
      el('section', [
        el('h4', 'The summary strip'),
        el('div.deflist', [
          el('dt', 'H — health'), el('dd', `${c.health}. Only medical aid puts it back; sleeping does not.`),
          el('dt', 'S — strength'), el('dd', `${c.strength}. What ${c.name.split(' ')[0]} swings with in a battle - and nothing else.`),
          
          el('dt', 'M — mana'), el('dd', c.manaCapacity ? `${c.manaCapacity} held in the body.` : 'none held in the body — talismans only.'),
          el('dt', `${R.currency.symbol} — gold`), el('dd', `${c.startingGold} to start.`),
          el('dt', 'B — burden'), el('dd', `${c.start.burden} kg still to take on, counting down as things are picked up.`),
          el('dt', 'C — charisma'), el('dd', `${c.start.charisma}. Added to a roll to befriend a monster.`),
          el('dt', 'P — pace'), el('dd', `${c.start.pace}. Set the pace track to it at the start of every round; each hex walked takes its ground's cost off.`),
          el('dt', 'F, T'), el('dd', 'Hunger and thirst start at 0 and climb every round: eat to bring hunger down, drink to bring thirst down.'),
          el('dt', 'I — wisdom'), el('dd', `${c.start.wisdom}. What a task card tests; drink takes it down until the next sleep.`),
          el('dt', 'L — level'), el('dd', `0 on a first road. A returning hero starts where their character record sheet says: level ${R.level.from} to ${R.level.to}, ${R.level.toTop} deeds from bottom to top.`),
          ...(c.manaNote ? [el('dt', 'Note'), el('dd', c.manaNote)] : []),
        ]),
      ]),
      el('section', [el('h4', 'Traits'), el('ul', { style: 'padding-left:18px;font-size:13.5px' }, c.traits.map((t) => el('li', t)))]),
      c.fate ? el('section', [el('h4', 'Fate'), el('p.prose', c.fate)]) : null,
      c.campaign ? el('section', [el('h4', 'Campaign'), el('p.prose', [el('button.btn.small', { type: 'button', onclick: () => open('campaign', c.campaign) }, D.name('campaign', c.campaign)), ' - and a free-play card like any other.'])]) : null,
      c.startsWith && c.startsWith.length
        ? linkSection('Starts with', c.startsWith.map((id) => ['item', id, D.name('item', id), '']))
        : null,
    ];
  };

  detail.quest = function (q) {
    const reward = (r) => [
      r.coin ? `${r.coin}${R.currency.symbol}` : null,
      r.mana ? `${r.mana.qty} ${r.mana.element} mana` : null,
      r.note,
    ].filter(Boolean).join(' · ');
    return [
      el('span.kicker', `quest · ${q.type} · complexity ${q.complexity} · worth ${q.complexity * Math.max(1, (q.stages || []).length)} deeds${q.minLevel ? ` · needs level ${q.minLevel}` : ''}`),
      el('h2', [q.name, ' ', el('span.card-code', q.cardCode)]),
      q.hook ? el('p.prose', q.hook) : null,
      q.task ? el('section', [el('h4', 'Task'), el('p.prose', q.task)]) : null,
      q.stages ? el('section', [
        el('h4', 'Stages'),
        el('ol', { style: 'padding-left:18px;font-size:13.5px' }, q.stages.map((s) =>
          el('li', [el('strong', s.name), s.task ? ` — ${s.task}` : '', s.reward ? el('div.lr-sub', reward(s.reward)) : null]))),
      ]) : null,
      q.reward ? el('section', [el('h4', 'Reward'), el('p.prose', reward(q.reward))]) : null,
      q.notes ? el('section', [el('h4', 'Notes'), el('p.prose', q.notes)]) : null,
    ];
  };

  detail.port = function (p) {
    const goods = (g) => g.map((x) => `${x.name} ${x.price} (step ${x.step + 1} of ${D.rules.market.priceBands.length})`).join(' · ');
    return [
      el('span.kicker', p.trait ? `port · ${p.rank} · ${p.trait.name.toLowerCase()}` : `town · ${p.rank} · ${p.mapName || ''}`),
      el('h2', [p.name, ' ', el('span.card-code', p.cardCode)]),
      plateFull(D.art('port', p), p.name),
      el('p.prose', p.teach),
      p.start ? el('section', [el('h4', 'Starts with'), el('p.prose', `Population ${p.start.population}, unrest ${p.start.unrest}, set on its mini-map the first time play goes inside its walls.`)]) : null,
      p.trait ? el('section', [el('h4', 'Berth'), el('p.prose', `${p.fee} coin on arrival. ${p.trait.says} The fee's six places along its row: ${p.feeRow.join(' · ')}.`)]) : null,
      el('section', [el('h4', 'Cheap here'), el('p.prose', goods(p.cheap))]),
      el('section', [el('h4', 'Dear here'), el('p.prose', goods(p.dear))]),
      p.sails.length ? el('section', [el('h4', 'Lanes'), el('p.prose', p.sails.map((l) => `${l.to}, ${l.hexes} hex${l.hexes === 1 ? '' : 'es'}`).join(' · '))]) : null,
    ];
  };

  detail.plant = function (p) {
    return [
      el('span.kicker', `${p.is ? `${p.is}, plays as a ${p.kindName}` : p.kindName} · about ${p.heightM} m tall · from ${p.homeNames.join(', ')}`.toLowerCase()),
      el('h2', [p.name, ' ', el('span.card-code', p.cardCode)]),
      p.latin ? el('p.prose', el('em', p.latin)) : null,
      plateFull(D.art('plant', p), p.name),
      el('section', [el('h4', 'Use'), el('p.prose', p.use), p.why ? el('p.prose', p.why) : null]),
      el('section', [el('h4', 'Grows where it is'), el('p.prose', p.zoneNames.join(', ')), p.wild ? el('p.prose', p.wild) : null]),
      el('section', [el('h4', 'Clues, hardest first'), el('ol', p.clues.map((c) => el('li', c)))]),
      el('p.prose', p.story),
      p.learn ? el('p.prose', p.learn) : null,
    ];
  };

  detail.task = function (t) {
    return [
      el('span.kicker', `task · ${t.deeds} deed${t.deeds === 1 ? '' : 's'}`),
      el('h2', [t.name, ' ', el('span.card-code', t.cardCode)]),
      t.hook ? el('p.prose', t.hook) : null,
      el('section', [el('h4', 'Task'), el('p.prose', t.task)]),
      t.test ? el('section', [el('h4', 'Test'), el('p.prose', `Roll a d6 and add ${t.test.stat}; ${t.test.at} or more passes. Drink lowers wisdom until the next sleep.`)]) : null,
    ];
  };

  detail.campaign = function (camp) {
    const cards = D.chapters.filter((c) => c.campaign === camp.id);
    return [
      el('span.kicker', `campaign · ${camp.source.work}`),
      el('h2', camp.name),
      el('p.prose', el('em', camp.subtitle)),
      el('p.prose', camp.summary),
      el('section', [el('h4', 'Chapters'), el('ol', { style: 'padding-left:18px;font-size:13.5px' }, cards.map((c) =>
        el('li', [el('button.linkrow', { type: 'button', onclick: () => open('chapter', c.id) }, [el('strong', c.name), el('div.lr-sub', `Book ${c.books} · ${c.play}`)])])))]),
      el('section', [el('h4', 'What it teaches'), el('ul', { style: 'padding-left:18px;font-size:13.5px' }, (camp.teaches || []).map((t) => el('li', t)))]),
      linkSection('Cast', D.characters.filter((c) => c.campaign === camp.id).map((c) => ['character', c.id, c.name, c.calling])),
      linkSection('Monsters', D.monsters.filter((m) => m.campaign === camp.id).map((m) => ['monster', m.id, m.name, m.element])),
    ];
  };

  detail.chapter = function (c) {
    const camp = D.byId.campaign.get(c.campaign);
    const total = D.chapters.filter((x) => x.campaign === c.campaign).length;
    return [
      el('span.kicker', `${camp ? camp.name : c.campaign} · book ${c.books} · chapter ${c.chapter} of ${total}`),
      el('h2', [c.name, ' ', el('span.card-code', c.cardCode)]),
      plateFull(D.art('chapter', c), c.name),
      el('section', [el('h4', 'As the poem tells it'), el('p.prose', c.told)]),
      el('section', [el('h4', 'At the table'), el('p.prose', c.play), c.cost ? el('p.prose', [el('strong', 'Cost: '), c.cost]) : null]),
      c.site ? el('section', [el('h4', 'Where'), el('p.prose', [c.site.place ? `${D.name('place', c.site.place)}, ` : '', `the region ${c.site.region} on `, el('a', { href: '#maps' }, camp ? D.name('map', camp.map) : 'the board')])]) : null,
      (c.meets && (c.meets.characters.length || c.meets.monsters.length))
        ? linkSection('Met here', [
          ...c.meets.characters.map((id) => ['character', id, D.name('character', id), 'character']),
          ...c.meets.monsters.map((id) => ['monster', id, D.name('monster', id), 'monster']),
        ]) : null,
      c.xenia && typeof c.xenia === 'object' ? el('section', [el('h4', `Guest-friendship ${c.xenia.kept ? 'kept' : 'broken'}`), el('p.prose', c.xenia.note)]) : null,
      c.lesson ? el('section', [el('h4', 'To take away'), el('p.prose', c.lesson)]) : null,
      el('div.flow', [
        el('button.btn.small', { type: 'button', onclick: () => open('campaign', c.campaign) }, 'The whole campaign'),
      ]),
    ];
  };

  detail.spell = function (s) {
    return [
      el('span.kicker', `spell · ${s.element}`),
      el('h2', s.name),
      el('section', [el('h4', 'Cost'), el('p.prose', `${s.cost} ${s.element} mana`)]),
      el('section', [el('h4', 'Effect'), el('p.prose', s.effect)]),
    ];
  };

  detail.mode = function (m) {
    return [
      el('span.kicker', `transport · tier ${m.tier}`),
      el('h2', m.name),
      el('p.prose', m.summary),
      el('section', [
        el('h4', 'Numbers'),
        el('div.deflist', [
          el('dt', 'Capacity'), el('dd', UI.kg(m.capacity)),
          el('dt', 'Pace'), el('dd', travelOf(m) ? `${travelOf(m).pace}${travelOf(m).road ? ', a road hex costs 1' : ''}${m.travels ? ` (travels ${travelOf(m).name.toLowerCase()})` : ''}` : '—'),
          el('dt', 'Needs'), el('dd', m.requires === 'none' ? '—' : D.name('building', m.requires) || m.requires),
          el('dt', 'Loading'), el('dd', `${m.effortToLoad}h`),
          el('dt', 'Upkeep'), el('dd', `${m.upkeep}${R.currency.symbol} / round`),
          el('dt', 'Theft risk'), el('dd', '★'.repeat(m.theftRisk || 0) || 'none'),
        ]),
      ]),
      m.packaging ? el('section', [el('h4', 'Packaging'), el('div.flow', m.packaging.map((p) => token(p.commodity, p.qty))), el('p.prose', 'Returns with the empty vehicle.')]) : null,
      m.craft ? el('section', [el('h4', 'Building one'), el('div.flow', [...m.craft.inputs.map((c) => token(c.commodity, c.qty)), el('span.token.effort', `${m.craft.effortHours}h`)]), el('p.prose', `At the ${D.name('building', m.craft.building)}.`)]) : null,
      m.notes ? el('section', [el('h4', 'Notes'), el('p.prose', m.notes)]) : null,
    ];
  };

  function linkSection(title, rows) {
    if (!rows || !rows.length) return null;
    return el('section', [
      el('h4', `${title} (${rows.length})`),
      el('div.linklist', rows.map(([kind, id, name, sub]) =>
        el('button.linkrow', { type: 'button', onclick: () => open(kind, id) }, [
          el('strong', name), sub ? el('div.lr-sub', sub) : null,
        ])
      )),
    ]);
  }

  global.Views = { views, detail, setOpener, flow, token, siteText, pageHead, state };
})(window);
