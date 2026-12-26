/* The Gallery look: every deck is a wall of its own plates.

   What a deck IS lives here once - which records, what kind of detail each
   opens, which plate is its picture, which field the chips filter by - and the
   Ledger (docs/js/ledger.js) and the Map (docs/js/worldmap.js) read the same
   table, so the three looks can never disagree about what is in a section.

   A plate is shown from its JPEG copies in docs/book/art/ (CLAUDE.md, "The book
   reads a JPEG copy of every plate"): the -s copy on a wall, the full copy in
   the detail sheet. The PNG under docs/art/renders/ is never fetched here - a
   wall of them was 676 MB. */
(function (global) {
  'use strict';

  const { el } = global.UI;
  const D = global.GameData;
  const renders = (D.raw.art && D.raw.art.renders) || {};
  const lower = (s) => String(s || '').toLowerCase();

  /* The render id of a record's plate, from the same naming the briefs use
     (docs/art/prompts/: card-code decks by code, the rest by data id). */
  const PLATE = {
    character: (e) => `character-${lower(e.cardCode)}`,
    monster: (e) => `monster-${e.id}`,
    vehicle: (e) => `vehicle-${lower(e.cardCode)}`,
    building: (e) => `tile-${e.id}`,
    card: (e) => `event-${e.id}`,
    item: (e) => (e.class === 'talisman' ? `talisman-${lower(e.cardCode)}` : `item-${e.id}`),
    tool: (e) => `tool-${e.id}`,
    spell: (e) => `spell-${e.id}`,
    port: (e) => `port-${e.id}`,
    plant: (e) => `plant-${e.id}`,
    people: (e) => `people-${e.id}`,
    modification: (e) => `modification-${e.id}`,
    chapter: (e) => `campaign-${e.id}`,
  };

  /** {id, small, full, subject, focal} for a record's plate, or null if it is not drawn. */
  function plateOf(kind, e) {
    if (!e || !PLATE[kind]) return null;
    const id = PLATE[kind](e);
    const r = renders[id];
    if (!r) return null;
    return { id, small: `book/art/${id}-s.jpg`, full: `book/art/${id}.jpg`, width: r.width, height: r.height, subject: r.subject, focal: r.focal };
  }

  /** Where in the picture to aim a small square crop: the focal point, else the subject's middle. */
  function aim(p) {
    if (!p) return '50% 40%';
    if (p.focal) return `${(p.focal[0] * 100).toFixed(1)}% ${(p.focal[1] * 100).toFixed(1)}%`;
    if (p.subject) return `${(((p.subject[0] + p.subject[2]) / 2) * 100).toFixed(1)}% ${(((p.subject[1] + p.subject[3]) / 2) * 100).toFixed(1)}%`;
    return '50% 40%';
  }

  /* Boards in data/manifest.json maps.shelved are kept but not presented, and
     neither are the cards that stand on them: a port card for a town on a
     shelved board stays in the data and leaves the deck as shown here. */
  const SHELVED = ((D.raw.manifest && D.raw.manifest.maps) || {}).shelved || [];
  const onShelf = (p) => SHELVED.includes(p.map);
  const livePorts = () => D.ports.filter((p) => !onShelf(p));

  const catName = (list, id) => ((list || []).find((c) => c.id === id) || {}).name || (id ? global.UI.titleize(id) : '');
  const roman = (n) => ['0', 'I', 'II', 'III', 'IV', 'V', 'VI'][n] || String(n);

  /* The decks. `sub` is the caption's small line; `by` is what the chips filter
     on. A deck with no `by` has no chips. */
  const DECKS = {
    characters: {
      kind: 'character', title: 'Characters', items: () => D.characters,
      blurb: 'The people you play. Every number on a card is a maximum; the board walks the rest.',
      sub: (c) => [D.name('people', c.people), c.calling].filter(Boolean).join(' · '),
      by: (c) => c.people, byName: (id) => D.name('people', id),
    },
    monsters: {
      kind: 'monster', title: 'Monsters', items: () => D.monsters,
      blurb: 'What waits on the road. A monster is dealt onto a spare board and run like a player.',
      sub: (m) => `${global.UI.titleize(m.element)} · S${m.strength} H${m.health}`,
      by: (m) => m.element, byName: global.UI.titleize,
    },
    vehicles: {
      kind: 'vehicle', title: 'Vehicles', items: () => D.vehicles,
      blurb: 'Ships, carts, trains and airships, each with its own pace and hold.',
      sub: (v) => global.UI.titleize(v.mode), by: (v) => v.mode, byName: global.UI.titleize,
    },
    buildings: {
      kind: 'building', title: 'Buildings', items: () => D.buildings,
      blurb: 'Cost is paid when the site is founded; build points are hours of construction. Worker slots cap how many can work there in one round.',
      sub: (b) => `${catName(D.categories.building, b.category)} · Tier ${roman(b.tier)}`,
      by: (b) => b.category, byName: (id) => catName(D.categories.building, id),
    },
    events: {
      kind: 'card', title: 'Events', items: () => D.cards,
      blurb: 'One card each, in turn order, at the top of every round.',
      sub: (c) => `${catName(D.categories.event, c.category)} · ${c.scope}`,
      by: (c) => c.category, byName: (id) => catName(D.categories.event, id),
    },
    items: {
      kind: 'item', title: 'Equipment', items: () => D.items,
      blurb: 'What a character carries: clothing, armour, weapons, packs and talismans.',
      sub: (i) => catName(D.categories.item, i.class),
      by: (i) => i.class, byName: (id) => catName(D.categories.item, id),
    },
    tools: {
      kind: 'tool', title: 'Tools', items: () => D.tools,
      blurb: 'A job that names a tool cannot be done without one. Tools wear.',
      sub: (t) => global.UI.titleize(t.family || ''),
    },
    spells: {
      kind: 'spell', title: 'Spells', items: () => D.spells,
      blurb: 'Mana spent for an effect, one element each.',
      sub: (s) => `${global.UI.titleize(s.element)} · ${s.cost} mana`,
      by: (s) => s.element, byName: global.UI.titleize,
    },
    ports: {
      kind: 'port', title: 'Ports', items: livePorts,
      blurb: 'One card for every real harbour: what is cheap there, what is dear, and what a berth costs.',
      sub: (p) => [p.mapName, p.rank].filter(Boolean).join(' · '),
      by: (p) => p.map, byName: (id) => D.name('map', id),
    },
    plants: {
      kind: 'plant', title: 'Plants', items: () => D.plants,
      blurb: 'One card for every plant that grows in the world: what it does for a town, three clues to name it by, and one true story.',
      sub: (p) => `${p.is || p.kindName} · ${p.zoneNames.join(', ')}`,
      by: (p) => p.kindName, byName: (k) => `${k}s`,
    },
    peoples: {
      kind: 'people', title: 'Peoples', items: () => D.peoples,
      blurb: 'Humans, dwarves, elves, halflings: what each is good at and short of.',
      sub: (p) => `${p.effortDie} effort · ${p.startingWorkers} workers`,
    },
  };

  const filters = {};

  /** One figure on the wall. */
  function figure(kind, e, sub) {
    const p = plateOf(kind, e);
    return el('button.fig', {
      type: 'button', dataset: { kind, id: e.id }, title: e.name,
      onclick: () => global.App.openDetail(kind, e.id),
    }, [
      p ? el('img', { src: p.small, alt: '', loading: 'lazy', width: 640, height: Math.round((640 * p.height) / p.width) })
        : el('div.noplate', [el('span', (e.name || '?').slice(0, 1)), el('small', 'not drawn yet')]),
      el('span.cap', [el('b', e.name), sub ? el('small', sub) : null, e.cardCode ? el('code', e.cardCode) : null]),
    ]);
  }

  function deckPage(id, query) {
    const deck = DECKS[id];
    const all = deck.items();
    const current = filters[id] || 'all';
    const values = deck.by ? [...new Set(all.map(deck.by).filter(Boolean))] : [];
    const shown = all
      .filter((e) => current === 'all' || deck.by(e) === current)
      .filter((e) => global.UI.matches(e, query));
    const drawn = all.filter((e) => plateOf(deck.kind, e)).length;

    return el('div.deck', [
      el('header.deck-head', [
        el('h2', deck.title),
        el('p', deck.blurb),
        el('p.deck-count', `${all.length} in the deck · ${drawn} drawn`),
      ]),
      values.length > 1 ? el('div.chips', [{ id: 'all', name: `All ${all.length}` }].concat(values.map((v) => ({ id: v, name: `${deck.byName ? deck.byName(v) : v} ${all.filter((e) => deck.by(e) === v).length}` }))).map((o) =>
        el('button.chip', { type: 'button', 'aria-pressed': String(current === o.id), onclick: () => { filters[id] = o.id; global.App.render(); } }, o.name))) : null,
      shown.length ? el('div.wall', shown.map((e) => figure(deck.kind, e, deck.sub(e)))) : el('p.empty', 'Nothing here matches.'),
    ]);
  }

  /* The front of the house: every deck as a cover, then the working parts. */
  function front() {
    const cover = (id) => {
      const deck = DECKS[id];
      const list = deck.items();
      const withPlate = list.filter((e) => plateOf(deck.kind, e));
      const pick = withPlate[(id.length * 7) % Math.max(1, withPlate.length)];
      const p = pick && plateOf(deck.kind, pick);
      return el('button.cover', { type: 'button', onclick: () => global.App.go(id) }, [
        p ? el('img', { src: p.small, alt: '', loading: 'lazy', style: `object-position:${aim(p)}` }) : null,
        el('span.cap', [el('b', deck.title), el('small', `${list.length}`)]),
      ]);
    };
    const R = global.GAME_REVIEW;
    const open = R ? R.entries.filter((e) => e.statusKey === 'open' || e.statusKey === 'proposed').length : 0;
    const parts = [
      ['commodities', 'Commodities', `${D.commodities.length} goods`],
      ['recipes', 'Recipes', `${D.recipes.length} jobs`],
      ['chains', 'Chains', 'what feeds what'],
      ['flows', 'Flows', 'one diagram per workplace'],
      ['graph', 'Graph', 'the whole web'],
      ['sandbox', 'Sandbox', 'play a town'],
      ['review', 'Review', R ? `${open} still open or proposed` : ''],
      ['rules', 'Rules', 'the numbers'],
      ['maps', 'Maps', 'the Earth and its regions'],
    ];
    return el('div.front', [
      el('header.front-head', [
        el('h2', 'game1'),
        el('p', 'A settlement-and-economy game for the table, with a digital twin. Everything here is read from data/*.json: change a number there and every page changes with it.'),
      ]),
      el('div.covers', ['characters', 'monsters', 'buildings', 'events', 'vehicles', 'items', 'spells', 'plants', 'ports', 'tools', 'peoples'].map(cover)),
      el('div.parts', parts.map(([id, name, sub]) => el('button.part', { type: 'button', onclick: () => global.App.go(id) }, [el('b', name), el('small', sub)]))),
    ]);
  }

  global.Gallery = { DECKS, plateOf, aim, deckPage, front, figure, livePorts, SHELVED };
})(window);
