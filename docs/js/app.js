/* Boot, the three looks, routing, search and the detail sheet.

   One explorer, three ways to look at it - the reader picks, and the choice is
   kept for them:

     Gallery  a dark wall of plates; facts slide in beside the one you choose
     Ledger   ruled, sortable tables, with the detail docked beside them
     Map      the real Earth is the table; sections are a hand of cards

   All three read the same sections, the same records and the same detail
   builders (docs/js/views.js). What a deck is lives once, in docs/js/gallery.js;
   its columns once, in docs/js/ledger.js. A section with no wall and no table
   is drawn by its original view in every look. */
(function (global) {
  'use strict';

  const { el, clear } = global.UI;
  const D = global.GameData;
  const RV = global.GAME_REVIEW || { entries: [] };

  /* [id, label, group, count] - the order is the order of the menus. */
  const SECTIONS = [
    ['overview', 'Overview', 'Start'],
    ['review', 'Review', 'Start', () => RV.entries.length],
    ['rules', 'Rules', 'Start'],
    ['sandbox', 'Sandbox', 'Start'],
    ['campaign', 'Campaign', 'Start'],
    ['commodities', 'Commodities', 'Economy', () => D.commodities.length],
    ['recipes', 'Recipes', 'Economy', () => D.recipes.length],
    ['buildings', 'Buildings', 'Economy', () => D.buildings.length],
    ['tools', 'Tools', 'Economy', () => D.tools.length],
    ['chains', 'Chains', 'Economy'],
    ['flows', 'Flows', 'Economy'],
    ['graph', 'Graph', 'Economy'],
    ['maps', 'Maps', 'World'],
    ['ports', 'Ports', 'World', () => Gallery.livePorts().length],
    ['plants', 'Plants', 'World', () => D.plants.length],
    ['terrain', 'Terrain', 'World', () => D.terrains.length],
    ['transport', 'Transport', 'World'],
    ['peoples', 'Peoples', 'World', () => D.peoples.length],
    ['diplomacy', 'Diplomacy', 'World'],
    ['characters', 'Characters', 'Adventure', () => D.characters.length],
    ['monsters', 'Monsters', 'Adventure', () => D.monsters.length],
    ['vehicles', 'Vehicles', 'Adventure', () => D.vehicles.length],
    ['items', 'Equipment', 'Adventure', () => D.items.length],
    ['spells', 'Spells', 'Adventure', () => D.spells.length],
    ['events', 'Events', 'Adventure', () => D.cards.length],
    ['adventure', 'Quests & more', 'Adventure'],
  ];
  const known = (id) => SECTIONS.some((s) => s[0] === id);
  const labelOf = (id) => (SECTIONS.find((s) => s[0] === id) || [, id])[1];

  const PAGES = [
    ['world/index.html', 'Walk your town in 3D'],
    ['book/index.html', 'The Almanac — the rulebook'],
    ['book/law.html', 'The Law of the Land — numbered rules'],
    ['cards/index.html', 'The card fronts'],
    ['cards/print.html', 'Print & cut the cards'],
    ['boards/index.html', 'The player board'],
    ['markets/index.html', 'The market board'],
    ['tiles/index.html', 'The building tiles'],
    ['models/index.html', 'Building models to print (STL files)'],
    ['map/index.html', 'The map viewer'],
    ['mint/index.html', 'The mint — how art is made'],
  ];

  const LOOKS = [
    ['gallery', 'Gallery', 'A wall of the drawn plates'],
    ['ledger', 'Ledger', 'Sortable tables for checking numbers'],
    ['map', 'Map', 'The real Earth, with the sections as a hand of cards'],
  ];

  const app = { tab: 'overview', query: '', look: 'gallery', reviewId: null };

  /* ------------------------------------------------------------- the look */

  function readLook() {
    const asked = new URLSearchParams(location.search).get('look');
    if (LOOKS.some((l) => l[0] === asked)) return asked;
    try { const saved = localStorage.getItem('game1-look'); if (LOOKS.some((l) => l[0] === saved)) return saved; } catch (e) { /* private mode */ }
    return 'gallery';
  }
  function setLook(look) {
    app.look = look;
    document.body.dataset.look = look;
    try { localStorage.setItem('game1-look', look); } catch (e) { /* ignore */ }
    for (const b of document.querySelectorAll('.looks button')) b.setAttribute('aria-checked', String(b.dataset.look === look));
    closeDrawer();
    render();
  }

  /* ------------------------------------------------------------- the sheet */

  const drawer = document.getElementById('drawer');
  const drawerBody = document.getElementById('drawer-body');
  const trail = [];
  let current = null;

  function openDetail(kind, id, isBack) {
    const entry = D.byId[kind] && D.byId[kind].get(id);
    if (!entry) return;
    if (!isBack) trail.push([kind, id]);
    current = entry;

    const build = Views.detail[kind];
    clear(drawerBody);
    if (trail.length > 1) {
      drawerBody.appendChild(el('button.btn.small.back', {
        type: 'button',
        onclick: () => { trail.pop(); const [k, i] = trail[trail.length - 1]; openDetail(k, i, true); },
      }, '← Back'));
    }
    UI.append(drawerBody, build ? build(entry) : [el('h2', entry.name || id)]);
    /* What this teaches (docs/js/lessonlink.js): a fold per lesson attached here. */
    if (global.Lessons) Lessons.addFolds(drawerBody, kind, id);

    /* Every record with a plate opens on it, large: a builder that already
       shows one has it moved to the top, the rest are given one. */
    const p = Gallery.plateOf(kind, entry);
    const inBody = drawerBody.querySelector('img.plate');
    if (inBody) inBody.remove();
    if (p) drawerBody.insertBefore(el('figure.hero', el('img', { src: p.full, alt: entry.name || '', width: p.width, height: p.height })), drawerBody.querySelector('.back') ? drawerBody.children[1] : drawerBody.firstChild);

    drawer.hidden = false;
    document.body.classList.add('has-detail');
    drawer.querySelector('.drawer-inner').scrollTop = 0;
    for (const f of document.querySelectorAll('.fig.on, .ledger-table tr.on')) f.classList.remove('on');
    const fig = document.querySelector(`.fig[data-kind="${kind}"][data-id="${CSS.escape(id)}"]`);
    if (fig) fig.classList.add('on');
  }

  function closeDrawer() {
    drawer.hidden = true;
    trail.length = 0;
    current = null;
    document.body.classList.remove('has-detail');
    for (const f of document.querySelectorAll('.fig.on, .ledger-table tr.on')) f.classList.remove('on');
  }

  document.getElementById('drawer-close').addEventListener('click', closeDrawer);
  drawer.addEventListener('click', (e) => { if (e.target === drawer) closeDrawer(); });
  Views.setOpener(openDetail);

  /* ------------------------------------------------------------ the menus */

  const nav = document.getElementById('nav');
  const navToggle = document.getElementById('nav-toggle');

  function buildNav() {
    clear(nav);
    const groups = [...new Set(SECTIONS.map((s) => s[2]))];
    for (const g of groups) {
      nav.appendChild(el('div.nav-group', [
        el('div.nav-head', g),
        ...SECTIONS.filter((s) => s[2] === g).map(([id, label, , count]) =>
          el('a.nav-link', { href: `#${id}`, dataset: { tab: id } }, [el('span', label), count ? el('em', String(count())) : null])),
      ]));
    }
    nav.appendChild(el('div.nav-group.nav-pages', [
      el('div.nav-head', 'Read & print'),
      ...PAGES.map(([href, label]) => el('a.nav-link.out', { href }, el('span', label))),
    ]));
  }

  function openNav(open) {
    document.body.classList.toggle('nav-open', open);
    navToggle.setAttribute('aria-expanded', String(open));
  }
  navToggle.addEventListener('click', () => openNav(!document.body.classList.contains('nav-open')));
  document.getElementById('nav-scrim').addEventListener('click', () => openNav(false));

  /* The Map look's hand: the decks with a plate on their face, and the rest. */
  const HAND = [
    ['buildings', 'tile', (e) => e.id === 'granary'],
    ['characters', 'character'],
    ['monsters', 'monster', (e) => e.id === 'cinder-wolf'],
    ['vehicles', 'vehicle'],
    ['ports', 'port'],
    ['items', 'item', (e) => e.id === 'sword'],
    ['events', 'card'],
    ['spells', 'spell'],
    ['review', null],
  ];
  function buildHand() {
    const host = document.getElementById('hand');
    clear(host);
    const cards = [['overview', null]].concat(HAND);
    cards.forEach(([id, kind, prefer], i) => {
      const deck = Gallery.DECKS[id];
      let p = null;
      if (deck) {
        const list = deck.items();
        const e = (prefer && list.find(prefer)) || list.find((x) => Gallery.plateOf(deck.kind, x));
        p = e && Gallery.plateOf(deck.kind, e);
      }
      const mid = (cards.length - 1) / 2;
      host.appendChild(el('a.hcard', {
        href: `#${id}`, dataset: { tab: id },
        style: `--r:${((i - mid) * 3.2).toFixed(1)}deg;--y:${(Math.abs(i - mid) ** 2 * 2.2).toFixed(1)}px`,
      }, [
        p ? el('img', { src: p.small, alt: '', loading: 'lazy', style: `object-position:${Gallery.aim(p)}` })
          : el('span.hglyph', id === 'overview' ? '◎' : id === 'review' ? 'R·P' : '…'),
        el('b', id === 'overview' ? 'The map' : labelOf(id)),
      ]));
    });
    host.appendChild(el('button.hcard.more', { type: 'button', onclick: () => openNav(true) }, [el('span.hglyph', '☰'), el('b', 'All')]));
  }

  /* -------------------------------------------------------------- routing */

  function parseHash() {
    const h = decodeURIComponent(location.hash.slice(1));
    const [tab, sub] = h.split('/');
    return { tab: known(tab) ? tab : (tab === 'map' ? 'overview' : null), sub };
  }

  function go(tab) {
    if (location.hash.slice(1) !== tab) location.hash = tab;
    else { app.tab = tab; render(); }
  }

  function onHash() {
    const { tab, sub } = parseHash();
    if (!tab) return;
    app.tab = tab;
    app.reviewId = tab === 'review' ? (sub || null) : null;
    if (tab === 'review' && sub) ReviewView.state.current = sub;
    if (app.query) { app.query = ''; search.value = ''; }
    openNav(false);
    render();
    if (tab !== 'review' || !sub) document.getElementById('view').scrollTop = 0;
    window.scrollTo(0, 0);
  }

  /* --------------------------------------------------------------- search */

  function searchResults(query) {
    const groups = D.search(query);
    const rv = ReviewView.search(query);
    const total = groups.reduce((n, g) => n + g.hits.length, 0) + rv.length;
    if (!total) return el('div.results', [Views.pageHead(`Search: ${query}`), el('p.empty', `Nothing matches “${query}”.`)]);
    return el('div.results', [
      Views.pageHead(`Search: ${query}`, `${total} matches.`),
      rv.length ? el('section.res-group', [
        el('h3', 'Review', el('span.count', String(rv.length))),
        el('div.res-list', rv.slice(0, 24).map((e) => el('a.res', { href: `#review/${e.id}` }, [el('strong', `${e.id} · ${e.title}`), el('span', e.text.slice(0, 140))]))),
      ]) : null,
      groups.map((g) => el('section.res-group', [
        el('h3', g.label, el('span.count', String(g.hits.length))),
        el('div.res-list', g.hits.slice(0, 24).map((h) => {
          const p = Gallery.plateOf(g.kind, h);
          return el('button.res', { type: 'button', onclick: () => openDetail(g.kind, h.id) }, [
            p ? el('img', { src: p.small, alt: '', loading: 'lazy', style: `object-position:${Gallery.aim(p)}` }) : null,
            el('strong', h.name || h.id),
            el('span', h.summary || h.text || h.notes || h.story || ''),
          ]);
        })),
      ])),
    ]);
  }

  /* --------------------------------------------------------------- render */

  function content() {
    const { tab, look, query } = app;
    const q = tab === 'sandbox' ? '' : query;
    if (q && ReviewView.normalise(q)) { location.hash = `review/${ReviewView.normalise(q)}`; return el('div'); }
    if (q) return searchResults(q);
    if (tab === 'review') return ReviewView.view('', app.reviewId);
    if (tab === 'sandbox') return Sandbox.view();
    if (look === 'ledger' && Ledger.TABLES[tab]) return Ledger.table(tab, '');
    if (look !== 'ledger' && Gallery.DECKS[tab]) return Gallery.deckPage(tab, '');
    if (tab === 'overview' && look === 'gallery') return el('div', [Gallery.front(), el('div.classic', Views.views.overview(''))]);
    if (tab === 'overview' && look === 'map') return el('div');
    const view = Views.views[tab] || Views.views.overview;
    return el('div.classic', view(''));
  }

  let world = null;
  function render() {
    const host = document.getElementById('view');
    clear(host);
    document.body.dataset.tab = app.tab;
    document.body.classList.toggle('on-map', app.look === 'map' && app.tab === 'overview' && !app.query);

    /* The world stays put under the Map look, so panning it is not lost each time a card is played. */
    const wHost = document.getElementById('world');
    if (app.look === 'map') {
      if (!world) { world = WorldMap.stage(); wHost.appendChild(world); }
      wHost.hidden = false;
    } else wHost.hidden = true;

    host.appendChild(content());
    /* Bring the chosen note into the list's own view without moving the page. */
    const chosen = host.querySelector('.rv-list a.on');
    if (chosen) { const list = chosen.closest('.rv-list'); list.scrollTop = Math.max(0, chosen.offsetTop - list.clientHeight / 3); }

    for (const a of document.querySelectorAll('[data-tab]')) {
      if (a.closest('#view')) continue;
      a.setAttribute('aria-current', a.dataset.tab === app.tab ? 'page' : 'false');
    }
    document.title = `${app.tab === 'overview' ? 'game1' : labelOf(app.tab) + ' — game1'}`;
  }

  /* ----------------------------------------------------------------- boot */

  const looks = document.getElementById('looks');
  for (const [id, label, help] of LOOKS) {
    looks.appendChild(el('button', { type: 'button', role: 'radio', 'aria-checked': 'false', title: help, dataset: { look: id }, onclick: () => setLook(id) }, label));
  }

  const search = document.getElementById('global-search');
  let debounce;
  search.addEventListener('input', (e) => {
    clearTimeout(debounce);
    const value = e.target.value.trim();
    debounce = setTimeout(() => { app.query = value; render(); }, 140);
  });

  document.addEventListener('keydown', (e) => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement && document.activeElement.tagName);
    if (e.key === '/' && !typing) { e.preventDefault(); search.focus(); search.select(); return; }
    if (e.key !== 'Escape') return;
    if (document.body.classList.contains('nav-open')) openNav(false);
    else if (!drawer.hidden) closeDrawer();
    else if (typing && search.value) { search.value = ''; app.query = ''; render(); }
  });

  const themeBtn = document.getElementById('theme-toggle');
  themeBtn.addEventListener('click', () => {
    const cur = document.documentElement.dataset.theme;
    const next = cur === 'dark' ? 'light' : cur === 'light' ? '' : 'dark';
    if (next) document.documentElement.dataset.theme = next;
    else delete document.documentElement.dataset.theme;
    try { localStorage.setItem('game1-theme', next); } catch (err) { /* private mode */ }
  });
  try { const saved = localStorage.getItem('game1-theme'); if (saved) document.documentElement.dataset.theme = saved; } catch (err) { /* ignore */ }

  window.addEventListener('hashchange', onHash);

  document.getElementById('footer-stats').textContent =
    `${D.commodities.length} commodities · ${D.recipes.length} recipes · ${D.buildings.length} buildings · ` +
    `${D.tools.length} tools · ${D.cards.length} event cards · ${RV.entries.length} review notes · data v${D.raw.manifest.version}`;

  buildNav();
  buildHand();
  global.App = { render, go, openDetail, state: app, current: () => current, setLook };

  const first = parseHash();
  if (first.tab) { app.tab = first.tab; if (first.tab === 'review' && first.sub) { app.reviewId = first.sub; ReviewView.state.current = first.sub; } }
  setLook(readLook());
})(window);
