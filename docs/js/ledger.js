/* The Ledger look: every collection as one ruled, sortable table.

   A column is a heading, a value to sort by, and optionally what to show and
   whether it is a figure. Nothing here holds a number of its own - every cell
   is read off the record, or off the same helpers the drawer uses. Click a row
   and its detail docks beside the table. */
(function (global) {
  'use strict';

  const { el } = global.UI;
  const D = global.GameData;
  const T = global.UI.titleize;
  const cat = (list, id) => ((list || []).find((c) => c.id === id) || {}).name || T(id || '');
  const goods = (list) => (list || []).map((c) => `${c.qty} ${D.name('commodity', c.commodity)}`).join(', ');
  const roman = (n) => ['0', 'I', 'II', 'III', 'IV', 'V', 'VI'][n] || String(n ?? '');

  /* [heading, value, {num, bar, show}] */
  const n = (h, v, o) => [h, v, Object.assign({ num: true }, o)];
  const t = (h, v, o) => [h, v, o || {}];

  const TABLES = {
    commodities: { kind: 'commodity', items: () => D.commodities, cols: [
      t('Kind', (c) => cat(D.categories.commodity, c.category)),
      t('Price model', (c) => T(c.pricing || '')),
      n('Value', (c) => c.baseValue, { bar: true }),
      n('kg', (c) => c.massKg),
      n('Tier', (c) => D.tierOf(c.id)),
      n('Made by', (c) => D.producersOf(c.id).length),
      n('Used by', (c) => D.consumersOf(c.id).length),
    ] },
    recipes: { kind: 'recipe', items: () => D.recipes, cols: [
      t('Kind', (r) => cat(D.categories.recipe, r.category)),
      t('Where', (r) => global.Views.siteText(r)),
      t('Tool', (r) => (r.tool ? D.name('tool', r.tool) : '')),
      n('Hours', (r) => r.effortHours, { bar: true }),
      t('In', (r) => goods(r.inputs)),
      t('Out', (r) => goods(r.outputs)),
    ] },
    buildings: { kind: 'building', items: () => D.buildings, cols: [
      t('Kind', (b) => cat(D.categories.building, b.category)),
      n('Tier', (b) => b.tier, { show: (b) => roman(b.tier) }),
      n('Build', (b) => b.buildPoints, { bar: true }),
      n('Hands', (b) => b.workerSlots ?? 0),
      t('Founded with', (b) => goods(b.cost)),
    ] },
    tools: { kind: 'tool', items: () => D.tools, cols: [
      t('Code', (x) => x.cardCode, { code: true }),
      t('Family', (x) => T(x.family || '')),
      t('Made at', (x) => (x.madeAt ? D.name('building', x.madeAt) : '')),
      n('Value', (x) => x.baseValue, { bar: true }),
      n('Wear', (x) => x.baseWear),
      n('Jobs', (x) => (x.enables || []).length),
    ] },
    items: { kind: 'item', items: () => D.items, cols: [
      t('Class', (i) => cat(D.categories.item, i.class)),
      t('Slot', (i) => T(i.slot || '')),
      t('Made at', (i) => (i.madeAt ? D.name('building', i.madeAt) : '')),
      n('Value', (i) => i.baseValue, { bar: true }),
      n('kg', (i) => i.massKg),
      n('Wear', (i) => i.wear),
    ] },
    events: { kind: 'card', items: () => D.cards, cols: [
      t('Code', (c) => c.cardCode, { code: true }),
      t('Kind', (c) => cat(D.categories.event, c.category)),
      t('Hits', (c) => T(c.scope || '')),
      n('Copies', (c) => c.copies, { bar: true }),
      t('Text', (c) => c.text, { wide: true }),
    ] },
    characters: { kind: 'character', items: () => D.characters, cols: [
      t('Code', (c) => c.cardCode, { code: true }),
      t('People', (c) => D.name('people', c.people)),
      t('Calling', (c) => c.calling),
      n('S', (c) => c.strength),
      n('H', (c) => c.health, { bar: true }),
      n('Gold', (c) => c.startingGold),
      n('Mana', (c) => c.manaCapacity),
    ] },
    monsters: { kind: 'monster', items: () => D.monsters, cols: [
      t('Code', (m) => m.cardCode, { code: true }),
      t('Element', (m) => T(m.element)),
      n('S', (m) => m.strength),
      n('A', (m) => m.armour),
      n('P', (m) => m.pace),
      n('H', (m) => m.health, { bar: true }),
      t('Home ground', (m) => (m.terrains || []).map((x) => D.name('terrain', x)).join(', ')),
    ] },
    vehicles: { kind: 'vehicle', items: () => D.vehicles, cols: [
      t('Code', (v) => v.cardCode, { code: true }),
      t('Mode', (v) => T(v.mode || '')),
      n('Pace', (v) => (v.start || {}).pace),
      n('Hull', (v) => v.hull),
      n('Hold kg', (v) => v.cargoCapacity, { bar: true }),
    ] },
    spells: { kind: 'spell', items: () => D.spells, cols: [
      t('Code', (s) => s.cardCode, { code: true }),
      t('Element', (s) => T(s.element)),
      n('Mana', (s) => s.cost, { bar: true }),
      t('Effect', (s) => s.effect, { wide: true }),
    ] },
    ports: { kind: 'port', items: () => global.Gallery.livePorts(), cols: [
      t('Code', (p) => p.cardCode, { code: true }),
      t('Board', (p) => p.mapName),
      t('Rank', (p) => T(p.rank || '')),
      t('Quay', (p) => (p.trait ? p.trait.name : '')),
      n('Berth', (p) => p.fee),
      t('Cheap', (p) => p.cheap.map((g) => g.name).join(', ')),
      t('Dear', (p) => p.dear.map((g) => g.name).join(', ')),
    ] },
    plants: { kind: 'plant', items: () => D.plants, cols: [
      t('Code', (p) => p.cardCode, { code: true }),
      t('Kind', (p) => p.is || p.kindName),
      n('Metres', (p) => p.heightM, { bar: true }),
      t('Grows where it is', (p) => p.zoneNames.join(', ')),
      t('Use', (p) => p.use, { wide: true }),
    ] },
    terrain: { kind: 'terrain', items: () => D.terrains, cols: [
      t('Code', (x) => x.code, { code: true }),
      t('Family', (x) => T(x.family || '')),
      n('Move', (x) => x.moveCost, { bar: true }),
      t('Buildable', (x) => (x.buildable ? 'yes' : 'no')),
      n('Deposits', (x) => (x.deposits || []).length),
    ] },
    peoples: { kind: 'people', items: () => D.peoples, cols: [
      t('Effort die', (p) => p.effortDie),
      n('Workers', (p) => p.startingWorkers),
      n('Strength', (p) => (p.strength || {}).base, { bar: true }),
      t('Summary', (p) => p.summary, { wide: true }),
    ] },
  };

  const sortState = {};
  const filterState = {};
  let selected = null;

  function table(id, query) {
    const def = TABLES[id];
    const deck = global.Gallery.DECKS[id];
    const title = deck ? deck.title : T(id);
    const all = def.items();
    const s = sortState[id] || { col: -1, dir: 1 };
    const f = filterState[id] || '';
    const q = [query, f].filter(Boolean).join(' ');
    let rows = all.filter((e) => q.split(/\s+/).every((w) => global.UI.matches(e, w)));
    const key = (e) => (s.col < 0 ? e.name : def.cols[s.col][1](e));
    rows = rows.slice().sort((a, b) => {
      const x = key(a), y = key(b);
      if (typeof x === 'number' || typeof y === 'number') return ((x ?? -Infinity) - (y ?? -Infinity)) * s.dir;
      return String(x ?? '').localeCompare(String(y ?? '')) * s.dir;
    });
    const barCol = def.cols.findIndex((c) => c[2].bar);
    const max = barCol >= 0 ? Math.max(1, ...all.map((e) => Number(def.cols[barCol][1](e)) || 0)) : 1;

    const head = (label, i, o) => el('th', {
      class: (o && o.num ? 'n ' : '') + (s.col === i ? 'sorted' : ''),
      'aria-sort': s.col === i ? (s.dir > 0 ? 'ascending' : 'descending') : 'none',
    }, el('button', { type: 'button', onclick: () => { sortState[id] = { col: i, dir: s.col === i ? -s.dir : (o && o.num ? -1 : 1) }; global.App.render(); } },
      [label, s.col === i ? (s.dir > 0 ? ' ↑' : ' ↓') : '']));

    const cell = (e, c) => {
      const [, v, o] = c;
      const val = v(e);
      const shown = o.show ? o.show(e) : (val ?? '');
      if (o.num) {
        return el('td.n', [
          String(shown === '' ? '–' : shown),
          o.bar && typeof val === 'number' ? el('span.bp', { style: `width:${Math.max(2, (44 * val) / max).toFixed(1)}px`, 'aria-hidden': 'true' }) : null,
        ]);
      }
      return el('td', { class: o.code ? 'code' : o.wide ? 'wide' : '' }, String(shown));
    };

    return el('div.ledger', [
      el('header.ledger-head', [
        el('h2', title),
        el('span.ledger-count', `${all.length}${rows.length !== all.length ? ` · showing ${rows.length}` : ''} · sorted by ${s.col < 0 ? 'name' : def.cols[s.col][0].toLowerCase()} ${s.dir > 0 ? '↑' : '↓'}`),
        el('input.ledger-filter', {
          type: 'search', placeholder: `Filter ${title.toLowerCase()}…`, value: f, 'aria-label': `Filter ${title}`,
          oninput: (ev) => { filterState[id] = ev.target.value; const pos = ev.target.selectionStart; global.App.render(); const box = document.querySelector('.ledger-filter'); if (box) { box.focus(); box.setSelectionRange(pos, pos); } },
        }),
      ]),
      el('div.ledger-scroll', el('table.ledger-table', [
        el('thead', el('tr', [head('Name', -1)].concat(def.cols.map((c, i) => head(c[0], i, c[2]))))),
        el('tbody', rows.map((e) => {
          const p = global.Gallery.plateOf(def.kind, e);
          return el('tr', {
            class: selected === `${def.kind}:${e.id}` && global.App.current() ? 'on' : '',
            tabindex: '0',
            onclick: (ev) => { const tr = ev.currentTarget; selected = `${def.kind}:${e.id}`; global.App.openDetail(def.kind, e.id); tr.classList.add('on'); },
            onkeydown: (ev) => { if (ev.key === 'Enter') ev.currentTarget.click(); },
          }, [
            el('td.name', [
              p ? el('img', { src: p.small, alt: '', loading: 'lazy', style: `object-position:${global.Gallery.aim(p)}` })
                : def.kind === 'commodity' && e.icon ? el('img.gic', { src: `art/icons/commodity-${e.id}.svg`, alt: '', loading: 'lazy' }) : el('span.dot'),
              e.name,
            ]),
          ].concat(def.cols.map((c) => cell(e, c))));
        })),
      ])),
      rows.length ? null : el('p.empty', 'No rows match.'),
    ]);
  }

  global.Ledger = { TABLES, table, clearSelection: () => { selected = null; } };
})(window);
