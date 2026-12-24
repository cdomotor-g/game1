/*
 * game1 job sheet - the town's sheet rebuilt as a recipe book (GOOD-TO-GREAT
 * 2.3): what you can do now first, grouped by what it is for (Food, Build, Make,
 * Trade), what you cannot do yet folded under "Not yet" with what it is short
 * of, every job showing its hours in and goods out, and "short of 3 Logs" a link
 * to the jobs and the market that would get them.
 *
 * Every figure is the engine's: Engine.jobs (a recipe's hours, its variant's
 * inputs and outputs, its blockers) and Engine.buildOptions (a building's cost
 * and blockers), which read data/recipes.json and data/buildings.json. Nothing
 * is typed here but the four aims, which are words for a screen, not rules: a
 * job's aim is read off what it makes (its commodity's category) or where it
 * is done. The sheet writes HTML; every button on it is a Table move the page
 * makes (data-job, data-found, data-buy), never one made here. No DOM.
 */
(function (global) {
  'use strict';

  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  /* The four aims, in the order the sheet prints them, and the commodity categories (data/commodities.json) each takes. */
  const AIMS = [
    { id: 'food', name: 'Food', cats: ['food', 'drink', 'livestock'] },
    { id: 'build', name: 'Build', cats: ['raw', 'material', 'fuel'] },
    { id: 'make', name: 'Make', cats: ['manufactured', 'textile', 'container', 'luxury', 'arcane'] },
    { id: 'trade', name: 'Trade', cats: [] },
  ];
  /* buildings whose work is trading, and the one whose work is fields */
  const TRADE_AT = ['market', 'trading-house', 'inn'];

  /** What a job is for: read off its first output's category, or where it is done. */
  function aimOf(D, j) {
    const st = j.recipe.site || {};
    if (st.building === 'farm' || st.ripeCrop || st.fieldSlot || j.recipe.id === 'pull-weeds' || j.recipe.id === 'forage') return 'food';
    if (TRADE_AT.includes(st.building)) return 'trade';
    const out = (j.variant && j.variant.outputs) || [];
    const c = out.length && D.byId.commodity.get(out[0].commodity);
    const a = c && AIMS.find((x) => x.cats.includes(c.category));
    return a ? a.id : 'make';
  }

  const goods = (D, list) => (list || []).map((x) => `${x.qty} ${D.name('commodity', x.commodity)}`).join(', ');
  /** "3 Logs → 1 Lumber · 3h", "2h → 2 Logs", or "2h" for a job whose take is the dice's. */
  function yieldOf(D, j) {
    const ins = goods(D, j.variant && j.variant.inputs), outs = goods(D, j.variant && j.variant.outputs);
    if (ins && outs) return `${j.hours}h + ${ins} → ${outs}`;
    if (outs) return `${j.hours}h → ${outs}`;
    if (ins) return `${j.hours}h + ${ins}`;
    return `${j.hours}h`;
  }

  /** "short of 3 Logs, 1 Salt" -> [{ id, qty, name }]; anything that is not a short-of names nothing. */
  function shortOf(D, blocker) {
    const m = /^short of (.+)$/.exec(String(blocker || ''));
    if (!m) return [];
    return m[1].split(/,\s*/).map((part) => {
      const k = /^(\d+) (.+)$/.exec(part);
      const c = k && D.commodities.find((x) => x.name.toLowerCase() === k[2].toLowerCase());
      return c ? { id: c.id, qty: Number(k[1]), name: c.name } : null;
    }).filter(Boolean);
  }
  /** A blocker in words, with what it is short of as links (data-source) and a missing tool as a link to the stall (data-stall). */
  function blockerHtml(D, b) {
    const short = shortOf(D, b);
    if (short.length) return `short of ${short.map((x) => `<a href="#" data-source="${esc(x.id)}" title="Where ${esc(x.name)} comes from">${x.qty} ${esc(x.name)}</a>`).join(', ')}`;
    const tool = /^needs an? (.+)$/.exec(b);
    if (tool && D.tools.some((x) => x.name === tool[1])) return `needs a${/^[AEIOU]/.test(tool[1]) ? 'n' : ''} <a href="#" data-stall="1" title="Buy one at your market">${esc(tool[1])}</a>`;
    return esc(String(b).replace(/\ba ([AEIOU])/g, 'an $1'));
  }

  /** One job as a row: name, where, hours in and goods out, what stops it, and its button. */
  function jobRow(D, j, here) {
    const st = j.recipe.site || {};
    const at = st.building && st.building !== here ? ` <span class="key">at the ${esc(D.name('building', st.building))}</span>` : '';
    return `<div class="row js-row" data-find="${esc(`${j.recipe.name} ${goods(D, j.variant && j.variant.outputs)}`.toLowerCase())}"><span>${esc(j.recipe.name)}${at}<br><span class="js-yield">${esc(yieldOf(D, j))}</span>` +
      (j.runnable ? '' : `<br><span class="why">${blockerHtml(D, j.blockers[0])}</span>`) +
      `</span><button data-job="${esc(j.recipe.id)}" ${j.runnable ? '' : 'disabled'}>Do it</button></div>`;
  }
  /** One building that can be founded as a row: its cost, what stops it, and its button. */
  function foundRow(D, o) {
    const cost = (o.def.cost || []).map((c) => `${c.qty} ${D.name('commodity', c.commodity)}`).join(', ');
    /* the building's own card, small, beside the row: tap it for the card big (docs/js/cardview.js) */
    const card = global.CardView ? global.CardView.thumb(D, 'building', o.def.id, { size: 40 }) : '';
    return `<div class="row js-row${card ? ' cv-row' : ''}" data-find="${esc(`found ${o.def.name} ${o.def.category}`.toLowerCase())}">${card}<span>Found a ${esc(o.def.name)} <span class="key">${esc(o.def.category)}</span><br><span class="js-yield">${esc(cost || 'nothing to pay')} → a site to build on</span>` +
      (o.runnable ? '' : `<br><span class="why">${blockerHtml(D, o.blockers[0])}</span>`) +
      `</span><button data-found="${esc(o.def.id)}" ${o.runnable ? '' : 'disabled'}>Found</button></div>`;
  }

  /** Rows sorted into the four aims, each under its heading; empty aims are left out. */
  function grouped(D, items, tips) {
    return AIMS.map((a) => {
      const rows = items.filter((x) => x.aim === a.id);
      if (!rows.length) return '';
      return `<h3 class="js-aim js-${a.id}"${a.id === 'build' && tips.found ? ` ${tips.found}` : ''}${a.id === 'food' && tips.ground ? ` ${tips.ground}` : ''}>${esc(a.name)} <span class="key">${rows.length}</span></h3>${rows.map((x) => x.html).join('')}`;
    }).join('');
  }

  /* Road and rail are laid a hex at a time at the signpost (docs/js/transportsheet.js), never founded here; a harbour and a rail depot are. */
  const LAID = ['road', 'rail'];

  /**
   * The town's sheet. o: { D, E, tw, hall, tips: { ground, found } } -> HTML.
   * Every job the town knows and every building it can found, the doable ones
   * first by aim, the rest folded under "Not yet".
   */
  function town(o) {
    const { D, E, tw } = o, tips = o.tips || {};
    const jobs = E.jobs(tw).filter((j) => !(j.recipe.site && j.recipe.site.constructionSite));
    const founds = E.buildOptions(tw).filter((x) => x.def.category !== 'infrastructure' || (o.transport && !x.def.perTile && !LAID.includes(x.def.id)));
    const items = jobs.map((j) => ({ aim: aimOf(D, j), ok: j.runnable, html: jobRow(D, j, null) }))
      .concat(founds.map((x) => ({ aim: 'build', ok: x.runnable, html: foundRow(D, x) })));
    const now = items.filter((x) => x.ok), later = items.filter((x) => !x.ok);
    const left = E.remainingEffort(tw);
    return `<p class="js-find"><input type="search" id="j-find" placeholder="Find a job, a good or a building" aria-label="Find a job, a good or a building" autocomplete="off"> <span class="key">${left}h left today</span></p>` +
      `<p class="key">Trading is done at the market stall. <a href="#" data-stall="1">Open the market</a></p>` +
      (now.length ? `<div class="js-now">${grouped(D, now, tips)}</div>` : '<p>Nothing can be done right now: the hours are spent, or everything is short of something.</p>') +
      `<details class="js-later"><summary>Not yet <span class="key">${later.length}, each with what it is short of</span></summary>${grouped(D, later, {})}</details>`;
  }

  /** One building's own jobs: the doable ones first, the rest folded. */
  function building(o) {
    const { D, E, tw, id } = o;
    const jobs = E.jobs(tw).filter((j) => j.recipe.site && (j.recipe.site.building === id || j.recipe.site.orBuilding === id));
    if (!jobs.length) return '<p>No work is done here.</p>';
    const now = jobs.filter((j) => j.runnable), later = jobs.filter((j) => !j.runnable);
    return now.map((j) => jobRow(D, j, id)).join('') +
      (later.length ? (now.length ? `<details class="js-later"><summary>Not yet <span class="key">${later.length}</span></summary>${later.map((j) => jobRow(D, j, id)).join('')}</details>` : later.map((j) => jobRow(D, j, id)).join('')) : '');
  }

  /**
   * Where a good comes from. o: { D, E, tw, id, market } -> HTML: the jobs that
   * make it (doable first), the buildings those jobs need, and the market.
   * `market` is the price string at your own market, or null when you have none.
   */
  function source(o) {
    const { D, E, tw, id } = o, name = D.name('commodity', id);
    const jobs = E.jobs(tw).filter((j) => ((j.variant && j.variant.outputs) || []).some((x) => x.commodity === id)).sort((a, b) => b.runnable - a.runnable);
    const have = (tw.stock[id] || 0);
    return `<p>You hold ${have} ${esc(name)}.</p>` +
      `<h3>Make it</h3>` + (jobs.map((j) => jobRow(D, j, null)).join('') || `<p>No job in the town makes ${esc(name)}.</p>`) +
      `<h3>Buy it</h3>` + (o.market
        ? `<div class="row"><span>${esc(name)} <span class="key">${esc(o.market)} at your market · board ${(tw.market.stock[id] || 0)}</span></span><button data-buy="${esc(id)}">Buy 1</button></div>`
        : `<p>You have no market of your own to buy at. Found a market, and the board sells it.</p>`) +
      `<p><button data-back="town">Back to your town</button></p>`;
  }

  global.JobSheet = { AIMS, aimOf, yieldOf, shortOf, town, building, source, jobRow };
})(typeof window !== 'undefined' ? window : globalThis);
